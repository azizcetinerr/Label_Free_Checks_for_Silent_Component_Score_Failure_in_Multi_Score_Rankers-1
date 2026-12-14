"""Tests of the synthetic world generator (no model download).   python -m pytest tests/test_simulasyon_dunya.py"""
import random
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "simulasyon"))
sys.path.insert(0, str(ROOT / "simulasyon" / "dunya"))

import uret_dunya as U  # noqa: E402
from europass_html import ayristir, html_yaz  # noqa: E402
from sablonlar_beceri import B  # noqa: E402

EVREN = U.Evren()


def _dunya(tohum=3, n_ilan=40, n_kisi=12, yari="A"):
    rnd = random.Random(tohum)
    kisiler = [U.cv_yaz(rnd, U.kisi_uret(rnd, j, EVREN, yari), EVREN) for j in range(n_kisi)]
    ilanlar = [U.ilan_uret(rnd, i, EVREN, yari) for i in range(n_ilan)]
    return kisiler, ilanlar


def test_ayni_tohum_ayni_dunya():
    a, b = _dunya(5), _dunya(5)
    assert [k["cv_tam"] for k in a[0]] == [k["cv_tam"] for k in b[0]]
    assert [i["full_description"] for i in a[1]] == [i["full_description"] for i in b[1]]
    assert _dunya(6)[1][0]["full_description"] != a[1][0]["full_description"]


def test_her_kavramin_sablonu_var_ve_ortuk_cumle_etiketi_anmiyor():
    assert len(EVREN.k) == len(B)
    for d in EVREN.k.values():
        et = d["etiket"]["en"].lower()
        for x in ("en_A", "en_B"):
            assert et not in d["sablon"][x].lower(), (et, x)
        assert d["sablon"]["tr"].lower() not in d["sablon"]["tr_A"].lower()


def test_kisisel_veri_yok():
    kisiler, _ = _dunya()
    for k in kisiler:
        assert re.fullmatch(r"Persona \d{4}", k["id"])
        assert "@" not in k["cv_tam"] and not re.search(r"\+?\d[\d ]{9,}", k["cv_tam"])


def test_dogru_uyum_kurali():
    kisiler, ilanlar = _dunya()
    k, il = kisiler[0], ilanlar[0]
    il["dogru"]["zorunlu"] = list(k["beceriler"])[:2] + [u for u in EVREN.k if u not in k["beceriler"]][:2]
    r = U.uyum_satiri(k, il, EVREN)
    assert r["beceri_kapsama"] == 0.5
    assert U.rel_kurali(0.8, 0.6, False) == 3 and U.rel_kurali(0.8, 0.6, True) == 0
    assert U.rel_kurali(0.6, 0.1, False) == 2 and U.rel_kurali(0.4, 0.3, False) == 2
    assert U.rel_kurali(0.2, 0.0, False) == 1 and U.rel_kurali(0.0, 0.1, False) == 0


def test_kisitlar():
    kisiler, _ = _dunya()
    k = dict(kisiler[0], yas=33, ikamet="UA", ehliyet=False, musait=[0, 3], diller={"uk": "native", "en": "A2"})
    ist = {"yas_araligi": [18, 30], "dil_istekleri": {"en": "B1"}, "baslangic": 5, "son_basvuru": -1,
           "ehliyet_gerekli": True}
    assert set(U.kisitlar(k, ist)) == {"yas", "ikamet", "dil", "tarih", "son_basvuru", "ehliyet"}
    k2 = dict(k, yas=25, ikamet="ES", ehliyet=True, musait=[0, 8], diller={"es": "native", "en": "B2"})
    assert U.kisitlar(k2, dict(ist, son_basvuru=2)) == []


def test_ilan_metni_gercek_ilanlardan_cumle_icermiyor():
    gercek = pd.read_pickle(ROOT / "IP1_output_listings_with_skills.pkl")["full_description"].fillna("")
    tum = " ".join(gercek.str.lower())
    _, ilanlar = _dunya(n_ilan=60)
    for il in ilanlar:
        for c in re.split(r"(?<=[.!?])\s+|\n", il["full_description"]):
            c = c.strip().lower()
            if len(c) > 60:
                assert c not in tum, c


def test_ayristirici_varsayilan_dom():
    kisiler, _ = _dunya(n_kisi=30)
    for k in kisiler:
        r = ayristir(html_yaz(k))
        if k["cv_dil"] == "tr_tam":
            assert r["hata"] == "EuropassHeadingLanguageError"
        else:
            assert r["hata"] is None
            assert r["metin"] == k["cv_ayristirilmis_beklenen"]


def test_ekilmis_ilanlar_kapsama_kademeli():
    rnd = random.Random(1)
    k = U.cv_yaz(rnd, U.kisi_uret(rnd, 0, EVREN, "A"), EVREN)
    ek = U.ekilmis_ilanlar(rnd, k, EVREN, "A", 5, 800000)
    kap = [U.uyum_satiri(k, il, EVREN)["beceri_kapsama"] for il in ek[:3]]
    assert kap[0] >= kap[1] >= kap[2]
    assert all(U.uyum_satiri(k, il, EVREN)["n_ihlal"] == 0 for il in ek[:3]) or k["ikamet"] in U.AB_DISI or k["yas"] > 35
