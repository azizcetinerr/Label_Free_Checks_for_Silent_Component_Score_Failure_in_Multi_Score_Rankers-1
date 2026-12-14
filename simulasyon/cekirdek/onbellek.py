"""Disk caches for model calls (injected without touching the ranker code).

OnbellekliNLI       (model, premise, hypothesis) -> P(entailment). The pattern of sentetik-veri/degerlendir.py with
                    the model name in the key. V3Ranker(..., nli=OnbellekliNLI(...)).
OnbellekliKodlayici (model, text) -> unit vector. The interface V3Ranker expects: encode, tokenizer, _cache.

Note (earlier finding, sentetik-veri/sonuclar/REPORT.md): cached NLI values can differ by ~3e-5 from the uncached
path because the neighbours in a batch differ; in rank-based fusion near-ties can swap.
Module G measures this separately.
"""
from __future__ import annotations

import pickle
import time
from pathlib import Path

import numpy as np


def _yukle(yol: Path, model: str) -> dict:
    if yol and yol.exists():
        with open(yol, "rb") as f:
            d = pickle.load(f)
        if d.get("model") != model:
            raise ValueError(f"{yol} başka bir model için ({d.get('model')} != {model})")
        return d["veri"]
    return {}


def _kaydet(yol: Path, model: str, veri: dict):
    if not yol:
        return
    yol.parent.mkdir(parents=True, exist_ok=True)
    tmp = yol.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        pickle.dump({"model": model, "veri": veri}, f, protocol=pickle.HIGHEST_PROTOCOL)
    tmp.replace(yol)


class OnbellekliNLI:
    def __init__(self, nli, model_adi: str, yol=None):
        self.nli, self.model = nli, model_adi
        self.yol = Path(yol) if yol else None
        self.d = _yukle(self.yol, model_adi)
        self.model_cagrisi = 0
        self._kayitli = 0

    def entail(self, premises, hypotheses, progress=None):
        anahtar = list(zip(premises, hypotheses))
        eksik = [k for k in dict.fromkeys(anahtar) if k not in self.d]
        if eksik:
            p = self.nli.entail([k[0] for k in eksik], [k[1] for k in eksik])
            self.d.update(zip(eksik, map(float, p)))
            self.model_cagrisi += len(eksik)
        if progress:
            progress(1.0)
        return np.array([self.d[k] for k in anahtar], dtype=np.float32)

    def on_hesapla(self, premisler, hipotezler, parca=4096, kayit_her=20):
        ciftler = [(p, h) for p in premisler for h in hipotezler if (p, h) not in self.d]
        ciftler.sort(key=lambda k: len(k[0]) + len(k[1]))     # similar length -> little padding
        t0 = time.time()
        for i in range(0, len(ciftler), parca):
            self.entail([k[0] for k in ciftler[i:i + parca]], [k[1] for k in ciftler[i:i + parca]])
            if (i // parca) % kayit_her == kayit_her - 1 or i + parca >= len(ciftler):
                self.kaydet()
                print(f"   NLI ön hesap: {min(i + parca, len(ciftler))}/{len(ciftler)} çift, {time.time() - t0:.0f} sn",
                      flush=True)
        return len(ciftler)

    def kaydet(self):
        if self.model_cagrisi != self._kayitli:
            _kaydet(self.yol, self.model, self.d)
            self._kayitli = self.model_cagrisi


class OnbellekliKodlayici:
    """Replaces the V3Ranker encoder; `_cache` is the ranker's in-memory cache (prepare() deletes description
    chunks from it), `kalici` is written to disk."""

    def __init__(self, enc, model_adi: str, yol=None):
        self.enc, self.model = enc, model_adi
        self.yol = Path(yol) if yol else None
        self.kalici = _yukle(self.yol, model_adi)
        self._cache: dict = {}
        self.model_cagrisi = 0
        self._kayitli = 0

    def tokenizer(self):
        return self.enc.tokenizer()

    def encode(self, texts) -> np.ndarray:
        texts = [str(t) for t in texts]
        eksik = [t for t in dict.fromkeys(texts) if t not in self._cache and t not in self.kalici]
        if eksik:
            v = self.enc.encode(eksik)
            self.kalici.update(zip(eksik, v))
            self.model_cagrisi += len(eksik)
        for t in texts:
            if t not in self._cache:
                self._cache[t] = self.kalici[t]
        return np.stack([self._cache[t] for t in texts]) if texts else np.zeros((0, 1), np.float32)

    def kaydet(self):
        if self.model_cagrisi != self._kayitli:
            _kaydet(self.yol, self.model, self.kalici)
            self._kayitli = self.model_cagrisi
