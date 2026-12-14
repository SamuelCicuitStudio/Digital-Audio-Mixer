// SPDX-License-Identifier: MIT
"use strict";
// Only the editor owns an observer. Never capture audio when opening a scene.
const spectrum = {
  mode: "demo",
  post: false,
  frozen: false,
  frame: null,
  owner: "",
  serial: 0,
  last: 0,
};
function observerKey() {
  return ui.page === "Mixer" && ui.inspect && ui.tab === "EQ"
    ? editingMaster()
      ? "main"
      : String(selected().id)
    : "";
}
function stopObserver() {
  ++spectrum.serial;
  spectrum.stream?.getTracks().forEach((t) => t.stop());
  spectrum.audio?.close().catch(() => {});
  Object.assign(spectrum, {
    stream: null,
    audio: null,
    analyser: null,
    frame: null,
    frozen: false,
    last: 0,
  });
  if (["mic", "waiting", "player"].includes(spectrum.mode)) spectrum.mode = "demo";
}
function syncSpectrum() {
  const key = observerKey();
  if (key !== spectrum.owner) {
    stopObserver();
    spectrum.owner = key;
  }
}
function leaveObserver() {
  stopObserver();
  if ($("graph")) refreshInspector();
}
window.addEventListener("pagehide", leaveObserver);
document.addEventListener("visibilitychange", () => {
  if (document.hidden) leaveObserver();
});
async function changeSpectrum(mode) {
  stopObserver();
  spectrum.mode = mode;
  if (mode === "player" && deck.analyser) {
    spectrum.analyser = deck.analyser;
    spectrum.bins = deck.bins;
  }
  if (mode !== "mic") {
    refreshInspector();
    return;
  }
  const serial = spectrum.serial;
  spectrum.mode = "waiting";
  refreshInspector();
  try {
    // Start only from a user selection. No recorder, network or speaker path.
    const audio = (spectrum.audio = new AudioContext());
    await audio.resume();
    if (serial !== spectrum.serial) return;
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, autoGainControl: false, noiseSuppression: false },
    });
    if (serial !== spectrum.serial) {
      stream.getTracks().forEach((t) => t.stop());
      return;
    }
    spectrum.stream = stream;
    const node = audio.createAnalyser();
    node.fftSize = audio.sampleRate > 60000 ? 16384 : 8192;
    node.smoothingTimeConstant = 0.62;
    audio.createMediaStreamSource(stream).connect(node);
    spectrum.bins = new Float32Array(node.frequencyBinCount);
    spectrum.analyser = node;
    spectrum.mode = "mic";
    stream.getAudioTracks()[0].onended = () => {
      if (serial === spectrum.serial) leaveObserver();
    };
    refreshInspector();
  } catch {
    if (serial !== spectrum.serial) return;
    leaveObserver();
    notify("Local mic unavailable · Showing demo spectrum");
  }
}
function spectrumControls() {
  const list = [
    ["off", "RTA off"],
    ["demo", "RTA · Demo"],
    ["mic", "Local mic"],
  ];
  if (editingMaster() && deck.analyser && deck.url) list.push(["player", "Player"]);
  if (spectrum.mode === "waiting") list.push(["waiting", "Waiting…"]);
  return `<div class="rta-tools">
 <select id="spectrumSource" aria-label="Spectrum source" title="Local mic uses this device only. Leave EQ to stop.">${opts(list, spectrum.mode)}</select>
 ${
   spectrum.mode === "off"
     ? ""
     : `<button data-op="spectrumTap" ${pressed(spectrum.post)} title="Show the source or estimate the result of this EQ" aria-label="Post-EQ estimate">${spectrum.post ? "Post*" : "Pre"}</button>
 ${tool("freezeSpectrum", spectrum.frozen ? "Resume spectrum" : "Freeze spectrum", spectrum.frozen ? "play" : "pause", pressed(spectrum.frozen), 15)}
 <output id="rtaPeak" aria-label="Peak frequency"></output>`
 }</div>`;
}
function spectrumLayer() {
  if (spectrum.mode === "off") return "";
  const { left, top, dx, dy, small } = graphBox();
  const ticks = small ? [0, -48, -96] : [0, -24, -48, -72, -96];
  return `<g id="rta" pointer-events="none" aria-label="Spectrum · dBFS">
 <defs><linearGradient id="energy" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#5bd7ff" stop-opacity=".46"/><stop offset="1" stop-color="#388fd5" stop-opacity=".07"/></linearGradient></defs>
 <path id="rtaArea" fill="url(#energy)"/><path id="rtaLine" fill="none" stroke="#6acaff" stroke-width="1.35"/>
 ${ticks.map((v) => `<text x="${left + dx + 5}" y="${top - (v * dy) / 96 + 4}">${v}</text>`).join("")}
 <text x="${left + dx + 3}" y="${top + dy * (small ? 0.75 : 0.625)}">dBFS</text>
 </g>`;
}
// Show the strongest FFT bin in each log interval. Intervals narrower
// than a bin repeat the nearest actual value, without inventing detail.
function readBins(bins, rate, fftSize) {
  const step = rate / fftSize;
  const levels = [];
  let maximum = -Infinity,
    peak = 0;
  const n = 192;
  for (let j = 0; j <= n; j++) {
    const frequency = 20 * 1000 ** (j / n);
    const a = Math.max(1, Math.round((frequency * 1000 ** (-0.5 / n)) / step));
    const end = Math.min(
      bins.length,
      Math.max(a + 1, Math.round((frequency * 1000 ** (0.5 / n)) / step)),
    );
    let loudest = -Infinity;
    for (let k = a; k < end; k++) {
      if (k * step < 20 || k * step > 20000) continue;
      loudest = Math.max(loudest, bins[k]);
      if (bins[k] > maximum) {
        maximum = bins[k];
        peak = k * step;
      }
    }
    levels.push([frequency, Math.max(-120, loudest)]);
  }
  return { levels, peak: maximum > -96 ? peak : 0 };
}
function demoSpectrum(t) {
  const c = selected(),
    levels = [];
  let peak = 0,
    maximum = -Infinity;
  const base = c.i === -1 ? 95 : [194, 110, 261, 65, 53, 235, 245, 680, 147, 220, 165, 320][c.i];
  for (let j = 0; j <= 192; j++) {
    const f = 20 * 1000 ** (j / 192);
    const movement = t * 0.003 + ui.unit + c.i * 0.9;
    let v =
      -74 +
      6 * Math.sin(j * 0.31 + movement) +
      4 * Math.cos(j * 1.62 + movement * 1.5) +
      5 * Math.sin(j * 4.52 + movement * 2);
    for (let n = 1; n <= 16; n++) {
      const distance = Math.log2(f / (base * n * (1 + 0.006 * Math.sin(movement))));
      v = Math.max(
        v,
        -19 -
          16 * Math.log10(n) +
          6 * Math.sin(movement + n * 2) -
          Math.min(85, Math.abs(distance) * (220 + 12 * n)),
      );
    }
    v = Math.max(
      v,
      -61 +
        8 * Math.sin(j * 0.74 + movement) +
        5 * Math.sin(movement * 2) -
        Math.abs(Math.log2(f / 6200)) * 12,
    );
    if (v > maximum) {
      maximum = v;
      peak = f;
    }
    levels.push([f, v]);
  }
  return { levels, peak };
}
function paintSpectrum(t, force = false) {
  if (!$("rta") || spectrum.mode === "waiting") return;
  const frozen = spectrum.frozen || (spectrum.mode === "demo" && ui.paused);
  if (!force && (t - spectrum.last < 50 || frozen)) return;
  if (!frozen || !spectrum.frame) {
    if (spectrum.mode === "mic" || spectrum.mode === "player") {
      const { analyser, bins } = spectrum;
      analyser.getFloatFrequencyData(bins);
      spectrum.frame = readBins(bins, analyser.context.sampleRate, analyser.fftSize);
    } else spectrum.frame = demoSpectrum(t);
    spectrum.last = t;
  }
  const { left, top, dx, dy } = graphBox(),
    { levels, peak } = spectrum.frame;
  const fs = spectrum.post ? filters(selected()) : [];
  let high = -96,
    frequency = 0;
  const d = levels
    .map(([f, v], i) => {
      const y = v + response(fs, f);
      if (y > high) {
        high = y;
        frequency = f;
      }
      return (
        (i ? "L" : "M") +
        (left + dx * xHz(f)).toFixed(1) +
        " " +
        (top + dy * clamp(-y / 96, 0, 1)).toFixed(1)
      );
    })
    .join("");
  $("rtaLine").setAttribute("d", d);
  $("rtaArea").setAttribute("d", d + "L" + (left + dx) + " " + (top + dy) + "H" + left + "Z");
  const p = spectrum.post ? frequency : peak;
  $("rtaPeak").textContent = p ? hz(p) + " Hz" : "—";
}
function spectrumLoop(t) {
  requestAnimationFrame(spectrumLoop);
  if (!document.hidden && $("rta")) paintSpectrum(t);
  if (!document.hidden && $("playBars") && !deck.audio.paused) paintPlayer(t);
}
