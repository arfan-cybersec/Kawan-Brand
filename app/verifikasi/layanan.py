"""Verifikasi Brand: cek nama brand, keabsahan hasil agent AI, dan pengurusan pendaftaran merek ke DJKI.

Bila nama sudah dipakai, klien diberi tahu bahwa nama harus diganti; bila tidak, nama dapat langsung didaftarkan. Pendaftaran ke DJKI
dikerjakan konsultan di merek.dgip.go.id (DJKI tidak menyediakan API dan pemohonnya klien sendiri); aplikasi menyiapkan data dan
mencatat statusnya.
"""
import hashlib
import json
import re

import httpx

from app.agents.knowledge import detect_industry
from app.core.config import Settings
from app.core.database import AssetStore, Database, utc_now
from app.models import AgentError, clean
from app.verifikasi import kanal_publik, legitimasi, nama
from app.verifikasi.laporan import build_report
from app.verifikasi.nama import HASIL_MANUAL, KANAL, RdapClient
from app.verifikasi.periksa import STATUS_KESELURUHAN, overall, tally

LAPORAN = "verifikasi/laporan_verifikasi.pdf"
BATAS_LANGKAH = 9
STATUS_DAFTAR = ("diajukan", "terdaftar", "ditolak")
NOMOR_PERMOHONAN = re.compile(r"^[A-Za-z0-9./-]{4,30}$")
BATAS_KELAS = 10
DJKI_MEREK_URL = "https://merek.dgip.go.id"
# Jenis pemohon merek di DJKI: usaha mikro dan kecil (dengan surat keterangan UMK) atau umum.
PEMOHON = ("umk", "umum")


class VerifikasiService:
    """Cek apakah nama brand sudah dipakai dan apakah hasil agent AI layak dipakai, lalu catat pendaftaran mereknya."""

    name = "verifikasi_modul"
    title = "Verifikasi Brand"

    def __init__(self, settings: Settings, db: Database, assets: AssetStore, transport: httpx.BaseTransport | None = None) -> None:
        self.settings, self.db, self.assets = settings, db, assets
        self.rdap = RdapClient(settings, transport)

    # ---------- keadaan ----------
    @staticmethod
    def record(state: dict) -> dict:
        """Catatan Verifikasi Brand pada proyek; dibuat saat fitur pertama kali dipakai agar proyek lain tidak berubah bentuk."""
        record = state.setdefault("verifikasi", {"manual": {}, "hasil": None})
        record.setdefault("pendaftaran", None)
        return record

    @staticmethod
    def available(state: dict) -> bool:
        """Cek nama tidak menunggu logo: tersedia sejak wawancara selesai."""
        return bool(state.get("profil")) and state["status"] != "wawancara"

    @staticmethod
    def signature(state: dict, manual: dict) -> dict:
        """Penanda keadaan proyek saat diperiksa; berubah bila nama, konsep, tahap, atau catatan manual berubah sehingga hasilnya usang."""
        digest = hashlib.sha256(json.dumps(manual, sort_keys=True).encode()).hexdigest()[:12]
        return {"nama": state["profil"]["nama_usaha"], "lengkap": state["status"] == "selesai", "terpilih": state.get("konsep_terpilih"),
                "versi": {item["id"]: item["versi"] for item in state.get("konsep") or []}, "manual": digest}

    def fresh(self, state: dict) -> bool:
        result = (state.get("verifikasi") or {}).get("hasil")
        return bool(result) and result["tanda"] == self.signature(state, state["verifikasi"]["manual"]) \
            and self.assets.exists(state["id"], LAPORAN)

    def decision(self, state: dict) -> dict | None:
        """Keputusan nama yang masih berlaku: hasil terakhir memeriksa nama ini dengan catatan cek manual yang sama.

        Perubahan konsep logo sesudahnya tidak membatalkan keputusan nama, jadi nama dapat didaftarkan tanpa menunggu logo.
        """
        record = state.get("verifikasi") or {}
        result = record.get("hasil")
        if not result or "keputusan" not in result["nama"]:
            return None
        now = self.signature(state, record.get("manual") or {})
        same = result["tanda"].get("nama") == now["nama"] and result["tanda"]["manual"] == now["manual"]
        return result["nama"]["keputusan"] if same else None

    @staticmethod
    def classes(state: dict) -> list[int]:
        profile = state["profil"]
        return list(detect_industry(profile["bidang"], profile["produk"])["nice"])

    def view(self, state: dict) -> dict:
        record = state.get("verifikasi") or {}
        result, saved = record.get("hasil"), record.get("manual") or {}
        manual = []
        if state.get("profil"):
            for channel in nama.manual_channels(state["profil"]["nama_usaha"], state["profil"]):
                entry = saved.get(channel["id"]) or {}
                manual.append({**channel, "hasil": entry.get("hasil", "belum"), "catatan": entry.get("catatan", ""), "waktu": entry.get("waktu")})
        decision = self.decision(state) if state.get("profil") else None
        registration = record.get("pendaftaran")
        return {"tersedia": self.available(state), "manual": manual, "hasil": result,
                "usang": bool(result) and result["tanda"] != self.signature(state, saved), "laporan": result["laporan"] if result else None,
                "keputusan": decision, "pendaftaran": registration, "riwayat_nama": record.get("riwayat_nama", []),
                "bisa_daftar": bool(decision) and decision["status"] == "aman" and not registration,
                "kelas_saran": self.classes(state) if state.get("profil") else [], "djki_url": DJKI_MEREK_URL}

    # ---------- aksi ----------
    def _ready(self, state: dict) -> None:
        if not self.available(state):
            raise AgentError("Cek nama brand tersedia setelah hasil wawancara disimpan.", 409)

    def note(self, state: dict, channel: str, result: str, text: str) -> None:
        self._ready(state)
        if channel not in KANAL or result not in HASIL_MANUAL:
            raise AgentError("Kanal atau hasil pemeriksaan tidak dikenal.", 422)
        self.record(state)["manual"][channel] = {"hasil": result, "catatan": clean(text, 200), "waktu": utc_now()}
        self.db.event(state["id"], "konsultan", "verifikasi_manual", {"kanal": channel, "hasil": result})

    def run(self, state: dict, reviewer: str | None) -> None:
        """Menjalankan seluruh pemeriksaan, menyusun laporan PDF, dan menyimpan hasilnya pada proyek."""
        self._ready(state)
        agent = reviewer is None
        person = "Agen Verifikasi Brand" if reviewer is None else clean(reviewer, 60)
        if len(person) < 2:
            raise AgentError("Nama peninjau wajib diisi.", 422)
        record = self.record(state)
        domains, name_items = nama.name_checks(self.rdap, state, record["manual"])
        if agent:
            name_items = [item for item in name_items if not (item["id"].startswith("manual_") and item["status"] == "manual")]
            name_items += kanal_publik.telusuri(state["profil"]["nama_usaha"], self.settings.request_timeout, self.rdap.transport)
        ai_items, claims, prints = legitimasi.ai_checks(state, self.settings, self.db, self.assets)
        everything = [*name_items, *ai_items]
        result = {
            "waktu": utc_now(), "peninjau": person, "lengkap": state["status"] == "selesai", "konsep": state.get("konsep_terpilih"),
            "cakupan": legitimasi.scope_label(state), "status": overall(everything), "hitung": tally(everything),
            "nama": {"status": overall(name_items), "pemeriksaan": name_items, "domain": domains,
                     "keputusan": nama.decision(state["profil"]["nama_usaha"], name_items)},
            "hasil_ai": {"status": overall(ai_items), "pemeriksaan": ai_items, "klaim": claims, "sidik": prints},
            "tanda": self.signature(state, record["manual"]),
        }
        result["langkah"] = self.steps(state, result)
        result["ringkasan"] = self.summary(state, result)
        result["kode"] = "VB-" + hashlib.sha256(f"{state['id']}{result['waktu']}".encode()).hexdigest()[:8].upper()
        pdf, pages = build_report(state, result)
        self.assets.save(state["id"], LAPORAN, pdf)
        result.update(laporan=LAPORAN, halaman=pages)
        record["hasil"] = result
        self.db.event(state["id"], self.name if agent else "konsultan", "verifikasi_selesai", {
            "status": result["status"], "gagal": result["hitung"]["gagal"], "catatan": result["hitung"]["peringatan"],
            "manual": result["hitung"]["manual"], "domain_bebas": sum(1 for row in domains if row["status"] == "bebas"),
            "nama": result["nama"]["keputusan"]["status"]})

    # ---------- pendaftaran merek ----------
    def register(self, state: dict, status: str, applicant: str, classes: list[int], number: str, text: str) -> None:
        """Mencatat pengurusan pendaftaran merek di DJKI: diajukan (nama harus aman), lalu terdaftar atau ditolak."""
        self._ready(state)
        if status not in STATUS_DAFTAR:
            raise AgentError("Status pendaftaran tidak dikenal.", 422)
        record = self.record(state)
        current = record["pendaftaran"]
        if status == "diajukan":
            if current:
                raise AgentError("Pendaftaran merek ini sudah dicatat.", 409)
            decision = self.decision(state)
            if not decision:
                raise AgentError("Jalankan cek nama untuk nama ini terlebih dahulu.", 409)
            if decision["status"] == "harus_ganti":
                raise AgentError("Nama ini sudah dipakai atau tidak dapat didaftarkan. Ganti nama brand lalu periksa lagi.", 409)
            if decision["status"] != "aman":
                raise AgentError("Lengkapi cek PDKI (DJKI) lalu jalankan cek nama lagi sebelum mendaftarkan.", 409)
            if applicant not in PEMOHON:
                raise AgentError("Jenis pemohon tidak dikenal.", 422)
            picked = list(dict.fromkeys(classes))
            if not picked or len(picked) > BATAS_KELAS or any(not 1 <= item <= 45 for item in picked):
                raise AgentError(f"Pilih 1 sampai {BATAS_KELAS} kelas Nice (nomor 1 sampai 45).", 422)
            number = clean(number, 30)
            if not NOMOR_PERMOHONAN.fullmatch(number):
                raise AgentError("Isi nomor permohonan dari DJKI (huruf, angka, titik, garis miring, atau tanda hubung).", 422)
            record["pendaftaran"] = {"status": "diajukan", "nama": state["profil"]["nama_usaha"], "pemohon": applicant, "kelas": picked,
                                     "nomor": number, "catatan": clean(text, 200),
                                     "diajukan": utc_now(), "diperbarui": utc_now()}
        else:
            if not current or current["status"] != "diajukan":
                raise AgentError("Status terdaftar atau ditolak hanya dapat dicatat setelah merek diajukan.", 409)
            current.update(status=status, catatan=clean(text, 200) or current["catatan"], diperbarui=utc_now())
        self.db.event(state["id"], "konsultan", "verifikasi_pendaftaran", {"status": status})

    # ---------- ganti nama ----------
    @staticmethod
    def check_rename(state: dict) -> None:
        registration = (state.get("verifikasi") or {}).get("pendaftaran")
        if registration and registration["status"] in {"diajukan", "terdaftar"}:
            raise AgentError(f"Nama ini sudah {registration['status']} di DJKI, jadi tidak dapat diganti dari aplikasi.", 409)

    def renamed(self, state: dict, old: str) -> None:
        """Nama baru membutuhkan pemeriksaan baru: cek manual, hasil, dan laporan untuk nama lama disimpan sebagai riwayat saja."""
        record = state.get("verifikasi")
        if record is None:
            return
        decision = ((record.get("hasil") or {}).get("nama") or {}).get("keputusan")
        record.setdefault("riwayat_nama", []).append({"nama": old, "keputusan": decision["status"] if decision else None,
                                                      "pendaftaran": record.get("pendaftaran"), "waktu": utc_now()})
        record.update(manual={}, hasil=None, pendaftaran=None)
        self.assets.clear_prefix(state["id"], "verifikasi")

    # ---------- ringkasan dan langkah ----------
    @staticmethod
    def steps(state: dict, result: dict) -> list[str]:
        """Langkah berikutnya: nama yang harus diganti didahulukan, lalu temuan terberat ke teringan, ditutup langkah pendaftaran."""
        decision = result["nama"]["keputusan"]
        steps = []
        if decision["status"] == "harus_ganti":
            steps.append(f"Beri tahu klien bahwa nama \"{state['profil']['nama_usaha']}\" harus diganti, tetapkan nama baru bersama klien, "
                         "simpan lewat Ganti nama brand, lalu jalankan cek nama lagi.")
        items = [*result["nama"]["pemeriksaan"], *result["hasil_ai"]["pemeriksaan"]]
        order = {"gagal": 0, "peringatan": 1, "manual": 2}
        todo = sorted((item for item in items if item["status"] != "lulus"), key=lambda item: order[item["status"]])
        steps += [f"{item['judul']}: {item['saran']}" for item in todo if item.get("saran")][:BATAS_LANGKAH]
        pending = [item["judul"].removeprefix("Cek manual: ") for item in items if item["id"].startswith("manual_") and item["status"] == "manual"]
        if pending:
            steps.append(f"Lengkapi cek manual ({', '.join(pending)}) lalu catat hasilnya di Verifikasi Brand; tautan dan petunjuknya ada di aplikasi.")
        if not result["lengkap"]:
            steps.append("Pilih konsep logo dan selesaikan paket brand, lalu jalankan verifikasi lagi agar pemeriksaan font, keunikan ikon, "
                         "dan sidik berkas lengkap.")
        if decision["status"] != "harus_ganti":
            classes = ", ".join(map(str, detect_industry(state["profil"]["bidang"], state["profil"]["produk"])["nice"]))
            ready = "Nama sudah aman: daftarkan" if decision["status"] == "aman" else "Setelah cek PDKI dicatat dan nama aman, daftarkan"
            steps.append(f"{ready} merek ke DJKI ({DJKI_MEREK_URL}) pada kelas Nice {classes}; kelas ini perkiraan, verifikasi sebelum mendaftar.")
        return steps

    @staticmethod
    def summary(state: dict, result: dict) -> list[str]:
        name, count, rows = state["profil"]["nama_usaha"], result["hitung"], result["nama"]["domain"]
        lines = [result["nama"]["keputusan"]["pesan"],
                 f"Nama \"{name}\": {STATUS_KESELURUHAN[result['nama']['status']].lower()}. "
                 f"Domain bebas {sum(1 for row in rows if row['status'] == 'bebas')} dari {len(rows)} yang diperiksa.",
                 f"Hasil kerja: {STATUS_KESELURUHAN[result['hasil_ai']['status']].lower()}.",
                 f"{count['lulus']} pemeriksaan lulus, {count['peringatan']} catatan, {count['gagal']} gagal, {count['manual']} belum terverifikasi."]
        if result["hasil_ai"]["klaim"]:
            lines.append(f"{len(result['hasil_ai']['klaim'])} klaim pada teks brand perlu bukti atau diganti.")
        if not result["lengkap"]:
            lines.append("Ini verifikasi awal: paket brand belum selesai, jadi sebagian pemeriksaan hasil kerja belum dapat dinilai.")
        return lines

    # ---------- paket ----------
    def package_files(self, state: dict) -> list[str]:
        return [LAPORAN] if self.fresh(state) else []

    def package_summary(self, state: dict) -> dict | None:
        if not self.fresh(state):
            return None
        result = state["verifikasi"]["hasil"]
        return {"status": result["status"], "waktu": result["waktu"], "kode": result["kode"], "peninjau": result["peninjau"],
                "ringkasan": result["ringkasan"], "laporan": LAPORAN}
