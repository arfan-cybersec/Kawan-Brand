import io

from PIL import Image, ImageChops, ImageDraw

from app.render.color import hex_to_rgb, rgb_to_hex


def load(png: bytes) -> Image.Image:
    return Image.open(io.BytesIO(png)).convert("RGBA")


def to_png(image: Image.Image) -> bytes:
    output = io.BytesIO()
    image.save(output, "PNG")
    return output.getvalue()


def remove_background(image: Image.Image, tolerance: int = 40) -> Image.Image:
    """Membuat latar yang terhubung dengan tepi gambar menjadi transparan."""
    rgba = image.convert("RGBA")
    if rgba.getchannel("A").getextrema()[0] < 250:
        return rgba
    rgb = rgba.convert("RGB")
    corners = [rgb.getpixel(p) for p in ((0, 0), (rgb.width - 1, 0), (0, rgb.height - 1), (rgb.width - 1, rgb.height - 1))]
    reference = max(set(corners), key=corners.count)
    difference = ImageChops.difference(rgb, Image.new("RGB", rgb.size, reference)).convert("L")
    foreground = difference.point(lambda v: 255 if v > tolerance else 0)
    # Piksel latar yang terhubung ke tepi dihapus; area terang di dalam simbol dipertahankan.
    mask = foreground.copy()
    marker = Image.new("L", (mask.width + 2, mask.height + 2), 0)
    marker.paste(mask, (1, 1))
    ImageDraw.floodfill(marker, (0, 0), 128, thresh=0)
    background = marker.crop((1, 1, mask.width + 1, mask.height + 1)).point(lambda v: 255 if v == 128 else 0)
    alpha = ImageChops.invert(background)
    rgba.putalpha(alpha)
    return rgba


def mono_from_raster(image: Image.Image, ink: str, threshold: int = 150) -> Image.Image:
    """Siluet satu warna: piksel gelap menjadi tinta, piksel terang menjadi transparan."""
    transparent = remove_background(image)
    gray = Image.new("RGBA", transparent.size, (255, 255, 255, 255))
    gray.alpha_composite(transparent)
    luminance = gray.convert("L")
    mask = luminance.point(lambda v: 255 if v < threshold else 0)
    alpha = ImageChops.multiply(mask, transparent.getchannel("A"))
    output = Image.new("RGBA", transparent.size, hex_to_rgb(ink) + (0,))
    output.putalpha(alpha)
    return output


def flatten(image: Image.Image, backdrop: tuple[int, int, int, int]) -> Image.Image:
    canvas = Image.new("RGBA", image.size, backdrop)
    canvas.alpha_composite(image.convert("RGBA"))
    return canvas


def _pixels(image: Image.Image) -> list:
    """Kompatibel dengan Pillow lama dan baru (getdata akan dihapus di Pillow 14)."""
    getter = getattr(image, "get_flattened_data", None) or image.getdata
    return list(getter())


def dominant_colors(image: Image.Image, count: int = 4) -> list[str]:
    """Warna dominan non-transparan, tanpa putih/hitam murni jika ada pilihan lain."""
    rgba = image.convert("RGBA")
    flat = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    flat.alpha_composite(rgba)
    small = flat.convert("RGB").resize((96, 96), Image.LANCZOS)
    alpha = rgba.resize((96, 96), Image.LANCZOS).getchannel("A")
    pixels = [p for p, a in zip(_pixels(small), _pixels(alpha)) if a > 128]
    if not pixels:
        return []
    palette = Image.new("RGB", (len(pixels), 1))
    palette.putdata(pixels)
    quantized = palette.quantize(colors=8, method=Image.Quantize.MEDIANCUT)
    counts = sorted(quantized.getcolors(), reverse=True)
    table = quantized.getpalette()
    found = []
    for _, index in counts:
        value = rgb_to_hex(*table[index * 3:index * 3 + 3])
        if value not in found:
            found.append(value)
    chromatic = [c for c in found if not (min(hex_to_rgb(c)) > 235 or max(hex_to_rgb(c)) < 20)]
    return (chromatic or found)[:count]
