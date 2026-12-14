"""Pemeriksaan keabsahan hasil agent AI: lisensi font, keunikan logo, klaim pada teks, pemeriksaan logo, dan asal pembuatan.

Semuanya berjalan lokal tanpa permintaan keluar. Hasilnya indikator awal, bukan jaminan hukum.
"""
import hashlib
import io
import logging
from pathlib import Path

from PIL import Image

from app.core.config import Settings
from app.core.database import AssetStore, Database, ProjectNotFound
from app.render.fonts import FAMILIES, FONT_DIR, LOGO_FONTS
from app.render.palette import FONT_SETS
from app.verifikasi.data import KLAIM
from app.verifikasi.periksa import check, tally

logger = logging.getLogger("studio")

SYSTEM_FONTS = {key: label for key, label in (("sans", "Segoe UI"), ("serif", "Georgia"), ("rounded", "Trebuchet MS"), ("display", "Arial Black"))
                if key in FAMILIES and key not in LOGO_FONTS}
GOOGLE_FONTS = {FONT_SETS[key][index] for key in FONT_SETS for index in (0, 2)}
SIDIK_BERKAS = ("ekspor/logo_penuh.svg", "ekspor/logo_penuh_1024.png", "ekspor/logo_ikon.svg", "ekspor/logo_hitam.svg", "ekspor/logo_putih.svg")
JARAK_GAGAL, JARAK_PERINGATAN = 5, 10
LOGO_STATUS = {"lulus": "lulus", "lulus_dengan_catatan": "peringatan", "gagal": "gagal"}
MODEL_BAHASA = {"copilot": "GitHub Copilot", "openai_compatible": "model bahasa kompatibel OpenAI"}


def concepts_in_scope(state: dict) -> list[dict]:
    """Konsep yang diperiksa: yang terpilih, atau keempatnya bila klien belum memilih."""
    concepts = state.get("konsep") or []
    chosen = [item for item in concepts if item["id"] == state.get("konsep_terpilih")]
    return chosen or concepts


def scope_label(state: dict) -> str:
    chosen = state.get("konsep_terpilih")
    return f"konsep terpilih {chosen}" if chosen else "keempat konsep (belum ada yang dipilih)"


# ---------- font ----------
def concept_fonts(concept: dict) -> list[str]:
    """Kunci font tiap teks pada logo vektor; kosong untuk logo dari model gambar."""
    spec = concept.get("spec")
    if concept.get("mode") != "vektor" or not spec:
        return []
    return list(dict.fromkeys(element["family"] for element in spec["elements"] if element.get("t") == "text"))


def font_license(key: str) -> Path | None:
    item = LOGO_FONTS.get(key)
    if not item:
        return None
    path = FONT_DIR / f"{Path(item['berkas']).stem}.OFL.txt"
    return path if path.is_file() and (FONT_DIR / item["berkas"]).is_file() else None


def check_logo_fonts(state: dict) -> dict:
    title = "Lisensi font pada logo"
    lines, status, advice = [], "lulus", None
    for concept in concepts_in_scope(state):
        keys, label = concept_fonts(concept), f"{concept['id']} {concept['arah_nama']}"
        if not keys:
            lines.append(f"{label}: logo dari model gambar, font tidak dapat dipastikan")
            status = "manual" if status == "lulus" else status
            advice = advice or ("Huruf pada gambar buatan model tidak diketahui lisensinya; tulis ulang nama dengan font berlisensi bila logo "
                                "dipakai komersial.")
            continue
        names = []
        for key in keys:
            if key in LOGO_FONTS:
                if font_license(key):
                    names.append(f"{LOGO_FONTS[key]['nama']} (SIL OFL)")
                else:
                    names.append(f"{LOGO_FONTS[key]['nama']} (berkas lisensi tidak ditemukan)")
                    status = "gagal"
            else:
                names.append(f"{SYSTEM_FONTS.get(key, key)} (font sistem)")
                status = "peringatan" if status in {"lulus", "manual"} else status
                advice = ("Font sistem mengikuti lisensi sistem operasi dan tidak boleh disalin ke berkas logo. Pakai font berlisensi terbuka "
                          "(SIL OFL) atau ubah teks logo menjadi outline sebelum dicetak atau dibagikan.")
        lines.append(f"{label}: {', '.join(names)}")
    if not lines:
        return check("font_logo", title, "manual", "Belum ada konsep logo untuk diperiksa.")
    note = " SVG ekspor utama berupa path sehingga tidak membawa berkas font." if status == "lulus" else ""
    return check("font_logo", title, status, "; ".join(lines) + "." + note, advice)


def check_typography(state: dict) -> dict:
    title = "Font rekomendasi pada Brand Guideline"
    fonts = (state.get("warna") or {}).get("tipografi") or []
    if not fonts:
        return check("font_panduan", title, "manual", "Font rekomendasi belum tersedia.")
    names = [item["nama"] for item in fonts]
    unknown = [item["nama"] for item in fonts if item["nama"] not in GOOGLE_FONTS or not item["url"].startswith("https://fonts.google.com/")]
    if unknown:
        return check("font_panduan", title, "peringatan", f"Font {', '.join(unknown)} tidak dikenali sebagai Google Fonts.",
                     "Periksa lisensinya di sumber font sebelum dipakai komersial.")
    return check("font_panduan", title, "lulus",
                 f"{' dan '.join(names)} berasal dari katalog Google Fonts, yang seluruh fontnya berlisensi terbuka (umumnya SIL OFL atau Apache 2.0). "
                 "Simpan salinan lisensinya bersama berkas font.")


# ---------- keunikan logo ----------
def icon_hash(png: bytes) -> int:
    """Sidik visual 64 bit (dHash): bandingkan kecerahan piksel bertetangga pada gambar 9x8."""
    image = Image.open(io.BytesIO(png)).convert("RGBA")
    flat = Image.new("RGBA", image.size, (255, 255, 255, 255))
    flat.alpha_composite(image)
    pixels = flat.convert("L").resize((9, 8), Image.LANCZOS).tobytes()
    bits = 0
    for row in range(8):
        for column in range(8):
            bits = (bits << 1) | int(pixels[row * 9 + column] > pixels[row * 9 + column + 1])
    return bits


def check_uniqueness(state: dict, db: Database, assets: AssetStore) -> dict:
    title = "Keunikan ikon logo di studio ini"
    icon = ((state.get("varian") or {}).get("ikon") or {}).get("png")
    if not icon:
        return check("keunikan_logo", title, "manual", "Pemeriksaan memakai versi ikon, yang baru dibuat setelah konsep dipilih.",
                     "Pilih konsep lalu jalankan verifikasi lagi.")
    mine = icon_hash(assets.read(state["id"], icon))
    nearest, compared = None, 0
    for other in db.all():
        path = ((other.get("varian") or {}).get("ikon") or {}).get("png")
        if other["id"] == state["id"] or not path:
            continue
        try:
            distance = bin(mine ^ icon_hash(assets.read(other["id"], path))).count("1")
        except (ProjectNotFound, OSError):
            continue
        compared += 1
        if nearest is None or distance < nearest[0]:
            nearest = (distance, (other.get("profil") or {}).get("nama_usaha") or "proyek lain")
    if nearest is None:
        return check("keunikan_logo", title, "lulus", "Belum ada logo klien lain di studio ini untuk dibandingkan.")
    distance, other = nearest
    detail = f"Dibandingkan dengan {compared} ikon klien lain (sidik visual 64 bit). Terdekat: {other}, selisih {distance} dari 64."
    if distance <= JARAK_GAGAL:
        return check("keunikan_logo", title, "gagal", f"{detail} Ikon hampir identik dengan milik klien lain.",
                     "Minta revisi bentuk simbol agar logo ini tidak sama dengan logo klien lain.", terdekat=other, selisih=distance)
    if distance <= JARAK_PERINGATAN:
        return check("keunikan_logo", title, "peringatan", f"{detail} Ikon sangat mirip.",
                     "Pertimbangkan revisi bentuk simbol agar lebih khas.", terdekat=other, selisih=distance)
    return check("keunikan_logo", title, "lulus", detail, terdekat=other, selisih=distance)


# ---------- klaim pada teks ----------
def claim_texts(state: dict) -> list[tuple[str, str]]:
    """Teks yang dapat dipublikasikan: positioning, tagline, cerita merek, contoh kalimat, dan bio media sosial."""
    items: list[tuple[str, str]] = []
    strategy, copy = state.get("strategi") or {}, state.get("salinan") or {}
    if strategy.get("positioning"):
        items.append(("Positioning", strategy["positioning"]))
    items += [(f"Tagline {number}", text) for number, text in enumerate(strategy.get("tagline") or [], 1)]
    if copy.get("cerita_merek"):
        items.append(("Cerita merek", copy["cerita_merek"]))
    items += [(f"Contoh kalimat {number}", text) for number, text in enumerate(copy.get("contoh_kalimat") or [], 1)]
    if copy.get("bio_media_sosial"):
        items.append(("Bio media sosial", copy["bio_media_sosial"]))
    return items


def find_claims(state: dict) -> list[dict]:
    found, seen = [], set()
    for part, text in claim_texts(state):
        for kind, pattern, advice in KLAIM:
            for match in pattern.finditer(text):
                quote = match.group(0).strip()
                key = (part, kind, quote.casefold())
                if key not in seen:
                    seen.add(key)
                    found.append({"bagian": part, "kutipan": quote, "jenis": kind, "saran": advice})
    return found


def check_claims(state: dict) -> tuple[dict, list[dict]]:
    title = "Klaim yang perlu bukti pada teks brand"
    texts, findings = claim_texts(state), find_claims(state)
    if not texts:
        return check("klaim_teks", title, "manual", "Belum ada teks brand untuk diperiksa."), []
    if not findings:
        return check("klaim_teks", title, "lulus", f"Tidak ada klaim yang lazim membutuhkan bukti pada {len(texts)} teks (positioning, tagline, "
                     "cerita merek, contoh kalimat, dan bio)."), []
    shown = "; ".join(f"\"{item['kutipan']}\" pada {item['bagian']} ({item['jenis']})" for item in findings[:4])
    more = f", dan {len(findings) - 4} lainnya" if len(findings) > 4 else ""
    return check("klaim_teks", title, "peringatan", f"{len(findings)} klaim perlu dicek: {shown}{more}.",
                 "Ganti klaim yang tidak dapat dibuktikan dengan manfaat nyata, dan simpan bukti untuk klaim yang dipertahankan."), findings


# ---------- pemeriksaan logo dan asal pembuatan ----------
def check_logo_qc(state: dict) -> dict:
    title = "Pemeriksaan teknis logo"
    qc = state.get("qc")
    if not qc:
        return check("qc_logo", title, "manual", "Pemeriksaan teknis dijalankan Logo Designer setelah konsep dipilih.")
    counts = tally(qc["pemeriksaan"])
    problems = [item["judul"] for item in qc["pemeriksaan"] if item["status"] in {"gagal", "peringatan"}]
    detail = (f"Konsep {qc['konsep']} versi {qc['versi']}: {counts['lulus']} lulus, {counts['peringatan']} catatan, {counts['gagal']} gagal, "
              f"{counts['manual']} periksa manual.")
    if problems:
        detail += " Perlu perhatian: " + ", ".join(problems) + "."
    status = LOGO_STATUS[qc["status"]]
    if state.get("qc_diabaikan"):
        detail += " Dilanjutkan atas keputusan pengguna."
        status = "peringatan" if status == "lulus" else status
    return check("qc_logo", title, status, detail, "Perbaiki lewat revisi sebelum logo dipakai." if status != "lulus" else None)


def check_provenance(state: dict, settings: Settings) -> dict:
    title = "Asal pembuatan hasil"
    mode = state.get("mode") or {}
    language = mode.get("model_bahasa", "mock")
    # Nama model hanya dicantumkan bila konfigurasi saat ini sama dengan mode yang dipakai proyek; proyek lama bisa dibuat dengan model lain.
    model = f" (model {settings.llm_model})" if settings.llm_mode == language and settings.llm_model else ""
    parts = ["Teks strategi, arah desain, dan palet berasal dari aturan serta basis pengetahuan lokal (mode mock), bukan model bahasa."
             if language == "mock" else f"Teks ditulis oleh {MODEL_BAHASA.get(language, 'model bahasa')}{model}."]
    raster = False
    for concept in concepts_in_scope(state):
        recipe = concept.get("rancangan") or {}
        if concept.get("mode") == "raster":
            raster = True
            source = "gambar dari model gambar"
        elif recipe.get("simbol") == "monogram":
            source = "huruf awal nama, digambar kode"
        else:
            source = "simbol dirancang model bahasa" if concept.get("sumber_simbol") == "ai" else "simbol dari pustaka bentuk bawaan"
        review = concept.get("tinjauan")
        parts.append(f"{concept['id']}: {source}" + (f", tinjauan Art Director {review['skor']}/10" if review else "") + ".")
    parts.append("Semua hasil adalah draf otomatis dan ditinjau oleh konsultan sebelum dikirim.")
    if raster:
        return check("asal_ai", title, "peringatan", " ".join(parts),
                     "Gambar buatan model dapat mirip karya lain; lakukan pencarian gambar terbalik (mis. Google Lens atau TinEye) sebelum dipakai.")
    return check("asal_ai", title, "lulus", " ".join(parts))


def file_fingerprints(state: dict, assets: AssetStore) -> list[dict]:
    """SHA-256 berkas logo utama dan panduan, agar klien dapat memastikan berkas yang diterima sama dengan yang diperiksa."""
    available = {item["path"] for item in (state.get("ekspor") or {}).get("berkas", [])}
    paths = [path for path in SIDIK_BERKAS if path in available]
    if (state.get("panduan") or {}).get("path"):
        paths.append(state["panduan"]["path"])
    result = []
    for path in paths:
        try:
            data = assets.read(state["id"], path)
        except ProjectNotFound:
            continue
        result.append({"path": path, "sha256": hashlib.sha256(data).hexdigest(), "ukuran": len(data)})
    return result


def ai_checks(state: dict, settings: Settings, db: Database, assets: AssetStore) -> tuple[list[dict], list[dict], list[dict]]:
    """(pemeriksaan, temuan klaim, sidik berkas) untuk hasil agent AI yang sudah ada pada proyek."""
    claims_check, claims = check_claims(state)
    checks = [check_logo_fonts(state), check_typography(state), check_uniqueness(state, db, assets), claims_check, check_logo_qc(state),
              check_provenance(state, settings)]
    return checks, claims, file_fingerprints(state, assets)
