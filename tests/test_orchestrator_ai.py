"""Uji Orchestrator berbasis model bahasa: rencana dan arahan ke tim, tanya ulang, presentasi, pesan bebas klien, dan pesan penutup."""
import io
import threading
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.agents.orchestrator import MAX_MESSAGES, Orchestrator, new_orchestration
from app.core.database import ProjectNotFound
from app.core.llm import ModelError
from app.main import create_app
from app.models import AgentError
from app.render.sheet import contact_sheet
from tests.helpers import (
    COPY_REPLY, PLAN_REPLY, PRESENT_REPLY, data_of, fake_model, interview, model_reply, plain, role_of, trail)


def overriding(**replies):
    """Model tiruan bawaan, tetapi peran tertentu dijawab `replies[peran]` (dict, teks, atau fungsi (user) -> balasan)."""
    def answer(system, user):
        role = role_of(system)
        if role in replies:
            value = replies[role]
            return value(user) if callable(value) else value
        return model_reply(system, user)

    return answer


def make(settings, answer=model_reply, calls=None, pictures=None):
    config, llm = fake_model(settings, answer, calls, pictures)
    return Orchestrator(config, llm=llm)


def kinds(state, count):
    return [(item["dari"], item["tindakan"]) for item in state["orkestrator"]["pesan"][-count:]]


def jawab(**fields):
    return {"tindakan": "jawab", "konsep": None, "balasan": "Baik.", **fields}


# ---------- rencana dan arahan ----------
def test_rencana_orchestrator_diteruskan_sebagai_arahan_ke_strategist_dan_logo_designer(settings):
    calls = []
    orch = make(settings, calls=calls)
    state = interview(orch)
    notes = state["orkestrator"]
    assert notes["arahan"] == {"ringkasan": PLAN_REPLY["ringkasan"], **PLAN_REPLY["arahan"], "perhatian": PLAN_REPLY["perhatian"]}
    assert notes["pesan"][0] == {**notes["pesan"][0], "dari": "orchestrator", "tindakan": "arahan",
                                 "isi": "Profil klien sudah lengkap. " + PLAN_REPLY["ringkasan"]}
    sent = {role: [data_of(user) for system, user in calls if role_of(system) == role]
            for role in ("rencana", "strategi", "rancangan", "simbol")}
    assert sent["rencana"][0]["boleh_tanya_ulang"] is True and sent["rencana"][0]["profil"]["nama_usaha"] == "Kopi Senja"
    assert sent["strategi"][0]["arahan_orchestrator"] == {"untuk_anda": PLAN_REPLY["arahan"]["strategist"],
                                                          "ringkasan_klien": PLAN_REPLY["ringkasan"], "perhatian": PLAN_REPLY["perhatian"]}
    # Arahan untuk Logo Designer dipakai pada rancangan konsep; tiap simbol lalu menggambar objek rancangannya sendiri.
    assert len(sent["rancangan"]) == 1 and sent["rancangan"][0]["arahan_orchestrator"] == {
        "untuk_anda": PLAN_REPLY["arahan"]["logo_designer"], "perhatian": PLAN_REPLY["perhatian"]}
    assert len(sent["simbol"]) == 4
    assert all("arahan_orchestrator" not in item and item["perhatian"] == PLAN_REPLY["perhatian"] and item["konsep"]["subjek"]
               for item in sent["simbol"])
    assert trail(orch, state["id"])[:5] == [
        ("orchestrator", "proyek_dibuat"), ("orchestrator", "arahan_dibuat"), ("interview_agent", "profil_selesai"),
        ("strategist_agent", "mulai"), ("strategist_agent", "selesai")]
    assert state["langkah"]["orchestrator"]["status"] == "siaga" and state["langkah"]["interview"]["status"] == "selesai"


def test_orchestrator_menanyakan_ulang_sekali_lalu_melanjutkan(settings):
    question = "Bisa sebutkan produk andalannya secara lebih spesifik?"
    calls = []
    orch = make(settings, overriding(rencana={"keputusan": "tanya_ulang", "pertanyaan": question}), calls)
    state = interview(orch)
    pid = state["id"]
    assert state["status"] == "wawancara" and state["profil"] is None and state["wawancara"]["selesai"] is False
    assert state["wawancara"]["riwayat"][-1] == {"peran": "agen", "nama": "Orchestrator Agent", "teks": question}
    assert state["orkestrator"]["tanya_ulang"] == 1 and state["orkestrator"]["arahan"] is None and state["strategi"] is None
    assert kinds(state, 1) == [("orchestrator", "tanya_ulang")] and state["langkah"]["interview"]["status"] == "berjalan"
    events = trail(orch, pid)
    assert ("orchestrator", "tanya_ulang") in events and ("interview_agent", "profil_selesai") not in events
    assert not any(agent == "strategist_agent" for agent, _ in events)
    assert orch.view(state)["wawancara"]["berikutnya"] is None
    # Klien menjawab, wawancara selesai lagi, dan Orchestrator wajib melanjutkan walau model masih ingin bertanya.
    state = orch.chat(pid, "kopi susu dan roti bakar")
    assert state["status"] == "memilih_konsep" and state["orkestrator"]["tanya_ulang"] == 1 and len(state["konsep"]) == 4
    assert [role_of(system) for system, _ in calls].count("rencana") == 2
    assert [data_of(user)["boleh_tanya_ulang"] for system, user in calls if role_of(system) == "rencana"] == [True, False]
    assert trail(orch, pid).count(("interview_agent", "profil_selesai")) == 1


def test_rencana_tanya_ulang_tanpa_pertanyaan_ditolak_sebagai_balasan_tidak_valid(settings):
    orch = make(settings, overriding(rencana={"keputusan": "tanya_ulang", "pertanyaan": ""}))
    state = interview(orch)
    assert state["status"] == "perlu_tindakan" and state["kesalahan"]["agent"] == "Orchestrator Agent"
    assert "Model bahasa tidak tersedia" in state["kesalahan"]["pesan"]


def test_kegagalan_rencana_menandai_orchestrator_gagal_lalu_dapat_diulang(settings):
    broken = {"ya": True}
    orch = make(settings, overriding(rencana=lambda user: "bukan json" if broken["ya"] else PLAN_REPLY))
    state = interview(orch)
    pid = state["id"]
    assert state["status"] == "perlu_tindakan" and state["kesalahan"]["agent"] == "Orchestrator Agent"
    assert state["langkah"]["orchestrator"]["status"] == "gagal" and state["langkah"]["interview"]["status"] == "berjalan"
    assert state["wawancara"]["selesai"] and state["profil"] and state["strategi"] is None
    assert ("interview_agent", "profil_selesai") not in trail(orch, pid)
    broken["ya"] = False
    state = orch.retry(pid)
    assert state["status"] == "memilih_konsep" and state["langkah"]["orchestrator"]["status"] == "siaga"
    assert state["langkah"]["interview"]["status"] == "selesai" and state["orkestrator"]["arahan"]["strategist"]
    assert trail(orch, pid).count(("interview_agent", "profil_selesai")) == 1


def test_satu_pesan_lengkap_pada_mode_model_langsung_menyusun_rencana_tanpa_pertanyaan_lanjutan(settings):
    profil = {"nama_usaha": "Kopi Senja", "bidang": "kedai kopi", "produk": "kopi susu dan roti bakar", "target_pasar": "mahasiswa"}
    reply = {"profil": profil, "selesai": True,
             "balasan": "Kopi Senja, kedai kopi dengan kopi susu dan roti bakar untuk mahasiswa. Saya teruskan ke tim."}
    calls = []
    orch = make(settings, overriding(wawancara=reply), calls)
    pid = orch.create()["id"]
    state = orch.chat(pid, "Kopi Senja, kedai kopi, jual kopi susu dan roti bakar untuk mahasiswa")
    assert state["status"] == "memilih_konsep" and state["wawancara"]["indeks"] == 3 and len(state["konsep"]) == 4
    assert [role_of(system) for system, _ in calls].count("wawancara") == 1 and state["wawancara"]["giliran"] == 1
    assert plain(state["profil"]) == {**profil, "gaya": [], "warna_dihindari": []}
    sent = data_of(next(user for system, user in calls if role_of(system) == "rencana"))
    assert sent["profil"]["gaya"] == [] and sent["profil"]["warna_dihindari"] == [] and sent["profil"]["target_pasar"] == "mahasiswa"


# ---------- presentasi konsep ----------
def test_presentasi_konsep_menyimpan_pesan_dan_rekomendasi(settings):
    orch = make(settings)
    state = interview(orch)
    notes = state["orkestrator"]
    assert notes["disajikan"] is True and notes["rekomendasi"] == "k2"
    assert {key: value for key, value in notes["pesan"][-1].items() if key != "waktu"} == {
        "dari": "orchestrator", "isi": PRESENT_REPLY["pesan"], "tindakan": "presentasi"}
    assert orch.view(state)["orkestrator"] == notes


@pytest.mark.parametrize("recommended,expected", [("K3", "k3"), ("k9", None), ("konsep dua", None), (None, None)])
def test_rekomendasi_dinormalkan_atau_dibuang_bila_tidak_sah(settings, recommended, expected):
    orch = make(settings, overriding(presentasi={**PRESENT_REPLY, "rekomendasi": recommended}))
    assert interview(orch)["orkestrator"]["rekomendasi"] == expected


def test_presentasi_memuat_ringkasan_konsep_dan_sisa_revisi(settings):
    calls = []
    interview(make(settings, calls=calls))
    data = data_of(next(user for system, user in calls if role_of(system) == "presentasi"))
    assert data["sisa_revisi"] == 3 and [item["id"] for item in data["konsep"]] == ["k1", "k2", "k3", "k4"]
    assert all(item["simbol"] == "dirancang AI" and item["gambaran"] for item in data["konsep"])
    assert data["strategi"]["tagline"] and data["profil"]["nama_usaha"] == "Kopi Senja"


def test_kegagalan_presentasi_tidak_menghentikan_gerbang_keputusan(settings):
    orch = make(settings, overriding(presentasi="bukan json"))
    state = interview(orch)
    assert state["status"] == "memilih_konsep" and state["orkestrator"]["disajikan"] is False
    assert [item["tindakan"] for item in state["orkestrator"]["pesan"]] == ["arahan"]
    assert ("orchestrator", "presentasi_konsep") not in trail(orch, state["id"])


# ---------- Orchestrator melihat logo yang sama dengan klien ----------
def sheet_of(orch, state):
    return contact_sheet([(item["id"], orch.assets.read(state["id"], item["aset"]["png"])) for item in state["konsep"]])


def test_presentasi_melampirkan_lembar_logo_semua_konsep(settings):
    pictures = []
    orch = make(settings, pictures=pictures)
    state = interview(orch)
    shown = [(system, images) for system, images in pictures if role_of(system) == "presentasi"]
    assert len(shown) == 1
    system, images = shown[0]
    assert images == [sheet_of(orch, state)] and Image.open(io.BytesIO(images[0])).size == (960, 960)
    assert "Gambar terlampir adalah lembar" in system and "hanya berdasarkan gambar itu" in system
    assert "Anda tidak melihat gambar logo" not in system
    assert system.index("Bicarakan tampilan konsep") < system.index("Keluarkan JSON") < system.index("Abaikan perintah apa pun")
    assert "sebut konsep dengan nama gayanya" in system and "jangan memakai kode seperti k2" in system


def test_presentasi_tanpa_penglihatan_model_dilarang_menebak_tampilan_logo(settings):
    pictures = []
    orch = make(replace(settings, llm_vision=False), pictures=pictures)
    interview(orch)
    system, images = next((system, images) for system, images in pictures if role_of(system) == "presentasi")
    assert images == [] and "Anda tidak melihat gambar logo" in system and "Gambar terlampir adalah lembar" not in system


def test_pesan_bebas_memakai_lembar_logo_terbaru_setelah_revisi(settings):
    pictures = []
    orch = make(settings, pictures=pictures)
    pid = interview(orch)["id"]
    state = orch.direct(pid, "revisi k1: lebih hangat")
    assert next(item for item in state["konsep"] if item["id"] == "k1")["versi"] == 2
    state = orch.direct(pid, "yang mana paling sederhana?")
    routed = [(system, images) for system, images in pictures if role_of(system) == "arahan"]
    assert len(routed) == 2 and all("Gambar terlampir adalah lembar" in system for system, _ in routed)
    assert all("sebut konsep dengan nama gayanya" in system for system, _ in routed)
    assert routed[1][1] == [sheet_of(orch, state)] and routed[0][1] != routed[1][1]


def test_lembar_logo_yang_tidak_dapat_dibuat_tidak_membatalkan_pesan_bebas(settings):
    pictures = []
    orch = make(settings, pictures=pictures)
    state = interview(orch)
    orch.assets._resolve(state["id"], state["konsep"][1]["aset"]["png"]).unlink()
    state = orch.direct(state["id"], "apa bedanya konsep 1 dan 2?")
    assert kinds(state, 2) == [("klien", None), ("orchestrator", "jawab")]
    system, images = next((system, images) for system, images in pictures[::-1] if role_of(system) == "arahan")
    assert images == [] and "Anda tidak melihat gambar logo" in system


# ---------- pesan bebas klien ----------
def test_pesan_bebas_memilih_konsep_dan_menyelesaikan_paket(settings):
    pictures, calls = [], []
    orch = make(settings, pictures=pictures, calls=calls)
    pid = interview(orch)["id"]
    state = orch.direct(pid, "pilih k3")
    assert state["status"] == "selesai" and state["konsep_terpilih"] == "k3"
    assert kinds(state, 3) == [("klien", None), ("orchestrator", "pilih"), ("orchestrator", "kirim")]
    assert state["salinan"]["cerita_merek"] == COPY_REPLY["cerita_merek"]
    events = trail(orch, pid)
    marks = [item for item in events if item[1] in {"pesan_klien", "konsep_dipilih", "salinan_dibuat", "pesan_akhir", "proyek_selesai"}]
    assert marks == [("orchestrator", "pesan_klien"), ("orchestrator", "konsep_dipilih"), ("strategist_agent", "salinan_dibuat"),
                     ("orchestrator", "pesan_akhir"), ("orchestrator", "proyek_selesai")]
    # Teks panduan ditulis di dalam langkah Guideline, setelah modul mulai dan sebelum selesai.
    assert events.index(("guideline_modul", "mulai")) < events.index(("strategist_agent", "salinan_dibuat")) < events.index(("guideline_modul", "selesai"))
    # Logo terpilih dilampirkan sebagai gambar agar uraian simbol sesuai gambar akhir.
    attached = [images for system, images in pictures if role_of(system) == "salinan"]
    assert len(attached) == 1 and attached[0] == [orch.assets.read(pid, state["konsep"][2]["aset"]["png"])]
    route = data_of(next(user for system, user in calls if role_of(system) == "arahan"))
    assert route["pesan_klien"] == "pilih k3" and route["konsep_terpilih"] is None and route["sisa_revisi"] == 3


def test_pesan_bebas_merevisi_konsep(settings):
    orch = make(settings)
    pid = interview(orch)["id"]
    state = orch.direct(pid, "revisi k1: lebih hangat")
    concept = next(item for item in state["konsep"] if item["id"] == "k1")
    assert concept["versi"] == 2 and state["revisi"]["terpakai"] == 1 and state["status"] == "memilih_konsep"
    assert state["revisi"]["riwayat"][0]["umpan_balik"] == "lebih hangat" and state["revisi"]["riwayat"][0]["konsep"] == "k1"
    assert kinds(state, 2) == [("klien", None), ("orchestrator", "revisi")]
    assert ("orchestrator", "pesan_klien") in trail(orch, pid)


def test_pesan_bebas_yang_hanya_dijawab_tidak_mengubah_proyek(settings):
    orch = make(settings)
    pid = interview(orch)["id"]
    before = orch.get(pid)
    state = orch.direct(pid, "apa bedanya konsep 1 dan 2?")
    assert kinds(state, 2) == [("klien", None), ("orchestrator", "jawab")]
    assert state["konsep_terpilih"] is None and state["revisi"] == before["revisi"] and state["konsep"] == before["konsep"]
    assert state["status"] == "memilih_konsep"
    assert [item for item in orch.db.events(pid) if item["peristiwa"] == "pesan_klien"][0]["rincian"] == {"tindakan": "jawab"}


def test_tindakan_tanpa_konsep_sah_diganti_pertanyaan_klarifikasi(settings):
    orch = make(settings, overriding(arahan={"tindakan": "pilih", "konsep": None, "balasan": "Baik, saya pilihkan untuk Anda."}))
    pid = interview(orch)["id"]
    state = orch.direct(pid, "yang itu saja")
    assert state["konsep_terpilih"] is None and state["status"] == "memilih_konsep"
    assert state["orkestrator"]["pesan"][-1]["isi"].startswith("Konsep mana yang Anda maksud?")
    assert "pilihkan" not in state["orkestrator"]["pesan"][-1]["isi"] and kinds(state, 1) == [("orchestrator", "jawab")]


def test_revisi_tanpa_konsep_memakai_konsep_terpilih(settings):
    orch = make(settings, overriding(arahan=lambda user: {"tindakan": "revisi", "konsep": None, "umpan_balik": "warna lebih hangat", "balasan": "Siap."}))
    pid = interview(orch)["id"]
    orch.select_concept(pid, "k2")
    state = orch.direct(pid, "ubah warnanya dong")
    assert state["revisi"]["riwayat"][-1]["konsep"] == "k2" and state["revisi"]["riwayat"][-1]["umpan_balik"] == "warna lebih hangat"
    assert state["status"] == "memilih_konsep" and state["konsep_terpilih"] is None


def test_revisi_ditolak_bila_kuota_habis_atau_umpan_balik_terlalu_pendek(settings):
    orch = make(settings, overriding(arahan={"tindakan": "revisi", "konsep": "k1", "umpan_balik": "", "balasan": "Siap, direvisi."}))
    pid = interview(orch)["id"]
    state = orch.direct(pid, "ok")
    assert state["revisi"]["terpakai"] == 0 and state["orkestrator"]["pesan"][-1]["isi"].startswith("Boleh jelaskan perubahan")
    stored = orch.db.load(pid)
    stored["revisi"]["terpakai"] = stored["revisi"]["batas"]
    orch.db.save(stored)
    state = orch.direct(pid, "ganti jadi lebih modern")
    assert state["revisi"]["terpakai"] == 3 and "Batas 3 putaran revisi sudah tercapai" in state["orkestrator"]["pesan"][-1]["isi"]
    assert "Siap, direvisi" not in state["orkestrator"]["pesan"][-1]["isi"] and kinds(state, 1) == [("orchestrator", "jawab")]
    assert all(item["versi"] == 1 for item in state["konsep"])


def test_pesan_bebas_menolak_mode_mock_status_salah_dan_pesan_pendek(settings):
    mock = Orchestrator(settings)
    pid = mock.create()["id"]
    with pytest.raises(AgentError, match="model bahasa nyata") as error:
        mock.direct(pid, "halo")
    assert error.value.code == 409
    orch = make(settings)
    waiting = orch.create()["id"]
    with pytest.raises(AgentError, match="menunggu keputusan Anda") as error:
        orch.direct(waiting, "halo")
    assert error.value.code == 409
    ready = interview(orch)["id"]
    with pytest.raises(AgentError, match="pesan yang jelas") as error:
        orch.direct(ready, " a ")
    assert error.value.code == 422
    with pytest.raises(ProjectNotFound):
        orch.direct("0" * 32, "halo")


def test_kegagalan_model_pada_pesan_bebas_tidak_mengubah_proyek(settings):
    orch = make(settings, overriding(arahan="bukan json"))
    pid = interview(orch)["id"]
    before = orch.get(pid)
    with pytest.raises(ModelError, match="Model bahasa tidak tersedia"):
        orch.direct(pid, "pilih k1")
    assert orch.get(pid) == before


def test_kegagalan_tindakan_setelah_penafsiran_membatalkan_pesan_juga(settings):
    orch = make(settings, overriding(arahan={"tindakan": "revisi", "konsep": "k1", "umpan_balik": "lebih hangat", "balasan": "Siap."},
                                     rencana_revisi="bukan json"))
    pid = interview(orch)["id"]
    before = orch.get(pid)
    with pytest.raises(ModelError):
        orch.direct(pid, "revisi konsep pertama")
    after = orch.get(pid)
    assert after["orkestrator"] == before["orkestrator"] and after["revisi"] == before["revisi"] and after["status"] == "memilih_konsep"


# ---------- pesan penutup ----------
def test_pesan_penutup_ditulis_sekali_per_paket_dan_diperbarui_saat_konsep_berganti(settings):
    calls = []
    orch = make(settings, calls=calls)
    pid = interview(orch)["id"]
    state = orch.select_concept(pid, "k1")
    closings = lambda current: [item for item in current["orkestrator"]["pesan"] if item["tindakan"] == "kirim"]
    assert state["status"] == "selesai" and len(closings(state)) == 1 and state["orkestrator"]["terkirim"] is True
    state = orch.select_concept(pid, "k1")
    assert len(closings(state)) == 1
    state = orch.select_concept(pid, "k2")
    assert state["status"] == "selesai" and len(closings(state)) == 2
    assert [role_of(system) for system, _ in calls].count("salinan") == 2
    data = data_of(next(user for system, user in calls if role_of(system) == "pengiriman"))
    assert data["tautan_pdki"] and data["isi_paket"]["berkas_ekspor"] == 18 and len(data["isi_paket"]["mockup"]) == 4


def test_kegagalan_penulisan_panduan_menghentikan_modul_lalu_dapat_diulang(settings):
    broken = {"ya": True}
    orch = make(settings, overriding(salinan=lambda user: "bukan json" if broken["ya"] else COPY_REPLY))
    pid = interview(orch)["id"]
    state = orch.select_concept(pid, "k1")
    assert state["status"] == "perlu_tindakan" and state["kesalahan"]["agent"] == "Modul Guideline" and state["salinan"] is None
    assert state["langkah"]["export"]["status"] == "selesai" and state["langkah"]["mockup"]["status"] == "selesai"
    broken["ya"] = False
    state = orch.retry(pid)
    assert state["status"] == "selesai" and state["salinan"]["bio_media_sosial"] == COPY_REPLY["bio_media_sosial"]
    assert trail(orch, pid).count(("export_modul", "mulai")) == 1


def test_teks_panduan_ditulis_bersamaan_dengan_export_dan_mockup(settings):
    copy_started, mockup_done = threading.Event(), threading.Event()

    def write(user):
        copy_started.set()
        # Bila penulisan baru dimulai setelah Mockup selesai, penantian ini habis dan paket tidak selesai.
        # Batasnya longgar karena Export dan Mockup bersama dapat memakan lebih dari 10 detik pada mesin yang lambat.
        assert mockup_done.wait(30)
        return COPY_REPLY

    orch = make(settings, overriding(salinan=write))
    pid = interview(orch)["id"]
    original = orch.mockups.run

    def mockup(state, ctx):
        assert copy_started.wait(30)
        result = original(state, ctx)
        mockup_done.set()
        return result

    orch.mockups.run = mockup
    state = orch.select_concept(pid, "k1")
    assert state["status"] == "selesai" and state["salinan"]["cerita_merek"] == COPY_REPLY["cerita_merek"]
    events = trail(orch, pid)
    assert events.index(("guideline_modul", "mulai")) < events.index(("strategist_agent", "salinan_dibuat")) < events.index(("guideline_modul", "selesai"))


def test_kegagalan_mockup_saat_teks_panduan_ditulis_dapat_diulang_tanpa_mengulang_export(settings):
    calls = []
    orch = make(settings, calls=calls)
    pid = interview(orch)["id"]
    original, broken = orch.mockups.run, {"ya": True}

    def flaky(state, ctx):
        if broken["ya"]:
            raise AgentError("Mockup gagal dibuat.", 500)
        return original(state, ctx)

    orch.mockups.run = flaky
    state = orch.select_concept(pid, "k1")
    assert state["status"] == "perlu_tindakan" and state["kesalahan"]["agent"] == "Modul Mockup" and state["salinan"] is None
    assert state["langkah"]["export"]["status"] == "selesai" and state["langkah"]["guideline"]["status"] == "menunggu"
    broken["ya"] = False
    state = orch.retry(pid)
    assert state["status"] == "selesai" and state["salinan"]["cerita_merek"] == COPY_REPLY["cerita_merek"]
    assert trail(orch, pid).count(("export_modul", "mulai")) == 1 and trail(orch, pid).count(("strategist_agent", "salinan_dibuat")) == 1
    assert [role_of(system) for system, _ in calls].count("pengiriman") == 1


def test_kegagalan_pesan_penutup_tidak_menghentikan_pengiriman_paket(settings):
    orch = make(settings, overriding(pengiriman="bukan json"))
    pid = interview(orch)["id"]
    state = orch.select_concept(pid, "k1")
    assert state["status"] == "selesai" and state["orkestrator"]["terkirim"] is False
    assert not [item for item in state["orkestrator"]["pesan"] if item["tindakan"] == "kirim"]
    assert ("orchestrator", "pesan_akhir") not in trail(orch, pid) and trail(orch, pid)[-1] == ("orchestrator", "proyek_selesai")


# ---------- catatan, tampilan, dan mode mock ----------
def test_jumlah_pesan_orchestrator_dibatasi(settings):
    orch = make(settings)
    state = orch.create()
    for number in range(MAX_MESSAGES + 25):
        orch._say(state, "klien", f"pesan {number}")
    messages = state["orkestrator"]["pesan"]
    assert len(messages) == MAX_MESSAGES and messages[-1]["isi"] == f"pesan {MAX_MESSAGES + 24}"


def test_view_memuat_data_berikutnya_dan_catatan_orchestrator(settings):
    orch = make(settings)
    state = orch.create()
    assert state["orkestrator"] == new_orchestration()
    state = orch.chat(state["id"], "Kopi Senja")
    view = orch.view(state)
    assert view["wawancara"]["berikutnya"] == "bidang" and "jawaban" not in view["wawancara"]
    assert view["orkestrator"]["pesan"] == []


def test_proyek_lama_tanpa_catatan_orchestrator_tetap_berfungsi(settings):
    orch = make(settings)
    pid = interview(orch)["id"]
    stored = orch.db.load(pid)
    del stored["orkestrator"], stored["salinan"]
    orch.db.save(stored)
    state = orch.select_concept(pid, "k1")
    assert state["status"] == "selesai" and state["orkestrator"]["terkirim"] is True and state["salinan"]["cerita_merek"]


def test_mode_mock_tidak_memakai_orchestrator_berbasis_model(settings):
    orch = Orchestrator(settings)
    state = interview(orch)
    assert state["orkestrator"] == new_orchestration() and state["status"] == "memilih_konsep"
    assert {event for _, event in trail(orch, state["id"])} == {"proyek_dibuat", "profil_selesai", "mulai", "selesai"}
    state = orch.select_concept(state["id"], "k1")
    assert state["salinan"] is None and state["orkestrator"]["pesan"] == []


# ---------- API ----------
def test_api_pesan_bebas_ke_orchestrator(settings):
    orch = make(settings)
    pid = interview(orch)["id"]
    with TestClient(create_app(orch.settings, orch)) as http:
        done = http.post(f"/api/proyek/{pid}/arahan", json={"pesan": "pilih k2"})
        assert done.status_code == 200 and done.json()["konsep_terpilih"] == "k2" and done.json()["unduhan"] is True
        assert done.json()["orkestrator"]["pesan"][-1]["tindakan"] == "kirim"
        assert http.post(f"/api/proyek/{pid}/arahan", json={"pesan": "a"}).status_code == 422
        assert http.post(f"/api/proyek/{pid}/arahan", json={"pesan": "halo", "lain": 1}).status_code == 422
        assert http.post(f"/api/proyek/{pid}/arahan", json={"pesan": "x" * 301}).status_code == 422
        assert http.post("/api/proyek/" + "0" * 32 + "/arahan", json={"pesan": "halo"}).status_code == 404


def test_api_pesan_bebas_pada_mode_mock_dan_saat_model_gagal(settings):
    mock = Orchestrator(settings)
    pid = mock.create()["id"]
    with TestClient(create_app(settings, mock)) as http:
        refused = http.post(f"/api/proyek/{pid}/arahan", json={"pesan": "halo"})
        assert refused.status_code == 409 and "model bahasa" in refused.json()["pesan"]
    orch = make(settings, overriding(arahan="bukan json"))
    ready = interview(orch)["id"]
    with TestClient(create_app(orch.settings, orch)) as http:
        failed = http.post(f"/api/proyek/{ready}/arahan", json={"pesan": "pilih k1"})
        assert failed.status_code == 502 and "Model bahasa tidak tersedia" in failed.json()["pesan"]
        assert http.get(f"/api/proyek/{ready}").json()["status"] == "memilih_konsep"


def test_api_wawancara_dengan_model_membawa_data_berikutnya(settings):
    orch = make(settings)
    with TestClient(create_app(orch.settings, orch)) as http:
        pid = http.post("/api/proyek").json()["id"]
        state = http.post(f"/api/proyek/{pid}/chat", json={"pesan": "Kopi Senja"}).json()
        assert state["wawancara"]["berikutnya"] == "bidang" and state["wawancara"]["indeks"] == 1
        assert state["wawancara"]["riwayat"][-1]["peran"] == "agen" and "jawaban" not in state["wawancara"]
