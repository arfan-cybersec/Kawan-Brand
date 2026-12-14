"""Verifikasi Brand, bagian nama: domain lewat RDAP tiruan, daya pembeda, merek terkenal, kata yang diatur, dan kanal manual."""
from urllib.parse import urlsplit

import httpx
import pytest

from app.modules.guideline import PDKI_URL
from app.verifikasi import nama
from app.verifikasi.nama import RdapClient
from app.verifikasi.periksa import check
from tests.helpers import fake_rdap

VERISIGN, PANDI = "rdap.verisign.com", "rdap.pandi.id"


def lookup(settings, domains, transport):
    return RdapClient(settings, transport).lookup_many(domains)


def domain_check(settings, name, **kwargs):
    return nama.check_domains(RdapClient(settings, fake_rdap(**kwargs)), name)


def channel_of(state, channel_id, name="Kopi Senja"):
    return next(item for item in nama.manual_channels(name, state["profil"]) if item["id"] == channel_id)


# ---------- nama dan kandidat domain ----------
def test_slug_dan_kata_hanya_huruf_dan_angka_ascii():
    assert nama.slug("Kopi Sënja & Co!") == "kopisenjaco"
    assert nama.words("Kopi-Senja 2") == ["kopi", "senja", "2"]


def test_kandidat_domain_nama_dua_kata():
    rows = nama.domain_candidates("Kopi Senja")
    assert [row["domain"] for row in rows] == [
        "kopisenja.com", "kopisenja.id", "kopisenja.co.id", "kopisenja.my.id", "kopisenja.net", "kopi-senja.com", "kopi-senja.id"]
    assert [row["domain"] for row in rows if row["utama"]] == ["kopisenja.com", "kopisenja.id"]
    assert {row["varian"] for row in rows} == {"tanpa spasi", "dengan tanda hubung"}


def test_kandidat_domain_nama_satu_kata_tanpa_varian_tanda_hubung():
    assert [row["domain"] for row in nama.domain_candidates("Senja")] == [
        "senja.com", "senja.id", "senja.co.id", "senja.my.id", "senja.net"]


def test_nama_yang_tidak_dapat_menjadi_domain_menghasilkan_daftar_kosong():
    for name in ("A", "!!", "", "a" * 64):
        assert nama.domain_candidates(name) == []


@pytest.mark.parametrize("name", [
    "Kopi  Senja--", "--Kopi", "Ünïcödé Café", "a-b-c d", "Kopi_Senja", "1 2", "Kopi/Senja ../../etc",
    "Toko Roti Bakar Manis Sekali Dan Enak Sentosa Abadi Jaya Makmur Sejahtera Bersama"])
def test_kandidat_domain_selalu_valid_dan_hanya_ke_registri_resmi(name):
    for row in nama.domain_candidates(name):
        assert nama.DOMAIN.fullmatch(row["domain"]), row
        assert RdapClient.url(row["domain"]).startswith((f"https://{VERISIGN}/", f"https://{PANDI}/"))


# ---------- klien RDAP ----------
@pytest.mark.parametrize("domain, url", [
    ("kopisenja.com", "https://rdap.verisign.com/com/v1/domain/kopisenja.com"),
    ("kopisenja.net", "https://rdap.verisign.com/net/v1/domain/kopisenja.net"),
    ("kopisenja.id", "https://rdap.pandi.id/rdap/domain/kopisenja.id"),
    ("kopisenja.co.id", "https://rdap.pandi.id/rdap/domain/kopisenja.co.id"),
    ("kopisenja.my.id", "https://rdap.pandi.id/rdap/domain/kopisenja.my.id"),
])
def test_alamat_rdap(domain, url):
    assert RdapClient.url(domain) == url


@pytest.mark.parametrize("domain", [
    "kopi senja.com", "kopisenja.org", "kopisenja.com/../x", "-kopi.com", "kopi-.com", "", "kopisenja.com?x=1", "KOPISENJA.com", "http://x.com"])
def test_domain_tidak_valid_ditolak_sebelum_dikirim(domain):
    with pytest.raises(ValueError):
        RdapClient.url(domain)


def test_rdap_membedakan_terdaftar_bebas_dan_tidak_terjawab(settings):
    seen = []
    domains = ["kopisenja.com", "kopisenja.id", "kopisenja.net", "kopisenja.co.id", "kopisenja.my.id"]
    rows = lookup(settings, domains, fake_rdap(registered={"kopisenja.com"}, limited={"kopisenja.my.id"}, seen=seen))
    assert [row["status"] for row in rows] == ["terdaftar", "bebas", "bebas", "bebas", "tidak_diketahui"]
    assert rows[0]["sejak"] == "2021-03-04" and rows[4]["catatan"] == "Layanan RDAP menjawab HTTP 429."
    assert set(seen) == {(VERISIGN, "kopisenja.com"), (PANDI, "kopisenja.id"), (VERISIGN, "kopisenja.net"),
                         (PANDI, "kopisenja.co.id"), (PANDI, "kopisenja.my.id")}


def test_rdap_tanpa_domain_tidak_membuat_permintaan(settings):
    def never(request):
        raise AssertionError("tidak boleh ada permintaan")

    assert lookup(settings, [], httpx.MockTransport(never)) == []


def test_rdap_galat_tidak_dianggap_bebas_dan_pengalihan_tidak_diikuti(settings):
    outcomes = {
        "a1.com": httpx.ConnectTimeout("lambat"), "a1.id": httpx.ConnectError("putus"), "a1.net": httpx.Response(200, content=b"<html>bukan json"),
        "a1.my.id": httpx.Response(500), "a1.co.id": httpx.Response(302, headers={"location": "https://penyerang.example/x"}),
    }
    hosts = []

    def respond(request):
        hosts.append(request.url.host)
        outcome = outcomes[request.url.path.rsplit("/", 1)[-1]]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    rows = dict(zip(outcomes, lookup(settings, list(outcomes), httpx.MockTransport(respond))))
    assert rows["a1.com"]["status"] == "tidak_diketahui" and "tepat waktu" in rows["a1.com"]["catatan"]
    assert rows["a1.id"]["status"] == "tidak_diketahui" and "ConnectError" in rows["a1.id"]["catatan"]
    assert rows["a1.net"]["status"] == "terdaftar" and rows["a1.net"]["sejak"] is None
    assert rows["a1.my.id"]["status"] == "tidak_diketahui" and "HTTP 500" in rows["a1.my.id"]["catatan"]
    assert rows["a1.co.id"]["status"] == "tidak_diketahui" and "HTTP 302" in rows["a1.co.id"]["catatan"]
    assert set(hosts) <= {VERISIGN, PANDI}


# ---------- penilaian domain ----------
def test_vonis_domain(settings):
    rows, item = domain_check(settings, "Kopi Senja")
    assert item["status"] == "lulus" and len(rows) == 7 and "Daftarkan domain" in item["saran"]

    _, item = domain_check(settings, "Kopi Senja", registered={"kopisenja.com"})
    assert item["status"] == "peringatan" and "kopisenja.com (sejak 2021-03-04)" in item["detail"]

    _, item = domain_check(settings, "Kopi Senja", registered={"kopisenja.com", "kopisenja.id"})
    assert item["status"] == "gagal" and "Daftarkan domain" in item["saran"]

    everything = {row["domain"] for row in nama.domain_candidates("Kopi Senja")}
    _, item = domain_check(settings, "Kopi Senja", registered=everything)
    assert item["status"] == "gagal" and "periksa pemiliknya" in item["saran"]

    _, item = domain_check(settings, "Kopi Senja", limited={"kopisenja.com"})
    assert item["status"] == "manual" and "RDAP" in item["saran"]

    rows, item = domain_check(settings, "!!")
    assert rows == [] and item["status"] == "manual"


# ---------- daya pembeda, merek terkenal, kata yang diatur ----------
def test_daya_pembeda_nama(state):
    profile = state["profil"]
    assert nama.check_generic("Kopi Susu", profile)["status"] == "gagal"
    assert nama.check_generic("Kopi Senja", profile)["status"] == "lulus"
    assert nama.check_generic("Maju Jaya", profile)["status"] == "peringatan"
    assert nama.check_generic("Kedai Maju", profile)["status"] == "peringatan"
    assert nama.check_generic("!!", profile)["status"] == "manual"
    assert "senja" in nama.check_generic("Kopi Senja", profile)["detail"]


def test_merek_terkenal_sama_memuat_dan_mirip():
    same, contains = nama.check_known_brands("Nike"), nama.check_known_brands("Starbucks Senja")
    assert same["status"] == "gagal" and same["cocok"][0] == {"merek": "Nike", "jenis": "sama", "skor": 1.0}
    assert contains["status"] == "gagal" and contains["cocok"][0]["jenis"] == "memuat"
    similar = nama.check_known_brands("Starbuks")
    assert similar["status"] == "peringatan" and similar["cocok"][0]["merek"] == "Starbucks" and similar["cocok"][0]["jenis"] == "mirip"
    assert "bukan pencarian merek terdaftar" in nama.check_known_brands("Kopi Senja")["detail"]
    assert nama.check_known_brands("Kopi Senja")["status"] == "lulus" and nama.known_matches("Kopi Senja") == []


def test_kata_yang_diatur_atau_menyiratkan_izin():
    bank = nama.check_regulated("Bank Senja")
    assert bank["status"] == "peringatan" and "bank" in bank["detail"] and "OJK" in bank["detail"]
    assert nama.check_regulated("PT Kopi Halal")["status"] == "peringatan"
    assert nama.check_regulated("Kopi Senja")["status"] == "lulus"


# ---------- kanal manual ----------
def test_kanal_manual_hanya_menyiapkan_tautan_aman(state):
    channels = nama.manual_channels('Kopi "Senja" <b>', state["profil"])
    assert tuple(item["id"] for item in channels) == nama.KANAL
    urls = [link["url"] for item in channels for link in item["tautan"]]
    assert all(url.startswith("https://") for url in urls)
    assert {urlsplit(url).hostname for url in urls} == {
        "www.google.com", "search.brave.com", "www.instagram.com", "www.tiktok.com", "branddb.wipo.int", "pdki-indonesia.dgip.go.id"}
    assert not any(character in url for url in urls for character in ' "<>')
    assert "%22Kopi%20%22Senja%22" in urls[0] and "https://www.instagram.com/kopisenjab/" in urls


def test_kanal_manual_nama_biasa(state):
    urls = {item["id"]: [link["url"] for link in item["tautan"]] for item in nama.manual_channels("Kopi Senja", state["profil"])}
    assert urls["mesin_pencari"][0] == "https://www.google.com/search?q=%22Kopi%20Senja%22"
    assert urls["instagram"] == ["https://www.instagram.com/kopisenja/"] and urls["tiktok"] == ["https://www.tiktok.com/@kopisenja"]
    assert urls["pdki"] == [PDKI_URL]


@pytest.mark.parametrize("channel_id, result, status", [
    ("instagram", "belum", "manual"), ("instagram", "aman", "lulus"), ("instagram", "terpakai", "peringatan"),
    ("tiktok", "terpakai", "peringatan"), ("pdki", "terpakai", "gagal"), ("mesin_pencari", "mirip", "peringatan"),
    ("wipo", "aman", "lulus"), ("wipo", "terpakai", "gagal")])
def test_hasil_cek_manual_dinilai_menurut_kanal(state, channel_id, result, status):
    item = nama.check_manual(channel_of(state, channel_id), {"hasil": result, "catatan": "dicek Rabu"})
    assert item["id"] == f"manual_{channel_id}" and item["status"] == status
    if result != "belum":
        assert "dicek Rabu" in item["detail"]
    assert ("saran" in item) == (result in {"terpakai", "mirip"})


def test_cek_manual_yang_belum_dicatat_berstatus_manual(state):
    item = nama.check_manual(channel_of(state, "pdki"), None)
    assert item["status"] == "manual" and "Belum diperiksa" in item["detail"]


def test_seluruh_pemeriksaan_nama_berurutan(settings, state):
    rows, items = nama.name_checks(RdapClient(settings, fake_rdap(registered={"kopisenja.net"})), state, {"instagram": {"hasil": "aman", "catatan": ""}})
    assert [item["id"] for item in items] == ["domain", "generik", "merek_terkenal", "kata_diatur", "manual_mesin_pencari", "manual_instagram",
                                              "manual_tiktok", "manual_wipo", "manual_pdki"]
    assert len(rows) == 7 and {row["domain"]: row["status"] for row in rows}["kopisenja.net"] == "terdaftar"
    assert {item["id"]: item["status"] for item in items}["manual_instagram"] == "lulus"


@pytest.mark.parametrize("statuses, expected, phrase", [
    ({"domain": "gagal", "manual_pdki": "lulus"}, "aman", "dapat langsung didaftarkan"),
    ({"domain": "lulus", "manual_pdki": "manual"}, "belum_pasti", "cek PDKI"),
    ({"merek_terkenal": "gagal", "manual_pdki": "lulus"}, "harus_ganti", "sudah dipakai pihak lain"),
    ({"generik": "gagal", "manual_pdki": "lulus"}, "harus_ganti", "tidak dapat didaftarkan"),
    ({"manual_instagram": "peringatan", "manual_pdki": "lulus"}, "aman", "Perhatikan catatan"),
])
def test_keputusan_nama_untuk_klien(statuses, expected, phrase):
    checks = [check(key, f"Cek manual: {key}" if key.startswith("manual_") else key, status, "detail") for key, status in statuses.items()]
    decision = nama.decision("Kopi Senja", checks)
    assert decision["status"] == expected and phrase in decision["pesan"]
