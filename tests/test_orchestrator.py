import inspect
import io
import json
import threading
import zipfile
from dataclasses import replace

import pytest

from app.agents.interview import DEFER_LEAD, TEXT_LIMIT
from app.agents.orchestrator import Orchestrator, STATE_VERSION, STEPS, new_steps
from app.core.config import Settings
from app.core.database import ProjectNotFound
from app.core.llm import ModelError
from app.models import AgentError
from app.modules.guideline import PDKI_URL
from app.render.logo import texts
from tests.helpers import ANSWERS, interview, make_image_context, trail, plain

KEYS = [key for key, *_ in STEPS]
STATE_KEYS = {"versi", "id", "dibuat", "status", "kesalahan", "mode", "langkah", "wawancara", "profil", "strategi", "arah",
              "warna", "konsep", "konsep_terpilih", "revisi", "varian", "qc", "qc_diabaikan", "ekspor", "mockup", "panduan",
              "salinan", "panggilan_gambar", "orkestrator"}
FULL_TRAIL = [
    ("orchestrator", "proyek_dibuat"), ("interview_agent", "profil_selesai"),
    ("strategist_agent", "mulai"), ("strategist_agent", "selesai"),
    ("logo_designer_agent", "mulai"), ("logo_designer_agent", "selesai"),
    ("orchestrator", "konsep_dipilih"),
    ("logo_designer_agent", "mulai"), ("logo_designer_agent", "selesai"),
    ("export_modul", "mulai"), ("export_modul", "selesai"),
    ("mockup_modul", "mulai"), ("mockup_modul", "selesai"),
    ("guideline_modul", "mulai"), ("guideline_modul", "selesai"),
    ("orchestrator", "proyek_selesai"),
]


@pytest.fixture
def orch(settings):
    return Orchestrator(settings)


@pytest.fixture(scope="module")
def finished(cetakan_selesai):
    """Proyek selesai milik cetakan sesi. Hanya untuk pengujian yang membaca."""
    data_dir, project_id = cetakan_selesai
    orch = Orchestrator(Settings(data_dir=data_dir, retry_base_seconds=0))
    return orch, orch.get(project_id)


def failing_checks(orch):
    """Memaksa pemeriksaan logo gagal tanpa mengubah logo, sehingga alur berhenti di gerbang qc_gagal."""
    orch.designer.checker.run = lambda state, ctx, concept, variants: {
        "status": "gagal", "pemeriksaan": [], "waktu": "x", "konsep": concept["id"], "versi": concept["versi"]}


def expected_steps(running):
    position = KEYS.index(running)
    return {key: "siaga" if key == "orchestrator" else "berjalan" if key == running else "selesai" if index < position else "menunggu"
            for index, key in enumerate(KEYS)}


def watch(orch, pid, seen):
    """Memasang pengintai pada setiap agent dan modul yang merekam state tersimpan tepat saat kerjanya dimulai."""
    for owner, method, step in ((orch.strategist, "run", "strategist"), (orch.designer, "design", "logo_designer"),
                                (orch.designer, "finish", "logo_designer"), (orch.exporter, "run", "export"),
                                (orch.mockups, "run", "mockup"), (orch.guideline, "run", "guideline")):
        original = getattr(owner, method)

        def spy(*args, original=original, owner=owner, method=method, step=step):
            stored = orch.get(pid)
            seen.append({"worker": owner.name, "method": method, "step": step, "status": stored["status"],
                         "unduhan": orch.view(stored)["unduhan"],
                         "langkah": {key: item["status"] for key, item in stored["langkah"].items()},
                         "jejak": trail(orch, pid)})
            return original(*args)

        setattr(owner, method, spy)


# ---------- Struktur ----------
def test_tujuh_langkah_empat_agent_dan_tiga_modul():
    assert [(key, number, kind) for number, (key, _, kind) in enumerate(STEPS)] == [
        ("orchestrator", 0, "agent"), ("interview", 1, "agent"), ("strategist", 2, "agent"), ("logo_designer", 3, "agent"),
        ("export", 4, "modul"), ("mockup", 5, "modul"), ("guideline", 6, "modul")]
    assert [title for _, title, _ in STEPS] == ["Orchestrator Agent", "Interview Agent", "Brand Strategist Agent",
                                                "Logo Designer Agent", "Modul Export", "Modul Mockup", "Modul Guideline"]
    assert [kind for *_, kind in STEPS].count("agent") == 4 and [kind for *_, kind in STEPS].count("modul") == 3
    assert STATE_VERSION == 2 and list(new_steps()) == KEYS


def test_agen_lama_sudah_dihapus_dari_orchestrator(orch):
    assert list(inspect.signature(Orchestrator).parameters) == ["settings", "db", "assets", "llm", "images"]
    for attribute in ("interview", "strategist", "designer", "exporter", "mockups", "guideline"):
        assert hasattr(orch, attribute), attribute
    for attribute in ("naming", "trademark", "creative", "colors", "quality", "revision", "choose_name"):
        assert not hasattr(orch, attribute), attribute


def test_proyek_baru_memiliki_tujuh_langkah_dan_versi_dua(orch):
    state = orch.create()
    assert set(state) == STATE_KEYS and state["versi"] == 2 and state["status"] == "wawancara" and state["kesalahan"] is None
    assert state["mode"] == {"model_bahasa": "mock", "model_gambar": "mock"} and state["panggilan_gambar"] == 0
    steps = state["langkah"]
    assert list(steps) == KEYS and [step["no"] for step in steps.values()] == list(range(7))
    assert all(set(step) == {"no", "nama", "jenis", "status", "pesan"} for step in steps.values())
    assert [step["jenis"] for step in steps.values()] == ["agent"] * 4 + ["modul"] * 3
    assert {key: step["status"] for key, step in steps.items()} == {
        "orchestrator": "siaga", "interview": "berjalan", "strategist": "menunggu", "logo_designer": "menunggu",
        "export": "menunggu", "mockup": "menunggu", "guideline": "menunggu"}
    assert steps["orchestrator"]["pesan"] and steps["interview"]["pesan"] == "Menunggu jawaban Anda."
    assert orch.get(state["id"]) == state and trail(orch, state["id"]) == [("orchestrator", "proyek_dibuat")]


def test_kuota_mengikuti_pengaturan_batas(settings):
    orch = Orchestrator(replace(settings, max_revisions=2, max_image_calls=5))
    state = orch.create()
    assert state["revisi"]["batas"] == 2
    assert orch.view(state)["kuota"] == {"revisi": {"terpakai": 0, "batas": 2}, "gambar": {"terpakai": 0, "batas": 5}, "ulang": {"terpakai": 0, "batas": 3}}


# ---------- Wawancara ----------
def test_wawancara_membawa_proyek_ke_pemilihan_konsep(orch):
    state = interview(orch)
    assert state["status"] == "memilih_konsep" and len(state["konsep"]) == 4 and state["konsep_terpilih"] is None
    assert {key: step["status"] for key, step in state["langkah"].items()} == {
        "orchestrator": "siaga", "interview": "selesai", "strategist": "selesai", "logo_designer": "menunggu",
        "export": "menunggu", "mockup": "menunggu", "guideline": "menunggu"}
    assert "memilih" in state["langkah"]["logo_designer"]["pesan"]
    assert state["profil"]["nama_usaha"] == "Kopi Senja" and "Ringkasannya" in state["wawancara"]["riwayat"][-1]["teks"]
    assert state["strategi"] and len(state["arah"]) == 4 and len(state["warna"]["palet"]) == 5
    assert state["varian"] is None and state["qc"] is None and state["ekspor"] is None
    assert all(orch.assets.exists(state["id"], c["aset"]["png"]) for c in state["konsep"])
    assert trail(orch, state["id"]) == FULL_TRAIL[:6]


def test_satu_pesan_lengkap_membawa_proyek_langsung_ke_pemilihan_konsep(orch):
    pid = orch.create()["id"]
    state = orch.chat(pid, "Kopi Senja, kedai kopi, jual kopi susu dan roti bakar untuk mahasiswa")
    assert state["status"] == "memilih_konsep" and len(state["konsep"]) == 4 and state["wawancara"]["indeks"] == 3
    assert plain(state["profil"]) == {"nama_usaha": "Kopi Senja", "bidang": "kedai kopi", "produk": "kopi susu dan roti bakar",
                               "target_pasar": "mahasiswa", "gaya": [], "warna_dihindari": []}
    assert [item["peran"] for item in state["wawancara"]["riwayat"]] == ["agen", "pengguna", "agen"]
    assert trail(orch, pid) == FULL_TRAIL[:6]


def test_tampilan_wawancara_memuat_data_yang_tertangkap_tanpa_jawaban_mentah(orch):
    state = orch.create()
    assert orch.view(state)["wawancara"]["terisi"] == {} and orch.view(state)["wawancara"]["berikutnya"] == "nama_usaha"
    state = orch.chat(state["id"], "Kopi Senja, kedai kopi")
    shown = orch.view(state)["wawancara"]
    assert shown["terisi"] == {"nama_usaha": "Kopi Senja", "bidang": "kedai kopi"} and "jawaban" not in shown
    assert shown["berikutnya"] == "produk" and shown["indeks"] == 2
    state = orch.chat(state["id"], "kopi susu dan roti bakar")
    assert set(orch.view(state)["wawancara"]["terisi"]) == {"nama_usaha", "bidang", "produk", "target_pasar", "gaya", "warna_dihindari",
                                                           "cerita", "pesaing", "kesan_dihindari"}
    assert orch.view(state)["wawancara"]["berikutnya"] is None


def test_nama_usaha_tidak_valid_ditolak_dan_wawancara_tidak_maju(orch):
    state = orch.create()
    pid = state["id"]
    for phrase in ("<script>alert(1)</script>", "Kopi @ Senja", "K"):
        with pytest.raises(AgentError) as error:
            orch.chat(pid, phrase)
        assert error.value.code == 422 and str(error.value).startswith("Nama usaha")
    stored = orch.get(pid)
    assert stored == state and stored["wawancara"]["indeks"] == 0 and stored["langkah"]["interview"]["status"] == "berjalan"
    assert stored["wawancara"]["riwayat"][-1]["teks"].startswith("Halo!") and stored["profil"] is None
    state = orch.chat(pid, "Kopi Senja")
    assert state["wawancara"]["indeks"] == 1 and "bidang apa" in state["wawancara"]["riwayat"][-1]["teks"]


@pytest.mark.parametrize("phrase", ["belum punya", "Belum Ada", "beri saran nama", "tolong carikan nama untuk usaha saya"])
def test_klien_tanpa_nama_menunda_nama_lalu_memilih_dari_usulan(orch, phrase):
    state = orch.create()
    pid = state["id"]
    state = orch.chat(pid, phrase)
    interview = state["wawancara"]
    assert state["status"] == "wawancara" and interview["indeks"] == 0 and interview["cari_nama"] is True
    assert orch.view(state)["wawancara"]["berikutnya"] == "bidang" and interview["riwayat"][-1]["teks"].startswith(DEFER_LEAD)
    for answer in ANSWERS[1:]:
        state = orch.chat(pid, answer)
    interview = state["wawancara"]
    # Data usaha lengkap: nama diusulkan, tetapi wawancara baru selesai setelah klien memilih atau menulis namanya.
    assert state["status"] == "wawancara" and not interview["selesai"] and state["profil"] is None
    assert len(interview["saran_nama"]) == 5 and orch.view(state)["wawancara"]["berikutnya"] == "nama_usaha"
    assert orch.view(state)["wawancara"]["saran_nama"] == interview["saran_nama"] and "jawaban" not in orch.view(state)["wawancara"]
    chosen = interview["saran_nama"][1]
    state = orch.chat(pid, "2")
    assert state["status"] == "memilih_konsep" and state["profil"]["nama_usaha"] == chosen and len(state["konsep"]) == 4
    assert state["wawancara"]["saran_nama"] == []
    squeeze = lambda text: "".join(text.split()).upper()
    assert all(squeeze(chosen) in squeeze("".join(texts(c["spec"]))) for c in state["konsep"])
    assert trail(orch, pid)[:3] == [("orchestrator", "proyek_dibuat"), ("interview_agent", "saran_nama"), ("interview_agent", "profil_selesai")]


def test_jawaban_terpanjang_yang_diizinkan_tetap_sampai_ke_pemilihan_konsep(orch):
    long = ("usaha serbaneka yang melayani banyak pelanggan " * 5)[:TEXT_LIMIT].strip()
    answers = ["Warung Kopi Senja Nusantara Raya Jaya Ok", long, long]
    state = interview(orch, answers)
    assert state["status"] == "memilih_konsep" and state["kesalahan"] is None and len(state["konsep"]) == 4
    assert len(state["strategi"]["positioning"]) <= 500 and state["profil"]["bidang"] == long and state["profil"]["produk"] == long


# ---------- Alur penuh ----------
def test_alur_penuh_hingga_selesai(finished):
    orch, state = finished
    assert state["status"] == "selesai" and state["kesalahan"] is None and state["konsep_terpilih"] == "k1"
    assert {key: step["status"] for key, step in state["langkah"].items()} == {key: "selesai" for key in KEYS}
    for field in ("strategi", "arah", "warna", "konsep", "varian", "qc", "ekspor", "mockup", "panduan"):
        assert state[field], field
    assert not {"nama", "merek"} & set(state) and set(state) == STATE_KEYS
    assert list(state["varian"]) == ["ikon", "bw_hitam", "bw_putih"] and state["qc"]["status"] == "lulus"
    assert [m["path"] for m in state["mockup"]] == [f"mockup/{key}.png" for key in ("kaos", "cup", "instagram", "kartu_nama")]
    assert state["panduan"]["halaman"] == 9 and state["panduan"]["pdki_url"] == PDKI_URL
    steps = state["langkah"]
    assert "3 tagline" in steps["strategist"]["pesan"] and "4 arah" in steps["strategist"]["pesan"]
    assert "lulus" in steps["logo_designer"]["pesan"] and "18 berkas" in steps["export"]["pesan"]
    assert "4 mockup" in steps["mockup"]["pesan"] and "Brand Guideline" in steps["guideline"]["pesan"]
    assert "siap" in steps["orchestrator"]["pesan"]


def test_setiap_agent_dan_modul_mencatat_mulai_sebelum_selesai(finished):
    orch, state = finished
    events = orch.db.events(state["id"])
    cycles = {"strategist_agent": 1, "logo_designer_agent": 2, "export_modul": 1, "mockup_modul": 1, "guideline_modul": 1}
    for worker, count in cycles.items():
        marks = [e["peristiwa"] for e in events if e["agent"] == worker and e["peristiwa"] in {"mulai", "selesai"}]
        assert marks == ["mulai", "selesai"] * count, worker
    assert {e["agent"] for e in events if e["peristiwa"] == "mulai"} == set(cycles)
    assert all(isinstance(e["rincian"]["detik"], float) and e["rincian"]["detik"] >= 0 for e in events if e["peristiwa"] == "selesai")
    assert {e["agent"] for e in events} == set(cycles) | {"orchestrator", "interview_agent"}


def test_urutan_peristiwa_dan_keputusan_pengguna_dicatat_orchestrator(finished):
    orch, state = finished
    events = orch.db.events(state["id"])
    assert trail(orch, state["id"]) == FULL_TRAIL
    assert next(e for e in events if e["peristiwa"] == "konsep_dipilih")["rincian"] == {"konsep": "k1"}


def test_kemajuan_tersimpan_selama_setiap_langkah_bekerja(orch):
    pid = orch.create()["id"]
    seen = []
    watch(orch, pid, seen)
    for answer in ANSWERS:
        orch.chat(pid, answer)
    assert orch.select_concept(pid, "k1")["status"] == "selesai"
    assert [(s["step"], s["method"]) for s in seen] == [
        ("strategist", "run"), ("logo_designer", "design"), ("logo_designer", "finish"),
        ("export", "run"), ("mockup", "run"), ("guideline", "run")]
    for live in seen:
        assert live["status"] == "memproses" and live["unduhan"] is False and live["langkah"] == expected_steps(live["step"]), live
        assert live["jejak"][-1] == (live["worker"], "mulai")
    assert next(s for s in seen if s["step"] == "mockup")["jejak"].count(("mockup_modul", "selesai")) == 0
    # Memilih konsep lain pada proyek yang sudah selesai: status tidak boleh tetap "selesai" selama proses ulang.
    seen.clear()
    assert orch.select_concept(pid, "k2")["status"] == "selesai"
    assert [(s["step"], s["method"]) for s in seen] == [
        ("logo_designer", "finish"), ("export", "run"), ("mockup", "run"), ("guideline", "run")]
    for live in seen:
        assert live["status"] == "memproses" and live["unduhan"] is False and live["langkah"] == expected_steps(live["step"]), live
        assert live["jejak"][-1] == (live["worker"], "mulai")
    assert next(s for s in seen if s["step"] == "mockup")["jejak"].count(("mockup_modul", "selesai")) == 1


def test_paket_zip(finished):
    orch, state = finished
    archive = zipfile.ZipFile(io.BytesIO(orch.package(state["id"])))
    names = set(archive.namelist())
    assert {"README.txt", "ringkasan_brand.json", "konsep/logo_terpilih.png", "brand_guideline/brand_guideline.pdf", "ekspor/logo_penuh.svg",
            "ekspor/favicon.ico", "mockup/kaos.png", "mockup/cup.png", "mockup/instagram.png", "mockup/kartu_nama.png"} <= names
    assert len([n for n in names if n.startswith("ekspor/")]) == 18 and len([n for n in names if n.startswith("mockup/")]) == 4
    assert not any(part in name for name in names for part in ("teks", "kemasan", "papan_nama"))
    assert all(not name.startswith("/") and ".." not in name for name in names)
    summary = json.loads(archive.read("ringkasan_brand.json"))
    assert set(summary) == {"nama", "profil", "strategi", "palet", "tipografi", "pemeriksaan_logo", "cek_merek", "dibuat"}
    assert summary["nama"] == "Kopi Senja" and summary["cek_merek"] == {"tautan": PDKI_URL} and "pemeriksaan_merek" not in summary
    assert len(summary["palet"]) == 5 and len(summary["tipografi"]) == 2 and summary["pemeriksaan_logo"]["status"] == "lulus"
    readme = archive.read("README.txt").decode()
    assert PDKI_URL in readme and "TIDAK mencari merek terdaftar" in readme


def test_view_menyembunyikan_spesifikasi_dan_jawaban_serta_memuat_kuota(finished):
    orch, state = finished
    stored = orch.get(state["id"])
    view = orch.view(stored)
    assert all("spec" not in concept for concept in view["konsep"]) and "jawaban" not in view["wawancara"]
    assert view["unduhan"] is True
    assert view["kuota"] == {"revisi": {"terpakai": 0, "batas": 3}, "gambar": {"terpakai": 0, "batas": 12}, "ulang": {"terpakai": 0, "batas": 3}}
    # view bekerja pada salinan: data yang tersimpan tidak boleh ikut berubah.
    assert all("spec" in concept for concept in stored["konsep"]) and "jawaban" in stored["wawancara"]
    assert not {"unduhan", "kuota"} & set(stored)


# ---------- Revisi ----------
def test_revisi_maksimal_tiga_putaran(orch):
    pid = interview(orch)["id"]
    state = orch.revise(pid, "k1", "lebih modern")
    concept = next(c for c in state["konsep"] if c["id"] == "k1")
    assert concept["versi"] == 2 and state["revisi"]["terpakai"] == 1 and state["status"] == "memilih_konsep"
    assert orch.view(state)["kuota"]["revisi"] == {"terpakai": 1, "batas": 3}
    with pytest.raises(AgentError):
        orch.revise(pid, "k1", "asdfgh")
    assert orch.get(pid)["revisi"]["terpakai"] == 1
    orch.revise(pid, "k2", "warna lebih hangat")
    state = orch.revise(pid, "k1", "ganti simbol jadi daun")
    assert state["revisi"]["terpakai"] == 3 and next(c for c in state["konsep"] if c["id"] == "k1")["versi"] == 3
    assert [item["konsep"] for item in state["revisi"]["riwayat"]] == ["k1", "k2", "k1"]
    with pytest.raises(AgentError) as error:
        orch.revise(pid, "k3", "lebih sederhana")
    assert error.value.code == 409 and orch.get(pid)["revisi"]["terpakai"] == 3


def test_revisi_mencatat_mulai_dan_revisi_selesai_serta_menyimpan_kemajuan(orch):
    pid = interview(orch)["id"]
    seen = []
    original = orch.designer.regenerate

    def spy(state, ctx, concept, plan):
        stored = orch.get(pid)
        seen.append((stored["status"], stored["langkah"]["logo_designer"], stored["langkah"]["orchestrator"]["status"]))
        return original(state, ctx, concept, plan)

    orch.designer.regenerate = spy
    state = orch.revise(pid, "k2", "warna lebih hangat")
    assert [(s, step["status"], o) for s, step, o in seen] == [("memproses", "berjalan", "siaga")]
    step = state["langkah"]["logo_designer"]
    assert step["status"] == "menunggu" and "Revisi 1 dari 3" in step["pesan"]
    events = [(e["agent"], e["peristiwa"], e["rincian"]) for e in orch.db.events(pid)]
    assert events[-2:] == [("logo_designer_agent", "mulai", {"tahap": "revisi"}), ("logo_designer_agent", "revisi_selesai", {"putaran": 1})]


def test_revisi_warna_diteruskan_ke_warna_akhir(orch):
    state = interview(orch)
    pid = state["id"]
    strategy_colors = {item["peran"]: item["hex"] for item in state["warna"]["palet"]}
    state = orch.revise(pid, "k1", "warna lebih hangat")
    concept = next(c for c in state["konsep"] if c["id"] == "k1")
    assert concept["palet"]["primary"] != strategy_colors["primary"]
    assert {item["peran"]: item["hex"] for item in state["warna"]["palet"]} == strategy_colors
    failing_checks(orch)
    state = orch.select_concept(pid, "k1")
    # Warna akhir dihitung ulang oleh Logo Designer dari konsep hasil revisi, bukan dari palet strategi awal.
    assert state["status"] == "qc_gagal" and state["qc"]["versi"] == 2
    assert {item["peran"]: item["hex"] for item in state["warna"]["palet"]} == concept["palet"]
    assert state["warna"]["palet"][0]["hex"] != strategy_colors["primary"]


@pytest.mark.parametrize("error", [ModelError("Model gambar tidak tersedia (HTTP 500)."), RuntimeError("rahasia: C:\\kunci\\api.txt")])
def test_revisi_gagal_mencatat_peristiwa_dan_tidak_mengubah_proyek(orch, error):
    pid = interview(orch)["id"]
    before = orch.get(pid)

    def broken(*args):
        raise error

    orch.designer.regenerate = broken
    with pytest.raises(type(error)):
        orch.revise(pid, "k1", "lebih modern")
    assert orch.get(pid) == before and before["revisi"]["terpakai"] == 0 and before["status"] == "memilih_konsep"
    events = [(e["agent"], e["peristiwa"], e["rincian"]) for e in orch.db.events(pid)]
    assert events[-2:] == [("logo_designer_agent", "mulai", {"tahap": "revisi"}),
                           ("logo_designer_agent", "gagal", {"jenis": type(error).__name__, "tahap": "revisi"})]
    assert "kunci" not in json.dumps(events)
    del orch.designer.regenerate
    assert orch.revise(pid, "k1", "lebih modern")["revisi"]["terpakai"] == 1


def test_revisi_gagal_karena_batas_gambar_mode_gambar_nyata(settings, database, assets):
    prompts = []
    context = make_image_context(settings, database, assets, prompts, max_calls=4)
    orch = Orchestrator(context.settings, database, assets, context.llm, context.images)
    pid = interview(orch)["id"]
    before = orch.get(pid)
    assert before["panggilan_gambar"] == 4 and len(prompts) == 4
    with pytest.raises(AgentError) as error:
        orch.revise(pid, "k1", "lebih modern")
    assert error.value.code == 429
    assert orch.get(pid) == before and len(prompts) == 4 and before["revisi"]["terpakai"] == 0
    events = [(e["agent"], e["peristiwa"], e["rincian"]) for e in orch.db.events(pid)]
    assert events[-2:] == [("logo_designer_agent", "mulai", {"tahap": "revisi"}),
                           ("logo_designer_agent", "gagal", {"jenis": "AgentError", "tahap": "revisi"})]
    assert orch.view(orch.get(pid))["kuota"]["gambar"] == {"terpakai": 4, "batas": 4}


def test_revisi_setelah_selesai_menghapus_aset_usang_lalu_dapat_diselesaikan_ulang(salinan_selesai):
    settings, pid = salinan_selesai
    orch = Orchestrator(settings)
    assert orch.get(pid)["status"] == "selesai" and orch.assets.exists(pid, "ekspor/logo_penuh.svg")
    during, original = [], orch.designer.regenerate

    def spy(state, ctx, concept, plan):
        stored = orch.get(pid)
        during.append((stored["status"], stored["langkah"]["orchestrator"]["status"]))
        return original(state, ctx, concept, plan)

    orch.designer.regenerate = spy
    state = orch.revise(pid, "k1", "warna lebih hangat dan ikon lebih besar")
    assert during == [("memproses", "siaga")]
    assert state["status"] == "memilih_konsep" and state["konsep_terpilih"] is None and state["kesalahan"] is None
    for field in ("varian", "qc", "ekspor", "mockup", "panduan"):
        assert state[field] is None, field
    for path in ("varian/k1_ikon.png", "ekspor/logo_penuh.svg", "mockup/kaos.png", "panduan/brand_guideline.pdf"):
        assert not orch.assets.exists(pid, path), path
    assert orch.assets.exists(pid, "konsep/k1_v1.png") and orch.assets.exists(pid, "konsep/k1_v2.png")
    assert {key: step["status"] for key, step in state["langkah"].items()} == {
        "orchestrator": "siaga", "interview": "selesai", "strategist": "selesai", "logo_designer": "menunggu",
        "export": "menunggu", "mockup": "menunggu", "guideline": "menunggu"}
    assert orch.view(state)["unduhan"] is False
    with pytest.raises(AgentError):
        orch.package(pid)
    state = orch.select_concept(pid, "k1")
    assert state["status"] == "selesai" and state["langkah"]["orchestrator"]["status"] == "selesai"
    revised = next(c for c in state["konsep"] if c["id"] == "k1")
    assert revised["versi"] == 2 and {item["peran"]: item["hex"] for item in state["warna"]["palet"]} == revised["palet"]
    archive = zipfile.ZipFile(io.BytesIO(orch.package(pid)))
    assert archive.read("konsep/logo_terpilih.png") == orch.assets.read(pid, "konsep/k1_v2.png")


# ---------- Pilih konsep dan gerbang pemeriksaan logo ----------
def test_pilih_konsep_baru_membersihkan_hasil_hilir_dan_menghitung_ulang_warna(orch):
    pid = interview(orch)["id"]
    failing_checks(orch)
    state = orch.select_concept(pid, "k1")
    assert state["status"] == "qc_gagal" and state["langkah"]["logo_designer"]["status"] == "gagal"
    assert state["langkah"]["orchestrator"]["status"] == "siaga" and state["ekspor"] is None
    assert state["varian"] and state["warna"]["tipografi"][0]["nama"] == "Poppins"
    state = orch.select_concept(pid, "k2")
    assert state["konsep_terpilih"] == "k2" and state["status"] == "qc_gagal" and state["varian"]
    assert not orch.assets.exists(pid, "varian/k1_ikon.png") and orch.assets.exists(pid, "varian/k2_ikon.png")
    assert state["qc"]["konsep"] == "k2" and state["warna"]["tipografi"][0]["nama"] == "Fredoka"


def test_pemeriksaan_gagal_menahan_alur_sampai_pengguna_melanjutkan(orch):
    pid = interview(orch)["id"]
    failing_checks(orch)
    state = orch.select_concept(pid, "k1")
    assert state["status"] == "qc_gagal" and state["langkah"]["logo_designer"]["status"] == "gagal"
    assert [state["langkah"][key]["status"] for key in ("export", "mockup", "guideline")] == ["menunggu"] * 3
    assert state["qc_diabaikan"] is False and state["ekspor"] is None
    with pytest.raises(AgentError) as error:
        orch.package(pid)
    assert error.value.code == 409
    # Memilih ulang konsep yang sama tidak melewati gerbang.
    assert orch.select_concept(pid, "k1")["status"] == "qc_gagal"
    state = orch.accept_qc(pid)
    assert state["status"] == "selesai" and state["qc_diabaikan"] is True
    assert state["langkah"]["logo_designer"]["status"] == "selesai" and "keputusan Anda" in state["langkah"]["logo_designer"]["pesan"]
    assert ("orchestrator", "qc_dilanjutkan_pengguna") in trail(orch, pid)
    with pytest.raises(AgentError) as error:
        orch.accept_qc(pid)
    assert error.value.code == 409
    state = orch.revise(pid, "k1", "lebih modern")
    assert state["status"] == "memilih_konsep" and state["qc"] is None and state["qc_diabaikan"] is False


def test_revisi_dari_gerbang_pemeriksaan_mengulang_pemeriksaan(orch):
    pid = interview(orch)["id"]
    failing_checks(orch)
    assert orch.select_concept(pid, "k1")["status"] == "qc_gagal"
    state = orch.revise(pid, "k1", "lebih modern")
    assert state["status"] == "memilih_konsep" and state["qc"] is None and state["varian"] is None
    assert state["langkah"]["logo_designer"]["status"] == "menunggu" and state["konsep_terpilih"] is None
    state = orch.select_concept(pid, "k1")
    assert state["status"] == "qc_gagal" and state["qc"]["versi"] == 2


# ---------- Kegagalan, percobaan ulang, dan pemulihan ----------
def test_kegagalan_modul_dapat_diulang_tanpa_membocorkan_detail(orch):
    pid = interview(orch)["id"]
    original = orch.exporter.run

    def broken(state, ctx):
        raise RuntimeError("rahasia: C:\\kunci\\api.txt")

    orch.exporter.run = broken
    state = orch.select_concept(pid, "k1")
    assert state["status"] == "perlu_tindakan" and state["langkah"]["export"]["status"] == "gagal"
    assert state["kesalahan"]["agent"] == "Modul Export" and state["langkah"]["export"]["pesan"] == state["kesalahan"]["pesan"]
    assert "rahasia" not in json.dumps(state) and "kunci" not in json.dumps(orch.db.events(pid))
    assert state["warna"] and state["ekspor"] is None and state["langkah"]["logo_designer"]["status"] == "selesai"
    assert [state["langkah"][key]["status"] for key in ("mockup", "guideline")] == ["menunggu", "menunggu"]
    last = orch.db.events(pid)[-1]
    assert (last["agent"], last["peristiwa"], last["rincian"]) == ("export_modul", "gagal", {"jenis": "RuntimeError"})
    orch.exporter.run = original
    state = orch.retry(pid)
    assert state["status"] == "selesai" and state["kesalahan"] is None
    assert {step["status"] for step in state["langkah"].values()} == {"selesai"}
    with pytest.raises(AgentError):
        orch.retry(pid)


@pytest.mark.parametrize("owner,method,step,agent", [
    ("strategist", "run", "strategist", "Brand Strategist Agent"),
    ("designer", "design", "logo_designer", "Logo Designer Agent"),
])
@pytest.mark.parametrize("error,visible", [
    (RuntimeError("rahasia: kunci"), False), (ModelError("Model bahasa tidak tersedia (HTTP 401)."), True),
    (AgentError("Pesan aman dari agent."), True),
])
def test_kegagalan_agent_ditandai_lalu_dapat_diulang(orch, owner, method, step, agent, error, visible):
    worker = getattr(orch, owner)
    original = getattr(worker, method)

    def broken(*args):
        raise error

    setattr(worker, method, broken)
    state = interview(orch)
    pid = state["id"]
    assert state["status"] == "perlu_tindakan" and state["langkah"][step]["status"] == "gagal"
    assert state["langkah"]["interview"]["status"] == "selesai" and state["langkah"]["orchestrator"]["status"] == "siaga"
    assert state["kesalahan"]["agent"] == agent and (str(error) in state["kesalahan"]["pesan"]) is visible
    assert "rahasia" not in json.dumps(state) and "rahasia" not in json.dumps(orch.db.events(pid))
    last = orch.db.events(pid)[-1]
    assert (last["agent"], last["peristiwa"], last["rincian"]) == (worker.name, "gagal", {"jenis": type(error).__name__})
    setattr(worker, method, original)
    state = orch.retry(pid)
    assert state["status"] == "memilih_konsep" and state["kesalahan"] is None and len(state["konsep"]) == 4
    assert trail(orch, pid).count(("strategist_agent", "mulai")) == (2 if owner == "strategist" else 1)


def test_proses_terputus_ditandai_gagal_lalu_dapat_dilanjutkan(salinan_selesai):
    settings, pid = salinan_selesai
    first = Orchestrator(settings)
    state = first.get(pid)
    # Meniru server yang dimatikan ketika Modul Mockup sedang bekerja.
    state.update(status="memproses", mockup=None, panduan=None)
    state["langkah"]["orchestrator"].update(status="siaga", pesan="")
    state["langkah"]["mockup"].update(status="berjalan", pesan="")
    state["langkah"]["guideline"].update(status="menunggu", pesan="")
    first.db.save(state)

    second = Orchestrator(settings)
    recovered = second.get(pid)
    assert recovered["status"] == "perlu_tindakan" and recovered["langkah"]["mockup"]["status"] == "gagal"
    assert recovered["kesalahan"]["agent"] == "Modul Mockup" and "terhenti" in recovered["kesalahan"]["pesan"]
    assert recovered["langkah"]["mockup"]["pesan"] == recovered["kesalahan"]["pesan"]
    assert recovered["langkah"]["export"]["status"] == "selesai" and recovered["langkah"]["guideline"]["status"] == "menunggu"
    assert any(e["agent"] == "orchestrator" and e["peristiwa"] == "gagal" and e["rincian"] == {"jenis": "Terputus"}
               for e in second.db.events(pid))
    state = second.retry(pid)
    assert state["status"] == "selesai" and state["mockup"] and state["panduan"] and state["kesalahan"] is None
    assert {step["status"] for step in state["langkah"].values()} == {"selesai"}


def test_pemulihan_proses_terputus_di_antara_dua_langkah(settings):
    first = Orchestrator(settings)
    state = interview(first)
    pid = state["id"]
    # Terputus di antara dua agent: tidak ada langkah "berjalan", tetapi status masih "memproses".
    state["status"] = "memproses"
    first.db.save(state)
    recovered = Orchestrator(settings).get(pid)
    assert recovered["status"] == "perlu_tindakan" and recovered["kesalahan"]["agent"] == "Orchestrator Agent"
    assert all(step["status"] != "gagal" for step in recovered["langkah"].values())
    assert Orchestrator(settings).retry(pid)["status"] == "memilih_konsep"


def test_revisi_terputus_ditandai_gagal_lalu_dapat_dilanjutkan(settings):
    first = Orchestrator(settings)
    state = interview(first)
    pid = state["id"]
    state["status"] = "memproses"
    state["langkah"]["logo_designer"].update(status="berjalan", pesan="Menerapkan revisi logo...")
    first.db.save(state)
    recovered = Orchestrator(settings).get(pid)
    assert recovered["status"] == "perlu_tindakan" and recovered["langkah"]["logo_designer"]["status"] == "gagal"
    assert recovered["kesalahan"]["agent"] == "Logo Designer Agent"
    second = Orchestrator(settings)
    state = second.retry(pid)
    assert state["status"] == "memilih_konsep" and state["langkah"]["logo_designer"]["status"] == "menunggu"
    assert second.revise(pid, "k1", "lebih modern")["revisi"]["terpakai"] == 1


def test_pemulihan_hanya_menyentuh_proyek_berstatus_memproses(settings):
    first = Orchestrator(settings)
    fresh = first.create()
    midway = first.create()
    for answer in ("Kopi Senja", "kedai kopi"):
        first.chat(midway["id"], answer)
    interview(first)
    at_checks = interview(first)
    failing_checks(first)
    first.select_concept(at_checks["id"], "k1")

    def broken(*args):
        raise RuntimeError("gagal")

    first.strategist.run = broken
    interview(first)
    before = {state["id"]: state for state in first.db.all()}
    statuses = sorted(state["status"] for state in before.values())
    assert statuses == ["memilih_konsep", "perlu_tindakan", "qc_gagal", "wawancara", "wawancara"]
    # Wawancara yang menunggu jawaban memang memiliki langkah "berjalan"; itu bukan tanda proses terputus.
    assert before[fresh["id"]]["langkah"]["interview"]["status"] == before[midway["id"]]["langkah"]["interview"]["status"] == "berjalan"
    trails = {pid: first.db.events(pid) for pid in before}

    second = Orchestrator(settings)
    assert {state["id"]: state for state in second.db.all()} == before
    assert all(second.db.events(pid) == trails[pid] for pid in before)
    with pytest.raises(AgentError) as error:
        second.retry(fresh["id"])
    assert error.value.code == 409
    assert second.chat(fresh["id"], "Kopi Senja")["wawancara"]["indeks"] == 1
    assert second.chat(midway["id"], "kopi susu")["wawancara"]["indeks"] == 3


# ---------- Penolakan operasi ----------
def test_operasi_bersamaan_ditolak(orch):
    pid = orch.create()["id"]
    lock = orch._locks.setdefault(pid, threading.Lock())
    lock.acquire()
    try:
        for call in (lambda: orch.chat(pid, "Kopi Senja"), lambda: orch.delete(pid)):
            with pytest.raises(AgentError) as error:
                call()
            assert error.value.code == 409
    finally:
        lock.release()
    assert orch.get(pid)["wawancara"]["indeks"] == 0
    assert orch.chat(pid, "Kopi Senja")["wawancara"]["indeks"] == 1


def test_status_tidak_valid_ditolak(orch):
    pid = orch.create()["id"]
    for call in (lambda: orch.select_concept(pid, "k1"), lambda: orch.revise(pid, "k1", "lebih modern"),
                 lambda: orch.accept_qc(pid), lambda: orch.retry(pid), lambda: orch.package(pid)):
        with pytest.raises(AgentError) as error:
            call()
        assert error.value.code == 409
    pid = interview(orch)["id"]
    for call in (lambda: orch.chat(pid, "tambahan"), lambda: orch.accept_qc(pid), lambda: orch.retry(pid),
                 lambda: orch.package(pid)):
        with pytest.raises(AgentError) as error:
            call()
        assert error.value.code == 409
    for call in (lambda: orch.select_concept(pid, "k9"), lambda: orch.revise(pid, "k9", "lebih modern")):
        with pytest.raises(AgentError) as error:
            call()
        assert error.value.code == 404
    with pytest.raises(AgentError) as error:
        orch.revise(pid, "k1", "x")
    assert error.value.code == 422
    for call in (lambda: orch.get("0" * 32), lambda: orch.chat("0" * 32, "halo"), lambda: orch.select_concept("0" * 32, "k1")):
        with pytest.raises(ProjectNotFound):
            call()
    assert orch.get(pid)["status"] == "memilih_konsep" and orch.get(pid)["revisi"]["terpakai"] == 0


def test_hapus_proyek_membersihkan_semuanya(orch, settings):
    pid = interview(orch)["id"]
    assert (settings.projects_dir / pid).is_dir()
    orch.delete(pid)
    with pytest.raises(ProjectNotFound):
        orch.get(pid)
    with pytest.raises(ProjectNotFound):
        orch.db.events(pid)
    assert not orch.assets.exists(pid, "konsep/k1_v1.png") and not (settings.projects_dir / pid).exists()
    with pytest.raises(ProjectNotFound):
        orch.delete(pid)


# ---------- Mode gambar nyata ----------
def test_alur_penuh_mode_gambar_nyata(settings, database, assets):
    prompts = []
    context = make_image_context(settings, database, assets, prompts)
    orch = Orchestrator(context.settings, database, assets, context.llm, context.images)
    state = interview(orch)
    assert state["panggilan_gambar"] == 4 and len(prompts) == 4 and all(c["mode"] == "raster" for c in state["konsep"])
    assert orch.view(state)["kuota"]["gambar"] == {"terpakai": 4, "batas": 7}
    state = orch.select_concept(state["id"], "k1")
    assert state["status"] == "selesai" and state["panggilan_gambar"] == 5 and len(prompts) == 5
    assert state["qc"]["pemeriksaan"][0]["status"] == "manual" and list(state["varian"]) == ["ikon", "bw_hitam", "bw_putih"]
    state = orch.revise(state["id"], "k1", "lebih modern")
    assert state["panggilan_gambar"] == 6 and len(prompts) == 6 and "Revision request" in prompts[-1]
    assert orch.view(state)["kuota"] == {"revisi": {"terpakai": 1, "batas": 3}, "gambar": {"terpakai": 6, "batas": 7}, "ulang": {"terpakai": 0, "batas": 3}}
