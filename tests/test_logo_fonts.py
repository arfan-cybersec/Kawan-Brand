"""Font logo pilihan AI: berkas berlisensi OFL tersedia, rancangan konsep memakai huruf berbeda yang terbaca, dan logo menggambarnya."""
import pytest
from pydantic import ValidationError

from app.agents.logo_designer import LogoDesignerAgent
from app.agents.logo_plan import LEGIBLE_MIN, assign_fonts, pick_font, smallest_text
from app.models import Adjustments
from app.render.fonts import FONT_DIR, LOGO_FONTS, load_font
from app.render.logo import png_bytes, svg_text
from app.render.mark import build_logo

PALETTE = {"primary": "#6B4423", "secondary": "#A0785A", "accent": "#D9A441", "dark": "#2B1A10", "light": "#FFFFFF"}
STYLES = ["minimalis", "playful", "premium", "tradisional"]
RECIPES = [
    {"komposisi": "horizontal", "lencana": "none", "huruf": "Bebas Neue", "kapital": "kapital"},
    {"komposisi": "stacked", "lencana": "circle", "huruf": "bebas"},
    {"komposisi": "kata", "lencana": "square", "huruf": "comic sans", "kapital": "upper"},
    {"komposisi": "emblem", "lencana": "ring", "huruf": "pacifico", "kapital": "upper"},
]


def design(**extra):
    return {"komposisi": "horizontal", "lencana": "none", "skema": "duo", "motif": "cup", **extra}


def texts(spec):
    return [item for item in spec["elements"] if item["t"] == "text"]


@pytest.mark.parametrize("key", list(LOGO_FONTS))
def test_font_logo_tersedia_dan_berlisensi_ofl(key):
    info = LOGO_FONTS[key]
    assert (FONT_DIR / info["berkas"]).is_file()
    assert "SIL Open Font License" in (FONT_DIR / info["berkas"].replace(".ttf", ".OFL.txt")).read_text(encoding="utf-8")
    assert load_font(key, False, 40).getname()[0] == info["nama"]


def test_logo_memakai_huruf_dan_kapital_rancangan():
    spec = build_logo("Kopi Senja", "cup", "premium", PALETTE, "stacked", "penuh", {}, None, design(huruf="bebas", kapital="upper"))
    assert [(item["family"], item["bold"], item["text"]) for item in texts(spec)] == [("bebas", False, "KOPI SENJA")]
    assert "'Bebas Neue',sans-serif" in svg_text(spec) and png_bytes(spec, 300).startswith(b"\x89PNG")
    # Tanpa pilihan huruf, logo tetap memakai font gaya seperti sebelumnya.
    plain = build_logo("Kopi Senja", "cup", "premium", PALETTE, "stacked", "penuh", {}, None, design())
    assert {item["family"] for item in texts(plain)} == {"serif"}


def test_font_revisi_mengalahkan_rancangan_dan_nama_tak_dikenal_diabaikan():
    revised = build_logo("Kopi Senja", "cup", "minimalis", PALETTE, "stacked", "penuh", {"font": "serif"}, None, design(huruf="bebas"))
    assert {item["family"] for item in texts(revised)} == {"serif"}
    unknown = build_logo("Kopi Senja", "cup", "minimalis", PALETTE, "stacked", "penuh", {}, None, design(huruf="comic"))
    assert {item["family"] for item in texts(unknown)} == {"sans"}


def test_pilihan_font_model_dikenali():
    assert pick_font("Bebas Neue") == pick_font("bebas") == "bebas"
    assert pick_font(" DM Serif Display ") == "dmserif" and pick_font("font Lobster saja") == "lobster"
    assert pick_font("comic sans") is None and pick_font(None) is None and pick_font("") is None


def test_huruf_tiap_konsep_berbeda_sah_dan_terbaca():
    result = assign_fonts(RECIPES, STYLES, "Kopi Senja")
    fonts = [item["huruf"] for item in result]
    assert len(set(fonts)) == 4 and all(key in LOGO_FONTS for key in fonts)
    assert fonts[0] == "bebas" and result[0]["kapital"] == "asis"
    assert fonts[1] != "bebas" and fonts[2] in LOGO_FONTS
    for item, style in zip(result, STYLES):
        assert smallest_text("Kopi Senja", style, item["komposisi"], item["lencana"], item["huruf"], item["kapital"]) >= LEGIBLE_MIN
        if LOGO_FONTS[item["huruf"]].get("skrip"):
            assert item["kapital"] == "asis"
    assert RECIPES[0]["huruf"] == "Bebas Neue"


def test_nama_panjang_tidak_memakai_tulisan_sambung():
    name = "Warung Makan Sederhana Bu Ani"
    recipes = [dict(item, huruf="lobster") for item in RECIPES]
    assert not any(LOGO_FONTS[item["huruf"]].get("skrip") for item in assign_fonts(recipes, STYLES, name))


def test_revisi_menerima_font_logo_dan_menolak_font_asing():
    assert Adjustments(font="bebas").font == "bebas" and Adjustments(font="serif").font == "serif"
    with pytest.raises(ValidationError):
        Adjustments(font="comic")


@pytest.mark.parametrize(("adjustment", "expected"), [({}, "Bebas Neue"), ({"font": "lobster"}, "Lobster"), ({"font": "serif"}, None)])
def test_tipografi_menyebut_font_pada_logo(adjustment, expected):
    concept = {"mode": "vektor", "palet": PALETTE, "penyesuaian": adjustment, "arah_id": "minimalis", "rancangan": {"huruf": "bebas"}}
    fonts = LogoDesignerAgent().final_colors({"profil": {"warna_dihindari": []}}, None, concept)["tipografi"]
    assert [item["peran"] for item in fonts[:2]] == ["Judul", "Isi teks"]
    assert (fonts[2]["nama"] if len(fonts) > 2 else None) == expected
