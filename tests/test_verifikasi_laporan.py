"""Laporan PDF Verifikasi Brand: isi, paginasi, dan ketahanan terhadap teks tak lazim."""
import re

import pytest

from app.verifikasi.laporan import VERDICT, build_report
from app.verifikasi.periksa import check, overall, tally

NAME_ITEMS = [
    check("domain", "Ketersediaan domain (RDAP)", "peringatan", "Terdaftar: kopisenja.com (sejak 2021-03-04).", "Periksa pemiliknya."),
    check("generik", "Daya pembeda nama", "lulus", "Bagian khas nama: senja."),
    check("manual_pdki", "Cek manual: PDKI (DJKI)", "manual", "Belum diperiksa."),
]
AI_ITEMS = [
    check("font_logo", "Lisensi font pada logo", "gagal", "k1 Minimalis: font tanpa lisensi.", "Ganti dengan font berlisensi terbuka."),
    check("qc_logo", "Pemeriksaan teknis logo", "lulus", "Konsep k1 versi 1: 6 lulus."),
]
PASSED = [check("a", "Pemeriksaan A", "lulus", "Baik.")]
NOTED = [check("b", "Pemeriksaan B", "peringatan", "Ada catatan.", "Tindak lanjuti.")]


def report_input(name="Kopi Senja", claims=0, steps=4, complete=True, name_items=NAME_ITEMS, ai_items=AI_ITEMS):
    everything = [*name_items, *ai_items]
    rows = [{"domain": "kopisenja.com", "varian": "tanpa spasi", "utama": True, "status": "terdaftar", "sejak": "2021-03-04", "catatan": ""},
            {"domain": "kopisenja.id", "varian": "tanpa spasi", "utama": True, "status": "bebas", "sejak": None, "catatan": ""},
            {"domain": "kopisenja.my.id", "varian": "tanpa spasi", "utama": False, "status": "tidak_diketahui", "sejak": None, "catatan": "RDAP menjawab HTTP 429."}]
    result = {
        "waktu": "2026-11-10T08:30:00+00:00", "peninjau": "Arfan", "lengkap": complete, "konsep": "k1" if complete else None,
        "cakupan": "konsep terpilih k1", "status": overall(everything), "hitung": tally(everything),
        "nama": {"status": overall(name_items), "pemeriksaan": name_items, "domain": rows,
                 "keputusan": {"status": "harus_ganti", "alasan": [], "pesan": "Nama ini sudah dipakai pihak lain, jadi harus diganti."}},
        "hasil_ai": {"status": overall(ai_items), "pemeriksaan": ai_items,
                     "klaim": [{"bagian": f"Tagline {number}", "kutipan": "terbaik", "jenis": "superlatif", "saran": "Buktikan."} for number in range(1, claims + 1)],
                     "sidik": [{"path": "ekspor/logo_penuh.svg", "sha256": "ab" * 32, "ukuran": 12345}]},
        "langkah": [f"Langkah {number}: perbaiki temuan ini dengan teliti dan cukup panjang agar kalimatnya terbungkus ke baris berikutnya pada halaman."
                    for number in range(1, steps + 1)],
        "ringkasan": ['Nama "Kopi Senja": perlu perbaikan.', "Hasil agent AI: perlu perbaikan."], "kode": "VB-TEST0001", "tanda": {},
    }
    return {"profil": {"nama_usaha": name}, "verifikasi": {}}, result


def pages_of(pdf: bytes) -> int:
    return len(re.findall(rb"/Type /Page\b", pdf))


def test_laporan_memuat_penilaian_dan_ringkasan_tanpa_harga():
    state, result = report_input()
    pdf, pages = build_report(state, result)
    assert pdf.startswith(b"%PDF") and pdf.rstrip().endswith(b"%%EOF") and pages == pages_of(pdf) >= 2
    for text in (b"LAPORAN VERIFIKASI BRAND", b"Kode referensi VB-TEST0001", b"PERLU PERBAIKAN", b"Kopi Senja", b"1. Ketersediaan nama",
                 b"2. Keabsahan hasil kerja", b"3. Langkah berikutnya", b"4. Catatan penting dan metode", b"bukan nasihat hukum",
                 b"harus diganti", b"kopisenja.com", b"Tidak terjawab", b"RDAP menjawab HTTP 429.", b"ab" * 12, b"Langkah 4",
                 b"Peninjau: Arfan", b"Verifikasi lengkap"):
        assert text in pdf, text
    assert all(word not in pdf for word in (b"Rp", b"Pembayaran", b"PNBP", b"Paket Lengkap"))


def test_laporan_verifikasi_awal_menyatakan_cakupannya():
    state, result = report_input(complete=False)
    pdf, _ = build_report(state, result)
    assert b"Verifikasi awal" in pdf and b"Verifikasi lengkap" not in pdf


@pytest.mark.parametrize("name_items, ai_items, status", [(PASSED, PASSED, "lulus"), (PASSED, NOTED, "lulus_dengan_catatan"), (NAME_ITEMS, AI_ITEMS, "gagal")])
def test_spanduk_penilaian_sesuai_hasil(name_items, ai_items, status):
    state, result = report_input(name_items=name_items, ai_items=ai_items)
    assert result["status"] == status
    pdf, _ = build_report(state, result)
    assert VERDICT[status][1].encode() in pdf
    assert all(line.encode() not in pdf for key, (_, line) in VERDICT.items() if key != status)


def test_laporan_panjang_dipecah_menjadi_beberapa_halaman_bernomor():
    state, result = report_input(claims=45, steps=20)
    pdf, pages = build_report(state, result)
    assert pages > 3 and pages == pages_of(pdf)
    assert all(f"Halaman {number}".encode() in pdf for number in range(1, pages + 1)) and f"Halaman {pages + 1}".encode() not in pdf
    assert pdf.count(b"Tagline 45") >= 1 and b"Langkah 20" in pdf


@pytest.mark.parametrize("name", ['Kopi "Sënja" & <Co> \\ x', "Kopi (Senja)", "Ωmega 数 Kopi", "K" * 40, "Ab"])
def test_nama_tak_lazim_tidak_merusak_laporan(name):
    state, result = report_input(name=name)
    pdf, pages = build_report(state, result)
    assert pdf.startswith(b"%PDF") and pages == pages_of(pdf) >= 2


def test_nama_dengan_tanda_kurung_dilepas_dengan_benar():
    state, result = report_input(name="Kopi (Senja)")
    pdf, _ = build_report(state, result)
    assert b"Kopi \\(Senja\\)" in pdf
