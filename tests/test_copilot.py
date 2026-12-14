"""Uji LLM_MODE=copilot dengan klien Copilot SDK palsu: tanpa jaringan, tanpa login, tanpa membuka runtime asli."""
import asyncio
import base64
import importlib.util
import io
import json
import os
import sys
import threading
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import BaseModel

import app.core.copilot_backend as backend_module
from app.agents.orchestrator import Orchestrator
from app.core.config import Settings
from app.core.copilot_backend import MAX_PARALLEL, NOT_INSTALLED, CopilotText, explain
from app.core.llm import LLM, ModelError
from app.main import create_app, language_model_detail, warm_up_language_model
from tests.helpers import interview, model_reply, role_of

pytest.importorskip("copilot", reason="Paket github-copilot-sdk tidak terpasang (uv sync --extra copilot).")


class Hasil(BaseModel):
    nilai: int


STRATEGY = {
    "positioning": "Posisi merek yang cukup panjang dan jelas.", "nilai": ["Satu", "Dua", "Tiga"],
    "karakter": ["Hangat", "Jujur", "Ramah"], "gaya_bahasa": "Hangat dan jelas.",
    "tagline": ["Satu dua", "Tiga empat", "Lima enam", "Tujuh delapan"],
    "arah": [{"id": item, "deskripsi": f"Deskripsi {item} dari Copilot.", "alasan": "Alasan dari Copilot."}
             for item in ("minimalis", "playful", "premium", "tradisional")],
}


def jawab(system, prompt):
    """Copilot palsu menurut peran (wawancara, Orchestrator, strategi, simbol, tinjauan); strategi memakai teks khas Copilot."""
    if "Brand Strategist berpengalaman" in system:
        return json.dumps(STRATEGY)
    return json.dumps(model_reply(system, prompt))


class FakeSession:
    def __init__(self, client, kwargs):
        self.client, self.kwargs = client, kwargs
        self.disconnected = self.aborted = False

    async def send_and_wait(self, prompt, timeout=60.0, attachments=None):
        client = self.client
        client.prompts.append((prompt, timeout))
        client.attachments.append(attachments)
        client.active += 1
        client.peak = max(client.peak, client.active)
        try:
            await asyncio.sleep(client.delay)
            outcome = client.script.pop(0) if client.script else client.default
            if callable(outcome):
                outcome = outcome(self.kwargs["system_message"]["content"], prompt)
            if isinstance(outcome, BaseException):
                raise outcome
            if outcome == "hang":
                await asyncio.wait_for(asyncio.sleep(3600), timeout=timeout)
            return SimpleNamespace(data=SimpleNamespace(content=outcome))
        finally:
            client.active -= 1

    async def disconnect(self):
        await asyncio.sleep(self.client.disconnect_delay)
        self.disconnected = True

    async def abort(self):
        self.aborted = True


class FakeClient:
    def __init__(self, default='{"nilai": 3}', script=None, authenticated=True, delay=0.0, fail_create=None, disconnect_delay=0.0):
        self.default, self.script, self.authenticated, self.delay = default, list(script or []), authenticated, delay
        self.fail_create, self.disconnect_delay = fail_create, disconnect_delay
        self.sessions, self.prompts, self.deleted, self.attachments = [], [], [], []
        self.started = self.stopped = self.active = self.peak = 0
        self.workdir = None
        self.workdir_files_at_create = None

    async def start(self):
        self.started += 1

    async def stop(self):
        self.stopped += 1

    async def force_stop(self):
        self.stopped += 1

    async def get_auth_status(self):
        return SimpleNamespace(isAuthenticated=self.authenticated, login="pengguna-uji", authType="user")

    async def create_session(self, **kwargs):
        if self.fail_create is not None:
            raise self.fail_create
        self.workdir_files_at_create = os.listdir(kwargs["working_directory"])
        session = FakeSession(self, kwargs)
        self.sessions.append(session)
        return session

    async def delete_session(self, session_id):
        self.deleted.append(session_id)

    async def list_models(self):
        return [SimpleNamespace(id="auto", name="Auto", billing=SimpleNamespace(multiplier=1.0), policy=SimpleNamespace(state="enabled"))]


def serve(*clients):
    """Pabrik klien untuk CopilotText: klien dipakai berurutan, yang terakhir dipakai berulang."""
    queue = list(clients)

    def factory(workdir):
        client = queue.pop(0) if len(queue) > 1 else queue[0]
        client.workdir = workdir
        return client

    return factory


@pytest.fixture(autouse=True)
def tutup_backend():
    """Menutup thread dan klien setiap backend yang dibuat uji, apa pun hasilnya."""
    created = []
    original = CopilotText.__init__

    def tracking(self, *args, **kwargs):
        original(self, *args, **kwargs)
        created.append(self)

    CopilotText.__init__ = tracking
    yield
    CopilotText.__init__ = original
    for item in created:
        item.close()


@pytest.fixture
def config(settings):
    return replace(settings, llm_mode="copilot", llm_model="auto", request_timeout=5)


def build(config, *clients):
    backend = CopilotText(config, serve(*clients))
    return LLM(config, copilot=backend), backend


# ---------- isolasi sesi ----------
def test_sesi_tanpa_alat_menolak_izin_dan_terisolasi(config):
    client = FakeClient()
    llm, backend = build(config, client)
    assert llm.json("Sistem uji.", "DATA: Kopi Senja", Hasil).nilai == 3
    backend.drain()
    session = client.sessions[0]
    kwargs = session.kwargs
    assert kwargs["available_tools"] == [] and kwargs["model"] == "auto"
    assert kwargs["enable_config_discovery"] is False and kwargs["infinite_sessions"] == {"enabled": False} and kwargs["streaming"] is False
    # Server MCP bawaan dimatikan: sesi tanpa alat tidak perlu menunggunya menyala.
    assert kwargs["disabled_mcp_servers"] == ["github-mcp-server"]
    assert kwargs["system_message"]["mode"] == "append"
    content = kwargs["system_message"]["content"]
    assert "Sistem uji." in content and "satu objek JSON valid" in content and "jangan memakai alat" in content
    # Direktori kerja berupa folder kosong sementara, bukan folder proyek ini.
    assert kwargs["working_directory"] == client.workdir and client.workdir_files_at_create == []
    assert Path(client.workdir).resolve() != Path.cwd().resolve()
    assert kwargs["on_permission_request"](SimpleNamespace(), {}).kind == "reject"
    assert client.prompts == [("DATA: Kopi Senja", 5)]
    assert session.disconnected and client.deleted == [kwargs["session_id"]]


def test_pembersihan_sesi_tidak_menahan_balasan(config):
    client = FakeClient(disconnect_delay=0.4)
    llm, backend = build(config, client)
    started = time.monotonic()
    assert llm.json("s", "u", Hasil).nilai == 3
    assert time.monotonic() - started < 0.35 and not client.sessions[0].disconnected
    backend.drain()
    assert client.sessions[0].disconnected and len(client.deleted) == 1


def test_penutupan_menunggu_pembersihan_sesi_yang_tertunda(config):
    client = FakeClient(disconnect_delay=0.2)
    llm, backend = build(config, client)
    llm.json("s", "u", Hasil)
    llm.close()
    assert client.sessions[0].disconnected and len(client.deleted) == 1 and client.stopped == 1


def test_lampiran_gambar_dikirim_inline_tanpa_berkas(config):
    client = FakeClient()
    llm, _ = build(config, client)
    assert llm.json("s", "u", Hasil, images=[b"\x89PNG-uji"]).nilai == 3
    assert client.attachments == [[{"type": "blob", "data": base64.b64encode(b"\x89PNG-uji").decode(),
                                    "mimeType": "image/png", "displayName": "gambar1.png"}]]
    llm.json("s", "u", Hasil)
    assert client.attachments[-1] is None


def test_model_kosong_memakai_model_bawaan_copilot(config):
    client = FakeClient()
    llm, _ = build(replace(config, llm_model=""), client)
    llm.json("s", "u", Hasil)
    assert client.sessions[0].kwargs["model"] is None


def test_balasan_berpagar_kode_dan_teks_tambahan_tetap_dibaca(config):
    llm, _ = build(config, FakeClient(default="Berikut hasilnya:\n```json\n{\"nilai\": 7}\n```\nSemoga membantu."))
    assert llm.json("s", "u", Hasil).nilai == 7


def test_balasan_bukan_json_diulang_lalu_gagal(config):
    client = FakeClient(default="ini bukan json")
    llm, backend = build(config, client)
    with pytest.raises(ModelError, match="Model bahasa tidak tersedia"):
        llm.json("s", "u", Hasil)
    backend.drain()
    assert len(client.prompts) == 3 and len(client.deleted) == 3


def test_balasan_valid_setelah_percobaan_ulang(config):
    client = FakeClient(script=["maaf, tidak bisa", '{"nilai": 4}'])
    llm, _ = build(config, client)
    assert llm.json("s", "u", Hasil).nilai == 4 and len(client.prompts) == 2


def test_json_tidak_sesuai_skema_diulang(config):
    client = FakeClient(script=['{"nilai": "bukan angka"}', '{"nilai": 9}'])
    llm, _ = build(config, client)
    assert llm.json("s", "u", Hasil).nilai == 9 and len(client.prompts) == 2


def test_mode_mock_tidak_memanggil_copilot(settings):
    with pytest.raises(ModelError, match="mock"):
        LLM(settings).json("s", "u", Hasil)


# ---------- login, galat, dan pemulihan ----------
def test_belum_login_gagal_dengan_petunjuk_lalu_pulih_setelah_login(config):
    client = FakeClient(authenticated=False)
    llm, _ = build(config, client)
    with pytest.raises(ModelError, match="belum login") as error:
        llm.json("s", "u", Hasil)
    assert "COPILOT_GITHUB_TOKEN" in str(error.value)
    assert client.sessions == [] and client.prompts == [] and client.stopped == 1 and client.started == 1
    client.authenticated = True
    assert llm.json("s", "u", Hasil).nilai == 3 and client.started == 2


def test_sdk_tidak_terpasang_memberi_petunjuk(config, monkeypatch):
    monkeypatch.setitem(sys.modules, "copilot", None)
    with pytest.raises(ModelError) as error:
        backend_module._sdk_client("folder")
    assert str(error.value) == NOT_INSTALLED and "uv run --extra copilot" in NOT_INSTALLED


@pytest.mark.parametrize("message,expected", [
    ("Session error: Rate limit exceeded (429)", "Kuota atau batas laju"),
    ("Session error: you have run out of AI credits", "Kuota atau batas laju"),
    ("Session error: 401 Unauthorized", "belum login"),
    ("Session error: Authentication failed for this request", "belum login"),
    ("Session error: Model 'xyz' not found", "tidak tersedia untuk akun Anda"),
    ("Session error: Forbidden by organization policy", "belum boleh memakai Copilot"),
    ("Session error: sesuatu yang aneh", "Layanan Copilot gagal (Exception)"),
])
def test_galat_sesi_dipetakan_dan_tidak_diulang(config, message, expected):
    client = FakeClient(script=[Exception(message)])
    llm, backend = build(config, client)
    with pytest.raises(ModelError) as error:
        llm.json("s", "u", Hasil)
    backend.drain()
    assert expected in str(error.value) and message not in str(error.value)
    assert len(client.prompts) == 1
    assert client.deleted and client.sessions[0].disconnected


def test_pesan_model_menyebut_nama_model():
    assert 'Model "gpt-x"' in str(explain(Exception("model not available"), "gpt-x"))
    assert 'Model "bawaan"' in str(explain(Exception("model not available"), ""))


def test_batas_waktu_menghentikan_sesi(config):
    client = FakeClient(default="hang")
    llm, backend = build(replace(config, request_timeout=1), client)
    with pytest.raises(ModelError, match="tidak merespons dalam 1 detik"):
        llm.json("s", "u", Hasil)
    backend.drain()
    assert client.sessions[0].aborted and client.sessions[0].disconnected and client.deleted


def test_koneksi_terputus_memulai_ulang_klien(config):
    rusak, sehat = FakeClient(fail_create=ConnectionResetError("putus")), FakeClient()
    llm, _ = build(config, rusak, sehat)
    with pytest.raises(ModelError, match="Layanan Copilot gagal"):
        llm.json("s", "u", Hasil)
    assert rusak.stopped == 1
    assert llm.json("s", "u", Hasil).nilai == 3 and sehat.started == 1 and rusak.started == 1


def test_galat_biasa_tidak_mematikan_klien_bersama(config):
    client = FakeClient(script=[Exception("Session error: 429")])
    llm, _ = build(config, client)
    with pytest.raises(ModelError):
        llm.json("s", "u", Hasil)
    assert llm.json("s", "u", Hasil).nilai == 3 and client.started == 1 and client.stopped == 0


# ---------- konkurensi dan siklus hidup ----------
def test_banyak_thread_berbagi_satu_klien_dengan_batas_paralel(config):
    client = FakeClient(delay=0.2)
    llm, backend = build(config, client)
    results, errors = [], []

    def worker():
        try:
            results.append(llm.json("s", "u", Hasil).nilai)
        except Exception as error:  # noqa: BLE001
            errors.append(error)

    threads = [threading.Thread(target=worker) for _ in range(2 * MAX_PARALLEL)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    backend.drain()
    assert not errors and results == [3] * (2 * MAX_PARALLEL)
    assert client.started == 1 and client.peak == MAX_PARALLEL and len(client.deleted) == 2 * MAX_PARALLEL


def test_antrean_slot_tidak_dihitung_dalam_batas_waktu_permintaan(config, monkeypatch):
    # Tiga gelombang permintaan 0,6 detik: gelombang terakhir menunggu slot 1,2 detik, melebihi batas waktu 1 detik per permintaan.
    monkeypatch.setattr("app.core.copilot_backend.GRACE_SECONDS", 0)
    client = FakeClient(delay=0.6)
    llm, backend = build(replace(config, request_timeout=1), client)
    results, errors = [], []

    def worker():
        try:
            results.append(llm.json("s", "u", Hasil).nilai)
        except Exception as error:  # noqa: BLE001
            errors.append(error)

    threads = [threading.Thread(target=worker) for _ in range(3 * MAX_PARALLEL)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    backend.drain()
    assert not errors and results == [3] * (3 * MAX_PARALLEL)


def test_close_membersihkan_dan_dapat_dipakai_lagi(config):
    client = FakeClient()
    llm, backend = build(config, client)
    llm.json("s", "u", Hasil)
    workdir, thread = Path(client.workdir), backend._thread
    assert workdir.exists() and thread.is_alive()
    llm.close()
    llm.close()
    assert client.stopped == 1 and not workdir.exists() and not thread.is_alive()
    assert llm.json("s", "u", Hasil).nilai == 3 and client.started == 2 and Path(client.workdir).exists()


def test_warm_up_memeriksa_login(config):
    llm, _ = build(config, FakeClient())
    llm.warm_up()
    with pytest.raises(ModelError, match="belum login"):
        build(config, FakeClient(authenticated=False))[0].warm_up()


def test_runtime_tidak_mewarisi_kunci_api_lain(config, monkeypatch):
    seen = {}

    class SpyClient:
        def __init__(self, **kwargs):
            seen.update(kwargs)

    monkeypatch.setattr("copilot.CopilotClient", SpyClient)
    monkeypatch.setenv("LLM_API_KEY", "kunci-llm")
    monkeypatch.setenv("IMAGE_API_KEY", "kunci-gambar")
    monkeypatch.setenv("COPILOT_GITHUB_TOKEN", "token-copilot")
    backend_module._sdk_client("folder-uji")
    assert "LLM_API_KEY" not in seen["env"] and "IMAGE_API_KEY" not in seen["env"]
    assert "COPILOT_GITHUB_TOKEN" not in seen["env"] and "PATH" in seen["env"]
    assert seen["working_directory"] == "folder-uji" and seen["log_level"] == "error"
    assert seen["github_token"] == "token-copilot"


@pytest.mark.parametrize("nilai", ["", "   "])
def test_token_kosong_tidak_menutupi_login_tersimpan(monkeypatch, nilai):
    seen = {}

    class SpyClient:
        def __init__(self, **kwargs):
            seen.update(kwargs)

    monkeypatch.setattr("copilot.CopilotClient", SpyClient)
    for name in ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"):
        monkeypatch.setenv(name, nilai)
    backend_module._sdk_client("folder-uji")
    assert seen["github_token"] is None
    assert not {"COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"} & set(seen["env"])


# ---------- konfigurasi dan antarmuka ----------
def test_pengaturan_copilot(settings, monkeypatch):
    assert Settings(llm_mode="copilot").llm_model == ""
    with pytest.raises(ValueError, match="LLM_MODE"):
        Settings(llm_mode="gemini")
    with pytest.raises(ValueError, match="IMAGE_MODE"):
        Settings(image_mode="copilot")
    monkeypatch.setenv("LLM_MODE", "copilot")
    assert Settings.from_env().llm_mode == "copilot"
    real = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec", lambda name, *a, **k: None if name == "copilot" else real(name, *a, **k))
    with pytest.raises(ValueError, match="uv run --extra copilot"):
        Settings.from_env()


def test_keterangan_model_bahasa_pada_banner():
    assert language_model_detail(Settings()) == ""
    assert language_model_detail(Settings(llm_mode="copilot", llm_model="auto")) == " (auto)"
    assert language_model_detail(Settings(llm_mode="copilot")) == " (model bawaan Copilot)"
    detail = language_model_detail(Settings(llm_mode="openai_compatible", llm_model="m", llm_base_url="https://api.contoh.id/v1"))
    assert detail == " (m @ api.contoh.id)"


def test_pemanasan_yang_gagal_tidak_melempar():
    class Rusak:
        def warm_up(self):
            raise ModelError("belum login")

    warm_up_language_model(Rusak())


def test_lifespan_menyalakan_dan_menutup_copilot(config):
    client = FakeClient()
    orch = Orchestrator(config, llm=LLM(config, copilot=CopilotText(config, serve(client))))
    with TestClient(create_app(config, orch)) as http:
        assert http.get("/api/status").json()["model_bahasa"] == "copilot"
        deadline = time.monotonic() + 5
        while client.started == 0 and time.monotonic() < deadline:
            time.sleep(0.02)
        assert client.started == 1
    assert client.stopped == 1


def test_diagnostik_menampilkan_login_model_dan_uji_panggilan(config, monkeypatch, capsys):
    client = FakeClient(default='{"pesan": "halo dari Copilot"}')
    original = CopilotText
    monkeypatch.setattr(backend_module, "CopilotText", lambda settings: original(settings, serve(client)))
    assert backend_module.main(["--tes"]) == 0
    out = capsys.readouterr().out
    assert "Login Copilot: pengguna-uji" in out and "auto | Auto | x1 | enabled" in out
    assert "Uji panggilan teks berhasil: halo dari Copilot" in out and client.stopped == 1


def test_diagnostik_menampilkan_harga_token_dan_kuota(config, monkeypatch, capsys):
    prices = SimpleNamespace(input_price=200.0, output_price=1000.0)

    class KlienKuota(FakeClient):
        async def list_models(self):
            return [SimpleNamespace(id="m1", name="Model Satu", billing=SimpleNamespace(multiplier=None, token_prices=prices),
                                    policy=SimpleNamespace(state="enabled"))]

    async def get_quota(request):
        item = SimpleNamespace(entitlement_requests=500000, used_requests=11500, remaining_percentage=97.7,
                               is_unlimited_entitlement=False, reset_date="2026-11-01T00:00:00Z")
        bebas = SimpleNamespace(entitlement_requests=0, used_requests=0, remaining_percentage=100.0,
                                is_unlimited_entitlement=True, reset_date=None)
        return SimpleNamespace(quota_snapshots={"premium_interactions": item, "chat": bebas})

    client = KlienKuota()
    client.rpc = SimpleNamespace(account=SimpleNamespace(get_quota=get_quota))
    original = CopilotText
    monkeypatch.setattr(backend_module, "CopilotText", lambda settings: original(settings, serve(client)))
    assert backend_module.main([]) == 0
    out = capsys.readouterr().out
    assert "m1 | Model Satu | 200/1000 | enabled" in out
    assert "Kuota premium_interactions: terpakai 11500 dari 500000 (sisa 97.7%), reset 2026-11-01" in out
    assert "Kuota chat: tanpa batas" in out


def test_diagnostik_melaporkan_belum_login(config, monkeypatch, capsys):
    client = FakeClient(authenticated=False)
    original = CopilotText
    monkeypatch.setattr(backend_module, "CopilotText", lambda settings: original(settings, serve(client)))
    assert backend_module.main([]) == 1
    assert "belum login" in capsys.readouterr().err


# ---------- alur proyek ----------
def peran_panggilan(client):
    """Peran tiap panggilan Copilot, menurut isi instruksi sistem sesinya (berurutan menurut waktu pembuatan sesi)."""
    return [role_of(session.kwargs["system_message"]["content"]) for session in client.sessions]


def parse_data(prompt):
    return json.loads(prompt.removeprefix("DATA:\n"))


def test_orchestrator_menjalankan_wawancara_arahan_strategi_dan_simbol_lewat_copilot(config):
    client = FakeClient(default=jawab)
    llm, _ = build(config, client)
    orch = Orchestrator(config, llm=llm)
    state = interview(orch)
    assert state["status"] == "memilih_konsep" and len(state["konsep"]) == 4 and state["profil"]["nama_usaha"] == "Kopi Senja"
    assert state["strategi"]["tagline"] == ["Satu dua", "Tiga empat", "Lima enam"]
    assert [item["deskripsi"] for item in state["arah"]][0].endswith("dari Copilot.")
    peran = peran_panggilan(client)
    # Tiga giliran wawancara, satu rencana Orchestrator, satu strategi, satu rancangan konsep logo, empat simbol, empat tinjauan visual,
    # dan satu presentasi.
    assert Counter(peran) == {"wawancara": 3, "rencana": 1, "strategi": 1, "rancangan": 1, "simbol": 4, "tinjauan": 4, "presentasi": 1}
    assert peran[:3] == ["wawancara"] * 3 and peran[3:6] == ["rencana", "strategi", "rancangan"] and peran[-1] == "presentasi"
    assert all(session.kwargs["available_tools"] == [] for session in client.sessions)
    # Hanya tinjauan visual dan presentasi konsep yang melampirkan gambar (lampiran inline PNG, bukan berkas): satu logo per
    # tinjauan, dan satu lembar 2x2 berisi keempat konsep pada presentasi.
    sizes = {}
    for session, attachments in zip(client.sessions, client.attachments):
        content = session.kwargs["system_message"]["content"]
        if "Anda Art Director" in content or "TUGAS: PRESENTASI KONSEP" in content:
            assert [(item["type"], item["mimeType"]) for item in attachments] == [("blob", "image/png")]
            assert base64.b64decode(attachments[0]["data"]).startswith(b"\x89PNG")
            sizes.setdefault(role_of(content), set()).add(Image.open(io.BytesIO(base64.b64decode(attachments[0]["data"]))).size)
        else:
            assert attachments is None
    assert sizes["presentasi"] == {(960, 960)} and {width for width, _ in sizes["tinjauan"]} == {1024}
    plan = next(parse_data(prompt) for (prompt, _), item in zip(client.prompts, peran_panggilan(client)) if item == "rancangan")
    assert plan["arahan_orchestrator"]["untuk_anda"] == "Pakai objek cangkir atau biji kopi yang sederhana."
    symbols = [parse_data(prompt) for (prompt, _), item in zip(client.prompts, peran_panggilan(client)) if item == "simbol"]
    assert sorted(item["gaya"] for item in symbols) == sorted(d["id"] for d in state["arah"])
    # Setiap simbol menggambar objek rancangannya sendiri; arahan Orchestrator sudah dipakai pada rancangan konsep.
    assert all("arahan_orchestrator" not in item and item["konsep"]["subjek"] and len(item["konsep_lain"]) == 3 for item in symbols)
    assert [c["sumber_simbol"] for c in state["konsep"]] == ["ai"] * 4
    assert state["orkestrator"]["arahan"]["strategist"] and state["orkestrator"]["rekomendasi"] == "k2"
    shown = orch.view(state)["konsep"][0]
    assert shown["sumber_simbol"] == "ai" and "glyph" not in shown and "spec" not in shown


def test_belum_login_menghentikan_wawancara_tanpa_mengubah_proyek_lalu_pulih(config):
    client = FakeClient(authenticated=False, default=jawab)
    llm, _ = build(config, client)
    orch = Orchestrator(config, llm=llm)
    pid = orch.create()["id"]
    with pytest.raises(ModelError, match="belum login"):
        orch.chat(pid, "Kopi Senja")
    stored = orch.get(pid)
    assert stored["status"] == "wawancara" and stored["wawancara"]["indeks"] == 0 and len(stored["wawancara"]["riwayat"]) == 1
    client.authenticated = True
    assert orch.chat(pid, "Kopi Senja")["wawancara"]["indeks"] == 1


def test_kegagalan_strategi_menjadi_langkah_gagal_yang_bisa_diulang_tanpa_mengulang_rencana(config):
    client = FakeClient(default=lambda system, prompt: "bukan json" if "Brand Strategist berpengalaman" in system else jawab(system, prompt))
    llm, _ = build(config, client)
    orch = Orchestrator(config, llm=llm)
    state = interview(orch)
    assert state["status"] == "perlu_tindakan" and state["kesalahan"]["agent"] == "Brand Strategist Agent"
    assert state["langkah"]["strategist"]["status"] == "gagal" and state["orkestrator"]["arahan"]
    client.default = jawab
    assert orch.retry(state["id"])["status"] == "memilih_konsep"
    assert peran_panggilan(client).count("rencana") == 1


def test_kegagalan_semua_simbol_menghentikan_logo_designer_dan_dapat_diulang(config):
    client = FakeClient(default=lambda system, prompt: json.dumps(STRATEGY) if "SIMBOL (ikon)" in system else jawab(system, prompt))
    llm, _ = build(config, client)
    orch = Orchestrator(config, llm=llm)
    state = interview(orch)
    assert state["status"] == "perlu_tindakan" and state["kesalahan"]["agent"] == "Logo Designer Agent"
    assert state["strategi"] and state["konsep"] is None
    assert [state["langkah"][key]["status"] for key in ("strategist", "logo_designer")] == ["selesai", "gagal"]
    client.default = jawab
    state = orch.retry(state["id"])
    assert state["status"] == "memilih_konsep" and [c["sumber_simbol"] for c in state["konsep"]] == ["ai"] * 4
