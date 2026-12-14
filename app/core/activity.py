"""Aktivitas model bahasa per agent untuk kantor agent: siapa yang sedang berpikir, untuk apa, berapa lama, dan cuplikan hasilnya.

Orchestrator membuka cakupan (proyek, agent, tanda berhenti) dengan `acting()`; LLM mencatat peristiwa `ai_mulai` dan `ai_selesai`
lewat `started()` dan `finished()` tanpa perlu tahu proyeknya. Cakupan disimpan di ContextVar, jadi tiap permintaan dan tiap
thread pembantu (lihat `carry()`) punya cakupannya sendiri.
"""
import contextvars
import itertools
import logging
import threading
from contextlib import contextmanager
from dataclasses import dataclass


logger = logging.getLogger("studio")

# Label tugas menurut skema keluaran model; skema yang tidak dikenal memakai label umum.
TASKS = {
    "ProjectPlan": "menilai profil klien dan menyusun arahan tim",
    "Presentation": "menyusun rekomendasi konsep",
    "GateRoute": "menafsirkan pesan klien",
    "Delivery": "menulis pesan penutup untuk klien",
    "StrategyDraft": "menyusun strategi, palet, dan font",
    "GuidelineCopy": "menulis teks Brand Guideline",
    "ConceptPlanDraft": "merancang empat konsep logo",
    "GlyphDraft": "menggambar simbol logo",
    "FreeLogoDraft": "merancang komposisi logo",
    "LogoReview": "meninjau gambar logo",
    "RevisionPlan": "menafsirkan permintaan revisi",
    "SymbolRevisionPlan": "menafsirkan permintaan revisi",
    "InterviewTurn": "mewawancarai klien",
}
SNIPPET_LIMIT = 220
_ids = itertools.count(1)
_scope: contextvars.ContextVar["Scope | None"] = contextvars.ContextVar("aktivitas_model", default=None)


class Stopped(RuntimeError):
    """Konsultan menghentikan proses; panggilan model berikutnya tidak dijalankan."""


@dataclass(frozen=True)
class Scope:
    db: object
    project_id: str
    agent: str
    stop: threading.Event | None = None


@contextmanager
def acting(db, project_id: str, agent: str, stop: threading.Event | None = None):
    """Semua panggilan model di dalam blok ini dicatat atas nama `agent` pada proyek `project_id`."""
    current = _scope.get()
    token = _scope.set(Scope(db, project_id, agent, stop if stop is not None else (current.stop if current else None)))
    try:
        yield
    finally:
        _scope.reset(token)


def carry(function):
    """Membungkus fungsi yang dijalankan di thread lain agar tetap membawa cakupan aktivitas pemanggilnya."""
    context = contextvars.copy_context()
    return lambda *args, **kwargs: context.copy().run(function, *args, **kwargs)


def check_stop() -> None:
    scope = _scope.get()
    if scope and scope.stop is not None and scope.stop.is_set():
        raise Stopped("Proses dihentikan oleh konsultan.")


def _record(event: str, detail: dict) -> None:
    scope = _scope.get()
    if scope is None:
        return
    try:
        scope.db.event(scope.project_id, scope.agent, event, detail)
    except Exception:  # noqa: BLE001 - pencatatan aktivitas tidak boleh menggagalkan panggilan model
        logger.debug("Aktivitas model tidak tercatat.", exc_info=True)


def started(schema: type) -> int | None:
    """Mencatat awal panggilan model; mengembalikan nomor panggilan untuk dipasangkan dengan `finished()`."""
    if _scope.get() is None:
        return None
    number = next(_ids)
    _record("ai_mulai", {"id": number, "tugas": TASKS.get(schema.__name__, "berpikir")})
    return number


def finished(number: int | None, schema: type, seconds: float, result=None, failed: bool = False) -> None:
    if number is None:
        return
    detail = {"id": number, "tugas": TASKS.get(schema.__name__, "berpikir"), "detik": round(seconds, 2)}
    if failed:
        detail["gagal"] = True
    elif result is not None:
        detail["cuplikan"] = snippet(result)
    _record("ai_selesai", detail)


def snippet(result) -> str:
    """Cuplikan pendek isi balasan model yang dapat dibaca manusia: kalimat dan frasa, tanpa data bentuk atau kode warna."""
    texts: list[str] = []

    def walk(value) -> None:
        if len(texts) >= 4:
            return
        if isinstance(value, str):
            text = " ".join(value.split())
            if len(text) >= 12 and " " in text and not any(mark in text for mark in ("#", "M0", "<", "{")):
                texts.append(text)
        elif isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                walk(item)

    walk(result.model_dump() if hasattr(result, "model_dump") else result)
    joined = " \u00b7 ".join(texts)
    return joined if len(joined) <= SNIPPET_LIMIT else joined[:SNIPPET_LIMIT - 1].rstrip() + "\u2026"
