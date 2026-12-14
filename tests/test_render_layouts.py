"""Uji susunan, lencana, dan skema warna logo: setiap kombinasi harus valid, muat di kanvas, terbaca, dan tetap rapi satu warna."""
import io
import itertools
import math
import re
import xml.etree.ElementTree as ET

import pytest
from PIL import Image, ImageChops

from app.render.color import contrast_ratio
from app.render.fonts import LOGO_FONTS, text_width
from app.render.logo import _draw_tracked, fill_colors, mono, png_bytes, render_image, svg_text, texts
from app.render.mark import BADGES, LAYOUTS, SCHEMES, STYLES, TRACK_WIDE, WORD_LAYOUTS, build_logo
from app.render.palette import MIN_LOGO_CONTRAST
from tests.golden_logo import NAMES, PALETTES

NAME_SHORT = NAMES["pendek"]
NAME_FORTY = "Warung Kopi Senja Nusantara Raya Jaya Ok"
NAME_ONE_WORD = "Pneumonoultramicroscopicsilicovolcano"
NAMES_UNDER_TEST = (NAME_SHORT, NAME_FORTY, NAME_ONE_WORD)
MOTIFS_UNDER_TEST = ("cup", "monogram", "wave")
BADGE_CHOICES = ("none", *BADGES)
# Warna utama terpucat yang masih diizinkan pembentuk palet: kontras terhadap putih tepat di atas batas minimal.
PALE = {"primary": "#B88D0A", "secondary": "#B88D0A", "accent": "#F2D16B", "dark": "#2B2B2B", "light": "#FFFFFF"}
# Palet aturan (bukan palet pilihan model) dapat berwarna utama terang, mis. kuning: kontrasnya terhadap putih di bawah 3:1.
TERANG = {"primary": "#ECB613", "secondary": "#F2D16B", "accent": "#F2A516", "dark": "#2B2517", "light": "#FFFFFF"}
INK, PAPER = "#111111", "#FFFFFF"


def box(element):
    kind = element["t"]
    if kind == "circle":
        return element["cx"] - element["r"], element["cy"] - element["r"], element["cx"] + element["r"], element["cy"] + element["r"]
    if kind == "rect":
        return element["x"], element["y"], element["x"] + element["w"], element["y"] + element["h"]
    if kind == "poly":
        xs, ys = zip(*element["pts"])
        return min(xs), min(ys), max(xs), max(ys)
    width = text_width(element["text"], element["family"], element.get("bold", False), element["size"])
    width += element.get("spacing", 0) * max(len(element["text"]) - 1, 0)
    left = element["x"] if element.get("anchor") == "start" else element["x"] - width / 2
    return left, element["y"] - element["size"] * 0.8, left + width, element["y"] + element["size"] * 0.25


def inside(shape, x, y):
    """Titik (x, y) berada di dalam elemen bentuk (lingkaran, persegi membulat, atau poligon)."""
    kind = shape["t"]
    if kind == "circle":
        return math.hypot(x - shape["cx"], y - shape["cy"]) <= shape["r"] + 0.5
    if kind == "rect":
        left, top, right, bottom = box(shape)
        radius = min(shape.get("rx", 0), (right - left) / 2, (bottom - top) / 2)
        nearest_x, nearest_y = min(max(x, left + radius), right - radius), min(max(y, top + radius), bottom - radius)
        return left - 0.5 <= x <= right + 0.5 and top - 0.5 <= y <= bottom + 0.5 and math.hypot(x - nearest_x, y - nearest_y) <= radius + 0.5
    points, hit = shape["pts"], False
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def squeeze(text):
    return "".join(text.split()).upper()


def make(layout, badge, scheme, name=NAME_SHORT, motif="cup", variant="penuh", palette=None, style="minimalis", adjustments=None):
    design = {"komposisi": layout, "lencana": badge, "skema": scheme, "motif": motif}
    return build_logo(name, motif, style, palette or PALETTES["oranye"], "stacked", variant, adjustments, None, design)


def ground(spec, index):
    """Warna di balik elemen teks: bentuk terakhir sebelumnya yang memuat titik tengah teks, atau kertas putih."""
    text = spec["elements"][index]
    left, top, right, bottom = box(text)
    x, y = (left + right) / 2, text["y"] - text["size"] * 0.3
    for element in reversed(spec["elements"][:index]):
        if element["t"] != "text" and inside(element, x, y):
            return element["fill"]
    return PAPER


# ---------- setiap kombinasi ----------
@pytest.mark.parametrize("layout", LAYOUTS)
def test_semua_lencana_dan_skema_menghasilkan_logo_valid(layout):
    for badge, scheme, name, motif, variant in itertools.product(BADGE_CHOICES, SCHEMES, NAMES_UNDER_TEST, MOTIFS_UNDER_TEST, ("penuh", "ikon")):
        spec = make(layout, badge, scheme, name, motif, variant)
        label = (layout, badge, scheme, name, motif, variant)
        root = ET.fromstring(svg_text(spec))
        assert root.tag.endswith("svg") and "<script" not in svg_text(spec).lower(), label
        assert spec["varian"] == variant and spec["nama"] == name and spec["elements"], label
        for element in spec["elements"]:
            left, top, right, bottom = box(element)
            assert all(math.isfinite(value) for value in (left, top, right, bottom)), label
            assert left >= -1.5 and top >= -1.5 and right <= spec["w"] + 1.5 and bottom <= spec["h"] + 1.5, (label, element)
            assert re.fullmatch(r"#[0-9A-Fa-f]{6}", element["fill"]) and element.get("mono") in {"ink", "paper"}, (label, element)
        shown = texts(spec)
        initial = name[0].upper()
        if variant == "ikon":
            assert shown in ([], [initial]), label
        else:
            words = shown[1:] if motif == "monogram" and shown and shown[0] == initial else shown
            assert squeeze("".join(words)) == squeeze(name), (label, shown)
        flat = mono(spec, INK, PAPER)
        assert set(fill_colors(flat)) <= {INK, PAPER}, label


@pytest.mark.parametrize("palette", ["oranye", "biru", "pucat", "terang"])
@pytest.mark.parametrize("layout", LAYOUTS)
def test_teks_logo_terbaca_di_atas_latarnya_pada_semua_skema(layout, palette):
    colors = {**PALETTES, "pucat": PALE, "terang": TERANG}[palette]
    # Palet terang hanya menguji teks nama: huruf awal monogram tanpa lencana berwarna utama, yang pada palet aturan dapat terlalu terang.
    motif = "cup" if palette == "terang" else "monogram"
    assert contrast_ratio(PALE["primary"], PAPER) >= MIN_LOGO_CONTRAST
    for badge, scheme, style in itertools.product(BADGE_CHOICES, SCHEMES, STYLES):
        spec = make(layout, badge, scheme, NAME_SHORT, motif, "penuh", colors, style)
        for index, element in enumerate(spec["elements"]):
            if element["t"] == "text":
                ratio = contrast_ratio(element["fill"], ground(spec, index))
                assert ratio >= 3.0, (layout, badge, scheme, style, element["text"], round(ratio, 2))


@pytest.mark.parametrize("badge", BADGES)
def test_teks_segel_berada_di_dalam_lencana_besar(badge):
    for scheme, name in itertools.product(SCHEMES, NAMES_UNDER_TEST):
        spec = make("emblem", badge, scheme, name)
        outer = spec["elements"][0]
        for element in spec["elements"]:
            if element["t"] == "text":
                left, top, right, bottom = box(element)
                corners = ((left, top), (right, top), (left, bottom), (right, bottom))
                assert all(inside(outer, x, y) for x, y in corners), (badge, scheme, name, element["text"])


def test_susunan_tanpa_lencana_tetap_menggambar_simbol_dan_nama():
    for layout in LAYOUTS:
        plain = make(layout, "none", "duo")
        assert texts(plain) and len(plain["elements"]) >= 2, layout


def test_logo_lama_tanpa_rancangan_sama_dengan_rancangan_kosong():
    args = (NAME_SHORT, "cup", "playful", PALETTES["oranye"], "horizontal", "penuh", {"simplify": 1})
    assert build_logo(*args) == build_logo(*args, None, {}) == build_logo(*args, None, None)


# ---------- PNG dan SVG ----------
@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("variant", ["penuh", "ikon"])
def test_png_setiap_susunan_dan_skema_dapat_dirender(layout, variant):
    for scheme in SCHEMES:
        spec = make(layout, "hex" if layout != "plakat" else "none", scheme, NAME_FORTY, "wave", variant)
        image = Image.open(io.BytesIO(png_bytes(spec, 320)))
        assert image.size == (320, round(320 * spec["h"] / spec["w"])), (layout, scheme)
        assert len(image.convert("RGBA").getcolors(1 << 20)) > 2, (layout, scheme)


def test_nama_dengan_karakter_khusus_di_escape_pada_svg():
    for layout in LAYOUTS:
        spec = make(layout, "circle", "primary", NAMES["escape"])
        svg = svg_text(spec)
        root = ET.fromstring(svg)
        assert "&amp;" in svg and "<x>" not in svg and "&lt;x&gt;" in svg and root.attrib["aria-label"] == NAMES["escape"]


# ---------- penyesuaian klien ----------
def test_penyesuaian_susunan_dan_lencana_menimpa_rancangan():
    base = make("stacked", "circle", "primary")
    assert make("stacked", "circle", "primary", adjustments={"layout": "horizontal"}) == make("horizontal", "circle", "primary")
    assert make("stacked", "circle", "primary", adjustments={"layout": "kata"}) == make("kata", "circle", "primary")
    assert make("stacked", "circle", "primary", adjustments={"badge": "none"}) == make("stacked", "none", "primary")
    assert make("stacked", "none", "primary", adjustments={"badge": "shield"}) == make("stacked", "shield", "primary")
    assert make("stacked", "circle", "primary", adjustments={"badge": "circle", "layout": "stacked"}) == base


def test_susunan_atau_lencana_tidak_dikenal_jatuh_ke_nilai_aman():
    assert make("stacked", "circle", "primary", adjustments={"layout": "melayang"}) == make("stacked", "circle", "primary")
    spec = make("stacked", "circle", "primary", adjustments={"badge": "naga"})
    assert spec["elements"] and spec["w"] == 900


def test_keempat_susunan_berbeda_menghasilkan_gambar_berbeda():
    specs = [make(layout, "circle", "primary") for layout in LAYOUTS]
    assert len({(spec["w"], spec["h"], len(spec["elements"])) for spec in specs}) >= 4
    assert len({str(spec["elements"]) for spec in specs}) == len(LAYOUTS)


# ---------- nama panjang ----------
LONG_NAMES = ("Roti Hangat Kita Bersama", "Warung Tenun Rasa Nusantara", "Sobek & Senyum Dapur Ibu Sari")
LONGEST = "Warung Kopi Senja Nusantara Raya Jaya Ok"


def smallest(spec):
    return min(element["size"] * 160 / spec["w"] for element in spec["elements"] if element["t"] == "text")


@pytest.mark.parametrize("layout,names", [
    ("stacked", LONG_NAMES), ("horizontal", LONG_NAMES), ("plakat", (LONGEST,)), ("kata", (LONGEST,))])
def test_nama_panjang_dipecah_dua_baris_sama_besar(layout, names):
    # Dua baris hanya dipakai bila itu membuat huruf jauh lebih besar; label dan nama besar punya ruang lebih lebar, jadi baru memecah
    # pada nama yang lebih panjang.
    for name in names:
        spec = make(layout, "circle", "primary", name)
        lines = texts(spec)
        assert len(lines) == 2 and squeeze("".join(lines)) == squeeze(name) and all(len(line) >= 3 for line in lines), (layout, name, lines)
        assert len({element["size"] for element in spec["elements"] if element["t"] == "text"}) == 1


@pytest.mark.parametrize("layout", ["stacked", "horizontal"])
def test_dua_baris_membuat_huruf_nama_panjang_jauh_lebih_besar_daripada_satu_baris(layout):
    for name in LONG_NAMES:
        legacy = build_logo(name, "cup", "minimalis", PALETTES["oranye"], layout)
        assert texts(legacy) == [name] and smallest(make(layout, "circle", "primary", name)) > 1.5 * smallest(legacy), (layout, name)


@pytest.mark.parametrize("layout", [layout for layout in LAYOUTS if layout not in WORD_LAYOUTS])
def test_nama_pendek_tetap_satu_baris_dan_nama_satu_kata_tidak_dipecah(layout):
    for name in ("Kopi Senja", "Kopi", "Pneumonoultramicroscopicsilicovolcano"):
        assert texts(make(layout, "circle", "primary", name)) == [name], (layout, name)


@pytest.mark.parametrize("layout", ["stacked", "horizontal", "plakat", "kata"])
def test_nama_sampai_30_karakter_lolos_batas_keterbacaan_pemeriksaan_logo(layout):
    # Pemeriksaan logo menolak huruf di bawah 7 px pada lebar 160 px; tidak boleh terjadi pada nama wajar di susunan mana pun.
    for name, style, badge in itertools.product(LONG_NAMES, STYLES, ("none", "circle", "octagon")):
        spec = make(layout, badge, "primary" if badge != "none" else "duo", name, "cup", "penuh", None, style)
        assert smallest(spec) >= 7, (layout, name, style, badge, round(smallest(spec), 1))
        for element in spec["elements"]:
            left, top, right, bottom = box(element)
            assert left >= -1.5 and top >= -1.5 and right <= spec["w"] + 1.5 and bottom <= spec["h"] + 1.5, (layout, name, style, element)


def test_logo_lama_tanpa_rancangan_tidak_memecah_nama_panjang():
    for layout in ("stacked", "horizontal"):
        assert texts(build_logo("Warung Tenun Rasa Nusantara", "cup", "minimalis", PALETTES["oranye"], layout)) == ["Warung Tenun Rasa Nusantara"]


# ---------- titik hias lencana segi delapan ----------
def octagon(layout, variant, scale):
    return make(layout, "octagon", "primary", "Kopi Senja", "cup", variant, None, "tradisional", {"mark_scale": scale})


@pytest.mark.parametrize("layout,variant", [("stacked", "ikon"), ("horizontal", "penuh"), ("stacked", "penuh")])
def test_titik_hias_segi_delapan_tidak_pernah_terpotong_kanvas(layout, variant):
    for scale in (0.7, 1.0, 1.05, 1.1, 1.2, 1.25):
        spec = octagon(layout, variant, scale)
        for element in spec["elements"]:
            left, top, right, bottom = box(element)
            assert left >= -0.01 and top >= -0.01 and right <= spec["w"] + 0.01 and bottom <= spec["h"] + 0.01, (layout, variant, scale, element)


@pytest.mark.parametrize("layout,variant,dropped", [("stacked", "ikon", 4), ("horizontal", "penuh", 4), ("stacked", "penuh", 0)])
def test_empat_titik_hias_dibuang_hanya_bila_tidak_muat(layout, variant, dropped):
    normal, biggest = octagon(layout, variant, 1.0), octagon(layout, variant, 1.25)
    assert len(normal["elements"]) - len(biggest["elements"]) == dropped


# ---------- hiasan di luar lencana ----------
@pytest.mark.parametrize("palette", ["oranye", "biru"])
@pytest.mark.parametrize("badge", ["circle", "octagon"])
def test_hiasan_di_luar_lencana_tampak_di_atas_kertas_putih(badge, palette):
    # Gelembung lencana bulat dan titik segi delapan berada di atas latar halaman. Warna terang membuatnya hilang pada logo
    # berwarna, tetapi muncul sebagai titik lepas pada versi putih di atas warna merek (foto profil).
    for layout, scheme, variant in itertools.product(("stacked", "horizontal"), SCHEMES, ("penuh", "ikon")):
        spec = make(layout, badge, scheme, variant=variant, palette=PALETTES[palette])
        outline = spec["elements"][0]
        for element in spec["elements"][1:]:
            if element["t"] == "circle" and not inside(outline, element["cx"], element["cy"]):
                assert contrast_ratio(element["fill"], PAPER) >= 2, (layout, scheme, variant, element)


def test_ikon_label_memanjang_skema_aksen_bergelembung_warna_gelap():
    palette = PALETTES["oranye"]
    spec = make("plakat", "none", "accent", variant="ikon", palette=palette)
    holder, bubble = spec["elements"][0], spec["elements"][1]
    assert holder["t"] == bubble["t"] == "circle" and bubble["r"] < holder["r"] / 4
    assert not inside(holder, bubble["cx"], bubble["cy"]) and bubble["fill"] == palette["dark"]


# ---------- susunan yang membagi nama menurut kata ----------
@pytest.mark.parametrize("layout", WORD_LAYOUTS)
def test_susunan_pembagi_kata_memecah_nama_dan_mundur_ke_bersusun_untuk_satu_kata(layout):
    for name in ("Kopi Senja", "Warung Tenun Rasa", NAME_FORTY):
        shown = texts(make(layout, "circle", "primary", name))
        assert len(shown) == 2 and squeeze("".join(shown)) == squeeze(name), (layout, name, shown)
    assert make(layout, "circle", "primary", "Kopi") == make("stacked", "circle", "primary", "Kopi")


def test_apit_menaruh_simbol_di_antara_kedua_bagian_nama():
    spec = make("apit", "circle", "primary", "Kopi Senja")
    badge = spec["elements"][0]
    first, second = [element for element in spec["elements"] if element["t"] == "text"]
    assert (first["text"], second["text"]) == ("Kopi", "Senja") and badge["t"] == "circle"
    first_end = first["x"] + text_width(first["text"], first["family"], first.get("bold", False), first["size"])
    assert first_end < badge["cx"] - badge["r"] and badge["cx"] + badge["r"] < second["x"]


def test_tingkat_menaruh_kata_pertama_kecil_di_atas_dan_sisanya_besar():
    spec = make("tingkat", "none", "duo", "Kopi Senja Raya")
    small, big = [element for element in spec["elements"] if element["t"] == "text"]
    assert (small["text"], big["text"]) == ("Kopi", "Senja Raya")
    assert small["size"] < big["size"] and small["y"] < big["y"] and small["x"] == big["x"]


def test_ribbon_menaruh_lencana_di_atas_pita_yang_memuat_nama():
    spec = make("ribbon", "circle", "primary", "Kopi Senja")
    name = next(element for element in spec["elements"] if element["t"] == "text")
    band = [element for element in spec["elements"] if element["t"] == "poly" and len(element["pts"]) == 6][-1]
    badge = next(element for element in spec["elements"] if element["t"] == "circle")
    top = min(y for _, y in band["pts"])
    # Lencana menumpang di atas pita, dan nama berada di dalam pita.
    assert badge["cy"] < top < badge["cy"] + badge["r"] and inside(band, name["x"], name["y"] - name["size"] * 0.3)


def test_blok_menaruh_kotak_nama_di_kanan_kotak_ikon_dengan_tinggi_sama():
    spec = make("blok", "none", "primary", "Kopi Senja")
    rects = [element for element in spec["elements"] if element["t"] == "rect"]
    icon, name_tile = rects[0], max(rects, key=lambda element: element["w"])
    assert name_tile["x"] >= icon["x"] + icon["w"] and name_tile["h"] == pytest.approx(icon["h"]) and name_tile["y"] == pytest.approx(icon["y"])


def test_kartu_menaruh_cincin_lencana_tepat_di_tepi_atas_bingkai():
    spec = make("kartu", "circle", "primary", "Kopi Senja")
    frame = spec["elements"][0]
    ring = next(element for element in spec["elements"] if element["t"] == "circle")
    assert frame["t"] == "rect" and ring["cy"] == pytest.approx(frame["y"]) and ring["fill"] == "#FFFFFF" and ring["mono"] == "paper"


def test_ikon_susunan_berwadah_memakai_wadahnya_sendiri_bila_tanpa_lencana():
    kotak = make("blok", "none", "primary", variant="ikon")
    assert kotak["elements"][0]["t"] == "rect" and make("kartu", "none", "primary", variant="ikon")["elements"][0]["t"] == "circle"
    assert make("ribbon", "none", "primary", variant="ikon") == make("stacked", "none", "duo", variant="ikon")


# ---------- bentuk lencana baru ----------
@pytest.mark.parametrize("badge", BADGES)
def test_simbol_pustaka_tetap_di_dalam_semua_bentuk_lencana(badge):
    for motif in ("cup", "house", "wave", "mountain", "hex", "book", "spark", "leaf", "drop", "bowl"):
        spec = make("stacked", badge, "primary", motif=motif, adjustments={"simplify": 1})
        outline = spec["elements"][0]
        for element in spec["elements"][1:]:
            if element["t"] == "text":
                continue
            points = (element["pts"] if element["t"] == "poly" else
                      [(element["x"] + dx * element["w"], element["y"] + dy * element["h"]) for dx in (0, 1) for dy in (0, 1)] if element["t"] == "rect" else
                      [(element["cx"] + dx * element["r"], element["cy"] + dy * element["r"]) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))])
            assert all(inside(outline, x, y) for x, y in points), (badge, motif, element)


# ---------- jarak huruf ----------
def spaced(name, case, font="archivo", jarak="lebar"):
    design = {"komposisi": "stacked", "lencana": "none", "skema": "duo", "motif": "cup", "huruf": font, "kapital": case, "jarak": jarak}
    spec = build_logo(name, "cup", "minimalis", PALETTES["oranye"], "stacked", "penuh", {}, None, design)
    return next(element for element in spec["elements"] if element["t"] == "text")


def test_jarak_huruf_lebar_hanya_pada_nama_berhuruf_kapital_dan_rancangan_khusus():
    upper = spaced("Kopi Senja", "upper")
    assert upper["text"] == "KOPI SENJA" and upper["spacing"] == pytest.approx(TRACK_WIDE * upper["size"], abs=0.02)
    assert "spacing" not in spaced("Kopi Senja", "asis") and "spacing" not in spaced("Kopi Senja", "lower")
    assert "spacing" not in spaced("Kopi Senja", "upper", jarak="normal")
    # Font yang bentuk hurufnya sudah kapital tetap direnggangkan walau nama ditulis campuran.
    assert spaced("Kopi Senja", "asis", font="bebas")["spacing"] > 0
    legacy = build_logo("Kopi Senja", "cup", "premium", PALETTES["oranye"], "stacked", "penuh", {})
    assert all("spacing" not in element for element in legacy["elements"])


def test_jarak_huruf_memperkecil_ukuran_agar_nama_tetap_muat():
    wide, plain = spaced("Warung Tenun Rasa", "upper"), spaced("Warung Tenun Rasa", "upper", jarak="normal")
    assert wide["size"] < plain["size"]
    assert text_width(wide["text"], wide["family"], False, wide["size"]) + wide["spacing"] * (len(wide["text"]) - 1) <= 780 + 0.5


def test_jarak_huruf_ditulis_pada_svg_dan_logo_lama_tidak_berubah():
    design = {"komposisi": "stacked", "lencana": "none", "skema": "duo", "motif": "cup", "huruf": "bebas", "kapital": "upper"}
    plain = build_logo("Kopi Senja", "cup", "minimalis", PALETTES["oranye"], "stacked", "penuh", {}, None, design)
    wide = build_logo("Kopi Senja", "cup", "minimalis", PALETTES["oranye"], "stacked", "penuh", {}, None, {**design, "jarak": "lebar"})
    assert "letter-spacing" not in svg_text(plain) and re.search(r'letter-spacing="[0-9.]+"', svg_text(wide))
    ET.fromstring(svg_text(wide))


def ink_box(spec, width=1000):
    return ImageChops.invert(Image.open(io.BytesIO(png_bytes(spec, width, "#FFFFFF"))).convert("L")).getbbox()


def line(anchor, spacing):
    element = {"t": "text", "x": 500 if anchor == "middle" else 60, "y": 200, "text": "KOPI SENJA", "size": 90, "family": "archivo",
               "bold": False, "anchor": anchor, "fill": "#000000", "mono": "ink"}
    return {"w": 1000, "h": 300, "nama": "KOPI SENJA", "varian": "penuh", "elements": [{**element, "spacing": spacing} if spacing else element]}


def test_png_berjarak_huruf_memanjang_sebesar_jarak_dan_tetap_di_tengah():
    plain, wide = ink_box(line("middle", 0)), ink_box(line("middle", 30))
    gaps = 30 * (len("KOPI SENJA") - 1)
    assert gaps * 0.9 <= (wide[2] - wide[0]) - (plain[2] - plain[0]) <= gaps * 1.1
    assert abs((wide[0] + wide[2]) / 2 - 500) <= 8


def test_png_berjarak_huruf_bertumpu_awal_dimulai_di_titik_awal():
    plain, wide = ink_box(line("start", 0)), ink_box(line("start", 30))
    assert abs(wide[0] - plain[0]) <= 4 and wide[2] > plain[2] + 200 and wide[2] < 1000


class FontKerning:
    """Font tiruan: tiap huruf selebar 10 dan pasangan AV merapat 5, seperti kerning pada font nyata."""

    def getlength(self, text):
        return 10 * len(text) - 5 * text.count("AV")


class Pencil:
    def __init__(self):
        self.calls = []

    def text(self, xy, char, **kwargs):
        self.calls.append((xy[0], char))


def test_png_berjarak_huruf_menghitung_kerning_dengan_huruf_sebelumnya():
    pencil = Pencil()
    _draw_tracked(pencil, {"text": "AV", "x": 0, "y": 50, "spacing": 3, "anchor": "start"}, FontKerning(), 1.0, (0, 0, 0, 255))
    # V berada setelah A (10) dikurangi kerning (5) ditambah jarak (3), bukan 10 + 3.
    assert pencil.calls == [(0, "A"), (8, "V")]


# ---------- temuan tinjauan: tinta tidak menimpa, simbol tidak tertutup, kontras dan warna terjaga ----------
def ink_of(spec, index):
    only = {**spec, "elements": [spec["elements"][index]]}
    return ImageChops.invert(render_image(only, spec["w"], PAPER).convert("L")).getbbox()


@pytest.mark.parametrize("font", list(LOGO_FONTS))
def test_dua_tingkat_tidak_menimpa_baris_pada_font_hias_dan_tulisan_sambung(font):
    for name in ("Kopi Senja", "Gerai Pagi Jaya", "Qiqi Jajan"):
        design = {"komposisi": "tingkat", "lencana": "none", "skema": "duo", "motif": "cup", "huruf": font, "kapital": "asis"}
        spec = build_logo(name, "cup", "minimalis", PALETTES["oranye"], "stacked", "penuh", {}, None, design)
        first, second = [ink_of(spec, index) for index, element in enumerate(spec["elements"]) if element["t"] == "text"]
        assert first[3] <= second[1], (font, name, first, second)


@pytest.mark.parametrize("badge", ["none", "circle", "octagon"])
def test_penyederhanaan_tidak_membuat_pita_menutupi_simbol(badge):
    spec = make("ribbon", badge, "dark", motif="drop", adjustments={"simplify": 2})
    bands = [element for element in spec["elements"] if element["t"] == "poly" and len(element["pts"]) == 6]
    top = min(y for _, y in bands[-1]["pts"])
    symbol = [element for element in spec["elements"] if element["t"] != "text" and element not in bands]
    assert symbol and max(box(element)[3] for element in symbol) <= top + 0.5


def test_penyederhanaan_mempertahankan_kotak_ikon_susunan_blok():
    spec = make("blok", "none", "primary", adjustments={"simplify": 2})
    assert sum(element["t"] == "rect" for element in spec["elements"]) >= 2
    assert spec == make("blok", "none", "primary", adjustments={"simplify": 1})


def test_ikon_susunan_berwadah_mengabaikan_lencana_dari_revisi():
    icon = make("blok", "none", "primary", variant="ikon", adjustments={"badge": "hex"})
    assert icon["elements"][0]["t"] == "rect" and icon == make("blok", "none", "primary", variant="ikon")


def test_cincin_kartu_memakai_warna_terang_palet_bukan_putih_tetap():
    tinted = {**PALETTES["oranye"], "light": "#EADAD7"}
    spec = make("kartu", "circle", "primary", palette=tinted)
    ring = next(element for element in spec["elements"] if element["t"] == "circle")
    assert ring["fill"] == "#EADAD7" and ring["mono"] == "paper" and "#FFFFFF" not in fill_colors(spec)


def test_huruf_awal_bertanda_pada_font_tinggi_tetap_di_dalam_kanvas_ikon():
    design = {"komposisi": "stacked", "lencana": "none", "skema": "duo", "motif": "monogram", "huruf": "anton", "kapital": "asis"}
    spec = build_logo("Étoile Café", "monogram", "minimalis", PALETTES["oranye"], "stacked", "ikon", {"simplify": 2, "mark_scale": 1.25}, None, design)
    left, top, right, bottom = ink_of(spec, 0)
    assert top > 0 and left > 0 and bottom < spec["h"] and right < spec["w"]
