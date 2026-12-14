// SPDX-License-Identifier: MIT
// Bank allocation, memory profiles and feature selection.
"use strict";
function draw(focus = false) {
  pressed($("base"), !ddr);
  pressed($("ram"), ddr);
  const held = count(profile().map((k) => B.banks[k].paired_clock_guards));
  const used = count(profile().map((k) => B.banks[k].pads));
  const cap = count(layout.map((k) => B.banks[k].available));
  $("stats").innerHTML =
    stat(
      "Board reservation",
      used + " <span>/ " + cap + "</span>",
      ddr ? "Includes 56 DDR positions" : "DDR excluded",
      "teal",
    ) +
    stat("Clock mates", held, "Held for single-ended clocks") +
    stat("Unreserved", cap - used - held, "Subject to bank restrictions") +
    stat(
      "Prototype I/O",
      D.bits + " <span>bits</span>",
      D.ports + " ports in the RTL",
    );
  $("map").innerHTML =
    '<div class="core"><div id="silicon"></div><b>Artix-7</b><span class="small">XC7A200T</span><span class="eyebrow">FBG484</span></div>';
  $("silicon").append($("logo").firstElementChild.cloneNode(true));
  layout.forEach((k, i) => {
    const bank = B.banks[k],
      off = optional(k) && !ddr;
    const n = off ? 0 : bank.pads,
      guard = off ? 0 : bank.paired_clock_guards;
    const box = document.createElement("button");
    box.id = "bank" + k;
    box.className = "bank" + (i % 2 ? " right" : "") + (off ? " off" : "");
    box.style.setProperty("--c", descriptions[k][1]);
    box.style.gridColumn = i % 2 ? "3" : "1";
    box.style.gridRow = 1 + Math.floor(i / 2);
    pressed(box, k === selected);
    box.innerHTML =
      '<span class="row"><b>' +
      bankTitle(k) +
      '</b><span class="small">' +
      n +
      " / " +
      bank.available +
      '</span></span><span class="desc">' +
      descriptions[k][0] +
      (off ? " · off" : "") +
      '</span><span class="track"><i style="width:' +
      (100 * n) / bank.available +
      '%"></i><i class="guard" style="width:' +
      (100 * guard) / bank.available +
      '%"></i></span>';
    box.onclick = () => {
      selected = k;
      feature = S.budget_owners[k][0];
      draw(true);
    };
    $("map").append(box);
  });
  if (focus) $("bank" + selected).focus({ preventScroll: true });
  details();
}
function details(keep = false) {
  const k = selected,
    b = B.banks[k],
    off = optional(k) && !ddr,
    g = groups[feature],
    side = $("detail");
  side.style.setProperty("--c", descriptions[k][1]);
  side.innerHTML =
    '<div class="row"><h2>' +
    bankTitle(k) +
    '</h2><span class="small muted">' +
    (off ? "Optional" : b.vcco + " V study") +
    "</span></div>";
  if (off) {
    side.innerHTML +=
      '<p class="note">The base mixer reserves no user positions in this bank. The optional memory study would reserve ' +
      b.pads +
      " of " +
      b.available +
      '.</p><p class="note">' +
      g.review +
      '</p><br><button id="enable">Show DDR budget</button>';
    $("enable").onclick = () => {
      ddr = true;
      draw();
      $("ram").focus();
    };
    return;
  }
  side.innerHTML +=
    '<p class="note" style="margin-top:4px">' +
    b.pads +
    " reserved · " +
    b.paired_clock_guards +
    " held · " +
    b.remaining +
    ' unreserved</p><div id="use" class="alloc"></div><div id="reason" class="detailText"></div>';
  const entries = {};
  b.uses.forEach((item, i) => {
    const id = S.budget_owners[k][i];
    if (!entries[id]) entries[id] = { pads: 0, labels: [] };
    entries[id].pads += item.pads;
    entries[id].labels.push(item.label + " (" + item.pads + ")");
  });
  for (const [id, item] of Object.entries(entries)) {
    const button = document.createElement("button");
    button.id = "use-" + id;
    button.innerHTML =
      "<span>" + groups[id].label + "</span><b>" + item.pads + "</b>";
    pressed(button, id === feature);
    button.onclick = () => {
      feature = id;
      details(true);
    };
    $("use").append(button);
  }
  $("reason").innerHTML =
    '<p class="strong">' +
    entries[g.id].labels.join(" · ") +
    "</p><p>" +
    g.scope +
    '</p><p><span class="warn">Open</span> &nbsp;' +
    g.review +
    "</p>";
  if (g.ports.length) {
    const b = document.createElement("button");
    b.textContent = "Inspect " + g.ports.length + " RTL ports →";
    if (g.ports.length === 1) b.textContent = "Inspect RTL port →";
    b.onclick = () => showPorts(g.id);
    $("reason").append(b);
  }
  if (keep) $("use-" + feature).focus({ preventScroll: true });
}
