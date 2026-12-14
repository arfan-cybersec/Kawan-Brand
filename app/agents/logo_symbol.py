import json

from app.agents.base import Context, UNTRUSTED_NOTICE, brand_name, data_block, guidance as team_guidance
from app.agents.logo_plan import LABEL_KOMPOSISI, LABEL_LENCANA
from app.models import GlyphDraft


# Dua contoh format: yang pertama sederhana, yang kedua memperlihatkan beberapa bentuk dengan peran main, sub, dan cut.
EXAMPLE_DROP = {"bentuk": [
    {"jenis": "path", "peran": "main", "d": "M0 -90 C40 -40 70 -5 70 30 A70 70 0 0 1 -70 30 C-70 -5 -40 -40 0 -90 Z"},
    {"jenis": "circle", "peran": "cut", "detail": True, "cx": -25, "cy": 35, "r": 10}]}
EXAMPLE_BOAT = {"rencana": "Lambung trapesium, dua layar segitiga bertingkat, matahari kecil, dan garis ombak sebagai ruang negatif.", "bentuk": [
    {"jenis": "path", "peran": "main", "d": "M-72 34 L72 34 L50 66 L-50 66 Z"},
    {"jenis": "path", "peran": "sub", "d": "M-8 24 L-8 -82 L-62 24 Z"},
    {"jenis": "path", "peran": "main", "d": "M6 24 L6 -62 L52 24 Z"},
    {"jenis": "circle", "peran": "sub", "detail": True, "cx": 56, "cy": -58, "r": 14},
    {"jenis": "rect", "peran": "cut", "detail": True, "x": -50, "y": 44, "w": 100, "h": 6, "rx": 3}]}


def _example(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


# Bahasa gambar yang dipahami renderer (lihat app/render/glyph_ai.py). Model hanya mengeluarkan angka dan perintah path.
FORMAT = (
    "Keluarkan JSON {\"rencana\": \"...\", \"bentuk\": [...]}. rencana berisi satu atau dua kalimat tentang bagian-bagian simbol dan "
    "cara menyusunnya menjadi satu siluet; tulis rencana lebih dulu, lalu gambar sesuai rencana itu. "
    "Kanvas simbol berukuran 200x200 dengan pusat (0,0): koordinat berkisar -100 sampai 100, "
    "sumbu y positif ke bawah. Setiap bentuk adalah objek dengan kunci: jenis (path, circle, ellipse, atau rect), "
    "peran (main = bentuk utama, sub = aksen, cut = detail atau lubang yang berwarna latar), dan detail (true bila hiasan itu boleh "
    "dihapus pada versi sederhana). Jenis path memakai kunci d berisi perintah SVG huruf besar M L H V C Q A Z (absolut), dan setiap "
    "path HARUS ditutup dengan Z; circle memakai cx, cy, r; ellipse memakai cx, cy, rx, ry, rotasi (derajat, opsional); rect memakai "
    "x, y, w, h, rx (opsional). Contoh format (tetesan air): " + _example(EXAMPLE_DROP) + ". Contoh kedua yang lebih kaya (perahu layar; "
    "hanya memperlihatkan cara memakai beberapa bentuk dan peran, jangan meniru objeknya): " + _example(EXAMPLE_BOAT) + ". "
)
RULES = (
    "Aturan desain: paling banyak 16 bentuk; siluet sederhana, berani, dan mudah dikenali pada ukuran 32 px; isi sekitar 70 sampai "
    "90 persen kanvas dan pusatkan; gambar dari belakang ke depan; manfaatkan peran main, sub, dan cut agar ada kedalaman; tanpa "
    "teks, tanpa garis tipis, dan tanpa gradasi. Simbol dapat diletakkan di dalam lencana berwarna, jadi peran main harus berupa "
    "bentuk utama yang kontras terhadap latarnya, sub berwarna aksen, dan cut berwarna sama dengan latar di bawahnya. "
    "Rancang simbol yang benar-benar menggambarkan arah desain yang diberikan, bukan bentuk generik. "
    "Mutu: rancang seperti desainer logo, bukan ikon bawaan. Susun bentuk dasar (lingkaran, busur, segitiga, persegi membulat) menjadi "
    "satu siluet yang khas, jaga sudut dan lengkungnya konsisten, dan beri satu ciri yang membedakannya dari ikon umum, mis. dua gagasan "
    "yang menyatu dalam satu siluet, ruang negatif yang cerdas (peran cut), atau potongan yang tak biasa. Hindari bentuk yang hanya "
    "menumpuk objek polos tanpa gagasan. "
)
INTRO = "Anda Logo Designer profesional yang merancang SIMBOL (ikon) logo vektor datar untuk UMKM Indonesia. "
CONCEPT_RULE = (
    "DATA memuat konsep: gambarlah TEPAT objek pada konsep.subjek, bukan objek lain (termasuk objek yang mungkin Anda kira cocok "
    "untuk bidang usaha ini); konsep.gagasan menjelaskan kesan yang dituju. konsep_lain, bila ada, adalah konsep logo lain pada "
    "proyek yang sama dengan objek yang berbeda: siluet Anda harus jelas berbeda dari semuanya, jadi jangan menggambar objek mereka. "
    "Simbol akan ditempatkan pada susunan dan lencana yang tertera pada konsep, jadi gambarlah simbolnya saja tanpa lencana, bingkai, atau teks. "
    "Bila susunannya memakai simbol kecil (nama besar dengan garis hias), gambarlah siluet yang sangat sederhana dan tebal. "
)
REDRAW = (
    "Klien meminta perubahan pada simbol (simbol_sebelumnya bila ada, dalam format yang sama). Rancang simbol yang sesuai "
    "permintaan_klien; bila permintaan itu bertentangan dengan arah_desain atau konsep.subjek, permintaan klien yang diutamakan. "
    "Pertahankan gaya dan bagian yang tidak diminta berubah. "
)
REDRAW_CAPTION = (
    "Tambahkan pada JSON dua kunci: subjek (objek yang kini Anda gambar, frasa pendek) dan gagasan (satu kalimat untuk klien "
    "tentang simbol baru itu). "
)
REFINE = (
    "Art Director meninjau logo yang memakai simbol_sebelumnya (dalam format yang sama) dan menemukan masalah (lihat "
    "catatan_art_director: skor, masalah, dan saran). Rancang ulang simbol agar masalah itu hilang dan simbol benar-benar sesuai "
    "arah_desain. Pertahankan gagasan dan bagian yang sudah baik. "
)


REFINE_SIMPLE = (
    "Kali ini jangan sekadar memperbaiki: rancang komposisi BARU yang jauh lebih sederhana dan geometris (paling banyak 6 bentuk, "
    "satu objek utama yang jelas dikenali) dengan tetap mengikuti arah_desain. "
)


class SymbolDesigner:
    """Merancang simbol logo dengan model bahasa sesuai konsep yang direncanakan, dan menggambar ulang saat klien atau Art Director meminta perubahan bentuk."""

    def draw(self, state: dict, ctx: Context, direction: dict, recipe: dict | None = None, others: list[dict] | None = None) -> list[dict]:
        system = INTRO + FORMAT + RULES + (CONCEPT_RULE if recipe else "") + UNTRUSTED_NOTICE
        return ctx.llm.json(system, data_block(self._brief(state, direction, recipe, others)), GlyphDraft).bentuk

    def redraw(self, state: dict, ctx: Context, concept: dict, feedback: str) -> GlyphDraft:
        """Menggambar ulang simbol atas permintaan klien; hasilnya memuat bentuk beserta subjek dan gagasan barunya."""
        direction = next(d for d in state["arah"] if d["id"] == concept["arah_id"])
        recipe = concept.get("rancangan")
        brief = {**self._brief(state, direction, recipe), "permintaan_klien": feedback}
        if concept.get("glyph"):
            brief["simbol_sebelumnya"] = concept["glyph"]
        system = INTRO + FORMAT + RULES + (CONCEPT_RULE if recipe else "") + REDRAW + REDRAW_CAPTION + UNTRUSTED_NOTICE
        return ctx.llm.json(system, data_block(brief), GlyphDraft)

    def refine(self, state: dict, ctx: Context, concept: dict, review, simplify: bool = False) -> list[dict]:
        """Menggambar ulang simbol berdasarkan tinjauan visual (LogoReview) atas gambar sebelumnya; simplify meminta komposisi baru yang lebih sederhana."""
        direction = next(d for d in state["arah"] if d["id"] == concept["arah_id"])
        recipe = concept.get("rancangan")
        notes = {"skor": review.skor, "masalah": review.masalah, "saran": review.saran}
        brief = {**self._brief(state, direction, recipe), "simbol_sebelumnya": concept["glyph"], "catatan_art_director": notes}
        system = INTRO + FORMAT + RULES + (CONCEPT_RULE if recipe else "") + REFINE + (REFINE_SIMPLE if simplify else "") + UNTRUSTED_NOTICE
        return ctx.llm.json(system, data_block(brief), GlyphDraft).bentuk

    @staticmethod
    def _brief(state: dict, direction: dict, recipe: dict | None = None, others: list[dict] | None = None) -> dict:
        profile = state["profil"]
        brief = {"nama_usaha": brand_name(state), "bidang": profile["bidang"], "produk": profile["produk"],
                 "gaya": direction["id"], "arah_desain": direction["deskripsi"],
                 "karakter_brand": (state.get("strategi") or {}).get("karakter", [])}
        guidance = team_guidance(state) or {}
        if recipe:
            # Objek sudah ditetapkan rancangan konsep; arahan Orchestrator hanya diteruskan sebagai hal yang perlu diperhatikan.
            brief["konsep"] = {"subjek": recipe["subjek"], "gagasan": recipe["gagasan"], "susunan": LABEL_KOMPOSISI[recipe["komposisi"]],
                               "lencana": LABEL_LENCANA[recipe["lencana"]]}
            if guidance.get("perhatian"):
                brief["perhatian"] = guidance["perhatian"]
        elif guidance.get("logo_designer"):
            brief["arahan_orchestrator"] = guidance["logo_designer"]
        if others:
            brief["konsep_lain"] = others
        return brief
