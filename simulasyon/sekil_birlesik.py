"""Figure 3+4 (paper v2): one two-panel figure from the numbers in sekil1_sistemler.csv and sekil3_kanit_auc.csv.
No new computation; the same values that sekiller.py plots, at page width (17 cm), smallest text 7 pt.
    python simulasyon/sekil_birlesik.py [figures_folder]
"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "sekiller"
RENK = ["#257de0", "#f47230", "#00b894"]; ISARET = ["o", "s", "^"]
METIN, IKINCIL, IZGARA = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 7.5, "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "legend.fontsize": 7, "axes.edgecolor": IKINCIL, "axes.labelcolor": METIN, "xtick.color": IKINCIL,
                     "ytick.color": IKINCIL, "font.family": "DejaVu Sans", "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 300, "pdf.fonttype": 42})
DIL = {"en": "English CV", "es_de": "Spanish/German CV", "tr": "Turkish-content CV"}
KISA = {"en": "English", "es_de": "Spanish/German", "tr": "Turkish content"}
v = pd.read_csv(D / "sekil1_sistemler.csv"); a = pd.read_csv(D / "sekil3_kanit_auc.csv")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.69, 2.4), gridspec_kw={"width_ratios": [0.85, 1], "wspace": 1.05})
sis = list(dict.fromkeys(v["sistem"]))
y0 = np.arange(len(sis))[::-1]
for j, g in enumerate(DIL):
    h = v[v["dil_grubu"] == g].set_index("sistem").loc[sis]
    yy = y0 + (1 - j) * 0.22
    ax1.errorbar(h["ort"], yy, xerr=[h["ort"] - h["ga_alt"], h["ga_ust"] - h["ort"]], fmt=ISARET[j], color=RENK[j],
                 ms=4.5, lw=1.2, capsize=0, label=DIL[g], mec="white", mew=0.6)
ax1.set_yticks(y0, sis); ax1.set_xlabel("nDCG@10 (skill-based relevance)"); ax1.set_xlim(0, 0.75)
ax1.grid(axis="x", color=IZGARA, lw=0.6); ax1.set_axisbelow(True)
ax1.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2, frameon=False, handletextpad=0.2, columnspacing=0.8)
ax1.text(-0.62, 1.27, "a", transform=ax1.transAxes, fontweight="bold", fontsize=8.5)

etiket = {"acik": "listed", "ikisi": "listed + described", "ortuk": "described only"}
sira = list(zip(a["dil_grubu"], a["mod"]))
y = np.arange(len(sira))[::-1]
for j, (c, et) in enumerate((("auc_M", "M (embedding similarity)"), ("auc_E", "E (NLI evidence)"))):
    ax2.plot(a[c], y + (0.12 if j == 0 else -0.12), ISARET[j], color=RENK[j], ms=5, label=et, mec="white", mew=0.6, ls="none")
ax2.axvline(0.5, color=IKINCIL, lw=0.8, ls=(0, (3, 2)))
ax2.set_yticks(y, [f"{KISA[g]}: {etiket[mo]}" for g, mo in sira])
ax2.set_xlabel("AUC: skill held vs not held"); ax2.set_xlim(0.4, 1.0)
ax2.grid(axis="x", color=IZGARA, lw=0.6); ax2.set_axisbelow(True)
ax2.legend(loc="lower center", bbox_to_anchor=(0.3, 1.0), ncol=2, frameon=False, handletextpad=0.3, columnspacing=0.8)
ax2.text(-0.98, 1.27, "b", transform=ax2.transAxes, fontweight="bold", fontsize=8.5)
for ext in ("pdf", "png"):
    fig.savefig(D / f"sekil_birlesik_sistem_auc.{ext}", bbox_inches="tight", facecolor="white")
