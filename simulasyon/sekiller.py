"""Paper/report figures (at most 3). The numbers each figure plots are written next to it as CSV (table view).
Width: column 3.5 in / page 7.2 in; smallest text 7 pt. Colours: a validated categorical palette (blue, orange, teal);
identity is also encoded by marker shape (contrast warning: colour alone does not carry it).

    python simulasyon/sekiller.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

SIM = Path(__file__).resolve().parent
sys.path.insert(0, str(SIM))
from analiz_ortak import bootstrap_ozet  # noqa: E402

OUT = SIM / "sekiller"
RENK = ["#257de0", "#f47230", "#00b894"]
ISARET = ["o", "s", "^"]
METIN, IKINCIL, IZGARA = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 7.5, "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "legend.fontsize": 7, "axes.edgecolor": IKINCIL, "axes.labelcolor": METIN, "xtick.color": IKINCIL,
                     "ytick.color": IKINCIL, "font.family": "DejaVu Sans", "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 300})
DIL = {"en": "English CV", "es_de": "Spanish/German CV", "tr": "Turkish-content CV"}


def _kaydet(fig, ad, veri):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{ad}.png", bbox_inches="tight", facecolor="white")
    fig.savefig(OUT / f"{ad}.pdf", bbox_inches="tight", facecolor="white")
    veri.round(4).to_csv(OUT / f"{ad}.csv", index=False)
    plt.close(fig)


def sekil1():
    """nDCG@10 (rel_beceri) by system and CV language group, 95% bootstrap CI. Halves A+B together."""
    d = pd.read_csv(SIM / "modul_D_eslestirme" / "kesif_cv_yalniz.csv")
    d["dil_grubu"] = d["cv_dil"].map(lambda x: "en" if x in ("en", "karisik_baslik") else ("tr" if x.startswith("tr") else "es_de"))
    sis = [("v3_noL", "v3 (web, no L)"), ("yalniz_M", "M only"), ("tfidf_cv", "TF-IDF (CV only)"), ("bm25_cv", "BM25 (CV only)")]
    rows = []
    for s, et in sis:
        for g in DIL:
            b = bootstrap_ozet(d.loc[d["dil_grubu"] == g, s].to_numpy())
            rows.append({"sistem": et, "dil_grubu": g, "ort": b["ort"], "ga_alt": b["ga_alt"], "ga_ust": b["ga_ust"], "n": b["n"]})
    v = pd.DataFrame(rows)
    fig, ax = plt.subplots(figsize=(3.5, 2.2))
    y0 = np.arange(len(sis))[::-1]
    for j, g in enumerate(DIL):
        h = v[v["dil_grubu"] == g]
        yy = y0 + (1 - j) * 0.22
        ax.errorbar(h["ort"], yy, xerr=[h["ort"] - h["ga_alt"], h["ga_ust"] - h["ort"]], fmt=ISARET[j], color=RENK[j],
                    ms=4.5, lw=1.2, capsize=0, label=DIL[g], mec="white", mew=0.6)
    ax.set_yticks(y0, [e for _, e in sis])
    ax.set_xlabel("nDCG@10 (skill-based relevance)")
    ax.set_xlim(0, 0.75)
    ax.grid(axis="x", color=IZGARA, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=3, frameon=False, handletextpad=0.2, columnspacing=0.8)
    _kaydet(fig, "sekil1_sistemler", v)


def sekil2():
    """MMR λ curve, English CVs only (as G_mmr_egrisi.csv is produced) (nDCG@10 and ILD@10 in separate panels, one-axis rule)."""
    m = pd.read_csv(SIM / "modul_D_eslestirme" / "G_mmr_egrisi.csv")
    m = m.groupby("lambda")[["nDCG10_b", "ILD10", "n"]].apply(lambda g: pd.Series({"nDCG10_b": np.average(g["nDCG10_b"], weights=g["n"]),
                                                       "ILD10": np.average(g["ILD10"], weights=g["n"])})).reset_index()
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.1))
    for ax, c, et, j in ((axs[0], "nDCG10_b", "nDCG@10 (skill-based)", 0), (axs[1], "ILD10", "ILD@10 (diversity)", 1)):
        ax.plot(m["lambda"], m[c], color=RENK[j], lw=2, marker=ISARET[j], ms=4.5, mec="white", mew=0.6)
        ax.axvline(0.7, color=IKINCIL, lw=0.8, ls=(0, (3, 2)))
        ax.text(0.71, ax.get_ylim()[0] + 0.02 * np.ptp(ax.get_ylim()), "web: λ = 0.7", color=IKINCIL, fontsize=7)
        ax.set_xlabel("MMR λ (1.0 = no diversification); English CVs")
        ax.set_ylabel(et)
        ax.grid(axis="y", color=IZGARA, lw=0.6)
        ax.set_axisbelow(True)
    _kaydet(fig, "sekil2_mmr", m)


def sekil3():
    """E (NLI evidence) and M (embedding similarity): AUC (present vs absent) by how the skill is written in the CV, by
    language group."""
    a = pd.read_csv(SIM / "modul_E_kanit" / "auc_mod.csv")
    a = a.groupby(["dil_grubu", "mod"])[["auc_E", "auc_M", "n_var"]].apply(lambda g: pd.Series({"auc_E": np.average(g["auc_E"], weights=g["n_var"]),
                                                                    "auc_M": np.average(g["auc_M"], weights=g["n_var"]),
                                                                    "n_var": g["n_var"].sum()})).reset_index()
    sira = [(g, mo) for g in DIL for mo in ("acik", "ikisi", "ortuk") if ((a["dil_grubu"] == g) & (a["mod"] == mo)).any()]
    etiket = {"acik": "listed", "ikisi": "listed + described", "ortuk": "described only"}
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    y = np.arange(len(sira))[::-1]
    for j, (c, et) in enumerate((("auc_M", "M (embedding similarity)"), ("auc_E", "E (NLI evidence)"))):
        vals = [float(a[(a["dil_grubu"] == g) & (a["mod"] == mo)][c].iloc[0]) for g, mo in sira]
        ax.plot(vals, y + (0.12 if j == 0 else -0.12), ISARET[j], color=RENK[j], ms=5, label=et, mec="white", mew=0.6, ls="none")
    ax.axvline(0.5, color=IKINCIL, lw=0.8, ls=(0, (3, 2)))
    ax.set_yticks(y, [f"{DIL[g].split()[0]}: {etiket[mo]}" for g, mo in sira])
    ax.set_xlabel("AUC: skill held vs not held")
    ax.set_xlim(0.4, 1.0)
    ax.grid(axis="x", color=IZGARA, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", frameon=False, handletextpad=0.3)
    _kaydet(fig, "sekil3_kanit_auc", a)


if __name__ == "__main__":
    sekil1()
    sekil2()
    sekil3()
    print("şekiller:", OUT)
