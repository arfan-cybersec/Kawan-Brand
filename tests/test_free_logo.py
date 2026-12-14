import pytest

from app.agents.logo_free import FreeLogoDraft
from app.render.fonts import text_width
from app.render.free import _text_element, build_free, build_free_icon, clean_composition, name_matches
from app.render.logo import mono, png_bytes, svg_text

PALETTE = {"primary": "#C2410C", "secondary": "#7C2D12", "accent": "#F59E0B", "dark": "#1F1410", "light": "#FFFFFF"}
BLOCK = {"jenis": "rect", "warna": "dark", "bagian": "latar", "x": 0, "y": 0, "w": 900, "h": 300, "rx": 40}
SYMBOL = {"jenis": "path", "warna": "primary", "d": "M100 100 C150 40 250 40 300 100 L300 200 L100 200 Z"}


def text(isi="Kopi Senja", **extra):
    return {"isi": isi, "font": "archivo", "warna": "light", "x": 450, "y": 190, "lebar": 700, "ukuran": 120, "rata": "tengah", **extra}


def test_komposisi_bebas_digambar_tanpa_templat_dan_aman_diekspor():
    composition = clean_composition({"bentuk": [BLOCK, SYMBOL], "teks": [text()]})
    spec = build_free(composition, PALETTE, "Kopi Senja")
    kinds = [element["t"] for element in spec["elements"]]
    assert kinds == ["rect", "poly", "text"]
    assert "<text" in svg_text(spec) and png_bytes(spec, 256).startswith(b"\x89PNG")
    xs = [value for element in spec["elements"] if element["t"] == "poly" for value, _ in element["pts"]]
    assert min(xs) >= 0 and max(xs) <= spec["w"]


def test_teks_terang_di_atas_blok_gelap_tetap_terbaca_pada_versi_hitam_putih():
    spec = build_free(clean_composition({"bentuk": [BLOCK], "teks": [text()]}), PALETTE, "Kopi Senja")
    block, words = spec["elements"]
    black = mono(spec, "#000000", "#FFFFFF")["elements"]
    assert (block["mono"], words["mono"]) == ("ink", "paper")
    assert black[0]["fill"] != black[1]["fill"]


def test_teks_dikecilkan_agar_muat_lebar_yang_direncanakan():
    element = _text_element({**text(lebar=200, ukuran=400), "jarak": 0.1}, "#000000", "archivo")
    width = text_width("Kopi Senja", "archivo", False, element["size"]) + element["spacing"] * 9
    assert element["size"] < 400 and width == pytest.approx(200, rel=0.01)


def test_ikon_hanya_memuat_bagian_simbol_atau_huruf_awal():
    composition = clean_composition({"bentuk": [BLOCK, SYMBOL], "teks": [text()]})
    icon = build_free_icon(composition, PALETTE, "Kopi Senja")
    assert [element["t"] for element in icon["elements"]] == ["poly"] and icon["w"] == icon["h"]
    wordmark = clean_composition({"bentuk": [], "teks": [text(warna="dark")]})
    assert [element["text"] for element in build_free_icon(wordmark, PALETTE, "Kopi Senja")["elements"]] == ["K"]


def test_nama_harus_dieja_tepat_dan_masukan_model_divalidasi():
    split = clean_composition({"bentuk": [], "teks": [text("KOPI"), text("senja", y=320)]})
    assert name_matches(split, "Kopi Senja")
    assert not name_matches(clean_composition({"bentuk": [], "teks": [text("Kopi Senja Enak")]}), "Kopi Senja")
    for bad in ({"bentuk": [], "teks": [text(font="comic-sans")]},
                {"bentuk": [{**SYMBOL, "warna": "#FF0000"}], "teks": [text()]},
                {"bentuk": [{**SYMBOL, "d": "M0 0 L10 10 <script>"}], "teks": [text()]},
                {"bentuk": [], "teks": [text(x=1e9)]},
                {"bentuk": [], "teks": []}):
        with pytest.raises(ValueError):
            clean_composition(bad)
    with pytest.raises(ValueError):
        FreeLogoDraft.model_validate({"bentuk": [SYMBOL], "teks": [text(font="tidak-ada")]})
