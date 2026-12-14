"""Sentetik CV'leri gerçek v3 sıralayıcıdan (F_v3_noL, web sürümü) geçirip "planted signal" ölçer.

Fikir: CV'ye bilinen bir alan koyduk (ör. natr). İyi bir sıralayıcı ilk K ilanda o alanın
ilanlarını, ilan havuzundaki taban orandan DAHA SIK göstermeli.

Metrikler (her CV için, ilan 'topics' listesinde CV'nin alanı varsa = ilgili):
    P@K   ilk K ilanın kaçı ilgili
    taban tüm havuzda ilgili ilan oranı (rastgele sıralamanın beklenen P@K'si)
    lift  P@K / taban   (1 ≈ rastgele, >1 sinyal yakalanıyor)
    nDCG@K, MRR (ilk ilgili ilanın sırası)
Kontrol profilinde (alan = none) her alan için ayrı lift hesaplanmaz; ilk K'nın alan dağılımı yazılır.

Kullanım (proje kökünden, tubitak ortamı aktifken):
    python sentetik-veri/degerlendir.py                 # gerçek modeller (SkillNER + mpnet + NLI)
    python sentetik-veri/degerlendir.py --hizli         # model indirmeden duman testi (hash encoder)
    python sentetik-veri/degerlendir.py --limit 10 --k 10
"""
from __future__ import annotations

import argparse
import ast
import json
import logging
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
KOK = BURASI.parent
sys.path.insert(0, str(KOK))

from src.scoring.v3_ranker import V3Ranker  # noqa: E402


def konulari_ayikla(x) -> set:
    if isinstance(x, (list, tuple, set, np.ndarray)):
        return {str(t) for t in x}
    if isinstance(x, str) and x.strip().startswith("["):
        try:
            return {str(t) for t in ast.literal_eval(x)}
        except Exception:
            return set()
    return set()


def ndcg(ilgili: list[bool], k: int) -> float:
    """nDCG@k (ikili ilgililik). İdeal sıralama TÜM listedeki ilgili ilanlardan kurulur: min(k, toplam ilgili)
    tane 1. (Eski sürüm ideali yalnızca ilk k'daki ilgililerden kuruyordu; ilk 10'da tek ilgili 1. sıradaysa
    nDCG = 1,0 çıkıyordu.)"""
    rel = np.array(ilgili[:k], dtype=float)
    dcg = (rel / np.log2(np.arange(2, len(rel) + 2))).sum()
    n_ideal = min(k, int(np.sum(ilgili)))
    idcg = (1.0 / np.log2(np.arange(2, n_ideal + 2))).sum()
    return float(dcg / idcg) if idcg > 0 else 0.0


class OnbellekliNLI:
    """Gerçek NLIScorer'ı (premis, hipotez) anahtarıyla saklayan sarmalayıcı. Sıralayıcı kodu değişmez;
    V3Ranker(..., nli=OnbellekliNLI(...)) ile enjekte edilir. Sentetik CV'ler sabit bir cümle havuzundan
    geldiği için aynı çift tekrar tekrar sorulur; model her çift için bir kez çalışır.
    Not: önbellekli değerler toplu (batch) komşuları farklı olduğundan önbelleksiz yoldan kayan nokta
    düzeyinde ayrılabilir; bu fark ayrıca ölçülür (önbellek doğrulama adımı)."""

    def __init__(self, nli, yol=None):
        import pickle
        self.nli, self.yol, self.d = nli, Path(yol) if yol else None, {}
        if self.yol and self.yol.exists():
            with open(self.yol, "rb") as f:
                self.d = pickle.load(f)
        self.model_cagrisi = 0

    def entail(self, premises, hypotheses, progress=None):
        anahtar = list(zip(premises, hypotheses))
        eksik = [k for k in dict.fromkeys(anahtar) if k not in self.d]
        if eksik:
            p = self.nli.entail([k[0] for k in eksik], [k[1] for k in eksik])
            self.d.update(zip(eksik, map(float, p)))
            self.model_cagrisi += len(eksik)
        return np.array([self.d[k] for k in anahtar], dtype=np.float32)

    def on_hesapla(self, premisler, hipotezler, parca=4096):
        """Tüm (premis x hipotez) çiftlerini uzunluğa göre sıralı parçalarla bir kez hesaplar."""
        ciftler = [(p, h) for p in premisler for h in hipotezler if (p, h) not in self.d]
        ciftler.sort(key=lambda k: len(k[0]) + len(k[1]))
        t0 = time.time()
        for i in range(0, len(ciftler), parca):
            self.entail([k[0] for k in ciftler[i:i + parca]], [k[1] for k in ciftler[i:i + parca]])
            if (i // parca) % 10 == 9 or i + parca >= len(ciftler):
                self.kaydet()
                print(f"   NLI ön hesap: {min(i + parca, len(ciftler))}/{len(ciftler)} çift, "
                      f"{time.time() - t0:.0f} sn", flush=True)
        return len(ciftler)

    def kaydet(self):
        import pickle
        if self.yol:
            self.yol.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.yol.with_suffix(".tmp")
            with open(tmp, "wb") as f:
                pickle.dump(self.d, f)
            tmp.replace(self.yol)


def siralayici_kur(hizli: bool, logger, spacy_model: str = "", nli_onbellek: str = ""):
    if hizli:
        # tests/test_v3_parity.py'deki sahte modeller: indirme yok, sadece borunun çalıştığını gösterir
        from experiments.encoders import Encoder, NLIScorer

        class Enc:
            def __init__(self):
                self.e, self._cache = Encoder("hash", "hashing"), {}

            def tokenizer(self):
                return None

            def encode(self, texts):
                out = self.e.encode(list(texts), "query")
                self._cache.update({str(t): v for t, v in zip(texts, out)})
                return out

        class NLI:
            def __init__(self):
                self.n = NLIScorer("lexical", backend="lexical")

            def entail(self, p, h, progress=None):
                return self.n.entail(p, h)

        try:
            stops = None  # spaCy varsa gerçek durak listeleri
            import spacy  # noqa: F401
        except ImportError:
            stops = {"en": {"the", "and", "of", "to", "in", "a"}, "es": {"el", "la", "de", "que", "y"}}
        return V3Ranker({}, logger, encoder=Enc(), nli=NLI(), stops=stops), True

    from src.skill_extraction.skill_extractor import SkillExtractorModule
    from src.utils.config_loader import load_config
    cfg = load_config()
    if spacy_model:   # ör. kurulu paket yerine açılmış model klasörü
        cfg.setdefault("models", {}).setdefault("skill_extraction", {})["spacy_model"] = spacy_model
    ext = SkillExtractorModule(cfg, logger)
    nli = None
    if nli_onbellek:
        from src.scoring.v3_ranker import DEFAULTS, NLIScorer
        c = {**DEFAULTS, **(cfg.get("ranker_v3") or {})}
        nli = OnbellekliNLI(NLIScorer(c["nli_model"], c["batch_size"], c["device"]), nli_onbellek)
    # web uygulamasıyla aynı ilan önbelleği -> ilan tarafı tekrar hesaplanmaz
    return V3Ranker(cfg, logger, skill_extractor=ext, cache_dir=KOK / "outputs" / "cache", nli=nli), False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cvler", default=str(BURASI / "cikti" / "cvler.jsonl"))
    ap.add_argument("--ilanlar", default=str(KOK / "IP1_output_listings_with_skills.pkl"))
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--limit", type=int, default=0, help="sadece ilk N CV (0 = hepsi)")
    ap.add_argument("--hizli", action="store_true", help="sahte modellerle duman testi")
    ap.add_argument("--cikti", default=str(BURASI / "cikti"), help="sonuç klasörü")
    ap.add_argument("--ad", default="", help="sonuç dosyası adı (varsayılan sonuclar / sonuclar_hizli)")
    ap.add_argument("--spacy-model", default="", help="config'teki spaCy modelinin yerine (ad ya da klasör)")
    ap.add_argument("--nli-onbellek", default="", help="(premis, hipotez) NLI önbelleği .pkl; boşsa önbellek yok")
    ap.add_argument("--on-hesap", action="store_true", help="önbellekli NLI'yi tüm CV satırları için önce doldur")
    ap.add_argument("--parca", default="", help="i/n: CV'lerin yalnızca i. parçası (0'dan), paralel çalıştırma için")
    ap.add_argument("--puan-yaz", action="store_true", help="her CV için tüm sıralamayı ve F skorlarını .npz'ye yaz")
    a = ap.parse_args()

    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logger = logging.getLogger("sentetik")

    df = pd.read_pickle(a.ilanlar) if a.ilanlar.endswith(".pkl") else pd.read_csv(a.ilanlar)
    df = df.drop_duplicates(subset="link").reset_index(drop=True)
    konu = dict(zip(df["link"], df["topics"].map(konulari_ayikla)))
    etiketli = [l for l, t in konu.items() if t]
    print(f"İlan havuzu: {len(df)} ilan, konusu etiketli: {len(etiketli)}")

    cvler = [json.loads(s) for s in open(a.cvler, encoding="utf-8")]
    tum_cvler = list(cvler)   # ön hesap, parçalamadan önceki tüm CV'lerin satırlarını kapsar
    if a.limit:
        cvler = cvler[: a.limit]
    if a.parca:
        pi, pn = map(int, a.parca.split("/"))
        cvler = cvler[pi::pn]

    rk, hizli = siralayici_kur(a.hizli, logger, a.spacy_model, a.nli_onbellek)
    t0 = time.time()
    rk.prepare(df)
    print(f"İlan hazırlığı: {time.time() - t0:.1f} sn  ({'HIZLI/sahte model' if hizli else 'gerçek modeller'})")
    if a.on_hesap and isinstance(rk.nli, OnbellekliNLI):
        lists = rk._listing_skill_lists(df)
        hip = [rk.cfg["nli_hypothesis"].format(skill=s) for s in sorted({s for l in lists for s in l})]
        prem = sorted({ln.strip() for cv in tum_cvler for ln in cv["cv_text"].splitlines()
                       if len(ln.strip()) > rk.cfg["min_paragraph_chars"]})
        print(f"NLI ön hesap: {len(prem)} CV satırı x {len(hip)} ilan becerisi")
        rk.nli.on_hesapla(prem, hip)
    out = Path(a.cikti)
    out.mkdir(parents=True, exist_ok=True)
    puanlar = {}

    satirlar, ilk_k_kayit = [], []
    # ara kayıt: her CV bitince eklenir; süreç yarıda kesilirse aynı komut kaldığı yerden sürer
    import pickle
    ad = a.ad or ("sonuclar_hizli" if hizli else "sonuclar")
    ara = out / f"{ad}_ara.pkl"
    bitti = set()
    if ara.exists():
        with open(ara, "rb") as f:
            while True:
                try:
                    s_, k_, p_ = pickle.load(f)
                except (EOFError, pickle.UnpicklingError):
                    break
                satirlar.append(s_); ilk_k_kayit.append(k_); bitti.add(s_["id"])
                if p_ is not None:
                    puanlar[s_["id"]] = p_
        print(f"Ara kayıttan {len(bitti)} CV yüklendi, kalanlar sürüyor")
    for i, cv in enumerate(cvler, 1):
        if cv["id"] in bitti:
            continue
        t = time.time()
        # hızlı modda SkillNER yok -> üretecin koyduğu becerileri ver; gerçek modda sistem kendisi çıkarır
        cv_skills = [s.lower() for s in cv["tum_beceriler"]] if hizli else rk.cv_skills(cv["cv_text"])
        sira = rk.rank(df, cv["cv_text"], cv_skills=cv_skills)   # rank() içindeki çağrıyla aynı
        linkler = sira["link"].tolist()
        ust = linkler[: a.k]
        ust_konular = Counter(t for l in ust for t in konu.get(l, ()))

        satir = {"id": cv["id"], "havuz": cv.get("havuz", "v1"), "tohum": cv.get("tohum"),
                 "tekrar": cv.get("tekrar"), "alan": cv["alan"], "dil": cv["dil"], "gurultu": cv["gurultu"],
                 "yogunluk": cv["yogunluk"], "n_cv_beceri": len(cv_skills),
                 "sure_sn": round(time.time() - t, 1)}
        if a.puan_yaz:
            skor_sut = [c for c in ("F_v3_noL", "M_v3", "E_v3") if c in sira.columns]
            puanlar[cv["id"]] = {"link": np.array(linkler, dtype=object),
                                 **{c: sira[c].to_numpy(dtype=float) for c in skor_sut}}
        if cv["alan"] != "none":
            ilgili = [cv["alan"] in konu.get(l, ()) for l in linkler]
            taban = sum(cv["alan"] in konu[l] for l in etiketli) / len(etiketli)
            p_k = float(np.mean(ilgili[: a.k]))
            ilk = next((j + 1 for j, r in enumerate(ilgili) if r), None)
            satir.update({f"P@{a.k}": round(p_k, 3), "taban": round(taban, 3),
                          "lift": round(p_k / taban, 2) if taban else None,
                          f"nDCG@{a.k}": round(ndcg(ilgili, a.k), 3), "MRR": round(1 / ilk, 3) if ilk else 0.0})
        satirlar.append(satir)
        ilk_k_kayit.append({"id": cv["id"], "alan": cv["alan"], "ilk_k_link": ust,
                            "ilk_k": [{"sira": j + 1, "link": l, "topics": sorted(konu.get(l, ())),
                                       "baslik": str(sira.iloc[j].get("title", ""))[:90]}
                                      for j, l in enumerate(ust)],
                            "ilk_k_konu_dagilimi": dict(ust_konular.most_common())})
        with open(ara, "ab") as f:
            pickle.dump((satir, ilk_k_kayit[-1], puanlar.get(cv["id"])), f)
            f.flush()
        print(f"[{i}/{len(cvler)}] {cv['id']:<22} " +
              (f"P@{a.k}={satir[f'P@{a.k}']:.2f} taban={satir['taban']:.2f} lift={satir['lift']}"
               if "lift" in satir else f"kontrol, ilk-{a.k} konuları: {dict(ust_konular.most_common(4))}"))

    sonuc = pd.DataFrame(satirlar)
    if a.puan_yaz:
        with open(out / f"{ad}_puanlar.pkl", "wb") as f:
            pickle.dump(puanlar, f)
    if isinstance(getattr(rk, "nli", None), OnbellekliNLI):
        rk.nli.kaydet()
        print(f"NLI önbelleği: {len(rk.nli.d)} çift, bu çalışmada modele giden {rk.nli.model_cagrisi}")
    sonuc.to_csv(out / f"{ad}.csv", index=False)
    with open(out / f"{ad}_ilk_k.jsonl", "w", encoding="utf-8") as f:
        for r in ilk_k_kayit:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    ol = sonuc[sonuc["alan"] != "none"]
    if len(ol):
        m = [f"P@{a.k}", "taban", "lift", f"nDCG@{a.k}", "MRR"]
        print("\n=== Alan bazında ===");   print(ol.groupby("alan")[m].mean().round(3).to_string())
        print("\n=== Dil bazında ===");    print(ol.groupby("dil")[m].mean().round(3).to_string())
        print("\n=== Gürültü bazında ==="); print(ol.groupby("gurultu")[m].mean().round(3).to_string())
        print(f"\nGenel ortalama lift: {ol['lift'].mean():.2f}  (1.0 = rastgele)")
    print(f"\nKaydedildi: {out / (ad + '.csv')}, {out / (ad + '_ilk_k.jsonl')}")


if __name__ == "__main__":
    main()
