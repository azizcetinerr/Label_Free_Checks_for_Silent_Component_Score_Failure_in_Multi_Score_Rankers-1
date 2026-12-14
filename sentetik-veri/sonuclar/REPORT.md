# Sentetik CV çapraz deneyi — tohumlar × havuzlar (2026-12-12)

## Kısa sonuç

1. **Aynı CV iki kez verilince sonuç aynı mı?** Evet. 12 CV, önbelleksiz, iki ayrı süreçte: 12/12 CV'de 904 ilanın tam sırası ve M, E, F skorları birebir aynı (en büyük fark 0). Aynı makine ve aynı kütüphane sürümleri için geçerli; başka makine/sürüm denenmedi.
2. **Farklı tohumla üretilen CV'lerde sonuç değişiyor mu?** Tek tek CV'ler çok değişiyor (lift'in CV'ler arası SD'si ≈ 0,6), ama 63 CV'lik tohum ortalaması ±0,07–0,08 oynuyor; bu, 63 CV çekmenin kendisinden beklenen oynaklıkla aynı (tohumun ek etkisi yok).
3. **Havuzu (yazılan cümleleri) değiştirince?** Toplamda A ile B arasında fark yok (EN: -0.04 [-0.13, +0.05]), ama **alan bazında büyük fark var**: Çevre +0.49 [+0.28, +0.71], İstihdam -0.48 [-0.80, -0.14], Spor -0.29 [-0.49, -0.08]. Yani alan bazında yorum, hangi cümleleri yazdığımıza bağlı.
4. **Sinyal ne kadar güçlü?** İngilizce CV'lerde zayıf ama rastgeleden iyi: v1 1.23 [1.16–1.30], A 1.06 [1.00–1.13], B 1.10 [1.04–1.17]. Türkçe CV'lerde rastgelenin altında: v1 0.88 [0.82–0.95], A 0.91 [0.85–0.97], B 0.86 [0.80–0.92].
5. 1 Aralık'taki 16 CV'lik katmanlı denemedeki EN lift 1,53 / genel 1,38 iyimserdi; 1980 CV'lik sonuçlar bunların yerine geçmeli.

## Tasarım

- Havuzlar: **v1** (ilk havuz, alan × dil başına 10 beceri + 3 cümle), **A** ve **B** (genişletilmiş 20 + 8'lik havuzun ortak maddesi olmayan iki yarısı, 10 + 4).
- Her havuz için 5 tohum × 132 CV (7 alan + kontrol × EN/TR × gürültü 0/%25/%50 × 3) = 660 CV; toplam 1980.
- Sıralayıcı: web'deki v3 (L'siz, M + E rank füzyonu + MMR), web anlık görüntüsü (904 ilan, 878'i konu etiketli).
- NLI önbelleği: 225 CV satırı × 1811 ilan becerisi = 407.475 çift bir kez hesaplandı. Önbellekli/önbelleksiz: 12/12 CV'de ilk-10 aynı, E farkı ≤ 3.1e-05; ancak sıra-tabanlı füzyon yakın eşitlikleri bozduğundan F'de 0.71'ye varan fark ve derin sırada değişiklik var (Kendall τ ilk-100 ≥ 0.9992).
- Belirsizlik: CV'ler üzerinden 2000 tekrarlı bootstrap, %95 yüzdelik aralık.

## Tohum ortalamaları (lift)

- A en: 0.97 1.13 1.11 1.11 1.00 (SD 0.072, beklenen 0.075)
- A tr: 0.93 1.00 0.88 0.86 0.89 (SD 0.056, beklenen 0.072)
- B en: 1.02 1.14 1.13 1.03 1.20 (SD 0.078, beklenen 0.072)
- B tr: 0.90 0.89 0.86 0.93 0.72 (SD 0.082, beklenen 0.066)
- v1 en: 1.19 1.22 1.33 1.25 1.15 (SD 0.071, beklenen 0.082)
- v1 tr: 0.94 0.87 0.77 0.98 0.86 (SD 0.081, beklenen 0.075)

## Şekiller

![Alan ve havuza göre lift](lift_tohum_havuz.png)

Alan ve havuza göre lift@10. Elmas: o havuz, alan ve dildeki tüm CV'lerin ortalaması; çubuk: %95 bootstrap aralığı; küçük noktalar: her tohumun ortalaması; kesikli çizgi: rastgele sıralama.

![Gürültüye göre lift](lift_gurultu.png)

Başka alandan gelen beceri payına göre lift@10. EN'de gürültü arttıkça lift düşüyor (A: 1,18 → 0,94; B: 1,22 → 0,99); TR'de belirgin bir eğilim yok.

## Türkçe CV'ler

SkillNER Türkçe CV'den en fazla 3 beceri çıkarıyor (medyan 1; %37'sinde hiç), İngilizcede medyan 11. Sıralama çoğunlukla İngilizce NLI modeline dayanıyor. Her havuzda aynı desen: Kültür rastgelenin üstünde (1,48–1,58), Çevre ve Sağlık altında (0,43–0,70). Farklı alanlardaki iki TR CV'nin ilk-10 Jaccard örtüşmesi 0,12–0,13, EN'de 0,06–0,08: TR'de liste CV'nin alanına daha az bağlı.

## Sınırlar

- İlan `topics` etiketleri ev sahiplerince verilen gürültülü bir vekil; bu deney "alan ilk 10'a yansıyor mu"yu ölçer, kişiye uygunluğu ölçmez.
- Alanların taban oranları farklı (İstihdam 0,12 – Eğitim 0,58), lift tavanları da farklı; alanlar arası lift doğrudan karşılaştırılmamalı.
- Bulut ortamında spaCy 3.8.21 + en_core_web_lg 3.7.1 (sürüm uyarısı verdi), torch 2.15, transformers 5.27, sentence-transformers 6.3, SkillNER 1.0.3 kullanıldı; Mac'teki web ortamının sürümleri karşılaştırılmadı.
- Makalenin ana anlık görüntüsü (939 ilan, L'li v3) ile bu deneyin girdisi aynı değil.
- Havuz cümlelerini Claude yazdı; makalede "Use of Generative AI" bölümüne bir cümle önerildi.

## Dosyalar

- `sonuclar_tohum_havuz.csv`: 1980 satır, CV başına metrikler.
- `oynaklik_ozet.csv`, `havuz_AB_farki.csv`, `tohum_sd_karsilastirma.csv`, `ilk10_jaccard.csv`, `ilk10_alan_ici_alanlar_arasi.csv`, `lift_gurultu.csv`, `lift_alan_havuz_tablo.csv`.
- `belirlenimcilik.csv` (iki önbelleksiz çalışma), `onbellek_dogrulama.csv` (önbellekli vs önbelleksiz).
- `makale_sentetik_bolum.tex`: makale için İngilizce taslak (protokol, sonuçlar, tablo, şekiller, sınırlar); `.tex`'e eklenmedi.
