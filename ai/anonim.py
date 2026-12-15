"""Soru metnini loglamadan önce anonimleştirir.

86–170. satırlar Local-Ai/v2/tools/mail_ortak.py'den değiştirilmeden alındı (anonymise ve yardımcıları).
Web'de mbox'tan toplanan isim listesi olmadığı için anonymise() names=() ile çağrılır: link, e-posta,
numara, tarih, hitaptaki ve unvanlı isimler maskelenir; unvansız düz isimler maskelenmez.
"""
import re

# ---------- anonymisation ----------
TITLE = r"(?:Prof\.?|Dr\.?|Doç\.?|Assoc\.?|Assist\.?|Asst\.?|Mr\.?|Ms\.?|Mrs\.?|Öğr\.?|Gör\.?|Üyesi)"
GREETING = re.compile(
    r"^(\s*(?:Dear|Hi|Hello|Sayın|Merhaba(?:lar)?|Değerli)\s+(?:" + TITLE + r"\s*)*)"
    r"((?:(?!(?:Prof|Dr|Doç|Mr|Ms|Mrs|Assoc|Assist|Asst|Öğr|Gör)\b)[A-ZÇĞİÖŞÜ][\w'’\-]+[ \t]*"
    r"(?:(?:and|ve|&)[ \t]+|,[ \t]+(?=[A-ZÇĞİÖŞÜ]))?){1,4})", re.M)   # [ \t]: never continue onto the next line
KEEP_IN_GREETING = {"Hocam", "Hocamız", "İlgili", "Yetkili", "Team", "Committee", "All", "Everyone", "Sir", "Madam", "Merhaba"}

AY = (r"(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|"
      r"Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık)")
DATE = re.compile(r"(?i)\b(\d{1,2}(st|nd|rd|th)?\s+)?" + AY + r"\.?(\s+\d{1,2}(st|nd|rd|th)?)?,?\s+20\d\d\b"
                  r"|\b\d{1,2}[./]\d{1,2}[./]20\d\d\b"
                  r"|\b\d{1,2}(st|nd|rd|th|'?(de|da|te|ta|e|a|ye|ya))?\s+" + AY + r"('?\w{0,4})?\b"
                  r"|\b" + AY + r"\s+\d{1,2}(st|nd|rd|th)?\b")
# mails with this kind of content are never used as examples or training data
PERSONAL = re.compile(r"(?i)\bIBAN\b|hesap no|date of birth|doğum tarihi|passport|pasaport|kimlik no|postal address|"
                      r"tc kimlik|t\.c\. kimlik")


def anonymise_greeting(text):
    def repl(m):
        words = re.findall(r"[A-ZÇĞİÖŞÜ][\w'’\-]+|\s+|and|ve|&|,", m.group(2))
        if any(w in KEEP_IN_GREETING for w in words) and all(w in KEEP_IN_GREETING or not w.strip() for w in words):
            return m.group(0)
        out = re.sub(r"[A-ZÇĞİÖŞÜ][\w'’\-]+", lambda w: w.group(0) if w.group(0) in KEEP_IN_GREETING else "[ALICI]", m.group(2))
        return m.group(1) + re.sub(r"\[ALICI\](\s+\[ALICI\])+", "[ALICI]", out)
    return GREETING.sub(repl, text)


# person names that are part of an institution name ("Burdur Mehmet Akif Ersoy Üniversitesi", "Ahi Evran University")
INSTITUTION = re.compile(
    r"(?:[A-ZÇĞİÖŞÜ][\w'’\-]+[ \t]+){1,5}(?:Üniversite\w*|University|Universität|Université|Universidad\w*|"
    r"Institute|Enstitü\w*|Vakf\w*|Hastane\w*|Lise\w*|Fakülte\w*|College|Building|Hall)\b")


def replace_names(text, names, token="[KİŞİ]"):
    """Replace known name parts with token, but leave institution names intact."""
    if not names:
        return text
    kept = {}

    def hide(m):
        kept[f"\x00{len(kept)}\x00"] = m.group(0)
        return f"\x00{len(kept) - 1}\x00"
    text = INSTITUTION.sub(hide, text)
    pattern = re.compile(r"\b(" + "|".join(sorted(map(re.escape, names), key=len, reverse=True)) + r")\b")
    text = pattern.sub(token, text)
    text = re.sub(re.escape(token) + r"(\s+" + re.escape(token) + r")+", token, text)
    for key, val in kept.items():
        text = text.replace(key, val)
    return text


# a name written after an academic/courtesy title is a person even if it never appeared in a mail header
TITLED_NAME = re.compile(
    r"\b((?:Prof\.?\s*Dr\.?|Doç\.?\s*Dr\.?|Dr\.?\s*Öğr\.?\s*Üyesi|Arş\.?\s*Gör\.?|Öğr\.?\s*Gör\.?|"
    r"Assoc\.?\s*Prof\.?|Asst\.?\s*Prof\.?|Assist\.?\s*Prof\.?|Prof\.?|Dr\.?|Mr\.?|Ms\.?|Mrs\.?)[ \t]+)"
    r"((?:(?:van|von|de|den|der|da|di|le|la)[ \t]+)*"
    r"(?:(?!(?:Prof|Dr|Doç|Öğr|Gör|Üyesi|Arş|Assoc|Asst|Assist|Mr|Ms|Mrs)\b)[A-ZÇĞİÖŞÜ][\w'’\-]+"
    r"(?:[ \t]+|(?=[,.;:)\n]|$))){1,3})")


def anonymise_titled(text):
    def repl(m):
        words = m.group(2).split()
        if words and words[0] in KEEP_IN_GREETING:
            return m.group(0)
        return m.group(1) + "[KİŞİ]" + (" " if m.group(2).endswith((" ", "\t")) else "")
    return TITLED_NAME.sub(repl, text)


def anonymise(text, names=(), mask_dates=True):
    """Replace links, e-mail addresses, numbers, known names and (optionally) dates with placeholders."""
    text = re.sub(r"https?://\S+", "[LINK]", text)
    text = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[EPOSTA]", text)
    text = re.sub(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)", "[NUMARA]", text)
    text = re.sub(r"\b\d{4}[A-Z]\d{6,}\b", "[NUMARA]", text)           # application numbers such as 1919B0125...
    text = re.sub(r"(?i)\b(passcode|password|parola|şifre|meeting id)\s*[:=]?\s*\S+", r"\1 [GİZLİ]", text)
    if mask_dates:
        text = DATE.sub("[TARİH]", text)
    text = anonymise_greeting(text)                              # greeting names -> [ALICI] before the name list
    text = anonymise_titled(text)                                # "Arş. Gör. Ayşe Yılmaz" -> "Arş. Gör. [KİŞİ]"
    text = replace_names(text, names)
    return re.sub(r"\n{3,}", "\n\n", text).strip()



def soru_maskele(soru: str):
    """Loglanacak metni döndürür; kimlik/IBAN/pasaport gibi içerik varsa None (metin hiç loglanmaz)."""
    if PERSONAL.search(soru):
        return None
    return anonymise(soru, names=(), mask_dates=True)
