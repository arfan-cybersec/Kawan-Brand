"""Modul Mockup: render realistis logo terpilih pada media yang sesuai jenis usaha (kaos, cup, kotak kue, tas belanja,
pouch, atau neon box), ditambah postingan Instagram di ponsel dan kartu nama.

Adegan dibangun prosedural (tanpa foto atau model gambar) sehingga hasilnya tetap dan dapat diuji: cahaya dihitung di
ruang warna linear dari bentuk benda, logo mengikuti lipatan kain, lengkung gelas, dan bidang kotak dalam perspektif, lalu
ditambah bayangan, tekstur bahan, dan derau kamera.
"""
import io
import math
import re

import numpy as np
from PIL import Image, ImageDraw

from app.agents.base import Context, brand_name
from app.models import slug
from app.render import color
from app.render.fonts import load_font
from app.render.kit import LogoKit

SS = 2
GAMMA = 2.2
# Tabel konversi sRGB <-> linear (lebih cepat daripada pangkat per piksel).
DECODE = (np.arange(256, dtype=np.float32) / 255) ** GAMMA
ENCODE = np.linspace(0, 1, 4097, dtype=np.float32) ** (1 / GAMMA) * 255
# Arah datang cahaya utama untuk benda yang difoto dari atas: kiri atas, sedikit condong.
_NORM = math.sqrt(0.5 ** 2 + 0.62 ** 2 + 0.6 ** 2)
LIGHT = (-0.5 / _NORM, -0.62 / _NORM, 0.6 / _NORM)


# ---------- Dasar render (warna linear) ----------
def lin(value: str) -> np.ndarray:
    return DECODE[np.asarray(color.hex_to_rgb(value))]


def encode(rgb: np.ndarray) -> np.ndarray:
    """Linear (0..1) -> sRGB (0..255, float)."""
    return ENCODE[np.rint(np.clip(rgb, 0, 1) * 4096).astype(np.int32)]


def to_linear(image: Image.Image) -> tuple[np.ndarray, np.ndarray]:
    data = np.asarray(image.convert("RGBA"))
    return DECODE[data[..., :3]], data[..., 3].astype(np.float32) / 255


def to_image(rgb: np.ndarray, alpha: np.ndarray) -> Image.Image:
    data = np.dstack((encode(rgb), np.clip(alpha, 0, 1) * 255))
    return Image.fromarray(np.rint(data).astype(np.uint8), "RGBA")


def premultiplied(image: Image.Image) -> np.ndarray:
    rgb, alpha = to_linear(image)
    return np.dstack((rgb * alpha[..., None], alpha))


def turn(image: Image.Image, angle: float, reduce: int = 1) -> Image.Image:
    """Memutar searah jarum jam (alpha dikalikan dahulu agar tepi tidak bergaris gelap), lalu memperkecil."""
    image = image.convert("RGBa").rotate(-angle, Image.BILINEAR if reduce > 1 else Image.BICUBIC, expand=True)
    return (image.reduce(reduce) if reduce > 1 else image).convert("RGBA")


def bounds(selection: np.ndarray) -> tuple[slice, slice]:
    """Jendela terkecil yang memuat semua nilai True."""
    rows, cols = np.flatnonzero(selection.any(axis=1)), np.flatnonzero(selection.any(axis=0))
    if not rows.size:
        return slice(0, 0), slice(0, 0)
    return slice(rows[0], rows[-1] + 1), slice(cols[0], cols[-1] + 1)


def smoothstep(edge0: float, edge1: float, values: np.ndarray) -> np.ndarray:
    t = np.clip((values - edge0) / (edge1 - edge0), 0, 1)
    return t * t * (3 - 2 * t)


def noise(rng: np.random.Generator, shape: tuple[int, int], scale: float) -> np.ndarray:
    """Derau halus (rata-rata 0, simpangan 1) dengan butir sekitar `scale` piksel."""
    if scale <= 1:
        return rng.standard_normal(shape, dtype=np.float32)
    grid = rng.standard_normal((int(shape[0] / scale) + 4, int(shape[1] / scale) + 4), dtype=np.float32)
    size = (math.ceil(grid.shape[1] * scale), math.ceil(grid.shape[0] * scale))
    field = np.asarray(Image.fromarray(grid).resize(size, Image.BICUBIC))[:shape[0], :shape[1]]
    return (field - field.mean()) / (field.std() + 1e-6)


def blur(values: np.ndarray, radius: float) -> np.ndarray:
    """Perkiraan blur Gaussian (tiga kali blur kotak) untuk larik 2D; radius besar dikerjakan pada resolusi kecil."""
    if radius >= 8:
        factor = min(8, int(radius // 4))
        h, w = values.shape
        small = Image.fromarray(values.astype(np.float32)).resize((max(1, w // factor), max(1, h // factor)), Image.BOX)
        return np.asarray(Image.fromarray(blur(np.asarray(small), radius / factor)).resize((w, h), Image.BILINEAR))
    r = int(round(radius))
    if r < 1:
        return values
    out, n = values.astype(np.float32), 2 * r + 1
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (r + 1, r)
        for _ in range(3):
            total = np.cumsum(np.pad(out, pad, mode="edge"), axis=axis)
            out = (total[n:] - total[:-n]) / n if axis == 0 else (total[:, n:] - total[:, :-n]) / n
    return out.astype(np.float32)


def shift(values: np.ndarray, dx: int, dy: int) -> np.ndarray:
    out = np.zeros_like(values)
    h, w = values.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = values[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return out


def mask(size, polygons=(), ellipses=(), lines=(), width=1.0, offset=(0, 0)) -> np.ndarray:
    """Masker anti-alias (0..1) dari poligon, elips, dan garis; semua koordinat dikurangi `offset`."""
    ox, oy = offset
    image = Image.new("L", (size[0] * SS, size[1] * SS), 0)
    draw = ImageDraw.Draw(image)
    scaled = lambda points: [((x - ox) * SS, (y - oy) * SS) for x, y in points]
    for points in polygons:
        draw.polygon(scaled(points), fill=255)
    for x0, y0, x1, y1 in ellipses:
        draw.ellipse(scaled([(x0, y0), (x1, y1)]), fill=255)
    for points in lines:
        draw.line(scaled(points), fill=255, width=max(1, round(width * SS)), joint="curve")
    return np.asarray(image.reduce(SS), np.float32) / 255


def relief(height: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Cahaya difus relatif (bidang datar = 1) dan komponen normal tegak dari peta ketinggian."""
    gy, gx = np.gradient(height)
    up = 1 / np.sqrt(gx * gx + gy * gy + 1)
    return (LIGHT[2] - gx * LIGHT[0] - gy * LIGHT[1]) * up / LIGHT[2], up


def sample(source: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Sampel bilinear dari larik (h, w, c); di luar gambar bernilai 0."""
    h, w = source.shape[:2]
    padded = np.pad(source, ((1, 1), (1, 1), (0, 0)))
    x0, y0 = np.floor(x), np.floor(y)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    x0, y0 = x0.astype(np.int64), y0.astype(np.int64)
    xa, xb = np.clip(x0 + 1, 0, w + 1), np.clip(x0 + 2, 0, w + 1)
    ya, yb = np.clip(y0 + 1, 0, h + 1), np.clip(y0 + 2, 0, h + 1)
    return ((padded[ya, xa] * (1 - fx) + padded[ya, xb] * fx) * (1 - fy)
            + (padded[yb, xa] * (1 - fx) + padded[yb, xb] * fx) * fy)


def bezier(start, control, end, steps=16) -> list[tuple[float, float]]:
    """Titik kurva kuadratik sesudah `start` sampai `end`."""
    return [((1 - t) ** 2 * start[0] + 2 * (1 - t) * t * control[0] + t * t * end[0],
             (1 - t) ** 2 * start[1] + 2 * (1 - t) * t * control[1] + t * t * end[1])
            for t in (i / steps for i in range(1, steps + 1))]


def arc(rx, ry, top, steps=32) -> list[tuple[float, float]]:
    """Busur bawah elips dari kiri ke kanan: x = rx sin t, y = top + ry cos t."""
    return [(rx * math.sin(t), top + ry * math.cos(t)) for t in (math.pi * (i / steps - 0.5) for i in range(steps + 1))]


def dashed(points, dash=3.0, gap=2.2) -> list[list[tuple[float, float]]]:
    """Memecah polyline menjadi potongan jahitan."""
    pieces, current, travelled = [], [], 0.0
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, round(length / 0.5))
        for i in range(steps):
            if travelled % (dash + gap) < dash:
                current.append((x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps))
            elif current:
                pieces.append(current)
                current = []
            travelled += length / steps
    return [piece for piece in pieces + [current] if len(piece) > 1]


def surface(rng, size, base, mottle=0.05, grain=0.02, pores=0.0) -> np.ndarray:
    """Permukaan meja atau beton: belang lembut, butiran halus, dan pori kecil."""
    w, h = size
    small = (h // 12 + 4, w // 12 + 4)
    octaves = 0.6 * noise(rng, small, 20) + 0.3 * noise(rng, small, 5.3) + 0.15 * noise(rng, small, 1)
    mottled = np.asarray(Image.fromarray(octaves).resize((small[1] * 12, small[0] * 12), Image.BICUBIC))[:h, :w]
    tone = 1 + mottle * mottled + grain * noise(rng, (h, w), 1)
    if pores:
        count = int(h * w * 0.0015)
        ys, xs = rng.integers(1, h - 1, count), rng.integers(1, w - 1, count)
        for dy, dx, weight in ((0, 0, 0.4), (0, 1, 0.15), (1, 0, 0.15), (0, -1, 0.1), (-1, 0, 0.1)):
            np.subtract.at(tone, (ys + dy, xs + dx), pores * weight)
    return lin(base) * tone[..., None]


def studio(rng, size, horizon, wall, floor) -> np.ndarray:
    """Latar studio tanpa sudut (dinding melengkung ke lantai) dengan sorotan lembut di belakang benda."""
    w, h = size
    y = np.arange(h, dtype=np.float32)[:, None] + 0.5
    x = np.arange(w, dtype=np.float32)[None, :] + 0.5
    t = (1 / (1 + np.exp(-(y - horizon) / 80)))[..., None]
    base = lin(wall) * (1 - t) + lin(floor) * t
    glow = 1 + 0.25 * np.exp(-(((x - w / 2) / (0.45 * w)) ** 2 + ((y - horizon) / (0.6 * h)) ** 2))
    return base * (glow * (1 + 0.015 * noise(rng, (h, w), 150) + 0.006 * noise(rng, (h, w), 1)))[..., None]


class Scene:
    """Kanvas berwarna linear: latar, bayangan, dan benda ditumpuk, lalu diberi efek kamera saat disimpan."""

    def __init__(self, rgb: np.ndarray, seed: int):
        self.rgb = rgb.astype(np.float32)
        self.h, self.w = rgb.shape[:2]
        self.rng = np.random.default_rng(seed)

    def paint(self, origin: tuple[int, int], rgb: np.ndarray, alpha: np.ndarray) -> None:
        rows, cols = bounds(alpha > 0)
        x0, y0 = origin[0] + cols.start, origin[1] + rows.start
        a = alpha[rows, cols, None]
        region = self.rgb[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
        region[...] = region * (1 - a) + rgb[rows, cols] * a

    def place(self, image: Image.Image, center, shadows=(), grain=0.0) -> tuple[np.ndarray, tuple[slice, slice]]:
        """Menaruh gambar RGBA berpusat di `center` beserta bayangannya; mengembalikan alpha di jendela sekitarnya."""
        rgb, alpha = to_linear(image)
        if grain:
            rgb *= (1 + grain * noise(self.rng, alpha.shape, 1))[..., None]
        x0, y0 = round(center[0] - image.width / 2), round(center[1] - image.height / 2)
        pad = int(max([abs(dx) + abs(dy) + 3 * radius + 2 for dx, dy, radius, _ in shadows], default=2))
        bx0, by0 = max(0, x0 - pad), max(0, y0 - pad)
        window = (slice(by0, min(self.h, y0 + image.height + pad)), slice(bx0, min(self.w, x0 + image.width + pad)))
        local = np.zeros((window[0].stop - by0, window[1].stop - bx0), np.float32)
        local[y0 - by0:y0 - by0 + image.height, x0 - bx0:x0 - bx0 + image.width] = alpha
        for dx, dy, radius, strength in shadows:
            self.rgb[window] *= (1 - strength * blur(shift(local, dx, dy), radius))[..., None]
        self.paint((x0, y0), rgb, alpha)
        return local, window

    def edges(self, alpha: np.ndarray, window: tuple[slice, slice], light=0.12, dark=0.3) -> None:
        """Tebal kertas: tepi kiri atas tersorot, tepi kanan bawah gelap."""
        top_left = np.clip(alpha - shift(alpha, 1, 1), 0, 1)
        self.rgb[window] *= (1 + light * top_left - dark * np.clip(alpha - shift(alpha, -1, -1), 0, 1))[..., None]

    def png(self, falloff=0.12, vignette=0.3, grain=1.5) -> bytes:
        y = (np.arange(self.h, dtype=np.float32)[:, None] + 0.5) / self.h
        x = (np.arange(self.w, dtype=np.float32)[None, :] + 0.5) / self.w
        light = (1 + falloff * (0.5 - 0.6 * x - 0.4 * y)) * (1 - vignette * (2 * ((x - 0.5) ** 2 + (y - 0.5) ** 2)) ** 1.5)
        pixels = np.rint(encode(self.rgb * light[..., None])).astype(np.int16)
        pixels += np.rint(grain * self.rng.standard_normal((self.h, self.w, 1), dtype=np.float32)).astype(np.int16)
        output = io.BytesIO()
        Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8), "RGB").save(output, "PNG", compress_level=3)
        return output.getvalue()


class Logos:
    """Logo terpilih dirender sekali per versi, lalu diskalakan ke kotak yang diminta."""

    def __init__(self, kit: LogoKit):
        self.kit, self.cache = kit, {}

    def fit(self, variant: str, box, treatment: str = "warna", backdrop: str = "#FFFFFF") -> Image.Image:
        # Latar hanya memengaruhi versi putih (warna lubang), jadi versi lain cukup dirender sekali.
        key = (variant, treatment, backdrop if treatment == "putih" else "")
        if key not in self.cache:
            self.cache[key] = self.kit.get(variant, 1024, treatment, backdrop).convert("RGBa")
        image = self.cache[key]
        ratio = min(box[0] / image.width, box[1] / image.height)
        size = (max(1, round(image.width * ratio)), max(1, round(image.height * ratio)))
        return image.resize(size, Image.LANCZOS).convert("RGBA")


# ---------- Kaos (flat lay) ----------
# Separuh kanan kaos: (titik akhir, titik kendali) kurva dari leher (76, 0). Satuan piksel, y ke bawah.
SHIRT_SIDE = [((188, 24), (130, 8)), ((332, 116), (262, 62)), ((258, 240), (301, 176)),
              ((214, 196), (234, 224)), ((224, 600), (208, 400)), ((0, 606), (112, 608))]
# (awal, akhir, lebar, tinggi) lipatan kain.
SHIRT_FOLDS = [((-205, 215), (-30, 410), 30, 8.0), ((210, 225), (60, 390), 24, 6.0), ((-160, 470), (170, 505), 38, -6.0),
               ((-200, 548), (175, 566), 18, 4.0), ((-305, 138), (-212, 208), 13, 4.0), ((212, 92), (305, 152), 13, 3.4),
               ((-40, 110), (25, 330), 46, 2.4), ((120, 420), (205, 585), 20, 3.0)]


def ridge(u, v, start, end, width, amount):
    (x0, y0), (x1, y1) = start, end
    dx, dy = x1 - x0, y1 - y0
    t = np.clip(((u - x0) * dx + (v - y0) * dy) / (dx * dx + dy * dy), 0, 1)
    return amount * np.sin(np.pi * t) * np.exp(-((x0 + t * dx - u) ** 2 + (y0 + t * dy - v) ** 2) / (width * width))


def shirt(logos: Logos, fabric: str, treatment: str, label: str, rng, mirror: bool) -> Image.Image:
    """Kaos dibentangkan dalam bingkai lokal; (0, 0) adalah tengah garis leher belakang."""
    margin = 16
    size, offset = (664 + 2 * margin, 606 + 2 * margin), (-332 - margin, -margin)
    shape = (size[1], size[0])
    side = [(76.0, 0.0)]
    for end, control in SHIRT_SIDE:
        side += bezier(side[-1], control, end)
    outline = side + [(-x, y) for x, y in reversed(side[:-1])] + arc(76, 12, 0)[1:-1]
    body = mask(size, [outline], offset=offset)
    hole = mask(size, [arc(60, 62, 8) + arc(60, 18, 8)[::-1]], offset=offset)
    collar = mask(size, [arc(76, 12, 0) + arc(60, 18, 8)[::-1]], offset=offset)
    rib = mask(size, [arc(76, 86, 0) + arc(60, 62, 8)[::-1]], offset=offset)
    tag = mask(size, [[(-11, 32), (11, 32), (11, 42), (-11, 42)]], offset=offset)
    mirrored = lambda line: [(-x, y) for x, y in line]
    seams = [[(76, 0), (188, 24)], [(188, 24)] + bezier((188, 24), (176, 118), (214, 196)),
             bezier((221, 580), (112, 588), (0, 586)), [(318.5, 107.4), (244.5, 231.4)]]
    rows = [bezier((222, 589), (112, 597), (0, 595)), bezier((222, 584), (112, 592), (0, 590)), [(323.6, 110.6), (249.6, 234.6)]]
    seam = mask(size, lines=seams + [mirrored(line) for line in seams], width=1.6, offset=offset)
    stitch_lines = rows + [mirrored(line) for line in rows] + [arc(70, 80, 3)]
    stitches = mask(size, lines=[piece for line in stitch_lines for piece in dashed(line)], width=1.0, offset=offset)

    local_u = np.arange(shape[1], dtype=np.float32) + 0.5 + offset[0]
    local_v = np.arange(shape[0], dtype=np.float32) + 0.5 + offset[1]

    def window(x0, y0, x1, y1):
        """Jendela larik untuk kotak lokal, beserta koordinat lokal (u, v) tiap pikselnya."""
        area = (slice(max(0, int(y0 - offset[1])), min(shape[0], int(y1 - offset[1]) + 1)),
                slice(max(0, int(x0 - offset[0])), min(shape[1], int(x1 - offset[0]) + 1)))
        return area, *np.meshgrid(local_u[area[1]], local_v[area[0]])

    height = 5.0 * blur(body, 6) + 0.8 * noise(rng, shape, 110) + 0.25 * noise(rng, shape, 30) + 0.04 * noise(rng, shape, 1)
    for start, end, width, amount in SHIRT_FOLDS:
        if mirror:
            start, end = (-start[0], start[1]), (-end[0], end[1])
        reach = 3 * width
        area, u, v = window(min(start[0], end[0]) - reach, min(start[1], end[1]) - reach,
                            max(start[0], end[0]) + reach, max(start[1], end[1]) + reach)
        height[area] += ridge(u, v, start, end, width, amount * float(rng.uniform(0.75, 1.25)))
    height += 0.9 * blur(seam, 1) - 0.35 * stitches
    neck, u, v = window(-90, -10, 90, 100)
    height[neck] += 0.3 * np.sin(np.arctan2(u, v - 8) * 150) * np.clip(rib[neck] + collar[neck], 0, 1)
    height[neck] -= 4.0 * blur(np.clip(hole[neck] + 0.5 * collar[neck], 0, 1), 2)

    diffuse, up = relief(height)
    cavity = np.clip(blur(height, 9) - height, 0, None)
    light = (0.34 + 0.66 * np.clip(diffuse, 0, 2)) * (1 - np.clip(0.04 * cavity, 0, 0.2))
    front = np.clip(body[neck] - hole[neck] - collar[neck], 0, 1)
    inside = (0.8 - 0.3 * blur(front, 6)) * (1 - 0.45 * blur(shift(front, 5, 7), 3))
    light[neck] *= 1 - hole[neck] + hole[neck] * inside - 0.12 * collar[neck]

    albedo = lin(fabric) * (1 + 0.03 * noise(rng, shape, 1) + 0.012 * noise(rng, shape, 4) - 0.06 * stitches)[..., None]
    albedo[neck] = albedo[neck] * (1 - tag[neck][..., None]) + lin(label) * tag[neck][..., None]
    art = premultiplied(logos.fit("penuh", (230, 196), treatment, fabric))
    lh, lw = art.shape[:2]
    middle = 150 + lh / 2  # sablon dada: tepi atas logo sekitar 6 cm di bawah kerah
    area, u, v = window(-lw / 2 - 4, middle - lh / 2 - 4, lw / 2 + 4, middle + lh / 2 + 4)
    gy, gx = np.gradient(height[area])
    ink = sample(art, u + lw / 2 + 1.5 * gx, v - middle + lh / 2 + 1.5 * gy)
    cover = (ink[..., 3] * np.clip(0.9 + 0.1 * noise(rng, ink.shape[:2], 1), 0, 1))[..., None]
    albedo[area] = albedo[area] * (1 - cover) + 0.92 * ink[..., :3] / np.maximum(ink[..., 3:], 1e-4) * cover
    rgb = albedo * light[..., None]
    if color.luminance(fabric) < 0.1:
        rgb += (0.3 * (1 - up) + 0.003)[..., None]
    return to_image(rgb, body)


# ---------- Cup kertas (difoto sedikit dari atas) ----------
CUP_HEIGHT, CUP_TOP, CUP_BOTTOM, GROUND = 470, 182, 126, 742


def tilt(z):
    """Rasio sumbu pendek elips pada ketinggian z: makin tinggi makin dekat ke mata kamera, makin pipih."""
    return 0.21 - 0.09 * np.clip(z, 0, 520) / 520


def ring(cx, z0, z1, r0, r1, steps=48) -> list[tuple[float, float]]:
    """Poligon dinding dari ketinggian z0 (jari-jari r0) ke z1 (r1): busur depan bawah lalu busur belakang atas."""
    angles = [math.pi * (i / steps - 0.5) for i in range(steps + 1)]
    k0, k1 = float(tilt(z0)), float(tilt(z1))
    return ([(cx + r0 * math.sin(t), GROUND - z0 + k0 * r0 * math.cos(t)) for t in angles]
            + [(cx + r1 * math.sin(t), GROUND - z1 - k1 * r1 * math.cos(t)) for t in reversed(angles)])


def oval(cx, z, r) -> tuple[float, float, float, float]:
    k = float(tilt(z))
    return cx - r, GROUND - z - k * r, cx + r, GROUND - z + k * r


def cylinder(s, gloss, spec, rim):
    """Cahaya dinding silinder (s = posisi mendatar -1..1): difus dari kiri depan, kilap, dan cahaya tepi kanan."""
    c = np.sqrt(np.clip(1 - s * s, 0, 1))
    diffuse = (0.16 + np.clip(0.62 * (c - s), 0, None) + 0.22 * np.clip(0.8 * s + 0.5 * c, 0, None)) * (0.72 + 0.28 * c)
    shine = spec * np.clip((1.62 * c - 0.62 * s) / 1.735, 0, 1) ** gloss + rim * smoothstep(0.86, 0.99, s)
    return diffuse, shine


def paper_cup(scene: Scene, logos: Logos, rng, cx: int, paper: str, plastic: str, treatment: str) -> None:
    hb, rt, rb = CUP_HEIGHT, CUP_TOP, CUP_BOTTOM
    rl, z0, z1 = rt + 10, hb - 26, hb + 6
    zp, rp = hb + 16, rl - 14
    zd, rd = hb + 30, round(0.7 * rl)
    left, top = cx - rl - 8, 190
    size, origin = (2 * (rl + 8), 600), (left, top)
    yy, xx = np.mgrid[top:top + size[1], left:left + size[0]].astype(np.float32) + 0.5
    glossy = color.luminance(plastic) < 0.2

    # Bayangan jatuh ke kanan belakang (cahaya utama dari kiri depan) dan bayangan kontak di alas.
    rx0, ry0 = cx - rl - 40, 150
    rx1, ry1 = min(scene.w, cx + rl + 260), min(scene.h, GROUND + 70)
    region, ground = (rx1 - rx0, ry1 - ry0), GROUND - ry0
    moved = lambda points: [(x - rx0, y - ry0) for x, y in points]
    silhouette = Image.new("L", region, 0)
    ImageDraw.Draw(silhouette).polygon(moved(ring(cx, 0, hb, rb, rt)), fill=255)
    ImageDraw.Draw(silhouette).polygon(moved(ring(cx, z0, zd, rl, rl)), fill=255)
    a, b = 0.36, 0.08
    cast = silhouette.transform(region, Image.AFFINE, (1, a / b, -a / b * ground, 0, 1 / b, ground * (1 - 1 / b)), Image.BILINEAR)
    cast = np.asarray(cast, np.float32) / 255
    reach = np.clip((ground - np.arange(region[1], dtype=np.float32)[:, None]) / (b * hb), 0, 1)
    contact = Image.new("L", region, 0)
    x0, y0, x1, y1 = oval(cx, 0, rb)
    ImageDraw.Draw(contact).ellipse((x0 - rx0, y0 - ry0, x1 - rx0, y1 - ry0), fill=255)
    contact = np.asarray(contact, np.float32) / 255
    factor = 1 - 0.55 * (blur(cast, 3) * (1 - reach) + blur(cast, 14) * reach) * (1 - 0.55 * reach)
    scene.rgb[ry0:ry1, rx0:rx1] *= (factor * (1 - 0.75 * blur(contact, 3)) * (1 - 0.4 * blur(contact, 22)))[..., None]

    # Badan gelas: koordinat permukaan (tinggi z, sudut) dicari mundur dari piksel agar logo melengkung mengikuti kerucut.
    art = premultiplied(logos.fit("penuh", (236, 172), treatment, paper))
    lh, lw = art.shape[:2]

    def layer(alpha, shade):
        area = bounds(alpha > 0)
        scene.paint((left + area[1].start, top + area[0].start), shade(xx[area], yy[area]), alpha[area])

    def body(x, y):
        z = GROUND - y
        for _ in range(4):
            radius = rb + (rt - rb) * np.clip(z, 0, hb) / hb
            s = np.clip((x - cx) / radius, -1, 1)
            z = GROUND - y + tilt(z) * radius * np.sqrt(1 - s * s)
        radius = rb + (rt - rb) * np.clip(z, 0, hb) / hb
        s = np.clip((x - cx) / radius, -1, 1)
        diffuse, shine = cylinder(s, 6, 0.05, 0.12)
        albedo = lin(paper) * (1 + 0.012 * noise(rng, x.shape, 1) + 0.01 * noise(rng, x.shape, 5))[..., None]
        across, down = np.arcsin(s) * radius + lw / 2, hb - z - 236 + lh / 2
        area = bounds((across > -2) & (across < lw + 2) & (down > -2) & (down < lh + 2))
        ink = sample(art, across[area], down[area])
        albedo[area] = albedo[area] * (1 - ink[..., 3:]) + ink[..., :3]
        diffuse *= (1 - 0.4 * np.exp(-np.clip(z, 0, None) / 8)) * (1 - 0.5 * smoothstep(z0 - 18, z0, z)) * (0.9 + 0.1 * z / hb)
        return albedo * diffuse[..., None] + shine[..., None]

    layer(mask(size, [ring(cx, 0, hb, rb, rt)], offset=origin), body)

    # Tutup plastik: rok berlekuk, bidang atas, kubah, dan lubang minum.
    def skirt(x, y):
        s = np.clip((x - cx) / rl, -1, 1)
        level = GROUND - y + float(tilt(z0)) * rl * np.sqrt(1 - s * s) - z0
        diffuse, shine = cylinder(s, 80, 0.55 if glossy else 0.28, 0.3)
        groove = np.exp(-((level - 10) / 1.8) ** 2)
        bead = np.exp(-((level - 13.5) / 1.6) ** 2) + 0.6 * np.exp(-((level - 1.5) / 1.3) ** 2)
        return lin(plastic) * (diffuse * (1 - 0.5 * groove))[..., None] + (shine + 0.05 * bead * diffuse)[..., None]

    def lid_top(z, r, lift):
        k = float(tilt(z))

        def shade(x, y):
            ex, ey = (x - cx) / r, (y - (GROUND - z)) / (k * r)
            rim = smoothstep(0.82, 0.98, np.sqrt(ex * ex + ey * ey)) * np.clip(0.3 - ex + 0.6 * ey, 0, 1)
            shine = (0.16 if glossy else 0.08) * (0.5 - 0.5 * np.clip(ey, -1, 1)) ** 2 + (0.35 if glossy else 0.15) * rim
            return lin(plastic) * (lift * (0.62 - 0.08 * ey - 0.1 * ex))[..., None] + shine[..., None]

        layer(mask(size, ellipses=[oval(cx, z, r)], offset=origin), shade)

    def dome(x, y):
        diffuse, shine = cylinder(np.clip((x - cx) / rd, -1, 1), 60, 0.45 if glossy else 0.22, 0.2)
        return lin(plastic) * diffuse[..., None] + shine[..., None]

    layer(mask(size, [ring(cx, z0, z1, rl, rl)], offset=origin), skirt)
    lid_top(z1, rl, 1.1)
    lid_top(zp, rp, 0.95)
    layer(mask(size, [ring(cx, zp, zd, rd, rd)], offset=origin), dome)
    lid_top(zd, rd, 1.0)
    k = float(tilt(zd))
    slot = (cx - 0.22 * rd, GROUND - zd + 0.42 * k * rd, cx + 0.22 * rd, GROUND - zd + 0.42 * k * rd + 7)
    layer(mask(size, ellipses=[slot], offset=origin), lambda x, y: np.broadcast_to(lin("#0B0B0C"), x.shape + (3,)))


# ---------- Ponsel dengan postingan ----------
def wrap(text: str, font, first: float, width: float, limit: int) -> list[str]:
    lines, current, available = [], "", first
    for word in text.split():
        trial = f"{current} {word}".strip()
        if not current or font.getlength(trial) <= available:
            current = trial
        else:
            lines.append(current)
            current, available = word, width
    lines += [current] if current else []
    if len(lines) > limit:
        lines = lines[:limit]
        lines[-1] = lines[-1].rstrip(".,;:") + "..."
    return lines


def post_image(logos: Logos, palette: dict, tagline: str, size: int) -> Image.Image:
    image = Image.new("RGB", (size, size), palette["primary"])
    draw = ImageDraw.Draw(image)
    band = round(size * 0.111)
    draw.rectangle((0, size - band, size, size), fill=palette["dark"])
    draw.rectangle((0, size - band - round(size * 0.009), size, size - band), fill=palette["accent"])
    logo = logos.fit("penuh", (size * 0.65, size * 0.52), "putih", palette["primary"])
    image.paste(logo, (round((size - logo.width) / 2), round(size * 0.44 - logo.height / 2)), logo)
    draw.text((size / 2, size - band / 2), tagline[:52], font=load_font("sans", False, round(size * 0.0315)), fill="#FFFFFF", anchor="mm")
    return image


def phone_screen(logos: Logos, palette: dict, name: str, tagline: str, field: str) -> Image.Image:
    """Tampilan postingan di aplikasi media sosial bergaya umum, pada skala SS."""
    k = SS
    image = Image.new("RGB", (408 * k, 872 * k), "#FFFFFF")
    draw = ImageDraw.Draw(image)
    ink, muted = "#0F1419", "#737373"
    font = lambda size, bold=False: load_font("sans", bold, round(size * k))
    at = lambda *values: [value * k for value in values]
    points = lambda items: [(x * k, y * k) for x, y in items]
    stroke = round(2 * k)
    handle = slug(name)[:22] or "brandanda"

    draw.text(at(44, 31), "9:41", font=font(15, True), fill=ink, anchor="mm")
    for i in range(4):
        draw.rounded_rectangle(at(310 + i * 5, 30 - i * 2.2, 313 + i * 5, 37), radius=k, fill=ink)
    for r in (3.5, 7, 10.5):
        draw.arc(at(344 - r, 37 - r, 344 + r, 37 + r), 225, 315, fill=ink, width=round(1.8 * k))
    draw.rounded_rectangle(at(360, 26, 384, 37), radius=3 * k, outline=ink, width=k)
    draw.rounded_rectangle(at(362, 28, 380, 35), radius=2 * k, fill=ink)
    draw.rounded_rectangle(at(385.5, 29.5, 387.5, 33.5), radius=k, fill=ink)
    draw.line(at(27, 66, 19, 74, 27, 82), fill=ink, width=stroke, joint="curve")
    draw.text(at(204, 74), "Postingan", font=font(17, True), fill=ink, anchor="mm")

    draw.ellipse(at(14, 108, 50, 144), outline=palette["accent"], width=round(2.2 * k))
    draw.ellipse(at(18, 112, 46, 140), fill=palette["primary"])
    avatar = logos.fit("ikon", (17 * k, 17 * k), "putih", palette["primary"])
    image.paste(avatar, (round(32 * k - avatar.width / 2), round(126 * k - avatar.height / 2)), avatar)
    draw.text(at(60, 117), handle, font=font(14, True), fill=ink, anchor="lm")
    subtitle = (field[:1].upper() + field[1:])[:40] or "Indonesia"
    draw.text(at(60, 135), subtitle, font=font(12), fill=muted, anchor="lm")
    for x in (376, 383, 390):
        draw.ellipse(at(x - 1.7, 124.3, x + 1.7, 127.7), fill=ink)
    image.paste(post_image(logos, palette, tagline, 408 * k), (0, 150 * k))

    heart = [(30 + 0.68 * 16 * math.sin(t) ** 3,
              582.5 - 0.68 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)))
             for t in (i * math.pi / 40 for i in range(80))]
    draw.polygon(points(heart), fill="#FF3040")
    draw.ellipse(at(60, 573, 82, 595), outline=ink, width=stroke)
    draw.line(at(62.5, 590.5, 59, 597, 66, 594.5), fill=ink, width=stroke, joint="curve")
    draw.polygon(points([(99, 574), (122, 574), (110, 596), (107, 585)]), outline=ink, width=stroke)
    draw.line(at(107, 585, 122, 574), fill=ink, width=stroke)
    draw.polygon(points([(380, 573), (396, 573), (396, 596), (388, 589), (380, 596)]), outline=ink, width=stroke)

    draw.text(at(16, 616), "1.248 suka", font=font(14, True), fill=ink, anchor="lm")
    bold, regular = font(14, True), font(14)
    draw.text(at(16, 640), handle, font=bold, fill=ink, anchor="lm")
    indent = bold.getlength(handle + " ") / k
    caption = wrap(tagline, regular, (376 - indent) * k, 376 * k, 2)
    for index, line in enumerate(caption):
        draw.text(at(16 + (indent if index == 0 else 0), 640 + index * 20), line, font=regular, fill=ink, anchor="lm")
    y = 640 + 20 * max(1, len(caption))
    draw.text(at(16, y), f"#{handle} #{slug(field)[:20] or 'brandlokal'}", font=regular, fill="#00376B", anchor="lm")
    draw.text(at(16, y + 24), "Lihat semua 36 komentar", font=regular, fill=muted, anchor="lm")
    draw.text(at(16, y + 46), "2 jam yang lalu", font=font(11), fill=muted, anchor="lm")

    # Awal postingan berikutnya, terpotong bilah navigasi seperti saat menggulir.
    draw.ellipse(at(17, 754, 47, 784), fill=palette["primary"])
    image.paste(avatar, (round(32 * k - avatar.width / 2), round(769 * k - avatar.height / 2)), avatar)
    draw.text(at(58, 769), handle, font=font(14, True), fill=ink, anchor="lm")
    for x in (376, 383, 390):
        draw.ellipse(at(x - 1.7, 767.3, x + 1.7, 770.7), fill=ink)
    draw.rectangle(at(0, 794, 408, 818), fill=palette["secondary"])

    draw.rectangle(at(0, 818, 408, 872), fill="#FFFFFF")
    draw.line(at(0, 818, 408, 818), fill="#DBDBDB", width=k)
    home = [(-11, 1), (0, -10), (11, 1), (11, 11), (4, 11), (4, 4), (-4, 4), (-4, 11), (-11, 11)]
    draw.polygon(points([(40 + x, 836 + y) for x, y in home]), fill=ink)
    draw.ellipse(at(112, 826, 130, 844), outline=ink, width=stroke)
    draw.line(at(127.5, 841.5, 134, 848), fill=ink, width=stroke)
    draw.rounded_rectangle(at(193, 825, 215, 847), radius=6 * k, outline=ink, width=stroke)
    draw.line(at(204, 830, 204, 842), fill=ink, width=stroke)
    draw.line(at(198, 836, 210, 836), fill=ink, width=stroke)
    draw.rounded_rectangle(at(275, 825, 297, 847), radius=6 * k, outline=ink, width=stroke)
    draw.polygon(points([(283, 830.5), (291.5, 836), (283, 841.5)]), fill=ink)
    draw.ellipse(at(356, 824, 380, 848), fill=palette["primary"])
    avatar = logos.fit("ikon", (12 * k, 12 * k), "putih", palette["primary"])
    image.paste(avatar, (round(368 * k - avatar.width / 2), round(836 * k - avatar.height / 2)), avatar)
    draw.rounded_rectangle(at(137, 860, 271, 865), radius=3 * k, fill=ink)
    return image


def phone(screen: Image.Image) -> Image.Image:
    """Ponsel tampak depan (bingkai logam, kaca, pulau kamera) pada skala SS; layar 408 x 872."""
    k, pad = SS, 6
    width, height, radius = 440, 904, 70
    size = ((width + 2 * pad) * k, (height + 2 * pad) * k)

    def rounded(box, r):
        image = Image.new("L", size, 0)
        ImageDraw.Draw(image).rounded_rectangle([round(v * k) for v in box], radius=round(r * k), fill=255)
        return np.asarray(image, np.float32) / 255

    x0, y0, x1, y1 = pad, pad, pad + width, pad + height
    body = rounded((x0, y0, x1, y1), radius)
    keys = [(x0 - 3, 150, x0 + 4, 186), (x0 - 3, 214, x0 + 4, 270), (x0 - 3, 284, x0 + 4, 340), (x1 - 4, 236, x1 + 3, 330)]
    shell = np.maximum.reduce([body] + [rounded(box, 1.5) for box in keys])
    glass = rounded((x0 + 5, y0 + 5, x1 - 5, y1 - 5), radius - 5)
    display = rounded((x0 + 16, y0 + 16, x1 - 16, y1 - 16), radius - 16)
    island = rounded((x0 + width / 2 - 58, y0 + 27, x0 + width / 2 + 58, y0 + 61), 17)

    gy, gx = np.gradient(blur(shell, 5 * k))
    facing = np.clip(0.5 + 0.5 * (0.6 * gx + 0.8 * gy) / (np.sqrt(gx * gx + gy * gy) + 1e-6), 0, 1)
    metal = lin("#55585E") * (0.45 + 1.15 * facing ** 2)[..., None] + (0.3 * facing ** 12)[..., None]
    device = to_image(metal, shell)
    device.paste((5, 5, 6), mask=Image.fromarray(np.rint(glass * 255).astype(np.uint8)))
    device.paste(screen, ((x0 + 16) * k, (y0 + 16) * k), Image.fromarray(np.rint(display * 255).astype(np.uint8)).crop(
        ((x0 + 16) * k, (y0 + 16) * k, (x0 + 16) * k + screen.width, (y0 + 16) * k + screen.height)))
    device.paste((0, 0, 0), mask=Image.fromarray(np.rint(island * 255).astype(np.uint8)))
    u = np.arange(size[0], dtype=np.float32)[None, :] / size[0]
    v = np.arange(size[1], dtype=np.float32)[:, None] / size[1]
    sheen = 0.1 * np.clip(1 - 1.1 * u - 0.6 * v, 0, 1) ** 2 + 0.05 * smoothstep(0.02, 0, np.abs(u + 0.45 * v - 0.93) - 0.06)
    device.paste((255, 255, 255), mask=Image.fromarray(np.rint(sheen * glass * 255).astype(np.uint8)))
    return device


# ---------- Kartu nama ----------
CARD = (540, 330)
# (pusat, sudut) tiap kartu dari bawah ke atas. Kedua tumpukan tidak bersentuhan sehingga logo tidak pernah tertutup.
CARD_STACKS = {
    "depan": [((402.0, 303.0), -7.4), ((400.0, 300.0), -8.0)],
    "belakang": [((1005.0, 617.0), 6.5), ((1003.4, 614.8), 5.6), ((1001.7, 612.4), 6.4), ((1000.0, 610.0), 6.0)],
}


def card_corners(center, angle) -> list[tuple[float, float]]:
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    w, h = CARD[0] / 2, CARD[1] / 2
    return [(center[0] + x * c - y * s, center[1] + x * s + y * c) for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]


def card_face(logos: Logos, palette: dict, side: str, printed: bool) -> Image.Image:
    """Kartu pada skala SS; tinta tercetak sedikit masuk ke kertas (efek emboss halus)."""
    k = SS
    w, h = CARD[0] * k, CARD[1] * k
    background = palette["light"] if side == "depan" else palette["primary"]
    shape = Image.new("L", (w, h), 0)
    ImageDraw.Draw(shape).rounded_rectangle((0, 0, w - 1, h - 1), radius=5 * k, fill=255)
    if not printed:
        plain = Image.new("RGB", (w, h), tuple(int(v) for v in np.rint(encode(lin(background) * 0.8))))
        plain.putalpha(shape)
        return plain
    art = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    if side == "depan":
        logo = logos.fit("penuh", (0.62 * w, 0.56 * h))
        art.alpha_composite(logo, (round((w - logo.width) / 2), round((h - logo.height) / 2)))
    else:
        icon = logos.fit("ikon", (0.19 * h, 0.19 * h), "putih", background)
        art.alpha_composite(icon, (round(0.08 * w), round(0.12 * h)))
        draw = ImageDraw.Draw(art)
        draw.text((0.08 * w, 0.52 * h), "Nama Anda", font=load_font("sans", True, round(0.085 * h)), fill="#FFFFFF", anchor="ls")
        draw.text((0.08 * w, 0.62 * h), "Jabatan Anda", font=load_font("sans", False, round(0.052 * h)), fill=(255, 255, 255, 220), anchor="ls")
        for index, line in enumerate(("0812-0000-0000", "email@contoh.id", "www.contoh.id")):
            draw.text((0.08 * w, (0.75 + index * 0.085) * h), line, font=load_font("sans", False, round(0.048 * h)),
                      fill=(255, 255, 255, 235), anchor="ls")
    ink, cover = to_linear(art)
    pressed = -blur(cover, 1.5 * k)
    press = 1 + 0.5 * (shift(pressed, -k, -k) - shift(pressed, k, k))
    rgb = (lin(background) * (1 - cover[..., None]) + ink * cover[..., None]) * press[..., None]
    return to_image(rgb, np.asarray(shape, np.float32) / 255)


# ---------- Benda bersudut (kotak dan tas): proyeksi perspektif sederhana ----------
# Dunia: x ke kanan, y menjauhi kamera, z ke atas; alas di z = 0. SUN menunjuk ke cahaya utama (kiri, sedikit di depan, atas)
# sehingga bayangan jatuh ke kanan dan tetap terlihat di samping benda.
SUN = np.array([-0.66, -0.3, 0.69]) / np.linalg.norm([-0.66, -0.3, 0.69])
AMBIENT, DIFFUSE = 0.4, 0.85
# Sudut bidang balok (kiri atas, kanan atas, kanan bawah, kiri bawah bila dilihat dari luar); lihat cuboid().
SIDES = {"depan": (4, 5, 1, 0), "kanan": (5, 6, 2, 1), "belakang": (6, 7, 3, 2), "kiri": (7, 4, 0, 3), "atas": (7, 6, 5, 4)}


class Camera:
    """Kamera perspektif di depan benda yang menatap `target` dari ketinggian `elevation` derajat (negatif = mendongak);
    `azimuth` memutar kamera ke kiri (positif) mengelilingi target."""

    def __init__(self, size, target, elevation, distance, azimuth=0.0):
        e, a = math.radians(elevation), math.radians(azimuth)
        self.forward = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
        self.right = np.array([math.cos(a), -math.sin(a), 0.0])
        self.up = np.cross(self.right, self.forward)
        self.position = np.asarray(target, float) - distance * self.forward
        self.focal, self.center = distance, (size[0] / 2, size[1] / 2)

    def project(self, points) -> list[tuple[float, float]]:
        rel = np.asarray(points, float).reshape(-1, 3) - self.position
        depth = rel @ self.forward
        xs = self.center[0] + self.focal * (rel @ self.right) / depth
        ys = self.center[1] - self.focal * (rel @ self.up) / depth
        return list(zip(xs.tolist(), ys.tolist()))

    def wall(self, xx: np.ndarray, yy: np.ndarray, plane=0.0) -> tuple[np.ndarray, np.ndarray]:
        """Koordinat (x, z) pada dinding tegak y = `plane` yang terlihat di piksel (xx, yy)."""
        ray = (self.forward + ((xx - self.center[0]) / self.focal)[..., None] * self.right
               - ((yy - self.center[1]) / self.focal)[..., None] * self.up)
        t = (plane - self.position[1]) / ray[..., 1]
        return self.position[0] + t * ray[..., 0], self.position[2] + t * ray[..., 2]


def homography(src, dst) -> np.ndarray:
    """Matriks 3x3 pemetaan perspektif empat titik `src` ke `dst`."""
    rows, rhs = [], []
    for (x, y), (u, v) in zip(src, dst):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        rhs += [u, v]
    return np.append(np.linalg.solve(np.array(rows, float), np.array(rhs, float)), 1).reshape(3, 3)


def hull(points) -> list[tuple[float, float]]:
    """Selubung cembung titik 2D (rantai monoton)."""
    points = sorted(set(points))

    def half(sequence):
        chain = []
        for p in sequence:
            while len(chain) >= 2 and ((chain[-1][0] - chain[-2][0]) * (p[1] - chain[-2][1])
                                       - (chain[-1][1] - chain[-2][1]) * (p[0] - chain[-2][0])) <= 0:
                chain.pop()
            chain.append(p)
        return chain[:-1]

    return points if len(points) < 3 else half(points) + half(points[::-1])


def frame(scene, points, pad) -> tuple[int, int, int, int]:
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return (max(0, math.floor(min(xs) - pad)), max(0, math.floor(min(ys) - pad)),
            min(scene.w, math.ceil(max(xs) + pad)), min(scene.h, math.ceil(max(ys) + pad)))


def cuboid(center, yaw, size, z0, z1) -> list[np.ndarray]:
    """Delapan sudut balok: alas lalu atas, masing-masing kiri depan, kanan depan, kanan belakang, kiri belakang."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    w, d = size[0] / 2, size[1] / 2
    flat = [(center[0] + x * c - y * s, center[1] + x * s + y * c) for x, y in ((-w, -d), (w, -d), (w, d), (-w, d))]
    return [np.array([x, y, z], float) for z in (z0, z1) for x, y in flat]


def printed(rng, paper: str, size, art=None, at=(0.0, 0.0), fiber=0.012):
    """Albedo kertas seukuran `size` (satuan tekstur) dengan serat halus; `art` (premultiplied) dicetak mulai `at`."""
    tw, th = math.ceil(size[0]), math.ceil(size[1])
    tone = (1 + fiber * noise(rng, (th, tw), 1) + 0.8 * fiber * noise(rng, (th, tw), 7))[..., None]
    base = lin(paper)

    def albedo(u, v):
        rgb = base * sample(tone, np.clip(u - 0.5, 0, tw - 1), np.clip(v - 0.5, 0, th - 1))
        if art is not None:
            ink = sample(art, u - at[0] - 0.5, v - at[1] - 0.5)
            rgb = rgb * (1 - ink[..., 3:]) + ink[..., :3]
        return rgb

    return albedo


def face(scene: Scene, camera: Camera, corners, size, albedo, shade=None, gloss=0.0, lit=True):
    """Bidang datar bertekstur; koordinat tekstur (u, v) berjalan 0..size dari sudut kiri atas. Bidang yang membelakangi
    kamera dilewati (None); bila tidak, sudutnya di gambar dikembalikan. lit=False untuk bidang yang memancarkan cahaya."""
    p0, p1, p2, p3 = (np.asarray(c, float) for c in corners)
    normal = np.cross(p3 - p0, p1 - p0)
    normal /= np.linalg.norm(normal)
    if normal @ (camera.position - (p0 + p2) / 2) <= 0:
        return None
    quad = camera.project([p0, p1, p2, p3])
    x0, y0, x1, y1 = frame(scene, quad, 1)
    if x1 <= x0 or y1 <= y0:
        return None
    alpha = mask((x1 - x0, y1 - y0), [quad], offset=(x0, y0))
    tw, th = size
    m = homography(quad, [(0, 0), (tw, 0), (tw, th), (0, th)])
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float64) + 0.5
    w = m[2, 0] * xx + m[2, 1] * yy + m[2, 2]
    w = np.where(np.abs(w) < 1e-9, 1e-9, w)
    # Piksel di luar bidang (alpha 0) bisa jatuh jauh di luar tekstur; dibatasi agar tidak menghasilkan NaN.
    u = np.clip((m[0, 0] * xx + m[0, 1] * yy + m[0, 2]) / w, -tw, 2 * tw)
    v = np.clip((m[1, 0] * xx + m[1, 1] * yy + m[1, 2]) / w, -th, 2 * th)
    points = p0 + (u / tw)[..., None] * (p1 - p0) + (v / th)[..., None] * (p3 - p0)
    rgb = albedo(u, v) * ((AMBIENT + DIFFUSE * max(0.0, float(normal @ SUN))) if lit else 1.0)
    if shade is not None:
        rgb = rgb * shade(u, v, points)[..., None]
    if gloss:
        view = camera.position - points
        half = view / np.linalg.norm(view, axis=-1, keepdims=True) + SUN
        half /= np.linalg.norm(half, axis=-1, keepdims=True)
        rgb = rgb + gloss * np.clip(half @ normal, 0, 1)[..., None] ** 60
    scene.paint((x0, y0), rgb.astype(np.float32), alpha)
    return quad


def fill(scene: Scene, polygon, rgb) -> None:
    x0, y0, x1, y1 = frame(scene, polygon, 1)
    alpha = mask((x1 - x0, y1 - y0), [polygon], offset=(x0, y0))
    scene.paint((x0, y0), np.broadcast_to(np.asarray(rgb, np.float32), alpha.shape + (3,)), alpha)


def strokes(scene: Scene, camera: Camera, segments, amount: float, width=1.2) -> None:
    """Garis tipis sepanjang rusuk: terang (tepi tersorot) bila amount > 0, gelap (celah) bila < 0."""
    if not segments:
        return
    lines = [camera.project(segment) for segment in segments]
    x0, y0, x1, y1 = frame(scene, [p for line in lines for p in line], 4)
    m = mask((x1 - x0, y1 - y0), lines=lines, width=width, offset=(x0, y0))[..., None]
    region = scene.rgb[y0:y1, x0:x1]
    region[...] = region * (1 + amount * m) + max(amount, 0) * 0.05 * m


def ground_shadow(scene: Scene, camera: Camera, solid, strength=0.78) -> None:
    """Bayangan jatuh di alas searah cahaya (makin jauh makin lembut) dan bayangan kontak di tapak benda."""
    cast = hull(camera.project([(x - z * SUN[0] / SUN[2], y - z * SUN[1] / SUN[2], 0.0) for x, y, z in solid]))
    foot = hull(camera.project([(x, y, 0.0) for x, y, z in solid if z < 1]))
    x0, y0, x1, y1 = frame(scene, cast, 70)
    size = (x1 - x0, y1 - y0)
    shade, base = mask(size, [cast], offset=(x0, y0)), mask(size, [foot], offset=(x0, y0))
    near = np.clip(1.5 * blur(base, 36), 0, 1)
    soft = blur(shade, 4) * near + blur(shade, 18) * (1 - near)
    dark = (strength * soft * (0.55 + 0.45 * near) + 0.5 * blur(base, 2.5) + 0.32 * blur(base, 8) + 0.22 * blur(base, 24)
            + 0.1 * blur(base, 60))
    scene.rgb[y0:y1, x0:x1] *= np.clip(1 - dark, 0.1, 1)[..., None]


def cord(scene: Scene, points, radius: float, tone: str) -> None:
    """Tali kertas terpilin: tabung dengan sisi gelap, kilap tipis ke arah cahaya, dan alur pilinan miring."""
    x0, y0, x1, y1 = frame(scene, points, 3 * radius)
    size, offset = (x1 - x0, y1 - y0), (x0, y0)
    outer = mask(size, lines=[points], width=2 * radius + 0.8, offset=offset)
    core = mask(size, lines=[points], width=max(1.0, 2 * radius - 2.5), offset=offset)
    shine = mask(size, lines=[[(x - 0.35 * radius, y - 0.45 * radius) for x, y in points]], width=0.6 * radius, offset=offset)
    twists, travelled = [], 0.0
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        length = math.hypot(bx - ax, by - ay)
        if length < 1e-6:
            continue
        tx, ty = (bx - ax) / length, (by - ay) / length
        dx, dy = -ty + 0.9 * tx, tx + 0.9 * ty
        norm = math.hypot(dx, dy)
        while travelled <= length:
            cx, cy = ax + tx * travelled, ay + ty * travelled
            twists.append([(cx - dx / norm * radius, cy - dy / norm * radius), (cx + dx / norm * radius, cy + dy / norm * radius)])
            travelled += 2.1 * radius
        travelled -= length
    groove = mask(size, lines=twists, width=0.9, offset=offset)
    light = (0.3 + 0.75 * blur(core, 0.45 * radius)) * (1 - 0.28 * groove * core) + 0.22 * blur(shine, 0.8) * core
    scene.paint((x0, y0), (lin(tone) * light[..., None]).astype(np.float32), outer)


class Carton:
    """Kotak karton bertutup: tutup sedikit lebih besar dan menutupi bagian atas dinding; logo dicetak di atas tutup."""

    GAP = 3.5

    def __init__(self, center, yaw, size, height, lid):
        self.size, self.height, self.lid = size, height, lid
        self.base = cuboid(center, yaw, size, 0, height - 2)
        self.cap = cuboid(center, yaw, (size[0] + 2 * self.GAP, size[1] + 2 * self.GAP), height - lid, height)

    def shadow(self, scene: Scene, camera: Camera) -> None:
        ground_shadow(scene, camera, self.base[:4] + self.cap[4:])

    def draw(self, scene: Scene, camera: Camera, logos: Logos, rng, paper: str, treatment: str, gloss=0.03) -> None:
        w, d = self.size
        cw, cd = w + 2 * self.GAP, d + 2 * self.GAP
        under = lin(paper) * AMBIENT * 0.9
        rim = self.height - self.lid
        for corners in (self.base, self.cap):
            fill(scene, hull(camera.project(corners)), under)

        def wall(u, v, p):
            z = p[..., 2]
            overhang = np.exp(-np.clip(rim - z, 0, None) / 4.5) * (z < rim)
            return (1 - 0.22 * np.exp(-z / 16)) * (1 - 0.5 * overhang) * (0.94 + 0.06 * z / self.height)

        shown = []
        for name in ("depan", "kanan", "belakang", "kiri"):
            corners = [self.base[i] for i in SIDES[name]]
            width = w if name in ("depan", "belakang") else d
            face(scene, camera, corners, (width, self.height), printed(rng, paper, (width, self.height)), wall)
        for name in ("depan", "kanan", "belakang", "kiri"):
            corners = [self.cap[i] for i in SIDES[name]]
            width = cw if name in ("depan", "belakang") else cd
            band = lambda u, v, p, th=self.lid: 0.95 + 0.07 * (1 - v / th)
            if face(scene, camera, corners, (width, self.lid), printed(rng, paper, (width, self.lid)), band, gloss):
                shown.append(corners)
        art = premultiplied(logos.fit("penuh", (0.6 * w, 0.46 * d), treatment, paper))
        at = ((cw - art.shape[1]) / 2, (cd - art.shape[0]) / 2)
        top = [self.cap[i] for i in SIDES["atas"]]
        sheen = lambda u, v, p: 1 + 0.05 * (0.5 - u / cw) + 0.03 * (v / cd - 0.5)
        face(scene, camera, top, (cw, cd), printed(rng, paper, (cw, cd), art, at), sheen, gloss)
        strokes(scene, camera, [(top[i], top[(i + 1) % 4]) for i in range(4)], 0.2, 1.3)
        strokes(scene, camera, [(c[3], c[2]) for c in shown], -0.35, 1.4)
        strokes(scene, camera, [(c[0], c[3]) for c in shown] + [(c[1], c[2]) for c in shown], 0.08, 1.0)


class Bag:
    """Tas belanja kertas berdiri: panel depan berlogo, lipatan samping (gusset), bukaan atas, dan dua tali terpilin."""

    def __init__(self, center, yaw, size, height, handle):
        self.center, self.yaw, self.size, self.height, self.handle = center, yaw, size, height, handle
        self.body = cuboid(center, yaw, size, 0, height)

    def world(self, x, y, z) -> np.ndarray:
        c, s = math.cos(math.radians(self.yaw)), math.sin(math.radians(self.yaw))
        return np.array([self.center[0] + x * c - y * s, self.center[1] + x * s + y * c, z])

    def arch(self, back: bool) -> list[np.ndarray]:
        w, d = self.size
        side, lean = (d / 2 - 3, 20.0) if back else (-d / 2 + 3, -12.0)
        anchor, reach = self.height - 26, self.handle + 26
        return [self.world(0.21 * w * math.cos(t), side + lean * math.sin(t) ** 1.5, anchor + reach * math.sin(t))
                for t in (math.pi * i / 40 for i in range(41))]

    def shadow(self, scene: Scene, camera: Camera) -> None:
        ground_shadow(scene, camera, self.body)

    def draw(self, scene: Scene, camera: Camera, logos: Logos, rng, paper: str, inside: str, rope: str, treatment: str) -> None:
        w, d = self.size
        h, b = self.height, self.body
        fill(scene, hull(camera.project(b)), lin(paper) * AMBIENT * 0.9)

        def deep(u, v, p):
            # Bagian dalam makin gelap ke bawah; lipatan bibir tas (2,5 cm) sedikit lebih terang dengan garis tepi.
            z = p[..., 2]
            fall = 0.18 + 0.82 * np.clip(1 - (h - z) / 140, 0, 1) ** 1.6
            hem = 1 + 0.05 * (z > h - 30) - 0.18 * np.exp(-((z - (h - 30)) / 1.2) ** 2)
            return 0.8 * fall * hem

        inner = {"belakang": (b[7], b[6], b[2], b[3]), "kiri": (b[4], b[7], b[3], b[0]), "kanan": (b[6], b[5], b[1], b[2])}
        for name, corners in inner.items():
            width = w if name == "belakang" else d
            face(scene, camera, corners, (width, h), printed(rng, inside, (width, h)), deep)
        for back in (True, False):
            cord(scene, camera.project(self.arch(back)), 4.2, rope)

        def panel(u, v, p):
            z = p[..., 2]
            crease = d / 2
            fold = 1 - 0.1 * np.exp(-((z - crease) / 1.1) ** 2) + 0.05 * np.exp(-((z - crease - 2.4) / 1.6) ** 2)
            return (1 - 0.2 * np.exp(-z / 12)) * fold * (0.96 + 0.06 * z / h)

        art = premultiplied(logos.fit("penuh", (0.66 * w, 0.36 * h), treatment, paper))
        at = ((w - art.shape[1]) / 2, 0.42 * h - art.shape[0] / 2)
        front = [b[i] for i in SIDES["depan"]]
        face(scene, camera, front, (w, h), printed(rng, paper, (w, h), art, at), panel, 0.02)

        # Gusset terlipat ke dalam sepanjang garis tengahnya: dua bidang dengan arah hadap sedikit berbeda.
        shown, creases = [], []
        for name in ("kiri", "kanan"):
            tl, tr, br, bl = (b[i] for i in SIDES[name])
            inward = (self.world(0, 0, h) - (tl + tr) / 2)
            inward[2] = 0
            inward *= 14 / np.linalg.norm(inward)
            top_mid, bottom_mid = (tl + tr) / 2 + inward, (bl + br) / 2 + 0.15 * inward
            halves = [corners for corners in ((tl, top_mid, bottom_mid, bl), (top_mid, tr, br, bottom_mid))
                      if face(scene, camera, corners, (d / 2, h), printed(rng, paper, (d / 2, h)), panel)]
            shown += halves
            creases += [(top_mid, bottom_mid)] if halves else []
        strokes(scene, camera, [(front[0], front[1])] + [(c[0], c[1]) for c in shown], 0.22, 1.3)
        strokes(scene, camera, creases, -0.18, 1.2)
        strokes(scene, camera, [(front[0], front[3]), (front[1], front[2])], 0.06, 1.0)


# ---------- Pouch berdiri (tampak depan, difoto setinggi mata) ----------
POUCH = (330, 480)
# (awal, akhir, lebar, tinggi) kerutan: tarikan diagonal dari sudut atas dan lipatan dekat dasar.
POUCH_FOLDS = [((26, 64), (118, 196), 13, 3.2), ((304, 64), (206, 190), 12, 2.8), ((70, 52), (150, 108), 8, -1.5),
               ((268, 54), (182, 104), 8, -1.3), ((58, 412), (136, 452), 14, 2.0), ((282, 396), (214, 450), 12, 1.6)]


def pouch(logos: Logos, film: str, treatment: str, ink: str, lines, glossy: bool, rng) -> Image.Image:
    """Segel atas bergaris dengan sobekan, ritsleting, segel samping, badan menggembung berisi, serta logo dan teks yang
    tercetak mengikuti gembungan. Bingkai lokal: (0, 0) sudut kiri atas pouch."""
    w, h = POUCH
    m, rb, top_seal, side_seal = 8, 38, 34, 9
    size, offset = (w + 2 * m, h + 2 * m), (-m, -m)
    shape = (size[1], size[0])
    outline = ([(4, 0), (w - 4, 0), (w, 4), (w, 25), (w - 7, 30), (w, 35)] + bezier((w, 35), (w - 5, h / 2), (w, h - rb - 6))
               + bezier((w, h - rb - 6), (w, h - 3), (w - rb, h - 1)) + bezier((w - rb, h - 1), (w / 2, h + 3), (rb, h - 1))
               + bezier((rb, h - 1), (0, h - 3), (0, h - rb - 6)) + bezier((0, h - rb - 6), (5, h / 2), (0, 4)))
    body = mask(size, [outline], offset=offset)
    u, v = np.meshgrid(np.arange(size[0], dtype=np.float32) + 0.5 - m, np.arange(size[1], dtype=np.float32) + 0.5 - m)
    s = np.clip((u - w / 2) / (w / 2 - side_seal), -1, 1)
    t = np.clip((v - top_seal) / (h - top_seal), 0, 1)
    full = smoothstep(0.02, 0.45, t) * (1 - 0.25 * smoothstep(0.9, 1.0, t))
    height = 46 * (1 - s * s) ** 0.85 * full
    for start, end, width, amount in POUCH_FOLDS:
        height += ridge(u, v, start, end, width, amount * float(rng.uniform(0.8, 1.2)))
    height += (0.8 * noise(rng, shape, 110) + 0.1 * noise(rng, shape, 20)) * full
    floor = h - 1 + 2 * (1 - s * s)
    top = smoothstep(top_seal + 3, top_seal - 1, v)
    seal = np.maximum.reduce([top, smoothstep(side_seal + 2, side_seal - 1, np.minimum(u, w - u)), smoothstep(floor - 11, floor - 8, v)])
    # Segel panas bergaris halus: mendatar di segel atas, tegak di segel samping dan dasar.
    ribs = 0.3 * (top * np.sin(2 * np.pi * v / 2.3) + (1 - top) * np.sin(2 * np.pi * u / 2.3))
    zipper = 1.7 * np.exp(-((v - 52) / 1.6) ** 2) - 0.7 * np.exp(-((v - 57) / 1.1) ** 2)
    height = (height + zipper) * (1 - seal) + ribs * seal

    diffuse, up = relief(height)
    gy, gx = np.gradient(height)
    cavity = np.clip(blur(height, 7) - height, 0, None)
    light = (0.32 + 0.68 * np.clip(diffuse, 0, 2)) * (1 - np.clip(0.05 * cavity, 0, 0.25))
    art = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    logo = logos.fit("penuh", (0.66 * w, 0.27 * h), treatment, film)
    art.alpha_composite(logo, (round((w - logo.width) / 2), round(0.38 * h - logo.height / 2)))
    draw = ImageDraw.Draw(art)
    title, note = lines
    title_font = load_font("sans", True, 24)
    while title_font.getlength(title) > 0.8 * w and title_font.size > 14:
        title_font = load_font("sans", True, title_font.size - 1)
    draw.text((w / 2, 0.38 * h + logo.height / 2 + 40), title, font=title_font, fill=ink, anchor="mm")
    draw.text((w / 2, h - 44), note, font=load_font("sans", False, 13), fill=ink, anchor="mm")
    printed_ink = sample(premultiplied(art), u - 0.5 + 1.4 * gx, v - 0.5 + 1.4 * gy)
    albedo = lin(film) * (1 + 0.012 * noise(rng, shape, 1) + (0 if glossy else 0.014) * noise(rng, shape, 5))[..., None]
    albedo = albedo * (1 - printed_ink[..., 3:]) + printed_ink[..., :3]
    rgb = albedo * light[..., None]
    nx, ny = -gx * up, -gy * up
    half = np.array([LIGHT[0], LIGHT[1], LIGHT[2] + 1]) / np.linalg.norm([LIGHT[0], LIGHT[1], LIGHT[2] + 1])
    facing = np.clip(nx * half[0] + ny * half[1] + up * half[2], 0, 1)
    if glossy:
        # Film mengilap memantulkan kotak lampu di kiri: garis kilap tegak pada sisi gembungan, ditambah kilau tajam.
        shine = 0.3 * facing ** 90 + (0.11 * np.exp(-((nx + 0.4) / 0.1) ** 2) + 0.04 * np.exp(-((nx - 0.45) / 0.12) ** 2)) * (1 - seal)
    else:
        shine = 0.035 * facing ** 6
    return to_image(rgb + shine[..., None], body)


def stand_shadow(scene: Scene, alpha: np.ndarray, origin, ground: float, footprint, a=0.4, b=0.09, strength=0.6) -> None:
    """Bayangan benda yang berdiri di lantai studio: siluet direbahkan ke kanan belakang (makin jauh makin lembut) dan
    bayangan kontak berbentuk elips `footprint` (x0, x1, tinggi) di garis lantai."""
    tall = ground - origin[1]
    rx0, ry0 = max(0, origin[0] - 30), max(0, origin[1] - 30)
    rx1, ry1 = min(scene.w, origin[0] + alpha.shape[1] + round(a * tall) + 90), min(scene.h, round(ground) + 60)
    region, g = (rx1 - rx0, ry1 - ry0), ground - ry0
    canvas = Image.new("L", region, 0)
    canvas.paste(Image.fromarray(np.rint(np.clip(alpha, 0, 1) * 255).astype(np.uint8)), (origin[0] - rx0, origin[1] - ry0))
    cast = canvas.transform(region, Image.AFFINE, (1, a / b, -a / b * g, 0, 1 / b, g * (1 - 1 / b)), Image.BILINEAR)
    cast = np.asarray(cast, np.float32) / 255
    reach = np.clip((g - np.arange(region[1], dtype=np.float32)[:, None]) / (b * tall), 0, 1)
    x0, x1, depth = footprint
    contact = mask(region, ellipses=[(x0, ground - depth / 2, x1, ground + depth / 2)], offset=(rx0, ry0))
    factor = 1 - strength * (blur(cast, 3) * (1 - reach) + blur(cast, 16) * reach) * (1 - 0.6 * reach)
    scene.rgb[ry0:ry1, rx0:rx1] *= (factor * (1 - 0.8 * blur(contact, 3)) * (1 - 0.45 * blur(contact, 20)))[..., None]


# ---------- Papan nama neon box di dinding bata (senja) ----------
def bricks(rng, x: np.ndarray, z: np.ndarray, paint: str, size=(92.0, 30.0), joint=4.0) -> tuple[np.ndarray, np.ndarray]:
    """Albedo dan tinggi relief dinding bata bercat pada koordinat dinding (x, z)."""
    bw, bh = size
    row = np.floor(z / bh)
    along = x + np.mod(row, 2) * bw / 2
    col = np.floor(along / bw)
    fx, fz = along - col * bw, z - row * bh
    edge = np.minimum(np.minimum(fx, bw - fx), np.minimum(fz, bh - fz))
    mortar = smoothstep(joint, 0.35 * joint, edge)
    tones = 1 + 0.08 * rng.standard_normal(997)
    tone = tones[np.mod(row * 61 + col * 127, 997).astype(np.int64)]
    grain = noise(rng, x.shape, 1)
    albedo = lin(paint) * ((tone * (1 - mortar) + 0.78 * mortar) * (1 + 0.05 * grain + 0.06 * noise(rng, x.shape, 9)))[..., None]
    return albedo.astype(np.float32), (2.4 * (1 - mortar) + 0.35 * grain).astype(np.float32)


class Lightbox:
    """Neon box menempel di dinding (bidang y = 0): muka akrilik bercahaya berlogo dan rangka logam di sisinya."""

    def __init__(self, center, size, depth):
        self.center, self.size, self.depth = center, size, depth
        self.box = cuboid((center[0], -depth / 2), 0, (size[0], depth), center[1] - size[1] / 2, center[1] + size[1] / 2)

    def glow(self, x: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Cahaya muka papan yang jatuh ke dinding di sekitarnya, menurun menurut jarak dari tepi papan."""
        dx = np.maximum(np.abs(x - self.center[0]) - self.size[0] / 2, 0)
        dz = np.maximum(np.abs(z - self.center[1]) - self.size[1] / 2, 0)
        distance = np.sqrt(dx * dx + dz * dz)
        return 0.75 * np.exp(-distance / 70) + 0.3 * np.exp(-distance / 260)

    def draw(self, scene: Scene, camera: Camera, logos: Logos, acrylic: str, metal: str) -> None:
        w, h = self.size
        b, trim = self.box, 9.0
        fill(scene, hull(camera.project(b)), lin(metal) * 0.2)

        def rim(u, v, p):
            # Sisi rangka gelap, makin terang mendekati muka yang bercahaya (y = -depth) dan berkilap memanjang.
            near = np.exp(-(p[..., 1] + self.depth) / 7)
            return 0.3 + 0.55 * near + 0.1 * np.exp(-((p[..., 2] - self.center[1]) / (0.3 * h)) ** 2)

        for corners, extent in (((b[0], b[1], b[2], b[3]), (w, self.depth)), ([b[i] for i in SIDES["kiri"]], (self.depth, h)),
                                ([b[i] for i in SIDES["kanan"]], (self.depth, h)), ([b[i] for i in SIDES["atas"]], (w, self.depth))):
            face(scene, camera, corners, extent, printed(scene.rng, metal, extent, fiber=0.02), rim, gloss=0.05)
        art = premultiplied(logos.fit("penuh", (0.8 * w, 0.66 * h), "warna", acrylic))
        at = ((w - art.shape[1]) / 2, (h - art.shape[0]) / 2)
        sheet = printed(scene.rng, acrylic, (w, h), art, at, fiber=0.004)
        frame_rgb = lin(metal) * 0.5

        def acrylic_face(u, v):
            inside = (smoothstep(trim - 0.5, trim + 0.5, np.minimum(u, w - u)) * smoothstep(trim - 0.5, trim + 0.5, np.minimum(v, h - v)))[..., None]
            # Lampu LED di balik akrilik: tengah sedikit lebih terang daripada tepi.
            hot = (1.02 + 0.1 * np.exp(-((u - w / 2) / (0.45 * w)) ** 2 - ((v - h / 2) / (0.6 * h)) ** 2))[..., None]
            return sheet(u, v) * hot * inside + frame_rgb * (1 - inside)

        quad = face(scene, camera, [b[i] for i in SIDES["depan"]], (w, h), acrylic_face, lit=False)
        if quad is None:
            return
        # Pendar di sekitar muka papan (cahaya terang menyebar di lensa kamera); muka sendiri tidak ikut agar warna logo utuh.
        x0, y0, x1, y1 = frame(scene, quad, 90)
        shine = mask((x1 - x0, y1 - y0), [quad], offset=(x0, y0))
        bloom = (0.22 * blur(shine, 5) + 0.18 * blur(shine, 26)) * (1 - shine)
        scene.rgb[y0:y1, x0:x1] += (bloom[..., None] * (0.6 * lin(acrylic) + 0.4)).astype(np.float32)


# Jenis usaha dibaca dari kata kunci profil: bidang, lalu produk, lalu nama usaha. Pada satu teks, jenis yang disebut paling
# awal menang; bila sama awal, urutan di bawah yang menang (mis. "kopi bubuk" adalah produk kemasan, bukan kedai minuman).
KINDS = {
    "kemasan": r"biji kopi|kopi bubuk|bubuk kopi|roaster|roastery|teh celup|teh kering|keripik|kripik|camilan|cemilan|snack"
               r"|kerupuk|krupuk|peyek|basreng|makaroni|frozen|makanan beku|bumbu|rempah|sambal|abon|dendeng|kacang|granola"
               r"|oleh-oleh|oleh oleh|gula aren|gula semut|\bberas\b|kurma|dodol|manisan|permen|cokelat|coklat|\bmadu\b",
    "minuman": r"\bkopi|coffee|\bkafe|\bcafe|\bteh\b|\btea\b|boba|\bjus\b|juice|minum|\bes\b|smoothie|milkshake|matcha|jamu"
               r"|wedang|\bsusu\b",
    "makanan": r"\bkue|\broti|bakery|bakeri|\bcake|brownies|donat|donut|pastry|pastri|dessert|\bbolu|\btart|cookies|kukis"
               r"|martabak|pizza|burger|\bnasi|\bayam|bebek|\bsate|bakso|\bmie?\b|seblak|dimsum|siomay|katering|catering|makan"
               r"|kuliner|masakan|restoran|\bresto|\blauk|sushi|steak|kebab|geprek|pecel|gudeg|rendang|\bsoto|\bfood",
    "fashion": r"baju|pakaian|busana|batik|\bkaos|t-?shirt|kemeja|hijab|jilbab|kerudung|gamis|mukena|distro|butik|boutique"
               r"|konveksi|fashion|sepatu|sandal|\btas\b|dompet|aksesoris|perhiasan|jam tangan|\btopi|jaket|celana|rajut|tenun"
               r"|songket|\bkain\b|\bjahit",
    "jasa": r"laundry|binatu|bengkel|servis|service|salon|barber|pangkas|\bspa\b|pijat|klinik|dokter|\bgigi|cuci mobil"
            r"|cuci motor|cuci sepatu|cleaning|rental|\bsewa|travel|\btour|wisata|ekspedisi|kurir|logistik|fotografi|\bfoto"
            r"|percetakan|sablon|desain|design|agensi|agency|konsultan|\bjasa|kursus|\bles\b|bimbel|bimbingan|sekolah|akademi"
            r"|pelatihan|pendidikan|edukasi|aplikasi|software|teknologi|digital|startup|properti|\bkos\b|penginapan|hotel"
            r"|homestay|wedding|pernikahan|\bevent|organizer|\bgym|fitness|yoga|futsal|notaris|hukum|akuntan|asuransi"
            r"|kontraktor|renovasi|arsitek|interior|tukang|otomotif|mobil|motor|showroom|dealer",
}
# Kata umum hanya dipakai bila tidak ada jenis yang lebih khusus pada teks yang sama ("toko kue" tetap usaha makanan).
SHOP = (r"\btoko|\bkios|warung|minimarket|grosir|sembako|swalayan|apotek|petshop|pet shop|florist|bunga|ponsel|\bhp\b"
        r"|elektronik|mainan|\bbuku|alat tulis|\batk\b|kosmetik|skincare|kecantikan|parfum|sabun")
BAKERY = r"\bkue|\broti|bakery|bakeri|\bcake|brownies|donat|donut|pastry|pastri|dessert|\bbolu|\btart|cookies|kukis"
MOCKUP_SETS = {
    "minuman": ("kaos", "cup", "instagram", "kartu_nama"),
    "makanan": ("kotak", "tas", "instagram", "kartu_nama"),
    "kemasan": ("pouch", "tas", "instagram", "kartu_nama"),
    "fashion": ("kaos", "tas", "instagram", "kartu_nama"),
    "toko": ("neon_box", "tas", "instagram", "kartu_nama"),
    "jasa": ("neon_box", "kaos", "instagram", "kartu_nama"),
}
CATALOG = {
    "kaos": ("Kaos", "Kaos putih dan kaos gelap yang dibentangkan; sablon logo mengikuti lipatan dan tekstur kain.", "_shirt"),
    "cup": ("Cup", "Gelas kertas bertutup: logo berwarna pada gelas terang dan logo putih pada gelas warna utama.", "_cup"),
    "kotak": ("Kotak kue", "Dua kotak karton bertutup di atas meja: logo berwarna pada kotak terang dan logo putih pada kotak "
              "warna utama.", "_box"),
    "tas": ("Tas belanja", "Tas kertas bertali pilin: logo berwarna pada tas terang dan logo putih pada tas warna utama.", "_bag"),
    "pouch": ("Kemasan pouch", "Pouch berdiri berisi produk, lengkap dengan segel dan ritsleting; logo dan nama produk tercetak "
              "mengikuti gembungan kemasan.", "_pouch"),
    "neon_box": ("Papan nama", "Neon box menyala di dinding bata saat senja; logo tampil pada muka akrilik bercahaya.", "_sign"),
    "instagram": ("Postingan Instagram", "Postingan persegi dengan logo dan tagline, tampil di layar ponsel.", "_instagram"),
    "kartu_nama": ("Kartu nama", "Tumpukan kartu nama sisi depan dan belakang di atas meja, dengan data contoh.", "_card"),
}


def business_kind(profile: dict) -> str:
    """Jenis usaha untuk memilih mockup: minuman, makanan, kemasan, fashion, toko, atau jasa (bawaan)."""
    for text in (profile.get("bidang"), profile.get("produk"), profile.get("nama_usaha")):
        text = (text or "").lower()
        found = [(match.start(), order, kind) for order, (kind, pattern) in enumerate(KINDS.items())
                 if (match := re.search(pattern, text))]
        if found:
            return min(found)[2]
        if re.search(SHOP, text):
            return "toko"
    return "jasa"


def product_label(profile: dict) -> str:
    """Nama produk utama untuk teks kemasan, mis. "keripik pisang dan kopi bubuk" menjadi "Keripik pisang"."""
    first = re.split(r"[,;/(&]|\bdan\b|\batau\b|\bserta\b", profile.get("produk") or "")[0].strip(" .-")
    text = first or (profile.get("bidang") or "").strip() or "Produk unggulan"
    return (text[:1].upper() + text[1:])[:28].strip()


class MockupModule:
    """Modul kode: merender logo secara realistis pada media yang sesuai jenis usaha (mis. kotak kue dan tas belanja untuk
    usaha makanan, cup dan kaos untuk kedai minuman, pouch untuk camilan, neon box untuk usaha jasa), ditambah postingan
    Instagram di ponsel dan kartu nama."""

    name = "mockup_modul"
    title = "Modul Mockup"

    def plan(self, profile: dict) -> list[tuple[str, str, str]]:
        """(kunci, judul, deskripsi) keempat mockup untuk profil brand."""
        texts = " ".join((profile.get(field) or "") for field in ("bidang", "produk", "nama_usaha")).lower()
        items = []
        for key in MOCKUP_SETS[business_kind(profile)]:
            title, description, _ = CATALOG[key]
            if key == "kotak" and not re.search(BAKERY, texts):
                title = "Kotak makanan"
            items.append((key, title, description))
        return items

    def run(self, state: dict, ctx: Context) -> list[dict]:
        pid = state["id"]
        ctx.assets.clear_prefix(pid, "mockup")
        kit = LogoKit(state, ctx)
        logos, palette = Logos(kit), kit.palette
        profile = state.get("profil") or {}
        name = brand_name(state)
        tagline = (state.get("strategi") or {}).get("tagline", [""])[0]
        field, product = profile.get("bidang") or "", product_label(profile)
        results = []
        for key, title, description in self.plan(profile):
            path = f"mockup/{key}.png"
            build = getattr(self, CATALOG[key][2])
            ctx.assets.save(pid, path, build(logos, palette, name, tagline, field, product))
            results.append({"path": path, "judul": title, "deskripsi": description})
        return results

    def _shirt(self, logos, palette, name, tagline, field, product):
        rng = np.random.default_rng(101)
        scene = Scene(surface(rng, (1600, 900), "#D9D4CC", mottle=0.05, grain=0.018, pores=0.25), 102)
        for fabric, treatment, center, angle, mirror in (("#F4F4F1", "warna", (420, 452), -4.0, False),
                                                         (palette["dark"], "putih", (1180, 446), 3.5, True)):
            tile = shirt(logos, fabric, treatment, palette["primary"], rng, mirror)
            scene.place(turn(tile, angle), center, shadows=((4, 7, 9, 0.3), (1, 2, 2, 0.25)))
        return scene.png()

    def _cup(self, logos, palette, name, tagline, field, product):
        rng = np.random.default_rng(201)
        scene = Scene(studio(rng, (1600, 900), 560, "#D6D2CC", "#E9E6E1"), 202)
        paper_cup(scene, logos, rng, 530, palette["light"], "#1D1E21", "warna")
        paper_cup(scene, logos, rng, 1070, palette["primary"], "#F2F2F0", "putih")
        return scene.png(vignette=0.32)

    def _instagram(self, logos, palette, name, tagline, field, product):
        rng = np.random.default_rng(301)
        scene = Scene(surface(rng, (1080, 1080), "#E2DDD5", mottle=0.045, grain=0.016), 302)
        device = phone(phone_screen(logos, palette, name, tagline, field))
        scene.place(turn(device, -5, SS), (540, 540), shadows=((10, 18, 22, 0.42), (2, 3, 3, 0.4)))
        return scene.png(vignette=0.25)

    def _card(self, logos, palette, name, tagline, field, product):
        rng = np.random.default_rng(401)
        scene = Scene(surface(rng, (1400, 900), "#BDB6AC", mottle=0.06, grain=0.022, pores=0.3), 402)
        for side, stack in CARD_STACKS.items():
            for index, (center, angle) in enumerate(stack):
                card = card_face(logos, palette, side, printed=index == len(stack) - 1)
                shadows = ((6, 10, 14, 0.32), (1, 2, 2.5, 0.38)) if index == 0 else ((1, 1, 1.5, 0.3),)
                scene.edges(*scene.place(turn(card, angle, SS), center, shadows, grain=0.025))
        return scene.png()

    def _box(self, logos, palette, name, tagline, field, product):
        rng = np.random.default_rng(501)
        size = (1600, 900)
        camera = Camera(size, (40, 0, 60), 32, 2500)
        scene = Scene(surface(rng, size, "#D9D3CA", mottle=0.05, grain=0.016, pores=0.15), 502)
        boxes = [(Carton((-250, 120), -26, (430, 430), 170, 64), palette["light"], "warna"),
                 (Carton((330, -130), -12, (290, 290), 118, 46), palette["primary"], "putih")]
        for box, _, _ in boxes:
            box.shadow(scene, camera)
        for box, paper, treatment in boxes:
            box.draw(scene, camera, logos, rng, paper, treatment)
        return scene.png()

    def _bag(self, logos, palette, name, tagline, field, product):
        rng = np.random.default_rng(601)
        size = (1600, 900)
        camera = Camera(size, (20, 0, 250), 13, 3000)
        scene = Scene(studio(rng, size, 600, "#D6D2CC", "#E9E6E1"), 602)
        bags = [(Bag((-270, 70), -18, (330, 160), 410, 150), palette["light"], palette["light"], palette["primary"], "warna"),
                (Bag((290, -60), -32, (290, 140), 350, 130), palette["primary"], "#C9A77C", palette["light"], "putih")]
        for bag, *_ in bags:
            bag.shadow(scene, camera)
        for bag, paper, inside, rope, treatment in bags:
            bag.draw(scene, camera, logos, rng, paper, inside, rope, treatment)
        return scene.png(vignette=0.3)

    def _pouch(self, logos, palette, name, tagline, field, product):
        rng = np.random.default_rng(701)
        scene = Scene(studio(rng, (1600, 900), 560, "#D6D2CC", "#E9E6E1"), 702)
        lines = (product, "Berat bersih 250 g")
        # Pouch kanan berdiri sedikit lebih jauh (lebih kecil dan lebih tinggi di gambar), jadi digambar lebih dulu.
        for film, treatment, ink, glossy, cx, ground, scale in ((palette["primary"], "putih", "#FFFFFF", True, 1060, 748, 0.9),
                                                               (palette["light"], "warna", palette["dark"], False, 545, 776, 1.0)):
            image = pouch(logos, film, treatment, ink, lines, glossy, rng)
            if scale != 1:
                image = image.convert("RGBa").resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS).convert("RGBA")
            origin = (round(cx - image.width / 2), round(ground - image.height + 9 * scale))
            half = POUCH[0] / 2 * scale
            stand_shadow(scene, np.asarray(image.getchannel("A"), np.float32) / 255, origin, ground,
                         (cx - half + 6, cx + half - 6, 16 * scale))
            scene.edges(*scene.place(image, (origin[0] + image.width / 2, origin[1] + image.height / 2)), light=0.1, dark=0.25)
        return scene.png(vignette=0.32)

    def _sign(self, logos, palette, name, tagline, field, product):
        rng = np.random.default_rng(801)
        size = (1600, 900)
        camera = Camera(size, (60, 0, 20), -7, 2600, azimuth=18)
        sign = Lightbox((60, 20), (780, 250), 64)
        yy, xx = np.mgrid[0:size[1], 0:size[0]].astype(np.float64) + 0.5
        x, z = camera.wall(xx, yy)
        albedo, height = bricks(rng, x, z, "#6A655F")
        diffuse, _ = relief(height)
        # Senja: cahaya langit redup kebiruan dari atas, ditambah cahaya papan yang jatuh ke dinding di sekitarnya.
        sky = (0.16 + 0.1 * smoothstep(-500, 500, z)) * np.clip(diffuse, 0.2, 2)
        glow = sign.glow(x, z) * (0.6 + 0.4 * np.clip(diffuse, 0, 1.5))
        rgb = albedo * (sky[..., None] * np.array([0.82, 0.9, 1.08]) + glow[..., None] * (0.45 + 0.55 * lin(palette["light"])))
        scene = Scene(rgb.astype(np.float32), 802)
        back = camera.project([sign.box[i] for i in (3, 2, 6, 7)])
        x0, y0, x1, y1 = frame(scene, back, 40)
        touch = mask((x1 - x0, y1 - y0), [back], offset=(x0, y0))
        scene.rgb[y0:y1, x0:x1] *= (1 - 0.45 * blur(touch, 4) - 0.2 * blur(touch, 14))[..., None]
        sign.draw(scene, camera, logos, palette["light"], "#2A2C30")
        return scene.png(falloff=0.05, vignette=0.4)
