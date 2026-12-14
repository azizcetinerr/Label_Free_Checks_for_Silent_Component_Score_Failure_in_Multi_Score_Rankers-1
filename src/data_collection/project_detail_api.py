"""Listing details from the European Youth Portal search API in bulk (instead of one HTML page per listing).

The search API returns the description fields of every open opportunity, 1000 records per request, so the
details of ~1000 listings arrive in one or two requests instead of ~1000 page downloads.

Output columns are the same as ProjectDetailScraperParallel.scrape_all_projects (link, full_description,
organization_name, verified, address, website, published_date, application_deadline, scraped_at), plus
a few extra API fields (title, country, town, topics). full_description joins the API text fields
description, participant_profile, training and boarding_arrangements.

Not requested: contact_person_name / contact_person_email (personal data of host staff, not needed).
Fallback: listings the API does not return, or every listing if the API fails, are fetched with the HTML
scraper as before.

Quick check from the project root:
    python -m src.data_collection.project_detail_api
"""
import logging
import re
import time
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd
import requests

API_FIELDS = [
    "opid", "title", "description", "participant_profile", "training", "boarding_arrangements",
    "organisation_name", "town", "country", "created", "changed", "date_start", "date_end",
    "date_application_end", "has_no_deadline", "topics", "volunteer_activity_type", "duration",
]
TEXT_FIELDS = ["description", "participant_profile", "training", "boarding_arrangements"]
PAGE_SIZE = 1000
MAX_RECORDS = 10000                       # Elasticsearch result window


def _plain(text) -> str:
    """API text fields may contain HTML; keep the visible text only."""
    if not text or not isinstance(text, str):
        return ""
    if "<" in text:
        from bs4 import BeautifulSoup
        text = BeautifulSoup(text, "html.parser").get_text(" ", strip=True)
    return re.sub(r"\s+", " ", text).strip()


class ProjectDetailFetcherAPI:
    def __init__(self, config: dict, logger: logging.Logger = None):
        self.config = config
        self.logger = logger or logging.getLogger(__name__)
        yp = config["data_sources"]["youth_portal"]
        self.base_url = yp["base_url"]
        req = config.get("scraping", {}).get("requests", {})
        self.retry_count = req.get("retry_count", 5)
        self.retry_delay = req.get("retry_delay", 10)
        self.timeout = max(req.get("timeout", 30), 60)
        self._records: Optional[Dict[str, dict]] = None      # link -> API record, fetched once per instance

    def _base_query(self) -> str:
        """The same filters as YouthPortalScraper (open, not expired, the same funding programmes) without
        its field list and paging, so that the listing set is identical."""
        from src.data_collection.youth_portal_scraper import YouthPortalScraper
        url = YouthPortalScraper(self.config, self.logger).api_url
        url = re.sub(r"&fields\[\d+\]=[^&]*", "", url)
        url = re.sub(r"&(size|from)=\d+", "", url)
        return url

    def _get(self, url: str) -> dict:
        headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                   "Accept": "application/json"}
        for attempt in range(self.retry_count):
            r = requests.get(url, headers=headers, timeout=self.timeout)
            if r.status_code == 200:
                return r.json()
            wait = self.retry_delay * (attempt + 1)
            self.logger.warning(f"API returned {r.status_code}; retrying in {wait}s ({attempt + 1}/{self.retry_count})")
            time.sleep(wait)
        raise RuntimeError(f"Youth Portal API failed after {self.retry_count} attempts")

    def fetch_all(self) -> Dict[str, dict]:
        if self._records is not None:
            return self._records
        base = self._base_query() + "".join(f"&fields[{i}]={f}" for i, f in enumerate(API_FIELDS))
        records, start, total = {}, 0, None
        t0 = time.time()
        while start < MAX_RECORDS:
            data = self._get(f"{base}&size={PAGE_SIZE}&from={start}")
            hits = data.get("hits", {}).get("hits", [])
            if total is None:
                total = data.get("hits", {}).get("total", {}).get("value", len(hits))
            for h in hits:
                src = h.get("_source", {})
                if src.get("opid"):
                    records[f"{self.base_url}/solidarity/opportunity/{src['opid']}_en"] = src
            start += PAGE_SIZE
            if not hits or start >= total:
                break
            time.sleep(1)                                 # be gentle between pages
        self.logger.info(f"⚡ API: {len(records)} listings with details in {time.time() - t0:.1f}s "
                         f"({(start // PAGE_SIZE) or 1} request(s), API total {total})")
        self._records = records
        return records

    @staticmethod
    def to_row(link: str, src: dict) -> dict:
        parts = [_plain(src.get(f)) for f in TEXT_FIELDS]
        full = "\n\n".join(p for p in parts if p)
        deadline = None if src.get("has_no_deadline") else src.get("date_application_end")
        place = ", ".join(x for x in [src.get("town"), src.get("country")] if x) or None
        return {
            "link": link,
            "full_description": full or "DESCRIPTION NOT FOUND",
            "organization_name": src.get("organisation_name"),
            "verified": None,                 # not in the API (and not used by the corrected ranker)
            "address": place,
            "website": None,                  # not in the API
            "published_date": src.get("created"),
            "application_deadline": deadline,
            "scraped_at": datetime.now().isoformat(),
            "title": src.get("title"),
            "country": src.get("country"),
            "town": src.get("town"),
            "topics": src.get("topics"),
            "details_source": "api",
        }

    def scrape_all_projects(self, links: List[str]) -> pd.DataFrame:
        records = self.fetch_all()
        rows = [self.to_row(l, records[l]) for l in links if l in records]
        self.missing = [l for l in links if l not in records]
        return pd.DataFrame(rows)


def fetch_details(config: dict, logger: logging.Logger, links: List[str]) -> pd.DataFrame:
    """API first; the HTML scraper only for what the API did not return (or for everything if it failed)."""
    logger = logger or logging.getLogger(__name__)
    if not links:
        return pd.DataFrame()
    rest, df_api = list(links), pd.DataFrame()
    if config["data_sources"]["youth_portal"].get("details_from_api", True):
        try:
            api = ProjectDetailFetcherAPI(config, logger)
            df_api = api.scrape_all_projects(links)
            rest = api.missing
            logger.info(f"   Details from the API: {len(df_api)}/{len(links)}; HTML scraping needed for {len(rest)}")
        except Exception as e:
            logger.warning(f"   API detail fetch failed ({type(e).__name__}: {e}); falling back to HTML scraping")
    if not rest:
        return df_api
    try:
        from src.data_collection.project_detail_scraper_parallel import ProjectDetailScraperParallel
        workers = config.get("performance", {}).get("num_workers", 5)
        scraper = ProjectDetailScraperParallel(config, logger, max_workers=workers)
    except ImportError:
        from src.data_collection.project_detail_scraper import ProjectDetailScraper
        scraper = ProjectDetailScraper(config, logger)
    df_html = scraper.scrape_all_projects(rest)
    return pd.concat([df_api, df_html], ignore_index=True) if len(df_api) else df_html


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from src.utils.config_loader import load_config
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    cfg = load_config()
    f = ProjectDetailFetcherAPI(cfg)
    recs = f.fetch_all()
    df = pd.DataFrame([f.to_row(l, s) for l, s in recs.items()])
    print(f"\n{len(df)} listings · median description length {int(df['full_description'].str.len().median())} chars")
    print(f"without description: {(df['full_description'] == 'DESCRIPTION NOT FOUND').sum()}")
    print(df[["link", "title", "organization_name", "application_deadline"]].head(5).to_string(index=False))
