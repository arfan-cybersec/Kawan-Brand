from app.render import color


FONT_SETS = {
    "sans": ("Poppins", "sans-serif", "Inter", "sans-serif"),
    "serif": ("Playfair Display", "serif", "Lato", "sans-serif"),
    "rounded": ("Fredoka", "sans-serif", "Nunito", "sans-serif"),
    "display": ("Montserrat", "sans-serif", "Open Sans", "sans-serif"),
}
STYLE_FAMILY = {"minimalis": "sans", "playful": "rounded", "premium": "serif", "tradisional": "serif"}
HUE_NAMES = [(15, "Merah"), (40, "Jingga"), (65, "Kuning"), (90, "Hijau Limau"), (160, "Hijau"), (190, "Tosca"),
             (250, "Biru"), (290, "Ungu"), (335, "Merah Muda"), (361, "Merah")]
CHANNELS = ("primary", "secondary", "accent")
ROLE_ALIASES = {"utama": "primary", "pendukung": "secondary", "aksen": "accent", "gelap": "dark"}
MIN_LOGO_CONTRAST = 3.0


def _model_hex(value) -> str | None:
    if isinstance(value, dict):
        value = value.get("hex")
    text = str(value).strip().upper() if value is not None else ""
    return text if color.HEX.fullmatch(text) else None


def palette_from_model(raw, rules: list[dict], fallback: dict) -> dict:
    """Palet pilihan model bahasa. Warna yang valid dipakai, sisanya diambil dari palet aturan (fallback).

    Hasilnya tetap lewat penyesuaian warna yang dihindari, warna utama dijaga terbaca di atas latar putih,
    dan warna gelap dijaga cukup gelap untuk teks.
    """
    chosen = {}
    for key, value in (raw.items() if isinstance(raw, dict) else []):
        role = ROLE_ALIASES.get(str(key).strip().lower(), str(key).strip().lower())
        hex_value = _model_hex(value)
        if role in (*CHANNELS, "dark") and hex_value:
            chosen[role] = hex_value
    palette = adjust_palette({role: fallback[role] for role in (*CHANNELS, "dark")} | chosen, rules)
    hue, saturation, lightness = color.hex_to_hsl(palette["dark"])
    if lightness > 0.2:
        palette["dark"] = color.avoid(color.hsl_to_hex(hue, min(saturation, 0.5), 0.14), rules).upper()
    hue, saturation, lightness = color.hex_to_hsl(palette["primary"])
    for _ in range(12):
        if color.contrast_ratio(palette["primary"], "#FFFFFF") >= MIN_LOGO_CONTRAST:
            break
        lightness -= 0.04
        palette["primary"] = color.hsl_to_hex(hue, saturation, lightness).upper()
    palette["primary"] = color.avoid(palette["primary"], rules).upper()
    palette["light"] = fallback["light"]
    return palette


def adjust_palette(palette: dict, rules: list[dict], adjustments: dict | None = None) -> dict:
    """Menerapkan penyesuaian revisi pada palet merek sambil menghormati warna yang dihindari."""
    adjustments = adjustments or {}
    result = dict(palette)
    warmth = adjustments.get("warmth", 0)
    for role in CHANNELS:
        value = result[role]
        if warmth:
            value = color.warm_cool(value, 1 if warmth > 0 else -1, 0.4 * abs(warmth))
        hue, saturation, lightness = color.hex_to_hsl(value)
        shifted = color.hsl_to_hex(hue, saturation + adjustments.get("saturation", 0.0), lightness + adjustments.get("lightness", 0.0))
        result[role] = color.avoid(shifted, rules)
    result["dark"] = color.avoid(result["dark"], rules)
    return {role: value.upper() for role, value in result.items()}


def base_palette(style: str, hue: float, rules: list[dict]) -> dict:
    """Palet merek 5 peran (utama, pendukung, aksen, gelap, terang) untuk satu gaya dan rona dasar."""
    hsl = color.hsl_to_hex
    accent_hue = 46 if color.hue_distance(hue, 46) > 50 else (hue + 180) % 360
    if style == "minimalis":
        raw = {"primary": hsl(hue, .58, .42), "secondary": hsl(hue, .25, .55),
               "accent": hsl(hue + 35, .70, .55), "dark": hsl(hue, .30, .13)}
    elif style == "playful":
        raw = {"primary": hsl(hue, .85, .50), "secondary": hsl(hue + 35, .90, .60),
               "accent": hsl(accent_hue, .95, .58), "dark": hsl(hue, .45, .14)}
    elif style == "premium":
        raw = {"primary": hsl(hue, .35, .16), "secondary": hsl(hue, .30, .30),
               "accent": hsl(42, .62, .56), "dark": hsl(hue, .40, .10)}
    else:
        raw = {"primary": hsl(hue - 8, .55, .30), "secondary": hsl(hue, .40, .45),
               "accent": hsl(40, .70, .52), "dark": hsl(hue, .35, .12)}
    palette = adjust_palette(raw, rules)
    light_blocked = any(rule["jenis"] == "light" for rule in rules)
    palette["light"] = (hsl(hue, .30, .88) if light_blocked else "#FFFFFF").upper()
    return palette


def color_name(value: str) -> str:
    hue, saturation, lightness = color.hex_to_hsl(value)
    if saturation < 0.12:
        return "Hitam" if lightness < 0.2 else "Putih" if lightness > 0.9 else "Abu-abu"
    name = next(label for limit, label in HUE_NAMES if hue < limit)
    if name == "Jingga" and lightness < 0.35:
        name = "Cokelat"
    return name + (" Tua" if lightness < 0.28 else " Muda" if lightness > 0.72 else "")


def describe(role: str, value: str, label: str) -> dict:
    value = color.normalize_hex(value)
    return {"peran": role, "kegunaan": label, "nama": color_name(value), "hex": value,
            "rgb": list(color.hex_to_rgb(value)), "cmyk": list(color.rgb_to_cmyk(value))}


def font(role: str, name: str, kind: str) -> dict:
    return {"peran": role, "nama": name, "kategori": kind,
            "url": "https://fonts.google.com/specimen/" + name.replace(" ", "+"),
            "css": f"font-family: '{name}', {kind};"}


def color_system(base: dict, rules: list[dict], family: str) -> dict:
    """Palet 5 warna lengkap (HEX, RGB, CMYK), uji kontras, dan 2 font Google Fonts."""
    warnings = [f"Warna {role} ({base[role]}) mirip warna yang Anda hindari." for role in CHANNELS if color.conflicts(base[role], rules)]
    palette = [
        describe("primary", base["primary"], "Warna utama merek, tombol, dan elemen penting"),
        describe("secondary", base["secondary"], "Pendukung, latar bagian, dan ilustrasi"),
        describe("accent", base["accent"], "Aksen kecil, penanda, dan ajakan bertindak"),
        describe("dark", base["dark"], "Teks utama dan latar gelap"),
        describe("light", base["light"], "Latar terang dan ruang kosong"),
    ]
    hexes = {item["peran"]: item["hex"] for item in palette}
    pairs = [("light", "dark", "Teks gelap di atas latar terang"), ("primary", "light", "Teks terang di atas warna utama"),
             ("light", "primary", "Warna utama di atas latar terang"), ("dark", "accent", "Aksen di atas latar gelap"),
             ("accent", "dark", "Teks gelap di atas aksen"), ("secondary", "light", "Teks terang di atas warna pendukung")]
    contrast = []
    for background, text, label in pairs:
        ratio = color.contrast_ratio(hexes[background], hexes[text])
        contrast.append({"latar": hexes[background], "teks": hexes[text], "keterangan": label, "rasio": ratio,
                         "lulus_aa": ratio >= 4.5, "lulus_aa_teks_besar": ratio >= 3.0})
    for item in palette:
        on_light = color.contrast_ratio(item["hex"], hexes["light"])
        on_dark = color.contrast_ratio(item["hex"], hexes["dark"])
        item["teks_di_atasnya"] = "terang" if on_light >= on_dark else "gelap"
    heading, heading_kind, body, body_kind = FONT_SETS[family]
    return {
        "palet": palette, "kontras": contrast, "peringatan": warnings,
        "tipografi": [font("Judul", heading, heading_kind), font("Isi teks", body, body_kind)],
        "catatan": [
            "Konversi CMYK bersifat perkiraan tanpa profil warna ICC; minta bukti cetak sebelum produksi massal.",
            "Font berasal dari katalog Google Fonts. Periksa lisensi setiap font pada halaman font sebelum dipakai komersial.",
            "Teks pada logo dirender dari font sistem atau gambar model, sehingga tidak identik dengan font rekomendasi.",
        ],
    }
