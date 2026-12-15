"""Ranker components for ready CV texts (controlled experiments).

    python simulasyon/deneyler/metin_kos.py --girdi X.jsonl --ilan-calismasi <run folder> --cikti Y_ara.pkl
"""
from __future__ import annotations

import argparse
import logging
import pickle
import sys
import time
from pathlib import Path

import pandas as pd

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
from cekirdek.kos import SAKLANAN, ara_oku  # noqa: E402
from cekirdek.kur import onbellekleri_kaydet, siralayici_kur  # noqa: E402
from cekirdek.siralayici import IlanTarafi, bilesenler, siralama  # noqa: E402
from ortak import calisma_ac, jsonl_oku  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--girdi", required=True)
    ap.add_argument("--ilan-calismasi", required=True)
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--ad", default="metin_kos")
    ap.add_argument("--tohum", type=int, default=0)
    ap.add_argument("--onbelleksiz", action="store_true")
    ap.add_argument("--cihaz", default=None)
    ap.add_argument("--thread", type=int, default=0)
    a = ap.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    if a.thread:
        import torch
        torch.set_num_threads(a.thread)
    cikti = Path(a.cikti)
    calisma_ac(a.ad, a.tohum, a, str(cikti.parent))
    rk = siralayici_kur(False, onbelleksiz=a.onbelleksiz, cihaz=a.cihaz)
    df = pd.read_pickle(Path(a.ilan_calismasi) / "ilanlar_hazir.pkl")
    it = IlanTarafi(rk, df)
    girdi = jsonl_oku(a.girdi)
    bitti = ara_oku(cikti)
    t0 = time.time()
    for n, g in enumerate(girdi, 1):
        if g["id"] in bitti:
            continue
        cvb = rk.cv_skills(g["metin"]) if g["metin"] else []
        b = bilesenler(it, g["metin"], cvb, g.get("mektup", ""))
        kayit = {"id": g["id"], **{x: b[x] for x in SAKLANAN},
                 "sira_v3": siralama(it, b, "v3_noL").astype("int32")}
        with open(cikti, "ab") as f:
            pickle.dump(kayit, f)
        if n % 25 == 0:
            onbellekleri_kaydet(rk)
            print(f"[{n}/{len(girdi)}] {time.time() - t0:.0f} sn", flush=True)
    onbellekleri_kaydet(rk)
    with open(cikti.with_name(cikti.stem.replace("_ara", "") + "_ilan.pkl"), "wb") as f:
        pickle.dump({"link": it.df["link"].tolist(), "uniq": it.uniq, "lists": it.lists, "ids": it.ids}, f)
    print("bitti", cikti)


if __name__ == "__main__":
    main()
