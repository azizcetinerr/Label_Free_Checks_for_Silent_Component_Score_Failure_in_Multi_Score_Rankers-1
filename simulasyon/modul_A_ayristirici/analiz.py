"""Module A, parser: which CV sections reach the system, and what does the loss cost?

Inputs: pure worlds (kisiler.jsonl), ayristirma.jsonl of the main runs, metrik_kisi.csv (parsed and _tam).
Outputs (this folder): bolum_geri_kazanim.csv, beceri_kaybi.csv, baslik_alarmi.csv, kayip_bedeli.csv,
kayip_bedeli_ozet.csv.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import SAF, bootstrap_ozet, calisma, hazir, kisiler, metrik, tablo_yaz  # noqa: E402
from ortak import jsonl_oku  # noqa: E402

import sablonlar_metin as SM  # noqa: E402


def main():
    bolum, beceri, alarm, bedel = [], [], [], []
    for ad in SAF:
        if not (calisma(ad) / "ayristirma.jsonl").exists():
            continue
        ayr = {r["id"]: r for r in jsonl_oku(calisma(ad) / "ayristirma.jsonl")}
        for k in kisiler(ad):
            if k["id"] not in ayr:
                continue
            r = ayr[k["id"]]
            alarm.append({"calisma": ad, "cv_dil": k["cv_dil"], "hata": r["hata"] is not None})
            satirlar = set(r["metin"].splitlines())
            ulasan = defaultdict(bool)
            for o in k["ogeler"]:
                ok = o["metin"] in satirlar
                bolum.append({"calisma": ad, "cv_dil": k["cv_dil"], "bolum": o["bolum"], "ulasti": ok,
                              "karakter": len(o["metin"])})
                for u in o["beceriler"]:
                    ulasan[u] |= ok
            for u, b in k["beceriler"].items():
                yer = sorted({o["bolum"] for o in k["ogeler"] if u in o["beceriler"]})
                beceri.append({"calisma": ad, "cv_dil": k["cv_dil"], "mod": b["mod"], "yerler": "+".join(yer),
                               "ortuk_yer": k["ortuk_yer"].get(u, ""), "ulasti": bool(ulasan[u])})
    b = pd.DataFrame(bolum)
    ok_dil = b[b["cv_dil"].isin(["en", "tr_icerik", "es", "de"])]
    t1 = ok_dil.groupby("bolum").apply(lambda g: pd.Series({
        "oge": len(g), "ulasan_oge_orani": g["ulasti"].mean(),
        "ulasan_karakter_orani": g.loc[g["ulasti"], "karakter"].sum() / g["karakter"].sum()})).reset_index()
    t1["ayristirici_okuyor"] = t1["bolum"].isin(SM.AYRISTIRICININ_OKUDUGU)
    tablo_yaz(t1, BURASI / "bolum_geri_kazanim.csv")
    tablo_yaz(b.groupby("cv_dil").apply(lambda g: pd.Series({
        "karakter_orani": g.loc[g["ulasti"], "karakter"].sum() / g["karakter"].sum()})).reset_index(),
        BURASI / "karakter_orani_dil.csv")

    bc = pd.DataFrame(beceri)
    bc_ok = bc[bc["cv_dil"].isin(["en", "tr_icerik", "es", "de"])]
    t2 = pd.concat([
        bc_ok.groupby("mod")["ulasti"].agg(["size", "mean"]).reset_index().rename(columns={"mod": "kirilim"}).assign(tur="mod"),
        bc_ok[bc_ok["mod"] == "ortuk"].groupby("ortuk_yer")["ulasti"].agg(["size", "mean"]).reset_index()
        .rename(columns={"ortuk_yer": "kirilim"}).assign(tur="yalniz_ortuk_cumle_yeri"),
        pd.DataFrame([{"kirilim": "hepsi", "size": len(bc_ok), "mean": bc_ok["ulasti"].mean(), "tur": "hepsi"}]),
    ]).rename(columns={"size": "n_beceri", "mean": "ulasan_orani"})
    tablo_yaz(t2, BURASI / "beceri_kaybi.csv")

    al = pd.DataFrame(alarm).groupby("cv_dil")["hata"].agg(["size", "mean"]).reset_index() \
        .rename(columns={"size": "n_cv", "mean": "hata_orani"})
    al["baslik"] = al["cv_dil"].map({"tr_tam": "TR", "karisik_baslik": "karışık"}).fillna("EN")
    tablo_yaz(al, BURASI / "baslik_alarmi.csv")

    for ad in SAF:
        if not (hazir(ad) and hazir(ad + "_tam")):
            continue
        m1 = metrik(ad)
        m2 = metrik(ad + "_tam")
        m1 = m1[m1["sistem"] == "v3_noL"][["kisi", "cv_dil", "nDCG@10_b", "nDCG@10"]]
        m2 = m2[m2["sistem"] == "v3_noL"][["kisi", "nDCG@10_b", "nDCG@10"]]
        j = m1.merge(m2, on="kisi", suffixes=("_ayr", "_tam"))
        j["fark_b"] = j["nDCG@10_b_tam"] - j["nDCG@10_b_ayr"]
        bedel.append(j.assign(calisma=ad, tohum=int(ad[5]), yari=ad[-1]))
    if bedel:
        be = pd.concat(bedel)
        tablo_yaz(be, BURASI / "kayip_bedeli.csv", 4)
        oz = []
        for (y, dil), g in be.groupby(["yari", "cv_dil"]):
            oz.append({"yari": y, "cv_dil": dil, **bootstrap_ozet(g["fark_b"].to_numpy()).to_dict(),
                       "ayr_ort": g["nDCG@10_b_ayr"].mean(), "tam_ort": g["nDCG@10_b_tam"].mean(),
                       "tohum_ort_fark": list(g.groupby("tohum")["fark_b"].mean().round(3))})
        tablo_yaz(pd.DataFrame(oz), BURASI / "kayip_bedeli_ozet.csv", 4)
    print("Modül A tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
