"""Laporan Verifikasi Brand (PDF): ringkasan status, ketersediaan nama, keabsahan hasil AI, langkah berikutnya, dan catatan metode."""
import io
from datetime import datetime

from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from app.modules.guideline import FLOOR, MARGIN, PAGE_H, PAGE_W, safe, wrap
from app.verifikasi.periksa import STATUS_KESELURUHAN

DARK, LIME, INK, MUTED = HexColor("#09090B"), HexColor("#A3E635"), HexColor("#1F2937"), Color(.42, .45, .50)
BADGE = {"lulus": ("LULUS", "#16A34A"), "peringatan": ("CATATAN", "#D97706"), "gagal": ("GAGAL", "#DC2626"), "manual": ("MANUAL", "#2563EB")}
VERDICT = {"lulus": ("#16A34A", "Tidak ditemukan masalah pada pemeriksaan di laporan ini."),
           "lulus_dengan_catatan": ("#D97706", "Ada catatan atau pemeriksaan manual yang perlu ditindaklanjuti."),
           "gagal": ("#DC2626", "Ada temuan berat yang sebaiknya diperbaiki sebelum nama atau logo dipakai.")}
DOMAIN_STATUS = {"bebas": ("Bebas", "#16A34A"), "terdaftar": ("Terdaftar", "#DC2626"), "tidak_diketahui": ("Tidak terjawab", "#2563EB")}
CATATAN = (
    "Laporan ini pemeriksaan awal otomatis dan bukan nasihat hukum. Keputusan pendaftaran merek ada pada DJKI.",
    "Hasil hanya berlaku pada tanggal pemeriksaan. Domain, akun, dan merek dapat berubah kapan saja; periksa ulang sebelum mendaftar.",
    "Daftar merek terkenal pada pemeriksaan kemiripan terbatas dan bukan pangkalan data merek. \"Tidak ditemukan\" tidak berarti nama aman.",
    "Hasil arsip web bukan data register merek terkini. Profil TikTok membuktikan keberadaan akun saja. Catatan konsultan ditandai terpisah.",
    "Dasar penilaian nama: UU No. 20 Tahun 2016 tentang Merek dan Indikasi Geografis (Pasal 20 dan 21).",
)
SUMBER = ("Domain: RDAP resmi Verisign (.com dan .net) dan PANDI (.id), dicek pada tanggal laporan.",
          "Kemiripan, kata umum, kata yang diatur, klaim teks, font, dan keunikan ikon: aturan dan data lokal Kawan Brand.",
          "Sidik berkas: SHA-256 berkas yang diperiksa, untuk memastikan berkas yang diterima sama dengan yang diperiksa.")


def stamp(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M UTC")
    except ValueError:
        return iso


def draw_mark(pdf, x: float, y: float, size: float) -> None:
    """Ikon K Kawan Brand: kotak limau berujung bulat dengan huruf K hitam."""
    scale = size / 64
    pdf.setFillColor(LIME)
    pdf.roundRect(x, y, size, size, 16 * scale, stroke=0, fill=1)
    pdf.setStrokeColor(DARK)
    pdf.setLineWidth(6 * scale)
    pdf.setLineCap(1)
    pdf.setLineJoin(1)
    point = lambda px, py: (x + px * scale, y + (64 - py) * scale)
    pdf.line(*point(24, 16), *point(24, 48))
    path = pdf.beginPath()
    path.moveTo(*point(43, 16))
    path.lineTo(*point(24, 32))
    path.lineTo(*point(43, 48))
    pdf.drawPath(path, stroke=1, fill=0)


class Report:
    def __init__(self, state: dict, result: dict):
        self.state, self.result = state, result
        self.name = state["profil"]["nama_usaha"]
        self.buffer = io.BytesIO()
        # Tanpa kompresi agar teks laporan dapat dicari dan diperiksa di pengujian.
        self.pdf = canvas.Canvas(self.buffer, pagesize=A4, pageCompression=0)
        self.pdf.setTitle(safe(f"Laporan Verifikasi Brand {self.name}"))
        self.pdf.setAuthor("Kawan Brand")
        self.y = 0.0

    # ---------- kerangka halaman ----------
    def footer(self) -> None:
        self.pdf.setFillColor(MUTED)
        self.pdf.setFont("Helvetica", 8)
        self.pdf.drawString(MARGIN, 26, "Pemeriksaan awal otomatis, bukan nasihat hukum.")
        self.pdf.drawRightString(PAGE_W - MARGIN, 26, f"Halaman {self.pdf.getPageNumber()}")

    def chrome(self) -> None:
        pdf = self.pdf
        pdf.setFillColor(DARK)
        pdf.rect(0, PAGE_H - 8, PAGE_W, 8, stroke=0, fill=1)
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica", 8)
        pdf.drawString(MARGIN, PAGE_H - 28, safe(f"Kawan Brand | Laporan Verifikasi Brand | {self.name}"))
        self.footer()

    def new_page(self) -> None:
        self.pdf.showPage()
        self.chrome()
        self.y = PAGE_H - 60

    def room(self, need: float) -> None:
        if self.y - need < FLOOR:
            self.new_page()

    # ---------- elemen ----------
    def heading(self, text: str) -> None:
        self.room(56)
        self.y -= 8
        self.pdf.setFillColor(DARK)
        self.pdf.setFont("Helvetica-Bold", 14)
        self.pdf.drawString(MARGIN, self.y, safe(text))
        self.pdf.setStrokeColor(LIME)
        self.pdf.setLineWidth(2)
        self.pdf.line(MARGIN, self.y - 6, MARGIN + 40, self.y - 6)
        self.y -= 26

    def paragraph(self, text: str, size: float = 10, font: str = "Helvetica", indent: float = 0, color=INK, gap: float = 4) -> None:
        for line in wrap(text, font, size, PAGE_W - 2 * MARGIN - indent):
            self.room(size * 1.5)
            self.pdf.setFont(font, size)
            self.pdf.setFillColor(color)
            self.pdf.drawString(MARGIN + indent, self.y, line)
            self.y -= size * 1.45
        self.y -= gap

    def bullets(self, items, size: float = 9.5, numbered: bool = True) -> None:
        for number, text in enumerate(items, 1):
            lines = wrap(text, "Helvetica", size, PAGE_W - 2 * MARGIN - 18)
            self.room(len(lines) * size * 1.45 + 4)
            self.pdf.setFillColor(MUTED)
            self.pdf.setFont("Helvetica-Bold", size)
            self.pdf.drawString(MARGIN, self.y, f"{number}." if numbered else "-")
            for line in lines:
                self.pdf.setFont("Helvetica", size)
                self.pdf.setFillColor(INK)
                self.pdf.drawString(MARGIN + 18, self.y, line)
                self.y -= size * 1.45
            self.y -= 3

    def check_row(self, item: dict) -> None:
        width = PAGE_W - 2 * MARGIN - 82
        detail = wrap(item["detail"], "Helvetica", 9, width)
        advice = wrap("Saran: " + item["saran"], "Helvetica-Oblique", 8.5, width) if item.get("saran") and item["status"] != "lulus" else []
        height = 24 + len(detail) * 12 + len(advice) * 11 + (14 if item.get("bukti") else 0) + 12
        self.room(height)
        pdf, top = self.pdf, self.y
        label, hex_color = BADGE[item["status"]]
        pdf.setFillColor(HexColor(hex_color))
        pdf.roundRect(MARGIN, top - 13, 70, 14, 3, stroke=0, fill=1)
        pdf.setFillColor(white)
        pdf.setFont("Helvetica-Bold", 7.5)
        pdf.drawCentredString(MARGIN + 35, top - 9, label)
        pdf.setFillColor(DARK)
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(MARGIN + 82, top - 10, safe(item["judul"]))
        y = top - 25
        for line in detail:
            pdf.setFont("Helvetica", 9)
            pdf.setFillColor(INK)
            pdf.drawString(MARGIN + 82, y, line)
            y -= 12
        for line in advice:
            pdf.setFont("Helvetica-Oblique", 8.5)
            pdf.setFillColor(MUTED)
            pdf.drawString(MARGIN + 82, y, line)
            y -= 11
        if item.get("bukti"):
            pdf.setFont("Helvetica-Bold", 9)
            pdf.drawString(MARGIN + 82, y, "Lihat bukti sumber")
            pdf.linkURL(item["bukti"], (MARGIN + 82, y - 2, MARGIN + 170, y + 9), relative=0)
            y -= 14
        pdf.setStrokeColor(Color(.88, .89, .91))
        pdf.setLineWidth(.5)
        pdf.line(MARGIN, y + 2, PAGE_W - MARGIN, y + 2)
        self.y = y - 10

    def table(self, headers: list[str], rows: list[list], widths: list[float]) -> None:
        """Baris berisi teks atau pasangan (teks, warna). Tiap baris utuh pada satu halaman."""
        pdf = self.pdf
        self.room(40)
        pdf.setFillColor(DARK)
        pdf.rect(MARGIN, self.y - 14, sum(widths), 16, stroke=0, fill=1)
        pdf.setFillColor(white)
        pdf.setFont("Helvetica-Bold", 8)
        x = MARGIN
        for header, width in zip(headers, widths):
            pdf.drawString(x + 4, self.y - 9, safe(header))
            x += width
        self.y -= 18
        for index, row in enumerate(rows):
            cells = [cell if isinstance(cell, tuple) else (cell, None) for cell in row]
            wrapped = [wrap(text, "Helvetica", 8.5, width - 8) or [""] for (text, _), width in zip(cells, widths)]
            height = max(len(lines) for lines in wrapped) * 11 + 6
            self.room(height + 4)
            if index % 2:
                pdf.setFillColor(Color(.96, .97, .98))
                pdf.rect(MARGIN, self.y - height + 3, sum(widths), height, stroke=0, fill=1)
            x = MARGIN
            for ((_, tint), lines), width in zip(zip(cells, wrapped), widths):
                pdf.setFillColor(HexColor(tint) if tint else INK)
                pdf.setFont("Helvetica-Bold" if tint else "Helvetica", 8.5)
                for offset, line in enumerate(lines):
                    pdf.drawString(x + 4, self.y - 7 - offset * 11, line)
                x += width
            self.y -= height
        self.y -= 10

    # ---------- halaman pertama ----------
    def cover(self) -> None:
        pdf, result = self.pdf, self.result
        pdf.setFillColor(DARK)
        pdf.rect(0, PAGE_H - 120, PAGE_W, 120, stroke=0, fill=1)
        draw_mark(pdf, MARGIN, PAGE_H - 88, 44)
        pdf.setFillColor(white)
        pdf.setFont("Helvetica-Bold", 20)
        pdf.drawString(MARGIN + 58, PAGE_H - 62, "Kawan Brand")
        pdf.setFillColor(LIME)
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(MARGIN + 58, PAGE_H - 80, "LAPORAN VERIFIKASI BRAND")
        pdf.setFillColor(white)
        pdf.setFont("Helvetica", 8.5)
        pdf.drawRightString(PAGE_W - MARGIN, PAGE_H - 62, safe(stamp(result["waktu"])))
        pdf.drawRightString(PAGE_W - MARGIN, PAGE_H - 76, safe(f"Kode referensi {result['kode']}"))
        pdf.setFillColor(DARK)
        size = 28
        while stringWidth(safe(self.name), "Helvetica-Bold", size) > PAGE_W - 2 * MARGIN and size > 14:
            size -= 1
        pdf.setFont("Helvetica-Bold", size)
        pdf.drawString(MARGIN, PAGE_H - 168, safe(self.name))
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica", 10)
        scope = "Verifikasi lengkap (paket brand selesai)" if result["lengkap"] else "Verifikasi awal (konsep belum dipilih atau paket belum selesai)"
        pdf.drawString(MARGIN, PAGE_H - 188, safe(f"{scope}. Peninjau: {result['peninjau']}."))
        color, line = VERDICT[result["status"]]
        pdf.setFillColor(HexColor(color))
        pdf.roundRect(MARGIN, PAGE_H - 282, PAGE_W - 2 * MARGIN, 72, 8, stroke=0, fill=1)
        pdf.setFillColor(white)
        pdf.setFont("Helvetica-Bold", 20)
        pdf.drawString(MARGIN + 18, PAGE_H - 242, safe(STATUS_KESELURUHAN[result["status"]].upper()))
        pdf.setFont("Helvetica", 10)
        pdf.drawString(MARGIN + 18, PAGE_H - 262, safe(line))
        box = (PAGE_W - 2 * MARGIN - 30) / 4
        for index, key in enumerate(("lulus", "peringatan", "gagal", "manual")):
            label, tint = BADGE[key]
            x = MARGIN + index * (box + 10)
            pdf.setFillColor(Color(.96, .97, .98))
            pdf.roundRect(x, PAGE_H - 340, box, 44, 6, stroke=0, fill=1)
            pdf.setFillColor(HexColor(tint))
            pdf.setFont("Helvetica-Bold", 20)
            pdf.drawString(x + 12, PAGE_H - 322, str(result["hitung"][key]))
            pdf.setFillColor(MUTED)
            pdf.setFont("Helvetica", 8)
            pdf.drawString(x + 40, PAGE_H - 322, {"lulus": "lulus", "peringatan": "catatan", "gagal": "gagal", "manual": "periksa manual"}[key])
        self.y = PAGE_H - 370
        self.pdf.setFont("Helvetica-Bold", 12)
        pdf.setFillColor(DARK)
        pdf.drawString(MARGIN, self.y, "Ringkasan")
        self.y -= 18
        for text in result["ringkasan"]:
            self.paragraph("- " + text, 10, indent=4, gap=2)

    # ---------- isi ----------
    def body(self) -> None:
        result = self.result
        self.heading("1. Ketersediaan nama")
        decision = result["nama"].get("keputusan")
        if decision:
            self.paragraph(decision["pesan"], 10, "Helvetica-Bold", gap=4)
        for item in result["nama"]["pemeriksaan"]:
            self.check_row(item)
            if item["id"] == "domain" and result["nama"]["domain"]:
                rows = [[row["domain"], DOMAIN_STATUS[row["status"]], "; ".join(filter(None, [
                    row["varian"] + (", domain utama" if row["utama"] else ""),
                    f"terdaftar sejak {row['sejak']}" if row.get("sejak") else "", row.get("catatan") or ""]))]
                        for row in result["nama"]["domain"]]
                self.table(["Domain", "Status", "Keterangan"], rows, [150, 80, PAGE_W - 2 * MARGIN - 230])
        self.heading("2. Keabsahan hasil kerja")
        self.paragraph(f"Cakupan: {result['cakupan']}.", 9, color=MUTED)
        for item in result["hasil_ai"]["pemeriksaan"]:
            self.check_row(item)
        if result["hasil_ai"]["klaim"]:
            self.paragraph("Rincian klaim yang perlu dicek", 10, "Helvetica-Bold", gap=2)
            self.table(["Bagian", "Kutipan", "Jenis"], [[item["bagian"], item["kutipan"], item["jenis"]] for item in result["hasil_ai"]["klaim"]],
                       [130, 200, PAGE_W - 2 * MARGIN - 330])
        if result["hasil_ai"]["sidik"]:
            self.paragraph("Sidik berkas (SHA-256, 24 karakter pertama)", 10, "Helvetica-Bold", gap=2)
            self.table(["Berkas", "Sidik", "Ukuran"], [[item["path"], item["sha256"][:24], f"{item['ukuran']:,} B".replace(",", ".")]
                                                       for item in result["hasil_ai"]["sidik"]], [200, 200, PAGE_W - 2 * MARGIN - 400])
        self.heading("3. Langkah berikutnya")
        self.bullets(result["langkah"])
        self.heading("4. Catatan penting dan metode")
        self.bullets(CATATAN, 9, numbered=False)
        self.paragraph("Sumber dan metode", 10, "Helvetica-Bold", gap=2)
        self.bullets(SUMBER, 9, numbered=False)

    def build(self) -> tuple[bytes, int]:
        self.footer()
        self.cover()
        self.body()
        pages = self.pdf.getPageNumber()
        self.pdf.save()
        return self.buffer.getvalue(), pages


def build_report(state: dict, result: dict) -> tuple[bytes, int]:
    """(PDF, jumlah halaman) laporan untuk hasil verifikasi yang sudah lengkap."""
    return Report(state, result).build()
