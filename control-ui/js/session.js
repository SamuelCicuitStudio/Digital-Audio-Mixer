// SPDX-License-Identifier: MIT
"use strict";
const $ = (id) => document.getElementById(id),
  clone = (x) => JSON.parse(JSON.stringify(x));
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)),
  num = (i) => String(i + 1).padStart(2, "0");
const esc = (x) =>
  String(x)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
const db = (x) => (x <= -80 ? "−∞" : (x > 0 ? "+" : "") + x.toFixed(1).replace("-", "−"));
const hz = (x) => (x >= 1000 ? parseFloat((x / 1000).toFixed(2)) + "k" : Math.round(x) + "");
const colors = [
  "#47dfc4",
  "#82b3ff",
  "#bb9afa",
  "#f8b665",
  "#fc8679",
  "#ff97cd",
  "#6bdf97",
  "#66d1f6",
  "#e5cb70",
  "#a6a3ff",
  "#f1a37a",
  "#91c6ae",
];
const names = [
  "Lead vox",
  "Guitar",
  "Keys",
  "Bass",
  "Kick",
  "Snare",
  "Vox 2",
  "Overhead",
  "Acoustic",
  "Tracks",
  "Talkback",
  "Spare",
];
const bands = (i = 0) =>
  [
    [95, -3, 1],
    [320, -4.5, 1.65],
    [2800, 4, 1.15],
    [8900, 2, 1.4],
  ].map(([freq, gain, q], id) => ({
    freq: Math.round(freq * (1 + i * 0.05)),
    gain: i ? Math.round(Math.sin(i * 2 + id) * 5) : gain,
    q,
    on: true,
  }));
function strip(i) {
  return {
    i,
    color: colors[i],
    name: names[i],
    auxName: i >= 8 ? "Aux " + (i - 7) : "Send " + num(i),
    role: i < 8 ? "input" : "output",
    source: [1, 2, 3].includes(i) ? "Line TRS" : "Mic XLR",
    phantom: false,
    preamp: 24,
    trim: 0,
    polarity: false,
    dc: true,
    bypass: false,
    eq: true,
    hp: true,
    lp: false,
    low: i === 0 ? 75 : 40,
    high: 16000,
    bands: bands(i),
    fader: [-2.5, -6, -4, -7, -3, -5][i] ?? -10,
    pan: [0, -26, 30, 0, -8, 12][i] ?? 0,
    mute: false,
    solo: false,
    group: 0,
    toMain: true,
    raw: false,
    comp: true,
    threshold: -18,
    ratio: 3,
    knee: 5,
    detect: "RMS",
    attack: 12,
    release: 140,
    hold: 10,
    gate: false,
    open: -42,
    close: -52,
    gateHold: 80,
    expand: false,
    expThreshold: -48,
    expRatio: 2,
    limit: true,
    ceiling: -1,
    ess: false,
    essFreq: 6500,
    essAmount: 4,
    auto: "Off",
    target: -20,
    floor: -55,
    speed: 35,
    cap: 6,
    sends: Array.from({ length: 12 }, (_, k) => ({
      level: k === 8 && i < 3 ? -10 - i * 2 : -80,
      pre: true,
      raw: false,
    })),
    level: 0,
    outMute: false,
  };
}
function unit(index = 0) {
  return {
    channels: Array.from({ length: 12 }, (_, i) => {
      const c = strip(i);
      if (index > 0) {
        c.name = "Input " + num(index * 12 + i);
        c.auxName = i >= 8 ? "Aux " + (index * 4 + i - 7) : "Send " + num(index * 12 + i);
        c.sends.forEach((s) => (s.level = -80));
        c.fader = -10;
        c.pan = 0;
      }
      return c;
    }),
  };
}
function demo() {
  return {
    units: [unit()],
    count: 1,
    rate: 96,
    network: true,
    usb: true,
    pc: 0,
    mute: false,
    scene: "Soundcheck",
    main: masterStrip(),
    mainUnit: 0,
    returns: [],
    groups: [
      { name: "DCA 1", level: 0, mute: false },
      { name: "DCA 2", level: 0, mute: false },
    ],
  };
}
let state;
const ui = {
  scroll: 0,
  master: false,
  sendPage: 0,
  monitor: 8,
  dawSignal: "",
  routeMode: "Sends",
  page: "Mixer",
  unit: 0,
  input: 0,
  bus: -1,
  tab: "EQ",
  point: 2,
  dyn: "Compressor",
  follow: null,
  patch: 0,
  inspect: false,
  paused: false,
  clipboard: null,
};
const box = () => state.units[ui.unit];
const selected = () => (editingMaster() ? state.main : mixChannel(ui.input));
const sockets = (u) => (u ? u.channels : state.units.flatMap((o) => o.channels));
const ins = (u) => sockets(u).filter((c) => c.role === "input"),
  outs = (u) => sockets(u).filter((c) => c.role === "output");
const dest = () => (ui.bus < 0 ? state.main : mixChannel(ui.bus));
const busName = (id) =>
  id < 0
    ? "Main L/R"
    : (state.count > 1 ? slotLabel(mixChannel(id)) + " · " : "") + mixChannel(id).auxName;
const unitName = (i) => "Betty " + num(i);
const groupOf = (c) => state.groups[c.group - 1];
const activeUSB = (i = state.pc) =>
  state.usb && i === state.pc && (state.count === 1 || state.network);
function sync() {
  ui.unit = clamp(ui.unit, 0, state.count - 1);
  if (!editingMaster() && selected()?.role !== "input") {
    ui.input = ins()[0]?.id ?? 0;
    ui.point = 0;
  }
  if (ui.bus >= 0 && dest()?.role !== "output") ui.bus = -1;
  ui.point = clamp(ui.point, 0, Math.max(0, (selected()?.bands.length || 1) - 1));
}
function focusInput(id, open = false) {
  ui.master = false;
  ui.sendPage = 0;
  if (id !== ui.input) ui.point = 0;
  ui.input = id;
  ui.inspect = open;
}
const histories = [],
  future = [];
const signature = () => JSON.stringify(state);
function remember() {
  const snap = signature();
  if (histories.at(-1) !== snap) histories.push(snap);
  if (histories.length > 50) histories.shift();
  future.length = 0;
}
function change(fn) {
  remember();
  fn();
  sync();
  render();
}
function undo(reverse = false) {
  const from = reverse ? future : histories,
    to = reverse ? histories : future;
  if (!from.length) return;
  to.push(signature());
  const next = JSON.parse(from.pop());
  // History never energizes phantom or changes socket roles.
  next.units.forEach((u, j) =>
    u.channels.forEach((c, i) => {
      c.phantom =
        c.phantom &&
        state.units[j]?.channels[i].phantom &&
        c.source === "Mic XLR" &&
        c.role === "input";
    }),
  );
  state = next;
  sync();
  render();
}
function commitBoundary(fn) {
  fn();
  histories.length = 0;
  future.length = 0;
  sync();
  render();
}
const opts = (rows, value) =>
  rows
    .map(
      ([v, text]) =>
        `<option value="${esc(v)}" ${String(value) === String(v) ? "selected" : ""}>${esc(text)}</option>`,
    )
    .join("");
const pressed = (v) => `aria-pressed="${!!v}"`;
const tool = (op, label, svg, extra = "", size = 18) =>
  `<button class="icon" data-op="${op}" ${extra} title="${esc(label)}" aria-label="${esc(label)}">${icon(svg, size)}</button>`;
const choices = (key, rows, value) =>
  `<div class="seg">${rows.map(([val, label]) => `<button data-op="${key}" data-val="${esc(val)}" ${pressed(String(val) === String(value))}>${esc(label)}</button>`).join("")}</div>`;
const buses = () => [
  [-1, "Main L/R"],
  ...outs().map((c) => [c.id, busName(c.id) + (state.count === 1 ? " · " + num(c.i) : "")]),
];
const switcher = (prop, label, on, extra = "") =>
  `<button class="toggle" data-op="toggle" data-prop="${prop}" ${pressed(on)} ${extra}>${label}</button>`;
// A binary IndexedDB value is also a complete transferable v1 record.
// Never read or rewrite another storage format. Save only changed entries.
let library = {};
const persisted = new Map();
let sceneDB;
function libraryTransaction(mode, work) {
  return new Promise((resolve, reject) => {
    const tx = sceneDB.transaction("scenes", mode);
    tx.oncomplete = resolve;
    tx.onabort = () => reject(tx.error);
    work(tx.objectStore("scenes"));
  });
}
const libraryReady = (async () => {
  try {
    sceneDB = await new Promise((resolve, reject) => {
      const open = indexedDB.open("betty.library", 1);
      open.onupgradeneeded = () => open.result.createObjectStore("scenes");
      open.onsuccess = () => resolve(open.result);
      open.onerror = () => reject(open.error);
    });
    const entries = [];
    await libraryTransaction("readonly", store => {
      const cursor = store.openCursor();
      cursor.onsuccess = () => {
        const item = cursor.result;
        if (item) { entries.push([item.key, item.value]); item.continue(); }
      };
    });
    for (const [id, record] of entries) {
      if (typeof id !== "string" || !/^[a-z0-9]+$/.test(id)) continue;
      const scene = (await BettyCompact.decode(record)).scene;
      persisted.set(id, scene);
    }
    library = { ...Object.fromEntries(persisted), ...library };
  } catch {
    sceneDB?.close();
    sceneDB = null;
  }
})();
let writingLibrary = libraryReady;
function saveLibrary() {
  writingLibrary = writingLibrary.then(async () => {
    if (!sceneDB) return false;
    try {
      const snapshot = Object.entries(library);
      const removed = [...persisted.keys()].filter(id => !Object.hasOwn(library, id));
      const added = [];
      for (const [id, scene] of snapshot)
        if (!persisted.has(id)) added.push([id, await BettyCompact.encode({
          version: 1, group: scene.roster, scene,
        })]);
      if (added.length || removed.length) await libraryTransaction("readwrite", store => {
        for (const [id, bytes] of added) store.add(bytes, id);
        for (const id of removed) store.delete(id);
      });
      persisted.clear();
      for (const [id, scene] of snapshot) persisted.set(id, scene);
      return true;
    } catch { return false; }
  });
  return writingLibrary;
}
