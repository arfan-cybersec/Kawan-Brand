"""Penelusuran baca-saja melalui API publik; arsip bukan bukti ketersediaan merek."""
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

import httpx

from app.verifikasi.nama import KANAL, slug
from app.verifikasi.periksa import check

ARSIP = "https://arquivo.pt/textsearch"
OEMBED = "https://www.tiktok.com/oembed"
JUDUL = {"mesin_pencari": "Pencarian web (arsip)", "instagram": "Instagram", "tiktok": "TikTok",
         "wipo": "WIPO Global Brand Database", "pdki": "PDKI (DJKI)"}
SITUS = {"wipo": "branddb.wipo.int", "pdki": "pdki-indonesia.dgip.go.id"}


def _periksa(http: httpx.Client, kanal: str, nama: str) -> dict:
    def hasil(status: str, detail: str, bukti: str | None = None) -> dict:
        return check(f"agen_{kanal}", JUDUL[kanal], status, detail, **({"bukti": bukti} if bukti else {}))

    akun = slug(nama)
    if kanal in {"instagram", "tiktok"} and not akun:
        return hasil("manual", "Belum terverifikasi: tidak ada nama akun yang dapat dicari.")
    if kanal == "tiktok":
        profil = f"https://www.tiktok.com/@{akun}"
        url, params = OEMBED, {"url": profil}
    elif kanal == "instagram":
        url, params = ARSIP, {"versionHistory": f"https://www.instagram.com/{akun}/", "maxItems": "3"}
    else:
        url, params = ARSIP, {"q": f'"{nama}"', "maxItems": "3"}
        if kanal in SITUS:
            params["siteSearch"] = SITUS[kanal]
    sumber = "TikTok oEmbed" if kanal == "tiktok" else "Arquivo.pt"
    try:
        response = http.get(url, params=params)
        if response.status_code != 200:
            return hasil("manual", f"Belum terverifikasi: {sumber} menjawab HTTP {response.status_code}.")
        data = response.json()
    except (httpx.HTTPError, ValueError) as error:
        return hasil("manual", f"Belum terverifikasi: respons {sumber} tidak tersedia ({type(error).__name__}).")
    if not isinstance(data, dict):
        return hasil("manual", f"Belum terverifikasi: format respons {sumber} tidak dikenali.")
    if kanal == "tiktok":
        if str(data.get("author_url", "")).rstrip("/") == profil and data.get("type") == "rich":
            return hasil("peringatan", f"TikTok menampilkan profil publik @{akun}. Ini bukti akun ada, bukan bukti hak merek.", profil)
        return hasil("manual", "Belum terverifikasi: TikTok tidak mengonfirmasi profil yang diminta.")

    rows = data.get("response_items")
    if not isinstance(rows, list):
        return hasil("manual", "Belum terverifikasi: daftar hasil tidak tersedia dari Arquivo.pt.")
    for row in rows:
        if not isinstance(row, dict):
            continue
        original, capture = row.get("originalURL"), row.get("linkToArchive")
        if not isinstance(original, str) or not isinstance(capture, str) or not capture.startswith("https://arquivo.pt/wayback/"):
            continue
        try:
            parts = urlsplit(original)
            host = parts.hostname
        except ValueError:
            continue
        if parts.scheme not in {"https", "http"} or not host:
            continue
        if kanal in SITUS and host != SITUS[kanal]:
            continue
        if kanal == "instagram" and (host not in {"www.instagram.com", "instagram.com"} or parts.path.strip("/").lower() != akun):
            continue
        return hasil("manual", f"Belum terverifikasi: ada petunjuk arsip dari {host}. Salinan lama bukan konfirmasi status saat ini.", capture)
    return hasil("manual", "Belum terverifikasi: tidak ada bukti yang cocok di indeks Arquivo.pt; cakupan arsip terbatas.")


def telusuri(nama: str, timeout: float, transport: httpx.BaseTransport | None = None) -> list[dict]:
    with httpx.Client(timeout=min(8.0, timeout), transport=transport, follow_redirects=False,
                      headers={"Accept": "application/json", "User-Agent": "KawanBrand/1.0 (verifikasi brand)"}) as http:
        with ThreadPoolExecutor(max_workers=3) as pool:
            return list(pool.map(lambda kanal: _periksa(http, kanal, nama), KANAL))
