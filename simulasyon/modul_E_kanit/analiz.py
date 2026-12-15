"""Module E, NLI evidence: how well does it separate skills the person has from those they lack?"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
sys.path.insert(0, str(BURASI.parent / "dunya"))
from analiz_ortak import (  # noqa: E402
    CALISMALAR, calisma, dil_grubu, eslesir, gecerli_kisiler, hazir_dunyalar, kavram_yuzeyleri, kisiler, pkl,
    tablo_yaz,
)
from cekirdek.kos import ara_oku  # noqa: E402
from experiments.metrics import roc_auc  # noqa: E402
from uret_dunya import Evren  # noqa: E402


def kavram_haritasi(uniq, yuz):
    return [[u for u, s in yuz.items() if eslesir(x, s)] for x in uniq]


def etiketle(k, harita):
    bec = k["beceriler"]
    out = []
    for us in harita:
        if not us:
            out.append(None)
            continue
        modlar = [bec[u]["mod"] for u in us if u in bec]
        if modlar:
            out.append("ikisi" if "ikisi" in modlar else ("acik" if "acik" in modlar else "ortuk"))
        elif k.get("olumsuz_beceri") in us:
            out.append("olumsuz")
        else:
            out.append("yok")
    return out


def satirlar(kay_k, k, harita, ek):
    et = etiketle(k, harita)
    ab = k.get("abarti_beceri")
    for i, e in enumerate(et):
        if e is None:
            continue
        yield {**ek, "kisi": k["id"], "cv_dil": k["cv_dil"], "etiket": e,
               "abarti": bool(ab and ab in harita[i]), "E": float(kay_k["evidence"][i]), "M": float(kay_k["best_sim"][i])}


def auc_tablo(d, grup):
    rows = []
    for g, h in d.groupby(grup):
        yok = h[h["etiket"] == "yok"]
        for mod in ("acik", "ortuk", "ikisi"):
            var = h[h["etiket"] == mod]
            if len(var) < 5 or len(yok) < 5:
                continue
            x = pd.concat([var, yok])
            y = (x["etiket"] == mod).astype(int).to_numpy()
            rows.append({**dict(zip(grup, g if isinstance(g, tuple) else (g,))), "mod": mod, "n_var": len(var), "n_yok": len(yok),
                         "auc_E": roc_auc(x["E"].to_numpy(), y), "auc_M": roc_auc(x["M"].to_numpy(), y),
                         "auc_E_arti_M": roc_auc((x["E"] + x["M"]).to_numpy(), y),
                         "E_ort_var": var["E"].mean(), "E_ort_yok": yok["E"].mean(),
                         "M_ort_var": var["M"].mean(), "M_ort_yok": yok["M"].mean()})
    return pd.DataFrame(rows)


def saf_dunyalar(yuz):
    sat = []
    for ad in hazir_dunyalar():
        harita = kavram_haritasi(pkl(calisma(ad) / "ilan_tarafi.pkl")["uniq"], yuz)
        for k, r in gecerli_kisiler(ad):
            sat += satirlar(r, k, harita, {"calisma": ad, "yari": ad[-1]})
    if not sat:
        return
    d = pd.DataFrame(sat)
    d["dil_grubu"] = d["cv_dil"].map(dil_grubu)
    tablo_yaz(auc_tablo(d, ["yari", "dil_grubu"]), BURASI / "auc_mod.csv", 4)
    tablo_yaz(d.groupby(["yari", "etiket"]).agg(
        n=("E", "size"), E_ort=("E", "mean"), E_medyan=("E", "median"), E_gt_0_5=("E", lambda x: (x > 0.5).mean()),
        M_ort=("M", "mean")).reset_index(), BURASI / "etiket_ozet.csv", 4)
    abarti = d[d["abarti"]]
    diger = d["kisi"].isin(abarti["kisi"]) & ~d["abarti"] & d["etiket"].isin(["acik", "ortuk", "ikisi"])
    tablo_yaz(pd.DataFrame([{"n": len(abarti), "E_ort_abarti": abarti["E"].mean(),
                             "E_ort_ayni_kisi_diger_var": d.loc[diger, "E"].mean()}]), BURASI / "abarti.csv", 4)


def kontrollu_kopyalar(yuz):
    klasor = CALISMALAR / "2026-12-12_kontrollu"
    if not (klasor / "kontrollu_ara.pkl").exists():
        return
    kay = ara_oku(klasor / "kontrollu_ara.pkl")
    harita = kavram_haritasi(pkl(klasor / "kontrollu_ilan.pkl")["uniq"], yuz)
    d = pd.DataFrame([satir for k in kisiler("kontrollu") if "|mod=" in k["id"] and k["id"] in kay
                      for satir in satirlar(kay[k["id"]], k, harita, {"kopya": k["id"].split("|")[1]})])
    tablo_yaz(auc_tablo(d, ["kopya"]), BURASI / "kontrollu_mod_auc.csv", 4)


def main():
    yuz = kavram_yuzeyleri(Evren())
    saf_dunyalar(yuz)
    kontrollu_kopyalar(yuz)
    print("Modül E tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
