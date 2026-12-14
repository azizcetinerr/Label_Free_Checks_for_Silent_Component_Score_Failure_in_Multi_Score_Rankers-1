# web_public — FAIR-PASS public release + user data collection

A copy of the Flask interface in the `web/` folder that is ready to be published on the internet. `web/` was not changed.
In addition, the use of the site and user feedback are recorded **anonymously**; this data is turned into a table
and a paragraph for the paper with `analysis/paper_analysis.py`.

## What is recorded?

| Event | When | Use in the paper |
|---|---|---|
| `visit` | When the home page is opened | Number of unique visitors |
| `analysis_started` / `analysis_completed` / `analysis_error` | Automatically | **Error-free completion rate**, analysis duration (median/P90), stage of the error |
| `project_feedback` | When the user gives 👍/👎 to a project | Share of recommendations rated suitable, breakdown by rank, "≥1 suitable project in the top 10" |
| `survey` | Short form at the bottom of the results page (and the error screen) | **Liking rate**, **problem-free use rate**, problem types, comments |

Not recorded: the CV link/content, name, e-mail, IP. The visitor ID is a random code in a browser cookie.
E-mail addresses and links in comments are masked automatically. The user accepts an information notice before the analysis.

**Your own trials:** open the site once with `.../?test=1`; everything from that browser is marked as `test`
and excluded from the stats (`?test=0` turns this off).

## Scoring (v3_noL)

The web interface ranks with the corrected ranker of the paper (v3) **without the letter score L**
(variant `F_v3_noL`), because the site does not ask for a motivation letter: `src/scoring/v3_ranker.py`,
settings under `ranker_v3:` in `config/config.yaml` (values from `experiments/config_v3.yaml`, not tuned).
M = IDF-weighted soft skill coverage (multilingual MPNet, ESCO thresholds), E = NLI evidence in the CV, both shrunk
to the median; final = percentile ranks fused 0.5/0.2; MMR λ = 0.7 on description embeddings for the first 20.
`python tests/test_v3_parity.py` checks the port against `experiments/core.py` (needs the `experiments/` folder).
Listing-side work (language, description embeddings, skill embeddings) is cached in
`outputs/cache/v3_listing_cache.pkl` and prepared at startup / when new listings arrive. In the event log the
legacy columns hold M (`M_Score*`) and E (`R_Score*`); `S_*` is empty; every analysis carries `scoring: v3_noL`.

## Running locally

```bash
cd /path/to/EMPOWERING-USER-CONTROL-IN-JOB-MATCHING-SYSTEMS
python web_public/app.py          # http://localhost:5001  (data is written to outputs/user_data/)
```

## Publishing (Hugging Face Spaces — free, 16 GB RAM)

The free tiers of Render/Railway (512 MB) cannot hold torch + 3 transformer models + spaCy `lg`;
the free CPU hardware of HF Spaces can. Because the Space disk is not persistent, the collected data
is backed up automatically to a **private HF Dataset repository** every 2 minutes (`BACKUP_MINUTES`).

1. Create an account at https://huggingface.co and create a token with **Write** permission under *Settings → Access Tokens*.
2. In the terminal (in the project root directory, with your ML environment active):
   ```bash
   pip install -U huggingface_hub
   hf auth login
   python web_public/deploy/prepare_space.py --user HF_USERNAME            # check first
   python web_public/deploy/prepare_space.py --user HF_USERNAME --upload    # then upload
   ```
3. The Docker image is built on the Space page (~15–25 min the first time). The site address, the admin key and the stats link
   are written to `outputs/space_info.txt`.
4. After startup the models are loaded into memory in the background (~2–5 min); analyses arriving meanwhile wait with "The server is getting ready".

> Safer setup: create a *fine-grained* token on HF with write access only to the `…-user-data` repository and
> pass it with `--data-token`. Otherwise your login token is added to the Space as a secret.

### Environment variables / Space secrets (2026-12-04)

| Variable | Needed | Meaning |
|---|---|---|
| `HF_TOKEN`, `DATA_REPO` | **yes (study)** | backup target 1 (private dataset repo) |
| `DATA_REPO_2` (+ `HF_TOKEN_2`) | recommended | independent backup target 2, ideally another account |
| `BACKUP_MINUTES` | no (2) | backup interval |
| `ADMIN_KEY` | yes | admin endpoints; long random string |
| `FLASK_SECRET_KEY` | yes | otherwise sessions end at every restart |
| `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` / `ALERT_WEBHOOK_URL` / `ALERT_SMTP_*` + `ALERT_EMAIL_TO` | at least one | alerts when an event cannot be written or a backup is overdue |
| `REQUIRE_BACKUP=1` | recommended on the Space | alert if no backup target is configured |
| `CONSENT_VERSION` | no | overrides the consent version written to every analysis (default in `app.py`) |
| `MAX_QUEUE` (25), `SESSION_TTL_SEC` (43200) | no | queue limit (503 beyond it), in-memory session lifetime |
| `LANG_BOOST` (1) | no | non-English CV: listings in the CV language first (the participant is also asked whether to move the listings located in a country of that language to the top) |
| `APP_COMMIT` | recommended | git commit written to every event (falls back to `git rev-parse`) |

Uptime monitor (e.g. UptimeRobot, free): watch `https://<space>/health` — it returns **503** when events cannot be
written or a backup is overdue. Details: `/admin/health`.

### Admin endpoints (`ADMIN_KEY` required)

The key is sent as **HTTP Basic auth** (the browser asks; any user name, the key as password) or in an
`X-Admin-Key` header. `?key=` in the URL is **no longer accepted** (it leaks into history, logs and Referer headers).

```bash
curl -u admin:$ADMIN_KEY https://<space>/admin/health
curl -u admin:$ADMIN_KEY -o export.zip "https://<space>/admin/export?test=0"
```

- `/admin/health` — write errors, events only in memory, last successful backup per target, queue.
- `/admin/stats` — current summary metrics (JSON). `?test=1` includes the test sessions.
- `/admin/download` — raw events (JSONL).
- `/admin/export` — **per-participant CSVs in one zip**: `katilimcilar.csv` (one row per participant code),
  `oturumlar.csv` (one row per analysis), `olaylar.csv` (all events with a `participant_code` column) and
  `kisi/<CODE>.csv` (each participant's events in time order) and `gosterilen_ilanlar.csv` (one row per
  listing shown in an analysis: section, rank, the 11 score columns M/S/R raw, normalized and used,
  Final_Score, Fair_Score, and the participant's vote). `&test=1` includes test sessions,
  `&cv=1` adds `cv_metinleri.csv` (masked CV texts; personal data, do not share).

The same zip from the command line, from local records or from the HF backup:

```bash
python web_public/disa_aktar.py --folder outputs/user_data --output export.zip
python web_public/disa_aktar.py --repo HF_USERNAME/fair-pass-user-data --output export.zip   # [--include-test] [--cv]
```
- `/cache-status` (admin) — queue, number of projects in memory, etc.

Field-by-field description of every event and export column: `docs/VERI_SOZLUGU.md`. Security notes: `docs/GUVENLIK.md`.

## Analysis for the paper

```bash
python web_public/analysis/paper_analysis.py --repo HF_USERNAME/fair-pass-user-data \
       --start 2026-10-20 --end 2026-11-20
```

`summary.json`, `events.csv`, the IEEEtran-compatible `user_study_table.tex` (can be added with `\input{}`)
and an English paragraph draft with the numbers filled in are written to `web_public/analysis/output/`. Rates are given
with 95% Wilson confidence intervals; only the last survey response of each session and the last vote for each project are counted.

## Technical differences from `web/app.py`

- Analyses are queued (one analysis at a time) → no memory/CPU overflow on 2 free vCPUs; the user sees their place in the queue.
- Because the S score depends only on the project text, it is cached across projects (`outputs/s_score_cache.pkl`);
  it is computed only for new projects.
- Project data is read from `data/processed/` (web/app.py looked in the root directory and could not find it); new projects
  added by the pipeline are kept in memory, so later users do not download them again.
- The Youth Portal API is checked at most once every 6 hours.
- The ~50 MB checkpoint file written for each analysis is deleted when the analysis ends.
- In Docker, Selenium uses the system chromium/chromedriver (`docker_compat.py`; `src/` unchanged).
- Only `europa.eu/europass` links are accepted; cache clearing is available only to the admin.

## Files

```
web_public/
├── app.py               # Flask application (derived from web/app.py)
├── event_log.py         # JSONL event log + HF Dataset backup
├── metrics.py           # Metric computation from the events (Wilson CI)
├── docker_compat.py     # Adapting Selenium to the container
├── requirements.txt     # Server dependencies
├── templates/           # index.html (consent box), results.html (survey), kvkk.html + _kvkk_metni.html (privacy notice)
├── static/survey.js     # "Did you like it? / Did you have any problems?" form
├── deploy/              # Dockerfile, model download, prepare_space.py
└── analysis/            # paper_analysis.py
```
