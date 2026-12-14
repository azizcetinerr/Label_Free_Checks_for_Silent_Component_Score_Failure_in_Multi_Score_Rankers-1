"""Values for table cells of the manuscript that were left empty (Dec 2026). Added before review; NOT tested.

The three preregistered TalentCLEF tests (M - BM25, M - Dense, M - M_old) are unchanged. Every value written here is
descriptive: no new hypothesis test, no new confidence interval unless stated.

  python -m experiments.table_gaps pairs     # Table 2 / S4: postprocessed XLM-R on the 100 hand-written pairs
  python -m experiments.table_gaps random    # Table 3(c) / S5: random lists, shared listings with the v3 first ten
  python -m experiments.table_gaps mold      # postprocessed XLM-R inside M_old: snapshot and TalentCLEF
  python -m experiments.table_gaps synthetic # copies the CV-only dense baseline of the synthetic worlds (computed in
                                            # simulasyon/modul_D_eslestirme/kesif_yogun_cv.py) for the manuscript
  python -m experiments.table_gaps all

Writes experiments/out/extra/table_gaps.json (one key per subcommand; a rerun of one subcommand keeps the others).
No existing output file is overwritten.

pairs
    Encoding as the reported run ("XLM-R, no mask (original)": xlm-roberta-base, mean over all positions including
    padding, unnormalized). The ESCO pairs are encoded exactly as in `extra_analyses postprocess` (skill_a then
    skill_b, one cache, distinct texts in first-seen order, batches of 64); the label-free statistics (mean, SD,
    principal directions, whitening matrix) are estimated on those 8,000 distinct ESCO phrases with the same
    formulas. The 100 hand-written pairs are encoded as `run.py sanity` (their own cache, skill_a then skill_b,
    batches of 64), so that the untransformed AUC must reproduce the table's 0.438 (dim741_pair_auc.json:
    hand_full_auc); otherwise the run stops. The ESCO AUCs of the three variants are recomputed as a second
    check against out/extra/postprocess.json.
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
    """The three label-free transforms of extra_analyses.postprocess, statistics estimated on X (same formulas)."""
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
    """The 10,000 random lists of run._ild_random (same seed, same draws, same listing order as stage_diagnostics);
    for each list the number of listings shared with the first ten of the main ranking (Fused v3). The ILD of the
    same lists is recomputed from re-encoded descriptions and must reproduce diagnostics.json."""
    from . import core
    from .encoders import make_encoder
    out = ROOT / cfg["paths"]["out_dir"]
    diag = json.loads((out / "diagnostics.json").read_text())
    rk = json.loads((out / "rankings.json").read_text())
    df, _ = core.load_listings(cfg)
    ids = df["listing_id"].to_numpy()
    k, seed, n_lists = cfg["evaluation"]["k"], cfg["seed"], diag["ILD@10_random_lists"]["n_lists"]
    # the encoder selected in the reported run (sanity.json is not in the repository; diagnostics.json stores it)
    enc = make_encoder(diag["v3"]["encoder"], cfg["encoders"]["batch_size"], cfg["encoders"]["device"])
    ch = cfg["encoders"]["passage_chunks"]
    D = core.mean_chunk_embedding(enc.encode_chunked(df["description"].tolist(), "passage", ch["tokens"], ch["overlap"]))
    pos_of = {i: p for p, i in enumerate(ids)}
    main = rk["main"]
    top = {pos_of[i] for i in rk["rankings"][main][:k]}
    rng = np.random.default_rng(seed)
    ild, shared = [], []
    for _ in range(n_lists):
        idx = list(rng.choice(len(D), k, replace=False))
        ild.append(metrics.intra_list_diversity(idx, D, k))
        shared.append(len(top & set(int(i) for i in idx)))
    ild, shared = np.array(ild), np.array(shared)
    ref = diag["ILD@10_random_lists"]
    check = {q: [float(f(ild)), ref[q]] for q, f in (("median", np.median), ("p025", lambda v: np.percentile(v, 2.5)),
                                                    ("p975", lambda v: np.percentile(v, 97.5)))}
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


SIBLING = Path.home() / "Desktop" / "Tubitak_Proje1"   # the analysis checkout that holds the private/large inputs


def _first(*paths):
    return next((p for p in paths if p.exists()), paths[-1])


def stage_mold(cfg, enc, store):
    """M_old (Eq. 1: mean over a listing's skills of the best cosine with a CV skill) with the reported run's XLM-R
    vectors, untransformed and after each of the three ESCO-fitted transforms (statistics as in `pairs`).
    (a) Snapshot: the author's CV skills (cv_skills_used.txt of the reported run) against the stored listing skills,
        both encoded per document in consecutive batches of 32 (the reported run's vectorizer); spread over the
        898 listings that keep a skill after the language filter, Spearman with description length, and the
        number of listings shared with the first ten of the main ranking (Fused v3) and of the stored M_old.
    (b) TalentCLEF 2026 Task A (English development set): as experiments.talentclef.score_all, i.e. distinct job
        skills sorted, then distinct CV skills sorted, one encoder cache, batches of 64; job x CV score = Eq. 1;
        the four metrics of talentclef.query_metrics averaged over the jobs (queries). The untransformed run must
        reproduce the stored M_old means of per_query.csv."""
    import ast
    from . import core
    from .talentclef import METRICS, load_qrels, query_metrics
    _, _, _, X, tf = esco_fit(enc)
    tf = {"untransformed": lambda Z: Z, **tf}
    out = ROOT / cfg["paths"]["out_dir"]
    res = {"statistics_estimated_on": f"{len(X)} distinct ESCO phrases (as in `pairs`)",
           "status": "added before review; descriptive systems, not tested; the preregistered M - M_old test "
                     "uses the untransformed M_old and is unchanged"}

    # (a) snapshot
    cv_file = _first(out / "cv_skills_used.txt", SIBLING / "experiments/out/cv_skills_used.txt")
    cv_sk = [s for s in cv_file.read_text(encoding="utf-8").splitlines() if s.strip()]
    df, _ = core.load_listings(cfg)
    ids = df["listing_id"].to_numpy()
    has = np.array([len(l) > 0 for l in df["skills"]])
    sk = cfg["skills"]
    raw = pd.read_csv(ROOT / cfg["paths"]["listings"], encoding="utf-8-sig").drop_duplicates("link")
    raw_lists = [core.clean_skills(ast.literal_eval(x) if isinstance(x, str) else [], set(sk["stopwords"]),
                                   sk["min_length"]) for x in raw["extracted_skills"]]
    assert len(raw_lists) == len(df) and (raw["link"].to_numpy() == df["link"].to_numpy()).all()
    L = [enc.per_listing(l) if l else None for l in raw_lists]
    C = enc.per_listing(cv_sk)
    rk = json.loads((out / "rankings.json").read_text())
    S = pd.read_csv(out / "scores.csv", dtype={"listing_id": str})
    assert S["listing_id"].equals(df["listing_id"])
    stored = S["M_Score_Raw"].to_numpy()
    main10 = set(rk["rankings"][rk["main"]][:10])
    old10 = set(rk["rankings"]["original_M (reported run)"][:10])
    length = df["description"].str.len().to_numpy()
    snap = {"cv_skills_file": str(cv_file), "n_cv_skills": len(cv_sk), "n_listings": int(len(df)),
            "n_listings_with_skills": int(has.sum()), "main_ranking": rk["main"], "variants": {}}
    for name, f in tf.items():
        Cu = unit(f(C))
        m = np.array([100 * float((unit(f(P)) @ Cu.T).max(1).mean()) if P is not None else 0.0 for P in L])
        v = m[has]
        top = set(ids[core.order(m, ids)][:10])
        snap["variants"][name] = {
            "sd": float(v.std(ddof=1)), "min": float(v.min()), "max": float(v.max()),
            "spearman_with_description_length": float(pd.Series(m).rank().corr(pd.Series(length).rank())),
            "shared_with_main_first_ten": len(top & main10), "shared_with_stored_M_old_first_ten": len(top & old10)}
        if name == "untransformed":
            snap["check_untransformed_vs_stored_M_Score_Raw"] = {
                "max_abs_diff": float(np.abs(m - stored).max()),
                "spearman": float(pd.Series(m[has]).rank().corr(pd.Series(stored[has]).rank())),
                "stored_sd": float(stored[has].std(ddof=1)), "stored_min": float(stored[has].min()),
                "stored_max": float(stored[has].max())}
        log.info(f"snapshot {name}: {snap['variants'][name]}")
    snap["note"] = ("the untransformed recomputation does not reproduce the stored M_Score_Raw exactly (the reported "
                    "run's CV skill list and vectorizer call are not available; cv_skills_used.txt is the experiment's "
                    "re-extraction); compare the transformed variants with the untransformed row of this file")
    log.info(f"snapshot check: {snap['check_untransformed_vs_stored_M_Score_Raw']}")
    res["snapshot"] = snap

    # (b) TalentCLEF
    from . import talentclef as TC
    data = _first(TC.DATA, SIBLING / "data/external/talentclef/TaskA/development/en")
    cache_dir = _first(TC.OUT / "cache", SIBLING / "experiments/out/talentclef/cache")
    qsk = json.loads((cache_dir / "skills_queries.json").read_text())
    csk = json.loads((cache_dir / "skills_cvs.json").read_text())
    qrels = load_qrels(data)
    all_q = sorted({s for l in qsk.values() for s in l})
    all_c = sorted({s for l in csk.values() for s in l})
    cache: dict = {}
    Q = dict(zip(all_q, enc.cached(all_q, cache)))
    Cc = dict(zip(all_c, enc.cached(all_c, cache)))
    perq = pd.read_csv(TC.OUT / "per_query.csv", dtype={"qid": str})
    perq = perq[(perq["setting"] == "full_corpus") & (perq["system"] == "M_old")].set_index("qid")
    docs = np.array(sorted(csk))
    tc = {"data": str(data), "skills_cache": str(cache_dir), "n_queries": len(qsk), "n_cvs": len(docs),
          "stored_M_old_means": perq[METRICS].mean().to_dict(), "variants": {}}
    for name, f in tf.items():
        qv = {s: v for s, v in zip(all_q, unit(f(np.stack([Q[s] for s in all_q]))))}
        cv = {s: v for s, v in zip(all_c, unit(f(np.stack([Cc[s] for s in all_c]))))}
        rows = []
        for qid in sorted(qsk):
            qs = qsk[qid]
            P = np.stack([qv[s] for s in qs]) if qs else None
            sc = np.array([100 * float((P @ np.stack([cv[s] for s in csk[d]]).T).max(1).mean())
                           if P is not None and csk[d] else 0.0 for d in docs])
            rows.append({"qid": qid, **query_metrics(docs[core.order(sc, docs)].tolist(), qrels.get(qid, set()))})
        T = pd.DataFrame(rows).set_index("qid")
        tc["variants"][name] = T[METRICS].mean().to_dict()
        if name == "untransformed":
            tc["check_untransformed_max_abs_diff_per_query"] = float(
                (T[METRICS] - perq.loc[T.index, METRICS]).abs().to_numpy().max())
        log.info(f"TalentCLEF {name}: {tc['variants'][name]}")
    res["talentclef"] = tc
    store["mold"] = res


def stage_synthetic(store):
    src = ROOT / "simulasyon" / "modul_D_eslestirme" / "kesif_yogun_ozet.csv"
    d = pd.read_csv(src)
    row = lambda y: d[(d["yari"].astype(str) == y) & (d["dil_grubu"] == "hepsi")].iloc[0]
    ab, a, b = row("AB"), row("A"), row("B")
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
