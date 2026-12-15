"""Sorunun dili: 'tr' veya 'en'.

Local-Ai/v2/tools/mail_ortak.py içindeki language() fonksiyonundan uyarlandı: aynı fikir (sık geçen işlev
kelimelerini saymak), ama kelime listeleri kısa sorulara göre genişletildi. Orijinal liste mail gövdesi için
yazıldığından "europass ucretli mi" gibi Türkçe karaktersiz kısa soruları İngilizce sayıyordu.
"""
import re

TR = re.compile(r"(?i)\b(mi|mı|mu|mü|miyim|mıyım|musunuz|müsünüz|misiniz|mısınız|midir|mıdır|nasıl|nasil|neden|"
                r"niye|nerede|nereden|nedir|ne|kim|hangi|kaç|kac|var|yok|için|icin|ile|ve|bir|bu|da|de|ben|benim|"
                r"lazım|lazim|gerek|zorunlu|olur|olmaz|acaba|ya)\b")
EN = re.compile(r"(?i)\b(is|are|do|does|did|can|could|will|would|should|how|what|where|why|who|which|when|"
                r"the|a|an|my|i|me|you|your|to|of|for|in|on|with|it|this|that)\b")
TR_HARF = re.compile(r"[çğıöşüÇĞİÖŞÜ]")


def dil(soru: str, varsayilan: str = "tr") -> str:
    tr, en = len(TR.findall(soru)), len(EN.findall(soru))
    if tr == en:                                   # eşitlikte (çoğu zaman 0-0) Türkçe harfe bak
        return "tr" if TR_HARF.search(soru) else varsayilan
    return "tr" if tr > en else "en"
