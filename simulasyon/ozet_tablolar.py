"""Combined summary from the metrik_kisi.csv files of the 10 pure runs: ozet/ablasyon.csv (A+B), ozet/ablasyon_yari.csv.
Plain mean of the person-system rows (persons with a parse error excluded; their rows have the system 'HATA')."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

SIM = Path(__file__).resolve().parent
sys.path.insert(0, str(SIM))
from analiz_ortak import SAF, hazir, metrik, tablo_yaz  # noqa: E402

m = pd.concat([metrik(a) for a in SAF if hazir(a)])
m = m[m["sistem"] != "HATA"]
c = ["nDCG@10_b", "P@10_b", "nDCG@10", "ihlal@10", "ILD@10"]
tablo_yaz(m.groupby("sistem")[c].mean().reset_index().assign(n=m.groupby("sistem").size().to_numpy()), SIM / "ozet" / "ablasyon.csv", 4)
tablo_yaz(m.groupby(["sistem", "yari"])[c].mean().reset_index(), SIM / "ozet" / "ablasyon_yari.csv", 4)
print("ozet/ablasyon*.csv yazıldı")
