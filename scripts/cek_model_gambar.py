# /// script
# requires-python = ">=3.11"
# dependencies = ["github-copilot-sdk>=1.0.28,<2", "python-dotenv>=1.0"]
# ///
"""Memeriksa apakah akun GitHub Copilot yang dipakai aplikasi boleh memakai pembuatan gambar (model GPT Image 2.5 Flare).

Kuncinya dibaca seperti aplikasi: `.env` proyek dimuat (variabel terminal menang), COPILOT_GITHUB_TOKEN dipakai bila terisi, jika tidak
login Copilot yang tersimpan. Yang dicetak hanya nama variabel kunci dan jenis login, tidak pernah nilainya.

Tidak memanggil model dan tidak memakai AI Credits. Dependensinya dibaca uv dari blok di atas dan dipasang di lingkungan sementara
terpisah, sehingga lingkungan aplikasi tidak berubah. Pertama kali dijalankan, runtime Copilot yang lebih baru (sekitar 120 MB) diunduh.

    uv run scripts\\cek_model_gambar.py

Kode keluar: 0 = tersedia, 2 = tidak tersedia, 1 = pemeriksaan gagal.
"""
import asyncio
import os
import shutil
import sys
import tempfile
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
SECRET_ENV = {"LLM_API_KEY", "IMAGE_API_KEY"}
TOKEN_ENV = ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
PLAN_FIELDS = ("copilot_plan", "access_type_sku", "organization_login_list")
FREE_MARKERS = ("free", "student")


def _text(value):
    return str(getattr(value, "value", value))


def _usable(model) -> bool:
    return _text(getattr(model, "availability", None)).lower() == "available"


def verdict(image_models, plan: dict) -> tuple[int, list[str]]:
    """(kode keluar, baris penjelasan) dari katalog model gambar yang dilaporkan runtime dan data paket akun."""
    if image_models is None:
        return 1, ["Runtime tidak melaporkan katalog model gambar. Pastikan memakai github-copilot-sdk 1.0.28 atau yang lebih baru."]
    usable = [model for model in image_models if _usable(model)]
    if usable:
        names = ", ".join(f"{getattr(model, 'name', '?')} ({getattr(model, 'id', '?')})" for model in usable)
        return 0, [f"TERSEDIA: {names}.", "Akun ini boleh memakai pembuatan gambar Copilot."]
    lines = ["TIDAK TERSEDIA: runtime Copilot melaporkan model gambar tidak dapat dipakai akun ini.",
             "Mengaktifkan alat di sesi tidak bisa memberi akses; aksesnya ditentukan paket dan kebijakan model."]
    if not image_models:
        lines.append("Runtime tidak mencantumkan model gambar sama sekali untuk akun ini.")
    label = " ".join(str(plan.get(name) or "") for name in PLAN_FIELDS[:2]).lower()
    orgs = plan.get("organization_login_list") or []
    if any(marker in label for marker in FREE_MARKERS):
        lines.append("Paket Copilot Free dan Student tidak mendukung pembuatan gambar. Perlu Pro, Pro+, Business, atau Enterprise.")
    elif orgs:
        lines.append(f"Kursi Copilot Anda berasal dari organisasi: {', '.join(orgs)}. Pemilik organisasi (atau enterprise di atasnya) "
                     "perlu mengaktifkan model \"GPT Image 2.5 Flare\" pada kebijakan model Copilot, lalu jalankan pemeriksaan ini lagi.")
    else:
        lines.append("Pastikan paket Anda Pro, Pro+, Business, atau Enterprise; fitur ini masih pratinjau dan bertahap dibuka.")
    lines.append("Kuota \"tanpa batas\" pada chat tidak berpengaruh: akses gambar ditentukan terpisah. Token GitHub lain hanya membantu bila "
                 "milik akun yang berhak (isi COPILOT_GITHUB_TOKEN di .env lalu jalankan pemeriksaan ini lagi).")
    lines.append("Alternatif yang bisa dipakai sekarang: IMAGE_MODE=openai_compatible dengan kunci API OpenAI pada IMAGE_API_KEY (lihat README). "
                 "Kunci GitHub tidak dapat dipakai di sana.")
    return 2, lines


def read_environment(env_file: Path = ENV_FILE, environ=None) -> dict[str, str]:
    """Variabel lingkungan seperti yang dilihat aplikasi: `.env` dibaca, tetapi variabel terminal menang (seperti load_dotenv)."""
    from dotenv import dotenv_values

    values = {key: value for key, value in dotenv_values(env_file).items() if value is not None} if Path(env_file).is_file() else {}
    return {**values, **dict(os.environ if environ is None else environ)}


def prepare_env(environ) -> tuple[dict[str, str], str | None, list[str]]:
    """(lingkungan untuk runtime, token, nama variabel kunci yang terisi). Sama seperti klien SDK aplikasi: kunci penyedia lain tidak
    diwariskan dan token kosong tidak menutupi login yang tersimpan. Yang dikembalikan sebagai daftar hanya nama, bukan nilai."""
    env = {key: value for key, value in environ.items() if key not in SECRET_ENV}
    for name in TOKEN_ENV:
        if name in env and not env[name].strip():
            del env[name]
    present = [name for name in TOKEN_ENV if name in env]
    token = env.pop("COPILOT_GITHUB_TOKEN", "").strip() or None
    return env, token, present


async def inspect() -> dict:
    """Data akun dari runtime Copilot: login, jenis login, nama variabel kunci, paket, dan model gambar. Hanya membaca; tanpa panggilan model."""
    from copilot import CopilotClient
    from copilot.generated.rpc import ModelsListRequest

    env, token, key_names = prepare_env(read_environment())
    workdir = tempfile.mkdtemp(prefix="studio-cek-gambar-")
    client = CopilotClient(working_directory=workdir, env=env, log_level="error", github_token=token)
    try:
        await client.start()
        status = await client.get_auth_status()
        if not status.isAuthenticated:
            raise RuntimeError("Akun GitHub Copilot belum login. Jalankan: copilot login --device-code")
        # Hanya kolom paket yang diambil dari data akun; kredensial tidak pernah dibaca atau dicetak.
        auth = await client.rpc.account.get_current_auth()
        user = getattr(auth.auth_info, "copilot_user", None) if auth.auth_info else None
        plan = {name: getattr(user, name, None) for name in PLAN_FIELDS} if user is not None else {}
        listing = await client.rpc.models.list(ModelsListRequest())
        return {"login": status.login, "jenis": _text(status.authType), "kunci": key_names, "paket": plan,
                "gambar": getattr(listing, "image_models", None)}
    finally:
        try:
            await client.stop()
        finally:
            shutil.rmtree(workdir, ignore_errors=True)


def main() -> int:
    try:
        found = asyncio.run(inspect())
    except Exception as error:  # noqa: BLE001
        print(f"Pemeriksaan gagal: {error}", file=sys.stderr)
        return 1
    plan, image_models = found["paket"], found["gambar"]
    print(f"Login Copilot   : {found['login']}")
    print(f"Jenis login     : {found['jenis']} (user = login tersimpan dari copilot login)")
    print(f"Variabel kunci  : {', '.join(found['kunci']) or '-'}")
    print(f"Paket           : {plan.get('copilot_plan') or '-'} ({plan.get('access_type_sku') or '-'})")
    print(f"Organisasi      : {', '.join(plan.get('organization_login_list') or []) or '-'}")
    for model in image_models or []:
        print(f"Model gambar    : {getattr(model, 'name', '?')} ({getattr(model, 'id', '?')}): {_text(getattr(model, 'availability', None))}")
    code, lines = verdict(image_models, plan)
    print()
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
