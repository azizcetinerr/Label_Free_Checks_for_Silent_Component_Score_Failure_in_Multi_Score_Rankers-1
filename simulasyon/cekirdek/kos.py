"""Computes and stores the ranker components for every person of a world; an interrupted run resumes.

    python simulasyon/cekirdek/kos.py --dunya simulasyon/dunya/cikti/saf_t1_A --ad saf_t1_A --tohum 1
"""
from __future__ import annotations

import argparse
import json
import logging
import pickle
import sys
import time
from collections import defaultdict
from pathlib import Path

import pandas as pd

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "dunya"))
from europass_html import ayristir, html_yaz  # noqa: E402
from ortak import KOK, calisma_ac, jsonl_oku, jsonl_yaz  # noqa: E402
from uret_dunya import Evren  # noqa: E402

from cekirdek.kur import ilan_becerileri, onbellekleri_kaydet, siralayici_kur  # noqa: E402
from cekirdek.siralayici import IlanTarafi, bilesenler  # noqa: E402

GERCEK_ILANLAR = KOK / "IP1_output_listings_with_skills.pkl"
SAKLANAN = ("m_u", "e_u", "L", "best_sim", "evidence", "cv_skills", "paragraflar", "en_iyi_satir")


def ara_oku(yol):
    out = {}
    if yol.exists():
        with open(yol, "rb") as f:
            while True:
                try:
                    r = pickle.load(f)
                except (EOFError, pickle.UnpicklingError):
                    break
                out[r["id"]] = r
    return out


def gercek_ilanlar() -> pd.DataFrame:
    df = pd.read_pickle(GERCEK_ILANLAR).drop_duplicates(subset="link").reset_index(drop=True)
    return df[["link", "full_description", "title", "country", "town", "topics", "organization_name",
               "application_deadline", "extracted_skills"]]


def argumanlar():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dunya", required=True)
    ap.add_argument("--ad", required=True)
    ap.add_argument("--tohum", type=int, required=True)
    ap.add_argument("--hizli", action="store_true")
    ap.add_argument("--cv-alani", default="cv_ayristirilmis", choices=["cv_ayristirilmis", "cv_tam"])
    ap.add_argument("--mektupsuz", action="store_true", help="L hesaplanmaz")
    ap.add_argument("--parca", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--on-hesap", action="store_true", help="NLI önbelleğini tüm (satır, beceri) çiftleriyle önce doldur")
    ap.add_argument("--klasor", default="", help="çalışma klasörü (varsayılan simulasyon/calismalar/<tarih>_<ad>)")
    return ap.parse_args()


def kisileri_sec(dunya, limit, parca) -> list:
    kisiler = jsonl_oku(dunya / "kisiler.jsonl")
    if limit:
        kisiler = kisiler[:limit]
    if parca:
        i, n = map(int, parca.split("/"))
        kisiler = kisiler[i::n]
    return kisiler


def ilan_tarafi_yaz(yol, it):
    with open(yol, "wb") as f:
        pickle.dump({"link": it.df["link"].tolist(), "ids": it.ids, "lists": it.lists,
                     "uniq": it.uniq, "idf": it.idf, "D": it.D, "lang": it.lang}, f)


def nli_on_hesap(rk, beceriler, metinler):
    hip = [rk.cfg["nli_hypothesis"].format(skill=s) for s in beceriler]
    satirlar = {ln.strip() for metin in metinler for ln in metin.splitlines()}
    prem = sorted(s for s in satirlar if len(s) > rk.cfg["min_paragraph_chars"])
    print(f"NLI ön hesap: {len(prem)} satır x {len(hip)} beceri = {len(prem) * len(hip)} çift", flush=True)
    rk.nli.on_hesapla(prem, hip)


def modelleri_kur(hizli):
    evren = Evren()
    etiketler = [evren.etiket(u, d) for u in evren.k for d in ("en", "es", "de", "fr", "tr")]
    t0 = time.time()
    rk = siralayici_kur(hizli, etiketler)
    print(f"Modeller: {time.time() - t0:.0f} sn ({'SAHTE' if hizli else 'gerçek'})", flush=True)
    return rk


class IlanKumesi:
    def __init__(self, rk, ilanlar, df_sent, ekilmis):
        self.rk, self.df_sent, self.ekilmis = rk, df_sent, ekilmis
        if ekilmis:
            self.gercek = gercek_ilanlar()
            self.ekilen_linkler = defaultdict(list)
            for il in ilanlar:
                self.ekilen_linkler[il["dogru"].get("ekilen_kisi")].append(il["link"])
        else:
            self.ortak = IlanTarafi(rk, df_sent)

    def kisi_icin(self, kisi_id):
        if not self.ekilmis:
            return self.ortak
        kendi = self.df_sent[self.df_sent["link"].isin(self.ekilen_linkler[kisi_id])]
        return IlanTarafi(self.rk, pd.concat([self.gercek, kendi], ignore_index=True))

    def beceriler(self) -> list:
        if not self.ekilmis:
            return self.ortak.uniq
        hepsi = IlanTarafi(self.rk, pd.concat([self.gercek, self.df_sent]))
        return sorted({s for liste in hepsi.lists for s in liste})


def kisileri_hesapla(rk, kume, kisiler, metinler, hatalar, ara, a):
    bitti = ara_oku(ara)
    print(f"Ara kayıtta {len(bitti)} kişi; kalan {sum(k['id'] not in bitti for k in kisiler)}", flush=True)
    for n, k in enumerate(kisiler, 1):
        if k["id"] in bitti:
            continue
        t = time.time()
        it, metin = kume.kisi_icin(k["id"]), metinler[k["id"]]
        cvb = rk.cv_skills(metin) if metin else []
        b = bilesenler(it, metin, cvb, "" if a.mektupsuz else k["mektup"]["metin"])
        kayit = {"id": k["id"], "hata": hatalar[k["id"]], "cv_alani": a.cv_alani, "sure_sn": time.time() - t,
                 **{x: b[x] for x in SAKLANAN}}
        if kume.ekilmis:
            kayit.update(link=it.df["link"].tolist(), ids=it.ids, uniq=it.uniq, lists=it.lists, D=it.D)
        with open(ara, "ab") as f:
            pickle.dump(kayit, f)
        if n % 10 == 0 or n == len(kisiler):
            onbellekleri_kaydet(rk)
            print(f"[{n}/{len(kisiler)}] {k['id']} {k['cv_dil']}: {len(cvb)} CV becerisi, {time.time() - t:.1f} sn",
                  flush=True)
    onbellekleri_kaydet(rk)


def main():
    a = argumanlar()
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    out = calisma_ac(a.ad, a.tohum, a, a.klasor or None)
    dunya = Path(a.dunya)
    ekilmis = json.loads((dunya / "ozet.json").read_text())["tur"] == "ekilmis"
    kisiler = kisileri_sec(dunya, a.limit, a.parca)
    ilanlar = jsonl_oku(dunya / "ilanlar_sentetik.jsonl")
    if ekilmis and (a.limit or a.parca):
        secili = {k["id"] for k in kisiler}
        ilanlar = [il for il in ilanlar if il["dogru"].get("ekilen_kisi") in secili]

    rk = modelleri_kur(a.hizli)
    t0 = time.time()
    df_sent = ilan_becerileri(rk, ilanlar, a.hizli)
    print(f"İlan becerileri: {len(df_sent)} ilan, {time.time() - t0:.0f} sn", flush=True)
    df_sent.to_pickle(out / "ilanlar_hazir.pkl")

    ayr = {k["id"]: ayristir(html_yaz(k)) for k in kisiler}
    jsonl_yaz(out / "ayristirma.jsonl", [{"id": i, **r} for i, r in ayr.items()])
    if a.cv_alani == "cv_ayristirilmis":
        metinler = {i: r["metin"] for i, r in ayr.items()}
    else:
        metinler = {k["id"]: k["cv_tam"] for k in kisiler}

    kume = IlanKumesi(rk, ilanlar, df_sent, ekilmis)
    if not ekilmis:
        ilan_tarafi_yaz(out / "ilan_tarafi.pkl", kume.ortak)
    if a.on_hesap and not a.hizli:
        nli_on_hesap(rk, kume.beceriler(), metinler.values())
    ara = out / f"{a.ad}{'_' + a.parca.replace('/', 'of') if a.parca else ''}_ara.pkl"
    kisileri_hesapla(rk, kume, kisiler, metinler, {i: r["hata"] for i, r in ayr.items()}, ara, a)
    print(f"Bitti -> {ara}")


if __name__ == "__main__":
    main()
