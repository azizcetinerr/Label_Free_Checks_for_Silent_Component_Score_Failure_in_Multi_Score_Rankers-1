"""Analysis of the controlled copies (D dose-response and format, M counterfactual and determinism).

Inputs: calismalar/2026-12-12_kontrollu (metin_kos.py), dunya/cikti/kontrollu, calismalar/2026-12-12_belirlenimcilik.
Outputs (simulasyon/modul_D_eslestirme/ and simulasyon/modul_M_saglamlik/):
  D: doz_yanit.csv, bicim.csv, mod.csv   (nDCG@10 rel_beceri, first-10 share of the person's main topic, skills found)
  M: karsi_olgusal.csv (Kendall τ, RBO, Jaccard@10, nDCG@10 difference against the dil=en copy), ilgisiz.csv,
     belirlenimcilik.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
from analiz_ortak import CALISMALAR, DUNYA, bootstrap_ozet, pkl, tablo_yaz  # noqa: E402
from cekirdek import metrikler as M  # noqa: E402
from cekirdek.kos import ara_oku  # noqa: E402
from ortak import jsonl_oku  # noqa: E402

D_DIR, M_DIR = SIM / "modul_D_eslestirme", SIM / "modul_M_saglamlik"


def main():
    C = CALISMALAR / "2026-12-12_kontrollu"
    kay = ara_oku(C / "kontrollu_ara.pkl")
    il = pkl(C / "kontrollu_ilan.pkl")
    links = il["link"]
    ks = {k["id"]: k for k in jsonl_oku(DUNYA / "kontrollu" / "kisiler.jsonl")}
    u = pd.read_parquet(DUNYA / "kontrollu" / "uyum_dogru.parquet")
    u_gr = dict(tuple(u.groupby("kisi")))
    ilan_konu = {x["link"]: x["dogru"]["konu"] for x in jsonl_oku(DUNYA / "saf_t1_A" / "ilanlar_sentetik.jsonl")}
    konu = np.array([ilan_konu[l] for l in links])
    sat = []
    for kid, r in kay.items():
        k = ks[kid]
        uu = u_gr[kid].set_index("ilan").reindex(links)
        o = r["sira_v3"]
        deney, deger = kid.split("|")[1].split("=")
        sat.append({"kisi": kid, "temel": k["temel"], "deney": deney, "deger": deger, "ayristirma_hatasi": bool(k["ayristirma_hatasi"]),
                    "nDCG@10_b": M.ndcg(o, uu["rel_beceri"].to_numpy(), 10), "nDCG@10": M.ndcg(o, uu["rel"].to_numpy(), 10),
                    "ana_konu@10": float((konu[o[:10]] == k["ana_konu"]).mean()), "n_cv_beceri": len(r["cv_skills"])})
    d = pd.DataFrame(sat)
    tablo_yaz(d, D_DIR / "kontrollu_kisi.csv", 4)
    for deney, dosya, klasor in (("doz", "doz_yanit.csv", D_DIR), ("bicim", "bicim.csv", D_DIR), ("mod", "mod.csv", D_DIR),
                                 ("dil", "dil_kopyalari.csv", M_DIR)):
        g = d[d["deney"] == deney]
        rows = []
        for v, h in g.groupby("deger"):
            r = {"deger": v, "n": len(h), "ayristirma_hatasi": h["ayristirma_hatasi"].mean(), "n_cv_beceri": h["n_cv_beceri"].mean()}
            for c in ("nDCG@10_b", "nDCG@10", "ana_konu@10"):
                b = bootstrap_ozet(h[c].to_numpy())
                r[c], r[c + "_ga"] = b["ort"], f"[{b['ga_alt']:.3f}, {b['ga_ust']:.3f}]"
            rows.append(r)
        tablo_yaz(pd.DataFrame(rows), klasor / dosya, 4)
    # counterfactual: language copies and irrelevant changes, reference = dil=en / ilgisiz=0
    rows = []
    for t, h in d.groupby("temel"):
        ref = {"dil": f"{t}|dil=en", "ilgisiz": f"{t}|ilgisiz=0"}
        for kid in h["kisi"]:
            deney = kid.split("|")[1].split("=")[0]
            if deney not in ref or kid == ref[deney] or ref[deney] not in kay:
                continue
            a, b = kay[ref[deney]]["sira_v3"], kay[kid]["sira_v3"]
            rows.append({"temel": t, "deney": deney, "kopya": kid.split("|")[1],
                         "kendall_tau_ilk100": M.kendall_tau(a, b, 100), "rbo": M.rbo(a, b, 0.9), "jaccard@10": M.jaccard_at(a, b, 10),
                         "ndcg_b_fark": d.set_index("kisi").loc[kid, "nDCG@10_b"] - d.set_index("kisi").loc[ref[deney], "nDCG@10_b"]})
    kk = pd.DataFrame(rows)
    tablo_yaz(kk, M_DIR / "karsi_olgusal_kisi.csv", 4)
    tablo_yaz(kk.groupby(["deney", "kopya"]).agg(n=("temel", "size"), tau=("kendall_tau_ilk100", "mean"), rbo=("rbo", "mean"),
                                                 jaccard10=("jaccard@10", "mean"), ndcg_b_fark=("ndcg_b_fark", "mean")).reset_index(),
              M_DIR / "karsi_olgusal.csv", 4)
    # determinism
    B = CALISMALAR / "2026-12-12_belirlenimcilik"
    kollar = {k: ara_oku(B / f"{k}_ara.pkl") for k in ("mps_1", "mps_2", "cpu_1", "cpu_2", "thr1", "thr2", "thr4")
              if (B / f"{k}_ara.pkl").exists()}
    if kollar:
        ana = ara_oku(next((CALISMALAR / "2026-12-12_saf_t1_A").glob("*_ara.pkl")))
        rows = []
        cifts = [("mps_1", "mps_2"), ("cpu_1", "cpu_2"), ("mps_1", "cpu_1"), ("thr1", "thr2"), ("thr1", "thr4"),
                 ("thr4", "cpu_1")]
        for a_, b_ in cifts:
            if a_ in kollar and b_ in kollar:
                for kid in kollar[a_]:
                    x, y = kollar[a_][kid], kollar[b_][kid]
                    rows.append({"karsilastirma": f"{a_} vs {b_}", "kisi": kid, "ayni_sira": bool(np.array_equal(x["sira_v3"], y["sira_v3"])),
                                 "jaccard@10": M.jaccard_at(x["sira_v3"], y["sira_v3"], 10),
                                 "max_abs_fark_E": float(np.abs(x["evidence"] - y["evidence"]).max()),
                                 "max_abs_fark_M": float(np.abs(x["best_sim"] - y["best_sim"]).max())})
        for k_, x_ in kollar.items():   # against the cached main run (effect of the cache)
            for kid, x in x_.items():
                if kid in ana:
                    rows.append({"karsilastirma": f"{k_} vs onbellekli_ana", "kisi": kid,
                                 "max_abs_fark_E": float(np.abs(x["evidence"] - ana[kid]["evidence"]).max()),
                                 "max_abs_fark_M": float(np.abs(x["best_sim"] - ana[kid]["best_sim"]).max())})
        b = pd.DataFrame(rows)
        tablo_yaz(b, M_DIR / "belirlenimcilik_kisi.csv", 6)
        tablo_yaz(b.groupby("karsilastirma").agg(n=("kisi", "size"), ayni_sira=("ayni_sira", "mean"), jaccard10=("jaccard@10", "mean"),
                                                 max_fark_E=("max_abs_fark_E", "max"), max_fark_M=("max_abs_fark_M", "max")).reset_index(),
                  M_DIR / "belirlenimcilik.csv", 6)
    bicim_testleri(d, links, konu, u_gr)
    print("Kontrollü analiz tabloları yazıldı")


def bicim_testleri(d, links, konu, u_gr):
    """M format transformations (deneyler/bicim_uret.py): change relative to the original parsed text."""
    C = CALISMALAR / "2026-12-12_bicim"
    if not (C / "bicim_ara.pkl").exists():
        return
    kay = ara_oku(C / "bicim_ara.pkl")
    girdi = {g["id"]: g for g in jsonl_oku(C / "girdi.jsonl")}
    rows = []
    for kid, r in kay.items():
        g = girdi[kid]
        ad = kid.split("bicim2=")[1]
        ref = kay.get(f"{g['temel']}|bicim2=orijinal")
        if ref is None:
            continue
        uu = u_gr[g["temel"]].set_index("ilan").reindex(links)
        rb = uu["rel_beceri"].to_numpy()
        a, b = ref["sira_v3"], r["sira_v3"]
        hedef = next((x["doldurma_konusu"] for x in girdi.values()
                      if x["temel"] == g["temel"] and x["doldurma_konusu"]), None)
        rows.append({"kisi": g["temel"], "donusum": ad, "jaccard@10": M.jaccard_at(a, b, 10), "rbo": M.rbo(a, b, 0.9),
                     "kendall_tau_ilk100": M.kendall_tau(a, b, 100),
                     "ndcg_b": M.ndcg(b, rb, 10), "ndcg_b_fark": M.ndcg(b, rb, 10) - M.ndcg(a, rb, 10),
                     "n_cv_beceri": len(r["cv_skills"]),
                     "doldurma_konusu@10": float((konu[b[:10]] == hedef).mean()) if hedef else np.nan,
                     "doldurma_konusu@10_orijinal": float((konu[a[:10]] == hedef).mean()) if hedef else np.nan})
    b = pd.DataFrame(rows)
    tablo_yaz(b, M_DIR / "bicim_kisi.csv", 4)
    out = []
    for ad, h in b.groupby("donusum"):
        o, lo, hi = M.bootstrap_fark(h["ndcg_b"].to_numpy(), h["ndcg_b"].to_numpy() - h["ndcg_b_fark"].to_numpy())
        out.append({"donusum": ad, "n": len(h), "jaccard10": h["jaccard@10"].mean(), "rbo": h["rbo"].mean(),
                    "tau": h["kendall_tau_ilk100"].mean(), "n_cv_beceri": h["n_cv_beceri"].mean(), "ndcg_b": h["ndcg_b"].mean(),
                    "ndcg_b_fark": o, "ga_alt": lo, "ga_ust": hi,
                    "doldurma_konusu10": h["doldurma_konusu@10"].mean(), "doldurma_konusu10_orijinal": h["doldurma_konusu@10_orijinal"].mean()})
    tablo_yaz(pd.DataFrame(out), M_DIR / "bicim.csv", 4)


if __name__ == "__main__":
    main()
