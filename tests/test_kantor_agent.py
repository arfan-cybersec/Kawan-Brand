"""Kantor agent: hentikan proses, ulangi langkah, catatan konsultan, serah terima antaragent, aktivitas AI, dan tautan pantau klien."""
import threading

import pytest
from fastapi.testclient import TestClient

from app.agents.orchestrator import STOPPED, Orchestrator
from app.core.activity import snippet
from app.main import create_app
from app.models import AgentError
from tests.helpers import data_of, fake_model, interview, model_reply, role_of

FORM = {"cara": "online", "pewawancara": "Arfan", "nama_usaha": "Kopi Senja", "bidang": "kedai kopi", "produk": "kopi susu",
        "target_pasar": "", "gaya": [], "warna_dihindari": []}


def handoffs(orch, pid):
    return [(item["agent"], item["rincian"]["ke"]) for item in orch.db.events(pid) if item["peristiwa"] == "serah_terima"]


# ---------- hentikan proses ----------
def test_hentikan_menghentikan_alur_sebelum_langkah_berikutnya_lalu_dapat_dilanjutkan(settings):
    orch = Orchestrator(settings)
    pid = orch.create()["id"]
    entered, release, result = threading.Event(), threading.Event(), {}
    original = orch.strategist.run

    def slow(state, ctx):
        entered.set()
        release.wait(5)
        return original(state, ctx)

    orch.strategist.run = slow
    worker = threading.Thread(target=lambda: result.update(state=orch.record_interview(pid, FORM)))
    worker.start()
    assert entered.wait(5)
    orch.stop(pid)
    release.set()
    worker.join(10)
    state = result["state"]
    # Langkah yang sedang bekerja dibiarkan selesai; langkah berikutnya tidak dimulai.
    assert state["status"] == "perlu_tindakan" and state["strategi"] is not None and state["konsep"] is None
    assert state["langkah"]["logo_designer"] == {**state["langkah"]["logo_designer"], "status": "gagal", "pesan": STOPPED}
    assert ("konsultan", "henti_diminta") in [(e["agent"], e["peristiwa"]) for e in orch.db.events(pid)]
    with pytest.raises(AgentError) as error:
        orch.stop(pid)
    assert error.value.code == 409
    orch.strategist.run = original
    assert orch.retry(pid)["status"] == "memilih_konsep"


def test_hentikan_membatalkan_panggilan_model_berikutnya_di_tengah_langkah(settings):
    calls, holder = [], {}

    def answer(system, user):
        if role_of(system) == "rancangan":
            holder["orch"].stop(holder["pid"])
        return model_reply(system, user)

    config, llm = fake_model(settings, answer, calls)
    orch = holder["orch"] = Orchestrator(config, llm=llm)
    holder["pid"] = pid = orch.create()["id"]
    state = orch.record_interview(pid, FORM)
    assert state["status"] == "perlu_tindakan" and state["langkah"]["logo_designer"]["pesan"] == STOPPED
    # Setelah rancangan konsep, tidak ada simbol yang digambar karena permintaan berhenti sudah masuk.
    assert "simbol" not in [role_of(system) for system, _ in calls]


# ---------- ulangi langkah ----------
def test_ulangi_modul_membuat_ulang_hasilnya_tanpa_memakai_kuota(salinan_selesai):
    settings, pid = salinan_selesai
    orch = Orchestrator(settings)
    state = orch.rerun(pid, "mockup")
    assert state["status"] == "selesai" and len(state["mockup"]) == 4
    assert orch.view(state)["kuota"]["ulang"]["terpakai"] == 0
    assert ("konsultan", "ulang_langkah") in [(e["agent"], e["peristiwa"]) for e in orch.db.events(pid)]


def test_ulangi_logo_designer_kembali_ke_pemilihan_konsep_dan_dibatasi_kuota(salinan_selesai):
    from dataclasses import replace
    settings, pid = salinan_selesai
    orch = Orchestrator(replace(settings, max_reruns=1))
    state = orch.rerun(pid, "logo_designer")
    assert state["status"] == "memilih_konsep" and state["konsep_terpilih"] is None and len(state["konsep"]) == 4
    assert state["ekspor"] is None and state["mockup"] is None and state["panduan"] is None
    assert state["langkah"]["export"]["status"] == "menunggu"
    with pytest.raises(AgentError) as error:
        orch.rerun(pid, "strategist")
    assert error.value.code == 409 and "Batas 1" in str(error.value)
    assert orch.get(pid)["strategi"] is not None and orch.get(pid)["ulang"]["terpakai"] == 1


def test_ulangi_langkah_yang_belum_dijalankan_atau_tidak_dikenal_ditolak(settings):
    orch = Orchestrator(settings)
    state = interview(orch)
    with pytest.raises(AgentError) as error:
        orch.rerun(state["id"], "export")
    assert error.value.code == 409
    with pytest.raises(AgentError) as error:
        orch.rerun(state["id"], "orchestrator")
    assert error.value.code == 404


# ---------- catatan konsultan ----------
def test_catatan_konsultan_dibaca_strategist_saat_langkah_diulang(settings):
    calls = []
    config, llm = fake_model(settings, calls=calls)
    orch = Orchestrator(config, llm=llm)
    state = interview(orch)
    calls.clear()
    state = orch.note(state["id"], "strategist", "  Tonjolkan nuansa lokal Makassar.  ", rerun=True)
    assert state["status"] == "memilih_konsep" and state["orkestrator"]["catatan_konsultan"] == {"strategist": "Tonjolkan nuansa lokal Makassar."}
    sent = [data_of(user) for system, user in calls if role_of(system) == "strategi"]
    assert sent and sent[0]["arahan_orchestrator"]["untuk_anda"].endswith("Catatan konsultan: Tonjolkan nuansa lokal Makassar.")
    assert ("konsultan", "strategist") in handoffs(orch, state["id"])


def test_catatan_tanpa_ulang_hanya_disimpan_dan_target_dibatasi(settings):
    orch = Orchestrator(settings)
    state = interview(orch)
    saved = orch.note(state["id"], "logo_designer", "Hindari ikon cangkir.")
    assert saved["status"] == "memilih_konsep" and saved["konsep"] == state["konsep"]
    with pytest.raises(AgentError) as error:
        orch.note(state["id"], "export", "Apa saja")
    assert error.value.code == 404


# ---------- serah terima dan aktivitas AI ----------
def test_serah_terima_mengikuti_urutan_alur_kerja(finished_mock):
    orch, pid = finished_mock
    assert handoffs(orch, pid) == [
        ("orchestrator", "strategist"), ("strategist_agent", "logo_designer"), ("orchestrator", "logo_designer"),
        ("logo_designer_agent", "export"), ("export_modul", "mockup"), ("mockup_modul", "guideline"),
        ("guideline_modul", "orchestrator"), ("orchestrator", "interview")]


@pytest.fixture
def finished_mock(settings):
    orch = Orchestrator(settings)
    state = orch.select_concept(interview(orch)["id"], "k1")
    assert state["status"] == "selesai"
    return orch, state["id"]


def test_aktivitas_model_dicatat_per_agent_termasuk_dari_thread_pembantu(settings):
    config, llm = fake_model(settings)
    orch = Orchestrator(config, llm=llm)
    pid = orch.create()["id"]
    orch.record_interview(pid, FORM)
    events = orch.db.events(pid)
    started = {e["rincian"]["id"]: e for e in events if e["peristiwa"] == "ai_mulai"}
    finished = [e for e in events if e["peristiwa"] == "ai_selesai"]
    assert started and {e["rincian"]["id"] for e in finished} == set(started)
    by_agent = {}
    for event in finished:
        by_agent.setdefault(event["agent"], []).append(event["rincian"]["tugas"])
    assert by_agent["orchestrator"] == ["menilai profil klien dan menyusun arahan tim", "menyusun rekomendasi konsep"]
    assert by_agent["strategist_agent"] == ["menyusun strategi, palet, dan font"]
    # Simbol digambar paralel di thread pembantu, tetap tercatat atas nama Logo Designer.
    assert by_agent["logo_designer_agent"].count("menggambar simbol logo") == 4
    assert all(isinstance(e["rincian"]["detik"], float) for e in finished)


def test_cuplikan_mengambil_kalimat_tanpa_data_bentuk():
    from tests.helpers import GLYPH, PLAN_REPLY
    assert snippet(GLYPH) == ""
    text = snippet(PLAN_REPLY)
    assert text.startswith(PLAN_REPLY["ringkasan"]) and len(text) <= 220


# ---------- API: kendali, papan proyek, dan tautan pantau ----------
@pytest.fixture
def client(settings):
    with TestClient(create_app(settings, Orchestrator(settings))) as test_client:
        yield test_client


def test_api_kendali_dan_papan_proyek(client):
    pid = client.post("/api/proyek").json()["id"]
    assert client.post(f"/api/proyek/{pid}/hentikan").status_code == 409
    client.post(f"/api/proyek/{pid}/wawancara", json=FORM)
    board = next(item for item in client.get("/api/proyek").json() if item["id"] == pid)
    assert board["menunggu_anda"] is True and board["bekerja"] is None and board["kemajuan"] == {"selesai": 2, "total": 6}
    assert client.post(f"/api/proyek/{pid}/catatan", json={"agent": "export", "pesan": "abc"}).status_code == 422
    noted = client.post(f"/api/proyek/{pid}/catatan", json={"agent": "logo_designer", "pesan": "Lebih hangat", "ulang": True})
    assert noted.status_code == 200 and noted.json()["kuota"]["ulang"]["terpakai"] == 1
    assert client.post(f"/api/proyek/{pid}/langkah/guideline/ulang").status_code == 409


def test_tautan_pantau_hanya_baca_dan_dapat_dicabut(client):
    pid = client.post("/api/proyek").json()["id"]
    state = client.post(f"/api/proyek/{pid}/wawancara", json=FORM).json()
    token = client.post(f"/api/proyek/{pid}/pantau").json()["pantau"]["token"]
    assert client.post(f"/api/proyek/{pid}/pantau").json()["pantau"]["token"] == token
    page = client.get(f"/pantau/{token}")
    assert page.status_code == 200 and "/statis/pantau.js" in page.text and "Content-Security-Policy" in page.headers
    public = client.get(f"/api/pantau/{token}").json()
    assert public["nama"] == "Kopi Senja" and len(public["konsep"]) == 4 and public["percakapan"]
    assert not {"profil", "wawancara", "orkestrator", "pantau", "id"} & set(public)
    image = client.get(f"/api/pantau/{token}/aset/{public['konsep'][0]['gambar']}")
    assert image.status_code == 200 and image.headers["content-type"] == "image/png"
    svg = state["konsep"][0]["aset"]["svg"]
    assert client.get(f"/api/pantau/{token}/aset/{svg}").status_code == 404
    assert client.get(f"/api/pantau/{token}/aset/../studio.sqlite3").status_code == 404
    assert client.get(f"/api/pantau/{'x' * 24}").status_code == 404
    assert client.delete(f"/api/proyek/{pid}/pantau").json().get("pantau") is None
    assert client.get(f"/api/pantau/{token}").status_code == 404


def test_berkas_tampilan_kantor_tersedia(client):
    page = client.get("/agent").text
    assert page.index("/statis/kantor2d.js") < page.index("/statis/office.js")
    for path in ("/statis/kantor2d.js", "/statis/pantau.js", "/statis/pantau.css"):
        assert client.get(path).status_code == 200, path
