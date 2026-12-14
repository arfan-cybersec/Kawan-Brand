import io
import json
import re
import threading
import zipfile

import pytest
from fastapi.testclient import TestClient

from app.agents.orchestrator import Orchestrator
from app.core.config import Settings
from app.core.llm import ModelError
from app.main import create_app
from app.modules.guideline import PDKI_URL
from tests.helpers import ANSWERS

STEP_KEYS = ["orchestrator", "interview", "strategist", "logo_designer", "export", "mockup", "guideline"]
WORKERS = {"orchestrator", "interview_agent", "strategist_agent", "logo_designer_agent", "export_modul", "mockup_modul", "guideline_modul"}


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    settings = Settings(data_dir=tmp_path_factory.mktemp("api"), retry_base_seconds=0)
    with TestClient(create_app(settings, Orchestrator(settings))) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def project(client):
    created = client.post("/api/proyek")
    assert created.status_code == 201
    pid = created.json()["id"]
    for answer in ANSWERS:
        response = client.post(f"/api/proyek/{pid}/chat", json={"pesan": answer})
        assert response.status_code == 200
    assert response.json()["status"] == "memilih_konsep"
    done = client.post(f"/api/proyek/{pid}/konsep/k1/pilih")
    assert done.status_code == 200 and done.json()["status"] == "selesai"
    return pid, done.json()


def answered(client, pid):
    """Menjawab seluruh pertanyaan wawancara melalui API dan mengembalikan respons terakhir."""
    for answer in ANSWERS:
        response = client.post(f"/api/proyek/{pid}/chat", json={"pesan": answer})
        assert response.status_code == 200
    return response.json()


def stylesheets(client):
    """Seluruh CSS yang dimuat halaman, apa pun cara berkas gayanya dibagi."""
    tags = re.findall(r"<link\b[^>]*>", client.get("/").text)
    links = [re.search(r'href="([^"]+)"', tag).group(1) for tag in tags if 'rel="stylesheet"' in tag]
    assert links
    return "\n".join(client.get(link).text for link in links)


def test_halaman_dan_keamanan(client):
    page = client.get("/")
    assert page.status_code == 200 and 'lang="id"' in page.text
    assert "Content-Security-Policy" in page.headers and page.headers["X-Content-Type-Options"] == "nosniff"
    for path in ("/statis/app.js", "/statis/style.css", "/statis/favicon.svg", "/kesehatan"):
        assert client.get(path).status_code == 200
    for element in ('id="stepper"', 'id="lightbox"', 'id="toasts"', 'id="stage"', 'rel="icon"', 'name="description"'):
        assert element in page.text
    # Panel kemajuan agent sengaja tidak ada di Studio; kemajuan tiap langkah ada di tampilan Alur kerja.
    assert 'id="pipeline"' not in page.text
    assert "style=" not in page.text and "<script>" not in page.text
    assert client.get("/docs").status_code == 404 and client.get("/openapi.json").status_code == 404


def test_tema_memiliki_cadangan_aksesibilitas(client):
    css = stylesheets(client)
    assert ":focus-visible" in css and "prefers-contrast" in css and "prefers-reduced-motion" in css
    # Tema studio cetak tidak lagi memakai panel kaca yang memburamkan isi di belakangnya.
    assert "backdrop-filter" not in css


def test_alur_kerja_ada_di_navigasi(client):
    page = client.get("/").text
    for element in ('data-view="studio"', 'data-view="office"', 'id="office"'):
        assert element in page
    # office.js harus dimuat lebih dulu karena app.js memanggil Office.init() saat dijalankan.
    assert page.index("/statis/office.js") < page.index("/statis/app.js")
    script = client.get("/statis/office.js")
    assert script.status_code == 200 and "javascript" in script.headers["content-type"] and "window.Office" in script.text
    css = stylesheets(client)
    assert ".flow-step[data-state=" in css and ".office-body" in css and "prefers-reduced-motion" in css


def test_agent_punya_halaman_sendiri_dengan_keamanan_yang_sama(client):
    page = client.get("/agent")
    assert page.status_code == 200 and 'id="office"' in page.text
    assert "Content-Security-Policy" in page.headers and page.headers["X-Content-Type-Options"] == "nosniff"


def test_kantor_virtual_3d_disajikan_dari_server_sendiri(client):
    """Adegan 3D dimuat dari berkas lokal karena CSP hanya mengizinkan 'self'; modulnya tidak memuat apa pun dari luar."""
    assert '"/statis/office3d.js"' in client.get("/statis/office.js").text
    for path in ("/statis/office3d.js", "/statis/vendor/three.min.js"):
        response = client.get(path)
        assert response.status_code == 200 and "javascript" in response.headers["content-type"], path
    module = client.get("/statis/office3d.js").text
    assert 'from "/statis/vendor/three.min.js"' in module and "export async function createOfficeScene" in module
    assert "http://" not in module and "https://" not in module and "innerHTML" not in module and "eval(" not in module
    assert "The MIT License" in client.get("/statis/vendor/three-LICENSE.txt").text
    css = stylesheets(client)
    assert ".scene-stage" in css and ".scene-dialog" in css and ".scene-pad" in css and "style=" not in client.get("/").text


def test_status_memproses_terlihat_lewat_api_saat_agent_bekerja(tmp_path):
    settings = Settings(data_dir=tmp_path, retry_base_seconds=0)
    orch = Orchestrator(settings)
    entered, release = threading.Event(), threading.Event()
    original = orch.exporter.run

    def paused(state, ctx):
        entered.set()
        assert release.wait(timeout=30)
        return original(state, ctx)

    orch.exporter.run = paused
    with TestClient(create_app(settings, orch)) as live_client:
        pid = live_client.post("/api/proyek").json()["id"]
        answered(live_client, pid)
        result = {}
        worker = threading.Thread(target=lambda: result.update(live_client.post(f"/api/proyek/{pid}/konsep/k1/pilih").json()))
        worker.start()
        try:
            assert entered.wait(timeout=30)
            live = live_client.get(f"/api/proyek/{pid}").json()
            assert live["status"] == "memproses" and live["unduhan"] is False
            steps = {key: step["status"] for key, step in live["langkah"].items()}
            assert steps == {"orchestrator": "siaga", "interview": "selesai", "strategist": "selesai", "logo_designer": "selesai",
                             "export": "berjalan", "mockup": "menunggu", "guideline": "menunggu"}
            assert live["kuota"]["revisi"]["terpakai"] == 0
            trail = live_client.get(f"/api/proyek/{pid}/jejak").json()
            assert (trail[-1]["agent"], trail[-1]["peristiwa"]) == ("export_modul", "mulai")
            assert live_client.post(f"/api/proyek/{pid}/konsep/k2/pilih").status_code == 409
            assert live_client.delete(f"/api/proyek/{pid}").status_code == 409
            assert live_client.get(f"/api/proyek/{pid}/unduh").status_code == 409
            assert pid in {item["id"] for item in live_client.get("/api/proyek").json()}
        finally:
            release.set()
            worker.join(timeout=60)
        assert result["status"] == "selesai" and live_client.get(f"/api/proyek/{pid}").json()["unduhan"] is True


def test_host_dan_asal_tidak_tepercaya_ditolak(client):
    assert client.get("/kesehatan", headers={"host": "penyerang.example"}).status_code == 400
    response = client.post("/api/proyek", headers={"origin": "http://penyerang.example"})
    assert response.status_code == 403
    assert client.post("/api/proyek", headers={"origin": "http://testserver"}).status_code == 201


def test_status_menyebut_empat_agent_dan_tiga_modul(client):
    status = client.get("/api/status").json()
    assert status == {"model_bahasa": "mock", "model_gambar": "mock", "batas_revisi": 3, "batas_gambar": 12,
                      "agent": 4, "modul": 3}
    assert "pemeriksaan_domain" not in status


def test_daftar_proyek_memakai_nama_usaha_atau_proyek_baru(client, project):
    pid, _ = project
    fresh = client.post("/api/proyek").json()["id"]
    listing = client.get("/api/proyek").json()
    assert {"id", "dibuat", "status", "nama", "kosong", "kemajuan", "bekerja", "menunggu_anda"} == set(listing[0])
    names = {item["id"]: item["nama"] for item in listing}
    assert names[pid] == "Kopi Senja" and names[fresh] == "Proyek baru"
    assert client.delete(f"/api/proyek/{fresh}").status_code == 204


def test_daftar_proyek_menandai_wawancara_yang_belum_dijawab_agar_tidak_dibuat_berulang(client, project):
    pid, _ = project
    fresh = client.post("/api/proyek").json()["id"]
    flags = lambda: {item["id"]: item["kosong"] for item in client.get("/api/proyek").json()}
    assert flags()[fresh] is True and flags()[pid] is False
    # Satu jawaban saja membuat proyek itu bukan lagi proyek kosong (dan nama yang ditulis tidak mengubah daftar proyek lain).
    assert client.post(f"/api/proyek/{fresh}/chat", json={"pesan": "Kopi Pagi"}).status_code == 200
    assert flags()[fresh] is False
    assert client.delete(f"/api/proyek/{fresh}").status_code == 204


def test_validasi_dan_kesalahan_berbahasa_indonesia(client, project):
    pid, _ = project
    assert client.get("/api/proyek/tidak-ada").status_code == 404
    assert client.get("/api/proyek/" + "0" * 32).status_code == 404
    assert client.post(f"/api/proyek/{pid}/chat", json={"pesan": ""}).status_code == 422
    assert client.post(f"/api/proyek/{pid}/chat", json={"pesan": "x", "lain": 1}).status_code == 422
    assert client.post(f"/api/proyek/{pid}/chat", json={"pesan": "halo"}).status_code == 409
    assert client.post(f"/api/proyek/{pid}/revisi", json={"konsep_id": "k9", "pesan": "lebih modern"}).status_code == 422
    assert client.post(f"/api/proyek/{pid}/revisi", json={"konsep_id": "k1", "pesan": "ab"}).status_code == 422
    body = client.post(f"/api/proyek/{pid}/chat", json={"pesan": "x" * 400}).json()
    assert "pesan" in body and "Data tidak valid" in body["pesan"]
    assert client.get("/api/tidak-ada").json()["pesan"] == "Alamat atau data tidak ditemukan."


def test_proyek_selesai_lengkap(project):
    _, state = project
    assert state["unduhan"] is True and all("spec" not in c for c in state["konsep"]) and "jawaban" not in state["wawancara"]
    assert state["versi"] == 2 and list(state["langkah"]) == STEP_KEYS
    assert [step["jenis"] for step in state["langkah"].values()] == ["agent"] * 4 + ["modul"] * 3
    assert {step["status"] for step in state["langkah"].values()} == {"selesai"}
    assert not {"nama", "merek"} & set(state)
    assert state["kuota"] == {"revisi": {"terpakai": 0, "batas": 3}, "gambar": {"terpakai": 0, "batas": 12}, "ulang": {"terpakai": 0, "batas": 3}}
    assert state["panduan"]["pdki_url"] == PDKI_URL and state["panduan"]["kelas_nice"] == [30, 43]
    assert len(state["mockup"]) == 4 and len(state["varian"]) == 3


def test_aset_dilayani_dengan_aman(client, project):
    pid, _ = project
    png = client.get(f"/api/proyek/{pid}/aset/konsep/k1_v1.png")
    assert png.status_code == 200 and png.headers["content-type"] == "image/png" and png.content[:4] == b"\x89PNG"
    assert client.get(f"/api/proyek/{pid}/aset/mockup/cup.png").content[:4] == b"\x89PNG"
    svg = client.get(f"/api/proyek/{pid}/aset/ekspor/logo_penuh.svg")
    assert svg.headers["content-type"].startswith("image/svg+xml") and "sandbox" in svg.headers["content-security-policy"]
    pdf = client.get(f"/api/proyek/{pid}/aset/panduan/brand_guideline.pdf")
    assert pdf.content.startswith(b"%PDF") and "inline" in pdf.headers["content-disposition"]
    download = client.get(f"/api/proyek/{pid}/aset/ekspor/favicon.ico?unduh=true")
    assert "attachment" in download.headers["content-disposition"]
    for gone in ("mockup/kemasan.png", "mockup/papan_nama.png", "ekspor/logo_teks.svg", "varian/k1_teks.png"):
        assert client.get(f"/api/proyek/{pid}/aset/{gone}").status_code == 404, gone
    for bad in ("../studio.sqlite3", "%2e%2e/%2e%2e/x.png", "konsep/../../x.png", "konsep/k1_v1.exe", "konsep/tidak_ada.png", "konsep%5Ck1_v1.png"):
        assert client.get(f"/api/proyek/{pid}/aset/{bad}").status_code in {404, 400}, bad
    assert client.get("/api/proyek/" + "1" * 32 + "/aset/konsep/k1_v1.png").status_code == 404


def test_aset_berversi_disimpan_peramban_dan_tanpa_versi_selalu_diperiksa(client, project):
    pid, _ = project
    url = f"/api/proyek/{pid}/aset/konsep/k1_v1.png"
    plain, versioned = client.get(url), client.get(url + "?v=abc")
    assert plain.headers["cache-control"] == "private, no-cache" and "max-age" in versioned.headers["cache-control"]
    again = client.get(url, headers={"If-None-Match": plain.headers["etag"]})
    assert again.status_code == 304 and not again.content


def test_unduh_zip_dan_jejak(client, project):
    pid, _ = project
    response = client.get(f"/api/proyek/{pid}/unduh")
    assert response.headers["content-type"] == "application/zip"
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    assert {"brand_guideline/brand_guideline.pdf", "mockup/kartu_nama.png", "ekspor/favicon.ico"} <= set(archive.namelist())
    assert PDKI_URL in archive.read("README.txt").decode()
    assert json.loads(archive.read("ringkasan_brand.json"))["cek_merek"] == {"tautan": PDKI_URL}
    trail = client.get(f"/api/proyek/{pid}/jejak").json()
    assert trail and {"waktu", "agent", "peristiwa", "rincian"} <= set(trail[0])
    assert {event["agent"] for event in trail} == WORKERS


def test_status_dengan_jejak_dalam_satu_permintaan(client, project):
    pid, _ = project
    plain = client.get(f"/api/proyek/{pid}").json()
    combined = client.get(f"/api/proyek/{pid}", params={"jejak": "true"}).json()
    assert "jejak" not in plain and combined.pop("jejak") == client.get(f"/api/proyek/{pid}/jejak").json()
    assert combined == plain
    assert client.get(f"/api/proyek/{pid}", params={"jejak": "false"}).json() == plain
    assert client.get("/api/proyek/" + "1" * 32, params={"jejak": "true"}).status_code == 404


def test_unduh_sebelum_selesai_ditolak_dan_hapus(client):
    pid = client.post("/api/proyek").json()["id"]
    assert client.get(f"/api/proyek/{pid}/unduh").status_code == 409
    assert client.post(f"/api/proyek/{pid}/konsep/k1/pilih").status_code == 409
    assert client.post(f"/api/proyek/{pid}/lanjutkan").status_code == 409
    assert client.post(f"/api/proyek/{pid}/qc/lanjutkan").status_code == 409
    assert client.delete(f"/api/proyek/{pid}").status_code == 204
    assert client.get(f"/api/proyek/{pid}").status_code == 404
    assert client.delete(f"/api/proyek/{pid}").status_code == 404


def test_proyek_baru_memuat_tujuh_langkah_dan_kuota(client):
    created = client.post("/api/proyek").json()
    assert created["versi"] == 2 and created["status"] == "wawancara" and list(created["langkah"]) == STEP_KEYS
    assert created["kuota"] == {"revisi": {"terpakai": 0, "batas": 3}, "gambar": {"terpakai": 0, "batas": 12}, "ulang": {"terpakai": 0, "batas": 3}}
    assert "jawaban" not in created["wawancara"] and len(created["wawancara"]["riwayat"]) == 1
    assert client.delete(f"/api/proyek/{created['id']}").status_code == 204


def test_nama_usaha_tidak_valid_ditolak_dan_alur_revisi_melalui_api(client):
    pid = client.post("/api/proyek").json()["id"]
    for phrase in ("<script>alert(1)</script>", "Kopi @ Senja"):
        response = client.post(f"/api/proyek/{pid}/chat", json={"pesan": phrase})
        assert response.status_code == 422 and response.json()["pesan"].startswith("Nama usaha")
    waiting = client.get(f"/api/proyek/{pid}").json()
    assert waiting["status"] == "wawancara" and waiting["wawancara"]["indeks"] == 0 and waiting["profil"] is None
    assert client.post(f"/api/proyek/{pid}/chat", json={"pesan": ANSWERS[0]}).status_code == 200
    # Jawaban teks bebas yang terlalu panjang ditolak saat itu juga, bukan di pertanyaan terakhir.
    long = client.post(f"/api/proyek/{pid}/chat", json={"pesan": "k" * 250})
    assert long.status_code == 422 and "terlalu panjang" in long.json()["pesan"]
    for answer in ANSWERS[1:]:
        response = client.post(f"/api/proyek/{pid}/chat", json={"pesan": answer})
        assert response.status_code == 200
    state = response.json()
    assert state["status"] == "memilih_konsep" and state["profil"]["nama_usaha"] == "Kopi Senja"
    revised = client.post(f"/api/proyek/{pid}/revisi", json={"konsep_id": "k1", "pesan": "lebih modern"}).json()
    assert revised["revisi"]["terpakai"] == 1 and revised["kuota"]["revisi"] == {"terpakai": 1, "batas": 3}
    assert client.post(f"/api/proyek/{pid}/revisi", json={"konsep_id": "k1", "pesan": "asdfgh"}).status_code == 422
    assert client.get(f"/api/proyek/{pid}").json()["kuota"]["revisi"]["terpakai"] == 1


def test_klien_tanpa_nama_memilih_dari_usulan_nama_melalui_api(client):
    pid = client.post("/api/proyek").json()["id"]
    state = client.post(f"/api/proyek/{pid}/chat", json={"pesan": "belum punya"}).json()
    assert state["status"] == "wawancara" and state["wawancara"]["berikutnya"] == "bidang" and not state["wawancara"].get("saran_nama")
    for answer in ANSWERS[1:]:
        state = client.post(f"/api/proyek/{pid}/chat", json={"pesan": answer}).json()
    names = state["wawancara"]["saran_nama"]
    assert state["status"] == "wawancara" and len(names) == 5 and state["wawancara"]["berikutnya"] == "nama_usaha"
    assert "jawaban" not in state["wawancara"] and "Usulan:" in state["wawancara"]["riwayat"][-1]["teks"]
    # Nomor yang tidak ada ditolak dan usulan tetap sama; "saran lain" memberi usulan baru yang berbeda.
    bad = client.post(f"/api/proyek/{pid}/chat", json={"pesan": "9"})
    assert bad.status_code == 422 and "Nomor itu tidak ada" in bad.json()["pesan"]
    assert client.get(f"/api/proyek/{pid}").json()["wawancara"]["saran_nama"] == names
    more = client.post(f"/api/proyek/{pid}/chat", json={"pesan": "saran lain"}).json()
    assert more["wawancara"]["putaran_saran"] == 2 and len(more["wawancara"]["saran_nama"]) == 5
    assert not set(more["wawancara"]["saran_nama"]) & set(names)
    picked = more["wawancara"]["saran_nama"][2]
    done = client.post(f"/api/proyek/{pid}/chat", json={"pesan": picked})
    assert done.status_code == 200 and done.json()["status"] == "memilih_konsep" and done.json()["profil"]["nama_usaha"] == picked
    assert done.json()["wawancara"]["saran_nama"] == [] and len(done.json()["konsep"]) == 4
    assert client.post(f"/api/proyek/{pid}/chat", json={"pesan": "Nama Lain"}).status_code == 409


def test_konsep_pada_api_memuat_rancangan_berbeda_tanpa_data_gambar_mentah(client, project):
    pid, _ = project
    state = client.get(f"/api/proyek/{pid}").json()
    plans = [concept["rancangan"] for concept in state["konsep"]]
    assert all({"subjek", "kategori", "gagasan", "komposisi", "lencana", "skema", "motif", "simbol", "sumber"} <= set(plan) for plan in plans)
    assert len({plan["komposisi"] for plan in plans}) == 4 and len({plan["subjek"] for plan in plans}) == 4
    assert all("spec" not in concept and "glyph" not in concept for concept in state["konsep"])


def test_revisi_susunan_melalui_api_memperbarui_rancangan_konsep(client):
    pid = client.post("/api/proyek").json()["id"]
    before = next(c for c in answered(client, pid)["konsep"] if c["id"] == "k2")
    revised = client.post(f"/api/proyek/{pid}/revisi", json={"konsep_id": "k2", "pesan": "pakai segel dan lencana perisai"}).json()
    after = next(c for c in revised["konsep"] if c["id"] == "k2")
    assert after["versi"] == 2 and after["penyesuaian"]["layout"] == "emblem" and after["penyesuaian"]["badge"] == "shield"
    assert (after["rancangan"]["komposisi"], after["rancangan"]["lencana"]) == ("emblem", "shield")
    assert after["rancangan"]["subjek"] == before["rancangan"]["subjek"]
    assert next(c for c in revised["konsep"] if c["id"] == "k1")["rancangan"] == next(
        c for c in client.get(f"/api/proyek/{pid}").json()["konsep"] if c["id"] == "k1")["rancangan"]
    assert client.delete(f"/api/proyek/{pid}").status_code == 204


def test_endpoint_pemilihan_nama_sudah_dihapus(client, project):
    pid, _ = project
    for response in (client.post(f"/api/proyek/{pid}/nama", json={"nama": "Kopi Senja"}), client.get(f"/api/proyek/{pid}/nama"),
                     client.put(f"/api/proyek/{pid}/nama", json={"nama": "Kopi Senja"})):
        assert not response.is_success and response.status_code in {404, 405} and response.json()["pesan"]


def test_kegagalan_model_saat_revisi_dipetakan_ke_502_dan_proyek_tidak_berubah(client, monkeypatch):
    orch = client.app.state.orchestrator
    pid = client.post("/api/proyek").json()["id"]
    answered(client, pid)
    before = client.get(f"/api/proyek/{pid}").json()

    def broken(*args):
        raise ModelError("Model gambar tidak tersedia (HTTP 500). Periksa konfigurasi lalu coba lagi.")

    monkeypatch.setattr(orch.designer, "regenerate", broken)
    response = client.post(f"/api/proyek/{pid}/revisi", json={"konsep_id": "k1", "pesan": "lebih modern"})
    assert response.status_code == 502 and "Model gambar tidak tersedia" in response.json()["pesan"]
    assert client.get(f"/api/proyek/{pid}").json() == before
    last = client.get(f"/api/proyek/{pid}/jejak").json()[-1]
    assert (last["agent"], last["peristiwa"], last["rincian"]) == ("logo_designer_agent", "gagal", {"jenis": "ModelError", "tahap": "revisi"})
    monkeypatch.undo()
    assert client.post(f"/api/proyek/{pid}/revisi", json={"konsep_id": "k1", "pesan": "lebih modern"}).status_code == 200
    assert client.delete(f"/api/proyek/{pid}").status_code == 204
