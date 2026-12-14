# PRD: Kawan Brand (dulu AI Brand Studio)

Versi 1.0, 19 November 2026. Pemilik produk: Arfan.

Dasar penyusunan: `README.md`, kode aplikasi, draf Rencana Revisi Proyek (2 November) dan Rekomendasi Perubahan Web (10 November) di `AIC/presentasi/docx`, serta slide progres 22 Oktober. Harga dan target bisnis adalah usulan yang belum diuji.

## Kegunaan singkat

Kawan Brand adalah alat kerja konsultan branding untuk orang yang baru membuka usaha. Fokus awalnya kedai kopi atau minuman di Makassar. Konsultan mewawancarai klien dan mengisi formulir. AI menyusun strategi dan 4 konsep logo, lalu kode membuat berkas logo, mockup, dan panduan brand PDF dalam satu paket ZIP. Fitur **Verifikasi Brand** (gratis, seperti semua fitur aplikasi) memeriksa apakah nama sudah dipakai dan apakah hasil AI layak dipakai, lengkap dengan laporan PDF.

## 1. Masalah

- Pemilik usaha baru belum punya nama, logo, dan panduan pemakaian. Mereka takut namanya sudah dipakai dan tidak tahu apa yang harus disiapkan.
- Desainer lepas mahal dan biasanya hanya memberi logo. Template Canva membuat tampilan berubah-ubah. Generator logo otomatis berbahasa Inggris dan tanpa pendamping.

## 2. Pengguna

| Peran | Siapa | Kebutuhan |
|---|---|---|
| Operator | Konsultan (Arfan) | Alat yang mengubah hasil wawancara menjadi paket brand tanpa desainer |
| Klien | Calon atau pemilik baru kedai kopi/minuman di Makassar (persona Nurul, 23 tahun; anggaran sekitar Rp1 juta + Rp100 ribu/bulan) | Tampil profesional sejak hari pertama, nama aman, semua media seragam |
| Pemangku kepentingan | Pembimbing, Telkom AI Connect, inkubator | Demo dan bukti permintaan |

## 3. Tujuan dan ukuran keberhasilan

- **Produk:** satu proyek menghasilkan paket lengkap dengan 15 sampai 25 panggilan model. Keempat konsep selalu berbeda, revisi maksimal 3 putaran, dan setiap hasil diperiksa.
- **Bisnis (usulan):** 10 pelanggan yang membayar dalam 30 hari pertama. Impas dengan 16 paket Mandiri atau 4 paket Konsultan per bulan (biaya tetap sekitar Rp2,05 juta). Biaya AI Rp12 sampai 35 ribu per proyek, belum terbukti.
- **Validasi wawancara 10 sampai 15 orang:**
  - Sedikitnya 60% menyebut masalah nama dan tampilan tanpa dipancing.
  - Sedikitnya 40% mau membayar Rp500 ribu atau lebih.
  - Sedikitnya 30% berminat Rp99.000 per bulan.
  - Sedikitnya 3 orang membayar uang muka.

## 4. Ruang lingkup

### Sudah ada (lokal, satu pengguna)

| ID | Fitur | Rincian |
|---|---|---|
| F1 | Wawancara langsung | Formulir yang diisi konsultan. Wajib: nama usaha, bidang, produk. Opsional: target pelanggan, gaya, warna yang dihindari |
| F2 | Orchestrator | Menilai profil, menulis arahan, merekomendasikan konsep, menafsirkan pesan klien, dan menjaga kuota |
| F3 | Strategi brand | Positioning, 3 tagline, 4 arah desain, palet 5 warna dengan uji kontras WCAG, dan 2 font |
| F4 | Logo | 4 konsep berbeda (objek, susunan, lencana, warna), varian ikon dan hitam-putih, revisi dengan bahasa sehari-hari, tinjauan visual, dan pemeriksaan teknis |
| F5 | Paket brand | SVG, PNG transparan, favicon, foto profil, 4 mockup sesuai jenis usaha, panduan PDF, dan ZIP |
| F6 | Verifikasi Brand | Gratis, tersedia sejak hasil wawancara disimpan. Memeriksa domain lewat RDAP, daya pembeda nama, kemiripan dengan 267 merek terkenal, kata yang menyiratkan izin, arsip web (termasuk Instagram, WIPO, PDKI), profil publik TikTok, lisensi font, keunikan ikon, klaim teks, dan sidik SHA-256, lalu menyusun laporan PDF. Kanal tanpa bukti terkini tetap belum terverifikasi |
| F7 | Kantor agent | Kantor virtual 3D (atau tampilan ringan 2D), daftar delapan langkah, jejak, dan putar ulang; kendali (hentikan, ulangi langkah, catatan konsultan), Pikiran AI, percakapan tim, kinerja tim, papan proyek, notifikasi, dan tautan pantau klien yang hanya baca |
| F8 | Proyek | Daftar, buka, hapus, "Coba lagi", dan jejak aktivitas. Mode mock (offline), Copilot, atau OpenAI-kompatibel |

### Direncanakan (belum ada, dari saran 10 November)

- Formulir wawancara lebih lengkap dengan draf tersimpan di server.
- Tinjauan konsultan dengan cap.
- Pratinjau ber-watermark.
- Kit Siap Buka (file siap cetak) dan kit media sosial.
- Ruang kerja konsultan.
- Halaman harga di situs terpisah.
- Akun dan pembayaran otomatis.
- Rawat Brand (langganan bulanan).
- Bantuan merek DJKI.

### Di luar lingkup sekarang

Web publik tanpa login, AI gambar sebagai logo akhir, nasihat hukum atau pendaftaran merek otomatis, dan multi-pengguna.

### Alur utama

Mulai proyek, wawancara, strategi dan 4 konsep, revisi atau pilih konsep, varian dan pemeriksaan, Export, Mockup, dan Guideline, Verifikasi Brand, lalu unduh ZIP. Alur berhenti di setiap keputusan klien.

## 5. Kebutuhan non-fungsional

- **Keamanan:**
  - Hanya `127.0.0.1` dan tanpa autentikasi.
  - Validasi Host dan Origin, CSP ketat, dan ID proyek acak.
  - SVG dilayani dalam sandbox, dan kunci API tidak dicatat.
  - Permintaan keluar hanya ke model dan dua registri RDAP.
- **Privasi:** data klien tersimpan lokal tanpa enkripsi. Nama usaha, produk, dan target pasar dikirim ke penyedia model. Pengumpulan data tambahan butuh persetujuan sesuai UU PDP.
- **Keandalan:** keluaran model divalidasi skema dan dicoba ulang 2 kali. Langkah gagal bisa dilanjutkan, dan ada sekitar 1.100 tes otomatis.
- **Kinerja:** status dibaca tiap sekitar 0,8 detik. Satu panggilan model 3 sampai 15 detik. Pemrosesan sinkron, belum ada antrean.
- **Aksesibilitas dan kompatibilitas:** keyboard, `aria-live`, *reduce motion*, dan *more contrast*. Lebar 320 sampai 1920 px, diuji di Chromium, Python 3.11 sampai 3.13.
- **Lisensi:** font OFL dan Three.js (MIT) disertakan lokal.

## 6. Model bisnis (usulan)

| Paket | Isi | Harga |
|---|---|---|
| Coba Gratis | Cek 1 nama dan pratinjau ber-watermark | Rp0 |
| Mandiri | Diisi sendiri di web (butuh web publik, rencana Tahap 3) | Rp199.000 |
| Konsultan | Mandiri + wawancara langsung, cek nama, kit | Rp799.000 |
| Siap Buka | Konsultan + bantuan DJKI, konsultasi, 3 bulan Rawat | Rp1.490.000 |
| Rawat Brand | Dasar / Tumbuh / Pro | Rp99.000 / 249.000 / 499.000 per bulan |

Aplikasi saat ini belum memungut bayaran: semua fitur, termasuk Verifikasi Brand, gratis.

## 7. Risiko dan batasan

- Logo AI berupa piktogram sederhana dengan mutu bervariasi, jadi perlu tinjauan manusia.
- "Nama sudah dicek" bukan jaminan. PDKI tidak punya API sehingga dicek manual, dan hasilnya bukan nasihat hukum.
- Jalur Copilot baru diuji pada satu akun dan satu model. Ketentuan memakai Copilot untuk layanan berbayar dan jalur API komersial belum dicek.
- Aplikasi lokal untuk satu pengguna, jadi klien belum bisa memakainya langsung.
- CMYK dan mockup hanya perkiraan, jadi minta bukti cetak.
- Kata "Kawan" banyak dipakai merek lain, dan logo K mirip ikon Kick. Cek PDKI sebelum mendaftar.

## 8. Pertanyaan terbuka

- Harga final: hasil wawancara 2 sampai 15 November belum ditemukan di folder proyek.
- Hosting publik dan siapa yang mengurus domain `kawanbrand.id`.
- Model AI berbayar untuk produksi.
- Kapan formulir wawancara diperkaya.
- Apakah kantor 3D tetap hanya untuk demo.
