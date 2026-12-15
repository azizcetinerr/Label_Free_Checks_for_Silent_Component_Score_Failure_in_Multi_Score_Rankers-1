"""Module D, EXPLORATORY (not pre-registered): dense baseline with the CV text only."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import calisma, dil_grubu, hazir_dunyalar, ilanlar, pkl, tablo_yaz  # noqa: E402
from cekirdek import metrikler as M  # noqa: E402
from cekirdek.degerlendir import Yogun, ranker_cfg  # noqa: E402
from kesif_bm25 import degerlendirilen_kisiler  # noqa: E402


def dunya_satirlari(ad, yogun):
    it = pkl(calisma(ad) / "ilan_tarafi.pkl")
    links, ids = it["link"], it["ids"]
    aciklama = {il["link"]: il["full_description"] for il in ilanlar(ad)}
    aciklamalar = [aciklama[link] for link in links]
    for _, kimlik, metin, rel, ndcg in degerlendirilen_kisiler(ad, links):
        yield {**kimlik, "v3_noL": ndcg["v3_noL"], "yogun_cv_mektup": ndcg["yogun"],
               "yogun_cv": M.ndcg(yogun.sirala(metin, links, aciklamalar, ids), rel, 10)}


def ozet_tablosu(d) -> pd.DataFrame:
    gruplar = [*d.groupby(["yari", "dil_grubu"]), *(((yari, "hepsi"), h) for yari, h in d.groupby("yari")),
               (("AB", "hepsi"), d)]
    rows = []
    for (yari, grup), h in gruplar:
        fark, alt, ust = M.bootstrap_fark(h["v3_noL"], h["yogun_cv"])
        rows.append({"yari": yari, "dil_grubu": grup, "n": len(h), "v3_noL": h["v3_noL"].mean(),
                     "yogun_cv": h["yogun_cv"].mean(), "yogun_cv_mektup": h["yogun_cv_mektup"].mean(),
                     "fark_v3_eksi_yogun_cv": fark, "ga_alt": alt, "ga_ust": ust})
    return pd.DataFrame(rows)


def main():
    yogun = Yogun(ranker_cfg())
    satirlar, t0 = [], time.time()
    for ad in hazir_dunyalar():
        yogun.parcalari_unut()
        satirlar += dunya_satirlari(ad, yogun)
        yogun.enc.kaydet()
        print(f"{ad}: {len(satirlar)} kişi, {time.time() - t0:.0f} sn", flush=True)
    d = pd.DataFrame(satirlar)
    tablo_yaz(d, BURASI / "kesif_yogun_cv.csv", 4)
    ozet = ozet_tablosu(d.assign(dil_grubu=d["cv_dil"].map(dil_grubu)))
    tablo_yaz(ozet, BURASI / "kesif_yogun_ozet.csv", 4)
    print(ozet.to_string())


if __name__ == "__main__":
    main()
