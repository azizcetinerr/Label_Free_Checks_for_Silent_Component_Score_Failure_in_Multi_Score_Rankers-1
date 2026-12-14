<!-- Şablondan üretilir (sablonlar/); sayılar rapor_sayilari.py, doğrulama: python simulasyon/dogrula.py -->
# Modül D — Eşleştirme (ve G — füzyon, büzülme, MMR)

**Ölçülen.** Saf dünyada sistemlerin nDCG@10'u (beceri temelli uygunluk), ablasyon, MMR eğrisi; kontrollü kopyalar
(doz, yazılış modu, yüzey biçimi); ekilmiş gerçek dünya (gerçek ilanlar + kişiye yazılmış 5 ilan).

**Hipotezler.** H-D1 (EN CV'de v3 > rastgele, popülerlik, BM25, TF-IDF; < orakl): *kısmen* — rastgele ve popülerlik
için destekleniyor (10/10 hücre), BM25 ve TF-IDF için desteklenmiyor (BM25'i geçtiği hücre
0/10). H-D2: planlanan biçimiyle sınanmadı (Sapmalar); kontrollü kopyalarda beceri sayısıyla genel artış
var, tekdüze değil (1: 0,230, 2: 0,162, 6: 0,385). H-D3 (etiket > eş anlamlı > üst/alt > yazım hatası): *kısmen* —
etiket 0,323, eş anlamlı 0,268, yazım hatası 0,232, üst kavram 0,199
(yazım hatası üst kavramdan iyi). H-G1 (MMR nDCG@10'u en fazla 0,02 düşürür): *desteklenmiyor* — EN CV'de
0,367 → 0,316.

**Ablasyon (10 koşu).** yalnız M 0,347, + E 0,266, + MMR (web) 0,232; yalnız E 0,129;
k = 0 0,185, k = 10 0,236; z-skor 0,263.

**Keşif (ön-kayıtta yok).** BM25 yalnız CV ile: 0,442 (CV + mektup: 0,571). EN CV'de v3 − BM25
−0,295 [−0,310, −0,278]; etiket payı düşükken −0,214, yüksekken
−0,359. TR içerikte fark 0,002.

**Ekilmiş dünya (EN CV, n = 620).** Kapsaması 1,0 olan ekilen ilanın 909 ilan içindeki medyan sırası: v3
35, yalnız M 11, BM25 2, rastgele 442; ilk 10'a girme oranı v3
%37, BM25 %77. Kapsaması 0,3 olanın medyan sırası (v3) 83. Ekilen ilanlar
gerçek ilanlardan farklı şablonla yazıldığından BM25 lehine yanlı olabilir.

**Dosyalar.** `D_*.csv`, `G_*.csv`, `kesif_*.csv`, `doz_yanit.csv`, `mod.csv`, `bicim.csv`, `ekilmis_*.csv`.
