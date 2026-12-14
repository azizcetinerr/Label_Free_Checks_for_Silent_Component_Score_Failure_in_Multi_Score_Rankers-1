"""Module H, web layer (the rules on top of the ranker). The functions are called unchanged from web_public/app.py
(FAIRPASS_AUTO_START=0: the app is not started, no model is loaded).

Arms (per person, pure worlds; the full v3_noL order is rebuilt from the stored components):
  v3            : ranker output
  dil           : + _language_boost(cv_lang)            (the web default; cv_lang = detect_language(CV, stops))
  dil_ulke      : + _country_boost (if the participant says "yes")
  dil_sb        : dil + listings whose structured application deadline has passed are removed (only listings with
                  the field; the field is given to as many listings as in the real snapshot, 28.7%,
                  gercek_istek_sikligi.csv)
  ulke_filtre   : persons with target countries (ulke_tercih_turu = hedef) select only those countries
Second visit: the 👎 of the first visit (kullanici.oturum) go to the end via _demote_previous; change of utility@10.
Metrics: nDCG@10 (rel_beceri, rel), violation@10, utility@10 (W1), dil_ilan@10 (share of listings in the CV language).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ["FAIRPASS_AUTO_START"] = "0"
os.environ.setdefault("WARMUP", "0")
BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import DUNYA, SAF, calisma, hazir, ilanlar, kayitlar, kisiler, pkl, tablo_yaz  # noqa: E402
from cekirdek import metrikler as M  # noqa: E402
from cekirdek.degerlendir import KayitliIlanTarafi, ranker_cfg  # noqa: E402
from cekirdek.fayda import fayda  # noqa: E402
from cekirdek.kullanici import oturum  # noqa: E402
from cekirdek.kur import siralayici_kur  # noqa: E402
from cekirdek.siralayici import siralama  # noqa: E402
from ortak import KOK, jsonl_oku  # noqa: E402

sys.path.insert(0, str(KOK / "web_public"))
import app as web  # noqa: E402
from src.scoring.v3_ranker import detect_language  # noqa: E402

SB_DOLULUK = 0.287


def main():
    stops = siralayici_kur(True).stops
    cfg = ranker_cfg()
    sat = []
    for ad in SAF:
        if not hazir(ad):
            continue
        rng = np.random.default_rng(int(ad[5]) * 17 + (ad[-1] == "B"))
        itp = pkl(calisma(ad) / "ilan_tarafi.pkl")
        it = KayitliIlanTarafi(cfg, itp["link"], itp["ids"], itp["lists"], itp["D"], itp.get("idf"))
        il = {x["link"]: x for x in ilanlar(ad)}
        links = np.array(it.link)
        base = pd.DataFrame({"link": links, "lang": itp["lang"],
                             "country": [il[l]["dogru"]["ulke"] for l in links]})
        sb_var = rng.random(len(links)) < SB_DOLULUK
        sb_gecmis = np.array([il[l]["dogru"]["son_basvuru"] < 0 for l in links]) & sb_var
        konum = {l: i for i, l in enumerate(links)}
        u = pd.read_parquet(DUNYA / ad / "uyum_dogru.parquet")
        u_gr = dict(tuple(u.groupby("kisi")))
        kay = kayitlar(ad)
        ayr = {r["id"]: r for r in jsonl_oku(calisma(ad) / "ayristirma.jsonl")}
        for k in kisiler(ad):
            r = kay.get(k["id"])
            if r is None or r.get("hata"):
                continue
            o = siralama(it, {"m_u": r["m_u"], "e_u": r["e_u"], "L": None}, "v3_noL")
            cv_lang = detect_language(ayr[k["id"]]["metin"], stops)
            uu = u_gr[k["id"]].set_index("ilan").reindex(links)
            rb, rl = uu["rel_beceri"].to_numpy(), uu["rel"].to_numpy()
            ih = (uu["n_ihlal"] > 0).to_numpy()
            fv = fayda(uu)
            dfo = base.iloc[o].reset_index(drop=True)
            kollar = {"v3": dfo}
            d_dil, n_dil = web._language_boost(dfo, cv_lang)
            kollar["dil"] = d_dil
            d_u, n_u, _ = web._country_boost(d_dil, cv_lang)
            if n_u:
                kollar["dil_ulke"] = d_u
            kollar["dil_sb"] = d_dil[~d_dil["link"].map(lambda l: sb_gecmis[konum[l]])].reset_index(drop=True)
            if k["ulke_tercih_turu"] == "hedef":
                kollar["ulke_filtre"] = d_dil[d_dil["country"].isin(k["hedef_ulkeler"])].reset_index(drop=True)
            # second visit
            ot = oturum(rng, [konum[l] for l in d_dil["link"][:30]], fv)
            onceki = {links[e["ilan"]]: e["vote_type"] for e in ot["olaylar"] if e["vote_type"]}
            d2, n_dem = web._demote_previous(d_dil, onceki)
            kollar["ikinci_ziyaret"] = d2
            ic = {"en": "en", "karisik_baslik": "en", "tr_icerik": "tr", "tr_tam": "tr", "es": "es", "de": "de"}[k["cv_dil"]]
            for kol, d in kollar.items():
                s = np.array([konum[l] for l in d["link"]])
                sat.append({"calisma": ad, "yari": ad[-1], "kisi": k["id"], "cv_dil": k["cv_dil"], "cv_lang_tespit": cv_lang,
                            "kol": kol, "n_liste": len(s), "n_one_alinan": n_dil if kol.startswith("dil") else 0,
                            "nDCG@10_b": M.ndcg(s, rb, 10), "nDCG@10": M.ndcg(s, rl, 10),
                            "ihlal@10": float(ih[s[:10]].mean()) if len(s) else np.nan,
                            "fayda@10": float(fv[s[:10]].mean()) if len(s) else np.nan,
                            "icerik_dilinde_ilan@10": float(np.mean([itp["lang"][i] == ic for i in s[:10]])) if len(s) else np.nan,
                            "n_eksi_oy_ilk": sum(v == "negative" for v in onceki.values()), "n_asagi": n_dem})
    if not sat:
        print("veri yok")
        return
    d = pd.DataFrame(sat)
    tablo_yaz(d, BURASI / "kollar_kisi.csv", 4)
    rows = []
    v3 = d[d["kol"] == "v3"].set_index(["calisma", "kisi"])
    for (y, kol, grp), g in d.assign(grp=np.where(d["cv_dil"].isin(["en", "karisik_baslik"]), "en_cv", "en_disi_cv")).groupby(
            ["yari", "kol", "grp"]):
        g = g.set_index(["calisma", "kisi"])
        b = v3.loc[g.index]
        r = {"yari": y, "kol": kol, "cv_grubu": grp, "n": len(g)}
        for c in ("nDCG@10_b", "nDCG@10", "ihlal@10", "fayda@10", "icerik_dilinde_ilan@10"):
            r[c] = g[c].mean()
            ok = g[c].notna() & b[c].notna()
            o_, lo, hi = M.bootstrap_fark(g.loc[ok, c].to_numpy(), b.loc[ok, c].to_numpy()) if ok.sum() > 1 else (np.nan,) * 3
            r[c + "_fark_v3"] = o_
            r[c + "_fark_ga"] = f"[{lo:.4f}, {hi:.4f}]"
        rows.append(r)
    tablo_yaz(pd.DataFrame(rows), BURASI / "kollar_ozet.csv", 4)
    dt = d[d["kol"] == "v3"]
    tablo_yaz(pd.crosstab(dt["cv_dil"], dt["cv_lang_tespit"]).reset_index(), BURASI / "cv_dil_tespiti.csv")
    print("Modül H tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
