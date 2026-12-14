# Kawan Brand

Studio logo dan branding berbasis **wawancara langsung**, **agent AI**, dan **3 modul kode**. Klien diwawancarai
**langsung oleh konsultan** (tatap muka atau daring, tanpa AI), lalu konsultan mengisi formulir **Catat Wawancara
Klien**. **Orchestrator** menerima profil itu dan membagi tugas ke **Brand Strategist** dan **Logo Designer**. Setelah logo
dipilih, tiga **modul kode** (bukan AI) **Export**, **Mockup**, dan **Guideline** menyiapkan berkas, mockup, dan panduan
PDF, lalu Orchestrator mengirim paket brand akhir ke klien. Klien memegang keputusan di setiap gerbang.

> Sejak 2 November 2026 tampilan web tidak lagi memakai chat wawancara AI. Kode **Interview Agent** dan endpoint
> `/chat` masih tersimpan (dan diuji) tetapi tidak dipakai tampilan web; uraian Interview Agent di bawah berlaku untuk jalur lama itu.

Dengan model bahasa nyata (mis. akun **GitHub Copilot**), keempat agent dikendalikan AI: Interview mewawancarai lewat
percakapan bebas, Orchestrator menilai profil, menulis arahan untuk tim, merekomendasikan konsep, dan menanggapi pesan
klien, Brand Strategist menulis strategi serta isi panduan brand, dan Logo Designer merancang simbol lalu meninjau
hasilnya secara visual. Pembagian tugasnya: **AI memutuskan dan menulis; kode menggambar, memvalidasi, dan membatasi.**
Keluaran model selalu divalidasi, batas pemakaian dijaga kode, dan klien tetap memegang keputusan akhir. Tanpa
konfigurasi apa pun aplikasi berjalan dalam **mode mock** yang berskrip dan offline (tanpa AI).

> Hasil adalah **draf awal otomatis**. Tinjau sebelum dipakai, periksa lisensi font, dan lakukan pencarian merek
> resmi di PDKI (DJKI) sebelum mendaftarkan atau memakai nama dan logo secara luas.

> Fitur utama **Verifikasi Brand** mengecek apakah nama brand sudah dipakai dan apakah semua hasil agent AI layak
> dipakai (legit), lengkap dengan laporan PDF. Hasilnya indikator awal, bukan nasihat hukum; lihat
> [Cek nama dan pendaftaran merek](#cek-nama-dan-pendaftaran-merek).

## Daftar isi

[Fitur](#fitur) / [Alur kerja](#alur-kerja) / [Instalasi dan menjalankan](#instalasi-dan-menjalankan) /
[Cara memakai](#cara-memakai) / [Cek nama dan pendaftaran merek](#cek-nama-dan-pendaftaran-merek) / [Pemantauan alur kerja](#pemantauan-alur-kerja) /
[Daftar agent dan modul](#daftar-agent-dan-modul) /
[Mode mock dan mode model nyata](#mode-mock-dan-mode-model-nyata) / [Konfigurasi](#konfigurasi) / [API](#api) /
[Keamanan](#keamanan) / [Pengujian](#pengujian) / [Struktur proyek](#struktur-proyek) /
[Proyek dari versi 13 agent](#proyek-dari-versi-13-agent) / [Batasan](#batasan) / [Pemecahan masalah](#pemecahan-masalah)

## Fitur

- **Semua fitur gratis**: tanpa paket atau harga. Tim agent langsung mulai bekerja begitu hasil wawancara disimpan.
- **Cek nama dan pendaftaran merek (fitur utama)**: dapat dijalankan sejak wawancara disimpan, tanpa menunggu
  logo. Bila **nama sudah dipakai**, aplikasi menyatakan nama **harus diganti** dan menyiapkan pesan untuk klien serta formulir
  **Ganti nama brand**; bila **nama aman**, nama dapat **langsung didaftarkan** ke DJKI dan konsultan mencatat nomor
  permohonannya. Mengecek **apakah nama brand sudah dipakai** (domain `.com`, `.id`, `.co.id`, `.my.id`, dan `.net` lewat RDAP
  resmi, daya pembeda nama, kemiripan dengan merek terkenal, kata yang menyiratkan izin, serta penelusuran arsip web dan
  profil publik TikTok) serta **apakah semua hasil agent AI legit** (lisensi font, keunikan ikon dibanding logo
  klien lain, klaim pada teks yang perlu bukti, pemeriksaan teknis logo, dan asal pembuatan), lalu menyusun laporan PDF yang
  ikut masuk paket ZIP. Fitur ini disorot pada Beranda, punya kartu pada
  Beranda Proyek, dan menjadi tahap kelima pada tahapan proyek. Rincian ada di bagian
  [Cek nama dan pendaftaran merek](#cek-nama-dan-pendaftaran-merek).
- **Wawancara langsung oleh konsultan** (tampilan web): konsultan mewawancarai klien tatap muka atau online, lalu mengisi
  formulir: cara wawancara, nama pewawancara, nama usaha, bidang, dan produk (wajib), serta target pelanggan, gaya, dan warna
  yang dihindari (opsional). Nama usaha wajib diisi konsultan; tidak ada usulan nama dari AI. Tahap ini tanpa AI, dan
  Orchestrator tidak menanyakan ulang hasilnya kepada klien. Kode memvalidasi dan membersihkan setiap isian.
- **Wawancara cepat** (jalur lama `/chat`, tidak dipakai web): cukup **satu pesan** ("Kopi Senja, kedai kopi, jual kopi susu dan roti bakar untuk mahasiswa"). Hanya 3 data
  yang wajib: nama usaha, bidang, dan produk. Target pasar, gaya, dan warna yang dihindari **opsional**: dicatat bila Anda
  menyebutnya, jika tidak dipakai nilai bawaan (pelanggan "masyarakat umum", tanpa gaya atau warna khusus) yang bisa diubah
  lewat revisi. Wawancara biasanya selesai dalam 1 sampai 2 giliran. Dengan model nyata, **Interview Agent membaca seluruh
  pesan**, menanyakan SEMUA data yang kurang dalam satu pertanyaan, dan kode menutup wawancara begitu tiga data wajib terkumpul
  (maksimal 5 giliran). Kode memvalidasi dan membersihkan setiap isian; mode mock memakai 3 pertanyaan tetap dan menguraikan
  pesan gabungan dengan aturan sederhana. Data yang sudah tertangkap tampil di atas chat.
- **Nama usaha bebas**: klien boleh menulis nama sendiri **atau meminta saran nama** ("belum punya", "carikan nama"). Begitu
  bidang dan produk diketahui, **5 usulan nama** langsung ditawarkan sesuai usahanya (tampil sebagai tombol; pilih lewat
  tombol, nama, atau nomor, atau tulis nama sendiri). "Saran lain" memberi usulan baru, maksimal 3 putaran saat aturan
  sederhana yang mengusulkan; dengan model nyata nama diusulkan AI selama giliran wawancara masih ada. Kode menolak nama yang
  tidak valid dan nama karangan model yang tidak pernah disebut klien.
- **Orchestrator berbasis AI** (model nyata): meninjau profil lalu menulis arahan untuk Strategist dan Logo Designer atau
  bertanya ulang ke klien (maksimal sekali), merekomendasikan konsep beserta alasannya, menanggapi **pesan bebas klien**
  ("saya suka yang kedua, tapi warnanya lebih hangat") dengan memilih, merevisi, atau menjawab, dan menulis pesan penutup.
  Ia **melihat gambar keempat logo** (satu lembar berlabel k1 sampai k4), sehingga uraian dan rekomendasinya sesuai tampilan
  sebenarnya, bukan sekadar gambaran teks.
- Strategi brand: positioning, nilai, karakter, gaya bahasa, **3 pilihan tagline**, **4 arah desain** (minimalis,
  playful, premium, tradisional), palet 5 warna (HEX, RGB, CMYK perkiraan), 2 font Google Fonts, dan uji kontras WCAG.
- **4 konsep logo yang benar-benar berbeda**: tiap konsep punya **rancangan** sendiri (objek, gagasan, susunan, lencana,
  dan skema warna). Logo Designer merancang keempatnya sekaligus (satu panggilan model), sedangkan kode menjamin objeknya
  berkategori berbeda, susunannya berbeda (10 susunan: simbol di atas nama, di samping nama, segel, label memanjang, nama besar
  bergaris hias, simbol di atas pita, kotak ikon dan kotak nama, simbol diapit dua bagian nama, kartu berbingkai dengan lencana
  di tepinya, atau nama dua tingkat), lencananya berbeda (11 bentuk), dan skema warnanya minimal tiga macam. Pilihan tampilan
  tiap arah diambil dari kolam yang **diputar menurut nama usaha**, jadi merek berbeda mendapat kerangka logo berbeda (bukan
  satu susunan yang sama untuk semua). Simbolnya **dirancang AI** (bila model teks nyata aktif; bila
  tidak, pustaka 11 bentuk), lengkap dengan versi **ikon saja** dan **hitam-putih**, serta revisi dengan bahasa sehari-hari,
  maksimal **3 putaran** per proyek.
- **Huruf logo pilihan AI** (model nyata): tiap konsep memakai font nama usaha yang berbeda dari 23 Google Fonts berlisensi
  SIL OFL yang disertakan di `app/render/fontfiles/` beserta lisensinya (mis. Bebas Neue, Archivo Black, DM Serif Display,
  Pacifico, Anton, Shrikhand), plus pilihan huruf kapital dan **jarak huruf lebar** pada nama berhuruf kapital. Kode menjamin
  fontnya berbeda, tetap terbaca saat diperkecil, dan tulisan sambung
  hanya dipakai untuk nama pendek. Font logo ikut tercantum di bagian tipografi panduan brand; mode mock tetap memakai font sistem.
- Pemeriksaan logo: ejaan teks, keterbacaan saat diperkecil, kontras, warna yang dihindari, kesesuaian gaya, dan
  kelengkapan varian.
- **Tinjauan visual Art Director** (model nyata, `LOGO_REVIEW`): model melihat gambar tiap logo dan menilainya (skor 1
  sampai 10). Bila ada cacat, simbolnya digambar ulang dengan dua cara (perbaikan dan penyederhanaan) dan hasil terbaik dipakai.
- Modul **Export**: SVG hasil vektorisasi, PNG transparan, favicon, dan foto profil media sosial.
- Modul **Mockup**: memilih empat media sesuai jenis usaha yang dibaca dari profil brand (bidang, lalu produk), lalu
  merendernya secara realistis. Usaha makanan mendapat kotak kue (atau kotak makanan) dan tas belanja, kedai minuman mendapat
  kaos dan gelas kertas bertutup, camilan atau produk kemasan mendapat pouch berdiri dan tas belanja, fashion mendapat kaos dan
  tas belanja, toko mendapat neon box dan tas belanja, sedangkan usaha jasa (dan usaha lain) mendapat neon box dan kaos.
  Postingan Instagram di layar ponsel dan tumpukan kartu nama selalu disertakan. Cahaya, bayangan, perspektif, dan tekstur
  bahan dihitung kode; sablon logo mengikuti lipatan kain, lengkung gelas, bidang kotak, dan gembungan kemasan.
- Modul **Guideline**: panduan brand PDF (9 halaman; bertambah bila teks panjang) yang memuat tautan ke PDKI untuk cek
  merek. Dengan model nyata, isinya (cerita brand, penggunaan logo, lakukan dan hindari, contoh kalimat, bio media sosial)
  **ditulis Brand Strategist** dengan melihat logo yang dipilih; modul hanya menyusunnya ke PDF.
- Pembatasan pemakaian per proyek (putaran revisi dan panggilan model gambar) oleh Orchestrator, lengkap dengan
  penghitung sisa kuota di antarmuka.
- Paket ZIP berisi seluruh hasil, dan jejak aktivitas setiap agent dan modul.
- **Pemantauan alur kerja**: tampilan **Agent** memuat **kantor virtual 3D** yang bisa dijelajahi seperti game (agent AI berjalan dan
  membawa paket brand antarmeja, Anda berjalan sebagai Konsultan) serta delapan langkah proyek (Orchestrator, Konsultan, Brand Strategist,
  Logo Designer, Export, Mockup, Guideline, dan Verifikasi Brand) dengan status langsung, detail hasil per langkah, daftar
  aktivitas, dan putar ulang.
- **Kantor agent yang bisa dikendalikan**: hentikan proses yang berjalan, ulangi satu langkah, atau kirim catatan ke Brand
  Strategist dan Logo Designer (bisa langsung diulang dengan catatan itu). Kantor juga menampilkan **Pikiran AI** (agent yang
  sedang berpikir, untuk apa, berapa detik, dan cuplikan hasilnya), **Percakapan tim** (pesan serah terima antaragent),
  **Kinerja tim** (panggilan AI, waktu, dan kegagalan per agent), **Papan proyek** (semua proyek sekaligus), **notifikasi**
  bunyi dan peramban saat proyek menunggu Anda, **tautan pantau klien** yang hanya baca, dan **tampilan ringan 2D** untuk
  perangkat tanpa WebGL. Rinciannya ada di [Kantor agent](#kantor-agent-kendali-dan-transparansi).

## Alur kerja

```text
Klien -> Orchestrator -> Interview -> Brand Strategist -> Logo Designer <-> revisi
      -> Export -> Mockup -> Guideline -> Orchestrator -> Klien
```

```mermaid
flowchart TD
    K([Klien]) --> O[0. Orchestrator: buka proyek]
    O --> I[1. Interview Agent]
    I --> OP{0. Orchestrator: tinjau profil}
    OP -->|tanya ulang, maks. 1 kali| I
    OP -->|arahan untuk tim| S[2. Brand Strategist Agent]
    S --> L[3. Logo Designer Agent: 4 konsep dan tinjauan visual]
    L --> OR[0. Orchestrator: presentasi dan rekomendasi]
    OR --> G{Klien memilih, merevisi, atau bertanya}
    G -->|revisi, maks. 3 putaran| L
    G -->|pilih konsep| V[3. Logo Designer Agent: varian dan pemeriksaan]
    V --> Q{Pemeriksaan logo}
    Q -->|gagal| D{Revisi, konsep lain, atau lanjut dengan risiko}
    D --> G
    Q -->|lulus atau lulus dengan catatan| E[4. Modul Export]
    D -->|lanjut dengan risiko| E
    E --> M[5. Modul Mockup]
    M --> P[6. Modul Guideline: teks ditulis Strategist]
    P --> O2[0. Orchestrator: kirim paket brand]
    O2 --> K2([Klien])
```

Hanya Orchestrator yang memanggil agent dan modul. Semuanya bekerja pada data proyek bersama (JSON di SQLite), dan hasil
hilir dihapus otomatis ketika konsep terpilih berubah agar tidak ada aset usang. Orchestrator juga memutuskan langkah
berikutnya: lanjut ke tahap berikut, meminta revisi, atau bertanya ulang ke klien (misalnya data usaha belum jelas).

Dengan model nyata, keputusan itu **ditulis model** (rencana dan arahan, rekomendasi, tafsir pesan klien) tetapi
**dijalankan dan dijaga kode**: konsep yang dimaksud harus ada, kuota revisi dan gambar dijaga, kolom profil divalidasi,
dan keluaran yang tidak sesuai skema ditolak. Pada mode mock, keputusan yang sama dibuat oleh aturan lokal. Agar cepat, setelah
konsep dipilih teks panduan brand mulai ditulis Strategist **bersamaan** dengan Export dan Mockup (tidak saling bergantung);
hasilnya baru dipakai saat langkah Guideline berjalan, dan kegagalannya tetap menandai langkah Guideline gagal.

## Instalasi dan menjalankan

Prasyarat: [uv](https://docs.astral.sh/uv/getting-started/installation/). Dari folder `ai-brand-studio`:

```powershell
uv run python -m app
```

Perintah pertama menyiapkan Python 3.11, lingkungan virtual, dan seluruh dependensi (versi terkunci di `uv.lock`).
Buka <http://127.0.0.1:8000>. **Tidak diperlukan API key, GPU, Node.js, atau database terpisah** untuk mode mock.

Alternatif tanpa uv (Python 3.11 sampai 3.13):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e . pytest
.\.venv\Scripts\python.exe -m app
```

Tekan `Ctrl+C` di terminal untuk menghentikan server. Data tersimpan di folder `runtime/`.

## Cara memakai

Tampilan antarmuka mengikuti rancangan Figma (kerangka 1440 px) dan memakai empat kelompok warna: **putih** untuk halaman, **hitam** untuk
bilah atas yang melayang, teks, dan garis, **lime** (warna logo) untuk aksi utama dan penanda aktif (tombol utama, menu
yang sedang dibuka, tahap yang sedang jalan, dan titik kecil pada label halaman), serta **abu-abu**: seluruh area kerja proyek
(di bawah tahap proyek, termasuk Agent) berupa blok abu tua `#575757` dengan kartu abu yang sedikit lebih terang, teks putih, isian
abu gelap, dan label berwarna terang; hanya alas pratinjau logo yang tetap putih agar warna aslinya tidak terdistorsi. Abu muda
`#F2F2F2` dipakai untuk tombol sekunder di halaman putih, dan pola titik abu halus menghiasi Beranda. Lime hanya dipakai sebagai
isian karena di atas putih tidak terbaca sebagai teks; warna hijau, amber, dan merah hanya menandai hasil pemeriksaan. Hurufnya
**Poppins**, dan nama merek di bilah atas memakai **Alfa Slab One** (keduanya SIL OFL, disertakan di `app/api/static/fonts/`
beserta lisensinya sehingga tampil sama di semua mesin dan tanpa permintaan ke luar). Ukuran bilah atas, judul, tahap proyek,
dan Beranda sama dengan rancangan pada lebar 1440 px atau lebih, lalu mengecil sebanding pada layar yang lebih sempit.
Tidak ada efek kaca, gradasi, cahaya pendar, atau animasi tombol yang berlebihan. Pengguna dengan pengaturan *more contrast* atau
*reduce motion* otomatis mendapat garis lebih tegas dan tampilan tanpa animasi.

Navigasi ada di **bilah atas** hitam (tanpa sidebar): ikon K dan nama merek berwarna lime (`app/api/static/brand-mark.svg`; berkas
logo asli di folder `logo/` tidak diubah), menu **Beranda**, **Studio**, dan **Agent** (pemantau alur kerja), menu turun **Proyek Anda**
untuk membuka proyek lain (tutup dengan klik di luar menu atau `Esc`), dan tombol **Mulai Proyek**. Menu Studio baru bertanda lime
saat sebuah proyek dibuka. Beranda (**Selamat datang**) tampil sebelum ada proyek, dan kapan saja lewat menu **Beranda** atau klik
logo (`/#beranda`); proyek yang sedang dibuka tetap diingat, jadi menu Studio membawa Anda kembali ke proyek itu. Beranda berisi
sambutan, pola titik, dan tiga kolom; kolom
ketiga menyorot **cek nama dan pendaftaran merek** sebagai fitur utama beserta tautan ke penjelasannya. Di bawah judul proyek,
antarmuka menampilkan **lima tahap** (Wawancara, Strategi brand, Logo, Paket brand, Verifikasi Brand) serta notifikasi untuk setiap hasil
atau kesalahan; rincian langkah agent dan modul beserta sisa kuota ada di **Agent**. Setelah proyek selesai, hasil
dikelompokkan dalam enam tab: **Beranda Proyek, Logo, Warna dan font, Mockup, Berkas, dan Verifikasi Brand** (bertanda titik bila
verifikasi belum dijalankan). Beranda Proyek memuat kartu ajakan atau ringkasan hasil Verifikasi Brand tepat di bawah kartu hasil.
Gambar dapat diperbesar (tutup dengan `Esc`), kode HEX dapat disalin dengan satu klik, dan tab dapat dipindah dengan tombol panah.

1. Klik **Mulai Proyek**, wawancarai klien secara langsung (tatap muka atau daring), lalu isi formulir **Catat Wawancara Klien**:
   cara wawancara, nama pewawancara, nama usaha, bidang, dan produk; target pelanggan, gaya, dan warna yang dihindari boleh
   dikosongkan. Bila klien belum punya nama, tentukan bersama saat wawancara (boleh nama sementara). Klik **Simpan hasil
   wawancara** untuk melihat **Ringkasan Wawancara Klien**. Isian opsional yang kosong ditandai “Tidak dicatat”.
   Ringkasan tetap tersedia di tab **Beranda Proyek** setelah proyek selesai, terpisah dari **Strategi Brand dari AI**.
   Begitu hasil wawancara disimpan, agent AI langsung menyusun strategi dan logo. Nama juga dapat langsung diperiksa
   (langkah 6) tanpa menunggu logo.
2. Tinjau strategi (positioning, karakter, tagline, gaya bahasa, empat arah desain, palet, dan font), lalu bandingkan
   empat konsep logo. Tiap kartu konsep menampilkan **gagasannya** beserta objek, susunan, dan lencananya. Buka **Prompt
   gambar** untuk melihat prompt tiap arah. Dengan model nyata, kartu **Orchestrator
   Agent** menampilkan arahan yang ia tulis untuk tim, rekomendasi konsepnya, dan hasil tinjauan visual tiap logo.
3. Minta revisi pada konsep mana pun (mis. "lebih modern", "warna lebih hangat"), atau klik **Pilih konsep ini**. Dengan
   model nyata Anda juga bisa menulis bebas di kartu Orchestrator ("saya pilih yang kedua", "yang pertama dibuat lebih
   sederhana", atau pertanyaan seperti "apa beda keempatnya?"); Orchestrator memilih, merevisi, atau menjawab.
4. Logo Designer melengkapi varian ikon dan hitam-putih lalu memeriksa hasilnya. Bila pemeriksaan gagal, revisi, pilih
   konsep lain, atau lanjutkan dengan risiko sendiri.
5. Modul Export, Mockup, dan Guideline berjalan otomatis. Setelah selesai, unduh **paket ZIP** atau buka **panduan PDF**.
6. Jalankan **cek nama**, fitur utama Kawan Brand (kartunya muncul sejak wawancara disimpan; dapat dibuka dari kolom ketiga
   Beranda, tahap kelima proyek, tab **Verifikasi Brand**, atau kartu ajakan pada Beranda Proyek): klik **Jalankan agen verifikasi**.
   Bila nama sudah dipakai, beri tahu klien dan simpan nama baru lewat **Ganti nama brand**; bila aman, ajukan merek ke DJKI dan
   catat nomor permohonannya. Laporan PDF-nya dapat dibuka atau diunduh (rincian di bagian [Cek nama dan pendaftaran merek](#cek-nama-dan-pendaftaran-merek)).
   Di bawahnya ada panduan mencari nama di PDKI, termasuk kelas Nice yang disarankan (juga ada di halaman terakhir panduan PDF).
7. Bila satu langkah gagal, klik **Coba lagi**. Langkah yang sudah berhasil tidak diulang.

Contoh permintaan revisi pada mode mock: `lebih modern`, `lebih sederhana`, `lebih mewah`, `lebih ceria`,
`warna lebih hangat`, `warna lebih sejuk`, `lebih cerah`, `lebih gelap`, `ikon lebih besar`,
`tata letak horizontal`, `pakai segel`, `bentuk label memanjang`, `hanya huruf tipografi`, `pakai pita`, `bentuk blok`,
`simbol diapit nama`, `pakai papan nama`, `nama dua tingkat`, `tanpa lencana`,
`pakai lencana perisai`, `lencana segi lima`, `lencana belah ketupat`, `lencana bergerigi`, `pakai huruf kapital`,
`ganti simbol jadi daun` (cangkir, buku, bintang, gunung,
ombak, mangkuk, rumah, tetesan, heksagon, inisial). Dengan model teks nyata, tulis bebas, termasuk mengganti bentuk
simbol, misalnya `ganti ikonnya jadi kapal layar` atau `ikannya dibuat lebih sederhana`.

## Cek nama dan pendaftaran merek

Fitur utama Kawan Brand: memastikan nama brand **belum dipakai** sebelum didaftarkan, lalu mencatat pendaftarannya ke DJKI.
Semua hasil agent AI ikut diperiksa keabsahannya (**legit**) dalam laporan PDF yang sama. Cek nama boleh dijalankan ulang
sesering perlu.

**Keputusan nama untuk klien**

| Keputusan | Kapan | Yang ditampilkan |
|---|---|---|
| **Harus diganti** | Ada temuan berat pada nama: sudah dipakai (PDKI, WIPO, atau mesin pencari dicatat "sudah dipakai", atau sama dengan merek terkenal) atau tidak dapat didaftarkan (mis. hanya berisi kata umum) | Alasan, **pesan untuk klien** yang dapat disalin, dan formulir **Ganti nama brand**. Pendaftaran ditolak sampai nama diganti |
| **Belum pasti** | Tidak ada temuan berat, tetapi cek PDKI belum dicatat | Permintaan melengkapi cek PDKI, karena PDKI adalah sumber resmi merek terdaftar |
| **Aman** | Tidak ada temuan berat dan cek PDKI sudah dicatat | Nama **dapat langsung didaftarkan**: formulir pendaftaran DJKI |

Domain yang sudah terdaftar tidak membuat nama harus diganti (domain bukan merek), tetapi tetap tercantum sebagai temuan.

**Ganti nama brand.** Nama baru langsung dipakai pada profil. Cek manual, hasil, dan laporan untuk nama lama dihapus (nama lama
tersimpan sebagai riwayat), dan karena logo memuat nama brand, strategi serta konsep logo dibuat ulang dengan nama baru tanpa
mengurangi jatah ulangi langkah. Nama tidak dapat diganti dari aplikasi setelah merek diajukan atau terdaftar di DJKI.

**Pendaftaran merek.** DJKI tidak menyediakan API dan pemohonnya klien sendiri, jadi konsultan mengajukan merek di
[merek.dgip.go.id](https://merek.dgip.go.id) dengan data klien, lalu mencatat di aplikasi: jenis pemohon (UMK atau umum),
kelas Nice (terisi perkiraan dari bidang usaha), dan nomor permohonan.
Setelah DJKI memutuskan (biasanya 12 sampai 18 bulan), konsultan mencatat **Terdaftar** atau **Ditolak**; merek yang ditolak
membuka kembali formulir ganti nama.

**Cara kerja**

1. Kartu **Cek nama dan pendaftaran merek** muncul sejak hasil wawancara disimpan: di Studio, di halaman penjelasan yang dibuka
   dari kolom ketiga Beranda, dan setelah proyek selesai juga di tab **Verifikasi Brand** serta kartu ajakan pada Beranda Proyek.
   Sebelum konsep dipilih hasilnya berupa *verifikasi awal*; setelah paket selesai, pemeriksaan font, keunikan ikon, dan sidik
   berkas ikut lengkap. Keputusan nama tidak menunggu logo dan tetap berlaku walau konsep logo berubah.
2. Klik **Jalankan agen verifikasi**. Tanpa kunci API atau isian per kanal, agen mencari nama usaha melalui
   [indeks arsip web Arquivo.pt](https://arquivo.pt/textsearch/api-docs/v3), mencari arsip URL akun Instagram dan halaman
   di situs WIPO/PDKI, serta mengecek profil publik melalui [TikTok oEmbed](https://developers.tiktok.com/docs/en/embed-creator-profiles).
   Ini bukan pencarian Google langsung atau akses langsung ke register merek. Bukti positif ditautkan; sumber yang tidak dapat
   mengonfirmasi status terkini ditandai **Belum terverifikasi**. Bukti dari konsultan tetap bisa ditambahkan secara opsional.
3. Agen menyimpan hasil dan laporan PDF dengan namanya sendiri. Hasilnya: **keputusan nama** (harus diganti, belum pasti,
   atau aman), status keseluruhan (*Lulus*, *Lulus dengan
   catatan*, atau *Perlu perbaikan*), jumlah pemeriksaan, langkah berikutnya, dan **laporan PDF**
   (`verifikasi/laporan_verifikasi.pdf`) yang ikut masuk paket ZIP selama masih berlaku.
4. Bila nama, konsep terpilih, tahap proyek, atau catatan manual berubah, hasil ditandai **usang**: laporan tidak lagi masuk ZIP
   sampai verifikasi dijalankan ulang.
5. Nama harus diganti: salin pesan untuk klien, tetapkan nama baru bersama klien, simpan lewat **Ganti nama brand**, lalu ulangi
   cek nama. Nama aman: ajukan merek ke DJKI lalu catat lewat **Catat merek sudah diajukan**.

**Yang diperiksa**

| Kelompok | Pemeriksaan | Cara |
|---|---|---|
| Nama | Ketersediaan domain `.com` dan `.id` (utama), `.co.id`, `.my.id`, `.net`, serta varian bertanda hubung | RDAP resmi Verisign dan PANDI: 404 berarti bebas, 200 berarti terdaftar (beserta tanggal daftar), selain itu "tidak terjawab" |
| Nama | Daya pembeda: kata umum (jenis usaha atau barang) dan kata yang sangat lazim pada nama usaha | Aturan dan daftar kata lokal |
| Nama | Kemiripan dengan merek terkenal (sama, memuat, atau mirip) | Daftar bawaan 267 merek; bukan pangkalan data merek |
| Nama | Kata yang menyiratkan izin atau status (bank, asuransi, halal, BPOM, lambang negara, dan sejenisnya) | Daftar kata lokal |
| Nama | Pencarian web, Instagram, TikTok, WIPO, dan PDKI | Arsip web terbatas, TikTok oEmbed untuk profil publik, dan bukti manual opsional. Tidak menemukan bukti bukan berarti nama bebas |
| Hasil AI | Lisensi font logo (SIL OFL yang disertakan atau font sistem) dan font rekomendasi panduan (Google Fonts) | Berkas lisensi yang ikut aplikasi |
| Hasil AI | Keunikan ikon dibanding logo klien lain di studio ini | Sidik visual 64 bit (dHash) dan jarak antarikon |
| Hasil AI | Klaim pada teks AI yang lazim membutuhkan bukti ("terbaik", "dijamin", "100%", "halal", "tanpa pengawet", dan sejenisnya) | Pola kata pada positioning, tagline, cerita merek, contoh kalimat, dan bio |
| Hasil AI | Pemeriksaan teknis logo dan asal pembuatan (aturan lokal, model bahasa, atau gambar dari model gambar) | Hasil pemeriksaan Logo Designer dan mode proyek |
| Hasil AI | Sidik berkas SHA-256 untuk logo utama dan panduan | Agar klien dapat memastikan berkas yang diterima sama dengan yang diperiksa |

**Penilaian.** *Perlu perbaikan* bila ada satu pemeriksaan gagal (mis. kedua domain utama sudah terdaftar, nama hanya berisi
kata umum, nama sama dengan merek terkenal, atau font tanpa lisensi). *Lulus dengan catatan* bila ada catatan atau cek manual
yang belum diisi. *Lulus* bila semuanya beres. Nama akun Instagram atau TikTok yang sudah dipakai hanya menjadi catatan,
karena cukup diganti nama akunnya.

**Penting.** Hasilnya **pemeriksaan awal otomatis, bukan nasihat hukum**. "Tidak ditemukan" tidak berarti nama aman, dan
keputusan pendaftaran merek ada pada DJKI. Hasil hanya berlaku pada tanggal pemeriksaan karena domain, akun, dan merek dapat
berubah kapan saja.

## Pemantauan alur kerja

Menu **Agent** di bilah atas membuka **halaman tersendiri** di `http://127.0.0.1:8000/agent` (alamat lama `/#alur-kerja` dan
`#kantor` dialihkan ke sana) yang memantau seluruh langkah proyek dalam satu daftar. Menu **Studio** membawa Anda kembali ke
halaman kerja biasa (`/`), dan halaman **Verifikasi Brand** (`/#verifikasi`) dibuka dari Beranda atau proyek. Berpindah halaman
tetap membuka proyek yang sama (diingat peramban). Datanya tetap berasal dari status langkah dan jejak peristiwa.

### Kantor virtual 3D

Halaman Agent menampilkan kantor tiga dimensi selebar layar yang bisa dijelajahi seperti game. Adegan hanya membaca status yang
sama dengan daftar di bawahnya; ia tidak memanggil API sendiri.

- **Delapan ruangan, satu untuk setiap karakter**, masing-masing dengan lantai, warna, papan nama di atas pintu, dan perabot
  sendiri: Ruang Konsultasi (sofa), Ruang Strategi (papan tulis dan meja rapat), Studio Desain (kanvas dan cat), Ruang Produksi
  (rak server berkedip), Studio Foto (lampu studio dan tripod), Perpustakaan (rak buku), Ruang Verifikasi (loker dan brankas),
  serta Ruang Kendali (layar pemantau). Ruangan terhubung lewat koridor di tengah dengan panah lime sebagai jalur alur kerja.
- **Delapan karakter**: Konsultan dan Guideline berupa manusia, sisanya robot dengan aksesori berbeda. Orchestrator membawa
  **paket brand** dari ruangan langkah sebelumnya ke ruangan langkah yang sedang berjalan; karakter lain berjalan-jalan di
  ruangannya, mengetik saat bekerja, bersorak saat selesai, dan melambai saat menunggu Anda. Cincin di lantai berwarna sesuai status.
- **Semua karakter bisa digerakkan.** Pilih karakter lewat daftar di kanan atas, tombol **1** sampai **8**, atau klik karakternya;
  karakter yang dikendalikan berlabel "Anda" dengan cincin lime. Jalan dengan **W A S D** atau tombol panah (**Shift** untuk lari),
  atau klik lantai untuk berjalan ke sana dan klik meja untuk memilihnya. Karakter yang dilepas berjalan pulang ke ruangannya.
  **E** (atau tombol yang muncul di dekat meja) berinteraksi. Seret untuk memutar kamera, putar roda untuk zoom, dan tombol
  **Ikuti** atau **Atas** (juga **C**) mengganti kamera. Tombol **Layar penuh** (atau **F**) memperbesar kantor 3D memenuhi
  layar; tekan lagi, **F**, atau **Esc** untuk keluar. Pada layar sentuh ada tuas di pojok kanan bawah.
- **Tugas Anda** ditandai tanda seru amber di mejanya. E di sana membuka Studio (mengisi wawancara, memilih konsep, atau meninjau
  pemeriksaan) atau **Verifikasi Brand**; bila belum ada proyek, E di meja Konsultan membuat proyek baru. Di dekat meja lain, E
  membuka kartu ringkas (tugas, status, dan pesan terakhir) dengan tombol **Detail lengkap** yang menampilkan panel rinciannya.
- Tombol **Gerak** menyalakan atau mematikan gerak karakter dan animasi adegan; pilihannya diingat di peramban. Adegan sengaja
  tidak mengikuti pengaturan *reduce motion* sistem karena fitur ini memang berupa permainan, jadi matikan lewat **Gerak**
  bila Anda tidak ingin ada gerakan. Putar ulang juga berlaku di adegan: karakter berhenti berkeliling dan paket berpindah
  mengikuti peristiwa yang diputar.

Three.js (versi 0.187, lisensi MIT) disertakan di `app/api/static/vendor/three.min.js`, hanya bagian yang dipakai (sekitar
0,5 MB), dan baru diunduh peramban saat tampilan Agent dibuka. Tidak ada CDN karena kebijakan keamanan halaman hanya
mengizinkan berkas dari server sendiri. Bila WebGL tidak tersedia, adegan diganti pesan singkat dan daftar langkah tetap
berfungsi. Membuat ulang bundel (perlu Node.js; daftar bagian yang diekspor ada di `vendor/three-subset.entry.js.txt`):

```powershell
npm pack three@0.187.0; tar -xf three-0.187.0.tgz      # menghasilkan folder package
Copy-Item app\api\static\vendor\three-subset.entry.js.txt three-subset.js
npx esbuild three-subset.js --bundle --format=esm --minify --target=es2020 --legal-comments=none --outfile=three.min.js
```

Bila `office3d.js` memakai nama `THREE.*` baru, tambahkan namanya ke berkas masukan itu sebelum membundel.

### Daftar langkah

Daftar memuat delapan langkah sesuai urutan kerja, masing-masing dengan jenisnya (AI, Manusia, atau Kode), pesan terakhir, dan
status:

| Langkah | Jenis | Keterangan |
|---|---|---|
| Orchestrator | Agent AI | Mengatur alur; berstatus "Mengawasi" saat tidak ada pekerjaan |
| Konsultan | Manusia, bukan AI | Mencatat hasil wawancara langsung; "Menunggu Anda" sampai hasilnya disimpan |
| Brand Strategist | Agent AI | Strategi, arah desain, palet, dan font |
| Logo Designer | Agent AI | "Menunggu Anda" saat konsep menunggu dipilih atau direvisi |
| Export | Modul kode | SVG, PNG, favicon, dan foto profil |
| Mockup | Modul kode | Empat mockup |
| Guideline | Modul kode | Panduan brand PDF |
| Verifikasi Brand | Modul kode, fitur utama | Statusnya dibaca dari catatan verifikasi proyek, bukan dari langkah backend: menunggu (konsep logo belum ada), menunggu Anda (belum dijalankan atau hasil usang), atau selesai (hasil masih berlaku) |

**Status langsung.** Selama agent bekerja, antarmuka membaca status proyek sekitar setiap 0,8 detik, sehingga daftar
berubah tanpa memuat ulang halaman. Setiap langkah ditandai:

| Status | Penanda |
|---|---|
| Bekerja | Lime dengan garis hitam, langkah sedang berjalan |
| Selesai | Hijau |
| Menunggu Anda | Amber. Terjadi di gerbang keputusan: wawancara, memilih konsep, hasil pemeriksaan gagal, atau Verifikasi Brand yang belum dijalankan |
| Menunggu giliran | Abu-abu |
| Gagal | Merah |

Bilah kemajuan menghitung langkah yang selesai (mis. "7 dari 8 langkah selesai"). Kartu **Tugas Anda** menjelaskan keputusan
yang sedang ditunggu, dengan tombol langsung ke Studio, atau ke **Verifikasi Brand** setelah paket brand selesai. Klik satu
langkah untuk melihat tugas, keluaran, pesan terakhir, hasil pada proyek (profil, tagline, konsep terpilih, palet, mockup,
tautan PDF, hasil verifikasi, dan sebagainya), serta riwayat kerjanya. Panel **Aktivitas** memuat 14 peristiwa terakhir dari
jejak agent; cek manual dan hasil Verifikasi Brand tercatat atas nama langkah Verifikasi Brand.

**Putar ulang** menyusun kembali jalannya proyek dari jejak peristiwa dengan kecepatan 1x, 2x, atau 4x, dan dapat dihentikan
kapan saja; status tiap langkah berubah satu per satu mengikuti peristiwa.

Dengan model nyata, jejak juga menampilkan kerja AI: Orchestrator "menilai profil dan memberi arahan ke tim", "menafsirkan
pesan klien", dan menulis pesan penutup; Brand Strategist menulis teks panduan; dan Logo Designer meninjau tiap logo
("meninjau logo k2: 8/10"). Detail Orchestrator memuat pesan terakhirnya ke klien dan ringkasan arahan, sedangkan detail Logo
Designer memuat skor tinjauan setiap konsep.

Aksesibilitas: setiap langkah adalah tombol yang dapat dijangkau dengan keyboard dan memiliki label status, perubahan status
diumumkan lewat region `aria-live`, dan pengguna dengan pengaturan *reduce motion* melihat daftar tanpa animasi (kantor 3D
mengikuti tombol **Gerak**, lihat di atas). Adegan 3D dapat difokuskan dengan Tab dan dijalankan penuh dengan keyboard; informasi yang
sama selalu tersedia di daftar langkah. Pada
layar sempit, daftar langkah dan panel samping disusun ke bawah.

Bila Anda memuat ulang halaman saat agent masih bekerja, halaman melanjutkan pemantauan dan otomatis berganti ke hasil
akhir. Bila server dimatikan di tengah proses, saat dinyalakan kembali langkah yang terputus ditandai **gagal** dan
dapat dilanjutkan dengan **Coba lagi**.

### Kantor agent: kendali dan transparansi

Halaman Agent tidak hanya memantau. Semua kendali memakai aturan Orchestrator yang sama (satu operasi per proyek, kuota, dan
gerbang keputusan klien), jadi tidak ada jalan pintas yang melewati validasi.

- **Hentikan proses.** Selama status *Diproses*, kartu **Tugas Anda**, meja yang sedang bekerja di adegan 3D, dan detail langkah
  menampilkan **Hentikan proses**. Langkah yang sedang berjalan berhenti sebelum panggilan AI (teks atau gambar) berikutnya, dan
  langkah sesudahnya tidak dimulai. Proyek lalu berstatus *Perlu tindakan* dengan pesan "Dihentikan oleh konsultan", dan
  **Coba lagi** melanjutkan dari langkah itu. Panggilan model yang sudah terkirim tetap ditunggu sampai selesai.
- **Ulangi langkah.** Brand Strategist, Logo Designer, Export, Mockup, dan Guideline dapat diulang setelah pernah dijalankan.
  Mengulang Brand Strategist membuat ulang strategi dan keempat konsep; mengulang Logo Designer membuat ulang keempat konsep.
  Keduanya menghapus konsep terpilih dan paket brand, lalu kembali ke gerbang **memilih konsep**, dan dibatasi `MAX_RERUNS`
  (bawaan 3) per proyek karena memakai AI. Mengulang modul (Export, Mockup, Guideline) hanya membuat ulang berkas modul itu
  dan tidak memakai kuota. Hasil Verifikasi Brand yang sudah ada otomatis menjadi usang bila konsepnya berubah.
- **Catatan konsultan.** Detail Brand Strategist dan Logo Designer memuat formulir catatan (maks. 300 karakter), misalnya
  "hindari ikon cangkir". Catatan disambungkan ke arahan Orchestrator untuk agent itu dan dibaca model setiap kali langkahnya
  dikerjakan; centang **Langsung ulangi** untuk mengulang langkahnya saat itu juga. Pada mode mock catatan hanya disimpan dan
  tampil di percakapan tim.
- **Pikiran AI.** Setiap panggilan model dicatat sebagai `ai_mulai` dan `ai_selesai` atas nama agent pemanggilnya (termasuk
  panggilan paralel Logo Designer), lengkap dengan tugas ("menggambar simbol logo"), durasi, dan cuplikan hasil yang dapat
  dibaca (kalimat saja, tanpa data bentuk). Kartu **Pikiran AI** menampilkan siapa yang sedang berpikir beserta penghitung
  detiknya, dan di adegan muncul gelembung lime "Berpikir: ..." lalu cuplikan hasilnya yang diketik. Ini bukan streaming
  token: model tetap menjawab sekaligus, dan cuplikan diambil dari jawaban yang sudah divalidasi.
- **Percakapan tim.** Setiap kali pekerjaan berpindah, pengirim mencatat pesan serah terima (`serah_terima`): Konsultan ke
  Orchestrator (hasil wawancara), Orchestrator ke Brand Strategist (arahan), Brand Strategist ke Logo Designer (ringkasan
  strategi dan font), Orchestrator ke Logo Designer (konsep pilihan klien atau permintaan revisi), dan seterusnya sampai
  Orchestrator mengabarkan paket selesai ke Konsultan. Pesan tampil di kartu **Percakapan tim** dan sebagai gelembung putih di
  adegan selama beberapa detik.
- **Kinerja tim.** Tabel per anggota tim: jumlah panggilan AI, waktu berpikir, waktu kerja langkah, kegagalan (termasuk yang
  dihentikan), dan skor tinjauan logo rata-rata, ditambah pemakaian kuota revisi, ulangi langkah, dan model gambar. Pada
  Copilot satu panggilan memakai satu permintaan premium dikali pengali model; proyek lama yang dibuat sebelum fitur ini tidak
  punya catatan panggilan AI.
- **Papan proyek.** Semua proyek dengan kemajuan, agent yang sedang bekerja, dan tanda **Menunggu Anda**; klik untuk membuka.
  Daftar dibaca ulang setiap 4 detik, jadi proyek yang dijalankan dari tab lain ikut terlihat.
- **Notifikasi.** Tombol **Nyalakan notifikasi** (diingat peramban) menyalakan bunyi singkat dan notifikasi peramban saat proyek
  selesai diproses dan kini menunggu Anda, gagal, atau selesai. Notifikasi peramban hanya muncul bila tab tidak sedang dilihat;
  judul tab diberi tanda `(!)`. Proyek lain selalu diberi tahu lewat pesan di layar.
- **Tautan pantau klien.** Kartu **Tugas Anda** membuat tautan `/pantau/{token}` (token acak, dapat dicabut). Halaman itu hanya
  baca: kantor 2D, kemajuan, percakapan tim, pesan Orchestrator untuk klien, serta gambar konsep dan mockup. Tidak ada profil
  mentah, catatan konsultan, tombol tindakan, atau unduhan. Karena aplikasi hanya mendengarkan alamat lokal, tautan ini
  terbuka di komputer yang sama (misalnya ditampilkan ke klien saat bertemu atau di layar kedua); untuk dibuka dari perangkat
  lain aplikasi harus dipasang di balik reverse proxy beraturan akses.
- **Tampilan ringan 2D.** Tombol **Tampilan ringan** mengganti kantor 3D dengan delapan kartu ruangan (status, gelembung, dan
  tanda tugas) yang tidak memerlukan WebGL; pilihannya diingat peramban. Bila WebGL tidak tersedia, tampilan ini dipakai otomatis.

## Daftar agent dan modul

| # | Nama | Jenis | Tugas | Keluaran utama |
|---|---|---|---|---|
| 0 | Orchestrator | Agent AI | Menerima permintaan klien dan membuka proyek, meninjau profil lalu menulis arahan untuk tim (atau bertanya ulang ke klien), membagi tugas sesuai urutan, merekomendasikan konsep, menafsirkan pesan bebas klien (pilih, revisi, atau jawab), menyimpan data proyek, membatasi pemakaian per proyek, dan mengirim paket akhir dengan pesan penutup | Data proyek JSON bersama, arahan, pesan ke klien, paket brand |
| 1 | Interview | Agent AI | Menyapa klien lalu mewawancarai dengan cepat (cukup satu pesan): nama usaha (ditulis klien atau diusulkan: 5 usulan per putaran), bidang, dan produk sebagai data wajib, serta target pasar, gaya, dan warna yang dihindari bila klien menyebutnya; menanyakan sekaligus semua data wajib yang kurang, lalu merangkum jawaban | Profil brand |
| 2 | Brand Strategist | Agent AI | Menyusun positioning dan karakter, 3 tagline, gaya bahasa, 4 arah desain logo, palet 5 warna, dan 2 font; setelah konsep dipilih, menulis isi panduan brand untuk logo itu | Strategi, arah desain, palet, font, teks panduan |
| 3 | Logo Designer | Agent AI | Merancang 4 konsep logo yang berbeda (objek, susunan, lencana, skema warna), membuat logonya, meninjau tampilannya (Art Director) dan memperbaiki yang cacat, membuat versi ikon saja dan hitam-putih, menangani revisi (maks. 3 kali), serta mengecek ejaan dan keterbacaan logo | Rancangan konsep, konsep, tinjauan, varian, laporan pemeriksaan |
| 4 | Export | Modul kode | Mengubah logo ke berbagai format | SVG, PNG transparan, favicon, foto profil |
| 5 | Mockup | Modul kode | Merender logo secara realistis pada media yang sesuai jenis usaha (mis. kotak kue dan tas belanja, kaos dan cup, pouch, atau neon box), postingan Instagram (di layar ponsel), dan kartu nama | 4 mockup |
| 6 | Guideline | Modul kode | Menyusun panduan brand (teks dari Brand Strategist) dan menyertakan tautan PDKI untuk cek merek | PDF 9 halaman atau lebih |

Nomor di atas sama dengan nomor langkah di Alur kerja, yang menambahkan Verifikasi Brand sebagai langkah ke-7. Dengan model nyata, **keempat agent
memakai model bahasa**; bagian yang tetap dikerjakan kode adalah yang memang harus pasti: memvalidasi dan membersihkan
keluaran model, menggambar logo dari bentuk yang dirancang model (huruf, tata letak, dan lencana), membatasi kuota,
menjalankan urutan langkah, serta tiga modul Export, Mockup, dan Guideline. Model gambar (bila `IMAGE_MODE` aktif) hanya
dipakai oleh Logo Designer. Pada **mode mock**, Orchestrator dan Interview berjalan sebagai alur dan aturan lokal yang
deterministik.

## Mode mock dan mode model nyata

Tanpa konfigurasi apa pun aplikasi berjalan dalam **mode mock** yang deterministik dan offline:

| Aspek | Mode mock (bawaan) | Mode model nyata |
|---|---|---|
| Wawancara | 3 pertanyaan tetap (nama usaha, bidang, produk) yang juga menguraikan pesan gabungan dengan aturan sederhana; jawaban divalidasi aturan; nama usaha ditulis klien atau diusulkan aturan sederhana (5 nama per putaran) | Percakapan oleh Interview Agent yang membaca seluruh pesan (maks. 5 giliran, biasanya 1 sampai 2); isian tetap divalidasi kode; nama diusulkan AI dan hanya sah bila klien memilih atau menulisnya |
| Orchestrator | Aturan lokal; tanpa arahan atau pesan | Model menulis arahan untuk tim, rekomendasi, jawaban atas pesan klien, dan pesan penutup |
| Teks (strategi, arah desain, revisi) | Aturan dan basis pengetahuan industri lokal | GitHub Copilot melalui `LLM_MODE=copilot`, atau model kompatibel OpenAI melalui `LLM_MODE=openai_compatible` |
| Rancangan konsep logo | Aturan lokal: motif pustaka, susunan, lencana, dan skema yang berbeda untuk tiap konsep, diambil dari kolam pilihan yang diputar menurut nama usaha | Satu panggilan model merancang objek (digali dari makna nama, bukan klise bidang), gagasan, susunan, lencana, dan skema keempat konsep; model memilih dari tiga pilihan tampilan per arah yang sudah dibedakan untuk merek itu; kode memeriksa keragamannya, meminta perbaikan sekali bila ada yang kembar, lalu mengganti objek yang masih bentrok |
| Logo | Dibuat dari kode: 11 motif, 10 susunan, 11 lencana, 5 skema warna, jarak huruf lebar, SVG vektor sejati | **Komposisi bebas** (`LOGO_FREE=1`, bawaan): model teks (mis. Copilot) merancang seluruh logo, yaitu simbol, susunan, ukuran, dan font nama, tanpa templat lencana atau tata letak; kode hanya memvalidasi, menyesuaikan ukuran teks, dan memotong kanvas. Dengan `LOGO_PRO=1` (bawaan), nama disusun ulang kode dengan huruf profesional dan proporsi tipografi tetap, lalu Art Director menilai dengan rubrik studio identitas. Dengan `LOGO_FREE=0`, hanya simbol yang dirancang model, sedangkan huruf, susunan, dan lencana disusun kode. Atau gambar dari model gambar kompatibel OpenAI melalui `IMAGE_MODE=openai_compatible` |
| Tinjauan logo | Tidak ada | Art Director melihat gambar tiap logo, menilainya, dan memperbaiki yang cacat (`LOGO_REVIEW`) |
| Revisi | Kata kunci Indonesia dipetakan ke penyesuaian desain | Model mengubah revisi menjadi penyesuaian JSON atau prompt baru |
| Isi panduan PDF | Kalimat standar dari modul | Ditulis Brand Strategist untuk merek dan logo yang dipilih |
| Pemeriksaan ejaan logo | Otomatis (teks logo dibandingkan dengan nama) | Ditandai **periksa manual** karena model gambar sering salah eja |

Model bahasa dan model gambar diatur **terpisah**, sehingga keduanya dapat dikombinasikan.

### Memakai akun GitHub Copilot

Mode ini memakai [GitHub Copilot SDK](https://github.com/github/copilot-sdk) resmi (paket `github-copilot-sdk`). Paket sudah
ikut terpasang oleh `uv run`; tanpa uv, pasang dengan `pip install -e ".[copilot]"`. GitHub Models (API lama yang memakai
token GitHub) sudah dihentikan pada 30 Juli 2026, jadi Copilot SDK adalah jalur resmi untuk memakai akun GitHub Anda.

**Yang dikerjakan Copilot:** semua keputusan dan tulisan keempat agent. **Interview Agent** mewawancarai Anda lewat
percakapan; **Orchestrator** menilai profil, menulis arahan untuk tim, merekomendasikan konsep, menanggapi pesan bebas
Anda, dan menulis pesan penutup (ia melihat gambar keempat logo, jadi uraiannya sesuai tampilan sebenarnya); **Brand
Strategist** menulis strategi (positioning, nilai, karakter, tagline, gaya bahasa,
empat arah desain, serta **pilihan palet 4 warna dan font**) dan isi panduan brand; **Logo Designer** **merancang simbol
logo** untuk tiap arah desain, **meninjau gambarnya** sebagai Art Director, dan menerjemahkan permintaan revisi berbahasa
bebas. Yang tetap dikerjakan kode: validasi keluaran model, penggambaran logo, kuota, urutan langkah, serta modul Export,
Mockup, dan Guideline. Palet dari Copilot tetap divalidasi kode: HEX yang salah diabaikan, warna yang Anda hindari
digeser, dan warna utama dijaga terbaca di atas latar putih.

**Simbol logo dirancang Copilot.** Copilot sendiri punya pembuatan gambar (model GPT Image 2.5 Flare, pratinjau sejak 28 Oktober 2026),
tetapi **aplikasi ini belum memakainya**: akses ditentukan paket dan kebijakan model akun. Pada akun yang diuji (Copilot Business
lewat organisasi) runtime melaporkan model gambar `unavailable`, sehingga sesi tidak memiliki alat gambar dan Copilot tidak menghasilkan
gambar raster. Periksa akun Anda tanpa biaya dengan `uv run scripts\cek_model_gambar.py` (kode keluar 0 = tersedia, 2 = tidak tersedia;
dijalankan di lingkungan terpisah, jadi aplikasi tidak berubah). Skrip itu membaca `.env` seperti aplikasi dan hanya mencetak nama
variabel kunci dan jenis login, bukan nilainya. Kuota "tanpa batas" pada chat tidak memengaruhi akses gambar. Token GitHub juga tidak
dapat dipakai sebagai `IMAGE_API_KEY` untuk API gambar penyedia lain (mis. OpenAI): kuncinya harus dari penyedia itu. Sebagai gantinya Copilot **menggambar simbol sebagai bentuk
vektor**: daftar paling banyak 16 bentuk (path, lingkaran, elips, persegi) dengan peran `main`, `sub`, dan `cut`. Kode
memvalidasi dan menggambarnya ke dalam lencana, warna, dan font gaya yang dipilih, sehingga logo tetap vektor sejati dan dapat
diekspor, dijadikan mockup, dan dimasukkan ke panduan. Yang tetap disusun kode: huruf nama usaha, susunan, lencana, dan palet.

- **Empat konsep yang berbeda.** Sebelum menggambar, Logo Designer membuat **rancangan konsep** dalam satu panggilan: tiap arah
  desain mendapat objek sendiri (mis. cangkir beruap, biji kopi, gunung berkabut, burung hantu), gagasan, susunan, lencana, dan
  skema warna. Model diminta menggali makna nama usaha dan menghindari objek klise bidangnya (paling banyak satu konsep boleh
  memakai objek lazim, itu pun dengan sentuhan khas). Susunan, lencana, dan skema dipilih dari tiga pilihan tampilan per arah
  yang diputar menurut nama usaha, sehingga merek berbeda mendapat kerangka logo berbeda. Tiap panggilan simbol hanya
  menggambar objek konsepnya dan diberi tahu objek ketiga konsep lain agar tidak
  menirunya; paling banyak satu konsep berupa monogram (huruf awal nama, bertanda **Huruf awal**), yang digambar kode tanpa
  panggilan simbol. Kode lalu memeriksa: kategori objek tidak boleh sama, susunan tidak boleh sama (susunan yang membagi nama
  menurut kata hanya untuk nama dua kata atau lebih), lencana disebar, dan skema warna
  minimal tiga macam. Bila ada konsep yang kembar, model diminta memperbaiki sekali; yang masih bentrok diganti objek pustaka
  berkategori lain. Bila rancangan model gagal total, dipakai rancangan aturan, sehingga keempat konsep tetap berbeda.
- **Aman.** Hanya angka dan perintah path `M L H V C S Q T A Z` yang diterima; teks SVG mentah dari model tidak pernah
  disimpan atau ditampilkan. Simbol yang tidak dapat digambar ditolak dan diminta ulang (hingga 3 percobaan).
- **Cadangan.** Bila perancangan satu simbol gagal, arah desain itu memakai motif pustakanya sendiri (kartu konsep bertanda
  **Simbol pustaka**, bukan **Simbol AI**). Bila keempatnya gagal, langkah Logo Designer ditandai gagal dengan pesan jelas dan
  dapat diulang dengan **Coba lagi** (rancangan konsep dibuat lagi pada percobaan berikutnya).
- **Revisi.** Permintaan warna, font, susunan, lencana, atau ukuran tidak mengubah simbol. Permintaan yang mengubah bentuk
  ("ganti ikonnya jadi kapal layar") membuat Copilot menggambar ulang simbol itu dengan simbol lama sebagai acuan; konsep
  lain tidak berubah. Keterangan konsep (susunan, lencana, gagasan) ikut diperbarui mengikuti revisi.
- **Tinjauan visual.** Setelah digambar, Copilot menerima gambar PNG tiap logo dan menilainya: skor 1 sampai 10, apakah
  sesuai arahan, apakah rapi, masalah, dan saran. Logo bercacat (skor 6 ke bawah, tidak sesuai, atau tidak rapi) digambar
  ulang dengan dua cara paralel (perbaikan dan penyederhanaan); hasil baru dipakai hanya bila lebih baik dari yang asli.
  Kartu konsep menampilkan skor dan catatannya. Konsep dari pustaka bentuk dan hasil revisi tidak ditinjau, dan kegagalan
  tinjauan tidak membatalkan proyek. Skor model cukup ketat dan tidak semua cacat dapat diperbaiki, jadi tetap periksa
  sendiri. Matikan dengan `LOGO_REVIEW=0` untuk menghemat panggilan.
- **Mutu.** Hasilnya piktogram vektor sederhana, bukan ilustrasi fotografis, dan mutunya bervariasi antarpercobaan
  (sebagian kurang rapi). Minta revisi atau jalankan ulang proyek bila belum sesuai.

**Persiapan sekali saja.** SDK mengunduh runtime Copilot (sekitar 100 MB, terverifikasi *checksum*) saat pertama dipakai, dan
unduhan ini dapat memakan beberapa menit, lebih lama daripada batas waktu satu panggilan. Unduh lebih dulu:

```powershell
uv run python -m copilot download-runtime
```

1. **Login** (pilih salah satu; keduanya tidak menampilkan token di aplikasi):
   - **Token terbatas (paling sempit).** Buat *fine-grained personal access token* di
     <https://github.com/settings/personal-access-tokens/new> dengan izin akun **Copilot Requests** (Read), lalu isi
     `COPILOT_GITHUB_TOKEN=github_pat_...` di `.env`. Token klasik (`ghp_`) tidak didukung. Jangan tempel token di chat atau Git.
   - **Login interaktif.** Dengan GitHub Copilot CLI: `copilot login --device-code`, buka <https://github.com/login/device>,
     masukkan kode yang tampil, lalu setujui. Token disimpan di penyimpanan kredensial sistem (Windows Credential Manager).
     Izin OAuth aplikasi CLI lebih luas (repositori, gist, codespace, baca organisasi) daripada token terbatas di atas.
2. **Isi `.env`.** `LLM_MODEL` kosong berarti model bawaan Copilot:

   ```dotenv
   LLM_MODE=copilot
   LLM_MODEL=claude-sonnet-5.5
   IMAGE_MODE=mock
   # COPILOT_GITHUB_TOKEN=github_pat_...   (hanya bila memakai token; hapus tanda # di awal)
   ```

3. **Periksa koneksi.** Perintah ini menampilkan akun yang login, sisa kuota, daftar model beserta harganya, dan menguji satu
   panggilan teks:

   ```powershell
   uv run python -m app.core.copilot_backend --tes
   ```

4. **Jalankan** `uv run python -m app`. Terminal mencetak `Model bahasa: copilot (...)` dan `Copilot siap dipakai`, dan
   lencana di halaman menampilkan `Teks: Copilot`. Mulai ulang aplikasi setiap kali `.env` diubah.

**Memilih model.** Daftar dan harga model mengikuti paket akun Anda; kolom harga pada perintah di atas adalah harga token
masukan/keluaran per 1 juta token (AI Credits). Contoh pilihan: model kelas menengah seperti `claude-sonnet-5.5`
(seimbang antara mutu tulisan dan kecepatan, disarankan), model kecil seperti `gpt-5.6-luna` atau `claude-haiku-5.5` (jauh lebih
murah, teks lebih sederhana), dan model besar seperti `claude-opus-5.5` (paling mutakhir tetapi lebih lambat dan mahal).
Logo dikirim ke model sebagai gambar PNG (tinjauan visual, uraian Orchestrator, dan isi panduan), jadi pilih model yang
menerima gambar; bila model pilihan Anda menolaknya, isi `LLM_VISION=0` agar tidak ada gambar yang dikirim.

**Biaya dan batas.** Penggunaan **tidak tanpa batas**: setiap panggilan memakai AI Credits paket Copilot Anda (penagihan
berbasis token), dan karena semua agent kini memakai model, satu proyek jauh lebih banyak memakai panggilan daripada versi
sebelumnya. Perkiraan per proyek:

| Tahap | Panggilan |
|---|---|
| Wawancara | 1 per giliran: biasanya 1 sampai 2, paling banyak 5 |
| Orchestrator meninjau profil | 1 (2 bila ia bertanya ulang) |
| Strategi | 1 |
| Rancangan konsep logo | 1 (2 bila ada konsep yang kembar dan model diminta memperbaiki) |
| Simbol logo | 4 (paralel) |
| Tinjauan visual | 4, ditambah 4 untuk tiap konsep bercacat (2 gambar ulang dan 2 tinjauan ulang) |
| Presentasi konsep | 1 |
| Memilih konsep: isi panduan dan pesan penutup | 2 |
| Tiap revisi (maksimal 3) | 1 sampai 3: penerjemah revisi, gambar ulang bila bentuk simbol berubah, dan penafsir pesan bila lewat pesan bebas |
| Tiap pertanyaan bebas ke Orchestrator | 1 (tidak dibatasi aplikasi) |

Proyek biasa tanpa revisi memakai sekitar **15 sampai 25 panggilan**; batas atasnya sekitar 48 (5 giliran wawancara, semua
konsep bercacat, dan 3 revisi), belum termasuk pertanyaan bebas dan pengulangan otomatis bila balasan model bukan JSON
valid. Meminta saran nama tidak menambah panggilan tersendiri (usulan ikut dalam giliran wawancara), tetapi tiap "saran lain" memakai satu
giliran. `LOGO_REVIEW=0` menghemat 4 sampai 16 panggilan. Pada pengujian dengan `claude-sonnet-5.5`: satu giliran wawancara
sekitar 2 sampai 6 detik (usulan nama sekitar 3 sampai 4 detik); giliran yang melengkapi profil, yang menjalankan peninjauan
profil, strategi, empat simbol, tinjauan visual, dan presentasi dalam satu permintaan, sekitar 50 sampai 65 detik, sehingga
dari pesan pertama sampai keempat konsep siap sekitar satu menit; jawaban atas pertanyaan bebas sekitar 4 detik; revisi lewat
pesan bebas sekitar 7 detik; dan memilih konsep sampai paket lengkap (termasuk isi panduan dan pesan penutup) sekitar 18 detik,
karena isi panduan ditulis bersamaan dengan modul Export dan Mockup. Bila kuota atau batas laju tercapai, langkah ditandai gagal dengan pesan jelas dan dapat
dilanjutkan dengan **Coba lagi**. Pemakaian dapat dipantau di pengaturan Copilot akun GitHub Anda; pencatatannya dapat
tertunda beberapa saat.

**Kecepatan.** Setiap sesi Copilot bawaannya memuat server MCP GitHub, yang menambah 3 sampai 7 detik per panggilan, dan
menutup sesi memakan 1 sampai 5 detik. Aplikasi mematikan server MCP itu dan menutup sesi di latar belakang; giliran
wawancara turun dari sekitar 14 detik menjadi sekitar 3 detik.

**Keamanan dan privasi.**

- Setiap panggilan memakai sesi baru **tanpa alat**, semua permintaan izin **ditolak**, server MCP bawaan (GitHub)
  dinonaktifkan, konfigurasi dan instruksi proyek tidak dimuat, dan folder kerjanya berupa folder sementara kosong yang
  dihapus setelah dipakai; sesi Copilot dihapus segera setelah balasan diterima (di latar belakang agar tidak menambah
  waktu tunggu, dan diselesaikan saat aplikasi berhenti). Pada pengujian dengan Copilot asli, permintaan untuk menjalankan
  perintah atau membaca berkas ditolak.
- Runtime Copilot tidak mewarisi `LLM_API_KEY` dan `IMAGE_API_KEY`.
- Nama usaha, bidang, produk, target pasar, gaya, warna yang dihindari, **isi percakapan wawancara dan pesan Anda ke
  Orchestrator**, teks revisi, serta **gambar logo (PNG)** untuk tinjauan visual, uraian Orchestrator, dan penulisan isi
  panduan **dikirim ke layanan GitHub Copilot** dan tunduk pada kebijakan data GitHub. Jangan memasukkan informasi rahasia.
- Aplikasi tidak menyimpan token. Token berada di penyimpanan kredensial sistem atau di `.env` (bila memakai token); jangan
  membagikan atau memasukkan `.env` ke Git.

### Menggunakan API sungguhan (langkah demi langkah)

1. **Siapkan kunci API** dari penyedia pilihan Anda. Simpan hanya di `.env`; jangan tempel di chat, kode, atau Git.
   Bila kunci pernah terbuka, cabut dan buat yang baru.
2. **Buat berkas `.env`** dengan menyalin `.env.example`, lalu isi variabel sesuai contoh di bawah.
3. **Mulai dari model teks saja** (`IMAGE_MODE=mock`). Biayanya jauh lebih kecil dan Anda langsung dapat
   memeriksa strategi dan arah desain. Aktifkan model gambar setelah itu.
4. **Hentikan lalu jalankan ulang aplikasi** (`Ctrl+C`, lalu `uv run python -m app`). Konfigurasi hanya dibaca saat start.
5. **Pastikan mode aktif.** Terminal mencetak baris `Model bahasa: ... | Model gambar: ...` (tanpa kunci), dan
   lencana di kanan atas halaman menampilkan `Teks: model / Gambar: model AI`. Bila konfigurasi salah, aplikasi
   menolak start dan menyebut variabel yang bermasalah.
6. **Uji dengan satu proyek kecil**, dengan `MAX_IMAGE_CALLS` rendah (misalnya 8) pada percobaan pertama.

Contoh `.env` (ganti nama model dan alamat sesuai dokumentasi penyedia Anda; nama di bawah hanya contoh):

```dotenv
# A) Model teks lokal gratis lewat Ollama (tanpa kunci), logo tetap mock
LLM_MODE=openai_compatible
LLM_MODEL=nama-model-yang-sudah-di-pull
LLM_BASE_URL=http://localhost:11434/v1

# B) Model teks di layanan cloud kompatibel OpenAI
LLM_MODE=openai_compatible
LLM_MODEL=nama-model-teks
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=kunci-anda
LLM_TEMPERATURE=            # kosongkan bila model menolak parameter temperature

# C) Model gambar (menambah biaya). IMAGE_API_KEY harus kunci penyedia gambar itu (mis. OpenAI), bukan token GitHub atau login Copilot
IMAGE_MODE=openai_compatible
IMAGE_MODEL=nama-model-gambar   # OpenAI: gpt-image-2.5-flare atau gpt-image-2.5-sunburst
IMAGE_BASE_URL=https://api.openai.com/v1
IMAGE_API_KEY=kunci-anda
IMAGE_QUALITY=low           # opsional; nilai tergantung model, kosong = tidak dikirim
MAX_IMAGE_CALLS=8
REQUEST_TIMEOUT=180
RETRY_BASE_SECONDS=2
```

Keempat agent memakai model teks: **Interview** (percakapan), **Orchestrator** (arahan, rekomendasi, tafsir pesan klien, dan
pesan penutup), **Brand Strategist** (strategi dan isi panduan), dan **Logo Designer** (simbol logo, tinjauan, dan
penerjemahan revisi). Modul Export, Mockup, dan Guideline berjalan lokal tanpa API. **Tinjauan logo, uraian Orchestrator,
dan penulisan isi panduan melampirkan gambar logo, jadi model teks harus menerima masukan gambar** (bagian `image_url` pada
`/chat/completions`). Bila model Anda hanya-teks, isi `LLM_VISION=0`: tidak ada gambar yang dikirim, tinjauan visual mati,
dan model diminta tidak menebak tampilan logo. Model gambar hanya dipakai **Logo Designer**: 4 konsep, 1 varian ikon,
dan 1 gambar per revisi.

Catatan penting mode nyata:

- Pemanggilan model gambar **dapat berbiaya**. Satu proyek memakai 5 gambar sebelum revisi, ditambah 1 per revisi
  (maksimal 8 dengan 3 revisi). Cek harga di halaman penyedia, dan gunakan `IMAGE_QUALITY` serta `MAX_IMAGE_CALLS`
  untuk mengendalikan biaya. Penghitungan berbasis pemanggilan logis; percobaan ulang jaringan tidak ikut dihitung.
  Orchestrator menolak pemanggilan yang melewati `MAX_IMAGE_CALLS`, dan sisa kuota tampil di rincian Orchestrator di Alur kerja.
- Respons gambar harus berformat `b64_json`, atau URL pada host yang sama dengan `IMAGE_BASE_URL`. Bila model Anda
  mengembalikan URL di host lain (CDN penyedia), isi `IMAGE_RESPONSE_FORMAT=b64_json`. Sebagian model menolak
  parameter ini, jadi biarkan kosong bila tidak perlu; model GPT Image OpenAI selalu mengembalikan `b64_json` dan tidak
  mendukung parameter ini, jadi kosongkan. Gambar divalidasi sebelum disimpan.
- OpenAI dapat mensyaratkan **verifikasi organisasi** (platform.openai.com, Settings, Organization, General) sebelum model GPT Image
  dapat dipakai; bila belum, API dapat menolak permintaan (biasanya dengan HTTP 403). Tarif model `gpt-image-2.5-flare` menurut halaman
  harga OpenAI: keluaran gambar $30 per 1 juta token pada tarif standar ($15 pada tarif Batch); biaya per gambar bergantung ukuran dan
  kualitas (lihat kalkulator OpenAI).
- Empat gambar konsep diminta **paralel**. Bila terkena batas laju (HTTP 429), naikkan `RETRY_BASE_SECONDS`.
- Kunci salah atau model tidak ditemukan menghasilkan pesan seperti `Model gambar tidak tersedia (HTTP 401)` disertai petunjuk
  tetap untuk kode 400, 401, 403, 404, dan 429 (mis. `IMAGE_API_KEY` harus kunci penyedia gambar, bukan token GitHub), tanpa membocorkan
  kunci atau isi galat penyedia. Perbaiki `.env`, mulai ulang aplikasi, lalu klik **Coba lagi**.
- Isi dari pengguna dikirim ke model sebagai **data**. Keluaran model divalidasi skema dan dibatasi
  sebelum dipakai, namun model tidak pernah memilih tool atau menyetujui langkah apa pun.
- **Privasi:** nama usaha, produk, target pasar, dan prompt dikirim ke penyedia yang Anda pilih. Jangan mengirim
  informasi rahasia tanpa izin, dan pahami kebijakan data penyedia.
- **Status verifikasi:** jalur ini diuji dengan transport tiruan **dan dengan server HTTP lokal sungguhan** yang
  meniru API OpenAI (alur penuh, header otorisasi, kunci salah, opsi kualitas, dan URL gambar). Belum diuji dengan
  layanan komersial sungguhan. Nama model, ukuran gambar, dan format respons dapat berbeda antarpenyedia.

## Konfigurasi

Salin `.env.example` menjadi `.env` bila perlu. Variabel lingkungan mengungguli `.env`.

| Variabel | Nilai awal | Keterangan |
|---|---|---|
| `HOST` / `PORT` | `127.0.0.1` / `8000` | Hanya alamat lokal diterima. Aplikasi menolak start pada alamat lain |
| `LLM_MODE` | `mock` | `mock`, `copilot` (akun GitHub Copilot lewat SDK), atau `openai_compatible` |
| `LLM_MODEL` | kosong | Model teks. Pada mode `copilot` berisi id model Copilot (kosong = model bawaan); wajib pada `openai_compatible` |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_TEMPERATURE` | `http://localhost:11434/v1`, kosong, `0.4` | Hanya untuk `openai_compatible`. Kosongkan `LLM_TEMPERATURE` agar tidak dikirim (untuk model yang menolaknya) |
| `COPILOT_GITHUB_TOKEN` | kosong | Opsional untuk mode `copilot`: *fine-grained token* dengan izin Copilot Requests, sebagai pengganti login interaktif. Nilai kosong diabaikan |
| `IMAGE_MODE`, `IMAGE_MODEL`, `IMAGE_BASE_URL`, `IMAGE_API_KEY`, `IMAGE_SIZE` | `mock`, kosong, `https://api.openai.com/v1`, kosong, `1024x1024` | Model gambar |
| `IMAGE_QUALITY`, `IMAGE_RESPONSE_FORMAT` | kosong | Opsional; hanya dikirim bila diisi. `IMAGE_RESPONSE_FORMAT` berisi `b64_json` atau `url` |
| `MAX_IMAGE_CALLS` | `12` | Batas pemanggilan model gambar per proyek (dijaga Orchestrator) |
| `MAX_REVISIONS` | `3` | Putaran revisi logo per proyek (0 sampai 10, dijaga Orchestrator) |
| `MAX_RERUNS` | `3` | Berapa kali Brand Strategist atau Logo Designer boleh diulang dari kantor agent per proyek (0 sampai 10); mengulang modul tidak dihitung |
| `LOGO_REVIEW` | `1` | `1` atau `0`. Tinjauan visual Art Director atas logo (4 panggilan, ditambah 4 per konsep bercacat). Hanya berlaku pada model nyata |
| `LOGO_FREE` | `1` | `1` atau `0`. Logo komposisi bebas: model teks merancang seluruh logo (simbol, susunan, dan font) tanpa templat kode. Hanya berlaku pada model teks nyata dengan `IMAGE_MODE=mock`. `0` kembali ke templat lencana dan tata letak |
| `LOGO_PRO` | `1` | `1` atau `0`. Berlaku bersama `LOGO_FREE=1`: simbol DIBANGUN model dengan kit konstruksi (primitif geometris pada grid 100x100 dan operasi boolean tambah, kurang, potong, cermin, ulang radial; huruf dari font asli) sehingga ruang negatif menjadi lubang sejati dan warna berbeda dipisah celah tipis. Ketebalan garis simbol diselaraskan dengan tebal batang huruf nama. Setiap konsep mendapat 3 sketsa yang diadu Art Director dalam turnamen berpasangan (logo lengkap, versi 160 px, ikon 24 dan 16 px, siluet satu warna); setiap pasangan dinilai dua kali dengan urutan dibalik agar bias posisi tidak menentukan. Bila skor pemenang 7 ke bawah, sketsa itu disunting menjadi 2 perbaikan yang bertanding lagi, paling banyak 2 putaran. Proses ini mengutamakan mutu, jadi lebih lama (beberapa menit untuk 4 konsep). Nama disusun kode dengan huruf profesional (14 font OFL, berbeda per konsep). Setiap konsep juga mendapat teknik desainer yang berbeda, aturan konstruksi, daftar tanda logo AI yang dilarang, serta klise bidang usaha (`app/agents/logo_knowledge.py`). Dasar prinsipnya ada di `docs/studi-literatur-logo.md`, `docs/studi-literatur-simbol-logo.md`, dan `docs/studi-literatur-konstruksi-logo.md`. `0` memakai susunan dan font pilihan model |
| `LLM_VISION` | `1` | `1` atau `0`. Model bahasa menerima gambar: logo dikirim sebagai PNG untuk tinjauan visual, uraian Orchestrator, dan isi panduan. Isi `0` untuk model hanya-teks: tidak ada gambar yang dikirim, tinjauan visual mati, dan model dilarang menebak tampilan logo |
| `REQUEST_TIMEOUT` | `90` | Detik per pemanggilan model (termasuk menunggu balasan Copilot) |
| `RETRY_BASE_SECONDS` | `0.5` | Jeda eksponensial untuk 2 percobaan ulang |
| `DATA_DIR` | `runtime` | Lokasi database dan aset |

Batas pemakaian berlaku **per proyek**. Aplikasi tidak membatasi jumlah proyek, karena berjalan lokal untuk satu pengguna.

## API

Semua jalur `/api` mengembalikan JSON berbahasa Indonesia. Dokumentasi interaktif OpenAPI dinonaktifkan.

| Metode | Alamat | Fungsi |
|---|---|---|
| GET | `/kesehatan` | Memeriksa layanan |
| GET | `/api/status` | Mode dan batas aplikasi: `model_bahasa`, `model_gambar`, `batas_revisi`, `batas_gambar`, serta jumlah `agent` dan `modul` |
| GET / POST | `/api/proyek` | Daftar proyek (dengan `kemajuan`, `bekerja`, dan `menunggu_anda` untuk papan proyek) / membuat proyek |
| GET / DELETE | `/api/proyek/{id}` | Status lengkap (termasuk `kuota`; `?jejak=true` menambahkan jejak aktivitas dalam satu permintaan) / menghapus proyek dan aset |
| POST | `/api/proyek/{id}/wawancara` | Mencatat hasil wawancara langsung oleh konsultan `{"cara": "tatap_muka" atau "online", "pewawancara", "nama_usaha", "bidang", "produk", "target_pasar", "gaya": [...], "warna_dihindari": [...]}`; dipakai tampilan web |
| POST | `/api/proyek/{id}/chat` | Jalur lama: menjawab Interview Agent `{"pesan": "..."}` (tidak dipakai tampilan web) |
| POST | `/api/proyek/{id}/arahan` | Pesan bebas ke Orchestrator `{"pesan": "..."}` saat konsep menunggu keputusan; ia memilih, merevisi, atau menjawab. Hanya pada mode model nyata (mode mock: 409) |
| POST | `/api/proyek/{id}/revisi` | Revisi `{"konsep_id": "k1", "pesan": "lebih modern"}` |
| POST | `/api/proyek/{id}/konsep/{k1..k4}/pilih` | Memilih konsep dan menjalankan sisa alur |
| POST | `/api/proyek/{id}/qc/lanjutkan` | Melanjutkan walau pemeriksaan logo gagal (dicatat di jejak) |
| POST | `/api/proyek/{id}/lanjutkan` | Mengulang langkah yang gagal |
| POST | `/api/proyek/{id}/hentikan` | Meminta proses yang sedang berjalan berhenti; 409 bila tidak ada proses |
| POST | `/api/proyek/{id}/langkah/{strategist, logo_designer, export, mockup, guideline}/ulang` | Mengulang satu langkah beserta hasil sesudahnya; 409 bila langkah belum pernah dijalankan atau kuota `MAX_RERUNS` habis |
| POST | `/api/proyek/{id}/catatan` | Catatan konsultan `{"agent": "strategist" atau "logo_designer", "pesan": "...", "ulang": false}`; `ulang: true` langsung mengulang langkahnya |
| POST / DELETE | `/api/proyek/{id}/pantau` | Membuat / mencabut tautan pantau klien (token ada di `pantau.token` pada status proyek) |
| GET | `/api/pantau/{token}` | Ringkasan hanya baca untuk klien: nama, status, langkah, percakapan tim, pesan Orchestrator, konsep, dan mockup |
| GET | `/api/pantau/{token}/aset/{jalur}` | Gambar PNG konsep atau mockup untuk halaman pantau; aset lain 404 |
| POST | `/api/proyek/{id}/ganti-nama` | Mengganti nama brand `{"nama_usaha": "..."}`: cek nama diulang, strategi dan logo dibuat ulang; 409 bila merek sudah diajukan atau terdaftar di DJKI |
| POST | `/api/proyek/{id}/verifikasi/pendaftaran` | Mencatat pendaftaran merek ke DJKI `{"status": "diajukan", "pemohon": "umk" atau "umum", "kelas": [43], "nomor": "..."}`, lalu `{"status": "terdaftar"}` atau `{"status": "ditolak"}`; 409 bila nama belum dinyatakan aman |
| POST | `/api/proyek/{id}/verifikasi/manual` | Mencatat hasil cek manual `{"kanal": "mesin_pencari", "instagram", "tiktok", "wipo", atau "pdki", "hasil": "belum", "aman", "terpakai", atau "mirip", "catatan": "..."}` |
| POST | `/api/proyek/{id}/verifikasi/jalankan` | `{"mode":"agen"}` menelusuri sumber publik dan membuat PDF; `{"peninjau":"nama konsultan"}` tetap tersedia untuk tinjauan berbasis catatan manual |
| GET | `/api/proyek/{id}/aset/{jalur}` | Mengambil aset (`?unduh=1` untuk mengunduh) |
| GET | `/api/proyek/{id}/unduh` | Paket ZIP (hanya setelah selesai) |
| GET | `/api/proyek/{id}/jejak` | Jejak aktivitas agent dan modul |

Status proyek: `wawancara`, `memilih_konsep`, `qc_gagal`, `perlu_tindakan`, `memproses`, dan `selesai`.
Status `memproses` berlaku selama agent dan modul bekerja; setiap langkah disimpan begitu mulai dan selesai, sehingga
`GET /api/proyek/{id}` (status dan langkah per agent) serta `GET /api/proyek/{id}/jejak` dapat dibaca berkala untuk
memantau kemajuan sementara permintaan yang menjalankan langkah masih berlangsung. Setiap langkah memuat `jenis`
(`agent` atau `modul`), dan `kuota` memuat pemakaian dan batas revisi serta panggilan gambar.

Jejak mencatat peristiwa `mulai`, `selesai`, `gagal`, `profil_selesai`, `konsep_dipilih`, `revisi_selesai`,
`qc_dilanjutkan_pengguna`, `proyek_dibuat`, dan `proyek_selesai`, dengan nama pelaku `orchestrator`, `interview_agent`,
`strategist_agent`, `logo_designer_agent`, `export_modul`, `mockup_modul`, atau `guideline_modul`. Saat usulan nama
ditawarkan (juga pada mode mock) ditambah `saran_nama` (Interview; memuat jumlah usulan dan nomor putaran). Pada mode model nyata
ditambah `arahan_dibuat`, `tanya_ulang`, `presentasi_konsep`, `pesan_klien`, dan `pesan_akhir` (Orchestrator),
`rencana_konsep` dan `tinjauan_logo` (Logo Designer), dan `salinan_dibuat` (Brand Strategist). Untuk kantor agent, jejak juga
memuat `serah_terima` (`ke`, `isi`, `jenis`: `serah` atau `catatan`; pelaku `konsultan` untuk pesan dari konsultan),
`ai_mulai` dan `ai_selesai` (`id`, `tugas`, `detik`, `cuplikan` atau `gagal`; hanya mode model nyata), serta `henti_diminta`,
`ulang_langkah`, `pantau_dibagikan`, dan `pantau_dicabut` (pelaku `konsultan`). `kuota.ulang` memuat pemakaian dan batas ulangi
langkah, dan `orkestrator.catatan_konsultan` memuat catatan aktif per agent. Status proyek juga memuat `orkestrator`: arahan
untuk tim, rekomendasi, dan percakapan Orchestrator dengan klien; `wawancara.berikutnya` adalah isian profil berikutnya
yang akan ditanyakan, `wawancara.terisi` memuat data yang sudah tertangkap dari pesan klien (nama usaha, bidang, produk, dan
data opsional yang disebut), `wawancara.saran_nama` adalah usulan nama yang sedang ditampilkan, dan `konsep[].rancangan` adalah rancangan
tiap konsep (objek, gagasan, kategori, susunan, lencana, skema, dan sumber rancangan: `ai` atau `aturan`). Setiap item daftar
`GET /api/proyek` memuat `kosong` (benar bila wawancaranya belum dijawab), yang dipakai antarmuka agar klik **Mulai Proyek**
berulang tidak menumpuk proyek kosong.

Status proyek juga memuat `verifikasi`: `tersedia`, `manual` (kanal beserta petunjuk, tautan, dan hasil yang sudah dicatat),
`hasil` (status, hitungan, pemeriksaan nama dan hasil AI,
langkah, kode referensi `VB-...`, dan nama laporan), `usang`, dan `laporan`. Catatan cek manual dan hasil baru disimpan pada
proyek saat fitur dipakai pertama kali, sehingga proyek yang belum memakainya tidak berubah bentuk. Jejak Verifikasi Brand
mencatat `verifikasi_manual` dan `verifikasi_selesai` dengan pelaku `konsultan`.

Kode galat: 404 tidak ditemukan, 409 status tidak sesuai atau proyek sedang diproses,
422 input tidak valid, 429 batas pemanggilan gambar, dan 502 layanan model gagal.

## Keamanan

Aplikasi dirancang untuk **pemakaian lokal satu pengguna**.

- **Tanpa autentikasi, jadi hanya mendengarkan alamat lokal.** `HOST` selain `127.0.0.1`, `localhost`, atau `::1`
  ditolak saat konfigurasi dimuat.
- Header `Host` divalidasi (perlindungan DNS rebinding) dan permintaan tulis dengan `Origin` asing ditolak.
- Jalur aset diperiksa ketat dengan pola nama dan penahan jalur; ID proyek berupa UUID acak 32 karakter.
- Verifikasi mengirim nama domain ke RDAP (`rdap.verisign.com`, `rdap.pandi.id`). Saat **Jalankan agen verifikasi** dipilih,
  nama usaha atau URL profil dikirim ke `arquivo.pt/textsearch` dan URL profil ke `www.tiktok.com/oembed`. Isi wawancara,
  data klien, dan nama pewawancara tidak dikirim. Alamat layanan tetap; pengalihan tidak diikuti. Galat dilaporkan per kanal.
- Antarmuka hanya memakai `textContent` tanpa `innerHTML`.
- SVG dilayani dengan CSP `sandbox`, dan halaman memakai CSP ketat tanpa skrip atau gaya inline.
- Kunci API hanya dibaca dari lingkungan, tidak dicatat di log atau database, dan tidak disertakan di respons.
- Detail kesalahan internal tidak dikirim ke pengguna; jejak hanya menyimpan jenis kesalahan.
- Satu operasi per proyek pada satu waktu; input yang ditolak tidak mengubah status tersimpan.
- Aplikasi tidak melakukan permintaan keluar ke PDKI atau layanan merek mana pun; tautan PDKI hanya dibuka oleh pengguna.

## Pengujian

```powershell
uv run pytest
```

Seluruh suite (1111 pengujian) berjalan offline dan membutuhkan sekitar lima sampai sepuluh menit. Pengujian model nyata memakai
transport tiruan, server HTTP lokal yang meniru API OpenAI, dan klien Copilot SDK tiruan; tidak ada pemanggilan ke layanan
eksternal dan tidak memerlukan login Copilot. Pengujian tertentu:

```powershell
uv run pytest tests\test_foundation.py            # konfigurasi, aset aman, palet, render logo, klien model (termasuk gambar terlampir)
uv run pytest tests\test_agents.py                # Interview (mock: 3 pertanyaan, satu pesan lengkap, penguraian pesan), Brand Strategist, Logo Designer, revisi, pemeriksaan logo
uv run pytest tests\test_interview_ai.py          # Interview Agent berbasis model: satu pesan cukup, data wajib, penutupan oleh kode, batas giliran, cadangan skrip
uv run pytest tests\test_orchestrator_ai.py       # Orchestrator berbasis model: arahan, tanya ulang, presentasi, pesan bebas, penutup
uv run pytest tests\test_review.py                # tinjauan visual Art Director: skor, gambar ulang dua cara, hasil terbaik, pengaturan
uv run pytest tests\test_glyph_ai.py              # simbol rancangan AI: parser path, validasi, normalisasi, penggambaran
uv run pytest tests\test_symbols.py               # Logo Designer dengan simbol AI: cadangan pustaka, varian, revisi bentuk, alur proyek
uv run pytest tests\test_copilot.py               # mode Copilot: isolasi sesi, MCP dimatikan, pembersihan latar belakang, gambar, galat, konkurensi
uv run pytest tests\test_modules.py               # modul Export, Mockup, dan Guideline (termasuk teks panduan yang ditulis model)
uv run pytest tests\test_orchestrator.py          # alur penuh, gerbang, revisi, kuota, kegagalan, kemajuan langsung, pemulihan
uv run pytest tests\test_legacy_migration.py      # migrasi proyek dari versi 13 agent
uv run pytest tests\test_api.py                   # API, keamanan, aset, ZIP, status memproses, berkas tampilan (Studio, Verifikasi Brand, Alur kerja, kantor 3D)
uv run pytest tests\test_kantor_agent.py          # kantor agent: hentikan, ulangi langkah, catatan konsultan, serah terima, aktivitas AI, papan proyek, tautan pantau
uv run pytest tests\test_verifikasi_nama.py       # Verifikasi Brand, nama: domain lewat RDAP tiruan, daya pembeda, merek terkenal, kata yang diatur, kanal manual
uv run pytest tests\test_verifikasi_legitimasi.py # Verifikasi Brand, hasil AI: lisensi font, keunikan ikon, klaim teks, pemeriksaan logo, asal, sidik berkas
uv run pytest tests\test_verifikasi_layanan.py    # Verifikasi Brand: cek manual, penjalanan, hasil usang, paket ZIP
uv run pytest tests\test_verifikasi_laporan.py    # laporan PDF Verifikasi Brand: isi, paginasi, nama tak lazim
uv run pytest tests\test_verifikasi_api.py        # Verifikasi Brand lewat API: kode status, alur penuh, laporan, berkas antarmuka
uv run pytest tests\test_real_provider.py         # alur penuh lewat server HTTP lokal peniru API OpenAI
uv run pytest tests\test_naming.py                # usulan nama berbasis aturan: valid, unik, deterministik, tidak mengulang
uv run pytest tests\test_interview_names.py       # nama usaha: tulis sendiri atau minta saran, pilih lewat nama atau nomor, saran lain, mode model
uv run pytest tests\test_logo_plan.py             # rancangan konsep: empat konsep berbeda, variasi antarmerek, menu tampilan, perbaikan bentrokan, cadangan aturan, revisi
uv run pytest tests\test_render_layouts.py        # 10 susunan x 11 lencana x 5 skema: valid, muat di kanvas, terbaca, satu warna; jarak huruf
uv run pytest tests\test_logo_golden.py           # 600 sidik jari logo lama: renderer baru tidak mengubah logo proyek lama
uv run pytest tests\test_startup_config.py        # pesan galat konfigurasi saat start
uv run pytest tests\test_image_check.py           # skrip pemeriksaan akses model gambar Copilot: keputusan, pembacaan .env dan kunci, galat, kemandirian skrip
```

Pemeriksaan manual yang disarankan: buka logo hasil ekspor di perangkat vektor (Inkscape/Illustrator),
buka PDF panduan, dan uji tampilan pada lebar layar kecil. Tampilan web tidak diuji otomatis; yang diuji
otomatis adalah berkas statisnya (kerangka halaman, navigasi, dan kaitan gaya) serta data yang menggerakkannya (status per
langkah, peristiwa `mulai` dan `selesai`, serta pemulihan). Tata letak, Beranda, kartu Verifikasi Brand, dan putar ulang Alur
kerja diperiksa manual di browser Chromium pada lebar 320 sampai 1920 piksel. Kantor 3D diperiksa manual di Chrome (jalan dengan
keyboard, tuas sentuh, interaksi E, dan kamera); isi adegannya tidak diuji otomatis.

## Struktur proyek

```text
ai-brand-studio/
  app/
    agents/       4 agent AI: orchestrator (+ orchestrator_brain), interview (+ naming untuk usulan nama), strategist, logo_designer (+ logo_plan
                  untuk rancangan konsep, logo_ideas untuk ideasi, logo_construct untuk sketsa konstruksi simbol, logo_pro untuk turnamen
                  Art Director dan penyempurnaan, logo_free, logo_knowledge, logo_revision, logo_symbol, logo_review, logo_checks), base.py,
                  dan knowledge.py (basis pengetahuan industri dan gaya)
    modules/      3 modul kode: export, mockup, guideline
    verifikasi/   Verifikasi Brand: layanan (penjalanan, cek manual, pendaftaran merek), nama (RDAP, kata umum, merek terkenal,
                  kanal manual), legitimasi (font, keunikan ikon, klaim teks, asal pembuatan), laporan (PDF), data (daftar merek, kata, dan klaim)
    api/          routes.py dan static/ (index.html, style.css dan app.js untuk Studio dan Verifikasi Brand, office.css dan office.js untuk kantor agent,
                  office3d.js untuk kantor virtual 3D, kantor2d.js untuk tampilan ringan 2D, pantau.html/.js/.css untuk halaman pantau klien,
                  vendor/ berisi bundel Three.js (MIT) beserta lisensinya,
                  fonts/ berisi huruf Poppins dan Alfa Slab One beserta lisensi OFL; brand-mark.svg adalah ikon K bilah atas)
    core/         config, database (SQLite + penyimpanan aset + cadangan), llm (klien teks dan gambar), copilot_backend (Copilot SDK),
                  activity (pencatatan panggilan model per agent dan permintaan berhenti)
    render/       color, palette, fonts, mark (motif, susunan, lencana, dan skema warna logo), glyph_ai (simbol rancangan model bahasa), logo (SVG/PNG), raster, kit,
                  sheet (lembar kontak logo untuk dilihat model), construct (geometri simbol dengan operasi boolean), outline (kerangka
                  huruf dari berkas font), free (komposisi bebas), lockup (penyusunan simbol dan nama); fontfiles/ berisi font logo beserta lisensi OFL
    main.py       Aplikasi FastAPI
    models.py     Skema data dan validasi
  scripts/        Skrip mandiri yang tidak ikut dijalankan aplikasi: cek_model_gambar.py (akses pembuatan gambar Copilot)
  docs/           PRD.md: dokumen kebutuhan produk (masalah, pengguna, lingkup, kebutuhan, dan risiko); studi-literatur-*.md: dasar desain
                  logo, simbol, dan konstruksi; panduan-hukum-keamanan-logo-ai (.md dan .pdf): aspek hukum dan keamanan logo buatan AI
  tests/
  runtime/        Dibuat otomatis: database dan aset proyek (tidak masuk Git)
  pyproject.toml, uv.lock, .env.example, README.md
```

## Proyek dari versi 13 agent

Versi sebelumnya memakai 13 agent (termasuk Naming, Creative Director, Color and Typography, Quality Control, dan
Trademark Checker). Saat aplikasi dinyalakan, proyek berformat lama **dimigrasikan otomatis** dan basis data dicadangkan
lebih dulu ke `runtime/studio.sqlite3.format-lama.bak`:

- Proyek yang sudah **selesai** tetap selesai dan dapat diunduh; jejaknya diubah ke nama agent baru. Berkas lama (versi
  "teks saja", berkas `mockup/kemasan.png` dan `mockup/papan_nama.png`) masih ikut di paket ZIP sampai proyek direvisi atau diproses ulang.
- Proyek yang belum selesai tetapi sudah bernama dikembalikan ke status `perlu_tindakan`; klik **Coba lagi** untuk
  menyusun ulang strategi dan logo dengan alur baru.
- Proyek yang belum memiliki nama memulai wawancara dari awal (nama boleh ditulis sendiri atau diminta saran).
- Konsep yang dibuat sebelum ada rancangan konsep tidak memuat kunci `rancangan`; logonya tetap tergambar persis seperti
  dulu (diverifikasi dengan 600 sidik jari logo lama) dan dapat direvisi, dilengkapi, dan diekspor seperti biasa. Kartu
  konsepnya menampilkan deskripsi arah desain sebagai gagasan.

Pemeriksaan kemiripan merek lokal telah dihapus, dan usulan nama kini dibuat Interview Agent (lihat Fitur). Cek merek
dilakukan manual di PDKI; konsultan dapat mencatat hasilnya lewat fitur Verifikasi Brand.

## Batasan

1. **Logo mode mock bukan karya ilustrator.** Tanpa model teks nyata, logo dirangkai dari 11 motif geometris, 10 susunan,
   11 lencana, dan 5 skema warna. Keempat konsep dalam satu proyek dijamin berbeda (objek, susunan, lencana, warna), dan
   kolam tampilan diputar menurut nama usaha agar merek berbeda tidak berkerangka sama, tetapi
   proyek di bidang yang sama tetap dapat memakai motif serupa karena pustakanya hanya 11 bentuk. Dengan model teks nyata, simbolnya dirancang AI sehingga lebih
   khas, tetapi tetap berupa piktogram vektor sederhana dengan mutu yang bervariasi; tinjau dan rapikan secara manual.
   Keragaman dijaga oleh aturan kode (kategori objek berbeda, susunan berbeda), bukan oleh penilaian visual: dua objek
   berkategori berbeda masih bisa tampak mirip bila digambar serupa. Untuk hasil sekelas ilustrasi (bukan piktogram vektor),
   aktifkan model gambar (`IMAGE_MODE=openai_compatible`).
2. **Font logo mode mock berasal dari font sistem** (Segoe UI, Georgia, dan sejenisnya; DejaVu pada Linux). Tampilan
   dapat berbeda antarmesin. Font Google Fonts yang direkomendasikan **tidak identik** dengan teks pada logo.
3. **SVG ekspor adalah hasil penelusuran otomatis** (path berwarna, tanpa ketergantungan font). Pada logo dari model
   gambar, kehalusan tepi bergantung pada kualitas gambar. Rapikan sebelum cetak berukuran besar.
4. **Arsip bukan register PDKI.** Agen tidak melakukan scraping atau login ke PDKI. Bukti arsip tidak dapat mengesahkan nama.
   Tanpa konfirmasi resmi, keputusan tetap belum pasti jika tidak ada temuan berat. Hasil
   aplikasi bukan nasihat hukum; gunakan konsultan Kekayaan Intelektual sebelum mendaftarkan merek.
5. **Usulan nama hanya ide, bukan jaminan.** Klien boleh menulis nama sendiri atau meminta saran. Usulan dibuat AI (atau
   aturan sederhana pada mode mock, yang mutunya biasa saja) dan **ketersediaannya tidak diperiksa saat diusulkan**: nama bisa saja
   sudah dipakai merek lain. Setelah nama dipilih, pakai Verifikasi Brand untuk memeriksa domain dan kemiripan awal; ketersediaan
   merek di PDKI serta username media sosial tetap dicek manual.
   Usulan dibatasi 5 nama per putaran; aturan sederhana memberi maksimal 3 putaran, sedangkan AI memberi usulan selama giliran
   wawancara (maksimal 5) masih ada.
6. **Wawancara cepat memakai nilai bawaan dan dapat salah memahami.** Hanya nama usaha, bidang, dan produk yang ditanyakan.
   Target pasar bawaannya "masyarakat umum", sedangkan gaya dan warna yang dihindari kosong kecuali Anda menyebutnya di pesan;
   ubah lewat revisi bila perlu. Dengan model nyata Interview Agent membaca pesan bebas, tetapi kode tetap memvalidasi tiap
   isian (mis. nama usaha harus nama sungguhan) dan menutup wawancara begitu tiga data wajib lengkap, walau model masih ingin
   bertanya; setelah 5 giliran ia beralih ke 3 pertanyaan tetap. Pada mode mock pesan gabungan hanya diurai dengan aturan
   sederhana (koma, "jual", dan "untuk"), sehingga kalimat bebas tanpa koma dapat salah dipisah atau nama dianggap uraian usaha.
7. **Pemeriksaan logo tidak memiliki OCR.** Ejaan pada logo dari model gambar harus dicek manual. Kontras dan
   keterbacaan dihitung dengan heuristik sederhana, bukan uji keterbacaan menyeluruh. Versi "teks saja" tidak lagi dibuat.
   **Nama panjang membuat huruf logo lebih kecil.** Nama panjang (sampai 40 karakter) dipecah menjadi dua baris pada susunan
   bersusun, di samping, label memanjang, nama besar, pita, kotak, dan kartu, dan perancang konsep menukar susunan yang membuat hurufnya terlalu
   kecil. Susunan yang membagi nama menurut kata (diapit dan dua tingkat) hanya dipakai untuk nama dua kata atau lebih; nama
   satu kata memakai susunan bersusun bila susunan itu diminta lewat revisi. Tetap saja huruf pada nama panjang lebih kecil daripada nama pendek, terutama pada segel, dan pemeriksaan
   "keterbacaan saat diperkecil" dapat memberi peringatan. Pakai nama yang lebih pendek bila logo akan sering dipakai kecil.
8. **CMYK adalah konversi perkiraan** tanpa profil ICC. Minta bukti cetak sebelum produksi massal.
9. **Mockup adalah render komputer**, bukan foto produk jadi. Warna dan hasil cetak sebenarnya dapat berbeda, jadi minta
   contoh cetak sebelum produksi. Data pada kartu nama dan tampilan media sosial hanyalah contoh.
10. **PDF memakai font bawaan** dan hanya mendukung karakter Latin; karakter lain diganti tanda tanya.
    Nama usaha dibatasi ke huruf Latin karena alasan ini.
11. **Pemrosesan sinkron per permintaan.** Pada mode gambar nyata, satu permintaan dapat berjalan puluhan detik.
    Kemajuan tampil langsung lewat pembacaan berkala (sekitar 0,8 detik), tetapi belum ada antrean pekerjaan atau
    pembatalan. Bila server dimatikan di tengah proses, langkah yang terputus ditandai gagal saat server menyala
    lagi dan dilanjutkan dengan **Coba lagi**; hasil agent yang sedang berjalan saat itu tidak disimpan.
12. **Pembatasan pemakaian hanya per proyek.** Revisi dan panggilan gambar dibatasi untuk tiap proyek, tetapi jumlah
    proyek tidak dibatasi.
13. **Satu pengguna, satu mesin.** Tidak ada akun, hak akses, atau enkripsi database. Lindungi folder `runtime/`
    dan `.env` dengan izin sistem operasi.
14. **Jalur API OpenAI-kompatibel belum diverifikasi dengan layanan komersial sungguhan.** Verifikasi dilakukan dengan
    transport tiruan dan server HTTP lokal yang meniru API OpenAI. Kompatibilitas parameter bergantung pada penyedia.
    Jalur **Copilot** sudah diuji dengan akun GitHub sungguhan (login, daftar model, isolasi alat, wawancara, arahan
    Orchestrator, strategi, simbol, tinjauan visual, revisi, pesan bebas, isi panduan, dan alur lengkap beberapa proyek),
    tetapi hanya pada satu akun dan satu model; ketersediaan model dan batas kuota berbeda
    antarpaket. Copilot SDK masih berversi awal sehingga versinya dikunci (`>=1.0.22,<2`).
15. **Copilot tidak tanpa batas, dan aplikasi belum memakai pembuatan gambar Copilot.** Setiap panggilan teks memakai AI Credits paket Anda;
    satu proyek memakai sekitar 15 sampai 25 panggilan (batas atas sekitar 48, lihat [Biaya dan batas](#memakai-akun-github-copilot)),
    dan satu panggilan dapat memakan 3 sampai 15 detik. Copilot mengendalikan keempat agent: mewawancarai, menulis arahan
    dan pesan Orchestrator, menulis strategi serta isi panduan, memilih palet dan font, merancang konsep dan simbol logo sebagai bentuk
    vektor, meninjau gambarnya, dan menafsirkan revisi. Huruf nama usaha, susunan, penggambaran, kuota, serta modul
    Export, Mockup, dan Guideline tetap dikerjakan kode, karena harus pasti dan dapat diuji. Hasil model tetap perlu
    ditinjau manusia: tinjauan visual model tidak selalu benar dan tidak semua cacat berhasil diperbaiki.
16. **Kantor agent mengendalikan secara terbatas.** Dari kantor Anda dapat menghentikan proses, mengulang satu langkah, dan
    mengirim catatan; keputusan klien (memilih konsep, revisi, Verifikasi Brand) tetap dikerjakan di Studio atau Verifikasi
    Brand. **Hentikan** bersifat kooperatif: panggilan model yang sudah terkirim tetap ditunggu, dan langkah tanpa AI (modul)
    selesai dulu sebelum berhenti. "Pikiran AI" menampilkan tugas, durasi, dan cuplikan jawaban, bukan alur penalaran model
    atau streaming token. Putar ulang menyusun status dari jejak,
    jadi proyek lama yang jejaknya tidak memuat peristiwa `mulai` melompat langsung ke status selesai, dan proyek lama tidak punya
    catatan panggilan AI atau percakapan tim. Notifikasi hanya bekerja selama aplikasi terbuka di sebuah tab. Tata letak diperiksa
    manual di Chromium dan belum diverifikasi di seluruh browser. Kantor 3D memerlukan WebGL dan perangkat grafis yang wajar;
    pada perangkat keras lemah atau grafis perangkat lunak geraknya dapat patah-patah (matikan lewat **Gerak** atau pakai **Tampilan ringan**).
17. **Verifikasi Brand: pemeriksaan terbatas.**
    - Hanya domain yang diperiksa otomatis. RDAP dapat menolak atau membatasi laju sehingga sebagian domain "tidak terjawab";
      tanggal daftar hanya ditampilkan bila registri menyediakannya.
    - Daftar merek terkenal terbatas (267 merek) dan bukan pangkalan data merek: "tidak ditemukan" tidak berarti nama aman.
    - Keunikan ikon hanya dibandingkan dengan proyek di studio ini, bukan dengan logo di dunia. Pemeriksaan klaim memakai pola
      kata sehingga dapat melewatkan atau salah menandai kalimat. Lisensi font hanya diperiksa pada font yang dikenal aplikasi.
    - Laporan adalah pemeriksaan awal pada tanggalnya, bukan sertifikat dan bukan nasihat hukum.

## Pemecahan masalah

| Gejala | Langkah |
|---|---|
| `uv` tidak dikenali | Pasang uv lalu buka ulang terminal, atau gunakan instalasi tanpa uv |
| Aplikasi menolak start dengan pesan HOST | Gunakan `HOST=127.0.0.1`. Aplikasi belum memiliki autentikasi |
| Port 8000 terpakai | Atur `PORT` lain di `.env` lalu jalankan ulang |
| "Akun GitHub Copilot belum login" | Login (token `COPILOT_GITHUB_TOKEN` atau `copilot login`), jalankan `uv run python -m app.core.copilot_backend` untuk memeriksa, lalu mulai ulang aplikasi dan klik **Coba lagi** |
| "Kuota atau batas laju Copilot tercapai" | Tunggu sebentar atau periksa sisa AI Credits akun GitHub Anda; model yang lebih kecil (mis. `gpt-5.6-luna`) jauh lebih hemat |
| "Model ... tidak tersedia untuk akun Anda" | Pilih id lain dari daftar pada `uv run python -m app.core.copilot_backend`, atau kosongkan `LLM_MODEL` |
| "Copilot tidak merespons dalam N detik" | Coba lagi atau naikkan `REQUEST_TIMEOUT` (mis. 180) |
| Kartu konsep bertanda "Simbol pustaka" padahal Copilot aktif | Perancangan simbol arah desain itu gagal (balasan model tidak valid) sehingga dipakai pustaka bentuk. Minta revisi bentuk pada konsep itu (mis. "ganti ikonnya jadi ...") agar Copilot menggambarnya. Tanda **Huruf awal** bukan kegagalan: konsep itu memang monogram (huruf awal nama), yang digambar kode |
| Logo Designer gagal dengan "Model bahasa tidak tersedia" | Keempat simbol gagal dirancang. Klik **Coba lagi**; bila berulang, pilih model lain lewat `LLM_MODEL` |
| Kartu konsep tidak menampilkan skor tinjauan | Konsep itu memakai pustaka bentuk, `LOGO_REVIEW=0`, `LLM_VISION=0`, atau tinjauannya gagal (tidak membatalkan proyek) |
| "Pesan bebas ke Orchestrator membutuhkan model bahasa nyata" | Kotak pesan hanya ada pada `LLM_MODE=copilot` atau `openai_compatible`; pada mode mock gunakan tombol **Pilih konsep** dan **Minta revisi** |
| Wawancara gagal dengan "Model bahasa tidak tersedia" | Balasan model tidak valid atau layanan bermasalah. Kirim ulang jawaban (jawaban yang gagal tidak tersimpan), atau periksa login dan kuota Copilot |
| Langkah Guideline atau pesan ke Orchestrator gagal dengan "HTTP 400" pada `openai_compatible` | Model teks Anda menolak gambar. Isi `LLM_VISION=0`, mulai ulang aplikasi, lalu klik **Coba lagi** |
| "Paket github-copilot-sdk belum terpasang" | Jalankan lewat `uv run python -m app`, atau `pip install -e ".[copilot]"` |
| "Model gambar tidak tersedia" | Periksa `IMAGE_MODEL`, `IMAGE_BASE_URL`, `IMAGE_API_KEY`, dan izin; lalu klik **Coba lagi** |
| "Batas pemanggilan model gambar tercapai" | Naikkan `MAX_IMAGE_CALLS` bila memang diperlukan |
| Revisi ditolak "belum dapat dipahami" | Pada mode mock gunakan frasa pada bagian [Cara memakai](#cara-memakai) |
| "Proyek sedang diproses" | Tunggu operasi sebelumnya selesai, lalu muat ulang |
| Nama usaha ditolak saat wawancara | Isi nama sebenarnya (huruf Latin, angka, spasi, `& ' . -`, maksimal 40 karakter). Bila belum punya nama, ketik "belum punya" atau "beri saran nama" agar diusulkan |
| Mode mock: "Jawaban belum terbaca sebagai data usaha" atau bidang/produk salah terpisah | Mode mock hanya menguraikan pesan dengan aturan sederhana. Pisahkan dengan koma: `nama, bidang usaha, jual produk untuk pelanggan` (mis. `Kopi Senja, kedai kopi, jual kopi susu untuk mahasiswa`), atau aktifkan model nyata |
| Usulan nama kurang cocok | Ketik "saran lain" (maksimal 3 putaran), atau tulis nama sendiri. Usulan bukan jaminan tersedia; cek lewat Verifikasi Brand dan di PDKI |
| Domain "tidak terjawab" pada hasil verifikasi | Layanan RDAP membatasi laju atau tidak terjangkau dari jaringan Anda. Jalankan ulang verifikasi beberapa saat lagi, atau cek domain di registrar |
| Hasil verifikasi bertanda "usang" | Konsep, tahap proyek, atau catatan manual berubah sejak diperiksa. Klik **Jalankan ulang verifikasi** agar laporan sesuai dan kembali masuk ZIP |
| Keempat konsep logo tampak mirip | Keempatnya dijamin berbeda objek, susunan, lencana, dan warnanya (lihat kartu konsep), tetapi objek berbeda yang digambar serupa masih mungkin. Minta revisi pada konsep itu ("ganti ikonnya jadi ...", "pakai segel", "pakai pita", "tanpa lencana"), atau pada model nyata mulai proyek baru agar dirancang ulang |
| Logo merek berbeda tampak serupa | Kerangka logo (susunan, lencana, skema, font) dipilih dari kolam yang diputar menurut nama usaha, jadi merek berbeda seharusnya berkerangka berbeda. Kemiripan yang tersisa biasanya karena simbol: pustaka mode mock hanya 11 bentuk, dan simbol rancangan AI mengikuti objek yang dipilih. Pakai model teks nyata (`LLM_MODE=copilot`), minta revisi bentuk ("ganti ikonnya jadi ..."), atau aktifkan model gambar (`IMAGE_MODE=openai_compatible`) untuk hasil yang lebih bebas |
| Status "Agent bekerja" tidak kunjung berubah | Pada mode gambar nyata satu langkah bisa puluhan detik. Bila server sempat dimatikan, jalankan ulang: langkah yang terputus ditandai gagal, lalu klik **Coba lagi** |
| Tampilan lama setelah pembaruan | Muat ulang penuh dengan `Ctrl+F5` |
| Tampilan daftar tidak bergerak sama sekali | Sistem Anda memakai pengaturan *reduce motion*; antarmuka sengaja mematikan animasi. Kantor 3D tidak mengikutinya: bila karakter diam, tombol **Gerak** pada adegan sedang mati |
| Kantor 3D tidak muncul atau hanya berupa pesan "perlu WebGL" | Kantor otomatis beralih ke tampilan ringan 2D. Untuk 3D, nyalakan akselerasi perangkat keras di pengaturan browser dan perbarui driver grafis |
| Tidak ada bunyi atau notifikasi saat proyek selesai | Klik **Nyalakan notifikasi** di halaman Agent dan izinkan notifikasi di peramban; notifikasi peramban hanya muncul bila tab tidak sedang dilihat |
| Tombol Hentikan ditekan tetapi agent masih bekerja beberapa detik | Wajar: panggilan model yang sudah terkirim ditunggu dulu, lalu proyek berhenti sebelum panggilan atau langkah berikutnya |
| Kantor 3D tampak kosong setelah pembaruan | Muat ulang penuh dengan `Ctrl+F5` agar `office3d.js` dan `vendor/three.min.js` terbaru dimuat |
| Proyek lama berstatus "perlu tindakan" | Itu hasil migrasi dari versi 13 agent (lihat [Proyek dari versi 13 agent](#proyek-dari-versi-13-agent)), atau proyek yang dulu tertahan di tahap pembayaran pada versi sebelumnya (kini semua fitur gratis); klik **Coba lagi** |
| Huruf logo berbeda dari mesin lain | Lihat batasan 2; pasang font yang sama atau ekspor sebagai path (SVG ekspor sudah berupa path) |
