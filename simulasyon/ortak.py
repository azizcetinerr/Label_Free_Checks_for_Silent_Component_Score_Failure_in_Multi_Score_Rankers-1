"""Shared helpers of the simulation: paths, run folder and the config.json record.

Every experiment opens simulasyon/calismalar/<date>_<name>/ with `calisma_ac(ad, tohum, args)`; config.json (seed,
arguments, git commit, dirty files, package versions, pip freeze summary) is written into the folder.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

SIM = Path(__file__).resolve().parent
KOK = SIM.parent
CALISMALAR = SIM / "calismalar"
if str(KOK) not in sys.path:
    sys.path.insert(0, str(KOK))

# Production files that determine the ranker's behaviour: they may be uncommitted (on 2026-12-12
# v3_ranker.py was not tracked), so their content hashes are recorded as well.
URETIM_DOSYALARI = ("src/scoring/v3_ranker.py", "src/data_collection/cv_parser.py",
                    "src/skill_extraction/skill_extractor.py", "src/utils/data_cleaner.py", "config/config.yaml",
                    "web_public/app.py", "web_public/katilimci_bilgisi.py", "web_public/cv_maskele.py")
PAKETLER = ("numpy", "pandas", "torch", "transformers", "sentence-transformers", "spacy", "skillNer",
            "scikit-learn", "rank-bm25", "selenium", "pyarrow", "scipy")


def _cmd(args) -> str:
    try:
        return subprocess.run(args, cwd=KOK, capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception as e:  # noqa: BLE001
        return f"<{type(e).__name__}>"


def ortam() -> dict:
    from importlib import metadata
    surum = {}
    for p in PAKETLER:
        try:
            surum[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            surum[p] = None
    freeze = _cmd([sys.executable, "-m", "pip", "freeze"])
    kirli = [s for s in _cmd(["git", "status", "--porcelain"]).splitlines() if s[3:].startswith(("src/", "web_public/", "config/"))]
    return {
        "git_commit": _cmd(["git", "rev-parse", "HEAD"]),
        "uretim_kodunda_commitlenmemis_degisiklik": kirli,   # src/web_public/config: if different from the commit
        "uretim_dosyasi_sha1": {f: (hashlib.sha1((KOK / f).read_bytes()).hexdigest() if (KOK / f).exists() else None)
                                for f in URETIM_DOSYALARI},
        "python": sys.version.split()[0], "platform": platform.platform(), "paketler": surum,
        "pip_freeze_sha1": hashlib.sha1(freeze.encode()).hexdigest(), "pip_freeze_satir": len(freeze.splitlines()),
    }


def calisma_ac(ad: str, tohum, args=None, klasor: str | None = None) -> Path:
    """Opens the run folder (reuses it if it exists: an interrupted run resumes) and writes/updates config.json."""
    yol = Path(klasor) if klasor else CALISMALAR / f"{dt.date.today().isoformat()}_{ad}"
    yol.mkdir(parents=True, exist_ok=True)
    cfg = {"ad": ad, "tohum": tohum, "baslangic": dt.datetime.now().isoformat(timespec="seconds"),
           "komut": " ".join(sys.argv), "args": {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(args).items()} if args else {},
           **ortam()}
    onceki = yol / "config.json"
    if onceki.exists():
        eski = json.loads(onceki.read_text())
        cfg["onceki_baslangiclar"] = eski.get("onceki_baslangiclar", []) + [eski.get("baslangic")]
    onceki.write_text(json.dumps(cfg, ensure_ascii=False, indent=2))
    return yol


def jsonl_oku(yol) -> list:
    with open(yol, encoding="utf-8") as f:
        return [json.loads(s) for s in f if s.strip()]


def jsonl_yaz(yol, satirlar):
    Path(yol).parent.mkdir(parents=True, exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        for s in satirlar:
            f.write(json.dumps(s, ensure_ascii=False, default=str) + "\n")
