#!/bin/bash
# AFTER the main chain (kos_hepsi.sh): runs of the controlled copies (D/E/M) and of the determinism test (M).
# Estimated time ~1.3 hours. Resumes where it stopped (metin_kos.py *_ara.pkl).
set -u
cd "$(dirname "$0")/.."
PY=~/miniconda3/envs/tubitak-env/bin/python
L=simulasyon/calismalar/loglar
until grep -q "HEPSI BITTI" $L/zincir.log; do sleep 120; done
C=simulasyon/calismalar/2026-12-12_kontrollu
I=simulasyon/calismalar/2026-12-12_saf_t1_A
mkdir -p $C
$PY - <<'P'
import json
from pathlib import Path
src = Path("simulasyon/dunya/cikti/kontrollu/kisiler.jsonl")
out = Path("simulasyon/calismalar/2026-12-12_kontrollu/girdi.jsonl")
with out.open("w") as f:
    for l in src.open():
        k = json.loads(l)
        f.write(json.dumps({"id": k["id"], "metin": k["metin"], "mektup": k["mektup"]["metin"] if k["mektup"] else ""}, ensure_ascii=False) + "\n")
B = Path("simulasyon/calismalar/2026-12-12_belirlenimcilik"); B.mkdir(exist_ok=True)
ayr = [json.loads(l) for l in open("simulasyon/calismalar/2026-12-12_saf_t1_A/ayristirma.jsonl")]
ayr = [r for r in ayr if not r["hata"]][:20]
with (B / "girdi.jsonl").open("w") as f:
    for r in ayr:
        f.write(json.dumps({"id": r["id"], "metin": r["metin"]}, ensure_ascii=False) + "\n")
P
echo "$(date '+%F %T') basla kontrollu" >> $L/zincir_ek.log
$PY simulasyon/deneyler/metin_kos.py --ad kontrollu --girdi $C/girdi.jsonl --ilan-calismasi $I --cikti $C/kontrollu_ara.pkl > $L/kontrollu.log 2>&1 || echo "HATA kontrollu" >> $L/zincir_ek.log
B=simulasyon/calismalar/2026-12-12_belirlenimcilik
for kol in mps_1 mps_2 cpu_1 cpu_2; do
  echo "$(date '+%F %T') basla belirlenimcilik $kol" >> $L/zincir_ek.log
  $PY simulasyon/deneyler/metin_kos.py --ad belirlenimcilik_$kol --girdi $B/girdi.jsonl --ilan-calismasi $I --onbelleksiz --cihaz ${kol%_*} --cikti $B/${kol}_ara.pkl > $L/belirlenimcilik_$kol.log 2>&1 || echo "HATA $kol" >> $L/zincir_ek.log
done
echo "$(date '+%F %T') EK BITTI" >> $L/zincir_ek.log
