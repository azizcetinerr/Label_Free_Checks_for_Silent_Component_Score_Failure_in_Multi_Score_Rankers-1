"""SSS eşleştirici (TR + EN) — hazır kütüphane/model yok, sadece Python standart kütüphanesi.

Akış: kapsam bekçisi → dil tespiti → normalize → eş anlamlı/çeviri sözlüğü → durak kelimeler
      → karakter n-gram TF-IDF → kosinüs → madde bazında top-2 + eşik → sorunun dilinde cevap.
"""
import math
import re
from collections import Counter

try:                      # paket olarak (Flask) ya da klasör içinden script olarak çalışsın
    from .dil import dil
except ImportError:
    from dil import dil

# 1) Normalizasyon -----------------------------------------------------------
# lower() Türkçe değil: "I"→"i" (doğrusu "ı"), "İ"→"i̇". Ardından ı→i katlandığı için İngilizce
# "IS" → "ıs" → "is" de doğru sonuçlanır.
_KATLA = str.maketrans("çğıöşü", "cgiosu")


def normalize(t: str) -> str:
    t = t.replace("I", "ı").replace("İ", "i").lower().translate(_KATLA)
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


# 2) Eş anlamlı + EN→TR sözlüğü --------------------------------------------------
# Hepsi normalize edilmiş yazılır. Üç tür anahtar:
#   "kelime"   TAM kelime eşleşir.
#   "kok*"     kelime BAŞI eşleşir, ek korunur: "bedavami" → "ucretsizmi" (Türkçe ekler için).
#   "kok+"     kelime BAŞI eşleşir, kelimenin TAMAMI değişir: "revoked" → "sil", "silinmesini" → "sil".
#              İngilizce kökler için şart: "*" ile "revoke" → "sil" + "e" = "sile" olur ve eşleşme bozulur.
# Kısa İngilizce kelimeleri tam kelime yaz: "pay*" Türkçe "paylasim"ı bozar. İngilizce kelimeler Türkçe
# karşılığına çevrilir, böylece az İngilizce varyantla da diller arası eşleşme olur.
ES_ANLAM = {
    # ücret
    "bedava*": "ucretsiz", "parasiz*": "ucretsiz", "beles*": "ucretsiz", "free": "ucretsiz",
    "parali*": "ucretli", "odeme*": "ucretli", "odey*": "ucretli", "pay": "ucretli", "paid": "ucretli",
    "payment+": "ucretli", "cost+": "ucretli", "fee+": "ucretli", "charge+": "ucretli",
    # link / paylaşım / profil
    "baglanti*": "link", "url": "link", "links": "link", "linki": "link", "linkini": "link", "linkimi": "link",
    "linkim": "link", "linkin": "link", "linke": "link", "linkler": "link", "linkleri": "link",   # "linkedin" ayrı kalır
    "shar+": "paylas", "profile+": "profil",
    # cv / dosya
    "ozgecmis*": "cv", "resume+": "cv", "cvs": "cv",
    "upload+": "yukle", "file+": "dosya", "document+": "dosya", "belge*": "dosya", "attach+": "yukle",
    # silme / süre
    "delete+": "sil", "remov+": "sil", "kaldir+": "sil", "revok+": "sil", "cancel+": "sil", "iptal+": "sil",
    "expir+": "sure", "valid+": "gecerli",
    # mektup
    "letter+": "mektup", "motivation+": "motivasyon", "cover": "motivasyon",
    "mandatory": "zorunlu", "required": "zorunlu", "obligatory": "zorunlu", "sart*": "zorunlu",
    # veri
    "data": "veri", "personal": "kisisel", "privacy": "gizlilik", "stor+": "sakla", "kept": "sakla",
    "bilgi*": "veri", "information": "veri", "safe+": "guvenli", "secur+": "guvenli", "guven*": "guvenli",
    # yaş / cinsiyet / kod / skor / oy / süre
    "age": "yas", "yasim*": "yas", "yasin*": "yas", "gender": "cinsiyet", "sex": "cinsiyet",
    "code": "kod", "codes": "kod", "participant+": "katilimci",
    "score+": "skor", "puan*": "skor", "rank+": "sirala", "siral*": "sirala",
    "vote+": "oy", "thumb+": "oy", "begen*": "oy", "like": "oy",
    "duration": "sure", "suruy*": "sure", "uzun": "sure", "long": "sure",
    "withdraw+": "sil", "cekil+": "sil", "consent": "onay", "box+": "kutu", "kutu*": "kutu", "tick+": "isaretle",
    "under": "kucuk", "minor+": "kucuk",
    # sistemin kendisi
    "site+": "sistem", "sistem+": "sistem", "system+": "sistem", "platform+": "sistem", "uygulama+": "sistem",
    "app": "sistem", "burasi+": "sistem", "prototip+": "sistem", "prototype+": "sistem",
    # KVKK / yasal dayanak
    "gdpr": "kvkk", "kvk": "kvkk", "korun+": "kvkk", "koruma+": "kvkk", "aydinlatma+": "kvkk",
    "hukuk+": "kvkk", "yasal+": "kvkk", "legal+": "kvkk", "kanun+": "kvkk", "law": "kvkk", "regulation+": "kvkk",
    "hak+": "hak", "right+": "hak",
    # dil
    "turkish": "turkce", "turkce+": "turkce", "english": "ingilizce", "ingilizce+": "ingilizce",
    "language+": "dil", "lisan+": "dil", "dili": "dil", "dilde": "dil", "dilinde": "dil", "dilleri": "dil",
    # hesap / kayıt
    "uye+": "kayit", "kayit+": "kayit", "register+": "kayit", "signup": "kayit", "sign": "kayit", "account+": "hesap",
    "hesab*": "hesap", "sifre+": "sifre", "password+": "sifre",
    # cihaz
    "phone": "mobil", "mobile": "mobil", "telefondan": "mobil", "tablet+": "mobil", "mobilde": "mobil",
    # çerez / takip
    "cerez+": "cerez", "cookie+": "cerez", "track+": "takip", "takip+": "takip",
    # anket / hata / süreç
    "anket+": "anket", "survey+": "anket", "questionnaire": "anket",
    "hata+": "hata", "error+": "hata", "wrong": "hata", "fail+": "hata", "broken": "hata",
    "stuck": "takildi", "takil+": "takildi", "donuyor": "takildi",
    "tab": "sayfa", "tabs": "sayfa", "sekme+": "sayfa", "page+": "sayfa", "sayfa+": "sayfa",
    "close": "kapat", "kapat+": "kapat", "refresh+": "yenile",
    # ilan / başvuru / sonuç
    "listing+": "ilan", "opportunit+": "ilan", "ilan+": "ilan", "project+": "proje", "proje+": "proje",
    "appl+": "basvur", "basvur+": "basvur", "join": "katil",
    "result+": "sonuc", "sonuc+": "sonuc", "irrelevant": "alakasiz", "alakasiz+": "alakasiz", "ilgisiz+": "alakasiz",
    "save": "sakla", "kaydet+": "sakla", "kayded+": "sakla", "record+": "sakla", "download+": "indir", "indir+": "indir",
    "fit": "uygun", "fits": "uygun", "suit+": "uygun", "uygun+": "uygun",
    "see": "gor", "visible": "gor", "gor+": "gor", "show+": "gor", "goster+": "gor", "view+": "gor",
    "all": "tum", "tum+": "tum", "more": "tum", "fazla": "tum", "diger+": "tum",
    "answer+": "doldur", "soru+": "soru", "question+": "soru",
    "remember+": "kayip", "hatirla+": "kayip",
    "change+": "guncel", "degistir+": "guncel", "update+": "guncel", "guncelle+": "guncel",
    "maximum": "sinir", "max": "sinir", "put": "yaz", "write": "yaz", "yaz+": "yaz",
    "metin+": "metin", "metn+": "metin", "text": "metin", "adim": "ad", "adimi": "ad", "name+": "ad", "isim+": "ad",
    "ayni": "benzer", "same": "benzer",
    "yurt": "yurtdisi", "yurtdisi+": "yurtdisi", "abroad": "yurtdisi", "turkiye+": "yurtdisi", "turkey": "yurtdisi",
    "country": "yurtdisi", "ulke+": "yurtdisi", "sunucu+": "sunucu", "server+": "sunucu", "tutul+": "sakla", "sakla+": "sakla",
    "yavas+": "sure", "slow+": "sure", "guvenilir+": "guvenilir", "reliab+": "guvenilir", "dogru+": "guvenilir",
    "giris+": "giris", "login": "giris", "log": "giris", "oturum+": "giris",
    "merhaba": "selam", "selam+": "selam", "hello": "selam", "hi": "selam", "hey": "selam",
    "tesekkur+": "tesekkur", "sagol+": "tesekkur", "sag": "tesekkur", "thank+": "tesekkur", "thx": "tesekkur",
    "lost": "kayip", "lose": "kayip", "forgot+": "kayip", "unut+": "kayip", "kaybet+": "kayip",
    "fill": "doldur", "doldur+": "doldur",
    # yapay zekâ / adil sıralama
    # "yapayzeka" olmaz: "yapa" genel fiil kökü olarak durak listesinde
    "ai": "yz", "yapay": "yz", "artificial": "yz", "chatgpt": "yz", "gpt": "yz", "chatbot+": "yz", "bot": "yz",
    "model+": "model", "fair": "adil", "fairness": "adil", "adil+": "adil",
    "cesitlil+": "cesitlilik", "divers+": "cesitlilik", "variety": "cesitlilik", "benzer+": "benzer", "similar": "benzer",
    "limit+": "sinir", "sinir+": "sinir", "mask+": "maske", "maske+": "maske",
    "esc": "dayanisma", "solidarity": "dayanisma", "dayanisma+": "dayanisma", "volunteer+": "gonullu", "gonullu+": "gonullu",
    "contact+": "iletisim", "iletisim+": "iletisim", "ulas+": "iletisim",
    "arastirma+": "arastirma", "research+": "arastirma", "gelistir+": "gelistir", "develop+": "gelistir",
    "behind": "arastirma", "yurut+": "arastirma", "hazirla+": "gelistir", "made": "gelistir", "built": "gelistir",
    "nereden": "kaynak", "nerede": "kaynak", "where": "kaynak", "come": "kaynak", "comes": "kaynak", "source+": "kaynak", "kaynak+": "kaynak", "alin+": "kaynak",
    "niyet": "motivasyon", "assistant": "asistan", "asistan+": "asistan",
    "tekrar": "tekrar", "again": "tekrar", "previous": "onceki", "onceki+": "onceki", "eski+": "onceki",
    # Türkçe kökler: çekimli bütün halleri tek köke
    "sil+": "sil", "veri+": "veri",
}
_TAM = {k: v for k, v in ES_ANLAM.items() if not k.endswith(("*", "+"))}
_ON = sorted(((k[:-1], v, k.endswith("+")) for k, v in ES_ANLAM.items() if k.endswith(("*", "+"))),
             key=lambda kv: -len(kv[0]))


def es_anlam(t: str) -> str:
    out = []
    for w in t.split():
        if w in _TAM:
            w = _TAM[w]
        else:
            for k, v, butun in _ON:
                if w.startswith(k):
                    w = v if butun else v + w[len(k):]
                    break
        out.append(w)
    return " ".join(out)


# 3) Durak kelimeler ---------------------------------------------------------
# Soru kelimeleri, bağlaçlar ve genel fiiller her soruda geçer; bırakılırsa "hava nasıl" sırf
# "nasıl" yüzünden SSS'ye benzer. Son satır: kesme işaretinden sonra kalan ekler ("CV'm" → "cv m").
DURAK = set("""
nasil neden niye nerede nereden ne nedir kim kimler hangi kac mi mu miyim misin musun musunuz misiniz
midir mudur miyiz bir ve veya ile icin ben benim bana beni sen siz da de ya ki olur olmaz olarak
gerekiyor gerek lazim acaba var yok demek anlama anlami geliyor ise yariyor yarar yarayan olmali olmasi olsun
how do does did can could will would should is are am be been was were the my mine i me a an where
what why who which when to as of for in on at it this that there any have has get got find you your bu here
with from about please zeka intelligence european avrupa corps programi programme program sadece only
up still yet just also really don t s isn doesn didn won instead yerine
kimsin kimsiniz disina disinda
i im ima imi imin imde ime in ini ine inde ya ye yi yu u um umu un unu n ni nin nu nun ta te dan den tan ten la le yla yle
""".split())
DURAK_KOK = ("iste", "isti", "yapa", "yapi", "edebil", "olabil", "bulur", "bulab", "want", "need",
             "kullan", "use", "usin", "verir", "vere", "veriy", "geliy", "geld", "gerek", "yariy")   # çekimli genel fiiller


# Her kelimesi durak olan soru: "bu nedir" / "what is this" → sistemin kendisi; "sen ne işe yarıyorsun" → asistan
GOSTERME = {"sen": "asistan", "you": "asistan", "bu": "sistem", "burasi": "sistem", "this": "sistem", "it": "sistem",
            "here": "sistem"}


def hazirla(t: str) -> Counter:
    # genel fiiller eş anlam sözlüğünden ÖNCE de atılır: "verir" → "veri" olup veri sorularına benzemesin
    ham = [w for w in normalize(t).split() if w in _TAM or not w.startswith(DURAK_KOK)]
    ham = es_anlam(" ".join(ham)).split()
    kelimeler = [w for w in ham if w not in DURAK and not w.startswith(DURAK_KOK)]
    if not kelimeler:
        kelimeler = next(([v] for k, v in GOSTERME.items() if k in ham), [])
    return ngramlar(" ".join(kelimeler))


# 4) Karakter n-gram ---------------------------------------------------------
# " linkini " → " l", "li", ..., " link", ... — ekli halleri ortak parçalar üzerinden yakın çıkar.
def ngramlar(t: str, n_min=2, n_max=5) -> Counter:
    c = Counter()
    for w in t.split():
        w = f" {w} "
        for n in range(n_min, n_max + 1):
            for i in range(len(w) - n + 1):
                c[w[i:i + n]] += 1
    return c


# 5) Kapsam bekçisi ----------------------------------------------------------
# Kodla yakalanır, eşleştiriciye gitmez (Local-Ai filtresindeki inlet mantığı).
KAPSAM_DISI = re.compile(
    r"(?i)(hangi proje|bana uygun|bana .*öner|proje öner|tavsiye|cv'?m (iyi|nasıl|yeterli)|şans(ım)?|kabul edil|"
    r"which project|recommend|suggest .*project|suit(able|s) me|is my cv|my chances|will i (be|get) accept)")
KAPSAM_DISI_CEVAP = {
    "tr": "Bu asistan yalnızca süreç hakkındaki soruları cevaplar. Sana uygun projeler bir sonraki sayfada listelenecek.",
    "en": "This assistant only answers questions about the process. Projects that fit you will be listed on the next page.",
}
ESLESMEDI_CEVAP = {
    "tr": "Bu soruyu cevaplayamıyorum. Sık sorulan soruların tamamına SSS sayfasından bakabilirsin.",
    "en": "I can't answer that. You can see all frequently asked questions on the FAQ page.",
}


# 6) TF-IDF + kosinüs --------------------------------------------------------
class SSSMotoru:
    def __init__(self, faq: list, esik=0.45, fark=0.04):
        """faq: [{id, sorular: [...], cevap: {tr: ..., en: ...}}]"""
        self.faq, self.esik, self.fark = faq, esik, fark
        self.madde, dokumanlar = [], []
        for i, item in enumerate(faq):
            for q in item["sorular"]:
                dokumanlar.append(hazirla(q))
                self.madde.append(i)
        N = len(dokumanlar)
        df = Counter(g for d in dokumanlar for g in d)
        self.idf = {g: math.log((1 + N) / (1 + k)) + 1 for g, k in df.items()}   # yaygın parça → düşük ağırlık
        self.vektorler = [self._vektor(d) for d in dokumanlar]

    def _vektor(self, c: Counter) -> dict:
        v = {g: (1 + math.log(k)) * self.idf[g] for g, k in c.items() if g in self.idf}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {g: x / norm for g, x in v.items()}           # L2 normlu → nokta çarpım = kosinüs

    @staticmethod
    def _kosinus(a: dict, b: dict) -> float:
        if len(a) > len(b):
            a, b = b, a
        return sum(x * b.get(g, 0.0) for g, x in a.items())

    def skorla(self, soru: str):
        q = self._vektor(hazirla(soru))
        en_iyi = {}
        for v, i in zip(self.vektorler, self.madde):
            s = self._kosinus(q, v)
            if s > en_iyi.get(i, -1.0):
                en_iyi[i] = s
        return sorted(en_iyi.items(), key=lambda x: -x[1])

    def cevapla(self, soru: str, cevap_dili: str = None) -> dict:
        """cevap_dili: sitenin seçili dili ('tr'/'en'); verilmezse sorunun dili tahmin edilir."""
        d = cevap_dili if cevap_dili in ("tr", "en") else dil(soru)
        if KAPSAM_DISI.search(soru):
            return {"sonuc": "kapsam_disi", "dil": d, "id": None, "skor": None, "fark": None,
                    "cevap": KAPSAM_DISI_CEVAP[d]}
        sirali = self.skorla(soru)
        i1, s1 = sirali[0]
        s2 = sirali[1][1] if len(sirali) > 1 else 0.0
        tamam = s1 >= self.esik and (s1 - s2) >= self.fark
        return {"sonuc": "eslesti" if tamam else "eslesmedi", "dil": d,
                "id": self.faq[i1]["id"], "skor": round(s1, 3), "fark": round(s1 - s2, 3),
                "cevap": self.faq[i1]["cevap"][d] if tamam else ESLESMEDI_CEVAP[d]}
