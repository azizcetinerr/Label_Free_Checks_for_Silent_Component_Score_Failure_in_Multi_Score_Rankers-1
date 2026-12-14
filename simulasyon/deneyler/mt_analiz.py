"""Machine-translation arm analysis: for the same 40 persons, the EN copy, the Turkish-content copy and the machine
translation of the Turkish-content copy (tr_mt).

Outputs (simulasyon/modul_B_cv_beceri/):
  mt_kisi.csv   person x arm: nDCG@10 (rel_beceri), number of extracted skills, concept-level recall for listed /
                implicit skills (the rule-based matching of module B), first-10 Jaccard with the EN copy
  mt_kolu.csv   arm means + paired differences (tr_mt − tr_icerik, en − tr_mt) with 95% bootstrap CIs
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "dunya"))
from analiz_ortak import CALISMALAR, DUNYA, bootstrap_ozet, eslesir, kavram_yuzeyleri, tablo_yaz  # noqa: E402
from cekirdek import metrikler as M  # noqa: E402
from cekirdek.kos import ara_oku  # noqa: E402
from ortak import jsonl_oku  # noqa: E402
from uret_dunya import Evren  # noqa: E402

B_DIR = SIM / "modul_B_cv_beceri"
KOLLAR = ("en", "tr_icerik", "tr_mt")


def main():
    kay = {**ara_oku(CALISMALAR / "2026-12-12_kontrollu" / "kontrollu_ara.pkl"),
           **ara_oku(CALISMALAR / "2026-12-13_mt" / "mt_ara.pkl")}
    links = pd.read_pickle(CALISMALAR / "2026-12-12_kontrollu" / "kontrollu_ilan.pkl")["link"]
    assert links == pd.read_pickle(CALISMALAR / "2026-12-13_mt" / "mt_ilan.pkl")["link"]
    ks = {k["id"]: k for k in jsonl_oku(DUNYA / "kontrollu" / "kisiler.jsonl")}
    u_gr = dict(tuple(pd.read_parquet(DUNYA / "kontrollu" / "uyum_dogru.parquet").groupby("kisi")))
    yz = kavram_yuzeyleri(Evren())
    temeller = sorted({i.split("|")[0] for i in kay if i.endswith("|dil=tr_mt")})
    sat = []
    for t in temeller:
        for kol in KOLLAR:
            r = kay[f"{t}|dil={kol}"]
            dogru = ks[f"{t}|dil={'tr_icerik' if kol == 'tr_mt' else kol}"]
            rel = u_gr[dogru["id"]].set_index("ilan").reindex(links)["rel_beceri"].to_numpy()
            cik = r["cv_skills"]
            bul = {u: any(eslesir(c, yz[u]) for c in cik) for u in dogru["beceriler"]}
            acik = [bul[u] for u, b in dogru["beceriler"].items() if b["mod"] != "ortuk"]
            ortuk = [bul[u] for u, b in dogru["beceriler"].items() if b["mod"] == "ortuk"]
            sat.append({"temel": t, "kol": kol, "ndcg_b": M.ndcg(r["sira_v3"], rel, 10), "n_cv_beceri": len(cik),
                        "sifir_beceri": len(cik) == 0,
                        "duy_acik": np.mean(acik) if acik else np.nan, "duy_ortuk": np.mean(ortuk) if ortuk else np.nan,
                        "jaccard10_en": M.jaccard_at(kay[f"{t}|dil=en"]["sira_v3"], r["sira_v3"], 10)})
    d = pd.DataFrame(sat)
    tablo_yaz(d, B_DIR / "mt_kisi.csv", 4)
    rows = []
    for kol, h in d.groupby("kol", sort=False):
        rows.append({"satir": kol, "n": len(h), "ndcg_b": h["ndcg_b"].mean(), "n_cv_beceri": h["n_cv_beceri"].mean(),
                     "sifir_beceri": h["sifir_beceri"].mean(), "duy_acik": h["duy_acik"].mean(),
                     "duy_ortuk": h["duy_ortuk"].mean(), "jaccard10_en": h["jaccard10_en"].mean(),
                     "ga_alt": np.nan, "ga_ust": np.nan})
    p = d.pivot(index="temel", columns="kol")
    for ad, a, b in (("fark_mt_tr", "tr_mt", "tr_icerik"), ("fark_en_mt", "en", "tr_mt")):
        for olcu in ("ndcg_b", "duy_acik"):
            v = (p[olcu][a] - p[olcu][b]).dropna().to_numpy()
            bo = bootstrap_ozet(v)
            rows.append({"satir": f"{ad}_{olcu}", "n": len(v), olcu: bo["ort"], "ga_alt": bo["ga_alt"], "ga_ust": bo["ga_ust"]})
    tablo_yaz(pd.DataFrame(rows), B_DIR / "mt_kolu.csv", 4)
    print(pd.DataFrame(rows).to_string())


if __name__ == "__main__":
    main()
