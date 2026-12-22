// SPDX-License-Identifier: MIT
"use strict";
let masterLibrary = [];
let savingScene = false;
function sceneCopy(source) {
  const s = clone(source);
  s.mute = true;
  clearAllSolos(s);
  for (const unit of s.units) for (const c of unit.channels) {
    c.phantom = false;
    if (source === state && phoneMix(c)) c.outMute = true;
  }
  return s;
}
function restoreScene(source) {
  stopPlayback(true);
  deck.target = "";
  deck.output = "main";
  ui.dawSignal = "";
  state = sceneCopy(source);
  resetPhones();
  prepareLinks();
  ui.unit = 0;
  ui.scroll = 0;
  ui.bus = -1;
  ui.monitor = outs()[0]?.id ?? -1;
  focusInput(ins()[0]?.id ?? 0);
  histories.length = 0;
  future.length = 0;
  render();
}
function saveScene() {
  if (savingScene) return;
  const canSave = boundGroup() && fleet.group.scenes;
  modal(
    "Save scene",
    `<label class="field">Scene name<input id="sceneName" type="text" maxlength="36" autocomplete="off" value="${esc(state.scene)}" required></label>
 <label class="field">Notes<input id="sceneNotes" type="text" maxlength="128" value="${esc(state.notes || "")}" placeholder="Venue, date or stage layout"></label>
 <label class="field">Store on<select id="sceneStore">${canSave ? `<option value="master">Master · ${esc(masterBoard().name)}</option>` : ""}<option value="local">This device</option></select></label>
 <p>Includes input and AUX labels, patch, sends and processing. Excludes 48 V, headphone mode, listening trim, solos and the player.</p>`,
    "Save",
    () => {
      const name = $("sceneName").value.trim();
      if (!name) return "Choose a name.";
      const copy = sceneCopy(state);
      copy.scene = name;
      copy.notes = $("sceneNotes").value.trim();
      copy.savedAt = Date.now();
      if ($("sceneStore").value === "master") {
        if (!boundGroup() || !fleet.group.scenes) return "Scan the group again.";
        try {
          readScene(copy, fleet.group);
        } catch {
          return "Check the patch, sample rate and board profiles.";
        }
        saveMaster(copy);
        return;
      }
      state.scene = copy.scene;
      state.notes = copy.notes;
      storeCopy(copy);
      saveLibrary().then((saved) => notify(
        saved ? "Saved on this device" : "Storage unavailable · Saved for this tab only",
      ));
      render();
    },
  );
}
function sceneCard(id, s, remote = false) {
  const total = s.inputs ?? s.units.reduce((n, u) => n + ins(u).length, 0);
  const tag = remote ? "Master" : id === "default" ? "Factory" : "This device";
  const subtitle = [
    tag,
    s.count + " × Betty",
    total + " inputs",
    s.rate + " kHz",
    s.savedAt ? new Date(s.savedAt).toLocaleString() : "",
  ]
    .filter(Boolean)
    .join(" · ");
  return `<div class="panel row scene-card">${icon(remote ? "System" : "Scenes", 22)}
 <div class="name"><h2>${esc(s.scene)}</h2><p>${esc(subtitle)}</p>${s.notes ? `<p class="scene-notes">${esc(s.notes)}</p>` : ""}</div>
 ${id === "default" ? "" : `<button data-op="${remote ? "exportMaster" : "exportScene"}" data-val="${esc(id)}">Export</button>`}
 <button data-op="${remote ? "masterRecall" : "recall"}" data-val="${esc(id)}">Recall</button>
 ${remote || id === "default" ? "" : tool("deleteScene", "Delete scene", "trash", `data-val="${esc(id)}"`)}</div>`;
}
function scenes() {
  const active = fleet.group?.scenes;
  const status = active
    ? `Master · ${esc(masterBoard().name)} · ${masterLibrary.length} stored`
    : "Scan Boards for master storage";
  return `<div class="page scenes-page">${pageHead("Scenes", "Recall starts muted with 48 V off and the player stopped.", `<button data-op="goto" data-val="Boards">Boards</button><button class="primary" data-op="save" ${savingScene ? "disabled" : ""}>${icon("save", 16)} Save scene</button>`)}
 <div class="scene-source row"><span>${status}</span><div class="spacer"></div>
 <button data-op="importScene">Import file</button>
 <button data-op="exportCurrent">Export current</button>
 ${active && !boundGroup() ? '<button data-op="joinBoards">Open chain</button>' : ""}
 ${active ? '<button data-op="refreshScenes">Refresh</button>' : ""}</div>
 <div class="sceneList">${masterLibrary.map((s) => sceneCard(s.id, s, true)).join("")}
 ${sceneCard("default", demo())}
 ${Object.entries(library)
   .map(([id, s]) => sceneCard(id, s))
   .join("")}</div>
 </div>`;
}
async function refreshMasterScenes() {
  const group = fleet.group;
  if (!group?.scenes) return;
  try {
    const result = await gateway("list", { group });
    if (group !== fleet.group) return;
    if (!sameGroup(group, result.group) || !Array.isArray(result.scenes)) throw Error();
    masterLibrary = result.scenes.filter(
      (row) => typeof row.scene === "string" && /^[a-z0-9-]+$/.test(row.id),
    );
  } catch {
    if (group !== fleet.group) return;
    masterLibrary = [];
    notify("Master storage unavailable. Scan again.");
  }
  if (ui.page === "Scenes") render();
}
async function saveMaster(copy) {
  const original = state;
  savingScene = true;
  render();
  try {
    await gateway("save", { version: 1, group: copy.roster, scene: copy });
    if (original === state) {
      state.scene = copy.scene;
      state.notes = copy.notes;
    }
    await refreshMasterScenes();
    notify("Saved on the group master");
  } catch {
    notify("Master save failed. Check group, rate and EQ capabilities.");
  } finally {
    savingScene = false;
    if (ui.page === "Scenes") render();
  }
}
// Accept only fields from the local schema. GUI strings must stay plain text.
// Every remote snapshot is validated again against current membership.
function readScene(s, group, profiles = fleet.boards) {
  if (
    !sameGroup(group, s.roster) ||
    s.count !== group.members.length ||
    s.units.length !== s.count ||
    ![48, 96, 192].includes(s.rate) ||
    !s.units[s.pc] ||
    !s.units[s.mainUnit] ||
    s.groups.length !== 2
  )
    throw Error();
  function decode(template, value, field) {
    if (Array.isArray(template)) {
      if (!Array.isArray(value) || value.length > 432) throw Error();
      return value.map((v) => decode(template[0], v));
    }
    if (typeof template === "object")
      return Object.fromEntries(
        Object.entries(template).map(([k, v]) => [k, decode(v, value[k], k)]),
      );
    if (
      typeof value !== typeof template ||
      (typeof value === "number" && !Number.isFinite(value)) ||
      (typeof value === "string" &&
        (value.length > 128 ||
          (!["name", "auxName", "scene"].includes(field) && /[<>"`]/.test(value))))
    )
      throw Error();
    return value;
  }
  const clean = decode(
    { ...demo(), returns: [{ from: "", unit: 0, slot: 0, to: -1, level: 0 }] },
    s,
  );
  clean.notes = String(s.notes || "").slice(0, 128);
  clean.roster = clone(group);
  const validStrip = (c, bands) =>
    /^#[0-9a-f]{6}$/i.test(c.color) &&
    c.bands.length <= bands &&
    c.bands.every((b) => b.freq > 0 && b.q > 0);
  if (
    !validStrip(clean.main, 8) ||
    !Number.isInteger(clean.pc) ||
    !Number.isInteger(clean.mainUnit) ||
    (clean.network && !profiles.find((b) => b.id === group.members[clean.pc])?.network) ||
    (clean.usb && (!profiles.find((b) => b.id === group.members[clean.pc])?.usb ||
      (!clean.network && clean.count > 1)))
  )
    throw Error();
  for (const [j, u] of clean.units.entries()) {
    const profile = profiles.find((b) => b.id === group.members[j]);
    if (u.channels.length !== 12 || !profile.rates.includes(clean.rate)) throw Error();
    u.channels.forEach((c, i) => {
      if (
        c.i !== i ||
        !["input", "output"].includes(c.role) ||
        c.sends.length !== s.count * 12 ||
        !validStrip(c, profile.eqBands) ||
        ![0, 1, 2].includes(c.group)
      )
        throw Error();
      c.id = 12 * j + i;
      c.box = j;
      c.sends.forEach((send, k) => {
        const prior = s.units[j].channels[i].sends[k].previous;
        if (Number.isFinite(prior)) send.previous = prior;
      });
    });
  }
  for (const [i, r] of clean.returns.entries()) {
    if (returnProblem(clean, r, i)) throw Error();
    const saved = s.returns[i];
    if (typeof saved.name === "string") r.name = saved.name.slice(0, 18);
    if (Number.isFinite(saved.previous) && saved.previous > -80 && saved.previous <= 10)
      r.previous = saved.previous;
  }
  return clean;
}
async function recallMaster(id) {
  const group = fleet.group;
  try {
    const data = await gateway("load", { id, group });
    if (!group || group !== fleet.group || data.version !== 1 || !sameGroup(group, data.group))
      throw Error();
    const scene = readScene(data.scene, group);
    modal(
      "Recall from master?",
      `<p>${esc(scene.scene)} · ${scene.count} linked units</p><p>${esc(scene.notes)}</p><p>Replace the session, stop playback and start muted with 48 V off.</p>`,
      "Recall muted",
      () => {
        if (fleet.group !== group) return "Group changed. Scan again.";
        restoreScene(scene);
      },
    );
  } catch {
    notify("Scene unavailable or incompatible with this group.");
  }
}
