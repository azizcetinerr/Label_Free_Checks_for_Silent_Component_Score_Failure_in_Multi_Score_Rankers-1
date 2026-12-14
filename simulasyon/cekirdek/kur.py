"""Builds the ranker (with real or stub models) and fills the skills of the synthetic listings with the production
extractor.

Real mode: config/config.yaml (read-only) + SkillNER (SkillExtractorModule) + mpnet + NLI, cached.
Fast mode: the stub models of tests/test_v3_parity.py (character n-gram hashing encoder, lexical NLI); the results
are meaningless and only show that the pipeline runs.
"""
from __future__ import annotations

import hashlib
import logging
import pickle
import sys
from pathlib import Path

import pandas as pd

SIM = Path(__file__).resolve().parents[1]
KOK = SIM.parent
sys.path.insert(0, str(KOK))
sys.path.insert(0, str(SIM))
from cekirdek.onbellek import OnbellekliKodlayici, OnbellekliNLI  # noqa: E402
from src.scoring.v3_ranker import DEFAULTS, NLIScorer, SentenceEncoder, V3Ranker  # noqa: E402

ONBELLEK = SIM / "onbellek"


class _SahteKodlayici:
    def __init__(self):
        from experiments.encoders import Encoder
        self.e, self._cache = Encoder("hash", "hashing"), {}

    def tokenizer(self):
        return None

    def encode(self, texts):
        out = self.e.encode([str(t) for t in texts], "query")
        self._cache.update({str(t): v for t, v in zip(texts, out)})
        return out


class _SahteNLI:
    def __init__(self):
        from experiments.encoders import NLIScorer as N
        self.n = N("lexical", backend="lexical")

    def entail(self, p, h, progress=None):
        return self.n.entail(p, h)


class _SahteCikarici:
    """Fast mode: finds the universe labels (lower case) that occur in the text."""

    def __init__(self, etiketler):
        self.et = sorted({e.lower() for e in etiketler}, key=len, reverse=True)
        self.max_text_length = 0

    def extract_skills_from_text(self, text):
        t = text.lower()
        return [e for e in self.et if e in t]


def yapilandirma():
    from src.utils.config_loader import load_config
    return load_config()


def siralayici_kur(hizli: bool, etiketler=(), logger=None, onbellek=ONBELLEK, onbelleksiz=False, cihaz=None):
    """onbelleksiz=True: NLI and encoder are not wrapped (the web path; determinism test). cihaz: "cpu"/"mps"."""
    logger = logger or logging.getLogger("simulasyon")
    if hizli:
        rk = V3Ranker({}, logger, skill_extractor=_SahteCikarici(etiketler), encoder=_SahteKodlayici(),
                      nli=_SahteNLI(), cache_dir=None)
        return rk
    from src.skill_extraction.skill_extractor import SkillExtractorModule
    cfg = yapilandirma()
    c = {**DEFAULTS, **(cfg.get("ranker_v3") or {})}
    if cihaz:
        c["device"] = cihaz
    ext = SkillExtractorModule(cfg, logger)
    if onbelleksiz:
        return V3Ranker({**cfg, "ranker_v3": c}, logger, skill_extractor=ext, cache_dir=None,
                        encoder=SentenceEncoder(c["encoder"], c["batch_size"], c["device"]),
                        nli=NLIScorer(c["nli_model"], c["batch_size"], c["device"]))
    enc = OnbellekliKodlayici(SentenceEncoder(c["encoder"], c["batch_size"], c["device"]), c["encoder"],
                              onbellek / "kodlayici.pkl")
    nli = OnbellekliNLI(NLIScorer(c["nli_model"], c["batch_size"], c["device"]), c["nli_model"],
                        onbellek / "nli.pkl")
    # listing cache in the simulation's own folder: the web's outputs/cache file is not written
    return V3Ranker(cfg, logger, skill_extractor=ext, cache_dir=onbellek, encoder=enc, nli=nli)


def onbellekleri_kaydet(rk):
    for x in (rk.enc, rk.nli):
        if hasattr(x, "kaydet"):
            x.kaydet()


def ilan_becerileri(rk, ilanlar: list, hizli: bool, onbellek=ONBELLEK) -> pd.DataFrame:
    """Fills extracted_skills of the synthetic listings with the PRODUCTION extractor (max_text_length and
    max_ngram_results from the config, as on the listing side; the CV side has no such limit)."""
    yol = onbellek / ("ilan_beceri_hizli.pkl" if hizli else "ilan_beceri.pkl")
    d = {}
    if yol.exists():
        with open(yol, "rb") as f:
            d = pickle.load(f)
    ext = rk.skill_extractor
    satir = []
    for il in ilanlar:
        h = hashlib.md5(il["full_description"].encode()).hexdigest()
        if h not in d:
            d[h] = list(ext.extract_skills_from_text(il["full_description"]))
        satir.append({k: v for k, v in il.items() if k != "dogru"} | {"extracted_skills": d[h]})
    yol.parent.mkdir(parents=True, exist_ok=True)
    with open(yol, "wb") as f:
        pickle.dump(d, f)
    return pd.DataFrame(satir)
