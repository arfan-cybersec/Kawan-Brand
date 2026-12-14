from app.agents.base import Context, UNTRUSTED_NOTICE, data_block
from app.agents.logo_plan import LABEL_KOMPOSISI, LABEL_LENCANA, idea
from app.core.database import ProjectNotFound
from app.models import Delivery, GateRoute, Presentation, ProjectPlan, clean
from app.render.sheet import contact_sheet


# Orchestrator hanya boleh menanyakan ulang satu kali per proyek, agar wawancara tidak berputar.
MAX_REASKS = 1
TRANSCRIPT_WINDOW = 10

ROLE = (
    "Anda Orchestrator Agent, manajer proyek di studio branding untuk UMKM Indonesia. Anda mengoordinasikan Interview Agent, "
    "Brand Strategist Agent, dan Logo Designer Agent, serta berbicara langsung dengan klien. Tulis dalam Bahasa Indonesia yang "
    "hangat, jelas, dan ringkas, tanpa markdown dan tanpa istilah teknis. "
)
NAMING = (
    "Dalam pesan untuk klien, sebut konsep dengan nama gayanya (misalnya \"konsep Minimalis\"), karena itu nama yang tampil pada "
    "kartu klien; jangan memakai kode seperti k2. "
)
PLAN = ROLE + (
    "TUGAS: PERENCANAAN. Wawancara selesai dan profil brand sudah terkumpul. Tinjau profil lalu putuskan: lanjut ke tim, atau tanya "
    "ulang ke klien. Klien UMKM butuh hasil cepat, jadi default-nya LANJUT. Tanya ulang hanya bila nama usaha, bidang, atau produk "
    "tidak dapat dipakai sama sekali (misalnya isinya tidak bermakna atau terlalu umum sehingga arah visual tidak mungkin ditentukan). "
    "Target pasar \"masyarakat umum\", gaya yang kosong, dan warna yang tidak disebut adalah wajar: itu sengaja tidak ditanyakan, "
    "jadi jangan ditanyakan ulang. Jangan menanyakan hal sepele atau "
    "data yang sudah jelas. Bila boleh_tanya_ulang bernilai false, wajib lanjut. Pada keputusan lanjut, tulis ringkasan klien (satu "
    "sampai dua kalimat untuk tim), arahan singkat untuk strategist (hal yang perlu ditonjolkan pada positioning, nada bahasa, dan "
    "pilihan palet) dan untuk logo_designer (tiga sampai empat alternatif objek atau metafora visual yang BERBEDA-BEDA dan cocok dengan "
    "bidang usaha, agar keempat konsep logo tidak memakai objek yang sama, serta hal yang perlu dihindari), "
    "dan perhatian (risiko atau hal penting, misalnya warna yang dihindari). Tulis padat: ringkasan satu kalimat, tiap arahan paling "
    "banyak dua kalimat, dan perhatian paling banyak tiga butir yang masing-masing satu kalimat pendek. "
    "Keluarkan JSON {\"keputusan\": \"lanjut\" atau \"tanya_ulang\", \"pertanyaan\": \"satu pertanyaan ramah bila tanya_ulang, "
    "selain itu kosong\", \"ringkasan\": \"...\", \"arahan\": {\"strategist\": \"...\", \"logo_designer\": \"...\"}, "
    "\"perhatian\": [\"...\"]}. "
)
PRESENT = ROLE + (
    "TUGAS: PRESENTASI KONSEP. Empat konsep logo sudah siap. Tulis pesan untuk klien (tiga sampai lima kalimat): ringkas tiap konsep "
    "dengan bahasa awam (apa gambarnya dan kesannya), beri satu rekomendasi dengan alasan yang spesifik pada profil klien, lalu "
    "jelaskan bahwa klien dapat memilih satu konsep, meminta revisi (sebut sisa putaran revisi), atau menulis pesan bebas kepada Anda. "
    "Bila tinjauan_ai menemukan kekurangan nyata pada suatu konsep, sebutkan dengan sopan dan singkat sebagai catatan tanpa menyebut "
    "skor, dan jangan merekomendasikan konsep yang bermasalah. " + NAMING
)
PRESENT_FORMAT = "Keluarkan JSON {\"pesan\": \"...\", \"rekomendasi\": \"id konsep yang Anda rekomendasikan, misalnya k2\"}. "
ROUTE = ROLE + (
    "TUGAS: ARAHAN KLIEN. Klien menulis pesan pada tahap pemilihan konsep. Putuskan tindakan: \"pilih\" (klien memutuskan memakai satu "
    "konsep; isi konsep), \"revisi\" (klien meminta perubahan pada satu konsep; isi konsep dan umpan_balik berupa permintaan klien "
    "yang dirumuskan ulang dengan jelas dan singkat), atau \"jawab\" (klien bertanya, bingung, atau belum jelas: jawab atau minta "
    "penjelasan, tanpa tindakan lain). Cocokkan konsep yang disebut klien (nomor, urutan, gaya, atau gambarnya) dengan daftar konsep. "
    "Bila klien meminta perubahan tanpa menyebut konsep dan sudah ada konsep_terpilih, pakai konsep itu; bila ambigu, pilih \"jawab\" "
    "dan tanyakan konsep mana yang dimaksud. Bila klien menyetujui sambil meminta perubahan kecil, pilih \"revisi\". Klien yang hanya "
    "bertanya tentang proses atau hasil cukup dijawab. balasan berisi satu sampai tiga kalimat untuk klien yang sesuai dengan tindakan. "
    + NAMING
)
ROUTE_FORMAT = (
    "Keluarkan JSON {\"tindakan\": \"pilih\" atau \"revisi\" atau \"jawab\", \"konsep\": \"k1 sampai k4 atau null\", "
    "\"umpan_balik\": \"...\", \"balasan\": \"...\"}. "
)
# Orchestrator hanya boleh membicarakan tampilan logo yang benar-benar ia lihat; gambaran teks dari Strategist bisa berbeda dari
# simbol sebenarnya (terutama pada simbol pustaka bentuk).
SEEN = (
    "Gambar terlampir adalah lembar yang memuat logo semua konsep, masing-masing berlabel id konsepnya. Bicarakan tampilan konsep "
    "hanya berdasarkan gambar itu: gambaran teks adalah rencana awal dan dapat berbeda dari simbol sebenarnya, terutama pada konsep "
    "bersimbol pustaka bentuk. Pakai gambar itu juga untuk mengenali konsep yang disebut klien lewat tampilannya. "
)
UNSEEN = "Anda tidak melihat gambar logo, jadi jangan menguraikan atau menebak bentuk simbolnya; bicarakan gaya dan kesannya saja. "
DELIVER = ROLE + (
    "TUGAS: PENGIRIMAN PAKET. Paket brand sudah lengkap. Tulis pesan penutup untuk klien (tiga sampai lima kalimat): sebut isi paket "
    "secara ringkas (logo dalam berbagai format, favicon dan foto profil, mockup, dan Brand Guideline), beri dua langkah berikutnya yang "
    "konkret (misalnya cek nama di PDKI dan uji coba logo di media sebenarnya), dan ingatkan bahwa hasilnya draf yang perlu ditinjau. "
    "Keluarkan JSON {\"pesan\": \"...\"}. "
)


def transcript(state: dict) -> list[dict]:
    items = (state.get("wawancara") or {}).get("riwayat") or []
    return [{"peran": "klien" if item["peran"] == "pengguna" else "agen", "teks": item["teks"]} for item in items[-TRANSCRIPT_WINDOW:]]


def concept_summaries(state: dict) -> list[dict]:
    directions = {item["id"]: item for item in state.get("arah") or []}
    summaries = []
    for concept in state.get("konsep") or []:
        item = {"id": concept["id"], "gaya": concept["arah_id"], "versi": concept["versi"],
                "gambaran": idea(concept, directions.get(concept["arah_id"], {})),
                "simbol": "dirancang AI" if concept.get("sumber_simbol") == "ai" else "pustaka bentuk"}
        recipe = concept.get("rancangan")
        if recipe:
            item.update({"objek": recipe["subjek"], "susunan": LABEL_KOMPOSISI[recipe["komposisi"]], "lencana": LABEL_LENCANA[recipe["lencana"]]})
        review = concept.get("tinjauan")
        if review:
            item["tinjauan_ai"] = {"skor": review["skor"], "masalah": review.get("masalah", [])}
        summaries.append(item)
    return summaries


def sight(state: dict, ctx: Context) -> tuple[str, list[bytes] | None]:
    """Lembar logo semua konsep beserta kalimat petunjuknya; bila model tidak menerima gambar, ia dilarang menebak tampilan logo."""
    if ctx.settings.llm_vision:
        try:
            tiles = [(item["id"], ctx.assets.read(state["id"], item["aset"]["png"])) for item in state["konsep"]]
            return SEEN, [contact_sheet(tiles)]
        except (OSError, ValueError, ProjectNotFound):
            pass
    return UNSEEN, None


def remaining_revisions(state: dict) -> int:
    history = state["revisi"]
    return max(0, history["batas"] - history["terpakai"])


class OrchestratorBrain:
    """Keputusan dan tulisan Orchestrator yang dihasilkan model bahasa: menilai profil, memberi arahan ke agent, menyajikan konsep,
    menafsirkan pesan bebas klien, dan menutup proyek. Kode tetap yang menjalankan tindakan dan menjaga batasnya."""

    name = "orchestrator"
    title = "Orchestrator Agent"

    def plan(self, state: dict, ctx: Context) -> ProjectPlan:
        asked = (state.get("orkestrator") or {}).get("tanya_ulang", 0)
        # Wawancara oleh konsultan tidak dibuka ulang oleh AI; Orchestrator hanya memberi arahan ke tim.
        may_ask = asked < MAX_REASKS and not (state.get("wawancara") or {}).get("langsung")
        payload = {"profil": state["profil"], "percakapan": transcript(state), "boleh_tanya_ulang": may_ask}
        plan = ctx.llm.json(PLAN + UNTRUSTED_NOTICE, data_block(payload), ProjectPlan)
        if plan.keputusan == "tanya_ulang" and not may_ask:
            plan = plan.model_copy(update={"keputusan": "lanjut", "pertanyaan": ""})
        return plan

    def present(self, state: dict, ctx: Context) -> Presentation:
        strategy = state.get("strategi") or {}
        payload = {"profil": state["profil"],
                   "strategi": {"positioning": strategy.get("positioning"), "karakter": strategy.get("karakter"),
                                "tagline": strategy.get("tagline")},
                   "konsep": concept_summaries(state), "sisa_revisi": remaining_revisions(state)}
        clause, images = sight(state, ctx)
        result = ctx.llm.json(PRESENT + clause + PRESENT_FORMAT + UNTRUSTED_NOTICE, data_block(payload), Presentation, images=images)
        known = {item["id"] for item in state["konsep"]}
        return result if result.rekomendasi in known else result.model_copy(update={"rekomendasi": None})

    def route(self, state: dict, ctx: Context, message: str) -> GateRoute:
        thread = (state.get("orkestrator") or {}).get("pesan", [])[-6:]
        payload = {"pesan_klien": message, "konsep": concept_summaries(state), "konsep_terpilih": state.get("konsep_terpilih"),
                   "sisa_revisi": remaining_revisions(state),
                   "percakapan_terakhir": [{"dari": item["dari"], "isi": item["isi"]} for item in thread]}
        clause, images = sight(state, ctx)
        raw = ctx.llm.json(ROUTE + clause + ROUTE_FORMAT + UNTRUSTED_NOTICE, data_block(payload), GateRoute, images=images)
        return self._checked(state, raw, message)

    def deliver(self, state: dict, ctx: Context) -> Delivery:
        concept = next((item for item in state["konsep"] if item["id"] == state["konsep_terpilih"]), None)
        payload = {
            "profil": state["profil"], "tagline": ((state.get("strategi") or {}).get("tagline") or [""])[0],
            "konsep_terpilih": concept_summaries({**state, "konsep": [concept]})[0] if concept else None,
            "isi_paket": {"berkas_ekspor": len((state.get("ekspor") or {}).get("berkas", [])),
                          "mockup": [item["judul"] for item in state.get("mockup") or []],
                          "halaman_panduan": (state.get("panduan") or {}).get("halaman")},
            "tautan_pdki": (state.get("panduan") or {}).get("pdki_url"),
        }
        return ctx.llm.json(DELIVER + UNTRUSTED_NOTICE, data_block(payload), Delivery)

    @staticmethod
    def _checked(state: dict, raw: GateRoute, message: str) -> GateRoute:
        """Tindakan usulan model hanya dijalankan bila sah: konsep harus ada dan kuota revisi harus tersisa."""
        known = {item["id"] for item in state["konsep"]}
        chosen = state.get("konsep_terpilih")
        concept = raw.konsep if raw.konsep in known else None
        if raw.tindakan == "revisi" and concept is None and chosen in known:
            concept = chosen
        if raw.tindakan in {"pilih", "revisi"} and concept is None:
            return GateRoute(tindakan="jawab", balasan="Konsep mana yang Anda maksud? Sebutkan nomornya (k1 sampai k4) atau gayanya.")
        if raw.tindakan == "revisi":
            feedback = clean(raw.umpan_balik or message, 300)
            if remaining_revisions(state) <= 0:
                return GateRoute(tindakan="jawab", balasan=(
                    f"Batas {state['revisi']['batas']} putaran revisi sudah tercapai, jadi saya tidak dapat merevisi lagi. "
                    "Silakan pilih salah satu konsep."))
            if len(feedback) < 3:
                return GateRoute(tindakan="jawab", balasan="Boleh jelaskan perubahan yang Anda inginkan pada konsep itu?")
            return raw.model_copy(update={"konsep": concept, "umpan_balik": feedback})
        if raw.tindakan == "pilih":
            return raw.model_copy(update={"konsep": concept, "umpan_balik": ""})
        return raw.model_copy(update={"konsep": None, "umpan_balik": ""})
