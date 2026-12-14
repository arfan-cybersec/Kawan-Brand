import colorsys
import math
import re


HEX = re.compile(r"^#[0-9a-fA-F]{6}$")

# Nama warna Indonesia/Inggris -> (hex rujukan, jenis). Jenis dipakai untuk menghindari warna.
NAMED_COLORS: dict[str, tuple[str, str]] = {
    "merah": ("#E53935", "hue"), "red": ("#E53935", "hue"),
    "oranye": ("#FB8C00", "hue"), "jingga": ("#FB8C00", "hue"), "orange": ("#FB8C00", "hue"),
    "kuning": ("#FDD835", "hue"), "yellow": ("#FDD835", "hue"),
    "hijau": ("#43A047", "hue"), "green": ("#43A047", "hue"),
    "biru": ("#1E88E5", "hue"), "blue": ("#1E88E5", "hue"),
    "ungu": ("#8E24AA", "hue"), "violet": ("#8E24AA", "hue"), "purple": ("#8E24AA", "hue"),
    "pink": ("#EC407A", "hue"), "merah muda": ("#EC407A", "hue"),
    "coklat": ("#6D4C41", "hue"), "cokelat": ("#6D4C41", "hue"), "brown": ("#6D4C41", "hue"),
    "emas": ("#C9A227", "hue"), "gold": ("#C9A227", "hue"),
    "hitam": ("#000000", "dark"), "black": ("#000000", "dark"),
    "putih": ("#FFFFFF", "light"), "white": ("#FFFFFF", "light"),
    "abu": ("#9E9E9E", "gray"), "abu-abu": ("#9E9E9E", "gray"), "gray": ("#9E9E9E", "gray"),
}


def normalize_hex(value: str) -> str:
    if not HEX.fullmatch(value):
        raise ValueError("Warna harus berformat #RRGGBB.")
    return value.upper()


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = normalize_hex(value)
    return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)


def rgb_to_hex(red: float, green: float, blue: float) -> str:
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, round(v))) for v in (red, green, blue)))


def hex_to_hsl(value: str) -> tuple[float, float, float]:
    r, g, b = (v / 255 for v in hex_to_rgb(value))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h * 360, s, l


def hsl_to_hex(hue: float, saturation: float, lightness: float) -> str:
    r, g, b = colorsys.hls_to_rgb((hue % 360) / 360, max(0, min(1, lightness)), max(0, min(1, saturation)))
    return rgb_to_hex(r * 255, g * 255, b * 255)


def rgb_to_cmyk(value: str) -> tuple[int, int, int, int]:
    """Konversi sederhana tanpa profil ICC; hasil cetak aktual dapat berbeda."""
    r, g, b = (v / 255 for v in hex_to_rgb(value))
    k = 1 - max(r, g, b)
    if k >= 1:
        return 0, 0, 0, 100
    return tuple(round(v * 100) for v in ((1 - r - k) / (1 - k), (1 - g - k) / (1 - k), (1 - b - k) / (1 - k), k))


def luminance(value: str) -> float:
    def channel(v: int) -> float:
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = hex_to_rgb(value)
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(first: str, second: str) -> float:
    a, b = sorted((luminance(first), luminance(second)), reverse=True)
    return round((a + 0.05) / (b + 0.05), 2)


def hue_distance(first: float, second: float) -> float:
    delta = abs(first - second) % 360
    return min(delta, 360 - delta)


def parse_avoided(names: list[str]) -> list[dict]:
    """Mengubah nama warna bebas dari pengguna menjadi aturan yang dapat diperiksa."""
    rules = []
    for raw in names:
        text = raw.strip().lower()
        for name, (reference, kind) in sorted(NAMED_COLORS.items(), key=lambda item: -len(item[0])):
            if re.search(rf"(?<![a-z]){re.escape(name)}(?![a-z])", text):
                hue = hex_to_hsl(reference)[0] if kind == "hue" else None
                rules.append({"nama": name, "jenis": kind, "hue": hue})
                break
    unique = {(rule["nama"]): rule for rule in rules}
    return list(unique.values())


def conflicts(value: str, rules: list[dict]) -> bool:
    hue, saturation, lightness = hex_to_hsl(value)
    for rule in rules:
        kind = rule["jenis"]
        if kind == "hue" and saturation > 0.25 and 0.12 < lightness < 0.88 \
                and hue_distance(hue, rule["hue"]) < 28:
            return True
        if kind == "dark" and lightness < 0.2:
            return True
        if kind == "light" and lightness > 0.92:
            return True
        if kind == "gray" and saturation < 0.18 and 0.25 < lightness < 0.8:
            return True
    return False


def avoid(value: str, rules: list[dict]) -> str:
    """Menggeser warna sampai tidak bertabrakan dengan warna yang dihindari."""
    if not rules or not conflicts(value, rules):
        return value
    hue, saturation, lightness = hex_to_hsl(value)
    for step in range(1, 13):
        for direction in (1, -1):
            candidate = hsl_to_hex(hue + direction * step * 15, max(saturation, 0.3), lightness)
            if not conflicts(candidate, rules):
                return candidate
    if any(rule["jenis"] == "dark" for rule in rules):
        return hsl_to_hex(hue, max(saturation, 0.45), 0.28)
    return hsl_to_hex(hue + 180, max(saturation, 0.4), 0.4)


MAX_WARM_SHIFT = 75.0


def warm_cool(value: str, direction: int, amount: float = 0.45) -> str:
    """Menggeser rona ke hangat (direction=1) atau sejuk (-1) melalui jalur terpendek.

    Pergeseran dibatasi (maksimum MAX_WARM_SHIFT * amount derajat, mis. 30 derajat untuk amount 0.4) agar warna merek
    tidak berpindah keluarga, misalnya biru tidak berubah menjadi hijau cerah hanya karena diminta "lebih hangat".
    """
    hue, saturation, lightness = hex_to_hsl(value)
    target = 28.0 if direction > 0 else 210.0
    delta = (target - hue + 180) % 360 - 180
    limit = MAX_WARM_SHIFT * amount
    return hsl_to_hex(hue + max(-limit, min(limit, delta * amount)), saturation, lightness)


def distance(first: str, second: str) -> float:
    a, b = hex_to_rgb(first), hex_to_rgb(second)
    mean = (a[0] + b[0]) / 2
    return math.sqrt((2 + mean / 256) * (a[0] - b[0]) ** 2 + 4 * (a[1] - b[1]) ** 2
                     + (2 + (255 - mean) / 256) * (a[2] - b[2]) ** 2)
