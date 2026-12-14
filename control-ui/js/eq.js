// SPDX-License-Identifier: MIT
"use strict";
const xHz = (f) => Math.log10(f / 20) / 3,
  freqAt = (t) => Math.round(20 * 1000 ** clamp(t, 0, 1));
const points = [
  "#52e4c7",
  "#74bbff",
  "#b496ff",
  "#ffb866",
  "#ff8197",
  "#e5d665",
  "#8ad898",
  "#ed95fb",
];
// Double-precision design preview. No live coefficients are generated here.
function biquad(kind, freq, gain = 0, q = Math.SQRT1_2) {
  const w = (2 * Math.PI * freq) / (state.rate * 1000),
    c = Math.cos(w),
    s = Math.sin(w) / (2 * q),
    a = 10 ** (gain / 40);
  if (kind === "hp") return [(1 + c) / 2, -1 - c, (1 + c) / 2, 1 + s, -2 * c, 1 - s];
  if (kind === "lp") return [(1 - c) / 2, 1 - c, (1 - c) / 2, 1 + s, -2 * c, 1 - s];
  return [1 + s * a, -2 * c, 1 - s * a, 1 + s / a, -2 * c, 1 - s / a];
}
function filters(c) {
  if (!c.eq || c.bypass) return [];
  const r = c.bands.filter((b) => b.on).map((b) => biquad("bell", b.freq, b.gain, b.q));
  if (c.hp) r.push(biquad("hp", c.low));
  if (c.lp) r.push(biquad("lp", c.high));
  return r;
}
function response(fs, freq) {
  const w = (2 * Math.PI * freq) / (state.rate * 1000),
    cs = Math.cos(w),
    sn = Math.sin(w);
  let power = 1;
  for (const [a, b, c, d, e, f] of fs)
    power *=
      (((a + c) * cs + b) ** 2 + ((a - c) * sn) ** 2) /
      (((d + f) * cs + e) ** 2 + ((d - f) * sn) ** 2);
  return 10 * Math.log10(Math.max(1e-10, power));
}
function pathFor(c, width, height, n, ox = 0, oy = 0) {
  const fs = filters(c);
  return Array.from({ length: n + 1 }, (_, i) => {
    const gain = clamp(response(fs, 20 * 1000 ** (i / n)), -18, 18);
    return (
      (i ? "L" : "M") +
      (ox + (i * width) / n).toFixed(2) +
      " " +
      (oy + height * (0.5 - gain / 36)).toFixed(2)
    );
  }).join("");
}
function tinyEQ(c) {
  const d = pathFor(c, 96, 30, 60);
  return `<path d="M0 15H96" stroke="#667789" stroke-dasharray="2 3"/><path d="${d} L96 30H0Z" fill="currentColor" opacity=".10"/><path d="${d}" fill="none" stroke="currentColor" stroke-width="1.65"/>`;
}
function graphBox() {
  const r = $("graph").getBoundingClientRect();
  const w = Math.max(255, r.width - 2),
    h = Math.max(115, r.height - 2),
    small = w < 540 || h < 245;
  const left = small ? 28 : 44,
    top = small ? 15 : 23;
  return {
    w,
    h,
    left,
    top,
    dx: w - left - (spectrum.mode === "off" ? (small ? 20 : 30) : small ? 34 : 52),
    dy: h - top - (small ? 23 : 38),
    small,
  };
}
function graph(c) {
  const { w, h, left, top, dx, dy, small } = graphBox();
  $("graph").setAttribute("viewBox", `0 0 ${w} ${h}`);
  const x = (f) => left + dx * xHz(f),
    y = (g) => top + dy * (0.5 - g / 36);
  const radius = small ? 11 : 16;
  const d = pathFor(c, dx, dy, Math.round(dx), left, top);
  const grid = [
    20, 30, 40, 50, 60, 70, 80, 90, 100, 150, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1500,
    2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000, 15000, 20000,
  ];
  const majors =
    w < 400
      ? [20, 50, 100, 300, 1000, 3000, 10000, 20000]
      : [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000];
  const b = c.bands[ui.point],
    selectedPath =
      b && b.on && c.eq && !c.bypass
        ? pathFor({ ...c, hp: false, lp: false, bands: [b] }, dx, dy, Math.round(dx), left, top)
        : "";
  const sections = c.bands.map(
    (
      b,
      i,
    ) => `<g data-node="${i}" transform="translate(${x(b.freq)} ${y(b.gain)})" opacity="${b.on && c.eq && !c.bypass ? 1 : 0.56}">
 <circle r="${radius + 9}" fill="transparent"/>${ui.point === i ? `<circle r="${radius + 4}" stroke="${points[i]}" stroke-width="1.8" fill="none"/>` : ""}
 <circle r="${radius}" fill="${points[i]}"/><text text-anchor="middle" y="${small ? 4 : 5}" class="dotnum">${i + 1}</text></g>`,
  );
  if (b) sections.push(...sections.splice(ui.point, 1));
  return `<defs><linearGradient id="wash" x1="0" y1="0" x2="0" y2="1"><stop stop-color="var(--accent)" stop-opacity=".27"/><stop offset="1" stop-color="var(--accent)" stop-opacity=".01"/></linearGradient></defs>
 ${spectrumLayer()}
 ${grid.map((f) => `<path d="M${x(f)} ${top}v${dy}" stroke="${majors.includes(f) ? "#32404b" : "#202b34"}"/>`).join("")}
 ${majors.map((f) => `<text x="${x(f)}" y="${h - (small ? 6 : 11)}" text-anchor="middle">${hz(f)}</text>`).join("")}
 ${[18, 12, 6, 0, -6, -12, -18].map((g) => `<path d="M${left} ${y(g)}h${dx}" stroke="${g ? "#2d3842" : "#657786"}" /><text x="${left - 6}" text-anchor="end" y="${y(g) + 4}">${g > 0 ? "+" + g : g}</text>`).join("")}
 <path d="${d}L${left + dx} ${top + dy}H${left}Z" fill="url(#wash)"/>
 ${selectedPath ? `<path d="${selectedPath}" opacity=".78" stroke="${points[ui.point]}" stroke-width="1.5" stroke-dasharray="5 5" fill="none"/>` : ""}
 <path d="${d}" stroke="var(--accent)" stroke-width="${small ? 2.3 : 3}" fill="none"/>${sections.join("")}`;
}
function equalizer(c) {
  const b = c.bands[ui.point];
  return `<section class="plot-pane">
 <div class="eq-title"><strong>Parametric EQ</strong><span class="muted small">${c.bands.length} / ${eqCapacity(c)}</span><div class="spacer"></div>${spectrumControls()}${tool("eqReset", "Reset equalizer", "reset")}${power("eq", "Equalizer", c.eq)}</div>
 <svg id="graph" role="application" aria-label="Frequency response. Drag a point or use the sliders." preserveAspectRatio="none"></svg>
 <div class="pointbar" style="grid-template-columns:repeat(${Math.max(1, eqCapacity(c))},1fr)">${points
   .slice(0, eqCapacity(c))
   .map(
     (color, i) =>
       `<button style="--point:${color}" data-op="point" data-val="${i}" ${pressed(i === ui.point && !!b)} class="${i < c.bands.length ? "has" : ""}" aria-label="${i < c.bands.length ? "Band " + (i + 1) : "Add band " + (i + 1)}" ${i > c.bands.length ? "disabled" : ""}>${i < c.bands.length ? i + 1 : i === c.bands.length ? "+" : "·"}</button>`,
   )
   .join("")}</div>
 </section>
 <section class="parameters">
 ${
   b
     ? `<div class="row band-head"><strong style="color:${points[ui.point]}">Band ${ui.point + 1}</strong><span class="small muted">Bell</span><div class="spacer"></div>${tool("deleteBand", "Remove band", "trash")}${power("on", "Selected band", b.on)}</div>
 <div class="knobs" style="--accent:${points[ui.point]}">${control("freq", "Frequency", b.freq, 20, 20000, 1, "Hz", true)}${control("gain", "Gain", b.gain, -15, 15, 0.1, "dB")}${control("q", "Q", b.q, 0.3, 12, 0.05, "")}</div>`
     : `<button class="wide" data-op="point" data-val="0">Add first EQ band</button>`
 }
 <div class="cuts">${["hp", "lp"].map((key, i) => `<div><div class="row"><b>${i ? "High cut" : "Low cut"}</b>${power(key, i ? "High cut" : "Low cut", c[key])}</div>${control(i ? "high" : "low", "", c[i ? "high" : "low"], 20, 20000, 1, "Hz", true)}</div>`).join("")}</div>
 <p class="hint">Drag a point to shape the sound. Tap empty space to add a band. The dashed curve shows the selected band.</p></section>`;
}
function refreshEQ() {
  const c = selected();
  if ($("graph")) {
    $("graph").innerHTML = graph(c);
    paintSpectrum(performance.now(), true);
  }
  if ($("mini" + (c.id ?? -1))) $("mini" + (c.id ?? -1)).innerHTML = tinyEQ(c);
}
function placeBand(e, start) {
  const rect = $("graph").getBoundingClientRect();
  const { left, top, dx, dy } = graphBox();
  const x = (e.clientX - rect.left - left - 1) / dx;
  const y = (e.clientY - rect.top - top - 1) / dy;
  const c = selected(),
    g = Math.round(clamp(18 - 36 * y, -15, 15) * 10) / 10;
  if (start) {
    const node = e.target.closest("[data-node]");
    if (!node && (x < 0 || x > 1 || y < 0 || y > 1 || c.bands.length >= eqCapacity(c))) {
      if (c.bands.length >= eqCapacity(c))
        notify("All available points are in use. Select one to edit it.");
      return false;
    }
    remember();
    if (node) ui.point = Number(node.dataset.node);
    else {
      ui.point = c.bands.length;
      c.bands.push({ freq: freqAt(x), gain: g, q: 1, on: true });
    }
    refreshInspector();
    refreshEQ();
    return true;
  }
  const b = c.bands[ui.point];
  b.freq = freqAt(x);
  b.gain = g;
  refreshEQ();
  syncControls();
}
