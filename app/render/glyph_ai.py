"""Simbol logo rancangan model bahasa.

Model hanya mengeluarkan bentuk dasar dan perintah path SVG sebagai angka. Parser di sini membatasi, memvalidasi, lalu
meratakan semuanya menjadi poligon, lingkaran, dan persegi pada koordinat satuan [-1, 1] (sama dengan pustaka motif di
mark.py). SVG mentah dari model tidak pernah disimpan atau ditampilkan, jadi keluaran tetap aman dan dapat diekspor.
"""
import math
import re


CANVAS = 100.0
EXTENT = 1.08
FIT = 0.96
MAX_UPSCALE = 2.5
MAX_SHAPES = 16
MAX_PATH_CHARS = 2500
MAX_POINTS = 8000
CURVE_STEPS = 32
ROLES = ("main", "sub", "cut")
TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _cubic(p0, p1, p2, p3):
    points = []
    for step in range(1, CURVE_STEPS + 1):
        t = step / CURVE_STEPS
        u = 1 - t
        points.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                       u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return points


def _quad(p0, p1, p2):
    points = []
    for step in range(1, CURVE_STEPS + 1):
        t = step / CURVE_STEPS
        u = 1 - t
        points.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0], u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return points


def _arc(x1, y1, rx, ry, rotation, large, sweep, x2, y2):
    """Busur SVG (parameter titik akhir) diratakan menjadi titik-titik."""
    if (x1, y1) == (x2, y2):
        return []
    rx, ry = abs(rx), abs(ry)
    if rx == 0 or ry == 0:
        return [(x2, y2)]
    phi = math.radians(rotation % 360)
    cos_p, sin_p = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cos_p * dx + sin_p * dy, -sin_p * dx + cos_p * dy
    scale = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if scale > 1:
        rx, ry = rx * math.sqrt(scale), ry * math.sqrt(scale)
    denominator = rx ** 2 * y1p ** 2 + ry ** 2 * x1p ** 2
    coefficient = math.sqrt(max(0.0, (rx ** 2 * ry ** 2 - denominator) / denominator)) if denominator else 0.0
    if bool(large) == bool(sweep):
        coefficient = -coefficient
    cxp, cyp = coefficient * rx * y1p / ry, -coefficient * ry * x1p / rx
    cx = cos_p * cxp - sin_p * cyp + (x1 + x2) / 2
    cy = sin_p * cxp + cos_p * cyp + (y1 + y2) / 2
    ux, uy = (x1p - cxp) / rx, (y1p - cyp) / ry
    vx, vy = (-x1p - cxp) / rx, (-y1p - cyp) / ry
    start = math.atan2(uy, ux)
    delta = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
    if not sweep and delta > 0:
        delta -= 2 * math.pi
    elif sweep and delta < 0:
        delta += 2 * math.pi
    steps = max(4, math.ceil(abs(delta) / math.radians(4)))
    points = []
    for step in range(1, steps + 1):
        angle = start + delta * step / steps
        px, py = rx * math.cos(angle), ry * math.sin(angle)
        points.append((cos_p * px - sin_p * py + cx, sin_p * px + cos_p * py + cy))
    points[-1] = (x2, y2)
    return points


def parse_path(d) -> list[list[tuple[float, float]]]:
    """Membaca path SVG (M L H V C S Q T A Z, huruf besar atau kecil) menjadi subpath berupa titik-titik."""
    if not isinstance(d, str) or not d.strip() or len(d) > MAX_PATH_CHARS:
        raise ValueError("Path bentuk tidak valid.")
    if re.sub(r"[\s,]", "", TOKEN.sub("", d)):
        raise ValueError("Path memuat karakter yang tidak didukung.")
    tokens = TOKEN.findall(d)
    subpaths: list[list[tuple[float, float]]] = []
    points: list[tuple[float, float]] = []
    x = y = start_x = start_y = 0.0
    control = None
    previous = command = ""
    index = 0

    def number() -> float:
        nonlocal index
        if index >= len(tokens) or tokens[index].isalpha():
            raise ValueError("Path kekurangan angka.")
        value = float(tokens[index])
        index += 1
        if not math.isfinite(value):
            raise ValueError("Angka path tidak valid.")
        return value

    while index < len(tokens):
        if tokens[index].isalpha():
            command = tokens[index]
            index += 1
            if command in "Zz":
                if points:
                    subpaths.append(points)
                    points = []
                x, y, control, previous = start_x, start_y, None, "Z"
                continue
        elif not command or command in "Zz":
            raise ValueError("Path tidak valid.")
        relative, kind = command.islower(), command.upper()
        ox, oy = (x, y) if relative else (0.0, 0.0)
        if kind != "M" and not points:
            raise ValueError("Path harus dimulai dengan M.")
        if kind == "M":
            nx, ny = number() + ox, number() + oy
            if points:
                subpaths.append(points)
            points = [(nx, ny)]
            x, y, start_x, start_y, control, previous = nx, ny, nx, ny, None, "M"
            command = "l" if relative else "L"
        elif kind == "L":
            x, y = number() + ox, number() + oy
            points.append((x, y))
            control, previous = None, "L"
        elif kind == "H":
            x = number() + (x if relative else 0.0)
            points.append((x, y))
            control, previous = None, "L"
        elif kind == "V":
            y = number() + (y if relative else 0.0)
            points.append((x, y))
            control, previous = None, "L"
        elif kind in "CS":
            if kind == "C":
                c1 = (number() + ox, number() + oy)
            else:
                c1 = (2 * x - control[0], 2 * y - control[1]) if previous == "C" and control else (x, y)
            c2 = (number() + ox, number() + oy)
            end = (number() + ox, number() + oy)
            points.extend(_cubic((x, y), c1, c2, end))
            control, previous, (x, y) = c2, "C", end
        elif kind in "QT":
            if kind == "Q":
                c1 = (number() + ox, number() + oy)
            else:
                c1 = (2 * x - control[0], 2 * y - control[1]) if previous == "Q" and control else (x, y)
            end = (number() + ox, number() + oy)
            points.extend(_quad((x, y), c1, end))
            control, previous, (x, y) = c1, "Q", end
        else:
            rx, ry, rotation, large, sweep = (number() for _ in range(5))
            end = (number() + ox, number() + oy)
            points.extend(_arc(x, y, rx, ry, rotation, large, sweep, *end))
            control, previous, (x, y) = None, "A", end
    if points:
        subpaths.append(points)
    return subpaths


def _number(item: dict, key: str, default=None) -> float:
    value = item.get(key, default)
    if value is None:
        raise ValueError(f"Bentuk tidak memuat {key}.")
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Angka {key} pada bentuk tidak valid.") from None
    if not math.isfinite(result):
        raise ValueError(f"Angka {key} pada bentuk tidak valid.")
    return result


def _unit(value: float) -> float:
    return max(-EXTENT, min(EXTENT, value / CANVAS))


GEOMETRY_KEYS = {"path": ("d",), "circle": ("cx", "cy", "r"), "ellipse": ("cx", "cy", "rx", "ry", "rotasi"),
                 "rect": ("x", "y", "w", "h", "rx")}
OPTIONAL_KEYS = {"ellipse": {"rotasi"}, "rect": {"rx"}}


def clean_glyph(raw) -> list[dict]:
    """Memvalidasi bentuk rancangan model dan mengembalikan salinan bersih (hanya kunci dikenal), siap disimpan.

    Menolak simbol yang tidak dapat digambar, sehingga data yang tersimpan selalu dapat diubah menjadi bentuk
    oleh shapes_from_model.
    """
    if not isinstance(raw, list) or not raw:
        raise ValueError("Simbol tidak memuat bentuk.")
    cleaned: list[dict] = []
    for item in raw[:MAX_SHAPES]:
        if not isinstance(item, dict):
            raise ValueError("Bentuk simbol tidak valid.")
        kind = item.get("jenis")
        if kind not in GEOMETRY_KEYS:
            raise ValueError("Jenis bentuk tidak dikenal.")
        role = item.get("peran", "main")
        if role not in ROLES:
            raise ValueError("Peran bentuk tidak dikenal.")
        entry = {"jenis": kind, "peran": role, "detail": bool(item.get("detail", False))}
        for key in GEOMETRY_KEYS[kind]:
            if key == "d":
                parse_path(item.get("d"))
                entry["d"] = item["d"]
            elif key in item:
                entry[key] = _number(item, key)
            elif key not in OPTIONAL_KEYS.get(kind, ()):
                raise ValueError(f"Bentuk tidak memuat {key}.")
        cleaned.append(entry)
    shapes_from_model(cleaned)
    return cleaned


def _bounds(shapes: list[dict]) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for shape in shapes:
        if shape["k"] == "poly":
            xs += [px for px, _ in shape["d"]]
            ys += [py for _, py in shape["d"]]
        elif shape["k"] == "circle":
            cx, cy, r = shape["d"]
            xs += [cx - r, cx + r]
            ys += [cy - r, cy + r]
        else:
            x, y, w, h, _ = shape["d"]
            xs += [x, x + w]
            ys += [y, y + h]
    return min(xs), min(ys), max(xs), max(ys)


def _normalize(shapes: list[dict]) -> list[dict]:
    """Memusatkan simbol dan menyesuaikan ukurannya agar konsisten pada semua konsep."""
    left, top, right, bottom = _bounds(shapes)
    half = max(right - left, bottom - top) / 2
    if half < 0.08:
        raise ValueError("Simbol terlalu kecil.")
    cx, cy, scale = (left + right) / 2, (top + bottom) / 2, min(FIT / half, MAX_UPSCALE)
    result = []
    for shape in shapes:
        data = shape["d"]
        if shape["k"] == "poly":
            data = [((px - cx) * scale, (py - cy) * scale) for px, py in data]
        elif shape["k"] == "circle":
            data = ((data[0] - cx) * scale, (data[1] - cy) * scale, data[2] * scale)
        else:
            data = ((data[0] - cx) * scale, (data[1] - cy) * scale, data[2] * scale, data[3] * scale, data[4] * scale)
        result.append({**shape, "d": data})
    return result


def shapes_from_model(raw) -> list[dict]:
    """Mengubah bentuk rancangan model menjadi daftar bentuk glyph (koordinat satuan, peran main/sub/cut)."""
    if not isinstance(raw, list) or not raw:
        raise ValueError("Simbol tidak memuat bentuk.")
    shapes: list[dict] = []
    for item in raw[:MAX_SHAPES]:
        if not isinstance(item, dict):
            raise ValueError("Bentuk simbol tidak valid.")
        role = item.get("peran", "main")
        if role not in ROLES:
            raise ValueError("Peran bentuk tidak dikenal.")
        detail = bool(item.get("detail", False))
        kind = item.get("jenis")
        if kind == "path":
            for points in parse_path(item.get("d")):
                if len(points) >= 3:
                    shapes.append({"k": "poly", "d": [(_unit(px), _unit(py)) for px, py in points], "r": role, "detail": detail})
        elif kind == "circle":
            radius = _number(item, "r")
            if radius <= 0:
                raise ValueError("Jari-jari lingkaran harus positif.")
            shapes.append({"k": "circle", "d": (_unit(_number(item, "cx")), _unit(_number(item, "cy")), min(radius / CANVAS, EXTENT)),
                           "r": role, "detail": detail})
        elif kind == "ellipse":
            cx, cy, rx, ry = (_number(item, key) for key in ("cx", "cy", "rx", "ry"))
            if rx <= 0 or ry <= 0:
                raise ValueError("Jari-jari elips harus positif.")
            angle = math.radians(_number(item, "rotasi", 0))
            ring = []
            for step in range(40):
                theta = 2 * math.pi * step / 40
                px, py = rx * math.cos(theta), ry * math.sin(theta)
                ring.append((_unit(cx + px * math.cos(angle) - py * math.sin(angle)), _unit(cy + px * math.sin(angle) + py * math.cos(angle))))
            shapes.append({"k": "poly", "d": ring, "r": role, "detail": detail})
        elif kind == "rect":
            x, y, w, h = (_number(item, key) for key in ("x", "y", "w", "h"))
            if w <= 0 or h <= 0:
                raise ValueError("Ukuran persegi harus positif.")
            corner = max(0.0, _number(item, "rx", 0))
            left, top = _unit(x), _unit(y)
            shapes.append({"k": "rect", "d": (left, top, max(0.0, _unit(x + w) - left), max(0.0, _unit(y + h) - top), min(corner / CANVAS, EXTENT)),
                           "r": role, "detail": detail})
        else:
            raise ValueError("Jenis bentuk tidak dikenal.")
    if not shapes:
        raise ValueError("Simbol tidak memuat bentuk yang dapat digambar.")
    if sum(len(shape["d"]) if shape["k"] == "poly" else 1 for shape in shapes) > MAX_POINTS:
        raise ValueError("Simbol terlalu rumit.")
    if not any(shape["r"] == "main" and not shape["detail"] for shape in shapes):
        raise ValueError("Simbol harus memuat bentuk utama (peran main).")
    return _normalize(shapes)


def concept_shapes(concept: dict) -> list[dict] | None:
    """Bentuk simbol rancangan model bahasa milik konsep logo, atau None bila konsep memakai pustaka bentuk."""
    glyph = concept.get("glyph")
    return shapes_from_model(glyph) if glyph else None
