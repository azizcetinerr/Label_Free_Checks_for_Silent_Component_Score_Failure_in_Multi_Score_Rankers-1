<!-- Şablondan üretilir (sablonlar/); sayılar rapor_sayilari.py, doğrulama: python simulasyon/dogrula.py -->
# Modül H — Web katmanı

**Ölçülen.** `web_public/app.py` içindeki `_language_boost`, `_country_boost`, `_demote_previous` uygulama başlatılmadan
doğrudan çağrıldı; ülke filtresi ve yapılandırılmış son başvuru silmesi aynı kurallarla uygulandı.

**Sayılar.** İngilizce olmayan CV'de dil önceliği, CV dilindeki ilanların ilk-10 payını %4 →
%33 yapıyor; beceri temelli nDCG@10 değişimi −0,026 (bu ölçü dil tercihini içermez). Hedef
ülke filtresi (EN CV) −0,055. Dil algılayıcısının yanlış dil oranı: karışık başlıklı EN CV'lerde %21, DE
CV'lerde %19.

**Dosyalar.** `kollar_ozet.csv`, `kollar_kisi.csv`, `cv_dil_tespiti.csv`.
