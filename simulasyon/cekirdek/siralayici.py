"""The v3 ranker and its variants behind one interface. Production code (src/scoring/v3_ranker.py) is not changed:
models are injected and the formulas are called from the functions there.

The heavy part (raw per-person values of M and E, L, skill similarities, NLI evidence) is computed once by
`bilesenler()` and stored; the variants (`siralama(b, ad)`) are built model-free from the stored components. The
order of the `v3_noL` (web) variant is identical to V3Ranker.rank() (tests/test_simulasyon_cekirdek.py).

Variants
    v3_noL        web: shrinkage k=5, rank-based fusion M 0.5 / E 0.2, MMR λ=0.7 on the first 20
    v3_L          paper: + L (letter-listing), weights M 0.5 / L 0.3 / E 0.2
    yalniz_M, yalniz_E, yalniz_L     single score, shrunk, plain ranking (no MMR)
    v3_noL_mmrsiz                    MMR off
    v3_noL_buzulmesiz                k = None (unshrunk M and E), MMR on
    v3_noL_k=<k>                     k ∈ {0, 2.5, 10}
    v3_noL_zskor                     z-score fusion
    v3_noL_mmr=<λ>                   λ ∈ {0.2, 0.4, 0.5, 0.6, 0.8, 0.9, 1.0}
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK))
from src.scoring import v3_ranker as v3  # noqa: E402

VARYANTLAR = (["v3_noL", "v3_L", "yalniz_M", "yalniz_E", "yalniz_L", "v3_noL_mmrsiz", "v3_noL_buzulmesiz",
               "v3_noL_zskor"] + [f"v3_noL_k={k:g}" for k in (0, 2.5, 10)]
              + [f"v3_noL_mmr={l:g}" for l in (0.2, 0.4, 0.5, 0.6, 0.8, 0.9, 1.0)])


class IlanTarafi:
    """The person-independent part for a listing set: skill lists, IDF, description vectors, chunk vectors."""

    def __init__(self, rk: v3.V3Ranker, df: pd.DataFrame):
        self.rk = rk
        self.df = df.drop_duplicates(subset="link").reset_index(drop=True)
        rk.prepare(self.df)
        self.lists = rk._listing_skill_lists(self.df)
        self.idf = v3.idf_weights(self.lists)
        self.uniq = sorted({s for l in self.lists for s in l})
        self.ids = [v3.listing_id(l) for l in self.df["link"]]
        self.D = np.stack([rk._listing[l]["doc"] for l in self.df["link"]])
        self.lang = [rk._listing[l]["lang"] for l in self.df["link"]]
        self._parcalar = None

    def parca_vektorleri(self):
        """Vectors of the description chunks for L and the dense baseline (120/20 tokens, as in the paper)."""
        if self._parcalar is None:
            c, tok = self.rk.cfg, self.rk.enc.tokenizer()
            self._parcalar = []
            for d in self.df["full_description"].fillna("").astype(str):
                cs = v3.split_into_chunks(d, c["chunk_tokens"], c["chunk_overlap"], tok)
                self._parcalar.append(self.rk.enc.encode(cs))
        return self._parcalar


def bilesenler(it: IlanTarafi, cv_text: str, cv_skills: list, mektup: str = "") -> dict:
    """The same steps as V3Ranker.rank(); returns the intermediate values."""
    rk, c = it.rk, it.rk.cfg
    if it.uniq and cv_skills:
        best = (rk.enc.encode(it.uniq) @ rk.enc.encode(cv_skills).T).max(axis=1)
        best_sim = dict(zip(it.uniq, best.astype(float)))
    else:
        best_sim = {s: 0.0 for s in it.uniq}
    m_u = v3.matching_scores(it.lists, best_sim, it.idf, c["tau_low"], c["tau_high"], c["idf_weighting"])
    par = [ln.strip() for ln in str(cv_text).splitlines() if len(ln.strip()) > c["min_paragraph_chars"]]
    if par and it.uniq:
        prem, hyp = [], []
        for s in it.uniq:
            h = c["nli_hypothesis"].format(skill=s)
            prem += par
            hyp += [h] * len(par)
        p = rk.nli.entail(prem, hyp).reshape(len(it.uniq), len(par))
        evidence = dict(zip(it.uniq, p.max(axis=1).astype(float)))
        en_iyi_satir = dict(zip(it.uniq, p.argmax(axis=1).tolist()))
    else:
        evidence, en_iyi_satir = {s: 0.0 for s in it.uniq}, {}
    e_u = v3.evidence_scores(it.lists, evidence, it.idf, c["idf_weighting"])
    L = None
    if mektup:
        q = rk.enc.encode([mektup])[0]
        L = 100 * np.array([float((ch @ q).max()) for ch in it.parca_vektorleri()])
    return {"m_u": m_u, "e_u": e_u, "L": L, "best_sim": np.array([best_sim[s] for s in it.uniq], dtype=np.float32),
            "evidence": np.array([evidence[s] for s in it.uniq], dtype=np.float32),
            "en_iyi_satir": en_iyi_satir, "paragraflar": par, "cv_skills": list(cv_skills)}


def _shrink(it, x, k, use_idf=True):
    return x if k is None else v3.shrink_to_median(x, it.lists, it.idf, k, use_idf)


def skorlar(it: IlanTarafi, b: dict, ad: str) -> np.ndarray:
    """Fusion score of the variant (before MMR)."""
    c = it.rk.cfg
    k = c["shrinkage_k"]
    if ad.startswith("v3_noL_k="):
        k = float(ad.split("=")[1])
    if ad == "v3_noL_buzulmesiz":
        k = None
    m, e = _shrink(it, b["m_u"], k), _shrink(it, b["e_u"], k)
    if ad == "yalniz_M":
        return m
    if ad == "yalniz_E":
        return e
    if ad in ("yalniz_L", "v3_L"):
        if b["L"] is None:
            raise ValueError("L için mektup gerekli")
        if ad == "yalniz_L":
            return b["L"]
        return v3.fuse({"M": m, "L": b["L"], "E": e}, {"M": 0.5, "L": 0.3, "E": 0.2}, c["normalization"])
    norm = "zscore" if ad == "v3_noL_zskor" else c["normalization"]
    return v3.fuse({"M": m, "E": e}, c["weights"], norm)


def siralama(it: IlanTarafi, b: dict, ad: str = "v3_noL") -> np.ndarray:
    """Order of listing indices (0 = first)."""
    c = it.rk.cfg
    f = skorlar(it, b, ad)
    if ad.startswith("yalniz_") or ad == "v3_noL_mmrsiz":
        return v3.order(f, it.ids)
    lam = float(ad.split("=")[1]) if ad.startswith("v3_noL_mmr=") else c["mmr_lambda"]
    return v3.mmr_order(f, it.D, c["mmr_k"], lam, it.ids)
