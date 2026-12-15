"""Module K: simulated user satisfaction; depends on the assumed user model, no substitute for a user study."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import bootstrap_ozet, calisma, hazir_dunyalar, kisiler, pkl, tablo_yaz, uyum_tablolari  # noqa: E402
from cekirdek.fayda import AGIRLIK, fayda, rastgele_agirliklar  # noqa: E402
from cekirdek.kullanici import OLCULER, oturum  # noqa: E402

SISTEMLER = ["v3_noL", "v3_L", "bm25", "tfidf", "yogun", "populerlik", "rastgele", "orakl_rel"]


def oturum_satirlari(rng, k, siralar, uyum):
    for agirlik, w in AGIRLIK.items():
        f = fayda(uyum, w)
        for s in SISTEMLER:
            if s in siralar:
                ot = oturum(rng, siralar[s], f)
                yield {"kisi": k["id"], "cv_dil": k["cv_dil"], "agirlik": agirlik, "sistem": s,
                       **{x: ot[x] for x in OLCULER}}


def duyarlilik_satirlari(k, siralar, uyum, agirliklar):
    X = uyum[["beceri_kapsama", "konu_uyumu", "ulke_uyumu", "sure_uyumu"]].to_numpy(float)
    ihlalsiz = uyum["n_ihlal"].to_numpy() == 0
    for s in ("v3_noL", "bm25", "rastgele", "orakl_rel"):
        ilk = siralar[s][:10]
        v = [float(((X[ilk] @ np.array(w)) * ihlalsiz[ilk]).mean()) for w in agirliklar]
        yield {"sistem": s, "kisi": k["id"], "fayda10_rastgele_w_ort": np.mean(v),
               "p05": np.percentile(v, 5), "p95": np.percentile(v, 95)}


def oturum_ozeti(d) -> pd.DataFrame:
    rows = []
    for (yari, agirlik, sistem), g in d.groupby(["yari", "agirlik", "sistem"]):
        r = {"yari": yari, "agirlik": agirlik, "sistem": sistem, "n": len(g)}
        for c in ("fayda@10", "memnuniyet", "begeni_orani", "bos_oturum"):
            b = bootstrap_ozet(g[c].astype(float).to_numpy())
            r[c], r[c + "_ga"] = b["ort"], f"[{b['ga_alt']:.3f}, {b['ga_ust']:.3f}]"
        r["ilk_kabule_kadar_medyan"] = g["ilk_kabule_kadar"].median()
        r["kabul_bulunan_oturum"] = g["ilk_kabule_kadar"].notna().mean()
        rows.append(r)
    return pd.DataFrame(rows)


def main():
    oturumlar, duyarlilik = [], []
    agirliklar = rastgele_agirliklar()
    for ad in hazir_dunyalar():
        sr = pkl(calisma(ad) / "siralar.pkl")
        uyum_tablosu = uyum_tablolari(ad, sr["link"])
        rng = np.random.default_rng(int(ad[5]) * 31 + (ad[-1] == "B"))
        for k in kisiler(ad):
            if k["id"] not in sr["siralar"]:
                continue
            siralar, uyum = sr["siralar"][k["id"]], uyum_tablosu(k["id"])
            oturumlar += [{"calisma": ad, "yari": ad[-1], "tohum": int(ad[5]), **satir}
                          for satir in oturum_satirlari(rng, k, siralar, uyum)]
            duyarlilik += [{"calisma": ad, "yari": ad[-1], **satir}
                           for satir in duyarlilik_satirlari(k, siralar, uyum, agirliklar)]
    if not oturumlar:
        print("veri yok")
        return
    d = pd.DataFrame(oturumlar)
    tablo_yaz(d, BURASI / "oturum_kisi.csv", 4)
    tablo_yaz(oturum_ozeti(d), BURASI / "ozet.csv", 4)
    t = pd.DataFrame(duyarlilik).groupby(["yari", "sistem"]).agg(
        fayda10=("fayda10_rastgele_w_ort", "mean"), p05=("p05", "mean"), p95=("p95", "mean")).reset_index()
    tablo_yaz(t, BURASI / "duyarlilik.csv", 4)
    print("Modül K tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
