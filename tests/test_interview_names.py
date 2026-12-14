"""Uji nama usaha pada wawancara: klien bebas menulis nama sendiri atau meminta saran nama (berskrip maupun dengan model bahasa)."""
import copy

import pytest

from app.agents.interview import (
    ASK, DEFER_LEAD, MAX_TURNS, NAME_UNSURE, InterviewAgent, asks_more, asks_suggestion, grounded, lacks_name, name_intent, resolve_choice,
    strip_name_prefix, suggestion_text)
from app.agents.naming import MAX_ROUNDS, SUGGEST_COUNT
from app.agents.orchestrator import Orchestrator
from app.models import AgentError, InterviewTurn
from tests.helpers import ANSWERS, data_of, fake_model_context, interview_reply, plain

DATA = {"bidang": "kedai kopi", "produk": "kopi susu", "target_pasar": "mahasiswa", "gaya": ["minimalis"], "warna_dihindari": []}
OFFERED = ["Seduh Pagi", "Kopi Tuntas", "Ruang Seduh", "Kedai Senja", "Teguk Rasa"]
OTHER_NAMES = ["Rumah Aroma", "Sudut Rasa", "Tenang Seduh", "Kopi Larik", "Warung Embun"]


def start():
    agent, state = InterviewAgent(), {}
    agent.start(state)
    return agent, state


def say(agent, state, *messages, ctx=None):
    for message in messages:
        agent.answer(state, message, ctx)
    return state["wawancara"]


def at_suggestions(first="belum punya"):
    """Wawancara berskrip yang sudah sampai pada usulan nama putaran pertama."""
    agent, state = start()
    interview = say(agent, state, first, *ANSWERS[1:])
    return agent, state, interview


# ---------- pengenal maksud klien ----------
@pytest.mark.parametrize("text", [
    "belum punya", "Belum ada", "belum punya nama", "beri saran nama", "saran nama dong", "carikan nama", "tolong carikan nama dong",
    "bantu cari nama", "nama apa ya yang bagus", "kasih ide nama brand", "saran", "tolong", "bingung nama", "rekomendasi nama merek",
    "gak punya nama", "minta saran nama usaha", "Belum punya nama, tolong beri saran nama"])
def test_klien_tanpa_nama_atau_minta_saran_dikenali(text):
    assert name_intent(text, []) == ("saran", None)


@pytest.mark.parametrize("text", [
    "Kopi Senja", "Belum Tentu Kopi", "Tak Biasa Coffee", "Tidak Sama Studio", "Gak Ada Obat", "Usaha Maju Jaya", "Bantu Warga",
    "Saran Kopi", "Nama Baik Coffee", "Toko Ibu", "Brand Lokal", "Cari Rasa", "Tolong Menolong Laundry", "Kopi Sejuta Ide"])
def test_nama_literal_tidak_dianggap_permintaan_saran(text):
    kind, value = name_intent(text, [])
    assert kind == "nama" and value == text
    assert not lacks_name(text) and not asks_suggestion(text)


@pytest.mark.parametrize("text,expected", [
    ("Nama usaha saya Kopi Senja", "Kopi Senja"), ("nama saya adalah Laut Biru", "Laut Biru"), ("namanya Seduh Pagi", "Seduh Pagi"),
    ("Nama brand kami Warung Embun", "Warung Embun"), ("saya pilih Teguk Rasa", "Teguk Rasa"), ('"Kopi Senja"', "Kopi Senja"),
    ("nama usaha adalah Toko Baik", "Toko Baik"), ("Kopi Senja", "Kopi Senja"), ("Nama Baik Coffee", "Nama Baik Coffee"),
    ("Usaha Maju Jaya", "Usaha Maju Jaya"), ("bernama Laut Biru", "Laut Biru")])
def test_awalan_nama_saya_dibuang_tetapi_bagian_nama_asli_tidak(text, expected):
    assert strip_name_prefix(text) == expected


@pytest.mark.parametrize("text,kind,name", [
    ("2", "pilih", "Kopi Tuntas"), ("nomor 3", "pilih", "Ruang Seduh"), ("yang kedua", "pilih", "Kopi Tuntas"), ("pertama", "pilih", "Seduh Pagi"),
    ("terakhir", "pilih", "Teguk Rasa"), ("pilih nomor 5", "pilih", "Teguk Rasa"), ("Seduh Pagi", "pilih", "Seduh Pagi"),
    ("seduh pagi", "pilih", "Seduh Pagi"), ("SEDUH PAGI", "pilih", "Seduh Pagi"), ("saya pilih Ruang Seduh", "pilih", "Ruang Seduh"),
    ("kedai senja", "pilih", "Kedai Senja"), ("aku mau yang keempat", "pilih", "Kedai Senja"),
    ("Kopi Senja Raya", "nama", "Kopi Senja Raya"), ("Kedai Senja Baru", "nama", "Kedai Senja Baru"), ("Toko 5", "nama", "Toko 5"),
    ("Rumah Senja", "nama", "Rumah Senja"), ("9", "nomor", None), ("nomor 0", "nomor", None), ("yang keenam", "nomor", None),
    ("saran lain", "lagi", None), ("yang lain dong", "lagi", None), ("tidak suka", "lagi", None), ("belum suka, ganti", "lagi", None),
    ("belum punya", "lagi", None), ("carikan nama lain", "lagi", None), ("beri saran nama", "lagi", None), ("ganti dong", "lagi", None),
    ("Beri saya saran nama lain", "lagi", None)])
def test_maksud_klien_saat_usulan_nama_ditampilkan(text, kind, name):
    assert name_intent(text, OFFERED) == (kind, name)


def test_perujukan_pilihan_dan_permintaan_usulan_lain_berdiri_sendiri():
    assert resolve_choice("nomor 2", OFFERED) == ("Kopi Tuntas", True) and resolve_choice("Rumah Senja", OFFERED) == (None, False)
    assert resolve_choice("7", OFFERED) == (None, True) and resolve_choice("terakhir", []) == (None, True)
    assert asks_more("saran lain") and asks_more("tidak suka") and not asks_more("Kopi Senja") and not asks_more("")
    assert asks_suggestion("saran nama") and not asks_suggestion("") and not asks_suggestion("Kopi Senja")


def test_nama_dari_model_hanya_sah_bila_disebut_klien_atau_dipilih_dari_usulan():
    assert grounded("Laut Biru", "nama saya laut biru", None)
    assert grounded("Café Senja", "nama saya cafe senja", None)
    assert not grounded("Café Senja", "kafe senja", None)
    assert grounded("Seduh Pagi", "yang pertama", "Seduh Pagi") and not grounded("Seduh Pagi", "yang pertama", None)
    assert not grounded("Laut Biru", "kopi susu", "Seduh Pagi")


# ---------- wawancara berskrip ----------
def test_nama_ditunda_lalu_diusulkan_setelah_bidang_dan_produk_diketahui():
    agent, state = start()
    interview = say(agent, state, "belum punya")
    assert interview["indeks"] == 0 and interview["cari_nama"] is True and agent.next_field(interview) == "bidang"
    assert interview["riwayat"][-1]["teks"] == DEFER_LEAD + ASK["bidang"]
    say(agent, state, ANSWERS[1])
    assert not interview["selesai"] and "saran_nama" not in interview and interview["indeks"] == 1
    assert agent.next_field(interview) == "produk" and interview["riwayat"][-1]["teks"] == ASK["produk"]
    say(agent, state, ANSWERS[2])
    names = interview["saran_nama"]
    assert not interview["selesai"] and state.get("profil") is None and agent.next_field(interview) == "nama_usaha"
    assert len(names) == SUGGEST_COUNT == 5 and interview["saran_pernah"] == names and interview["putaran_saran"] == 1
    reply = interview["riwayat"][-1]["teks"]
    assert reply == suggestion_text(names, 1) and all(f"{number}. {name}" in reply for number, name in enumerate(names, 1))
    assert "PDKI" in reply and "saran lain" in reply and "usulan terakhir" not in reply


def test_klien_minta_saran_lewat_satu_pesan_lengkap_langsung_mendapat_usulan_dan_memilih():
    agent, state = start()
    interview = say(agent, state, "belum punya nama, kedai kopi, jual kopi susu untuk mahasiswa")
    names = list(interview["saran_nama"])
    assert len(names) == 5 and interview["putaran_saran"] == 1 and interview["indeks"] == 2 and not interview["selesai"]
    say(agent, state, names[3])
    assert interview["selesai"] and plain(state["profil"]) == {
        "nama_usaha": names[3], "bidang": "kedai kopi", "produk": "kopi susu", "target_pasar": "mahasiswa", "gaya": [], "warna_dihindari": []}


@pytest.mark.parametrize("choice,index", [("1", 0), ("nomor 3", 2), ("yang kelima", 4), ("terakhir", 4)])
def test_klien_memilih_usulan_lewat_nomor_atau_urutan(choice, index):
    agent, state, interview = at_suggestions()
    names = list(interview["saran_nama"])
    say(agent, state, choice)
    assert interview["selesai"] and state["profil"]["nama_usaha"] == names[index] and interview["saran_nama"] == []
    assert interview["jawaban"]["nama_usaha"] == names[index] and "Ringkasannya" in interview["riwayat"][-1]["teks"]
    assert state["profil"]["bidang"] == "kedai kopi"


def test_klien_memilih_usulan_lewat_nama_dengan_huruf_apa_pun():
    agent, state, interview = at_suggestions()
    name = interview["saran_nama"][3]
    say(agent, state, f"saya pilih {name.upper()}")
    assert interview["selesai"] and state["profil"]["nama_usaha"] == name


def test_klien_menulis_nama_sendiri_saat_usulan_ditampilkan():
    agent, state, interview = at_suggestions("beri saran nama")
    say(agent, state, "Warung Embun Pagi")
    assert interview["selesai"] and state["profil"]["nama_usaha"] == "Warung Embun Pagi" and interview["saran_nama"] == []


def test_nomor_yang_tidak_ada_ditolak_dan_keadaan_tidak_berubah():
    agent, state, interview = at_suggestions()
    before = copy.deepcopy(interview)
    with pytest.raises(AgentError) as error:
        agent.answer(state, "9")
    assert error.value.code == 422 and "Nomor itu tidak ada pada usulan" in str(error.value) and "1 sampai 5" in str(error.value)
    assert interview == before and not interview["selesai"]
    say(agent, state, "2")
    assert interview["selesai"] and state["profil"]["nama_usaha"] == before["saran_nama"][1]


def test_nama_tidak_valid_saat_usulan_ditampilkan_ditolak_dan_usulan_tetap():
    agent, state, interview = at_suggestions()
    names = list(interview["saran_nama"])
    for bad in ("<script>alert(1)</script>", "Kopi @ Senja", "K", "Kopi " * 12):
        with pytest.raises(AgentError) as error:
            agent.answer(state, bad)
        assert str(error.value).startswith("Nama usaha")
    assert interview["saran_nama"] == names and not interview["selesai"] and interview["putaran_saran"] == 1


def test_saran_lain_memberi_usulan_baru_hingga_batas_putaran():
    agent, state, interview = at_suggestions()
    rounds = [list(interview["saran_nama"])]
    for number in range(2, MAX_ROUNDS + 1):
        say(agent, state, "saran lain")
        rounds.append(list(interview["saran_nama"]))
        assert interview["putaran_saran"] == number and interview["riwayat"][-1]["teks"] == suggestion_text(rounds[-1], number)
    flat = [name.casefold() for names in rounds for name in names]
    assert len(flat) == len(set(flat)) == MAX_ROUNDS * SUGGEST_COUNT
    assert "usulan terakhir" in interview["riwayat"][-1]["teks"] and "saran lain" not in interview["riwayat"][-1]["teks"]
    # Setelah putaran terakhir tidak ada usulan baru: klien diarahkan memilih salah satu usulan terakhir atau menulis namanya.
    say(agent, state, "saran lain")
    assert interview["putaran_saran"] == MAX_ROUNDS and interview["saran_nama"] == rounds[-1]
    closing = interview["riwayat"][-1]["teks"]
    assert f"sudah {MAX_ROUNDS} putaran" in closing and all(name in closing for name in rounds[-1])
    say(agent, state, "belum punya")
    assert interview["putaran_saran"] == MAX_ROUNDS and not interview["selesai"]
    say(agent, state, "Zenith Studio Kopi")
    assert interview["selesai"] and state["profil"]["nama_usaha"] == "Zenith Studio Kopi"


def test_pesan_batas_usulan_menyebut_jumlah_putaran_sebenarnya_bila_ai_sudah_melampaui_batas_aturan():
    agent, state = start()
    interview = state["wawancara"]
    interview.update(saran_nama=OFFERED, saran_pernah=OFFERED, putaran_saran=5, cari_nama=True, jawaban=dict(DATA), mode="naskah")
    say(agent, state, "saran lain")
    closing = interview["riwayat"][-1]["teks"]
    assert "sudah 5 putaran" in closing and all(name in closing for name in OFFERED) and interview["putaran_saran"] == 5
    say(agent, state, "Rumah Senja")
    assert interview["selesai"] and state["profil"]["nama_usaha"] == "Rumah Senja"


def test_klien_tidak_suka_usulan_dengan_kalimat_lain_juga_meminta_usulan_baru():
    agent, state, interview = at_suggestions()
    first = list(interview["saran_nama"])
    say(agent, state, "tidak suka")
    assert interview["putaran_saran"] == 2 and not set(interview["saran_nama"]) & set(first)
    say(agent, state, "belum punya")
    assert interview["putaran_saran"] == 3 and len(interview["saran_pernah"]) == 15


@pytest.mark.parametrize("typed,expected", [
    ("Nama usaha saya Kopi Senja", "Kopi Senja"), ("namanya Kopi Senja", "Kopi Senja"), ("Kopi Senja", "Kopi Senja"),
    ("  Kopi   Senja  ", "Kopi Senja"), ("kopi senja", "kopi senja")])
def test_nama_sendiri_pada_pertanyaan_pertama_diterima_dengan_atau_tanpa_awalan(typed, expected):
    agent, state = start()
    interview = say(agent, state, typed)
    assert interview["jawaban"] == {"nama_usaha": expected} and interview["indeks"] == 1
    assert interview["riwayat"][-1]["teks"] == ASK["bidang"] and "cari_nama" not in interview


def test_nama_tertulis_lebih_dulu_tetap_menjadi_pertanyaan_pertama_tanpa_usulan():
    agent, state = start()
    interview = say(agent, state, *ANSWERS)
    assert interview["selesai"] and not interview["saran_nama"] and "saran_pernah" not in interview and "putaran_saran" not in interview


def test_pertanyaan_pembuka_mengundang_klien_yang_belum_punya_nama():
    text = ASK["nama_usaha"]
    assert "belum punya" in text and "usulkan" in text and "nama usaha" in text.lower() and "satu pesan" in text


# ---------- orkestrator ----------
def test_orchestrator_mencatat_peristiwa_saran_nama_pada_setiap_putaran(settings):
    orch = Orchestrator(settings)
    pid = orch.create()["id"]
    for answer in ["belum punya", *ANSWERS[1:]]:
        orch.chat(pid, answer)
    orch.chat(pid, "saran lain")
    events = [item for item in orch.db.events(pid) if item["peristiwa"] == "saran_nama"]
    assert [item["rincian"] for item in events] == [{"jumlah": 5, "putaran": 1}, {"jumlah": 5, "putaran": 2}]
    assert {item["agent"] for item in events} == {"interview_agent"}
    shown = orch.view(orch.get(pid))["wawancara"]
    assert shown["berikutnya"] == "nama_usaha" and len(shown["saran_nama"]) == 5 and "jawaban" not in shown
    state = orch.chat(pid, "1")
    assert state["status"] == "memilih_konsep" and state["profil"]["nama_usaha"] in shown["saran_pernah"]


def test_proyek_dengan_nama_sendiri_tidak_mencatat_peristiwa_saran(settings):
    orch = Orchestrator(settings)
    pid = orch.create()["id"]
    for answer in ANSWERS:
        orch.chat(pid, answer)
    assert not [item for item in orch.db.events(pid) if item["peristiwa"] == "saran_nama"]


# ---------- dengan model bahasa ----------
def turn(profile=None, reply="Baik, saya catat ya.", done=False, names=None):
    return {"profil": profile or {}, "balasan": reply, "selesai": done, "saran_nama": names or []}


def model(settings, database, assets, *replies, calls=None):
    """Model tiruan yang menjawab berurutan sesuai `replies`; setelah habis memakai pewawancara tiruan bawaan."""
    queue = list(replies)

    def answer(system, user):
        return queue.pop(0) if queue else interview_reply(user)

    return fake_model_context(settings, database, assets, answer, calls)


def test_model_menunda_nama_mengusulkan_lalu_klien_memilih_lewat_nomor(settings, database, assets):
    calls = []
    ctx = model(settings, database, assets,
                turn(reply="Tidak masalah, nama kita carikan nanti. Usaha Anda bergerak di bidang apa?"),
                turn(DATA, "Ini lima usulan nama untuk Anda, silakan pilih.", names=OFFERED),
                turn({**DATA, "nama_usaha": "Kopi Tuntas"}, "Kopi Tuntas terpilih. Profil sudah lengkap dan saya teruskan ke tim.", done=True),
                calls=calls)
    agent, state = start()
    interview = say(agent, state, "belum punya nama, tolong dicarikan", ctx=ctx)
    assert interview["jawaban"] == {} and interview["cari_nama"] is True and interview["riwayat"][-1]["teks"].startswith("Tidak masalah")
    first = data_of(calls[0][1])
    assert first["klien_minta_saran_nama"] is True and "saran_nama_saat_ini" not in first and "saran_nama_sebelumnya" not in first
    interview = say(agent, state, "kedai kopi, kopi susu, mahasiswa, minimalis, tidak ada", ctx=ctx)
    assert "klien_minta_saran_nama" not in data_of(calls[1][1])
    assert interview["saran_nama"] == OFFERED and interview["saran_pernah"] == OFFERED and interview["putaran_saran"] == 1
    assert "nama_usaha" not in interview["jawaban"] and agent.next_field(interview) == "nama_usaha" and not interview["selesai"]
    interview = say(agent, state, "2", ctx=ctx)
    payload = data_of(calls[2][1])
    assert payload["pilihan_klien_dari_saran"] == "Kopi Tuntas" and payload["saran_nama_saat_ini"] == OFFERED
    assert payload["saran_nama_sebelumnya"] == OFFERED and "klien_minta_saran_nama" not in payload
    assert interview["selesai"] and state["profil"]["nama_usaha"] == "Kopi Tuntas" and interview["saran_nama"] == []


def test_nomor_yang_tidak_ada_tidak_diteruskan_ke_model_dan_tidak_memakai_giliran(settings, database, assets):
    calls = []
    ctx = model(settings, database, assets, calls=calls)
    agent, state = start()
    interview = state["wawancara"]
    interview.update(saran_nama=OFFERED, saran_pernah=OFFERED, putaran_saran=1, cari_nama=True, jawaban=dict(DATA))
    say(agent, state, "9", ctx=ctx)
    assert calls == [] and interview.get("giliran", 0) == 0 and interview["saran_nama"] == OFFERED
    assert interview["riwayat"][-2] == {"peran": "pengguna", "teks": "9"}
    assert interview["riwayat"][-1]["teks"].startswith("Nomor itu tidak ada pada usulan") and "nama_usaha" not in interview["jawaban"]


def test_nama_yang_dikarang_model_dan_tidak_disebut_klien_ditolak(settings, database, assets):
    ctx = model(settings, database, assets, turn({"nama_usaha": "Nama Karangan"}, "Baik, saya catat."))
    agent, state = start()
    interview = say(agent, state, "usaha saya jual kopi", ctx=ctx)
    assert "nama_usaha" not in interview["jawaban"] and interview["riwayat"][-1]["teks"] == NAME_UNSURE


def test_nama_yang_dikarang_model_diabaikan_diam_diam_saat_model_sedang_mengusulkan(settings, database, assets):
    ctx = model(settings, database, assets, turn({**DATA, "nama_usaha": "Nama Karangan"}, "Ini beberapa usulan nama untuk Anda.", names=OFFERED))
    agent, state = start()
    interview = say(agent, state, "belum punya nama, usaha kedai kopi", ctx=ctx)
    assert "nama_usaha" not in interview["jawaban"] and interview["saran_nama"] == OFFERED
    assert interview["riwayat"][-1]["teks"] == "Ini beberapa usulan nama untuk Anda."


def test_usulan_tidak_boleh_dipakai_sebagai_nama_tanpa_persetujuan_klien(settings, database, assets):
    ctx = model(settings, database, assets, turn({**DATA, "nama_usaha": "Seduh Pagi"}, "Baik, kita pakai Seduh Pagi.", done=True))
    agent, state = start()
    interview = state["wawancara"]
    interview.update(saran_nama=OFFERED, saran_pernah=OFFERED, putaran_saran=1, cari_nama=True, jawaban={})
    say(agent, state, "hmm boleh juga, saya pikir dulu", ctx=ctx)
    assert "nama_usaha" not in interview["jawaban"] and not interview["selesai"] and interview["riwayat"][-1]["teks"] == NAME_UNSURE


def test_klien_menulis_nama_sendiri_saat_usulan_ditampilkan_diterima_model(settings, database, assets):
    calls = []
    ctx = model(settings, database, assets, turn({**DATA, "nama_usaha": "Rumah Senja"}, "Rumah Senja tercatat. Profil lengkap dan diteruskan ke tim.", done=True),
                calls=calls)
    agent, state = start()
    interview = state["wawancara"]
    interview.update(saran_nama=OFFERED, saran_pernah=OFFERED, putaran_saran=1, cari_nama=True, jawaban=dict(DATA))
    say(agent, state, "Rumah Senja", ctx=ctx)
    payload = data_of(calls[0][1])
    assert "pilihan_klien_dari_saran" not in payload and payload["saran_nama_saat_ini"] == OFFERED
    assert interview["selesai"] and state["profil"]["nama_usaha"] == "Rumah Senja"


def test_saran_lain_dengan_model_memberi_putaran_baru_tanpa_mengulang_nama_lama(settings, database, assets):
    calls = []
    repeated = [OFFERED[0], *OTHER_NAMES[:4]]
    ctx = model(settings, database, assets, turn(DATA, "Ini usulan pertama.", names=OFFERED), turn({}, "Ini usulan baru untuk Anda.", names=repeated),
                calls=calls)
    agent, state = start()
    say(agent, state, "belum punya nama, usaha kedai kopi", ctx=ctx)
    interview = say(agent, state, "saran lain", ctx=ctx)
    payload = data_of(calls[1][1])
    assert payload["klien_minta_saran_nama"] is True and payload["saran_nama_sebelumnya"] == OFFERED and payload["saran_nama_saat_ini"] == OFFERED
    assert interview["saran_nama"] == OTHER_NAMES[:4] and interview["saran_pernah"] == OFFERED + OTHER_NAMES[:4]
    assert interview["putaran_saran"] == 2 and interview["riwayat"][-1]["teks"] == "Ini usulan baru untuk Anda."


def test_usulan_nama_dari_model_difilter_oleh_kode():
    names = ["Seduh Pagi", "日本", "<b>x</b>", "seduh pagi", 5, None, "Kopi Tuntas", "a" * 41, "Ruang Seduh", "Kedai Senja", "Teguk Rasa", "Rumah Aroma",
             "Sudut Rasa"]
    parsed = InterviewTurn.model_validate({"balasan": "Ini usulannya.", "saran_nama": names})
    assert parsed.saran_nama == ["Seduh Pagi", "Kopi Tuntas", "Ruang Seduh", "Kedai Senja", "Teguk Rasa", "Rumah Aroma"]
    assert InterviewTurn.model_validate({"balasan": "Baik, ya.", "saran_nama": "bukan daftar"}).saran_nama == []
    assert InterviewTurn.model_validate({"balasan": "Baik, ya."}).saran_nama == []


def test_klien_tanpa_nama_pada_wawancara_model_tetap_selesai_saat_giliran_habis(settings, database, assets):
    calls = []
    ctx = model(settings, database, assets, turn(DATA, "Beberapa usulan nama untuk Anda.", names=OFFERED), calls=calls)
    agent, state = start()
    interview = state["wawancara"]
    interview["giliran"] = MAX_TURNS - 1
    say(agent, state, "belum punya nama, usaha kedai kopi", ctx=ctx)
    # Giliran habis: pertanyaan nama berikutnya baku (usulan berskrip putaran kedua) dan model tidak dipanggil lagi.
    shown = interview["saran_nama"]
    assert interview["mode"] == "naskah" and not interview["selesai"] and interview["putaran_saran"] == 2
    assert len(shown) == 5 and not set(shown) & set(OFFERED) and interview["riwayat"][-1]["teks"] == suggestion_text(shown, 2)
    say(agent, state, "3", ctx=ctx)
    assert interview["selesai"] and state["profil"]["nama_usaha"] == shown[2] and len(calls) == 1
