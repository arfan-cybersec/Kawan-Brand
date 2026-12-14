"""Sidik jari spesifikasi logo lama: memastikan perubahan renderer tidak mengubah logo proyek yang sudah ada.

Jalankan `uv run python -m tests.golden_logo` hanya bila perubahan tampilan logo lama memang disengaja; berkas
tests/golden_logo_specs.json lalu diperbarui.
"""
import hashlib
import itertools
import json
from pathlib import Path

from app.render.glyph_ai import shapes_from_model
from app.render.mark import MOTIFS, STYLES, build_logo

GOLDEN = Path(__file__).with_name("golden_logo_specs.json")
PALETTES = {
    "oranye": {"primary": "#C2410C", "secondary": "#7C2D12", "accent": "#F59E0B", "dark": "#1F1410", "light": "#FFFFFF"},
    "biru": {"primary": "#1E88E5", "secondary": "#6FA8DC", "accent": "#F59E0B", "dark": "#10202F", "light": "#FFFFFF"},
}
NAMES = {"pendek": "Kopi Nusa", "panjang": "Warung Tenun Rasa Nusantara Jaya", "escape": 'A & B <x> "q"'}
GLYPHS = {
    "tetes": [{"jenis": "path", "peran": "main", "d": "M0 -90 C40 -40 70 -5 70 30 A70 70 0 0 1 -70 30 C-70 -5 -40 -40 0 -90 Z"},
              {"jenis": "circle", "peran": "cut", "detail": True, "cx": -25, "cy": 35, "r": 10}],
    "segitiga": [{"jenis": "path", "peran": "main", "d": "M-80 40 L0 -80 L80 40 Z"},
                 {"jenis": "rect", "peran": "sub", "x": -60, "y": 50, "w": 120, "h": 20, "rx": 6}],
}
ADJUSTMENTS = [
    {}, {"simplify": 1}, {"simplify": 2}, {"mark_scale": 0.7}, {"mark_scale": 1.25}, {"case": "upper"}, {"case": "lower"},
    {"font": "display"}, {"font": "rounded"}, {"font": "serif", "case": "upper", "simplify": 1}, {"motif": "leaf"},
    {"layout": "horizontal"}, {"layout": "stacked"}, {"layout": "horizontal", "mark_scale": 1.25, "simplify": 1},
]


def digest(spec: dict) -> str:
    return hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:20]


def compute() -> dict[str, str]:
    """Sidik jari logo pustaka tanpa rancangan khusus (jalur lama), untuk banyak kombinasi motif, gaya, tata letak, dan penyesuaian."""
    golden: dict[str, str] = {}
    palette = PALETTES["oranye"]
    for motif, style, layout, variant in itertools.product(MOTIFS[:11], STYLES, ("stacked", "horizontal"), ("penuh", "ikon", "teks")):
        golden[f"lib|{motif}|{style}|{layout}|{variant}"] = digest(build_logo(NAMES["pendek"], motif, style, palette, layout, variant))
    for (label, name), (pal_label, pal) in itertools.product(NAMES.items(), PALETTES.items()):
        for style, layout in itertools.product(STYLES, ("stacked", "horizontal")):
            golden[f"nama|{label}|{pal_label}|{style}|{layout}"] = digest(build_logo(name, "cup", style, pal, layout))
    for index, adjustments in enumerate(ADJUSTMENTS):
        for style, layout, variant in itertools.product(("playful", "premium", "tradisional", "minimalis"), ("stacked", "horizontal"), ("penuh", "ikon")):
            key = f"adj|{index}|{style}|{layout}|{variant}"
            golden[key] = digest(build_logo(NAMES["pendek"], "bowl", style, palette, layout, variant, adjustments))
    for (label, raw), style, layout, variant in itertools.product(GLYPHS.items(), STYLES, ("stacked", "horizontal"), ("penuh", "ikon")):
        shapes = shapes_from_model(raw)
        golden[f"glyph|{label}|{style}|{layout}|{variant}"] = digest(build_logo(NAMES["pendek"], "cup", style, palette, layout, variant, {}, shapes))
        golden[f"glyph-adj|{label}|{style}|{layout}|{variant}"] = digest(
            build_logo(NAMES["panjang"], "cup", style, PALETTES["biru"], layout, variant, {"simplify": 1, "mark_scale": 1.25}, shapes))
    return golden


if __name__ == "__main__":
    GOLDEN.write_text(json.dumps(compute(), indent=0, sort_keys=True), encoding="utf-8")
    print(len(compute()), "entri")
