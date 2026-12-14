"""Logo Designer profesional tanpa model gambar: simbol yang DIBANGUN dengan kit konstruksi, lockup tipografi oleh kode, lalu
seleksi dan kritik Art Director, seperti alur kerja studio identitas.

1. Sketsa: model bahasa membuat beberapa sketsa simbol untuk satu konsep dari primitif geometris dan operasi boolean
   (logo_construct.py, render/construct.py). Garis simbol memakai satu unit ketebalan yang diselaraskan dengan batang huruf nama.
2. Lockup: kode menyusun simbol dan nama dengan proporsi tipografi tetap memakai huruf teks profesional yang berbeda untuk setiap
   konsep dan susunan berselang (samping, atas), sehingga keempat konsep rapi dan tidak tampak kembar (lihat render/lockup.py).
3. Seleksi: turnamen round-robin berpasangan. Art Director membandingkan dua sketsa sekaligus (logo jadi, versi 160 px, ikon 24
   dan 16 px, siluet satu warna) dan menulis bukti lebih dulu; setiap pasangan dinilai dua kali dengan urutan dibalik, dan putusan
   yang berbalik mengikuti posisi dihitung seri. Hanya pemenang yang diberi skor mutlak (gerbang perbaikan), karena perbandingan
   lebih andal daripada skor mutlak.
4. Perbaikan: sketsa terpilih yang di bawah standar disunting (bukan diganti total) menjadi dua sketsa perbaikan, lalu bertanding
   lagi dengan sketsa semula; paling banyak dua putaran. Perbaikan dipakai hanya bila menang dan skornya tidak turun.

Dasar prinsip dan sumbernya: docs/studi-literatur-logo.md, docs/studi-literatur-simbol-logo.md, docs/studi-literatur-konstruksi-logo.md.
"""
import io
import logging
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations

from PIL import Image

from app.agents.base import Context, UNTRUSTED_NOTICE, brand_name, data_block
from app.agents.logo_construct import SymbolConstructor
from app.agents.logo_knowledge import CORE_TECHNIQUES, CRAFT, REVIEW_CRAFT, TECHNIQUES, sector, technique_brief
from app.core.activity import carry
from app.models import LogoReview, PairVerdict
from app.render import color
from app.render.construct import unit_for
from app.render.fonts import LOGO_FONTS, PRO_FONTS
from app.render.free import build_free, build_free_icon, shapes_bounds
from app.render.lockup import LAYOUTS, lockup
from app.render.logo import mono, png_bytes, render_image
from app.render.outline import stem_ratio
from app.render.palette import adjust_palette


logger = logging.getLogger("studio")

# Logo dengan skor tinjauan sampai batas ini (atau yang tidak rapi) diperbaiki, paling banyak REFINE_ROUNDS putaran.
REDO_SCORE = 7
REFINE_ROUNDS = 2
# Bentuk simbol yang kotak pembatasnya di bawah bagian ini dari kotak simbol dan tidak menempel pada bentuk utama dianggap hiasan lepas.
ORNAMENT = 0.04
JOINT_GAP = 0.025
# Huruf per arah desain, diputar per konsep agar keempat konsep tidak memakai huruf yang sama.
STYLE_PRO_FONTS = {
    "minimalis": ("manrope", "outfit", "sora", "jakarta", "spacegrotesk"),
    "premium": ("cormorant", "playfair", "instrument", "josefin"),
    "tradisional": ("fraunces", "youngserif", "playfair", "josefin"),
    "playful": ("bricolage", "unbounded", "jakarta", "syne"),
}
# Susunan revisi klien (nama susunan templat) yang punya padanan pada lockup profesional.
LAYOUT_ALIASES = {"horizontal": "samping", "samping": "samping", "stacked": "atas", "atas": "atas"}
CRITERIA = (
    "rubrik studio identitas: (1) satu gagasan yang cerdas dan sesuai konsep serta bidang usaha; (2) khas, tidak generik, "
    "tidak terasa seperti clip-art, templat, atau hasil AI, berbeda dari pesaing dan tidak memberi kesan_dihindari bila ada pada DATA; "
    "(3) sederhana dan tetap terbaca di ukuran kecil (ikon 16 px) serta dalam "
    "satu warna; (4) konstruksi rapi: ketebalan konsisten, kurva halus, tidak ada bagian janggal, melayang, atau terpotong, tanpa "
    "hiasan lepas seperti bintang kilau, titik, atau garis kecepatan; (5) simbol dan huruf serasi serta seimbang: ketebalan garis "
    "simbol sekeluarga dengan batang huruf, ukuran simbol tidak menenggelamkan atau tenggelam oleh nama; (6) tidak ada makna tak "
    "sengaja pada siluet (mis. tanduk setan, senjata, simbol agama atau politik, lambang negara, logo merek terkenal); (7) nama "
    "terbaca dan ejaannya sama dengan nama_usaha. "
)
SCORING = (
    "Skor 1 sampai 10: 9-10 setara karya studio identitas ternama, 7-8 profesional "
    "dengan cacat kecil, 5-6 masih terasa amatir atau generik, di bawah 5 gagal. Nilai dengan kritis dan jujur; jangan memberi 8 ke "
    "atas bila ada cacat nyata. sesuai_arahan true bila simbol mewakili konsep; rapi true bila konstruksinya rapi dan tanpa makna "
    "tak sengaja. masalah berisi paling banyak tiga kalimat pendek; saran berisi instruksi perbaikan SIMBOL yang konkret dan terukur "
    "(bagian mana, diubah bagaimana, mis. busur atas ditebalkan menjadi 1,5 unit, celah di antara daun dilebarkan menjadi 1 unit, "
    "titik lepas dibuang); huruf dan susunan nama diatur kode, jangan dikritik kecuali ejaannya salah. "
)
REVIEW_SYSTEM = (
    "Anda Art Director senior yang menilai logo sebelum dipresentasikan ke klien. Gambar 1: logo lengkap. Gambar 2: logo selebar 160 "
    "px, ikon setinggi 24 px, dan ikon setinggi 16 px (semuanya diperbesar tanpa penghalusan). Gambar 3: siluet satu warna. "
    "Nilai dengan " + CRITERIA + SCORING +
    "Keluarkan JSON {\"skor\": 1 sampai 10, \"sesuai_arahan\": true, \"rapi\": true, \"masalah\": [\"...\"], \"saran\": \"...\"}. "
)
PAIR_SYSTEM = (
    "Anda Art Director senior yang membandingkan dua sketsa logo untuk konsep yang sama sebelum dipresentasikan ke klien, seperti "
    "kurasi dinding sketsa di studio identitas. Gambar 1 adalah sketsa A, gambar 2 adalah sketsa B. Setiap gambar: bagian atas logo "
    "lengkap berwarna; kiri bawah logo selebar 160 px, ikon setinggi 24 px, dan ikon setinggi 16 px (diperbesar tanpa penghalusan); "
    "kanan bawah siluet satu warna. Bandingkan dengan " + CRITERIA + "Kriteria 1 sampai 3 paling menentukan. Tulis lebih dulu di "
    "analisis bukti konkret untuk A lalu untuk B (apa yang berhasil dan cacatnya, di bagian mana), baru tentukan pemenang. Posisi "
    "gambar bukan petunjuk mutu: sketsa yang sama bisa muncul sebagai A atau B. Pilih seri hanya bila keduanya benar-benar setara. "
    "Keluarkan JSON {\"analisis\": [\"A: ...\", \"B: ...\"], \"pemenang\": \"A\", \"B\", atau \"seri\"}. "
)


def assign_fonts(directions: list[dict]) -> list[str]:
    """Huruf berbeda untuk setiap konsep, sesuai watak arah desainnya, agar keempat logo tidak tampak kembar."""
    used: list[str] = []
    for index, direction in enumerate(directions):
        options = STYLE_PRO_FONTS.get(direction["id"], PRO_FONTS)
        rotated = options[index % len(options):] + options[:index % len(options)]
        used.append(next((key for key in rotated + PRO_FONTS if key not in used), rotated[0]))
    return used


def name_case(style: str, font: str) -> str:
    """Kapital semua memberi kesan mewah pada arah premium; arah lain memakai penulisan klien agar terasa ramah."""
    return "upper" if style == "premium" or LOGO_FONTS[font].get("kapital") else "asis"


def _area(box: tuple[float, float, float, float]) -> float:
    return max(box[2] - box[0], 0.0) * max(box[3] - box[1], 0.0)


def _touch(a: tuple, b: tuple, gap: float = 0.0) -> bool:
    return a[0] - gap <= b[2] and b[0] - gap <= a[2] and a[1] - gap <= b[3] and b[1] - gap <= a[3]


def drop_ornaments(shapes: list[dict]) -> list[dict]:
    """Membuang hiasan kecil yang melayang lepas dari bentuk utama (bintang kilau, garis kecepatan, titik, percikan): ciri logo
    clip-art atau buatan AI yang hilang pada ukuran kecil. Bentuk kecil yang menempel pada bentuk utama dan ruang negatif dibiarkan."""
    if len(shapes) < 2:
        return shapes
    boxes = [shapes_bounds([item]) for item in shapes]
    whole = shapes_bounds(shapes)
    limit = ORNAMENT * _area(whole)
    # Celah sempit yang disengaja (mis. cincin leher botol) tidak membuat bagian dianggap melayang.
    gap = JOINT_GAP * max(whole[2] - whole[0], whole[3] - whole[1])
    # Bagian kecil yang tersambung berantai ke bentuk utama (mis. tutup pada leher botol) adalah bagian struktur, bukan hiasan.
    kept = {index for index, (item, box) in enumerate(zip(shapes, boxes)) if item["warna"] == "light" or _area(box) >= limit}
    grown = True
    while grown:
        grown = False
        for index, box in enumerate(boxes):
            if index not in kept and any(_touch(box, boxes[other], gap) and shapes[other]["warna"] != "light" for other in kept):
                kept.add(index)
                grown = True
    # Hiasan kembar (warna dan ukuran serupa, mis. sepasang garis kecepatan) dibuang bersama agar tidak tersisa sebelah.
    dropped = [index for index in range(len(shapes)) if index not in kept]
    for index in list(kept):
        size = _area(boxes[index])
        if size < limit and any(shapes[other]["warna"] == shapes[index]["warna"] and 0.6 <= size / max(_area(boxes[other]), 1e-9) <= 1.6
                                for other in dropped):
            kept.discard(index)
    result = [item for index, item in enumerate(shapes) if index in kept]
    return result if any(item["warna"] != "light" for item in result) else shapes


def _png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


def _pixelated(spec: dict, height: int, zoom: int) -> Image.Image:
    """Logo atau ikon pada ukuran kecil, diperbesar tanpa penghalusan agar Art Director melihat apa yang benar-benar tersisa."""
    width = max(16, round(height * spec["w"] / spec["h"]))
    small = render_image(spec, width, "#FFFFFF").convert("RGB")
    return small.resize((small.width * zoom, small.height * zoom), Image.NEAREST)


def _small_strip(spec: dict, icon: dict) -> Image.Image:
    """Logo selebar 160 px serta ikon 24 px dan 16 px, berdampingan."""
    parts = [_pixelated(spec, max(1, round(160 * spec["h"] / spec["w"])), 4), _pixelated(icon, 24, 8), _pixelated(icon, 16, 8)]
    strip = Image.new("RGB", (sum(part.width for part in parts) + 20 * (len(parts) + 1), max(part.height for part in parts) + 40), "#FFFFFF")
    x = 20
    for part in parts:
        strip.paste(part, (x, 20))
        x += part.width + 20
    return strip


def review_images(spec: dict, icon: dict) -> list[bytes]:
    """Tiga gambar untuk tinjauan: logo lengkap, versi kecil (logo 160 px, ikon 24 dan 16 px), dan siluet satu warna."""
    full = png_bytes(spec, 1024, "#FFFFFF")
    silhouette = png_bytes(mono(spec, "#000000", "#FFFFFF"), 800, "#FFFFFF")
    return [full, _png(_small_strip(spec, icon)), silhouette]


def candidate_sheet(spec: dict, icon: dict) -> bytes:
    """Satu gambar per sketsa untuk seleksi: logo lengkap di atas, versi kecil dan siluet satu warna di bawah."""
    full = Image.open(io.BytesIO(png_bytes(spec, 900, "#FFFFFF"))).convert("RGB")
    strip = _small_strip(spec, icon)
    silhouette = Image.open(io.BytesIO(png_bytes(mono(spec, "#000000", "#FFFFFF"), 420, "#FFFFFF"))).convert("RGB")
    width = max(full.width, strip.width + silhouette.width + 30)
    sheet = Image.new("RGB", (width + 40, full.height + max(strip.height, silhouette.height) + 60), "#FFFFFF")
    sheet.paste(full, (20, 20))
    sheet.paste(strip, (20, full.height + 40))
    sheet.paste(silhouette, (strip.width + 50, full.height + 40))
    # Garis pemisah tipis agar Art Director membedakan bagian gambar.
    for x in range(20, width + 20):
        sheet.putpixel((x, full.height + 30), (220, 220, 220))
    return _png(sheet)


def craft_rank(candidate: dict) -> float:
    """Peringkat kasar kerajinan tanpa model visual: sedikit bagian lepas, sedikit bagian terlalu tipis, kepadatan tinta sedang."""
    metrics = candidate["ukuran"]
    return -0.5 * metrics["bagian"] - 5 * metrics["tipis"] - 2 * abs(metrics["kepadatan"] - 0.45)


def tally(count: int, verdicts: list[tuple[int, int, int | None]]) -> list[float]:
    """Poin turnamen round-robin dari putusan berpasangan (sketsa kiri, sketsa kanan, pemenang atau None untuk seri/gagal).

    Setiap pasangan dinilai dua kali dengan urutan dibalik. Pemenang mendapat 1 poin hanya bila kedua urutan sepakat; putusan
    yang berbalik mengikuti posisi gambar adalah bias posisi, jadi dihitung seri (0,5 poin masing-masing)."""
    points = [0.0] * count
    pairs: dict[frozenset, list[int | None]] = {}
    for left, right, winner in verdicts:
        pairs.setdefault(frozenset((left, right)), []).append(winner)
    for pair, winners in pairs.items():
        if len(winners) == 2 and winners[0] is not None and winners[0] == winners[1]:
            points[winners[0]] += 1.0
        else:
            for index in pair:
                points[index] += 0.5
    return points


class ProLogoDesigner:
    """Satu konsep logo: sketsa simbol terkonstruksi, lockup bertipografi profesional, turnamen berpasangan, dan hingga dua
    putaran perbaikan."""

    def __init__(self, constructor: SymbolConstructor | None = None) -> None:
        self.constructor = constructor or SymbolConstructor()

    def draw(self, state: dict, ctx: Context, direction: dict, recipe: dict | None, others: list[dict], index: int,
             font: str | None = None, layout: str | None = None, technique: str | None = None) -> dict:
        """Mengembalikan {komposisi, konstruksi, lockup, tinjauan, ...}. Hanya sketsa pertama yang wajib berhasil; seleksi dan
        perbaikan yang gagal dilewati."""
        name = brand_name(state)
        profile = state["profil"]
        palette = adjust_palette(direction["palet"], color.parse_avoided(profile["warna_dihindari"]), {})
        options = STYLE_PRO_FONTS.get(direction["id"], PRO_FONTS)
        font = font if font in PRO_FONTS else options[index % len(options)]
        layout = layout if layout in LAYOUTS else LAYOUTS[index % len(LAYOUTS)]
        technique = technique if technique in TECHNIQUES else CORE_TECHNIQUES[index % len(CORE_TECHNIQUES)]
        case = name_case(direction["id"], font)
        unit = unit_for(stem_ratio(font))
        knowledge = {"teknik": technique_brief(technique),
                     "klise_bidang": sector(profile["bidang"], profile["produk"], profile.get("target_pasar", ""))}
        plan, candidates = self.constructor.sketch(state, ctx, direction, recipe, others, font, unit, knowledge, CRAFT)
        for candidate in candidates:
            candidate["komposisi"] = lockup(candidate["bentuk"], name, font, case, layout, "dark", candidate["unit"])
        lock = {"font": font, "case": case, "layout": layout}
        chosen = max(candidates, key=craft_rank)
        sketches = len(candidates)
        result = self._result(chosen, lock, technique, plan, sketches)
        if not ctx.settings.llm_vision:
            return result
        review, chosen = self._select(ctx, state, direction, recipe, candidates, palette, knowledge)
        result = self._result(chosen, lock, technique, plan, sketches)
        if review is None:
            return result
        first = review.skor
        result["tinjauan"] = {"skor": review.skor, "masalah": review.masalah, "diulang": False}
        # Paling banyak REFINE_ROUNDS putaran: sketsa terpilih disunting, lalu bertanding lagi dengan sketsa semula.
        for _ in range(REFINE_ROUNDS):
            if review.skor > REDO_SCORE and review.rapi and review.sesuai_arahan:
                break
            try:
                better = self.constructor.refine(state, ctx, direction, recipe, font, unit, knowledge, chosen, review, CRAFT)
                for candidate in better:
                    candidate["komposisi"] = lockup(candidate["bentuk"], name, font, case, layout, "dark", candidate["unit"])
                sketches += len(better)
                again, winner = self._select(ctx, state, direction, recipe, [chosen, *better], palette, knowledge, review)
            except Exception:  # noqa: BLE001
                # Satu putaran yang gagal (mis. model lambat) tidak membatalkan putaran berikutnya.
                logger.warning("Perbaikan logo profesional %s dilewati.", direction["id"], exc_info=True)
                continue
            # Perbaikan dipakai hanya bila menang turnamen dan nilainya tidak turun dari sketsa semula.
            if again is None or winner is chosen or again.skor < review.skor:
                continue
            chosen, review = winner, again
            result = self._result(chosen, lock, technique, plan, sketches)
            result["tinjauan"] = {"skor": review.skor, "masalah": review.masalah, "diulang": True, "skor_awal": first}
        result["sketsa"] = sketches
        return result

    def redraw(self, state: dict, ctx: Context, concept: dict, feedback: str, adjustments: dict, redraw: bool) -> dict:
        """Revisi klien pada logo terkonstruksi. redraw: simbol digambar ulang sesuai permintaan; bila tidak, simbol yang sama
        disusun ulang dengan font, susunan, atau penulisan nama yang diminta. Mengembalikan {komposisi, konstruksi, lockup, subjek,
        gagasan}."""
        lock = dict(concept["lockup"])
        if (adjustments or {}).get("font") in LOGO_FONTS:
            lock["font"] = adjustments["font"]
        lock["layout"] = LAYOUT_ALIASES.get((adjustments or {}).get("layout"), lock["layout"])
        if (adjustments or {}).get("case") in ("upper", "lower", "asis"):
            lock["case"] = adjustments["case"]
        unit = unit_for(stem_ratio(lock["font"]))
        subject = idea = ""
        if redraw:
            direction = next(d for d in state["arah"] if d["id"] == concept["arah_id"])
            draft, candidates = self.constructor.redraw(state, ctx, direction, concept.get("rancangan"), lock["font"], unit,
                                                        concept["konstruksi"], feedback, CRAFT)
            chosen, subject, idea = candidates[0], draft.subjek, draft.gagasan
            if len(candidates) > 1 and ctx.settings.llm_vision:
                name = brand_name(state)
                for candidate in candidates:
                    candidate["komposisi"] = lockup(candidate["bentuk"], name, lock["font"], lock["case"], lock["layout"], "dark",
                                                    candidate["unit"])
                palette = adjust_palette(direction["palet"], color.parse_avoided(state["profil"]["warna_dihindari"]), adjustments)
                knowledge = {"teknik": {"nama": concept.get("teknik", "")}, "klise_bidang": {"hindari": []},
                             "permintaan_klien": feedback}
                review, picked = self._select(ctx, state, direction, concept.get("rancangan"), candidates, palette, knowledge)
                chosen = picked if review is not None else chosen
        else:
            chosen = self.constructor.build(concept["konstruksi"], lock["font"], unit)
        composition = lockup(chosen["bentuk"], brand_name(state), lock["font"], lock["case"], lock["layout"], "dark", chosen["unit"])
        return {"komposisi": composition, "konstruksi": chosen["konstruksi"], "lockup": lock, "subjek": subject, "gagasan": idea}

    @staticmethod
    def _result(candidate: dict, lock: dict, technique: str, plan: str, sketches: int) -> dict:
        return {"komposisi": candidate["komposisi"], "konstruksi": candidate["konstruksi"], "lockup": lock, "tinjauan": None,
                "teknik": technique, "rencana": plan, "sketsa": sketches}

    @staticmethod
    def _select(ctx: Context, state: dict, direction: dict, recipe: dict | None, candidates: list[dict], palette: dict,
                knowledge: dict, known: LogoReview | None = None) -> tuple[LogoReview | None, dict]:
        """Art Director memilih sketsa terbaik lewat turnamen round-robin berpasangan (setiap pasangan dua kali, urutan dibalik),
        lalu menilai pemenangnya dengan skor mutlak. known adalah tinjauan sketsa pertama (petahana) bila sudah ada: petahana menang
        seri dan tidak dinilai ulang. Mengembalikan (tinjauan pemenang atau None bila gagal, pemenang)."""
        profile = state["profil"]
        brief = {"nama_usaha": brand_name(state), "bidang": profile["bidang"], "produk": profile["produk"],
                 "gaya_klien": profile.get("gaya", []), "gaya": direction["id"], "teknik": knowledge["teknik"].get("nama", ""),
                 "klise_bidang": knowledge["klise_bidang"].get("hindari", [])}
        if knowledge.get("permintaan_klien"):
            brief["permintaan_klien"] = knowledge["permintaan_klien"]
        if recipe:
            brief["konsep"] = {"subjek": recipe["subjek"], "gagasan": recipe["gagasan"]}
        if profile.get("kesan_dihindari"):
            brief["kesan_dihindari"] = profile["kesan_dihindari"]
        if profile.get("pesaing"):
            brief["pesaing"] = profile["pesaing"]
        try:
            specs = [(build_free(item["komposisi"], palette, brief["nama_usaha"]),
                      build_free_icon(item["komposisi"], palette, brief["nama_usaha"])) for item in candidates]
        except Exception:  # noqa: BLE001
            logger.warning("Seleksi logo profesional %s dilewati.", direction["id"], exc_info=True)
            return None, candidates[0]
        index = ProLogoDesigner._tournament(ctx, brief, candidates, specs, known is not None) if len(candidates) > 1 else 0
        if index is None:
            return None, candidates[0]
        if index == 0 and known is not None:
            return known, candidates[0]
        try:
            review = ctx.llm.json(REVIEW_SYSTEM + REVIEW_CRAFT + UNTRUSTED_NOTICE, data_block(brief), LogoReview,
                                  images=review_images(*specs[index]))
        except Exception:  # noqa: BLE001
            logger.warning("Tinjauan logo profesional %s dilewati.", direction["id"], exc_info=True)
            review = None
        return review, candidates[index]

    @staticmethod
    def _tournament(ctx: Context, brief: dict, candidates: list[dict], specs: list[tuple[dict, dict]], incumbent: bool) -> int | None:
        """Indeks pemenang turnamen berpasangan, atau None bila semua perbandingan gagal. Poin sama dipecahkan dengan
        mengutamakan petahana (bila ada), lalu peringkat kerajinan otomatis."""
        sheets = [candidate_sheet(*spec) for spec in specs]
        jobs = [(left, right) for first, second in combinations(range(len(candidates)), 2) for left, right in ((first, second), (second, first))]

        def judge(job: tuple[int, int]):
            left, right = job
            pair = {**brief, "gagasan_a": candidates[left]["konstruksi"].get("gagasan", ""),
                    "gagasan_b": candidates[right]["konstruksi"].get("gagasan", "")}
            try:
                verdict = ctx.llm.json(PAIR_SYSTEM + REVIEW_CRAFT + UNTRUSTED_NOTICE, data_block(pair), PairVerdict,
                                       images=[sheets[left], sheets[right]])
            except Exception:  # noqa: BLE001
                logger.warning("Perbandingan sketsa %s lawan %s dilewati.", left, right, exc_info=True)
                return left, right, None, False
            return left, right, {"A": left, "B": right}.get(verdict.pemenang), True

        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            outcomes = list(pool.map(carry(judge), jobs))
        if not any(done for *_, done in outcomes):
            return None
        points = tally(len(candidates), [(left, right, winner) for left, right, winner, _ in outcomes])
        return max(range(len(candidates)), key=lambda item: (points[item], incumbent and item == 0, craft_rank(candidates[item])))
