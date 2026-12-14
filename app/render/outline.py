"""Kontur huruf dari berkas font sungguhan (fontTools) sebagai geometri shapely.

Dipakai mesin konstruksi simbol: huruf di dalam simbol (fusi huruf) memakai bentuk huruf asli, bukan huruf yang digambar model
bahasa, dan ketebalan garis simbol diselaraskan dengan tebal batang huruf nama usaha (lihat stem_ratio).
"""
from functools import lru_cache

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from shapely import affinity
from shapely.geometry import LineString, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from app.render.fonts import FONT_DIR, LOGO_FONTS

CURVE_STEPS = 12


class _FlattenPen(BasePen):
    """Mengumpulkan kontur glyph sebagai daftar titik; kurva dipecah menjadi garis pendek."""

    def __init__(self, glyph_set) -> None:
        super().__init__(glyph_set)
        self.contours: list[list[tuple[float, float]]] = []
        self.current: list[tuple[float, float]] = []

    def _moveTo(self, point):
        self.current = [point]

    def _lineTo(self, point):
        self.current.append(point)

    def _curveToOne(self, p1, p2, p3):
        p0 = self.current[-1]
        for step in range(1, CURVE_STEPS + 1):
            t = step / CURVE_STEPS
            u = 1 - t
            self.current.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                                 u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))

    def _qCurveToOne(self, p1, p2):
        p0 = self.current[-1]
        for step in range(1, CURVE_STEPS + 1):
            t = step / CURVE_STEPS
            u = 1 - t
            self.current.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0], u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))

    def _closePath(self):
        if len(self.current) >= 3:
            self.contours.append(self.current)
        self.current = []

    _endPath = _closePath


@lru_cache(maxsize=64)
def _font(key: str) -> TTFont:
    if key not in LOGO_FONTS:
        raise ValueError("Font huruf simbol tidak dikenal.")
    return TTFont(str(FONT_DIR / LOGO_FONTS[key]["berkas"]), lazy=True)


@lru_cache(maxsize=512)
def _glyph(key: str, char: str) -> tuple[BaseGeometry, float]:
    """Kontur satu huruf (satuan font, sumbu y ke atas) dan lebar majunya. Lubang huruf (o, e, B) terbentuk dari aturan genap-ganjil."""
    font = _font(key)
    name = font.getBestCmap().get(ord(char))
    if name is None:
        raise ValueError(f"Huruf {char!r} tidak tersedia pada font.")
    glyphs = font.getGlyphSet()
    pen = _FlattenPen(glyphs)
    glyphs[name].draw(pen)
    shape: BaseGeometry = Polygon()
    for contour in pen.contours:
        ring = Polygon(contour).buffer(0)
        shape = shape.symmetric_difference(ring)
    return shape, float(glyphs[name].width)


@lru_cache(maxsize=64)
def cap_height(key: str) -> float:
    """Tinggi huruf kapital dalam satuan font, diukur dari kontur huruf H."""
    shape, _ = _glyph(key, "H")
    return shape.bounds[3] if not shape.is_empty else _font(key)["head"].unitsPerEm * 0.7


def text_shape(text: str, key: str, height: float, cx: float, cy: float) -> BaseGeometry:
    """Kontur teks pendek (1 sampai 3 huruf) dengan tinggi kapital `height`, berpusat di (cx, cy) pada koordinat sumbu y ke bawah."""
    if not text or len(text) > 3:
        raise ValueError("Huruf simbol harus 1 sampai 3 karakter.")
    if LOGO_FONTS[key].get("kapital"):
        text = text.upper()
    parts, advance = [], 0.0
    for char in text:
        shape, width = _glyph(key, char)
        if not shape.is_empty:
            parts.append(affinity.translate(shape, advance, 0))
        advance += width
    merged = unary_union(parts)
    if merged.is_empty:
        raise ValueError("Huruf simbol tidak bertinta.")
    scale = height / cap_height(key)
    flipped = affinity.scale(merged, scale, -scale, origin=(0, 0))
    left, top, right, bottom = flipped.bounds
    return affinity.translate(flipped, cx - (left + right) / 2, cy - (top + bottom) / 2)


@lru_cache(maxsize=64)
def stem_ratio(key: str) -> float:
    """Tebal batang tegak huruf dibagi tinggi kapital: dasar penyelarasan ketebalan garis simbol dengan huruf nama usaha."""
    cap = cap_height(key)
    for char in ("l", "I", "H"):
        try:
            shape, _ = _glyph(key, char)
        except ValueError:
            continue
        left, bottom, right, top = shape.bounds
        middle = bottom + (top - bottom) * 0.45
        cut = shape.intersection(LineString([(left - 10, middle), (right + 10, middle)]))
        pieces = [piece.length for piece in getattr(cut, "geoms", [cut]) if piece.length > cap * 0.01]
        if pieces:
            return min(pieces) / cap
    return 0.15
