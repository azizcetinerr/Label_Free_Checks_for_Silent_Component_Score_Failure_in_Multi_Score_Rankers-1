"""Text templates for listings, CVs and motivation letters (2026-12-12; drafted with Claude, no sentence copied from
real listings).

Every template group has two separate wordings (A, B) for the template crossover. Organization, person and place
names are invented (city names are real but used only as location labels).
"""

# ------------------------------------------------------------------ Europass section headings
BASLIK = {
    "en": {"about": "About me", "work": "Work experience", "edu": "Education and training",
           "lang": "Language skills", "digital": "Digital skills", "skills": "Skills",
           "cert": "Certificates", "volun": "Volunteering", "proj": "Projects", "drive": "Driving licence",
           "hobby": "Hobbies and interests", "comm": "Communication and interpersonal skills",
           "org": "Organisational skills"},
    "tr": {"about": "Hakkımda", "work": "İş deneyimi", "edu": "Eğitim ve öğretim",
           "lang": "Dil becerileri", "digital": "Dijital beceriler", "skills": "Beceriler",
           "cert": "Sertifikalar", "volun": "Gönüllülük", "proj": "Projeler", "drive": "Sürücü belgesi",
           "hobby": "Hobiler ve ilgi alanları", "comm": "İletişim ve kişilerarası beceriler",
           "org": "Organizasyon becerileri"},
}
BOLUM_SIRASI = ["about", "work", "edu", "lang", "digital", "skills", "cert", "volun", "proj", "drive",
                "hobby", "comm", "org"]
# sections read by cv_parser.py (from the code, 2026-12-12)
AYRISTIRICININ_OKUDUGU = ("edu", "work", "skills", "cert")

# ------------------------------------------------------------------ places (location labels)
SEHIRLER = {
    "ES": ["Valencia", "Granada", "Bilbao"], "IT": ["Bologna", "Palermo", "Turin"], "RO": ["Cluj-Napoca", "Iasi"],
    "FR": ["Lyon", "Nantes", "Marseille"], "TR": ["Ankara", "İzmir", "Eskişehir"], "BG": ["Plovdiv", "Varna"],
    "PL": ["Kraków", "Gdańsk"], "PT": ["Porto", "Coimbra"], "DE": ["Leipzig", "Freiburg", "Hamburg"],
    "LT": ["Kaunas", "Vilnius"], "GR": ["Thessaloniki", "Patras"], "HR": ["Split", "Zagreb"],
    "CZ": ["Brno", "Olomouc"], "HU": ["Pécs", "Szeged"], "SI": ["Ljubljana", "Maribor"], "FI": ["Tampere"],
    "AT": ["Graz", "Linz"], "BE": ["Ghent", "Liège"], "NL": ["Utrecht"], "SE": ["Malmö"], "DK": ["Aarhus"],
    "EE": ["Tartu"], "LV": ["Riga"], "SK": ["Košice"], "IE": ["Galway"], "MK": ["Skopje"], "NO": ["Bergen"],
}
ULKE_AD = {"ES": "Spain", "IT": "Italy", "RO": "Romania", "FR": "France", "TR": "Türkiye", "BG": "Bulgaria",
           "PL": "Poland", "PT": "Portugal", "DE": "Germany", "LT": "Lithuania", "GR": "Greece", "HR": "Croatia",
           "CZ": "Czechia", "HU": "Hungary", "SI": "Slovenia", "FI": "Finland", "AT": "Austria", "BE": "Belgium",
           "NL": "Netherlands", "SE": "Sweden", "DK": "Denmark", "EE": "Estonia", "LV": "Latvia", "SK": "Slovakia",
           "IE": "Ireland", "MK": "North Macedonia", "NO": "Norway"}
# weights roughly like the country frequency of the real snapshot (first 10 countries heavy)
ULKE_AGIRLIK = {"IT": 83, "ES": 78, "RO": 73, "FR": 67, "TR": 65, "BG": 55, "PL": 51, "PT": 51, "DE": 50,
                "LT": 40, "GR": 30, "HR": 25, "CZ": 22, "HU": 22, "SI": 15, "FI": 12, "AT": 15, "BE": 14,
                "NL": 10, "SE": 8, "DK": 8, "EE": 10, "LV": 10, "SK": 10, "IE": 6, "MK": 8, "NO": 4}
ULKE_DILI = {"ES": "es", "IT": "it", "RO": "ro", "FR": "fr", "TR": "tr", "BG": "bg", "PL": "pl", "PT": "pt",
             "DE": "de", "LT": "lt", "GR": "el", "HR": "hr", "CZ": "cs", "HU": "hu", "SI": "sl", "FI": "fi",
             "AT": "de", "BE": "fr", "NL": "nl", "SE": "sv", "DK": "da", "EE": "et", "LV": "lv", "SK": "sk",
             "IE": "en", "MK": "mk", "NO": "no"}
DIL_AD_EN = {"en": "English", "es": "Spanish", "de": "German", "fr": "French", "it": "Italian", "tr": "Turkish",
             "pt": "Portuguese", "ro": "Romanian", "pl": "Polish", "bg": "Bulgarian", "el": "Greek",
             "lt": "Lithuanian", "hr": "Croatian", "cs": "Czech", "hu": "Hungarian", "sl": "Slovenian",
             "fi": "Finnish", "nl": "Dutch", "sv": "Swedish", "da": "Danish", "et": "Estonian", "lv": "Latvian",
             "sk": "Slovak", "mk": "Macedonian", "no": "Norwegian", "ar": "Arabic", "uk": "Ukrainian"}
DIL_AD_TR = {"en": "İngilizce", "es": "İspanyolca", "de": "Almanca", "fr": "Fransızca", "it": "İtalyanca",
             "tr": "Türkçe", "pt": "Portekizce", "ar": "Arapça", "uk": "Ukraynaca", "ro": "Rumence"}
AYLAR_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
            "November", "December"]
AYLAR_TR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım",
            "Aralık"]

# ------------------------------------------------------------------ uydurma kurumlar
KURUMLAR = ["Green Valley Association", "Open Doors Youth Network", "Blue River Foundation", "Sunflower Centre",
            "Northwind Volunteers", "Bridges Without Borders", "Little Steps Society", "Harbour Light NGO",
            "Oak and Pine Collective", "Common Ground Initiative", "Silver Age Club", "Wide Horizons Youth Club"]
KURUMLAR_TR = ["Yeşil Vadi Derneği", "Açık Kapılar Gençlik Ağı", "Mavi Irmak Vakfı", "Ayçiçeği Merkezi",
               "Köprüler Derneği", "Küçük Adımlar Topluluğu", "Ortak Zemin Girişimi", "Geniş Ufuklar Kulübü"]
UNIVERSITELER = ["Northfield University", "University of Eastbrook", "Westlake Technical University",
                 "Riverside College", "Hillcrest University"]
UNIVERSITELER_TR = ["Kuzeytepe Üniversitesi", "Doğukent Üniversitesi", "Batıgöl Teknik Üniversitesi",
                    "Ilıcaköy Üniversitesi"]

# topic -> field of study (EN, TR)
ALAN = {
    "natr": [("Environmental Engineering", "Çevre Mühendisliği"), ("Biology", "Biyoloji")],
    "edu": [("Primary School Teaching", "Sınıf Öğretmenliği"), ("English Language Teaching", "İngilizce Öğretmenliği")],
    "health": [("Nursing", "Hemşirelik"), ("Physiotherapy", "Fizyoterapi")],
    "cult": [("Fine Arts", "Güzel Sanatlar"), ("Communication Design", "İletişim Tasarımı")],
    "sprt": [("Sports Science", "Spor Bilimleri"), ("Physical Education", "Beden Eğitimi")],
    "socl": [("Social Work", "Sosyal Hizmet"), ("Sociology", "Sosyoloji")],
    "job": [("Business Administration", "İşletme"), ("Economics", "İktisat")],
    "citzn": [("Political Science", "Siyaset Bilimi"), ("Law", "Hukuk")],
    "migr": [("International Relations", "Uluslararası İlişkiler"), ("Translation Studies", "Mütercim Tercümanlık")],
    "discr": [("Psychology", "Psikoloji"), ("Gender Studies", "Kadın Çalışmaları")],
    "genel": [("Computer Engineering", "Bilgisayar Mühendisliği"), ("History", "Tarih")],
}
DERECE = {"lise": ("High school diploma", "Lise diploması"), "lisans_ogr": ("Bachelor's student", "Lisans öğrencisi"),
          "lisans": ("Bachelor's degree", "Lisans derecesi"), "yl": ("Master's degree", "Yüksek lisans derecesi")}
# degree used as the person label in the "About me" sentence of the CV
KISI_DERECE = {"lise": ("high school graduate", "lise mezunu"), "lisans_ogr": ("bachelor's student", "lisans öğrencisi"),
               "lisans": ("university graduate", "üniversite mezunu"), "yl": ("master's graduate", "yüksek lisans mezunu")}
IS_UNVAN = {"en": ["Volunteer", "Assistant", "Intern", "Coordinator", "Youth worker"],
            "tr": ["Gönüllü", "Asistan", "Stajyer", "Koordinatör", "Gençlik çalışanı"]}
DIJITAL = ["Microsoft Word", "Excel", "Google Drive", "Zoom", "Canva", "WordPress", "Python", "Photoshop",
           "Trello", "Instagram"]
HOBILER = {"en": ["reading novels", "cycling", "chess", "cooking", "travelling", "board games", "yoga"],
           "tr": ["roman okumak", "bisiklet", "satranç", "yemek yapmak", "seyahat", "kutu oyunları", "yoga"]}

# ------------------------------------------------------------------ CV templates (A/B)
CV = {
    "A": {
        "about_en": "I am a {yas}-year-old {derece_en} from {ulke}. I am especially interested in {konu_en} and I want to spend a year abroad helping others.",
        "about_tr": "{ulke_tr} yaşayan {yas} yaşında bir {derece_tr} olarak özellikle {konu_tr} ile ilgileniyorum ve bir yılımı yurt dışında başkalarına yardım ederek geçirmek istiyorum.",
        "comm_en": "I get along easily with people and I like working in multicultural groups.",
        "comm_tr": "İnsanlarla kolay anlaşırım ve çok kültürlü gruplarda çalışmayı severim.",
        "org_en": "I keep a weekly planner and I am used to meeting deadlines.",
        "org_tr": "Haftalık bir ajanda tutarım ve son tarihlere uymaya alışkınım.",
        "cert_en": "Certificate of attendance: {ad}",
        "cert_tr": "Katılım belgesi: {ad}",
    },
    "B": {
        "about_en": "Motivated {derece_en} ({yas}) based in {ulke}. My main field of interest is {konu_en}; I am looking for a volunteering placement where I can be useful and learn.",
        "about_tr": "{ulke_tr} yaşayan, {yas} yaşında, hevesli bir {derece_tr}. Asıl ilgi alanım {konu_tr}; işe yarayabileceğim ve öğrenebileceğim bir gönüllülük yeri arıyorum.",
        "comm_en": "Friendly, patient and a good listener; I enjoy meeting new people.",
        "comm_tr": "Güler yüzlü, sabırlı ve iyi bir dinleyiciyim; yeni insanlarla tanışmayı severim.",
        "org_en": "I plan my tasks carefully and can manage several activities at the same time.",
        "org_tr": "İşlerimi dikkatle planlarım ve aynı anda birkaç etkinliği yürütebilirim.",
        "cert_en": "Training course completed: {ad}",
        "cert_tr": "Tamamlanan eğitim: {ad}",
    },
}

# ------------------------------------------------------------------ motivation letter (A/B)
MEKTUP = {
    "A": {
        "yuksek": "I want to join a project on {konu_en}. {ornek} I would bring my experience in {b1} and {b2}, and I want to learn how organisations in other countries work in this field.",
        "orta": "I am curious about {konu_en} and I would like to discover this area during my volunteering. I have not worked in it yet, but I learn quickly.",
        "ilgisiz": "My dream is to work with {konu_en}. I believe this experience would help me grow in that direction.",
        "genel": "I am a motivated and hardworking person. I want to discover new cultures, improve my languages and become more independent. I am open to any project.",
    },
    "B": {
        "yuksek": "Volunteering in {konu_en} is what I am looking for. {ornek} I can contribute with {b1} and {b2} and I hope to develop these skills further abroad.",
        "orta": "{konu_en} has always attracted me, although my background is in a different area. I would be happy to learn it from the team.",
        "ilgisiz": "I would like to focus on {konu_en}, which is the area I care about most.",
        "genel": "I am open-minded, reliable and eager to learn. Living abroad and meeting people from all over Europe is my main motivation.",
    },
}

# ------------------------------------------------------------------ listing templates
# A and B wordings for each language; four styles per wording: madde, duzyazi, kisa, uzun.
ILAN = {
    "en": {
        "A": {
            "baslik": "{konu_cap} volunteering in {sehir}",
            "giris": "{kurum} is a small non-profit in {sehir} working on {konu}. We host international volunteers for projects with local young people.",
            "gorev": ["Main task: {b}.", "Area of work: {b}.", "Your role includes: {b}."],
            "gorev_duz": "Volunteers will mainly be involved in {liste}.",
            "tercih": "It is an advantage if you have some experience with {liste}.",
            "dil": "You should speak {dil} at least at {duzey} level.",
            "yas": "The project is open to young people aged {alt} to {ust}.",
            "yas_alt": "Applicants must be at least {alt} years old.",
            "ehliyet": "A driving licence (category B) is required.",
            "pratik": "The placement starts in {baslangic} and lasts {sure} months. Deadline for applications: {son}.",
            "erisim": "The project is open to participants with fewer opportunities; our building is wheelchair accessible.",
            "doldurma": ["Accommodation is provided in a shared flat close to the office, and volunteers receive pocket money and food allowance according to programme rules.",
                         "Insurance and travel costs are covered by the programme. Volunteers will take part in on-arrival training and a mid-term evaluation.",
                         "Our organisation was founded by a group of teachers and parents and today runs activities in three neighbourhoods."],
            "bolum": ["About the project", "Your tasks", "What we are looking for", "Practical details"],
        },
        "B": {
            "baslik": "Join our {konu} project in {sehir}",
            "giris": "We are {kurum}, an association based in {sehir}. Our activities focus on {konu} and we have been welcoming volunteers from abroad for several years.",
            "gorev": ["You will be involved in: {b}.", "Activity: {b}.", "Responsibility: {b}."],
            "gorev_duz": "The volunteer's role covers {liste}.",
            "tercih": "Previous experience in {liste} would be welcome but is not essential.",
            "dil": "A {duzey} level of {dil} is needed to communicate with the team.",
            "yas": "Candidates should be between {alt} and {ust} years old.",
            "yas_alt": "Minimum age: {alt}.",
            "ehliyet": "Volunteers will need to drive the association's van, so a valid driving licence is necessary.",
            "pratik": "Start date: {baslangic}. Duration: {sure} months. Please apply by {son}.",
            "erisim": "We welcome volunteers with disabilities and adapt the tasks when needed.",
            "doldurma": ["The volunteer will live together with other international volunteers and share household duties.",
                         "Language lessons are offered during the first months, and a mentor will meet the volunteer every week.",
                         "The town is well connected by train and offers many cultural events during the year."],
            "bolum": ["Who we are", "What you will do", "Profile", "Conditions"],
        },
    },
    "fr": {
        "A": {"baslik": "Volontariat {konu} à {sehir}", "giris": "{kurum} est une association de {sehir} qui travaille dans le domaine {konu}.",
              "gorev": ["Soutenir l'équipe : {b}.", "Participer à : {b}."], "gorev_duz": "Le volontaire participera à : {liste}.",
              "tercih": "Une expérience en {liste} est un atout.", "dil": "Niveau {duzey} en {dil} requis.",
              "yas": "Projet ouvert aux jeunes de {alt} à {ust} ans.", "yas_alt": "Âge minimum : {alt} ans.",
              "ehliyet": "Permis de conduire obligatoire.", "pratik": "Début : {baslangic}. Durée : {sure} mois. Date limite : {son}.",
              "erisim": "Le projet est accessible aux personnes en situation de handicap.",
              "doldurma": ["Le logement est partagé avec d'autres volontaires."], "bolum": ["Le projet", "Missions", "Profil", "Infos pratiques"]},
        "B": {"baslik": "Rejoignez notre projet {konu} à {sehir}", "giris": "Nous sommes {kurum}, basée à {sehir}.",
              "gorev": ["Aider dans : {b}.", "Contribuer à : {b}."], "gorev_duz": "Les missions comprennent : {liste}.",
              "tercih": "Expérience souhaitée : {liste}.", "dil": "{dil} niveau {duzey} nécessaire.",
              "yas": "Âge : entre {alt} et {ust} ans.", "yas_alt": "{alt} ans minimum.",
              "ehliyet": "Le permis B est nécessaire.", "pratik": "Départ en {baslangic}, pour {sure} mois. Candidature avant le {son}.",
              "erisim": "Nous accueillons les volontaires avec moins d'opportunités.",
              "doldurma": ["Des cours de langue sont proposés."], "bolum": ["Qui sommes-nous", "Activités", "Profil", "Conditions"]},
    },
    "es": {
        "A": {"baslik": "Voluntariado de {konu} en {sehir}", "giris": "{kurum} es una asociación de {sehir} que trabaja en el ámbito de {konu}.",
              "gorev": ["Apoyar al equipo en: {b}.", "Participar en: {b}."], "gorev_duz": "El voluntario participará en: {liste}.",
              "tercih": "Se valorará experiencia en {liste}.", "dil": "Se requiere {dil} nivel {duzey}.",
              "yas": "Abierto a jóvenes de {alt} a {ust} años.", "yas_alt": "Edad mínima: {alt} años.",
              "ehliyet": "Es necesario carné de conducir.", "pratik": "Inicio: {baslangic}. Duración: {sure} meses. Plazo: {son}.",
              "erisim": "El proyecto es accesible para personas con discapacidad.",
              "doldurma": ["El alojamiento es compartido con otros voluntarios."], "bolum": ["El proyecto", "Tareas", "Perfil", "Información práctica"]},
        "B": {"baslik": "Únete a nuestro proyecto de {konu} en {sehir}", "giris": "Somos {kurum}, con sede en {sehir}.",
              "gorev": ["Colaborar en: {b}.", "Ayudar en: {b}."], "gorev_duz": "Las tareas incluyen: {liste}.",
              "tercih": "Experiencia deseable: {liste}.", "dil": "Nivel {duzey} de {dil}.",
              "yas": "Edad: entre {alt} y {ust} años.", "yas_alt": "Mínimo {alt} años.",
              "ehliyet": "Carné B obligatorio.", "pratik": "Empieza en {baslangic}, {sure} meses. Solicitudes hasta el {son}.",
              "erisim": "Damos la bienvenida a voluntarios con menos oportunidades.",
              "doldurma": ["Se ofrecen clases de idioma."], "bolum": ["Quiénes somos", "Actividades", "Perfil", "Condiciones"]},
    },
    "de": {
        "A": {"baslik": "Freiwilligendienst {konu} in {sehir}", "giris": "{kurum} ist ein Verein in {sehir}, der im Bereich {konu} arbeitet.",
              "gorev": ["Unterstützung des Teams: {b}.", "Mitarbeit bei: {b}."], "gorev_duz": "Die Freiwilligen arbeiten mit bei: {liste}.",
              "tercih": "Erfahrung in {liste} ist von Vorteil.", "dil": "{dil} mindestens auf Niveau {duzey}.",
              "yas": "Offen für junge Menschen von {alt} bis {ust} Jahren.", "yas_alt": "Mindestalter: {alt} Jahre.",
              "ehliyet": "Führerschein erforderlich.", "pratik": "Beginn: {baslangic}. Dauer: {sure} Monate. Bewerbungsschluss: {son}.",
              "erisim": "Das Projekt ist barrierefrei.",
              "doldurma": ["Die Unterkunft wird mit anderen Freiwilligen geteilt."], "bolum": ["Das Projekt", "Aufgaben", "Profil", "Praktisches"]},
        "B": {"baslik": "Mach mit bei unserem Projekt {konu} in {sehir}", "giris": "Wir sind {kurum} aus {sehir}.",
              "gorev": ["Hilfe bei: {b}.", "Beteiligung an: {b}."], "gorev_duz": "Zu den Aufgaben gehören: {liste}.",
              "tercih": "Wünschenswert: Erfahrung in {liste}.", "dil": "{dil} Niveau {duzey}.",
              "yas": "Alter: zwischen {alt} und {ust} Jahren.", "yas_alt": "Ab {alt} Jahren.",
              "ehliyet": "Führerschein Klasse B nötig.", "pratik": "Start: {baslangic}, {sure} Monate. Bewerbung bis {son}.",
              "erisim": "Freiwillige mit weniger Möglichkeiten sind willkommen.",
              "doldurma": ["Sprachkurse werden angeboten."], "bolum": ["Wer wir sind", "Tätigkeiten", "Profil", "Bedingungen"]},
    },
}
KONU_AD = {  # topic name in the listing text
    "en": {"natr": "environment and nature", "edu": "education", "health": "health and wellbeing", "cult": "culture and arts",
           "sprt": "sport", "socl": "social inclusion", "job": "employment and entrepreneurship",
           "citzn": "active citizenship", "migr": "support for migrants and refugees", "discr": "equality and non-discrimination"},
    "fr": {"natr": "environnement", "edu": "éducation", "health": "santé", "cult": "culture", "sprt": "sport",
           "socl": "inclusion sociale", "job": "emploi", "citzn": "citoyenneté", "migr": "migrants", "discr": "égalité"},
    "es": {"natr": "medio ambiente", "edu": "educación", "health": "salud", "cult": "cultura", "sprt": "deporte",
           "socl": "inclusión social", "job": "empleo", "citzn": "ciudadanía", "migr": "migrantes", "discr": "igualdad"},
    "de": {"natr": "Umwelt", "edu": "Bildung", "health": "Gesundheit", "cult": "Kultur", "sprt": "Sport",
           "socl": "soziale Inklusion", "job": "Beschäftigung", "citzn": "Bürgerschaft", "migr": "Migration", "discr": "Gleichstellung"},
}
DIL_AD_YEREL = {"fr": {"en": "anglais", "fr": "français", "es": "espagnol", "de": "allemand", "it": "italien"},
                "es": {"en": "inglés", "es": "español", "fr": "francés", "de": "alemán", "it": "italiano"},
                "de": {"en": "Englisch", "de": "Deutsch", "fr": "Französisch", "es": "Spanisch", "it": "Italienisch"}}
