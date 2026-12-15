"""Simulated user interaction model (ANALIZ_PLANI §5 K): inspecting, opening, voting and satisfaction."""
from __future__ import annotations

import numpy as np

ETA, KABUL, MAKS = 0.7, 0.6, 30
OLCULER = ("n_incelenen", "ilk_kabule_kadar", "bos_oturum", "begeni_orani", "memnuniyet", "fayda@10")


def _sig(x):
    return 1 / (1 + np.exp(-x))


def _oy(rng, acti, f, tur):
    oy = None
    if acti:
        if rng.random() < _sig(10 * (f - 0.5)):
            oy = "positive"
        elif f < 0.2 and rng.random() < 0.5:
            oy = "negative"
    elif f >= 0.5 and rng.random() < 0.2:
        oy = "positive"
    elif f < 0.2 and rng.random() < 0.25:
        oy = "negative"
    if tur == "rastgele" and (oy is not None or rng.random() < 0.3):
        return rng.choice(["positive", "negative"])
    if tur == "ters" and oy is not None:
        return "negative" if oy == "positive" else "positive"
    return oy


def oturum(rng, sira, f, tur="normal") -> dict:
    olaylar, incelenen = [], []
    ilk_kabul = None
    for r, j in enumerate(sira[:MAKS], start=1):
        if rng.random() > r ** (-ETA):
            continue
        fj = float(f[j])
        incelenen.append(fj)
        acti = rng.random() < _sig(8 * (fj - 0.45))
        oy = _oy(rng, acti, fj, tur)
        olaylar.append({"ilan": int(j), "rank": r, "link_opened_before": bool(acti), "vote_type": oy,
                        "seen_ms": int(rng.lognormal(np.log(4000 + 20000 * fj), 0.5))})
        if acti and fj >= KABUL and ilk_kabul is None:
            ilk_kabul = len(incelenen)
            if rng.random() < 0.7:
                break
    puan = int(np.clip(round(1 + 4 * max(incelenen, default=0.0) + rng.normal(0, 0.5)), 1, 5))
    n_begeni = sum(o["vote_type"] == "positive" for o in olaylar)
    return {"olaylar": olaylar, "n_incelenen": len(incelenen), "ilk_kabule_kadar": ilk_kabul,
            "bos_oturum": ilk_kabul is None and not any(f[j] >= KABUL for j in sira[:MAKS]),
            "begeni_orani": n_begeni / len(olaylar) if olaylar else 0.0,
            "memnuniyet": puan, "fayda@10": float(np.mean([f[j] for j in sira[:10]]))}
