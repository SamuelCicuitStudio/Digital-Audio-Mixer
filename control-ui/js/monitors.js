// SPDX-License-Identifier: MIT
"use strict";
function chooseMonitor(i) {
  ui.routeMode = "Sends";
  ui.monitor = i;
  ui.bus = i;
  ui.page = "Routing";
  ui.inspect = false;
  render();
}
function toggleSend(i) {
  const s = mixChannel(i).sends[ui.bus];
  change(() => {
    if (s.level <= -80) s.level = s.previous ?? -15;
    else {
      s.previous = s.level;
      s.level = -80;
    }
  });
}
function monitorLane(c) {
  const master = !c,
    i = master ? -1 : c.i,
    aux = dest(),
    s = c?.sends[ui.bus];
  const name = master ? busName(ui.bus) : c.name,
    level = fvalue(c);
  const colored = master ? aux.color : c.color;
  const silent = c && (c.mute || groupOf(c)?.mute);
  return `<article class="strip monitorLane ${master ? "master" : ""}" style="--accent:${colored}" data-lane="${i}">
 <div class="cap"><span>${master ? "AUX MASTER" : num(i) + (silent ? " · Muted" : "")}</span><b>${esc(name)}</b></div>
 ${master ? `<div class="monitorInfo">OUT ${num(ui.bus)}</div>` : `<div class="sendTap"><button data-op="pre" data-val="${i}" ${pressed(s.pre)} title="Tap before or after channel fader">${s.pre ? "Pre" : "Post"}</button><button ${remote() ? "disabled" : ""} data-op="auxTap" data-val="${i}" title="Use raw or processed channel">${s.raw ? "Raw" : "Strip"}</button></div>`}
 ${sliderZone(i, name, level, master)}
 ${master ? `<button class="mute" data-op="mute" data-val="-1" ${pressed(aux.outMute)}>MUTE AUX</button>` : `<button class="sendEnable" data-op="sendEnable" data-val="${i}" ${pressed(level > -80)}>${level > -80 ? "SEND ON" : "OFF"}</button>`}</article>`;
}
function monitorMix() {
  const outputs = outs(),
    list = bankInputs();
  if (ui.routeMode !== "Sends")
    return (
      `<div class="route-head row">${switchRoute()}${ui.routeMode === "Matrix" ? sourcePicker() : ""}${budgetLabel()}</div>` +
      routing()
    );
  if (!outputs.length)
    return `<div class="page"><div class="row">${switchRoute()}</div><div class="panel zero"><h2>No AUX outputs</h2><p>Choose an output on the patch page first.</p><button data-op="goto" data-val="Patch">Open patch</button></div></div>`;
  if (!outputs.some((c) => c.i === ui.monitor)) ui.monitor = outputs[0].i;
  ui.bus = ui.monitor;
  const aux = dest();
  return `<div class="desk monitors" style="--aux:${aux.color}">
 <section class="console">
 <div class="row monitorHead">${switchRoute()}${sourcePicker()}${state.count > 1 ? budgetLabel() : ""}<div class="spacer"></div><span class="monitorCopy">Faders change only the selected AUX</span>
 <button data-op="auxRename" aria-label="Rename AUX">${icon("edit", 16)}<span>${esc(aux.auxName)}</span></button>
 <button data-op="allPre">${mixInputs().every((c) => c.sends[ui.bus].pre) ? "All post" : "All pre"}</button></div>
 <div class="monitorRow"><div class="busList" role="group" aria-label="Wired monitor mix">
 ${outputs.map((o) => `<button data-op="monitor" data-val="${o.i}" ${pressed(ui.bus === o.i)} style="--out:${o.color}"><span>${num(o.i)}</span><b>${esc(o.auxName)}</b>${o.outMute ? icon("mute", 14) : ""}</button>`).join("")}</div>${outputs.length > 6 ? `<select id="monitorUnit" aria-label="Monitor output">${opts(buses().slice(1), ui.bus)}</select>` : ""}</div>
 <div class="channels"><div class="strips">${
   list
     .slice(ui.bank * 6, ui.bank * 6 + 6)
     .map(monitorLane)
     .join("") || '<div class="zero">No inputs here. Choose another source or use Returns.</div>'
 }</div>${monitorLane(null)}</div>
 </section></div>`;
}
function switchRoute() {
  return choices(
    "routeView",
    [
      ["Sends", "AUX mixes"],
      ["Matrix", "Matrix"],
      ["Returns", "Returns"],
    ],
    ui.routeMode,
  );
}
function auxNameDialog() {
  const c = dest();
  modal(
    "Rename output " + num(c.i),
    `<label class="field">Monitor name<input id="newAuxName" type="text" required maxlength="18" value="${esc(c.auxName)}"></label>`,
    "Rename",
    () => {
      const name = $("newAuxName").value.trim();
      if (!name) return "Enter an output name.";
      change(() => (c.auxName = name));
    },
  );
}
