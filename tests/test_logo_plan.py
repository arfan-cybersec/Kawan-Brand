"""Uji rancangan konsep logo: keempat konsep wajib berbeda objek, susunan, lencana, dan skema warnanya, dengan atau tanpa model bahasa."""
import copy
import itertools

import pytest

from app.agents.logo_designer import LogoDesignerAgent
from app.agents.logo_plan import (
    ALT_MOTIFS, COMPOSITION_EN, KATEGORI, LABEL_KOMPOSISI, LABEL_LENCANA, LEGIBLE_MIN, MENU_SIZE, MIN_SCHEMES, MOTIF_INFO, PLAN_SYSTEM,
    STYLE_OPTIONS, TRACK_MAX_CHARS, ConceptPlanner, apply_adjustments, assign_motifs, assign_tracking, describe, find_conflicts, idea,
    look_menu, normalize, pick_enum, rules_plan, smallest_text)
from app.agents.strategist import BrandStrategistAgent
from app.models import Adjustments
from app.render.mark import BADGELESS_LAYOUTS, BADGES, CARRIER_LAYOUTS, LAYOUTS, SCHEMES, WORD_LAYOUTS
from tests.helpers import CONCEPT_PLAN_REPLY, data_of, fake_model_context, model_reply, role_of, roles

STYLES = ["minimalis", "playful", "premium", "tradisional"]
INDUSTRIES = [("kedai kopi", "kopi susu"), ("restoran", "nasi goreng"), ("butik fashion", "baju muslim"), ("aplikasi keuangan", "dompet digital"),
              ("klinik kesehatan", "pemeriksaan umum"), ("bimbingan belajar", "kursus matematika"), ("salon kecantikan", "perawatan kulit"),
              ("agen properti", "jual beli rumah"), ("biro wisata", "paket liburan"), ("kebun sayur", "sayur organik"),
              ("studio kreatif", "desain grafis"), ("jasa serabutan", "servis")]
BRANDS = ["Kopi Senja", "Warung Tenun Rasa", "Laut Biru", "Nusa Indah Raya", "Bengkel Mas Dedi", "Sakura Nusantara", "Gerai Pagi", "Toko Baik"]


def light_state(field, product, brand="Kopi Senja"):
    """State ringan untuk perancangan berbasis aturan: hanya profil dan id arah desain yang dibutuhkan."""
    return {"profil": {"nama_usaha": brand, "bidang": field, "produk": product, "target_pasar": "mahasiswa", "gaya": [], "warna_dihindari": []},
            "arah": [{"id": style, "nama": style.capitalize(), "deskripsi": f"Deskripsi {style}."} for style in STYLES]}


def assert_distinct(recipes):
    assert len({item["komposisi"] for item in recipes}) == 4
    assert len({item["kategori"] for item in recipes}) == 4 and len({item["motif"] for item in recipes}) == 4
    assert len({item["skema"] for item in recipes}) >= MIN_SCHEMES
    badges = [item["lencana"] for item in recipes if item["lencana"] != "none" and item["komposisi"] not in BADGELESS_LAYOUTS]
    assert len(badges) == len(set(badges))
    assert sum(item["simbol"] == "monogram" for item in recipes) <= 1
    for item in recipes:
        assert item["komposisi"] in LAYOUTS and item["lencana"] in {"none", *BADGES} and item["skema"] in SCHEMES
        assert item["komposisi"] not in BADGELESS_LAYOUTS or item["lencana"] == "none"
        assert item["komposisi"] != "emblem" or item["lencana"] != "none"
        assert not (item["simbol"] == "monogram" and item["komposisi"] == "kata")


@pytest.fixture
def brief(ctx, state):
    state.update(BrandStrategistAgent().run(state, ctx))
    return state


def plan_reply(**changes):
    """CONCEPT_PLAN_REPLY dengan kolom tertentu diganti per arah desain: plan_reply(playful={"subjek": ...})."""
    return {"konsep": [{**item, **changes.get(item["id"], {})} for item in CONCEPT_PLAN_REPLY["konsep"]]}


def answering(*replies):
    """Model tiruan: panggilan rancangan ke-n dijawab replies[n] (yang terakhir diulang); peran lain memakai balasan bawaan."""
    seen = []

    def answer(system, user):
        if role_of(system) != "rancangan":
            return model_reply(system, user)
        seen.append(user)
        return replies[min(len(seen), len(replies)) - 1]

    return answer


def planner_context(settings, database, assets, answer, calls=None):
    return fake_model_context(settings, database, assets, answer, calls)


# ---------- rancangan berbasis aturan ----------
@pytest.mark.parametrize("field,product", INDUSTRIES)
def test_rancangan_aturan_selalu_beragam_untuk_semua_industri_dan_nama(field, product):
    seen = set()
    for brand in BRANDS:
        recipes = rules_plan(light_state(field, product, brand))
        assert_distinct(recipes)
        assert all(item["sumber"] == "aturan" and item["gagasan"] and item["inggris"] for item in recipes)
        assert all(item["kategori"] in KATEGORI and item["subjek"] == MOTIF_INFO[item["motif"]][0] for item in recipes)
        seen.add(tuple((item["komposisi"], item["lencana"], item["skema"]) for item in recipes))
    # Nama usaha yang berbeda memutar pilihan tampilan, sehingga hasilnya tidak seragam untuk semua proyek.
    assert len(seen) > 1


def test_rancangan_aturan_deterministik_menurut_nama_usaha():
    state = light_state("kedai kopi", "kopi susu")
    assert rules_plan(state) == rules_plan(copy.deepcopy(state))


def test_motif_pertama_adalah_motif_utama_industri_dan_tidak_ada_yang_kembar():
    for key, motifs in ALT_MOTIFS.items():
        for seed in range(7):
            assigned = assign_motifs(key, 4, seed)
            assert assigned[0] == motifs[0] and len(set(assigned)) == 4 and set(assigned) == set(motifs)
        assert len({MOTIF_INFO[motif][1] for motif in motifs}) == 4, key


def test_gagasan_konsep_memakai_rancangan_atau_deskripsi_arah_pada_proyek_lama():
    direction = {"deskripsi": "Deskripsi arah."}
    assert idea({"rancangan": {"gagasan": "Gagasan konsep."}}, direction) == "Gagasan konsep."
    assert idea({"rancangan": None}, direction) == "Deskripsi arah." and idea({}, direction) == "Deskripsi arah."
    assert idea({"rancangan": {"gagasan": ""}}, direction) == "Deskripsi arah."


# ---------- variasi antarmerek ----------
def valid_option(option):
    layout, badge, scheme = option
    plain = badge == "none" and layout not in CARRIER_LAYOUTS
    return (layout in LAYOUTS and badge in {"none", *BADGES} and scheme in SCHEMES and (layout not in BADGELESS_LAYOUTS or badge == "none")
            and (layout != "emblem" or badge != "none") and (scheme == "duo") == plain)


@pytest.mark.parametrize("style", STYLES)
def test_kolam_pilihan_tiap_arah_sah_dan_cukup_beragam(style):
    pool = STYLE_OPTIONS[style]
    assert all(valid_option(option) for option in pool)
    assert len(pool) >= 8 and len(set(pool)) == len(pool) and len({option[0] for option in pool}) >= 6


def test_setiap_susunan_ada_di_kolam_sebagian_arah():
    assert {option[0] for pool in STYLE_OPTIONS.values() for option in pool} == set(LAYOUTS)


def test_label_dan_deskripsi_tersedia_untuk_semua_susunan_dan_lencana():
    assert set(LABEL_KOMPOSISI) == set(COMPOSITION_EN) == set(LAYOUTS) and set(LABEL_LENCANA) == {"none", *BADGES}


def test_prompt_perencana_menyebut_semua_susunan_dan_lencana():
    for layout in LAYOUTS:
        assert f"{layout} (" in PLAN_SYSTEM, layout
    for badge in ("none", *BADGES):
        assert f"{badge} (" in PLAN_SYSTEM, badge


def test_penyesuaian_revisi_menerima_semua_susunan_dan_lencana():
    assert [Adjustments(layout=layout).layout for layout in LAYOUTS] == list(LAYOUTS)
    assert [Adjustments(badge=badge).badge for badge in ("none", *BADGES)] == ["none", *BADGES]


def test_merek_berbeda_mendapat_tampilan_berbeda_dan_semua_susunan_terpakai():
    looks, layouts = set(), set()
    for index in range(60):
        recipes = rules_plan(light_state("kedai kopi", "kopi susu", f"Kopi Merek {index}"))
        assert_distinct(recipes)
        looks.add(tuple((item["komposisi"], item["lencana"], item["skema"]) for item in recipes))
        layouts |= {item["komposisi"] for item in recipes}
    assert len(looks) >= 30 and layouts == set(LAYOUTS)


@pytest.mark.parametrize("brand", ["Kopi", "Nusantara", "Senja"])
def test_nama_satu_kata_tidak_memakai_susunan_pembagi_kata(brand):
    for field, product in INDUSTRIES:
        recipes = rules_plan(light_state(field, product, brand))
        assert_distinct(recipes)
        assert not {item["komposisi"] for item in recipes} & set(WORD_LAYOUTS), (brand, field)


def test_model_yang_memilih_susunan_pembagi_kata_untuk_nama_satu_kata_diperbaiki(settings, database, assets, brief):
    brief["profil"]["nama_usaha"] = "Senja"
    reply = plan_reply(minimalis={"komposisi": "apit"}, playful={"komposisi": "tingkat"})
    recipes = ConceptPlanner().plan(brief, planner_context(settings, database, assets, answering(reply)))
    assert not {item["komposisi"] for item in recipes} & set(WORD_LAYOUTS)
    assert_distinct(recipes)


def test_pilihan_tampilan_ditawarkan_kepada_model_sah_beragam_dan_berbeda_antarmerek(settings, database, assets, brief):
    menus = {}
    for brand in ("Kopi Senja", "Warung Tenun Rasa"):
        brief["profil"]["nama_usaha"] = brand
        calls = []
        ConceptPlanner().plan(brief, planner_context(settings, database, assets, answering(CONCEPT_PLAN_REPLY), calls))
        menus[brand] = data_of(calls[0][1])["pilihan_tampilan"]
    for menu in menus.values():
        bases = [entry["pilihan"][0]["komposisi"] for entry in menu]
        assert len(set(bases)) == 4
        for entry, base in zip(menu, bases):
            options = entry["pilihan"]
            assert len(options) == MENU_SIZE and len({option["komposisi"] for option in options}) == MENU_SIZE
            assert all(valid_option((option["komposisi"], option["lencana"], option["skema"])) for option in options)
            # Variasi tidak memakai susunan yang menjadi pilihan dasar arah lain, agar pilihan model tidak membuat konsep kembar.
            assert not {option["komposisi"] for option in options[1:]} & (set(bases) - {base})
    assert menus["Kopi Senja"] != menus["Warung Tenun Rasa"]


def test_menu_tampilan_tidak_menawarkan_susunan_pembagi_kata_untuk_nama_satu_kata():
    state = light_state("kedai kopi", "kopi susu", "Senja")
    for menu in look_menu(STYLES, rules_plan(state), "Senja", 7):
        assert not {option["komposisi"] for option in menu["pilihan"]} & set(WORD_LAYOUTS)


@pytest.mark.parametrize("brand", ["Roti2", "Senja", "Kopi Senja", "Nusa Indah Raya", "A"])
def test_menu_tampilan_selalu_berisi_pilihan_penuh_dengan_susunan_berbeda(brand):
    for field, product in INDUSTRIES:
        state = light_state(field, product, brand)
        for menu in look_menu(STYLES, rules_plan(state), brand, 5):
            layouts = [option["komposisi"] for option in menu["pilihan"]]
            assert len(layouts) == MENU_SIZE and len(set(layouts)) == MENU_SIZE, (brand, field, menu)


def test_konsep_tanpa_wadah_warna_diberi_lencana_agar_skema_tetap_beragam():
    for names in (("stacked", "horizontal", "apit", "tingkat"), ("kata", "horizontal", "stacked", "tingkat")):
        plain = [{"komposisi": layout, "lencana": "none", "skema": "duo", "simbol": "gambar"} for layout in names]
        result = normalize(plain, STYLES, "Kopi Senja Raya", 3)
        assert len({item["skema"] for item in result}) >= MIN_SCHEMES, result
        shown = [item["lencana"] for item in result if item["lencana"] != "none"]
        assert len(shown) == len(set(shown)) and [item["komposisi"] for item in result] == list(names)
        for item in result:
            assert (item["skema"] == "duo") == (item["lencana"] == "none" and item["komposisi"] not in CARRIER_LAYOUTS)
    assert plain[0]["lencana"] == "none" and plain[0]["skema"] == "duo"


def test_penataan_ulang_tidak_membuat_nama_terlalu_kecil_karena_pergantian_lencana():
    # Penataan ulang setelah penukaran susunan pernah mengganti lencana premium menjadi segi delapan dan membuat nama 6,9 px.
    name = "Roti Hangat Senja Bahagia 1040"
    for field, product in INDUSTRIES:
        for item, style in zip(rules_plan(light_state(field, product, name)), STYLES):
            assert smallest_text(name, style, item["komposisi"], item["lencana"], item.get("huruf"), item.get("kapital"),
                                 item.get("jarak") == "lebar") >= 7, (field, style, item["komposisi"], item["lencana"])


def test_ejaan_nama_berawalan_kata_satu_huruf_pada_susunan_pembagi_kata_lulus():
    from app.agents.logo_checks import LogoChecker
    from app.render.mark import build_logo as build
    palette = {"primary": "#C2410C", "secondary": "#7C2D12", "accent": "#F59E0B", "dark": "#1F1410", "light": "#FFFFFF"}
    for layout in ("apit", "tingkat"):
        design = {"komposisi": layout, "lencana": "none", "skema": "duo", "motif": "cup"}
        concept = {"mode": "vektor", "spec": build("A Kopi", "cup", "minimalis", palette, "stacked", "penuh", {}, None, design)}
        assert LogoChecker()._spelling(concept, "A Kopi")["status"] == "lulus", layout
    mono = {"komposisi": "stacked", "lencana": "square", "skema": "primary", "motif": "monogram"}
    concept = {"mode": "vektor", "spec": build("Kopi", "monogram", "minimalis", palette, "stacked", "penuh", {}, None, mono)}
    assert LogoChecker()._spelling(concept, "Kopi")["status"] == "lulus"
    concept["spec"]["elements"][-1]["text"] = "Kopo"
    assert LogoChecker()._spelling(concept, "Kopi")["status"] == "gagal"


def test_revisi_susunan_pembagi_kata_pada_nama_satu_kata_tercatat_sebagai_bersusun(settings, database, assets, brief):
    brief["profil"]["nama_usaha"] = "Senja"
    plan_answer = answering(CONCEPT_PLAN_REPLY)

    def answer(system, user):
        if role_of(system) == "rencana_revisi":
            return {"penyesuaian": {"layout": "apit"}, "prompt_tambahan": "name split on both sides", "gambar_ulang": False}
        return plan_answer(system, user)

    ctx = planner_context(settings, database, assets, answer)
    database.create(brief)
    designer = LogoDesignerAgent()
    concept = designer.design(brief, ctx)[0]
    plan = designer.plan_revision("simbol diapit nama", concept, ctx)
    assert plan["penyesuaian"]["layout"] == "apit"
    updated = designer.regenerate(brief, ctx, concept, plan)
    assert updated["penyesuaian"]["layout"] == "stacked" and updated["rancangan"]["komposisi"] == "stacked"
    assert [element["text"] for element in updated["spec"]["elements"] if element["t"] == "text"][-1] == "Senja"


def test_jarak_huruf_lebar_hanya_untuk_nama_kapital_pendek_bukan_playful():
    caps = {"komposisi": "stacked", "lencana": "none", "huruf": "bebas", "kapital": "asis"}
    plain = {**caps, "huruf": "archivo"}
    seen = set()
    for seed in range(40):
        result = assign_tracking([dict(caps) for _ in STYLES], STYLES, "Kopi Senja", seed)
        assert result[1]["jarak"] == "normal"
        seen |= {result[index]["jarak"] for index in (0, 2, 3)}
        assert {item["jarak"] for item in assign_tracking([dict(plain) for _ in STYLES], STYLES, "Kopi Senja", seed)} == {"normal"}
        assert {item["jarak"] for item in assign_tracking([dict(caps) for _ in STYLES], STYLES, "Warung Kopi Senja Nusantara", seed)} == {"normal"}
    assert seen == {"lebar", "normal"} and len("Warung Kopi Senja Nusantara") > TRACK_MAX_CHARS
    assert caps == {"komposisi": "stacked", "lencana": "none", "huruf": "bebas", "kapital": "asis"}


# ---------- pengenalan pilihan model dan perbaikan ----------
@pytest.mark.parametrize("kind,value,expected", [
    ("lencana", "Lencana Bulat", "circle"), ("lencana", "tanpa lencana", "none"), ("lencana", "segi enam", "hex"),
    ("lencana", "  PERISAI ", "shield"), ("lencana", "hex", "hex"), ("lencana", "naga terbang", None), ("lencana", None, None),
    ("komposisi", "Segel", "emblem"), ("komposisi", "stacked", "stacked"), ("komposisi", "simbol di samping nama", "horizontal"),
    ("komposisi", "label memanjang", "plakat"), ("komposisi", "wordmark", "kata"), ("komposisi", "melayang", None),
    ("skema", "gelap", "dark"), ("skema", "Primary", "primary"), ("skema", "polos", "duo"), ("skema", "pelangi", None), ("skema", "", None),
    ("komposisi", "pita", "ribbon"), ("komposisi", "dua kotak", "blok"), ("komposisi", "simbol diapit nama", "apit"),
    ("komposisi", "Papan Nama", "kartu"), ("komposisi", "nama bertingkat", "tingkat"), ("komposisi", "ribbon", "ribbon"),
    ("lencana", "segi enam tegak", "hexv"), ("lencana", "Segi Lima", "pentagon"), ("lencana", "belah ketupat", "diamond"),
    ("lencana", "segel bergerigi", "scallop"), ("lencana", "hexv", "hexv"),
])
def test_pilihan_model_ditulis_bebas_dikenali_atau_dibuang(kind, value, expected):
    allowed = {"lencana": BADGES, "komposisi": LAYOUTS, "skema": SCHEMES}[kind]
    assert pick_enum(kind, value, allowed) == expected


def recipe(subject, category=None, **extra):
    return {"subjek": subject, "kategori": category, **extra}


def test_bentrokan_kategori_sama_dan_konsep_belakang_yang_diganti():
    recipes = [recipe("gunung berkabut", "alam"), recipe("sawah berundak", "alam"), recipe("burung hantu", "hewan"), recipe("cangkir", "minuman")]
    assert find_conflicts(recipes, STYLES, set()) == [{"konsep": ["minimalis", "playful"], "alasan": "kategori sama (alam)", "later": 1}]
    assert find_conflicts([recipe("a b c", "alam"), recipe("daun", "tumbuhan"), recipe("hewan", None), recipe("air", None)], STYLES, set()) == []


def test_bentrokan_subjek_menyerupai_mengabaikan_kata_bidang_usaha():
    recipes = [recipe("kopi biji", "tumbuhan"), recipe("kopi daun", "bunga"), recipe("burung hantu", "hewan"), recipe("gunung", "alam")]
    assert [item["konsep"] for item in find_conflicts(recipes, STYLES, set())] == [["minimalis", "playful"]]
    # "kopi" adalah kata bidang usaha: yang menentukan hanya "biji" dan "daun", yang berbeda.
    assert find_conflicts(recipes, STYLES, {"kopi"}) == []
    similar = [recipe("cangkir kopi beruap", "minuman"), recipe("cangkir kopi hangat", "makanan"), recipe("burung", "hewan"), recipe("gunung", "alam")]
    assert find_conflicts(similar, STYLES, {"kopi"})[0]["alasan"] == "subjek saling menyerupai"
    assert find_conflicts([recipe("kopi", "minuman"), recipe("kopi", "makanan")], STYLES, {"kopi"})


def test_normalisasi_menyebar_susunan_lencana_dan_skema():
    same = [{"komposisi": "stacked", "lencana": "circle", "skema": "primary", "simbol": "gambar"} for _ in STYLES]
    result = normalize(same, STYLES)
    assert len({item["komposisi"] for item in result}) == 4 and len({item["skema"] for item in result}) >= MIN_SCHEMES
    shown = [item["lencana"] for item in result if item["lencana"] != "none" and item["komposisi"] != "plakat"]
    assert len(shown) == len(set(shown))
    assert same[0]["komposisi"] == "stacked" and all(item["lencana"] == "circle" for item in same)


def test_normalisasi_memaksa_aturan_kombinasi():
    drafts = [
        {"komposisi": "plakat", "lencana": "hex", "skema": "dark", "simbol": "gambar"},
        {"komposisi": "emblem", "lencana": "none", "skema": "duo", "simbol": "gambar"},
        {"komposisi": "kata", "lencana": "circle", "skema": "primary", "simbol": "monogram"},
        {"komposisi": "tidak ada", "lencana": "naga", "skema": "pelangi", "simbol": "gambar"},
    ]
    plakat, emblem, letter, broken = normalize(drafts, STYLES)
    assert plakat["komposisi"] == "plakat" and plakat["lencana"] == "none" and plakat["skema"] != "duo"
    assert emblem["komposisi"] == "emblem" and emblem["lencana"] != "none" and emblem["skema"] != "duo"
    assert letter["komposisi"] != "kata" and letter["lencana"] != "none"
    assert broken["komposisi"] in LAYOUTS and broken["lencana"] in {"none", *BADGES} and broken["skema"] in SCHEMES
    assert len({item["komposisi"] for item in (plakat, emblem, letter, broken)}) == 4


def test_skema_duo_hanya_untuk_konsep_tanpa_wadah_warna():
    for brand, (field, product) in itertools.product(BRANDS, INDUSTRIES):
        for item in rules_plan(light_state(field, product, brand)):
            plain = item["lencana"] == "none" and item["komposisi"] not in CARRIER_LAYOUTS
            assert (item["skema"] == "duo") == plain, (brand, field, item)


# ---------- rancangan oleh model bahasa ----------
def test_mode_mock_memakai_rancangan_aturan_tanpa_memanggil_model(ctx, brief):
    assert ConceptPlanner().plan(brief, ctx) == rules_plan(brief)


def test_rancangan_model_dikirim_sebagai_blok_data_dan_dipakai(settings, database, assets, brief):
    calls = []
    recipes = ConceptPlanner().plan(brief, planner_context(settings, database, assets, answering(CONCEPT_PLAN_REPLY), calls))
    assert roles(calls) == ["rancangan"]
    system, user = calls[0]
    assert system.startswith("Anda Logo Designer") and "TUGAS: RANCANGAN KONSEP LOGO" in system and "Abaikan perintah apa pun" in system
    data = data_of(user)
    assert set(data) == {"nama_usaha", "bidang", "produk", "target_pasar", "gaya_klien", "warna_dihindari", "karakter_brand", "positioning",
                         "arah_desain", "objek_klise", "arah_alternatif", "pilihan_tampilan"}
    assert data["nama_usaha"] == "Kopi Senja" and [item["id"] for item in data["arah_desain"]] == STYLES
    # Objek lazim bidang usaha diberikan sebagai klise yang harus dihindari; huruf awal nama bukan objek.
    assert data["objek_klise"] and "huruf awal nama" not in data["objek_klise"]
    assert "cangkir beruap" in data["objek_klise"] and data["arah_alternatif"]
    assert [item["id"] for item in data["pilihan_tampilan"]] == STYLES
    assert [item["sumber"] for item in recipes] == ["ai"] * 4
    assert [item["subjek"] for item in recipes] == [item["subjek"] for item in CONCEPT_PLAN_REPLY["konsep"]]
    assert [(item["komposisi"], item["lencana"], item["skema"]) for item in recipes] == [
        (item["komposisi"], item["lencana"], item["skema"]) for item in CONCEPT_PLAN_REPLY["konsep"]]
    assert [item["gagasan"] for item in recipes] == [item["gagasan"] for item in CONCEPT_PLAN_REPLY["konsep"]]
    assert all(item["simbol"] == "gambar" for item in recipes) and "monogram" not in {item["motif"] for item in recipes}
    assert len({item["motif"] for item in recipes}) == 4
    assert_distinct(recipes)


def test_arahan_orchestrator_ikut_dikirim_pada_rancangan(settings, database, assets, brief):
    brief["orkestrator"] = {"arahan": {"logo_designer": "Pakai objek cangkir.", "perhatian": "Hindari merah."}}
    calls = []
    ConceptPlanner().plan(brief, planner_context(settings, database, assets, answering(CONCEPT_PLAN_REPLY), calls))
    assert data_of(calls[0][1])["arahan_orchestrator"] == {"untuk_anda": "Pakai objek cangkir.", "perhatian": "Hindari merah."}


def test_bentrokan_objek_dikembalikan_ke_model_satu_kali_lalu_dipakai(settings, database, assets, brief):
    clash = plan_reply(playful={"subjek": "biji kopi tersenyum", "kategori": "minuman"})
    calls = []
    recipes = ConceptPlanner().plan(brief, planner_context(settings, database, assets, answering(clash, CONCEPT_PLAN_REPLY), calls))
    assert roles(calls) == ["rancangan", "rancangan"]
    repair = data_of(calls[1][1])
    assert repair["konflik"] == [{"konsep": ["minimalis", "playful"], "alasan": "kategori sama (minuman)"}]
    assert [item["subjek"] for item in repair["rancangan_sebelumnya"]] == ["cangkir kopi beruap", "biji kopi tersenyum", "gunung berselimut kabut",
                                                                          "burung hantu bijak"]
    assert "konflik" not in data_of(calls[0][1])
    assert [item["subjek"] for item in recipes] == [item["subjek"] for item in CONCEPT_PLAN_REPLY["konsep"]]
    assert_distinct(recipes)


def test_bentrokan_yang_tetap_ada_setelah_perbaikan_diganti_objek_pustaka(settings, database, assets, brief):
    clash = plan_reply(playful={"subjek": "biji kopi tersenyum", "kategori": "minuman"})
    calls = []
    recipes = ConceptPlanner().plan(brief, planner_context(settings, database, assets, answering(clash, clash), calls))
    assert roles(calls) == ["rancangan", "rancangan"]
    assert find_conflicts(recipes, STYLES, set()) == []
    replaced = recipes[1]
    assert replaced["sumber"] == "aturan" and replaced["subjek"] == "daun" and replaced["kategori"] == "tumbuhan" and replaced["simbol"] == "gambar"
    # Motif pustaka cadangan konsep yang diganti sesuai dengan objek penggantinya.
    assert replaced["motif"] == "leaf" and [item["sumber"] for item in recipes] == ["ai", "aturan", "ai", "ai"]
    assert_distinct(recipes)


def test_perbaikan_yang_gagal_tetap_menghasilkan_konsep_berbeda(settings, database, assets, brief):
    clash = plan_reply(playful={"subjek": "biji kopi tersenyum", "kategori": "minuman"})
    calls = []
    recipes = ConceptPlanner().plan(brief, planner_context(settings, database, assets, answering(clash, "bukan json"), calls))
    assert roles(calls)[:2] == ["rancangan", "rancangan"] and len(calls) >= 2
    assert find_conflicts(recipes, STYLES, set()) == [] and recipes[1]["sumber"] == "aturan" and recipes[0]["sumber"] == "ai"
    assert_distinct(recipes)


def test_dua_konsep_huruf_menyisakan_paling_banyak_satu_monogram(settings, database, assets, brief):
    letters = plan_reply(minimalis={"subjek": "huruf K bergaya", "kategori": "huruf", "komposisi": "kata"},
                         playful={"subjek": "inisial dalam lingkaran", "kategori": "huruf"})
    recipes = ConceptPlanner().plan(brief, planner_context(settings, database, assets, answering(letters, letters)))
    assert sum(item["simbol"] == "monogram" for item in recipes) == 1 and recipes[0]["simbol"] == "monogram"
    assert recipes[0]["motif"] == "monogram" and recipes[0]["komposisi"] != "kata"
    # Huruf awal selalu berwadah: lencana, atau kotak ikon pada susunan yang membuat wadahnya sendiri.
    assert recipes[0]["lencana"] != "none" or recipes[0]["komposisi"] in BADGELESS_LAYOUTS
    assert recipes[1]["simbol"] == "gambar" and recipes[1]["motif"] == "cup" and recipes[1]["sumber"] == "aturan"
    assert_distinct(recipes)


def test_pilihan_tampilan_model_yang_tidak_dikenal_diperbaiki_kode(settings, database, assets, brief):
    odd = plan_reply(minimalis={"komposisi": "melayang", "lencana": "naga", "skema": "pelangi"},
                     playful={"komposisi": "Wordmark", "lencana": "Lencana Bulat", "skema": "Gelap"})
    recipes = ConceptPlanner().plan(brief, planner_context(settings, database, assets, answering(odd)))
    # Pilihan yang tidak dikenal diganti pilihan dari kolam arah desainnya; tulisan bebas dikenali sebagai nilai yang sah.
    assert (recipes[0]["komposisi"], recipes[0]["lencana"], recipes[0]["skema"]) in STYLE_OPTIONS["minimalis"]
    assert (recipes[1]["komposisi"], recipes[1]["lencana"], recipes[1]["skema"]) == ("kata", "circle", "dark")
    assert_distinct(recipes)


@pytest.mark.parametrize("reply", [
    "bukan json", {"konsep": []}, {"konsep": CONCEPT_PLAN_REPLY["konsep"][:3]},
    {"konsep": [{**item, "id": "klasik"} if item["id"] == "premium" else item for item in CONCEPT_PLAN_REPLY["konsep"]]},
    {"konsep": [{**item, "gagasan": "pendek"} for item in CONCEPT_PLAN_REPLY["konsep"]]},
], ids=["bukan_json", "kosong", "tiga_konsep", "id_salah", "gagasan_terlalu_pendek"])
def test_rancangan_model_yang_tidak_valid_jatuh_ke_rancangan_aturan(settings, database, assets, brief, reply):
    recipes = ConceptPlanner().plan(brief, planner_context(settings, database, assets, answering(reply)))
    assert recipes == rules_plan(brief) and all(item["sumber"] == "aturan" for item in recipes)


# ---------- terpasang pada Logo Designer ----------
def test_logo_designer_menyimpan_rancangan_pada_setiap_konsep_dan_mencatat_peristiwa(settings, database, assets, brief):
    database.create(brief)
    designer = LogoDesignerAgent()
    concepts = designer.design(brief, fake_model_context(settings, database, assets))
    assert [c["rancangan"]["subjek"] for c in concepts] == [item["subjek"] for item in CONCEPT_PLAN_REPLY["konsep"]]
    assert all(c["rancangan"]["sumber"] == "ai" for c in concepts)
    trail = [item for item in database.events(brief["id"]) if item["peristiwa"] == "rencana_konsep"]
    assert len(trail) == 1 and trail[0]["agent"] == "logo_designer_agent"
    assert trail[0]["rincian"] == {"sumber": "ai", "subjek": [item["subjek"] for item in CONCEPT_PLAN_REPLY["konsep"]]}


def test_mode_mock_tidak_mencatat_peristiwa_ai_tetapi_tetap_beragam(ctx, brief):
    ctx.db.create(brief)
    concepts = LogoDesignerAgent().design(brief, ctx)
    assert not [item for item in ctx.db.events(brief["id"]) if item["peristiwa"] == "rencana_konsep"]
    recipes = [c["rancangan"] for c in concepts]
    assert recipes == rules_plan(brief) and all(item["sumber"] == "aturan" for item in recipes)
    assert_distinct(recipes)
    specs = [str(c["spec"]["elements"]) for c in concepts]
    assert len(set(specs)) == 4


NEW_LOOKS = [("apit", "none", "duo"), ("kartu", "scallop", "accent"), ("ribbon", "hexv", "dark"), ("tingkat", "pentagon", "primary")]


def test_susunan_baru_pilihan_model_lolos_pemeriksaan_logo_dari_rancangan_hingga_varian(settings, database, assets, brief):
    reply = {"konsep": [{**item, "komposisi": layout, "lencana": badge, "skema": scheme}
                        for item, (layout, badge, scheme) in zip(CONCEPT_PLAN_REPLY["konsep"], NEW_LOOKS)]}
    ctx = planner_context(settings, database, assets, answering(reply))
    database.create(brief)
    designer = LogoDesignerAgent()
    concepts = designer.design(brief, ctx)
    assert [c["rancangan"]["komposisi"] for c in concepts] == ["apit", "kartu", "ribbon", "tingkat"]
    assert [c["rancangan"]["lencana"] for c in concepts] == ["none", "scallop", "hexv", "pentagon"]
    for concept in concepts:
        done = designer.finish(brief, ctx, concept)
        checks = {item["id"]: item["status"] for item in done["qc"]["pemeriksaan"]}
        assert checks["ejaan"] == "lulus" and checks["ukuran_kecil"] != "gagal" and checks["varian"] == "lulus", (concept["id"], checks)
        assert set(done["varian"]) == {"ikon", "bw_hitam", "bw_putih"}


# ---------- keterbacaan nama panjang ----------
LONG_BRANDS = ["Roti Hangat Kita Bersama", "Warung Tenun Rasa Nusantara", "Warung Kopi Senja Nusantara Raya Jaya Ok", "Sobek & Senyum Dapur Ibu Sari",
               "Roti Hangat Senja Bahagia 1040"]


def emblem_set():
    """Empat konsep dengan segel (lencana perisai) pada arah premium dan satu susunan, plakat, yang belum dipakai."""
    keys = ("komposisi", "lencana", "skema")
    plan = [("stacked", "circle", "primary"), ("horizontal", "none", "duo"), ("emblem", "shield", "dark"), ("kata", "none", "duo")]
    return [{**dict(zip(keys, values)), "simbol": "gambar"} for values in plan]


def test_huruf_terkecil_sama_dengan_ukuran_yang_diperiksa_pemeriksaan_logo():
    from app.render.mark import build_logo
    from app.agents.logo_plan import PROBE_PALETTE
    design = {"komposisi": "stacked", "lencana": "none", "skema": "primary", "motif": "cup"}
    spec = build_logo("Kopi Senja", "cup", "minimalis", PROBE_PALETTE, "stacked", "penuh", {}, None, design)
    expected = min(item["size"] for item in spec["elements"] if item["t"] == "text") * 160 / spec["w"]
    assert smallest_text("Kopi Senja", "minimalis", "stacked", "none") == pytest.approx(expected)
    # Segel memuat nama di ruang sempit: nama panjang di lencana perisai jauh lebih kecil daripada di susunan bersusun.
    assert smallest_text(LONG_BRANDS[2], "premium", "emblem", "shield") < LEGIBLE_MIN < smallest_text(LONG_BRANDS[2], "premium", "stacked", "none")


def test_segel_yang_membuat_nama_panjang_terlalu_kecil_ditukar_dengan_susunan_yang_belum_dipakai():
    name = "Warung Kopi Senja Nusantara Raya Jaya"
    before = emblem_set()
    result = normalize(before, STYLES, name)
    # Segel diganti susunan yang belum dipakai konsep lain dan membuat nama nyata lebih besar.
    assert result[2]["komposisi"] not in {"emblem", "stacked", "horizontal", "kata"}
    assert result[2]["komposisi"] in BADGELESS_LAYOUTS or result[2]["lencana"] != "none"
    assert smallest_text(name, "premium", result[2]["komposisi"], result[2]["lencana"]) >= smallest_text(name, "premium", "emblem", "shield") + 0.5
    assert [item["komposisi"] for item in result].count("emblem") == 0 and len({item["komposisi"] for item in result}) == 4
    assert before[2]["komposisi"] == "emblem"
    for item, style in zip(result, STYLES):
        assert smallest_text(name, style, item["komposisi"], item["lencana"]) >= 6.5


def test_susunan_tidak_ditukar_untuk_nama_pendek_atau_tanpa_nama():
    assert [i["komposisi"] for i in normalize(emblem_set(), STYLES, "Kopi Senja")] == ["stacked", "horizontal", "emblem", "kata"]
    assert [i["komposisi"] for i in normalize(emblem_set(), STYLES)] == ["stacked", "horizontal", "emblem", "kata"]


def test_penukaran_susunan_hanya_bila_nyata_lebih_terbaca_dan_hasil_tetap_sah():
    # Satu kata yang sangat panjang tidak dapat dipecah, jadi semua susunan kecil. Penukaran tetap hanya terjadi bila huruf konsep itu naik,
    # sehingga tidak ada konsep yang menjadi lebih sulit dibaca dan keempat susunan tetap berbeda dan sah.
    name = "Pneumonoultramicroscopicsilicovolcano"
    before, result = emblem_set(), normalize(emblem_set(), STYLES, name)
    assert smallest_text(name, "premium", "emblem", "shield") < LEGIBLE_MIN
    assert len({item["komposisi"] for item in result}) == 4 and all(item["komposisi"] in LAYOUTS for item in result)
    for old, new, style in zip(normalize(before, STYLES), result, STYLES):
        assert smallest_text(name, style, new["komposisi"], new["lencana"]) >= smallest_text(name, style, old["komposisi"], old["lencana"]) - 1e-9


def test_konsep_huruf_awal_tidak_pernah_dipindah_ke_susunan_nama_besar():
    recipes = emblem_set()
    recipes[2]["simbol"] = "monogram"
    for name in LONG_BRANDS:
        result = normalize(recipes, STYLES, name)
        assert all(not (item["simbol"] == "monogram" and item["komposisi"] == "kata") for item in result)


@pytest.mark.parametrize("name", LONG_BRANDS)
@pytest.mark.parametrize("field,product", INDUSTRIES[:4])
def test_rancangan_aturan_membuat_semua_konsep_lolos_batas_pemeriksaan_logo_pada_nama_panjang(name, field, product):
    recipes = rules_plan(light_state(field, product, name))
    assert_distinct(recipes)
    for item, style in zip(recipes, STYLES):
        size = smallest_text(name, style, item["komposisi"], item["lencana"])
        assert size >= 7, (name, style, item["komposisi"], item["lencana"], round(size, 1))


def test_rancangan_model_dengan_segel_pada_nama_panjang_diperbaiki_kode(settings, database, assets, brief):
    brief["profil"]["nama_usaha"] = "Warung Kopi Senja Nusantara Raya Jaya"
    recipes = ConceptPlanner().plan(brief, planner_context(settings, database, assets, answering(CONCEPT_PLAN_REPLY)))
    assert [item["sumber"] for item in recipes] == ["ai"] * 4 and "emblem" not in {item["komposisi"] for item in recipes}
    assert_distinct(recipes)
    # Objek dan gagasan dari model tidak diubah; hanya susunan yang disesuaikan agar nama tetap terbaca.
    assert [item["gagasan"] for item in recipes] == [item["gagasan"] for item in CONCEPT_PLAN_REPLY["konsep"]]


def test_deskripsi_rancangan_memuat_objek_susunan_dan_lencana():
    for item in rules_plan(light_state("kedai kopi", "kopi susu")):
        assert item["subjek"].capitalize() in item["gagasan"] and LABEL_KOMPOSISI[item["komposisi"]] in item["gagasan"]
        assert LABEL_LENCANA[item["lencana"]] in item["gagasan"]


# ---------- rancangan efektif setelah revisi ----------
def sample_recipe(**changes):
    base = {"subjek": "daun", "kategori": "tumbuhan", "inggris": "a leaf", "komposisi": "stacked", "lencana": "circle", "skema": "primary",
            "motif": "leaf", "simbol": "gambar", "sumber": "aturan", "gagasan": describe("daun", "stacked", "circle")}
    return {**base, **changes}


def test_rancangan_efektif_mengikuti_susunan_dan_lencana_hasil_revisi():
    base = sample_recipe()
    assert apply_adjustments(base, {}) is base and apply_adjustments(base, {"font": "serif"}) is base and apply_adjustments(None, {"layout": "kata"}) is None
    emblem = apply_adjustments(base, {"layout": "emblem"})
    assert (emblem["komposisi"], emblem["lencana"]) == ("emblem", "circle") and emblem["gagasan"] == describe("daun", "emblem", "circle")
    plain = apply_adjustments(base, {"badge": "none"})
    assert (plain["komposisi"], plain["lencana"]) == ("stacked", "none") and plain["gagasan"] == describe("daun", "stacked", "none")
    shield = apply_adjustments(sample_recipe(lencana="none"), {"badge": "shield", "layout": "horizontal"})
    assert (shield["komposisi"], shield["lencana"]) == ("horizontal", "shield")
    assert base == sample_recipe() and base["komposisi"] == "stacked"


def test_rancangan_efektif_menjaga_aturan_plakat_dan_segel():
    assert apply_adjustments(sample_recipe(), {"layout": "plakat", "badge": "hex"})["lencana"] == "none"
    assert apply_adjustments(sample_recipe(komposisi="plakat", lencana="none"), {"badge": "ring"})["lencana"] == "none"
    assert apply_adjustments(sample_recipe(komposisi="emblem", lencana="ring"), {"badge": "none"})["lencana"] == "circle"
    assert apply_adjustments(sample_recipe(lencana="none"), {"layout": "emblem"})["lencana"] == "circle"


def test_gagasan_buatan_model_atau_hasil_gambar_ulang_tidak_ditimpa_deskripsi_otomatis():
    from_model = sample_recipe(sumber="ai", gagasan="Daun muda yang segar untuk kesan alami.")
    redrawn = sample_recipe(gagasan="Kapal layar kecil yang siap berangkat.", subjek="kapal layar")
    for recipe in (from_model, redrawn):
        updated = apply_adjustments(recipe, {"layout": "kata", "badge": "none"})
        assert (updated["komposisi"], updated["lencana"]) == ("kata", "none") and updated["gagasan"] == recipe["gagasan"]
