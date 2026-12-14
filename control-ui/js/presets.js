// SPDX-License-Identifier: MIT
"use strict";
const copyKeys = [
  "trim",
  "dc",
  "hp",
  "lp",
  "low",
  "high",
  "eq",
  "bands",
  "comp",
  "detect",
  "gate",
  "expand",
  "ess",
  "limit",
  "auto",
  ...Object.values(processors).flatMap(([, rows]) => rows.map((r) => r[0])),
  ...timing.map((r) => r[0]),
];
const presetKey = "betty.preview.presets.v1";
let presets = {};
try {
  presets = JSON.parse(localStorage.getItem(presetKey) || "{}") || {};
} catch {}
const scopes = {
  "Full strip": copyKeys,
  "EQ only": ["eq", "hp", "lp", "low", "high", "bands"],
  Dynamics: copyKeys.filter(
    (k) => !["trim", "dc", "eq", "hp", "lp", "low", "high", "bands"].includes(k),
  ),
};
function writePresets() {
  try {
    localStorage.setItem(presetKey, JSON.stringify(presets));
    return true;
  } catch {
    return false;
  }
}
function renameChannel() {
  const c = selected();
  modal(
    "Rename FLEX " + slotLabel(c),
    `<label class="field">Channel name<input id="channelLabel" type="text" maxlength="18" required value="${esc(c.name)}"></label>`,
    "Rename",
    () => {
      const name = $("channelLabel").value.trim();
      if (!name) return "Enter a channel name.";
      change(() => (c.name = name));
    },
  );
}
function presetManager() {
  const c = selected(),
    d = $("dialog");
  const mode = ui.tab === "EQ" ? "EQ only" : ui.tab === "Dynamics" ? "Dynamics" : "Full strip";
  modal(
    editingMaster() ? "Main L/R presets" : "Channel presets",
    `<p>${editingMaster() ? "Shared EQ or dynamics settings for the stereo pair. Output level and mute stay unchanged." : `Save settings from ${esc(c.name)}. Labels, preamp gain, 48 V, faders, mutes and routing stay with their sockets.`}</p>
 <label class="field">Settings<select id="scope">${opts(
   Object.keys(scopes)
     .filter((k) => !editingMaster() || k !== "Full strip")
     .map((s) => [s, s]),
   mode,
 )}</select></label>
 <label class="field">Preset name<input id="presetLabel" type="text" required maxlength="36" value="${esc(c.name)} · ${mode}"></label>
 <div class="presetShelf"><b>Load a saved preset</b><div id="savedList">${
   Object.entries(presets)
     .filter(([, p]) => !editingMaster() || p.mode !== "Full strip")
     .map(
       ([k, p]) =>
         `<div class="row saved"><div class="name"><b>${esc(p.name)}</b><small>${esc(p.mode)}</small></div><div class="spacer"></div><button type="button" data-load="${k}">Load</button><button type="button" data-remove="${k}" aria-label="Delete preset">${icon("trash", 16)}</button></div>`,
     )
     .join("") || "<p>No saved presets yet.</p>"
 }</div></div>`,
    "Save preset",
    () => {
      const name = $("presetLabel").value.trim(),
        scope = $("scope").value;
      if (!name) return "Enter a preset name.";
      presets[Date.now().toString(36)] = {
        name,
        mode: scope,
        values: clone(Object.fromEntries(scopes[scope].map((k) => [k, c[k]]))),
      };
      notify(writePresets() ? "Preset saved in this browser" : "Preset saved for this tab only");
    },
  );
  $("scope").onchange = () => {
    $("presetLabel").value = (c.name + " · " + $("scope").value).slice(0, 36);
  };
  d.querySelectorAll("[data-load]").forEach(
    (b) =>
      (b.onclick = () => {
        const p = presets[b.dataset.load];
        if (!compatibleBands(c, p.values)) return;
        d.close();
        change(() => {
          for (const k of scopes[p.mode]) c[k] = clone(p.values[k]);
          ui.point = 0;
          if (p.mode === "EQ only") ui.tab = "EQ";
          if (p.mode === "Dynamics") ui.tab = "Dynamics";
        });
        notify("Loaded " + p.name + " · " + c.name);
      }),
  );
  d.querySelectorAll("[data-remove]").forEach(
    (b) =>
      (b.onclick = () => {
        const id = b.dataset.remove;
        d.close();
        modal("Delete preset?", `<p>${esc(presets[id].name)}</p>`, "Delete", () => {
          delete presets[id];
          writePresets();
        });
      }),
  );
}
