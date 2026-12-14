import io
import xml.etree.ElementTree as ET

import vtracer
from PIL import Image

from app.agents.base import Context
from app.models import AgentError
from app.render import color
from app.render.kit import LogoKit
from app.render.logo import svg_text


def trace_svg(image: Image.Image) -> str:
    """Vektorisasi gambar RGBA menjadi SVG berbasis path."""
    output = io.BytesIO()
    image.save(output, "PNG")
    svg = vtracer.convert_raw_image_to_svg(
        output.getvalue(), img_format="png", colormode="color", hierarchical="stacked", mode="spline",
        filter_speckle=4, color_precision=6, layer_difference=16, corner_threshold=60,
        length_threshold=4.0, max_iterations=10, splice_threshold=45, path_precision=3)
    root = ET.fromstring(svg.split("?>", 1)[-1])
    if not any(node.tag.endswith("path") for node in root.iter()):
        raise AgentError("Vektorisasi tidak menghasilkan bentuk. Coba logo dengan kontras lebih jelas.")
    return svg


def png(image: Image.Image) -> bytes:
    output = io.BytesIO()
    image.save(output, "PNG")
    return output.getvalue()


def padded(image: Image.Image, size: int, ratio: float, background: tuple[int, int, int, int]) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), background)
    scale = min(size * ratio / image.width, size * ratio / image.height)
    resized = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.LANCZOS)
    canvas.alpha_composite(resized, ((size - resized.width) // 2, (size - resized.height) // 2))
    return canvas


class ExportModule:
    """Modul kode: mengubah logo terpilih menjadi PNG transparan, SVG, favicon, dan foto profil media sosial."""

    name = "export_modul"
    title = "Modul Export"

    def run(self, state: dict, ctx: Context) -> dict:
        pid = state["id"]
        ctx.assets.clear_prefix(pid, "ekspor")
        kit = LogoKit(state, ctx)
        primary = kit.palette["primary"]
        files: list[dict] = []
        notes: list[str] = []

        def add(path: str, data: bytes | str, kind: str, description: str, vector: bool | None = None) -> None:
            ctx.assets.save(pid, path, data)
            item = {"path": path, "jenis": kind, "deskripsi": description}
            if vector is not None:
                item["vektor_sejati"] = vector
            files.append(item)

        # SVG: setiap versi ditelusuri dari gambar transparan sehingga tidak bergantung pada font pengguna.
        svg_sources = {
            "logo_penuh": kit.get("penuh", 1200), "logo_ikon": kit.get("ikon", 1000),
            "logo_hitam": kit.get("penuh", 1200, "hitam"), "logo_putih": kit.get("penuh", 1200, "putih", "#000000"),
        }
        labels = {"logo_penuh": "Logo penuh", "logo_ikon": "Ikon saja",
                  "logo_hitam": "Logo hitam", "logo_putih": "Logo putih (untuk latar gelap)"}
        for key, image in svg_sources.items():
            add(f"ekspor/{key}.svg", trace_svg(image), "svg", labels[key] + ", siap pakai di semua perangkat", True)
        if kit.vector:
            add("ekspor/logo_penuh_sumber.svg", svg_text(kit.concept["spec"]), "svg",
                "Logo penuh yang bisa diedit desainer (perlu font logo terpasang)", True)
            notes.append("Untuk pemakaian sehari-hari, pakai SVG utama: tulisannya sudah menjadi bentuk sehingga tampil sama di perangkat "
                         "mana pun. Pilih logo_penuh_sumber.svg bila desainer ingin mengedit bentuk atau tulisan logo.")
        else:
            notes.append("Logo berasal dari model gambar. SVG adalah penelusuran otomatis dan mungkin tidak sehalus gambar rancangan tangan; rapikan di Illustrator/Inkscape sebelum cetak besar.")

        for width in (512, 1024, 2048):
            add(f"ekspor/logo_penuh_{width}.png", png(kit.get("penuh", width)), "png", f"Logo penuh PNG transparan {width} px")
        add("ekspor/logo_ikon_1024.png", png(kit.get("ikon", 1024)), "png", "Ikon saja PNG transparan")
        add("ekspor/logo_hitam_1024.png", png(kit.get("penuh", 1024, "hitam")), "png", "Logo hitam PNG transparan")
        add("ekspor/logo_putih_1024.png", png(kit.get("penuh", 1024, "putih", "#000000")), "png", "Logo putih PNG transparan")

        icon = kit.get("ikon", 1024)
        favicon_source = padded(icon, 512, 0.92, (0, 0, 0, 0))
        buffer = io.BytesIO()
        favicon_source.save(buffer, "ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
        add("ekspor/favicon.ico", buffer.getvalue(), "favicon", "Favicon multi-ukuran (16, 32, 48, 64)")
        add("ekspor/favicon_32.png", png(favicon_source.resize((32, 32), Image.LANCZOS)), "favicon", "Favicon PNG 32 px")
        add("ekspor/favicon_192.png", png(favicon_source.resize((192, 192), Image.LANCZOS)), "favicon", "Ikon aplikasi web 192 px")
        light = color.hex_to_rgb(kit.palette["light"]) + (255,)
        brand = color.hex_to_rgb(primary) + (255,)
        reversed_icon = kit.get("ikon", 1024, "putih", primary)
        for size, label in ((1080, "instagram"), (400, "umum")):
            add(f"ekspor/profil_{label}_terang.png", png(padded(icon, size, 0.6, light)), "media_sosial",
                f"Foto profil {label} {size} px, latar terang (aman dipotong bulat)")
            add(f"ekspor/profil_{label}_warna.png", png(padded(reversed_icon, size, 0.6, brand)), "media_sosial",
                f"Foto profil {label} {size} px, latar warna utama (aman dipotong bulat)")
        return {"berkas": files, "catatan": notes}
