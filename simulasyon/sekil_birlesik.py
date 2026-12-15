"""Two-panel paper figure from the numbers of sekil1_sistemler.csv and sekil3_kanit_auc.csv."""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

RENK = ["#257de0", "#f47230", "#00b894"]
ISARET = ["o", "s", "^"]
METIN, IKINCIL, IZGARA = "#191919", "#666666", "#e6e6e6"
DIL = {"en": "English CV", "es_de": "Spanish/German CV", "tr": "Turkish-content CV"}
KISA = {"en": "English", "es_de": "Spanish/German", "tr": "Turkish content"}
MOD = {"acik": "listed", "ikisi": "listed + described", "ortuk": "described only"}
PUAN = (("auc_M", "M (embedding similarity)", 0.12), ("auc_E", "E (NLI evidence)", -0.12))


def sistem_paneli(ax, v):
    sistemler = list(dict.fromkeys(v["sistem"]))
    y = np.arange(len(sistemler))[::-1]
    for j, (grup, ad) in enumerate(DIL.items()):
        h = v[v["dil_grubu"] == grup].set_index("sistem").loc[sistemler]
        ax.errorbar(h["ort"], y + (1 - j) * 0.22, xerr=[h["ort"] - h["ga_alt"], h["ga_ust"] - h["ort"]],
                    fmt=ISARET[j], color=RENK[j], ms=4.5, lw=1.2, capsize=0, label=ad, mec="white", mew=0.6)
    ax.set_yticks(y, sistemler)
    ax.set_xlabel("nDCG@10 (skill-based relevance)")
    ax.set_xlim(0, 0.75)


def auc_paneli(ax, a):
    y = np.arange(len(a))[::-1]
    for j, (sutun, ad, kayma) in enumerate(PUAN):
        ax.plot(a[sutun], y + kayma, ISARET[j], color=RENK[j], ms=5, label=ad, mec="white", mew=0.6, ls="none")
    ax.axvline(0.5, color=IKINCIL, lw=0.8, ls=(0, (3, 2)))
    ax.set_yticks(y, [f"{KISA[grup]}: {MOD[mod]}" for grup, mod in zip(a["dil_grubu"], a["mod"])])
    ax.set_xlabel("AUC: skill held vs not held")
    ax.set_xlim(0.4, 1.0)


def panel_bicimi(ax, harf, harf_x, lejant_x, bosluk):
    ax.grid(axis="x", color=IZGARA, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="lower center", bbox_to_anchor=(lejant_x, 1.0), ncol=2, frameon=False, handletextpad=bosluk,
              columnspacing=0.8)
    ax.text(harf_x, 1.27, harf, transform=ax.transAxes, fontweight="bold", fontsize=8.5)


def main():
    klasor = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "sekiller"
    plt.rcParams.update({
        "font.size": 7.5, "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
        "axes.edgecolor": IKINCIL, "axes.labelcolor": METIN, "xtick.color": IKINCIL, "ytick.color": IKINCIL,
        "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 300,
        "pdf.fonttype": 42})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.69, 2.4), gridspec_kw={"width_ratios": [0.85, 1], "wspace": 1.05})
    sistem_paneli(ax1, pd.read_csv(klasor / "sekil1_sistemler.csv"))
    auc_paneli(ax2, pd.read_csv(klasor / "sekil3_kanit_auc.csv"))
    panel_bicimi(ax1, "a", -0.62, 0.4, 0.2)
    panel_bicimi(ax2, "b", -0.98, 0.3, 0.3)
    for uzanti in ("pdf", "png"):
        fig.savefig(klasor / f"sekil_birlesik_sistem_auc.{uzanti}", bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    main()
