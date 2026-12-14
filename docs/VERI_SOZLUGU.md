# FAIR-PASS web çalışması — veri sözlüğü (codebook)

> **Yaşayan doküman.** Yeni bir olay türü ya da alan eklendiğinde aynı commit'te burası da güncellenir.
> Kaynak kod: `web_public/event_log.py` (olay türleri), `web_public/app.py` (alanların yazıldığı yer),
> `web_public/disa_aktar.py` (dışa aktarım sütunları). Açık veri paylaşımında bu dosya veri setiyle birlikte verilir.

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| şema 1 | 2026-11 | İlk web sürümü: `time` saniye hassasiyetinde; `event_id`, `schema_version`, `app_commit` yok |
| şema 2 (ek 2) | 2026-12-04 | Ülke filtresi: `country_filter`, `filter` alanı (results_shown, oy, istemci olayları), `overall_rank` |
| şema 2 (ek) | 2026-12-04 | Ülke sorusu: `country_boost_choice`, `results_shown.view/trigger`, ilanlarda `country`, `view = v3_country` |
| şema 2 | 2026-12-04 | `event_id`, `schema_version`, `app_commit`, ms hassasiyetli UTC `time`; bekleme soruları (`participant_info`), sonuç sayfası etkileşimleri, `cv_rejected`, süre ayrımı (`queue_wait_sec` / `analysis_sec` / `total_sec`), CV dili ve dil önceliği, `consent_version`, bilinçli oy alanları |

## 1. Dosya biçimi

- Ham kayıt: `DATA_DIR/new/events_<YYYYMMDD>_<sunucu>.jsonl`, satır başına bir JSON olay, **yalnızca eklenir**
  (hiçbir satır güncellenmez/silinmez). HF Dataset yedeğinde `data/` altında.
- Analiz tabloları (CSV): `/admin/export` ya da `python web_public/disa_aktar.py` (§5).
- Zaman: UTC, ISO 8601, milisaniye, `Z` ekli (ör. `2026-12-04T10:15:30.123Z`). Şema 1 kayıtlarında saniye hassasiyeti ve `+00:00`.
- Boş/yanıtsız = `null`. İzin verilen değerlerin dışındaki her girdi sunucuda `null`'a çevrilir.

## 2. Her olayda bulunan alanlar

| Alan | Tip | Anlam |
|---|---|---|
| `time` | string (UTC) | Sunucunun olayı yazdığı an |
| `event_id` | 32 hex | Olayın benzersiz kimliği. İstemci olaylarında tarayıcı üretir (tekrar gönderimde çift kayıt ayıklanır) |
| `schema_version` | int | Kayıt şeması (şu an 2) |
| `kind` | string | Olay türü (§3, §4) |
| `server` | string | Sunucu örneğinin rastgele kimliği (yeniden başlatmada değişir) |
| `app_commit` | string | Çalışan kodun git commit'i (`-dirty` = commit'lenmemiş değişiklik var) |
| `session` | uuid | Analiz oturumu (bir CV analizi = bir oturum). `visit` ve oturumsuz `faq_question`'da yok |
| `visitor` | 32 hex | Tarayıcı çerezindeki rastgele ziyaretçi kimliği |
| `test` | bool | `?test=1` ile açılan deneme oturumu (analizlerden çıkarılır) |

## 3. Sunucu olayları

### `visit` — ana sayfa açıldı
`new_visitor` (bool, çerez yoktu), `source` (yönlendiren sitenin yalnızca alan adı).

### `analysis_started` — form gönderildi, analiz sıraya alındı
| Alan | Değerler | Anlam |
|---|---|---|
| `participant_code` | `ABC-123` | Katılımcı kodu (ziyaretleri bağlar, silme taleplerinde kullanılır) |
| `age_band` | `18-20`, `21-24`, `25-27`, `28-30`, `31+`, null | İsteğe bağlı. `31+` 2026-12-04'te eklendi (ESC uygunluğu için) |
| `gender` | `female`, `male`, `other`, null | İsteğe bağlı |
| `consent_version` | tarih | Onaylanan aydınlatma/onam metninin sürümü (`CONSENT_VERSION`) |
| `cv_consent` | bool | Maskelenmiş CV metni bu oturumda kaydedilecek mi (yeni Europass linki = true) |
| `cv_source` | `europass`, `previous` | Yeni link mi, önceki ziyaretin maskelenmiş metni mi |
| `returning`, `code_entered`, `code_found`, `prev_sessions` | | Geri dönen katılımcı bilgisi |
| `lang` | `tr`, `en` | Sitenin arayüz dili |
| `info_asked` | bool | Bekleme soruları gösterildi mi (kod daha önce cevapladıysa false) |

### `analysis_completed` / `analysis_error` / `cv_rejected` — analiz bitti
Süreler (hepsi saniye):

| Alan | Anlam |
|---|---|
| `queue_wait_sec` | Gönderim → analizin başlaması (sıra + sunucu ısınması) |
| `analysis_sec` (= `duration_sec`) | Saf hesaplama süresi |
| `total_sec` | Gönderim → analiz bitti (katılımcının sonuç sayfasından önce beklediği toplam süre) |

> **Arama süresi bu sürelere dahil değildir.** Arama süresi sonuç sayfası açıldığında başlar (§6).

| Alan | Anlam |
|---|---|
| `scoring` | Sıralayıcı sürümü: `v3_noL`; dil önceliği uygulandıysa `v3_noL+langboost` |
| `cv_lang` | CV metninin dili (ilanlarla aynı durak-kelime yöntemi; `en`, `tr`, `de`, … `unknown`) |
| `lang_boost` | CV İngilizce değil ve dil önceliği açık → true |
| `lang_boosted_count` | CV'nin dilinde yazılmış olup listenin başına alınan ilan sayısı |
| `cv_parse` | Ayrıştırıcının bulduğu **sayılar** (CV içeriği değil): `source`, `h2_count`, `english_h2_count`, `sections_found` (0–4: eğitim, iş, beceri, sertifika), `education_lines`, `work_lines`, `skill_items`, `certificate_lines`, `lines` |
| `total_projects`, `relevant_project` | Sıralanan ilan sayısı, "tümünü göster"deki ilan sayısı (≤100) |
| `demoted`, `liked_before` | Geri dönen katılımcının önceki 👎 ile sona alınan / önceki 👍 ilan sayısı |
| `stage`, `error_type` | (yalnızca hata) hangi aşamada, hangi istisna türü. Hata metni **kaydedilmez** |
| `reason` | (yalnızca `cv_rejected`) bkz. §7 |

### `results_viewed` — sonuç sayfası ilk kez açıldı
Ek alan yok. **Arama süresinin sunucu tarafındaki başlangıcı.**

### `results_shown` — katılımcıya gösterilen liste (sonuç sayfası ilk açılışta, bir kez)
`listings`: liste; her öğe: `section` (`top10` / `all_relevant`), `rank` (gösterilen sıra), `v3_rank` (dil önceliğinden
önceki sıralayıcı sırası), `project_id`, `link`, `lang` (ilanın dili), `previous_vote`, 11 skor sütunu (§5.3).
`listings_count`, `scoring`, `demoted`, `filter` (ülke filtresi; `[]` = yok), `view` (`v3` = sıralayıcının listesi; `v3_country` = katılımcının isteğiyle
CV dilinin ülkesindeki ilanlar başa alınmış liste), `trigger` (`first_view` / `country_boost` / `country_filter`). Liste öğelerinde ayrıca `overall_rank`. Her listede ilan başına
ayrıca `country` (ilanın ülke kodu, Youth Portal biçimi: Yunanistan = `EL`). Aynı oturumda her görünüm en fazla bir kez kaydedilir.

### `country_filter` — "Gitmek istediğin belirli bir ülke var mı?" filtresi
Sonuç sayfasında katılımcı bir ya da birkaç ülke seçer; yalnızca o ülkelerdeki ilanlar, o anki görünümün (`v3` /
`v3_country`) sırası korunarak gösterilir. Seçilebilen ülkeler: sıralanan listede ilanı olanlar.
`countries` (seçilen kodlar; `[]` = filtre kaldırıldı), `from_countries` (önceki filtre), `matching_count`
(filtreye uyan ilan sayısı), `view`.

Filtre açıkken gösterilen listelerde `rank` = filtrelenmiş listedeki sıra, `overall_rank` = görünümdeki genel sıra.
`results_shown` her farklı (görünüm, filtre) için bir kez kaydedilir (`trigger = country_filter`). Filtre, katılımcının
tercihidir: sıralayıcı karşılaştırmasında filtreli listeler ayrı tutulmalı (`filter` boş olan satırlar = sistemin listesi).

### `country_boost_choice` — "Konumu <ülke> olan ilanları başa alalım mı?" cevabı
Yalnızca CV İngilizce değilse ve o dilin ülkesinde ilan varsa sorulur (tr → TR, de → DE/AT, fr → FR/BE/LU …,
eşleme `app.py` `LANG_COUNTRIES`). `apply` (bool), `first_choice` (ilk cevap mı; sonrakiler geri al / yeniden uygula),
`from_view`, `to_view`, `cv_lang`, `countries`, `moved_count` (başa alınan ilan sayısı).

### `project_feedback` — 👍 / 👎
| Alan | Anlam |
|---|---|
| `vote_type` | `positive` / `negative` |
| `project_id`, `project_link`, `rank`, `section` | Oylanan ilan ve konumu |
| `m_score`, `s_score`, `r_score`, `final_score` | Gösterilen skorlar (`s_score` v3_noL'de boş) |
| `link_opened_before` | Oydan önce bu ilanın linki açıldı mı (**bilinçli oy**) |
| `seen_ms` | Kartın ekranda (≥%50 görünür, sekme açıkken) kaldığı toplam süre |
| `ms_since_last_interaction` | Bu kartla son etkileşimden (link/oy) bu oya kadar geçen süre; yoksa null |
| `page_active_ms` | Sonuç sayfası açılışından bu oya kadar **sekmenin görünür olduğu** süre |
| `filter`, `country`, `overall_rank` | Oy anındaki ülke filtresi, ilanın ülkesi, görünümdeki genel sırası |
| `view` | Oy verildiğinde ekrandaki sıralama: `v3` ya da `v3_country` (geri bildirimli sıralama eklenince genişleyecek) |

### `participant_info` — bekleme sırasında isteğe bağlı sorular (oturum başına en fazla bir kez)
| Alan | Değerler |
|---|---|
| `citizenship`, `residence` | ISO 3166-1 alfa-2 (AB-27 + `TR`, `MK`, `IS`, `LI`, `NO`), `OTHER`, null |
| `english_level` | `A1`…`C2`, `native`, null (kendi değerlendirmesi) |
| `education` | `secondary`, `bachelor_student`, `bachelor`, `master_phd`, `other`, null |
| `volunteering_experience` | `never`, `local`, `esc_or_abroad`, null |
| `esc_registered` | `registered`, `not_registered`, `dont_know`, null |
| `heard_from` | `friend`, `university`, `social_media`, `ngo`, `other`, null |
| `age_band` | `analysis_started`'tan kopya |
| `esc_eligible` | true / false / null — §8 kuralı |
| `esc_reasons` | `age_over_30`, `residence_outside_programme_countries`, `unknown` |
| `answered_during` | Cevap verildiğinde analizin durumu (`queued`, `processing`, `completed`, `rejected`) |
| `participant_code` | Kod (sonraki ziyarette tekrar sorulmaması için) |

### `survey` — kısa anket
`liked`, `had_problem` (bool/null), `process` (`positive`/`neutral`/`negative`), `problem_types`
(`slow`, `error`, `irrelevant`, `interface`, `cv_link`, `other`), `comment` (≤1000 karakter, e-posta ve linkler maskeli),
`analysis_status`, `page` (`result` / `error`).

### `faq_question` — yardım kutusu
`sonuc` (`eslesti`, `eslesmedi`, `kapsam_disi` …), `faq_id`, `skor`, `fark`, `dil`. **Soru metni kaydedilmez.**

### `cv_text` — maskelenmiş CV metni (yalnızca `cv_consent=true`)
`text` (adlar, e-postalar, telefonlar, linkler etiketlenmiş), `masked` (her etiketten kaç tane). Dışa aktarımda
yalnızca `cv=1` ile; **paylaşılmaz**.

## 4. İstemci olayları (sonuç sayfası, `/api/events`)

Tarayıcı `navigator.sendBeacon` ile toplu gönderir; sunucu yalnızca aşağıdaki türleri ve alanları kabul eder.
**Klavye girdisi, yazılan metin ve tuş zamanlaması hiçbir olayda yoktur.**

Ortak: `view` (`v3` / `v3_country`, sayfa açıkken ekrandaki sıralama), `filter` (ülke filtresi), `client_ts` (tarayıcı saati, ms epoch — sunucu saatiyle karşılaştırırken saat farkına dikkat), `active_ms`
(sayfa açıldığından beri sekmenin görünür olduğu süre), `page` (`results`), `view` (`v3`).

| Tür | Ek alanlar | Ne zaman |
|---|---|---|
| `page_opened` | `device` (`mobile` <600px, `tablet` <1024px, `desktop`), `viewport_w` | Sayfa yüklendi |
| `listing_seen` | `listing_id`, `rank`, `overall_rank`, `section` | Kart sekme açıkken toplam ≥1 s, en az %50 görünür kaldı (kart ve bölüm başına bir kez) |
| `listing_link_opened` | `listing_id`, `rank`, `overall_rank`, `section` | "Proje ayrıntılarını gör" tıklandı (Youth Portal yeni sekmede) |
| `show_all_toggled` | `to` (`all` / `top10`) | "Tümünü göster" düğmesi |
| `tab_hidden` / `tab_visible` | — | Sekme arka plana gitti / döndü. Link açıldıktan sonraki `tab_hidden`→`tab_visible` arası ≈ ilanı okuma süresi |
| `scroll_depth` | `depth_pct` (0–100), `max_rank_seen` | Sayfadan çıkarken, ulaşılan en derin nokta |
| `page_left` | — | Sayfadan çıkış (`pagehide`) |

## 5. Dışa aktarım (zip)

### 5.1 `oturumlar.csv` — bir satır = bir analiz
Kimlik ve onam: `participant_code`, `session`, `test`, `started`, `consent_version`, `site_lang`, `returning`, `prev_sessions`.
Demografi ve bekleme soruları: `age_band`, `gender`, `citizenship`, `residence`, `english_level`, `education`,
`volunteering_experience`, `esc_registered`, `heard_from`, `esc_eligible`.
Analiz: `cv_consent`, `status` (`completed` / `error` / `rejected`), `rejected_reason`, `scoring`, `cv_lang`, `lang_boost`,
`lang_boosted_count`, `country_first_answer` (ülke sorusuna ilk cevap), `country_final_view` (son görünüm),
`country_changes`, `first_filter`, `last_filter`, `filter_changes`, `cv_sections_found`, `cv_lines`, `queue_wait_sec`, `analysis_sec`, `total_wait_sec`, `results_after_sec`
(analiz başlangıcı → sonuç sayfası, saniye; sunucu saatleri).
Sonuç sayfası: `device`, `first_link_active_sec`, `first_vote_active_sec`, `results_active_sec`, `listings_seen`,
`links_opened`, `votes_after_link`, `tab_hidden_count`, `show_all_opened`, `max_scroll_pct`.
Diğer: `total_projects`, `listings_shown`, `demoted`, `liked_before`, `votes_up`, `votes_down`, `faq_questions`, anket alanları,
`cv_text_saved`, `error_stage`.

### 5.2 `katilimcilar.csv` — bir satır = bir katılımcı kodu
İlk/son analiz, analiz ve tamamlanan sayısı, yaş/cinsiyet (ilk oturum), oy toplamları, SSS sayısı, ilk/son anket,
bekleme soruları (her alan için son verilen null olmayan cevap).

### 5.3 `gosterilen_ilanlar.csv` — bir satır = bir analizde gösterilen bir ilan
`view`, `filter`, `section`, `rank`, `overall_rank`, `v3_rank`, `project_id`, `link`, `lang`, `country`, `previous_vote`, skorlar, `seen` (`listing_seen` oldu mu),
`link_opened`, `vote` (son oy), `vote_after_link` (oy, link açıldıktan sonra mı verildi).

Skor sütunları (v3_noL): `M_Score_Raw` = `M_Score` (IDF ağırlıklı yumuşak beceri kapsama, medyana büzülmüş, 0–100);
`R_Score_Raw` = `R_Score` (CV'de NLI kanıtı, büzülmüş, 0–100); `*_Normalized` (yüzdelik sıra); `Final_Score` = `Fair_Score`
(0,5·M + 0,2·E yüzdelik füzyonu, ağırlıklar normalize); `S_*` boş (mektup skoru kullanılmıyor). Sıra: ilk 20 MMR (λ=0,7),
sonra Final sırası; CV İngilizce değilse dil önceliği MMR'den **sonra** uygulanır (`v3_rank` önceki sırayı tutar).

## 6. Türetilmiş metrik tanımları

| Metrik | Tanım |
|---|---|
| Bekleme süresi | `total_sec` (sıra + analiz); arama süresine **sayılmaz** |
| Arama süresi (aktif) | Sonuç sayfası açılışından ilk bilinçli 👍'ye kadar `page_active_ms`; ikincil: ilk link (`first_link_active_sec`), ilk oy (`first_vote_active_sec`) |
| Bilinçli oy | `link_opened_before = true` olan oy |
| Bilinçli oy oranı | bilinçli oy / tüm oylar |
| Gösterilme (impression) | `listing_seen` |
| Konum yanlılığı | `rank`'e göre `listing_seen`, link ve oy oranları |

> Birincil metrik ve analiz planı `docs/` altındaki analiz planı dokümanında kesinleşecek (henüz açık karar).

## 7. Bilinen durumlar ve hata kodları

Kullanıcıya gösterilen her durum için yardım kutusunda (ai/faq.yaml) bir madde var.

| Durum | Kayıt | Kullanıcı ne görür | SSS maddesi |
|---|---|---|---|
| Europass bölüm başlıkları İngilizce değil | `cv_rejected`, `reason=europass_headings_not_english` | Öneri yok; İngilizce sürüm için adımlar | `europass_baslik_dili` |
| CV içeriği İngilizce değil (başlıklar İngilizce) | `analysis_completed`, `lang_boost=true` | Liste + uyarı; o dildeki ilanlar başta; o dilin ülkesinde ilan varsa "başa alalım mı?" sorusu (`country_boost_choice`) | `cv_dili_uyari` |
| ESC koşullarına uymayan cevap | `participant_info.esc_eligible=false` | Liste + bilgi notu | `esc_uygunluk` |
| Sıra dolu | (olay yok) HTTP 503 | "Sırada çok fazla analiz var" | `analiz_suresi` |
| Çok fazla istek | (olay yok) HTTP 429 | "Biraz bekleyip tekrar dene" | — |
| Analiz hatası | `analysis_error` (`stage`, `error_type`) | Genel hata mesajı + kısa anket | `hata` |

## 8. ESC uygunluk kuralı (`web_public/katilimci_bilgisi.py`)

Kaynak: youth.europa.eu/solidarity/faq/3 (2026-12-04'te kontrol edildi). Gönüllülük: faaliyetin başlangıcında 18–30 yaş
(insani yardımda 18–35) ve bir AB üye ülkesinde, Kuzey Makedonya'da, Türkiye'de, Lihtenştayn'da, İzlanda'da ya da Norveç'te
**yasal ikamet**. `esc_eligible = false` → `age_band = 31+` ya da `residence = OTHER`; `true` → ikisi de biliniyor ve uygun;
aksi `null`. Vatandaşlık kurala girmez, analiz için tutulur. Kural değişirse burayı ve kodu birlikte güncelle.

## 9. Kaydedilmeyenler

Europass linki, ad, e-posta, telefon, IP adresi (yalnızca hız sınırı için ≤10 dk bellekte), klavye girdisi/tuş zamanlaması,
yardım kutusuna yazılan soru metni, hata mesajlarının metni.
