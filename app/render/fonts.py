from functools import lru_cache
from pathlib import Path

from PIL import ImageFont


FONT_DIR = Path(__file__).parent / "fontfiles"
# Daftar berkas dicoba berurutan; Pillow mencari di direktori font sistem.
FAMILIES: dict[str, dict] = {
    "sans": {
        "normal": ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "Helvetica.ttc"],
        "bold": ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "Helvetica.ttc"],
        "css": "'Segoe UI','Helvetica Neue',Arial,sans-serif",
    },
    "serif": {
        "normal": ["georgia.ttf", "times.ttf", "DejaVuSerif.ttf", "Times New Roman.ttf"],
        "bold": ["georgiab.ttf", "timesbd.ttf", "DejaVuSerif-Bold.ttf", "Times New Roman Bold.ttf"],
        "css": "Georgia,'Times New Roman',serif",
    },
    "rounded": {
        "normal": ["trebuc.ttf", "verdana.ttf", "DejaVuSans.ttf"],
        "bold": ["trebucbd.ttf", "verdanab.ttf", "DejaVuSans-Bold.ttf"],
        "css": "'Trebuchet MS','Segoe UI',Verdana,sans-serif",
    },
    "display": {
        "normal": ["ariblk.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"],
        "bold": ["ariblk.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"],
        "css": "'Arial Black','Segoe UI',Arial,sans-serif",
    },
}
# Font nama usaha pilihan AI per konsep logo: Google Fonts berlisensi SIL OFL, disertakan di fontfiles/ bersama lisensinya.
# Semuanya satu ketebalan. kapital: bentuk hurufnya sudah kapital; skrip: tulisan sambung yang rusak bila dikapitalkan.
LOGO_FONTS: dict[str, dict] = {
    "archivo": {"berkas": "ArchivoBlack-Regular.ttf", "nama": "Archivo Black", "jenis": "sans-serif", "watak": "sans tebal dan tegas"},
    "bebas": {"berkas": "BebasNeue-Regular.ttf", "nama": "Bebas Neue", "jenis": "sans-serif", "watak": "kapital ramping dan tinggi",
              "kapital": True},
    "staatliches": {"berkas": "Staatliches-Regular.ttf", "nama": "Staatliches", "jenis": "sans-serif",
                    "watak": "kapital ala poster retro", "kapital": True},
    "righteous": {"berkas": "Righteous-Regular.ttf", "nama": "Righteous", "jenis": "sans-serif", "watak": "sans membulat bergaya retro"},
    "titan": {"berkas": "TitanOne-Regular.ttf", "nama": "Titan One", "jenis": "sans-serif", "watak": "gemuk dan bulat, ceria"},
    "paytone": {"berkas": "PaytoneOne-Regular.ttf", "nama": "Paytone One", "jenis": "sans-serif", "watak": "tebal membulat dan ramah"},
    "abril": {"berkas": "AbrilFatface-Regular.ttf", "nama": "Abril Fatface", "jenis": "serif", "watak": "serif kontras tinggi, mewah"},
    "dmserif": {"berkas": "DMSerifDisplay-Regular.ttf", "nama": "DM Serif Display", "jenis": "serif", "watak": "serif elegan dan hangat"},
    "yeseva": {"berkas": "YesevaOne-Regular.ttf", "nama": "Yeseva One", "jenis": "serif", "watak": "serif lembut dan anggun"},
    "marcellus": {"berkas": "Marcellus-Regular.ttf", "nama": "Marcellus", "jenis": "serif", "watak": "serif klasik berwibawa"},
    "alfaslab": {"berkas": "AlfaSlabOne-Regular.ttf", "nama": "Alfa Slab One", "jenis": "serif", "watak": "slab tebal dan kokoh"},
    "cinzel": {"berkas": "CinzelDecorative-Regular.ttf", "nama": "Cinzel Decorative", "jenis": "serif", "watak": "kapital Romawi klasik",
               "kapital": True},
    "pacifico": {"berkas": "Pacifico-Regular.ttf", "nama": "Pacifico", "jenis": "cursive", "watak": "tulisan tangan santai", "skrip": True},
    "lobster": {"berkas": "Lobster-Regular.ttf", "nama": "Lobster", "jenis": "cursive", "watak": "tulisan sambung tebal retro", "skrip": True},
    "kaushan": {"berkas": "KaushanScript-Regular.ttf", "nama": "Kaushan Script", "jenis": "cursive", "watak": "goresan kuas dinamis",
                "skrip": True},
    "anton": {"berkas": "Anton-Regular.ttf", "nama": "Anton", "jenis": "sans-serif", "watak": "sans kondensed tebal dan lantang"},
    "bungee": {"berkas": "Bungee-Regular.ttf", "nama": "Bungee", "jenis": "sans-serif", "watak": "kapital blok bergaya papan petunjuk jalan",
               "kapital": True},
    "lilita": {"berkas": "LilitaOne-Regular.ttf", "nama": "Lilita One", "jenis": "sans-serif", "watak": "tebal membulat, hangat dan bersemangat"},
    "limelight": {"berkas": "Limelight-Regular.ttf", "nama": "Limelight", "jenis": "serif", "watak": "art deco yang glamor dan retro"},
    "rozha": {"berkas": "RozhaOne-Regular.ttf", "nama": "Rozha One", "jenis": "serif", "watak": "serif kontras tinggi yang dramatis"},
    "shrikhand": {"berkas": "Shrikhand-Regular.ttf", "nama": "Shrikhand", "jenis": "serif", "watak": "miring tebal bergaya retro yang ceria"},
    "bevan": {"berkas": "Bevan-Regular.ttf", "nama": "Bevan", "jenis": "serif", "watak": "slab sangat tebal, kokoh dan tradisional"},
    "amatic": {"berkas": "AmaticSC-Regular.ttf", "nama": "Amatic SC", "jenis": "sans-serif",
               "watak": "tulisan tangan kapital ramping, nuansa pengrajin", "kapital": True},
    # Huruf teks profesional (pro) yang lazim dipakai studio identitas; Logo Designer profesional hanya memilih dari kelompok ini.
    "jakarta": {"berkas": "PlusJakartaSans-ExtraBold.ttf", "nama": "Plus Jakarta Sans", "jenis": "sans-serif",
                "watak": "sans geometris modern buatan Indonesia, tegas dan ramah", "pro": True},
    "manrope": {"berkas": "Manrope-Bold.ttf", "nama": "Manrope", "jenis": "sans-serif", "watak": "sans modern yang rapi dan teknis",
                "pro": True},
    "outfit": {"berkas": "Outfit-SemiBold.ttf", "nama": "Outfit", "jenis": "sans-serif", "watak": "sans geometris bersih dan bersahabat",
               "pro": True},
    "sora": {"berkas": "Sora-SemiBold.ttf", "nama": "Sora", "jenis": "sans-serif", "watak": "sans lebar yang futuristis dan tenang",
             "pro": True},
    "spacegrotesk": {"berkas": "SpaceGrotesk-Bold.ttf", "nama": "Space Grotesk", "jenis": "sans-serif",
                     "watak": "grotesk berkarakter untuk teknologi dan kreatif", "pro": True},
    "syne": {"berkas": "Syne-Bold.ttf", "nama": "Syne", "jenis": "sans-serif", "watak": "sans lebar yang artistik dan berani", "pro": True},
    "bricolage": {"berkas": "BricolageGrotesque-Bold.ttf", "nama": "Bricolage Grotesque", "jenis": "sans-serif",
                  "watak": "grotesk kontemporer yang hangat dan berkarakter", "pro": True},
    "unbounded": {"berkas": "Unbounded-Bold.ttf", "nama": "Unbounded", "jenis": "sans-serif",
                  "watak": "sans lebar membulat, muda dan energik", "pro": True},
    "josefin": {"berkas": "JosefinSans-Bold.ttf", "nama": "Josefin Sans", "jenis": "sans-serif",
                "watak": "sans geometris bernuansa vintage yang elegan", "pro": True},
    "fraunces": {"berkas": "Fraunces-SemiBold.ttf", "nama": "Fraunces", "jenis": "serif", "watak": "serif lembut yang hangat dan akrab",
                 "pro": True},
    "playfair": {"berkas": "PlayfairDisplay-Bold.ttf", "nama": "Playfair Display", "jenis": "serif",
                 "watak": "serif kontras tinggi yang mewah", "pro": True},
    "cormorant": {"berkas": "CormorantGaramond-SemiBold.ttf", "nama": "Cormorant Garamond", "jenis": "serif",
                  "watak": "serif klasik yang anggun dan ringan", "pro": True},
    "youngserif": {"berkas": "YoungSerif-Regular.ttf", "nama": "Young Serif", "jenis": "serif",
                   "watak": "serif tebal bernuansa warisan yang ramah", "pro": True},
    "instrument": {"berkas": "InstrumentSerif-Regular.ttf", "nama": "Instrument Serif", "jenis": "serif",
                   "watak": "serif ramping editorial yang elegan", "pro": True},
}
PRO_FONTS = tuple(key for key, item in LOGO_FONTS.items() if item.get("pro"))
for _key, _item in LOGO_FONTS.items():
    _path = str(FONT_DIR / _item["berkas"])
    FAMILIES[_key] = {"normal": [_path], "bold": [_path], "css": f"'{_item['nama']}',{_item['jenis']}"}


@lru_cache(maxsize=256)
def load_font(family: str, bold: bool, size: int) -> ImageFont.FreeTypeFont:
    config = FAMILIES.get(family, FAMILIES["sans"])
    for name in config["bold" if bold else "normal"]:
        try:
            return ImageFont.truetype(name, max(size, 1))
        except OSError:
            continue
    if family in LOGO_FONTS:
        return load_font("sans", bold, size)
    return ImageFont.load_default(max(size, 1))


def css_stack(family: str) -> str:
    return FAMILIES.get(family, FAMILIES["sans"])["css"]


def text_width(text: str, family: str, bold: bool, size: float) -> float:
    reference = 200
    return load_font(family, bold, reference).getlength(text) * size / reference


def text_extent(text: str, family: str, bold: bool, size: float) -> tuple[float, float]:
    """Jarak tinta teks di atas dan di bawah garis dasar pada ukuran tertentu (keduanya tidak negatif).

    Font hias dan tulisan sambung punya sundulan serta ekor yang jauh melampaui ukuran huruf kapital biasa."""
    reference = 200
    _, top, _, bottom = load_font(family, bold, reference).getbbox(text, anchor="ls")
    return max(-top, 0) * size / reference, max(bottom, 0) * size / reference
