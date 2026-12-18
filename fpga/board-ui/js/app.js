// SPDX-License-Identifier: MIT
// Page initialization and navigation events.
"use strict";
for (const b of document.querySelectorAll("nav button"))
  b.onclick = () => view(b.dataset.tab);
$("base").onclick = () => {
  ddr = false;
  draw();
  view("allocation");
};
$("ram").onclick = () => {
  ddr = true;
  draw();
  view("allocation");
};
$("seeSignals").onclick = () => showPorts("");
$("subtitle").textContent =
  B.part + "   ·   Six I/O banks   ·   Internal contract v" + S.version;
$("tested").textContent =
  D.ports +
  " named ports across " +
  D.bits +
  " bits. Icarus passed " +
  D.benches +
  " benches in revision " +
  D.tested_revision +
  ". The map covers the FPGA core boundary. Hardware timing remains open.";
$("timing").textContent =
  "The first routed core missed its 8 ns target by " +
  Math.abs(D.original_setup) +
  " ns. The 125 MHz target still requires a passing route and a full review of external timing.";
const repo =
  "https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/main/fpga/";
for (const [name, path] of [
  ["Contract JSON", "contracts/betty-system-v0.1.json"],
  ["Board study", "docs/PHASE-9-RESULTS.md"],
  ["Register map", "docs/INTEGRATION-INTERFACE.md"],
  ["Validation", "docs/FPGA-VALIDATION-REPORT.md"],
]) {
  const a = document.createElement("a");
  a.href = repo + path;
  a.textContent = name + " ↗";
  a.target = "_blank";
  a.rel = "noopener";
  $("links").append(a);
}
draw();
filter();
