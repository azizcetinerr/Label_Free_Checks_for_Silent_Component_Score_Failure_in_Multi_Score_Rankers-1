#!/bin/bash
# Additional runs of module M: format transformations (cached) and thread-count arms (uncached, CPU).
set -u
cd "$(dirname "$0")/.."
PY=~/miniconda3/envs/tubitak-env/bin/python
L=simulasyon/calismalar/loglar
I=simulasyon/calismalar/2026-12-12_saf_t1_A
C=simulasyon/calismalar/2026-12-12_bicim
B=simulasyon/calismalar/2026-12-12_belirlenimcilik
$PY simulasyon/deneyler/metin_kos.py --ad bicim --girdi $C/girdi.jsonl --ilan-calismasi $I --cikti $C/bicim_ara.pkl > $L/bicim.log 2>&1 || echo "HATA bicim"
for t in 1 2 4; do
  $PY simulasyon/deneyler/metin_kos.py --ad belirlenimcilik_thr$t --girdi $B/girdi.jsonl --ilan-calismasi $I --onbelleksiz --cihaz cpu --thread $t --cikti $B/thr${t}_ara.pkl > $L/belirlenimcilik_thr$t.log 2>&1 || echo "HATA thr$t"
done
echo BICIM BITTI
