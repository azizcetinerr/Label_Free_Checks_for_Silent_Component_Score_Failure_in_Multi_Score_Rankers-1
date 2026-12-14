"""Additional arm of modules B/M (pre-registration §5 B "additional arm"): what if Turkish-content CVs are machine
translated into English?

Input: the PARSED text of the controlled copies with "dil=tr_icerik" (the text the web sends to the ranker).
Each line is translated separately (the parser's line structure is kept). The letter is not translated (v3_noL does
not use it). Output id "<base>|dil=tr_mt"; the ground truth is that of the same person (controlled world).

Model: Helsinki-NLP/opus-mt-tr-en, revision refs/pr/3 (the safetensors conversion by Hugging Face's SFconvertbot; the
.bin weights on the main branch cannot be loaded with torch < 2.6 and the environment was not changed). Decoding: the
model's generation_config (beam search, no sampling) -> deterministic. Model and commit are written to `mt_bilgi.json`.

    python simulasyon/deneyler/mt_uret.py --cikti simulasyon/calismalar/2026-12-13_mt/girdi.jsonl
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
from ortak import CALISMALAR, jsonl_oku, jsonl_yaz  # noqa: E402

MODEL, REVIZYON = "Helsinki-NLP/opus-mt-tr-en", "refs/pr/3"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--girdi", default=str(CALISMALAR / "2026-12-12_kontrollu" / "girdi.jsonl"))
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--parti", type=int, default=16)
    a = ap.parse_args()
    import torch
    from huggingface_hub import HfApi
    from transformers import MarianMTModel, MarianTokenizer

    torch.manual_seed(0)
    tok = MarianTokenizer.from_pretrained(MODEL, revision=REVIZYON)
    mod = MarianMTModel.from_pretrained(MODEL, revision=REVIZYON, use_safetensors=True).eval()
    kaynak = [g for g in jsonl_oku(a.girdi) if g["id"].endswith("|dil=tr_icerik")]
    satirlar = sorted({s for g in kaynak for s in g["metin"].splitlines() if s.strip()})
    t0, ceviri = time.time(), {}
    with torch.no_grad():
        for i in range(0, len(satirlar), a.parti):
            p = satirlar[i:i + a.parti]
            b = tok(p, return_tensors="pt", padding=True, truncation=True, max_length=256)
            ceviri.update(zip(p, tok.batch_decode(mod.generate(**b, max_new_tokens=256), skip_special_tokens=True)))
    cikti = [{"id": g["id"].replace("|dil=tr_icerik", "|dil=tr_mt"),
              "metin": "\n".join(ceviri.get(s, s) if s.strip() else s for s in g["metin"].splitlines()),
              "mektup": g.get("mektup", "")} for g in kaynak]
    yol = Path(a.cikti)
    yol.parent.mkdir(parents=True, exist_ok=True)
    jsonl_yaz(yol, cikti)
    (yol.parent / "mt_bilgi.json").write_text(json.dumps({
        "model": MODEL, "revizyon": REVIZYON, "commit": HfApi().model_info(MODEL, revision=REVIZYON).sha,
        "generation_config": mod.generation_config.to_dict(), "n_cv": len(cikti), "n_benzersiz_satir": len(satirlar),
        "sure_sn": round(time.time() - t0, 1), "tarih": dt.datetime.now().isoformat(timespec="seconds"),
        "komut": " ".join(sys.argv)}, ensure_ascii=False, indent=2, default=str))
    print(len(cikti), "CV,", len(satirlar), "satır çevrildi →", yol)


if __name__ == "__main__":
    main()
