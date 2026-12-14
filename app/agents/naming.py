"""Usulan nama usaha berbasis aturan, dipakai Interview Agent pada mode mock dan saat wawancara AI beralih ke skrip.

Dengan model bahasa nyata, Interview Agent menulis usulannya sendiri; kode di sini tidak memanggil model. Hasilnya deterministik
untuk profil yang sama, selalu lolos valid_name, dan tidak mengulang nama yang sudah pernah diusulkan.
"""
import random
import re
import zlib
from collections.abc import Iterable

from app.agents.knowledge import INDUSTRIES, detect_industry, preferred_styles
from app.models import valid_name


SUGGEST_COUNT = 5
MAX_ROUNDS = 3
MAX_LENGTH = 26

# Jenis tempat usaha dan kata inti yang menandakan bidangnya, per kunci industri (lihat knowledge.INDUSTRIES).
VENUE = {
    "kopi": ["Kedai", "Warung", "Rumah", "Ruang"], "kuliner": ["Warung", "Dapur", "Kedai", "Meja"],
    "fashion": ["Butik", "Rumah", "Ruang", "Sanggar"], "teknologi": ["Ruang", "Lab", "Studio", "Simpul"],
    "kesehatan": ["Griya", "Rumah", "Taman", "Ruang"], "pendidikan": ["Rumah", "Ruang", "Sanggar", "Akademi"],
    "kecantikan": ["Rumah", "Griya", "Taman", "Ruang"], "properti": ["Griya", "Rumah", "Taman", "Ruang"],
    "keuangan": ["Mitra", "Lumbung", "Rumah", "Ruang"], "wisata": ["Jelajah", "Pesona", "Rumah", "Taman"],
    "pertanian": ["Kebun", "Taman", "Lumbung", "Rumah"], "kreatif": ["Studio", "Ruang", "Sanggar", "Rumah"],
    "umum": ["Rumah", "Ruang", "Mitra", "Sinar"],
}
CORE = {
    "kopi": ["Kopi", "Seduh", "Sangrai"], "kuliner": ["Rasa", "Santap", "Sajian", "Cicip"],
    "fashion": ["Tenun", "Benang", "Busana", "Gaya"], "teknologi": ["Kode", "Piksel", "Sinyal", "Data", "Simpul"],
    "kesehatan": ["Sehat", "Herbal", "Vita", "Racik"], "pendidikan": ["Belajar", "Cendekia", "Pelita", "Ilmu", "Tumbuh"],
    "kecantikan": ["Ayu", "Cantik", "Bunga", "Rawat"], "properti": ["Griya", "Atap", "Bangun", "Hunian"],
    "keuangan": ["Dana", "Arta", "Lumbung", "Cakra"], "wisata": ["Jelajah", "Pesona", "Lintas", "Singgah", "Rantau"],
    "pertanian": ["Tani", "Panen", "Benih", "Subur"], "kreatif": ["Karya", "Cipta", "Rupa", "Ide", "Warna"],
    "umum": ["Karya", "Mitra", "Sinar", "Cipta", "Prima"],
}
# Kata inti yang enak diletakkan di belakang kata puitis ("Senja Seduh") atau berdiri sendiri sebagai nama.
BRANDABLE = {"Seduh", "Rasa", "Tenun", "Kode", "Sehat", "Karya", "Cipta", "Tani", "Dana", "Jelajah", "Ayu", "Griya", "Belajar", "Pelita"}
TONE = ["Senja", "Fajar", "Embun", "Pagi", "Surya", "Cahaya", "Nusa", "Bumi", "Lestari", "Sentosa", "Harmoni", "Asri", "Teduh",
        "Sejuk", "Mutiara", "Permata", "Kencana", "Cempaka", "Kenanga", "Melati", "Berkah", "Tulus", "Mekar", "Selaras",
        "Semesta", "Lintang", "Purnama", "Anggrek"]
FLAVOR = {
    "tradisional": ["Nusantara", "Lestari", "Pusaka", "Kencana", "Cempaka", "Kenanga", "Rempah", "Warisan", "Sri", "Wangi", "Lawas"],
    "premium": ["Prima", "Utama", "Mulia", "Permata", "Kencana", "Adiluhung", "Anggun", "Elok", "Agung", "Pratama"],
    "playful": ["Riang", "Ceria", "Gembira", "Cerah", "Pelangi", "Hore", "Yuk", "Bahagia"],
    "minimalis": ["Murni", "Jernih", "Hening", "Tenang", "Polos", "Lugas"],
}
AUDIENCE = [
    (("mahasiswa", "pelajar", "anak muda", "remaja", "gen z", "kampus", "milenial"), ["Kampus", "Muda"]),
    (("keluarga", "ibu", "anak", "bunda"), ["Keluarga", "Bunda"]),
    (("umkm", "pelaku usaha", "pengusaha"), ["Maju"]),
]
# Kata sifat, kata kerja, dan kata umum yang tidak layak menjadi bagian nama.
GENERIC = {"dengan", "untuk", "yang", "jual", "menjual", "jasa", "produk", "berbagai", "aneka", "macam", "layanan", "khas",
           "makanan", "minuman", "atau", "dari", "para", "toko", "usaha", "tanpa", "serta", "lainnya", "bakar", "goreng",
           "panggang", "rebus", "segar", "murah", "enak", "asli", "halal", "tradisional", "modern", "muslim", "kekinian",
           "pauk", "kemasan", "rumahan", "premium", "organik"}
PATTERNS = ("core", "venue", "tone", "audiens", "tunggal", "produk")
RESERVED = {word for words in (*VENUE.values(), *CORE.values()) for word in words}
CATEGORY_WORDS = {word for industry in INDUSTRIES for word in industry["kata"]}
WORD_LIMIT = 2


def _norm(value: str) -> str:
    return re.sub(r"\s+", " ", value.casefold()).strip()


def _nouns(text: str) -> list[str]:
    """Hingga dua kata benda khas dari teks klien (urutan asli) yang layak dijadikan bagian nama."""
    found: list[str] = []
    for word in re.findall(r"[A-Za-z]+", text.casefold()):
        banned = word in GENERIC or word in CATEGORY_WORDS or re.fullmatch(r"pe[a-z]+an", word)
        if 5 <= len(word) <= 9 and not banned and word.capitalize() not in RESERVED and word.capitalize() not in found:
            found.append(word.capitalize())
    return found[:2]


def _audience_words(target: str) -> list[str]:
    text = _norm(target)
    return [word for keys, words in AUDIENCE if any(key in text for key in keys) for word in words]


def _candidates(profile: dict) -> dict[str, list[str]]:
    industry = detect_industry(profile.get("bidang") or "", profile.get("produk") or "")
    key = industry["kunci"]
    flavor = [word for style in preferred_styles(profile.get("gaya") or []) for word in FLAVOR[style]]
    audience = _audience_words(profile.get("target_pasar") or "")
    tones = [word for word in dict.fromkeys(flavor + flavor + TONE) if word not in RESERVED]
    venues, cores = VENUE.get(key, VENUE["umum"]), CORE.get(key, CORE["umum"])
    source = profile.get("produk") or "" if key != "umum" else f"{profile.get('produk') or ''} {profile.get('bidang') or ''}"
    anchors = [noun for noun in _nouns(source) if noun not in cores]
    pools: dict[str, list[str]] = {name: [] for name in PATTERNS}
    for tone in tones:
        pools["core"] += [f"{core} {tone}" for core in cores]
        pools["venue"] += [f"{venue} {tone}" for venue in venues]
        pools["tone"] += [f"{tone} {core}" for core in cores if core in BRANDABLE]
        pools["produk"] += [f"{noun} {tone}" for noun in anchors]
    pools["tunggal"] = [core for core in cores if core in BRANDABLE] + (tones if key == "umum" else [])
    for word in audience:
        pools["audiens"] += [f"{base} {word}" for base in cores[:2] + venues[:2]]
    return pools


def suggest_names(profile: dict, avoid: Iterable[str] = (), count: int = SUGGEST_COUNT, round_no: int = 0) -> list[str]:
    """Usulan nama dari profil (bidang, produk, target_pasar, gaya). Setiap putaran memberi nama baru yang belum ada di `avoid`."""
    seed = zlib.crc32("|".join([_norm(str(profile.get(k) or "")) for k in ("bidang", "produk", "target_pasar")]
                               + [_norm(str(item)) for item in profile.get("gaya") or []]).encode()) + round_no * 7919
    rng = random.Random(seed)
    pools = _candidates(profile)
    for pool in pools.values():
        rng.shuffle(pool)
    shift = round_no % len(PATTERNS)
    order = PATTERNS[shift:] + PATTERNS[:shift]
    taken = {_norm(item) for item in avoid}
    chosen: list[str] = []
    used: dict[str, int] = {}

    def usable(name: str) -> bool:
        words = [_norm(word) for word in name.split()]
        if len(name) > MAX_LENGTH or _norm(name) in taken or len(set(words)) != len(words):
            return False
        if any(used.get(word, 0) >= WORD_LIMIT for word in words):
            return False
        try:
            valid_name(name)
        except ValueError:
            return False
        return True

    while len(chosen) < count:
        progressed = False
        for pattern in order:
            pool = pools[pattern]
            while pool and len(chosen) < count:
                name = pool.pop()
                if usable(name):
                    chosen.append(name)
                    taken.add(_norm(name))
                    for word in name.split():
                        used[_norm(word)] = used.get(_norm(word), 0) + 1
                    progressed = True
                    break
        if not progressed:
            break
    return chosen
