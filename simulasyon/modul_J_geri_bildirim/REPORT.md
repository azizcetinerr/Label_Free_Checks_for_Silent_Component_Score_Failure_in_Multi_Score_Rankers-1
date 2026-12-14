<!-- Şablondan üretilir (sablonlar/); sayılar rapor_sayilari.py, doğrulama: python simulasyon/dogrula.py -->
# Modül J — Geri bildirimli B sıralayıcısı (simüle edilmiş kullanıcı modeli altında)

**Hipotezler.** H-J1 (son 10 günde B'nin faydası A'dan yüksek): *iki yarıda da aynı yön* — A yarısı A 0,174,
B 0,222; B yarısı A 0,164, B 0,218 (GA hesaplanmadı; tohum başına tek simülasyon).
H-J2 (B'nin görünürlük Gini'si A'dan yüksek): *şablona bağlı* — A yarısı 0,913 → 0,936, B yarısı
0,907 → 0,908.

**Sayılar.** Tüm günler: A 0,171, B 0,212; memnuniyet 2,76 → 2,86. Gürültü (%20
rastgele oy) 0,200, spam 0,215, düğme (w = 1) 0,204. Güç: memnuniyet puanında kol başına 100
katılımcıyla %9, 300'le %16; ilk-10 faydasında 100'le %50.

**Dosyalar.** `ozet.csv`, `gunluk.csv`, `kullanici_oturum.csv`, `guc_analizi.csv`, `simule.py`.
