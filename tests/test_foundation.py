import base64
import io
import json
import xml.etree.ElementTree as ET
from dataclasses import replace

import httpx
import pytest
from PIL import Image, ImageDraw

from app.core.config import Settings
from app.core.database import Database, ProjectNotFound, new_id
from app.core.llm import ImageClient, LLM, ModelError, user_content
from app.models import clean, slug, valid_name
from app.render import color
from app.render.logo import mono, png_bytes, svg_text, texts
from app.render.mark import MOTIFS, STYLES, build_logo
from app.render.palette import STYLE_FAMILY, adjust_palette, base_palette, color_system
from app.render.sheet import contact_sheet

PALETTE = {"primary": "#C2410C", "secondary": "#7C2D12", "accent": "#F59E0B",
           "dark": "#1F1410", "light": "#FFFFFF"}
BLUE = {"primary": "#1E88E5", "secondary": "#6FA8DC", "accent": "#F59E0B", "dark": "#10202F", "light": "#FFFFFF"}


def test_pengaturan_aman_secara_bawaan():
    settings = Settings()
    assert settings.llm_mode == settings.image_mode == "mock"
    assert settings.host == "127.0.0.1" and settings.retry_count == 2


@pytest.mark.parametrize("kwargs", [
    {"host": "0.0.0.0"}, {"llm_mode": "openai_compatible"}, {"image_mode": "openai_compatible"},
    {"image_size": "besar"}, {"max_image_calls": -1},
])
def test_pengaturan_tidak_valid(kwargs):
    with pytest.raises(ValueError):
        Settings(**kwargs)


def test_pengaturan_harga_sudah_dihapus():
    settings = Settings()
    assert not hasattr(settings, "harga_logo") and not hasattr(settings, "harga_lengkap")
    with pytest.raises(TypeError):
        Settings(harga_logo=149_000)


def test_pengaturan_pemeriksaan_domain_dan_merek_sudah_dihapus(monkeypatch, tmp_path):
    settings = Settings()
    assert not hasattr(settings, "domain_check") and not hasattr(settings, "trademark_data_path")
    for kwargs in ({"domain_check": "dns"}, {"trademark_data_path": tmp_path / "merek.json"}):
        with pytest.raises(TypeError):
            Settings(**kwargs)
    # Berkas .env lama yang masih memuat opsi tersebut tidak boleh membuat aplikasi gagal menyala.
    monkeypatch.setattr("app.core.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DOMAIN_CHECK", "dns")
    monkeypatch.setenv("TRADEMARK_DATA_PATH", str(tmp_path / "merek.json"))
    assert Settings.from_env().data_dir == tmp_path


def test_aset_menolak_jalur_berbahaya(assets):
    pid = new_id()
    assets.save(pid, "konsep/k1_v1.png", b"data")
    assert assets.read(pid, "konsep/k1_v1.png") == b"data"
    for bad in ["../x.png", "konsep/../../x.png", "/etc/passwd.png", "konsep\\x.png", "a.exe", "konsep/k1.PNG"]:
        with pytest.raises(ProjectNotFound):
            assets.save(pid, bad, b"x")
    with pytest.raises(ProjectNotFound):
        assets.read("../" + pid, "konsep/k1_v1.png")


def test_database_proyek_dan_peristiwa(database):
    state = {"id": new_id(), "dibuat": "2026-01-01T00:00:00+00:00", "status": "baru"}
    database.create(state)
    state["status"] = "selesai"
    database.save(state)
    database.event(state["id"], "orchestrator", "uji", {"a": 1})
    assert database.load(state["id"])["status"] == "selesai"
    assert database.events(state["id"])[0]["rincian"] == {"a": 1}
    database.delete(state["id"])
    with pytest.raises(ProjectNotFound):
        database.load(state["id"])


def test_cadangan_database_utuh_dan_tidak_menimpa(database):
    state = {"id": new_id(), "dibuat": "2026-01-01T00:00:00+00:00", "status": "lama"}
    database.create(state)
    backup = database.backup(".cadangan")
    assert backup.name == database.path.name + ".cadangan"
    state["status"] = "baru"
    database.save(state)
    assert database.backup(".cadangan") == backup
    assert Database(backup).load(state["id"])["status"] == "lama"


def test_tulis_ulang_peristiwa_mengganti_dan_menghapus(database):
    project_id = new_id()
    database.create({"id": project_id, "dibuat": "2026-01-01T00:00:00+00:00"})
    for agent, event in [("lama_agent", "a"), ("buang_agent", "b"), ("orchestrator", "buang"), ("orchestrator", "tetap")]:
        database.event(project_id, agent, event)
    database.rewrite_events({"lama_agent": "baru_agent"}, {"buang_agent"}, {"buang"})
    assert [(e["agent"], e["peristiwa"]) for e in database.events(project_id)] == [("baru_agent", "a"), ("orchestrator", "tetap")]


@pytest.mark.parametrize("name", ["Kopi Senja", "A&B Studio", "Toko O'Neil", "Warung 99", "Ibu-Ibu Kreatif", "PT. Maju Jaya", "Café Éclair"])
def test_nama_usaha_valid(name):
    assert valid_name(name) == name
    assert valid_name("  " + name.replace(" ", "   ") + " ") == name


@pytest.mark.parametrize("name", ["", "A", "<b>Kopi</b>", "Kopi_Senja", "日本語", "K" * 41, "-Kopi", "Kopi -"])
def test_nama_usaha_tidak_valid(name):
    with pytest.raises(ValueError):
        valid_name(name)


def test_slug_dan_pembersihan_teks():
    assert slug("Kopi Senja & Co.") == "kopisenjaco"
    assert "<" not in clean("bidang <img src=x> toko") and clean("  a \x00 b\n c ") == "a b c"


def test_warna_dasar():
    assert color.contrast_ratio("#000000", "#FFFFFF") == 21.0
    assert color.rgb_to_cmyk("#FF0000") == (0, 100, 100, 0)
    assert color.hsl_to_hex(*color.hex_to_hsl("#3366CC")) == "#3366CC"
    with pytest.raises(ValueError):
        color.normalize_hex("merah")


def test_warna_yang_dihindari():
    rules = color.parse_avoided(["merah", "hitam"])
    assert {rule["nama"] for rule in rules} == {"merah", "hitam"}
    assert color.conflicts("#D32F2F", rules) and color.conflicts("#0A0A0A", rules)
    assert not color.conflicts("#1E88E5", rules)
    assert not color.conflicts(color.avoid("#D32F2F", rules), rules)
    assert color.parse_avoided(["tidak ada warna khusus"]) == []


def test_hangat_dan_sejuk():
    hue = lambda value: color.hex_to_hsl(value)[0]
    assert color.hue_distance(hue(color.warm_cool("#1E88E5", 1)), 28) < color.hue_distance(hue("#1E88E5"), 28)
    assert color.hue_distance(hue(color.warm_cool("#E53935", -1)), 210) < color.hue_distance(hue("#E53935"), 210)


def test_pergeseran_hangat_dibatasi_agar_warna_tidak_berganti_keluarga():
    hue = lambda value: color.hex_to_hsl(value)[0]
    # Biru yang diminta "agak lebih hangat" bergeser paling jauh 30 derajat, bukan menjadi hijau cerah.
    for blue in ("#0B5C8A", "#1E88E5", "#4FB3BF"):
        assert color.hue_distance(hue(blue), hue(color.warm_cool(blue, 1, 0.4))) <= 30.5
    assert color.hue_distance(hue("#0B5C8A"), hue(color.warm_cool("#0B5C8A", 1, 0.8))) <= 60.5
    # Warna yang sudah dekat dengan sasaran tetap bergeser proporsional (tidak terpotong batas).
    near = "#E8A33C"
    assert color.hue_distance(hue(near), hue(color.warm_cool(near, 1, 0.4))) < 10
    # Arah sejuk memakai batas yang sama.
    assert color.hue_distance(hue("#E53935"), hue(color.warm_cool("#E53935", -1, 0.4))) <= 30.5


def test_penyesuaian_palet_menggeser_warna_tanpa_mengubah_masukan():
    original = dict(BLUE)
    hsl = lambda value: color.hex_to_hsl(value)
    warmer = adjust_palette(BLUE, [], {"warmth": 2})
    assert BLUE == original and list(warmer) == list(BLUE) and all(color.normalize_hex(value) == value for value in warmer.values())
    assert color.hue_distance(hsl(warmer["primary"])[0], 28) < color.hue_distance(hsl(BLUE["primary"])[0], 28)
    assert hsl(adjust_palette(BLUE, [], {"lightness": 0.1})["primary"])[2] > hsl(BLUE["primary"])[2]
    assert hsl(adjust_palette(BLUE, [], {"saturation": -0.3})["primary"])[1] < hsl(BLUE["primary"])[1]
    assert adjust_palette(BLUE, [], {"font": "serif", "case": "upper"})["dark"] == BLUE["dark"]


def test_penyesuaian_palet_tetap_menghindari_warna_yang_dihindari():
    rules = color.parse_avoided(["biru"])
    assert color.conflicts(BLUE["primary"], rules)
    adjusted = adjust_palette(BLUE, rules, {"warmth": 0})
    assert not any(color.conflicts(adjusted[role], rules) for role in ("primary", "secondary", "accent", "dark"))


@pytest.mark.parametrize("style", list(STYLE_FAMILY))
def test_palet_dasar_lima_peran_untuk_setiap_gaya(style):
    palette = base_palette(style, 200, [])
    assert list(palette) == ["primary", "secondary", "accent", "dark", "light"] and palette["light"] == "#FFFFFF"
    assert all(color.normalize_hex(value) == value for value in palette.values())
    assert color.contrast_ratio(palette["dark"], palette["light"]) >= 7
    assert base_palette(style, 200, color.parse_avoided(["putih"]))["light"] != "#FFFFFF"
    assert len({base_palette(item, 200, [])["primary"] for item in STYLE_FAMILY}) == 4


def test_sistem_warna_memilih_dua_font_dan_memperingatkan_warna_dihindari():
    rules = color.parse_avoided(["biru"])
    system = color_system(BLUE, rules, "serif")
    heading = system["tipografi"][0]
    assert [font["nama"] for font in system["tipografi"]] == ["Playfair Display", "Lato"]
    assert heading["url"] == "https://fonts.google.com/specimen/Playfair+Display" and heading["css"] == "font-family: 'Playfair Display', serif;"
    assert len(system["peringatan"]) == 2 and "primary" in system["peringatan"][0]
    assert all(row["lulus_aa"] == (row["rasio"] >= 4.5) and row["lulus_aa_teks_besar"] == (row["rasio"] >= 3.0) for row in system["kontras"])
    assert color_system(BLUE, [], "rounded")["peringatan"] == []
    assert [font["nama"] for font in color_system(BLUE, [], "rounded")["tipografi"]] == ["Fredoka", "Nunito"]


@pytest.mark.parametrize("motif", MOTIFS)
@pytest.mark.parametrize("style", list(STYLES))
def test_semua_motif_dan_gaya_valid(motif, style):
    spec = build_logo("Kopi Nusa", motif, style, PALETTE)
    root = ET.fromstring(svg_text(spec))
    assert root.tag.endswith("svg")
    image = Image.open(io.BytesIO(png_bytes(spec, 300)))
    assert image.size == (300, 300) and image.getchannel("A").getbbox() is not None


@pytest.mark.parametrize("variant,size", [("penuh", (900, 900)), ("ikon", (600, 600)), ("teks", (1200, 360))])
def test_varian_dan_tata_letak(variant, size):
    assert (lambda s: (s["w"], s["h"]))(build_logo("Nusa", "leaf", "minimalis", PALETTE, variant=variant)) == size
    horizontal = build_logo("Nusa", "leaf", "minimalis", PALETTE, layout="horizontal")
    assert horizontal["w"] > horizontal["h"]


def test_nama_berbahaya_di_escape():
    spec = build_logo('A & B <x> "q"', "spark", "minimalis", PALETTE)
    svg = svg_text(spec)
    assert "<x>" not in svg and "&amp;" in svg
    ET.fromstring(svg)


def test_hitam_putih_dan_penyesuaian():
    spec = build_logo("Nusa", "cup", "playful", PALETTE)
    black = mono(spec, "#000000", "#FFFFFF")
    assert set(color.normalize_hex(e["fill"]) for e in black["elements"]) <= {"#000000", "#FFFFFF"}
    upper = build_logo("Nusa", "cup", "minimalis", PALETTE, adjustments={"case": "upper", "simplify": 2})
    assert texts(upper) == ["NUSA"]
    assert len(upper["elements"]) < len(spec["elements"])


def tile_png(size, box=None, color_name="#D32F2F", mode="RGBA", background=(0, 0, 0, 0)):
    image = Image.new(mode, size, background)
    box = box or (size[0] // 4, size[1] // 4, size[0] * 3 // 4, size[1] * 3 // 4)
    ImageDraw.Draw(image).rectangle(box, fill=color_name)
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


def has_ink(image):
    """Ada piksel yang bukan putih pada gambar RGB (nilai terkecil salah satu kanal di bawah 255)."""
    return any(low < 255 for low, _ in image.getextrema())


@pytest.mark.parametrize("count,expected", [(1, (960, 480)), (2, (960, 480)), (3, (960, 960)), (4, (960, 960))])
def test_lembar_kontak_dua_kolom_dengan_tinggi_mengikuti_jumlah_gambar(count, expected):
    sheet = Image.open(io.BytesIO(contact_sheet([(f"k{n}", tile_png((300, 300))) for n in range(1, count + 1)])))
    assert sheet.size == expected and sheet.mode == "RGB"


def test_lembar_kontak_menempel_logo_transparan_di_atas_alas_putih_dengan_label():
    sheet = Image.open(io.BytesIO(contact_sheet([("k1", tile_png((200, 200))), ("k2", tile_png((200, 200), color_name="#1E88E5"))])))
    # Logo yang lebih kecil dari kotak tidak diperbesar dan diletakkan di tengah ruang di bawah label.
    assert sheet.getpixel((240, 56 + (480 - 56) // 2)) == (211, 47, 47)
    assert sheet.getpixel((480 + 240, 56 + (480 - 56) // 2)) == (30, 136, 229)
    # Bagian transparan menjadi putih, bukan hitam, dan alas di luar logo tetap putih.
    assert sheet.getpixel((150, 175)) == (255, 255, 255) and sheet.getpixel((30, 470)) == (255, 255, 255)
    # Label id konsep tergambar di pojok kiri atas tiap kotak.
    assert has_ink(sheet.crop((10, 8, 120, 52))) and has_ink(sheet.crop((490, 8, 600, 52)))


def test_lembar_kontak_mempertahankan_rasio_gambar_lebar():
    wide = tile_png((1024, 341), box=(0, 0, 1023, 340), color_name="#2E7D32", mode="RGB", background="white")
    sheet = Image.open(io.BytesIO(contact_sheet([("k1", wide)]))).convert("RGB")
    # Gambar 1024x341 menjadi 440x146 di tengah ruang di bawah label; di atas dan di bawahnya tetap putih.
    green = [(x, y) for x in range(0, 480, 4) for y in range(56, 480, 2) if sheet.getpixel((x, y)) != (255, 255, 255)
             and sheet.getpixel((x, y))[1] > 100 and sheet.getpixel((x, y))[0] < 80]
    xs, ys = [x for x, _ in green], [y for _, y in green]
    assert max(xs) - min(xs) in range(430, 446) and max(ys) - min(ys) in range(140, 150)
    assert abs((min(xs) + max(xs)) / 2 - 240) <= 4 and abs((min(ys) + max(ys)) / 2 - (56 + (480 - 56) / 2)) <= 4


def test_lembar_kontak_menolak_gambar_rusak():
    with pytest.raises(OSError):
        contact_sheet([("k1", b"bukan gambar")])


def test_klien_gambar_mock_tidak_memanggil_jaringan(clients):
    llm, images = clients
    assert llm.mock and images.mock
    with pytest.raises(ModelError):
        images.generate("logo")


def png_b64() -> str:
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), "white").save(buffer, "PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def test_klien_gambar_nyata(settings):
    seen = []

    def respond(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"data": [{"b64_json": png_b64()}]})

    config = replace(settings, image_mode="openai_compatible", image_model="model-uji", image_api_key="rahasia")
    data = ImageClient(config, httpx.MockTransport(respond)).generate("logo kopi")
    assert Image.open(io.BytesIO(data)).mode == "RGBA"
    assert seen[0]["model"] == "model-uji" and seen[0]["n"] == 1


def test_klien_gambar_menolak_data_rusak_dan_retry(settings):
    calls = []

    def respond(request):
        calls.append(1)
        return httpx.Response(200, json={"data": [{"b64_json": base64.b64encode(b"bukan gambar").decode()}]})

    config = replace(settings, image_mode="openai_compatible", image_model="m")
    with pytest.raises(ModelError) as error:
        ImageClient(config, httpx.MockTransport(respond)).generate("x")
    assert len(calls) == 3 and "rahasia" not in str(error.value)


def test_klien_gambar_tidak_mengunduh_url_asing(settings):
    def respond(request):
        return httpx.Response(200, json={"data": [{"url": "https://penyerang.example/x.png"}]})

    config = replace(settings, image_mode="openai_compatible", image_model="m")
    with pytest.raises(ModelError):
        ImageClient(config, httpx.MockTransport(respond)).generate("x")


@pytest.mark.parametrize("status,hint", [
    (400, "kosongkan IMAGE_RESPONSE_FORMAT"), (401, "bukan token GitHub atau login Copilot"), (403, "verifikasi organisasi"),
    (404, "IMAGE_MODEL dan IMAGE_BASE_URL"), (429, "Batas laju atau kuota")])
def test_galat_klien_gambar_memberi_petunjuk_menurut_kode_http_tanpa_membocorkan_isi_galat(settings, status, hint):
    calls = []

    def respond(request):
        calls.append(1)
        return httpx.Response(status, json={"error": {"message": "Incorrect API key provided: sk-rahasia123"}})

    config = replace(settings, image_mode="openai_compatible", image_model="m", image_api_key="sk-rahasia123")
    with pytest.raises(ModelError) as error:
        ImageClient(config, httpx.MockTransport(respond)).generate("x")
    text = str(error.value)
    assert text.startswith("Model gambar tidak tersedia (") and "Periksa konfigurasi lalu coba lagi. " in text and hint in text
    assert "rahasia" not in text and "sk-" not in text
    # Galat klien (400, 401, 403, 404) tidak diulang; batas laju diulang sebanyak pengaturan retry.
    assert len(calls) == (config.retry_count + 1 if status == 429 else 1)


def test_galat_gambar_tanpa_kode_http_dan_galat_klien_teks_tidak_memakai_petunjuk_gambar(settings):
    from pydantic import BaseModel

    class Hasil(BaseModel):
        nilai: int

    image = replace(settings, image_mode="openai_compatible", image_model="m")
    with pytest.raises(ModelError) as error:
        ImageClient(image, httpx.MockTransport(lambda request: httpx.Response(200, json={"data": []}))).generate("x")
    assert str(error.value) == "Model gambar tidak tersedia (IndexError). Periksa konfigurasi lalu coba lagi."
    text = replace(settings, llm_mode="openai_compatible", llm_model="m")
    with pytest.raises(ModelError) as error:
        LLM(text, httpx.MockTransport(lambda request: httpx.Response(401, json={}))).json("s", "u", Hasil)
    assert str(error.value) == "Model bahasa tidak tersedia (HTTP 401). Periksa konfigurasi lalu coba lagi."


def test_llm_json_nyata_dan_tidak_valid(settings):
    from pydantic import BaseModel

    class Hasil(BaseModel):
        nilai: int

    def ok(request):
        return httpx.Response(200, json={"choices": [{"message": {"content": 'Ini: {"nilai": 3}'}}]})

    config = replace(settings, llm_mode="openai_compatible", llm_model="m")
    assert LLM(config, httpx.MockTransport(ok)).json("s", "u", Hasil).nilai == 3
    bad = httpx.MockTransport(lambda r: httpx.Response(200, json={"choices": [{"message": {"content": '{"nilai": "x"}'}}]}))
    with pytest.raises(ModelError):
        LLM(config, bad).json("s", "u", Hasil)


class Hasil(__import__("pydantic").BaseModel):
    nilai: int


def test_temperature_dapat_dikosongkan(settings):
    seen = []

    def respond(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"nilai": 1}'}}]})

    base = replace(settings, llm_mode="openai_compatible", llm_model="m")
    LLM(base, httpx.MockTransport(respond)).json("s", "u", Hasil)
    LLM(replace(base, llm_temperature=None), httpx.MockTransport(respond)).json("s", "u", Hasil)
    assert seen[0]["temperature"] == 0.4 and "temperature" not in seen[1]


def png_bytes_kecil() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (32, 32), "white").save(buffer, "PNG")
    return buffer.getvalue()


def test_opsi_gambar_hanya_dikirim_bila_diisi(settings):
    seen = []

    def respond(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"data": [{"b64_json": base64.b64encode(png_bytes_kecil()).decode()}]})

    base = replace(settings, image_mode="openai_compatible", image_model="m")
    ImageClient(base, httpx.MockTransport(respond)).generate("x")
    ImageClient(replace(base, image_quality="low", image_response_format="b64_json"), httpx.MockTransport(respond)).generate("x")
    assert "quality" not in seen[0] and "response_format" not in seen[0]
    assert seen[1]["quality"] == "low" and seen[1]["response_format"] == "b64_json"


def test_gambar_ikut_terkirim_sebagai_data_url_pada_pesan_pengguna(settings):
    seen, first, second = [], png_bytes_kecil(), b"\x89PNG-kedua"

    def respond(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"nilai": 1}'}}]})

    llm = LLM(replace(settings, llm_mode="openai_compatible", llm_model="m"), httpx.MockTransport(respond))
    llm.json("s", "u", Hasil)
    llm.json("s", "u", Hasil, images=[])
    llm.json("s", "u", Hasil, images=[first, second])
    assert seen[0]["messages"][1]["content"] == "u" and seen[1]["messages"][1]["content"] == "u"
    parts = seen[2]["messages"][1]["content"]
    assert parts == [{"type": "text", "text": "u"},
                     {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(first).decode()}},
                     {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(second).decode()}}]
    assert seen[2]["messages"][0]["role"] == "system"


def test_isi_pesan_pengguna_hanya_berubah_bila_ada_gambar():
    assert user_content("halo", None) == "halo" and user_content("halo", []) == "halo"
    assert user_content("halo", [b"x"])[0] == {"type": "text", "text": "halo"}


def test_mode_mock_menolak_panggilan_dengan_gambar():
    with pytest.raises(ModelError):
        LLM(Settings()).json("s", "u", Hasil, images=[b"x"])


def test_url_gambar_pada_host_yang_sama_diunduh(settings):
    def respond(request):
        if request.method == "POST":
            return httpx.Response(200, json={"data": [{"url": "https://api.contoh.id/files/x.png"}]})
        assert str(request.url) == "https://api.contoh.id/files/x.png" and "authorization" not in request.headers
        return httpx.Response(200, content=png_bytes_kecil())

    config = replace(settings, image_mode="openai_compatible", image_model="m", image_base_url="https://api.contoh.id/v1",
                     image_api_key="rahasia")
    assert Image.open(io.BytesIO(ImageClient(config, httpx.MockTransport(respond)).generate("x"))).size == (32, 32)


@pytest.mark.parametrize("kwargs", [
    {"llm_temperature": 5}, {"llm_temperature": -1}, {"image_response_format": "xml"}, {"image_quality": "high quality!"},
    {"llm_base_url": "ftp://contoh"}, {"image_base_url": "api.openai.com/v1"},
])
def test_pengaturan_opsi_baru_tidak_valid(kwargs):
    with pytest.raises(ValueError):
        Settings(**kwargs)


def test_env_temperature_dan_pemangkasan(monkeypatch, tmp_path):
    monkeypatch.setattr("app.core.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.delenv("LLM_TEMPERATURE", raising=False)
    assert Settings.from_env().llm_temperature == 0.4
    monkeypatch.setenv("LLM_TEMPERATURE", "")
    assert Settings.from_env().llm_temperature is None
    monkeypatch.setenv("LLM_TEMPERATURE", "0.2")
    assert Settings.from_env().llm_temperature == 0.2
    monkeypatch.setenv("LLM_TEMPERATURE", "abc")
    with pytest.raises(ValueError):
        Settings.from_env()
    monkeypatch.setenv("LLM_TEMPERATURE", "0.4")
    monkeypatch.setenv("LLM_MODE", "openai_compatible ")
    monkeypatch.setenv("LLM_MODEL", "  model-uji\r")
    config = Settings.from_env()
    assert config.llm_mode == "openai_compatible" and config.llm_model == "model-uji"
