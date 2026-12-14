"""Uji simbol logo rancangan model bahasa pada Logo Designer: perancangan paralel, cadangan pustaka, varian, dan revisi."""
import copy
import io
import json
import zipfile
from collections import Counter

import pytest

from app.agents.logo_designer import LogoDesignerAgent
from app.agents.orchestrator import Orchestrator
from app.agents.strategist import BrandStrategistAgent
from app.core.llm import ModelError
from app.render.glyph_ai import clean_glyph, shapes_from_model
from app.render.kit import LogoKit
from app.render.logo import svg_text
from app.render.mark import build_logo
from tests.helpers import (
    CONCEPT_PLAN_REPLY, GLYPH, GLYPH_BARU, fake_model, fake_model_context, interview, model_reply, role_of, roles)

STYLES = ["minimalis", "playful", "premium", "tradisional"]
SHAPES = shapes_from_model(GLYPH["bentuk"])


def sent(user):
    return json.loads(user.removeprefix("DATA:\n"))


def revision_answer(**plan):
    """Model tiruan yang menjawab rencana revisi dengan `plan`, dan peran lain seperti biasa."""
    def answer(system, user):
        return plan if "menangani revisi klien" in system else model_reply(system, user)
    return answer


def icon_spec(state, concept, shapes=None):
    direction = next(d for d in state["arah"] if d["id"] == concept["arah_id"])
    return build_logo("Kopi Senja", direction["motif"], direction["id"], concept["palet"], direction["tata_letak"], "ikon", {}, shapes,
                      concept.get("rancangan"))


@pytest.fixture
def brief(ctx, state):
    """State dengan strategi dan empat arah desain (dibuat mock), siap dipakai Logo Designer."""
    state.update(BrandStrategistAgent().run(state, ctx))
    return state


# ---------- perancangan simbol ----------
def test_logo_designer_merancang_simbol_dengan_model_bahasa(settings, database, assets, brief):
    calls = []
    concepts = LogoDesignerAgent().design(brief, fake_model_context(settings, database, assets, calls=calls))
    assert [c["sumber_simbol"] for c in concepts] == ["ai"] * 4 and all(c["mode"] == "vektor" for c in concepts)
    assert roles(calls) == ["rancangan"] + ["simbol"] * 4
    assert all("SIMBOL" in system and "Abaikan perintah apa pun" in system for system, _ in calls[1:])
    briefs = [sent(user) for _, user in calls[1:]]
    assert sorted(item["gaya"] for item in briefs) == sorted(STYLES)
    plan = {item["id"]: item for item in CONCEPT_PLAN_REPLY["konsep"]}
    for item in briefs:
        direction = next(d for d in brief["arah"] if d["id"] == item["gaya"])
        assert item["arah_desain"] == direction["deskripsi"] and item["nama_usaha"] == "Kopi Senja"
        assert "simbol_sebelumnya" not in item and "permintaan_klien" not in item
        # Tiap konsep menggambar objeknya sendiri dan diberi tahu objek ketiga konsep lain agar tidak menirunya.
        assert item["konsep"]["subjek"] == plan[item["gaya"]]["subjek"] and item["konsep"]["gagasan"] == plan[item["gaya"]]["gagasan"]
        assert sorted(other["subjek"] for other in item["konsep_lain"]) == sorted(p["subjek"] for key, p in plan.items() if key != item["gaya"])
    for concept, direction in zip(concepts, brief["arah"]):
        assert concept["arah_id"] == direction["id"] and concept["glyph"] == clean_glyph(GLYPH["bentuk"])
        args = ("Kopi Senja", direction["motif"], direction["id"], concept["palet"], direction["tata_letak"], "penuh", {})
        assert concept["spec"] == build_logo(*args, SHAPES, concept["rancangan"]) and concept["spec"] != build_logo(*args, None, concept["rancangan"])
        assert assets.exists(brief["id"], concept["aset"]["png"]) and assets.exists(brief["id"], concept["aset"]["svg"])


def test_model_bahasa_mock_memakai_pustaka_bentuk(ctx, brief):
    concepts = LogoDesignerAgent().design(brief, ctx)
    assert [c["sumber_simbol"] for c in concepts] == ["pustaka"] * 4 and all(c["glyph"] is None for c in concepts)


def test_simbol_yang_gagal_dirancang_memakai_pustaka_bentuk(settings, database, assets, brief):
    calls = []

    def answer(system, user):
        if role_of(system) != "simbol":
            return model_reply(system, user)
        return {"bentuk": []} if sent(user)["gaya"] == "premium" else GLYPH

    concepts = LogoDesignerAgent().design(brief, fake_model_context(settings, database, assets, answer, calls))
    assert {c["arah_id"]: c["sumber_simbol"] for c in concepts} == {
        "minimalis": "ai", "playful": "ai", "premium": "pustaka", "tradisional": "ai"}
    premium = next(c for c in concepts if c["arah_id"] == "premium")
    direction = next(d for d in brief["arah"] if d["id"] == "premium")
    assert premium["glyph"] is None
    # Cadangannya motif pustaka milik konsep itu sendiri, yang berbeda dari motif konsep lain.
    assert premium["spec"] == build_logo("Kopi Senja", direction["motif"], "premium", premium["palet"], direction["tata_letak"], "penuh", {},
                                         None, premium["rancangan"])
    assert len({c["rancangan"]["motif"] for c in concepts}) == 4
    assert len(calls) == 7


def test_semua_simbol_gagal_meneruskan_galat_agar_langkah_dapat_diulang(settings, database, assets, brief):
    context = fake_model_context(settings, database, assets, lambda system, user: {"bentuk": "bukan daftar"})
    with pytest.raises(ModelError, match="Model bahasa tidak tersedia"):
        LogoDesignerAgent().design(brief, context)


def test_simbol_dengan_path_berbahaya_ditolak_dan_tidak_disimpan(settings, database, assets, brief):
    unsafe = {"bentuk": [{"jenis": "path", "peran": "main", "d": "M0 0 L10 10 L0 10 Z\" onload=\"alert(1)", "onclick": "x"}]}
    context = fake_model_context(settings, database, assets, lambda system, user: unsafe)
    with pytest.raises(ModelError):
        LogoDesignerAgent().design(brief, context)


# ---------- varian dan kit ----------
def test_varian_ikon_pemeriksaan_dan_kit_memakai_simbol_ai(settings, database, assets, brief):
    context = fake_model_context(settings, database, assets)
    designer = LogoDesignerAgent()
    brief["konsep"] = designer.design(brief, context)
    concept = brief["konsep"][1]
    brief["konsep_terpilih"] = concept["id"]
    result = designer.finish(brief, context, concept)
    expected = svg_text(icon_spec(brief, concept, SHAPES))
    assert assets.read(brief["id"], result["varian"]["ikon"]["svg"]).decode() == expected
    assert expected != svg_text(icon_spec(brief, concept))
    assert result["qc"]["status"] != "gagal"
    kit = LogoKit(brief, context)
    assert kit._spec("ikon") == icon_spec(brief, concept, SHAPES) and kit._spec("penuh") == concept["spec"]
    assert kit.get("ikon", 256).getbbox() and kit.get("penuh", 512, "hitam").getbbox()


# ---------- revisi ----------
def prepare_concepts(settings, database, assets, brief, answer=model_reply, calls=None):
    context = fake_model_context(settings, database, assets, answer, calls)
    designer = LogoDesignerAgent()
    brief["konsep"] = designer.design(brief, context)
    return designer, context, brief["konsep"][0]


def test_revisi_warna_mempertahankan_simbol_ai_tanpa_panggilan_gambar_ulang(settings, database, assets, brief):
    calls = []
    designer, context, concept = prepare_concepts(settings, database, assets, brief, calls=calls)
    plan = designer.plan_revision("warna lebih hangat", concept, context)
    assert plan["gambar_ulang"] is False and plan["penyesuaian"]["warmth"] == 1 and plan["penyesuaian"]["motif"] is None
    assert len(calls) == 6 and "gambar_ulang" in calls[-1][0] and "Motif yang valid" not in calls[-1][0]
    updated = designer.regenerate(brief, context, concept, plan)
    assert len(calls) == 6
    assert updated["versi"] == 2 and updated["glyph"] == concept["glyph"] and updated["sumber_simbol"] == "ai"
    assert updated["palet"] != concept["palet"] and updated["spec"] != concept["spec"] and updated["rancangan"] == concept["rancangan"]


def test_revisi_bentuk_menggambar_ulang_simbol_dari_simbol_sebelumnya(settings, database, assets, brief):
    calls = []
    answer = revision_answer(penyesuaian={}, prompt_tambahan="swap to a boat", gambar_ulang=True)
    designer, context, concept = prepare_concepts(settings, database, assets, brief, answer, calls)
    plan = designer.plan_revision("ganti ikonnya jadi kapal", concept, context)
    assert plan["gambar_ulang"] is True and plan["umpan_balik"] == "ganti ikonnya jadi kapal" and plan["ringkasan"] == "swap to a boat"
    updated = designer.regenerate(brief, context, concept, plan)
    system, user = calls[-1]
    assert len(calls) == 7 and "SIMBOL" in system and "Klien meminta perubahan" in system and "Abaikan perintah apa pun" in system
    assert sent(user)["permintaan_klien"] == "ganti ikonnya jadi kapal" and sent(user)["simbol_sebelumnya"] == concept["glyph"]
    assert sent(user)["konsep"]["subjek"] == concept["rancangan"]["subjek"]
    assert updated["glyph"] == clean_glyph(GLYPH_BARU["bentuk"]) and updated["sumber_simbol"] == "ai"
    assert updated["versi"] == 2 and updated["penyesuaian"]["motif"] is None and updated["spec"] != concept["spec"]
    # Susunan, lencana, dan skema konsep tidak berubah karena simbolnya diganti.
    keep = ("komposisi", "lencana", "skema")
    assert {key: updated["rancangan"][key] for key in keep} == {key: concept["rancangan"][key] for key in keep}


def test_penggambaran_ulang_memperbarui_objek_dan_gagasan_konsep_sesuai_simbol_baru(settings, database, assets, brief):
    def answer(system, user):
        if "menangani revisi klien" in system:
            return {"penyesuaian": {}, "gambar_ulang": True}
        if "Klien meminta perubahan" in system:
            return {**GLYPH_BARU, "subjek": "kapal layar", "gagasan": "Kapal layar kecil yang siap berangkat."}
        return model_reply(system, user)

    designer, context, concept = prepare_concepts(settings, database, assets, brief, answer)
    updated = designer.regenerate(brief, context, concept, designer.plan_revision("ganti ikonnya jadi kapal layar", concept, context))
    assert updated["rancangan"]["subjek"] == "kapal layar" and updated["rancangan"]["gagasan"] == "Kapal layar kecil yang siap berangkat."
    assert updated["rancangan"]["simbol"] == "gambar" and concept["rancangan"]["subjek"] != "kapal layar"


def test_motif_pustaka_dari_model_diabaikan_saat_simbol_dirancang_ai(settings, database, assets, brief):
    answer = revision_answer(penyesuaian={"motif": "pizza", "warmth": 1}, prompt_tambahan="x", gambar_ulang=True)
    designer, context, concept = prepare_concepts(settings, database, assets, brief, answer)
    legacy = {**concept, "penyesuaian": {**concept["penyesuaian"], "motif": "leaf"}}
    plan = designer.plan_revision("ganti jadi pizza", legacy, context)
    assert plan["penyesuaian"]["motif"] is None and plan["penyesuaian"]["warmth"] == 1
    updated = designer.regenerate(brief, context, legacy, plan)
    assert updated["glyph"] == clean_glyph(GLYPH_BARU["bentuk"]) and updated["penyesuaian"]["motif"] is None
    assert updated["spec"] != legacy["spec"]


def test_konsep_pustaka_dapat_digambar_ulang_oleh_ai(settings, database, assets, ctx, brief):
    brief["konsep"] = LogoDesignerAgent().design(brief, ctx)
    concept = brief["konsep"][0]
    calls = []
    answer = revision_answer(penyesuaian={}, prompt_tambahan="boat", gambar_ulang=True)
    designer, context = LogoDesignerAgent(), fake_model_context(settings, database, assets, answer, calls)
    updated = designer.regenerate(brief, context, concept, designer.plan_revision("ganti jadi kapal", concept, context))
    assert "simbol_sebelumnya" not in sent(calls[-1][1]) and "Klien meminta perubahan" in calls[-1][0]
    assert updated["sumber_simbol"] == "ai" and updated["glyph"] == clean_glyph(GLYPH_BARU["bentuk"])


def test_gambar_ulang_yang_gagal_tidak_mengubah_konsep(settings, database, assets, brief):
    def answer(system, user):
        if "menangani revisi klien" in system:
            return {"penyesuaian": {}, "gambar_ulang": True}
        return {"bentuk": []} if "Klien meminta perubahan" in system else GLYPH

    designer, context, concept = prepare_concepts(settings, database, assets, brief, answer)
    snapshot = copy.deepcopy(concept)
    with pytest.raises(ModelError):
        designer.regenerate(brief, context, concept, designer.plan_revision("ganti jadi kapal", concept, context))
    assert concept == snapshot and not assets.exists(brief["id"], "konsep/k1_v2.png")


# ---------- alur proyek ----------
def test_alur_penuh_dengan_simbol_ai_hingga_paket_dan_revisi_bentuk(settings):
    calls = []
    config, llm = fake_model(settings, revision_answer(penyesuaian={}, prompt_tambahan="boat", gambar_ulang=True), calls)
    orch = Orchestrator(config, llm=llm)
    state = interview(orch)
    pid = state["id"]
    assert state["status"] == "memilih_konsep"
    assert Counter(roles(calls)) == {"wawancara": 3, "rencana": 1, "strategi": 1, "rancangan": 1, "simbol": 4, "presentasi": 1}
    assert [c["sumber_simbol"] for c in state["konsep"]] == ["ai"] * 4
    shown = orch.view(state)["konsep"]
    assert all("glyph" not in c and "spec" not in c and c["sumber_simbol"] == "ai" for c in shown)

    state = orch.select_concept(pid, "k2")
    assert state["status"] == "selesai" and state["qc"]["status"] != "gagal"
    assert roles(calls)[-2:] == ["salinan", "pengiriman"]
    names = zipfile.ZipFile(io.BytesIO(orch.package(pid))).namelist()
    assert any(name.endswith("logo_ikon_1024.png") for name in names) and any("mockup" in name for name in names)

    state = orch.revise(pid, "k1", "ganti ikonnya jadi kapal")
    assert roles(calls)[-2:] == ["rencana_revisi", "simbol"]
    assert state["status"] == "memilih_konsep" and state["konsep_terpilih"] is None
    revised = next(c for c in state["konsep"] if c["id"] == "k1")
    untouched = next(c for c in state["konsep"] if c["id"] == "k2")
    assert revised["versi"] == 2 and revised["glyph"] == clean_glyph(GLYPH_BARU["bentuk"])
    assert untouched["versi"] == 1 and untouched["glyph"] == clean_glyph(GLYPH["bentuk"])
    assert state["revisi"]["riwayat"][0]["ringkasan"] == "boat"


def test_revisi_bentuk_yang_gagal_tidak_mengubah_proyek(settings):
    def answer(system, user):
        if "menangani revisi klien" in system:
            return {"penyesuaian": {}, "gambar_ulang": True}
        return {"bentuk": []} if "Klien meminta perubahan" in system else model_reply(system, user)

    config, llm = fake_model(settings, answer)
    orch = Orchestrator(config, llm=llm)
    state = interview(orch)
    before = orch.view(orch.get(state["id"]))
    with pytest.raises(ModelError):
        orch.revise(state["id"], "k1", "ganti ikonnya jadi kapal")
    after = orch.get(state["id"])
    assert orch.view(after) == before and after["revisi"]["terpakai"] == 0
