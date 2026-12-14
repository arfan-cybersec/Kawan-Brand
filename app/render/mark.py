import math

from app.render import color
from app.render.color import normalize_hex
from app.render.fonts import FAMILIES, LOGO_FONTS, text_extent, text_width
from app.render.palette import MIN_LOGO_CONTRAST


MOTIFS = ("monogram", "leaf", "cup", "hex", "drop", "book", "spark", "mountain", "wave", "bowl", "house")
STYLES = {
    "minimalis": {"font": "sans", "bold": False, "case": "asis", "badge": None},
    "playful": {"font": "rounded", "bold": True, "case": "asis", "badge": "circle"},
    "premium": {"font": "serif", "bold": False, "case": "upper", "badge": "ring"},
    "tradisional": {"font": "serif", "bold": True, "case": "asis", "badge": "octagon"},
}
# Susunan logo: simbol di atas nama, simbol di kiri nama, segel yang memuat simbol dan nama, label panjang, nama besar bergaris hias,
# simbol di atas pita nama (ribbon), kotak ikon dan kotak nama berdampingan (blok), simbol di antara dua bagian nama (apit), label
# berbingkai dengan lencana di tepi atas (kartu), serta nama dua tingkat di samping simbol (tingkat).
LAYOUTS = ("stacked", "horizontal", "emblem", "plakat", "kata", "ribbon", "blok", "apit", "kartu", "tingkat")
BADGES = ("circle", "ring", "octagon", "square", "hex", "shield", "arch", "hexv", "pentagon", "diamond", "scallop")
# Susunan yang selalu membawa blok warna untuk nama, sehingga skema warnanya tidak pernah "duo".
CARRIER_LAYOUTS = ("plakat", "ribbon", "blok", "kartu")
# Wadah simbol pada logo ikon bila rancangan tanpa lencana: susunan yang berwadah memakai bentuk wadahnya sendiri.
ICON_HOLDERS = {"emblem": "circle", "plakat": "circle", "kartu": "circle", "blok": "square"}
# Susunan yang membuat bentuk wadahnya sendiri, sehingga pilihan lencana diabaikan (selalu tanpa lencana pada rancangan).
BADGELESS_LAYOUTS = ("plakat", "blok")
# Susunan yang membagi nama menurut kata dan baru bermakna bila nama terdiri dari dua kata atau lebih.
WORD_LAYOUTS = ("apit", "tingkat")
# Pembagian warna palet merek: lencana berwarna utama, gelap, atau aksen; lencana terang berbingkai; atau tanpa lencana (duo).
SCHEMES = ("primary", "dark", "light", "accent", "duo")
# Setengah lebar simbol relatif terhadap jari-jari lencana. Bentuk yang menyempit di sudutnya memerlukan simbol lebih kecil.
SYMBOL_FIT = {"pentagon": 0.46, "diamond": 0.38}
SYMBOL_FIT_DEFAULT = 0.56
# Jarak antarhuruf (dalam kali ukuran huruf) pada nama berhuruf kapital bila rancangan memintanya.
TRACK_WIDE = 0.12


def _rot(points, degrees):
    a = math.radians(degrees)
    return [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in points]


def _poly(points, role, detail=False):
    return {"k": "poly", "d": points, "r": role, "detail": detail}


def _circle(cx, cy, r, role, detail=False):
    return {"k": "circle", "d": (cx, cy, r), "r": role, "detail": detail}


def _rect(x, y, w, h, rx, role, detail=False):
    return {"k": "rect", "d": (x, y, w, h, rx), "r": role, "detail": detail}


def glyph(motif: str) -> list[dict]:
    """Bentuk simbol pada koordinat satuan [-1, 1]. Peran: main, sub, cut."""
    if motif == "leaf":
        upper = [(-1 + 2 * i / 14, -0.62 * math.sin(math.pi * i / 14)) for i in range(15)]
        lower = [(x, -y) for x, y in reversed(upper[1:-1])]
        rib = [(-0.85, -0.035), (0.85, -0.035), (0.85, 0.035), (-0.85, 0.035)]
        return [_poly(_rot(upper + lower, -40), "main"), _poly(_rot(rib, -40), "cut", True),
                _circle(-0.78, 0.82, 0.13, "sub", True)]
    if motif == "cup":
        return [
            _rect(-0.28, -0.88, 0.13, 0.42, 0.065, "sub", True), _rect(0.12, -0.88, 0.13, 0.42, 0.065, "sub", True),
            _poly([(-0.65, -0.28), (0.65, -0.28), (0.45, 0.88), (-0.45, 0.88)], "main"),
            _circle(0.72, 0.18, 0.28, "main"), _circle(0.72, 0.18, 0.13, "cut"),
        ]
    if motif == "hex":
        outer = [(math.cos(math.radians(60 * i)), math.sin(math.radians(60 * i))) for i in range(6)]
        inner = [(0.58 * x, 0.58 * y) for x, y in outer]
        return [_poly(outer, "main"), _poly(inner, "cut"), _circle(0, 0, 0.24, "sub")]
    if motif == "drop":
        arc = [(0.68 * math.sin(math.radians(p)), 0.3 - 0.68 * math.cos(math.radians(p)))
               for p in range(60, 301, 10)]
        return [_poly([(0, -1)] + arc, "main"), _circle(-0.26, 0.32, 0.13, "cut", True)]
    if motif == "book":
        left = [(-0.95, -0.6), (-0.05, -0.4), (-0.05, 0.72), (-0.95, 0.52)]
        right = [(0.95, -0.6), (0.05, -0.4), (0.05, 0.72), (0.95, 0.52)]
        return [_poly(left, "main"), _poly(right, "main"), _rect(-0.07, 0.5, 0.14, 0.48, 0.02, "sub"),
                _rect(-0.78, -0.16, 0.58, 0.07, 0.03, "cut", True), _rect(0.2, -0.16, 0.58, 0.07, 0.03, "cut", True),
                _rect(-0.78, 0.08, 0.58, 0.07, 0.03, "cut", True), _rect(0.2, 0.08, 0.58, 0.07, 0.03, "cut", True)]
    if motif == "spark":
        star = [((1 if i % 2 == 0 else 0.3) * math.sin(math.radians(45 * i)),
                 -(1 if i % 2 == 0 else 0.3) * math.cos(math.radians(45 * i))) for i in range(8)]
        return [_poly(star, "main"), _circle(0.72, -0.72, 0.14, "sub", True)]
    if motif == "mountain":
        return [_poly([(-1, 0.82), (-0.15, -0.85), (0.78, 0.82)], "main"),
                _poly([(0.1, 0.82), (0.62, -0.02), (1, 0.82)], "sub"),
                _poly([(-0.15, -0.85), (-0.4, -0.42), (-0.17, -0.52), (0.05, -0.4)], "cut", True),
                _circle(0.62, -0.62, 0.17, "sub", True)]
    if motif == "wave":
        bands = []
        for k, role in enumerate(("main", "main", "sub")):
            y0 = -0.52 + 0.52 * k
            top = [(-1 + 2 * i / 16, y0 + 0.2 * math.sin((-1 + 2 * i / 16) * math.pi * 1.5 + k * 0.9))
                   for i in range(17)]
            bands.append(_poly(top + [(x, y + 0.2) for x, y in reversed(top)], role))
        return bands
    if motif == "bowl":
        bowl = [(0.95 * math.cos(math.radians(a)), -0.15 + 0.95 * math.sin(math.radians(a))) for a in range(0, 181, 10)]
        return [_poly(bowl, "main"), _rect(-1, -0.3, 2, 0.15, 0.07, "sub"),
                _circle(-0.4, -0.64, 0.1, "sub", True), _circle(0, -0.82, 0.1, "sub", True),
                _circle(0.4, -0.64, 0.1, "sub", True)]
    if motif == "house":
        return [_poly([(-1, -0.04), (0, -0.92), (1, -0.04)], "main"), _rect(-0.72, -0.04, 1.44, 0.84, 0, "sub"),
                _rect(-0.17, 0.28, 0.34, 0.52, 0.04, "cut")]
    raise ValueError("Motif tidak dikenal.")


def _width(text, family, bold, size, track=0.0):
    """Lebar teks pada ukuran tertentu, termasuk jarak antarhuruf (track, dalam kali ukuran huruf)."""
    return text_width(text, family, bold, size) + track * size * max(len(text) - 1, 0)


def _fit_size(text, family, bold, max_size, max_width, track=0.0):
    width = _width(text, family, bold, max_size, track)
    return max_size if width <= max_width else max_size * max_width / width


def _display(name: str, case: str) -> str:
    return name.upper() if case == "upper" else name.lower() if case == "lower" else name


def _el(kind, data, fill, mono):
    return {"t": kind, "fill": normalize_hex(fill), "mono": mono, **data}


def _ngon(cx, cy, radius, sides, start):
    return [(cx + radius * math.cos(math.radians(start + 360 / sides * i)), cy + radius * math.sin(math.radians(start + 360 / sides * i)))
            for i in range(sides)]


def _curve(p0, p1, p2, steps=32):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / steps for i in range(1, steps + 1))]


def _outline(shape):
    """Siluet lencana bersudut/lengkung pada koordinat satuan (pusat 0,0). Lingkaran dan persegi memakai elemen bawaan."""
    if shape == "hex":
        return _ngon(0, 0, 1, 6, 0)
    if shape == "octagon":
        return _ngon(0, 0, 1, 8, 22.5)
    if shape == "shield":
        top = [(-0.86, -0.8)] + _curve((-0.86, -0.8), (0, -1.06), (0.86, -0.8))
        return top + [(0.86, 0.1)] + _curve((0.86, 0.1), (0.8, 0.64), (0, 1.0)) + _curve((0, 1.0), (-0.8, 0.64), (-0.86, 0.1))
    if shape == "arch":
        dome = [(0.8 * math.cos(math.radians(angle)), -0.15 + 0.8 * math.sin(math.radians(angle))) for angle in range(180, 361, 3)]
        return [(-0.8, 0.95)] + dome + [(0.8, 0.95)]
    if shape == "hexv":
        return _ngon(0, 0, 1, 6, 30)
    if shape == "pentagon":
        return _ngon(0, 0.095, 1, 5, -90)
    if shape == "diamond":
        return [(0, -1.06), (1.06, 0), (0, 1.06), (-1.06, 0)]
    if shape == "scallop":
        radii = [0.94 + 0.06 * math.cos(16 * angle) for angle in (2 * math.pi * step / 128 for step in range(128))]
        return [(radius * math.cos(2 * math.pi * step / 128), radius * math.sin(2 * math.pi * step / 128)) for step, radius in enumerate(radii)]
    raise ValueError("Bentuk lencana tidak dikenal.")


def _span(points, y):
    """Rentang x (kiri, kanan) poligon pada garis mendatar y, atau None bila garis itu tidak memotongnya."""
    crossings = []
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        if (y1 <= y < y2) or (y2 <= y < y1):
            crossings.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    return (min(crossings), max(crossings)) if crossings else None


def _inside_width(shape, half, dy):
    """Lebar bagian dalam lencana pada jarak dy dari pusatnya, untuk menentukan lebar teks yang aman di dalamnya."""
    if shape in {"circle", "ring"}:
        return 2 * math.sqrt(max(0.0, half * half - dy * dy))
    if shape == "square":
        return 2 * half * 0.9
    found = _span([(x * half, y * half) for x, y in _outline(shape)], dy)
    return found[1] - found[0] if found else 0.0


def _scheme_colors(scheme, shape, palette):
    """Peran warna untuk lencana dan simbol: fill (isi lencana), rim (bingkai luar), orn (hiasan), main/sub/cut (bentuk simbol),
    on (teks di atas lencana), outer (hiasan di luar lencana bila berbeda dari orn). Setiap peran berupa (warna, mono); mono
    menentukan warna pada versi hitam-putih."""
    light, dark, primary, accent = palette["light"], palette["dark"], palette["primary"], palette["accent"]
    ink, paper = "ink", "paper"
    if scheme == "legacy":
        base = dark if shape == "ring" else primary
        if shape:
            return {"fill": (base, ink), "rim": None, "orn": (accent, ink), "main": (light, paper), "sub": (accent, paper),
                    "cut": (base, ink), "on": (light, paper)}
        return {"fill": None, "rim": None, "orn": (accent, ink), "main": (primary, ink), "sub": (accent, ink),
                "cut": (light, paper), "on": (dark, ink)}
    if not shape or scheme == "duo":
        return _scheme_colors("legacy", None, palette)
    if scheme == "light":
        return {"fill": (light, paper), "rim": (primary, ink), "orn": None, "main": (primary, ink), "sub": (accent, ink),
                "cut": (light, paper), "on": (dark, ink)}
    if scheme == "accent" and max(color.contrast_ratio(dark, accent), color.contrast_ratio(light, accent)) >= 3:
        glyph_color = dark if color.contrast_ratio(dark, accent) >= color.contrast_ratio(light, accent) else light
        other = light if glyph_color == dark else dark
        # Hiasan di luar lencana berada di atas latar halaman yang terang, jadi tidak boleh memakai warna terang.
        return {"fill": (accent, ink), "rim": None, "orn": (other, ink), "main": (glyph_color, paper), "sub": (other, paper),
                "cut": (accent, ink), "on": (glyph_color, paper), "outer": (dark, ink)}
    base = dark if scheme == "dark" else primary
    main = light if color.contrast_ratio(light, base) >= 3 else dark
    sub = accent if color.contrast_ratio(accent, base) >= 1.8 else main
    return {"fill": (base, ink), "rim": None, "orn": (accent, ink), "main": (main, paper), "sub": (sub, paper),
            "cut": (base, ink), "on": (main, paper)}


def _badge(shape, cx, cy, half, colors, ornaments, dots=True):
    """Latar lencana (dan hiasan tepinya bila ornaments) sebagai elemen vektor. dots=False menghilangkan titik di luar segi delapan."""
    fill, rim, orn = colors["fill"], colors["rim"], colors["orn"]
    elements: list[dict] = []

    def layer(scale, pair):
        radius = half * scale
        if shape in {"circle", "ring"}:
            elements.append(_el("circle", {"cx": cx, "cy": cy, "r": radius}, *pair))
        elif shape == "square":
            side = radius * 0.9
            elements.append(_el("rect", {"x": cx - side, "y": cy - side, "w": 2 * side, "h": 2 * side, "rx": side * 0.26}, *pair))
        else:
            elements.append(_el("poly", {"pts": [(cx + x * radius, cy + y * radius) for x, y in _outline(shape)]}, *pair))

    if rim:
        layer(1.0, rim)
        layer(0.9, fill)
        return elements
    layer(1.0, fill)
    if ornaments and orn:
        outer = colors.get("outer", orn)
        if shape == "circle":
            elements.append(_el("circle", {"cx": cx + half * 0.86, "cy": cy - half * 0.86, "r": half * 0.17}, *outer))
        else:
            layer(0.93, orn)
            layer(0.87, fill)
        if shape == "octagon" and dots:
            for dx, dy in ((1.14, 0), (-1.14, 0), (0, 1.14), (0, -1.14)):
                elements.append(_el("circle", {"cx": cx + dx * half, "cy": cy + dy * half, "r": half * 0.07}, *outer))
    return elements


def _glyph(motif, shapes, cx, cy, scale, colors, simplify, initial, family):
    """Simbol (bentuk pustaka, bentuk rancangan model, atau huruf inisial) berpusat di (cx, cy) dengan setengah lebar `scale`."""
    elements: list[dict] = []
    if motif == "monogram" and not shapes:
        size = scale * 1.95
        # Huruf kapital bertanda (mis. É), berekor (mis. Q), atau font bertubuh tinggi lebih tinggi daripada yang diasumsikan rumus ini:
        # perkecil bila tintanya keluar dari kotak simbol. Huruf biasa tidak terpengaruh.
        up, down = text_extent(initial, family, True, 1.0)
        size = min(size, scale / max(up - 0.36, 0.36 + down, 0.01))
        elements.append(_el("text", {"x": cx, "y": cy + size * 0.36, "text": initial, "size": size, "family": family,
                                     "bold": True, "anchor": "middle"}, *colors["main"]))
        return elements
    for item in (shapes or glyph(motif)):
        if item["detail"] and simplify >= 1:
            continue
        pair = colors[item["r"]]
        if item["k"] == "poly":
            elements.append(_el("poly", {"pts": [(cx + x * scale, cy + y * scale) for x, y in item["d"]]}, *pair))
        elif item["k"] == "circle":
            x, y, r = item["d"]
            elements.append(_el("circle", {"cx": cx + x * scale, "cy": cy + y * scale, "r": r * scale}, *pair))
        else:
            x, y, w, h, rx = item["d"]
            elements.append(_el("rect", {"x": cx + x * scale, "y": cy + y * scale, "w": w * scale, "h": h * scale, "rx": rx * scale}, *pair))
    return elements


def _mark(motif, shape, scheme, palette, cx, cy, diameter, simplify, initial, family, shapes=None, room=None):
    """Lencana (bila ada) dengan simbol di tengahnya. simplify 2 menghapus lencana.

    room adalah jarak terjauh dari pusat yang masih ada di kanvas: titik hias segi delapan menjorok 1,21 kali jari-jari lencana
    dan dibuang bila tidak muat, agar tidak terpotong. Tanpa room (jalur lama) titik selalu digambar."""
    half = diameter / 2
    if simplify >= 2:
        shape = None
    colors = _scheme_colors(scheme, shape, palette)
    elements = _badge(shape, cx, cy, half, colors, simplify == 0, dots=room is None or half * 1.21 <= room) if shape else []
    scale = half * (SYMBOL_FIT.get(shape, SYMBOL_FIT_DEFAULT) if shape else 0.94)
    return elements + _glyph(motif, shapes, cx, cy, scale, colors, simplify, initial, family)


def _round(spec: dict) -> dict:
    for element in spec["elements"]:
        for key, value in list(element.items()):
            if isinstance(value, float):
                element[key] = round(value, 2)
        if "pts" in element:
            element["pts"] = [[round(x, 2), round(y, 2)] for x, y in element["pts"]]
    return spec


def _lines(display, family, bold, max_size, max_width, track=0.0):
    """Nama dalam satu atau dua baris sama besar. Dua baris dipakai hanya bila hurufnya bisa jauh lebih besar daripada satu baris."""
    single = _fit_size(display, family, bold, max_size, max_width, track)
    words = display.split()
    if len(words) < 2 or single >= max_size * 0.62:
        return [(display, single)]
    options = []
    for cut in range(1, len(words)):
        first, second = " ".join(words[:cut]), " ".join(words[cut:])
        if min(len(first), len(second)) >= 3:
            widest = max(_width(first, family, bold, max_size, track), _width(second, family, bold, max_size, track))
            options.append((widest, first, second))
    if not options:
        return [(display, single)]
    widest, first, second = min(options)
    size = min(max_size, max_size * max_width / widest)
    return [(first, size), (second, size)] if size >= single * 1.25 else [(display, single)]


def _text(text, x, y, size, family, bold, anchor, pair, track=0.0):
    data = {"x": x, "y": y, "text": text, "size": size, "family": family, "bold": bold, "anchor": anchor}
    if track:
        data["spacing"] = track * size
    return _el("text", data, *pair)


def _wordmark_lines(display, family, bold, max_size, two_line_size, max_width, track=0.0):
    """Nama untuk susunan yang ruang tulisnya sempit: satu baris selama hurufnya masih cukup besar, jika tidak dua baris sama besar.

    two_line_size membatasi ukuran huruf dua baris agar tinggi blok tulisan tetap muat di ruangnya. Nama satu kata tidak dipecah."""
    single = _fit_size(display, family, bold, max_size, max_width, track)
    if single >= max_size * 0.62:
        return [(display, single)]
    lines = _lines(display, family, bold, two_line_size, max_width, track)
    return lines if len(lines) == 2 else [(display, single)]


def _name_elements(lines, x, y_center, family, bold, anchor, pair, track=0.0):
    """Elemen teks untuk satu atau dua baris nama yang berpusat vertikal di y_center."""
    return [_text(text, x, y_center + (index - (len(lines) - 1) / 2) * size * 1.1 + size * 0.35, size, family, bold, anchor, pair, track)
            for index, (text, size) in enumerate(lines)]


def _resolve(scheme, shape):
    """Skema warna yang konsisten dengan ada tidaknya lencana."""
    if scheme == "legacy":
        return scheme
    if not shape:
        return "duo"
    return "primary" if scheme in (None, "duo") else scheme


def _emblem(display, motif, shape, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track=0.0):
    """Segel: satu lencana besar yang memuat simbol, garis pemisah, dan nama (satu atau dua baris) di dalamnya."""
    cx, cy, half = 450, 450, 380
    shape = shape or "circle"
    colors = _scheme_colors(_resolve(scheme, shape), shape, palette)
    elements = _badge(shape, cx, cy, half, colors, simplify == 0, dots=False)
    elements += _glyph(motif, shapes, cx, 318, half * 0.32 * min(mark_scale, 1.12), colors, simplify, initial, family)
    elements.append(_el("rect", {"x": cx - 80, "y": 476, "w": 160, "h": 6, "rx": 3}, *(colors["orn"] or colors["main"])))
    # Lebar teks aman: sempit di tepi atas atau bawah blok teks, dikurangi ruang untuk cincin hias di dalam lencana.
    width = 0.77 * min(_inside_width(shape, half, 515 - cy), _inside_width(shape, half, 685 - cy))
    lines = _lines(display, family, bold, 100, width, track)
    for index, (text, size) in enumerate(lines):
        center = 600 + (index - (len(lines) - 1) / 2) * size * 1.1
        elements.append(_text(text, cx, center + size * 0.35, size, family, bold, "middle", colors["on"], track))
    return 900, 900, elements


def _plakat(display, motif, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track=0.0):
    """Label memanjang berujung bulat: simbol di ujung kiri dan nama di sebelahnya, semuanya di atas satu latar berwarna."""
    colors = _scheme_colors(_resolve(scheme, "circle"), "circle", palette)
    left, right, text_x = 330, 100, 330
    lines = _wordmark_lines(display, family, bold, 150, 105, 1440 - left - right, track)
    pill = left + max(_width(text, family, bold, size, track) for text, size in lines) + right
    x0 = (1500 - pill) / 2
    elements = []
    if colors["rim"]:
        elements.append(_el("rect", {"x": x0, "y": 100, "w": pill, "h": 300, "rx": 150}, *colors["rim"]))
        elements.append(_el("rect", {"x": x0 + 14, "y": 114, "w": pill - 28, "h": 272, "rx": 136}, *colors["fill"]))
    else:
        elements.append(_el("rect", {"x": x0, "y": 100, "w": pill, "h": 300, "rx": 150}, *colors["fill"]))
    elements += _glyph(motif, shapes, x0 + 165, 250, 105 * min(mark_scale, 1.15), colors, simplify, initial, family)
    elements += _name_elements(lines, x0 + text_x, 250, family, bold, "start", colors["on"], track)
    return 1500, 500, elements


def _kata(display, motif, shape, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track=0.0):
    """Nama besar di tengah dengan garis hias di bawahnya yang mengapit simbol kecil."""
    lines = _wordmark_lines(display, family, bold, 220, 115, 1300, track)
    diameter = 130 * min(mark_scale, 1.2)
    # Simbol digambar lebih dulu agar huruf inisial monogram tetap menjadi teks pertama, seperti pada susunan lain.
    elements = _mark(motif, shape, scheme, palette, 750, 425, diameter, max(simplify, 1), initial, family, shapes)
    elements += _name_elements(lines, 750, 235 if len(lines) == 1 else 215, family, bold, "middle", (palette["dark"], "ink"), track)
    gap = diameter / 2 + 34
    widest = max(_width(text, family, bold, size, track) for text, size in lines)
    length = max(120, min(520, widest / 2 - gap - 30))
    for x in (750 - gap - length, 750 + gap):
        elements.append(_el("rect", {"x": x, "y": 422, "w": length, "h": 6, "rx": 3}, palette["primary"], "ink"))
    return 1500, 560, elements


def _tile(x, y, w, h, rx, pair):
    return _el("rect", {"x": x, "y": y, "w": w, "h": h, "rx": rx}, *pair)


def _band(x0, x1, y0, y1, notch):
    """Pita dengan dua ujung berlekuk V."""
    ym = (y0 + y1) / 2
    return [(x0, y0), (x1, y0), (x1 - notch, ym), (x1, y1), (x0, y1), (x0 + notch, ym)]


def _ribbon(display, motif, shape, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track=0.0):
    """Simbol (berlencana atau lepas) bertumpu pada pita berlekuk yang memuat nama; ujung pita menjulur di kedua sisi."""
    if simplify >= 2:
        shape = None
    d = 340 * min(mark_scale, 1.2)
    colors = _scheme_colors(_resolve(scheme, "circle"), "circle", palette)
    lines = _wordmark_lines(display, family, bold, 118, 84, 1000, track)
    band_h = max(150, sum(size for _, size in lines) * 1.1 + 64)
    band_w = max(max(_width(text, family, bold, size, track) for text, size in lines) + 170, d * 1.3)
    tail, margin = band_h * 0.6, 50
    width = band_w + 2 * tail + 2 * margin
    cx = width / 2
    # Lencana menumpang di atas pita; simbol lepas diberi sedikit jarak agar bagian bawahnya tidak tertutup.
    top = margin + d - (0.16 * d if shape else -0.05 * d)
    bottom, drop, notch = top + band_h, band_h * 0.22, band_h * 0.32
    left, right = cx - band_w / 2, cx + band_w / 2
    tails = colors.get("outer") or colors["orn"] or colors["rim"] or colors["fill"]
    elements = [_el("poly", {"pts": _band(left - tail, left + tail * 0.55, top + drop, bottom + drop, notch)}, *tails),
                _el("poly", {"pts": _band(right - tail * 0.55, right + tail, top + drop, bottom + drop, notch)}, *tails)]
    # Titik hias di bawah lencana segi delapan akan tertutup pita, jadi titik hias tidak digambar sama sekali.
    elements += _mark(motif, shape, _resolve(scheme, shape), palette, cx, margin + d / 2, d, simplify, initial, family, shapes, 0)
    if colors["rim"]:
        inset = 14
        elements.append(_el("poly", {"pts": _band(left, right, top, bottom, notch)}, *colors["rim"]))
        elements.append(_el("poly", {"pts": _band(left + inset, right - inset, top + inset, bottom - inset, notch)}, *colors["fill"]))
    else:
        elements.append(_el("poly", {"pts": _band(left, right, top, bottom, notch)}, *colors["fill"]))
    elements += _name_elements(lines, cx, (top + bottom) / 2, family, bold, "middle", colors["on"], track)
    return round(width), round(bottom + drop + margin), elements


def _blok(display, motif, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track=0.0):
    """Dua kotak berdampingan: kotak ikon berwarna dan kotak nama berwarna gelap (atau warna lain yang kontras bila kotak ikon sudah gelap)."""
    side = 300 * min(mark_scale, 1.15)
    scheme = _resolve(scheme, "square")
    colors = _scheme_colors(scheme, "square", palette)
    lines = _wordmark_lines(display, family, bold, 130, 92, 1150, track)
    margin, gap, pad = 40, 16, 80
    name_w = max(_width(text, family, bold, size, track) for text, size in lines) + 2 * pad
    height = side + 2 * margin
    # Kotak ikon adalah bagian tetap susunan ini, jadi penyederhanaan hanya membuang detail simbol (seperti pada label memanjang).
    elements = _mark(motif, "square", scheme, palette, margin + side / 2, height / 2, side / 0.9, min(simplify, 1), initial, family, shapes)
    # Kotak nama: warna gelap bila kotak ikon tidak gelap; selalu dipilih yang membuat teks terang terbaca.
    icon_fill = colors["fill"][0].upper()
    options = [palette["dark"], palette["primary"], palette["secondary"]]
    fill = next((option for option in options if option.upper() != icon_fill
                 and color.contrast_ratio(option, palette["light"]) >= MIN_LOGO_CONTRAST), palette["dark"])
    left = margin + side + gap
    elements.append(_tile(left, margin, name_w, side, side * 0.13, (fill, "ink")))
    elements += _name_elements(lines, left + name_w / 2, height / 2, family, bold, "middle", (palette["light"], "paper"), track)
    return round(margin * 2 + side + gap + name_w), round(height), elements


def _apit(display, motif, shape, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track=0.0):
    """Simbol di tengah dengan nama terbelah di kedua sisinya (kata-kata di kiri dan kanan dibagi seimbang)."""
    words = display.split()
    split = min(range(1, len(words)), key=lambda cut: abs(
        _width(" ".join(words[:cut]), family, bold, 100, track) - _width(" ".join(words[cut:]), family, bold, 100, track)))
    first, second = " ".join(words[:split]), " ".join(words[split:])
    d = 300 * min(mark_scale, 1.2)
    gap, margin = 50, 40
    size = min(170, 170 * (1500 - d - 2 * gap) / (_width(first, family, bold, 170, track) + _width(second, family, bold, 170, track)))
    first_w, second_w = _width(first, family, bold, size, track), _width(second, family, bold, size, track)
    height = max(d, size * 1.2) + 2 * margin
    cx, cy = margin + first_w + gap + d / 2, height / 2
    elements = _mark(motif, shape, _resolve(scheme, shape), palette, cx, cy, d, simplify, initial, family, shapes, min(cx, cy))
    ink = (palette["dark"], "ink")
    elements.append(_text(first, margin, cy + size * 0.35, size, family, bold, "start", ink, track))
    elements.append(_text(second, cx + d / 2 + gap, cy + size * 0.35, size, family, bold, "start", ink, track))
    return round(first_w + second_w + d + 2 * gap + 2 * margin), round(height), elements


def _kartu(display, motif, shape, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track=0.0):
    """Label berbingkai berwarna: nama di dalam bingkai, lencana simbol menumpang di tepi atasnya (simbol lepas berada di dalam bingkai)."""
    d = 250 * min(mark_scale, 1.2)
    scheme = _resolve(scheme, "square")
    colors = _scheme_colors(scheme, "square", palette)
    lines = _wordmark_lines(display, family, bold, 120, 86, 880, track)
    block = sum(size for _, size in lines) * 1.1
    margin = 40
    frame_w = max(max(_width(text, family, bold, size, track) for text, size in lines) + 190, d * 2.1)
    top_room = d / 2 + 40 if shape else d * 0.8 + 50
    frame_h = top_room + block + 80
    frame_y = margin + (d / 2 if shape else 0)
    cx = frame_w / 2 + margin
    if colors["rim"]:
        elements = [_tile(margin, frame_y, frame_w, frame_h, 40, colors["rim"]),
                    _tile(margin + 14, frame_y + 14, frame_w - 28, frame_h - 28, 28, colors["fill"])]
    else:
        elements = [_tile(margin, frame_y, frame_w, frame_h, 40, colors["fill"])]
        if colors["orn"]:
            elements += [_tile(margin + 18, frame_y + 18, frame_w - 36, frame_h - 36, 26, colors["orn"]),
                         _tile(margin + 22, frame_y + 22, frame_w - 44, frame_h - 44, 24, colors["fill"])]
    if shape:
        # Cincin berwarna kertas memotong bingkai di sekeliling lencana (warna terang palet, agar tetap sah bila putih dihindari);
        # lencana memakai skema kebalikan agar menonjol dari bingkai.
        elements.append(_el("circle", {"cx": cx, "cy": frame_y, "r": d / 2 + 16}, palette["light"], "paper"))
        elements += _mark(motif, shape, "primary" if scheme == "light" else "light", palette, cx, frame_y, d, simplify, initial, family,
                          shapes, frame_y)
    else:
        elements += _glyph(motif, shapes, cx, frame_y + 36 + d * 0.4, d * 0.4 * 0.94, colors, simplify, initial, family)
    elements += _name_elements(lines, cx, frame_y + top_room + block / 2, family, bold, "middle", colors["on"], track)
    return round(frame_w + 2 * margin), round(frame_y + frame_h + margin), elements


def _tingkat(display, motif, shape, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track=0.0):
    """Simbol di kiri; kata pertama kecil di atas dan kata-kata berikutnya besar di bawahnya (hierarki dua tingkat)."""
    words = display.split()
    top, bottom = words[0], " ".join(words[1:])
    d = 300 * min(mark_scale, 1.2)
    gap, margin = 48, 40
    big = min(190, 190 * 900 / max(_width(bottom, family, bold, 190, track), 1))
    small = min(big * 0.46, 0.46 * 190 * 900 / max(_width(top, family, bold, 190, track), 1))
    # Jarak antartingkat diukur dari tinta sebenarnya: font hias dan tulisan sambung punya sundulan dan ekor yang tinggi.
    small_up, small_down = text_extent(top, family, bold, small)
    big_up, big_down = text_extent(bottom, family, bold, big)
    small_up, big_up = max(small_up, 0.72 * small), max(big_up, 0.72 * big)
    space = 0.22 * small + 0.04 * big
    block = small_up + small_down + space + big_up + big_down
    text_w = max(_width(bottom, family, bold, big, track), _width(top, family, bold, small, track))
    height = max(d, block * 1.15) + 2 * margin
    cy = height / 2
    elements = _mark(motif, shape, _resolve(scheme, shape), palette, margin + d / 2, cy, d, simplify, initial, family, shapes, min(margin + d / 2, cy))
    left, first = margin + d + gap, cy - block / 2 + small_up
    # Kata pertama berwarna utama bila terbaca di atas kertas putih, jika tidak berwarna gelap seperti kata berikutnya.
    accent = palette["primary"] if color.contrast_ratio(palette["primary"], "#FFFFFF") >= MIN_LOGO_CONTRAST else palette["dark"]
    elements.append(_text(top, left, first, small, family, bold, "start", (accent, "ink"), track))
    elements.append(_text(bottom, left, first + small_down + space + big_up, big, family, bold, "start", (palette["dark"], "ink"), track))
    return round(margin * 2 + d + gap + text_w), round(height), elements


def build_logo(name: str, motif: str, style: str, palette: dict, layout: str = "stacked",
               variant: str = "penuh", adjustments: dict | None = None, glyph_shapes: list[dict] | None = None,
               design: dict | None = None) -> dict:
    """Membuat spesifikasi logo vektor. Varian: penuh, ikon, atau teks.

    glyph_shapes adalah simbol rancangan model bahasa (lihat glyph_ai); bila revisi meminta simbol pustaka tertentu
    (adjustments["motif"]), simbol pustaka itu yang dipakai. design adalah rancangan konsep (komposisi, lencana, skema, motif
    pustaka cadangan); tanpa design logo tergambar seperti sebelumnya: susunan dan lencana mengikuti gaya.
    """
    adjustments = adjustments or {}
    designed = bool(design)
    design = design or {}
    config = STYLES[style]
    shapes = None if adjustments.get("motif") else glyph_shapes
    motif = adjustments.get("motif") or design.get("motif") or motif
    layout = adjustments.get("layout") or design.get("komposisi") or layout
    if layout not in LAYOUTS:
        layout = "stacked"
    # Susunan yang membagi nama menurut kata tidak berarti untuk nama satu kata; logonya tetap digambar dengan susunan bersusun.
    if layout in WORD_LAYOUTS and len(name.split()) < 2:
        layout = "stacked"
    family = adjustments.get("font") or design.get("huruf") or config["font"]
    if family not in FAMILIES:
        family = config["font"]
    bold = False if family in LOGO_FONTS else config["bold"] or family in {"display", "rounded"}
    case = adjustments.get("case") or design.get("kapital") or config["case"]
    simplify = int(adjustments.get("simplify", 0))
    mark_scale = float(adjustments.get("mark_scale", 1.0))
    display = _display(name, case)
    # Jarak huruf lebar hanya pada nama berhuruf kapital (atau font yang bentuknya sudah kapital), dan hanya pada rancangan khusus.
    capitals = display.isupper() or bool(LOGO_FONTS.get(family, {}).get("kapital"))
    track = TRACK_WIDE if designed and design.get("jarak") == "lebar" and capitals else 0.0
    initial = (name.strip()[:1] or "A").upper()
    dark = palette["dark"]
    wanted = adjustments.get("badge") or design.get("lencana")
    shape = config["badge"] if wanted is None else None if wanted == "none" else wanted
    if shape is not None and shape not in BADGES:
        shape = config["badge"]
    # Susunan yang membuat wadahnya sendiri tidak memakai lencana; logo ikonnya pun memakai wadah susunan itu, bukan lencana dari revisi.
    if designed and layout in BADGELESS_LAYOUTS:
        shape = None
    scheme = design.get("skema", "primary") if design else "legacy"
    if scheme not in (*SCHEMES, "legacy"):
        scheme = "primary"

    def wordmark(x, y_center, max_size, max_width, anchor):
        size = _fit_size(display, family, bold, max_size, max_width)
        return {"t": "text", "x": x, "y": y_center + size * 0.35, "text": display, "size": size,
                "family": family, "bold": bold, "anchor": anchor, "fill": normalize_hex(dark), "mono": "ink"}

    def sized(draw):
        return dict(zip(("w", "h", "elements"), draw))

    if variant == "ikon":
        diameter = min(470 * mark_scale, 500)
        holder = shape or ICON_HOLDERS.get(layout)
        spec = {"w": 600, "h": 600, "elements": _mark(
            motif, holder, _resolve(scheme, holder), palette, 300, 300, diameter, simplify, initial, family, shapes, 298 if designed else None)}
    elif variant == "teks":
        spec = {"w": 1200, "h": 360, "elements": [wordmark(600, 180, 200, 1050, "middle")]}
    elif layout == "emblem":
        spec = sized(_emblem(display, motif, shape, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track))
    elif layout == "plakat":
        spec = sized(_plakat(display, motif, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track))
    elif layout == "kata":
        spec = sized(_kata(display, motif, shape, _resolve(scheme, shape), palette, simplify, initial, family, bold, shapes, mark_scale, track))
    elif layout == "ribbon":
        spec = sized(_ribbon(display, motif, shape, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track))
    elif layout == "blok":
        spec = sized(_blok(display, motif, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track))
    elif layout == "apit":
        spec = sized(_apit(display, motif, shape, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track))
    elif layout == "kartu":
        spec = sized(_kartu(display, motif, shape, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track))
    elif layout == "tingkat":
        spec = sized(_tingkat(display, motif, shape, scheme, palette, simplify, initial, family, bold, shapes, mark_scale, track))
    elif layout == "horizontal":
        diameter = 340 * mark_scale
        elements = _mark(motif, shape, _resolve(scheme, shape), palette, 260, 250, diameter, simplify, initial, family, shapes,
                         248 if designed else None)
        if designed:
            lines = _wordmark_lines(display, family, bold, 190, 130, 900, track)
            elements += _name_elements(lines, 520, 250, family, bold, "start", (dark, "ink"), track)
        else:
            elements.append(wordmark(520, 250, 190, 900, "start"))
        spec = {"w": 1500, "h": 500, "elements": elements}
    else:
        diameter = 400 * mark_scale
        elements = _mark(motif, shape, _resolve(scheme, shape), palette, 450, 330, diameter, simplify, initial, family, shapes,
                         328 if designed else None)
        if designed:
            lines = _wordmark_lines(display, family, bold, 150, 125, 780, track)
            elements += _name_elements(lines, 450, 690, family, bold, "middle", (dark, "ink"), track)
        else:
            elements.append(wordmark(450, 690, 150, 780, "middle"))
        spec = {"w": 900, "h": 900, "elements": elements}
    spec.update({"nama": name, "varian": variant})
    return _round(spec)
