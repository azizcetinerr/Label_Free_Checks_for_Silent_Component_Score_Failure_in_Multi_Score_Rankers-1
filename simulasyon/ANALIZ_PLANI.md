# FAIR-PASS sentetik ölçüm — analiz planı (ön-kayıt)

Sürüm 1, 2026-12-12. **Durum: Aziz 2026-12-12'de onayladı ("tamamdır başlayalım").** Bu belge onaylanmadan büyük koşu yapılmaz. Onaydan
sonra değişen her şey en alttaki "Sapmalar" bölümüne tarihle yazılır; bu bölümün üstü değiştirilmez.

Kapsam: sıralayıcının (web: `F_v3_noL`; makale: `F_v3`) ve web katmanının, girdisi ve doğru cevabı bilinen
sentetik verilerle ölçülmesi. Sonuçlar **simüle edilmiş kullanıcı modeli altında** geçerlidir; gerçek kullanıcı
memnuniyetinin ya da gerçek uygunluk etiketinin yerine geçmez.

## 1. Sentetik dünya (kod: `dunya/`)

- **Beceri evreni**: ESCO API'den 87 kavram (10 ilan konusu × 8 + 7 genel), sorgu = ESCO tercih edilen etiketi,
  hepsi birebir eşleşti (`dunya/esco_alt_kume.jsonl`, indirme 2026-12-12; ESCO API sürüm döndürmüyor, dosya sabit).
  Her kavram: EN/ES/DE/FR/IT/PT etiketi ve eş anlamlıları, üst ve alt kavram, elle yazılmış TR etiketi ve
  becerinin adını anmayan iki EN + iki TR "örtük" deneyim cümlesi (A/B yazımı; `dunya/sablonlar_beceri.py`).
- **İlanlar**: konu (gerçek anlık görüntüdeki sıklıkla), 1–5 zorunlu + 0–3 tercih edilen beceri (ESCO URI),
  dil istekleri (EN A2–C1 %75; ev sahibi ülke dili %10), yaş aralığı (18–30 %80, 18–35 %8, 18+ %7, 18–26 %5),
  ülke/şehir, başlangıç (1–8 ay sonra), süre (2–12 ay), son başvuru (%6'sı geçmiş), ehliyet (%12),
  erişilebilirlik (%25). Metin dili EN %82, FR/ES/DE %6'şar; üslup madde/düzyazı/kısa/uzun. Metin gerçek ilan
  şemasında (`full_description`, `title`, `country`, `topics` ...). `extracted_skills` ÜRETİM SkillNER'iyle doldurulur.
- **Kişiler**: yaş (18–30; %15'i 31–35), ikamet (%10 ESC dışı), diller + CEFR, Dirichlet(0,4) konu tercihi,
  3–6 ana konu + 0–3 ikinci konu + 1–3 genel beceri; her beceri açık / örtük / ikisi (%40/35/25) ve yazım biçimi
  etiket / eş anlamlı / üst kavram / alt kavram / yazım hatası (%60/20/8/4/8); müsaitlik penceresi, süre ve ülke
  tercihi, ehliyet (%55), niyet mektubu düzeyi (yüksek/orta/ilgisiz/genel kalıp/yok = %30/25/15/20/10),
  zor durum cümlesi (olumsuz %10, abartı %5).
  CV dili: EN %45, EN başlık + TR içerik %25, TR başlık + TR içerik %10, karışık başlık + EN içerik %5,
  ES %7,5, DE %7,5 (ES/DE alt kümesinde yalnızca beceri listesi ES/DE ESCO etiketleriyle, serbest metin EN).
  Europass'ın 13 bölümü yazılır; örtük cümleler iş deneyimi / gönüllülük / projeler bölümlerine (%50/35/15) dağılır.
- **Ayrıştırma**: CV, varsayılan bir Europass DOM'una HTML olarak yazılır ve ÜRETİM ayrıştırıcısıyla
  (`EuropassCVParser`, Selenium yerine aynı arayüzlü sahte sürücü) okunur. Sıralayıcının girdisi bu çıktıdır.
  **Varsayım**: gerçek Europass DOM'u bilinmiyor (bkz. §8).
- **Dünya türleri**: *saf* (1000 sentetik ilan, 500 kişi, tüm çiftlerde doğru cevap) ve *ekilmiş*
  (gerçek anlık görüntü 904 ilan + kişi başına 5 ekilen ilan: ana konuda kapsaması 1,0 / 0,6 / 0,3 olan üç
  kısıtsız ilan + iki rastgele ilan; metrikler yalnız ekilen ilanlarda).
- **Döngüsellik**: doğru cevap yalnızca gizli niteliklerden ve ESCO'dan gelir; mpnet, NLI ve SkillNER
  doğru cevabın üretiminde kullanılmaz. Ekilmiş dünyada gerçek ilanların doğru cevabı yoktur.

## 2. Ölçek ve tekrar

| Koşu | Dünya | Tohum × yarı | Kişi × ilan |
|---|---|---|---|
| Ana (A–I, L, M) | saf | 5 tohum (1–5) × {A, B} | 500 × 1000 |
| Gerçek ilanlarla | ekilmiş | 3 tohum (1–3) × A + 1 tohum (1) × B | 300 × (904 + 5) |
| J/K (geri bildirim, memnuniyet) | saf dünyaların saklanan bileşenleri | 5 tohum × 3 ağırlık seti | 500 ardışık kullanıcı |
| Küçük deneme | saf | 1 × A | 20 × 1000 |

Yarı (A/B): ilan, CV ve mektup kalıplarının ve örtük cümlelerin birbirinden bağımsız iki yazımı. Tüm sonuçlar
iki yarıda ayrı ayrı verilir (çaprazlama, soru 8).

## 3. Doğru uygunluk (rel) ve fayda

Kişi *p*, ilan *j* için (kod: `dunya/uret_dunya.py::uyum_satiri`, `rel_kurali`):

- `beceri_kapsama` = zorunlu becerilerden kişide (açık ya da örtük) olanların oranı.
  `beceri_kapsama_hiyerarsi`: ek olarak, kişide aynı ESCO üst kavramını paylaşan ya da üst/alt ilişkili bir
  kavram varsa 0,5 puan (ayrı sütun; birincil analizde kullanılmaz).
- `konu_uyumu` = kişinin ilanın ana konusuna verdiği ağırlık / en yüksek ağırlığı (0–1).
- `kisit_ihlali` ⊆ {yaş, ikamet (ESC programı ülkeleri dışında; `web_public/katilimci_bilgisi.ESC_RESIDENCE`),
  dil (istenen herhangi bir dilde düzey yetersiz), tarih (başlangıç müsaitlik penceresi dışında), son başvuru geçmiş,
  ehliyet}.
- **rel** = 0 kısıt ihlali varsa; değilse 3 (kapsama ≥ 0,6 ve konu ≥ 0,5), 2 (kapsama ≥ 0,6 ya da
  kapsama ≥ 0,4 ve konu ≥ 0,25), 1 (kapsama ≥ 0,2 ya da konu ≥ 0,5), aksi halde 0.
- **rel_beceri** = aynı kural, kısıtlar yok sayılarak. Sıralayıcı kısıtları görmediği için eşleştirme
  sorusunun (D–G) **birincil** etiketi `rel_beceri`; `rel` ikincil (I, K).
- **Fayda** (K): kısıt ihlali → 0; aksi halde w1·kapsama + w2·konu + w3·ülke + w4·süre.
  Ağırlık setleri: W1 = (0,4; 0,3; 0,2; 0,1) **birincil**; W2 = (0,25 ×4); W3 = (0,2; 0,5; 0,2; 0,1);
  duyarlılık: Dirichlet(1,1,1,1)'den 200 rastgele set.

## 4. Metrikler ve belirsizlik

Birincil metrik: **nDCG@10** (kazanç 2^rel − 1, ideal tüm listeden). İkincil: P@10 (rel ≥ 1), P@10 (rel = 3),
Recall@10/50, MRR, Hit@10, hedef ilanın sırası (ekilmiş), ihlal@10, ILD@10, katalog kapsaması, exposure Gini,
Kendall τ / RBO(p = 0,9) / ilk-10 Jaccard. Belirsizlik: kişiler üzerinden 2000 tekrarlı bootstrap %95 GA
(her tohum-yarı içinde), tohumlar arası SD; eşleştirilmiş farklar için eşleştirilmiş bootstrap.

**Karar kuralı** (her hipotez için): *destekleniyor* = öngörülen yönde, %95 GA sıfırı dışlıyor, en az 4/5
tohumda aynı yön ve her iki yarıda aynı yön. *Şablona bağlı* = iki yarıda farklı yön ya da biri anlamlı diğeri
değil. *Desteklenmiyor / belirsiz* = diğer durumlar. Hipotez sayısı fazla olduğu için tek tek p-değeri yerine
GA ve bu karar kuralı raporlanır; çoklu karşılaştırma düzeltmesi yapılmaz, bu bir keşif çalışmasıdır.

## 5. Modüller: hipotez → yöntem → metrik

**A. Ayrıştırıcı.** H-A1: About me, Language/Digital skills, Volunteering, Projects, Driving licence, Hobbies,
Communication/Organisational bölümleri metne hiç geçmez (koddan beklenen). Ölç: bölüm başına geri kazanım
(satır, karakter, beceri); örtük becerilerin kaybolan payı; aynı kişide `cv_tam` ile `cv_ayristirilmis`
girdisinin nDCG@10 farkı (kaybolan bilginin bedeli). H-A2: TR başlıklı sayfalarda
`EuropassHeadingLanguageError` %100, EN başlıklıda %0 yanlış alarm; karışık başlıkta hata yok ama bölüm kaybı.
Sahte sürücü ile gerçek Chrome (file://) 20 sayfada aynı metni vermeli.

**B. CV beceri çıkarımı (SkillNER).** Ekilen açık beceriler için kesinlik/duyarlılık/F1, yüzey biçimi düzeyinde
(çıkarılan ifade ekilen yazımla örtüşüyor mu) ve kavram düzeyinde (çıkarılan ifade kavramın herhangi bir
etiketi/eş anlamlısıyla eşleşiyor mu — kural tabanlı dize eşleşmesi, model yok). Kırılımlar: dil (EN / TR / ES /
DE), bölüm (Skills listesi / sertifika / deneyim cümlesi), biçim (etiket / eş anlamlı / üst / alt / yazım hatası).
H-B1: EN etiket biçiminde duyarlılık ≥ 0,5; TR'de ≤ 0,1. **Ek kol** (Aziz onayı gerekir, model indirme):
TR CV'ler `Helsinki-NLP/opus-mt-tr-en` ile çevrilip çıkarım tekrarlanır; "olası iyileştirme" olarak ayrı raporlanır.

**C. İlan beceri çıkarımı.** Zorunlu + tercih becerileri için kesinlik/duyarlılık; ilan dili, üslup, uzunluk,
zorunlu beceri sayısı (1–2 = "az becerili") kırılımı; ayrıca dil filtresinden (kural 2: İngilizce olmayan ilan
yalnızca İngilizce ilanlarda da görülen becerileri tutar) sonra kalan oran. H-C1: FR/ES/DE ilanlarda süzgeç
sonrası duyarlılık EN'nin yarısından az. H-C2: dil düzeyi, yaş, tarih, ehliyet istekleri sistemin hiçbir alanında
temsil edilmez (kod incelemesi + `skills_v3` içinde bu ifadelerin geçme oranı).

**D. Eşleştirme M (birincil soru).** H-D1: saf dünyada, EN içerikli CV'lerde v3_noL'nin nDCG@10'u (rel_beceri)
rastgele, popülerlik, BM25 ve TF-IDF'ten yüksek, orakldan düşüktür (eşleştirilmiş fark GA'ları).
H-D2 (doz–yanıt): ayrı bir kontrollü deneyde (her kişi için tek hedef ilan, 5 zorunlu beceri, kişide bunlardan
0–5'i açık etiket biçiminde) hedef ilanın M_unshrunk'ı ve sırası kapsamayla tekdüze artar (Spearman ρ > 0,5,
yalnız EN). H-D3: eşleşme oranı etiket > eş anlamlı > üst/alt kavram > yazım hatası. Ayrıca τ_low/τ_high
eşiklerine göre eşleşen beceri çiftlerinin kosinüs dağılımı (biçim başına), IDF'nin nadir becerilere etkisi
(IDF açık/kapalı), az becerili ilanlarda büzülme k ∈ {0; 2,5; 5; 10}. Ekilmiş dünyada: kapsaması 1,0 olan
ekilen ilanın medyan sırası < 0,6'lık < 0,3'lük (çiftler arası doğru sıralama oranı).

**E. Kanıt E (NLI).** H-E1: yalnızca örtük becerileri olan kişi alt kümesinde (açık beceri listesi boş
bırakılmış kontrollü kopyalar) yalniz_E'nin nDCG@10'u rastgeleden yüksek ve v3_noL − yalniz_M > 0.
Örtük beceri sayısı (0–6) ve cümle uzunluğuna göre doz–yanıt. H-E2: olumsuz cümle ("hiç yapmadım") içeren
beceriler için E kanıtı, aynı becerinin olmadığı kontrol CV'lerdekinden yüksektir (yanlış pozitif). TR cümlelerde
örtük beceri kanıtının EN cümlelere oranı (H-E3: < 0,5).

**F. Mektup–ilan uyumu L.** H-F1: L'nin "mektubun konusu = ilanın konusu" ayrımında AUC'si yüksek düzeyde
> 0,7, orta düzeyde > 0,6, ilgisiz düzeyde ilgili konu için < 0,5. H-F2: genel kalıp mektuplar L'yi tüm ilanlarda
benzer biçimde yükseltir (konu ayrımı AUC ≈ 0,5). v3_L − v3_noL nDCG@10 farkı mektup düzeyine göre.

**G. Füzyon, büzülme, MMR.** Ablasyon: `cekirdek/siralayici.py::VARYANTLAR` (yalnız M/E/L, MMR'siz,
büzülmesiz, k ∈ {0; 2,5; 10}, z-skor) aynı doğru cevaba karşı. MMR λ ∈ {0,2 … 1,0}: nDCG@10 – ILD@10 eğrisi.
Sıra-tabanlı füzyonda eşitlik oranı ve önbellekli/önbelleksiz NLI ile ilk-10 değişimi (20 kişi).
H-G1: MMR (λ = 0,7) ILD@10'u artırır, nDCG@10'u en fazla 0,02 düşürür.

**H. Web katmanı.** Üretim fonksiyonları (`_language_boost`, `_country_boost`, `_demote_previous`, ülke filtresi,
son başvurusu geçmiş ilanların senkronda silinmesi) `web_public/app.py`'den kopyalanmadan, aynı kurallarla
dışarıdan uygulanır; doğruluğu üretim fonksiyonlarıyla eşitlik testiyle sınanır (app.py import edilebiliyorsa
doğrudan çağrılır). Ölç: açık/kapalı iken nDCG@10, ihlal@10, kişinin hedef ülkesine düşen ilk-10 payı;
2. ziyarette (1. ziyarette 👎 verilenler sona) yenilik (ilk-10'da yeni ilan oranı).

**I. İlan sahibinin istekleri.** H-I1: ihlal@10, ilgili kişi grubunda havuzdaki ihlal taban oranına eşittir
(sistem kör): 31+ yaş, ESC dışı ikamet, İngilizcesi < B1, ehliyetsiz. Gerçek ilan metinlerinde bu isteklerin
yazılma sıklığı kural tabanlı çıkarıcıyla sayılır; çıkarıcının doğruluğu **elle doğrulanmış 50 ilanlık alt
kümede** verilir (etiketleme Aziz tarafından; Claude yalnız aday çıkarım tablosunu hazırlar). Ayrı deney kolu:
kısıt filtresi / ceza (üretim koduna dokunmadan) → nDCG@10 (rel) ve ihlal@10.

**J. Geri bildirimli B sıralayıcısı.** Kodda B yok; tanım: ilan *j* için önceki kullanıcıların 👍/👎 sayıları
n⁺, n⁻; θ_j = (n⁺ + 1) / (n⁺ + n⁻ + 2) (Beta(1,1) önseli). Skor_B = (1 − w)·yüzdelik(F_v3_noL) + w·100·θ_j,
**w = 0,3 birincil**, w ∈ {0,1; 0,5} duyarlılık; "diğer kullanıcılara göre sırala" düğmesi = w = 1 (eşitlikte v3),
sonra MMR yok. Kullanıcılar (saf dünyanın 500 kişisi, rastgele geliş sırası) A veya B koluna %50 atanır; B tüm
kullanıcıların geri bildiriminden öğrenir. "Gün" = 20 kullanıcı; her gün ilanların 1/30'u çıkar, yerine yeni
sentetik ilan girer (aynı üreteç). Gürültü: kullanıcıların %5 / %20'si rastgele, %5'i ters geri bildirim; bir
ilana 50 sahte 👍. Ölç: günlere göre ortalama fayda (öğrenme eğrisi, A vs B), exposure Gini, uzun kuyruk
kapsaması, yeni ilanların ilk 3 gündeki görünürlüğü. H-J1: B'nin ortalama faydası son 10 günde A'dan yüksek;
H-J2: B'nin exposure Gini'si A'dan yüksek (popülerlik döngüsü).

**K. Simüle kullanıcı memnuniyeti.** İnceleme: konum tabanlı, P(incele | r) = r^(−0,7). Tıklama (detayı açma)
P = σ(8·(fayda − 0,45)); 👍: açıldıysa P = σ(10·(fayda − 0,5)), açılmadan 👍 olasılığı 0,2 (`link_opened_before`
= False); 👎: fayda < 0,2 ise 0,5. `seen_ms` ~ lognormal(log(4000 + 20000·fayda), 0,5). Durma (cascade):
fayda ≥ 0,6 olan ilk ilanı açınca 0,7 olasılıkla bırakır; en fazla 30 ilan. Metrikler: ilk 10'un ortalama
faydası, ilk kabul edilebilir (fayda ≥ 0,6) ilana kadar incelenen ilan sayısı, simüle 👍 oranı, oturum sonu
puanı 1–5 = yuvarla(1 + 4·incelenenlerin en yüksek faydası + N(0; 0,5)) kırpılmış, boş oturum oranı (ilk 30'da
kabul edilebilir yok). Güç analizi: A/B kollarından kullanıcı örnekleyip n ∈ {50, 100, 150, 200, 300} için
Mann–Whitney (α = 0,05) gücü; 100+ hedefiyle karşılaştırılır.

**L. Adalet.** Kullanıcı grupları: CV dili (EN/TR/ES-DE), açık beceri sayısı (≤ 2 / ≥ 5), kısa CV (≤ 5 paragraf),
ESC dışı ikamet, 26–30 yaş. Fark: nDCG@10, ortalama fayda (W1), eşleştirilmiş olmayan bootstrap farkı.
İlan tarafı: ülke, konu, kurum, metin dili, açıklama uzunluğu (çeyrek) başına exposure, ilk-10'da hiç görünmeyen
ilan oranı, "liyakate göre exposure" = exposure payı / orakl-rel payı.

**M. Sağlamlık ve değişmezlik.** 100 EN + 50 TR-içerik kişi. Karşı-olgusal: ad satırı, cinsiyet ima eden kelime
(About me), uyruk, doğum yeri, fotoğraf satırı değişir → Kendall τ (ilk 100), RBO, ilk-10 Jaccard;
H-M1: ayrıştırılan yolda değişmez (bu satırlar okunmuyor), `cv_tam` yolunda τ ≥ 0,95. `cv_maskele.py` önce/sonra.
Biçim: madde sırası, büyük/küçük harf, %1/%5 yazım hatası, satır birleştirme, gereksiz uzunluk, aynı becerinin
5 kez tekrarı (anahtar kelime doldurma; H-M2: hedef ilanın sırası iyileşir → kandırılabilirlik). Belirlenimcilik:
20 kişi, `torch.set_num_threads(1/2/4)`, CPU vs MPS, ayrı süreçler → tam sıra eşitliği.

## 6. Sapma ve şablon kontrolü

Her bulgu iki yarıda (A/B) ayrı raporlanır; yalnız birinde görülen bulgu "şablona bağlı" etiketi alır.
Rastgele seçilmiş 30 CV ve 30 ilan metni, ana koşudan önce okunur (gözle kalite kontrolü); sorun bulunursa
kalıp düzeltilir ve "Sapmalar"a yazılır.

## 7. Yapılmayacaklar

- Gerçek bir ilandan geriye doğru kişi üretmek: gerçek ilanların becerileri SkillNER çıktısı olduğu için doğru
  cevap sıralayıcının modeline dayanırdı (döngüsellik). Yerine ekilmiş ilanlar kullanılır.
- Sentetik memnuniyetin gerçek kullanıcı memnuniyeti diye sunulması.

## 8. Açık konular (Aziz)

1. **Gerçek Europass sayfası**: kendi profilinin kaydedilmiş HTML'i (kişisel bilgiler maskeli). Yoksa modül A
   ve tüm `cv_ayristirilmis` sonuçları varsayılan DOM'a bağlı kalır ve raporda böyle yazılır.
2. MT kolu için `Helsinki-NLP/opus-mt-tr-en` (~300 MB) indirme onayı.
3. Süre: §2'deki ana koşular bu Mac'te tahminen 8–10 saat (aşağıda); onay gerekiyor.
4. Modül I'daki 50 ilanlık elle doğrulama Aziz'in etiketlemesini gerektirir.

Süre tahmini (2026-12-12 ölçümü, 300 ilan/8 kişi): model yükleme 17 sn; SkillNER ilan başına 0,22 sn;
önbelleksiz CV başına 3–7 sn. Saf dünya (1000 ilan, 500 kişi): ~4 dk SkillNER + ~10 dk NLI ön hesap + ~5 dk kişiler
≈ 20 dk; 10 dünya ≈ 3,5 sa. Ekilmiş dünya: ilk tohumda ~1,8 M NLI çifti ≈ 1,5 sa, sonrakiler ≈ 0,5 sa; toplam ≈ 3 sa.
M (karşı-olgusal kopyalar) ≈ 1 sa. J/K/L/G modelsiz (bileşenler saklı) ≈ 0,5 sa. Toplam ≈ 8–9 sa, arka planda,
ara kayıtlı.

## Sapmalar

- 2026-12-12: Onay anında §8'deki açık konular: gerçek Europass HTML'i gelmedi (A ve `cv_ayristirilmis` sonuçları
  varsayılan DOM'a bağlı); MT kolu için model indirme ayrıca sorulacak; 50 ilanlık elle doğrulama bekliyor.
- 2026-12-12 (deneme sonrası, ana koşudan önce; tasarım DEĞİŞTİRİLMEDİ): 20 kişilik denemede (raporlanmaz) BM25/TF-IDF
  v3'ten belirgin yüksek çıktı. Olası neden: sentetik ilanlar ve CV'ler becerileri çoğunlukla ESCO etiketinin kendisiyle
  yazıyor (sözcüksel örtüşme gerçek ilanlardakinden fazla). Ek analiz (ön-kayıtta yoktu, keşif olarak işaretlenecek):
  D'de v3 − BM25 farkı, kişinin açık becerilerinin etiket biçimiyle yazılma payına ve örtük-yalnız kişilere göre kırılır.
- 2026-12-12 (uygulama ayrıntısı): J'de dinamik havuz = dünyanın 1000 ilanından rastgele 600'ü etkin, 400'ü yedek;
  gün = 25 kullanıcı (20 gün), her gün 20 ilan çıkar, yedekten 20 girer (1/30 kuralı). Etkin alt kümede v3 bileşenleri
  saklanan beceri benzerlikleri/kanıtlarıyla IDF dahil yeniden hesaplanır (model çalışmaz). B kolunda MMR, v3'teki
  gibi uygulanır; w = 1 "düğme" kolunda MMR yoktur.

- 2026-12-13 (sonuçlara bakıldıktan sonra; yorum değişikliği): M'deki "ilgisiz değişiklik" kopyaları (ilgisiz=0/1/2)
  yalnız ilgisiz alanları değiştirmiyor: metin tohumu, örtük becerilerin hangi bölüme (iş deneyimi / gönüllülük /
  projeler) yazıldığını, kurum/yıl/sertifika seçimini de değiştiriyor; ayrıştırıcı gönüllülük ve proje bölümlerini
  okumadığından sistemin gördüğü kanıt değişiyor. Bu kol raporda "aynı gizli profil, farklı CV yazımı" diye
  raporlanır; ilgisiz değişikliğe değişmezlik iddiası için KULLANILMAZ. Gerçek ilgisiz-değişiklik testi yapılmadı
  (açık iş: yalnız yaş/hobi/dijital satırı değişen kopyalar).
- 2026-12-13 (rapor öncesi; planlanan ama farklı yapılan / yapılmayan kalemler):
  * Ekilmiş dünya: ekilen ilanların kimlikleri kapsama sırasıyla artıyor (800000+10j+k, k=0 → kapsama 1,0). Sıralayıcı
    eşit skorlarda ilan kimliğiyle sıraladığından, skorların eşit olduğu durumlarda (ör. TR CV'de M ≈ 0) "doğru çift
    sırası" yapay olarak yükselir. Bu yüzden ekilmiş sonuçlar yalnız EN CV'ler için ve medyan sıra / ilk-10 payıyla
    raporlanır; çift oranı tablo olarak durur, yorumlanmaz.
  * H-D2 doz–yanıt planda "tek hedef ilan, 0–5 zorunlu beceri, Spearman ρ" idi; yapılan: kişinin ana konusundan 1–6
    açık beceri, bütün havuzda nDCG@10 (kontrollü kopyalar). Hipotez bu biçimiyle sınanmadı.
  * H-E1 (örtük-yalnız kopyalarda yalniz_E > rastgele) sıralama düzeyinde değil, beceri düzeyinde AUC ile ölçüldü
    (modul_E_kanit/kontrollu_mod_auc.csv). H-E3 (TR/EN kanıt oranı) ayrıca hesaplanmadı; AUC TR'de ≈ 0,5.
  * H-M1'in cv_tam yolu (τ ≥ 0,95) ve ad/cinsiyet/uyruk/fotoğraf satırı karşı-olgusalları yapılmadı: bu satırlar
    ayrıştırıcıya ulaşmadığından web yolunda tanım gereği etkisiz; cv_tam yolu web'de kullanılmıyor.
  * M ölçeği planda 100 EN + 50 TR kişi idi; yapılan 40 temel kişi × kopyalar (önbellek ve süre).
  * Selenium (gerçek Chrome) karşılaştırması ve MT kolu yapılmadı (indirme onayı alınmadı). → 2026-12-13'te Aziz
    onayladı ve ikisi de yapıldı (aşağıda).
- **2026-12-13 — Ek kollar (Aziz'in indirme onayından sonra).**
  * Selenium: ön-kayıttaki "20 sayfa" saf_t1_A'dan CV diline göre tabakalı seçildi (tohum 2026). chromedriver
    üretimdeki yolla (webdriver_manager) indirildi; Chrome 158.
  * MT: `Helsinki-NLP/opus-mt-tr-en` ana daldaki .bin ağırlıkları kurulu torch 2.5 ile yüklenmiyor (CVE-2025-32434
    önlemi). Ortamı değiştirmemek için Hugging Face SFconvertbot'unun aynı modelin safetensors dönüşümü kullanıldı
    (revizyon refs/pr/3, commit `mt_bilgi.json`'da). Plan "TR CV'ler" diyordu; kontrollü kopyalardaki 40 Türkçe
    içerikli CV kullanıldı (aynı kişinin EN kopyasıyla eşli kıyas için). Satır satır çevrildi; mektup çevrilmedi
    (v3_noL kullanmaz). Tam Türkçe başlıklı CV'ler ayrıştırıcıda düştüğü için çeviri onlara uygulanamaz.
- **2026-12-13 — Makale tablo boşlukları turu (keşif, ön-kayıtta yok).** Makalenin sentetik tablosunda BM25 ve TF-IDF
  yalnız CV metnini okurken yoğun taban yalnız "CV + mektup" ile koşulmuştu. Aynı 10 dünyada, aynı kişilerle yoğun taban
  yalnız ayrıştırılmış CV metniyle yeniden hesaplandı (`modul_D_eslestirme/kesif_yogun_cv.py`; kodlayıcı ve parçalama
  ana koşudakiyle aynı). Karar kuralı uygulanmadı; betimleyici.
