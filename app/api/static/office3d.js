/* Kantor virtual 3D untuk tampilan Agent. Three.js dimuat dari static/vendor dan modul ini hanya dibuka saat tampilan Agent dipakai.
   Adegan membaca status tiap langkah dari office.js lewat setStates(); ia tidak memanggil API sendiri. */
import * as THREE from "/statis/vendor/three.min.js";

const TAU = Math.PI * 2;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const lerp = (a, b, t) => a + (b - a) * t;
const damp = (a, b, rate, dt) => lerp(a, b, 1 - Math.exp(-rate * dt));
const wrapAngle = (a) => ((((a + Math.PI) % TAU) + TAU) % TAU) - Math.PI;
const dampAngle = (a, b, rate, dt) => a + wrapAngle(b - a) * (1 - Math.exp(-rate * dt));
const rand = (lo, hi) => lo + Math.random() * (hi - lo);
let motion = true;
const reduceMotion = () => !motion;
const el = (tag, className, text) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
};

const C = {
  lime: 0xa3e635, ink: 0x0a0a0a, white: 0xffffff, paper: 0xf1f1f1, steel: 0xb4b4b4, wall: 0xe4e4e4, wallLow: 0xcdcdcd, trim: 0x262626,
  wood: 0xb98a5b, kraft: 0xc9a56b, skin: 0xe0b08a, hair: 0x2b2118, leaf: 0x4d9a4a, pot: 0x8c8c8c,
};
const STATE_COLOR = { berjalan: 0xa3e635, selesai: 0x4ade80, gagal: 0xf87171, "menunggu-anda": 0xfbbf24, menunggu: 0x8d8d8d, siaga: 0xa3e635, dilewati: 0x707070 };
/* Denah: dua baris empat ruangan (satu ruangan untuk setiap karakter) yang dihubungkan koridor di tengah. Ruangan baris atas
   berpintu di sisi selatan dan baris bawah di sisi utara, sehingga alur kerja berjalan searah jarum jam melewati koridor. */
const ROOM = { x0: -24, x1: 24, z0: -16, z1: 16 };
const HALL = { z0: -3.5, z1: 3.5 };
const DOOR = 3.6;
const ROOMS = {
  interview: { x0: -24, x1: -12, top: true, name: "Ruang Konsultasi", floor: "wood", wall: 0xf1e4d1, accent: 0xf59e0b },
  strategist: { x0: -12, x1: 0, top: true, name: "Ruang Strategi", floor: "carpet", wall: 0xdbe7f5, accent: 0x60a5fa },
  logo_designer: { x0: 0, x1: 12, top: true, name: "Studio Desain", floor: "concrete", wall: 0xf4f0e6, accent: 0xfbbf24 },
  export: { x0: 12, x1: 24, top: true, name: "Ruang Produksi", floor: "tech", wall: 0xc9d3d8, accent: 0x22d3ee },
  mockup: { x0: 12, x1: 24, top: false, name: "Studio Foto", floor: "checker", wall: 0xece4f4, accent: 0xc084fc },
  guideline: { x0: 0, x1: 12, top: false, name: "Perpustakaan", floor: "parquet", wall: 0xf3e3e8, accent: 0xf472b6 },
  verifikasi: { x0: -12, x1: 0, top: false, name: "Ruang Verifikasi", floor: "tile", wall: 0xe3f1ea, accent: 0x34d399 },
  orchestrator: { x0: -24, x1: -12, top: false, name: "Ruang Kendali", floor: "control", wall: 0xd4d4d4, accent: 0xa3e635 },
};
for (const room of Object.values(ROOMS)) {
  room.z0 = room.top ? ROOM.z0 : HALL.z1;
  room.z1 = room.top ? HALL.z0 : ROOM.z1;
  room.cx = (room.x0 + room.x1) / 2;
  room.cz = (room.z0 + room.z1) / 2;
}
// Stasiun berada di tengah ruangan, sedikit ke belakang, dan menghadap pintu.
const SPOTS = Object.fromEntries(Object.entries(ROOMS).map(([key, room]) => [key, { x: room.cx, z: room.top ? -10.6 : 10.6, rot: room.top ? 0 : Math.PI }]));
// Karakter tiap ruangan. Konsultan adalah manusia (Anda); karakter mana pun dapat diambil alih dan digerakkan.
const CAST = {
  interview: { type: "human", body: C.white, shirt: C.lime, pants: 0x26262b, speed: 3.4 },
  orchestrator: { type: "robot", body: 0x2a2a2e, trim: 0x0a0a0a, glow: C.lime, accessory: "headset", speed: 3.6 },
  strategist: { type: "robot", body: 0xf2f2f2, trim: 0x2a2a2e, glow: 0x60a5fa, accessory: "antenna" },
  logo_designer: { type: "robot", body: 0xe9e4d8, trim: 0x1d1d1f, glow: 0xfbbf24, accessory: "beret" },
  export: { type: "robot", body: 0x3f3f46, trim: 0x111111, glow: 0x22d3ee, accessory: "visor" },
  mockup: { type: "robot", body: 0xf3e8ff, trim: 0x3b0764, glow: 0xc084fc, accessory: "cap" },
  guideline: { type: "human", body: C.white, shirt: 0xf472b6, pants: 0x334155, hair: 0x6b4423, skin: 0xc68b5e, accessory: "glasses", speed: 3 },
  verifikasi: { type: "robot", body: 0x1f2937, trim: 0x0a0a0a, glow: 0x34d399, accessory: "antenna" },
};
// Tempat berdiri karakter yang stasiunnya tidak punya posisi kerja sendiri (koordinat lokal stasiun).
const HOME = { export: [0, -1.7], mockup: [1.9, -1.6], guideline: [0, -1.6], verifikasi: [2.7, 0.9] };

/* ---------- bahan dan bentuk dasar ---------- */
const materials = new Map();
function std(color, extra = {}) {
  const key = `${color}|${JSON.stringify(extra)}`;
  if (!materials.has(key)) materials.set(key, new THREE.MeshStandardMaterial({ color, roughness: 0.72, metalness: 0.06, ...extra }));
  return materials.get(key);
}
const glow = (color, intensity = 1.3) => new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: intensity, roughness: 0.4 });

function mesh(geometry, material, x = 0, y = 0, z = 0) {
  const m = new THREE.Mesh(geometry, material);
  m.position.set(x, y, z);
  m.castShadow = true;
  m.receiveShadow = true;
  return m;
}
const box = (w, h, d, material, x, y, z) => mesh(new THREE.BoxGeometry(w, h, d), material, x, y, z);
const cyl = (rt, rb, h, material, x, y, z, segments = 24) => mesh(new THREE.CylinderGeometry(rt, rb, h, segments), material, x, y, z);
const ball = (r, material, x, y, z, segments = 16) => mesh(new THREE.SphereGeometry(r, segments, Math.max(8, segments >> 1)), material, x, y, z);

function canvasTexture(width, height, draw) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  draw(canvas.getContext("2d"), width, height);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}
function roundedRect(g, x, y, w, h, r) {
  g.beginPath();
  g.moveTo(x + r, y);
  g.arcTo(x + w, y, x + w, y + h, r);
  g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r);
  g.arcTo(x, y, x + w, y, r);
  g.closePath();
}
function drawK(g, x, y, size, color) {
  const s = size / 64;
  g.save();
  g.strokeStyle = color;
  g.lineWidth = 14 * s;
  g.lineCap = "round";
  g.lineJoin = "round";
  g.beginPath();
  g.moveTo(x + 23 * s, y + 14.5 * s);
  g.lineTo(x + 23 * s, y + 49.5 * s);
  g.moveTo(x + 45 * s, y + 14.5 * s);
  g.lineTo(x + 26.5 * s, y + 32 * s);
  g.lineTo(x + 45 * s, y + 49.5 * s);
  g.stroke();
  g.restore();
}
const floorTexture = () => canvasTexture(512, 512, (g, w, h) => {
  g.fillStyle = "#585858";
  g.fillRect(0, 0, w, h);
  g.fillStyle = "#606060";
  g.fillRect(0, 0, w / 2, h / 2);
  g.fillRect(w / 2, h / 2, w / 2, h / 2);
  g.strokeStyle = "#707070";
  g.lineWidth = 4;
  g.strokeRect(2, 2, w - 4, h - 4);
});
const brandTexture = () => canvasTexture(1024, 256, (g, w, h) => {
  g.fillStyle = "#0a0a0a";
  roundedRect(g, 0, 0, w, h, 30);
  g.fill();
  g.fillStyle = "#a3e635";
  roundedRect(g, 34, 34, 188, 188, 42);
  g.fill();
  drawK(g, 34, 34, 188, "#0a0a0a");
  g.font = '400 112px "Alfa Slab One", Georgia, serif';
  const fit = Math.min(1, (w - 258 - 34) / g.measureText("Kawan Brand").width);
  g.font = `400 ${Math.floor(112 * fit)}px "Alfa Slab One", Georgia, serif`;
  g.fillStyle = "#a3e635";
  g.textBaseline = "middle";
  g.fillText("Kawan Brand", 258, h / 2 + 6);
});
function screenTexture(kind) {
  return canvasTexture(320, 200, (g, w, h) => {
    g.fillStyle = "#0f1410";
    g.fillRect(0, 0, w, h);
    g.fillStyle = "#a3e635";
    if (kind === "logo") {
      roundedRect(g, 28, 28, 120, 120, 28);
      g.fill();
      drawK(g, 28, 28, 120, "#0a0a0a");
      ["#a3e635", "#e4e4e7", "#fbbf24", "#60a5fa", "#f87171"].forEach((color, i) => { g.fillStyle = color; g.fillRect(170 + (i % 3) * 44, 34 + Math.floor(i / 3) * 44, 36, 36); });
      g.fillStyle = "#e4e4e7";
      g.fillRect(28, 164, 200, 8);
      g.fillRect(28, 180, 130, 6);
    } else {
      g.fillRect(24, 26, 90, 8);
      g.fillStyle = "#e4e4e7";
      for (let i = 0; i < 7; i += 1) g.fillRect(24, 54 + i * 18, 150 + ((i * 53) % 110), 7);
      g.fillStyle = "#a3e635";
      g.fillRect(24, h - 28, 60, 10);
    }
  });
}
const boardTexture = () => canvasTexture(512, 320, (g, w, h) => {
  g.fillStyle = "#f6f6f6";
  g.fillRect(0, 0, w, h);
  g.fillStyle = "#0a0a0a";
  g.font = '700 30px Poppins, Arial, sans-serif';
  g.fillText("Strategi brand", 28, 50);
  [["#a3e635", 28, 80], ["#fde68a", 190, 80], ["#bfdbfe", 352, 80], ["#fecaca", 28, 190], ["#bbf7d0", 190, 190]].forEach(([color, x, y]) => {
    g.fillStyle = color;
    g.fillRect(x, y, 130, 90);
    g.fillStyle = "#0a0a0a";
    g.fillRect(x + 12, y + 18, 90, 7);
    g.fillRect(x + 12, y + 40, 70, 7);
  });
  g.strokeStyle = "#0a0a0a";
  g.lineWidth = 4;
  g.beginPath();
  g.moveTo(160, 125);
  g.lineTo(188, 125);
  g.moveTo(322, 125);
  g.lineTo(350, 125);
  g.stroke();
});
const easelTexture = () => canvasTexture(256, 320, (g, w, h) => {
  g.fillStyle = "#ffffff";
  g.fillRect(0, 0, w, h);
  g.fillStyle = "#0a0a0a";
  roundedRect(g, 48, 40, 160, 160, 34);
  g.fill();
  g.fillStyle = "#a3e635";
  roundedRect(g, 58, 50, 140, 140, 28);
  g.fill();
  drawK(g, 58, 50, 140, "#0a0a0a");
  ["#a3e635", "#0a0a0a", "#e4e4e7", "#fbbf24"].forEach((color, i) => { g.fillStyle = color; g.fillRect(40 + i * 46, 232, 38, 38); });
});

/* ---------- karakter ---------- */
function makeCharacter(spec) {
  const root = new THREE.Group();
  const body = new THREE.Group();
  root.add(body);
  const hips = new THREE.Group();
  hips.position.y = 0.92;
  body.add(hips);
  const robot = spec.type === "robot";
  const bodyMat = std(spec.body);
  const trimMat = std(spec.trim ?? C.ink);
  const glowMat = glow(spec.glow ?? C.lime, 1.6);
  const skinMat = std(spec.skin ?? C.skin);
  const shirtMat = std(spec.shirt ?? C.ink);
  const pantsMat = std(spec.pants ?? 0x26262b);
  const legs = [-1, 1].map((side) => {
    const leg = new THREE.Group();
    leg.position.set(side * 0.14, 0, 0);
    leg.add(box(0.16, 0.86, 0.16, robot ? trimMat : pantsMat, 0, -0.43, 0));
    leg.add(box(0.19, 0.1, 0.28, robot ? bodyMat : std(0x1d1d1f), 0, -0.88, 0.05));
    hips.add(leg);
    return leg;
  });
  hips.add(box(0.5, 0.58, 0.3, robot ? bodyMat : shirtMat, 0, 0.31, 0));
  if (robot) {
    hips.add(box(0.24, 0.18, 0.02, glowMat, 0, 0.38, 0.16));
    hips.add(box(0.52, 0.08, 0.32, trimMat, 0, 0.04, 0));
  } else {
    hips.add(box(0.52, 0.06, 0.32, std(0x1d1d1f), 0, 0.03, 0));
  }
  const arms = [-1, 1].map((side) => {
    const arm = new THREE.Group();
    arm.position.set(side * 0.34, 0.55, 0);
    arm.add(box(0.13, 0.54, 0.13, robot ? trimMat : shirtMat, 0, -0.26, 0));
    arm.add(ball(0.085, robot ? glowMat : skinMat, 0, -0.58, 0, 10));
    hips.add(arm);
    return arm;
  });
  const head = new THREE.Group();
  head.position.set(0, 0.64, 0);
  hips.add(head);
  if (robot) {
    head.add(box(0.46, 0.36, 0.4, bodyMat, 0, 0.19, 0));
    head.add(box(0.36, 0.11, 0.02, glowMat, 0, 0.21, 0.205));
    const earL = cyl(0.05, 0.05, 0.08, trimMat, -0.25, 0.2, 0, 10);
    const earR = cyl(0.05, 0.05, 0.08, trimMat, 0.25, 0.2, 0, 10);
    earL.rotation.z = Math.PI / 2;
    earR.rotation.z = Math.PI / 2;
    head.add(earL, earR);
    if (spec.accessory === "antenna") {
      head.add(cyl(0.015, 0.015, 0.26, trimMat, 0, 0.5, 0, 8));
      head.add(ball(0.05, glowMat, 0, 0.65, 0, 10));
    } else if (spec.accessory === "beret") {
      head.add(cyl(0.27, 0.25, 0.08, std(0x1d1d1f), 0.03, 0.42, 0, 18));
      head.add(ball(0.04, glowMat, 0.03, 0.48, 0, 8));
    } else if (spec.accessory === "headset") {
      const band = new THREE.Mesh(new THREE.TorusGeometry(0.25, 0.025, 8, 24, Math.PI), trimMat);
      band.position.set(0, 0.2, 0);
      head.add(band);
      head.add(box(0.03, 0.03, 0.2, trimMat, 0.25, 0.1, 0.1));
      head.add(ball(0.04, glowMat, 0.25, 0.08, 0.2, 8));
    } else if (spec.accessory === "visor") {
      head.add(box(0.5, 0.14, 0.12, glowMat, 0, 0.22, 0.17));
      head.add(box(0.12, 0.1, 0.3, trimMat, 0, 0.42, -0.02));
    } else if (spec.accessory === "cap") {
      head.add(cyl(0.25, 0.25, 0.12, trimMat, 0, 0.43, 0, 18));
      head.add(box(0.42, 0.03, 0.24, trimMat, 0, 0.38, 0.24));
    }
  } else {
    head.add(ball(0.21, skinMat, 0, 0.22, 0, 18));
    const hair = new THREE.Mesh(new THREE.SphereGeometry(0.225, 18, 10, 0, TAU, 0, Math.PI * 0.56), std(spec.hair ?? C.hair));
    hair.position.set(0, 0.24, -0.01);
    hair.castShadow = true;
    head.add(hair);
    head.add(ball(0.025, std(0x1b1b1b), -0.08, 0.24, 0.19, 8));
    head.add(ball(0.025, std(0x1b1b1b), 0.08, 0.24, 0.19, 8));
    if (spec.accessory === "glasses") {
      const frame = std(0x111111);
      [-0.08, 0.08].forEach((x) => {
        const lens = new THREE.Mesh(new THREE.TorusGeometry(0.05, 0.012, 6, 16), frame);
        lens.position.set(x, 0.24, 0.205);
        head.add(lens);
      });
      head.add(box(0.06, 0.012, 0.012, frame, 0, 0.245, 0.205));
    }
  }
  const carry = new THREE.Group();
  carry.position.set(0, 0.3, 0.46);
  hips.add(carry);
  return { root, body, hips, head, arms, legs, carry };
}

class Actor {
  constructor(spec, key) {
    this.key = key;
    this.rig = makeCharacter(spec);
    this.root = this.rig.root;
    this.pos = new THREE.Vector3();
    this.yaw = 0;
    this.speed = 0;
    this.maxSpeed = spec.speed ?? 2.6;
    this.baseSpeed = this.maxSpeed;
    this.path = [];
    this.mode = "idle";
    this.phase = Math.random() * TAU;
    this.carrying = null;
    this.override = 0;
    this.overrideMode = "idle";
    this.dt = 0.016;
    this.task = null;
    this.pick = new THREE.Mesh(new THREE.CapsuleGeometry(0.4, 1.3, 2, 8), new THREE.MeshBasicMaterial({ visible: false }));
    this.pick.position.y = 1;
    this.pick.userData.key = key;
    this.root.add(this.pick);
  }

  place(x, z, yaw) {
    this.pos.set(x, 0, z);
    if (yaw !== undefined) this.yaw = yaw;
    this.path = [];
    this.root.position.copy(this.pos);
    this.root.rotation.y = this.yaw;
  }

  step(dt, t, world) {
    this.dt = dt;
    if (this.task && this.task.next().done) this.task = null;
    if (this.path.length) {
      const target = this.path[0];
      const dx = target.x - this.pos.x;
      const dz = target.z - this.pos.z;
      const dist = Math.hypot(dx, dz);
      const move = this.maxSpeed * dt;
      if (dist <= move + 0.02) {
        this.pos.x = target.x;
        this.pos.z = target.z;
        this.path.shift();
      } else {
        this.pos.x += (dx / dist) * move;
        this.pos.z += (dz / dist) * move;
        this.yaw = dampAngle(this.yaw, Math.atan2(dx, dz), 10, dt);
      }
      this.speed = damp(this.speed, this.maxSpeed, 10, dt);
    } else {
      this.speed = damp(this.speed, 0, 12, dt);
    }
    this.animate(dt, t);
    this.root.position.copy(this.pos);
    this.root.rotation.y = this.yaw;
  }

  animate(dt, t) {
    const r = this.rig;
    const walk = clamp(this.speed / 2.6, 0, 1.6);
    if (walk > 0.05) this.phase += dt * (5.2 + walk * 2.8);
    const swing = Math.sin(this.phase) * 0.8 * Math.min(walk, 1);
    let legL = swing, legR = -swing, armL = -swing * 0.9, armR = swing * 0.9;
    let bob = Math.abs(Math.sin(this.phase)) * 0.06 * Math.min(walk, 1);
    let headX = 0, lean = 0.06 * Math.min(walk, 1), shake = 0;
    const idle = walk < 0.05;
    if (idle) {
      armL = Math.sin(t * 1.4 + this.phase) * 0.05;
      armR = -armL;
      bob = Math.sin(t * 1.8 + this.phase) * 0.012;
    }
    if (this.carrying) { armL = -1.15; armR = -1.15; }
    switch (this.mode) {
      case "work":
        armL = -1.2 + Math.sin(t * 15) * 0.09;
        armR = -1.2 + Math.sin(t * 15 + 1.7) * 0.09;
        headX = 0.2;
        lean = 0.07;
        break;
      case "cheer":
        armL = -2.9 + Math.sin(t * 13) * 0.25;
        armR = -2.9 + Math.sin(t * 13 + 1) * 0.25;
        bob = Math.abs(Math.sin(t * 7)) * 0.3;
        break;
      case "alert":
        armL = -2.7;
        armR = -2.7;
        shake = Math.sin(t * 42) * 0.05;
        break;
      case "wave":
        armR = -2.6 + Math.sin(t * 8) * 0.45;
        break;
      default:
    }
    const rate = 16;
    r.legs[0].rotation.x = damp(r.legs[0].rotation.x, legL, rate, dt);
    r.legs[1].rotation.x = damp(r.legs[1].rotation.x, legR, rate, dt);
    r.arms[0].rotation.x = damp(r.arms[0].rotation.x, armL, rate, dt);
    r.arms[1].rotation.x = damp(r.arms[1].rotation.x, armR, rate, dt);
    r.head.rotation.x = damp(r.head.rotation.x, headX, rate, dt);
    r.hips.rotation.x = damp(r.hips.rotation.x, lean, 8, dt);
    r.body.position.y = bob;
    r.body.rotation.z = shake;
  }

  /* Tugas berupa generator: setiap yield menunggu satu frame. */
  *go(x, z, world) {
    if (reduceMotion()) { this.pos.set(x, 0, z); this.path = []; return; }
    this.path = world.findPath(this.pos.x, this.pos.z, x, z);
    while (this.path.length) yield;
  }

  *wait(seconds) {
    let left = seconds;
    while (left > 0) { left -= this.dt; yield; }
  }
}

/* ---------- stasiun ---------- */
const localToWorld = (station, lx, lz) => {
  const s = Math.sin(station.rot), c = Math.cos(station.rot);
  return { x: station.x + lx * c + lz * s, z: station.z - lx * s + lz * c };
};
const rotatedHalf = (rot, hx, hz) => ({ hx: Math.abs(Math.cos(rot)) * hx + Math.abs(Math.sin(rot)) * hz, hz: Math.abs(Math.sin(rot)) * hx + Math.abs(Math.cos(rot)) * hz });

function addDesk(group, width = 2.6, depth = 1.1) {
  const ink = std(C.ink);
  group.add(box(width, 0.08, depth, std(C.paper), 0, 0.78, 0));
  group.add(box(0.08, 0.74, depth - 0.1, ink, -width / 2 + 0.1, 0.37, 0));
  group.add(box(0.08, 0.74, depth - 0.1, ink, width / 2 - 0.1, 0.37, 0));
  group.add(box(width - 0.3, 0.5, 0.06, ink, 0, 0.5, -depth / 2 + 0.1));
  group.add(box(width, 0.03, 0.03, glow(C.lime, 0.9), 0, 0.805, depth / 2 + 0.005));
}
function addMonitor(group, x, z, texture, w = 0.95, h = 0.58) {
  const ink = std(C.ink);
  group.add(cyl(0.07, 0.1, 0.22, ink, x, 0.93, z, 10));
  group.add(box(w + 0.08, h + 0.08, 0.05, ink, x, 1.32, z));
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: texture }));
  screen.position.set(x, 1.32, z + 0.03);
  group.add(screen);
}
function addPlant(parent, x, z, scale = 1) {
  const plant = new THREE.Group();
  plant.position.set(x, 0, z);
  plant.scale.setScalar(scale);
  plant.add(cyl(0.3, 0.22, 0.5, std(C.pot), 0, 0.25, 0, 12));
  [[0, 0.95, 0, 0.42], [0.2, 0.75, 0.12, 0.3], [-0.18, 0.8, -0.1, 0.32]].forEach(([px, py, pz, r]) => plant.add(ball(r, std(C.leaf, { flatShading: true }), px, py, pz, 8)));
  parent.add(plant);
  return plant;
}

function buildOrchestrator(order) {
  const group = new THREE.Group();
  const ink = std(C.ink);
  group.add(cyl(1.3, 1.5, 0.78, ink, 0, 0.39, 0, 36));
  group.add(cyl(1.75, 1.75, 0.07, std(C.paper), 0, 0.815, 0, 48));
  group.add(cyl(1.77, 1.77, 0.025, glow(C.lime, 0.9), 0, 0.77, 0, 48));
  group.add(cyl(0.22, 0.34, 0.6, ink, 0, 1.15, 0, 16));
  const holo = new THREE.Group();
  holo.position.y = 1.95;
  group.add(holo);
  const wire = new THREE.MeshBasicMaterial({ color: C.lime, wireframe: true });
  const core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.46, 1), wire);
  const ringMat = new THREE.MeshBasicMaterial({ color: C.lime });
  const ringA = new THREE.Mesh(new THREE.TorusGeometry(0.82, 0.018, 8, 56), ringMat);
  const ringB = new THREE.Mesh(new THREE.TorusGeometry(0.82, 0.018, 8, 56), ringMat);
  ringA.rotation.x = Math.PI / 2.3;
  ringB.rotation.set(Math.PI / 2.3, 0, Math.PI / 1.8);
  holo.add(core, ringA, ringB);
  const bulbs = {};
  order.slice(1).forEach((key, i) => {
    const a = 0.45 + (i / 7) * TAU;
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(key === "verifikasi" ? 0.14 : 0.1, 14, 10), glow(0x8d8d8d, 1.1));
    bulb.position.set(Math.sin(a) * 1.5, 0.9, Math.cos(a) * 1.5);
    group.add(bulb);
    bulbs[key] = bulb;
  });
  const station = { group, hx: 1.8, hz: 1.8, extra: [], work: [0, -2.7], visit: [0, 2.6], package: [0.8, 0.86, 0.9], tagY: 3.0 };
  station.animate = (dt, t, state, all) => {
    const fast = state === "berjalan" ? 2.6 : 0.6;
    core.rotation.y += dt * fast;
    core.rotation.x += dt * fast * 0.5;
    ringA.rotation.z += dt * fast * 0.9;
    ringB.rotation.y += dt * fast * 0.7;
    ringMat.color.setHex(state === "gagal" ? STATE_COLOR.gagal : C.lime);
    for (const [key, bulb] of Object.entries(bulbs)) {
      const value = all[key] || "menunggu";
      bulb.material.color.setHex(STATE_COLOR[value]);
      bulb.material.emissive.setHex(STATE_COLOR[value]);
      bulb.material.emissiveIntensity = value === "berjalan" || value === "menunggu-anda" ? 1.3 + Math.sin(t * 5) * 0.6 : 0.9;
    }
  };
  return station;
}

function buildInterview() {
  const group = new THREE.Group();
  addDesk(group);
  const ink = std(C.ink);
  group.add(box(0.66, 0.03, 0.46, ink, -0.55, 0.835, 0.05));
  const lid = box(0.66, 0.44, 0.03, ink, -0.55, 1.06, -0.18);
  lid.rotation.x = -0.18;
  group.add(lid);
  const laptopScreen = new THREE.Mesh(new THREE.PlaneGeometry(0.58, 0.36), new THREE.MeshBasicMaterial({ map: screenTexture("text") }));
  laptopScreen.position.set(-0.55, 1.06, -0.158);
  laptopScreen.rotation.set(-0.18, Math.PI, 0);
  group.add(laptopScreen);
  group.add(box(0.5, 0.025, 0.36, std(C.lime), 0.55, 0.835, 0.12));
  group.add(box(0.02, 0.026, 0.3, ink, 0.55, 0.85, 0.12));
  group.add(cyl(0.05, 0.05, 0.16, std(C.steel), 0.1, 0.9, 0.2, 12));
  const chair = new THREE.Group();
  chair.position.set(-1.0, 0, 1.2);
  chair.rotation.y = Math.PI * 0.85;
  chair.add(box(0.55, 0.08, 0.55, ink, 0, 0.5, 0));
  chair.add(box(0.55, 0.5, 0.08, ink, 0, 0.8, -0.27));
  chair.add(cyl(0.04, 0.04, 0.5, std(C.steel), 0, 0.25, 0, 8));
  group.add(chair);
  addPlant(group, 1.9, -0.9, 0.8);
  return { group, hx: 1.3, hz: 0.6, extra: [], work: [0, -1.4], visit: [0.9, 2.0], package: [0.5, 0.86, 0.3], tagY: 2.4, animate() {} };
}

function buildStrategist() {
  const group = new THREE.Group();
  addDesk(group);
  addMonitor(group, 0.35, -0.15, screenTexture("text"));
  group.add(cyl(0.09, 0.07, 0.12, std(C.white), -0.8, 0.88, 0.1, 12));
  group.add(box(0.5, 0.025, 0.36, std(C.lime), -0.55, 0.835, 0.15));
  const board = new THREE.Group();
  board.position.set(0, 0, -2.4);
  board.add(box(2.5, 1.5, 0.06, std(C.steel), 0, 1.55, 0));
  const face = new THREE.Mesh(new THREE.PlaneGeometry(2.36, 1.36), new THREE.MeshBasicMaterial({ map: boardTexture() }));
  face.position.set(0, 1.55, 0.04);
  board.add(face);
  board.add(box(0.06, 1.0, 0.06, std(C.steel), -1.1, 0.5, -0.08));
  board.add(box(0.06, 1.0, 0.06, std(C.steel), 1.1, 0.5, -0.08));
  group.add(board);
  return { group, hx: 1.3, hz: 0.6, extra: [{ lx: 0, lz: -2.4, hx: 1.3, hz: 0.18 }], work: [0, -1.4], visit: [0, 2.0], package: [0.9, 0.86, 0.2], tagY: 2.9, animate() {} };
}

function buildLogoDesigner() {
  const group = new THREE.Group();
  addDesk(group);
  addMonitor(group, -0.2, -0.15, screenTexture("logo"), 1.1, 0.68);
  const tablet = box(0.7, 0.03, 0.46, std(C.ink), 0.75, 0.84, 0.15);
  tablet.rotation.x = -0.12;
  group.add(tablet);
  group.add(box(0.5, 0.012, 0.02, glow(C.lime, 1.1), 0.75, 0.862, 0.2));
  const easel = new THREE.Group();
  easel.position.set(2.0, 0, -0.1);
  easel.rotation.y = -0.45;
  [[-0.38, 0], [0.38, 0], [0, -0.45]].forEach(([x, z], i) => {
    const leg = box(0.05, 1.8, 0.05, std(C.wood), x, 0.9, z);
    leg.rotation.z = i === 2 ? 0 : (x > 0 ? -0.1 : 0.1);
    leg.rotation.x = i === 2 ? -0.28 : 0.1;
    easel.add(leg);
  });
  easel.add(box(0.95, 1.15, 0.05, std(C.white), 0, 1.35, 0.06));
  const canvas = new THREE.Mesh(new THREE.PlaneGeometry(0.88, 1.1), new THREE.MeshBasicMaterial({ map: easelTexture() }));
  canvas.position.set(0, 1.35, 0.1);
  easel.add(canvas);
  group.add(easel);
  return { group, hx: 1.3, hz: 0.6, extra: [{ lx: 2.0, lz: -0.1, hx: 0.5, hz: 0.5 }], work: [0, -1.4], visit: [0, 2.0], package: [0.9, 0.86, 0.3], tagY: 2.9, animate() {} };
}

function buildExport() {
  const group = new THREE.Group();
  const ink = std(C.ink);
  group.add(box(3.2, 0.8, 1.3, ink, 0, 0.4, 0));
  group.add(box(3.0, 0.06, 0.86, std(0x383838), 0, 0.83, 0));
  group.add(box(3.2, 0.03, 0.03, glow(C.lime, 1), 0, 0.82, 0.66));
  const files = [];
  for (let i = 0; i < 6; i += 1) {
    const file = box(0.5, 0.05, 0.36, std(C.paper), -1.3 + i * 0.52, 0.89, 0);
    group.add(file);
    files.push(file);
  }
  const gears = [-1.0, 0, 1.0].map((x, i) => {
    const pivot = new THREE.Group();
    pivot.position.set(x, 0.45, 0.68);
    pivot.rotation.x = Math.PI / 2;
    const gear = cyl(0.2, 0.2, 0.06, glow(i === 1 ? C.lime : 0xd4d4d8, 0.6), 0, 0, 0, 10);
    pivot.add(gear);
    group.add(pivot);
    return gear;
  });
  group.add(box(0.9, 0.5, 0.06, ink, -1.0, 1.28, -0.4));
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.42), new THREE.MeshBasicMaterial({ map: screenTexture("text") }));
  screen.position.set(-1.0, 1.28, -0.365);
  screen.rotation.y = Math.PI;
  group.add(screen);
  group.add(box(0.7, 0.3, 0.8, std(0x4a4a4a), 1.95, 0.35, 0));
  const station = { group, hx: 1.6, hz: 0.7, extra: [], work: null, visit: [0, 1.9], package: [1.95, 0.8, 0], tagY: 2.2 };
  let belt = 0;
  station.animate = (dt, t, state) => {
    const working = state === "berjalan";
    belt += dt * (working ? 0.9 : 0);
    files.forEach((file, i) => { file.position.x = -1.3 + ((i * 0.52 + belt) % 3.12); });
    gears.forEach((gear, i) => { gear.rotation.y += dt * (working ? (i % 2 ? -3 : 3) : 0.3); });
  };
  return station;
}

function buildMockup() {
  const group = new THREE.Group();
  const ink = std(C.ink);
  group.add(cyl(1.25, 1.35, 0.45, ink, 0, 0.225, 0, 32));
  const table = new THREE.Group();
  table.position.y = 0.5;
  group.add(table);
  table.add(cyl(1.1, 1.1, 0.07, std(C.paper), 0, 0, 0, 32));
  table.add(cyl(1.12, 1.12, 0.02, glow(C.lime, 0.9), 0, -0.04, 0, 32));
  const mug = new THREE.Group();
  mug.position.set(-0.4, 0.3, 0.1);
  mug.add(cyl(0.27, 0.24, 0.5, std(C.white), 0, 0, 0, 20));
  mug.add(cyl(0.272, 0.272, 0.14, std(C.lime), 0, 0, 0, 20));
  const handle = new THREE.Mesh(new THREE.TorusGeometry(0.15, 0.04, 8, 16, Math.PI * 1.2), std(C.white));
  handle.position.set(0.3, 0, 0);
  handle.rotation.z = -Math.PI * 0.6;
  mug.add(handle);
  table.add(mug);
  const cake = box(0.62, 0.36, 0.62, std(C.kraft), 0.45, 0.22, -0.1);
  table.add(cake);
  table.add(box(0.64, 0.05, 0.12, std(C.lime), 0.45, 0.24, -0.1));
  group.add(cyl(0.05, 0.05, 2.5, ink, -0.2, 1.25, -1.1, 8));
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.75, 0.05, 10, 40), glow(0xffffff, 1.4));
  ring.position.set(-0.2, 2.45, -0.9);
  ring.rotation.x = Math.PI / 2.4;
  group.add(ring);
  const station = { group, hx: 1.3, hz: 1.3, extra: [], work: null, visit: [0, 2.3], package: [0.0, 0.62, 0.55], tagY: 2.9 };
  station.animate = (dt, t, state) => {
    table.rotation.y += dt * (state === "berjalan" ? 1.6 : 0.18);
    ring.material.emissiveIntensity = state === "berjalan" ? 1.8 + Math.sin(t * 12) * 0.6 : 1.1;
  };
  return station;
}

function buildGuideline() {
  const group = new THREE.Group();
  const ink = std(C.ink);
  group.add(box(1.5, 0.9, 0.9, ink, 0, 0.45, 0));
  const top = box(1.7, 0.08, 1.05, std(C.paper), 0, 1.0, 0);
  top.rotation.x = -0.3;
  group.add(top);
  const book = new THREE.Group();
  book.position.set(0, 1.12, 0.02);
  book.rotation.x = -0.3;
  group.add(book);
  const coverL = box(0.82, 0.05, 0.98, std(C.lime), -0.42, 0, 0);
  coverL.rotation.z = 0.08;
  const coverR = box(0.82, 0.05, 0.98, std(C.lime), 0.42, 0, 0);
  coverR.rotation.z = -0.08;
  book.add(coverL, coverR);
  book.add(box(0.74, 0.04, 0.9, std(C.white), -0.4, 0.05, 0));
  book.add(box(0.74, 0.04, 0.9, std(C.white), 0.4, 0.05, 0));
  const flipPivot = new THREE.Group();
  flipPivot.position.set(0, 0.07, 0);
  const page = box(0.74, 0.012, 0.88, std(0xfafafa), 0.37, 0, 0);
  flipPivot.add(page);
  book.add(flipPivot);
  group.add(box(0.6, 0.18, 0.8, std(C.white), 1.4, 0.09, 0.1));
  group.add(box(0.6, 0.05, 0.8, std(C.lime), 1.4, 0.2, 0.1));
  const station = { group, hx: 1.0, hz: 0.65, extra: [], work: null, visit: [0, 1.9], package: [1.4, 0.3, 0.1], tagY: 2.2 };
  let flip = 0;
  station.animate = (dt, t, state) => {
    flip = (flip + dt * (state === "berjalan" ? 2.2 : 0)) % 2;
    const angle = flip < 1 ? -flip * Math.PI : -(2 - flip) * Math.PI;
    flipPivot.rotation.z = state === "berjalan" ? angle : 0;
  };
  return station;
}

function buildVerifikasi() {
  const group = new THREE.Group();
  const ink = std(C.ink);
  [-1.7, 1.7].forEach((x) => {
    group.add(box(0.42, 3.1, 0.42, ink, x, 1.55, 0));
    group.add(box(0.46, 0.08, 0.46, std(C.lime), x, 0.04, 0));
    group.add(ball(0.12, glow(C.lime, 1.4), x, 3.2, 0, 10));
  });
  group.add(box(4.0, 0.46, 0.5, std(C.lime), 0, 3.1, 0));
  group.add(box(3.4, 0.05, 0.54, ink, 0, 3.1, 0));
  const shape = new THREE.Shape();
  shape.moveTo(0, 0.9);
  shape.lineTo(0.7, 0.62);
  shape.lineTo(0.7, 0.0);
  shape.quadraticCurveTo(0.7, -0.6, 0, -0.95);
  shape.quadraticCurveTo(-0.7, -0.6, -0.7, 0.0);
  shape.lineTo(-0.7, 0.62);
  shape.closePath();
  const shieldMat = glow(C.lime, 0.8);
  const shield = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: 0.16, bevelEnabled: false }), shieldMat);
  shield.position.set(0, 2.2, -0.08);
  shield.castShadow = true;
  group.add(shield);
  const tick = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.55, 0.06), std(C.ink));
  tick.position.set(0.14, 2.14, 0.2);
  tick.rotation.z = -0.8;
  const tick2 = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.3, 0.06), std(C.ink));
  tick2.position.set(-0.17, 2.0, 0.2);
  tick2.rotation.z = 0.8;
  group.add(tick, tick2);
  const pad = box(3.0, 0.04, 1.7, std(0x2b2b2b), 0, 0.02, 0);
  group.add(pad);
  group.add(box(3.1, 0.045, 0.06, glow(C.lime, 0.9), 0, 0.03, 0.82));
  group.add(box(3.1, 0.045, 0.06, glow(C.lime, 0.9), 0, 0.03, -0.82));
  const beam = new THREE.Mesh(new THREE.PlaneGeometry(3.0, 2.6), new THREE.MeshBasicMaterial({ color: C.lime, transparent: true, opacity: 0.2, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
  beam.position.set(0, 1.4, 0);
  group.add(beam);
  const station = { group, hx: 0.3, hz: 0.3, noBody: true, extra: [], work: null, visit: [0, 2.6], package: [0, 0.35, 0.3], tagY: 4.0 };
  station.colliders = [{ lx: -1.7, lz: 0, hx: 0.35, hz: 0.35 }, { lx: 1.7, lz: 0, hx: 0.35, hz: 0.35 }];
  station.animate = (dt, t, state) => {
    const scanning = state === "berjalan";
    beam.visible = scanning;
    beam.position.y = 1.4 + Math.sin(t * 2.2) * 1.0;
    const color = STATE_COLOR[state] ?? C.lime;
    shieldMat.color.setHex(state === "menunggu" || state === "dilewati" ? 0x8d8d8d : color);
    shieldMat.emissive.setHex(state === "menunggu" || state === "dilewati" ? 0x2a2a2a : color);
    shieldMat.emissiveIntensity = state === "menunggu-anda" ? 0.9 + Math.sin(t * 5) * 0.5 : state === "selesai" ? 1.2 : 0.8;
    shield.rotation.y = state === "selesai" ? Math.sin(t * 1.4) * 0.35 : 0;
  };
  return station;
}

const BUILDERS = { interview: buildInterview, strategist: buildStrategist, logo_designer: buildLogoDesigner, export: buildExport, mockup: buildMockup, guideline: buildGuideline, verifikasi: buildVerifikasi };

/* ---------- ruangan ---------- */
const FLOOR_STYLE = {
  wood: (g, w, h) => {
    g.fillStyle = "#b98a5b"; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 8; i += 1) {
      g.fillStyle = i % 2 ? "#b07f50" : "#c29466";
      g.fillRect(0, i * (h / 8), w, h / 8 - 3);
      g.fillStyle = "#8f6640";
      g.fillRect(((i * 97) % w), i * (h / 8), 3, h / 8);
    }
  },
  carpet: (g, w, h) => {
    g.fillStyle = "#3b5b86"; g.fillRect(0, 0, w, h);
    g.fillStyle = "#44669a";
    for (let y = 0; y < h; y += 16) for (let x = (y / 16) % 2 ? 8 : 0; x < w; x += 16) g.fillRect(x, y, 8, 8);
  },
  concrete: (g, w, h) => {
    g.fillStyle = "#9a9a96"; g.fillRect(0, 0, w, h);
    ["#fbbf24", "#60a5fa", "#f87171", "#a3e635"].forEach((color, i) => {
      g.fillStyle = color; g.globalAlpha = 0.55;
      g.beginPath(); g.arc(40 + i * 60, 60 + (i % 2) * 120, 10 + i * 3, 0, TAU); g.fill();
    });
    g.globalAlpha = 1; g.strokeStyle = "#8a8a86"; g.lineWidth = 3; g.strokeRect(1, 1, w - 2, h - 2);
  },
  tech: (g, w, h) => {
    g.fillStyle = "#1f2a30"; g.fillRect(0, 0, w, h);
    g.strokeStyle = "#22d3ee"; g.globalAlpha = 0.35; g.lineWidth = 3;
    g.strokeRect(2, 2, w - 4, h - 4);
    g.beginPath(); g.moveTo(w / 2, 0); g.lineTo(w / 2, h / 2); g.lineTo(w, h / 2); g.stroke();
    g.globalAlpha = 1;
  },
  checker: (g, w, h) => {
    g.fillStyle = "#f4f4f5"; g.fillRect(0, 0, w, h);
    g.fillStyle = "#27272a"; g.fillRect(0, 0, w / 2, h / 2); g.fillRect(w / 2, h / 2, w / 2, h / 2);
  },
  parquet: (g, w, h) => {
    g.fillStyle = "#8b5a3c"; g.fillRect(0, 0, w, h);
    g.fillStyle = "#a06b48";
    for (let i = 0; i < 4; i += 1) g.fillRect(i * 64 + 4, (i % 2) * 128 + 4, 56, 120);
    for (let i = 0; i < 4; i += 1) g.fillRect((i % 2) * 128 + 4, i * 64 + 4, 120, 56);
  },
  tile: (g, w, h) => {
    g.fillStyle = "#f1f5f3"; g.fillRect(0, 0, w, h);
    g.strokeStyle = "#cfdcd5"; g.lineWidth = 4; g.strokeRect(2, 2, w - 4, h - 4);
    g.strokeStyle = "#34d399"; g.globalAlpha = 0.5; g.beginPath(); g.moveTo(0, h - 3); g.lineTo(w, h - 3); g.stroke(); g.globalAlpha = 1;
  },
  control: (g, w, h) => {
    g.fillStyle = "#1c1c1e"; g.fillRect(0, 0, w, h);
    g.strokeStyle = "#a3e635"; g.globalAlpha = 0.3; g.lineWidth = 2;
    for (let i = 0; i <= 4; i += 1) { g.beginPath(); g.moveTo(i * w / 4, 0); g.lineTo(i * w / 4, h); g.moveTo(0, i * h / 4); g.lineTo(w, i * h / 4); g.stroke(); }
    g.globalAlpha = 1;
  },
};
const FLOOR_TILE = { wood: 3, carpet: 2, concrete: 4, tech: 2, checker: 1.5, parquet: 2.5, tile: 1.5, control: 4 };
const hexCss = (color) => `#${color.toString(16).padStart(6, "0")}`;
const signTexture = (title, accent) => canvasTexture(512, 96, (g, w, h) => {
  g.fillStyle = "#0a0a0a"; roundedRect(g, 0, 0, w, h, 18); g.fill();
  g.fillStyle = hexCss(accent); roundedRect(g, 14, 18, 18, h - 36, 6); g.fill();
  g.fillStyle = "#ffffff"; g.font = '700 44px Poppins, Arial, sans-serif'; g.textBaseline = "middle";
  const fit = Math.min(1, (w - 70) / g.measureText(title).width);
  g.font = `700 ${Math.floor(44 * fit)}px Poppins, Arial, sans-serif`;
  g.fillText(title, 48, h / 2 + 2);
});

function addBookshelf(parent, colors) {
  const shelf = new THREE.Group();
  shelf.add(box(1.6, 2.0, 0.4, std(C.wood), 0, 1.0, 0));
  for (let row = 0; row < 3; row += 1) {
    for (let i = 0; i < 7; i += 1) {
      const height = 0.32 + ((i * 7 + row * 3) % 4) * 0.04;
      shelf.add(box(0.16, height, 0.3, std(colors[(i + row) % colors.length]), -0.6 + i * 0.2, 0.25 + row * 0.62 + height / 2, 0.06));
    }
  }
  parent.add(shelf);
  return shelf;
}

function buildRooms(world, obstacles) {
  const animators = [];
  const ink = std(C.ink);
  const slab = box(ROOM.x1 - ROOM.x0 + 0.6, 0.4, ROOM.z1 - ROOM.z0 + 0.6, std(0x3b3b3b), 0, -0.22, 0);
  slab.castShadow = false;
  world.add(slab);
  const hallTex = floorTexture();
  hallTex.wrapS = hallTex.wrapT = THREE.RepeatWrapping;
  hallTex.repeat.set((ROOM.x1 - ROOM.x0) / 2, (HALL.z1 - HALL.z0) / 2);
  const hall = new THREE.Mesh(new THREE.PlaneGeometry(ROOM.x1 - ROOM.x0, HALL.z1 - HALL.z0), new THREE.MeshStandardMaterial({ map: hallTex, roughness: 0.95 }));
  hall.rotation.x = -Math.PI / 2;
  hall.receiveShadow = true;
  world.add(hall);
  const line = box(ROOM.x1 - ROOM.x0 - 2, 0.01, 0.08, glow(C.lime, 0.6), 0, 0.012, 0);
  line.castShadow = false;
  world.add(line);

  const wall = (x0, z0, x1, z1, height, color, accent) => {
    const w = Math.max(0.3, Math.abs(x1 - x0)), d = Math.max(0.3, Math.abs(z1 - z0));
    const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2;
    world.add(box(w, height, d, std(color), cx, height / 2, cz));
    world.add(box(w + 0.02, 0.06, d + 0.02, glow(accent ?? C.lime, 0.7), cx, height + 0.03, cz));
    obstacles.push({ x: cx, z: cz, hx: w / 2, hz: d / 2 });
  };
  // Dinding mendatar dengan satu pintu di tengah ruangan.
  const doorWall = (room, z, height) => {
    const half = DOOR / 2;
    wall(room.x0, z, room.cx - half, z, height, room.wall, room.accent);
    wall(room.cx + half, z, room.x1, z, height, room.wall, room.accent);
    const frame = new THREE.Group();
    frame.position.set(room.cx, 0, z);
    frame.add(box(0.3, 2.7, 0.34, ink, -half - 0.15, 1.35, 0));
    frame.add(box(0.3, 2.7, 0.34, ink, half + 0.15, 1.35, 0));
    const signMat = new THREE.MeshBasicMaterial({ map: signTexture(room.name, room.accent) });
    const header = new THREE.Mesh(new THREE.BoxGeometry(DOOR + 0.6, 0.62, 0.12), [ink, ink, ink, ink, signMat, signMat]);
    header.position.y = 2.55;
    frame.add(header);
    world.add(frame);
  };

  for (const [key, room] of Object.entries(ROOMS)) {
    const width = room.x1 - room.x0, depth = room.z1 - room.z0;
    const tex = canvasTexture(256, 256, FLOOR_STYLE[room.floor]);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(width / FLOOR_TILE[room.floor], depth / FLOOR_TILE[room.floor]);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(width, depth), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.9 }));
    floor.rotation.x = -Math.PI / 2;
    floor.position.set(room.cx, 0.004, room.cz);
    floor.receiveShadow = true;
    world.add(floor);
    if (room.top) {
      wall(room.x0, ROOM.z0, room.x1, ROOM.z0, 3.2, room.wall, room.accent);
      doorWall(room, HALL.z0, 1.4);
    } else {
      wall(room.x0, ROOM.z1, room.x1, ROOM.z1, 0.8, room.wall, room.accent);
      doorWall(room, HALL.z1, 1.4);
    }
    if (room.x0 === ROOM.x0) wall(ROOM.x0, room.z0, ROOM.x0, room.z1, 1.6, room.wall, room.accent);
    if (room.x1 === ROOM.x1) wall(ROOM.x1, room.z0, ROOM.x1, room.z1, 1.6, room.wall, room.accent);
    else wall(room.x1, room.z0, room.x1, room.z1, 1.6, 0xdedede, room.accent);
    animators.push(...decorate(key, room, world, obstacles));
  }
  wall(ROOM.x0, HALL.z0, ROOM.x0, HALL.z1, 1.6, C.wall);
  wall(ROOM.x1, HALL.z0, ROOM.x1, HALL.z1, 1.6, C.wall);
  addPlant(world, ROOM.x0 + 1.2, 0, 1.1);
  addPlant(world, ROOM.x1 - 1.2, 0, 1.1);
  obstacles.push({ x: ROOM.x0 + 1.2, z: 0, hx: 0.4, hz: 0.4 }, { x: ROOM.x1 - 1.2, z: 0, hx: 0.4, hz: 0.4 });
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(6.4, 1.6), new THREE.MeshBasicMaterial({ map: brandTexture() }));
  sign.position.set(0, 2.2, ROOM.z0 + 0.17);
  world.add(sign);
  return (t) => animators.forEach((animate) => animate(t));
}

/* Perabot khas tiap ruangan. Koordinat lokal: lx ke samping, lz positif ke arah pintu; obstacle ikut dicatat agar bisa dilewati. */
function decorate(key, room, world, obstacles) {
  const s = room.top ? 1 : -1;
  const animators = [];
  const put = (object, lx, lz, hx = 0, hz = 0, turn = 0) => {
    object.position.set(room.cx + lx * s, object.position.y, room.cz + lz * s);
    object.rotation.y = (room.top ? 0 : Math.PI) + turn;
    world.add(object);
    const swap = Math.abs(Math.sin(turn)) > 0.7;
    if (hx) obstacles.push({ x: room.cx + lx * s, z: room.cz + lz * s, hx: swap ? hz : hx, hz: swap ? hx : hz });
    return object;
  };
  const group = () => new THREE.Group();
  const ink = () => std(C.ink);
  const accent = std(room.accent);
  const plant = (lx, lz, scale = 1) => { const g = group(); addPlant(g, 0, 0, scale); put(g, lx, lz, 0.4 * scale, 0.4 * scale); };
  const rug = (lx, lz, r, color) => {
    const m = new THREE.Mesh(new THREE.CircleGeometry(r, 40), new THREE.MeshStandardMaterial({ color, roughness: 1 }));
    m.rotation.x = -Math.PI / 2;
    m.position.set(room.cx + lx * s, 0.01, room.cz + lz * s);
    m.receiveShadow = true;
    world.add(m);
  };
  // Ruangan baris bawah membelakangi kamera, jadi perabot tinggi di sana diletakkan di dinding samping agar tidak menutupi ruangan.
  switch (key) {
    case "interview": {
      rug(-3.4, 2.2, 1.9, 0xe9c99a);
      const sofa = group();
      sofa.add(box(2.4, 0.45, 0.9, accent, 0, 0.32, 0), box(2.4, 0.7, 0.22, accent, 0, 0.75, -0.36));
      sofa.add(box(0.22, 0.6, 0.9, accent, -1.1, 0.5, 0), box(0.22, 0.6, 0.9, accent, 1.1, 0.5, 0));
      put(sofa, -4.7, 2.2, 1.25, 0.5, Math.PI / 2);
      const table = group();
      table.add(cyl(0.55, 0.55, 0.06, std(C.wood), 0, 0.45, 0, 24), cyl(0.06, 0.08, 0.45, ink(), 0, 0.22, 0, 10));
      table.add(cyl(0.08, 0.07, 0.12, std(C.white), 0.15, 0.54, 0.1, 12));
      put(table, -3.2, 2.2, 0.6, 0.6);
      plant(4.8, -5, 1.1);
      plant(-5, -5, 0.9);
      break;
    }
    case "strategist": {
      const meeting = group();
      meeting.add(cyl(1.0, 1.0, 0.07, std(C.paper), 0, 0.76, 0, 32), cyl(0.12, 0.2, 0.74, ink(), 0, 0.37, 0, 12));
      for (let i = 0; i < 4; i += 1) {
        const a = (i / 4) * TAU + Math.PI / 4;
        meeting.add(box(0.45, 0.5, 0.45, accent, Math.sin(a) * 1.45, 0.25, Math.cos(a) * 1.45));
      }
      put(meeting, 3.5, 2.6, 1.7, 1.7);
      put(addBookshelf(group(), [0x60a5fa, 0xf2f2f2, 0x1e3a8a, 0xa3e635]), -4.3, -5.6, 0.8, 0.25);
      plant(-5, 4.6, 0.9);
      break;
    }
    case "logo_designer": {
      [-3.8, 3.8].forEach((lx, i) => {
        const frame = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 1.2), new THREE.MeshBasicMaterial({ map: i ? easelTexture() : screenTexture("logo") }));
        frame.position.set(room.cx + lx * s, 1.9, room.top ? ROOM.z0 + 0.17 : ROOM.z1 - 0.17);
        frame.rotation.y = room.top ? 0 : Math.PI;
        world.add(frame);
      });
      const paints = group();
      [0xfbbf24, 0x60a5fa, 0xf87171, C.lime].forEach((color, i) => paints.add(cyl(0.2, 0.18, 0.36, std(color), (i % 2) * 0.45, 0.18, Math.floor(i / 2) * 0.45, 14)));
      put(paints, -4.8, 3.2, 0.5, 0.5);
      rug(-3.4, -3.6, 1.2, 0xfde68a);
      plant(5, 4.6, 1);
      break;
    }
    case "export": {
      const lights = [];
      [-3.6, -2.4, -1.2].forEach((lz) => {
        const rack = group();
        rack.add(box(0.7, 2.1, 0.8, std(0x18181b), 0, 1.05, 0));
        for (let i = 0; i < 6; i += 1) {
          const led = box(0.04, 0.05, 0.05, glow(i % 3 ? 0x22d3ee : C.lime, 1.4), 0.36, 0.35 + i * 0.3, 0.2);
          rack.add(led);
          lights.push(led);
        }
        put(rack, -5.1, lz, 0.4, 0.45);
      });
      animators.push((t) => lights.forEach((led, i) => { led.visible = Math.sin(t * (3 + (i % 4)) + i) > -0.3; }));
      const crates = group();
      crates.add(box(0.8, 0.6, 0.8, std(C.kraft), 0, 0.3, 0), box(0.8, 0.6, 0.8, std(C.kraft), 0.85, 0.3, 0.1), box(0.7, 0.5, 0.7, std(C.kraft), 0.4, 0.85, 0.05));
      put(crates, 4.4, 3.6, 0.9, 0.5);
      break;
    }
    case "mockup": {
      const backdrop = group();
      backdrop.add(box(3.6, 2.4, 0.08, std(0xf5f0ff), 0, 1.2, 0), box(3.8, 0.12, 0.2, ink(), 0, 2.45, 0));
      put(backdrop, 5.5, -2.2, 1.9, 0.15, -Math.PI / 2);
      [-3.8, 2.6].forEach((lx) => {
        const light = group();
        light.add(cyl(0.03, 0.03, 1.8, ink(), 0, 0.9, 0, 8), box(0.8, 0.6, 0.5, std(C.white, { emissive: 0xffffff, emissiveIntensity: 0.5 }), 0, 1.9, 0));
        put(light, lx, lx < 0 ? -2.6 : -4.8, 0.35, 0.35, lx < 0 ? 0.5 : -1.2);
      });
      const tripod = group();
      [[-0.2, 0], [0.2, 0], [0, -0.25]].forEach(([x, z]) => tripod.add(box(0.04, 1.3, 0.04, ink(), x, 0.65, z)));
      tripod.add(box(0.35, 0.25, 0.3, ink(), 0, 1.4, 0), cyl(0.09, 0.09, 0.16, std(C.steel), 0, 1.4, 0.2, 12));
      put(tripod, -3.6, 3.6, 0.35, 0.35, Math.PI);
      break;
    }
    case "guideline": {
      const colors = [0xf472b6, 0xa3e635, 0x60a5fa, 0xfbbf24, 0xf2f2f2];
      [-4.0, -1.8].forEach((lz) => {
        put(addBookshelf(group(), colors), -5.4, lz, 0.25, 0.8, Math.PI / 2);
        put(addBookshelf(group(), colors), 5.4, lz, 0.25, 0.8, -Math.PI / 2);
      });
      const chair = group();
      chair.add(box(0.9, 0.4, 0.9, accent, 0, 0.3, 0), box(0.9, 0.7, 0.2, accent, 0, 0.75, -0.35), box(0.18, 0.5, 0.9, accent, -0.45, 0.55, 0), box(0.18, 0.5, 0.9, accent, 0.45, 0.55, 0));
      put(chair, 3.8, 3.4, 0.5, 0.5, -0.6);
      const lamp = group();
      lamp.add(cyl(0.03, 0.03, 1.6, ink(), 0, 0.8, 0, 8), cyl(0.15, 0.3, 0.3, std(0xfff7d6, { emissive: 0xfff3c4, emissiveIntensity: 0.8 }), 0, 1.65, 0, 16));
      put(lamp, 4.9, 4.6, 0.2, 0.2);
      break;
    }
    case "verifikasi": {
      const lockers = group();
      for (let i = 0; i < 4; i += 1) {
        lockers.add(box(0.55, 2.0, 0.5, std(i % 2 ? 0xd1fae5 : 0xa7f3d0), i * 0.58, 1.0, 0));
        lockers.add(box(0.05, 0.2, 0.04, ink(), i * 0.58 + 0.18, 1.1, 0.27));
      }
      put(lockers, 5.4, -4.4, 0.3, 1.2, -Math.PI / 2);
      const vault = group();
      vault.add(cyl(0.9, 0.9, 0.25, std(C.steel, { metalness: 0.5, roughness: 0.4 }), 0, 0, 0, 32));
      vault.add(cyl(0.28, 0.28, 0.3, accent, 0, -0.08, 0, 20));
      vault.rotation.z = Math.PI / 2;
      vault.position.set(room.x0 + 0.3, 1.2, room.cz - 2.6 * s);
      world.add(vault);
      plant(-5, 4.6, 0.9);
      break;
    }
    case "orchestrator": {
      [room.x0 + 0.25, room.x1 - 0.25].forEach((x, i) => {
        const screen = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 1.4), new THREE.MeshBasicMaterial({ map: screenTexture(i ? "logo" : "text") }));
        screen.position.set(x, 2.2, room.cz + 1);
        screen.rotation.y = i ? -Math.PI / 2 : Math.PI / 2;
        world.add(screen, box(0.08, 1.55, 2.75, ink(), x + (i ? 0.06 : -0.06), 2.2, room.cz + 1));
      });
      const consoleDesk = group();
      consoleDesk.add(box(1.6, 0.8, 0.7, ink(), 0, 0.4, 0), box(1.5, 0.03, 0.5, glow(C.lime, 0.6), 0, 0.82, 0));
      put(consoleDesk, -4.3, 2.6, 0.85, 0.4, Math.PI / 2);
      put(consoleDesk.clone(), 4.3, 2.6, 0.85, 0.4, -Math.PI / 2);
      plant(-5, -5, 1);
      plant(5, -5, 1);
      break;
    }
    default:
  }
  return animators;
}

function makeMarker() {
  const marker = new THREE.Group();
  const material = glow(STATE_COLOR["menunggu-anda"], 1.6);
  marker.add(cyl(0.11, 0.07, 0.46, material, 0, 0.3, 0, 10));
  marker.add(ball(0.11, material, 0, -0.08, 0, 10));
  marker.visible = false;
  return marker;
}

/* ---------- jalur jalan (A*) ---------- */
function createWorld(obstacles) {
  const cell = 0.5;
  const cols = Math.round((ROOM.x1 - ROOM.x0) / cell);
  const rows = Math.round((ROOM.z1 - ROOM.z0) / cell);
  const margin = 0.5;
  const blocked = new Uint8Array(cols * rows);
  const center = (cx, cz) => ({ x: ROOM.x0 + (cx + 0.5) * cell, z: ROOM.z0 + (cz + 0.5) * cell });
  for (let cz = 0; cz < rows; cz += 1) {
    for (let cx = 0; cx < cols; cx += 1) {
      const p = center(cx, cz);
      let hit = p.x < ROOM.x0 + 0.7 || p.x > ROOM.x1 - 0.7 || p.z < ROOM.z0 + 0.7 || p.z > ROOM.z1 - 0.7;
      for (const o of obstacles) if (Math.abs(p.x - o.x) < o.hx + margin && Math.abs(p.z - o.z) < o.hz + margin) hit = true;
      blocked[cz * cols + cx] = hit ? 1 : 0;
    }
  }
  const toCell = (x, z) => [clamp(Math.floor((x - ROOM.x0) / cell), 0, cols - 1), clamp(Math.floor((z - ROOM.z0) / cell), 0, rows - 1)];
  const isFree = (x, z) => { const [cx, cz] = toCell(x, z); return !blocked[cz * cols + cx]; };
  function nearestFree(cx, cz) {
    if (!blocked[cz * cols + cx]) return [cx, cz];
    for (let radius = 1; radius < 14; radius += 1) {
      let best = null, bestDist = Infinity;
      for (let dz = -radius; dz <= radius; dz += 1) {
        for (let dx = -radius; dx <= radius; dx += 1) {
          if (Math.max(Math.abs(dx), Math.abs(dz)) !== radius) continue;
          const nx = cx + dx, nz = cz + dz;
          if (nx < 0 || nz < 0 || nx >= cols || nz >= rows || blocked[nz * cols + nx]) continue;
          const d = dx * dx + dz * dz;
          if (d < bestDist) { bestDist = d; best = [nx, nz]; }
        }
      }
      if (best) return best;
    }
    return [cx, cz];
  }
  const lineClear = (a, b) => {
    const dist = Math.hypot(b.x - a.x, b.z - a.z);
    const steps = Math.max(1, Math.ceil(dist / 0.25));
    for (let i = 1; i <= steps; i += 1) if (!isFree(lerp(a.x, b.x, i / steps), lerp(a.z, b.z, i / steps))) return false;
    return true;
  };
  function findPath(sx, sz, tx, tz) {
    const [scx, scz] = nearestFree(...toCell(sx, sz));
    const [gcx, gcz] = nearestFree(...toCell(tx, tz));
    const start = scz * cols + scx, goal = gcz * cols + gcx;
    const g = new Float32Array(cols * rows).fill(Infinity);
    const from = new Int32Array(cols * rows).fill(-1);
    const closed = new Uint8Array(cols * rows);
    const open = new Heap();
    open.push(0, start);
    g[start] = 0;
    const h = (i) => { const dx = Math.abs((i % cols) - gcx), dz = Math.abs(Math.floor(i / cols) - gcz); return Math.max(dx, dz) + 0.414 * Math.min(dx, dz); };
    while (open.size) {
      const cur = open.pop();
      if (closed[cur]) continue;
      closed[cur] = 1;
      if (cur === goal) break;
      const cx = cur % cols, cz = Math.floor(cur / cols);
      for (let dz = -1; dz <= 1; dz += 1) {
        for (let dx = -1; dx <= 1; dx += 1) {
          if (!dx && !dz) continue;
          const nx = cx + dx, nz = cz + dz;
          if (nx < 0 || nz < 0 || nx >= cols || nz >= rows || blocked[nz * cols + nx]) continue;
          if (dx && dz && (blocked[cz * cols + nx] || blocked[nz * cols + cx])) continue;
          const ni = nz * cols + nx;
          const cost = g[cur] + (dx && dz ? 1.414 : 1);
          if (cost < g[ni]) { g[ni] = cost; from[ni] = cur; open.push(cost + h(ni), ni); }
        }
      }
    }
    if (from[goal] < 0 && goal !== start) return [{ x: tx, z: tz }];
    const cells = [];
    for (let i = goal; i !== -1 && i !== start; i = from[i]) cells.push(center(i % cols, Math.floor(i / cols)));
    cells.reverse();
    const end = isFree(tx, tz) ? { x: tx, z: tz } : cells[cells.length - 1] || { x: tx, z: tz };
    if (cells.length) cells[cells.length - 1] = end; else cells.push(end);
    const points = [{ x: sx, z: sz }, ...cells];
    const out = [];
    let i = 0;
    while (i < points.length - 1) {
      let j = points.length - 1;
      while (j > i + 1 && !lineClear(points[i], points[j])) j -= 1;
      out.push(points[j]);
      i = j;
    }
    return out;
  }
  function collide(pos, radius) {
    pos.x = clamp(pos.x, ROOM.x0 + radius + 0.35, ROOM.x1 - radius - 0.35);
    pos.z = clamp(pos.z, ROOM.z0 + radius + 0.35, ROOM.z1 - radius - 0.35);
    for (const o of obstacles) {
      const ex = o.hx + radius, ez = o.hz + radius;
      const dx = pos.x - o.x, dz = pos.z - o.z;
      if (Math.abs(dx) < ex && Math.abs(dz) < ez) {
        const px = ex - Math.abs(dx), pz = ez - Math.abs(dz);
        if (px < pz) pos.x += (dx < 0 ? -1 : 1) * px; else pos.z += (dz < 0 ? -1 : 1) * pz;
      }
    }
  }
  // Titik bebas terdekat, untuk tempat berdiri karakter yang mungkin jatuh di dalam perabot.
  const snap = (x, z) => (isFree(x, z) ? { x, z } : center(...nearestFree(...toCell(x, z))));
  return { findPath, collide, isFree, snap };
}

/* Antrean prioritas biner untuk A*: denah besar membuat pencarian linier terlalu lambat. */
class Heap {
  constructor() { this.keys = []; this.values = []; }
  get size() { return this.keys.length; }
  push(key, value) {
    const k = this.keys, v = this.values;
    let i = k.length;
    k.push(key);
    v.push(value);
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (k[p] <= key) break;
      k[i] = k[p]; v[i] = v[p];
      i = p;
    }
    k[i] = key; v[i] = value;
  }
  pop() {
    const k = this.keys, v = this.values;
    const top = v[0];
    const lastKey = k.pop(), lastValue = v.pop();
    if (k.length) {
      let i = 0;
      for (;;) {
        const l = 2 * i + 1, r = l + 1;
        let m = i, mk = lastKey;
        if (l < k.length && k[l] < mk) { m = l; mk = k[l]; }
        if (r < k.length && k[r] < mk) { m = r; }
        if (m === i) break;
        k[i] = k[m]; v[i] = v[m];
        i = m;
      }
      k[i] = lastKey; v[i] = lastValue;
    }
    return top;
  }
}

/* ---------- adegan ---------- */
async function loadFonts() {
  try {
    await Promise.all(['400 64px "Alfa Slab One"', '700 30px Poppins', '600 24px Poppins'].map((font) => document.fonts.load(font)));
  } catch { /* font cadangan dipakai */ }
}

export async function createOfficeScene(container, hooks) {
  await loadFonts();
  const ORDER = hooks.order;
  const canvas = el("canvas", "scene-canvas");
  canvas.setAttribute("aria-hidden", "true");
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
  } catch (error) {
    throw new Error("WebGL tidak tersedia");
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const world = new THREE.Scene();
  world.background = new THREE.Color(0x2c2c2c);
  world.fog = new THREE.Fog(0x2c2c2c, 80, 150);
  const camera = new THREE.PerspectiveCamera(40, 16 / 9, 0.5, 220);

  /* lampu */
  world.add(new THREE.HemisphereLight(0xffffff, 0x6e6e6e, 1.5));
  const sun = new THREE.DirectionalLight(0xffffff, 2.4);
  sun.position.set(12, 28, 18);
  sun.castShadow = true;
  sun.shadow.mapSize.set(3072, 3072);
  Object.assign(sun.shadow.camera, { left: -30, right: 30, top: 22, bottom: -22, near: 1, far: 80 });
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.03;
  world.add(sun);

  /* ruangan */
  const obstacles = [];
  const animateRooms = buildRooms(world, obstacles);
  const rug = new THREE.Mesh(new THREE.CircleGeometry(3.1, 48), new THREE.MeshStandardMaterial({ color: 0x2f2f2f, roughness: 1 }));
  rug.rotation.x = -Math.PI / 2;
  rug.position.set(SPOTS.orchestrator.x, 0.012, SPOTS.orchestrator.z);
  rug.receiveShadow = true;
  world.add(rug);

  /* stasiun */
  const stations = {};
  for (const key of ORDER) {
    const spot = SPOTS[key];
    const station = key === "orchestrator" ? buildOrchestrator(ORDER) : BUILDERS[key]();
    station.key = key;
    station.x = spot.x;
    station.z = spot.z;
    station.rot = spot.rot;
    station.group.position.set(spot.x, 0, spot.z);
    station.group.rotation.y = station.rot;
    station.visitWorld = localToWorld(station, ...station.visit);
    station.workWorld = station.work ? localToWorld(station, ...station.work) : null;
    const half = rotatedHalf(station.rot, station.hx, station.hz);
    if (!station.noBody) obstacles.push({ x: spot.x, z: spot.z, hx: half.hx, hz: half.hz });
    for (const extra of [...(station.extra || []), ...(station.colliders || [])]) {
      const p = localToWorld(station, extra.lx, extra.lz);
      const h = rotatedHalf(station.rot, extra.hx, extra.hz);
      obstacles.push({ x: p.x, z: p.z, hx: h.hx, hz: h.hz });
    }
    const ringRadius = key === "orchestrator" ? 2.35 : key === "verifikasi" ? 2.2 : 1.9;
    const ring = new THREE.Mesh(new THREE.RingGeometry(ringRadius - 0.1, ringRadius, 56), new THREE.MeshBasicMaterial({ color: STATE_COLOR.menunggu, transparent: true, opacity: 0.7, side: THREE.DoubleSide, depthWrite: false }));
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.03;
    station.group.add(ring);
    station.ring = ring;
    station.marker = makeMarker();
    station.marker.position.set(0, station.tagY - 0.2, 0);
    station.group.add(station.marker);
    const pick = new THREE.Mesh(new THREE.BoxGeometry(station.hx * 2 + 0.6, 2.6, station.hz * 2 + 0.6), new THREE.MeshBasicMaterial({ visible: false }));
    pick.position.y = 1.3;
    pick.userData.key = key;
    station.group.add(pick);
    station.pick = pick;
    station.group.userData.key = key;
    world.add(station.group);
    stations[key] = station;
  }
  const grid = createWorld(obstacles);

  /* jalur alur kerja di lantai */
  const flowMat = new THREE.MeshBasicMaterial({ color: C.lime, transparent: true, opacity: 0.55, depthWrite: false });
  const chevron = new THREE.ConeGeometry(0.16, 0.34, 3);
  const flowMeshes = [];
  const flowKeys = ORDER.slice(1);
  for (let i = 0; i < flowKeys.length - 1; i += 1) {
    const a = stations[flowKeys[i]].visitWorld, b = stations[flowKeys[i + 1]].visitWorld;
    const route = [{ x: a.x, z: a.z }, ...grid.findPath(a.x, a.z, b.x, b.z)];
    for (let s = 0; s < route.length - 1; s += 1) {
      const p = route[s], q = route[s + 1];
      const length = Math.hypot(q.x - p.x, q.z - p.z);
      const count = Math.floor(length / 1.3);
      for (let k = 1; k <= count; k += 1) {
        const f = k / (count + 1);
        const m = new THREE.Mesh(chevron, flowMat);
        m.position.set(lerp(p.x, q.x, f), 0.035, lerp(p.z, q.z, f));
        m.rotation.set(Math.PI / 2, 0, Math.atan2(-(q.x - p.x), q.z - p.z));
        world.add(m);
        flowMeshes.push(m);
      }
    }
  }

  /* paket brand */
  const pkg = new THREE.Group();
  pkg.scale.setScalar(1.5);
  pkg.add(box(0.5, 0.34, 0.4, std(C.lime, { emissive: C.lime, emissiveIntensity: 0.35 }), 0, 0, 0));
  pkg.add(box(0.52, 0.05, 0.1, std(C.ink), 0, 0.03, 0));
  pkg.add(box(0.2, 0.02, 0.2, std(C.white), 0, 0.18, 0));
  world.add(pkg);

  /* karakter: satu di setiap ruangan; karakter yang sedang dikendalikan disebut hero */
  const actors = {};
  for (const key of ORDER) {
    const station = stations[key];
    const actor = new Actor(CAST[key], key);
    const local = station.work || HOME[key] || [0, -(station.hz + 1)];
    const spot = localToWorld(station, ...local);
    actor.home = grid.snap(spot.x, spot.z);
    actor.place(actor.home.x, actor.home.z, station.rot);
    world.add(actor.root);
    actors[key] = actor;
  }
  let hero = actors.interview;
  const heroRing = new THREE.Mesh(new THREE.RingGeometry(0.55, 0.7, 40), new THREE.MeshBasicMaterial({ color: C.lime, transparent: true, opacity: 0.9, side: THREE.DoubleSide, depthWrite: false }));
  heroRing.rotation.x = -Math.PI / 2;
  heroRing.position.y = 0.04;
  world.add(heroRing);
  const pickables = [...Object.values(stations).map((s) => s.pick), ...Object.values(actors).map((a) => a.pick)];
  for (const actor of Object.values(actors)) actor.pick.userData.actor = true;

  /* efek denyut */
  const effects = [];
  const pulseGeo = new THREE.RingGeometry(0.9, 1.0, 48);
  function pulse(key, color) {
    const station = stations[key];
    const material = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.9, side: THREE.DoubleSide, depthWrite: false });
    const m = new THREE.Mesh(pulseGeo, material);
    m.rotation.x = -Math.PI / 2;
    m.position.set(station.x, 0.06, station.z);
    world.add(m);
    effects.push({ mesh: m, life: 0, max: 1.1, scale: key === "orchestrator" ? 3 : 2.4 });
  }

  /* label HTML */
  const layer = el("div", "scene-layer scene-labels");
  const tags = {};
  const makeTag = (key, name) => {
    const tag = el("div", "scene-tag");
    tag.dataset.state = "menunggu";
    const you = el("span", "scene-you", "Anda");
    you.hidden = true;
    tag.append(el("i", "scene-dot"), el("strong", "", name), el("span", "scene-state", ""), you);
    const bubble = el("div", "scene-bubble");
    bubble.hidden = true;
    layer.append(tag, bubble);
    tags[key] = { tag, bubble, you, state: tag.querySelector(".scene-state") };
  };
  for (const key of ORDER) makeTag(key, hooks.agents[key].name);

  /* HUD */
  const chip = el("div", "scene-chip");
  const tools = el("div", "scene-tools");
  const btnMotion = el("button", "small", "Gerak");
  const btnFollow = el("button", "small", "Ikuti");
  const btnTop = el("button", "small", "Atas");
  [btnMotion, btnFollow, btnTop].forEach((b) => { b.type = "button"; b.dataset.keep = ""; });
  btnMotion.setAttribute("aria-label", "Gerak karakter dan animasi di kantor 3D");
  btnFollow.setAttribute("aria-label", "Kamera mengikuti karakter yang Anda kendalikan");
  btnTop.setAttribute("aria-label", "Kamera dari atas untuk melihat seluruh kantor");
  const btnFull = el("button", "small", "Layar penuh");
  btnFull.type = "button";
  btnFull.dataset.keep = "";
  btnFull.setAttribute("aria-label", "Perbesar kantor 3D memenuhi layar (tombol F)");
  tools.append(btnMotion, btnFollow, btnTop, btnFull);
  // Layar penuh memakai Fullscreen API; bila peramban menolaknya, panggung diperbesar memenuhi jendela lewat CSS.
  const isFull = () => document.fullscreenElement === container || container.classList.contains("is-maximized");
  function syncFull() {
    const on = isFull();
    btnFull.textContent = on ? "Keluar layar penuh" : "Layar penuh";
    btnFull.classList.toggle("is-on", on);
    btnFull.setAttribute("aria-pressed", String(on));
    document.body.classList.toggle("scene-maximized", container.classList.contains("is-maximized"));
  }
  async function toggleFull() {
    if (isFull()) {
      if (document.fullscreenElement === container) await document.exitFullscreen().catch(() => {});
      container.classList.remove("is-maximized");
    } else {
      try {
        if (!container.requestFullscreen) throw new Error("tidak didukung");
        await container.requestFullscreen();
      } catch {
        container.classList.add("is-maximized");
      }
    }
    syncFull();
    container.focus({ preventScroll: true });
  }
  btnFull.addEventListener("click", toggleFull);
  document.addEventListener("fullscreenchange", syncFull);
  // Daftar karakter: pilih satu (atau tekan 1 sampai 8) untuk mengendalikannya.
  const cast = el("div", "scene-cast");
  cast.setAttribute("role", "group");
  cast.setAttribute("aria-label", "Pilih karakter yang dikendalikan");
  const castButtons = {};
  ORDER.forEach((key, i) => {
    const button = el("button", "small");
    button.type = "button";
    button.dataset.keep = "";
    button.append(el("kbd", "", String(i + 1)), document.createTextNode(hooks.agents[key].name));
    button.setAttribute("aria-label", `Kendalikan ${hooks.agents[key].name} (tombol ${i + 1})`);
    button.addEventListener("click", () => { control(key); container.focus({ preventScroll: true }); });
    cast.append(button);
    castButtons[key] = button;
  });
  const hint = el("div", "scene-hint", "Pilih karakter (klik karakternya, tombol 1-8, atau daftar di bawah), lalu jalan dengan W A S D atau panah (Shift: lari). E: berinteraksi. F: layar penuh. Klik lantai: jalan ke sana. Seret: putar kamera. Roda: zoom.");
  const prompt = el("button", "scene-prompt");
  prompt.type = "button";
  prompt.dataset.keep = "";
  prompt.hidden = true;
  const pad = el("div", "scene-pad");
  const knob = el("div", "scene-knob");
  pad.append(knob);
  const dialog = el("div", "scene-dialog");
  dialog.hidden = true;
  dialog.setAttribute("role", "dialog");
  const dialogTitle = el("strong", "scene-dialog-title");
  const dialogMeta = el("p", "scene-dialog-meta");
  const dialogText = el("p", "scene-dialog-text");
  const dialogNote = el("p", "scene-dialog-note");
  const dialogControls = el("div", "scene-dialog-actions scene-dialog-controls");
  const dialogClose = el("button", "small", "Tutup");
  const dialogMore = el("button", "small primary", "Detail lengkap");
  [dialogClose, dialogMore].forEach((b) => { b.type = "button"; b.dataset.keep = ""; });
  dialog.append(dialogTitle, dialogMeta, dialogText, dialogNote, dialogControls, el("div", "scene-dialog-actions"));
  dialog.lastChild.append(dialogMore, dialogClose);
  const status = el("div", "scene-status", "Memuat kantor...");
  status.hidden = true;
  container.replaceChildren(canvas, layer, chip, tools, cast, hint, prompt, dialog, pad, status);

  /* keadaan */
  const states = Object.fromEntries(ORDER.map((key) => [key, "menunggu"]));
  const notes = {};
  // Gelembung bicara (serah terima) atau berpikir (panggilan AI) yang dikirim office.js; tampil meski langkahnya tidak aktif.
  let speech = {};
  let selectedKey = null, nearKey = null, ready = false, replaying = false, headline = "", currentProject;
  let packageAt = "interview", packageTarget = "interview";
  const TOP_DIST = 50, TOP_DIST_COMPACT = 62;
  const cam = { mode: "top", yaw: 0, pitch: 1.08, dist: TOP_DIST, goalDist: TOP_DIST, goalPitch: 1.08, target: new THREE.Vector3(0, 0, 0.6) };
  let autoFollow = true;
  let compact = false, sized = false;
  const keys = new Set();
  const stick = { x: 0, y: 0 };
  let click = null;
  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  const floorPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);

  function setCamMode(mode) {
    cam.mode = mode;
    cam.goalDist = mode === "follow" ? (compact ? 12.5 : 15) : (compact ? TOP_DIST_COMPACT : TOP_DIST);
    cam.goalPitch = mode === "follow" ? 0.86 : 1.08;
    if (mode === "top") cam.yaw = 0;
    btnFollow.setAttribute("aria-pressed", String(mode === "follow"));
    btnTop.setAttribute("aria-pressed", String(mode === "top"));
    btnFollow.classList.toggle("is-on", mode === "follow");
    btnTop.classList.toggle("is-on", mode === "top");
  }
  setCamMode("top");
  btnFollow.addEventListener("click", () => { autoFollow = false; setCamMode("follow"); });
  btnTop.addEventListener("click", () => { autoFollow = false; setCamMode("top"); });
  function startFollow() {
    if (autoFollow && cam.mode === "top") { autoFollow = false; setCamMode("follow"); }
  }
  // Gerak mengikuti keinginan pengguna, bukan pengaturan sistem: fitur ini memang berupa permainan. Pilihan disimpan di peramban.
  const MOTION_KEY = "kawanbrand.gerak3d";
  function setMotion(on, save = true) {
    motion = on;
    btnMotion.setAttribute("aria-pressed", String(on));
    btnMotion.classList.toggle("is-on", on);
    if (save) { try { localStorage.setItem(MOTION_KEY, on ? "1" : "0"); } catch { /* penyimpanan tidak tersedia */ } }
  }
  let storedMotion = null;
  try { storedMotion = localStorage.getItem(MOTION_KEY); } catch { /* penyimpanan tidak tersedia */ }
  setMotion(storedMotion !== "0", false);
  btnMotion.addEventListener("click", () => setMotion(!motion));

  /* perilaku NPC */
  const idleMode = (key) => ({ berjalan: "work", "menunggu-anda": key === "logo_designer" ? "wave" : "idle", gagal: "alert" }[states[key]] || "idle");
  const carrier = actors.orchestrator;
  function* orchestratorRoutine() {
    let patrolIn = rand(7, 12);
    for (;;) {
      if (packageAt !== packageTarget) {
        const fromKey = packageAt, toKey = packageTarget;
        const from = stations[fromKey], to = stations[toKey];
        carrier.mode = "idle";
        yield* carrier.go(from.visitWorld.x, from.visitWorld.z, grid);
        carrier.yaw = from.rot + Math.PI;
        from.group.remove(pkg);
        carrier.rig.carry.add(pkg);
        pkg.position.set(0, 0, 0);
        pkg.rotation.set(0, 0, 0);
        carrier.carrying = pkg;
        packageAt = null;
        yield* carrier.wait(0.2);
        yield* carrier.go(to.visitWorld.x, to.visitWorld.z, grid);
        carrier.yaw = to.rot + Math.PI;
        yield* carrier.wait(0.25);
        carrier.rig.carry.remove(pkg);
        to.group.add(pkg);
        pkg.position.set(...to.package);
        carrier.carrying = null;
        packageAt = toKey;
        yield* carrier.go(carrier.home.x, carrier.home.z, grid);
        carrier.yaw = stations.orchestrator.rot;
      } else {
        carrier.mode = idleMode("orchestrator");
        patrolIn -= carrier.dt;
        if (patrolIn <= 0 && !reduceMotion() && !replaying) {
          patrolIn = rand(18, 30);
          const pick = stations[ORDER[1 + Math.floor(Math.random() * (ORDER.length - 1))]];
          yield* carrier.go(pick.visitWorld.x, pick.visitWorld.z, grid);
          carrier.yaw = pick.rot + Math.PI;
          carrier.mode = "wave";
          yield* carrier.wait(1.4);
          yield* carrier.go(carrier.home.x, carrier.home.z, grid);
          carrier.yaw = stations.orchestrator.rot;
        }
        yield;
      }
    }
  }
  carrier.task = orchestratorRoutine();
  // Karakter lain berjalan-jalan di dalam ruangannya sendiri, lalu kembali ke tempat kerjanya.
  function* wanderRoutine(actor) {
    let next = rand(6, 14);
    const room = ROOMS[actor.key];
    for (;;) {
      next -= actor.dt;
      if (next <= 0 && states[actor.key] !== "berjalan" && !reduceMotion() && !replaying) {
        next = rand(10, 20);
        const spot = stations[actor.key];
        let target = null;
        for (let tries = 0; tries < 8 && !target; tries += 1) {
          const x = rand(room.x0 + 1.5, room.x1 - 1.5), z = rand(room.z0 + 1.5, room.z1 - 1.5);
          if (grid.isFree(x, z)) target = { x, z };
        }
        if (target) {
          yield* actor.go(target.x, target.z, grid);
          yield* actor.wait(rand(1.5, 3));
          yield* actor.go(actor.home.x, actor.home.z, grid);
          actor.yaw = spot.rot;
        }
      }
      yield;
    }
  }
  // Karakter yang dilepas dari kendali berjalan pulang ke tempat kerjanya sebelum kembali ke rutinitasnya.
  function* homeThen(actor, routine) {
    if (Math.hypot(actor.pos.x - actor.home.x, actor.pos.z - actor.home.z) > 0.3) {
      yield* actor.go(actor.home.x, actor.home.z, grid);
      actor.yaw = stations[actor.key].rot;
    }
    yield* routine;
  }
  const routineFor = (actor) => homeThen(actor, actor === carrier ? orchestratorRoutine() : wanderRoutine(actor));
  for (const actor of Object.values(actors)) if (actor !== carrier && actor !== hero) actor.task = wanderRoutine(actor);

  function control(key) {
    const next = actors[key];
    if (!next || next === hero) return;
    const previous = hero;
    hero = next;
    next.task = null;
    next.path = [];
    next.override = 0;
    next.mode = "idle";
    // Orchestrator yang diambil alih saat membawa paket langsung menaruhnya di tujuan, agar alur tetap tampil benar.
    if (next === carrier && carrier.carrying) {
      carrier.rig.carry.remove(pkg);
      carrier.carrying = null;
      placePackage(packageTarget);
    }
    previous.path = [];
    previous.mode = "idle";
    previous.maxSpeed = previous.baseSpeed;
    previous.task = routineFor(previous);
    keys.clear();
    selectedKey = key;
    hooks.onSelect(key);
    syncCast();
  }
  function syncCast() {
    for (const [key, button] of Object.entries(castButtons)) {
      const on = actors[key] === hero;
      button.classList.toggle("is-on", on);
      button.setAttribute("aria-pressed", String(on));
    }
  }
  syncCast();

  function placePackage(key) {
    const station = stations[key];
    pkg.parent && pkg.parent.remove(pkg);
    station.group.add(pkg);
    pkg.position.set(...station.package);
    packageAt = packageTarget = key;
  }
  placePackage("interview");

  function resetActors() {
    carrier.carrying = null;
    if (pkg.parent === carrier.rig.carry) carrier.rig.carry.remove(pkg);
    for (const [key, actor] of Object.entries(actors)) {
      actor.override = 0;
      actor.place(actor.home.x, actor.home.z, stations[key].rot);
      actor.task = actor === hero ? null : actor === carrier ? orchestratorRoutine() : wanderRoutine(actor);
    }
  }

  function headKey() {
    for (const key of ORDER.slice(1)) if (states[key] === "berjalan" || states[key] === "menunggu-anda") return key;
    const done = ORDER.slice(1).filter((key) => states[key] === "selesai");
    return done.length ? done[done.length - 1] : "interview";
  }

  function setStates(display, text, meta = {}) {
    const switched = meta.project !== currentProject || Boolean(meta.replaying) !== replaying;
    currentProject = meta.project;
    const first = !ready || switched;
    replaying = Boolean(meta.replaying);
    headline = meta.headline || "";
    speech = meta.speech || {};
    for (const key of ORDER) {
      const prev = states[key], cur = display[key] || "menunggu";
      states[key] = cur;
      notes[key] = (text && text[key]) || "";
      if (!first && prev !== cur) {
        if (prev === "berjalan" && cur === "selesai") {
          pulse(key, STATE_COLOR.selesai);
          if (actors[key]) { actors[key].override = 2.2; actors[key].overrideMode = "cheer"; }
        } else if (cur === "gagal") {
          pulse(key, STATE_COLOR.gagal);
          if (actors[key]) { actors[key].override = 2.4; actors[key].overrideMode = "alert"; }
        } else if (cur === "berjalan") pulse(key, STATE_COLOR.berjalan);
      }
    }
    const target = headKey();
    if (first) { resetActors(); placePackage(target); } else packageTarget = target;
    ready = true;
    chip.textContent = headline;
    chip.hidden = !headline;
    chip.classList.toggle("is-replay", replaying);
  }

  /* input */
  const KEYMAP = { w: "up", arrowup: "up", s: "down", arrowdown: "down", a: "left", arrowleft: "left", d: "right", arrowright: "right" };
  function interact() {
    if (!nearKey) return;
    if (!hooks.isTask(nearKey)) openDialog(nearKey);
    hooks.onInteract(nearKey);
  }
  let dialogKey = null, dialogSig = "";
  function openDialog(key) {
    dialogKey = key;
    dialogSig = "";
    dialog.hidden = false;
    container.classList.add("has-dialog");
    refreshDialog();
  }
  function closeDialog() {
    dialogKey = null;
    dialog.hidden = true;
    container.classList.remove("has-dialog");
  }
  function refreshDialog() {
    if (!dialogKey) return;
    const info = hooks.describe(dialogKey);
    const controls = hooks.controls ? hooks.controls(dialogKey) : [];
    const sig = JSON.stringify(info) + controls.map((item) => `${item.label}${item.disabled ? 0 : 1}`).join("|");
    if (sig === dialogSig) return;
    dialogSig = sig;
    dialog.setAttribute("aria-label", info.title);
    dialog.dataset.state = states[dialogKey];
    dialogTitle.textContent = info.title;
    dialogMeta.textContent = `${info.kind} \u00b7 ${info.state}`;
    dialogText.textContent = info.task;
    dialogNote.textContent = info.note;
    dialogControls.replaceChildren(...controls.map((item) => {
      const button = el("button", `small${item.danger ? " danger" : ""}${item.primary ? " primary" : ""}`, item.label);
      button.type = "button";
      button.dataset.keep = "";
      button.disabled = Boolean(item.disabled);
      button.addEventListener("click", () => item.run());
      return button;
    }));
    dialogControls.hidden = !controls.length;
  }
  dialogClose.addEventListener("click", closeDialog);
  dialogMore.addEventListener("click", () => { if (dialogKey) hooks.onDetail(dialogKey); });
  container.addEventListener("keydown", (event) => {
    const k = event.key.toLowerCase();
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    if (KEYMAP[k]) { keys.add(KEYMAP[k]); hero.path = []; startFollow(); event.preventDefault(); }
    else if (/^[1-8]$/.test(k) && ORDER[Number(k) - 1]) { control(ORDER[Number(k) - 1]); event.preventDefault(); }
    else if (k === "shift") keys.add("run");
    else if (k === "e" || k === "enter" || k === " ") { interact(); event.preventDefault(); }
    else if (k === "c") setCamMode(cam.mode === "follow" ? "top" : "follow");
    else if (k === "f") { toggleFull(); event.preventDefault(); }
    else if (k === "escape") {
      if (dialogKey) closeDialog();
      else if (container.classList.contains("is-maximized")) { container.classList.remove("is-maximized"); syncFull(); }
      else container.blur();
    }
  });
  container.addEventListener("keyup", (event) => {
    const k = event.key.toLowerCase();
    if (KEYMAP[k]) keys.delete(KEYMAP[k]);
    else if (k === "shift") keys.delete("run");
  });
  container.addEventListener("blur", () => { keys.clear(); container.classList.remove("is-active"); });
  container.addEventListener("focus", () => container.classList.add("is-active"));
  prompt.addEventListener("click", interact);

  const pointerAt = (event) => {
    const rect = canvas.getBoundingClientRect();
    ndc.set(((event.clientX - rect.left) / rect.width) * 2 - 1, -(((event.clientY - rect.top) / rect.height) * 2 - 1));
    ray.setFromCamera(ndc, camera);
  };
  canvas.addEventListener("pointerdown", (event) => {
    if (event.button !== 0 && event.pointerType === "mouse") return;
    container.focus({ preventScroll: true });
    click = { x: event.clientX, y: event.clientY, moved: false, id: event.pointerId };
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener("pointermove", (event) => {
    if (!click || click.id !== event.pointerId) return;
    const dx = event.clientX - click.x, dy = event.clientY - click.y;
    if (!click.moved && Math.hypot(dx, dy) < 6) return;
    click.moved = true;
    cam.yaw -= dx * 0.006;
    cam.goalPitch = clamp(cam.goalPitch + dy * 0.004, 0.4, 1.32);
    cam.pitch = cam.goalPitch;
    click.x = event.clientX;
    click.y = event.clientY;
  });
  const finishPointer = (event) => {
    if (!click || click.id !== event.pointerId) return;
    const wasClick = !click.moved;
    click = null;
    if (!wasClick || event.type === "pointercancel") return;
    pointerAt(event);
    const hit = ray.intersectObjects(pickables, false)[0];
    const key = hit && hit.object.userData.key;
    // Klik karakter: ambil alih karakter itu. Klik meja atau mesin: karakter yang dikendalikan berjalan ke sana.
    if (key && hit.object.userData.actor) {
      if (actors[key] === hero) { selectedKey = key; hooks.onSelect(key); } else control(key);
      return;
    }
    if (key) {
      selectedKey = key;
      hooks.onSelect(key);
      const target = stations[key].visitWorld;
      hero.path = grid.findPath(hero.pos.x, hero.pos.z, target.x, target.z);
      return;
    }
    const point = new THREE.Vector3();
    if (ray.ray.intersectPlane(floorPlane, point)) hero.path = grid.findPath(hero.pos.x, hero.pos.z, point.x, point.z);
  };
  canvas.addEventListener("pointerup", finishPointer);
  canvas.addEventListener("pointercancel", finishPointer);
  canvas.addEventListener("wheel", (event) => {
    event.preventDefault();
    cam.goalDist = clamp(cam.goalDist * Math.exp(event.deltaY * 0.0011), 7, 70);
  }, { passive: false });
  pad.addEventListener("pointerdown", (event) => { pad.setPointerCapture(event.pointerId); pad.dataset.drag = "1"; padMove(event); });
  pad.addEventListener("pointermove", (event) => { if (pad.dataset.drag) padMove(event); });
  const padEnd = () => { delete pad.dataset.drag; stick.x = 0; stick.y = 0; knob.style.transform = "translate(0px, 0px)"; };
  pad.addEventListener("pointerup", padEnd);
  pad.addEventListener("pointercancel", padEnd);
  function padMove(event) {
    const rect = pad.getBoundingClientRect();
    const dx = (event.clientX - rect.left - rect.width / 2) / (rect.width / 2);
    const dy = (event.clientY - rect.top - rect.height / 2) / (rect.height / 2);
    const len = Math.hypot(dx, dy) || 1;
    const k = Math.min(1, len);
    stick.x = (dx / len) * k;
    stick.y = (dy / len) * k;
    knob.style.transform = `translate(${stick.x * rect.width * 0.3}px, ${stick.y * rect.height * 0.3}px)`;
    hero.path = [];
    startFollow();
  }

  /* pembaruan per frame: karakter yang dikendalikan digerakkan pengguna, karakter lain mengikuti rutinitasnya */
  const tmp = new THREE.Vector3();
  function updatePlayer(dt) {
    let ix = (keys.has("right") ? 1 : 0) - (keys.has("left") ? 1 : 0) + stick.x;
    let iz = (keys.has("up") ? 1 : 0) - (keys.has("down") ? 1 : 0) - stick.y;
    const len = Math.hypot(ix, iz);
    if (len > 0.05) {
      ix /= Math.max(1, len);
      iz /= Math.max(1, len);
      const sy = Math.sin(cam.yaw), cy = Math.cos(cam.yaw);
      const dx = ix * cy - iz * sy;
      const dz = -ix * sy - iz * cy;
      const speed = (keys.has("run") ? 6 : 3.4) * Math.min(1, len);
      hero.pos.x += dx * speed * dt;
      hero.pos.z += dz * speed * dt;
      grid.collide(hero.pos, 0.4);
      hero.yaw = dampAngle(hero.yaw, Math.atan2(dx, dz), 14, dt);
      hero.speed = damp(hero.speed, speed, 10, dt);
      hero.path = [];
      hero.dt = dt;
      hero.animate(dt, performance.now() / 1000);
      hero.root.position.copy(hero.pos);
      hero.root.rotation.y = hero.yaw;
    } else {
      hero.maxSpeed = keys.has("run") ? 6 : 3.4;
      hero.step(dt, performance.now() / 1000, grid);
      grid.collide(hero.pos, 0.4);
    }
    heroRing.position.x = hero.pos.x;
    heroRing.position.z = hero.pos.z;
  }

  const projected = new THREE.Vector3();
  function placeTag(entry, x, y, z, width, height) {
    projected.set(x, y, z).project(camera);
    const px = ((projected.x + 1) / 2) * width, py = ((1 - projected.y) / 2) * height;
    // Label hanya tampil selama titik jangkarnya ada di dalam panggung; dekat tepi ia digeser masuk agar tidak terpotong.
    const shown = projected.z <= 1 && px >= 0 && px <= width && py >= (compact ? 90 : 16) && py <= height;
    const depth = Math.round((1 - projected.z) * 1000);
    entry.tag.style.opacity = shown ? "1" : "0";
    entry.bubble.style.opacity = shown ? "1" : "0";
    if (!shown) return;
    if (!entry.tag.hidden) {
      if (!entry.tagW) entry.tagW = entry.tag.offsetWidth;
      const half = entry.tagW / 2 + 4;
      entry.tag.style.transform = `translate(${clamp(px, half, Math.max(half, width - half))}px, ${py}px) translate(-50%, -100%)`;
      entry.tag.style.zIndex = String(depth);
    }
    if (!entry.bubble.hidden) {
      if (!entry.bubbleW) entry.bubbleW = entry.bubble.offsetWidth;
      const half = entry.bubbleW / 2 + 6;
      entry.bubble.style.transform = `translate(${clamp(px, half, Math.max(half, width - half))}px, ${py - 30}px) translate(-50%, -100%)`;
      entry.bubble.style.zIndex = String(depth + 1);
    }
  }

  function updateTags(width, height) {
    for (const key of ORDER) {
      const station = stations[key];
      const actor = actors[key];
      const entry = tags[key];
      const state = states[key];
      entry.tag.dataset.state = state;
      entry.tag.classList.toggle("is-selected", selectedKey === key);
      entry.state.textContent = hooks.stateLabel[state] || state;
      if (entry.lastState !== state) { entry.lastState = state; entry.tagW = 0; }
      const controlled = actor === hero;
      const said = speech[key];
      const show = state === "berjalan" || state === "menunggu-anda" || selectedKey === key || Boolean(said);
      const text = said ? said.text : notes[key];
      entry.tag.hidden = compact && cam.mode === "top" && !show && !controlled && nearKey !== key;
      entry.tag.classList.toggle("is-controlled", controlled);
      if (entry.you.hidden === controlled) { entry.you.hidden = !controlled; entry.tagW = 0; }
      entry.bubble.hidden = !(show && text);
      if (!entry.bubble.hidden && entry.bubble.textContent !== text) { entry.bubble.textContent = text; entry.bubbleW = 0; }
      entry.bubble.dataset.state = state;
      entry.bubble.dataset.kind = said ? said.kind : "";
      const hx = actor ? actor.pos.x : station.x;
      const hz = actor ? actor.pos.z : station.z;
      const hy = actor ? 2.35 : station.tagY;
      placeTag(entry, hx, hy, hz, width, height);
    }
  }

  function updateStations(dt, t) {
    for (const key of ORDER) {
      const station = stations[key];
      const state = states[key];
      station.animate(dt, t, state, states);
      const color = STATE_COLOR[state] ?? STATE_COLOR.menunggu;
      station.ring.material.color.setHex(color);
      const active = state === "berjalan" || state === "menunggu-anda";
      station.ring.material.opacity = active ? 0.55 + Math.sin(t * 4) * 0.25 : state === "selesai" ? 0.5 : 0.28;
      const selected = selectedKey === key;
      station.ring.scale.setScalar(selected ? 1.12 + Math.sin(t * 4) * 0.03 : 1);
      const asking = state === "menunggu-anda";
      station.marker.visible = asking;
      if (asking) {
        station.marker.position.y = station.tagY + 0.55 + Math.sin(t * 3.2) * 0.12;
        station.marker.rotation.y = t * 2;
      }
      const actor = actors[key];
      if (actor === hero) {
        if (actor.override > 0) { actor.override -= dt; if (actor.speed < 0.2) actor.mode = actor.overrideMode; } else actor.mode = "idle";
      } else if (actor) {
        if (key !== "orchestrator") {
          if (actor.override > 0) { actor.override -= dt; actor.mode = actor.overrideMode; } else if (!actor.path.length) actor.mode = idleMode(key);
        } else if (actor.override > 0) { actor.override -= dt; if (!actor.path.length) actor.mode = actor.overrideMode; }
      }
    }
    pkg.rotation.y += dt * 0.8;
    if (packageAt) pkg.position.y = stations[packageAt].package[1] + 0.2 + Math.sin(t * 2.4) * 0.05;
  }

  function nearestStation() {
    let best = null, bestDist = 2.6;
    for (const key of ORDER) {
      const d = Math.hypot(hero.pos.x - stations[key].visitWorld.x, hero.pos.z - stations[key].visitWorld.z);
      if (d < bestDist) { bestDist = d; best = key; }
    }
    return best;
  }

  function updateCamera(dt) {
    const instant = reduceMotion();
    const follow = cam.mode === "follow";
    const goal = follow ? tmp.set(clamp(hero.pos.x, ROOM.x0 + 5, ROOM.x1 - 5), 0, clamp(hero.pos.z, ROOM.z0 + 4, ROOM.z1 - 6)) : tmp.set(0, 0, 0.6);
    cam.target.x = instant ? goal.x : damp(cam.target.x, goal.x, 4.5, dt);
    cam.target.z = instant ? goal.z : damp(cam.target.z, goal.z, 4.5, dt);
    cam.dist = instant ? cam.goalDist : damp(cam.dist, cam.goalDist, 5, dt);
    cam.pitch = instant ? cam.goalPitch : damp(cam.pitch, cam.goalPitch, 5, dt);
    const horizontal = Math.cos(cam.pitch) * cam.dist;
    camera.position.set(cam.target.x + Math.sin(cam.yaw) * horizontal, Math.sin(cam.pitch) * cam.dist, cam.target.z + Math.cos(cam.yaw) * horizontal);
    camera.lookAt(cam.target.x, 0.9, cam.target.z);
  }

  let width = 0, height = 0;
  function resize() {
    const w = container.clientWidth, h = container.clientHeight;
    if (!w || !h || (w === width && h === height)) return;
    width = w;
    height = h;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.fov = w / h < 1.2 ? 52 : 40;
    camera.updateProjectionMatrix();
    // Panggung sempit (ponsel): kamera mengikuti sejak awal dan label dibuat ringkas, karena seluruh kantor terlalu kecil untuk dibaca.
    const narrow = w < 560;
    if (narrow !== compact) {
      compact = narrow;
      container.classList.toggle("is-compact", compact);
      if (compact && !sized) autoFollow = false;
      setCamMode(compact && !sized ? "follow" : cam.mode);
    }
    sized = true;
    for (const entry of Object.values(tags)) { entry.bubbleW = 0; entry.tagW = 0; }
  }

  let raf = 0, running = false, visible = true, paused = false, last = 0;
  function frame(now) {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    const t = now / 1000;
    resize();
    if (!width) return;
    updatePlayer(dt);
    for (const actor of Object.values(actors)) if (actor !== hero) actor.step(dt, t, grid);
    updateStations(dt, t);
    animateRooms(t);
    for (let i = effects.length - 1; i >= 0; i -= 1) {
      const fx = effects[i];
      fx.life += dt;
      const k = fx.life / fx.max;
      fx.mesh.scale.setScalar(1 + k * fx.scale);
      fx.mesh.material.opacity = Math.max(0, 0.9 * (1 - k));
      if (k >= 1) { world.remove(fx.mesh); fx.mesh.material.dispose(); effects.splice(i, 1); }
    }
    nearKey = nearestStation();
    const label = nearKey ? hooks.actionLabel(nearKey) : null;
    prompt.hidden = !label;
    container.classList.toggle("has-prompt", Boolean(label));
    if (label && prompt.dataset.key !== nearKey + label) { prompt.dataset.key = nearKey + label; prompt.textContent = `E · ${label}`; }
    if (dialogKey) {
      const spot = stations[dialogKey].visitWorld;
      if (Math.hypot(hero.pos.x - spot.x, hero.pos.z - spot.z) > 4.6) closeDialog(); else refreshDialog();
    }
    updateCamera(dt);
    updateTags(width, height);
    renderer.render(world, camera);
  }
  function start() {
    if (running || !visible || document.hidden) return;
    running = true;
    last = performance.now();
    raf = requestAnimationFrame(frame);
  }
  function stop() {
    running = false;
    cancelAnimationFrame(raf);
  }
  const resizeObserver = new ResizeObserver(() => resize());
  resizeObserver.observe(container);
  const intersection = new IntersectionObserver((entries) => {
    visible = entries.some((entry) => entry.isIntersecting);
    if (visible && paused === false) start(); else stop();
  });
  intersection.observe(container);
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); else if (!paused) start(); });

  const api = {
    setStates,
    select(key) { selectedKey = key; },
    warp(x, z) { hero.place(x, z); cam.target.set(x, 0, z); },
    control,
    pause() { paused = true; stop(); },
    resume() { if (paused) { paused = false; start(); } else if (!running) start(); },
    debug: () => ({ hero: hero.key, player: { x: hero.pos.x, z: hero.pos.z }, packageAt, packageTarget, states: { ...states }, actors: Object.fromEntries(Object.entries(actors).map(([k, a]) => [k, { x: a.pos.x, z: a.pos.z, mode: a.mode, path: a.path.length }])), nearKey, camera: cam.mode }),
  };
  container.officeScene = api;
  start();
  return api;
}
