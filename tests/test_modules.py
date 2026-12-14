import base64
import copy
import io
import re
import threading
import xml.etree.ElementTree as ET
import zlib

import pytest
import numpy as np
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas

from app.core.database import new_id
from app.models import GuidelineCopy
from app.modules.export import ExportModule
from app.modules.guideline import FLOOR, PDKI_URL, GuidelineModule, safe
from app.modules.mockup import CARD_STACKS, Logos, MockupModule, business_kind, card_corners, product_label
from app.render import color
from app.render.kit import LogoKit
from tests.helpers import COPY_REPLY, make_image_context, prepare

EXPORT_FILES = {
    "ekspor/logo_penuh.svg", "ekspor/logo_penuh_sumber.svg", "ekspor/logo_ikon.svg", "ekspor/logo_hitam.svg", "ekspor/logo_putih.svg",
    "ekspor/logo_penuh_512.png", "ekspor/logo_penuh_1024.png", "ekspor/logo_penuh_2048.png",
    "ekspor/logo_ikon_1024.png", "ekspor/logo_hitam_1024.png", "ekspor/logo_putih_1024.png",
    "ekspor/favicon.ico", "ekspor/favicon_32.png", "ekspor/favicon_192.png",
    "ekspor/profil_instagram_terang.png", "ekspor/profil_instagram_warna.png",
    "ekspor/profil_umum_terang.png", "ekspor/profil_umum_warna.png",
}
MOCKUP_SIZES = {"kaos": (1600, 900), "cup": (1600, 900), "instagram": (1080, 1080), "kartu_nama": (1400, 900)}


def open_image(ctx, state, path):
    return Image.open(io.BytesIO(ctx.assets.read(state["id"], path)))


def pdf_text(data: bytes) -> str:
    """Teks yang tergambar pada halaman PDF. Aliran halaman dikompresi (ASCII85 + Flate), jadi didekode dahulu."""
    lines = []
    for match in re.finditer(rb"stream\r?\n(.*?)endstream", data, re.S):
        payload = match.group(1).strip().removesuffix(b"~>")
        try:
            content = zlib.decompress(base64.a85decode(payload))
        except (ValueError, zlib.error):
            continue
        lines += re.findall(rb"\((.*?)\) Tj", content)
    # Satu lintasan agar "\\" yang diikuti angka tidak terbaca sebagai kode oktal; karakter di atas ASCII ditulis sebagai \ddd.
    unescape = lambda m: m.group(1) if len(m.group(1)) == 1 else bytes([int(m.group(1), 8)])
    return " ".join(re.sub(rb"\\([()\\]|[0-7]{3})", unescape, line).decode("cp1252") for line in lines)


# ---------- LogoKit ----------
def test_logo_kit_memakai_palet_dan_versi_konsep_terpilih(ctx, ready):
    kit = LogoKit(ready, ctx)
    assert kit.vector and kit.concept["id"] == "k1" and kit.palette == ready["konsep"][0]["palet"]
    assert kit.get("penuh", 300).width == 300 and kit.get("ikon", 200).width == 200
    ready["konsep_terpilih"] = "k3"
    assert LogoKit(ready, ctx).concept["id"] == "k3"


# ---------- Modul Export ----------
def test_ekspor_vektor_lengkap_tanpa_berkas_teks(ctx, ready):
    result = ExportModule().run(ready, ctx)
    paths = {item["path"] for item in result["berkas"]}
    assert paths == EXPORT_FILES and len(result["berkas"]) == len(EXPORT_FILES)
    assert set(ctx.assets.files(ready["id"], ("ekspor",))) == EXPORT_FILES
    assert not any("teks" in path for path in paths)
    assert {item["jenis"] for item in result["berkas"]} == {"svg", "png", "favicon", "media_sosial"}
    assert all(item["deskripsi"] for item in result["berkas"])
    assert any("logo_penuh_sumber.svg" in note for note in result["catatan"])


def test_ekspor_svg_berupa_path_vektor_sejati(ctx, ready):
    result = ExportModule().run(ready, ctx)
    svgs = [item for item in result["berkas"] if item["jenis"] == "svg"]
    assert len(svgs) == 5 and all(item["vektor_sejati"] for item in svgs)
    for item in svgs:
        svg = ctx.assets.read(ready["id"], item["path"]).decode()
        root = ET.fromstring(svg.split("?>", 1)[-1])
        paths = sum(1 for node in root.iter() if node.tag.endswith("path"))
        if item["path"].endswith("sumber.svg"):
            assert "<text" in svg
        else:
            assert paths >= 1 and "<text" not in svg, item["path"]
    full = ctx.assets.read(ready["id"], "ekspor/logo_penuh.svg").decode()
    assert full.count("<path") >= 3


def test_ekspor_png_favicon_dan_foto_profil(ctx, ready):
    ExportModule().run(ready, ctx)
    icon = open_image(ctx, ready, "ekspor/favicon.ico")
    assert {(16, 16), (32, 32), (48, 48), (64, 64)} <= set(icon.info["sizes"])
    assert open_image(ctx, ready, "ekspor/favicon_32.png").size == (32, 32)
    assert open_image(ctx, ready, "ekspor/favicon_192.png").size == (192, 192)
    for width in (512, 1024, 2048):
        logo = open_image(ctx, ready, f"ekspor/logo_penuh_{width}.png")
        assert logo.mode == "RGBA" and logo.width == width and logo.getpixel((0, 0))[3] == 0
    assert open_image(ctx, ready, "ekspor/logo_ikon_1024.png").width == 1024
    palette = ready["konsep"][0]["palet"]
    colored = open_image(ctx, ready, "ekspor/profil_instagram_warna.png")
    assert colored.size == (1080, 1080) and colored.getpixel((5, 5))[:3] == color.hex_to_rgb(palette["primary"])
    light = open_image(ctx, ready, "ekspor/profil_umum_terang.png")
    assert light.size == (400, 400) and light.getpixel((5, 5))[:3] == color.hex_to_rgb(palette["light"])


def test_ekspor_ulang_membersihkan_hasil_lama(ctx, ready):
    ExportModule().run(ready, ctx)
    ctx.assets.save(ready["id"], "ekspor/logo_teks.svg", b"x")
    ExportModule().run(ready, ctx)
    assert not ctx.assets.exists(ready["id"], "ekspor/logo_teks.svg")


def test_ekspor_mode_gambar_nyata(settings, database, assets, state):
    context = make_image_context(settings, database, assets, [])
    prepare(state, context)
    result = ExportModule().run(state, context)
    assert any("model gambar" in note for note in result["catatan"])
    assert {item["path"] for item in result["berkas"]} == EXPORT_FILES - {"ekspor/logo_penuh_sumber.svg"}
    logo = Image.open(io.BytesIO(assets.read(state["id"], "ekspor/logo_penuh_512.png")))
    assert logo.mode == "RGBA" and logo.getchannel("A").getextrema()[0] == 0


# ---------- Modul Mockup ----------
def test_mockup_empat_gambar(ctx, ready):
    results = MockupModule().run(ready, ctx)
    assert [m["path"] for m in results] == [f"mockup/{key}.png" for key in ("kaos", "cup", "instagram", "kartu_nama")]
    assert [m["judul"] for m in results] == ["Kaos", "Cup", "Postingan Instagram", "Kartu nama"] and all(m["deskripsi"] for m in results)
    for key, size in MOCKUP_SIZES.items():
        data = ctx.assets.read(ready["id"], f"mockup/{key}.png")
        assert data.startswith(b"\x89PNG\r\n\x1a\n") and Image.open(io.BytesIO(data)).size == size
    assert set(ctx.assets.files(ready["id"], ("mockup",))) == {f"mockup/{key}.png" for key in MOCKUP_SIZES}


def test_mockup_instagram_memakai_warna_utama_konsep(ctx, ready):
    MockupModule().run(ready, ctx)
    pixels = np.asarray(open_image(ctx, ready, "mockup/instagram.png").convert("RGB"), np.int16).reshape(-1, 3)
    primary = np.array(color.hex_to_rgb(ready["konsep"][0]["palet"]["primary"]))
    # Postingan di layar ponsel berlatar warna utama; pantulan kaca dan cahaya hanya menggeser warnanya sedikit.
    assert (np.abs(pixels - primary).max(axis=1) <= 12).mean() > 0.05


def test_mockup_ulang_membersihkan_mockup_lama(ctx, ready):
    for old in ("kemasan", "papan_nama"):
        ctx.assets.save(ready["id"], f"mockup/{old}.png", b"x")
    MockupModule().run(ready, ctx)
    assert not any(ctx.assets.exists(ready["id"], f"mockup/{old}.png") for old in ("kemasan", "papan_nama"))


@pytest.mark.parametrize("profil, jenis, kunci", [
    ({"bidang": "kedai kopi", "produk": "kopi susu dan roti bakar"}, "minuman", ["kaos", "cup"]),
    ({"bidang": "makanan", "produk": "kue"}, "makanan", ["kotak", "tas"]),
    ({"bidang": "toko kue", "produk": "brownies dan bolu"}, "makanan", ["kotak", "tas"]),
    ({"bidang": "UMKM camilan", "produk": "keripik pisang"}, "kemasan", ["pouch", "tas"]),
    ({"bidang": "roastery", "produk": "kopi bubuk dan biji kopi"}, "kemasan", ["pouch", "tas"]),
    ({"bidang": "toko batik", "produk": "kain dan baju batik"}, "fashion", ["kaos", "tas"]),
    ({"bidang": "toko sembako", "produk": "beras, minyak, dan gula"}, "toko", ["neon_box", "tas"]),
    ({"bidang": "jasa laundry kiloan", "produk": "cuci setrika"}, "jasa", ["neon_box", "kaos"]),
    ({"bidang": "jual beli mobil", "produk": "mobil bekas"}, "jasa", ["neon_box", "kaos"]),
    ({"bidang": "usaha keluarga", "produk": "macam-macam"}, "jasa", ["neon_box", "kaos"]),
])
def test_mockup_menyesuaikan_jenis_usaha(profil, jenis, kunci):
    # Penjual kue tidak mendapat cup minuman; media mengikuti jenis usaha, sedangkan Instagram dan kartu nama selalu ada.
    assert business_kind(profil) == jenis
    assert [key for key, _, _ in MockupModule().plan(profil)] == kunci + ["instagram", "kartu_nama"]


def test_judul_kotak_dan_label_produk_mengikuti_profil():
    titles = lambda profil: [title for _, title, _ in MockupModule().plan(profil)]
    assert titles({"bidang": "toko kue", "produk": "kue ulang tahun"})[0] == "Kotak kue"
    assert titles({"bidang": "warung makan", "produk": "nasi goreng dan ayam bakar"})[0] == "Kotak makanan"
    assert product_label({"produk": "keripik pisang dan kopi bubuk"}) == "Keripik pisang"
    assert product_label({"produk": "mobil (jual beli mobil)"}) == "Mobil"
    assert product_label({"produk": "", "bidang": "laundry"}) == "Laundry"


def test_mockup_toko_kue_berupa_kotak_dan_tas(ctx, ready):
    ready["profil"].update(bidang="toko kue", produk="kue ulang tahun dan brownies")
    results = MockupModule().run(ready, ctx)
    assert [m["path"] for m in results] == [f"mockup/{key}.png" for key in ("kotak", "tas", "instagram", "kartu_nama")]
    assert [m["judul"] for m in results][:2] == ["Kotak kue", "Tas belanja"] and all(m["deskripsi"] for m in results)
    for key in ("kotak", "tas"):
        assert open_image(ctx, ready, f"mockup/{key}.png").size == (1600, 900)
    assert not ctx.assets.exists(ready["id"], "mockup/cup.png")


def test_mockup_pouch_dan_neon_box_dirender(ctx, ready):
    kit = LogoKit(ready, ctx)
    module, logos = MockupModule(), Logos(kit)
    for build in (module._pouch, module._sign):
        image = Image.open(io.BytesIO(build(logos, kit.palette, "Kopi Senja", "Ngopi sore", "kedai kopi", "Kopi susu")))
        pixels = np.asarray(image.convert("L"), np.float32)
        assert image.size == (1600, 900) and pixels.std() > 10


def test_tumpukan_kartu_depan_dan_belakang_tidak_saling_menutupi():
    # Logo kartu depan (termasuk logo bersusun yang tinggi) tidak boleh tertutup kartu belakang.
    def area(stack):
        image = Image.new("1", (1400, 900))
        for center, angle in stack:
            ImageDraw.Draw(image).polygon(card_corners(center, angle), fill=1)
        return np.asarray(image)

    front, back = area(CARD_STACKS["depan"]), area(CARD_STACKS["belakang"])
    assert front.any() and back.any() and not (front & back).any()


# ---------- Modul Guideline ----------
def test_panduan_pdf_sembilan_halaman_dengan_tautan_pdki(ctx, ready):
    result = GuidelineModule().run(ready, ctx)
    assert set(result) == {"path", "halaman", "pdki_url", "kelas_nice"}
    assert result["path"] == "panduan/brand_guideline.pdf" and result["halaman"] == 9
    assert result["pdki_url"] == PDKI_URL == "https://pdki-indonesia.dgip.go.id" and result["kelas_nice"] == [30, 43]
    data = ctx.assets.read(ready["id"], result["path"])
    assert data.startswith(b"%PDF") and len(re.findall(rb"/Type /Page\b(?!s)", data)) == 9
    # Halaman dikompresi, tetapi anotasi tautan adalah objek biasa sehingga dapat diperiksa langsung.
    assert len(re.findall(rb"/Subtype /Link", data)) == 1
    assert re.search(rb"/URI \(" + re.escape(PDKI_URL.encode()) + rb"\)", data)
    text = pdf_text(data)
    assert PDKI_URL in text and "kelas Nice" in text and "30, 43" in text and "Cek merek di PDKI" in text


def test_panduan_memuat_isi_brand(ctx, ready):
    data = ctx.assets.read(ready["id"], GuidelineModule().run(ready, ctx)["path"])
    text = pdf_text(data)
    assert ready["strategi"]["tagline"][0][:30] in text and ready["warna"]["tipografi"][0]["nama"] in text
    assert ready["warna"]["palet"][0]["hex"] in text and "BRAND GUIDELINE" in text


def flat(text: str) -> str:
    return " ".join(text.split())


def test_panduan_tanpa_salinan_memakai_kalimat_bawaan(ctx, ready):
    assert not ready.get("salinan")
    text = flat(pdf_text(ctx.assets.read(ready["id"], GuidelineModule().run(ready, ctx)["path"])))
    assert "Sebut Kopi Senja secara konsisten" in text and "Janji yang tidak dapat dibuktikan" in text
    assert "Cerita brand" not in text and "Contoh kalimat" not in text and "Bio media sosial" not in text


def test_panduan_memakai_salinan_yang_ditulis_model(ctx, ready):
    ready["salinan"] = GuidelineCopy.model_validate(COPY_REPLY).model_dump()
    result = GuidelineModule().run(ready, ctx)
    text = flat(pdf_text(ctx.assets.read(ready["id"], result["path"])))
    assert result["halaman"] == 9
    written = [COPY_REPLY["cerita_merek"], COPY_REPLY["penggunaan_logo"], COPY_REPLY["bio_media_sosial"],
               *COPY_REPLY["lakukan"], *COPY_REPLY["hindari"], *COPY_REPLY["contoh_kalimat"]]
    assert all(flat(item) in text for item in written)
    assert "Cerita brand" in text and "Contoh kalimat" in text and "Bio media sosial" in text
    # Kalimat bawaan modul tidak dipakai bila model sudah menulis isinya.
    assert "Sebut Kopi Senja secara konsisten" not in text and "Janji yang tidak dapat dibuktikan" not in text
    assert "Gunakan logo penuh sebagai versi utama" in text


def words(prefix: str, count: int) -> str:
    return " ".join(f"{prefix}{number:02d}" for number in range(count))


def test_panduan_dengan_salinan_terpanjang_tidak_terpotong_dan_tidak_menimpa_footer(ctx, ready, monkeypatch):
    longest = {"cerita_merek": words("cerita", 66), "penggunaan_logo": words("logo", 74),
               "lakukan": [words(f"l{index}x", 26) for index in range(5)], "hindari": [words(f"h{index}x", 26) for index in range(5)],
               "contoh_kalimat": [words(f"c{index}x", 33) for index in range(4)], "bio_media_sosial": words("bio", 26)}
    ready["salinan"] = GuidelineCopy.model_validate(longest).model_dump()
    assert ready["salinan"] == longest
    drawn, original = [], canvas.Canvas.drawString

    def spy(self, x, y, text, *args, **kwargs):
        drawn.append((y, text))
        return original(self, x, y, text, *args, **kwargs)

    monkeypatch.setattr(canvas.Canvas, "drawString", spy)
    result = GuidelineModule().run(ready, ctx)
    text = flat(pdf_text(ctx.assets.read(ready["id"], result["path"])))
    written = [longest["cerita_merek"], longest["penggunaan_logo"], longest["bio_media_sosial"],
               *longest["lakukan"], *longest["hindari"], *longest["contoh_kalimat"]]
    assert [item for item in written if flat(item) not in text] == []
    assert result["halaman"] == 10 and "Gaya bahasa (lanjutan)" in text
    assert [item for item in drawn if item[0] < FLOOR and not item[1].startswith("Kawan Brand - draf")] == []


def test_panduan_dengan_salinan_aman_untuk_karakter_tak_didukung(ctx, ready):
    ready["salinan"] = GuidelineCopy.model_validate({**COPY_REPLY, "contoh_kalimat": ["Sampai jumpa 😀 di kedai!", "“Ngopi” dulu, ya."],
                                                     "bio_media_sosial": "Kopi susu ☕ untuk sore yang tenang."}).model_dump()
    text = flat(pdf_text(ctx.assets.read(ready["id"], GuidelineModule().run(ready, ctx)["path"])))
    assert "Sampai jumpa ? di kedai!" in text and "“Ngopi” dulu, ya." in text and "Kopi susu ? untuk sore" in text


def test_panduan_aman_dijalankan_bersamaan_untuk_dua_proyek(ctx, ready):
    module, other = GuidelineModule(), {**copy.deepcopy(ready), "id": new_id()}
    reached, release, results = threading.Event(), threading.Event(), {}
    about = module._about

    def hold(*args):
        if not reached.is_set():
            reached.set()
            assert release.wait(timeout=60)
        return about(*args)

    module._about = hold
    worker = threading.Thread(target=lambda: results.update(first=module.run(ready, ctx)))
    worker.start()
    try:
        assert reached.wait(timeout=60)
        results["second"] = module.run(other, ctx)
    finally:
        release.set()
        worker.join(timeout=120)
    assert results["first"]["halaman"] == results["second"]["halaman"] == 9
    numbers = re.findall(r"Halaman (\d+)", pdf_text(ctx.assets.read(ready["id"], results["first"]["path"])))
    assert sorted(map(int, numbers)) == list(range(2, 10))


def test_pdf_mengganti_karakter_tak_didukung():
    assert safe("Halo 😀 dunia") == "Halo ? dunia" and safe("“kutip”") == "“kutip”"


@pytest.mark.parametrize("bidang,produk,expected", [
    ("kedai kopi", "kopi susu", [30, 43]), ("fashion", "baju", [25, 18, 14]), ("jasa serabutan", "hal acak", [35]),
])
def test_kelas_nice_mengikuti_bidang_usaha(bidang, produk, expected):
    assert GuidelineModule.nice_classes({"profil": {"bidang": bidang, "produk": produk}}) == expected
