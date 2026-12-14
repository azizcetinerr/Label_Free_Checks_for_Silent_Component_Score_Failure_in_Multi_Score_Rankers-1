"""Olay kayıtlarını katılımcı koduna göre CSV'lere dönüştürür ve tek bir zip olarak verir.

Zip içeriği:
  katilimcilar.csv   bir satır = bir katılımcı kodu (ilk/son ziyaret, analiz sayısı, yaş aralığı, cinsiyet, oy ve anket özetleri)
  oturumlar.csv      bir satır = bir analiz (kod, başlangıç, süre, sonuç, oy sayıları, anket cevapları)
  olaylar.csv        bütün olaylar, her satırda participant_code sütunuyla
  kisi/<KOD>.csv     her katılımcının bütün olayları, zaman sırasıyla (ana sayfa ziyaretleri ve SSS soruları dahil)
  gosterilen_ilanlar.csv  bir satır = bir analizde gösterilen bir ilan: bölüm, sıra, v3 sırası, ilan dili, 11 skor
                     sütunu, ekranda göründü mü, linki açıldı mı, kişinin oyu ve oy bilinçli mi (link açılıp verildi mi)
  cv_metinleri.csv   maskelenmiş CV metinleri; yalnızca cv=True ile (varsayılan: dahil edilmez)
  BENIOKU.txt        hangi dosyanın ne içerdiği

Alanların anlamı: docs/VERI_SOZLUGU.md

Kod ile bağlantı: analysis_started olayı oturum (session) ile kodu, ziyaretçi çerezi (visitor) ile kodu bağlar.
Oturum dışı olaylar (visit, oturum açılmadan sorulan SSS soruları) ziyaretçi çerezi üzerinden koda bağlanır.

Kullanım (komut satırı):
  python web_public/disa_aktar.py --folder outputs/user_data            # yerel kayıtlar
  python web_public/disa_aktar.py --repo KULLANICI/fair-pass-user-data   # HF Dataset yedeği
  seçenekler: --include-test  --cv  --output disa_aktarim.zip
"""
import argparse
import csv
import io
import json
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

LISTE_ALANLARI = {"problem_types", "masked", "esc_reasons", "cv_parse"}          # listeler / sözlükler CSV'ye JSON metni olarak yazılır
OLAY_SUTUNLARI = ["time", "kind", "participant_code", "session", "visitor", "test", "server", "event_id",
                  "schema_version", "app_commit"]
BILGI_ALANLARI = ["citizenship", "residence", "english_level", "education", "volunteering_experience",
                  "esc_registered", "heard_from", "esc_eligible"]          # participant_info (bekleme soruları)
SKOR_SUTUNLARI = ["M_Score_Raw", "S_Score_Raw", "R_Score_Raw", "M_Score_Normalized", "S_Score_Normalized",
                  "R_Score_Normalized", "M_Score", "S_Score", "R_Score", "Final_Score", "Fair_Score"]


def _hucre(v):
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False)
    return "" if v is None else v


def _csv(satirlar, sutunlar):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=sutunlar, extrasaction="ignore")
    w.writeheader()
    for s in satirlar:
        w.writerow({k: _hucre(s.get(k)) for k in sutunlar})
    return "﻿" + buf.getvalue()            # BOM: Excel Türkçe karakterleri doğru açsın


def _saniye(a, b):
    try:
        return round((datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds(), 1)
    except (TypeError, ValueError):
        return None


def kodlari_bagla(olaylar):
    """Her olaya participant_code ekler (yeni liste döndürür). Oturumsuz SSS soruları, aynı ziyaretçinin
    o andan sonra başlattığı ilk analize bağlanır (session alanı doldurulur, 'faq_linked' = True)."""
    olaylar = sorted(olaylar, key=lambda e: e.get("time", ""))
    oturum_kod, ziyaretci_kod, analizler = {}, {}, defaultdict(list)
    for e in olaylar:
        if e.get("kind") == "analysis_started" and e.get("participant_code"):
            oturum_kod[e.get("session")] = e["participant_code"]
            if e.get("visitor"):
                ziyaretci_kod.setdefault(e["visitor"], e["participant_code"])   # bir çerez → ilk kodu
                analizler[e["visitor"]].append((e.get("time", ""), e.get("session")))
    cikti = []
    for e in olaylar:
        e = dict(e)
        if e.get("kind") == "faq_question" and not e.get("session") and e.get("visitor"):
            sonraki = next((s for t, s in analizler.get(e["visitor"], []) if t >= e.get("time", "")), None)
            if sonraki:
                e["session"], e["faq_linked"] = sonraki, True
        e["participant_code"] = oturum_kod.get(e.get("session")) or ziyaretci_kod.get(e.get("visitor"))
        cikti.append(e)
    return cikti


def disa_aktar(olaylar, test_dahil=False, cv_dahil=False) -> bytes:
    """Olay listesinden zip (bytes) üretir."""
    olaylar = [e for e in olaylar if test_dahil or not e.get("test")]
    olaylar = sorted(kodlari_bagla(olaylar), key=lambda e: e.get("time", ""))
    olaylar_tablo = [e for e in olaylar if cv_dahil or e.get("kind") != "cv_text"]
    # results_shown: ilan listesi ayrı tabloya; olay tablosunda yalnızca sayısı kalır
    olaylar_tablo = [{k: v for k, v in e.items() if k != "listings"} for e in olaylar_tablo]

    # --- gosterilen_ilanlar.csv: (oturum, ilan) başına bir satır + kişinin o oturumdaki son oyu ---
    oylar, bilincli, goruldu, link_acildi = {}, {}, set(), set()
    for e in olaylar:
        k = e.get("kind")
        if k == "project_feedback":
            oylar[(e.get("session"), e.get("project_link"))] = e.get("vote_type")
            bilincli[(e.get("session"), e.get("project_id"))] = e.get("link_opened_before")
        elif k == "listing_seen":
            goruldu.add((e.get("session"), e.get("listing_id"), e.get("section")))
        elif k == "listing_link_opened":
            link_acildi.add((e.get("session"), e.get("listing_id")))
    gosterilen = []
    for e in olaylar:
        if e.get("kind") == "results_shown":
            for ilan in e.get("listings") or []:
                s_, pid = e.get("session"), ilan.get("project_id")
                gosterilen.append({"participant_code": e.get("participant_code"), "session": s_,
                                   "test": e.get("test"), "time": e.get("time"),
                                   "view": e.get("view") or "v3", "filter": ",".join(e.get("filter") or []), **ilan,
                                   "seen": (s_, pid, ilan.get("section")) in goruldu,
                                   "link_opened": (s_, pid) in link_acildi,
                                   "vote": oylar.get((s_, ilan.get("link"))),
                                   "vote_after_link": bilincli.get((s_, pid))})
    gosterilen_sutun = (["participant_code", "session", "test", "time", "view", "filter", "section", "rank",
                         "overall_rank", "v3_rank",
                         "project_id", "link", "lang", "country", "previous_vote"] + SKOR_SUTUNLARI
                        + ["seen", "link_opened", "vote", "vote_after_link"])

    # --- olaylar.csv: bütün alanların birleşimi (cv metni hariç) ---
    alanlar = []
    for e in olaylar_tablo:
        for k in e:
            if k not in alanlar and k not in OLAY_SUTUNLARI and k != "text":
                alanlar.append(k)
    olay_sutun = OLAY_SUTUNLARI + alanlar

    # --- oturumlar.csv ---
    oturumlar = {}
    for e in olaylar:
        s = e.get("session")
        if not s:
            continue
        o = oturumlar.setdefault(s, {"session": s, "participant_code": e.get("participant_code"), "test": e.get("test")})
        k = e.get("kind")
        if k == "analysis_started":
            o.update(started=e.get("time"), returning=e.get("returning"), prev_sessions=e.get("prev_sessions"),
                     age_band=e.get("age_band"), gender=e.get("gender"), cv_consent=e.get("cv_consent"),
                     consent_version=e.get("consent_version"), site_lang=e.get("lang"))
        elif k in ("analysis_completed", "analysis_error", "cv_rejected"):
            parse = e.get("cv_parse") or {}
            o.update(status={"analysis_completed": "completed", "analysis_error": "error"}.get(k, "rejected"),
                     analysis_sec=e.get("analysis_sec", e.get("duration_sec")), queue_wait_sec=e.get("queue_wait_sec"),
                     total_wait_sec=e.get("total_sec"), total_projects=e.get("total_projects"), demoted=e.get("demoted"),
                     liked_before=e.get("liked_before"), error_stage=e.get("stage"), rejected_reason=e.get("reason"),
                     scoring=e.get("scoring"), cv_lang=e.get("cv_lang"), lang_boost=e.get("lang_boost"),
                     lang_boosted_count=e.get("lang_boosted_count"), cv_sections_found=parse.get("sections_found"),
                     cv_lines=parse.get("lines"))
        elif k == "country_filter":
            o["filter_changes"] = o.get("filter_changes", 0) + 1
            if e.get("countries"):
                o.setdefault("first_filter", ",".join(e["countries"]))
            o["last_filter"] = ",".join(e.get("countries") or [])
        elif k == "country_boost_choice":
            o.setdefault("country_first_answer", "yes" if e.get("apply") else "no")
            o["country_final_view"] = e.get("to_view")
            o["country_changes"] = o.get("country_changes", 0) + 1
        elif k == "participant_info":
            o.update({f: e.get(f) for f in BILGI_ALANLARI})
        elif k == "results_viewed":
            o.setdefault("results_viewed", e.get("time"))
        elif k == "page_opened":
            o.setdefault("device", e.get("device"))
        elif k == "listing_seen":
            o["listings_seen"] = o.get("listings_seen", 0) + 1
        elif k == "listing_link_opened":
            o["links_opened"] = o.get("links_opened", 0) + 1
            if e.get("active_ms") is not None:
                o.setdefault("first_link_active_sec", round(e["active_ms"] / 1000, 1))
        elif k == "tab_hidden":
            o["tab_hidden_count"] = o.get("tab_hidden_count", 0) + 1
        elif k == "show_all_toggled" and e.get("to") == "all":
            o["show_all_opened"] = True
        elif k in ("scroll_depth", "page_left"):
            if e.get("depth_pct") is not None:
                o["max_scroll_pct"] = max(o.get("max_scroll_pct") or 0, e["depth_pct"])
            if e.get("active_ms") is not None:
                o["results_active_sec"] = max(o.get("results_active_sec") or 0, round(e["active_ms"] / 1000, 1))
        elif k == "project_feedback":
            o["votes_up" if e.get("vote_type") == "positive" else "votes_down"] = \
                o.get("votes_up" if e.get("vote_type") == "positive" else "votes_down", 0) + 1
            if e.get("link_opened_before"):
                o["votes_after_link"] = o.get("votes_after_link", 0) + 1
            if e.get("page_active_ms") is not None:
                o.setdefault("first_vote_active_sec", round(e["page_active_ms"] / 1000, 1))
        elif k == "survey":                                   # son anket cevabı geçerli
            o.update(liked=e.get("liked"), had_problem=e.get("had_problem"), process=e.get("process"),
                     problem_types=e.get("problem_types"), comment=e.get("comment"))
        elif k == "faq_question":
            o["faq_questions"] = o.get("faq_questions", 0) + 1
        elif k == "results_shown":
            o["listings_shown"] = e.get("listings_count")
        elif k == "cv_text":
            o["cv_text_saved"] = True
    for o in oturumlar.values():
        o["results_after_sec"] = _saniye(o.get("started"), o.get("results_viewed"))
    oturum_sutun = (["participant_code", "session", "test", "started", "consent_version", "site_lang", "returning",
                     "prev_sessions", "age_band", "gender"] + BILGI_ALANLARI
                    + ["cv_consent", "status", "rejected_reason", "scoring", "cv_lang", "lang_boost", "lang_boosted_count",
                       "country_first_answer", "country_final_view", "country_changes", "first_filter", "last_filter",
                       "filter_changes", "cv_sections_found", "cv_lines", "queue_wait_sec", "analysis_sec", "total_wait_sec",
                       "results_after_sec", "device", "first_link_active_sec", "first_vote_active_sec",
                       "results_active_sec", "listings_seen", "links_opened", "votes_after_link", "tab_hidden_count",
                       "show_all_opened", "max_scroll_pct", "total_projects", "listings_shown", "demoted", "liked_before",
                       "votes_up", "votes_down", "faq_questions", "liked", "had_problem", "process", "problem_types",
                       "comment", "cv_text_saved", "error_stage"])
    oturum_satir = sorted(oturumlar.values(), key=lambda o: (o.get("participant_code") or "", o.get("started") or ""))

    # --- katilimcilar.csv ---
    kisiler = defaultdict(list)
    for o in oturum_satir:
        if o.get("participant_code"):
            kisiler[o["participant_code"]].append(o)
    kisi_satir = []
    for kod, oo in sorted(kisiler.items()):
        ilk = oo[0]
        kisi_satir.append({
            "participant_code": kod,
            "first_analysis": ilk.get("started"), "last_analysis": oo[-1].get("started"),
            "analyses": len(oo), "completed": sum(o.get("status") == "completed" for o in oo),
            "age_band": ilk.get("age_band"), "gender": ilk.get("gender"),
            "votes_up": sum(o.get("votes_up", 0) for o in oo), "votes_down": sum(o.get("votes_down", 0) for o in oo),
            "faq_questions": sum(1 for e in olaylar if e.get("kind") == "faq_question" and e.get("participant_code") == kod),
            "first_liked": ilk.get("liked"), "first_process": ilk.get("process"),
            "last_process": oo[-1].get("process"),
            "cv_text_saved": any(o.get("cv_text_saved") for o in oo),
            **{f: next((o.get(f) for o in reversed(oo) if o.get(f) is not None), None) for f in BILGI_ALANLARI},
        })
    kisi_sutun = list(kisi_satir[0].keys()) if kisi_satir else ["participant_code"]

    # --- zip ---
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("katilimcilar.csv", _csv(kisi_satir, kisi_sutun))
        z.writestr("oturumlar.csv", _csv(oturum_satir, oturum_sutun))
        z.writestr("olaylar.csv", _csv(olaylar_tablo, olay_sutun))
        z.writestr("gosterilen_ilanlar.csv", _csv(gosterilen, gosterilen_sutun))
        kisi_olay = defaultdict(list)
        for e in olaylar_tablo:
            if e.get("participant_code"):
                kisi_olay[e["participant_code"]].append(e)
        for kod, ee in kisi_olay.items():
            z.writestr(f"kisi/{kod}.csv", _csv(ee, olay_sutun))
        if cv_dahil:
            cv = [{"participant_code": e.get("participant_code"), "session": e.get("session"), "time": e.get("time"),
                   "masked": e.get("masked"), "text": e.get("text")} for e in olaylar if e.get("kind") == "cv_text"]
            z.writestr("cv_metinleri.csv", _csv(cv, ["participant_code", "session", "time", "masked", "text"]))
        sayac = Counter(e.get("kind") for e in olaylar)
        z.writestr("BENIOKU.txt", (
            f"FAIR-PASS dışa aktarım · {datetime.now().isoformat(timespec='seconds')}\n"
            f"Test oturumları dahil: {test_dahil} · CV metinleri dahil: {cv_dahil}\n"
            f"Katılımcı: {len(kisi_satir)} · Analiz: {len(oturum_satir)} · Olay: {len(olaylar_tablo)}\n"
            f"Olay türleri: {dict(sayac)}\n\n"
            "katilimcilar.csv  bir satır = bir katılımcı kodu\n"
            "oturumlar.csv     bir satır = bir analiz (bekleme/analiz süreleri, CV dili, bekleme soruları,\n"
            "                  sonuç sayfası etkileşim özetleri; tanımlar docs/VERI_SOZLUGU.md)\n"
            "olaylar.csv       bütün olaylar (participant_code sütunlu)\n"
            "gosterilen_ilanlar.csv  bir satır = bir analizde gösterilen bir ilan: sıra, 11 skor, oy\n"
            "kisi/<KOD>.csv    her katılımcının olayları, zaman sırasıyla\n"
            + ("cv_metinleri.csv  maskelenmiş CV metinleri (kişisel veri: paylaşmayın)\n" if cv_dahil else "")
            + "\nSkor sütunları (puanlama sürümü oturumlar.csv/olaylar.csv'deki 'scoring' alanında; v3_noL):\n"
              "  M_Score_Raw = M_Score   v3 M: IDF ağırlıklı yumuşak kapsama, medyana büzülmüş (0-100)\n"
              "  R_Score_Raw = R_Score   v3 E: CV'de NLI kanıtı, IDF ağırlıklı, büzülmüş (0-100)\n"
              "  *_Normalized            yüzdelik sıra (0-100)\n"
              "  Final_Score = Fair_Score  füzyon: 0.5·M + 0.2·E yüzdelik sıraları, ağırlıklar normalize\n"
              "  S_*                     boş: mektup skoru L kullanılmıyor (sitede mektup yok)\n"
              "  Sıra: ilk 20 MMR (λ=0.7, ilan metni gömmeleri), sonrası Final sırasıyla\n"
            + "\nBu dosyalar takma adlı kişisel veri içerir; açık veri olarak paylaşmadan önce kodları yeni\n"
              "rastgele kimliklerle değiştirin, serbest metinleri kontrol edin.\n").encode("utf-8"))
    return buf.getvalue()


def _yukle(args):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from event_log import read_jsonl
    if args.repo:
        from huggingface_hub import snapshot_download
        yol = snapshot_download(repo_id=args.repo, repo_type="dataset", allow_patterns=["data/*.jsonl"])
        dosyalar = sorted(Path(yol).rglob("*.jsonl"))
    else:
        dosyalar = sorted(Path(args.folder).expanduser().rglob("*.jsonl"))
    olaylar, gorulen = [], set()
    for e in read_jsonl(dosyalar):                       # aynı olay iki kaynaktan geldiyse bir kez say
        anahtar = e.get("event_id") or json.dumps(e, sort_keys=True, ensure_ascii=False)
        if anahtar not in gorulen:
            gorulen.add(anahtar)
            olaylar.append(e)
    return olaylar


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    kaynak = ap.add_mutually_exclusive_group(required=True)
    kaynak.add_argument("--folder", help="JSONL kayıtlarının bulunduğu klasör (alt klasörler dahil)")
    kaynak.add_argument("--repo", help="HF Dataset reposu, ör. kullanici/fair-pass-user-data")
    ap.add_argument("--include-test", action="store_true", help="?test=1 oturumlarını da dahil et")
    ap.add_argument("--cv", action="store_true", help="maskelenmiş CV metinlerini de ekle")
    ap.add_argument("--output", default="fairpass_disa_aktarim.zip")
    a = ap.parse_args()
    veri = disa_aktar(_yukle(a), test_dahil=a.include_test, cv_dahil=a.cv)
    Path(a.output).write_bytes(veri)
    print(f"Yazıldı: {a.output} ({len(veri) / 1024:.1f} KB)")
