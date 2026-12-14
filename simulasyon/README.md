# simulasyon — FAIR-PASS'i doğru cevabı bilinen sentetik verilerle ölçme

Sonuçlar: **`OZET_REPORT.md`** (8 soru, sayılarıyla) ve modül klasörlerindeki `REPORT.md`'ler. Ön-kayıt ve sapmalar:
`ANALIZ_PLANI.md`. Olası hatalar ve iyileştirme önerileri: `BULGULAR.md`. İngilizce makale bölümü taslağı:
`makale_taslak_sentetik.tex` (ana .tex'e eklenmedi). Şekiller: `sekiller/` (PNG + PDF + çizilen sayılar CSV).
Üretim kodu (`src/`, `web_public/`, `config/`) değiştirilmez; sıralayıcı dışarıdan, modeller enjekte edilerek çağrılır.

```
dunya/        ESCO alt kümesi, elle yazılmış kalıplar, dünya üreteci, Europass HTML + üretim ayrıştırıcısı
cekirdek/     model kurulumu ve önbellek, v3 ve varyantları, tabanlar, metrikler, fayda, simüle kullanıcı,
              kos.py (kişi başına bileşenler), degerlendir.py (sistemler × metrikler)
deneyler/     kontrollü kopyalar (kontrollu_uret.py), biçim testleri (bicim_uret.py), metin_kos.py, analizleri
modul_A…M/    modül analizleri + tablolar (CSV) + REPORT.md
ozet/         birleşik ablasyon tablosu          sablonlar/   raporların şablonları ({{anahtar}} yer tutucuları)
rapor_sayilari.py  raporlardaki her sayının kaynağı ve hesabı     dogrula.py   hepsini yeniden hesaplayıp karşılaştırır
calismalar/<tarih>_<ad>/   config.json (tohum, sürümler, git hash, pip özeti) + koşu çıktıları
onbellek/     model önbellekleri (git dışı)
```

Baştan sona (tahmini süre: uyanık makinede ~6–7 saat; ölçülen: ana zincir adım başına 12–15 dk):

```bash
python simulasyon/dunya/uret_dunya.py --tohum 1 --n-ilan 1000 --n-kisi 500 --yari A --cikti simulasyon/dunya/cikti/saf_t1_A   # her tohum/yarı
simulasyon/kos_hepsi.sh       # ana koşular (kaldığı yerden sürer)
python simulasyon/deneyler/kontrollu_uret.py --n 40 --cikti simulasyon/dunya/cikti/kontrollu
simulasyon/kos_ek.sh          # kontrollü kopyalar + belirlenimcilik (ana zincirin bitmesini bekler)
python simulasyon/deneyler/bicim_uret.py --cikti simulasyon/calismalar/2026-12-12_bicim/girdi.jsonl
simulasyon/bicim_kos.sh       # biçim testleri + iş parçacığı sayısı
python simulasyon/deneyler/mt_uret.py --cikti simulasyon/calismalar/2026-12-13_mt/girdi.jsonl   # TR→EN çeviri kolu
python simulasyon/deneyler/metin_kos.py --ad mt --girdi simulasyon/calismalar/2026-12-13_mt/girdi.jsonl --ilan-calismasi simulasyon/calismalar/2026-12-12_saf_t1_A --cikti simulasyon/calismalar/2026-12-13_mt/mt_ara.pkl
python simulasyon/deneyler/selenium_karsilastir.py   # sahte sürücü ile gerçek Chrome (chromedriver gerekir)
simulasyon/analiz_hepsi.sh    # bütün analizler, özet tablolar, şekiller
python simulasyon/dogrula.py --yaz   # raporları şablonlardan yazar ve her sayıyı doğrular
python -m pytest tests/test_simulasyon_dunya.py tests/test_simulasyon_cekirdek.py tests/test_simulasyon_analiz.py
```

Yalnız doğrulama (koşuları yeniden yapmadan; git'teki tablolarla): `python simulasyon/dogrula.py`.
`--hizli`: sahte modellerle duman testi (sonuçlar anlamsız).
