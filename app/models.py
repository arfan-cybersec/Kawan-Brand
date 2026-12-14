import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.render.glyph_ai import clean_glyph


LATIN = "A-Za-zÀ-ÖØ-öø-ÿ0-9"
NAME_RE = re.compile(rf"^[{LATIN}][{LATIN} &'.\-]{{0,38}}[{LATIN}.]$")
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f<>]")


def clean(value: str, limit: int = 200) -> str:
    """Membersihkan karakter kontrol dan tanda kurung sudut dari teks pengguna."""
    return re.sub(r"\s+", " ", CONTROL.sub(" ", value)).strip()[:limit]


def valid_name(value: str) -> str:
    value = re.sub(r"\s+", " ", value).strip()
    if len(value) > 40:
        raise ValueError("Nama usaha maksimal 40 karakter.")
    if not NAME_RE.fullmatch(value):
        raise ValueError(
            "Nama usaha harus 2-40 karakter huruf Latin, angka, spasi, &, apostrof, titik, atau tanda hubung."
        )
    return value


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


class BrandProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nama_usaha: str
    bidang: str = Field(min_length=2, max_length=200)
    produk: str = Field(min_length=2, max_length=200)
    target_pasar: str = Field(min_length=2, max_length=200)
    gaya: list[str] = Field(default_factory=list, max_length=8)
    warna_dihindari: list[str] = Field(default_factory=list, max_length=8)
    # Brief pembeda (opsional): makna nama, asal-usul, atau keunggulan; nama pesaing; dan kesan yang tidak boleh muncul pada logo.
    # Brief yang spesifik adalah penangkal utama logo generik (docs/studi-literatur-logo.md, bagian E).
    cerita: str = Field(default="", max_length=300)
    pesaing: list[str] = Field(default_factory=list, max_length=6)
    kesan_dihindari: list[str] = Field(default_factory=list, max_length=6)

    @field_validator("nama_usaha")
    @classmethod
    def _valid_name(cls, value: str) -> str:
        return valid_name(value)

    @field_validator("cerita", mode="before")
    @classmethod
    def _story(cls, value: Any) -> Any:
        return clean(value, 300) if isinstance(value, str) else value

    @field_validator("pesaing", "kesan_dihindari", mode="before")
    @classmethod
    def _brief_items(cls, value: Any) -> Any:
        if not isinstance(value, list):
            return value
        return list(dict.fromkeys(item for item in (clean(text, 60) for text in value if isinstance(text, str)) if item))[:6]


class Strategy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    positioning: str = Field(min_length=10, max_length=500)
    nilai: list[str] = Field(min_length=3, max_length=5)
    karakter: list[str] = Field(min_length=3, max_length=5)
    gaya_bahasa: str = Field(min_length=5, max_length=400)
    tagline: list[str] = Field(min_length=3, max_length=5)

    @field_validator("positioning", "gaya_bahasa")
    @classmethod
    def _clean_text(cls, value: str) -> str:
        return clean(value, 500)

    @field_validator("nilai", "karakter", "tagline")
    @classmethod
    def _clean_list(cls, values: list[str]) -> list[str]:
        cleaned = [clean(item, 80) for item in values]
        if any(len(item) < 2 for item in cleaned):
            raise ValueError("Item tidak boleh kosong.")
        return cleaned


class DirectionText(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    deskripsi: str = Field(min_length=10, max_length=400)
    alasan: str = Field(min_length=5, max_length=300)

    @field_validator("deskripsi", "alasan")
    @classmethod
    def _clean_text(cls, value: str) -> str:
        return clean(value, 400)


class StrategyDraft(Strategy):
    """Keluaran model bahasa untuk Brand Strategist: fondasi brand, teks empat arah desain, serta pilihan palet dan font."""
    model_config = ConfigDict(extra="ignore")
    arah: list[DirectionText] = Field(min_length=4, max_length=4)
    # Palet dan font opsional serta divalidasi secara toleran oleh Strategist; bila kosong atau tidak valid dipakai palet aturan.
    palet: Any = None
    font: Any = None


class Adjustments(BaseModel):
    """Perubahan desain yang dapat diterapkan secara deterministik oleh Logo Designer."""
    model_config = ConfigDict(extra="ignore")
    warmth: int = Field(default=0, ge=-2, le=2)
    saturation: float = Field(default=0.0, ge=-0.6, le=0.6)
    lightness: float = Field(default=0.0, ge=-0.3, le=0.3)
    simplify: int = Field(default=0, ge=0, le=2)
    font: str | None = None
    layout: Literal["stacked", "horizontal", "emblem", "plakat", "kata", "ribbon", "blok", "apit", "kartu", "tingkat"] | None = None
    badge: Literal["none", "circle", "ring", "octagon", "square", "hex", "shield", "arch", "hexv", "pentagon", "diamond", "scallop"] | None = None
    motif: str | None = None
    mark_scale: float = Field(default=1.0, ge=0.7, le=1.25)
    case: Literal["upper", "lower", "asis"] | None = None

    @field_validator("font")
    @classmethod
    def _known_font(cls, value: str | None) -> str | None:
        from app.render.fonts import FAMILIES
        if value is not None and value not in FAMILIES:
            raise ValueError("Font tidak dikenal.")
        return value

    @field_validator("motif")
    @classmethod
    def _known_motif(cls, value: str | None) -> str | None:
        from app.render.mark import MOTIFS
        if value is not None and value not in MOTIFS:
            raise ValueError("Motif tidak dikenal.")
        return value


class RevisionPlan(BaseModel):
    model_config = ConfigDict(extra="ignore")
    penyesuaian: Adjustments
    prompt_tambahan: str = Field(default="", max_length=400)
    # True bila permintaan klien mengubah bentuk simbol rancangan AI (bukan sekadar warna, tata letak, atau ukuran).
    gambar_ulang: bool = False

    @field_validator("prompt_tambahan")
    @classmethod
    def _clean_prompt(cls, value: str) -> str:
        return clean(value, 400)


class SymbolRevisionPlan(RevisionPlan):
    """Revisi untuk simbol rancangan AI: motif pustaka diabaikan karena perubahan bentuk dikerjakan dengan menggambar ulang."""

    @field_validator("penyesuaian", mode="before")
    @classmethod
    def _drop_motif(cls, value: Any) -> Any:
        return {key: item for key, item in value.items() if key != "motif"} if isinstance(value, dict) else value


class GlyphDraft(BaseModel):
    """Keluaran model bahasa untuk Logo Designer: bentuk-bentuk simbol logo, divalidasi agar selalu dapat digambar.

    rencana adalah catatan berpikir model sebelum menggambar (tidak dipakai kode). subjek dan gagasan opsional: pada penggambaran ulang
    atas permintaan klien, model menyebut objek baru yang digambarnya."""
    model_config = ConfigDict(extra="ignore")
    rencana: str = ""
    bentuk: list[dict[str, Any]] = Field(min_length=1, max_length=24)
    subjek: str = ""
    gagasan: str = ""

    @field_validator("bentuk")
    @classmethod
    def _drawable(cls, value: list[dict]) -> list[dict]:
        return clean_glyph(value)

    @field_validator("rencana", "subjek", "gagasan", mode="before")
    @classmethod
    def _caption(cls, value: Any) -> str:
        return clean(value, 240) if isinstance(value, str) else ""


class ConceptBrief(BaseModel):
    """Satu konsep logo rancangan model bahasa: objek yang digambar, gagasan untuk klien, dan pilihan susunan, lencana, serta warna.

    Pilihan susunan, lencana, dan skema sengaja longgar (teks bebas); kode yang mengenali dan memperbaikinya (lihat logo_plan)."""
    model_config = ConfigDict(extra="ignore")
    id: str
    subjek: str = Field(min_length=2)
    kategori: str | None = None
    gagasan: str = Field(min_length=10)
    inggris: str = ""
    komposisi: str | None = None
    lencana: str | None = None
    skema: str | None = None
    huruf: str | None = None
    kapital: str | None = None
    # Mengapa gagasan ini hanya cocok untuk merek ini (diisi tahap ideasi; diteruskan ke perancang simbol).
    alasan: str = ""

    @field_validator("alasan", mode="before")
    @classmethod
    def _reason(cls, value: Any) -> Any:
        return _text(value, 240) if isinstance(value, str) else ""
    @field_validator("id", "kategori", "komposisi", "lencana", "skema", "huruf", "kapital", mode="before")
    @classmethod
    def _label(cls, value: Any) -> Any:
        return clean(value, 40).casefold() or None if isinstance(value, str) else None

    @field_validator("subjek", mode="before")
    @classmethod
    def _subject(cls, value: Any) -> Any:
        return _text(value, 80)

    @field_validator("gagasan", mode="before")
    @classmethod
    def _idea(cls, value: Any) -> Any:
        return _text(value, 240)

    @field_validator("inggris", mode="before")
    @classmethod
    def _english(cls, value: Any) -> str:
        return clean(value, 80) if isinstance(value, str) else ""


class ConceptPlanDraft(BaseModel):
    """Rancangan empat konsep logo yang berbeda, satu untuk tiap arah desain."""
    model_config = ConfigDict(extra="ignore")
    konsep: list[ConceptBrief] = Field(min_length=4, max_length=4)


def _text(value: Any, limit: int) -> Any:
    """Teks model dipangkas ke batas panjang (bukan ditolak), karena balasan sedikit lebih panjang tidak layak membatalkan satu panggilan."""
    return clean(value, limit) if isinstance(value, str) else value


def _texts(value: Any, limit: int, count: int) -> list[str]:
    if not isinstance(value, list):
        return []
    items = [clean(item, limit) for item in value if isinstance(item, str)]
    return [item for item in items if item][:count]


def _flag(value: Any) -> Any:
    if isinstance(value, str):
        return {"ya": True, "benar": True, "tidak": False, "salah": False}.get(value.strip().lower(), value)
    return value


class InterviewTurn(BaseModel):
    """Giliran Interview Agent (model bahasa): data profil yang sudah diketahui, balasan untuk klien, usulan nama, dan usulan menutup wawancara."""
    model_config = ConfigDict(extra="ignore")
    profil: dict[str, Any] = Field(default_factory=dict)
    balasan: str = Field(min_length=2)
    selesai: bool = False
    saran_nama: list[str] = Field(default_factory=list)

    @field_validator("profil", mode="before")
    @classmethod
    def _profile(cls, value: Any) -> Any:
        return value if isinstance(value, dict) else {}

    @field_validator("balasan", mode="before")
    @classmethod
    def _reply(cls, value: Any) -> Any:
        return _text(value, 900)

    @field_validator("selesai", mode="before")
    @classmethod
    def _done(cls, value: Any) -> Any:
        return _flag(value)

    @field_validator("saran_nama", mode="before")
    @classmethod
    def _names(cls, value: Any) -> list[str]:
        """Usulan nama yang lolos aturan nama usaha, tanpa duplikat; yang tidak lolos dibuang diam-diam."""
        names: list[str] = []
        for item in value if isinstance(value, list) else []:
            if not isinstance(item, str):
                continue
            try:
                name = valid_name(clean(item, 60))
            except ValueError:
                continue
            if name.casefold() not in {existing.casefold() for existing in names}:
                names.append(name)
        return names[:6]


class AgentBriefs(BaseModel):
    """Arahan Orchestrator untuk agent berikutnya."""
    model_config = ConfigDict(extra="ignore")
    strategist: str = ""
    logo_designer: str = ""

    @field_validator("strategist", "logo_designer", mode="before")
    @classmethod
    def _brief(cls, value: Any) -> Any:
        return _text(value, 500) if isinstance(value, str) else ""


class ProjectPlan(BaseModel):
    """Keputusan Orchestrator setelah wawancara: lanjut ke tim dengan arahan, atau tanya ulang ke klien."""
    model_config = ConfigDict(extra="ignore")
    keputusan: Literal["lanjut", "tanya_ulang"] = "lanjut"
    pertanyaan: str = ""
    ringkasan: str = ""
    arahan: AgentBriefs = Field(default_factory=AgentBriefs)
    perhatian: list[str] = Field(default_factory=list)

    @field_validator("pertanyaan", mode="before")
    @classmethod
    def _question(cls, value: Any) -> Any:
        return _text(value, 400) if isinstance(value, str) else ""

    @field_validator("ringkasan", mode="before")
    @classmethod
    def _summary(cls, value: Any) -> Any:
        return _text(value, 500) if isinstance(value, str) else ""

    @field_validator("arahan", mode="before")
    @classmethod
    def _briefs(cls, value: Any) -> Any:
        return value if isinstance(value, dict) else {}

    @field_validator("perhatian", mode="before")
    @classmethod
    def _notes(cls, value: Any) -> list[str]:
        return _texts(value, 160, 4)

    @model_validator(mode="after")
    def _question_required(self) -> "ProjectPlan":
        if self.keputusan == "tanya_ulang" and len(self.pertanyaan) < 5:
            raise ValueError("Pertanyaan ulang kosong.")
        return self


class Presentation(BaseModel):
    """Pesan Orchestrator saat empat konsep logo siap, beserta konsep yang direkomendasikan."""
    model_config = ConfigDict(extra="ignore")
    pesan: str = Field(min_length=10)
    rekomendasi: str | None = None

    @field_validator("pesan", mode="before")
    @classmethod
    def _message(cls, value: Any) -> Any:
        return _text(value, 900)

    @field_validator("rekomendasi", mode="before")
    @classmethod
    def _recommended(cls, value: Any) -> Any:
        return value.strip().lower() if isinstance(value, str) and re.fullmatch(r"\s*[kK][1-4]\s*", value) else None


class GateRoute(BaseModel):
    """Keputusan Orchestrator atas pesan bebas klien pada gerbang pemilihan konsep."""
    model_config = ConfigDict(extra="ignore")
    tindakan: Literal["pilih", "revisi", "jawab"]
    konsep: str | None = None
    umpan_balik: str = ""
    balasan: str = Field(min_length=2)

    @field_validator("konsep", mode="before")
    @classmethod
    def _concept(cls, value: Any) -> Any:
        return value.strip().lower() if isinstance(value, str) and re.fullmatch(r"\s*[kK][1-4]\s*", value) else None

    @field_validator("umpan_balik", mode="before")
    @classmethod
    def _feedback(cls, value: Any) -> Any:
        return _text(value, 300) if isinstance(value, str) else ""

    @field_validator("balasan", mode="before")
    @classmethod
    def _reply(cls, value: Any) -> Any:
        return _text(value, 700)


class Delivery(BaseModel):
    """Pesan penutup Orchestrator saat paket brand lengkap."""
    model_config = ConfigDict(extra="ignore")
    pesan: str = Field(min_length=10)

    @field_validator("pesan", mode="before")
    @classmethod
    def _message(cls, value: Any) -> Any:
        return _text(value, 900)


class GuidelineCopy(BaseModel):
    """Teks panduan brand yang ditulis Brand Strategist khusus untuk merek ini; modul Guideline hanya menyusunnya ke PDF."""
    model_config = ConfigDict(extra="ignore")
    cerita_merek: str = Field(min_length=20)
    penggunaan_logo: str = Field(min_length=20)
    lakukan: list[str] = Field(min_length=3)
    hindari: list[str] = Field(min_length=3)
    contoh_kalimat: list[str] = Field(min_length=2)
    bio_media_sosial: str = Field(min_length=5)

    @field_validator("cerita_merek", "penggunaan_logo", mode="before")
    @classmethod
    def _paragraph(cls, value: Any) -> Any:
        return _text(value, 600)

    @field_validator("bio_media_sosial", mode="before")
    @classmethod
    def _bio(cls, value: Any) -> Any:
        return _text(value, 160)

    @field_validator("lakukan", "hindari", mode="before")
    @classmethod
    def _rules(cls, value: Any) -> list[str]:
        return _texts(value, 160, 5)

    @field_validator("contoh_kalimat", mode="before")
    @classmethod
    def _examples(cls, value: Any) -> list[str]:
        return _texts(value, 200, 4)


class LogoReview(BaseModel):
    """Tinjauan visual model bahasa atas logo yang sudah digambar."""
    model_config = ConfigDict(extra="ignore")
    skor: int = Field(ge=1, le=10)
    sesuai_arahan: bool = True
    rapi: bool = True
    masalah: list[str] = Field(default_factory=list)
    saran: str = ""

    @field_validator("skor", mode="before")
    @classmethod
    def _score(cls, value: Any) -> Any:
        if isinstance(value, str):
            match = re.match(r"\s*(\d+(?:[.,]\d+)?)", value)
            value = float(match.group(1).replace(",", ".")) if match else value
        return round(value) if isinstance(value, float) else value

    @field_validator("sesuai_arahan", "rapi", mode="before")
    @classmethod
    def _flags(cls, value: Any) -> Any:
        return _flag(value)

    @field_validator("masalah", mode="before")
    @classmethod
    def _problems(cls, value: Any) -> list[str]:
        return _texts(value, 200, 3)

    @field_validator("saran", mode="before")
    @classmethod
    def _advice(cls, value: Any) -> Any:
        return _text(value, 400) if isinstance(value, str) else ""


class PairVerdict(BaseModel):
    """Perbandingan dua sketsa logo oleh Art Director: bukti per sketsa lebih dulu, lalu pemenang A, B, atau seri."""
    model_config = ConfigDict(extra="ignore")
    analisis: list[str] = Field(default_factory=list)
    pemenang: str = "seri"

    @field_validator("analisis", mode="before")
    @classmethod
    def _evidence(cls, value: Any) -> list[str]:
        return _texts(value, 400, 4) if isinstance(value, list) else []

    @field_validator("pemenang", mode="before")
    @classmethod
    def _winner(cls, value: Any) -> str:
        text = str(value or "").strip().upper()
        return text if text in ("A", "B") else "seri"


class AgentError(Exception):
    """Kesalahan yang pesannya aman dan berguna bagi pengguna."""

    def __init__(self, message: str, code: int = 422):
        super().__init__(message)
        self.code = code
