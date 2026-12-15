"""Module J: simulation of the feedback ranker (arm B) against v3 with a dynamic listing pool."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import calisma, gecerli_kisiler, hazir, pkl, tablo_yaz, uyum_tablolari  # noqa: E402
from cekirdek import metrikler as M  # noqa: E402
from cekirdek.degerlendir import ranker_cfg  # noqa: E402
from cekirdek.fayda import AGIRLIK, fayda  # noqa: E402
from cekirdek.kullanici import OLCULER, oturum  # noqa: E402
from src.scoring import v3_ranker as v3  # noqa: E402

KOSULLAR = {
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


class Havuz:
    def __init__(self, rng, n, spam):
        sira = rng.permutation(n)
        self.etkin, self.yedek = list(sira[:ETKIN]), list(sira[ETKIN:])
        self.giris_gunu = dict.fromkeys(self.etkin, -1)
        self.arti, self.eksi = np.zeros(n), np.zeros(n)
        if spam:
            self.arti[self.etkin[0]] += 50

    def oyla(self, olaylar):
        for e in olaylar:
            if e["vote_type"] == "positive":
                self.arti[e["ilan"]] += 1
            elif e["vote_type"] == "negative":
                self.eksi[e["ilan"]] += 1

    def oy_puani(self, idx):
        return (self.arti[idx] + 1) / (self.arti[idx] + self.eksi[idx] + 2)

    def yeni_payi(self, ilanlar, gun) -> float:
        return float(np.mean([self.giris_gunu[i] >= max(gun - 2, 0) for i in ilanlar]))

    def yenile(self, rng, gun):
        cikan = rng.choice(len(self.etkin), size=min(CIKAN, len(self.yedek)), replace=False)
        for j in sorted(cikan, reverse=True):
            self.etkin.pop(j)
        for _ in cikan:
            i = self.yedek.pop()
            self.etkin.append(i)
            self.giris_gunu[i] = gun + 1


def kullanici_turu(rng, gurultu) -> str:
    r, toplam = rng.random(), 0
    for tur, oran in gurultu.items():
        toplam += oran
        if r < toplam:
            return tur
    return "normal"


def kol_sirasi(kol, w, f, oy_puani, D, ids, cfg):
    if kol == "B" and w >= 1:
        return v3.order(100 * oy_puani + 1e-6 * v3.normalize(f, "rank"), ids)
    if kol == "B":
        f = (1 - w) * v3.normalize(f, "rank") + w * 100 * oy_puani
    return v3.mmr_order(f, D, cfg["mmr_k"], cfg["mmr_lambda"], ids)


def simule(ad, kosul, agirlik, tohum):
    w, gurultu, spam = KOSULLAR[kosul]
    cfg = ranker_cfg()
    it = pkl(calisma(ad) / "ilan_tarafi.pkl")
    kullanicilar = list(gecerli_kisiler(ad))
    uyum_tablosu = uyum_tablolari(ad, it["link"])
    n, n_ilan = len(kullanicilar), len(it["link"])
    rng = np.random.default_rng(tohum * 7919)
    rng_oturum = np.random.default_rng(tohum * 104729 + sum(map(ord, kosul + agirlik)))
    gelis = rng.permutation(n)
    havuz = Havuz(rng, n_ilan, spam)
    turler = [kullanici_turu(rng, gurultu) for _ in range(n)]
    kollar = rng.permutation(np.repeat(["A", "B"], [n // 2, n - n // 2]))
    kimlik = {"calisma": ad, "kosul": kosul, "agirlik": agirlik, "tohum": tohum}
    oturumlar, gunluk = [], []
    for gun, bas in enumerate(range(0, n, GUN_KISI)):
        exposure = {"A": np.zeros(n_ilan), "B": np.zeros(n_ilan)}
        for s in range(bas, min(bas + GUN_KISI, n)):
            k, r = kullanicilar[gelis[s]]
            idx, kol = np.array(havuz.etkin), str(kollar[s])
            sira = idx[kol_sirasi(kol, w, AltKume(cfg, it, r).skor(idx), havuz.oy_puani(idx), it["D"][idx],
                                  [it["ids"][i] for i in idx], cfg)]
            f = fayda(uyum_tablosu(k["id"]), AGIRLIK[agirlik])
            ot = oturum(rng_oturum, sira, f, turler[s])
            havuz.oyla(ot["olaylar"])
            exposure[kol][sira[:10]] += 1 / np.log2(np.arange(2, 12))
            oturumlar.append({**kimlik, "gun": gun, "sira_no": s, "kol": kol, "tur": turler[s], "kisi": k["id"],
                              "cv_dil": k["cv_dil"], **{x: ot[x] for x in OLCULER},
                              "orakl_fayda@10": float(np.sort(f[idx])[::-1][:10].mean()),
                              "yeni_ilan_payi@10": havuz.yeni_payi(sira[:10], gun)})
        for kol, e in exposure.items():
            gunluk.append({**kimlik, "gun": gun, "kol": kol, "gini": M.gini(e[havuz.etkin]),
                           "kapsama": float((e[havuz.etkin] > 0).mean())})
        havuz.yenile(rng, gun)
    return oturumlar, gunluk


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


def kosu_listesi():
    for t in range(1, 6):
        for kosul in KOSULLAR:
            for agirlik in ("W1", "W2", "W3") if kosul == "w0.3" else ("W1",):
                yield f"saf_t{t}_A", kosul, agirlik, t
    for t in range(1, 6):
        yield f"saf_t{t}_B", "w0.3", "W1", t


def kol_ozeti(d) -> pd.DataFrame:
    anahtar = ["yari", "kosul", "agirlik", "kol"]
    ozet = d.groupby(anahtar).agg(
        n=("kisi", "size"), fayda10=("fayda@10", "mean"), memnuniyet=("memnuniyet", "mean"),
        begeni=("begeni_orani", "mean"), ilk_kabul_medyan=("ilk_kabule_kadar", "median"),
        bos_oturum=("bos_oturum", "mean"), yeni_ilan_payi=("yeni_ilan_payi@10", "mean")).reset_index()
    son_gunler = d[d["gun"] >= d["gun"].max() - 9].groupby(anahtar)["fayda@10"].mean()
    return ozet.merge(son_gunler.rename("fayda10_son10gun").reset_index(), on=anahtar)


def main():
    oturumlar, gunluk = [], []
    for ad, kosul, agirlik, tohum in kosu_listesi():
        if hazir(ad):
            o, g = simule(ad, kosul, agirlik, tohum)
            oturumlar += o
            gunluk += g
            print(ad, kosul, agirlik, "bitti", flush=True)
    if not oturumlar:
        print("veri yok")
        return
    d = pd.DataFrame(oturumlar)
    tablo_yaz(d, BURASI / "kullanici_oturum.csv", 4)
    tablo_yaz(pd.DataFrame(gunluk), BURASI / "gunluk.csv", 4)
    d["yari"] = d["calisma"].str[-1]
    tablo_yaz(kol_ozeti(d), BURASI / "ozet.csv", 4)
    birincil = d[(d["kosul"] == "w0.3") & (d["agirlik"] == "W1") & (d["yari"] == "A")]
    tablo_yaz(pd.DataFrame(guc(birincil, "memnuniyet") + guc(birincil, "fayda@10")), BURASI / "guc_analizi.csv", 4)
    print("Modül J tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
