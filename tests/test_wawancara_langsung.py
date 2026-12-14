"""Wawancara langsung oleh konsultan (tatap muka atau online): hasilnya dicatat lewat formulir, tanpa AI pada tahap wawancara."""
import pytest
from fastapi.testclient import TestClient

from app.agents.orchestrator import Orchestrator
from app.main import create_app
from tests.helpers import PLAN_REPLY, data_of, fake_model, model_reply, role_of

FORM = {"cara": "tatap_muka", "pewawancara": "Arfan", "nama_usaha": "Kopi Senja", "bidang": "kedai kopi",
        "produk": "kopi susu dan roti bakar", "target_pasar": "mahasiswa", "gaya": ["hangat", "minimalis"], "warna_dihindari": []}


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings, Orchestrator(settings))) as test_client:
        yield test_client


def new_project(client) -> str:
    return client.post("/api/proyek").json()["id"]


def test_hasil_wawancara_langsung_melanjutkan_alur_tanpa_interview_agent(client):
    pid = new_project(client)
    response = client.post(f"/api/proyek/{pid}/wawancara", json=FORM)
    assert response.status_code == 200
    state = response.json()
    assert state["status"] == "memilih_konsep" and len(state["konsep"]) == 4
    assert state["profil"] == {**{key: FORM[key] for key in ("nama_usaha", "bidang", "produk", "target_pasar", "gaya", "warna_dihindari")},
                               "cerita": "", "pesaing": [], "kesan_dihindari": []}
    interview = state["wawancara"]
    assert interview["selesai"] is True and interview["riwayat"] == [] and interview["berikutnya"] is None
    assert {key: interview["langsung"][key] for key in ("cara", "pewawancara")} == {"cara": "tatap_muka", "pewawancara": "Arfan"}
    assert state["langkah"]["interview"]["status"] == "selesai"
    assert state["langkah"]["interview"]["pesan"] == "Wawancara tatap muka oleh Arfan."
    trail = [(item["agent"], item["peristiwa"], item["rincian"]) for item in client.get(f"/api/proyek/{pid}/jejak").json()]
    assert ("konsultan", "profil_selesai", {"cara": "tatap_muka"}) in trail
    assert not any(agent == "interview_agent" for agent, _, _ in trail)
    listing = {item["id"]: item for item in client.get("/api/proyek").json()}
    assert listing[pid]["nama"] == "Kopi Senja" and listing[pid]["kosong"] is False
    assert client.post(f"/api/proyek/{pid}/wawancara", json=FORM).status_code == 409


def test_isian_opsional_kosong_memakai_nilai_bawaan_dan_daftar_dirapikan(client):
    pid = new_project(client)
    body = {**FORM, "cara": "online", "target_pasar": " ", "gaya": [" playful ", "playful", ""], "warna_dihindari": ["merah"]}
    state = client.post(f"/api/proyek/{pid}/wawancara", json=body).json()
    assert state["profil"]["target_pasar"] == "masyarakat umum"
    assert state["profil"]["gaya"] == ["playful"] and state["profil"]["warna_dihindari"] == ["merah"]
    notes = client.get(f"/api/proyek/{pid}").json()["wawancara"]["langsung"]["catatan"]
    assert notes == {"nama_usaha": "Kopi Senja", "bidang": "kedai kopi", "produk": "kopi susu dan roti bakar",
                     "gaya": ["playful"], "warna_dihindari": ["merah"]}
    assert state["langkah"]["interview"]["pesan"] == "Wawancara online oleh Arfan."


def test_brief_pembeda_dicatat_dan_dirapikan(client):
    pid = new_project(client)
    body = {**FORM, "cerita": "  Senja dari kebiasaan pendiri ngopi di teras setiap sore.  ",
            "pesaing": ["Kopi Kenangan", " Kopi Kenangan ", "Janji Jiwa"], "kesan_dihindari": ["murahan", ""]}
    state = client.post(f"/api/proyek/{pid}/wawancara", json=body).json()
    assert state["profil"]["cerita"] == "Senja dari kebiasaan pendiri ngopi di teras setiap sore."
    assert state["profil"]["pesaing"] == ["Kopi Kenangan", "Janji Jiwa"] and state["profil"]["kesan_dihindari"] == ["murahan"]
    assert client.post(f"/api/proyek/{new_project(client)}/wawancara", json={**FORM, "pesaing": ["a"] * 7}).status_code == 422


@pytest.mark.parametrize("change", [
    {"cara": "chat_ai"}, {"pewawancara": "A"}, {"nama_usaha": ""}, {"bidang": "x"}, {"produk": "x" * 201},
    {"gaya": ["a"] * 9}, {"lain": 1},
])
def test_isian_tidak_valid_ditolak_tanpa_mengubah_proyek(client, change):
    pid = new_project(client)
    response = client.post(f"/api/proyek/{pid}/wawancara", json={**FORM, **change})
    assert response.status_code == 422 and "Data tidak valid" in response.json()["pesan"]
    state = client.get(f"/api/proyek/{pid}").json()
    assert state["status"] == "wawancara" and state["profil"] is None and state["wawancara"]["selesai"] is False


@pytest.mark.parametrize(("change", "message"), [
    ({"nama_usaha": "belum punya"}, "Nama usaha wajib diisi."),
    ({"nama_usaha": "Kopi@Senja"}, "Nama usaha harus 2-40 karakter"),
    ({"pewawancara": " a "}, "Nama pewawancara wajib diisi."),
    ({"bidang": " <> "}, "Bidang usaha dan produk wajib diisi"),
])
def test_nama_usaha_dan_pewawancara_wajib_diisi_konsultan(client, change, message):
    pid = new_project(client)
    response = client.post(f"/api/proyek/{pid}/wawancara", json={**FORM, **change})
    assert response.status_code == 422 and response.json()["pesan"].startswith(message)
    assert client.get(f"/api/proyek/{pid}").json()["status"] == "wawancara"


def test_orchestrator_tidak_menanyakan_ulang_hasil_wawancara_langsung(settings):
    def asks_again(system, user):
        if role_of(system) == "rencana":
            return {**PLAN_REPLY, "keputusan": "tanya_ulang", "pertanyaan": "Produk andalannya apa saja?"}
        return model_reply(system, user)

    calls = []
    config, llm = fake_model(settings, asks_again, calls)
    orch = Orchestrator(config, llm=llm)
    state = orch.record_interview(orch.create()["id"], FORM)
    assert state["status"] == "memilih_konsep" and state["orkestrator"]["tanya_ulang"] == 0
    plans = [data_of(user) for system, user in calls if role_of(system) == "rencana"]
    assert len(plans) == 1 and plans[0]["boleh_tanya_ulang"] is False and plans[0]["percakapan"] == []
    assert "wawancara" not in [role_of(system) for system, _ in calls]
