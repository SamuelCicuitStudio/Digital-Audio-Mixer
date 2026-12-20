// SPDX-License-Identifier: MIT
"use strict";
// Only a Betty controller can report an authoritative roster. Do not probe IPs.
const fleet = { group: null, candidates: [], boards: [], view: "", busy: false, note: "", source: "preview" };
const boardStream = "pcm16-stereo-48000-v1";
function previewUnits() {
  return state.units.map((unit, i) => ({
    id: "preview-" + i,
    name: unitName(i),
    model: "BTY-12",
    firmware: "Preview 0.4",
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
      destinations: Array.isArray(b.destinations)
        ? b.destinations.filter(
            (v) =>
              typeof v === "string" &&
              /^(main|left|right|[a-zA-Z0-9_-]+\.(0[1-9]|1[012]))$/.test(v),
          )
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
  return fleet.boards.filter(
    (b) =>
      b.playback === boardStream &&
      b.destinations.length &&
      (!appBridge() || typeof appBridge().openStream === "function"),
  );
}
// A native app browses local service announcements. Only the selected,
// verified session may supply a roster or authorize commands.
function mixerCandidates(data) {
  if (data?.version!==1 || !Array.isArray(data.mixers) || data.mixers.length>64)
    throw Error("Invalid discovery response");
  const result=new Map();
  for (const m of data.mixers) {
    if (typeof m?.id!=="string" || !/^[a-zA-Z0-9_-]{1,64}$/.test(m.id) ||
        typeof m.name!=="string" || !m.name.trim() || m.name.length>80 ||
        !["Hotspot","Wi-Fi","NETWORK","USB-C"].includes(m.path)) throw Error("Invalid mixer");
    const entry=result.get(m.id) || {id:m.id,name:m.name,paths:[]};
    if (entry.name!==m.name) throw Error("Ambiguous mixer identity");
    if (!entry.paths.includes(m.path)) entry.paths.push(m.path);
    result.set(m.id,entry);
  }
  return [...result.values()];
}
function findMixerPage() {
  const unit=fleet.candidates.find(v=>v.id===fleet.view) || fleet.candidates[0];
  return `<div class="device-page boards-view">
    <div class="device-bar"><div><h1>Find BETTY</h1><span class="edition">Local mixers · ${appBridge().simulated?"App preview":"Installed app"}</span></div>
    <button data-op="scanBoards" ${fleet.busy?"disabled":""}>${icon("Boards")} Search again</button></div>
    <div class="fleet-grid"><div class="board-list" aria-label="Nearby mixers">
    ${fleet.candidates.map(v=>`<button data-op="boardProfile" data-val="${v.id}" ${pressed(v===unit)}>${icon("System",20)}<span><b>${esc(v.name)}</b><small>${v.paths.join(" · ")}</small></span>${icon("next",16)}</button>`).join("")}</div>
    <section class="board-detail">${unit?`<div class="board-head"><div><h2>${esc(unit.name)}</h2><p>${unit.id}</p></div><span class="badge">BETTY</span></div>
      <dl><div><dt>Available over</dt><dd>${unit.paths.join(" · ")}</dd></div><div><dt>Access</dt><dd>Sign in on connection</dd></div></dl>
      <div class="board-foot"><span>Check the unit ID before pairing.</span><button class="primary" data-op="connectMixer" data-val="${unit.id}" ${fleet.busy?"disabled":""}>Connect</button></div>`:
      "Join BETTY’s hotspot or the same local network, then search again."}</section></div>
      <p class="device-note" role="status">${esc(fleet.note)}</p></div>`;
}
function boardsPage() {
  if (appBridge() && fleet.source!=="app") return findMixerPage();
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
   <div class="device-bar"><div><h1>Boards</h1><span class="edition">UI 0.4 · ${preview ? "Preview session" : list.length + " reported"}</span></div>
   <div class="row">${fleet.group ? `<button data-op="joinBoards">${boundGroup() ? "Scenes" : "Open chain"}</button>` : ""}<button data-op="scanBoards" class="primary" ${fleet.busy ? "disabled" : ""}>${icon("Boards")}${fleet.busy ? "Scanning…" : "Scan boards"}</button></div></div>
   <div class="fleet-grid">
   <div class="board-list" aria-label="Board profiles">${list.map((v) => `<button data-op="boardProfile" data-val="${esc(v.id)}" ${pressed(v === b)}>${icon("System", 20)}<span><b>${esc(v.name)}</b><small>${esc(v.model)} · ${tag(v)}</small></span>${icon("next", 16)}</button>`).join("") || "<p>No boards found</p>"}</div>
   ${
     b
       ? `<section class="board-detail">
    <div class="board-head"><div><h2>${esc(b.name)}</h2><p>${esc(b.model)} · ${esc(b.firmware)} · ${esc(b.id)}</p></div>
      <span class="badge">${fleet.group?.master === b.id ? "Master · " : ""}${tag(b)}</span></div>
    <dl>${detail.map(([name, value]) => `<div><dt>${name}</dt><dd>${value}</dd></div>`).join("")}</dl>
    <div class="board-foot"><span>${b.rates.length ? b.rates.join(" / ") + " kHz" : "Rates unknown"}</span>
    ${b.preview ? '<button data-op="goto" data-val="System">Edit preview</button>' : `<button data-op="chooseBoard" data-val="${esc(b.id)}" ${streamBoards().includes(b) ? "" : "disabled"}>${icon("Player", 16)} Use in Player</button>`}</div>
    </section>`
       : '<section class="board-detail empty-fleet">Open the console from a Betty gateway, then scan again.</section>'
   }
    </div>
   <p class="device-note" role="status">${esc(fleet.note || "Preview profiles only. Scan the serving gateway for available devices.")}</p>
 </div>`;
}
async function scanBoards(target) {
  if (fleet.busy) return;
  if (location.protocol === "file:" && !appBridge()) {
    fleet.note =
      "Offline file · Showing preview profiles. Open the console from a Betty gateway for discovery.";
    render();
    return;
  }
  fleet.busy = true;
  fleet.note = "Checking this gateway…";
  render();
  try {
    if (appBridge() && fleet.source!=="app" && !target) {
      fleet.candidates=[];
      fleet.candidates=mixerCandidates(await gateway("find"));
      fleet.note=fleet.candidates.length ? "Select a mixer to open its local session." : "No mixers discovered.";
      return;
    }
    if (target && (!appBridge() || !fleet.candidates.some(v=>v.id===target))) throw Error("Unknown mixer");
    const roster = target ? await gateway("connect",{id:target}) : await gateway("discover");
    const boards = validateRoster(roster);
    if (target && !boards.some(v=>v.id===target)) throw Error("Wrong mixer");
    const group = rosterGroup(roster.group, boards);
    if (target) {
      fleet.view=target;
      fleet.candidates=[];
    }
    if (deck.target && !sameGroup(fleet.group, group)) selectPlayerTarget("");
    fleet.boards = boards;
    fleet.group = group;
    fleet.source = appBridge() ? "app" : "gateway";
    fleet.note = group
      ? `Master · ${masterBoard().name} · ${group.members.length} linked · ${appBridge() ? "App" : "Gateway"} discovery`
      : boards.length===1 ? "Single mixer · " + boards[0].name : "Profiles received. No compatible linked session reported.";
    masterLibrary = [];
    if (state.roster)
      for (const c of sockets())
        if (c.phantom && !allowPhantom(c)) {
          c.phantom = false;
          c.mute = true;
        }
    if (group?.scenes) await refreshMasterScenes();
  } catch {
    fleet.group = null;
    masterLibrary = [];
    fleet.boards = [];
    fleet.source = "preview";
    if (state.roster)
      for (const c of sockets()) {
        c.phantom = false;
        c.mute = true;
      }
    fleet.note = appBridge() ? "Could not verify the mixer. Check local access and try again." :
      "No valid gateway response. Showing the preview session only.";
  } finally {
    fleet.busy = false;
    if (deck.target && (!streamBoards().some((b) => b.id === deck.target) || !playerOutput())) {
      stopPlayback(false, "Receiver unavailable. Select another output.");
      deck.target = "";
      deck.output = "main";
    }
    if (["Boards", "Player", "Scenes"].includes(ui.page)) render();
  }
}
