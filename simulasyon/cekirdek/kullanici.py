"""Simulated user interaction model (ANALIZ_PLANI §5 K). Field names match the web log
(`link_opened_before`, `seen_ms`, `vote_type`).

    oturum(rng, sira, f) -> dict   sira: indices of the shown listings (in order), f: utility by index (0-1)

Inspection: P(inspect | r) = r^(-ETA). Opening: σ(8(f − 0.45)). 👍: if opened σ(10(f − 0.5)); 👍 without opening
with probability 0.2 (only when f ≥ 0.5). 👎: 0.5 if f < 0.2. Stopping: after opening the first listing with
f ≥ KABUL the user leaves with probability 0.7; at most MAKS listings. Satisfaction score =
clip(round(1 + 4·max(inspected f) + N(0; 0.5)), 1, 5).
Noisy user types: "rastgele" (random votes), "ters" (👍/👎 swapped).
"""
from __future__ import annotations

import numpy as np

ETA, KABUL, MAKS = 0.7, 0.6, 30


def _sig(x):
    return 1 / (1 + np.exp(-x))


def oturum(rng, sira, f, tur="normal") -> dict:
    olaylar = []
    ilk_kabul = None
    incelenen = []
    for r, j in enumerate(sira[:MAKS], start=1):
        if rng.random() > r ** (-ETA):
            continue
        fj = float(f[j])
        incelenen.append(fj)
        acti = rng.random() < _sig(8 * (fj - 0.45))
        oy = None
        if acti:
            if rng.random() < _sig(10 * (fj - 0.5)):
                oy = "positive"
            elif fj < 0.2 and rng.random() < 0.5:
                oy = "negative"
        else:
            if fj >= 0.5 and rng.random() < 0.2:
                oy = "positive"
            elif fj < 0.2 and rng.random() < 0.25:
                oy = "negative"
        if tur == "rastgele" and oy is None and rng.random() < 0.3:
            oy = rng.choice(["positive", "negative"])
        elif tur == "rastgele" and oy is not None:
            oy = rng.choice(["positive", "negative"])
        elif tur == "ters" and oy is not None:
            oy = "negative" if oy == "positive" else "positive"
        olaylar.append({"ilan": int(j), "rank": r, "link_opened_before": bool(acti), "vote_type": oy,
                        "seen_ms": int(rng.lognormal(np.log(4000 + 20000 * fj), 0.5))})
        if acti and fj >= KABUL and ilk_kabul is None:
            ilk_kabul = len(incelenen)
            if rng.random() < 0.7:
                break
    mx = max(incelenen) if incelenen else 0.0
    puan = int(np.clip(round(1 + 4 * mx + rng.normal(0, 0.5)), 1, 5))
    oy = [o["vote_type"] for o in olaylar if o["vote_type"]]
    return {"olaylar": olaylar, "n_incelenen": len(incelenen), "ilk_kabule_kadar": ilk_kabul,
            "bos_oturum": ilk_kabul is None and not any(f[j] >= KABUL for j in sira[:MAKS]),
            "begeni_orani": (oy.count("positive") / len(olaylar)) if olaylar else 0.0,
            "memnuniyet": puan, "fayda@10": float(np.mean([f[j] for j in sira[:10]]))}
