// SPDX-License-Identifier: MIT
// Shared DOM helpers, review data and navigation state.
"use strict";

const $ = (id) => document.getElementById(id);
const D = window.BettyData,
  S = D.spec,
  B = D.board;
const groups = Object.fromEntries(S.groups.map((g) => [g.id, g]));
const all = S.groups.flatMap((g) => g.ports.map((p) => ({ ...p, group: g })));
const descriptions = {
  16: ["Audio & control", "#5ce4c0"],
  15: ["NETWORK · LINK A", "#87caff"],
  13: ["LINK B · Control", "#c5a1ff"],
  14: ["Boot & debug", "#ffc174"],
  35: ["DDR data", "#85d7f7"],
  34: ["DDR control", "#85d7f7"],
};
const layout = ["16", "14", "15", "35", "13", "34"];
const count = (a) => a.reduce((t, x) => t + x, 0);
const pressed = (el, v) => el.setAttribute("aria-pressed", String(v));
const optional = (k) => k === "34" || k === "35";
let ddr = false,
  selected = "16",
  feature = "audio",
  list = [];
const profile = () => layout.filter((k) => ddr || !optional(k));
const bankTitle = (k) => "Bank " + k;
function view(key) {
  for (const b of document.querySelectorAll("nav button")) {
    pressed(b, b.dataset.tab === key);
    $(b.dataset.tab).hidden = b.dataset.tab !== key;
  }
}
function stat(label, value, sub, style = "") {
  return (
    '<div class="stat"><div class="eyebrow">' +
    label +
    '</div><div class="num ' +
    style +
    '">' +
    value +
    "</div><p>" +
    sub +
    "</p></div>"
  );
}
