"""Module B, CV skill extraction (production SkillNER, V3Ranker.cv_skills): how many of the seeded skills are found?

The matching rule uses no model (analiz_ortak.eslesir): the extracted phrase equals one of the concept's ESCO
labels/synonyms or the hand-written TR label, or (if multi-word) contains it / is contained in it.
  concept level : is the person's skill concept matched by at least one extracted phrase (recall)
  surface level : was the exact form written into the Skills list (typo/broader form included) extracted
  precision     : extracted phrases matching one of the person's skills / matching any concept of the universe
                  (phrases outside the universe are counted separately; whether they are right is unknown)
Inputs: records of the main runs (parsed text) and of the _tam runs (all sections).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import SAF, _norm, calisma, eslesir, kavram_yuzeyleri, kayitlar, kisiler, tablo_yaz  # noqa: E402
from uret_dunya import Evren  # noqa: E402


def main():
    ev = Evren()
    yz = kavram_yuzeyleri(ev)
    sat, kes = [], []
    for ad0 in SAF:
        for kol, ad in (("ayristirilmis", ad0), ("tam", ad0 + "_tam")):
            if not (calisma(ad)).exists():
                continue
            kay = kayitlar(ad)
            for k in kisiler(ad0):
                r = kay.get(k["id"])
                if r is None or r.get("hata"):
                    continue
                cik = r["cv_skills"]
                cik_n = {_norm(c) for c in cik}
                for u, b in k["beceriler"].items():
                    li = [o["metin"] for o in k["ogeler"] if o["etiket"] == "li" and u in o["beceriler"]]
                    yerler = {o["bolum"] for o in k["ogeler"] if u in o["beceriler"]}
                    sat.append({"kol": kol, "calisma": ad0, "yari": ad0[-1], "cv_dil": k["cv_dil"], "mod": b["mod"],
                                "bicim": k["yuzey_bicim"].get(u, "yok(ortuk)"),
                                "sertifikada": "cert" in yerler,
                                "kavram_bulundu": any(eslesir(c, yz[u]) for c in cik),
                                "yuzey_bulundu": bool(li) and _norm(li[0]) in cik_n})
                sahip = set(k["beceriler"])
                n_k = n_baska = n_disi = 0
                for c in cik:
                    es = [u for u in ev.k if eslesir(c, yz[u])]
                    if any(u in sahip for u in es):
                        n_k += 1
                    elif es:
                        n_baska += 1
                    else:
                        n_disi += 1
                kes.append({"kol": kol, "calisma": ad0, "cv_dil": k["cv_dil"], "n_cikan": len(cik),
                            "kisinin_becerisi": n_k, "baska_kavram": n_baska, "evren_disi": n_disi})
    s = pd.DataFrame(sat)
    if s.empty:
        print("veri yok")
        return
    tablo_yaz(s, BURASI / "beceri_satirlari.csv")
    acik = s[s["mod"] != "ortuk"]
    r1 = acik.groupby(["kol", "cv_dil", "bicim"]).agg(n=("kavram_bulundu", "size"), duyarlilik_kavram=("kavram_bulundu", "mean"),
                                                      duyarlilik_yuzey=("yuzey_bulundu", "mean")).reset_index()
    tablo_yaz(r1, BURASI / "duyarlilik_dil_bicim.csv")
    r2 = s.groupby(["kol", "cv_dil", "mod"]).agg(n=("kavram_bulundu", "size"), duyarlilik_kavram=("kavram_bulundu", "mean")).reset_index()
    tablo_yaz(r2, BURASI / "duyarlilik_dil_mod.csv")
    r3 = s.groupby(["kol", "cv_dil", "yari"]).agg(n=("kavram_bulundu", "size"), duyarlilik_kavram=("kavram_bulundu", "mean")).reset_index()
    tablo_yaz(r3, BURASI / "duyarlilik_dil_yari.csv")
    k = pd.DataFrame(kes)
    tablo_yaz(k, BURASI / "kesinlik_kisi.csv")
    kk = k.groupby(["kol", "cv_dil"]).agg(n_cv=("n_cikan", "size"), cikan_medyan=("n_cikan", "median"),
                                         cikan_ort=("n_cikan", "mean"), sifir_orani=("n_cikan", lambda x: (x == 0).mean()),
                                         kisinin=("kisinin_becerisi", "sum"), baska=("baska_kavram", "sum"),
                                         disi=("evren_disi", "sum")).reset_index()
    kk["kesinlik_evren_ici"] = kk["kisinin"] / (kk["kisinin"] + kk["baska"]).replace(0, np.nan)
    kk["evren_disi_payi"] = kk["disi"] / (kk["kisinin"] + kk["baska"] + kk["disi"]).replace(0, np.nan)
    tablo_yaz(kk, BURASI / "kesinlik_ozet.csv")
    print("Modül B tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
