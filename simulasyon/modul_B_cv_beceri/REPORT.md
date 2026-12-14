<!-- Şablondan üretilir (sablonlar/); sayılar rapor_sayilari.py, doğrulama: python simulasyon/dogrula.py -->
# Modül B — CV beceri çıkarımı (SkillNER)

**Ölçülen.** Ayrıştırılmış ve tam CV metninden çıkan ifadeler, kişinin kavramlarıyla kural tabanlı eşleştirildi
(eşitlik ya da en az iki kelimelik içerme; model yok). Duyarlılık kavram düzeyinde; kesinlik 87 kavramlık evren içinde.

**Hipotez.** H-B1 (EN etiket biçiminde duyarlılık ≥ 0,5; TR'de ≤ 0,1): *kısmen* — EN etiket biçiminde
%33 (eşik tutmadı), TR içerikte açık becerilerde %3,7 (tuttu).

**Sayılar.** EN açık %28, EN yalnız anlatılan %1,2, EN üst kavram biçimi %7,4;
DE %4,0, ES %3,9. Hiç beceri çıkmayan TR içerikli CV oranı %66. EN'de
çıkan ifadelerde evren dışı payı %77; evren içi kesinlik %94.

**Dosyalar.** `kesinlik_ozet.csv`, `duyarlilik_dil_*.csv`, `beceri_satirlari.csv`.
**Makine çevirisi kolu** (kontrollü kopyalar, n = 40; `opus-mt-tr-en`, satır satır). nDCG@10 TR
0,089 → çeviri 0,247 (EN kopya 0,307); fark 0,158
[0,091, 0,226], EN ile kalan açık 0,060 [0,017,
0,101]. Açık beceri duyarlılığı %3,4 → %34 (EN %42);
hiç beceri çıkmayan oran %60 → %0; EN kopyayla ilk-10 Jaccard 0,37.
Şablonlardaki Türkçe beceri adları İngilizce ESCO etiketinin elle yazılmış birebir karşılığı olduğundan kazanç
iyimser olabilir.
(`mt_kolu.csv`, `mt_kisi.csv`; `deneyler/mt_uret.py`, `deneyler/mt_analiz.py`; model ve commit
`calismalar/2026-12-13_mt/mt_bilgi.json`)

**Sınır.** Eşleştirme kuralı katı → duyarlılık alt sınır.
