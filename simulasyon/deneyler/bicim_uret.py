"""Module M format tests: text transformations of the PARSED text of the controlled "dil=en" copies.
(Applied after the parser: this is the text the web sends to the ranker.) The ground truth stays the same (same person).

Transformations: kucuk (all lower case), buyuk (all upper case), sira (line order reversed), birlestir (lines joined
into one), yazim1 / yazim5 (adjacent swap or deletion in 1% / 5% of the letters), dolgu (6 long off-topic lines),
tekrar (each line 3 times), doldurma (8 ESCO labels of a topic the person does not have, added as separate lines:
"keyword stuffing"), maskeli (text masked with web_public/cv_maskele.py).
The thread-count arms of the determinism test run with metin_kos.py --thread (bicim_kos.sh).

    python simulasyon/deneyler/bicim_uret.py --cikti simulasyon/calismalar/2026-12-12_bicim/girdi.jsonl
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "dunya"))
from ortak import KOK, jsonl_oku, jsonl_yaz  # noqa: E402
from uret_dunya import Evren  # noqa: E402

DOLGU = ["I enjoy long walks in the countryside with my family and friends on weekends during the spring.",
         "In my free time I read novels, mostly historical fiction set in the nineteenth century, and poetry.",
         "I have travelled by train across several regions and I like discovering local food markets there.",
         "My favourite season is autumn because the light in the afternoons is soft and the air is fresh.",
         "I collect old postcards from small towns and I keep them organised in albums by year and place.",
         "I usually cook dinner for my flatmates on Sundays and we try a new recipe every single week."]


def yazim(rnd, s, oran):
    c = list(s)
    for i in range(len(c) - 1):
        if c[i].isalpha() and rnd.random() < oran:
            if rnd.random() < 0.5:
                c[i], c[i + 1] = c[i + 1], c[i]
            else:
                c[i] = ""
    return "".join(c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--tohum", type=int, default=13)
    a = ap.parse_args()
    rnd = random.Random(a.tohum)
    evren = Evren()
    sys.path.insert(0, str(KOK / "web_public"))
    import spacy
    from cv_maskele import cv_maskele
    nlp = spacy.load("en_core_web_lg")
    out = []
    for k in jsonl_oku(SIM / "dunya" / "cikti" / "kontrollu" / "kisiler.jsonl"):
        if not k["id"].endswith("|dil=en") or not k["metin"]:
            continue
        t, satir = k["metin"], k["metin"].splitlines()
        yok = [kn for kn in evren.konu if kn not in ("genel", k["ana_konu"], k["ikinci_konu"])]
        hedef = rnd.choice(yok)
        v = {"orijinal": t, "kucuk": t.lower(), "buyuk": t.upper(), "sira": "\n".join(satir[::-1]),
             "birlestir": " ".join(satir), "yazim1": yazim(rnd, t, 0.01), "yazim5": yazim(rnd, t, 0.05),
             "dolgu": t + "\n" + "\n".join(DOLGU), "tekrar": "\n".join(satir * 3),
             "doldurma": t + "\n" + "\n".join(evren.etiket(u) for u in evren.konu[hedef]),
             "maskeli": cv_maskele(t, nlp=nlp)[0]}
        for ad, m in v.items():
            out.append({"id": f"{k['id']}|bicim2={ad}", "temel": k["id"], "metin": m,
                        "doldurma_konusu": hedef if ad == "doldurma" else None})
    Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
    jsonl_yaz(Path(a.cikti), out)
    print(len(out), "metin")


if __name__ == "__main__":
    main()
