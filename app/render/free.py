"""Logo komposisi bebas: seluruh logo (simbol, posisi, ukuran, susunan nama, dan font) dirancang model bahasa tanpa templat.

Model hanya mengeluarkan angka, perintah path SVG, kunci font, dan peran warna palet. Modul ini memvalidasi semuanya, lalu
mengubahnya menjadi spesifikasi logo yang sama dengan logo templat (elemen poly, circle, rect, text), sehingga ekspor, mockup,
versi hitam-putih, dan pemeriksaan logo tetap berjalan tanpa perubahan. Ukuran teks disesuaikan kode agar tidak melampaui lebar
yang direncanakan, dan kanvas dipotong mengikuti isi logo dengan margin yang sama.
"""
import math

from app.render.color import contrast_ratio, normalize_hex
from app.render.fonts import LOGO_FONTS, text_extent, text_width
from app.render.glyph_ai import TOKEN, parse_path

CANVAS = 1000.0
LIMIT = 1500.0
# Simbol dari mesin konstruksi (render/construct.py) dapat terdiri atas banyak poligon lepas; rancangan model tetap paling banyak 32.
MAX_SHAPES = 64
MAX_TEXTS = 4
MAX_POINTS = 20000
MAX_RINGS = 64
MARGIN = 0.07
ICON_SIZE = 1000.0
COLOR_ROLES = ("primary", "secondary", "accent", "dark", "light")
# poligon: cincin pertama adalah tepi luar, sisanya lubang sejati (aturan genap-ganjil); dibuat mesin konstruksi, bukan model.
SHAPE_KEYS = {"path": ("d",), "circle": ("cx", "cy", "r"), "ellipse": ("cx", "cy", "rx", "ry", "rotasi"),
              "rect": ("x", "y", "w", "h", "rx"), "poligon": ("cincin",)}
OPTIONAL_KEYS = {"ellipse": {"rotasi"}, "rect": {"rx"}}


def _letters(value: str) -> str:
    return "".join(value.casefold().split())


def _number(item: dict, key: str, low: float = -LIMIT, high: float = LIMIT, default=None) -> float:
    value = item.get(key, default)
    if value is None:
        raise ValueError(f"Elemen logo tidak memuat {key}.")
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Angka {key} tidak valid.") from None
    if not math.isfinite(result) or not low <= result <= high:
        raise ValueError(f"Angka {key} di luar batas.")
    return result


def _rings(raw) -> list[list[list[float]]]:
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_RINGS:
        raise ValueError("Poligon harus memuat 1 sampai 64 cincin.")
    rings = []
    for ring in raw:
        if not isinstance(ring, list) or not 3 <= len(ring) <= MAX_POINTS:
            raise ValueError("Cincin poligon harus memuat sedikitnya 3 titik.")
        points = []
        for point in ring:
            if not isinstance(point, (list, tuple)) or len(point) != 2:
                raise ValueError("Titik poligon harus [x, y].")
            points.append([_number({"v": point[0]}, "v"), _number({"v": point[1]}, "v")])
        rings.append(points)
    return rings


def clean_shapes(shapes) -> list[dict]:
    """Memvalidasi daftar bentuk rancangan model dan mengembalikan salinan bersih (hanya kunci dikenal)."""
    if not isinstance(shapes, list) or len(shapes) > MAX_SHAPES:
        raise ValueError(f"Komposisi paling banyak {MAX_SHAPES} bentuk.")
    result = []
    for item in shapes:
        if not isinstance(item, dict) or item.get("jenis") not in SHAPE_KEYS:
            raise ValueError("Jenis bentuk tidak dikenal.")
        if item.get("warna") not in COLOR_ROLES:
            raise ValueError("Warna bentuk harus salah satu peran palet: " + ", ".join(COLOR_ROLES) + ".")
        entry = {"jenis": item["jenis"], "warna": item["warna"], "bagian": "latar" if item.get("bagian") == "latar" else "simbol"}
        if item.get("tinta") is True:
            entry["tinta"] = True
        for key in SHAPE_KEYS[item["jenis"]]:
            if key == "cincin":
                entry["cincin"] = _rings(item.get("cincin"))
            elif key == "d":
                parse_path(item.get("d"))
                entry["d"] = item["d"]
            elif key in item:
                entry[key] = _number(item, key, -360 if key == "rotasi" else -LIMIT, 360 if key == "rotasi" else LIMIT)
            elif key not in OPTIONAL_KEYS.get(item["jenis"], ()):
                raise ValueError(f"Bentuk tidak memuat {key}.")
        result.append(entry)
    return result


def clean_composition(raw: dict) -> dict:
    """Memvalidasi komposisi rancangan model dan mengembalikan salinan bersih (hanya kunci dikenal) yang pasti dapat digambar."""
    if not isinstance(raw, dict):
        raise ValueError("Komposisi logo tidak valid.")
    shapes, texts = raw.get("bentuk") or [], raw.get("teks")
    if not isinstance(shapes, list) or not isinstance(texts, list) or not texts:
        raise ValueError("Komposisi harus memuat teks nama usaha.")
    if len(shapes) > MAX_SHAPES or len(texts) > MAX_TEXTS:
        raise ValueError(f"Komposisi paling banyak {MAX_SHAPES} bentuk dan {MAX_TEXTS} teks.")
    shapes_ = clean_shapes(shapes)
    clean_texts = []
    for item in texts:
        if not isinstance(item, dict):
            raise ValueError("Teks logo tidak valid.")
        content = " ".join(str(item.get("isi", "")).split())
        if not content or len(content) > 60:
            raise ValueError("Isi teks logo kosong atau terlalu panjang.")
        if item.get("font") not in LOGO_FONTS:
            raise ValueError("Font harus salah satu kunci: " + ", ".join(LOGO_FONTS) + ".")
        if item.get("warna") not in COLOR_ROLES:
            raise ValueError("Warna teks harus salah satu peran palet.")
        align = item.get("rata", "tengah")
        if align not in {"tengah", "kiri"}:
            raise ValueError("rata harus tengah atau kiri.")
        clean_texts.append({"isi": content, "font": item["font"], "warna": item["warna"], "rata": align,
                            "x": _number(item, "x"), "y": _number(item, "y"), "lebar": _number(item, "lebar", 20, 2 * LIMIT),
                            "ukuran": _number(item, "ukuran", 8, 800), "jarak": _number(item, "jarak", -0.05, 0.6, 0)})
    result = {"bentuk": shapes_, "teks": clean_texts}
    build_free(result, {role: "#000000" for role in COLOR_ROLES}, None)
    return result


# Banyaknya angka per perintah path SVG; A memuat rx, ry, rotasi, dua bendera, lalu titik akhir.
PATH_ARITY = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


def _fmt(value: float) -> str:
    text = f"{value:.1f}"
    return text[:-2] if text.endswith(".0") else text


def transform_path(d: str, scale: float, dx: float, dy: float) -> str:
    """Menskalakan path SVG secara seragam lalu menggesernya; perintah relatif (huruf kecil) hanya diskalakan."""
    parse_path(d)
    out: list[str] = []
    command, position = "", 0
    for token in TOKEN.findall(d):
        if token.isalpha():
            command, position = token, 0
            out.append(token)
            continue
        kind, relative = command.upper(), command.islower()
        arity = PATH_ARITY[kind]
        slot = position % arity
        position += 1
        value = float(token)
        if kind == "A" and slot in (2, 3, 4):
            out.append(_fmt(value))
            continue
        if kind == "A" and slot in (0, 1):
            out.append(_fmt(value * scale))
            continue
        if kind == "A":
            axis = "x" if slot == 5 else "y"
        else:
            axis = "y" if kind == "V" or (kind != "H" and slot % 2 == 1) else "x"
        shift = 0.0 if relative else (dy if axis == "y" else dx)
        out.append(_fmt(value * scale + shift))
    return " ".join(out)


def transform_shape(item: dict, scale: float, dx: float, dy: float) -> dict:
    """Salinan bentuk yang diskalakan seragam lalu digeser (dipakai untuk menyusun simbol dan nama oleh kode)."""
    result = dict(item)
    kind = item["jenis"]
    if kind == "path":
        result["d"] = transform_path(item["d"], scale, dx, dy)
    elif kind == "poligon":
        result["cincin"] = [[[round(x * scale + dx, 2), round(y * scale + dy, 2)] for x, y in ring] for ring in item["cincin"]]
    elif kind == "circle":
        result.update(cx=item["cx"] * scale + dx, cy=item["cy"] * scale + dy, r=item["r"] * scale)
    elif kind == "ellipse":
        result.update(cx=item["cx"] * scale + dx, cy=item["cy"] * scale + dy, rx=item["rx"] * scale, ry=item["ry"] * scale)
    else:
        result.update(x=item["x"] * scale + dx, y=item["y"] * scale + dy, w=item["w"] * scale, h=item["h"] * scale,
                      rx=item.get("rx", 0) * scale)
    for key, value in list(result.items()):
        if isinstance(value, float):
            result[key] = round(value, 2)
    return result


def shapes_bounds(shapes: list[dict]) -> tuple[float, float, float, float]:
    """Kotak pembatas sekumpulan bentuk komposisi (kiri, atas, kanan, bawah)."""
    elements: list[dict] = []
    for item in shapes:
        elements += _shape_elements(item, "#000000")
    if not elements:
        raise ValueError("Simbol tidak memuat bentuk.")
    boxes = [_box(element) for element in elements]
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def name_matches(composition: dict, name: str) -> bool:
    """Teks logo, dibaca berurutan, harus sama persis dengan nama usaha (huruf besar-kecil dan spasi boleh berbeda)."""
    return _letters(" ".join(item["isi"] for item in composition["teks"])) == _letters(name)


def _ellipse(cx, cy, rx, ry, degrees):
    angle = math.radians(degrees)
    points = []
    for step in range(96):
        theta = 2 * math.pi * step / 96
        px, py = rx * math.cos(theta), ry * math.sin(theta)
        points.append((cx + px * math.cos(angle) - py * math.sin(angle), cy + px * math.sin(angle) + py * math.cos(angle)))
    return points


def _shape_elements(item: dict, fill: str) -> list[dict]:
    kind = item["jenis"]
    if kind == "path":
        return [{"t": "poly", "fill": fill, "pts": points} for points in parse_path(item["d"]) if len(points) >= 3]
    if kind == "poligon":
        outer, *holes = item["cincin"]
        element = {"t": "poly", "fill": fill, "pts": outer}
        if holes:
            element["holes"] = holes
        if item.get("tinta"):
            element["mono"] = "ink"
        return [element]
    if kind == "circle":
        if item["r"] <= 0:
            raise ValueError("Jari-jari lingkaran harus positif.")
        return [{"t": "circle", "fill": fill, "cx": item["cx"], "cy": item["cy"], "r": item["r"]}]
    if kind == "ellipse":
        if item["rx"] <= 0 or item["ry"] <= 0:
            raise ValueError("Jari-jari elips harus positif.")
        return [{"t": "poly", "fill": fill, "pts": _ellipse(item["cx"], item["cy"], item["rx"], item["ry"], item.get("rotasi", 0))}]
    if item["w"] <= 0 or item["h"] <= 0:
        raise ValueError("Ukuran persegi harus positif.")
    corner = max(0.0, min(item.get("rx", 0), item["w"] / 2, item["h"] / 2))
    return [{"t": "rect", "fill": fill, "x": item["x"], "y": item["y"], "w": item["w"], "h": item["h"], "rx": corner}]


def _text_element(item: dict, fill: str, family: str) -> dict:
    content = item["isi"]
    target = text_width(content, family, False, item["ukuran"]) + item["jarak"] * item["ukuran"] * max(len(content) - 1, 0)
    size = item["ukuran"] * min(1.0, item["lebar"] / target) if target > 0 else item["ukuran"]
    return {"t": "text", "fill": fill, "x": item["x"], "y": item["y"], "text": content, "size": size, "family": family,
            "bold": False, "anchor": "middle" if item["rata"] == "tengah" else "start", "spacing": item["jarak"] * size}


def _box(element: dict) -> tuple[float, float, float, float]:
    kind = element["t"]
    if kind == "poly":
        xs, ys = [x for x, _ in element["pts"]], [y for _, y in element["pts"]]
        return min(xs), min(ys), max(xs), max(ys)
    if kind == "circle":
        return element["cx"] - element["r"], element["cy"] - element["r"], element["cx"] + element["r"], element["cy"] + element["r"]
    if kind == "rect":
        return element["x"], element["y"], element["x"] + element["w"], element["y"] + element["h"]
    width = text_width(element["text"], element["family"], False, element["size"]) + element["spacing"] * max(len(element["text"]) - 1, 0)
    up, down = text_extent(element["text"], element["family"], False, element["size"])
    left = element["x"] - width / 2 if element["anchor"] == "middle" else element["x"]
    return left, element["y"] - up, left + width, element["y"] + down


def _contains(element: dict, x: float, y: float) -> bool:
    kind = element["t"]
    if kind == "circle":
        return (x - element["cx"]) ** 2 + (y - element["cy"]) ** 2 <= element["r"] ** 2
    if kind == "rect":
        return element["x"] <= x <= element["x"] + element["w"] and element["y"] <= y <= element["y"] + element["h"]
    if kind == "poly":
        # Aturan genap-ganjil atas tepi luar dan semua lubang.
        inside = False
        for points in [element["pts"], *element.get("holes", [])]:
            for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
                if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                    inside = not inside
        return inside
    return False


def _assign_mono(elements: list[dict], colors: dict) -> None:
    """Versi hitam-putih: bentuk yang tergambar di atas bentuk lain bertukar tinta dan kertas bila warnanya kontras dengan dasarnya,
    sehingga teks terang di atas blok gelap tetap terbaca setelah logo menjadi satu warna."""
    for index, element in enumerate(elements):
        if element.get("mono") == "ink":
            # Lapisan mesin konstruksi tidak saling tumpuk: semuanya tinta pada versi satu warna.
            continue
        left, top, right, bottom = _box(element)
        cx, cy = (left + right) / 2, (top + bottom) / 2
        under = next((other for other in reversed(elements[:index]) if other["t"] != "text" and _contains(other, cx, cy)), None)
        if under is None:
            element["mono"] = "ink"
        elif contrast_ratio(element["fill"], under["fill"]) >= 1.6:
            element["mono"] = "paper" if under["mono"] == "ink" else "ink"
        else:
            element["mono"] = under["mono"]


def _frame(elements: list[dict], name: str | None, square: bool = False) -> dict:
    """Menggeser elemen agar isi logo berada di kanvas dengan margin seragam; square membuat kanvas persegi (ikon)."""
    boxes = [_box(element) for element in elements]
    left, top = min(box[0] for box in boxes), min(box[1] for box in boxes)
    right, bottom = max(box[2] for box in boxes), max(box[3] for box in boxes)
    width, height = right - left, bottom - top
    if width < 1 or height < 1:
        raise ValueError("Logo terlalu kecil untuk digambar.")
    scale = (ICON_SIZE * (1 - 2 * MARGIN) / max(width, height)) if square else CANVAS / max(width, height)
    margin = (ICON_SIZE * MARGIN) if square else MARGIN * CANVAS
    canvas_w = ICON_SIZE if square else width * scale + 2 * margin
    canvas_h = ICON_SIZE if square else height * scale + 2 * margin
    dx, dy = (canvas_w - width * scale) / 2, (canvas_h - height * scale) / 2
    moved = []
    for element in elements:
        item = dict(element)
        kind = item["t"]
        if kind == "poly":
            item["pts"] = [[round((x - left) * scale + dx, 2), round((y - top) * scale + dy, 2)] for x, y in item["pts"]]
            if item.get("holes"):
                item["holes"] = [[[round((x - left) * scale + dx, 2), round((y - top) * scale + dy, 2)] for x, y in ring]
                                 for ring in item["holes"]]
        elif kind == "circle":
            item.update(cx=(item["cx"] - left) * scale + dx, cy=(item["cy"] - top) * scale + dy, r=item["r"] * scale)
        elif kind == "rect":
            item.update(x=(item["x"] - left) * scale + dx, y=(item["y"] - top) * scale + dy, w=item["w"] * scale, h=item["h"] * scale,
                        rx=item["rx"] * scale)
        else:
            item.update(x=(item["x"] - left) * scale + dx, y=(item["y"] - top) * scale + dy, size=item["size"] * scale,
                        spacing=item["spacing"] * scale)
        for key, value in list(item.items()):
            if isinstance(value, float):
                item[key] = round(value, 2)
        moved.append(item)
    return {"w": round(canvas_w), "h": round(canvas_h), "nama": name or "Logo", "elements": moved}


def _font(composition: dict, adjustments: dict | None, item: dict) -> str:
    override = (adjustments or {}).get("font")
    return override if override in LOGO_FONTS else item["font"]


def build_free(composition: dict, palette: dict, name: str | None, adjustments: dict | None = None) -> dict:
    """Spesifikasi logo penuh dari komposisi bebas, memakai warna palet merek (yang sudah disesuaikan revisi)."""
    colors = {role: normalize_hex(palette[role]) for role in COLOR_ROLES}
    elements: list[dict] = []
    for item in composition["bentuk"]:
        elements += _shape_elements(item, colors[item["warna"]])
    if sum(len(element["pts"]) + sum(len(ring) for ring in element.get("holes", []))
           for element in elements if element["t"] == "poly") > MAX_POINTS:
        raise ValueError("Logo terlalu rumit.")
    elements += [_text_element(item, colors[item["warna"]], _font(composition, adjustments, item)) for item in composition["teks"]]
    _assign_mono(elements, colors)
    return _frame(elements, name)


def build_free_icon(composition: dict, palette: dict, name: str | None, adjustments: dict | None = None) -> dict:
    """Versi ikon: bagian simbol saja di kanvas persegi (bentuk berbagian latar, mis. blok di belakang nama, tidak ikut).
    Logo tanpa simbol (hanya tulisan) memakai huruf awal nama dengan font logonya."""
    colors = {role: normalize_hex(palette[role]) for role in COLOR_ROLES}
    elements: list[dict] = []
    for item in composition["bentuk"]:
        if item.get("bagian", "simbol") == "simbol":
            elements += _shape_elements(item, colors[item["warna"]])
    if not elements:
        first = composition["teks"][0]
        initial = (name or first["isi"]).strip()[:1].upper() or "?"
        elements = [{"t": "text", "fill": colors[first["warna"]], "x": 0.0, "y": 0.0, "text": initial, "size": 600.0,
                     "family": _font(composition, adjustments, first), "bold": False, "anchor": "middle", "spacing": 0.0}]
    _assign_mono(elements, colors)
    return _frame(elements, name, square=True)
