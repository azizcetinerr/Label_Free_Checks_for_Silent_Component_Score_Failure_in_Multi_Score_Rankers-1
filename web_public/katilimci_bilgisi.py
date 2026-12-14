"""Optional questions asked WHILE the analysis is running (participant_info event) and the
European Solidarity Corps (ESC) eligibility flag derived from them.

Nothing here blocks the analysis or hides the results: an answer that makes a person ineligible for ESC
volunteering only sets esc_eligible=False (shown as a gentle note on the results page and used to filter in the
analysis). Every answer is optional; anything outside the allowed values is stored as None.

ESC volunteering rule used (youth.europa.eu/solidarity/faq/3, checked 2026-12): aged 18-30 at the start of the
activity (18-35 for humanitarian aid) and legally resident in an EU Member State, North Macedonia, Türkiye,
Liechtenstein, Iceland or Norway. Residence, not citizenship, decides; citizenship is kept for the analysis.
Re-check the rule before the study opens and note the date in docs/VERI_SOZLUGU.md if it changes.
"""

# ISO 3166-1 alpha-2 -> (Türkçe, English)
EU = {
    'AT': ('Avusturya', 'Austria'), 'BE': ('Belçika', 'Belgium'), 'BG': ('Bulgaristan', 'Bulgaria'),
    'HR': ('Hırvatistan', 'Croatia'), 'CY': ('Kıbrıs', 'Cyprus'), 'CZ': ('Çekya', 'Czechia'),
    'DK': ('Danimarka', 'Denmark'), 'EE': ('Estonya', 'Estonia'), 'FI': ('Finlandiya', 'Finland'),
    'FR': ('Fransa', 'France'), 'DE': ('Almanya', 'Germany'), 'GR': ('Yunanistan', 'Greece'),
    'HU': ('Macaristan', 'Hungary'), 'IE': ('İrlanda', 'Ireland'), 'IT': ('İtalya', 'Italy'),
    'LV': ('Letonya', 'Latvia'), 'LT': ('Litvanya', 'Lithuania'), 'LU': ('Lüksemburg', 'Luxembourg'),
    'MT': ('Malta', 'Malta'), 'NL': ('Hollanda', 'Netherlands'), 'PL': ('Polonya', 'Poland'),
    'PT': ('Portekiz', 'Portugal'), 'RO': ('Romanya', 'Romania'), 'SK': ('Slovakya', 'Slovakia'),
    'SI': ('Slovenya', 'Slovenia'), 'ES': ('İspanya', 'Spain'), 'SE': ('İsveç', 'Sweden'),
}
ASSOCIATED = {
    'TR': ('Türkiye', 'Türkiye'), 'MK': ('Kuzey Makedonya', 'North Macedonia'), 'IS': ('İzlanda', 'Iceland'),
    'LI': ('Lihtenştayn', 'Liechtenstein'), 'NO': ('Norveç', 'Norway'),
}
ESC_RESIDENCE = set(EU) | set(ASSOCIATED)
OTHER = 'OTHER'

ENGLISH_LEVELS = ('A1', 'A2', 'B1', 'B2', 'C1', 'C2', 'native')
EDUCATION = ('secondary', 'bachelor_student', 'bachelor', 'master_phd', 'other')
VOLUNTEERING = ('never', 'local', 'esc_or_abroad')
ESC_STATUS = ('registered', 'not_registered', 'dont_know')
HEARD_FROM = ('friend', 'university', 'social_media', 'ngo', 'other')

FIELDS = {
    'citizenship': None,        # country code / OTHER
    'residence': None,          # country code / OTHER
    'english_level': ENGLISH_LEVELS,
    'education': EDUCATION,
    'volunteering_experience': VOLUNTEERING,
    'esc_registered': ESC_STATUS,
    'heard_from': HEARD_FROM,
}


def countries(lang: str):
    """[(code, name)] for the select boxes: programme countries alphabetically, then 'other'."""
    i = 0 if lang == 'tr' else 1
    items = sorted(((c, n[i]) for c, n in {**EU, **ASSOCIATED}.items()), key=lambda x: x[1])
    return items


def clean(data: dict) -> dict:
    """Allowed values only; everything else -> None."""
    out = {}
    valid_country = ESC_RESIDENCE | {OTHER}
    for field, allowed in FIELDS.items():
        v = data.get(field)
        v = v.strip() if isinstance(v, str) else None
        if allowed is None:
            v = v.upper() if v else None
            out[field] = v if v in valid_country else None
        else:
            out[field] = v if v in allowed else None
    return out


def esc_eligibility(age_band, residence):
    """(True | False | None, [reasons]). None = not enough answers to tell."""
    reasons = []
    if age_band == '31+':
        reasons.append('age_over_30')
    if residence == OTHER:
        reasons.append('residence_outside_programme_countries')
    if reasons:
        return False, reasons
    if age_band and residence:
        return True, []
    return None, ['unknown']


def country_names(codes, lang: str) -> str:
    """'Türkiye' / 'Almanya ve Avusturya' / 'Germany and Austria' for the country-boost question.
    Listing data uses EL for Greece (EU style)."""
    i = 0 if lang == 'tr' else 1
    names_all = {**EU, **ASSOCIATED, 'EL': EU['GR']}
    names = [names_all[c][i] for c in codes if c in names_all and c != 'GR' or (c == 'GR' and 'EL' not in codes and c in names_all)]
    names = list(dict.fromkeys(names))
    if not names:
        return ''
    if len(names) == 1:
        return names[0]
    joiner = ' ve ' if lang == 'tr' else ' and '
    return ', '.join(names[:-1]) + joiner + names[-1]


def country_name(code: str, lang: str) -> str:
    """Name of a programme country, otherwise the code itself (the results page upgrades it in the browser with
    Intl.DisplayNames, which knows every country)."""
    names_all = {**EU, **ASSOCIATED, 'EL': EU['GR']}
    n = names_all.get(code)
    return (n[0] if lang == 'tr' else n[1]) if n else code
