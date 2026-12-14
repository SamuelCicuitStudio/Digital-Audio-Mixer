// SPDX-License-Identifier: MIT
"use strict";
// The destination owns the gain and pan of each raw LINK tap.
// A remote strip must never borrow the source mixer's EQ or local fader.
function linkTap(link, i) {
  return {
    link,
    i,
    fader: -80,
    toMain: false,
    pan: 0,
    raw: true,
    mute: false,
    solo: false,
    sends: Array.from({ length: 12 }, () => ({ level: -80, pre: true, raw: true })),
  };
}
function masterStrip() {
  const c = strip(0);
  const dsp = [
    "eq",
    "hp",
    "lp",
    "low",
    "high",
    "comp",
    "threshold",
    "ratio",
    "knee",
    "detect",
    "attack",
    "release",
    "hold",
    "gate",
    "open",
    "close",
    "gateHold",
    "expand",
    "expThreshold",
    "expRatio",
    "limit",
    "ceiling",
    "ess",
    "essFreq",
    "essAmount",
    "auto",
    "target",
    "floor",
    "speed",
    "cap",
  ];
  return {
    ...Object.fromEntries(dsp.map((k) => [k, c[k]])),
    name: "Main L/R",
    color: "#6ae2cd",
    i: -1,
    level: 0,
    outMute: false,
    hp: false,
    comp: false,
    limit: false,
    bands: c.bands.map((b) => ({ ...b, gain: 0 })),
  };
}
function editingMaster() {
  return ui.page === "Mixer" && ui.inspect && ui.master;
}
function openMaster(tab) {
  ui.master = true;
  ui.page = "Mixer";
  ui.inspect = true;
  ui.tab = tab;
  ui.point = 0;
  ui.bus = -1;
  render();
}
const remote = () => ui.source !== ui.unit;
const sourceUnit = () => state.units[ui.source];
function bankInputs(u = box(), from = ui.source) {
  if (state.units[from] === u) return ins(u);
  return ins(state.units[from]).map((src) => {
    const c = u.links[from][src.i];
    c.name = src.name;
    c.color = src.color;
    return c;
  });
}
function clearAllSolos(s) {
  for (const u of s.units)
    for (const bank of [u.channels, ...Object.values(u.links || {})])
      for (const c of bank) c.solo = false;
}
function prepareLinks() {
  ui.source = clamp(ui.source, 0, state.count - 1);
  ui.unit = clamp(ui.unit, 0, state.count - 1);
  for (const [i, u] of state.units.entries()) {
    u.links ??= {};
    for (const n of Object.keys(u.links)) if (!state.units[n] || +n === i) delete u.links[n];
    if (!u.main.bands) u.main = { ...masterStrip(), ...u.main };
  }
  if (remote())
    box().links[ui.source] ??= Array.from({ length: 12 }, (_, i) => linkTap(ui.source, i));
}
function mixInputs(u = box()) {
  return [...ins(u), ...Object.keys(u.links).flatMap((j) => bankInputs(u, +j))];
}
const mixChannel = (i) => (remote() ? box().links[ui.source][i] : box().channels[i]);
function pickUnit(i) {
  ui.source = ui.unit = i;
  ui.bus = -1;
  ui.inspect = false;
  ui.master = false;
  ui.monitor = outs()[0]?.i ?? -1;
  focusInput(ins()[0]?.i ?? 0);
  render();
}
function selectSource(i, bank = 0) {
  ui.source = i;
  ui.bank = bank;
  render();
  document.querySelector(".strips")?.scrollTo(0, 0);
}
const unitOptions = () => state.units.map((u, i) => [i, unitName(i)]);
function targetPicker() {
  if (state.count === 1) return "";
  const focus = ui.page === "Patch" ? "Box" : "Out";
  return `<label class="unit-pick"><span>${focus}</span><select id="targetUnit" aria-label="Destination mixer">${opts(
    unitOptions().map(([i]) => [i, "B" + num(i)]),
    ui.unit,
  )}</select></label>`;
}
function sourcePicker() {
  const banked = ui.page === "Routing" && ui.routeMode === "Sends";
  if (state.count === 1 && (!banked || ins().length <= 6)) return "";
  const items = state.units.flatMap((u, i) => {
    const n = ins(u).length,
      label = "B" + num(i) + (i === ui.unit ? "" : " · Raw");
    return banked && n > 6
      ? [
          [i, label + " 1–6"],
          [i + 6, label + " 7–" + n],
        ]
      : [[i, label + " · " + n + " in"]];
  });
  return `<label class="unit-pick source-pick"><span>From</span><select id="sourceUnit" aria-label="Source mixer">${opts(items, ui.source + (banked ? ui.bank * 6 : 0))}</select></label>`;
}
// Charge a single silence term only for an otherwise empty row.
// A panned feed here reserves one coefficient in each of the stereo rows.
function routeCount(u = box()) {
  const row = new Array(14).fill(0);
  for (const c of mixInputs(u)) {
    if (c.toMain) {
      row[0]++;
      row[1]++;
    }
    for (const out of outs(u)) if (c.sends[out.i].level > -80) row[out.i + 2]++;
  }
  for (const r of u.returns) {
    if (r.to < 0) {
      row[0]++;
      row[1]++;
    } else row[r.to + 2]++;
  }
  return row.reduce((n, v) => n + Math.max(1, v), 0);
}
function budgetLabel() {
  const used = routeCount();
  return `<span class="budget" id="budget" title="Estimated mix terms on ${unitName(ui.unit)}" role="status" data-over="${used > 86}">${used > 86 ? "Over " : ""}${used}/86</span>`;
}
function updateBudget() {
  if (!$("budget")) return;
  const used = routeCount();
  $("budget").textContent = (used > 86 ? "Over " : "") + used + "/86";
  $("budget").dataset.over = String(used > 86);
}
