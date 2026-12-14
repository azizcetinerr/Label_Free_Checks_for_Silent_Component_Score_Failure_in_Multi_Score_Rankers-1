# Olası hatalar ve iyileştirme önerileri (kod DEĞİŞTİRİLMEDİ)

Her madde: ne görüldü, nerede, neden önemli, öneri. "Doğrulandı" = kodda okundu ya da testle görüldü;
"Varsayım" = gerçek veriyle doğrulanması gerekiyor.

## Kod incelemesinden (2026-12-12)

1. **Sıralayıcı git'te yok (doğrulandı).** `src/scoring/v3_ranker.py` izlenmeyen dosya; `cv_parser.py`,
   `config/config.yaml`, `web_public/app.py` commit'lenmemiş değişiklik içeriyor. Bugünkü commit hash'i
   (`ac92193`) çalışan sıralayıcıyı tanımlamıyor. Simülasyon her koşuda bu dosyaların SHA1'ini `config.json`'a
   yazıyor, ama makaledeki tekrarlanabilirlik iddiası için **ana koşulardan önce commit** önerilir (Aziz).

2. **Ayrıştırıcı CV'nin yalnızca 4 bölümünü okuyor (doğrulandı).** `cv_parser.py::parse_cv` yalnızca
   Education and training, Work experience, Skills ve Certificates bölümlerini metne katıyor. About me,
   **Volunteering**, Projects, Language skills, Digital skills, Driving licence okunmuyor. ESC başvurucuları için
   gönüllülük deneyimi en ilgili bölümlerden biri. Bedel modül A'da ölçülecek. Öneri: Volunteering ve Projects
   bölümlerini Work experience ile aynı yolla okumak (ayrı deney kolu olarak etkisi ölçülebilir).

3. **DOM varsayımı (varsayım).** `_extract_section` yalnızca `<h2>`'nin kardeşi olan `<p>`/`<h4>` öğelerini
   okuyor; gerçek Europass sayfasında içerik `<div>` içine sarılıysa bölüm boş okunur. `_extract_skills`
   `find_next("ul")` kullanıyor: Skills bölümünde liste yoksa sayfanın sonraki herhangi bir listesini beceri sanar.
   Gerçek sayfa kaydıyla doğrulanmalı.

4. **İlan sahibinin istekleri kullanılmıyor (doğrulandı).** Sıralayıcı yaş, ikamet, dil düzeyi, başlangıç tarihi,
   süre ve ehliyet isteklerini görmüyor. `katilimci_bilgisi.esc_eligibility` yalnızca sonuç sayfasındaki notu ve
   sonradan analizi besliyor, sırayı değiştirmiyor. Son başvurusu geçmiş ilanlar yalnızca yapılandırılmış
   `application_deadline` alanı doluysa senkronda siliniyor (anlık görüntüde 904 ilanın 259'unda dolu); diğerlerinde
   tarih yalnızca metinde. Etki modül I'da ölçülecek.

5. **İlan ve CV tarafında çıkarım sınırları farklı (doğrulandı).** İlanlar `max_text_length = 5000` karakter ve
   `max_ngram_results = 20` ile, CV ise kesmesiz (`V3Ranker.cv_skills` `max_text_length = 0` yapıyor) işleniyor.
   Bilinçli bir tercih olabilir; makalede belirtilmeli. 5000 karakteri aşan gerçek ilan oranı ayrıca sayılabilir.

6. **Mektup skoru L web'de yok (doğrulandı, bilinen).** Makalenin ana sistemi `F_v3` L'yi içeriyor, web
   `F_v3_noL`. Modül F ikisini ayrı ölçüyor.

## Sentetik ölçümlerden (2026-12-13)

Sayılar `OZET_REPORT.md`'de (kaynak dosyalarıyla); burada yalnız öneri var. Hepsi *sentetik dünya altında*; gerçek
veriyle doğrulanmadan kod değiştirilmemeli. Kod değiştirilmedi.

7. **NLI kanıtı (E) bu dünyada bilgi taşımıyor, sırayı bozuyor (OZET §3).** Olumsuzlanan beceriye ("deneyimim yok")
   olmayan beceriden yüksek kanıt veriyor, abartılı iddiayı ödüllendiriyor; TR içerikte şansa eşit. Öneri: (a) gerçek
   CV'lerden küçük bir elle etiketli kümede E'nin AUC'sini ölçmek; (b) o zamana kadar füzyon ağırlığını düşürmek ya da
   E'yi yalnız açıklama/gösterim için kullanmak; (c) hipotez kalıbına olumsuzluk kontrolü (aynı satırda "no / never /
   not" varsa kanıt sayma) eklemeyi denemek.
8. **MMR (λ = 0,7) isabetten beklenenden fazla götürüyor (OZET §3, H-G1 desteklenmedi).** Planlanan tolerans 0,02 idi.
   Öneri: λ'yı 0,85–0,9 aralığında denemek ya da MMR'yi yalnız neredeyse aynı ilanlar (aynı kurum + yüksek açıklama
   benzerliği) için uygulamak.
9. **Ayrıştırıcı ESC için en önemli bölümleri atıyor (OZET §1).** Gönüllülük deneyimi ve Projeler okunmuyor; bu
   bölümlerde anlatılan beceriler kayboluyor. Öneri: `cv_parser.py` okunan bölümlerine "Volunteering", "Projects",
   "About me" eklemek (üretim değişikliği; önce gerçek Europass sayfasıyla DOM doğrulaması — madde 3).
10. **CV dil algılayıcısı karışık başlıklı İngilizce CV'leri yabancı dil sanıyor (OZET §6).** Bu CV'lerde dil önceliği
    yanlışlıkla devreye giriyor. Öneri: dili yalnız içerik satırlarından (başlıklar hariç) algılamak ya da en az
    güven/uzunluk eşiği koymak.
11. **İngilizce olmayan ilanların çoğunun beceri listesi süzgeçten sonra boş (OZET §2).** Bu ilanlar yalnız füzyonun
    tabanından sıralanıyor ve liyakate göre görünürlükleri düşük (OZET §6). Öneri: süzgeci ESCO çok dilli etiket
    eşleştirmesiyle yumuşatmak (ilan dilindeki ESCO etiketi → İngilizce tercih edilen etiket).
12. **Türkçe içerikli CV'den neredeyse hiç beceri çıkmıyor (OZET §2, §7).** Aynı kişi Türkçe yazınca ilk 10'u
    neredeyse tamamen değişiyor. Öneri: TR→EN makine çevirisi (sentetik kolda açığın büyük kısmını kapattı, OZET §2; gerçek CV'de sınanmalı) ya da ESCO Türkçe
    etiketleriyle sözlük tabanlı ön eşleştirme; web'deki "İngilizce CV yükleyin" uyarısını güçlendirmek.
13. **İstekler kör (OZET §4).** Basit kural tabanlı uyarı/filtre ihlali belirgin düşürüyor. Öneri: önce filtre değil,
    sonuç kartında "bu ilan 18–30 yaş istiyor olabilir" gibi bir uyarı (yanlış pozitif riski daha düşük); çıkarıcının
    gerçek ilanlardaki doğruluğu `modul_I_kisitlar/dogrulama_50.csv` doldurularak ölçülmeli.
14. **Web çalışmasının birincil ölçüsü (OZET §5).** 1–5 memnuniyet puanı, simüle edilmiş kullanıcı modeli altında
    100–300 katılımcıyla A/B farkını göstermiyor. Öneri: ön-kayıtta birincil ölçüyü davranışsal (👍 oranı, ilan açma)
    seçmek; memnuniyet ikincil.
15. **Cihaza bağlı sıra farkı (OZET §7).** MPS ile CPU ilk 10'da aynı, alt sıralarda farklı. Öneri: olay günlüğüne
    cihaz türünü yazmak; tam sıra karşılaştırması yapan analizlerde aynı cihazı kullanmak.
16. **Değerlendirme tasarımı notu (ekilmiş dünya).** Sıralayıcı eşit skorlarda ilan kimliğiyle sıralıyor; ekilen
    ilanların kimlikleri kapsama sırasıyla verildiği için TR CV'lerde "doğru çift sırası" yapay olarak yüksek çıktı
    (ANALIZ_PLANI Sapmalar 2026-12-13). Üretim kodunda hata değil; sonraki sürümde ekilen kimlikleri karıştırmak gerek.
