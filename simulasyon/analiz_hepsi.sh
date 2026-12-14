#!/bin/bash
# Runs all module analyses in order (after the runs have finished). Runs no model (except the dense baseline, from the cache).
set -u
cd "$(dirname "$0")/.."
PY=~/miniconda3/envs/tubitak-env/bin/python
L=simulasyon/calismalar/loglar
for m in modul_A_ayristirici/analiz.py modul_B_cv_beceri/analiz.py modul_C_ilan_beceri/analiz.py \
         modul_D_eslestirme/analiz.py modul_E_kanit/analiz.py modul_F_mektup/analiz.py modul_H_web/analiz.py \
         modul_I_kisitlar/analiz.py modul_K_memnuniyet/analiz.py modul_L_adalet/analiz.py \
         modul_J_geri_bildirim/simule.py deneyler/kontrollu_analiz.py modul_D_eslestirme/kesif_bm25.py \
         modul_D_eslestirme/ekilmis.py deneyler/mt_analiz.py \
         ozet_tablolar.py sekiller.py; do
  echo "$(date '+%T') $m"
  $PY simulasyon/$m > $L/analiz_$(basename $m .py)_$(basename $(dirname $m)).log 2>&1 || echo "  HATA $m (bkz. $L/analiz_$(basename $m .py)_$(basename $(dirname $m)).log)"
done
echo "$(date '+%T') analizler bitti"
