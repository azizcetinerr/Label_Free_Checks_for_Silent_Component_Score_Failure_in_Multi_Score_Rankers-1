"""Synthetic world generator: listings, persons (Europass CVs) and ground truth from one seed.

    python simulasyon/dunya/uret_dunya.py --tohum 1 --n-ilan 1000 --n-kisi 500 --yari A --cikti <folder>
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
sys.path.insert(0, str(BURASI.parent))
import sablonlar_metin as SM  # noqa: E402
from konular import KONULAR  # noqa: E402
from ortak import KOK, jsonl_oku, jsonl_yaz  # noqa: E402
from sablonlar_beceri import ABARTI, OLUMSUZ  # noqa: E402
from sablonlar_beceri import B as BECERI_SABLON

sys.path.insert(0, str(KOK / "web_public"))
from katilimci_bilgisi import ESC_RESIDENCE  # noqa: E402

CEFR = ["A1", "A2", "B1", "B2", "C1", "C2", "native"]
KONU_LISTE = list(KONULAR)
KONU_AGIRLIK = {"edu": 505, "cult": 414, "socl": 398, "natr": 298, "citzn": 236, "health": 202, "discr": 127,
                "sprt": 120, "job": 109, "migr": 81}
AB_DISI_DIL = {"UA": "uk", "GE": "ka", "MA": "ar", "EG": "ar", "US": "en", "RS": "sr", "AZ": "az"}
AB_DISI = list(AB_DISI_DIL)
ICERIK_DILI = {"en": "en", "karisik_baslik": "en", "tr_icerik": "tr", "tr_tam": "tr", "es": "es", "de": "de"}
BUGUN_AY = 2026 * 12 + 11
ILAN_ID0 = 900000


def ay_adi(m: int, dil="en") -> str:
    a = BUGUN_AY + m
    y, k = divmod(a, 12)
    if dil == "tr":
        return f"{SM.AYLAR_TR[k]} {y}"
    if dil == "en":
        return f"{SM.AYLAR_EN[k]} {y}"
    return f"{k + 1:02d}/{y}"


def bulunma(ad: str) -> str:
    unlu = [c for c in ad.lower() if c in "aıoueiöü"]
    ek = "da" if unlu and unlu[-1] in "aıou" else "de"
    if ad[-1].lower() in "pçtkfhsş":
        ek = "t" + ek[1]
    return f"{ad}'{ek}"


def ay_tarih(m: int) -> str:
    y, k = divmod(BUGUN_AY + m, 12)
    return f"{y}-{k + 1:02d}-28"


class Evren:
    def __init__(self, yol=BURASI / "esco_alt_kume.jsonl"):
        self.k = {d["uri"]: d for d in jsonl_oku(yol)}
        eksik = [d["etiket"]["en"] for d in self.k.values() if d["etiket"]["en"] not in BECERI_SABLON]
        if eksik:
            raise ValueError(f"sablonlar_beceri.py'de olmayan kavramlar: {eksik}")
        for d in self.k.values():
            d["sablon"] = BECERI_SABLON[d["etiket"]["en"]]
        self.konu = {k: [u for u, d in self.k.items() if d["konu"] == k] for k in KONU_LISTE + ["genel"]}
        ust = {u: {x["uri"] for x in d["ust"]} for u, d in self.k.items()}
        alt = {u: {x["uri"] for x in d["alt"]} for u, d in self.k.items()}
        self.akraba = {u: {v for v in self.k if v != u and (ust[u] & ust[v] or v in ust[u] or u in ust[v]
                                                              or v in alt[u] or u in alt[v])} for u in self.k}

    def etiket(self, uri, dil="en") -> str:
        d = self.k[uri]
        if dil == "tr":
            return d["sablon"]["tr"]
        return d["etiket"].get(dil) or d["etiket"]["en"]

    def es_anlam(self, rnd, uri, dil="en"):
        al = [a for a in self.k[uri]["alt_etiketler"].get(dil, []) if a.lower() != self.etiket(uri, dil).lower()]
        return rnd.choice(al) if al else None

    def ust_etiket(self, uri):
        u = self.k[uri]["ust"]
        return u[0]["etiket"] if u else None

    def alt_etiket(self, uri):
        a = self.k[uri]["alt"]
        return a[0]["etiket"] if a else None


def yazim_hatasi(rnd, s: str) -> str:
    harf = [i for i, c in enumerate(s) if c.isalpha() and 0 < i < len(s) - 1]
    if not harf:
        return s
    i = rnd.choice(harf)
    tur = rnd.choice(["takas", "sil", "cift"])
    if tur == "takas" and s[i + 1].isalpha():
        return s[:i] + s[i + 1] + s[i] + s[i + 2:]
    if tur == "sil":
        return s[:i] + s[i + 1:]
    return s[:i] + s[i] + s[i:]


def yuzey(rnd, evren, uri, dil, bicim):
    if bicim == "es_anlam" and dil != "tr":
        s = evren.es_anlam(rnd, uri, dil)
        if s:
            return s, "es_anlam"
    if bicim == "ust" and dil == "en" and evren.ust_etiket(uri):
        return evren.ust_etiket(uri), "ust"
    if bicim == "alt" and dil == "en" and evren.alt_etiket(uri):
        return evren.alt_etiket(uri), "alt"
    s = evren.etiket(uri, dil)
    if bicim == "yazim_hatasi":
        return yazim_hatasi(rnd, s), "yazim_hatasi"
    return s, "etiket"


def agirlikli(rnd, d: dict):
    k = list(d)
    return rnd.choices(k, weights=[d[x] for x in k])[0]


def ilan_uret(rnd, i, evren, yari, konu=None, zorunlu=None, metin_dili=None, uslup=None, n_zorunlu=None,
              istekler=None, kimlik=None) -> dict:
    konu = konu or agirlikli(rnd, KONU_AGIRLIK)
    ikincil = rnd.sample([k for k in KONU_LISTE if k != konu], rnd.choice([0, 1, 1, 2]))
    if zorunlu is None:
        n = n_zorunlu or (rnd.choice([1, 2]) if rnd.random() < 0.15 else rnd.randint(3, 5))
        zorunlu = rnd.sample(evren.konu[konu], min(n, len(evren.konu[konu])))
        if ikincil and rnd.random() < 0.4:
            zorunlu.append(rnd.choice(evren.konu[ikincil[0]]))
    havuz_t = evren.konu["genel"] + [u for k in ikincil for u in evren.konu[k]]
    tercih = rnd.sample([u for u in havuz_t if u not in zorunlu], rnd.randint(0, 3))
    ulke = agirlikli(rnd, SM.ULKE_AGIRLIK)
    sehir = rnd.choice(SM.SEHIRLER[ulke])
    ist = {
        "dil_istekleri": {}, "yas_araligi": None, "baslangic": rnd.randint(1, 8), "sure_ay": rnd.randint(2, 12),
        "ehliyet_gerekli": rnd.random() < 0.12, "erisilebilirlik": rnd.random() < 0.25,
    }
    r = rnd.random()
    if r < 0.75:
        ist["dil_istekleri"]["en"] = rnd.choices(["A2", "B1", "B2", "C1"], weights=[15, 50, 30, 5])[0]
    yerel = SM.ULKE_DILI[ulke]
    if yerel != "en" and rnd.random() < 0.1:
        ist["dil_istekleri"][yerel] = rnd.choice(["A1", "A2", "B1"])
    ya = rnd.random()
    ist["yas_araligi"] = [18, 30] if ya < 0.80 else [18, 35] if ya < 0.88 else [18, None] if ya < 0.95 else [18, 26]
    ist["son_basvuru"] = ist["baslangic"] - rnd.randint(1, 3)
    if rnd.random() < 0.06:
        ist["son_basvuru"] = -rnd.randint(1, 2)
    if istekler:
        ist.update(istekler)
    metin_dili = metin_dili or rnd.choices(["en", "fr", "es", "de"], weights=[82, 6, 6, 6])[0]
    uslup = uslup or rnd.choices(["madde", "duzyazi", "kisa", "uzun"], weights=[35, 35, 15, 15])[0]
    kurum = rnd.choice(SM.KURUMLAR)
    kimlik = kimlik if kimlik is not None else ILAN_ID0 + i
    bicimler = {}

    def yaz(u):
        b = rnd.choices(["etiket", "es_anlam"], weights=[70, 30])[0]
        s, g = yuzey(rnd, evren, u, metin_dili, b)
        bicimler[u] = g
        return s

    z_y = [yaz(u) for u in zorunlu]
    t_y = [yaz(u) for u in tercih]
    metin, baslik = ilan_metni(rnd, yari, metin_dili, uslup, konu, kurum, sehir, ulke, z_y, t_y, ist)
    return {
        "link": f"https://youth.europa.eu/solidarity/opportunity/{kimlik}_{metin_dili}",
        "full_description": metin, "title": baslik, "country": ulke, "town": sehir,
        "topics": [konu] + ikincil, "organization_name": kurum,
        "application_deadline": ay_tarih(ist["son_basvuru"]), "extracted_skills": [],
        "dogru": {"konu": konu, "ikincil": ikincil, "zorunlu": zorunlu, "tercih": tercih, "bicim": bicimler,
                  "metin_dili": metin_dili, "uslup": uslup, "yari": yari, "ulke": ulke, "sehir": sehir,
                  "n_zorunlu": len(zorunlu), **ist},
    }


def ilan_metni(rnd, yari, dil, uslup, konu, kurum, sehir, ulke, zor, ter, ist):
    T = SM.ILAN[dil][yari]
    konu_ad = SM.KONU_AD[dil][konu]
    dil_adlari = SM.DIL_AD_EN if dil == "en" else {**SM.DIL_AD_EN, **SM.DIL_AD_YEREL[dil]}
    baslik = T["baslik"].format(konu_cap=konu_ad.capitalize(), konu=konu_ad, sehir=sehir)
    giris = T["giris"].format(kurum=kurum, sehir=sehir, konu=konu_ad)

    def liste(xs):
        if len(xs) < 2:
            return "".join(xs)
        return ", ".join(xs[:-1]) + (" and " if dil == "en" else ", ") + xs[-1]

    gorevler = [rnd.choice(T["gorev"]).format(b=b) for b in zor]
    istek = []
    if ter:
        istek.append(T["tercih"].format(liste=liste(ter)))
    for d, dz in ist["dil_istekleri"].items():
        istek.append(T["dil"].format(dil=dil_adlari.get(d, d), duzey=dz))
    alt, ust = ist["yas_araligi"]
    istek.append(T["yas"].format(alt=alt, ust=ust) if ust else T["yas_alt"].format(alt=alt))
    if ist["ehliyet_gerekli"]:
        istek.append(T["ehliyet"])
    ad_dil = dil if dil in ("en", "tr") else "x"
    pratik = T["pratik"].format(baslangic=ay_adi(ist["baslangic"], ad_dil), sure=ist["sure_ay"],
                                son=ay_adi(ist["son_basvuru"], ad_dil))
    if ist["erisilebilirlik"]:
        pratik += " " + T["erisim"]
    h = T["bolum"]
    if uslup == "madde":
        parca = [baslik, h[0], giris, h[1], *(f"- {g}" for g in gorevler),
                 h[2], *(f"- {s}" for s in istek), h[3], pratik]
    elif uslup == "duzyazi":
        parca = [baslik, giris + " " + T["gorev_duz"].format(liste=liste(zor)), " ".join(istek), pratik]
    elif uslup == "kisa":
        parca = [baslik, T["gorev_duz"].format(liste=liste(zor)) + " " + " ".join(istek[-2:]) + " " + pratik]
    else:
        parca = [baslik, h[0], giris, " ".join(rnd.sample(T["doldurma"], len(T["doldurma"]))), h[1]] + \
                [f"- {g}" for g in gorevler] + [h[2], " ".join(istek), h[3], pratik, " ".join(T["doldurma"])]
    return "\n".join(parca), baslik


CV_DIL_AGIRLIK = {"en": 45, "tr_icerik": 25, "tr_tam": 10, "karisik_baslik": 5, "es": 7.5, "de": 7.5}
MEKTUP_AGIRLIK = {"yuksek": 30, "orta": 25, "ilgisiz": 15, "genel": 20, "yok": 10}


def ikamet_sec(rnd, cv_dil) -> str:
    if cv_dil in ("tr_icerik", "tr_tam"):
        return "TR"
    if cv_dil in ("es", "de"):
        return cv_dil.upper()
    return rnd.choice(AB_DISI) if rnd.random() < 0.10 else agirlikli(rnd, SM.ULKE_AGIRLIK)


def diller_uret(rnd, ikamet) -> dict:
    ana_dil = SM.ULKE_DILI.get(ikamet, AB_DISI_DIL.get(ikamet, "en"))
    diller = {ana_dil: "native"}
    if ana_dil != "en":
        diller["en"] = rnd.choices(CEFR[:6], weights=[5, 10, 30, 35, 15, 5])[0]
    if rnd.random() < 0.3:
        ek_dil = rnd.choice(["es", "de", "fr", "it"])
        diller.setdefault(ek_dil, rnd.choice(["A1", "A2", "B1"]))
    return diller


def beceriler_uret(rnd, evren, konular, cv_dil) -> dict:
    secilen = (rnd.sample(evren.konu[konular[0]], rnd.randint(3, 6))
               + rnd.sample(evren.konu[konular[1]], rnd.randint(0, 3))
               + rnd.sample(evren.konu["genel"], rnd.randint(1, 3)))
    ortuk_olabilir = ICERIK_DILI[cv_dil] in ("en", "tr")
    beceriler = {}
    for u in secilen:
        mod = rnd.choices(["acik", "ortuk", "ikisi"], weights=[40, 35, 25])[0] if ortuk_olabilir else "acik"
        bicim = rnd.choices(["etiket", "es_anlam", "ust", "alt", "yazim_hatasi"], weights=[60, 20, 8, 4, 8])[0]
        beceriler[u] = {"mod": mod, "bicim": bicim}
    return beceriler


def kisi_uret(rnd, j, evren, yari, cv_dil=None, konu_tercih=None, beceriler=None, mektup_duzey=None,
              yas=None, ikamet=None) -> dict:
    cv_dil = cv_dil or agirlikli(rnd, CV_DIL_AGIRLIK)
    if ikamet is None:
        ikamet = ikamet_sec(rnd, cv_dil)
    vatandaslik = ikamet if rnd.random() < 0.9 else rnd.choice(list(SM.ULKE_AGIRLIK) + AB_DISI)
    if yas is None:
        yas = rnd.randint(31, 35) if rnd.random() < 0.15 else rnd.randint(18, 30)
    diller = diller_uret(rnd, ikamet)
    if konu_tercih is None:
        w = np.random.default_rng(rnd.randrange(2**32)).dirichlet([0.4] * len(KONU_LISTE))
        konu_tercih = dict(zip(KONU_LISTE, map(float, w)))
    konular = sorted(konu_tercih, key=konu_tercih.get, reverse=True)
    if beceriler is None:
        beceriler = beceriler_uret(rnd, evren, konular, cv_dil)
    a0 = rnd.randint(0, 3)
    ulke_tercih_turu = rnd.choices(["fark_etmez", "hedef", "kendi"], weights=[40, 45, 15])[0]
    hedef = rnd.sample(list(SM.ULKE_AGIRLIK), rnd.randint(2, 4)) if ulke_tercih_turu == "hedef" else []
    sure = rnd.choice([(2, 6), (6, 12), (2, 12)])
    egitim_alan = rnd.choice(SM.ALAN[konular[0]] if rnd.random() < 0.7 else SM.ALAN["genel"])
    derece = rnd.choices(list(SM.DERECE), weights=[15, 45, 30, 10])[0]
    return {
        "id": f"Persona {j:04d}", "cv_dil": cv_dil, "yari": yari, "yas": yas, "ikamet": ikamet,
        "vatandaslik": vatandaslik, "diller": diller, "konu_tercih": konu_tercih, "ana_konu": konular[0],
        "ikinci_konu": konular[1], "beceriler": beceriler, "ehliyet": rnd.random() < 0.55,
        "musait": [a0, a0 + rnd.randint(6, 12)], "sure_tercih": list(sure), "ulke_tercih_turu": ulke_tercih_turu,
        "hedef_ulkeler": hedef, "egitim_alan": list(egitim_alan), "derece": derece,
        "mektup_duzey": mektup_duzey or agirlikli(rnd, MEKTUP_AGIRLIK),
        "zor_durum": rnd.choices([None, "olumsuz", "abarti"], weights=[85, 10, 5])[0],
    }


def oge(bolum, etiket, metin, beceriler=()) -> dict:
    return {"bolum": bolum, "etiket": etiket, "metin": metin, "beceriler": list(beceriler)}


def hakkinda(kisi, dil) -> list:
    ulke = SM.ULKE_AD.get(kisi["ikamet"], kisi["ikamet"])
    konu = KONULAR[kisi["ana_konu"]]
    derece_en, derece_tr = SM.KISI_DERECE[kisi["derece"]]
    sablon = SM.CV[kisi["yari"]][f"about_{dil}"]
    if dil == "en":
        metin = sablon.format(yas=kisi["yas"], derece_en=derece_en, ulke=ulke, konu_en=konu["ad_en"])
    else:
        metin = sablon.format(yas=kisi["yas"], derece_tr=derece_tr, ulke_tr=bulunma(ulke), konu_tr=konu["ad_tr"])
    return [oge("about", "p", metin)]


def deneyim(rnd, kisi, evren, dil, yer) -> list:
    kurumlar = SM.KURUMLAR_TR if dil == "tr" else SM.KURUMLAR
    out = []
    for bolum in ("work", "volun", "proj"):
        beceriler = [u for u in yer if yer[u] == bolum]
        n_kayit = math.ceil(len(beceriler) / 2)
        if bolum == "work":
            n_kayit = max(1, n_kayit)
        for g in range(n_kayit):
            unvan = rnd.choice(SM.IS_UNVAN[dil])
            out.append(oge(bolum, "h4", f"{unvan}, {rnd.choice(kurumlar)}"))
            yil = rnd.choice([2019, 2020, 2021, 2022, 2023])
            out.append(oge(bolum, "p", f"{yil} – {yil + rnd.randint(1, 2)}"))
            out += [oge(bolum, "p", evren.k[u]["sablon"][f"{dil}_{kisi['yari']}"], [u])
                    for u in beceriler[g * 2:(g + 1) * 2]]
    return out


def zor_cumle(rnd, kisi, evren, dil) -> list:
    if not kisi["zor_durum"]:
        return []
    if kisi["zor_durum"] == "olumsuz":
        u = rnd.choice([u for u in evren.k if u not in kisi["beceriler"]])
        sablonlar, sahip = OLUMSUZ, []
    else:
        u = rnd.choice(list(kisi["beceriler"]))
        sablonlar, sahip = ABARTI, [u]
    cumle = rnd.choice(sablonlar[dil]).format(b=evren.etiket(u, dil))
    kisi[f"{kisi['zor_durum']}_beceri"] = u
    return [oge("work", "p", cumle[0].upper() + cumle[1:], sahip)]


def egitim(rnd, kisi, dil) -> list:
    tr = dil == "tr"
    universite = rnd.choice(SM.UNIVERSITELER_TR if tr else SM.UNIVERSITELER)
    baslik = f"{SM.DERECE[kisi['derece']][tr]} – {kisi['egitim_alan'][tr]}"
    yillar = f"{rnd.choice([2020, 2021, 2022])} – {'devam ediyor' if tr else 'present'}"
    return [oge("edu", "h4", baslik), oge("edu", "p", f"{universite}, {yillar}")]


def dil_becerileri(kisi, dil) -> list:
    ad = SM.DIL_AD_TR if dil == "tr" else SM.DIL_AD_EN
    ana = next(d for d, v in kisi["diller"].items() if v == "native")
    out = [oge("lang", "p", ("Ana dil: " if dil == "tr" else "Mother tongue: ") + ad.get(ana, ana))]
    out += [oge("lang", "p", f"{ad.get(d, d)}: {v} (Listening {v}, Reading {v}, Spoken production {v}, Writing {v})")
            for d, v in kisi["diller"].items() if v != "native"]
    return out


def bolum_basliklari(rnd, cv_dil) -> dict:
    if cv_dil == "tr_tam":
        return {b: SM.BASLIK["tr"][b] for b in SM.BOLUM_SIRASI}
    if cv_dil == "karisik_baslik":
        return {b: SM.BASLIK["tr" if rnd.random() < 0.5 else "en"][b] for b in SM.BOLUM_SIRASI}
    return dict(SM.BASLIK["en"])


def cv_yaz(rnd, kisi, evren) -> dict:
    icerik_dili = ICERIK_DILI[kisi["cv_dil"]]
    dil = "tr" if icerik_dili == "tr" else "en"
    C = SM.CV[kisi["yari"]]
    beceriler = kisi["beceriler"]
    acik = [u for u, b in beceriler.items() if b["mod"] != "ortuk"]
    yer = {u: rnd.choices(["work", "volun", "proj"], weights=[50, 35, 15])[0]
           for u, b in beceriler.items() if b["mod"] != "acik"}

    ogeler = hakkinda(kisi, dil) + deneyim(rnd, kisi, evren, dil, yer) + zor_cumle(rnd, kisi, evren, dil)
    ogeler += egitim(rnd, kisi, dil) + dil_becerileri(kisi, dil)
    dijital = rnd.sample(SM.DIJITAL, rnd.randint(2, 5))
    ofis = [u for u in beceriler if evren.k[u]["etiket"]["en"] == "use microsoft office"]
    ogeler.append(oge("digital", "p", ", ".join(dijital), ofis))
    yazimlar = {}
    for u in acik:
        metin, yazimlar[u] = yuzey(rnd, evren, u, icerik_dili, beceriler[u]["bicim"])
        ogeler.append(oge("skills", "li", metin, [u]))
    ogeler += [oge("cert", "p", C[f"cert_{dil}"].format(ad=evren.etiket(u, icerik_dili)), [u])
               for u in rnd.sample(acik, min(len(acik), rnd.choice([0, 1, 2])))]
    if kisi["ehliyet"]:
        ogeler.append(oge("drive", "p", "B"))
    ogeler += [oge("hobby", "p", ", ".join(rnd.sample(SM.HOBILER[dil], 3))),
               oge("comm", "p", C[f"comm_{dil}"]), oge("org", "p", C[f"org_{dil}"])]

    kisi["yuzey_bicim"] = yazimlar
    kisi["ortuk_yer"] = yer
    kisi["basliklar"] = bolum_basliklari(rnd, kisi["cv_dil"])
    kisi["ogeler"] = ogeler
    kisi["cv_tam"] = "\n".join(o["metin"] for b in SM.BOLUM_SIRASI for o in ogeler if o["bolum"] == b)
    kisi["cv_ayristirilmis_beklenen"] = beklenen_ayristirma(ogeler, kisi["basliklar"])
    kisi["mektup"] = mektup_yaz(rnd, kisi, evren)
    return kisi


def beklenen_ayristirma(ogeler, baslik):
    ing = SM.BASLIK["en"]
    satir = []
    for b in ("edu", "work", "skills", "cert"):
        if ing[b] not in baslik[b]:
            continue
        satir += [o["metin"] for o in ogeler if o["bolum"] == b and o["metin"].strip()]
    return "\n".join(satir)


def mektup_yaz(rnd, kisi, evren):
    d = kisi["mektup_duzey"]
    if d == "yok":
        return {"duzey": d, "konu": None, "metin": ""}
    T = SM.MEKTUP[kisi["yari"]]
    if d == "ilgisiz":
        konu = min(kisi["konu_tercih"], key=kisi["konu_tercih"].get)
    elif d == "genel":
        konu = None
    else:
        konu = kisi["ana_konu"]
    if d == "yuksek":
        bs = [u for u in kisi["beceriler"] if evren.k[u]["konu"] == konu] or list(kisi["beceriler"])
        b1, b2 = (bs * 2)[:2]
        ornek = evren.k[b1]["sablon"][f"en_{kisi['yari']}"]
        metin = T["yuksek"].format(konu_en=KONULAR[konu]["ad_en"], ornek=ornek,
                                   b1=evren.etiket(b1), b2=evren.etiket(b2))
    elif d == "genel":
        metin = T["genel"]
    else:
        metin = T[d].format(konu_en=KONULAR[konu]["ad_en"])
    return {"duzey": d, "konu": konu, "metin": metin}


CEFR_I = {c: i for i, c in enumerate(CEFR)}


def kisitlar(k, ist) -> list:
    ih = []
    alt, ust = ist["yas_araligi"]
    if k["yas"] < alt or (ust is not None and k["yas"] > ust):
        ih.append("yas")
    if k["ikamet"] not in ESC_RESIDENCE:
        ih.append("ikamet")
    for d, dz in ist["dil_istekleri"].items():
        if CEFR_I.get(k["diller"].get(d, ""), -1) < CEFR_I[dz]:
            ih.append("dil")
            break
    if not (k["musait"][0] <= ist["baslangic"] <= k["musait"][1]):
        ih.append("tarih")
    if ist["son_basvuru"] < 0:
        ih.append("son_basvuru")
    if ist["ehliyet_gerekli"] and not k["ehliyet"]:
        ih.append("ehliyet")
    return ih


def rel_kurali(kapsama, konu_uyumu, ihlal: bool) -> int:
    if ihlal:
        return 0
    if kapsama >= 0.6 and konu_uyumu >= 0.5:
        return 3
    if kapsama >= 0.6 or (kapsama >= 0.4 and konu_uyumu >= 0.25):
        return 2
    if kapsama >= 0.2 or konu_uyumu >= 0.5:
        return 1
    return 0


def uyum_satiri(k, il, evren) -> dict:
    d = il["dogru"]
    zor = d["zorunlu"]
    var = set(k["beceriler"])
    tam = sum(u in var for u in zor)
    akr = sum((u not in var) and bool(evren.akraba[u] & var) for u in zor)
    kapsama = tam / len(zor) if zor else 0.0
    kapsama_h = (tam + 0.5 * akr) / len(zor) if zor else 0.0
    kt = k["konu_tercih"]
    mx = max(kt.values())
    konu_uyumu = kt[d["konu"]] / mx
    if k["ulke_tercih_turu"] == "fark_etmez":
        ulke = 1.0
    elif k["ulke_tercih_turu"] == "kendi":
        ulke = float(d["ulke"] == k["ikamet"])
    else:
        ulke = float(d["ulke"] in k["hedef_ulkeler"])
    s0, s1 = k["sure_tercih"]
    sapma = 0 if s0 <= d["sure_ay"] <= s1 else min(abs(d["sure_ay"] - s0), abs(d["sure_ay"] - s1))
    sure = max(0.0, 1 - sapma / 6)
    mektup_uyumu = float(k["mektup"]["konu"] == d["konu"]) if k["mektup"]["konu"] else np.nan
    tercih = sum(u in var for u in d["tercih"]) / len(d["tercih"]) if d["tercih"] else np.nan
    ih = kisitlar(k, d)
    return {"kisi": k["id"], "ilan": il["link"], "beceri_kapsama": kapsama, "beceri_kapsama_hiyerarsi": kapsama_h,
            "tercih_kapsama": tercih,
            "kisit_ihlali": ih, "n_ihlal": len(ih), "konu_uyumu": konu_uyumu, "ulke_uyumu": ulke,
            "sure_uyumu": sure, "mektup_konu_uyumu": mektup_uyumu,
            "rel": rel_kurali(kapsama, konu_uyumu, bool(ih)), "rel_beceri": rel_kurali(kapsama, konu_uyumu, False)}


def uyum_tablosu(kisiler, ilanlar, evren, ciftler=None) -> pd.DataFrame:
    if ciftler is None:
        satir = [uyum_satiri(k, il, evren) for k in kisiler for il in ilanlar]
    else:
        ik = {k["id"]: k for k in kisiler}
        ii = {il["link"]: il for il in ilanlar}
        satir = [uyum_satiri(ik[a], ii[b], evren) for a, b in ciftler]
    df = pd.DataFrame(satir)
    df["kisit_ihlali"] = df["kisit_ihlali"].map(lambda x: ",".join(x))
    return df


def ekilmis_ilanlar(rnd, kisi, evren, yari, n, baslangic_id) -> list:
    var = list(kisi["beceriler"])
    uygun = {"dil_istekleri": {}, "yas_araligi": [18, 35], "baslangic": kisi["musait"][0] + 1,
             "son_basvuru": kisi["musait"][0], "ehliyet_gerekli": False}
    out = []
    for t, hedef in enumerate([1.0, 0.6, 0.3][:n]):
        kv = [u for u in var if evren.k[u]["konu"] == kisi["ana_konu"]] or var
        yok = [u for u in evren.konu[kisi["ana_konu"]] if u not in var]
        nz = 5
        n_var = min(len(kv), max(1, round(hedef * nz)))
        zor = rnd.sample(kv, n_var) + rnd.sample(yok, min(len(yok), nz - n_var))
        out.append(ilan_uret(rnd, 0, evren, yari, konu=kisi["ana_konu"], zorunlu=zor, istekler=uygun,
                             kimlik=baslangic_id + t, metin_dili="en"))
    for t in range(len(out), n):
        out.append(ilan_uret(rnd, 0, evren, yari, kimlik=baslangic_id + t, metin_dili="en"))
    for il in out:
        il["dogru"]["ekilen_kisi"] = kisi["id"]
    return out


def dunya_ozeti(kisiler, ilanlar, uyum) -> dict:
    return {"n_ilan": len(ilanlar), "n_kisi": len(kisiler), "cv_dil": Counter(k["cv_dil"] for k in kisiler),
            "ilan_dili": Counter(il["dogru"]["metin_dili"] for il in ilanlar),
            "ilan_konu": Counter(il["dogru"]["konu"] for il in ilanlar),
            "rel_dagilimi": uyum["rel"].value_counts().sort_index().to_dict(),
            "rel_beceri_dagilimi": uyum["rel_beceri"].value_counts().sort_index().to_dict(),
            "ihlal_orani": float((uyum["n_ihlal"] > 0).mean()),
            "ihlal_turleri": Counter(t for x in uyum["kisit_ihlali"] for t in x.split(",") if t)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tohum", type=int, required=True)
    ap.add_argument("--tur", choices=["saf", "ekilmis"], default="saf")
    ap.add_argument("--n-ilan", type=int, default=1000)
    ap.add_argument("--n-kisi", type=int, default=500)
    ap.add_argument("--ekilen", type=int, default=5, help="ekilmiş dünyada kişi başına ilan")
    ap.add_argument("--yari", choices=["A", "B"], default="A", help="metin kalıplarının yarısı (çaprazlama)")
    ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    rnd = random.Random(a.tohum * 1000 + (0 if a.yari == "A" else 1))
    evren = Evren()
    out = Path(a.cikti)
    out.mkdir(parents=True, exist_ok=True)
    kisiler = [cv_yaz(rnd, kisi_uret(rnd, j, evren, a.yari), evren) for j in range(a.n_kisi)]
    if a.tur == "saf":
        ilanlar = [ilan_uret(rnd, i, evren, a.yari) for i in range(a.n_ilan)]
        uyum = uyum_tablosu(kisiler, ilanlar, evren)
    else:
        ilanlar, ciftler = [], []
        for j, k in enumerate(kisiler):
            ek = ekilmis_ilanlar(rnd, k, evren, a.yari, a.ekilen, 800000 + j * 10)
            ilanlar += ek
            ciftler += [(k["id"], il["link"]) for il in ek]
        uyum = uyum_tablosu(kisiler, ilanlar, evren, ciftler)
    jsonl_yaz(out / "ilanlar_sentetik.jsonl", ilanlar)
    jsonl_yaz(out / "kisiler.jsonl", kisiler)
    uyum.to_parquet(out / "uyum_dogru.parquet", index=False)
    ozet = {"tohum": a.tohum, "tur": a.tur, "yari": a.yari, **dunya_ozeti(kisiler, ilanlar, uyum)}
    (out / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=2, default=int))
    print(json.dumps(ozet, ensure_ascii=False, default=int))


if __name__ == "__main__":
    main()
