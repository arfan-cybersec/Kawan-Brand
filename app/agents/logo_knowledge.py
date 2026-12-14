"""Pengetahuan desainer logo dari studi literatur (docs/studi-literatur-logo.md, docs/studi-literatur-simbol-logo.md, dan
docs/studi-literatur-konstruksi-logo.md).

Isinya diringkas menjadi aturan yang bisa langsung dipakai model bahasa yang menggambar simbol sebagai bentuk SVG datar:
teknik pembuatan tanda (cara desainer membangun simbol), aturan kerajinan konstruksi, tanda logo AI atau clip-art yang dilarang,
klise per bidang usaha beserta alternatifnya, dan langkah ideasi dari nama merek.
"""
import re
import zlib

# Teknik pembuatan tanda: definisi, aturan konstruksi yang cocok untuk bentuk SVG datar, dan contoh nyata (inspirasi cara, bukan untuk ditiru).
TECHNIQUES: dict[str, dict] = {
    "fusi_huruf": {
        "nama": "Fusi huruf dan objek",
        "definisi": "huruf awal nama dan objek konsep berbagi kontur sehingga menjadi satu tanda",
        "aturan": ["pakai satu huruf awal nama dan pertahankan ciri pembedanya (palang, diagonal, bukaan) agar tetap terbaca",
                   "satu batang atau satu lengkung dipakai bersama oleh huruf dan objek; jangan menumpuk ikon di atas huruf",
                   "objek diringkas menjadi 1 sampai 3 bentuk dasar",
                   "uji: orang membaca huruf yang benar tanpa penjelasan"],
        "contoh": ["Tour de France: huruf R menjadi badan pembalap, huruf O dan lingkaran menjadi roda",
                   "Baskin-Robbins: angka 31 tersembunyi di dalam huruf B dan R"],
    },
    "ruang_negatif": {
        "nama": "Ruang negatif",
        "definisi": "makna kedua muncul dari celah di antara bentuk positif",
        "aturan": ["rancang bentuk positif dan celahnya sekaligus dari satu konstruksi; jangan menempel ikon tersembunyi belakangan",
                   "celah selebar sedikitnya satu unit ketebalan (sekitar 6% lebar simbol) agar tetap terlihat pada 24 px",
                   "tepi celah sejajar sumbu 0, 45, atau 90 derajat, atau mengikuti busur lingkaran yang sama",
                   "bentuk kedua harus terbaca pada siluet hitam-putih"],
        "contoh": ["FedEx: panah terbentuk di antara huruf E dan x",
                   "NBC: tubuh burung merak adalah ruang di antara enam bulu"],
    },
    "reduksi_geometris": {
        "nama": "Reduksi geometris pada grid lingkaran",
        "definisi": "objek dibangun ulang hanya dari busur beberapa lingkaran dan garis lurus",
        "aturan": ["pakai hanya 2 sampai 4 jari-jari (mis. R, R/2, R/4); setiap lengkung adalah busur salah satunya (perintah A atau circle)",
                   "pusat lingkaran di titik grid bulat; sambungan busur bersinggungan, tanpa tekukan",
                   "hindari kurva bebas yang acak bila busur cukup",
                   "sisakan hanya ciri yang membuat objek dikenali; buang detail lain"],
        "contoh": ["burung Twitter: seluruh lengkungnya diambil dari beberapa lingkaran yang bersinggungan",
                   "Mercedes: tiga lengan 120 derajat di dalam lingkaran"],
    },
    "dua_makna": {
        "nama": "Dua makna dalam satu bentuk",
        "definisi": "satu bentuk sederhana yang sah dibaca dengan dua tafsir yang sama-sama relevan dengan merek",
        "aturan": ["tulis dulu dua tafsirnya, lalu cari bentuk primitif (cincin, busur, tetes, persegi) yang memuat keduanya",
                   "setiap tafsir harus relevan dengan merek; buang tafsir yang dipaksakan",
                   "tanpa detail tambahan untuk menjelaskan; ambiguitas yang terkendali adalah kekuatannya"],
        "contoh": ["Gojek: cincin dengan titik dibaca sebagai tombol daya, pin peta, dan pengemudi dari atas",
                   "Toblerone: gunung yang menyembunyikan beruang berdiri"],
    },
    "abstraksi_atribut": {
        "nama": "Abstraksi sifat, bukan objek",
        "definisi": "menggambarkan sifat utama merek (cepat, hangat, tersambung, segar) dengan bentuk dasar, bukan menggambar objeknya",
        "aturan": ["tentukan satu sifat dalam satu kata dari karakter merek",
                   "terjemahkan menjadi bentuk dasar: diagonal untuk gerak, busur bertingkat untuk kehangatan, modul bertaut untuk kebersamaan",
                   "satu penyimpangan kecil memberi hidup (mis. kemiringan 10 sampai 15 derajat)",
                   "hindari bentuk umum milik bidang lain (gelombang suara, panah naik)"],
        "contoh": ["Spotify: tiga busur miring menggambarkan suara yang mengalir",
                   "Formula 1: mobil rendah menikung dari tiga bentuk, angka 1 muncul dari ruang negatif"],
    },
    "modular_radial": {
        "nama": "Modul berulang atau simetri putar",
        "definisi": "satu modul sederhana diulang atau diputar pada satu pusat",
        "aturan": ["rancang satu modul dari 1 sampai 2 bentuk, ulangi 3, 4, 6, atau 8 kali dengan sudut sama (120, 90, 60, 45 derajat)",
                   "celah antarmodul rata",
                   "periksa bentuk tak disengaja (salib, swastika, simbol agama) dan hindari",
                   "beri satu titik asimetri bermakna (mis. satu modul berwarna aksen) agar tidak sekadar dekoratif"],
        "contoh": ["Chase: empat baji membentuk segi delapan dengan lubang persegi",
                   "motif kawung yang diringkas menjadi empat modul elips di sekitar pusat"],
    },
    "potongan": {
        "nama": "Potongan objek",
        "definisi": "hanya menampilkan bagian paling khas dari objek, dipotong dengan satu garis atau satu busur",
        "aturan": ["pilih satu ciri khas (gigitan, ujung, lengkung, tanduk) yang membedakan objek dari objek lain",
                   "potong dengan satu garis lurus atau satu busur, bukan potongan acak",
                   "bagian yang tersisa tetap cukup untuk dikenali; uji tidak tertukar dengan objek lain pada 24 px"],
        "contoh": ["Apple: gigitan dibuat agar apel tidak tertukar dengan ceri",
                   "Starbucks: hanya wajah siren yang dipertahankan, cincin dan tulisan dibuang"],
    },
    "tumpang_tindih": {
        "nama": "Tumpang tindih dua bentuk",
        "definisi": "dua bentuk dasar saling menimpa dan irisannya menjadi warna ketiga yang bermakna (pertemuan, perpaduan)",
        "aturan": ["dua, paling banyak tiga, bentuk dasar",
                   "irisan digambar sebagai bentuk tersendiri dengan warna jelas; tanpa transparansi",
                   "irisan cukup besar (sekitar seperlima luas bentuk) agar terbaca"],
        "contoh": ["Mastercard: dua lingkaran yang irisannya berwarna sendiri"],
    },
}
LETTER_TECHNIQUE = "fusi_huruf"
CORE_TECHNIQUES = ("fusi_huruf", "ruang_negatif", "reduksi_geometris")
ROTATING_TECHNIQUES = ("dua_makna", "abstraksi_atribut", "modular_radial", "potongan", "tumpang_tindih")

CRAFT = (
    "PENGETAHUAN DESAINER IDENTITAS (studi literatur: Paul Rand, Chermayeff & Geismar & Haviv, David Airey, Lindon Leader/FedEx, "
    "Todd Waterbury & Martin Grasser/Twitter, Pentagram, Material Design). Simbol profesional DIBANGUN dari sistem, bukan digambar "
    "bebas, dan pekerjaan utamanya adalah mengurangi. Tom Geismar: mulai dari hitam-putih dan pikirkan tanda sebagai siluet. "
    "IDEASI: bedah NAMA usaha (arti, asal kata, bunyi, huruf khas), daftar objek dan sifat merek, coret objek yang dipakai semua "
    "pesaing (klise_bidang.hindari), lalu pertemukan satu makna nama dengan satu objek atau sifat lewat TEKNIK pada DATA. Tulis di "
    "rencana: makna nama yang dipakai, gagasan, dan cara teknik itu diterapkan. HURUF di dalam simbol hanya boleh dipakai bila teknik "
    "pada DATA adalah Fusi huruf dan objek; teknik lain menggambar simbol TANPA huruf apa pun, agar konsep-konsep dalam satu proyek "
    "tidak semuanya berupa inisial. "
    "KONSTRUKSI: semua goresan memakai unit ketebalan pada DATA, kelipatan lain hanya 0,5x, 1,5x, atau 2x; hanya 2 sampai 4 "
    "jari-jari lengkung di seluruh simbol dan semua lengkung berupa busur lingkaran yang "
    "bersinggungan; sudut dari set 0, 45, 90 derajat (30 dan 60 bila konsisten); koordinat bulat pada grid; satu sumbu simetri atau "
    "satu pusat putar, asimetri harus disengaja; celah dan lubang sedikitnya satu unit ketebalan; satu bentuk dominan, satu atau dua "
    "pendukung, paling banyak satu aksen; bentuk bulat dibuat sedikit melewati garis bantu (overshoot "
    "2 sampai 4%) agar tampak sama besar dengan bentuk bersudut; lingkaran yang berdampingan dengan persegi dibuat sekitar 11% lebih "
    "lebar agar bobotnya setara; simbol harus utuh sebagai siluet hitam di atas putih lebih dulu, baru "
    "diberi warna: satu warna utama ditambah satu aksen yang menutup paling banyak 20% luas simbol. "
    "JANGAN PERNAH (tanda logo AI atau clip-art): bintang kilau, percikan, titik, gelembung, garis kecepatan, daun atau tetesan tempelan; "
    "swoosh; globe, panah naik, jabat tangan, roda gigi generik; ilustrasi harfiah yang lengkap dengan detail; dua simbol bidang usaha "
    "dalam satu tanda (mis. sendok, garpu, dan topi koki); ketebalan dan jari-jari yang campur aduk; ornamen simetris tanpa makna "
    "(kelopak, laurel, pita, bintang, tulisan EST.); lencana lingkaran berisi ikon generik; wajah atau maskot bergaya emoji; bentuk "
    "yang ditempel tanpa konstruksi berulang; motif budaya yang ditempel utuh (ambil prinsipnya: ritme, arah, kerapatan, ruang negatif); "
    "kemiripan dengan merek terkenal; makna tak sengaja pada siluet (tanduk setan, senjata, simbol agama atau politik). "
)
REVIEW_CRAFT = (
    "Periksa juga kerajinan konstruksi menurut studi literatur: apakah teknik pada DATA benar-benar terlihat; ketebalan dan jari-jari "
    "konsisten; tidak ada tanda logo AI atau clip-art (hiasan lepas, ilustrasi harfiah, dua simbol bidang usaha, ornamen tanpa makna, "
    "wajah bergaya emoji, objek yang menjadi klise bidang usaha pada DATA). "
)

# Klise per bidang usaha UMKM dan arah alternatifnya (studi literatur bagian B4).
SECTORS: list[dict] = [
    {"kunci": "kopi", "kata": ["kopi", "coffee", "kafe", "cafe", "espresso", "barista", "roastery"],
     "hindari": ["cangkir beruap", "biji kopi tunggal atau berpasangan", "tiga garis uap", "hati latte art", "lencana bulat berisi figur"],
     "alternatif": ["arsitektur atau jendela lokal yang diabstraksi", "alat seduh (grinder, pour-over) diringkas jadi bentuk dasar",
                    "biji kopi sebagai bagian huruf awal", "bentuk geometris abstrak dari makna nama"]},
    {"kunci": "bakery", "kata": ["bakery", "roti", "kue", "pastry", "donat", "bolu"],
     "hindari": ["tangkai gandum", "croissant", "rolling pin dan whisk", "topi koki"],
     "alternatif": ["tungku atau oven diringkas", "pola sayatan di permukaan roti", "gandum diringkas menjadi beberapa goresan saja",
                    "huruf awal dengan lengkung adonan"]},
    {"kunci": "kuliner", "kata": ["makan", "rumah makan", "resto", "restoran", "warung", "kuliner", "masakan", "katering", "padang",
                                  "sate", "bakso", "mie", "ayam", "seafood"],
     "hindari": ["sendok dan garpu bersilang", "topi koki", "tudung saji", "piring dengan garpu", "mangkuk beruap"],
     "alternatif": ["alat masak atau sajian khas (tungku, kukusan, wajan, daun pisang) sebagai satu bentuk",
                    "momen makan dari bentuk khas menu", "huruf awal dengan satu detail rasa", "ciri arsitektur daerah asal masakan"]},
    {"kunci": "fashion", "kata": ["fashion", "butik", "busana", "pakaian", "hijab", "baju", "konveksi", "kaos", "batik", "tas", "sepatu"],
     "hindari": ["gantungan baju", "siluet gaun", "inisial bertaut ala rumah mode mewah"],
     "alternatif": ["monogram dengan satu detail khas", "jarum dan benang atau kancing yang diringkas", "satu bentuk jahitan atau lipatan kain"]},
    {"kunci": "kecantikan", "kata": ["skincare", "kecantikan", "kosmetik", "salon", "spa", "beauty", "serum", "makeup", "perawatan"],
     "hindari": ["profil wajah wanita", "daun dengan tetesan", "bunga garis", "kupu-kupu", "kelopak simetris", "bintang kilau"],
     "alternatif": ["satu tanda presisi yang tenang", "satu tumbuhan lokal bahan utama, diringkas", "lengkung dari bentuk kemasan atau makna nama",
                    "dua bentuk bertumpuk sebagai perpaduan formula"]},
    {"kunci": "otomotif", "kata": ["bengkel", "motor", "otomotif", "mobil", "sparepart", "onderdil", "servis", "modifikasi", "ban"],
     "hindari": ["kunci pas", "roda gigi", "piston", "siluet motor atau mobil", "api atau percikan", "spidometer generik", "lencana"],
     "alternatif": ["velg diringkas menjadi lingkaran dan jari-jari radial", "huruf awal dari bentuk mur segi enam",
                    "diagonal tegas sebagai sifat laju", "potongan satu bagian khas kendaraan"]},
    {"kunci": "cuci", "kata": ["cuci mobil", "car wash", "carwash", "cuci motor", "detailing", "salon mobil"],
     "hindari": ["busa atau gelembung", "tetesan air", "percikan", "mobil dengan semprotan", "bintang kilau"],
     "alternatif": ["lengkung bodi mobil dari satu kurva", "kilau sebagai potongan diagonal ruang negatif", "huruf awal dengan garis pantulan"]},
    {"kunci": "laundry", "kata": ["laundry", "londri", "binatu", "dry clean", "setrika"],
     "hindari": ["mesin cuci bulat", "gelembung", "baju terlipat", "tetesan", "bintang kilau"],
     "alternatif": ["lingkaran pintu mesin sebagai bentuk dasar dengan huruf awal", "lipatan kain atau kerah sebagai bentuk",
                    "gantungan sebagai huruf"]},
    {"kunci": "properti", "kata": ["properti", "perumahan", "rumah", "kontraktor", "konstruksi", "arsitek", "interior", "real estate", "renovasi"],
     "hindari": ["chevron atap di atas inisial", "siluet gedung atau kota", "kunci generik", "rumah di dalam lingkaran"],
     "alternatif": ["pintu atau jendela sebagai ruang negatif", "kunci yang kepalanya rumah", "bentuk dari tipe bangunan atau kawasan yang dijual"]},
    {"kunci": "pendidikan", "kata": ["kursus", "sekolah", "bimbel", "les", "pendidikan", "pelatihan", "akademi", "belajar", "paud"],
     "hindari": ["topi toga", "buku terbuka dengan apel", "pensil generik", "tunas di dalam lingkaran"],
     "alternatif": ["ujung pensil sebagai bentuk dasar", "tangga dari modul berulang", "huruf awal sebagai pintu atau buku terbuka"]},
    {"kunci": "kesehatan", "kata": ["klinik", "kesehatan", "apotek", "dokter", "medis", "herbal", "jamu", "terapi", "gigi"],
     "hindari": ["salib merah (dilindungi hukum)", "stetoskop", "garis detak jantung", "caduceus dua ular", "gigi literal untuk klinik gigi"],
     "alternatif": ["bentuk lembut berlengkung terbuka yang memberi rasa aman", "tongkat satu ular (Asklepios) yang diringkas",
                    "tanda plus dari ruang negatif dengan warna biru atau hijau"]},
    {"kunci": "teknologi", "kata": ["teknologi", "aplikasi", "software", "digital", "startup", "it", "web", "data", "app"],
     "hindari": ["globe berorbit", "swoosh", "sirkuit", "heksagon generik", "awan", "kurung kode"],
     "alternatif": ["satu nilai (kecepatan, struktur) dijadikan geometri", "satu bentuk dua makna", "huruf awal dari lingkaran dan persegi"]},
    {"kunci": "pertanian", "kata": ["pertanian", "tani", "kebun", "organik", "sayur", "buah", "agro", "hidroponik", "peternakan"],
     "hindari": ["gandum dengan matahari dan daun", "traktor dan lumbung", "daun dengan tetesan", "pemandangan dalam lencana"],
     "alternatif": ["satu komoditas lokal (padi, kakao, vanili) sebagai bentuk dasar", "matahari terbit bergaris", "baris tanam sebagai pola berulang",
                    "daun yang menjadi huruf"]},
    {"kunci": "kreatif", "kata": ["kreatif", "agensi", "desain", "studio", "fotografi", "video", "konten", "clipper", "editing", "media", "musik"],
     "hindari": ["jendela browser dan kursor", "kurung kode", "globe", "palet cat", "lensa kamera generik", "tombol putar generik"],
     "alternatif": ["konstruksi geometris yang jelas sebagai bukti keahlian", "satu warna berani", "huruf awal dengan satu potongan khas"]},
    {"kunci": "wisata", "kata": ["wisata", "travel", "tour", "hotel", "penginapan", "villa", "homestay", "liburan", "resort"],
     "hindari": ["pesawat mengelilingi globe", "pohon kelapa dan matahari terbenam", "koper", "kompas", "peta"],
     "alternatif": ["garis gunung atau pantai lokasi tertentu dalam satu tarikan", "abstraksi jalur perjalanan", "pin lokasi yang menjadi huruf"]},
    {"kunci": "keuangan", "kata": ["keuangan", "koperasi", "bank", "pinjaman", "investasi", "asuransi", "akuntansi", "pajak"],
     "hindari": ["tanda mata uang atau tumpukan koin", "perisai generik", "grafik naik dengan panah", "jabat tangan"],
     "alternatif": ["modul berputar sebagai anggota yang bergotong royong", "tiang atau kolom yang digambar ketat", "satu cincin tegas"]},
]
GENERAL = {"kunci": "umum", "hindari": ["swoosh", "globe", "bola lampu", "roda gigi", "bintang kilau", "lencana bulat generik"],
           "alternatif": ["makna nama usaha diolah menjadi satu bentuk geometris", "huruf awal dengan satu detail khas"]}


def sector(*texts: str) -> dict:
    """Bidang usaha yang paling cocok dengan teks profil, dengan klise yang dihindari dan arah alternatif."""
    corpus = " " + " ".join(texts).casefold() + " "
    best, score = GENERAL, 0
    for item in SECTORS:
        hits = sum(2 if " " in word else 1 for word in item["kata"] if re.search(rf"(?<![a-z]){re.escape(word)}(?![a-z])", corpus))
        if hits > score:
            best, score = item, hits
    return {"hindari": best["hindari"], "alternatif": best["alternatif"]}


def assign_techniques(name: str, recipes: list[dict | None]) -> list[str]:
    """Teknik berbeda untuk setiap konsep, seperti desainer yang menjelajah beberapa pendekatan: fusi huruf, ruang negatif, reduksi
    geometris, dan satu teknik lain yang diputar menurut nama usaha. Konsep berkategori huruf selalu mendapat fusi huruf."""
    extra = ROTATING_TECHNIQUES[zlib.crc32(name.casefold().encode()) % len(ROTATING_TECHNIQUES)]
    pool = [*CORE_TECHNIQUES, extra]
    result: list[str | None] = [None] * len(recipes)
    letter = next((index for index, recipe in enumerate(recipes) if (recipe or {}).get("kategori") == "huruf"), None)
    if letter is not None:
        result[letter] = LETTER_TECHNIQUE
        pool.remove(LETTER_TECHNIQUE)
    rest = iter(pool + list(ROTATING_TECHNIQUES))
    for index in range(len(recipes)):
        if result[index] is None:
            result[index] = next(rest)
    return result


def technique_brief(key: str) -> dict:
    item = TECHNIQUES[key]
    return {"nama": item["nama"], "definisi": item["definisi"], "aturan": item["aturan"],
            "contoh_cara_saja_jangan_ditiru": item["contoh"]}
