import re


# Setiap industri: kata kunci pendeteksi, motif simbol, rona dasar, kelas Nice, serta bahan strategi.
INDUSTRIES: list[dict] = [
    {"kunci": "kopi", "label": "kopi dan minuman", "kata": ["kopi", "cafe", "kafe", "kedai", "coffee", "teh", "minuman", "boba", "jus"],
     "motif": "cup", "hue": 24, "nice": [30, 43], "english": "a coffee cup with steam",
     "nilai": ["Kehangatan", "Kualitas bahan pilihan", "Kebersamaan", "Konsistensi rasa", "Kesederhanaan"],
     "karakter": ["Hangat", "Ramah", "Jujur", "Membumi"],
     "tagline": ["Seduhan hangat untuk hari Anda.", "{nama}: ngopi jadi lebih berarti.", "Rasa yang membuat betah.",
                 "Dari biji pilihan, untuk kebersamaan.", "Sejenak hangat, setiap hari."]},
    {"kunci": "kuliner", "label": "kuliner dan makanan", "kata": ["makan", "resto", "restoran", "katering", "bakery", "roti", "kue", "snack", "camilan", "warung", "kuliner", "dapur", "masakan", "makanan"],
     "motif": "bowl", "hue": 10, "nice": [43, 30, 29], "english": "a bowl with rising steam",
     "nilai": ["Cita rasa autentik", "Kebersihan", "Kehangatan", "Bahan segar", "Keramahan"],
     "karakter": ["Hangat", "Lezat", "Akrab", "Jujur"],
     "tagline": ["Rasa rumah di setiap suapan.", "{nama}: selera yang selalu dirindukan.", "Segar, hangat, dan mengenyangkan.",
                 "Dimasak dengan sepenuh hati.", "Nikmat yang bikin kembali."]},
    {"kunci": "fashion", "label": "fashion dan busana", "kata": ["fashion", "pakaian", "busana", "hijab", "batik", "kaos", "baju", "tekstil", "konveksi", "sepatu", "tas", "aksesori"],
     "motif": "monogram", "hue": 335, "nice": [25, 18, 14], "english": "an elegant monogram of the first letter",
     "nilai": ["Percaya diri", "Kualitas jahitan", "Gaya personal", "Kenyamanan", "Keberlanjutan"],
     "karakter": ["Stylish", "Percaya diri", "Berkelas", "Ekspresif"],
     "tagline": ["Tampil sebagai dirimu.", "{nama}: gaya yang nyaman dipakai.", "Pakaian dengan cerita.",
                 "Percaya diri dari ujung ke ujung.", "Gaya lokal, kualitas terjaga."]},
    {"kunci": "teknologi", "label": "teknologi dan digital", "kata": ["teknologi", "software", "aplikasi", "digital", "startup", "ai", "saas", "web", "data", "fintech", "iot", "cloud", "game"],
     "motif": "hex", "hue": 214, "nice": [9, 42, 35], "english": "an abstract hexagon node symbol",
     "nilai": ["Inovasi", "Keandalan", "Kemudahan", "Transparansi", "Keamanan"],
     "karakter": ["Cerdas", "Tepercaya", "Presisi", "Modern"],
     "tagline": ["Teknologi yang terasa sederhana.", "{nama}: solusi yang langsung bekerja.", "Lebih cerdas, lebih ringan.",
                 "Membangun masa depan, selangkah demi langkah.", "Andal sejak klik pertama."]},
    {"kunci": "kesehatan", "label": "kesehatan dan herbal", "kata": ["kesehatan", "klinik", "apotek", "herbal", "jamu", "sehat", "medis", "terapi", "vitamin", "wellness", "dokter", "gizi"],
     "motif": "leaf", "hue": 152, "nice": [44, 5, 3], "english": "a fresh green leaf",
     "nilai": ["Kepedulian", "Keamanan", "Kealamian", "Profesionalisme", "Ketulusan"],
     "karakter": ["Peduli", "Tenang", "Tepercaya", "Bersih"],
     "tagline": ["Sehat dimulai dari yang alami.", "{nama}: peduli di setiap langkah.", "Rawat diri, rawat hidup.",
                 "Alami, aman, dan tepercaya.", "Hidup sehat jadi lebih mudah."]},
    {"kunci": "pendidikan", "label": "pendidikan dan pelatihan", "kata": ["pendidikan", "kursus", "sekolah", "belajar", "bimbel", "pelatihan", "kelas", "bootcamp", "les", "akademi", "mengajar"],
     "motif": "book", "hue": 228, "nice": [41, 16, 9], "english": "an open book",
     "nilai": ["Rasa ingin tahu", "Pendampingan", "Kualitas materi", "Kemajuan nyata", "Keterbukaan"],
     "karakter": ["Inspiratif", "Sabar", "Jelas", "Mendorong"],
     "tagline": ["Belajar jadi terasa mungkin.", "{nama}: tumbuh bersama setiap hari.", "Pintu pertama menuju kemampuan baru.",
                 "Pelan, pasti, berhasil.", "Ilmu yang bisa langsung dipakai."]},
    {"kunci": "kecantikan", "label": "kecantikan dan perawatan", "kata": ["kecantikan", "skincare", "salon", "kosmetik", "makeup", "spa", "barbershop", "parfum", "perawatan", "beauty"],
     "motif": "drop", "hue": 338, "nice": [3, 44], "english": "a water droplet",
     "nilai": ["Kepercayaan diri", "Bahan terpilih", "Kelembutan", "Keaslian", "Perawatan personal"],
     "karakter": ["Lembut", "Anggun", "Segar", "Tulus"],
     "tagline": ["Cantik yang jujur pada dirimu.", "{nama}: lembut untuk kulit, tulus untuk kamu.", "Rawat dirimu, setiap hari.",
                 "Segar dari dalam dan luar.", "Percaya diri dengan cara sendiri."]},
    {"kunci": "properti", "label": "properti dan konstruksi", "kata": ["properti", "konstruksi", "arsitek", "interior", "furnitur", "rumah", "bangunan", "renovasi", "kontraktor", "perumahan", "real estate"],
     "motif": "house", "hue": 205, "nice": [37, 36, 20], "english": "a simple house silhouette",
     "nilai": ["Kokoh", "Tepat waktu", "Transparansi", "Kenyamanan", "Ketelitian"],
     "karakter": ["Kokoh", "Tepercaya", "Rapi", "Teliti"],
     "tagline": ["Membangun tempat yang dipercaya.", "{nama}: rumah yang tumbuh bersama Anda.", "Kokoh dari fondasi.",
                 "Rapi, tepat, dan bertanggung jawab.", "Ruang untuk hidup lebih baik."]},
    {"kunci": "keuangan", "label": "keuangan dan koperasi", "kata": ["keuangan", "bank", "koperasi", "investasi", "pinjaman", "asuransi", "akuntan", "pajak", "dompet", "pembayaran"],
     "motif": "spark", "hue": 168, "nice": [36, 35], "english": "an abstract growth spark",
     "nilai": ["Kepercayaan", "Transparansi", "Kehati-hatian", "Pertumbuhan", "Kemudahan"],
     "karakter": ["Tepercaya", "Stabil", "Jelas", "Bertanggung jawab"],
     "tagline": ["Tumbuh dengan tenang.", "{nama}: jelas, aman, dan bisa diandalkan.", "Keuangan yang lebih terang.",
                 "Percaya diri mengelola uang.", "Langkah kecil, hasil nyata."]},
    {"kunci": "wisata", "label": "wisata dan perjalanan", "kata": ["wisata", "travel", "hotel", "penginapan", "tour", "liburan", "homestay", "villa", "pantai", "resor"],
     "motif": "wave", "hue": 195, "nice": [39, 43, 35], "english": "layered ocean waves",
     "nilai": ["Petualangan", "Keramahan", "Keamanan", "Pengalaman lokal", "Kenyamanan"],
     "karakter": ["Bebas", "Ramah", "Segar", "Bersemangat"],
     "tagline": ["Perjalanan yang layak diingat.", "{nama}: temukan sudut baru Nusantara.", "Santai dulu, cerita belakangan.",
                 "Dari rencana sampai pulang dengan senyum.", "Jelajah dengan tenang."]},
    {"kunci": "pertanian", "label": "pertanian dan organik", "kata": ["pertanian", "kebun", "organik", "tani", "sayur", "buah", "peternakan", "benih", "pupuk", "agro", "hidroponik"],
     "motif": "leaf", "hue": 108, "nice": [31, 1, 29], "english": "a young sprouting leaf",
     "nilai": ["Kealamian", "Keberlanjutan", "Kesegaran", "Kemitraan petani", "Kejujuran"],
     "karakter": ["Alami", "Membumi", "Segar", "Jujur"],
     "tagline": ["Segar dari tanah sendiri.", "{nama}: tumbuh dengan alam.", "Dari kebun ke meja Anda.",
                 "Alami tanpa banyak janji.", "Panen yang bisa dipercaya."]},
    {"kunci": "kreatif", "label": "kreatif dan media", "kata": ["kreatif", "desain", "agensi", "fotografi", "media", "video", "studio", "musik", "film", "konten", "branding", "ilustrasi"],
     "motif": "spark", "hue": 272, "nice": [35, 41, 42], "english": "a bright creative spark",
     "nilai": ["Orisinalitas", "Kolaborasi", "Kejelasan ide", "Ketepatan waktu", "Keberanian mencoba"],
     "karakter": ["Berani", "Ekspresif", "Segar", "Terbuka"],
     "tagline": ["Ide yang berani tampil.", "{nama}: dari gagasan menjadi karya.", "Kreatif tanpa ribet.",
                 "Cerita Anda, dengan cara kami.", "Karya yang berbicara."]},
]

DEFAULT_INDUSTRY = {
    "kunci": "umum", "label": "usaha umum", "kata": [], "motif": "monogram", "hue": 262, "nice": [35],
    "english": "a clean monogram of the first letter",
    "nilai": ["Kualitas", "Kejujuran", "Kepedulian", "Keandalan", "Kesederhanaan"],
    "karakter": ["Tepercaya", "Ramah", "Jelas", "Konsisten"],
    "tagline": ["Dibuat dengan sepenuh hati.", "{nama}: kualitas yang bisa Anda percaya.", "Sederhana, jelas, dan bisa diandalkan.",
                "Melayani dengan sungguh-sungguh.", "Hadir untuk kebutuhan Anda."],
}

STYLE_WORDS = {
    "minimalis": ["minimalis", "minimal", "simple", "simpel", "bersih", "modern", "sederhana", "clean", "kekinian"],
    "playful": ["playful", "ceria", "lucu", "fun", "muda", "santai", "colorful", "imut", "kreatif"],
    "premium": ["premium", "mewah", "elegan", "eksklusif", "luxury", "berkelas", "formal", "klasik modern"],
    "tradisional": ["tradisional", "klasik", "batik", "heritage", "etnik", "nusantara", "budaya", "kuno", "vintage", "rustic"],
}

STYLE_INFO = {
    "minimalis": {
        "nama": "Minimalis", "bahasa": "Ringkas, jelas, dan tenang. Gunakan kalimat pendek tanpa istilah berlebihan.",
        "karakter": "Modern dan tenang", "layout": "horizontal",
        "deskripsi": "Bentuk bersih dengan satu warna dominan dan banyak ruang kosong. Terasa modern, tenang, dan mudah dipakai di media apa pun.",
        "english": "minimalist, clean geometric lines, generous whitespace, a single dominant color, thin modern sans-serif wordmark"},
    "playful": {
        "nama": "Playful", "bahasa": "Santai, ramah, dan ceria; boleh menyapa langsung dengan kata \"kamu\".",
        "karakter": "Ceria dan ramah", "layout": "stacked",
        "deskripsi": "Bentuk bulat bersahabat dengan warna cerah dan huruf tebal. Terasa ramah, energik, dan mudah diingat.",
        "english": "playful, friendly rounded shapes, bright saturated colors, bold rounded wordmark, cheerful"},
    "premium": {
        "nama": "Premium", "bahasa": "Elegan dan terukur; kalimat tenang dengan pilihan kata berkelas.",
        "karakter": "Elegan dan eksklusif", "layout": "stacked",
        "deskripsi": "Nuansa gelap dengan aksen emas dan huruf serif kapital. Terasa eksklusif, matang, dan tepercaya.",
        "english": "premium luxury emblem, dark rich background with gold accents, refined serif capital letters, elegant"},
    "tradisional": {
        "nama": "Tradisional", "bahasa": "Hangat, sopan, dan bercerita; menghormati akar budaya.",
        "karakter": "Hangat dan berakar", "layout": "stacked",
        "deskripsi": "Bentuk bersudut atau lengkung dengan ornamen dan huruf serif tebal. Terasa hangat, berakar budaya, dan penuh cerita.",
        "english": "traditional heritage emblem, earthy warm palette with gold ornament, sturdy bold serif lettering, crafted feel"},
}

SKIP_WORDS = {"tidak ada", "tidak", "-", "skip", "lewati", "belum ada", "nihil", "kosong", "gak ada", "ga ada", "tidak punya", "none"}
NO_NAME_WORDS = {"belum punya", "belum ada", "tidak punya", "bantu cari", "carikan nama", "butuh nama", "belum", "tidak ada nama"}


def detect_industry(*texts: str) -> dict:
    corpus = " ".join(texts).lower()
    words = set(re.findall(r"[a-z]+", corpus))
    best, score = DEFAULT_INDUSTRY, 0
    for industry in INDUSTRIES:
        hits = sum(1 for key in industry["kata"] if key in words or (len(key) > 4 and key in corpus))
        if hits > score:
            best, score = industry, hits
    return best


def preferred_styles(styles: list[str]) -> list[str]:
    found: list[str] = []
    for text in styles:
        lower = text.lower()
        for style, words in STYLE_WORDS.items():
            if style not in found and any(re.search(rf"(?<![a-z]){re.escape(word)}(?![a-z])", lower) for word in words):
                found.append(style)
    return found
