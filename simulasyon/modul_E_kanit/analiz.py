"""Module E, NLI evidence. Listing skill phrases (uniq) are linked to ESCO concepts by rule-based matching
(analiz_ortak.eslesir). Label of each person x listing-skill pair: does the person have the concept, and in which mode
(acik / ortuk / ikisi / yok / olumsuz).

1) Discrimination: AUC of evidence (E) and best_sim (M) (present vs absent), by mode (pure worlds, records).
2) Negated sentence: evidence of the "olumsuz" concept compared with concepts the person lacks and those they have.
3) Exaggeration sentence: mean evidence of the exaggerated concept.
4) Controlled copies (if 2026-12-12_kontrollu exists): mean and AUC of E and M for the true concepts in the
   mod=acik/ortuk/ikisi copies of the same person; what E adds to M for implicit-only CVs.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
sys.path.insert(0, str(BURASI.parent / "dunya"))
from analiz_ortak import DUNYA, SAF, CALISMALAR, calisma, eslesir, hazir, kavram_yuzeyleri, kayitlar, kisiler, pkl, tablo_yaz  # noqa: E402
from experiments.metrics import roc_auc  # noqa: E402
from ortak import jsonl_oku  # noqa: E402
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


def main():
    evren = Evren()
    yuz = kavram_yuzeyleri(evren)
    sat = []
    for ad in SAF:
        if not hazir(ad):
            continue
        it = pkl(calisma(ad) / "ilan_tarafi.pkl")
        harita = kavram_haritasi(it["uniq"], yuz)
        kay = kayitlar(ad)
        for k in kisiler(ad):
            r = kay.get(k["id"])
            if r is None or r.get("hata"):
                continue
            sat += list(satirlar(r, k, harita, {"calisma": ad, "yari": ad[-1]}))
    if sat:
        d = pd.DataFrame(sat)
        d["dil_grubu"] = d["cv_dil"].map(lambda x: "en" if x in ("en", "karisik_baslik") else ("tr" if x.startswith("tr") else "es_de"))
        tablo_yaz(auc_tablo(d, ["yari", "dil_grubu"]), BURASI / "auc_mod.csv", 4)
        oz = d.groupby(["yari", "etiket"]).agg(n=("E", "size"), E_ort=("E", "mean"), E_medyan=("E", "median"),
                                              E_gt_0_5=("E", lambda x: (x > 0.5).mean()), M_ort=("M", "mean")).reset_index()
        tablo_yaz(oz, BURASI / "etiket_ozet.csv", 4)
        ab = d[d["abarti"]]
        tablo_yaz(pd.DataFrame([{"n": len(ab), "E_ort_abarti": ab["E"].mean(),
                                 "E_ort_ayni_kisi_diger_var": d[d["kisi"].isin(ab["kisi"]) & ~d["abarti"] &
                                                                d["etiket"].isin(["acik", "ortuk", "ikisi"])]["E"].mean()}]),
                  BURASI / "abarti.csv", 4)
    # controlled copies
    kc = CALISMALAR / "2026-12-12_kontrollu" / "kontrollu_ara.pkl"
    if kc.exists():
        from cekirdek.kos import ara_oku
        kay = ara_oku(kc)
        il = pkl(CALISMALAR / "2026-12-12_kontrollu" / "kontrollu_ilan.pkl")
        harita = kavram_haritasi(il["uniq"], yuz)
        ks = [k for k in jsonl_oku(DUNYA / "kontrollu" / "kisiler.jsonl") if "|mod=" in k["id"] and k["id"] in kay]
        s = []
        for k in ks:
            s += list(satirlar(kay[k["id"]], k, harita, {"kopya": k["id"].split("|")[1]}))
        d = pd.DataFrame(s)
        tablo_yaz(auc_tablo(d, ["kopya"]), BURASI / "kontrollu_mod_auc.csv", 4)
    print("Modül E tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
