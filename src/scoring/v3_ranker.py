"""Corrected ranker for the web (paper v3, without the letter score L = variant F_v3_noL).

The formulas are a one-to-one port of experiments/core.py and experiments/encoders.py (tag
`esco-talentclef`); tests/test_v3_parity.py checks that both give the same scores. Differences are only in
plumbing: listing-side work (language, description embeddings, skill embeddings) is cached on disk and
done when the listings are synced, so a participant's analysis computes only the CV-dependent parts.

    M  IDF-weighted soft coverage of the listing's skills by the CV skills:
       c = clip((s - tau_low) / (tau_high - tau_low), 0, 1), s = best cosine to any CV skill;
       shrunk toward the median: (n * M + k * median) / (n + k)
    E  CV evidence: highest entailment probability of "I have the skill of {skill}." over all CV
       paragraphs (lines longer than 20 characters), IDF-weighted over the listing's skills; shrunk the same way
    F  fusion of percentile ranks, weights M 0.5 / E 0.2 (normalised to 0.714 / 0.286)
    order  MMR on the first k = 20 positions, lambda = 0.7, description embeddings (chunk mean);
           ties by ascending listing id

The letter score L of the paper is not used: the site does not ask for a motivation letter.
"""
from __future__ import annotations

import ast
import hashlib
import importlib
import logging
import math
import pickle
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

VERSION = "v3_noL"

DEFAULTS = {
    "encoder": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
    "tau_low": 0.16540074348449707,      # experiments/out/sanity_esco.json (ESCO pairs)
    "tau_high": 0.7833597660064697,
    "skill_stopwords": ["com", "lo", "e", "m", "km", "www"],
    "min_skill_length": 2,
    "stopword_languages": ["en", "es", "fr", "it", "de", "nl", "pt", "pl", "ro", "el", "hr", "cs", "sk", "sl",
                           "hu", "fi", "sv", "da", "lt", "lv", "et", "bg", "tr", "ca"],
    "shrinkage_k": 5,
    "idf_weighting": True,
    "min_paragraph_chars": 20,
    "nli_model": "cross-encoder/nli-distilroberta-base",
    "nli_hypothesis": "I have the skill of {skill}.",
    "weights": {"M": 0.5, "E": 0.2},
    "normalization": "rank",
    "mmr_k": 20,
    "mmr_lambda": 0.7,
    "chunk_tokens": 120,
    "chunk_overlap": 20,
    "batch_size": 64,
    "device": "auto",
}


# ======================================================================= formulas (from experiments/core.py)
def clean_skills(skills, stopwords, min_length):
    out = []
    for s in skills:
        s = re.sub(r"\s+", " ", str(s).lower()).strip()
        if len(s) >= min_length and s not in stopwords and s not in out:
            out.append(s)
    return out


_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


def stopword_lists(langs) -> dict:
    return {l: importlib.import_module(f"spacy.lang.{l}.stop_words").STOP_WORDS for l in langs}


def detect_language(text, stops) -> str:
    """Language whose stopword list covers most words of the text ("unknown" for empty text)."""
    words = _WORD.findall(str(text).lower())
    if not words:
        return "unknown"
    return max(stops, key=lambda l: sum(w in stops[l] for w in words))


def filter_listing_skills(skill_lists, langs, stops, drop_stopwords=True, require_english=True):
    """Rule 1: drop skills that are a stopword in any listed language. Rule 2: non-English listings keep
    only skills that were also extracted from at least one English listing."""
    allstop = set().union(*stops.values()) if drop_stopwords else set()
    lists = [[s for s in lst if s not in allstop] for lst in skill_lists]
    if require_english:
        english = {s for lst, lg in zip(lists, langs) if lg == "en" for s in lst}
        lists = [lst if lg == "en" else [s for s in lst if s in english] for lst, lg in zip(lists, langs)]
    return lists


def idf_weights(skill_lists) -> dict:
    n = len(skill_lists)
    df = Counter(s for lst in skill_lists for s in set(lst))
    return {s: math.log((n + 1) / (c + 1)) + 1.0 for s, c in df.items()}


def matching_scores(skill_lists, best_sim, idf, tau_low, tau_high, use_idf=True) -> np.ndarray:
    """M: soft, IDF-weighted coverage (0-100)."""
    span = max(tau_high - tau_low, 1e-6)
    out = []
    for lst in skill_lists:
        if not lst:
            out.append(0.0)
            continue
        s = np.array([best_sim[x] for x in lst])
        w = np.array([idf[x] if use_idf else 1.0 for x in lst])
        c = np.clip((s - tau_low) / span, 0.0, 1.0)
        out.append(100 * float((w * c).sum() / w.sum()))
    return np.array(out)


def shrink_to_median(scores, skill_lists, idf, k, use_idf=True) -> np.ndarray:
    scores = np.asarray(scores, dtype=float)
    has = np.array([len(l) > 0 for l in skill_lists])
    weight = lambda s: idf[s] if use_idf else 1.0
    occ = [weight(s) for l in skill_lists for s in l]
    w_mean = float(np.mean(occ)) if occ else 1.0
    n = np.array([sum(weight(s) for s in l) / w_mean for l in skill_lists])
    med = float(np.median(scores[has])) if has.any() else 0.0
    denom = n + k
    return np.where(denom > 0, (n * scores + k * med) / np.where(denom > 0, denom, 1.0), med)


def evidence_scores(skill_lists, evidence, idf, use_idf=True) -> np.ndarray:
    out = []
    for lst in skill_lists:
        if not lst:
            out.append(0.0)
            continue
        e = np.array([evidence[x] for x in lst])
        w = np.array([idf[x] if use_idf else 1.0 for x in lst])
        out.append(100 * float((w * e).sum() / w.sum()))
    return np.array(out)


def mean_chunk_embedding(chunk_vecs) -> np.ndarray:
    m = np.stack([c.mean(axis=0) for c in chunk_vecs])
    return m / np.clip(np.linalg.norm(m, axis=1, keepdims=True), 1e-12, None)


def normalize(x, method):
    x = pd.Series(np.asarray(x, dtype=float))
    if method == "rank":
        return (100 * (x.rank(method="average") - 1) / max(len(x) - 1, 1)).to_numpy()
    if method == "zscore":
        sd = x.std()
        if not sd or np.isnan(sd):
            return np.full(len(x), 50.0)
        return (50 + 20 * (x - x.mean()) / sd).clip(0, 100).to_numpy()
    raise ValueError(method)


def fuse(scores: dict, weights: dict, method: str) -> np.ndarray:
    total = sum(weights.values())
    return sum(w / total * normalize(scores[k], method) for k, w in weights.items())


def _tie_key(ids) -> np.ndarray:
    ids = [str(i) for i in ids]
    if all(i.isdigit() for i in ids):
        return np.array([int(i) for i in ids], dtype=np.int64)
    return np.array(ids, dtype=object)


def order(scores, ids=None) -> np.ndarray:
    s = np.asarray(scores, dtype=float)
    if ids is None:
        return np.argsort(-s, kind="stable")
    key = _tie_key(ids)
    if key.dtype == object:
        idx = sorted(range(len(s)), key=lambda i: (-s[i], key[i]))
        return np.array(idx, dtype=np.int64)
    return np.lexsort((key, -s))


def mmr_order(scores, emb, k, lam, ids=None) -> np.ndarray:
    """Re-select the first k positions with MMR; the rest follow the score order."""
    base = order(scores, ids)
    if lam >= 1.0:
        return base
    s = np.asarray(scores, dtype=float)
    rel = (s - s.min()) / max(s.max() - s.min(), 1e-12)
    selected = [int(base[0])]
    remaining = [int(i) for i in base[1:]]
    max_sim = emb[remaining] @ emb[selected[0]]
    while len(selected) < min(k, len(base)):
        val = lam * rel[remaining] - (1 - lam) * max_sim
        j = int(np.argmax(val))
        pick = remaining.pop(j)
        max_sim = np.delete(max_sim, j)
        selected.append(pick)
        if remaining:
            max_sim = np.maximum(max_sim, emb[remaining] @ emb[pick])
    return np.array(selected + remaining)


def split_into_chunks(text: str, size=120, overlap=20, tokenizer=None) -> list:
    """Windows of `size` tokens with `overlap` tokens shared (experiments/encoders.py)."""
    if tokenizer is None:
        spans = [m.span() for m in re.finditer(r"\S+", text)]
    else:
        spans = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True,
                          verbose=False)["offset_mapping"]
    if len(spans) <= size:
        return [text]
    step, out = size - overlap, []
    for i in range(0, len(spans), step):
        w = spans[i:i + size]
        out.append(text[w[0][0]:w[-1][1]])
        if i + size >= len(spans):
            break
    return out


# ======================================================================= models (from experiments/encoders.py)
def _device(name: str = "auto"):
    import torch
    if name != "auto":
        return torch.device(name)
    if torch.cuda.is_available():
        return torch.device("cuda")
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


class SentenceEncoder:
    """L2-normalized sentence-transformers embeddings with an in-memory cache."""

    def __init__(self, name, batch_size=64, device="auto"):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(name, device=str(_device(device)))
        self.batch_size = batch_size
        self._cache: dict = {}

    def tokenizer(self):
        return self.model.tokenizer

    def encode(self, texts) -> np.ndarray:
        texts = [str(t) for t in texts]
        missing = [t for t in dict.fromkeys(texts) if t not in self._cache]
        if missing:
            vecs = self.model.encode(missing, batch_size=self.batch_size, normalize_embeddings=True,
                                     show_progress_bar=False)
            vecs = np.asarray(vecs, dtype=np.float32)
            vecs /= np.clip(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-12, None)
            for t, v in zip(missing, vecs):
                self._cache[t] = v
        return np.stack([self._cache[t] for t in texts]) if texts else np.zeros((0, 1), np.float32)


class NLIScorer:
    """P(entailment | premise, hypothesis) from a softmax over the three NLI classes."""

    def __init__(self, model_name, batch_size=64, device="auto"):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.batch_size = batch_size
        self.dev = _device(device)
        self.tok = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_name).to(self.dev).eval()
        l2i = {k.lower(): v for k, v in self.model.config.label2id.items()}
        if "entailment" not in l2i:
            raise ValueError(f"no entailment label in {self.model.config.label2id}")
        self.ent = l2i["entailment"]

    def entail(self, premises, hypotheses, progress=None) -> np.ndarray:
        import torch
        out, n = [], len(premises)
        for i in range(0, n, self.batch_size):
            enc = self.tok(premises[i:i + self.batch_size], hypotheses[i:i + self.batch_size],
                           padding=True, truncation=True, max_length=512, return_tensors="pt").to(self.dev)
            with torch.no_grad():
                p = torch.softmax(self.model(**enc).logits.float(), dim=-1)[:, self.ent]
            out.append(p.cpu().numpy())
            if progress:
                progress(min(i + self.batch_size, n) / n)
        return np.concatenate(out) if out else np.zeros(0, np.float32)


# ======================================================================= ranker
def _as_list(x):
    if isinstance(x, list):
        return x
    if isinstance(x, str):
        try:
            v = ast.literal_eval(x)
            return v if isinstance(v, list) else []
        except (ValueError, SyntaxError):
            return []
    return []


def listing_id(link: str) -> str:
    m = re.search(r"/(\d+)_", str(link))
    return m.group(1) if m else str(link)


class V3Ranker:
    """Loads the encoder and the NLI model once; ranks listings for one CV at a time.

    encoder / nli / stops can be injected (tests use a hashing encoder and a lexical NLI)."""

    def __init__(self, config: dict, logger: logging.Logger = None, skill_extractor=None, cache_dir=None,
                 encoder=None, nli=None, stops=None):
        self.cfg = {**DEFAULTS, **(config.get("ranker_v3") or {})}
        self.logger = logger or logging.getLogger(__name__)
        self.skill_extractor = skill_extractor
        c = self.cfg
        self.logger.info(f"Loading the v3 ranker ({VERSION}): {c['encoder']} + {c['nli_model']}")
        self.enc = encoder or SentenceEncoder(c["encoder"], c["batch_size"], c["device"])
        self.nli = nli or NLIScorer(c["nli_model"], c["batch_size"], c["device"])
        self.stops = stops or stopword_lists(c["stopword_languages"])
        self.cache_file = Path(cache_dir) / "v3_listing_cache.pkl" if cache_dir else None
        self._listing: dict = {}          # link -> {"h": description hash, "lang": ..., "doc": unit vector}
        self._load_cache()

    # --------------------------------------------------------------- listing-side cache
    def _load_cache(self):
        if self.cache_file and self.cache_file.exists():
            try:
                with open(self.cache_file, "rb") as f:
                    data = pickle.load(f)
                if data.get("encoder") == self.cfg["encoder"]:
                    self._listing = data.get("listing", {})
                    self.enc._cache.update(data.get("skills", {}))
                    self.logger.info(f"   v3 cache: {len(self._listing)} listings, {len(data.get('skills', {}))} skills")
            except Exception as e:
                self.logger.warning(f"Could not read the v3 cache: {e}")

    def _save_cache(self, skills):
        if not self.cache_file:
            return
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.cache_file.with_suffix(".tmp")
        with open(tmp, "wb") as f:
            pickle.dump({"encoder": self.cfg["encoder"], "listing": self._listing,
                         "skills": {s: self.enc._cache[s] for s in skills if s in self.enc._cache}}, f)
        tmp.replace(self.cache_file)

    @staticmethod
    def _hash(text):
        return hashlib.md5(text.encode("utf-8")).hexdigest()

    def _listing_skill_lists(self, df):
        c = self.cfg
        raw = [clean_skills(_as_list(x), set(c["skill_stopwords"]), c["min_skill_length"])
               for x in df["extracted_skills"]]
        langs = [self._listing[l]["lang"] for l in df["link"]]
        return filter_listing_skills(raw, langs, self.stops, True, True)

    def prepare(self, df: pd.DataFrame, progress=None) -> int:
        """Language and description embedding (chunk mean) of every listing not cached yet, plus the
        embeddings of all listing skills. Returns the number of newly prepared listings."""
        c = self.cfg
        desc = df["full_description"].fillna("").astype(str).tolist()
        todo = [(l, d) for l, d in zip(df["link"], desc)
                if l not in self._listing or self._listing[l]["h"] != self._hash(d)]
        if todo:
            self.logger.info(f"v3: preparing {len(todo)} listings (language + description embeddings)...")
            tok = self.enc.tokenizer()
            for i in range(0, len(todo), 64):
                part = todo[i:i + 64]
                chunks = [split_into_chunks(d, c["chunk_tokens"], c["chunk_overlap"], tok) for _, d in part]
                flat = self.enc.encode([x for cs in chunks for x in cs])
                j = 0
                for (link, d), cs in zip(part, chunks):
                    vecs = flat[j:j + len(cs)]
                    j += len(cs)
                    self._listing[link] = {"h": self._hash(d), "lang": detect_language(d, self.stops),
                                           "doc": mean_chunk_embedding([vecs])[0]}
                # the description cache is not needed after this point; keep only skills in memory
                for cs in chunks:
                    for x in cs:
                        self.enc._cache.pop(x, None)
                if progress:
                    progress(min(i + 64, len(todo)) / len(todo))
        lists = self._listing_skill_lists(df)
        skills = sorted({s for l in lists for s in l})
        self.enc.encode(skills)
        if todo:
            self._save_cache(skills)
        return len(todo)

    # --------------------------------------------------------------- CV side
    def cv_skills(self, cv_text: str) -> list:
        """CV skills with the same SkillNER extractor that produced the listing skills, no truncation."""
        c = self.cfg
        if self.skill_extractor is None:
            return []
        old = getattr(self.skill_extractor, "max_text_length", None)
        try:
            if old is not None:
                self.skill_extractor.max_text_length = 0
            raw = self.skill_extractor.extract_skills_from_text(cv_text)
        finally:
            if old is not None:
                self.skill_extractor.max_text_length = old
        return clean_skills(raw, set(c["skill_stopwords"]), c["min_skill_length"])

    def rank(self, df: pd.DataFrame, cv_text: str, cv_skills=None, progress=None) -> pd.DataFrame:
        """Returns the listings in the final order with the v3 scores and the legacy score columns."""
        c = self.cfg
        step = progress or (lambda frac, stage: None)
        df = df.drop_duplicates(subset="link").reset_index(drop=True)
        self.prepare(df)
        lists = self._listing_skill_lists(df)
        idf = idf_weights(lists)
        use_idf = c["idf_weighting"]

        # M
        step(0.05, "match")
        if cv_skills is None:
            cv_skills = self.cv_skills(cv_text)
        uniq = sorted({s for l in lists for s in l})
        if uniq and cv_skills:
            best = (self.enc.encode(uniq) @ self.enc.encode(cv_skills).T).max(axis=1)
            best_sim = dict(zip(uniq, best.astype(float)))
        else:
            best_sim = {s: 0.0 for s in uniq}
        m_u = matching_scores(lists, best_sim, idf, c["tau_low"], c["tau_high"], use_idf)

        # E
        step(0.15, "evidence")
        paragraphs = [ln.strip() for ln in str(cv_text).splitlines() if len(ln.strip()) > c["min_paragraph_chars"]]
        if paragraphs and uniq:
            prem, hyp = [], []
            for s in uniq:
                h = c["nli_hypothesis"].format(skill=s)
                prem += paragraphs
                hyp += [h] * len(paragraphs)
            p = self.nli.entail(prem, hyp, progress=lambda f: step(0.15 + 0.75 * f, "evidence"))
            evidence = dict(zip(uniq, p.reshape(len(uniq), len(paragraphs)).max(axis=1).astype(float)))
        else:
            evidence = {s: 0.0 for s in uniq}
        e_u = evidence_scores(lists, evidence, idf, use_idf)

        # shrinkage, fusion, MMR
        step(0.92, "rank")
        k = c["shrinkage_k"]
        m = shrink_to_median(m_u, lists, idf, k, use_idf) if k is not None else m_u
        e = shrink_to_median(e_u, lists, idf, k, use_idf) if k is not None else e_u
        f = fuse({"M": m, "E": e}, c["weights"], c["normalization"])
        ids = [listing_id(l) for l in df["link"]]
        D = np.stack([self._listing[l]["doc"] for l in df["link"]])
        pos = mmr_order(f, D, c["mmr_k"], c["mmr_lambda"], ids)

        out = df.copy()
        out["listing_id"] = ids
        out["lang"] = [self._listing[l]["lang"] for l in df["link"]]
        out["skills_v3"] = lists
        out["M_unshrunk"], out["E_unshrunk"] = m_u, e_u
        out["M_v3"], out["E_v3"], out["F_v3_noL"] = m, e, f
        # legacy column names (results page, event log, export): S = the letter score, not used in v3_noL
        out["M_Score_Raw"], out["R_Score_Raw"], out["S_Score_Raw"] = m, e, np.nan
        out["M_Score_Normalized"] = normalize(m, c["normalization"])
        out["R_Score_Normalized"] = normalize(e, c["normalization"])
        out["S_Score_Normalized"] = np.nan
        out["M_Score"], out["R_Score"], out["S_Score"] = m, e, np.nan
        out["Final_Score"] = out["Fair_Score"] = f
        out = out.iloc[pos].reset_index(drop=True)
        out["v3_rank"] = np.arange(1, len(out) + 1)
        self.logger.info(f"v3 ({VERSION}): {len(out)} listings ranked; CV skills {len(cv_skills)}, "
                         f"CV paragraphs {len(paragraphs)}, distinct listing skills {len(uniq)}")
        return out
