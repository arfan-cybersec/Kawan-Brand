import importlib.util
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError as exc:
        raise ValueError(f"{name} harus berupa bilangan bulat.") from exc


def env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError as exc:
        raise ValueError(f"{name} harus berupa angka.") from exc


def env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    value = raw.strip().lower()
    if value in {"1", "true", "ya", "on", "yes"}:
        return True
    if value in {"0", "false", "tidak", "off", "no"}:
        return False
    raise ValueError(f"{name} harus berupa 1 atau 0.")


def env_optional_float(name: str, default: float | None) -> float | None:
    """Variabel tidak ada: nilai bawaan. Variabel kosong: tidak dikirim ke model."""
    raw = os.getenv(name)
    if raw is None:
        return default
    if not raw.strip():
        return None
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} harus berupa angka atau dikosongkan.") from exc


@dataclass(frozen=True)
class Settings:
    data_dir: Path = PROJECT_ROOT / "runtime"
    host: str = "127.0.0.1"
    port: int = 8000
    llm_mode: str = "mock"
    llm_model: str = ""
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = field(default="", repr=False)
    llm_temperature: float | None = 0.4
    image_mode: str = "mock"
    image_model: str = ""
    image_base_url: str = "https://api.openai.com/v1"
    image_api_key: str = field(default="", repr=False)
    image_size: str = "1024x1024"
    image_quality: str = ""
    image_response_format: str = ""
    max_image_calls: int = 12
    max_revisions: int = 3
    # Batas "Ulangi langkah" dari kantor agent untuk langkah AI (Brand Strategist dan Logo Designer) per proyek.
    max_reruns: int = 3
    # Art Director berbasis model bahasa melihat logo yang sudah digambar dan memperbaikinya sekali bila ada cacat.
    logo_review: bool = True
    # Model bahasa merancang seluruh logo (simbol, susunan, dan font) tanpa templat lencana atau tata letak. Mati: memakai templat kode.
    # Dari .env bawaannya aktif (LOGO_FREE=1); nilai bawaan kelas ini mati agar konfigurasi yang dibuat langsung tetap memakai templat.
    logo_free: bool = False
    # Logo komposisi bebas disusun ulang oleh kode: simbol dari model, nama dengan huruf profesional dan proporsi tipografi tetap,
    # lalu ditinjau Art Director dengan rubrik studio identitas. Perlu LOGO_FREE. Dari .env bawaannya aktif (LOGO_PRO=1).
    logo_pro: bool = False
    # Model bahasa menerima gambar. Matikan untuk model hanya-teks: logo tidak lagi dikirim sebagai gambar (tinjauan visual ikut mati).
    llm_vision: bool = True
    request_timeout: float = 90.0
    retry_count: int = 2
    retry_base_seconds: float = 0.5

    def __post_init__(self) -> None:
        if self.llm_mode not in {"mock", "openai_compatible", "copilot"}:
            raise ValueError("LLM_MODE harus mock, openai_compatible, atau copilot.")
        if self.image_mode not in {"mock", "openai_compatible"}:
            raise ValueError("IMAGE_MODE harus mock atau openai_compatible.")
        if self.llm_mode == "openai_compatible" and not self.llm_model.strip():
            raise ValueError("LLM_MODEL wajib diisi untuk LLM_MODE=openai_compatible.")
        if self.image_mode == "openai_compatible" and not self.image_model.strip():
            raise ValueError("IMAGE_MODEL wajib diisi untuk IMAGE_MODE=openai_compatible.")
        for name, url in (("LLM_BASE_URL", self.llm_base_url), ("IMAGE_BASE_URL", self.image_base_url)):
            if not re.match(r"^https?://[^\s/]+", url):
                raise ValueError(f"{name} harus diawali http:// atau https://.")
        if self.llm_temperature is not None and not 0 <= self.llm_temperature <= 2:
            raise ValueError("LLM_TEMPERATURE harus antara 0 dan 2, atau dikosongkan agar tidak dikirim.")
        if self.image_response_format not in {"", "b64_json", "url"}:
            raise ValueError("IMAGE_RESPONSE_FORMAT harus kosong, b64_json, atau url.")
        if not re.fullmatch(r"[A-Za-z0-9_\-]{0,20}", self.image_quality):
            raise ValueError("IMAGE_QUALITY hanya boleh berisi huruf, angka, garis bawah, atau tanda hubung.")
        if not self.image_size.replace("x", "").isdigit() or self.image_size.count("x") != 1:
            raise ValueError("IMAGE_SIZE harus berformat LEBARxTINGGI, misalnya 1024x1024.")
        if self.max_image_calls < 0 or not 0 <= self.max_revisions <= 10:
            raise ValueError("MAX_IMAGE_CALLS minimal 0 dan MAX_REVISIONS antara 0 dan 10.")
        if not 0 <= self.max_reruns <= 10:
            raise ValueError("MAX_RERUNS harus antara 0 dan 10.")
        if self.retry_count != 2 or self.retry_base_seconds < 0 or self.request_timeout <= 0:
            raise ValueError("Retry harus 2 kali dengan jeda dan batas waktu yang valid.")
        if self.host not in LOOPBACK_HOSTS:
            raise ValueError(
                "Aplikasi belum memiliki autentikasi pengguna. Gunakan HOST lokal "
                "(127.0.0.1) atau pasang reverse proxy beraturan akses."
            )

    @property
    def database_path(self) -> Path:
        return self.data_dir / "studio.sqlite3"

    @property
    def projects_dir(self) -> Path:
        return self.data_dir / "projects"

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv(PROJECT_ROOT / ".env")
        settings = cls(
            data_dir=Path(os.getenv("DATA_DIR", str(PROJECT_ROOT / "runtime"))),
            host=os.getenv("HOST", "127.0.0.1"),
            port=env_int("PORT", 8000),
            llm_mode=os.getenv("LLM_MODE", "mock").strip(),
            llm_model=os.getenv("LLM_MODEL", "").strip(),
            llm_base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1").strip(),
            llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
            llm_temperature=env_optional_float("LLM_TEMPERATURE", 0.4),
            image_mode=os.getenv("IMAGE_MODE", "mock").strip(),
            image_model=os.getenv("IMAGE_MODEL", "").strip(),
            image_base_url=os.getenv("IMAGE_BASE_URL", "https://api.openai.com/v1").strip(),
            image_api_key=os.getenv("IMAGE_API_KEY", "").strip(),
            image_size=os.getenv("IMAGE_SIZE", "1024x1024").strip(),
            image_quality=os.getenv("IMAGE_QUALITY", "").strip(),
            image_response_format=os.getenv("IMAGE_RESPONSE_FORMAT", "").strip(),
            max_image_calls=env_int("MAX_IMAGE_CALLS", 12),
            max_revisions=env_int("MAX_REVISIONS", 3),
            max_reruns=env_int("MAX_RERUNS", 3),
            logo_review=env_bool("LOGO_REVIEW", True),
            logo_free=env_bool("LOGO_FREE", True),
            logo_pro=env_bool("LOGO_PRO", True),
            llm_vision=env_bool("LLM_VISION", True),
            request_timeout=env_float("REQUEST_TIMEOUT", 90.0),
            retry_base_seconds=env_float("RETRY_BASE_SECONDS", 0.5),
        )
        if settings.llm_mode == "copilot" and importlib.util.find_spec("copilot") is None:
            raise ValueError("LLM_MODE=copilot membutuhkan paket github-copilot-sdk. "
                             "Jalankan aplikasi dengan: uv run --extra copilot python -m app")
        return settings


def configure_logging() -> None:
    logger = logging.getLogger("studio")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
