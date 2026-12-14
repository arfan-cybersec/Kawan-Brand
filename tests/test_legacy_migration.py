"""Migrasi proyek format lama (13 agent, tanpa `versi`) ke format 4 agent + 3 modul saat Orchestrator menyala."""
import copy
import io
import json
import sqlite3
import zipfile

import pytest
from fastapi.testclient import TestClient

from app.agents.orchestrator import Orchestrator, STEPS
from app.core.database import AssetStore, Database, new_id
from app.main import create_app
from app.models import AgentError
from app.modules.guideline import PDKI_URL
from tests.helpers import ANSWERS, interview, trail, plain

KEYS = [key for key, *_ in STEPS]
PROFILE_KEYS = {"nama_usaha", "bidang", "produk", "target_pasar", "gaya", "warna_dihindari"}
# Penomoran dan kunci langkah format lama; kunci tanpa pasangan di format baru dibuang saat migrasi.
LEGACY_STEPS = [
    ("orchestrator", 0, "Orchestrator Agent"), ("interview", 1, "Interview Agent"), ("naming", 3, "Naming Agent"),
    ("strategist", 2, "Brand Strategist Agent"), ("creative_director", 4, "Creative Director Agent"),
    ("logo_designer", 5, "Logo Designer Agent"), ("revision", 6, "Revision Agent"),
    ("quality_control", 12, "Quality Control Agent"), ("color_typography", 7, "Color & Typography Agent"),
    ("export", 8, "Vectorizer & Export Agent"), ("mockup", 9, "Mockup Agent"),
    ("guideline", 10, "Brand Guideline Agent"), ("trademark", 11, "Trademark Checker Agent"),
]
LEGACY_EVENTS = [
    ("orchestrator", "proyek_dibuat", {}), ("interview_agent", "profil_selesai", {}),
    ("naming_agent", "selesai", {"detik": 0.0}), ("orchestrator", "nama_dipilih", {"nama": "Kopi Senja"}),
    ("strategist_agent", "selesai", {"detik": 0.0}), ("creative_director_agent", "selesai", {"detik": 0.01}),
    ("logo_designer_agent", "selesai", {"detik": 1.38}), ("revision_agent", "revisi_selesai", {"putaran": 1}),
    ("orchestrator", "konsep_dipilih", {"konsep": "k1"}), ("logo_designer_agent", "selesai", {"detik": 1.14}),
    ("quality_control_agent", "selesai", {"detik": 0.05}), ("orchestrator", "qc_dilanjutkan_pengguna", {}),
    ("color_typography_agent", "selesai", {"detik": 0.0}), ("vectorizer_export_agent", "selesai", {"detik": 5.88}),
    ("mockup_agent", "selesai", {"detik": 3.88}), ("brand_guideline_agent", "selesai", {"detik": 3.92}),
    ("trademark_checker_agent", "selesai", {"detik": 0.02}), ("orchestrator", "proyek_selesai", {}),
]
MIGRATED_EVENTS = [
    ("orchestrator", "proyek_dibuat"), ("interview_agent", "profil_selesai"),
    ("strategist_agent", "selesai"), ("strategist_agent", "selesai"),
    ("logo_designer_agent", "selesai"), ("logo_designer_agent", "revisi_selesai"),
    ("orchestrator", "konsep_dipilih"), ("logo_designer_agent", "selesai"), ("logo_designer_agent", "selesai"),
    ("orchestrator", "qc_dilanjutkan_pengguna"), ("strategist_agent", "selesai"),
    ("export_modul", "selesai"), ("mockup_modul", "selesai"), ("guideline_modul", "selesai"),
    ("orchestrator", "proyek_selesai"),
]


def legacy_steps(**statuses):
    """Tiga belas langkah format lama: tanpa 'jenis' dan dengan penomoran lama."""
    return {key: {"no": number, "nama": title, "status": statuses.get(key, "menunggu"),
                  "pesan": f"Pesan lama {key}." if key in statuses else ""} for key, number, title in LEGACY_STEPS}


def legacy_profile(**changes):
    return {"nama_usaha": "Kopi Senja", "butuh_nama": False, "bidang": "kedai kopi", "produk": "kopi susu",
            "target_pasar": "mahasiswa", "kompetitor": ["Kopi Kenangan"], "gaya": ["minimalis"], "warna_dihindari": ["merah"],
            **changes}


def legacy_state(status, steps, profile, **changes):
    state = {
        "id": new_id(), "dibuat": "2026-01-01T00:00:00+00:00", "status": status, "kesalahan": None,
        "mode": {"model_bahasa": "mock", "model_gambar": "mock"}, "langkah": steps,
        "wawancara": {"indeks": 7, "jawaban": {"nama_usaha": None, "kompetitor": []}, "selesai": True,
                      "riwayat": [{"peran": "agen", "teks": "Halo! Jika belum punya, ketik \"belum punya\"."}]},
        "profil": profile, "nama": {"usulan": [], "dipilih": None},
        "strategi": None, "arah": None, "konsep": None, "konsep_terpilih": None,
        "revisi": {"terpakai": 0, "batas": 3, "riwayat": []}, "varian": None, "qc": None, "qc_diabaikan": False,
        "warna": None, "ekspor": None, "mockup": None, "panduan": None, "merek": None, "panggilan_gambar": 0,
    }
    state.update(changes)
    return state


def legacy_in_progress(status="qc_gagal", **changes):
    """Proyek lama yang bernama tetapi belum selesai, lengkap dengan hasil hilir format lama."""
    steps = legacy_steps(orchestrator="siaga", interview="selesai", naming="dilewati", strategist="selesai",
                         creative_director="selesai", logo_designer="selesai", quality_control="gagal")
    return legacy_state(
        status, steps, legacy_profile(), strategi={"positioning": "Strategi lama."}, arah=[{"id": "minimalis"}],
        konsep=[{"id": "k1"}], konsep_terpilih="k1", varian={"ikon": {"png": "varian/k1_ikon.png"}, "teks": {"png": "varian/k1_teks.png"}},
        qc={"status": "gagal", "pemeriksaan": []}, qc_diabaikan=True, warna={"palet": []}, ekspor={"berkas": []},
        mockup=[{"path": "mockup/kemasan.png"}], panduan={"path": "panduan/panduan_brand.pdf"}, merek={"tingkat": "rendah"},
        revisi={"terpakai": 2, "batas": 3, "riwayat": [{"putaran": 1}, {"putaran": 2}]}, panggilan_gambar=5, **changes)


def legacy_finished(modern):
    """Mengubah proyek selesai format baru menjadi bentuk format lama: nama dari Naming Agent, merek, dan 13 langkah."""
    legacy = copy.deepcopy(modern)
    del legacy["versi"]
    answered = {key: value for key, value in modern["profil"].items() if key != "nama_usaha"}
    legacy["profil"] = {"nama_usaha": None, "butuh_nama": True, "kompetitor": [], **answered}
    legacy["nama"] = {"usulan": [{"nama": "Kopi Senja", "alasan": "Alasan lama."}], "dipilih": "Kopi Senja"}
    legacy["merek"] = {"tingkat": "rendah", "kelas_nice": [30, 43], "kecocokan": [], "cakupan": {"resmi": False}}
    legacy["langkah"] = legacy_steps(**{key: "selesai" for key, *_ in LEGACY_STEPS if key != "revision"})
    legacy["varian"]["teks"] = {"png": "varian/k1_teks.png", "svg": "varian/k1_teks.svg"}
    return legacy


def seed(settings, *states, events=LEGACY_EVENTS):
    """Menulis proyek lama langsung ke basis data, seolah dibuat oleh versi aplikasi sebelumnya."""
    db = Database(settings.database_path)
    for state in states:
        db.create(state)
        for agent, event, detail in events:
            db.event(state["id"], agent, event, detail)
    return db


def backup_path(settings):
    return settings.database_path.with_name("studio.sqlite3.format-lama.bak")


def read_backup(settings):
    connection = sqlite3.connect(backup_path(settings))
    try:
        states = {row[0]: json.loads(row[1]) for row in connection.execute("SELECT id, state FROM projects")}
        events = [(row[0], row[1]) for row in connection.execute("SELECT agent, event FROM events ORDER BY id")]
    finally:
        connection.close()
    return states, events


# ---------- Proyek lama yang sudah selesai ----------
def test_migrasi_proyek_lama_selesai_tetap_selesai_dengan_asetnya(salinan_selesai):
    settings, pid = salinan_selesai
    db, store = Database(settings.database_path), AssetStore(settings.projects_dir)
    legacy = legacy_finished(db.load(pid))
    db.save(legacy)
    for path in ("ekspor/logo_teks.svg", "mockup/kemasan.png", "mockup/papan_nama.png", "varian/k1_teks.png"):
        store.save(pid, path, b"aset-lama")

    orch = Orchestrator(settings)
    state = orch.get(pid)
    assert state["versi"] == 2 and state["status"] == "selesai" and state["kesalahan"] is None
    assert list(state["langkah"]) == KEYS and [step["no"] for step in state["langkah"].values()] == list(range(7))
    assert [step["jenis"] for step in state["langkah"].values()] == ["agent"] * 4 + ["modul"] * 3
    assert {step["status"] for step in state["langkah"].values()} == {"selesai"}
    assert state["langkah"]["strategist"]["pesan"] == "Pesan lama strategist."
    assert not {"nama", "merek"} & set(state)
    assert plain(state["profil"]) == {**{key: legacy["profil"][key] for key in PROFILE_KEYS - {"nama_usaha"}}, "nama_usaha": "Kopi Senja"}
    for field in ("strategi", "arah", "warna", "konsep", "konsep_terpilih", "varian", "qc", "qc_diabaikan", "ekspor", "mockup",
                  "panduan", "revisi", "panggilan_gambar"):
        assert state[field] == legacy[field], field
    assert orch.view(state)["unduhan"] is True and orch.view(state)["kuota"]["revisi"] == {"terpakai": 0, "batas": 3}
    # Aset lama tetap ada dan paket masih dapat diunduh.
    assert all(orch.assets.exists(pid, path) for path in ("konsep/k1_v1.png", "ekspor/logo_penuh.svg", "ekspor/logo_teks.svg",
                                                         "mockup/kemasan.png", "mockup/papan_nama.png"))
    archive = zipfile.ZipFile(io.BytesIO(orch.package(pid)))
    summary = json.loads(archive.read("ringkasan_brand.json"))
    assert summary["nama"] == "Kopi Senja" and summary["cek_merek"] == {"tautan": PDKI_URL}
    assert {"ekspor/logo_teks.svg", "mockup/kemasan.png", "brand_guideline/brand_guideline.pdf"} <= set(archive.namelist())
    # Proyek tetap dapat direvisi; aset format lama ikut dibersihkan dari folder hilir.
    revised = orch.revise(pid, "k1", "lebih modern")
    assert revised["status"] == "memilih_konsep" and revised["revisi"]["terpakai"] == 1
    assert not any(orch.assets.exists(pid, path) for path in ("ekspor/logo_teks.svg", "mockup/kemasan.png", "varian/k1_teks.png"))


def test_migrasi_membuat_cadangan_sebelum_mengubah_data(settings):
    finished = legacy_state("selesai", legacy_steps(orchestrator="selesai", interview="selesai"), legacy_profile(),
                            warna={"palet": [], "tipografi": []})
    unnamed = legacy_state("memilih_nama", legacy_steps(interview="selesai"), legacy_profile(nama_usaha=None, butuh_nama=True))
    seed(settings, finished, unnamed)
    assert not backup_path(settings).exists()
    Orchestrator(settings)
    assert backup_path(settings).is_file()
    states, events = read_backup(settings)
    assert set(states) == {finished["id"], unnamed["id"]}
    for original in (finished, unnamed):
        saved = states[original["id"]]
        assert "versi" not in saved and saved == original and len(saved["langkah"]) == 13
        assert {"nama", "merek"} <= set(saved) and "kompetitor" in saved["profil"]
    # Cadangan diambil sebelum peristiwa ditulis ulang.
    assert ("naming_agent", "selesai") in events and ("trademark_checker_agent", "selesai") in events
    assert ("orchestrator", "nama_dipilih") in events


def test_migrasi_menulis_ulang_peristiwa_dan_membuang_yang_usang(settings):
    state = legacy_in_progress()
    seed(settings, state)
    orch = Orchestrator(settings)
    assert trail(orch, state["id"]) == MIGRATED_EVENTS
    agents = {agent for agent, _ in trail(orch, state["id"])}
    assert not agents & {"naming_agent", "trademark_checker_agent", "creative_director_agent", "color_typography_agent",
                         "quality_control_agent", "revision_agent", "vectorizer_export_agent", "mockup_agent",
                         "brand_guideline_agent"}
    assert all(event != "nama_dipilih" for _, event in trail(orch, state["id"]))
    details = [e["rincian"] for e in orch.db.events(state["id"])]
    assert {"detik": 1.38} in details and {"putaran": 1} in details


# ---------- Proyek lama yang belum selesai ----------
@pytest.mark.parametrize("status", ["memilih_konsep", "qc_gagal", "memproses", "perlu_tindakan"])
def test_migrasi_proyek_lama_bernama_belum_selesai_menjadi_perlu_tindakan(settings, status):
    state = legacy_in_progress(status)
    store = AssetStore(settings.projects_dir)
    seed(settings, state)
    stale = ("konsep/k1_v1.png", "varian/k1_ikon.png", "ekspor/logo_penuh.svg", "mockup/kemasan.png", "panduan/panduan_brand.pdf")
    for path in stale:
        store.save(state["id"], path, b"aset-lama")

    orch = Orchestrator(settings)
    migrated = orch.get(state["id"])
    assert migrated["versi"] == 2 and migrated["status"] == "perlu_tindakan"
    assert migrated["kesalahan"]["agent"] == "Orchestrator Agent" and "format baru" in migrated["kesalahan"]["pesan"]
    assert plain(migrated["profil"]) == {"nama_usaha": "Kopi Senja", "bidang": "kedai kopi", "produk": "kopi susu",
                                  "target_pasar": "mahasiswa", "gaya": ["minimalis"], "warna_dihindari": ["merah"]}
    assert not {"nama", "merek"} & set(migrated)
    for field in ("strategi", "arah", "warna", "konsep", "konsep_terpilih", "varian", "qc", "ekspor", "mockup", "panduan"):
        assert migrated[field] is None, field
    assert migrated["qc_diabaikan"] is False and migrated["revisi"] == {"terpakai": 0, "batas": 3, "riwayat": []}
    assert migrated["panggilan_gambar"] == 5
    steps = migrated["langkah"]
    assert list(steps) == KEYS and steps["orchestrator"]["status"] == "siaga"
    assert steps["interview"]["status"] == "selesai" and steps["interview"]["pesan"] == "Profil brand lengkap."
    assert all(steps[key]["status"] == "menunggu" and steps[key]["pesan"] == ""
               for key in ("strategist", "logo_designer", "export", "mockup", "guideline"))
    assert not any(orch.assets.exists(state["id"], path) for path in stale)
    # Bukan proses terputus: tidak ada peristiwa "Terputus" yang ditambahkan.
    assert not any(e["rincian"] == {"jenis": "Terputus"} for e in orch.db.events(state["id"]))


def test_migrasi_proyek_lama_dapat_dilanjutkan_hingga_memilih_konsep(settings):
    state = legacy_in_progress()
    seed(settings, state)
    orch = Orchestrator(settings)
    migrated = orch.retry(state["id"])
    assert migrated["status"] == "memilih_konsep" and migrated["kesalahan"] is None and len(migrated["konsep"]) == 4
    assert migrated["strategi"] and migrated["warna"]["palet"] and migrated["profil"]["nama_usaha"] == "Kopi Senja"
    assert [migrated["langkah"][key]["status"] for key in ("strategist", "logo_designer")] == ["selesai", "menunggu"]
    assert all(orch.assets.exists(state["id"], c["aset"]["png"]) for c in migrated["konsep"])
    assert trail(orch, state["id"])[-4:] == [("strategist_agent", "mulai"), ("strategist_agent", "selesai"),
                                             ("logo_designer_agent", "mulai"), ("logo_designer_agent", "selesai")]
    with pytest.raises(AgentError) as error:
        orch.retry(state["id"])
    assert error.value.code == 409


@pytest.mark.parametrize("make", [
    lambda: legacy_state("memilih_nama", legacy_steps(orchestrator="siaga", interview="selesai", naming="berjalan"),
                         legacy_profile(nama_usaha=None, butuh_nama=True),
                         nama={"usulan": [{"nama": "Laras Kopi", "alasan": "x"}], "dipilih": None}),
    lambda: legacy_state("wawancara", legacy_steps(orchestrator="siaga", interview="berjalan"), None,
                         wawancara={"indeks": 3, "jawaban": {"nama_usaha": "Kopi Senja", "bidang": "kopi"}, "selesai": False,
                                    "riwayat": [{"peran": "agen", "teks": "Halo!"}, {"peran": "pengguna", "teks": "Kopi Senja"}]}),
], ids=["memilih_nama", "wawancara_berjalan"])
def test_migrasi_proyek_lama_tanpa_nama_mengulang_wawancara(settings, make):
    state = make()
    seed(settings, state)
    orch = Orchestrator(settings)
    migrated = orch.get(state["id"])
    assert migrated["versi"] == 2 and migrated["status"] == "wawancara" and migrated["profil"] is None
    assert migrated["kesalahan"] is None and not {"nama", "merek"} & set(migrated)
    interview_state = migrated["wawancara"]
    assert interview_state["indeks"] == 0 and interview_state["jawaban"] == {} and interview_state["selesai"] is False
    assert len(interview_state["riwayat"]) == 1 and "nama usaha" in interview_state["riwayat"][0]["teks"].lower()
    steps = migrated["langkah"]
    assert steps["orchestrator"]["status"] == "siaga" and steps["interview"] == {
        "no": 1, "nama": "Interview Agent", "jenis": "agent", "status": "berjalan", "pesan": "Menunggu jawaban Anda."}
    assert {steps[key]["status"] for key in KEYS[2:]} == {"menunggu"}
    # Wawancara baru berjalan seperti proyek baru dan berakhir di pemilihan konsep.
    for answer in ANSWERS:
        migrated = orch.chat(state["id"], answer)
    assert migrated["status"] == "memilih_konsep" and migrated["profil"]["nama_usaha"] == "Kopi Senja"


# ---------- Idempotensi dan proyek format baru ----------
def test_migrasi_tidak_diulang_pada_penyalaan_berikutnya(settings, monkeypatch):
    first_legacy = legacy_in_progress()
    seed(settings, first_legacy)
    first = Orchestrator(settings)
    snapshot = {state["id"]: state for state in first.db.all()}
    trails = {pid: first.db.events(pid) for pid in snapshot}
    backup = backup_path(settings).read_bytes()

    def forbidden(*args, **kwargs):
        raise AssertionError("migrasi tidak boleh diulang untuk proyek format baru")

    monkeypatch.setattr(Orchestrator, "_upgrade", forbidden)
    monkeypatch.setattr(Database, "backup", forbidden)
    second = Orchestrator(settings)
    assert {state["id"]: state for state in second.db.all()} == snapshot
    assert {pid: second.db.events(pid) for pid in snapshot} == trails
    assert backup_path(settings).read_bytes() == backup
    monkeypatch.undo()

    # Proyek lama yang muncul kemudian tetap dimigrasikan, tanpa menimpa cadangan pertama.
    later = legacy_in_progress()
    seed(settings, later)
    third = Orchestrator(settings)
    assert third.get(later["id"])["versi"] == 2 and third.get(later["id"])["status"] == "perlu_tindakan"
    assert backup_path(settings).read_bytes() == backup and later["id"] not in read_backup(settings)[0]


def test_migrasi_tidak_menyentuh_proyek_format_baru(settings):
    first = Orchestrator(settings)
    modern = interview(first)
    modern_trail = first.db.events(modern["id"])
    legacy = legacy_in_progress()
    seed(settings, legacy)
    second = Orchestrator(settings)
    assert second.get(modern["id"]) == modern and second.db.events(modern["id"]) == modern_trail
    assert second.get(legacy["id"])["status"] == "perlu_tindakan"
    backed_up = read_backup(settings)[0]
    assert set(backed_up) == {modern["id"], legacy["id"]} and backed_up[modern["id"]] == modern


def test_tanpa_proyek_lama_tidak_ada_cadangan_dan_proyek_tidak_berubah(settings):
    first = Orchestrator(settings)
    state = interview(first)
    snapshot = first.get(state["id"])
    second = Orchestrator(settings)
    assert not backup_path(settings).exists() and second.get(state["id"]) == snapshot
    assert Orchestrator(settings).db.all() == [snapshot]


def test_server_menyala_memigrasikan_proyek_lama_dan_melayaninya_lewat_api(salinan_selesai):
    settings, finished_id = salinan_selesai
    db = Database(settings.database_path)
    db.save(legacy_finished(db.load(finished_id)))
    unnamed = legacy_state("memilih_nama", legacy_steps(interview="selesai"), legacy_profile(nama_usaha=None, butuh_nama=True))
    named = legacy_in_progress()
    seed(settings, unnamed, named)
    with TestClient(create_app(settings)) as client:
        listing = {item["id"]: item for item in client.get("/api/proyek").json()}
        assert (listing[finished_id]["nama"], listing[finished_id]["status"]) == ("Kopi Senja", "selesai")
        assert (listing[unnamed["id"]]["nama"], listing[unnamed["id"]]["status"]) == ("Proyek baru", "wawancara")
        assert (listing[named["id"]]["nama"], listing[named["id"]]["status"]) == ("Kopi Senja", "perlu_tindakan")
        state = client.get(f"/api/proyek/{finished_id}").json()
        assert state["versi"] == 2 and state["unduhan"] is True and not {"nama", "merek"} & set(state) and "kuota" in state
        assert client.get(f"/api/proyek/{finished_id}/unduh").headers["content-type"] == "application/zip"
        assert client.get(f"/api/proyek/{finished_id}/aset/ekspor/logo_penuh.svg").status_code == 200
        # Tombol "Coba lagi" pada proyek yang diperbarui memanggil /lanjutkan.
        resumed = client.post(f"/api/proyek/{named['id']}/lanjutkan")
        assert resumed.status_code == 200 and resumed.json()["status"] == "memilih_konsep" and resumed.json()["kesalahan"] is None
        assert client.post(f"/api/proyek/{unnamed['id']}/lanjutkan").status_code == 409
        # Proyek lama tanpa nama kembali ke wawancara baru; klien boleh belum punya nama, yang diusulkan setelah data usaha lengkap.
        deferred = client.post(f"/api/proyek/{unnamed['id']}/chat", json={"pesan": "belum punya"})
        assert deferred.status_code == 200 and deferred.json()["wawancara"]["berikutnya"] == "bidang"
