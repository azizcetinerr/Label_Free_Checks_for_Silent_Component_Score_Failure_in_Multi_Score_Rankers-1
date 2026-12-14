"""Tests of the evaluation core (stub models).   python -m pytest tests/test_simulasyon_cekirdek.py"""
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "simulasyon"))
sys.path.insert(0, str(ROOT / "simulasyon" / "dunya"))

import uret_dunya as U  # noqa: E402
from cekirdek import metrikler as M  # noqa: E402
from cekirdek import tabanlar as T  # noqa: E402
from cekirdek.kur import ilan_becerileri, siralayici_kur  # noqa: E402
from cekirdek.onbellek import OnbellekliNLI  # noqa: E402
from cekirdek.siralayici import VARYANTLAR, IlanTarafi, bilesenler, siralama  # noqa: E402

EVREN = U.Evren()


def _kur(tmp_path, n_ilan=60, n_kisi=4):
    rnd = random.Random(11)
    kisiler = [U.cv_yaz(rnd, U.kisi_uret(rnd, j, EVREN, "A", cv_dil="en"), EVREN) for j in range(n_kisi)]
    ilanlar = [U.ilan_uret(rnd, i, EVREN, "A") for i in range(n_ilan)]
    et = [EVREN.etiket(u, d) for u in EVREN.k for d in ("en", "es", "de", "fr")]
    rk = siralayici_kur(True, et)
    df = ilan_becerileri(rk, ilanlar, True, onbellek=tmp_path)
    return rk, df, kisiler, ilanlar


def test_v3_noL_sirasi_rank_ile_ayni(tmp_path):
    rk, df, kisiler, _ = _kur(tmp_path)
    it = IlanTarafi(rk, df)
    for k in kisiler:
        cvb = rk.cv_skills(k["cv_ayristirilmis_beklenen"])
        b = bilesenler(it, k["cv_ayristirilmis_beklenen"], cvb, k["mektup"]["metin"])
        bizim = it.df["link"].to_numpy()[siralama(it, b, "v3_noL")]
        uretim = rk.rank(df, k["cv_ayristirilmis_beklenen"], cv_skills=cvb)
        assert list(bizim) == uretim["link"].tolist()
        assert np.allclose(np.sort(b["m_u"]), np.sort(uretim["M_unshrunk"].to_numpy()))


def test_tum_varyantlar_permutasyon(tmp_path):
    rk, df, kisiler, _ = _kur(tmp_path)
    it = IlanTarafi(rk, df)
    k = next(x for x in kisiler if x["mektup"]["metin"])
    b = bilesenler(it, k["cv_tam"], rk.cv_skills(k["cv_tam"]), k["mektup"]["metin"])
    for v in VARYANTLAR:
        s = siralama(it, b, v)
        assert sorted(s.tolist()) == list(range(len(it.df))), v


def test_onbellekli_nli_ayni_deger(tmp_path):
    class N:
        def __init__(self):
            self.n = 0

        def entail(self, p, h):
            self.n += len(p)
            return np.array([len(a) / (len(a) + len(b)) for a, b in zip(p, h)])
    n = N()
    o = OnbellekliNLI(n, "sahte", tmp_path / "x.pkl")
    a = o.entail(["aa", "bbb", "aa"], ["x", "y", "x"])
    o.kaydet()
    o2 = OnbellekliNLI(n, "sahte", tmp_path / "x.pkl")
    assert np.allclose(o2.entail(["aa"], ["x"]), a[:1]) and n.n == 2


def test_metrikler():
    rel = np.array([3, 0, 2, 0, 1])
    ideal = T.orakl(rel, np.zeros(5), np.zeros(5), list("abcde"))
    assert M.ndcg(ideal, rel, 3) == 1.0
    assert M.ndcg(ideal[::-1], rel, 3) < 0.5
    assert M.p_at([0, 2, 4], rel, 3) == 1.0 and M.recall_at([0], rel, 1) == 1 / 3
    assert M.mrr([1, 3, 2], rel) == 1 / 3 and M.hit_at([1, 3], rel, 2) == 0.0
    assert M.gini([1, 1, 1, 1]) == 0.0 and M.gini([0, 0, 0, 4]) > 0.7
    assert M.rbo([1, 2, 3], [1, 2, 3], k=3) > M.rbo([1, 2, 3], [3, 2, 1], k=3)
    assert M.jaccard_at([1, 2], [2, 3], 2) == 1 / 3
    m, lo, hi = M.bootstrap_ga([1.0] * 10)
    assert m == lo == hi == 1.0


def test_tabanlar(tmp_path):
    rk, df, kisiler, ilanlar = _kur(tmp_path)
    it = IlanTarafi(rk, df)
    n = len(it.df)
    q = kisiler[0]["cv_tam"]
    for s in (T.rastgele(n, 1), T.populerlik([il["dogru"]["konu"] for il in ilanlar], it.ids),
              T.bm25(q, it.df["full_description"], it.ids), T.tfidf(q, it.df["full_description"], it.ids),
              T.yogun(it, q)):
        assert sorted(s.tolist()) == list(range(n))
