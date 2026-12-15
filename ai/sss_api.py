"""Flask blueprint: POST /api/sss — soruyu cevaplar, sonucu kaydeder.

Bağımsız kullanım (kayıt ai/kayit/sss_<tarih>.jsonl dosyasına):
    from ai.sss_api import sss_blueprint
    app.register_blueprint(sss_blueprint())

web_public ile (kayıt mevcut event_log sistemine, HF yedeğiyle birlikte):
    app.register_blueprint(sss_blueprint(
        kaydet=lambda **f: event_log.save("faq_question", visitor=_visitor(), test=_test_mi(),
                                          session=session.get("session_id"), **f)))

log_metin=True: soru metni anonimleştirilip kaydedilir. Bunu yalnızca aydınlatma metni soru metninin
kaydını kapsıyorsa aç; kapalıyken yalnızca sonuç/madde/skor kaydedilir.
"""
import json
import pathlib
from datetime import datetime, timezone

import re

import yaml
from flask import Blueprint, jsonify, render_template_string, request
from markupsafe import Markup, escape

from .anonim import soru_maskele
from .sss_motoru import SSSMotoru

KOK = pathlib.Path(__file__).resolve().parent


def _yerel_kaydet(**alanlar):
    klasor = KOK / "kayit"
    klasor.mkdir(exist_ok=True)
    simdi = datetime.now(timezone.utc)
    kayit = {"time": simdi.isoformat(timespec="seconds"), "kind": "faq_question", **alanlar}
    with open(klasor / f"sss_{simdi:%Y%m%d}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")


SSS_SAYFASI = """<!DOCTYPE html><html lang="{{ dil }}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{{ m('faq_title') }}</title></head>
<body style="font-family:system-ui,sans-serif;max-width:760px;margin:2rem auto;padding:0 1rem;line-height:1.55;color:#222">
<p style="text-align:right;margin:0"><a href="?lang={{ 'en' if dil == 'tr' else 'tr' }}">{{ m('switch_to') }}</a></p>
<h1>{{ m('faq_title') }}</h1>
{% for s in maddeler %}<section style="margin:1.4rem 0;padding-bottom:1rem;border-bottom:1px solid #eee">
<h3 style="margin:0 0 .35rem">{{ s.baslik }}</h3><p style="margin:0;white-space:pre-line">{{ s.cevap }}</p>
</section>{% endfor %}
<p><a href="/">{{ m('home') }}</a></p></body></html>"""

_LINK = re.compile(r"\[([^\]]+)\]\((https://[^\s)]+|/(?!/)[^\s)]*)\)")


def linkle(metin: str) -> Markup:
    """[metin](https://...) → güvenli <a>; geri kalan her şey HTML-kaçışlı düz metin."""
    parca, i = [], 0
    for m in _LINK.finditer(metin):
        parca.append(escape(metin[i:m.start()]))
        parca.append(Markup('<a href="{}" target="_blank" rel="noopener noreferrer">{}</a>').format(m.group(2), m.group(1)))
        i = m.end()
    parca.append(escape(metin[i:]))
    return Markup("").join(parca)


_VARSAYILAN_METIN = {"faq_title": ("Sık sorulan sorular", "Frequently asked questions"),
                     "switch_to": ("English", "Türkçe"), "home": ("← Ana sayfa", "← Home")}


def _ilk(sorular, ingilizce):
    """baslik yazılmamışsa: maddenin ilk Türkçe ya da ilk İngilizce sorusu."""
    try:
        from .dil import dil
    except ImportError:
        from dil import dil
    hedef = "en" if ingilizce else "tr"
    return next((s for s in sorular if dil(s) == hedef), sorular[0])


def _istekten_dil():
    d = (request.args.get("lang") or request.cookies.get("fp_dil") or "").lower()
    return d if d in ("tr", "en") else (request.accept_languages.best_match(("tr", "en")) or "en")


def sss_blueprint(kaydet=None, log_metin=False, faq_yolu=KOK / "faq.yaml", dil_sec=None, metin=None):
    """dil_sec(): sitenin seçili dili ('tr'/'en'); metin(anahtar): arayüz metni (web_public/i18n ile).
    İkisi verilmezse dil ?lang / fp_dil çerezi / tarayıcıdan, metinler yerleşik sözlükten alınır."""
    faq = yaml.safe_load(open(faq_yolu, encoding="utf-8"))
    motor = SSSMotoru(faq)                                                  # açılışta 1 kez
    for m in faq:
        m.setdefault("baslik", {"tr": _ilk(m["sorular"], False), "en": _ilk(m["sorular"], True)})
    kaydet = kaydet or _yerel_kaydet
    dil_sec = dil_sec or _istekten_dil
    if metin is None:
        def metin(anahtar):
            tr, en = _VARSAYILAN_METIN.get(anahtar, (anahtar, anahtar))
            return tr if dil_sec() == "tr" else en
    bp = Blueprint("sss", __name__)

    @bp.get("/sss")
    def sss_sayfasi():
        d = dil_sec()
        maddeler = [{"baslik": m["baslik"][d], "cevap": linkle(m["cevap"][d])} for m in faq
                    if m["id"] not in ("selam", "tesekkur")]
        return render_template_string(SSS_SAYFASI, maddeler=maddeler, dil=d, m=metin)

    @bp.post("/api/sss")
    def sss():
        govde = request.get_json(silent=True) or {}
        soru = (govde.get("soru") or "").strip()[:500]
        if not soru:
            return jsonify({"hata": "bos_soru"}), 400
        d = govde.get("dil") if govde.get("dil") in ("tr", "en") else dil_sec()   # cevap = sitenin dili
        r = motor.cevapla(soru, cevap_dili=d)
        alanlar = {"sonuc": r["sonuc"], "dil": r["dil"], "faq_id": r["id"], "skor": r["skor"], "fark": r["fark"]}
        if log_metin:
            alanlar["soru_maskeli"] = soru_maskele(soru)          # kimlik/IBAN vb. varsa None
        try:
            kaydet(**alanlar)
        except Exception:                                         # kayıt hatası cevabı engellemesin
            pass
        return jsonify({"cevap": r["cevap"], "sonuc": r["sonuc"], "sss_sayfasi": r["sonuc"] != "eslesti"})

    return bp
