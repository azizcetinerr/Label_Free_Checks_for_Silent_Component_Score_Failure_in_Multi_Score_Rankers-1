"""Per-person metrics of all variants and baselines, from the components stored by kos.py.

    python simulasyon/cekirdek/degerlendir.py --calisma <run folder> --dunya <world folder>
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
from ortak import jsonl_oku  # noqa: E402
from src.scoring import v3_ranker as v3  # noqa: E402

from cekirdek import metrikler as M  # noqa: E402
from cekirdek import tabanlar as T  # noqa: E402
from cekirdek.kos import ara_oku, gercek_ilanlar  # noqa: E402
from cekirdek.siralayici import VARYANTLAR, siralama  # noqa: E402


def ranker_cfg():
    from cekirdek.kur import yapilandirma
    return {**v3.DEFAULTS, **(yapilandirma().get("ranker_v3") or {})}


class KayitliIlanTarafi:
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

    def parcalari_unut(self):
        self._parca.clear()

    def sirala(self, sorgu, links, aciklamalar, ids):
        cs = v3.split_into_chunks(sorgu, self.cfg["chunk_tokens"], self.cfg["chunk_overlap"], self.tok)
        q = v3.mean_chunk_embedding([self.enc.encode(cs)])[0]
        s = np.array([float((self.parcalar(link, a) @ q).max()) for link, a in zip(links, aciklamalar)])
        return v3.order(s, ids)


def ilan_bilgisi(ilanlar, gercek=None):
    aciklama = {il["link"]: il["full_description"] for il in ilanlar}
    konu = {il["link"]: il["dogru"]["konu"] for il in ilanlar}
    if gercek is not None:
        aciklama.update(zip(gercek["link"], gercek["full_description"].fillna("").astype(str)))
        konu.update((link, t[0] if isinstance(t, list) and t else "yok")
                    for link, t in zip(gercek["link"], gercek["topics"]))
    return aciklama, konu


def siralamalar(it, r, sorgu, aciklamalar, konular, yogun) -> dict:
    b = {"m_u": r["m_u"], "e_u": r["e_u"], "L": r["L"]}
    sis = {v: siralama(it, b, v) for v in VARYANTLAR if r["L"] is not None or v not in ("v3_L", "yalniz_L")}
    sis["rastgele"] = T.rastgele(len(it.link), zlib.crc32(f"{r['id']}|rastgele".encode()))
    sis["populerlik"] = T.populerlik(konular, it.ids)
    sis["bm25"] = T.bm25(sorgu, aciklamalar, it.ids)
    sis["tfidf"] = T.tfidf(sorgu, aciklamalar, it.ids)
    if yogun:
        sis["yogun"] = yogun.sirala(sorgu, it.link, aciklamalar, it.ids)
    return sis


def orakl_siralari(uyum, ids) -> dict:
    return {ad: T.orakl(uyum[sutun].to_numpy(), uyum["beceri_kapsama"], uyum["konu_uyumu"], ids)
            for ad, sutun in (("orakl", "rel_beceri"), ("orakl_rel", "rel"))}


def metrik_satirlari(k, sis, uyum, D):
    rel_b, rel, ihlal = uyum["rel_beceri"].to_numpy(), uyum["rel"].to_numpy(), uyum["ihlal"].to_numpy(bool)
    for s, o in sis.items():
        yield {"kisi": k["id"], "sistem": s, "cv_dil": k["cv_dil"], "yari": k["yari"],
               **{f"{x}_b": y for x, y in M.tum_metrikler(o, rel_b, None, None).items()},
               **M.tum_metrikler(o, rel, ihlal, D)}


def ekilen_satirlari(k, sis, uyum, links):
    konum = {link: i for i, link in enumerate(links)}
    for s, o in sis.items():
        sira = np.empty(len(o), int)
        sira[np.asarray(o)] = np.arange(1, len(o) + 1)
        for link, u in uyum.iterrows():
            yield {"kisi": k["id"], "sistem": s, "ilan": link, "sira": int(sira[konum[link]]), "n_ilan": len(links),
                   "beceri_kapsama": u["beceri_kapsama"], "konu_uyumu": u["konu_uyumu"], "rel": u["rel"],
                   "rel_beceri": u["rel_beceri"], "cv_dil": k["cv_dil"], "yari": k["yari"]}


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
    uyum = pd.read_parquet(dun / "uyum_dogru.parquet")
    uyum["ihlal"] = uyum["n_ihlal"] > 0
    uyumlar = {kisi: g.set_index("ilan") for kisi, g in uyum.groupby("kisi")}
    ayr = {r["id"]: r for r in jsonl_oku(cal / "ayristirma.jsonl")}
    ortak_it = gercek = None
    if (cal / "ilan_tarafi.pkl").exists():
        with open(cal / "ilan_tarafi.pkl", "rb") as f:
            p = pickle.load(f)
        ortak_it = KayitliIlanTarafi(cfg, p["link"], p["ids"], p["lists"], p["D"], p.get("idf"))
    else:
        gercek = gercek_ilanlar()
    aciklama, konu = ilan_bilgisi(jsonl_oku(dun / "ilanlar_sentetik.jsonl"), gercek)
    yogun = None if a.yogunsuz else Yogun(cfg)

    satirlar, siralar, ekilen = [], {}, []
    for n, (kid, r) in enumerate(sorted(kayit.items()), 1):
        k = kisiler[kid]
        if r.get("hata"):
            satirlar.append({"kisi": kid, "sistem": "HATA", "hata": r["hata"], "cv_dil": k["cv_dil"]})
            continue
        it = ortak_it or KayitliIlanTarafi(cfg, r["link"], r["ids"], r["lists"], r["D"])
        metin = k["cv_tam"] if r.get("cv_alani") == "cv_tam" else ayr[kid]["metin"]
        sis = siralamalar(it, r, metin + "\n" + k["mektup"]["metin"], [aciklama[link] for link in it.link],
                          [konu.get(link, "yok") for link in it.link], yogun)
        u = uyumlar[kid]
        if ortak_it is not None:
            u = u.reindex(it.link)
            sis.update(orakl_siralari(u, it.ids))
            satirlar += metrik_satirlari(k, sis, u, it.D)
        else:
            ekilen += ekilen_satirlari(k, sis, u, it.link)
        siralar[kid] = {s: np.asarray(o)[: a.ust].astype(np.int32) for s, o in sis.items()}
        if n % 50 == 0:
            print(f"[{n}/{len(kayit)}]", flush=True)
    if yogun:
        yogun.enc.kaydet()
    pd.DataFrame(satirlar).to_csv(cal / "metrik_kisi.csv", index=False)
    if ekilen:
        pd.DataFrame(ekilen).to_csv(cal / "ekilen.csv", index=False)
    with open(cal / "siralar.pkl", "wb") as f:
        pickle.dump({"siralar": siralar, "link": ortak_it.link if ortak_it else None}, f)
    print(f"Yazıldı: {cal / 'metrik_kisi.csv'} ({len(satirlar)} satır)")


if __name__ == "__main__":
    main()
