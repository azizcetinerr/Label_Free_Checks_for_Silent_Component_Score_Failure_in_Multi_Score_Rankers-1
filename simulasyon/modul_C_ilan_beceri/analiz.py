"""Module C, listing skill extraction: how well are the seeded skills represented in the system?"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import SAF, calisma, eslesir, ilanlar, kavram_yuzeyleri, pkl, tablo_yaz  # noqa: E402
from uret_dunya import Evren  # noqa: E402

ISTEK_SOZ = {"dil": r"\b(english|spanish|german|french|italian|language|b1|b2|a2|c1)\b",
             "yas": r"\b(age|aged|years old)\b", "ehliyet": r"\b(driving|licen[cs]e|driver)\b",
             "tarih": r"\b(deadline|start date|duration|months?)\b"}


def beceri_satirlari(d, uzunluk, ham, suzulmus, yuzeyler):
    for tur in ("zorunlu", "tercih"):
        for u in d[tur]:
            yield {"metin_dili": d["metin_dili"], "uslup": d["uslup"], "n_zorunlu": d["n_zorunlu"],
                   "az_becerili": d["n_zorunlu"] <= 2, "tur": tur, "bicim": d["bicim"].get(u), "uzunluk": uzunluk,
                   "ham_bulundu": any(eslesir(c, yuzeyler[u]) for c in ham),
                   "suzulmus_bulundu": any(eslesir(c, yuzeyler[u]) for c in suzulmus)}


def ilan_satiri(d, ham, suzulmus, yuzeyler) -> dict:
    hedef = {*d["zorunlu"], *d["tercih"]}
    eslesen = [{u for u, y in yuzeyler.items() if eslesir(c, y)} for c in suzulmus]
    n_hedef, n_evren = sum(bool(e & hedef) for e in eslesen), sum(map(bool, eslesen))
    return {"metin_dili": d["metin_dili"], "uslup": d["uslup"], "n_ham": len(ham), "n_suzulmus": len(suzulmus),
            "suz_hedef": n_hedef, "suz_baska_kavram": n_evren - n_hedef, "suz_evren_disi": len(suzulmus) - n_evren,
            **{f"istek_{k}_listede": any(re.search(p, c) for c in suzulmus) for k, p in ISTEK_SOZ.items()},
            "dil_istegi_var": bool(d["dil_istekleri"]), "ehliyet_gerekli": d["ehliyet_gerekli"]}


def duyarlilik_tablosu(s):
    s["uzunluk_ceyrek"] = pd.qcut(s["uzunluk"], 4, labels=["Q1", "Q2", "Q3", "Q4"])
    olcu = {"n": ("ham_bulundu", "size"), "duyarlilik_ham": ("ham_bulundu", "mean"),
            "duyarlilik_suzulmus": ("suzulmus_bulundu", "mean")}
    out = []
    for kir in ("metin_dili", "uslup", "az_becerili", "bicim", "uzunluk_ceyrek", "yari"):
        g = s.groupby(["tur", kir], observed=True).agg(**olcu).reset_index()
        out.append(g.rename(columns={kir: "deger"}).assign(kirilim=kir))
    out.append(s.groupby("tur").agg(**olcu).reset_index().assign(kirilim="hepsi", deger="hepsi"))
    tablo_yaz(pd.concat(out)[["kirilim", "deger", "tur", *olcu]], BURASI / "duyarlilik.csv")


def dil_tablosu(i):
    t = i.groupby("metin_dili").agg(
        n_ilan=("n_ham", "size"), ham_medyan=("n_ham", "median"), suz_medyan=("n_suzulmus", "median"),
        suz_bos_orani=("n_suzulmus", lambda x: (x == 0).mean()), hedef=("suz_hedef", "sum"),
        baska=("suz_baska_kavram", "sum"), disi=("suz_evren_disi", "sum")).reset_index()
    t["kesinlik_evren_ici"] = t["hedef"] / (t["hedef"] + t["baska"]).replace(0, np.nan)
    tablo_yaz(t, BURASI / "ilan_ozet_dil.csv")


def istek_tablosu(i):
    oranlar = {k: i[f"istek_{k}_listede"] for k in ISTEK_SOZ}
    oranlar["dil (yalnız dil isteği olan ilanlar)"] = i.loc[i["dil_istegi_var"], "istek_dil_listede"]
    oranlar["ehliyet (yalnız ehliyet isteyen ilanlar)"] = i.loc[i["ehliyet_gerekli"], "istek_ehliyet_listede"]
    tablo_yaz(pd.DataFrame([{"istek": k, "listede_gecen_ilan_orani": v.mean()} for k, v in oranlar.items()]),
              BURASI / "istek_temsili.csv")


def main():
    yuzeyler = kavram_yuzeyleri(Evren())
    beceriler, ilan_satirlari = [], []
    for ad in SAF:
        if not (calisma(ad) / "ilan_tarafi.pkl").exists():
            continue
        hamlar = pd.read_pickle(calisma(ad) / "ilanlar_hazir.pkl").set_index("link")["extracted_skills"]
        it = pkl(calisma(ad) / "ilan_tarafi.pkl")
        suzulmusler = dict(zip(it["link"], it["lists"]))
        for il in ilanlar(ad):
            d, ham, suzulmus = il["dogru"], hamlar[il["link"]], suzulmusler.get(il["link"], [])
            uzunluk = len(il["full_description"])
            beceriler += [{"calisma": ad, "yari": ad[-1], **satir}
                          for satir in beceri_satirlari(d, uzunluk, ham, suzulmus, yuzeyler)]
            ilan_satirlari.append({"calisma": ad, **ilan_satiri(d, ham, suzulmus, yuzeyler)})
    if not beceriler:
        print("veri yok")
        return
    i = pd.DataFrame(ilan_satirlari)
    duyarlilik_tablosu(pd.DataFrame(beceriler))
    dil_tablosu(i)
    istek_tablosu(i)
    print("Modül C tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
