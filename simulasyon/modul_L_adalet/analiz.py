"""Module L, fairness: quality by user group and exposure by listing group."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import (  # noqa: E402
    bootstrap_ozet, calisma, hazir_dunyalar, ilanlar, kayitlar, kisiler, metrik, pkl, tablo_yaz, uyum_tablolari,
)
from cekirdek import metrikler as M  # noqa: E402
from cekirdek.fayda import fayda  # noqa: E402
from ortak import KOK  # noqa: E402

sys.path.insert(0, str(KOK / "web_public"))
from katilimci_bilgisi import ESC_RESIDENCE  # noqa: E402


def kisi_satiri(k, n_paragraf, sira, f, ndcg) -> dict:
    n_acik = sum(b["mod"] != "ortuk" for b in k["beceriler"].values())
    return {"kisi": k["id"], "cv_dil": k["cv_dil"], "az_acik_beceri": n_acik <= 2, "cok_acik_beceri": n_acik >= 5,
            "kisa_cv": n_paragraf <= 5, "esc_disi": k["ikamet"] not in ESC_RESIDENCE,
            "yas_26_30": 26 <= k["yas"] <= 30, "nDCG@10_b": ndcg, "fayda@10": float(f[sira[:10]].mean()),
            "fayda@10_orakl": float(np.sort(f)[::-1][:10].mean())}


def dunya_kisileri(ad, sr) -> list:
    kimlik = {"calisma": ad, "yari": ad[-1]}
    kay = kayitlar(ad)
    ndcg = metrik(ad).set_index(["kisi", "sistem"])["nDCG@10_b"]
    uyum_tablosu = uyum_tablolari(ad, sr["link"])
    return [{**kimlik, **kisi_satiri(k, len(kay[k["id"]]["paragraflar"]), sr["siralar"][k["id"]]["v3_noL"],
                                     fayda(uyum_tablosu(k["id"])), ndcg[(k["id"], "v3_noL")])}
            for k in kisiler(ad) if k["id"] in sr["siralar"]]


def dunya_exposure(ad, sr):
    links, n = sr["link"], len(sr["link"])
    v3, orakl = ([s[sistem] for s in sr["siralar"].values()] for sistem in ("v3_noL", "orakl"))
    e, eo = M.maruziyet(v3, n), M.maruziyet(orakl, n)
    il = {x["link"]: x for x in ilanlar(ad)}
    uzunluk = pd.qcut([len(il[link]["full_description"]) for link in links], 4, labels=["Q1", "Q2", "Q3", "Q4"])
    dogru = [il[link]["dogru"] for link in links]
    tablo = pd.DataFrame({"calisma": ad, "yari": ad[-1], "ilan": links, "ulke": [d["ulke"] for d in dogru],
                          "konu": [d["konu"] for d in dogru], "kurum": [il[link]["organization_name"] for link in links],
                          "metin_dili": [d["metin_dili"] for d in dogru], "uzunluk": list(uzunluk),
                          "exposure": e, "exposure_orakl": eo})
    ozet = {"calisma": ad, "yari": ad[-1], "gini_v3": M.gini(e), "gini_orakl": M.gini(eo),
            "hic_gorunmeyen_v3": float((e == 0).mean()), "hic_gorunmeyen_orakl": float((eo == 0).mean()),
            "katalog_kapsama_v3": M.katalog_kapsama(v3, n), "katalog_kapsama_orakl": M.katalog_kapsama(orakl, n)}
    return tablo, ozet


def kullanici_gruplari(k) -> pd.DataFrame:
    gruplar = {"cv_dil=" + d: k["cv_dil"] == d for d in k["cv_dil"].unique()}
    gruplar.update({g: k[g] for g in ("az_acik_beceri", "cok_acik_beceri", "kisa_cv", "esc_disi", "yas_26_30")})
    rows = []
    for grup, maske in gruplar.items():
        for yari in ("A", "B"):
            icinde, disinda = k[maske & (k["yari"] == yari)], k[~maske & (k["yari"] == yari)]
            if len(icinde):
                rows += [{"grup": grup, "yari": yari, "metrik": c, **bootstrap_ozet(icinde[c].to_numpy()).to_dict(),
                          "grup_disi_ort": disinda[c].mean()} for c in ("nDCG@10_b", "fayda@10")]
    return pd.DataFrame(rows)


def ilan_gruplari(i) -> pd.DataFrame:
    toplam = i.groupby("yari")[["exposure", "exposure_orakl"]].sum()
    out = []
    for kir in ("ulke", "konu", "metin_dili", "uzunluk"):
        g = i.groupby(["yari", kir], observed=True).agg(
            n_ilan=("ilan", "size"), exposure=("exposure", "sum"), exposure_orakl=("exposure_orakl", "sum"),
            hic_gorunmeyen=("exposure", lambda x: (x == 0).mean())).reset_index()
        g["exposure_payi"] = g["exposure"] / g["yari"].map(toplam["exposure"])
        g["orakl_payi"] = g["exposure_orakl"] / g["yari"].map(toplam["exposure_orakl"])
        g["liyakat_orani"] = g["exposure_payi"] / g["orakl_payi"].replace(0, np.nan)
        out.append(g.rename(columns={kir: "deger"}).assign(kirilim=kir))
    return pd.concat(out)


def main():
    kullanicilar, ilan_tablolari, ozet = [], [], []
    for ad in hazir_dunyalar():
        sr = pkl(calisma(ad) / "siralar.pkl")
        kullanicilar += dunya_kisileri(ad, sr)
        tablo, satir = dunya_exposure(ad, sr)
        ilan_tablolari.append(tablo)
        ozet.append(satir)
    if not kullanicilar:
        print("veri yok")
        return
    k, i = pd.DataFrame(kullanicilar), pd.concat(ilan_tablolari)
    tablo_yaz(k, BURASI / "kullanici.csv", 4)
    tablo_yaz(kullanici_gruplari(k), BURASI / "kullanici_grup.csv", 4)
    tablo_yaz(pd.DataFrame(ozet), BURASI / "exposure_ozet.csv", 4)
    tablo_yaz(i, BURASI / "ilan_exposure.csv", 4)
    tablo_yaz(ilan_gruplari(i), BURASI / "ilan_grup_exposure.csv", 4)
    print("Modül L tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
