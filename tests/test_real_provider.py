"""Uji integrasi melawan server HTTP lokal sungguhan yang meniru API OpenAI.

Berbeda dengan transport tiruan, pengujian ini melewati tumpukan jaringan httpx yang sebenarnya:
koneksi TCP, header Authorization, penggabungan URL dasar, dan penguraian respons.
"""
import base64
import io
import json
import threading
import zipfile
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from PIL import Image, ImageDraw

from app.agents.orchestrator import Orchestrator
from app.core.config import Settings
from app.core.llm import ModelError
from tests.helpers import ANSWERS, interview, model_reply, role_of

KEY = "kunci-uji-lokal-123"
STYLES = ("minimalis", "playful", "premium", "tradisional")


def logo_png() -> bytes:
    image = Image.new("RGB", (512, 512), "white")
    draw = ImageDraw.Draw(image)
    draw.ellipse((96, 96, 416, 416), fill=(30, 90, 160))
    draw.rectangle((220, 220, 292, 292), fill="white")
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code: int, data: dict | bytes, content_type: str = "application/json") -> None:
        payload = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        self.server.calls.append({"path": self.path, "auth": self.headers.get("Authorization"), "body": None})
        if self.path == "/files/logo.png":
            self._send(200, logo_png(), "image/png")
        else:
            self._send(404, {"error": "tidak ada"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append({"path": self.path, "auth": self.headers.get("Authorization"), "body": body})
        if self.headers.get("Authorization") != f"Bearer {KEY}":
            return self._send(401, {"error": {"message": "kunci salah"}})
        with self.server.lock:
            failing = self.server.failures.get(self.path, 0) > 0
            if failing:
                self.server.failures[self.path] -= 1
        if failing:
            return self._send(500, {"error": {"message": "gangguan sementara"}})
        if self.path == "/v1/chat/completions":
            system, user = body["messages"][0]["content"], body["messages"][1]["content"]
            role = role_of(system)
            with self.server.lock:
                role_failing = self.server.role_failures.get(role, 0) > 0
                if role_failing:
                    self.server.role_failures[role] -= 1
            if role_failing:
                return self._send(500, {"error": {"message": "gangguan sementara"}})
            replies = {
                "strategi": {
                    "positioning": "Posisi merek yang jelas dari model nyata.", "nilai": ["Satu", "Dua", "Tiga"],
                    "karakter": ["Hangat", "Jujur", "Ramah"], "gaya_bahasa": "Ringkas dan hangat.",
                    "tagline": ["Tagline dari model", "Pilihan kedua", "Pilihan ketiga"],
                    "arah": [{"id": style, "deskripsi": f"Deskripsi {style} dari model.", "alasan": "Alasan dari model."}
                             for style in STYLES]},
                "rencana_revisi": {"penyesuaian": {"warmth": 1, "font": "serif"}, "prompt_tambahan": "warmer tones"},
            }
            reply = replies.get(role) or model_reply(system, user)
            return self._send(200, {"choices": [{"message": {"content": json.dumps(reply)}}]})
        if self.path == "/v1/images/generations":
            if self.server.url_mode:
                return self._send(200, {"data": [{"url": f"http://127.0.0.1:{self.server.server_port}/files/logo.png"}]})
            return self._send(200, {"data": [{"b64_json": base64.b64encode(logo_png()).decode()}]})
        self._send(404, {"error": "tidak ada"})


@pytest.fixture(scope="module")
def provider():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.calls, server.url_mode, server.failures, server.lock = [], False, {}, threading.Lock()
    server.role_failures = {}
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture
def real_settings(provider, tmp_path):
    provider.calls.clear()
    provider.failures.clear()
    provider.role_failures.clear()
    provider.url_mode = False
    base = f"http://127.0.0.1:{provider.server_port}/v1"
    return Settings(
        data_dir=tmp_path / "runtime", retry_base_seconds=0, llm_mode="openai_compatible", llm_model="model-teks-uji",
        llm_base_url=base, llm_api_key=KEY, image_mode="openai_compatible", image_model="model-gambar-uji",
        image_base_url=base, image_api_key=KEY, max_image_calls=12,
    )


def paths(provider, path):
    return [call for call in provider.calls if call["path"] == path]


def test_alur_penuh_melalui_http_sungguhan(provider, real_settings):
    orch = Orchestrator(real_settings)
    state = interview(orch)
    pid = state["id"]
    assert state["status"] == "memilih_konsep" and state["mode"] == {"model_bahasa": "openai_compatible", "model_gambar": "openai_compatible"}
    assert state["strategi"]["tagline"] == ["Tagline dari model", "Pilihan kedua", "Pilihan ketiga"]
    assert [d["id"] for d in state["arah"]] == list(STYLES)
    assert all(d["deskripsi"] == f"Deskripsi {d['id']} dari model." for d in state["arah"])
    # Tiga giliran wawancara (satu per data wajib), satu rencana Orchestrator, satu strategi (strategi dan teks keempat arah datang
    # bersamaan), satu rancangan konsep logo, dan satu presentasi konsep; keempat gambar logo dibuat model gambar.
    assert len(paths(provider, "/v1/chat/completions")) == 7 and len(paths(provider, "/v1/images/generations")) == 4

    state = orch.select_concept(pid, "k2")
    assert state["status"] == "selesai" and state["panggilan_gambar"] == 5
    assert state["qc"]["pemeriksaan"][0]["status"] == "manual"
    # Memilih konsep menambah satu salinan panduan dan satu pesan pengiriman.
    assert len(paths(provider, "/v1/images/generations")) == 5 and len(paths(provider, "/v1/chat/completions")) == 9
    package = zipfile.ZipFile(io.BytesIO(orch.package(pid)))
    assert all(KEY.encode() not in package.read(name) for name in package.namelist() if name.endswith((".txt", ".json")))

    state = orch.revise(pid, "k1", "lebih hangat dan klasik")
    concept = next(c for c in state["konsep"] if c["id"] == "k1")
    assert concept["versi"] == 2 and "warmer tones" in concept["prompt"] and state["panggilan_gambar"] == 6
    assert len(paths(provider, "/v1/images/generations")) == 6

    chats = paths(provider, "/v1/chat/completions")
    assert [role_of(call["body"]["messages"][0]["content"]) for call in chats] == [
        *["wawancara"] * 3, "rencana", "strategi", "rancangan", "presentasi", "salinan", "pengiriman", "rencana_revisi"]
    assert not any(word in call["body"]["messages"][0]["content"] for call in chats for word in ("Naming", "Creative Director"))
    assert chats[0]["body"]["messages"][1]["content"].startswith("DATA:") and "Kopi Senja" in chats[0]["body"]["messages"][1]["content"]
    assert all(call["auth"] == f"Bearer {KEY}" for call in provider.calls if call["path"].startswith("/v1/"))
    assert chats[0]["body"]["model"] == "model-teks-uji" and chats[0]["body"]["temperature"] == 0.4
    image = paths(provider, "/v1/images/generations")[0]["body"]
    assert image["model"] == "model-gambar-uji" and image["size"] == "1024x1024" and image["n"] == 1
    assert "quality" not in image and "response_format" not in image
    assert KEY not in json.dumps(orch.view(orch.get(pid))) and KEY not in json.dumps(orch.db.events(pid))
    assert KEY.encode() not in real_settings.database_path.read_bytes()


def test_kunci_salah_menolak_jawaban_dengan_pesan_aman_lalu_wawancara_berlanjut_setelah_diperbaiki(provider, real_settings):
    orch = Orchestrator(replace(real_settings, llm_api_key="kunci-salah-rahasia"))
    pid = orch.create()["id"]
    with pytest.raises(ModelError, match="HTTP 401"):
        orch.chat(pid, ANSWERS[0])
    stored = orch.get(pid)
    assert stored["status"] == "wawancara" and stored["wawancara"]["indeks"] == 0 and len(stored["wawancara"]["riwayat"]) == 1
    assert "kunci-salah-rahasia" not in json.dumps(stored) and "kunci-salah-rahasia" not in json.dumps(orch.db.events(pid))
    assert len(paths(provider, "/v1/chat/completions")) == 1 and not paths(provider, "/v1/images/generations")
    # Kunci diperbaiki dan server dinyalakan ulang: jawaban yang sama dikirim lagi, wawancara berlanjut sampai selesai.
    fixed = Orchestrator(real_settings)
    for answer in ANSWERS:
        state = fixed.chat(pid, answer)
    assert state["status"] == "memilih_konsep" and state["kesalahan"] is None
    assert state["strategi"]["tagline"][0] == "Tagline dari model" and len(state["konsep"]) == 4


def test_kunci_gambar_salah_menghentikan_logo_designer_tanpa_mengulang_strategi(provider, real_settings):
    orch = Orchestrator(replace(real_settings, image_api_key="kunci-gambar-salah"))
    state = interview(orch)
    pid = state["id"]
    assert state["status"] == "perlu_tindakan" and state["kesalahan"]["agent"] == "Logo Designer Agent"
    assert "Model gambar tidak tersedia (HTTP 401)" in state["kesalahan"]["pesan"]
    assert state["strategi"] and state["konsep"] is None
    assert [state["langkah"][key]["status"] for key in ("strategist", "logo_designer")] == ["selesai", "gagal"]
    assert "kunci-gambar-salah" not in json.dumps(state) and "kunci-gambar-salah" not in json.dumps(orch.db.events(pid))
    assert len(paths(provider, "/v1/chat/completions")) == 6
    state = Orchestrator(real_settings).retry(pid)
    assert state["status"] == "memilih_konsep" and len(state["konsep"]) == 4
    # Strategi dan rencana tidak diulang; langkah logo mengulang rancangan konsepnya, lalu presentasi konsep yang baru.
    assert len(paths(provider, "/v1/chat/completions")) == 8


def test_gangguan_sementara_diulang_otomatis_lalu_berhasil(provider, real_settings):
    provider.failures["/v1/chat/completions"] = 2
    state = interview(Orchestrator(real_settings))
    assert state["status"] == "memilih_konsep" and state["strategi"]["tagline"][0] == "Tagline dari model"
    assert len(paths(provider, "/v1/chat/completions")) == 9


def test_gangguan_berkepanjangan_pada_wawancara_menolak_jawaban_lalu_dapat_dikirim_lagi(provider, real_settings):
    provider.failures["/v1/chat/completions"] = 3
    orch = Orchestrator(real_settings)
    pid = orch.create()["id"]
    with pytest.raises(ModelError, match="Model bahasa tidak tersedia"):
        orch.chat(pid, ANSWERS[0])
    assert len(paths(provider, "/v1/chat/completions")) == 3 and KEY not in json.dumps(orch.get(pid))
    assert orch.chat(pid, ANSWERS[0])["wawancara"]["indeks"] == 1


def test_gangguan_berkepanjangan_pada_strategi_ditandai_gagal_lalu_dapat_dicoba_lagi(provider, real_settings):
    provider.role_failures["strategi"] = 3
    orch = Orchestrator(real_settings)
    state = interview(orch)
    assert state["status"] == "perlu_tindakan" and "Model bahasa tidak tersedia" in state["kesalahan"]["pesan"]
    assert state["kesalahan"]["agent"] == "Brand Strategist Agent" and state["orkestrator"]["arahan"]
    assert len(paths(provider, "/v1/chat/completions")) == 7 and KEY not in json.dumps(state)
    state = orch.retry(state["id"])
    # Rencana Orchestrator tidak diulang: hanya satu strategi, satu rancangan konsep, dan satu presentasi yang baru.
    assert state["status"] == "memilih_konsep" and len(paths(provider, "/v1/chat/completions")) == 10


def test_opsi_kualitas_dan_url_gambar_di_host_yang_sama(provider, real_settings):
    provider.url_mode = True
    orch = Orchestrator(replace(real_settings, image_quality="low", image_response_format="url", llm_temperature=None))
    state = interview(orch)
    assert state["status"] == "memilih_konsep" and all(c["mode"] == "raster" for c in state["konsep"])
    image = paths(provider, "/v1/images/generations")[0]["body"]
    assert image["quality"] == "low" and image["response_format"] == "url"
    assert "temperature" not in paths(provider, "/v1/chat/completions")[0]["body"]
    assert len(paths(provider, "/files/logo.png")) == 4 and all(c["auth"] is None for c in paths(provider, "/files/logo.png"))
