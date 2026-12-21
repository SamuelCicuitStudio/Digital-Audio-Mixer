// SPDX-License-Identifier: MIT
"use strict";
// Listening settings belong to a physical socket in the local preview.
// Never send them in a gateway scene or restore them through Undo.
const phoneMixes = new Map();
function phoneMix(c) {
  return c?.role === "output" ? phoneMixes.get(c.id) : undefined;
}
function resetPhones() {
  for (const id of phoneMixes.keys()) {
    const c = mixChannel(id);
    if (c) c.outMute = true;
  }
  phoneMixes.clear();
}
function phoneGain(c) {
  const p = phoneMix(c);
  if (!p) return 1;
  return p.trim <= -80 ? 0 : Math.round(65536 * amplitude(Math.min(p.trim, p.ceiling))) / 65536;
}
function auxModeButton(c) {
  const p = phoneMix(c);
  const name = p ? "Phones · " + db(p.trim) : "Line";
  return `<button class="auxMode" ${state.roster || deck.target ? "disabled" : ""} data-op="auxMode" data-val="${c.id}" aria-label="Output mode for ${unitName(c.box)} FLEX ${num(c.i)} · ${name}" title="Output mode and listening level" ${pressed(!!p)}>${icon("phones", 16)}<span>${name}</span></button>`;
}
function auxModeDialog(c) {
  if (c?.role !== "output") return;
  if (state.roster || deck.target) return notify("Headphone mode is available in local preview only.");
  const old = phoneMix(c);
  modal(
    unitName(c.box) + " · FLEX " + num(c.i),
    `<div class="auxSetup"><b>${esc(c.auxName)} · Local preview</b>
    <label class="field">Output mode<select id="auxMode">
      ${opts([["line", "Balanced line"], ["phones", "Headphones · mono in both ears"]], old ? "phones" : "line")}
    </select></label>
    <div id="listenSettings">
      <label class="field">Listening trim <output id="listenValue" for="listenTrim"></output>
      <input id="listenTrim" type="range" min="-80" max="0" step="1" value="${old?.trim ?? -60}"></label>
      <label class="field">Trim ceiling (dB)<input id="listenLimit" type="number" min="-60" max="0" step="1" required value="${old?.ceiling ?? -12}"></label>
      <p>The same mono mix feeds both ears. The AUX master and stereo Main stay independent.</p>
    </div>
    <p id="listenHint"></p>
    <p class="hint">C1 has line outputs. Use an external headphone amp. This preview cannot switch a jack or verify listening safety.</p></div>`,
    "Apply preview",
    () => {
      if (mixChannel(c.id) !== c || c.role !== "output" || state.roster || deck.target)
        return "The output changed. Reopen its settings.";
      const phones = $("auxMode").value === "phones";
      if (phones && pdVeto(c)) return "45 W limit reached. Release one powered FLEX first.";
      const ceiling = Number($("listenLimit").value);
      const trim = Math.min(Number($("listenTrim").value), ceiling);
      if (!phones && !old) return;
      commitBoundary(() => {
        if (phones !== !!old || (phones && old && ceiling > old.ceiling)) {
          if (playerOutput()?.channel === c) stopPlayback(false);
          c.outMute = true;
        }
        if (phones) phoneMixes.set(c.id, { trim: old ? trim : -60, ceiling });
        else phoneMixes.delete(c.id);
      });
    },
  );
  function refresh() {
    const phones = $("auxMode").value === "phones";
    const trim = $("listenTrim");
    const ceiling = $("listenLimit");
    $("listenSettings").hidden = !phones;
    trim.disabled = !phones || !old;
    ceiling.disabled = !phones;
    if (ceiling.validity.valid) trim.max = ceiling.value;
    $("listenValue").textContent = db(+trim.value) + " dB";
    paintRange(trim);
    $("listenHint").textContent = phones !== !!old
      ? "Changing mode mutes this AUX. Headphones start at −60 dB. Reopen to adjust, then unmute separately."
      : phones ? "Raising the ceiling mutes this AUX. Settings clear on recall or a group change." : "Use XLR or TRS for line level.";
  }
  $("dialog").querySelector(".auxSetup").oninput = refresh;
  refresh();
}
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
    i = master ? -1 : c.id,
    aux = dest(),
    s = c?.sends[ui.bus];
  const name = master ? aux.auxName : c.name,
    level = fvalue(c);
  const colored = master ? aux.color : c.color;
  const silent = c && (c.mute || groupOf(c)?.mute);
  return `<article class="strip monitorLane ${master ? "master" : ""}" style="--accent:${colored}" data-lane="${i}">
 <div class="cap"><span>${master ? "AUX MASTER" : slotLabel(c) + (silent ? " · Muted" : "")}</span><b>${esc(name)}</b></div>
 ${master ? `<button class="monitorInfo addDaw" data-op="auxReturn" aria-label="Add DAW return to ${esc(name)}">${icon("plus", 14)} DAW</button>` : `<div class="sendTap"><button data-op="pre" data-val="${i}" ${pressed(s.pre)} title="Tap before or after channel fader">${s.pre ? "Pre" : "Post"}</button><button ${crosses(c, ui.bus) ? "disabled" : ""} data-op="auxTap" data-val="${i}" title="Use raw or processed channel">${s.raw ? "Raw" : "Strip"}</button></div>`}
 ${sliderZone(i, name, level, master)}
 ${master ? `<button class="mute" data-op="mute" data-val="-1" ${pressed(aux.outMute)}>MUTE AUX</button>` : `<button class="sendEnable" data-op="sendEnable" data-val="${i}" ${pressed(level > -80)}>${level > -80 ? "SEND ON" : "OFF"}</button>`}</article>`;
}
function monitorMix() {
  const outputs = outs(),
    list = ins();
  if (ui.routeMode !== "Sends")
    return `<div class="route-head row">${switchRoute()}${budgetLabel()}</div>` + routing();
  if (!outputs.length)
    return `<div class="page"><div class="row">${switchRoute()}</div><div class="panel zero"><h2>No AUX outputs</h2><p>Choose an output on the patch page first.</p><button data-op="goto" data-val="Patch">Open patch</button></div></div>`;
  if (!outputs.some((c) => c.id === ui.monitor)) ui.monitor = outputs[0].id;
  ui.bus = ui.monitor;
  const aux = dest();
  return `<div class="desk monitors" style="--aux:${aux.color}">
 <section class="console">
 <div class="row monitorHead">${switchRoute()}${stripNavigation()}${state.count > 1 ? budgetLabel() : ""}<div class="spacer"></div><span class="monitorCopy">Faders change only the selected AUX</span>
 <button data-op="auxRename" aria-label="Rename AUX">${icon("edit", 16)}<span>${esc(aux.auxName)}</span></button>
 <button data-op="allPre">${ins().every((c) => c.sends[ui.bus].pre) ? "All post" : "All pre"}</button></div>
 <div class="monitorRow">${auxModeButton(aux)}<div class="busList" role="group" aria-label="Wired monitor mix">
 ${outputs.map((o) => `<button data-op="monitor" data-val="${o.id}" ${pressed(ui.bus === o.id)} style="--out:${o.color}"><span>${slotLabel(o)}</span><b>${esc(o.auxName)}</b>${returnBadge(o.id)}${o.outMute ? icon("mute", 14) : ""}</button>`).join("")}</div>${outputs.length > 6 ? `<select id="monitorUnit" aria-label="Monitor output">${opts(buses().slice(1), ui.bus)}</select>` : ""}</div>
 <div class="channels"><div class="strips">${
   list.map(monitorLane).join("") + currentReturns().map(returnLane).join("") ||
   '<div class="zero">No inputs here. Use Patch or Returns.</div>'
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
    "Rename output " + slotLabel(c),
    `<label class="field">Monitor name<input id="newAuxName" type="text" required maxlength="18" value="${esc(c.auxName)}"></label>`,
    "Rename",
    () => {
      const name = $("newAuxName").value.trim();
      if (!name) return "Enter an output name.";
      change(() => (c.auxName = name));
    },
  );
}
