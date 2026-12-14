#!/usr/bin/env python3
"""
EMPOWERING USER CONTROL IN JOB MATCHING SYSTEMS - Web Interface (public release)
Project matching system based on a CV link + user study data collection

Derived from web/app.py. Differences:
- Visits, analysis success/duration, project feedback and the session survey are recorded as events
  (event_log.py; automatic backup to an HF Dataset repository)
- Analyses are queued (one analysis at a time -> stability on a free CPU)
- The S score depends only on the project text, so it is cached across projects
- Project data is read from data/processed; the updated project list is kept in memory
- Admin endpoints (stats, data download, cache clearing, health) are protected with ADMIN_KEY (Basic auth or
  X-Admin-Key header; not in the URL)
- Security review notes: docs/GUVENLIK.md
"""

import os
# Fix the tokenizers parallelism warning
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import sys
import time
import re
import uuid
import hmac
import secrets
import statistics
from collections import deque, defaultdict, Counter
from urllib.parse import urlparse
from pathlib import Path
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, Response, make_response, g
import threading
import pandas as pd
import numpy as np

# Add the project root directory to the path (the parent directory of the web_public folder)
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(Path(__file__).parent))

import event_log
import i18n
import metrics
import docker_compat
import katilimci_bilgisi

from src.utils.config_loader import load_config, get_output_path
from src.utils.logger import setup_logger
from src.pipeline import ProjectPipeline
from src.data_collection.cv_parser import EuropassCVParser, EuropassHeadingLanguageError
from src.skill_extraction.skill_extractor import SkillExtractorModule
from src.skill_extraction.vectorizer import SkillVectorizer
from src.scoring.matching_score import MatchingScoreCalculator
from src.scoring.sincerity_score import SincerityScoreCalculator
from src.scoring.reliability_score import ReliabilityScoreCalculator
from src.scoring.final_ranking import FinalRankingCalculator
from src.scoring.v3_ranker import V3Ranker, VERSION as RANKER_VERSION, detect_language

# Start the Flask app together with the template folder
app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = os.environ.get('FLASK_SECRET_KEY') or uuid.uuid4().hex
ADMIN_KEY = os.environ.get('ADMIN_KEY', '')
# To separate your own trials from the stats: open the site with ?test=1
EUROPASS_PATTERN = re.compile(r'^https://(www\.)?europa\.eu/europass/', re.IGNORECASE)

# Version of the consent / information text the participant agreed to (written to every analysis_started).
# CHANGE IT whenever templates/_kvkk_metni.html or the consent texts in i18n.py change.
CONSENT_VERSION = os.environ.get('CONSENT_VERSION', '2026-12-04')

# Behind the HF Spaces proxy: real client address / https from X-Forwarded-* (one trusted hop)
if os.environ.get('TRUST_PROXY', '1') == '1':
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
                  SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE', '1') == '1',
                  MAX_CONTENT_LENGTH=256 * 1024)       # no request body needs more than a few KB

# Global variables
processing_status = {}
processing_results = {}
session_info = {}          # session_id -> {'visitor', 'test', 'start', ...}
SESSION_TTL_SEC = int(os.environ.get('SESSION_TTL_SEC', 12 * 3600))   # in-memory session data is dropped after this

# Analysis queue: on the free server the models run one analysis at a time
_analysis_lock = threading.Lock()
_queue_lock = threading.Lock()
_pending_sessions = []
MAX_QUEUE = int(os.environ.get('MAX_QUEUE', 25))        # new analyses are refused (503) beyond this
_recent_durations = deque(maxlen=20)                    # compute time of the last analyses (for the wait estimate)

# Prioritise listings written in the CV's language when the CV is not in English (decision 2026-12-04).
LANG_BOOST = os.environ.get('LANG_BOOST', '1') == '1'
# Listings located in a country of the CV's language are moved to the top ONLY when the participant says yes on the
# results page ("Turkish detected - move the listings in Türkiye to the top?"). Codes as in the listings' `country`
# column (Youth Portal uses EL for Greece).
LANG_COUNTRIES = {'tr': ('TR',), 'de': ('DE', 'AT'), 'fr': ('FR', 'BE', 'LU'), 'es': ('ES',), 'it': ('IT',),
                  'pt': ('PT',), 'nl': ('NL', 'BE'), 'pl': ('PL',), 'ro': ('RO',), 'el': ('EL', 'GR', 'CY'),
                  'hr': ('HR',), 'cs': ('CZ',), 'sk': ('SK',), 'sl': ('SI',), 'hu': ('HU',), 'fi': ('FI',),
                  'sv': ('SE',), 'da': ('DK',), 'lt': ('LT',), 'lv': ('LV',), 'et': ('EE',), 'bg': ('BG',)}

# S score cache (project link -> (S, human, context)); the S score is independent of the candidate
_s_cache = None
_s_cache_lock = threading.Lock()
_last_api_check = 0.0
API_CHECK_INTERVAL_SEC = int(os.environ.get('API_CHECK_INTERVAL_SEC', 6 * 3600))

# Cache: project data and models
_cached_projects = None
_cached_models = {}
_cached_api_data = None  # Raw data from the API
_api_cache_file = None   # Cache file path
_config = None
_logger = None

def get_api_cache_file():
    """Return the API cache file path"""
    global _api_cache_file
    if _api_cache_file is None:
        _api_cache_file = project_root / "outputs" / "api_cache.json"
        _api_cache_file.parent.mkdir(parents=True, exist_ok=True)
    return _api_cache_file

def load_api_cache():
    """Load the API cache from disk"""
    import json
    cache_file = get_api_cache_file()
    
    if not cache_file.exists():
        return None
    
    try:
        with open(cache_file, 'r', encoding='utf-8') as f:
            cache_data = json.load(f)
        return cache_data
    except Exception as e:
        if _logger:
            _logger.warning(f"Could not read the API cache file: {e}")
        return None

def save_api_cache(api_data: dict, project_count: int):
    """Save the API data to the cache"""
    import json
    from datetime import datetime
    import hashlib
    
    cache_file = get_api_cache_file()
    
    # Take the hash of the API data (for change detection)
    api_data_str = json.dumps(api_data, sort_keys=True)
    data_hash = hashlib.md5(api_data_str.encode()).hexdigest()
    
    cache_data = {
        'timestamp': datetime.now().isoformat(),
        'project_count': project_count,
        'data_hash': data_hash,
        'api_data': api_data
    }
    
    try:
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, indent=2, ensure_ascii=False)
        if _logger:
            _logger.info(f"✅ API cache saved: {project_count} projects ({cache_file})")
        return True
    except Exception as e:
        if _logger:
            _logger.error(f"API cache kaydedilemedi: {e}")
        return False

def check_api_for_updates():
    """Compare the API data with the cached data and update if they differ"""
    global _cached_api_data, _config, _logger, _last_api_check

    if _config is None:
        _config = load_config()
    if _logger is None:
        _logger = setup_logger()

    # Do not call the API on every analysis on the server: check at most once every API_CHECK_INTERVAL_SEC
    if _cached_api_data is not None and (time.time() - _last_api_check) < API_CHECK_INTERVAL_SEC:
        return False
    _last_api_check = time.time()

    # Load the cache
    cached_data = load_api_cache()
    
    # Fetch data from the API
    try:
        from src.data_collection.youth_portal_scraper import YouthPortalScraper
        scraper = YouthPortalScraper(_config, _logger)
        api_data = scraper.get_project_data_from_api()
        
        if api_data is None:
            _logger.warning("⚠️  Could not fetch data from the API, the cache will be used")
            if cached_data:
                _cached_api_data = cached_data.get('api_data')
            return False
        
        project_count = api_data.get('hits', {}).get('total', {}).get('value', 0)
        
        # If there is no cache, save directly
        if cached_data is None:
            _logger.info("📥 Creating the API cache for the first time...")
            save_api_cache(api_data, project_count)
            _cached_api_data = api_data
            return True
        
        # Hash comparison
        import json
        import hashlib
        api_data_str = json.dumps(api_data, sort_keys=True)
        current_hash = hashlib.md5(api_data_str.encode()).hexdigest()
        cached_hash = cached_data.get('data_hash')
        
        if current_hash != cached_hash:
            _logger.info(f"🔄 Change detected in the API data (cache: {cached_data.get('project_count')}, API: {project_count}), updating...")
            save_api_cache(api_data, project_count)
            _cached_api_data = api_data
            # Note: projects in memory are not deleted; the pipeline already detects and adds new links.
            # (web/app.py deleted the cache here -> every change went back to the old pickle)
            return True
        else:
            _logger.info(f"✅ No change in the API data, using the cache ({project_count} projects)")
            _cached_api_data = cached_data.get('api_data')
            return False
            
    except Exception as e:
        _logger.error(f"API update check error: {e}", exc_info=True)
        # Use the cache on error
        if cached_data:
            _cached_api_data = cached_data.get('api_data')
        return False

def get_cached_projects():
    """Return or load the cached project data (checks CSV and pickle)"""
    global _cached_projects, _cached_api_data, _config, _logger
    
    # Check the API cache on the first load
    if _cached_api_data is None:
        check_api_for_updates()
    
    if _cached_projects is not None:
        return _cached_projects
    
    if _config is None:
        _config = load_config()
    if _logger is None:
        _logger = setup_logger()
    
    from src.utils.config_loader import get_output_path
    
    # Check the CSV file first
    csv_projects_file = get_output_path(_config, 'project_details')
    # Pickle candidates: data/processed (vectorized > with skills), then the old root directory location
    files_cfg = _config['output']['files']
    pickle_candidates = [
        get_output_path(_config, 'projects_with_vectors'),
        get_output_path(_config, 'projects_with_skills'),
        project_root / files_cfg['projects_with_vectors'],
        project_root / files_cfg['projects_with_skills'],
    ]
    ip1_projects_file = next((p for p in pickle_candidates if p.exists()), pickle_candidates[0])

    # Use the pickle file if it exists (more complete)
    if ip1_projects_file.exists():
        try:
            _cached_projects = pd.read_pickle(ip1_projects_file)
            
            # Check and log the presence of skills
            if 'extracted_skills' in _cached_projects.columns:
                skills_count = _cached_projects['extracted_skills'].notna().sum()
                valid_skills = _cached_projects['extracted_skills'].apply(
                    lambda x: isinstance(x, list) and len(x) > 0 if isinstance(x, list) else False
                ).sum()
                _logger.info(f"✅ {len(_cached_projects)} projects loaded from pickle")
                _logger.info(f"   📊 {valid_skills}/{len(_cached_projects)} projects have valid skills (from cache)")
            else:
                _logger.warning(f"⚠️  No skill column in the pickle!")
            
            # Add vectors if they are missing
            if "skill_vectors" not in _cached_projects.columns:
                _logger.info("   No vectors, computing...")
                vectorizer = _get_model('vectorizer')
                _cached_projects = vectorizer.vectorize_dataframe(_cached_projects)
                try:                     # save once, so the vectors are not computed again on the next start
                    _ilan_onbellegini_kaydet(_cached_projects)
                except Exception as e:
                    _logger.warning(f"Could not save the listing cache: {e}")
            else:
                _logger.info("   ✅ Vectors available (from cache)")
            
            return _cached_projects
        except Exception as e:
            _logger.warning(f"Could not read the pickle file: {e}")
    
    # Use the CSV file if it exists
    if csv_projects_file.exists():
        try:
            _cached_projects = pd.read_csv(csv_projects_file, encoding='utf-8-sig')
            _logger.info(f"✅ {len(_cached_projects)} projects loaded from CSV")
            # Extract the skills and compute the vectors
            if 'extracted_skills' not in _cached_projects.columns:
                skill_extractor = _get_model('skill_extractor')
                _cached_projects = skill_extractor.extract_skills_from_dataframe(_cached_projects)
            if "skill_vectors" not in _cached_projects.columns:
                vectorizer = _get_model('vectorizer')
                _cached_projects = vectorizer.vectorize_dataframe(_cached_projects)
            # Save once, so the next start reads skills and vectors from disk instead of computing them again
            try:
                _cached_projects.to_pickle(project_root / files_cfg['projects_with_vectors'])
            except Exception as e:
                _logger.warning(f"Could not save the project cache: {e}")
            return _cached_projects
        except Exception as e:
            _logger.warning(f"Could not read the CSV file: {e}")
    
    return None

def _ilan_onbellegini_kaydet(df):
    """İlan önbelleğini (beceri + vektör) diske yazar; açılışta okunan bütün konumlar güncel kalsın diye
    var olan eski kopyaların da üzerine yazar."""
    files_cfg = _config['output']['files']
    hedefler = {project_root / files_cfg['projects_with_vectors'], project_root / files_cfg['projects_with_skills']}
    hedefler |= {yol for yol in (get_output_path(_config, 'projects_with_vectors'),
                                 get_output_path(_config, 'projects_with_skills')) if yol.exists()}
    for yol in hedefler:
        df.to_pickle(yol)


def ilanlari_esitle():
    """Önbellekteki ilanları API'nin güncel listesiyle eşitler (açılışta ve API değiştiğinde çağrılır):
    portaldan kalkan / başvuru tarihi geçen ilanları siler, YALNIZCA yeni ilanların ayrıntılarını toplu API'den
    indirip becerilerini çıkarır ve vektörlerini hesaplar, sonucu diske yazar. Böylece kullanıcının analizi bu işi
    beklemez. Önbellek hiç yoksa (ilk kurulum) bütün ilanlar burada bir kez işlenir."""
    global _cached_projects
    if not _cached_api_data:
        return
    from src.data_collection.youth_portal_scraper import YouthPortalScraper
    linkler = YouthPortalScraper(_config, _logger).get_project_links(cached_api_data=_cached_api_data)
    if not linkler:                      # API boş/bozuk döndüyse hiçbir şeyi silme
        _logger.warning("⚠️  Listing sync skipped: the API returned no links")
        return
    df = _cached_projects if _cached_projects is not None else pd.DataFrame(columns=['link'])
    kalan = df[df['link'].isin(set(linkler))]
    silinen = len(df) - len(kalan)
    mevcut = set(kalan['link'])
    yeni = [l for l in linkler if l not in mevcut]
    eklenen = 0
    if yeni:
        _logger.info(f"🆕 Listing sync: {len(yeni)} new listings, fetching details in bulk...")
        from src.data_collection.project_detail_api import fetch_details
        df_yeni = fetch_details(_config, _logger, yeni)
        if len(df_yeni) > 0:
            df_yeni = _get_model('skill_extractor').extract_skills_from_dataframe(df_yeni)
            df_yeni = _get_model('vectorizer').vectorize_dataframe(df_yeni)
            kalan = pd.concat([kalan, df_yeni], ignore_index=True) if len(kalan) else df_yeni
            eklenen = len(df_yeni)
    # Başvuru tarihi geçmiş ilanlar da çıkarılır
    if 'application_deadline' in kalan.columns:
        tarih = pd.to_datetime(kalan['application_deadline'], errors='coerce')
        gecmis = tarih.notna() & (tarih < pd.Timestamp.now())
        if gecmis.any():
            silinen += int(gecmis.sum())
            kalan = kalan[~gecmis]
    if silinen or eklenen:
        _cached_projects = kalan.drop_duplicates(subset='link').reset_index(drop=True)
        try:
            _ilan_onbellegini_kaydet(_cached_projects)
        except Exception as e:
            _logger.warning(f"Could not save the listing cache: {e}")
        _logger.info(f"✅ Listing sync: {eklenen} added, {silinen} removed (no longer on the portal or past the "
                     f"deadline), {len(_cached_projects)} listings in the cache")
        if _cached_models.get('v3_ranker') is not None:
            _cached_models['v3_ranker'].prepare(_cached_projects)
    else:
        _logger.info(f"✅ Listing cache is up to date ({len(_cached_projects)} listings)")


def get_cached_models():
    """Load the models lazily (only when needed)"""
    global _cached_models, _config, _logger
    
    if _cached_models:
        return _cached_models
    
    if _config is None:
        _config = load_config()
    if _logger is None:
        _logger = setup_logger()
    
    # Lazy loading: load the models only when needed
    # Set to None at the start; they are loaded on first use
    _cached_models = {
        'vectorizer': None,
        'matching_calc': None,
        'sincerity_calc': None,
        'reliability_calc': None,
        'ranking_calc': None,
        'skill_extractor': None,
        '_config': _config,
        '_logger': _logger
    }
    
    return _cached_models

def _get_model(model_key: str):
    """Load a model lazily"""
    global _cached_models
    
    if _cached_models.get(model_key) is not None:
        return _cached_models[model_key]
    
    _config = _cached_models.get('_config')
    _logger = _cached_models.get('_logger')
    
    if _config is None or _logger is None:
        _config = load_config()
        _logger = setup_logger()
        _cached_models['_config'] = _config
        _cached_models['_logger'] = _logger
    
    # Load the model
    if model_key == 'vectorizer':
        _logger.info("Loading the vectorizer model...")
        _cached_models[model_key] = SkillVectorizer(_config, _logger)
    elif model_key == 'matching_calc':
        _logger.info("Loading the matching calculator...")
        _cached_models[model_key] = MatchingScoreCalculator(_config, _logger)
    elif model_key == 'sincerity_calc':
        _logger.info("Loading the sincerity calculator (this may take a while)...")
        _cached_models[model_key] = SincerityScoreCalculator(_config, _logger)
    elif model_key == 'reliability_calc':
        _logger.info("Loading the reliability calculator...")
        _cached_models[model_key] = ReliabilityScoreCalculator(_config, _logger)
    elif model_key == 'ranking_calc':
        _logger.info("Loading the ranking calculator...")
        _cached_models[model_key] = FinalRankingCalculator(_config, _logger)
    elif model_key == 'v3_ranker':
        _cached_models[model_key] = V3Ranker(_config, _logger, skill_extractor=_get_model('skill_extractor'),
                                             cache_dir=project_root / 'outputs' / 'cache')
    elif model_key == 'skill_extractor':
        _logger.info("Loading the skill extractor...")
        _cached_models[model_key] = SkillExtractorModule(_config, _logger)
    
    return _cached_models[model_key]

def _clean_description(text, max_length=200):
    """Cleans and shortens a description text"""
    if not text or not isinstance(text, str):
        return ''
    
    import re
    
    # Do the basic cleaning first
    cleaned = _clean_language_codes(text)
    
    # Extra cleaning: if the title and description are mixed up, find the first sentence
    # If the description is very short or looks like a title, find the first real sentence
    
    # Find the first sentence (ending with a period, question mark or exclamation mark)
    sentences = re.split(r'[.!?]+\s+', cleaned)
    if len(sentences) > 1:
        # Find the first meaningful sentence (at least 20 characters)
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) > 20 and not sentence.lower().startswith(('apply', 'share', 'sign', 'join', 'activity', 'deadline')):
                cleaned = sentence
                break
    
    # Truncate to the maximum length, cutting at a word boundary
    if len(cleaned) > max_length:
        truncated = cleaned[:max_length - 3]
        last_space = truncated.rfind(' ')
        if last_space > max_length * 0.7:  # Keep at least 70%
            return truncated[:last_space] + '...'
        return truncated + '...'
    
    return cleaned

def _clean_language_codes(text):
    """Removes language codes and unnecessary characters from a text, splits merged words, removes page texts and produces clean sentences"""
    if not text or not isinstance(text, str):
        return text if text else ''
    
    import re
    
    # 0. Remove page texts (such as Apply, Share this page, Sign in/Join)
    page_ui_texts = [
        r'\bApply\b', r'\bShare this page\b', r'\bSign in\s*/?\s*Join\b', 
        r'\bSign in\b', r'\bJoin the Corps\b', r'\bJoin\b.*Corps',
        r'\bLooking for participants\b', r'\bActivity dates\b', r'\bActivity location\b',
        r'\bActivity type\b', r'\bActivity topics\b', r'\bDeadline for applications\b',
        r'\bNo application deadline\b', r'\bPlease explain\b.*\bbox below\b',
        r'\bThe feedback collection\b.*\banonymous\b', r'\bPlease do not submit\b',
        r'\bDiscover more\b.*\boneuropa\.eu\b', r'\bIn order to check\b.*\bSign In\b'
    ]
    for pattern in page_ui_texts:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    
    # 0.5. Remove broken characters (isolated characters such as Ų, ų)
    text = re.sub(r'[ŲųŪūŮůŰűŲųŴŵŶŷŸŹźŻżŽžſ]+', '', text)
    # Isolated single-character Unicode characters (not regular letters)
    text = re.sub(r'\b[^\w\s]\s+', '', text)  # Isolated special characters at the start of a word
    text = re.sub(r'\s+[^\w\s]\b', '', text)  # Isolated special characters at the end of a word
    
    # 1. Remove language codes and the characters attached to them
    # Patterns such as BGбългарскиCSčeština (2-3 letter code + non-ASCII characters)
    text = re.sub(r'[A-Z]{2,3}[а-яА-ЯёЁa-záčďéěíňóřšťúůýžàáâãäåæ\u00e7èéêëìíîïðñòóôõ\u00f6øùúû\u00fcýþÿ\u0131\u011f\u015f\u00fc\u00f6\u00e7ąćęłńóśźżăî\u015fț]+', '', text)
    
    # Abbreviations such as DEL, EL + Greek characters (ελληνικά)
    text = re.sub(r'[A-Z]{2,3}[ελληνικάα-ωΑ-Ω]+', '', text)
    
    # Repeated upper-case codes (BGCSDADE...) - these are usually language selectors
    text = re.sub(r'\b[A-Z]{2,10}\b(?=[а-яА-ЯёЁa-záčďéěíňóřšťúůýžελληνικάα-ωΑ-Ωăî\u015fț])', '', text)
    
    # 1.5. Remove isolated upper-case codes (such as VZW, NGO, ESC - but these can be meaningful in context, be careful)
    # Remove only those at word boundaries surrounded by spaces
    text = re.sub(r'\s+[A-Z]{2,5}\s+', ' ', text)  # Isolated codes in the middle
    
    # 2. Unnecessary characters and codes left at the start/end
    text = re.sub(r'^[A-Z]{2,10}\s+', '', text)  # Upper-case codes at the start
    text = re.sub(r'\s+[A-Z]{2,10}$', '', text)  # Upper-case codes at the end
    text = re.sub(r'^[^\w]+\s*', '', text)  # Special characters at the start
    text = re.sub(r'\s*[^\w]+$', '', text)  # Special characters at the end
    
    # 3. Split merged words (camelCase, PascalCase and special cases)
    # First split merged capitalized words (e.g. "BordersGiosef" -> "Borders Giosef")
    text = re.sub(r'([A-Z][a-z]+)([A-Z][a-z]+)', r'\1 \2', text)
    # Add a space when an upper-case letter follows a lower-case letter (Descriptionvzw -> Description vzw)
    text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
    # Add a space after single-letter words (such as A, I) (but keep abbreviations such as "AI", "IT")
    text = re.sub(r'\b([A-Z])([A-Z][a-z]{2,})', r'\1 \2', text)
    
    # 3.5. Special merged cases (such as Descriptionvzw, ApplyDescription)
    # Split merged texts that follow words such as Description, Apply
    text = re.sub(r'\b(Description|Apply|Share|Sign|Join|Activity|Deadline|Looking)([A-Z][a-z]+)', r'\1 \2', text, flags=re.IGNORECASE)
    text = re.sub(r'\b(Description|Apply|Share|Sign|Join|Activity|Deadline|Looking)([a-z]{3,})', r'\1 \2', text, flags=re.IGNORECASE)
    
    # 4. Remove extra whitespace and unnecessary characters
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'^\s+|\s+$', '', text)  # Whitespace at the start/end
    
    # 5. Remove isolated single letters and special characters left at the start (such as E, D, L, Ų)
    text = re.sub(r'^[A-ZŲŪŮŰŴŶŸŹŻŽſ]\s+', '', text)
    
    # 6. Capitalize the start of the sentence (if it starts with a lower-case letter)
    if text and len(text) > 0:
        if text[0].islower():
            text = text[0].upper() + text[1:] if len(text) > 1 else text.upper()
        # If it starts with a broken character, remove it
        elif ord(text[0]) > 127 and text[0] not in 'ÀÁÂÃÄÅÆ\u00c7ÈÉÊËÌÍÎÏÐÑÒÓÔÕ\u00d6ØÙÚÛ\u00dcÝÞßàáâãäåæ\u00e7èéêëìíîïðñòóôõ\u00f6øùúû\u00fcýþ':
            # If it is not a regular Unicode character, start from the second character
            if len(text) > 1:
                text = text[1:].strip()
                if text and text[0].islower():
                    text = text[0].upper() + text[1:] if len(text) > 1 else text.upper()
    
    return text.strip()

def _get_project_title(row):
    """Gets the project title (derives it from the description if project_name is missing)"""
    import re
    
    # Check project_name first (clean it if present)
    title = row.get('project_name')
    if title and str(title).strip() and str(title) != 'Project title not found':
        cleaned_title = _clean_language_codes(str(title).strip())
        # Use the cleaned title if it is meaningful (at least 5 characters)
        if len(cleaned_title) > 5:
            # Maximum 150 characters, do not cut the end of a sentence
            if len(cleaned_title) > 150:
                # Do not cut the last word, take up to the nearest space
                truncated = cleaned_title[:147]
                last_space = truncated.rfind(' ')
                if last_space > 100:  # Take at least 100 characters
                    return truncated[:last_space] + '...'
                return cleaned_title[:150]
            return cleaned_title
    
    # Take the first meaningful line from the description
    description = str(row.get('full_description', ''))
    if description:
        # Clean the full description first
        clean_desc = _clean_language_codes(description)
        
        # Take the first line
        first_line = clean_desc.split('\n')[0].strip()
        
        # Find the first meaningful sentence (ending with punctuation or 50+ characters)
        # Use the cleaned line if it is meaningful (more than 20 characters)
        if len(first_line) > 20:
            # Maximum 150 characters, do not cut the end of a sentence
            if len(first_line) > 150:
                truncated = first_line[:147]
                last_space = truncated.rfind(' ')
                if last_space > 100:
                    return truncated[:last_space] + '...'
                return first_line[:150]
            return first_line
        
        # Otherwise take the first meaningful part of the cleaned description
        if len(clean_desc) > 20:
            if len(clean_desc) > 150:
                truncated = clean_desc[:147]
                last_space = truncated.rfind(' ')
                if last_space > 100:
                    return truncated[:last_space] + '...'
                return clean_desc[:150]
            return clean_desc
    
    return 'No project title'

def _s_cache_file():
    return project_root / "outputs" / "s_score_cache.pkl"


def _load_s_cache():
    """Loads the S score cache from disk (and from the IP3 output if present)."""
    global _s_cache
    if _s_cache is not None:
        return _s_cache
    _s_cache = {}
    sources = [_s_cache_file()]
    try:
        sources.append(get_output_path(_config, 'sincerity_scores'))
    except Exception:
        pass
    for source in sources:
        try:
            if source.exists():
                df = pd.read_pickle(source)
                if isinstance(df, dict):
                    for k, v in df.items():
                        _s_cache.setdefault(k, v)
                elif {'link', 'S_Score'}.issubset(df.columns):
                    for _, r in df[df['S_Score'].notna()].iterrows():
                        _s_cache.setdefault(r['link'], (r['S_Score'], r.get('Human_Score'), r.get('Context_Score')))
        except Exception as e:
            if _logger:
                _logger.warning(f"Could not read the S score cache ({source}): {e}")
    if _logger:
        _logger.info(f"📦 S score cache: {len(_s_cache)} projects")
    return _s_cache


def _apply_s_scores(df_projects: pd.DataFrame) -> pd.DataFrame:
    """Computes the S score only for projects not in the cache (the S score is independent of the candidate)."""
    sincerity_calc = _get_model('sincerity_calc')
    if 'link' not in df_projects.columns or df_projects['link'].isna().any():
        return sincerity_calc.calculate_all_scores(df_projects, calculate_all=True)

    with _s_cache_lock:
        cache = _load_s_cache()
        missing = df_projects[~df_projects['link'].isin(cache.keys())]
        if len(missing) > 0:
            _logger.info(f"IP3: computing the S score for {len(missing)} new projects ({len(df_projects) - len(missing)} from the cache)")
            computed = sincerity_calc.calculate_all_scores(missing.copy(), calculate_all=True)
            for _, r in computed.iterrows():
                cache[r['link']] = (r.get('S_Score'), r.get('Human_Score'), r.get('Context_Score'))
            try:
                _s_cache_file().parent.mkdir(parents=True, exist_ok=True)
                pd.to_pickle(dict(cache), _s_cache_file())
            except Exception as e:
                _logger.warning(f"Could not save the S score cache: {e}")
        else:
            _logger.info(f"IP3: the S score of all {len(df_projects)} projects was taken from the cache")

    df = df_projects.copy()
    df['S_Score'] = df['link'].map(lambda l: cache[l][0])
    df['Human_Score'] = df['link'].map(lambda l: cache[l][1])
    df['Context_Score'] = df['link'].map(lambda l: cache[l][2])
    return df


def _wait_estimate(ahead: int):
    """Seconds until this analysis is likely finished: (analyses ahead + own) x median recent compute time.
    None until at least one analysis has finished on this server."""
    if not _recent_durations:
        return None
    med = statistics.median(_recent_durations)
    return int(round((ahead + 1) * med))


def _language_boost(df, cv_lang):
    """Stable partition: listings written in the CV's language first (order inside each group kept).
    Returns (df, number of listings moved to the front)."""
    if not LANG_BOOST or cv_lang in (None, 'en', 'unknown') or 'lang' not in df.columns:
        return df, 0
    first = df['lang'] == cv_lang
    out = pd.concat([df[first], df[~first]]).reset_index(drop=True)
    return out, int(first.sum())


def _country_boost(df, cv_lang):
    """Stable partition: listings located in a country of the CV's language first (only on the participant's
    request). Returns (df, number moved, country codes)."""
    codes = LANG_COUNTRIES.get(cv_lang)
    if not codes or 'country' not in df.columns:
        return df, 0, ()
    first = df['country'].astype(str).str.upper().isin(codes)
    out = pd.concat([df[first], df[~first]]).reset_index(drop=True)
    return out, int(first.sum()), codes


def _demote_previous(df, onceki_oylar):
    """Returning participant: listings marked 👎 in an earlier visit go to the end (order among them kept)."""
    if onceki_oylar and 'link' in df.columns:
        asagi = df['link'].map(lambda l: onceki_oylar.get(l) == 'negative')
        return pd.concat([df[~asagi], df[asagi]]).reset_index(drop=True), int(asagi.sum())
    return df, 0


def _full_listing(df_final, onceki_oylar):
    """Every ranked listing in order as a light dict (title, short description, scores, skills) plus the fields
    logged in results_shown under '_log'. Kept per session so that views (v3 / v3_country) and the country filter
    can be built without running the ranker again."""
    out = []
    for idx, row in df_final.iterrows():
        try:
            link = row.get('link', '')
            project_id = _safe_id(link.split('/')[-1].split('_')[0] if link else str(idx))
            country = str(row.get('country') or '').upper() or None
            out.append({
                'rank': idx + 1,
                'overall_rank': idx + 1,
                'project_id': project_id,
                'link': link,
                'country': country,
                'title': _get_project_title(row),
                'description': _clean_description(str(row.get('full_description', ''))),
                'm_score': round(float(row.get('M_Score', 0)), 2),
                's_score': round(float(row.get('S_Score')), 2) if pd.notna(row.get('S_Score')) else None,
                'r_score': round(float(row.get('R_Score', 0)), 2),
                'final_score': round(float(row.get('Fair_Score', 0)), 2),
                'skills': list(row.get('skills_v3') or [])[:5],
                'previous_vote': onceki_oylar.get(link) if onceki_oylar else None,
                '_log': {'v3_rank': _int_or_none(row.get('v3_rank')), 'lang': row.get('lang'), **_skorlar(row)},
            })
        except Exception as e:
            _logger.warning(f"Error preparing the result for project {idx}: {e}")
    return out


def _shown_lists(full, countries=()):
    """(top 10, first 100, results_shown entries) for a view, optionally only listings in `countries`.
    With a filter, 'rank' is the position inside the filtered list and 'overall_rank' the position in the view."""
    items = [x for x in full if x['country'] in countries] if countries else full
    shown = []
    for i, x in enumerate(items[:100]):
        y = {k: v for k, v in x.items() if k != '_log'}
        y['rank'] = i + 1
        shown.append(y)
    gosterilen = []
    for section, part in (('top10', shown[:10]), ('all_relevant', shown)):
        for y, x in zip(part, items):
            gosterilen.append({'section': section, 'rank': y['rank'], 'overall_rank': x['overall_rank'],
                               'project_id': y['project_id'], 'link': y['link'], 'previous_vote': y['previous_vote'],
                               'country': y['country'], **x['_log']})
    return shown[:10], shown, gosterilen


def _apply_view(res, view, countries):
    """Puts the requested view (+ country filter) into the session's result; returns the results_shown entries."""
    top, all_rel, gosterilen = _shown_lists(res['_all'][view], countries)
    res.update(top_projects=top, all_relevant_projects=all_rel, view=view, filter=list(countries))
    return gosterilen


def _log_shown_once(session_id, res, gosterilen, trigger):
    """results_shown once per distinct (view, filter) the participant actually got on screen."""
    info = session_info.setdefault(session_id, {})
    key = (res.get('view', 'v3'), tuple(res.get('filter') or ()))
    seen = info.setdefault('shown_logged', {('v3', ())})
    if key in seen:
        return
    seen.add(key)
    event_log.save('results_shown', listings=gosterilen, listings_count=len(gosterilen), view=key[0],
                   filter=list(key[1]), trigger=trigger, scoring=res.get('scoring'), **_session_common(session_id))


def run_pipeline_with_cv_url(cv_url: str, session_id: str):
    """Wrapper for the queue + timing + event logging."""
    info = session_info.get(session_id, {})
    common = {'session': session_id, 'visitor': info.get('visitor'), 'test': info.get('test', False)}

    # Timing is split so that waiting is never counted as the participant's search time:
    #   queue_wait_sec  submit -> the analysis lock is acquired (queue + model warm-up)
    #   analysis_sec    pure compute time of this analysis
    #   total_sec       submit -> analysis finished (what the participant waited before the results page)
    # The search time starts at results_viewed / page_opened on the results page (see docs/VERI_SOZLUGU.md).
    submitted = info.get('start') or time.time()
    with _queue_lock:
        _pending_sessions.append(session_id)
    try:
        # Wait in the queue
        while not _analysis_lock.acquire(timeout=2):
            with _queue_lock:
                ahead = _pending_sessions.index(session_id) if session_id in _pending_sessions else 0
            message = ('The server is getting ready (models are being loaded into memory, this may take a few minutes)...'
                     if _warmup_running else f'Waiting in the queue ({ahead + 1} analyses ahead of you)...')
            processing_status[session_id].update({'status': 'queued', 'message': message, 'progress': 0,
                                                  'queue_position': ahead + 1,
                                                  'eta_sec': _wait_estimate(ahead + 1)})
        with _queue_lock:
            if session_id in _pending_sessions:
                _pending_sessions.remove(session_id)
        processing_status[session_id].pop('queue_position', None)
        processing_status[session_id]['eta_sec'] = _wait_estimate(0)

        start = time.time()
        queue_wait = round(start - submitted, 1)
        try:
            _run_pipeline_core(cv_url, session_id)
        finally:
            _analysis_lock.release()
        end = time.time()
        sure = round(end - start, 1)
        timing = {'duration_sec': sure, 'analysis_sec': sure, 'queue_wait_sec': queue_wait,
                  'total_sec': round(end - submitted, 1)}
        parse = dict(EuropassCVParser.last_info or {})

        status = processing_status.get(session_id, {})
        if status.get('status') == 'completed':
            _recent_durations.append(sure)
            result = processing_results.get(session_id, {})
            event_log.save(
                'analysis_completed', **timing,
                total_projects=result.get('total_projects'),
                relevant_project=len(result.get('all_relevant_projects', []) or []),
                demoted=result.get('demoted_count', 0),
                liked_before=result.get('liked_before_count', 0),
                scoring=result.get('scoring'),
                cv_lang=result.get('cv_lang'),
                lang_boost=result.get('lang_boost'),
                lang_boosted_count=result.get('lang_boosted_count', 0),
                cv_parse=parse,
                **common)
        elif status.get('status') == 'rejected':
            event_log.save('cv_rejected', reason=status.get('reason'), cv_parse=parse, **timing, **common)
        else:
            event_log.save(
                'analysis_error', **timing,
                stage=status.get('last_stage', '?'),
                error_type=status.get('error_type', '?'),
                cv_parse=parse,
                **common)
    except Exception as e:
        event_log.save('analysis_error', stage='queue', error_type=type(e).__name__, **common)
        processing_status[session_id] = {'status': 'error', 'message': 'An error occurred during the analysis.',
                                         'progress': 0}
    finally:
        with _queue_lock:
            if session_id in _pending_sessions:
                _pending_sessions.remove(session_id)
        # Each session gets a new session_id, so the checkpoint is never reused;
        # it is deleted so that ~50 MB does not pile up on the server disk for every analysis.
        try:
            (project_root / "outputs" / "checkpoints" / f"checkpoint_{session_id}.pkl").unlink(missing_ok=True)
        except Exception:
            pass


def _run_pipeline_core(cv_url: str, session_id: str):
    """Runs the pipeline with a CV URL (optimized version)"""
    global _config, _logger, _cached_projects

    # Make sure the session ID is in processing_status
    if session_id not in processing_status:
        processing_status[session_id] = {
            'status': 'processing',
            'message': 'Starting...',
            'progress': 5
        }
    
    try:
        # Update the status
        processing_status[session_id].update({
            'status': 'processing',
            'message': 'Starting...',
            'progress': 5
        })
        
        # Load the config and logger
        if _config is None:
            _config = load_config()
        if _logger is None:
            _logger = setup_logger()
        
        # ✅ RESUME: checkpoint check - resume from where it stopped
        checkpoint_dir = project_root / "outputs" / "checkpoints"
        checkpoint_file = checkpoint_dir / f"checkpoint_{session_id}.pkl"
        
        skip_to_ip3 = False
        if checkpoint_file.exists():
            try:
                import pickle
                _logger.info(f"🔄 Checkpoint found, resuming from where it stopped: {checkpoint_file}")
                
                with open(checkpoint_file, 'rb') as f:
                    checkpoint_data = pickle.load(f)
                
                df_projects = checkpoint_data['df_projects']
                candidate_vectors = checkpoint_data['candidate_vectors']
                cv_text = checkpoint_data['cv_text']
                candidate_skills = checkpoint_data['candidate_skills']
                checkpoint_stage = checkpoint_data.get('checkpoint_stage', 'IP2_COMPLETED')
                
                _logger.info(f"✅ Checkpoint loaded: Stage={checkpoint_stage}, project count={len(df_projects)}")
                _logger.info(f"   Skipping IP1 and IP2, resuming from stage {checkpoint_stage}...")
                
                # IP1 and IP2 skipped, continue from IP3
                processing_status[session_id]['message'] = 'Checkpoint loaded, resuming from IP3...'
                processing_status[session_id]['progress'] = 70
                
                # Delete the checkpoint (used once)
                checkpoint_file.unlink()
                _logger.info(f"🗑️  Checkpoint used and deleted: {checkpoint_file}")
                
                # Go to IP3 (jump to the IP3 code below)
                skip_to_ip3 = True
                
            except Exception as e:
                _logger.warning(f"⚠️  Could not load the checkpoint: {e}, continuing with the normal pipeline")
                skip_to_ip3 = False
        
        if not skip_to_ip3:
            # Normal pipeline - start from IP1
            # Cache the models
            processing_status[session_id]['message'] = (
                'Your previous data was found and is being loaded...'
                if session_info.get(session_id, {}).get('onceki_cv') else 'Loading models...')
            processing_status[session_id]['progress'] = 10
            models = get_cached_models()
            
            # Check the cached project data and the API
            processing_status[session_id]['message'] = 'Checking project data and the API...'
            processing_status[session_id]['progress'] = 15
            # API check (at most every API_CHECK_INTERVAL_SEC); if the list changed, sync the cache first
            get_cached_projects()
            if check_api_for_updates():
                processing_status[session_id]['message'] = 'Checking project data and the API...'
                ilanlari_esitle()
            df_projects = get_cached_projects()
            
            if df_projects is None:
                # No project data, run the full pipeline (cache-aware)
                processing_status[session_id]['message'] = 'Checking project data (existing data will be loaded from the cache)...'
                processing_status[session_id]['progress'] = 20
                pipeline = ProjectPipeline()
                pipeline.config['data_sources']['europass_cv']['url'] = cv_url
                _onceki_cv = session_info.get(session_id, {}).get('onceki_cv')
                if _onceki_cv:      # returning participant: stored masked CV text instead of the Europass page
                    pipeline.config['_cv_text_override'] = _onceki_cv
                    processing_status[session_id]['message'] = 'Your previous CV was loaded; comparing it with the current listings...'
                # Pass the cached API data to the pipeline
                if _cached_api_data:
                    pipeline.config['_cached_api_data'] = _cached_api_data
                df_projects, candidate_vectors, cv_text, candidate_skills = pipeline.run_ip1_data_collection()

                # Update the cache
                _cached_projects = df_projects
            else:
                # Project data exists, give the preloaded projects to the pipeline
                # If skills and vectors exist, the pipeline only parses the CV
                _logger.info(f"🔍 get_cached_projects() returned: {len(df_projects)} projects")
                if 'extracted_skills' in df_projects.columns:
                    skills_count = df_projects['extracted_skills'].notna().sum()
                    _logger.info(f"   📊 {skills_count}/{len(df_projects)} projects have a skill column")
                if 'skill_vectors' in df_projects.columns:
                    vectors_count = df_projects['skill_vectors'].notna().sum()
                    _logger.info(f"   📊 {vectors_count}/{len(df_projects)} projects have a vector column")
                
                processing_status[session_id]['message'] = 'Project data loaded from the cache, analyzing the CV...'
                processing_status[session_id]['progress'] = 20
                pipeline = ProjectPipeline()
                pipeline.config['data_sources']['europass_cv']['url'] = cv_url
                _onceki_cv = session_info.get(session_id, {}).get('onceki_cv')
                if _onceki_cv:      # returning participant: stored masked CV text instead of the Europass page
                    pipeline.config['_cv_text_override'] = _onceki_cv
                    processing_status[session_id]['message'] = 'Your previous CV was loaded; comparing it with the current listings...'
                # Pass the cached API data to the pipeline
                if _cached_api_data:
                    pipeline.config['_cached_api_data'] = _cached_api_data
                _logger.info(f"🚀 Passing preloaded_projects to the pipeline: {len(df_projects)} projects")
                df_projects, candidate_vectors, cv_text, candidate_skills = pipeline.run_ip1_data_collection(preloaded_projects=df_projects)
                # Keep the list updated with new / expired projects in memory
                # (so that later users do not download the same new projects again)
                _cached_projects = df_projects
            # Note: the preloaded_projects check is now done inside the pipeline
            # If the projects were loaded from the cache and skills/vectors exist,
            # the pipeline only parses the CV and skips skill extraction/vectorization
            
            # IP1 completed, the projects were saved to file
            # Now moving on to IP2
            _logger.info("✅ IP1 completed! Projects saved to file. Moving on to IP2...")

            # Masked CV text into the research data (covered by the main consent; not re-saved on reuse)
            # (built by hand: _session_common() needs a request context, and this runs in the analysis thread)
            _info = session_info.get(session_id, {})
            if _info.get('cv_rizasi'):
                try:
                    from cv_maskele import cv_maskele
                    maskeli, sayilar = cv_maskele(cv_text, nlp=_get_model('skill_extractor').nlp)
                    event_log.save('cv_text', text=maskeli, masked=sayilar, session=session_id,
                                   visitor=_info.get('visitor'), test=_info.get('test', False))
                except Exception as e:
                    _logger.warning(f"CV masking skipped: {type(e).__name__}")   # the message may contain CV text
            
        # Scoring: corrected ranker (paper v3 without the letter score, F_v3_noL) - src/scoring/v3_ranker.py
        _ASAMA = {'match': 'v3: matching skills...', 'evidence': 'v3: checking CV evidence...',
                  'rank': 'v3: final ranking...'}

        def _ilerleme(oran, asama):          # oran 0..1 over the whole scoring -> progress 40..95 %
            processing_status[session_id]['message'] = _ASAMA[asama]
            processing_status[session_id]['progress'] = int(40 + 55 * oran)

        ranker = _get_model('v3_ranker')
        df_final = ranker.rank(df_projects, cv_text, progress=_ilerleme)

        # CV language (same stopword detector as for the listings). Non-English CV: listings written in that
        # language go to the top and the results page shows a warning (decision 2026-12-04).
        cv_lang = detect_language(cv_text, ranker.stops)
        df_final, lang_boosted = _language_boost(df_final, cv_lang)
        lang_boost = cv_lang not in ('en', 'unknown') and LANG_BOOST

        processing_status[session_id]['message'] = 'Preparing the results...'
        processing_status[session_id]['progress'] = 96

        # Prepare the results (set the status even on error)
        try:
            results = {
                'total_projects': len(df_final),
                'top_projects': [],
                'cv_lang': cv_lang,
                'cv_lang_name': i18n.dil_adi(cv_lang, session_info.get(session_id, {}).get('dil') or 'en'),
                'lang_boost': lang_boost,
                'lang_boosted_count': lang_boosted,
            }
            
            # Returning participant: listings marked 👎 in an earlier visit go to the end of the list
            # (order among them is kept); 👍 ones stay where the ranker put them and are only flagged.
            info = session_info.get(session_id, {})
            onceki_oylar = _kod_onceki_oylari(info.get('kod'), test=info.get('test', False), simdiki_oturum=session_id)
            df_shown, demoted = _demote_previous(df_final, onceki_oylar)
            if onceki_oylar:
                results['demoted_count'] = demoted
                results['liked_before_count'] = int(df_shown['link'].map(lambda l: onceki_oylar.get(l) == 'positive').sum())
            results['_all'] = {'v3': _full_listing(df_shown, onceki_oylar)}
            gosterilen = _apply_view(results, 'v3', ())

            # Countries present in the ranked list (for the "country I want to go to" filter): [(code, count)]
            cnt = Counter(x['country'] for x in results['_all']['v3'] if x['country'])
            results['countries_available'] = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))

            # Non-English CV: prepare the order with the listings in a country of that language first; it is shown
            # only if the participant says yes on the results page (/api/country-boost)
            results['country_prompt'] = False
            if lang_boost:
                df_c, n_c, codes = _country_boost(df_final, cv_lang)
                if n_c:
                    df_c, _ = _demote_previous(df_c, onceki_oylar)
                    results['_all']['v3_country'] = _full_listing(df_c, onceki_oylar)
                    results.update(country_prompt=True, country_codes=list(codes), country_count=n_c,
                                   country_choice=None)

            # Statistics
            results['stats'] = {
                'm_score': {
                    'min': round(float(df_final['M_Score'].min()), 2),
                    'max': round(float(df_final['M_Score'].max()), 2),
                    'avg': round(float(df_final['M_Score'].mean()), 2)
                },
                's_score': {
                    'min': round(float(df_final['S_Score'].min()), 2) if pd.notna(df_final['S_Score'].min()) else None,
                    'max': round(float(df_final['S_Score'].max()), 2) if pd.notna(df_final['S_Score'].max()) else None,
                    'avg': round(float(df_final['S_Score'].mean()), 2) if pd.notna(df_final['S_Score'].mean()) else None
                },
                'r_score': {
                    'min': round(float(df_final['R_Score'].min()), 2),
                    'max': round(float(df_final['R_Score'].max()), 2),
                    'avg': round(float(df_final['R_Score'].mean()), 2)
                },
                'final_score': {
                    'min': round(float(df_final['Fair_Score'].min()), 2),
                    'max': round(float(df_final['Fair_Score'].max()), 2),
                    'avg': round(float(df_final['Fair_Score'].mean()), 2)
                }
            }
            
            results['scoring'] = RANKER_VERSION + ('+langboost' if lang_boost and lang_boosted else '')
            processing_results[session_id] = results
            # Not logged yet: results_shown is written when the participant first opens the results page
            # (show_results), so a list that was never seen is not recorded as shown
            session_info.setdefault(session_id, {})['gosterilen'] = gosterilen
        except Exception as e:
            _logger.error(f"Result preparation error: {e}", exc_info=True)
            # The results could not be prepared but the pipeline completed; return a simple result
            processing_results[session_id] = {
                'total_projects': len(df_final),
                'top_projects': [],
                'stats': {},
                'warning': 'The results could not be fully prepared, but the analysis completed.'
            }
        
        # ALWAYS set the status (whether or not the results were prepared)
        processing_status[session_id]['status'] = 'completed'
        processing_status[session_id]['message'] = 'Completed!'
        processing_status[session_id]['progress'] = 100
        _logger.info(f"✅ Pipeline completed successfully (session: {session_id}, project count: {len(df_final)})")
        
    except EuropassHeadingLanguageError as e:
        # Deliberate stop: the profile's headings are not English, so the CV cannot be read correctly.
        # No list is produced (a near-empty CV would give a misleading ranking); the page explains what to do.
        _logger.warning(f"CV rejected (session: {session_id}): {e}")
        processing_status.setdefault(session_id, {}).update({
            'status': 'rejected', 'reason': 'europass_headings_not_english',
            'message': 'Europass headings are not in English.', 'progress': 0})
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        _logger.error(f"❌ Pipeline error (session: {session_id}): {error_trace}")
        last_stage = processing_status.get(session_id, {}).get('message', '?')

        # The exception text is NOT shown to the participant (it may contain internal paths or parts of the input)
        processing_status.setdefault(session_id, {}).update({
            'status': 'error',
            'message': 'An error occurred during the analysis.',
            'progress': 0
        })
        # For the event log: at which stage and what kind of error (the message may contain personal data and is not stored)
        processing_status[session_id]['last_stage'] = last_stage
        processing_status[session_id]['error_type'] = type(e).__name__
    finally:
        # Make sure the status is set in every case
        if session_id in processing_status:
            final_status = processing_status[session_id].get('status', 'unknown')
            _logger.info(f"🔍 Final status check (session: {session_id}): {final_status}, progress: {processing_status[session_id].get('progress', 0)}")
            
            # If the status is still 'processing' or 'queued' and progress is 95+, it probably completed but the status was not set
            if final_status in ['processing', 'queued'] and processing_status[session_id].get('progress', 0) >= 95:
                _logger.warning(f"⚠️  Status not marked as 'completed' but progress is 95%+. Fixing...")
                processing_status[session_id]['status'] = 'completed'
                processing_status[session_id]['message'] = 'Completed! (automatic correction)'
                processing_status[session_id]['progress'] = 100


VISITOR_COOKIE = 'fp_visitor'
TEST_CEREZI = 'fp_test'
COOKIE_LIFETIME = 365 * 24 * 3600

# Participant code: random, derived from nothing about the person. Links a person's visits
# (same A/B group, "returning" analysis) and is used for deletion requests.
KOD_COOKIE = 'fp_kod'
KOD_ALFABE = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'          # no look-alikes such as 0/O, 1/I
KOD_RE = re.compile(r'^[A-HJ-NP-Z2-9]{3}-[A-HJ-NP-Z2-9]{3}$')
YAS_ARALIKLARI = {'18-20', '21-24', '25-27', '28-30', '31+'}     # 31+: still a participant, not ESC-eligible
CINSIYETLER = {'female', 'male', 'other'}


def _safe_id(s):
    """Listing id as used in HTML/JS (data attributes, onclick): letters, digits, '-' and '_' only."""
    return re.sub(r'[^0-9A-Za-z_-]', '', str(s))[:64] or 'x'


def _int_or_none(v):
    try:
        return int(v) if v is not None and pd.notna(v) else None
    except (TypeError, ValueError):
        return None


def _kod_bilgi_verdi_mi(kod, test=False):
    """True if this participant code already answered the waiting-time questions in an earlier session."""
    if not KOD_RE.match(kod or ''):
        return False
    return any(e.get('kind') == 'participant_info' and e.get('participant_code') == kod
               and bool(e.get('test')) == bool(test) for e in event_log.all_events())


def _kod_uret():
    s = ''.join(secrets.choice(KOD_ALFABE) for _ in range(6))
    return f'{s[:3]}-{s[3:]}'


def _kod_gecmisi(kod, test=False):
    """(number of earlier analyses with this code, first such event).
    Real and test sessions are kept apart: a test session only finds test sessions and vice versa."""
    if not KOD_RE.match(kod or ''):
        return 0, None
    olaylar = sorted((e for e in event_log.all_events()
                      if e.get('kind') == 'analysis_started' and e.get('participant_code') == kod
                      and bool(e.get('test')) == bool(test)), key=lambda e: e.get('time', ''))
    return len(olaylar), (olaylar[0] if olaylar else None)


def _kod_son_cv_metni(kod, test=False):
    """The most recent masked CV text saved for this participant code (None if they never allowed it)."""
    if not KOD_RE.match(kod or ''):
        return None
    olaylar = event_log.all_events()
    oturumlar = {e.get('session') for e in olaylar
                 if e.get('kind') == 'analysis_started' and e.get('participant_code') == kod
                 and bool(e.get('test')) == bool(test)}
    metinler = sorted((e for e in olaylar if e.get('kind') == 'cv_text' and e.get('session') in oturumlar
                       and e.get('text')), key=lambda e: e.get('time', ''))
    return metinler[-1]['text'] if metinler else None


def _kod_onceki_oylari(kod, test=False, simdiki_oturum=None):
    """Latest 👍/👎 per listing link from this participant's EARLIER sessions: {link: 'positive'|'negative'}.
    Used only on the server to re-order the new list; never sent to the browser as such."""
    if not KOD_RE.match(kod or ''):
        return {}
    olaylar = event_log.all_events()
    oturumlar = {e.get('session') for e in olaylar
                 if e.get('kind') == 'analysis_started' and e.get('participant_code') == kod
                 and bool(e.get('test')) == bool(test)} - {simdiki_oturum}
    oylar = {}
    for e in sorted((e for e in olaylar if e.get('kind') == 'project_feedback' and e.get('session') in oturumlar),
                    key=lambda e: e.get('time', '')):
        if e.get('project_link'):
            oylar[e['project_link']] = e.get('vote_type')       # a later vote on the same listing wins
    return oylar


# Score columns of the final ranking, stored for every listing shown to the participant (results_shown)
SKOR_SUTUNLARI = ['M_Score_Raw', 'S_Score_Raw', 'R_Score_Raw',
                  'M_Score_Normalized', 'S_Score_Normalized', 'R_Score_Normalized',
                  'M_Score', 'S_Score', 'R_Score', 'Final_Score', 'Fair_Score']


def _skorlar(row):
    out = {}
    for c in SKOR_SUTUNLARI:
        v = row.get(c)
        try:
            out[c] = round(float(v), 4) if v is not None and pd.notna(v) else None
        except (TypeError, ValueError):
            out[c] = None
    return out


def _ref_domain(url):
    """Only the domain of the referring page (a full URL may carry tracking or personal parameters)."""
    if not url:
        return None
    try:
        return (urlparse(url).hostname or '')[:100] or None
    except ValueError:
        return None


def _visitor():
    """Anonymous visitor ID from the browser cookie (None if missing)."""
    z = request.cookies.get(VISITOR_COOKIE, '')
    return z if re.fullmatch(r'[0-9a-f]{32}', z or '') else None


def _test_mi():
    return request.cookies.get(TEST_CEREZI) == '1'


def _session_common(session_id):
    info = session_info.get(session_id, {})
    return {
        'session': session_id,
        'visitor': info.get('visitor') or _visitor(),
        'test': info.get('test', _test_mi()),
    }


def _is_admin():
    """Admin key from the X-Admin-Key header or HTTP Basic auth (password field; the browser asks for it).
    Not from the URL any more: a ?key= query string ends up in browser history, proxy logs and Referer headers.
    Constant-time comparison."""
    if not ADMIN_KEY:
        return False
    key = request.headers.get('X-Admin-Key', '')
    if not key and request.authorization is not None:
        key = request.authorization.password or ''
    return hmac.compare_digest(key.encode(), ADMIN_KEY.encode())


def _admin_denied():
    return Response('Unauthorized', 401, {'WWW-Authenticate': 'Basic realm="FAIR-PASS admin"'})


# --- simple in-memory rate limiting (per client address; the address is never written anywhere) -------------
_RATE_LIMITS = {          # path prefix -> (max requests, window seconds)
    '/submit': (6, 600),
    '/api/participant-code': (20, 600),
    '/api/participant-info': (10, 600),
    '/api/country-boost': (20, 600),
    '/api/country-filter': (60, 600),
    '/feedback': (200, 600),
    '/survey': (10, 600),
    '/api/events': (300, 600),
    '/api/sss': (60, 600),
    '/admin': (60, 600),
}
_rate_hits = defaultdict(deque)
_rate_lock = threading.Lock()


def _rate_limited():
    path = request.path
    for prefix, (limit, window) in _RATE_LIMITS.items():
        if path.startswith(prefix):
            key = (prefix, request.remote_addr or '?')
            now = time.time()
            with _rate_lock:
                q = _rate_hits[key]
                while q and q[0] < now - window:
                    q.popleft()
                if len(q) >= limit:
                    return True
                q.append(now)
            return False
    return False


@app.before_request
def _guard():
    if request.method == 'POST' and _rate_limited():
        return jsonify({'success': False, 'error': _t('srv_rate')}), 429


@app.after_request
def _security_headers(resp):
    resp.headers.setdefault('X-Content-Type-Options', 'nosniff')
    # The results URL contains the session id: never send it to the listing sites as Referer
    resp.headers.setdefault('Referrer-Policy', 'same-origin')
    # HF Spaces shows the app inside an iframe on huggingface.co, so framing is allowed only from there
    resp.headers.setdefault('Content-Security-Policy',
                            "frame-ancestors 'self' https://huggingface.co https://*.hf.space; "
                            "base-uri 'self'; form-action 'self'; object-src 'none'")
    resp.headers.setdefault('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
    if request.path.startswith(('/status/', '/results/', '/admin')):
        resp.headers['Cache-Control'] = 'no-store'
    return resp


def _cleanup_sessions():
    """Drops in-memory data of sessions older than SESSION_TTL_SEC (memory would otherwise grow without limit)."""
    while True:
        time.sleep(600)
        try:
            limit = time.time() - SESSION_TTL_SEC
            old = [s for s, i in list(session_info.items()) if (i.get('start') or time.time()) < limit]
            for s in old:
                with _queue_lock:
                    if s in _pending_sessions:
                        continue
                session_info.pop(s, None)
                processing_status.pop(s, None)
                processing_results.pop(s, None)
            if old and _logger:
                _logger.info(f"🧹 {len(old)} old sessions removed from memory")
        except Exception as e:
            if _logger:
                _logger.warning(f"Session cleanup error: {type(e).__name__}")


# FAQ assistant (ai/): answers only from ai/faq.yaml, no generative model. The question text itself
# is not stored (log_metin=False); only the matched item and its score. No session id: the box is used
# BEFORE an analysis starts, and the browser may still hold the id of an earlier visit. The export links
# each question to the visitor's next analysis by time (disa_aktar.py).
@app.before_request
def _dil_belirle():
    g.dil = i18n.dil_sec(request)


@app.after_request
def _dil_cerezi(resp):
    # ?lang=tr|en ile seçilen dil hatırlanır
    if (request.args.get('lang') or '').lower() in i18n.DILLER:
        resp.set_cookie(i18n.DIL_COOKIE, g.dil, max_age=COOKIE_LIFETIME, samesite='Lax', secure=request.is_secure)
    return resp


def _t(anahtar, **degisken):
    return i18n.t(anahtar, getattr(g, 'dil', 'en'), **degisken)


@app.context_processor
def _sablon_dil():
    return {'t': _t, 'dil': g.dil, 'js_metin': i18n.js_metinleri(g.dil)}


from ai.sss_api import sss_blueprint
app.register_blueprint(sss_blueprint(
    kaydet=lambda **f: event_log.save('faq_question', visitor=_visitor(), test=_test_mi(), **f),
    dil_sec=lambda: g.dil, metin=_t))


@app.route('/')
def index():
    """Home page"""
    visitor = _visitor()
    new = visitor is None
    if new:
        visitor = uuid.uuid4().hex
    test = _test_mi() or request.args.get('test') == '1'
    event_log.save('visit', visitor=visitor, new_visitor=new, test=test,
                      source=_ref_domain(request.referrer))
    response = make_response(render_template('index.html', countries=katilimci_bilgisi.countries(g.dil),
                                             info_fields=katilimci_bilgisi))
    response.set_cookie(VISITOR_COOKIE, visitor, max_age=COOKIE_LIFETIME, samesite='Lax', secure=request.is_secure,
                        httponly=True)
    if request.args.get('test') == '1':
        response.set_cookie(TEST_CEREZI, '1', max_age=COOKIE_LIFETIME, samesite='Lax', secure=request.is_secure,
                            httponly=True)
    elif request.args.get('test') == '0':
        response.delete_cookie(TEST_CEREZI)
    return response


@app.route('/kvkk')
def kvkk():
    """KVKK aydınlatma metni (giriş sayfasında açılır pencere olarak da gösterilir)."""
    return render_template('kvkk.html')


@app.route('/api/participant-code', methods=['POST'])
def check_participant_code():
    """Only says whether a code is known; returns nothing else about the person."""
    kod = ((request.get_json(silent=True) or {}).get('code') or '').strip().upper()
    sayi, _ = _kod_gecmisi(kod, test=_test_mi())
    cv_var = sayi > 0 and _kod_son_cv_metni(kod, test=_test_mi()) is not None
    # found + whether a masked CV text from an earlier visit exists; nothing else about the person
    return jsonify({'found': sayi > 0, 'cv_available': cv_var})


@app.route('/submit', methods=['POST'])
def submit_cv():
    """Take the CV URL and start processing"""
    data = request.get_json(silent=True) or {}
    cv_url = (data.get('cv_url') or '').strip()

    # Returning participant: a known code is kept; a code that was typed but is unknown is an error
    # (otherwise a typo would skip the age confirmation); no code -> a new code
    returning = data.get('returning') == 'yes'
    girilen = (data.get('participant_code') or '').strip().upper()
    onceki, ilk = _kod_gecmisi(girilen, test=_test_mi())
    if girilen and onceki == 0:
        return jsonify({'error': _t('srv_code_not_found')}), 400
    kod = girilen if onceki > 0 else _kod_uret()

    # A returning participant may refresh the list with the masked CV text kept from an earlier visit
    # (it exists only if they ticked the CV box then); otherwise a Europass link is needed as usual
    cv_mode = data.get('cv_mode') if onceki > 0 else None
    onceki_cv = _kod_son_cv_metni(kod, test=_test_mi()) if cv_mode == 'reuse' else None
    if cv_mode == 'reuse' and not onceki_cv:
        return jsonify({'error': _t('srv_prev_cv_missing')}), 400
    if not onceki_cv:
        if not cv_url:
            return jsonify({'error': _t('srv_cv_required')}), 400
        if not EUROPASS_PATTERN.match(cv_url):
            return jsonify({'error': _t('srv_bad_link')}), 400
    if data.get('consent') is not True:
        return jsonify({'error': _t('srv_consent')}), 400
    with _queue_lock:
        dolu = len(_pending_sessions) >= MAX_QUEUE
    if dolu:
        return jsonify({'error': _t('srv_busy')}), 503

    if onceki > 0:
        # Already answered in the first session: age confirmation, age range and gender are not asked again
        age_band, gender = ilk.get('age_band'), ilk.get('gender')
    else:
        if data.get('adult') is not True:
            return jsonify({'error': _t('srv_adult')}), 400
        # Optional self-reported fields (anything outside the allowed values is stored as None)
        age_band = data.get('age_band') if data.get('age_band') in YAS_ARALIKLARI else None
        gender = data.get('gender') if data.get('gender') in CINSIYETLER else None
    # The masked CV text is part of the research data (covered by the main consent): saved for every new
    # Europass link, not re-saved when the stored text is reused
    cv_rizasi = not onceki_cv
    # TODO (A/B): when group assignment is added, a code with onceki > 0 keeps the group of its first session

    # Create the session ID
    session_id = str(uuid.uuid4())
    session['session_id'] = session_id
    # Waiting-time questions: asked once per participant code (a returning participant who answered is not asked again)
    ask_info = not _kod_bilgi_verdi_mi(kod, test=_test_mi())
    session_info[session_id] = {'visitor': _visitor(), 'test': _test_mi(), 'start': time.time(), 'dil': g.dil,
                                'cv_rizasi': cv_rizasi, 'kod': kod, 'onceki_cv': onceki_cv, 'age_band': age_band,
                                'ask_info': ask_info}
    event_log.save('analysis_started', age_band=age_band, gender=gender, cv_consent=cv_rizasi,
                   returning=returning, participant_code=kod, prev_sessions=onceki,
                   cv_source='previous' if onceki_cv else 'europass', lang=g.dil,
                   code_entered=bool(girilen), code_found=onceki > 0,
                   consent_version=CONSENT_VERSION, info_asked=ask_info,
                   **_session_common(session_id))

    # Initialize the processing status (before the thread starts)
    processing_status[session_id] = {
        'status': 'queued',
        'message': 'Queued...',
        'progress': 0
    }
    
    # Run the pipeline in the background
    try:
        thread = threading.Thread(
            target=run_pipeline_with_cv_url,
            args=(cv_url, session_id),
            name=f"Pipeline-{session_id[:8]}"
        )
        thread.daemon = True
        thread.start()
        
        # Verify that the thread started
        if thread.is_alive():
            return jsonify({
                'success': True,
                'session_id': session_id,
                'message': 'Processing started',
                'ask_info': ask_info,
            })
        else:
            # Error if the thread did not start
            processing_status[session_id] = {
                'status': 'error',
                'message': 'Thread could not be started',
                'progress': 0
            }
            return jsonify({
                'error': 'Processing could not be started'
            }), 500
    except Exception as e:
        if _logger:
            _logger.error(f"Could not start the analysis thread: {type(e).__name__}: {e}")
        processing_status[session_id] = {
            'status': 'error',
            'message': 'An error occurred during the analysis.',
            'progress': 0
        }
        return jsonify({'error': _t('generic_error')}), 500


@app.route('/status/<session_id>')
def get_status(session_id):
    """Return the processing status"""
    if session_id not in processing_status:
        return jsonify({'error': 'Session not found'}), 404
    
    status = processing_status[session_id].copy()
    
    # Automatic correction: if progress is 95+ and the status is still 'processing'
    if status.get('status') in ['processing', 'queued'] and status.get('progress', 0) >= 95:
        # If there are results, it probably completed
        if session_id in processing_results:
            status['status'] = 'completed'
            status['message'] = 'Completed! (automatic correction)'
            status['progress'] = 100
            # Also update the global status
            processing_status[session_id].update(status)
            _logger.info(f"🔧 Status corrected automatically (session: {session_id})")
    
    # If it completed, also add the results
    if status['status'] == 'completed' and session_id in processing_results:
        status['results'] = {k: v for k, v in processing_results[session_id].items() if not k.startswith('_')}

    status['message'] = i18n.durum_cevir(status.get('message', ''),
                                         session_info.get(session_id, {}).get('dil') or g.dil)
    return jsonify(status)



def _find_project(session_id, project_id):
    """Finds the project in the session's results -> (project dict, section) or (None, None)."""
    result = processing_results.get(session_id) or {}
    for section, key in (('top10', 'top_projects'), ('all_relevant', 'all_relevant_projects')):
        for p in result.get(key, []) or []:
            if str(p.get('project_id', '')) == str(project_id):
                return p, section
    return None, None


@app.route('/results/<session_id>')
def show_results(session_id):
    """Show the results"""
    if session_id not in processing_results:
        return redirect(url_for('index'))

    info = session_info.setdefault(session_id, {})
    if not info.get('result_seen'):
        info['result_seen'] = True
        event_log.save('results_viewed', **_session_common(session_id))
        # The list the participant now sees, with every score column - logged once, at first view
        gosterilen = info.pop('gosterilen', None)
        if gosterilen is not None:
            event_log.save('results_shown', listings=gosterilen, listings_count=len(gosterilen), view='v3',
                           filter=[], trigger='first_view', scoring=processing_results[session_id].get('scoring'),
                           demoted=processing_results[session_id].get('demoted_count', 0),
                           **_session_common(session_id))

    results = processing_results[session_id]
    kod = info.get('kod')
    resp = make_response(render_template('results.html', results=results, session_id=session_id,
                                         participant_code=kod, esc_note=info.get('esc_eligible') is False,
                                         cv_lang_name=i18n.dil_adi(results.get('cv_lang'), g.dil),
                                         country_names=katilimci_bilgisi.country_names(results.get('country_codes') or (), g.dil),
                                         filter_countries=[(c, katilimci_bilgisi.country_name(c, g.dil), n)
                                                           for c, n in results.get('countries_available') or []],
                                         active_filter=results.get('filter') or [],
                                         active_filter_count=sum(n for c, n in results.get('countries_available') or []
                                                                 if c in (results.get('filter') or [])),
                                         active_filter_names=', '.join(katilimci_bilgisi.country_name(c, g.dil)
                                                                       for c in results.get('filter') or [])))
    if kod:
        resp.set_cookie(KOD_COOKIE, kod, max_age=COOKIE_LIFETIME, samesite='Lax', secure=request.is_secure)
    return resp


@app.route('/feedback', methods=['POST'])
def submit_feedback():
    """Records the per-project 👍/👎 feedback as an event"""
    try:
        data = request.get_json(silent=True) or {}
        project_id = data.get('project_id')
        feedback_type = data.get('feedback_type')  # 'positive' or 'negative'
        session_id = data.get('session_id')

        if not all([project_id, feedback_type, session_id]):
            return jsonify({'success': False, 'error': 'Missing parameters'}), 400
        if feedback_type not in ['positive', 'negative']:
            return jsonify({'success': False, 'error': 'Invalid feedback type'}), 400
        if session_id not in processing_results:
            return jsonify({'success': False, 'error': 'Session not found (the server may have restarted)'}), 404

        project, section = _find_project(session_id, project_id)
        res_filter = list(processing_results[session_id].get('filter') or [])
        if project is None:
            return jsonify({'success': False, 'error': 'The project is not in the results of this session'}), 400

        # Was the vote informed? Sent by the page: link opened before voting, time the card was on screen,
        # time since the last interaction with this card. Only numbers/booleans are accepted.
        def _ms(v):
            return int(v) if isinstance(v, (int, float)) and 0 <= v < 7 * 24 * 3600 * 1000 else None
        event_log.save(
            'project_feedback',
            project_id=str(project_id),
            project_link=project.get('link', ''),
            vote_type=feedback_type,
            rank=project.get('rank'),
            section=section,
            m_score=project.get('m_score'),
            s_score=project.get('s_score'),
            r_score=project.get('r_score'),
            final_score=project.get('final_score'),
            link_opened_before=data.get('link_opened_before') if isinstance(data.get('link_opened_before'), bool) else None,
            seen_ms=_ms(data.get('seen_ms')),
            ms_since_last_interaction=_ms(data.get('ms_since_last_interaction')),
            page_active_ms=_ms(data.get('page_active_ms')),
            view=data.get('view') if data.get('view') in ('v3', 'v3_country') else None,
            filter=res_filter,
            overall_rank=project.get('overall_rank'),
            country=project.get('country'),
            event_id=data.get('event_id') if re.fullmatch(r'[0-9a-f]{32}', str(data.get('event_id') or '')) else None,
            **_session_common(session_id),
        )
        return jsonify({'success': True, 'message': _t('srv_fb_saved')})

    except Exception as e:
        if _logger:
            _logger.error(f"Feedback saving error: {e}", exc_info=True)
        return jsonify({'success': False, 'error': 'Feedback could not be saved'}), 500


@app.route('/survey', methods=['POST'])
def submit_survey():
    """Short end-of-session survey: did you like it? / did you have any problems?"""
    data = request.get_json(silent=True) or {}
    session_id = data.get('session_id')
    if not session_id or (session_id not in processing_status and session_id not in session_info):
        return jsonify({'success': False, 'error': 'Session not found'}), 404

    def yes_no(v):
        return v if isinstance(v, bool) else None

    liked = yes_no(data.get('liked'))
    had_problem = yes_no(data.get('had_problem'))
    process = data.get('process') if data.get('process') in ('positive', 'neutral', 'negative') else None
    if liked is None and had_problem is None and process is None:
        return jsonify({'success': False, 'error': 'Answer at least one question'}), 400

    problem_types = [s for s in (data.get('problem_types') or []) if s in metrics.PROBLEM_TYPES]
    comment = (data.get('comment') or '').strip()[:1000]
    # Mask possible personal data (e-mail / links) in the comment
    comment = re.sub(r'\S+@\S+', '[email]', comment)
    comment = re.sub(r'https?://\S+', '[link]', comment)

    status = processing_status.get(session_id, {}).get('status')
    event_log.save(
        'survey',
        liked=liked,
        had_problem=had_problem,
        process=process,
        problem_types=problem_types if had_problem else [],
        comment=comment or None,
        analysis_status=status,
        page=data.get('page'),
        **_session_common(session_id),
    )
    return jsonify({'success': True, 'message': _t('srv_survey_saved')})


@app.route('/api/participant-info', methods=['POST'])
def participant_info():
    """Optional answers given while the analysis runs. Never blocks anything; an answer that makes the person
    ineligible for ESC volunteering only sets esc_eligible=False (note on the results page, filter in the analysis)."""
    data = request.get_json(silent=True) or {}
    session_id = data.get('session_id')
    info = session_info.get(session_id) if isinstance(session_id, str) else None
    if info is None:
        return jsonify({'success': False, 'error': 'Session not found'}), 404
    if info.get('info_saved'):
        return jsonify({'success': True, 'already': True})
    answers = katilimci_bilgisi.clean(data)
    eligible, reasons = katilimci_bilgisi.esc_eligibility(info.get('age_band'), answers.get('residence'))
    info.update({'info_saved': True, 'esc_eligible': eligible})
    event_log.save('participant_info', **answers, age_band=info.get('age_band'), esc_eligible=eligible,
                   esc_reasons=reasons, participant_code=info.get('kod'),
                   answered_during=processing_status.get(session_id, {}).get('status'),
                   **_session_common(session_id))
    return jsonify({'success': True})


@app.route('/api/country-boost', methods=['POST'])
def country_boost():
    """The participant's answer to "<language> detected - move the listings in <country> to the top?".
    apply=true shows the prepared order with those listings first, apply=false the original order (also used to
    undo). Every answer is logged (country_boost_choice); the first time a new order is shown it is logged as
    results_shown with view='v3_country', so the analysis knows exactly which list was on screen."""
    data = request.get_json(silent=True) or {}
    session_id = data.get('session_id')
    res = processing_results.get(session_id) if isinstance(session_id, str) else None
    if not res or not res.get('country_prompt') or 'v3_country' not in res.get('_all', {}):
        return jsonify({'success': False, 'error': 'Not available'}), 404
    if not isinstance(data.get('apply'), bool):
        return jsonify({'success': False, 'error': 'apply must be true/false'}), 400
    hedef = 'v3_country' if data['apply'] else 'v3'
    onceki = res.get('view', 'v3')
    gosterilen = _apply_view(res, hedef, tuple(res.get('filter') or ()))
    first_choice = res.get('country_choice') is None
    res['country_choice'] = 'yes' if data['apply'] else 'no'
    event_log.save('country_boost_choice', apply=data['apply'], first_choice=first_choice, from_view=onceki,
                   to_view=hedef, cv_lang=res.get('cv_lang'), countries=res.get('country_codes'),
                   moved_count=res.get('country_count'), filter=res.get('filter'), **_session_common(session_id))
    _log_shown_once(session_id, res, gosterilen, 'country_boost')
    return jsonify({'success': True, 'view': hedef})


@app.route('/api/country-filter', methods=['POST'])
def country_filter():
    """"Country I want to go to" filter on the results page: only listings located in the chosen countries,
    in the order of the current view (rank = position in the filtered list, overall_rank = position in the view).
    countries=[] removes the filter. Logged as country_filter + results_shown (once per view/filter)."""
    data = request.get_json(silent=True) or {}
    session_id = data.get('session_id')
    res = processing_results.get(session_id) if isinstance(session_id, str) else None
    if not res or '_all' not in res:
        return jsonify({'success': False, 'error': 'Not available'}), 404
    codes = data.get('countries')
    available = {c for c, _ in res.get('countries_available', [])}
    if not isinstance(codes, list) or len(codes) > 30 or not all(isinstance(c, str) and c in available for c in codes):
        return jsonify({'success': False, 'error': 'Invalid countries'}), 400
    codes = tuple(sorted(set(codes)))
    onceki = list(res.get('filter') or [])
    gosterilen = _apply_view(res, res.get('view', 'v3'), codes)
    n = sum(1 for x in res['_all'][res.get('view', 'v3')] if x['country'] in codes) if codes else None
    event_log.save('country_filter', countries=list(codes), from_countries=onceki, matching_count=n,
                   view=res.get('view', 'v3'), **_session_common(session_id))
    if codes:
        _log_shown_once(session_id, res, gosterilen, 'country_filter')
    return jsonify({'success': True, 'filter': list(codes), 'count': n})


_seen_event_ids = deque(maxlen=50000)
_seen_event_set = set()
_CLIENT_FIELDS = {          # field -> validator (anything else is dropped)
    'client_ts': lambda v: isinstance(v, (int, float)) and v > 0,
    'active_ms': lambda v: isinstance(v, (int, float)) and 0 <= v < 7 * 24 * 3600 * 1000,
    'visible_ms': lambda v: isinstance(v, (int, float)) and 0 <= v < 7 * 24 * 3600 * 1000,
    'page': lambda v: v in ('index', 'results'),
    'view': lambda v: v in ('v3', 'v3_country'),
    'filter': lambda v: isinstance(v, list) and len(v) <= 30 and all(isinstance(c, str) and re.fullmatch(r'[A-Z]{2}', c) for c in v),
    'listing_id': lambda v: isinstance(v, str) and re.fullmatch(r'[0-9A-Za-z_-]{1,64}', v) is not None,
    'rank': lambda v: isinstance(v, int) and 0 < v <= 2000,
    'overall_rank': lambda v: isinstance(v, int) and 0 < v <= 5000,
    'section': lambda v: v in ('top10', 'all_relevant'),
    'depth_pct': lambda v: isinstance(v, (int, float)) and 0 <= v <= 100,
    'max_rank_seen': lambda v: isinstance(v, int) and 0 <= v <= 2000,
    'to': lambda v: v in ('all', 'top10'),
    'device': lambda v: v in ('mobile', 'tablet', 'desktop'),
    'viewport_w': lambda v: isinstance(v, int) and 0 < v < 10000,
}


@app.route('/api/events', methods=['POST'])
def client_events():
    """Page interactions sent by the browser (navigator.sendBeacon). Only whitelisted event kinds and fields;
    never typed text. Duplicate event_ids (beacon retries) are ignored."""
    data = request.get_json(force=True, silent=True) or {}
    session_id = data.get('session_id')
    if not isinstance(session_id, str) or (session_id not in session_info and session_id not in processing_results):
        return jsonify({'success': False, 'error': 'Session not found'}), 404
    events = data.get('events')
    if not isinstance(events, list) or not events:
        return jsonify({'success': False, 'error': 'No events'}), 400
    saved = 0
    common = _session_common(session_id)
    for ev in events[:50]:
        if not isinstance(ev, dict) or ev.get('kind') not in event_log.CLIENT_EVENT_TYPES:
            continue
        eid = str(ev.get('event_id') or '')
        if not re.fullmatch(r'[0-9a-f]{32}', eid) or eid in _seen_event_set:
            continue
        if len(_seen_event_ids) == _seen_event_ids.maxlen:
            _seen_event_set.discard(_seen_event_ids[0])
        _seen_event_ids.append(eid)
        _seen_event_set.add(eid)
        fields = {k: ev[k] for k, ok in _CLIENT_FIELDS.items() if k in ev and ok(ev[k])}
        event_log.save(ev['kind'], event_id=eid, **fields, **common)
        saved += 1
    return jsonify({'success': True, 'saved': saved})


@app.route('/api/counter')
def public_counter():
    """Non-personal totals (shown on the home page)."""
    return jsonify(metrics.public_counter(event_log.all_events()))


@app.route('/admin/stats')
def admin_stats():
    """Summary metrics for the paper. Admin key via Basic auth / X-Admin-Key; ?test=1 includes test sessions"""
    if not _is_admin():
        return _admin_denied()
    include = request.args.get('test') == '1'
    return Response(
        __import__('json').dumps(metrics.summarize(event_log.all_events(), include_test_sessions=include),
                                 ensure_ascii=False, indent=2),
        mimetype='application/json; charset=utf-8')


@app.route('/admin/download')
def admin_download():
    """Download the raw event records as JSONL."""
    if not _is_admin():
        return _admin_denied()
    import json
    lines = '\n'.join(json.dumps(o, ensure_ascii=False) for o in event_log.all_events())
    return Response(lines + '\n', mimetype='application/x-ndjson',
                    headers={'Content-Disposition': 'attachment; filename=fairpass_events.jsonl'})


@app.route('/admin/export')
def admin_export():
    """Per-participant CSVs in one zip. Admin key via Basic auth / X-Admin-Key; [?test=1 include test sessions][&cv=1 include masked CV texts]"""
    if not _is_admin():
        return _admin_denied()
    from disa_aktar import disa_aktar
    veri = disa_aktar(event_log.all_events(), test_dahil=request.args.get('test') == '1',
                      cv_dahil=request.args.get('cv') == '1')
    ad = f"fairpass_export_{time.strftime('%Y%m%d_%H%M')}.zip"
    return Response(veri, mimetype='application/zip', headers={'Content-Disposition': f'attachment; filename={ad}'})


@app.route('/admin/backup', methods=['POST'])
def admin_backup_now():
    if not _is_admin():
        return _admin_denied()
    return jsonify({'success': event_log.backup_now()})


@app.route('/clear-cache', methods=['POST'])
def clear_cache():
    """Clear the cache (admin only)"""
    if not _is_admin():
        return _admin_denied()
    global _cached_projects, _cached_models
    _cached_projects = None
    _cached_models = {}
    return jsonify({'success': True, 'message': 'Cache cleared'})


@app.route('/admin/health')
def admin_health():
    """Detailed logging/backup status (write errors, unwritten events, last successful backup per target)."""
    if not _is_admin():
        return _admin_denied()
    h = event_log.health(detail=True)
    with _queue_lock:
        h['queue'] = len(_pending_sessions)
    h['analysis_running'] = _analysis_lock.locked()
    h['sessions_in_memory'] = len(session_info)
    h['consent_version'] = CONSENT_VERSION
    return jsonify(h)


@app.route('/cache-status')
def cache_status():
    """Check the cache status (admin only: it reveals server internals)"""
    if not _is_admin():
        return _admin_denied()
    has_cached_projects = _cached_projects is not None
    has_cached_models = any(v is not None for k, v in _cached_models.items() if not k.startswith('_'))
    with _queue_lock:
        pending = len(_pending_sessions)
    return jsonify({
        'projects_cached': has_cached_projects,
        'project_count': None if _cached_projects is None else len(_cached_projects),
        'models_cached': has_cached_models,
        's_cache_size': None if _s_cache is None else len(_s_cache),
        'queue': pending,
        'analysis_running': _analysis_lock.locked(),
    })


@app.route('/health')
def health():
    """For an uptime monitor: 200 when events are written and backed up normally, 503 when not."""
    h = event_log.health()
    return jsonify(h), (200 if h['status'] == 'ok' else 503)


_warmup_running = False


def _warmup():
    """Loads the models and project data into memory in the background at startup (so the first user does not wait).
    Holds the analysis lock, so incoming analyses do not load the same model a second time and wait in the queue."""
    global _warmup_running
    _warmup_running = True
    _analysis_lock.acquire()
    try:
        get_cached_models()
        get_cached_projects()
        _load_s_cache()
        if os.environ.get('PRELOAD_MODELS', '1') == '1':
            for key in ('skill_extractor', 'vectorizer', 'v3_ranker'):
                _get_model(key)
        ilanlari_esitle()            # the API list fetched at startup: add new listings, drop removed ones
        if _cached_projects is not None:
            _get_model('v3_ranker').prepare(_cached_projects)   # description embeddings etc. for new listings
        if _logger:
            _logger.info("🔥 Warm-up completed: models and projects in memory")
    except Exception as e:
        if _logger:
            _logger.error(f"Warm-up error (will be retried on the first analysis): {e}", exc_info=True)
    finally:
        _warmup_running = False
        _analysis_lock.release()


def prepare_app():
    """Called once under gunicorn or when run directly."""
    global _config, _logger
    if _config is None:
        _config = load_config()
    if _logger is None:
        _logger = setup_logger()
    docker_compat.apply(_logger)
    event_log.launch(project_root, _logger)
    threading.Thread(target=_cleanup_sessions, name='session-cleanup', daemon=True).start()
    if not ADMIN_KEY:
        _logger.warning("⚠️  ADMIN_KEY is not set: admin endpoints are disabled")
    if not os.environ.get('FLASK_SECRET_KEY'):
        _logger.warning("⚠️  FLASK_SECRET_KEY is not set: a random key is used (sessions end at every restart)")
    if os.environ.get('WARMUP', '1') == '1':
        threading.Thread(target=_warmup, name='warmup', daemon=True).start()


# Prepare when the module is loaded (gunicorn web_public.app:app)
if os.environ.get('FAIRPASS_AUTO_START', '1') == '1':
    prepare_app()


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    print("=" * 80)
    print("Starting the FAIR-PASS web interface (public release)...")
    print(f"Open http://localhost:{port} in your browser  (for your own tests: http://localhost:{port}/?test=1)")
    print("=" * 80)
    app.run(debug=False, host='0.0.0.0', port=port, threaded=True)
