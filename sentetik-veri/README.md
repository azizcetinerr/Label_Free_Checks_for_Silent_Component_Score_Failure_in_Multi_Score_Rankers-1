# sentetik-veri

FAIR-PASS v3 sıralayıcısını (F_v3_noL) **etiketi bilinen sentetik CV'lerle** test etmek için.

## Süreç

1. **Şema**: Sistemin girdisi ne? → Europass sayfasından çekilmiş düz CV metni (kısa beceri satırları + uzun deneyim paragrafları).
2. **Bilgi tabanı** (`personalar.py`): Her alan (natr, edu, health, cult, sprt, socl, job) için elle yazılmış beceri ve deneyim kalıpları, EN + TR. İlanlardan kopyalanmadı (sızıntı olmasın diye).
3. **Kontrollü değişkenler** (`uret.py`): alan (ground truth), dil, gürültü (becerilerin %0/25/50'si başka alandan), yoğunluk (az/orta/çok). Ayrıca alanı olmayan **kontrol** profilleri var.
4. **Örnekleme**: Tohumlu `random` ile şablonlar dolduruluyor. Aynı tohum aynı veriyi verir.
5. **Sistemden geçirme** (`degerlendir.py`): Her CV, web'deki gerçek `V3Ranker.rank()` ile sıralanıyor.
6. **Ölçüm**: İlk K ilanın kaçı CV'nin alanına ait (P@K). Bu oran, havuzdaki taban oranla karşılaştırılıyor (lift). nDCG@K ve MRR de hesaplanıyor.

## Çalıştırma (proje kökünden, ortam aktif)

```bash
python sentetik-veri/uret.py                        # 132 CV -> sentetik-veri/cikti/
python sentetik-veri/degerlendir.py --hizli         # modelsiz duman testi (sonuçlar anlamsız, sadece boru çalışıyor mu)
python sentetik-veri/degerlendir.py --limit 10      # gerçek modellerle küçük deneme
python sentetik-veri/degerlendir.py                 # hepsi
```

## Yorum ve sınırlar

- lift ≈ 1 ise sistem rastgele davranıyor. lift > 1 ise ekilen sinyali yakalıyor demektir. Kontrol profilleri, sistemin genel bir eğilimi olup olmadığını (ör. hep `edu` ilanlarını öne çıkarması) gösterir.
- `edu` alanının taban oranı yüksek (~%58). Bu yüzden `edu` için lift'in tavanı düşük (en fazla ~1.7) ve sadece lift'e bakarak alanlar karşılaştırılmamalı.
- İlan `topics` etiketleri kaba ve çoklu (bir ilanda 8 konu olabiliyor). Bu yüzden bu bir **gürültülü vekil etiket**, gerçek uygunluk etiketi değil.
- Sentetik veri, sistemin bir sinyale **tepki verip vermediğini** gösterir (sağlamlık/duyarlılık testi). Gerçek kullanıcı memnuniyetinin yerine geçmez. Makalede bu ayrım böyle yazılmalı.

## Çapraz deney (2026-12-12): tohumlar × havuzlar

`personalar_genis.py` ilk havuzu (v1: alan × dil başına 10 beceri + 3 deneyim cümlesi) 20 + 8'e genişletir ve
sabit tohumla (2026) birbiriyle ortak maddesi olmayan iki yarıya böler (A, B: 10 + 4). EN ve TR listeleri sıra sıra
birbirinin çevirisidir. Soru: sonuç tohuma mı, yazılan cümlelere mi, yoksa alana mı bağlı?

```bash
# 5 tohum x 2 yarı = 1320 CV (v1 için --havuz v1)
python sentetik-veri/uret.py --havuz A,B --tohumlar 1,2,3,4,5 --cikti sentetik-veri/cikti_capraz
# NLI önbelleğiyle (aynı (satır, beceri) çifti bir kez hesaplanır), iki parçada paralel:
python sentetik-veri/degerlendir.py --cvler sentetik-veri/cikti_capraz/cvler.jsonl --cikti sentetik-veri/sonuclar \
    --ad ana_p0 --nli-onbellek outputs/cache/nli_onbellek_capraz.pkl --on-hesap --parca 0/2 --puan-yaz
python sentetik-veri/degerlendir.py --cvler sentetik-veri/cikti_capraz/cvler.jsonl --cikti sentetik-veri/sonuclar \
    --ad ana_p1 --nli-onbellek outputs/cache/nli_onbellek_capraz.pkl --parca 1/2 --puan-yaz   # önbellek dolunca
```

- `--nli-onbellek`: `OnbellekliNLI` sarmalayıcısı; sıralayıcı kodu değişmez (`V3Ranker(..., nli=...)`).
  Önbellekli ve önbelleksiz sonuçların ilk-10'u aynı; E farkı ≤ 3e-5, ama sıra-tabanlı füzyon yüzünden
  derindeki yakın eşitlikler yer değiştirebilir (bkz. `onbellek_dogrulama.csv`).
- Her CV bitince `<ad>_ara.pkl`'ye eklenir; süreç kesilirse aynı komut kaldığı yerden sürer.
- `--spacy-model`: kurulu paket yerine açılmış spaCy model klasörü verilebilir.
- Sonuç dosyaları ve rapor: `sonuclar/` (REPORT.md).
