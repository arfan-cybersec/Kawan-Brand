"use strict";
/* Kantor 2D ringan: delapan ruangan sebagai kartu, masing-masing dengan status, gelembung bicara atau berpikir, dan tanda tugas.
   Dipakai bila WebGL tidak tersedia, bila pengguna memilih tampilan ringan, dan di halaman pantau klien. Tidak memanggil API. */
window.Kantor2D = (() => {
  const ROOMS = {
    orchestrator: "Ruang Kendali", interview: "Ruang Konsultasi", strategist: "Ruang Strategi", logo_designer: "Studio Desain",
    export: "Ruang Produksi", mockup: "Studio Foto", guideline: "Perpustakaan", verifikasi: "Ruang Verifikasi",
  };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function initials(name) {
    return name.split(/\s+/).map((part) => part[0]).join("").slice(0, 2).toUpperCase();
  }

  /* options: order, agents ({key: {name, kind}}), stateLabel, onPick(key) bila ruangan diklik (opsional). */
  function create(container, options) {
    const rooms = {};
    const grid = el("div", "office2d");
    grid.setAttribute("role", "list");
    for (const key of options.order) {
      const meta = options.agents[key];
      const room = el(options.onPick ? "button" : "div", "office2d-room");
      if (options.onPick) {
        room.type = "button";
        room.dataset.keep = "";
        room.addEventListener("click", () => options.onPick(key));
      }
      room.setAttribute("role", "listitem");
      room.dataset.agent = key;
      const head = el("span", "office2d-head");
      const avatar = el("span", `office2d-avatar kind-${meta.kind}`, initials(meta.name));
      avatar.setAttribute("aria-hidden", "true");
      const label = el("span", "office2d-label");
      label.append(el("strong", "", meta.name), el("small", "", ROOMS[key] || ""));
      const mark = el("span", "office2d-task", "!");
      mark.setAttribute("aria-hidden", "true");
      mark.hidden = true;
      head.append(avatar, label, mark);
      const state = el("span", "office2d-state");
      const bubble = el("span", "office2d-bubble");
      bubble.hidden = true;
      room.append(head, state, bubble);
      grid.append(room);
      rooms[key] = { room, state, bubble, mark };
    }
    container.replaceChildren(grid);

    return {
      /* display: status per langkah; notes: teks status; speech: {key: {text, kind}}; tasks: kunci yang menunggu Anda; selected: kunci terpilih. */
      update(display, notes = {}, speech = {}, tasks = [], selected = null) {
        for (const key of options.order) {
          const parts = rooms[key], value = display[key] || "menunggu";
          parts.room.dataset.state = value;
          parts.room.classList.toggle("is-selected", selected === key);
          parts.state.textContent = options.stateLabel[value] || value;
          const said = speech[key];
          const text = said ? said.text : (value === "berjalan" || value === "menunggu-anda" ? notes[key] || "" : "");
          parts.bubble.hidden = !text;
          if (parts.bubble.textContent !== text) parts.bubble.textContent = text;
          parts.bubble.dataset.kind = said ? said.kind : "";
          parts.mark.hidden = !tasks.includes(key);
          parts.room.setAttribute("aria-label", `${options.agents[key].name}: ${options.stateLabel[value] || value}${text ? `. ${text}` : ""}`);
        }
      },
    };
  }

  return { create, ROOMS };
})();
