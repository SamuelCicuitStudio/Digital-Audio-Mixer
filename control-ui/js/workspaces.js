// SPDX-License-Identifier: MIT
"use strict";
const pageHead = (title, text, actions = "") =>
  `<div class="page-head"><div><h1>${title}</h1><p>${text}</p></div><div class="row">${actions}</div></div>`;
function patch() {
  const c = box().channels[ui.patch];
  return `<div class="page">${pageHead("FLEX patch", "Each socket can carry one input or one balanced line send.", `<select id="preset" aria-label="Patch preset"><option value="">Quick layout…</option>${[6, 8, 12, 0].map((i) => `<option value="${i}">${i} in / ${12 - i} out</option>`).join("")}</select>`)}
 <div class="panel sockets">
 <div class="row"><strong>${unitName(ui.unit)}</strong><span class="count">${ins().length} inputs</span><span class="count orange">${outs().length} outputs</span><div class="spacer"></div><span class="muted">FLEX 01–12</span></div>
 <div class="ports">${box()
   .channels.map(
     (
       p,
     ) => `<button class="socket ${p.role}" data-op="socket" data-val="${p.i}" ${pressed(ui.patch === p.i)}>
 <span>${num(p.i)} · ${p.role === "input" ? "IN" : "OUT"}${p.phantom ? " · 48V" : ""}</span>
 <img width="64" height="64" alt="" src="./assets/icons/combo.svg"><b>${esc(p.role === "input" ? p.name : p.auxName)}</b></button>`,
   )
   .join("")}</div>
 <div class="fixed row"><img width="32" height="32" alt="" src="./assets/icons/main.svg">Main L <img width="32" height="32" alt="" src="./assets/icons/main.svg">Main R <span class="spacer"></span>${icon("phones")} PHONES · Main L/R <span class="muted">6.35 mm</span></div></div>
 <div class="panel patchEdit"><div><h2>FLEX ${num(c.i)}</h2><p>${c.role === "input" ? esc(c.source) : "Balanced line out"} · XLR / 6.35 mm</p></div>
 ${choices(
   "role",
   [
     ["input", "Input"],
     ["output", "Output"],
   ],
   c.role,
 )}
 <label class="field">Label<input maxlength="18" id="portName" value="${esc(c.role === "input" ? c.name : c.auxName)}"></label>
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
        for (const [i, role] of ports) {
          const c = box().channels[i];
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
          box().channels.forEach((other) => {
            other.sends[i].level = -80;
            delete other.sends[i].previous;
          });
          box().returns = box().returns.filter((o) => o.to !== i);
          for (const u of state.units) {
            if (u.links[ui.unit]) u.links[ui.unit][i] = linkTap(ui.unit, i);
            u.returns = u.returns.filter(
              (o) =>
                !(
                  o.from === "NETWORK" &&
                  o.slot === ui.unit * 12 + i &&
                  u !== state.units[state.pc]
                ),
            );
          }
          for (const bank of Object.values(box().links))
            for (const route of bank) route.sends[i] = { level: -80, pre: true, raw: true };
        }
        ui.source = ui.unit;
        focusInput(ins()[0]?.i ?? 0);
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
 <tbody>${bankInputs()
   .map(
     (
       c,
     ) => `<tr><th><button data-op="${remote() ? "rawRoute" : "channel"}" data-val="${c.i}" style="color:${c.color}">${num(c.i)} · ${esc(c.name)}</button></th>
 ${buses()
   .map(([id, name]) => {
     const main = id < 0,
       s = c.sends[id],
       on = main ? c.toMain : s.level > -80;
     return `<td><button data-op="route" data-val="${c.i}" data-to="${id}" aria-label="${esc(c.name)} to ${esc(name)}" ${pressed(on)}>${on ? db(main ? c.fader : s.level) + "<small>" + (main ? (c.raw ? "Raw" : "Pan") : s.pre ? "Pre" : "Post") + "</small>" : "+"}</button></td>`;
   })
   .join("")}</tr>`,
   )
   .join("")}</tbody></table></div>
 <p class="hint">Counts include all input banks, returns and a silence term for each empty row. Over 86 is outside this build. The device must validate both scenes and any external feedback paths.</p>`
      : `
 <div class="panel returns"><div class="row"><h2>Computer returns</h2><div class="spacer"></div><button class="primary" data-op="addReturn">${icon("plus", 16)} Add return</button></div>
 ${
   box()
     .returns.map(
       (s, i) =>
         `<div class="row routeRow"><b>${s.from} ${num(s.slot)}</b>${icon("send", 15)}${esc(busName(s.to))}<div class="spacer"></div><button data-op="editReturn" data-val="${i}">${db(s.level)} dB</button>${tool("removeReturn", "Remove return", "trash", `data-val="${i}"`)}</div>`,
     )
     .join("") ||
   "<p>Mix raw LINK inputs with the From selector. USB and direct NETWORK playback belong to the PC unit.</p>"
 }
 <p class="hint">Use one computer transport per destination. Remote NETWORK returns use output slots. The NETWORK serving unit captures aligned raw slots. USB capture is local to that unit.</p></div>`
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
 <label class="field">Tap<select id="tap" ${remote() ? "disabled" : ""}>${opts(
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
function returnDialog(index = -1) {
  const sources = [],
    current = box().returns[index];
  if (activeUSB()) for (let i = 0; i < 12; i++) sources.push(["USB:0:" + i, "USB " + num(i)]);
  if (state.network)
    for (let i = 0; i < state.count * 12; i++) {
      const owner = Math.floor(i / 12),
        slot = i % 12;
      if (ui.unit === state.pc || state.units[owner].channels[slot].role === "output")
        sources.push([
          "NETWORK:0:" + i,
          "NETWORK " +
            num(i) +
            (ui.unit === state.pc ? "" : " · via B" + num(owner) + " OUT " + num(slot)),
        ]);
    }
  if (!sources.length)
    return notify("Select the PC unit or enable NETWORK with a free output slot.");
  const src = current ? [current.from, current.unit, current.slot].join(":") : "";
  modal(
    index < 0 ? "Add return" : "Edit return",
    `<label class="field">Source<select id="returnFrom">${opts(sources, src)}</select></label><label class="field">Destination<select id="returnTo">${opts(buses(), current?.to ?? -1)}</select></label>
 <label class="field">Level in dB<input type="number" id="value" min="-79" max="10" required step=".1" value="${current?.level ?? -12}"></label>`,
    "Apply return",
    () => {
      const [from, j, s] = $("returnFrom").value.split(":"),
        to = +$("returnTo").value;
      const route = { from, unit: +j, slot: +s, to, level: +$("value").value };
      if (
        box().returns.some(
          (r, k) =>
            k !== index &&
            r.to === to &&
            ((r.from === from && r.unit === +j && r.slot === +s) ||
              (r.from !== "LINK" && from !== "LINK" && r.from !== from)),
        )
      )
        return "Duplicate route or conflicting USB and NETWORK returns.";
      change(() => {
        if (current) box().returns[index] = route;
        else box().returns.push(route);
      });
    },
  );
}
function scenes() {
  return `<div class="page scenes-page">${pageHead("Scenes", "Store mixer settings in this browser. Phantom power and solos are excluded.", '<button class="primary" data-op="save">' + icon("save", 16) + " Save scene</button>")}
 <div class="sceneList">${[["default", "Soundcheck", demo()], ...Object.entries(library).map(([id, s]) => [id, s.scene, s])].map(([id, n, s]) => `<div class="panel row">${icon("Scenes", 26)}<div class="name"><h2>${esc(n)}</h2><p>${s.count} × Betty · ${s.rate} kHz · ${ins(s.units[0]).length} inputs on Betty 01</p></div><div class="spacer"></div><button data-op="recall" data-val="${id}">Recall</button>${id === "default" ? "" : tool("deleteScene", "Delete scene", "trash", `data-val="${id}"`)}</div>`).join("")}</div>
 <p class="hint">Recall replaces the whole simulated setup, clears phantom and starts globally muted. Use Mute all to release the preview after review.</p></div>`;
}
function systemPage() {
  const count = state.count;
  return `<div class="page system-page ${ui.settingsTab === "Details" ? "show-info" : ""}">${pageHead(
    "System",
    "Offline session · No mixer connected. Clock, transport and metering are simulated.",
    choices(
      "settingsTab",
      [
        ["Session", "Session"],
        ["Details", "Details"],
      ],
      ui.settingsTab || "Session",
    ),
  )}
 <div class="system-grid"><div class="panel"><h2>Audio clock</h2><p>Choose a sample rate for all linked units.</p>${choices(
   "rate",
   [48, 96, 192].map((r) => [r, r + " kHz"]),
   state.rate,
 )}
 <p>24-bit PCM · 32-bit TDM slots. Physical clock qualification is pending.</p></div>
 <div class="panel details"><h2>Control access</h2><p>${icon("wifi", 15)} Wi-Fi hotspot or wired NETWORK</p><p>Control and meters only over Wi-Fi. A web controller can run on an MCU or a Linux host. Processor choice is open.</p></div>
 <div class="panel"><h2>Linked mixers</h2><label class="row between">Viewing outputs<select id="focusUnit">${opts(unitOptions(), ui.unit)}</select></label><label class="row between">Units<select id="units">${opts(
   Array.from({ length: 6 }, (_, i) => [i + 1, i + 1 + " × Betty"]),
   count,
 )}</select></label>
 <label class="row between">PC connected to<select id="pc">${opts(
   Array.from({ length: count }, (_, i) => [i, unitName(i)]),
   state.pc,
 )}</select></label>
 <p>Preview a PC connection on any unit. The timing leader stays on Betty 01. Changing topology clears computer returns. Use From to mix another unit’s raw inputs.</p></div>
 <div class="panel"><h2>Computer audio</h2><div class="row between">NETWORK <button data-op="network" ${pressed(state.network)}>${state.network ? "On" : "Off"}</button></div><p>${state.network ? count * 12 + " capture + playback slots via " + unitName(state.pc) : "No network session"}</p>
 <div class="row between">USB audio <button data-op="usb" ${pressed(state.usb)} ${!state.network && count > 1 ? "disabled" : ""}>${state.usb ? "On" : "Off"}</button></div>
 <p>${state.usb ? "12 local slots on " + unitName(state.pc) : "No USB session"}. USB stays local to the serving mixer. PHONES always follows Main L/R.</p></div></div>
 <div class="panel details"><h2>Review scope</h2><p>Simulated meters and routing. Channel settings are editable. Hardware I/O, audio streaming, measured gain reduction, physical protection and synchronized recall still need integration.</p><p>Main L/R processing and EQ spectrum are previews. The optional mic is on this browser only. Hardware spectrum transport, additional effects and virtual soundcard drivers are pending.</p></div></div>`;
}
