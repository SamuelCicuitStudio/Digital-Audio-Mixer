// SPDX-License-Identifier: MIT
"use strict";
const pages = {
  Mixer: mixer,
  Patch: patch,
  Routing: monitorMix,
  Player: playerPage,
  Scenes: scenes,
  Boards: boardsPage,
  System: systemPage,
};
let toastTimer;
function notify(text) {
  clearTimeout(toastTimer);
  $("toast").textContent = text;
  $("toast").hidden = false;
  toastTimer = setTimeout(() => ($("toast").hidden = true), 3200);
}
function modal(title, content, label, apply) {
  const d = $("dialog");
  d.innerHTML = `<form><div class="row between"><h2 id="dialog-title">${title}</h2><button type="button" class="icon" aria-label="Close" data-dismiss>${icon("close")}</button></div>
 ${content}<p class="error" id="issue"></p><div class="row end"><button type="button" data-dismiss>Cancel</button><button class="primary">${label}</button></div></form>`;
  d.querySelectorAll("[data-dismiss]").forEach((b) => (b.onclick = () => d.close()));
  d.querySelector("form").onsubmit = (e) => {
    e.preventDefault();
    const err = apply();
    if (typeof err === "string") $("issue").textContent = err;
    else d.close();
  };
  d.showModal();
  d.querySelector("input[type=number], input[type=text]")?.select();
}
function paintRange(el) {
  el.style.setProperty("--fill", (100 * (+el.value - el.min)) / (el.max - el.min) + "%");
}
function paintRanges() {
  document.querySelectorAll("input[type=range]").forEach(paintRange);
}
function header() {
  $("target").innerHTML = targetPicker();
  document.body.classList.toggle("linked", state.count > 1);
  $("navigation").innerHTML = Object.keys(pages)
    .map(
      (p) =>
        `<button data-op="goto" data-val="${p}" ${pressed(ui.page === p)}>${icon(p)}<span>${p}</span></button>`,
    )
    .join("");
  $("tools").innerHTML =
    `<button class="scene-btn" data-op="goto" data-val="Scenes">${icon("Scenes", 16)}<span>${esc(state.scene)}</span>${icon("down", 14)}</button>
 ${tool("undo", "Undo", "undo", histories.length ? "" : "disabled")}${tool("redo", "Redo", "redo", future.length ? "" : "disabled")}
 <button class="panic" data-op="panic" ${pressed(state.mute)}>${icon("mute", 16)} ${state.mute ? "Unmute all" : "Mute all"}</button>`;
}
function footer() {
  $("status").innerHTML =
    `<div class="demo-dot"><i></i> DEMO<span class="version">· 0.4</span></div><span>${state.count === 1 ? "Betty 01" : state.count + " × Betty"} · Main B${num(state.mainUnit)}</span>
 <span>${ins().length} IN / ${outs().length} OUT</span><span>${state.rate} kHz</span>
 <span class="status-pc">${state.network ? "NETWORK " + state.count * 12 + " ch" : "NETWORK off"} · USB ${activeUSB() ? "B" + num(state.pc) + " · 12 ch" : "off"}</span>
 <div class="spacer"></div><span class="offline">Mixer preview · Simulated meters</span>
 ${tool("pause", ui.paused ? "Resume meters" : "Pause meters", ui.paused ? "play" : "pause", "", 14)}`;
}
function render() {
  if (state.count !== 1 || boundGroup()) pdPreview = "ac";
  drag = null;
  faderDrags.clear();
  prepareLinks();
  sync();
  syncSpectrum();
  applyPlaybackMute();
  const top = $("workspace").scrollTop;
  const prior = document.querySelector(".strips");
  if (prior) ui.scroll = prior.scrollLeft;
  const prev = $("body")?.scrollTop || 0;
  document.body.classList.toggle(
    "editing",
    ui.page === "Mixer" && ui.inspect && (ui.master || ins().length > 0),
  );
  header();
  footer();
  $("workspace").innerHTML = pages[ui.page]();
  $("workspace").scrollTop = top;
  if ($("body")) $("body").scrollTop = prev;
  restoreStrips();
  drawPlayer();
  const activeBus = document.querySelector('.busList [aria-pressed="true"]');
  if (activeBus) activeBus.scrollIntoView({ block: "nearest", inline: "nearest" });
  paintRanges();
  resizePlots();
  document.body.classList.toggle("muted-all", state.mute);
}
function go(page) {
  if (!$("toast").hidden) $("toast").hidden = true;
  if (page === "Mixer") ui.bus = -1;
  if (page === "Routing" && ui.page !== "Routing") ui.routeMode = "Sends";
  ui.page = page;
  ui.inspect = false;
  ui.master = false;
  render();
  $("workspace").scrollTop = 0;
}
function openChannel(i, tab) {
  ui.follow = i;
  ui.bus = -1;
  focusInput(i, true);
  ui.page = "Mixer";
  if (tab) ui.tab = tab;
  render();
  if ($("body")) $("body").scrollTop = 0;
}
function moveInput(delta) {
  const channels = ins(),
    pos = channels.findIndex((c) => c.id === ui.input);
  openChannel(channels[(pos + delta + channels.length) % channels.length].id);
}

function reconfigure(fn) {
  modal(
    "Change the session?",
    "<p>This preview will mute all units and clear computer returns. Existing mixes on retained units are kept. Removing a unit drops its routes.</p>",
    "Apply muted",
    () => {
      commitBoundary(() => {
        resetPhones();
        const oldCount = state.count;
        fn();
        if (state.count !== oldCount) delete state.roster;
        stopPlayback(false);
        deck.output = "main";
        state.mute = true;
        state.pc = clamp(state.pc, 0, state.count - 1);
        while (state.units.length < state.count) state.units.push(unit(state.units.length));
        state.units.length = state.count;
        if (boundGroup()) {
          if (!pcProfile()?.network) state.network = false;
          if (!pcProfile()?.usb) state.usb = false;
        }
        if (!state.network && state.count > 1) state.usb = false;
        prepareLinks();
        state.returns = [];
        ui.dawSignal = "";
        for (const u of state.units) {
          u.channels.forEach((c) => {
            c.phantom = false;
            c.solo = false;
          });
        }
        ui.unit = 0;
        ui.scroll = 0;
        ui.bus = -1;
        focusInput(ins()[0]?.id ?? 0);
      });
    },
  );
  render();
}
function groupsDialog() {
  modal(
    "Control groups",
    state.groups
      .map(
        (g, i) => `<div class="group-dialog"><b>${esc(g.name)}</b> · ${
          ins()
            .filter((c) => c.group === i + 1)
            .map((c) => esc(c.name))
            .join(", ") || "Assign channels under Input"
        }
 <div class="row"><label class="field">Level in dB<input type="number" id="group${i}" value="${g.level}" min="-80" max="10" step=".1" required></label>
 <label><input type="checkbox" id="gm${i}" ${g.mute ? "checked" : ""}> Mute group</label></div></div>`,
      )
      .join(""),
    "Apply groups",
    () =>
      change(() =>
        state.groups.forEach((g, i) => {
          g.level = +$("group" + i).value;
          g.mute = $("gm" + i).checked;
        }),
      ),
  );
}
function act(b) {
  const { op, val, prop, to } = b.dataset,
    i = Number(val),
    c = selected(),
    t = mixChannel(i);
  switch (op) {
    case "joinBoards":
      joinBoards();
      break;
    case "masterRecall":
      recallMaster(val);
      break;
    case "refreshScenes":
      refreshMasterScenes();
      break;
    case "scanBoards":
      scanBoards();
      break;
    case "connectMixer":
      scanBoards(val);
      break;
    case "boardProfile":
      fleet.view = val;
      render();
      break;
    case "chooseBoard":
      selectPlayerTarget(val);
      go("Player");
      break;
    case "loadTrack":
      $("trackFile").click();
      break;
    case "playTrack":
      togglePlayback();
      break;
    case "stopTrack":
      stopPlayback(true);
      break;
    case "loopTrack":
      deck.audio.loop = !deck.audio.loop;
      drawPlayer();
      break;
    case "ejectTrack":
      loadTrack(null);
      break;
    case "goto":
      go(val);
      break;
    case "freezeSpectrum":
      spectrum.frozen = !spectrum.frozen;
      refreshInspector();
      break;
    case "spectrumTap":
      spectrum.post = !spectrum.post;
      refreshInspector();
      break;
    case "master":
      openMaster(val);
      break;
    case "sendPage":
      ui.sendPage = i;
      refreshInspector();
      break;
    case "scrollLeft":
      scrollInputs(-1);
      break;
    case "scrollRight":
      scrollInputs(1);
      break;
    case "rename":
      renameChannel();
      break;
    case "presets":
      presetManager();
      break;
    case "monitor":
      chooseMonitor(i);
      break;
    case "routeView":
      ui.routeMode = val;
      render();
      $("workspace").scrollTop = 0;
      break;
    case "sendEnable":
      toggleSend(i);
      break;
    case "auxTap":
      if (crosses(t, ui.bus)) return;
      change(() => (t.sends[ui.bus].raw = !t.sends[ui.bus].raw));
      break;
    case "auxMode":
      auxModeDialog(t);
      break;
    case "auxRename":
      auxNameDialog();
      break;
    case "allPre": {
      const inputs = ins(),
        pre = !inputs.every((ch) => ch.sends[ui.bus].pre);
      change(() => inputs.forEach((ch) => (ch.sends[ui.bus].pre = pre)));
      break;
    }
    case "panic":
      commitBoundary(() => (state.mute = !state.mute));
      break;
    case "pause":
      ui.paused = !ui.paused;
      footer();
      break;
    case "undo":
      undo();
      break;
    case "redo":
      undo(true);
      break;
    case "groups":
      groupsDialog();
      break;
    case "select":
      openChannel(i, "Input");
      break;
    case "channel":
      openChannel(i, "Input");
      break;
    case "mini":
      openChannel(i, "EQ");
      break;
    case "dynMini":
      ui.dyn = prop;
      if (i === -1) openMaster("Dynamics");
      else openChannel(i, "Dynamics");
      break;
    case "tab":
      ui.tab = val;
      refreshInspector();
      $("body").scrollTop = 0;
      break;
    case "previous":
      moveInput(-1);
      break;
    case "next":
      moveInput(1);
      break;
    case "hide":
      ui.inspect = false;
      render();
      break;
    case "mute":
      change(() => {
        if (i === -1) dest().outMute = !dest().outMute;
        else t.mute = !t.mute;
      });
      break;
    case "solo":
      change(() => (t.solo = !t.solo));
      if (t.solo) notify("Solo in place · Affects the simulated main mix and sends");
      break;
    case "clearSolo":
      change(() => ins().forEach((o) => (o.solo = false)));
      break;
    case "level":
      modal(
        "Fader level",
        `<label class="field">Level in dB · −80 turns the route off<input type="number" min="-80" max="10" step=".1" required id="level" value="${faderLevel(i)}"></label>`,
        "Apply",
        () => change(() => setLevel(i, +$("level").value)),
      );
      break;
    case "pre":
      change(() => (t.sends[ui.bus].pre = !t.sends[ui.bus].pre));
      break;
    case "toggle":
      change(() => {
        const obj = owner(prop);
        obj[prop] = !obj[prop];
      });
      break;
    case "point":
      if (i < c.bands.length) {
        ui.point = i;
        refreshInspector();
      } else if (i === c.bands.length && i < eqCapacity(c))
        change(() => {
          ui.point = i;
          c.bands.push({
            freq: [65, 150, 550, 1600, 4800, 11000, 800, 17000][i],
            gain: 0,
            q: 1,
            on: true,
          });
        });
      break;
    case "deleteBand":
      change(() => c.bands.splice(ui.point, 1));
      break;
    case "eqReset":
      change(() => {
        c.bands = [];
        c.hp = c.lp = false;
        c.eq = true;
      });
      break;
    case "processor":
      ui.dyn = val;
      refreshInspector();
      break;
    case "detect":
    case "auto":
      change(() => (c[op] = val));
      break;
    case "color":
      change(() => (c.color = val));
      break;
    case "phantom": {
      const input = t ?? c;
      if (!allowPhantom(input)) return;
      if (pdVeto(input)) return notify("45 W limit reached. Release one powered FLEX first.");
      modal(
        (input.phantom ? "Disable" : "Enable") + " 48 V?",
        `<p>${unitName(input.box)} · FLEX ${num(input.i)} · ${esc(input.name)} · Mic XLR</p><p>Simulated P48 request only. This mutes the input. The hardware has no verified discharge feedback. Keep physical phantom off. Unmute separately.</p>`,
        input.phantom ? "Mute and disable" : "Mute and enable",
        () => {
          if (pdVeto(input)) return "45 W limit reached. Release one powered FLEX first.";
          commitBoundary(() => {
            input.mute = true;
            input.phantom = !input.phantom;
          });
        },
      );
      break;
    }
    case "copy":
      ui.clipboard = clone(Object.fromEntries(copyKeys.map((k) => [k, c[k]])));
      refreshInspector();
      notify("Processing copied · Select another input to paste");
      break;
    case "paste":
      if (ui.clipboard && compatibleBands(c, ui.clipboard))
        change(() => Object.assign(c, clone(ui.clipboard)));
      break;
    case "sendPre":
    case "sendRaw": {
      const k = op === "sendPre" ? "pre" : "raw";
      if (k === "raw" && crosses(c, i)) return;
      change(() => (c.sends[i][k] = !c.sends[i][k]));
      break;
    }
    case "patchThis":
      ui.unit = c.box;
      ui.patch = c.i;
      go("Patch");
      break;
    case "socket":
      ui.patch = i;
      render();
      break;
    case "role":
      applyPatch([[ui.patch, val]]);
      break;
    case "openPort":
      if (box().channels[ui.patch].role === "input")
        openChannel(box().channels[ui.patch].id, "Input");
      else chooseMonitor(box().channels[ui.patch].id);
      break;
    case "mixBus":
      if (i < 0) go("Mixer");
      else chooseMonitor(i);
      break;
    case "settingsTab":
      ui.settingsTab = val;
      render();
      break;
    case "route":
      routeDialog(i, +to);
      break;
    case "addReturn":
      returnDialog();
      break;
    case "auxReturn":
      returnDialog(-1, ui.bus);
      break;
    case "returnToggle":
      toggleReturn(i);
      break;
    case "copyReturn":
      returnDialog(-1, null, i);
      break;
    case "showReturn":
      if (state.returns[i].to === -1) go("Mixer");
      else {
        ui.follow = returnId(i);
        chooseMonitor(state.returns[i].to);
      }
      break;
    case "editReturn":
      returnDialog(i);
      break;
    case "removeReturn":
      change(() => state.returns.splice(i, 1));
      break;
    case "save":
      saveScene();
      break;
    case "importScene":
      importSession();
      break;
    case "exportCurrent":
    case "exportScene":
    case "exportMaster":
      exportSession(op, val);
      break;
    case "recall":
      if (pdPreview !== "ac" && (val === "default" ? demo() : library[val]).count > 1)
        return notify("LINK requires AC. Select AC before recalling a rack.");
      modal(
        "Recall scene?",
        "<p>Replace this session and start muted with 48 V off on every input.</p>",
        "Recall muted",
        () => {
          const chosen = val === "default" ? demo() : library[val];
          if (!chosen) return "Choose an existing session.";
          if (chosen.roster) {
            try {
              restoreScene(readScene(chosen, fleet.group));
            } catch {
              return "Scan the original mixer group and verify the patch and sample rate.";
            }
          } else restoreScene(chosen);
        },
      );
      break;
    case "deleteScene":
      modal("Delete local scene?", `<p>${esc(library[val].scene)}</p>`, "Delete", () => {
        delete library[val];
        saveLibrary().then((saved) => {
          if (!saved) notify("Couldn't persist deletion. Reload to check this device.");
        });
        render();
      });
      break;
    case "rate":
      if (i !== state.rate) reconfigure(() => (state.rate = i));
      break;
    case "powerTier":
      showPowerPreview(val);
      break;
    case "usb":
    case "network":
      reconfigure(() => (state[op] = !state[op]));
      break;
  }
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("button[data-op]");
  if (b && !b.disabled) act(b);
});
document.addEventListener("change", (e) => {
  const el = e.target,
    v = el.value,
    i = +v,
    c = selected(),
    p = box().channels[ui.patch];
  switch (el.id) {
    case "dawSignal":
      ui.dawSignal = v;
      render();
      break;
    case "jumpInput":
      if (v !== "") jumpInput(i);
      el.value = "";
      break;
    case "trackFile":
      if (el.files[0]) loadTrack(el.files[0]);
      break;
    case "playerOutput":
      stopPlayback(false);
      deck.output = v;
      render();
      break;
    case "playerTarget":
      selectPlayerTarget(v);
      render();
      break;
    case "monitorUnit":
      chooseMonitor(i);
      break;
    case "spectrumSource":
      changeSpectrum(v);
      break;
    case "targetUnit":
      ui.unit = i;
      ui.patch = 0;
      render();
      break;
    case "sendBank":
      ui.sendPage = i;
      refreshInspector();
      break;
    case "mainUnit":
      reconfigure(() => (state.mainUnit = i));
      break;
    case "bus":
      if (i < 0) go("Mixer");
      else chooseMonitor(i);
      break;
    case "preset":
      if (v !== "") {
        el.value = "";
        applyPatch(box().channels.map((o) => [o.i, o.i < i ? "input" : "output"]));
      }
      break;
    case "dca":
      change(() => (c.group = i));
      break;
    case "inputName":
      remember();
      c.name = v.trim() || "Input " + num(c.i);
      el.value = c.name;
      document.querySelector(".rename b").textContent = c.name;
      updateHistory();
      break;
    case "portName": {
      remember();
      const k = p.role === "input" ? "name" : "auxName";
      p[k] = v.trim() || p[k];
      el.value = p[k];
      document.querySelector('.socket[aria-pressed="true"] b').textContent = p[k];
      header();
      break;
    }
    case "source":
      el.value = c.source;
      modal(
        "Change source type?",
        `<p>FLEX ${slotLabel(c)} will switch to ${esc(v)}, mute and clear 48 V.</p>`,
        "Apply muted",
        () =>
          commitBoundary(() => {
            c.mute = true;
            c.phantom = false;
            c.source = v;
          }),
      );
      break;
    case "units":
      if (i > 1 && pdPreview !== "ac") {
        render();
        return notify("Select AC before adding linked units.");
      }
      reconfigure(() => (state.count = i));
      break;
    case "pc":
      reconfigure(() => (state.pc = i));
      break;
  }
  if (el.type === "range") {
    header();
    updateHistory();
    refreshEQ();
  }
});
let drag = null;
const faderDrags = new Map();
function moveFader(e) {
  const { rect, i, offset } = faderDrags.get(e.pointerId);
  if (rect.height)
    setLevel(i, interpolate(1 - (e.clientY - rect.top - offset) / rect.height, true));
}
document.addEventListener("pointerdown", (e) => {
  if (e.button !== 0 || drag) return;
  const el = e.target.closest("[data-fader], #graph, #curve, input[type=range]");
  if (!el) return;
  if (el.type === "range") {
    if (el.closest(".player-view, .auxSetup")) return;
    remember();
    return;
  }
  e.preventDefault();
  if (el.id === "curve") {
    remember();
    drag = { type: "dynamics", id: e.pointerId };
    shapeAt(e);
  } else if (el.id === "graph") {
    if (!placeBand(e, true)) return;
    drag = { type: "eq", id: e.pointerId };
  } else {
    const i = +el.dataset.fader;
    if ([...faderDrags.values()].some((d) => d.i === i)) return;
    if (!faderDrags.size) remember();
    const rect = el.getBoundingClientRect();
    const offset = e.target.closest(".knob")
      ? e.clientY - (rect.bottom - rect.height * interpolate(faderLevel(i)))
      : 0;
    faderDrags.set(e.pointerId, { i, rect, offset });
    moveFader(e);
  }
  $("workspace").setPointerCapture(e.pointerId);
});
document.addEventListener("pointermove", (e) => {
  if (faderDrags.has(e.pointerId)) moveFader(e);
  if (e.pointerId !== drag?.id) return;
  if (drag.type === "eq") placeBand(e, false);
  else shapeAt(e);
});
function endDrag(e) {
  if (!faderDrags.delete(e.pointerId) && e.pointerId !== drag?.id) return;
  drag = null;
  header();
  updateHistory();
}
for (const event of ["pointerup", "pointercancel", "lostpointercapture"])
  document.addEventListener(event, endDrag);
document.addEventListener("input", (e) => {
  const el = e.target;
  if (el.type !== "range") return;
  paintRange(el);
  if (el.id === "seekTrack" || el.id === "playerVolume") {
    if (el.id === "seekTrack") deck.audio.currentTime = +el.value;
    else {
      deck.level = +el.value;
      applyPlaybackMute();
    }
    drawPlayer();
    return;
  }
  const { param, pan, send, log } = el.dataset;
  if (pan !== undefined) {
    const c = mixChannel(+pan);
    c.pan = +el.value;
    el.nextElementSibling.textContent = panText(c);
  } else if (send !== undefined) {
    const v = +el.value;
    selected().sends[+send].level = v;
    el.nextElementSibling.textContent = db(v) + " dB";
    if (ui.bus === +send) {
      const f = $("f" + ui.input);
      if (f) {
        f.style.setProperty("--pos", interpolate(v) * 100 + "%");
        f.setAttribute("aria-valuenow", v);
        $("v" + ui.input).textContent = db(v);
      }
    }
  } else if (param) {
    const c = selected();
    owner(param)[param] = log ? freqAt(+el.value / 1000) : +el.value;
    if (param === "low") c.low = Math.min(c.low, c.high - 1);
    if (param === "high") c.high = Math.max(c.high, c.low + 1);
    if (param === "close") c.close = Math.min(c.close, c.open);
    if (param === "open") c.open = Math.max(c.close, c.open);
    syncControls();
    refreshEQ();
    if ($("curve")) $("curve").innerHTML = curve(c);
  }
});
document.addEventListener("keydown", (e) => {
  if ($("dialog").open || e.target.closest(".radio-console")) return;
  if (e.key === "Escape" && ui.inspect) {
    ui.inspect = false;
    render();
    return;
  }
  if (e.target.matches("input[type=text],input:not([type]),select,input[type=number]")) return;
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "z") {
    e.preventDefault();
    undo(e.shiftKey);
    return;
  }
  if (
    e.target.type === "range" &&
    !e.target.closest(".player-view") &&
    /Arrow|Home|End|Page/.test(e.key)
  )
    remember();
  if (e.target.dataset?.fader !== undefined) {
    const i = +e.target.dataset.fader,
      v = faderLevel(i);
    const keys = {
      ArrowUp: v + 0.5,
      ArrowRight: v + 0.5,
      ArrowDown: v - 0.5,
      ArrowLeft: v - 0.5,
      Home: -80,
      End: 10,
      0: 0,
    };
    if (Object.hasOwn(keys, e.key)) {
      e.preventDefault();
      remember();
      setLevel(i, keys[e.key]);
      header();
    }
  }
});
function updateHistory() {
  const undoButton = document.querySelector("#inspector [data-op=undo]"),
    redoButton = document.querySelector("#inspector [data-op=redo]");
  if (undoButton) undoButton.disabled = !histories.length;
  if (redoButton) redoButton.disabled = !future.length;
}
function resizePlots() {
  if ($("graph")) refreshEQ();
  if ($("curve")) $("curve").innerHTML = curve(selected());
}
window.addEventListener("resize", () => {
  const row = document.querySelector(".strips");
  if (row) {
    fitStrips(row);
    row.dispatchEvent(new Event("scroll"));
  }
  if ($("body") && ui.tab === "Sends") refreshInspector();
  else resizePlots();
});
state = demo();
libraryReady.then(() => {
  if (ui.page === "Scenes") render();
});
if (appBridge()) ui.page = "Boards";
render();
if (appBridge()) scanBoards();
requestAnimationFrame(spectrumLoop);
document.fonts.ready.then(resizePlots);
requestAnimationFrame(animateMeters);
