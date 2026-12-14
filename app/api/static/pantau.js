"use strict";
/* Halaman pantau klien: membaca /api/pantau/{token} berkala dan menampilkan kemajuan tanpa tombol tindakan. */
(() => {
  const token = decodeURIComponent(location.pathname.split("/").filter(Boolean).pop() || "");
  const ORDER = ["orchestrator", "interview", "strategist", "logo_designer", "export", "mockup", "guideline"];
  const AGENTS = {
    orchestrator: { name: "Orchestrator", kind: "agent" }, interview: { name: "Konsultan", kind: "manusia" },
    strategist: { name: "Brand Strategist", kind: "agent" }, logo_designer: { name: "Logo Designer", kind: "agent" },
    export: { name: "Export", kind: "modul" }, mockup: { name: "Mockup", kind: "modul" }, guideline: { name: "Guideline", kind: "modul" },
  };
  // Nama pengirim di jejak (kolom agent) ke kunci ruangan.
  const SENDER = { orchestrator: "orchestrator", konsultan: "interview", strategist_agent: "strategist", logo_designer_agent: "logo_designer",
    export_modul: "export", mockup_modul: "mockup", guideline_modul: "guideline" };
  const STATE_LABEL = { menunggu: "Menunggu giliran", berjalan: "Bekerja", selesai: "Selesai", gagal: "Tertunda", siaga: "Mengawasi",
    "menunggu-anda": "Menunggu keputusan" };
  const STATUS_TEXT = {
    wawancara: "Konsultan sedang mencatat hasil wawancara.", memproses: "Tim sedang bekerja.",
    memilih_konsep: "Empat konsep logo siap. Diskusikan pilihan Anda dengan konsultan.", qc_gagal: "Konsultan sedang meninjau hasil pemeriksaan logo.",
    perlu_tindakan: "Pekerjaan tertunda sebentar; konsultan akan melanjutkannya.", selesai: "Paket brand selesai. Konsultan akan mengirimkannya kepada Anda.",
  };
  const POLL_MS = 4000, TALK_MS = 9000;
  const $ = (id) => document.getElementById(id);
  const time = (iso) => new Date(iso).toLocaleTimeString("id-ID", { hour12: false, hour: "2-digit", minute: "2-digit" });
  const office = window.Kantor2D.create($("pantau-rooms"), { order: ORDER, agents: AGENTS, stateLabel: STATE_LABEL });
  let seen = 0, primed = false, lastTalkAt = 0, lastTalk = null, imageSig = "";

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  const assetUrl = (path) => `/api/pantau/${encodeURIComponent(token)}/aset/${path}`;

  function display(data) {
    const result = {};
    const waiting = { wawancara: "interview", memilih_konsep: "logo_designer", qc_gagal: "logo_designer" }[data.status];
    for (const key of ORDER) {
      let value = (data.langkah[key] || {}).status || "menunggu";
      if (key === waiting) value = "menunggu-anda";
      if (key === "orchestrator") value = value === "selesai" ? "selesai" : data.status === "memproses" ? "berjalan" : "siaga";
      result[key] = value;
    }
    return result;
  }

  function render(data) {
    document.title = `${data.nama} | Pantau proyek | Kawan Brand`;
    $("pantau-nama").textContent = data.nama;
    const steps = ORDER.slice(1).map((key) => data.langkah[key] || {});
    const done = steps.filter((step) => step.status === "selesai").length;
    $("pantau-status").textContent = `${STATUS_TEXT[data.status] || ""} ${done} dari ${steps.length} langkah selesai.`;
    $("pantau-meter").style.width = `${Math.round((done / steps.length) * 100)}%`;
    $("pantau-meter").parentElement.setAttribute("aria-valuenow", String(done));
    $("pantau-meter").parentElement.setAttribute("aria-valuemax", String(steps.length));

    // Pesan serah terima terbaru tampil sebagai gelembung di ruangan pengirim selama beberapa detik.
    if (data.percakapan.length > seen) {
      if (primed) { lastTalk = data.percakapan[data.percakapan.length - 1]; lastTalkAt = performance.now(); }
      seen = data.percakapan.length;
    }
    primed = true;
    const speech = {};
    if (lastTalk && performance.now() - lastTalkAt < TALK_MS && SENDER[lastTalk.dari]) {
      speech[SENDER[lastTalk.dari]] = { kind: "talk", text: `Ke ${AGENTS[lastTalk.ke] ? AGENTS[lastTalk.ke].name : lastTalk.ke}: ${lastTalk.isi}` };
    }
    const notes = {};
    for (const key of ORDER) notes[key] = (data.langkah[key] || {}).pesan || "";
    office.update(display(data), notes, speech);

    const talk = data.percakapan.slice().reverse();
    $("pantau-talk").replaceChildren(talk.length ? (() => {
      const list = el("ol", "talk");
      for (const item of talk) {
        const row = el("li");
        const head = el("span", "talk-head");
        head.append(el("strong", "", AGENTS[SENDER[item.dari]] ? AGENTS[SENDER[item.dari]].name : item.dari), " \u2192 ",
          el("strong", "", AGENTS[item.ke] ? AGENTS[item.ke].name : item.ke), el("time", "", time(item.waktu)));
        row.append(head, el("p", "", item.isi));
        list.append(row);
      }
      return list;
    })() : el("p", "muted", "Percakapan tim muncul setelah hasil wawancara dicatat."));

    $("pantau-msg").replaceChildren(...(data.pesan.length ? data.pesan.slice().reverse().map((item) => {
      const box = el("blockquote", "pantau-quote");
      box.append(el("p", "", item.isi), el("small", "muted", `Orchestrator \u00b7 ${time(item.waktu)}`));
      return box;
    }) : [el("p", "muted", "Belum ada pesan. Orchestrator menulis pesan saat konsep logo siap dan saat paket brand selesai.")]));

    // Gambar hanya digambar ulang bila daftarnya berubah agar tidak berkedip setiap pembaruan.
    const sig = JSON.stringify([data.konsep, data.konsep_terpilih, data.mockup]);
    if (sig !== imageSig) {
      imageSig = sig;
      $("pantau-konsep").replaceChildren(data.konsep.length ? (() => {
        const grid = el("div", "pantau-images");
        for (const item of data.konsep) {
          const figure = el("figure", item.id === data.konsep_terpilih ? "is-chosen" : "");
          const image = el("img");
          image.src = assetUrl(item.gambar);
          image.alt = `Konsep ${item.id}: ${item.nama}`;
          image.loading = "lazy";
          figure.append(image, el("figcaption", "", `${item.id.toUpperCase()} \u00b7 ${item.nama}${item.id === data.konsep_terpilih ? " (dipilih)" : ""}`));
          grid.append(figure);
        }
        return grid;
      })() : el("p", "muted", "Konsep logo muncul di sini setelah Logo Designer selesai."));
      $("pantau-mockup-card").hidden = !data.mockup.length;
      const grid = el("div", "pantau-images");
      for (const item of data.mockup) {
        const figure = el("figure");
        const image = el("img");
        image.src = assetUrl(item.gambar);
        image.alt = `Mockup ${item.judul}`;
        image.loading = "lazy";
        figure.append(image, el("figcaption", "", item.judul));
        grid.append(figure);
      }
      $("pantau-mockup").replaceChildren(grid);
    }
  }

  async function poll() {
    try {
      const response = await fetch(`/api/pantau/${encodeURIComponent(token)}`);
      if (response.status === 404 || response.status === 422) {
        $("pantau-nama").textContent = "Tautan tidak berlaku";
        $("pantau-error").textContent = "Tautan ini sudah dicabut atau salah. Minta tautan baru kepada konsultan Anda.";
        return;
      }
      if (!response.ok) throw new Error();
      render(await response.json());
      $("pantau-error").textContent = "";
    } catch {
      $("pantau-error").textContent = "Gagal memuat pembaruan. Mencoba lagi...";
    }
    window.setTimeout(poll, POLL_MS);
  }
  poll();
})();
