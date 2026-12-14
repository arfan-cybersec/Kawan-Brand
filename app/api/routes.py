import hashlib
import io
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from app.agents.orchestrator import Orchestrator
from app.core.database import CONTENT_TYPES, AssetStore
from app.verifikasi.nama import HASIL_MANUAL, KANAL


router = APIRouter(prefix="/api")


class ChatIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pesan: str = Field(min_length=1, max_length=300)


class InterviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cara: Literal["tatap_muka", "online"]
    pewawancara: str = Field(min_length=2, max_length=60)
    nama_usaha: str = Field(min_length=2, max_length=40)
    bidang: str = Field(min_length=2, max_length=200)
    produk: str = Field(min_length=2, max_length=200)
    target_pasar: str = Field(default="", max_length=200)
    gaya: list[str] = Field(default_factory=list, max_length=8)
    warna_dihindari: list[str] = Field(default_factory=list, max_length=8)
    cerita: str = Field(default="", max_length=300)
    pesaing: list[str] = Field(default_factory=list, max_length=6)
    kesan_dihindari: list[str] = Field(default_factory=list, max_length=6)


class RevisionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    konsep_id: str = Field(pattern=r"^k[1-4]$")
    pesan: str = Field(min_length=3, max_length=300)


class DirectIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pesan: str = Field(min_length=2, max_length=300)


class RenameIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nama_usaha: str = Field(min_length=2, max_length=40)


class RegistrationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["diajukan", "terdaftar", "ditolak"]
    pemohon: Literal["umk", "umum"] = "umk"
    kelas: list[int] = Field(default_factory=list, max_length=10)
    nomor: str = Field(default="", max_length=30)
    catatan: str = Field(default="", max_length=200)


class ManualCheckIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kanal: str = Field(pattern="^(" + "|".join(KANAL) + ")$")
    hasil: str = Field(pattern="^(" + "|".join(HASIL_MANUAL) + ")$")
    catatan: str = Field(default="", max_length=200)


class VerifyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    peninjau: str = Field(min_length=2, max_length=60)


class AgentVerifyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["agen"]


class NoteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent: Literal["strategist", "logo_designer"]
    pesan: str = Field(min_length=3, max_length=300)
    ulang: bool = False


TOKEN = r"^[A-Za-z0-9_\-]{16,64}$"


def orchestrator(request: Request) -> Orchestrator:
    return request.app.state.orchestrator


def respond(orch: Orchestrator, state: dict) -> dict:
    return orch.view(state)


@router.get("/status", summary="Mode aplikasi")
def status(orch: Orchestrator = Depends(orchestrator)):
    settings = orch.settings
    return {"model_bahasa": settings.llm_mode, "model_gambar": settings.image_mode,
            "batas_revisi": settings.max_revisions, "batas_gambar": settings.max_image_calls,
            "agent": 4, "modul": 3}


@router.get("/proyek", summary="Daftar proyek beserta kemajuan, agent yang bekerja, dan tanda menunggu Anda")
def list_projects(orch: Orchestrator = Depends(orchestrator)):
    def summary(s: dict) -> dict:
        empty = s["status"] == "wawancara" and not any(item["peran"] == "pengguna" for item in (s.get("wawancara") or {}).get("riwayat", []))
        steps = [step for key, step in s["langkah"].items() if key != "orchestrator"]
        working = next((step["nama"] for step in steps if step["status"] == "berjalan"), None)
        return {"id": s["id"], "dibuat": s["dibuat"], "status": s["status"],
                "nama": (s.get("profil") or {}).get("nama_usaha") or "Proyek baru", "kosong": empty,
                "kemajuan": {"selesai": sum(step["status"] == "selesai" for step in steps), "total": len(steps)},
                "bekerja": working if s["status"] == "memproses" else None,
                "menunggu_anda": s["status"] in {"memilih_konsep", "qc_gagal", "perlu_tindakan"} or (s["status"] == "wawancara" and not empty)}

    return [summary(s) for s in orch.db.all()]


@router.post("/proyek", status_code=201, summary="Membuat proyek brand baru")
def create_project(orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.create())


@router.get("/proyek/{project_id}", summary="Status proyek; dengan jejak=true ikut memuat jejak aktivitas")
def get_project(project_id: str, jejak: bool = Query(False), orch: Orchestrator = Depends(orchestrator)):
    data = respond(orch, orch.get(project_id))
    if jejak:
        # Status dibaca lebih dulu. Peristiwa selalu ditulis sebelum status disimpan, jadi jejak tidak pernah tertinggal dari status.
        data["jejak"] = orch.db.events(project_id)
    return data


@router.delete("/proyek/{project_id}", status_code=204, summary="Menghapus proyek dan seluruh asetnya")
def delete_project(project_id: str, orch: Orchestrator = Depends(orchestrator)):
    orch.delete(project_id)
    return Response(status_code=204)


@router.get("/proyek/{project_id}/jejak", summary="Jejak aktivitas agent")
def trail(project_id: str, orch: Orchestrator = Depends(orchestrator)):
    return orch.db.events(project_id)


@router.post("/proyek/{project_id}/wawancara", summary="Mencatat hasil wawancara langsung oleh konsultan (tatap muka atau online)")
def record_interview(project_id: str, body: InterviewIn, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.record_interview(project_id, body.model_dump()))


@router.post("/proyek/{project_id}/chat", summary="Menjawab pertanyaan Interview Agent (wawancara AI lama; tidak dipakai tampilan web)")
def chat(project_id: str, body: ChatIn, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.chat(project_id, body.pesan))


@router.post("/proyek/{project_id}/revisi", summary="Meminta revisi satu konsep logo")
def revise(project_id: str, body: RevisionIn, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.revise(project_id, body.konsep_id, body.pesan))


@router.post("/proyek/{project_id}/arahan", summary="Menulis pesan bebas kepada Orchestrator (model bahasa menafsirkan: pilih, revisi, atau jawab)")
def direct(project_id: str, body: DirectIn, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.direct(project_id, body.pesan))


@router.post("/proyek/{project_id}/konsep/{concept_id}/pilih", summary="Memilih konsep logo dan melanjutkan alur")
def select(project_id: str, concept_id: str, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.select_concept(project_id, concept_id))


@router.post("/proyek/{project_id}/qc/lanjutkan", summary="Melanjutkan meski pemeriksaan logo gagal, atas keputusan pengguna")
def accept_qc(project_id: str, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.accept_qc(project_id))


@router.post("/proyek/{project_id}/lanjutkan", summary="Mengulang langkah yang gagal")
def retry(project_id: str, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.retry(project_id))


@router.post("/proyek/{project_id}/hentikan", summary="Menghentikan proses yang sedang berjalan (kantor agent)")
def stop(project_id: str, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.stop(project_id))


@router.post("/proyek/{project_id}/langkah/{key}/ulang", summary="Mengulang satu langkah beserta hasil sesudahnya (kantor agent)")
def rerun(project_id: str, key: str, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.rerun(project_id, key))


@router.post("/proyek/{project_id}/catatan", summary="Catatan konsultan untuk Brand Strategist atau Logo Designer, dapat langsung diulang")
def note(project_id: str, body: NoteIn, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.note(project_id, body.agent, body.pesan, body.ulang))


@router.post("/proyek/{project_id}/pantau", summary="Membuat tautan pantau hanya-baca untuk klien")
def share(project_id: str, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.share(project_id))


@router.delete("/proyek/{project_id}/pantau", summary="Mencabut tautan pantau klien")
def unshare(project_id: str, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.unshare(project_id))


@router.get("/pantau/{token}", summary="Kemajuan proyek untuk klien (hanya baca)")
def public_project(token: str = Path(pattern=TOKEN), orch: Orchestrator = Depends(orchestrator)):
    return orch.public_view(orch.shared(token))


@router.get("/pantau/{token}/aset/{path:path}", summary="Gambar konsep atau mockup untuk klien")
def public_asset(path: str, token: str = Path(pattern=TOKEN), orch: Orchestrator = Depends(orchestrator)):
    return Response(orch.public_asset(token, path), media_type="image/png",
                    headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-cache"})


@router.post("/proyek/{project_id}/ganti-nama", summary="Mengganti nama brand (mis. karena sudah dipakai); cek nama, strategi, dan logo diulang")
def rename(project_id: str, body: RenameIn, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.rename(project_id, body.nama_usaha))


@router.post("/proyek/{project_id}/verifikasi/pendaftaran", summary="Mencatat pendaftaran merek ke DJKI: diajukan, terdaftar, atau ditolak")
def register(project_id: str, body: RegistrationIn, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.register(project_id, body.status, body.pemohon, body.kelas, body.nomor, body.catatan))


@router.post("/proyek/{project_id}/verifikasi/manual", summary="Mencatat hasil cek manual Verifikasi Brand (Instagram, TikTok, PDKI, WIPO, mesin pencari)")
def note_verification(project_id: str, body: ManualCheckIn, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.note_verification(project_id, body.kanal, body.hasil, body.catatan))


@router.post("/proyek/{project_id}/verifikasi/jalankan", summary="Menjalankan Verifikasi Brand: cek nama dan keabsahan hasil agent AI")
def verify(project_id: str, body: VerifyIn | AgentVerifyIn, orch: Orchestrator = Depends(orchestrator)):
    return respond(orch, orch.verify(project_id, body.peninjau if isinstance(body, VerifyIn) else None))


@router.get("/proyek/{project_id}/aset/{path:path}", summary="Mengambil satu aset")
def asset(project_id: str, path: str, request: Request, unduh: bool = Query(False), orch: Orchestrator = Depends(orchestrator)):
    orch.db.load(project_id)
    AssetStore.check(project_id, path)
    data = orch.assets.read(project_id, path)
    extension = path.rsplit(".", 1)[1]
    # Tampilan web meminta aset dengan ?v= berisi versi proyek, jadi aset boleh disimpan peramban dan tidak diunduh ulang setiap
    # kali tab berpindah; tanpa penanda versi (tautan lama, unduhan) aset selalu diperiksa ulang ke server.
    etag = '"' + hashlib.sha256(data).hexdigest()[:24] + '"'
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag})
    cache = "private, max-age=86400" if request.query_params.get("v") else "private, no-cache"
    headers = {"X-Content-Type-Options": "nosniff", "Cache-Control": cache, "ETag": etag}
    if extension == "svg":
        headers["Content-Security-Policy"] = "sandbox; default-src 'none'; style-src 'unsafe-inline'"
    filename = path.rsplit("/", 1)[-1]
    headers["Content-Disposition"] = f'{"attachment" if unduh else "inline"}; filename="{filename}"'
    return Response(data, media_type=CONTENT_TYPES[extension], headers=headers)


@router.get("/proyek/{project_id}/unduh", summary="Mengunduh seluruh paket brand sebagai ZIP")
def download(project_id: str, orch: Orchestrator = Depends(orchestrator)):
    data = orch.package(project_id)
    return Response(io.BytesIO(data).getvalue(), media_type="application/zip", headers={
        "Content-Disposition": f'attachment; filename="paket_brand_{project_id[:8]}.zip"',
        "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})
