"""Comparison baselines: random, popularity, BM25, TF-IDF, dense profile and oracle (ceiling)."""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK))
from src.scoring import v3_ranker as v3  # noqa: E402

from experiments import core  # noqa: E402


def rastgele(n, tohum) -> np.ndarray:
    return np.random.default_rng(tohum).permutation(n)


def populerlik(konular: list, ids) -> np.ndarray:
    say = Counter(konular)
    return v3.order(np.array([say[k] for k in konular], float), ids)


def bm25(sorgu, aciklamalar, ids) -> np.ndarray:
    return v3.order(core.bm25_scores(sorgu, aciklamalar), ids)


def tfidf(sorgu, aciklamalar, ids) -> np.ndarray:
    return v3.order(core.tfidf_scores(sorgu, aciklamalar), ids)


def yogun(it, sorgu) -> np.ndarray:
    c, tok = it.rk.cfg, it.rk.enc.tokenizer()
    cs = v3.split_into_chunks(sorgu, c["chunk_tokens"], c["chunk_overlap"], tok)
    q = v3.mean_chunk_embedding([it.rk.enc.encode(cs)])[0]
    s = np.array([float((ch @ q).max()) for ch in it.parca_vektorleri()])
    return v3.order(s, it.ids)


def orakl(rel, kapsama, konu, ids) -> np.ndarray:
    s = np.asarray(rel, float) * 10 + np.asarray(kapsama, float) + 0.01 * np.asarray(konu, float)
    return v3.order(s, ids)
