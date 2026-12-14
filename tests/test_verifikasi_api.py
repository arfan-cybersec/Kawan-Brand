"""Verifikasi Brand lewat API HTTP: kode status, alur penuh, laporan PDF, dan berkas antarmuka yang dikirim ke browser."""
import io
import zipfile

import httpx
import pytest
from fastapi.testclient import TestClient

from app.agents.orchestrator import Orchestrator
from app.core.config import Settings
from app.main import create_app
from tests.helpers import ANSWERS, fake_rdap

VERDICTS = {"lulus", "lulus_dengan_catatan", "gagal"}
REPORT = "verifikasi/laporan_verifikasi.pdf"


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    settings = Settings(data_dir=tmp_path_factory.mktemp("verifikasi_api"), retry_base_seconds=0)
    orch = Orchestrator(settings)
    orch.verifier.rdap.transport = fake_rdap(registered={"kopisenja.net"})
    with TestClient(create_app(settings, orch)) as test_client:
        yield test_client


def new_project(client, finish=False):
    """Proyek yang sudah sampai konsep logo (atau selesai bila finish) melalui API."""
    pid = client.post("/api/proyek").json()["id"]
    for answer in ANSWERS:
        assert client.post(f"/api/proyek/{pid}/chat", json={"pesan": answer}).status_code == 200
    if finish:
        assert client.post(f"/api/proyek/{pid}/konsep/k1/pilih").json()["status"] == "selesai"
    return pid


@pytest.fixture(scope="module")
def finished(client):
    return new_project(client, finish=True)


def post(client, pid, action, body):
    return client.post(f"/api/proyek/{pid}/verifikasi/{action}", json=body)


def test_alur_penuh_cek_manual_dan_laporan_tanpa_pembayaran(client):
    pid = new_project(client, finish=True)
    state = client.get(f"/api/proyek/{pid}").json()["verifikasi"]
    assert state["tersedia"] is True and len(state["manual"]) == 5 and not {"harga", "dibayar", "pembayaran", "pnbp"} & set(state)
    # Pencatatan pembayaran sudah dihapus dari API.
    assert post(client, pid, "pembayaran", {"metode": "qris"}).status_code in {404, 405}
    assert client.post(f"/api/proyek/{pid}/pembayaran", json={"paket": "lengkap", "metode": "qris"}).status_code in {404, 405}

    noted = post(client, pid, "manual", {"kanal": "instagram", "hasil": "aman", "catatan": "akun belum ada"})
    assert noted.status_code == 200 and {row["id"]: row["hasil"] for row in noted.json()["verifikasi"]["manual"]}["instagram"] == "aman"

    done = post(client, pid, "jalankan", {"peninjau": "Arfan"})
    assert done.status_code == 200
    result = done.json()["verifikasi"]["hasil"]
    assert result["status"] in VERDICTS and result["laporan"] == REPORT and result["kode"].startswith("VB-") and done.json()["verifikasi"]["usang"] is False

    pdf = client.get(f"/api/proyek/{pid}/aset/{REPORT}")
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf" and pdf.content.startswith(b"%PDF")
    assert pdf.headers["content-disposition"] == 'inline; filename="laporan_verifikasi.pdf"'
    download = client.get(f"/api/proyek/{pid}/aset/{REPORT}", params={"unduh": "1"})
    assert download.headers["content-disposition"] == 'attachment; filename="laporan_verifikasi.pdf"'

    archive = zipfile.ZipFile(io.BytesIO(client.get(f"/api/proyek/{pid}/unduh").content))
    assert REPORT in archive.namelist()
    trail = [(item["agent"], item["peristiwa"]) for item in client.get(f"/api/proyek/{pid}/jejak").json()]
    assert ("konsultan", "verifikasi_manual") in trail and ("konsultan", "verifikasi_selesai") in trail


def test_cek_nama_tersedia_sejak_wawancara_disimpan(client):
    fresh = client.post("/api/proyek").json()["id"]
    assert client.get(f"/api/proyek/{fresh}").json()["verifikasi"]["tersedia"] is False
    early = post(client, fresh, "jalankan", {"peninjau": "Arfan"})
    assert early.status_code == 409 and "wawancara" in early.json()["pesan"]

    pid = new_project(client)
    assert client.get(f"/api/proyek/{pid}").json()["status"] == "memilih_konsep"
    assert client.get(f"/api/proyek/{pid}").json()["verifikasi"]["tersedia"] is True
    result = post(client, pid, "jalankan", {"peninjau": "Arfan"}).json()["verifikasi"]["hasil"]
    assert result["lengkap"] is False and client.get(f"/api/proyek/{pid}/aset/{REPORT}").content.startswith(b"%PDF")
    assert client.get(f"/api/proyek/{pid}/unduh").status_code == 409


@pytest.mark.parametrize("action, body", [
    ("manual", {"kanal": "facebook", "hasil": "aman"}), ("manual", {"kanal": "instagram", "hasil": "mungkin"}),
    ("manual", {"kanal": "instagram", "hasil": "aman", "catatan": "x" * 201}), ("manual", {"kanal": "instagram"}),
    ("pendaftaran", {"status": "lunas"}), ("pendaftaran", {"status": "diajukan", "kelas": list(range(1, 12))}),
    ("pendaftaran", {"status": "diajukan", "pemohon": "asing"}), ("pendaftaran", {"status": "diajukan", "nomor": "x" * 31}),
    ("jalankan", {"peninjau": "A"}), ("jalankan", {"peninjau": "Arfan", "x": 1}), ("jalankan", {}),
])
def test_isian_tidak_valid_ditolak(client, finished, action, body):
    assert post(client, finished, action, body).status_code == 422


def test_proyek_tidak_dikenal_menghasilkan_404(client):
    missing = "0" * 32
    assert post(client, missing, "manual", {"kanal": "pdki", "hasil": "aman"}).status_code == 404
    assert post(client, missing, "jalankan", {"peninjau": "Arfan"}).status_code == 404
    assert client.get(f"/api/proyek/{missing}/aset/{REPORT}").status_code == 404


def test_laporan_belum_ada_sebelum_verifikasi_dijalankan(client):
    pid = new_project(client, finish=True)
    assert client.get(f"/api/proyek/{pid}/aset/{REPORT}").status_code == 404


def test_agen_menelusuri_lima_kanal_tanpa_isian_dan_menyimpan_bukti(client, monkeypatch):
    profil = "https://www.tiktok.com/@kopisenja"
    arsip = "https://arquivo.pt/wayback/20260101000000/https://example.org/kopi"

    def publik(req):
        if req.url.host == "www.tiktok.com":
            assert req.url.params["url"] == profil
            return httpx.Response(200, json={"type": "rich", "author_url": profil})
        if req.url.host != "arquivo.pt":
            assert req.url.host in {"rdap.verisign.com", "rdap.pandi.id"}
            return httpx.Response(404)
        params = req.url.params
        if "versionHistory" in params:
            assert params["versionHistory"] == "https://www.instagram.com/kopisenja/"
            return httpx.Response(200, json={"response_items": []})
        assert params["q"] == '"Kopi Senja"'
        if params.get("siteSearch") == "pdki-indonesia.dgip.go.id":
            return httpx.Response(429)
        if params.get("siteSearch") == "branddb.wipo.int":
            return httpx.Response(200, text="bukan JSON")
        return httpx.Response(200, json={"response_items": [{"originalURL": "https://example.org/kopi", "linkToArchive": arsip}]})

    orch = client.app.state.orchestrator
    monkeypatch.setattr(orch.verifier.rdap, "transport", httpx.MockTransport(publik))
    pid = new_project(client)
    assert post(client, pid, "jalankan", {"mode": "agen"}).status_code == 200
    view = client.get(f"/api/proyek/{pid}").json()["verifikasi"]
    assert view["keputusan"]["status"] == "belum_pasti" and not view["bisa_daftar"]
    assert view["hasil"]["peninjau"] == "Agen Verifikasi Brand"
    rows = {r["id"]: r for r in view["hasil"]["nama"]["pemeriksaan"] if r["id"].startswith("agen_")}
    assert {k: v["status"] for k, v in rows.items()} == {"agen_mesin_pencari": "manual", "agen_instagram": "manual",
                                                          "agen_tiktok": "peringatan", "agen_wipo": "manual", "agen_pdki": "manual"}
    assert rows["agen_tiktok"]["bukti"] == profil and rows["agen_mesin_pencari"]["bukti"] == arsip
    assert "429" in rows["agen_pdki"]["detail"] and "tidak tersedia" in rows["agen_wipo"]["detail"]
    assert all(r["hasil"] == "belum" for r in view["manual"])
    pdf = client.get(f"/api/proyek/{pid}/aset/{REPORT}").content
    assert pdf.startswith(b"%PDF") and profil.encode() in pdf and arsip.encode() in pdf


def test_antarmuka_memuat_fitur_verifikasi(client):
    script = client.get("/statis/app.js").text
    for marker in ("Verifikasi Brand", "/verifikasi/manual", "/verifikasi/jalankan", "verificationCard", "verifikasi: () =>",
                   "verificationPage", "verificationBanner", "verificationIntro", "#verifikasi", "/ganti-nama",
                   "/verifikasi/pendaftaran", "nameDecision"):
        assert marker in script, marker
    assert '"merek"' not in script and "innerHTML" not in script
    # Aplikasi gratis seluruhnya: tidak ada harga, paket berbayar, atau pencatatan pembayaran di antarmuka.
    for gone in ("/pembayaran", "harga", "rupiah", "Paket Lengkap", "Paket Logo", "PNBP", "packageCard", "menunggu_pembayaran", "berbayar"):
        assert gone not in script, gone
    css = client.get("/statis/style.css").text
    for marker in (".card.verify", ".manual-row", ".verdict", ".verify-banner", ".hero-cols", ".name-decision"):
        assert marker in css, marker
    assert ".verify-price" not in css and ".package-option" not in css
    office = client.get("/statis/office.js").text
    assert all(event in office for event in ("nama_diganti", "verifikasi_pendaftaran", "verifikasi_manual", "verifikasi_selesai"))
    assert "Rp" not in office and "Pembayaran" not in office
    page = client.get("/").text
    assert "Verifikasi Brand" in page and "style=" not in page and "berbayar" not in page
    # Fitur utama tetap terjangkau dari Beranda (kolom ketiga), tahap kelima proyek, dan tab proyek, tanpa menambah menu di luar rancangan.
    assert 'setView("verifikasi")' in script and "hero-cols" in script


def test_ganti_nama_lewat_api(client):
    pid = new_project(client)
    for body in ({"nama_usaha": "A"}, {"nama_usaha": "x" * 41}, {}):
        assert client.post(f"/api/proyek/{pid}/ganti-nama", json=body).status_code == 422
    assert client.post(f"/api/proyek/{pid}/ganti-nama", json={"nama_usaha": "Kopi Senja"}).status_code == 422
    renamed = client.post(f"/api/proyek/{pid}/ganti-nama", json={"nama_usaha": "Kopi Lembayung"})
    assert renamed.status_code == 200 and renamed.json()["profil"]["nama_usaha"] == "Kopi Lembayung" and renamed.json()["status"] == "memilih_konsep"
