<!-- Şablondan üretilir (sablonlar/); sayılar rapor_sayilari.py, doğrulama: python simulasyon/dogrula.py -->
# Modül A — Ayrıştırıcı

**Ölçülen.** Sentetik Europass HTML'i (varsayılan DOM: h2/h4/p/ul-li) üretim ayrıştırıcısına sahte sürücüyle verildi;
bölüm başına ulaşan öğe ve karakter oranı, kişinin becerilerinden metne ulaşan pay, başlık dili alarmı ve tam metin ile
ayrıştırılmış metin arasındaki nDCG@10 farkı (aynı kişi, `_tam` koşuları).

**Hipotezler.** H-A1 (okunmayan bölümler hiç geçmez): *destekleniyor* — gönüllülük %1,3, projeler
%1,4; diğer okunmayan bölümlerde sıfır. H-A2 (TR başlıkta %100 hata, EN'de
yanlış alarm yok): *destekleniyor* — tam TR %100, karışık başlık %0.

**Sayılar.** Metne ulaşan beceri oranı %86; yalnız anlatılan becerilerde %51,
gönüllülükte anlatılanlarda %0,6. Kaybın bedeli (EN CV, tam − ayrıştırılmış): A 0,026
[0,018, 0,034], B −0,020 [−0,029, −0,012] →
*şablona bağlı*.

**Dosyalar.** `bolum_geri_kazanim.csv`, `beceri_kaybi.csv`, `baslik_alarmi.csv`, `kayip_bedeli*.csv`.
**Sahte sürücü ile gerçek Chrome.** CV diline göre tabakalı 20 sayfa (tam Türkçe başlıklı 3
sayfa dahil) gerçek Chrome'la (headless, file://, üretimdeki `EuropassCVParser._setup_driver`) da okundu: metin
20/20, beceri listesi 20/20, hata durumu 20/20 sayfada aynı
(`selenium_karsilastirma.csv`, `deneyler/selenium_karsilastir.py`).

**Sınır.** Gerçek Europass DOM'u elimizde yok; bölüm kaybı sonucu varsayılan DOM'a bağlı (BULGULAR madde 3).
