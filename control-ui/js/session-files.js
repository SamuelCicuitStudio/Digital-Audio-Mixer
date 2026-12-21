// SPDX-License-Identifier: MIT
"use strict";
const sessionLimit = 512 * 1024;
function storeCopy(snapshot) {
  let n = Date.now();
  while (Object.hasOwn(library, n.toString(36))) n++;
  library[n.toString(36)] = snapshot;
}
function sessionCheck(ok) {
  if (!ok) throw Error("Unsupported or damaged session.");
}
function checkLevels(scene) {
  const between = (value, min, max) => sessionCheck(Number.isFinite(value) && value >= min && value <= max);
  const level = (value) => between(value, -80, 10);
  const stripLimits = [...timing, ...Object.values(processors).flatMap((row) => row[1])];
  function dsp(c) {
    for (const [key, , min, max] of stripLimits) between(c[key], min, max);
    between(c.low, 10, 24000);
    between(c.high, 10, 24000);
    sessionCheck(["Off", "AGC", "ALC"].includes(c.auto) && ["RMS", "Peak"].includes(c.detect));
    for (const band of c.bands) {
      between(band.freq, 20, 20000);
      between(band.q, 0.05, 50);
      between(band.gain, -24, 24);
    }
    level(c.level);
  }
  dsp(scene.main);
  for (const group of scene.groups) level(group.level);
  for (const u of scene.units) for (const c of u.channels) {
    dsp(c);
    sessionCheck(["Mic XLR", "Line XLR", "Line TRS"].includes(c.source));
    between(c.preamp, 0, 60);
    between(c.trim, -48, 12);
    between(c.pan, -100, 100);
    level(c.fader);
    for (const send of c.sends) level(send.level);
  }
}

// Both directions project through the same allow-list. Process permissions,
// UI state, headphone trims and audition files do not travel in a session.
function portableScene(raw) {
  sessionCheck(Number.isInteger(raw?.count) && raw.count >= 1 && raw.count <= 6);
  sessionCheck(typeof raw.scene === "string" && raw.scene.trim() && raw.scene.length <= 36);
  sessionCheck(typeof raw.notes === "string" && raw.notes.length <= 128);
  sessionCheck(Number.isSafeInteger(raw.savedAt) && raw.savedAt > 0 && raw.savedAt <= 8640000000000000);
  const local = !raw.roster;
  const group = raw.roster || {
    master: "local-0", members: raw.units.map((_, i) => "local-" + i), scenes: false,
  };
  sessionCheck(Array.isArray(group.members) && group.members.length === raw.count);
  sessionCheck(group.members.every((id) => typeof id === "string" && /^[a-zA-Z0-9_-]{1,64}$/.test(id)));
  const profiles = group.members.map((id) => ({
    id, flex: 12, network: true, usb: true, rates: [48, 96, 192], eqBands: 8,
  }));
  const roster = rosterGroup(group, profiles);
  sessionCheck(roster && Array.isArray(raw.units) && raw.units.length === raw.count);
  for (const u of raw.units) {
    sessionCheck(Array.isArray(u.channels) && u.channels.length === 12);
    for (const c of u.channels) {
      sessionCheck(c.sends?.length === raw.count * 12 && c.bands?.length <= 8);
      c.phantom = false;
      c.solo = false;
    }
  }
  raw.roster = roster;
  const s = readScene(raw, roster, profiles);
  checkLevels(s);
  s.mute = true;
  s.savedAt = raw.savedAt;
  if (local) delete s.roster;
  return s;
}
function encodeSession(source) {
  const raw = sceneCopy(source);
  raw.notes ??= "";
  raw.savedAt = source === state ? Date.now() : raw.savedAt || Date.now();
  const scene = portableScene(raw);
  for (const u of scene.units) for (const c of u.channels) {
    delete c.phantom;
    delete c.solo;
  }
  const text = JSON.stringify({ format: "betty.session", version: 1, scene });
  sessionCheck(new TextEncoder().encode(text).length <= sessionLimit);
  return text;
}
function decodeSession(text) {
  sessionCheck(typeof text === "string" && new TextEncoder().encode(text).length <= sessionLimit);
  const file = JSON.parse(text);
  sessionCheck(file?.format === "betty.session" && file.version === 1);
  return portableScene(file.scene);
}
function previewImport(text) {
  const copy = decodeSession(text);
  const memberInfo = copy.roster
    ? "Requires the same master and ordered units. " + copy.roster.members.join(", ")
    : "Local setup. No mixer identity attached.";
  const inputs = copy.units.flatMap((u) => u.channels).filter((c) => c.role === "input").length;
  modal("Import session?",
    "<p><b>" + esc(copy.scene) + "</b> · " + copy.count + " × BETTY · " +
    copy.rate + " kHz · " + inputs + " inputs</p><p>" + esc(copy.notes) +
    "</p><p>" + esc(memberInfo) +
    "</p><p>This saves a local copy. The active mix stays unchanged. Recall separately with outputs muted.</p>",
    "Save a copy", () => {
      storeCopy(copy);
      const saved = saveLibrary();
      render();
      notify(saved ? "Imported on this device" : "Storage unavailable · This tab only");
    });
}
async function importSession() {
  try {
    if (window.BettyFiles) {
      const text = await window.BettyFiles.open();
      if (text !== null) previewImport(text);
      return;
    }
    const picker = document.createElement("input");
    picker.type = "file";
    picker.accept = ".json,application/json";
    picker.onchange = async () => {
      try {
        const file = picker.files[0];
        if (!file) return;
        sessionCheck(file.size <= sessionLimit);
        previewImport(new TextDecoder("utf-8", { fatal: true }).decode(await file.arrayBuffer()));
      } catch {
        notify("Cannot import this session. Check format and 512 KiB limit.");
      }
    };
    picker.click();
  } catch {
    notify("Cannot open this session. Check format and file access.");
  }
}
async function exportSession(op, id) {
  try {
    let source = state;
    if (op === "exportScene") source = library[id];
    if (op === "exportMaster") {
      const group = fleet.group;
      const response = await gateway("load", { group, id });
      sessionCheck(group && group === fleet.group && response.version === 1 &&
        sameGroup(group, response.group));
      source = readScene(response.scene, group);
      source.savedAt = response.scene.savedAt;
    }
    const text = encodeSession(source);
    const name = (source.scene.replace(/[^a-zA-Z0-9 _-]/g, "_").trim() || "Session") + ".betty.json";
    if (window.BettyFiles) {
      if (await window.BettyFiles.save(name, text)) notify("Session exported");
      return;
    }
    const link = document.createElement("a");
    link.download = name;
    link.href = URL.createObjectURL(new Blob([text], { type: "application/json" }));
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  } catch {
    notify("Export failed. Check session, storage and file access.");
  }
}
