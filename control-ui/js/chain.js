// SPDX-License-Identifier: MIT
"use strict";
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
// One strip per physical FLEX position. The PC grant and PA feed are independent.
const mixChannel = (id) =>
  Number.isInteger(id) && id >= 0 ? state.units[Math.floor(id / 12)]?.channels[id % 12] : undefined;
const slotLabel = (c) => (state.count > 1 ? "B" + (c.box + 1) + "·" : "") + num(c.i);
const outputBox = (to) => (to < 0 ? state.mainUnit : Math.floor(to / 12));
const crosses = (c, to) => c.box !== outputBox(to);
const unitOptions = () => state.units.map((u, i) => [i, unitName(i)]);
function clearAllSolos(s) {
  for (const u of s.units) for (const c of u.channels) c.solo = false;
}
function prepareLinks() {
  // The first prototype stored a separate Main on every unit. Keep the
  // first pair and local sends when opening that older preview format.
  const legacy = !state.main;
  if (legacy) {
    const first = state.units[0];
    state.main = { ...masterStrip(), ...first.main };
    state.groups = first.groups;
    state.mainUnit = 0;
    state.returns = [];
    for (const [j, u] of state.units.entries()) {
      for (const r of u.returns || [])
        if (r.from !== "LINK" && (r.to >= 0 || j === 0))
          state.returns.push({ ...r, to: r.to < 0 ? -1 : j * 12 + r.to });
    }
  }
  if (!state.units[state.mainUnit]) state.mainUnit = 0;
  state.units.forEach((u, unit) => {
    u.channels.forEach((c) => {
      const initial = c.id === undefined;
      c.box = unit;
      c.id = 12 * unit + c.i;
      if (initial || c.sends.length !== state.count * 12) {
        const prev = c.sends;
        c.sends = Array.from({ length: state.count * 12 }, (_, to) => {
          const target = Math.floor(to / 12);
          if (!initial && prev[to]) return prev[to];
          if (initial && target === unit) return prev[to % 12];
          const prior = legacy ? state.units[target].links?.[unit]?.[c.i]?.sends?.[to % 12] : null;
          return prior || { level: -80, pre: true, raw: target !== unit };
        });
      }
    });
  });
  if (legacy)
    for (const u of state.units) {
      delete u.main;
      delete u.links;
      delete u.groups;
      delete u.returns;
    }
}
function targetPicker() {
  if (state.count === 1 || ui.page !== "Patch") return "";
  return `<label class="unit-pick"><span>Patch</span><select id="targetUnit" aria-label="Patch unit">${opts(unitOptions(), ui.unit)}</select></label>`;
}
function stripNavigation() {
  if (ins().length <= 6) return "";
  return `<div class="stripNav">${tool("scrollLeft", "Earlier inputs", "prev", "", 16)}<output id="spanLabel" aria-label="Visible inputs"></output>${tool("scrollRight", "Later inputs", "next", "", 16)}</div>`;
}
function scrollInputs(dir) {
  const row = document.querySelector(".strips");
  if (row) row.scrollBy({ left: dir * Math.max(90, row.clientWidth * 0.87), behavior: "smooth" });
}
function restoreStrips() {
  const row = document.querySelector(".strips");
  if (!row) return;
  const lanes = Array.from(row.querySelectorAll("[data-lane]"));
  function moved() {
    ui.scroll = row.scrollLeft;
    if (!$("spanLabel")) return;
    const view = row.getBoundingClientRect();
    const visible = lanes.map((l) => l.getBoundingClientRect());
    const first = visible.findIndex((r) => r.right > view.left + 7),
      last = visible.findLastIndex((r) => r.left < view.right - 7);
    $("spanLabel").textContent = first + 1 + "–" + (last + 1) + " / " + lanes.length;
  }
  row.scrollLeft = ui.scroll || 0;
  row.addEventListener("scroll", moved, { passive: true });
  row.addEventListener(
    "wheel",
    (e) => {
      if (!e.deltaX && e.deltaY && row.scrollWidth > row.clientWidth && !e.ctrlKey) {
        e.preventDefault();
        row.scrollLeft += e.deltaY;
      }
    },
    { passive: false },
  );
  if (ui.follow != null) {
    row
      .querySelector('[data-lane="' + ui.follow + '"]')
      ?.scrollIntoView({ block: "nearest", inline: "nearest" });
    ui.follow = null;
  }
  moved();
}
// The prototype can show a mix that exceeds the per-device hardware schedule.
function routeCount(index = state.mainUnit) {
  const row = new Array(14).fill(0);
  const outputs = outs(state.units[index]);
  for (const c of ins()) {
    if (c.toMain && index === state.mainUnit) {
      row[0]++;
      row[1]++;
    }
    for (const o of outputs) if (c.sends[o.id].level > -80) row[o.i + 2]++;
  }
  for (const r of state.returns) {
    if (outputBox(r.to) !== index) continue;
    if (r.to < 0) {
      row[0]++;
      row[1]++;
    } else row[(r.to % 12) + 2]++;
  }
  return row.reduce((n, v) => n + Math.max(1, v), 0);
}
function budgetLabel() {
  const jobs = state.units.map((_, i) => routeCount(i)),
    used = Math.max(...jobs);
  return `<span class="budget" id="budget" title="${jobs.map((n, i) => unitName(i) + " · " + n + "/86").join(" | ")}" role="status" data-over="${used > 86}">${used > 86 ? "Over " : ""}${used}/86</span>`;
}
function updateBudget() {
  const el = $("budget");
  if (el) el.outerHTML = budgetLabel();
}
