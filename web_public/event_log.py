"""
Stores user events (visit, analysis, feedback, survey, page interactions) persistently.

- Each event is appended as one JSON line to `DATA_DIR/new/events_<date>_<server>.jsonl` (append-only).
- If HF_TOKEN and DATA_REPO are set, the folder is uploaded every BACKUP_MINUTES (default 2) to a private
  Hugging Face Dataset repository (the Space disk is ephemeral). DATA_REPO_2 (+ optional HF_TOKEN_2, ideally
  another account) adds a second, independent backup target.
- Nothing fails silently: write errors are logged and counted, unwritten lines are kept in memory and retried,
  backup successes/failures are tracked per target, `/health` reports them and an alert (Telegram, webhook or
  e-mail, whichever is configured) is sent when writing fails or a backup is overdue.
- Every record carries: time (UTC, ms), event_id, schema_version, kind, server, app_commit.
- Not stored: the CV link, IP address, name, e-mail, phone, keystrokes. The visitor ID is a random code in a
  browser cookie. Pseudonymous data that IS stored: age range, gender and the optional answers given while
  waiting (participant_info), a random participant code that links a person's visits, page interactions
  (clicks, time on page) and - covered by the main consent - the CV text with person names, e-mails, phone
  numbers and links masked (cv_maskele.py).
Field-by-field description of every event: docs/VERI_SOZLUGU.md (keep it in sync when adding fields).
"""

import json
import logging
import os
import subprocess
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = 2          # v1: no event_id/schema_version/app_commit, time in seconds

_lock = threading.Lock()
_schedulers = []            # [(repo_id, CommitScheduler)]
_data_dir: Path = None
_file: Path = None
_previous_dir: Path = None  # Events downloaded from previous runs (read-only)
_logger = logging.getLogger("event_log")
_pending = deque(maxlen=20000)   # lines that could not be written yet (retried on the next save)

SERVER_ID = os.environ.get("SERVER_ID") or uuid.uuid4().hex[:8]
BACKUP_MINUTES = max(1, int(os.environ.get("BACKUP_MINUTES", "2")))

EVENT_TYPES = {
    # server side
    "visit",
    "analysis_started",
    "analysis_completed",
    "analysis_error",
    "cv_rejected",       # analysis stopped on purpose (e.g. Europass headings not in English); no list shown
    "results_viewed",
    "results_shown",     # at first view of the results page: listings shown, order and score columns
    "project_feedback",
    "survey",
    "faq_question",      # FAQ assistant (ai/): matched item and score, not the question text
    "cv_text",           # masked CV text; with every new Europass link (covered by the main consent)
    "participant_info",  # optional answers given while waiting (country, residence, English level ...)
    "country_boost_choice",  # answer to "move the listings in <country of the CV language> to the top?"
    "country_filter",    # "country I want to go to" filter on the results page (set / changed / removed)
    # client side (browser, via /api/events): page interactions, never keystrokes or typed text
    "page_opened",
    "page_left",
    "tab_hidden",
    "tab_visible",
    "listing_seen",      # impression: the card was at least half visible for >= 1 s
    "listing_link_opened",
    "show_all_toggled",
    "scroll_depth",
}
CLIENT_EVENT_TYPES = {"page_opened", "page_left", "tab_hidden", "tab_visible", "listing_seen",
                      "listing_link_opened", "show_all_toggled", "scroll_depth"}

# health / alert state
_state = {
    "written": 0,
    "write_errors": 0,
    "last_write": None,
    "last_write_error": None,
    "last_write_error_time": None,
    "backups": {},          # repo -> {"last_ok", "last_error", "last_error_time", "errors", "pushes"}
    "started": time.time(),
    "hf_enabled": False,
}
_state_lock = threading.Lock()


def _now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _app_commit(project_root: Path):
    """APP_COMMIT env (set at deploy) or the git commit of the working copy (+ '-dirty' if it has changes)."""
    env = os.environ.get("APP_COMMIT")
    if env:
        return env
    try:
        rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=project_root, capture_output=True,
                             text=True, timeout=5).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=project_root,
                               capture_output=True, text=True, timeout=5).stdout.strip()
        return (rev + ("-dirty" if dirty else "")) or "unknown"
    except Exception:
        return "unknown"


APP_COMMIT = "unknown"


def _make_scheduler_class():
    from huggingface_hub import CommitScheduler

    class TrackedScheduler(CommitScheduler):
        """CommitScheduler that records the time of every successful push and every failure."""

        def push_to_hub(self):
            repo = self.repo_id
            try:
                out = super().push_to_hub()
            except Exception as e:
                with _state_lock:
                    b = _state["backups"].setdefault(repo, {"errors": 0, "pushes": 0})
                    b["errors"] = b.get("errors", 0) + 1
                    b["last_error"] = type(e).__name__
                    b["last_error_time"] = time.time()
                _logger.error(f"Backup to {repo} failed: {type(e).__name__}: {e}")
                raise
            with _state_lock:
                b = _state["backups"].setdefault(repo, {"errors": 0, "pushes": 0})
                b["last_ok"] = time.time()       # also when there was nothing new to upload
                b["pushes"] = b.get("pushes", 0) + 1
            return out

    return TrackedScheduler


def launch(project_root: Path, logger=None):
    """Prepares the logging system. Called once when the application starts."""
    global _data_dir, _file, _previous_dir, _logger, APP_COMMIT
    if logger is not None:
        _logger = logger
    APP_COMMIT = _app_commit(project_root)

    _data_dir = Path(os.environ.get("DATA_DIR", project_root / "outputs" / "user_data"))
    new = _data_dir / "new"
    new.mkdir(parents=True, exist_ok=True)
    date = datetime.now(timezone.utc).strftime("%Y%m%d")
    _file = new / f"events_{date}_{SERVER_ID}.jsonl"

    targets = []
    if os.environ.get("HF_TOKEN") and os.environ.get("DATA_REPO"):
        targets.append((os.environ["DATA_REPO"], os.environ["HF_TOKEN"]))
    if os.environ.get("DATA_REPO_2"):
        token2 = os.environ.get("HF_TOKEN_2") or os.environ.get("HF_TOKEN")
        if token2:
            targets.append((os.environ["DATA_REPO_2"], token2))

    if not targets:
        # Loud on purpose: on the Space this means every event is lost at the next restart
        _logger.warning(f"⚠️  NO BACKUP: events are written only to the local file {_file} "
                        f"(set HF_TOKEN + DATA_REPO). Fine for local tests, NOT for the study.")
    else:
        try:
            from huggingface_hub import snapshot_download
            Scheduler = _make_scheduler_class()
            repo1, token1 = targets[0]
            _previous_dir = _data_dir / "previous"
            try:   # data of previous runs for the stats (read-only)
                snapshot_download(repo_id=repo1, repo_type="dataset", token=token1,
                                  local_dir=str(_previous_dir), allow_patterns=["data/*.jsonl"])
            except Exception as e:  # the repository may still be empty
                _logger.info(f"Could not download previous data (may be the first run): {e}")
            for repo, token in targets:
                with _state_lock:
                    _state["backups"][repo] = {"errors": 0, "pushes": 0, "last_ok": None}
                s = Scheduler(repo_id=repo, repo_type="dataset", folder_path=str(new), path_in_repo="data",
                              every=BACKUP_MINUTES, private=True, token=token)
                _schedulers.append((repo, s))
                _logger.info(f"☁️  Events are backed up every {BACKUP_MINUTES} min to the {repo} dataset repository")
            _state["hf_enabled"] = True
        except Exception as e:
            _logger.error(f"❌ Could not start the HF backup, only local logging will be used: {e}")
            with _state_lock:
                _state["last_write_error"] = f"backup start: {type(e).__name__}"
                _state["last_write_error_time"] = time.time()

    threading.Thread(target=_watchdog, name="event-log-watchdog", daemon=True).start()


def _locks():
    """Every scheduler lock (so no backup reads a half-written line) or the module lock."""
    return [s.lock for _, s in _schedulers] or [_lock]


def save(kind: str, **fields) -> bool:
    """Records an event. Never stops the application, but never fails silently either:
    errors are logged and counted, and the line is kept in memory and retried on the next call."""
    if kind not in EVENT_TYPES:
        raise ValueError(f"Unknown event type: {kind}")
    record = {
        "time": _now_iso(),
        "event_id": fields.pop("event_id", None) or uuid.uuid4().hex,
        "schema_version": SCHEMA_VERSION,
        "kind": kind,
        "server": SERVER_ID,
        "app_commit": APP_COMMIT,
        **fields,
    }
    try:
        line = json.dumps(record, ensure_ascii=False, default=str) + "\n"
    except Exception as e:
        _record_error(f"serialize {kind}: {type(e).__name__}")
        return False
    if _file is None:     # launch() not called (tests / scripts): keep it so nothing is lost
        _pending.append(line)
        return False
    locks = _locks()
    try:
        for lk in locks:
            lk.acquire()
        try:
            with open(_file, "a", encoding="utf-8") as f:
                while _pending:                   # older unwritten lines first, order is kept
                    f.write(_pending[0])
                    _pending.popleft()
                f.write(line)
        finally:
            for lk in reversed(locks):
                lk.release()
    except Exception as e:
        _pending.append(line)
        _record_error(f"write {kind}: {type(e).__name__}: {e}")
        return False
    with _state_lock:
        _state["written"] += 1
        _state["last_write"] = time.time()
    return True


def _record_error(msg):
    with _state_lock:
        _state["write_errors"] += 1
        _state["last_write_error"] = msg
        _state["last_write_error_time"] = time.time()
    _logger.error(f"❌ event_log: {msg} (pending in memory: {len(_pending)})")


def health(detail=False) -> dict:
    """Status for /health (summary) and /admin/health (detail).
    'degraded' = a write error in the last 10 minutes, unwritten lines in memory, or an overdue backup."""
    now = time.time()
    overdue_after = max(3 * BACKUP_MINUTES * 60, 15 * 60)
    with _state_lock:
        s = json.loads(json.dumps(_state, default=str))
    problems = []
    if _file is None:
        problems.append("not_launched")
    if _pending:
        problems.append("unwritten_events")
    if s["last_write_error_time"] and now - s["last_write_error_time"] < 600:
        problems.append("recent_write_error")
    backups = {}
    for repo, b in s["backups"].items():
        ref = b.get("last_ok") or s["started"]
        late = now - ref > overdue_after
        if late:
            problems.append(f"backup_overdue:{repo}")
        backups[repo] = {"last_ok_age_sec": None if not b.get("last_ok") else round(now - b["last_ok"]),
                         "overdue": late, "errors": b.get("errors", 0), "pushes": b.get("pushes", 0),
                         "last_error": b.get("last_error")}
    out = {"status": "degraded" if problems else "ok", "backup_enabled": s["hf_enabled"]}
    if detail:
        out.update({"problems": problems, "written": s["written"], "write_errors": s["write_errors"],
                    "last_write_age_sec": None if not s["last_write"] else round(now - s["last_write"]),
                    "last_write_error": s["last_write_error"], "pending_in_memory": len(_pending),
                    "backups": backups, "backup_minutes": BACKUP_MINUTES, "server": SERVER_ID,
                    "app_commit": APP_COMMIT, "schema_version": SCHEMA_VERSION,
                    "file": str(_file) if _file else None})
    return out


# ---------------------------------------------------------------------------------------------- alerts
_last_alert = {}


def _send_alert(text: str):
    """Sends to every configured channel: Telegram (TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID), a webhook
    (ALERT_WEBHOOK_URL; Slack/Discord-compatible JSON) and e-mail (ALERT_SMTP_HOST, ALERT_SMTP_PORT,
    ALERT_SMTP_USER, ALERT_SMTP_PASS, ALERT_EMAIL_TO). Returns the number of channels that worked."""
    import urllib.parse
    import urllib.request
    text = f"[FAIR-PASS {SERVER_ID}] {text}"
    ok = 0
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if tok and chat:
        try:
            data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
            urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", data=data, timeout=10)
            ok += 1
        except Exception as e:
            _logger.error(f"Telegram alert failed: {type(e).__name__}")
    hook = os.environ.get("ALERT_WEBHOOK_URL")
    if hook:
        try:
            req = urllib.request.Request(hook, data=json.dumps({"text": text, "content": text}).encode(),
                                         headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=10)
            ok += 1
        except Exception as e:
            _logger.error(f"Webhook alert failed: {type(e).__name__}")
    host, to = os.environ.get("ALERT_SMTP_HOST"), os.environ.get("ALERT_EMAIL_TO")
    if host and to:
        try:
            import smtplib
            from email.message import EmailMessage
            m = EmailMessage()
            m["Subject"], m["From"], m["To"] = "FAIR-PASS alert", os.environ.get("ALERT_SMTP_USER", to), to
            m.set_content(text)
            with smtplib.SMTP_SSL(host, int(os.environ.get("ALERT_SMTP_PORT", "465")), timeout=15) as srv:
                if os.environ.get("ALERT_SMTP_USER"):
                    srv.login(os.environ["ALERT_SMTP_USER"], os.environ.get("ALERT_SMTP_PASS", ""))
                srv.send_message(m)
            ok += 1
        except Exception as e:
            _logger.error(f"E-mail alert failed: {type(e).__name__}")
    return ok


def _alert_once(key: str, text: str, every_sec=1800):
    now = time.time()
    if now - _last_alert.get(key, 0) >= every_sec:
        _last_alert[key] = now
        _logger.error(f"🚨 ALERT: {text}")
        _send_alert(text)


def _watchdog():
    """Checks every minute; alerts at most every 30 min per problem."""
    seen_errors = 0
    time.sleep(60)
    while True:
        try:
            h = health(detail=True)
            if h["write_errors"] > seen_errors:
                _alert_once("write", f"Event write failed {h['write_errors'] - seen_errors}x "
                                     f"(last: {h['last_write_error']}); {h['pending_in_memory']} events only in memory.")
                seen_errors = h["write_errors"]
            for repo, b in h["backups"].items():
                if b["overdue"]:
                    _alert_once(f"backup:{repo}", f"Backup to {repo} overdue (last ok {b['last_ok_age_sec']} s ago, "
                                                  f"errors {b['errors']}, last {b['last_error']}).")
            if not h["backup_enabled"] and os.environ.get("REQUIRE_BACKUP") == "1":
                _alert_once("no_backup", "No backup target is configured (HF_TOKEN + DATA_REPO).", every_sec=6 * 3600)
        except Exception as e:
            _logger.error(f"event_log watchdog error: {type(e).__name__}: {e}")
        time.sleep(60)


# ---------------------------------------------------------------------------------------------- reading
def all_events():
    """Returns all events on this server and (if any) from previous runs."""
    files = []
    if _data_dir is not None:
        files += sorted((_data_dir / "new").glob("*.jsonl"))
    if _previous_dir is not None and _previous_dir.exists():
        local_names = {d.name for d in files}
        files += [d for d in sorted(_previous_dir.rglob("*.jsonl")) if d.name not in local_names]
    return read_jsonl(files)


def read_jsonl(files):
    events = []
    for d in files:
        try:
            with open(d, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            events.append(json.loads(line))
                        except json.JSONDecodeError:
                            continue
        except FileNotFoundError:
            continue
    return events


def backup_now():
    """Uploads the pending events to every backup target immediately (for the admin panel)."""
    for _, s in _schedulers:
        s.trigger()
    return bool(_schedulers)
