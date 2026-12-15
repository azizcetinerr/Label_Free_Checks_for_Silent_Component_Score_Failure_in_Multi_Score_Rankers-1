"""Fills the report templates with numbers computed from the source files."""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

SIM = Path(__file__).resolve().parent
SABLON = SIM / "sablonlar"
HEDEF = {p.name: SIM / p.name[: -len(".sablon")].replace("__", "/") for p in sorted(SABLON.glob("*.sablon"))}
YER = re.compile(r"\{\{([A-Za-z0-9_.\-]+)\}\}")


def _oku(yol: Path) -> pd.DataFrame:
    return pd.read_csv(yol) if yol.suffix == ".csv" else pd.read_json(yol, typ="series").to_frame().T


def hesapla(sayilar: dict) -> dict:
    out, onbellek = {}, {}
    for k, (dosya, f, bicim) in sayilar.items():
        yol = SIM / dosya
        if yol not in onbellek:
            onbellek[yol] = _oku(yol)
        v = f(onbellek[yol].copy())
        out[k] = (v, bicim.format(v) if bicim else str(v))
    return out


def isle(metin: str, degerler: dict, tex=False) -> str:
    def r(m):
        k = m.group(1)
        if k not in degerler:
            raise KeyError(f"şablonda kayıtsız anahtar: {k}")
        s = degerler[k][1]
        if not re.fullmatch(r"-?[\d.]+%?", s):
            return s
        if tex:
            return s.replace("%", r"\%").replace("-", "$-$", 1)
        s = s.replace(".", ",").replace("-", "−", 1)
        return "%" + s[:-1] if s.endswith("%") else s
    return YER.sub(r, metin)
