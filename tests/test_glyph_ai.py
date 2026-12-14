"""Uji simbol logo rancangan model bahasa: parser path, validasi, normalisasi, dan penggambaran lewat renderer logo."""
import io
import math

import pytest
from PIL import Image

from app.render.glyph_ai import CURVE_STEPS, FIT, MAX_PATH_CHARS, MAX_SHAPES, clean_glyph, concept_shapes, parse_path, shapes_from_model
from app.render.logo import mono, png_bytes, svg_text
from app.render.mark import STYLES, build_logo
from tests.helpers import GLYPH

PALETTE = {"primary": "#1F6FB2", "secondary": "#7FB7D9", "accent": "#F2A541", "dark": "#0F2233", "light": "#FFFFFF"}


def circle(**values):
    return {"jenis": "circle", "peran": "main", "cx": 0, "cy": 0, "r": 50, **values}


def extent(shapes):
    xs, ys = [], []
    for shape in shapes:
        if shape["k"] == "poly":
            xs += [x for x, _ in shape["d"]]
            ys += [y for _, y in shape["d"]]
        elif shape["k"] == "circle":
            x, y, r = shape["d"]
            xs += [x - r, x + r]
            ys += [y - r, y + r]
        else:
            x, y, w, h, _ = shape["d"]
            xs += [x, x + w]
            ys += [y, y + h]
    return min(xs), min(ys), max(xs), max(ys)


# ---------- parser path ----------
def test_garis_absolut_dan_relatif_menghasilkan_titik_sama():
    expected = [[(10, 10), (50, 10), (50, 40), (10, 40)]]
    assert parse_path("M10 10 L50 10 V40 H10 Z") == expected
    assert parse_path("m10 10 l40 0 v30 h-40 z") == expected
    assert parse_path("M10,10 L50,10 V40 H10 Z") == expected


def test_koordinat_setelah_m_menjadi_garis_dan_subpath_dipisah():
    assert parse_path("M0 0 10 0 10 10 Z") == [[(0, 0), (10, 0), (10, 10)]]
    assert parse_path("M0 0 L5 0 L5 5 Z M20 20 L30 20 L30 30 Z") == [[(0, 0), (5, 0), (5, 5)], [(20, 20), (30, 20), (30, 30)]]


def test_kurva_diratakan_dan_berakhir_di_titik_akhir():
    cubic = parse_path("M0 0 C0 50 100 50 100 0 Z")[0]
    assert len(cubic) == 1 + CURVE_STEPS and cubic[-1] == pytest.approx((100, 0)) and max(y for _, y in cubic) == pytest.approx(37.5)
    quad = parse_path("M0 0 Q50 100 100 0 Z")[0]
    assert len(quad) == 1 + CURVE_STEPS and quad[-1] == pytest.approx((100, 0)) and max(y for _, y in quad) == pytest.approx(50)


def test_kurva_mulus_s_dan_t_memantulkan_titik_kontrol():
    smooth = parse_path("M0 0 C0 40 40 40 40 0 S80 -40 80 0 Z")[0]
    assert smooth[1 + CURVE_STEPS + CURVE_STEPS // 2 - 1] == pytest.approx((60, -30))
    quad = parse_path("M0 0 Q20 40 40 0 T80 0 Z")[0]
    assert quad[1 + CURVE_STEPS + CURVE_STEPS // 2 - 1] == pytest.approx((60, -20))


def test_busur_membentuk_lingkaran_penuh():
    points = parse_path("M-50 0 A50 50 0 1 1 50 0 A50 50 0 1 1 -50 0 Z")[0]
    assert all(math.hypot(x, y) == pytest.approx(50, abs=1e-6) for x, y in points)
    assert min(y for _, y in points) < -49 and max(y for _, y in points) > 49
    relative = parse_path("m-50 0 a50 50 0 1 1 100 0 a50 50 0 1 1 -100 0 z")[0]
    assert relative == pytest.approx(points)


def test_busur_dengan_radius_terlalu_kecil_diperbesar_dan_nol_menjadi_garis():
    points = parse_path("M-50 0 A10 10 0 0 1 50 0 Z")[0]
    assert all(math.hypot(x, y) == pytest.approx(50, abs=1e-6) for x, y in points)
    assert parse_path("M0 0 A0 5 0 0 1 20 0 L20 20 Z")[0][:2] == [(0, 0), (20, 0)]


@pytest.mark.parametrize("path", [
    "", "   ", None, 123, ["M0 0"], "M0 0 L10 10 <script>alert(1)</script>", "M0 0 L10 10 Z\" onload=\"x", "M0 0 Le5 5",
    "M0 0 " + "L1 1 " * MAX_PATH_CHARS, "L10 10 L20 20 Z", "M0 0 L10", "M0 0 L10 10 20", "M0 0 Z 5 5", "M0 0 A5 5 0 1 1",
    "M0 0 L1e999 5", "M nan 5", "M0 0 C1 1 2 2",
])
def test_path_tidak_valid_ditolak(path):
    with pytest.raises(ValueError):
        parse_path(path)


# ---------- validasi dan pembersihan ----------
def test_clean_glyph_menyaring_kunci_dan_menormalkan_angka():
    raw = [{"jenis": "path", "peran": "main", "d": "M0 -90 L80 60 L-80 60 Z", "onclick": "alert(1)", "fill": "red", "href": "x"},
           {"jenis": "circle", "cx": "10", "cy": 5, "r": 12.5, "style": "x"},
           {"jenis": "ellipse", "peran": "sub", "detail": 1, "cx": 0, "cy": 0, "rx": 10, "ry": 5},
           {"jenis": "rect", "peran": "cut", "x": -10, "y": -10, "w": 20, "h": 20}]
    assert clean_glyph(raw) == [
        {"jenis": "path", "peran": "main", "detail": False, "d": "M0 -90 L80 60 L-80 60 Z"},
        {"jenis": "circle", "peran": "main", "detail": False, "cx": 10.0, "cy": 5.0, "r": 12.5},
        {"jenis": "ellipse", "peran": "sub", "detail": True, "cx": 0.0, "cy": 0.0, "rx": 10.0, "ry": 5.0},
        {"jenis": "rect", "peran": "cut", "detail": False, "x": -10.0, "y": -10.0, "w": 20.0, "h": 20.0},
    ]
    assert clean_glyph(GLYPH["bentuk"]) == clean_glyph(clean_glyph(GLYPH["bentuk"]))


@pytest.mark.parametrize("raw", [
    None, [], {}, "bentuk", ["bukan objek"], [{"jenis": "image", "href": "x"}], [circle(peran="latar")], [{"jenis": "circle", "cx": 0, "cy": 0}],
    [circle(r=-5)], [circle(r=0)], [circle(cx="abc")], [circle(cx=float("nan"))], [circle(cy=float("inf"))], [circle(r=None)],
    [circle(peran="sub")], [circle(detail=True)], [{"jenis": "path", "peran": "main", "d": "M0 0 L1 1"}],
    [{"jenis": "path", "peran": "main", "d": "M0 0 L10 0 L0 10 Z <x>"}], [{"jenis": "path", "peran": "main"}],
    [{"jenis": "ellipse", "peran": "main", "cx": 0, "cy": 0, "rx": 0, "ry": 5}], [{"jenis": "rect", "peran": "main", "x": 0, "y": 0, "w": 0, "h": 5}],
    [circle(r=1)],
])
def test_simbol_tidak_valid_ditolak(raw):
    with pytest.raises(ValueError):
        clean_glyph(raw)


def test_jumlah_bentuk_dan_titik_dibatasi():
    assert len(clean_glyph([circle(cx=i) for i in range(MAX_SHAPES + 8)])) == MAX_SHAPES
    curvy = {"jenis": "path", "peran": "main", "d": "M-50 -50 " + "C50 -50 50 50 -50 50 " * 20 + "Z"}
    with pytest.raises(ValueError, match="terlalu rumit"):
        clean_glyph([curvy] * MAX_SHAPES)
    assert shapes_from_model([curvy] * 2)


# ---------- normalisasi ----------
def test_simbol_kecil_dan_tidak_terpusat_diperbesar_dan_dipusatkan():
    shapes = shapes_from_model([{"jenis": "path", "peran": "main", "d": "M30 30 L90 30 L60 90 Z"}])
    left, top, right, bottom = extent(shapes)
    assert (left + right) / 2 == pytest.approx(0) and (top + bottom) / 2 == pytest.approx(0)
    assert right - left == pytest.approx(1.5) and bottom - top == pytest.approx(1.5)


def test_simbol_besar_dan_di_luar_kanvas_dipangkas_lalu_disesuaikan():
    for source in ("M-100 -100 L100 -100 L100 100 L-100 100 Z", "M-5000 -5000 L5000 -5000 L5000 5000 L-5000 5000 Z"):
        left, top, right, bottom = extent(shapes_from_model([{"jenis": "path", "peran": "main", "d": source}]))
        assert (left, top, right, bottom) == pytest.approx((-FIT, -FIT, FIT, FIT))


def test_elips_berotasi_dan_persegi_membulat():
    tall = shapes_from_model([{"jenis": "ellipse", "peran": "main", "cx": 0, "cy": 0, "rx": 80, "ry": 40, "rotasi": 90}])
    left, top, right, bottom = extent(tall)
    assert len(tall[0]["d"]) == 40 and (bottom - top) == pytest.approx(2 * (right - left), rel=0.02)
    rect = shapes_from_model([{"jenis": "rect", "peran": "main", "x": -50, "y": -25, "w": 100, "h": 50, "rx": 10}])[0]
    assert rect["k"] == "rect" and rect["d"] == pytest.approx((-0.96, -0.48, 1.92, 0.96, 0.192))


def test_peran_detail_dan_urutan_gambar_dipertahankan():
    shapes = shapes_from_model(GLYPH["bentuk"])
    assert [(shape["k"], shape["r"], shape["detail"]) for shape in shapes] == [("poly", "main", False), ("circle", "cut", True)]


def test_concept_shapes():
    assert concept_shapes({}) is None and concept_shapes({"glyph": None}) is None
    assert [shape["k"] for shape in concept_shapes({"glyph": GLYPH["bentuk"]})] == ["poly", "circle"]


# ---------- penggambaran ----------
@pytest.mark.parametrize("style", STYLES)
def test_simbol_ai_digambar_pada_semua_gaya_dan_perlakuan(style):
    shapes = shapes_from_model(GLYPH["bentuk"])
    spec = build_logo("Laut Biru", "bowl", style, PALETTE, glyph_shapes=shapes)
    assert spec["elements"] != build_logo("Laut Biru", "bowl", style, PALETTE)["elements"]
    for variant in ("penuh", "ikon"):
        item = build_logo("Laut Biru", "bowl", style, PALETTE, "horizontal", variant, {}, shapes)
        image = Image.open(io.BytesIO(png_bytes(item, 256, "#FFFFFF"))).convert("L")
        assert image.getextrema()[0] < 200
        svg = svg_text(item)
        assert "<svg" in svg and "<polygon" in svg
    black = Image.open(io.BytesIO(png_bytes(mono(spec, "#000000", "#FFFFFF"), 256, "#FFFFFF"))).convert("L")
    assert black.getextrema()[0] == 0


def test_motif_pustaka_dari_revisi_mengalahkan_simbol_ai_dan_monogram_memakai_simbol():
    shapes = shapes_from_model(GLYPH["bentuk"])
    chosen = build_logo("Laut Biru", "bowl", "minimalis", PALETTE, "stacked", "penuh", {"motif": "leaf"}, shapes)
    assert chosen == build_logo("Laut Biru", "leaf", "minimalis", PALETTE, "stacked", "penuh", {"motif": "leaf"})
    monogram = build_logo("Laut Biru", "monogram", "minimalis", PALETTE, glyph_shapes=shapes)
    assert [item["text"] for item in monogram["elements"] if item["t"] == "text"] == ["Laut Biru"]


def test_penyederhanaan_membuang_detail_dan_menghapus_lencana():
    shapes = shapes_from_model(GLYPH["bentuk"])
    count = lambda adjustments, style="minimalis": len(build_logo("Laut Biru", "bowl", style, PALETTE, "stacked", "penuh", adjustments, shapes)["elements"])
    assert count({}) == 3 and count({"simplify": 1}) == 2
    assert count({"simplify": 2}, "playful") == count({"simplify": 2}) == 2
    assert count({}, "playful") > count({"simplify": 1}, "playful") > count({"simplify": 2}, "playful")
