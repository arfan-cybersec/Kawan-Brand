import logging
from concurrent.futures import ThreadPoolExecutor

from app.agents.base import Context, brand_name
from app.agents.knowledge import detect_industry
from app.agents.logo_checks import LogoChecker
from app.agents.logo_free import FreeLogoDesigner
from app.agents.logo_knowledge import assign_techniques
from app.agents.logo_plan import COMPOSITION_EN, ConceptPlanner, apply_adjustments
from app.agents.logo_pro import ProLogoDesigner, assign_fonts
from app.agents.logo_review import LogoReviewer
from app.agents.logo_revision import RevisionPlanner
from app.agents.logo_symbol import SymbolDesigner
from app.agents.strategist import image_prompt
from app.core.activity import carry
from app.core.llm import ModelError
from app.render import color, raster
from app.render.fonts import LOGO_FONTS
from app.render.free import build_free, build_free_icon
from app.render.lockup import LAYOUTS
from app.render.glyph_ai import concept_shapes, shapes_from_model
from app.render.logo import mono, png_bytes, svg_text
from app.render.mark import WORD_LAYOUTS, build_logo
from app.render.palette import FONT_SETS, STYLE_FAMILY, adjust_palette, color_system, font as font_entry


logger = logging.getLogger("studio")

# Upaya perbaikan simbol yang berjalan bersamaan: False memperbaiki simbol sebelumnya, True merancang komposisi baru yang lebih sederhana.
REFINE_APPROACHES = (False, True)


class LogoDesignerAgent:
    """Empat konsep logo yang berbeda, versi ikon dan hitam-putih, penanganan revisi klien, serta pemeriksaan ejaan dan keterbacaan."""

    name = "logo_designer_agent"
    title = "Logo Designer Agent"

    def __init__(self) -> None:
        self.planner = RevisionPlanner()
        self.checker = LogoChecker()
        self.symbols = SymbolDesigner()
        self.reviewer = LogoReviewer()
        self.concepts = ConceptPlanner()
        self.free = FreeLogoDesigner()
        self.pro = ProLogoDesigner()

    @staticmethod
    def _free_mode(ctx: Context) -> bool:
        """Logo komposisi bebas dirancang model bahasa bila model teks nyata dipakai tanpa model gambar dan LOGO_FREE aktif."""
        return ctx.images.mock and not ctx.llm.mock and ctx.settings.logo_free

    @classmethod
    def _pro_mode(cls, ctx: Context) -> bool:
        """Lockup bertipografi profesional dan tinjauan berubrik untuk logo komposisi bebas (LOGO_PRO)."""
        return cls._free_mode(ctx) and ctx.settings.logo_pro

    def _pro_concepts(self, state: dict, ctx: Context, recipes: list[dict]) -> list[dict | None]:
        """Konsep profesional untuk tiap arah, dibuat paralel. Yang gagal memakai jalur templat (None); bila semua gagal, galat pertama
        diteruskan agar penyebabnya (login, kuota, model) terlihat dan langkah dapat diulang."""
        directions = state["arah"]
        fonts = assign_fonts(directions)
        techniques = assign_techniques(brand_name(state), recipes)

        def draw(index: int):
            others = [{"gaya": direction["id"], "subjek": other["subjek"]}
                      for position, (direction, other) in enumerate(zip(directions, recipes)) if position != index]
            try:
                # Susunan berselang (samping, atas, ...) agar keempat konsep tidak tampil dengan kerangka yang sama.
                return self.pro.draw(state, ctx, directions[index], recipes[index], others, index, fonts[index],
                                     LAYOUTS[index % len(LAYOUTS)], techniques[index]), None
            except Exception as error:  # noqa: BLE001
                return None, error

        with ThreadPoolExecutor(max_workers=len(directions)) as pool:
            results = list(pool.map(carry(draw), range(len(directions))))
        if all(result is None for result, _ in results):
            error = results[0][1]
            raise error if isinstance(error, ModelError) else ModelError(f"Logo profesional gagal dirancang: {error}")
        for direction, (result, error) in zip(directions, results):
            if result is None:
                logger.warning("Logo profesional arah %s memakai templat karena rancangan model gagal: %s", direction["id"], error)
            elif result["tinjauan"]:
                ctx.db.event(state["id"], self.name, "tinjauan_logo", {
                    "konsep": direction["id"], "skor": result["tinjauan"]["skor"], "diulang": result["tinjauan"]["diulang"],
                    "skor_awal": result["tinjauan"].get("skor_awal", result["tinjauan"]["skor"])})
        return [result for result, _ in results]

    def _free_concepts(self, state: dict, ctx: Context, recipes: list[dict]) -> list[dict | None]:
        """Komposisi bebas untuk tiap konsep, dibuat paralel. Konsep yang gagal dirancang memakai jalur templat (None); bila semua
        gagal, galat pertama diteruskan agar penyebabnya (login, kuota, model) terlihat dan langkah dapat diulang."""
        directions = state["arah"]

        def draw(index: int):
            others = [{"gaya": direction["id"], "subjek": other["subjek"]}
                      for position, (direction, other) in enumerate(zip(directions, recipes)) if position != index]
            try:
                return self.free.draw(state, ctx, directions[index], recipes[index], others), None
            except Exception as error:  # noqa: BLE001
                return None, error

        with ThreadPoolExecutor(max_workers=len(directions)) as pool:
            results = list(pool.map(carry(draw), range(len(directions))))
        if all(draft is None for draft, _ in results):
            error = results[0][1]
            raise error if isinstance(error, ModelError) else ModelError(f"Logo bebas gagal dirancang: {error}")
        for direction, (draft, error) in zip(directions, results):
            if draft is None:
                logger.warning("Logo bebas arah %s memakai templat karena rancangan model gagal: %s", direction["id"], error)
        return [draft.composition() if draft else None for draft, _ in results]

    def design(self, state: dict, ctx: Context) -> list[dict]:
        """Merancang empat konsep yang berbeda (objek, susunan, lencana, warna), lalu membuat satu logo untuk setiap arah desain."""
        directions = state["arah"]
        recipes = self.concepts.plan(state, ctx, ideate=self._pro_mode(ctx))
        if not ctx.llm.mock:
            ctx.db.event(state["id"], self.name, "rencana_konsep", {
                "sumber": "ai" if any(item["sumber"] == "ai" for item in recipes) else "aturan", "subjek": [item["subjek"] for item in recipes]})
        if ctx.images.mock:
            if self._pro_mode(ctx):
                drafts = self._pro_concepts(state, ctx, recipes)
                compositions = [draft["komposisi"] if draft else None for draft in drafts]
                fallback = any(item is None for item in compositions)
                glyphs = self._symbols(state, ctx, recipes) if fallback else [None] * len(directions)
                concepts = [self._vector_concept(state, ctx, f"k{i}", direction, 1, {}, direction["prompt"], glyph, recipe, composition)
                            for i, (direction, glyph, recipe, composition) in enumerate(zip(directions, glyphs, recipes, compositions), 1)]
                for concept, draft in zip(concepts, drafts):
                    if draft:
                        # Konstruksi dan pengaturan lockup disimpan agar revisi klien dapat menyunting simbol yang sama.
                        concept.update(konstruksi=draft["konstruksi"], lockup=draft["lockup"], teknik=draft["teknik"])
                    if draft and draft["tinjauan"]:
                        concept["tinjauan"] = draft["tinjauan"]
            elif self._free_mode(ctx):
                compositions = self._free_concepts(state, ctx, recipes)
                fallback = any(item is None for item in compositions)
                glyphs = self._symbols(state, ctx, recipes) if fallback else [None] * len(directions)
                concepts = [self._vector_concept(state, ctx, f"k{i}", direction, 1, {}, direction["prompt"], glyph, recipe, composition)
                            for i, (direction, glyph, recipe, composition) in enumerate(zip(directions, glyphs, recipes, compositions), 1)]
            else:
                glyphs = self._symbols(state, ctx, recipes)
                concepts = [self._vector_concept(state, ctx, f"k{i}", direction, 1, {}, direction["prompt"], glyph, recipe)
                            for i, (direction, glyph, recipe) in enumerate(zip(directions, glyphs, recipes), 1)]
            if ctx.settings.logo_review and ctx.settings.llm_vision and not ctx.llm.mock:
                self._refine(state, ctx, concepts)
            return concepts
        prompts = [self._raster_prompt(state, direction, recipe) for direction, recipe in zip(directions, recipes)]
        ctx.spend_images(state, len(directions))
        with ThreadPoolExecutor(max_workers=len(directions)) as pool:
            images = list(pool.map(carry(ctx.images.generate), prompts))
        return [self._raster_concept(state, ctx, f"k{i}", direction, 1, image, prompt, None, recipe)
                for i, (direction, image, prompt, recipe) in enumerate(zip(directions, images, prompts, recipes), 1)]

    @staticmethod
    def _raster_prompt(state: dict, direction: dict, recipe: dict) -> str:
        profile = state["profil"]
        industry = detect_industry(profile["bidang"], profile["produk"])
        return image_prompt(brand_name(state), profile, industry, direction["id"], direction["palet"],
                            recipe["inggris"], COMPOSITION_EN[recipe["komposisi"]])

    def _symbols(self, state: dict, ctx: Context, recipes: list[dict]) -> list[list[dict] | None]:
        """Simbol rancangan model bahasa untuk tiap konsep, dibuat paralel; tiap konsep menggambar objeknya sendiri dan tahu objek konsep lain.

        Mode mock dan konsep monogram memakai pustaka bentuk. Bila hanya sebagian rancangan gagal, konsep itu memakai motif pustakanya;
        bila semua yang dicoba gagal, galat diteruskan agar langkah ini dapat diulang dan penyebabnya (login, kuota, model) terlihat.
        """
        directions = state["arah"]
        if ctx.llm.mock:
            return [None] * len(directions)

        def draw(index: int):
            recipe = recipes[index]
            if recipe["simbol"] == "monogram":
                return None, None
            others = [{"gaya": direction["id"], "subjek": other["subjek"]}
                      for position, (direction, other) in enumerate(zip(directions, recipes)) if position != index]
            try:
                return self.symbols.draw(state, ctx, directions[index], recipe, others), None
            except ModelError as error:
                return None, error

        with ThreadPoolExecutor(max_workers=len(directions)) as pool:
            results = list(pool.map(carry(draw), range(len(directions))))
        attempted = [(glyph, error) for (glyph, error), recipe in zip(results, recipes) if recipe["simbol"] != "monogram"]
        if attempted and all(glyph is None for glyph, _ in attempted):
            raise attempted[0][1]
        for direction, recipe, (glyph, error) in zip(directions, recipes, results):
            if glyph is None and recipe["simbol"] != "monogram":
                logger.warning("Simbol arah %s memakai pustaka bentuk karena rancangan model gagal: %s", direction["id"], error)
        return [glyph for glyph, _ in results]

    def _refine(self, state: dict, ctx: Context, concepts: list[dict]) -> None:
        """Art Director melihat setiap logo yang simbolnya dirancang AI; logo bercacat digambar ulang sekali. Konsep diganti di tempat."""
        # Logo terkonstruksi sudah melewati seleksi Art Director di ProLogoDesigner, meskipun tinjauannya gagal.
        targets = [index for index, concept in enumerate(concepts)
                   if (concept.get("glyph") or concept.get("komposisi")) and not concept.get("tinjauan") and not concept.get("konstruksi")]
        if not targets:
            return
        with ThreadPoolExecutor(max_workers=len(targets)) as pool:
            refined = list(pool.map(carry(lambda index: self._refine_one(state, ctx, concepts[index])), targets))
        for index, concept in zip(targets, refined):
            concepts[index] = concept

    def _refine_one(self, state: dict, ctx: Context, concept: dict) -> dict:
        """Tinjauan hanya pelengkap: bila gagal, konsep asli dipakai apa adanya. Logo bercacat digambar ulang dua cara sekaligus
        (memperbaiki dan menyederhanakan), lalu hasil terbaik dipakai hanya bila lebih baik daripada aslinya."""
        direction = next(d for d in state["arah"] if d["id"] == concept["arah_id"])
        recipe = concept.get("rancangan")
        try:
            first = self.reviewer.review(state, ctx, direction, ctx.assets.read(state["id"], concept["aset"]["png"]), recipe)
        except Exception:  # noqa: BLE001
            logger.warning("Tinjauan logo %s dilewati.", concept["id"], exc_info=True)
            return concept
        concept = {**concept, "tinjauan": {"skor": first.skor, "masalah": first.masalah, "diulang": False}}
        result = concept
        if self.reviewer.needs_work(first):
            with ThreadPoolExecutor(max_workers=len(REFINE_APPROACHES)) as pool:
                tries = list(pool.map(carry(lambda simplify: self._try_refine(state, ctx, concept, direction, first, simplify)), REFINE_APPROACHES))
            candidates = [item for item in tries if item is not None]
            if candidates:
                drawn, second = max(candidates, key=lambda item: item[1].skor)
                if self.reviewer.better(first, second):
                    glyph, composition = (None, drawn) if concept.get("komposisi") else (drawn, None)
                    result = self._vector_concept(state, ctx, concept["id"], direction, concept["versi"], concept["penyesuaian"],
                                                  concept["prompt"], glyph, recipe, composition)
                    result["tinjauan"] = {"skor": second.skor, "masalah": second.masalah, "diulang": True, "skor_awal": first.skor}
        ctx.db.event(state["id"], self.name, "tinjauan_logo", {
            "konsep": concept["id"], "skor": result["tinjauan"]["skor"], "diulang": result["tinjauan"]["diulang"],
            "skor_awal": first.skor})
        return result

    def _try_refine(self, state: dict, ctx: Context, concept: dict, direction: dict, first, simplify: bool):
        """Satu upaya menggambar ulang simbol (atau seluruh komposisi bebas) lalu meninjau hasilnya: (rancangan, tinjauan), atau None bila gagal."""
        recipe = concept.get("rancangan")
        try:
            if concept.get("komposisi"):
                drawn = self.free.refine(state, ctx, concept, first, simplify).composition()
                spec, _ = self._vector_spec(state, direction, concept["penyesuaian"], None, recipe, drawn)
            else:
                drawn = self.symbols.refine(state, ctx, concept, first, simplify)
                spec, _ = self._vector_spec(state, direction, concept["penyesuaian"], drawn, recipe)
            return drawn, self.reviewer.review(state, ctx, direction, png_bytes(spec, 1024, "#FFFFFF"), recipe)
        except Exception:  # noqa: BLE001
            logger.warning("Perbaikan simbol %s dilewati.", concept["id"], exc_info=True)
            return None

    @staticmethod
    def _ai_symbols(ctx: Context) -> bool:
        """Simbol vektor dirancang model bahasa bila model teks nyata dipakai tanpa model gambar."""
        return ctx.images.mock and not ctx.llm.mock

    def plan_revision(self, feedback: str, concept: dict, ctx: Context) -> dict:
        return self.planner.run(feedback, concept["penyesuaian"], concept["prompt"], ctx, ai_symbol=self._ai_symbols(ctx))

    def regenerate(self, state: dict, ctx: Context, concept: dict, plan: dict) -> dict:
        plan = self._fit_layout(state, plan)
        direction = next(d for d in state["arah"] if d["id"] == concept["arah_id"])
        version = concept["versi"] + 1
        recipe = concept.get("rancangan")
        if ctx.images.mock:
            if concept.get("konstruksi"):
                draft = self.pro.redraw(state, ctx, concept, plan["umpan_balik"], plan["penyesuaian"], plan.get("gambar_ulang", False))
                if recipe and draft["subjek"]:
                    recipe = {**recipe, "subjek": draft["subjek"], "gagasan": draft["gagasan"] or recipe["gagasan"]}
                result = self._vector_concept(state, ctx, concept["id"], direction, version, plan["penyesuaian"], plan["prompt"], None,
                                              recipe, draft["komposisi"])
                result.update(konstruksi=draft["konstruksi"], lockup=draft["lockup"], teknik=concept.get("teknik"))
                return result
            if concept.get("komposisi"):
                # Logo bebas selalu dirancang ulang utuh oleh model sesuai permintaan klien; penyesuaian warna dan font tetap berlaku.
                draft = self.free.redraw(state, ctx, concept, plan["umpan_balik"])
                if recipe:
                    recipe = {**recipe, "subjek": draft.subjek or recipe["subjek"], "gagasan": draft.gagasan or recipe["gagasan"]}
                return self._vector_concept(state, ctx, concept["id"], direction, version, plan["penyesuaian"], plan["prompt"], None,
                                            recipe, draft.composition())
            glyph = concept.get("glyph")
            if plan.get("gambar_ulang"):
                draft = self.symbols.redraw(state, ctx, concept, plan["umpan_balik"])
                glyph = draft.bentuk
                if recipe:
                    # Objek dan gagasan konsep mengikuti simbol baru yang diminta klien, bukan rancangan awal.
                    recipe = {**recipe, "subjek": draft.subjek or recipe["subjek"], "gagasan": draft.gagasan or recipe["gagasan"], "simbol": "gambar"}
            return self._vector_concept(state, ctx, concept["id"], direction, version, plan["penyesuaian"], plan["prompt"], glyph,
                                        apply_adjustments(recipe, plan["penyesuaian"]))
        ctx.spend_images(state, 1)
        image = ctx.images.generate(plan["prompt"])
        return self._raster_concept(state, ctx, concept["id"], direction, version, image, plan["prompt"], plan["penyesuaian"],
                                    apply_adjustments(recipe, plan["penyesuaian"]))

    @staticmethod
    def _fit_layout(state: dict, plan: dict) -> dict:
        """Susunan yang membagi nama menurut kata tidak berlaku untuk nama satu kata: yang tergambar adalah susunan bersusun, jadi itu
        pula yang dicatat pada penyesuaian konsep (agar keterangan dan semua varian logo sama)."""
        if plan["penyesuaian"].get("layout") in WORD_LAYOUTS and len(brand_name(state).split()) < 2:
            return {**plan, "penyesuaian": {**plan["penyesuaian"], "layout": "stacked"}}
        return plan

    def finish(self, state: dict, ctx: Context, concept: dict) -> dict:
        """Melengkapi konsep terpilih: varian ikon dan hitam-putih, palet akhir, lalu pemeriksaan mandiri."""
        variants = self.variants(state, ctx, concept)
        return {"varian": variants, "warna": self.final_colors(state, ctx, concept),
                "qc": self.checker.run(state, ctx, concept, variants)}

    def _vector_spec(self, state, direction, adjustments, glyph, recipe=None, composition=None) -> tuple[dict, dict]:
        rules = color.parse_avoided(state["profil"]["warna_dihindari"])
        palette = adjust_palette(direction["palet"], rules, adjustments)
        if composition:
            return build_free(composition, palette, brand_name(state), adjustments), palette
        spec = build_logo(brand_name(state), direction["motif"], direction["id"], palette,
                          direction["tata_letak"], "penuh", adjustments, shapes_from_model(glyph) if glyph else None, recipe)
        return spec, palette

    def _vector_concept(self, state, ctx, concept_id, direction, version, adjustments, prompt, glyph=None, recipe=None,
                        composition=None) -> dict:
        if composition:
            glyph = None
            if recipe:
                # Font nama mengikuti pilihan model, agar keterangan konsep, palet akhir, dan panduan menyebut font yang benar.
                recipe = {**recipe, "huruf": composition["teks"][0]["font"]}
        spec, palette = self._vector_spec(state, direction, adjustments, glyph, recipe, composition)
        base = f"konsep/{concept_id}_v{version}"
        ctx.assets.save(state["id"], f"{base}.svg", svg_text(spec))
        ctx.assets.save(state["id"], f"{base}.png", png_bytes(spec, 1024, "#FFFFFF"))
        return {"id": concept_id, "arah_id": direction["id"], "arah_nama": direction["nama"], "versi": version,
                "mode": "vektor", "prompt": prompt, "penyesuaian": adjustments, "spec": spec, "palet": palette,
                "glyph": glyph, "komposisi": composition, "sumber_simbol": "ai" if glyph or composition else "pustaka",
                "rancangan": recipe, "aset": {"png": f"{base}.png", "svg": f"{base}.svg"}}

    def _raster_concept(self, state, ctx, concept_id, direction, version, image, prompt, adjustments=None, recipe=None) -> dict:
        path = f"konsep/{concept_id}_v{version}.png"
        ctx.assets.save(state["id"], path, image)
        return {"id": concept_id, "arah_id": direction["id"], "arah_nama": direction["nama"], "versi": version,
                "mode": "raster", "prompt": prompt, "penyesuaian": adjustments or {}, "spec": None,
                "palet": direction["palet"], "rancangan": recipe, "aset": {"png": path}}

    def variants(self, state: dict, ctx: Context, concept: dict) -> dict:
        """Versi ikon saja serta versi hitam dan putih untuk konsep terpilih."""
        pid, base = state["id"], f"varian/{concept['id']}"
        result: dict[str, dict] = {}
        if concept["mode"] == "vektor":
            spec = concept["spec"]
            direction = next(d for d in state["arah"] if d["id"] == concept["arah_id"])
            args = (brand_name(state), direction["motif"], direction["id"], concept["palet"], direction["tata_letak"])
            icon = (build_free_icon(concept["komposisi"], concept["palet"], brand_name(state), concept["penyesuaian"])
                    if concept.get("komposisi") else
                    build_logo(*args, "ikon", concept["penyesuaian"], concept_shapes(concept), concept.get("rancangan")))
            parts = {
                "ikon": (icon, 800, None),
                "bw_hitam": (mono(spec, "#000000", "#FFFFFF"), 1024, "#FFFFFF"),
                "bw_putih": (mono(spec, "#FFFFFF", "#000000"), 1024, "#111111"),
            }
            for label, (item, width, background) in parts.items():
                ctx.assets.save(pid, f"{base}_{label}.svg", svg_text(item))
                ctx.assets.save(pid, f"{base}_{label}.png", png_bytes(item, width, background))
                result[label] = {"png": f"{base}_{label}.png", "svg": f"{base}_{label}.svg"}
            return result
        ctx.spend_images(state, 1)
        icon = ctx.images.generate(concept["prompt"] + " Show the symbol only, with no text at all.")
        ctx.assets.save(pid, f"{base}_ikon.png", icon)
        result["ikon"] = {"png": f"{base}_ikon.png"}
        main = raster.load(ctx.assets.read(pid, concept["aset"]["png"]))
        for label, ink, backdrop in (("bw_hitam", "#000000", (255, 255, 255, 255)), ("bw_putih", "#FFFFFF", (17, 17, 17, 255))):
            preview = raster.flatten(raster.mono_from_raster(main, ink), backdrop)
            ctx.assets.save(pid, f"{base}_{label}.png", raster.to_png(preview))
            result[label] = {"png": f"{base}_{label}.png"}
        return result

    def final_colors(self, state: dict, ctx: Context, concept: dict) -> dict:
        """Palet dan font akhir mengikuti logo terpilih, termasuk perubahan warna dari revisi."""
        rules = color.parse_avoided(state["profil"]["warna_dihindari"])
        if concept["mode"] == "vektor":
            base = concept["palet"]
        else:
            image = raster.load(ctx.assets.read(state["id"], concept["aset"]["png"]))
            found = raster.dominant_colors(raster.remove_background(image), 3)
            fallback = concept["palet"]
            primary = found[0] if found else fallback["primary"]
            hue = color.hex_to_hsl(primary)[0]
            base = {"primary": primary, "secondary": found[1] if len(found) > 1 else color.hsl_to_hex(hue, .3, .5),
                    "accent": found[2] if len(found) > 2 else fallback["accent"],
                    "dark": color.avoid(color.hsl_to_hex(hue, .3, .12), rules),
                    "light": "#FFFFFF" if not any(r["jenis"] == "light" for r in rules) else color.hsl_to_hex(hue, .3, .88)}
        adjusted = (concept["penyesuaian"] or {}).get("font")
        logo_font = adjusted or (concept.get("rancangan") or {}).get("huruf")
        system = color_system(base, rules, adjusted if adjusted in FONT_SETS else STYLE_FAMILY[concept["arah_id"]])
        if concept["mode"] == "vektor" and logo_font in LOGO_FONTS:
            info = LOGO_FONTS[logo_font]
            system["tipografi"].append(font_entry("Nama pada logo", info["nama"], info["jenis"]))
        return system
