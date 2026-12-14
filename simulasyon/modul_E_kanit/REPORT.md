<!-- Şablondan üretilir (sablonlar/); sayılar rapor_sayilari.py, doğrulama: python simulasyon/dogrula.py -->
# Modül E — NLI kanıtı

**Ölçülen.** İlan becerisi ifadeleri kural tabanlı eşleştirmeyle ESCO kavramına bağlandı; kişi × beceri çiftlerinde E
(en yüksek entailment) ve M (en yüksek kosinüs) için sahip olunan / olunmayan ayrımının AUC'si; olumsuz ve abartılı
cümleler.

**Hipotezler.** H-E1 (örtük-yalnız kişide E katkı verir): *desteklenmiyor* — EN yalnız anlatılan becerilerde AUC E
0,60, M 0,64; ablasyonda E eklenince nDCG@10 0,347 → 0,266. H-E2 (olumsuz
cümle yanlış pozitif kanıt üretir): *destekleniyor* — olumsuzlanan 0,53, hiç geçmeyen 0,50. H-E3:
ayrıca hesaplanmadı; TR içerikte AUC 0,50.

**Sayılar.** EN açık becerilerde AUC E 0,63, M 0,86. Abartılı iddiadaki becerinin E'si
0,73, aynı kişinin diğer gerçek becerileri 0,57. Olumsuzlanan becerinin M'si 0,60 (etiket
cümlede geçtiği için), hiç geçmeyenin 0,25.

**Dosyalar.** `auc_mod.csv`, `etiket_ozet.csv`, `abarti.csv`, `kontrollu_mod_auc.csv`; şekil `sekiller/sekil3_kanit_auc.*`.
