"""Module D, seeded real world: each person gets the 904 real listings + 5 listings written for them (skill coverage
1.0 / 0.6 / 0.3 + 2 random; uret_dunya.ekilmis_ilanlar). Measures: rank of the seeded listing among 909 (median,
first-10 share) and the share of correctly ordered pairs (1.0 < 0.6 < 0.3 order; 3 pairs).
Outputs: ekilmis_sira.csv, ekilmis_cift.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import EKILMIS, calisma, tablo_yaz  # noqa: E402

SISTEM = ["v3_noL", "yalniz_M", "bm25", "tfidf", "yogun", "rastgele", "populerlik"]
TUR = {0: "kapsama_1.0", 1: "kapsama_0.6", 2: "kapsama_0.3", 3: "rastgele", 4: "rastgele"}


def main():
    parcalar = []
    for ad in EKILMIS:
        y = calisma(ad) / "ekilen.csv"
        if y.exists():
            parcalar.append(pd.read_csv(y).assign(calisma=ad))
    d = pd.concat(parcalar)
    d = d[d["sistem"].isin(SISTEM)]
    d["tur"] = d["ilan"].str.extract(r"/(\d+)_")[0].astype(int).mod(10).map(TUR)
    d["dil_grubu"] = d["cv_dil"].map(lambda x: "en" if x in ("en", "karisik_baslik") else ("tr" if x.startswith("tr") else "es_de"))
    s = d.groupby(["sistem", "dil_grubu", "tur"]).agg(n=("sira", "size"), medyan_sira=("sira", "median"),
                                                      ilk10=("sira", lambda x: (x <= 10).mean()),
                                                      ilk50=("sira", lambda x: (x <= 50).mean())).reset_index()
    tablo_yaz(s, BURASI / "ekilmis_sira.csv", 4)
    p = d[d["tur"] != "rastgele"].pivot_table(index=["calisma", "kisi", "sistem", "dil_grubu"], columns="tur", values="sira").dropna()
    c = ((p["kapsama_1.0"] < p["kapsama_0.6"]).astype(int) + (p["kapsama_0.6"] < p["kapsama_0.3"]).astype(int)
         + (p["kapsama_1.0"] < p["kapsama_0.3"]).astype(int)) / 3
    cc = c.rename("dogru_cift_orani").reset_index().groupby(["sistem", "dil_grubu"])["dogru_cift_orani"].agg(["mean", "size"]).reset_index()
    tablo_yaz(cc, BURASI / "ekilmis_cift.csv", 4)
    print("Modül D ekilmiş tabloları yazıldı")


if __name__ == "__main__":
    main()
