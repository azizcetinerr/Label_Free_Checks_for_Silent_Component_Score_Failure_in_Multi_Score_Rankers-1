"""Analysis of the controlled copies: dose-response and format (D), counterfactuals and determinism (M)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
from analiz_ortak import CALISMALAR, bootstrap_ozet, ilanlar, kisiler, pkl, tablo_yaz, uyum_tablolari  # noqa: E402
from cekirdek import metrikler as M  # noqa: E402
from cekirdek.kos import ara_oku  # noqa: E402
from ortak import jsonl_oku  # noqa: E402

D_DIR, M_DIR = SIM / "modul_D_eslestirme", SIM / "modul_M_saglamlik"
DENEY_TABLOLARI = {"doz": D_DIR / "doz_yanit.csv", "bicim": D_DIR / "bicim.csv", "mod": D_DIR / "mod.csv",
                   "dil": M_DIR / "dil_kopyalari.csv"}
KOLLAR = ("mps_1", "mps_2", "cpu_1", "cpu_2", "thr1", "thr2", "thr4")
KOL_CIFTLERI = (("mps_1", "mps_2"), ("cpu_1", "cpu_2"), ("mps_1", "cpu_1"), ("thr1", "thr2"), ("thr1", "thr4"),
                ("thr4", "cpu_1"))


def kopya_olculeri(kay, ks, uyum_tablosu, konu) -> pd.DataFrame:
    rows = []
    for kid, r in kay.items():
        k, uyum, sira = ks[kid], uyum_tablosu(kid), r["sira_v3"]
        deney, deger = kid.split("|")[1].split("=")
        rows.append({"kisi": kid, "temel": k["temel"], "deney": deney, "deger": deger,
                     "ayristirma_hatasi": bool(k["ayristirma_hatasi"]),
                     "nDCG@10_b": M.ndcg(sira, uyum["rel_beceri"].to_numpy(), 10),
                     "nDCG@10": M.ndcg(sira, uyum["rel"].to_numpy(), 10),
                     "ana_konu@10": konu_payi(konu, sira, k["ana_konu"]), "n_cv_beceri": len(r["cv_skills"])})
    return pd.DataFrame(rows)


def konu_payi(konu, sira, hedef) -> float:
    return float((konu[sira[:10]] == hedef).mean()) if hedef else np.nan


def deney_tablolari(d):
    for deney, yol in DENEY_TABLOLARI.items():
        rows = []
        for deger, h in d[d["deney"] == deney].groupby("deger"):
            r = {"deger": deger, "n": len(h), "ayristirma_hatasi": h["ayristirma_hatasi"].mean(),
                 "n_cv_beceri": h["n_cv_beceri"].mean()}
            for c in ("nDCG@10_b", "nDCG@10", "ana_konu@10"):
                b = bootstrap_ozet(h[c].to_numpy())
                r[c], r[c + "_ga"] = b["ort"], f"[{b['ga_alt']:.3f}, {b['ga_ust']:.3f}]"
            rows.append(r)
        tablo_yaz(pd.DataFrame(rows), yol, 4)


def karsi_olgusal(kay, d):
    ndcg_b = d.set_index("kisi")["nDCG@10_b"]
    rows = []
    for kid, temel, deney in d.sort_values("temel", kind="stable")[["kisi", "temel", "deney"]].itertuples(index=False):
        ref = {"dil": f"{temel}|dil=en", "ilgisiz": f"{temel}|ilgisiz=0"}.get(deney)
        if ref is None or kid == ref or ref not in kay:
            continue
        a, b = kay[ref]["sira_v3"], kay[kid]["sira_v3"]
        rows.append({"temel": temel, "deney": deney, "kopya": kid.split("|")[1],
                     "kendall_tau_ilk100": M.kendall_tau(a, b, 100), "rbo": M.rbo(a, b, 0.9),
                     "jaccard@10": M.jaccard_at(a, b, 10), "ndcg_b_fark": ndcg_b[kid] - ndcg_b[ref]})
    t = pd.DataFrame(rows)
    tablo_yaz(t, M_DIR / "karsi_olgusal_kisi.csv", 4)
    tablo_yaz(t.groupby(["deney", "kopya"]).agg(
        n=("temel", "size"), tau=("kendall_tau_ilk100", "mean"), rbo=("rbo", "mean"),
        jaccard10=("jaccard@10", "mean"), ndcg_b_fark=("ndcg_b_fark", "mean")).reset_index(),
        M_DIR / "karsi_olgusal.csv", 4)


def en_buyuk_farklar(x, y) -> dict:
    return {"max_abs_fark_E": float(np.abs(x["evidence"] - y["evidence"]).max()),
            "max_abs_fark_M": float(np.abs(x["best_sim"] - y["best_sim"]).max())}


def belirlenimcilik():
    klasor = CALISMALAR / "2026-12-12_belirlenimcilik"
    kollar = {yol.name.removesuffix("_ara.pkl"): ara_oku(yol) for yol in sorted(klasor.glob("*_ara.pkl"))}
    if not kollar:
        return
    ana = ara_oku(next((CALISMALAR / "2026-12-12_saf_t1_A").glob("*_ara.pkl")))
    rows = []
    for a, b in KOL_CIFTLERI:
        for kid, x in kollar.get(a, {}).items() if b in kollar else ():
            y = kollar[b][kid]
            rows.append({"karsilastirma": f"{a} vs {b}", "kisi": kid,
                         "ayni_sira": bool(np.array_equal(x["sira_v3"], y["sira_v3"])),
                         "jaccard@10": M.jaccard_at(x["sira_v3"], y["sira_v3"], 10), **en_buyuk_farklar(x, y)})
    for kol in KOLLAR:
        rows += [{"karsilastirma": f"{kol} vs onbellekli_ana", "kisi": kid, **en_buyuk_farklar(x, ana[kid])}
                 for kid, x in kollar.get(kol, {}).items() if kid in ana]
    t = pd.DataFrame(rows)
    tablo_yaz(t, M_DIR / "belirlenimcilik_kisi.csv", 6)
    tablo_yaz(t.groupby("karsilastirma").agg(
        n=("kisi", "size"), ayni_sira=("ayni_sira", "mean"), jaccard10=("jaccard@10", "mean"),
        max_fark_E=("max_abs_fark_E", "max"), max_fark_M=("max_abs_fark_M", "max")).reset_index(),
        M_DIR / "belirlenimcilik.csv", 6)


def bicim_satirlari(uyum_tablosu, konu) -> pd.DataFrame:
    klasor = CALISMALAR / "2026-12-12_bicim"
    kay = ara_oku(klasor / "bicim_ara.pkl")
    girdi = {g["id"]: g for g in jsonl_oku(klasor / "girdi.jsonl")}
    doldurma = {g["temel"]: g["doldurma_konusu"] for g in girdi.values() if g["doldurma_konusu"]}
    rows = []
    for kid, r in kay.items():
        temel = girdi[kid]["temel"]
        ref = kay.get(f"{temel}|bicim2=orijinal")
        if ref is None:
            continue
        rel = uyum_tablosu(temel)["rel_beceri"].to_numpy()
        a, b = ref["sira_v3"], r["sira_v3"]
        rows.append({"kisi": temel, "donusum": kid.split("bicim2=")[1], "jaccard@10": M.jaccard_at(a, b, 10),
                     "rbo": M.rbo(a, b, 0.9), "kendall_tau_ilk100": M.kendall_tau(a, b, 100),
                     "ndcg_b": M.ndcg(b, rel, 10), "ndcg_b_fark": M.ndcg(b, rel, 10) - M.ndcg(a, rel, 10),
                     "n_cv_beceri": len(r["cv_skills"]),
                     "doldurma_konusu@10": konu_payi(konu, b, doldurma.get(temel)),
                     "doldurma_konusu@10_orijinal": konu_payi(konu, a, doldurma.get(temel))})
    return pd.DataFrame(rows)


def bicim_testleri(uyum_tablosu, konu):
    d = bicim_satirlari(uyum_tablosu, konu)
    tablo_yaz(d, M_DIR / "bicim_kisi.csv", 4)
    rows = []
    for donusum, h in d.groupby("donusum"):
        fark, alt, ust = M.bootstrap_fark(h["ndcg_b"], h["ndcg_b"] - h["ndcg_b_fark"])
        rows.append({"donusum": donusum, "n": len(h), "jaccard10": h["jaccard@10"].mean(), "rbo": h["rbo"].mean(),
                     "tau": h["kendall_tau_ilk100"].mean(), "n_cv_beceri": h["n_cv_beceri"].mean(),
                     "ndcg_b": h["ndcg_b"].mean(), "ndcg_b_fark": fark, "ga_alt": alt, "ga_ust": ust,
                     "doldurma_konusu10": h["doldurma_konusu@10"].mean(),
                     "doldurma_konusu10_orijinal": h["doldurma_konusu@10_orijinal"].mean()})
    tablo_yaz(pd.DataFrame(rows), M_DIR / "bicim.csv", 4)


def main():
    klasor = CALISMALAR / "2026-12-12_kontrollu"
    kay = ara_oku(klasor / "kontrollu_ara.pkl")
    links = pkl(klasor / "kontrollu_ilan.pkl")["link"]
    ks = {k["id"]: k for k in kisiler("kontrollu")}
    uyum_tablosu = uyum_tablolari("kontrollu", links)
    ilan_konu = {il["link"]: il["dogru"]["konu"] for il in ilanlar("saf_t1_A")}
    konu = np.array([ilan_konu[link] for link in links])
    d = kopya_olculeri(kay, ks, uyum_tablosu, konu)
    tablo_yaz(d, D_DIR / "kontrollu_kisi.csv", 4)
    deney_tablolari(d)
    karsi_olgusal(kay, d)
    belirlenimcilik()
    bicim_testleri(uyum_tablosu, konu)
    print("Kontrollü analiz tabloları yazıldı")


if __name__ == "__main__":
    main()
