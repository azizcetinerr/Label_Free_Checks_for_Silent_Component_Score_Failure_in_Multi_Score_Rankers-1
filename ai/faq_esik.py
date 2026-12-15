"""Eşik ayarı: faq_test.yaml'daki sorular için skorları yazdırır, doğruluğu ölçer, eşik önerir.

Local-Ai/v2/tools/esik.py'deki yöntemin (sabit test soruları → skorlar → eşik seçimi) bağımsız uyarlaması.
Kullanım:
  python faq_esik.py                 # mevcut eşikle rapor
  python faq_esik.py --esik 0.30     # başka bir eşiği dene
"""
import argparse

import yaml

from sss_motoru import SSSMotoru

ap = argparse.ArgumentParser()
ap.add_argument("--faq", default="faq.yaml")
ap.add_argument("--test", default="faq_test.yaml")
ap.add_argument("--esik", type=float)
ap.add_argument("--fark", type=float)
a = ap.parse_args()

faq = yaml.safe_load(open(a.faq, encoding="utf-8"))
test = yaml.safe_load(open(a.test, encoding="utf-8"))
m = SSSMotoru(faq)
if a.esik is not None:
    m.esik = a.esik
if a.fark is not None:
    m.fark = a.fark
print(f"eşik={m.esik}  fark={m.fark}  madde={len(faq)}  varyant={len(m.madde)}\n")

ici_skor, disi_skor, hata = [], [], 0

print("KAPSAM İÇİ")
for beklenen, soru in test["kapsam_ici"]:
    r = m.cevapla(soru)
    ok = r["sonuc"] == "eslesti" and r["id"] == beklenen
    hata += not ok
    if r["id"] == beklenen and r["skor"] is not None:
        ici_skor.append(r["skor"])
    print(f"  {'✓' if ok else '✗'} {r['dil']} skor={r['skor']:.3f} fark={r['fark']:.3f} {r['id']:15s} ← {soru}")

print("\nKAPSAM DIŞI (eslesmedi olmalı)")
for soru in test["kapsam_disi"]:
    r = m.cevapla(soru)
    ok = r["sonuc"] == "eslesmedi"
    hata += not ok
    disi_skor.append(r["skor"] or 0.0)
    print(f"  {'✓' if ok else '✗'} {r['dil']} skor={r['skor']:.3f} en yakın={r['id']:15s} ← {soru}")

print("\nBEKÇİ (kapsam_disi olmalı)")
for soru in test.get("bekci", []):
    r = m.cevapla(soru)
    ok = r["sonuc"] == "kapsam_disi"
    hata += not ok
    print(f"  {'✓' if ok else '✗'} {r['dil']} ← {soru}")

n = len(test["kapsam_ici"]) + len(test["kapsam_disi"]) + len(test.get("bekci", []))
print(f"\nSONUÇ: {n - hata}/{n} doğru")
if ici_skor and disi_skor:
    alt, ust = min(ici_skor), max(disi_skor)
    print(f"kapsam içi en düşük skor: {alt:.3f} | kapsam dışı en yüksek skor: {ust:.3f}")
    if alt > ust:
        print(f"önerilen eşik (ortası): {(alt + ust) / 2:.2f}")
    else:
        print("UYARI: iki grup çakışıyor → varyant/sözlük/durak listesi eklemeden eşikle çözülmez")
