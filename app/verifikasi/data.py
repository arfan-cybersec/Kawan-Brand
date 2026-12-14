"""Data statis Verifikasi Brand: merek terkenal, kata yang diatur, kata umum, dan pola klaim yang perlu bukti.

Daftar ini sengaja ringkas dan bukan pangkalan data merek: hasil "tidak ditemukan" di sini tidak berarti nama aman dipakai.
"""
import re


# Merek terkenal di Indonesia dan dunia yang paling sering menjadi sumber bentrokan nama pada usaha kecil.
MEREK_TERKENAL: tuple[str, ...] = (
    # kopi dan minuman
    "Starbucks", "Kopi Kenangan", "Janji Jiwa", "Fore Coffee", "Kopi Tuku", "Excelso", "Tomoro Coffee", "Luckin Coffee",
    "Anomali Coffee", "Djournal Coffee", "Coffee Bean", "Chatime", "Mixue", "Xing Fu Tang", "Haus", "Es Teh Indonesia",
    "Gulu Gulu", "Dunkin", "J.Co", "Cold Stone", "Teh Botol Sosro", "Frestea", "Fanta", "Sprite", "Coca-Cola", "Pepsi", "Aqua",
    "Le Minerale", "Ultra Milk", "Indomilk", "Nescafe", "Kapal Api", "Good Day", "Torabika", "Pocari Sweat", "Yakult", "Milo",
    # makanan dan restoran
    "KFC", "McDonalds", "Burger King", "Pizza Hut", "Dominos Pizza", "A&W", "Richeese Factory", "HokBen", "Yoshinoya", "Solaria",
    "Sushi Tei", "Genki Sushi", "Pepper Lunch", "Bakmi GM", "Bakso Boedjangan", "Es Teler 77", "Warunk Upnormal", "Mie Gacoan",
    "Geprek Bensu", "Kebab Baba Rafi", "California Fried Chicken", "Texas Chicken", "Popeyes", "Subway", "Wendys", "BreadTalk",
    "Roti O", "Holland Bakery", "Krispy Kreme", "Indomie", "Mie Sedaap", "Pop Mie", "Chitato", "Silverqueen", "Beng Beng", "Oreo",
    "Pocky",
    # ritel dan platform
    "Indomaret", "Alfamart", "Alfamidi", "Circle K", "Lawson", "FamilyMart", "Hypermart", "Transmart", "Carrefour", "Superindo",
    "Ranch Market", "Lotte Mart", "Matahari", "Ace Hardware", "Informa", "IKEA", "Miniso", "Daiso", "Watsons", "Guardian",
    "Kimia Farma", "Tokopedia", "Shopee", "Bukalapak", "Lazada", "Blibli", "Zalora", "Traveloka", "Tiket com", "Gojek", "Grab",
    "GoFood", "GrabFood", "ShopeeFood", "Maxim", "inDrive",
    # fashion
    "Nike", "Adidas", "Puma", "Reebok", "New Balance", "Converse", "Vans", "Uniqlo", "Zara", "H&M", "Erigo", "Eiger", "Consina",
    "Levis", "Lacoste", "Gucci", "Louis Vuitton", "Chanel", "Hermes", "Prada", "Dior", "Rolex", "Casio", "Swatch", "Crocs",
    "Skechers", "Under Armour", "The North Face", "Brodo", "Compass", "Ventela", "Cotton On", "Mango",
    # teknologi, media, dan pendidikan
    "Google", "Apple", "Microsoft", "Samsung", "Xiaomi", "Oppo", "Vivo", "Realme", "Huawei", "Sony", "Asus", "Acer", "Lenovo",
    "Canon", "Nikon", "Intel", "Nvidia", "Amazon", "Netflix", "Spotify", "Disney", "YouTube", "Facebook", "Instagram", "WhatsApp",
    "TikTok", "Twitter", "Telegram", "LinkedIn", "Zoom", "Canva", "Adobe", "Shopify", "Tesla", "OpenAI", "ChatGPT", "Vidio",
    "Ruangguru", "Zenius", "Gramedia",
    # telekomunikasi, keuangan, dan logistik
    "Telkom", "Telkomsel", "IndiHome", "Indosat", "XL Axiata", "Smartfren", "Pertamina", "BCA", "BRI", "BNI", "Bank Mandiri",
    "BSI", "CIMB Niaga", "Permata Bank", "Danamon", "OCBC", "Jenius", "Dana", "OVO", "GoPay", "ShopeePay", "LinkAja", "Kredivo",
    "Akulaku", "Pegadaian", "Garuda Indonesia", "Citilink", "Lion Air", "Batik Air", "JNE", "Sicepat", "Anteraja", "Pos Indonesia",
    # barang konsumsi, kosmetik, dan kesehatan
    "Unilever", "Nestle", "Danone", "Indofood", "Wings", "Mayora", "Garudafood", "Sido Muncul", "Tolak Angin", "Kratingdaeng",
    "Extra Joss", "Ponds", "Wardah", "Emina", "Make Over", "Somethinc", "Scarlett", "Azarine", "Maybelline", "LOreal", "Nivea",
    "Vaseline", "Sunsilk", "Dove", "Lifebuoy", "Rinso", "Sunlight", "Molto", "Downy", "Pepsodent", "Close Up", "Rexona",
    "Pantene", "Johnsons",
    # otomotif
    "Toyota", "Honda", "Yamaha", "Suzuki", "Daihatsu", "Mitsubishi", "Nissan", "Mazda", "BMW", "Mercedes Benz", "Hyundai",
    "Wuling", "Kia", "Isuzu", "Vespa", "Michelin", "Bridgestone",
)

# Kata yang menyebut jenis usaha atau barang secara umum, di luar daftar kata per industri pada knowledge.INDUSTRIES.
KATA_UMUM_DASAR = frozenset({
    "toko", "warung", "kedai", "depot", "rumah", "usaha", "jasa", "produk", "dagang", "store", "shop", "official", "brand", "merek",
    "studio", "agency", "agensi", "cafe", "kafe", "coffee", "resto", "restoran", "bakery", "laundry", "salon", "barbershop",
    "bengkel", "service", "servis", "online", "digital", "group", "grup", "company", "pusat", "grosir", "distributor", "supplier",
    "mart", "market", "centre", "center", "kreatif", "desain", "design", "enak", "murah", "segar", "halal", "organik",
})

# Kata yang sangat lazim pada nama usaha Indonesia sehingga hampir tidak membedakan merek.
KATA_LEMAH = frozenset({
    "jaya", "abadi", "sejahtera", "makmur", "sentosa", "maju", "mandiri", "utama", "prima", "sukses", "bersama", "global",
    "internasional", "nusantara", "indo", "indonesia", "nasional", "karya", "mitra", "sinar", "cahaya", "berkah", "barokah",
    "amanah", "lestari", "permata", "mulia", "gemilang", "perkasa", "cipta", "kawan", "sahabat",
})

# Kata pada nama yang menyiratkan izin, status resmi, atau bentuk badan usaha tertentu. Nilai: (kelompok, penjelasan).
KATA_DIATUR: dict[str, tuple[str, str]] = {
    "bank": ("perbankan", "Kata \"bank\" umumnya hanya untuk lembaga perbankan berizin OJK."),
    "asuransi": ("perasuransian", "Kata \"asuransi\" umumnya hanya untuk perusahaan asuransi berizin OJK."),
    "koperasi": ("badan usaha", "Kata \"koperasi\" dipakai badan usaha koperasi yang berbadan hukum."),
    "resmi": ("status resmi", "Kata \"resmi\" atau \"official\" menyiratkan keterkaitan dengan pemegang merek atau lembaga tertentu."),
    "official": ("status resmi", "Kata \"resmi\" atau \"official\" menyiratkan keterkaitan dengan pemegang merek atau lembaga tertentu."),
    "negara": ("lembaga atau lambang negara", "Nama lembaga atau lambang negara tidak boleh dipakai sebagai merek tanpa izin."),
    "pemerintah": ("lembaga atau lambang negara", "Nama lembaga atau lambang negara tidak boleh dipakai sebagai merek tanpa izin."),
    "kementerian": ("lembaga atau lambang negara", "Nama lembaga atau lambang negara tidak boleh dipakai sebagai merek tanpa izin."),
    "dinas": ("lembaga atau lambang negara", "Nama lembaga atau lambang negara tidak boleh dipakai sebagai merek tanpa izin."),
    "polri": ("lembaga atau lambang negara", "Nama lembaga atau lambang negara tidak boleh dipakai sebagai merek tanpa izin."),
    "tni": ("lembaga atau lambang negara", "Nama lembaga atau lambang negara tidak boleh dipakai sebagai merek tanpa izin."),
    "bumn": ("lembaga atau lambang negara", "Nama lembaga atau lambang negara tidak boleh dipakai sebagai merek tanpa izin."),
    "garuda": ("lembaga atau lambang negara", "Garuda dan Pancasila adalah lambang negara; Garuda Indonesia juga merek maskapai terkenal."),
    "pancasila": ("lembaga atau lambang negara", "Garuda dan Pancasila adalah lambang negara; Garuda Indonesia juga merek maskapai terkenal."),
    "halal": ("sertifikasi", "Kata \"halal\", \"BPOM\", atau \"SNI\" pada nama menyiratkan sertifikat atau izin edar yang harus benar-benar dimiliki."),
    "bpom": ("sertifikasi", "Kata \"halal\", \"BPOM\", atau \"SNI\" pada nama menyiratkan sertifikat atau izin edar yang harus benar-benar dimiliki."),
    "sni": ("sertifikasi", "Kata \"halal\", \"BPOM\", atau \"SNI\" pada nama menyiratkan sertifikat atau izin edar yang harus benar-benar dimiliki."),
    "apotek": ("layanan kesehatan", "Kata \"apotek\", \"klinik\", atau \"dokter\" menyiratkan layanan kesehatan yang membutuhkan izin."),
    "klinik": ("layanan kesehatan", "Kata \"apotek\", \"klinik\", atau \"dokter\" menyiratkan layanan kesehatan yang membutuhkan izin."),
    "dokter": ("layanan kesehatan", "Kata \"apotek\", \"klinik\", atau \"dokter\" menyiratkan layanan kesehatan yang membutuhkan izin."),
    "universitas": ("lembaga pendidikan", "Nama universitas, institut, atau politeknik menyiratkan lembaga pendidikan tinggi yang berizin dan terakreditasi."),
    "institut": ("lembaga pendidikan", "Nama universitas, institut, atau politeknik menyiratkan lembaga pendidikan tinggi yang berizin dan terakreditasi."),
    "politeknik": ("lembaga pendidikan", "Nama universitas, institut, atau politeknik menyiratkan lembaga pendidikan tinggi yang berizin dan terakreditasi."),
    "pt": ("bentuk badan usaha", "Menyebut PT, CV, Tbk, Persero, atau Yayasan pada nama dapat menyesatkan bila usaha belum berbadan hukum itu."),
    "cv": ("bentuk badan usaha", "Menyebut PT, CV, Tbk, Persero, atau Yayasan pada nama dapat menyesatkan bila usaha belum berbadan hukum itu."),
    "tbk": ("bentuk badan usaha", "Menyebut PT, CV, Tbk, Persero, atau Yayasan pada nama dapat menyesatkan bila usaha belum berbadan hukum itu."),
    "persero": ("bentuk badan usaha", "Menyebut PT, CV, Tbk, Persero, atau Yayasan pada nama dapat menyesatkan bila usaha belum berbadan hukum itu."),
    "yayasan": ("bentuk badan usaha", "Menyebut PT, CV, Tbk, Persero, atau Yayasan pada nama dapat menyesatkan bila usaha belum berbadan hukum itu."),
}

# Klaim pada teks yang dapat dipublikasikan dan biasanya membutuhkan bukti. Isi: (jenis, pola, saran).
_FLAGS = re.IGNORECASE
KLAIM: tuple[tuple[str, re.Pattern, str], ...] = (
    ("superlatif", re.compile(
        r"\b(?:terbaik|terbesar|terlengkap|termurah|tercepat|terenak|terlaris|termewah|tersegar|ternyaman|nomor\s*(?:1|satu)|no\.?\s*1"
        r"|paling\s+[a-z]+)\b|#\s*1\b", _FLAGS),
     "Kata pembanding seperti \"terbaik\" atau \"paling\" harus dapat dibuktikan dengan data; ganti dengan manfaat yang nyata."),
    ("eksklusivitas", re.compile(r"\b(?:satu-satunya|pertama\s+di|pelopor|hanya\s+di|hanya\s+kami)\b", _FLAGS),
     "Klaim \"pertama\" atau \"satu-satunya\" perlu bukti; hindari bila tidak dapat dibuktikan."),
    ("janji mutlak", re.compile(r"\b(?:dijamin|garansi|jaminan|pasti|tanpa\s+risiko|tanpa\s+efek\s+samping|seratus\s+persen)\b|100\s*%", _FLAGS),
     "Janji mutlak sulit dipenuhi dan dapat dianggap menyesatkan; pakai bahasa yang terukur."),
    ("klaim kesehatan", re.compile(
        r"\b(?:menyembuhkan|mengobati|obat|khasiat|terapi|menurunkan\s+berat\s+badan|pasti\s+langsing|anti-\w+)\b", _FLAGS),
     "Klaim kesehatan membutuhkan izin edar dan bukti ilmiah; hindari pada materi brand."),
    ("sertifikasi", re.compile(r"\b(?:halal|bpom|sni|bersertifikat|terakreditasi)\b|®", _FLAGS),
     "Sebut sertifikat atau izin hanya bila benar-benar dimiliki; tanda \u00ae hanya untuk merek yang sudah terdaftar."),
    ("klaim bahan", re.compile(
        r"\b(?:alami|natural|tanpa\s+(?:pengawet|bahan\s+kimia|gula|msg|pewarna)|bebas\s+(?:pengawet|bahan\s+kimia|gula|kolesterol|lemak|gluten)"
        r"|higienis|steril)\b", _FLAGS),
     "Klaim bahan alami atau bebas bahan tertentu perlu bukti komposisi dan, bila perlu, izin edar."),
    ("klaim harga", re.compile(r"\b(?:gratis|diskon|cashback)\b", _FLAGS),
     "Klaim harga atau promo harus benar dan berlaku selama materi dipakai."),
    ("rujukan ahli", re.compile(
        r"\b(?:direkomendasikan\s+(?:oleh\s+)?(?:dokter|ahli)|dokter\s+merekomendasikan|pilihan\s+(?:para\s+)?(?:dokter|ahli)|teruji\s+klinis"
        r"|terbukti\s+(?:secara\s+)?(?:klinis|ilmiah))\b", _FLAGS),
     "Rujukan ahli atau uji klinis harus disertai bukti tertulis."),
    ("keaslian", re.compile(r"\b(?:asli|original|otentik|autentik)\b", _FLAGS),
     "Klaim keaslian perlu bukti, misalnya asal bahan atau lisensi; pakai hanya bila benar."),
)
