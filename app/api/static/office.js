"use strict";
/* Alur kerja: status tiap langkah dibaca dari status proyek, dan aktivitasnya dari jejak peristiwa.
   Dependensi diberikan oleh app.js melalui Office.init(). */
window.Office = (() => {
  const ORDER = ["orchestrator", "interview", "strategist", "logo_designer", "export", "mockup", "guideline", "verifikasi"];
  const AGENTS = {
    orchestrator: { kind: "agent", name: "Orchestrator", full: "Orchestrator Agent", icon: "users",
      tugas: "Menerima permintaan klien dan membuka proyek, membagi tugas ke agent dan modul sesuai urutan, memutuskan langkah berikutnya, menyimpan data proyek, menjaga batas pemakaian, dan mengirim paket brand ke klien.",
      keluaran: "Data proyek brand (JSON) dan paket brand akhir." },
    interview: { kind: "manusia", name: "Konsultan", full: "Konsultan (wawancara langsung)", icon: "chat",
      tugas: "Dikerjakan langsung oleh konsultan: mewawancarai klien secara langsung, tatap muka atau online, lalu mencatat nama usaha, bidang, produk, target pasar, gaya, dan warna yang dihindari di Studio sebagai profil brand.",
      keluaran: "Profil brand dari hasil wawancara langsung." },
    strategist: { kind: "agent", name: "Brand Strategist", full: "Brand Strategist Agent", icon: "compass",
      tugas: "Menyusun positioning dan karakter brand, 3 pilihan tagline, gaya bahasa, 4 arah desain logo, palet 5 warna, dan 2 font.",
      keluaran: "Strategi brand, 4 arah desain, palet, dan font." },
    logo_designer: { kind: "agent", name: "Logo Designer", full: "Logo Designer Agent", icon: "image",
      tugas: "Membuat 4 konsep logo, versi ikon saja dan hitam-putih, menangani revisi klien (maksimal 3 kali), serta mengecek ejaan dan keterbacaan logo.",
      keluaran: "4 konsep logo, varian ikon dan hitam-putih, serta laporan pemeriksaan." },
    export: { kind: "modul", name: "Export", full: "Modul Export", icon: "download",
      tugas: "Modul otomatis: mengubah logo ke PNG, SVG, favicon, dan foto profil media sosial.",
      keluaran: "PNG transparan, SVG, favicon, dan foto profil." },
    mockup: { kind: "modul", name: "Mockup", full: "Modul Mockup", icon: "layers",
      tugas: "Modul otomatis: memilih media sesuai jenis usaha (mis. kotak kue dan tas belanja untuk usaha makanan, cup untuk kedai minuman, neon box untuk usaha jasa), lalu merender logo secara realistis di atasnya, ditambah postingan Instagram di ponsel dan kartu nama.",
      keluaran: "4 mockup." },
    guideline: { kind: "modul", name: "Guideline", full: "Modul Guideline", icon: "doc",
      tugas: "Modul otomatis: menyusun Brand Guideline dan menyertakan tautan ke PDKI untuk cek merek.",
      keluaran: "Brand Guideline (PDF) dengan tautan PDKI." },
    verifikasi: { kind: "modul", main: true, name: "Verifikasi Brand", full: "Verifikasi Brand", icon: "shield",
      tugas: "Menelusuri arsip web, profil publik TikTok, dan domain untuk mencari petunjuk pemakaian nama. Agen juga memeriksa daya pembeda, kemiripan merek, serta hasil kerja studio, lalu menyusun laporan PDF.",
      keluaran: "Status lulus, lulus dengan catatan, atau perlu perbaikan, beserta laporan PDF untuk klien." },
  };
  const KIND_LABEL = { agent: "Agent", manusia: "Konsultan", modul: "Modul" };
  const KIND_BADGE = { agent: "Agent", manusia: "Konsultan", modul: "Modul otomatis" };
  const AGENT_KEY = {
    orchestrator: "orchestrator", interview_agent: "interview", konsultan: "interview", strategist_agent: "strategist", logo_designer_agent: "logo_designer",
    export_modul: "export", mockup_modul: "mockup", guideline_modul: "guideline",
  };
  const STATE_LABEL = { menunggu: "Menunggu giliran", berjalan: "Bekerja", selesai: "Selesai", gagal: "Gagal",
    dilewati: "Dilewati", "menunggu-anda": "Menunggu Anda", siaga: "Mengawasi" };
  const BADGE_TONE = { berjalan: "work", selesai: "ok", gagal: "bad", "menunggu-anda": "warn", siaga: "subtle", menunggu: "subtle", dilewati: "subtle" };
  const LEGEND = ["berjalan", "selesai", "menunggu-anda", "menunggu", "gagal"];
  const VERIFY_STATUS = { lulus: "lulus", lulus_dengan_catatan: "lulus dengan catatan", gagal: "perlu perbaikan" };
  const EVENT_TEXT = {
    proyek_dibuat: () => "membuka proyek baru",
    mulai: (e) => (e.tahap === "revisi" ? "mulai menerapkan revisi logo" : "mulai bekerja"),
    selesai: (e) => `menyelesaikan tugas${e.detik !== undefined ? ` dalam ${e.detik} dtk` : ""}`,
    gagal: (e) => (e.jenis === "Dihentikan" ? "dihentikan oleh konsultan" : `mengalami kegagalan (${e.jenis || "tidak diketahui"})`),
    profil_selesai: (e) => (e.cara ? `mencatat hasil wawancara ${e.cara === "online" ? "online" : "tatap muka"} sebagai profil brand`
      : "menyelesaikan wawancara dan menyusun profil brand"),
    konsep_dipilih: (e) => `konsep ${e.konsep} dipilih`,
    revisi_selesai: (e) => `revisi putaran ${e.putaran} selesai`,
    qc_dilanjutkan_pengguna: () => "pemeriksaan logo dilanjutkan atas keputusan pengguna",
    proyek_selesai: () => "paket brand dikirim ke klien",
    arahan_dibuat: () => "menilai profil klien dan memberi arahan ke tim",
    tanya_ulang: () => "menanyakan ulang sesuatu kepada klien",
    presentasi_konsep: (e) => `menyajikan konsep logo${e.rekomendasi ? `, merekomendasikan ${e.rekomendasi}` : ""}`,
    pesan_klien: (e) => `menafsirkan pesan klien (${e.tindakan || "jawab"})`,
    pesan_akhir: () => "menulis pesan penutup untuk klien",
    salinan_dibuat: () => "menulis teks Brand Guideline",
    tinjauan_logo: (e) => `meninjau logo ${e.konsep}: ${e.skor}/10${e.diulang ? `, diperbaiki dari ${e.skor_awal}/10` : ""}`,
    saran_nama: (e) => `mengusulkan ${e.jumlah} nama usaha kepada klien${e.putaran > 1 ? ` (putaran ${e.putaran})` : ""}`,
    rencana_konsep: (e) => `merancang empat konsep berbeda${(e.subjek || []).length ? `: ${e.subjek.join(", ")}` : ""}`,
    nama_diganti: (e) => `mengganti nama brand dari ${e.lama} menjadi ${e.baru}`,
    verifikasi_pendaftaran: (e) => ({ diajukan: "pendaftaran merek diajukan ke DJKI", terdaftar: "merek terdaftar di DJKI", ditolak: "permohonan merek ditolak DJKI" })[e.status] || "status pendaftaran dicatat",
    verifikasi_manual: (e) => `hasil cek manual ${String(e.kanal || "").replaceAll("_", " ")} dicatat`,
    verifikasi_selesai: (e) => `selesai dijalankan: ${VERIFY_STATUS[e.status] || e.status}${e.nama === "harus_ganti" ? ", nama harus diganti" : e.nama === "aman" ? ", nama aman didaftarkan" : ""}`,
    ai_selesai: (e) => (e.gagal ? `gagal saat ${e.tugas} (${e.detik} dtk)` : `berpikir: ${e.tugas} (${e.detik} dtk)`),
    serah_terima: (e) => `${e.jenis === "catatan" ? "memberi catatan ke" : "menyerahkan pekerjaan ke"} ${AGENTS[e.ke] ? AGENTS[e.ke].name : e.ke}: \u201c${e.isi}\u201d`,
    ulang_langkah: (e) => `meminta ${AGENTS[e.langkah] ? AGENTS[e.langkah].name : e.langkah} mengulang langkahnya`,
    henti_diminta: () => "meminta proses dihentikan",
    pantau_dibagikan: () => "membagikan tautan pantau ke klien",
    pantau_dicabut: () => "mencabut tautan pantau klien",
  };
  // Peristiwa yang tidak ditampilkan di daftar aktivitas: sudah terwakili peristiwa pasangannya, atau peninggalan versi berbayar.
  const QUIET_EVENTS = new Set(["ai_mulai", "verifikasi_dibayar", "paket_dibayar", "menunggu_pembayaran"]);
  const DONE_EVENTS = new Set(["selesai", "profil_selesai", "revisi_selesai"]);
  // Langkah yang dapat diulang dari kantor dan hasil yang menandai langkah itu pernah dijalankan.
  const RERUNNABLE = { strategist: "strategi", logo_designer: "konsep", export: "ekspor", mockup: "mockup", guideline: "panduan" };
  const AI_STEPS = new Set(["strategist", "logo_designer"]);
  const NOTE_TARGETS = new Set(["strategist", "logo_designer"]);
  const RERUN_WARNING = {
    strategist: "Mengulang Brand Strategist menyusun ulang strategi, palet, dan font, lalu membuat ulang empat konsep logo. Konsep terpilih dan paket brand akan dihapus.",
    logo_designer: "Mengulang Logo Designer membuat ulang empat konsep logo. Konsep terpilih dan paket brand akan dihapus.",
  };
  const TALK_MS = 9000, THOUGHT_MS = 12000, TYPE_CPS = 45;
  const PROJECT_STATUS = { wawancara: "Wawancara", memproses: "Diproses", memilih_konsep: "Memilih konsep", qc_gagal: "Pemeriksaan gagal",
    perlu_tindakan: "Perlu tindakan", selesai: "Selesai" };
  const VIEW_KEY = "kawanbrand.kantor2d";

  let d = null;
  let root = null, summary = null, userCard = null, detail = null, feed = null, live = null, replayButton = null, speedSelect = null;
  let boardCard = null, thinkCard = null, talkCard = null, statsCard = null, notifyButton = null, viewButton = null;
  const rows = {};
  let lastState = null, events = [], projectId = null, selected = null, lastSignature = "", previous = {};
  let replaying = false, replayToken = 0, replayFeed = [], replaySteps = null;
  let scene = null, sceneStage = null, sceneStatus = "idle", lastDisplay = null;
  // Waktu (performance.now) saat tiap peristiwa pertama kali diterima; peristiwa lama bernilai 0 sehingga tidak dianimasikan.
  let seenAt = [];
  let projects = [], office2d = null, use2d = false, ticker = 0, noteDrafts = {};

  // replaceChildren tanpa anak kosong (null/false), yang jika tidak akan tampil sebagai teks "null".
  const fill = (node, ...children) => node.replaceChildren(...children.flat().filter((child) => child !== null && child !== undefined && child !== false));
  const time = (iso) => new Date(iso).toLocaleTimeString("id-ID", { hour12: false });
  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms / Number(speedSelect.value)));
  // Peristiwa verifikasi dicatat atas nama konsultan, tetapi di alur kerja menjadi riwayat langkah Verifikasi Brand.
  const eventKey = (event) => (event.peristiwa.startsWith("verifikasi_") ? "verifikasi" : AGENT_KEY[event.agent] || null);
  const agentName = (event) => (eventKey(event) ? AGENTS[eventKey(event)].full : "Klien");

  function blankSteps() {
    const steps = {};
    ORDER.forEach((key, index) => { steps[key] = { no: index, status: key === "orchestrator" ? "siaga" : "menunggu", pesan: "" }; });
    return steps;
  }

  const waitingKey = (state) => (state ? { wawancara: "interview", memilih_konsep: "logo_designer", qc_gagal: "logo_designer" }[state.status] || null : null);
  const stepsNow = () => (replaying ? replaySteps : (lastState ? lastState.langkah : {}));

  // Verifikasi Brand bukan langkah backend; statusnya dibaca dari catatan verifikasi proyek.
  function verifyStep(state) {
    const v = state && state.verifikasi;
    if (!v || !v.tersedia) return { status: "menunggu", pesan: "Tersedia setelah wawancara disimpan." };
    if (v.pendaftaran) return { status: v.pendaftaran.status === "ditolak" ? "menunggu-anda" : "selesai",
      pesan: { diajukan: "Merek diajukan ke DJKI.", terdaftar: "Merek terdaftar di DJKI.", ditolak: "Ditolak DJKI: nama harus diganti." }[v.pendaftaran.status] };
    if (v.keputusan && v.keputusan.status === "harus_ganti") return { status: "menunggu-anda", pesan: "Nama sudah dipakai: beri tahu klien dan ganti nama." };
    if (v.hasil && !v.usang) return { status: "selesai", pesan: `Hasil: ${VERIFY_STATUS[v.hasil.status] || v.hasil.status}. Laporan PDF tersedia.` };
    if (v.hasil) return { status: "menunggu-anda", pesan: "Hasil perlu dijalankan ulang karena proyek berubah." };
    return { status: "menunggu-anda", pesan: "Siap. Jalankan agen verifikasi di Studio untuk menelusuri sumber publik." };
  }
  const stepOf = (key, steps) => (key === "verifikasi" && !replaying ? verifyStep(lastState) : steps[key] || { status: "menunggu", pesan: "" });

  function displayStates() {
    const steps = stepsNow();
    const waiting = replaying ? null : waitingKey(lastState);
    const running = ORDER.some((key) => key !== "orchestrator" && key !== waiting && steps[key] && steps[key].status === "berjalan");
    const working = running || (!replaying && !!lastState && lastState.status === "memproses");
    const result = {};
    for (const key of ORDER) {
      const step = stepOf(key, steps);
      let value = step.status;
      if (key === waiting) value = "menunggu-anda";
      if (key === "orchestrator") value = step.status === "selesai" ? "selesai" : working ? "berjalan" : "siaga";
      result[key] = value;
    }
    return result;
  }

  function noteFor(key, value, step) {
    if (key === "verifikasi") return step.pesan || STATE_LABEL[value];
    if (value === "berjalan") return key === "orchestrator" ? "Mengatur alur kerja" : (step.pesan || "Sedang bekerja...");
    if (value === "menunggu-anda") {
      if (lastState && lastState.status === "qc_gagal") return "Perlu keputusan Anda atas pemeriksaan logo";
      return { interview: "Menunggu hasil wawancara", logo_designer: "Menunggu Anda memilih konsep atau merevisi" }[key] || "Menunggu Anda";
    }
    if (value === "siaga") return "Siaga mengawasi alur";
    if (value === "menunggu") return "Menunggu giliran";
    return step.pesan || STATE_LABEL[value];
  }

  function userPrompt(state) {
    if (replaying) return { text: "Memutar ulang aktivitas proyek..." };
    if (!state) return { text: "Belum ada proyek. Mulai proyek baru agar prosesnya dapat berjalan.", action: "create", label: "Mulai proyek baru" };
    return {
      wawancara: { text: "Wawancarai klien secara langsung (tatap muka atau online), lalu isi hasilnya di Studio.", label: "Isi hasil wawancara" },
      memilih_konsep: { text: "Pilih satu konsep logo, atau minta revisi (maksimal 3 putaran).", label: "Pilih konsep" },
      qc_gagal: { text: "Pemeriksaan logo menemukan masalah. Revisi, pilih konsep lain, atau lanjutkan dengan risiko.", label: "Tinjau pemeriksaan" },
      perlu_tindakan: { text: "Satu langkah gagal. Buka Studio lalu klik Coba lagi.", label: "Buka Studio" },
      selesai: verifyStep(state).status === "menunggu-anda"
        ? { text: "Paket brand sudah lengkap. Langkah berikutnya: jalankan Verifikasi Brand, fitur utama untuk mengecek nama dan seluruh hasil kerja sebelum brand dipakai.", label: "Buka Verifikasi Brand", open: "verifikasi" }
        : { text: "Paket brand sudah lengkap dan siap diunduh.", label: "Buka paket brand" },
    }[state.status] || { text: "Proyek sedang diproses." };
  }

  function buildRow(key) {
    const h = d.h, meta = AGENTS[key];
    return h("button", { type: "button", class: "flow-step", "data-agent": key, "data-state": "menunggu", "data-keep": true, "aria-pressed": "false", onclick: () => select(key) },
      h("span", { class: "flow-dot", "aria-hidden": "true" }, d.icon(meta.icon, 18)),
      h("span", { class: "flow-main" },
        h("span", { class: "flow-title" }, h("strong", { text: meta.name }), h("span", { class: meta.main ? "flow-kind featured" : "flow-kind", text: meta.main ? "Fitur utama" : KIND_LABEL[meta.kind] })),
        h("span", { class: "flow-note" })),
      h("span", { class: "badge flow-status" }));
  }

  function mount(container) {
    if (root) {
      if (scene && !use2d) scene.resume();
      startTicker();
      return;
    }
    root = container;
    const h = d.h;
    speedSelect = h("select", { id: "office-speed", "aria-label": "Kecepatan putar ulang", "data-keep": true }, [1, 2, 4].map((v) => h("option", { value: String(v), text: `${v}x` })));
    replayButton = h("button", { type: "button", class: "small", "data-keep": true, onclick: () => { if (replaying) stopReplay(); else startReplay(); } });
    notifyButton = h("button", { type: "button", class: "small", "data-keep": true, onclick: async () => { await d.notifications.toggle(); syncToolbar(); } });
    viewButton = h("button", { type: "button", class: "small", "data-keep": true, onclick: () => setLightView(!use2d, true) });
    const legend = h("ul", { class: "legend", "aria-label": "Keterangan status" }, LEGEND.map((state) => h("li", { "data-state": state }, h("i"), STATE_LABEL[state])));
    const toolbar = h("div", { class: "office-toolbar" }, h("div", {}, h("h2", { text: "Kantor agent" }),
      h("p", { class: "muted", text: "Pantau dan kendalikan tim: lihat agent berpikir dan saling menyerahkan pekerjaan, hentikan proses, ulangi satu langkah, atau beri catatan ke agent. Pilih satu langkah untuk melihat tugas, hasil, kinerja, dan riwayatnya." })),
    h("div", { class: "toolbar-actions" }, legend, h("div", { class: "replay" }, notifyButton, viewButton, speedSelect, replayButton)));
    summary = h("div", { class: "flow-summary" });
    const flow = h("ol", { class: "flow", "aria-label": "Langkah proyek" });
    for (const key of ORDER) {
      rows[key] = buildRow(key);
      flow.append(h("li", { class: "flow-item" }, rows[key]));
    }
    userCard = h("section", { class: "office-card user-card", "aria-labelledby": "office-user-title" });
    boardCard = h("section", { class: "office-card board-card", "aria-labelledby": "office-board-title" });
    detail = h("section", { class: "office-card detail-card", "aria-labelledby": "office-detail-title" });
    feed = h("section", { class: "office-card feed-card", "aria-labelledby": "office-feed-title" });
    thinkCard = h("section", { class: "office-card think-card", "aria-labelledby": "office-think-title" });
    talkCard = h("section", { class: "office-card talk-card", "aria-labelledby": "office-talk-title" });
    statsCard = h("section", { class: "office-card stats-card", "aria-labelledby": "office-stats-title" });
    live = h("p", { class: "sr-only", role: "status", "aria-live": "polite" });
    sceneStage = h("div", { class: "scene-stage", tabindex: "0", role: "application", "data-keep": true,
      "aria-label": "Kantor virtual 3D dengan delapan ruangan. Pilih karakter dengan tombol 1 sampai 8 atau klik karakternya, jalan dengan tombol W A S D atau panah, tekan E untuk berinteraksi, atau klik lantai untuk berjalan ke sana. Daftar langkah di bawah memuat informasi yang sama." },
    h("div", { class: "scene-status", role: "status", text: "Memuat kantor 3D..." }));
    const lightStage = h("div", { class: "office2d-stage", hidden: true });
    const sceneCard = h("section", { class: "office-card scene-card", "aria-labelledby": "office-scene-title" },
      h("div", { class: "scene-head" }, h("h3", { id: "office-scene-title", text: "Kantor virtual" }),
        h("p", { class: "muted", text: "Setiap karakter punya ruangan sendiri. Gelembung putih berarti agent sedang menyerahkan pekerjaan, gelembung lime berarti agent sedang berpikir dengan AI. Datangi meja yang bertanda seru untuk mengerjakan tugas Anda, atau buka meja mana pun untuk menghentikan, mengulang, atau memberi catatan." })),
      sceneStage, lightStage);
    root.replaceChildren(toolbar, sceneCard, h("div", { class: "office-body" },
      h("div", { class: "office-main" }, h("section", { class: "office-card flow-card", "aria-label": "Daftar langkah" }, summary, flow),
        h("div", { class: "office-pair" }, thinkCard, talkCard), statsCard),
      h("aside", { class: "office-side" }, userCard, boardCard, detail, feed)), live);
    office2d = window.Kantor2D.create(lightStage, { order: ORDER, agents: Object.fromEntries(ORDER.map((key) => [key, { name: AGENTS[key].name, kind: AGENTS[key].kind }])),
      stateLabel: STATE_LABEL, onPick: (key) => { select(key, true); if (isTask(key)) interact(key); } });
    let stored = false;
    try { stored = localStorage.getItem(VIEW_KEY) === "1"; } catch { /* penyimpanan tidak tersedia */ }
    setLightView(stored, false);
    syncToolbar();
    startTicker();
  }

  function syncToolbar() {
    if (!notifyButton) return;
    const on = d.notifications.enabled();
    notifyButton.replaceChildren(d.icon("alert", 14), on ? "Notifikasi aktif" : "Nyalakan notifikasi");
    notifyButton.classList.toggle("is-on", on);
    notifyButton.setAttribute("aria-pressed", String(on));
    notifyButton.title = "Bunyi dan notifikasi peramban saat proyek menunggu Anda, gagal, atau selesai.";
    viewButton.textContent = use2d ? "Tampilan 3D" : "Tampilan ringan";
    viewButton.title = use2d ? "Kembali ke kantor 3D." : "Kantor 2D tanpa WebGL untuk perangkat yang lambat.";
    viewButton.disabled = use2d && sceneStatus === "failed";
  }

  // Tampilan ringan (2D) dipakai atas pilihan pengguna atau otomatis bila WebGL tidak tersedia.
  function setLightView(on, remember) {
    use2d = on || sceneStatus === "failed";
    if (remember) {
      try { localStorage.setItem(VIEW_KEY, on ? "1" : "0"); } catch { /* penyimpanan tidak tersedia */ }
    }
    sceneStage.hidden = use2d;
    sceneStage.nextElementSibling.hidden = !use2d;
    if (use2d) { if (scene) scene.pause(); } else if (scene) scene.resume(); else loadScene();
    if (lastDisplay) syncScene(lastDisplay);
    syncToolbar();
  }

  // Three.js (sekitar 0,5 MB) baru diunduh saat tampilan 3D dibuka; bila gagal, kantor 2D dipakai dan daftar langkah tetap berfungsi.
  function loadScene() {
    if (sceneStatus !== "idle") return;
    sceneStatus = "loading";
    import("/statis/office3d.js")
      .then((module) => module.createOfficeScene(sceneStage, { order: ORDER, agents: AGENTS, stateLabel: STATE_LABEL, onSelect: (key) => select(key, true), onDetail: showDetail, onInteract: interact, actionLabel, isTask, describe, controls: controlsFor }))
      .then((api) => {
        scene = api;
        sceneStatus = "ready";
        if (selected) scene.select(selected);
        if (lastDisplay) syncScene(lastDisplay);
        if (!root || root.hidden || use2d) scene.pause();
      })
      .catch(() => {
        sceneStatus = "failed";
        sceneStage.classList.add("is-failed");
        sceneStage.replaceChildren(d.h("div", { class: "scene-status", text: "Kantor 3D tidak dapat ditampilkan di peramban ini (perlu WebGL)." }));
        live.textContent = "Kantor 3D tidak tersedia; tampilan ringan 2D dipakai.";
        setLightView(true, false);
      });
  }

  // Tugas pengguna di sebuah meja (membuat proyek, wawancara, memilih konsep, Verifikasi Brand); selain itu tombol E hanya menampilkan detail.
  function taskOf(key) {
    if (replaying) return null;
    if (key === "interview" && !lastState) return { label: "Mulai proyek", run: () => d.onCreate() };
    if (displayStates()[key] !== "menunggu-anda") return null;
    if (key === "verifikasi") return { label: "Buka Verifikasi Brand", run: () => d.onOpenVerification() };
    if (key === "interview") return { label: "Isi hasil wawancara", run: () => d.onOpenStudio() };
    if (key === "logo_designer") return { label: lastState && lastState.status === "qc_gagal" ? "Tinjau pemeriksaan" : "Pilih konsep", run: () => d.onOpenStudio() };
    return null;
  }
  const actionLabel = (key) => (taskOf(key) ? taskOf(key).label : `Bicara dengan ${AGENTS[key].name}`);
  const isTask = (key) => Boolean(taskOf(key));

  function interact(key) {
    const task = taskOf(key);
    if (task) task.run(); else select(key, true);
  }

  // Dari dialog di adegan: tampilkan detail langkah dan bawa panelnya ke layar.
  function showDetail(key) {
    select(key, true);
    detail.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  function describe(key) {
    const meta = AGENTS[key];
    const value = displayStates()[key] || "menunggu";
    return { title: meta.full, kind: KIND_BADGE[meta.kind], state: STATE_LABEL[value], task: meta.tugas, note: noteFor(key, value, stepOf(key, stepsNow())) };
  }

  // Tombol kendali untuk satu langkah: hentikan proses yang berjalan, coba lagi langkah gagal, ulangi langkah, atau beri catatan.
  function controlsFor(key) {
    if (replaying || !lastState) return [];
    const s = lastState, step = s.langkah[key], out = [];
    if (s.status === "memproses") {
      if (key === "orchestrator" || (step && step.status === "berjalan")) out.push({ label: "Hentikan proses", danger: true, run: () => d.onStop() });
      return out;
    }
    if (step && step.status === "gagal" && s.status === "perlu_tindakan") {
      out.push({ label: "Coba lagi", primary: true, run: () => d.onAction("Mengulang langkah...", `/proyek/${s.id}/lanjutkan`) });
    }
    if (RERUNNABLE[key] && s.status !== "wawancara" && (s[RERUNNABLE[key]] || (step && step.status === "gagal"))) {
      const quota = s.kuota && s.kuota.ulang;
      const left = AI_STEPS.has(key) && quota ? Math.max(0, quota.batas - quota.terpakai) : null;
      out.push({ label: left === null ? "Ulangi langkah" : `Ulangi langkah (sisa ${left})`, disabled: left === 0, run: () => rerun(key) });
    }
    if (NOTE_TARGETS.has(key) && s.profil) out.push({ label: "Beri catatan", run: () => { showDetail(key); focusNote(); } });
    return out;
  }

  async function rerun(key) {
    const warning = RERUN_WARNING[key] || `Mengulang ${AGENTS[key].name} membuat ulang hasil langkah ini.`;
    if (!(await d.confirm({ title: `Ulangi ${AGENTS[key].name}?`, message: warning, confirmLabel: "Ulangi langkah", danger: true }))) return;
    d.onAction(`Mengulang ${AGENTS[key].name}...`, `/proyek/${lastState.id}/langkah/${key}/ulang`);
  }

  function focusNote() {
    requestAnimationFrame(() => { const box = detail.querySelector("textarea"); if (box) box.focus(); });
  }

  // Panggilan model yang sedang berjalan per agent (ai_mulai tanpa ai_selesai berpasangan). Di luar status memproses (mis. pesan
  // klien ke Orchestrator) hanya panggilan yang baru diterima yang dihitung, agar panggilan yang terputus tidak tampil selamanya.
  function pendingThoughts() {
    const open = new Map();
    events.forEach((event, index) => {
      if (event.peristiwa === "ai_mulai") open.set(event.rincian.id, index);
      else if (event.peristiwa === "ai_selesai") open.delete(event.rincian.id);
    });
    const processing = Boolean(lastState && lastState.status === "memproses"), now = performance.now();
    const byAgent = new Map();
    for (const index of open.values()) {
      const event = events[index], key = eventKey(event);
      if (!key || (!processing && !(seenAt[index] && now - seenAt[index] < 180000))) continue;
      const list = byAgent.get(key) || [];
      list.push({ event, since: seenAt[index] || null });
      byAgent.set(key, list);
    }
    return byAgent;
  }

  // Gelembung per agent: berpikir (panggilan AI berjalan), cuplikan hasil AI yang baru selesai (diketik), atau pesan serah terima.
  function speechNow() {
    if (replaying) return {};
    const now = performance.now(), speech = {};
    for (const [key, list] of pendingThoughts()) {
      const first = list[0].event.rincian.tugas;
      speech[key] = { kind: "think", text: `Berpikir: ${first}${list.length > 1 ? ` (+${list.length - 1} lainnya)` : ""}\u2026` };
    }
    for (let i = events.length - 1; i >= 0; i -= 1) {
      const age = now - (seenAt[i] || -Infinity);
      if (age > Math.max(TALK_MS, THOUGHT_MS)) break;
      const event = events[i], key = eventKey(event);
      if (!key || speech[key]) continue;
      if (event.peristiwa === "serah_terima" && age <= TALK_MS) {
        const to = AGENTS[event.rincian.ke] ? AGENTS[event.rincian.ke].name : event.rincian.ke;
        speech[key] = { kind: "talk", text: `Ke ${to}: ${event.rincian.isi}` };
      } else if (event.peristiwa === "ai_selesai" && event.rincian.cuplikan && age <= THOUGHT_MS) {
        const text = event.rincian.cuplikan;
        speech[key] = { kind: "think", text: text.slice(0, Math.max(1, Math.round((age / 1000) * TYPE_CPS))) + (age / 1000 * TYPE_CPS < text.length ? "\u258d" : "") };
      }
    }
    return speech;
  }

  function syncScene(display) {
    lastDisplay = display;
    const steps = stepsNow();
    const text = {};
    ORDER.forEach((key) => { text[key] = display[key] === "berjalan" || display[key] === "menunggu-anda" ? noteFor(key, display[key], stepOf(key, steps)) : ""; });
    const speech = speechNow();
    if (use2d && office2d) office2d.update(display, text, speech, ORDER.filter((key) => isTask(key)), selected);
    if (!scene || use2d) return;
    const done = ORDER.filter((key) => ["selesai", "dilewati"].includes(display[key])).length;
    const name = lastState ? (lastState.profil && lastState.profil.nama_usaha) || "Proyek baru" : "Belum ada proyek";
    scene.setStates(display, text, { replaying, project: lastState ? lastState.id : null, headline: `${name} \u00b7 ${done} dari ${ORDER.length} langkah`, speech });
  }

  // Detak ringan untuk animasi gelembung dan penghitung detik "sedang berpikir"; berhenti saat tampilan disembunyikan.
  function startTicker() {
    if (ticker) return;
    ticker = window.setInterval(() => {
      if (!root || root.hidden || !lastDisplay) return;
      syncScene(lastDisplay);
      renderThinking();
    }, 250);
  }
  function stopTicker() {
    window.clearInterval(ticker);
    ticker = 0;
  }

  function renderSummary(display) {
    const h = d.h;
    const done = ORDER.filter((key) => ["selesai", "dilewati"].includes(display[key])).length;
    const bar = h("i");
    bar.style.width = `${Math.round((done / ORDER.length) * 100)}%`;
    const name = lastState ? (lastState.profil && lastState.profil.nama_usaha) || "Proyek baru" : "Belum ada proyek";
    summary.replaceChildren(h("div", {}, h("strong", { text: `${done} dari ${ORDER.length} langkah selesai` }), h("p", { class: "muted", text: name })),
      h("div", { class: "meter", role: "progressbar", "aria-label": "Langkah selesai", "aria-valuemin": "0", "aria-valuemax": String(ORDER.length), "aria-valuenow": String(done) }, bar));
  }

  function render() {
    const steps = stepsNow();
    const display = displayStates();
    ORDER.forEach((key) => {
      const value = display[key], row = rows[key];
      const step = stepOf(key, steps);
      const text = noteFor(key, value, step);
      row.dataset.state = value;
      row.querySelector(".flow-note").textContent = text;
      const badge = row.querySelector(".flow-status");
      badge.textContent = STATE_LABEL[value];
      badge.className = `badge flow-status ${BADGE_TONE[value] || "subtle"}`;
      row.setAttribute("aria-label", `${AGENTS[key].full}. ${STATE_LABEL[value]}. ${text}`);
      if (!replaying && previous[key] && previous[key] !== value) live.textContent = `${AGENTS[key].full}: ${STATE_LABEL[value]}.`;
    });
    previous = replaying ? {} : display;
    renderSummary(display);
    syncScene(display);
    const prompt = userPrompt(lastState);
    const signature = [lastState && lastState.status, lastState && lastState.konsep_terpilih, lastState && lastState.revisi && lastState.revisi.terpakai, replaying,
      lastState && lastState.pantau && lastState.pantau.token, lastState && lastState.kuota && JSON.stringify(lastState.kuota),
      lastState && lastState.orkestrator && JSON.stringify(lastState.orkestrator.catatan_konsultan || {}),
      events.length, replayFeed.length, selected, ORDER.map((key) => { const step = stepOf(key, steps); return `${step.status}${step.pesan}`; }).join("|")].join("~");
    if (signature !== lastSignature) {
      lastSignature = signature;
      renderUserCard(prompt);
      renderDetail();
      renderFeed();
      renderTalk();
      renderStats();
    }
    renderThinking();
    syncReplayButton();
  }

  function syncReplayButton() {
    const mode = replaying ? "stop" : "play";
    if (replayButton.dataset.mode !== mode) {
      replayButton.dataset.mode = mode;
      replayButton.replaceChildren(d.icon(replaying ? "stop" : "play", 14), replaying ? "Hentikan" : "Putar ulang");
    }
    replayButton.classList.toggle("danger", replaying);
    replayButton.disabled = !replaying && (!lastState || !events.length || lastState.status === "memproses");
    speedSelect.disabled = replaying;
  }

  function renderUserCard(prompt) {
    const h = d.h;
    const action = prompt.action === "create" ? d.onCreate : prompt.open === "verifikasi" ? d.onOpenVerification : prompt.label ? d.onOpenStudio : null;
    const s = replaying ? null : lastState;
    const processing = Boolean(s && s.status === "memproses");
    const failed = Boolean(s && s.status === "perlu_tindakan");
    const share = s && s.pantau && s.pantau.token ? `${location.origin}/pantau/${s.pantau.token}` : null;
    userCard.replaceChildren(...[
      h("h3", { id: "office-user-title", text: "Tugas Anda" }),
      h("p", { text: prompt.text }),
      action || processing || failed ? h("div", { class: "detail-links" },
        action && !processing ? h("button", { type: "button", class: "primary", "data-keep": true, onclick: action }, prompt.label) : null,
        failed ? h("button", { type: "button", "data-keep": true, onclick: () => d.onAction("Mengulang langkah...", `/proyek/${s.id}/lanjutkan`) }, "Coba lagi dari sini") : null,
        processing ? h("button", { type: "button", class: "danger", "data-keep": true, onclick: () => d.onStop() }, "Hentikan proses") : null) : null,
      s ? h("div", { class: "share-box" },
        h("h4", { text: "Tautan pantau klien" }),
        share ? h("div", {},
          h("p", { class: "muted", text: "Klien dapat melihat kemajuan, percakapan tim, dan konsep logo (hanya baca, tanpa tombol tindakan)." }),
          h("input", { type: "text", readonly: true, value: share, "aria-label": "Tautan pantau klien", "data-keep": true, onfocus: (event) => event.target.select() }),
          h("div", { class: "detail-links" },
            h("button", { type: "button", class: "small", "data-keep": true, onclick: () => copyLink(share) }, "Salin tautan"),
            h("a", { class: "btn small", href: share, target: "_blank", rel: "noopener noreferrer", text: "Buka" }),
            h("button", { type: "button", class: "small", "data-keep": true, onclick: () => d.onShare(false) }, "Cabut")))
          : h("div", {}, h("p", { class: "muted", text: "Buat tautan hanya-baca agar klien ikut melihat timnya bekerja." }),
            h("button", { type: "button", class: "small", "data-keep": true, onclick: () => d.onShare(true) }, "Buat tautan pantau"))) : null,
    ].filter(Boolean));
  }

  async function copyLink(text) {
    try {
      await navigator.clipboard.writeText(text);
      d.toast("Tautan pantau disalin.", "ok");
    } catch {
      d.toast("Salin otomatis tidak tersedia. Pilih teks tautan lalu salin manual.", "error");
    }
  }

  // Papan proyek: semua proyek dengan kemajuan, agent yang bekerja, dan tanda menunggu Anda; klik untuk membuka.
  function renderBoard() {
    if (!boardCard) return;
    const h = d.h;
    const waiting = projects.filter((item) => item.menunggu_anda).length;
    const working = projects.filter((item) => item.status === "memproses").length;
    fill(boardCard, h("h3", { id: "office-board-title", text: "Papan proyek" }),
      h("p", { class: "muted", text: projects.length ? `${projects.length} proyek \u00b7 ${working} sedang dikerjakan \u00b7 ${waiting} menunggu Anda` : "Belum ada proyek." }),
      projects.length ? h("ul", { class: "board" }, projects.slice(0, 12).map((item) => {
        const bar = h("i");
        bar.style.width = `${Math.round((item.kemajuan ? item.kemajuan.selesai / item.kemajuan.total : 0) * 100)}%`;
        const isCurrent = lastState && lastState.id === item.id;
        return h("li", {}, h("button", { type: "button", class: "board-item", "data-keep": true, "aria-current": String(Boolean(isCurrent)),
          onclick: () => { if (!isCurrent) d.onOpenProject(item.id); } },
        h("span", { class: "board-top" }, h("strong", { text: item.nama }),
          item.menunggu_anda ? h("span", { class: "badge warn", text: "Menunggu Anda" })
            : h("span", { class: `badge ${item.status === "memproses" ? "work" : item.status === "selesai" ? "ok" : "subtle"}`, text: PROJECT_STATUS[item.status] || item.status })),
        h("span", { class: "meter", "aria-hidden": "true" }, bar),
        h("small", { class: "muted", text: item.bekerja ? `${item.bekerja} sedang bekerja` : item.kemajuan ? `${item.kemajuan.selesai} dari ${item.kemajuan.total} langkah selesai` : "" })));
      })) : null);
  }

  // Panggilan AI yang sedang berjalan (dengan penghitung detik) dan hasil AI terakhir beserta cuplikannya.
  let thinkSig = "";
  function renderThinking() {
    if (!thinkCard) return;
    const h = d.h;
    const mock = lastState && lastState.mode && lastState.mode.model_bahasa === "mock";
    const pending = replaying ? new Map() : pendingThoughts();
    const now = performance.now();
    const running = [];
    for (const [key, list] of pending) for (const item of list) running.push({ key, tugas: item.event.rincian.tugas, detik: item.since ? Math.floor((now - item.since) / 1000) : null });
    const doneList = (replaying ? replayFeed : events).filter((event) => event.peristiwa === "ai_selesai").slice(-5).reverse();
    const sig = JSON.stringify([mock, running, doneList.length, doneList[0] && doneList[0].waktu, events.length]);
    if (sig === thinkSig) return;
    thinkSig = sig;
    const speech = speechNow();
    fill(thinkCard, h("h3", { id: "office-think-title", text: "Pikiran AI" }),
      mock ? h("p", { class: "muted", text: "Mode demo: agent tidak memanggil model AI, jadi tidak ada proses berpikir yang ditampilkan. Jalankan dengan LLM_MODE=copilot atau openai_compatible." }) : null,
      running.length ? h("ul", { class: "thoughts live" }, running.map((item) => h("li", {}, h("span", { class: "spinner", "aria-hidden": "true" }),
        h("span", {}, h("strong", { text: AGENTS[item.key].name }), ` ${item.tugas}`, item.detik !== null ? h("small", { class: "muted", text: ` \u00b7 ${item.detik} dtk` }) : null))))
        : !mock ? h("p", { class: "muted", text: "Tidak ada agent yang sedang berpikir." }) : null,
      doneList.length ? h("h4", { text: "Hasil berpikir terakhir" }) : null,
      doneList.length ? h("ul", { class: "thoughts" }, doneList.map((event, index) => {
        const key = eventKey(event);
        const typed = index === 0 && key && speech[key] && speech[key].kind === "think" && event.rincian.cuplikan ? speech[key].text : event.rincian.cuplikan;
        return h("li", {}, h("span", {}, h("strong", { text: key ? AGENTS[key].name : agentName(event) }), ` ${event.rincian.gagal ? "gagal saat" : ""} ${event.rincian.tugas} `,
          h("small", { class: "muted", text: `${time(event.waktu)} \u00b7 ${event.rincian.detik} dtk` })),
        typed ? h("q", { text: typed }) : null);
      })) : null);
  }

  // Percakapan tim: pesan serah terima antaragent, modul, dan konsultan, terbaru di atas.
  function renderTalk() {
    const h = d.h;
    const talk = (replaying ? replayFeed : events).filter((event) => event.peristiwa === "serah_terima").slice(-10).reverse();
    const nameOf = (key) => (AGENTS[key] ? AGENTS[key].name : key);
    fill(talkCard, h("h3", { id: "office-talk-title", text: "Percakapan tim" }),
      talk.length ? h("ol", { class: "talk", role: "log" }, talk.map((event) => h("li", { "data-kind": event.rincian.jenis || "serah" },
        h("span", { class: "talk-head" }, h("strong", { text: nameOf(eventKey(event)) }), " \u2192 ", h("strong", { text: nameOf(event.rincian.ke) }),
          h("time", { text: time(event.waktu) })),
        h("p", { text: event.rincian.isi }))))
        : h("p", { class: "muted", text: "Belum ada percakapan. Pesan serah terima muncul saat agent memberikan pekerjaan ke agent berikutnya." }));
  }

  // Kinerja per agent dari jejak: panggilan AI, waktu berpikir, waktu kerja langkah, dan kegagalan.
  function metrics() {
    const rowsOut = {};
    for (const key of ORDER) rowsOut[key] = { ai: 0, aiSec: 0, workSec: 0, fail: 0, scores: [] };
    for (const event of events) {
      const key = eventKey(event);
      if (!key) continue;
      const row = rowsOut[key], info = event.rincian || {};
      if (event.peristiwa === "ai_selesai") { row.ai += 1; row.aiSec += Number(info.detik) || 0; if (info.gagal) row.fail += 1; }
      if (event.peristiwa === "selesai") row.workSec += Number(info.detik) || 0;
      if (event.peristiwa === "gagal") row.fail += 1;
      if (event.peristiwa === "tinjauan_logo") row.scores.push(Number(info.skor) || 0);
    }
    return rowsOut;
  }
  const seconds = (value) => (value >= 60 ? `${Math.floor(value / 60)} mnt ${Math.round(value % 60)} dtk` : value < 0.1 ? "< 0,1 dtk" : `${value.toFixed(1).replace(".", ",")} dtk`);

  function renderStats() {
    const h = d.h;
    const table = metrics();
    const total = Object.values(table).reduce((sum, row) => ({ ai: sum.ai + row.ai, aiSec: sum.aiSec + row.aiSec, workSec: sum.workSec + row.workSec, fail: sum.fail + row.fail }), { ai: 0, aiSec: 0, workSec: 0, fail: 0 });
    const quota = lastState && lastState.kuota;
    const mock = lastState && lastState.mode && lastState.mode.model_bahasa === "mock";
    fill(statsCard, h("h3", { id: "office-stats-title", text: "Kinerja tim" }),
      h("p", { class: "muted", text: mock ? "Mode demo: tanpa panggilan AI, jadi biaya AI nol. Waktu kerja tetap dihitung."
        : "Setiap panggilan AI memakai kredit model (pada Copilot: satu permintaan premium dikali pengali model). Satu proyek biasanya 15 sampai 25 panggilan." }),
      lastState ? h("div", { class: "table-wrap" }, h("table", { class: "stats" },
        h("thead", {}, h("tr", {}, ["Anggota tim", "Panggilan AI", "Waktu AI", "Waktu kerja", "Gagal"].map((label) => h("th", { scope: "col", text: label })))),
        h("tbody", {}, ORDER.filter((key) => key !== "verifikasi").map((key) => {
          const row = table[key];
          const avg = row.scores.length ? ` \u00b7 skor ${(row.scores.reduce((a, b) => a + b, 0) / row.scores.length).toFixed(1)}/10` : "";
          return h("tr", {}, h("th", { scope: "row", text: AGENTS[key].name + avg }), h("td", { text: String(row.ai) }), h("td", { text: row.ai ? seconds(row.aiSec) : "-" }),
            h("td", { text: row.workSec ? seconds(row.workSec) : "-" }), h("td", { text: String(row.fail) }));
        })),
        h("tfoot", {}, h("tr", {}, h("th", { scope: "row", text: "Total" }), h("td", { text: String(total.ai) }), h("td", { text: total.ai ? seconds(total.aiSec) : "-" }),
          h("td", { text: total.workSec ? seconds(total.workSec) : "-" }), h("td", { text: String(total.fail) })))))
        : h("p", { class: "muted", text: "Belum ada proyek." }),
      quota ? h("ul", { class: "list quota-list" },
        h("li", { text: `Revisi logo: ${quota.revisi.terpakai} dari ${quota.revisi.batas}` }),
        quota.ulang ? h("li", { text: `Ulangi langkah AI: ${quota.ulang.terpakai} dari ${quota.ulang.batas}` }) : null,
        h("li", { text: `Panggilan model gambar: ${quota.gambar.terpakai} dari ${quota.gambar.batas}` })) : null);
  }

  function describeEvent(event) {
    const make = EVENT_TEXT[event.peristiwa];
    return make ? make(event.rincian || {}) : event.peristiwa.replaceAll("_", " ");
  }

  function renderFeed() {
    const h = d.h;
    const items = (replaying ? replayFeed : events).filter((event) => !QUIET_EVENTS.has(event.peristiwa)).slice(-14).reverse();
    feed.replaceChildren(h("h3", { id: "office-feed-title", text: replaying ? "Aktivitas (putar ulang)" : "Aktivitas" }),
      items.length ? h("ol", { class: "feed", role: "log" }, items.map((event) => h("li", {}, h("time", { text: time(event.waktu) }),
        h("span", {}, h("strong", { text: agentName(event) }), " ", describeEvent(event)))))
        : h("p", { class: "muted", text: "Belum ada aktivitas. Mulai proyek untuk melihat prosesnya." }));
  }

  function line(label, value) { return d.h("li", {}, d.h("strong", { text: `${label}: ` }), value); }

  function outputFor(key, state) {
    const h = d.h;
    if (!state) return h("p", { class: "muted", text: "Belum ada proyek." });
    const none = h("p", { class: "muted", text: "Belum ada hasil." });
    const list = (items) => h("ul", { class: "list" }, items);
    switch (key) {
      case "orchestrator": {
        const display = displayStates();
        const done = ORDER.filter((k) => ["selesai", "dilewati"].includes(display[k])).length;
        const quota = state.kuota;
        const notes = state.orkestrator;
        const last = notes && notes.pesan.length ? notes.pesan[notes.pesan.length - 1] : null;
        return h("div", {}, list([line("Status proyek", state.status.replaceAll("_", " ")), line("Langkah selesai", `${done} dari ${ORDER.length}`),
          quota ? line("Batas revisi", `${quota.revisi.terpakai} dari ${quota.revisi.batas}`) : null,
          quota ? line("Batas panggilan gambar", `${quota.gambar.terpakai} dari ${quota.gambar.batas}`) : null,
          notes && notes.arahan ? line("Arahan ke tim", notes.arahan.ringkasan) : null,
          notes && notes.rekomendasi ? line("Rekomendasi konsep", notes.rekomendasi) : null].filter(Boolean)),
        last ? h("p", { class: "quote", text: last.isi }) : null);
      }
      case "interview": {
        const p = state.profil;
        const met = state.wawancara && state.wawancara.langsung;
        return p ? list([met ? line("Pewawancara", `${met.pewawancara} (${met.cara === "online" ? "online" : "tatap muka"})`) : null,
          line("Nama usaha", p.nama_usaha), line("Bidang", p.bidang), line("Produk", p.produk), line("Target", p.target_pasar),
          line("Gaya", p.gaya.join(", ") || "-"), line("Warna dihindari", p.warna_dihindari.join(", ") || "-"),
          p.cerita ? line("Cerita", p.cerita) : null, (p.pesaing || []).length ? line("Pesaing", p.pesaing.join(", ")) : null,
          (p.kesan_dihindari || []).length ? line("Kesan dihindari", p.kesan_dihindari.join(", ")) : null].filter(Boolean)) : none;
      }
      case "strategist": {
        if (!state.strategi) return none;
        const swatches = state.warna ? h("div", { class: "mini-swatches" }, state.warna.palet.map((c) => { const i = h("i", { title: `${c.nama} ${c.hex}` }); i.style.backgroundColor = c.hex; return i; })) : null;
        return h("div", {}, list([line("Positioning", state.strategi.positioning), line("Tagline", state.strategi.tagline.join(" / ")),
          line("Arah desain", (state.arah || []).map((a) => a.nama).join(", ") || "-"),
          state.warna ? line("Font", state.warna.tipografi.map((f) => f.nama).join(" + ")) : null].filter(Boolean)), swatches);
      }
      case "logo_designer": {
        if (!state.konsep) return none;
        const chosen = state.konsep.find((c) => c.id === state.konsep_terpilih);
        const checks = state.qc ? [line("Pemeriksaan", state.qc.status.replaceAll("_", " "))] : [];
        return h("div", {}, list([...state.konsep.map((c) => line(`${c.id} ${c.arah_nama}`, `${c.rancangan ? `objek ${c.rancangan.subjek}, ` : ""}versi ${c.versi}${c.sumber_simbol === "ai" ? ", simbol khusus" : ""}${c.tinjauan ? `, tinjauan ${c.tinjauan.skor}/10${c.tinjauan.diulang ? " (diperbaiki)" : ""}` : ""}${c.id === state.konsep_terpilih ? " (dipilih)" : ""}`)),
          line("Revisi", `${state.revisi.terpakai} dari ${state.revisi.batas}`), ...checks]),
        chosen ? h("img", { class: "detail-thumb", src: d.assetUrl(chosen.aset.png), alt: `Konsep terpilih ${chosen.arah_nama}` }) : null);
      }
      case "export":
        return state.ekspor ? list([line("Berkas", String(state.ekspor.berkas.length)), line("SVG", String(state.ekspor.berkas.filter((f) => f.jenis === "svg").length)),
          line("PNG", String(state.ekspor.berkas.filter((f) => f.jenis === "png").length)), line("Favicon", String(state.ekspor.berkas.filter((f) => f.jenis === "favicon").length))]) : none;
      case "mockup":
        return state.mockup ? h("div", {}, list(state.mockup.map((m) => line(m.judul, m.deskripsi))),
          h("div", { class: "detail-thumbs" }, state.mockup.slice(0, 4).map((m) => h("img", { src: d.assetUrl(m.path), alt: `Mockup ${m.judul}`, loading: "lazy" })))) : none;
      case "guideline":
        return state.panduan ? h("div", {}, list([line("Halaman", String(state.panduan.halaman))]),
          h("div", { class: "detail-links" },
            h("a", { class: "btn small", href: d.assetUrl(state.panduan.path), target: "_blank", rel: "noopener noreferrer", text: "Buka Brand Guideline" }),
            h("a", { class: "btn small", href: state.panduan.pdki_url || "https://pdki-indonesia.dgip.go.id", target: "_blank", rel: "noopener noreferrer", text: "Cek merek di PDKI" }))) : none;
      case "verifikasi": {
        const v = state.verifikasi;
        if (!v || !v.tersedia) return h("p", { class: "muted", text: "Tersedia setelah konsep logo dibuat." });
        const r = v.hasil;
        return h("div", {}, list([r ? line("Hasil", `${VERIFY_STATUS[r.status] || r.status} (${r.hitung.lulus} lulus, ${r.hitung.peringatan} catatan, ${r.hitung.gagal} gagal, ${r.hitung.manual} periksa manual)`) : null,
          r && v.usang ? line("Catatan", "Perlu dijalankan ulang") : null].filter(Boolean)),
        h("div", { class: "detail-links" },
          r ? h("a", { class: "btn small", href: d.assetUrl(r.laporan), target: "_blank", rel: "noopener noreferrer", text: "Buka laporan PDF" }) : null,
          h("button", { type: "button", class: "small", "data-keep": true, onclick: d.onOpenVerification, text: "Buka Verifikasi Brand" })));
      }
      default:
        return none;
    }
  }

  function renderDetail() {
    const h = d.h;
    if (!selected) {
      detail.replaceChildren(h("h3", { id: "office-detail-title", text: "Detail langkah" }),
        h("p", { class: "muted", text: "Pilih satu langkah untuk melihat tugas, hasil, dan riwayat kerjanya." }));
      return;
    }
    const meta = AGENTS[selected];
    const value = displayStates()[selected] || "menunggu";
    const step = stepOf(selected, stepsNow());
    const results = replaying ? h("p", { class: "muted", text: "Hasil ditampilkan setelah putar ulang selesai." }) : outputFor(selected, lastState);
    const mine = (replaying ? replayFeed : events).filter((e) => eventKey(e) === selected && !QUIET_EVENTS.has(e.peristiwa)).slice(-6).reverse();
    const controls = controlsFor(selected).filter((item) => item.label !== "Beri catatan");
    const perf = metrics()[selected];
    fill(detail,
      h("div", { class: "detail-head" }, h("span", { class: "detail-icon" }, d.icon(meta.icon, 20)), h("div", {},
        h("h3", { id: "office-detail-title", text: meta.full }),
        h("div", { class: "badge-row" }, h("span", { class: `badge ${BADGE_TONE[value] || "subtle"}`, text: STATE_LABEL[value] }), h("span", { class: "badge subtle", text: KIND_BADGE[meta.kind] }), meta.main ? h("span", { class: "badge rec", text: "Fitur utama" }) : null))),
      h("p", { class: "muted", text: meta.tugas }),
      controls.length ? h("div", { class: "detail-links" }, controls.map((item) => h("button", {
        type: "button", class: `small${item.danger ? " danger" : ""}${item.primary ? " primary" : ""}`, "data-keep": true, disabled: item.disabled, onclick: item.run }, item.label))) : null,
      noteForm(selected),
      h("h4", { text: "Keluaran" }), h("p", { text: meta.keluaran }),
      h("h4", { text: "Pesan terakhir" }), h("p", { text: step.pesan || "-" }),
      h("h4", { text: "Hasil pada proyek ini" }), results,
      perf && selected !== "verifikasi" ? h("h4", { text: "Kinerja" }) : null,
      perf && selected !== "verifikasi" ? h("ul", { class: "list" },
        h("li", { text: `Panggilan AI: ${perf.ai}${perf.ai ? ` (${seconds(perf.aiSec)} berpikir)` : ""}` }),
        h("li", { text: `Waktu kerja langkah: ${perf.workSec ? seconds(perf.workSec) : "-"}` }),
        h("li", { text: `Gagal atau dihentikan: ${perf.fail}` }),
        perf.scores.length ? h("li", { text: `Skor tinjauan logo rata-rata: ${(perf.scores.reduce((a, b) => a + b, 0) / perf.scores.length).toFixed(1)}/10` }) : null) : null,
      h("h4", { text: "Riwayat" }),
      mine.length ? h("ul", { class: "list" }, mine.map((e) => h("li", { text: `${time(e.waktu)}: ${describeEvent(e)}` }))) : h("p", { class: "muted", text: "Belum ada riwayat." }));
  }

  // Catatan konsultan untuk Brand Strategist atau Logo Designer; isian disimpan agar tidak hilang saat panel digambar ulang.
  function noteForm(key) {
    if (!NOTE_TARGETS.has(key) || replaying || !lastState || !lastState.profil) return null;
    const h = d.h;
    const saved = ((lastState.orkestrator || {}).catatan_konsultan || {})[key];
    const processing = lastState.status === "memproses";
    const canRerun = Boolean(lastState[RERUNNABLE[key]]) && !processing;
    const box = h("textarea", { rows: "3", maxlength: "300", "data-keep": true, "aria-label": `Catatan untuk ${AGENTS[key].name}`,
      placeholder: key === "strategist" ? "Misalnya: tonjolkan harga terjangkau dan nuansa lokal Makassar." : "Misalnya: hindari ikon cangkir, coba bentuk perahu pinisi.",
      oninput: (event) => { noteDrafts[key] = event.target.value; } });
    box.value = noteDrafts[key] || "";
    const again = h("input", { type: "checkbox", "data-keep": true });
    again.checked = canRerun;
    again.disabled = !canRerun;
    const send = async () => {
      const text = box.value.trim();
      if (text.length < 3) { d.toast("Tulis catatan minimal 3 karakter.", "error"); return; }
      if (again.checked && !(await d.confirm({ title: `Kirim catatan dan ulangi ${AGENTS[key].name}?`, message: RERUN_WARNING[key], confirmLabel: "Kirim dan ulangi", danger: true }))) return;
      noteDrafts[key] = "";
      d.onAction(again.checked ? `Mengulang ${AGENTS[key].name} dengan catatan Anda...` : "Mengirim catatan...", `/proyek/${lastState.id}/catatan`, { agent: key, pesan: text, ulang: again.checked });
    };
    return h("div", { class: "note-form" },
      h("h4", { text: `Catatan untuk ${AGENTS[key].name}` }),
      saved ? h("p", { class: "muted", text: `Catatan aktif: \u201c${saved}\u201d` }) : null,
      h("p", { class: "muted", text: lastState.mode && lastState.mode.model_bahasa === "mock" ? "Mode demo: catatan disimpan dan tampil di percakapan tim, tetapi baru dibaca agent saat memakai model AI nyata."
        : "Catatan dibaca agent bersama arahan Orchestrator setiap kali langkah ini dikerjakan." }),
      box,
      h("label", { class: "check" }, again, canRerun ? " Langsung ulangi langkah ini dengan catatan" : " Ulangi langkah tersedia setelah langkah ini selesai"),
      h("button", { type: "button", class: "small primary", "data-keep": true, disabled: processing, onclick: send }, "Kirim catatan"));
  }

  function select(key, keep) {
    selected = keep ? key : (selected === key ? null : key);
    for (const [id, row] of Object.entries(rows)) row.setAttribute("aria-pressed", String(id === selected));
    if (scene) scene.select(selected);
    renderDetail();
  }

  const workText = (key, info) => (info.tahap === "revisi" ? "Menerapkan revisi logo..." : { strategist: "Menyusun strategi, arah desain, dan palet...",
    logo_designer: "Membuat dan memeriksa logo...", export: "Mengekspor berkas logo...", mockup: "Membuat mockup...", guideline: "Menyusun Brand Guideline..." }[key] || "Sedang bekerja...");
  const doneText = (key, event) => ({ strategist: "Strategi, arah desain, palet, dan font siap.", logo_designer: event.peristiwa === "revisi_selesai" ? "Revisi diterapkan." : "Logo selesai diperiksa.",
    export: "Berkas ekspor siap.", mockup: "Mockup siap.", guideline: "Brand Guideline siap.", interview: "Profil brand lengkap." }[key] || "Selesai.");

  // Putar ulang menyusun kembali status tiap langkah dari jejak peristiwa; peristiwa lain hanya muncul di daftar aktivitas.
  function applyReplay(event) {
    const key = eventKey(event), type = event.peristiwa, info = event.rincian || {};
    if (!key) return false;
    if (key === "verifikasi") {
      replaySteps.verifikasi.status = type === "verifikasi_selesai" ? "selesai" : "menunggu-anda";
      replaySteps.verifikasi.pesan = { verifikasi_manual: "Hasil cek manual dicatat.",
        verifikasi_selesai: `Hasil: ${VERIFY_STATUS[info.status] || info.status}.` }[type] || "";
      return true;
    }
    if (type === "proyek_selesai") {
      replaySteps.orchestrator.status = "selesai";
      replaySteps.orchestrator.pesan = "Paket brand dikirim ke klien.";
      return true;
    }
    if (key === "orchestrator") return false;
    const step = replaySteps[key];
    if (type === "mulai") { step.status = "berjalan"; step.pesan = workText(key, info); return true; }
    if (DONE_EVENTS.has(type)) { step.status = "selesai"; step.pesan = doneText(key, event); return true; }
    if (type === "gagal") { step.status = "gagal"; step.pesan = "Mengalami kegagalan."; return true; }
    return false;
  }

  function resetReplay() {
    replayToken += 1;
    replaying = false;
    replayFeed = [];
    replaySteps = null;
  }

  async function startReplay() {
    if (replaying || !lastState || !events.length) return;
    const token = ++replayToken;
    replaying = true;
    replayFeed = [];
    replaySteps = blankSteps();
    render();
    for (const event of events) {
      if (token !== replayToken) return;
      replayFeed.push(event);
      const changed = applyReplay(event);
      render();
      await wait(changed ? 800 : 350);
    }
    if (token !== replayToken) return;
    resetReplay();
    render();
  }

  function stopReplay() {
    resetReplay();
    render();
  }

  function update(state, newEvents) {
    if (!root) return;
    const id = state ? state.id : null;
    let fresh = true;
    if (id !== projectId) {
      projectId = id;
      selected = null;
      if (scene) scene.select(null);
      lastSignature = "";
      previous = {};
      events = [];
      seenAt = [];
      fresh = false;
      resetReplay();
      for (const row of Object.values(rows)) row.setAttribute("aria-pressed", "false");
    }
    lastState = state;
    // Jejak hanya bertambah; respons terlambat yang lebih pendek dari yang sudah diterima diabaikan.
    if (Array.isArray(newEvents) && newEvents.length >= events.length) {
      // Peristiwa yang sudah ada saat proyek dibuka dianggap lama (tanpa animasi); yang datang sesudahnya diberi waktu terima.
      const now = performance.now();
      for (let i = seenAt.length; i < newEvents.length; i += 1) seenAt[i] = fresh && events.length ? now : 0;
      events = newEvents;
    }
    render();
    renderBoard();
  }

  // Daftar proyek dari app.js (dibaca berkala) untuk papan proyek.
  function setProjects(list) {
    projects = Array.isArray(list) ? list : [];
    if (root) renderBoard();
  }

  // Dipanggil saat tampilan disembunyikan agar putar ulang berhenti.
  function pause() {
    if (scene) scene.pause();
    stopTicker();
    if (!replaying) return;
    resetReplay();
    if (root) render();
  }

  return { init(dependencies) { d = dependencies; }, mount, update, pause, setProjects, refreshToolbar: () => syncToolbar() };
})();
