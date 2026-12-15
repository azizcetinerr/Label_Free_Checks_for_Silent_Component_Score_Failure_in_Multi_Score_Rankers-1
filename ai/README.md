# ai/ — FAIR-PASS SSS asistanı (TR + EN)

Sonuç sayfasından önce, kullanıcı sorarsa devreye giren soru-cevap kutusu: ne istediğimizi ve neden istediğimizi,
Europass linkinin nasıl alındığını, neden PDF kabul etmediğimizi vb. anlatır.

- **Üretken model yok, harici kütüphane yok.** Cevaplar yalnızca `faq.yaml`'daki onaylı metinlerdir. Uydurma cevap
  üretemez. Çalışma zamanında sadece Python standart kütüphanesi, PyYAML ve Flask kullanılır (ikisi de zaten
  projede var).
- Soru başına ~0.1 ms, ek RAM ihtiyacı neredeyse sıfır.
- Proje önerisi ve CV değerlendirmesi kapsam dışıdır; bu sorular kod düzeyinde yakalanır ("kapsam bekçisi").
  Asistan sıralama deneyine karışmaz.

## Nasıl çalışır

`kapsam bekçisi (regex)` → `dil tespiti` → `normalize (Türkçe I/İ, ç→c …)` → `eş anlamlı + EN→TR sözlüğü`
→ `durak kelimeler` → `karakter 2–5-gram TF-IDF` → `kosinüs` → `madde bazında top-2: eşik + fark` → sitenin seçili dilinde cevap (verilmezse sorunun dilinde)

| Dosya | İçerik |
|---|---|
| `sss_motoru.py` | Eşleştirici (`SSSMotoru`), sözlük, durak kelimeler, kapsam bekçisi |
| `dil.py` | TR/EN tespiti (Local-Ai `mail_ortak.language()` fonksiyonundan uyarlandı) |
| `anonim.py` | Kayıttan önce soru metnini maskeler (Local-Ai `mail_ortak.anonymise()` fonksiyonundan değiştirilmeden alındı) |
| `sss_api.py` | Flask blueprint, `POST /api/sss` |
| `sss_kutu.html` | Şablona yapıştırılacak soru kutusu (HTML + JS) |
| `faq.yaml` | SSS maddeleri: `baslik: {tr, en}` + soru varyantları + `cevap: {tr, en}`; cevapta `[metin](https://...)` tıklanabilir link olur |
| `faq_test.yaml` | Eşik ayarı için ayrı test soruları (faq.yaml'a kopyalanmaz) |
| `faq_esik.py` | Test setinde doğruluğu ölçer, eşik önerir (Local-Ai `esik.py` yönteminin uyarlaması) |
| `tools/varyant_uret.py` | **İsteğe bağlı eklenti:** Local-Ai/Ollama ile soru varyantı adayları üretir |

Local-Ai'a çalışma zamanında hiçbir bağımlılık yoktur; ilgili kodlar kopyalandı. Local-Ai yalnızca
`tools/varyant_uret.py` üzerinden, geliştirme sırasında isteğe bağlı olarak kullanılır.

## web_public'e bağlama

1. `web_public/event_log.py` → `EVENT_TYPES` kümesine `"faq_question"` ekle.
2. `web_public/app.py`, `app = Flask(...)` satırından ve `_visitor` / `_test_mi` tanımlarından sonra:
   ```python
   from ai.sss_api import sss_blueprint
   app.register_blueprint(sss_blueprint(
       kaydet=lambda **f: event_log.save("faq_question", visitor=_visitor(), test=_test_mi(),
                                         session=session.get("session_id"), **f)))
   ```
   (Proje kök dizini `sys.path`'te olduğu için `import ai` çalışır.)
3. `sss_kutu.html` içeriğini sayfaya yapıştır (web_public bunun yerine `templates/_sss_kutu.html` kullanır).
4. `log_metin=True` yalnızca aydınlatma metni soru metninin (anonimleştirilmiş) kaydını kapsıyorsa açılmalı.
   Kapalıyken sadece `sonuc / dil / faq_id / skor / fark` kaydedilir.

Bağımsız deneme: `sss_blueprint()` parametresiz çağrılırsa kayıtlar `ai/kayit/sss_<tarih>.jsonl` dosyasına yazılır.

## SSS'yi güncelleme döngüsü

```bash
python ai/tools/varyant_uret.py          # (isteğe bağlı) Local-Ai ile aday varyantlar → ai/varyantlar/
# adayları elden geçir: bir kısmı faq.yaml'a, bir kısmı faq_test.yaml'a
cd ai && python faq_esik.py              # doğruluk + önerilen eşik
```

Canlıdaki `eslesmedi` kayıtları, eksik SSS maddelerini ve sözlüğe eklenmesi gereken eş anlamlıları gösterir.

**Not:** "Neden PDF kabul etmiyoruz?" cevabı tasarım kararının gerçek gerekçesi olmalı; karar değişirse güncelle.
