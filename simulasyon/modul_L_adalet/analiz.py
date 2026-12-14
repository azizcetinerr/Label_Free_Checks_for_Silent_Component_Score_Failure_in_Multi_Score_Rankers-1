"""Module L, fairness. User side: differences between groups in nDCG@10 (rel_beceri) and mean first-10 utility (W1).
Listing side: exposure (first 10, 1/log2(1+r)) by country, topic, organization, text language and description length,
exposure Gini, share of listings never shown in a first 10, merit-based exposure = exposure share / oracle
(rel_beceri) exposure share.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import DUNYA, SAF, bootstrap_ozet, calisma, hazir, ilanlar, kayitlar, kisiler, metrik, pkl, tablo_yaz  # noqa: E402
from cekirdek import metrikler as M  # noqa: E402
from cekirdek.fayda import fayda  # noqa: E402
from ortak import KOK  # noqa: E402

sys.path.insert(0, str(KOK / "web_public"))
from katilimci_bilgisi import ESC_RESIDENCE  # noqa: E402


def main():
    kul, ilan_sat, ozet = [], [], []
    for ad in SAF:
        if not hazir(ad):
            continue
        sr = pkl(calisma(ad) / "siralar.pkl")
        links = sr["link"]
        n = len(links)
        kay = kayitlar(ad)
        u = pd.read_parquet(DUNYA / ad / "uyum_dogru.parquet")
        u_gr = dict(tuple(u.groupby("kisi")))
        m = metrik(ad).set_index(["kisi", "sistem"])
        siralar_v3, siralar_or = [], []
        for k in kisiler(ad):
            if k["id"] not in sr["siralar"]:
                continue
            o = sr["siralar"][k["id"]]["v3_noL"]
            uu = u_gr[k["id"]].set_index("ilan").reindex(links)
            f = fayda(uu)
            siralar_v3.append(o)
            siralar_or.append(sr["siralar"][k["id"]]["orakl"])
            n_acik = sum(b["mod"] != "ortuk" for b in k["beceriler"].values())
            kul.append({"calisma": ad, "yari": ad[-1], "kisi": k["id"], "cv_dil": k["cv_dil"],
                        "az_acik_beceri": n_acik <= 2, "cok_acik_beceri": n_acik >= 5,
                        "kisa_cv": len(kay[k["id"]]["paragraflar"]) <= 5, "esc_disi": k["ikamet"] not in ESC_RESIDENCE,
                        "yas_26_30": 26 <= k["yas"] <= 30, "nDCG@10_b": m.loc[(k["id"], "v3_noL"), "nDCG@10_b"],
                        "fayda@10": float(f[o[:10]].mean()), "fayda@10_orakl": float(np.sort(f)[::-1][:10].mean())})
        e = M.maruziyet(siralar_v3, n)
        eo = M.maruziyet(siralar_or, n)
        il = {x["link"]: x for x in ilanlar(ad)}
        uz = pd.qcut([len(il[l]["full_description"]) for l in links], 4, labels=["Q1", "Q2", "Q3", "Q4"])
        for i, l in enumerate(links):
            d = il[l]["dogru"]
            ilan_sat.append({"calisma": ad, "yari": ad[-1], "ilan": l, "ulke": d["ulke"], "konu": d["konu"],
                             "kurum": il[l]["organization_name"], "metin_dili": d["metin_dili"], "uzunluk": uz[i],
                             "exposure": e[i], "exposure_orakl": eo[i]})
        ozet.append({"calisma": ad, "yari": ad[-1], "gini_v3": M.gini(e), "gini_orakl": M.gini(eo),
                     "hic_gorunmeyen_v3": float((e == 0).mean()), "hic_gorunmeyen_orakl": float((eo == 0).mean()),
                     "katalog_kapsama_v3": M.katalog_kapsama(siralar_v3, n), "katalog_kapsama_orakl": M.katalog_kapsama(siralar_or, n)})
    if not kul:
        print("veri yok")
        return
    k = pd.DataFrame(kul)
    tablo_yaz(k, BURASI / "kullanici.csv", 4)
    rows = []
    gruplar = {"cv_dil=" + d: k["cv_dil"] == d for d in k["cv_dil"].unique()}
    gruplar.update({g: k[g] for g in ("az_acik_beceri", "cok_acik_beceri", "kisa_cv", "esc_disi", "yas_26_30")})
    for g, mask in gruplar.items():
        for y in ("A", "B"):
            h = k[mask & (k["yari"] == y)]
            if len(h) == 0:
                continue
            for c in ("nDCG@10_b", "fayda@10"):
                b = bootstrap_ozet(h[c].to_numpy())
                rows.append({"grup": g, "yari": y, "metrik": c, **b.to_dict(),
                             "grup_disi_ort": k[~mask & (k["yari"] == y)][c].mean()})
    tablo_yaz(pd.DataFrame(rows), BURASI / "kullanici_grup.csv", 4)
    tablo_yaz(pd.DataFrame(ozet), BURASI / "exposure_ozet.csv", 4)
    i = pd.DataFrame(ilan_sat)
    tablo_yaz(i, BURASI / "ilan_exposure.csv", 4)
    out = []
    for kir in ("ulke", "konu", "metin_dili", "uzunluk"):
        g = i.groupby(["yari", kir], observed=True).agg(n_ilan=("ilan", "size"), exposure=("exposure", "sum"),
                                                         exposure_orakl=("exposure_orakl", "sum"),
                                                         hic_gorunmeyen=("exposure", lambda x: (x == 0).mean())).reset_index()
        tot = i.groupby("yari")[["exposure", "exposure_orakl"]].sum()
        g["exposure_payi"] = g["exposure"] / g["yari"].map(tot["exposure"])
        g["orakl_payi"] = g["exposure_orakl"] / g["yari"].map(tot["exposure_orakl"])
        g["liyakat_orani"] = g["exposure_payi"] / g["orakl_payi"].replace(0, np.nan)
        out.append(g.rename(columns={kir: "deger"}).assign(kirilim=kir))
    tablo_yaz(pd.concat(out), BURASI / "ilan_grup_exposure.csv", 4)
    print("Modül L tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
