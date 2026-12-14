# FAIR-PASS sentetik değerlendirme — özet rapor

<!-- Bu dosya sablonlar/OZET_REPORT.md.sablon şablonundan üretilir. Sayılar rapor_sayilari.py kaydından gelir;
     her sayıyı kaynağından yeniden hesaplayıp raporla karşılaştırmak için: python simulasyon/dogrula.py -->

**Kapsam.** Doğru cevabı bilinen sentetik bir dünyada FAIR-PASS'in web sıralayıcısı (v3, mektup bileşeni L olmadan:
`v3_noL`) ve bileşenleri ölçüldü. Üretim koduna dokunulmadı; sıralayıcı dışarıdan çağrıldı. Ana koşular 5 tohum × 2
şablon yarısıyla (A/B) yapıldı: her koşuda 1000 ilan ve 500 kişi. Ayrıştırma hatası olmayan 4486
kişi değerlendirildi. Buna ek olarak 40 kişiden türetilen 840 kontrollü CV kopyası
kullanıldı. Uygunluğun doğru cevabı kural tabanlı üretildi (ESCO ve elle yazılmış şablonlar). Hiçbir doğru cevapta
FAIR-PASS'in kullandığı modeller kullanılmadı (ANALIZ_PLANI.md §2–3).

**Okurken.** Bütün sonuçlar *sentetik dünya ve simüle edilmiş kullanıcı modeli altındadır*. Mutlak değerler şablonlara
bağlıdır; aynı dünya içindeki karşılaştırmalar daha anlamlıdır. Aksi yazmadıkça birincil metrik nDCG@10'dur: beceri
temelli dereceli uygunluk (`rel_beceri`), ilk 10, ideal sıralama tüm listeden. Köşeli parantezler %95 bootstrap güven
aralığıdır (2000 yeniden örnekleme).

## 1. CV'nin hangi bölümleri sisteme hiç ulaşmıyor, bedeli ne?

- Ayrıştırıcı yalnız dört bölümü okuyor: eğitim, iş deneyimi, beceriler (madde listesi), sertifikalar. Hakkımda, dil
  becerileri, dijital beceriler, hobiler, ehliyet ve diğer bölümler hiç ulaşmıyor. Ulaşan karakter oranı gönüllülük deneyiminde
  %1,3, projelerde %1,4.
  (`modul_A_ayristirici/bolum_geri_kazanim.csv`)
- Bunun sonucu: kişinin gerçekten sahip olduğu becerilerden metne ulaşanların oranı %86. CV'de yalnızca
  cümle içinde anlatılan (örtük) becerilerde bu oran %51. Örtük beceri gönüllülük bölümünde anlatılmışsa
  oran %0,6. (`beceri_kaybi.csv`)
- Başlıkları tamamen Türkçe olan Europass CV'lerde ayrıştırma hatası oranı %100 (n =
  514). Web bu durumda kullanıcıyı uyarıyor; karışık başlıklı CV'lerde hata oranı
  %0. (`baslik_alarmi.csv`)
- **Bedel belirsiz ve şablona bağlı.** Tam CV metni verildiğinde (ayrıştırma kaybı yok) İngilizce CV'lerde nDCG@10
  değişimi A yarısında 0,026 [0,018, 0,034], B yarısında −0,020
  [−0,029, −0,012]. İşaret yarılar arasında ters dönüyor: tam metin hem kanıt hem gürültü
  getiriyor. Karışık başlıklı CV'lerde kazanç iki yarıda da pozitif (0,082, 0,033).
  (`kayip_bedeli_ozet.csv`)

## 2. Beceri çıkarımı dil ve bölüme göre ne kadar doğru?

- **CV (SkillNER).** Kural tabanlı eşleştirmeyle (çıkan ifade, kavramın bir yüzey biçimine eşit ya da en az iki
  kelimelik içerme) duyarlılık şöyle: beceriler listesinde açıkça yazılan kavramlarda İngilizce CV'de %28;
  yalnızca cümle içinde anlatılanlarda %1,2. Türkçe içerikli CV'lerde açık becerilerde %3,7,
  Almancada %4,0, İspanyolcada %3,9. Hiç beceri çıkmayan Türkçe içerikli CV
  oranı %66. İngilizce CV'den çıkan ifadelerin medyanı 7; bunlarda 87 kavramlık evrenin
  dışında kalanların payı %77 (ör. genel sözcükler). Evren içindekilerin kesinliği %94. (`modul_B_cv_beceri/`)
  *Not:* eşleştirme kuralı katı; duyarlılık alt sınır olarak okunmalı.
- **Makine çevirisi kolu** (olası iyileştirme; üretimde yok). Aynı 40 kişinin Türkçe içerikli kopyasının
  ayrıştırılmış metni satır satır `Helsinki-NLP/opus-mt-tr-en` ile İngilizceye çevrildi. nDCG@10: Türkçe
  0,089, çeviri 0,247, İngilizce kopya 0,307. Çevirinin Türkçeye göre farkı
  0,158 [0,091, 0,226]; İngilizce kopyanın çeviriye göre farkı
  0,060 [0,017, 0,101]. Açık becerilerde duyarlılık
  %3,4 → %34 (İngilizce %42); hiç beceri çıkmayan CV oranı
  %60 → %0. Şablonlardaki Türkçe beceri adları İngilizce ESCO etiketinin elle yazılmış birebir
  karşılığı olduğundan, çevirinin İngilizce etiketi geri bulması gerçek CV'lerden kolay olabilir: bu kazanç iyimser okunmalı.
  (`modul_B_cv_beceri/mt_kolu.csv`)
- **İlan.** İngilizce ilanlarda zorunlu becerilerin duyarlılığı %28. Fransızca ilanlarda %0,2,
  Almanca ilanlarda %0,0. "İngilizce olmayan ilan yalnız İngilizce ilanlarda görülen becerileri tutar" süzgecinden
  sonra beceri listesi boş kalan ilan oranı: Almanca %62, Fransızca %60, İspanyolca %50,
  İngilizce %0,2. Bu ilanlar M ve E'de bilgi taşımıyor. (`modul_C_ilan_beceri/`)

## 3. Uygun ilanlar ilk 10'a ne sıklıkla giriyor; hangi bileşen ne katıyor?

| Sistem (A+B, 10 koşu) | nDCG@10 |
|---|---|
| rastgele | 0,088 |
| popülerlik | 0,090 |
| yalnız E (NLI kanıtı) | 0,129 |
| **v3_noL (web)** | **0,232** |
| v3_noL, MMR'siz | 0,266 |
| yalnız M | 0,347 |
| yoğun, yalnız CV (keşif) | 0,358 |
| BM25, yalnız CV | 0,442 |
| TF-IDF, yalnız CV | 0,447 |
| orakl (`rel` ile) | 0,912 |

(`ozet/ablasyon.csv`, `modul_D_eslestirme/kesif_cv_yalniz.csv`, `kesif_yogun_ozet.csv`)

- v3, rastgele ve popülerliği her İngilizce hücrede geçiyor (10 tohum×yarı hücresinden 10 hücrede;
  `D_karar.csv`). Ama ön-kayıtlı karar kuralına göre BM25'ten iyi olduğu desteklenmiyor: İngilizce CV'lerde BM25'i
  geçtiği hücre sayısı 0/10.
- **Ablasyon.** Yalnız M 0,347 → E füzyona girince 0,266 → MMR eklenince 0,232. Bu dünyada NLI
  kanıtı (E) ve çeşitlendirme (MMR) ilk-10 isabetini düşürüyor. Büzülme k'sı küçük etkili: k = 0 0,185, k = 10
  0,236. z-skor füzyonu 0,263.
- **MMR ödünleşimi** (İngilizce CV'ler): λ = 0,7'de nDCG@10 0,316, ILD@10 0,389; MMR kapalıyken (λ = 1)
  0,367 ve 0,318. (`sekiller/sekil2_mmr.csv`)
- **E neden yardım etmiyor?** Kişinin sahip olduğu ve olmadığı becerileri ayırmada E'nin AUC'si İngilizce CV'de açık
  becerilerde 0,63 (M: 0,86), yalnızca anlatılan becerilerde 0,60 (M:
  0,64), Türkçe içerikte 0,50. "X'te deneyimim yok" diye olumsuzlanan becerilerin ortalama
  E'si 0,53, hiç geçmeyenlerinki 0,50. Abartılı iddia cümlesindeki becerinin E'si 0,73, aynı
  kişinin diğer gerçek becerilerininki 0,57. Yani E, olumsuzlamayı ayırt etmiyor ve abartıyı ödüllendiriyor.
  (`modul_E_kanit/`, `sekiller/sekil3_kanit_auc.csv`)
- **BM25 farkı şablona ne kadar bağlı? (keşif, ön-kayıtta yoktu).** İngilizce CV'lerde v3 − BM25 farkı A yarısında
  −0,295 [−0,310, −0,278], B yarısında −0,313. Becerilerin ESCO etiketiyle
  yazılma payı arttıkça fark büyüyor (pay 0–0,2 iken −0,214, 0,6–1 iken −0,359;
  B: −0,268 → −0,366). Ancak en düşük payda bile fark sürüyor. Türkçe içerikli
  CV'lerde iki yöntem eşit: fark 0,002 [−0,013, 0,017]. Değerlendiricinin ilk
  sürümünde BM25'e mektup da veriliyordu (0,571); adil kıyas için yalnız CV sürümü raporlandı.
  (`kesif_ozet.csv`, `kesif_etiket_payi.csv`)
- **Kontrollü kopyalar** (aynı kişi, yalnız CV yazımı değişiyor): beceri sayısıyla nDCG@10 genel olarak artıyor (1 beceri
  0,230, 2 beceri 0,162, 6 beceri 0,385; 1'den 2'ye düşüş açıklanamadı, artış tekdüze değil).
  Yalnız anlatılan beceriler 0,206, yalnız listelenen 0,317, ikisi birden 0,364. Yazım
  biçimi: ESCO etiketi 0,323, eş anlamlı 0,268, yazım hatalı 0,232, üst kavram
  0,199. (`modul_D_eslestirme/doz_yanit.csv`, `mod.csv`, `bicim.csv`)
- **Mektup (L).** Konuya uygun mektupta L, mektubun konusundaki ilanları AUC 0,94 ile ayırıyor ve v3_L,
  v3_noL'den 0,207 daha iyi. Kalıp ("genel") mektupta AUC 0,48, fark −0,041; ilgisiz
  mektupta fark −0,077. Sentetik mektuplar konuyu adıyla andığından bu sonuç iyimser. (`modul_F_mektup/`)

## 4. İlan sahibinin istekleri ihlal ediliyor mu, kimler için?

- Sistem istekleri görmüyor. İlk 10'da en az bir isteği ihlal eden ilan oranı %55 (B: %54).
  Bu, kişinin tüm havuzdaki taban oranına (%57) eşit. Gruplara göre: 31 yaş ve üstü %91, İngilizcesi
  B1 altı %75, ESC'ye uygun olmayan ülkede yaşayan %100. (`modul_I_kisitlar/ihlal_grup_ozet.csv`)
- **Gerçekçi filtre** (yalnız web'in kişiden sorduğu bilgiler + ilan metninden kural tabanlı çıkarılan istekler; üretim
  kodu değişmeden, ayrı kol): ihlal@10 %20 düzeyine iniyor. Tam uygunlukla nDCG@10 (`rel`) 0,118 →
  0,196; bütün kısıtları bilen üst sınır 0,235. (`filtre_kollari.csv`)
- Gerçek anlık görüntüde (904 ilan) istekler metinde seyrek ve kural tabanlı çıkarıcının bulduğu kadarıyla
  şöyle: yaş %35, dil düzeyi %6,9, ehliyet %4,5; yapılandırılmış son başvuru
  tarihi %29. Çıkarıcının gerçek ilandaki doğruluğu ölçülmedi; 50 ilanlık elle doğrulama tablosu
  hazır (`dogrulama_50.csv`, doldurulmadı).

## 5. Simüle kullanıcı memnuniyeti, ağırlık duyarlılığı, güç analizi

*Simüle edilmiş kullanıcı modeli altında* (ANALIZ_PLANI §5 K; fayda ağırlıkları W1 = 0,4/0,3/0,2/0,1):

| Sistem | ilk-10 fayda | memnuniyet (1–5) |
|---|---|---|
| rastgele | 0,123 | 2,40 |
| v3_noL | 0,173 | 2,75 |
| BM25 | 0,257 | 3,23 |
| orakl | 0,710 | — |

(`modul_K_memnuniyet/ozet.csv`) v3_noL'de boş geçen oturum oranı %36: ilk 30'da kabul edilebilir ilan yok.
200 rastgele ağırlık setinde v3_noL'nin ilk-10 faydası ortalama 0,216 (5.–95. yüzdelik ortalaması 0,119–0,337);
BM25 0,277. (`duyarlilik.csv`)

**Geri bildirimli B sıralayıcısı** (A/B, kullanıcılar arası öğrenme, w = 0,3, dinamik havuz): B kolunun ilk-10 faydası
0,212, A kolunun 0,171 (B yarısı: 0,209 ve 0,170); memnuniyet 2,86 ve
2,76. %20 rastgele oy veren kullanıcıda B 0,200; tek ilana 50 sahte 👍 verilen spam koşulunda 0,215;
"diğer kullanıcılara göre sırala" düğmesi (w = 1) 0,204. Yeni giren ilanların ilk 10'daki payı A'da
%9,4, düğmede %7,4: soğuk başlangıç bedeli. (`modul_J_geri_bildirim/ozet.csv`)

**Güç analizi** (bu farkı web çalışmasında görmek için; Mann–Whitney, α = 0,05): kol başına 100 katılımcıyla
memnuniyet puanında güç %9, 300'le %16. İlk-10 faydası gözlenebilseydi 100'le
%50, 200'le %82 olurdu. **100+ katılımcı hedefi, 1–5 memnuniyet puanıyla bu büyüklükteki
bir A/B farkını göstermeye yetmez**; birincil sonuç olarak davranışsal ölçüler (👍 oranı, açma) daha güçlüdür.
(`guc_analizi.csv`)

## 6. Adalet

- **Kullanıcılar.** Türkçe içerikli CV'lerde nDCG@10 0,106, İngilizce CV'lerde 0,316. Az (≤ 2) açık
  becerili CV'lerde 0,137, çok (≥ 5) becerililerde 0,244. ESC'ye uygun olmayan ikamet 0,339
  (beceri temelli uygunluk ikameti bilmez; bu grup için asıl sorun §4'teki ihlaldir). (`modul_L_adalet/kullanici.csv`)
- **İlanlar.** İlk-10 görünürlüğünün Gini'si v3'te 0,83, orakl sıralamada 0,72. Hiçbir kullanıcının ilk 10'unda
  görünmeyen ilan oranı %50 (orakl: %34). Liyakate göre görünürlük
  (görünürlük payı / orakl payı; 1 = adil): İngilizce ilan 1,06, Almanca 1,71, İspanyolca
  0,30, Fransızca 0,22; en kısa çeyrek 1,23, en uzun çeyrek 0,84.
  (`exposure_ozet.csv`, `ilan_grup_exposure.csv`)
- **Web katmanı.** İngilizce olmayan CV'de dil önceliği, CV dilindeki ilanların ilk-10 payını %4 düzeyinden
  %33 düzeyine çıkarıyor; beceri temelli nDCG@10'u −0,026 değiştiriyor (bu ölçü dil tercihini
  bilmez). CV dili algılayıcısı yanlış dil oranı: karışık başlıklı İngilizce CV'lerde %21, Almanca
  CV'lerde %19. (`modul_H_web/`)

## 7. Sağlamlık ve belirlenimcilik

- **Aynı kişi, farklı CV dili** (kontrollü kopyalar): İngilizce 0,307, Almanca 0,178, İspanyolca
  0,130, Türkçe içerik 0,089, tam Türkçe 0,085 (ayrıştırma hatası). Türkçe içerikli kopyanın
  ilk 10'u İngilizce kopyayla ortalama yalnız 0,04 Jaccard örtüşüyor. (`modul_M_saglamlik/dil_kopyalari.csv`,
  `karsi_olgusal.csv`)
- **Aynı gizli profil, farklı CV yazımı:** ilk-10 Jaccard 0,47. Bu kol "ilgisiz değişiklik" testi değildir:
  örtük becerilerin hangi bölüme yazıldığı da değişiyor (ANALIZ_PLANI Sapmalar 2026-12-13). Ad, yaş, uyruk, hobi gibi
  alanlar ayrıştırıcıya hiç ulaşmadığından sıralama bunlara tanım gereği duyarsız.
- **Biçim** (aynı ayrıştırılmış metne dönüşüm; dil=en kopyaları, 40 kişi): ilk-10 Jaccard küçük harfe çevirmede
  0,69, BÜYÜK harfte 0,24, satır sırasını ters çevirmede 0,84, satırları tek satıra
  birleştirmede 0,37, %1 / %5 yazım hatasında 0,65 / 0,38, konu dışı uzun
  satır eklemede 0,60, her satırı üç kez yazmada 1,00, `cv_maskele` sonrasında 0,94.
  Büyük harfte çıkan beceri sayısı aynı (7,2 ve 7,2); değişimin kaynağı büyük
  olasılıkla NLI kanıtı E (doğrudan ayrıştırılmadı). Birleştirmede nDCG@10 0,081 [0,046, 0,120]
  *artıyor*. Olası açıklama: tek uzun satırda E bilgisizleşiyor ve sıra M'ye yaklaşıyor (§3 ile tutarlı; doğrudan
  sınanmadı).
- **Anahtar kelime doldurma** (kişinin sahip olmadığı bir konunun 8 ESCO etiketi ayrı satırlar olarak eklenir): o
  konunun ilk 10'daki payı %3,5 → %36; nDCG@10 −0,110
  [−0,164, −0,060]. Sistem beceri listesi doldurmaya açık (H-M2 destekleniyor).
- **Belirlenimcilik.** Aynı cihazda iki çalıştırma birebir aynı sırayı veriyor (%100); CPU'da 1 / 2 / 4
  iş parçacığı da aynı (%100). Apple MPS ile CPU
  arasında ilk-10 kümesi aynı (Jaccard 1,00), ama tam sıralamanın birebir aynı olduğu CV oranı
  yalnız %15 (n = 20; olası neden: alt sıralarda kayan nokta farkları). (`belirlenimcilik.csv`)

## 8. Hangi sonuçlar şablon/havuz seçimine bağlı?

- **Yarılar arasında kararlı:** v3_noL'nin düzeyi (A 0,232, B 0,232); v3'ün BM25'i İngilizce CV'lerde
  hiçbir hücrede geçmemesi; E'nin zayıflığı; ihlal oranının taban orana eşitliği; B sıralayıcısının A'yı geçmesi.
- **Yarıya bağlı:** ayrıştırma kaybının bedeli (İngilizce CV'de işaret ters dönüyor, §1); yoğun tabanın düzeyi
  (CV + mektupla A 0,343, B 0,434; yalnız CV ile A 0,300, B 0,416); v3_L (A 0,360, B 0,335).
- **Şablon yapısına bağlı olabilir, yarılarla ölçülemez:** BM25'in mutlak üstünlüğü (iki yarıda da beceriler sık sık
  etiket biçimiyle yazılıyor; keşif analizi §3), L'nin yüksek AUC'si (sentetik mektup konuyu adıyla anıyor) ve
  bütün mutlak düzeyler.

## Ölçülemeyenler

- Europass'ın gerçek HTML'i elimizde yoktu: ayrıştırıcı, varsayılan bir DOM'la (h2/h4/p/ul-li) ve sahte sürücüyle
  çağrıldı. Aynı sentetik sayfaları gerçek Chrome (headless, üretimdeki Selenium yolu) da birebir aynı okudu
  (20/20 sayfada aynı metin, 20/20 sayfada aynı hata durumu;
  `modul_A_ayristirici/selenium_karsilastirma.csv`). Bu, sahte sürücünün doğru olduğunu gösterir; gerçek Europass
  DOM'unun bu varsayıma uyup uymadığını göstermez.
- Kural tabanlı istek çıkarıcının gerçek ilanlardaki doğruluğu: 50 ilanlık tablo elle doldurulmadı.
- Gerçek kullanıcı davranışı: bütün memnuniyet sonuçları simüle edilmiş kullanıcı modeline bağlı.

Ayrıntılar: modül klasörlerindeki CSV'ler; olası hatalar ve iyileştirme önerileri `BULGULAR.md`; ön-kayıt ve sapmalar
`ANALIZ_PLANI.md`; şekiller `sekiller/`.
