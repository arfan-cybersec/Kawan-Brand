"""Ideasi konsep logo seperti studio identitas: banyak gagasan dulu, buang klise, lalu kurasi oleh Creative Director.

Tom Geismar (Chermayeff & Geismar & Haviv) dan studi literatur di docs/ menunjukkan bahwa logo generik lahir dari gagasan
pertama yang klise. Modul ini (dipakai Logo Designer profesional, LOGO_PRO) meminta model bahasa menulis sekitar sepuluh gagasan
dari pendekatan berbeda (makna nama, cerita merek, bahan atau proses, tempat dan budaya, sifat, huruf awal, dua makna), masing-
masing dengan alasan mengapa gagasan itu hanya cocok untuk merek ini. Kode membuang gagasan yang memakai objek klise bidang
usaha, lalu Creative Director menilai semuanya dan memilih empat yang terbaik dan saling berbeda untuk empat arah desain.
"""
import logging
import re
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.agents.base import Context, UNTRUSTED_NOTICE, data_block
from app.models import ConceptPlanDraft, clean

logger = logging.getLogger("studio")

IDEAS = 10
APPROACHES = ("makna_nama", "cerita", "bahan_proses", "tempat_budaya", "sifat", "huruf_awal", "dua_makna")
# Kata pada frasa klise yang terlalu umum untuk dijadikan penanda klise (mis. "tiga garis uap": yang khas adalah "uap").
GENERIC = {"tiga", "dua", "satu", "garis", "bentuk", "siluet", "generik", "tunggal", "berpasangan", "atau", "dengan", "dalam", "berisi",
           "bulat", "terbuka", "naik", "literal", "simetris", "lengkap", "dan", "yang", "untuk", "dari", "atas"}

IDEATE_SYSTEM = (
    "Anda Logo Designer senior di studio identitas untuk UMKM Indonesia. TUGAS: IDEASI KONSEP LOGO. Seperti desainer yang mengisi "
    "dinding sketsa sebelum memilih, tulis {n} gagasan simbol logo yang berbeda-beda untuk merek pada DATA. "
    "CARA BERPIKIR: (1) bedah NAMA usaha lebih dulu: arti setiap kata, asal bahasa, bunyi, huruf awal yang khas, dan asosiasinya; "
    "tulis hasilnya di makna_nama. (2) bila DATA memuat cerita (makna nama, asal-usul, tokoh, tempat, atau keunggulan), gagasan "
    "terbaik lahir dari sana. (3) sebarkan gagasan ke pendekatan berbeda: makna_nama, cerita, bahan_proses (bahan, alat, atau proses "
    "khas produk), tempat_budaya (tempat atau budaya yang melekat; ambil prinsip visualnya, bukan motif tempelan), sifat (sifat merek "
    "diabstraksikan menjadi bentuk geometris), huruf_awal (huruf awal nama menyatu dengan objek), dan dua_makna (satu bentuk dengan "
    "dua tafsir yang sama-sama relevan); paling sedikit empat pendekatan berbeda. "
    "LARANGAN: objek_klise adalah objek yang dipakai hampir semua usaha di bidang ini; JANGAN memakai satu pun sebagai subjek, "
    "termasuk variasinya. Gagasan harus berbeda dari logo pesaing dan tidak boleh memberi kesan_dihindari. "
    "Setiap gagasan berisi: subjek (objek atau metafora yang digambar, frasa pendek yang spesifik seperti \"daun pisang "
    "menggulung\"), kategori (SATU dari: {kategori}), pendekatan (SATU dari: {pendekatan}), gagasan (satu kalimat untuk klien tentang "
    "apa yang digambar dan kesannya, tanpa istilah teknis, tanpa menyebut warna, huruf, atau susunan), alasan_khas (mengapa gagasan "
    "ini hanya cocok untuk merek ini dan tidak bisa dipasang pada usaha lain di bidang yang sama; rujuk nama atau cerita), dan "
    "inggris (frasa Inggris pendek untuk subjek). Uji setiap gagasan: dapat digambar sebagai siluet datar sederhana dari bentuk "
    "geometris dan tetap dikenali pada 32 px; bila tidak, ganti. "
    "Keluarkan JSON {{\"makna_nama\": \"...\", \"gagasan\": [{{\"subjek\": \"...\", \"kategori\": \"...\", \"pendekatan\": \"...\", "
    "\"gagasan\": \"...\", \"alasan_khas\": \"...\", \"inggris\": \"...\"}}]}}. "
)
CURATE_SYSTEM = (
    "Anda Creative Director senior di studio identitas. TUGAS: KURASI KONSEP LOGO. DATA memuat gagasan bernomor dari Logo Designer "
    "untuk merek ini dan empat arah desain. Nilai setiap gagasan dengan kritis, skor 1 sampai 10, menurut: khas (hanya cocok untuk "
    "merek ini dan berakar pada nama atau cerita), kuat dan mudah diingat, relevan dengan bidang dan target pasar, berbeda dari "
    "pesaing, tidak memberi kesan_dihindari, dan sederhana untuk digambar sebagai siluet geometris datar. Tandai klise true bila "
    "subjeknya objek yang lazim di bidang ini (lihat objek_klise) atau gagasannya bisa dipasang pada usaha lain tanpa diubah. Lalu "
    "pilih EMPAT gagasan terbaik yang tidak klise dan saling berbeda subjek, kategori, dan pendekatannya, dan tetapkan masing-masing "
    "ke satu arah desain yang paling cocok wataknya (id persis). Boleh mempertajam kalimat gagasan agar lebih spesifik, tetapi jangan "
    "mengganti subjeknya. Keluarkan JSON {\"penilaian\": [{\"no\": 1, \"skor\": 7, \"klise\": false, \"catatan\": \"...\"}], "
    "\"pilihan\": [{\"id\": \"minimalis\", \"no\": 3, \"gagasan\": \"...\"}]}. "
)


class IdeaDraft(BaseModel):
    model_config = ConfigDict(extra="ignore")
    makna_nama: str = ""
    gagasan: list[dict[str, Any]] = Field(min_length=4, max_length=16)


class IdeaReview(BaseModel):
    model_config = ConfigDict(extra="ignore")
    penilaian: list[dict[str, Any]] = Field(default_factory=list)
    pilihan: list[dict[str, Any]] = Field(default_factory=list)


def _text(value: Any, limit: int) -> str:
    return clean(value, limit) if isinstance(value, str) else ""


def _int(value: Any, default: int) -> int:
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return default


def cliche_markers(avoid: list[str], alternatives: list[str]) -> set[str]:
    """Kata penanda objek klise: kata utama setiap frasa klise yang tidak umum dan tidak muncul pada arah alternatif bidang itu
    (mis. "biji" pada klise kopi tidak dipakai karena "biji kopi sebagai bagian huruf awal" adalah alternatif yang sah)."""
    allowed = {word for phrase in alternatives for word in re.findall(r"[a-z]{3,}", phrase.casefold())}
    markers = set()
    for phrase in avoid:
        words = [word for word in re.findall(r"[a-z]{3,}", phrase.casefold()) if word not in GENERIC]
        if words and words[0] not in allowed:
            markers.add(words[0])
    return markers


def is_cliche(subject: str, markers: set[str]) -> bool:
    return bool(set(re.findall(r"[a-z]{3,}", subject.casefold())) & markers)


class IdeaPlanner:
    """Gagasan banyak, saring klise, kurasi, lalu empat konsep berbeda untuk empat arah desain."""

    def __init__(self, categories: tuple[str, ...], clash: Callable[[dict, dict], bool]) -> None:
        self.categories = categories
        self.clash = clash

    def plan(self, ctx: Context, payload: dict, styles: list[str], avoid: list[str], alternatives: list[str]) -> tuple[ConceptPlanDraft, dict]:
        """(rancangan empat konsep, catatan ideasi). ValueError bila gagasan tidak cukup untuk empat konsep yang berbeda."""
        system = (IDEATE_SYSTEM.format(n=IDEAS, kategori=", ".join(self.categories), pendekatan=", ".join(APPROACHES))
                  + UNTRUSTED_NOTICE)
        draft = ctx.llm.json(system, data_block(payload), IdeaDraft)
        ideas = [idea for idea in (self._idea(item) for item in draft.gagasan) if idea]
        markers = cliche_markers(avoid, alternatives)
        blocked = {index for index, idea in enumerate(ideas) if is_cliche(idea["subjek"], markers)}
        review = self._curate(ctx, payload, ideas, draft.makna_nama)
        scores = {_int(item.get("no"), 0) - 1: item for item in (review.penilaian if review else []) if isinstance(item, dict)}
        flagged = blocked | {index for index, item in scores.items() if item.get("klise") is True}
        picks = self._choose(ideas, styles, review.pilihan if review else [], scores, flagged)
        concepts = [{"id": style, "subjek": ideas[index]["subjek"], "kategori": ideas[index]["kategori"],
                     "gagasan": sharpened or ideas[index]["gagasan"], "inggris": ideas[index]["inggris"],
                     "alasan": ideas[index]["alasan_khas"]} for style, (index, sharpened) in picks.items()]
        notes = {"makna_nama": _text(draft.makna_nama, 300), "jumlah": len(ideas), "klise_dibuang": len(flagged),
                 "dikurasi": review is not None}
        return ConceptPlanDraft.model_validate({"konsep": concepts}), notes

    def _idea(self, raw: Any) -> dict | None:
        if not isinstance(raw, dict):
            return None
        subject, idea = _text(raw.get("subjek"), 80), _text(raw.get("gagasan"), 240)
        if len(subject) < 2 or len(idea) < 10:
            return None
        category = _text(raw.get("kategori"), 40).casefold()
        return {"subjek": subject, "kategori": category if category in self.categories else None, "gagasan": idea,
                "pendekatan": _text(raw.get("pendekatan"), 40).casefold(), "alasan_khas": _text(raw.get("alasan_khas"), 240),
                "inggris": _text(raw.get("inggris"), 80) or subject}

    @staticmethod
    def _curate(ctx: Context, payload: dict, ideas: list[dict], meaning: str) -> IdeaReview | None:
        brief = {key: payload[key] for key in ("nama_usaha", "bidang", "produk", "target_pasar", "karakter_brand", "objek_klise",
                                               "arah_desain") if key in payload}
        for key in ("cerita", "pesaing", "kesan_dihindari"):
            if payload.get(key):
                brief[key] = payload[key]
        brief["makna_nama"] = meaning
        brief["gagasan"] = [{"no": number, **{key: idea[key] for key in ("subjek", "kategori", "pendekatan", "gagasan", "alasan_khas")}}
                            for number, idea in enumerate(ideas, 1)]
        try:
            return ctx.llm.json(CURATE_SYSTEM + UNTRUSTED_NOTICE, data_block(brief), IdeaReview)
        except Exception:  # noqa: BLE001 - tanpa kurasi, gagasan dipilih menurut urutan dan keragaman
            logger.warning("Kurasi gagasan logo dilewati.", exc_info=True)
            return None

    def _choose(self, ideas: list[dict], styles: list[str], picks: list, scores: dict, flagged: set[int]) -> dict[str, tuple[int, str]]:
        """Pilihan Creative Director lebih dulu, lalu gagasan berskor tertinggi untuk arah yang tersisa; semuanya harus tidak klise dan
        tidak bentrok (kategori atau subjek) dengan yang sudah dipilih. Gagasan klise hanya dipakai bila gagasan lain habis."""
        chosen: dict[str, tuple[int, str]] = {}

        def fits(index: int) -> bool:
            return (0 <= index < len(ideas) and index not in {item for item, _ in chosen.values()}
                    and not any(self.clash(ideas[index], ideas[other]) for other, _ in chosen.values()))

        for pick in picks:
            if not isinstance(pick, dict):
                continue
            style, index = _text(pick.get("id"), 40).casefold(), _int(pick.get("no"), 0) - 1
            if style in styles and style not in chosen and index not in flagged and fits(index):
                sharpened = _text(pick.get("gagasan"), 240)
                chosen[style] = (index, sharpened if len(sharpened) >= 10 else "")
        ranked = sorted(range(len(ideas)), key=lambda index: (index in flagged, -_int(scores.get(index, {}).get("skor"), 5), index))
        for style in styles:
            if style in chosen:
                continue
            index = next((item for item in ranked if fits(item)), None)
            if index is None:
                raise ValueError("Gagasan logo yang berbeda tidak cukup untuk empat konsep.")
            chosen[style] = (index, "")
        return {style: chosen[style] for style in styles}
