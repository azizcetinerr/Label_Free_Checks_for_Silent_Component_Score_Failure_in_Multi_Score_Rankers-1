"""Ranking metrics. `sira` = order of listing indices; `rel` = graded relevance by index (0-3).

nDCG@k uses graded gain (2^rel - 1) and an ideal built from the WHOLE list (same logic as the fix in
sentetik-veri/degerlendir.py). Bootstrap: resampling over persons, percentile interval.
"""
from __future__ import annotations

import numpy as np


def _kazanc(r):
    return 2.0 ** np.asarray(r, float) - 1


def dcg(kazanc, k):
    g = np.asarray(kazanc, float)[:k]
    return float((g / np.log2(np.arange(2, len(g) + 2))).sum())


def ndcg(sira, rel, k=10) -> float:
    rel = np.asarray(rel, float)
    ideal = dcg(np.sort(_kazanc(rel))[::-1], k)
    return dcg(_kazanc(rel[np.asarray(sira)]), k) / ideal if ideal > 0 else float("nan")


def p_at(sira, rel, k=10, esik=1) -> float:
    return float((np.asarray(rel)[np.asarray(sira)[:k]] >= esik).mean())


def recall_at(sira, rel, k=10, esik=1) -> float:
    rel = np.asarray(rel)
    n = int((rel >= esik).sum())
    return float((rel[np.asarray(sira)[:k]] >= esik).sum() / n) if n else float("nan")


def mrr(sira, rel, esik=1) -> float:
    r = np.asarray(rel)[np.asarray(sira)] >= esik
    i = np.flatnonzero(r)
    return float(1 / (i[0] + 1)) if len(i) else 0.0


def hit_at(sira, rel, k=10, esik=1) -> float:
    return float((np.asarray(rel)[np.asarray(sira)[:k]] >= esik).any())


def ihlal_orani(sira, ihlal, k=10) -> float:
    return float(np.asarray(ihlal, bool)[np.asarray(sira)[:k]].mean())


def ild(sira, emb, k=10) -> float:
    top = np.asarray(sira)[:k]
    S = emb[top] @ emb[top].T
    iu = np.triu_indices(len(top), 1)
    return float(1 - S[iu].mean())


def katalog_kapsama(siralar, n_ilan, k=10) -> float:
    return len({int(i) for s in siralar for i in np.asarray(s)[:k]}) / n_ilan


def gini(x) -> float:
    x = np.sort(np.asarray(x, float))
    if x.sum() == 0:
        return 0.0
    n = len(x)
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))


def maruziyet(siralar, n_ilan, k=10, tur="log") -> np.ndarray:
    """Total exposure per listing: position weight 1/log2(1+r) (first k)."""
    e = np.zeros(n_ilan)
    w = 1 / np.log2(np.arange(2, k + 2)) if tur == "log" else np.ones(k)
    for s in siralar:
        e[np.asarray(s)[:k]] += w
    return e


def kendall_tau(a, b, k=None) -> float:
    """Kendall τ of two rankings on their shared first-k set (whole list if k is None)."""
    from scipy.stats import kendalltau
    a, b = np.asarray(a), np.asarray(b)
    if k:
        ortak = [i for i in a[:k] if i in set(b[:k])]
    else:
        ortak = list(a)
    if len(ortak) < 2:
        return float("nan")
    pa = {int(i): r for r, i in enumerate(a)}
    pb = {int(i): r for r, i in enumerate(b)}
    return float(kendalltau([pa[int(i)] for i in ortak], [pb[int(i)] for i in ortak]).statistic)


def rbo(a, b, p=0.9, k=100) -> float:
    """Rank-biased overlap (Webber et al., 2010), truncated at k, lower bound without extrapolation."""
    a, b = list(np.asarray(a)[:k]), list(np.asarray(b)[:k])
    sa, sb, s = set(), set(), 0.0
    for d in range(1, k + 1):
        sa.add(a[d - 1]); sb.add(b[d - 1])
        s += p ** (d - 1) * len(sa & sb) / d
    return float((1 - p) * s)


def jaccard_at(a, b, k=10) -> float:
    x, y = set(np.asarray(a)[:k].tolist()), set(np.asarray(b)[:k].tolist())
    return len(x & y) / len(x | y)


def bootstrap_ga(degerler, n=2000, tohum=2026, fn=np.nanmean) -> tuple:
    v = np.asarray(degerler, float)
    v = v[~np.isnan(v)]
    if len(v) == 0:
        return (float("nan"), float("nan"), float("nan"))
    rng = np.random.default_rng(tohum)
    b = np.array([fn(v[rng.integers(0, len(v), len(v))]) for _ in range(n)])
    return float(fn(v)), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def bootstrap_fark(a, b, n=2000, tohum=2026) -> tuple:
    """Mean of the paired difference (a - b) and its 95% CI."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    m = ~(np.isnan(a) | np.isnan(b))
    return bootstrap_ga(a[m] - b[m], n, tohum)


def tum_metrikler(sira, rel, ihlal=None, emb=None, k=10) -> dict:
    out = {f"nDCG@{k}": ndcg(sira, rel, k), f"P@{k}": p_at(sira, rel, k), f"P@{k}_rel3": p_at(sira, rel, k, 3),
           f"Recall@{k}": recall_at(sira, rel, k), "Recall@50": recall_at(sira, rel, 50), "MRR": mrr(sira, rel),
           f"Hit@{k}": hit_at(sira, rel, k), "MRR_rel3": mrr(sira, rel, 3)}
    if ihlal is not None:
        out[f"ihlal@{k}"] = ihlal_orani(sira, ihlal, k)
    if emb is not None:
        out[f"ILD@{k}"] = ild(sira, emb, k)
    return out

