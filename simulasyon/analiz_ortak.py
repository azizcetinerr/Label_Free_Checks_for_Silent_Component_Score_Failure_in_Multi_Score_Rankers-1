"""Shared loaders of the module analyses and the concept-matching rule (no model is used)."""
from __future__ import annotations

import pickle
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SIM = Path(__file__).resolve().parent
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "dunya"))
from ortak import CALISMALAR, jsonl_oku  # noqa: E402,F401

TARIH = "2026-12-12"
CAL = SIM / "calismalar"
DUNYA = SIM / "dunya" / "cikti"
SAF = [f"saf_t{t}_{y}" for t in range(1, 6) for y in "AB"]
EKILMIS = ["ek_t1_A", "ek_t2_A", "ek_t3_A", "ek_t1_B"]


def calisma(ad) -> Path:
    return CAL / f"{TARIH}_{ad}"


def hazir(ad) -> bool:
    return (calisma(ad) / "metrik_kisi.csv").exists()


def kisiler(dunya) -> list:
    return jsonl_oku(DUNYA / dunya / "kisiler.jsonl")


def ilanlar(dunya) -> list:
    return jsonl_oku(DUNYA / dunya / "ilanlar_sentetik.jsonl")


def kayitlar(ad) -> dict:
    from cekirdek.degerlendir import kayitlari_oku
    return kayitlari_oku(calisma(ad))


def metrik(ad) -> pd.DataFrame:
    df = pd.read_csv(calisma(ad) / "metrik_kisi.csv")
    t, y = re.match(r".*_t(\d)_([AB])", ad).groups()
    return df.assign(tohum=int(t), yari=y, calisma=ad)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", str(s).lower())).strip()


def kavram_yuzeyleri(evren) -> dict:
    """uri -> every normalized surface form (label + synonyms, EN/ES/DE/FR + the TR label)."""
    out = {}
    for u, d in evren.k.items():
        s = {_norm(d["sablon"]["tr"])}
        for e in d["etiket"].values():
            if e:
                s.add(_norm(e))
        for al in d["alt_etiketler"].values():
            s |= {_norm(x) for x in al}
        out[u] = {x for x in s if x}
    return out


def eslesir(cikan: str, yuzeyler: set) -> bool:
    """Rule: the extracted phrase equals a surface form or (if it has >= 2 words) is contained in it / contains it.
    Single-word extractions count only on an exact match (e.g. 'photography')."""
    c = _norm(cikan)
    if not c:
        return False
    if c in yuzeyler:
        return True
    if len(c.split()) < 2:
        return False
    return any((c in y) or (y in c and len(y.split()) >= 2) for y in yuzeyler)


def bootstrap_ozet(v, n=2000, tohum=2026):
    from cekirdek.metrikler import bootstrap_ga
    m, lo, hi = bootstrap_ga(v, n, tohum)
    return pd.Series({"ort": m, "ga_alt": lo, "ga_ust": hi, "n": int(np.sum(~np.isnan(np.asarray(v, float))))})


def tablo_yaz(df: pd.DataFrame, yol: Path, ondalik=3):
    yol.parent.mkdir(parents=True, exist_ok=True)
    df.round(ondalik).to_csv(yol, index=False)
    return yol


def pkl(yol):
    with open(yol, "rb") as f:
        return pickle.load(f)
