# Panduan Hukum, Keamanan, dan Hal Penting Lain dalam Memakai Logo Buatan AI

**Untuk:** konsultan Kawan Brand (AI Brand Studio) dan klien UMKM
**Disusun:** 12 Desember 2026
**Status:** informasi umum, **bukan nasihat hukum**. Aturan tentang AI di Indonesia sedang berubah (RUU Hak Cipta masih dibahas). Untuk sengketa, keberatan merek, atau logo yang mirip merek lain, berkonsultasilah dengan Konsultan Kekayaan Intelektual terdaftar di DJKI.

---

## Ringkasan singkat

| Pertanyaan | Jawaban singkat |
|---|---|
| Bolehkah logo buatan AI dipakai untuk usaha? | **Boleh.** Tidak ada aturan Indonesia yang melarangnya. |
| Apakah logo itu otomatis dilindungi hak cipta? | **Tidak**, bila sepenuhnya dibuat AI. Bisa dilindungi bila ada kontribusi kreatif manusia yang signifikan. |
| Bagaimana cara melindungi logo? | **Daftarkan sebagai merek di DJKI.** UU Merek tidak mensyaratkan pembuatnya manusia. Biaya UMK Rp500.000 per kelas. |
| Risiko hukum terbesar? | Logo **mirip merek terdaftar** orang lain. Wajib dicek di PDKI sebelum dipakai. |
| Apakah data klien aman? | Data disimpan di komputer konsultan. Isi wawancara dikirim ke penyedia model AI (Copilot) di luar negeri, jadi beri tahu klien dan jangan memasukkan data pribadi yang tidak perlu. |
| Apakah font di logo aman? | **Aman.** Semua font berlisensi SIL OFL yang mengizinkan pemakaian komersial dan logo. |

---

## BAGIAN A. SEGI HUKUM

### A1. Hak cipta

**Indonesia (UU 28/2014 tentang Hak Cipta)**
- Pencipta didefinisikan sebagai **manusia**. DJKI (Mei 2026) menegaskan:
  - karya yang **sepenuhnya** dibuat AI secara otonom **tidak dapat** dicatatkan hak ciptanya;
  - karya yang memakai AI **sebagai alat bantu** tetap dapat dilindungi bila ada **kontribusi intelektual manusia yang signifikan** [1].
- Pemerintah sedang menyusun RUU Hak Cipta yang akan mengatur data pelatihan AI, status karya berbasis AI, dan **kewajiban pelabelan konten AI** [1]. Pantau perkembangannya.

**Amerika Serikat (sebagai pembanding, sering dirujuk)**
- US Copyright Office (Januari 2025): AI sebagai alat bantu tidak menghapus perlindungan. Yang dilindungi hanya **ekspresi manusia**, termasuk pemilihan, penyusunan, dan modifikasi kreatif atas hasil AI. Hasil AI murni tidak dilindungi [2].

**Artinya bagi klien**
- Klien **boleh memakai** logonya secara bebas.
- Bila logo murni hasil AI ditiru orang lain, klien **sulit menuntut lewat hak cipta**. Perlindungan yang kuat datang dari pendaftaran **merek** (A2).
- Cara memperkuat klaim hak cipta: desainer manusia melakukan modifikasi nyata (bentuk simbol, huruf, susunan) dan **menyimpan jejaknya** (berkas versi, catatan keputusan). Jejak proyek di aplikasi (wawancara, revisi, pilihan konsep) dapat menjadi bukti tambahan keputusan manusia.

### A2. Merek (UU 20/2016 tentang Merek dan Indikasi Geografis)

Ini perlindungan **utama** untuk logo.

**Prinsip penting**
- **First to file:** yang pertama mendaftar yang dilindungi, bukan yang pertama memakai. Daftarkan secepatnya setelah logo final.
- Perlindungan berlaku **10 tahun** sejak tanggal penerimaan dan dapat diperpanjang.
- Perlindungan berlaku per **kelas barang/jasa** (Klasifikasi Nice). Contoh: kedai kopi umumnya kelas 43 (jasa makanan dan minuman), produk kopi kemasan kelas 30.
- UU Merek **tidak** mensyaratkan logo dibuat manusia.

**Logo ditolak bila (ringkasan Pasal 20 dan 21)**
- tidak memiliki **daya pembeda**, atau hanya menggambarkan barang/jasanya (mis. gambar cangkir saja untuk kedai kopi);
- berupa nama umum atau lambang milik umum;
- **sama pada pokoknya atau keseluruhannya** dengan merek terdaftar atau yang dimohonkan lebih dulu untuk barang/jasa sejenis, atau dengan merek terkenal;
- meniru bendera, lambang negara (Garuda), lambang daerah atau instansi, atau stempel resmi;
- meniru nama atau foto orang terkenal tanpa izin;
- bertentangan dengan ideologi negara, peraturan, moralitas, agama, atau ketertiban umum;
- diajukan dengan iktikad tidak baik.

**Biaya resmi DJKI (PP 30/2026, berlaku 2026)** [3][4]

| Pemohon | Tarif per kelas |
|---|---|
| Usaha Mikro dan Kecil (UMK) | **Rp500.000** |
| Umum | Rp2.800.000 (naik dari Rp1.800.000) |

UMK memerlukan bukti status usaha (mis. NIB berskala UMK). Cek persyaratan terbaru di laman DJKI sebelum mengajukan.

**Alur pendaftaran (ringkas)**
1. Cari kemiripan nama **dan logo** di PDKI: <https://pdki-indonesia.dgip.go.id>
2. Siapkan etiket logo (gambar JPG/PNG yang jelas), nama pemohon, kelas, dan uraian barang/jasa.
3. Ajukan online di <https://merek.dgip.go.id> dan bayar PNBP.
4. Pemeriksaan formalitas, **pengumuman 2 bulan** (masa keberatan pihak lain), lalu pemeriksaan substantif.
5. Sertifikat terbit bila disetujui.

### A3. Ketentuan layanan penyedia AI

| Layanan | Kepemilikan hasil | Catatan penting |
|---|---|---|
| GitHub Copilot (dipakai aplikasi sekarang) | GitHub **tidak mengklaim** kepemilikan hasil (*Suggestions*) [5] | Tanggung jawab atas pemakaian hasil ada pada pengguna; GitHub menyarankan kebijakan untuk mencegah pelanggaran hak orang lain [5]. |
| OpenAI (bila `IMAGE_MODE` atau `LLM_MODE` memakai OpenAI) | Pengguna **memiliki** Output; OpenAI mengalihkan haknya kepada pengguna [6] | OpenAI menyatakan hasil **bisa tidak unik**: pengguna lain dapat menerima hasil serupa [6]. |

**Artinya:** tidak ada penyedia yang menahan hak atas logo, tetapi **tidak ada yang menjamin keunikannya**. Pemeriksaan kemiripan (A2 langkah 1 dan Bagian C1) tetap tanggung jawab konsultan.

### A4. Font

- Semua font logo di aplikasi adalah Google Fonts berlisensi **SIL Open Font License (OFL)**. Lisensi disertakan di `app/render/fontfiles/` dan `app/api/static/fonts/`.
- OFL **mengizinkan** pemakaian untuk logo, kemasan, dan keperluan komersial. Yang dilarang adalah **menjual berkas font itu sendiri**.
- Agen verifikasi aplikasi sudah memeriksa bahwa font pada logo dan panduan berasal dari daftar font berlisensi.

### A5. Motif budaya dan Ekspresi Budaya Tradisional (EBT)

- Motif tradisional (batik, ukiran, tenun) dapat termasuk **EBT** yang dipegang negara untuk komunitasnya (UU 28/2014 Pasal 38). Pemakaian komersial wajib memperhatikan nilai yang hidup di masyarakat pengembannya.
- Praktik aman: ambil **prinsip visualnya** (ritme, kerapatan, arah, ruang negatif), jangan menyalin motif utuh. Sistem logo aplikasi sudah diarahkan seperti ini.
- Bila klien ingin memakai motif tertentu secara utuh, tanyakan asal-usulnya, cantumkan atribusi, dan pertimbangkan berkonsultasi dengan komunitas atau ahli.

### A6. Pelindungan data pribadi (UU 27/2022, berlaku penuh sejak 17 Oktober 2024)

Konsultan yang menyimpan dan mengolah data klien berperan sebagai **pengendali data pribadi**.

**Data apa yang diproses aplikasi**
- Data usaha: nama usaha, bidang, produk, target pasar, gaya, warna.
- Brief pembeda: cerita/makna nama (dapat memuat **nama orang**, mis. nama pendiri atau keluarga), pesaing, kesan yang dihindari.
- Nama konsultan (pewawancara).

**Kewajiban yang relevan**
- Beri tahu klien bahwa data wawancara diolah layanan AI, untuk tujuan apa, dan dapatkan **persetujuannya**.
- **Transfer ke luar negeri (Pasal 56):** penyedia model AI (GitHub/Microsoft, OpenAI) berada di luar Indonesia. Transfer hanya boleh bila negara penerima punya pelindungan setara atau lebih tinggi; bila tidak, harus ada pelindungan yang memadai dan mengikat; bila tidak juga, **wajib persetujuan subjek data** [7]. Cara paling sederhana: minta persetujuan tertulis klien (templat di Bagian E).
- **Minimalkan data:** jangan memasukkan NIK, alamat rumah, nomor telepon, atau data pribadi lain yang tidak dibutuhkan untuk merancang logo.
- Hapus proyek klien bila sudah tidak diperlukan atau bila klien meminta (tombol **Hapus** di aplikasi).

### A7. Etika dan transparansi AI

- **SE Menkominfo 9/2023** tentang Etika Kecerdasan Artifisial menekankan inklusivitas, **transparansi**, kemanusiaan, dan keamanan, serta meminta pelaku usaha memiliki kebijakan internal tentang data dan etika AI [8].
- Praktik yang disarankan:
  - beri tahu klien secara terbuka bahwa logo dirancang dengan bantuan AI;
  - pastikan ada **peninjauan manusia** sebelum logo diserahkan;
  - siapkan diri untuk kewajiban pelabelan konten AI bila RUU Hak Cipta disahkan.

### A8. Perjanjian dengan klien

Agar tidak ada sengketa di kemudian hari, perjanjian layanan sebaiknya memuat:
1. pernyataan bahwa logo dirancang dengan bantuan AI dan ditinjau konsultan;
2. bahwa hak cipta atas bagian buatan AI **mungkin tidak diakui** hukum, dan perlindungan dilakukan lewat pendaftaran merek;
3. siapa yang mendaftarkan merek dan menanggung biayanya, dan atas nama siapa (sebaiknya **atas nama klien**);
4. bahwa konsultan sudah melakukan pemeriksaan kemiripan secara wajar, tetapi **tidak menjamin** merek pasti diterima DJKI;
5. persetujuan pengolahan data pribadi oleh layanan AI di luar negeri;
6. pengalihan semua hak yang dimiliki konsultan atas hasil kerja kepada klien setelah pelunasan.

Contoh kalimat ada di Bagian E.

---

## BAGIAN B. SEGI KEAMANAN

### B1. Keamanan aplikasi (kondisi saat ini)

**Yang sudah ada**

| Perlindungan | Keterangan | Lokasi kode |
|---|---|---|
| Hanya bisa diakses dari komputer sendiri | Server menolak dijalankan di alamat selain `127.0.0.1`/`localhost` | `app/core/config.py` |
| Penolakan host asing | `TrustedHostMiddleware` hanya menerima host lokal | `app/main.py` |
| Perlindungan lintas situs (CSRF) | Permintaan POST/PUT/PATCH/DELETE dari situs lain ditolak | `app/main.py` |
| Content Security Policy | Hanya skrip, gaya, dan koneksi dari aplikasi sendiri; tidak bisa disematkan di situs lain | `app/main.py` |
| Header keamanan | `nosniff`, `no-referrer`, tanpa halaman dokumentasi API publik | `app/main.py` |
| Validasi masukan | Semua isian dibatasi panjang dan format; isian tak dikenal ditolak | `app/api/routes.py`, `app/models.py` |
| Logo SVG aman | Teks di-*escape*; simbol hanya berisi bentuk tervalidasi, tanpa skrip atau tautan | `app/render/logo.py`, `app/render/free.py` |
| Sesi AI terisolasi | Sesi Copilot tanpa alat, menolak semua izin, dan tidak membaca berkas komputer | `app/core/copilot_backend.py` |
| Rahasia tidak ikut tersimpan di kode | `.env` dikecualikan di `.gitignore` | `.gitignore` |

**Keterbatasan yang perlu diketahui**
- **Belum ada login pengguna.** Siapa pun yang memakai komputer yang sama dapat membuka semua proyek. Jangan jalankan aplikasi di komputer bersama, dan kunci layar saat ditinggal.
- **Basis data tidak terenkripsi.** Proyek tersimpan di `runtime/` (SQLite dan berkas gambar). Aktifkan enkripsi disk (BitLocker di Windows).
- **Tautan pantau klien** (`/pantau/<token>`) bersifat "siapa pun yang punya tautan bisa melihat". Tokennya acak dan sulit ditebak, tetapi jangan dibagikan di grup publik. Saat ini tautan hanya bisa dibuka dari komputer konsultan kecuali dipasang *reverse proxy*.
- **Jangan membuka aplikasi ke internet** tanpa *reverse proxy* berautentikasi dan HTTPS.

### B2. Data yang keluar dari komputer

| Tujuan | Data yang dikirim | Kapan |
|---|---|---|
| GitHub Copilot (model bahasa, saat ini `claude-opus-5.5`) | Profil usaha, brief pembeda, strategi, rancangan logo, **gambar logo** untuk ditinjau | Setiap langkah AI (strategi, ideasi, sketsa, tinjauan, revisi, panduan) |
| OpenAI (hanya bila `IMAGE_MODE` diaktifkan) | Prompt deskripsi logo | Saat membuat konsep dengan model gambar |
| RDAP Verisign dan PANDI | Variasi **nama domain** dari nama usaha | Saat agen verifikasi dijalankan |
| Arquivo.pt dan TikTok oEmbed | **Nama akun** turunan nama usaha | Saat agen verifikasi dijalankan |

Agen verifikasi **tidak** mengirim isi wawancara, hanya nama usaha, variasi domain, dan nama akun.

### B3. Kredensial dan akun

- Login Copilot disimpan oleh Copilot CLI di akun Windows Anda. Jangan berbagi akun Windows.
- Bila memakai kunci API (mis. OpenAI), simpan **hanya di `.env`**, jangan di kode atau pesan chat. Ganti kunci segera bila pernah terlihat orang lain.
- Pantau pemakaian akun Copilot atau OpenAI untuk mendeteksi pemakaian yang tidak wajar.

### B4. Cadangan dan pemulihan

- Cadangkan folder `runtime/` secara berkala ke penyimpanan terenkripsi.
- Folder `runtime/cadangan-*` berisi cadangan tampilan lama, bukan data proyek.
- Uji pemulihan sesekali, jangan hanya mencadangkan.

### B5. Kebiasaan aman sehari-hari
1. Jalankan aplikasi hanya di laptop pribadi konsultan.
2. Perbarui Windows, browser, dan dependensi (`uv sync`) secara berkala.
3. Jangan memasukkan data pribadi yang tidak diperlukan ke formulir wawancara.
4. Hapus proyek uji coba dan proyek klien yang sudah selesai dan tidak diperlukan.
5. Kirim berkas logo ke klien lewat kanal yang aman (bukan grup publik).

---

## BAGIAN C. SEGI PENTING LAINNYA

### C1. Keunikan dan risiko kemiripan

- Simbol di aplikasi **dibangun dari bentuk geometris lewat kode** (lingkaran, busur, garis, operasi boolean), bukan digambar model gambar yang dilatih dari jutaan gambar. Ini **menurunkan** peluang meniru karya orang lain, tetapi **tidak menghapusnya**: bentuk sederhana (lingkaran, huruf awal) bisa kebetulan mirip logo lain.
- Yang sudah diperiksa otomatis:
  - Art Director AI memeriksa makna tak sengaja dan kemiripan dengan lambang negara atau merek terkenal;
  - tahap ideasi membuang objek klise bidang usaha;
  - agen verifikasi membandingkan ikon dengan ikon proyek klien lain di aplikasi (sidik visual).
- Yang **belum** otomatis dan **wajib manual**: pencarian **logo** (bukan hanya nama) di PDKI pada kelas yang sama.
- Risiko lebih tinggi bila `IMAGE_MODE` dialihkan ke model gambar, karena model gambar bisa meniru gaya atau bentuk dari data pelatihannya.

### C2. Mutu dan peninjauan manusia

- Logo adalah **draf profesional**, bukan produk akhir tanpa tinjauan. Skor Art Director AI saat ini umumnya 5–7 dari 10.
- Konsultan atau desainer sebaiknya meninjau:
  - ejaan nama dan keterbacaan;
  - tampilan pada ukuran kecil (ikon media sosial, stempel);
  - versi hitam-putih;
  - kecocokan dengan cerita dan karakter usaha klien.
- Peninjauan dan modifikasi manusia juga **memperkuat klaim hak cipta** (A1).

### C3. Kesiapan berkas teknis

- **logo_penuh.svg** sudah berupa jalur vektor (tulisan diubah menjadi bentuk), jadi tampil sama di komputer mana pun.
- **logo_penuh_sumber.svg** masih memakai teks dengan font; dipakai desainer yang ingin mengedit. Pastikan font terpasang.
- Tersedia versi warna, hitam, putih, ikon, favicon, dan foto profil media sosial.
- Untuk pendaftaran merek, siapkan gambar logo yang jelas dengan latar putih (PNG atau JPG).

### C4. Transparansi kepada klien

- Jelaskan bahwa logo dirancang dengan bantuan AI, ditinjau konsultan, dan bahwa perlindungan dilakukan lewat merek.
- Jelaskan bahwa hasil AI bisa tidak unik secara mutlak, dan bahwa pemeriksaan PDKI sudah atau perlu dilakukan.
- Sampaikan juga hal yang **bukan** layanan aplikasi: aplikasi tidak mengajukan pendaftaran ke DJKI dan tidak menjamin merek diterima.

### C5. Ketergantungan layanan dan biaya

- Pembuatan logo bergantung pada layanan Copilot. Bila layanan terganggu, kuota habis, atau syaratnya berubah, aplikasi otomatis memakai jalur cadangan (rancangan templat) dan mutunya turun.
- Satu proyek memakai banyak panggilan model (ideasi, sketsa, turnamen, perbaikan). Pantau kuota atau tagihan akun.
- Syarat layanan penyedia AI dapat berubah. Periksa ulang ketentuan kepemilikan hasil (A3) setidaknya setahun sekali.

---

## BAGIAN D. DAFTAR PERIKSA SEBELUM MENYERAHKAN LOGO

**Hukum**
- [ ] Klien sudah setuju datanya diolah layanan AI di luar negeri (Bagian E2).
- [ ] Nama usaha sudah dicek di PDKI pada kelas yang sama.
- [ ] **Logo** sudah dicek di PDKI pada kelas yang sama (pencarian gambar/unsur figuratif).
- [ ] Logo tidak meniru lambang negara, daerah, instansi, atau merek terkenal.
- [ ] Logo tidak menyalin motif budaya utuh tanpa atribusi.
- [ ] Klien tahu cara dan biaya pendaftaran merek (UMK Rp500.000 per kelas).
- [ ] Perjanjian layanan memuat klausul AI dan hak (Bagian E1).

**Keamanan**
- [ ] Data pribadi yang tidak diperlukan tidak dimasukkan ke formulir.
- [ ] Berkas dikirim lewat kanal yang aman.
- [ ] Proyek dihapus atau diarsipkan sesuai kesepakatan dengan klien.

**Mutu**
- [ ] Ejaan nama benar dan terbaca pada ukuran kecil.
- [ ] Versi hitam-putih dan ikon tetap jelas.
- [ ] Sudah ditinjau dan, bila perlu, dimodifikasi oleh konsultan atau desainer.
- [ ] Laporan Verifikasi Brand (PDF) sudah dibuat dan disimpan.

---

## BAGIAN E. CONTOH KALIMAT UNTUK KLIEN DAN KONTRAK

Sesuaikan dengan kebutuhan dan, bila memungkinkan, mintakan tinjauan ahli hukum.

### E1. Klausul perjanjian layanan

> **Penggunaan Kecerdasan Artifisial.** Konsep logo dirancang dengan bantuan perangkat kecerdasan artifisial (AI) dan ditinjau serta disempurnakan oleh Konsultan. Klien memahami bahwa menurut ketentuan hukum yang berlaku, bagian karya yang dihasilkan sepenuhnya oleh AI mungkin tidak memperoleh pelindungan hak cipta, sehingga pelindungan logo dilakukan melalui pendaftaran merek di Direktorat Jenderal Kekayaan Intelektual.
>
> **Pemeriksaan dan Jaminan.** Konsultan telah melakukan pemeriksaan kemiripan nama dan logo secara wajar pada pangkalan data PDKI. Konsultan tidak menjamin permohonan merek pasti diterima atau bebas dari keberatan pihak lain.
>
> **Pengalihan Hak.** Setelah pelunasan, Konsultan mengalihkan kepada Klien seluruh hak yang dimiliki Konsultan atas logo dan berkas turunannya, dan tidak akan memakai atau menjual logo yang sama kepada pihak lain.

### E2. Persetujuan pengolahan data

> Saya menyetujui bahwa informasi usaha yang saya berikan dalam wawancara (nama usaha, bidang, produk, target pasar, preferensi, serta cerita usaha) diolah oleh layanan kecerdasan artifisial yang servernya dapat berada di luar Indonesia, semata-mata untuk merancang identitas merek saya. Saya dapat meminta penghapusan data proyek saya kapan saja.
>
> Nama: ____________ Tanggal: ____________ Tanda tangan: ____________

### E3. Penjelasan singkat untuk klien (lisan atau WhatsApp)

> Logo Bapak/Ibu dirancang dengan bantuan AI dan sudah kami tinjau. Logonya boleh langsung dipakai. Supaya tidak bisa ditiru atau diklaim orang lain, sebaiknya segera didaftarkan sebagai merek di DJKI; untuk usaha mikro dan kecil biayanya Rp500.000 per kelas. Kami sudah mengecek nama dan logonya di pangkalan data merek, tetapi keputusan akhir tetap ada di DJKI.

---

## BAGIAN F. TANYA JAWAB

**Apakah klien boleh mencetak logo di kemasan dan menjualnya?**
Boleh. Tidak ada larangan memakai logo buatan AI untuk komersial. Font juga berlisensi komersial.

**Jika ada orang meniru logo klien, apa yang bisa dilakukan?**
Bila logo sudah terdaftar sebagai merek, klien dapat menggugat atau melaporkan pelanggaran merek. Bila belum terdaftar dan logonya murni AI, posisi klien lemah. Karena itu pendaftaran merek sangat disarankan.

**Jika logo ternyata mirip merek orang lain?**
Hentikan pemakaian dan rancang ulang sebelum dicetak massal. Bila sudah dipakai, berkonsultasilah dengan konsultan KI. Pemeriksaan PDKI sebelum penyerahan adalah pencegahan terbaik.

**Apakah konsultan boleh memakai logo yang sama untuk klien lain?**
Tidak boleh. Selain merusak kepercayaan, itu dapat menimbulkan sengketa merek. Agen verifikasi aplikasi membandingkan ikon antarproyek untuk mencegahnya.

**Apakah perlu menulis "dibuat dengan AI" di logo?**
Tidak di logonya. Saat ini belum ada kewajiban pelabelan di Indonesia, tetapi transparansi kepada klien dianjurkan (SE 9/2023) dan pelabelan mungkin diwajibkan lewat RUU Hak Cipta.

---

## Sumber

1. DJKI, *Pemerintah: AI Bukan Pengganti Manusia dalam Penciptaan Karya* (Mei 2026): <https://www.dgip.go.id/artikel/detail-artikel-berita/pemerintah-ai-bukan-pengganti-manusia-dalam-penciptaan-karya?kategori=pengumuman>
2. US Copyright Office, *Copyright and Artificial Intelligence, Part 2: Copyrightability* (Januari 2025): <https://www.copyright.gov/ai/Copyright-and-Artificial-Intelligence-Part-2-Copyrightability-Report.pdf>
3. DJKI, *DJKI Sesuaikan Tarif Merek, UMK Tetap Dapat Keringanan* (Juli 2026): <https://www.dgip.go.id/artikel/detail-artikel-berita/djki-sesuaikan-tarif-merek-umk-tetap-dapat-keringanan?kategori=pengumuman>
4. DJKI, *Biaya Merek*: <https://www.dgip.go.id/menu-utama/merek/biaya>
5. GitHub, *GitHub Copilot Product Specific Terms*: <https://github.com/customer-terms>
6. OpenAI, *Terms of Use* (bagian *Content*): <https://openai.com/policies/terms-of-use>
7. UU 27/2022 tentang Pelindungan Data Pribadi, Pasal 56; keterangan ahli di MK: <https://www.mkri.id/berita/ahli-uu-pdp-berlaku-secara-teritorial-maupun-ekstra-teritorial-24021>
8. Surat Edaran Menkominfo Nomor 9 Tahun 2023 tentang Etika Kecerdasan Artifisial: <https://jdih.komdigi.go.id/produk_hukum/view/id/883/t/surat+edaran+menteri+komunikasi+dan+informatika+nomor+9+tahun+2023>
9. UU 20/2016 tentang Merek dan Indikasi Geografis (Pasal 20, 21, 35); UU 28/2014 tentang Hak Cipta (Pasal 38 tentang EBT).
10. Pangkalan Data Kekayaan Intelektual (PDKI): <https://pdki-indonesia.dgip.go.id>; pendaftaran merek online: <https://merek.dgip.go.id>
11. Kajian internal proyek: `docs/studi-literatur-logo.md` (bagian 8.6 dan 9), `docs/studi-literatur-konstruksi-logo.md`.
