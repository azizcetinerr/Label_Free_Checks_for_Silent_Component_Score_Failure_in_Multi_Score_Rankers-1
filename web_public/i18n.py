"""TR/EN arayüz metinleri.

Dil seçimi: ?lang=tr|en  →  fp_dil çerezi  →  tarayıcının Accept-Language başlığı  →  İngilizce.
Şablonlarda {{ t('anahtar') }}, JavaScript'te L('anahtar', {degisken: ...}) kullanılır.
Yeni metin eklerken her iki dili de yaz; eksik çeviri test_i18n ile yakalanır.
"""
import re

DILLER = ('tr', 'en')
DIL_COOKIE = 'fp_dil'

# anahtar: (Türkçe, English). {ad} biçimindeki yer tutucular JS'teki L() ve Python'daki t() ile doldurulur.
METIN = {
    # --- ortak -------------------------------------------------------------------------------
    'page_title': ('FAIR-PASS · Europass ile gönüllülük eşleştirme', 'FAIR-PASS · Europass-based volunteer matching'),
    'results_page_title': ('Sonuçlar · FAIR-PASS', 'Results · FAIR-PASS'),
    'footer': ('FAIR-PASS · Europass tabanlı adil gönüllülük eşleştirme', 'FAIR-PASS · Europass-based fair volunteer matching'),
    'switch_to': ('English', 'Türkçe'),

    # --- giriş sayfası -----------------------------------------------------------------------
    'h1': ('🎯 CV Eşleştirme Sistemi', '🎯 CV Matching System'),
    'subtitle': ('Europass CV linkini gir, sana en uygun gönüllülük projelerini bulalım',
                 'Enter your Europass CV link and we will find the projects that suit you best'),
    'first_visit': ('İlk ziyaretin mi?', 'Is this your first visit?'),
    'yes_first': ('Evet, ilk kez geliyorum', 'Yes, first time'),
    'no_before': ('Hayır, daha önce geldim', 'No, I have been here before'),
    'code_placeholder': ('Katılımcı kodun, ör. K7F-29Q', 'Your participant code, e.g. K7F-29Q'),
    'code_help': ('Kodunla gelirsen, geçen sefer 👎 verdiğin projeler yeni listenin sonuna iner.',
                  'With your code, projects you marked 👎 last time are moved to the end of your new list.'),
    'what_do': ('Ne yapmak istersin?', 'What would you like to do?'),
    'reuse': ('Önceki CV\'mle listemi yenile', 'Refresh my list with my previous CV'),
    'update': ('Bilgilerimi güncelle (Europass linkimi yeniden gireceğim)', 'Update my information (enter my Europass link again)'),
    'cv_link_label': ('Europass CV linki', 'Europass CV link'),
    'cv_link_help': ('Europass CV\'nin paylaşım linkini buraya yapıştır.', 'Paste the sharing link of your Europass CV here.'),
    'example_link': ('Örnek link biçimi', 'Example link format'),
    'no_europass': ('Europass hesabın yok mu? Ücretsiz oluştur →', 'No Europass account? Create one for free →'),
    'age_label': ('Yaş aralığı (isteğe bağlı)', 'Age range (optional)'),
    'gender_label': ('Cinsiyet (isteğe bağlı)', 'Gender (optional)'),
    'prefer_not': ('Belirtmek istemiyorum', 'Prefer not to say'),
    'female': ('Kadın', 'Female'),
    'male': ('Erkek', 'Male'),
    'other': ('Diğer', 'Other'),
    'required': ('Zorunlu', 'Required'),
    'consent_main': (
        'Araştırmaya gönüllü olarak katılmayı ve aşağıda özetlenen verilerin yalnızca araştırma amacıyla '
        'işlenmesini kabul ediyorum. Europass linkim <b>saklanmaz</b>; kullanımım adım, e-postam ya da IP adresim '
        'olmadan <b>rastgele bir kodla</b> kaydedilir.',
        'I voluntarily agree to take part in the research and to the data summarised below being processed for '
        'research purposes only. My Europass link is <b>not stored</b>; my use of the site is recorded under a '
        '<b>random code</b>, without my name, e-mail or IP address.'),
    'details': ('Hangi veriler kaydediliyor?', 'What is recorded?'),
    'consent_details': (
        'Kaydedilenler: (1) CV metnimin bir kopyası — kişi adları, e-posta adresleri, telefon numaraları ve linkler '
        'saklanmadan önce otomatik olarak silinir; tekrar geldiğimde "önceki CV\'mle listemi yenile" seçeneği de '
        'bu metinle çalışır. (2) İsteğe bağlı yaş aralığım ve cinsiyetim; analiz sürerken isteğe bağlı olarak '
        'cevapladığım sorular (vatandaşlık ve yaşadığım ülke, İngilizce seviyem, öğrenim durumum, gönüllülük '
        'deneyimim, siteyi nereden duyduğum). (3) Rastgele bir tarayıcı kimliği, katılımcı kodu ve dil tercihi '
        '(çerezler). (4) Analizin ve sırada bekleme süresi, bana gösterilen ilan listesi ve skorları, verdiğim 👍/👎 '
        'oyları, sonuç sayfasındaki tıklamalarım ve sayfalarda geçirdiğim süre (hangi ilanların ekranda göründüğü, '
        'hangi ilan linkini açtığım), anket cevaplarım, yardım kutusuna sorduğum soruların hangi cevapla eşleştiği '
        '(soru metni değil) ve siteye hangi siteden geldiğim (yalnızca alan adı). Klavyeden yazdıklarım, adım, '
        'e-postam, telefonum, IP adresim ve Europass linkim kaydedilmez. Katılım gönüllüdür; sayfayı istediğim an kapatabilir, katılımcı kodumla '
        'verilerimin silinmesini isteyebilirim. Veriler kamuyla yalnızca kimliksizleştirilmiş olarak paylaşılır; '
        'CV metinleri paylaşılmaz.',
        'Recorded: (1) a copy of my CV text — person names, e-mail addresses, phone numbers and links are removed '
        'automatically before it is stored; when I come back, "refresh my list with my previous CV" also works with '
        'this text. (2) My optional age range and gender, and the optional questions I answer while the analysis '
        'runs (citizenship and country of residence, English level, education, volunteering experience, where I '
        'heard about the site). (3) A random browser ID, participant code and language choice (cookies). (4) How '
        'long the analysis and the queue took, the listings and scores shown to me, the 👍/👎 votes I give, my '
        'clicks and time spent on the results page (which listings appeared on screen, which listing links I '
        'opened), my survey answers, which help-box answer my questions matched (not the question text) and which '
        'site I came from (domain only). What I type on the keyboard, my name, e-mail, phone number, IP address '
        'and Europass link are not recorded. '
        'Participation is voluntary; I can close the page at any time and ask for my data to be deleted with my '
        'participant code. Data are shared publicly only in de-identified form; CV texts are not shared.'),
    'adult': ('18 yaşında veya daha büyüğüm.', 'I am 18 or older.'),
    'kvkk_pre': ('Bu uygulamayı kullanarak ', 'By using this application you are deemed to have accepted the '),
    'kvkk_link': ('KVKK Aydınlatma Metni', 'Privacy Notice (KVKK)'),
    'kvkk_post': ('\'ni onaylamış sayılırsınız.', '.'),
    'kvkk_title': ('Kişisel Verilerin Korunması Kanunu (KVKK) Aydınlatma Metni', 'Privacy Notice under the Turkish Personal Data Protection Law (KVKK)'),
    'close': ('Kapat', 'Close'),
    'analyze': ('Analiz et', 'Analyze'),
    'preparing': ('Hazırlanıyor...', 'Preparing...'),

    # --- SSS kutusu --------------------------------------------------------------------------
    'faq_summary': ('Bir sorun mu var?', 'Have a question?'),
    'faq_placeholder': ('Ör. Europass ücretsiz mi?', 'e.g. Is Europass free?'),
    'faq_ask': ('Sor', 'Ask'),
    'faq_note': ('Kişisel bilgi yazma. Bu asistan yalnızca süreç hakkındaki soruları cevaplar.',
                 'Do not enter personal information. This assistant only answers questions about the process.'),
    'faq_all': ('Tüm sık sorulan sorular', 'All frequently asked questions'),
    'faq_link_text': (' → Tüm sorular', ' → All questions'),
    'faq_error': ('Şu an cevap verilemiyor.', 'Cannot answer right now.'),
    'faq_title': ('Sık sorulan sorular', 'Frequently asked questions'),
    'home': ('← Ana sayfa', '← Home'),

    # --- giriş sayfası JS --------------------------------------------------------------------
    'code_format': ('Kod biçimi: üç karakter, tire, üç karakter (ör. K7F-29Q).',
                    'Code format: three characters, a dash, three characters (e.g. K7F-29Q).'),
    'welcome_back': ('✓ Tekrar hoş geldin.', '✓ Welcome back.'),
    'code_not_found': ('Kod bulunamadı. Kontrol et ya da "Evet, ilk kez geliyorum"u seç.',
                       'Code not found. Check it, or choose "Yes, first time".'),
    'reuse_unavailable': ('Önceki CV\'nle yenileme yapılamıyor, çünkü geçen sefer CV metnin saklanmadı. Lütfen Europass linkini gir.',
                          'Refreshing with your previous CV is not available, because your CV text was not kept last time. Please enter your Europass link.'),
    'analyses_so_far': ('Şimdiye kadar {n} analiz yapıldı', '{n} analyses so far'),
    'elapsed_ms': ('Geçen süre: {m} dakika {s} saniye', 'Elapsed time: {m} minutes {s} seconds'),
    'elapsed_s': ('Geçen süre: {s} saniye', 'Elapsed time: {s} seconds'),
    'dur_ms': ('{m} dakika {s} saniye', '{m} minutes {s} seconds'),
    'dur_s': ('{s} saniye', '{s} seconds'),
    'too_long': ('Analiz çok uzun sürdü (60 dakika). Sayfayı yenileyip tekrar dene.',
                 'The analysis took too long (60 minutes). Please refresh the page and try again.'),
    'done': ('Analiz tamamlandı! ({time}) Sonuçlar yükleniyor...', 'Analysis completed! ({time}) Loading the results...'),
    'notif_done_title': ('CV analizi tamamlandı! 🎉', 'CV analysis completed! 🎉'),
    'notif_done_body': ('Analiz {time} sürdü. Sonuçları görmek için tıkla.', 'The analysis completed in {time}. Click to see the results.'),
    'generic_error': ('Bir hata oluştu. Lütfen tekrar dene.', 'An error occurred. Please try again.'),
    'notif_err_title': ('CV analizinde hata ❌', 'CV analysis error ❌'),
    'err_code': ('Geçerli bir katılımcı kodu gir ya da "Evet, ilk kez geliyorum"u seç.',
                 'Please enter a valid participant code, or choose "Yes, first time".'),
    'err_link': ('Lütfen bir CV linki gir.', 'Please enter a CV link.'),
    'err_consent': ('Devam etmek için bilgilendirme metnini kabul etmelisin.', 'Please accept the information notice to continue.'),
    'err_adult': ('Bu çalışma 18 yaş ve üstü katılımcılara açıktır.', 'This study is open to participants aged 18 or over.'),
    'sending_prev': ('Önceki verilerin bulundu, istek gönderiliyor...', 'Your previous data was found, sending the request...'),
    'sending': ('İstek gönderiliyor...', 'Sending the request...'),
    'sending_btn': ('Gönderiliyor...', 'Sending...'),
    'started': ('CV analizi başladı! Arka planda çalışıyor...', 'CV analysis started! Running in the background...'),
    'notif_start_title': ('CV analizi başladı 🚀', 'CV analysis started 🚀'),
    'notif_start_body': ('Analiz arka planda çalışıyor. Bitince haber vereceğiz.', 'The analysis is running in the background. You will be notified when it completes.'),

    # --- sonuç sayfası -----------------------------------------------------------------------
    'new_analysis': ('← Yeni analiz', '← New analysis'),
    'results_h1': ('🎯 Analiz Sonuçları', '🎯 Analysis Results'),
    'analyzed': ('{n} proje incelendi', '{n} projects analyzed'),
    'm_card': ('M (Beceri eşleşmesi)', 'M (Skill match)'),
    's_card': ('S Skoru (Samimiyet)', 'S Score (Sincerity)'),
    'r_card': ('E (CV\'de kanıt)', 'E (Evidence in CV)'),
    'final_card': ('Final (sıra yüzdeliği)', 'Final (percentile)'),
    'score_help': ('M: ilanın istediği becerilerin CV\'ndeki becerilerle ne kadar karşılandığı. E: CV metninin bu becerilere sahip olduğunu ne kadar desteklediği. Final: ikisinin birleşik sıra yüzdeliği (100 = en uygun). Hepsi 0–100.', 'M: how well the skills the listing asks for are covered by the skills in your CV. E: how strongly your CV text supports having those skills. Final: their combined percentile rank (100 = best fit). All 0–100.'),
    'top10': ('🏆 En Uygun Projeler (İlk 10)', '🏆 Best-Matching Projects (Top 10)'),
    'prev_neg': ('Geçen sefer bunu uygun bulmadığını işaretledin, bu yüzden aşağı taşındı.',
                 'You marked this as not relevant last time, so it was moved down.'),
    'prev_pos': ('👍 Geçen sefer bunu beğenmiştin.', '👍 You liked this last time.'),
    'view_details': ('Proje ayrıntılarını gör →', 'View project details →'),
    'suitable': ('👍 Uygun', '👍 Suitable'),
    'not_suitable': ('👎 Uygun değil', '👎 Not suitable'),
    'suitable_title': ('Bu proje bana uygun', 'This project is suitable'),
    'not_suitable_title': ('Bu proje bana uygun değil', 'This project is not suitable'),
    'suitable_done': ('✅ Uygun', '✅ Suitable'),
    'not_suitable_done': ('❌ Uygun değil', '❌ Not suitable'),
    'no_results': ('Sonuç bulunamadı.', 'No results found.'),
    'show_all': ('📋 İlgili tüm projeleri göster ({n} proje)', '📋 Show all relevant projects ({n} projects)'),
    'show_all_plain': ('📋 İlgili tüm projeleri göster', '📋 Show all relevant projects'),
    'back_top10': ('⬆️ İlk 10\'a dön', '⬆️ Back to the top 10'),
    'vote_hint': ('💡 Önerilen projeleri <b>👍 / 👎</b> düğmeleriyle değerlendirmen araştırmamız için çok değerli.',
                  '💡 Rating the recommended projects with the <b>👍 / 👎</b> buttons is very valuable for our research.'),
    'your_code': ('Katılımcı kodun:', 'Your participant code:'),
    'save_code': ('Bu kodu sakla. Tekrar gelirsen gir; verilerinin silinmesini istemek için de kullanabilirsin.',
                  'Save this code. Enter it if you come back, or use it to ask us to delete your data.'),
    'fb_sending': ('⏳ Gönderiliyor...', '⏳ Sending...'),
    'fb_saved': ('Geri bildirimin kaydedildi. Teşekkürler!', 'Your feedback has been saved. Thank you!'),
    'fb_failed': ('Geri bildirim gönderilemedi: ', 'Feedback could not be sent: '),
    'try_again': ('Lütfen tekrar dene.', 'Please try again.'),

    # --- anket -------------------------------------------------------------------------------
    'sv_title': ('📝 Kısa geri bildirim (10 saniye)', '📝 Quick feedback (10 seconds)'),
    'sv_sub': ('Cevapların anonim kaydedilir ve araştırmamızda yalnızca toplu sayılar olarak kullanılır.',
               'Your answers are recorded anonymously and used in our research only as aggregate numbers.'),
    'sv_q1': ('1. Sistemi beğendin mi?', '1. Did you like the system?'),
    'sv_liked': ('👍 Evet, beğendim', '👍 Yes, I liked it'),
    'sv_no': ('👎 Hayır', '👎 No'),
    'sv_q2': ('2. Kullanırken bir sorun yaşadın mı?', '2. Did you have any problems while using it?'),
    'sv_no_problem': ('✅ Hayır, sorunsuz çalıştı', '✅ No, it worked fine'),
    'sv_had_problem': ('⚠️ Evet, sorun yaşadım', '⚠️ Yes, I had a problem'),
    'sv_kind': ('Nasıl bir sorun? (birden fazla seçebilirsin)', 'What kind of problem? (you can select more than one)'),
    'sv_p_slow': ('Analiz çok uzun sürdü', 'The analysis took too long'),
    'sv_p_error': ('Hata aldım / analiz tamamlanmadı', 'I got an error / the analysis did not complete'),
    'sv_p_irrelevant': ('Önerilen projeler profilimle alakasızdı', 'The recommended projects were irrelevant to my profile'),
    'sv_p_interface': ('Arayüzü anlamakta zorlandım', 'I found the interface hard to understand'),
    'sv_p_cv_link': ('Europass CV linkini bulmakta/girmekte sorun yaşadım', 'Problem finding/entering the Europass CV link'),
    'sv_p_other': ('Diğer', 'Other'),
    'sv_q3': ('3. Genel olarak bu süreç senin için olumlu geçti mi?', '3. Overall, was this process a positive experience for you?'),
    'sv_pos': ('😊 Evet, olumlu', '😊 Yes, positive'),
    'sv_neutral': ('😐 Emin değilim', '😐 Not sure'),
    'sv_neg': ('🙁 Hayır', '🙁 No'),
    'sv_add': ('Eklemek istediğin bir şey (isteğe bağlı)', 'Anything you want to add (optional)'),
    'sv_placeholder': ('Öneriler, sorunun ayrıntıları vb. Lütfen kişisel bilgi yazma.',
                       'Suggestions, problem details, etc. Please do not write personal information.'),
    'sv_submit': ('Gönder', 'Submit'),
    'sv_thanks': ('🙏 Teşekkürler! Geri bildirimin kaydedildi.', '🙏 Thank you! Your feedback has been saved.'),
    'sv_retry': ('Tekrar dene', 'Try again'),
    'sv_failed': ('Gönderilemedi: ', 'Could not be sent: '),

    # --- sunucu mesajları --------------------------------------------------------------------
    'srv_code_not_found': ('Katılımcı kodu bulunamadı. Kontrol et ya da yeni katılımcı olarak devam et.',
                           'Participant code not found. Check it, or continue as a new participant.'),
    'srv_prev_cv_missing': ('Önceki CV metnin bulunamadı. Lütfen Europass linkini gir.',
                            'Your previous CV text is not available. Please enter your Europass link.'),
    'srv_cv_required': ('CV linki gerekli.', 'A CV link is required.'),
    'srv_bad_link': ('Lütfen europa.eu/europass ile başlayan Europass paylaşım linkini gir.',
                     'Please enter your Europass sharing link starting with europa.eu/europass.'),
    'srv_consent': ('Devam etmek için bilgilendirme metnini kabul etmelisin.', 'You need to accept the information notice to continue.'),
    'srv_adult': ('Bu çalışma 18 yaş ve üstü katılımcılara açıktır.', 'This study is open to participants aged 18 or over.'),
    'srv_fb_saved': ('Geri bildirimin kaydedildi', 'Your feedback has been saved'),
    'srv_survey_saved': ('Teşekkürler! Cevabın kaydedildi.', 'Thank you! Your response has been saved.'),

    # --- analiz ilerleme mesajları -----------------------------------------------------------
    'st_start': ('Başlatılıyor...', 'Starting...'),
    'st_queued': ('Sıraya alındı...', 'Queued...'),
    'st_started': ('İşlem başladı', 'Processing started'),
    'st_warmup': ('Sunucu hazırlanıyor (modeller belleğe yükleniyor, birkaç dakika sürebilir)...',
                  'The server is getting ready (models are being loaded into memory, this may take a few minutes)...'),
    'st_queue': ('Sırada bekliyorsun (önünde {n} analiz var)...', 'Waiting in the queue ({n} analyses ahead of you)...'),
    'st_models': ('Modeller yükleniyor...', 'Loading models...'),
    'st_prev_found': ('Önceki verilerin bulundu, yükleniyor...', 'Your previous data was found and is being loaded...'),
    'st_check': ('İlan verileri kontrol ediliyor...', 'Checking the listing data...'),
    'st_prev_compare': ('Önceki CV\'n yüklendi; güncel ilanlarla karşılaştırılıyor...',
                        'Your previous CV was loaded; comparing it with the current listings...'),
    'st_cv': ('İlanlar hazır, CV\'n inceleniyor...', 'Listings are ready, analyzing your CV...'),
    'st_resume': ('Kayıtlı ara sonuç yüklendi, devam ediliyor...', 'Saved progress loaded, continuing...'),
    'st_mr': ('Becerilerin ilanlarla eşleştiriliyor...', 'Matching your skills with the listings...'),
    'st_e': ('CV\'nde bu becerilere dair kanıtlar değerlendiriliyor...', 'Checking the evidence for these skills in your CV...'),
    'st_mr_done': ('Eşleştirme tamamlandı, ilanlar değerlendiriliyor...', 'Matching done, evaluating the listings...'),
    'st_s': ('Her ilan için uygunluk skoru hesaplanıyor...', 'Computing a fit score for each listing...'),
    'st_rank': ('Son sıralama hazırlanıyor...', 'Preparing the final ranking...'),
    'st_prepare': ('Sonuçlar hazırlanıyor...', 'Preparing the results...'),
    'st_done': ('Tamamlandı!', 'Completed!'),
    'st_error': ('Hata: {e}', 'Error: {e}'),
    'st_analysis_failed': ('Analiz sırasında bir hata oluştu. Lütfen tekrar dene.',
                           'An error occurred during the analysis. Please try again.'),
    'st_rejected_headings': ('Europass profilin İngilizce değil.', 'Your Europass profile is not in English.'),

    # --- kuyruk / yoğunluk / istek sınırı ------------------------------------------------------
    'eta_min': ('Tahmini bekleme: ~{m} dakika', 'Estimated wait: ~{m} minutes'),
    'eta_lt1': ('Tahmini bekleme: 1 dakikadan az', 'Estimated wait: less than a minute'),
    'wait_note': ('Bekleme ve analiz süresi senin arama süreni etkilemez; o süre sonuç sayfası açıldığında başlar.',
                  'The waiting and analysis time does not count as your search time; that starts when the results page opens.'),
    'srv_busy': ('Şu anda sırada çok fazla analiz var. Lütfen birkaç dakika sonra tekrar dene.',
                 'There are too many analyses in the queue right now. Please try again in a few minutes.'),
    'srv_rate': ('Çok fazla istek gönderildi. Lütfen biraz bekleyip tekrar dene.',
                 'Too many requests. Please wait a little and try again.'),
    'age_31plus': ('31 ve üstü', '31 or over'),

    # --- bekleme sırasında sorulan isteğe bağlı sorular (participant_info) ----------------------
    'info_title': ('Analiz sürerken birkaç kısa soru (isteğe bağlı)', 'A few short questions while the analysis runs (optional)'),
    'info_sub': ('Cevapların araştırmada katılımcıları gruplamak için kullanılır ve sıralamayı etkilemez. İstemediğin soruyu boş bırakabilirsin.',
                 'Your answers are used to group participants in the research and do not affect the ranking. Leave any question blank if you prefer.'),
    'info_citizenship': ('Vatandaşlığın', 'Your citizenship'),
    'info_residence': ('Yasal olarak yaşadığın ülke', 'Country where you legally live'),
    'info_other_country': ('Diğer (listede yok)', 'Other (not listed)'),
    'info_english': ('İngilizce seviyen (kendi değerlendirmen)', 'Your English level (self-assessed)'),
    'info_native': ('Ana dilim', 'Native speaker'),
    'info_education': ('Öğrenim durumun', 'Your education'),
    'edu_secondary': ('Lise / ortaöğretim', 'Secondary school'),
    'edu_bachelor_student': ('Lisans öğrencisi', "Bachelor's student"),
    'edu_bachelor': ('Lisans mezunu', "Bachelor's degree"),
    'edu_master_phd': ('Yüksek lisans / doktora', "Master's / PhD"),
    'edu_other': ('Diğer', 'Other'),
    'info_volunteering': ('Daha önce gönüllülük yaptın mı?', 'Have you volunteered before?'),
    'vol_never': ('Hayır', 'No'),
    'vol_local': ('Evet, yerel ya da ulusal', 'Yes, local or national'),
    'vol_esc_or_abroad': ('Evet, ESC / Erasmus+ ya da yurt dışında', 'Yes, ESC / Erasmus+ or abroad'),
    'info_esc': ('Avrupa Dayanışma Programı (ESC) portalına kayıtlı mısın?', 'Are you registered on the European Solidarity Corps (ESC) portal?'),
    'esc_registered': ('Evet', 'Yes'),
    'esc_not_registered': ('Hayır', 'No'),
    'esc_dont_know': ('Bilmiyorum', "I don't know"),
    'info_heard': ('Bu siteyi nereden duydun?', 'Where did you hear about this site?'),
    'heard_friend': ('Arkadaş', 'A friend'),
    'heard_university': ('Üniversite / hoca', 'University / lecturer'),
    'heard_social_media': ('Sosyal medya', 'Social media'),
    'heard_ngo': ('STK / gençlik kuruluşu', 'NGO / youth organisation'),
    'heard_other': ('Diğer', 'Other'),
    'info_save': ('Cevaplarımı kaydet', 'Save my answers'),
    'info_saved': ('✓ Kaydedildi, teşekkürler. Analiz bitince sonuçlara yönlendirileceksin.',
                   '✓ Saved, thank you. You will be taken to the results when the analysis finishes.'),
    'info_failed': ('Cevaplar kaydedilemedi; analiz bundan etkilenmez.', 'Your answers could not be saved; the analysis is not affected.'),

    # --- Europass başlıkları İngilizce değil (analiz durdurulur, öneri verilmez) -----------------
    'lang_head_title': ('Europass profilin İngilizce değil', 'Your Europass profile is not in English'),
    'lang_head_body': (
        'Sistem Europass bölümlerini (Eğitim, İş deneyimi, Beceriler…) İngilizce başlıklarından tanıyor. Profilin başka bir dilde '
        'olduğu için CV\'ni doğru okuyamıyoruz; yanlış bir liste göstermemek için öneri vermedik. Profilinin İngilizce sürümünün '
        'paylaşım linkini girersen analiz normal çalışır.',
        'The system recognises the Europass sections (Education, Work experience, Skills…) by their English headings. Your '
        'profile is in another language, so we cannot read your CV correctly; to avoid showing a misleading list, we did not '
        'make any recommendations. If you enter the sharing link of the English version of your profile, the analysis works normally.'),
    'lang_head_step1': ('Europass hesabına giriş yap ve profilini aç.', 'Sign in to Europass and open your profile.'),
    'lang_head_step2': ('Profilinin İngilizce (English) sürümünü oluştur ya da profilinin dilini İngilizce yap; bölüm içeriklerini de İngilizceye çevir.',
                        'Create the English version of your profile or set its language to English, and translate the content of the sections too.'),
    'lang_head_step3': ('İngilizce profilin paylaşım linkini oluştur; aşağıdaki düğmeye bas ve linki kutuya yapıştır.',
                        'Create a sharing link for the English profile; press the button below and paste the link into the box.'),
    'lang_head_no_en': ('İngilizce bilmiyorsan: içeriği bir çeviri aracıyla ya da birinden yardım alarak çevirebilirsin. '
                        'Kişisel bilgilerini hangi araca yapıştırdığına dikkat et.',
                        "If you don't know English: you can translate the content with a translation tool or with someone's help. "
                        'Be careful which tool you paste your personal information into.'),
    'lang_head_retry': ('İngilizce linkle tekrar dene', 'Try again with the English link'),

    # --- sonuç sayfası: CV dili ve ESC uygunluğu ------------------------------------------------
    'cv_lang_warn': ('CV metnin İngilizce değil gibi görünüyor ({lang}). İlanların çoğu İngilizce ve beceri eşleştirme İngilizce '
                     'metinde en iyi çalışıyor; bu yüzden sıralama daha az isabetli olabilir. Bu dilde yazılmış {n} ilan listenin '
                     'başına alındı. Daha iyi sonuç için Europass profilinin İngilizce sürümüyle tekrar dene.',
                     "Your CV text does not seem to be in English ({lang}). Most listings are in English and skill matching works "
                     'best on English text, so this ranking may be less accurate. {n} listings written in this language were '
                     'moved to the top. For better results, try again with the English version of your Europass profile.'),
    'cv_lang_warn_none': ('CV metnin İngilizce değil gibi görünüyor ({lang}). İlanların çoğu İngilizce ve beceri eşleştirme İngilizce '
                          'metinde en iyi çalışıyor; bu yüzden sıralama daha az isabetli olabilir. Şu an bu dilde yazılmış ilan yok. '
                          'Daha iyi sonuç için Europass profilinin İngilizce sürümüyle tekrar dene.',
                          "Your CV text does not seem to be in English ({lang}). Most listings are in English and skill matching "
                          'works best on English text, so this ranking may be less accurate. There are no listings in this '
                          'language right now. For better results, try again with the English version of your Europass profile.'),
    'country_q': ('CV\'nin dili {lang} olarak tespit edildi. Konumu {countries} olan {n} ilanı listenin en başına çıkaralım mı?',
                  'Your CV language was detected as {lang}. Shall we move the {n} listings located in {countries} to the top of the list?'),
    'country_yes': ('Evet, başa al', 'Yes, move them up'),
    'country_no': ('Hayır, böyle kalsın', 'No, keep this order'),
    'country_applied': ('Konumu {countries} olan {n} ilan listenin başına alındı.', 'The {n} listings located in {countries} were moved to the top.'),
    'country_kept': ('Sıralama değiştirilmedi.', 'The order was not changed.'),
    'country_undo': ('Önceki sıralamaya dön', 'Back to the previous order'),
    'country_redo': ('{countries} ilanlarını başa al', 'Move the {countries} listings to the top'),
    'country_failed': ('Sıralama değiştirilemedi, lütfen tekrar dene.', 'The order could not be changed, please try again.'),
    'filter_title': ('🌍 Gitmek istediğin belirli bir ülke var mı?', '🌍 Is there a specific country you want to go to?'),
    'filter_help': ('Ülke seçersen yalnızca o ülkelerdeki ilanlar, sistemin sıralamasıyla gösterilir. Birden fazla seçebilirsin.',
                    'If you choose countries, only the listings located there are shown, in the system\'s order. You can choose more than one.'),
    'filter_apply': ('Filtrele', 'Filter'),
    'filter_clear': ('Filtreyi kaldır', 'Remove filter'),
    'filter_active': ('Yalnızca şu ülkelerdeki ilanlar gösteriliyor: {countries} ({n} ilan).',
                      'Showing only listings located in: {countries} ({n} listings).'),
    'filter_none_chosen': ('En az bir ülke seç.', 'Choose at least one country.'),
    'filter_failed': ('Filtre uygulanamadı, lütfen tekrar dene.', 'The filter could not be applied, please try again.'),
    'overall_rank': ('genel sırada #{n}', '#{n} overall'),
    'esc_note': ('Verdiğin cevaplara göre Avrupa Dayanışma Programı gönüllülüğünün başvuru koşullarını (18–30 yaş; bir AB ülkesinde, '
                 'Türkiye\'de, Kuzey Makedonya\'da, İzlanda\'da, Lihtenştayn\'da ya da Norveç\'te yasal ikamet) karşılamıyor olabilirsin. '
                 'Liste yine de gösteriliyor; başvurmadan önce ilanın koşullarına bak.',
                 'Based on your answers, you may not meet the conditions for European Solidarity Corps volunteering (aged 18–30; '
                 'legally resident in an EU country, Türkiye, North Macedonia, Iceland, Liechtenstein or Norway). The list is '
                 "still shown; check the listing's conditions before applying."),
}

# CV dili uyarısı için dil adları (v3_ranker.detect_language kodları)
DIL_ADLARI = {
    'tr': ('Türkçe', 'Turkish'), 'de': ('Almanca', 'German'), 'fr': ('Fransızca', 'French'), 'es': ('İspanyolca', 'Spanish'),
    'it': ('İtalyanca', 'Italian'), 'pt': ('Portekizce', 'Portuguese'), 'nl': ('Felemenkçe', 'Dutch'), 'pl': ('Lehçe', 'Polish'),
    'ro': ('Rumence', 'Romanian'), 'el': ('Yunanca', 'Greek'), 'hr': ('Hırvatça', 'Croatian'), 'cs': ('Çekçe', 'Czech'),
    'sk': ('Slovakça', 'Slovak'), 'sl': ('Slovence', 'Slovenian'), 'hu': ('Macarca', 'Hungarian'), 'fi': ('Fince', 'Finnish'),
    'sv': ('İsveççe', 'Swedish'), 'da': ('Danca', 'Danish'), 'lt': ('Litvanca', 'Lithuanian'), 'lv': ('Letonca', 'Latvian'),
    'et': ('Estonca', 'Estonian'), 'bg': ('Bulgarca', 'Bulgarian'), 'ca': ('Katalanca', 'Catalan'),
}


def dil_adi(kod: str, dil: str = 'en') -> str:
    ad = DIL_ADLARI.get(kod)
    return (ad[0] if dil == 'tr' else ad[1]) if ad else (kod or '?').upper()

# Sunucunun ürettiği (İngilizce, bazıları teknik) ilerleme mesajı → anahtar
_DURUM = {
    'Starting...': 'st_start',
    'Queued...': 'st_queued',
    'Processing started': 'st_started',
    'The server is getting ready (models are being loaded into memory, this may take a few minutes)...': 'st_warmup',
    'Loading models...': 'st_models',
    'Your previous data was found and is being loaded...': 'st_prev_found',
    'Checking project data and the API...': 'st_check',
    'Checking project data (existing data will be loaded from the cache)...': 'st_check',
    'Your previous CV was loaded; comparing it with the current listings...': 'st_prev_compare',
    'Project data loaded from the cache, analyzing the CV...': 'st_cv',
    'Checkpoint loaded, resuming from IP3...': 'st_resume',
    'IP2 & IP4: computing M and R scores in parallel (2 concurrent jobs)...': 'st_mr',
    'IP2 & IP4 completed! Starting IP3...': 'st_mr_done',
    'IP3: computing the sincerity score (for all projects)...': 'st_s',
    'IP5: computing the final ranking...': 'st_rank',
    'Preparing the results...': 'st_prepare',
    'v3: matching skills...': 'st_mr',
    'v3: checking CV evidence...': 'st_e',
    'v3: final ranking...': 'st_rank',
    'Completed!': 'st_done',
    'Completed! (automatic correction)': 'st_done',
    'Thread could not be started': 'generic_error',
    'An error occurred during the analysis.': 'st_analysis_failed',
    'Europass headings are not in English.': 'st_rejected_headings',
}
_SIRA = re.compile(r'^Waiting in the queue \((\d+) analyses ahead of you\)\.\.\.$')


def dil_sec(request) -> str:
    """?lang → çerez → Accept-Language → 'en'."""
    d = (request.args.get('lang') or '').lower()
    if d in DILLER:
        return d
    d = (request.cookies.get(DIL_COOKIE) or '').lower()
    if d in DILLER:
        return d
    return request.accept_languages.best_match(DILLER) or 'en'


def t(anahtar: str, dil: str = 'en', **degisken) -> str:
    tr, en = METIN.get(anahtar, (anahtar, anahtar))
    metin = tr if dil == 'tr' else en
    return metin.format(**degisken) if degisken else metin


def js_metinleri(dil: str) -> dict:
    """Sayfaya gömülen sözlük (JS'teki L() bunu kullanır)."""
    return {k: (v[0] if dil == 'tr' else v[1]) for k, v in METIN.items()}


def durum_cevir(mesaj: str, dil: str) -> str:
    """Sunucunun ilerleme mesajını seçili dile çevirir; bilinmeyen mesaj olduğu gibi kalır."""
    if not mesaj:
        return mesaj
    if mesaj in _DURUM:
        return t(_DURUM[mesaj], dil)
    m = _SIRA.match(mesaj)
    if m:
        return t('st_queue', dil, n=m.group(1))
    if mesaj.startswith('Error: '):
        return t('st_error', dil, e=mesaj[len('Error: '):])
    return mesaj
