import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.agents.base import Context, UNTRUSTED_NOTICE, brand_name, data_block
from app.render.fonts import LOGO_FONTS
from app.render.free import clean_composition, name_matches


class FreeLogoDraft(BaseModel):
    """Keluaran model untuk logo komposisi bebas. rencana adalah catatan berpikir model (tidak dipakai kode); subjek dan gagasan
    diisi model saat menggambar ulang atas permintaan klien."""
    model_config = ConfigDict(extra="ignore")
    rencana: str = ""
    bentuk: list[dict[str, Any]] = Field(default_factory=list, max_length=32)
    teks: list[dict[str, Any]] = Field(min_length=1, max_length=4)
    subjek: str = ""
    gagasan: str = ""

    @field_validator("teks")
    @classmethod
    def _drawable(cls, value, info):
        clean_composition({"bentuk": info.data.get("bentuk", []), "teks": value})
        return value

    def composition(self) -> dict:
        return clean_composition({"bentuk": self.bentuk, "teks": self.teks})


EXAMPLE = {
    "rencana": "Simbol daun yang membentuk huruf L dengan ruang negatif, nama di kanan simbol dengan sans tebal, sejajar optik di tengah tinggi simbol.",
    "bentuk": [
        {"jenis": "path", "warna": "primary", "bagian": "simbol",
         "d": "M100 420 C100 260 220 160 380 160 L380 320 C380 400 320 460 240 460 L100 460 Z"},
        {"jenis": "path", "warna": "light", "bagian": "simbol", "d": "M170 400 C220 330 280 280 340 240 L348 252 C290 296 236 346 186 410 Z"},
        {"jenis": "circle", "warna": "accent", "bagian": "simbol", "cx": 360, "cy": 440, "r": 26}],
    "teks": [{"isi": "Lumbung", "font": "archivo", "warna": "dark", "x": 450, "y": 352, "lebar": 470, "ukuran": 120, "jarak": 0.01,
              "rata": "kiri"}],
}
FONT_LIST = "; ".join(f"{key} = {item['nama']} ({item['watak']}{', hanya kapital' if item.get('kapital') else ''})"
                      for key, item in LOGO_FONTS.items())

SYSTEM = (
    "Anda desainer identitas merek senior di studio branding papan atas. Rancang SATU logo lengkap (simbol dan nama usaha) dari nol, "
    "tanpa templat, setara karya desainer manusia profesional untuk UMKM Indonesia. "
    "Keluarkan JSON {\"rencana\": \"...\", \"bentuk\": [...], \"teks\": [...]}. Tulis rencana lebih dulu (dua sampai tiga kalimat: "
    "gagasan simbol, susunan simbol dan nama, serta alasan pilihan font), lalu gambar sesuai rencana itu. "
    "Kanvas 1000x1000, titik (0,0) di kiri atas, sumbu y ke bawah, latar putih; kode memotong kanvas mengikuti isi logo, jadi "
    "yang penting adalah perbandingan ukuran dan jarak antarbagian. "
    "bentuk: objek dengan jenis (path, circle, ellipse, atau rect), warna (peran palet: primary, secondary, accent, dark, atau light), "
    "bagian (simbol, atau latar untuk blok/bidang di belakang nama yang tidak ikut pada versi ikon), dan geometri: path memakai d "
    "(perintah SVG absolut M L H V C Q A Z, setiap subpath ditutup Z, isi padat tanpa stroke), circle memakai cx, cy, r, ellipse memakai "
    "cx, cy, rx, ry, rotasi, rect memakai x, y, w, h, rx. Bentuk digambar berurutan dari belakang ke depan; bentuk berwarna light di atas "
    "bentuk lain berfungsi sebagai ruang negatif. Paling banyak 32 bentuk. "
    "teks: paling banyak 4 objek {isi, font, warna, x, y, lebar, ukuran, jarak, rata}. Gabungan isi semua teks, dibaca berurutan, HARUS "
    "persis nama_usaha (boleh dipecah per kata ke beberapa baris dan boleh huruf kapital semua, tetapi tanpa tambahan kata, tagline, "
    "atau tanda baca). x dan y adalah titik garis dasar huruf (rata tengah: x di tengah teks; rata kiri: x di awal teks), ukuran adalah "
    "tinggi huruf dalam satuan kanvas, lebar adalah lebar maksimum teks (kode mengecilkan huruf bila tidak muat), jarak adalah jarak "
    "antarhuruf dalam kali ukuran (0 sampai 0,3; pakai 0,08 sampai 0,2 untuk kapital semua). font WAJIB salah satu kunci berikut: "
    + FONT_LIST + ". Teks di atas bentuk harus memakai warna yang kontras dengan bentuk di bawahnya; teks di atas latar putih jangan "
    "memakai light. "
    "Standar mutu: (1) satu gagasan simbol yang cerdas dan mudah diingat, mis. dua makna dalam satu siluet, ruang negatif, atau huruf "
    "awal yang menyatu dengan objek; (2) konstruksi geometris yang presisi: kurva halus dengan C atau A, ketebalan konsisten, sudut "
    "dan lengkung seragam, simetri bila sesuai; (3) siluet tetap terbaca pada ukuran 32 px; (4) keseimbangan optik antara simbol dan "
    "nama: tinggi simbol kira-kira 1,2 sampai 2,5 kali tinggi huruf, jarak simbol ke nama kira-kira setengah tinggi huruf, nama sejajar "
    "dengan simbol; (5) ruang kosong yang lega dan hierarki yang jelas; (6) paling banyak tiga warna palet. "
    "Hindari: clip-art dan ikon stok, ilustrasi kartun yang rumit, lencana atau bingkai generik (pakai wadah hanya bila memang bagian "
    "dari gagasan), garis tipis hias, gradasi, bayangan, efek 3D, objek melayang tanpa hubungan, dan teks yang bertumpuk dengan simbol. "
    "Susunan bebas sesuai gagasan: simbol di samping nama, simbol di atas nama, nama yang menyatu dengan simbol, atau logotipe dengan "
    "satu detail khas. Contoh format (bukan untuk ditiru isinya): " + json.dumps(EXAMPLE, ensure_ascii=False, separators=(",", ":")) + ". "
)
CONCEPT_RULE = (
    "DATA memuat konsep: rancang logo dengan objek konsep.subjek dan kesan konsep.gagasan, sesuai gaya dan arah_desain. konsep_lain, "
    "bila ada, adalah logo lain pada proyek yang sama: logo Anda harus jelas berbeda objek, susunan, dan font dari semuanya. "
    "konsep.huruf adalah saran font; boleh diganti bila ada yang lebih cocok. "
)
REDRAW = (
    "Klien meminta perubahan pada logo (komposisi_sebelumnya, dalam format yang sama). Rancang ulang sesuai permintaan_klien; bila "
    "permintaan itu bertentangan dengan konsep atau arah_desain, permintaan klien diutamakan. Pertahankan bagian yang tidak diminta "
    "berubah. Tambahkan pada JSON kunci subjek (objek yang kini digambar, frasa pendek) dan gagasan (satu kalimat untuk klien). "
)
REFINE = (
    "Art Director meninjau gambar logo dari komposisi_sebelumnya dan menemukan masalah (catatan_art_director: skor, masalah, saran). "
    "Rancang ulang agar semua masalah itu hilang. Pertahankan gagasan dan bagian yang sudah baik. "
)
REFINE_SIMPLE = (
    "Kali ini rancang komposisi BARU yang jauh lebih sederhana dan tegas (simbol paling banyak 6 bentuk, satu gagasan yang langsung "
    "terbaca), tetap dengan objek dan gaya yang sama. "
)
NAME_FIX = "Pada percobaan sebelumnya gabungan teks tidak sama dengan nama_usaha. Pastikan gabungan isi teks persis nama_usaha. "


class FreeLogoDesigner:
    """Merancang seluruh logo (simbol, susunan, ukuran, dan font) dengan model bahasa, tanpa templat lencana atau tata letak."""

    def draw(self, state: dict, ctx: Context, direction: dict, recipe: dict | None, others: list[dict] | None = None,
             extra_system: str = "", extra_brief: dict | None = None) -> FreeLogoDraft:
        """extra_system dan extra_brief dipakai Logo Designer profesional untuk menambahkan pengetahuan desain dan teknik konsep."""
        brief = {**self._brief(state, direction, recipe, others), **(extra_brief or {})}
        return self._ask(state, ctx, SYSTEM + (CONCEPT_RULE if recipe else "") + extra_system, brief)

    def redraw(self, state: dict, ctx: Context, concept: dict, feedback: str) -> FreeLogoDraft:
        direction = next(d for d in state["arah"] if d["id"] == concept["arah_id"])
        brief = {**self._brief(state, direction, concept.get("rancangan")), "komposisi_sebelumnya": concept["komposisi"],
                 "permintaan_klien": feedback}
        return self._ask(state, ctx, SYSTEM + (CONCEPT_RULE if concept.get("rancangan") else "") + REDRAW, brief)

    def refine(self, state: dict, ctx: Context, concept: dict, review, simplify: bool = False, extra_system: str = "",
               extra_brief: dict | None = None) -> FreeLogoDraft:
        direction = next(d for d in state["arah"] if d["id"] == concept["arah_id"])
        notes = {"skor": review.skor, "masalah": review.masalah, "saran": review.saran}
        brief = {**self._brief(state, direction, concept.get("rancangan")), **(extra_brief or {}),
                 "komposisi_sebelumnya": concept["komposisi"], "catatan_art_director": notes}
        system = (SYSTEM + (CONCEPT_RULE if concept.get("rancangan") else "") + extra_system + REFINE
                  + (REFINE_SIMPLE if simplify else ""))
        return self._ask(state, ctx, system, brief)

    @staticmethod
    def _ask(state: dict, ctx: Context, system: str, brief: dict) -> FreeLogoDraft:
        """Satu rancangan; bila teksnya tidak mengeja nama usaha, model diminta sekali lagi sebelum dianggap gagal."""
        name = brand_name(state)
        for attempt in range(2):
            draft = ctx.llm.json(system + (NAME_FIX if attempt else "") + UNTRUSTED_NOTICE, data_block(brief), FreeLogoDraft)
            composition = draft.composition()
            if name_matches(composition, name):
                return draft.model_copy(update={"bentuk": composition["bentuk"], "teks": composition["teks"]})
        raise ValueError("Teks logo rancangan model tidak sama dengan nama usaha.")

    @staticmethod
    def _brief(state: dict, direction: dict, recipe: dict | None, others: list[dict] | None = None) -> dict:
        profile = state["profil"]
        strategy = state.get("strategi") or {}
        palette = direction["palet"]
        brief = {"nama_usaha": brand_name(state), "bidang": profile["bidang"], "produk": profile["produk"],
                 "target_pasar": profile.get("target_pasar", ""), "gaya": direction["id"], "arah_desain": direction["deskripsi"],
                 "karakter_brand": strategy.get("karakter", []), "nilai_brand": strategy.get("nilai", []),
                 "palet": {role: palette[role] for role in ("primary", "secondary", "accent", "dark", "light")}}
        if recipe:
            brief["konsep"] = {"subjek": recipe["subjek"], "gagasan": recipe["gagasan"], "huruf": recipe.get("huruf")}
        guidance = (state.get("orkestrator") or {}).get("arahan") or {}
        if guidance.get("perhatian"):
            brief["perhatian"] = guidance["perhatian"]
        if others:
            brief["konsep_lain"] = others
        return brief
