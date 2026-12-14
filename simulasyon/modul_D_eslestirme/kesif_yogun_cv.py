"""Module D, EXPLORATORY (not pre-registered; ANALIZ_PLANI deviations 2026-12-13, manuscript table-gap round).

The dense baseline (same encoder and chunking: cekirdek/degerlendir.py::Yogun) is queried with the parsed CV text
only; same persons, listings and ground truth as the "CV only" BM25/TF-IDF (kesif_bm25.py). In the main run the dense
baseline was queried with CV + letter ("yogun_cv_mektup", from metrik_kisi.csv).

Outputs: kesif_yogun_cv.csv (person), kesif_yogun_ozet.csv (half x language group and all; v3_noL − yogun_cv
difference and 95% CI)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import calisma, hazir, ilanlar, kisiler, metrik, pkl, tablo_yaz, SAF, DUNYA  # noqa: E402
from cekirdek import metrikler as M  # noqa: E402
from cekirdek.degerlendir import Yogun, ranker_cfg  # noqa: E402
from cekirdek.metrikler import bootstrap_fark  # noqa: E402
from ortak import jsonl_oku  # noqa: E402


def main():
    yog = Yogun(ranker_cfg())
    sat, t0 = [], time.time()
    for ad in SAF:
        if not hazir(ad):
            continue
        yog._parca = {}
        it = pkl(calisma(ad) / "ilan_tarafi.pkl")
        links, ids = it["link"], it["ids"]
        il = {x["link"]: x["full_description"] for x in ilanlar(ad)}
        acik = [il[l] for l in links]
        ayr = {r["id"]: r for r in jsonl_oku(calisma(ad) / "ayristirma.jsonl")}
        u_gr = dict(tuple(pd.read_parquet(DUNYA / ad / "uyum_dogru.parquet").groupby("kisi")))
        m = metrik(ad).set_index(["kisi", "sistem"])["nDCG@10_b"]
        for k in kisiler(ad):
            if ayr[k["id"]]["hata"] or (k["id"], "v3_noL") not in m.index:
                continue
            rb = u_gr[k["id"]].set_index("ilan").reindex(links)["rel_beceri"].to_numpy()
            sat.append({"calisma": ad, "yari": ad[-1], "kisi": k["id"], "cv_dil": k["cv_dil"],
                        "v3_noL": m[(k["id"], "v3_noL")], "yogun_cv_mektup": m[(k["id"], "yogun")],
                        "yogun_cv": M.ndcg(yog.sirala(ayr[k["id"]]["metin"], links, acik, ids), rb, 10)})
        yog.enc.kaydet()
        print(f"{ad}: {len(sat)} kişi, {time.time() - t0:.0f} sn", flush=True)
    d = pd.DataFrame(sat)
    tablo_yaz(d, BURASI / "kesif_yogun_cv.csv", 4)
    d["dil_grubu"] = d["cv_dil"].map(lambda x: "en" if x in ("en", "karisik_baslik") else ("tr" if x.startswith("tr") else "es_de"))
    rows = []
    gruplar = (list(d.groupby(["yari", "dil_grubu"])) + [((y, "hepsi"), h) for y, h in d.groupby("yari")]
               + [(("AB", "hepsi"), d)])
    for (y, g), h in gruplar:
        o, lo, hi = bootstrap_fark(h["v3_noL"].to_numpy(), h["yogun_cv"].to_numpy())
        rows.append({"yari": y, "dil_grubu": g, "n": len(h), "v3_noL": h["v3_noL"].mean(), "yogun_cv": h["yogun_cv"].mean(),
                     "yogun_cv_mektup": h["yogun_cv_mektup"].mean(), "fark_v3_eksi_yogun_cv": o, "ga_alt": lo, "ga_ust": hi})
    tablo_yaz(pd.DataFrame(rows), BURASI / "kesif_yogun_ozet.csv", 4)
    print(pd.DataFrame(rows).to_string())


if __name__ == "__main__":
    main()
