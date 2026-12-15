"""Module H, web layer: effect of the language, country and deadline rules on top of the ranker."""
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
from analiz_ortak import (  # noqa: E402
    ayristirmalar, calisma, gecerli_kisiler, hazir_dunyalar, ilanlar, pkl, tablo_yaz, uyum_tablolari,
)
from cekirdek import metrikler as M  # noqa: E402
from cekirdek.degerlendir import KayitliIlanTarafi, ranker_cfg  # noqa: E402
from cekirdek.fayda import fayda  # noqa: E402
from cekirdek.kullanici import oturum  # noqa: E402
from cekirdek.kur import siralayici_kur  # noqa: E402
from cekirdek.siralayici import siralama  # noqa: E402
from ortak import KOK  # noqa: E402
from uret_dunya import ICERIK_DILI  # noqa: E402

sys.path.insert(0, str(KOK / "web_public"))
import app as web  # noqa: E402
from src.scoring.v3_ranker import detect_language  # noqa: E402

SB_DOLULUK = 0.287


def web_kollari(rng, k, tablo, cv_lang, sb_gecmis, f, konum):
    dil, n_dil = web._language_boost(tablo, cv_lang)
    kollar = {"v3": tablo, "dil": dil}
    ulke, n_ulke, _ = web._country_boost(dil, cv_lang)
    if n_ulke:
        kollar["dil_ulke"] = ulke
    kollar["dil_sb"] = dil[~dil["link"].isin(sb_gecmis)].reset_index(drop=True)
    if k["ulke_tercih_turu"] == "hedef":
        kollar["ulke_filtre"] = dil[dil["country"].isin(k["hedef_ulkeler"])].reset_index(drop=True)
    links = list(konum)
    ot = oturum(rng, [konum[link] for link in dil["link"][:30]], f)
    oylar = {links[e["ilan"]]: e["vote_type"] for e in ot["olaylar"] if e["vote_type"]}
    kollar["ikinci_ziyaret"], n_asagi = web._demote_previous(dil, oylar)
    sayilar = {"n_eksi_oy_ilk": sum(v == "negative" for v in oylar.values()), "n_asagi": n_asagi}
    return kollar, n_dil, sayilar


def kol_olculeri(sira, uyum, f, icerik_dilinde) -> dict:
    ilk = sira[:10]
    ihlal = (uyum["n_ihlal"] > 0).to_numpy()
    return {"nDCG@10_b": M.ndcg(sira, uyum["rel_beceri"].to_numpy(), 10),
            "nDCG@10": M.ndcg(sira, uyum["rel"].to_numpy(), 10),
            **{ad: float(v[ilk].mean()) if len(ilk) else np.nan
               for ad, v in (("ihlal@10", ihlal), ("fayda@10", f), ("icerik_dilinde_ilan@10", icerik_dilinde))}}


def dunya_satirlari(ad, cfg, stops):
    rng = np.random.default_rng(int(ad[5]) * 17 + (ad[-1] == "B"))
    itp = pkl(calisma(ad) / "ilan_tarafi.pkl")
    it = KayitliIlanTarafi(cfg, itp["link"], itp["ids"], itp["lists"], itp["D"], itp.get("idf"))
    konum = {link: i for i, link in enumerate(it.link)}
    dogru = {il["link"]: il["dogru"] for il in ilanlar(ad)}
    ilan_dili = np.array(itp["lang"])
    tablo = pd.DataFrame({"link": it.link, "lang": itp["lang"], "country": [dogru[link]["ulke"] for link in it.link]})
    sb_yazili = rng.random(len(it.link)) < SB_DOLULUK
    sb_gecmis = {link for link, yazili in zip(it.link, sb_yazili) if yazili and dogru[link]["son_basvuru"] < 0}
    uyum_tablosu = uyum_tablolari(ad, it.link)
    ayr = ayristirmalar(ad)
    for k, r in gecerli_kisiler(ad):
        sira = siralama(it, {"m_u": r["m_u"], "e_u": r["e_u"], "L": None}, "v3_noL")
        cv_lang = detect_language(ayr[k["id"]]["metin"], stops)
        uyum = uyum_tablosu(k["id"])
        f = fayda(uyum)
        kollar, n_dil, sayilar = web_kollari(rng, k, tablo.iloc[sira].reset_index(drop=True), cv_lang, sb_gecmis,
                                             f, konum)
        icerik_dilinde = ilan_dili == ICERIK_DILI[k["cv_dil"]]
        for kol, d in kollar.items():
            s = np.array([konum[link] for link in d["link"]])
            yield {"calisma": ad, "yari": ad[-1], "kisi": k["id"], "cv_dil": k["cv_dil"], "cv_lang_tespit": cv_lang,
                   "kol": kol, "n_liste": len(s), "n_one_alinan": n_dil if kol.startswith("dil") else 0,
                   **kol_olculeri(s, uyum, f, icerik_dilinde), **sayilar}


def kol_ozeti(d) -> pd.DataFrame:
    d = d.assign(grp=np.where(d["cv_dil"].isin(["en", "karisik_baslik"]), "en_cv", "en_disi_cv"))
    v3 = d[d["kol"] == "v3"].set_index(["calisma", "kisi"])
    rows = []
    for (yari, kol, grp), g in d.groupby(["yari", "kol", "grp"]):
        g = g.set_index(["calisma", "kisi"])
        taban = v3.loc[g.index]
        r = {"yari": yari, "kol": kol, "cv_grubu": grp, "n": len(g)}
        for c in ("nDCG@10_b", "nDCG@10", "ihlal@10", "fayda@10", "icerik_dilinde_ilan@10"):
            fark = alt = ust = np.nan
            if (g[c].notna() & taban[c].notna()).sum() > 1:
                fark, alt, ust = M.bootstrap_fark(g[c], taban[c])
            r.update({c: g[c].mean(), f"{c}_fark_v3": fark, f"{c}_fark_ga": f"[{alt:.4f}, {ust:.4f}]"})
        rows.append(r)
    return pd.DataFrame(rows)


def main():
    stops, cfg = siralayici_kur(True).stops, ranker_cfg()
    satirlar = [satir for ad in hazir_dunyalar() for satir in dunya_satirlari(ad, cfg, stops)]
    if not satirlar:
        print("veri yok")
        return
    d = pd.DataFrame(satirlar)
    tablo_yaz(d, BURASI / "kollar_kisi.csv", 4)
    tablo_yaz(kol_ozeti(d), BURASI / "kollar_ozet.csv", 4)
    v3 = d[d["kol"] == "v3"]
    tablo_yaz(pd.crosstab(v3["cv_dil"], v3["cv_lang_tespit"]).reset_index(), BURASI / "cv_dil_tespiti.csv")
    print("Modül H tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
