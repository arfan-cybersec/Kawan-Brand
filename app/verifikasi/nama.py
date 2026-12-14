"""Pemeriksaan nama brand: domain lewat RDAP resmi, kata umum, kemiripan merek terkenal, kata yang diatur, dan kanal manual.

Modul ini memakai RDAP dan catatan konsultan. Mode agen menambahkan penelusuran API publik lewat kanal_publik.
"""
import logging
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from urllib.parse import quote

import httpx

from app.agents.knowledge import detect_industry
from app.agents.naming import CATEGORY_WORDS, GENERIC, RESERVED
from app.core.config import Settings
from app.modules.guideline import PDKI_URL
from app.verifikasi.data import KATA_DIATUR, KATA_LEMAH, KATA_UMUM_DASAR, MEREK_TERKENAL
from app.verifikasi.periksa import check

logger = logging.getLogger("studio")

UU_MEREK = "UU No. 20 Tahun 2016 tentang Merek dan Indikasi Geografis"
TLD_UTAMA = ("com", "id")
TLD_LAIN = ("co.id", "my.id", "net")
RDAP_VERISIGN = {"com": "https://rdap.verisign.com/com/v1/domain/", "net": "https://rdap.verisign.com/net/v1/domain/"}
RDAP_PANDI = "https://rdap.pandi.id/rdap/domain/"
DOMAIN = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.(?:com|net|id|co\.id|my\.id)$")
RDAP_TIMEOUT = 8.0
MIRIP_MINIMAL = 0.86

KANAL = ("mesin_pencari", "instagram", "tiktok", "wipo", "pdki")
HASIL_MANUAL = ("belum", "aman", "terpakai", "mirip")
STATUS_MANUAL = {"belum": "manual", "aman": "lulus", "terpakai": "gagal", "mirip": "peringatan"}
LABEL_MANUAL = {"belum": "belum diperiksa", "aman": "tidak ditemukan yang sama atau mirip", "terpakai": "sudah dipakai pihak lain",
                "mirip": "ada yang mirip"}


def ascii_text(value: str) -> str:
    return unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")


def slug(value: str) -> str:
    """Huruf dan angka ASCII huruf kecil saja: dasar label domain, nama akun, dan perbandingan kemiripan."""
    return re.sub(r"[^a-z0-9]", "", ascii_text(value).lower())


def words(value: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", ascii_text(value).lower())


def similarity(left: str, right: str) -> float:
    return SequenceMatcher(None, left, right).ratio() if min(len(left), len(right)) >= 5 else 0.0


# ---------- domain ----------
def domain_candidates(name: str) -> list[dict]:
    """Domain yang diperiksa: nama tanpa spasi pada lima akhiran (com dan id dinilai utama) serta varian bertanda hubung."""
    label = slug(name)
    if len(label) < 2:
        return []
    items = [{"domain": f"{label}.{tld}", "varian": "tanpa spasi", "utama": tld in TLD_UTAMA} for tld in (*TLD_UTAMA, *TLD_LAIN)]
    parts = words(name)
    hyphen = "-".join(parts)
    if len(parts) > 1 and hyphen != label and len(hyphen) <= 63:
        items += [{"domain": f"{hyphen}.{tld}", "varian": "dengan tanda hubung", "utama": False} for tld in TLD_UTAMA]
    return [item for item in items if len(item["domain"].partition(".")[0]) <= 63]


class RdapClient:
    """Klien RDAP untuk registri resmi. Alamat dibentuk dari awalan tetap dan nama domain yang divalidasi ketat."""

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
        self.settings = settings
        self.transport = transport

    @staticmethod
    def url(domain: str) -> str:
        if not DOMAIN.fullmatch(domain):
            raise ValueError("Nama domain tidak valid.")
        return RDAP_VERISIGN.get(domain.partition(".")[2], RDAP_PANDI) + domain

    def lookup_many(self, domains: list[str]) -> list[dict]:
        """Status tiap domain: terdaftar (RDAP menjawab 200), bebas (404), atau tidak_diketahui (galat, batas laju, atau waktu habis)."""
        if not domains:
            return []
        timeout = min(self.settings.request_timeout, RDAP_TIMEOUT)
        headers = {"Accept": "application/rdap+json, application/json", "User-Agent": "KawanBrand/1.0 (pemeriksaan nama)"}
        with httpx.Client(timeout=timeout, transport=self.transport, headers=headers, follow_redirects=False) as http:
            with ThreadPoolExecutor(max_workers=min(len(domains), 6)) as pool:
                return list(pool.map(lambda domain: self._lookup(http, domain), domains))

    def _lookup(self, http: httpx.Client, domain: str) -> dict:
        result = {"status": "tidak_diketahui", "sejak": None, "catatan": ""}
        try:
            response = http.get(self.url(domain))
        except httpx.TimeoutException:
            return {**result, "catatan": "Layanan RDAP tidak menjawab tepat waktu."}
        except httpx.HTTPError as error:
            logger.warning("RDAP %s gagal: %s", domain, type(error).__name__)
            return {**result, "catatan": f"Layanan RDAP tidak dapat dihubungi ({type(error).__name__})."}
        if response.status_code == 404:
            return {**result, "status": "bebas"}
        if response.status_code != 200:
            return {**result, "catatan": f"Layanan RDAP menjawab HTTP {response.status_code}."}
        since = None
        try:
            data = response.json()
            events = data.get("events") if isinstance(data, dict) else None
            since = next((item.get("eventDate") for item in events or [] if isinstance(item, dict) and item.get("eventAction") == "registration"), None)
        except ValueError:
            pass
        return {**result, "status": "terdaftar", "sejak": since[:10] if isinstance(since, str) else None}


def check_domains(rdap: RdapClient, name: str) -> tuple[list[dict], dict]:
    candidates = domain_candidates(name)
    if not candidates:
        return [], check("domain", "Ketersediaan domain", "manual", "Nama ini tidak dapat dijadikan nama domain.",
                         "Pilih nama domain alternatif lalu periksa sendiri di registrar.")
    rows = [{**item, **result} for item, result in zip(candidates, rdap.lookup_many([item["domain"] for item in candidates]))]
    main = [row for row in rows if row["utama"]]
    taken = [row for row in main if row["status"] == "terdaftar"]
    unknown = [row for row in main if row["status"] == "tidak_diketahui"]
    status = "gagal" if len(taken) == len(main) else "peringatan" if taken else "manual" if unknown else "lulus"
    parts = []
    for label, key in (("Bebas", "bebas"), ("Terdaftar", "terdaftar"), ("Tidak terjawab", "tidak_diketahui")):
        group = [row["domain"] + (f" (sejak {row['sejak']})" if row.get("sejak") else "") for row in rows if row["status"] == key]
        if group:
            parts.append(f"{label}: {', '.join(group)}.")
    advice = ("Daftarkan domain yang masih bebas segera setelah nama disetujui, karena ketersediaannya dapat berubah kapan saja."
              if any(row["status"] == "bebas" for row in rows) else
              "Domain yang sudah terdaftar tidak otomatis melarang nama ini, tetapi periksa pemiliknya dan apakah usahanya sejenis.")
    if status == "manual":
        advice = "Layanan RDAP tidak menjawab untuk sebagian domain utama; ulangi nanti atau cek langsung di registrar."
    return rows, check("domain", "Ketersediaan domain (RDAP)", status, " ".join(parts), advice)


# ---------- kata umum, merek terkenal, dan kata yang diatur ----------
def generic_words(profile: dict) -> set[str]:
    """Kata yang menggambarkan jenis usaha ini: daftar industri, kata umum bawaan, dan kata pada bidang serta produk klien."""
    industry = detect_industry(profile["bidang"], profile["produk"])
    pool = {word.casefold() for word in (*CATEGORY_WORDS, *GENERIC, *RESERVED, *industry["kata"])} | set(KATA_UMUM_DASAR)
    pool |= set(words(profile["bidang"])) | set(words(profile["produk"]))
    return {word for word in pool if len(word) >= 3}


def check_generic(name: str, profile: dict) -> dict:
    tokens = words(name)
    common = generic_words(profile)
    weak = [word for word in tokens if word in KATA_LEMAH]
    generic = [word for word in tokens if word in common and word not in KATA_LEMAH]
    distinct = [word for word in tokens if word not in common and word not in KATA_LEMAH]
    title = "Daya pembeda nama"
    if not tokens:
        return check("generik", title, "manual", "Nama tidak memuat kata yang dapat dinilai.", "Nilai daya pembeda nama secara manual.")
    advice = "Tambahkan kata khas yang tidak menggambarkan produk, misalnya kata ciptaan, nama tempat, atau gabungan baru."
    if not distinct and not weak:
        return check("generik", title, "gagal",
                     f"Semua kata pada nama ({', '.join(generic)}) hanya menyebut jenis usaha atau barang. DJKI umumnya menolak merek yang "
                     f"tidak punya daya pembeda ({UU_MEREK}, Pasal 20).", advice)
    if not distinct:
        return check("generik", title, "peringatan",
                     f"Nama hanya berisi kata umum atau kata yang sangat lazim pada nama usaha ({', '.join(generic + weak)}), sehingga sulit "
                     "dibedakan dan rawan bentrok.", advice)
    note = f" Kata umum ({', '.join(generic)}) tidak dapat dilindungi sendiri." if generic else ""
    return check("generik", title, "lulus", f"Bagian khas nama: {', '.join(distinct)}.{note}")


def known_matches(name: str) -> list[dict]:
    """Merek terkenal yang sama, termuat, atau mirip dengan nama (urut dari yang terberat)."""
    target = slug(name)
    parts = [word for word in words(name) if len(word) >= 5]
    found = []
    for brand in MEREK_TERKENAL:
        key = slug(brand)
        if not key:
            continue
        if target == key:
            found.append({"merek": brand, "jenis": "sama", "skor": 1.0})
        elif len(key) >= 6 and key in target:
            found.append({"merek": brand, "jenis": "memuat", "skor": 1.0})
        else:
            score = max([similarity(target, key)] + ([similarity(part, key) for part in parts] if " " not in brand else []))
            if score >= MIRIP_MINIMAL:
                found.append({"merek": brand, "jenis": "mirip", "skor": round(score, 2)})
    rank = {"sama": 0, "memuat": 1, "mirip": 2}
    return sorted(found, key=lambda item: (rank[item["jenis"]], -item["skor"], item["merek"]))


def check_known_brands(name: str) -> dict:
    matches = known_matches(name)
    title = "Kemiripan dengan merek terkenal"
    scope = f"Dibandingkan dengan {len(MEREK_TERKENAL)} merek terkenal pada daftar bawaan."
    if not matches:
        return check("merek_terkenal", title, "lulus",
                     f"Tidak ada kemiripan mencolok. {scope} Ini bukan pencarian merek terdaftar: tetap periksa PDKI dan WIPO.")
    names = ", ".join(f"{item['merek']} ({item['jenis']})" for item in matches[:4])
    heavy = any(item["jenis"] in {"sama", "memuat"} for item in matches)
    return check("merek_terkenal", title, "gagal" if heavy else "peringatan",
                 f"Nama sama dengan, memuat, atau mirip merek terkenal: {names}. {scope}",
                 "Ganti nama atau ubah cukup jauh; merek yang sama atau mirip pada kelas barang atau jasa sejenis dapat ditolak "
                 f"({UU_MEREK}, Pasal 21).", cocok=matches[:6])


def check_regulated(name: str) -> dict:
    hits = [(word, KATA_DIATUR[word]) for word in dict.fromkeys(words(name)) if word in KATA_DIATUR]
    title = "Kata yang diatur atau menyiratkan izin"
    if not hits:
        return check("kata_diatur", title, "lulus", "Nama tidak memuat kata yang menyiratkan izin, status resmi, atau lembaga tertentu.")
    explain = " ".join(dict.fromkeys(text for _, (_, text) in hits))
    return check("kata_diatur", title, "peringatan", f"Nama memuat: {', '.join(word for word, _ in hits)}. {explain}",
                 "Pastikan usaha memang berhak memakai kata itu, atau ganti dengan kata lain.")


# ---------- kanal manual ----------
def manual_channels(name: str, profile: dict) -> list[dict]:
    """Kanal yang tidak dapat diperiksa otomatis: petunjuk dan tautan untuk konsultan. Tautan hanya dibuka oleh pengguna."""
    phrase = quote(f'"{name}"', safe="")
    handle = slug(name)
    classes = ", ".join(map(str, detect_industry(profile["bidang"], profile["produk"])["nice"]))
    return [
        {"id": "mesin_pencari", "judul": "Mesin pencari",
         "petunjuk": f"Cari \"{name}\" dalam tanda kutip. Catat usaha atau produk bernama sama, terutama di bidang yang sama.",
         "tautan": [{"label": "Google", "url": f"https://www.google.com/search?q={phrase}"},
                    {"label": "Brave Search", "url": f"https://search.brave.com/search?q={phrase}"}]},
        {"id": "instagram", "judul": "Instagram",
         "petunjuk": f"Periksa profil @{handle}. Halaman yang tidak tersedia bukan bukti nama akun bebas.",
         "tautan": [{"label": f"instagram.com/{handle}", "url": f"https://www.instagram.com/{handle}/"}]},
        {"id": "tiktok", "judul": "TikTok",
         "petunjuk": f"Periksa profil @{handle}. Profil privat atau tidak tersedia bukan bukti nama akun bebas.",
         "tautan": [{"label": f"tiktok.com/@{handle}", "url": f"https://www.tiktok.com/@{handle}"}]},
        {"id": "wipo", "judul": "WIPO Global Brand Database",
         "petunjuk": f"Cari nama merek \"{name}\" (data merek DJKI ikut tercakup), lalu lihat kelas Nice {classes} dan variasi ejaannya.",
         "tautan": [{"label": "branddb.wipo.int", "url": "https://branddb.wipo.int/"}]},
        {"id": "pdki", "judul": "PDKI (DJKI)",
         "petunjuk": f"Pilih menu Merek, cari \"{name}\" dan variasi ejaannya pada kelas {classes}. Situs ini memblokir pengecekan otomatis, "
                     "jadi periksa lewat peramban.",
         "tautan": [{"label": "pdki-indonesia.dgip.go.id", "url": PDKI_URL}]},
    ]


def check_manual(channel: dict, saved: dict | None) -> dict:
    saved = saved or {}
    result = saved.get("hasil", "belum")
    identifier, title = f"manual_{channel['id']}", f"Cek manual: {channel['judul']}"
    if result == "belum":
        return check(identifier, title, "manual", f"Belum diperiksa. {channel['petunjuk']}")
    social = channel["id"] in {"instagram", "tiktok"}
    # Nama akun yang sudah dipakai cukup diatasi dengan nama akun alternatif; yang terpakai di mesin pencari atau pangkalan merek lebih berat.
    status = "peringatan" if result == "terpakai" and social else STATUS_MANUAL[result]
    note = f" Catatan: {saved['catatan']}" if saved.get("catatan") else ""
    advice = {"terpakai": ("Nama akun sudah dipakai; pakai nama akun alternatif (mis. tambahkan kata penanda) atau pertimbangkan nama lain." if social else
                           "Nama ini sudah dipakai pihak lain pada kanal ini; pertimbangkan nama lain atau pastikan bidang usahanya berbeda jauh."),
              "mirip": "Ada nama yang mirip; nilai apakah usahanya sejenis dan dapat membingungkan pelanggan."}.get(result)
    return check(identifier, title, status, f"Hasil: {LABEL_MANUAL[result]}.{note}", advice)


def name_checks(rdap: RdapClient, state: dict, manual: dict) -> tuple[list[dict], list[dict]]:
    """(baris domain, seluruh pemeriksaan nama): domain, daya pembeda, merek terkenal, kata diatur, lalu kanal manual."""
    name, profile = state["profil"]["nama_usaha"], state["profil"]
    rows, domain = check_domains(rdap, name)
    checks = [domain, check_generic(name, profile), check_known_brands(name), check_regulated(name)]
    checks += [check_manual(channel, manual.get(channel["id"])) for channel in manual_channels(name, profile)]
    return rows, checks


# Temuan yang berarti nama sudah dipakai pihak lain; temuan berat lain (mis. nama terlalu umum) membuat nama tidak dapat didaftarkan.
DIPAKAI = {"merek_terkenal", "manual_mesin_pencari", "manual_wipo", "manual_pdki"}


def decision(name: str, checks: list[dict]) -> dict:
    """Keputusan nama untuk klien: harus_ganti, belum_pasti (cek PDKI belum dicatat), atau aman (dapat langsung didaftarkan).

    Domain yang sudah terdaftar tidak membuat nama harus diganti, karena domain bukan merek; temuannya tetap tercantum.
    """
    blocking = [item for item in checks if item["status"] == "gagal" and item["id"] != "domain"]
    reasons = [f"{item['judul'].removeprefix('Cek manual: ')}: {item['detail']}" for item in blocking]
    notes = [item["judul"].removeprefix("Cek manual: ") for item in checks if item["status"] == "peringatan"]
    if blocking:
        used = any(item["id"] in DIPAKAI for item in blocking)
        why = "sudah dipakai pihak lain" if used else "tidak dapat didaftarkan sebagai merek"
        return {"status": "harus_ganti", "sebab": "dipakai" if used else "tidak_dapat_didaftarkan", "alasan": reasons, "catatan": notes,
                "pesan": f"Nama \"{name}\" {why}, jadi harus diganti. Beri tahu klien, tetapkan nama baru bersama klien, lalu periksa lagi."}
    pdki = next((item for item in checks if item["id"] == "manual_pdki"), None)
    if any(item["id"].startswith("agen_") for item in checks) and (not pdki or pdki["status"] != "lulus"):
        return {"status": "belum_pasti", "alasan": [], "catatan": notes,
                "pesan": f"Status merek \"{name}\" belum terverifikasi di PDKI. Petunjuk arsip, akun sosial, dan domain "
                         "bukan bukti ketersediaan merek. Pendaftaran tidak dibuka."}
    if pdki is None or pdki["status"] == "manual":
        return {"status": "belum_pasti", "alasan": [], "catatan": notes,
                "pesan": f"Belum ditemukan pemakaian nama \"{name}\", tetapi cek PDKI (DJKI) belum dicatat. PDKI adalah sumber resmi merek "
                         "terdaftar; lengkapi ceknya sebelum mendaftarkan."}
    extra = f" Perhatikan catatan: {', '.join(notes)}." if notes else ""
    return {"status": "aman", "alasan": [], "catatan": notes,
            "pesan": f"Nama \"{name}\" belum ditemukan dipakai pihak lain dan dapat langsung didaftarkan ke DJKI.{extra}"}
