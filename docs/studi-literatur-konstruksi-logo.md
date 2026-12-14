# Studi Literatur: Perbaikan Pipeline Logo UMKM (Konstruksi Boolean, Lockup, Eksplorasi, Riset SVG-LLM, Kerajinan Wordmark)

**Konvensi tanda**
- **[LEMAH]**: klaim dari satu sumber sekunder atau blog komersial, atau hanya terlihat lewat snippet pencarian.
- **[INFERENSI]**: kesimpulan saya sendiri, belum ada sumber langsung.
- Setiap URL di daftar referensi saya buka atau temukan lewat pencarian. Kolom "status" di daftar referensi menunjukkan mana yang dibuka penuh dan mana yang hanya snippet.

---

## Ringkasan Eksekutif

1. **Boolean dan grid.** Praktik profesional adalah merakit simbol dari bentuk dasar lewat Unite, Minus Front, dan Intersect, lalu mengubah semua stroke menjadi outline (*Outline Stroke*) sebelum dikirim [1][2]. Grid ikon Material memberi angka konkret: kanvas 24, live area 20, keyline lingkaran Ø20, persegi 18, persegi panjang 16×20, stroke 2 [4].
2. **Lingkaran dan persegi tidak setara di ukuran nominal yang sama.** Dua koreksi berbeda perlu dipisahkan. Pertama, *overshoot* huruf bulat 1–3% (Karow: O 3%, A 5%) [12]. Kedua, keyline Material menjadikan lingkaran 11% lebih besar daripada persegi agar luasnya hampir sama [4]. Pemisahan ini [INFERENSI].
3. **Harmoni simbol–wordmark: yang terverifikasi hanya prinsipnya.** Apple secara eksplisit mencocokkan bobot simbol dengan bobot huruf [13], dan ukuran clear space pada guideline nyata diturunkan dari elemen simbol itu sendiri. Spotify memakai ½ tinggi ikon [18], Slack memakai satu "pill" oktotorp [19], Mastercard memakai ¼ lebar lingkaran [20][21]. Rasio tinggi-simbol-terhadap-cap-height yang konkret hanya ada di blog sekunder [LEMAH] [16][17], jadi harus dikalibrasi sendiri.
4. **Proses eksplorasi.** Tom Geismar (C&G&H) mengatakan mereka mulai hitam-putih dan memikirkan tanda sebagai siluet. Mereka tidak pernah menampilkan opsi yang tidak mereka yakini, dan menganggap terlalu banyak opsi sebagai kesalahan [28]. Sagi Haviv menyebut "ribuan sketsa" [30] (satu sumber, [LEMAH]). Angka "30–50 thumbnail" hanya dari blog [LEMAH] [33][34].
5. **Riset SVG-LLM.** Bukti yang paling konsisten:
   - Batasi LLM pada primitif sederhana dan beri struktur semantik [43][45].
   - Dekomposisi dan perencanaan sebelum menulis kode membantu: ablasi "tanpa template" di Chat2SVG menaikkan FID 33,3→47,2 [43], dan Reason-SVG menunjukkan rasional desain eksplisit menaikkan skor [49].
   - Umpan balik render membantu model yang kuat [43][51]. Namun pada VLM kecil, iterasi tanpa pagar bisa tidak membantu atau malah memburuk [57].
6. **Seleksi.** Hakim VLM paling selaras dengan manusia pada perbandingan berpasangan, dan buruk pada skor absolut dan peringkat batch [54][53]. Bias posisi nyata, jadi tukar urutan dan agregasikan [55][56]. Tidak ada makalah yang saya temukan tentang best-of-N dengan hakim VLM khusus untuk logo [INFERENSI: ini celah riset].
7. **Wordmark.** Huruf kapital butuh tracking +5–12% (0,05–0,12 em), huruf kecil umumnya 0 [35]. Kerning selalu aktif [36]. Kapital cocok untuk logo dan wordmark pendek, tetapi kata panjang makin sulit dibaca [38]. Satu detail kustom cukup, contohnya "O" merah Mobil [29].

---

## 1. Konstruksi Profesional dengan Operasi Boolean

### Temuan utama
- **Alur standar Illustrator.** Gambar bentuk sederhana yang tumpang tindih, lalu gabungkan dengan Pathfinder: Shape Modes (Unite, Minus Front, Intersect, Exclude) dan Pathfinders (Divide, Trim, Merge, Crop, Outline, Minus Back). Setelah selesai, jalankan *Expand* dan *Object > Path > Outline Stroke* [1][2][3]. [3] menyebut Outline Stroke wajib sebelum file dikirim ke pembuat papan nama atau laser cutter [LEMAH].
- **Outline Stroke menghasilkan compound path terisi**, sehingga bentuknya bisa diedit lebih lanjut [1].
- **Grid ikon Material** (sumber primer Google) [4]:
  - Kanvas 24×24 dp, live area 20×20 dengan padding 2.
  - Keyline: persegi 18×18, lingkaran Ø20, persegi panjang vertikal 16 (lebar) × 20 (tinggi), horizontal 20×16.
  - Stroke konsisten 2 dp untuk kurva, sudut, stroke dalam dan luar.
  - Radius sudut default 2 dp (rentang 0–4). Sudut interior tetap tajam. Untuk stroke ≤2 dp, radius 1 dp.
- **Luas keyline hampir sama.** Lingkaran Ø20 luasnya ≈314, persegi 18² = 324, persegi panjang 16×20 = 320, selisih maksimum ±3% [INFERENSI: hitungan saya dari angka [4]]. Artinya keyline diset agar bobot visual setara, bukan agar dimensi sama.
- **Optical correction mengalahkan grid.** Ian Paget (Logo Geek) menulis bahwa grid hanya panduan: "sometimes you need to ignore that grid, and correct by eye". Contohnya G Google, yang versi "dikoreksi sempurna" malah tampak kurang seimbang [5].
- **Versi putih-di-atas-gelap tampak lebih tebal** (*irradiation*). Perbaikannya: beri stroke tipis, expand, lalu kurangkan lewat Pathfinder, dengan takaran by eye [5].
- **Grid emas bukan jaminan.** Klaim bahwa logo terkenal dibangun dengan rasio emas umumnya overlay setelah fakta [9][10], keduanya [LEMAH]. Jadi jangan mewajibkan rasio emas.
- **Studi kasus Pentagram/Mastercard.** Simbol dua lingkaran beririsan disederhanakan: perpotongan "zippered" diganti satu segmen oranye solid, dan nama dipindah keluar dari lingkaran [22][23]. Ini contoh nyata Intersect menjadi satu warna.
- **Cap dan join di SVG** [6][7][8]:
  - `butt` (default): stroke tidak melewati titik ujung.
  - `round`: ditambah setengah lingkaran berdiameter = stroke-width.
  - `square`: ditambah setengah stroke-width. Pada kedua kasus ini ujung visual melewati endpoint sejauh ½ stroke-width.
  - `miter` yang melebihi `stroke-miterlimit` dikonversi menjadi `bevel`.
- **App icon.** Apple meminta kanvas persegi 1024×1024 untuk iOS/macOS dan sistem yang menerapkan sudut membulat sendiri [11]. Jangan memanggang sudut membulat ke dalam aset.

### Aturan siap-encode
1. **Operasi boolean di JSON:** `union`, `subtract` (A dikurangi B = Minus Front), `intersect`, `xor`. Urutan evaluasi deterministik dari atas ke bawah, dan hasilnya satu `<path fill-rule="evenodd">`.
2. **Pasca-proses wajib:** semua stroke dikonversi ke outline terisi sebelum lockup. SVG akhir tidak boleh berisi `stroke=` [1][3].
3. **Grid default:** kanvas 24 unit (skala ke 512), padding 2, live area 20 [4].
4. **Keyline:** lingkaran Ø20, persegi 18, persegi panjang 16×20 atau 20×16. Jika LLM menaruh lingkaran dan persegi berdampingan dengan "ukuran sama", paksa diameter ≈ 1,11 × sisi persegi [4] [INFERENSI].
5. **Overshoot saat sejajar garis:** bentuk bulat atau runcing yang menyentuh garis atas atau bawah melebihinya 1–3% dari tinggi (runcing hingga 5%) [12].
6. **Stroke:** satu nilai untuk seluruh simbol (ketebalan simbol ≈ 8–10% dari live area, mengacu 2/20 di [4]). Tetapkan `stroke-linecap` dan `stroke-linejoin` eksplisit, satu jenis per simbol. Round cap untuk karakter ramah, butt untuk karakter tegas [INFERENSI].
7. **Mengganti cap saat panjang garis penting:** jika memakai `round` atau `square`, kurangi panjang path ½ stroke-width di tiap ujung agar ukuran visual tetap [6] [INFERENSI].
8. **Miter:** set `stroke-miterlimit` eksplisit. Pada sudut sangat tajam, ganti ke `bevel` atau `round` [8].
9. **Versi reversed:** kurangi bobot sedikit, mulai dari ~3% ketebalan stem lalu verifikasi visual [5] [INFERENSI untuk angkanya].
10. **Jangan mewajibkan rasio emas.** Terima konstruksi dari bilangan bulat sederhana (½, ⅓, ¼) [9][10] [LEMAH].
11. **Tak ada tutorial primer dari Satori Graphics atau Koto yang berhasil saya buka.** Pada bagian ini yang kuat adalah dokumentasi Adobe, Material, dan Logo Geek.

---

## 2. Harmoni Simbol dan Wordmark

### Temuan utama
- **Pencocokan bobot (stem).** SF Symbols hadir dalam sembilan bobot yang masing-masing berkorespondensi dengan bobot font San Francisco, agar bobot simbol dan teks di sebelahnya presisi [13]. Prinsip yang sama dipakai di logo: ketebalan garis simbol ≈ ketebalan batang huruf.
- **Angka stem per em (hanya sumber sekunder).** Untuk font Inter: Light 0,066 em, Regular 0,088, Medium 0,107, Semibold 0,127, Bold 0,146 [14] [LEMAH]. Cara ukurnya: set huruf "l" besar dan hitung lebar batangnya [14] [LEMAH].
- **Isi vs outline.** Bentuk terisi tampak lebih berat daripada outline dengan ketebalan garis sama. Menarik simbol solid ke ~17 unit atau membiarkan simbol garis sedikit melewati keyline sering menyeimbangkan [15] [LEMAH].
- **Tinggi dan jarak (blog, bukan guideline merek).**
  - Gunakan cap height sebagai acuan untuk wordmark kapital dan x-height untuk wordmark huruf kecil. Jarak horizontal 1,0–1,5X dan vertikal 1,5–2,0X, dengan X = tinggi acuan [16] [LEMAH].
  - Titik awal celah sekitar H÷3 [17] [LEMAH].
  - Tinggi terukur yang sama tidak menjamin bobot visual sama. Simbol padat tampak lebih besar daripada wordmark tipis, dan wordmark huruf kecil tampak lebih kecil dari ikon dengan tinggi sama [17] [LEMAH].
- **Guideline nyata menurunkan clear space dari simbol.**

| Merek | Aturan | Sumber |
|---|---|---|
| Spotify | Exclusion zone = ½ tinggi ikon | [18] |
| Slack | ≥ panjang satu "pill" oktotorp (horizontal dan stacked) | [19] |
| Mastercard | Simbol dikelilingi ≥ ¼ lebar satu lingkaran; di bidang sempit, ikon ≤32 px → 8 px, >32 px → 0,25x | [20][21] (snippet) |
| Univ. at Buffalo | Ruang = tinggi mark UB | [25] (snippet) |
| Airbnb | 1× tinggi Bélo | [26] [LEMAH] (situs pihak ketiga) |

- **Ukuran minimum nyata.** Spotify: logo penuh ≥ 70 px (digital) atau 20 mm (cetak), ikon ≥ 21 px atau 6 mm [18]. Slack: logo kecil dipakai untuk lebar 50–90 px, minimum sekitar 50 px [27] (snippet).
- **Hubungan simbol dan nama.**
  - Spotify: wordmark tidak boleh berdiri tanpa ikon, tetapi ikon boleh sendiri [18].
  - Mastercard: pada 2016 nama dipindah ke bawah simbol dengan sans lingkaran sederhana [23], dan pada 2019 nama dihapus sehingga simbol berdiri sendiri [22][24].
- **Overshoot dan kompensasi optik.** Tipikal 1–3% untuk O, Karow menganjurkan 3% untuk O dan 5% untuk A [12]. Kutipan Hoefler & Frere-Jones: untuk tampak setinggi persegi, lingkaran harus "measurably taller", dan persegi malah dipepatkan sekitar 1% [12].

### Aturan siap-encode
1. **Ukur dari font nyata, bukan perkiraan:** hitung `stem_em` dari glyph `l`/`I` (bbox lebar) memakai fontTools. Rumus [INFERENSI, diadaptasi dari [14]]: `stroke_simbol = stem_em × tinggi_cap_atau_ukuran_font`. Toleransi ±10%. Jika simbol berupa bentuk solid, bobot dicocokkan dengan massa (cek via siluet, bukan garis).
2. **Rentang pencarian tinggi simbol (hipotesis yang harus dikalibrasi, [INFERENSI]):** horizontal, simbol = 1,2–1,6 × cap height (wordmark kapital) atau 1,6–2,2 × x-height (huruf kecil). Pilih lewat perbandingan berpasangan VLM, bukan angka tetap. Satu-satunya dukungan literatur: blog [16][17] [LEMAH].
3. **Sejajarkan pusat optik** simbol dengan pusat band cap-height (atau x-height-ke-baseline untuk huruf kecil dengan descender), bukan pusat bbox. Koreksi vertikal ±2% dari tinggi simbol [17] [LEMAH].
4. **Celah simbol–nama:** default 0,5 × tinggi simbol (horizontal) dan 0,35 × tinggi simbol (stacked), diubah ±25% oleh kritikus [INFERENSI, diselaraskan dengan "½ tinggi ikon" Spotify [18]]. Alternatif dari blog: 1,0–1,5 × cap/x-height [16] [LEMAH].
5. **Clear space lockup:** `k × unit_simbol` dengan k ∈ {0,25 · lebar lingkaran, 0,5 · tinggi ikon, 1,0 · tinggi simbol} [18][19][20][26]. Default 0,5 × tinggi simbol.
6. **Koreksi optik simbol:** lingkaran ×1,03–1,05 relatif ke persegi bila berdampingan dengan huruf sebaris [12] [INFERENSI]. Bentuk bulat atau runcing menembus cap-line dan baseline sebesar overshoot [12].
7. **Wordmark huruf kecil dengan ikon:** pastikan simbol tidak tampak lebih besar dari nama. Cek bobot visual dengan siluet blur [17] [LEMAH].
8. **Uji minimum:** render simbol saja di 16 dan 21 px, logo penuh di 70 px [18]. Gagal bila celah negatif (counter) menutup.
9. **Satu aset tambahan:** sediakan varian simbol-saja dan wordmark-saja. Patuhi bahwa wordmark tidak berdiri tanpa simbol bila itu aturan merek [18].

---

## 3. Eksplorasi, Seleksi, dan Kritik

### Temuan utama (kutipan primer dan semi-primer)
- **Alat.** Geismar: "We started out doing sketching. And we still do… with a pen or a pencil and paper or tracing paper… much faster and less restrictive than doing it on the computer in terms of coming up with ideas" [28]. Haviv: gagasan baik paling baik disalurkan lewat pensil atau pena [29].
- **Hitam-putih dulu.** Geismar: "we always start out in black and white… for ourselves, it's very important that it can work simply in black and white, 'cause the colour is somehow more arbitrary… really thinking of it as a silhouette." Warna tidak ditampilkan ke klien pada tahap itu [28].
- **Jangan menampilkan banyak opsi.** Geismar: salah satu kesalahan mereka adalah "showing too many things, too many options, and showing some options that we didn't really feel good about". Ivan Chermayeff: "if you show them something bad, that's what they're gonna take" [28]. Mereka menolak model "100 sketsa ditempel di dinding", seperti yang diminta di Korea: "It only makes sense to work it out" [28].
- **Uji aplikasi.** Presentasi memperlihatkan tanda di berbagai latar warna, aplikasi, ukuran sangat kecil dan sangat besar [28]. Kecil adalah syarat makin penting karena semua kini digital [28].
- **Volume sketsa.** Haviv: "Oftentimes there are thousands of sketches leading to a single design. The idea is to exhaust all possibilities" [30] (satu artikel majalah, [LEMAH]). Contoh nyata: Conservation International: "explored dozens of design concepts" termasuk banyak figur manusia, yang ditinggalkan karena klise di sektor nirlaba [29].
- **Bierut.** Pameran Masters Series menampilkan lebih dari 100 buku sketsa komposisi dan lebih dari 60 logo hitam-putih pada gulungan kertas [31]. Ini bukti praktik kerja pensil dan hitam-putih, bukan angka resmi jumlah sketsa. Saya tidak menemukan kutipan primer Bierut tentang jumlah thumbnail.
- **Angka praktik (blog).** 30–50 thumbnail dalam waktu yang sama dengan membangun 2–3 konsep di vektor, lalu pilih 8–12 [33] [LEMAH]. "50+ thumbnail sebelum membuka perangkat lunak", lalu pilih 8–10 yang tetap terbaca saat dipicingkan [34] [LEMAH].
- **Warna belakangan.** Pentagram untuk Mastercard menyebut penyetelan tiga warna memerlukan "hundreds of tests" [22]. Pilihan warna datang setelah bentuk.
- **Buku Identify** memuat proses C&G dari Chase hingga Library of Congress [32]. Saya hanya membaca deskripsi buku dan kutipan sketsa di [29], bukan teks lengkapnya.

### Aturan siap-encode
1. **Fase divergen:** hasilkan N = 24–48 simbol (batch kecil, dibuat dari beragam *konsep*, bukan hanya variasi parameter), tanpa wordmark, tanpa warna, hitam-putih, render siluet 64 px [28][33][34] [INFERENSI untuk N].
2. **Wajibkan pembagian wilayah konsep** (mis. 6 wilayah × 4–8 ide) agar eksplorasi menyebar, bukan variasi satu ide. Buang wilayah klise [29].
3. **Fase seleksi:** turnamen berpasangan (lihat bagian 4) hingga 3–5 finalis. Kriteria: terbaca sebagai siluet, ditaksir terbaca di 16 px, satu ide jelas.
4. **Fase pengembangan:** hanya finalis yang diberi wordmark, lockup, varian satu warna, reversed, dan uji ukuran kecil dan besar [28].
5. **Penyajian ke pengguna:** maksimal 3 opsi, semuanya yang sang sistem yakini layak [28] [INFERENSI untuk angka 3].
6. **Warna terakhir.** Pilih palet setelah bentuk lulus uji hitam-putih [28][22].
7. **Kritikus (Art Director) wajib memeriksa:** siluet, uji 16 px, satu warna, reversed, dan bukti "mengapa ini bukan klise" [29].

---

## 4. Riset AI/LLM untuk SVG, Ikon, dan Logo (2023–2026)

### Peta makalah
| Makalah | arXiv | Inti relevan |
|---|---|---|
| Chat2SVG [43] | 2411.16602 | LLM menulis template SVG dari primitif dasar; diperbaiki dengan umpan balik render dan optimasi difusi |
| StarVector [44] | 2312.11556 | MLLM menghasilkan kode SVG dengan primitif (elips, poligon, teks); MSE piksel gagal menangkap kualitas vektor |
| LLM4SVG [45] | 2412.11102 | Token semantik; masalah halusinasi primitif dan urutan render/oklusi |
| IconShop [46] | 2304.14400 | Transformer autoregresif pada path ikon tertokenisasi |
| SVGDreamer [47] | 2312.16476 | Dekomposisi foreground dan background; model reward memberi bobot ulang partikel |
| OmniSVG [48] | 2504.06263 | VLM dengan token perintah dan koordinat; menyoroti keterbatasan ikon monokrom terlalu sederhana |
| Reason-SVG [49] | 2505.24499 | "Drawing-with-Thought": rasional desain plus kode, dilatih GRPO |
| NeuralSVG [50] | 2501.03992 | Representasi implisit berlapis; dropout agar tiap bentuk bermakna mandiri |
| RLRF [51] | 2505.20793 | RL dari umpan balik render; jauh lebih baik dari SFT |
| 2608.28678 [57] | 2608.28678 | Evaluasi iterasi visual pada VLM siap pakai |

### Temuan utama
- **Primitif terstruktur lebih baik daripada path bebas untuk LLM.** Chat2SVG membatasi bentuk ke rect, ellipse, line, polyline, polygon, dan path pendek, kanvas 512×512, tiap elemen ber-ID dan berkomentar semantik, karena "the LLM has limitations in synthesizing geometrically complex paths" [43 HTML §3.1]. StarVector menyatakan pendekatan kurva-saja tanpa semantik menghasilkan artefak dan menyulitkan primitif selain path [44]. LLM4SVG menyebut risiko halusinasi prediksi primitif dan oklusi karena model tidak memodelkan urutan render [45].
- **Dekomposisi dan perencanaan.** Chat2SVG memakai ekspansi prompt tiga tingkat (scene, objek, layout). Ablasi tambahan: tanpa ekspansi, elemen kunci hilang [43 HTML Apx C]. Ablasi lain: tanpa template SVG dari LLM, Image FID 33,31→47,21 dan Path FID 39,07→70,13 [43 HTML Tabel 2]. Catatan: ini bagian dari pipeline hibrida dengan optimasi difusi.
- **Rasional desain eksplisit.** Reason-SVG: tanpa DwT, CLIPScore 0,345→0,304 dan HPSv2 21,40→18,42. Tanpa reward render, validitas 97,8%→82,5% [49 HTML Tabel 3]. Catatan: model dilatih, bukan prompting. Analoginya untuk Anda [INFERENSI]: wajibkan LLM menulis rasional singkat (ide, siluet, proporsi) sebelum JSON.
- **Umpan balik render (render-critique-refine).**
  - Chat2SVG: render lalu kembalikan gambar ke LLM berpenglihatan, dan "two iterations of refinement are typically sufficient" [43 HTML §3.1]. Ablasi menunjukkan tanpa *visual rectification* muncul misalignment komponen dan elemen tak dikenali [43 HTML Apx C].
  - RLRF: model SFT tidak pernah melihat hasil render. Dengan RL dari perbandingan render, kinerja "significantly outperforms" SFT [51].
  - Self-Refine: umpan balik sendiri membaik ≈20% absolut rata-rata di 7 tugas (mayoritas teks) [52].
  - **Peringatan:** studi 2608.28678 pada VLM siap pakai menemukan iterasi visual berefek tidak konsisten pada kualitas dan sering menurunkan tingkat kompilasi. VLM kecil sulit menghubungkan ketidaksesuaian visual ke kode SVG [57 HTML]. Tabel mereka (text→SVG, rata-rata): single-turn tanpa batasan Compile 0,837, CLIP 0,255; refinement terstruktur 0,785 dan 0,226. Ini poster 2 halaman, model dan skala terbatas.
  - **Edit terstruktur lebih aman daripada regenerasi penuh:** refinement terstruktur (aksi plus parameter elemen) Compile 0,785 vs regenerasi penuh 0,475 [57].
  - RefineSVG (2607.27699) memakai peta selisih render untuk image→SVG dan mengklaim hasil lebih baik [58], tetapi saya hanya membaca abstrak.
- **Modalitas visual membantu.** SVGenius melaporkan model multimodal konsisten mengungguli varian teks-saja pada generasi (GPT-4o PSS 23,43 vs 19,72) [59] (snippet).
- **Seleksi komparatif vs skor absolut.**
  - MLLM-as-a-Judge: MLLM "remarkable human-like discernment in Pair Comparison", tetapi menyimpang dari manusia pada Scoring dan Batch Ranking [54].
  - PAIRS: formulasi peringkat berpasangan "demonstrates significant improvements over direct scoring" [53].
  - Bias posisi: urutan jawaban bisa membalik hasil, mis. Vicuna-13B mengalahkan ChatGPT di 66 dari 80 pertanyaan hanya dengan ubah urutan. Perbaikan: *Multiple Evidence Calibration* (bukti sebelum nilai) dan *Balanced Position Calibration* (agregasi lintas urutan) [55].
  - Hakim LLM kuat bisa >80% sepakat dengan manusia, tetapi punya bias posisi, verbosity, dan self-enhancement [56].
  - Catatan lain [LEMAH]: pada SVGEval, Gemini-3 Flash lebih akurat pada diagnosis biner (89,40) tetapi lebih buruk pada skor (MAE 0,7720 vs 0,7068 untuk Pro) [60]. Artinya akurasi biner tidak otomatis berarti penilaian skala baik.
- **Reward model untuk memilih.** SVGDreamer memakai reward model untuk memberi bobot ulang partikel vektor demi estetika dan konvergensi lebih cepat [47] (abstrak).
- **Struktur berlapis.** NeuralSVG menekankan struktur layer dan regularisasi dropout agar tiap bentuk bermakna mandiri [50], mendukung desain JSON berurutan dan bernama.
- **Celah.** Saya tidak menemukan studi best-of-N khusus *logo* SVG dengan hakim VLM. Dukungan untuk best-of-N berasal dari ekstrapolasi hasil hakim berpasangan [53][54] [INFERENSI].

### Aturan siap-encode
1. **Skema JSON:** hanya primitif (circle, ellipse, rect, rounded-rect, polygon, arc) plus operasi boolean; setiap elemen punya `id` dan `role` semantik; urutan render eksplisit. Jangan izinkan `path` bebas kecuali busur [43][45][50].
2. **Tahap berurutan:** (a) rasional singkat (ide, siluet, 3 hubungan proporsi), (b) JSON, (c) render, (d) kritik, (e) edit [43][49].
3. **Iterasi dibatasi 2 putaran** per kandidat [43]. Hentikan bila kritikus tidak menemukan cacat baru.
4. **Edit sebagai aksi terstruktur** (`{op: "scale", id, factor}`), bukan menulis ulang JSON penuh [57] [INFERENSI untuk penerapan ke JSON].
5. **Verifikasi kompilasi dan render sebelum VLM menilai.** Buang kandidat yang tidak valid atau kosong. Ini murah dan menyelamatkan putaran VLM [57].
6. **Kritik berbasis bukti:** minta VLM menulis temuan konkret (apa, di mana, seberapa) sebelum verdict [55].
7. **Pemilihan:** perbandingan berpasangan, dua urutan (A/B dan B/A) per pasangan, tolak hasil yang tidak konsisten, lalu turnamen *single-elimination* atau *round-robin* kecil [53][54][55] [INFERENSI untuk format turnamen]. Hindari skor 1–10 absolut sebagai penentu utama. Jika dipakai, jadikan penyaring kasar saja [54].
8. **Hakim ≠ pembuat bila memungkinkan**, untuk mengurangi self-enhancement [56].
9. **Rubrik biner** (terbaca di 16 px? satu warna? siluet jelas?) sebagai pagar sebelum perbandingan [60] [LEMAH] [INFERENSI].
10. **Kalibrasi:** buat set kecil pasangan berlabel manusia dari logo UMKM Indonesia untuk mengukur kesepakatan hakim sebelum percaya pada keputusan otomatis [54].

---

## 5. Kerajinan Wordmark

### Temuan utama
- **Tracking kapital vs huruf kecil.**
  - Butterick: huruf kapital "always add 5–12% extra letterspacing"; dalam CSS 0,05–0,12 em. Ini "particularly important at small sizes" [35].
  - Huruf kecil umumnya tidak butuh. Tipografer sering menambah spasi pada huruf kecil di bawah 9 pt dan menguranginya pada ukuran besar [35].
  - Jangan berlebihan: bila celah antarhuruf cukup untuk memuat huruf lain, sudah kelewatan [35].
  - Fonts.com (Strizver): hindari tracking berlebih pada huruf kecil, dan pakai kapital ber-tracking secara konservatif untuk beberapa kata saja [39] (snippet).
- **Data skala tipe Material (sumber primer Google, via snippet)** [40]: Button (kapital, 14 px) +1,25 px ≈ 8,9%; Overline (kapital, 10 px) +1,5 px = 15%; Caption (huruf kecil, 12 px) +0,4 px ≈ 3,3%. Hasil rasio ini perhitungan saya [INFERENSI].
- **Kerning selalu aktif** [36]. Untuk wordmark kustom, tinjau pasangan sulit seperti AV, To, Ta secara manual [42] [LEMAH]. Evaluasi irama keseluruhan, jangan melonggarkan semua pasangan demi satu pasangan sulit [41] [LEMAH]. Bila terminal berulang kali bertabrakan atau counter menutup di ukuran target, ubah bentuk huruf, bukan hanya spasi [41] [LEMAH].
- **Kapital vs huruf kecil.** Kapital cocok untuk logo dan wordmark pendek, tetapi kata panjang makin sulit dibaca, butuh lebih banyak ruang, dan bisa perlu diperkecil dalam lebar tetap [38]. Banyak contoh dalam studi ini memakai huruf kecil: Airbnb [26][LEMAH], Mastercard (FF Mark huruf kecil) [24], Animal Planet dan US Open [30].
- **Satu detail kustom.** Mobil: "O" merah sebagai "a single memorable and distinctive element to an otherwise very simple lettering style", sekaligus membantu orang melafalkan Mo-bil, bukan Mo-bile [29]. Factset: nama pendek dan khalayak terbatas membuat gaya huruf khas masuk akal [29]. Contoh edit berisiko rendah: memperpanjang palang T, membulatkan sudut, menyelaraskan titik "i" dengan motif [42] [LEMAH].
- **Ukuran minimum.** Spotify: logo penuh 70 px atau 20 mm [18]. Slack: ~50 px untuk logo kecil [27]. Mastercard punya aturan clear space untuk ukuran kecil [20]. Stem per em: Regular ≈0,088 dan Bold ≈0,146 [14] [LEMAH].

### Aturan siap-encode
1. **Kerning:** aktifkan selalu [36]. Setelah kerning font, jalankan pemeriksaan pasangan sulit (AV, AT, To, Ta, LT, P., Y,) dan koreksi manual ±(0–60) satuan per seribu em [42] [LEMAH; angkanya INFERENSI].
2. **Wordmark KAPITAL:** `letter-spacing = 0.05–0.12 em`, default 0.08 em; naikkan ke 0.10–0.12 em untuk ukuran render ≤ 24 px tinggi [35][40] [INFERENSI untuk default].
3. **Wordmark huruf kecil/campuran:** `letter-spacing = 0` pada ukuran tampil normal. Pada ukuran sangat kecil, +0.02–0.04 em. Pada ukuran besar, 0 hingga −0.01 em [35][40] [INFERENSI untuk angka].
4. **Pilih kapital bila:** nama pendek (≲ 8 huruf), karakter formal atau teknis, tanpa pola huruf kecil penting. Pilih huruf kecil bila: nama panjang, karakter ramah atau akrab, atau bila ascender dan descender mendukung bentuk kata [38] [INFERENSI untuk ambang 8 huruf].
5. **Satu detail kustom maksimal:** modifikasi satu huruf saja (mis. satu palang, satu titik, satu counter), terkait ide simbol, bukan tempelan dekoratif [29][42] [INFERENSI untuk batas "satu"].
6. **Jika menggambar huruf sendiri:** overshoot 1–3% untuk bentuk bulat [12], dan pelonggaran stroke horizontal sedikit lebih tipis daripada vertikal untuk sans [9] [LEMAH].
7. **Ukuran minimum:** stem ≥ 1 px pada ukuran render terkecil. Untuk Regular (≈0,088 em) artinya em ≥ ~11 px, untuk Bold (≈0,146 em) em ≥ ~7 px [14] [LEMAH + INFERENSI]. Tetapkan lebar minimum logo penuh (acuan: 70 px Spotify [18]) dan ikon (21 px [18]).
8. **Ekspor akhir:** wordmark dikonversi ke outline agar relasi huruf tidak berubah karena font pengganti [41] [LEMAH]. Jangan meregangkan skala horizontal [41] [LEMAH]. Pakai varian lockup yang sudah disetujui.
9. **Reversed:** bobot putih-di-atas-gelap tampak lebih tebal [5]. Pertimbangkan tracking +0.01–0.02 em atau bobot satu tingkat lebih ringan [5] [INFERENSI untuk koreksinya].

---

## Daftar Referensi

Status: **[buka]** = halaman dibuka dan dibaca. **[snippet]** = hanya terlihat di hasil pencarian (halaman gagal diambil, terlalu berat, atau hanya navigasi yang terbaca). **[abstrak]** = halaman abstrak arXiv dibuka.

**Topik 1**
1. Adobe, "Convert strokes to compound paths in Illustrator" — https://helpx.adobe.com/illustrator/desktop/paint-and-fill/learn-painting-basics/convert-strokes-to-compound-paths.html [snippet; halaman dibuka tetapi hanya navigasi yang terbaca]
2. Envato Tuts+, "Mastering Logo Design in Adobe Illustrator – The Pathfinder Panel" — https://design.tutsplus.com/courses/mastering-logo-design-in-adobe-illustrator/lessons/the-pathfinder-panel [snippet]
3. CreativeHut, "Illustrator Drawing: Pen Tool, Shape Builder and Pathfinder" — https://creativehut.org/library/illustrator-pen-shape-builder-and-pathfinder/ [snippet, LEMAH]
4. Google, Material Design 2, "System icons" — https://m2.material.io/design/iconography/system-icons.html [snippet; halaman SPA tak bisa disederhanakan]
5. Ian Paget, Logo Geek, "Optical corrections every logo designer should know about" — https://logogeek.uk/logo-design/optical-corrections/ [buka]
6. MDN, `stroke-linecap` — https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/stroke-linecap [buka]
7. MDN, `stroke-linejoin` — https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/stroke-linejoin [buka]
8. MDN, `stroke-miterlimit` — https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/stroke-miterlimit [buka]
9. Dygram, "Grids, Golden Ratio and Logo Construction" — https://www.dygram.co/blog/logo-grids-golden-ratio/ [snippet, LEMAH]
10. Grid Maker Pro, "Logo grid maker" — https://gridmakerpro.com/grids/design-templates/logo-construction/ [snippet, LEMAH]
11. Apple, "App icons" (HIG) — https://developer.apple.com/design/human-interface-guidelines/app-icons/ [snippet]

**Topik 2**
12. Wikipedia, "Overshoot (typography)" — https://en.wikipedia.org/wiki/Overshoot_(typography) [buka; mengutip Karow dan Hoefler & Frere-Jones]
13. Apple, "SF Symbols" — https://developer.apple.com/sf-symbols/ [snippet]
14. ShotCanvas, "Matching icon stroke weight to the text beside it" — https://shotcanvas.app/blog/icon-stroke-weight [snippet, LEMAH]
15. Web3 Icons, "Stroke weight consistency across an icon set" — https://www.web3icons.com/guides/consistent-stroke-weights [snippet, LEMAH]
16. KareemStudio, "Logo Lockups" — https://www.kareemstudio.me/articles/logo-lockups-construction/ [snippet, LEMAH]
17. Brenlify, "How to Balance a Logo" — https://brenlify.com/growth-lab/insights/why-does-your-logo-feel-off-how-to-balance-a-logo [snippet, LEMAH]
18. Spotify for Developers, "Design & Branding Guidelines" — https://developer.spotify.com/documentation/design [buka; angka ½ tinggi ikon, 70 px, 21 px dikonfirmasi pada teks]
19. Slack, "Brand Terms of Service" — https://slack.com/terms-of-service/slack-brand [buka]
20. Mastercard Brand Center (AS) — https://www.mastercard.com/brandcenter/us/en/brand-requirements/mastercard.html [snippet; fetch langsung 403]
21. Mastercard Brand Center (ES) — https://brand.mastercard.com/brandcenter-es/branding-requirements/mastercard.html [snippet]
22. Pentagram, "Mastercard" — https://www.pentagram.com/work/mastercard [buka sebagian]
23. Ad Age, "Why Mastercard went from 'priceless' to wordless" — https://adage.com/article/cmo-strategy/mastercard-priceless-wordless/316312 [snippet]
24. Dezeen, "Pentagram's Mastercard rebrand drops credit card company's name from logo" — https://www.dezeen.com/2019/01/10/mastercard-rebrand-pentagram-design/ [snippet]
25. University at Buffalo, "Clear Space" — https://www.buffalo.edu/brand/identity/usage/Clear-space.html [snippet]
26. How To Guide Depot, "Airbnb How to Use Logo Assets" — https://howtoguidedepot.com/airbnb-how-to-use-logo/ [snippet, LEMAH]
27. Slack Brand Guidelines (PDF) — https://a.slack-edge.com/0f43e/marketing/img/media-kit/Slack-Brand-Guidelines.pdf?web=1 [snippet; PDF tak terbaca]

**Topik 3**
28. Logo Geek, wawancara Tom Geismar (Ep. 20) — https://logogeek.uk/podcast/tom-geismar/ [buka; kutipan diambil dari transkrip di HTML]
29. Logo Design Love, "60 years of Chermayeff & Geismar & Haviv" — https://www.logodesignlove.com/chermayeff-geismar-haviv-60-years [buka]
30. Sixtysix, "Sagi Haviv on How to Create a Brand Identity" — https://sixtysixmag.com/sagi-haviv/ [buka]
31. Pentagram, "The Masters Series: Michael Bierut" — https://www.pentagram.com/work/the-masters-series-michael-bierut/story [snippet]
32. Geismar, Haviv, Chermayeff, *Identify* — https://books.google.com/books/about/Identify.html?id=kfq2DwAAQBAJ [snippet]
33. LogoDesignXperts, "Sketching Logo Concepts" — https://www.logodesignxperts.com/logo-design-process/sketching.php [snippet, LEMAH]
34. Artblog, "How to design a logo" — https://www.roadhook.in/artblog/logo-design-process-guide [snippet, LEMAH]

**Topik 5**
35. Butterick, "Letterspacing" — https://practicaltypography.com/letterspacing.html [buka]
36. Butterick, "Kerning" — https://practicaltypography.com/kerning.html [buka]
37. Butterick, "All caps" — https://practicaltypography.com/all-caps.html [buka]
38. Fonts.com/Strizver, "Setting Capitals" — https://www.myfonts.com/pages/fontscom-learning-fontology-level-2-display-typography-setting-capitals [buka]
39. Fonts.com, "Tracking Your Type" — https://www.myfonts.com/pages/fontscom-learning-fontology-level-2-text-typography-tracking-your-type [snippet]
40. Material Design, "The type system" — https://m2.material.io/guidelines/style/typography.html [snippet]
41. Nuo Pixel, "Custom Wordmark Kerning and Optical Spacing" — https://www.nuopixel.com/blog/custom-wordmark-kerning-optical-spacing/ [snippet, LEMAH]
42. Logo.app, "Typography Logo" — https://logo.app/blog/typography-logo/ [snippet, LEMAH]

**Topik 4 (arXiv)**
43. Chat2SVG — https://arxiv.org/abs/2411.16602 (HTML: https://arxiv.org/html/2411.16602v2) [buka, ablasi dibaca]
44. StarVector — https://arxiv.org/abs/2312.11556 [abstrak]
45. LLM4SVG — https://arxiv.org/abs/2412.11102 [abstrak]
46. IconShop — https://arxiv.org/abs/2304.14400 [abstrak]
47. SVGDreamer — https://arxiv.org/abs/2312.16476 [abstrak]
48. OmniSVG — https://arxiv.org/abs/2504.06263 [abstrak]
49. Reason-SVG — https://arxiv.org/abs/2505.24499 (HTML: https://arxiv.org/html/2505.24499v2) [buka, Tabel 3 dibaca]
50. NeuralSVG — https://arxiv.org/abs/2501.03992 [abstrak]
51. RLRF — https://arxiv.org/abs/2505.20793 [abstrak]
52. Self-Refine — https://arxiv.org/abs/2303.17651 [abstrak]
53. PAIRS — https://arxiv.org/abs/2403.16950 [abstrak]
54. MLLM-as-a-Judge — https://arxiv.org/abs/2402.04788 [abstrak]
55. LLMs are not Fair Evaluators — https://arxiv.org/abs/2305.17926 [abstrak]
56. MT-Bench / Chatbot Arena — https://arxiv.org/abs/2306.05685 [abstrak]
57. Evaluating Constrained Iterative Refinement for SVG Generation with Off-the-Shelf VLMs — https://arxiv.org/abs/2608.28678 (HTML: https://arxiv.org/html/2608.28678v1) [buka, Tabel 1 dibaca]
58. RefineSVG — https://arxiv.org/abs/2607.27699 [abstrak]
59. SVGenius — https://arxiv.org/html/2506.03139 [snippet]
60. SVGEval (ulasan ECCV 2026) — https://papernotes.org/ECCV2026/llm_evaluation/svgeval_a_vision-grounded_framework_for_perceptual-quality_benchmarking_and_eval/ [snippet, LEMAH; ID arXiv-nya tidak saya temukan]

---

## Klaim Lemah atau Tidak Terverifikasi

1. **Rasio tinggi simbol terhadap cap-height atau x-height** (angka 1,2–1,6× dan 1,6–2,2× di bagian 2) adalah hipotesis saya [INFERENSI]. Tidak ada guideline merek yang saya buka yang menyebutkannya. Gap 1,0–1,5X dan H÷3 hanya dari blog [16][17] [LEMAH].
2. **Guideline Airbnb, Gojek, Google, Mastercard (PDF):** tidak ada PDF primer yang bisa saya baca. Airbnb "1× tinggi Bélo" hanya dari situs pihak ketiga [26]. Untuk Gojek hanya ada halaman sekunder yang tidak memberi angka lockup. Mastercard hanya lewat snippet [20][21] karena fetch langsung 403.
3. **Grid Material [4]:** angka keyline dibaca dari snippet pencarian halaman resmi, bukan dari halaman yang saya buka penuh. Konsistensi angka di dua hasil pencarian cukup baik, tetapi tetap perlu dicek ulang.
4. **Satori Graphics, Koto, Pentagram (tutorial konstruksi):** tidak ditemukan tutorial primer yang bisa dibuka. Jangan mengatribusikan teknik konstruksi spesifik ke mereka.
5. **Adobe Pathfinder/Shape Builder:** halaman bantuan hanya terbaca bagian navigasinya. Daftar mode Pathfinder berasal dari snippet [2][3] [LEMAH].
6. **`stroke-miterlimit` default = 4:** tidak terlihat di teks MDN yang saya baca. Saya tidak mengandalkannya; set nilai eksplisit.
7. **Jumlah sketsa:** "ribuan sketsa" Haviv hanya dari satu artikel majalah [30] [LEMAH]. "30–50 thumbnail" dan "50+" hanya dari blog [33][34] [LEMAH]. Tidak ada kutipan primer Bierut tentang jumlah sketsa.
8. **Kutipan Geismar** berasal dari transkrip HTML wawancara Logo Geek yang saya baca, tetapi bukan audio asli [28].
9. **Stem per em (Inter)** [14] hanya dari satu blog [LEMAH]. Ukur sendiri dari font yang dipakai.
10. **Best-of-N dengan hakim VLM untuk logo SVG:** tidak ada bukti langsung. Kesimpulan berasal dari ekstrapolasi hasil hakim berpasangan pada teks dan gambar [53][54][55] [INFERENSI].
11. **Studi 2608.28678 [57]** adalah poster 2 halaman dengan model dan skala terbatas. Gunakan sebagai peringatan, bukan hukum umum. RefineSVG [58] dan SVGenius [59] hanya saya baca abstrak atau snippet-nya.
12. **Aturan tracking huruf kecil** (+0.02–0.04 em di ukuran sangat kecil, ≤0 di ukuran besar) berasal dari kualitatif Butterick [35]. Angkanya [INFERENSI].
13. **Angka default celah, clear space, koreksi reversed (~3%), dan ambang "≤8 huruf → kapital"** semuanya [INFERENSI]. Kalibrasikan dengan set uji berlabel sebelum dikunci.
14. **Overshoot:** rentang 1–3% dan angka Karow bersumber dari Wikipedia [12], yang meneruskan sumber lain (Karow, Hoefler & Frere-Jones). Halaman asli Frere-Jones tidak bisa dibaca (aplikasi JS).

---

## Penerapan di AI Brand Studio (12 Desember 2026)

| Temuan | Penerapan | Lokasi |
|---|---|---|
| Simbol dirakit dari bentuk dasar dengan Pathfinder, stroke diekspan jadi outline [1][2] | Kit konstruksi: lingkaran, elips, persegi bersudut bulat, poligon, busur dan garis bertebal, juring, kurva, huruf; op `tambah`/`kurang`/`potong`, `cermin`, `ulang` radial. Semua goresan menjadi bidang terisi (tanpa `stroke=`) | `app/render/construct.py` |
| Primitif terstruktur lebih andal daripada path bebas untuk LLM [43][44][45] | Model menulis JSON kit, bukan koordinat path; `kurva` hanya untuk lengkung organik | `app/agents/logo_construct.py` |
| Ruang negatif harus tembus (compound path) | Lubang sejati (`fill-rule="evenodd"`), dirender sebagai topeng pada PNG; bentuk `light` diubah menjadi `kurang` | `app/render/free.py`, `app/render/logo.py` |
| Bobot simbol = bobot huruf (SF Symbols) [13] | Tebal batang huruf diukur dari kontur font (fontTools); unit ketebalan simbol dan skala lockup diturunkan darinya | `app/render/outline.py`, `app/render/lockup.py` |
| Hitam-putih dulu, siluet harus berdiri sendiri [28] | Warna berbeda dipisah celah 0,4 unit, sehingga versi satu warna tetap terbaca; pulau kecil yang melayang dibuang | `app/render/construct.py` |
| Banyak sketsa, lalu kurasi [28][30][33] | 3 sketsa per konsep dengan cara bangun berbeda; sketsa yang gagal dibangun dibuang sebelum dinilai | `app/agents/logo_construct.py` |
| Hakim VLM lebih andal secara berpasangan daripada skor mutlak atau peringkat batch; bias posisi; bukti sebelum vonis [53][54][55] | Turnamen round-robin berpasangan: setiap pasangan dinilai dua kali dengan urutan dibalik, putusan yang berbalik dihitung seri; analisis A dan B ditulis sebelum pemenang; skor mutlak hanya untuk pemenang sebagai gerbang perbaikan | `app/agents/logo_pro.py` (`tally`, `_tournament`) |
| Edit terstruktur lebih aman daripada regenerasi penuh; 1?2 putaran cukup [43][57] | Sketsa terpilih disunting menjadi 2 sketsa perbaikan yang bertanding lagi dengan sketsa semula; paling banyak 2 putaran, dan perbaikan dipakai hanya bila menang serta skornya tidak turun | `app/agents/logo_pro.py` |
| Uji ukuran kecil 16?21 px [18] | Art Director melihat ikon 24 px dan 16 px tanpa penghalusan | `app/agents/logo_pro.py` |
| Tracking kapital 0,05?0,12 em, huruf kecil 0 [35] | Sudah sesuai (0,08 sans, 0,12 serif) | `app/render/lockup.py` |

Belum diterapkan: koreksi optis lingkaran ?1,03?1,05 dan set uji berlabel manusia untuk kalibrasi hakim.
