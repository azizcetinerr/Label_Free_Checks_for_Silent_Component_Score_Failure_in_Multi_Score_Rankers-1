"""Descriptive values for manuscript table cells that were empty (added before review; no new hypothesis tests).

  python -m experiments.table_gaps pairs|random|mold|synthetic|all

Writes experiments/out/extra/table_gaps.json.
"""
from __future__ import annotations

import argparse
import json
import logging
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import metrics
from .anisotropy import ESCO_PAIRS, RawNoMaskXLMR

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "out" / "extra" / "table_gaps.json"
log = logging.getLogger("table_gaps")
VARIANTS = ("standardized", "all_but_the_top_D7", "whitening_k256")


def unit(x):
    return x / np.clip(np.linalg.norm(x, axis=1, keepdims=True), 1e-12, None)


def cos_auc(a, b, y):
    return float(metrics.roc_auc((unit(a) * unit(b)).sum(1), y))


def fit_postprocess(X: np.ndarray) -> dict:
    mu, sd = X.mean(0), X.std(0)
    Xc = X - mu
    _, _, Vt = np.linalg.svd(Xc, full_matrices=False)
    P = Vt[:7]
    U, S, _ = np.linalg.svd(np.cov(Xc, rowvar=False))
    W = U / np.sqrt(np.clip(S, 1e-12, None))
    return {"standardized": lambda Z: (Z - mu) / np.clip(sd, 1e-12, None),
            "all_but_the_top_D7": lambda Z: (Z - mu) - (Z - mu) @ P.T @ P,
            "whitening_k256": lambda Z: (Z - mu) @ W[:, :256]}


def esco_fit(enc):
    pairs = pd.read_csv(ESCO_PAIRS)
    cache: dict = {}
    a = enc.cached(pairs.skill_a.astype(str).tolist(), cache)
    b = enc.cached(pairs.skill_b.astype(str).tolist(), cache)
    X = np.stack(list(cache.values()))
    return pairs, a, b, X, fit_postprocess(X)


def stage_pairs(cfg, enc, store):
    pairs, a, b, X, tf = esco_fit(enc)
    y = pairs.related.to_numpy()
    ref_pp = json.loads((ROOT / "experiments/out/extra/postprocess.json").read_text())["variants"]
    esco = {"raw": [cos_auc(a, b, y), ref_pp["raw"]["auc_related_vs_unrelated"]]}
    for v in VARIANTS:
        esco[v] = [cos_auc(tf[v](a), tf[v](b), y), ref_pp[v]["auc_related_vs_unrelated"]]
    log.info(f"ESCO check (recomputed, stored): {esco}")

    hand = pd.read_csv(ROOT / cfg["paths"]["skill_pairs"])
    hc: dict = {}
    ha = enc.cached(hand.skill_a.astype(str).tolist(), hc)
    hb = enc.cached(hand.skill_b.astype(str).tolist(), hc)
    yh = hand.related.to_numpy()
    raw = cos_auc(ha, hb, yh)
    ref = json.loads((ROOT / "experiments/out/dim741_pair_auc.json").read_text())["hand_full_auc"]
    log.info(f"hand pairs, untransformed: {raw:.4f} (table / dim741_pair_auc.json: {ref})")
    if round(raw, 3) != round(ref, 3):
        raise SystemExit(f"STOP: untransformed AUC on the 100 pairs is {raw:.4f}, not {ref}; encoding differs.")
    store["pairs"] = {
        "n_pairs": int(len(hand)), "n_related": int(yh.sum()),
        "statistics_estimated_on": f"{len(X)} distinct ESCO phrases of esco_pairs.csv, no labels; not on the 100 pairs",
        "untransformed_auc": raw, "untransformed_auc_reference": ref,
        "auc": {v: cos_auc(tf[v](ha), tf[v](hb), yh) for v in VARIANTS},
        "esco_auc_check_recomputed_vs_postprocess_json": esco,
        "status": "added before review; descriptive, not tested"}
    log.info(f"hand pairs, postprocessed: {store['pairs']['auc']}")


def stage_random(cfg, store):
    from . import core
    from .encoders import make_encoder
    out = ROOT / cfg["paths"]["out_dir"]
    diag = json.loads((out / "diagnostics.json").read_text())
    rk = json.loads((out / "rankings.json").read_text())
    df, _ = core.load_listings(cfg)
    ids = df["listing_id"].to_numpy()
    k, seed, n_lists = cfg["evaluation"]["k"], cfg["seed"], diag["ILD@10_random_lists"]["n_lists"]
    enc = make_encoder(diag["v3"]["encoder"], cfg["encoders"]["batch_size"], cfg["encoders"]["device"])
    ch = cfg["encoders"]["passage_chunks"]
    chunks = enc.encode_chunked(df["description"].tolist(), "passage", ch["tokens"], ch["overlap"])
    D = core.mean_chunk_embedding(chunks)
    pos_of = {i: p for p, i in enumerate(ids)}
    main = rk["main"]
    top = {pos_of[i] for i in rk["rankings"][main][:k]}
    rng = np.random.default_rng(seed)
    ild, shared = [], []
    for _ in range(n_lists):
        idx = list(rng.choice(len(D), k, replace=False))
        ild.append(metrics.intra_list_diversity(idx, D, k))
        shared.append(len(top & {int(i) for i in idx}))
    ild, shared = np.array(ild), np.array(shared)
    ref = diag["ILD@10_random_lists"]
    check = {q: [float(np.percentile(ild, p)), ref[q]] for q, p in (("median", 50), ("p025", 2.5), ("p975", 97.5))}
    log.info(f"ILD of the random lists (recomputed, stored): {check}")
    if max(abs(a - b) for a, b in check.values()) > 1e-3:
        raise SystemExit("STOP: the random lists do not reproduce the stored ILD distribution")
    store["random"] = {
        "main_ranking": main, "n_listings": int(len(D)), "n_lists": int(n_lists), "seed": int(seed), "k": int(k),
        "shared_with_main_first_ten": {"median": float(np.median(shared)), "p025": float(np.percentile(shared, 2.5)),
                                       "p975": float(np.percentile(shared, 97.5)), "mean": float(shared.mean()),
                                       "expected_mean": k * k / len(D),
                                       "distribution": {int(v): int((shared == v).sum()) for v in np.unique(shared)}},
        "ild_check_recomputed_vs_diagnostics_json": check,
        "status": "added before review; descriptive, not tested"}
    log.info(f"shared with the main first ten: {store['random']['shared_with_main_first_ten']}")


SIBLING = Path.home() / "Desktop" / "Tubitak_Proje1"


def _first(*paths):
    return next((p for p in paths if p.exists()), paths[-1])


def spearman(a, b):
    return float(pd.Series(a).rank().corr(pd.Series(b).rank()))


def mean_max_cosine(query_vectors, skill_vectors):
    return 100 * float((query_vectors @ skill_vectors.T).max(1).mean())


def mold_snapshot(cfg, enc, transforms):
    import ast

    from . import core
    out, sk = ROOT / cfg["paths"]["out_dir"], cfg["skills"]
    cv_file = _first(out / "cv_skills_used.txt", SIBLING / "experiments/out/cv_skills_used.txt")
    cv_skills = [s for s in cv_file.read_text(encoding="utf-8").splitlines() if s.strip()]
    df, _ = core.load_listings(cfg)
    ids = df["listing_id"].to_numpy()
    has = df["skills"].map(len).to_numpy() > 0
    raw = pd.read_csv(ROOT / cfg["paths"]["listings"], encoding="utf-8-sig").drop_duplicates("link")
    raw_lists = [core.clean_skills(ast.literal_eval(x) if isinstance(x, str) else [], set(sk["stopwords"]),
                                   sk["min_length"]) for x in raw["extracted_skills"]]
    assert len(raw_lists) == len(df) and (raw["link"].to_numpy() == df["link"].to_numpy()).all()
    listing_vectors = [enc.per_listing(skills) if skills else None for skills in raw_lists]
    cv_vectors = enc.per_listing(cv_skills)
    rk = json.loads((out / "rankings.json").read_text())
    scores = pd.read_csv(out / "scores.csv", dtype={"listing_id": str})
    assert scores["listing_id"].equals(df["listing_id"])
    stored = scores["M_Score_Raw"].to_numpy()
    main10 = set(rk["rankings"][rk["main"]][:10])
    old10 = set(rk["rankings"]["original_M (reported run)"][:10])
    snap = {"cv_skills_file": str(cv_file), "n_cv_skills": len(cv_skills), "n_listings": int(len(df)),
            "n_listings_with_skills": int(has.sum()), "main_ranking": rk["main"], "variants": {}}
    for name, f in transforms.items():
        cv = unit(f(cv_vectors))
        m = np.array([0.0 if P is None else mean_max_cosine(unit(f(P)), cv) for P in listing_vectors])
        top = set(ids[core.order(m, ids)][:10])
        snap["variants"][name] = {
            "sd": float(m[has].std(ddof=1)), "min": float(m[has].min()), "max": float(m[has].max()),
            "spearman_with_description_length": spearman(m, df["description"].str.len().to_numpy()),
            "shared_with_main_first_ten": len(top & main10), "shared_with_stored_M_old_first_ten": len(top & old10)}
        if name == "untransformed":
            snap["check_untransformed_vs_stored_M_Score_Raw"] = {
                "max_abs_diff": float(np.abs(m - stored).max()), "spearman": spearman(m[has], stored[has]),
                "stored_sd": float(stored[has].std(ddof=1)), "stored_min": float(stored[has].min()),
                "stored_max": float(stored[has].max())}
        log.info(f"snapshot {name}: {snap['variants'][name]}")
    snap["note"] = ("the untransformed recomputation does not reproduce the stored M_Score_Raw exactly (the reported "
                    "run's CV skill list and vectorizer call are not available; cv_skills_used.txt is the experiment's "
                    "re-extraction); compare the transformed variants with the untransformed row of this file")
    log.info(f"snapshot check: {snap['check_untransformed_vs_stored_M_Score_Raw']}")
    return snap


def mold_talentclef(enc, transforms):
    from . import core
    from . import talentclef as TC
    data = _first(TC.DATA, SIBLING / "data/external/talentclef/TaskA/development/en")
    cache_dir = _first(TC.OUT / "cache", SIBLING / "experiments/out/talentclef/cache")
    query_skills = json.loads((cache_dir / "skills_queries.json").read_text())
    cv_skills = json.loads((cache_dir / "skills_cvs.json").read_text())
    qrels = TC.load_qrels(data)
    cache: dict = {}
    vocabularies = [sorted({s for skills in d.values() for s in skills}) for d in (query_skills, cv_skills)]
    encoded = [np.stack(list(enc.cached(words, cache))) for words in vocabularies]
    stored = pd.read_csv(TC.OUT / "per_query.csv", dtype={"qid": str})
    stored = stored[(stored["setting"] == "full_corpus") & (stored["system"] == "M_old")].set_index("qid")
    docs = np.array(sorted(cv_skills))
    res = {"data": str(data), "skills_cache": str(cache_dir), "n_queries": len(query_skills), "n_cvs": len(docs),
           "stored_M_old_means": stored[TC.METRICS].mean().to_dict(), "variants": {}}
    for name, f in transforms.items():
        qv, cv = (dict(zip(words, unit(f(Z)))) for words, Z in zip(vocabularies, encoded))
        rows = []
        for qid in sorted(query_skills):
            P = np.stack([qv[s] for s in query_skills[qid]]) if query_skills[qid] else None
            scores = np.array([mean_max_cosine(P, np.stack([cv[s] for s in cv_skills[d]]))
                               if P is not None and cv_skills[d] else 0.0 for d in docs])
            ranking = docs[core.order(scores, docs)].tolist()
            rows.append({"qid": qid, **TC.query_metrics(ranking, qrels.get(qid, set()))})
        per_query = pd.DataFrame(rows).set_index("qid")[TC.METRICS]
        res["variants"][name] = per_query.mean().to_dict()
        if name == "untransformed":
            res["check_untransformed_max_abs_diff_per_query"] = float(
                (per_query - stored.loc[per_query.index, TC.METRICS]).abs().to_numpy().max())
        log.info(f"TalentCLEF {name}: {res['variants'][name]}")
    return res


def stage_mold(cfg, enc, store):
    _, _, _, X, transforms = esco_fit(enc)
    transforms = {"untransformed": lambda Z: Z, **transforms}
    store["mold"] = {
        "statistics_estimated_on": f"{len(X)} distinct ESCO phrases (as in `pairs`)",
        "status": "added before review; descriptive systems, not tested; the preregistered M - M_old test "
                  "uses the untransformed M_old and is unchanged",
        "snapshot": mold_snapshot(cfg, enc, transforms), "talentclef": mold_talentclef(enc, transforms)}


def stage_synthetic(store):
    src = ROOT / "simulasyon" / "modul_D_eslestirme" / "kesif_yogun_ozet.csv"
    d = pd.read_csv(src)
    rows = d[d["dil_grubu"] == "hepsi"].set_index("yari")
    ab, a, b = rows.loc["AB"], rows.loc["A"], rows.loc["B"]
    store["synthetic"] = {
        "source": str(src.relative_to(ROOT)), "n_candidates": int(ab["n"]),
        "dense_cv_text_ndcg10_pooled": float(ab["yogun_cv"]),
        "dense_cv_text_ndcg10_half": {"A": float(a["yogun_cv"]), "B": float(b["yogun_cv"])},
        "dense_cv_and_letter_ndcg10_half": {"A": float(a["yogun_cv_mektup"]), "B": float(b["yogun_cv_mektup"])},
        "status": "exploratory, not preregistered; checked by simulasyon/dogrula.py"}
    log.info(f"synthetic: {store['synthetic']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["pairs", "random", "mold", "synthetic", "all"])
    ap.add_argument("--config", default=str(Path(__file__).with_name("config.yaml")))
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    store = json.loads(OUT.read_text()) if OUT.exists() else {}
    t0 = time.time()
    enc = RawNoMaskXLMR(device=cfg["encoders"]["device"]) if a.stage in ("pairs", "mold", "all") else None
    if a.stage in ("pairs", "all"):
        stage_pairs(cfg, enc, store)
    if a.stage in ("random", "all"):
        stage_random(cfg, store)
    if a.stage in ("mold", "all"):
        stage_mold(cfg, enc, store)
    if a.stage in ("synthetic", "all"):
        stage_synthetic(store)
    import torch
    import transformers
    store.setdefault("environment", {})[a.stage] = {
        "python": sys.version.split()[0], "platform": platform.platform(), "torch": torch.__version__,
        "transformers": transformers.__version__, "device": str(enc.dev) if enc else None, "seed": cfg["seed"],
        "seconds": round(time.time() - t0, 1), "date": time.strftime("%Y-%m-%d %H:%M")}
    OUT.write_text(json.dumps(store, indent=2))
    log.info(f"wrote {OUT}")


if __name__ == "__main__":
    main()
