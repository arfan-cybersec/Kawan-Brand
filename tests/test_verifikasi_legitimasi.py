"""Verifikasi Brand, bagian hasil agent AI: lisensi font, keunikan ikon, klaim pada teks, pemeriksaan logo, asal pembuatan, dan sidik berkas."""
import hashlib
import io
from dataclasses import replace

import pytest
from PIL import Image

from app.core.database import new_id
from app.render.fonts import LOGO_FONTS
from app.render.palette import font
from app.verifikasi import legitimasi

BASE_BITS = 0xA5A5_A5A5_A5A5_A5A5


def icon_png(bits: int) -> bytes:
    """PNG 9x8 yang sidik visualnya persis `bits`: tiap bit menentukan apakah piksel mendahului tetangganya lebih terang."""
    image = Image.new("L", (9, 8))
    for row in range(8):
        value = 128
        for column in range(9):
            image.putpixel((column, row), value)
            if column < 8:
                value += -10 if (bits >> (63 - (row * 8 + column))) & 1 else 10
    buffer = io.BytesIO()
    image.convert("RGBA").save(buffer, "PNG")
    return buffer.getvalue()


def concept(identifier, families, mode="vektor", **extra):
    elements = [{"t": "text", "family": family} for family in families] + [{"t": "path"}]
    return {"id": identifier, "arah_nama": "Minimalis", "mode": mode, "spec": {"elements": elements}, **extra}


def scoped(*concepts, chosen="k1"):
    return {"konsep": list(concepts), "konsep_terpilih": chosen}


def project(database, assets, name, bits=BASE_BITS):
    pid = new_id()
    state = {"id": pid, "dibuat": "2026-01-01T00:00:00+00:00", "profil": {"nama_usaha": name},
             "varian": {"ikon": {"png": "ekspor/logo_ikon.png"}}}
    if bits is not None:
        assets.save(pid, "ekspor/logo_ikon.png", icon_png(bits))
    database.create(state)
    return state


# ---------- lingkup dan font logo ----------
def test_lingkup_konsep_terpilih_atau_keempatnya():
    chosen = scoped(concept("k1", []), concept("k2", []))
    assert [item["id"] for item in legitimasi.concepts_in_scope(chosen)] == ["k1"]
    assert legitimasi.scope_label(chosen) == "konsep terpilih k1"
    open_state = scoped(concept("k1", []), concept("k2", []), chosen=None)
    assert len(legitimasi.concepts_in_scope(open_state)) == 2 and "belum ada yang dipilih" in legitimasi.scope_label(open_state)


def test_setiap_font_logo_bawaan_memiliki_berkas_lisensi_ofl():
    for key in LOGO_FONTS:
        assert legitimasi.font_license(key), key


def test_font_logo_berlisensi_ofl_lulus():
    item = legitimasi.check_logo_fonts(scoped(concept("k1", ["bebas", "archivo"])))
    assert item["status"] == "lulus" and "Bebas Neue (SIL OFL)" in item["detail"] and "Archivo Black (SIL OFL)" in item["detail"]
    assert "saran" not in item and "path" in item["detail"]


def test_font_sistem_diberi_catatan_dan_saran_outline():
    item = legitimasi.check_logo_fonts(scoped(concept("k1", ["bebas", "sans"])))
    assert item["status"] == "peringatan" and "Segoe UI (font sistem)" in item["detail"] and "outline" in item["saran"]


def test_font_logo_dari_model_gambar_tidak_dapat_dipastikan():
    item = legitimasi.check_logo_fonts(scoped(concept("k1", [], mode="raster")))
    assert item["status"] == "manual" and "model gambar" in item["detail"] and "saran" in item


def test_berkas_lisensi_font_hilang_menggagalkan_pemeriksaan(monkeypatch):
    monkeypatch.setattr(legitimasi, "font_license", lambda key: None)
    item = legitimasi.check_logo_fonts(scoped(concept("k1", ["bebas"])))
    assert item["status"] == "gagal" and "berkas lisensi tidak ditemukan" in item["detail"]


def test_font_logo_semua_konsep_bila_belum_ada_yang_dipilih():
    item = legitimasi.check_logo_fonts(scoped(concept("k1", ["bebas"]), concept("k2", ["lobster"]), chosen=None))
    assert "k1 Minimalis: Bebas Neue" in item["detail"] and "k2 Minimalis: Lobster" in item["detail"]
    assert legitimasi.check_logo_fonts({"konsep": []})["status"] == "manual"


# ---------- font pada panduan ----------
def test_font_panduan_dari_google_fonts():
    fonts = [font("Judul", "Poppins", "sans-serif"), font("Isi teks", "Inter", "sans-serif")]
    item = legitimasi.check_typography({"warna": {"tipografi": fonts}})
    assert item["status"] == "lulus" and "Poppins dan Inter" in item["detail"]


def test_font_panduan_tidak_dikenal_diberi_catatan():
    fonts = [font("Judul", "Comic Sans MS", "sans-serif"), font("Isi teks", "Inter", "sans-serif")]
    item = legitimasi.check_typography({"warna": {"tipografi": fonts}})
    assert item["status"] == "peringatan" and "Comic Sans MS" in item["detail"] and "Inter" not in item["detail"].split("tidak dikenali")[0]
    assert legitimasi.check_typography({})["status"] == "manual"


# ---------- keunikan ikon ----------
def test_sidik_visual_dapat_direproduksi():
    assert legitimasi.icon_hash(icon_png(BASE_BITS)) == BASE_BITS
    assert legitimasi.icon_hash(icon_png(BASE_BITS ^ 0xFF)) == BASE_BITS ^ 0xFF


def test_keunikan_tanpa_logo_lain_lulus(database, assets):
    state = project(database, assets, "Kopi Senja")
    item = legitimasi.check_uniqueness(state, database, assets)
    assert item["status"] == "lulus" and "Belum ada logo klien lain" in item["detail"]


def test_keunikan_tanpa_ikon_perlu_dijalankan_ulang(database, assets):
    state = {"id": new_id(), "varian": {}}
    item = legitimasi.check_uniqueness(state, database, assets)
    assert item["status"] == "manual" and "Pilih konsep" in item["saran"]


@pytest.mark.parametrize("flipped, status", [(0, "gagal"), (3, "gagal"), (5, "gagal"), (8, "peringatan"), (10, "peringatan"), (16, "lulus"), (32, "lulus")])
def test_keunikan_menurut_selisih_sidik(database, assets, flipped, status):
    mine = project(database, assets, "Kopi Senja")
    mask = (1 << flipped) - 1
    project(database, assets, "Teh Pagi", BASE_BITS ^ mask)
    item = legitimasi.check_uniqueness(mine, database, assets)
    assert item["status"] == status and item["terdekat"] == "Teh Pagi" and item["selisih"] == flipped
    assert "1 ikon klien lain" in item["detail"]


def test_keunikan_memilih_ikon_terdekat_dan_melewati_aset_hilang(database, assets):
    mine = project(database, assets, "Kopi Senja")
    project(database, assets, "Jauh", BASE_BITS ^ 0xFFFF_FFFF)
    project(database, assets, "Dekat", BASE_BITS ^ 0b111)
    project(database, assets, "Tanpa Berkas", None)
    item = legitimasi.check_uniqueness(mine, database, assets)
    assert item["status"] == "gagal" and item["terdekat"] == "Dekat" and item["selisih"] == 3 and "2 ikon klien lain" in item["detail"]


# ---------- klaim pada teks ----------
def texts(*, positioning="", taglines=(), story="", examples=(), bio=""):
    return {"strategi": {"positioning": positioning, "tagline": list(taglines)},
            "salinan": {"cerita_merek": story, "contoh_kalimat": list(examples), "bio_media_sosial": bio}}


@pytest.mark.parametrize("text, kind, quote", [
    ("Kopi terbaik di Makassar.", "superlatif", "terbaik"),
    ("Paling enak se-kota.", "superlatif", "Paling enak"),
    ("Nomor 1 di kampus.", "superlatif", "Nomor 1"),
    ("Pelopor kopi susu.", "eksklusivitas", "Pelopor"),
    ("Rasa dijamin enak.", "janji mutlak", "dijamin"),
    ("Dijual dengan kepuasan 100%.", "janji mutlak", "100%"),
    ("Dijual dengan kepuasan 100 %.", "janji mutlak", "100 %"),
    ("Bisa menyembuhkan lelah.", "klaim kesehatan", "menyembuhkan"),
    ("Sudah bersertifikat dan BPOM.", "sertifikasi", "bersertifikat"),
    ("Tanpa pengawet.", "klaim bahan", "Tanpa pengawet"),
    ("Diskon besar hari ini.", "klaim harga", "Diskon"),
    ("Direkomendasikan dokter.", "rujukan ahli", "Direkomendasikan dokter"),
    ("Kopi asli Toraja.", "keaslian", "asli"),
    ("Merek kami \u00ae terdaftar.", "sertifikasi", "\u00ae"),
])
def test_klaim_yang_perlu_bukti_terdeteksi(text, kind, quote):
    found = legitimasi.find_claims(texts(positioning=text))
    assert any(item["jenis"] == kind and item["kutipan"] == quote and item["bagian"] == "Positioning" and item["saran"] for item in found), found


@pytest.mark.parametrize("text", [
    "Kopi susu dan roti bakar untuk sore yang tenang.", "Sore ini, kopi susu kami menunggumu.", "Hangat dan jelas.",
    "Pastikan kopi diseduh hangat.", "Ngopi dulu, tugas belakangan.", "Terima kasih sudah mampir ke Kopi Senja."])
def test_kalimat_biasa_tidak_ditandai(text):
    assert legitimasi.find_claims(texts(positioning=text, taglines=[text], story=text, examples=[text], bio=text)) == []


def test_klaim_tidak_dilaporkan_ganda_dan_mencantumkan_bagian():
    state = texts(positioning="Terbaik dan terbaik.", taglines=["Rasa terbaik", "Tanpa pengawet"], bio="Kopi asli.")
    found = legitimasi.find_claims(state)
    assert [(item["bagian"], item["kutipan"]) for item in found] == [
        ("Positioning", "Terbaik"), ("Tagline 1", "terbaik"), ("Tagline 2", "Tanpa pengawet"), ("Bio media sosial", "asli")]


def test_pemeriksaan_klaim_ringkasan_status():
    none_state = texts()
    item, found = legitimasi.check_claims(none_state)
    assert item["status"] == "manual" and found == []
    item, found = legitimasi.check_claims(texts(positioning="Kopi susu untuk sore tenang.", taglines=["Sederhana dan hangat"]))
    assert item["status"] == "lulus" and "2 teks" in item["detail"] and found == []
    item, found = legitimasi.check_claims(texts(positioning="Kopi terbaik.", story="Kopi asli dan dijamin.", examples=["Diskon hari ini"]))
    assert item["status"] == "peringatan" and len(found) == 4 and "4 klaim perlu dicek" in item["detail"] and "saran" in item
    many = texts(positioning="Terbaik, termurah, tercepat, terlengkap, terbesar.")
    item, found = legitimasi.check_claims(many)
    assert len(found) == 5 and "dan 1 lainnya" in item["detail"]


# ---------- pemeriksaan logo ----------
def qc(status, *checks):
    return {"konsep": "k1", "versi": 2, "status": status, "pemeriksaan": [{"judul": title, "status": result} for title, result in checks]}


def test_pemeriksaan_teknis_logo_dipetakan_ke_status_verifikasi():
    passed = legitimasi.check_logo_qc({"qc": qc("lulus", ("Kontras", "lulus"), ("Ukuran", "lulus"))})
    assert passed["status"] == "lulus" and "saran" not in passed and "2 lulus" in passed["detail"] and "versi 2" in passed["detail"]
    noted = legitimasi.check_logo_qc({"qc": qc("lulus_dengan_catatan", ("Kontras", "peringatan"), ("Ukuran", "lulus"))})
    assert noted["status"] == "peringatan" and "Perlu perhatian: Kontras" in noted["detail"] and "revisi" in noted["saran"]
    failed = legitimasi.check_logo_qc({"qc": qc("gagal", ("Kontras", "gagal"))})
    assert failed["status"] == "gagal"
    assert legitimasi.check_logo_qc({})["status"] == "manual"


def test_melanjutkan_meski_pemeriksaan_gagal_dicatat():
    item = legitimasi.check_logo_qc({"qc": qc("lulus", ("Kontras", "lulus")), "qc_diabaikan": True})
    assert item["status"] == "peringatan" and "Dilanjutkan atas keputusan pengguna" in item["detail"]


# ---------- asal pembuatan ----------
def test_asal_pembuatan_mode_mock(settings):
    state = scoped(concept("k1", ["bebas"], rancangan={"simbol": "monogram"}), chosen="k1")
    state["mode"] = {"model_bahasa": "mock", "model_gambar": "mock"}
    item = legitimasi.check_provenance(state, settings)
    assert item["status"] == "lulus" and "mode mock" in item["detail"] and "huruf awal nama" in item["detail"]


def test_asal_pembuatan_mencantumkan_model_hanya_bila_konfigurasi_sama(settings):
    state = scoped(concept("k1", ["bebas"], sumber_simbol="ai", tinjauan={"skor": 8}))
    state["mode"] = {"model_bahasa": "openai_compatible", "model_gambar": "mock"}
    live = replace(settings, llm_mode="openai_compatible", llm_model="gpt-uji")
    detail = legitimasi.check_provenance(state, live)["detail"]
    assert "model bahasa kompatibel OpenAI (model gpt-uji)" in detail and "simbol dirancang model bahasa" in detail and "Art Director 8/10" in detail
    other = legitimasi.check_provenance(state, settings)["detail"]
    assert "model bahasa kompatibel OpenAI." in other and "gpt-uji" not in other


def test_gambar_dari_model_diberi_catatan_pencarian_terbalik(settings):
    state = scoped(concept("k1", [], mode="raster"))
    state["mode"] = {"model_bahasa": "copilot", "model_gambar": "openai_compatible"}
    item = legitimasi.check_provenance(state, settings)
    assert item["status"] == "peringatan" and "GitHub Copilot." in item["detail"] and "gambar dari model gambar" in item["detail"]
    assert "pencarian gambar terbalik" in item["saran"]


# ---------- sidik berkas ----------
def test_sidik_berkas_sha256_hanya_untuk_berkas_utama_yang_ada(assets):
    pid = new_id()
    logo, guide = b"<svg xmlns='http://www.w3.org/2000/svg'/>", b"%PDF-1.4 uji"
    assets.save(pid, "ekspor/logo_penuh.svg", logo)
    assets.save(pid, "panduan/brand_guideline.pdf", guide)
    state = {"id": pid, "ekspor": {"berkas": [{"path": "ekspor/logo_penuh.svg"}, {"path": "ekspor/logo_hitam.svg"}, {"path": "ekspor/lain.svg"}]},
             "panduan": {"path": "panduan/brand_guideline.pdf"}}
    prints = legitimasi.file_fingerprints(state, assets)
    assert prints == [
        {"path": "ekspor/logo_penuh.svg", "sha256": hashlib.sha256(logo).hexdigest(), "ukuran": len(logo)},
        {"path": "panduan/brand_guideline.pdf", "sha256": hashlib.sha256(guide).hexdigest(), "ukuran": len(guide)}]


# ---------- gabungan ----------
def test_pemeriksaan_hasil_ai_pada_proyek_nyata(settings, database, assets, ready):
    checks, claims, prints = legitimasi.ai_checks(ready, settings, database, assets)
    assert [item["id"] for item in checks] == ["font_logo", "font_panduan", "keunikan_logo", "klaim_teks", "qc_logo", "asal_ai"]
    assert all(item["status"] in {"lulus", "peringatan", "gagal", "manual"} and item["detail"] for item in checks)
    assert isinstance(claims, list) and isinstance(prints, list)
