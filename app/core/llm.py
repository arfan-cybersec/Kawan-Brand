import base64
import io
import json
import logging
import re
import time
from urllib.parse import urlparse

import httpx
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, ValidationError

from app.core import activity
from app.core.config import Settings


MAX_IMAGE_BYTES = 12_000_000
MAX_IMAGE_PIXELS = 4096 * 4096
logger = logging.getLogger("studio")


class ModelError(RuntimeError):
    """Kegagalan layanan model. Pesan aman ditampilkan kepada pengguna."""


def parse_json_object(content: object, schema: type[BaseModel]) -> BaseModel:
    """Mengambil objek JSON dari balasan model, lalu memvalidasinya dengan skema."""
    if not isinstance(content, str):
        raise ValueError("Konten model bukan teks.")
    match = re.search(r"\{.*\}", content, re.S)
    if not match:
        raise ValueError("Model tidak mengembalikan JSON.")
    try:
        return schema.model_validate(json.loads(match.group(0)))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ValueError("JSON model tidak sesuai skema.") from exc


def user_content(text: str, images: list[bytes] | None) -> str | list[dict]:
    """Isi pesan pengguna: teks saja, atau teks disertai gambar PNG pada format penglihatan API chat."""
    if not images:
        return text
    parts: list[dict] = [{"type": "text", "text": text}]
    for data in images:
        parts.append({"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(data).decode()}})
    return parts


IMAGE_HINTS = {
    400: ("Permintaan ditolak penyedia (parameter tidak dikenal atau prompt ditolak filter keamanan). Periksa IMAGE_MODEL, IMAGE_SIZE, "
          "dan IMAGE_QUALITY; kosongkan IMAGE_RESPONSE_FORMAT untuk model GPT Image."),
    401: "Kunci ditolak. IMAGE_API_KEY harus kunci API penyedia gambar (mis. OpenAI), bukan token GitHub atau login Copilot.",
    403: ("Akses ditolak. Model GPT Image OpenAI biasanya mengharuskan verifikasi organisasi di platform.openai.com, "
          "atau kunci ini tidak berhak memakai model tersebut."),
    404: "Model atau alamat tidak ditemukan. Periksa IMAGE_MODEL dan IMAGE_BASE_URL.",
    429: "Batas laju atau kuota penyedia tercapai. Tunggu sebentar, lalu periksa saldo dan batas akun di penyedia.",
}


def _retry(settings: Settings, label: str, call, hints: dict[int, str] | None = None):
    """Mengulang panggilan yang gagal sementara. hints: petunjuk tambahan menurut kode HTTP terakhir; teksnya tetap dan tidak memuat isi galat penyedia."""
    delay = settings.retry_base_seconds
    last = "kesalahan tidak diketahui"
    status = None
    for attempt in range(settings.retry_count + 1):
        try:
            return call()
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
            last = type(exc).__name__
            status = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else None
            if status in {400, 401, 403, 404, 422}:
                last = f"HTTP {status}"
                break
            logger.warning("%s gagal pada percobaan %s: %s", label, attempt + 1, last)
            if attempt < settings.retry_count:
                time.sleep(delay * 2 ** attempt)
    hint = (hints or {}).get(status)
    raise ModelError(f"{label} tidak tersedia ({last}). Periksa konfigurasi lalu coba lagi." + (f" {hint}" if hint else ""))


class LLM:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None, copilot=None):
        self.settings = settings
        self.transport = transport
        self._copilot = copilot
        if self._copilot is None and settings.llm_mode == "copilot":
            from app.core.copilot_backend import CopilotText
            self._copilot = CopilotText(settings)

    @property
    def mock(self) -> bool:
        return self.settings.llm_mode == "mock"

    def json(self, system: str, user: str, schema: type[BaseModel], images: list[bytes] | None = None) -> BaseModel:
        """Satu panggilan model bahasa yang mengembalikan objek JSON tervalidasi. images: gambar PNG yang ikut dikirim (model penglihatan).

        Bila dipanggil di dalam cakupan aktivitas agent, awal dan akhir panggilan dicatat ke jejak proyek untuk kantor agent.
        """
        if self.mock:
            raise ModelError("Mode mock tidak memanggil model bahasa.")
        try:
            activity.check_stop()
        except activity.Stopped as error:
            raise ModelError(str(error)) from error
        number = activity.started(schema)
        began = time.monotonic()
        try:
            result = self._json(system, user, schema, images)
        except Exception:
            activity.finished(number, schema, time.monotonic() - began, failed=True)
            raise
        activity.finished(number, schema, time.monotonic() - began, result)
        return result

    def _json(self, system: str, user: str, schema: type[BaseModel], images: list[bytes] | None) -> BaseModel:
        if self.settings.llm_mode == "copilot":
            return self._copilot_json(system, user, schema, images)
        headers = {"Authorization": f"Bearer {self.settings.llm_api_key}"} if self.settings.llm_api_key else {}
        body = {
            "model": self.settings.llm_model,
            "messages": [
                {"role": "system", "content": system + " Balas hanya dengan satu objek JSON valid."},
                {"role": "user", "content": user_content(user, images)},
            ],
        }
        if self.settings.llm_temperature is not None:
            body["temperature"] = self.settings.llm_temperature

        def call() -> BaseModel:
            with httpx.Client(timeout=self.settings.request_timeout, transport=self.transport) as client:
                response = client.post(self.settings.llm_base_url.rstrip("/") + "/chat/completions",
                                       headers=headers, json=body)
                response.raise_for_status()
                content = response.json()["choices"][0]["message"]["content"]
            return parse_json_object(content, schema)

        return _retry(self.settings, "Model bahasa", call)

    def _copilot_json(self, system: str, user: str, schema: type[BaseModel], images: list[bytes] | None = None) -> BaseModel:
        def call() -> BaseModel:
            reply = self._copilot.complete(system + " Balas hanya dengan satu objek JSON valid.", user, images)
            return parse_json_object(reply, schema)

        # ModelError dari backend (login, kuota, model) tidak diulang; hanya balasan yang bukan JSON valid.
        return _retry(self.settings, "Model bahasa", call)

    def warm_up(self) -> None:
        """Menyiapkan layanan model lebih awal bila perlu (hanya mode copilot)."""
        if self._copilot is not None:
            self._copilot.warm_up()

    def close(self) -> None:
        if self._copilot is not None:
            self._copilot.close()


class ImageClient:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        self.settings = settings
        self.transport = transport

    @property
    def mock(self) -> bool:
        return self.settings.image_mode == "mock"

    def generate(self, prompt: str) -> bytes:
        if self.mock:
            raise ModelError("Mode mock tidak memanggil model gambar.")
        try:
            activity.check_stop()
        except activity.Stopped as error:
            raise ModelError(str(error)) from error
        base = self.settings.image_base_url.rstrip("/")
        headers = {"Authorization": f"Bearer {self.settings.image_api_key}"} if self.settings.image_api_key else {}
        body = {"model": self.settings.image_model, "prompt": prompt[:3800],
                "size": self.settings.image_size, "n": 1}
        if self.settings.image_quality:
            body["quality"] = self.settings.image_quality
        if self.settings.image_response_format:
            body["response_format"] = self.settings.image_response_format

        def call() -> bytes:
            with httpx.Client(timeout=self.settings.request_timeout, transport=self.transport) as client:
                response = client.post(base + "/images/generations", headers=headers, json=body)
                response.raise_for_status()
                item = response.json()["data"][0]
                if item.get("b64_json"):
                    raw = base64.b64decode(item["b64_json"], validate=True)
                elif item.get("url") and urlparse(item["url"]).netloc == urlparse(base).netloc:
                    download = client.get(item["url"])
                    download.raise_for_status()
                    raw = download.content
                else:
                    raise ValueError("Respons gambar tidak berisi data yang dapat dipakai.")
            return normalize_image(raw)

        return _retry(self.settings, "Model gambar", call, IMAGE_HINTS)


def normalize_image(raw: bytes) -> bytes:
    """Memastikan data benar-benar gambar yang wajar, lalu menyimpannya sebagai PNG."""
    if len(raw) > MAX_IMAGE_BYTES:
        raise ValueError("Gambar terlalu besar.")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ValueError("Dimensi gambar terlalu besar.")
            output = io.BytesIO()
            image.convert("RGBA").save(output, "PNG")
            return output.getvalue()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Data bukan gambar yang valid.") from exc
