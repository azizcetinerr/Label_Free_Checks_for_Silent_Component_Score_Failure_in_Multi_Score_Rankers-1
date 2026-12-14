"""Listing topics and, for each topic, the skill queries to search in ESCO (chosen by hand, 2026-12-12).

The queries are ESCO preferred labels (poor matches of the first search were corrected by hand from ESCO's first 10
suggestions); esco_indir.py takes the concept whose label matches exactly among the first 10 results.
The query text only serves to find the concept; the ground truth is the ESCO URI. The topic codes are the `topics`
codes of the real listings (youth.europa.eu). No sentence was taken from real listing texts.
"""

KONULAR = {
    "natr": {"ad_en": "environment and nature", "ad_tr": "çevre ve doğa", "sorgular": [
        "promote environmental awareness",
        "develop recycling programs",
        "plant trees",
        "use gardening equipment",
        "protect biodiversity",
        "waste management",
        "monitor wildlife",
        "maintain trails"]},
    "edu": {"ad_en": "education and training", "ad_tr": "eğitim", "sorgular": [
        "teach languages",
        "supervise children",
        "prepare lesson content",
        "instruct others",
        "community education",
        "plan workshop activity",
        "assist children with homework",
        "adapt teaching to student's capabilities"]},
    "health": {"ad_en": "health and wellbeing", "ad_tr": "sağlık", "sorgular": [
        "first aid",
        "tend to elderly people",
        "disability care",
        "manage health promotion activities",
        "assist patients with rehabilitation",
        "promote mental health",
        "maintain personal hygiene standards",
        "first response"]},
    "cult": {"ad_en": "culture", "ad_tr": "kültür", "sorgular": [
        "organise cultural events",
        "photography",
        "play musical instruments",
        "theatre techniques",
        "edit digital moving images",
        "social media management",
        "graphic design",
        "liaise with cultural partners"]},
    "sprt": {"ad_en": "sport", "ad_tr": "spor", "sorgular": [
        "coach during a sports competition",
        "manage sports events",
        "outdoor activities",
        "safely instruct about fitness",
        "give swimming lessons",
        "facilitate physical activity in the community",
        "interpret sport games rules",
        "lead hiking trips"]},
    "socl": {"ad_en": "social inclusion", "ad_tr": "sosyal içerme", "sorgular": [
        "social mediation",
        "provide community development services",
        "protect vulnerable social service users",
        "promote youth work in the local community",
        "conflict management",
        "assist the homeless",
        "advocate for others",
        "demonstrate intercultural competence"]},
    "job": {"ad_en": "employment and entrepreneurship", "ad_tr": "istihdam ve girişimcilik", "sorgular": [
        "advise on career",
        "develop business plans",
        "entrepreneurship",
        "prepare for job interview",
        "project management",
        "manage fundraising activities",
        "office administration",
        "organise job search workshops"]},
    "citzn": {"ad_en": "citizenship and democracy", "ad_tr": "vatandaşlık ve demokrasi", "sorgular": [
        "promote human rights",
        "speak in public",
        "foster dialogue in society",
        "design campaign actions",
        "manage volunteers",
        "perform debates",
        "promote social awareness",
        "social justice"]},
    "migr": {"ad_en": "migrants and refugees", "ad_tr": "göçmenler ve mülteciler", "sorgular": [
        "support migrants to integrate in the receiving country",
        "asylum systems",
        "migration",
        "language teaching methods",
        "communicate by use of interpretation in social services",
        "manage humanitarian aid",
        "support children who have experienced trauma",
        "enable access to services"]},
    "discr": {"ad_en": "anti-discrimination and equality", "ad_tr": "ayrımcılıkla mücadele", "sorgular": [
        "support gender equality",
        "promote inclusion",
        "sign language",
        "develop strategies for accessibility",
        "apply anti-oppressive practices",
        "support cultural diversity",
        "raise awareness on issues important for the local community",
        "set inclusion policies"]},
}

# Topic-independent (transversal) skills: used as filler in CVs and as preferred skills in listings.
GENEL_SORGULAR = ["teamwork principles", "communication", "adapt to change", "develop strategy to solve problems",
                  "use microsoft office", "provide leadership", "stimulate creativity in the team"]
