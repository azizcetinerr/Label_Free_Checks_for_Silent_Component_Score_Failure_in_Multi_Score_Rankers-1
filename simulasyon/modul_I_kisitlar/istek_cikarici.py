"""Simple rule-based extractor of the hosts' requirements from listing text (no model).

Extracted: age range, language + CEFR level, driving licence. The rules were written for EN/FR/ES/DE patterns.
WARNING: its accuracy on the synthetic listings is optimistic (the rules were written knowing those patterns); the
accuracy on real listings can only be given on a manually validated subset (ANALIZ_PLANI §5 I).
"""
from __future__ import annotations

import re

DIL = {"english": "en", "anglais": "en", "inglés": "en", "ingles": "en", "englisch": "en",
       "spanish": "es", "español": "es", "espagnol": "es", "spanisch": "es",
       "german": "de", "deutsch": "de", "allemand": "de", "alemán": "de",
       "french": "fr", "français": "fr", "francés": "fr", "französisch": "fr",
       "italian": "it", "italiano": "it", "italien": "it", "italienisch": "it",
       "portuguese": "pt", "romanian": "ro", "polish": "pl", "bulgarian": "bg", "greek": "el", "turkish": "tr",
       "lithuanian": "lt", "croatian": "hr", "czech": "cs", "hungarian": "hu", "slovenian": "sl", "finnish": "fi",
       "dutch": "nl", "swedish": "sv", "danish": "da", "estonian": "et", "latvian": "lv", "slovak": "sk"}
CEFR = r"\b([ABC][12])\b"
_DIL_RE = "|".join(sorted(map(re.escape, DIL), key=len, reverse=True))

YAS_ARALIK = [r"aged\s+(\d{2})\s*(?:to|-|–)\s*(\d{2})", r"between\s+(\d{2})\s+and\s+(\d{2})\s+years",
              r"(\d{2})\s*(?:-|–|to)\s*(\d{2})\s+years", r"de\s+(\d{2})\s+à\s+(\d{2})\s+ans", r"entre\s+(\d{2})\s+et\s+(\d{2})\s+ans",
              r"de\s+(\d{2})\s+a\s+(\d{2})\s+años", r"entre\s+(\d{2})\s+y\s+(\d{2})\s+años",
              r"von\s+(\d{2})\s+bis\s+(\d{2})\s+jahren", r"zwischen\s+(\d{2})\s+und\s+(\d{2})\s+jahren"]
YAS_ALT = [r"at\s+least\s+(\d{2})\s+years", r"minimum\s+age[:\s]+(\d{2})", r"âge\s+minimum\s*:\s*(\d{2})",
           r"(\d{2})\s+ans\s+minimum", r"edad\s+mínima\s*:\s*(\d{2})", r"mínimo\s+(\d{2})\s+años",
           r"mindestalter\s*:\s*(\d{2})", r"ab\s+(\d{2})\s+jahren", r"(\d{2})\+"]
EHLIYET = r"driving\s+licen[cs]e|driver'?s\s+licen[cs]e|permis(\s+de\s+conduire|\s+b\b)|carn[eé]\s+(de\s+conducir|b\b)|führerschein"


def cikar(metin: str) -> dict:
    t = metin.lower()
    out = {"yas_araligi": None, "dil_istekleri": {}, "ehliyet_gerekli": bool(re.search(EHLIYET, t))}
    for p in YAS_ARALIK:
        m = re.search(p, t)
        if m and 14 <= int(m.group(1)) < int(m.group(2)) <= 40:
            out["yas_araligi"] = [int(m.group(1)), int(m.group(2))]
            break
    if out["yas_araligi"] is None:
        for p in YAS_ALT:
            m = re.search(p, t)
            if m and 14 <= int(m.group(1)) <= 40:
                out["yas_araligi"] = [int(m.group(1)), None]
                break
    for cumle in re.split(r"(?<=[.!?\n])\s*", metin):
        c = cumle.lower()
        diller = re.findall(_DIL_RE, c)
        duzey = re.findall(CEFR, cumle)
        if diller and duzey:
            for d in dict.fromkeys(diller):
                out["dil_istekleri"].setdefault(DIL[d], duzey[0])
    return out
