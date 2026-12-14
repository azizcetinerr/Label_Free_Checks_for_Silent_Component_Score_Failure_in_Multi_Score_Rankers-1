"""Module D (matching, pure world) and G (ablation, MMR), from the metrik_kisi.csv files.

Primary: nDCG@10 (rel_beceri), column `nDCG@10_b`. Groups: CV content language (en, tr_icerik, es, de, karisik_baslik).
Outputs: D_sistem_ozet.csv (system x language x half: mean + 95% CI + seed means), D_farklar.csv (v3_noL − baseline,
paired), G_varyant_farklari.csv, G_mmr_egrisi.csv, karar.csv (decision rule of ANALIZ_PLANI §4).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import SAF, bootstrap_ozet, hazir, metrik, tablo_yaz  # noqa: E402
from cekirdek.metrikler import bootstrap_fark  # noqa: E402

TABAN = ["rastgele", "populerlik", "bm25", "tfidf", "yogun", "orakl"]


def karar(fark_df, deger="ort", alt="ga_alt", ust="ga_ust", yon=+1):
    """For each (comparison, language): in how many seed-half cells the direction holds and the CI excludes zero."""
    out = []
    for key, g in fark_df.groupby(["karsilastirma", "cv_dil"]):
        hucre = g[g["tohum"] != "hepsi"]
        ayni_yon = (np.sign(hucre[deger]) == yon).sum()
        yari_yon = {y: np.sign(h[deger].mean()) == yon for y, h in hucre.groupby("yari")}
        top = g[g["tohum"] == "hepsi"]
        dislar = {r["yari"]: (r[alt] > 0) if yon > 0 else (r[ust] < 0) for _, r in top.iterrows()}
        if all(dislar.values()) and ayni_yon >= 0.8 * len(hucre) and all(yari_yon.values()):
            k = "destekleniyor"
        elif len(set(yari_yon.values())) > 1 or len(set(dislar.values())) > 1:
            k = "şablona bağlı"
        else:
            k = "desteklenmiyor/belirsiz"
        out.append({"karsilastirma": key[0], "cv_dil": key[1], "hucre_ayni_yon": f"{ayni_yon}/{len(hucre)}",
                    "karar": k})
    return pd.DataFrame(out)


def main():
    ads = [a for a in SAF if hazir(a)]
    if not ads:
        print("veri yok")
        return
    m = pd.concat([metrik(a) for a in ads])
    m = m[m["sistem"] != "HATA"]
    metr = ["nDCG@10_b", "P@10_b", "P@10_rel3_b", "Recall@10_b", "Recall@50_b", "MRR_b", "Hit@10_b",
            "nDCG@10", "ihlal@10", "ILD@10"]
    oz = []
    for (s, dil, y), g in m.groupby(["sistem", "cv_dil", "yari"]):
        r = {"sistem": s, "cv_dil": dil, "yari": y, "n_kisi": len(g)}
        for c in metr:
            b = bootstrap_ozet(g[c].to_numpy())
            r[c] = b["ort"]
            if c == "nDCG@10_b":
                r["nDCG@10_b_ga"] = f"[{b['ga_alt']:.3f}, {b['ga_ust']:.3f}]"
                r["nDCG@10_b_tohumlar"] = list(g.groupby("tohum")[c].mean().round(3))
                r["tohum_sd"] = float(g.groupby("tohum")[c].mean().std())
        oz.append(r)
    tablo_yaz(pd.DataFrame(oz), BURASI / "D_sistem_ozet.csv", 4)

    pv = m.pivot_table(index=["calisma", "tohum", "yari", "kisi", "cv_dil"], columns="sistem", values="nDCG@10_b").reset_index()
    fark = []
    sistemler = [c for c in pv.columns if c not in ("calisma", "tohum", "yari", "kisi", "cv_dil")]
    for s in sistemler:
        if s == "v3_noL":
            continue
        tur = "D" if s in TABAN else "G"
        for (dil, y), g in pv.groupby(["cv_dil", "yari"]):
            for t, h in list(g.groupby("tohum")) + [("hepsi", g)]:
                o, lo, hi = bootstrap_fark(h["v3_noL"], h[s])
                fark.append({"tur": tur, "karsilastirma": f"v3_noL - {s}", "cv_dil": dil, "yari": y, "tohum": t,
                             "ort": o, "ga_alt": lo, "ga_ust": hi, "n": int(h[[s, "v3_noL"]].notna().all(axis=1).sum())})
    f = pd.DataFrame(fark)
    tablo_yaz(f[f["tur"] == "D"], BURASI / "D_farklar.csv", 4)
    tablo_yaz(f[f["tur"] == "G"], BURASI / "G_varyant_farklari.csv", 4)
    k = karar(f[f["tur"] == "D"])
    tablo_yaz(k, BURASI / "D_karar.csv")
    # MMR curve
    mmr = m[m["sistem"].str.startswith("v3_noL_mmr=") | (m["sistem"] == "v3_noL") | (m["sistem"] == "v3_noL_mmrsiz")].copy()
    mmr["lambda"] = mmr["sistem"].map(lambda s: 0.7 if s == "v3_noL" else 1.0 if s == "v3_noL_mmrsiz" else float(s.split("=")[1]))
    eg = mmr[mmr["cv_dil"] == "en"].groupby(["lambda", "yari"]).agg(nDCG10_b=("nDCG@10_b", "mean"), ILD10=("ILD@10", "mean"),
                                                                   n=("kisi", "size")).reset_index()
    tablo_yaz(eg, BURASI / "G_mmr_egrisi.csv", 4)
    print("Modül D/G tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
