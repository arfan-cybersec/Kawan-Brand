"""Lockup simbol dan nama dengan proporsi tipografi tetap, seperti yang dikerjakan desainer identitas secara manual.

Semua ukuran diturunkan dari tinggi huruf kapital nama (satuan X): tinggi simbol, jarak simbol ke nama, dan garis dasar. Dengan
begitu setiap logo punya hierarki yang konsisten dan tidak bergantung pada tebakan posisi model bahasa.
"""
from app.render.fonts import LOGO_FONTS, text_extent, text_width
from app.render.free import clean_composition, shapes_bounds, transform_shape
from app.render.outline import stem_ratio

LAYOUTS = ("samping", "atas")
# Ukuran acuan perhitungan; hasil akhir diskalakan agar logo mengisi kanvas komposisi.
REFERENCE = 100.0
TARGET = 1300.0
ORIGIN = 50.0
MAX_TEXT_SIZE = 780.0
# Batas panjang satu baris nama sebelum dipecah menjadi dua baris yang seimbang (ukuran huruf sama, bukan nama dua tingkat).
SIDE_LINE_CHARS = 11
STACK_LINE_CHARS = 18


def apply_case(name: str, case: str, font: str) -> str:
    if LOGO_FONTS[font].get("kapital") or case == "upper":
        return name.upper()
    return name.lower() if case == "lower" else name


def split_lines(text: str, limit: int) -> list[str]:
    """Nama panjang dipecah di spasi menjadi dua baris sepanjang mungkin seimbang; nama pendek tetap satu baris."""
    words = text.split()
    if len(text) <= limit or len(words) < 2:
        return [text]
    options = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    return list(min(options, key=lambda pair: max(len(pair[0]), len(pair[1]))))


def tracking(text: str, font: str) -> float:
    """Jarak antarhuruf dalam kali ukuran: kapital semua butuh ruang lebih, huruf kecil dibiarkan rapat seperti desain hurufnya."""
    if text.upper() != text:
        return 0.0
    return 0.12 if LOGO_FONTS[font]["jenis"] == "serif" else 0.08


def _width(line: str, font: str, size: float, track: float) -> float:
    return text_width(line, font, False, size) + track * size * max(len(line) - 1, 0)


def _stroke_scale(unit: float | None, font: str, cap: float, sh: float, low: float, high: float) -> float | None:
    """Skala simbol agar unit ketebalan garisnya sama dengan tebal batang huruf nama, dibatasi rentang tinggi [low, high]."""
    if not unit:
        return None
    stem = stem_ratio(font) * cap
    return min(max(stem / unit, low / sh), high / sh)


def lockup(shapes: list[dict], name: str, font: str, case: str = "asis", layout: str = "samping", name_color: str = "dark",
           unit: float | None = None) -> dict:
    """Komposisi logo (format komposisi bebas) dari simbol dan nama: samping = simbol di kiri nama, atas = simbol di atas nama.

    unit (satuan koordinat bentuk) adalah ketebalan dasar garis simbol dari mesin konstruksi; bila ada, simbol diskalakan agar
    garisnya setebal batang huruf nama sehingga simbol dan huruf terasa satu keluarga."""
    if font not in LOGO_FONTS:
        raise ValueError("Font lockup tidak dikenal.")
    layout = layout if layout in LAYOUTS else "samping"
    text = apply_case(" ".join(name.split()), case, font)
    lines = split_lines(text, SIDE_LINE_CHARS if layout == "samping" else STACK_LINE_CHARS)
    size = REFERENCE
    cap = text_extent("H", font, False, size)[0]
    track = tracking(text, font)
    widths = [_width(line, font, size, track) for line in lines]
    # Jarak antargaris dasar: kapital cukup 1,6 X, huruf campuran butuh ruang ekor huruf (g, p, y).
    step = cap * 1.6 if text.upper() == text else size * 1.18
    block = cap + step * (len(lines) - 1)
    left, top, right, bottom = shapes_bounds(shapes)
    sw, sh = max(right - left, 1.0), max(bottom - top, 1.0)
    if layout == "samping":
        scale = max(cap * 2.6, block * 1.2) / sh
        scale = _stroke_scale(unit, font, cap, sh, max(cap * 2.0, block * 1.05), max(cap * 3.2, block * 1.5)) or scale
        scale = min(scale, cap * 4.2 / sw)
        gap = max(cap * 0.9, sw * scale * 0.33)
        sym_x, sym_y = 0.0, 0.0
        text_x = sw * scale + gap
        first = sh * scale / 2 - block / 2 + cap
        align = "kiri"
        width = text_x + max(widths)
        height = max(sh * scale, block)
        if block > sh * scale:
            shift = (block - sh * scale) / 2
            sym_y, first = shift, first + shift
    else:
        wide = max(widths)
        target = min(max(wide * 0.55, cap * 2.2), cap * 3.0)
        low = min(max(wide * 0.45, cap * 2.4), cap * 3.2)
        scale = _stroke_scale(unit, font, cap, sh, low, max(low, cap * 3.6)) or target / sh
        if sw * scale > wide * 1.15 and wide * 1.15 >= cap * 2.2:
            scale = wide * 1.15 / sw
        gap = cap * 0.9
        width = max(wide, sw * scale)
        sym_x, sym_y = (width - sw * scale) / 2, 0.0
        text_x = width / 2
        first = sh * scale + gap + cap
        align = "tengah"
        height = first + step * (len(lines) - 1) + size * 0.25
    fit = min(TARGET / max(width, height), MAX_TEXT_SIZE / size)
    placed = [transform_shape({**item, "bagian": "simbol"}, scale * fit, (sym_x - left * scale) * fit + ORIGIN,
                              (sym_y - top * scale) * fit + ORIGIN) for item in shapes]
    texts = [{"isi": line, "font": font, "warna": name_color, "rata": align, "x": round(text_x * fit + ORIGIN, 2),
              "y": round((first + step * index) * fit + ORIGIN, 2), "lebar": round(line_width * fit + 2, 2),
              "ukuran": round(size * fit, 2), "jarak": track}
             for index, (line, line_width) in enumerate(zip(lines, widths))]
    return clean_composition({"bentuk": placed, "teks": texts})
