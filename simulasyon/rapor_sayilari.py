"""Registry of every number in the reports: key -> (source file, compute(df) -> number, format)."""
from __future__ import annotations

import numpy as np
import pandas as pd

F3, F2, F1, F0, P0, P1 = "{:.3f}", "{:.2f}", "{:.1f}", "{:.0f}", "{:.0%}", "{:.1%}"


def s(**k):
    def f(df):
        m = pd.Series(True, index=df.index)
        for c, v in k.items():
            m &= df[c].astype(str) == str(v)
        if not m.any():
            raise KeyError(f"satır yok: {k}")
        return df[m]
    return f


def tek(dosya, sutun, bicim, /, **secim):
    def f(df):
        r = s(**secim)(df)
        if len(r) != 1:
            raise ValueError(f"{len(r)} satır (1 beklenirdi): {sutun}")
        return float(r[sutun].iloc[0])
    return dosya, f, bicim


def ort(dosya, sutun, bicim, agirlik=None, /, **secim):
    def f(df):
        r = s(**secim)(df)
        return float(np.average(r[sutun].astype(float), weights=r[agirlik] if agirlik else None))
    return dosya, f, bicim


def hucre(karsilastirma, cv_dil):
    def f(df):
        r = s(karsilastirma=karsilastirma, cv_dil=cv_dil)(df)
        if len(r) != 1:
            raise ValueError(f"{len(r)} satır: {karsilastirma} {cv_dil}")
        return float(str(r["hucre_ayni_yon"].iloc[0]).split("/")[0])
    return f


def yanlis_dil(cv_dil, dogru):
    def f(df):
        r = s(cv_dil=cv_dil)(df)
        return 1 - float(r[dogru].iloc[0]) / float(r.iloc[0, 1:].sum())
    return "modul_H_web/cv_dil_tespiti.csv", f, P0


def gini(yari, kol):
    def f(df):
        r = s(kosul="w0.3", agirlik="W1", kol=kol)(df)
        return float(r.loc[r["calisma"].str[-1] == yari, "gini"].mean())
    return "modul_J_geri_bildirim/gunluk.csv", f, F3


A, B, C = "modul_A_ayristirici/", "modul_B_cv_beceri/", "modul_C_ilan_beceri/"
D, E, Fm = "modul_D_eslestirme/", "modul_E_kanit/", "modul_F_mektup/"
H, I_, J = "modul_H_web/", "modul_I_kisitlar/", "modul_J_geri_bildirim/"
K, L, M = "modul_K_memnuniyet/", "modul_L_adalet/", "modul_M_saglamlik/"
NB = "nDCG@10_b"
GA = (("", "fark"), ("_alt", "ga_alt"), ("_ust", "ga_ust"))

SAYILAR = {
    "n_kisi_degerlendirilen": (L + "kullanici.csv", len, F0),
    "n_kisi_ayrisma_hatali_tr_tam": tek(A + "baslik_alarmi.csv", "n_cv", F0, cv_dil="tr_tam"),
    "n_kontrollu_kopya": (D + "kontrollu_kisi.csv", len, F0),
    "n_kontrollu_temel": (D + "kontrollu_kisi.csv", lambda d: d["temel"].nunique(), F0),
}

BOLUM, KAYIP, ALARM = A + "bolum_geri_kazanim.csv", A + "beceri_kaybi.csv", A + "baslik_alarmi.csv"
BEDEL, SEL = A + "kayip_bedeli_ozet.csv", A + "selenium_karsilastirma.csv"
SAYILAR.update({
    **{f"A_{b}_ulasan": tek(BOLUM, "ulasan_karakter_orani", P1, bolum=b) for b in ("volun", "proj")},
    "A_ortuk_ulasan": tek(KAYIP, "ulasan_orani", P0, kirilim="ortuk"),
    "A_ortuk_volun_ulasan": tek(KAYIP, "ulasan_orani", P1, kirilim="volun"),
    "A_tum_beceri_ulasan": tek(KAYIP, "ulasan_orani", P0, kirilim="hepsi"),
    "A_trtam_hata": tek(ALARM, "hata_orani", P0, cv_dil="tr_tam"),
    "A_karisik_hata": tek(ALARM, "hata_orani", P0, cv_dil="karisik_baslik"),
    **{f"A_bedel_en_{y}{u}": tek(BEDEL, c, F3, yari=y, cv_dil="en")
       for y in "AB" for u, c in (("", "ort"), ("_alt", "ga_alt"), ("_ust", "ga_ust"))},
    **{f"A_bedel_kar_{y}": tek(BEDEL, "ort", F3, yari=y, cv_dil="karisik_baslik") for y in "AB"},
    "A_sel_n": (SEL, len, F0),
    **{f"A_sel_{a}": (SEL, lambda d, c=f"{a}_ayni": float(d[c].sum()), F0) for a in ("metin", "beceri", "hata")},
    "A_sel_trtam": (SEL, lambda d: float((d["hata_chrome"] == "EuropassHeadingLanguageError").sum()), F0),
})

MOD, BICIM, KES = B + "duyarlilik_dil_mod.csv", B + "duyarlilik_dil_bicim.csv", B + "kesinlik_ozet.csv"
DUY, MT = C + "duyarlilik.csv", B + "mt_kolu.csv"
AYR = {"kol": "ayristirilmis"}
SAYILAR.update({
    **{f"B_duy_{a}_{mod}": tek(MOD, "duyarlilik_kavram", b, cv_dil=dil, mod=mod, **AYR)
       for a, dil, mod, b in (("en", "en", "acik", P0), ("en", "en", "ortuk", P1), ("tr", "tr_icerik", "acik", P1),
                              ("de", "de", "acik", P1), ("es", "es", "acik", P1))},
    "B_duy_en_etiket": tek(BICIM, "duyarlilik_kavram", P0, cv_dil="en", bicim="etiket", **AYR),
    "B_duy_en_ust": tek(BICIM, "duyarlilik_kavram", P1, cv_dil="en", bicim="ust", **AYR),
    "B_sifir_tr": tek(KES, "sifir_orani", P0, cv_dil="tr_icerik", **AYR),
    "B_medyan_en": tek(KES, "cikan_medyan", F0, cv_dil="en", **AYR),
    "B_kes_en": tek(KES, "kesinlik_evren_ici", P0, cv_dil="en", **AYR),
    "B_disi_en": tek(KES, "evren_disi_payi", P0, cv_dil="en", **AYR),
    **{f"C_duy_{d}": tek(DUY, "duyarlilik_suzulmus", b, kirilim="metin_dili", deger=d, tur="zorunlu")
       for d, b in (("en", P0), ("fr", P1), ("de", P1))},
    **{f"C_bos_{d}": tek(C + "ilan_ozet_dil.csv", "suz_bos_orani", b, metin_dili=d)
       for d, b in (("de", P0), ("fr", P0), ("es", P0), ("en", P1))},
    "C_dil_istegi_listede": tek(C + "istek_temsili.csv", "listede_gecen_ilan_orani", P0,
                                istek="dil (yalnız dil isteği olan ilanlar)"),
    **{f"B_mt_ndcg_{k}": tek(MT, "ndcg_b", F3, satir=k) for k in ("en", "tr_icerik", "tr_mt")},
    **{f"B_mt_duy_{k}": tek(MT, "duy_acik", b, satir=k) for k, b in (("en", P0), ("tr_icerik", P1), ("tr_mt", P0))},
    **{f"B_mt_sifir_{k}": tek(MT, "sifir_beceri", P0, satir=k) for k in ("tr_icerik", "tr_mt")},
    "B_mt_jac": tek(MT, "jaccard10_en", F2, satir="tr_mt"),
    "B_mt_n": tek(MT, "n", F0, satir="tr_mt"),
    **{f"B_mt_{a}{u}": tek(MT, c, F3, satir=f"{a}_ndcg_b")
       for a in ("fark_mt_tr", "fark_en_mt") for u, c in (("", "ndcg_b"), ("_alt", "ga_alt"), ("_ust", "ga_ust"))},
})

KESIF, KISI, PAY = D + "kesif_ozet.csv", D + "kesif_cv_yalniz.csv", D + "kesif_etiket_payi.csv"
YOGUN, EK = D + "kesif_yogun_ozet.csv", D + "ekilmis_sira.csv"
MMR, AUC = "sekiller/sekil2_mmr.csv", "sekiller/sekil3_kanit_auc.csv"
ETIKET, LAUC, LFARK = E + "etiket_ozet.csv", Fm + "L_auc_ozet.csv", Fm + "L_ndcg_farki.csv"
ABL, ABLY = "ozet/ablasyon.csv", "ozet/ablasyon_yari.csv"
BM25 = {"karsilastirma": "v3_noL - bm25_cv"}
EK1 = {"dil_grubu": "en", "tur": "kapsama_1.0"}
SAYILAR.update({
    **{f"D_{a}": ort(KISI, c, F3) for a, c in (("v3", "v3_noL"), ("M", "yalniz_M"), ("bm25", "bm25_cv"),
                                               ("tfidf", "tfidf_cv"), ("bm25_mektup", "bm25_cv_mektup"))},
    **{f"D_v3_{a}_A": tek(KESIF, "v3_noL", F3, yari="A", dil_grubu=g, **BM25)
       for a, g in (("en", "en"), ("tr", "tr"), ("esde", "es_de"))},
    "D_bm25_en_A": tek(KESIF, "diger", F3, yari="A", dil_grubu="en", **BM25),
    **{f"D_fark_{g}_A{u}": tek(KESIF, c, F3, yari="A", dil_grubu=g, **BM25) for g in ("en", "tr") for u, c in GA},
    "D_fark_en_B": tek(KESIF, "fark", F3, yari="B", dil_grubu="en", **BM25),
    **{f"D_fark_etiket_{a}_{y}": tek(PAY, "fark", F3, yari=y, etiket_payi=p)
       for a, p in (("dusuk", "0-0.2"), ("yuksek", "0.6-1")) for y in "AB"},
    "D_karar_bm25_en": (D + "D_karar.csv", hucre("v3_noL - bm25", "en"), F0),
    "D_karar_pop_en": (D + "D_karar.csv", hucre("v3_noL - populerlik", "en"), F0),
    "D_karar_yogun_tr": (D + "D_karar.csv", hucre("v3_noL - yogun", "tr_icerik"), F0),
    **{f"D_doz{m}": tek(D + "doz_yanit.csv", NB, F3, deger=m) for m in (1, 2, 6)},
    **{f"D_mod_{m}": tek(D + "mod.csv", NB, F3, deger=m) for m in ("acik", "ortuk", "ikisi")},
    **{f"D_bicim_{a}": tek(D + "bicim.csv", NB, F3, deger=v)
       for a, v in (("etiket", "etiket"), ("ust", "ust"), ("es", "es_anlam"), ("yazim", "yazim_hatasi"))},
    **{f"D_yogun_cv{u}": tek(YOGUN, "yogun_cv", F3, yari=y, dil_grubu="hepsi")
       for u, y in (("", "AB"), ("_A", "A"), ("_B", "B"))},
    **{f"D_yogun_mektup_{y}": tek(YOGUN, "yogun_cv_mektup", F3, yari=y, dil_grubu="hepsi") for y in "AB"},
    "D_yogun_cv_n": tek(YOGUN, "n", F0, yari="AB", dil_grubu="hepsi"),
    **{f"EK_{a}_med": tek(EK, "medyan_sira", F0, sistem=v, **EK1)
       for a, v in (("v3", "v3_noL"), ("M", "yalniz_M"), ("bm25", "bm25"), ("rast", "rastgele"))},
    "EK_v3_ilk10": tek(EK, "ilk10", P0, sistem="v3_noL", **EK1),
    "EK_bm25_ilk10": tek(EK, "ilk10", P0, sistem="bm25", **EK1),
    "EK_v3_med03": tek(EK, "medyan_sira", F0, sistem="v3_noL", dil_grubu="en", tur="kapsama_0.3"),
    "EK_n_en": tek(EK, "n", F0, sistem="v3_noL", **EK1),
    **{f"G_{a}{u}": tek(MMR, c, F3, **{"lambda": v})
       for a, c in (("mmr", "nDCG10_b"), ("ild", "ILD10")) for u, v in (("07", 0.7), ("10", 1.0))},
    **{f"G_abl_{a}": tek(ABL, NB, F3, sistem=v)
       for a, v in (("M", "yalniz_M"), ("ME", "v3_noL_mmrsiz"), ("v3", "v3_noL"), ("E", "yalniz_E"),
                    ("rast", "rastgele"), ("pop", "populerlik"), ("orakl", "orakl_rel"), ("zskor", "v3_noL_zskor"),
                    ("k0", "v3_noL_k=0"), ("k10", "v3_noL_k=10"))},
    **{f"G_abl_{a}_{y}": tek(ABLY, NB, F3, sistem=v, yari=y)
       for a, v in (("yogun", "yogun"), ("v3L", "v3_L"), ("v3", "v3_noL")) for y in "AB"},
    **{f"{x}_auc_en_{m}": tek(AUC, f"auc_{x}", F2, dil_grubu="en", mod=m) for x in "EM" for m in ("ortuk", "acik")},
    "E_auc_tr_ortuk": tek(AUC, "auc_E", F2, dil_grubu="tr", mod="ortuk"),
    **{f"E_{e}": ort(ETIKET, "E_ort", F2, "n", etiket=e) for e in ("olumsuz", "yok", "ortuk")},
    **{f"M_{e}": ort(ETIKET, "M_ort", F2, "n", etiket=e) for e in ("olumsuz", "yok")},
    "E_abarti": tek(E + "abarti.csv", "E_ort_abarti", F2),
    "E_abarti_diger": tek(E + "abarti.csv", "E_ort_ayni_kisi_diger_var", F2),
    **{f"F_auc_{d}": ort(LAUC, "auc_ort", F2, "auc_n", duzey=d) for d in ("yuksek", "genel")},
    **{f"F_L_{d}": ort(LAUC, "L_ort", F1, "auc_n", duzey=d) for d in ("genel", "ilgisiz")},
    **{f"F_fark_{d}": ort(LFARK, "fark_v3L_eksi_v3noL", F3, "n", duzey=d) for d in ("yuksek", "genel", "ilgisiz")},
})

IHLAL, FILTRE, GERCEK = I_ + "ihlal_grup_ozet.csv", I_ + "filtre_kollari.csv", I_ + "gercek_istek_sikligi.csv"
SAYILAR.update({
    **{f"I_ihlal_{y}": tek(IHLAL, "ihlal@10_ort", P0, grup="hepsi", yari=y) for y in "AB"},
    "I_taban_A": tek(IHLAL, "taban_ihlal_ort", P0, grup="hepsi", yari="A"),
    **{f"I_ihlal_{a}": ort(IHLAL, "ihlal@10_ort", P0, "n_kisi", grup=g)
       for a, g in (("yas", "yas_31_arti"), ("b1", "ingilizce_B1_alti"), ("esc", "esc_disi_ikamet"))},
    "I_filtre_ihlal": ort(FILTRE, "ihlal10", P0, "n", kol="filtre_gercekci"),
    **{f"I_{a}_ndcg": ort(FILTRE, "nDCG10_rel", F3, "n", kol=k)
       for a, k in (("filtre", "filtre_gercekci"), ("ust", "filtre_ust_sinir"), ("v3", "v3_noL"))},
    **{f"I_gercek_{a}": tek(GERCEK, c, b)
       for a, c, b in (("yas", "yas_yazili", P0), ("dil", "dil_duzeyi_yazili", P1), ("ehliyet", "ehliyet_yazili", P1),
                       ("sb", "yapilandirilmis_son_basvuru", P0), ("n", "n_ilan", F0))},
})

KOZ, KDUY, JOZ = K + "ozet.csv", K + "duyarlilik.csv", J + "ozet.csv"
SISTEM = {"v3": "v3_noL", "bm25": "bm25", "rast": "rastgele", "orakl": "orakl_rel"}
W03 = {"kosul": "w0.3", "agirlik": "W1"}
SAYILAR.update({
    **{f"K_{a}_fayda": ort(KOZ, "fayda@10", F3, "n", agirlik="W1", sistem=v) for a, v in SISTEM.items()},
    **{f"K_{a}_puan": ort(KOZ, "memnuniyet", F2, "n", agirlik="W1", sistem=SISTEM[a]) for a in ("v3", "bm25", "rast")},
    "K_v3_bos": ort(KOZ, "bos_oturum", P0, "n", agirlik="W1", sistem="v3_noL"),
    **{f"K_duy_v3_{p}": ort(KDUY, p, F3, sistem="v3_noL") for p in ("p05", "p95")},
    **{f"K_duy_{a}": ort(KDUY, "fayda10", F3, sistem=SISTEM[a]) for a in ("bm25", "v3")},
    **{f"J_{k}_fayda{u}": tek(JOZ, "fayda10", F3, yari=y, kol=k, **W03)
       for k in "AB" for u, y in (("", "A"), ("_Byari", "B"))},
    **{f"J_{k}_puan": tek(JOZ, "memnuniyet", F2, yari="A", kol=k, **W03) for k in "AB"},
    **{f"J_B_{a}": tek(JOZ, "fayda10", F3, yari="A", kosul=k, agirlik="W1", kol="B")
       for a, k in (("spam", "w0.3_spam"), ("r20", "w0.3_rastgele20"), ("dugme", "dugme_w1"))},
    "J_yeni_A": tek(JOZ, "yeni_ilan_payi", P1, yari="A", kol="A", **W03),
    "J_yeni_dugme": tek(JOZ, "yeni_ilan_payi", P1, yari="A", kosul="dugme_w1", agirlik="W1", kol="B"),
    **{f"J_son10_{y}{k}": tek(JOZ, "fayda10_son10gun", F3, yari=y, kol=k, **W03) for y in "AB" for k in "AB"},
    **{f"J_gini_{y}{k}": gini(y, k) for y in "AB" for k in "AB"},
    **{f"J_guc_{a}_{n}": tek(J + "guc_analizi.csv", "guc", P0, metrik=m, n_kol_basina=n)
       for a, m, n in (("puan", "memnuniyet", 300), ("puan", "memnuniyet", 100),
                       ("fayda", "fayda@10", 100), ("fayda", "fayda@10", 200))},
})

EXP, KUL, KOL = L + "exposure_ozet.csv", L + "kullanici.csv", H + "kollar_ozet.csv"
SAYILAR.update({
    **{f"L_gini_{a}": ort(EXP, f"gini_{a}", F2) for a in ("v3", "orakl")},
    **{f"L_gorunmez_{a}": ort(EXP, f"hic_gorunmeyen_{a}", P0) for a in ("v3", "orakl")},
    **{f"L_liyakat_{d}": ort(L + "ilan_grup_exposure.csv", "liyakat_orani", F2, kirilim=k, deger=d)
       for k, ds in (("metin_dili", ("fr", "es", "de", "en")), ("uzunluk", ("Q1", "Q4"))) for d in ds},
    **{f"L_{a}_ndcg": ort(KUL, NB, F3, **{c: v})
       for a, c, v in (("tr", "cv_dil", "tr_icerik"), ("en", "cv_dil", "en"), ("esc", "esc_disi", True),
                       ("az", "az_acik_beceri", True), ("cok", "cok_acik_beceri", True))},
    **{f"H_icerik_{k}": ort(KOL, "icerik_dilinde_ilan@10", P0, "n", kol=k, cv_grubu="en_disi_cv") for k in ("v3", "dil")},
    "H_ndcg_fark_dil": ort(KOL, "nDCG@10_b_fark_v3", F3, "n", kol="dil", cv_grubu="en_disi_cv"),
    "H_ndcg_fark_ulke": ort(KOL, "nDCG@10_b_fark_v3", F3, "n", kol="ulke_filtre", cv_grubu="en_cv"),
    "H_karisik_yanlis": yanlis_dil("karisik_baslik", "en"),
    "H_de_yanlis": yanlis_dil("de", "de"),
})

OLGU, BELIR, MB = M + "karsi_olgusal.csv", M + "belirlenimcilik.csv", M + "bicim.csv"
SAYILAR.update({
    **{f"M_dil_{a}": tek(M + "dil_kopyalari.csv", NB, F3, deger=v)
       for a, v in (("en", "en"), ("tr", "tr_icerik"), ("trtam", "tr_tam"), ("de", "de"), ("es", "es"))},
    "M_jac_tr": tek(OLGU, "jaccard10", F2, kopya="dil=tr_icerik"),
    "M_jac_yazim": ort(OLGU, "jaccard10", F2, "n", deney="ilgisiz"),
    "M_ayni_cihaz": tek(BELIR, "ayni_sira", P0, karsilastirma="mps_1 vs mps_2"),
    "M_thr_ayni": tek(BELIR, "ayni_sira", P0, karsilastirma="thr1 vs thr4"),
    **{f"M_{a}": tek(BELIR, c, b, karsilastirma="mps_1 vs cpu_1")
       for a, c, b in (("mps_cpu_tam", "ayni_sira", P0), ("mps_cpu_jac", "jaccard10", F2), ("belir_n", "n", F0))},
    **{f"MB_jac_{a}": tek(MB, "jaccard10", F2, donusum=a) for a in (
        "kucuk", "buyuk", "sira", "birlestir", "yazim1", "yazim5", "dolgu", "tekrar", "doldurma", "maskeli")},
    **{f"MB_fark_{a}": tek(MB, "ndcg_b_fark", F3, donusum=a) for a in ("buyuk", "birlestir", "doldurma", "yazim5")},
    **{f"MB_fark_{a}_{u}": tek(MB, f"ga_{u}", F3, donusum=a) for a in ("birlestir", "doldurma") for u in ("alt", "ust")},
    **{f"MB_beceri_{a}": tek(MB, "n_cv_beceri", F1, donusum=a) for a in ("buyuk", "orijinal", "yazim5")},
    "MB_dold_once": tek(MB, "doldurma_konusu10_orijinal", P1, donusum="doldurma"),
    "MB_dold_sonra": tek(MB, "doldurma_konusu10", P0, donusum="doldurma"),
})

IZINLI_SAYILAR = {str(x) for x in range(21)} | {
    "2026", "2025", "2024", "2026-12-12", "30", "25", "50", "87", "100", "120", "200", "300", "400", "500", "600",
    "904", "1000", "2000", "0.1", "0.2", "0.3", "0.5", "0.7", "0.4", "0.45", "0.6", "0.8", "0.9", "1.0", "0.1654", "0.7834",
    "5000", "3.5", "7.2", "95", "0.05", "0.02", "909", "26", "31", "35", "18", "840", "440", "40", "24", "-0.7", "0.25", "8", "1.5"}
