"""Computes and stores the ranker components for every person of a world (the only place where models run).

    python simulasyon/cekirdek/kos.py --dunya simulasyon/dunya/cikti/saf_t1_A --ad saf_t1_A --tohum 1 [--hizli]
           [--cv-alani cv_ayristirilmis|cv_tam] [--parca 0/2] [--limit 20] [--on-hesap]

Flow: listing skills are extracted with the production extractor -> HTML is generated and read with the production
parser -> CV skills via rk.cv_skills() -> components M, E (and L if there is a letter) -> appended to the per-person
intermediate file. In the seeded world each person's listing set = the real snapshot (904) + their own seeded listings.
An interrupted run resumes with the same command (<ad>_ara.pkl). Outputs: simulasyon/calismalar/<date>_<ad>/.
"""
from __future__ import annotations

import argparse
import json
import logging
import pickle
import sys
import time
from pathlib import Path

import pandas as pd

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "dunya"))
from cekirdek.kur import ilan_becerileri, onbellekleri_kaydet, siralayici_kur  # noqa: E402
from cekirdek.siralayici import IlanTarafi, bilesenler  # noqa: E402
from europass_html import ayristir, html_yaz  # noqa: E402
from ortak import KOK, calisma_ac, jsonl_oku, jsonl_yaz  # noqa: E402
from uret_dunya import Evren  # noqa: E402

GERCEK_ILANLAR = KOK / "IP1_output_listings_with_skills.pkl"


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


def main():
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
    a = ap.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    out = calisma_ac(a.ad, a.tohum, a, a.klasor or None)
    dunya = Path(a.dunya)
    ozet = json.loads((dunya / "ozet.json").read_text())
    kisiler = jsonl_oku(dunya / "kisiler.jsonl")
    ilanlar = jsonl_oku(dunya / "ilanlar_sentetik.jsonl")
    if a.limit:
        kisiler = kisiler[: a.limit]
    if a.parca:
        i, n = map(int, a.parca.split("/"))
        kisiler = kisiler[i::n]
    evren = Evren()
    etiketler = [evren.etiket(u, d) for u in evren.k for d in ("en", "es", "de", "fr", "tr")]
    t0 = time.time()
    rk = siralayici_kur(a.hizli, etiketler)
    print(f"Modeller: {time.time() - t0:.0f} sn ({'SAHTE' if a.hizli else 'gerçek'})", flush=True)

    # 1) listing skills (production extractor)
    t0 = time.time()
    if ozet["tur"] == "ekilmis" and (a.limit or a.parca):   # only the seeded listings of the selected persons
        sec = {k["id"] for k in kisiler}
        ilanlar = [il for il in ilanlar if il["dogru"].get("ekilen_kisi") in sec]
    df_sent = ilan_becerileri(rk, ilanlar, a.hizli)
    print(f"İlan becerileri: {len(df_sent)} ilan, {time.time() - t0:.0f} sn", flush=True)
    df_sent.to_pickle(out / "ilanlar_hazir.pkl")

    # 2) parsing (production parser, stub driver)
    ayr = {}
    for k in kisiler:
        r = ayristir(html_yaz(k))
        ayr[k["id"]] = r
    jsonl_yaz(out / "ayristirma.jsonl", [{"id": i, **r} for i, r in ayr.items()])

    ekilmis = ozet["tur"] == "ekilmis"
    if ekilmis:
        gercek = gercek_ilanlar()
        it_ortak = None
    else:
        it_ortak = IlanTarafi(rk, df_sent)
        with open(out / "ilan_tarafi.pkl", "wb") as f:
            pickle.dump({"link": it_ortak.df["link"].tolist(), "ids": it_ortak.ids, "lists": it_ortak.lists,
                         "uniq": it_ortak.uniq, "idf": it_ortak.idf, "D": it_ortak.D, "lang": it_ortak.lang}, f)

    def cv_metni(k):
        return ayr[k["id"]]["metin"] if a.cv_alani == "cv_ayristirilmis" else k["cv_tam"]

    if a.on_hesap and not a.hizli:
        uniq = it_ortak.uniq if it_ortak else sorted({s for l in IlanTarafi(rk, pd.concat([gercek, df_sent])).lists for s in l})
        hip = [rk.cfg["nli_hypothesis"].format(skill=s) for s in uniq]
        prem = sorted({ln.strip() for k in kisiler for ln in cv_metni(k).splitlines()
                       if len(ln.strip()) > rk.cfg["min_paragraph_chars"]})
        print(f"NLI ön hesap: {len(prem)} satır x {len(hip)} beceri = {len(prem) * len(hip)} çift", flush=True)
        rk.nli.on_hesapla(prem, hip)

    ara = out / f"{a.ad}{'_' + a.parca.replace('/', 'of') if a.parca else ''}_ara.pkl"
    bitti = ara_oku(ara)
    print(f"Ara kayıtta {len(bitti)} kişi; kalan {len([k for k in kisiler if k['id'] not in bitti])}", flush=True)
    for n, k in enumerate(kisiler, 1):
        if k["id"] in bitti:
            continue
        t = time.time()
        metin = cv_metni(k)
        if ekilmis:
            kendi = df_sent[df_sent["link"].isin([il["link"] for il in ilanlar if il["dogru"].get("ekilen_kisi") == k["id"]])]
            it = IlanTarafi(rk, pd.concat([gercek, kendi], ignore_index=True))
        else:
            it = it_ortak
        cvb = rk.cv_skills(metin) if metin else []
        mektup = "" if a.mektupsuz else k["mektup"]["metin"]
        b = bilesenler(it, metin, cvb, mektup)
        kayit = {"id": k["id"], "hata": ayr[k["id"]]["hata"], "cv_alani": a.cv_alani, "sure_sn": time.time() - t,
                 **{x: b[x] for x in ("m_u", "e_u", "L", "best_sim", "evidence", "cv_skills", "paragraflar", "en_iyi_satir")}}
        if ekilmis:
            kayit.update(link=it.df["link"].tolist(), ids=it.ids, uniq=it.uniq, lists=it.lists, D=it.D)
        with open(ara, "ab") as f:
            pickle.dump(kayit, f)
        if n % 10 == 0 or n == len(kisiler):
            onbellekleri_kaydet(rk)
            print(f"[{n}/{len(kisiler)}] {k['id']} {k['cv_dil']}: {len(cvb)} CV becerisi, {time.time() - t:.1f} sn", flush=True)
    onbellekleri_kaydet(rk)
    print(f"Bitti -> {ara}")


if __name__ == "__main__":
    main()
