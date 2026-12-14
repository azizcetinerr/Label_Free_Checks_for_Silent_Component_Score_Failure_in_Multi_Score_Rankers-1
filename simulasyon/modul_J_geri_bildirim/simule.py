"""Module J, the feedback ranker B (learning across users), with a dynamic listing pool.

ANALIZ_PLANI §5 J and deviations (2026-12-12). The users are the persons of a pure world (without parse errors) in
random arrival order; each user is assigned to arm A (v3_noL) or arm B with probability 0.5. B:
    score = (1 − w)·percentile(F_v3_noL) + w·100·θ_j,   θ_j = (n⁺ + 1)/(n⁺ + n⁻ + 2)   (votes of all previous users)
w < 1: MMR (λ = 0.7, first 20) as in v3; w = 1 (the "sort by other users" button): no MMR, ties by v3.
Pool: 600 active + 400 reserve; one day = 25 users; each day 20 listings leave and 20 reserve listings enter.
On the active subset M, E, IDF, shrinkage, fusion and MMR are recomputed from the stored skill similarities/evidence.

    python simulasyon/modul_J_geri_bildirim/simule.py            # all conditions
Outputs: kullanici_oturum.csv, gunluk.csv, guc_analizi.csv, ozet.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import DUNYA, calisma, hazir, kayitlar, kisiler, pkl, tablo_yaz  # noqa: E402
from cekirdek import metrikler as M  # noqa: E402
from cekirdek.degerlendir import ranker_cfg  # noqa: E402
from cekirdek.fayda import AGIRLIK, fayda  # noqa: E402
from cekirdek.kullanici import oturum  # noqa: E402
from src.scoring import v3_ranker as v3  # noqa: E402

KOSULLAR = {   # name: (w, noise {type: share}, spam)
    "w0.3": (0.3, {}, False), "w0.1": (0.1, {}, False), "w0.5": (0.5, {}, False), "dugme_w1": (1.0, {}, False),
    "w0.3_rastgele5": (0.3, {"rastgele": 0.05}, False), "w0.3_rastgele20": (0.3, {"rastgele": 0.20}, False),
    "w0.3_ters5": (0.3, {"ters": 0.05}, False), "w0.3_spam": (0.3, {}, True),
}
GUN_KISI, ETKIN, CIKAN = 25, 600, 20


class AltKume:
    def __init__(self, cfg, it, rec):
        self.cfg, self.it = cfg, it
        self.best = dict(zip(it["uniq"], rec["best_sim"].astype(float)))
        self.evid = dict(zip(it["uniq"], rec["evidence"].astype(float)))

    def skor(self, idx):
        c = self.cfg
        lists = [self.it["lists"][i] for i in idx]
        idf = v3.idf_weights(lists)
        m = v3.matching_scores(lists, self.best, idf, c["tau_low"], c["tau_high"], c["idf_weighting"])
        e = v3.evidence_scores(lists, self.evid, idf, c["idf_weighting"])
        m, e = (v3.shrink_to_median(x, lists, idf, c["shrinkage_k"], c["idf_weighting"]) for x in (m, e))
        return v3.fuse({"M": m, "E": e}, c["weights"], c["normalization"])


def simule(ad, kosul, wad, tohum):
    w, gurultu, spam = KOSULLAR[kosul]
    cfg = ranker_cfg()
    it = pkl(calisma(ad) / "ilan_tarafi.pkl")
    kay = kayitlar(ad)
    ks = [k for k in kisiler(ad) if k["id"] in kay and not kay[k["id"]].get("hata")]
    u = pd.read_parquet(DUNYA / ad / "uyum_dogru.parquet")
    u_gr = dict(tuple(u.groupby("kisi")))
    links = it["link"]
    n = len(links)
    rng = np.random.default_rng(tohum * 7919)   # pool, arrival order, arm: independent of the condition (paired conditions)
    rng_k = np.random.default_rng(tohum * 104729 + sum(map(ord, kosul + wad)))
    sira_k = rng.permutation(len(ks))
    havuz = rng.permutation(n)
    etkin, yedek = list(havuz[:ETKIN]), list(havuz[ETKIN:])
    giris_gunu = {i: -1 for i in etkin}
    tur = {}
    for i in range(len(ks)):
        r = rng.random()
        acc = 0
        tur[i] = "normal"
        for t, p in gurultu.items():
            acc += p
            if r < acc:
                tur[i] = t
                break
    kol = rng.permutation(np.r_[np.zeros(len(ks) // 2), np.ones(len(ks) - len(ks) // 2)]).astype(int)
    npos, nneg = np.zeros(n), np.zeros(n)
    if spam:
        npos[etkin[0]] += 50
    D = it["D"]
    ids = it["ids"]
    satir, gunluk = [], []
    n_gun = int(np.ceil(len(ks) / GUN_KISI))
    for g in range(n_gun):
        exp = {0: np.zeros(n), 1: np.zeros(n)}
        for s in range(g * GUN_KISI, min((g + 1) * GUN_KISI, len(ks))):
            k = ks[sira_k[s]]
            idx = np.array(etkin)
            f = AltKume(cfg, it, kay[k["id"]]).skor(idx)
            if kol[s] == 0:
                o = v3.mmr_order(f, D[idx], cfg["mmr_k"], cfg["mmr_lambda"], [ids[i] for i in idx])
            else:
                th = (npos[idx] + 1) / (npos[idx] + nneg[idx] + 2)
                if w >= 1:
                    o = v3.order(100 * th + 1e-6 * v3.normalize(f, "rank"), [ids[i] for i in idx])
                else:
                    sb = (1 - w) * v3.normalize(f, "rank") + w * 100 * th
                    o = v3.mmr_order(sb, D[idx], cfg["mmr_k"], cfg["mmr_lambda"], [ids[i] for i in idx])
            sira = idx[o]
            uu = u_gr[k["id"]].set_index("ilan").reindex(links)
            fv = fayda(uu, AGIRLIK[wad])
            ot = oturum(rng_k, sira, fv, tur[s])
            for e in ot["olaylar"]:
                if e["vote_type"] == "positive":
                    npos[e["ilan"]] += 1
                elif e["vote_type"] == "negative":
                    nneg[e["ilan"]] += 1
            exp[kol[s]][sira[:10]] += 1 / np.log2(np.arange(2, 12))
            yeni = [giris_gunu[i] >= g - 2 and giris_gunu[i] >= 0 for i in sira[:10]]
            satir.append({"calisma": ad, "kosul": kosul, "agirlik": wad, "tohum": tohum, "gun": g, "sira_no": s,
                          "kol": "AB"[kol[s]], "tur": tur[s], "kisi": k["id"], "cv_dil": k["cv_dil"],
                          **{x: ot[x] for x in ("n_incelenen", "ilk_kabule_kadar", "bos_oturum", "begeni_orani",
                                                "memnuniyet", "fayda@10")},
                          "orakl_fayda@10": float(np.sort(fv[idx])[::-1][:10].mean()),
                          "yeni_ilan_payi@10": float(np.mean(yeni))})
        for a in (0, 1):
            gunluk.append({"calisma": ad, "kosul": kosul, "agirlik": wad, "tohum": tohum, "gun": g, "kol": "AB"[a],
                           "gini": M.gini(exp[a][etkin]), "kapsama": float((exp[a][etkin] > 0).mean())})
        # pool change
        cik = rng.choice(len(etkin), size=min(CIKAN, len(yedek)), replace=False)
        for j in sorted(cik, reverse=True):
            etkin.pop(j)
        for _ in range(len(cik)):
            i = yedek.pop()
            etkin.append(i)
            giris_gunu[i] = g + 1
    return satir, gunluk


def guc(df, metrik="memnuniyet", nler=(50, 100, 150, 200, 300), tekrar=1000, tohum=2026):
    from scipy.stats import mannwhitneyu
    rng = np.random.default_rng(tohum)
    a = df.loc[df["kol"] == "A", metrik].to_numpy(float)
    b = df.loc[df["kol"] == "B", metrik].to_numpy(float)
    out = []
    for n in nler:
        p = [mannwhitneyu(rng.choice(a, n), rng.choice(b, n)).pvalue < 0.05 for _ in range(tekrar)]
        out.append({"metrik": metrik, "n_kol_basina": n, "guc": float(np.mean(p)), "A_ort": a.mean(), "B_ort": b.mean()})
    return out


def main():
    ads = [f"saf_t{t}_A" for t in range(1, 6)]
    ads = [a for a in ads if hazir(a)]
    sat, gun = [], []
    for ad in ads:
        t = int(ad[5])
        for kosul in KOSULLAR:
            for wad in (("W1", "W2", "W3") if kosul == "w0.3" else ("W1",)):
                s, g = simule(ad, kosul, wad, t)
                sat += s
                gun += g
                print(ad, kosul, wad, "bitti", flush=True)
    # crossover: only the primary condition in half B
    for t in range(1, 6):
        if hazir(f"saf_t{t}_B"):
            s, g = simule(f"saf_t{t}_B", "w0.3", "W1", t)
            sat += s
            gun += g
    if not sat:
        print("veri yok")
        return
    d = pd.DataFrame(sat)
    tablo_yaz(d, BURASI / "kullanici_oturum.csv", 4)
    tablo_yaz(pd.DataFrame(gun), BURASI / "gunluk.csv", 4)
    d["yari"] = d["calisma"].str[-1]
    oz = d.groupby(["yari", "kosul", "agirlik", "kol"]).agg(
        n=("kisi", "size"), fayda10=("fayda@10", "mean"), memnuniyet=("memnuniyet", "mean"),
        begeni=("begeni_orani", "mean"), ilk_kabul_medyan=("ilk_kabule_kadar", "median"),
        bos_oturum=("bos_oturum", "mean"), yeni_ilan_payi=("yeni_ilan_payi@10", "mean")).reset_index()
    son = d[d["gun"] >= d["gun"].max() - 9].groupby(["yari", "kosul", "agirlik", "kol"])["fayda@10"].mean().rename("fayda10_son10gun")
    oz = oz.merge(son.reset_index(), on=["yari", "kosul", "agirlik", "kol"])
    tablo_yaz(oz, BURASI / "ozet.csv", 4)
    g = []
    birincil = d[(d["kosul"] == "w0.3") & (d["agirlik"] == "W1") & (d["yari"] == "A")]
    for mt in ("memnuniyet", "fayda@10"):
        g += guc(birincil, mt)
    tablo_yaz(pd.DataFrame(g), BURASI / "guc_analizi.csv", 4)
    print("Modül J tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
