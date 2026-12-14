"""Sentetik CV üreteci (kural/şablon tabanlı, tohumlu = tekrarlanabilir).

Her CV için kontrollü değişkenler:
    alan    : ana ilgi alanı (ground truth)  -> personalar.ALANLAR anahtarları + "none" (kontrol)
    dil     : en / tr
    gurultu : becerilerin ne kadarı BAŞKA bir alandan geliyor (0.0, 0.25, 0.5)
    yogunluk: ana alandan kaç beceri + kaç deneyim cümlesi (az / orta / cok)

Çıktı:
    cikti/cvler.jsonl          her satır bir CV (metin + etiketler)
    cikti/cv_metinleri/*.txt   aynı metinler, gözle kontrol için

Kullanım:
    python sentetik-veri/uret.py                       # varsayılan: alan x dil x gürültü x 3 tekrar
    python sentetik-veri/uret.py --tekrar 5 --tohum 7
    python sentetik-veri/uret.py --havuz A,B --tohumlar 1,2,3,4,5 --cikti sentetik-veri/cikti_capraz
        # çapraz tasarım: her havuz x tohum için aynı 132 hücrelik tasarım; tek dosya cvler.jsonl
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
from pathlib import Path

from personalar import ALANLAR, BOLUM_EN, BOLUM_TR, GENEL_EN, GENEL_TR, KONTROL
from personalar_genis import HAVUZLAR

BURASI = Path(__file__).resolve().parent

YOGUNLUK = {"az": (3, 1), "orta": (5, 2), "cok": (8, 3)}   # (alan becerisi, deneyim cümlesi)


def cv_uret(rnd: random.Random, alan: str, dil: str, gurultu: float, yogunluk: str, havuz: dict = ALANLAR) -> dict:
    n_beceri, n_deneyim = YOGUNLUK[yogunluk]
    b_key, d_key = f"beceri_{dil}", f"deneyim_{dil}"
    genel = GENEL_EN if dil == "en" else GENEL_TR
    bolum = BOLUM_EN if dil == "en" else BOLUM_TR

    if alan == KONTROL:
        cekirdek, deneyim, diger_alan = [], [], None
        beceriler = rnd.sample(genel, 6)
    else:
        # 1) ana alan becerileri, 2) gürültü oranında başka bir alandan beceri, 3) genel beceriler
        n_gurultu = round(n_beceri * gurultu)
        cekirdek = rnd.sample(havuz[alan][b_key], n_beceri - n_gurultu)
        diger_alan = rnd.choice([a for a in havuz if a != alan])
        gurultu_b = rnd.sample(havuz[diger_alan][b_key], n_gurultu)
        beceriler = cekirdek + gurultu_b + rnd.sample(genel, rnd.randint(2, 4))
        rnd.shuffle(beceriler)
        deneyim = rnd.sample(havuz[alan][d_key], n_deneyim)
        if n_gurultu:   # gürültülü profilde diğer alandan da bir deneyim
            deneyim.append(rnd.choice(havuz[diger_alan][d_key]))
            rnd.shuffle(deneyim)

    # Europass sayfasından çekilen düz metne benzer: kısa satırlar (beceri) + uzun satırlar (paragraf).
    # v3 sıralayıcı 20 karakterden uzun satırları "paragraf" sayıp NLI kanıtında kullanır.
    egitim = (f"Bachelor's degree in {rnd.choice(bolum)}, 2022 - present" if dil == "en"
              else f"{rnd.choice(bolum)} lisans öğrencisi, 2022 - devam ediyor")
    metin = "\n".join(beceriler + [""] + deneyim + ["", egitim])

    return {"alan": alan, "dil": dil, "gurultu": gurultu, "yogunluk": yogunluk,
            "gurultu_alani": diger_alan, "cekirdek_beceriler": cekirdek,
            "tum_beceriler": beceriler, "cv_text": metin}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tekrar", type=int, default=3, help="her hücre (alan x dil x gürültü) için kaç CV")
    ap.add_argument("--tohum", type=int, default=42)
    ap.add_argument("--tohumlar", default="", help="virgüllü tohum listesi, ör. 1,2,3 (verilirse --tohum yok sayılır)")
    ap.add_argument("--havuz", default="v1", help="virgüllü: v1 (ilk havuz), genis, A, B")
    ap.add_argument("--cikti", default=str(BURASI / "cikti"))
    a = ap.parse_args()

    tohumlar = [int(x) for x in a.tohumlar.split(",") if x.strip()] or [a.tohum]
    havuzlar = [h.strip() for h in a.havuz.split(",") if h.strip()]
    out = Path(a.cikti)
    (out / "cv_metinleri").mkdir(parents=True, exist_ok=True)
    cok = len(tohumlar) > 1 or havuzlar != ["v1"]

    kayitlar = []
    for hv in havuzlar:
        havuz = HAVUZLAR[hv]
        alanlar = list(havuz) + [KONTROL]
        for tohum in tohumlar:
            rnd = random.Random(f"{hv}-{tohum}") if cok else random.Random(tohum)
            for alan, dil, gurultu in itertools.product(alanlar, ["en", "tr"], [0.0, 0.25, 0.5]):
                if alan == KONTROL and gurultu > 0:
                    continue                     # kontrolde gürültü anlamsız
                for t in range(a.tekrar):
                    yog = rnd.choice(list(YOGUNLUK))
                    cv = cv_uret(rnd, alan, dil, gurultu, yog, havuz)
                    cv["id"] = f"{alan}_{dil}_g{int(gurultu * 100):02d}_{t}"
                    if cok:
                        cv["id"] = f"{hv}_t{tohum}_" + cv["id"]
                        cv.update({"havuz": hv, "tohum": tohum, "tekrar": t})
                    kayitlar.append(cv)
                    (out / "cv_metinleri" / f"{cv['id']}.txt").write_text(cv["cv_text"], encoding="utf-8")

    with open(out / "cvler.jsonl", "w", encoding="utf-8") as f:
        for cv in kayitlar:
            f.write(json.dumps(cv, ensure_ascii=False) + "\n")
    print(f"{len(kayitlar)} sentetik CV yazıldı -> {out / 'cvler.jsonl'} (havuz={havuzlar}, tohum={tohumlar})")


if __name__ == "__main__":
    main()
