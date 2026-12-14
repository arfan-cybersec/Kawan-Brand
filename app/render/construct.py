"""Mesin konstruksi simbol logo: primitif geometris dan operasi boolean seperti alur kerja desainer identitas (Pathfinder).

Model bahasa tidak menulis koordinat path bebas. Ia menyusun simbol dari primitif pada grid 100x100 (lingkaran, elips, persegi
bersudut bulat, poligon, busur dan garis bertebal, juring, kurva, serta huruf dari font sungguhan), lalu menggabungkannya dengan
operasi tambah, kurang (ruang negatif sejati), dan potong, ditambah cermin dan ulang radial. Semua garis memakai kelipatan satu
unit ketebalan yang diturunkan dari tebal batang huruf nama usaha, sehingga simbol dan huruf terasa satu keluarga.

Hasilnya lapisan warna yang tidak saling tumpuk: warna berbeda dipisah celah tipis seperti karya cetak profesional, sehingga
versi satu warna tetap terbaca dan ruang negatif tetap tembus pada latar apa pun. Dasar: docs/studi-literatur-konstruksi-logo.md.
"""
import math

from shapely import affinity, set_precision
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union
from shapely.validation import make_valid

from app.render.glyph_ai import parse_path
from app.render.outline import text_shape

GRID = 100.0
# Satu satuan grid menjadi sepuluh satuan kanvas komposisi (kanvas 1000).
OUT_SCALE = 10.0
LIMIT = 150.0
MAX_PRIMITIVES = 18
MAX_POINTS = 48
MAX_REPEAT = 12
QUAD = 24
ROLES = ("primary", "secondary", "accent", "dark")
MAX_ROLES = 3
OPS = ("tambah", "kurang", "potong")
TEBAL_MIN, TEBAL_MAX = 0.5, 4.0
# Goresan yang menambah bentuk memakai kelipatan unit yang tetap (minimal setebal batang huruf); celah potong minimal 0,6 unit
# agar tidak menutup pada ikon 16 px.
STROKE_STEPS = (1.0, 1.5, 2.0, 3.0, 4.0)
CUT_MIN = 0.6
UNIT_MIN, UNIT_MAX = 5.0, 9.0
# Celah antarwarna dan ambang kebersihan dalam kali unit ketebalan.
GAP = 0.4
SPECK = 0.8
# Pulau kecil (di bawah bagian ini dari luas tinta) yang terpisah jauh dari bentuk lain adalah hiasan lepas: dibuang.
FLOATER_AREA = 0.03
FLOATER_DISTANCE = 1.5
SIMPLIFY = 0.03
MAX_PIECES = 14


def unit_for(stem_ratio: float) -> float:
    """Unit ketebalan simbol (satuan grid) agar garis simbol setebal batang huruf nama: simbol sekitar 80 satuan grid tingginya
    ditampilkan kira-kira 2,6 kali tinggi kapital nama, jadi unit = 80 x rasio batang / 2,6, dibatasi agar tetap terbaca di 24 px."""
    return round(min(max(80 * stem_ratio / 2.6, UNIT_MIN), UNIT_MAX), 1)


def _num(item: dict, key: str, default=None, low: float = -LIMIT, high: float = LIMIT) -> float:
    value = item.get(key, default)
    if value is None:
        raise ValueError(f"Primitif {item.get('jenis')} tidak memuat {key}.")
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Angka {key} tidak valid.") from None
    if not math.isfinite(result) or not low <= result <= high:
        raise ValueError(f"Angka {key} di luar batas.")
    return result


def _points(item: dict, key: str, low: int) -> list[tuple[float, float]]:
    raw = item.get(key)
    if not isinstance(raw, list) or not low <= len(raw) <= MAX_POINTS:
        raise ValueError(f"{key} harus berisi {low} sampai {MAX_POINTS} titik [x, y].")
    result = []
    for point in raw:
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            raise ValueError("Setiap titik harus [x, y].")
        result.append((_num({"x": point[0]}, "x"), _num({"y": point[1]}, "y")))
    return result


def _thickness(item: dict, unit: float) -> float:
    value = _num(item, "tebal", 1.0, TEBAL_MIN, TEBAL_MAX)
    if item.get("op", "tambah") == "tambah":
        value = min(STROKE_STEPS, key=lambda step: abs(step - value))
    else:
        value = max(value, CUT_MIN)
    return value * unit


def _cap(item: dict) -> str:
    return "flat" if item.get("ujung") == "datar" else "round"


def _arc_points(cx: float, cy: float, r: float, start: float, end: float) -> list[tuple[float, float]]:
    """Titik busur dari sudut start ke end (derajat, 0 = arah jam 3, bertambah searah jarum jam karena sumbu y ke bawah)."""
    if end <= start:
        end += 360
    steps = max(8, int((end - start) / 4))
    return [(cx + r * math.cos(math.radians(start + (end - start) * i / steps)),
             cy + r * math.sin(math.radians(start + (end - start) * i / steps))) for i in range(steps + 1)]


def _round_corners(shape: BaseGeometry, radius: float) -> BaseGeometry:
    if radius <= 0:
        return shape
    return shape.buffer(-radius, join_style="mitre").buffer(radius, join_style="round", quad_segs=QUAD)


def _sweep(item: dict) -> tuple[float, float] | None:
    if item.get("dari") is None and item.get("sampai") is None:
        return None
    start, end = _num(item, "dari", 0, -720, 720), _num(item, "sampai", 360, -720, 720)
    return None if abs(end - start) >= 360 else (start, end)


def primitive(item: dict, unit: float, font: str) -> BaseGeometry:
    """Geometri satu primitif pada grid (sumbu y ke bawah), sebelum transformasi dan operasi."""
    kind = item.get("jenis")
    if kind == "lingkaran":
        return Point(_num(item, "cx"), _num(item, "cy")).buffer(_num(item, "r", low=0.5, high=LIMIT), quad_segs=QUAD)
    if kind == "elips":
        circle = Point(0, 0).buffer(1, quad_segs=QUAD)
        shape = affinity.scale(circle, _num(item, "rx", low=0.5), _num(item, "ry", low=0.5), origin=(0, 0))
        shape = affinity.rotate(shape, _num(item, "rotasi", 0, -360, 360), origin=(0, 0))
        return affinity.translate(shape, _num(item, "cx"), _num(item, "cy"))
    if kind == "persegi":
        x, y = _num(item, "x"), _num(item, "y")
        w, h = _num(item, "w", low=0.5), _num(item, "h", low=0.5)
        radius = min(_num(item, "sudut", 0, 0, LIMIT), w / 2 - 0.01, h / 2 - 0.01)
        return _round_corners(box(x, y, x + w, y + h), radius)
    if kind == "poligon":
        shape = make_valid(Polygon(_points(item, "titik", 3)))
        return _round_corners(shape, _num(item, "sudut", 0, 0, 40))
    if kind == "busur":
        cx, cy, r = _num(item, "cx"), _num(item, "cy"), _num(item, "r", low=1)
        half = _thickness(item, unit) / 2
        sweep = _sweep(item)
        if sweep is None:
            return Point(cx, cy).buffer(r + half, quad_segs=QUAD).difference(Point(cx, cy).buffer(max(r - half, 0.01), quad_segs=QUAD))
        return LineString(_arc_points(cx, cy, r, *sweep)).buffer(half, cap_style=_cap(item), join_style="round", quad_segs=QUAD)
    if kind == "juring":
        cx, cy, r = _num(item, "cx"), _num(item, "cy"), _num(item, "r", low=1)
        inner = _num(item, "r_dalam", 0, 0, LIMIT)
        sweep = _sweep(item)
        if sweep is None:
            ring = Point(cx, cy).buffer(r, quad_segs=QUAD)
            return ring.difference(Point(cx, cy).buffer(inner, quad_segs=QUAD)) if inner > 0 else ring
        outer = _arc_points(cx, cy, r, *sweep)
        hole = list(reversed(_arc_points(cx, cy, inner, *sweep))) if inner > 0 else [(cx, cy)]
        return make_valid(Polygon(outer + hole))
    if kind == "garis":
        points = _points(item, "titik", 2)
        join = "mitre" if item.get("sambungan") == "tajam" else "round"
        return LineString(points).buffer(_thickness(item, unit) / 2, cap_style=_cap(item), join_style=join, mitre_limit=3,
                                         quad_segs=QUAD)
    if kind == "kurva":
        rings = parse_path(item.get("d"))
        if item.get("tebal") is not None:
            half = _thickness(item, unit) / 2
            return unary_union([LineString(ring).buffer(half, cap_style=_cap(item), join_style="round", quad_segs=QUAD)
                                for ring in rings if len(ring) >= 2])
        shape: BaseGeometry = Polygon()
        for ring in rings:
            if len(ring) >= 3:
                shape = shape.symmetric_difference(make_valid(Polygon(ring)))
        return shape
    if kind == "huruf":
        text = str(item.get("isi", "")).strip()
        return text_shape(text, font, _num(item, "tinggi", low=5, high=LIMIT), _num(item, "x"), _num(item, "y"))
    raise ValueError("Jenis primitif tidak dikenal: pakai lingkaran, elips, persegi, poligon, busur, juring, garis, kurva, atau huruf.")


def _transform(shape: BaseGeometry, item: dict) -> BaseGeometry:
    pivot = item.get("pusat") or [GRID / 2, GRID / 2]
    if not isinstance(pivot, (list, tuple)) or len(pivot) != 2:
        raise ValueError("pusat harus [x, y].")
    px, py = _num({"x": pivot[0]}, "x"), _num({"y": pivot[1]}, "y")
    if item.get("putar") is not None:
        shape = affinity.rotate(shape, _num(item, "putar", 0, -360, 360), origin=(px, py))
    mirror = item.get("cermin")
    if mirror in ("x", "y"):
        flipped = affinity.scale(shape, -1, 1, origin=(px, py)) if mirror == "x" else affinity.scale(shape, 1, -1, origin=(px, py))
        shape = unary_union([shape, flipped])
    if item.get("ulang") is not None:
        count = int(_num(item, "ulang", 1, 1, MAX_REPEAT))
        shape = unary_union([affinity.rotate(shape, 360 * k / count, origin=(px, py)) for k in range(count)])
    return shape


def _polygons(shape: BaseGeometry) -> list[Polygon]:
    if shape.is_empty:
        return []
    if isinstance(shape, Polygon):
        return [shape]
    return [part for geom in getattr(shape, "geoms", []) for part in _polygons(geom)]


def _clean(shape: BaseGeometry, unit: float) -> BaseGeometry:
    """Membuang serpihan dan lubang yang terlalu kecil untuk terlihat (sisa operasi boolean), lalu merapikan titik."""
    speck = (SPECK * unit) ** 2
    kept = []
    for polygon in _polygons(make_valid(shape)):
        if polygon.area < speck:
            continue
        holes = [ring for ring in polygon.interiors if Polygon(ring).area >= speck / 2]
        kept.append(Polygon(polygon.exterior, holes))
    merged = unary_union(kept) if kept else Polygon()
    return set_precision(merged.simplify(SIMPLIFY, preserve_topology=True), 0.01)


def _drop_floaters(layers: list[list], unit: float) -> list[list]:
    """Membuang hiasan lepas: pulau kecil yang jauh dari semua bagian lain (titik, percikan, bintang kilau). Pulau kecil yang
    berdekatan dengan bentuk lain (mis. biji di dalam buah, dipisah celah warna) tetap dipakai."""
    pieces = [(index, polygon) for index, (_, geom) in enumerate(layers) for polygon in _polygons(geom)]
    if len(pieces) < 2:
        return layers
    total = sum(polygon.area for _, polygon in pieces)
    reach = FLOATER_DISTANCE * unit
    dropped = {id(polygon) for _, polygon in pieces
               if polygon.area < FLOATER_AREA * total
               and all(polygon.distance(other) > reach for _, other in pieces if other is not polygon)}
    if not dropped:
        return layers
    result = []
    for index, (name, _) in enumerate(layers):
        kept = [polygon for owner, polygon in pieces if owner == index and id(polygon) not in dropped]
        if kept:
            result.append([name, unary_union(kept)])
    return result


def build(raw: dict, unit: float, font: str) -> list[tuple[str, BaseGeometry]]:
    """Lapisan (peran warna, geometri) dari satu sketsa konstruksi, berurutan dari bawah ke atas dan tidak saling tumpuk."""
    shapes = raw.get("bentuk") if isinstance(raw, dict) else None
    if not isinstance(shapes, list) or not 1 <= len(shapes) <= MAX_PRIMITIVES:
        raise ValueError(f"Sketsa harus memuat 1 sampai {MAX_PRIMITIVES} primitif.")
    layers: list[list] = []
    gap = max(GAP * unit, 1.5)
    for item in shapes:
        if not isinstance(item, dict):
            raise ValueError("Primitif harus objek.")
        op = item.get("op", "tambah")
        if op not in OPS:
            raise ValueError("op harus tambah, kurang, atau potong.")
        role = item.get("warna", "primary")
        if role == "light":
            # Bentuk terang di atas bentuk lain dimaksudkan sebagai ruang negatif: dijadikan lubang sejati.
            op, role = "kurang", "primary"
        if role not in ROLES:
            raise ValueError("warna harus primary, secondary, accent, atau dark.")
        shape = make_valid(_transform(primitive(item, unit, font), item))
        if shape.is_empty:
            continue
        if op == "kurang":
            layers = [[name, geom.difference(shape)] for name, geom in layers]
        elif op == "potong":
            layers = [[name, geom.intersection(shape)] for name, geom in layers]
        else:
            layers = [[name, geom if name == role else geom.difference(shape.buffer(gap, quad_segs=QUAD))] for name, geom in layers]
            same = next((layer for layer in layers if layer[0] == role), None)
            if same:
                same[1] = same[1].union(shape)
            else:
                layers.append([role, shape])
    layers = [[name, _clean(geom, unit)] for name, geom in layers]
    layers = [layer for layer in layers if not layer[1].is_empty]
    if not layers:
        raise ValueError("Simbol kosong setelah operasi.")
    layers = _drop_floaters(layers, unit)
    whole = unary_union([geom for _, geom in layers])
    if whole.area < (2 * unit) ** 2:
        raise ValueError("Simbol terlalu kecil.")
    # Paling banyak tiga warna: lapisan warna tambahan yang paling kecil dilebur ke warna terbesar.
    while len(layers) > MAX_ROLES:
        smallest = min(range(len(layers)), key=lambda index: layers[index][1].area)
        _, geom = layers.pop(smallest)
        largest = max(layers, key=lambda layer: layer[1].area)
        largest[1] = largest[1].union(geom)
    if sum(len(_polygons(geom)) for _, geom in layers) > MAX_PIECES:
        raise ValueError("Simbol terpecah menjadi terlalu banyak bagian lepas.")
    return [(name, geom) for name, geom in layers]


def _coords(ring) -> list[list[float]]:
    points = list(ring.coords)[:-1]
    return [[round(x * OUT_SCALE, 2), round(y * OUT_SCALE, 2)] for x, y in points]


def to_shapes(layers: list[tuple[str, BaseGeometry]]) -> list[dict]:
    """Bentuk komposisi (jenis poligon dengan lubang sejati) pada kanvas 1000 dari lapisan konstruksi."""
    result = []
    for role, geom in layers:
        for polygon in sorted(_polygons(geom), key=lambda item: -item.area):
            rings = [_coords(polygon.exterior)] + [_coords(ring) for ring in polygon.interiors]
            result.append({"jenis": "poligon", "warna": role, "bagian": "simbol", "tinta": True, "cincin": rings})
    return result


def metrics(layers: list[tuple[str, BaseGeometry]], unit: float) -> dict:
    """Ukuran kerajinan otomatis: jumlah bagian lepas, bagian lebih tipis dari setengah unit (hilang di ukuran kecil), dan
    kepadatan tinta."""
    whole = unary_union([geom for _, geom in layers])
    left, top, right, bottom = whole.bounds
    opened = whole.buffer(-0.25 * unit).buffer(0.25 * unit)
    return {"bagian": len(_polygons(whole)), "tipis": round(1 - opened.area / max(whole.area, 1e-9), 3),
            "kepadatan": round(whole.area / max((right - left) * (bottom - top), 1e-9), 3),
            "rasio": round((right - left) / max(bottom - top, 1e-9), 3)}


def construct(raw: dict, unit: float, font: str) -> tuple[list[dict], dict]:
    """Bentuk komposisi dan ukuran kerajinan dari satu sketsa konstruksi; galat ValueError bila sketsa tidak dapat dibangun."""
    try:
        layers = build(raw, unit, font)
    except ValueError:
        raise
    except Exception as error:  # noqa: BLE001
        raise ValueError(f"Sketsa tidak dapat dibangun: {error}") from None
    return to_shapes(layers), metrics(layers, unit)
