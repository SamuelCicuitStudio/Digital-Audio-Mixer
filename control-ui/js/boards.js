// SPDX-License-Identifier: MIT
"use strict";
// Only a Betty controller can report an authoritative roster. Do not probe IPs.
const fleet = { boards: [], view: "", busy: false, note: "", source: "preview" };
const boardStream = "pcm16-stereo-48000-v1";
function previewUnits() {
  return state.units.map((unit, i) => ({
    id: "preview-" + i,
    name: unitName(i),
    model: "BTY-12",
    firmware: "Preview 0.3",
    preview: true,
    flex: unit.channels.length,
    eqBands: 8,
    phantom: true,
    usb: activeUSB(i),
    network: state.network,
    rates: [48, 96, 192],
    playback: null,
  }));
}
function validateRoster(data) {
  if (data?.version !== 1 || !Array.isArray(data.boards) || data.boards.length > 64)
    throw Error("Invalid roster");
  const ids = new Set();
  return data.boards.map((b) => {
    if (
      !b ||
      !/^[a-zA-Z0-9_-]{1,64}$/.test(b.id) ||
      typeof b.id !== "string" ||
      ids.has(b.id) ||
      !["name", "model", "firmware"].every(
        (k) => typeof b[k] === "string" && b[k].trim() && b[k].length <= 80,
      )
    )
      throw Error("Invalid board");
    ids.add(b.id);
    const amount = (k) => (Number.isInteger(b[k]) && b[k] >= 0 && b[k] <= 256 ? b[k] : null);
    const flag = (k) => (typeof b[k] === "boolean" ? b[k] : null);
    return {
      id: b.id,
      name: b.name,
      model: b.model,
      firmware: b.firmware,
      simulated: b.simulated === true,
      flex: amount("flex"),
      eqBands: amount("eqBands"),
      phantom: flag("phantom"),
      usb: flag("usb"),
      network: flag("network"),
      rates: Array.isArray(b.rates)
        ? b.rates.filter((n) => Number.isInteger(n) && n > 0 && n < 1000).slice(0, 8)
        : [],
      playback:
        b.playback === boardStream &&
        b.network === true &&
        Array.isArray(b.rates) &&
        b.rates.includes(48)
          ? boardStream
          : null,
    };
  });
}
function streamBoards() {
  return fleet.boards.filter((b) => b.playback === boardStream);
}
function boardsPage() {
  const preview = fleet.source === "preview";
  const list = preview ? previewUnits() : fleet.boards;
  const b = list.find((v) => v.id === fleet.view) || list[0];
  const tag = (v) => (v.preview ? "Preview" : v.simulated ? "Simulator" : "Gateway");
  const flag = (v) => (v == null ? "Unknown" : v ? "Yes" : "No");
  const detail = b
    ? [
        ["FLEX sockets", b.flex ?? "Unknown"],
        ["EQ bands", b.eqBands ?? "Unknown"],
        ["Phantom 48 V", flag(b.phantom)],
        ["USB audio", flag(b.usb)],
        ["NETWORK", flag(b.network)],
        ["Player stream", b.playback ? "Stereo · 48 kHz" : "Unavailable"],
      ]
    : [];
  return `<div class="device-page boards-view">
   <div class="device-bar"><div><h1>Boards</h1><span class="edition">UI 0.3 · ${preview ? "Preview session" : list.length + " reported"}</span></div>
   <button data-op="scanBoards" class="primary" ${fleet.busy ? "disabled" : ""}>${icon("Boards")}${fleet.busy ? "Scanning…" : "Scan boards"}</button></div>
   <div class="fleet-grid">
   <div class="board-list" aria-label="Board profiles">${list.map((v) => `<button data-op="boardProfile" data-val="${esc(v.id)}" ${pressed(v === b)}>${icon("System", 20)}<span><b>${esc(v.name)}</b><small>${esc(v.model)} · ${tag(v)}</small></span>${icon("next", 16)}</button>`).join("") || "<p>No boards found</p>"}</div>
   ${
     b
       ? `<section class="board-detail">
    <div class="board-head"><div><h2>${esc(b.name)}</h2><p>${esc(b.model)} · ${esc(b.firmware)} · ${esc(b.id)}</p></div>
      <span class="badge">${tag(b)}</span></div>
    <dl>${detail.map(([name, value]) => `<div><dt>${name}</dt><dd>${value}</dd></div>`).join("")}</dl>
    <div class="board-foot"><span>${b.rates.length ? b.rates.join(" / ") + " kHz" : "Rates unknown"}</span>
    ${b.preview ? '<button data-op="goto" data-val="System">Edit preview</button>' : `<button data-op="chooseBoard" data-val="${esc(b.id)}" ${b.playback ? "" : "disabled"}>${icon("Player", 16)} Use in Player</button>`}</div>
    </section>`
       : '<section class="board-detail empty-fleet">Open the console from a Betty gateway, then scan again.</section>'
   }
    </div>
   <p class="device-note" role="status">${esc(fleet.note || "Preview profiles only. Scan the serving gateway for available devices.")}</p>
 </div>`;
}
async function scanBoards() {
  if (fleet.busy) return;
  if (location.protocol === "file:") {
    fleet.note =
      "Offline file · Showing preview profiles. Open the console from a Betty gateway for discovery.";
    render();
    return;
  }
  fleet.busy = true;
  fleet.note = "Checking this gateway…";
  render();
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 3500);
  try {
    const response = await fetch("/api/betty/boards", {
      signal: controller.signal,
      cache: "no-store",
      redirect: "error",
    });
    if (!response.ok) throw Error();
    fleet.boards = validateRoster(await response.json());
    fleet.source = "gateway";
    fleet.note =
      "Gateway profiles · Only compatible receivers can accept Player audio. Mixer controls remain a preview.";
  } catch {
    fleet.boards = [];
    fleet.source = "preview";
    fleet.note = "No valid gateway response. Showing the preview session only.";
  } finally {
    clearTimeout(timer);
    fleet.busy = false;
    if (deck.target && !streamBoards().some((b) => b.id === deck.target)) {
      stopPlayback(false, "Receiver unavailable. Select another output.");
      deck.target = "";
    }
    if (ui.page === "Boards" || ui.page === "Player") render();
  }
}
