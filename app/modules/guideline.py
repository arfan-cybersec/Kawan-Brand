import io
from datetime import date

from PIL import Image, ImageDraw
from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from app.agents.base import Context, brand_name
from app.agents.knowledge import detect_industry
from app.render import color
from app.render.kit import LogoKit

PAGE_W, PAGE_H = A4
MARGIN = 48
FLOOR = 44
PDKI_URL = "https://pdki-indonesia.dgip.go.id"


def safe(text: str) -> str:
    """Font bawaan PDF hanya mendukung WinAnsi; karakter lain diganti agar tidak rusak."""
    return str(text).encode("cp1252", "replace").decode("cp1252")


def wrap(text: str, font: str, size: float, width: float) -> list[str]:
    lines, current = [], ""
    for word in safe(text).split():
        trial = f"{current} {word}".strip()
        if stringWidth(trial, font, size) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    return lines + ([current] if current else [])


def reader(image: Image.Image) -> ImageReader:
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    buffer.seek(0)
    return ImageReader(buffer)


def hue_shift(image: Image.Image, degrees: int) -> Image.Image:
    alpha = image.getchannel("A")
    hsv = image.convert("RGB").convert("HSV")
    h, s, v = hsv.split()
    h = h.point(lambda value: (value + round(degrees / 360 * 255)) % 256)
    shifted = Image.merge("HSV", (h, s, v)).convert("RGB").convert("RGBA")
    shifted.putalpha(alpha)
    return shifted


class GuidelineModule:
    """Modul kode: menyusun brand guideline PDF beserta tautan pengecekan merek di PDKI."""

    name = "guideline_modul"
    title = "Modul Guideline"

    def run(self, state: dict, ctx: Context) -> dict:
        name = brand_name(state)
        kit = LogoKit(state, ctx)
        palette, strategy = kit.palette, state["strategi"]
        output = io.BytesIO()
        pdf = canvas.Canvas(output, pagesize=A4, pageCompression=1)
        pdf.setTitle(safe(f"Brand Guideline {name}"))
        pdf.setAuthor("Kawan Brand")
        self._cover(pdf, kit, palette, name, strategy)
        self._about(pdf, palette, name, state)
        self._logo_page(pdf, kit, palette, state)
        self._clear_space(pdf, kit, palette)
        self._colors(pdf, state, palette)
        self._typography(pdf, state, palette)
        self._usage(pdf, kit, palette)
        self._voice(pdf, state, palette, name)
        self._notes(pdf, state, palette)
        pages = pdf.getPageNumber()
        pdf.save()
        path = ctx.assets.save(state["id"], "panduan/brand_guideline.pdf", output.getvalue())
        return {"path": path, "halaman": pages, "pdki_url": PDKI_URL, "kelas_nice": self.nice_classes(state)}

    def _page(self, pdf, palette, title: str, number: str):
        pdf.setFillColor(HexColor(palette["primary"]))
        pdf.rect(0, PAGE_H - 10, PAGE_W, 10, stroke=0, fill=1)
        pdf.setFillColor(HexColor(palette["dark"]))
        pdf.setFont("Helvetica", 9)
        pdf.drawString(MARGIN, PAGE_H - 46, safe(number))
        pdf.setFont("Helvetica-Bold", 22)
        pdf.drawString(MARGIN, PAGE_H - 78, safe(title))
        pdf.setFont("Helvetica", 8)
        pdf.setFillColor(Color(.45, .45, .5))
        pdf.drawString(MARGIN, 26, safe("Kawan Brand - draf Brand Guideline otomatis, tinjau sebelum dipakai"))
        pdf.drawRightString(PAGE_W - MARGIN, 26, f"Halaman {pdf.getPageNumber()}")
        pdf.setFillColor(HexColor(palette["dark"]))

    def _paragraph(self, pdf, text, x, y, width, size=11, font="Helvetica", leading=None, fill=None) -> float:
        leading = leading or size * 1.5
        pdf.setFont(font, size)
        if fill:
            pdf.setFillColor(fill)
        for line in wrap(text, font, size, width):
            if y < FLOOR:
                break
            pdf.drawString(x, y, line)
            y -= leading
        return y

    def _heading(self, pdf, palette, title: str, y: float) -> float:
        pdf.setFont("Helvetica-Bold", 12)
        pdf.setFillColor(HexColor(palette["primary"]))
        pdf.drawString(MARGIN, y, safe(title))
        pdf.setFillColor(HexColor(palette["dark"]))
        return y - 20

    def _room(self, pdf, palette, y: float, need: float, title: str, number: str) -> float:
        """Bila sisa halaman tidak cukup, lanjutkan di halaman baru agar teks tidak menimpa footer."""
        if y - need >= FLOOR:
            return y
        pdf.showPage()
        self._page(pdf, palette, f"{title} (lanjutan)", number)
        return PAGE_H - 120

    @staticmethod
    def _block(items: list[str], size: float = 11, width: float = PAGE_W - 2 * MARGIN - 8) -> float:
        """Tinggi judul bagian beserta butirnya, dihitung dari jumlah baris sebenarnya setelah dipenggal."""
        return 20 + sum(len(wrap("- " + item, "Helvetica", size, width)) * size * 1.5 for item in items)

    def _cover(self, pdf, kit, palette, name, strategy):
        pdf.setFillColor(HexColor(palette["primary"]))
        pdf.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
        logo = kit.get("penuh", 900, "putih", palette["primary"])
        width = 330
        height = width * logo.height / logo.width
        if height > 300:
            width, height = width * 300 / height, 300
        pdf.drawImage(reader(logo), (PAGE_W - width) / 2, PAGE_H / 2 - height / 2 + 40, width, height, mask="auto")
        pdf.setFillColor(white)
        pdf.setFont("Helvetica-Bold", 13)
        pdf.drawCentredString(PAGE_W / 2, 250, "BRAND GUIDELINE")
        pdf.setFont("Helvetica", 12)
        pdf.drawCentredString(PAGE_W / 2, 226, safe(strategy["tagline"][0])[:80])
        pdf.setFont("Helvetica", 9)
        pdf.drawCentredString(PAGE_W / 2, 60, safe(f"{name} - {date.today().strftime('%d/%m/%Y')} - dibuat dengan Kawan Brand"))

    def _about(self, pdf, palette, name, state):
        strategy, copy = state["strategi"], state.get("salinan")
        pdf.showPage()
        self._page(pdf, palette, "Tentang brand", "01")
        y = self._paragraph(pdf, strategy["positioning"], MARGIN, PAGE_H - 120, PAGE_W - 2 * MARGIN, 13)
        if copy:
            y = self._heading(pdf, palette, "Cerita brand", y - 18)
            y = self._paragraph(pdf, copy["cerita_merek"], MARGIN, y, PAGE_W - 2 * MARGIN, 11)
        sections = (("Nilai brand", strategy["nilai"]), ("Karakter", strategy["karakter"]), ("Pilihan tagline", strategy["tagline"]))
        for title, items in sections:
            y -= 18
            y = self._room(pdf, palette, y, self._block(items), "Tentang brand", "01")
            pdf.setFont("Helvetica-Bold", 12)
            pdf.setFillColor(HexColor(palette["primary"]))
            pdf.drawString(MARGIN, y, title)
            pdf.setFillColor(HexColor(palette["dark"]))
            y -= 20
            for item in items:
                y = self._paragraph(pdf, "- " + item, MARGIN + 8, y, PAGE_W - 2 * MARGIN - 8, 11)

    def _logo_page(self, pdf, kit, palette, state):
        pdf.showPage()
        self._page(pdf, palette, "Logo", "02")
        panel_h = 260
        pdf.setFillColor(HexColor(palette["light"]))
        pdf.setStrokeColor(Color(.85, .86, .9))
        pdf.rect(MARGIN, PAGE_H - 120 - panel_h, PAGE_W - 2 * MARGIN, panel_h, stroke=1, fill=1)
        main = kit.get("penuh", 900)
        scale = min((PAGE_W - 2 * MARGIN - 80) / main.width, (panel_h - 60) / main.height)
        pdf.drawImage(reader(main), PAGE_W / 2 - main.width * scale / 2, PAGE_H - 120 - panel_h / 2 - main.height * scale / 2,
                      main.width * scale, main.height * scale, mask="auto")
        cells = [("Ikon", kit.get("ikon", 500), palette["light"]),
                 ("Hitam", kit.get("penuh", 700, "hitam"), "#FFFFFF"), ("Putih", kit.get("penuh", 700, "putih", "#111111"), "#111111")]
        cell_w, cell_h, gap = (PAGE_W - 2 * MARGIN - 2 * 14) / 3, 120, 14
        top = PAGE_H - 120 - panel_h - 40
        for index, (label, image, background) in enumerate(cells):
            x = MARGIN + index * (cell_w + gap)
            pdf.setFillColor(HexColor(background))
            pdf.rect(x, top - cell_h, cell_w, cell_h, stroke=1, fill=1)
            ratio = min((cell_w - 24) / image.width, (cell_h - 24) / image.height)
            pdf.drawImage(reader(image), x + cell_w / 2 - image.width * ratio / 2, top - cell_h / 2 - image.height * ratio / 2,
                          image.width * ratio, image.height * ratio, mask="auto")
            pdf.setFillColor(HexColor(palette["dark"]))
            pdf.setFont("Helvetica", 9)
            pdf.drawString(x, top - cell_h - 14, label)
        y = top - cell_h - 50
        copy = state.get("salinan")
        if copy:
            y = self._paragraph(pdf, copy["penggunaan_logo"], MARGIN, y, PAGE_W - 2 * MARGIN, 11) - 10
        self._paragraph(pdf, "Gunakan logo penuh sebagai versi utama. Ikon dipakai untuk ruang kecil seperti foto profil dan favicon; "
                             "versi hitam dan putih untuk cetak satu warna atau latar gelap.",
                        MARGIN, y, PAGE_W - 2 * MARGIN, 11)

    def _clear_space(self, pdf, kit, palette):
        pdf.showPage()
        self._page(pdf, palette, "Area aman dan ukuran minimum", "03")
        logo = kit.get("penuh", 900)
        width = 300
        height = width * logo.height / logo.width
        gap = height / 4
        cx, cy = PAGE_W / 2, PAGE_H - 330
        pdf.setFillColor(HexColor(palette["light"]))
        pdf.setStrokeColor(Color(.85, .86, .9))
        pdf.rect(MARGIN, cy - height / 2 - gap - 50, PAGE_W - 2 * MARGIN, height + 2 * gap + 100, stroke=1, fill=1)
        pdf.drawImage(reader(logo), cx - width / 2, cy - height / 2, width, height, mask="auto")
        pdf.setStrokeColor(HexColor(palette["primary"]))
        pdf.setDash(4, 3)
        pdf.rect(cx - width / 2 - gap, cy - height / 2 - gap, width + 2 * gap, height + 2 * gap, stroke=1, fill=0)
        pdf.setDash()
        pdf.setFillColor(HexColor(palette["primary"]))
        pdf.setFont("Helvetica-Bold", 10)
        for dx, dy in ((cx - width / 2 - gap / 2, cy), (cx, cy + height / 2 + gap / 2 - 3)):
            pdf.drawCentredString(dx, dy, "x")
        y = cy - height / 2 - gap - 90
        pdf.setFillColor(HexColor(palette["dark"]))
        y = self._paragraph(pdf, "Sisakan ruang kosong minimal x di semua sisi logo, dengan x sama dengan seperempat tinggi logo. "
                                 "Jangan menaruh teks, tepi halaman, atau elemen lain di dalam area ini.", MARGIN, y, PAGE_W - 2 * MARGIN, 11)
        y -= 18
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(MARGIN, y, "Ukuran minimum yang disarankan")
        y -= 22
        for line in ("Logo penuh: lebar 25 mm (cetak) atau 120 px (layar).", "Ikon saja: lebar 8 mm (cetak) atau 24 px (layar).",
                     "Di bawah ukuran tersebut gunakan versi ikon, lalu uji keterbacaannya."):
            y = self._paragraph(pdf, "- " + line, MARGIN + 8, y, PAGE_W - 2 * MARGIN - 8, 11)
        self._paragraph(pdf, "Ukuran minimum adalah rekomendasi umum. Uji pada media sebenarnya, terutama untuk cetak kecil.",
                        MARGIN, y - 8, PAGE_W - 2 * MARGIN, 9, fill=Color(.4, .4, .45))

    def _colors(self, pdf, state, palette):
        pdf.showPage()
        self._page(pdf, palette, "Palet warna", "04")
        colors = state["warna"]["palet"]
        sw = (PAGE_W - 2 * MARGIN - 4 * 10) / 5
        for index, item in enumerate(colors):
            x = MARGIN + index * (sw + 10)
            pdf.setFillColor(HexColor(item["hex"]))
            pdf.setStrokeColor(Color(.85, .86, .9))
            pdf.rect(x, PAGE_H - 270, sw, 130, stroke=1, fill=1)
            pdf.setFillColor(HexColor(palette["dark"]))
            pdf.setFont("Helvetica-Bold", 10)
            pdf.drawString(x, PAGE_H - 288, safe(item["nama"]))
            pdf.setFont("Helvetica", 8)
            lines = [item["peran"].capitalize(), item["hex"], "RGB " + ", ".join(map(str, item["rgb"])),
                     "CMYK " + ", ".join(map(str, item["cmyk"]))]
            for offset, line in enumerate(lines):
                pdf.drawString(x, PAGE_H - 302 - offset * 12, safe(line))
        y = PAGE_H - 380
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(MARGIN, y, "Kontras pasangan warna")
        y -= 20
        for row in state["warna"]["kontras"]:
            pdf.setFillColor(HexColor(row["latar"]))
            pdf.rect(MARGIN, y - 4, 26, 16, stroke=1, fill=1)
            pdf.setFillColor(HexColor(row["teks"]))
            pdf.setFont("Helvetica-Bold", 9)
            pdf.drawString(MARGIN + 6, y, "Aa")
            pdf.setFillColor(HexColor(palette["dark"]))
            pdf.setFont("Helvetica", 9)
            verdict = "lulus AA" if row["lulus_aa"] else "hanya teks besar" if row["lulus_aa_teks_besar"] else "tidak disarankan"
            pdf.drawString(MARGIN + 38, y, safe(f"{row['keterangan']} - {row['rasio']}:1 ({verdict})"))
            y -= 22
        self._paragraph(pdf, "Nilai CMYK adalah konversi perkiraan tanpa profil ICC. Minta bukti cetak sebelum produksi massal.",
                        MARGIN, y - 10, PAGE_W - 2 * MARGIN, 9, fill=Color(.4, .4, .45))

    def _typography(self, pdf, state, palette):
        pdf.showPage()
        self._page(pdf, palette, "Tipografi", "05")
        y = PAGE_H - 125
        for font in state["warna"]["tipografi"]:
            pdf.setFillColor(HexColor(palette["primary"]))
            pdf.setFont("Helvetica-Bold", 11)
            pdf.drawString(MARGIN, y, safe(f"{font['peran']}: {font['nama']}"))
            pdf.setFillColor(HexColor(palette["dark"]))
            pdf.setFont("Helvetica", 9)
            pdf.drawString(MARGIN, y - 16, safe(f"{font['url']}"))
            pdf.drawString(MARGIN, y - 30, safe(font["css"]))
            y -= 66
        y -= 10
        pdf.setFont("Helvetica-Bold", 26)
        pdf.drawString(MARGIN, y, "Judul besar tampil jelas")
        y -= 34
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(MARGIN, y, "Subjudul memandu pembaca")
        y -= 28
        y = self._paragraph(pdf, "Teks isi memakai ukuran 11 sampai 12 poin dengan jarak antarbaris sekitar 1,5 kali agar nyaman dibaca.",
                            MARGIN, y, PAGE_W - 2 * MARGIN, 11)
        y -= 14
        self._paragraph(pdf, "Contoh hierarki di atas memakai font bawaan PDF sebagai pengganti. Pakai font Google Fonts yang disebut di halaman ini "
                             "pada materi sebenarnya, dan periksa lisensinya.", MARGIN, y, PAGE_W - 2 * MARGIN, 9, fill=Color(.4, .4, .45))

    def _usage(self, pdf, kit, palette):
        pdf.showPage()
        self._page(pdf, palette, "Penggunaan benar dan salah", "06")
        logo = kit.get("penuh", 600)
        primary = palette["primary"]

        def tile(bg, draw):
            image = Image.new("RGBA", (600, 340), color.hex_to_rgb(bg) + (255,))
            draw(image)
            return image

        def put(image, item, width=380):
            ratio = width / item.width
            item = item.resize((width, max(1, round(item.height * ratio))), Image.LANCZOS)
            image.alpha_composite(item, ((image.width - item.width) // 2, (image.height - item.height) // 2))

        def stretched(img):
            put(img, logo.resize((int(logo.width * 1.5), int(logo.height * .55))), 460)

        def rotated(img):
            put(img, logo.rotate(24, expand=True, resample=Image.BICUBIC), 300)

        def recolored(img):
            put(img, hue_shift(logo, 140))

        def busy(img):
            d = ImageDraw.Draw(img)
            for i in range(-340, 600, 26):
                d.line((i, 0, i + 340, 340), fill=(230, 80, 90, 255), width=9)
                d.line((i + 340, 0, i, 340), fill=(60, 140, 220, 255), width=6)
            put(img, logo)

        def tight(img):
            put(img, logo, 590)

        right = [("Sebaiknya: latar terang", palette["light"], lambda i: put(i, logo)),
                 ("Sebaiknya: latar gelap, versi putih", "#111111", lambda i: put(i, kit.get("penuh", 600, "putih", "#111111"))),
                 ("Sebaiknya: warna utama, versi putih", primary, lambda i: put(i, kit.get("penuh", 600, "putih", primary)))]
        wrong = [("Jangan: logo diregangkan", "#FFFFFF", stretched), ("Jangan: logo diputar", "#FFFFFF", rotated),
                 ("Jangan: mengganti warna logo", "#FFFFFF", recolored), ("Jangan: latar ramai", "#FFFFFF", busy),
                 ("Jangan: tanpa area aman", "#FFFFFF", tight), ("Jangan: warna sama dengan latar", primary, lambda i: put(i, logo))]
        cell_w = (PAGE_W - 2 * MARGIN - 2 * 12) / 3
        cell_h = cell_w * 340 / 600
        y = PAGE_H - 120
        for row, entries, mark in ((0, right, HexColor("#16A34A")), (1, wrong[:3], HexColor("#DC2626")),
                                   (2, wrong[3:], HexColor("#DC2626"))):
            y_row = y - row * (cell_h + 42) - cell_h
            for index, (label, background, draw) in enumerate(entries):
                x = MARGIN + index * (cell_w + 12)
                pdf.drawImage(reader(tile(background, draw)), x, y_row, cell_w, cell_h)
                pdf.setStrokeColor(Color(.8, .82, .86))
                pdf.rect(x, y_row, cell_w, cell_h, stroke=1, fill=0)
                pdf.setFillColor(mark)
                pdf.setFont("Helvetica-Bold", 8)
                pdf.drawString(x, y_row - 13, safe(label))

    def _voice(self, pdf, state, palette, name):
        strategy, copy = state["strategi"], state.get("salinan")
        pdf.showPage()
        self._page(pdf, palette, "Gaya bahasa", "07")
        y = self._paragraph(pdf, strategy["gaya_bahasa"], MARGIN, PAGE_H - 120, PAGE_W - 2 * MARGIN, 13)
        y -= 20
        pdf.setFont("Helvetica-Bold", 12)
        pdf.setFillColor(HexColor(palette["primary"]))
        pdf.drawString(MARGIN, y, "Karakter suara")
        pdf.setFillColor(HexColor(palette["dark"]))
        y -= 20
        for trait in strategy["karakter"]:
            y = self._paragraph(pdf, "- " + trait, MARGIN + 8, y, PAGE_W - 2 * MARGIN - 8, 11)
        y -= 14
        do_items = copy["lakukan"] if copy else [f"Sebut {name} secara konsisten dan ejaan yang sama.",
                                                  "Gunakan kalimat aktif yang mudah dipahami target pasar.",
                                                  "Sampaikan manfaat nyata sebelum fitur."]
        dont_items = copy["hindari"] if copy else ["Janji yang tidak dapat dibuktikan.", "Istilah teknis tanpa penjelasan.",
                                                   "Mengubah nada bicara secara drastis antarkanal."]
        sections = [("Lakukan", do_items), ("Hindari", dont_items)]
        if copy:
            sections += [("Contoh kalimat", copy["contoh_kalimat"]), ("Bio media sosial", [copy["bio_media_sosial"]])]
        for title, items in sections:
            y = self._room(pdf, palette, y, self._block(items), "Gaya bahasa", "07")
            y = self._heading(pdf, palette, title, y)
            for item in items:
                y = self._paragraph(pdf, "- " + item, MARGIN + 8, y, PAGE_W - 2 * MARGIN - 8, 11)
            y -= 12

    def _notes(self, pdf, state, palette):
        pdf.showPage()
        self._page(pdf, palette, "Catatan penting", "08")
        notes = [
            "Dokumen ini dibuat otomatis sebagai draf awal. Tinjau seluruh isi sebelum dijadikan acuan resmi.",
            "Logo dan aset belum dijamin bebas dari hak pihak lain. Kawan Brand tidak mencari merek terdaftar, "
            "jadi periksa nama dan logo di PDKI sebelum dipakai atau didaftarkan.",
            "Periksa lisensi font, dan minta bukti cetak untuk memastikan warna sesuai harapan.",
            "Rapikan SVG di perangkat vektor profesional bila logo akan dicetak berukuran besar.",
        ]
        y = PAGE_H - 120
        for note in notes:
            y = self._paragraph(pdf, "- " + note, MARGIN, y, PAGE_W - 2 * MARGIN, 11) - 8
        y -= 14
        pdf.setFont("Helvetica-Bold", 12)
        pdf.setFillColor(HexColor(palette["primary"]))
        pdf.drawString(MARGIN, y, "Cek merek di PDKI (DJKI)")
        pdf.setFillColor(HexColor(palette["dark"]))
        y = self._paragraph(pdf, "Pangkalan Data Kekayaan Intelektual (PDKI) milik DJKI adalah sumber resmi untuk melihat merek yang "
                                 "sudah terdaftar atau sedang diajukan.", MARGIN, y - 20, PAGE_W - 2 * MARGIN, 11)
        pdf.setFont("Helvetica-Bold", 12)
        pdf.setFillColor(HexColor(palette["primary"]))
        pdf.drawString(MARGIN, y - 4, PDKI_URL)
        pdf.linkURL(PDKI_URL, (MARGIN, y - 8, MARGIN + stringWidth(PDKI_URL, "Helvetica-Bold", 12), y + 10), relative=0, thickness=0)
        pdf.setFillColor(HexColor(palette["dark"]))
        y -= 30
        nice = ", ".join(map(str, self.nice_classes(state)))
        for step in ("Buka tautan di atas, lalu pilih menu Merek.",
                     "Cari nama merek Anda beserta variasi ejaannya.",
                     f"Periksa merek yang mirip pada kelas barang atau jasa yang sama (perkiraan kelas Nice untuk usaha ini: {nice}; verifikasi sebelum mendaftar).",
                     "Bila ada yang mirip, pertimbangkan nama atau logo lain, atau konsultasikan dengan konsultan Kekayaan Intelektual."):
            y = self._paragraph(pdf, "- " + step, MARGIN + 8, y, PAGE_W - 2 * MARGIN - 8, 11) - 4

    @staticmethod
    def nice_classes(state: dict) -> list[int]:
        profile = state["profil"]
        return detect_industry(profile["bidang"], profile["produk"])["nice"]
