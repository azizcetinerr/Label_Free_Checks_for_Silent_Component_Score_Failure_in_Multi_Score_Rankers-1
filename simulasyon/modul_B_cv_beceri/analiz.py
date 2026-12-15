"""Module B, CV skill extraction: how many of the seeded skills are found?"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import SAF, calisma, eslesir, gecerli_kisiler, kavram_yuzeyleri, normallestir, tablo_yaz  # noqa: E402
from uret_dunya import Evren  # noqa: E402


def beceri_satirlari(k, cikan, yuzeyler):
    cikan_norm = {normallestir(c) for c in cikan}
    for u, b in k["beceriler"].items():
        ogeler = [o for o in k["ogeler"] if u in o["beceriler"]]
        liste = [o["metin"] for o in ogeler if o["etiket"] == "li"]
        yield {"cv_dil": k["cv_dil"], "mod": b["mod"], "bicim": k["yuzey_bicim"].get(u, "yok(ortuk)"),
               "sertifikada": any(o["bolum"] == "cert" for o in ogeler),
               "kavram_bulundu": any(eslesir(c, yuzeyler[u]) for c in cikan),
               "yuzey_bulundu": bool(liste) and normallestir(liste[0]) in cikan_norm}


def kesinlik_satiri(k, cikan, yuzeyler) -> dict:
    sayac = Counter()
    for c in cikan:
        eslesen = {u for u, y in yuzeyler.items() if eslesir(c, y)}
        tur = "evren_disi" if not eslesen else "kisinin_becerisi" if eslesen & set(k["beceriler"]) else "baska_kavram"
        sayac[tur] += 1
    return {"cv_dil": k["cv_dil"], "n_cikan": len(cikan),
            **{tur: sayac[tur] for tur in ("kisinin_becerisi", "baska_kavram", "evren_disi")}}


def duyarlilik_tablolari(s):
    olcu = {"n": ("kavram_bulundu", "size"), "duyarlilik_kavram": ("kavram_bulundu", "mean")}
    bicim = s[s["mod"] != "ortuk"].groupby(["kol", "cv_dil", "bicim"])
    tablo_yaz(bicim.agg(**olcu, duyarlilik_yuzey=("yuzey_bulundu", "mean")).reset_index(),
              BURASI / "duyarlilik_dil_bicim.csv")
    for kirilim in ("mod", "yari"):
        tablo_yaz(s.groupby(["kol", "cv_dil", kirilim]).agg(**olcu).reset_index(),
                  BURASI / f"duyarlilik_dil_{kirilim}.csv")


def kesinlik_tablosu(k):
    t = k.groupby(["kol", "cv_dil"]).agg(
        n_cv=("n_cikan", "size"), cikan_medyan=("n_cikan", "median"), cikan_ort=("n_cikan", "mean"),
        sifir_orani=("n_cikan", lambda x: (x == 0).mean()), kisinin=("kisinin_becerisi", "sum"),
        baska=("baska_kavram", "sum"), disi=("evren_disi", "sum")).reset_index()
    evren_ici = t["kisinin"] + t["baska"]
    t["kesinlik_evren_ici"] = t["kisinin"] / evren_ici.replace(0, np.nan)
    t["evren_disi_payi"] = t["disi"] / (evren_ici + t["disi"]).replace(0, np.nan)
    tablo_yaz(t, BURASI / "kesinlik_ozet.csv")


def main():
    yuzeyler = kavram_yuzeyleri(Evren())
    beceriler, kesinlik = [], []
    for ad in SAF:
        for kol, kosu in (("ayristirilmis", ad), ("tam", ad + "_tam")):
            if not calisma(kosu).exists():
                continue
            for k, r in gecerli_kisiler(kosu, ad):
                cikan = r["cv_skills"]
                beceriler += [{"kol": kol, "calisma": ad, "yari": ad[-1], **satir}
                              for satir in beceri_satirlari(k, cikan, yuzeyler)]
                kesinlik.append({"kol": kol, "calisma": ad, **kesinlik_satiri(k, cikan, yuzeyler)})
    if not beceriler:
        print("veri yok")
        return
    s, k = pd.DataFrame(beceriler), pd.DataFrame(kesinlik)
    tablo_yaz(s, BURASI / "beceri_satirlari.csv")
    tablo_yaz(k, BURASI / "kesinlik_kisi.csv")
    duyarlilik_tablolari(s)
    kesinlik_tablosu(k)
    print("Modül B tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
