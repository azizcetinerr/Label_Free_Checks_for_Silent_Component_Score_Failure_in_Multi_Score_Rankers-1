"""Builds the rankings of all variants and baselines from the components stored by kos.py and writes per-person
metrics against the ground truth (a model is loaded only for the dense baseline; skipped with --yogunsuz).

    python simulasyon/cekirdek/degerlendir.py --calisma simulasyon/calismalar/<date>_saf_t1_A --dunya simulasyon/dunya/cikti/saf_t1_A

Outputs (run folder):
    metrik_kisi.csv     person x system: nDCG@10 (rel_beceri and rel), P@10, Recall, MRR, Hit, violation@10, ILD@10 ...
    siralar.pkl         {person: {system: indices of the first 100 listings}} + listing links (for modules G/H/J/K/L)
    ekilen.csv          (seeded world) ranks of the seeded listings
"""
from __future__ import annotations

import argparse
import glob
import pickle
import sys
import zlib
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "dunya"))
from cekirdek import metrikler as M  # noqa: E402
from cekirdek import tabanlar as T  # noqa: E402
from cekirdek.kos import ara_oku  # noqa: E402
from cekirdek.siralayici import VARYANTLAR, siralama  # noqa: E402
from ortak import jsonl_oku  # noqa: E402
from src.scoring import v3_ranker as v3  # noqa: E402

def ranker_cfg():
    from cekirdek.kur import yapilandirma
    return {**v3.DEFAULTS, **(yapilandirma().get("ranker_v3") or {})}


class KayitliIlanTarafi:
    """Model-free copy of IlanTarafi (the fields that siralayici.siralama needs)."""

    def __init__(self, cfg, link, ids, lists, D, idf=None):
        self.rk = SimpleNamespace(cfg=cfg)
        self.link, self.ids, self.lists, self.D = list(link), list(ids), lists, D
        self.idf = idf if idf is not None else v3.idf_weights(lists)


def kayitlari_oku(calisma: Path) -> dict:
    out = {}
    for y in sorted(glob.glob(str(calisma / "*_ara.pkl"))):
        out.update(ara_oku(Path(y)))
    return out


class Yogun:
    def __init__(self, cfg):
        from cekirdek.kur import ONBELLEK
        from cekirdek.onbellek import OnbellekliKodlayici
        self.cfg = cfg
        self.enc = OnbellekliKodlayici(v3.SentenceEncoder(cfg["encoder"], cfg["batch_size"], cfg["device"]),
                                       cfg["encoder"], ONBELLEK / "kodlayici.pkl")
        self.tok = self.enc.tokenizer()
        self._parca = {}

    def parcalar(self, link, aciklama):
        if link not in self._parca:
            cs = v3.split_into_chunks(aciklama, self.cfg["chunk_tokens"], self.cfg["chunk_overlap"], self.tok)
            self._parca[link] = self.enc.encode(cs)
        return self._parca[link]

    def sirala(self, sorgu, links, aciklamalar, ids):
        q = v3.mean_chunk_embedding([self.enc.encode(v3.split_into_chunks(sorgu, self.cfg["chunk_tokens"],
                                                                          self.cfg["chunk_overlap"], self.tok))])[0]
        s = np.array([float((self.parcalar(l, a) @ q).max()) for l, a in zip(links, aciklamalar)])
        return v3.order(s, ids)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--calisma", required=True)
    ap.add_argument("--dunya", required=True)
    ap.add_argument("--yogunsuz", action="store_true")
    ap.add_argument("--ust", type=int, default=100, help="saklanan sıralama uzunluğu")
    a = ap.parse_args()
    cal, dun = Path(a.calisma), Path(a.dunya)
    cfg = ranker_cfg()
    kayit = kayitlari_oku(cal)
    kisiler = {k["id"]: k for k in jsonl_oku(dun / "kisiler.jsonl")}
    ilanlar = {il["link"]: il for il in jsonl_oku(dun / "ilanlar_sentetik.jsonl")}
    uyum = pd.read_parquet(dun / "uyum_dogru.parquet")
    uyum["ihlal"] = uyum["n_ihlal"] > 0
    ayr = {r["id"]: r for r in jsonl_oku(cal / "ayristirma.jsonl")}
    gercek_df = None
    ortak_it = None
    if (cal / "ilan_tarafi.pkl").exists():
        it_ = pickle.load(open(cal / "ilan_tarafi.pkl", "rb"))
        ortak_it = KayitliIlanTarafi(cfg, it_["link"], it_["ids"], it_["lists"], it_["D"], it_.get("idf"))
    else:
        from cekirdek.kos import gercek_ilanlar
        gercek_df = gercek_ilanlar()
    aciklama = {l: il["full_description"] for l, il in ilanlar.items()}
    konu = {l: il["dogru"]["konu"] for l, il in ilanlar.items()}
    if gercek_df is not None:
        aciklama.update(zip(gercek_df["link"], gercek_df["full_description"].fillna("").astype(str)))
        konu.update((l, (t[0] if isinstance(t, list) and t else "yok")) for l, t in zip(gercek_df["link"], gercek_df["topics"]))
    yog = None if a.yogunsuz else Yogun(cfg)

    satirlar, siralar, ekilen = [], {}, []
    u_gr = dict(tuple(uyum.groupby("kisi")))
    for n, (kid, r) in enumerate(sorted(kayit.items()), 1):
        k = kisiler[kid]
        if r.get("hata"):
            satirlar.append({"kisi": kid, "sistem": "HATA", "hata": r["hata"], "cv_dil": k["cv_dil"]})
            continue
        it = ortak_it or KayitliIlanTarafi(cfg, r["link"], r["ids"], r["lists"], r["D"])
        links = it.link
        b = {"m_u": r["m_u"], "e_u": r["e_u"], "L": r["L"]}
        sis = {}
        for v in VARYANTLAR:
            if v in ("v3_L", "yalniz_L") and r["L"] is None:
                continue
            sis[v] = siralama(it, b, v)
        metin = ayr[kid]["metin"] if r.get("cv_alani", "cv_ayristirilmis") == "cv_ayristirilmis" else k["cv_tam"]
        sorgu = metin + "\n" + k["mektup"]["metin"]
        acik = [aciklama[l] for l in links]
        sis["rastgele"] = T.rastgele(len(links), zlib.crc32(f"{kid}|rastgele".encode()))
        sis["populerlik"] = T.populerlik([konu.get(l, "yok") for l in links], it.ids)
        sis["bm25"] = T.bm25(sorgu, acik, it.ids)
        sis["tfidf"] = T.tfidf(sorgu, acik, it.ids)
        if yog:
            sis["yogun"] = yog.sirala(sorgu, links, acik, it.ids)
        u = u_gr[kid].set_index("ilan")
        if ortak_it is not None:
            u = u.reindex(links)
            rel_b, rel, ih = u["rel_beceri"].to_numpy(), u["rel"].to_numpy(), u["ihlal"].to_numpy(bool)
            sis["orakl"] = T.orakl(rel_b, u["beceri_kapsama"], u["konu_uyumu"], it.ids)
            sis["orakl_rel"] = T.orakl(rel, u["beceri_kapsama"], u["konu_uyumu"], it.ids)
            for s, o in sis.items():
                m = {"kisi": kid, "sistem": s, "cv_dil": k["cv_dil"], "yari": k["yari"],
                     **{f"{x}_b": y for x, y in M.tum_metrikler(o, rel_b, None, None).items()},
                     **M.tum_metrikler(o, rel, ih, it.D)}
                satirlar.append(m)
        else:   # seeded world: only the seeded listings
            pos = {l: i for i, l in enumerate(links)}
            for s, o in sis.items():
                sira_of = np.empty(len(o), int)
                sira_of[np.asarray(o)] = np.arange(1, len(o) + 1)
                for l, row in u.iterrows():
                    ekilen.append({"kisi": kid, "sistem": s, "ilan": l, "sira": int(sira_of[pos[l]]),
                                   "n_ilan": len(links), "beceri_kapsama": row["beceri_kapsama"],
                                   "konu_uyumu": row["konu_uyumu"], "rel": row["rel"], "rel_beceri": row["rel_beceri"],
                                   "cv_dil": k["cv_dil"], "yari": k["yari"]})
        siralar[kid] = {s: np.asarray(o)[: a.ust].astype(np.int32) for s, o in sis.items()}
        if n % 50 == 0:
            print(f"[{n}/{len(kayit)}]", flush=True)
    if yog:
        yog.enc.kaydet()
    pd.DataFrame(satirlar).to_csv(cal / "metrik_kisi.csv", index=False)
    if ekilen:
        pd.DataFrame(ekilen).to_csv(cal / "ekilen.csv", index=False)
    with open(cal / "siralar.pkl", "wb") as f:
        pickle.dump({"siralar": siralar, "link": ortak_it.link if ortak_it else None}, f)
    print(f"Yazıldı: {cal / 'metrik_kisi.csv'} ({len(satirlar)} satır)")


if __name__ == "__main__":
    main()
