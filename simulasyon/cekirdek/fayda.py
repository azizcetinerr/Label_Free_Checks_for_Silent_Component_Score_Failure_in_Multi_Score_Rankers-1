"""Simulated user utility (ANALIZ_PLANI §3): any constraint violation -> 0; otherwise w·(coverage, topic, country, duration)."""
from __future__ import annotations

import numpy as np
import pandas as pd

AGIRLIK = {"W1": (0.4, 0.3, 0.2, 0.1), "W2": (0.25, 0.25, 0.25, 0.25), "W3": (0.2, 0.5, 0.2, 0.1)}


def fayda(uyum: pd.DataFrame, w=AGIRLIK["W1"]) -> np.ndarray:
    v = (w[0] * uyum["beceri_kapsama"] + w[1] * uyum["konu_uyumu"] + w[2] * uyum["ulke_uyumu"]
         + w[3] * uyum["sure_uyumu"]).to_numpy(float)
    return np.where(uyum["n_ihlal"].to_numpy() > 0, 0.0, v)


def rastgele_agirliklar(n=200, tohum=2026):
    return [tuple(x) for x in np.random.default_rng(tohum).dirichlet([1, 1, 1, 1], n)]
