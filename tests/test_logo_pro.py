"""Logo Designer profesional: transformasi simbol, lockup bertipografi tetap, huruf berbeda per konsep, dan putaran sketsa ulang."""
import threading
from dataclasses import replace

import pytest
from shapely.geometry import Polygon

from app.agents.logo_designer import LogoDesignerAgent
from app.agents.logo_knowledge import assign_techniques, sector
from app.agents.logo_ideas import cliche_markers, is_cliche
from app.agents.logo_pro import assign_fonts, drop_ornaments, tally
from app.agents.strategist import BrandStrategistAgent
from app.modules.export import ExportModule
from app.modules.guideline import GuidelineModule
from app.modules.mockup import MockupModule
from app.render.fonts import PRO_FONTS, text_extent
from app.render.construct import build, construct, unit_for
from app.render.free import build_free, clean_composition, shapes_bounds, transform_path
from app.render.logo import render_image, svg_text
from app.render.outline import stem_ratio
from app.render.lockup import lockup
from tests.helpers import data_of, fake_model_context, model_reply

CIRCLE = [{"jenis": "circle", "warna": "primary", "cx": 500, "cy": 500, "r": 400}]
SKETCH = [{"jenis": "rect", "warna": "dark", "x": 150, "y": 150, "w": 700, "h": 700, "rx": 120},
          {"jenis": "circle", "warna": "light", "cx": 500, "cy": 500, "r": 180}]
BLOCK = {"jenis": "rect", "warna": "dark", "bagian": "latar", "x": 1000, "y": 300, "w": 1000, "h": 400, "rx": 20}
GOOD = {"skor": 9, "sesuai_arahan": True, "rapi": True, "masalah": [], "saran": ""}


def test_path_diskalakan_dan_digeser_termasuk_busur_dan_perintah_relatif():
    moved = transform_path("M100 100 L200 100 A50 50 0 0 1 300 100 l10 20 Z", 2, 5, 7)
    assert moved == "M 205 207 L 405 207 A 100 100 0 0 1 605 207 l 20 40 Z"


def test_lockup_menyusun_simbol_dan_nama_dengan_proporsi_tetap():
    side = lockup(CIRCLE, "Lumera", "cormorant", "upper", "samping")
    left, top, right, bottom = shapes_bounds(side["bentuk"])
    [name] = side["teks"]
    assert name["isi"] == "LUMERA" and name["rata"] == "kiri" and name["x"] > right
    # Garis dasar nama berada di bawah pusat simbol dan di atas tepi bawahnya: nama sejajar optis dengan simbol.
    assert (top + bottom) / 2 < name["y"] < bottom

    stacked = lockup(CIRCLE, "Lumera", "outfit", "lower", "atas")
    left, top, right, bottom = shapes_bounds(stacked["bentuk"])
    [name] = stacked["teks"]
    assert name["rata"] == "tengah" and name["y"] > bottom and name["x"] == pytest.approx((left + right) / 2, abs=1)

    lines = lockup(CIRCLE, "Rasa Minang Uni", "fraunces", "asis", "samping")["teks"]
    assert [line["isi"] for line in lines] == ["Rasa", "Minang Uni"] and lines[0]["ukuran"] == lines[1]["ukuran"]


def test_setiap_konsep_mendapat_huruf_profesional_yang_berbeda():
    fonts = assign_fonts([{"id": "premium"}] * 4)
    assert len(set(fonts)) == 4 and all(font in PRO_FONTS for font in fonts)


def test_teknik_berbeda_per_konsep_dan_huruf_untuk_konsep_monogram():
    techniques = assign_techniques("Kopi Senja", [{"kategori": "minuman"}, {"kategori": "huruf"}, None, {"kategori": "alam"}])
    assert len(set(techniques)) == 4 and techniques[1] == "fusi_huruf"


def test_klise_dipilih_menurut_bidang_usaha():
    assert "tetesan air" in sector("cuci mobil", "mencuci mobil dan detailing")["hindari"]
    assert "kunci pas" in sector("bengkel motor", "servis dan suku cadang motor")["hindari"]
    assert "swoosh" in sector("jasa umum", "macam-macam")["hindari"]


def test_hiasan_kecil_yang_melayang_dibuang_tetapi_bagian_bersambung_dipertahankan():
    body = {"jenis": "rect", "warna": "primary", "x": 300, "y": 300, "w": 400, "h": 500}
    neck = {"jenis": "rect", "warna": "dark", "x": 450, "y": 250, "w": 100, "h": 45}
    cap = {"jenis": "rect", "warna": "accent", "x": 470, "y": 200, "w": 60, "h": 45}
    hole = {"jenis": "circle", "warna": "light", "cx": 500, "cy": 550, "r": 30}
    sparkles = [{"jenis": "circle", "warna": "accent", "cx": 820, "cy": 220, "r": 14},
                {"jenis": "circle", "warna": "accent", "cx": 700, "cy": 280, "r": 14}]
    assert drop_ornaments([body, neck, cap, hole, *sparkles]) == [body, neck, cap, hole]




PALETTE = {"primary": "#1F4E3D", "secondary": "#7FB069", "accent": "#E4A13A", "dark": "#1B1B1B", "light": "#FFFFFF"}
MONOGRAM = {"gagasan": "Huruf K dilubangi dari persegi bersudut bulat.", "bentuk": [
    {"jenis": "persegi", "x": 15, "y": 15, "w": 70, "h": 70, "sudut": 18},
    {"jenis": "huruf", "op": "kurang", "isi": "K", "x": 50, "y": 50, "tinggi": 40}]}


def test_ruang_negatif_adalah_lubang_sejati_yang_tembus_ke_latar_apa_pun():
    shapes, _ = construct(MONOGRAM, 6, "fraunces")
    square = next(item for item in shapes if item["warna"] == "primary")
    assert len(square["cincin"]) >= 2  # tepi luar dan lubang huruf K
    spec = build_free(clean_composition({"bentuk": shapes, "teks": [
        {"isi": "Kue", "font": "fraunces", "warna": "dark", "x": 500, "y": 1100, "lebar": 400, "ukuran": 100}]}), PALETTE, "Kue")
    assert 'fill-rule="evenodd"' in svg_text(spec)
    # Di dalam lubang huruf K latar merah terlihat, bukan bercak putih.
    image = render_image(spec, 400, "#FF0000").convert("RGB")
    [holed] = [element for element in spec["elements"] if element.get("holes")]
    inside = Polygon(max(holed["holes"], key=lambda ring: Polygon(ring).area)).buffer(-3).representative_point()
    scale = 400 / spec["w"]
    assert image.getpixel((round(inside.x * scale), round(inside.y * scale)))[:3] == (255, 0, 0)


def test_warna_berbeda_dipisah_celah_dan_cermin_serta_ulang_simetris():
    layers = dict(build({"bentuk": [{"jenis": "lingkaran", "cx": 50, "cy": 50, "r": 40},
                                     {"jenis": "lingkaran", "warna": "accent", "cx": 50, "cy": 50, "r": 15}]}, 6, "manrope"))
    assert layers["primary"].distance(layers["accent"]) == pytest.approx(0.4 * 6, abs=0.1)
    [(_, leaf)] = build({"bentuk": [{"jenis": "elips", "cx": 30, "cy": 40, "rx": 8, "ry": 20, "rotasi": 30, "cermin": "x"}]}, 6, "manrope")
    left, _, right, _ = leaf.bounds
    assert (left + right) / 2 == pytest.approx(50, abs=0.05)
    [(_, petals)] = build({"bentuk": [{"jenis": "elips", "cx": 50, "cy": 25, "rx": 8, "ry": 18, "ulang": 6}]}, 6, "manrope")
    assert len(petals.geoms) == 6


def test_hiasan_lepas_dibuang_dan_goresan_tidak_lebih_tipis_dari_batang_huruf():
    body = {"jenis": "lingkaran", "cx": 45, "cy": 55, "r": 30}
    sparkle = {"jenis": "lingkaran", "warna": "accent", "cx": 90, "cy": 10, "r": 3}
    seed = {"jenis": "lingkaran", "warna": "accent", "cx": 45, "cy": 55, "r": 4}
    assert [name for name, _ in build({"bentuk": [body, sparkle]}, 6, "manrope")] == ["primary"]
    assert [name for name, _ in build({"bentuk": [body, seed]}, 6, "manrope")] == ["primary", "accent"]
    [(_, thin)] = build({"bentuk": [{"jenis": "garis", "titik": [[10, 50], [90, 50]], "tebal": 0.5, "ujung": "datar"}]}, 6, "manrope")
    assert thin.bounds[3] - thin.bounds[1] == pytest.approx(6, abs=0.05)


def test_sketsa_rusak_ditolak_dengan_galat_yang_jelas():
    for bad in ({"bentuk": []}, {"bentuk": [{"jenis": "bintang", "cx": 1}]},
                {"bentuk": [{"jenis": "lingkaran", "cx": 50, "cy": 50, "r": 30}, {"jenis": "persegi", "op": "kurang", "x": 0, "y": 0, "w": 100, "h": 100}]},
                {"bentuk": [{"jenis": "garis", "titik": [[0, 0]], "tebal": 1}]}):
        with pytest.raises(ValueError):
            construct(bad, 6, "manrope")


def test_garis_simbol_setebal_batang_huruf_nama():
    unit = unit_for(stem_ratio("manrope"))
    shapes, _ = construct({"bentuk": [{"jenis": "busur", "cx": 50, "cy": 50, "r": 36, "tebal": 1}]}, unit, "manrope")
    composition = lockup(shapes, "Kopi Senja", "manrope", "asis", "samping", unit=unit * 10)
    left, top, right, bottom = shapes_bounds(composition["bentuk"])
    stroke = unit / (72 + unit) * (bottom - top)
    [name] = composition["teks"]
    cap = text_extent("H", "manrope", False, name["ukuran"])[0]
    assert stroke == pytest.approx(stem_ratio("manrope") * cap, rel=0.08)


SKETCHES = {"rencana": "Senja dari juring setengah lingkaran.", "sketsa": [
    {"gagasan": "matahari senja", "bentuk": [{"jenis": "juring", "cx": 50, "cy": 60, "r": 36, "dari": 180, "sampai": 360},
                                             {"jenis": "garis", "op": "kurang", "titik": [[10, 46], [90, 46]], "tebal": 0.5}]},
    {"gagasan": "cincin", "bentuk": [{"jenis": "busur", "cx": 50, "cy": 50, "r": 34, "tebal": 1.5}]},
    {"gagasan": "rusak", "bentuk": [{"jenis": "bintang"}]}]}
FIXED = {"rencana": "perbaikan", "sketsa": [
    {"gagasan": "perbaikan sederhana", "bentuk": [{"jenis": "lingkaran", "cx": 50, "cy": 50, "r": 30},
                                                  {"jenis": "persegi", "op": "kurang", "x": 10, "y": 50, "w": 80, "h": 6}]}]}
FIXED_AGAIN = {"rencana": "perbaikan lagi", "sketsa": [{**FIXED["sketsa"][0], "gagasan": "perbaikan kedua"}]}
# Selera Art Director tiruan yang konsisten (tidak bergantung posisi gambar): makin tinggi makin disukai.
TASTE = ("cincin", "matahari senja", "perbaikan sederhana", "perbaikan kedua")


class Studio:
    """Model tiruan: sketsa konstruksi (satu rusak), perbandingan berpasangan menurut TASTE, dan tinjauan berskor per arah dari
    `scores`. Sketsa perbaikan dari sketsa yang sudah diperbaiki menjadi perbaikan kedua."""

    def __init__(self, scores):
        self.scores, self.lock = {style: list(values) for style, values in scores.items()}, threading.Lock()

    def __call__(self, system, user):
        data = data_of(user)
        if "KIT KONSTRUKSI" in system:
            if "catatan_art_director" not in data:
                return SKETCHES
            return FIXED_AGAIN if "perbaikan" in data["sketsa_terpilih"]["gagasan"] else FIXED
        if "membandingkan dua sketsa" in system:
            better = TASTE.index(data["gagasan_a"]) >= TASTE.index(data["gagasan_b"])
            return {"analisis": ["A: rapi.", "B: rapi."], "pemenang": "A" if better else "B"}
        if "sebelum dipresentasikan" in system:
            with self.lock:
                values = self.scores.get(data["gaya"])
                score = values.pop(0) if values else 8
            reply = {**GOOD, "skor": score}
            if score >= 8:
                return reply
            return {**reply, "rapi": False, "masalah": ["Siluet terbaca seperti tanduk."], "saran": "Ganti gagasan."}
        return model_reply(system, user)


def test_klise_bidang_dikenali_tanpa_melarang_arah_alternatif():
    coffee = sector("kedai kopi", "kopi susu")
    markers = cliche_markers(coffee["hindari"], coffee["alternatif"])
    assert is_cliche("cangkir kopi senja", markers) and is_cliche("tiga garis uap", markers)
    # "biji kopi sebagai bagian huruf awal" adalah arah alternatif yang sah, jadi biji tidak dianggap klise.
    assert not is_cliche("biji kopi menjadi huruf S", markers) and not is_cliche("jendela kayu terbuka", markers)


def test_poin_turnamen_menetralkan_bias_posisi():
    # 0 mengalahkan 1 dan 2 mengalahkan 0 pada kedua urutan; pasangan 1-2 selalu dimenangkan gambar pertama (bias posisi): seri.
    verdicts = [(0, 1, 0), (1, 0, 0), (0, 2, 2), (2, 0, 2), (1, 2, 1), (2, 1, 2)]
    assert tally(3, verdicts) == [1.0, 0.5, 1.5]
    assert tally(2, [(0, 1, 0), (1, 0, None)]) == [0.5, 0.5]


def test_sketsa_dibangun_dipilih_art_director_dan_yang_lemah_diperbaiki(settings, database, assets, state):
    calls, pictures = [], []
    config = replace(settings, logo_free=True, logo_pro=True)
    ctx = fake_model_context(config, database, assets, Studio({"premium": [4, 9], "tradisional": [4, 5, 9], "playful": [4, 3, 3]}),
                             calls, pictures, review=True)
    state["profil"].update(cerita="Nama Senja dari kebiasaan pendiri menutup hari dengan kopi di teras.",
                           pesaing=["Kopi Kenangan"], kesan_dihindari=["murahan"])
    state.update(BrandStrategistAgent().run(state, ctx))
    designer = LogoDesignerAgent()
    concepts = designer.design(state, ctx)

    # Ideasi: gagasan klise (cangkir) dibuang meski dipilih kurator, lalu empat gagasan berbeda dipetakan ke empat arah desain.
    subjects = {item["arah_id"]: item["rancangan"]["subjek"] for item in concepts}
    assert subjects == {"minimalis": "huruf S dari alur seduhan", "premium": "matahari terbelah cakrawala",
                        "playful": "burung pulang sarang", "tradisional": "jendela kayu terbuka"}
    premium_plan = next(item for item in concepts if item["arah_id"] == "premium")["rancangan"]
    assert premium_plan["gagasan"].startswith("Matahari senja yang tenggelam") and premium_plan["alasan"]
    ideation = [data_of(user) for system, user in calls if "TUGAS: IDEASI KONSEP LOGO" in system]
    assert len(ideation) == 1 and ideation[0]["cerita"].startswith("Nama Senja") and ideation[0]["pesaing"] == ["Kopi Kenangan"]
    assert not any("TUGAS: RANCANGAN KONSEP LOGO" in system for system, _ in calls)
    database.create(state)
    ideas = next(item for item in database.events(state["id"]) if item["peristiwa"] == "ideasi_konsep")
    assert ideas["rincian"]["klise_dibuang"] >= 1 and ideas["rincian"]["dikurasi"]

    assert all(item["mode"] == "vektor" and item["konstruksi"] and item["lockup"] for item in concepts)
    fonts = [item["komposisi"]["teks"][0]["font"] for item in concepts]
    assert len(set(fonts)) == 4 and all(font in PRO_FONTS for font in fonts)
    assert {item["komposisi"]["teks"][0]["rata"] for item in concepts} == {"kiri", "tengah"}
    assert all(shape["jenis"] == "poligon" for item in concepts for shape in item["komposisi"]["bentuk"])
    premium = next(item for item in concepts if item["arah_id"] == "premium")
    assert premium["tinjauan"] == {"skor": 9, "masalah": [], "diulang": True, "skor_awal": 4}
    assert premium["konstruksi"]["gagasan"] == "perbaikan sederhana" and premium["komposisi"]["teks"][0]["isi"] == "KOPI SENJA"
    # Putaran kedua dipakai bila putaran pertama belum cukup; perbaikan yang skornya turun tidak dipakai.
    traditional = next(item for item in concepts if item["arah_id"] == "tradisional")
    assert traditional["tinjauan"]["skor"] == 9 and traditional["konstruksi"]["gagasan"] == "perbaikan kedua"
    playful = next(item for item in concepts if item["arah_id"] == "playful")
    assert playful["tinjauan"]["skor"] == 4 and not playful["tinjauan"]["diulang"]
    assert playful["konstruksi"]["gagasan"] == "matahari senja"
    refines = [data_of(user)["gaya"] for system, user in calls if "catatan_art_director" in user]
    assert sorted(refines) == ["playful", "playful", "premium", "tradisional", "tradisional"]
    # Setiap konsep dibangun dengan teknik desainer berbeda, unit ketebalan dari font namanya, dan tahu klise bidang usahanya.
    drafts = [data_of(user) for system, user in calls if "KIT KONSTRUKSI" in system and "catatan_art_director" not in user]
    assert len({item["teknik"]["nama"] for item in drafts}) == 4
    assert all("cangkir beruap" in item["klise_bidang"]["hindari"] and item["unit"] >= 5 for item in drafts)
    # Perancang simbol menerima alasan khas gagasan dan brief pembeda; Art Director menilai terhadap kesan yang dihindari.
    assert all(item["konsep"]["alasan_khas"] and item["cerita"] and item["kesan_dihindari"] == ["murahan"] for item in drafts)
    assert all(data_of(user)["kesan_dihindari"] == ["murahan"] for system, user in calls if "Anda Art Director" in system)
    # Seleksi berpasangan: dua gambar per perbandingan, setiap pasangan dinilai pada kedua urutan (sketsa rusak dibuang).
    pairs = [(data_of(user)["gagasan_a"], data_of(user)["gagasan_b"]) for system, user in calls if "membandingkan dua sketsa" in system]
    assert pairs and all(len(images) == 2 for system, images in pictures if "membandingkan dua sketsa" in system)
    assert ("matahari senja", "cincin") in pairs and ("cincin", "matahari senja") in pairs
    assert not any("meninjau logo vektor" in system for system, _ in calls)

    # Revisi font tanpa gambar ulang: simbol yang sama disusun ulang dengan font baru.
    plan = {"penyesuaian": {**premium["penyesuaian"], "font": "outfit"}, "prompt": premium["prompt"], "gambar_ulang": False,
            "umpan_balik": "ganti font"}
    revised = designer.regenerate(state, ctx, premium, plan)
    assert revised["konstruksi"] == premium["konstruksi"] and revised["lockup"]["font"] == "outfit"
    assert revised["komposisi"]["teks"][0]["font"] == "outfit" and revised["versi"] == 2

    # Logo berlubang sejati melewati seluruh alur hilir: varian, pemeriksaan, ekspor, mockup, dan panduan.
    state["konsep"] = [revised if item["id"] == revised["id"] else item for item in concepts]
    state["konsep_terpilih"] = revised["id"]
    state.update(designer.finish(state, ctx, revised))
    assert set(state["varian"]) == {"ikon", "bw_hitam", "bw_putih"} and state["qc"]
    for module in (ExportModule(), MockupModule(), GuidelineModule()):
        assert module.run(state, ctx)
