"""Logo Designer yang MEMBANGUN simbol dengan kit konstruksi (render/construct.py), bukan menggambar koordinat path bebas.

Seperti desainer identitas: beberapa sketsa yang berbeda cara bangunnya untuk satu konsep, semuanya dari primitif geometris pada
grid dan operasi boolean, dengan satu unit ketebalan yang diselaraskan dengan huruf nama usaha. Art Director kemudian memilih
sketsa terbaik (lihat logo_pro.py). Dasar: docs/studi-literatur-konstruksi-logo.md.
"""
import json
import logging
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.agents.base import Context, UNTRUSTED_NOTICE, brand_name, data_block
from app.render.construct import OUT_SCALE, construct
from app.render.fonts import LOGO_FONTS

logger = logging.getLogger("studio")

SKETCHES = 3
REFINE_SKETCHES = 2


class SketchDraft(BaseModel):
    """Keluaran model: rencana (catatan ideasi), beberapa sketsa konstruksi, serta subjek dan gagasan saat revisi klien."""
    model_config = ConfigDict(extra="ignore")
    rencana: str = ""
    sketsa: list[dict[str, Any]] = Field(min_length=1, max_length=4)
    subjek: str = ""
    gagasan: str = ""

    @model_validator(mode="before")
    @classmethod
    def _single(cls, value: Any) -> Any:
        # Model kadang mengirim satu sketsa langsung ({"bentuk": [...]}) alih-alih daftar sketsa.
        if isinstance(value, dict) and "sketsa" not in value and isinstance(value.get("bentuk"), list):
            return {**value, "sketsa": [{"gagasan": value.get("gagasan", ""), "bentuk": value["bentuk"]}]}
        return value


EXAMPLE = {"gagasan": "Lumbung padi dari atap segitiga dan badan persegi; huruf L dilubangi dari badan lumbung.", "bentuk": [
    {"jenis": "poligon", "titik": [[12, 46], [50, 14], [88, 46]], "sudut": 2},
    {"jenis": "persegi", "x": 20, "y": 50, "w": 60, "h": 38, "sudut": 5},
    {"jenis": "huruf", "op": "kurang", "isi": "L", "x": 50, "y": 69, "tinggi": 24},
    {"jenis": "busur", "warna": "accent", "cx": 50, "cy": 46, "r": 46, "dari": 200, "sampai": 340, "tebal": 1, "ujung": "bulat"}]}

KIT = (
    "KIT KONSTRUKSI SIMBOL. Anda tidak menulis koordinat path bebas: Anda MEMBANGUN simbol seperti desainer identitas di Illustrator, "
    "dari primitif geometris pada grid 100x100 (0,0 di kiri atas, sumbu y ke bawah; simbol mengisi kira-kira kotak 10 sampai 90) "
    "yang digabung dengan operasi boolean. Setiap primitif adalah objek {jenis, geometri, warna, op, putar, cermin, ulang, pusat}. "
    "JENIS: lingkaran {cx, cy, r}; elips {cx, cy, rx, ry, rotasi}; persegi {x, y, w, h, sudut} (sudut = jari-jari sudut bulat); "
    "poligon {titik: [[x, y], ...], sudut} (3 sampai 48 titik, sudut membulatkan sudut cembung); busur {cx, cy, r, tebal, dari, "
    "sampai, ujung}: goresan setebal tebal sepanjang lingkaran berjari-jari r, tanpa dari dan sampai menjadi cincin penuh, sudut "
    "dalam derajat dengan 0 = arah jam 3, 90 = arah jam 6, 180 = arah jam 9, 270 = arah jam 12 (searah jarum jam), ujung \"bulat\" "
    "atau \"datar\"; juring {cx, cy, r, dari, sampai, r_dalam}: potongan lingkaran (setengah, seperempat, kipas), r_dalam membuat "
    "juring berlubang; garis {titik: [[x, y], ...], tebal, ujung, sambungan}: goresan lurus bersambung, sambungan \"bulat\" atau "
    "\"tajam\"; kurva {d, tebal}: path SVG absolut (M L C Q A Z), tanpa tebal menjadi bidang tertutup, dengan tebal menjadi goresan "
    "berketebalan tetap, pakai hanya untuk lengkung organik yang tidak bisa dibuat dari busur; huruf {isi, x, y, tinggi}: 1 sampai "
    "3 huruf dengan bentuk huruf asli dari font nama usaha, berpusat di (x, y), tinggi = tinggi huruf kapital. "
    "OP: \"tambah\" (bawaan) menambah bentuk dengan warnanya; \"kurang\" melubangi SEMUA bentuk sebelumnya (ruang negatif sejati yang "
    "tembus ke latar); \"potong\" menyisakan hanya bagian bentuk sebelumnya yang berada di dalam primitif ini. Primitif diproses "
    "berurutan dari atas daftar. "
    "TRANSFORMASI: putar (derajat) terhadap pusat (bawaan [50, 50]); cermin \"x\" menambah salinan cermin kiri-kanan terhadap garis "
    "tegak melalui pusat (simetri sempurna; gambar separuh saja), \"y\" atas-bawah; ulang n (2 sampai 12) mengulang primitif n kali "
    "berputar rata mengelilingi pusat (simetri radial). "
    "TEBAL: kelipatan unit pada DATA. Goresan yang menambah bentuk dibulatkan kode ke 1, 1,5, 2, atau 3 (pakai 1 untuk hampir semua "
    "goresan); goresan op kurang untuk celah paling tipis 0,6. Unit sudah diselaraskan dengan tebal batang huruf nama usaha, jadi "
    "goresan setebal 1 terasa satu keluarga dengan huruf. Celah dan lubang paling sedikit 1 unit. Pulau kecil yang melayang jauh "
    "dari bentuk lain (titik, percikan) dibuang kode sebagai hiasan lepas. "
    "WARNA: primary (bawaan), secondary, accent, atau dark. Bentuk berwarna berbeda otomatis dipisah celah tipis seperti karya cetak "
    "profesional, bentuk berwarna sama otomatis menyatu. Simbol paling baik satu warna; aksen paling banyak sekitar 20% luas. "
)
SYSTEM = (
    "Anda desainer identitas merek senior di studio branding papan atas. Tugas Anda merancang SIMBOL logo untuk UMKM Indonesia, "
    "setara karya desainer manusia profesional. Nama usaha disusun oleh kode dengan font profesional di samping atau di bawah "
    "simbol, jadi JANGAN menulis nama usaha di simbol. " + KIT +
    "SKETSA: seperti desainer yang membuat banyak thumbnail sebelum memilih, buat {n} sketsa untuk konsep yang sama yang BERBEDA "
    "cara bangunnya, misalnya: satu bidang padat dengan ruang negatif, satu goresan monoline setebal 1 unit dari busur dan garis, "
    "dan satu reduksi paling sederhana (2 sampai 4 primitif). Setiap sketsa paling banyak 12 primitif dan harus utuh sebagai siluet "
    "hitam di atas putih. Keluarkan JSON {\"rencana\": \"...\", \"sketsa\": [{\"gagasan\": \"satu kalimat\", \"bentuk\": [...]}, ...]}. "
    "Tulis rencana lebih dulu (dua sampai empat kalimat: makna nama yang dipakai, gagasan simbol, cara teknik pada DATA diterapkan, "
    "dan grid konstruksinya: jari-jari dan sumbu yang dipakai bersama). Contoh format satu sketsa (bukan untuk ditiru isinya): "
    + json.dumps(EXAMPLE, ensure_ascii=False, separators=(",", ":")) + ". "
)
CONCEPT_RULE = (
    "DATA memuat konsep: rancang simbol dengan objek konsep.subjek dan kesan konsep.gagasan, sesuai gaya dan arah_desain. "
    "konsep_lain adalah logo lain pada proyek yang sama: simbol Anda harus jelas berbeda objek dan cara bangunnya. "
)
REFINE = (
    "Art Director meninjau sketsa_terpilih (format kit yang sama) dan menemukan masalah (catatan_art_director: skor, masalah, saran). "
    "Buat {n} sketsa perbaikan: yang pertama memperbaiki semua masalah dengan mempertahankan gagasan dan bagian yang sudah baik; "
    "yang kedua jauh lebih sederhana dan tegas (paling banyak 5 primitif) dengan objek yang sama. "
)
REDRAW = (
    "Klien meminta perubahan pada simbol (sketsa_sebelumnya, format kit yang sama). Buat {n} sketsa sesuai permintaan_klien; bila "
    "permintaan itu bertentangan dengan konsep atau arah_desain, permintaan klien diutamakan. Pertahankan bagian yang tidak diminta "
    "berubah. Tambahkan pada JSON kunci subjek (objek yang kini digambar, frasa pendek) dan gagasan (satu kalimat untuk klien). "
)
FIX = "Percobaan sebelumnya tidak dapat dibangun: {galat}. Perbaiki dengan mematuhi format kit secara persis. "


class SymbolConstructor:
    """Sketsa simbol dari kit konstruksi: sketsa awal, sketsa perbaikan atas catatan Art Director, dan gambar ulang revisi klien."""

    def sketch(self, state: dict, ctx: Context, direction: dict, recipe: dict | None, others: list[dict], font: str, unit: float,
               knowledge: dict, extra_system: str = "") -> tuple[str, list[dict]]:
        brief = {**self._brief(state, direction, recipe, font, unit, others), **knowledge}
        system = SYSTEM.replace("{n}", str(SKETCHES)) + (CONCEPT_RULE if recipe else "") + extra_system
        draft, candidates = self._ask(ctx, system, brief, font, unit)
        return draft.rencana, candidates

    def refine(self, state: dict, ctx: Context, direction: dict, recipe: dict | None, font: str, unit: float, knowledge: dict,
               chosen: dict, review, extra_system: str = "") -> list[dict]:
        brief = {**self._brief(state, direction, recipe, font, unit), **knowledge, "sketsa_terpilih": chosen["konstruksi"],
                 "catatan_art_director": {"skor": review.skor, "masalah": review.masalah, "saran": review.saran}}
        system = SYSTEM.replace("{n}", str(REFINE_SKETCHES)) + (CONCEPT_RULE if recipe else "") + extra_system + REFINE.replace("{n}", str(REFINE_SKETCHES))
        return self._ask(ctx, system, brief, font, unit)[1]

    def redraw(self, state: dict, ctx: Context, direction: dict, recipe: dict | None, font: str, unit: float, previous: dict,
               feedback: str, extra_system: str = "") -> tuple[SketchDraft, list[dict]]:
        brief = {**self._brief(state, direction, recipe, font, unit), "sketsa_sebelumnya": previous, "permintaan_klien": feedback}
        system = SYSTEM.replace("{n}", str(REFINE_SKETCHES)) + (CONCEPT_RULE if recipe else "") + extra_system + REDRAW.replace("{n}", str(REFINE_SKETCHES))
        return self._ask(ctx, system, brief, font, unit)

    @staticmethod
    def build(sketch: dict, font: str, unit: float) -> dict:
        """Satu kandidat: konstruksi mentah (untuk revisi), bentuk komposisi, dan ukuran kerajinan. ValueError bila gagal dibangun."""
        if not isinstance(sketch, dict):
            raise ValueError("Sketsa harus objek.")
        raw = {"gagasan": str(sketch.get("gagasan", ""))[:300], "bentuk": sketch.get("bentuk")}
        shapes, metrics = construct(raw, unit, font)
        return {"konstruksi": raw, "bentuk": shapes, "ukuran": metrics, "unit": unit * OUT_SCALE}

    def _ask(self, ctx: Context, system: str, brief: dict, font: str, unit: float) -> tuple[SketchDraft, list[dict]]:
        """Sketsa yang dapat dibangun; bila tidak ada satu pun, model diminta sekali lagi dengan galatnya sebelum dianggap gagal."""
        errors: list[str] = []
        for attempt in range(2):
            notes = FIX.replace("{galat}", "; ".join(errors[:3])) if attempt else ""
            draft = ctx.llm.json(system + notes + UNTRUSTED_NOTICE, data_block(brief), SketchDraft)
            candidates, errors = [], []
            for index, sketch in enumerate(draft.sketsa, 1):
                try:
                    candidates.append(self.build(sketch, font, unit))
                except ValueError as error:
                    errors.append(f"sketsa {index}: {error}")
            if errors:
                logger.info("Sketsa simbol dilewati: %s", "; ".join(errors))
            if candidates:
                return draft, candidates
        raise ValueError("Sketsa simbol tidak dapat dibangun: " + "; ".join(errors[:3]))

    @staticmethod
    def _brief(state: dict, direction: dict, recipe: dict | None, font: str, unit: float, others: list[dict] | None = None) -> dict:
        profile = state["profil"]
        strategy = state.get("strategi") or {}
        info = LOGO_FONTS[font]
        brief = {"nama_usaha": brand_name(state), "bidang": profile["bidang"], "produk": profile["produk"],
                 "target_pasar": profile.get("target_pasar", ""), "gaya": direction["id"], "arah_desain": direction["deskripsi"],
                 "karakter_brand": strategy.get("karakter", []), "nilai_brand": strategy.get("nilai", []),
                 "font_nama": {"nama": info["nama"], "watak": info["watak"]}, "unit": unit}
        if recipe:
            brief["konsep"] = {"subjek": recipe["subjek"], "gagasan": recipe["gagasan"]}
            if recipe.get("alasan"):
                brief["konsep"]["alasan_khas"] = recipe["alasan"]
        for key in ("cerita", "pesaing", "kesan_dihindari"):
            if profile.get(key):
                brief[key] = profile[key]
        guidance = (state.get("orkestrator") or {}).get("arahan") or {}
        if guidance.get("perhatian"):
            brief["perhatian"] = guidance["perhatian"]
        if others:
            brief["konsep_lain"] = others
        return brief
