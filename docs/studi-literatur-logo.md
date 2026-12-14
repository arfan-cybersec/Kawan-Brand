# Studi Literatur: Cara Desainer Profesional Membuat Logo, untuk Pipeline AI Logo UMKM Indonesia

**Catatan metodologi:** Saya mengumpulkan sekitar 65 sumber unik melalui web search dan fetch. Sumber terdiri dari esai primer (Paul Rand/AIGA), transkrip wawancara (Tom Geismar/99% Invisible), buku (Identify, Logo Design Love, Designing Brand Identity), artikel praktisi, dokumentasi API (Recraft, Ideogram, OpenAI, vtracer, potrace), paper arXiv, dan hukum Indonesia (UU 20/2016). Tidak ada file di repositori yang diubah.

Tiga hal perlu diketahui sebelum membaca:
- Banyak blog "how-to" berkualitas campuran. Saya menandai klaim yang berasal dari satu sumber lemah dengan **[lemah]** atau **[inferensi]**.
- Beberapa halaman gagal di-fetch penuh (403 atau timeout): Wolff Creative, 99designs, Canva, Creative Market, Springer, dan transkrip 99pi. Untuk halaman itu saya hanya memakai cuplikan hasil pencarian, dan itu ditandai **(snippet)**.
- Daftar pustaka lengkap ada di Bagian D. Rujukan di teks memakai format [nomor].

---

## 0. Ringkasan Eksekutif

1. **Logo profesional lahir dari proses, bukan dari satu kali generate.** Prosesnya: brief, riset kompetitor, 20–30 sketsa hitam-putih, 3–5 konsep matang, uji skala, lalu mockup [14][16][18][4]. Pipeline AI sebaiknya meniru tahapan ini: LLM menulis strategi, model gambar mengeksplorasi banyak thumbnail, lalu ada seleksi dan uji otomatis.
2. **Tiga kriteria inti dari studio kelas dunia:** *appropriate, distinctive/memorable, simple/versatile* (Chermayeff & Geismar & Haviv) [1][4][5]. Rand menambahkan satu syarat praktis: logo harus "reproducible in one color and in exceedingly small sizes" [2].
3. **Ciri logo "AI/template":** simbol generik (swoosh, globe, daun), terlalu banyak detail, gradien/bevel/3D, teks salah eja atau kerning buruk, hasil raster, tidak ada versi monokrom/terbalik, dan tidak ada sistem [31][32][24]. Penyebab utamanya adalah brief yang terlalu umum dan "rata-rata" data latih [32].
4. **Aturan emas prompting:** prompt logo adalah "subtraction". Minta flat, vektor, bentuk geometris sederhana, 1–3 warna, latar polos, dan ruang negatif, lalu blokir gradien/3D/tekstur/detail lewat negative prompt [38][39][37]. Minta ikon tanpa teks, lalu set tipografi dengan font sungguhan di kode, karena teks AI rawan salah [37][39][41].
5. **Rute vektor:** gunakan model yang mengeluarkan SVG langsung (Recraft V3 SVG) [41], atau raster → vtracer/potrace [45][46]. LLM menulis SVG dengan baik hanya untuk bentuk geometris sederhana, dan benchmark menunjukkan kualitas turun saat kompleksitas naik [54][60].
6. **Konteks Indonesia:** UU 20/2016 Pasal 20–21 menolak merek yang tidak punya daya pembeda, deskriptif/umum, menyesatkan, atau mirip lambang negara dan merek pihak lain [62][63]. Untuk motif batik, ambil prinsip visualnya (ritme, kerapatan, ruang negatif) dan jangan menempel motif tradisional secara literal [68][69].

---

## 1. Prinsip Klasik Logo yang Baik

### Temuan utama
- **Paul Rand, "Logos, Flags, and Escutcheons" (AIGA, 1991)** [2]:
  - "A logo doesn't sell (directly), it identifies."
  - "A logo derives its meaning from the quality of the thing it symbolizes, not the other way around."
  - "The role of the logo is to point, to designate — in as simple a manner as possible. A design that is complex, like a fussy illustration or an arcane abstraction, harbors a self-destruct mechanism. … Simplicity is difficult to achieve, yet worth the effort."
  - Efektivitas bergantung pada: *distinctiveness, visibility, useability, memorability, universality, durability, timelessness*.
  - Rand juga menulis bahwa subjek logo "relatively little importance" dan "appropriateness" tidak selalu menentukan. Contohnya simbol Mercedes dan buaya Lacoste, yang tidak berhubungan dengan produknya.
  - Satu-satunya hal yang wajib: logo menarik dan "reproducible in one color and in exceedingly small sizes".
- **Chermayeff & Geismar & Haviv (*Identify*, 2011)** [3]:
  - Tom Geismar di 99% Invisible menyebut tiga kriteria: *appropriate*, *distinctive*, dan *versatile* untuk semua ukuran dan material [5][1]. Ia juga menyatakan "it's never love at first sight". Mereka menunjukkan logo dalam aplikasi nyata saat presentasi [5].
  - Sagi Haviv merumuskannya sebagai: *appropriate in form and concept; distinctive and memorable; simple* ("uncomplicated in form so it can work flexibly everywhere") [1][4].
  - Haviv membedakan logotype (nama yang digambar) dari simbol. Klien baru "berhak" punya simbol hanya bila ada alasan nyata, seperti nama panjang atau banyak divisi [4].
  - Riset firma ini kuantitatif. Dalam studi US Open, hanya 9% dari 1.000 orang mengenali logo lama, dan data ini menentukan mandat desain [4].
  - Mereka melakukan "knockout search" untuk logo yang sudah ada sebelum presentasi. Distinctiveness dinilai dalam satu kategori usaha [1].
  - Contoh NBC peacock: 11 bulu dipangkas jadi 6 [1].
- **Michael Bierut (Pentagram, buku *How To*)** [6][7]:
  - Logo baru "is an empty vessel awaiting the meaning that will be poured into it by history and experience. The best thing a designer can do is make that vessel the right shape for what it's going to hold."
  - Ia mengingatkan bahwa identitas bukan sekadar logo.
- **David Airey, *Logo Design Love*** [8][9]:
  - Tujuh prinsip: *keep it simple, make it relevant, incorporate tradition, aim for distinction, commit to memory, think small, focus on one thing*.
  - Proses: "questions before ideas", mind-mapping, dan "step away from the computer".
  - Studi kasus Tenon menunjukkan "shield + T" lahir dari mind-map [9].
- **Alina Wheeler, *Designing Brand Identity*** [10][11]: lima fase yaitu riset dan analisis, strategi brand/identitas, desain identitas, aplikasi, dan manajemen aset. Proses lengkapnya dipetakan Airey [11]: audit, brand brief, "brainstorm big idea", desain, trademark, aplikasi, peluncuran, dan standar/guideline.
- **Aaron Draplin:** kelas Skillshare menekankan riset latar, struktur geometris, tipografi, pilihan warna, dan penyederhanaan [12]. Tips yang dikutip di Creative Market (snippet): uji logo di atas warna dasar gelap (bukan hanya putih) dan di mockup (kaus, topi, avatar) [13]. **[Bukti Draplin terbatas; saya tidak membaca kutipan primernya.]**
- **Toptal "S.M.A.R.T."** [14]: Simple, Memorable, Ageless, Reliable (fleksibel dan scalable), Thoughtful.
- **Bierut/Rand/Geismar sepakat:** logo bukan penjelasan bisnis. Makna datang dari penggunaan konsisten [2][6][1].

### Aturan yang bisa di-encode
- R1.1 Satu ide utama per logo. Kalau tidak bisa dijelaskan dalam satu kalimat pendek, anggap gagal [1].
- R1.2 Logo tidak perlu menggambarkan bisnis secara literal (anti-pola: ikon gigi untuk dokter gigi) [2][24][18].
- R1.3 Setiap konsep wajib lolos tiga kriteria: appropriate, distinctive, dan simple/versatile.
- R1.4 Wajib lolos uji "1 warna + ukuran kecil" (Rand) [2].
- R1.5 Langkah "knockout search": cek kemiripan dengan merek yang ada dalam kategori yang sama [1][5]. Phiora, misalnya, memeriksa kemiripan bentuk terhadap 3.400+ ikon merek terkenal [21].
- R1.6 Jangan percaya diri bahwa logo akan "menjual". Strategi dan konsistensi yang membuatnya bermakna [2][6].

---

## 2. Proses Desain Logo Profesional

### Temuan utama
- Alur umum dari beberapa sumber [14][16][17][18][15][11]:
  1. **Brief/discovery:** tujuan, audiens, positioning, kompetitor, deliverables, anggaran, dan stakeholder [14]. Sesi discovery 2–3 jam menghasilkan one-page strategic brief [15 (snippet)].
  2. **Riset visual dan kompetitor:** peta kompetitor 10–15 logo pada dua sumbu (misalnya klasik↔modern, serius↔playful), lalu cari ruang kosong. Kenali konvensi kategori dan patahkan satu konvensi saja [18].
  3. **Daftar aplikasi:** favicon, avatar bulat, header, bordir, signage, stempel (1 warna), kemasan [18].
  4. **Mind-map dan thumbnail:** tulis 30–50 kata asosiasi dari 3 kata kepribadian, gambar thumbnail kecil (maks 1 menit tiap kotak), dan padukan dua konsep (misalnya daun + huruf) [18][17].
  5. **Sketsa kasar dahulu:** 20–30 sketsa hitam-putih, lalu bawa 3–5 terbaik ke vektor [15 (snippet)][16 (snippet)][18]. Ide menarik biasanya muncul di sketsa ke-10 sampai ke-30 [18].
  6. **Tipografi (uji 5–10 typeface per konsep) dan warna (2–3 variasi per konsep)** [15 (snippet)].
  7. **Presentasi 3–5 konsep matang:** sertakan rasional, variasi, dan mockup konteks nyata [15 (snippet)][16 (snippet)][4].
  8. **Refinement, lalu delivery** paket file: primary/horizontal/stacked/ikon, SVG/EPS/PDF/PNG [18][16 (snippet)].
- Pentagram/Paula Scher: sketsa 5 menit di serbet untuk Citi hanyalah pemicu. Pengujian tipografi dan aplikasi berlangsung hampir setahun [36]. Pelajarannya: keputusan akhir bergantung pada penilaian, dan itu sulit diotomatisasi.
- Brief template berguna (logoinspirations [18]): bisnis dalam satu kalimat, audiens, pembeda, **3 kata kepribadian**, **3 kata "tidak boleh terasa seperti"**, posisi harga, kendala, dan timeline. Daftar "tidak boleh" disebut baris paling berguna.

### Aturan untuk pipeline AI
- R2.1 LLM harus menghasilkan **creative brief terstruktur** sebelum prompt gambar apa pun (lihat template Bagian B.3).
- R2.2 **Generate banyak, seleksi sedikit:** minimal 12–20 thumbnail hitam-putih tanpa teks, lalu pilih 3–5, lalu perhalus. Ini setara fase sketsa [18][17].
- R2.3 Tahap eksplorasi **hitam-putih dulu**: warna bisa menyembunyikan bentuk yang lemah [18].
- R2.4 Hasil akhir berupa paket: lockup horizontal, stacked, ikon-saja, versi 1 warna, versi terbalik, dan mockup (kartu nama, kemasan, avatar, papan nama) [18][26][4].
- R2.5 Sertakan rasional singkat per konsep (apa idenya, mengapa cocok), seperti presentasi profesional [15 (snippet)].

---

## 3. Tipe Logo dan Kapan Memilihnya

### Temuan utama (konsisten antar sumber [19][20][18])
| Tipe | Pilih bila | Risiko |
|---|---|---|
| Wordmark | Nama pendek, khas, mudah dieja | Nama panjang tidak terbaca saat kecil |
| Lettermark/monogram | Nama panjang; inisial sudah dikenal | Merek baru tidak punya pengenalan inisial |
| Pictorial | Ada objek sederhana yang bisa dimiliki merek | Ikon literal jarang distinktif |
| Abstract | Perlu simbol fleksibel | Tidak bermakna sampai dipelajari audiens |
| Mascot | Keluarga, F&B, komunitas, olahraga | Sulit dikecilkan; butuh versi sederhana |
| Emblem | Heritage, kafe, sekolah, kerajinan | Teks kecil dalam badge hilang di ukuran kecil |
| Combination | Merek baru perlu pengenalan nama dan ikon | Perlu sistem lockup yang jelas |

- Default untuk usaha kecil baru: **combination mark**. Nama membangun pengenalan, sedangkan ikon cocok untuk avatar dan favicon [19][20][18][33].
- Pictorial atau simbol murni baru berfungsi setelah merek punya pengenalan [20][33]. Rand sependapat: logo bermakna setelah dikenal [2].
- Haviv: simbol hanya bila ada alasan nyata. Selain itu logotype yang digambar dengan baik sudah cukup [4].

### Aturan keputusan (bisa dijadikan pohon keputusan LLM)
- R3.1 Nama ≤ 8 huruf, khas, mudah dieja → wordmark kustom atau combination.
- R3.2 Nama > 2 kata atau > 15 karakter → lettermark/monogram + nama lengkap di lockup.
- R3.3 F&B, jajanan, produk keluarga → mascot sederhana atau emblem (wajib ada versi sederhana).
- R3.4 Kerajinan, heritage, kopi, jamu → emblem atau badge dengan teks besar saja.
- R3.5 Jasa profesional → wordmark/combination dengan bentuk geometris stabil [67].
- R3.6 Ragu → combination mark.

---

## 4. Detail Kerajinan (Craft) yang Dipakai Profesional

### Grid dan konstruksi geometris
- Tentukan **unit dasar X**. Ketebalan stroke, apertur/counter, dan margin adalah kelipatan atau pecahan sederhana dari X. Batasi sudut diagonal ke satu sumbu (misalnya 45° atau 60°). Sudut campur-aduk (32°/45°/60°) disebut ciri amatir [22]. **[Agensi/blog; praktik umum tetapi angka spesifik tidak baku.]**
- Pakai sedikit titik anchor. Jalur yang bersih lebih baik untuk cetak, potong, dan bordir [18].
- Pertahankan **bobot garis konsisten** antara ikon dan huruf supaya terasa satu sistem [18][17].

### Rasio emas: mitos vs. fakta
- Matematika φ≈1,618 benar, tetapi **tidak ada bukti kuat bahwa orang lebih menyukainya**. Studi Berkeley menemukan preferensi persegi panjang 1,4–1,7 tanpa menonjolkan φ. Diagram "golden circle" pada logo Apple digambar belakangan. Rob Janoff menggambar apel dari apel asli, dan analisis David Cole menunjukkan rasio berubah 1,53–1,73 tergantung cara menggambar [21].
- Rekomendasi praktis [21]: pakai satu sistem rasio yang konsisten (1,5 / 1,618 / 2 boleh), dan koreksi optis lebih penting daripada geometri eksak. Jangan menjanjikan "logo golden ratio".

### Koreksi optis dan overshoot
- Bentuk bulat dan segitiga terlihat lebih kecil dari persegi pada tinggi yang sama, jadi harus **overshoot** sedikit [21][22].
- **Angka berbeda antar sumber:** Phiora menunjukkan lingkaran ±4% lebih besar untuk tampak setara dengan persegi [21]. X078 menyebut overshoot 1,5–3% dan stroke horizontal ditipiskan 6–10% [22]. **[Tidak baku; pakai rentang 1,5–4% dan putuskan secara visual.]**
- Elemen yang "tepat di tengah" matematis sering terlihat melenceng, jadi geser secara visual [18].
- Apertur negatif harus lebih lebar dari stroke agar tidak "menutup" di ≤24 px [22].

### Ruang negatif
- Contoh FedEx (panah di antara E dan x, Lindon Leader 1994) [23]. Ruang negatif harus dirancang, bukan kebetulan.
- Risiko **makna tak sengaja**: balik logo terbalik dan lihat dalam keadaan blur, lalu tanya 5 orang apa yang pertama kali terlihat [24].

### Kerning dan lettering kustom
- Kerning default dibuat untuk paragraf. Atur pasangan huruf seperti AV, To, W/Y/V/T/L secara visual [18][28]. Contoh "Corner Café" yang rapat bisa terbaca "Comer" [24].
- Satu detail khas pada huruf (potongan terminal, ligatur) lebih baik daripada lima [18][28].
- Ubah teks menjadi **outline** pada file final [18][17].

### Pengujian dan produksi
- **Uji 16 px favicon** (Rand; Geismar: "very clear, very simple, can be reduced to a small size") [2][1][18]. Pedoman minimum: ikon ≥ 24 px, favicon 16 px, lockup horizontal ≥ 120 px, cetak 15 mm / ikon 8 mm [26]. Angka-angka ini hanya titik awal, bukan standar [26].
- **Uji monokrom** (hitam-putih): wajib untuk stempel, bordir, dan etsa [24][18][29 (snippet)][17]. Logo yang butuh gradien atau foto untuk dikenali gagal [1].
- **Versi terbalik (reversed):** putih di atas gelap [26][27].
- **Clear space:** zona bebas dengan satuan dari logo itu sendiri (tinggi huruf kapital = X di keempat sisi) [26][27]. Phiora menyarankan setidaknya tinggi huruf kapital namanya [21].
- **Kontras:** minimal 3:1 untuk grafis (WCAG non-text contrast), dan 4,5:1 untuk teks logo [24][31].
- Uji di latar putih, hitam, dan foto ramai [24]. Draplin: uji di dasar berwarna dan mockup [13 (snippet)].

### Aturan encode
- R4.1 Setiap bentuk harus terbaca di 16 px dan 1 warna. Jika tidak, buang atau sederhanakan.
- R4.2 Satu ketebalan stroke dominan; jangan campur garis tipis dan tebal tanpa alasan.
- R4.3 Maksimal satu ide ruang negatif. Jangan sampai menciptakan bentuk tak diinginkan.
- R4.4 Anti-detail rapat: tidak ada garis halus di bawah ~2% dari tinggi logo **[inferensi dari 16 px test]**.
- R4.5 Hasil akhir wajib: versi 1 warna, versi putih-terbalik, ikon-saja, dan zona clear space yang terdokumentasi.

---

## 5. Tipografi dan Warna

### Tipografi
- Kategori dan kesan [28][18]:
  - *Serif:* tradisional, tepercaya.
  - *Sans:* modern, jelas.
  - *Script:* elegan atau personal, tetapi keterbacaan turun cepat di ukuran kecil.
  - *Display:* ekspresif, cepat usang.
  - Slab: kokoh (konstruksi, otomotif).
- **Maksimal dua typeface:** satu untuk nama dan satu untuk tagline. Dua typeface harus berkontras jelas (serif+sans); kalau terlalu mirip, pakai satu saja [28][24][17].
- Typeface default template dipakai banyak bisnis. Kustomisasi beberapa huruf supaya khas [24][28].
- Cek **lisensi font untuk logo**. Banyak font gratis tidak mengizinkannya [18].
- Tren "startup minimalism" (wordmark sans geometris monokrom) membuat semua merek terlihat sama. Ini kritik Eye on Design (AIGA) [34][33]. Pilih karakter khas dan bukan sekadar Avenir/Proxima [34].
- Teks dalam gambar AI: model yang "mempelajari huruf sebagai tekstur" menghasilkan "headline yang hampir terbaca" [43]. Ideogram dan Recraft dirancang lebih baik untuk teks [43][41], tetapi tetap sebaiknya **typeset di kode** (lihat Bagian B).

### Warna
- Studi pemasaran (Labrecque & Milne, *JAMS* 2011) **(snippet)**: warna logo meningkatkan persepsi kepribadian bila cocok dengan dimensinya (red–excitement, blue–competence, black–sophistication) [30].
- Peringatan: asosiasi warna dipengaruhi budaya dan konteks, dan banyak statistik populer "brand recognition naik 80%" berasal dari sumber lemah [18]. Klaim Canva "95% merek memakai ≤2 warna; signature color +80% pengenalan" **(snippet)** adalah statistik populer **[lemah]** [29].
- **Batasi palet:** 1–3 warna, 60-30-10 (dominan, pendukung, aksen), dan tentukan nilai tepat untuk layar dan cetak [18][17][67]. Logo dengan 4–5 warna terlihat ramai dan lebih mahal dicetak [67].
- Uji buta warna (±1 dari 12 pria) dan kontras [18][24]. Kuning di atas putih berkontras buruk [18].
- Ide palet: "hero color" + netral [29]. Untuk UMKM Indonesia, satu warna utama + satu pendukung + hitam/putih/abu [67].

### Aturan encode
- R5.1 Maksimal 2 typeface, kontras jelas; wordmark idealnya 1 typeface yang dimodifikasi (satu detail khas).
- R5.2 1–3 warna flat, tanpa gradien. Beri nilai HEX eksplisit dalam prompt dan output.
- R5.3 Pastikan kontras ≥ 3:1 untuk simbol dan ≥ 4,5:1 untuk teks.
- R5.4 Pilih warna untuk kepribadian merek (dari brief) dan pembeda dari kompetitor lokal, bukan klise kategori.

---

## 6. Kesalahan Amatir dan Tanda Logo "Template/AI"

### Daftar yang berulang di berbagai sumber
1. **Terlalu banyak detail dan efek** (garis halus, tekstur, gradien, drop shadow). Hancur menjadi "gray smudge" di 32 px. Uji "earn its place": hapus elemen satu per satu sampai logo tetap terbaca [24][25].
2. **Mengejar tren yang cepat usang** (gradien neon "AI-style", wordmark huruf kecil seragam) [24][35][33].
3. **Ingin mengatakan semuanya** (daun + mesin + matahari + tetes air) [24].
4. **Makna tak sengaja** di ruang negatif atau kerning [24].
5. **Terlalu banyak atau terlalu dekoratif font** [24]; kerning tidak rata [24].
6. **Kontras rendah** dan hanya bagus dalam warna penuh [24].
7. **Clip-art generik** (gigi untuk dokter gigi, rumah untuk properti) dan teknik usang (3D, gradien, skeuomorph) [25].
8. **Tanda khas AI** [31][32]:
   - simbol generik (swoosh, daun, globe abstrak);
   - detail berlebihan;
   - klise gradien/3D;
   - aljabar spasi/kerning yang "sedikit salah";
   - gaya ikon dan wordmark tidak serasi;
   - bukan vektor sungguhan;
   - artefak raster (halo, piksel liar);
   - satu file/satu versi;
   - tidak ada makna atau sistem.
9. **Mengapa AI generik** [32]: pustaka ikon bersama, kuesioner terbatas, kecenderungan "aman" hasil rata-rata data latih, dan brief terlalu singkat. Perbaikan: brief spesifik dan daftar "hindari" (misalnya "tanpa cangkir kopi, tanpa uap, tanpa globe" mendorong ke wilayah beda).
10. **Teks ilusi:** pada GAN logo (LLD), teks sering "realistis tetapi tak terbaca" [57]. Untuk model difusi modern masalahnya mengecil tetapi tidak hilang [43].
11. Kritik tren: logo startup dengan "gradient spheres, abstract circuit, infinity loops, swooshes" dibaca "template" oleh investor dan pembeli [33].

### Aturan encode
- R6.1 Larang gradien, bevel, 3D, tekstur, glow, dan shadow (kecuali brief meminta secara eksplisit).
- R6.2 Larang ikon klise per kategori. Buat daftar per kategori, misalnya kopi: cangkir+uap; bakery: gandum+toples; jasa: globe/swoosh; tech: sirkuit; kesehatan: salib/hati+denyut.
- R6.3 Wajibkan satu "ide pembeda" yang eksplisit dalam brief.
- R6.4 Cek **konsistensi gaya** ikon dan wordmark (stroke, sudut, radius).

---

## 7. Kriteria Evaluasi Profesional

### Temuan
- **Rand:** distinctiveness, visibility, useability, memorability, universality, durability, timelessness [2].
- **C&G&H:** appropriate, distinctive/memorable, simple/versatile; "choosing an effective logo is not about what one likes: it's about what works" [1][4].
- **Toptal S.M.A.R.T.:** Simple, Memorable, Ageless, Reliable, Thoughtful [14].
- **Uji praktis per prinsip (logoinspirations [18]):**
  - Simple: favicon 16 px.
  - Distinctive: tempatkan di antara 5 logo kompetitor.
  - Appropriate: tampilkan tanpa nama dan minta orang menebak kategori atau harga.
  - Legible: lihat 2 detik dan minta dieja.
  - Versatile: hitam solid, lalu putih terbalik.
  - Memorable: lihat 5 detik, tunggu sehari, lalu minta digambar ulang.
  - Timeless: tanya apakah logo akan terasa aneh 10 tahun lalu.
- **Uji 10 menit (Quecut [24]; Sinton [31]):** perkecil ke favicon, ubah ke hitam-putih, zoom 400% untuk cek tepi, tempatkan di web asli di samping 2 kompetitor, tanyakan "apa yang dikatakan logo ini tentang bisnis saya".
- **Presentasi:** "never love at first sight"; tunjukkan dalam konteks nyata [5].
- **Tren (LogoLounge):** laporan tren tahunan, misalnya 2025 [35]. Ini berguna untuk menghindari gaya yang sedang jenuh, bukan untuk meniru. Eye on Design mengingatkan bahwa minimalisme seragam telah jadi meme [34].
- **Metrik otomatis dalam riset:**
  - Visual Balance, ViO (preferensi pasangan), dan skor kualitas manusia untuk logo teks (GLDesigner, 17.000+ sampel) [58].
  - SVGauge untuk text-to-SVG selaras manusia [55].
  - SVGenius: 2.377 query, 18 metrik [54].
  - HPS/PSS dan path FID di Chat2SVG [52].
  - **Belum ada metrik "kualitas logo profesional" yang baku** (lihat Gaps).

### Aturan encode: rubrik 0–2 untuk LLM-judge (vision)
Skor: Sederhana, Distinktif, Appropriate, Terbaca (nama), Skalabel (16 px), Monokrom, Kontras, Keseimbangan optis, Konsistensi gaya, Bebas klise. Konsep dengan total < ambang (misalnya 80%) atau yang gagal pada uji kritis (16 px, monokrom, legibility) otomatis dibuang.

---

## 8. Spesifik AI: Model Gambar, Vektorisasi, SVG, dan Riset

### 8.1 Struktur prompt dan kata kunci
- **Prinsip:** "The core principle is subtraction: fewer effects, fewer colors, more negative space, explicit 'no' terms" [38]. Diffusion model default membuat logo terlalu detail (gradien, tekstur, bevel, shadow) [39][37].
- **Template Midjourney** [38]:
  `[Mark type] logo for [brand/use], [form cue(s)], flat one-color, centered on white, balanced negative space, production-ready --ar 1:1 --stylize 50–80 --seed # --no gradient --no shadow --no 3D --no photo --no background scene`
- **Contoh lain** [37]: "minimalist flat vector logo of a geometric fox head, designed by Paul Rand. Solid pure white background, simple 2-color palette … sharp clean edges … --no shading, gradients, 3d, realistic details, text, letters, background scenery". Catatan: kata "Paul Rand" diklaim memaksa arketipe minimalis **[klaim praktisi, tidak terverifikasi; uji A/B sebelum diandalkan]**. Rujukan gaya sebaiknya berupa prinsip (geometris, Swiss, modernist), bukan nama seniman yang masih hidup.
- **Flux/SDXL** [39][40]:
  - Prompt: "minimalist flat vector logo of …, simple geometric shapes, two flat colors, bold clean lines, negative space, centered, plain white background, high contrast".
  - Negative: "gradient, 3d, bevel, drop shadow, realistic, photographic, texture, cluttered, detailed, busy, text, watermark".
  - Flux lebih baik untuk huruf; SDXL cukup untuk mark murni. "Under-describe rather than over-describe." Batasi palet dalam kata ("two flat colors") [39].
  - Hasil adalah konsep, lalu bangun ulang secara bersih [39].
  - Untuk vektorisasi: minta "crisp hard edges" dan "solid colors", lalu trace dengan jumlah warna yang sama dengan yang diminta [40].
- **Recraft V3 SVG** [41][42]:
  - Mengeluarkan SVG langsung (style "Vector art").
  - Parameter `negative_prompt`, `controls.colors` (palet RGB), `background_color`, dan `text_layout` (teks + bounding box presisi).
  - Contoh resmi: "minimal logo for a coffee roastery: a single coffee bean inside a thin circle, flat colors".
  - Contoh "badge": palet dikunci, `negative_prompt: 'text, letters'`.
  - Ada preset gaya seperti "Geometric Logo", "Sharp Drawn Logo", dan "Playful Typographic" [42].
  - Harga per gambar sekitar $0,08 [41].
- **Ideogram (4.x)** [43]:
  - Kutip teks yang harus muncul dalam tanda kutip ganda, dan deskripsikan posisi, bobot, serta perlakuan per baris.
  - Gunakan `color_palette` (HEX) sebagai sinyal terarah.
  - Matikan *Magic Prompt* untuk layout presisi.
  - Cocok bila "words have to be right".
- **OpenAI image models** [44]: halaman dokumentasi yang saya fetch menyebut parameter `complexity` (low/medium/high) dan dukungan **keluaran SVG** pada seri GPT-Image terbaru. Menurut docs, kompleksitas tinggi bisa menambah latensi dan perubahan tak diinginkan. **[Verifikasi terhadap versi API Anda; nama model di halaman tersebut mungkin berubah.]**

### 8.2 Vektorisasi
- **vtracer** [45]:
  - Open source (MIT), mengonversi raster berwarna ke SVG.
  - Dibanding Potrace, ia menangani gambar berwarna.
  - Dibanding Illustrator Image Trace, outputnya lebih ringkas ("stacking strategy").
  - Opsi: `--preset bw|poster|photo`, `--palette '#hex,#hex'` (paksa palet tetap), `--hierarchical cutout` (tanpa celah antar bentuk), `--clustering bw --adaptive`.
  - Ada paket Python (PyPI), npm, dan Rust.
- **Potrace** [46]: trace bitmap hitam-putih menjadi kurva halus (SVG/PDF/EPS); `mkbitmap` untuk pra-proses.
- **Rekomendasi** **[inferensi]**:
  - Logo flat 1–3 warna → vtracer dengan `--palette` sesuai palet brief.
  - Mark 1 warna → potrace.
  - Setelah trace, jalankan *cleanup*: buang jalur kecil, gabung bentuk, kurangi node, lalu render ulang dan bandingkan dengan sumber (misalnya IoU atau SSIM).
  - Vektorisasi tidak memperbaiki gambar yang salah. Sumber yang bersih (datar, tepi tegas, latar putih) adalah kuncinya [37][40].

### 8.3 SVG langsung oleh LLM
- Praktik: berikan kanvas (`viewBox`), bentuk, palet, dan batasan; minta struktur yang dapat diprediksi (grup per elemen, stroke konsisten, `<title>`/`<desc>`), "return only SVG markup", dan larang script/gambar eksternal/font eksternal [60].
- **Validasi** [60]:
  - Parse dokumen dan pastikan hanya satu root `<svg>` dengan `viewBox`.
  - Hapus script dan atribut event.
  - Periksa tabrakan ID.
  - Periksa teks yang meluber.
  - **Render hasilnya untuk dilihat**, karena LLM tidak melihat render kecuali Anda memberinya.
- Kelemahan: bentuk organik/ilustratif, path panjang, filter/mask bertumpuk, dan teks multi-bahasa [60].
- Benchmark SVGenius (22 model): model proprietary lebih baik, semua model **turun saat kompleksitas naik**, dan reasoning lebih efektif daripada sekadar menambah skala [54]. Pelajaran: batasi kompleksitas, yaitu bentuk geometris, ≤ 10–15 elemen **[inferensi]**.
- Benchmark "pelican riding a bicycle" (Simon Willison) adalah uji informal kemampuan SVG LLM [61].
- **Loop umpan balik visual:** render → LLM melihat gambar → perbaiki. Chat2SVG memakai pola serupa: LLM membuat template SVG dari primitif geometris, lalu rectification visual 2 putaran, dan hasilnya terbaik pada image FID dan path regularity [52].
- **Teks dalam SVG:** jangan andalkan LLM menggambar huruf. Pakai `<text>` dengan font tertanam lalu dikonversi ke outline di server (misalnya fontTools/opentype), atau susun glyph vektor dari font berlisensi (pendekatan SVGDreamer: ikon dihasilkan dulu, lalu glyph FreeType ditambahkan di posisi tertentu [49]).

### 8.4 Riset akademik
| Paper | Inti | Relevansi |
|---|---|---|
| **LoGAN** (2018) [56] | AC-WGAN-GP bersyarat 12 warna; logo 32×32 buram | Hanya inspirasi; resolusi rendah |
| **LLD / Clustered GAN** (Sage dkk., 2017) [57] | 600k+ logo; label sintetis hasil clustering menstabilkan GAN; teks sering tak terbaca | Dataset dan pelajaran awal |
| **VectorFusion** [50] | Distilasi diffusion → SVG via Score Distillation + DiffVG | Tanpa dataset SVG besar; lambat |
| **IconShop** [51] | Transformer autoregresif teks→ikon vektor | GPT-4 hanya gabung bentuk dasar; SD+LIVE buruk |
| **SVGDreamer** [49] | SIVE (objek/latar terpisah) + VPSD; bisa ditambah teks vektor | Editabilitas |
| **StarVector** [47] | MLLM image/text→SVG, mempertahankan primitif | Cocok logo, ikon, diagram |
| **LLM4SVG** [48] | Token semantik SVG; 580k pasangan SVG-teks | LLM memahami SVG |
| **Chat2SVG** [52] | LLM buat template → optimasi difusi | Mirip pipeline hibrid |
| **OmniSVG** [53] | VLM + token perintah/koordinat SVG; dataset MMSVG-2M; bandingkan dengan VTracer | SOTA untuk SVG kompleks |
| **GLDesigner** [58] | VLM layout teks logo; metrik Visual Balance, ViO | Layout wordmark |
| **CreatiDesign** [59] | DiT multi-kondisi untuk desain grafis | Kontrol layout/teks |
| **SVGenius, SVGauge** [54][55] | Benchmark/metrik text-to-SVG | Evaluasi |

### 8.5 Metrik kualitas otomatis (praktis)
Tidak ada metrik "logo profesional" baku. Sinyal yang bisa dibuat sendiri **[inferensi, berdasarkan Bagian 4 dan 7]**:
- IoU/SSIM antara render 16 px dan 256 px, sebagai proksi keterbacaan kecil.
- Jumlah warna unik (≤3) dan jumlah node/path (rendah).
- Rasio kontras WCAG.
- Rasio stroke minimum terhadap tinggi.
- Embedding CLIP untuk kemiripan terhadap logo yang ada (pencegah plagiat).
- Skor LLM-judge berbasis rubrik Bagian 7.
- Konsistensi OCR: render hasil, OCR, lalu cocokkan dengan nama merek.

### 8.6 Aspek hukum AI
Pedoman US Copyright Office: karya yang dihasilkan murni oleh AI tanpa kepengarangan manusia yang berarti tidak bisa dilindungi hak cipta [31]. Untuk Indonesia, status tidak saya temukan, jadi sarankan pengguna mendaftarkan logo sebagai **merek** (bukan hanya mengandalkan hak cipta) dan menyimpan jejak keputusan manusia **[perlu verifikasi hukum]**.

---

## 9. Konteks Indonesia

### UMKM dan branding
- Panduan UMKM (Kompas, Creativism) selaras dengan literatur global [66][67]:
  - logo simpel dan mudah diingat; hindari kompleksitas;
  - font tidak "norak" dan minimalis;
  - 1 warna utama + 1 pendukung, maksimal 2–3 warna;
  - kontras optimal, uji favicon 16×16 (zoom 30%);
  - **wajib versi monokrom/grayscale** untuk stempel, bordir, etsa;
  - jangan menjejalkan tagline, alamat, atau nomor telepon dalam logo; Arial/Times/Calibri bukan pilihan logo.
- Konsistensi pemakaian di semua touchpoint (kemasan, Instagram, struk) lebih penting daripada logo "sempurna" [67].
- Tren yang disebut cocok untuk UMKM [67]: wordmark termodifikasi, palet earth tone, monogram modular, elemen hand-drawn untuk kriya/F&B.
- Desain harus mengantisipasi media nyata UMKM: stiker kemasan, stempel, bordir seragam, papan nama, avatar WhatsApp/Instagram bulat, dan label produk [18].

### Motif budaya (batik dan lainnya)
GATICORP [68][69], praktisi desain Indonesia:
- Pertanyaan yang benar bukan "motif apa yang bisa dipakai?" melainkan "prinsip desain apa yang membentuk tradisi ini?".
- Pisahkan empat lapisan: **teknik, motif, makna, aplikasi**. Batik wax-resist berbeda dari kain printing bermotif batik.
- Terjemahkan **tata visual (visual grammar)**: ritme pengulangan, kerapatan, ruang negatif, hierarki, skala, dan hubungan warna. Jangan hanya menempel motif.
- Hindari klise "pola batik + palet cokelat-emas + tipografi 'etnik'" (terlihat seperti toko suvenir). Tipografi bersih dan kontemporer justru memberi kontras kuat.
- Jangan memalsukan ketidaksempurnaan "handmade" dengan filter.
- Pemakaian langsung motif tradisional yang dikenali memerlukan *due diligence* lebih (konsultasi, atribusi). WIPO menyarankan dialog dan persetujuan sebagai acuan etis, bukan hukum universal [68].
- DJKI membedakan karya individu baru dari **Ekspresi Budaya Tradisional (EBT)** komunal; UNESCO bukan monopoli komersial atas setiap motif [68][69].
- Catat mana elemen yang sumber warisan, adaptasi, atau ciptaan baru [68].

### DJKI dan daya pembeda merek
- **UU 20/2016 Pasal 20** (merek tidak dapat didaftar bila) [62]:
  - bertentangan dengan ideologi negara, peraturan, moralitas, agama, atau ketertiban umum;
  - sama dengan, berkaitan dengan, atau hanya menyebut barang/jasa yang dimohonkan;
  - menyesatkan masyarakat tentang asal/kualitas/jenis/ukuran/tujuan;
  - memuat keterangan yang tidak sesuai dengan kualitas atau khasiat;
  - **e. tidak memiliki daya pembeda**; dan/atau
  - **f. nama umum dan/atau lambang milik umum**.
- **Pasal 21** [63]:
  - ditolak bila punya persamaan pada pokoknya/keseluruhannya dengan merek terdaftar atau yang dimohonkan lebih dulu pihak lain (barang/jasa sejenis), merek terkenal, atau Indikasi Geografis terdaftar;
  - ditolak bila meniru nama orang terkenal, foto, atau badan hukum milik orang lain tanpa persetujuan;
  - ditolak bila meniru bendera, lambang, atau emblem negara/lembaga, atau tanda/stempel resmi;
  - ditolak bila diajukan dengan iktikad tidak baik.
- Praktik: pemeriksaan formalitas dan substantif, pengumuman 2 bulan, lalu sertifikat [64]. Usaha mikro/kecil punya jalur dokumen khusus (NIB UMK dan lainnya) [64]. Etiket atau label merek menjadi dasar pemeriksaan bentuk [64]. Persyaratan: "daya pembeda" dan tidak hanya kata umum/deskriptif [65].
- Implikasi desain untuk AI:
  - Hindari ikon deskriptif murni (gambar gigi untuk jasa gigi, gambar kopi untuk "Kopi X") sebagai satu-satunya pembeda.
  - Hindari meniru Garuda/Pancasila, bendera, dan lambang daerah atau instansi.
  - Hindari kemiripan dengan merek terkenal (swoosh, huruf M lengkung).
  - Rekomendasikan **pencarian merek DJKI** (pangkalan data merek) sebelum finalisasi dan konsultasi konsultan KI. **Ini bukan nasihat hukum.**
  - Pasal 20(e)/(f) sejalan dengan prinsip "distinctive" Rand dan Haviv [2][1].

### Aturan encode
- R9.1 Nama merek atau ikon yang hanya deskriptif → beri peringatan "risiko daya pembeda" dan dorong elemen khas.
- R9.2 Blacklist bentuk: Garuda, bendera Merah Putih, lambang negara/daerah/instansi, nama tokoh terkenal.
- R9.3 Motif lokal hanya sebagai **abstraksi prinsip** (ritme, kerapatan, garis), bukan salinan motif spesifik, kecuali pengguna menyatakan hak atau konteksnya. Tanyakan asal-usul budaya.
- R9.4 Selalu keluarkan catatan: "cek DJKI sebelum mendaftar; logo AI belum tentu dilindungi hak cipta."
- R9.5 Dukung Bahasa Indonesia: nama merek berdiakritik atau kata lokal harus dirender benar. Verifikasi dengan OCR.

---

## A. Checklist Logo Profesional (28 aturan)

**Konsep dan strategi**
1. Ada brief tertulis: bisnis, audiens, pembeda, 3 kata "harus terasa", 3 kata "tidak boleh terasa", dan posisi harga [18].
2. Satu ide utama yang bisa dijelaskan dalam satu kalimat [1].
3. Tipe logo dipilih dari nama dan konteks (default: combination mark) [19][18].
4. Tidak literal-klise untuk kategorinya (tidak ada cangkir+uap, globe, swoosh, bohlam, tameng generik) [31][32].
5. Dibedakan dari 10–15 logo kompetitor; satu konvensi dipertahankan, satu dipatahkan [18].
6. Logo tidak mencoba menjelaskan semua layanan [24][2].

**Bentuk dan craft**
7. Silhouette jelas dan terbaca di 16 px [2][18].
8. Bekerja dalam satu warna solid (hitam) [2][1].
9. Bekerja sebagai versi putih-terbalik di atas gelap [26].
10. Tidak ada gradien/bevel/shadow/tekstur/3D sebagai syarat keterbacaan [24][25].
11. Maksimal 3 warna, satu dominan; HEX didefinisikan [18][67].
12. Stroke konsisten antara ikon dan huruf [18].
13. Grid/unit dasar dan sudut yang konsisten (1 sumbu sudut) [22].
14. Koreksi optis: bentuk bulat overshoot sekitar 1,5–4%, dan penempatan diatur secara visual [21][22].
15. Apertur/counter lebih lebar dari stroke supaya tidak menutup saat kecil [22].
16. Ruang negatif disengaja, tanpa makna ganda tak diinginkan (uji terbalik dan blur) [24].
17. Rasio emas tidak dipromosikan sebagai jaminan; cukup satu sistem rasio konsisten [21].

**Tipografi**
18. Maksimal 2 typeface, kontras jelas [28][24].
19. Kerning pasangan huruf disetel manual, dan nama terbaca benar saat kecil [24][28].
20. Satu detail kustom khas pada wordmark [18][28].
21. Teks dikonversi ke outline; lisensi font mengizinkan logo [18].
22. Teks logo hanya berisi nama (dan tagline pendek jika perlu), tanpa alamat atau telepon [67].

**Sistem dan teknis**
23. Output vektor asli (SVG) dengan sedikit node [18][31].
24. Paket varian: primary, horizontal, stacked, ikon-saja, 1 warna, reversed [26][18].
25. Clear space dan ukuran minimum terdokumentasi [26][27].
26. Kontras ≥ 3:1 (simbol) / 4,5:1 (teks) pada latar yang diizinkan [24][31].
27. Mockup dalam konteks nyata (kartu, kemasan, avatar bulat, papan nama) [5][4][13].

**Hukum dan budaya (Indonesia)**
28. Memiliki daya pembeda, tidak meniru lambang negara atau merek terkenal, motif budaya diabstraksi dengan hormat, dan ada pengingat cek DJKI [62][63][68].

---

## B. Template Prompt

### B.1 Template untuk model gambar (Midjourney, Flux, SDXL, GPT-image, Ideogram, Recraft)

```
[STRATEGI — dari LLM, JANGAN dikirim mentah ke model gambar; ringkas jadi frasa visual]

PROMPT POSITIF (ikon-saja, tanpa teks):
"{tipe_mark} logo mark for {kategori_usaha} '{nama_merek}' (ikon saja, tanpa huruf),
 satu ide: {ide_pembeda_satu_kalimat}, terinspirasi {metafora/objek_khas non-klise},
 {gaya: flat vector, geometris, modernist, bentuk sederhana, tepi tegas, garis tebal konsisten},
 {kepribadian: 3 kata dari brief},
 {jumlah_warna} warna flat saja: {HEX_1}, {HEX_2}, {HEX_3 opsional},
 ruang negatif seimbang, siluet kuat, bisa dikenali di 16 px,
 diletakkan di tengah, latar putih polos, margin lega, tampak depan 2D"

PROMPT NEGATIF / --no:
"gradient, 3d, bevel, emboss, drop shadow, glow, texture, noise, realistic, photographic,
 shading, highlights, outline berlapis, tiny details, busy, cluttered, text, letters, watermark,
 mockup, background scene, swoosh, globe, lightbulb, generic leaf, clipart, stock icon"

PARAMETER (Midjourney): --ar 1:1 --stylize 50–80 --style raw --seed {n} --no {…}
PARAMETER (Recraft V3 SVG): style="Vector art", controls.colors=[{rgb:…}], background_color=putih,
                             negative_prompt="text, letters, gradient, 3d, shadow"
PARAMETER (Ideogram/Flux, bila butuh teks): kutip persis "{NAMA}", beri posisi/bobot/perlakuan
                             ("bold geometric sans uppercase, di bawah ikon"), color_palette=[HEX…],
                             Magic Prompt OFF (Ideogram)
```
Variasi yang dianjurkan **[inferensi]**: generate 12–20 gambar dengan seed dan ide berbeda, lalu seleksi dengan rubrik Bagian 7.

### B.2 Template untuk SVG yang ditulis LLM

```
Peran: desainer identitas visual senior. Tulis satu file SVG logo mark (ikon saja).
Brief: {nama, kategori, 3 kata kepribadian, ide_pembeda, tipe_mark}
Kendala teknis:
- <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"> dengan <title> dan <desc>.
- Bangun dari primitif geometris: <circle>, <rect rx>, <path> sederhana, maks 12 elemen.
- Satu ketebalan stroke dominan ({n}px) atau bentuk solid; stroke-linecap/linejoin konsisten.
- Grid dasar 8 unit; sudut hanya kelipatan 45° (atau 60°); tengah dan margin simetris/seimbang.
- Palet: maksimal {1–3} warna flat HEX: {…}. Tanpa gradient, filter, opacity, mask, clipPath, shadow, blur.
- Tidak ada <text>, <image>, <script>, font eksternal, atau atribut on*.
- Koreksi optis: bentuk bulat dibuat ±2–3% lebih besar dari bentuk persegi sejajar.
- Terbaca di 16 px dan dalam satu warna; apertur/celah lebih lebar dari stroke.
- Jangan memakai ikon klise: {daftar_blacklist_kategori}.
Keluaran: HANYA markup SVG yang valid, tanpa penjelasan.

[Loop perbaikan]
1) Render SVG → PNG (256 px dan 16 px, hitam-putih).
2) LLM-judge (vision) menilai dengan rubrik (Bagian 7) dan menyebut 3 perbaikan konkret.
3) Minta revisi SVG lengkap (maks 2 putaran) → validasi (parse, whitelist tag/atribut, batas ukuran).
4) Wordmark: set nama dengan font berlisensi di sisi server, kerning manual, ubah ke outline,
   lalu susun lockup horizontal, stacked, dan ikon-saja; ekspor versi 1 warna dan reversed.
```

### B.3 Skema strategi LLM (ringkas)
```
{ "bisnis": "...", "audiens": "...", "pembeda": "...",
  "kepribadian": ["...","...","..."], "hindari": ["murahan","...","..."],
  "posisi_harga": "...", "tipe_logo": "...", "alasan_tipe": "...",
  "ide_konsep": ["3-5 ide berbeda, masing-masing 1 kalimat + metafora non-klise"],
  "palet": {"utama":"#...","pendukung":"#...","netral":"#..."},
  "tipografi": {"gaya":"...","catatan_kustom":"satu detail khas"},
  "klise_dilarang": ["..."], "catatan_budaya": "abstraksi prinsip; bukan salin motif",
  "risiko_merek": "deskriptif? mirip merek terkenal? lambang negara?" }
```

### B.4 Saran arsitektur pipeline (ringkasan **[inferensi]** dari sumber di atas)
1. LLM menulis brief dan konsep. 2. Pilih tipe logo. 3. Generate ikon tanpa teks (Recraft SVG atau Flux/MJ). 4. Vektorisasi (vtracer `--palette`; potrace untuk 1 warna) lalu cleanup. 5. Set wordmark dengan font sungguhan. 6. Uji otomatis: 16 px, monokrom, kontras, kemiripan, OCR nama, dan jumlah warna/node. 7. LLM-judge dengan rubrik. 8. Pilih 3–5 konsep, buat paket varian dan mockup, lalu beri peringatan DJKI.

---

## C. Anti-Pola dan Kata Negative Prompt

**Visual (negative prompt):**
`gradient, gradient mesh, 3d, 3d render, bevel, emboss, drop shadow, inner shadow, glow, neon glow, glossy, metallic, chrome, texture, noise, grain, halftone (kecuali diminta), watercolor, photorealistic, photograph, shading, highlights, reflection, realistic details, tiny details, intricate, busy, cluttered, multiple outlines, thin hairlines, text, letters, gibberish text, watermark, signature, mockup, background scene, scenery, isometric, stock icon, clipart, swoosh, globe, lightbulb, gear, generic leaf, infinity loop, circuit pattern, abstract orb, handshake, rocket, house-with-roof (properti), tooth (dokter gigi), steaming cup (kopi), more than 3 colors, rainbow, low contrast, blurry, lowres, jpeg artifacts, cropped, off-center`

**Anti-pola proses/strategi:**
- Brief terlalu singkat ("kopi, modern, hijau") menghasilkan output rata-rata [32].
- Mengikuti tren yang sedang jenuh (gradien neon, wordmark sans geometris seragam) [24][34][35][33].
- Satu logo tanpa sistem atau varian [31].
- Ikon dan wordmark dari "dua gaya" berbeda [31].
- Mengandalkan teks yang dirender model gambar [43][37].
- Mengabaikan hukum merek dan EBT [62][63][68].
- Rujukan nama desainer atau merek spesifik dalam prompt, yang berisiko meniru. Gunakan istilah gaya.

---

## D. Daftar Referensi Lengkap

**Prinsip dan buku/esai klasik**
1. What Makes a Good Logo? The Principles Designers Actually Use (Logo Heritage): https://logoheritage.com/what-makes-a-good-logo/
2. Paul Rand, "Logos, Flags, and Escutcheons" (AIGA, 1991): https://www.paulrand.design/writing/articles/1991-logos-flags-and-escutcheons.html
3. *Identify* (Chermayeff, Geismar, Haviv), Google Books: https://books.google.com/books/about/Identify.html?id=kfq2DwAAQBAJ
4. Gareth B. Davies, review kelas Sagi Haviv "Designing Brand Symbols": https://garethbdavies.com/course-insights/designing-brand-symbols-the-principles-and-process-of-making-logos-that-last/
5. 99% Invisible, "Making a Mark: Visual Identity with Tom Geismar" (transkrip; hanya snippet, fetch timeout): https://99percentinvisible.org/episode/making-mark-visual-identity-tom-geismar/transcript/
6. It's Nice That, Michael Bierut (kutipan *How To*): https://www.itsnicethat.com/features/michael-bierut-logo-design
7. LogoMaker, Michael Bierut on Logo Design: https://www.logomaker.com/blog/michael-bierut-on-logo-design/
8. David Airey, *Logo Design Love*: https://www.logodesignlove.com/book
9. Sampel buku Logo Design Love (PDF; hanya snippet, PDF biner): https://www.davidairey.com/samples/logo_design_love_free.pdf
10. Alina Wheeler, *Designing Brand Identity* (Google Books): https://books.google.com/books/about/Designing_Brand_Identity.html?id=j2DtwAEACAAJ
11. Logo Design Love, A process for designing successful identities: https://www.logodesignlove.com/brand-identity-process
12. Draplin, Logo Design with Draplin (Skillshare): https://www.skillshare.com/en/classes/logo-design-with-draplin-secrets-of-shape-type-and-color/1389209398
13. Creative Market, tips dari Aaron Draplin (snippet; 403): https://creativemarket.com/blog/aaron-draplin-design-tips

**Proses**
14. Toptal, From Concept to Reality: A Guide to Logo Development: https://www.toptal.com/designers/logo/guide-to-logo-development
15. Wolff Creative, Logo Design Process (snippet; 403): https://www.wolffcreative.com/blog/professional-logo-design-process
16. 99designs, Logo design process: how professionals do it (snippet; 403): https://99designs.com/blog/tips/logo-design-process-how-professionals-do-it/
17. Creative Market, How to Design a Logo: 50 Tutorials and Pro Tips (snippet): https://creativemarket.com/blog/logo-design-tutorials-and-tips
18. LogoInspirations, How to Design a Logo: 10 Steps: https://logoinspirations.ai/logo-guides/how-to-design-a-logo/

**Tipe logo**
19. Logosystem, Types of logos: https://logosystem.co/types-of-logos
20. Jakaria Design, 7 Types of Logos: https://www.jakaria.design/journal/types-of-logos

**Craft**
21. Phiora, Golden Ratio in Logo Design: https://phiorastudio.com/guides/golden-ratio-logo-design/
22. X078, Monogram & Emblem Design: Geometric Grids vs Optical Weight: https://x078.com/en/articles/monogram-and-emblem-design-geometric-construction-grids-2026/
23. Piktochart, Minimalist Logo Design (FedEx, snippet): https://piktochart.com/blog/designing-minimalist-logos/
24. Quecut, 15 Common Logo Design Mistakes: https://quecut.com/blog/logo-design-mistakes/
25. Vistaprint, Bad Logo Design (snippet): https://www.vistaprint.com/hub/bad-logo-design
26. Baseline Guides, Logo Guidelines: https://baseline.is/guides/logo-guidelines
27. Charles Creative, Logo Usage Guidelines (snippet): https://charles-creative.com/2026/10/29/logo-usage-guidelines/

**Tipografi dan warna**
28. Smashing Magazine, Mastering Typography in Logo Design: https://www.smashingmagazine.com/2024/08/mastering-typography-in-logo-design/
29. Canva, Logo design principles (snippet; 403): https://www.canva.com/learn/logo-design-principles/
30. Labrecque & Milne, "Exciting red and competent blue", *JAMS* 2011 (snippet; 406): https://link.springer.com/article/10.1007/s11747-010-0245-y

**Anti-pola dan evaluasi**
31. Sinton Agency, How to Spot an AI Designed Logo: https://www.sinton.agency/blog/how-to-spot-an-ai-designed-logo
32. Lumance, Why AI Logos Look Generic: https://lumance.ai/blog/why-ai-logos-look-generic-and-how-to-make-yours-more-original
33. Metabrand, Startup Logo Design (snippet): https://www.metabrand.digital/learn/startup-logo-design-guide
34. AIGA Eye on Design, Graphic Designers Have Always Loved Minimalism: https://eyeondesign.aiga.org/graphic-designers-have-always-loved-minimalism-but-at-what-cost/
35. LogoLounge, 2025 Logo Trend Report (snippet): https://www.logolounge.com/trend/2025-logo-trend-report
36. DARE, Citi Logo by Paula Scher (Pentagram) dan Sequence (snippet): https://www.dare.co.uk/observations/citi-logo-designed-by-paula-scher/ ; https://www.insequence.so/case-studies/paula-scher

**AI praktis**
37. SlashGit, Midjourney V6 for Minimalist Logo Design: https://www.slashgit.com/docs/midjourney-logo-design
38. PromptsRef, Best Midjourney Prompts for Logo Design (snippet): https://promptsref.com/guide/the-best-midjourney-prompts-for-logo-design-definition-steps-and-copy-ready-templates-1759576405945
39. Prompt Builder Labs, Logo & Icon prompts: https://ai.promptbuilderlabs.com/guides/logo-and-icon-design
40. Stellar Prompt Academy, Flat Vector Logos in Flux (snippet): https://stellarartprompts.com/academy/flux-vector-logo-design
41. Cloudflare AI docs, Recraft V3 SVG: https://developers.cloudflare.com/ai/models/recraft-ai/recraft-v3-svg/
42. Hakky Handbook, What is Recraft? (snippet): https://book.st-hakky.com/en/data-science/recraft-v3-usage-svg-lottie-logo-creation
43. Runware, Ideogram 4.6 Text and design: https://runware.ai/docs/models/ideogram-4-6/guides/text-and-design (dan 4.0: https://runware.ai/docs/models/ideogram-4-0/guides/text-and-design)
44. OpenAI, Image generation guide: https://developers.openai.com/api/docs/guides/image-generation
45. visioncortex/vtracer: https://github.com/visioncortex/vtracer
46. Potrace: https://potrace.sourceforge.net/
60. SVGDO, Claude AI + SVG: A Reviewable Workflow: https://svgdo.com/resources/claude-svg-design-guide/
61. simonw/pelican-bicycle: https://github.com/simonw/pelican-bicycle

**Paper akademik**
47. StarVector: https://arxiv.org/abs/2312.11556
48. LLM4SVG: https://arxiv.org/abs/2412.11102
49. SVGDreamer: https://arxiv.org/abs/2312.16476
50. VectorFusion: https://arxiv.org/abs/2211.11319
51. IconShop: https://arxiv.org/abs/2304.14400
52. Chat2SVG: https://arxiv.org/abs/2411.16602
53. OmniSVG: https://arxiv.org/abs/2504.06263
54. SVGenius: https://arxiv.org/abs/2506.03139
55. SVGauge: https://arxiv.org/abs/2509.07127
56. LoGAN: https://arxiv.org/abs/1810.10395
57. Logo Synthesis and Manipulation with Clustered GANs (LLD): https://arxiv.org/abs/1712.04407 ; dataset https://data.vision.ee.ethz.ch/sagea/lld/
58. GLDesigner: https://arxiv.org/abs/2411.11435
59. CreatiDesign: https://arxiv.org/abs/2505.19114

**Indonesia**
62. UU 20/2016 Pasal 20: https://pasal.id/peraturan/uu/uu-no-20-tahun-2016/pasal-20
63. UU 20/2016 Pasal 21: https://pasal.id/peraturan/uu/uu-no-20-tahun-2016/pasal-21
64. SIP Law Firm, Pendaftaran Merek: https://siplawfirm.id/id/publikasi/pendaftaran-merek-syarat-prosedur-alasan-penolakan-banding
65. Panrita Legal, Syarat Daftar Merek (snippet): https://panritalegal.com/panduan/daftar-merek/syarat-daftar-merek/
66. Kompas UMKM, 5 Panduan Membuat Logo Usaha untuk UMKM (snippet): https://umkm.kompas.com/read/2024/02/22/100500383/5-panduan-membuat-logo-usaha-untuk-umkm
67. Creativism, Logo Usaha Keren: Panduan UMKM 2026 (snippet): https://creativism.id/logo-usaha-keren/
68. GATICORP, When Heritage Becomes a Design System: https://gaticorp.com/insights/heritage-cultural-design-system-indonesia
69. GATICORP, Batik, Provenance and Brand Responsibility in Indonesia (snippet): https://gaticorp.com/insights/batik-provenance-artisans-brand-indonesia

---

## Gaps dan Ketidakpastian

- **Sumber primer terbatas:**
  - Aaron Draplin: hanya deskripsi kelas dan cuplikan blog. Tidak ada kutipan primer yang terverifikasi.
  - Alina Wheeler: hanya deskripsi buku dan ringkasan proses di Logo Design Love.
  - Bierut: hanya ekstrak *How To* dan satu artikel pendamping, tanpa talk video.
  - Logo Design Love: hanya halaman buku dan sampel PDF (snippet).
- **Halaman gagal di-fetch penuh:** Wolff, 99designs, Canva, Creative Market, Springer, dan transkrip 99pi. Hanya snippet pencarian.
- **Angka overshoot dan penipisan stroke** (1,5–4%, 6–10%) berasal dari blog agensi dan tidak baku. Perlakukan sebagai heuristik awal.
- **Klaim "nama desainer di prompt":** praktisi melaporkan efeknya, tetapi tidak ada studi terkontrol.
- **Halaman OpenAI** memuat nama model dan fitur (complexity, SVG output) yang mungkin berubah. Verifikasi di API Anda.
- **Tidak ditemukan:** metrik otomatis terstandar untuk kualitas logo profesional; peraturan Indonesia spesifik tentang hak cipta karya AI; sumber DJKI resmi (djki.go.id) untuk panduan etiket. Saya memakai UU via pasal.id dan blog hukum. **Saran lanjutan:** baca langsung UU 20/2016 di JDIH/DJKI, panduan etiket merek DJKI, dan kebijakan terbaru tentang EBT; uji A/B prompt secara internal; bangun set uji 50 brief UMKM untuk mengukur rubrik Bagian 7.
- Banyak blog bertanggal 2026 (waktu crawl saat ini adalah Desember 2026). Konten tren cepat usang.

---

## E. Analisis Kesenjangan terhadap AI Brand Studio (per 10 Desember 2026)

Bagian ini memetakan temuan literatur ke kode aplikasi.

### Yang sudah sesuai literatur
| Praktik profesional | Lokasi di kode |
|---|---|
| Satu gagasan simbol, ruang negatif, konstruksi geometris, maks. 3 warna, tanpa gradien/3D/clip-art | `app/agents/logo_free.py` (SYSTEM), `app/agents/strategist.py` (`image_prompt`) |
| Menghindari objek klise bidang usaha | `app/agents/logo_plan.py` (`objek_klise`) |
| 4 konsep yang dipaksa berbeda (objek, susunan, lencana, warna) | `app/agents/logo_plan.py` |
| Teks diketik dengan font sungguhan (jalur vektor) | `app/render/fonts.py`, `app/agents/logo_free.py` |
| Uji ejaan, keterbacaan kecil, kontras 3:1, warna dihindari, varian | `app/agents/logo_checks.py` |
| Art Director (model visual) meninjau dan memperbaiki sekali | `app/agents/logo_review.py` |
| Vektorisasi raster dengan vtracer, favicon, versi terbalik | `app/modules/export.py` |
| Area aman dan ukuran minimum di panduan | `app/modules/guideline.py` |

### Kesenjangan dan usulan perbaikan (urut dampak)
1. **Jalur raster meminta model gambar menulis nama** (`image_prompt`: "the text ... spelled exactly"). Literatur [37][39][43] menyarankan ikon **tanpa teks**, lalu nama diketik dengan font sungguhan di kode. Ini menghilangkan salah eja dan kerning buruk.
2. **Rubrik Art Director masih sempit** (4 kriteria). Tambahkan kriteria dari Bagian 7: sederhana, distinktif, bebas klise, konsistensi gaya ikon-huruf, keseimbangan optis, uji 1 warna, kemiripan dengan lambang negara/merek terkenal.
3. **Uji ukuran kecil memakai lebar 48 px untuk logo penuh.** Literatur memakai **16 px untuk ikon** [2][18]. Tambahkan uji ikon-saja pada 16-24 px.
4. **Varian hitam-putih hanya dicek keberadaan filenya**, belum keterbacaannya. Tambahkan uji siluet 1 warna (mis. bandingkan render 1 warna vs warna penuh).
5. **Kontras teks** masih memakai ambang 3:1; literatur menyarankan **4,5:1 untuk teks** [24][31].
6. **Brief belum memuat "3 kata tidak boleh terasa", ide pembeda eksplisit, dan kompetitor** (data kompetitor dibuang di `orchestrator.py`). Brief yang spesifik adalah obat utama logo generik [18][32].
7. **Belum ada fase eksplorasi banyak-lalu-seleksi.** Profesional membuat 20-30 sketsa hitam-putih lalu memilih 3-5 [15][18]. Alternatif hemat biaya: buat 8-12 simbol hitam-putih, saring otomatis, lalu warnai 4 terbaik.
8. **Belum ada pemeriksaan risiko merek** (lambang negara, Garuda, kemiripan merek terkenal) pada level bentuk logo, sesuai UU 20/2016 Pasal 20-21 [62][63].
9. **Nama desainer dalam prompt** ("senior brand designer at a top identity studio") aman, tetapi jangan menambahkan nama desainer hidup; pakai istilah gaya [B.1, C].
