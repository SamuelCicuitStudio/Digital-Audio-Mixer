// SPDX-License-Identifier: MIT
"use strict";
// A DAW output is a playback source. Each route is one independently
// adjustable contribution to an existing mix. FLEX assignments never change.
const returnKey = (r) => r.from + ":" + r.unit + ":" + r.slot;
const returnTitle = (r) => r.from + " " + num(r.slot);
const returnLabel = (r) => r.name || "DAW " + num(r.slot);
const returnId = (i) => -2 - i; // -1 is the master. FLEX IDs are nonnegative.
const returnAt = (id) => state.returns[-2 - id];
const currentReturns = () =>
  state.returns.map((r, i) => ({ r, i })).filter(({ r }) => r.to === ui.bus);
const faderLevel = (id) => (id < -1 ? returnAt(id).level : fvalue(mixChannel(id)));

function returnBadge(to) {
  const routes = state.returns.filter((r) => r.to === to);
  if (!routes.length) return "";
  const on = routes.some((r) => r.level > -80);
  return `<small class="dawBadge" data-on="${on}" title="DAW sends · ${routes.length} assigned">DAW</small>`;
}
function refreshBadge() {
  const badge = document.querySelector(".busList [aria-pressed=true] .dawBadge");
  if (badge) badge.outerHTML = returnBadge(ui.bus);
}
function returnProblem(s, r, index) {
  const local = r.from === "USB";
  const box = r.to === -1 ? s.mainUnit : Math.floor(r.to / 12);
  const port = (n) => s.units[Math.floor(n / 12)]?.channels[n % 12];
  if (
    !Number.isInteger(r.to) ||
    (r.to !== -1 && port(r.to)?.role !== "output") ||
    !Number.isInteger(r.slot) ||
    r.slot < 0 ||
    r.slot >= 12 * (local ? 1 : s.count) ||
    r.unit !== 0 ||
    !Number.isFinite(r.level) ||
    r.level < -80 ||
    r.level > 10
  )
    return "Check the playback slot, output and level.";
  if (
    !["USB", "NETWORK"].includes(r.from) ||
    (local ? !s.usb || (s.count > 1 && !s.network) : !s.network)
  )
    return "Enable this connection on the PC unit first.";
  if (box !== s.pc) {
    if (local) return "USB playback is local to " + unitName(s.pc) + ". Choose a local output.";
    if (port(r.slot)?.role !== "output")
      return "Remote NETWORK playback needs an output slot. Use an output position in the chain.";
  }
  const other = s.returns.filter((a, k) => k !== index && a.to === r.to);
  if (other.some((a) => a.from !== r.from))
    return (
      "This mix already uses " +
      other[0].from +
      ". Use the same connection for all DAW sends to this mix."
    );
  if (other.some((a) => returnKey(a) === returnKey(r)))
    return "Already assigned. Adjust this return’s fader in the mix.";
  return "";
}

// Source activity is a transient observation. It never creates a send and
// isn't saved in a scene. The offline preview can simulate one slot at a time.
function returnSources() {
  const sources = [];
  if (activeUSB())
    for (let i = 0; i < 12; i++)
      sources.push(["USB:0:" + i, "USB " + num(i) + " · " + unitName(state.pc)]);
  if (state.network)
    for (let i = 0; i < state.count * 12; i++)
      sources.push(["NETWORK:0:" + i, "NETWORK " + num(i)]);
  return sources;
}
const signalOn = (r) => ui.dawSignal === returnKey(r);
function inputPreview() {
  const sources = returnSources();
  if (!sources.some(([key]) => key === ui.dawSignal)) ui.dawSignal = "";
  const sends = state.returns.filter(signalOn);
  const count = sends.filter((r) => r.level > -80).length;
  const status = !ui.dawSignal
    ? "No signal"
    : !sends.length
      ? "Signal · Unassigned"
      : !count
        ? "Signal · Sends off"
        : "Signal · " + count + (count === 1 ? " send on" : " sends on");
  return `<div class="signalPreview">
    <label>Demo signal <select aria-label="Simulate DAW output" id="dawSignal">${opts([["", "None"], ...sources], ui.dawSignal)}</select></label>
    <output data-present="${!!ui.dawSignal}" aria-live="polite">${status}</output>
  </div>`;
}
function returnDialog(index = -1, target = null, copyFrom = -1) {
  const current = state.returns[index],
    source = current || state.returns[copyFrom];
  const sources = returnSources();
  if (!sources.length) return notify("Enable USB or NETWORK in System to add DAW playback.");
  const preferred =
    target ?? current?.to ?? (dest()?.role === "output" ? ui.bus : (outs()[0]?.id ?? -1));
  const key = source ? returnKey(source) : "";
  const available = (to) =>
    sources.find(([token]) => {
      const [from, , slot] = token.split(":");
      return !returnProblem(state, { from, unit: 0, slot: +slot, to, level: -80 }, index);
    })?.[0];
  const firstUnused =
    copyFrom >= 0
      ? [...outs().map((c) => c.id), -1].find((to) => !returnProblem(state, { ...source, to }, -1))
      : undefined;
  if (copyFrom >= 0 && firstUnused === undefined)
    return notify("No other compatible mixes for this return.");
  const to = firstUnused ?? preferred;
  modal(
    current ? "Edit DAW send" : "Add DAW return",
    `<div class="returnFields">
      <label class="field">DAW output<select id="returnFrom" ${source ? "disabled" : ""}>${opts(sources, key || ui.dawSignal || available(to))}</select></label>
      <label class="field">Name on all sends<input id="returnName" type="text" maxlength="18" placeholder="Click, keys, backing…" value="${esc(source?.name || "")}"></label>
      <label class="field">Add to mix<select id="returnTo" ${target !== null || current ? "disabled" : ""}>${opts(buses(), to)}</select></label>
      <label class="field">Send dB · −80 is off<input type="number" id="value" min="-80" max="10" required step=".1" value="${current?.level ?? -80}"></label>
    </div><p class="returnNote">This adds audio to the mix. Existing inputs and socket assignments stay in place.</p>`,
    current ? "Save send" : "Add send",
    () => {
      const [from, unit, slot] = $("returnFrom").value.split(":");
      const route = {
        from,
        unit: +unit,
        slot: +slot,
        to: +$("returnTo").value,
        level: +$("value").value,
        name: $("returnName").value.trim(),
      };
      const issue = returnProblem(state, route, index);
      if (issue) return issue;
      if (current && route.level <= -80)
        route.previous = current.level > -80 ? current.level : current.previous;
      change(() => {
        for (const r of state.returns) if (returnKey(r) === returnKey(route)) r.name = route.name;
        const at = current ? index : state.returns.length;
        state.returns[at] = route;
        if (ui.routeMode === "Sends") ui.follow = returnId(at);
      });
    },
  );
  function loadLabel() {
    const found = state.returns.find((r) => returnKey(r) === $("returnFrom").value);
    $("returnName").value = found?.name || "";
  }
  $("returnFrom").onchange = loadLabel;
  loadLabel();
}
function toggleReturn(index) {
  const send = state.returns[index];
  change(() => {
    if (send.level <= -80) send.level = send.previous ?? -20;
    else {
      send.previous = send.level;
      send.level = -80;
    }
  });
}
function returnLane({ r, i }) {
  const id = returnId(i),
    name = returnLabel(r),
    on = r.level > -80;
  return `<article class="strip monitorLane dawLane" data-lane="${id}" style="--accent:#b89aff">
  <button class="cap" data-op="editReturn" data-val="${i}" aria-label="Edit ${esc(name)} send"><span>${returnTitle(r)}</span><b>${esc(name)}</b></button>
  <div class="monitorInfo" data-present="${signalOn(r)}">${icon("Player", 14)} ${signalOn(r) ? "Demo" : "Idle"}</div>
  ${sliderZone(id, name, r.level, false)}
  <button class="sendEnable" data-op="returnToggle" data-val="${i}" ${pressed(on)}>${on ? "SEND ON" : "OFF"}</button></article>`;
}
function returnWorkspace() {
  const groups = new Map();
  state.returns.forEach((r, i) => {
    if (!groups.has(returnKey(r))) groups.set(returnKey(r), []);
    groups.get(returnKey(r)).push({ r, i });
  });
  return `<section class="panel returns">
    <div class="row"><h2>DAW returns</h2><div class="spacer"></div>
      <button class="primary" data-op="addReturn">${icon("plus", 16)} Add return</button></div>
    ${inputPreview()}
    <div class="dawGrid">${
      [...groups.values()].map(returnCard).join("") ||
      `
      <div class="emptyReturns">${icon("Player", 26)}<b>No DAW sends</b><span>Choose an output from your recording computer, then add it to a monitor mix.</span></div>`
    }</div>
    <p class="hint">USB stays on ${unitName(state.pc)}. Remote NETWORK sends use output slots. Use one playback connection per mix. This preview does not detect a live DAW.</p>
  </section>`;
}
function returnCard(group) {
  const { r, i } = group[0];
  return `<article class="dawCard">
    <div class="row"><span class="dawTag" data-present="${signalOn(r)}">${returnTitle(r)}</span><strong>${esc(returnLabel(r))}</strong>
      <button data-op="copyReturn" data-val="${i}">${icon("plus", 14)} Send</button></div>
    ${group
      .map(
        ({ r, i }) => `<div class="dawSend">
      <button class="dawTarget" data-op="showReturn" data-val="${i}" title="Open mix">${icon("send", 15)}<span>${esc(busName(r.to))}</span></button>
      <button class="dawGain" data-op="editReturn" data-val="${i}">${db(r.level)} dB</button>
      <button class="sendEnable" data-op="returnToggle" data-val="${i}" ${pressed(r.level > -80)}>${r.level > -80 ? "ON" : "OFF"}</button>
      ${tool("removeReturn", "Remove send", "trash", `data-val="${i}"`)}
    </div>`,
      )
      .join("")}</article>`;
}
