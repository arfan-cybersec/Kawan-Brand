import copy
import hmac
import io
import json
import logging
import secrets
import threading
import time
import zipfile
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import contextmanager

from pydantic import ValidationError

from app.agents.base import Context, brand_name, guidance
from app.agents.interview import FIELDS, REQUIRED, InterviewAgent, lacks_name, with_defaults
from app.agents.logo_designer import LogoDesignerAgent
from app.agents.orchestrator_brain import OrchestratorBrain
from app.agents.strategist import BrandStrategistAgent
from app.core.activity import acting
from app.core.config import Settings
from app.core.database import AssetStore, Database, ProjectNotFound, new_id, utc_now
from app.core.llm import ImageClient, LLM, ModelError
from app.models import AgentError, BrandProfile, clean
from app.modules.export import ExportModule
from app.modules.guideline import PDKI_URL, GuidelineModule
from app.modules.mockup import MockupModule
from app.render.fonts import LOGO_FONTS
from app.verifikasi.layanan import VerifikasiService

logger = logging.getLogger("studio")

STATE_VERSION = 2
# Nomor mengikuti spesifikasi proyek: 0-3 agent AI, 4-6 modul kode.
STEPS = [
    ("orchestrator", "Orchestrator Agent", "agent"),
    ("interview", "Interview Agent", "agent"),
    ("strategist", "Brand Strategist Agent", "agent"),
    ("logo_designer", "Logo Designer Agent", "agent"),
    ("export", "Modul Export", "modul"),
    ("mockup", "Modul Mockup", "modul"),
    ("guideline", "Modul Guideline", "modul"),
]
DOWNSTREAM_KEYS = ("varian", "qc", "ekspor", "mockup", "panduan", "salinan")
DOWNSTREAM_STEPS = ("export", "mockup", "guideline")
DOWNSTREAM_FOLDERS = ("varian", "ekspor", "mockup", "panduan")
CONCEPT_STATUSES = {"memilih_konsep", "qc_gagal", "selesai"}
QC_SUMMARY = {"lulus": "Ejaan dan keterbacaan logo lulus pemeriksaan.", "lulus_dengan_catatan": "Logo lulus pemeriksaan dengan catatan.",
              "gagal": "Pemeriksaan logo menemukan masalah."}
INTERRUPTED = "Proses terhenti sebelum selesai (misalnya server dimatikan). Klik Coba lagi untuk melanjutkan."
STOPPED = "Dihentikan oleh konsultan. Klik Coba lagi untuk melanjutkan."
# Ulangi langkah dari kantor agent: data yang dihapus, folder aset yang dibersihkan, dan langkah yang kembali menunggu.
RERUN = {
    "strategist": (("strategi", "arah", "warna", "konsep", "konsep_terpilih", *DOWNSTREAM_KEYS), ("konsep", *DOWNSTREAM_FOLDERS),
                   ("strategist", "logo_designer", *DOWNSTREAM_STEPS)),
    "logo_designer": (("konsep", "konsep_terpilih", *DOWNSTREAM_KEYS), ("konsep", *DOWNSTREAM_FOLDERS),
                      ("logo_designer", *DOWNSTREAM_STEPS)),
    "export": (("ekspor",), ("ekspor",), ("export",)),
    "mockup": (("mockup",), ("mockup",), ("mockup",)),
    "guideline": (("panduan", "salinan"), ("panduan",), ("guideline",)),
}
# Hasil yang menandai sebuah langkah sudah pernah dijalankan dan boleh diulang.
RERUN_RESULT = {"strategist": "strategi", "logo_designer": "konsep", "export": "ekspor", "mockup": "mockup", "guideline": "panduan"}
AI_STEPS = ("strategist", "logo_designer")
NOTE_TARGETS = ("strategist", "logo_designer")
RELEASED = "Semua fitur kini gratis. Klik Coba lagi agar tim agent melanjutkan pekerjaan proyek ini."
PUBLIC_FOLDERS = ("konsep", "mockup")
INTERVIEW_METHODS = {"tatap_muka": "tatap muka", "online": "online"}
LEGACY_EVENT_AGENTS = {
    "creative_director_agent": "strategist_agent", "color_typography_agent": "strategist_agent",
    "quality_control_agent": "logo_designer_agent", "revision_agent": "logo_designer_agent",
    "vectorizer_export_agent": "export_modul", "mockup_agent": "mockup_modul", "brand_guideline_agent": "guideline_modul",
}


MAX_MESSAGES = 40


def new_steps() -> dict:
    return {key: {"no": number, "nama": title, "jenis": kind, "status": "menunggu", "pesan": ""}
            for number, (key, title, kind) in enumerate(STEPS)}


def new_orchestration() -> dict:
    """Catatan kerja Orchestrator berbasis model bahasa: arahan untuk tim, rekomendasi konsep, dan percakapan dengan klien."""
    return {"arahan": None, "tanya_ulang": 0, "disajikan": False, "rekomendasi": None, "terkirim": False, "pesan": [],
            "catatan_konsultan": {}}


def supervise(state: dict) -> None:
    """Orchestrator berstatus siaga selama proyek belum selesai; hanya 'selesai' ketika paket brand lengkap."""
    state["langkah"]["orchestrator"].update(status="siaga", pesan="Mengawasi alur kerja seluruh agent dan modul.")


class Orchestrator:
    """Satu-satunya pemanggil agent dan modul: mengatur urutan, menyimpan status, dan menjaga gerbang keputusan klien."""

    def __init__(self, settings: Settings, db: Database | None = None, assets: AssetStore | None = None,
                 llm: LLM | None = None, images: ImageClient | None = None):
        self.settings = settings
        self.db = db or Database(settings.database_path)
        self.assets = assets or AssetStore(settings.projects_dir)
        self.ctx = Context(settings, self.db, self.assets, llm or LLM(settings), images or ImageClient(settings))
        self.interview, self.strategist, self.designer = InterviewAgent(), BrandStrategistAgent(), LogoDesignerAgent()
        self.brain = OrchestratorBrain()
        self.exporter, self.mockups, self.guideline = ExportModule(), MockupModule(), GuidelineModule()
        # Cek nama dan pendaftaran merek di luar alur tujuh langkah: tidak dijalankan Orchestrator sendiri, hanya atas permintaan konsultan.
        self.verifier = VerifikasiService(settings, self.db, self.assets)
        self._locks: dict[str, threading.Lock] = {}
        self._stops: dict[str, threading.Event] = {}
        self._registry = threading.Lock()
        self._upgrade_legacy_projects()
        self._release_unpaid()
        self._recover_interrupted()

    # ---------- pemeliharaan saat server menyala ----------
    def _release_unpaid(self) -> None:
        """Aplikasi kini gratis seluruhnya: proyek lama yang tertahan menunggu pembayaran dapat langsung dilanjutkan dengan Coba lagi."""
        for state in self.db.all():
            if state["status"] != "menunggu_pembayaran":  # status lama dari versi berbayar
                continue
            state.update(status="perlu_tindakan", kesalahan={"agent": "Orchestrator Agent", "pesan": RELEASED})
            self.db.save(state)

    def _recover_interrupted(self) -> None:
        """Saat server baru menyala tidak ada proses yang berjalan, jadi status 'memproses' yang tersisa sudah usang."""
        for state in self.db.all():
            if state["status"] != "memproses":
                continue
            stuck = [key for key, step in state["langkah"].items() if step["status"] == "berjalan"]
            for key in stuck:
                state["langkah"][key].update(status="gagal", pesan=INTERRUPTED)
            agent = state["langkah"][stuck[0]]["nama"] if stuck else "Orchestrator Agent"
            state.update(status="perlu_tindakan", kesalahan={"agent": agent, "pesan": INTERRUPTED})
            self.db.event(state["id"], "orchestrator", "gagal", {"jenis": "Terputus"})
            self.db.save(state)

    def _upgrade_legacy_projects(self) -> None:
        """Memigrasikan proyek format lama (13 agent) ke format 4 agent + 3 modul, dengan cadangan basis data."""
        legacy = [state for state in self.db.all() if state.get("versi") != STATE_VERSION]
        if not legacy:
            return
        backup = self.db.backup(".format-lama.bak")
        logger.info("Memigrasikan %s proyek ke format baru. Cadangan: %s", len(legacy), backup.name)
        for state in legacy:
            self.db.save(self._upgrade(state))
        self.db.rewrite_events(LEGACY_EVENT_AGENTS, {"naming_agent", "trademark_checker_agent"}, {"nama_dipilih"})

    def _upgrade(self, state: dict) -> dict:
        old_steps, profile = state["langkah"], state.get("profil")
        chosen = (state.pop("nama", None) or {}).get("dipilih")
        state.pop("merek", None)
        if profile:
            profile["nama_usaha"] = chosen or profile.get("nama_usaha")
            profile.pop("butuh_nama", None)
            profile.pop("kompetitor", None)
        steps = new_steps()
        for key, step in steps.items():
            if key in old_steps:
                step.update(status=old_steps[key]["status"], pesan=old_steps[key]["pesan"])
        state.update(versi=STATE_VERSION, langkah=steps)
        if state["status"] == "selesai" and state.get("warna"):
            return state
        pid = state["id"]
        if not (profile and profile["nama_usaha"]):
            self.interview.start(state)
            state.update(profil=None, status="wawancara", kesalahan=None)
            steps["interview"].update(status="berjalan", pesan="Menunggu jawaban Anda.")
        else:
            for key in ("strategi", "arah", "warna", "konsep", "konsep_terpilih", *DOWNSTREAM_KEYS):
                state[key] = None
            state.update(qc_diabaikan=False, revisi={"terpakai": 0, "batas": self.settings.max_revisions, "riwayat": []},
                         status="perlu_tindakan", kesalahan={"agent": "Orchestrator Agent", "pesan":
                         "Proyek diperbarui ke format baru. Klik Coba lagi untuk menyusun ulang strategi dan logo."})
            for key in ("strategist", "logo_designer", *DOWNSTREAM_STEPS):
                steps[key].update(status="menunggu", pesan="")
            steps["interview"].update(status="selesai", pesan="Profil brand lengkap.")
            for folder in ("konsep", *DOWNSTREAM_FOLDERS):
                self.assets.clear_prefix(pid, folder)
        supervise(state)
        return state

    # ---------- siklus hidup proyek ----------
    def create(self) -> dict:
        state = {
            "versi": STATE_VERSION, "id": new_id(), "dibuat": utc_now(), "status": "wawancara", "kesalahan": None,
            "mode": {"model_bahasa": self.settings.llm_mode, "model_gambar": self.settings.image_mode},
            "langkah": new_steps(),
            "wawancara": None, "profil": None,
            "strategi": None, "arah": None, "warna": None, "konsep": None, "konsep_terpilih": None,
            "revisi": {"terpakai": 0, "batas": self.settings.max_revisions, "riwayat": []},
            "varian": None, "qc": None, "qc_diabaikan": False, "ekspor": None,
            "mockup": None, "panduan": None, "salinan": None, "panggilan_gambar": 0,
            "orkestrator": new_orchestration(),
        }
        self.interview.start(state)
        supervise(state)
        state["langkah"]["interview"].update(status="berjalan", pesan="Menunggu jawaban Anda.")
        self.db.create(state)
        self.db.event(state["id"], "orchestrator", "proyek_dibuat")
        return state

    def get(self, project_id: str) -> dict:
        return self.db.load(project_id)

    def delete(self, project_id: str) -> None:
        with self._exclusive(project_id):
            pass
        self.db.delete(project_id)
        self.assets.remove_project(project_id)

    # ---------- aksi pengguna ----------
    def chat(self, project_id: str, message: str) -> dict:
        with self._exclusive(project_id) as state:
            if state["status"] != "wawancara":
                raise AgentError("Wawancara sudah selesai.", 409)
            before = list(state["wawancara"].get("saran_nama") or [])
            with self._acting(state, self.interview.name):
                self.interview.answer(state, message, self.ctx)
            offered = state["wawancara"].get("saran_nama") or []
            if offered and offered != before:
                self.db.event(project_id, self.interview.name, "saran_nama", {
                    "jumlah": len(offered), "putaran": state["wawancara"].get("putaran_saran", 1)})
            if state["wawancara"]["selesai"]:
                self._advance(state)
            return state

    def record_interview(self, project_id: str, record: dict) -> dict:
        """Mencatat hasil wawancara yang dilakukan konsultan secara langsung (tatap muka atau online); tahap ini tanpa AI."""
        with self._exclusive(project_id) as state:
            if state["status"] != "wawancara":
                raise AgentError("Wawancara sudah selesai.", 409)
            interviewer = clean(record["pewawancara"], 60)
            answers = {key: clean(record[key]) for key in ("nama_usaha", "bidang", "produk", "target_pasar")}
            if len(interviewer) < 2:
                raise AgentError("Nama pewawancara wajib diisi.")
            if lacks_name(answers["nama_usaha"]):
                raise AgentError("Nama usaha wajib diisi. Bila klien belum punya nama, tentukan bersama klien saat wawancara "
                                 "(boleh nama sementara).")
            if len(answers["bidang"]) < 2 or len(answers["produk"]) < 2:
                raise AgentError("Bidang usaha dan produk wajib diisi, minimal 2 karakter.")
            if len(answers["target_pasar"]) < 2:
                del answers["target_pasar"]
            for key in ("gaya", "warna_dihindari", "pesaing", "kesan_dihindari"):
                items = list(dict.fromkeys(item for item in (clean(text, 60) for text in record.get(key, [])) if item))
                # Brief pembeda baru dicatat hanya bila diisi; profil tetap mendapat nilai bawaan.
                if items or key in ("gaya", "warna_dihindari"):
                    answers[key] = items
            story = clean(record.get("cerita", ""), 300)
            if story:
                answers["cerita"] = story
            try:
                profile = BrandProfile(**with_defaults(answers)).model_dump()
            except ValidationError as error:
                raise AgentError(error.errors()[0]["msg"].removeprefix("Value error, ")) from error
            state["wawancara"].update(jawaban=profile, indeks=len(REQUIRED), selesai=True, saran_nama=[], riwayat=[],
                                      langsung={"cara": record["cara"], "pewawancara": interviewer, "waktu": utc_now(),
                                                "catatan": answers})
            state["profil"] = copy.deepcopy(profile)
            state["langkah"]["interview"].update(
                status="selesai", pesan=f"Wawancara {INTERVIEW_METHODS[record['cara']]} oleh {interviewer}.")
            self.db.event(project_id, "konsultan", "profil_selesai", {"cara": record["cara"]})
            target = f", target {profile['target_pasar']}" if profile.get("target_pasar") else ""
            self._pass(state, "interview", "orchestrator",
                       f"Hasil wawancara {INTERVIEW_METHODS[record['cara']]}: {profile['nama_usaha']}, {profile['bidang']}, "
                       f"produk {profile['produk']}{target}.")
            self._advance(state)
            return state

    def revise(self, project_id: str, concept_id: str, feedback: str) -> dict:
        with self._exclusive(project_id) as state:
            self._revise(state, concept_id, feedback)
            return state

    def _revise(self, state: dict, concept_id: str, feedback: str) -> None:
        project_id = state["id"]
        if state["status"] not in CONCEPT_STATUSES:
            raise AgentError("Revisi hanya dapat diminta setelah konsep logo tersedia.", 409)
        history = state["revisi"]
        if history["terpakai"] >= history["batas"]:
            raise AgentError(f"Batas {history['batas']} putaran revisi telah tercapai.", 409)
        concept = self._concept(state, concept_id)
        with self._acting(state, self.designer.name):
            plan = self.designer.plan_revision(feedback, concept, self.ctx)
        step = state["langkah"]["logo_designer"]
        step.update(status="berjalan", pesan="Menerapkan revisi logo...")
        state["status"] = "memproses"
        supervise(state)
        self._pass(state, "orchestrator", "logo_designer", f"Klien meminta revisi konsep {concept_id}: {clean(feedback, 200)}")
        self.db.event(project_id, self.designer.name, "mulai", {"tahap": "revisi"})
        self._checkpoint(state)
        try:
            with self._acting(state, self.designer.name):
                updated = self.designer.regenerate(state, self.ctx, concept, plan)
        except Exception as error:
            self.db.event(project_id, self.designer.name, "gagal", {"jenis": type(error).__name__, "tahap": "revisi"})
            raise
        state["konsep"] = [updated if item["id"] == concept_id else item for item in state["konsep"]]
        history["terpakai"] += 1
        history["riwayat"].append({"putaran": history["terpakai"], "konsep": concept_id, "versi": updated["versi"],
                                   "umpan_balik": feedback.strip()[:300], "ringkasan": plan["ringkasan"]})
        self._invalidate(state)
        state["status"] = "memilih_konsep"
        step.update(status="menunggu", pesan=f"Revisi {history['terpakai']} dari {history['batas']} diterapkan. "
                                             "Menunggu Anda memilih konsep.")
        self.db.event(project_id, self.designer.name, "revisi_selesai", {"putaran": history["terpakai"]})

    def select_concept(self, project_id: str, concept_id: str) -> dict:
        with self._exclusive(project_id) as state:
            self._select(state, concept_id)
            return state

    def _select(self, state: dict, concept_id: str) -> None:
        if state["status"] not in CONCEPT_STATUSES:
            raise AgentError("Konsep belum dapat dipilih pada tahap ini.", 409)
        self._concept(state, concept_id)
        if state["konsep_terpilih"] != concept_id:
            self._invalidate(state)
        state["konsep_terpilih"] = concept_id
        self.db.event(state["id"], "orchestrator", "konsep_dipilih", {"konsep": concept_id})
        self._advance(state)

    def direct(self, project_id: str, message: str) -> dict:
        """Pesan bebas klien kepada Orchestrator pada gerbang konsep: model bahasa menafsirkan, kode memvalidasi lalu menjalankannya."""
        with self._exclusive(project_id) as state:
            if self.ctx.llm.mock:
                raise AgentError("Pesan bebas ke Orchestrator membutuhkan model bahasa nyata (LLM_MODE=copilot atau "
                                 "openai_compatible). Pada mode mock gunakan tombol Pilih konsep dan Minta revisi.", 409)
            if state["status"] not in CONCEPT_STATUSES:
                raise AgentError("Pesan ke Orchestrator tersedia saat konsep logo menunggu keputusan Anda.", 409)
            text = clean(message, 300)
            if len(text) < 2:
                raise AgentError("Tulis pesan yang jelas untuk Orchestrator.")
            with self._acting(state, self.brain.name):
                route = self.brain.route(state, self.ctx, text)
            self._say(state, "klien", text)
            self._say(state, "orchestrator", route.balasan, route.tindakan)
            self.db.event(state["id"], "orchestrator", "pesan_klien", {"tindakan": route.tindakan})
            if route.tindakan == "pilih":
                self._select(state, route.konsep)
            elif route.tindakan == "revisi":
                self._revise(state, route.konsep, route.umpan_balik)
            return state

    def accept_qc(self, project_id: str) -> dict:
        with self._exclusive(project_id) as state:
            if state["status"] != "qc_gagal":
                raise AgentError("Tidak ada hasil pemeriksaan logo yang perlu diputuskan.", 409)
            state["qc_diabaikan"] = True
            self.db.event(project_id, "orchestrator", "qc_dilanjutkan_pengguna", {"catatan": "pengguna menerima risiko"})
            self._advance(state)
            return state

    def retry(self, project_id: str) -> dict:
        with self._exclusive(project_id) as state:
            if state["status"] != "perlu_tindakan":
                raise AgentError("Tidak ada langkah gagal yang dapat diulang.", 409)
            self._advance(state)
            return state

    # ---------- kendali dari kantor agent ----------
    def stop(self, project_id: str) -> dict:
        """Meminta proses yang sedang berjalan berhenti. Langkah yang sedang bekerja dihentikan sebelum panggilan model berikutnya,
        dan langkah berikutnya tidak dimulai; proyek lalu berstatus perlu tindakan dan dapat dilanjutkan dengan Coba lagi."""
        state = self.db.load(project_id)
        with self._registry:
            lock, stop = self._locks.get(project_id), self._stops.get(project_id)
        if lock is None or not lock.locked() or stop is None:
            raise AgentError("Tidak ada proses yang sedang berjalan pada proyek ini.", 409)
        if not stop.is_set():
            stop.set()
            self.db.event(project_id, "konsultan", "henti_diminta")
        return state

    def rerun(self, project_id: str, key: str) -> dict:
        """Mengulang satu langkah dari kantor agent; hasil langkah itu dan hasil sesudahnya dibuat ulang."""
        with self._exclusive(project_id) as state:
            self._rerun(state, key)
            return state

    def _rerun(self, state: dict, key: str) -> None:
        if key not in RERUN:
            raise AgentError("Langkah ini tidak dapat diulang.", 404)
        if state["profil"] is None or state["status"] == "wawancara":
            raise AgentError("Selesaikan wawancara terlebih dahulu.", 409)
        if state.get(RERUN_RESULT[key]) is None and state["langkah"][key]["status"] != "gagal":
            raise AgentError("Langkah ini belum pernah dijalankan, jadi belum dapat diulang.", 409)
        used = state.setdefault("ulang", {"terpakai": 0, "batas": self.settings.max_reruns})
        used["batas"] = self.settings.max_reruns
        if key in AI_STEPS:
            if used["terpakai"] >= used["batas"]:
                raise AgentError(f"Batas {used['batas']} kali ulangi langkah AI pada proyek ini telah tercapai.", 409)
            used["terpakai"] += 1
        self._reset_from(state, key)
        self.db.event(state["id"], "konsultan", "ulang_langkah", {"langkah": key})
        self._advance(state)

    def _reset_from(self, state: dict, key: str) -> None:
        """Menghapus hasil sebuah langkah beserta hasil sesudahnya agar dibuat ulang oleh _advance."""
        fields, folders, steps = RERUN[key]
        for field in fields:
            state[field] = None
        if key in AI_STEPS:
            notes = self._notes(state)
            notes.update(disajikan=False, rekomendasi=None, terkirim=False)
            state["qc_diabaikan"] = False
        for step in steps:
            state["langkah"][step].update(status="menunggu", pesan="")
        for folder in folders:
            self.assets.clear_prefix(state["id"], folder)

    def note(self, project_id: str, key: str, message: str, rerun: bool = False) -> dict:
        """Catatan konsultan untuk Brand Strategist atau Logo Designer. Catatan ikut dibaca model bahasa pada pengerjaan berikutnya;
        dengan rerun=True langkah itu langsung diulang memakai catatan tersebut."""
        if key not in NOTE_TARGETS:
            raise AgentError("Catatan hanya dapat dikirim ke Brand Strategist atau Logo Designer.", 404)
        with self._exclusive(project_id) as state:
            text = clean(message, 300)
            if len(text) < 3:
                raise AgentError("Tulis catatan yang jelas, minimal 3 karakter.")
            self._notes(state)["catatan_konsultan"][key] = text
            self._pass(state, "interview", key, text, kind="catatan")
            if rerun:
                self._rerun(state, key)
            return state

    # ---------- tautan pantau untuk klien (hanya baca) ----------
    def share(self, project_id: str) -> dict:
        with self._exclusive(project_id) as state:
            if not (state.get("pantau") or {}).get("token"):
                state["pantau"] = {"token": secrets.token_urlsafe(18), "dibuat": utc_now()}
                self.db.event(project_id, "konsultan", "pantau_dibagikan")
            return state

    def unshare(self, project_id: str) -> dict:
        with self._exclusive(project_id) as state:
            if state.pop("pantau", None):
                self.db.event(project_id, "konsultan", "pantau_dicabut")
            return state

    def shared(self, token: str) -> dict:
        """Proyek milik token pantau; token yang salah atau sudah dicabut tidak dibedakan dari proyek yang tidak ada."""
        if not 16 <= len(token) <= 64:
            raise ProjectNotFound("Tautan tidak berlaku.")
        for state in self.db.all():
            saved = (state.get("pantau") or {}).get("token")
            if saved and hmac.compare_digest(saved.encode(), token.encode()):
                return state
        raise ProjectNotFound("Tautan tidak berlaku.")

    def public_view(self, state: dict) -> dict:
        """Ringkasan proyek untuk klien: kemajuan, percakapan tim, dan gambar konsep, tanpa data internal atau tombol tindakan."""
        events = self.db.events(state["id"])
        talk = [{"waktu": item["waktu"], "dari": item["agent"], "ke": item["rincian"].get("ke"), "isi": item["rincian"].get("isi", "")}
                for item in events if item["peristiwa"] == "serah_terima" and item["rincian"].get("jenis") != "catatan"][-12:]
        messages = [{"waktu": item["waktu"], "isi": item["isi"]} for item in self._notes(state)["pesan"] if item["dari"] == "orchestrator"][-4:]
        concepts = [{"id": item["id"], "nama": item["arah_nama"], "gambar": item["aset"]["png"]} for item in state["konsep"] or []]
        return {
            "nama": (state.get("profil") or {}).get("nama_usaha") or "Proyek baru", "status": state["status"],
            "langkah": {key: {"nama": step["nama"], "status": step["status"], "pesan": step["pesan"]} for key, step in state["langkah"].items()},
            "percakapan": talk, "pesan": messages, "konsep": concepts, "konsep_terpilih": state.get("konsep_terpilih"),
            "mockup": [{"judul": item["judul"], "gambar": item["path"]} for item in state.get("mockup") or []],
            "ai": sum(1 for item in events if item["peristiwa"] == "ai_selesai"),
        }

    def public_asset(self, token: str, path: str) -> bytes:
        state = self.shared(token)
        AssetStore.check(state["id"], path)
        if path.split("/", 1)[0] not in PUBLIC_FOLDERS or not path.endswith(".png"):
            raise ProjectNotFound("Aset tidak ditemukan.")
        return self.assets.read(state["id"], path)

    # ---------- cek nama dan pendaftaran merek ----------
    def note_verification(self, project_id: str, channel: str, result: str, text: str) -> dict:
        """Mencatat hasil cek manual konsultan pada satu kanal (mesin pencari, Instagram, TikTok, WIPO, atau PDKI)."""
        with self._exclusive(project_id) as state:
            self.verifier.note(state, channel, result, text)
            return state

    def verify(self, project_id: str, reviewer: str | None) -> dict:
        """Menjalankan Verifikasi Brand: cek nama dan keabsahan hasil agent AI, lalu menyusun laporan PDF."""
        with self._exclusive(project_id) as state:
            self.verifier.run(state, reviewer)
            return state

    def register(self, project_id: str, status: str, applicant: str, classes: list[int], number: str, text: str) -> dict:
        """Mencatat pengurusan pendaftaran merek ke DJKI oleh konsultan."""
        with self._exclusive(project_id) as state:
            self.verifier.register(state, status, applicant, classes, number, text)
            return state

    def rename(self, project_id: str, name: str) -> dict:
        """Mengganti nama brand, mis. karena nama lama sudah dipakai. Cek nama diulang dari awal, dan strategi serta logo yang
        memuat nama lama dibuat ulang tanpa mengurangi jatah ulangi langkah."""
        with self._exclusive(project_id) as state:
            profile = state.get("profil")
            if not profile or state["status"] == "wawancara":
                raise AgentError("Selesaikan wawancara terlebih dahulu.", 409)
            new, old = clean(name, 40), profile["nama_usaha"]
            if lacks_name(new):
                raise AgentError("Tulis nama brand baru yang jelas.", 422)
            if new.casefold() == old.casefold():
                raise AgentError("Nama baru sama dengan nama sekarang.", 422)
            self.verifier.check_rename(state)
            try:
                updated = BrandProfile(**{**profile, "nama_usaha": new}).model_dump()
            except ValidationError as error:
                raise AgentError(error.errors()[0]["msg"].removeprefix("Value error, "), 422) from error
            self.verifier.renamed(state, old)
            state["profil"] = updated
            if (state.get("wawancara") or {}).get("jawaban"):
                state["wawancara"]["jawaban"]["nama_usaha"] = updated["nama_usaha"]
            self.db.event(project_id, "konsultan", "nama_diganti", {"lama": old, "baru": updated["nama_usaha"]})
            self._pass(state, "interview", "orchestrator", f"Nama brand diganti dari {old} menjadi {updated['nama_usaha']}.")
            if state.get("strategi") is not None or state["langkah"]["strategist"]["status"] == "gagal":
                self._notes(state)["arahan"] = None
                self._reset_from(state, "strategist")
                self._advance(state)
            return state

    # ---------- alur kerja ----------
    def _advance(self, state: dict) -> None:
        """Menjalankan agent dan modul berikutnya sampai butuh keputusan klien, gagal, atau selesai."""
        state["kesalahan"] = None
        steps = state["langkah"]
        if state["profil"] is None:
            state["status"] = "wawancara"
            return
        # Status gerbang lama tidak boleh terlihat saat agent bekerja; setiap jalur keluar menetapkan status akhirnya.
        state["status"] = "memproses"
        supervise(state)
        if not self._handoff(state):
            return
        if any(state[field] is None for field in ("strategi", "arah", "warna")) and not self._run(
                state, "strategist", self.strategist, lambda: self.strategist.run(state, self.ctx),
                lambda value: state.update(value)):
            return
        if state["konsep"] is None and not self._run(
                state, "logo_designer", self.designer, lambda: self.designer.design(state, self.ctx),
                lambda value: state.update(konsep=value)):
            return
        if state["konsep_terpilih"] is None:
            self._present(state)
            steps["logo_designer"].update(status="menunggu", pesan="Menunggu Anda memilih satu konsep atau meminta revisi.")
            state["status"] = "memilih_konsep"
            return
        concept = self._concept(state, state["konsep_terpilih"])
        if (state["varian"] is None or state["qc"] is None) and not self._run(
                state, "logo_designer", self.designer, lambda: self.designer.finish(state, self.ctx, concept),
                lambda value: state.update(value)):
            return
        qc = state["qc"]
        overridden = qc["status"] == "gagal" and state["qc_diabaikan"]
        failed = qc["status"] == "gagal" and not overridden
        steps["logo_designer"].update(
            status="gagal" if failed else "selesai",
            pesan=QC_SUMMARY[qc["status"]] + (" Dilanjutkan atas keputusan Anda." if overridden else ""))
        if failed:
            state["status"] = "qc_gagal"
            return

        drafting = self._draft_copy(state)
        for key, module, field in (("export", self.exporter, "ekspor"), ("mockup", self.mockups, "mockup"),
                                   ("guideline", self.guideline, "panduan")):
            if state[field] is None and not self._run(
                    state, key, module, lambda m=module, k=key: self._operate(state, k, m, drafting),
                    lambda value, f=field: state.update({f: value})):
                return
        self._pass(state, "guideline", "orchestrator",
                   f"Brand Guideline ({state['panduan'].get('halaman', '-')} halaman) selesai. Paket brand lengkap.")
        self._deliver(state)
        state["status"] = "selesai"
        steps["orchestrator"].update(status="selesai", pesan="Paket brand lengkap dan siap dikirim ke klien.")
        self._pass(state, "orchestrator", "interview", f"Paket brand {brand_name(state)} lengkap dan siap dikirim ke klien. "
                                                       "Langkah berikutnya: jalankan Verifikasi Brand.")
        self.db.event(state["id"], "orchestrator", "proyek_selesai")

    def _draft_copy(self, state: dict) -> Future | None:
        """Dengan model bahasa nyata, teks panduan brand mulai ditulis selagi Export dan Mockup bekerja, karena penulisannya tidak
        bergantung pada keduanya. Penulis memakai salinan state; hasilnya baru dipakai oleh langkah Guideline."""
        if self.ctx.llm.mock or state["panduan"] is not None or state.get("salinan") is not None:
            return None
        pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="salinan-panduan")
        snapshot, stop = copy.deepcopy(state), self._stops.get(state["id"])

        def write():
            with acting(self.db, snapshot["id"], self.strategist.name, stop):
                return self.strategist.write_copy(snapshot, self.ctx)

        job = pool.submit(write)
        pool.shutdown(wait=False)
        return job

    def _operate(self, state: dict, key: str, module, drafting: Future | None = None):
        """Menjalankan satu modul. Dengan model bahasa nyata, teks panduan brand ditulis Brand Strategist lebih dulu."""
        if key == "guideline" and not self.ctx.llm.mock and state.get("salinan") is None:
            if drafting is not None:
                state["salinan"] = drafting.result()
            else:
                with self._acting(state, self.strategist.name):
                    state["salinan"] = self.strategist.write_copy(state, self.ctx)
            self.db.event(state["id"], self.strategist.name, "salinan_dibuat")
        return module.run(state, self.ctx)

    # ---------- Orchestrator berbasis model bahasa ----------
    @staticmethod
    def _notes(state: dict) -> dict:
        notes = state.setdefault("orkestrator", new_orchestration())
        for key, value in new_orchestration().items():
            notes.setdefault(key, value)
        return notes

    def _say(self, state: dict, who: str, text: str, action: str | None = None) -> None:
        messages = self._notes(state)["pesan"]
        messages.append({"dari": who, "isi": clean(text, 900), "waktu": utc_now(), "tindakan": action})
        del messages[:-MAX_MESSAGES]

    def _handoff(self, state: dict) -> bool:
        """Orchestrator menerima profil dari Interview Agent.

        Dengan model bahasa nyata ia menilai profil lalu memberi arahan ke tim, atau menanyakan ulang ke klien (paling banyak
        sekali per proyek). Mengembalikan False bila alur berhenti: kembali ke wawancara atau langkah gagal.
        """
        notes = self._notes(state)
        if not self.ctx.llm.mock and state["strategi"] is None and notes["arahan"] is None:
            try:
                with self._acting(state, self.brain.name):
                    plan = self.brain.plan(state, self.ctx)
            except (AgentError, ModelError) as error:
                return self._fail(state, "orchestrator", self.brain.name, str(error), type(error).__name__)
            except Exception as error:  # noqa: BLE001 - kegagalan tak terduga tidak boleh menjatuhkan seluruh proyek
                logger.exception("Orchestrator gagal menyusun rencana")
                return self._fail(state, "orchestrator", self.brain.name,
                                  "Terjadi kesalahan internal pada langkah ini. Coba lagi.", type(error).__name__)
            if plan.keputusan == "tanya_ulang":
                notes["tanya_ulang"] += 1
                self.interview.reopen(state, plan.pertanyaan)
                self._say(state, "orchestrator", plan.pertanyaan, "tanya_ulang")
                self.db.event(state["id"], "orchestrator", "tanya_ulang")
                state["status"] = "wawancara"
                return False
            notes["arahan"] = {"ringkasan": plan.ringkasan, **plan.arahan.model_dump(), "perhatian": plan.perhatian}
            self._say(state, "orchestrator", f"Profil klien sudah lengkap. {plan.ringkasan}".strip(), "arahan")
            self.db.event(state["id"], "orchestrator", "arahan_dibuat")
        if state["langkah"]["interview"]["status"] != "selesai":
            state["langkah"]["interview"].update(status="selesai", pesan="Profil brand lengkap.")
            self.db.event(state["id"], self.interview.name, "profil_selesai")
        return True

    def _present(self, state: dict) -> None:
        notes = self._notes(state)
        if self.ctx.llm.mock or notes["disajikan"]:
            return
        try:
            with self._acting(state, self.brain.name):
                result = self.brain.present(state, self.ctx)
        except Exception:  # noqa: BLE001 - presentasi hanya pelengkap; gerbang keputusan klien tetap berfungsi tanpanya
            logger.warning("Orchestrator gagal menyusun presentasi konsep.", exc_info=True)
            return
        notes["disajikan"], notes["rekomendasi"] = True, result.rekomendasi
        self._say(state, "orchestrator", result.pesan, "presentasi")
        self.db.event(state["id"], "orchestrator", "presentasi_konsep", {"rekomendasi": result.rekomendasi})

    def _deliver(self, state: dict) -> None:
        notes = self._notes(state)
        if self.ctx.llm.mock or notes["terkirim"]:
            return
        try:
            with self._acting(state, self.brain.name):
                result = self.brain.deliver(state, self.ctx)
        except Exception:  # noqa: BLE001 - pesan penutup hanya pelengkap; paket brand tetap dikirim tanpanya
            logger.warning("Orchestrator gagal menyusun pesan penutup.", exc_info=True)
            return
        notes["terkirim"] = True
        self._say(state, "orchestrator", result.pesan, "kirim")
        self.db.event(state["id"], "orchestrator", "pesan_akhir")

    def _run(self, state: dict, key: str, worker, produce, store) -> bool:
        """Menjalankan satu agent atau modul, mencatat status dan peristiwa, serta menghentikan alur bila gagal.

        Status disimpan di setiap perubahan agar antarmuka dapat menampilkan kemajuan secara langsung.
        """
        step = state["langkah"][key]
        stop = self._stops.get(state["id"])
        if stop is not None and stop.is_set():
            return self._fail(state, key, worker.name, STOPPED, "Dihentikan")
        brief = self._brief_for(state, key)
        if brief:
            self._pass(state, brief[0], key, brief[1])
        step.update(status="berjalan", pesan="")
        self.db.event(state["id"], worker.name, "mulai")
        self._checkpoint(state)
        started = time.monotonic()
        try:
            with self._acting(state, worker.name):
                store(produce())
        except (AgentError, ModelError) as error:
            if stop is not None and stop.is_set():
                return self._fail(state, key, worker.name, STOPPED, "Dihentikan")
            return self._fail(state, key, worker.name, str(error), type(error).__name__)
        except Exception as error:  # noqa: BLE001 - kegagalan tak terduga tidak boleh menjatuhkan seluruh proyek
            logger.exception("%s gagal", worker.name)
            return self._fail(state, key, worker.name, "Terjadi kesalahan internal pada langkah ini. Coba lagi.",
                              type(error).__name__)
        step.update(status="selesai", pesan=self._summary(state, key))
        self.db.event(state["id"], worker.name, "selesai", {"detik": round(time.monotonic() - started, 2)})
        self._checkpoint(state)
        return True

    def _checkpoint(self, state: dict) -> None:
        try:
            self.db.save(state)
        except ProjectNotFound:
            pass

    def _acting(self, state: dict, agent: str):
        """Cakupan aktivitas model bahasa: panggilan di dalamnya tercatat atas nama agent dan dapat dihentikan konsultan."""
        return acting(self.db, state["id"], agent, self._stops.get(state["id"]))

    def _event_agent(self, key: str) -> str:
        return {"orchestrator": "orchestrator", "interview": "konsultan", "strategist": self.strategist.name,
                "logo_designer": self.designer.name, "export": self.exporter.name, "mockup": self.mockups.name,
                "guideline": self.guideline.name}[key]

    def _pass(self, state: dict, sender: str, receiver: str, text: str, kind: str = "serah") -> None:
        """Pesan serah terima antaranggota tim (agent, modul, atau konsultan) yang tampil di kantor agent."""
        message = clean(text, 300)
        if message:
            self.db.event(state["id"], self._event_agent(sender), "serah_terima", {"ke": receiver, "isi": message, "jenis": kind})

    def _brief_for(self, state: dict, key: str) -> tuple[str, str] | None:
        """Pesan yang menyertai pekerjaan saat diserahkan ke sebuah langkah: dari siapa dan isinya."""
        profile = state.get("profil") or {}
        name, brief = profile.get("nama_usaha") or "klien", guidance(state) or {}
        if key == "strategist":
            return "orchestrator", brief.get("strategist") or (
                f"Tolong susun strategi, tagline, palet, dan font untuk {name} ({profile.get('bidang', '-')}).")
        if key == "logo_designer" and state["konsep"] is None:
            strategy, colors = state.get("strategi") or {}, state.get("warna") or {}
            fonts = " + ".join(item["nama"] for item in colors.get("tipografi", []))
            positioning = strategy.get("positioning", "")
            if len(positioning) > 140:
                positioning = positioning[:140].rsplit(" ", 1)[0].rstrip(",;") + "\u2026"
            text = f"Strategi {name} siap. {positioning} Font: {fonts or '-'}."
            if brief.get("logo_designer"):
                text += f" Arahan: {brief['logo_designer']}"
            return "strategist", text + " Silakan rancang empat konsep logo."
        if key == "logo_designer":
            concept = self._concept(state, state["konsep_terpilih"])
            return "orchestrator", (f"Klien memilih konsep {concept['id']} ({concept['arah_nama']}). Siapkan logo final, versi ikon, "
                                    "dan hitam-putih, lalu periksa ejaannya.")
        if key == "export":
            qc = (state.get("qc") or {}).get("status", "")
            return "logo_designer", f"Logo final siap ({QC_SUMMARY.get(qc, 'sudah diperiksa').rstrip('.').lower()}). Silakan ekspor."
        if key == "mockup":
            return "export", f"{len((state.get('ekspor') or {}).get('berkas', []))} berkas logo siap. Pasang logo pada mockup yang cocok."
        if key == "guideline":
            return "mockup", f"{len(state.get('mockup') or [])} mockup siap. Susun Brand Guideline."
        return None

    def _fail(self, state: dict, key: str, worker: str, message: str, kind: str) -> bool:
        state["langkah"][key].update(status="gagal", pesan=message)
        state["status"] = "perlu_tindakan"
        state["kesalahan"] = {"agent": state["langkah"][key]["nama"], "pesan": message}
        self.db.event(state["id"], worker, "gagal", {"jenis": kind})
        self._checkpoint(state)
        return False

    @staticmethod
    def _summary(state: dict, key: str) -> str:
        summaries = {
            "strategist": lambda: f"Strategi, {len(state['strategi']['tagline'])} tagline, {len(state['arah'])} arah desain, palet, dan font siap.",
            "logo_designer": lambda: (f"{len(state['konsep'])} konsep logo dibuat." if state["varian"] is None
                                      else "Logo final dan pemeriksaan selesai."),
            "export": lambda: f"{len(state['ekspor']['berkas'])} berkas ekspor dibuat.",
            "mockup": lambda: f"{len(state['mockup'])} mockup dibuat.",
            "guideline": lambda: "Brand Guideline dibuat.",
        }
        return summaries.get(key, lambda: "Selesai.")()

    @staticmethod
    def _concept(state: dict, concept_id: str) -> dict:
        for item in state["konsep"] or []:
            if item["id"] == concept_id:
                return item
        raise AgentError("Konsep logo tidak ditemukan.", 404)

    def _invalidate(self, state: dict) -> None:
        """Menghapus hasil hilir ketika konsep terpilih berubah agar tidak ada aset yang usang."""
        for key in DOWNSTREAM_KEYS:
            state[key] = None
        state["konsep_terpilih"] = None
        state["qc_diabaikan"] = False
        self._notes(state)["terkirim"] = False
        for key in DOWNSTREAM_STEPS:
            state["langkah"][key].update(status="menunggu", pesan="")
        for folder in DOWNSTREAM_FOLDERS:
            self.assets.clear_prefix(state["id"], folder)

    @contextmanager
    def _exclusive(self, project_id: str):
        """Satu operasi per proyek. Input pengguna yang ditolak tidak mengubah status tersimpan."""
        self.db.load(project_id)
        with self._registry:
            lock = self._locks.setdefault(project_id, threading.Lock())
        if not lock.acquire(blocking=False):
            raise AgentError("Proyek sedang diproses. Tunggu hingga selesai.", 409)
        with self._registry:
            self._stops[project_id] = threading.Event()
        try:
            state = self.db.load(project_id)
            snapshot = copy.deepcopy(state)
            try:
                yield state
            except Exception:
                snapshot["panggilan_gambar"] = state.get("panggilan_gambar", snapshot["panggilan_gambar"])
                state = snapshot
                raise
            finally:
                try:
                    self.db.save(state)
                except ProjectNotFound:
                    pass
        finally:
            with self._registry:
                self._stops.pop(project_id, None)
            lock.release()

    # ---------- keluaran ----------
    def view(self, state: dict) -> dict:
        data = copy.deepcopy(state)
        for concept in data["konsep"] or []:
            concept.pop("spec", None)
            concept.pop("glyph", None)
            concept["bebas"] = bool(concept.pop("komposisi", None))
            font = (concept.get("penyesuaian") or {}).get("font") or (concept.get("rancangan") or {}).get("huruf")
            concept["huruf_nama"] = LOGO_FONTS[font]["nama"] if concept.get("mode") == "vektor" and font in LOGO_FONTS else None
        if data["wawancara"]:
            data["wawancara"]["berikutnya"] = self.interview.next_field(data["wawancara"])
            answers = data["wawancara"].pop("jawaban", None) or {}
            # Data yang sudah tertangkap ditampilkan agar klien melihat langsung bahwa satu pesannya sudah dipahami.
            data["wawancara"]["terisi"] = {key: answers[key] for key in FIELDS if key in answers}
        data["unduhan"] = state["status"] == "selesai"
        data.pop("paket", None)
        data["verifikasi"] = self.verifier.view(state)
        data["kuota"] = {
            "revisi": {"terpakai": state["revisi"]["terpakai"], "batas": state["revisi"]["batas"]},
            "gambar": {"terpakai": state["panggilan_gambar"], "batas": self.settings.max_image_calls},
            "ulang": {"terpakai": (state.get("ulang") or {}).get("terpakai", 0), "batas": self.settings.max_reruns},
        }
        return data

    def package(self, project_id: str) -> bytes:
        state = self.db.load(project_id)
        if state["status"] != "selesai":
            raise AgentError("Paket belum lengkap. Selesaikan seluruh alur terlebih dahulu.", 409)
        selected = self._concept(state, state["konsep_terpilih"])
        summary = {
            "nama": brand_name(state), "profil": state["profil"], "strategi": state["strategi"],
            "palet": state["warna"]["palet"], "tipografi": state["warna"]["tipografi"],
            "pemeriksaan_logo": state["qc"], "cek_merek": {"tautan": PDKI_URL}, "dibuat": state["dibuat"],
        }
        mockups = ", ".join(item["judul"] for item in state.get("mockup") or []) or "media brand"
        verification = self.verifier.package_files(state)
        summary_extra = self.verifier.package_summary(state)
        if summary_extra:
            summary["verifikasi"] = summary_extra
        readme = (
            "Kawan Brand - paket brand\n\n"
            "Berkas dibuat otomatis sebagai draf awal. Tinjau sebelum dipakai.\n"
            "- ekspor/: logo SVG/PNG, favicon, dan foto profil media sosial.\n"
            f"- mockup/: pratinjau realistis logo yang disesuaikan dengan jenis usaha ({mockups}); render komputer, bukan foto produk jadi.\n"
            "- brand_guideline/: Brand Guideline (PDF).\n"
            + ("- verifikasi/: laporan Verifikasi Brand (cek nama dan keabsahan hasil AI); berlaku pada tanggal pemeriksaannya.\n" if verification else "")
            + "- ringkasan_brand.json: profil, strategi, palet, tipografi, pemeriksaan logo, dan tautan cek merek.\n\n"
            f"Cek merek: Kawan Brand TIDAK mencari merek terdaftar. Periksa nama dan logo di PDKI (DJKI): {PDKI_URL}\n"
            "Periksa lisensi font dan minta bukti cetak sebelum produksi.\n"
        )
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("README.txt", readme)
            archive.writestr("ringkasan_brand.json", json.dumps(summary, ensure_ascii=False, indent=2))
            for path in (*self.assets.files(project_id, ("ekspor", "mockup", "panduan")), *verification):
                # Folder penyimpanan internal tetap "panduan/"; di paket klien namanya brand_guideline/.
                name = "brand_guideline/" + path.removeprefix("panduan/") if path.startswith("panduan/") else path
                archive.writestr(name, self.assets.read(project_id, path))
            archive.writestr("konsep/logo_terpilih.png", self.assets.read(project_id, selected["aset"]["png"]))
        return buffer.getvalue()
