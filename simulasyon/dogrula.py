"""Recomputes every number of the reports from its source file and compares it with the report.

    python simulasyon/dogrula.py            # verify (exit code 0 = all passed)
    python simulasyon/dogrula.py --yaz      # (re)write the reports from the templates, then verify
Checks:
  1) Every registered key has its source file and its value is a finite number.
  2) Every {{key}} in the templates is registered; reports = template + recomputed values (exactly).
  3) Bare numbers outside placeholders in the templates are on the allow list (years, constants, section numbers).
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaz", action="store_true")
    a = ap.parse_args()
    hatalar = []
    try:
        d = hesapla(SAYILAR)
    except Exception as e:  # missing source etc.
        print("HESAP HATASI:", type(e).__name__, e)
        return 1
    for k, (v, _) in d.items():
        if not isinstance(v, (int, float)) or (isinstance(v, float) and not math.isfinite(v)):
            hatalar.append(f"{k}: sonlu sayı değil ({v!r})")
    kullanilan = set()
    for ad, hedef in HEDEF.items():
        sab = SABLON / ad
        if not sab.exists():
            hatalar.append(f"şablon yok: {sab}")
            continue
        metin = sab.read_text()
        kullanilan |= set(YER.findall(metin))
        beklenen = isle(metin, d, tex=hedef.suffix == ".tex")
        if a.yaz:
            hedef.write_text(beklenen)
        if not hedef.exists() or hedef.read_text() != beklenen:
            hatalar.append(f"{hedef.name}: rapor, kaynaklardan yeniden hesaplanan sürümle aynı değil")
        ciplak = []
        for i, satir in enumerate(YER.sub("", metin).splitlines(), 1):
            if satir.lstrip().startswith(("%", "<!--")):
                continue
            for m in SAYI.findall(satir):
                if m.replace(",", ".") not in IZINLI_SAYILAR and m not in IZINLI_SAYILAR:
                    ciplak.append(f"{ad}:{i}: {m}")
        hatalar += [f"yer tutucusuz sayı: {c}" for c in ciplak]
    kayitsiz_kullanilmayan = set(SAYILAR) - kullanilan
    print(f"{len(d)} sayı yeniden hesaplandı; şablonlarda {len(kullanilan)} anahtar kullanılıyor; "
          f"kullanılmayan {len(kayitsiz_kullanilmayan)}")
    if hatalar:
        print("BAŞARISIZ:")
        for h in hatalar:
            print("  -", h)
        return 1
    print("HEPSİ GEÇTİ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
