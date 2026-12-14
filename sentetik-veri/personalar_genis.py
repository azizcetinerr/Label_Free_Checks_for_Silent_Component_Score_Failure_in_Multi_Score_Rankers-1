"""Genişletilmiş kişi havuzu (2026-12-12) ve onun iki bağımsız yarısı (A / B).

personalar.py'deki ilk havuz ("v1": alan x dil başına 10 beceri + 3 deneyim cümlesi) olduğu gibi kalır.
Burada her alan x dil için 10 beceri + 5 deneyim cümlesi EKLENİR -> 20 beceri + 8 cümle. Bunlar da
ilan metinlerinden/ilan becerilerinden kopyalanmadı, elle yazıldı (döngüsellik / sızıntı olmasın diye).

EN ve TR listeleri sıra sıra birbirinin çevirisidir; A/B bölmesi indeks üzerinden yapıldığı için A_en ve
A_tr aynı içeriği taşır. Bölme her alan için sabit tohumla rastgeledir: v1 maddeleri iki yarıya dağılır.
Her yarı alan x dil başına 10 beceri + 4 cümle içerir; "cok" yoğunluk (8 beceri, 3 cümle) karşılanır.

Çaprazlama sorusu: sıralayıcının yakaladığı sinyal, havuzu kimin/hangi cümlelerle yazdığına mı bağlı,
yoksa alana mı? Aynı tasarım A'dan ve B'den ayrı ayrı üretilip sonuçlar karşılaştırılır.
"""
from __future__ import annotations

import random

from personalar import ALANLAR as ALANLAR_V1

EK = {
    "natr": dict(
        beceri_en=["wildlife rescue", "reforestation", "renewable energy awareness", "water conservation",
                   "zero-waste lifestyle", "nature trail maintenance", "plastic pollution campaigns", "seed saving",
                   "urban beekeeping", "environmental impact surveys"],
        beceri_tr=["yaban hayatı kurtarma", "ağaçlandırma", "yenilenebilir enerji farkındalığı", "su tasarrufu",
                   "sıfır atık yaşam", "doğa patikası bakımı", "plastik kirliliği kampanyaları", "tohum saklama",
                   "kentsel arıcılık", "çevresel etki anketleri"],
        deneyim_en=["Cared for injured hedgehogs and birds at a wildlife rescue centre during the summer.",
                    "Planted saplings in a burnt forest area as part of a reforestation campaign.",
                    "Ran a zero-waste awareness stand at the university and collected recyclable materials.",
                    "Repaired signposts and cleared fallen branches on nature trails in a national park.",
                    "Kept beehives on a community rooftop and taught neighbours about pollinators."],
        deneyim_tr=["Yaz boyunca bir yaban hayatı kurtarma merkezinde yaralı kirpi ve kuşların bakımını yaptım.",
                    "Bir ağaçlandırma kampanyasında yanmış orman alanına fidan diktim.",
                    "Üniversitede sıfır atık farkındalık standı kurdum ve geri dönüştürülebilir malzeme topladım.",
                    "Bir milli parkta patika tabelalarını onardım ve devrilen dalları temizledim.",
                    "Mahalledeki ortak bir çatıda arı kovanlarına baktım ve komşulara tozlayıcıları anlattım."],
    ),
    "edu": dict(
        beceri_en=["storytelling for children", "e-learning content creation", "early childhood education",
                   "STEM activities", "reading support", "peer education", "educational games",
                   "summer school assistance", "after-school programmes", "adult literacy"],
        beceri_tr=["çocuklar için hikâye anlatımı", "e-öğrenme içeriği hazırlama", "erken çocukluk eğitimi",
                   "STEM etkinlikleri", "okuma desteği", "akran eğitimi", "eğitsel oyunlar",
                   "yaz okulu asistanlığı", "okul sonrası programlar", "yetişkin okuryazarlığı"],
        deneyim_en=["Read stories and ran reading games with children at a public library every Sunday.",
                    "Prepared short online lessons and quizzes for a free e-learning platform.",
                    "Assisted teachers at a summer school with science experiments for ten-year-olds.",
                    "Taught basic reading and writing to adults in an evening literacy course.",
                    "Led robotics and coding activities in an after-school STEM club."],
        deneyim_tr=["Her pazar halk kütüphanesinde çocuklara hikâye okudum ve okuma oyunları oynattım.",
                    "Ücretsiz bir e-öğrenme platformu için kısa çevrimiçi dersler ve testler hazırladım.",
                    "Bir yaz okulunda on yaşındaki çocuklarla fen deneyleri yapan öğretmenlere yardım ettim.",
                    "Akşam okuma yazma kursunda yetişkinlere temel okuma ve yazma öğrettim.",
                    "Okul sonrası bir STEM kulübünde robotik ve kodlama etkinliklerine liderlik ettim."],
    ),
    "health": dict(
        beceri_en=["blood donation campaigns", "child health awareness", "palliative care support",
                   "nutrition awareness", "sign language", "hospital volunteering",
                   "medication reminders for the elderly", "stress management", "addiction prevention",
                   "physiotherapy assistance"],
        beceri_tr=["kan bağışı kampanyaları", "çocuk sağlığı farkındalığı", "palyatif bakım desteği",
                   "beslenme farkındalığı", "işaret dili", "hastane gönüllülüğü",
                   "yaşlılara ilaç hatırlatma", "stres yönetimi", "bağımlılık önleme",
                   "fizyoterapi yardımı"],
        deneyim_en=["Organised blood donation days on campus together with the Red Crescent.",
                    "Visited patients in a children's hospital ward and played games with them.",
                    "Supported a palliative care team by keeping company with patients and their families.",
                    "Prepared leaflets on healthy eating and shared them at a neighbourhood health fair.",
                    "Helped physiotherapists set up exercise sessions for older adults recovering from surgery."],
        deneyim_tr=["Kızılay ile birlikte kampüste kan bağışı günleri düzenledim.",
                    "Bir çocuk hastanesi servisinde hastaları ziyaret ettim ve onlarla oyun oynadım.",
                    "Bir palyatif bakım ekibine hastalara ve ailelerine eşlik ederek destek oldum.",
                    "Sağlıklı beslenme üzerine broşürler hazırladım ve mahalle sağlık fuarında dağıttım.",
                    "Ameliyat sonrası iyileşen yaşlılar için egzersiz seanslarını hazırlayan fizyoterapistlere "
                    "yardım ettim."],
    ),
    "cult": dict(
        beceri_en=["dance", "storytelling", "handicrafts", "film making", "exhibition setup", "folk music",
                   "cultural event hosting", "illustration", "puppetry", "radio broadcasting"],
        beceri_tr=["dans", "hikâye anlatıcılığı", "el sanatları", "film yapımı", "sergi kurulumu", "halk müziği",
                   "kültürel etkinlik sunuculuğu", "illüstrasyon", "kukla yapımı ve oynatımı", "radyo yayıncılığı"],
        deneyim_en=["Helped set up a photography exhibition in a municipal art gallery and guided visitors.",
                    "Performed folk dances with a youth ensemble at regional cultural festivals.",
                    "Produced and hosted a weekly music programme on the university radio.",
                    "Taught traditional handicrafts such as marbling and weaving in community workshops.",
                    "Wrote and illustrated a short comic book for a local library project."],
        deneyim_tr=["Belediye sanat galerisinde bir fotoğraf sergisinin kurulumuna yardım ettim ve ziyaretçilere "
                    "rehberlik ettim.",
                    "Bir gençlik topluluğuyla bölgesel kültür festivallerinde halk dansları sergiledim.",
                    "Üniversite radyosunda haftalık bir müzik programı hazırlayıp sundum.",
                    "Toplum atölyelerinde ebru ve dokuma gibi geleneksel el sanatlarını öğrettim.",
                    "Yerel bir kütüphane projesi için kısa bir çizgi roman yazıp resimledim."],
    ),
    "sprt": dict(
        beceri_en=["volleyball", "running club organisation", "martial arts", "cycling tours", "adapted sports",
                   "refereeing", "yoga", "climbing", "sports event volunteering", "camp activities leadership"],
        beceri_tr=["voleybol", "koşu kulübü düzenleme", "dövüş sanatları", "bisiklet turları", "uyarlanmış sporlar",
                   "hakemlik", "yoga", "tırmanış", "spor etkinliği gönüllülüğü", "kamp etkinlikleri liderliği"],
        deneyim_en=["Volunteered at the registration desk and water stations of a city marathon.",
                    "Refereed youth volleyball matches in a regional school league.",
                    "Organised weekly group runs for beginners in a local park.",
                    "Assisted coaches in wheelchair basketball training for young athletes.",
                    "Guided cycling tours for international students around the city."],
        deneyim_tr=["Bir şehir maratonunda kayıt masasında ve su istasyonlarında gönüllü oldum.",
                    "Bölgesel okul liginde gençlerin voleybol maçlarında hakemlik yaptım.",
                    "Yerel bir parkta yeni başlayanlar için haftalık grup koşuları düzenledim.",
                    "Genç sporcuların tekerlekli sandalye basketbolu antrenmanlarında antrenörlere yardım ettim.",
                    "Uluslararası öğrencilere şehir içinde bisiklet turları rehberliği yaptım."],
    ),
    "socl": dict(
        beceri_en=["homeless support", "human rights awareness", "youth work", "volunteering with Roma communities",
                   "anti-discrimination workshops", "gender equality advocacy", "translation for migrants",
                   "visiting isolated elderly people", "community mediation", "civic participation"],
        beceri_tr=["evsizlere destek", "insan hakları farkındalığı", "gençlik çalışması",
                   "Roman topluluklarıyla gönüllülük", "ayrımcılık karşıtı atölyeler",
                   "toplumsal cinsiyet eşitliği savunuculuğu", "göçmenler için tercümanlık",
                   "yalnız yaşayan yaşlıları ziyaret", "toplumsal arabuluculuk", "sivil katılım"],
        deneyim_en=["Served warm meals and collected clothes for homeless people during the winter.",
                    "Facilitated anti-discrimination workshops for secondary school students.",
                    "Interpreted for migrant families at public offices and health centres.",
                    "Organised youth meetings to encourage participation in local decision-making.",
                    "Supported children from Roma communities with homework and social activities."],
        deneyim_tr=["Kış boyunca evsizlere sıcak yemek dağıttım ve kıyafet topladım.",
                    "Ortaokul öğrencilerine yönelik ayrımcılık karşıtı atölyeler yürüttüm.",
                    "Göçmen ailelere kamu kurumlarında ve sağlık merkezlerinde tercümanlık yaptım.",
                    "Gençlerin yerel karar alma süreçlerine katılımını artırmak için gençlik buluşmaları düzenledim.",
                    "Roman topluluklarından çocuklara ödev ve sosyal etkinliklerde destek oldum."],
    ),
    "job": dict(
        beceri_en=["job interview coaching", "LinkedIn profile building", "market research", "customer service",
                   "crowdfunding", "financial literacy", "networking events", "e-commerce", "product pitching",
                   "freelancing"],
        beceri_tr=["iş mülakatı koçluğu", "LinkedIn profili oluşturma", "pazar araştırması", "müşteri hizmetleri",
                   "kitle fonlaması", "finansal okuryazarlık", "iş ağı etkinlikleri", "e-ticaret", "ürün sunumu",
                   "serbest çalışma"],
        deneyim_en=["Organised a career fair where students met local employers and NGOs.",
                    "Taught financial literacy and budgeting basics to young people starting their first job.",
                    "Ran a small online shop selling handmade products and managed its customer service.",
                    "Prepared and pitched a business idea at a regional start-up competition.",
                    "Helped young job seekers build LinkedIn profiles and find internships."],
        deneyim_tr=["Öğrencilerin yerel işverenler ve STK'larla buluştuğu bir kariyer fuarı düzenledim.",
                    "İlk işine başlayan gençlere finansal okuryazarlık ve bütçelemenin temellerini anlattım.",
                    "El yapımı ürünler satan küçük bir çevrimiçi mağaza yürüttüm ve müşteri hizmetlerini yönettim.",
                    "Bölgesel bir girişim yarışmasında bir iş fikri hazırlayıp sundum.",
                    "İş arayan gençlerin LinkedIn profili oluşturmasına ve staj bulmasına yardım ettim."],
    ),
}

BOLME_TOHUMU = 2026
ALANLAR_GENIS = {a: {"ad": ALANLAR_V1[a]["ad"],
                     **{k: ALANLAR_V1[a][k] + EK[a][k] for k in ("beceri_en", "beceri_tr", "deneyim_en", "deneyim_tr")}}
                 for a in ALANLAR_V1}


def _yarilara_bol():
    A, B = {}, {}
    for alan, d in ALANLAR_GENIS.items():
        rnd = random.Random(f"{BOLME_TOHUMU}-{alan}")
        ib = list(range(len(d["beceri_en"])))
        idn = list(range(len(d["deneyim_en"])))
        rnd.shuffle(ib)
        rnd.shuffle(idn)
        yb, yd = len(ib) // 2, len(idn) // 2
        for hedef, sb, sd in ((A, ib[:yb], idn[:yd]), (B, ib[yb:], idn[yd:])):
            hedef[alan] = {"ad": d["ad"],
                           "beceri_en": [d["beceri_en"][i] for i in sb], "beceri_tr": [d["beceri_tr"][i] for i in sb],
                           "deneyim_en": [d["deneyim_en"][i] for i in sd],
                           "deneyim_tr": [d["deneyim_tr"][i] for i in sd]}
    return A, B


ALANLAR_A, ALANLAR_B = _yarilara_bol()
HAVUZLAR = {"v1": ALANLAR_V1, "genis": ALANLAR_GENIS, "A": ALANLAR_A, "B": ALANLAR_B}
