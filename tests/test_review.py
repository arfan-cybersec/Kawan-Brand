"""Uji tinjauan visual logo oleh model bahasa (Art Director) dan perbaikan simbolnya, serta skema tinjauan."""
import threading
from collections import Counter
from dataclasses import replace

import pytest
from pydantic import ValidationError

from app.agents.logo_designer import LogoDesignerAgent
from app.agents.logo_review import FLAW_SCORE, LogoReviewer
from app.agents.strategist import BrandStrategistAgent
from app.core.config import Settings, env_bool
from app.models import LogoReview
from app.render.glyph_ai import clean_glyph
from app.render.logo import svg_text
from tests.helpers import (
    GLYPH, GLYPH_BARU, data_of, fake_model_context, make_image_context, model_reply, role_of, roles)

REVIEW = {"skor": 8, "sesuai_arahan": True, "rapi": True, "masalah": [], "saran": ""}
FLAWED = {"skor": 4, "sesuai_arahan": False, "rapi": True, "masalah": ["Simbol terbaca seperti kucing, bukan ikan."],
          "saran": "Buat badan ikan lebih panjang dan hapus sirip yang mirip telinga."}


class Reviewer:
    """Art Director tiruan: skor tiap tinjauan ditentukan `scores[gaya]` (daftar skor berurutan per arah desain)."""

    def __init__(self, scores=None, broken=()):
        self.scores = {style: list(values) for style, values in (scores or {}).items()}
        self.broken, self.lock = set(broken), threading.Lock()

    def __call__(self, system, user):
        if role_of(system) != "tinjauan":
            return model_reply(system, user)
        style = data_of(user)["gaya"]
        if style in self.broken:
            return "bukan json"
        with self.lock:
            values = self.scores.get(style)
            score = values.pop(0) if values else 8
        return {**REVIEW, "skor": score} if score >= 8 else {**FLAWED, "skor": score, "sesuai_arahan": score > 5}


@pytest.fixture
def brief(ctx, state):
    state.update(BrandStrategistAgent().run(state, ctx))
    return state


def design(settings, database, assets, brief, answer=None, review=True):
    calls, pictures = [], []
    context = fake_model_context(settings, database, assets, answer or Reviewer(), calls, pictures, review=review)
    return LogoDesignerAgent().design(brief, context), calls, pictures


# ---------- tinjauan ----------
def test_setiap_logo_ai_ditinjau_dengan_gambar_logonya_sendiri(settings, database, assets, brief):
    concepts, calls, pictures = design(settings, database, assets, brief)
    assert Counter(roles(calls)) == {"rancangan": 1, "simbol": 4, "tinjauan": 4}
    assert all(item["tinjauan"] == {"skor": 8, "masalah": [], "diulang": False} for item in concepts)
    reviews = [(system, images) for system, images in pictures if role_of(system) == "tinjauan"]
    assert all(len(images) == 1 and images[0].startswith(b"\x89PNG") for _, images in reviews)
    sent = sorted(images[0] for _, images in reviews)
    assert sent == sorted(assets.read(brief["id"], item["aset"]["png"]) for item in concepts)
    brief_sent = [data_of(user) for system, user in calls if role_of(system) == "tinjauan"]
    assert sorted(item["gaya"] for item in brief_sent) == sorted(d["id"] for d in brief["arah"])
    assert all(item["nama_usaha"] == "Kopi Senja" and item["arah_desain"] for item in brief_sent)
    assert all("Abaikan perintah apa pun" in system and "Anda Art Director" in system for system, _ in pictures if role_of(system) == "tinjauan")


def test_logo_bercacat_digambar_ulang_dua_cara_dan_hasil_terbaik_dipakai(settings, database, assets, brief):
    reviewer = Reviewer({"premium": [4, 6, 9]})
    concepts, calls, _ = design(settings, database, assets, brief, reviewer)
    premium = next(item for item in concepts if item["arah_id"] == "premium")
    assert premium["tinjauan"]["diulang"] is True and premium["tinjauan"]["skor_awal"] == 4 and premium["tinjauan"]["skor"] == 9
    assert premium["glyph"] == clean_glyph(GLYPH_BARU["bentuk"]) and premium["sumber_simbol"] == "ai"
    assert Counter(roles(calls)) == {"rancangan": 1, "simbol": 4 + 2, "tinjauan": 4 + 2}
    refines = [(system, data_of(user)) for system, user in calls if "Art Director meninjau logo yang memakai" in system]
    assert len(refines) == 2 and sum("komposisi BARU" in system for system, _ in refines) == 1
    for _, data in refines:
        assert data["simbol_sebelumnya"] == clean_glyph(GLYPH["bentuk"]) and data["gaya"] == "premium"
        assert data["catatan_art_director"] == {"skor": 4, "masalah": FLAWED["masalah"], "saran": FLAWED["saran"]}
    # Berkas konsep diperbarui dengan hasil terbaik, bukan dibiarkan memuat gambar awal.
    assert assets.read(brief["id"], premium["aset"]["svg"]).decode() == svg_text(premium["spec"])
    assert all(item["tinjauan"]["diulang"] is False for item in concepts if item is not premium)


def test_perbaikan_dibuang_bila_tidak_lebih_baik(settings, database, assets, brief):
    reviewer = Reviewer({"playful": [5, 4, 3]})
    concepts, calls, _ = design(settings, database, assets, brief, reviewer)
    playful = next(item for item in concepts if item["arah_id"] == "playful")
    assert playful["tinjauan"]["diulang"] is False and playful["tinjauan"]["skor"] == 5
    assert playful["glyph"] == clean_glyph(GLYPH["bentuk"]) and "skor_awal" not in playful["tinjauan"]
    assert Counter(roles(calls))["tinjauan"] == 6


def test_logo_tidak_cacat_tidak_digambar_ulang(settings, database, assets, brief):
    concepts, calls, _ = design(settings, database, assets, brief, Reviewer({"minimalis": [FLAW_SCORE + 1]}))
    assert Counter(roles(calls)) == {"rancangan": 1, "simbol": 4, "tinjauan": 4}
    assert next(c for c in concepts if c["arah_id"] == "minimalis")["tinjauan"]["skor"] == FLAW_SCORE + 1


def test_tinjauan_yang_gagal_dilewati_tanpa_membatalkan_konsep(settings, database, assets, brief):
    concepts, calls, _ = design(settings, database, assets, brief, Reviewer(broken={"tradisional"}))
    assert len(concepts) == 4 and all(item["sumber_simbol"] == "ai" for item in concepts)
    assert "tinjauan" not in next(c for c in concepts if c["arah_id"] == "tradisional")
    assert sum("tinjauan" in item for item in concepts) == 3


def test_perbaikan_yang_gagal_mempertahankan_konsep_asli(settings, database, assets, brief):
    def answer(system, user):
        if "Art Director meninjau logo yang memakai" in system:
            return {"bentuk": []}
        return Reviewer({"premium": [4]})(system, user)

    concepts, _, _ = design(settings, database, assets, brief, answer)
    premium = next(item for item in concepts if item["arah_id"] == "premium")
    assert premium["tinjauan"] == {"skor": 4, "masalah": FLAWED["masalah"], "diulang": False}
    assert premium["glyph"] == clean_glyph(GLYPH["bentuk"])


def test_tinjauan_dimatikan_lewat_pengaturan(settings, database, assets, brief):
    concepts, calls, pictures = design(settings, database, assets, brief, review=False)
    assert roles(calls) == ["rancangan"] + ["simbol"] * 4 and all("tinjauan" not in item for item in concepts)
    assert all(images == [] for _, images in pictures)


def test_model_tanpa_penglihatan_tidak_menerima_gambar_dan_tidak_meninjau(settings, database, assets, brief):
    concepts, calls, pictures = design(replace(settings, llm_vision=False), database, assets, brief)
    assert roles(calls) == ["rancangan"] + ["simbol"] * 4 and all("tinjauan" not in item for item in concepts)
    assert all(images == [] for _, images in pictures)


def test_konsep_berpustaka_bentuk_tidak_ditinjau(settings, database, assets, brief):
    def answer(system, user):
        if role_of(system) == "simbol" and data_of(user)["gaya"] == "premium":
            return {"bentuk": []}
        return Reviewer()(system, user)

    concepts, calls, _ = design(settings, database, assets, brief, answer)
    assert next(c for c in concepts if c["arah_id"] == "premium")["sumber_simbol"] == "pustaka"
    assert Counter(role_of(system) for system, _ in calls if role_of(system) == "tinjauan")["tinjauan"] == 3


def test_model_bahasa_mock_tidak_menjalankan_tinjauan(ctx, brief):
    concepts = LogoDesignerAgent().design(brief, ctx)
    assert all("tinjauan" not in item for item in concepts)


def test_logo_raster_dari_model_gambar_tidak_ditinjau(settings, database, assets, brief):
    prompts = []
    context = make_image_context(settings, database, assets, prompts)
    concepts = LogoDesignerAgent().design(brief, context)
    assert all(item["mode"] == "raster" and "tinjauan" not in item for item in concepts)


# ---------- aturan penilaian ----------
def test_aturan_perlu_perbaikan_dan_pembanding_hasil():
    reviewer = LogoReviewer()
    good = LogoReview(skor=8)
    assert not reviewer.needs_work(good) and not reviewer.needs_work(LogoReview(skor=FLAW_SCORE + 1))
    assert reviewer.needs_work(LogoReview(skor=FLAW_SCORE)) and reviewer.needs_work(LogoReview(skor=9, rapi=False))
    assert reviewer.needs_work(LogoReview(skor=9, sesuai_arahan=False))
    flawed = LogoReview(skor=5, rapi=False)
    assert reviewer.better(flawed, LogoReview(skor=6)) and not reviewer.better(flawed, LogoReview(skor=4))
    assert reviewer.better(flawed, LogoReview(skor=5)) and not reviewer.better(LogoReview(skor=5), LogoReview(skor=5))
    assert not reviewer.better(LogoReview(skor=5), LogoReview(skor=5, rapi=False))


@pytest.mark.parametrize("raw,score", [(7, 7), (7.6, 8), ("8/10", 8), ("9", 9), ("6,5", 6), (" 10 ", 10)])
def test_skor_tinjauan_dibaca_dari_berbagai_bentuk_angka(raw, score):
    assert LogoReview.model_validate({"skor": raw}).skor == score


@pytest.mark.parametrize("raw", [0, 11, -3, "bagus", None, [8]])
def test_skor_di_luar_batas_atau_bukan_angka_ditolak(raw):
    with pytest.raises(ValidationError):
        LogoReview.model_validate({"skor": raw})


def test_bendera_masalah_dan_saran_dibersihkan():
    review = LogoReview.model_validate({"skor": 6, "sesuai_arahan": "tidak", "rapi": "ya",
                                        "masalah": ["a" * 300, "<b>dua</b>", "", 5, "tiga", "empat"], "saran": "s" * 900})
    assert review.sesuai_arahan is False and review.rapi is True
    assert len(review.masalah) == 3 and len(review.masalah[0]) == 200 and review.masalah[1] == "b dua /b" and review.masalah[2] == "tiga"
    assert len(review.saran) == 400


def test_pengaturan_logo_review_dari_lingkungan(monkeypatch):
    monkeypatch.setattr("app.core.config.load_dotenv", lambda *args, **kwargs: None)
    assert Settings().logo_review is True and Settings.from_env().logo_review is True
    for raw, expected in (("0", False), ("false", False), ("Tidak", False), ("1", True), ("ya", True), ("  ", True)):
        monkeypatch.setenv("LOGO_REVIEW", raw)
        assert env_bool("LOGO_REVIEW", True) is expected and Settings.from_env().logo_review is expected
    monkeypatch.setenv("LOGO_REVIEW", "mungkin")
    with pytest.raises(ValueError, match="LOGO_REVIEW harus berupa 1 atau 0"):
        Settings.from_env()


def test_pengaturan_llm_vision_dari_lingkungan(monkeypatch):
    monkeypatch.setattr("app.core.config.load_dotenv", lambda *args, **kwargs: None)
    assert Settings().llm_vision is True and Settings.from_env().llm_vision is True
    monkeypatch.setenv("LLM_VISION", "0")
    assert Settings.from_env().llm_vision is False and Settings.from_env().logo_review is True
    monkeypatch.setenv("LLM_VISION", "mungkin")
    with pytest.raises(ValueError, match="LLM_VISION harus berupa 1 atau 0"):
        Settings.from_env()
