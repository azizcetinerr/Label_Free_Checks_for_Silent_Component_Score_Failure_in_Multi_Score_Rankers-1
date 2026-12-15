"""İSTEĞE BAĞLI EKLENTİ — Local-Ai (Ollama) ile SSS maddelerine soru varyantı üretir.

Sistem bu script olmadan çalışır; bu sadece geliştirme sırasında faq.yaml'ı zenginleştirmek için.
Ollama çalışmıyorsa mesaj verip çıkar. Çıktı doğrudan faq.yaml'a YAZILMAZ: varyantlar/ klasörüne
ayrı dosya olarak yazılır, sen elden geçirip uygun olanları faq.yaml'a (bir kısmını faq_test.yaml'a) taşırsın.

Kullanım:
  python tools/varyant_uret.py                     # tüm maddeler, madde başı 8 TR + 4 EN
  python tools/varyant_uret.py --id europass_link  # tek madde
  python tools/varyant_uret.py --model qwen3.5:9b --tr 10 --en 5
"""
import argparse
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

import yaml

KOK = pathlib.Path(__file__).resolve().parent.parent
OLLAMA = "http://localhost:11434"

ap = argparse.ArgumentParser()
ap.add_argument("--faq", default=str(KOK / "faq.yaml"))
ap.add_argument("--id")
ap.add_argument("--model", default="qwen3.5:9b")
ap.add_argument("--tr", type=int, default=8)
ap.add_argument("--en", type=int, default=4)
a = ap.parse_args()

try:
    urllib.request.urlopen(OLLAMA + "/api/tags", timeout=3)
except (urllib.error.URLError, OSError):
    sys.exit("Ollama'ya ulaşılamadı (localhost:11434). Bu eklenti isteğe bağlı; sistem onsuz çalışır.")

ISTEM = """Bir web sitesinin sık sorulan sorular bölümü için kullanıcı sorusu varyantları üret.
Soru konusu: {sorular}
Cevap (konuyu anlaman için, cevabı tekrar etme): {cevap}

Kurallar:
- {tr} Türkçe, {en} İngilizce soru yaz.
- Gerçek kullanıcılar gibi yaz: günlük dil, kısa, bazıları Türkçe karaktersiz (ucretsiz, nasil), bazıları yazım hatalı.
- Örnek sorulardaki cümleleri tekrar etme; farklı kelimeler ve eş anlamlılar kullan.
- SADECE JSON dizi döndür: ["soru1", "soru2", ...]"""


def uret(item):
    istem = ISTEM.format(sorular=" | ".join(item["sorular"]), cevap=item["cevap"]["tr"], tr=a.tr, en=a.en)
    govde = json.dumps({"model": a.model, "prompt": istem, "stream": False, "think": False,
                        "options": {"temperature": 0.9}}).encode()
    req = urllib.request.Request(OLLAMA + "/api/generate", data=govde, headers={"Content-Type": "application/json"})
    metin = json.load(urllib.request.urlopen(req, timeout=600))["response"]
    m = re.search(r"\[.*\]", metin, re.S)
    if not m:
        print(f"  ! {item['id']}: JSON bulunamadı, ham çıktı atlandı")
        return []
    try:
        liste = json.loads(m.group(0))
    except ValueError:
        print(f"  ! {item['id']}: JSON çözülemedi")
        return []
    var = {s.strip().lower() for s in item["sorular"]}
    return [s.strip() for s in liste if isinstance(s, str) and s.strip() and s.strip().lower() not in var]


faq = yaml.safe_load(open(a.faq, encoding="utf-8"))
cikti = KOK / "varyantlar"
cikti.mkdir(exist_ok=True)
for item in faq:
    if a.id and item["id"] != a.id:
        continue
    print(f"→ {item['id']} ...")
    yeni = uret(item)
    yol = cikti / f"{item['id']}.yaml"
    yol.write_text(yaml.safe_dump({"id": item["id"], "aday_sorular": yeni}, allow_unicode=True, sort_keys=False),
                   encoding="utf-8")
    print(f"  {len(yeni)} aday → {yol.relative_to(KOK)}")
print("\nElden geçir: uygun olanların bir kısmını faq.yaml'a, bir kısmını faq_test.yaml'a taşı, sonra python faq_esik.py")
