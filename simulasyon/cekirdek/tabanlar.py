"""Comparison baselines: random, popularity, BM25, TF-IDF, dense profile, oracle.

BM25/TF-IDF/dense follow the definitions of the paper code (experiments/core.py, run.py): query = CV text + letter;
dense = highest cosine between the normalized mean of the profile chunks and the description chunks.
The oracle uses the ground-truth table (ceiling); it is not a real system.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK))
from experiments import core  # noqa: E402
from src.scoring import v3_ranker as v3  # noqa: E402

def rastgele(n, tohum) -> np.ndarray:
    return np.random.default_rng(tohum).permutation(n)


def populerlik(konular: list, ids) -> np.ndarray:
    """Frequency of the listing's main topic in the pool (person-independent; ties by listing id)."""
    say = Counter(konular)
    return v3.order(np.array([say[k] for k in konular], float), ids)


def bm25(sorgu, aciklamalar, ids) -> np.ndarray:
    return v3.order(core.bm25_scores(sorgu, aciklamalar), ids)


def tfidf(sorgu, aciklamalar, ids) -> np.ndarray:
    return v3.order(core.tfidf_scores(sorgu, aciklamalar), ids)


def yogun(it, sorgu) -> np.ndarray:
    c, tok = it.rk.cfg, it.rk.enc.tokenizer()
    q = v3.mean_chunk_embedding([it.rk.enc.encode(v3.split_into_chunks(sorgu, c["chunk_tokens"], c["chunk_overlap"], tok))])[0]
    s = np.array([float((ch @ q).max()) for ch in it.parca_vektorleri()])
    return v3.order(s, it.ids)


def orakl(rel, kapsama, konu, ids) -> np.ndarray:
    """rel, then skill coverage, then topic match (descending)."""
    s = np.asarray(rel, float) * 10 + np.asarray(kapsama, float) + 0.01 * np.asarray(konu, float)
    return v3.order(s, ids)
