"""Module I, the hosts' requirements: the system does not see them; how often are they violated in the first 10,
and for whom?

1) violation@10 (v3_noL) by person group, together with the person's own pool base rate (violation rate over all
   listings). If the system is blind to constraints, violation@10 ≈ base rate.
2) Accuracy of the rule-based requirement extractor on synthetic listings (optimistic) and how often requirements
   are written in the real snapshot; a 50-listing table for manual validation (dogrulama_50.csv; to be filled in by
   the author).
3) Separate experimental arm (without touching production code): a filter that drops the listings violating a
   constraint from the v3_noL order, (a) as if all constraints were known (upper bound), (b) with only what the web
   asks the person (age band, residence, English level) + requirements extracted from the listing text by rules
   (realistic arm). Metrics: nDCG@10 (rel), violation@10.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
sys.path.insert(0, str(BURASI))
from analiz_ortak import DUNYA, SAF, bootstrap_ozet, calisma, hazir, ilanlar, kisiler, pkl, tablo_yaz  # noqa: E402
from cekirdek import metrikler as M  # noqa: E402
from istek_cikarici import cikar  # noqa: E402
from ortak import KOK  # noqa: E402
from uret_dunya import CEFR_I  # noqa: E402

sys.path.insert(0, str(KOK / "web_public"))
from katilimci_bilgisi import ESC_RESIDENCE  # noqa: E402


def gruplar(k):
    en = k["diller"].get("en", "")
    return {"yas_31_arti": k["yas"] >= 31, "esc_disi_ikamet": k["ikamet"] not in ESC_RESIDENCE,
            "ingilizce_B1_alti": CEFR_I.get(en, -1) < CEFR_I["B1"], "ehliyetsiz": not k["ehliyet"],
            "tr_icerik": k["cv_dil"] == "tr_icerik", "hepsi": True}


def gercekci_ihlal(k, cik, son_basvuru_gecmis):
    """Person data known to the web + requirement extracted from the text -> predicted violation (rule)."""
    ih = False
    if cik["yas_araligi"]:
        a, u = cik["yas_araligi"]
        ih |= k["yas"] < a or (u is not None and k["yas"] > u)
    ih |= k["ikamet"] not in ESC_RESIDENCE
    if "en" in cik["dil_istekleri"]:
        ih |= CEFR_I.get(k["diller"].get("en", ""), -1) < CEFR_I.get(cik["dil_istekleri"]["en"], 0)
    return ih or son_basvuru_gecmis


def main():
    # --- 2) extractor accuracy (synthetic) ---
    dog = []
    for il in ilanlar(SAF[0]) + ilanlar(SAF[1]):
        d, c = il["dogru"], cikar(il["full_description"])
        dog.append({"metin_dili": d["metin_dili"], "uslup": d["uslup"],
                    "yas_dogru": c["yas_araligi"] == d["yas_araligi"],
                    "dil_dogru": c["dil_istekleri"] == d["dil_istekleri"],
                    "ehliyet_dogru": c["ehliyet_gerekli"] == d["ehliyet_gerekli"]})
    dg = pd.DataFrame(dog)
    tablo_yaz(dg.groupby("metin_dili")[["yas_dogru", "dil_dogru", "ehliyet_dogru"]].mean().reset_index(),
              BURASI / "cikarici_sentetik_dogruluk.csv")
    # real snapshot
    g = pd.read_pickle(KOK / "IP1_output_listings_with_skills.pkl").drop_duplicates("link").reset_index(drop=True)
    gc = [cikar(str(t or "")) for t in g["full_description"]]
    gs = pd.DataFrame({"link": g["link"], "yas": [c["yas_araligi"] for c in gc],
                       "dil": [c["dil_istekleri"] for c in gc], "ehliyet": [c["ehliyet_gerekli"] for c in gc],
                       "yapilandirilmis_son_basvuru": g["application_deadline"].notna()})
    tablo_yaz(pd.DataFrame([{"n_ilan": len(gs), "yas_yazili": gs["yas"].notna().mean(),
                             "dil_duzeyi_yazili": gs["dil"].map(bool).mean(), "ehliyet_yazili": gs["ehliyet"].mean(),
                             "yapilandirilmis_son_basvuru": gs["yapilandirilmis_son_basvuru"].mean()}]),
              BURASI / "gercek_istek_sikligi.csv")
    ornek = gs.sample(50, random_state=2026)
    ornek.assign(aciklama=g.set_index("link").loc[ornek["link"], "full_description"].str[:3000].to_numpy(),
                 elle_yas="", elle_dil="", elle_ehliyet="").to_csv(BURASI / "dogrulama_50.csv", index=False)

    # --- 1) and 3) ---
    sat, kol = [], []
    for ad in SAF:
        if not hazir(ad):
            continue
        sr = pkl(calisma(ad) / "siralar.pkl")
        links = sr["link"]
        il = {x["link"]: x for x in ilanlar(ad)}
        cik = {l: cikar(il[l]["full_description"]) for l in links}
        son_gecmis = np.array([il[l]["dogru"]["son_basvuru"] < 0 for l in links])
        u = pd.read_parquet(DUNYA / ad / "uyum_dogru.parquet")
        u_gr = dict(tuple(u.groupby("kisi")))
        for k in kisiler(ad):
            if k["id"] not in sr["siralar"]:
                continue
            uu = u_gr[k["id"]].set_index("ilan").reindex(links)
            ih = (uu["n_ihlal"] > 0).to_numpy()
            rel = uu["rel"].to_numpy()
            o = sr["siralar"][k["id"]]["v3_noL"]
            gr = gruplar(k)
            sat.append({"calisma": ad, "yari": ad[-1], "kisi": k["id"], **gr, "ihlal@10": float(ih[o[:10]].mean()),
                        "taban_ihlal": float(ih.mean()),
                        **{f"ihlal@10_{t}": float(np.array([t in s.split(",") for s in uu["kisit_ihlali"].fillna("")])[o[:10]].mean())
                           for t in ("yas", "ikamet", "dil", "tarih", "son_basvuru", "ehliyet")}})
            # filter arms (within the first 100; left short if there are not enough)
            tahmin = np.array([gercekci_ihlal(k, cik[l], s) for l, s in zip(links, son_gecmis)])
            for ad_kol, maske in (("v3_noL", np.zeros(len(links), bool)), ("filtre_ust_sinir", ih), ("filtre_gercekci", tahmin)):
                oo = [i for i in o if not maske[i]]
                kol.append({"calisma": ad, "yari": ad[-1], "kisi": k["id"], "kol": ad_kol, "tr_icerik": gr["tr_icerik"],
                            "nDCG@10_rel": M.ndcg(np.array(oo, dtype=int), rel, 10), "ihlal@10": float(ih[oo[:10]].mean()) if oo else np.nan})
    s = pd.DataFrame(sat)
    if s.empty:
        print("veri yok (yalnız çıkarıcı tabloları yazıldı)")
        return
    tablo_yaz(s, BURASI / "ihlal_kisi.csv", 4)
    rows = []
    for gname in ("hepsi", "yas_31_arti", "esc_disi_ikamet", "ingilizce_B1_alti", "ehliyetsiz", "tr_icerik"):
        for y, h in s[s[gname]].groupby("yari"):
            rows.append({"grup": gname, "yari": y, "n_kisi": len(h),
                         **{f"ihlal@10_{k}": v for k, v in bootstrap_ozet(h["ihlal@10"].to_numpy()).items() if k != "n"},
                         "taban_ihlal_ort": h["taban_ihlal"].mean(),
                         "fark_ihlal10_eksi_taban": (h["ihlal@10"] - h["taban_ihlal"]).mean()})
    tablo_yaz(pd.DataFrame(rows), BURASI / "ihlal_grup_ozet.csv", 4)
    kk = pd.DataFrame(kol)
    tablo_yaz(kk.groupby(["kol", "yari"]).agg(n=("kisi", "size"), nDCG10_rel=("nDCG@10_rel", "mean"),
                                             ihlal10=("ihlal@10", "mean")).reset_index(), BURASI / "filtre_kollari.csv", 4)
    print("Modül I tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
