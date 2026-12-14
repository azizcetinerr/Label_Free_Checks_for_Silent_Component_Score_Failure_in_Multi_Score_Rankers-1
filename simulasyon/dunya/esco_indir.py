"""Downloads the ESCO skill concepts for the queries of konular.py from the ESCO API and freezes them.

Output: simulasyon/dunya/esco_alt_kume.jsonl (one line per concept) + esco_alt_kume.meta.json.
Run once; every later generation reads this file (no network). No model of the ranker is used: the concept choice
comes from ESCO's own search ranking.

    python simulasyon/dunya/esco_indir.py            # leaves an existing file untouched
    python simulasyon/dunya/esco_indir.py --yeniden
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
from konular import GENEL_SORGULAR, KONULAR  # noqa: E402

API = "https://ec.europa.eu/esco/api"
DILLER = ("en", "es", "de", "fr", "it", "pt")
CIKTI = BURASI / "esco_alt_kume.jsonl"


def _get(yol: str, **q) -> dict:
    url = f"{API}/{yol}?" + urllib.parse.urlencode(q)
    for deneme in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-script"}),
                                        timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            if deneme == 3:
                raise
            time.sleep(2 * (deneme + 1))
    return {}


def kavram(uri: str) -> dict:
    d = _get("resource/skill", uri=uri, language="en")
    lk = d.get("_links", {})
    ust = lk.get("broaderSkill", []) + lk.get("broaderHierarchyConcept", [])
    alt = lk.get("narrowerSkill", [])
    return {
        "uri": uri,
        "etiket": {l: (d.get("preferredLabel") or {}).get(l) for l in DILLER},
        "alt_etiketler": {l: (d.get("alternativeLabel") or {}).get(l, []) for l in DILLER},
        "aciklama": ((d.get("description") or {}).get("en") or {}).get("literal", ""),
        "ust": [{"uri": x["uri"], "etiket": x.get("title")} for x in ust],
        "alt": [{"uri": x["uri"], "etiket": x.get("title")} for x in alt[:5]],
        "tur": [x.get("title") for x in lk.get("hasSkillType", [])],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yeniden", action="store_true")
    a = ap.parse_args()
    if CIKTI.exists() and not a.yeniden:
        print(f"{CIKTI} zaten var; --yeniden ile yeniden indirilir.")
        return
    isler = [(k, s) for k, v in KONULAR.items() for s in v["sorgular"]] + [("genel", s) for s in GENEL_SORGULAR]
    gorulen, satirlar = set(), []
    for konu, sorgu in isler:
        r = _get("search", text=sorgu, type="skill", language="en", limit=10)
        adaylar = [x for x in r.get("_embedded", {}).get("results", []) if x["uri"] not in gorulen]
        if not adaylar:
            print(f"  ! sonuç yok: {konu} / {sorgu}")
            continue
        tam = [x for x in adaylar if x["title"].lower() == sorgu.lower()]
        x = tam[0] if tam else adaylar[0]
        if not tam:
            print(f"  ? birebir etiket yok, ilk sonuç alındı: {konu} / {sorgu} -> {x['title']}")
        k = kavram(x["uri"])
        k.update({"konu": konu, "sorgu": sorgu, "birebir": bool(tam),
                  "arama_sirasi": r["_embedded"]["results"].index(x)})
        gorulen.add(x["uri"])
        satirlar.append(k)
        print(f"  {konu:7s} {sorgu:42s} -> {k['etiket']['en']}  (ust {len(k['ust'])}, alt {len(k['alt'])})")
        time.sleep(0.2)
    with open(CIKTI, "w", encoding="utf-8") as f:
        for s in satirlar:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    meta = {"kaynak": API, "indirme_tarihi": dt.datetime.now().isoformat(timespec="seconds"),
            "not": "ESCO API'nin o günkü varsayılan sürümü (API sürüm bilgisi döndürmüyor); dosya sabitlendi.",
            "kavram_sayisi": len(satirlar), "diller": DILLER}
    (BURASI / "esco_alt_kume.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    print(f"{len(satirlar)} kavram -> {CIKTI}")


if __name__ == "__main__":
    main()
