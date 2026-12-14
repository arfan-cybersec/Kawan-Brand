"""Bentuk bersama hasil pemeriksaan Verifikasi Brand; sama dengan pemeriksaan logo: lulus, peringatan, gagal, atau manual."""

URUTAN = ("lulus", "peringatan", "gagal", "manual")
STATUS_KESELURUHAN = {"lulus": "Lulus", "lulus_dengan_catatan": "Lulus dengan catatan", "gagal": "Perlu perbaikan"}


def check(identifier: str, title: str, status: str, detail: str, advice: str | None = None, **extra) -> dict:
    item = {"id": identifier, "judul": title, "status": status, "detail": detail}
    if advice:
        item["saran"] = advice
    item.update(extra)
    return item


def overall(checks: list[dict]) -> str:
    """gagal bila ada satu pemeriksaan gagal; lulus_dengan_catatan bila ada catatan atau yang belum diperiksa manual."""
    statuses = {item["status"] for item in checks}
    return "gagal" if "gagal" in statuses else "lulus_dengan_catatan" if statuses & {"peringatan", "manual"} else "lulus"


def tally(checks: list[dict]) -> dict:
    return {key: sum(1 for item in checks if item["status"] == key) for key in URUTAN}
