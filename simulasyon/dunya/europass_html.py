"""Writes a synthetic person as static HTML resembling a Europass e-Portfolio page and reads it with the production
parser.

WARNING (2026-12-12): the real Europass DOM is not available. The structure here is the default one that
cv_parser.py expects: section headings <h2>, content as sibling <h4>/<p> on the same level, skills <ul><li>. Once a
real page capture is available (with personal data masked), this template should follow it; until then the
"section loss" result of module A depends on this assumption.

The parser runs with `SahteSurucu` instead of Selenium: an object that returns the HTML is put into
EuropassCVParser.driver (production code unchanged). `selenium_ile_ayristir` does the same with a real Chrome over
file:// (to check on a small sample that both paths give the same text).
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM.parent))
sys.path.insert(0, str(SIM / "dunya"))
import sablonlar_metin as SM  # noqa: E402


def html_yaz(kisi: dict) -> str:
    b = kisi["basliklar"]
    parca = ["<!DOCTYPE html><html><head><meta charset='utf-8'><title>Europass e-Portfolio</title></head><body>",
             f"<h1>{html.escape(kisi['id'])}</h1>"]
    for bolum in SM.BOLUM_SIRASI:
        og = [o for o in kisi["ogeler"] if o["bolum"] == bolum]
        if not og:
            continue
        parca.append(f"<h2>{html.escape(b[bolum])}</h2>")
        li = [o for o in og if o["etiket"] == "li"]
        for o in og:
            if o["etiket"] != "li":
                parca.append(f"<{o['etiket']}>{html.escape(o['metin'])}</{o['etiket']}>")
        if li:
            parca.append("<ul>" + "".join(f"<li>{html.escape(o['metin'])}</li>" for o in li) + "</ul>")
    parca.append("</body></html>")
    return "\n".join(parca)


class SahteSurucu:
    """The smallest subset of the WebDriver methods that EuropassCVParser uses."""

    def __init__(self, sayfa: str):
        from bs4 import BeautifulSoup
        self.page_source = sayfa
        self._soup = BeautifulSoup(sayfa, "html.parser")
        self.title = "Europass e-Portfolio"

    def get(self, url):
        pass

    def find_element(self, by, deger):
        from selenium.common.exceptions import NoSuchElementException
        # the only XPath used: //h2[contains(text(), 'Skills')]
        if "h2" in deger and "Skills" in deger:
            for h in self._soup.find_all("h2"):
                if "Skills" in h.get_text():
                    return h
        raise NoSuchElementException(deger)

    def find_elements(self, by, deger):
        class _E:
            def __init__(self, t):
                self.text = t
        return [_E(h.get_text()) for h in self._soup.find_all("h2")] if deger == "h2" else []

    def quit(self):
        pass


def ayristir(sayfa: str) -> dict:
    """Reads with the production parser. {"metin", "beceriler", "hata", "bilgi"}"""
    from src.data_collection.cv_parser import EuropassCVParser, EuropassHeadingLanguageError
    cfg = {"data_sources": {"europass_cv": {"url": "https://europa.eu/europass/sentetik"}},
           "scraping": {"selenium": {"wait_timeout": 0, "implicit_wait": 0}}}
    p = EuropassCVParser(cfg)
    p.driver = SahteSurucu(sayfa)
    try:
        metin, bec = p.parse_cv()
        return {"metin": metin, "beceriler": bec, "hata": None, "bilgi": dict(EuropassCVParser.last_info)}
    except EuropassHeadingLanguageError as e:
        return {"metin": "", "beceriler": [], "hata": "EuropassHeadingLanguageError", "bilgi": {"h2": e.heading_count}}


def selenium_ile_ayristir(html_yolu: Path) -> dict:
    """Real Chrome (headless) over file://; no network needed, but chromedriver must be installed."""
    from src.data_collection.cv_parser import EuropassCVParser, EuropassHeadingLanguageError
    cfg = {"data_sources": {"europass_cv": {"url": Path(html_yolu).resolve().as_uri()}},
           "scraping": {"selenium": {"wait_timeout": 2, "implicit_wait": 0, "headless": True}}}
    try:
        metin, bec = EuropassCVParser(cfg).parse_cv()
        return {"metin": metin, "beceriler": bec, "hata": None}
    except EuropassHeadingLanguageError:
        return {"metin": "", "beceriler": [], "hata": "EuropassHeadingLanguageError"}
