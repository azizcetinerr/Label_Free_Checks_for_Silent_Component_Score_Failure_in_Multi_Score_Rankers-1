"""Module D, seeded world: ranks of the listings written for each person among the real listings."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import EKILMIS, calisma, dil_grubu, tablo_yaz  # noqa: E402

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
    d["dil_grubu"] = d["cv_dil"].map(dil_grubu)
    s = d.groupby(["sistem", "dil_grubu", "tur"]).agg(n=("sira", "size"), medyan_sira=("sira", "median"),
                                                      ilk10=("sira", lambda x: (x <= 10).mean()),
                                                      ilk50=("sira", lambda x: (x <= 50).mean())).reset_index()
    tablo_yaz(s, BURASI / "ekilmis_sira.csv", 4)
    p = d[d["tur"] != "rastgele"].pivot_table(index=["calisma", "kisi", "sistem", "dil_grubu"], columns="tur", values="sira").dropna()
    c = ((p["kapsama_1.0"] < p["kapsama_0.6"]).astype(int) + (p["kapsama_0.6"] < p["kapsama_0.3"]).astype(int)
         + (p["kapsama_1.0"] < p["kapsama_0.3"]).astype(int)) / 3
    cc = c.groupby(["sistem", "dil_grubu"]).agg(["mean", "size"]).reset_index()
    tablo_yaz(cc, BURASI / "ekilmis_cift.csv", 4)
    print("Modül D ekilmiş tabloları yazıldı")


if __name__ == "__main__":
    main()
