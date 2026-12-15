"""Module F, letter-listing match L (in the paper's v3, not on the web)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import (  # noqa: E402
    bootstrap_ozet, calisma, gecerli_kisiler, hazir_dunyalar, ilanlar, kisiler, metrik, pkl, tablo_yaz,
)
from cekirdek.metrikler import bootstrap_fark  # noqa: E402
from experiments.metrics import roc_auc  # noqa: E402


def mektup_satirlari(ad):
    konu = {il["link"]: il["dogru"]["konu"] for il in ilanlar(ad)}
    ilan_konu = np.array([konu[link] for link in pkl(calisma(ad) / "ilan_tarafi.pkl")["link"]])
    for k, r in gecerli_kisiler(ad):
        if r["L"] is None:
            continue
        hedef = k["mektup"]["konu"] or k["ana_konu"]
        yield {"calisma": ad, "yari": ad[-1], "cv_dil": k["cv_dil"], "duzey": k["mektup"]["duzey"],
               "auc_mektup_konusu": roc_auc(r["L"], (ilan_konu == hedef).astype(int)),
               "auc_ana_konu": roc_auc(r["L"], (ilan_konu == k["ana_konu"]).astype(int)),
               "L_ort": float(np.mean(r["L"])), "L_sd": float(np.std(r["L"]))}


def ndcg_tablosu(ad) -> pd.DataFrame:
    m = metrik(ad)
    m = m[m["sistem"].isin(["v3_L", "v3_noL"])]
    m = m.pivot_table(index="kisi", columns="sistem", values="nDCG@10_b").dropna()
    duzey = {k["id"]: k["mektup"]["duzey"] for k in kisiler(ad)}
    return m.assign(duzey=m.index.map(duzey), calisma=ad, yari=ad[-1])


def main():
    adlar = hazir_dunyalar()
    s = pd.DataFrame([satir for ad in adlar for satir in mektup_satirlari(ad)])
    if s.empty:
        print("veri yok")
        return
    tablo_yaz(s, BURASI / "L_kisi.csv", 4)
    auc = [{"yari": yari, "duzey": duzey,
            **bootstrap_ozet(g["auc_mektup_konusu"].to_numpy()).add_prefix("auc_").to_dict(),
            "auc_ana_konu_ort": g["auc_ana_konu"].mean(), "L_ort": g["L_ort"].mean(), "L_sd_ort": g["L_sd"].mean()}
           for (yari, duzey), g in s.groupby(["yari", "duzey"])]
    tablo_yaz(pd.DataFrame(auc), BURASI / "L_auc_ozet.csv", 4)
    farklar = []
    for (yari, duzey), g in pd.concat([ndcg_tablosu(ad) for ad in adlar]).groupby(["yari", "duzey"]):
        fark, alt, ust = bootstrap_fark(g["v3_L"], g["v3_noL"])
        farklar.append({"yari": yari, "duzey": duzey, "n": len(g), "fark_v3L_eksi_v3noL": fark,
                        "ga_alt": alt, "ga_ust": ust})
    tablo_yaz(pd.DataFrame(farklar), BURASI / "L_ndcg_farki.csv", 4)
    print("Modül F tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
