"""Rancangan konsep logo: tiap arah desain mendapat objek, susunan, lencana, dan skema warna yang berbeda.

Rancangan dibuat model bahasa (oleh Logo Designer) atau, tanpa model, oleh aturan. Kode memvalidasi rancangan
itu dan menjamin keempat konsep benar-benar berbeda: kategori objek tidak boleh sama, susunan tidak boleh sama, lencana dan skema
warna disebar. Tanpa jaminan ini model cenderung menggambar objek yang sama untuk semua arah, sehingga keempat logo tampak serupa.
"""
import logging
import re
import zlib
from itertools import combinations

from app.agents.base import Context, UNTRUSTED_NOTICE, brand_name, data_block, guidance
from app.agents.knowledge import detect_industry
from app.agents.logo_ideas import IdeaPlanner
from app.agents.logo_knowledge import sector
from app.models import ConceptPlanDraft
from app.render.fonts import LOGO_FONTS
from app.render.mark import BADGELESS_LAYOUTS, BADGES, CARRIER_LAYOUTS, LAYOUTS, SCHEMES, STYLES, WORD_LAYOUTS, build_logo


logger = logging.getLogger("studio")

KATEGORI = ("minuman", "makanan", "tumbuhan", "bunga", "hewan", "bangunan", "alam", "air", "api", "bintang", "benda", "manusia",
            "huruf", "abstrak", "budaya", "kendaraan", "simbol")
# Motif pustaka: (label objek, kategori, deskripsi Inggris untuk model gambar).
MOTIF_INFO = {
    "cup": ("cangkir beruap", "minuman", "a steaming cup"), "bowl": ("mangkuk beruap", "makanan", "a steaming bowl"),
    "leaf": ("daun", "tumbuhan", "a fresh leaf"), "drop": ("tetesan air", "air", "a water droplet"),
    "house": ("rumah", "bangunan", "a simple house"), "mountain": ("gunung", "alam", "a mountain peak"),
    "wave": ("ombak", "air", "layered ocean waves"), "book": ("buku terbuka", "benda", "an open book"),
    "spark": ("bintang", "bintang", "a spark star"), "hex": ("segi enam", "abstrak", "an abstract hexagon"),
    "monogram": ("huruf awal nama", "huruf", "a monogram of the first letter"),
}
# Motif pustaka per industri, kategorinya sengaja berbeda-beda; yang pertama adalah motif utama industri itu.
ALT_MOTIFS = {
    "kopi": ["cup", "leaf", "monogram", "mountain"], "kuliner": ["bowl", "house", "leaf", "monogram"],
    "fashion": ["monogram", "spark", "leaf", "hex"], "teknologi": ["hex", "spark", "monogram", "wave"],
    "kesehatan": ["leaf", "drop", "house", "monogram"], "pendidikan": ["book", "spark", "mountain", "monogram"],
    "kecantikan": ["drop", "leaf", "spark", "monogram"], "properti": ["house", "mountain", "hex", "monogram"],
    "keuangan": ["spark", "mountain", "hex", "monogram"], "wisata": ["wave", "mountain", "spark", "house"],
    "pertanian": ["leaf", "drop", "mountain", "monogram"], "kreatif": ["spark", "hex", "wave", "monogram"],
    "umum": ["monogram", "spark", "hex", "leaf"],
}
LABEL_KOMPOSISI = {
    "stacked": "simbol di atas nama", "horizontal": "simbol di samping nama", "emblem": "segel yang memuat simbol dan nama",
    "plakat": "label memanjang", "kata": "nama besar dengan garis hias", "ribbon": "simbol di atas pita nama",
    "blok": "kotak ikon dan kotak nama berdampingan", "apit": "simbol di tengah dengan nama terbelah di kedua sisinya",
    "kartu": "label berbingkai dengan lencana di tepi atasnya", "tingkat": "simbol di samping nama dua tingkat",
}
LABEL_LENCANA = {
    "none": "tanpa lencana", "circle": "lencana bulat", "ring": "lencana bulat bercincin", "octagon": "lencana segi delapan",
    "square": "lencana kotak membulat", "hex": "lencana segi enam", "shield": "lencana perisai", "arch": "lencana lengkung",
    "hexv": "lencana segi enam tegak", "pentagon": "lencana segi lima", "diamond": "lencana belah ketupat",
    "scallop": "lencana segel bergerigi",
}
COMPOSITION_EN = {
    "stacked": "the symbol centered above the name", "horizontal": "the symbol on the left and the name on the right",
    "emblem": "a round seal containing both the symbol and the name", "plakat": "a long rounded label holding the symbol and the name",
    "kata": "a large wordmark with a thin decorative rule and a small symbol beneath it",
    "ribbon": "the symbol sitting on a banner ribbon that carries the name",
    "blok": "two tiles side by side, a square tile with the symbol and a dark rectangular tile with the name",
    "apit": "the symbol in the middle with the name split into two parts on its left and right",
    "kartu": "a framed label carrying the name with a badge containing the symbol overlapping the top edge of the frame",
    "tingkat": "the symbol on the left and a two-tier name on the right, a small first word above a large second part",
}
# Kolam pilihan (susunan, lencana, skema) tiap arah desain: yang pertama paling khas untuk watak arah itu, sisanya variasi yang tetap sesuai
# watak. Kolam diputar menurut nama usaha, sehingga merek berbeda mendapat tampilan berbeda dan keempat konsep satu proyek tetap berbeda.
STYLE_OPTIONS = {
    "minimalis": [("horizontal", "none", "duo"), ("kata", "circle", "light"), ("stacked", "none", "duo"), ("horizontal", "square", "light"),
                  ("tingkat", "none", "duo"), ("apit", "none", "duo"), ("blok", "none", "primary"), ("stacked", "ring", "light"),
                  ("tingkat", "square", "light"), ("kartu", "circle", "light")],
    "playful": [("stacked", "circle", "primary"), ("plakat", "none", "primary"), ("horizontal", "circle", "accent"),
                ("stacked", "square", "accent"), ("ribbon", "circle", "primary"), ("kartu", "scallop", "accent"),
                ("apit", "circle", "primary"), ("tingkat", "scallop", "accent"), ("blok", "none", "accent"),
                ("horizontal", "scallop", "primary")],
    "premium": [("emblem", "ring", "dark"), ("kata", "shield", "dark"), ("emblem", "shield", "dark"), ("stacked", "hex", "dark"),
                ("kartu", "pentagon", "dark"), ("ribbon", "scallop", "dark"), ("apit", "diamond", "dark"), ("tingkat", "hexv", "dark"),
                ("blok", "none", "dark"), ("emblem", "scallop", "dark")],
    "tradisional": [("stacked", "octagon", "primary"), ("emblem", "arch", "primary"), ("emblem", "octagon", "dark"),
                    ("kata", "hex", "primary"), ("ribbon", "arch", "primary"), ("kartu", "scallop", "primary"),
                    ("emblem", "scallop", "primary"), ("apit", "octagon", "primary"), ("tingkat", "arch", "primary"),
                    ("stacked", "pentagon", "primary")],
}
BADGE_POOL = BADGES
SCHEME_POOL = ("primary", "dark", "light", "accent")
MIN_SCHEMES = 3
# Banyaknya pilihan tampilan yang ditawarkan kepada model untuk tiap arah desain.
MENU_SIZE = 3
# Putaran paling banyak untuk menata ulang rancangan sampai keterbacaan nama stabil (lihat normalize).
LEGIBLE_ROUNDS = 3
# Jarak huruf lebar hanya untuk nama yang tidak terlalu panjang: nama panjang yang direnggangkan menjadi terlalu kecil.
TRACK_MAX_CHARS = 18
# Font logo yang cocok dengan watak tiap arah desain, dipakai bila pilihan model kosong, tidak dikenal, atau sudah dipakai konsep lain.
STYLE_FONTS = {
    "minimalis": ("archivo", "bebas", "righteous", "dmserif", "staatliches", "anton"),
    "playful": ("titan", "paytone", "righteous", "pacifico", "lobster", "lilita", "shrikhand"),
    "premium": ("abril", "dmserif", "cinzel", "yeseva", "marcellus", "rozha", "limelight"),
    "tradisional": ("marcellus", "alfaslab", "cinzel", "lobster", "kaushan", "bevan", "bungee"),
}
# Tulisan sambung hanya terbaca untuk nama pendek.
SCRIPT_MAX_CHARS = 14
CASE_WORDS = {"asis": "asis", "biasa": "asis", "normal": "asis", "upper": "upper", "kapital": "upper", "besar": "upper",
              "lower": "lower", "kecil": "lower"}
# Pemeriksaan keterbacaan logo menolak huruf di bawah 7 px dan memperingatkan di bawah 10 px pada lebar 160 px. Susunan dipindah bila
# huruf di bawah LEGIBLE_MIN dan susunan lain yang tersedia lebih besar sedikitnya LEGIBLE_GAIN.
LEGIBLE_MIN = 7.5
LEGIBLE_GAIN = 0.5
PROBE_PALETTE = {"primary": "#1E88E5", "secondary": "#6FA8DC", "accent": "#F59E0B", "dark": "#10202F", "light": "#FFFFFF"}
OVERLAP = 0.5
SYNONYMS = {
    "komposisi": {"bertumpuk": "stacked", "vertikal": "stacked", "mendatar": "horizontal", "menyamping": "horizontal",
                  "sejajar": "horizontal", "samping": "horizontal", "segel": "emblem", "seal": "emblem", "lencana": "emblem",
                  "label": "plakat", "pita": "ribbon", "banner": "ribbon", "spanduk": "ribbon", "selempang": "ribbon",
                  "wordmark": "kata", "tipografi": "kata", "tipografis": "kata", "teks": "kata", "kotak": "blok", "tile": "blok",
                  "diapit": "apit", "terbelah": "apit", "flank": "apit", "kartu": "kartu", "tag": "kartu", "papan": "kartu",
                  "bertingkat": "tingkat", "hierarki": "tingkat", "dua tingkat": "tingkat", "dua kotak": "blok"},
    "lencana": {"tanpa": "none", "polos": "none", "kosong": "none", "tidak": "none", "bulat": "circle", "lingkaran": "circle",
                "bundar": "circle", "round": "circle", "cincin": "ring", "oktagon": "octagon", "segi delapan": "octagon",
                "kotak": "square", "persegi": "square", "heksagon": "hex", "hexagon": "hex", "segi enam": "hex",
                "perisai": "shield", "tameng": "shield", "lengkung": "arch", "gerbang": "arch", "jendela": "arch", "kubah": "arch",
                "pentagon": "pentagon", "segi lima": "pentagon", "wajik": "diamond", "ketupat": "diamond", "belah ketupat": "diamond",
                "bergerigi": "scallop", "gerigi": "scallop", "segel bergerigi": "scallop",
                "segi enam tegak": "hexv", "heksagon tegak": "hexv"},
    "skema": {"utama": "primary", "gelap": "dark", "terang": "light", "aksen": "accent", "polos": "duo", "tanpa": "duo"},
}
STOP = {"yang", "dan", "dengan", "dari", "untuk", "pada", "ala", "bergaya", "bentuk", "motif", "simbol", "ikon", "logo", "siluet",
        "garis", "sederhana", "kecil", "besar", "gaya", "modern", "klasik", "atau", "serta", "satu", "dua", "tiga", "sebuah",
        "tampak", "melengkung", "membentuk", "abstrak", "geometris", "stilir", "datar"}

LAYOUT_GUIDE = (
    "stacked (simbol di atas nama), horizontal (simbol di kiri nama), emblem (segel: simbol dan nama berada di dalam satu lencana "
    "besar), plakat (label memanjang berujung bulat berisi simbol dan nama; lencana diabaikan), kata (nama besar di tengah dengan garis "
    "hias dan simbol kecil di bawahnya), ribbon (simbol di atas pita berlekuk yang memuat nama), blok (kotak ikon berwarna dan kotak "
    "nama gelap berdampingan; lencana diabaikan), apit (simbol di tengah dengan nama terbelah di kiri dan kanannya; hanya untuk nama "
    "dua kata atau lebih), kartu (label berbingkai yang memuat nama dengan lencana simbol menumpang di tepi atasnya), tingkat "
    "(simbol di kiri dengan nama dua tingkat: kata pertama kecil di atas, sisanya besar; hanya untuk nama dua kata atau lebih)"
)
BADGE_GUIDE = (
    "none (tanpa lencana), circle (bulat), ring (bulat bercincin), octagon (segi delapan), square (kotak membulat), hex (segi enam "
    "datar), shield (perisai), arch (lengkung), hexv (segi enam tegak), pentagon (segi lima), diamond (belah ketupat), scallop (segel "
    "bergerigi)"
)
PLAN_SYSTEM = (
    "Anda Logo Designer senior untuk UMKM Indonesia. TUGAS: RANCANGAN KONSEP LOGO. "
    "Rancang EMPAT konsep logo yang BENAR-BENAR BERBEDA satu sama lain, satu untuk setiap arah desain pada DATA (id persis sama). "
    "Klien akan membandingkan keempatnya; bila terlihat serupa, atau bila logonya bisa dipasang pada usaha lain di bidang yang sama "
    "tanpa diubah, pekerjaan Anda gagal. "
    "CARA BERPIKIR: gali dulu makna NAMA usaha (arti kata, asal, bunyi, kesan), lalu bidang, produk, target pasar, dan karakter merek. "
    "Gagasan terbaik lahir dari nama dan cerita merek ini, bukan dari klise bidangnya. Bila DATA memuat cerita (makna nama, asal-usul, "
    "atau keunggulan), jadikan itu bahan utama; konsep harus berbeda dari logo pesaing dan tidak memberi kesan_dihindari. "
    "objek_klise memuat objek yang paling lazim dipakai "
    "logo di bidang ini (dari studi literatur desain logo) dan arah_alternatif memuat arah yang lebih segar: paling banyak SATU konsep "
    "boleh memakai objek_klise, itu pun dengan sentuhan khas (sudut pandang yang tidak biasa, dua "
    "gagasan yang menyatu dalam satu siluet, atau detail yang hanya cocok untuk merek ini). Konsep lain memakai pendekatan berbeda, "
    "mis. metafora dari makna nama, bahan atau proses pembuatan, tempat atau budaya yang melekat pada merek, atau bentuk geometris "
    "abstrak. Untuk setiap konsep isi: subjek (objek atau metafora utama yang akan digambar, frasa pendek yang spesifik seperti "
    "\"daun pisang menggulung\"), kategori (SATU dari: "
    + ", ".join(KATEGORI) + "), gagasan (satu kalimat untuk klien tentang apa yang digambar dan kesannya, tanpa istilah teknis; jangan menyebut "
    "susunan, lencana, segel, label, bingkai, huruf, atau warna karena itu ditampilkan terpisah dan dapat disesuaikan kode), "
    "inggris (frasa Inggris pendek untuk subjek), komposisi, lencana, skema, huruf, dan kapital. "
    "ATURAN KERAGAMAN: (1) keempat konsep wajib berkategori berbeda dan subjeknya tidak boleh saling menyerupai, termasuk variasi "
    "dari objek yang sama; (2) keempat komposisi wajib berbeda; (3) lencana wajib berbeda satu sama lain kecuali none; (4) paling "
    "sedikit tiga skema berbeda; (5) paling banyak satu konsep berkategori huruf (monogram HURUF AWAL nama saja, digambar kode dengan "
    "font logo; subjek dan gagasannya jangan menjanjikan gabungan beberapa huruf atau bentuk khusus pada huruf), dan monogram tidak "
    "boleh berkomposisi kata; (6) arahan_orchestrator dan objek_klise hanya bahan pertimbangan: satu objek tidak boleh dipakai lebih "
    "dari satu konsep; (7) setiap objek harus mudah digambar sebagai siluet datar sederhana dan tetap dikenali pada ukuran 32 px; "
    "(8) keempat konsep wajib memakai huruf berbeda yang sesuai watak konsep dan bidang usaha; huruf skrip (pacifico, lobster, "
    "kaushan) hanya untuk nama pendek. "
    "PILIHAN: komposisi = " + LAYOUT_GUIDE + ". lencana = " + BADGE_GUIDE + ". skema = primary (lencana "
    "warna utama), dark (lencana gelap), light (lencana terang berbingkai), accent (lencana warna aksen), duo (tanpa lencana). "
    "huruf = font nama usaha, SATU kunci dari: " + ", ".join(f"{key} ({item['watak']})" for key, item in LOGO_FONTS.items())
    + ". kapital = asis (seperti ditulis klien), upper (semua kapital), atau lower (semua huruf kecil). "
    "TAMPILAN: pilihan_tampilan memuat tiga kombinasi (komposisi, lencana, skema) untuk setiap arah desain. Semuanya sudah sesuai "
    "watak arah itu dan sengaja dibedakan untuk merek ini, jadi pilih yang paling cocok dengan gagasan konsepnya (jangan otomatis "
    "memilih yang pertama); hanya bila tak satu pun cocok, tulis kombinasi sah lain. Watak arah desain hanya panduan ringan "
    "(minimalis ringkas, premium berkesan mewah, tradisional berakar, playful cerah); kekhasan merek dan keragaman antarkonsep lebih "
    "penting, karena susunan dan lencana yang sama untuk semua merek membuat logo terasa seperti templat. "
    "Keluarkan JSON {\"konsep\": [{\"id\": \"minimalis\", \"subjek\": \"...\", \"kategori\": \"...\", \"gagasan\": \"...\", "
    "\"inggris\": \"...\", \"komposisi\": \"...\", \"lencana\": \"...\", \"skema\": \"...\", \"huruf\": \"...\", \"kapital\": \"...\"}, ...]} "
    "berisi tepat empat objek. "
    "Bila DATA memuat konflik, ganti subjek dan kategori konsep yang bentrok dengan objek dari kategori lain yang belum dipakai "
    "konsep mana pun. " + UNTRUSTED_NOTICE
)


def _seed(state: dict) -> int:
    return zlib.crc32(brand_name(state).casefold().encode())


def idea(concept: dict, direction: dict) -> str:
    """Gagasan konsep untuk klien: rancangan konsep bila ada, jika tidak deskripsi arah desain (proyek lama)."""
    return (concept.get("rancangan") or {}).get("gagasan") or direction.get("deskripsi", "")


def describe(subject: str, composition: str, badge: str) -> str:
    return f"{subject.capitalize()} sebagai simbol utama, tersusun sebagai {LABEL_KOMPOSISI[composition]}, {LABEL_LENCANA[badge]}."


def apply_adjustments(recipe: dict | None, adjustments: dict) -> dict | None:
    """Rancangan efektif setelah revisi klien: susunan dan lencana yang diminta klien menggantikan rancangan awal.

    Dengan begitu keterangan konsep (label, gagasan, salinan panduan) selalu sama dengan logo yang tergambar. Gagasan hanya disegarkan
    bila masih berupa deskripsi otomatis; gagasan buatan model atau hasil gambar ulang dibiarkan."""
    if not recipe:
        return recipe
    layout, badge = adjustments.get("layout"), adjustments.get("badge")
    if not layout and not badge:
        return recipe
    result = dict(recipe)
    result["komposisi"] = layout or recipe["komposisi"]
    result["lencana"] = badge or recipe["lencana"]
    if result["komposisi"] in BADGELESS_LAYOUTS:
        result["lencana"] = "none"
    elif result["komposisi"] == "emblem" and result["lencana"] == "none":
        result["lencana"] = "circle"
    if recipe["gagasan"] == describe(recipe["subjek"], recipe["komposisi"], recipe["lencana"]):
        result["gagasan"] = describe(result["subjek"], result["komposisi"], result["lencana"])
    return result


def pick_enum(kind: str, value: str | None, allowed) -> str | None:
    """Mengenali pilihan model yang ditulis bebas (mis. \"Lencana Bulat\" atau \"tanpa\") sebagai salah satu nilai yang sah."""
    if not value:
        return None
    text = re.sub(r"[^a-z]+", " ", value.casefold()).strip()
    options = tuple(allowed) + (("none",) if kind == "lencana" else ())
    if text in options:
        return text
    synonyms = SYNONYMS[kind]
    # Frasa dicocokkan lebih dulu (yang terpanjang dahulu), agar \"segi enam tegak\" tidak dikenali sebagai \"segi enam\".
    for key in sorted((key for key in synonyms if " " in key), key=len, reverse=True):
        if key in text:
            return synonyms[key]
    for word in text.split():
        if word in options:
            return word
        if word in synonyms:
            return synonyms[word]
    return None


def assign_motifs(industry_key: str, count: int, seed: int) -> list[str]:
    """Motif pustaka berbeda untuk tiap arah: yang pertama motif utama industri, sisanya berputar menurut nama usaha."""
    options = ALT_MOTIFS.get(industry_key, ALT_MOTIFS["umum"])
    rest = options[1:]
    shift = seed % len(rest)
    return ([options[0]] + rest[shift:] + rest[:shift])[:count]


def _tokens(text: str, ignore: set[str]) -> set[str]:
    words = {word for word in re.findall(r"[a-z]{3,}", text.casefold()) if word not in STOP}
    return (words - ignore) or words


def find_conflicts(recipes: list[dict], styles: list[str], ignore: set[str]) -> list[dict]:
    """Pasangan konsep yang objeknya bentrok: kategori sama, atau kata pada subjeknya saling tumpang tindih. `later` adalah yang diganti."""
    conflicts = []
    for i, j in combinations(range(len(recipes)), 2):
        first, second = recipes[i], recipes[j]
        reason = None
        if first.get("kategori") and first["kategori"] == second.get("kategori"):
            reason = f"kategori sama ({first['kategori']})"
        else:
            a, b = _tokens(first["subjek"], ignore), _tokens(second["subjek"], ignore)
            if a and b and len(a & b) / min(len(a), len(b)) >= OVERLAP:
                reason = "subjek saling menyerupai"
        if reason:
            conflicts.append({"konsep": [styles[i], styles[j]], "alasan": reason, "later": j})
    return conflicts


def _pool(style: str, seed: int) -> list[tuple[str, str, str]]:
    """Kolam pilihan tampilan satu arah desain, diputar menurut nama usaha: awal putarannya berbeda antarmerek, urutannya tetap."""
    options = STYLE_OPTIONS.get(style, STYLE_OPTIONS["minimalis"])
    start = zlib.crc32(f"{seed}|{style}".encode()) % len(options)
    return options[start:] + options[:start]


def _legal(layout: str, item: dict, name: str | None) -> bool:
    """Susunan yang masuk akal bagi konsep: huruf awal tidak untuk nama besar bergaris hias, dan susunan yang membagi nama menurut kata
    butuh nama dua kata atau lebih (name kosong berarti nama belum diketahui)."""
    if layout == "kata" and item.get("simbol") == "monogram":
        return False
    return not (layout in WORD_LAYOUTS and name is not None and len(name.split()) < 2)


def _fallback_badges(seed: int) -> list[str]:
    """Lencana pengganti bila lencana konsep sama dengan konsep lain: bentuk yang aman untuk nama di dalamnya, diputar menurut nama usaha."""
    safe = [badge for badge in BADGE_POOL if badge not in {"pentagon", "diamond"}]
    start = seed % len(safe)
    return safe[start:] + safe[:start]


def _arrange(recipes: list[dict], styles: list[str], name: str | None = None, seed: int = 0) -> list[dict]:
    """Memperbaiki pilihan tampilan agar sah dan beragam: susunan berbeda, lencana berbeda, minimal tiga skema, dan kombinasi yang masuk akal.

    Pilihan yang kosong atau tidak sah diganti dari kolam arah desainnya (lihat _pool), yang diputar menurut nama usaha."""
    result = [dict(item) for item in recipes]
    used: set[str] = set()
    for item, style in zip(result, styles):
        pool = _pool(style, seed)
        composition = pick_enum("komposisi", item.get("komposisi"), LAYOUTS)
        if not composition or composition in used or not _legal(composition, item, name):
            composition = (next((option[0] for option in pool if option[0] not in used and _legal(option[0], item, name)), None)
                           or next(layout for layout in LAYOUTS if layout not in used and _legal(layout, item, name)))
        used.add(composition)
        default = next((option for option in pool if option[0] == composition), pool[0])
        item["komposisi"] = composition
        item["lencana"] = pick_enum("lencana", item.get("lencana"), BADGES) or default[1]
        item["skema"] = pick_enum("skema", item.get("skema"), SCHEMES) or default[2]
    shown: set[str] = set()
    for item, style in zip(result, styles):
        if item["komposisi"] in BADGELESS_LAYOUTS:
            item["lencana"] = "none"
        elif item["komposisi"] == "emblem" and item["lencana"] == "none":
            item["lencana"] = next((option[1] for option in _pool(style, seed) if option[1] != "none"), "circle")
        elif item.get("simbol") == "monogram" and item["lencana"] == "none":
            item["lencana"] = "square"
        if item["komposisi"] not in BADGELESS_LAYOUTS and item["lencana"] != "none":
            if item["lencana"] in shown:
                item["lencana"] = next((badge for badge in _fallback_badges(seed) if badge not in shown), item["lencana"])
            shown.add(item["lencana"])
    for item in result:
        badge = item["lencana"] != "none"
        if item["komposisi"] in CARRIER_LAYOUTS or badge:
            item["skema"] = "primary" if item["skema"] == "duo" else item["skema"]
        else:
            item["skema"] = "duo"
    _spread_schemes(result)
    # Konsep tanpa wadah warna semuanya berskema duo. Bila hampir semua konsep polos, skema tidak mungkin cukup beragam, jadi konsep polos
    # diberi lencana secukupnya.
    for item in result:
        if len({value["skema"] for value in result}) >= MIN_SCHEMES:
            break
        if item["komposisi"] in CARRIER_LAYOUTS or item["lencana"] != "none":
            continue
        badge = next((candidate for candidate in _fallback_badges(seed) if candidate not in shown), None)
        if badge is None:
            break
        shown.add(badge)
        item.update(lencana=badge, skema="primary")
        _spread_schemes(result)
    return result


def _spread_schemes(result: list[dict]) -> None:
    """Menyebar skema konsep yang membawa blok warna (berlencana atau susunan berwadah) sampai ada MIN_SCHEMES skema berbeda bila mungkin."""
    carriers = [item for item in result if item["komposisi"] in CARRIER_LAYOUTS or item["lencana"] != "none"]
    seen: dict[str, int] = {}
    for item in carriers:
        seen[item["skema"]] = seen.get(item["skema"], 0) + 1
    for item in carriers:
        if len({value["skema"] for value in result}) >= MIN_SCHEMES:
            break
        if seen[item["skema"]] > 1:
            spare = next((scheme for scheme in SCHEME_POOL if scheme not in {value["skema"] for value in result}), None)
            if spare:
                seen[item["skema"]] -= 1
                item["skema"] = spare


def smallest_text(name: str, style: str, layout: str, badge: str, font: str | None = None, case: str | None = None,
                  wide: bool = False) -> float:
    """Tinggi huruf terkecil (px) bila logo dilebarkan 160 px: ukuran yang sama dengan pemeriksaan keterbacaan saat diperkecil.

    wide menghitungnya dengan jarak huruf lebar (hanya berpengaruh bila namanya berhuruf kapital)."""
    design = {"komposisi": layout, "lencana": badge, "skema": "primary", "motif": "cup"}
    if font:
        design.update(huruf=font, kapital=case or "asis")
    if wide:
        design["jarak"] = "lebar"
    spec = build_logo(name, "cup", style, PROBE_PALETTE, "stacked", "penuh", {}, None, design)
    return min(item["size"] * 160 / spec["w"] for item in spec["elements"] if item["t"] == "text")


def _make_legible(result: list[dict], styles: list[str], name: str) -> bool:
    """Segel dan susunan sempit lain membuat nama panjang kecil sekali. Konsep seperti itu dipindah ke satu-satunya susunan yang
    belum dipakai konsep lain, bila di sana hurufnya nyata lebih besar. True bila ada yang dipindah."""
    changed = False
    for index, (item, style) in enumerate(zip(result, styles)):
        current = smallest_text(name, style, item["komposisi"], item["lencana"])
        if current >= LEGIBLE_MIN:
            continue
        taken = {other["komposisi"] for position, other in enumerate(result) if position != index}
        options = [layout for layout in LAYOUTS if layout not in taken and layout != item["komposisi"] and _legal(layout, item, name)]
        scored = [(smallest_text(name, style, layout, "none" if layout in BADGELESS_LAYOUTS else item["lencana"]), layout) for layout in options]
        if scored and max(scored)[0] >= current + LEGIBLE_GAIN:
            item["komposisi"] = max(scored)[1]
            changed = True
    return changed


def normalize(recipes: list[dict], styles: list[str], name: str | None = None, seed: int = 0) -> list[dict]:
    """Merapikan rancangan: susunan, lencana, dan skema yang sah serta beragam; dengan name, susunan yang membuat nama terlalu kecil diganti.

    Penataan ulang setelah penggantian susunan dapat mengubah lencana (agar tetap berbeda), dan lencana lain bisa membuat nama lebih kecil
    lagi. Karena itu keterbacaan diperiksa ulang setelah setiap penataan, paling banyak LEGIBLE_ROUNDS putaran."""
    result = _arrange(recipes, styles, name, seed)
    for _ in range(LEGIBLE_ROUNDS):
        if not (name and _make_legible(result, styles, name)):
            break
        result = _arrange(result, styles, name, seed)
    return result


def look_menu(styles: list[str], base: list[dict], name: str, seed: int) -> list[dict]:
    """Pilihan tampilan yang ditawarkan kepada model: tiap arah desain mendapat pilihan dasar rancangan aturan ditambah variasi dari kolamnya.

    Variasi dibagikan bergiliran antararah dan sebisanya tidak memakai susunan yang menjadi pilihan dasar arah lain atau sudah ditawarkan
    kepada arah lain, sehingga model yang memilih dari tawaran ini jarang membuat konsep kembar. Kolam diputar menurut nama usaha, jadi
    tawaran (dan hasilnya) berbeda antarmerek. Bila pilihan yang bebas bentrok habis, dipakai pilihan legal lain agar tetap ada MENU_SIZE."""
    bases = {item["komposisi"] for item in base}
    menus = [[(item["komposisi"], item["lencana"], item["skema"])] for item in base]
    offered: set[str] = set()
    for _ in range(MENU_SIZE - 1):
        for style, item, options in zip(styles, base, menus):
            candidates = [option for option in _pool(style, seed)
                          if option[0] not in {taken[0] for taken in options} and _legal(option[0], item, name)]
            choice = (next((option for option in candidates if option[0] not in bases and option[0] not in offered), None)
                      or next((option for option in candidates if option[0] not in bases), None)
                      or next(iter(candidates), None))
            if choice:
                options.append(choice)
                offered.add(choice[0])
    return [{"id": style, "pilihan": [{"komposisi": layout, "lencana": badge, "skema": scheme} for layout, badge, scheme in options]}
            for style, options in zip(styles, menus)]


def _squash(text: str) -> str:
    return re.sub(r"[^a-z]", "", text.casefold())


FONT_ALIASES = {**{_squash(item["nama"]): key for key, item in LOGO_FONTS.items()}, **{key: key for key in LOGO_FONTS}}


def pick_font(value: str | None) -> str | None:
    """Kunci font logo dari pilihan model, ditulis sebagai kunci (\"bebas\") atau nama font (\"Bebas Neue\")."""
    text = _squash(value or "")
    if not text:
        return None
    return FONT_ALIASES.get(text) or next((key for alias, key in FONT_ALIASES.items() if alias in text), None)


def _case(font: str, case: str) -> str:
    info = LOGO_FONTS[font]
    return "asis" if info.get("skrip") or info.get("kapital") else case


def assign_fonts(recipes: list[dict], styles: list[str], name: str, seed: int = 0) -> list[dict]:
    """Huruf nama usaha yang berbeda untuk tiap konsep: pilihan model bila sah dan terbaca, jika tidak font yang cocok dengan arah desainnya.

    Font skrip hanya untuk nama pendek dan tidak pernah dikapitalkan. Bila nama terlalu kecil pada susunan konsep itu, dipilih font
    yang membuatnya paling besar. Font cadangan tiap arah diputar menurut nama usaha agar merek berbeda tidak selalu memakai font yang sama."""
    result, used = [], set()
    for item, style in zip(recipes, styles):
        item = dict(item)
        preferred = STYLE_FONTS.get(style, ())
        turn = zlib.crc32(f"{seed}|{style}|huruf".encode()) % len(preferred) if preferred else 0
        allowed = [key for key in dict.fromkeys([*preferred[turn:], *preferred[:turn], *LOGO_FONTS])
                   if key not in used and not (LOGO_FONTS[key].get("skrip") and len(name) > SCRIPT_MAX_CHARS)]
        wanted = pick_font(item.get("huruf"))
        key = wanted if wanted in allowed else allowed[0]
        case = CASE_WORDS.get((item.get("kapital") or "").strip(), "asis")

        def size(font: str) -> float:
            return smallest_text(name, style, item["komposisi"], item["lencana"], font, _case(font, case))

        if size(key) < LEGIBLE_MIN:
            key = max(allowed, key=size)
        used.add(key)
        item.update(huruf=key, kapital=_case(key, case))
        result.append(item)
    return result


def assign_tracking(recipes: list[dict], styles: list[str], name: str, seed: int = 0) -> list[dict]:
    """Jarak huruf lebar untuk sebagian konsep berhuruf kapital, dipilih menurut nama usaha agar tidak seragam.

    Hanya untuk nama yang tidak terlalu panjang, bukan arah playful, dan hanya bila namanya tetap terbaca setelah direnggangkan."""
    result = []
    for item, style in zip(recipes, styles):
        item = dict(item)
        font = item.get("huruf")
        case = item.get("kapital") or STYLES[style]["case"]
        capitals = case == "upper" or bool(font and LOGO_FONTS[font].get("kapital"))
        wide = (capitals and style != "playful" and len(name) <= TRACK_MAX_CHARS
                and zlib.crc32(f"{seed}|{style}|jarak".encode()) % 2 == 0
                and smallest_text(name, style, item["komposisi"], item["lencana"], font, case if font else None, wide=True) >= LEGIBLE_MIN)
        item["jarak"] = "lebar" if wide else "normal"
        result.append(item)
    return result


def rules_plan(state: dict) -> list[dict]:
    """Rancangan tanpa model bahasa: motif pustaka berbeda dan susunan berbeda untuk tiap arah desain, deterministik menurut nama usaha."""
    profile = state["profil"]
    key = detect_industry(profile["bidang"], profile["produk"])["kunci"]
    styles = [item["id"] for item in state["arah"]]
    seed, name = _seed(state), brand_name(state)
    recipes = []
    for style, motif in zip(styles, assign_motifs(key, len(styles), seed)):
        label, category, english = MOTIF_INFO[motif]
        composition, badge, scheme = _pool(style, seed)[0]
        recipes.append({"subjek": label, "kategori": category, "inggris": english, "komposisi": composition, "lencana": badge,
                        "skema": scheme, "motif": motif, "simbol": "monogram" if motif == "monogram" else "gambar", "sumber": "aturan"})
    result = assign_tracking(normalize(recipes, styles, name, seed), styles, name, seed)
    for item in result:
        item["gagasan"] = describe(item["subjek"], item["komposisi"], item["lencana"])
    return result


class ConceptPlanner:
    """Logo Designer merencanakan konsep: menetapkan objek, gagasan, susunan, lencana, dan warna yang berbeda untuk tiap konsep."""

    def plan(self, state: dict, ctx: Context, ideate: bool = False) -> list[dict]:
        """ideate: Logo Designer profesional membuat banyak gagasan lalu mengurasinya (logo_ideas) sebelum menetapkan empat konsep."""
        base = rules_plan(state)
        if ctx.llm.mock:
            return base
        try:
            return self._with_model(state, ctx, base, ideate)
        except Exception:  # noqa: BLE001 - rancangan model hanya penyempurna; aturan tetap menjamin keempat konsep berbeda
            logger.warning("Rancangan konsep oleh model gagal; memakai rancangan aturan.", exc_info=True)
            return base

    def _with_model(self, state: dict, ctx: Context, base: list[dict], ideate: bool = False) -> list[dict]:
        styles = [item["id"] for item in state["arah"]]
        ignore = self._domain_words(state)
        draft = None
        if ideate:
            try:
                draft = self._ideate(state, ctx, base, styles, ignore)
            except Exception:  # noqa: BLE001 - ideasi hanya penyempurna; rancangan satu langkah tetap tersedia
                logger.warning("Ideasi konsep logo gagal; memakai rancangan satu langkah.", exc_info=True)
        recipes = self._merge(draft or self._ask(state, ctx, base, None), styles, base)
        conflicts = find_conflicts(recipes, styles, ignore)
        if conflicts:
            try:
                recipes = self._merge(self._ask(state, ctx, base, conflicts, recipes), styles, base)
            except Exception:  # noqa: BLE001 - rancangan pertama dipertahankan; bentrokan yang tersisa diganti di bawah
                logger.warning("Perbaikan rancangan konsep oleh model gagal.", exc_info=True)
            key = detect_industry(state["profil"]["bidang"], state["profil"]["produk"])["kunci"]
            for _ in range(len(recipes)):
                remaining = find_conflicts(recipes, styles, ignore)
                if not remaining:
                    break
                self._replace(recipes, remaining[0]["later"], key)
        self._fallback_motifs(recipes, base)
        name, seed = brand_name(state), _seed(state)
        return assign_tracking(assign_fonts(normalize(recipes, styles, name, seed), styles, name, seed), styles, name, seed)

    @staticmethod
    def _replace(recipes: list[dict], index: int, industry_key: str) -> None:
        """Mengganti objek satu konsep dengan objek pustaka yang kategorinya belum dipakai konsep lain (jaminan akhir keragaman)."""
        others = [item for position, item in enumerate(recipes) if position != index]
        taken = {item.get("kategori") for item in others}
        has_letter = any(item["simbol"] == "monogram" for item in others)
        order = ALT_MOTIFS.get(industry_key, ALT_MOTIFS["umum"]) + [motif for motif in MOTIF_INFO]
        motif = next((m for m in order if MOTIF_INFO[m][1] not in taken and not (m == "monogram" and has_letter)), "hex")
        label, category, english = MOTIF_INFO[motif]
        recipes[index].update({"subjek": label, "kategori": category, "inggris": english, "motif": motif, "sumber": "aturan",
                               "simbol": "monogram" if motif == "monogram" else "gambar",
                               "gagasan": f"{label.capitalize()} sebagai simbol utama logo."})

    @staticmethod
    def _fallback_motifs(recipes: list[dict], base: list[dict]) -> None:
        """Motif pustaka cadangan (dipakai bila simbol gagal digambar) dibuat berbeda untuk tiap konsep, tanpa monogram kecuali konsep monogram.

        Konsep yang objeknya diganti kode (sumber "aturan") sudah membawa motif pustaka yang sesuai dengan objeknya dan tidak diubah."""
        used: set[str] = set()
        for item in recipes:
            if item["simbol"] == "monogram":
                item["motif"] = "monogram"
                used.add("monogram")
            elif item["sumber"] == "aturan":
                used.add(item["motif"])
        for item, fallback in zip(recipes, base):
            if item["simbol"] == "monogram" or item["sumber"] == "aturan":
                continue
            item["motif"] = next((m for m in [fallback["motif"], *MOTIF_INFO] if m != "monogram" and m not in used), "hex")
            used.add(item["motif"])

    @staticmethod
    def _domain_words(state: dict) -> set[str]:
        profile = state["profil"]
        text = " ".join([profile["bidang"], profile["produk"], brand_name(state)])
        return {word for word in re.findall(r"[a-z]{3,}", text.casefold()) if word not in STOP}

    def _payload(self, state: dict, base: list[dict]) -> tuple[dict, dict]:
        """Data brief untuk model (beserta klise dan alternatif bidang usaha dari studi literatur)."""
        profile, strategy = state["profil"], state.get("strategi") or {}
        brief = guidance(state) or {}
        industry = sector(profile["bidang"], profile["produk"], profile["target_pasar"])
        library = [MOTIF_INFO[item["motif"]][0] for item in base if item["motif"] != "monogram"]
        payload = {
            "nama_usaha": brand_name(state), "bidang": profile["bidang"], "produk": profile["produk"],
            "target_pasar": profile["target_pasar"], "gaya_klien": profile["gaya"], "warna_dihindari": profile["warna_dihindari"],
            "karakter_brand": strategy.get("karakter", []), "positioning": strategy.get("positioning", ""),
            "arah_desain": [{"id": item["id"], "nama": item["nama"], "deskripsi": item["deskripsi"]} for item in state["arah"]],
            # Klise bidang usaha dari studi literatur (logo_knowledge) ditambah motif pustaka yang lazim untuk bidang ini.
            "objek_klise": list(dict.fromkeys(industry["hindari"] + library)),
            "arah_alternatif": industry["alternatif"],
        }
        # Brief pembeda dari wawancara (opsional; proyek lama tidak memilikinya).
        for key in ("cerita", "pesaing", "kesan_dihindari"):
            if profile.get(key):
                payload[key] = profile[key]
        if brief.get("logo_designer"):
            payload["arahan_orchestrator"] = {"untuk_anda": brief["logo_designer"], "perhatian": brief.get("perhatian")}
        return payload, industry

    def _ideate(self, state: dict, ctx: Context, base: list[dict], styles: list[str], ignore: set[str]) -> ConceptPlanDraft:
        payload, industry = self._payload(state, base)

        def clash(first: dict, second: dict) -> bool:
            if first.get("kategori") and first["kategori"] == second.get("kategori"):
                return True
            a, b = _tokens(first["subjek"], ignore), _tokens(second["subjek"], ignore)
            return bool(a and b and len(a & b) / min(len(a), len(b)) >= OVERLAP)

        draft, notes = IdeaPlanner(KATEGORI, clash).plan(ctx, payload, styles, industry["hindari"], industry["alternatif"])
        ctx.db.event(state["id"], "logo_designer_agent", "ideasi_konsep", notes)
        return draft

    def _ask(self, state: dict, ctx: Context, base: list[dict], conflicts: list[dict] | None, previous: list[dict] | None = None):
        styles = [item["id"] for item in state["arah"]]
        payload, _ = self._payload(state, base)
        payload["pilihan_tampilan"] = look_menu(styles, base, brand_name(state), _seed(state))
        if conflicts:
            payload["konflik"] = [{"konsep": item["konsep"], "alasan": item["alasan"]} for item in conflicts]
            payload["rancangan_sebelumnya"] = [{"id": style["id"], "subjek": item["subjek"], "kategori": item.get("kategori")}
                                               for style, item in zip(state["arah"], previous or [])]
        return ctx.llm.json(PLAN_SYSTEM, data_block(payload), ConceptPlanDraft)

    @staticmethod
    def _merge(draft: ConceptPlanDraft, styles: list[str], base: list[dict]) -> list[dict]:
        """Rancangan model menurut urutan arah desain; pilihan yang kosong atau tidak dikenal diisi dari rancangan aturan."""
        briefs = {item.id: item for item in draft.konsep}
        if set(briefs) != set(styles):
            raise ValueError("Model tidak merancang keempat arah desain.")
        recipes = []
        for style, fallback in zip(styles, base):
            item = briefs[style]
            monogram = item.kategori == "huruf" or bool(re.search(r"\b(monogram|inisial)\b", item.subjek.casefold()))
            recipes.append({
                "subjek": item.subjek, "kategori": item.kategori if item.kategori in KATEGORI else None, "gagasan": item.gagasan,
                "inggris": item.inggris or item.subjek, "komposisi": item.komposisi, "lencana": item.lencana, "skema": item.skema,
                "huruf": item.huruf, "kapital": item.kapital,
                "motif": fallback["motif"], "simbol": "monogram" if monogram else "gambar", "sumber": "ai"})
            if item.alasan:
                recipes[-1]["alasan"] = item.alasan
        return recipes
