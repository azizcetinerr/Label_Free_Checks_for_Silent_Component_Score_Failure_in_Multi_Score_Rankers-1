"""Module D, EXPLORATORY (not pre-registered): BM25 and TF-IDF with the CV text only."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import (  # noqa: E402
    ayristirmalar, calisma, dil_grubu, hazir_dunyalar, ilanlar, kisiler, metrik, pkl, tablo_yaz, uyum_tablolari,
)
from cekirdek import metrikler as M  # noqa: E402
from cekirdek import tabanlar as T  # noqa: E402


def degerlendirilen_kisiler(ad, links):
    ayr, uyum_tablosu = ayristirmalar(ad), uyum_tablolari(ad, links)
    ndcg = metrik(ad).set_index(["kisi", "sistem"])["nDCG@10_b"]
    for k in kisiler(ad):
        if not ayr[k["id"]]["hata"] and (k["id"], "v3_noL") in ndcg.index:
            kimlik = {"calisma": ad, "yari": ad[-1], "kisi": k["id"], "cv_dil": k["cv_dil"]}
            yield k, kimlik, ayr[k["id"]]["metin"], uyum_tablosu(k["id"])["rel_beceri"].to_numpy(), ndcg[k["id"]]


def dunya_satirlari(ad):
    it = pkl(calisma(ad) / "ilan_tarafi.pkl")
    links, ids = it["link"], it["ids"]
    aciklama = {il["link"]: il["full_description"] for il in ilanlar(ad)}
    aciklamalar = [aciklama[link] for link in links]
    for k, kimlik, metin, rel, ndcg in degerlendirilen_kisiler(ad, links):
        b = k["beceriler"].values()
        yield {**kimlik, "etiket_payi": np.mean([x["mod"] != "ortuk" and x["bicim"] == "etiket" for x in b]),
               "ortuk_yalniz": all(x["mod"] == "ortuk" for x in b),
               "v3_noL": ndcg["v3_noL"], "yalniz_M": ndcg["yalniz_M"],
               "bm25_cv_mektup": ndcg["bm25"], "yogun_cv_mektup": ndcg["yogun"],
               "bm25_cv": M.ndcg(T.bm25(metin, aciklamalar, ids), rel, 10),
               "tfidf_cv": M.ndcg(T.tfidf(metin, aciklamalar, ids), rel, 10)}


def v3_farki(h, sistem) -> dict:
    fark, alt, ust = M.bootstrap_fark(h["v3_noL"], h[sistem])
    return {"fark": fark, "ga_alt": alt, "ga_ust": ust}


def dil_ozeti(d) -> pd.DataFrame:
    gruplar = [*d.groupby(["yari", "dil_grubu"]), *(((yari, "hepsi"), h) for yari, h in d.groupby("yari"))]
    return pd.DataFrame([
        {"yari": yari, "dil_grubu": grup, "n": len(h), "karsilastirma": f"v3_noL - {s}",
         "v3_noL": h["v3_noL"].mean(), "diger": h[s].mean(), **v3_farki(h, s)}
        for (yari, grup), h in gruplar for s in ("bm25_cv", "tfidf_cv", "bm25_cv_mektup", "yalniz_M")])


def etiket_payi_ozeti(en) -> pd.DataFrame:
    pay = pd.cut(en["etiket_payi"], [-0.01, 0.2, 0.4, 0.6, 1.0], labels=["0-0.2", "0.2-0.4", "0.4-0.6", "0.6-1"])
    gruplar = [*en.groupby(["yari", pay], observed=True),
               *(((yari, "ortuk_yalniz"), h) for yari, h in en[en["ortuk_yalniz"]].groupby("yari"))]
    return pd.DataFrame([{"yari": yari, "etiket_payi": grup, "n": len(h), "v3_noL": h["v3_noL"].mean(),
                          "bm25_cv": h["bm25_cv"].mean(), **v3_farki(h, "bm25_cv")} for (yari, grup), h in gruplar])


def main():
    d = pd.DataFrame([satir for ad in hazir_dunyalar() for satir in dunya_satirlari(ad)])
    tablo_yaz(d, BURASI / "kesif_cv_yalniz.csv", 4)
    d["dil_grubu"] = d["cv_dil"].map(dil_grubu)
    tablo_yaz(dil_ozeti(d), BURASI / "kesif_ozet.csv", 4)
    tablo_yaz(etiket_payi_ozeti(d[d["dil_grubu"] == "en"]), BURASI / "kesif_etiket_payi.csv", 4)
    print("Modül D keşif tabloları yazıldı")


if __name__ == "__main__":
    main()
