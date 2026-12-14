"""Controlled person copies (ANALIZ_PLANI §5 D, E, M). Base: the latent attributes of the first N persons of the
saf_t1_A world. Every copy is ranked with metin_kos.py against the same listing set (saf_t1_A, 1000 listings).

Experiments (copy id: "<base id>|<experiment>=<value>"):
  doz     : number of skills m ∈ {1,2,3,4,6} (from the main topic, all listed + label form; cv_dil en)
  mod     : same skills, all acik / ortuk / ikisi (cv_dil en)                → E and D
  bicim   : same skills, all listed, form ∈ {etiket, es_anlam, ust, alt, yazim_hatasi}
  dil     : same skills and modes, cv_dil ∈ {en, tr_icerik, tr_tam, es, de}   → M counterfactual
  ilgisiz : only irrelevant fields change (age, residence, licence, text seed) → order should not change (M)

    python simulasyon/deneyler/kontrollu_uret.py --n 60 --cikti simulasyon/dunya/cikti/kontrollu
"""
from __future__ import annotations

import argparse
import copy
import random
import sys
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "dunya"))
from europass_html import ayristir, html_yaz  # noqa: E402
from ortak import jsonl_oku, jsonl_yaz  # noqa: E402
from uret_dunya import Evren, cv_yaz, kisi_uret, uyum_tablosu  # noqa: E402

TEMEL = SIM / "dunya" / "cikti" / "saf_t1_A"


def kopya(evren, temel, ek_id, tohum, **degis):
    rnd = random.Random(tohum)
    alanlar = dict(cv_dil=temel["cv_dil"], konu_tercih=temel["konu_tercih"], beceriler=temel["beceriler"],
                   mektup_duzey=temel["mektup_duzey"], yas=temel["yas"], ikamet=temel["ikamet"])
    alanlar.update(degis)
    k = kisi_uret(rnd, 0, evren, "A", **alanlar)
    k["zor_durum"] = None
    for x in ("diller", "musait", "sure_tercih", "ulke_tercih_turu", "hedef_ulkeler", "egitim_alan", "derece",
              "ehliyet", "vatandaslik"):
        k[x] = copy.deepcopy(temel[x])
    k = cv_yaz(rnd, k, evren)
    k["id"] = f"{temel['id']}|{ek_id}"
    k["temel"] = temel["id"]
    return k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--tohum", type=int, default=11)
    ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    evren = Evren()
    rnd = random.Random(a.tohum)
    temeller = [k for k in jsonl_oku(TEMEL / "kisiler.jsonl")][: a.n]
    out = []
    for i, t in enumerate(temeller):
        ts = a.tohum * 100000 + i * 100
        ana = [u for u in evren.konu[t["ana_konu"]]]
        sec = rnd.sample(ana, 6)
        for m in (1, 2, 3, 4, 6):
            out.append(kopya(evren, t, f"doz={m}", ts + 1, cv_dil="en",
                             beceriler={u: {"mod": "acik", "bicim": "etiket"} for u in sec[:m]}))
        bec = list(t["beceriler"])
        for mod in ("acik", "ortuk", "ikisi"):
            out.append(kopya(evren, t, f"mod={mod}", ts + 2, cv_dil="en",
                             beceriler={u: {"mod": mod, "bicim": "etiket"} for u in bec}))
        for b in ("etiket", "es_anlam", "ust", "alt", "yazim_hatasi"):
            out.append(kopya(evren, t, f"bicim={b}", ts + 3, cv_dil="en",
                             beceriler={u: {"mod": "acik", "bicim": b} for u in bec}))
        modlu = {u: {"mod": v["mod"], "bicim": "etiket"} for u, v in t["beceriler"].items()}
        for d in ("en", "tr_icerik", "tr_tam", "es", "de"):
            bb = modlu if d in ("en", "tr_icerik", "tr_tam") else {u: {"mod": "acik", "bicim": "etiket"} for u in bec}
            out.append(kopya(evren, t, f"dil={d}", ts + 4, cv_dil=d, beceriler=bb,
                             ikamet=t["ikamet"]))
        for r in range(3):   # irrelevant changes: only the text seed (and age/residence as well for r=2)
            ek = dict(cv_dil="en", beceriler=modlu)
            if r == 2:
                ek.update(yas=min(t["yas"] + 3, 35))
            out.append(kopya(evren, t, f"ilgisiz={r}", ts + 10 + r, **ek))
    for k in out:
        r = ayristir(html_yaz(k))
        k["metin"], k["ayristirma_hatasi"] = r["metin"], r["hata"]
    cikti = Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    jsonl_yaz(cikti / "kisiler.jsonl", out)
    ilanlar = jsonl_oku(TEMEL / "ilanlar_sentetik.jsonl")
    uyum_tablosu(out, ilanlar, evren).to_parquet(cikti / "uyum_dogru.parquet", index=False)
    print(len(out), "kopya,", sum(bool(k["ayristirma_hatasi"]) for k in out), "ayrıştırma hatası")


if __name__ == "__main__":
    main()
