"""Pembantu bersama antarberkas uji: jawaban wawancara, klien gambar tiruan, dan penyiapan state."""
import base64
import io
import json
import re
from dataclasses import replace

import httpx
from PIL import Image, ImageDraw

from app.agents.base import Context
from app.agents.interview import ASK, FIELDS, REQUIRED
from app.agents.logo_designer import LogoDesignerAgent
from app.agents.strategist import BrandStrategistAgent
from app.core.llm import ImageClient, LLM

# Tiga jawaban untuk tiga data wajib (nama usaha, bidang, produk); target, gaya, dan warna memakai nilai bawaan.
ANSWERS = ["Kopi Senja", "kedai kopi", "kopi susu dan roti bakar"]

# Simbol logo tiruan (tetesan air dengan kilau) dan strategi tiruan, seperti balasan JSON model bahasa.
GLYPH = {"bentuk": [
    {"jenis": "path", "peran": "main", "d": "M0 -90 C40 -40 70 -5 70 30 A70 70 0 0 1 -70 30 C-70 -5 -40 -40 0 -90 Z"},
    {"jenis": "circle", "peran": "cut", "detail": True, "cx": -25, "cy": 35, "r": 10},
]}
GLYPH_BARU = {"bentuk": [
    {"jenis": "path", "peran": "main", "d": "M-80 40 L0 -80 L80 40 Z"},
    {"jenis": "rect", "peran": "sub", "x": -60, "y": 50, "w": 120, "h": 20, "rx": 6},
]}
STRATEGY_REPLY = {
    "positioning": "Posisi merek yang cukup panjang dan jelas.", "nilai": ["Satu", "Dua", "Tiga"],
    "karakter": ["Hangat", "Jujur", "Ramah"], "gaya_bahasa": "Hangat dan jelas.",
    "tagline": ["Satu dua", "Tiga empat", "Lima enam", "Tujuh delapan"],
    "arah": [{"id": item, "deskripsi": f"Deskripsi {item} dari model.", "alasan": "Alasan dari model."}
             for item in ("minimalis", "playful", "premium", "tradisional")],
}
PLAN_REPLY = {
    "keputusan": "lanjut", "pertanyaan": "", "ringkasan": "Kopi Senja adalah kedai kopi untuk mahasiswa dan pekerja muda.",
    "arahan": {"strategist": "Tonjolkan suasana hangat dan harga bersahabat.",
               "logo_designer": "Pakai objek cangkir atau biji kopi yang sederhana."},
    "perhatian": ["Hindari warna merah."],
}
PRESENT_REPLY = {"pesan": "Empat konsep sudah siap. Saya merekomendasikan konsep kedua karena paling cocok untuk mahasiswa.",
                 "rekomendasi": "k2"}
DELIVER_REPLY = {"pesan": "Paket brand Anda sudah lengkap: logo, mockup, dan panduan. Langkah berikutnya, cek nama di PDKI."}
COPY_REPLY = {
    "cerita_merek": "Kopi Senja lahir dari kebiasaan ngopi sore yang tenang bersama teman kuliah dan kerja.",
    "penggunaan_logo": "Pakai logo penuh pada materi utama dan ikon saja untuk foto profil dan stiker gelas.",
    "lakukan": ["Sapa pelanggan dengan hangat.", "Sebut Kopi Senja dengan ejaan tetap.", "Ceritakan asal biji kopi.", "Pakai kalimat pendek."],
    "hindari": ["Janji berlebihan.", "Istilah teknis kopi tanpa penjelasan.", "Nada menggurui.", "Huruf kapital semua."],
    "contoh_kalimat": ["Sore ini, kopi susu kami menunggumu.", "Terima kasih sudah mampir ke Kopi Senja.", "Ngopi dulu, tugas belakangan."],
    "bio_media_sosial": "Kopi susu dan roti bakar untuk sore yang tenang.",
}
REVIEW_REPLY = {"skor": 8, "sesuai_arahan": True, "rapi": True, "masalah": [], "saran": ""}
# Ideasi tiruan: sepuluh gagasan berkategori berbeda; gagasan pertama memakai objek klise kedai kopi (cangkir).
IDEAS_REPLY = {"makna_nama": "Senja: waktu matahari terbenam, saat orang pulang dan bersantai.", "gagasan": [
    {"subjek": "cangkir kopi senja", "kategori": "minuman", "pendekatan": "bahan_proses", "gagasan": "Cangkir kopi dengan matahari terbenam.",
     "alasan_khas": "Senja dan kopi.", "inggris": "a coffee cup"},
    {"subjek": "matahari terbelah cakrawala", "kategori": "alam", "pendekatan": "makna_nama",
     "gagasan": "Matahari setengah tenggelam di garis cakrawala yang tenang.", "alasan_khas": "Senja adalah nama merek ini.",
     "inggris": "a setting sun"},
    {"subjek": "jendela kayu terbuka", "kategori": "bangunan", "pendekatan": "tempat_budaya",
     "gagasan": "Jendela kedai yang terbuka ke arah sore.", "alasan_khas": "Kedai menghadap barat.", "inggris": "an open window"},
    {"subjek": "huruf S dari alur seduhan", "kategori": "huruf", "pendekatan": "huruf_awal",
     "gagasan": "Huruf S yang terbentuk dari alur seduhan kopi.", "alasan_khas": "S untuk Senja.", "inggris": "letter S"},
    {"subjek": "burung pulang sarang", "kategori": "hewan", "pendekatan": "cerita",
     "gagasan": "Seekor burung yang pulang di sore hari.", "alasan_khas": "Pelanggan pulang kerja.", "inggris": "a homing bird"},
    {"subjek": "lentera sore", "kategori": "benda", "pendekatan": "sifat", "gagasan": "Lentera kecil yang menyala saat hari gelap.",
     "alasan_khas": "Hangat di akhir hari.", "inggris": "a lantern"}]}
CURATE_REPLY = {"penilaian": [{"no": 1, "skor": 9, "klise": False, "catatan": "Menarik."}, {"no": 2, "skor": 8, "klise": False}],
                "pilihan": [{"id": "minimalis", "no": 1}, {"id": "premium", "no": 2, "gagasan": "Matahari senja yang tenggelam di cakrawala, tenang dan mewah."},
                            {"id": "playful", "no": 5}, {"id": "tradisional", "no": 3}]}
# Rancangan konsep tiruan: empat objek berkategori berbeda, susunan berbeda, dan lencana serta skema yang disebar.
CONCEPT_PLAN_REPLY = {"konsep": [
    {"id": "minimalis", "subjek": "cangkir kopi beruap", "kategori": "minuman", "inggris": "a steaming coffee cup",
     "gagasan": "Cangkir kopi beruap yang bersih dan sederhana untuk sore yang tenang.",
     "komposisi": "horizontal", "lencana": "none", "skema": "duo"},
    {"id": "playful", "subjek": "biji kopi tersenyum", "kategori": "tumbuhan", "inggris": "a smiling coffee bean",
     "gagasan": "Biji kopi ceria yang tersenyum menyapa setiap pelanggan.",
     "komposisi": "stacked", "lencana": "circle", "skema": "primary"},
    {"id": "premium", "subjek": "gunung berselimut kabut", "kategori": "alam", "inggris": "a misty mountain",
     "gagasan": "Gunung berkabut asal biji kopi pilihan dengan kesan eksklusif.",
     "komposisi": "emblem", "lencana": "ring", "skema": "dark"},
    {"id": "tradisional", "subjek": "burung hantu bijak", "kategori": "hewan", "inggris": "a wise owl",
     "gagasan": "Burung hantu bijak penjaga malam yang hangat dan berakar budaya.",
     "komposisi": "kata", "lencana": "shield", "skema": "accent"},
]}


def data_of(user: str) -> dict:
    return json.loads(user.removeprefix("DATA:\n"))


BRIEF_DEFAULTS = {"cerita": "", "pesaing": [], "kesan_dihindari": []}


def plain(profile: dict) -> dict:
    """Profil tanpa brief pembeda; sekaligus memastikan brief itu bernilai bawaan (atau tidak ada, pada proyek format lama) karena
    klien tidak menyebutnya."""
    assert {key: profile.get(key, value) for key, value in BRIEF_DEFAULTS.items()} == BRIEF_DEFAULTS
    return {key: value for key, value in profile.items() if key not in BRIEF_DEFAULTS}


# Peristiwa khusus kantor agent (serah terima dan aktivitas model); urutan alur kerja diuji tanpa peristiwa ini.
OFFICE_EVENTS = {"serah_terima", "ai_mulai", "ai_selesai"}


def trail(orch, pid) -> list[tuple[str, str]]:
    """(agent, peristiwa) di jejak proyek, tanpa peristiwa khusus kantor agent."""
    return [(item["agent"], item["peristiwa"]) for item in orch.db.events(pid) if item["peristiwa"] not in OFFICE_EVENTS]


def interview_reply(user: str) -> dict:
    """Pewawancara tiruan: setiap pesan klien mengisi data wajib berikutnya yang masih kosong, seperti wawancara berskrip."""
    data = data_of(user)
    known, last = dict(data["profil_saat_ini"]), data["percakapan"][-1]["teks"]
    key = next((item for item in REQUIRED if item not in known), None)
    if key is not None:
        known[key] = last
    missing = [item for item in REQUIRED if item not in known]
    reply = ASK[missing[0]] if missing else "Terima kasih, profil brand sudah lengkap. Saya teruskan ke tim strategi."
    return {"profil": {item: known.get(item) for item in FIELDS}, "balasan": reply, "selesai": not missing}


def route_reply(user: str) -> dict:
    """Orchestrator tiruan: 'pilih kN' memilih konsep, 'revisi kN: ...' merevisinya, selain itu hanya menjawab."""
    message = data_of(user)["pesan_klien"].lower()
    match = re.search(r"\bk([1-4])\b", message)
    concept = f"k{match.group(1)}" if match else None
    if message.startswith("pilih") and concept:
        return {"tindakan": "pilih", "konsep": concept, "balasan": f"Baik, saya lanjutkan dengan konsep {concept}."}
    if message.startswith("revisi"):
        return {"tindakan": "revisi", "konsep": concept, "umpan_balik": message.split(":", 1)[-1].strip(),
                "balasan": "Baik, saya minta Logo Designer menerapkan revisinya."}
    return {"tindakan": "jawab", "konsep": None, "balasan": "Silakan pilih satu konsep atau jelaskan revisi yang Anda inginkan."}


def model_reply(system: str, user: str) -> dict:
    """Balasan model bahasa tiruan menurut peran: wawancara, Orchestrator, strategi, simbol logo, tinjauan, dan rencana revisi."""
    if "TUGAS: PERENCANAAN" in system:
        return PLAN_REPLY
    if "TUGAS: PRESENTASI KONSEP" in system:
        return PRESENT_REPLY
    if "TUGAS: ARAHAN KLIEN" in system:
        return route_reply(user)
    if "TUGAS: PENGIRIMAN PAKET" in system:
        return DELIVER_REPLY
    if "TUGAS: SALINAN PANDUAN BRAND" in system:
        return COPY_REPLY
    if "TUGAS: RANCANGAN KONSEP LOGO" in system:
        return CONCEPT_PLAN_REPLY
    if "TUGAS: IDEASI KONSEP LOGO" in system:
        return IDEAS_REPLY
    if "TUGAS: KURASI KONSEP LOGO" in system:
        return CURATE_REPLY
    if "Anda Interview Agent" in system:
        return interview_reply(user)
    if "Anda Art Director" in system:
        return REVIEW_REPLY
    if "Brand Strategist berpengalaman" in system:
        return STRATEGY_REPLY
    if "menangani revisi klien" in system:
        return {"penyesuaian": {"warmth": 1}, "prompt_tambahan": "warmer tones", "gambar_ulang": False}
    return GLYPH_BARU if "Klien meminta perubahan" in system or "Art Director meninjau logo yang memakai" in system else GLYPH


def fake_model(settings, answer=model_reply, calls=None, pictures=None, review=False):
    """(config, LLM) dengan model bahasa tiruan lewat HTTP tiruan, seperti LLM nyata.

    answer(system, user) mengembalikan balasan JSON model (dict) atau teks mentah; calls mencatat tiap (system, user) dan
    pictures mencatat tiap (system, daftar gambar PNG dalam bytes) yang dilampirkan. review menyalakan tinjauan visual logo (LOGO_REVIEW).
    """
    def respond(request):
        system, content = (message["content"] for message in json.loads(request.content)["messages"])
        user, images = (content, []) if isinstance(content, str) else (
            content[0]["text"], [base64.b64decode(part["image_url"]["url"].split(",", 1)[1]) for part in content[1:]])
        if calls is not None:
            calls.append((system, user))
        if pictures is not None:
            pictures.append((system, images))
        reply = answer(system, user)
        return httpx.Response(200, json={"choices": [{"message": {"content": reply if isinstance(reply, str) else json.dumps(reply)}}]})

    config = replace(settings, llm_mode="openai_compatible", llm_model="uji", logo_review=review)
    return config, LLM(config, httpx.MockTransport(respond))


def fake_model_context(settings, database, assets, answer=model_reply, calls=None, pictures=None, review=False):
    """Context dengan model bahasa tiruan dan model gambar mock: konfigurasi LLM nyata tanpa model gambar."""
    config, llm = fake_model(settings, answer, calls, pictures, review)
    return Context(config, database, assets, llm, ImageClient(config))


ROLES = {"Anda Interview Agent": "wawancara", "TUGAS: PERENCANAAN": "rencana", "Brand Strategist berpengalaman": "strategi",
         "TUGAS: RANCANGAN KONSEP LOGO": "rancangan", "TUGAS: IDEASI KONSEP LOGO": "ideasi", "TUGAS: KURASI KONSEP LOGO": "kurasi",
         "KIT KONSTRUKSI": "konstruksi", "SIMBOL (ikon)": "simbol", "Anda Art Director": "tinjauan",
         "TUGAS: PRESENTASI KONSEP": "presentasi",
         "TUGAS: SALINAN PANDUAN BRAND": "salinan", "TUGAS: PENGIRIMAN PAKET": "pengiriman", "TUGAS: ARAHAN KLIEN": "arahan",
         "menangani revisi klien": "rencana_revisi"}


def role_of(system: str) -> str:
    return next(role for marker, role in ROLES.items() if marker in system)


def roles(calls) -> list[str]:
    """Peran tiap panggilan model tiruan yang tercatat di `calls`, berurutan."""
    return [role_of(system) for system, _ in calls]


def interview(orch, answers=ANSWERS):
    """Membuat proyek lalu menjawab seluruh pertanyaan Interview Agent."""
    state = orch.create()
    for answer in answers:
        state = orch.chat(state["id"], answer)
    return state


def make_image_context(settings, database, assets, counter, max_calls=7):
    """Context dengan model gambar tiruan (transport httpx) yang mencatat setiap prompt ke `counter`."""
    def respond(request):
        counter.append(json.loads(request.content)["prompt"])
        buffer = io.BytesIO()
        image = Image.new("RGB", (256, 256), "white")
        ImageDraw.Draw(image).ellipse((60, 60, 196, 196), fill=(30, 90, 160))
        ImageDraw.Draw(image).rectangle((110, 110, 146, 146), fill="white")
        image.save(buffer, "PNG")
        return httpx.Response(200, json={"data": [{"b64_json": base64.b64encode(buffer.getvalue()).decode()}]})

    config = replace(settings, image_mode="openai_compatible", image_model="uji", max_image_calls=max_calls)
    return Context(config, database, assets, LLM(config), ImageClient(config, httpx.MockTransport(respond)))


def prepare(state, ctx, selected="k1"):
    """Melengkapi state seperti Orchestrator: strategi, arah, warna, konsep, lalu varian dan pemeriksaan konsep terpilih."""
    state.update(BrandStrategistAgent().run(state, ctx))
    designer = LogoDesignerAgent()
    state["konsep"] = designer.design(state, ctx)
    state["konsep_terpilih"] = selected
    concept = next(c for c in state["konsep"] if c["id"] == selected)
    state.update(designer.finish(state, ctx, concept))
    return state


def fake_rdap(registered=(), limited=(), seen=None):
    """Transport RDAP tiruan untuk Verifikasi Brand tanpa jaringan.

    Domain pada `registered` terdaftar (200), pada `limited` dibatasi laju (429), selain itu bebas (404).
    `seen` (list) mencatat tiap (host, domain) yang diminta.
    """
    def respond(request):
        domain = request.url.path.rsplit("/", 1)[-1]
        if seen is not None:
            seen.append((request.url.host, domain))
        if domain in registered:
            events = [{"eventAction": "registration", "eventDate": "2021-03-04T05:06:07Z"}]
            return httpx.Response(200, json={"ldhName": domain.upper(), "events": events})
        if domain in limited:
            return httpx.Response(429)
        return httpx.Response(404, json={"errorCode": 404})

    return httpx.MockTransport(respond)
