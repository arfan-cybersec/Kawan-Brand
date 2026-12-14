"use strict";
const $ = (id) => document.getElementById(id);
const SVG_NS = "http://www.w3.org/2000/svg";
const ICONS = {
  plus: "M12 5v14M5 12h14", download: "M12 4v11m0 0 4-4m-4 4-4-4M5 20h14", doc: "M7 3h7l4 4v14H7zM14 3v5h5",
  trash: "M4 7h16M9 7V4h6v3m-8 0 1 13h8l1-13", copy: "M9 9h10v11H9zM5 15V4h10", check: "m5 12 5 5 9-10",
  image: "M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4", palette: "M12 3a9 9 0 1 0 0 18c1.4 0 2-1 1.5-2s0-2 1.5-2h2a3 3 0 0 0 3-3A9 9 0 0 0 12 3zM7.5 11h.01M10 7.5h.01M14 7.5h.01",
  shield: "M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6z", spark: "M12 4v16M5.1 8l13.8 8M18.9 8 5.1 16", alert: "M12 4 3 20h18zM12 10v4m0 3v.01",
  arrow: "M5 12h14m-6-6 6 6-6 6", layers: "M12 3 3 8l9 5 9-5zM3 13l9 5 9-5", folder: "M3 6h7l2 2h9v11H3z", chat: "M21 11a8 8 0 0 1-8 8H7l-4 3V11a9 9 0 0 1 18 0z",
  users: "M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM3 20a6 6 0 0 1 12 0M16 5a3 3 0 0 1 0 6m2 4a5 5 0 0 1 3 5",
  play: "M7 4.5v15l12-7.5z", stop: "M6 6h12v12H6z", tag: "M3 12V4h8l10 10-8 8zM7.5 8.5h.01",
  compass: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM15.5 8.5l-2 5-5 2 2-5z",
  refresh: "M20 11a8 8 0 0 0-14.5-4M4 4v4h4M4 13a8 8 0 0 0 14.5 4M20 20v-4h-4",
  office: "M4 21V6l8-3 8 3v15M3 21h18M9 9h.01M15 9h.01M9 13h.01M15 13h.01M10 21v-4h4v4", close: "M6 6l12 12M18 6 6 18",
};
const STATUS = {
  wawancara: ["Wawancara", "warn"], memilih_konsep: ["Pilih konsep logo", "warn"],
  qc_gagal: ["Pemeriksaan perlu keputusan", "bad"], perlu_tindakan: ["Perlu tindakan", "bad"], selesai: ["Selesai", "ok"],
  memproses: ["Agent bekerja", "work"],
};
const PHASES = ["Wawancara", "Strategi brand", "Logo", "Paket brand", "Verifikasi Brand"];
const CHECK_LABEL = { lulus: "Lulus", peringatan: "Catatan", gagal: "Gagal", manual: "Periksa manual" };
const QC_LABEL = { lulus: "Pemeriksaan lulus", lulus_dengan_catatan: "Lulus dengan catatan", gagal: "Pemeriksaan gagal" };
const PDKI_URL = "https://pdki-indonesia.dgip.go.id";
const FILE_GROUPS = [["svg", "Vektor (SVG)"], ["png", "Gambar transparan (PNG)"], ["favicon", "Favicon dan ikon aplikasi"], ["media_sosial", "Foto profil media sosial"]];
const TABS = [["ikhtisar", "Beranda Proyek"], ["logo", "Logo"], ["warna", "Warna dan font"], ["mockup", "Mockup"], ["berkas", "Berkas"], ["verifikasi", "Verifikasi Brand"]];
// Verifikasi Brand: cek nama dan keabsahan hasil agent AI, lalu pencatatan pendaftaran merek.
const VERIFY_LABEL = { lulus: "Lulus", lulus_dengan_catatan: "Lulus dengan catatan", gagal: "Perlu perbaikan" };
const VERIFY_TONE = { lulus: "ok", lulus_dengan_catatan: "warn", gagal: "bad" };
const CHECK_TONE = { lulus: "ok", peringatan: "warn", gagal: "bad", manual: "subtle" };
const MANUAL_OPTIONS = [["belum", "Belum diperiksa"], ["aman", "Aman: tidak ada yang sama"], ["terpakai", "Sudah dipakai pihak lain"], ["mirip", "Ada yang mirip"]];
const DOMAIN_LABEL = { bebas: ["Bebas", "ok"], terdaftar: ["Terdaftar", "bad"], tidak_diketahui: ["Tidak terjawab", "subtle"] };
const VERIFY_SCOPE = [["Nama brand", ["Domain .com, .id, .co.id, .my.id, dan .net lewat RDAP resmi", "Daya pembeda nama dan kata yang terlalu umum",
  "Kemiripan dengan merek terkenal dan kata yang diatur", "Penelusuran agen: arsip web dan profil publik TikTok; bukan pencarian langsung di register merek"]],
["Hasil kerja agent", ["Lisensi font pada logo dan Brand Guideline", "Keunikan ikon dibanding logo klien lain", "Klaim pada teks brand yang perlu bukti",
  "Pemeriksaan teknis logo, asal pembuatan, dan sidik berkas"]]];
const APPLICANTS = [["umk", "Usaha Mikro dan Kecil (wajib surat keterangan UMK)"], ["umum", "Umum (perorangan atau badan usaha)"]];
const REGISTRATION_LABEL = { diajukan: ["Diajukan ke DJKI", "warn"], terdaftar: ["Terdaftar", "ok"], ditolak: ["Ditolak DJKI", "bad"] };
const HOME_COLUMNS = [
  ["Wawancara langsung", "Konsultan mewawancarai klien tatap muka atau online, lalu mencatat hasilnya di formulir."],
  ["Tim agent dan modul otomatis", "Strategi, palet, dan konsep logo disusun agent; berkas ekspor, mockup, dan Brand Guideline dibuat modul kode."],
  ["Cek nama dan pendaftaran merek", "Agen mencari petunjuk pemakaian nama dan merangkum buktinya. Pengajuan resmi ke DJKI tetap terpisah."],
];
const VERIFY_FLOW = [
  "Simpan hasil wawancara. Cek nama dapat dijalankan sejak itu, tanpa menunggu logo selesai.",
  "Klik Jalankan agen verifikasi. Agen mencatat sumber, bukti yang ditemukan, serta kanal yang belum terverifikasi.",
  "Nama sudah dipakai: beri tahu klien dan ganti nama. Nama aman: daftarkan ke DJKI lalu catat nomor permohonannya.",
];
// Wawancara dilakukan konsultan secara langsung (bukan AI); hasilnya dicatat di formulir ini.
const INTERVIEW_METHODS = { tatap_muka: "Tatap muka", online: "Daring" };
const INTERVIEW_FIELDS = [
  ["nama_usaha", "Nama usaha", "Contoh: Kopi Senja", 40, true],
  ["bidang", "Bidang usaha", "Contoh: kedai kopi", 200, true],
  ["produk", "Produk atau layanan utama", "Contoh: kopi susu dan roti bakar", 200, true],
  ["target_pasar", "Target pelanggan", "Contoh: mahasiswa dan pekerja muda", 200, false],
  ["gaya", "Gaya visual yang diinginkan", "Contoh: minimalis, hangat", 300, false],
  ["warna_dihindari", "Warna yang dihindari", "Contoh: merah, ungu", 300, false],
  ["cerita", "Cerita atau makna nama usaha", "Contoh: Larasati adalah nama nenek pendiri yang membatik tulis sejak 1970", 300, false],
  ["pesaing", "Pesaing utama", "Contoh: Batik Keris, Danar Hadi", 300, false],
  ["kesan_dihindari", "Kesan yang harus dihindari", "Contoh: murahan, kekanak-kanakan", 300, false],
];
const LIST_INPUTS = new Set(["gaya", "warna_dihindari", "pesaing", "kesan_dihindari"]);
// Batas jumlah butir per daftar, sama dengan batas di server (app/api/routes.py, InterviewIn).
const LIST_LIMITS = { pesaing: 6, kesan_dihindari: 6 };
const INTERVIEWER_KEY = "kawanbrand.pewawancara";
// Label ramah untuk rancangan konsep logo (lihat app/agents/logo_plan.py).
const LABEL_KOMPOSISI = { stacked: "Simbol di atas nama", horizontal: "Simbol di samping nama", emblem: "Segel berisi nama", plakat: "Label memanjang", kata: "Nama besar dengan garis hias", ribbon: "Simbol di atas pita nama", blok: "Kotak ikon dan kotak nama", apit: "Simbol di tengah, nama di kedua sisi", kartu: "Kartu berbingkai dengan lencana di tepinya", tingkat: "Nama dua tingkat di samping simbol" };
const LABEL_LENCANA = { none: "Tanpa lencana", circle: "Lencana bulat", ring: "Lencana bercincin", octagon: "Lencana segi delapan", square: "Lencana kotak", hex: "Lencana segi enam", shield: "Lencana perisai", arch: "Lencana lengkung", hexv: "Lencana segi enam tegak", pentagon: "Lencana segi lima", diamond: "Lencana belah ketupat", scallop: "Lencana segel bergerigi" };
// Susunan yang membuat wadahnya sendiri, sehingga lencana tidak ditampilkan sebagai keterangan tersendiri.
const TANPA_LENCANA = ["plakat", "blok"];
const GATE_STATUSES = ["memilih_konsep", "qc_gagal", "selesai"];
let current = null;
let busy = false;
let tab = "ikhtisar";
let lastStatus = null;
// Studio ada di "/" dan Agent (kantor 3D) di "/agent"; keduanya memakai index.html yang sama dan berpindah tanpa memuat ulang.
const AGENT_PAGE_PATH = () => location.pathname.replace(/\/+$/, "") === "/agent";
let view = AGENT_PAGE_PATH() ? "office" : "studio";
let watching = 0;
// Teks yang sedang dikirim ke Orchestrator dan isian formulir wawancara disimpan agar tidak hilang bila permintaan gagal
// dan tampilan digambar ulang.
let orchDraft = "";
let interviewDraft = null;
// Isian cek manual Verifikasi Brand yang belum disimpan (kunci: proyek dan kanal), agar tidak hilang saat tampilan digambar ulang.
const manualDraft = {};
const POLL_MS = 800;
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function icon(name, size = 18) {
  const svg = document.createElementNS(SVG_NS, "svg");
  for (const [key, value] of Object.entries({ viewBox: "0 0 24 24", width: size, height: size, fill: "none", stroke: "currentColor",
    "stroke-width": 1.8, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true", class: `icon icon-${name}` })) svg.setAttribute(key, value);
  const path = document.createElementNS(SVG_NS, "path");
  path.setAttribute("d", ICONS[name]);
  svg.append(path);
  return svg;
}

function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "text") node.textContent = value;
    else if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child.nodeType ? child : document.createTextNode(String(child)));
  }
  return node;
}

async function api(path, method = "GET", body) {
  const response = await fetch(`/api${path}`, {
    method, headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.pesan || "Permintaan gagal. Periksa layanan lalu coba lagi.");
  return data;
}

function toast(text, kind = "info") {
  const box = h("div", { class: `toast ${kind}` }, h("span", { class: "icon-wrap" }, icon(kind === "error" ? "alert" : "check")), h("span", { text }),
    h("button", { type: "button", class: "ghost small", "aria-label": "Tutup pesan", onclick: () => box.remove() }, icon("close", 14)));
  $("toasts").append(box);
  setTimeout(() => box.remove(), kind === "error" ? 10000 : 5000);
}

async function act(label, work) {
  if (busy) return;
  busy = true;
  $("busy-text").textContent = label;
  $("busy").hidden = false;
  $("loadbar").hidden = false;
  // Tombol navigasi dan alur kerja (data-keep) tetap aktif agar kemajuan agent bisa dipantau saat proses berjalan.
  const locked = [...document.querySelectorAll("button:not(:disabled):not([data-keep])")];
  locked.forEach((button) => { button.disabled = true; });
  watchProject();
  try {
    const result = await work();
    if (result) current = result;
  } catch (error) {
    toast(error.message, "error");
  } finally {
    busy = false;
    watching += 1;
    $("busy").hidden = true;
    $("loadbar").hidden = true;
    locked.forEach((button) => { if (button.isConnected) button.disabled = false; });
    render();
    await loadProjects();
  }
}

// Selama agent bekerja, status proyek dibaca berkala (dan jejaknya bila Alur kerja terbuka) agar kemajuan tampil langsung.
async function watchProject() {
  const token = ++watching;
  while (token === watching) {
    await sleep(POLL_MS);
    if (token !== watching || !current) return;
    const id = current.id;
    try {
      // Di Alur kerja, status dan jejak dibaca dalam satu permintaan agar keduanya konsisten.
      const data = await api(`/proyek/${id}${view === "office" ? "?jejak=true" : ""}`);
      if (token !== watching || !current || current.id !== id) return;
      const { jejak, ...state } = data;
      current = state;
      if (!busy && state.status !== "memproses") {
        render();
        await loadProjects();
        return;
      }
      renderLive(jejak ? data : null);
    } catch {
      if (!busy) return;
    }
  }
}

function renderLive(snapshot) {
  renderTopbar();
  renderStepper();
  const running = Object.values(current.langkah).find((step) => step.status === "berjalan");
  if (running && busy) $("busy-text").textContent = `${running.nama} sedang bekerja...`;
  refreshOffice(snapshot);
}

// Versi aset: berubah bila konsep, revisi, konsep terpilih, paket, atau verifikasi berubah, sehingga gambar lama di cache peramban
// tidak pernah tampil, tetapi gambar yang sama tidak diunduh ulang setiap kali tab berpindah.
function assetVersion(state) {
  const parts = [state.status, state.konsep_terpilih, state.revisi && state.revisi.terpakai, state.qc && state.qc.waktu,
    (state.konsep || []).map((c) => `${c.id}${c.versi}`).join(""), state.verifikasi && state.verifikasi.hasil && state.verifikasi.hasil.waktu];
  let hash = 0;
  for (const ch of JSON.stringify(parts)) hash = (Math.imul(hash, 31) + ch.charCodeAt(0)) | 0;
  return (hash >>> 0).toString(36);
}
const asset = (path, download = false) => `/api/proyek/${current.id}/aset/${path}?v=${assetVersion(current)}${download ? "&unduh=1" : ""}`;
const projectName = (state) => (state.profil && state.profil.nama_usaha) || "Proyek baru";
const statusTone = (status) => (STATUS[status] || ["", ""])[1];

function openLightbox(src, title) {
  $("lightbox-title").textContent = title;
  $("lightbox-image").src = src;
  $("lightbox-image").alt = title;
  $("lightbox").showModal();
}
$("lightbox-close").addEventListener("click", () => $("lightbox").close());

// Dialog konfirmasi bergaya aplikasi, pengganti window.confirm yang menampilkan alamat server ("127.0.0.1:8000 says").
// Untuk tindakan berbahaya tombol Batal yang mendapat fokus, agar Enter tidak langsung menghapus.
function confirmDialog({ title, message, confirmLabel = "Lanjutkan", cancelLabel = "Batal", danger = false }) {
  return new Promise((resolve) => {
    let result = false;
    const dialog = h("dialog", { class: "confirm-dialog", "aria-labelledby": "confirm-title", "aria-describedby": "confirm-message" });
    const finish = (value) => { result = value; dialog.close(); };
    const cancel = h("button", { type: "button", class: "ghost", onclick: () => finish(false) }, cancelLabel);
    const ok = h("button", { type: "button", class: danger ? "danger-solid" : "primary", onclick: () => finish(true) }, confirmLabel);
    dialog.append(
      h("div", { class: "confirm-body" },
        h("span", { class: `confirm-icon${danger ? " is-danger" : ""}`, "aria-hidden": "true" }, icon(danger ? "trash" : "alert", 20)),
        h("div", {}, h("h2", { id: "confirm-title", text: title }), h("p", { id: "confirm-message", text: message }))),
      h("div", { class: "confirm-actions" }, cancel, ok));
    dialog.addEventListener("click", (event) => { if (event.target === dialog) finish(false); });
    dialog.addEventListener("cancel", (event) => { event.preventDefault(); finish(false); });
    dialog.addEventListener("keydown", (event) => { if (event.key === "Escape") { event.preventDefault(); finish(false); } });
    dialog.addEventListener("close", () => { dialog.remove(); resolve(result); });
    document.body.append(dialog);
    dialog.showModal();
    (danger ? cancel : ok).focus();
  });
}
document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") return;
  if ($("lightbox").open) $("lightbox").close();
  else if ($("project-menu").open) { $("project-menu").open = false; $("project-menu").querySelector("summary").focus(); }
});
document.addEventListener("click", (event) => { if ($("project-menu").open && !$("project-menu").contains(event.target)) $("project-menu").open = false; });
$("lightbox").addEventListener("click", (event) => { if (event.target === $("lightbox")) $("lightbox").close(); });
$("lightbox").addEventListener("close", () => { $("lightbox-image").removeAttribute("src"); });

async function loadProjects() {
  const dateLabel = (iso) => new Date(iso).toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric" });
  const list = await api("/proyek");
  Office.setProjects(list);
  const box = $("project-list");
  box.replaceChildren();
  $("project-count").textContent = list.length ? String(list.length) : "";
  if (!list.length) box.append(h("p", { class: "muted", text: "Belum ada proyek." }));
  for (const item of list) {
    box.append(h("button", {
      type: "button", class: "project-item", "aria-current": String(Boolean(current && current.id === item.id)),
      onclick: () => {
        $("project-menu").open = false;
        if (view === "beranda") setView("studio", false);
        act("Membuka proyek...", () => api(`/proyek/${item.id}`));
      },
    }, h("span", { class: `status-dot ${statusTone(item.status)}`, "aria-hidden": "true" }),
    h("span", {}, h("strong", { text: item.nama }), h("small", { text: `${(STATUS[item.status] || [item.status])[0]} \u00b7 ${dateLabel(item.dibuat)}` }))));
  }
}

// Hasil Verifikasi Brand yang masih berlaku; ini langkah terakhir pada tahapan proyek.
const verified = (state) => Boolean(state.verifikasi && state.verifikasi.hasil && !state.verifikasi.usang);

function phaseIndex(state) {
  const map = { wawancara: 0, memilih_konsep: 2, qc_gagal: 2 };
  if (state.status === "selesai") return verified(state) ? 5 : 4;
  if (state.status in map) return map[state.status];
  if (!state.profil) return 0;
  if (!state.strategi || !state.arah || !state.warna) return 1;
  if (!state.konsep || !state.varian || !state.qc) return 2;
  return 3;
}

function modeLabel(mode) {
  const text = mode.model_bahasa === "mock" ? "Mode demo" : "";
  return text;
}

// Beranda selalu menampilkan halaman sambutan; proyek yang sedang dibuka tetap diingat untuk kembali lewat Studio.
const shownProject = () => (view === "beranda" ? null : current);

function renderTopbar() {
  const verifying = view === "verifikasi";
  const monitoring = view === "office";
  const current = shownProject();
  $("project-title").textContent = current ? projectName(current) : verifying ? "Verifikasi Brand" : monitoring ? "Agent" : "Selamat datang";
  $("crumb").textContent = verifying ? (current ? "Verifikasi Brand" : "Fitur utama") : current ? "Proyek brand" : monitoring ? "Pemantauan alur kerja" : "Studio logo dan branding";
  document.title = verifying ? `Verifikasi Brand${current ? `: ${projectName(current)}` : ""} | Kawan Brand`
    : monitoring ? `Agent${current ? `: ${projectName(current)}` : ""} | Kawan Brand`
    : current ? `${projectName(current)} | Kawan Brand` : "Kawan Brand | Logo, Branding, dan Verifikasi Brand";
  const [label, tone] = current ? STATUS[current.status] || [current.status, ""] : ["", ""];
  $("badge-status").textContent = label;
  $("badge-status").className = "badge " + tone;
  $("badge-mode").textContent = current ? modeLabel(current.mode) : "";
  $("badge-mode").hidden = !$("badge-mode").textContent;
  $("top-buttons").replaceChildren(...(current ? [h("button", { type: "button", class: "ghost small danger", disabled: busy, onclick: removeProject }, icon("trash", 16), "Hapus")] : []));
  // Pada Beranda rancangan tidak menandai menu Studio; penanda lime baru muncul saat sebuah proyek dibuka.
  document.querySelector('.nav-item[data-view="studio"]').classList.toggle("is-home", view === "studio" && !current);
}

function renderStepper() {
  const current = shownProject();
  const box = $("stepper");
  box.hidden = !current;
  $("konten").classList.toggle("has-stepper", Boolean(current));
  box.replaceChildren();
  if (!current) return;
  const index = phaseIndex(current);
  for (const [position, label] of PHASES.entries()) {
    const done = position < index;
    const active = position === index;
    const failed = active && ["perlu_tindakan", "qc_gagal"].includes(current.status);
    box.append(h("div", { class: `step${done ? " done" : ""}${active ? " current" : ""}${failed ? " error" : ""}`, "aria-current": active ? "step" : null },
      h("span", { class: "step-no" }, done ? icon("check", 14) : failed ? "!" : String(position + 1)), h("span", { class: "label", text: label })));
  }
}

// Beranda mengikuti rancangan: sambutan di kiri, pola titik di kanan, dan tiga kolom di bawah; kolom ketiga mengarah ke fitur utama.
function welcome() {
  return [
    h("div", { class: "card welcome" },
      h("div", { class: "hero-dots", "aria-hidden": "true" }),
      h("div", { class: "welcome-copy" },
        h("h2", { text: "Bangun brand dari nol, dengan Anda sebagai pengambil keputusan" }),
        h("p", { text: "Konsultan mewawancarai klien secara langsung, tatap muka atau online, lalu mengisi hasilnya di sini. Tim agent menyusun strategi, palet, dan logo; modul otomatis mengekspor berkas, membuat mockup, dan menyusun Brand Guideline. Alur berhenti di setiap keputusan penting." }),
        h("button", { type: "button", class: "primary hero-cta", onclick: createProject }, "Mulai Proyek", icon("arrow", 20))),
      h("ol", { class: "hero-cols", "aria-label": "Cara kerja" }, HOME_COLUMNS.map(([title, text], index) => {
        const last = index === HOME_COLUMNS.length - 1;
        return h("li", { class: last ? "featured" : null }, h("strong", { text: title }), h("p", { text }),
          last ? h("button", { type: "button", class: "col-link", onclick: () => setView("verifikasi") }, "Lihat cek nama brand", icon("arrow", 16)) : null);
      }))),
  ];
}

function typingBubble(who) {
  return h("div", { class: "bubble from-agent typing", role: "status", "aria-label": `${who} sedang mengetik` }, h("i"), h("i"), h("i"));
}

function interviewCard() {
  if (!interviewDraft || interviewDraft.id !== current.id) interviewDraft = { id: current.id, values: {} };
  const saved = interviewDraft.values;
  const got = current.wawancara.terisi || {};
  const valueOf = (key) => saved[key] ?? (Array.isArray(got[key]) ? got[key].join(", ") : got[key] || "");
  const textField = (key, label, placeholder, max, required, hint) => {
    // Cerita bisa beberapa kalimat, jadi memakai kotak teks bertingkat; isinya diisi lewat teks, bukan atribut value.
    const story = key === "cerita";
    const input = h(story ? "textarea" : "input", { id: `iv-${key}`, name: key, type: story ? null : "text", rows: story ? "3" : null,
      maxlength: String(max), required, autocomplete: "off", placeholder, value: story ? null : valueOf(key), text: story ? valueOf(key) : null,
      "aria-describedby": hint ? `iv-${key}-hint` : null, oninput: () => { saved[key] = input.value; } });
    return h("div", {}, h("label", { for: `iv-${key}` }, label, required ? null : h("small", { text: " (opsional)" })), input,
      hint ? h("p", { class: "field-hint", id: `iv-${key}-hint`, text: hint }) : null);
  };
  const chosen = saved.cara || "tatap_muka";
  const methods = h("fieldset", { class: "iv-methods" }, h("legend", { text: "Media wawancara" }),
    Object.entries(INTERVIEW_METHODS).map(([value, label]) => h("label", { class: "iv-method" },
      h("input", { type: "radio", name: "cara", value, required: true, checked: value === chosen, onchange: () => { saved.cara = value; } }), label)));
  saved.pewawancara ??= localStorage.getItem(INTERVIEWER_KEY) || "";
    const hints = { nama_usaha: "Wajib diisi. Jika klien belum memiliki nama usaha, tetapkan bersama klien selama wawancara (nama sementara diperbolehkan).",
    gaya: "Pisahkan setiap gaya dengan koma.", warna_dihindari: "Pisahkan setiap warna dengan koma.",
    cerita: "Bahan terpenting agar logo khas dan tidak generik: arti nama, asal-usul, atau keunggulan yang membedakan usaha.",
    pesaing: "Pisahkan dengan koma. Logo dirancang agar berbeda dari pesaing.", kesan_dihindari: "Pisahkan setiap kesan dengan koma." };
  const form = h("form", { class: "iv-form", onsubmit: (event) => {
    event.preventDefault();
    if (busy) return;
    const data = new FormData(form);
    const body = { cara: data.get("cara"), pewawancara: data.get("pewawancara").trim() };
    for (const [key] of INTERVIEW_FIELDS) {
      const text = data.get(key).trim();
      body[key] = LIST_INPUTS.has(key)
        ? text.split(/[,;\n]/).map((item) => item.trim()).filter(Boolean).slice(0, LIST_LIMITS[key] || 8) : text;
    }
    act("Menyimpan hasil wawancara...", async () => {
      const result = await api(`/proyek/${current.id}/wawancara`, "POST", body);
      localStorage.setItem(INTERVIEWER_KEY, body.pewawancara);
      interviewDraft = null;
      return result;
    });
  } }, methods,
  h("div", { class: "grid cols-2" }, textField("pewawancara", "Nama konsultan", "Nama lengkap konsultan", 60, true),
    INTERVIEW_FIELDS.map(([key, label, placeholder, max, required]) => textField(key, label, placeholder, max, required, hints[key]))),
  h("div", { class: "actions" }, h("button", { type: "submit", class: "primary" }, "Simpan hasil wawancara", icon("arrow", 16))));
  return h("div", { class: "card" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Catat Wawancara Klien" }),
    h("p", { text: "Isi formulir ini berdasarkan percakapan Anda dengan klien. Untuk wawancara melalui Zoom atau Google Meet, pilih Daring." }))), form);
}

function interviewSummaryCard() {
  const interview = current.wawancara?.langsung;
  if (!interview) return null;
  const notes = interview.catatan || current.profil;
  const missing = "Tidak dicatat";
  const line = (label, text) => h("p", {}, h("strong", { text: `${label}: ` }), text || missing);
  return h("section", { class: "card iv-summary" },
    h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Ringkasan Wawancara Klien" }),
      h("p", {}, h("strong", { text: notes.nama_usaha })),
      h("p", { class: "muted", text: `Pewawancara: ${interview.pewawancara} · Media: ${INTERVIEW_METHODS[interview.cara]}` }))),
    !interview.catatan ? h("p", { class: "field-hint", text: "Proyek lama: ringkasan memakai profil tersimpan yang dapat memuat nilai bawaan." }) : null,
    h("div", { class: "grid" },
      h("div", {}, h("h3", { text: "Tentang usaha" }), line("Bidang", notes.bidang), line("Produk atau layanan", notes.produk)),
      h("div", {}, h("h3", { text: "Target pelanggan" }), h("p", { text: notes.target_pasar || missing })),
      h("div", {}, h("h3", { text: "Preferensi visual" }), line("Gaya yang disukai", notes.gaya.join(", ")),
        line("Warna yang dihindari", notes.warna_dihindari.join(", "))),
      h("div", {}, h("h3", { text: "Pembeda merek" }), line("Cerita atau makna nama", notes.cerita),
        line("Pesaing", (notes.pesaing || []).join(", ")), line("Kesan yang dihindari", (notes.kesan_dihindari || []).join(", ")))));
}

function orchestratorCard() {
  const notes = current.orkestrator;
  if (!notes || !notes.pesan.length) return null;
  const canWrite = current.mode.model_bahasa !== "mock" && GATE_STATUSES.includes(current.status);
  const thread = h("div", { class: "chat thread", role: "log", "aria-label": "Percakapan dengan Orchestrator" }, notes.pesan.map((item) => h("div", {
    class: `bubble ${item.dari === "klien" ? "from-user" : "from-agent"}` },
  item.dari === "klien" ? null : h("span", { class: "bubble-name", text: "Orchestrator Agent" }), item.isi)));
  const plan = notes.arahan ? h("details", { class: "orch-plan" }, h("summary", { text: "Arahan Orchestrator untuk tim" }),
    h("ul", { class: "list" }, [
      notes.arahan.strategist ? h("li", {}, h("strong", { text: "Brand Strategist: " }), notes.arahan.strategist) : null,
      notes.arahan.logo_designer ? h("li", {}, h("strong", { text: "Logo Designer: " }), notes.arahan.logo_designer) : null,
      ...(notes.arahan.perhatian || []).map((text) => h("li", {}, h("strong", { text: "Perhatian: " }), text)),
    ])) : null;
  let form = null;
  if (canWrite) {
    const input = h("input", { id: "orch-input", type: "text", maxlength: "300", required: true, autocomplete: "off", value: orchDraft,
      placeholder: "mis. saya suka yang kedua, tapi warnanya lebih hangat" });
    const suggestions = [notes.rekomendasi ? `Saya pilih konsep ${notes.rekomendasi}` : null, "Jelaskan beda keempat konsep"].filter(Boolean);
    form = h("form", { class: "chat-form", onsubmit: (event) => {
      event.preventDefault();
      const text = input.value.trim();
      if (!text || busy) return;
      orchDraft = text;
      thread.append(h("div", { class: "bubble from-user", text }), typingBubble("Orchestrator"));
      thread.scrollTop = thread.scrollHeight;
      input.value = "";
      act("Orchestrator membaca pesan Anda...", async () => {
        const result = await api(`/proyek/${current.id}/arahan`, "POST", { pesan: text });
        orchDraft = "";
        return result;
      });
    } }, h("div", { class: "chips", "aria-label": "Saran pesan" }, suggestions.map((text) => h("button", { type: "button", class: "chip", onclick: () => { input.value = text; input.focus(); } }, text))),
    h("div", { class: "chat-row" }, h("div", {}, h("label", { for: "orch-input", text: "Pesan untuk Orchestrator" }), input), h("button", { type: "submit", class: "primary" }, "Kirim", icon("arrow", 16))));
  }
  queueMicrotask(() => { thread.scrollTop = thread.scrollHeight; });
  return h("div", { class: "card orchestrator" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Orchestrator Agent" }),
    h("p", { text: "Koordinator proyek. Memberi arahan ke tim, menyajikan konsep, dan menafsirkan pesan Anda untuk memilih atau merevisi konsep." }))), thread, plan, form);
}

function strategyCard() {
  const s = current.strategi;
  const w = current.warna;
  const strip = w ? h("div", { class: "swatch-row", "aria-label": "Palet merek" }, w.palet.map((c) => {
    const dot = h("i", { title: `${c.nama} ${c.hex}` }); dot.style.backgroundColor = c.hex;
    return h("span", { class: "swatch-chip" }, dot, c.hex);
  })) : null;
  return h("div", { class: "card" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Strategi Brand dari AI" }),
    h("p", { text: current.mode.model_bahasa === "mock" ? "Contoh strategi dalam mode simulasi, bukan hasil model AI." : "Rekomendasi AI berdasarkan wawancara, sebagai dasar untuk logo, mockup, dan Brand Guideline." }))),
  h("p", { class: "quote", text: s.positioning }),
  h("div", { class: "grid cols-2" },
    h("div", {}, h("h3", { text: "Nilai brand" }), h("div", { class: "pill-list" }, s.nilai.map((v) => h("span", { class: "pill", text: v })))),
    h("div", {}, h("h3", { text: "Karakter" }), h("div", { class: "pill-list" }, s.karakter.map((v) => h("span", { class: "pill", text: v }))))),
  h("h3", { text: "Pilihan tagline" }), h("ul", { class: "list" }, s.tagline.map((t) => h("li", { text: t }))),
  h("h3", { text: "Gaya bahasa" }), h("p", { class: "lead", text: s.gaya_bahasa }),
  w ? [h("h3", { text: "Palet dan font" }), strip,
    h("p", { class: "lead", text: w.tipografi.map((f) => `${f.peran}: ${f.nama}`).join(" / ") })] : null);
}

function symbolBadge(concept) {
  if (!concept.sumber_simbol) return null;
  if (concept.rancangan && concept.rancangan.simbol === "monogram") {
    return h("span", { class: "badge subtle", text: "Huruf awal", title: "Simbol berupa huruf awal nama usaha, digambar kode dengan font logo" });
  }
  const ai = concept.sumber_simbol === "ai";
  if (concept.bebas) {
    return h("span", { class: "badge ai", text: "Desain orisinal", title: "Seluruh logo (simbol, susunan, dan font) dirancang khusus tanpa templat" });
  }
  return h("span", { class: "badge " + (ai ? "ai" : "subtle"), text: ai ? "Simbol khusus" : "Simbol pustaka",
    title: ai ? "Bentuk simbol dirancang model bahasa sesuai arah desain" : "Bentuk simbol dari pustaka bentuk bawaan" });
}

function reviewBadge(concept) {
  const review = concept.tinjauan;
  if (!review) return null;
  const tone = review.skor >= 7 ? "ok" : review.skor >= 5 ? "warn" : "bad";
  return h("span", { class: `badge ${tone}`, text: `Skor desain ${review.skor}/10${review.diulang ? ", diperbaiki" : ""}`,
    title: review.diulang ? `Art Director memperbaiki simbol ini (skor awal ${review.skor_awal}/10).` : "Penilaian Art Director atas logo." });
}

function reviewNotes(concept) {
  const review = concept.tinjauan;
  if (!review || !review.masalah.length) return null;
  return h("details", {}, h("summary", { text: "Catatan Art Director" }), h("ul", { class: "list" }, review.masalah.map((text) => h("li", { text }))));
}

function conceptIdea(concept) {
  const recipe = concept.rancangan;
  if (!recipe) return h("p", { text: (current.arah.find((d) => d.id === concept.arah_id) || {}).deskripsi || "" });
  const facts = concept.bebas
    ? [`Objek: ${recipe.subjek}`, "Komposisi orisinal", concept.huruf_nama ? `Huruf: ${concept.huruf_nama}` : null].filter(Boolean)
    : [`Objek: ${recipe.subjek}`, LABEL_KOMPOSISI[recipe.komposisi], TANPA_LENCANA.includes(recipe.komposisi) ? null : LABEL_LENCANA[recipe.lencana],
      concept.huruf_nama ? `Huruf: ${concept.huruf_nama}` : null].filter(Boolean);
  return h("div", { class: "concept-idea" }, h("p", { text: recipe.gagasan }),
    h("div", { class: "pill-list concept-facts", "aria-label": "Rancangan konsep" }, facts.map((text) => h("span", { class: "pill", text }))));
}

function conceptsCard() {
  const exhausted = current.revisi.terpakai >= current.revisi.batas;
  const canChoose = ["memilih_konsep", "qc_gagal", "selesai"].includes(current.status);
  const cards = current.konsep.map((concept) => {
    const input = h("input", { type: "text", maxlength: "300", "aria-label": `Permintaan revisi untuk konsep ${concept.arah_nama}`, placeholder: "mis. lebih modern, warna lebih hangat", disabled: exhausted || !canChoose });
    const chosen = current.konsep_terpilih === concept.id;
    const recommended = !chosen && current.orkestrator && current.orkestrator.rekomendasi === concept.id;
    const palette = h("span", { class: "mini-palette", "aria-hidden": "true" }, ["primary", "secondary", "accent"].map((role) => {
      const dot = h("i"); dot.style.backgroundColor = concept.palet[role]; return dot;
    }));
    return h("article", { class: "concept" + (chosen ? " chosen" : "") },
      h("button", { type: "button", class: "concept-img", "aria-label": `Perbesar konsep ${concept.arah_nama}`, onclick: () => openLightbox(asset(concept.aset.png), `${concept.arah_nama}, versi ${concept.versi}`) },
        h("img", { src: asset(concept.aset.png), alt: `Konsep logo ${concept.arah_nama}, versi ${concept.versi}`, loading: "lazy" })),
      h("div", { class: "concept-body" },
        h("div", { class: "concept-title" }, h("strong", { text: concept.arah_nama }), h("span", { class: "badge subtle", text: `versi ${concept.versi}` }), chosen && h("span", { class: "badge ok", text: "Dipilih" }),
          recommended && h("span", { class: "badge rec", text: "Rekomendasi Orchestrator" }), symbolBadge(concept), reviewBadge(concept), palette),
        conceptIdea(concept),
        h("button", { type: "button", class: "primary", disabled: !canChoose || chosen, onclick: () => act("Logo Designer melengkapi logo, lalu modul berjalan...", () => api(`/proyek/${current.id}/konsep/${concept.id}/pilih`, "POST")) }, chosen ? "Konsep terpilih" : "Pilih konsep ini"),
        h("div", { class: "rev" }, input, h("button", { type: "button", class: "small", disabled: exhausted || !canChoose, onclick: () => {
          if (input.value.trim().length >= 3) act("Logo Designer menerapkan revisi...", () => api(`/proyek/${current.id}/revisi`, "POST", { konsep_id: concept.id, pesan: input.value.trim() }));
          else toast("Tulis permintaan revisi minimal 3 karakter.", "error");
        } }, "Minta revisi")),
        concept.mode === "raster" ? h("details", {}, h("summary", { text: "Prompt gambar" }), h("pre", { text: concept.prompt })) : reviewNotes(concept)));
  });
  return h("div", { class: "card" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Konsep logo" }),
    h("p", { text: exhausted ? "Batas revisi tercapai. Pilih salah satu konsep." : `Pilih satu konsep, atau minta revisi. ${current.revisi.terpakai} dari ${current.revisi.batas} putaran dipakai.` }))), h("div", { class: "grid cols-2" }, cards));
}

function variantsCard() {
  const labels = { ikon: "Ikon saja", teks: "Teks saja", bw_hitam: "Hitam", bw_putih: "Putih" };
  return h("div", { class: "card" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Varian logo terpilih" }),
    h("p", { text: "Versi ikon saja serta hitam dan putih untuk ruang kecil, latar gelap, dan cetak satu warna." }))),
  h("div", { class: "variants" }, Object.entries(labels).filter(([key]) => current.varian[key]).map(([key, label]) => h("figure", { class: "variant" },
    h("button", { type: "button", "aria-label": `Perbesar varian ${label}`, onclick: () => openLightbox(asset(current.varian[key].png), `Varian ${label}`) },
      h("img", { src: asset(current.varian[key].png), alt: `Varian ${label}`, loading: "lazy" })), h("figcaption", { text: label })))));
}

function qcCard() {
  const qc = current.qc;
  const tone = qc.status === "gagal" ? "bad" : qc.status === "lulus" ? "ok" : "warn";
  const actions = current.status === "qc_gagal" ? h("div", { class: "actions" },
    h("p", { class: "lead", text: "Perbaiki lewat revisi atau pilih konsep lain. Anda juga dapat melanjutkan dengan risiko sendiri." }),
    h("button", { type: "button", class: "danger", onclick: async () => { if (await confirmDialog({ title: "Lanjutkan dengan risiko?", message: "Pemeriksaan logo menemukan masalah. Baca catatan pemeriksaan terlebih dahulu sebelum melanjutkan.", confirmLabel: "Lanjutkan", danger: true })) act("Melanjutkan alur...", () => api(`/proyek/${current.id}/qc/lanjutkan`, "POST")); } }, "Lanjutkan dengan risiko")) : null;
  return h("div", { class: "card" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Pemeriksaan logo" }),
    h("p", { text: `Pemeriksaan mandiri Logo Designer pada konsep ${qc.konsep} versi ${qc.versi}` })), h("span", { class: `badge ${tone}`, text: QC_LABEL[qc.status] })),
  h("div", { class: "checks" }, qc.pemeriksaan.map((item) => h("div", { class: "check" },
    h("span", { class: `badge ${item.status === "lulus" ? "ok" : item.status === "gagal" ? "bad" : "warn"}`, text: CHECK_LABEL[item.status] }),
    h("div", {}, h("strong", { text: item.judul }), h("span", { class: "msg", text: item.detail }))))), actions);
}

function errorCard() {
  return h("div", { class: "card" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Satu langkah gagal" }),
    h("p", { text: `${current.kesalahan.agent}: ${current.kesalahan.pesan}` })), h("span", { class: "badge bad" }, icon("alert", 14), "Perlu tindakan")),
  h("button", { type: "button", class: "primary", onclick: () => act("Mengulang langkah...", () => api(`/proyek/${current.id}/lanjutkan`, "POST")) }, "Coba lagi"));
}

function heroCard() {
  const concept = current.konsep.find((item) => item.id === current.konsep_terpilih);
  const closing = current.orkestrator && [...current.orkestrator.pesan].reverse().find((item) => item.tindakan === "kirim");
  const strip = h("div", { class: "strip", "aria-hidden": "true" }, current.warna.palet.map((item) => { const cell = h("i"); cell.style.backgroundColor = item.hex; return cell; }));
  return h("div", { class: "card hero" },
    h("button", { type: "button", class: "hero-logo", "aria-label": "Perbesar logo terpilih", onclick: () => openLightbox(asset(concept.aset.png), `${projectName(current)}, ${concept.arah_nama}`) },
      h("img", { src: asset(concept.aset.png), alt: `Logo ${projectName(current)}` })),
    h("div", { class: "hero-copy" },
      h("div", {}, h("span", { class: "badge ok" }, icon("check", 14), "Paket brand siap")),
      h("h2", { text: projectName(current) }), h("p", { class: "tag", text: current.strategi.tagline[0] }),
      closing ? h("p", { class: "hero-note", text: closing.isi }) : null, strip,
      h("div", { class: "badges" }, h("span", { class: `badge ${current.qc.status === "lulus" ? "ok" : current.qc.status === "gagal" ? "bad" : "warn"}`, text: QC_LABEL[current.qc.status] }),
        h("span", { class: "badge subtle", text: `Arah ${concept.arah_nama}` })),
      h("div", { class: "actions" }, h("a", { class: "btn primary", href: `/api/proyek/${current.id}/unduh` }, icon("download", 16), "Unduh paket ZIP"),
        h("a", { class: "btn", href: asset(current.panduan.path), target: "_blank", rel: "noopener noreferrer" }, icon("doc", 16), `Brand Guideline (${current.panduan.halaman} hlm)`),
        h("button", { type: "button", onclick: () => showTab("logo") }, "Ganti konsep atau revisi"))));
}

// Perpindahan tab dan tampilan dianimasikan lewat View Transitions; peramban tanpa dukungan memakai animasi masuk biasa.
// Tampilan baru baru ditangkap setelah gambarnya siap (paling lama 300 ms), agar tidak ada kotak kosong yang berkedip.
let entering = false;
function imagesReady() {
  const pending = [...document.querySelectorAll("#stage img, #office img")].filter((img) => !img.complete).map((img) => img.decode().catch(() => {}));
  return Promise.race([Promise.all(pending), sleep(300)]);
}
function smoothly(update) {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (document.startViewTransition && !reduce) return document.startViewTransition(async () => { update(); await imagesReady(); });
  entering = !reduce;
  update();
  entering = false;
  return null;
}

// Bilah tab menempel saat digulir; tab baru dibuka dari awal isinya, bukan di posisi gulir tab sebelumnya.
function showTab(id) {
  if (id === tab) return;
  const bar = document.querySelector(".tabs");
  const stuck = bar && bar.getBoundingClientRect().top <= parseFloat(getComputedStyle(bar).top) + 1;
  smoothly(() => {
    tab = id;
    render();
    const next = document.querySelector(".tabs");
    if (stuck && next) {
      const offset = parseFloat(getComputedStyle(next).top) + next.offsetHeight + 16;
      window.scrollTo({ top: $("panel").getBoundingClientRect().top + window.scrollY - offset });
    }
  });
}

function tabsBar() {
  const list = h("div", { class: "tabs", role: "tablist", "aria-label": "Hasil proyek" }, TABS.map(([id, label]) => h("button", {
    type: "button", class: "tab", role: "tab", id: `tab-${id}`, "aria-selected": String(tab === id), "aria-controls": "panel", tabindex: tab === id ? "0" : "-1",
    onclick: () => showTab(id),
    onkeydown: (event) => {
      const keys = TABS.map((item) => item[0]);
      const next = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      if (!next) return;
      event.preventDefault();
      showTab(keys[(keys.indexOf(id) + next + keys.length) % keys.length]);
      $(`tab-${tab}`).focus();
    },
  }, label, tab === id ? h("span", { class: "tab-ink", "aria-hidden": "true" }) : null,
    id === "verifikasi" && needsVerification() ? [h("i", { class: "tab-dot", "aria-hidden": "true" }), h("span", { class: "sr-only", text: " (belum dijalankan)" })] : null)));
  return list;
}

function paletteCard() {
  const w = current.warna;
  return h("div", { class: "card" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Palet warna" }),
    h("p", { text: "Konversi CMYK hanya perkiraan tanpa profil ICC. Minta bukti cetak sebelum produksi massal." }))),
  h("div", { class: "swatches" }, w.palet.map((c) => {
    const color = h("div", { class: "swatch-color" }, h("button", { type: "button", onclick: async () => {
      try { await navigator.clipboard.writeText(c.hex); toast(`${c.hex} disalin.`, "ok"); } catch { toast("Browser tidak mengizinkan penyalinan otomatis.", "error"); }
    } }, icon("copy", 13), "Salin"));
    color.style.backgroundColor = c.hex;
    return h("div", { class: "swatch" }, color, h("div", { class: "swatch-info" }, h("em", { text: c.peran }), h("strong", { text: c.nama }), c.hex, h("br"), `RGB ${c.rgb.join(", ")}`, h("br"), `CMYK ${c.cmyk.join(", ")}`));
  })), w.peringatan.length ? h("p", { class: "callout", text: w.peringatan.join(" ") }) : null);
}

function typographyCard() {
  const w = current.warna;
  return h("div", { class: "card" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Tipografi dan kontras" }),
    h("p", { text: "Font dari katalog Google Fonts. Periksa lisensi setiap font sebelum dipakai komersial." }))),
  h("div", { class: "fonts" }, w.tipografi.map((f) => h("div", { class: "font" }, h("span", { class: "muted", text: f.peran }), h("div", { class: "name", text: f.nama }),
    h("a", { href: f.url, target: "_blank", rel: "noopener noreferrer", text: "Buka di Google Fonts" }), h("p", { class: "muted", text: f.css })))),
  h("h3", { text: "Uji kontras" }),
  h("div", { class: "table-wrap" }, h("table", {}, h("thead", {}, h("tr", {}, ["Contoh", "Pasangan", "Rasio", "Hasil"].map((t) => h("th", { text: t })))),
    h("tbody", {}, w.kontras.map((r) => {
      const sample = h("span", { class: "sample", text: "Aa" }); sample.style.backgroundColor = r.latar; sample.style.color = r.teks;
      return h("tr", {}, h("td", {}, sample), h("td", { text: r.keterangan }), h("td", { text: `${r.rasio}:1` }),
        h("td", {}, h("span", { class: `badge ${r.lulus_aa ? "ok" : r.lulus_aa_teks_besar ? "warn" : "bad"}`, text: r.lulus_aa ? "Lulus AA" : r.lulus_aa_teks_besar ? "Hanya teks besar" : "Tidak disarankan" })));
    })))), h("ul", { class: "list" }, w.catatan.map((t) => h("li", { text: t }))));
}

function pdkiCard() {
  const url = (current.panduan && current.panduan.pdki_url) || PDKI_URL;
  const nice = current.panduan && current.panduan.kelas_nice;
  const steps = ["Buka PDKI, lalu pilih menu Merek.", "Cari nama merek Anda beserta variasi ejaannya.",
    `Periksa merek yang mirip pada kelas barang atau jasa yang sama${nice && nice.length ? ` (perkiraan kelas Nice: ${nice.join(", ")}; verifikasi sebelum mendaftar)` : ""}.`,
    "Bila ada yang mirip, pertimbangkan nama atau logo lain, atau konsultasikan dengan konsultan Kekayaan Intelektual."];
  return h("div", { class: "card" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Cek merek di PDKI" }),
    h("p", { text: "Kawan Brand tidak mencari merek terdaftar. PDKI milik DJKI adalah sumber resmi untuk memeriksanya." }))),
  h("ol", { class: "list" }, steps.map((text) => h("li", { text }))),
  h("div", { class: "actions" }, h("a", { class: "btn primary", href: url, target: "_blank", rel: "noopener noreferrer" }, icon("shield", 16), "Buka PDKI (DJKI)")),
  h("div", { class: "info-tip" }, icon("doc", 18), h("div", {}, h("strong", { text: "Catatan" }), h("p", { text: "Tautan PDKI ini juga tercantum di halaman terakhir Brand Guideline. Hasil pencarian di PDKI membantu Anda menilai nama, tetapi bukan nasihat hukum." }))));
}

function checkList(items) {
  return h("div", { class: "checks" }, items.map((item) => h("div", { class: "check" },
    h("span", { class: `badge ${CHECK_TONE[item.status]}`, text: item.id.startsWith("agen_") && item.status === "manual" ? "Belum terverifikasi" : CHECK_LABEL[item.status] }),
    h("div", {}, h("strong", { text: item.judul }), h("span", { class: "msg", text: item.detail }),
      item.bukti ? h("a", { href: item.bukti, target: "_blank", rel: "noopener noreferrer", text: "Lihat bukti sumber" }) : null,
      item.saran && item.status !== "lulus" ? h("span", { class: "msg advice", text: `Saran: ${item.saran}` }) : null))));
}

function domainTable(rows) {
  return h("div", { class: "table-wrap" }, h("table", {}, h("thead", {}, h("tr", {}, ["Domain", "Status", "Keterangan"].map((text) => h("th", { text })))),
    h("tbody", {}, rows.map((row) => {
      const [label, tone] = DOMAIN_LABEL[row.status];
      const notes = [row.varian + (row.utama ? ", domain utama" : ""), row.sejak ? `terdaftar sejak ${row.sejak}` : "", row.catatan].filter(Boolean).join("; ");
      return h("tr", {}, h("td", { text: row.domain }), h("td", {}, h("span", { class: `badge ${tone}`, text: label })), h("td", { text: notes }));
    }))));
}

function claimsTable(items) {
  return h("div", { class: "table-wrap" }, h("table", {}, h("thead", {}, h("tr", {}, ["Bagian", "Kutipan", "Jenis"].map((text) => h("th", { text })))),
    h("tbody", {}, items.map((item) => h("tr", {}, h("td", { text: item.bagian }), h("td", { text: item.kutipan }), h("td", { text: item.jenis }))))));
}

function verifyScope() {
  return h("div", { class: "verify-scope" }, VERIFY_SCOPE.map(([title, items]) => h("div", {}, h("h3", { text: title }),
    h("ul", { class: "list" }, items.map((text) => h("li", { text }))))));
}

function manualRow(channel) {
  const key = `${current.id}:${channel.id}`;
  const draft = manualDraft[key] || {};
  const initial = draft.hasil || channel.hasil;
  const select = h("select", { "aria-label": `Hasil cek ${channel.judul}` }, MANUAL_OPTIONS.map(([value, label]) => h("option", { value, selected: initial === value }, label)));
  const note = h("input", { type: "text", maxlength: "200", autocomplete: "off", placeholder: "Catatan singkat (opsional)", value: draft.catatan ?? channel.catatan ?? "", "aria-label": `Catatan ${channel.judul}` });
  const remember = () => { manualDraft[key] = { hasil: select.value, catatan: note.value }; };
  select.addEventListener("change", remember);
  note.addEventListener("input", remember);
  const save = () => act("Menyimpan hasil cek...", async () => {
    const state = await api(`/proyek/${current.id}/verifikasi/manual`, "POST", { kanal: channel.id, hasil: select.value, catatan: note.value.trim() });
    delete manualDraft[key];
    return state;
  });
  return h("div", { class: "manual-row" },
    h("div", {}, h("strong", { text: channel.judul }), h("p", { class: "msg", text: channel.petunjuk }),
      h("div", { class: "links" }, channel.tautan.map((link) => h("a", { class: "btn small", href: link.url, target: "_blank", rel: "noopener noreferrer" }, icon("arrow", 14), link.label)))),
    h("div", { class: "manual-form" }, select, note, h("button", { type: "button", class: "small", onclick: save }, "Simpan hasil")));
}

function renameForm(label = "Simpan nama baru dan periksa ulang") {
  const input = h("input", { id: "rename-input", type: "text", maxlength: "40", minlength: "2", required: true, autocomplete: "off", placeholder: "Nama brand baru yang disepakati klien" });
  const hasWork = Boolean(current.strategi || current.konsep);
  return h("form", { onsubmit: async (event) => {
    event.preventDefault();
    const name = input.value.trim();
    if (busy || name.length < 2) return;
    if (hasWork && !(await confirmDialog({ title: `Ganti nama menjadi "${name}"?`, message: "Strategi dan konsep logo dengan nama lama dibuat ulang, dan cek nama dimulai dari awal.", confirmLabel: "Ganti nama" }))) return;
    act("Mengganti nama brand...", () => api(`/proyek/${current.id}/ganti-nama`, "POST", { nama_usaha: name }));
  } }, h("div", {}, h("label", { for: "rename-input", text: "Ganti nama brand" }), input,
    h("p", { class: "field-hint", text: hasWork ? "Logo memuat nama brand, jadi strategi dan konsep logo dibuat ulang dengan nama baru tanpa mengurangi jatah ulangi langkah." : "Cek nama dimulai dari awal untuk nama baru." })),
  h("div", { class: "actions" }, h("button", { type: "submit", class: "primary" }, icon("refresh", 16), label)));
}

function clientNotice(text) {
  return h("div", { class: "client-note" }, h("strong", { text: "Pesan untuk klien" }), h("p", { text }),
    h("div", { class: "actions" }, h("button", { type: "button", class: "small", onclick: async () => {
      try { await navigator.clipboard.writeText(text); toast("Pesan untuk klien disalin.", "ok"); } catch { toast("Browser tidak mengizinkan penyalinan otomatis.", "error"); }
    } }, icon("copy", 14), "Salin pesan")));
}

function registerForm(v) {
  const applicant = h("select", { id: "reg-applicant" }, APPLICANTS.map(([value, label]) => h("option", { value }, label)));
  const classes = h("input", { id: "reg-classes", type: "text", required: true, autocomplete: "off", value: v.kelas_saran.join(", "), placeholder: "mis. 43, 30" });
  const number = h("input", { id: "reg-number", type: "text", required: true, maxlength: "30", autocomplete: "off", placeholder: "mis. DID2026012345" });
  const parse = () => [...new Set(classes.value.split(/[,;\s]+/).map(Number).filter((n) => Number.isInteger(n) && n >= 1 && n <= 45))];
  return h("form", { class: "register-form", onsubmit: (event) => {
    event.preventDefault();
    if (busy) return;
    act("Mencatat pendaftaran...", () => api(`/proyek/${current.id}/verifikasi/pendaftaran`, "POST", { status: "diajukan", pemohon: applicant.value, kelas: parse(), nomor: number.value.trim() }));
  } },
  h("ol", { class: "list" }, [
    h("li", {}, "Ajukan merek di ", h("a", { href: v.djki_url, target: "_blank", rel: "noopener noreferrer", text: "merek.dgip.go.id" }), " dengan akun dan data klien sebagai pemohon (KTP; surat keterangan UMK bila pemohon usaha mikro atau kecil)."),
    h("li", { text: "Lampirkan label merek (logo final) dan lengkapi permohonan sesuai petunjuk DJKI." }),
    h("li", { text: "Catat nomor permohonan dari DJKI di bawah ini." })]),
  h("div", { class: "grid cols-2" }, h("div", {}, h("label", { for: "reg-applicant", text: "Jenis pemohon" }), applicant),
    h("div", {}, h("label", { for: "reg-classes", text: "Kelas Nice" }), classes)),
  h("div", {}, h("label", { for: "reg-number", text: "Nomor permohonan DJKI" }), number),
  h("div", { class: "actions" }, h("button", { type: "submit", class: "primary" }, icon("check", 16), "Catat merek sudah diajukan")));
}

function registrationStatus(reg) {
  const [label, tone] = REGISTRATION_LABEL[reg.status];
  const update = (status) => act("Memperbarui status pendaftaran...", () => api(`/proyek/${current.id}/verifikasi/pendaftaran`, "POST", { status }));
  return h("div", {}, h("div", { class: "verify-paid" }, h("span", { class: `badge ${tone}`, text: label }),
    h("span", { class: "muted", text: `"${reg.nama}", nomor permohonan ${reg.nomor}, kelas ${reg.kelas.join(", ")}, pemohon ${reg.pemohon === "umk" ? "UMK" : "umum"}. Diajukan ${reg.diajukan.slice(0, 10)}.` })),
  reg.status === "diajukan" ? [h("p", { class: "lead", text: "Pemeriksaan DJKI biasanya 12 sampai 18 bulan. Catat hasilnya di sini bila sudah keluar." }),
    h("div", { class: "actions" }, h("button", { type: "button", class: "primary", onclick: () => update("terdaftar") }, icon("check", 16), "Merek terdaftar"),
      h("button", { type: "button", class: "danger", onclick: async () => { if (await confirmDialog({ title: "Catat merek ditolak DJKI?", message: "Status pendaftaran menjadi ditolak, dan formulir ganti nama brand terbuka kembali.", confirmLabel: "Catat ditolak", danger: true })) update("ditolak"); } }, "Ditolak DJKI"))] : null);
}

// Keputusan nama untuk klien: harus diganti, belum pasti (cek PDKI belum dicatat), atau aman dan langsung dapat didaftarkan.
function nameDecision(v) {
  const name = projectName(current);
  const reg = v.pendaftaran;
  if (reg && reg.status === "ditolak") {
    return h("div", { class: "name-decision bad" }, h("h3", { text: "Merek ditolak DJKI: nama harus diganti" }), registrationStatus(reg),
      clientNotice(`Permohonan merek "${name}" ditolak DJKI, jadi nama brand perlu diganti. Mohon siapkan beberapa usulan nama baru; kami akan memeriksa dan mendaftarkannya kembali.`),
      renameForm());
  }
  if (reg) return h("div", { class: `name-decision ${REGISTRATION_LABEL[reg.status][1]}` }, h("h3", { text: "Pendaftaran merek" }), registrationStatus(reg));
  const d = v.keputusan;
  if (!d) {
    return v.hasil ? h("p", { class: "callout", text: "Hasil cek nama belum memuat catatan cek manual terbaru. Jalankan cek nama lagi untuk mendapatkan keputusan." }) : null;
  }
  if (d.status === "harus_ganti") {
    return h("div", { class: "name-decision bad", role: "alert" }, h("h3", { text: `Nama "${name}" harus diganti` }), h("p", { text: d.pesan }),
      h("ul", { class: "list" }, d.alasan.map((text) => h("li", { text }))),
      clientNotice(d.sebab === "tidak_dapat_didaftarkan"
        ? `Hasil pengecekan menunjukkan nama "${name}" tidak dapat didaftarkan sebagai merek (mis. terlalu umum), sehingga harus diganti agar brand Anda dapat dilindungi secara hukum. Mohon siapkan beberapa usulan nama baru; kami akan memeriksanya kembali sebelum didaftarkan.`
        : `Hasil pengecekan menunjukkan nama "${name}" sudah dipakai pihak lain, sehingga harus diganti agar brand Anda aman secara hukum. Mohon siapkan beberapa usulan nama baru; kami akan memeriksanya kembali sebelum didaftarkan.`),
      renameForm());
  }
  if (d.status === "belum_pasti") return h("div", { class: "name-decision warn" }, h("h3", { text: "Status merek belum terverifikasi" }), h("p", { text: d.pesan }));
  return h("div", { class: "name-decision ok" }, h("h3", { text: `Nama "${name}" aman dan siap didaftarkan` }), h("p", { text: d.pesan }),
    v.bisa_daftar ? registerForm(v) : null);
}

function runForm(v) {
  return h("form", { class: "verify-run", onsubmit: (event) => {
    event.preventDefault();
    if (busy) return;
    const pid = current.id, rows = v.manual;
    act("Agen sedang menelusuri sumber publik dan menyusun laporan...", async () => {
      // Isian cek manual yang belum disimpan ikut dicatat lebih dulu, agar hasilnya masuk ke verifikasi ini.
      for (const channel of rows) {
        const key = `${pid}:${channel.id}`, draft = manualDraft[key];
        if (draft && (draft.hasil !== channel.hasil || draft.catatan.trim() !== (channel.catatan || ""))) {
          await api(`/proyek/${pid}/verifikasi/manual`, "POST", { kanal: channel.id, hasil: draft.hasil, catatan: draft.catatan.trim() });
        }
        delete manualDraft[key];
      }
      return api(`/proyek/${pid}/verifikasi/jalankan`, "POST", { mode: "agen" });
    });
  } },
  h("p", { class: "lead", text: "Sekali klik, agen mencari nama usaha di arsip web Arquivo.pt, memeriksa profil publik TikTok dan domain, lalu membuat laporan. Hanya nama usaha, variasi domain dan nama akun yang dikirim; bukan isi wawancara. Arsip Instagram, WIPO dan PDKI tidak membuktikan status terkini." }),
  h("div", { class: "actions" }, h("button", { type: "submit", class: "primary" }, icon("shield", 16), v.hasil ? "Jalankan ulang agen verifikasi" : "Jalankan agen verifikasi")));
}

function verificationResult(v) {
  const r = v.hasil;
  const counts = [["lulus", "lulus"], ["peringatan", "catatan"], ["gagal", "gagal"], ["manual", "belum terverifikasi"]];
  return h("div", { class: "verify-result" },
    v.usang ? h("p", { class: "callout", text: "Hasil ini belum memuat perubahan terbaru (konsep, tahap proyek, atau catatan manual). Jalankan ulang verifikasi agar laporan sesuai." }) : null,
    h("div", { class: "verdict" }, h("span", { class: `badge big ${VERIFY_TONE[r.status]}`, text: VERIFY_LABEL[r.status] }),
      h("div", { class: "tally" }, counts.map(([key, label]) => h("span", { class: `badge ${CHECK_TONE[key]}`, text: `${r.hitung[key]} ${label}` })))),
    h("ul", { class: "list" }, r.ringkasan.map((text) => h("li", { text }))),
    h("div", { class: "actions" },
      h("a", { class: "btn primary", href: asset(r.laporan), target: "_blank", rel: "noopener noreferrer" }, icon("doc", 16), `Laporan PDF (${r.halaman} hlm)`),
      h("a", { class: "btn", href: asset(r.laporan, true) }, icon("download", 16), "Unduh laporan")),
    h("h3", { text: "Ketersediaan nama" }), r.nama.domain.length ? domainTable(r.nama.domain) : null, checkList(r.nama.pemeriksaan),
    h("h3", { text: "Keabsahan hasil kerja" }), h("p", { class: "muted", text: `Cakupan: ${r.cakupan}.` }), checkList(r.hasil_ai.pemeriksaan),
    r.hasil_ai.klaim.length ? [h("h3", { text: "Klaim yang perlu bukti" }), claimsTable(r.hasil_ai.klaim)] : null,
    h("h3", { text: "Langkah berikutnya" }), h("ol", { class: "list" }, r.langkah.map((text) => h("li", { text }))),
    h("p", { class: "muted", text: `Diperiksa ${r.waktu.slice(0, 16).replace("T", " ")} UTC oleh ${r.peninjau}. Kode referensi ${r.kode}. Pemeriksaan awal otomatis, bukan nasihat hukum.` }));
}

// Fitur utama. Muncul sejak wawancara disimpan agar nama diperiksa tanpa menunggu logo selesai.
function verificationCard() {
  const v = current.verifikasi;
  if (!v || !v.tersedia) return null;
  const head = h("div", { class: "card-head" }, h("div", {},
    h("div", { class: "badges" }, h("span", { class: "badge rec", text: "Fitur utama" })),
    h("h2", { text: "Cek nama dan pendaftaran merek" }),
    h("p", { text: "Agen memeriksa nama dan hasil kerja, lalu menyusun laporan PDF. Pemeriksaan ini tidak mengajukan pendaftaran ke DJKI." })));
  const history = v.riwayat_nama.length ? h("p", { class: "muted", text: `Nama sebelumnya: ${v.riwayat_nama.map((item) => `${item.nama}${item.keputusan === "harus_ganti" ? " (sudah dipakai)" : ""}`).join(", ")}.` }) : null;
  const body = [
    runForm(v), nameDecision(v), history,
    v.hasil ? verificationResult(v) : verifyScope(),
    h("details", {}, h("summary", { text: "Tambahkan hasil pemeriksaan konsultan (opsional)" }),
      h("div", { class: "manual-list" }, v.manual.map(manualRow)))];
  return h("div", { class: "card verify" }, head, body);
}

// Penjelasan fitur untuk halaman Verifikasi Brand bila belum ada proyek, atau wawancara proyek belum disimpan.
function verificationIntro() {
  const notice = current ? `${current.profil ? `Proyek "${projectName(current)}"` : "Proyek ini"} belum menyimpan hasil wawancara. Cek nama tersedia setelah wawancara disimpan.` : null;
  const head = h("div", { class: "card-head" }, h("div", {},
    h("div", { class: "badges" }, h("span", { class: "badge rec", text: "Fitur utama" })),
    h("h2", { text: "Cek nama dan pendaftaran merek" }),
    h("p", { text: "Agen mencari petunjuk pemakaian nama sebelum Anda memutuskan untuk mengajukan merek ke DJKI." })));
  const start = current
    ? h("button", { type: "button", class: "primary", onclick: () => setView("studio") }, "Lanjutkan di Studio", icon("arrow", 16))
    : h("button", { type: "button", class: "primary", onclick: createProject }, "Mulai proyek baru", icon("arrow", 16));
  return h("div", { class: "card verify" }, head, notice ? h("p", { class: "callout", text: notice }) : null, verifyScope(),
    h("h3", { text: "Cara kerja" }), h("ol", { class: "list" }, VERIFY_FLOW.map((text) => h("li", { text }))),
    h("div", { class: "actions" }, start),
    h("p", { class: "muted", text: "Pemeriksaan awal otomatis, bukan nasihat hukum. Keputusan merek tetap di PDKI (DJKI)." }));
}

// Halaman Verifikasi Brand: ruang kerja verifikasi proyek yang dibuka, atau penjelasan fitur bila belum tersedia.
function verificationPage() {
  const v = current && current.verifikasi;
  return v && v.tersedia ? [verificationCard(), pdkiCard()] : [verificationIntro()];
}

const needsVerification = () => Boolean(current.verifikasi && current.verifikasi.tersedia && !verified(current));

// Ajakan atau ringkasan hasil Verifikasi Brand pada Beranda Proyek, tepat di bawah kartu hasil.
function verificationBanner() {
  const v = current.verifikasi;
  if (!v || !v.tersedia) return null;
  const r = v.hasil;
  const fresh = verified(current);
  const name = projectName(current);
  const d = v.keputusan;
  const lead = d && d.status === "harus_ganti" ? `Nama "${name}" sudah dipakai atau tidak dapat didaftarkan, jadi harus diganti. Beri tahu klien lalu ganti nama.`
    : v.pendaftaran ? `Pendaftaran merek "${v.pendaftaran.nama}": ${REGISTRATION_LABEL[v.pendaftaran.status][0].toLowerCase()} (nomor ${v.pendaftaran.nomor}).`
    : fresh ? `Hasil terbaru: ${r.ringkasan.slice(0, 2).join(" ")}`
    : r ? "Hasil sebelumnya belum memuat perubahan terbaru. Jalankan ulang agar laporan sesuai."
      : `Minta agen menelusuri nama "${name}" dan menyusun laporan. Pengajuan ke DJKI tidak dilakukan otomatis.`;
  return h("div", { class: "card verify-banner" },
    h("div", { class: "verify-banner-copy" },
      h("div", { class: "badges" }, h("span", { class: "badge rec", text: "Fitur utama" }), fresh ? h("span", { class: `badge ${VERIFY_TONE[r.status]}`, text: VERIFY_LABEL[r.status] }) : null),
      h("h2", { text: "Cek nama dan pendaftaran merek" }), h("p", { text: lead })),
    h("div", { class: "verify-banner-side" },
      h("div", { class: "actions" },
        fresh ? h("a", { class: "btn primary", href: asset(r.laporan), target: "_blank", rel: "noopener noreferrer" }, icon("doc", 16), `Laporan PDF (${r.halaman} hlm)`) : null,
        h("button", { type: "button", class: fresh ? null : "primary", onclick: () => showTab("verifikasi") }, icon("shield", 16),
          fresh ? "Lihat detail" : r ? "Jalankan ulang cek nama" : "Mulai cek nama"))));
}

function mockupsCard() {
  return h("div", { class: "card" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Mockup" }), h("p", { text: "Pratinjau realistis logo pada media yang sesuai jenis usaha Anda. Klik untuk memperbesar." }))),
    h("div", { class: "mockups" }, current.mockup.map((item) => h("figure", {},
      h("button", { type: "button", class: "shot", "aria-label": `Perbesar mockup ${item.judul}`, onclick: () => openLightbox(asset(item.path), `Mockup ${item.judul}`) },
        h("img", { src: asset(item.path), alt: `Mockup ${item.judul}`, loading: "lazy" })),
      h("figcaption", {}, h("strong", { text: item.judul }), item.deskripsi)))));
}

function filesCard() {
  const groups = FILE_GROUPS.map(([kind, title]) => {
    const files = current.ekspor.berkas.filter((file) => file.jenis === kind);
    if (!files.length) return null;
    return h("div", { class: "file-group" }, h("h3", { text: `${title} (${files.length})` }), h("div", { class: "files" }, files.map((file) => {
      const previewable = /\.(png|svg)$/.test(file.path);
      return h("a", { class: "file", href: asset(file.path, true) },
        h("span", { class: `thumb${/putih/.test(file.path) ? " on-dark" : ""}` }, previewable ? h("img", { src: asset(file.path), alt: "", loading: "lazy" }) : icon("image")),
        h("span", {}, h("strong", { text: file.path.split("/")[1] }), h("small", { text: file.deskripsi })));
    })));
  });
  return h("div", { class: "card" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: `Berkas ekspor (${current.ekspor.berkas.length})` }),
    h("p", { text: "Klik untuk mengunduh. Seluruhnya juga ada dalam paket ZIP." })),
    h("a", { class: "btn primary small", href: `/api/proyek/${current.id}/unduh` }, icon("download", 16), "Unduh paket ZIP")),
  current.ekspor.catatan.length ? h("div", { class: "info-tip" }, icon("doc", 18),
    h("div", {}, h("strong", { text: "Tips memilih berkas" }), current.ekspor.catatan.map((text) => h("p", { text })))) : null, groups);
}

function finishedView() {
  // Tab diletakkan paling atas agar langsung terlihat; kartu logo dan unduhan menjadi bagian Beranda Proyek.
  const panels = {
    ikhtisar: () => [heroCard(), verificationBanner(), interviewSummaryCard(), strategyCard(), orchestratorCard(), qcCard()], logo: () => [conceptsCard(), variantsCard()], warna: () => [paletteCard(), typographyCard()],
    mockup: () => [mockupsCard()], berkas: () => [filesCard()], verifikasi: () => [verificationCard(), pdkiCard()].filter(Boolean),
  };
  return [tabsBar(), h("div", { class: `panel workspace${entering ? " is-entering" : ""}`, id: "panel", role: "tabpanel", "aria-labelledby": `tab-${tab}`, tabindex: "0" }, panels[tab]())];
}

// Kanvas abu tua tempat kartu proyek diletakkan.
const workspace = (children) => h("div", { class: "workspace" }, children);

function workingCard() {
  return h("div", { class: "card" }, h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Proyek sedang diproses" }),
    h("p", { text: "Halaman diperbarui otomatis setelah selesai. Pantau kemajuan tiap langkah di Alur kerja." }))));
}

function renderStage() {
  const stage = $("stage");
  stage.replaceChildren();
  stage.classList.toggle("is-entering", entering);
  if (view === "verifikasi") { stage.append(...(current ? [workspace(verificationPage())] : verificationPage())); stage.classList.toggle("is-entering", entering); return; }
  if (view === "beranda") { stage.append(...welcome()); return; }
  if (!current) { stage.append(...welcome()); lastStatus = null; return; }
  if (current.status === "selesai" && lastStatus !== "selesai") tab = "ikhtisar";
  lastStatus = current.status;
  if (current.status === "selesai") { stage.append(...finishedView()); return; }
  const cards = [];
  if (current.status === "memproses") cards.push(workingCard());
  if (current.status === "perlu_tindakan") cards.push(errorCard());
  if (current.status === "wawancara") cards.push(interviewCard());
  else cards.push(interviewSummaryCard());
  if (current.strategi) cards.push(strategyCard());
  if (current.status !== "wawancara") cards.push(orchestratorCard());
  if (current.konsep) cards.push(conceptsCard());
  if (current.qc) cards.push(qcCard());
  cards.push(verificationCard());
  stage.append(workspace(cards));
  if (current.status === "wawancara") queueMicrotask(() => {
    const empty = [...document.querySelectorAll(".iv-form input[type=text]")].find((input) => !input.value);
    if (empty && !busy) empty.focus();
  });
}

function render() {
  rememberProject(current ? current.id : null);
  renderTopbar();
  renderStepper();
  renderStage();
  refreshOffice();
  if (current && current.status === "memproses" && !busy) watchProject();
}

const VIEW_HASH = { office: "#alur-kerja", verifikasi: "#verifikasi", beranda: "#beranda" };
// Proyek yang terakhir dibuka diingat peramban agar berpindah antara halaman Studio dan Agent tetap membuka proyek yang sama.
const PROJECT_KEY = "kawanbrand.proyek";
function rememberProject(id) {
  try { if (id) localStorage.setItem(PROJECT_KEY, id); else localStorage.removeItem(PROJECT_KEY); } catch { /* penyimpanan tidak tersedia */ }
}
function storedProject() {
  try { return localStorage.getItem(PROJECT_KEY); } catch { return null; }
}

// Studio ("/") dan Agent ("/agent") berpindah tanpa memuat ulang halaman: alamat diganti lewat History API, sehingga data proyek,
// gambar, dan Three.js yang sudah dimuat tetap dipakai.
const pathFor = (name) => (name === "office" ? "/agent" : "/") + (name === "verifikasi" || name === "beranda" ? VIEW_HASH[name] : "");

function setView(next, animate = true, push = true) {
  next = next in VIEW_HASH ? next : "studio";
  if (animate && next !== view) { smoothly(() => setView(next, false, push)); return; }
  view = next;
  document.body.classList.toggle("page-agent", view === "office");
  document.querySelector(".layout").hidden = view === "office";
  $("office").hidden = view !== "office";
  document.querySelectorAll(".nav-item").forEach((item) => {
    if (item.dataset.view === view) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  });
  const wanted = pathFor(view);
  if (location.pathname + location.hash !== wanted) history[push ? "pushState" : "replaceState"](null, "", wanted);
  renderTopbar();
  renderStepper();
  renderStage();
  if (view === "office") refreshOffice();
  else Office.pause();
  window.scrollTo({ top: 0, behavior: "instant" });
}

let officeSeq = 0;
let officeProject = null;

// Alur kerja menerima status dan jejak dari satu permintaan agar keduanya konsisten. Respons yang terlambat diabaikan.
async function refreshOffice(snapshot) {
  if (view !== "office") return;
  Office.mount($("office"));
  const seq = ++officeSeq;
  if (snapshot) {
    officeProject = snapshot.id;
    Office.update(snapshot, snapshot.jejak);
    return;
  }
  if (!current) {
    officeProject = null;
    Office.update(null);
    return;
  }
  const id = current.id;
  if (officeProject !== id) {
    officeProject = id;
    Office.update(current);
  }
  try {
    const data = await api(`/proyek/${id}?jejak=true`);
    if (seq === officeSeq && view === "office" && current && current.id === id) Office.update(data, data.jejak);
  } catch {
    // Alur kerja tetap menampilkan data terakhir; kegagalan baca jejak tidak perlu mengganggu pengguna.
  }
}

async function createProject() {
  if (view === "verifikasi" || view === "beranda") setView("studio");
  tab = "ikhtisar";
  // Proyek wawancara yang belum dijawab dibuka lagi, bukan dibuat baru, agar klik berulang tidak menumpuk proyek kosong.
  const empty = (await api("/proyek")).find((item) => item.kosong);
  if (empty) {
    await act("Membuka proyek baru...", () => api(`/proyek/${empty.id}`));
    return;
  }
  await act("Membuat proyek...", () => api("/proyek", "POST"));
}

async function removeProject() {
  if (!current) return;
  const confirmed = await confirmDialog({ title: `Hapus proyek "${projectName(current)}"?`,
    message: "Proyek beserta seluruh logo, mockup, berkas, dan laporannya dihapus permanen. Tindakan ini tidak dapat dibatalkan.",
    confirmLabel: "Hapus proyek", danger: true });
  if (!confirmed) return;
  const id = current.id;
  await act("Menghapus proyek...", async () => { await api(`/proyek/${id}`, "DELETE"); current = null; return null; });
  toast("Proyek dihapus.", "ok");
}

$("new-project").append(icon("arrow", 16));
$("new-project").addEventListener("click", createProject);
// Bilah tab menempel tepat di bawah bilah atas, yang tingginya berubah bila isinya membungkus.
new ResizeObserver(([entry]) => document.documentElement.style.setProperty("--masthead", `${entry.target.offsetHeight}px`))
  .observe(document.querySelector(".masthead"));
document.querySelectorAll(".nav-item").forEach((item) => item.addEventListener("click", () => setView(item.dataset.view)));
document.querySelector(".brand").addEventListener("click", (event) => {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.button !== 0) return;
  event.preventDefault();
  setView("beranda");
});
// Alamat lama #alur-kerja dan #kantor tetap dikenali agar tautan yang sudah disimpan masih berfungsi.
const viewFromLocation = () => (AGENT_PAGE_PATH() ? "office"
  : ({ "#verifikasi": "verifikasi", "#beranda": "beranda", "#alur-kerja": "office", "#kantor": "office" })[location.hash] || "studio");
window.addEventListener("popstate", () => setView(viewFromLocation(), true, false));
window.addEventListener("hashchange", () => setView(viewFromLocation(), true, false));
// ---------- Notifikasi: bunyi dan notifikasi peramban saat proyek berhenti diproses dan menunggu Anda ----------
const NOTIFY_KEY = "kawanbrand.notifikasi";
const BOARD_MS = 4000;
const ATTENTION_TEXT = {
  memilih_konsep: "Empat konsep logo siap dipilih.", qc_gagal: "Pemeriksaan logo butuh keputusan Anda.",
  perlu_tindakan: "Satu langkah gagal atau dihentikan.", selesai: "Paket brand selesai.", wawancara: "Orchestrator butuh jawaban Anda.",
};
const boardStatus = new Map();
let boardPrimed = false;
let audio = null;

const notifications = {
  enabled() {
    try { return localStorage.getItem(NOTIFY_KEY) === "1"; } catch { return false; }
  },
  async toggle() {
    const next = !this.enabled();
    try { localStorage.setItem(NOTIFY_KEY, next ? "1" : "0"); } catch { /* penyimpanan tidak tersedia */ }
    if (next) {
      // Klik ini juga membuka izin suara peramban; notifikasi desktop diminta sekali dan bersifat opsional.
      chime();
      if ("Notification" in window && Notification.permission === "default") await Notification.requestPermission().catch(() => {});
      toast("Notifikasi aktif: Anda diberi tahu saat proyek menunggu Anda, gagal, atau selesai.", "ok");
    }
  },
};

function chime() {
  try {
    audio = audio || new (window.AudioContext || window.webkitAudioContext)();
    const start = audio.currentTime;
    [660, 880].forEach((pitch, index) => {
      const tone = audio.createOscillator(), gain = audio.createGain(), at = start + index * 0.18;
      tone.frequency.value = pitch;
      gain.gain.setValueAtTime(0.0001, at);
      gain.gain.exponentialRampToValueAtTime(0.18, at + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.0001, at + 0.28);
      tone.connect(gain).connect(audio.destination);
      tone.start(at);
      tone.stop(at + 0.3);
    });
  } catch { /* suara tidak tersedia */ }
}

function alertUser(name, status) {
  const text = `${name}: ${ATTENTION_TEXT[status] || "Status berubah."}`;
  toast(text, status === "perlu_tindakan" ? "error" : "ok");
  if (!notifications.enabled()) return;
  chime();
  if (document.hidden) {
    if (!document.title.startsWith("(!) ")) document.title = `(!) ${document.title}`;
    if ("Notification" in window && Notification.permission === "granted") {
      try { new Notification("Kawan Brand", { body: text, tag: `kawanbrand-${name}` }); } catch { /* notifikasi tidak tersedia */ }
    }
  }
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) document.title = document.title.replace(/^\(!\) /, ""); });

// Perubahan dari "memproses" ke status lain. Proyek yang sedang dibuka hanya diumumkan bila tab tidak terlihat,
// karena hasilnya sudah tampil di layar.
function noticeTransitions(list) {
  for (const item of list) {
    const before = boardStatus.get(item.id);
    boardStatus.set(item.id, item.status);
    if (!boardPrimed || before !== "memproses" || item.status === "memproses") continue;
    if (current && current.id === item.id && !document.hidden) continue;
    alertUser(item.nama, item.status);
  }
  boardPrimed = true;
}

async function pollBoard() {
  try {
    const list = await api("/proyek");
    noticeTransitions(list);
    Office.setProjects(list);
  } catch { /* papan tetap menampilkan data terakhir */ }
  window.setTimeout(pollBoard, BOARD_MS);
}

async function openProject(id) {
  await act("Membuka proyek...", () => api(`/proyek/${id}`));
}

async function shareProject(on) {
  if (!current) return;
  if (!on && !(await confirmDialog({ title: "Cabut tautan pantau?", message: "Klien tidak dapat membuka halaman pantau lagi dengan tautan yang sudah dibagikan.", confirmLabel: "Cabut tautan", danger: true }))) return;
  try {
    current = await api(`/proyek/${current.id}/pantau`, on ? "POST" : "DELETE");
    render();
    toast(on ? "Tautan pantau dibuat." : "Tautan pantau dicabut.", "ok");
  } catch (error) {
    toast(error.message, "error");
  }
}

async function stopProject() {
  if (!current) return;
  try {
    await api(`/proyek/${current.id}/hentikan`, "POST");
    toast("Permintaan berhenti dikirim. Agent berhenti sebelum panggilan AI atau langkah berikutnya.", "ok");
  } catch (error) {
    toast(error.message, "error");
  }
}

Office.init({ h, icon, ICONS, toast, confirm: confirmDialog, notifications, assetUrl: asset, onCreate: createProject, onOpenStudio: () => setView("studio"), onOpenVerification: () => setView("verifikasi"),
  onOpenProject: openProject, onShare: shareProject, onStop: stopProject,
  onAction: (label, path, body) => act(label, () => api(path, "POST", body)) });
view = null;
setView(viewFromLocation(), false, false);
pollBoard();
act("Memuat...", async () => {
  const list = await api("/proyek");
  const wanted = new URLSearchParams(location.search).get("proyek") || storedProject();
  const pick = list.find((item) => item.id === wanted) || list[0];
  if (location.search) history.replaceState(null, "", location.pathname + location.hash);
  return pick ? api(`/proyek/${pick.id}`) : null;
});
