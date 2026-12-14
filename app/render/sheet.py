import io

from PIL import Image, ImageDraw

from app.render.fonts import load_font

TILE = 480
COLUMNS = 2
HEADER = 56


def contact_sheet(tiles: list[tuple[str, bytes]]) -> bytes:
    """Lembar kontak berlabel (dua kolom, alas putih): beberapa gambar logo dalam satu PNG agar model melihat semua konsep sekaligus."""
    rows = max(1, (len(tiles) + COLUMNS - 1) // COLUMNS)
    sheet = Image.new("RGB", (COLUMNS * TILE, rows * TILE), "white")
    draw = ImageDraw.Draw(sheet)
    font = load_font("sans", True, 28)
    for index, (label, data) in enumerate(tiles):
        x, y = (index % COLUMNS) * TILE, (index // COLUMNS) * TILE
        logo = Image.open(io.BytesIO(data)).convert("RGBA")
        logo.thumbnail((TILE - 40, TILE - HEADER - 24))
        backdrop = Image.new("RGBA", logo.size, "white")
        backdrop.alpha_composite(logo)
        sheet.paste(backdrop.convert("RGB"), (x + (TILE - logo.width) // 2, y + HEADER + (TILE - HEADER - logo.height) // 2))
        draw.rectangle((x, y, x + TILE - 1, y + TILE - 1), outline=(205, 210, 220))
        draw.text((x + 16, y + 12), label, fill=(70, 80, 100), font=font)
    buffer = io.BytesIO()
    sheet.save(buffer, "PNG")
    return buffer.getvalue()
