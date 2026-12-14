from contextlib import asynccontextmanager
import logging
import threading
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.agents.orchestrator import Orchestrator
from app.api.routes import router
from app.core.config import PROJECT_ROOT, Settings, configure_logging
from app.core.database import ProjectNotFound
from app.core.llm import ModelError
from app.models import AgentError

STATIC = PROJECT_ROOT / "app" / "api" / "static"
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


def language_model_detail(settings: Settings) -> str:
    if settings.llm_mode == "openai_compatible":
        return f" ({settings.llm_model} @ {urlparse(settings.llm_base_url).netloc})"
    if settings.llm_mode == "copilot":
        return f" ({settings.llm_model or 'model bawaan Copilot'})"
    return ""


def warm_up_language_model(llm) -> None:
    log = logging.getLogger("studio")
    try:
        llm.warm_up()
    except Exception as error:  # noqa: BLE001 - kegagalan pemanasan hanya dicatat; panggilan nyata akan melaporkan galatnya
        log.warning("Copilot belum siap: %s", error)
    else:
        log.info("Copilot siap dipakai.")


def create_app(settings: Settings | None = None, orchestrator: Orchestrator | None = None) -> FastAPI:
    config = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        configure_logging()
        application.state.orchestrator = orchestrator or Orchestrator(config)
        active = application.state.orchestrator.settings
        logging.getLogger("studio").info(
            "Model bahasa: %s%s | Model gambar: %s%s | Batas gambar per proyek: %s",
            active.llm_mode, language_model_detail(active),
            active.image_mode, f" ({active.image_model} @ {urlparse(active.image_base_url).netloc})" if active.image_mode != "mock" else "",
            active.max_image_calls)
        llm = application.state.orchestrator.ctx.llm
        if active.llm_mode == "copilot":
            threading.Thread(target=warm_up_language_model, args=(llm,), name="copilot-warmup", daemon=True).start()
        yield
        if hasattr(llm, "close"):
            llm.close()

    application = FastAPI(title="Kawan Brand", description="Studio logo dan branding multi-agent.",
                            lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]", "testserver"])
    application.include_router(router)
    application.mount("/statis", StaticFiles(directory=STATIC), name="statis")

    @application.middleware("http")
    async def protect(request: Request, call_next):
        origin = request.headers.get("origin")
        if request.method in UNSAFE and origin and urlparse(origin).netloc != request.headers.get("host"):
            return JSONResponse({"pesan": "Permintaan lintas situs ditolak."}, status_code=403)
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Cache-Control", "no-cache")
        if not request.url.path.startswith("/api/proyek/") or "/aset/" not in request.url.path:
            response.headers.setdefault(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; "
                "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        return response

    @application.get("/", response_class=HTMLResponse, include_in_schema=False)
    def homepage():
        return (STATIC / "index.html").read_text("utf-8")

    # Halaman Agent tersendiri memakai berkas yang sama; app.js memilih tampilan kantor 3D dari alamatnya.
    @application.get("/agent", response_class=HTMLResponse, include_in_schema=False)
    def agent_page():
        return (STATIC / "index.html").read_text("utf-8")

    # Halaman pantau klien: hanya baca, datanya diambil pantau.js lewat /api/pantau/{token}.
    @application.get("/pantau/{token}", response_class=HTMLResponse, include_in_schema=False)
    def watch_page(token: str):
        return (STATIC / "pantau.html").read_text("utf-8")

    @application.get("/kesehatan", summary="Memeriksa layanan")
    def health():
        return {"status": "sehat", "layanan": "Kawan Brand"}

    @application.exception_handler(AgentError)
    async def agent_error(request: Request, error: AgentError):
        return JSONResponse({"pesan": str(error)}, status_code=error.code)

    @application.exception_handler(ModelError)
    async def model_error(request: Request, error: ModelError):
        return JSONResponse({"pesan": str(error)}, status_code=502)

    @application.exception_handler(ProjectNotFound)       
    async def not_found(request: Request, error: ProjectNotFound):
        return JSONResponse({"pesan": "Data tidak ditemukan."}, status_code=404)

    @application.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException):
        detail = {404: "Alamat atau data tidak ditemukan.", 405: "Metode permintaan tidak diizinkan."}.get(
            error.status_code, error.detail)
        return JSONResponse({"pesan": detail}, status_code=error.status_code, headers=error.headers)

    @application.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError):
        return JSONResponse({"pesan": "Data tidak valid. Periksa panjang dan format isian.",
                                "kolom": [".".join(map(str, item["loc"][1:])) for item in error.errors()]}, status_code=422)

    return application
