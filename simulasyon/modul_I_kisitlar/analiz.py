"""Module I, hosts' requirements: how often are they violated in the first 10, and for whom?"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
sys.path.insert(0, str(BURASI))
from analiz_ortak import (  # noqa: E402
    SAF, bootstrap_ozet, calisma, hazir_dunyalar, ilanlar, kisiler, pkl, tablo_yaz, uyum_tablolari,
)
from cekirdek import metrikler as M  # noqa: E402
from istek_cikarici import cikar  # noqa: E402
from ortak import KOK  # noqa: E402
from uret_dunya import CEFR_I  # noqa: E402

sys.path.insert(0, str(KOK / "web_public"))
from katilimci_bilgisi import ESC_RESIDENCE  # noqa: E402

KISITLAR = ("yas", "ikamet", "dil", "tarih", "son_basvuru", "ehliyet")


def gruplar(k):
    en = k["diller"].get("en", "")
    return {"yas_31_arti": k["yas"] >= 31, "esc_disi_ikamet": k["ikamet"] not in ESC_RESIDENCE,
            "ingilizce_B1_alti": CEFR_I.get(en, -1) < CEFR_I["B1"], "ehliyetsiz": not k["ehliyet"],
            "tr_icerik": k["cv_dil"] == "tr_icerik", "hepsi": True}


def gercekci_ihlal(k, cik, son_basvuru_gecmis):
    ih = False
    if cik["yas_araligi"]:
        a, u = cik["yas_araligi"]
        ih |= k["yas"] < a or (u is not None and k["yas"] > u)
    ih |= k["ikamet"] not in ESC_RESIDENCE
    if "en" in cik["dil_istekleri"]:
        ih |= CEFR_I.get(k["diller"].get("en", ""), -1) < CEFR_I.get(cik["dil_istekleri"]["en"], 0)
    return ih or son_basvuru_gecmis


def cikarici_dogrulugu():
    rows = []
    for il in ilanlar(SAF[0]) + ilanlar(SAF[1]):
        d, c = il["dogru"], cikar(il["full_description"])
        rows.append({"metin_dili": d["metin_dili"], "yas_dogru": c["yas_araligi"] == d["yas_araligi"],
                     "dil_dogru": c["dil_istekleri"] == d["dil_istekleri"],
                     "ehliyet_dogru": c["ehliyet_gerekli"] == d["ehliyet_gerekli"]})
    tablo_yaz(pd.DataFrame(rows).groupby("metin_dili").mean().reset_index(),
              BURASI / "cikarici_sentetik_dogruluk.csv")


def gercek_ilan_istekleri():
    g = pd.read_pickle(KOK / "IP1_output_listings_with_skills.pkl").drop_duplicates("link")
    istek = [cikar(str(t or "")) for t in g["full_description"]]
    s = pd.DataFrame({"link": g["link"].to_numpy(), "yas": [c["yas_araligi"] for c in istek],
                      "dil": [c["dil_istekleri"] for c in istek], "ehliyet": [c["ehliyet_gerekli"] for c in istek],
                      "yapilandirilmis_son_basvuru": g["application_deadline"].notna().to_numpy()})
    oran = {"n_ilan": len(s), "yas_yazili": s["yas"].notna().mean(), "dil_duzeyi_yazili": s["dil"].map(bool).mean(),
            "ehliyet_yazili": s["ehliyet"].mean(),
            "yapilandirilmis_son_basvuru": s["yapilandirilmis_son_basvuru"].mean()}
    tablo_yaz(pd.DataFrame([oran]), BURASI / "gercek_istek_sikligi.csv")
    ornek = s.sample(50, random_state=2026)
    aciklama = g.set_index("link").loc[ornek["link"], "full_description"].str[:3000].to_numpy()
    ornek.assign(aciklama=aciklama, elle_yas="", elle_dil="", elle_ehliyet="").to_csv(
        BURASI / "dogrulama_50.csv", index=False)


def filtre_olculeri(sira, maske, ihlal, rel) -> dict:
    kalan = np.array([i for i in sira if not maske[i]], dtype=int)
    return {"nDCG@10_rel": M.ndcg(kalan, rel, 10), "ihlal@10": float(ihlal[kalan[:10]].mean()) if len(kalan) else np.nan}


def dunya_ihlalleri(ad):
    sr = pkl(calisma(ad) / "siralar.pkl")
    links = sr["link"]
    il = {x["link"]: x for x in ilanlar(ad)}
    istekler = [cikar(il[link]["full_description"]) for link in links]
    son_gecmis = np.array([il[link]["dogru"]["son_basvuru"] < 0 for link in links])
    uyum_tablosu = uyum_tablolari(ad, links)
    ihlaller, filtreler = [], []
    for k in kisiler(ad):
        if k["id"] not in sr["siralar"]:
            continue
        kimlik = {"calisma": ad, "yari": ad[-1], "kisi": k["id"]}
        uyum, sira = uyum_tablosu(k["id"]), sr["siralar"][k["id"]]["v3_noL"]
        ihlal = (uyum["n_ihlal"] > 0).to_numpy()
        ilk10 = [x.split(",") for x in uyum["kisit_ihlali"].fillna("").iloc[sira[:10]]]
        gr = gruplar(k)
        ihlaller.append({**kimlik, **gr, "ihlal@10": float(ihlal[sira[:10]].mean()), "taban_ihlal": float(ihlal.mean()),
                         **{f"ihlal@10_{t}": float(np.mean([t in x for x in ilk10])) for t in KISITLAR}})
        tahmin = [gercekci_ihlal(k, istek, gecmis) for istek, gecmis in zip(istekler, son_gecmis)]
        maskeler = {"v3_noL": np.zeros(len(links), bool), "filtre_ust_sinir": ihlal, "filtre_gercekci": tahmin}
        filtreler += [{**kimlik, "kol": kol, "tr_icerik": gr["tr_icerik"],
                       **filtre_olculeri(sira, maske, ihlal, uyum["rel"].to_numpy())}
                      for kol, maske in maskeler.items()]
    return ihlaller, filtreler


def grup_ozeti(s) -> pd.DataFrame:
    rows = []
    for grup in ("hepsi", "yas_31_arti", "esc_disi_ikamet", "ingilizce_B1_alti", "ehliyetsiz", "tr_icerik"):
        for yari, h in s[s[grup]].groupby("yari"):
            b = bootstrap_ozet(h["ihlal@10"].to_numpy()).drop("n")
            rows.append({"grup": grup, "yari": yari, "n_kisi": len(h), **b.add_prefix("ihlal@10_").to_dict(),
                         "taban_ihlal_ort": h["taban_ihlal"].mean(),
                         "fark_ihlal10_eksi_taban": (h["ihlal@10"] - h["taban_ihlal"]).mean()})
    return pd.DataFrame(rows)


def main():
    cikarici_dogrulugu()
    gercek_ilan_istekleri()
    ihlaller, filtreler = [], []
    for ad in hazir_dunyalar():
        i, f = dunya_ihlalleri(ad)
        ihlaller += i
        filtreler += f
    if not ihlaller:
        print("veri yok (yalnız çıkarıcı tabloları yazıldı)")
        return
    s = pd.DataFrame(ihlaller)
    tablo_yaz(s, BURASI / "ihlal_kisi.csv", 4)
    tablo_yaz(grup_ozeti(s), BURASI / "ihlal_grup_ozet.csv", 4)
    t = pd.DataFrame(filtreler).groupby(["kol", "yari"]).agg(
        n=("kisi", "size"), nDCG10_rel=("nDCG@10_rel", "mean"), ihlal10=("ihlal@10", "mean")).reset_index()
    tablo_yaz(t, BURASI / "filtre_kollari.csv", 4)
    print("Modül I tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
