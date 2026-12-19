// SPDX-License-Identifier: MIT
"use strict";
// A longer travel around unity makes small show adjustments easier.
const travel = [
  [-80, 0],
  [-60, 0.08],
  [-40, 0.21],
  [-30, 0.3],
  [-20, 0.43],
  [-10, 0.59],
  [-5, 0.68],
  [0, 0.78],
  [5, 0.89],
  [10, 1],
];
function interpolate(value, inv = false) {
  const x = inv ? 1 : 0,
    y = 1 - x;
  const v = clamp(value, travel[0][x], travel.at(-1)[x]);
  for (let i = 1; i < travel.length; i++) {
    const a = travel[i - 1],
      b = travel[i];
    if (v <= b[x]) return a[y] + ((b[y] - a[y]) * (v - a[x])) / (b[x] - a[x]);
  }
}
const fvalue = (c) => (!c ? dest().level : ui.bus < 0 ? c.fader : c.sends[ui.bus].level);
function setLevel(i, value) {
  const c = mixChannel(i);
  const v = Math.round(clamp(value, -80, 10) * 10) / 10;
  if (i < -1) {
    const send = returnAt(i);
    if (v <= -80 && send.level > -80) send.previous = send.level;
    send.level = v;
    refreshBadge();
  } else if (!c) dest().level = v;
  else if (ui.bus < 0) {
    c.fader = v;
  } else c.sends[ui.bus].level = v;
  const el = $("f" + i);
  const button = el.closest("article").querySelector(".sendEnable");
  if (button) {
    button.setAttribute("aria-pressed", v > -80);
    button.textContent = v > -80 ? "SEND ON" : "OFF";
  }
  el.style.setProperty("--pos", interpolate(v) * 100 + "%");
  el.setAttribute("aria-valuenow", v);
  el.setAttribute("aria-valuetext", db(v) + " dB");
  $("v" + i).textContent = db(v);
  if (c) updateBudget();
  else applyPlaybackMute();
}
function panText(c) {
  return c.pan === 0 ? "C" : (c.pan > 0 ? "R" : "L") + Math.abs(c.pan);
}
function sliderZone(i, name, level, master) {
  return ` <div class="slider-zone">
 <div class="meter" aria-hidden="true"><i class="led" id="meter${i}"></i>${master && ui.bus < 0 ? '<i class="led" id="meterR"></i>' : ""}</div>
 <div class="scale">${travel.map(([v, p]) => `<span class="${v === 0 ? "unity" : ""}" style="bottom:${100 * p}%">${v === -80 ? "∞" : v > 0 ? "+" + v : v}</span>`).join("")}</div>
 <div id="f${i}" class="fader" tabindex="0" role="slider" aria-label="${esc(name)} fader" aria-valuemin="-80" aria-valuemax="10" aria-valuenow="${level}" aria-valuetext="${db(level)} dB" aria-orientation="vertical" data-fader="${i}" style="--pos:${interpolate(level) * 100}%"><div class="rail"></div><div class="knob"></div></div></div>
 <button class="level" data-op="level" data-val="${i}" aria-label="Set ${esc(name)} level"><span id="v${i}">${db(level)}</span> <small>dB</small></button>`;
}
function lane(c) {
  const master = !c,
    i = c?.id ?? -1,
    sel = !master && ui.input === i;
  const ch = c || state.main,
    name = ch.name,
    accent = ch.color;
  const tag = master
    ? state.count > 1
      ? "MAIN · B" + num(state.mainUnit)
      : "MASTER"
    : slotLabel(c) + (c.group ? " · D" + c.group : "");
  const cap = master
    ? 'data-op="master" data-val="EQ"'
    : `data-op="select" data-val="${i}" ${pressed(sel)}`;
  const eq = master ? 'data-op="master" data-val="EQ"' : `data-op="mini" data-val="${i}"`;
  const dyn = [
    ["Gate", "Gate", "gate"],
    ["Compressor", "Comp", "comp"],
    ["Limiter", "Limit", "limit"],
  ]
    .map(
      ([processor, label, key]) =>
        `<button class="processor-key" data-op="dynMini" data-val="${i}" data-prop="${processor}" data-active="${!!ch[key]}" aria-label="${esc(name)} ${processor} · ${ch[key] ? "on" : "off"}" title="${processor}"><span>${label}</span><b>${label[0]}</b></button>`,
    )
    .join("");
  return `<article class="strip ${master ? "master" : ""} ${sel ? "selected" : ""}" style="--accent:${accent}" data-lane="${i}">
 <button class="cap" ${cap}><span>${tag}</span><b>${esc(name)}</b></button>
 <button ${eq} title="${esc(name)} equalizer" aria-label="${esc(name)} equalizer" class="minigraph"><svg viewBox="0 0 96 30" preserveAspectRatio="none" id="mini${i}">${tinyEQ(ch)}</svg></button>
 ${master ? '<div class="main-label" title="Stereo · FX preview"><span>Stereo · FX preview</span><b>FX</b></div>' : `<label class="pan"><input type="range" data-pan="${i}" aria-label="${esc(name)} pan" min="-100" max="100" value="${c.pan}"><output>${panText(c)}</output></label>`}
 <div class="strip-tools">
 ${dyn}
 ${master ? "" : `<button class="phantom" data-op="phantom" data-val="${i}" ${pressed(c.phantom)} aria-label="48 V for ${unitName(c.box)} FLEX ${num(c.i)} ${esc(name)}" ${allowPhantom(c) ? "" : 'disabled title="48 V unavailable for this source or profile"'}>48 V</button>`}
 </div>
 ${sliderZone(i, name, fvalue(c), master)}
 ${master ? `<button class="masterSide" data-op="goto" aria-label="Routes" data-val="Routing">${icon("Routing", 16)} Routes</button>` : `<button class="solo" data-op="solo" data-val="${i}" ${pressed(c.solo)}>SOLO</button>`}
 <button class="mute" data-op="mute" data-val="${i}" ${pressed(master ? dest().outMute : c.mute)}>MUTE</button></article>`;
}
function mixer() {
  const list = ins(),
    shown = list;
  if (ui.inspect && (ui.master || list.length))
    return `<aside id="inspector" style="--accent:${selected().color}">${inspector()}</aside>`;
  return `<div class="desk">
 <section class="console">
 <div class="desk-head row"><span class="shortDemo demo-dot">DEMO</span><div class="input-title"><b>Inputs</b> <span class="count">${list.length}</span></div>
 ${stripNavigation()}${state.count > 1 ? budgetLabel() : ""}
 <div class="spacer"></div>${ins().some((c) => c.solo) ? '<button class="activeSolo" data-op="clearSolo">Clear solo</button>' : ""}
 <button data-op="groups"  title="Group faders">${icon("grid", 15)} <span>DCAs</span></button>
 <label class="bus ${ui.bus >= 0 ? "alt" : ""}"><span>${ui.bus < 0 ? "MIX" : "SEND"}</span><select aria-label="Fader mix" id="bus">${opts(buses(), ui.bus)}</select></label></div>
 <div class="channels"><div class="strips" style="--lanes:${Math.max(1, shown.length)}">${shown.map(lane).join("") || '<div class="zero">No inputs here. Change the patch to add an input.<button data-op="goto" data-val="Patch">Open patch</button></div>'}</div>${lane(null)}</div>
 </section>
 </div>`;
}
const amplitude = (v) => (v <= -80 ? 0 : 10 ** (v / 20));
function animateMeters(t) {
  requestAnimationFrame(animateMeters);
  if (
    (ui.page !== "Mixer" && !(ui.page === "Routing" && ui.routeMode === "Sends" && ui.bus >= 0)) ||
    ui.inspect ||
    ui.paused ||
    document.hidden ||
    t - (animateMeters.prev || 0) < 50
  )
    return;
  animateMeters.prev = t;
  let l = 0,
    r = 0;
  const inputs = ins(),
    solo = inputs.some((c) => c.solo);
  for (const c of inputs) {
    const i = c.id,
      g = groupOf(c),
      s = c.sends[ui.bus],
      f = fvalue(c);
    const tone =
      Math.sin(t * 0.0038 + i * 4.3) +
      Math.sin(t * 0.0063 + i) * 1.4 +
      Math.sin(t * 0.015 + i * 0.8) * 0.65;

    const raw = -15 + tone * 2.65 + (c.preamp - 24) * 0.24;
    const strip = transfer(c, raw + c.trim);
    const pre = ui.bus >= 0 && s.pre;
    const tap = (ui.bus < 0 ? c.raw : s.raw) ? raw : strip;
    const muted = state.mute || c.mute || g?.mute || (solo && !c.solo) || (ui.bus < 0 && !c.toMain);
    const post = ui.bus >= 0 && !pre ? amplitude(c.fader) : 1;
    const level = muted
      ? 0
      : amplitude(tap) * amplitude(f) * post * (pre ? 1 : amplitude(g?.level ?? 0));
    if ($("meter" + i)) setMeter("meter" + i, level);
    const angle = ((c.pan + 100) * Math.PI) / 400;
    l += level ** 2 * (ui.bus < 0 ? Math.cos(angle) ** 2 : 1);
    r += level ** 2 * Math.sin(angle) ** 2;
  }
  for (const { r: send, i } of currentReturns()) {
    const level =
      state.mute || !signalOn(send) || send.level <= -80
        ? 0
        : amplitude(-18 + Math.cos(t * 0.01) * 4 + send.level);
    if ($("meter" + returnId(i))) setMeter("meter" + returnId(i), level);
    l += level ** 2;
    r += level ** 2;
  }
  let mul = dest().outMute ? 0 : amplitude(dest().level) * phoneGain(dest());
  // One illustrative linked gain for both sides. This is a meter model only.
  if (ui.bus < 0 && Math.max(l, r) > 0) {
    const peak = 10 * Math.log10(Math.max(l, r));
    mul *= amplitude(transfer(dest(), peak) - peak);
  }
  setMeter("meter-1", Math.sqrt(l) * mul);
  setMeter("meterR", Math.sqrt(r) * mul);
}
function setMeter(id, a) {
  const el = $(id);
  if (!el) return;
  const n = a ? clamp((20 * Math.log10(a) + 54) / 58, 0, 1) : 0;
  el.style.setProperty("--empty", Math.round(100 * (1 - n)) + "%");
  el.classList.toggle("over", a >= 1);
}
