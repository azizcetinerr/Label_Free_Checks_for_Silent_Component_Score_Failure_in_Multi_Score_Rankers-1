"""Hand-written surface forms per skill (2026-12-12; drafted with Claude, nothing copied from listing texts).

Key: the ESCO preferred English label (esco_alt_kume.jsonl). For each concept:
    tr      Turkish explicit label (ESCO has no Turkish; translated by hand)
    en_A, en_B, tr_A, tr_B
            an experience sentence that implies the skill WITHOUT NAMING it (implicit skill). A and B are two
            separate wordings (template crossover: the same experiment runs separately with the A and the B sentences).
The ground truth of an implicit sentence is "the person has this skill"; no sentence was selected with a model.
"""

B = {
    # ------------------------------------------------------------------ natr
    "promote environmental awareness": dict(
        tr="çevre bilincini geliştirme",
        en_A="I ran stands at the weekly market explaining to shoppers why plastic bags harm rivers.",
        en_B="At my university club I gave short talks to first-year students about cutting their carbon footprint.",
        tr_A="Haftalık pazarda stant açıp alışveriş yapanlara plastik poşetlerin derelere verdiği zararı anlattım.",
        tr_B="Üniversitedeki kulübümüzde birinci sınıflara karbon ayak izlerini nasıl azaltacaklarını anlatan kısa konuşmalar yaptım."),
    "develop recycling programs": dict(
        tr="geri dönüşüm programı geliştirme",
        en_A="I set up a system of separate bins and collection days for paper, glass and batteries in our dormitory.",
        en_B="I designed the plan our neighbourhood association uses to collect used cooking oil and old electronics.",
        tr_A="Yurdumuzda kâğıt, cam ve pil için ayrı kutular ve toplama günleri olan bir düzen kurdum.",
        tr_B="Mahalle derneğimizin atık yağ ve eski elektronik eşya toplamak için kullandığı planı ben hazırladım."),
    "plant trees": dict(
        tr="ağaç dikme",
        en_A="Every spring I join the forestry service on the hills above our town to put saplings into the ground.",
        en_B="With a group of friends I planted about two hundred young oaks along a burnt slope.",
        tr_A="Her bahar orman işletmesiyle birlikte kasabamızın üstündeki tepelerde fidan dikiyorum.",
        tr_B="Bir grup arkadaşımla yanmış bir yamaca yaklaşık iki yüz meşe fidanı diktik."),
    "use gardening equipment": dict(
        tr="bahçe aletleri kullanma",
        en_A="I look after my grandparents' orchard, handling the hedge trimmer, the rotavator and the pruning shears.",
        en_B="In the community garden I am the one who maintains and operates the mower and the irrigation pump.",
        tr_A="Dedemlerin meyve bahçesine bakıyorum; çit budama makinesini, çapa makinesini ve budama makasını ben kullanıyorum.",
        tr_B="Mahalle bostanında çim biçme makinesini ve sulama pompasını kullanan ve bakımını yapan benim."),
    "protect biodiversity": dict(
        tr="biyoçeşitliliği koruma",
        en_A="I helped build nesting boxes and remove invasive plants so that native birds and insects could return to a wetland.",
        en_B="During a summer camp I counted pollinator species and helped restore a meadow for wild bees.",
        tr_A="Bir sulak alana yerli kuş ve böceklerin dönebilmesi için yuva kutuları yaptım ve istilacı bitkileri temizledim.",
        tr_B="Bir yaz kampında tozlayıcı türleri saydım ve yaban arıları için bir çayırın yeniden düzenlenmesine yardım ettim."),
    "waste management": dict(
        tr="atık yönetimi",
        en_A="At a music festival I organised the sorting points and made sure the rubbish left the site in separated loads.",
        en_B="I worked in the municipal depot keeping track of how much household rubbish was collected, composted and landfilled.",
        tr_A="Bir müzik festivalinde ayrıştırma noktalarını düzenledim ve çöplerin alandan ayrılmış olarak çıkmasını sağladım.",
        tr_B="Belediye deposunda toplanan, kompostlanan ve depolanan evsel çöp miktarlarını takip ettim."),
    "monitor wildlife": dict(
        tr="yaban hayatını izleme",
        en_A="Twice a month I walked fixed routes at dawn recording the birds and deer I saw for a national park survey.",
        en_B="I installed camera traps in the forest and logged which animals passed by each week.",
        tr_A="Bir milli park sayımı için ayda iki kez şafakta sabit rotalarda yürüyüp gördüğüm kuşları ve geyikleri kaydettim.",
        tr_B="Ormana fotokapan kurdum ve her hafta önünden hangi hayvanların geçtiğini not ettim."),
    "maintain trails": dict(
        tr="patika bakımı",
        en_A="I cleared fallen branches, fixed signposts and rebuilt drainage steps on mountain footpaths.",
        en_B="Each weekend in autumn I helped keep the walking routes of the nature reserve safe and passable.",
        tr_A="Dağ yürüyüş yollarında devrilmiş dalları temizledim, tabelaları onardım ve su tahliye basamaklarını yeniden yaptım.",
        tr_B="Sonbaharda her hafta sonu tabiat parkındaki yürüyüş yollarının güvenli ve geçilebilir kalmasına yardım ettim."),
    # ------------------------------------------------------------------ edu
    "teach languages": dict(
        tr="dil öğretme",
        en_A="I gave English conversation classes to adults in the evenings at the public library.",
        en_B="For two years I helped Spanish exchange students learn everyday Turkish phrases and grammar.",
        tr_A="Halk kütüphanesinde akşamları yetişkinlere İngilizce konuşma dersleri verdim.",
        tr_B="İki yıl boyunca İspanyol değişim öğrencilerinin günlük Türkçe kalıpları ve dilbilgisini öğrenmesine yardım ettim."),
    "supervise children": dict(
        tr="çocukların gözetimi",
        en_A="For three summers I was responsible for a group of twenty eight-year-olds at a day camp.",
        en_B="On Saturdays I look after the kids at a play centre while their parents attend courses.",
        tr_A="Üç yaz boyunca bir gündüz kampında yirmi kişilik sekiz yaş grubundan ben sorumluydum.",
        tr_B="Cumartesileri ebeveynler kurstayken bir oyun merkezinde çocuklara göz kulak oluyorum."),
    "prepare lesson content": dict(
        tr="ders içeriği hazırlama",
        en_A="I wrote worksheets, quizzes and slides for a weekly science class at a village school.",
        en_B="Before each session I put together the exercises and reading material for the group I was teaching.",
        tr_A="Bir köy okulundaki haftalık fen dersi için çalışma kâğıtları, kısa sınavlar ve sunumlar hazırladım.",
        tr_B="Her oturumdan önce ders verdiğim grubun alıştırmalarını ve okuma materyallerini derledim."),
    "instruct others": dict(
        tr="başkalarına eğitim verme",
        en_A="I trained new members of our student union on how to use the booking system and run meetings.",
        en_B="I showed younger volunteers step by step how to handle the tasks I had been doing for a year.",
        tr_A="Öğrenci birliğimizin yeni üyelerine rezervasyon sistemini kullanmayı ve toplantı yönetmeyi öğrettim.",
        tr_B="Bir yıldır yaptığım işleri genç gönüllülere adım adım nasıl yapacaklarını gösterdim."),
    "community education": dict(
        tr="toplum eğitimi",
        en_A="I organised free evening courses on budgeting and digital banking for residents of my neighbourhood.",
        en_B="In the village cultural house I helped run learning sessions for women who had left school early.",
        tr_A="Mahallemizdeki sakinler için bütçe yapma ve dijital bankacılık üzerine ücretsiz akşam kursları düzenledim.",
        tr_B="Köyün kültür evinde okulu erken bırakmış kadınlar için öğrenme oturumları yürütülmesine yardım ettim."),
    "plan workshop activity": dict(
        tr="atölye etkinliği planlama",
        en_A="I scheduled the rooms, materials and timetable for a two-day crafts programme for teenagers.",
        en_B="I drew up the running order and the list of supplies for a series of hands-on sessions at our youth centre.",
        tr_A="Gençler için iki günlük bir el sanatları programının salonlarını, malzemelerini ve zaman çizelgesini ben ayarladım.",
        tr_B="Gençlik merkezimizdeki uygulamalı oturum dizisinin akışını ve malzeme listesini çıkardım."),
    "assist children with homework": dict(
        tr="çocuklara ödevlerinde yardım etme",
        en_A="Three afternoons a week I sat with primary school pupils at a community centre and went through their maths exercises.",
        en_B="I helped my neighbour's kids with their reading and spelling assignments after school.",
        tr_A="Haftada üç öğleden sonra bir toplum merkezinde ilkokul öğrencileriyle oturup matematik alıştırmalarını birlikte yaptık.",
        tr_B="Okuldan sonra komşumun çocuklarına okuma ve yazım ödevlerinde yardım ettim."),
    "adapt teaching to student's capabilities": dict(
        tr="öğretimi öğrencinin düzeyine göre uyarlama",
        en_A="When one of my pupils struggled, I switched to pictures and shorter steps until she could follow.",
        en_B="I prepared easier and harder versions of each exercise so that every child in the mixed group could progress.",
        tr_A="Öğrencilerimden biri zorlandığında o takip edebilene kadar resimlere ve daha kısa adımlara geçtim.",
        tr_B="Karma gruptaki her çocuk ilerleyebilsin diye her alıştırmanın kolay ve zor iki sürümünü hazırladım."),
    # ------------------------------------------------------------------ health
    "first aid": dict(
        tr="ilk yardım",
        en_A="When a runner collapsed at our charity race I kept him in the recovery position and dressed his wound until the ambulance came.",
        en_B="I hold a Red Cross certificate and was the person called whenever someone got hurt at our summer camp.",
        tr_A="Yardım koşumuzda bir koşucu yere yığıldığında ambulans gelene kadar onu koma pozisyonunda tuttum ve yarasını sardım.",
        tr_B="Kızılay sertifikam var ve yaz kampımızda biri yaralandığında çağrılan kişi bendim."),
    "tend to elderly people": dict(
        tr="yaşlılara bakım",
        en_A="I visited residents of a nursing home every week, helping them eat, walk and take their medicines on time.",
        en_B="For two years I looked after my grandmother at home after her stroke.",
        tr_A="Her hafta bir huzurevinin sakinlerini ziyaret edip yemek yemelerine, yürümelerine ve ilaçlarını zamanında almalarına yardım ettim.",
        tr_B="Babaannem felç geçirdikten sonra iki yıl boyunca evde ona ben baktım."),
    "disability care": dict(
        tr="engelli bakımı",
        en_A="I accompanied a young man who uses a wheelchair to university, helping with transfers and daily routines.",
        en_B="At a day centre I assisted adults with intellectual impairments during meals and activities.",
        tr_A="Tekerlekli sandalye kullanan genç bir adama üniversitede eşlik ettim; transferlerde ve günlük işlerinde yardım ettim.",
        tr_B="Bir gündüz merkezinde zihinsel yetersizliği olan yetişkinlere yemeklerde ve etkinliklerde destek oldum."),
    "manage health promotion activities": dict(
        tr="sağlığı geliştirme etkinliklerini yönetme",
        en_A="I coordinated a month of free blood-pressure checks, healthy-cooking demos and walking groups in our district.",
        en_B="I led the team that planned and ran the anti-smoking week at our faculty.",
        tr_A="İlçemizde bir ay boyunca ücretsiz tansiyon ölçümü, sağlıklı yemek gösterileri ve yürüyüş gruplarını koordine ettim.",
        tr_B="Fakültemizde sigarayı bırakma haftasını planlayan ve yürüten ekibe liderlik ettim."),
    "assist patients with rehabilitation": dict(
        tr="hastalara rehabilitasyonda yardım",
        en_A="At a physiotherapy clinic I helped patients recovering from knee surgery do their exercises correctly.",
        en_B="I supported stroke survivors as they practised walking and grasping objects again.",
        tr_A="Bir fizik tedavi kliniğinde diz ameliyatı sonrası iyileşen hastaların egzersizlerini doğru yapmalarına yardım ettim.",
        tr_B="İnme geçirmiş kişilere yeniden yürümeyi ve nesneleri kavramayı çalışırken destek oldum."),
    "promote mental health": dict(
        tr="ruh sağlığını destekleme",
        en_A="I ran a peer listening space for students during exam periods and pointed them to counselling when needed.",
        en_B="I organised talks and relaxation sessions about stress and loneliness for young people in my town.",
        tr_A="Sınav dönemlerinde öğrenciler için akran dinleme alanı yürüttüm ve gerektiğinde onları danışmanlığa yönlendirdim.",
        tr_B="Kasabamdaki gençler için stres ve yalnızlık üzerine söyleşiler ve gevşeme oturumları düzenledim."),
    "maintain personal hygiene standards": dict(
        tr="kişisel hijyen kurallarına uyma",
        en_A="Working in the soup kitchen I always wore gloves and a hairnet and washed my hands between every task.",
        en_B="In the hospital canteen I followed strict hand-washing and clean-uniform rules every shift.",
        tr_A="Aşevinde çalışırken her zaman eldiven ve bone taktım, her işin arasında ellerimi yıkadım.",
        tr_B="Hastane yemekhanesinde her vardiyada sıkı el yıkama ve temiz üniforma kurallarına uydum."),
    "first response": dict(
        tr="ilk müdahale",
        en_A="As a volunteer with the local ambulance team I was often first on the scene and performed CPR twice.",
        en_B="During the earthquake drill I was assigned to reach injured people first and stabilise them.",
        tr_A="Yerel ambulans ekibinde gönüllüyken olay yerine çoğu zaman ilk ben ulaştım ve iki kez kalp masajı yaptım.",
        tr_B="Deprem tatbikatında yaralılara ilk ulaşıp durumlarını stabilize etmekle görevlendirildim."),
    # ------------------------------------------------------------------ cult
    "organise cultural events": dict(
        tr="kültürel etkinlik düzenleme",
        en_A="I organised a three-day street festival with local bands, a folk dance show and a craft market.",
        en_B="I booked the artists, found the venue and handled the posters for our town's film nights.",
        tr_A="Yerel grupların, halk dansı gösterisinin ve el sanatları pazarının olduğu üç günlük bir sokak festivali düzenledim.",
        tr_B="Kasabamızın film gecelerinde sanatçıları ayarladım, mekânı buldum ve afişleri ben hazırladım."),
    "photography": dict(
        tr="fotoğrafçılık",
        en_A="I documented our association's events with my camera and my pictures were used in the annual report.",
        en_B="I shoot portraits and street scenes with a manual lens and edit the light and colours myself.",
        tr_A="Derneğimizin etkinliklerini fotoğraf makinemle belgeledim; çektiğim kareler yıllık raporda kullanıldı.",
        tr_B="Manuel bir objektifle portre ve sokak kareleri çekiyor, ışığını ve renklerini kendim düzenliyorum."),
    "play musical instruments": dict(
        tr="müzik aleti çalma",
        en_A="I have played the guitar and the violin for ten years and perform with a small folk band.",
        en_B="I play the piano at the community choir's rehearsals and concerts.",
        tr_A="On yıldır gitar ve keman çalıyorum ve küçük bir halk müziği grubuyla sahneye çıkıyorum.",
        tr_B="Mahalle korosunun provalarında ve konserlerinde piyano çalıyorum."),
    "theatre techniques": dict(
        tr="tiyatro teknikleri",
        en_A="I acted in and helped direct three plays with our university drama club, working on voice and stage movement.",
        en_B="I use improvisation and role-play games to help shy teenagers express themselves on stage.",
        tr_A="Üniversitenin drama kulübüyle üç oyunda oynadım ve yönetime yardım ettim; ses ve sahne hareketi üzerinde çalıştım.",
        tr_B="Çekingen gençlerin sahnede kendilerini ifade etmeleri için doğaçlama ve canlandırma oyunları kullanıyorum."),
    "edit digital moving images": dict(
        tr="video düzenleme",
        en_A="I cut and colour-corrected the short films our youth group made, adding subtitles and music.",
        en_B="I put together the promotional clips for our NGO's social channels from raw footage.",
        tr_A="Gençlik grubumuzun çektiği kısa filmleri kesip renk düzeltmesi yaptım, altyazı ve müzik ekledim.",
        tr_B="Derneğimizin sosyal kanalları için tanıtım kliplerini ham görüntülerden ben hazırladım."),
    "social media management": dict(
        tr="sosyal medya yönetimi",
        en_A="I ran our club's Instagram and Facebook pages, planning posts and growing the audience to four thousand followers.",
        en_B="I wrote the weekly content calendar and replied to messages on our organisation's online channels.",
        tr_A="Kulübümüzün Instagram ve Facebook sayfalarını yönettim; paylaşımları planlayıp takipçi sayısını dört bine çıkardım.",
        tr_B="Kurumumuzun çevrim içi kanalları için haftalık içerik takvimini yazdım ve mesajları yanıtladım."),
    "graphic design": dict(
        tr="grafik tasarım",
        en_A="I designed the logos, flyers and banners for every campaign of our student association.",
        en_B="I create posters and infographics in Illustrator and Canva for local non-profits.",
        tr_A="Öğrenci derneğimizin her kampanyası için logo, el ilanı ve afişleri ben tasarladım.",
        tr_B="Yerel sivil toplum kuruluşları için Illustrator ve Canva'da afiş ve bilgi grafikleri hazırlıyorum."),
    "liaise with cultural partners": dict(
        tr="kültürel paydaşlarla iş birliği",
        en_A="I was the contact person between our festival, the city museum and two foreign cultural institutes.",
        en_B="I negotiated joint programmes with the local theatre and the library for our exhibition.",
        tr_A="Festivalimiz ile şehir müzesi ve iki yabancı kültür enstitüsü arasındaki iletişim kişisi bendim.",
        tr_B="Sergimiz için yerel tiyatro ve kütüphaneyle ortak programlar üzerine görüşmeleri ben yürüttüm."),
    # ------------------------------------------------------------------ sprt
    "coach during a sports competition": dict(
        tr="müsabaka sırasında antrenörlük",
        en_A="I stood on the sideline giving tactical instructions to our under-14 basketball team during league matches.",
        en_B="At regional tournaments I made the substitutions and talked the volleyball players through each set.",
        tr_A="Lig maçlarında yan çizgide durup 14 yaş altı basketbol takımımıza taktik talimatlar verdim.",
        tr_B="Bölge turnuvalarında oyuncu değişikliklerini ben yaptım ve voleybolculara her sette yol gösterdim."),
    "manage sports events": dict(
        tr="spor etkinliği yönetme",
        en_A="I organised a city fun run for 600 participants, from permits and route marking to medals.",
        en_B="I coordinated the schedule, referees and volunteers for our university's spring football tournament.",
        tr_A="İzinlerden parkur işaretlemeye ve madalyalara kadar 600 katılımcılı bir şehir koşusu organize ettim.",
        tr_B="Üniversitemizin bahar futbol turnuvasının programını, hakemlerini ve gönüllülerini koordine ettim."),
    "outdoor activities": dict(
        tr="açık hava etkinlikleri",
        en_A="I spend most weekends canoeing, climbing and camping with a nature club.",
        en_B="I led orienteering games and night walks in the forest for scout groups.",
        tr_A="Hafta sonlarımın çoğunu bir doğa kulübüyle kano, tırmanış ve kampla geçiriyorum.",
        tr_B="İzci grupları için ormanda yön bulma oyunları ve gece yürüyüşleri yönettim."),
    "safely instruct about fitness": dict(
        tr="güvenli fitness eğitimi verme",
        en_A="I hold a gym instructor licence and show newcomers how to lift and stretch without injuring themselves.",
        en_B="I led outdoor workout sessions for older adults, adjusting each exercise to avoid strain.",
        tr_A="Spor eğitmeni belgem var; yeni gelenlere sakatlanmadan nasıl ağırlık kaldırıp esneyeceklerini gösteriyorum.",
        tr_B="Yaşlı yetişkinler için açık havada egzersiz oturumları yönettim ve her hareketi zorlanmayı önleyecek şekilde ayarladım."),
    "give swimming lessons": dict(
        tr="yüzme dersi verme",
        en_A="Every summer I teach children aged five to ten to float, breathe and swim their first lengths.",
        en_B="I worked at the municipal pool helping adults who were afraid of water learn to swim.",
        tr_A="Her yaz beş ile on yaş arası çocuklara suda durmayı, nefes almayı ve ilk kulaçlarını öğretiyorum.",
        tr_B="Belediye havuzunda sudan korkan yetişkinlerin yüzmeyi öğrenmesine yardım ettim."),
    "facilitate physical activity in the community": dict(
        tr="toplumda fiziksel etkinliği destekleme",
        en_A="I started free morning exercise sessions in the park that neighbours of all ages now attend.",
        en_B="I organised weekly walking football for unemployed men in our district to get them moving.",
        tr_A="Parkta her yaştan komşunun katıldığı ücretsiz sabah egzersizlerini ben başlattım.",
        tr_B="İlçemizdeki işsiz erkekleri harekete geçirmek için haftalık yürüyerek futbol buluşmaları düzenledim."),
    "interpret sport games rules": dict(
        tr="spor oyun kurallarını yorumlama",
        en_A="I officiate youth handball matches and decide on fouls and penalties.",
        en_B="I was the match official at our school's table tennis league, settling disputes about the rules.",
        tr_A="Gençler hentbol maçlarında hakemlik yapıyor, faul ve cezalara karar veriyorum.",
        tr_B="Okulumuzun masa tenisi liginde maç görevlisiydim; kurallarla ilgili anlaşmazlıkları ben çözdüm."),
    "lead hiking trips": dict(
        tr="doğa yürüyüşü rehberliği",
        en_A="I guided groups of fifteen walkers on two-day mountain routes, planning stops and checking the weather.",
        en_B="I took visiting volunteers on day treks through the canyon and made sure everyone got back safely.",
        tr_A="On beş kişilik grupları iki günlük dağ rotalarında götürdüm; molaları planladım ve havayı takip ettim.",
        tr_B="Misafir gönüllüleri kanyonda günübirlik yürüyüşlere çıkardım ve herkesin güvenle dönmesini sağladım."),
    # ------------------------------------------------------------------ socl
    "social mediation": dict(
        tr="sosyal arabuluculuk",
        en_A="I helped two families in our building reach an agreement after months of quarrelling over noise.",
        en_B="In the youth centre I sat down with groups who had fought and helped them find a way to share the space.",
        tr_A="Apartmanımızda aylardır gürültü yüzünden kavgalı olan iki ailenin uzlaşmasına yardım ettim.",
        tr_B="Gençlik merkezinde kavga etmiş gruplarla oturup mekânı paylaşmanın bir yolunu bulmalarına yardım ettim."),
    "provide community development services": dict(
        tr="toplum kalkınması hizmetleri sunma",
        en_A="I worked with residents of a poor neighbourhood to turn an empty lot into a playground and meeting place.",
        en_B="I helped a village association apply for funding and plan improvements to its water supply.",
        tr_A="Yoksul bir mahallenin sakinleriyle birlikte boş bir arsayı oyun alanı ve buluşma yerine dönüştürdük.",
        tr_B="Bir köy derneğinin hibe başvurusu yapmasına ve su şebekesindeki iyileştirmeleri planlamasına yardım ettim."),
    "protect vulnerable social service users": dict(
        tr="kırılgan hizmet kullanıcılarını koruma",
        en_A="At the shelter I noticed signs of abuse in a resident and reported them to the case manager the same day.",
        en_B="I made sure the elderly people we visited were not being exploited by strangers asking for money.",
        tr_A="Sığınma evinde bir kişide istismar belirtileri fark ettim ve aynı gün vaka yöneticisine bildirdim.",
        tr_B="Ziyaret ettiğimiz yaşlıların para isteyen yabancılar tarafından sömürülmemesini sağladım."),
    "promote youth work in the local community": dict(
        tr="yerel toplumda gençlik çalışmasını tanıtma",
        en_A="I convinced the town council to open a youth club and recruited the first forty members.",
        en_B="I visited schools and parents' meetings to tell families about the free activities offered for teenagers.",
        tr_A="Belediye meclisini bir gençlik kulübü açmaya ikna ettim ve ilk kırk üyeyi ben buldum.",
        tr_B="Okulları ve veli toplantılarını gezip ailelere gençlere sunulan ücretsiz etkinlikleri anlattım."),
    "conflict management": dict(
        tr="çatışma yönetimi",
        en_A="When two members of our volunteer team stopped speaking to each other, I brought them together and we agreed new roles.",
        en_B="As class representative I calmed several heated disagreements between students and lecturers.",
        tr_A="Gönüllü ekibimizden iki kişi birbiriyle konuşmaz olunca onları bir araya getirdim ve yeni görev dağılımında anlaştık.",
        tr_B="Sınıf temsilcisi olarak öğrencilerle hocalar arasındaki birkaç gergin anlaşmazlığı yatıştırdım."),
    "assist the homeless": dict(
        tr="evsizlere yardım",
        en_A="On winter nights I went out with the street team handing out sleeping bags and hot soup to people sleeping rough.",
        en_B="At a night shelter I helped guests find a bed, a shower and the next day's appointments.",
        tr_A="Kış gecelerinde sokak ekibiyle çıkıp sokakta yatanlara uyku tulumu ve sıcak çorba dağıttım.",
        tr_B="Bir gece barınağında misafirlerin yatak, duş ve ertesi günkü randevularını bulmalarına yardım ettim."),
    "advocate for others": dict(
        tr="başkalarının hakkını savunma",
        en_A="I went with a tenant to the housing office and argued for her right to have the heating repaired.",
        en_B="I spoke on behalf of students with disabilities when the faculty planned the new building.",
        tr_A="Bir kiracıyla konut ofisine gidip ısıtmasının onarılması hakkını onun adına savundum.",
        tr_B="Fakülte yeni binayı planlarken engelli öğrenciler adına söz aldım."),
    "demonstrate intercultural competence": dict(
        tr="kültürlerarası yetkinlik",
        en_A="I lived for six months in a shared house with volunteers from nine countries and organised our common dinners.",
        en_B="I am used to working with people of very different backgrounds and adjusting how I communicate.",
        tr_A="Dokuz ülkeden gönüllüyle altı ay ortak bir evde yaşadım ve ortak akşam yemeklerimizi ben düzenledim.",
        tr_B="Çok farklı geçmişlerden insanlarla çalışmaya ve iletişim biçimimi buna göre ayarlamaya alışkınım."),
    # ------------------------------------------------------------------ job
    "advise on career": dict(
        tr="kariyer danışmanlığı",
        en_A="I met final-year students one to one to talk about which jobs fit their studies and interests.",
        en_B="I helped young people in a rural town explore apprenticeships and further study options.",
        tr_A="Son sınıf öğrencileriyle birebir görüşüp okudukları alana ve ilgilerine hangi işlerin uyduğunu konuştum.",
        tr_B="Bir kırsal kasabadaki gençlerin çıraklık ve ileri öğrenim seçeneklerini keşfetmelerine yardım ettim."),
    "develop business plans": dict(
        tr="iş planı hazırlama",
        en_A="I wrote the market analysis, cost table and three-year forecast for a friend's bicycle repair shop.",
        en_B="For a student start-up competition our team prepared a full plan for a small catering company.",
        tr_A="Bir arkadaşımın bisiklet tamir dükkânı için pazar analizini, maliyet tablosunu ve üç yıllık öngörüyü yazdım.",
        tr_B="Öğrenci girişim yarışması için ekibimiz küçük bir yemek şirketinin tam planını hazırladı."),
    "entrepreneurship": dict(
        tr="girişimcilik",
        en_A="I started a small online shop selling handmade notebooks and ran it for two years.",
        en_B="With two classmates I launched a tutoring service that now has twelve paid teachers.",
        tr_A="El yapımı defterler satan küçük bir çevrim içi dükkân kurdum ve iki yıl işlettim.",
        tr_B="İki sınıf arkadaşımla birlikte şu an on iki ücretli öğretmeni olan bir özel ders hizmeti başlattım."),
    "prepare for job interview": dict(
        tr="iş görüşmesine hazırlama",
        en_A="I ran mock interviews for unemployed young people and gave them feedback on their answers.",
        en_B="I coached refugees on what employers usually ask and how to present their experience.",
        tr_A="İşsiz gençler için deneme mülakatları yaptım ve verdikleri cevaplar hakkında geri bildirim verdim.",
        tr_B="Mültecilere işverenlerin genellikle ne sorduğunu ve deneyimlerini nasıl anlatacaklarını çalıştırdım."),
    "project management": dict(
        tr="proje yönetimi",
        en_A="I planned and delivered a twelve-month exchange with a budget of 40,000 euros, managing timelines and partners.",
        en_B="I kept the tasks, deadlines and costs of our association's grant-funded activities on track.",
        tr_A="40.000 avro bütçeli on iki aylık bir değişim programını planlayıp yürüttüm; takvimi ve ortakları yönettim.",
        tr_B="Derneğimizin hibeyle desteklenen faaliyetlerinin görevlerini, son tarihlerini ve maliyetlerini takip ettim."),
    "manage fundraising activities": dict(
        tr="bağış toplama faaliyetlerini yönetme",
        en_A="I led the charity bake sales and online donation campaign that raised money for a new school roof.",
        en_B="I organised a benefit concert and sponsor letters that covered the costs of our summer camp.",
        tr_A="Yeni bir okul çatısı için para toplayan kermesleri ve çevrim içi bağış kampanyasını ben yönettim.",
        tr_B="Yaz kampımızın masraflarını karşılayan bir yardım konseri ve sponsor mektuplarını organize ettim."),
    "office administration": dict(
        tr="ofis yönetimi",
        en_A="I handled filing, invoices, phone calls and the meeting calendar at a small NGO office.",
        en_B="I kept the membership records and ordered supplies for our student union.",
        tr_A="Küçük bir derneğin ofisinde dosyalama, faturalar, telefonlar ve toplantı takvimiyle ben ilgilendim.",
        tr_B="Öğrenci birliğimizin üyelik kayıtlarını tuttum ve malzeme siparişlerini verdim."),
    "organise job search workshops": dict(
        tr="iş arama atölyesi düzenleme",
        en_A="I set up group sessions where young jobseekers learned to search vacancies and write applications.",
        en_B="I ran a monthly meeting at the employment office on how to find work online.",
        tr_A="Genç iş arayanların ilan aramayı ve başvuru yazmayı öğrendiği grup oturumları kurdum.",
        tr_B="İş ve işçi bulma kurumunda çevrim içi iş bulma üzerine aylık bir buluşma yürüttüm."),
    # ------------------------------------------------------------------ citzn
    "promote human rights": dict(
        tr="insan haklarını savunma",
        en_A="I organised exhibitions and school visits about the Universal Declaration with a rights organisation.",
        en_B="I wrote letters and petitions on behalf of imprisoned journalists.",
        tr_A="Bir hak örgütüyle İnsan Hakları Evrensel Beyannamesi üzerine sergiler ve okul ziyaretleri düzenledim.",
        tr_B="Tutuklu gazeteciler adına mektuplar ve dilekçeler yazdım."),
    "speak in public": dict(
        tr="topluluk önünde konuşma",
        en_A="I presented our project to an audience of 300 people at the regional youth forum.",
        en_B="I often open our events with a short speech and host the panels.",
        tr_A="Projemizi bölgesel gençlik forumunda 300 kişilik bir dinleyiciye sundum.",
        tr_B="Etkinliklerimizi genellikle kısa bir konuşmayla ben açıyor ve panelleri ben yönetiyorum."),
    "foster dialogue in society": dict(
        tr="toplumda diyaloğu güçlendirme",
        en_A="I brought together young people from opposing political camps for monthly discussion evenings.",
        en_B="I organised meetings where locals and newcomers in our town could talk openly about their worries.",
        tr_A="Karşıt siyasi kesimlerden gençleri aylık tartışma akşamlarında bir araya getirdim.",
        tr_B="Kasabamızda yerlilerle yeni gelenlerin kaygılarını açıkça konuşabildiği buluşmalar düzenledim."),
    "design campaign actions": dict(
        tr="kampanya eylemleri tasarlama",
        en_A="I planned the flash mobs, petitions and poster days of our clean-air campaign.",
        en_B="I worked out the steps and messages of a student campaign to lower canteen prices.",
        tr_A="Temiz hava kampanyamızın ani gösterilerini, imza toplamalarını ve afiş günlerini planladım.",
        tr_B="Yemekhane fiyatlarını düşürmek için yürütülen öğrenci kampanyasının adımlarını ve mesajlarını kurguladım."),
    "manage volunteers": dict(
        tr="gönüllü koordinasyonu",
        en_A="I recruited, scheduled and supported a team of 35 helpers for a week-long festival.",
        en_B="I coordinated the shifts and training of the people helping at our food bank.",
        tr_A="Bir haftalık bir festival için 35 kişilik bir yardımcı ekibini buldum, vardiyalarını ayarladım ve destekledim.",
        tr_B="Gıda bankamızda yardım eden kişilerin vardiyalarını ve eğitimlerini koordine ettim."),
    "perform debates": dict(
        tr="münazara yapma",
        en_A="I was a member of the university debating society and reached the national semi-finals.",
        en_B="I argued for and against motions in structured contests with other schools.",
        tr_A="Üniversite münazara topluluğunun üyesiydim ve ulusal yarı finale kaldım.",
        tr_B="Diğer okullarla yapılan yapılandırılmış yarışmalarda önergelerin lehinde ve aleyhinde savunma yaptım."),
    "promote social awareness": dict(
        tr="toplumsal farkındalığı artırma",
        en_A="I made short videos explaining how prejudice affects everyday life and shared them in schools.",
        en_B="I ran workshops for teenagers about respect, solidarity and responsibility towards others.",
        tr_A="Önyargının günlük hayatı nasıl etkilediğini anlatan kısa videolar yaptım ve okullarda paylaştım.",
        tr_B="Gençler için saygı, dayanışma ve başkalarına karşı sorumluluk üzerine atölyeler yürüttüm."),
    "social justice": dict(
        tr="sosyal adalet",
        en_A="My thesis examined how unequal access to housing affects young people in big cities.",
        en_B="I studied the principles of equality and fairness and how they are applied in public policy.",
        tr_A="Tezim büyük şehirlerde konuta eşitsiz erişimin gençleri nasıl etkilediğini inceledi.",
        tr_B="Eşitlik ve hakkaniyet ilkelerini ve bunların kamu politikasında nasıl uygulandığını çalıştım."),
    # ------------------------------------------------------------------ migr
    "support migrants to integrate in the receiving country": dict(
        tr="göçmenlerin uyumuna destek",
        en_A="I helped newly arrived families register at schools, open bank accounts and learn how local services work.",
        en_B="I mentored a Syrian student during his first year in our city.",
        tr_A="Yeni gelen ailelerin okul kaydı yaptırmasına, banka hesabı açmasına ve yerel hizmetleri öğrenmesine yardım ettim.",
        tr_B="Suriyeli bir öğrenciye şehrimizdeki ilk yılında rehberlik ettim."),
    "asylum systems": dict(
        tr="sığınma sistemleri",
        en_A="During my law internship I studied how protection claims are processed and appealed.",
        en_B="I prepared information sheets explaining the steps of the international protection procedure.",
        tr_A="Hukuk stajımda koruma başvurularının nasıl incelendiğini ve itiraz edildiğini çalıştım.",
        tr_B="Uluslararası koruma başvuru sürecinin adımlarını anlatan bilgi föyleri hazırladım."),
    "migration": dict(
        tr="göç",
        en_A="I wrote my final project on why young people leave rural regions for European cities.",
        en_B="I collected life stories of families who moved from the countryside to the capital.",
        tr_A="Bitirme projemi gençlerin neden kırsal bölgeleri bırakıp Avrupa kentlerine gittiği üzerine yazdım.",
        tr_B="Kırsaldan başkente taşınan ailelerin hayat hikâyelerini derledim."),
    "language teaching methods": dict(
        tr="dil öğretim yöntemleri",
        en_A="I used games, flashcards and role-plays to make beginner language lessons more communicative.",
        en_B="I followed a course on the communicative approach and task-based learning for second-language classes.",
        tr_A="Başlangıç düzeyi dil derslerini daha iletişimsel kılmak için oyunlar, kartlar ve canlandırmalar kullandım.",
        tr_B="İkinci dil dersleri için iletişimsel yaklaşım ve göreve dayalı öğrenme üzerine bir kurs aldım."),
    "communicate by use of interpretation in social services": dict(
        tr="sosyal hizmetlerde tercüman aracılığıyla iletişim",
        en_A="At the health centre I organised phone interpreters so that Arabic-speaking mothers could talk to the nurses.",
        en_B="I worked with an interpreter to explain the rules of the shelter to newly arrived residents.",
        tr_A="Sağlık ocağında Arapça konuşan annelerin hemşirelerle konuşabilmesi için telefonla tercüman ayarladım.",
        tr_B="Yeni gelen sakinlere barınağın kurallarını anlatmak için bir tercümanla birlikte çalıştım."),
    "manage humanitarian aid": dict(
        tr="insani yardım yönetimi",
        en_A="After the floods I coordinated the warehouse and distribution of food parcels to 800 households.",
        en_B="I organised convoys of blankets and medicine to camps after the earthquake.",
        tr_A="Selden sonra depoyu ve 800 haneye gıda kolisi dağıtımını koordine ettim.",
        tr_B="Depremden sonra kamplara battaniye ve ilaç taşıyan konvoyları organize ettim."),
    "support children who have experienced trauma": dict(
        tr="travma yaşamış çocuklara destek",
        en_A="I ran calm play and drawing sessions for children who had lost their homes in the war.",
        en_B="I was trained to recognise signs of distress in children and to respond to them with patience.",
        tr_A="Savaşta evlerini kaybetmiş çocuklar için sakin oyun ve resim oturumları yürüttüm.",
        tr_B="Çocuklardaki sıkıntı belirtilerini tanımak ve onlara sabırla karşılık vermek üzerine eğitim aldım."),
    "enable access to services": dict(
        tr="hizmetlere erişimi kolaylaştırma",
        en_A="I accompanied people to the hospital and the town hall and helped them fill in the forms.",
        en_B="I made a map of free legal, medical and food services in our city for newcomers.",
        tr_A="İnsanlara hastaneye ve belediyeye eşlik ettim ve formları doldurmalarına yardım ettim.",
        tr_B="Şehrimize yeni gelenler için ücretsiz hukuk, sağlık ve gıda hizmetlerinin haritasını çıkardım."),
    # ------------------------------------------------------------------ discr
    "support gender equality": dict(
        tr="toplumsal cinsiyet eşitliğini destekleme",
        en_A="I ran workshops for girls on coding and leadership and pushed for equal representation in our student board.",
        en_B="I reviewed our association's activities to make sure women and men had the same opportunities.",
        tr_A="Kızlara kodlama ve liderlik atölyeleri yaptım ve öğrenci kurulumuzda eşit temsil için çaba gösterdim.",
        tr_B="Derneğimizin faaliyetlerini kadınlara ve erkeklere aynı fırsatları sunacak şekilde gözden geçirdim."),
    "promote inclusion": dict(
        tr="katılımı ve kapsayıcılığı destekleme",
        en_A="I changed the way our club plans trips so that members with low income or disabilities can always join.",
        en_B="I made sure every child in my group took part, whatever their language or background.",
        tr_A="Kulübümüzün gezi planlama biçimini düşük gelirli ya da engelli üyelerin her zaman katılabileceği şekilde değiştirdim.",
        tr_B="Grubumdaki her çocuğun dili ya da geçmişi ne olursa olsun etkinliklere katılmasını sağladım."),
    "sign language": dict(
        tr="işaret dili",
        en_A="I can hold a conversation with deaf people and translated our association's meetings with my hands.",
        en_B="I completed a two-year course and use it to communicate with hearing-impaired visitors.",
        tr_A="Sağır kişilerle sohbet edebiliyorum ve derneğimizin toplantılarını ellerimle çevirdim.",
        tr_B="İki yıllık bir kursu tamamladım ve işitme engelli ziyaretçilerle iletişimde bunu kullanıyorum."),
    "develop strategies for accessibility": dict(
        tr="erişilebilirlik stratejisi geliştirme",
        en_A="I wrote the plan that made our youth centre usable for wheelchair users and blind visitors.",
        en_B="I proposed ramps, easy-to-read signs and captioned videos for the festival.",
        tr_A="Gençlik merkezimizi tekerlekli sandalye kullananlar ve görme engelli ziyaretçiler için kullanılabilir kılan planı yazdım.",
        tr_B="Festival için rampalar, kolay okunur tabelalar ve altyazılı videolar önerdim."),
    "apply anti-oppressive practices": dict(
        tr="ezilmeye karşı uygulamalar",
        en_A="In my work with Roma youth I paid attention to power imbalances and let them lead the decisions.",
        en_B="I challenge discriminatory remarks in my teams and adapt activities so that no group is silenced.",
        tr_A="Roman gençlerle çalışmamda güç dengesizliklerine dikkat ettim ve kararları onların almasına fırsat verdim.",
        tr_B="Ekiplerimde ayrımcı sözlere karşı çıkıyor ve etkinlikleri hiçbir grup susturulmayacak şekilde uyarlıyorum."),
    "support cultural diversity": dict(
        tr="kültürel çeşitliliği destekleme",
        en_A="I organised an evening where families from different countries cooked and shared their traditions.",
        en_B="I created a library corner with books in the home languages of the children in our school.",
        tr_A="Farklı ülkelerden ailelerin yemek pişirip geleneklerini paylaştığı bir akşam düzenledim.",
        tr_B="Okulumuzdaki çocukların ana dillerinde kitapların bulunduğu bir kütüphane köşesi oluşturdum."),
    "raise awareness on issues important for the local community": dict(
        tr="yerel topluluk için önemli konularda farkındalık yaratma",
        en_A="I ran an information campaign about the closure of our town's only bus line.",
        en_B="I went door to door telling neighbours about the risks of the planned quarry.",
        tr_A="Kasabamızın tek otobüs hattının kapatılması üzerine bir bilgilendirme kampanyası yürüttüm.",
        tr_B="Kapı kapı dolaşıp komşulara planlanan taş ocağının risklerini anlattım."),
    "set inclusion policies": dict(
        tr="kapsayıcılık politikası belirleme",
        en_A="I drafted the equal opportunities code that our association's board adopted last year.",
        en_B="I wrote the rules our club follows to welcome members of every background.",
        tr_A="Derneğimizin yönetim kurulunun geçen yıl kabul ettiği fırsat eşitliği yönergesini ben hazırladım.",
        tr_B="Kulübümüzün her kesimden üyeyi kabul etmek için uyduğu kuralları ben yazdım."),
    # ------------------------------------------------------------------ genel
    "teamwork principles": dict(
        tr="takım çalışması",
        en_A="I am used to splitting tasks fairly and helping colleagues so the whole group meets its goals.",
        en_B="In every project I worked closely with others and shared responsibility for the result.",
        tr_A="İşleri adil bölmeye ve tüm grup hedefine ulaşsın diye arkadaşlarıma yardım etmeye alışkınım.",
        tr_B="Her projede başkalarıyla yakın çalıştım ve sonucun sorumluluğunu paylaştım."),
    "communication": dict(
        tr="iletişim",
        en_A="I explain things clearly to very different people, from children to officials.",
        en_B="I write the newsletters and answer questions from members by phone and email.",
        tr_A="Çocuklardan yetkililere kadar çok farklı insanlara bir şeyi açıkça anlatabilirim.",
        tr_B="Bültenleri ben yazıyor, üyelerin sorularını telefon ve e-postayla yanıtlıyorum."),
    "adapt to change": dict(
        tr="değişime uyum sağlama",
        en_A="When the pandemic closed our centre, I moved all our activities online within a week.",
        en_B="I moved to a new city and a new job twice in two years and settled in quickly.",
        tr_A="Salgın merkezimizi kapattığında bir hafta içinde tüm etkinliklerimizi çevrim içine taşıdım.",
        tr_B="İki yılda iki kez yeni bir şehre ve yeni bir işe taşındım ve kısa sürede uyum sağladım."),
    "develop strategy to solve problems": dict(
        tr="sorun çözme",
        en_A="When our volunteers kept dropping out, I analysed why and introduced buddy pairs, which halved the drop-outs.",
        en_B="I find the cause of a difficulty step by step and try out solutions until one works.",
        tr_A="Gönüllülerimiz sürekli ayrılınca nedenini inceledim ve eşli sistem getirdim; ayrılmalar yarıya indi.",
        tr_B="Bir güçlüğün nedenini adım adım bulur, işe yarayan çıkana kadar çözümler denerim."),
    "use microsoft office": dict(
        tr="Microsoft Office kullanma",
        en_A="I prepare reports in Word, budgets in Excel and presentations in PowerPoint every week.",
        en_B="I kept the association's accounts in spreadsheets and wrote the minutes in a word processor.",
        tr_A="Her hafta Word'de rapor, Excel'de bütçe ve PowerPoint'te sunum hazırlıyorum.",
        tr_B="Derneğin hesaplarını elektronik tablolarda tuttum, tutanakları kelime işlemcide yazdım."),
    "provide leadership": dict(
        tr="liderlik",
        en_A="I was elected president of our student association and led a board of nine people.",
        en_B="I took charge of a group of volunteers during a crisis and kept everyone working together.",
        tr_A="Öğrenci derneğimizin başkanlığına seçildim ve dokuz kişilik bir yönetim kuruluna başkanlık ettim.",
        tr_B="Bir kriz sırasında gönüllü grubunun sorumluluğunu üstlendim ve herkesin birlikte çalışmasını sağladım."),
    "stimulate creativity in the team": dict(
        tr="ekipte yaratıcılığı teşvik etme",
        en_A="I ran brainstorming games that helped our team come up with new ideas for events.",
        en_B="I encourage everyone in my group to propose unusual solutions and try them out.",
        tr_A="Ekibimizin etkinlikler için yeni fikirler bulmasına yardım eden beyin fırtınası oyunları yönettim.",
        tr_B="Grubumdaki herkesi alışılmadık çözümler önermeye ve denemeye teşvik ediyorum."),
}

# Templates for hard cases (module E): the skill NAME occurs but the person does NOT have the skill.
OLUMSUZ = {
    "en": ["I have never done any {b} and have no experience with it.",
           "I would like to learn {b} in the future, but I have not tried it yet.",
           "My sister works in {b}; I only heard about it from her."],
    "tr": ["Hiç {b} yapmadım, bu konuda deneyimim yok.",
           "İleride {b} öğrenmek istiyorum ama henüz denemedim.",
           "Kız kardeşim {b} alanında çalışıyor; ben sadece ondan duydum."],
}
# Exaggeration/claim (module E): the skill name occurs, the person HAS the skill, but there is no evidence sentence
ABARTI = {
    "en": ["I am a world-class expert in {b}.", "Nobody is better than me at {b}."],
    "tr": ["{b} konusunda dünya çapında uzmanım.", "{b} konusunda benden iyisi yok."],
}
