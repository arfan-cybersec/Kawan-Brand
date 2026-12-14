import re

from app.agents.base import Context, UNTRUSTED_NOTICE, data_block
from app.models import Adjustments, AgentError, RevisionPlan, SymbolRevisionPlan, clean
from app.render.fonts import LOGO_FONTS
from app.render.mark import BADGES, LAYOUTS


MOTIF_WORDS = {
    "daun": "leaf", "tumbuhan": "leaf", "cangkir": "cup", "gelas": "cup", "kopi": "cup", "heksagon": "hex",
    "segi enam": "hex", "tetes": "drop", "air": "drop", "buku": "book", "bintang": "spark", "percikan": "spark",
    "gunung": "mountain", "ombak": "wave", "gelombang": "wave", "mangkuk": "bowl", "rumah": "house",
    "inisial": "monogram", "monogram": "monogram", "huruf pertama": "monogram",
}
CLAUSES = {
    "warm": "warmer color palette", "cool": "cooler color palette", "simple": "simpler, fewer details",
    "modern": "more modern, clean geometric look", "premium": "more luxurious and elegant",
    "playful": "more cheerful and playful", "bright": "brighter colors", "dark": "deeper, darker colors",
    "soft": "softer, muted colors", "bigger": "larger symbol", "smaller": "smaller symbol",
    "horizontal": "horizontal layout with the symbol on the left", "stacked": "stacked layout with the symbol above the text",
    "emblem": "a round seal containing the symbol and the name", "plakat": "a long rounded label with the symbol and the name",
    "kata": "a large wordmark with a small symbol on a decorative rule", "nobadge": "no badge shape behind the symbol",
    "badge": "a badge shape behind the symbol",
    "ribbon": "the symbol sitting on a banner ribbon that carries the name", "blok": "a square icon tile next to a dark name tile",
    "apit": "the symbol in the middle with the name split on both sides", "kartu": "a framed label with the symbol badge on its top edge",
    "tingkat": "a two-tier name (small first word above a large second part) beside the symbol",
    "upper": "all capital letters", "lower": "all lowercase letters",
}
# Bentuk lencana yang disebut klien (kata kunci -> nilai Adjustments.badge); frasa yang lebih panjang dicocokkan lebih dulu.
BADGE_WORDS = {
    "lencana bulat": "circle", "lingkaran": "circle", "bulat": "circle", "lencana kotak": "square", "persegi": "square",
    "kotak": "square", "perisai": "shield", "tameng": "shield", "lengkung": "arch", "segi delapan": "octagon", "heksagon": "hex",
    "segi enam tegak": "hexv", "segi enam": "hex", "segi lima": "pentagon", "pentagon": "pentagon", "belah ketupat": "diamond",
    "wajik": "diamond", "bergerigi": "scallop", "gerigi": "scallop",
}


PLAN_FORMAT = (
    "Anda Logo Designer yang menangani revisi klien. Ubah permintaan revisi menjadi JSON "
    "{\"penyesuaian\": {warmth(-2..2), saturation(-0.6..0.6), lightness(-0.3..0.3), simplify(0..2), "
    "font(sans|serif|rounded|display|" + "|".join(LOGO_FONTS) + "|null), layout(" + "|".join(LAYOUTS) + "|null), "
    "badge(none|" + "|".join(BADGES) + "|null), motif(string|null), "
    "mark_scale(0.7..1.25), case(upper|lower|asis|null)}, \"prompt_tambahan\": \"kalimat Inggris singkat\""
)
LIBRARY_RULE = "}. Motif yang valid: monogram, leaf, cup, hex, drop, book, spark, mountain, wave, bowl, house. "
FONT_RULE = "Font logo: " + ", ".join(f"{key} ({item['watak']})" for key, item in LOGO_FONTS.items()) + ". "
AI_SYMBOL_RULE = (
    ", \"gambar_ulang\": true|false}. Simbol logo dirancang ulang oleh AI, jadi biarkan motif null dan isi gambar_ulang true "
    "bila klien meminta mengubah BENTUK simbol (mengganti objek, menambah atau mengurangi bagian gambar, mengubah gaya "
    "gambar); isi false bila klien hanya meminta warna, font, tata letak, ukuran, atau huruf. "
)


def _has(text: str, *words: str) -> bool:
    return any(re.search(rf"(?<![a-z]){re.escape(word)}", text) for word in words)


def merge(current: dict, new: Adjustments) -> dict:
    """Menggabungkan penyesuaian baru ke penyesuaian kumulatif konsep."""
    base = Adjustments.model_validate(current or {})
    merged = base.model_copy(update={
        "warmth": max(-2, min(2, base.warmth + new.warmth)),
        "saturation": max(-0.6, min(0.6, base.saturation + new.saturation)),
        "lightness": max(-0.3, min(0.3, base.lightness + new.lightness)),
        "simplify": max(base.simplify, new.simplify),
        "mark_scale": max(0.7, min(1.25, base.mark_scale * new.mark_scale)),
        "font": new.font or base.font, "layout": new.layout or base.layout, "badge": new.badge or base.badge,
        "motif": new.motif or base.motif, "case": new.case or base.case,
    })
    return merged.model_dump()


class RevisionPlanner:
    """Menerjemahkan permintaan revisi klien menjadi penyesuaian desain. Dipakai Logo Designer Agent."""

    def run(self, feedback: str, current: dict, base_prompt: str, ctx: Context, ai_symbol: bool = False) -> dict:
        """ai_symbol: simbol logo dirancang model bahasa, sehingga perubahan bentuk dikerjakan dengan menggambar ulang."""
        feedback = clean(feedback, 300)
        if len(feedback) < 3:
            raise AgentError("Tulis permintaan revisi dengan jelas, misalnya \"lebih modern\" atau \"warna lebih hangat\".")
        redraw = False
        if not ctx.llm.mock:
            plan = ctx.llm.json(PLAN_FORMAT + (AI_SYMBOL_RULE if ai_symbol else LIBRARY_RULE) + FONT_RULE + UNTRUSTED_NOTICE,
                                data_block({"revisi": feedback}), SymbolRevisionPlan if ai_symbol else RevisionPlan)
            adjustments, extra = plan.penyesuaian, plan.prompt_tambahan
            redraw = ai_symbol and plan.gambar_ulang
        else:
            adjustments, extra = self._parse(feedback.lower())
        cumulative = merge(current, adjustments)
        if redraw:
            cumulative["motif"] = None
        prompt = (base_prompt + " Revision request: " + extra) if extra else base_prompt
        return {"penyesuaian": cumulative, "prompt": prompt[:3800], "gambar_ulang": redraw, "umpan_balik": feedback,
                "ringkasan": extra or ("Simbol digambar ulang." if redraw else "Penyesuaian diterapkan.")}

    def _parse(self, text: str) -> tuple[Adjustments, str]:
        values: dict = {}
        clauses: list[str] = []

        def note(key: str) -> None:
            clauses.append(CLAUSES[key])

        if _has(text, "hangat"):
            values["warmth"] = 1; note("warm")
        if _has(text, "dingin", "sejuk"):
            values["warmth"] = -1; note("cool")
        if _has(text, "sederhana", "simpel", "minimalis", "polos"):
            values["simplify"] = 2; values["font"] = "sans"; note("simple")
        if _has(text, "modern", "kekinian"):
            values["font"] = "sans"; values["simplify"] = max(values.get("simplify", 0), 1); note("modern")
        if _has(text, "mewah", "premium", "elegan"):
            values["font"] = "serif"; values["case"] = "upper"; values["lightness"] = -0.05; note("premium")
        if _has(text, "ceria", "playful", "lucu"):
            values["font"] = "rounded"; values["saturation"] = 0.15; note("playful")
        if _has(text, "tradisional", "klasik"):
            values["font"] = "serif"
        if _has(text, "cerah", "terang"):
            values["lightness"] = 0.08; values["saturation"] = max(values.get("saturation", 0), 0.1); note("bright")
        if _has(text, "gelap", "pekat"):
            values["lightness"] = -0.08; note("dark")
        if _has(text, "pucat", "kalem", "lembut", "soft", "pastel"):
            values["saturation"] = -0.2; note("soft")
        if re.search(r"(lebih )?besar", text) and _has(text, "ikon", "simbol", "logo", "gambar"):
            values["mark_scale"] = 1.15; note("bigger")
        if re.search(r"(lebih )?kecil", text) and _has(text, "ikon", "simbol", "logo", "gambar"):
            values["mark_scale"] = 0.85; note("smaller")
        if _has(text, "horizontal", "menyamping", "sejajar"):
            values["layout"] = "horizontal"; note("horizontal")
        if _has(text, "vertikal", "bertumpuk", "tumpuk"):
            values["layout"] = "stacked"; note("stacked")
        if _has(text, "emblem", "segel", "stempel"):
            values["layout"] = "emblem"; note("emblem")
        if _has(text, "pita", "ribbon", "selempang", "spanduk"):
            values["layout"] = "ribbon"; note("ribbon")
        if _has(text, "label", "plakat"):
            values["layout"] = "plakat"; note("plakat")
        if _has(text, "blok", "dua kotak"):
            values["layout"] = "blok"; note("blok")
        if _has(text, "diapit", "apit", "nama terbelah"):
            values["layout"] = "apit"; note("apit")
        if _has(text, "papan nama", "label berbingkai", "bentuk kartu"):
            values["layout"] = "kartu"; note("kartu")
        if _has(text, "dua tingkat", "bertingkat"):
            values["layout"] = "tingkat"; note("tingkat")
        if _has(text, "tipografi", "wordmark", "hanya huruf"):
            values["layout"] = "kata"; note("kata")
        if _has(text, "tanpa lencana", "tanpa lingkaran", "tanpa bingkai", "tanpa latar", "hapus lingkaran", "hilangkan lingkaran", "tanpa kotak"):
            values["badge"] = "none"; note("nobadge")
        elif _has(text, "lencana", "bingkai", "latar", "lingkaran"):
            for word, shape in sorted(BADGE_WORDS.items(), key=lambda item: -len(item[0])):
                if _has(text, word):
                    values["badge"] = shape; note("badge")
                    break
        if _has(text, "huruf besar", "kapital", "uppercase"):
            values["case"] = "upper"; note("upper")
        if _has(text, "huruf kecil", "lowercase"):
            values["case"] = "lower"; note("lower")
        if re.search(r"(ganti|ubah|pakai|gunakan|ikon|simbol|motif)", text):
            for word, motif in sorted(MOTIF_WORDS.items(), key=lambda item: -len(item[0])):
                if _has(text, word):
                    values["motif"] = motif
                    clauses.append(f"symbol changed to: {word}")
                    break
        if not values:
            raise AgentError(
                "Permintaan revisi belum dapat dipahami pada mode mock. Coba misalnya: \"lebih modern\", "
                "\"warna lebih hangat\", \"lebih sederhana\", \"ikon lebih besar\", \"ganti simbol jadi daun\", "
                "\"tata letak horizontal\", \"tanpa lencana\", atau \"pakai segel\".")
        return Adjustments(**values), "; ".join(dict.fromkeys(clauses)).capitalize() + "."
