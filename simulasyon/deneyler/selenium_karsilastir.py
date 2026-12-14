"""Module A check (pre-registration §5 A): do the stub driver and a real Chrome (headless, file://) give the same text?

20 persons of the saf_t1_A world, stratified by CV language (seed 2026). Each person's HTML is written under
calismalar/2026-12-13_selenium/ and read in two ways: `europass_html.ayristir` (SahteSurucu) and
`europass_html.selenium_ile_ayristir` (the production EuropassCVParser with its own _setup_driver: chromedriver via
webdriver_manager). No network is needed (file://); chromedriver is downloaded once.

Output: modul_A_ayristirici/selenium_karsilastirma.csv (per person: same text / skill list / error type, and the
first differing line if the text differs).

    python simulasyon/deneyler/selenium_karsilastir.py
"""
from __future__ import annotations

import logging
import random
import sys
import time
from pathlib import Path

import pandas as pd

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "dunya"))
from analiz_ortak import kisiler, tablo_yaz  # noqa: E402
from europass_html import ayristir, html_yaz, selenium_ile_ayristir  # noqa: E402
from ortak import CALISMALAR, calisma_ac  # noqa: E402

TABAKA = {"en": 5, "karisik_baslik": 4, "tr_icerik": 3, "tr_tam": 3, "de": 3, "es": 2}


def main():
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    yol = calisma_ac("selenium", 2026, None, str(CALISMALAR / "2026-12-13_selenium"))
    rnd = random.Random(2026)
    ks = kisiler("saf_t1_A")
    secim = [k for dil, n in TABAKA.items() for k in rnd.sample([x for x in ks if x["cv_dil"] == dil], n)]
    sat = []
    for k in secim:
        sayfa = html_yaz(k)
        dosya = yol / (k["id"].replace(" ", "_") + ".html")
        dosya.write_text(sayfa, encoding="utf-8")
        a = ayristir(sayfa)
        t0 = time.time()
        b = selenium_ile_ayristir(dosya)
        la, lb = a["metin"].splitlines(), b["metin"].splitlines()
        ilk = next((i for i, (x, y) in enumerate(zip(la, lb)) if x != y), None if len(la) == len(lb) else min(len(la), len(lb)))
        sat.append({"kisi": k["id"], "cv_dil": k["cv_dil"], "metin_ayni": a["metin"] == b["metin"],
                    "beceri_ayni": a["beceriler"] == b["beceriler"], "hata_ayni": a["hata"] == b["hata"],
                    "hata_sahte": a["hata"], "hata_chrome": b["hata"], "satir_sahte": len(la), "satir_chrome": len(lb),
                    "ilk_farkli_satir": ilk, "sure_sn": round(time.time() - t0, 1)})
        print(sat[-1], flush=True)
    d = pd.DataFrame(sat)
    tablo_yaz(d, SIM / "modul_A_ayristirici" / "selenium_karsilastirma.csv")
    print(f"metin aynı {d['metin_ayni'].sum()}/{len(d)}, beceri aynı {d['beceri_ayni'].sum()}/{len(d)}, "
          f"hata aynı {d['hata_ayni'].sum()}/{len(d)}")


if __name__ == "__main__":
    main()
