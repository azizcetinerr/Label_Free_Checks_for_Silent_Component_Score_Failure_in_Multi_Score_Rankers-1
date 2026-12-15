"""Modules D and G: matching quality, ablation and MMR on the pure worlds."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import bootstrap_ozet, hazir_dunyalar, metrik, tablo_yaz  # noqa: E402
from cekirdek.metrikler import bootstrap_fark  # noqa: E402

TABAN = ["rastgele", "populerlik", "bm25", "tfidf", "yogun", "orakl"]
METRIKLER = ["nDCG@10_b", "P@10_b", "P@10_rel3_b", "Recall@10_b", "Recall@50_b", "MRR_b", "Hit@10_b",
             "nDCG@10", "ihlal@10", "ILD@10"]


def karar(fark_df, deger="ort", alt="ga_alt", ust="ga_ust", yon=+1):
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


def sistem_ozeti(m) -> pd.DataFrame:
    rows = []
    for (sistem, dil, yari), g in m.groupby(["sistem", "cv_dil", "yari"]):
        r = {"sistem": sistem, "cv_dil": dil, "yari": yari, "n_kisi": len(g)}
        for c in METRIKLER:
            b = bootstrap_ozet(g[c].to_numpy())
            r[c] = b["ort"]
            if c == "nDCG@10_b":
                tohumlar = g.groupby("tohum")[c].mean()
                r["nDCG@10_b_ga"] = f"[{b['ga_alt']:.3f}, {b['ga_ust']:.3f}]"
                r["nDCG@10_b_tohumlar"] = list(tohumlar.round(3))
                r["tohum_sd"] = float(tohumlar.std())
        rows.append(r)
    return pd.DataFrame(rows)


def sistem_farklari(m) -> pd.DataFrame:
    anahtar = ["calisma", "tohum", "yari", "kisi", "cv_dil"]
    pv = m.pivot_table(index=anahtar, columns="sistem", values="nDCG@10_b").reset_index()
    rows = []
    for s in pv.columns.difference([*anahtar, "v3_noL"], sort=False):
        for (dil, yari), g in pv.groupby(["cv_dil", "yari"]):
            for tohum, h in [*g.groupby("tohum"), ("hepsi", g)]:
                fark, alt, ust = bootstrap_fark(h["v3_noL"], h[s])
                rows.append({"tur": "D" if s in TABAN else "G", "karsilastirma": f"v3_noL - {s}", "cv_dil": dil,
                             "yari": yari, "tohum": tohum, "ort": fark, "ga_alt": alt, "ga_ust": ust,
                             "n": int(h[[s, "v3_noL"]].notna().all(axis=1).sum())})
    return pd.DataFrame(rows)


def mmr_egrisi(m) -> pd.DataFrame:
    lam = {"v3_noL": 0.7, "v3_noL_mmrsiz": 1.0}
    lam.update({s: float(s.split("=")[1]) for s in m["sistem"].unique() if s.startswith("v3_noL_mmr=")})
    mmr = m[m["sistem"].isin(lam) & (m["cv_dil"] == "en")]
    return mmr.assign(**{"lambda": mmr["sistem"].map(lam)}).groupby(["lambda", "yari"]).agg(
        nDCG10_b=("nDCG@10_b", "mean"), ILD10=("ILD@10", "mean"), n=("kisi", "size")).reset_index()


def main():
    adlar = hazir_dunyalar()
    if not adlar:
        print("veri yok")
        return
    m = pd.concat([metrik(ad) for ad in adlar])
    m = m[m["sistem"] != "HATA"]
    tablo_yaz(sistem_ozeti(m), BURASI / "D_sistem_ozet.csv", 4)
    f = sistem_farklari(m)
    tablo_yaz(f[f["tur"] == "D"], BURASI / "D_farklar.csv", 4)
    tablo_yaz(f[f["tur"] == "G"], BURASI / "G_varyant_farklari.csv", 4)
    tablo_yaz(karar(f[f["tur"] == "D"]), BURASI / "D_karar.csv")
    tablo_yaz(mmr_egrisi(m), BURASI / "G_mmr_egrisi.csv", 4)
    print("Modül D/G tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
