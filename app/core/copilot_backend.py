"""Backend teks memakai akun GitHub Copilot lewat Copilot SDK (LLM_MODE=copilot).

Orchestrator memanggil model secara sinkron, sedangkan SDK berbasis asyncio, sehingga SDK dijalankan pada event loop
khusus di thread tersendiri. Tiap panggilan memakai sesi baru tanpa alat dan menolak semua izin: Copilot hanya menjadi
penghasil teks dan tidak dapat membaca berkas atau menjalankan perintah di komputer ini.

Pemeriksaan login dan daftar model: uv run --extra copilot python -m app.core.copilot_backend [--tes]
"""
import asyncio
import atexit
import base64
import concurrent.futures
import logging
import os
import shutil
import sys
import tempfile
import threading
import uuid
from dataclasses import replace

from pydantic import BaseModel

from app.core.config import Settings, configure_logging
from app.core.llm import LLM, ModelError


logger = logging.getLogger("studio")

# Sesi Copilot paralel: turnamen sketsa logo memicu hingga 24 perbandingan sekaligus (4 konsep x 6 pasangan berurutan dibalik).
MAX_PARALLEL = 12
GRACE_SECONDS = 20
# Batas menunggu giliran slot sebelum permintaan dianggap gagal (di luar batas waktu permintaan itu sendiri).
QUEUE_SECONDS = 900
CLIENT_NAME = "ai-brand-studio"
# Server MCP bawaan Copilot dimuat pada setiap sesi dan menambah 3 sampai 7 detik sebelum model dipanggil, padahal sesi ini tanpa alat apa pun.
DISABLED_MCP = ["github-mcp-server"]
# Kunci API penyedia lain tidak perlu diwariskan ke proses runtime Copilot.
SECRET_ENV = {"LLM_API_KEY", "IMAGE_API_KEY"}
TOKEN_ENV = ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
RULES = (" Anda hanya penghasil teks: jangan memakai alat apa pun, jangan meminta izin, "
         "dan jangan menulis penjelasan di luar JSON.")

NOT_INSTALLED = "Paket github-copilot-sdk belum terpasang. Jalankan aplikasi dengan: uv run --extra copilot python -m app"
NOT_LOGGED_IN = ("Akun GitHub Copilot belum login. Jalankan login Copilot atau isi COPILOT_GITHUB_TOKEN di .env "
                 "(lihat README, bagian Memakai akun GitHub Copilot), lalu mulai ulang aplikasi.")
TIMEOUT = "Copilot tidak merespons dalam {detik} detik. Coba lagi, atau naikkan REQUEST_TIMEOUT."


def _sdk_client(workdir: str):
    try:
        from copilot import CopilotClient
    except ImportError:
        raise ModelError(NOT_INSTALLED) from None
    env = {key: value for key, value in os.environ.items() if key not in SECRET_ENV}
    # Token yang kosong (mis. baris "COPILOT_GITHUB_TOKEN=" di .env) tidak boleh menutupi login Copilot yang tersimpan.
    for name in TOKEN_ENV:
        if name in env and not env[name].strip():
            del env[name]
    token = env.pop("COPILOT_GITHUB_TOKEN", "").strip() or None
    return CopilotClient(working_directory=workdir, env=env, log_level="error", github_token=token)


def _reject(request, invocation):
    from copilot.rpc import PermissionDecisionReject
    return PermissionDecisionReject()


def _connection_lost(error: Exception) -> bool:
    text = str(error).lower()
    return isinstance(error, (ConnectionError, EOFError, OSError)) or "not connected" in text or "connection closed" in text


def explain(error: Exception, model: str) -> ModelError:
    """Menerjemahkan galat SDK menjadi pesan yang aman dan bermanfaat bagi pengguna."""
    logger.warning("Copilot gagal: %s: %s", type(error).__name__, str(error)[:300])
    text = str(error).lower()
    if any(word in text for word in ("rate limit", "too many requests", "429", "quota", "credits", "usage limit")):
        message = ("Kuota atau batas laju Copilot tercapai. Tunggu sebentar atau periksa sisa AI Credits "
                   "akun GitHub Anda, lalu coba lagi.")
    elif any(word in text for word in ("authenticat", "unauthorized", "401", "sign in", "log in", "login")):
        message = NOT_LOGGED_IN
    elif "model" in text and any(word in text for word in ("not found", "not available", "unavailable", "unsupported", "not supported", "invalid")):
        message = (f"Model \"{model or 'bawaan'}\" tidak tersedia untuk akun Anda. Ganti LLM_MODEL "
                   "(daftar model: uv run --extra copilot python -m app.core.copilot_backend).")
    elif any(word in text for word in ("policy", "forbidden", "403", "not enabled", "subscription", "entitle")):
        message = "Akun Anda belum boleh memakai Copilot lewat SDK. Periksa paket Copilot dan kebijakan organisasi."
    else:
        message = f"Layanan Copilot gagal ({type(error).__name__}). Periksa login dan paket Copilot Anda, lalu coba lagi."
    return ModelError(message)


async def _quiet(awaitable) -> None:
    try:
        await awaitable
    except Exception:  # noqa: BLE001 - pembersihan tidak boleh menutupi galat utama
        logger.debug("Pembersihan Copilot gagal.", exc_info=True)


class CopilotText:
    """Penghasil teks berbasis Copilot SDK. Aman dipanggil dari banyak thread."""

    def __init__(self, settings: Settings, client_factory=None):
        self.settings = settings
        self._factory = client_factory or _sdk_client
        self._guard = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._workdir: str | None = None
        self._client = None
        self._connecting: asyncio.Lock | None = None
        self._slots: asyncio.Semaphore | None = None
        self._cleanups: set[asyncio.Task] = set()

    # ---------- antarmuka sinkron ----------
    def complete(self, system: str, user: str, images: list[bytes] | None = None) -> str:
        timeout = self.settings.request_timeout
        started = threading.Event()
        future = asyncio.run_coroutine_threadsafe(self._complete(system, user, timeout, images, started), self._start_loop())
        try:
            # Menunggu giliran slot tidak dihitung dalam batas waktu permintaan: banyak permintaan paralel (mis. perbandingan
            # sketsa logo) mengantre di MAX_PARALLEL slot, dan antrean itu wajar, bukan model yang lambat.
            waited = 0.0
            while not started.wait(1.0) and not future.done():
                waited += 1.0
                if waited > QUEUE_SECONDS:
                    raise concurrent.futures.TimeoutError
            return future.result(timeout + GRACE_SECONDS)
        except concurrent.futures.TimeoutError:
            future.cancel()
            raise ModelError(TIMEOUT.format(detik=int(timeout))) from None

    def warm_up(self) -> None:
        """Menyalakan runtime dan memeriksa login lebih awal, agar masalah login terlihat saat aplikasi menyala."""
        asyncio.run_coroutine_threadsafe(self._connect(), self._start_loop()).result(60)

    def drain(self, timeout: float = 15) -> None:
        """Menunggu pembersihan sesi yang berjalan di latar belakang (dipakai pengujian dan saat penutupan)."""
        if self._loop is not None:
            asyncio.run_coroutine_threadsafe(self._drain(), self._loop).result(timeout)

    def inspect(self) -> dict:
        return asyncio.run_coroutine_threadsafe(self._inspect(), self._start_loop()).result(60)

    def close(self) -> None:
        with self._guard:
            loop, thread, workdir = self._loop, self._thread, self._workdir
            self._loop = self._thread = self._workdir = None
        if loop is None:
            return
        atexit.unregister(self.close)
        try:
            asyncio.run_coroutine_threadsafe(self._shutdown(), loop).result(15)
        except Exception:  # noqa: BLE001
            logger.debug("Penutupan klien Copilot tidak bersih.", exc_info=True)
        loop.call_soon_threadsafe(loop.stop)
        if thread is not None:
            thread.join(timeout=5)
        if workdir:
            shutil.rmtree(workdir, ignore_errors=True)

    # ---------- event loop khusus ----------
    def _start_loop(self) -> asyncio.AbstractEventLoop:
        with self._guard:
            if self._loop is None:
                self._workdir = tempfile.mkdtemp(prefix="studio-copilot-")
                ready = threading.Event()

                def run() -> None:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    self._connecting = asyncio.Lock()
                    self._slots = asyncio.Semaphore(MAX_PARALLEL)
                    self._loop = loop
                    ready.set()
                    loop.run_forever()
                    loop.close()

                self._thread = threading.Thread(target=run, name="copilot-sdk", daemon=True)
                self._thread.start()
                ready.wait()
                atexit.register(self.close)
            return self._loop

    async def _connect(self):
        async with self._connecting:
            if self._client is not None:
                return self._client
            client = None
            try:
                client = self._factory(self._workdir)
                await client.start()
                status = await client.get_auth_status()
            except ModelError:
                raise
            except Exception as error:  # noqa: BLE001
                await self._abandon(client)
                raise explain(error, self.settings.llm_model) from None
            if not status.isAuthenticated:
                await self._abandon(client)
                raise ModelError(NOT_LOGGED_IN)
            self._client = client
            return client

    async def _abandon(self, client) -> None:
        if client is not None:
            await _quiet(client.stop())

    async def _reset(self, client) -> None:
        if self._client is client:
            self._client = None
        await self._abandon(client)

    async def _shutdown(self) -> None:
        await self._drain()
        client, self._client = self._client, None
        if client is None:
            return
        try:
            await asyncio.wait_for(client.stop(), timeout=10)
        except Exception:  # noqa: BLE001
            await _quiet(client.force_stop())

    async def _drain(self, timeout: float = 8) -> None:
        pending = list(self._cleanups)
        if pending:
            await asyncio.wait(pending, timeout=timeout)

    # ---------- satu panggilan teks ----------
    async def _complete(self, system: str, user: str, timeout: float, images: list[bytes] | None = None,
                        started: threading.Event | None = None) -> str:
        # Gambar dikirim sebagai lampiran inline (base64), jadi model tidak perlu alat atau izin membaca berkas.
        attachments = [{"type": "blob", "data": base64.b64encode(data).decode(), "mimeType": "image/png",
                        "displayName": f"gambar{index}.png"} for index, data in enumerate(images or [], 1)]
        async with self._slots:
            if started is not None:
                started.set()
            client = await self._connect()
            session_id = f"studio-{uuid.uuid4().hex}"
            session = None
            try:
                session = await client.create_session(
                    on_permission_request=_reject, session_id=session_id, client_name=CLIENT_NAME,
                    model=self.settings.llm_model or None,
                    system_message={"mode": "append", "content": system + RULES},
                    available_tools=[], disabled_mcp_servers=DISABLED_MCP, working_directory=self._workdir,
                    enable_config_discovery=False, infinite_sessions={"enabled": False}, streaming=False)
                options = {"attachments": attachments} if attachments else {}
                reply = await session.send_and_wait(user, timeout=timeout, **options)
            except TimeoutError:
                if session is not None:
                    await _quiet(session.abort())
                raise ModelError(TIMEOUT.format(detik=int(timeout))) from None
            except Exception as error:  # noqa: BLE001
                if _connection_lost(error):
                    await self._reset(client)
                raise explain(error, self.settings.llm_model) from None
            finally:
                self._discard_later(client, session, session_id)
        return getattr(getattr(reply, "data", None), "content", None) or ""

    def _discard_later(self, client, session, session_id: str) -> None:
        """Menutup dan menghapus sesi di latar belakang: pemutusan sesi memakan 1 sampai 5 detik yang tidak perlu ditunggu pemanggil."""
        task = asyncio.get_running_loop().create_task(self._discard(client, session, session_id))
        self._cleanups.add(task)
        task.add_done_callback(self._cleanups.discard)

    async def _discard(self, client, session, session_id: str) -> None:
        if session is not None:
            await _quiet(session.disconnect())
        await _quiet(client.delete_session(session_id))

    async def _inspect(self) -> dict:
        client = await self._connect()
        status = await client.get_auth_status()
        models = []
        for item in await client.list_models():
            models.append({"id": item.id, "nama": item.name, "harga": _price(item.billing),
                           "status": item.policy.state if item.policy else None})
        return {"login": status.login, "jenis": status.authType, "model": models, "kuota": await self._quota(client)}

    async def _quota(self, client) -> list[dict]:
        """Sisa kuota akun; hanya informasi tambahan, sehingga kegagalan membacanya tidak mengganggu."""
        try:
            from copilot.generated.rpc import AccountGetQuotaRequest
            result = await client.rpc.account.get_quota(AccountGetQuotaRequest())
            return [{"nama": name, "berhak": item.entitlement_requests, "terpakai": item.used_requests,
                     "sisa": item.remaining_percentage, "tanpa_batas": item.is_unlimited_entitlement, "reset": item.reset_date}
                    for name, item in result.quota_snapshots.items()]
        except Exception:  # noqa: BLE001
            logger.debug("Kuota Copilot tidak dapat dibaca.", exc_info=True)
            return []


def _price(billing) -> str | None:
    """Harga model: token masukan/keluaran per sejuta token (AI Credits), atau pengali bila penagihan lama."""
    if billing is None:
        return None
    prices = getattr(billing, "token_prices", None)
    if prices is not None and getattr(prices, "input_price", None) is not None:
        return f"{prices.input_price:g}/{prices.output_price:g}"
    multiplier = getattr(billing, "multiplier", None)
    return None if multiplier is None else f"x{multiplier:g}"


class _Ping(BaseModel):
    pesan: str


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    configure_logging()
    try:
        settings = replace(Settings.from_env(), llm_mode="copilot")
    except ValueError as error:
        print(f"Konfigurasi tidak valid: {error}", file=sys.stderr)
        return 2
    backend = CopilotText(settings)
    try:
        info = backend.inspect()
        print(f"Login Copilot: {info['login'] or 'tidak diketahui'} (jenis: {info['jenis'] or '-'})")
        print(f"Model yang dipilih: {settings.llm_model or 'bawaan Copilot'}")
        for item in info["kuota"]:
            used = "tanpa batas" if item["tanpa_batas"] else f"terpakai {item['terpakai']:g} dari {item['berhak']:g} (sisa {item['sisa']:g}%)"
            print(f"Kuota {item['nama']}: {used}" + (f", reset {item['reset'][:10]}" if item["reset"] else ""))
        print("Model tersedia (id | nama | harga masukan/keluaran per 1 juta token | status):")
        for item in info["model"]:
            print(f"  {item['id']} | {item['nama']} | {item['harga']} | {item['status']}")
        if "--tes" in args:
            reply = LLM(settings, copilot=backend).json("Anda asisten uji.", "Balas dengan JSON {\"pesan\": \"halo dari Copilot\"}.", _Ping)
            print(f"Uji panggilan teks berhasil: {reply.pesan}")
        return 0
    except ModelError as error:
        print(f"Gagal: {error}", file=sys.stderr)
        return 1
    finally:
        backend.close()


if __name__ == "__main__":
    raise SystemExit(main())
