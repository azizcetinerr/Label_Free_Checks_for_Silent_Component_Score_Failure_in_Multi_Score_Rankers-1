"""Recomputes every number of the reports from its source file and compares it with the report.

    python simulasyon/dogrula.py          # verify
    python simulasyon/dogrula.py --yaz    # rewrite the reports from the templates, then verify
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

SIM = Path(__file__).resolve().parent
sys.path.insert(0, str(SIM))
from rapor_motoru import HEDEF, SABLON, YER, hesapla, isle  # noqa: E402
from rapor_sayilari import IZINLI_SAYILAR, SAYILAR  # noqa: E402

SAYI = re.compile(r"(?<![\w{.\-])-?\d+(?:[.,]\d+)?(?![\w}])")


def sonlu_mu(v) -> bool:
    return isinstance(v, (int, float)) and math.isfinite(v)


def ciplak_sayilar(ad, metin):
    for i, satir in enumerate(YER.sub("", metin).splitlines(), 1):
        if satir.lstrip().startswith(("%", "<!--")):
            continue
        for m in SAYI.findall(satir):
            if not {m, m.replace(",", ".")} & IZINLI_SAYILAR:
                yield f"yer tutucusuz sayı: {ad}:{i}: {m}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaz", action="store_true")
    a = ap.parse_args()
    try:
        d = hesapla(SAYILAR)
    except Exception as e:
        print("HESAP HATASI:", type(e).__name__, e)
        return 1
    hatalar = [f"{k}: sonlu sayı değil ({v!r})" for k, (v, _) in d.items() if not sonlu_mu(v)]
    kullanilan = set()
    for ad, hedef in HEDEF.items():
        metin = (SABLON / ad).read_text()
        kullanilan |= set(YER.findall(metin))
        beklenen = isle(metin, d, tex=hedef.suffix == ".tex")
        if a.yaz:
            hedef.write_text(beklenen)
        if not hedef.exists() or hedef.read_text() != beklenen:
            hatalar.append(f"{hedef.name}: rapor, kaynaklardan yeniden hesaplanan sürümle aynı değil")
        hatalar += ciplak_sayilar(ad, metin)
    print(f"{len(d)} sayı yeniden hesaplandı; şablonlarda {len(kullanilan)} anahtar kullanılıyor; "
          f"kullanılmayan {len(set(SAYILAR) - kullanilan)}")
    if hatalar:
        print("BAŞARISIZ:", *hatalar, sep="\n  - ")
        return 1
    print("HEPSİ GEÇTİ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
