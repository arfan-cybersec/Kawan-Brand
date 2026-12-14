from PIL import Image

from app.agents.base import Context, brand_name
from app.render import raster
from app.render.free import build_free_icon
from app.render.glyph_ai import concept_shapes
from app.render.logo import mono, render_image
from app.render.mark import build_logo


class LogoKit:
    """Penyedia gambar RGBA logo terpilih dalam berbagai versi, baik vektor maupun raster."""

    def __init__(self, state: dict, ctx: Context):
        self.state, self.ctx = state, ctx
        self.concept = next(c for c in state["konsep"] if c["id"] == state["konsep_terpilih"])
        self.vector = self.concept["mode"] == "vektor"
        self.palette = self.concept["palet"]
        self._cache: dict = {}
        if self.vector:
            direction = next(d for d in state["arah"] if d["id"] == self.concept["arah_id"])
            self._args = (brand_name(state), direction["motif"], direction["id"], self.palette, direction["tata_letak"])

    def _raster(self, key: str) -> Image.Image:
        if key not in self._cache:
            path = self.state["varian"][key]["png"] if key == "ikon" else self.concept["aset"]["png"]
            self._cache[key] = raster.remove_background(raster.load(self.ctx.assets.read(self.state["id"], path)))
        return self._cache[key]

    def _spec(self, variant: str) -> dict:
        if variant == "penuh":
            return self.concept["spec"]
        if self.concept.get("komposisi"):
            return build_free_icon(self.concept["komposisi"], self.palette, brand_name(self.state), self.concept["penyesuaian"])
        return build_logo(
            *self._args, variant, self.concept["penyesuaian"], concept_shapes(self.concept), self.concept.get("rancangan"))

    def _fit(self, image: Image.Image, width: int) -> Image.Image:
        box = image.getbbox()
        cropped = image.crop(box) if box else image
        height = max(1, round(cropped.height * width / cropped.width))
        return cropped.resize((width, height), Image.LANCZOS)

    def get(self, variant: str, width: int, treatment: str = "warna", backdrop: str = "#FFFFFF") -> Image.Image:
        """variant: penuh|ikon. treatment: warna|hitam|putih (putih memakai backdrop untuk bagian lubang)."""
        if self.vector:
            spec = self._spec(variant)
            if treatment == "hitam":
                spec = mono(spec, "#000000", "#FFFFFF")
            elif treatment == "putih":
                spec = mono(spec, "#FFFFFF", backdrop)
            image = render_image(spec, 1600 if width > 1024 else 1024)
        else:
            source = self._raster(variant)
            if treatment in {"hitam", "putih"}:
                image = raster.mono_from_raster(source, "#000000" if treatment == "hitam" else "#FFFFFF")
            else:
                image = source
        return self._fit(image, width)
