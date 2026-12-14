"""Interview Agent: wawancara singkat untuk UMKM. Satu pesan sudah cukup (nama usaha, usaha apa, jual apa, untuk siapa); nama boleh
ditulis sendiri atau diusulkan, baik pada wawancara berskrip maupun yang dipandu model bahasa."""
import re
import unicodedata

from app.agents.base import Context, UNTRUSTED_NOTICE, data_block
from app.agents.knowledge import NO_NAME_WORDS, SKIP_WORDS
from app.agents.naming import MAX_ROUNDS, suggest_names
from app.models import AgentError, BrandProfile, InterviewTurn, clean, valid_name


QUESTIONS = [
    ("nama_usaha", "Halo! Saya bantu membuat brand Anda dengan cepat. Cukup ceritakan dalam satu pesan: nama usaha (atau ketik "
                   "\"belum punya\" supaya saya usulkan), usaha apa dan jual apa, serta untuk siapa. "
                   "Contoh: \"Kopi Senja, kedai kopi, jual kopi susu dan roti bakar untuk mahasiswa\"."),
    ("bidang", "Usaha Anda bergerak di bidang apa, dan menjual apa? (contoh: kedai kopi, jual kopi susu dan roti bakar)"),
    ("produk", "Produk atau layanan utama apa yang Anda tawarkan?"),
]
# Hanya tiga data ini yang ditanyakan. Sisanya opsional: diisi bila klien menyebutnya sendiri, jika tidak memakai nilai bawaan.
REQUIRED = [key for key, _ in QUESTIONS]
OPTIONAL = ["target_pasar", "gaya", "warna_dihindari", "cerita", "pesaing", "kesan_dihindari"]
FIELDS = REQUIRED + OPTIONAL
DEFAULTS = {"target_pasar": "masyarakat umum", "gaya": [], "warna_dihindari": [], "cerita": "", "pesaing": [], "kesan_dihindari": []}
ASK = dict(QUESTIONS)
LIST_FIELDS = {"gaya", "warna_dihindari", "pesaing", "kesan_dihindari"}
STORY_LIMIT = 300
# Sama dengan batas panjang bidang, produk, dan target_pasar pada BrandProfile. Tanpa pemeriksaan di sini,
# jawaban 201-300 karakter baru ditolak di pertanyaan terakhir sehingga wawancara tidak dapat diselesaikan.
TEXT_LIMIT = 200
# Wawancara dengan model bahasa dibatasi agar selalu berakhir: setelah batas ini sisa data wajib ditanyakan satu per satu dengan
# pertanyaan baku. Wawancara biasa selesai dalam satu sampai tiga giliran; sisanya memberi ruang untuk meminta saran nama lain.
MAX_TURNS = 5
HISTORY_WINDOW = 16
NAME_REQUIRED = ("Nama usaha dibutuhkan untuk membuat logo. Tulis nama yang Anda rencanakan (boleh nama sementara), "
                 "atau ketik \"beri saran nama\" bila ingin diusulkan.")
NAME_UNSURE = ("Saya belum yakin nama mana yang Anda pilih. Tulis nama usaha persis seperti yang ingin dipakai pada logo, "
               "atau tekan salah satu usulan.")
DEFER_LEAD = "Baik, nama usahanya kita tentukan nanti: setelah mengenal usaha Anda, saya akan mengusulkan beberapa nama. "
# Jawaban yang berarti klien belum punya nama (sebagai satu-satunya isi jawaban).
NO_NAME_PATTERNS = (
    re.compile(r"(belum|tidak|gak|ga|nggak|enggak|tak)( (punya|ada))?( nama)?( usaha| brand| bisnis)?( (nih|deh|sih|dulu))?"),
    re.compile(r".*\b(carikan|cariin|bantu cari|usulkan|sarankan|butuh nama|minta nama)\b.*"),
)
REQUEST_CUES = {"carikan", "cariin", "cari", "bantu", "tolong", "saran", "sarankan", "usul", "usulan", "usulkan", "rekomendasi",
                "rekomendasikan", "ide", "inspirasi", "bingung", "buatkan", "buatin", "bikinin", "bikinkan", "kasih", "beri", "berikan",
                "minta", "butuh", "perlu", "apa", "bagus", "cocok", "belum", "tidak", "gak", "nggak", "enggak", "ga", "tak"}
REQUEST_ONLY = {"saran", "usul", "usulan", "rekomendasi", "bantu", "tolong", "bingung", "carikan", "cariin", "sarankan", "usulkan", "ide"}
POLITE = {"dong", "ya", "nih", "deh", "aja", "saja", "dulu", "pls", "please", "kak", "min", "mohon", "saya", "aku", "minta", "kasih", "beri"}
MORE_CUES = {"lain", "lainnya", "lagi", "ganti", "baru"}
MORE_FILL = {"saran", "usulan", "usul", "nama", "yang", "coba", "kasih", "beri", "berikan", "ada", "tolong", "dong", "ya", "nih", "deh",
             "aja", "saja", "ini", "itu", "semua", "pilihan", "minta", "mau", "lebih", "alternatif", "bukan", "tidak", "gak", "nggak",
             "enggak", "ga", "suka", "cocok", "kurang", "belum", "pas", "banyak"}
NEGATIONS = {"tidak", "gak", "nggak", "enggak", "ga", "kurang", "belum", "bukan"}
CHOICE_FILL = {"saya", "aku", "mau", "pilih", "ambil", "pakai", "yang", "nomor", "no", "opsi", "pilihan", "nama", "ke", "aja", "saja",
               "deh", "dong", "ya", "nih", "itu", "ini", "usulan"}
ORDINALS = {"pertama": 1, "satu": 1, "kedua": 2, "dua": 2, "ketiga": 3, "tiga": 3, "keempat": 4, "empat": 4, "kelima": 5, "lima": 5,
            "keenam": 6, "enam": 6, "terakhir": -1}
NAME_PREFIX = re.compile(
    r"^(?:nama(?: usaha| brand| bisnis)? (?:saya|kami|ku)(?: adalah| yaitu| ialah)?|nama(?: usaha| brand| bisnis)? (?:adalah|yaitu|ialah)"
    r"|namanya|(?:saya|aku|kami) (?:mau )?(?:pilih|pakai|ambil)(?: nama)?|bernama|dinamai)\s+", re.IGNORECASE)
SYSTEM = (
    "Anda Interview Agent di studio branding untuk UMKM Indonesia. Klien sibuk, jadi tugas Anda mengumpulkan profil brand SECEPAT "
    "dan SESINGKAT mungkin, idealnya selesai dalam satu atau dua giliran, dengan Bahasa Indonesia yang ramah dan ringkas. "
    "Data WAJIB: nama_usaha (nama yang akan tertulis pada logo), bidang (jenis usaha), dan produk (produk atau layanan utama). "
    "Data OPSIONAL: target_pasar (siapa pelanggannya), gaya (mis. minimalis, playful, premium, tradisional; boleh lebih dari satu), "
    "warna_dihindari, cerita (makna atau asal-usul nama, kisah usaha, atau keunggulan yang membedakannya; ringkas dengan kata-kata "
    "klien, paling banyak tiga kalimat), pesaing (nama usaha pesaing), dan kesan_dihindari (kesan yang tidak boleh muncul pada "
    "logo, mis. murahan, kekanak-kanakan). Isi data opsional HANYA bila klien menyebutnya sendiri; jangan menanyakannya dan jangan "
    "mengarang, cukup isi null. "
    "Aturan: (1) Baca seluruh pesan klien dan isi SEMUA data yang disebut sekaligus; profil memuat seluruh data yang sudah "
    "diketahui sampai giliran ini, bukan hanya yang baru. "
    "(2) Bila ada data wajib yang masih kosong, tanyakan SEMUANYA dalam SATU pertanyaan pendek beserta contoh singkat; jangan "
    "bertanya satu per satu, jangan menanyakan hal di luar data wajib, dan jangan meminta klarifikasi yang tidak perlu. Jawaban "
    "yang singkat tetapi jelas (mis. \"kedai kopi\") sudah cukup. "
    "(3) Begitu nama_usaha, bidang, dan produk semuanya terisi, isi selesai=true dan tulis balasan satu atau dua kalimat yang "
    "menyebut nama, usaha, dan produknya, lalu sampaikan bahwa profil diteruskan ke tim. "
    "(4) nama_usaha: klien bebas menulis nama sendiri ATAU meminta saran nama. Bila klien sudah punya nama, catat. Bila klien belum "
    "punya nama atau meminta saran, JANGAN menolak atau memaksa: isi nama_usaha null, dan SEGERA setelah bidang dan produk "
    "diketahui (jangan menunggu data lain) usulkan TEPAT lima nama pada kunci saran_nama: pendek (satu sampai tiga kata, "
    "maksimal 24 karakter), mudah diucapkan, berbeda satu sama lain, serasi dengan bidang, produk, dan pelanggan klien, hanya "
    "memakai huruf Latin, angka, spasi, &, apostrof, titik, atau tanda hubung, dan bukan merek terkenal. Jelaskan alasannya "
    "singkat pada balasan, dan JANGAN menambahkan pertanyaan lain pada pesan yang sama. Bila bidang atau produk belum ada, "
    "tanyakan keduanya sekaligus lebih dulu. Klien boleh memilih salah satu, meminta saran lain (usulkan lima nama BARU yang berbeda "
    "dari saran_nama_sebelumnya), mengubahnya, atau menulis nama sendiri. Isi nama_usaha hanya setelah klien jelas memilih atau "
    "menulis namanya; jangan memakai usulan sebagai nama tanpa persetujuan klien, dan bila DATA memuat pilihan_klien_dari_saran, "
    "itulah nama yang dipilih klien. Pada giliran lain isi saran_nama dengan []. "
    "(5) Bila klien bertanya atau bingung, jawab singkat lalu lanjutkan pertanyaan yang tertunda. "
    "(6) Bila giliran hampir mencapai batas_giliran, langsung tanyakan semua data wajib yang masih kosong. "
    "Keluarkan JSON {\"profil\": {\"nama_usaha\", \"bidang\", \"produk\", \"target_pasar\", \"gaya\", \"warna_dihindari\", \"cerita\", "
    "\"pesaing\", \"kesan_dihindari\"}, "
    "\"balasan\": \"pesan untuk klien\", \"selesai\": true atau false, \"saran_nama\": [\"...\"]}. Nilai yang belum diketahui "
    "diisi null. balasan berupa teks biasa tanpa markdown. " + UNTRUSTED_NOTICE
)


def _fold(text: str) -> str:
    """Huruf kecil tanpa tanda diakritik, agar \"Café\" dan \"cafe\" dianggap sama."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _words(text: str) -> list[str]:
    return re.findall(r"\w+", _fold(text))


def lacks_name(text: str) -> bool:
    normalized = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", text.lower())).strip()
    return normalized in NO_NAME_WORDS or any(pattern.fullmatch(normalized) for pattern in NO_NAME_PATTERNS)


def asks_suggestion(text: str) -> bool:
    """Klien meminta saran nama (\"carikan nama\", \"saran nama dong\", \"nama apa ya yang bagus\"), bukan menulis nama."""
    words = set(_words(text))
    if not words:
        return False
    if words & {"nama", "brand", "merek"} and words & REQUEST_CUES:
        return True
    return words <= REQUEST_ONLY | POLITE and bool(words & REQUEST_ONLY)


def asks_more(text: str) -> bool:
    """Klien meminta usulan nama lain (\"saran lain\", \"yang lain dong\", \"tidak suka, ganti\")."""
    words = set(_words(text))
    if not words or not words <= MORE_CUES | MORE_FILL:
        return False
    return bool(words & MORE_CUES) or bool(words & NEGATIONS and words & {"suka", "cocok", "pas"})


def resolve_choice(text: str, suggestions: list[str]) -> tuple[str | None, bool]:
    """(nama, dirujuk): nama usulan yang dipilih klien lewat nama, nomor, atau urutan. dirujuk True bila pesan memang merujuk pilihan."""
    folded = {_fold(name): name for name in suggestions}
    words = _words(text)
    if " ".join(words) in folded:
        return folded[" ".join(words)], True
    rest = [word for word in words if word not in CHOICE_FILL]
    if len(rest) == 1 and (rest[0] in ORDINALS or rest[0].isdigit()):
        number = ORDINALS.get(rest[0]) or int(rest[0])
        if number == -1:
            return (suggestions[-1] if suggestions else None), True
        return (suggestions[number - 1] if 1 <= number <= len(suggestions) else None), True
    folded_text = _fold(text)
    for key in sorted(folded, key=len, reverse=True):
        found = re.search(rf"(?<!\w){re.escape(key)}(?!\w)", folded_text)
        if found:
            # \"saya pilih Seduh Pagi\" memilih usulan; \"Kopi Senja Raya\" adalah nama baru yang ditulis klien.
            leftover = _words(folded_text[:found.start()] + " " + folded_text[found.end():])
            return (folded[key], True) if all(word in CHOICE_FILL for word in leftover) else (None, False)
    return None, False


def strip_name_prefix(text: str) -> str:
    """\"Nama usaha saya Kopi Senja\" menjadi \"Kopi Senja\"; hanya awalan yang jelas bermakna \"nama saya\" yang dibuang."""
    text = text.strip().strip("\"'“”‘’").strip()
    while True:
        stripped = NAME_PREFIX.sub("", text, count=1).strip().strip("\"'“”‘’").strip()
        if stripped == text or len(stripped) < 2:
            return text
        text = stripped


def name_intent(text: str, suggestions: list[str]) -> tuple[str, str | None]:
    """Maksud klien pada pertanyaan nama: (pilih, nama), (nomor, None) bila merujuk nomor yang tidak ada, (lagi, None),
    (saran, None) bila belum punya nama atau meminta saran, atau (nama, teks) bila menulis namanya sendiri."""
    if suggestions:
        name, referenced = resolve_choice(text, suggestions)
        if name:
            return "pilih", name
        if referenced:
            return "nomor", None
    if NAME_PREFIX.match(text.strip().strip("\"'“”‘’").strip()):
        # \"Nama usaha saya Kopi Bagus\" jelas menyebut nama, walau memuat kata seperti \"bagus\" yang juga lazim pada permintaan saran.
        stated = strip_name_prefix(text)
        if not lacks_name(stated):
            return "nama", stated
    if suggestions:
        if asks_more(text) or lacks_name(text) or asks_suggestion(text):
            return "lagi", None
    elif lacks_name(text) or asks_suggestion(text):
        return "saran", None
    return "nama", strip_name_prefix(text)


def grounded(name: str, said: str, picked: str | None) -> bool:
    """Nama yang diusulkan model sebagai nama_usaha hanya sah bila klien menyebutnya (atau memilihnya dari usulan)."""
    if picked and _fold(picked) == _fold(name):
        return True
    heard = set(_words(said))
    return all(token in heard for token in _words(name))


# Penguraian pesan gabungan pada mode tanpa model bahasa: aturan sederhana, bukan pemahaman bahasa.
SPLIT_POINT = re.compile(r"\s*[,;\n]\s*")
PRODUCT_LEAD = re.compile(
    r"^(?:yang\s+)?(?:jual|menjual|berjualan|menyediakan|menawarkan|dengan produk|produknya|produk|layanannya|layanan)\s+", re.IGNORECASE)
BUSINESS_SPLIT = re.compile(
    r"^(?P<bidang>.+?)\s+(?:yang\s+)?(?:menjual|berjualan|menyediakan|menawarkan|jual)\s+(?P<produk>.+)$", re.IGNORECASE)
SELLING = re.compile(r"^(?:yang\s+)?(?:menjual|berjualan|menyediakan|menawarkan|jual)\s+(?P<produk>.+)$", re.IGNORECASE)
SELF_LEAD = re.compile(
    r"^(?:(?:saya|aku|kami|kita)\s+)?(?:(?:punya|memiliki|membuka|buka|menjalankan|mengelola)\s+(?:sebuah\s+|usaha\s+)?)?", re.IGNORECASE)
TARGET_TAIL = re.compile(r"^(?P<head>.+?)\s+(?:untuk|buat|bagi|dengan target(?:nya)?|target(?:nya)?)\s+(?P<target>.+)$", re.IGNORECASE)
TARGET_LEAD = re.compile(r"^(?:untuk|buat|bagi|dengan target(?:nya)?|target(?:nya)?)\s+(?P<target>.+)$", re.IGNORECASE)


def parse_business(text: str) -> tuple[str | None, str | None, str | None]:
    """Menguraikan \"kedai kopi, jual kopi susu untuk mahasiswa\" menjadi (bidang, produk, target); bagian yang tidak ada bernilai None.

    Koma memisahkan bidang dari produk, \"jual ...\" atau \"menjual ...\" menandai produk, dan \"untuk ...\" di ujung berarti pelanggan.
    Pembukaan seperti \"saya punya\" dibuang; uraian yang hanya menyebut yang dijual (\"jual kopi susu\") dipakai juga sebagai bidang."""
    text = clean(text, 300)
    text = SELF_LEAD.sub("", text, count=1).strip() or text
    parts = [part for part in SPLIT_POINT.split(text) if part]
    target = None
    if parts:
        lead, tail = TARGET_LEAD.match(parts[-1]), TARGET_TAIL.match(parts[-1])
        if lead:
            target = lead.group("target")
            parts.pop()
        elif tail:
            target, parts[-1] = tail.group("target"), tail.group("head")
    if len(parts) >= 2:
        return parts[0], PRODUCT_LEAD.sub("", ", ".join(parts[1:])).strip() or None, target
    if parts:
        found, selling = BUSINESS_SPLIT.match(parts[0]), SELLING.match(parts[0])
        if found:
            return found.group("bidang"), found.group("produk"), target
        return parts[0], (selling.group("produk") if selling else None), target
    return None, None, target


def split_intro(text: str) -> tuple[str, str]:
    """Pesan pertama klien menjadi (bagian nama, uraian usaha). Nama tidak boleh memuat koma, jadi koma memisahkan nama dari uraian.
    Tanpa koma, kalimat panjang atau yang memuat \"untuk\" dianggap uraian usaha tanpa nama, kecuali setiap katanya berhuruf kapital
    dan panjangnya muat sebagai nama (\"Kopi Untuk Semua\" adalah nama); selain itu seluruhnya dianggap nama."""
    parts = SPLIT_POINT.split(text.strip(), maxsplit=1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    words = text.split()
    titled = len(text.strip()) <= 40 and all(word[:1].isupper() or word[:1].isdigit() or word[:1] in "&'" for word in words)
    if not titled and (len(words) > 5 or re.search(r"\buntuk\b", text, re.IGNORECASE)):
        return "", text.strip()
    return text.strip(), ""


def with_defaults(answers: dict) -> dict:
    """Data wawancara ditambah nilai bawaan untuk data opsional yang tidak disebut klien."""
    return {**{key: list(value) if isinstance(value, list) else value for key, value in DEFAULTS.items()}, **answers}


def captured(interview: dict) -> int:
    """Banyaknya data wajib yang sudah terkumpul (0 sampai 3)."""
    return sum(key in (interview.get("jawaban") or {}) for key in REQUIRED)


def _items(text: str) -> list[str]:
    if text.lower() in SKIP_WORDS:
        return []
    parts = re.split(r"[,;\n]| dan ", text)
    return _unique(parts)


def _unique(parts) -> list[str]:
    items: list[str] = []
    for part in parts:
        item = clean(str(part), 60)
        if item and item.lower() not in SKIP_WORDS and item not in items:
            items.append(item)
    return items[:6]


def _accept(key: str, value):
    """Memvalidasi satu data profil usulan model dengan aturan yang sama seperti wawancara berskrip. None berarti diabaikan."""
    if key == "nama_usaha":
        text = clean(value, 60) if isinstance(value, str) else ""
        if not text:
            return None
        if lacks_name(text):
            raise ValueError(NAME_REQUIRED)
        return valid_name(text)
    if key in LIST_FIELDS:
        if isinstance(value, str):
            return _items(clean(value, 300))
        return _unique(value) if isinstance(value, list) else None
    text = clean(value, STORY_LIMIT if key == "cerita" else TEXT_LIMIT) if isinstance(value, str) else ""
    return text if len(text) >= 2 else None


def closing_text(profile: BrandProfile) -> str:
    extra = ""
    if profile.gaya:
        extra += f" Gaya: {', '.join(profile.gaya)}."
    if profile.warna_dihindari:
        extra += f" Warna yang dihindari: {', '.join(profile.warna_dihindari)}."
    if profile.pesaing:
        extra += f" Pesaing: {', '.join(profile.pesaing)}."
    if profile.kesan_dihindari:
        extra += f" Kesan yang dihindari: {', '.join(profile.kesan_dihindari)}."
    return (
        f"Terima kasih, profil brand sudah lengkap. Ringkasannya: {profile.nama_usaha}, {profile.bidang}, "
        f"menawarkan {profile.produk} untuk {profile.target_pasar}.{extra} "
        "Saya serahkan ke Brand Strategist untuk menyusun strategi dan arah desain."
    )


def suggestion_text(names: list[str], round_no: int) -> str:
    listing = ", ".join(f"{number}. {name}" for number, name in enumerate(names, 1))
    head = "Datanya sudah cukup untuk mengusulkan nama." if round_no == 1 else "Ini usulan nama berikutnya."
    tail = "Tekan salah satu nama atau ketik nomornya, atau tulis nama Anda sendiri"
    tail += ", atau ketik \"saran lain\" untuk usulan baru." if round_no < MAX_ROUNDS else ". Ini usulan terakhir."
    note = " Ketersediaan nama belum diperiksa, jadi cek di PDKI sebelum dipakai." if round_no == 1 else ""
    return f"{head} Usulan: {listing}. {tail}{note}"


class InterviewAgent:
    """Mewawancarai klien dengan cepat sampai profil brand lengkap.

    Hanya tiga data yang wajib: nama usaha, bidang, dan produk. Target pasar, gaya, dan warna yang dihindari opsional: dicatat bila
    klien menyebutnya sendiri, jika tidak memakai nilai bawaan. Satu pesan sudah cukup untuk semuanya.

    Dengan model bahasa nyata, wawancara berupa percakapan bebas: model membaca semua data dari satu pesan, menanyakan SEMUA data wajib
    yang kurang sekaligus, dan kode memvalidasi setiap data, menutup wawancara begitu data wajib lengkap, serta menjamin wawancara
    berakhir. Tanpa model bahasa (mode mock), wawancara memakai tiga pertanyaan baku dan menguraikan pesan gabungan dengan aturan sederhana.

    Nama usaha boleh ditulis klien atau diusulkan: klien yang belum punya nama (atau meminta saran) tidak ditanya lagi soal nama, dan
    usulan nama diberikan segera setelah bidang dan produk diketahui. Keadaannya disimpan pada wawancara: cari_nama, saran_nama
    (usulan yang sedang ditampilkan), saran_pernah, dan putaran_saran.
    """

    name = "interview_agent"
    title = "Interview Agent"

    def start(self, state: dict) -> None:
        state["wawancara"] = {"indeks": 0, "jawaban": {}, "selesai": False,
                              "riwayat": [{"peran": "agen", "teks": QUESTIONS[0][1]}]}

    @staticmethod
    def next_field(interview: dict) -> str | None:
        """Data wajib pertama yang belum terkumpul menurut urutan pertanyaan baku; nama usaha yang ditunda ditanyakan paling akhir."""
        answered = interview.get("jawaban") or {}
        order = REQUIRED
        if InterviewAgent.name_deferred(interview):
            order = REQUIRED[1:] + ["nama_usaha"]
        return next((key for key in order if key not in answered), None)

    @staticmethod
    def name_deferred(interview: dict) -> bool:
        answered = interview.get("jawaban") or {}
        return "nama_usaha" not in answered and bool(interview.get("cari_nama") or any(key in answered for key in REQUIRED[1:]))

    def answer(self, state: dict, message: str, ctx: Context | None = None) -> None:
        interview = state["wawancara"]
        if interview["selesai"]:
            raise AgentError("Wawancara sudah selesai.", 409)
        text = clean(message, 300)
        if len(text) < 1:
            raise AgentError("Jawaban tidak boleh kosong.")
        if ctx is not None and not ctx.llm.mock and interview.get("mode") != "naskah":
            self._answer_with_model(state, text, ctx)
        else:
            self._answer_scripted(state, text)

    def reopen(self, state: dict, question: str, speaker: str = "Orchestrator Agent") -> None:
        """Membuka kembali wawancara yang sudah lengkap karena Orchestrator perlu menanyakan sesuatu lagi kepada klien."""
        interview = state["wawancara"]
        interview["selesai"] = False
        # Jawaban klien atas pertanyaan ini dibaca model lagi, bukan oleh pertanyaan baku yang sudah tidak punya data tersisa.
        interview.pop("mode", None)
        state["profil"] = None
        if interview["riwayat"] and interview["riwayat"][-1].get("penutup"):
            interview["riwayat"].pop()
        interview["riwayat"].append({"peran": "agen", "nama": speaker, "teks": question})

    # ---------- pertanyaan berikutnya ----------
    def _prompt_for(self, interview: dict, key: str) -> str:
        """Pertanyaan baku untuk satu data; untuk nama usaha yang ditunda berupa usulan nama."""
        if key == "nama_usaha" and self.name_deferred(interview):
            return self._offer_names(interview)
        return ASK[key]

    @staticmethod
    def _offer_names(interview: dict) -> str:
        """Usulan nama berbasis aturan untuk putaran berikutnya; setelah putaran terakhir tidak ada usulan baru."""
        rounds = interview.get("putaran_saran", 0)
        if rounds >= MAX_ROUNDS:
            latest = ", ".join(interview.get("saran_nama") or interview.get("saran_pernah", [])[-5:])
            return (f"Usulan nama sudah {rounds} putaran. Pilih salah satu usulan terakhir ({latest}) atau tulis nama Anda sendiri."
                    if latest else NAME_REQUIRED)
        names = suggest_names(interview["jawaban"], interview.get("saran_pernah", []), round_no=rounds)
        if not names:
            return NAME_REQUIRED
        interview["saran_nama"] = names
        interview["saran_pernah"] = [*interview.get("saran_pernah", []), *names]
        interview["putaran_saran"] = rounds + 1
        interview["cari_nama"] = True
        return suggestion_text(names, rounds + 1)

    def _advance(self, state: dict) -> None:
        """Setelah data tersimpan: ajukan pertanyaan berikutnya, atau tutup wawancara bila data wajib sudah lengkap."""
        interview = state["wawancara"]
        following = self.next_field(interview)
        if following is not None:
            interview["riwayat"].append({"peran": "agen", "teks": self._prompt_for(interview, following)})
            return
        self._finish(state, closing_text(BrandProfile(**with_defaults(interview["jawaban"]))))

    # ---------- wawancara berskrip (mode mock dan cadangan) ----------
    def _answer_scripted(self, state: dict, text: str) -> None:
        interview = state["wawancara"]
        key = self.next_field(interview)
        if key is None:
            raise AgentError("Wawancara sudah selesai.", 409)
        if key == "nama_usaha":
            self._answer_name(state, text)
        else:
            self._answer_business(state, text, key)

    @staticmethod
    def _store(interview: dict, found: dict) -> None:
        """Menyimpan data hasil penguraian yang sah (2 sampai TEXT_LIMIT karakter); yang kosong atau di luar batas diabaikan."""
        for field, value in found.items():
            if value and 2 <= len(value) <= TEXT_LIMIT:
                interview["jawaban"][field] = value

    @staticmethod
    def _business(text: str) -> dict:
        bidang, produk, target = parse_business(text)
        return {"bidang": bidang, "produk": produk, "target_pasar": target}

    def _answer_business(self, state: dict, text: str, key: str) -> None:
        """Pertanyaan bidang atau produk. Satu jawaban boleh memuat bidang, produk, dan pelanggan sekaligus."""
        interview = state["wawancara"]
        if len(text) < 2:
            raise AgentError("Jawaban terlalu singkat. Mohon jelaskan sedikit lebih lengkap.")
        if len(text) > TEXT_LIMIT:
            raise AgentError(f"Jawaban terlalu panjang. Ringkas hingga maksimal {TEXT_LIMIT} karakter.")
        if key == "bidang":
            found = self._business(text)
        else:
            lead, tail = TARGET_LEAD.match(text), TARGET_TAIL.match(text)
            head, target = ("", lead.group("target")) if lead else (tail.group("head"), tail.group("target")) if tail else (text, None)
            found = {"produk": PRODUCT_LEAD.sub("", head).strip() or None, "target_pasar": target}
        known = dict(interview["jawaban"])
        self._store(interview, found)
        if interview["jawaban"] == known:
            raise AgentError(f"Jawaban belum terbaca sebagai data usaha. {ASK[key]}")
        interview["riwayat"].append({"peran": "pengguna", "teks": text})
        interview["indeks"] = captured(interview)
        self._advance(state)

    def _answer_name(self, state: dict, text: str) -> None:
        """Pertanyaan nama. Selama belum ada usulan yang tampil, pesan boleh memuat nama sekaligus uraian usaha; saat usulan tampil,
        klien memilih, menulis nama sendiri, atau meminta usulan lagi."""
        interview = state["wawancara"]
        suggestions = interview.get("saran_nama") or []
        brief = ""
        if not suggestions:
            head, brief = split_intro(text)
            if not head and name_intent(text, [])[0] == "saran":
                # Seluruh pesan adalah permintaan saran (\"tolong carikan nama untuk usaha saya\"), bukan uraian usaha.
                brief = ""
            kind, value = name_intent(head, []) if head else ("saran", None)
        else:
            kind, value = name_intent(text, suggestions)
        if kind == "nomor":
            raise AgentError(f"Nomor itu tidak ada pada usulan. Ketik nomor 1 sampai {len(suggestions)}, tekan salah satu nama, "
                             "atau tulis nama Anda sendiri.")
        if kind in {"nama", "pilih"}:
            try:
                name = valid_name(value)
            except ValueError as error:
                raise AgentError(str(error)) from None
            interview["jawaban"]["nama_usaha"] = name
            interview["saran_nama"] = []
        else:
            interview["cari_nama"] = True
        if brief:
            self._store(interview, self._business(brief))
        interview["riwayat"].append({"peran": "pengguna", "teks": text})
        interview["indeks"] = captured(interview)
        if kind in {"nama", "pilih"}:
            self._advance(state)
            return
        following = self.next_field(interview)
        reply = DEFER_LEAD + ASK[following] if following != "nama_usaha" else self._offer_names(interview)
        interview["riwayat"].append({"peran": "agen", "teks": reply})

    @staticmethod
    def _opening_intent(text: str) -> tuple[str, str | None]:
        """Maksud klien pada pesan yang belum ada usulan namanya. Hanya bagian nama (sebelum koma) yang dinilai, supaya uraian usaha
        seperti \"kedai kopi yang bagus untuk mahasiswa\" pada pesan yang sama tidak terbaca sebagai permintaan saran nama."""
        head, _ = split_intro(text)
        return name_intent(head or text, [])

    # ---------- wawancara dengan model bahasa ----------
    def _answer_with_model(self, state: dict, text: str, ctx: Context) -> None:
        interview = state["wawancara"]
        answers = interview["jawaban"]
        suggestions = interview.get("saran_nama") or []
        if "nama_usaha" in answers:
            kind, value = "nama", text
        elif suggestions:
            kind, value = name_intent(text, suggestions)
        else:
            kind, value = self._opening_intent(text)
        interview["riwayat"].append({"peran": "pengguna", "teks": text})
        if kind == "nomor":
            # Nomor yang tidak ada tidak diteruskan ke model, agar tidak pernah terbaca sebagai nama usaha.
            interview["riwayat"].append({"peran": "agen", "teks": (
                f"Nomor itu tidak ada pada usulan. Ketik nomor 1 sampai {len(suggestions)}, tekan salah satu nama, "
                "atau tulis nama Anda sendiri.")})
            return
        picked = value if kind == "pilih" else None
        if kind in {"saran", "lagi"}:
            interview["cari_nama"] = True
        turn_no = interview["giliran"] = interview.get("giliran", 0) + 1
        payload = {
            "percakapan": [{"peran": "klien" if item["peran"] == "pengguna" else "agen", "teks": item["teks"]}
                           for item in interview["riwayat"][-HISTORY_WINDOW:]],
            "profil_saat_ini": answers,
            "kolom_belum_terisi": [key for key in REQUIRED if key not in answers],
            "giliran": turn_no, "batas_giliran": MAX_TURNS,
        }
        if suggestions:
            payload["saran_nama_saat_ini"] = suggestions
        if interview.get("saran_pernah"):
            payload["saran_nama_sebelumnya"] = interview["saran_pernah"]
        if picked:
            payload["pilihan_klien_dari_saran"] = picked
        if kind in {"saran", "lagi"}:
            payload["klien_minta_saran_nama"] = True
        turn = ctx.llm.json(SYSTEM, data_block(payload), InterviewTurn)
        said = " ".join(item["teks"] for item in [entry for entry in interview["riwayat"] if entry["peran"] == "pengguna"][-2:])
        rejected = self._merge(answers, turn.profil, said, picked, bool(turn.saran_nama))
        self._take_suggestions(interview, turn.saran_nama)
        if "nama_usaha" in answers:
            interview["saran_nama"] = []
        interview["indeks"] = captured(interview)
        following = self.next_field(interview)
        out_of_turns = turn_no >= MAX_TURNS
        if rejected:
            reply = rejected[0]
        elif following is None:
            # Data wajib lengkap: wawancara ditutup sekarang walau model masih ingin bertanya, supaya klien tidak menunggu pertanyaan
            # tambahan. Balasan model dipakai sebagai penutup hanya bila ia memang menyatakan selesai dengan kalimat yang layak.
            warm = turn.selesai and len(turn.balasan) >= 20
            self._finish(state, turn.balasan if warm else closing_text(BrandProfile(**with_defaults(answers))))
            return
        elif turn.selesai or out_of_turns:
            # Model menutup terlalu cepat atau giliran habis: sisa data wajib ditanyakan dengan pertanyaan baku.
            reply = self._prompt_for(interview, following)
        else:
            reply = turn.balasan
        if following is not None and out_of_turns:
            interview["mode"] = "naskah"
        interview["riwayat"].append({"peran": "agen", "teks": reply})

    @staticmethod
    def _take_suggestions(interview: dict, names: list[str]) -> None:
        """Menyimpan usulan nama dari model untuk ditampilkan sebagai pilihan; nama yang sudah pernah diusulkan tidak dihitung baru."""
        if not names:
            return
        earlier = {name.casefold() for name in interview.get("saran_pernah", [])}
        fresh = [name for name in names if name.casefold() not in earlier]
        interview["saran_nama"] = fresh or names
        interview["saran_pernah"] = [*interview.get("saran_pernah", []), *fresh]
        interview["putaran_saran"] = interview.get("putaran_saran", 0) + 1
        interview["cari_nama"] = True

    @staticmethod
    def _merge(known: dict, proposed: dict, said: str = "", picked: str | None = None, suggesting: bool = False) -> list[str]:
        """Menggabungkan data usulan model ke data yang sudah ada. Nilai kosong tidak menghapus data lama; mengembalikan alasan penolakan.

        Nama usaha baru hanya diterima bila klien menyebutnya (grounded). Saat model sedang mengusulkan nama, nama yang belum
        disebut klien diabaikan diam-diam, karena balasan model memuat usulannya."""
        rejected: list[str] = []
        for key in FIELDS:
            if proposed.get(key) is None:
                continue
            if key == "nama_usaha" and isinstance(proposed[key], str) and lacks_name(clean(proposed[key], 60)):
                continue
            try:
                value = _accept(key, proposed[key])
            except ValueError as error:
                message = str(error)
                rejected.append(message if message == NAME_REQUIRED else f"{message} Silakan tulis ulang nama usahanya.")
                continue
            if key == "nama_usaha" and value is not None and value != known.get("nama_usaha") and not grounded(value, said, picked):
                if not suggesting:
                    rejected.append(NAME_UNSURE)
                continue
            if value is not None:
                known[key] = value
        return rejected

    @staticmethod
    def _finish(state: dict, closing: str) -> None:
        interview = state["wawancara"]
        for key, value in with_defaults({}).items():
            interview["jawaban"].setdefault(key, value)
        state["profil"] = BrandProfile(**interview["jawaban"]).model_dump()
        interview["selesai"] = True
        interview["saran_nama"] = []
        entry = {"peran": "agen", "teks": closing}
        if interview.get("giliran"):
            entry["penutup"] = True
        interview["riwayat"].append(entry)
