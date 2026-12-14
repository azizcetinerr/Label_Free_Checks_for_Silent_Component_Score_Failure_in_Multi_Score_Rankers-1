"""Module D, EXPLORATORY analysis (not pre-registered; ANALIZ_PLANI deviations 2026-12-12 and 2026-12-13).

1) Fair input: the BM25/TF-IDF query in the evaluator was CV + letter; v3_noL does not see the letter. Here BM25
   and TF-IDF are recomputed with the parsed CV text only (no model).
2) The v3_noL − BM25 (CV only) difference by how much of the person's skills is written in the text as the ESCO
   label (listed + "etiket" form; label share split into four groups) and for persons with implicit skills only.
Outputs: kesif_cv_yalniz.csv (person), kesif_ozet.csv, kesif_etiket_payi.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import DUNYA, SAF, calisma, hazir, ilanlar, kisiler, metrik, pkl, tablo_yaz  # noqa: E402
from cekirdek import metrikler as M  # noqa: E402
from cekirdek import tabanlar as T  # noqa: E402
from cekirdek.metrikler import bootstrap_fark  # noqa: E402
from ortak import jsonl_oku  # noqa: E402


def main():
    sat = []
    for ad in SAF:
        if not hazir(ad):
            continue
        it = pkl(calisma(ad) / "ilan_tarafi.pkl")
        links, ids = it["link"], it["ids"]
        il = {x["link"]: x["full_description"] for x in ilanlar(ad)}
        acik = [il[l] for l in links]
        ayr = {r["id"]: r for r in jsonl_oku(calisma(ad) / "ayristirma.jsonl")}
        u = pd.read_parquet(DUNYA / ad / "uyum_dogru.parquet")
        u_gr = dict(tuple(u.groupby("kisi")))
        m = metrik(ad).set_index(["kisi", "sistem"])["nDCG@10_b"]
        for k in kisiler(ad):
            if ayr[k["id"]]["hata"] or (k["id"], "v3_noL") not in m.index:
                continue
            rb = u_gr[k["id"]].set_index("ilan").reindex(links)["rel_beceri"].to_numpy()
            metin = ayr[k["id"]]["metin"]
            b = k["beceriler"].values()
            sat.append({"calisma": ad, "yari": ad[-1], "kisi": k["id"], "cv_dil": k["cv_dil"],
                        "etiket_payi": np.mean([x["mod"] != "ortuk" and x["bicim"] == "etiket" for x in b]),
                        "ortuk_yalniz": all(x["mod"] == "ortuk" for x in b),
                        "v3_noL": m[(k["id"], "v3_noL")], "yalniz_M": m[(k["id"], "yalniz_M")],
                        "bm25_cv_mektup": m[(k["id"], "bm25")], "yogun_cv_mektup": m[(k["id"], "yogun")],
                        "bm25_cv": M.ndcg(T.bm25(metin, acik, ids), rb, 10),
                        "tfidf_cv": M.ndcg(T.tfidf(metin, acik, ids), rb, 10)})
    d = pd.DataFrame(sat)
    tablo_yaz(d, BURASI / "kesif_cv_yalniz.csv", 4)
    rows = []
    d["dil_grubu"] = d["cv_dil"].map(lambda x: "en" if x in ("en", "karisik_baslik") else ("tr" if x.startswith("tr") else "es_de"))
    for (y, g), h in list(d.groupby(["yari", "dil_grubu"])) + [((y, "hepsi"), h) for y, h in d.groupby("yari")]:
        for s in ("bm25_cv", "tfidf_cv", "bm25_cv_mektup", "yalniz_M"):
            o, lo, hi = bootstrap_fark(h["v3_noL"].to_numpy(), h[s].to_numpy())
            rows.append({"yari": y, "dil_grubu": g, "n": len(h), "karsilastirma": f"v3_noL - {s}",
                         "v3_noL": h["v3_noL"].mean(), "diger": h[s].mean(), "fark": o, "ga_alt": lo, "ga_ust": hi})
    tablo_yaz(pd.DataFrame(rows), BURASI / "kesif_ozet.csv", 4)
    en = d[d["dil_grubu"] == "en"].copy()
    en["etiket_payi_grubu"] = pd.cut(en["etiket_payi"], [-0.01, 0.2, 0.4, 0.6, 1.0], labels=["0-0.2", "0.2-0.4", "0.4-0.6", "0.6-1"])
    rows = []
    for (y, g), h in en.groupby(["yari", "etiket_payi_grubu"], observed=True):
        o, lo, hi = bootstrap_fark(h["v3_noL"].to_numpy(), h["bm25_cv"].to_numpy())
        rows.append({"yari": y, "etiket_payi": g, "n": len(h), "v3_noL": h["v3_noL"].mean(), "bm25_cv": h["bm25_cv"].mean(),
                     "fark": o, "ga_alt": lo, "ga_ust": hi})
    for y, h in en[en["ortuk_yalniz"]].groupby("yari"):
        o, lo, hi = bootstrap_fark(h["v3_noL"].to_numpy(), h["bm25_cv"].to_numpy())
        rows.append({"yari": y, "etiket_payi": "ortuk_yalniz", "n": len(h), "v3_noL": h["v3_noL"].mean(),
                     "bm25_cv": h["bm25_cv"].mean(), "fark": o, "ga_alt": lo, "ga_ust": hi})
    tablo_yaz(pd.DataFrame(rows), BURASI / "kesif_etiket_payi.csv", 4)
    print("Modül D keşif tabloları yazıldı")


if __name__ == "__main__":
    main()
