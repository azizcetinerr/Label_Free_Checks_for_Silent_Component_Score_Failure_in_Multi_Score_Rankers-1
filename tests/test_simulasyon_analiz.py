"""Unit tests of the simulation helpers (no model needed)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SIM = Path(__file__).resolve().parents[1] / "simulasyon"
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "modul_I_kisitlar"))

from cekirdek.fayda import fayda  # noqa: E402
from cekirdek.kullanici import oturum  # noqa: E402
from istek_cikarici import cikar  # noqa: E402
from rapor_motoru import isle  # noqa: E402


def test_istek_cikarici():
    c = cikar("Volunteers aged 18 to 30. English B2 is required. A driving licence is needed.")
    assert c["yas_araligi"] == [18, 30]
    assert c["dil_istekleri"] == {"en": "B2"}
    assert c["ehliyet_gerekli"]
    c = cikar("Nous cherchons des jeunes de 18 à 25 ans. Français niveau B1.")
    assert c["yas_araligi"] == [18, 25] and c["dil_istekleri"] == {"fr": "B1"} and not c["ehliyet_gerekli"]
    assert cikar("A nice project.")["yas_araligi"] is None


def test_fayda_ihlal_sifir():
    u = pd.DataFrame({"beceri_kapsama": [1.0, 1.0], "konu_uyumu": [1, 1], "ulke_uyumu": [1, 1], "sure_uyumu": [1, 1],
                      "n_ihlal": [0, 2]})
    assert np.allclose(fayda(u), [1.0, 0.0])


def test_oturum_tohumlu_ve_mantikli():
    f = np.r_[np.zeros(50), np.ones(50)]
    a = oturum(np.random.default_rng(1), list(range(100)), f)
    b = oturum(np.random.default_rng(1), list(range(100)), f)
    assert a == b
    iyi = np.mean([oturum(np.random.default_rng(s), list(range(50, 100)), f)["memnuniyet"] for s in range(200)])
    kotu = np.mean([oturum(np.random.default_rng(s), list(range(50)), f)["memnuniyet"] for s in range(200)])
    assert iyi > kotu + 2


def test_rapor_isle_virgul():
    d = {"x": (0.1234, "{:.3f}".format(0.1234)), "y": (5, "5")}
    assert isle("a {{x}} b {{y}}", d) == "a 0,123 b 5"
    assert isle("{{p}}", {"p": (0.28, "28%")}) == "%28"
    assert isle("{{p}}", {"p": (0.28, "28%")}, tex=True) == "28\\%"
    assert isle("a {{x}}", d, tex=True) == "a 0.123"
