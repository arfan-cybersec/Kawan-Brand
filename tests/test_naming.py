"""Usulan nama berbasis aturan: deterministik, lolos aturan nama usaha, beragam, dan tidak mengulang."""
import re

import pytest

from app.agents.naming import FLAVOR, MAX_LENGTH, MAX_ROUNDS, SUGGEST_COUNT, suggest_names
from app.models import valid_name

PROFILES = {
    "kopi": {"bidang": "kedai kopi", "produk": "kopi susu dan roti bakar", "target_pasar": "mahasiswa dan pekerja muda", "gaya": ["minimalis", "hangat"]},
    "kuliner": {"bidang": "kuliner tradisional", "produk": "nasi tumpeng dan lauk pauk", "target_pasar": "keluarga dan panitia acara kantor", "gaya": ["tradisional"]},
    "fashion": {"bidang": "fashion muslim", "produk": "hijab dan gamis", "target_pasar": "ibu rumah tangga", "gaya": ["premium", "elegan"]},
    "teknologi": {"bidang": "aplikasi keuangan", "produk": "pencatatan keuangan UMKM", "target_pasar": "pelaku UMKM", "gaya": ["modern"]},
    "umum": {"bidang": "jasa serabutan", "produk": "hal acak", "target_pasar": "siapa saja", "gaya": []},
    "tanaman": {"bidang": "toko tanaman hias", "produk": "tanaman hias dan pot", "target_pasar": "anak muda", "gaya": ["playful"]},
}


@pytest.mark.parametrize("profile", PROFILES.values(), ids=list(PROFILES))
def test_lima_nama_unik_valid_dan_tidak_terlalu_panjang(profile):
    names = suggest_names(profile)
    assert len(names) == SUGGEST_COUNT == 5 and len({name.casefold() for name in names}) == 5
    assert all(valid_name(name) == name and len(name) <= MAX_LENGTH for name in names)


@pytest.mark.parametrize("profile", PROFILES.values(), ids=list(PROFILES))
def test_hasil_deterministik_untuk_profil_yang_sama(profile):
    assert suggest_names(profile) == suggest_names(dict(profile)) and suggest_names(profile, round_no=2) == suggest_names(profile, round_no=2)


@pytest.mark.parametrize("profile", PROFILES.values(), ids=list(PROFILES))
def test_putaran_berikutnya_memberi_nama_baru_tanpa_mengulang(profile):
    seen: list[str] = []
    for round_no in range(MAX_ROUNDS + 3):
        names = suggest_names(profile, seen, round_no=round_no)
        assert len(names) == SUGGEST_COUNT and not {name.casefold() for name in names} & {name.casefold() for name in seen}
        seen += names
    assert len({name.casefold() for name in seen}) == len(seen)


def test_nama_yang_dihindari_tidak_pernah_muncul_dan_huruf_besar_kecil_diabaikan():
    profile = PROFILES["kopi"]
    first = suggest_names(profile)
    again = suggest_names(profile, [name.upper() for name in first])
    assert not {name.casefold() for name in again} & {name.casefold() for name in first}


def test_satu_kata_tidak_dipakai_lebih_dari_dua_kali_dalam_satu_putaran():
    for profile in PROFILES.values():
        words = [word.casefold() for name in suggest_names(profile) for word in name.split()]
        assert max(words.count(word) for word in set(words)) <= 2


def test_profil_berbeda_menghasilkan_usulan_berbeda():
    results = {key: tuple(suggest_names(profile)) for key, profile in PROFILES.items()}
    assert len(set(results.values())) == len(PROFILES)


def test_gaya_klien_memengaruhi_pilihan_kata():
    flavored = {word for style in ("tradisional", "premium", "playful", "minimalis") for word in FLAVOR[style]}
    for key, style in (("kuliner", "tradisional"), ("fashion", "premium"), ("tanaman", "playful")):
        names = [name for round_no in range(MAX_ROUNDS) for name in suggest_names(PROFILES[key], round_no=round_no)]
        assert {word for name in names for word in name.split()} & set(FLAVOR[style])
    assert flavored


def test_kata_benda_dari_produk_dipakai_tetapi_bukan_kata_umum_atau_penanda_bidang():
    names = [name for round_no in range(6) for name in suggest_names(PROFILES["kuliner"], round_no=round_no)]
    assert any("Tumpeng" in name for name in names)
    allowed = " ".join(names).casefold()
    assert not re.search(r"\b(pauk|nasi|makanan)\b", allowed)
    kopi = " ".join(name for round_no in range(6) for name in suggest_names(PROFILES["kopi"], round_no=round_no)).casefold()
    assert "bakar" not in kopi and "susu" not in kopi


def test_profil_tidak_lengkap_tetap_menghasilkan_usulan():
    assert len(suggest_names({})) == SUGGEST_COUNT
    assert len(suggest_names({"bidang": None, "produk": None, "gaya": None})) == SUGGEST_COUNT
    assert suggest_names(PROFILES["kopi"], count=3) == suggest_names(PROFILES["kopi"])[:3]
