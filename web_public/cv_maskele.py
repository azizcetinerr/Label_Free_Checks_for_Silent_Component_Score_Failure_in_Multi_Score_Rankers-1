"""CV serbest metnini veri setine yazmadan önce maskeler.

Maskelenenler: kişi adları → [KİŞİ], e-posta → [EPOSTA], telefon → [TELEFON], bağlantı → [LINK],
@kullanıcı adları → [HESAP]. Kurum adları (ör. "Kırşehir Ahi Evran University") korunur, tarihler korunur.

Kişi adı dört yoldan yakalanır:
  1) spaCy NER (PERSON) — pipeline'ın zaten yüklediği model verilirse (nlp=...). en_core_web_lg kullanın:
     en_core_web_sm adları yarım yakalıyor ("Mehmet Yilmaz" → yalnız "Yilmaz").
  2) Yaygın Türkçe ad + büyük harfli kelime ("Elif Demir") — NER'in kurum sandığı Türkçe adlar için.
  3) Unvanlı adlar ("Dr. Ayla Kayabaş", "Prof. John Smith") — ai/anonim.py'deki regex.
  4) Katılımcının kendi adı biliniyorsa (kendi_adi=...) her geçtiği yer; Türkçe karakterden bağımsız.
Otomatik maskeleme kusursuz değildir: açık veri yayımlanmadan önce örneklem üzerinde elle kontrol edilmeli.
"""
import re

from ai.anonim import INSTITUTION, anonymise_titled

LINK = re.compile(r"(?i)\b(?:https?://|www\.)\S+|\b[\w.-]+\.(?:com|org|net|edu|gov|eu|io|me|tr)(?:/\S*)?\b")
EPOSTA = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
HESAP = re.compile(r"(?<![\w@])@[A-Za-z0-9_.]{2,30}\b")
TEL_ADAY = re.compile(r"\+?\(?\d[\d\s().-]{8,}\d")      # aday; 10+ rakam şartı aşağıda


# Türkçe karakter ↔ ASCII: "Çetiner" deseni "Cetiner"ı da yakalar
_ESDEGER = {"c": "[cçCÇ]", "ç": "[cçCÇ]", "g": "[gğGĞ]", "ğ": "[gğGĞ]", "i": "[iıİIî]", "ı": "[iıİI]",
            "o": "[oöOÖ]", "ö": "[oöOÖ]", "s": "[sşSŞ]", "ş": "[sşSŞ]", "u": "[uüUÜ]", "ü": "[uüUÜ]"}


def _tr_desen(kelime: str) -> str:
    out = []
    for ch in kelime:
        k = {"İ": "i", "I": "ı"}.get(ch, ch.lower())          # "İ".lower() iki karakter döndürür
        out.append(_ESDEGER.get(k, re.escape(ch)))
    return "".join(out)


# Yaygın Türkçe adlar. İngilizcede sık geçen kelimeler (Can) bilerek dışarıda; gerekirse genişletin.
TR_ADLAR = """Mehmet Mustafa Ahmet Ali Hüseyin Hasan İbrahim İsmail Osman Yusuf Murat Ömer Ramazan Halil Süleyman
Abdullah Mahmut Recep Salih Fatih Kadir Emre Hakan Adem Kemal Yaşar Bekir Musa Metin Serkan Burak Onur Mert Emir
Cem Eren Furkan Enes Yunus Berk Arda Kerem Kaan Oğuz Serdar Volkan Uğur Tolga Barış Deniz Umut Aziz Batuhan Alper
Ercan Erkan Gökhan Levent Selim Sinan Orhan Erdem Cenk Doğan Taner Sedat Fatma Ayşe Emine Hatice Zeynep Elif Meryem
Zehra Merve Özlem Esra Büşra Kübra Gamze Tuğba Derya Ebru Sibel Hülya Aylin Ayla Seda Gizem Ece Defne Esma Rabia
Sena İrem Buse Damla Melike Hande Burcu Pınar Yasemin Dilek Sevgi Selin Cansu Duygu Aslı Eda Nazlı Berna Didem
Filiz Leyla Melek Nesrin Songül Tülay Elifnur Beyza Şeyma Hilal Nisa Yağmur Tuana Ecrin Azra Miray Ceren""".split()
_AD = re.compile(r"\b(?:" + "|".join(_tr_desen(a) for a in sorted(TR_ADLAR, key=len, reverse=True)) + r")"
                 r"(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü'’-]+){1,2}\b")


def _telefon(m):
    rakam = sum(c.isdigit() for c in m.group(0))
    return "[TELEFON]" if rakam >= 10 else m.group(0)   # "2019 - 2023" (8 rakam) dokunulmaz


def _sakla(desen, metin, kasa):
    """Eşleşmeleri yer tutucuyla değiştirir, sonra geri koymak üzere kasada tutar."""
    def gizle(m):
        anahtar = f"\x00{len(kasa)}\x00"
        kasa[anahtar] = m.group(0)
        return anahtar
    return desen.sub(gizle, metin)


def cv_maskele(metin: str, nlp=None, kendi_adi: str = None) -> tuple:
    """(maskelenmiş_metin, sayılar) döndürür. sayılar: hangi türden kaç maskeleme yapıldığı."""
    if not metin:
        return metin, {}
    sayi = {}

    def say(tur, n):
        if n:
            sayi[tur] = sayi.get(tur, 0) + n

    # 1) iletişim bilgileri (kurum koruması bunlardan önce gelmez: e-posta alan adları kurum değildir)
    metin, n = EPOSTA.subn("[EPOSTA]", metin); say("eposta", n)
    metin, n = LINK.subn("[LINK]", metin); say("link", n)
    metin, n = HESAP.subn("[HESAP]", metin); say("hesap", n)
    once = metin.count("[TELEFON]")
    metin = TEL_ADAY.sub(_telefon, metin); say("telefon", metin.count("[TELEFON]") - once)

    # 2) kurum adlarını geçici olarak sakla (içindeki kişi adları maskelenmesin)
    kasa = {}
    metin = _sakla(INSTITUTION, metin, kasa)

    # 3) kendi adı
    if kendi_adi:
        parcalar = [p for p in re.split(r"\s+", kendi_adi.strip()) if len(p) >= 2]
        for p in sorted(parcalar, key=len, reverse=True):
            metin, n = re.subn(rf"\b{_tr_desen(p)}\b", "[KİŞİ]", metin, flags=re.I); say("kisi", n)

    # 4) unvanlı adlar
    once = metin.count("[KİŞİ]")
    metin = anonymise_titled(metin)
    say("kisi", metin.count("[KİŞİ]") - once)

    # 5) spaCy NER — sondan başa değiştir ki konumlar kaymasın
    if nlp is not None:
        doc = nlp(metin)
        kisiler = [e for e in doc.ents if e.label_ == "PERSON" and "\x00" not in e.text and "[" not in e.text]
        for e in reversed(kisiler):
            son = e.start_char + len(e.text.rstrip())          # varlığın sonundaki boşluk/satır sonu kalsın
            metin = metin[:e.start_char] + "[KİŞİ]" + metin[son:]
        say("kisi", len(kisiler))

    # 5b) yaygın Türkçe ad + büyük harfli kelime (NER'in kaçırdıkları)
    metin, n = _AD.subn("[KİŞİ]", metin); say("kisi", n)

    # 6) kurumları geri koy, ardışık yer tutucuları birleştir
    for k, v in kasa.items():
        metin = metin.replace(k, v)
    metin = re.sub(r"\[KİŞİ\](\s+\[KİŞİ\])+", "[KİŞİ]", metin)
    return metin, sayi
