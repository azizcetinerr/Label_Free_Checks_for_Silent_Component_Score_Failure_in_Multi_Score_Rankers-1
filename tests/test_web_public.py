"""Smoke/integration tests for the web app (2026-12-04 changes).

    python tests/test_web_public.py        (needs only flask, pandas, beautifulsoup4, pyyaml)

 Heavy modules (selenium, spaCy, transformers, the pipeline)
are replaced by stubs; the Flask app, event_log, i18n, katilimci_bilgisi, cv_parser logic and templates are real."""
import base64, json, os, sys, tempfile, time, types, threading
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
TMP = Path(tempfile.mkdtemp())
os.environ.update(FAIRPASS_AUTO_START='0', ADMIN_KEY='s3cret', DATA_DIR=str(TMP / 'ud'), COOKIE_SECURE='0',
                  WARMUP='0', APP_COMMIT='testcommit')
sys.path[:0] = [str(ROOT), str(ROOT / 'web_public')]

def stub(name, **attrs):
    m = types.ModuleType(name); m.__dict__.update(attrs); sys.modules[name] = m; return m

class Dummy:
    def __init__(self, *a, **k): pass
# selenium & co (cv_parser imports them at module level)
for n in ['selenium', 'selenium.webdriver', 'selenium.webdriver.chrome', 'selenium.webdriver.chrome.service',
          'selenium.webdriver.common', 'selenium.webdriver.common.by', 'selenium.webdriver.support',
          'selenium.webdriver.support.ui', 'selenium.webdriver.support.expected_conditions',
          'selenium.webdriver.chrome.options', 'webdriver_manager', 'webdriver_manager.chrome']:
    stub(n)
class _Wait:
    def __init__(self, *a, **k): pass
    def until(self, *a, **k): raise Exception('timeout (stub)')
sys.modules['selenium.webdriver'].Chrome = Dummy
sys.modules['selenium.webdriver.chrome.service'].Service = Dummy
sys.modules['selenium.webdriver.common.by'].By = types.SimpleNamespace(XPATH='xpath', TAG_NAME='tag')
sys.modules['selenium.webdriver.support.ui'].WebDriverWait = _Wait
sys.modules['selenium.webdriver.support'].expected_conditions = types.SimpleNamespace(presence_of_element_located=lambda x: x)
sys.modules['selenium.webdriver.support.expected_conditions'].presence_of_element_located = lambda x: x
sys.modules['selenium.webdriver.chrome.options'].Options = Dummy
sys.modules['webdriver_manager.chrome'].ChromeDriverManager = Dummy
sys.modules['selenium'].webdriver = sys.modules['selenium.webdriver']

import logging
logging.basicConfig(level=logging.WARNING)
stub('src.utils.config_loader', load_config=lambda *a, **k: {'output': {'files': {}}, 'data_sources': {'europass_cv': {}}},
     get_output_path=lambda *a, **k: TMP / 'x')
stub('src.utils.logger', setup_logger=lambda *a, **k: logging.getLogger('test'))
class FakePipeline:
    mode = 'ok'
    def __init__(self): self.config = {'data_sources': {'europass_cv': {}}}
    def run_ip1_data_collection(self, preloaded_projects=None):
        from src.data_collection.cv_parser import EuropassHeadingLanguageError, EuropassCVParser
        if FakePipeline.mode == 'headings':
            raise EuropassHeadingLanguageError(5)
        EuropassCVParser.last_info = {'source': 'europass', 'sections_found': 3, 'lines': 4}
        return preloaded_projects, None, FakePipeline.cv_text, []
stub('src.pipeline', ProjectPipeline=FakePipeline)
for n, cls in [('src.skill_extraction.skill_extractor', 'SkillExtractorModule'), ('src.skill_extraction.vectorizer', 'SkillVectorizer'),
               ('src.scoring.matching_score', 'MatchingScoreCalculator'), ('src.scoring.sincerity_score', 'SincerityScoreCalculator'),
               ('src.scoring.reliability_score', 'ReliabilityScoreCalculator'), ('src.scoring.final_ranking', 'FinalRankingCalculator')]:
    stub(n, **{cls: Dummy})
stub('docker_compat', apply=lambda logger: None)

import pandas as pd
import event_log, app as A
from src.data_collection import cv_parser as CP

event_log.launch(ROOT, logging.getLogger('test'))
A._config = {'output': {'files': {}}}; A._logger = logging.getLogger('test')
client = A.app.test_client()
ok = lambda c, msg: print(('PASS ' if c else 'FAIL ') + msg) or c
results = []

# ------------------------------------------------------------------ pages
for lang in ('tr', 'en'):
    r = client.get(f'/?lang={lang}')
    results.append(ok(r.status_code == 200 and b'infoForm' in r.data and b'langPanel' in r.data and b'value="31+"' in r.data,
                      f'index renders ({lang}) with waiting form, language panel and 31+'))
r = client.get('/?lang=tr')
results.append(ok('nosniff' in r.headers.get('X-Content-Type-Options', '') and r.headers.get('Referrer-Policy') == 'same-origin'
                  and 'frame-ancestors' in r.headers.get('Content-Security-Policy', ''), 'security headers set'))
sc = r.headers.getlist('Set-Cookie')
results.append(ok(any('fp_visitor' in c and 'HttpOnly' in c for c in sc), 'visitor cookie HttpOnly'))
results.append(ok(client.get('/kvkk?lang=tr').status_code == 200 and 'tuş vuruşları' in client.get('/kvkk?lang=tr').get_data(as_text=True),
                  'KVKK text mentions keystrokes not recorded'))

# ------------------------------------------------------------------ submit (thread target replaced)
started = []
A.run_pipeline_with_cv_url = lambda url, sid: (started.append(sid), time.sleep(0.5))
body = dict(cv_url='https://europa.eu/europass/eportfolio/api/eprofile/shared-profile/x/y?view=html', consent=True,
            adult=True, age_band='31+', gender='', returning='no', participant_code='')
r = client.post('/submit', json=body); d = r.get_json()
results.append(ok(r.status_code == 200 and d['ask_info'] is True, 'submit ok, ask_info=True for a new code'))
sid = d['session_id']
ev = [json.loads(l) for f in (TMP / 'ud' / 'new').glob('*.jsonl') for l in open(f)]
st = [e for e in ev if e['kind'] == 'analysis_started'][-1]
results.append(ok(st['consent_version'] == A.CONSENT_VERSION and st['age_band'] == '31+' and st['schema_version'] == 2
                  and len(st['event_id']) == 32 and st['app_commit'] == 'testcommit' and st['time'].endswith('Z') and '.' in st['time'],
                  'analysis_started has consent_version, schema v2, event_id, app_commit, ms time'))

# ------------------------------------------------------------------ participant info
r = client.post('/api/participant-info', json=dict(session_id=sid, citizenship='tr', residence='OTHER', english_level='B2',
                                                    education='hacker', heard_from='friend'))
pi = [json.loads(l) for f in (TMP / 'ud' / 'new').glob('*.jsonl') for l in open(f) if '"participant_info"' in l][-1]
results.append(ok(r.status_code == 200 and pi['citizenship'] == 'TR' and pi['residence'] == 'OTHER' and pi['education'] is None
                  and pi['esc_eligible'] is False and set(pi['esc_reasons']) == {'age_over_30', 'residence_outside_programme_countries'},
                  'participant_info cleaned, ESC eligibility False with reasons'))
r = client.post('/api/participant-info', json=dict(session_id=sid, residence='TR'))
results.append(ok(r.get_json().get('already') is True, 'second participant_info ignored'))
results.append(ok(client.post('/api/participant-info', json=dict(session_id='nope')).status_code == 404, 'participant_info unknown session 404'))
results.append(ok(A._kod_bilgi_verdi_mi(A.session_info[sid]['kod']) is True, 'code remembered as having answered'))

# ------------------------------------------------------------------ core pipeline: rejected (headings) path
A.processing_status[sid] = {'status': 'queued', 'message': '', 'progress': 0}
A.get_cached_models = lambda: {}
A.check_api_for_updates = lambda: False
df = pd.DataFrame({'link': [f'https://youth.europa.eu/solidarity/opportunity/{1000+i}_en' for i in range(12)],
                   'full_description': ['desc'] * 12, 'title': [f'T{i}' for i in range(12)],
                   'country': ['TR' if i in (5, 11) else 'ES' for i in range(12)]})
A.get_cached_projects = lambda: df
FakePipeline.mode = 'headings'
A._run_pipeline_core('u', sid)
results.append(ok(A.processing_status[sid]['status'] == 'rejected' and A.processing_status[sid]['reason'] == 'europass_headings_not_english'
                  and sid not in A.processing_results, 'heading language error -> status rejected, no results'))
r = client.get(f'/status/{sid}?lang=tr')
results.append(ok(r.get_json()['message'] == 'Europass profilin İngilizce değil.', 'rejected status message translated'))

# ------------------------------------------------------------------ core pipeline: success path, Turkish CV, language boost
class FakeRanker:
    stops = {'en': {'the', 'and', 'of', 'to', 'in', 'with'}, 'tr': {'ve', 'bir', 'bu', 'için', 'ile', 'da'},
             'es': {'el', 'la', 'de', 'que', 'y'}}
    def rank(self, d, cv_text, progress=None):
        out = d.copy()
        out['lang'] = ['tr' if i in (7, 9) else 'en' for i in range(len(out))]
        for c in ['M_Score', 'R_Score', 'Fair_Score', 'Final_Score', 'M_Score_Raw', 'R_Score_Raw', 'M_Score_Normalized', 'R_Score_Normalized']:
            out[c] = [100 - i for i in range(len(out))]
        out['S_Score'] = float('nan'); out['S_Score_Raw'] = float('nan'); out['S_Score_Normalized'] = float('nan')
        out['skills_v3'] = [['a', 'b']] * len(out)
        out['v3_rank'] = range(1, len(out) + 1)
        return out
A._cached_models = {'v3_ranker': FakeRanker()}
A.session_info[sid]['cv_rizasi'] = False
FakePipeline.mode = 'ok'
FakePipeline.cv_text = 'Bu bir deneme ve gönüllülük için bir metin ile da\nHafta sonları bostanda ve parkta bir gönüllü'
A.processing_status[sid] = {'status': 'queued', 'message': '', 'progress': 0}
A._run_pipeline_core('u', sid)
res = A.processing_results.get(sid, {})
top_ids = [p['project_id'] for p in res.get('top_projects', [])]
results.append(ok(A.processing_status[sid]['status'] == 'completed' and res['cv_lang'] == 'tr' and res['lang_boost'] is True
                  and res['lang_boosted_count'] == 2 and top_ids[:2] == ['1007', '1009'] and res['scoring'].endswith('+langboost'),
                  f'Turkish CV: tr listings moved to the top (top ids {top_ids[:3]})'))
gos = A.session_info[sid]['gosterilen']
results.append(ok(gos[0]['v3_rank'] == 8 and gos[0]['lang'] == 'tr', 'results_shown entries carry v3_rank (pre-boost) and lang'))

# English CV: no boost
FakePipeline.cv_text = 'I volunteered with the youth centre and the local school in the city\nTeam work and the ability to'
sid_en = 'en-session'
A.session_info[sid_en] = {'start': time.time(), 'dil': 'en', 'kod': None}
A.processing_status[sid_en] = {'status': 'queued', 'message': '', 'progress': 0}
A._run_pipeline_core('u', sid_en)
res_en = A.processing_results[sid_en]
results.append(ok(res_en['cv_lang'] == 'en' and res_en['lang_boost'] is False and res_en['top_projects'][0]['project_id'] == '1000',
                  'English CV: order unchanged, no boost'))

# ------------------------------------------------------------------ results page
r = client.get(f'/results/{sid}?lang=tr'); html = r.get_data(as_text=True)
results.append(ok(r.status_code == 200 and 'Türkçe' in html and 'listenin başına alındı' in html and 'koşullarını' in html
                  and 'data-section="top10"' in html and 'noreferrer' in html and 'submitFeedback(event,' in html,
                  'results page: language warning, ESC note, data-section, noreferrer'))
results.append(ok(r.headers.get('Cache-Control') == 'no-store', 'results page not cached'))
r = client.get(f'/results/{sid_en}?lang=en'); html = r.get_data(as_text=True)
results.append(ok('class="notice lang"' not in html and 'class="notice esc"' not in html, 'no language warning or ESC note for an English CV'))

# ------------------------------------------------------------------ country boost (asked on the results page)
res = A.processing_results[sid]
results.append(ok(res['country_prompt'] is True and res['country_count'] == 2 and res['country_choice'] is None
                  and res['view'] == 'v3', 'Turkish CV: country question prepared (2 listings in TR), not applied yet'))
html = client.get(f'/results/{sid}?lang=tr').get_data(as_text=True)
results.append(ok('Konumu Türkiye olan 2 ilanı' in html and 'countryBoost(true)' in html, 'results page asks the country question'))
st = client.get(f'/status/{sid}').get_json()
results.append(ok('_alt' not in st.get('results', {}), '/status does not leak the prepared alternative lists'))
r = client.post('/api/country-boost', json={'session_id': sid, 'apply': True})
res = A.processing_results[sid]
ids = [p['project_id'] for p in res['top_projects']]
results.append(ok(r.get_json().get('view') == 'v3_country' and ids[:2] == ['1005', '1011'] and res['top_projects'][0]['rank'] == 1,
                  f'apply=true: TR listings first ({ids[:3]})'))
evs = [json.loads(l) for f in (TMP / 'ud' / 'new').glob('*.jsonl') for l in open(f)]
ch = [e for e in evs if e['kind'] == 'country_boost_choice']
rs = [e for e in evs if e['kind'] == 'results_shown' and e.get('view') == 'v3_country']
results.append(ok(len(ch) == 1 and ch[0]['apply'] is True and ch[0]['first_choice'] is True and len(rs) == 1
                  and rs[0]['trigger'] == 'country_boost', 'choice logged + new order logged as results_shown(view=v3_country)'))
html = client.get(f'/results/{sid}?lang=tr').get_data(as_text=True)
results.append(ok('başına alındı' in html and 'countryBoost(false)' in html and '"v3_country"' in html, 'page shows applied state with undo; FP_VIEW=v3_country'))
r = client.post('/api/country-boost', json={'session_id': sid, 'apply': False})
evs = [json.loads(l) for f in (TMP / 'ud' / 'new').glob('*.jsonl') for l in open(f)]
results.append(ok(A.processing_results[sid]['top_projects'][0]['project_id'] == '1007'
                  and len([e for e in evs if e['kind'] == 'results_shown' and e.get('view') == 'v3_country']) == 1
                  and [e for e in evs if e['kind'] == 'country_boost_choice'][-1]['first_choice'] is False,
                  'undo restores the original order, no duplicate results_shown'))
results.append(ok(client.post('/api/country-boost', json={'session_id': sid_en, 'apply': True}).status_code == 404,
                  'English CV: no country question'))
results.append(ok(client.post('/api/country-boost', json={'session_id': sid, 'apply': 'yes'}).status_code == 400, 'apply must be boolean'))

# ------------------------------------------------------------------ country filter ("country I want to go to")
res = A.processing_results[sid]
avail = dict(res['countries_available'])
results.append(ok(avail == {'ES': 10, 'TR': 2}, f'countries_available from the full ranked list: {avail}'))
html = client.get(f'/results/{sid}?lang=tr').get_data(as_text=True)
results.append(ok('countryFilter' in html and 'data-cc="TR"' in html and 'Türkiye' in html, 'results page shows the country filter'))
r = client.post('/api/country-filter', json={'session_id': sid, 'countries': ['ES']})
res = A.processing_results[sid]
tp = res['top_projects']
results.append(ok(r.get_json()['count'] == 10 and all(p['country'] == 'ES' for p in tp) and tp[0]['rank'] == 1
                  and [p['overall_rank'] for p in res['all_relevant_projects'][6:9]] == [7, 9, 10] and res['filter'] == ['ES'],
                  f'filter ES: only ES listings, rank renumbered, overall_rank kept ({tp[0]["project_id"]} overall #{tp[0]["overall_rank"]})'))
html = client.get(f'/results/{sid}?lang=tr').get_data(as_text=True)
results.append(ok('genel sırada #' in html and 'Yalnızca şu ülkelerdeki ilanlar gösteriliyor: İspanya (10 ilan)' in html
                  and '"ES"' in html, 'page shows the active filter, overall rank and FP_FILTER'))
r = client.post('/api/country-boost', json={'session_id': sid, 'apply': True})
res = A.processing_results[sid]
results.append(ok(res['view'] == 'v3_country' and res['filter'] == ['ES'] and all(p['country'] == 'ES' for p in res['top_projects']),
                  'country boost keeps the active filter'))
client.post('/api/country-boost', json={'session_id': sid, 'apply': False})
results.append(ok(client.post('/api/country-filter', json={'session_id': sid, 'countries': ['FR']}).status_code == 400,
                  'filter rejects a country that has no listings'))
results.append(ok(client.post('/api/country-filter', json={'session_id': sid, 'countries': 'TR'}).status_code == 400, 'countries must be a list'))
evs = [json.loads(l) for f in (TMP / 'ud' / 'new').glob('*.jsonl') for l in open(f)]
cf = [e for e in evs if e['kind'] == 'country_filter']
rsf = [e for e in evs if e['kind'] == 'results_shown' and e.get('filter') == ['ES']]
results.append(ok(len(cf) == 1 and cf[0]['matching_count'] == 10 and {e['view'] for e in rsf} == {'v3', 'v3_country'}
                  and [x['overall_rank'] for x in rsf[0]['listings'][-3:]] == [9, 10, 11], 'filter logged; results_shown once per (view, filter) with overall_rank'))
r = client.post('/api/country-filter', json={'session_id': sid, 'countries': []})
res = A.processing_results[sid]
results.append(ok(res['filter'] == [] and res['top_projects'][0]['project_id'] == '1007', 'empty list removes the filter'))
r = client.post('/api/country-filter', json={'session_id': sid, 'countries': ['ES']})

# ------------------------------------------------------------------ client events
e1 = {'kind': 'listing_seen', 'event_id': 'a' * 32, 'listing_id': '1007', 'rank': 1, 'section': 'top10', 'active_ms': 1234,
      'page': 'results', 'view': 'v3', 'evil': '<script>', 'client_ts': time.time() * 1000}
r = client.post('/api/events', data=json.dumps({'session_id': sid, 'events': [e1, e1, {'kind': 'keystroke', 'event_id': 'b' * 32},
                                                                                  {'kind': 'page_left', 'event_id': 'zz'}]}),
                content_type='text/plain')
results.append(ok(r.get_json().get('saved') == 1, 'client events: whitelisted kind only, duplicates and bad ids dropped (text/plain beacon ok)'))
seen = [json.loads(l) for f in (TMP / 'ud' / 'new').glob('*.jsonl') for l in open(f) if '"listing_seen"' in l]
results.append(ok(len(seen) == 1 and 'evil' not in seen[0] and seen[0]['event_id'] == 'a' * 32 and seen[0]['session'] == sid,
                  'client event stored with whitelisted fields and client event_id'))
results.append(ok(client.post('/api/events', json={'session_id': 'x', 'events': [e1]}).status_code == 404, 'client events unknown session 404'))

# ------------------------------------------------------------------ feedback with informed-vote fields
fb_es = client.post('/feedback', json={'project_id': A.processing_results[sid]['top_projects'][0]['project_id'], 'feedback_type': 'positive',
                                        'session_id': sid}).get_json()
fbe = [json.loads(l) for f in (TMP / 'ud' / 'new').glob('*.jsonl') for l in open(f) if '"project_feedback"' in l][-1]
results.append(ok(fb_es['success'] and fbe['filter'] == ['ES'] and fbe['country'] == 'ES' and fbe['overall_rank'] == 1,
                  'vote in a filtered list carries filter, country and overall_rank'))
client.post('/api/country-filter', json={'session_id': sid, 'countries': []})
r = client.post('/feedback', json={'project_id': '1007', 'feedback_type': 'positive', 'session_id': sid, 'link_opened_before': True,
                                   'seen_ms': 5400, 'ms_since_last_interaction': 'x', 'page_active_ms': 9999, 'view': 'v3',
                                   'event_id': 'c' * 32})
fb = [json.loads(l) for f in (TMP / 'ud' / 'new').glob('*.jsonl') for l in open(f) if '"project_feedback"' in l][-1]
results.append(ok(r.status_code == 200 and fb['link_opened_before'] is True and fb['seen_ms'] == 5400
                  and fb['ms_since_last_interaction'] is None and fb['event_id'] == 'c' * 32, 'feedback stores informed-vote fields'))

# ------------------------------------------------------------------ admin + health
results.append(ok(client.get('/admin/health').status_code == 401, 'admin/health without key -> 401'))
results.append(ok(client.get('/admin/health?key=s3cret').status_code == 401, 'admin key in URL no longer accepted'))
auth = {'Authorization': 'Basic ' + base64.b64encode(b'admin:s3cret').decode()}
h = client.get('/admin/health', headers=auth)
results.append(ok(h.status_code == 200 and h.get_json()['schema_version'] == 2, 'admin/health with Basic auth'))
results.append(ok(client.get('/admin/stats', headers={'X-Admin-Key': 's3cret'}).status_code == 200, 'admin/stats with header'))
results.append(ok(client.get('/cache-status').status_code == 401, 'cache-status now admin only'))
results.append(ok(client.get('/health').status_code == 200, '/health ok when writes work and no backup configured'))

# write failure -> pending + degraded + recovery
good_file = event_log._file
event_log._file = TMP / 'nodir' / 'x.jsonl'
w = event_log.save('visit', visitor='v', test=True)
hh = event_log.health(detail=True)
results.append(ok(w is False and hh['status'] == 'degraded' and hh['pending_in_memory'] == 1 and hh['write_errors'] == 1
                  and client.get('/health').status_code == 503, 'write failure: counted, kept in memory, /health 503'))
event_log._file = good_file
event_log.save('visit', visitor='v2', test=True)
lines = [json.loads(l) for l in open(good_file)]
results.append(ok(event_log.health(detail=True)['pending_in_memory'] == 0 and [e.get('visitor') for e in lines[-2:]] == ['v', 'v2'],
                  'recovery: pending line written first, order kept'))

# ------------------------------------------------------------------ rate limit
A._rate_hits.clear()
codes = [client.post('/api/participant-code', json={'code': 'AAA-BBB'}).status_code for _ in range(22)]
results.append(ok(codes[:20] == [200] * 20 and codes[20] == 429, 'rate limit: 21st participant-code request -> 429'))

# ------------------------------------------------------------------ queue limit
A._rate_hits.clear()
A._pending_sessions[:] = ['q'] * A.MAX_QUEUE
r = client.post('/submit', json=body)
results.append(ok(r.status_code == 503, 'queue full -> 503'))
A._pending_sessions.clear()

# ------------------------------------------------------------------ wait estimate
A._recent_durations.clear(); results.append(ok(A._wait_estimate(2) is None, 'no estimate before any analysis'))
A._recent_durations.extend([100, 60, 80]); results.append(ok(A._wait_estimate(2) == 240, 'estimate = (ahead+1) x median'))

# ------------------------------------------------------------------ cv_parser heading check (selenium stubbed)
class FakeDriver:
    def __init__(self, html): self.page_source = html; self.title = 't'
    def get(self, url): pass
    def find_elements(self, *a): return []
    def quit(self): pass
def parse(html):
    p = CP.EuropassCVParser({'data_sources': {'europass_cv': {'url': 'https://europa.eu/europass/x'}}}, logging.getLogger('t'))
    p.driver = FakeDriver(html)
    return p.parse_cv()
tr_html = '<h2>Eğitim ve öğretim</h2><p>X Üniversitesi</p><h2>Beceriler</h2><ul><li>takım çalışması</li></ul>'
try:
    parse(tr_html); results.append(ok(False, 'Turkish headings rejected'))
except CP.EuropassHeadingLanguageError as e:
    results.append(ok(e.heading_count == 2, 'Turkish headings -> EuropassHeadingLanguageError'))
en_html = ('<h2>Education and training</h2><p>X University</p><h2>Work experience</h2><p>Volunteer</p>'
           '<h2>Skills</h2><ul><li>teamwork</li><li>Python</li></ul>')
text, skills = parse(en_html)
li = CP.EuropassCVParser.last_info
results.append(ok(skills == ['teamwork', 'Python'] and li['sections_found'] == 3 and li['english_h2_count'] == 3 and li['lines'] == 4,
                  f'English headings parsed, last_info={li}'))
text, skills = parse('<h2>About me</h2><p>Hello</p>')
results.append(ok(text == '' and CP.EuropassCVParser.last_info['sections_found'] == 0, 'English profile without read sections is not rejected'))

# ------------------------------------------------------------------ i18n completeness
import i18n
missing = [k for k, v in i18n.METIN.items() if not (isinstance(v, tuple) and len(v) == 2 and all(v))]
results.append(ok(not missing, f'i18n: every key has TR+EN ({len(i18n.METIN)} keys)'))

# ------------------------------------------------------------------ export
import zipfile, io, csv
from disa_aktar import disa_aktar
A.show_results  # noqa
client.get(f'/results/{sid}')
z = zipfile.ZipFile(io.BytesIO(disa_aktar(event_log.all_events(), test_dahil=True)))
ot = list(csv.DictReader(io.StringIO(z.read('oturumlar.csv').decode('utf-8-sig'))))
row = next(r for r in ot if r['session'] == sid)
results.append(ok(row['residence'] == 'OTHER' and row['esc_eligible'] == 'False' and row['consent_version'] == A.CONSENT_VERSION
                  and row['listings_seen'] == '1' and row['votes_after_link'] == '1', 'export: oturumlar.csv has participant_info, consent, interaction summary'))
kis = list(csv.DictReader(io.StringIO(z.read('katilimcilar.csv').decode('utf-8-sig'))))
results.append(ok(any(r['citizenship'] == 'TR' for r in kis), 'export: katilimcilar.csv has citizenship'))
results.append(ok(row['country_first_answer'] == 'yes' and row['country_final_view'] == 'v3' and row['country_changes'] == '4',
                  'export: country question answers in oturumlar.csv'))
results.append(ok(row['first_filter'] == 'ES' and row['filter_changes'] == '4', 'export: filter use in oturumlar.csv'))
gl = list(csv.DictReader(io.StringIO(z.read('gosterilen_ilanlar.csv').decode('utf-8-sig'))))
g0 = next(r for r in gl if r['session'] == sid and r['project_id'] == '1007' and r['section'] == 'top10' and r['view'] == 'v3')
results.append(ok(any(r['session'] == sid and r['filter'] == 'ES' and r['rank'] == '8' and r['overall_rank'] == '9' for r in gl),
                  'export: filtered rows with rank inside the filter and overall_rank'))
results.append(ok(any(r['session'] == sid and r['view'] == 'v3_country' and r['rank'] == '1' and r['country'] == 'TR' for r in gl),
                  'export: v3_country rows kept apart by view'))
results.append(ok(g0['seen'] == 'True' and g0['vote'] == 'positive' and g0['vote_after_link'] == 'True' and g0['lang'] == 'tr',
                  'export: gosterilen_ilanlar.csv has seen / vote_after_link / lang'))

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
