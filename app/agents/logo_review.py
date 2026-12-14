from app.agents.base import Context, UNTRUSTED_NOTICE, brand_name, data_block
from app.models import LogoReview


# Logo dengan skor sampai batas ini dianggap perlu diperbaiki.
FLAW_SCORE = 6
SYSTEM = (
    "Anda Art Director yang meninjau logo vektor untuk UMKM Indonesia. Lihat gambar logo terlampir lalu nilai dengan jujur dan teliti. "
    "Periksa: (1) apakah simbol benar-benar menggambarkan arah_desain (dan subjek bila ada) serta bidang usaha, bukan bentuk acak; (2) apakah bentuknya rapi: "
    "tidak ada bagian yang bertumpuk aneh, terpotong, melayang, atau tidak jelas, dan masih terbaca sebagai gambar yang dimaksud bila "
    "diperkecil; (3) apakah teks logo terbaca dan ejaannya sama dengan nama_usaha; (4) apakah kontras warnanya cukup. "
    "skor 1 sampai 10: 9-10 sangat baik, 7-8 baik dengan cacat kecil, 5-6 cukup tetapi ada masalah nyata, di bawah 5 buruk. "
    "sesuai_arahan bernilai true bila simbol dikenali sesuai arah_desain; rapi bernilai true bila tidak ada bentuk yang janggal atau "
    "berantakan. masalah berisi paling banyak 3 kalimat pendek tentang masalah nyata (kosong bila tidak ada). saran berisi instruksi "
    "perbaikan simbol yang konkret dalam satu atau dua kalimat (kosong bila tidak perlu). "
    "Keluarkan JSON {\"skor\": 1 sampai 10, \"sesuai_arahan\": true atau false, \"rapi\": true atau false, \"masalah\": [\"...\"], "
    "\"saran\": \"...\"}. " + UNTRUSTED_NOTICE
)


class LogoReviewer:
    """Art Director berbasis model bahasa: melihat gambar logo yang sudah digambar, menilainya, dan memberi saran perbaikan simbol."""

    def review(self, state: dict, ctx: Context, direction: dict, image: bytes, recipe: dict | None = None) -> LogoReview:
        profile = state["profil"]
        brief = {"nama_usaha": brand_name(state), "bidang": profile["bidang"], "produk": profile["produk"],
                 "gaya": direction["id"], "arah_desain": direction["deskripsi"]}
        if recipe:
            # Simbol dinilai terhadap objek yang direncanakan untuk konsep ini, bukan terhadap gambaran umum arah desainnya.
            brief["arah_desain"] = recipe["gagasan"]
            brief["subjek"] = recipe["subjek"]
        return ctx.llm.json(SYSTEM, data_block(brief), LogoReview, images=[image])

    @staticmethod
    def needs_work(review: LogoReview) -> bool:
        return review.skor <= FLAW_SCORE or not review.sesuai_arahan or not review.rapi

    @staticmethod
    def better(before: LogoReview, after: LogoReview) -> bool:
        """Hasil gambar ulang dipakai hanya bila tinjauan menilainya lebih baik, agar perbaikan tidak pernah memperburuk logo."""
        if after.skor != before.skor:
            return after.skor > before.skor
        return after.sesuai_arahan and after.rapi and not (before.sesuai_arahan and before.rapi)
