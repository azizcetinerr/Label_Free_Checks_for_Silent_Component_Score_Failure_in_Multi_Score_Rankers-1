"""Registry of every number in the reports: key -> (source file [relative to simulasyon/], compute(df) -> number,
format). dogrula.py recomputes them from the source. Only the filter/column choices in this file are
"interpretation"; no number is typed in.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

F3, F2, F1, F0, P0, P1 = "{:.3f}", "{:.2f}", "{:.1f}", "{:.0f}", "{:.0%}", "{:.1%}"


def s(**k):
    """Row filter: s(column=value, ...)(df) -> df."""
    def f(df):
        m = pd.Series(True, index=df.index)
        for c, v in k.items():
            m &= df[c].astype(str) == str(v)
        if not m.any():
            raise KeyError(f"satır yok: {k}")
        return df[m]
    return f


def tek(filtre, sutun):
    def f(df):
        r = filtre(df)
        if len(r) != 1:
            raise ValueError(f"{len(r)} satır (1 beklenirdi): {sutun}")
        return float(r[sutun].iloc[0])
    return f


def ort(filtre, sutun, agirlik=None):
    def f(df):
        r = filtre(df)
        return float(np.average(r[sutun].astype(float), weights=r[agirlik] if agirlik else None))
    return f


def hucre(karsilastirma, cv_dil):
    """k of the 'k/10' cell count in D_karar.csv (seed x half cells where v3 is better)."""
    def f(df):
        r = s(karsilastirma=karsilastirma, cv_dil=cv_dil)(df)
        if len(r) != 1:
            raise ValueError(f"{len(r)} satır: {karsilastirma} {cv_dil}")
        return float(str(r["hucre_ayni_yon"].iloc[0]).split("/")[0])
    return f


def say(filtre):
    return lambda df: float(len(filtre(df)))


def hep(df):
    return df


A = "modul_A_ayristirici/"
B = "modul_B_cv_beceri/"
C = "modul_C_ilan_beceri/"
D = "modul_D_eslestirme/"
E = "modul_E_kanit/"
Fm = "modul_F_mektup/"
H = "modul_H_web/"
I_ = "modul_I_kisitlar/"
J = "modul_J_geri_bildirim/"
K = "modul_K_memnuniyet/"
L = "modul_L_adalet/"
M = "modul_M_saglamlik/"
KES = D + "kesif_ozet.csv"
KESK = D + "kesif_cv_yalniz.csv"

SAYILAR = {
    # ---- scale
    "n_kisi_degerlendirilen": (L + "kullanici.csv", say(hep), F0),
    "n_kisi_ayrisma_hatali_tr_tam": (A + "baslik_alarmi.csv", tek(s(cv_dil="tr_tam"), "n_cv"), F0),
    "n_kontrollu_kopya": (D + "kontrollu_kisi.csv", say(hep), F0),
    "n_kontrollu_temel": (D + "kontrollu_kisi.csv", lambda d: float(d["temel"].nunique()), F0),
    # ---- S1 parser
    "A_volun_ulasan": (A + "bolum_geri_kazanim.csv", tek(s(bolum="volun"), "ulasan_karakter_orani"), P1),
    "A_proj_ulasan": (A + "bolum_geri_kazanim.csv", tek(s(bolum="proj"), "ulasan_karakter_orani"), P1),
    "A_ortuk_ulasan": (A + "beceri_kaybi.csv", tek(s(kirilim="ortuk"), "ulasan_orani"), P0),
    "A_ortuk_volun_ulasan": (A + "beceri_kaybi.csv", tek(s(kirilim="volun"), "ulasan_orani"), P1),
    "A_tum_beceri_ulasan": (A + "beceri_kaybi.csv", tek(s(kirilim="hepsi"), "ulasan_orani"), P0),
    "A_trtam_hata": (A + "baslik_alarmi.csv", tek(s(cv_dil="tr_tam"), "hata_orani"), P0),
    "A_karisik_hata": (A + "baslik_alarmi.csv", tek(s(cv_dil="karisik_baslik"), "hata_orani"), P0),
    "A_bedel_en_A": (A + "kayip_bedeli_ozet.csv", tek(s(yari="A", cv_dil="en"), "ort"), F3),
    "A_bedel_en_A_alt": (A + "kayip_bedeli_ozet.csv", tek(s(yari="A", cv_dil="en"), "ga_alt"), F3),
    "A_bedel_en_A_ust": (A + "kayip_bedeli_ozet.csv", tek(s(yari="A", cv_dil="en"), "ga_ust"), F3),
    "A_bedel_en_B": (A + "kayip_bedeli_ozet.csv", tek(s(yari="B", cv_dil="en"), "ort"), F3),
    "A_bedel_en_B_alt": (A + "kayip_bedeli_ozet.csv", tek(s(yari="B", cv_dil="en"), "ga_alt"), F3),
    "A_bedel_en_B_ust": (A + "kayip_bedeli_ozet.csv", tek(s(yari="B", cv_dil="en"), "ga_ust"), F3),
    "A_bedel_kar_A": (A + "kayip_bedeli_ozet.csv", tek(s(yari="A", cv_dil="karisik_baslik"), "ort"), F3),
    "A_bedel_kar_B": (A + "kayip_bedeli_ozet.csv", tek(s(yari="B", cv_dil="karisik_baslik"), "ort"), F3),
    # ---- S2 skill extraction
    "B_duy_en_acik": (B + "duyarlilik_dil_mod.csv", tek(s(kol="ayristirilmis", cv_dil="en", mod="acik"), "duyarlilik_kavram"), P0),
    "B_duy_en_ortuk": (B + "duyarlilik_dil_mod.csv", tek(s(kol="ayristirilmis", cv_dil="en", mod="ortuk"), "duyarlilik_kavram"), P1),
    "B_duy_tr_acik": (B + "duyarlilik_dil_mod.csv", tek(s(kol="ayristirilmis", cv_dil="tr_icerik", mod="acik"), "duyarlilik_kavram"), P1),
    "B_duy_de_acik": (B + "duyarlilik_dil_mod.csv", tek(s(kol="ayristirilmis", cv_dil="de", mod="acik"), "duyarlilik_kavram"), P1),
    "B_duy_es_acik": (B + "duyarlilik_dil_mod.csv", tek(s(kol="ayristirilmis", cv_dil="es", mod="acik"), "duyarlilik_kavram"), P1),
    "B_sifir_tr": (B + "kesinlik_ozet.csv", tek(s(kol="ayristirilmis", cv_dil="tr_icerik"), "sifir_orani"), P0),
    "B_medyan_en": (B + "kesinlik_ozet.csv", tek(s(kol="ayristirilmis", cv_dil="en"), "cikan_medyan"), F0),
    "B_kes_en": (B + "kesinlik_ozet.csv", tek(s(kol="ayristirilmis", cv_dil="en"), "kesinlik_evren_ici"), P0),
    "B_disi_en": (B + "kesinlik_ozet.csv", tek(s(kol="ayristirilmis", cv_dil="en"), "evren_disi_payi"), P0),
    "C_duy_en": (C + "duyarlilik.csv", tek(s(kirilim="metin_dili", deger="en", tur="zorunlu"), "duyarlilik_suzulmus"), P0),
    "C_duy_fr": (C + "duyarlilik.csv", tek(s(kirilim="metin_dili", deger="fr", tur="zorunlu"), "duyarlilik_suzulmus"), P1),
    "C_duy_de": (C + "duyarlilik.csv", tek(s(kirilim="metin_dili", deger="de", tur="zorunlu"), "duyarlilik_suzulmus"), P1),
    "C_bos_de": (C + "ilan_ozet_dil.csv", tek(s(metin_dili="de"), "suz_bos_orani"), P0),
    "C_bos_fr": (C + "ilan_ozet_dil.csv", tek(s(metin_dili="fr"), "suz_bos_orani"), P0),
    "C_bos_es": (C + "ilan_ozet_dil.csv", tek(s(metin_dili="es"), "suz_bos_orani"), P0),
    "C_bos_en": (C + "ilan_ozet_dil.csv", tek(s(metin_dili="en"), "suz_bos_orani"), P1),
    "C_dil_istegi_listede": (C + "istek_temsili.csv", tek(s(istek="dil (yalnız dil isteği olan ilanlar)"), "listede_gecen_ilan_orani"), P0),
    # ---- S3 ranking (halves A and B together, from the person table kesif_cv_yalniz.csv)
    "D_v3": (KESK, lambda d: d["v3_noL"].mean(), F3),
    "D_M": (KESK, lambda d: d["yalniz_M"].mean(), F3),
    "D_bm25": (KESK, lambda d: d["bm25_cv"].mean(), F3),
    "D_tfidf": (KESK, lambda d: d["tfidf_cv"].mean(), F3),
    "D_bm25_mektup": (KESK, lambda d: d["bm25_cv_mektup"].mean(), F3),
    "D_v3_en_A": (KES, tek(s(yari="A", dil_grubu="en", karsilastirma="v3_noL - bm25_cv"), "v3_noL"), F3),
    "D_bm25_en_A": (KES, tek(s(yari="A", dil_grubu="en", karsilastirma="v3_noL - bm25_cv"), "diger"), F3),
    "D_fark_en_A": (KES, tek(s(yari="A", dil_grubu="en", karsilastirma="v3_noL - bm25_cv"), "fark"), F3),
    "D_fark_en_A_alt": (KES, tek(s(yari="A", dil_grubu="en", karsilastirma="v3_noL - bm25_cv"), "ga_alt"), F3),
    "D_fark_en_A_ust": (KES, tek(s(yari="A", dil_grubu="en", karsilastirma="v3_noL - bm25_cv"), "ga_ust"), F3),
    "D_fark_en_B": (KES, tek(s(yari="B", dil_grubu="en", karsilastirma="v3_noL - bm25_cv"), "fark"), F3),
    "D_fark_tr_A": (KES, tek(s(yari="A", dil_grubu="tr", karsilastirma="v3_noL - bm25_cv"), "fark"), F3),
    "D_fark_tr_A_alt": (KES, tek(s(yari="A", dil_grubu="tr", karsilastirma="v3_noL - bm25_cv"), "ga_alt"), F3),
    "D_fark_tr_A_ust": (KES, tek(s(yari="A", dil_grubu="tr", karsilastirma="v3_noL - bm25_cv"), "ga_ust"), F3),
    "D_v3_tr_A": (KES, tek(s(yari="A", dil_grubu="tr", karsilastirma="v3_noL - bm25_cv"), "v3_noL"), F3),
    "D_v3_esde_A": (KES, tek(s(yari="A", dil_grubu="es_de", karsilastirma="v3_noL - bm25_cv"), "v3_noL"), F3),
    "D_fark_etiket_dusuk_A": (D + "kesif_etiket_payi.csv", tek(s(yari="A", etiket_payi="0-0.2"), "fark"), F3),
    "D_fark_etiket_yuksek_A": (D + "kesif_etiket_payi.csv", tek(s(yari="A", etiket_payi="0.6-1"), "fark"), F3),
    "D_fark_etiket_dusuk_B": (D + "kesif_etiket_payi.csv", tek(s(yari="B", etiket_payi="0-0.2"), "fark"), F3),
    "D_fark_etiket_yuksek_B": (D + "kesif_etiket_payi.csv", tek(s(yari="B", etiket_payi="0.6-1"), "fark"), F3),
    "D_karar_bm25_en": (D + "D_karar.csv", hucre("v3_noL - bm25", "en"), F0),
    "D_karar_pop_en": (D + "D_karar.csv", hucre("v3_noL - populerlik", "en"), F0),
    "D_karar_yogun_tr": (D + "D_karar.csv", hucre("v3_noL - yogun", "tr_icerik"), F0),
    "D_doz1": (D + "doz_yanit.csv", tek(s(deger=1), "nDCG@10_b"), F3),
    "D_doz2": (D + "doz_yanit.csv", tek(s(deger=2), "nDCG@10_b"), F3),
    "D_doz6": (D + "doz_yanit.csv", tek(s(deger=6), "nDCG@10_b"), F3),
    "D_mod_acik": (D + "mod.csv", tek(s(deger="acik"), "nDCG@10_b"), F3),
    "D_mod_ortuk": (D + "mod.csv", tek(s(deger="ortuk"), "nDCG@10_b"), F3),
    "D_mod_ikisi": (D + "mod.csv", tek(s(deger="ikisi"), "nDCG@10_b"), F3),
    "D_bicim_etiket": (D + "bicim.csv", tek(s(deger="etiket"), "nDCG@10_b"), F3),
    "D_bicim_ust": (D + "bicim.csv", tek(s(deger="ust"), "nDCG@10_b"), F3),
    "D_bicim_es": (D + "bicim.csv", tek(s(deger="es_anlam"), "nDCG@10_b"), F3),
    "D_bicim_yazim": (D + "bicim.csv", tek(s(deger="yazim_hatasi"), "nDCG@10_b"), F3),
    "G_mmr07": ("sekiller/sekil2_mmr.csv", tek(s(**{"lambda": 0.7}), "nDCG10_b"), F3),
    "G_mmr10": ("sekiller/sekil2_mmr.csv", tek(s(**{"lambda": 1.0}), "nDCG10_b"), F3),
    "G_ild07": ("sekiller/sekil2_mmr.csv", tek(s(**{"lambda": 0.7}), "ILD10"), F3),
    "G_ild10": ("sekiller/sekil2_mmr.csv", tek(s(**{"lambda": 1.0}), "ILD10"), F3),
    "E_auc_en_ortuk": ("sekiller/sekil3_kanit_auc.csv", tek(s(dil_grubu="en", mod="ortuk"), "auc_E"), F2),
    "M_auc_en_ortuk": ("sekiller/sekil3_kanit_auc.csv", tek(s(dil_grubu="en", mod="ortuk"), "auc_M"), F2),
    "E_auc_en_acik": ("sekiller/sekil3_kanit_auc.csv", tek(s(dil_grubu="en", mod="acik"), "auc_E"), F2),
    "M_auc_en_acik": ("sekiller/sekil3_kanit_auc.csv", tek(s(dil_grubu="en", mod="acik"), "auc_M"), F2),
    "E_auc_tr_ortuk": ("sekiller/sekil3_kanit_auc.csv", tek(s(dil_grubu="tr", mod="ortuk"), "auc_E"), F2),
    "E_olumsuz": (E + "etiket_ozet.csv", ort(s(etiket="olumsuz"), "E_ort", "n"), F2),
    "E_yok": (E + "etiket_ozet.csv", ort(s(etiket="yok"), "E_ort", "n"), F2),
    "E_ortuk": (E + "etiket_ozet.csv", ort(s(etiket="ortuk"), "E_ort", "n"), F2),
    "M_olumsuz": (E + "etiket_ozet.csv", ort(s(etiket="olumsuz"), "M_ort", "n"), F2),
    "M_yok": (E + "etiket_ozet.csv", ort(s(etiket="yok"), "M_ort", "n"), F2),
    "E_abarti": (E + "abarti.csv", tek(hep, "E_ort_abarti"), F2),
    "E_abarti_diger": (E + "abarti.csv", tek(hep, "E_ort_ayni_kisi_diger_var"), F2),
    "F_auc_yuksek": (Fm + "L_auc_ozet.csv", ort(s(duzey="yuksek"), "auc_ort", "auc_n"), F2),
    "F_auc_genel": (Fm + "L_auc_ozet.csv", ort(s(duzey="genel"), "auc_ort", "auc_n"), F2),
    "F_L_genel": (Fm + "L_auc_ozet.csv", ort(s(duzey="genel"), "L_ort", "auc_n"), F1),
    "F_L_ilgisiz": (Fm + "L_auc_ozet.csv", ort(s(duzey="ilgisiz"), "L_ort", "auc_n"), F1),
    "F_fark_yuksek": (Fm + "L_ndcg_farki.csv", ort(s(duzey="yuksek"), "fark_v3L_eksi_v3noL", "n"), F3),
    "F_fark_genel": (Fm + "L_ndcg_farki.csv", ort(s(duzey="genel"), "fark_v3L_eksi_v3noL", "n"), F3),
    "F_fark_ilgisiz": (Fm + "L_ndcg_farki.csv", ort(s(duzey="ilgisiz"), "fark_v3L_eksi_v3noL", "n"), F3),
    # ---- S4 constraints
    "I_ihlal_A": (I_ + "ihlal_grup_ozet.csv", tek(s(grup="hepsi", yari="A"), "ihlal@10_ort"), P0),
    "I_taban_A": (I_ + "ihlal_grup_ozet.csv", tek(s(grup="hepsi", yari="A"), "taban_ihlal_ort"), P0),
    "I_ihlal_B": (I_ + "ihlal_grup_ozet.csv", tek(s(grup="hepsi", yari="B"), "ihlal@10_ort"), P0),
    "I_ihlal_yas": (I_ + "ihlal_grup_ozet.csv", ort(s(grup="yas_31_arti"), "ihlal@10_ort", "n_kisi"), P0),
    "I_ihlal_b1": (I_ + "ihlal_grup_ozet.csv", ort(s(grup="ingilizce_B1_alti"), "ihlal@10_ort", "n_kisi"), P0),
    "I_ihlal_esc": (I_ + "ihlal_grup_ozet.csv", ort(s(grup="esc_disi_ikamet"), "ihlal@10_ort", "n_kisi"), P0),
    "I_filtre_ihlal": (I_ + "filtre_kollari.csv", ort(s(kol="filtre_gercekci"), "ihlal10", "n"), P0),
    "I_filtre_ndcg": (I_ + "filtre_kollari.csv", ort(s(kol="filtre_gercekci"), "nDCG10_rel", "n"), F3),
    "I_ust_ndcg": (I_ + "filtre_kollari.csv", ort(s(kol="filtre_ust_sinir"), "nDCG10_rel", "n"), F3),
    "I_v3_ndcg": (I_ + "filtre_kollari.csv", ort(s(kol="v3_noL"), "nDCG10_rel", "n"), F3),
    "I_gercek_yas": (I_ + "gercek_istek_sikligi.csv", tek(hep, "yas_yazili"), P0),
    "I_gercek_dil": (I_ + "gercek_istek_sikligi.csv", tek(hep, "dil_duzeyi_yazili"), P1),
    "I_gercek_ehliyet": (I_ + "gercek_istek_sikligi.csv", tek(hep, "ehliyet_yazili"), P1),
    "I_gercek_sb": (I_ + "gercek_istek_sikligi.csv", tek(hep, "yapilandirilmis_son_basvuru"), P0),
    "I_gercek_n": (I_ + "gercek_istek_sikligi.csv", tek(hep, "n_ilan"), F0),
    # ---- S5 satisfaction / power
    "K_v3_fayda": (K + "ozet.csv", ort(s(agirlik="W1", sistem="v3_noL"), "fayda@10", "n"), F3),
    "K_bm25_fayda": (K + "ozet.csv", ort(s(agirlik="W1", sistem="bm25"), "fayda@10", "n"), F3),
    "K_rast_fayda": (K + "ozet.csv", ort(s(agirlik="W1", sistem="rastgele"), "fayda@10", "n"), F3),
    "K_orakl_fayda": (K + "ozet.csv", ort(s(agirlik="W1", sistem="orakl_rel"), "fayda@10", "n"), F3),
    "K_v3_puan": (K + "ozet.csv", ort(s(agirlik="W1", sistem="v3_noL"), "memnuniyet", "n"), F2),
    "K_bm25_puan": (K + "ozet.csv", ort(s(agirlik="W1", sistem="bm25"), "memnuniyet", "n"), F2),
    "K_rast_puan": (K + "ozet.csv", ort(s(agirlik="W1", sistem="rastgele"), "memnuniyet", "n"), F2),
    "K_v3_bos": (K + "ozet.csv", ort(s(agirlik="W1", sistem="v3_noL"), "bos_oturum", "n"), P0),
    "K_duy_v3_p05": (K + "duyarlilik.csv", ort(s(sistem="v3_noL"), "p05"), F3),
    "K_duy_v3_p95": (K + "duyarlilik.csv", ort(s(sistem="v3_noL"), "p95"), F3),
    "K_duy_bm25": (K + "duyarlilik.csv", ort(s(sistem="bm25"), "fayda10"), F3),
    "K_duy_v3": (K + "duyarlilik.csv", ort(s(sistem="v3_noL"), "fayda10"), F3),
    "J_A_fayda": (J + "ozet.csv", tek(s(yari="A", kosul="w0.3", agirlik="W1", kol="A"), "fayda10"), F3),
    "J_B_fayda": (J + "ozet.csv", tek(s(yari="A", kosul="w0.3", agirlik="W1", kol="B"), "fayda10"), F3),
    "J_A_puan": (J + "ozet.csv", tek(s(yari="A", kosul="w0.3", agirlik="W1", kol="A"), "memnuniyet"), F2),
    "J_B_puan": (J + "ozet.csv", tek(s(yari="A", kosul="w0.3", agirlik="W1", kol="B"), "memnuniyet"), F2),
    "J_B_fayda_Byari": (J + "ozet.csv", tek(s(yari="B", kosul="w0.3", agirlik="W1", kol="B"), "fayda10"), F3),
    "J_A_fayda_Byari": (J + "ozet.csv", tek(s(yari="B", kosul="w0.3", agirlik="W1", kol="A"), "fayda10"), F3),
    "J_B_spam": (J + "ozet.csv", tek(s(yari="A", kosul="w0.3_spam", agirlik="W1", kol="B"), "fayda10"), F3),
    "J_B_r20": (J + "ozet.csv", tek(s(yari="A", kosul="w0.3_rastgele20", agirlik="W1", kol="B"), "fayda10"), F3),
    "J_B_dugme": (J + "ozet.csv", tek(s(yari="A", kosul="dugme_w1", agirlik="W1", kol="B"), "fayda10"), F3),
    "J_yeni_A": (J + "ozet.csv", tek(s(yari="A", kosul="w0.3", agirlik="W1", kol="A"), "yeni_ilan_payi"), P1),
    "J_yeni_dugme": (J + "ozet.csv", tek(s(yari="A", kosul="dugme_w1", agirlik="W1", kol="B"), "yeni_ilan_payi"), P1),
    "J_guc_puan_300": (J + "guc_analizi.csv", tek(s(metrik="memnuniyet", n_kol_basina=300), "guc"), P0),
    "J_guc_puan_100": (J + "guc_analizi.csv", tek(s(metrik="memnuniyet", n_kol_basina=100), "guc"), P0),
    "J_guc_fayda_100": (J + "guc_analizi.csv", tek(s(metrik="fayda@10", n_kol_basina=100), "guc"), P0),
    "J_guc_fayda_200": (J + "guc_analizi.csv", tek(s(metrik="fayda@10", n_kol_basina=200), "guc"), P0),
    # ---- S6 fairness
    "L_gini_v3": (L + "exposure_ozet.csv", ort(hep, "gini_v3"), F2),
    "L_gini_orakl": (L + "exposure_ozet.csv", ort(hep, "gini_orakl"), F2),
    "L_gorunmez_v3": (L + "exposure_ozet.csv", ort(hep, "hic_gorunmeyen_v3"), P0),
    "L_gorunmez_orakl": (L + "exposure_ozet.csv", ort(hep, "hic_gorunmeyen_orakl"), P0),
    "L_liyakat_fr": (L + "ilan_grup_exposure.csv", ort(s(kirilim="metin_dili", deger="fr"), "liyakat_orani"), F2),
    "L_liyakat_es": (L + "ilan_grup_exposure.csv", ort(s(kirilim="metin_dili", deger="es"), "liyakat_orani"), F2),
    "L_liyakat_de": (L + "ilan_grup_exposure.csv", ort(s(kirilim="metin_dili", deger="de"), "liyakat_orani"), F2),
    "L_liyakat_en": (L + "ilan_grup_exposure.csv", ort(s(kirilim="metin_dili", deger="en"), "liyakat_orani"), F2),
    "L_liyakat_Q1": (L + "ilan_grup_exposure.csv", ort(s(kirilim="uzunluk", deger="Q1"), "liyakat_orani"), F2),
    "L_liyakat_Q4": (L + "ilan_grup_exposure.csv", ort(s(kirilim="uzunluk", deger="Q4"), "liyakat_orani"), F2),
    "L_tr_ndcg": (L + "kullanici.csv", lambda d: d.loc[d["cv_dil"] == "tr_icerik", "nDCG@10_b"].mean(), F3),
    "L_en_ndcg": (L + "kullanici.csv", lambda d: d.loc[d["cv_dil"] == "en", "nDCG@10_b"].mean(), F3),
    "L_esc_ndcg": (L + "kullanici.csv", lambda d: d.loc[d["esc_disi"], "nDCG@10_b"].mean(), F3),
    "L_az_ndcg": (L + "kullanici.csv", lambda d: d.loc[d["az_acik_beceri"], "nDCG@10_b"].mean(), F3),
    "L_cok_ndcg": (L + "kullanici.csv", lambda d: d.loc[d["cok_acik_beceri"], "nDCG@10_b"].mean(), F3),
    "H_icerik_v3": (H + "kollar_ozet.csv", ort(s(kol="v3", cv_grubu="en_disi_cv"), "icerik_dilinde_ilan@10", "n"), P0),
    "H_icerik_dil": (H + "kollar_ozet.csv", ort(s(kol="dil", cv_grubu="en_disi_cv"), "icerik_dilinde_ilan@10", "n"), P0),
    "H_ndcg_fark_dil": (H + "kollar_ozet.csv", ort(s(kol="dil", cv_grubu="en_disi_cv"), "nDCG@10_b_fark_v3", "n"), F3),
    "H_ndcg_fark_ulke": (H + "kollar_ozet.csv", ort(s(kol="ulke_filtre", cv_grubu="en_cv"), "nDCG@10_b_fark_v3", "n"), F3),
    "H_karisik_yanlis": (H + "cv_dil_tespiti.csv",
                         lambda d: 1 - float(s(cv_dil="karisik_baslik")(d)["en"].iloc[0]) / float(s(cv_dil="karisik_baslik")(d).iloc[0, 1:].sum()), P0),
    "H_de_yanlis": (H + "cv_dil_tespiti.csv",
                    lambda d: 1 - float(s(cv_dil="de")(d)["de"].iloc[0]) / float(s(cv_dil="de")(d).iloc[0, 1:].sum()), P0),
    # ---- S7 robustness
    "M_dil_en": (M + "dil_kopyalari.csv", tek(s(deger="en"), "nDCG@10_b"), F3),
    "M_dil_tr": (M + "dil_kopyalari.csv", tek(s(deger="tr_icerik"), "nDCG@10_b"), F3),
    "M_dil_trtam": (M + "dil_kopyalari.csv", tek(s(deger="tr_tam"), "nDCG@10_b"), F3),
    "M_dil_de": (M + "dil_kopyalari.csv", tek(s(deger="de"), "nDCG@10_b"), F3),
    "M_dil_es": (M + "dil_kopyalari.csv", tek(s(deger="es"), "nDCG@10_b"), F3),
    "M_jac_tr": (M + "karsi_olgusal.csv", tek(s(kopya="dil=tr_icerik"), "jaccard10"), F2),
    "M_jac_yazim": (M + "karsi_olgusal.csv", ort(s(deney="ilgisiz"), "jaccard10", "n"), F2),
    "M_ayni_cihaz": (M + "belirlenimcilik.csv", tek(s(karsilastirma="mps_1 vs mps_2"), "ayni_sira"), P0),
    "M_mps_cpu_tam": (M + "belirlenimcilik.csv", tek(s(karsilastirma="mps_1 vs cpu_1"), "ayni_sira"), P0),
    "M_mps_cpu_jac": (M + "belirlenimcilik.csv", tek(s(karsilastirma="mps_1 vs cpu_1"), "jaccard10"), F2),
    "M_belir_n": (M + "belirlenimcilik.csv", tek(s(karsilastirma="mps_1 vs cpu_1"), "n"), F0),
}


# v3 internal ablation (M only -> +E -> +MMR) and baselines: ozet_tablolar.py, from metrik_kisi.csv of the 10 pure runs
SAYILAR.update({
    "G_abl_M": ("ozet/ablasyon.csv", tek(s(sistem="yalniz_M"), "nDCG@10_b"), F3),
    "G_abl_ME": ("ozet/ablasyon.csv", tek(s(sistem="v3_noL_mmrsiz"), "nDCG@10_b"), F3),
    "G_abl_v3": ("ozet/ablasyon.csv", tek(s(sistem="v3_noL"), "nDCG@10_b"), F3),
    "G_abl_E": ("ozet/ablasyon.csv", tek(s(sistem="yalniz_E"), "nDCG@10_b"), F3),
    "G_abl_rast": ("ozet/ablasyon.csv", tek(s(sistem="rastgele"), "nDCG@10_b"), F3),
    "G_abl_pop": ("ozet/ablasyon.csv", tek(s(sistem="populerlik"), "nDCG@10_b"), F3),
    "G_abl_orakl": ("ozet/ablasyon.csv", tek(s(sistem="orakl_rel"), "nDCG@10_b"), F3),
    "G_abl_zskor": ("ozet/ablasyon.csv", tek(s(sistem="v3_noL_zskor"), "nDCG@10_b"), F3),
    "G_abl_k0": ("ozet/ablasyon.csv", tek(s(sistem="v3_noL_k=0"), "nDCG@10_b"), F3),
    "G_abl_k10": ("ozet/ablasyon.csv", tek(s(sistem="v3_noL_k=10"), "nDCG@10_b"), F3),
    "G_abl_yogun_A": ("ozet/ablasyon_yari.csv", tek(s(sistem="yogun", yari="A"), "nDCG@10_b"), F3),
    "G_abl_yogun_B": ("ozet/ablasyon_yari.csv", tek(s(sistem="yogun", yari="B"), "nDCG@10_b"), F3),
    "G_abl_v3L_A": ("ozet/ablasyon_yari.csv", tek(s(sistem="v3_L", yari="A"), "nDCG@10_b"), F3),
    "G_abl_v3L_B": ("ozet/ablasyon_yari.csv", tek(s(sistem="v3_L", yari="B"), "nDCG@10_b"), F3),
    "G_abl_v3_A": ("ozet/ablasyon_yari.csv", tek(s(sistem="v3_noL", yari="A"), "nDCG@10_b"), F3),
    "G_abl_v3_B": ("ozet/ablasyon_yari.csv", tek(s(sistem="v3_noL", yari="B"), "nDCG@10_b"), F3),
})

# numbers that may appear in templates without a placeholder: years, (configuration) constants, section/question numbers, scale design
IZINLI_SAYILAR = {str(x) for x in range(0, 21)} | {
    "2026", "2025", "2024", "2026-12-12", "30", "25", "50", "87", "100", "120", "200", "300", "400", "500", "600",
    "904", "1000", "2000", "0.1", "0.2", "0.3", "0.5", "0.7", "0.4", "0.45", "0.6", "0.8", "0.9", "1.0", "0.1654", "0.7834",
    "5000", "3.5", "7.2", "95", "0.05", "0.02", "909", "26", "31", "35", "18", "840", "440", "40", "24", "-0.7", "0.25", "8", "1.5"}


def _gunluk(yari, kol, sutun="gini"):
    def f(d):
        r = d[(d["calisma"].str[-1] == yari) & (d["kosul"] == "w0.3") & (d["agirlik"] == "W1") & (d["kol"] == kol)]
        if r.empty:
            raise KeyError("gunluk boş")
        return float(r[sutun].mean())
    return f


EK = D + "ekilmis_sira.csv"
SAYILAR.update({
    "B_duy_en_etiket": (B + "duyarlilik_dil_bicim.csv", tek(s(kol="ayristirilmis", cv_dil="en", bicim="etiket"), "duyarlilik_kavram"), P0),
    "B_duy_en_ust": (B + "duyarlilik_dil_bicim.csv", tek(s(kol="ayristirilmis", cv_dil="en", bicim="ust"), "duyarlilik_kavram"), P1),
    "J_gini_AA": (J + "gunluk.csv", _gunluk("A", "A"), F3),
    "J_gini_AB": (J + "gunluk.csv", _gunluk("A", "B"), F3),
    "J_gini_BA": (J + "gunluk.csv", _gunluk("B", "A"), F3),
    "J_gini_BB": (J + "gunluk.csv", _gunluk("B", "B"), F3),
    "J_son10_AA": (J + "ozet.csv", tek(s(yari="A", kosul="w0.3", agirlik="W1", kol="A"), "fayda10_son10gun"), F3),
    "J_son10_AB": (J + "ozet.csv", tek(s(yari="A", kosul="w0.3", agirlik="W1", kol="B"), "fayda10_son10gun"), F3),
    "J_son10_BA": (J + "ozet.csv", tek(s(yari="B", kosul="w0.3", agirlik="W1", kol="A"), "fayda10_son10gun"), F3),
    "J_son10_BB": (J + "ozet.csv", tek(s(yari="B", kosul="w0.3", agirlik="W1", kol="B"), "fayda10_son10gun"), F3),
    "EK_v3_med": (EK, tek(s(sistem="v3_noL", dil_grubu="en", tur="kapsama_1.0"), "medyan_sira"), F0),
    "EK_M_med": (EK, tek(s(sistem="yalniz_M", dil_grubu="en", tur="kapsama_1.0"), "medyan_sira"), F0),
    "EK_bm25_med": (EK, tek(s(sistem="bm25", dil_grubu="en", tur="kapsama_1.0"), "medyan_sira"), F0),
    "EK_rast_med": (EK, tek(s(sistem="rastgele", dil_grubu="en", tur="kapsama_1.0"), "medyan_sira"), F0),
    "EK_v3_ilk10": (EK, tek(s(sistem="v3_noL", dil_grubu="en", tur="kapsama_1.0"), "ilk10"), P0),
    "EK_bm25_ilk10": (EK, tek(s(sistem="bm25", dil_grubu="en", tur="kapsama_1.0"), "ilk10"), P0),
    "EK_v3_med03": (EK, tek(s(sistem="v3_noL", dil_grubu="en", tur="kapsama_0.3"), "medyan_sira"), F0),
    "EK_n_en": (EK, tek(s(sistem="v3_noL", dil_grubu="en", tur="kapsama_1.0"), "n"), F0),
})

MB = M + "bicim.csv"
SAYILAR.update({
    **{f"MB_jac_{a}": (MB, tek(s(donusum=a), "jaccard10"), F2)
       for a in ("kucuk", "buyuk", "sira", "birlestir", "yazim1", "yazim5", "dolgu", "tekrar", "doldurma", "maskeli")},
    **{f"MB_fark_{a}": (MB, tek(s(donusum=a), "ndcg_b_fark"), F3) for a in ("buyuk", "birlestir", "doldurma", "yazim5")},
    "MB_fark_birlestir_alt": (MB, tek(s(donusum="birlestir"), "ga_alt"), F3),
    "MB_fark_birlestir_ust": (MB, tek(s(donusum="birlestir"), "ga_ust"), F3),
    "MB_fark_doldurma_alt": (MB, tek(s(donusum="doldurma"), "ga_alt"), F3),
    "MB_fark_doldurma_ust": (MB, tek(s(donusum="doldurma"), "ga_ust"), F3),
    "MB_beceri_buyuk": (MB, tek(s(donusum="buyuk"), "n_cv_beceri"), F1),
    "MB_beceri_orijinal": (MB, tek(s(donusum="orijinal"), "n_cv_beceri"), F1),
    "MB_beceri_yazim5": (MB, tek(s(donusum="yazim5"), "n_cv_beceri"), F1),
    "MB_dold_once": (MB, tek(s(donusum="doldurma"), "doldurma_konusu10_orijinal"), P1),
    "MB_dold_sonra": (MB, tek(s(donusum="doldurma"), "doldurma_konusu10"), P0),
    "M_thr_ayni": (M + "belirlenimcilik.csv", tek(s(karsilastirma="thr1 vs thr4"), "ayni_sira"), P0),
})

# Additional arms (2026-12-13, after the download approval): real Chrome comparison and machine translation
SEL = A + "selenium_karsilastirma.csv"
MT = B + "mt_kolu.csv"
SAYILAR.update({
    "A_sel_n": (SEL, lambda d: float(len(d)), F0),
    "A_sel_metin": (SEL, lambda d: float(d["metin_ayni"].sum()), F0),
    "A_sel_beceri": (SEL, lambda d: float(d["beceri_ayni"].sum()), F0),
    "A_sel_hata": (SEL, lambda d: float(d["hata_ayni"].sum()), F0),
    "A_sel_trtam": (SEL, lambda d: float((d["hata_chrome"] == "EuropassHeadingLanguageError").sum()), F0),
    **{f"B_mt_ndcg_{k}": (MT, tek(s(satir=k), "ndcg_b"), F3) for k in ("en", "tr_icerik", "tr_mt")},
    **{f"B_mt_duy_{k}": (MT, tek(s(satir=k), "duy_acik"), P1 if k == "tr_icerik" else P0) for k in ("en", "tr_icerik", "tr_mt")},
    **{f"B_mt_sifir_{k}": (MT, tek(s(satir=k), "sifir_beceri"), P0) for k in ("tr_icerik", "tr_mt")},
    "B_mt_jac": (MT, tek(s(satir="tr_mt"), "jaccard10_en"), F2),
    "B_mt_n": (MT, tek(s(satir="tr_mt"), "n"), F0),
    **{f"B_mt_{a}{u}": (MT, tek(s(satir=f"{a}_ndcg_b"), c), F3)
       for a in ("fark_mt_tr", "fark_en_mt") for u, c in (("", "ndcg_b"), ("_alt", "ga_alt"), ("_ust", "ga_ust"))},
})

# Manuscript table-gap round (2026-12-13): dense baseline with the CV text only (exploratory)
KY = D + "kesif_yogun_ozet.csv"
SAYILAR.update({
    "D_yogun_cv": (KY, tek(s(yari="AB", dil_grubu="hepsi"), "yogun_cv"), F3),
    "D_yogun_cv_A": (KY, tek(s(yari="A", dil_grubu="hepsi"), "yogun_cv"), F3),
    "D_yogun_cv_B": (KY, tek(s(yari="B", dil_grubu="hepsi"), "yogun_cv"), F3),
    "D_yogun_mektup_A": (KY, tek(s(yari="A", dil_grubu="hepsi"), "yogun_cv_mektup"), F3),
    "D_yogun_mektup_B": (KY, tek(s(yari="B", dil_grubu="hepsi"), "yogun_cv_mektup"), F3),
    "D_yogun_cv_n": (KY, tek(s(yari="AB", dil_grubu="hepsi"), "n"), F0),
})
