"""Sentetik CV üretiminin "bilgi tabanı": hangi alanın (topic) hangi beceri/deneyim kalıplarıyla
temsil edildiği. Her sentetik CV bu tablodan BİR ana alan seçer -> o alan CV'nin bilinen etiketi
(ground truth) olur. Değerlendirmede sıralayıcının ilk K ilanında bu alanın oranına bakılır.

Önemli: kelime dağarcığı ilan metinlerinden/ilan becerilerinden KOPYALANMADI, elle yazıldı.
İlanlardan çekseydik sistem kendi verisini geri bulurdu (döngüsellik / sızıntı).

Alan kodları Youth Portal 'topics' sütunundaki kodlarla aynıdır.
"""

# kod -> (okunur ad, İngilizce beceriler, Türkçe beceriler, İngilizce deneyim cümleleri, Türkçe deneyim cümleleri)
ALANLAR = {
    "natr": dict(
        ad="Çevre ve doğa koruma",
        beceri_en=["environmental education", "tree planting", "waste sorting and recycling", "composting",
                   "biodiversity monitoring", "organic gardening", "beach clean-up organisation",
                   "permaculture", "climate change awareness", "sustainable agriculture"],
        beceri_tr=["çevre eğitimi", "fidan dikimi", "atık ayrıştırma ve geri dönüşüm", "kompost yapımı",
                   "biyoçeşitlilik izleme", "organik bahçecilik", "sahil temizliği organizasyonu",
                   "permakültür", "iklim değişikliği farkındalığı", "sürdürülebilir tarım"],
        deneyim_en=["Volunteered every weekend at a community garden, planting trees and maintaining compost bins.",
                    "Organised beach clean-up days with local schools and recorded the collected waste.",
                    "Assisted a nature park in monitoring bird populations and guiding visitors on trails."],
        deneyim_tr=["Hafta sonları mahalle bostanında gönüllü olarak fidan diktim ve kompost alanını düzenledim.",
                    "Yerel okullarla sahil temizliği günleri düzenledim ve toplanan atıkları kayıt altına aldım.",
                    "Bir tabiat parkında kuş sayımına yardım ettim ve ziyaretçilere patika rehberliği yaptım."],
    ),
    "edu": dict(
        ad="Eğitim ve öğretim",
        beceri_en=["tutoring", "lesson planning", "teaching children", "non-formal education methods",
                   "classroom management", "language teaching", "curriculum development", "mentoring students",
                   "workshop facilitation", "homework support"],
        beceri_tr=["özel ders verme", "ders planı hazırlama", "çocuklara öğretim", "yaygın eğitim yöntemleri",
                   "sınıf yönetimi", "dil öğretimi", "müfredat geliştirme", "öğrenci mentorluğu",
                   "atölye yürütme", "ödev desteği"],
        deneyim_en=["Gave free maths and English lessons to primary school pupils twice a week.",
                    "Designed and ran non-formal learning workshops for teenagers at a youth centre.",
                    "Mentored first-year university students during their orientation semester."],
        deneyim_tr=["Haftada iki gün ilkokul öğrencilerine ücretsiz matematik ve İngilizce dersi verdim.",
                    "Bir gençlik merkezinde gençlere yönelik yaygın eğitim atölyeleri tasarlayıp yürüttüm.",
                    "Birinci sınıf üniversite öğrencilerine oryantasyon döneminde mentorluk yaptım."],
    ),
    "health": dict(
        ad="Sağlık ve iyi oluş",
        beceri_en=["first aid", "elderly care", "patient support", "mental health awareness",
                   "healthy lifestyle promotion", "caregiving", "nursing assistance", "psychological first aid",
                   "health education", "hygiene practices"],
        beceri_tr=["ilk yardım", "yaşlı bakımı", "hasta desteği", "ruh sağlığı farkındalığı",
                   "sağlıklı yaşamı teşvik", "bakım verme", "hemşirelik yardımı", "psikolojik ilk yardım",
                   "sağlık eğitimi", "hijyen uygulamaları"],
        deneyim_en=["Supported residents of an elderly care home with daily activities and social time.",
                    "Completed a certified first aid course and volunteered at the medical tent of city events.",
                    "Helped organise mental health awareness sessions for university students."],
        deneyim_tr=["Bir huzurevinde sakinlere günlük işlerde ve sosyal etkinliklerde destek oldum.",
                    "Sertifikalı ilk yardım eğitimini tamamladım ve şehir etkinliklerinin sağlık çadırında gönüllü oldum.",
                    "Üniversite öğrencileri için ruh sağlığı farkındalık oturumlarının düzenlenmesine yardım ettim."],
    ),
    "cult": dict(
        ad="Kültür ve yaratıcılık",
        beceri_en=["theatre", "photography", "graphic design", "music performance", "event planning for festivals",
                   "museum guiding", "creative writing", "painting", "video editing", "cultural heritage"],
        beceri_tr=["tiyatro", "fotoğrafçılık", "grafik tasarım", "müzik performansı", "festival etkinlik planlama",
                   "müze rehberliği", "yaratıcı yazarlık", "resim", "video kurgu", "kültürel miras"],
        deneyim_en=["Volunteered at the city film festival, coordinating screenings and welcoming guests.",
                    "Photographed and edited videos for a local cultural association's social media.",
                    "Acted and helped with stage design in a university theatre group for three years."],
        deneyim_tr=["Şehir film festivalinde gönüllü olarak gösterimleri koordine ettim ve misafirleri karşıladım.",
                    "Yerel bir kültür derneğinin sosyal medyası için fotoğraf çektim ve video kurguladım.",
                    "Üç yıl boyunca üniversite tiyatro topluluğunda oynadım ve sahne tasarımına yardım ettim."],
    ),
    "sprt": dict(
        ad="Spor ve beden eğitimi",
        beceri_en=["sports coaching", "football training", "outdoor activities", "physical education",
                   "swimming instruction", "organising sports tournaments", "fitness training", "hiking guiding",
                   "team sports", "basketball"],
        beceri_tr=["spor antrenörlüğü", "futbol antrenmanı", "açık hava etkinlikleri", "beden eğitimi",
                   "yüzme eğitmenliği", "spor turnuvası düzenleme", "fitness antrenmanı", "doğa yürüyüşü rehberliği",
                   "takım sporları", "basketbol"],
        deneyim_en=["Coached a children's football team every Saturday and organised a local tournament.",
                    "Assisted swimming instructors at a municipal pool during summer camps.",
                    "Led weekend hiking trips for a university outdoor sports club."],
        deneyim_tr=["Her cumartesi bir çocuk futbol takımını çalıştırdım ve yerel bir turnuva düzenledim.",
                    "Yaz kamplarında belediye havuzunda yüzme eğitmenlerine yardımcı oldum.",
                    "Üniversite doğa sporları kulübü için hafta sonu yürüyüşlerine liderlik ettim."],
    ),
    "socl": dict(
        ad="Sosyal içerme",
        beceri_en=["social work", "working with people with disabilities", "community outreach",
                   "supporting disadvantaged youth", "inclusion activities", "working with refugees",
                   "food bank coordination", "active listening", "intercultural communication", "conflict resolution"],
        beceri_tr=["sosyal hizmet", "engelli bireylerle çalışma", "topluma erişim çalışmaları",
                   "dezavantajlı gençlere destek", "içerme etkinlikleri", "mültecilerle çalışma",
                   "gıda bankası koordinasyonu", "aktif dinleme", "kültürlerarası iletişim", "çatışma çözümü"],
        deneyim_en=["Supported young people with disabilities in daily activities at a day centre.",
                    "Coordinated food distribution at a community food bank for low-income families.",
                    "Ran conversation clubs to help refugee families integrate into the neighbourhood."],
        deneyim_tr=["Bir gündüz merkezinde engelli gençlere günlük etkinliklerde destek oldum.",
                    "Dar gelirli aileler için bir gıda bankasında dağıtımı koordine ettim.",
                    "Mülteci ailelerin mahalleye uyumu için sohbet kulüpleri yürüttüm."],
    ),
    "job": dict(
        ad="İstihdam ve girişimcilik",
        beceri_en=["entrepreneurship", "business planning", "career counselling", "digital marketing",
                   "project management", "CV writing support", "start-up mentoring", "sales",
                   "budgeting", "social entrepreneurship"],
        beceri_tr=["girişimcilik", "iş planı hazırlama", "kariyer danışmanlığı", "dijital pazarlama",
                   "proje yönetimi", "CV yazımı desteği", "girişim mentorluğu", "satış",
                   "bütçeleme", "sosyal girişimcilik"],
        deneyim_en=["Helped unemployed young people prepare CVs and practise job interviews.",
                    "Co-founded a small student start-up and prepared its business plan and budget.",
                    "Ran digital marketing workshops for local small businesses."],
        deneyim_tr=["İşsiz gençlerin CV hazırlamasına ve mülakat provası yapmasına yardım ettim.",
                    "Küçük bir öğrenci girişimini kurucu ortak olarak kurdum, iş planını ve bütçesini hazırladım.",
                    "Yerel küçük işletmelere dijital pazarlama atölyeleri verdim."],
    ),
}

# Her CV'de olabilecek, alan bilgisi taşımayan "genel" beceriler (gerçek CV'lerdeki gürültü)
GENEL_EN = ["Microsoft Office", "teamwork", "communication skills", "time management", "English (B2)",
            "driving licence B", "social media", "problem solving", "Google Drive", "adaptability"]
GENEL_TR = ["Microsoft Office", "takım çalışması", "iletişim becerileri", "zaman yönetimi", "İngilizce (B2)",
            "B sınıfı ehliyet", "sosyal medya", "problem çözme", "Google Drive", "uyum sağlama"]

BOLUM_EN = ["Computer Engineering", "Biology", "Psychology", "Business Administration", "Sports Science",
            "Primary Education", "Fine Arts", "Nursing", "Environmental Engineering", "Sociology"]
BOLUM_TR = ["Bilgisayar Mühendisliği", "Biyoloji", "Psikoloji", "İşletme", "Spor Bilimleri",
            "Sınıf Öğretmenliği", "Güzel Sanatlar", "Hemşirelik", "Çevre Mühendisliği", "Sosyoloji"]

# "Kontrol" profili: hiçbir alana ait beceri yok -> sistem rastgele gibi davranmalı (lift ≈ 1)
KONTROL = "none"
