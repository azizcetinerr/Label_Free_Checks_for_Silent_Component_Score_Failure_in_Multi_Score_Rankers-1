"""Module F, letter-listing match L (in the paper's v3, not on the web).

AUC: per person, how well L separates "main topic of the listing = topic of the letter" (letter level high/medium/
irrelevant). Generic template letters have no topic: AUC of L for the listings of the person's main topic
(≈ 0.5 expected) and the mean level of L (inflation). v3_L − v3_noL nDCG@10 (rel_beceri) difference by letter level.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import SAF, bootstrap_ozet, calisma, hazir, ilanlar, kayitlar, kisiler, metrik, pkl, tablo_yaz  # noqa: E402
from cekirdek.metrikler import bootstrap_fark  # noqa: E402
from experiments.metrics import roc_auc  # noqa: E402


def main():
    sat = []
    fark = []
    for ad in SAF:
        if not hazir(ad):
            continue
        it = pkl(calisma(ad) / "ilan_tarafi.pkl")
        konu = {il["link"]: il["dogru"]["konu"] for il in ilanlar(ad)}
        ik = np.array([konu[l] for l in it["link"]])
        kay = kayitlar(ad)
        for k in kisiler(ad):
            r = kay.get(k["id"])
            if r is None or r.get("hata") or r["L"] is None:
                continue
            d = k["mektup"]["duzey"]
            hedef = k["mektup"]["konu"] or k["ana_konu"]
            y = (ik == hedef).astype(int)
            sat.append({"calisma": ad, "yari": ad[-1], "cv_dil": k["cv_dil"], "duzey": d,
                        "auc_mektup_konusu": roc_auc(r["L"], y), "auc_ana_konu": roc_auc(r["L"], (ik == k["ana_konu"]).astype(int)),
                        "L_ort": float(np.mean(r["L"])), "L_sd": float(np.std(r["L"]))})
        m = metrik(ad)
        m = m[m["sistem"].isin(["v3_L", "v3_noL"])].pivot_table(index="kisi", columns="sistem", values="nDCG@10_b").dropna()
        dz = {k["id"]: k["mektup"]["duzey"] for k in kisiler(ad)}
        fark.append(m.assign(duzey=m.index.map(dz), calisma=ad, yari=ad[-1]))
    s = pd.DataFrame(sat)
    if s.empty:
        print("veri yok")
        return
    tablo_yaz(s, BURASI / "L_kisi.csv", 4)
    oz = []
    for (y, d), g in s.groupby(["yari", "duzey"]):
        oz.append({"yari": y, "duzey": d, **{f"auc_{k}": v for k, v in bootstrap_ozet(g["auc_mektup_konusu"].to_numpy()).items()},
                   "auc_ana_konu_ort": g["auc_ana_konu"].mean(), "L_ort": g["L_ort"].mean(), "L_sd_ort": g["L_sd"].mean()})
    tablo_yaz(pd.DataFrame(oz), BURASI / "L_auc_ozet.csv", 4)
    f = pd.concat(fark)
    fo = []
    for (y, d), g in f.groupby(["yari", "duzey"]):
        o, lo, hi = bootstrap_fark(g["v3_L"], g["v3_noL"])
        fo.append({"yari": y, "duzey": d, "n": len(g), "fark_v3L_eksi_v3noL": o, "ga_alt": lo, "ga_ust": hi})
    tablo_yaz(pd.DataFrame(fo), BURASI / "L_ndcg_farki.csv", 4)
    print("Modül F tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
