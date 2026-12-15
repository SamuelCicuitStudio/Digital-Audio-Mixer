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
  const list = ins();
  const targets = list.map((c) => [c.id, slotLabel(c) + " · " + c.name]);
  if (ui.page === "Routing" && ui.routeMode === "Sends")
    for (const { r, i } of currentReturns())
      targets.push([returnId(i), returnTitle(r) + " · " + returnLabel(r)]);
  if (targets.length < 2) return "";
  return `<div class="stripNav">${tool("scrollLeft", "Earlier inputs", "prev", "", 16)}
  <div class="stripJump" title="Jump to input"><output id="spanLabel" aria-label="Visible inputs"></output>${icon("down", 13)}
  <select id="jumpInput" aria-label="Jump to input"><option value="" disabled selected>Jump to input</option>${opts(targets, "")}</select></div>
  ${tool("scrollRight", "Later inputs", "next", "", 16)}</div>`;
}
function jumpInput(id) {
  const lane = document.querySelector('.strips [data-lane="' + id + '"]');
  if (!lane) return;
  document.querySelector(".strips .located")?.classList.remove("located");
  lane.classList.add("located");
  lane.scrollIntoView({ inline: "start", block: "nearest" });
  setTimeout(() => lane.classList.remove("located"), 1500);
}
// Fit a whole number of faders between the left margin and the pinned master.
// The CSS flex basis is the minimum touch width for the current breakpoint.
function fitStrips(row) {
  if (!row.firstElementChild?.matches("[data-lane]") || !row.clientWidth) return;
  const gap = parseFloat(getComputedStyle(row).columnGap);
  const basis = parseFloat(getComputedStyle(row.firstElementChild).flexBasis);
  const columns = clamp(Math.floor((row.clientWidth + gap) / (basis + gap)), 1, 8);
  const overflow = row.childElementCount > columns;
  row.classList.toggle("scrollable", overflow);
  const nav = document.querySelector(".stripNav");
  if (nav) nav.hidden = !overflow && row.childElementCount <= 6;
  row.style.setProperty("--lane-width", (row.clientWidth + gap) / columns - gap + "px");
}
function scrollInputs(dir) {
  const row = document.querySelector(".strips");
  if (row)
    row.scrollBy({
      left: dir * (row.clientWidth + parseFloat(getComputedStyle(row).columnGap)),
      behavior: "smooth",
    });
}
// Keep native touch inertia. For a mouse, grab the strip headings or the
// meter background without taking vertical drags away from the faders.
function grabStrips(row) {
  let grip;
  row.addEventListener("pointerdown", (e) => {
    if (
      e.pointerType === "touch" ||
      e.button !== 0 ||
      row.scrollWidth <= row.clientWidth ||
      e.target.closest("[data-fader],input,select,button:not(.cap):not(.minigraph)")
    )
      return;
    grip = { id: e.pointerId, x: e.clientX, y: e.clientY, scroll: row.scrollLeft };
  });
  row.addEventListener("pointermove", (e) => {
    if (grip?.id !== e.pointerId) return;
    if (!(e.buttons & 1)) {
      release(e);
      return;
    }
    const dx = e.clientX - grip.x;
    if (!grip.dragging) {
      if (Math.abs(dx) < 5 || Math.abs(dx) < Math.abs(e.clientY - grip.y)) return;
      grip.dragging = true;
      row.setPointerCapture(e.pointerId);
      row.classList.add("grabbing");
    }
    row.scrollLeft = grip.scroll - dx;
  });
  function release(e) {
    if (grip?.id !== e.pointerId) return;
    if (grip.dragging) {
      row.classList.remove("grabbing");
      const cancel = (ev) => {
        ev.preventDefault();
        ev.stopImmediatePropagation();
      };
      row.addEventListener("click", cancel, { capture: true, once: true });
      setTimeout(() => row.removeEventListener("click", cancel, true), 0);
    }
    grip = null;
  }
  for (const event of ["pointerup", "pointercancel", "lostpointercapture"])
    row.addEventListener(event, release);
  row.addEventListener("pointerleave", (e) => {
    if (!grip?.dragging) release(e);
  });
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
    document.querySelector('[data-op="scrollLeft"]').disabled = row.scrollLeft <= 1;
    document.querySelector('[data-op="scrollRight"]').disabled =
      row.scrollWidth - row.clientWidth - row.scrollLeft <= 1;
  }
  fitStrips(row);
  grabStrips(row);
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
