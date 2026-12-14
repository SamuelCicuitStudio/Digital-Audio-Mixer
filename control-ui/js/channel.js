// SPDX-License-Identifier: MIT
"use strict";
const power = (key, name, on) =>
  `<button class="power icon" title="${esc(name)}" aria-label="${esc(name)}" data-op="toggle" data-prop="${key}" ${pressed(on)}>${icon("power", 16)}</button>`;
const bandKey = (k) => ["on", "freq", "gain", "q"].includes(k);
const owner = (k) => (bandKey(k) ? selected().bands[ui.point] : selected());
const displayValue = (x, unit) =>
  unit === "Hz"
    ? hz(x) + " Hz"
    : unit === ":1"
      ? x + ":1"
      : unit === "dB"
        ? db(x) + " dB"
        : x + (unit ? " " + unit : "");
function control(k, label, value, min, max, step, unit, log = false) {
  const text = label || { low: "Low cut", high: "High cut" }[k] || k;
  return `<label class="param ${label ? "" : "compact"}"><span>${label}</span><output>${displayValue(value, unit)}</output>
 <input type="range" data-param="${k}" data-unit="${unit}" aria-label="${esc(text)}" ${log ? 'data-log="1"' : ""} min="${log ? 0 : min}" max="${log ? 1000 : max}" step="${log ? 1 : step}" value="${log ? Math.round(1000 * xHz(value)) : value}"></label>`;
}
function syncControls() {
  document.querySelectorAll("[data-param]").forEach((el) => {
    const k = el.dataset.param,
      v = owner(k)[k];
    el.value = el.dataset.log ? Math.round(xHz(v) * 1000) : v;
    const out = displayValue(v, el.dataset.unit);
    el.closest("label").querySelector("output").textContent = out;
    el.setAttribute("aria-valuetext", out);
    paintRange(el);
  });
}
function inputPane(c) {
  const mic = c.source === "Mic XLR";
  return `<section class="parameters input-primary"><div class="row"><strong>Input setup</strong><div class="spacer"></div><button data-op="patchThis">${icon("Patch", 15)} FLEX ${num(c.i)}</button></div>
 <label class="field">Channel name<input maxlength="18" id="inputName" value="${esc(c.name)}"></label>
 <div class="row palette">${colors.map((x, i) => `<button aria-label="Channel color ${i + 1}" data-op="color" style="--swatch:${x}" data-val="${x}" ${pressed(c.color === x)}>${c.color === x ? icon("check", 14) : ""}</button>`).join("")}</div>
 <div class="block"><div class="row"><b>Source</b><div class="spacer"></div><select aria-label="Analog source" id="source">${opts(
   ["Mic XLR", "Line XLR", "Line TRS"].map((s) => [s, s]),
   c.source,
 )}</select></div>
 <div class="two">${control("preamp", "Preamp gain", c.preamp, 0, 60, 1, "dB")}${control("trim", "Digital trim", c.trim, -48, 12, 0.5, "dB")}</div>
 <div class="row spread"><button class="phantom" data-op="phantom" ${pressed(c.phantom)} ${allowPhantom(c) ? "" : "disabled"}>48 V</button>${switcher("polarity", "Ø Invert", c.polarity)}${switcher("dc", "DC block", c.dc)}</div>
 <p class="hint">${allowPhantom(c) ? "Phantom is simulated. Changes mute this channel." : "48 V is unavailable for this source or profile."} Preamp range is provisional.</p></div>
 </section><section class="parameters input-options"><strong>Signal path</strong><div class="row spread">${switcher("bypass", "Strip bypass", c.bypass)}${switcher("toMain", "To Main L/R", c.toMain)}${switcher("raw", "Raw tap", c.raw)}</div>
 <label class="row between">Control group<select id="dca" aria-label="Control group">${opts(
   [
     [0, "Independent"],
     [1, "DCA 1"],
     [2, "DCA 2"],
   ],
   c.group,
 )}</select></label>
 <p class="hint">Groups move levels and mute together. Each channel keeps its own EQ and detector.</p>
 <button data-op="copy" class="wide">${icon("copy")} Copy processing</button>${ui.clipboard ? '<button data-op="paste" class="wide">Paste processing here</button>' : ""}</section>`;
}
const processors = {
  Compressor: [
    "comp",
    [
      ["threshold", "Threshold", -60, 0, 1, "dB"],
      ["ratio", "Ratio", 1, 20, 0.5, ":1"],
      ["knee", "Knee", 0, 18, 1, "dB"],
    ],
  ],
  Gate: [
    "gate",
    [
      ["open", "Open", -78, 0, 1, "dB"],
      ["close", "Close", -80, 0, 1, "dB"],
      ["gateHold", "Gate hold", 0, 1000, 5, "ms"],
    ],
  ],
  Expander: [
    "expand",
    [
      ["expThreshold", "Threshold", -80, 0, 1, "dB"],
      ["expRatio", "Ratio", 1, 8, 0.25, ":1"],
    ],
  ],
  "De-esser": [
    "ess",
    [
      ["essFreq", "Detector", 1000, 15000, 50, "Hz"],
      ["essAmount", "Reduction", 0, 24, 0.5, "dB"],
    ],
  ],
  Limiter: ["limit", [["ceiling", "Ceiling", -24, 0, 0.5, "dB"]]],
  "Auto level": [
    "auto",
    [
      ["target", "Target", -36, 0, 1, "dB"],
      ["floor", "Noise floor", -80, -20, 1, "dB"],
      ["speed", "Speed", 1, 100, 1, "%"],
      ["cap", "Gain cap", 0, 12, 0.5, "dB"],
    ],
  ],
};
const timing = [
  ["attack", "Attack", 1, 200, 1, "ms"],
  ["hold", "Hold", 0, 500, 1, "ms"],
  ["release", "Release", 10, 1500, 5, "ms"],
];
function transfer(c, x) {
  if (c.bypass) return x;
  let y = x;
  if (c.expand && x < c.expThreshold) y += (c.expRatio - 1) * (x - c.expThreshold);
  if (c.comp) {
    const d = x - c.threshold,
      h = c.knee / 2;
    y -= (1 - 1 / c.ratio) * (d >= h ? d : d <= -h ? 0 : (d + h) ** 2 / (4 * h));
  }
  if (c.gate && x < c.close) y = -90;
  if (c.limit) y = Math.min(y, c.ceiling);
  return y;
}
function curve(c) {
  const svg = $("curve"),
    r = svg.getBoundingClientRect(),
    w = Math.max(260, r.width - 2),
    h = Math.max(100, r.height - 2);
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  const a = 34,
    b = w - 21,
    top = 15,
    base = h - 26;
  const x = (v) => a + ((b - a) * (v + 72)) / 72,
    y = (v) => base - ((base - top) * (clamp(v, -72, 0) + 72)) / 72;
  const ess = ui.dyn === "De-esser",
    auto = ui.dyn === "Auto level";
  const markers = {
    Compressor: "threshold",
    Gate: "open",
    Expander: "expThreshold",
    Limiter: "ceiling",
    "Auto level": "target",
    "De-esser": "essFreq",
  };
  const key = markers[ui.dyn];
  const lineX = ess ? a + xHz(c.essFreq) * (b - a) : x(c[key]);
  const input = ess ? [20, 100, 500, 2000, 5000, 20000] : [-72, -60, -48, -36, -24, -12, 0];
  const coords = input.map((v) => [ess ? a + xHz(v) * (b - a) : x(v), ess ? hz(v) : v]);
  const d = Array.from({ length: 300 }, (_, i) => {
    const v = -72 + (72 * i) / 299;
    const out = ess
      ? -c.essAmount * Math.exp(-0.5 * ((x(v) - lineX) / ((b - a) * 0.065)) ** 2) * 2
      : auto && c.auto !== "Off" && v > c.floor
        ? Math.min(c.target, v + c.cap)
        : auto
          ? v
          : transfer(c, v);
    return `${i ? "L" : "M"}${x(v)} ${y(out)}`;
  }).join("");
  return `${coords.map(([px, label]) => `<path stroke="#2b343e" d="M${px} ${top}V${base}"/><text x="${px}" y="${h - 7}" text-anchor="middle">${label}</text>`).join("")}
 ${[-72, -60, -48, -36, -24, -12, 0].map((v) => `<text x="25" text-anchor="end" y="${y(v) + 4}">${ess ? v / 2 : v}</text><path d="M${a} ${y(v)}H${b}" stroke="#29343f"/>`).join("")}
 ${ess ? "" : `<path d="M${a} ${base}L${b} ${top}" stroke="#80919d" stroke-dasharray="5 5"/>`}
 <path d="${d}" fill="none" stroke="var(--accent)" stroke-width="3"/>
 <path d="M${lineX} ${top}V${base}" stroke="#ffba70" stroke-width="2" stroke-dasharray="5 4"/>
 <circle cx="${lineX}" cy="${(base + top) / 2}" r="10" fill="#ffba70"/><path d="M${lineX - 5} ${(base + top) / 2}h10" stroke="#25190c" stroke-width="2"/>`;
}
function shapeAt(e) {
  const r = $("curve").getBoundingClientRect(),
    t = clamp((e.clientX - r.left - 35) / (r.width - 57), 0, 1);
  const [k, , min, max, step] = processors[ui.dyn][1][0],
    c = selected();
  c[k] = clamp(
    Math.round((ui.dyn === "De-esser" ? freqAt(t) : -72 + 72 * t) / step) * step,
    min,
    max,
  );
  if (k === "open") c.close = Math.min(c.close, c.open);
  syncControls();
  $("curve").innerHTML = curve(c);
}
function dynamics(c) {
  const [key, defs] = processors[ui.dyn];
  const controls = (rows) =>
    rows.map(([k, t, a, b, s, u]) => control(k, t, c[k], a, b, s, u)).join("");
  return `<section class="plot-pane"><div class="row"><strong>${ui.dyn}</strong><div class="spacer"></div>${
    key === "comp"
      ? choices(
          "detect",
          [
            ["RMS", "RMS"],
            ["Peak", "Peak"],
          ],
          c.detect,
        )
      : ""
  }${
    key === "auto"
      ? choices(
          "auto",
          ["Off", "AGC", "ALC"].map((x) => [x, x]),
          c.auto,
        )
      : power(key, ui.dyn, c[key])
  }</div>
 <svg id="curve" preserveAspectRatio="none" role="img" aria-label="Illustrative dynamics response"></svg>
 <div class="effects">${Object.entries(processors)
   .map(
     ([title, [prop]]) =>
       `<button data-op="processor" data-val="${title}" ${pressed(ui.dyn === title)}><i class="${(prop === "auto" ? c.auto !== "Off" : c[prop]) ? "lit" : ""}"></i>${title}</button>`,
   )
   .join("")}</div></section>
 <section class="parameters"><div class="knobs">${controls(defs)}</div>
 <b>Shared gain timing</b>
 <div class="knobs timing">${controls(timing)}</div>
 <p class="hint">${key === "ess" ? "Frequency vs. detector weighting. Reduction applies to the whole channel." : key === "auto" ? "Illustrative level target. AGC uses RMS and ALC uses peaks." : "Static input / output in dBFS. Gate, expansion, compression and limiter share this curve."} Drag the orange line to adjust ${defs[0][1].toLowerCase()}.</p></section>`;
}
function sends(c) {
  const size = matchMedia(
    "(orientation:landscape) and (max-height:450px), (orientation:landscape) and (max-width:980px)",
  ).matches
    ? 4
    : 6;
  const start = Math.min(ui.sendPage, Math.max(0, Math.ceil(outs().length / size) - 1)) * size;
  return `<div class="row send-title"><strong>Bus sends</strong><div class="spacer"></div>${
    outs().length > size
      ? `<select id="sendBank" aria-label="Monitor range">${opts(
          Array.from({ length: Math.ceil(outs().length / size) }, (_, i) => [
            i,
            i * size + 1 + "–" + Math.min(outs().length, i * size + size),
          ]),
          start / size,
        )}</select>`
      : ""
  }${switcher("toMain", "Main L/R", c.toMain)}</div>
 <p class="hint">Set each wired monitor mix independently. Pre-fader sends ignore the channel fader. Channel mute silences both taps.</p>
 ${
   outs()
     .slice(start, start + size)
     .map((o) => {
       const s = c.sends[o.id];
       return `<div class="send" style="--send:${o.color}"><div class="row"><b>${slotLabel(o)} · ${esc(o.auxName)}</b><div class="spacer"></div>
 <button data-op="sendPre" data-val="${o.id}" ${pressed(s.pre)}>${s.pre ? "Pre" : "Post"}</button><button data-op="sendRaw" ${crosses(c, o.id) ? "disabled" : ""} data-val="${o.id}" ${pressed(s.raw)}>${s.raw ? "Raw" : "Strip"}</button></div>
 <label class="row"><input type="range" aria-label="Send to ${esc(o.auxName)}" min="-80" max="10" step=".5" value="${s.level}" data-send="${o.id}"><output>${db(s.level)} dB</output></label></div>`;
     })
     .join("") || '<p class="hint">Set a FLEX port to output to add a wired monitor send.</p>'
 }
 <button class="wide" data-op="goto" data-val="Routing">Open AUX mixes ${icon("next", 16)}</button>`;
}
function inspector() {
  const c = selected();
  return `<header class="editor-top">
 <button class="back" data-op="hide" aria-label="Back to mixer">${icon("Mixer", 20)} <span>Mixer</span></button>
 ${
   editingMaster()
     ? `<div class="main-title"><b>B${num(state.mainUnit)} · Main L/R</b><small>Stereo FX preview</small></div>`
     : `<div class="channel-head row">${tool("previous", "Previous input", "prev")}
 <button class="rename" data-op="rename" title="Rename channel"><span class="channel-number">${slotLabel(c)}</span><b>${esc(c.name)}</b>${icon("edit", 15)}</button>
 ${tool("next", "Next input", "next")}</div>`
 }
 <div class="tabs">${(editingMaster() ? ["EQ", "Dynamics"] : ["Input", "EQ", "Dynamics", "Sends"]).map((t) => `<button data-op="tab" data-val="${t}" ${pressed(ui.tab === t)}>${t}</button>`).join("")}</div>
 <div class="editor-actions">${state.mute ? '<span class="editor-alert">ALL MUTED</span>' : ""}${tool("undo", "Undo", "undo", histories.length ? "" : "disabled")}${tool("redo", "Redo", "redo", future.length ? "" : "disabled")}
 <button data-op="presets" aria-label="Presets">${icon("Scenes", 17)}<span>Presets</span></button>
 <button class="mute" data-op="mute" data-val="${c.id ?? -1}" ${pressed(editingMaster() ? c.outMute : c.mute)}>MUTE</button></div></header>
 <div class="detail view-${ui.tab}" id="body">${{ Input: inputPane, EQ: equalizer, Dynamics: dynamics, Sends: sends }[ui.tab](c)}</div>
 <div class="editor-footer"><span class="demo-dot">DEMO</span> ${unitName(editingMaster() ? state.mainUnit : c.box)} · ${editingMaster() ? "Main L/R · Shared settings · Proposed output processing" : `FLEX ${num(c.i)} · ${esc(c.source)} ${c.phantom ? "· 48 V" : ""}`}<div class="spacer"></div>${c.bypass ? "Bypassed" : ""}${state.mute ? "All muted" : ""} &nbsp; ${state.rate} kHz</div>`;
}
function refreshInspector() {
  const panel = $("inspector");
  if (!panel) return;
  syncSpectrum();
  const pos = $("body")?.scrollTop || 0;
  panel.innerHTML = inspector();
  panel.style.setProperty("--accent", selected().color);
  if ($("body")) $("body").scrollTop = pos;
  paintRanges();
  resizePlots();
  updateHistory();
}
