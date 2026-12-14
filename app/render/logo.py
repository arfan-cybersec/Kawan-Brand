import io
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw

from app.render.color import hex_to_rgb, normalize_hex
from app.render.fonts import css_stack, load_font


def _num(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".")


def svg_text(spec: dict, background: str | None = None) -> str:
    """Membuat SVG dari spesifikasi logo. Semua teks pengguna di-escape."""
    width, height = spec["w"], spec["h"]
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{escape(spec.get("nama", "Logo"), {chr(34): "&quot;"})}">',
    ]
    if background:
        parts.append(f'<rect width="{width}" height="{height}" fill="{normalize_hex(background)}"/>')
    for element in spec["elements"]:
        fill = normalize_hex(element["fill"])
        kind = element["t"]
        if kind == "circle":
            parts.append(f'<circle cx="{_num(element["cx"])}" cy="{_num(element["cy"])}" '
                         f'r="{_num(element["r"])}" fill="{fill}"/>')
        elif kind == "rect":
            parts.append(f'<rect x="{_num(element["x"])}" y="{_num(element["y"])}" '
                         f'width="{_num(element["w"])}" height="{_num(element["h"])}" '
                         f'rx="{_num(element.get("rx", 0))}" fill="{fill}"/>')
        elif kind == "poly" and element.get("holes"):
            rings = [element["pts"], *element["holes"]]
            d = " ".join("M" + " L".join(f"{_num(x)} {_num(y)}" for x, y in ring) + " Z" for ring in rings)
            parts.append(f'<path d="{d}" fill-rule="evenodd" fill="{fill}"/>')
        elif kind == "poly":
            points = " ".join(f"{_num(x)},{_num(y)}" for x, y in element["pts"])
            parts.append(f'<polygon points="{points}" fill="{fill}"/>')
        elif kind == "text":
            weight = "700" if element.get("bold") else "400"
            anchor, spacing = element.get("anchor", "middle"), element.get("spacing", 0)
            # letter-spacing menambah jarak setelah setiap huruf termasuk yang terakhir, sehingga teks bertumpu tengah perlu digeser setengahnya.
            x = element["x"] + (spacing / 2 if anchor == "middle" else 0)
            tracking = f' letter-spacing="{_num(spacing)}"' if spacing else ""
            parts.append(
                f'<text x="{_num(x)}" y="{_num(element["y"])}" '
                f'font-family="{css_stack(element["family"])}" font-size="{_num(element["size"])}" '
                f'font-weight="{weight}"{tracking} text-anchor="{anchor}" '
                f'fill="{fill}">{escape(element["text"])}</text>'
            )
        else:
            raise ValueError("Jenis elemen logo tidak dikenal.")
    parts.append("</svg>")
    return "\n".join(parts)


def png_bytes(spec: dict, width: int, background: str | None = None) -> bytes:
    """Merender spesifikasi logo menjadi PNG dengan anti-aliasing supersampling."""
    return _to_png(render_image(spec, width, background))


def render_image(spec: dict, width: int, background: str | None = None) -> Image.Image:
    if not 16 <= width <= 4096:
        raise ValueError("Lebar PNG harus antara 16 dan 4096 piksel.")
    scale = width / spec["w"]
    factor = 4 if width <= 1024 else 2 if width <= 2048 else 1
    big = scale * factor
    canvas = Image.new("RGBA", (round(spec["w"] * big), round(spec["h"] * big)), (0, 0, 0, 0))
    if background:
        canvas.paste(hex_to_rgb(background) + (255,), (0, 0, canvas.width, canvas.height))
    draw = ImageDraw.Draw(canvas)
    for element in spec["elements"]:
        fill = hex_to_rgb(element["fill"]) + (255,)
        kind = element["t"]
        if kind == "circle":
            cx, cy, r = (element[k] * big for k in ("cx", "cy", "r"))
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)
        elif kind == "rect":
            x, y, w, h = (element[k] * big for k in ("x", "y", "w", "h"))
            radius = element.get("rx", 0) * big
            if radius > 0:
                draw.rounded_rectangle((x, y, x + w, y + h), radius=min(radius, w / 2, h / 2), fill=fill)
            else:
                draw.rectangle((x, y, x + w, y + h), fill=fill)
        elif kind == "poly" and element.get("holes"):
            _draw_holed(canvas, element, big, fill)
        elif kind == "poly":
            draw.polygon([(x * big, y * big) for x, y in element["pts"]], fill=fill)
        elif kind == "text":
            font = load_font(element["family"], bool(element.get("bold")), round(element["size"] * big))
            if element.get("spacing"):
                _draw_tracked(draw, element, font, big, fill)
            else:
                anchor = "ls" if element.get("anchor") == "start" else "ms"
                draw.text((element["x"] * big, element["y"] * big), element["text"],
                          font=font, fill=fill, anchor=anchor)
    return canvas.resize((round(spec["w"] * scale), round(spec["h"] * scale)), Image.LANCZOS) \
        if factor > 1 else canvas


def _draw_holed(canvas: Image.Image, element: dict, big: float, fill) -> None:
    """Poligon berlubang sejati: tepi luar lalu lubang digambar pada topeng, sehingga lubang menembus ke latar apa pun."""
    xs = [x for x, _ in element["pts"]]
    ys = [y for _, y in element["pts"]]
    left, top = max(int(min(xs) * big) - 2, 0), max(int(min(ys) * big) - 2, 0)
    right, bottom = min(int(max(xs) * big) + 3, canvas.width), min(int(max(ys) * big) + 3, canvas.height)
    if right <= left or bottom <= top:
        return
    mask = Image.new("L", (right - left, bottom - top), 0)
    pen = ImageDraw.Draw(mask)
    pen.polygon([(x * big - left, y * big - top) for x, y in element["pts"]], fill=255)
    for ring in element["holes"]:
        pen.polygon([(x * big - left, y * big - top) for x, y in ring], fill=0)
    canvas.paste(Image.new("RGBA", mask.size, fill), (left, top), mask)


def _draw_tracked(draw: ImageDraw.ImageDraw, element: dict, font, big: float, fill) -> None:
    """Teks berjarak huruf: tiap huruf digambar pada posisinya dalam teks utuh ditambah jarak.

    Posisi huruf adalah lebar awalan sampai huruf itu dikurangi lebar huruf itu sendiri, sehingga kerning dengan huruf
    sebelumnya (mis. AV) tetap terhitung seperti pada SVG."""
    text, spacing = element["text"], element["spacing"] * big
    start = element["x"] * big
    if element.get("anchor") != "start":
        start -= (font.getlength(text) + spacing * (len(text) - 1)) / 2
    for index, char in enumerate(text):
        offset = font.getlength(text[:index + 1]) - font.getlength(char)
        draw.text((start + offset + spacing * index, element["y"] * big), char, font=font, fill=fill, anchor="ls")


def _to_png(image: Image.Image) -> bytes:
    output = io.BytesIO()
    image.save(output, "PNG")
    return output.getvalue()


def mono(spec: dict, ink: str, paper: str) -> dict:
    """Versi satu warna: bagian 'paper' menjadi warna kertas, sisanya tinta."""
    elements = []
    for element in spec["elements"]:
        copy = dict(element)
        copy["fill"] = paper if element.get("mono") == "paper" else ink
        elements.append(copy)
    return {**spec, "elements": elements}


def texts(spec: dict) -> list[str]:
    return [element["text"] for element in spec["elements"] if element["t"] == "text"]


def fill_colors(spec: dict) -> list[str]:
    seen: list[str] = []
    for element in spec["elements"]:
        if element["fill"] not in seen:
            seen.append(element["fill"])
    return seen
