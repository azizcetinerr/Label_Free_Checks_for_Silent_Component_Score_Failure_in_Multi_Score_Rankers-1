# Claude Code görevi: FAIR-PASS'i baştan sona sentetik verilerle ölçmek

> Bu dosyayı Claude Code'a olduğu gibi ver. Proje kökü: `~/Projeler/fairpass-web`.
> Hazırlanma: 2026-12-12. Yazan: Claude (claude.ai), Aziz'in isteğiyle.

---

## 0. Senden istenen (tek paragraf)

FAIR-PASS, bir kişinin Europass CV'sini Avrupa Dayanışma Programı (ESC) gönüllülük ilanlarıyla eşleştiren bir sıralayıcıdır. Gerçek kullanıcı ve uygunluk etiketi yok. Senden, **sistemin her parçasını, girdisi ve doğru cevabı bilinen sentetik verilerle** ölçen, tekrarlanabilir bir değerlendirme düzeni kurmanı ve çalıştırmanı istiyorum: CV'nin **bütün maddeleri** (eğitim, iş deneyimi, beceriler, diller, dijital beceriler, sertifikalar, gönüllülük, projeler, ehliyet, hakkımda, niyet mektubu) ile **ilan sahibinin istekleri** (aranan beceriler, dil düzeyi, yaş, ülke/ikamet uygunluğu, tarih ve süre, ehliyet, konu) arasındaki **uyum**, sıralamanın bu uyumu ne kadar yakaladığı, ve simüle edilmiş kullanıcıların **memnuniyeti** (web'deki geri bildirimli B sıralayıcısı dahil). Sonuçlar makaleye girecek; bu yüzden her sayı bir dosyadan gelmeli, her iddia temkinli yazılmalı.

---

## 1. Kesin kurallar (bunları çiğneme)

1. **Üretim koduna dokunma.** `src/`, `web_public/`, `config/` altındaki dosyaları değiştirme. Sıralayıcıyı yalnızca dışarıdan çağır (`V3Ranker(..., nli=..., encoder=...)` enjeksiyonu, `rank()`, `cv_skills()`). Bir hata bulursan düzeltme önerisini `simulasyon/BULGULAR.md`'ye yaz, kodu değiştirme.
2. **Commit / push yapma.** Aziz kendisi yapacak. Hiçbir commit mesajına `Co-Authored-By: Claude` ekleme (Aziz'in kuralı: GitHub'da Claude yazar/ortak yazar olarak görünmeyecek).
3. **Döngüsellik yasak.** Doğru cevabı (ground truth) üretirken sıralayıcının kullandığı modelleri (`paraphrase-multilingual-mpnet-base-v2`, `cross-encoder/nli-distilroberta-base`, SkillNER) **kullanma**. Doğru cevap ya kurala dayalı üretimden (hangi beceriyi ektiğini bildiğin için), ya ESCO taksonomisinden (`experiments/esco_pairs.csv`, ESCO etiketleri/eş anlamlıları), ya da elle yazılmış şablonlardan gelir. İlan metinlerinden cümle kopyalama (sızıntı).
4. **Her şey tohumlu ve kayıtlı.** Her üretici ve her deney `--tohum` alır; her çalıştırma `simulasyon/calismalar/<tarih>_<ad>/` altında `config.json` (tohum, sürümler, git commit hash'i, `pip freeze` özeti), girdi özeti ve çıktılarıyla saklanır.
5. **Önce plan, sonra koşu.** Hiçbir büyük koşudan önce `simulasyon/ANALIZ_PLANI.md`'ye hipotezleri, birincil/ikincil metrikleri, örnek sayılarını ve "başarılı sayılma" ölçütünü yaz (ön-kayıt). Plandan sapmaları aynı dosyanın "Sapmalar" bölümüne tarih ile ekle.
6. **Maliyet sınırı.** Tahmini süresi 2 saati geçen bir koşudan önce süre tahminini yaz ve Aziz'e sor. Uzun koşular arka planda, her birim bitince ara kayıtla (`*_ara.pkl` deseni, `sentetik-veri/degerlendir.py`'deki gibi) çalışsın; kesilirse kaldığı yerden sürsün.
7. **Sayı uydurma.** Rapordaki her sayı bir CSV/JSON dosyasından gelir; raporda dosya adı yanında yazılır. Sentetik sonuçlar "gerçek kullanıcı memnuniyeti" olarak sunulmaz; "simüle edilmiş kullanıcı modeli altında" ifadesi kullanılır.
8. **Kişisel veri yok.** Sentetik CV'lerde gerçek kişi adı, e-posta, telefon kullanma; isimler açıkça uydurma olsun (ör. "Persona 0137").
9. **Dil:** Raporlar ve yorumlar Türkçe; makale taslakları İngilizce. Akademik metinde kesin iddia yerine temkinli dil ("gözlenmedi", "olabilir", "bu koşullar altında").

---

## 2. Bugüne kadar yapılanlar (tekrar etme, üzerine kur)

- `sentetik-veri/`: `personalar.py` (v1 havuzu: 7 alan × EN/TR, alan başına 10 beceri + 3 deneyim cümlesi), `personalar_genis.py` (20 + 8'e genişletilmiş havuz; ortak maddesi olmayan A/B yarıları), `uret.py` (`--havuz`, `--tohumlar`), `degerlendir.py` (gerçek v3; `OnbellekliNLI` ile (satır, beceri) NLI önbelleği; `--parca i/n`; ara kayıt; `--puan-yaz`).
- Sonuçlar `sentetik-veri/sonuclar/` (REPORT.md okunmalı). Özet:
  - Aynı CV, önbelleksiz, iki ayrı süreçte: 12/12 CV'de tam sıra ve M/E/F birebir aynı (aynı makine/sürüm).
  - Önbellekli vs önbelleksiz: ilk-10 12/12 aynı; |ΔE| ≤ 3e-5 ama sıra-tabanlı füzyon yakın eşitlikleri bozuyor, F'de 0,71'e varan fark.
  - Konu (topics) vekil etiketiyle lift@10: EN v1 1,23 [1,16–1,30], A 1,06, B 1,10; TR 0,86–0,91 (rastgelenin altında). Alan bazında A–B farkı büyük (Çevre +0,49, İstihdam −0,48): **alan bazındaki sonuç yazılan cümlelere bağlı**.
  - TR CV'de SkillNER en fazla 3 beceri buluyor (medyan 1, %37'sinde 0).
- Bu deney yalnızca "CV'nin konusu ilk 10'a yansıyor mu" sorusunu yanıtladı. **Eşleştirmenin kendisi** (hangi beceri hangi ilanın isteğini karşılıyor), CV'nin diğer bölümleri, ilan sahibinin istekleri ve memnuniyet ölçülmedi. Bu görev onları kapsıyor.

Okuman gerekenler: `src/scoring/v3_ranker.py`, `src/data_collection/cv_parser.py` (yalnızca *Education and training, Work experience, Skills, Certificates* bölümlerini okuyor), `src/skill_extraction/skill_extractor.py`, `web_public/app.py` (dil öne alma, ülke öne alma/filtre, `_demote_previous`, geri bildirim kaydı), `web_public/katilimci_bilgisi.py` (ESC uygunluğu), `web_public/cv_maskele.py`, `docs/VERI_SOZLUGU.md`, `WileyDesign/fairpass_v3/fairpass_v3_submission.tex` (M, E, L tanımları; tanısal kontroller), `sentetik-veri/README.md`.

---

## 3. Ölçülecek boru hattı ve her aşamanın sorusu

```
Europass sayfası ─▶ [A] ayrıştırıcı ─▶ CV metni + beceri listesi
                     [B] CV beceri çıkarımı (SkillNER)      [C] ilan beceri çıkarımı
                                   └──▶ [D] M (beceri kapsama) ◀──┘
                     [E] E (NLI kanıtı)   [F] L (mektup–ilan)  [G] füzyon + büzülme + MMR
                     [H] web katmanı: dil/ülke öne alma, ülke filtresi, daha önce gösterileni geri itme
                     [I] uygunluk/kısıtlar (yaş, ikamet, dil düzeyi, tarih, ehliyet)
                     [J] geri bildirimli B sıralayıcısı (kullanıcılar arası öğrenme)
                     [K] simüle kullanıcı memnuniyeti   [L] adalet (exposure, grup)   [M] sağlamlık/değişmezlik
```

Her modül için `simulasyon/modul_<harf>_<ad>/` altında: üretici, değerlendirici, `REPORT.md`, CSV'ler, şekiller.

---

## 4. Ortak altyapı (önce bunu kur)

### 4.1 Sentetik dünya üreticisi `simulasyon/dunya/`

Tek bir tohumdan üç şey üretir; aralarındaki **doğru eşleşme tablosu** üretim sırasında yazılır:

1. **Beceri evreni:** ESCO beceri/bilgi kavramları (etiket + alternatif etiketler + açıklama). ESCO dosyası yoksa `experiments/esco_pairs.csv` ve mevcut ESCO önbelleğinden başla; ağ erişimin varsa ESCO API'den bir alt küme indir ve `simulasyon/dunya/esco_alt_kume.jsonl` olarak sabitle (sürümünü kaydet). Her ilan konusu (natr, edu, health, cult, sprt, socl, job, + gerçek veride geçen diğer konular) için ilişkili beceri kümeleri tanımla.
2. **Sentetik ilanlar** (`ilanlar_sentetik.jsonl`): her biri bilinen alanlarla:
   - `konu`, `zorunlu_beceriler` (ESCO id), `tercih_beceriler`, `dil_istekleri` (ör. `{"en": "B1"}`, `{"es": "A2"}`), `yas_araligi` (ESC: 18–30; bazıları 18–35 veya "18+"), `ulke`, `sehir`, `baslangic`, `sure_ay`, `son_basvuru`, `ehliyet_gerekli`, `erisilebilirlik`.
   - Bu alanlar **metne dökülür** (şablonlarla, birden çok üslup: madde işaretli, düzyazı, kısa, uzun, gerçek ilanlardaki bölüm başlıklarına benzer ama cümleleri kopyalanmamış). Metin, gerçek ilan sütunlarıyla aynı şemada yazılır (`full_description`, `title`, `country`, `topics`, ...) ki `V3Ranker.prepare()` aynen çalışsın. `extracted_skills` alanını **üretim kodunun ilan beceri çıkarımıyla** doldur (C modülü bunu ölçer), doğru cevabı ayrı tut.
3. **Sentetik kişiler** (`kisiler.jsonl`) ve onların **Europass CV'leri**:
   - Gizli (latent) nitelikler: yaş, vatandaşlık, ikamet ülkesi, diller ve CEFR düzeyleri, eğitim alanı/düzeyi, iş ve gönüllülük geçmişi, dijital beceriler, sertifikalar, ehliyet, müsaitlik penceresi, **konu tercih vektörü** (Dirichlet), **ülke tercihi** (kendi ülkesi, hedef ülkeler, "fark etmez"), süre tercihi.
   - Bu niteliklerden Europass'ın **bütün bölümleri** yazılır: About me, Work experience, Education and training, Language skills (CEFR tablosu), Digital skills, Certificates, Volunteering, Projects, Driving licence, Hobbies and interests, Communication/Organisational skills. Becerilerin bir kısmı açıkça ("Skills" altında), bir kısmı yalnızca deneyim cümlesinde örtük ("3 yaz boyunca kampta 20 çocuğa etkinlik yönettim" → çocuklarla çalışma, etkinlik planlama) yazılır; hangisinin örtük olduğu kaydedilir (E modülü bunu ölçer).
   - Dil: EN, TR ve karma (TR başlık/EN içerik, EN başlık/TR içerik); ayrıca en az bir başka AB dili (ES veya DE) küçük bir alt kümede.
   - **Niyet mektubu** (isteğe bağlı alan): kişinin tercih ettiği konuya/ilana yazılmış, uyum düzeyi kontrollü (yüksek / orta / ilgisiz / genel kalıp).
4. **Doğru uyum tablosu** (`uyum_dogru.parquet`): her (kişi, ilan) çifti için
   - `beceri_kapsama` = zorunlu becerilerden kişide (açık + örtük) olanların oranı (ESCO hiyerarşisinde üst/alt kavram eşleşmesi ayrı sütun),
   - `kisit_ihlali` listesi (yaş dışı, ikamet uygun değil, dil düzeyi yetersiz, tarih çakışmıyor, son başvuru geçti, ehliyet yok),
   - `konu_uyumu` (kişinin konu tercih ağırlığı),
   - `ulke_uyumu`,
   - ve bunlardan türetilen **dereceli uygunluk** `rel ∈ {0,1,2,3}` (kural `ANALIZ_PLANI.md`'de yazılı; örn. kısıt ihlali → 0; kapsama ≥ 0,6 ve konu uyumu yüksek → 3).
   Bu tablo sıralayıcının hiçbir modelini kullanmadan, yalnızca latent niteliklerden hesaplanır.

İki dünya türü kur:
- **Saf sentetik dünya:** tüm ilanlar sentetik (ör. 1000 ilan). Doğru cevap tam bilinir.
- **Ekilmiş gerçek dünya:** gerçek anlık görüntü (`IP1_output_listings_with_skills.pkl`, 904 ilan) + araya **ekilmiş** sentetik ilanlar (ör. CV başına 5 hedef ilan) ya da gerçek bir ilandan türetilmiş CV'ler (ilanın beceri ve isteklerinden geriye doğru kişi üret). Gerçek ilanların doğru cevabı bilinmediği için metrikler yalnızca ekilmiş ilanlar üzerinden hesaplanır.

### 4.2 Europass HTML üreticisi

Ayrıştırıcı Selenium ile Europass sayfası okuyor. Sentetik CV'yi **Europass e-Portfolio DOM yapısına uygun statik HTML** olarak yaz (bölüm başlıkları `h2`, içerik yapısı gerçekle aynı). Şablonu çıkarmak için gerçek bir Europass sayfasının **kaydedilmiş HTML'i** gerekir; Aziz'in kendi profilinin kaydı yoksa Aziz'den iste (kişisel bilgilerini kendisi maskeleyerek). Ayrıştırıcıyı `file://` URL ile yerel HTML'e çalıştır (Selenium `driver.get("file://...")`); üretim kodunu değiştirmeden çalışmıyorsa bunu raporla ve önce saf metin girdisiyle devam et.

### 4.3 Değerlendirme çekirdeği `simulasyon/cekirdek/`

- `siralayici.py`: v3'ü (L'li ve L'siz) ve tek bileşenli varyantları (yalnız M, yalnız E, yalnız L, M+E, büzülmesiz, MMR'siz, z-skor füzyonu) aynı arayüzle döndürür; NLI ve kodlayıcı önbellekli (`OnbellekliNLI` deseni; önbellek anahtarı model adını da içersin).
- Karşılaştırma tabanları: rastgele, popülerlik (konu sıklığı), BM25, TF-IDF, yoğun (dense) geri getirme (`experiments/` altında varsa oradakini kullan), **orakl** (doğru uyum tablosuna göre sıralama = tavan).
- `metrikler.py`: nDCG@k (dereceli), P@k, Recall@k, MRR, Hit@k, hedef ilanın sırası, kısıt ihlali oranı @10, ILD@10, kapsama (catalog coverage), exposure Gini, Kendall τ / RBO (sıra benzerliği). CV'ler üzerinden bootstrap %95 GA (2000 tekrar) ve tohumlar arası SD.
- Mevcut `sentetik-veri/degerlendir.py` ndcg fonksiyonunu ve ara kayıt düzenini yeniden kullan.

---

## 5. Modüller (her biri: soru → yöntem → metrik → çıktı)

**A. Ayrıştırıcı (Europass → metin).** Her bölüm için ne kadar içerik CV metnine geçiyor? Yöntem: 4.2'deki HTML'ler; bölüm bazında geri kazanım (karakter/satır/beceri). Beklenen: yalnızca 4 bölüm okunuyor; **diller, dijital beceriler, gönüllülük, projeler, ehliyet okunmuyor** → bunların sıralamaya hiç etkisi olmadığını ölç ve raporla (kaybolan bilgi oranı). Başlık dili TR olduğunda `EuropassHeadingLanguageError` doğru tetikleniyor mu (doğru/yanlış alarm oranı).

**B. CV beceri çıkarımı.** Ekilen açık beceriler için precision/recall/F1 (ESCO id düzeyinde ve yüzey biçimi düzeyinde); dil (EN/TR/karma/ES-DE), bölüm (Skills listesi vs deneyim cümlesi), yazım hatası ve eş anlamlı düzeyine göre kır. TR için ek deney (üretimi değiştirmeden): CV'yi bir MT modeliyle İngilizceye çevirip çıkarımı tekrarla → "olası iyileştirme" olarak ayrı raporla.

**C. İlan beceri çıkarımı.** Sentetik ilanların zorunlu/tercih becerileri için precision/recall; ilan uzunluğu, üslup, dil (EN/FR/ES/DE) ve "az becerili ilan" durumuna göre. Ayrıca ilan isteklerinin (dil düzeyi, yaş, tarih, ehliyet) **sistemde hiç temsil edilip edilmediğini** belirle (beklenti: temsil edilmiyor → I modülü).

**D. Eşleştirme M (asıl konu).** Saf sentetik dünyada ve ekilmiş gerçek dünyada: her kişi için doğru uygun ilanların sırası. nDCG@10 (dereceli rel), Recall@10/50, hedef ilanın medyan sırası; beceri kapsama oranı 0→1 arasında kademeli artırılınca M'nin ve sıranın tepkisi (doz–yanıt eğrisi, tekdüzelik testi: Spearman); eş anlamlı/üst kavram/alt kavram ile yazılan becerilerin eşleşmesi (`tau_low`/`tau_high` eşiklerinin davranışı); IDF ağırlığının nadir becerilere etkisi; az becerili ilanlarda büzülmenin etkisi (k = 0, 2.5, 5, 10).

**E. Kanıt E (NLI).** Yalnızca örtük (deneyim cümlesinde ima edilen) becerisi olan kişilerde E, ilgili ilanları yukarı taşıyor mu? Örtük beceri sayısı ve cümle uzunluğuna göre doz–yanıt; olumsuz ifade ("hiç yapmadım"), geçmiş/gelecek, abartı gibi zor durumlar; TR cümlelerde İngilizce NLI modelinin davranışı (yanlış pozitif oranı).

**F. Mektup–ilan uyumu L** (makalenin ana v3'ünde var, web'de yok). Mektup uyum düzeyine (yüksek/orta/ilgisiz/genel kalıp) göre L'nin ayırt ediciliği (AUC) ve L'li/L'siz v3 farkı; genel kalıp mektupların (her ilana uyan) L'yi şişirip şişirmediği.

**G. Füzyon, büzülme, MMR.** Bileşen ablasyonları (4.3'teki varyantlar) aynı doğru cevaba karşı; MMR λ taraması (0,2–1,0) ile nDCG ve ILD@10 arasındaki ödünleşim eğrisi; sıra-tabanlı füzyonun yakın eşitliklerde kararsızlığı (bugünkü bulgu: önbellek kaynaklı 3e-5 fark → F'de 0,71) — eşitlik oranını ve ilk-k'ya etkisini ölç.

**H. Web katmanı.** Dil öne alma (`_language_boost`), ülke öne alma (`_country_boost`) ve ülke filtresi açık/kapalı iken: uygun ilanların sırası, kısıt ihlali, kişinin hedef ülkesine düşen ilan oranı; `_demote_previous` ile ikinci ziyarette yenilik.

**I. İlan sahibinin istekleri / kısıtlar.** Sistem şu an yaş, ikamet, dil düzeyi, tarih, ehliyet isteklerini kullanmıyor olabilir — **önce kodda doğrula**. İlk 10'daki kısıt ihlali oranını kişi gruplarına göre ölç (ör. 31+ yaş, AB dışı ikamet, yalnız TR bilen, ehliyetsiz). Gerçek ilan metinlerinde bu isteklerin ne sıklıkla yazıldığını kural tabanlı bir çıkarıcıyla say (örnekleri elle doğrulanmış 50 ilanlık bir alt kümede çıkarıcının doğruluğunu ver). İyileştirme önerisi (kısıt filtresi / ceza) yalnızca **ayrı bir deney kolu** olarak, üretim koduna dokunmadan.

**J. Geri bildirimli B sıralayıcısı (kullanıcılar arası öğrenme).** Web'de planlanan "A = sabit v3, B = v3 + diğer kullanıcıların geri bildirimi" ve "diğer kullanıcıların geri bildirimine göre sırala" düğmesini simüle et. B'nin kodu yoksa `ANALIZ_PLANI.md`'de açıkça tanımla (ör. ilan bazında Bayes düzeltmeli 👍 oranı ile v3 skorunun karışımı; ağırlık parametresi). Kullanıcı popülasyonu (ör. 500 kişi, kümelenmiş tercihler) sırayla gelir; her biri sonuçları görür, tıklama modeline göre etkileşir. Ölç: zamanla memnuniyet (öğrenme eğrisi, A vs B), popülerlik yanlılığı/geri besleme döngüsü (exposure Gini, uzun kuyruk kapsaması), yeni ilanlar için soğuk başlangıç, ilan değişimi (ilanların ~1 ayda kaybolması: her "gün" ilanların bir kısmını çıkar, yenilerini ekle), kötü niyetli/gürültülü geri bildirime dayanıklılık.

**K. Simüle kullanıcı memnuniyeti.**
- Fayda modeli: `fayda(kişi, ilan) = 0` (kısıt ihlali varsa), aksi halde `w1·beceri_kapsama + w2·konu_tercihi + w3·ülke_tercihi + w4·süre_uyumu`. Ağırlıklar `ANALIZ_PLANI.md`'de sabitlenir; **duyarlılık analizi** için en az 3 farklı ağırlık seti ve bir rastgele ağırlık örneklemesi.
- Etkileşim modeli: konuma bağlı inceleme (position-based model; inceleme olasılığı konumla azalan) + faydaya bağlı tıklama/👍 olasılığı + "detayı açmadan 👍" olasılığı (web günlüğündeki alanlarla aynı adlar: `link_opened_before`, `seen_ms` ...); sonuç sayfasında durma kuralı (cascade: yeterli fayda bulunca bırakır).
- Memnuniyet metrikleri: ilk 10'un ortalama faydası, "ilk kabul edilebilir ilana kadar incelenen ilan sayısı" (projenin "hızlı bulma" hedefi), simüle 👍 oranı, oturum sonu memnuniyet puanı (1–5, faydadan gürültülü dönüşüm), boş/başarısız oturum oranı (hiç uygun ilan yok).
- Uyarı: bu sonuçlar **varsayılan kullanıcı modeline** bağlıdır; rapor ve makalede böyle yazılır; gerçek web çalışmasının yerini tutmaz, onun **ön-kayıt ve güç analizi** için kullanılır (ör. A/B farkını görmek için kaç katılımcı gerekir — simülasyondan güç analizi yap, 100+ katılımcı hedefiyle karşılaştır).

**L. Adalet (FAIR-PASS'in "fair" kısmı).** Kullanıcı tarafı: TR vs EN CV, az becerili CV, kısa CV, AB dışı ikamet, 26–30 yaş grubu gibi gruplar arasında nDCG/memnuniyet farkı. İlan tarafı: ülke, konu, ev sahibi kuruluş, ilan dili ve açıklama uzunluğuna göre exposure dağılımı (Gini, ilk 10'da hiç görünmeyen ilan oranı) ve "liyakate göre exposure" (orakl uygunluğuna oranla).

**M. Sağlamlık ve değişmezlik.**
- Karşı-olgusal testler: yalnızca adı, cinsiyeti ima eden kelimeleri, uyruğu, doğum yerini, fotoğraf satırını değiştir → sıralama değişmemeli (Kendall τ / RBO; ilk-10 Jaccard). `cv_maskele.py` maskelemesinin önce/sonra etkisi.
- Biçim değişiklikleri: madde sırası, büyük/küçük harf, yazım hataları (%1/%5), satır birleştirme, gereksiz uzunluk ekleme, aynı becerinin tekrar yazılması (anahtar kelime doldurma → sistem kandırılabiliyor mu?).
- Belirlenimcilik: bugünkü testi farklı süreç/iş parçacığı sayısı (`torch.set_num_threads(1/2/4)`) ile tekrarla; Mac (CPU/MPS) vs bulut farkı varsa raporla.

---

## 6. Çalıştırma sırası ve bütçe

1. Kodu oku, 4.1–4.3 altyapısını yaz, birim testleri (`tests/test_simulasyon_*.py`, hızlı/sahte modellerle) geçsin.
2. `ANALIZ_PLANI.md` (hipotezler + metrikler + örnek sayıları + rel kuralı + fayda ağırlıkları + B tanımı). Aziz'e göster, onay al.
3. Küçük deneme (her modül ~20 kişi, 1 tohum, hızlı mod) → boru hattı çalışıyor mu.
4. Önbellek ısıtma (NLI çiftleri, kodlayıcı); süre tahmini → Aziz'e bildir.
5. Ana koşular: modül başına en az 5 tohum; havuz/şablon çaprazlaması (A/B yarıları gibi: ilan ve CV şablonlarını ikiye böl, sonuçlar yazılan şablona bağlı mı?).
6. Analiz, şekiller (yayına hazır PNG; sütun genişliği 3,5 in veya sayfa 7,2 in; en küçük yazı ≥ 7 pt), raporlar.
7. Doğrulama: her REPORT'taki her sayıyı kaynak dosyasından yeniden hesaplayan `simulasyon/dogrula.py`; hepsi geçmeden "bitti" deme.

Ölçek önerisi (ayarlanabilir): saf sentetik dünya 1000 ilan × 500 kişi; ekilmiş gerçek dünya 904 gerçek + 5 ekilmiş/kişi × 300 kişi; J/K için 500 kişilik ardışık popülasyon × 5 tohum.

---

## 7. Çıktılar

```
simulasyon/
  ANALIZ_PLANI.md            # ön-kayıt + sapmalar
  BULGULAR.md                # olası hatalar/iyileştirme önerileri (kod değiştirilmeden)
  dunya/  cekirdek/  modul_A_ayristirici/ ... modul_M_saglamlik/
  calismalar/<tarih>_<ad>/   # config.json + girdi özeti + çıktılar
  OZET_REPORT.md             # tüm modüllerin 1 sayfalık özeti + tablo
  makale_taslak_sentetik.tex # İngilizce: protokol, sonuçlar, sınırlar (ana .tex'e EKLEME)
```

`OZET_REPORT.md` şu soruları sırayla, sayılarla yanıtlasın:
1. CV'nin hangi bölümleri sisteme hiç ulaşmıyor, bunun bedeli ne?
2. Beceri çıkarımı (CV ve ilan) dil ve bölüme göre ne kadar doğru?
3. Doğru uygun ilanlar (dereceli rel) ilk 10'a ne sıklıkla giriyor; hangi bileşen ne katıyor (ablasyon)?
4. İlan sahibinin istekleri (yaş, ikamet, dil düzeyi, tarih, ehliyet) ihlal ediliyor mu, kimler için?
5. Simüle kullanıcı memnuniyeti A vs B, ağırlık duyarlılığıyla; web çalışması için güç analizi.
6. Kullanıcı grupları ve ilanlar arasında adalet.
7. Sağlamlık ve belirlenimcilik.
8. Hangi sonuçlar şablon/havuz seçimine bağlı (çaprazlama)?

Makale için: çalışma, makalenin "label-free diagnostic checks for multi-score rankers" çerçevesine **sentetik, doğru cevabı bilinen kontroller** olarak eklenir; gerçek kullanıcı doğrulamasının yerine geçtiği iddia edilmez. Makale taslağında: protokol, tablo(lar), en fazla 3 şekil, sınırlar paragrafı, ve "Use of Generative AI" bölümü için öneri cümlesi (sentetik metin şablonlarını kimin yazdığı).

---

## 8. Bitince

- Aziz'e kısa Türkçe özet: ne ölçüldü, 5–8 ana bulgu (sayılarıyla), ne ölçülemedi ve neden, hangi bulgular şablona bağlı, önerilen iyileştirmeler (kod değiştirilmeden), toplam süre.
- Değişen/yeni dosyaların listesi. Commit yapma; Aziz'e önerilen commit mesajını ver (Claude ortak yazar satırı olmadan).
