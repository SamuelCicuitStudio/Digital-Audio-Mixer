// SPDX-License-Identifier: MIT
"use strict";
const pageHead = (title, text, actions = "") =>
  `<div class="page-head"><div><h1>${title}</h1><p>${text}</p></div><div class="row">${actions}</div></div>`;
function patch() {
  const c = box().channels[ui.patch];
  return `<div class="page">${pageHead("FLEX patch", "Choose an input or an AUX send. Headphone mode is a local preview.", `<select id="preset" aria-label="Patch preset"><option value="">Quick layout…</option>${[8, 6, 12, 0].map((i) => `<option value="${i}">${i} in / ${12 - i} out</option>`).join("")}</select>`)}
 <div class="panel sockets">
 <div class="row"><strong>${unitName(ui.unit)}</strong><span class="count">${ins(box()).length} inputs</span><span class="count orange">${outs(box()).length} outputs</span><div class="spacer"></div><span class="muted">FLEX 01–12</span></div>
 <div class="ports">${box()
   .channels.map(
     (
       p,
     ) => `<button class="socket ${p.role}" data-op="socket" data-val="${p.i}" ${pressed(ui.patch === p.i)}>
 <span>${num(p.i)} · ${p.role === "input" ? "IN" : phoneMix(p) ? "PHONES" : "OUT"}${p.phantom ? " · 48V" : ""}</span>
 <img width="64" height="64" alt="" src="./assets/icons/combo.svg"><b>${esc(p.role === "input" ? p.name : p.auxName)}</b></button>`,
   )
   .join("")}</div>
 <div class="fixed row"><img width="32" height="32" alt="" src="./assets/icons/main.svg">Main L <img width="32" height="32" alt="" src="./assets/icons/main.svg">Main R <span class="spacer"></span><span class="paStatus">${state.count > 1 ? (state.mainUnit === ui.unit ? "Selected PA pair" : "PA output off") : ""}</span> ${icon("phones")} PHONES · Main L/R <span class="muted">6.35 mm</span></div></div>
 <div class="panel patchEdit"><div><h2>FLEX ${num(c.i)}</h2><p>${c.role === "input" ? esc(c.source) : phoneMix(c) ? "Mono headphones · TRS preview" : "Balanced line · XLR / TRS"}</p></div>
 ${choices(
   "role",
   [
     ["input", "Input"],
     ["output", "Output"],
   ],
   c.role,
 )}
 <label class="field">Label<input maxlength="18" id="portName" value="${esc(c.role === "input" ? c.name : c.auxName)}"></label>
 ${c.role === "output" ? auxModeButton(c) : ""}
 <button class="primary" data-op="openPort">${c.role === "input" ? "Input controls" : "Mix sends"} ${icon("next", 14)}</button></div>
 <p class="hint">Changing direction clears phantom, disconnects affected routes and mutes the new path. This preview has no electrical control.</p></div>`;
}
function applyPatch(changes) {
  const ports = changes.filter(([i, r]) => box().channels[i].role !== r);
  if (!ports.length) return render();
  modal(
    "Change FLEX direction?",
    `<p>${ports.map(([i, r]) => num(i) + " → " + r).join(" · ")}</p><p>These paths will be muted. The change clears 48 V, affected sends and returns. Main L/R stay fixed.</p>`,
    "Apply patch",
    () => {
      commitBoundary(() => {
        stopPlayback(false);
        deck.output = "main";
        for (const [i, role] of ports) {
          const c = box().channels[i];
          phoneMixes.delete(c.id);
          Object.assign(c, {
            role,
            phantom: false,
            mute: true,
            solo: false,
            outMute: true,
            toMain: role === "input",
            group: 0,
          });
          c.sends.forEach((s) => {
            s.level = -80;
            delete s.previous;
          });
          for (const other of sockets())
            other.sends[c.id] = { level: -80, pre: true, raw: other.box !== c.box };
          state.returns = state.returns.filter(
            (r) =>
              r.to !== c.id &&
              !(r.from === "NETWORK" && r.slot === c.id && outputBox(r.to) !== state.pc),
          );
        }
        focusInput(ins()[0]?.id ?? 0);
        ui.bus = -1;
      });
      notify("Patch changed · New paths muted");
    },
  );
}
function routing() {
  const jobs = routeCount();
  return `<div class="page routingPage">${
    ui.routeMode === "Matrix"
      ? `${pageHead("Routing", "Select a cell to adjust the tap, send level and destination.", `<span class="count ${jobs > 86 ? "orange" : ""}">${jobs} / 86 terms · estimate</span>`)}
 <div class="panel matrix"><table><thead><tr><th>Source ↓</th>${buses()
   .map(([id, n]) => `<th><button data-op="mixBus" data-val="${id}">${esc(n)}</button></th>`)
   .join("")}</tr></thead>
 <tbody>${ins()
   .map(
     (
       c,
     ) => `<tr><th><button data-op="channel" data-val="${c.id}" style="color:${c.color}">${slotLabel(c)} · ${esc(c.name)}</button></th>
 ${buses()
   .map(([id, name]) => {
     const main = id < 0,
       s = c.sends[id],
       on = main ? c.toMain : s.level > -80;
     return `<td><button data-op="route" data-val="${c.id}" data-to="${id}" aria-label="${esc(c.name)} to ${esc(name)}" ${pressed(on)}>${on ? db(main ? c.fader : s.level) + "<small>" + (main ? (c.raw ? "Raw" : "Pan") : s.pre ? "Pre" : "Post") + "</small>" : "+"}</button></td>`;
   })
   .join("")}</tr>`,
   )
   .join("")}</tbody></table></div>
 <p class="hint">Counts include all input banks, returns and a silence term for each empty row. Over 86 is outside this build. The device must validate both scenes and any external feedback paths.</p>`
      : returnWorkspace()
  }
 </div>`;
}
function routeDialog(i, to) {
  const c = mixChannel(i),
    s = c.sends[to],
    main = to === -1;
  modal(
    esc(c.name) + " → " + esc(busName(to)),
    `<label class="field">Level in dB<input id="value" type="number" min="-80" max="10" step=".1" required value="${main ? c.fader : s.level <= -80 ? -10 : s.level}"></label>
 <label class="field">Tap<select id="tap" ${!main && crosses(c, to) ? "disabled" : ""}>${opts(
   [
     [0, "Processed"],
     [1, "Raw"],
   ],
   +(main ? c.raw : s.raw),
 )}</select></label>
 ${main ? '<label><input id="connected" type="checkbox" ' + (c.toMain ? "checked" : "") + "> Route to Main L/R</label>" : `<label><input type="checkbox" id="pre" ${s.pre ? "checked" : ""}> Pre-fader</label><p>Set the level to −80 dB to disconnect.</p>`}`,
    "Apply route",
    () => {
      change(() => {
        if (main) {
          c.fader = +$("value").value;
          c.raw = !!+$("tap").value;
          c.toMain = $("connected").checked;
        } else
          Object.assign(s, {
            level: +$("value").value,
            pre: $("pre").checked,
            raw: !!+$("tap").value,
          });
      });
    },
  );
}
function systemTabs() {
  return choices("settingsTab", ["Session", "Details", "Wi-Fi", "Update"].map(t => [t, t]), ui.settingsTab || "Session");
}
// Session-only demonstration. A control client cannot grant input power.
let pdPreview = "ac";
function poweredFlex() {
  return state.units.flatMap(u => u.channels).filter(c => c.phantom || phoneMix(c)).length;
}
function pdVeto(c) {
  return pdPreview === "limited" && !c.phantom && !phoneMix(c) && poweredFlex() >= 4;
}
function showPowerPreview(mode) {
  if (state.count !== 1 || boundGroup() || !["ac", "full", "limited"].includes(mode)) return;
  if (mode === "limited" && poweredFlex() > 4)
    return notify("Remove powered FLEX requests first. No patch was changed.");
  modal("Preview " + (mode === "limited" ? "45 W limited" : mode === "full" ? "60 W full" : "AC") + "?",
    "<p>Mute this session and keep the patch. " + (mode === "limited"
      ? "Share four positions between phantom and powered AUX. Balanced line outputs stay available."
      : "Up to twelve positions can request phantom or powered AUX.") +
    " Power hardware remains inhibited.</p>", "Confirm muted preview", () => {
      if (state.count !== 1 || boundGroup() || (mode === "limited" && poweredFlex() > 4))
        return "The patch changed. Review it first.";
      commitBoundary(() => { pdPreview = mode; state.mute = true; });
    });
}
function systemPage() {
  if (["Wi-Fi", "Update"].includes(ui.settingsTab)) return radioPreview.page();
  const count = state.count;
  const profile = boundGroup() ? pcProfile() : null;
  return `<div class="page system-page ${ui.settingsTab === "Details" ? "show-info" : ""}">${pageHead(
    "System",
    boundGroup()
      ? "Gateway profiles loaded · mixer and metering remain simulated."
      : "Preview session · Clock, transport and metering are simulated.",
    systemTabs(),
  )}
 <div class="system-grid"><div class="panel"><h2>Audio clock</h2><p>Choose a sample rate for all linked units.</p>${choices(
   "rate",
   groupRates(boundGroup() ? fleet.group : null).map((r) => [r, r + " kHz"]),
   state.rate,
 )}
 <p>24-bit PCM · 32-bit TDM slots. Physical clock qualification is pending.</p></div>
 <div class="panel details"><h2>Control access</h2><p>${icon("wifi", 15)} Wi-Fi or wired NETWORK</p><p>The ESP32-C5 serves hotspot and station clients. The STM32 checks permissions. Wireless carries control, meters and updates. Audio stays on wired links.</p></div>
 <div class="panel"><h2>Linked mixers</h2><label class="row between">Main L/R output<select id="mainUnit">${opts(unitOptions(), state.mainUnit)}</select></label><label class="row between">Units<select id="units">${opts(
   Array.from({ length: 6 }, (_, i) => [i + 1, i + 1 + " × Betty"]),
   count,
 )}</select></label>
 <label class="row between">PC connected to<select id="pc">${opts(
   Array.from({ length: count }, (_, i) => [i, unitName(i)]),
   state.pc,
 )}</select></label>
 <p>Preview a PC connection on any unit. The timing leader stays on Betty 01. Changes clear computer returns. One Main mix feeds the selected pair. Processing remote inputs on Main is a preview.</p></div>
 <div class="panel"><h2>Computer audio</h2><div class="row between">NETWORK <button data-op="network" ${pressed(state.network)} ${profile && !profile.network ? "disabled" : ""}>${state.network ? "On" : "Off"}</button></div><p>${state.network ? count * 12 + " capture + playback slots via " + unitName(state.pc) : "No network session"}</p>
 <div class="row between">USB audio <button data-op="usb" ${pressed(state.usb)} ${(!state.network && count > 1) || (profile && !profile.usb) ? "disabled" : ""}>${state.usb ? "On" : "Off"}</button></div>
 <p>${state.usb ? "12 local slots on " + unitName(state.pc) : "No USB session"}. USB stays local to the serving mixer. PHONES always follows Main L/R.</p></div></div>
 <div id="native-preview" class="panel details"><h2>Thunderbolt · design preview</h2>
 <p><b>Native audio unavailable</b> · No live router or driver telemetry.</p>
 <p><b>Left · PCIe / AC</b> · Native audio requires local AC. Losing AC ends the session even if USB power remains.</p>
 <p><b>Right · USB / PD</b> · USB audio, power and USB 2.0 management. Use one local audio stream at a time.</p>
 <p>12 local slots in each direction · 48 or 96 kHz. ${count > 1
  ? "Power each unit from AC. Use NETWORK for the full rack."
  : pdPreview === "limited"
    ? "Limited power blocks native audio. Keep USB audio or NETWORK."
    : pdPreview === "full"
      ? "Full USB power runs the local mixer only. Use USB audio or NETWORK."
      : "Keep the unit on AC for the entire native session."}</p>
 <p>Required before switching · Qualified power · Authorised tunnel · PCIe link · Driver ready · Operator approval.</p>
 <p data-status-preview><b>Front STATUS</b> · ${pdPreview === "limited" && count === 1 ? "Amber pulse · Limited power" : state.usb ? "Blue · USB audio" : state.network ? "Green · NETWORK" : "White · Local mixer"}. Cyan requires an acknowledged native stream.</p></div>
 <div id="power-preview" class="panel details"><h2>Power · design preview</h2>
 <p data-power-mode="${count > 1 ? "rack" : "single"}"><b>${count > 1 ? count + " linked mixers" : "One mixer"}</b> · ${count > 1
   ? "Each mixer needs AC. USB cannot power a chain. The rated chain length is still under review."
   : "USB / PD targets full local operation at 20 V / 3 A. 15 V / 3 A requires explicit limited mode. Other contracts hold the mixer off. A charger leaves Wi-Fi and NETWORK available. Thunderbolt always requires AC."}</p>
 ${count === 1 && !boundGroup() ? `<p data-preview-tier="${pdPreview}"><b>${poweredFlex()} / ${pdPreview === "limited" ? 4 : 12} powered FLEX</b> · Phantom and mono headphone outputs share this limit. Fixed PHONES is separate.</p>
 <div class="row">${[["ac","AC"],["full","60 W full"],["limited","45 W limited"]].map(([mode,label]) =>
   `<button data-op="powerTier" data-val="${mode}" ${pressed(pdPreview === mode)}>${label}</button>`).join("")}</div>` : ""}
 <p><b>One IEC cord per mixer.</b> The rear rocker controls local AC. LINK carries audio and timing only. A linked mixer requires its own AC supply. Keep this prototype unpowered.</p>
 <p><b>Cooling · no telemetry.</b> Fan speed and supply air temperature are unavailable in this preview. Power grants stay blocked until the hardware is qualified.</p>
 <p>The USB switch previews audio only. Charging up to 5 V / 3 A requires AC and spare capacity. USB power modes are disabled on C1. Keep the prototype unpowered.</p></div>
 <div class="panel details"><h2>Review scope</h2><p>Simulated meters and routing. Channel settings are editable. Hardware I/O, audio streaming, measured gain reduction, physical protection and synchronized recall still need integration.</p><p>Main L/R processing and EQ spectrum are previews. The optional mic is on this browser only. LINK currently carries raw sources. A single processed mix across all boxes needs additional FPGA work. Hardware spectrum transport, additional effects and virtual soundcard drivers are pending.</p></div></div>`;
}
