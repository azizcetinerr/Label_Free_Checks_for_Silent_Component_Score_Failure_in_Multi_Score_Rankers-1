<!-- Şablondan üretilir (sablonlar/); sayılar rapor_sayilari.py, doğrulama: python simulasyon/dogrula.py -->
# Modül I — İlan sahibinin istekleri

**Hipotez.** H-I1 (sistem kör: ihlal@10 ≈ taban oran): *destekleniyor* — %55 ve %57 (A yarısı);
31+ yaş %91, ESC dışı ikamet %100, İngilizce < B1 %75.

**Filtre kolları** (üretim kodu değişmeden): gerçekçi filtre ihlal@10'u %20 düzeyine indiriyor; nDCG@10
(`rel`) 0,118 → 0,196 (üst sınır 0,235).

**Gerçek anlık görüntü** (904 ilan, kural tabanlı çıkarıcı): yaş %35, dil düzeyi
%6,9, ehliyet %4,5, yapılandırılmış son başvuru %29. Çıkarıcının gerçek
doğruluğu için `dogrulama_50.csv` elle doldurulmalı (Aziz).

**Dosyalar.** `ihlal_*.csv`, `filtre_kollari.csv`, `gercek_istek_sikligi.csv`, `cikarici_sentetik_dogruluk.csv`
(sentetik doğruluk iyimser: kurallar o kalıplar için yazıldı), `istek_cikarici.py`.
