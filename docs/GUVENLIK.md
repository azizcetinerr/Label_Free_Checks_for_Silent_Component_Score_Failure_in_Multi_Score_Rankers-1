# FAIR-PASS web — güvenlik incelemesi (2026-12-04)

Kapsam: `web_public/app.py`, `event_log.py`, şablonlar, `ai/sss_api.py`, `src/data_collection/cv_parser.py`,
`deploy/` (HF Spaces). Önem: **Yüksek** = veri sızıntısı ya da veri kaybı doğrudan mümkün, **Orta** = koşullu, **Düşük** = sınırlı etki.

## A. Bu incelemede düzeltilenler

| # | Önem | Sorun | Düzeltme |
|---|---|---|---|
| 1 | Yüksek | Admin anahtarı URL'de (`?key=`): tarayıcı geçmişine, proxy loglarına ve Referer başlığına düşüyordu. Karşılaştırma da sabit zamanlı değildi | Yalnızca HTTP Basic auth ya da `X-Admin-Key` başlığı; `hmac.compare_digest`. `/cache-status` de admin'e alındı |
| 2 | Yüksek | Kayıt hataları sessizce yutuluyordu (`except: pass`); yedek hiç çalışmasa bile kimse fark etmezdi | Hatalar loglanıp sayılıyor, yazılamayan satırlar bellekte tutulup tekrar deneniyor, `/health` 503 dönüyor, Telegram/webhook/e-posta uyarısı, ikinci yedek hedefi (`DATA_REPO_2`), 2 dk yedek aralığı |
| 3 | Orta | Sonuç URL'si (`/results/<oturum>`) ilan linklerine tıklanınca Referer olarak Youth Portal'a gidiyordu | `Referrer-Policy: same-origin` + linklerde `rel="noopener noreferrer"` |
| 4 | Orta | İstek sınırı yoktu: `/submit` ile kuyruk doldurulabilir, `/api/participant-code` ile kod taranabilirdi | Bellekte IP başına kayan pencere sınırı (ör. `/submit` 6/10 dk, kod kontrolü 20/10 dk); kuyruk üst sınırı (`MAX_QUEUE`, 503). IP diske yazılmaz (KVKK metnine eklendi) |
| 5 | Orta | Hata mesajları (`Error: <istisna metni>`) kullanıcıya gösteriliyordu; iç yollar ya da girdi parçaları sızabilirdi | Kullanıcıya genel mesaj; ayrıntı yalnızca sunucu logunda, olaya yalnızca istisna türü |
| 6 | Orta | `processing_status` / `session_info` sözlükleri sınırsız büyüyordu (bellek tükenmesi) | `SESSION_TTL_SEC` (12 saat) sonra bellekten temizleniyor |
| 7 | Orta | HF proxy arkasında `request.is_secure` hep false → çerezlerde `Secure` bayrağı hiç konmuyordu | `ProxyFix` (tek güvenilen atlama); oturum çerezi `Secure`/`HttpOnly`/`SameSite=Lax`; ziyaretçi ve test çerezleri `HttpOnly` |
| 8 | Düşük | Dış kaynaktan (ilan linki) türetilen `project_id` satır içi `onclick` JavaScript'ine yazılıyordu | `_safe_id`: yalnızca harf, rakam, `-`, `_` |
| 9 | Düşük | Tıklama tuzağı (clickjacking) koruması yoktu | `frame-ancestors 'self' huggingface.co *.hf.space` (Space sayfası iframe'i çalışmaya devam eder), `nosniff`, `Permissions-Policy` |
| 10 | Düşük | İstek gövdesi sınırı yoktu | `MAX_CONTENT_LENGTH` 256 KB |
| 11 | Düşük | Durum/sonuç/admin yanıtları önbelleğe alınabiliyordu | `Cache-Control: no-store` |

## B. Açık kalanlar (karar ya da altyapı gerekiyor)

| # | Önem | Sorun | Öneri |
|---|---|---|---|
| B1 | Orta | **Sonuç linki = erişim anahtarı.** `/results/<oturum>` linkini bilen herkes listeyi ve sayfada yazan **katılımcı kodunu** görür. Kodla "önceki CV'mle yenile" yapılabilir (kişinin maskelenmiş CV'sinden sıralama üretilir; metin görünmez ama ilgi alanları çıkarılabilir) ve silme talebi gönderilebilir | Sonuç sayfasını başlatan tarayıcıya bağla (imzalı oturum çerezinde oturum listesi); başka tarayıcıda kodu gösterme. **[AÇIK]** — katılımcı linki başka cihazda açarsa ne olsun? |
| B2 | Düşük | Katılımcı kodu 6 karakter (32⁶ ≈ 10⁹). Hız sınırıyla tek IP'den taranamaz, dağıtık taramaya karşı zayıf | Çalışma açılmadan 8 karaktere çıkar (açıldıktan sonra biçim değiştirilemez). **[AÇIK]** |
| B3 | Orta | Bağımlılıklar sabitlenmemiş (`>=`): her imaj farklı sürümler çekebilir (tedarik zinciri + yeniden üretilebilirlik) | `pip freeze > web_public/requirements.lock`, Dockerfile'da kilit dosyası; `pip-audit` ile tarama. Model sürümlerini (HF revision) de sabitle |
| B4 | Orta | Veriler HF'de (ABD) özel depoda, **bizim tarafımızdan şifrelenmeden** duruyor; maskelenmiş CV metinleri de orada | 1002-A: kurum/TR sunucusu ya da yönetilen veritabanı + şifreli yedek (3-2-1). Kısa vadede ince taneli (fine-grained) token, yalnızca veri deposuna yazma yetkisi |
| B5 | Düşük | Satır içi `<script>`'ler yüzünden sıkı CSP (`script-src`) konamıyor | JS'i `static/` dosyalarına taşıyıp `script-src 'self'` |
| B6 | Düşük | Hata izleri (traceback) sunucu loguna yazılıyor; nadiren CV metninden parça içerebilir. HF loglarını yalnızca Space sahibi görür | Ranker/ayrıştırıcı istisnalarında metin içeren mesajları loglamadan önce kırp |
| B7 | Düşük | Chromium/Selenium imajın içinde; güncellenmezse eski tarayıcı açıklarıyla yalnızca `europa.eu/europass` sayfalarını açıyor | İmajı ayda bir yeniden derle; URL deseni değiştirilmesin |
| B8 | Bilgi | `/api/participant-code` kodun var olup olmadığını söylüyor (kod tarama kâhini) | Hız sınırı var; B2 ile birlikte yeterli |
| B9 | Bilgi | `/api/events` gövdeyi `text/plain` olarak da kabul ediyor (sendBeacon); başka siteden olay eklemek için oturum kimliğini (uuid4) bilmek gerekir | Kabul edilebilir |

## C. Kontrol edilip sorun bulunmayanlar

- Şablonlarda Jinja otomatik kaçışı açık; `|safe` yalnızca sabit arayüz metinlerinde (i18n). SSS cevaplarındaki linkler `linkle()` ile güvenli üretiliyor.
- JSON uç noktaları `application/json` istiyor → başka siteden form ile CSRF yapılamıyor (`/api/events` hariç, bkz. B9).
- Europass link deseni (`^https://(www\.)?europa\.eu/europass/`) başka alan adına yönlendirmeye izin vermiyor.
- Oturum kimlikleri `uuid4`, katılımcı kodları `secrets` ile üretiliyor.
- Kodda gömülü token/parola yok (`hf_`, `sk-`, `ADMIN_KEY=` taraması temiz).
- Veri deposu `private=True` ile oluşturuluyor.

## D. Yayına almadan önce kontrol listesi

- [ ] Space secret'ları: `HF_TOKEN` (ince taneli), `DATA_REPO`, `DATA_REPO_2` (+`HF_TOKEN_2`), `ADMIN_KEY`, `FLASK_SECRET_KEY`, en az bir uyarı kanalı (`TELEGRAM_*` / `ALERT_WEBHOOK_URL` / `ALERT_SMTP_*`)
- [ ] `REQUIRE_BACKUP=1`, `APP_COMMIT` (prepare_space.py ikisini de ekliyor)
- [ ] `/health`'i bir uptime izleyicisine ekle; bir kez kasıtlı olarak yedeği bozup uyarının geldiğini doğrula
- [ ] Yedekten geri yükleme testi (`disa_aktar.py --repo …`)
- [ ] `CONSENT_VERSION` etik kurulun onayladığı metnin tarihiyle aynı
- [ ] B1–B3 kararları
