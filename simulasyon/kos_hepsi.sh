#!/bin/zsh
# Main runs (ANALIZ_PLANI.md §2), in order. If interrupted, restart with the same command: each step resumes from
# its intermediate file and finished steps (metrik_kisi.csv exists) are skipped. Logs: simulasyon/calismalar/loglar/
set -u
cd "$(dirname "$0")/.."
PY=${PY:-$HOME/miniconda3/envs/tubitak-env/bin/python}
C=simulasyon/calismalar
L=$C/loglar
D=simulasyon/dunya/cikti
TARIH=2026-12-12
mkdir -p $L

adim() {   # adim <world> <name> <seed> [extra arguments...]
  local dunya=$1 ad=$2 tohum=$3; shift 3
  local kl=$C/${TARIH}_$ad
  if [[ -f $kl/metrik_kisi.csv ]]; then echo "atla $ad"; return; fi
  echo "$(date '+%F %T') basla $ad"
  $PY simulasyon/cekirdek/kos.py --dunya $D/$dunya --ad $ad --tohum $tohum --klasor $kl --on-hesap "$@" > $L/$ad.kos.log 2>&1 \
    || { echo "HATA kos $ad"; return 1; }
  $PY simulasyon/cekirdek/degerlendir.py --calisma $kl --dunya $D/$dunya > $L/$ad.deg.log 2>&1 \
    || { echo "HATA degerlendir $ad"; return 1; }
  echo "$(date '+%F %T') bitti $ad"
}

for t in 1 2 3 4 5; do
  for y in A B; do
    adim saf_t${t}_$y saf_t${t}_$y $t
    adim saf_t${t}_$y saf_t${t}_${y}_tam $t --cv-alani cv_tam --mektupsuz
  done
done
for w in ek_t1_A:1 ek_t2_A:2 ek_t3_A:3 ek_t1_B:1; do
  adim ${w%%:*} ${w%%:*} ${w##*:}
done
echo "$(date '+%F %T') HEPSI BITTI"
