<!-- Şablondan üretilir (sablonlar/); sayılar rapor_sayilari.py, doğrulama: python simulasyon/dogrula.py -->
# Modül M — Sağlamlık ve değişmezlik

**Karşı-olgusal (aynı gizli kişi).** CV dili: EN 0,307, DE 0,178, ES 0,130, TR içerik 0,089,
tam TR 0,085; TR içerikli kopyanın ilk 10'u EN kopyayla 0,04 Jaccard. Aynı gizli profil, farklı CV
yazımı: 0,47 (ilgisiz değişiklik testi değil; Sapmalar 2026-12-13). Ad, yaş, uyruk, fotoğraf, hobi
satırları ayrıştırıcıya ulaşmıyor → web yolunda tanım gereği etkisiz (H-M1'in bu kısmı; `cv_tam` kolu yapılmadı).

**Biçim (ilk-10 Jaccard, orijinale göre).** küçük harf 0,69, BÜYÜK 0,24, satır sırası
0,84, birleştirme 0,37, yazım %1 0,65, %5 0,38 (çıkan beceri
7,2 → 5,0), dolgu 0,60, tekrar 1,00, maskeleme
0,94. nDCG@10 değişimi: BÜYÜK 0,065, birleştirme 0,081, %5 yazım
−0,029.

**H-M2 (anahtar kelime doldurma sırayı değiştirir): destekleniyor.** Doldurulan konunun ilk-10 payı %3,5 →
%36; nDCG@10 −0,110 [−0,164, −0,060].

**Belirlenimcilik (20 CV, önbelleksiz).** Aynı cihaz tekrarı %100; CPU 1/2/4 iş parçacığı
%100; MPS ile CPU ilk-10 Jaccard 1,00, tam sıra eşitliği %15.

**Dosyalar.** `dil_kopyalari.csv`, `karsi_olgusal*.csv`, `bicim*.csv`, `belirlenimcilik*.csv`; girdiler
`deneyler/kontrollu_uret.py`, `deneyler/bicim_uret.py`.
