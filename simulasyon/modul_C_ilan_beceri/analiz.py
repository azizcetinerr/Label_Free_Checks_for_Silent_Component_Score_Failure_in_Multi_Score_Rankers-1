"""Module C, listing skill extraction: how well are the required/preferred skills seeded into the synthetic listings
represented in the system?

Two levels: the raw SkillNER output (`extracted_skills`, ilanlar_hazir.pkl) and the filtered list the ranker uses
(`skills_v3`: stop words removed; a non-English listing keeps only skills also seen in English listings;
ilan_tarafi.pkl). Matching rule: analiz_ortak.eslesir (no model).
Requirements (language level, age, dates, licence): does a phrase about them occur in the filtered list (word list).
"""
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


def main():
    ev = Evren()
    yz = kavram_yuzeyleri(ev)
    sat, ist = [], []
    for ad in SAF:
        if not (calisma(ad) / "ilan_tarafi.pkl").exists():
            continue
        hz = pd.read_pickle(calisma(ad) / "ilanlar_hazir.pkl").set_index("link")
        it = pkl(calisma(ad) / "ilan_tarafi.pkl")
        suz = dict(zip(it["link"], it["lists"]))
        for il in ilanlar(ad):
            d = il["dogru"]
            ham = list(hz.loc[il["link"], "extracted_skills"])
            s3 = suz.get(il["link"], [])
            uz = len(il["full_description"])
            for tur, us in (("zorunlu", d["zorunlu"]), ("tercih", d["tercih"])):
                for u in us:
                    sat.append({"calisma": ad, "yari": ad[-1], "metin_dili": d["metin_dili"], "uslup": d["uslup"],
                                "n_zorunlu": d["n_zorunlu"], "az_becerili": d["n_zorunlu"] <= 2, "tur": tur,
                                "bicim": d["bicim"].get(u), "uzunluk": uz,
                                "ham_bulundu": any(eslesir(c, yz[u]) for c in ham),
                                "suzulmus_bulundu": any(eslesir(c, yz[u]) for c in s3)})
            hedef = set(d["zorunlu"]) | set(d["tercih"])
            n_iyi = sum(any(eslesir(c, yz[u]) for u in hedef) for c in s3)
            n_baska = sum((not any(eslesir(c, yz[u]) for u in hedef)) and any(eslesir(c, yz[u]) for u in ev.k) for c in s3)
            ist.append({"calisma": ad, "metin_dili": d["metin_dili"], "uslup": d["uslup"], "n_ham": len(ham),
                        "n_suzulmus": len(s3), "suz_hedef": n_iyi, "suz_baska_kavram": n_baska,
                        "suz_evren_disi": len(s3) - n_iyi - n_baska,
                        **{f"istek_{k}_listede": any(re.search(p, c) for c in s3) for k, p in ISTEK_SOZ.items()},
                        "dil_istegi_var": bool(d["dil_istekleri"]), "ehliyet_gerekli": d["ehliyet_gerekli"]})
    s = pd.DataFrame(sat)
    if s.empty:
        print("veri yok")
        return
    s["uzunluk_ceyrek"] = pd.qcut(s["uzunluk"], 4, labels=["Q1", "Q2", "Q3", "Q4"])
    agg = dict(n=("ham_bulundu", "size"), duyarlilik_ham=("ham_bulundu", "mean"), duyarlilik_suzulmus=("suzulmus_bulundu", "mean"))
    out = []
    for kir in ("metin_dili", "uslup", "az_becerili", "bicim", "uzunluk_ceyrek", "yari"):
        g = s.groupby(["tur", kir], observed=True).agg(**agg).reset_index().rename(columns={kir: "deger"})
        out.append(g.assign(kirilim=kir))
    out.append(s.groupby("tur").agg(**agg).reset_index().assign(kirilim="hepsi", deger="hepsi"))
    tablo_yaz(pd.concat(out)[["kirilim", "deger", "tur", "n", "duyarlilik_ham", "duyarlilik_suzulmus"]],
              BURASI / "duyarlilik.csv")
    i = pd.DataFrame(ist)
    o = i.groupby("metin_dili").agg(n_ilan=("n_ham", "size"), ham_medyan=("n_ham", "median"),
                                   suz_medyan=("n_suzulmus", "median"), suz_bos_orani=("n_suzulmus", lambda x: (x == 0).mean()),
                                   hedef=("suz_hedef", "sum"), baska=("suz_baska_kavram", "sum"),
                                   disi=("suz_evren_disi", "sum")).reset_index()
    o["kesinlik_evren_ici"] = o["hedef"] / (o["hedef"] + o["baska"]).replace(0, np.nan)
    tablo_yaz(o, BURASI / "ilan_ozet_dil.csv")
    rows = []
    for k in ISTEK_SOZ:
        rows.append({"istek": k, "listede_gecen_ilan_orani": i[f"istek_{k}_listede"].mean()})
    rows.append({"istek": "dil (yalnız dil isteği olan ilanlar)", "listede_gecen_ilan_orani": i.loc[i["dil_istegi_var"], "istek_dil_listede"].mean()})
    rows.append({"istek": "ehliyet (yalnız ehliyet isteyen ilanlar)", "listede_gecen_ilan_orani": i.loc[i["ehliyet_gerekli"], "istek_ehliyet_listede"].mean()})
    tablo_yaz(pd.DataFrame(rows), BURASI / "istek_temsili.csv")
    print("Modül C tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
