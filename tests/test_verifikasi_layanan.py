"""Verifikasi Brand pada Orchestrator (gratis): catatan cek manual, penjalanan, hasil usang, paket ZIP, dan pendaftaran merek."""
import io
import json
import zipfile

import httpx
import pytest

from app.agents.orchestrator import Orchestrator
from app.core.config import Settings
from app.models import AgentError
from app.modules.guideline import PDKI_URL
from app.verifikasi import nama
from app.verifikasi.layanan import LAPORAN
from tests.helpers import fake_rdap, interview

VERDICTS = {"lulus", "lulus_dengan_catatan", "gagal"}


@pytest.fixture
def studio(salinan_selesai):
    """(Orchestrator, id proyek selesai) dengan RDAP tiruan: hanya kopisenja.net yang terdaftar."""
    settings, pid = salinan_selesai
    orch = Orchestrator(settings)
    orch.verifier.rdap.transport = fake_rdap(registered={"kopisenja.net"})
    return orch, pid


def refused(call, code):
    with pytest.raises(AgentError) as error:
        call()
    assert error.value.code == code
    return str(error.value)


def events(orch, pid):
    return [(item["agent"], item["peristiwa"]) for item in orch.db.events(pid)]


def zip_of(orch, pid):
    return zipfile.ZipFile(io.BytesIO(orch.package(pid)))


# ---------- ketersediaan ----------
def test_fitur_langsung_tersedia_tanpa_pembayaran(studio):
    orch, pid = studio
    view = orch.view(orch.db.load(pid))
    assert "paket" not in view
    v = view["verifikasi"]
    assert v["tersedia"] is True and v["hasil"] is None and [row["id"] for row in v["manual"]] == list(nama.KANAL)
    assert not {"harga", "harga_paket", "gratis", "dibayar", "pembayaran", "pnbp"} & set(v)
    assert all(row["hasil"] == "belum" for row in v["manual"]) and "verifikasi" not in orch.db.load(pid)
    assert orch.verify(pid, "Arfan")["verifikasi"]["hasil"]["status"] in VERDICTS


def test_proyek_baru_belum_dapat_memakai_fitur_dan_tidak_berubah_bentuk(settings):
    orch = Orchestrator(settings)
    state = orch.create()
    assert orch.view(state)["verifikasi"]["tersedia"] is False
    assert "wawancara" in refused(lambda: orch.verify(state["id"], "Arfan"), 409)
    assert "verifikasi" not in state and "verifikasi" not in orch.db.load(state["id"])


# ---------- cek manual ----------
def test_catatan_cek_manual_dibersihkan_dan_dapat_diperbarui(studio):
    orch, pid = studio
    state = orch.note_verification(pid, "instagram", "terpakai", " akun <b>kecil</b>\n  saja ")
    entry = state["verifikasi"]["manual"]["instagram"]
    assert entry["hasil"] == "terpakai" and entry["catatan"] == "akun b kecil /b saja" and entry["waktu"]
    rows = {row["id"]: row for row in orch.view(state)["verifikasi"]["manual"]}
    assert rows["instagram"]["hasil"] == "terpakai" and rows["tiktok"]["hasil"] == "belum" and rows["pdki"]["tautan"][0]["url"] == PDKI_URL
    assert orch.note_verification(pid, "instagram", "aman", "")["verifikasi"]["manual"]["instagram"]["hasil"] == "aman"
    assert ("konsultan", "verifikasi_manual") in events(orch, pid)


@pytest.mark.parametrize("channel, result", [("facebook", "aman"), ("instagram", "mungkin"), ("", "aman")])
def test_kanal_atau_hasil_cek_manual_tidak_dikenal_ditolak(studio, channel, result):
    orch, pid = studio
    assert "tidak dikenal" in refused(lambda: orch.note_verification(pid, channel, result, ""), 422)
    assert "verifikasi" not in orch.db.load(pid)


# ---------- menjalankan verifikasi ----------
def test_verifikasi_menghasilkan_penilaian_dan_laporan_pdf(studio):
    orch, pid = studio
    orch.note_verification(pid, "instagram", "aman", "akun belum ada")
    state = orch.verify(pid, "  Arfan  ")
    result = state["verifikasi"]["hasil"]
    assert result["peninjau"] == "Arfan" and result["lengkap"] is True and result["konsep"] == "k1" and "konsep terpilih k1" in result["cakupan"]
    assert result["status"] in VERDICTS and result["nama"]["status"] in VERDICTS and result["hasil_ai"]["status"] in VERDICTS
    items = [*result["nama"]["pemeriksaan"], *result["hasil_ai"]["pemeriksaan"]]
    assert sum(result["hitung"].values()) == len(items) == 15
    assert {row["domain"]: row["status"] for row in result["nama"]["domain"]}["kopisenja.net"] == "terdaftar"
    statuses = {item["id"]: item["status"] for item in items}
    assert statuses["manual_instagram"] == "lulus" and statuses["manual_pdki"] == "manual" and statuses["domain"] in {"lulus", "peringatan"}
    assert result["kode"].startswith("VB-") and len(result["kode"]) == 11 and result["laporan"] == LAPORAN and result["halaman"] >= 2
    assert result["langkah"][-1].startswith("Setelah cek PDKI dicatat dan nama aman, daftarkan merek") and "kelas Nice" in result["langkah"][-1]
    assert result["nama"]["keputusan"]["status"] == "belum_pasti" and result["ringkasan"][0] == result["nama"]["keputusan"]["pesan"]
    assert result["ringkasan"][1].startswith('Nama "Kopi Senja"') and result["hasil_ai"]["sidik"]
    pdf = orch.assets.read(pid, LAPORAN)
    assert pdf.startswith(b"%PDF") and result["kode"].encode() in pdf and b"Kopi Senja" in pdf
    view = orch.view(state)["verifikasi"]
    assert view["usang"] is False and view["laporan"] == LAPORAN and view["hasil"]["kode"] == result["kode"]
    last = orch.db.events(pid)[-1]
    assert (last["agent"], last["peristiwa"]) == ("konsultan", "verifikasi_selesai") and last["rincian"]["status"] == result["status"]


def test_nama_peninjau_wajib(studio):
    orch, pid = studio
    assert "peninjau" in refused(lambda: orch.verify(pid, " A "), 422)
    assert "verifikasi" not in orch.db.load(pid)


def test_domain_terdaftar_menurunkan_nilai_dan_masuk_langkah(studio):
    orch, pid = studio
    orch.verifier.rdap.transport = fake_rdap(registered={row["domain"] for row in nama.domain_candidates("Kopi Senja")})
    result = orch.verify(pid, "Arfan")["verifikasi"]["hasil"]
    assert result["status"] == "gagal" and result["nama"]["status"] == "gagal" and result["hitung"]["gagal"] >= 1
    assert any(step.startswith("Ketersediaan domain (RDAP):") for step in result["langkah"])
    assert any("Lengkapi cek manual" in step for step in result["langkah"])


def test_jaringan_putus_tidak_menggagalkan_verifikasi(studio):
    orch, pid = studio

    def down(request):
        raise httpx.ConnectError("tidak ada jaringan")

    orch.verifier.rdap.transport = httpx.MockTransport(down)
    result = orch.verify(pid, "Arfan")["verifikasi"]["hasil"]
    statuses = {item["id"]: item["status"] for item in result["nama"]["pemeriksaan"]}
    assert statuses["domain"] == "manual" and {row["status"] for row in result["nama"]["domain"]} == {"tidak_diketahui"}
    assert result["status"] in VERDICTS


def test_verifikasi_awal_sebelum_konsep_dipilih(settings):
    orch = Orchestrator(settings)
    orch.verifier.rdap.transport = fake_rdap()
    pid = interview(orch)["id"]
    assert orch.view(orch.db.load(pid))["status"] == "memilih_konsep" and orch.view(orch.db.load(pid))["verifikasi"]["tersedia"] is True
    result = orch.verify(pid, "Arfan")["verifikasi"]["hasil"]
    assert result["lengkap"] is False and result["konsep"] is None and "keempat konsep" in result["cakupan"]
    statuses = {item["id"]: item["status"] for item in result["hasil_ai"]["pemeriksaan"]}
    assert statuses["keunikan_logo"] == "manual" and statuses["qc_logo"] == "manual"
    assert any("Pilih konsep logo" in step for step in result["langkah"]) and any("verifikasi awal" in line for line in result["ringkasan"])
    assert "Paket belum lengkap" in refused(lambda: orch.package(pid), 409)


# ---------- hasil usang dan paket ZIP ----------
def test_hasil_usang_bila_catatan_manual_berubah_dan_tidak_masuk_zip(studio):
    orch, pid = studio
    assert LAPORAN not in zip_of(orch, pid).namelist()
    result = orch.verify(pid, "Arfan")["verifikasi"]["hasil"]
    archive = zip_of(orch, pid)
    assert LAPORAN in archive.namelist() and archive.read(LAPORAN).startswith(b"%PDF")
    summary = json.loads(archive.read("ringkasan_brand.json"))
    assert summary["verifikasi"]["kode"] == result["kode"] and summary["verifikasi"]["status"] == result["status"]
    assert summary["cek_merek"] == {"tautan": PDKI_URL} and "verifikasi/" in archive.read("README.txt").decode()

    orch.note_verification(pid, "tiktok", "aman", "")
    assert orch.view(orch.db.load(pid))["verifikasi"]["usang"] is True
    stale = zip_of(orch, pid)
    assert LAPORAN not in stale.namelist() and "verifikasi" not in json.loads(stale.read("ringkasan_brand.json"))

    orch.verify(pid, "Arfan")
    assert orch.view(orch.db.load(pid))["verifikasi"]["usang"] is False and LAPORAN in zip_of(orch, pid).namelist()


def test_hasil_usang_bila_konsep_terpilih_berganti(studio):
    orch, pid = studio
    orch.verify(pid, "Arfan")
    state = orch.select_concept(pid, "k2")
    assert state["status"] == "selesai" and orch.view(state)["verifikasi"]["usang"] is True
    assert LAPORAN not in zip_of(orch, pid).namelist()
    assert orch.verify(pid, "Arfan")["verifikasi"]["hasil"]["konsep"] == "k2"


def test_hasil_bertahan_setelah_aplikasi_dibuka_ulang(studio):
    orch, pid = studio
    orch.verify(pid, "Arfan")
    reopened = Orchestrator(Settings(data_dir=orch.settings.data_dir, retry_base_seconds=0))
    view = reopened.view(reopened.db.load(pid))["verifikasi"]
    assert view["hasil"]["peninjau"] == "Arfan" and view["usang"] is False


# ---------- alur tanpa pembayaran, keputusan nama, ganti nama, dan pendaftaran merek ----------
RECORD = {"cara": "online", "pewawancara": "Arfan", "nama_usaha": "Kopi Senja", "bidang": "kedai kopi", "produk": "kopi susu dan roti bakar",
          "target_pasar": "", "gaya": [], "warna_dihindari": []}


@pytest.fixture
def proyek(settings):
    """(Orchestrator, id proyek) dengan wawancara tersimpan."""
    orch = Orchestrator(settings)
    orch.verifier.rdap.transport = fake_rdap()
    return orch, orch.record_interview(orch.create()["id"], RECORD)["id"]


def aman(orch, pid):
    orch.note_verification(pid, "pdki", "aman", "")
    return orch.verify(pid, "Arfan")


def test_agent_langsung_bekerja_setelah_wawancara_tanpa_pembayaran(proyek):
    orch, pid = proyek
    state = orch.db.load(pid)
    assert state["status"] == "memilih_konsep" and len(state["konsep"]) == 4 and "paket" not in state
    assert not any(event in {"menunggu_pembayaran", "paket_dibayar"} for _, event in events(orch, pid))


def test_proyek_lama_yang_menunggu_pembayaran_dapat_dilanjutkan(settings):
    orch = Orchestrator(settings)
    pid = orch.create()["id"]
    state = orch.db.load(pid)
    state["status"] = "menunggu_pembayaran"
    orch.db.save(state)
    reopened = Orchestrator(settings)
    state = reopened.db.load(pid)
    assert state["status"] == "perlu_tindakan" and "Coba lagi" in state["kesalahan"]["pesan"]


def test_nama_terpakai_harus_diganti_lalu_nama_baru_langsung_didaftarkan(proyek):
    orch, pid = proyek
    orch.note_verification(pid, "pdki", "terpakai", "kelas 43")
    state = orch.verify(pid, "Arfan")
    decision = orch.view(state)["verifikasi"]["keputusan"]
    assert decision["status"] == "harus_ganti" and "sudah dipakai pihak lain" in decision["pesan"] and any("PDKI" in text for text in decision["alasan"])
    assert state["verifikasi"]["hasil"]["langkah"][0].startswith("Beri tahu klien")
    assert "Ganti nama" in refused(lambda: orch.register(pid, "diajukan", "umk", [43], "DID2026000001", ""), 409)

    state = orch.rename(pid, "Kopi Lembayung")
    view = orch.view(state)["verifikasi"]
    assert state["status"] == "memilih_konsep" and state["profil"]["nama_usaha"] == "Kopi Lembayung" and len(state["konsep"]) == 4
    assert view["hasil"] is None and view["keputusan"] is None and view["manual"][0]["hasil"] == "belum" and not orch.assets.exists(pid, LAPORAN)
    assert view["riwayat_nama"][0]["nama"] == "Kopi Senja" and view["riwayat_nama"][0]["keputusan"] == "harus_ganti"
    assert ("konsultan", "nama_diganti") in events(orch, pid) and (state.get("ulang") or {}).get("terpakai", 0) == 0

    orch.verify(pid, "Arfan")
    assert "PDKI" in refused(lambda: orch.register(pid, "diajukan", "umk", [43], "DID2026000001", ""), 409)
    state = aman(orch, pid)
    view = orch.view(state)["verifikasi"]
    assert view["keputusan"]["status"] == "aman" and "langsung didaftarkan" in view["keputusan"]["pesan"] and view["bisa_daftar"] is True
    state = orch.register(pid, "diajukan", "umk", [43, 30, 43], " DID2026000001 ", "")
    registration = state["verifikasi"]["pendaftaran"]
    assert (registration["status"], registration["kelas"], registration["nama"], registration["nomor"]) == (
        "diajukan", [43, 30], "Kopi Lembayung", "DID2026000001") and "pnbp" not in registration
    assert "sudah diajukan" in refused(lambda: orch.rename(pid, "Kopi Fajar"), 409)
    assert orch.register(pid, "terdaftar", "umk", [], "", "")["verifikasi"]["pendaftaran"]["status"] == "terdaftar"
    assert ("konsultan", "verifikasi_pendaftaran") in events(orch, pid)


@pytest.mark.parametrize("applicant, classes, number", [("asing", [43], "DID1"), ("umk", [], "DID2026"), ("umk", [46], "DID2026"),
                                                         ("umum", [43], "x"), ("umum", list(range(1, 12)), "DID2026")])
def test_data_pendaftaran_tidak_valid_ditolak(proyek, applicant, classes, number):
    orch, pid = proyek
    aman(orch, pid)
    refused(lambda: orch.register(pid, "diajukan", applicant, classes, number, ""), 422)
    assert orch.db.load(pid)["verifikasi"]["pendaftaran"] is None


def test_merek_ditolak_djki_membuka_ganti_nama(proyek):
    orch, pid = proyek
    aman(orch, pid)
    assert "setelah merek diajukan" in refused(lambda: orch.register(pid, "ditolak", "umk", [], "", ""), 409)
    orch.register(pid, "diajukan", "umum", [43], "DID2026000002", "")
    assert orch.register(pid, "ditolak", "umum", [], "", "mirip merek lain")["verifikasi"]["pendaftaran"]["status"] == "ditolak"
    state = orch.rename(pid, "Kopi Lembayung")
    history = orch.view(state)["verifikasi"]["riwayat_nama"][0]
    assert state["verifikasi"]["pendaftaran"] is None and history["pendaftaran"]["status"] == "ditolak"
