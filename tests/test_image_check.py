"""Uji skrip pemeriksaan akses model gambar Copilot: keputusan dari katalog model dan paket akun, penanganan galat, dan kemandiriannya."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "cek_model_gambar.py"
BUSINESS = {"copilot_plan": "business", "access_type_sku": "copilot_for_business_seat_quota", "organization_login_list": ["IF-23-Belajar"]}


@pytest.fixture(scope="module")
def check():
    spec = importlib.util.spec_from_file_location("cek_model_gambar", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def model(availability, name="GPT Image 2.5 Flare", identifier="gpt-image-2.5-flare"):
    value = SimpleNamespace(value=availability) if availability != "teks" else "available"
    return SimpleNamespace(id=identifier, name=name, availability=value)


def test_model_tersedia_memberi_kode_nol_dan_menyebut_nama_model(check):
    code, lines = check.verdict([model("available")], BUSINESS)
    assert code == 0 and lines[0] == "TERSEDIA: GPT Image 2.5 Flare (gpt-image-2.5-flare)."


def test_ketersediaan_berupa_teks_biasa_juga_dikenali(check):
    assert check.verdict([model("teks")], {})[0] == 0


def test_hanya_model_yang_tersedia_dicantumkan_saat_ada_yang_tidak_tersedia(check):
    code, lines = check.verdict([model("unavailable", "Model A", "a"), model("available", "Model B", "b")], {})
    assert code == 0 and "Model B (b)" in lines[0] and "Model A" not in lines[0]


def test_paket_business_dari_organisasi_diarahkan_ke_kebijakan_model(check):
    code, lines = check.verdict([model("unavailable")], BUSINESS)
    text = " ".join(lines)
    assert code == 2 and lines[0].startswith("TIDAK TERSEDIA")
    assert "IF-23-Belajar" in text and "kebijakan model" in text and "GPT Image 2.5 Flare" in text
    assert "tidak bisa memberi akses" in text


@pytest.mark.parametrize("plan", [
    {"copilot_plan": "free", "access_type_sku": "free_limited_copilot"},
    {"copilot_plan": "student", "access_type_sku": "copilot_student"},
    {"copilot_plan": "individual", "access_type_sku": "free_educational_quota"},
])
def test_paket_free_dan_student_dijelaskan_tidak_mendukung_gambar(check, plan):
    code, lines = check.verdict([model("unavailable")], plan)
    assert code == 2 and "Free dan Student tidak mendukung" in " ".join(lines)


def test_paket_pribadi_berbayar_tanpa_organisasi_mendapat_saran_umum(check):
    code, lines = check.verdict([model("unavailable")], {"copilot_plan": "individual_pro", "access_type_sku": "copilot_pro_subscriber"})
    assert code == 2 and "Pro, Pro+, Business, atau Enterprise" in " ".join(lines) and "organisasi" not in " ".join(lines)


def test_tanpa_data_paket_tetap_menghasilkan_keputusan(check):
    assert check.verdict([model("unavailable")], {})[0] == 2


def test_daftar_model_gambar_kosong_dianggap_tidak_tersedia(check):
    code, lines = check.verdict([], BUSINESS)
    assert code == 2 and any("tidak mencantumkan model gambar" in line for line in lines)


def test_runtime_tanpa_katalog_gambar_meminta_sdk_lebih_baru(check):
    code, lines = check.verdict(None, BUSINESS)
    assert code == 1 and "1.0.28" in lines[0]


def test_main_mencetak_ringkasan_akun_dan_mengembalikan_kode_keputusan(check, monkeypatch, capsys):
    async def fake():
        return {"login": "arfan", "jenis": "user", "kunci": [], "paket": BUSINESS, "gambar": [model("unavailable")]}

    monkeypatch.setattr(check, "inspect", fake)
    assert check.main() == 2
    out = capsys.readouterr().out
    assert "Login Copilot   : arfan" in out and "Jenis login     : user" in out and "Variabel kunci  : -" in out
    assert "business (copilot_for_business_seat_quota)" in out
    assert "Organisasi      : IF-23-Belajar" in out and "GPT Image 2.5 Flare (gpt-image-2.5-flare): unavailable" in out
    assert "TIDAK TERSEDIA" in out


def test_main_mencetak_nama_variabel_kunci_tetapi_tidak_pernah_nilainya(check, monkeypatch, capsys):
    async def fake():
        return {"login": "arfan", "jenis": "token", "kunci": ["COPILOT_GITHUB_TOKEN"], "paket": {}, "gambar": [model("available")]}

    monkeypatch.setattr(check, "inspect", fake)
    assert check.main() == 0
    out = capsys.readouterr().out
    assert "Jenis login     : token" in out and "Variabel kunci  : COPILOT_GITHUB_TOKEN" in out and "TERSEDIA" in out


def test_main_melaporkan_kegagalan_ke_stderr_dengan_kode_satu(check, monkeypatch, capsys):
    async def broken():
        raise RuntimeError("Akun GitHub Copilot belum login.")

    monkeypatch.setattr(check, "inspect", broken)
    assert check.main() == 1
    captured = capsys.readouterr()
    assert "Pemeriksaan gagal: Akun GitHub Copilot belum login." in captured.err and captured.out == ""


def test_tidak_tersedia_menjelaskan_kuota_token_lain_dan_jalur_openai(check):
    text = " ".join(check.verdict([model("unavailable")], BUSINESS)[1])
    assert "tanpa batas" in text and "COPILOT_GITHUB_TOKEN" in text
    assert "IMAGE_MODE=openai_compatible" in text and "Kunci GitHub tidak dapat dipakai" in text


def test_tersedia_tidak_menyebut_alternatif_openai(check):
    assert "openai_compatible" not in " ".join(check.verdict([model("available")], BUSINESS)[1])


def test_prepare_env_membuang_kunci_penyedia_lain_dan_token_kosong_serta_hanya_mengembalikan_nama(check):
    env, token, names = check.prepare_env({
        "PATH": "x", "IMAGE_API_KEY": "sk-1", "LLM_API_KEY": "sk-2", "GH_TOKEN": "  ", "GITHUB_TOKEN": "ghp_abc",
        "COPILOT_GITHUB_TOKEN": "github_pat_xyz"})
    assert token == "github_pat_xyz" and names == ["COPILOT_GITHUB_TOKEN", "GITHUB_TOKEN"]
    assert env == {"PATH": "x", "GITHUB_TOKEN": "ghp_abc"}
    assert not any("github_pat_xyz" in name or "ghp_abc" in name for name in names)


def test_prepare_env_token_kosong_tidak_menutupi_login_tersimpan(check):
    env, token, names = check.prepare_env({"COPILOT_GITHUB_TOKEN": "", "GH_TOKEN": "", "GITHUB_TOKEN": "   "})
    assert token is None and names == [] and env == {}


def test_read_environment_membaca_env_proyek_tetapi_variabel_terminal_menang(check, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("COPILOT_GITHUB_TOKEN=dari-berkas\nLLM_MODE=copilot\nTANPA_NILAI\n", encoding="utf-8")
    merged = check.read_environment(env_file, {"COPILOT_GITHUB_TOKEN": "dari-terminal", "PATH": "x"})
    assert merged == {"COPILOT_GITHUB_TOKEN": "dari-terminal", "LLM_MODE": "copilot", "PATH": "x"}
    assert check.read_environment(tmp_path / "tidak-ada.env", {"PATH": "x"}) == {"PATH": "x"}
    assert check.ENV_FILE == SCRIPT.parent.parent / ".env"


def test_skrip_mandiri_dengan_dependensi_terpisah_dan_tidak_membaca_kredensial(check):
    source = SCRIPT.read_text(encoding="utf-8")
    head = source.split('"""', 1)[0]
    assert head.startswith("# /// script") and head.rstrip().endswith("# ///")
    assert 'dependencies = ["github-copilot-sdk>=1.0.28,<2", "python-dotenv>=1.0"]' in head
    assert "import app" not in source and "from app" not in source
    assert not any("token" in name or "key" in name for name in check.PLAN_FIELDS)
    assert {"LLM_API_KEY", "IMAGE_API_KEY"} <= check.SECRET_ENV
