"""The web ranker (src/scoring/v3_ranker.py) must give the same scores and order as the paper code
(experiments/core.py, F_v3_noL). Runs without model downloads: hashing encoder + lexical NLI stand-in.

    python -m pytest tests/test_v3_parity.py      or      python tests/test_v3_parity.py
"""
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from experiments import core                                    # noqa: E402
from experiments.encoders import Encoder, NLIScorer             # noqa: E402
from src.scoring import v3_ranker as v3                          # noqa: E402

CFG = v3.DEFAULTS


class _Enc:                       # experiments' hashing encoder behind the web ranker's interface
    def __init__(self):
        self.e = Encoder("hash", "hashing")
        self._cache = {}

    def tokenizer(self):
        return None

    def encode(self, texts):
        out = self.e.encode(list(texts), "query")
        for t, v in zip(texts, out):
            self._cache[str(t)] = v
        return out


class _NLI:
    def __init__(self):
        self.n = NLIScorer("lexical", backend="lexical")

    def entail(self, p, h, progress=None):
        return self.n.entail(p, h)


def _data(seed=1, n=120):
    rnd = random.Random(seed)
    vocab = ["teamwork", "communication", "python", "cooking", "gardening", "photography", "first aid",
             "event planning", "social media", "teaching", "childcare", "carpentry", "french", "los", "en",
             "video editing", "marketing", "music", "sport", "driving", "e", "www", "Team Work"]
    words_en = "the and of to in we are looking for a volunteer who will help with activities".split()
    words_es = "el la de que y en los se del las por un para con no una su".split()
    rows = []
    for i in range(n):
        es = rnd.random() < 0.25
        desc = " ".join(rnd.choice(words_es if es else words_en) for _ in range(rnd.randint(0, 400)))
        skills = rnd.sample(vocab, rnd.randint(0, 8))
        rows.append({"link": f"https://youth.europa.eu/solidarity/opportunity/{1000 + i}_x",
                     "full_description": desc, "extracted_skills": str(skills)})
    cv = "\n".join(["Volunteer teacher for children, teamwork and communication every week",
                    "Python", "Photography and video editing for the local youth club website",
                    "short"])
    return pd.DataFrame(rows), cv, ["python", "teamwork", "photography", "Communication skills"]


def reference(df, cv, cv_skills_raw):
    """F_v3_noL and its MMR order, computed with the paper code."""
    stops = core.stopword_lists(CFG["stopword_languages"])
    sk = [core.clean_skills(eval(x), set(CFG["skill_stopwords"]), CFG["min_skill_length"]) for x in df["extracted_skills"]]
    desc = df["full_description"].fillna("").astype(str)
    langs = [core.detect_language(t, stops) for t in desc]
    lists = core.filter_listing_skills(sk, langs, stops, True, True)
    idf = core.idf_weights(lists)
    enc, nli = Encoder("hash", "hashing"), NLIScorer("lexical", backend="lexical")
    cv_skills = core.clean_skills(cv_skills_raw, set(CFG["skill_stopwords"]), CFG["min_skill_length"])
    best = core.best_skill_similarity(enc, lists, cv_skills)
    m_u, _ = core.matching_scores(lists, best, idf, CFG["tau_low"], CFG["tau_high"], True)
    paras = [ln.strip() for ln in cv.splitlines() if len(ln.strip()) > CFG["min_paragraph_chars"]]
    ev = core.skill_evidence(nli, [s for l in lists for s in l], paras, CFG["nli_hypothesis"])
    e_u = core.evidence_scores(lists, ev, idf, True)
    m = core.shrink_to_median(m_u, lists, idf, CFG["shrinkage_k"], True)
    e = core.shrink_to_median(e_u, lists, idf, CFG["shrinkage_k"], True)
    f = core.fuse({"M": m, "E": e}, CFG["weights"], CFG["normalization"])
    D = core.mean_chunk_embedding(enc.encode_chunked(desc.tolist(), "passage", CFG["chunk_tokens"], CFG["chunk_overlap"]))
    ids = df["link"].str.extract(r"/(\d+)_")[0].tolist()
    pos = core.mmr_order(f, D, CFG["mmr_k"], CFG["mmr_lambda"], ids)
    return m, e, f, pos


def test_parity():
    df, cv, cv_sk = _data()
    m, e, f, pos = reference(df, cv, cv_sk)
    r = v3.V3Ranker({}, encoder=_Enc(), nli=_NLI())
    out = r.rank(df, cv, cv_skills=v3.clean_skills(cv_sk, set(CFG["skill_stopwords"]), CFG["min_skill_length"]))
    exp_links = df["link"].iloc[pos].tolist()
    assert out["link"].tolist() == exp_links, "order differs"
    ref = pd.DataFrame({"link": df["link"], "M": m, "E": e, "F": f}).set_index("link").loc[exp_links]
    assert np.allclose(out["M_v3"], ref["M"]) and np.allclose(out["E_v3"], ref["E"]) and np.allclose(out["F_v3_noL"], ref["F"])
    return out, ref


if __name__ == "__main__":
    out, ref = test_parity()
    print(f"OK: {len(out)} listings; same order and scores as experiments/core.py (F_v3_noL). "
          f"Top 5: {out['listing_id'].head().tolist()}")
