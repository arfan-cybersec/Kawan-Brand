from app.agents.base import Context, brand_name
from app.agents.knowledge import preferred_styles
from app.core.database import utc_now
from app.render import color, raster
from app.render.logo import render_image, texts, fill_colors


def check(identifier: str, title: str, status: str, detail: str) -> dict:
    return {"id": identifier, "judul": title, "status": status, "detail": detail}


class LogoChecker:
    """Pemeriksaan mandiri Logo Designer Agent: ejaan, keterbacaan, kontras, warna terlarang, gaya, dan varian."""

    def run(self, state: dict, ctx: Context, concept: dict, variants: dict) -> dict:
        name = brand_name(state)
        rules = color.parse_avoided(state["profil"]["warna_dihindari"])
        if concept["mode"] == "vektor":
            image = render_image(concept["spec"], 480, "#FFFFFF")
            logo_colors = fill_colors(concept["spec"])
        else:
            image = raster.load(ctx.assets.read(state["id"], concept["aset"]["png"]))
            logo_colors = raster.dominant_colors(raster.remove_background(image), 4)
        checks = [self._spelling(concept, name), self._small_size(concept, image),
                  self._contrast(logo_colors), self._avoided(logo_colors, rules, concept),
                  self._style(state, concept), self._variants(state, variants, ctx)]
        statuses = {item["status"] for item in checks}
        overall = "gagal" if "gagal" in statuses else "lulus_dengan_catatan" if statuses & {"peringatan", "manual"} else "lulus"
        return {"status": overall, "pemeriksaan": checks, "waktu": utc_now(),
                "konsep": concept["id"], "versi": concept["versi"]}

    def _spelling(self, concept: dict, name: str) -> dict:
        if concept["mode"] != "vektor":
            return check("ejaan", "Ejaan teks pada logo", "manual",
                         f"Logo berasal dari model gambar, yang sering salah mengeja. Pastikan tulisan persis \"{name}\".")
        words = texts(concept["spec"])
        letters = lambda value: "".join(value.lower().split())
        # Motif monogram menaruh huruf inisial sebagai teks tersendiri di dalam simbol; yang dibandingkan adalah teks namanya. Teks utuh
        # dicocokkan lebih dulu karena nama yang dibagi menurut kata (mis. "A Kopi") dapat berawal dengan kata satu huruf yang sama dengan inisialnya.
        without_initial = words[1:] if len(words) > 1 and words[0] == name.strip()[:1].upper() else words
        found = next((" ".join(option) for option in (words, without_initial) if letters(" ".join(option)) == letters(name)),
                     " ".join(without_initial))
        if concept["spec"]["elements"] and letters(found) == letters(name):
            return check("ejaan", "Ejaan teks pada logo", "lulus", f"Teks logo \"{found}\" sama dengan nama \"{name}\".")
        if not found:
            return check("ejaan", "Ejaan teks pada logo", "lulus", "Logo tidak memuat teks.")
        return check("ejaan", "Ejaan teks pada logo", "gagal", f"Teks logo \"{found}\" berbeda dari nama \"{name}\".")

    def _small_size(self, concept: dict, image) -> dict:
        flat = raster.flatten(image, (255, 255, 255, 255)).convert("L").resize((48, max(1, round(48 * image.height / image.width))))
        low, high = flat.getextrema()
        spread = high - low
        notes = [f"Selisih terang-gelap pada lebar 48 px: {spread}/255."]
        status = "lulus" if spread >= 90 else "peringatan" if spread >= 50 else "gagal"
        if concept["mode"] == "vektor":
            scale = 160 / concept["spec"]["w"]
            sizes = [element["size"] * scale for element in concept["spec"]["elements"] if element["t"] == "text"]
            if sizes:
                smallest = min(sizes)
                notes.append(f"Tinggi huruf pada lebar logo 160 px: sekitar {smallest:.0f} px.")
                if smallest < 7:
                    status = "gagal"
                elif smallest < 10 and status == "lulus":
                    status = "peringatan"
        return check("ukuran_kecil", "Keterbacaan saat diperkecil", status, " ".join(notes))

    def _contrast(self, colors: list[str]) -> dict:
        if not colors:
            return check("kontras", "Kontras terhadap latar putih", "manual", "Warna logo tidak dapat dianalisis.")
        darkest = max(color.contrast_ratio(value, "#FFFFFF") for value in colors)
        status = "lulus" if darkest >= 3 else "peringatan"
        return check("kontras", "Kontras terhadap latar putih", status,
                     f"Warna logo paling kontras bernilai {darkest}:1 (target grafis minimal 3:1).")

    def _avoided(self, colors: list[str], rules: list[dict], concept: dict) -> dict:
        if not rules:
            return check("warna_dihindari", "Warna yang dihindari pengguna", "lulus", "Pengguna tidak menyebut warna yang dihindari.")
        clash = [value for value in colors if color.conflicts(value, rules)]
        if clash:
            return check("warna_dihindari", "Warna yang dihindari pengguna", "gagal",
                         "Logo memuat warna yang mirip warna yang dihindari: " + ", ".join(clash) + ".")
        return check("warna_dihindari", "Warna yang dihindari pengguna", "lulus", "Tidak ada warna logo yang bertabrakan.")

    def _style(self, state: dict, concept: dict) -> dict:
        favorite = preferred_styles(state["profil"]["gaya"])
        if not favorite or concept["arah_id"] in favorite:
            return check("gaya", "Kesesuaian dengan profil brand", "lulus",
                         f"Arah \"{concept['arah_nama']}\" sesuai dengan preferensi atau tidak bertentangan dengan profil.")
        return check("gaya", "Kesesuaian dengan profil brand", "peringatan",
                     f"Arah \"{concept['arah_nama']}\" berbeda dari gaya yang Anda sebut ({', '.join(favorite)}).")

    def _variants(self, state: dict, variants: dict, ctx: Context) -> dict:
        required = {"ikon", "bw_hitam", "bw_putih"}
        missing = [key for key in required if key not in variants or not ctx.assets.exists(state["id"], variants[key]["png"])]
        if missing:
            return check("varian", "Kelengkapan varian logo", "gagal", "Varian belum lengkap: " + ", ".join(sorted(missing)) + ".")
        return check("varian", "Kelengkapan varian logo", "lulus", "Versi ikon saja serta versi hitam dan putih tersedia.")
