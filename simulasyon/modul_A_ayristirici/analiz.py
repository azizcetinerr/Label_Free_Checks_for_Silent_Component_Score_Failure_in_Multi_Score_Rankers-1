"""Module A, parser: which CV sections reach the system, and what does the loss cost?"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
sys.path.insert(0, str(BURASI.parent / "dunya"))
import sablonlar_metin as SM  # noqa: E402
from analiz_ortak import (  # noqa: E402
    SAF, ayristirmalar, bootstrap_ozet, calisma, hazir, hazir_dunyalar, kisiler, metrik, tablo_yaz,
)

OKUNAN_DILLER = ("en", "tr_icerik", "es", "de")


def ayristirma_kayiplari():
    ogeler, beceriler, hatalar = [], [], []
    for ad in SAF:
        if not (calisma(ad) / "ayristirma.jsonl").exists():
            continue
        ayr = ayristirmalar(ad)
        for k in kisiler(ad):
            if k["id"] not in ayr:
                continue
            r = ayr[k["id"]]
            kimlik = {"calisma": ad, "cv_dil": k["cv_dil"]}
            hatalar.append({**kimlik, "hata": r["hata"] is not None})
            satirlar = set(r["metin"].splitlines())
            ogeler += [{**kimlik, "bolum": o["bolum"], "ulasti": o["metin"] in satirlar, "karakter": len(o["metin"])}
                       for o in k["ogeler"]]
            ulasan = {u for o in k["ogeler"] if o["metin"] in satirlar for u in o["beceriler"]}
            beceriler += [{**kimlik, "mod": b["mod"], "ortuk_yer": k["ortuk_yer"].get(u, ""), "ulasti": u in ulasan}
                          for u, b in k["beceriler"].items()]
    return pd.DataFrame(ogeler), pd.DataFrame(beceriler), pd.DataFrame(hatalar)


def karakter_orani(g) -> float:
    return g.loc[g["ulasti"], "karakter"].sum() / g["karakter"].sum()


def bolum_tablolari(ogeler):
    t = ogeler[ogeler["cv_dil"].isin(OKUNAN_DILLER)].groupby("bolum").apply(lambda g: pd.Series({
        "oge": len(g), "ulasan_oge_orani": g["ulasti"].mean(), "ulasan_karakter_orani": karakter_orani(g)})).reset_index()
    t["ayristirici_okuyor"] = t["bolum"].isin(SM.AYRISTIRICININ_OKUDUGU)
    tablo_yaz(t, BURASI / "bolum_geri_kazanim.csv")
    diller = ogeler.groupby("cv_dil").apply(lambda g: pd.Series({"karakter_orani": karakter_orani(g)})).reset_index()
    tablo_yaz(diller, BURASI / "karakter_orani_dil.csv")


def beceri_tablosu(beceriler):
    def kirilim(df, sutun, tur):
        t = df.groupby(sutun)["ulasti"].agg(["size", "mean"]).reset_index()
        return t.rename(columns={sutun: "kirilim"}).assign(tur=tur)

    b = beceriler[beceriler["cv_dil"].isin(OKUNAN_DILLER)]
    hepsi = pd.DataFrame([{"kirilim": "hepsi", "size": len(b), "mean": b["ulasti"].mean(), "tur": "hepsi"}])
    t = pd.concat([kirilim(b, "mod", "mod"),
                   kirilim(b[b["mod"] == "ortuk"], "ortuk_yer", "yalniz_ortuk_cumle_yeri"), hepsi])
    tablo_yaz(t.rename(columns={"size": "n_beceri", "mean": "ulasan_orani"}), BURASI / "beceri_kaybi.csv")


def alarm_tablosu(hatalar):
    t = hatalar.groupby("cv_dil")["hata"].agg(["size", "mean"]).reset_index()
    t = t.rename(columns={"size": "n_cv", "mean": "hata_orani"})
    t["baslik"] = t["cv_dil"].map({"tr_tam": "TR", "karisik_baslik": "karışık"}).fillna("EN")
    tablo_yaz(t, BURASI / "baslik_alarmi.csv")


def kayip_bedeli():
    bedel = []
    for ad in hazir_dunyalar():
        if not hazir(ad + "_tam"):
            continue
        ayr, tam = (m[m["sistem"] == "v3_noL"] for m in (metrik(ad), metrik(ad + "_tam")))
        j = ayr[["kisi", "cv_dil", "nDCG@10_b", "nDCG@10"]].merge(
            tam[["kisi", "nDCG@10_b", "nDCG@10"]], on="kisi", suffixes=("_ayr", "_tam"))
        j["fark_b"] = j["nDCG@10_b_tam"] - j["nDCG@10_b_ayr"]
        bedel.append(j.assign(calisma=ad, tohum=int(ad[5]), yari=ad[-1]))
    if not bedel:
        return
    bedel = pd.concat(bedel)
    tablo_yaz(bedel, BURASI / "kayip_bedeli.csv", 4)
    ozet = [{"yari": yari, "cv_dil": dil, **bootstrap_ozet(g["fark_b"].to_numpy()).to_dict(),
             "ayr_ort": g["nDCG@10_b_ayr"].mean(), "tam_ort": g["nDCG@10_b_tam"].mean(),
             "tohum_ort_fark": list(g.groupby("tohum")["fark_b"].mean().round(3))}
            for (yari, dil), g in bedel.groupby(["yari", "cv_dil"])]
    tablo_yaz(pd.DataFrame(ozet), BURASI / "kayip_bedeli_ozet.csv", 4)


def main():
    ogeler, beceriler, hatalar = ayristirma_kayiplari()
    bolum_tablolari(ogeler)
    beceri_tablosu(beceriler)
    alarm_tablosu(hatalar)
    kayip_bedeli()
    print("Modül A tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
