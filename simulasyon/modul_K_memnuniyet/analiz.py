"""Module K, simulated user satisfaction (static rankings). The results depend on the assumed user model; they do not
replace the real web study (they serve the pre-registration and the power analysis; the power analysis is in module J).

Systems: v3_noL (web), v3_L, bm25, tfidf, yogun, populerlik, rastgele, orakl_rel. One session per person
(cekirdek/kullanici.py) with 3 weight sets (W1 primary, W2, W3); sensitivity: mean first-10 utility over 200 random
weight sets (without sessions).
Outputs: oturum_kisi.csv, ozet.csv, duyarlilik.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
from analiz_ortak import DUNYA, SAF, bootstrap_ozet, calisma, hazir, kisiler, pkl, tablo_yaz  # noqa: E402
from cekirdek.fayda import AGIRLIK, fayda, rastgele_agirliklar  # noqa: E402
from cekirdek.kullanici import oturum  # noqa: E402

SISTEMLER = ["v3_noL", "v3_L", "bm25", "tfidf", "yogun", "populerlik", "rastgele", "orakl_rel"]


def main():
    sat, duy = [], []
    rw = rastgele_agirliklar()
    for ad in SAF:
        if not hazir(ad):
            continue
        sr = pkl(calisma(ad) / "siralar.pkl")
        links = sr["link"]
        u = pd.read_parquet(DUNYA / ad / "uyum_dogru.parquet")
        u_gr = dict(tuple(u.groupby("kisi")))
        rng = np.random.default_rng(int(ad[5]) * 31 + (ad[-1] == "B"))
        for k in kisiler(ad):
            if k["id"] not in sr["siralar"]:
                continue
            uu = u_gr[k["id"]].set_index("ilan").reindex(links)
            X = uu[["beceri_kapsama", "konu_uyumu", "ulke_uyumu", "sure_uyumu"]].to_numpy(float)
            ok = (uu["n_ihlal"].to_numpy() == 0)
            for wad, w in AGIRLIK.items():
                fv = fayda(uu, w)
                for s in SISTEMLER:
                    if s not in sr["siralar"][k["id"]]:
                        continue
                    ot = oturum(rng, sr["siralar"][k["id"]][s], fv)
                    sat.append({"calisma": ad, "yari": ad[-1], "tohum": int(ad[5]), "kisi": k["id"], "cv_dil": k["cv_dil"],
                                "agirlik": wad, "sistem": s,
                                **{x: ot[x] for x in ("n_incelenen", "ilk_kabule_kadar", "bos_oturum", "begeni_orani",
                                                      "memnuniyet", "fayda@10")}})
            for s in ("v3_noL", "bm25", "rastgele", "orakl_rel"):
                top = sr["siralar"][k["id"]][s][:10]
                v = [float(((X[top] @ np.array(w)) * ok[top]).mean()) for w in rw]
                duy.append({"calisma": ad, "yari": ad[-1], "sistem": s, "kisi": k["id"],
                            "fayda10_rastgele_w_ort": np.mean(v), "p05": np.percentile(v, 5), "p95": np.percentile(v, 95)})
    if not sat:
        print("veri yok")
        return
    d = pd.DataFrame(sat)
    tablo_yaz(d, BURASI / "oturum_kisi.csv", 4)
    rows = []
    for (y, w, s), g in d.groupby(["yari", "agirlik", "sistem"]):
        r = {"yari": y, "agirlik": w, "sistem": s, "n": len(g)}
        for c in ("fayda@10", "memnuniyet", "begeni_orani", "bos_oturum"):
            b = bootstrap_ozet(g[c].astype(float).to_numpy())
            r[c] = b["ort"]
            r[c + "_ga"] = f"[{b['ga_alt']:.3f}, {b['ga_ust']:.3f}]"
        r["ilk_kabule_kadar_medyan"] = g["ilk_kabule_kadar"].median()
        r["kabul_bulunan_oturum"] = g["ilk_kabule_kadar"].notna().mean()
        rows.append(r)
    tablo_yaz(pd.DataFrame(rows), BURASI / "ozet.csv", 4)
    dd = pd.DataFrame(duy)
    tablo_yaz(dd.groupby(["yari", "sistem"]).agg(fayda10=("fayda10_rastgele_w_ort", "mean"), p05=("p05", "mean"),
                                                 p95=("p95", "mean")).reset_index(), BURASI / "duyarlilik.csv", 4)
    print("Modül K tabloları yazıldı:", BURASI)


if __name__ == "__main__":
    main()
