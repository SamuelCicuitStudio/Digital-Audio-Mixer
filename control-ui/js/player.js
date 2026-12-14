// SPDX-License-Identifier: MIT
"use strict";
// Media is deliberately outside scene storage, history and the microphone path.
const deck = {
  audio: new Audio(),
  url: "",
  name: "",
  target: "",
  level: -18,
  epoch: 0,
  busy: false,
  socket: null,
  context: null,
  gain: null,
  node: null,
  message: "",
  sent: 0,
  received: 0,
};
const playTime = (t) =>
  Number.isFinite(t)
    ? Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0")
    : "0:00";
const playerBoard = () => streamBoards().find((b) => b.id === deck.target);
function playerPage() {
  const a = deck.audio;
  return `<div class="device-page player-view">
 <div class="device-bar">
 <div><h1>Player</h1><span class="edition">Stereo playback · UI 0.3</span></div>
 <input id="trackFile" type="file" accept="audio/*,.wav,.mp3,.aac,.m4a,.flac,.ogg" hidden>
 <button data-op="loadTrack" class="primary">${icon("Scenes", 17)} Load audio</button></div>
 <section id="trackArea" class="deck-panel">
 <div class="track-name"><span class="track-art">${icon("Player", 27)}</span><div><h2>${esc(deck.name || "Choose an audio file")}</h2>
 <p id="playState" role="status"></p></div>
 <div class="player-meters" aria-label="Player output levels">${["L", "R"].map((side) => `<span>${side}<i><b id="playMeter${side}"></b></i></span>`).join("")}</div>
 <button class="icon" data-op="ejectTrack" aria-label="Remove file" ${deck.url ? "" : "disabled"}>${icon("close")}</button></div>
 <div class="play-spectrum"><svg aria-label="Player spectrum" viewBox="0 0 1000 126" preserveAspectRatio="none"><path id="playBars"/></svg><div><span>20 Hz</span><span>100</span><span>500</span><span>2k</span><span>10k</span><span>20k</span></div></div>
 <div class="time-line"><span id="elapsed"></span>
 <input type="range" id="seekTrack" aria-label="Playback position" min="0" max="1" step=".01" value="0"><span id="length"></span></div>
 <div class="transport">
 <button data-op="playTrack" id="playButton" class="primary"></button>
 <button data-op="stopTrack" id="stopButton" aria-label="Stop">${icon("stop")}</button>
 <button data-op="loopTrack" id="loopButton" ${pressed(a.loop)} aria-label="Loop">${icon("loop")}</button>
 <label>Level<input type="range" id="playerVolume" aria-label="Player level" min="-60" max="0" step="1" value="${deck.level}"><output id="playVolume"></output></label>
 </div>
 </section>
 <div class="play-route">
 <label>Output<select id="playerTarget" aria-label="Playback output">${opts([["", "This device"], ...streamBoards().map((b) => [b.id, b.name + (b.simulated ? " · Simulator" : "")])], deck.target)}</select></label>
 <button data-op="goto" data-val="Boards">${icon("Boards", 17)} Boards</button>
 </div>
 <p class="device-note" id="playNote"></p>
 </div>`;
}
function drawPlayer() {
  const playing = !deck.audio.paused && !deck.audio.ended;
  document.querySelector('nav [data-val="Player"]')?.classList.toggle("playing", playing);
  if (!$("seekTrack")) return;
  const a = deck.audio;
  const load = Number.isFinite(a.duration) && a.duration > 0;
  const route = playerBoard();
  const quiet = state.mute || state.main.outMute || state.main.level <= -80;
  $("elapsed").textContent = playTime(a.currentTime);
  $("length").textContent = playTime(a.duration);
  $("seekTrack").max = load ? a.duration : 1;
  $("seekTrack").value = a.currentTime || 0;
  $("seekTrack").disabled = !load;
  paintRange($("seekTrack"));
  $("playButton").disabled = !deck.url || !!a.error || (deck.busy && !playing);
  const label = playing ? "Pause" : deck.busy ? "Opening…" : deck.target ? "Stream" : "Play";
  if ($("playButton").textContent.trim() !== label)
    $("playButton").innerHTML = icon(playing ? "pause" : "play", 19) + " " + label;
  $("stopButton").disabled = !deck.url;
  $("loopButton").setAttribute("aria-pressed", a.loop);
  $("playVolume").textContent = deck.level <= -60 ? "Off" : deck.level + " dB";
  $("playState").textContent =
    deck.message ||
    (quiet
      ? "Main muted"
      : playing
        ? route
          ? deck.received
            ? "Streaming · " + playTime(deck.received / 50) + " received"
            : "Waiting for receiver…"
          : "Playing on this device"
        : a.ended
          ? "Finished"
          : a.currentTime
            ? "Paused"
            : load
              ? "Ready"
              : deck.url
                ? "Reading file…"
                : "Or drop a file here");
  $("playNote").textContent = route
    ? (route.simulated ? "Simulator · " : "") +
      route.name +
      " · 48 kHz stereo to the gateway. No local playback."
    : "Local playback only. Scan Boards to choose a stream receiver. Main level and mutes apply.";
}
function applyPlaybackMute() {
  if (!deck.gain) return;
  const silent = state.mute || state.main.outMute || deck.level <= -60;
  deck.gain.gain.value = silent
    ? 0
    : Math.min(1, amplitude(deck.level) * amplitude(state.main.level));
}
function stopPlayback(rewind = false, message = "") {
  deck.epoch++;
  deck.busy = false;
  deck.audio.pause();
  if (rewind && deck.url && deck.audio.readyState) deck.audio.currentTime = 0;
  deck.node?.port.postMessage(false);
  deck.gain?.disconnect();
  const socket = deck.socket;
  deck.socket = null;
  if (socket) socket.close();
  deck.message = message;
  if ($("playBars")) $("playBars").setAttribute("d", "");
  for (const side of ["L", "R"]) if ($("playMeter" + side)) $("playMeter" + side).style.width = "0";
  drawPlayer();
  if (message && ui.page !== "Player") notify(message);
}
function selectPlayerTarget(id) {
  stopPlayback();
  deck.target = id;
}
function loadTrack(file) {
  stopPlayback(true);
  if (deck.url) URL.revokeObjectURL(deck.url);
  deck.url = "";
  deck.name = "";
  deck.audio.removeAttribute("src");
  if (file) {
    deck.name = file.name;
    deck.url = URL.createObjectURL(file);
    deck.audio.src = deck.url;
  }
  deck.audio.load();
  render();
}
// The AudioContext is created only from a user gesture. No receiver can be
// selected by a scene. A stream failure never switches on local speakers.
async function setupOutput() {
  if (!deck.context) {
    const ctx = new AudioContext({ sampleRate: 48000 });
    const gain = ctx.createGain();
    ctx.createMediaElementSource(deck.audio).connect(gain);
    deck.context = ctx;
    deck.gain = gain;
    deck.analyser = ctx.createAnalyser();
    deck.analyser.fftSize = 8192;
    deck.analyser.smoothingTimeConstant = 0.56;
    deck.bins = new Float32Array(deck.analyser.frequencyBinCount);
    deck.split = ctx.createChannelSplitter(2);
    deck.meters = ["L", "R"].map((side, i) => {
      const meter = ctx.createAnalyser();
      meter.fftSize = 2048;
      deck.split.connect(meter, i);
      return { meter, side, samples: new Float32Array(meter.fftSize) };
    });
  }
  await deck.context.resume();
  applyPlaybackMute();
}
function openReceiver(board, epoch) {
  return new Promise((resolve, reject) => {
    const url = new URL("/api/betty/stream/" + encodeURIComponent(board.id), location.href);
    url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
    const socket = (deck.socket = new WebSocket(url));
    let ready = false;
    const timer = setTimeout(() => {
      socket.close();
      reject(Error());
    }, 4000);
    socket.onclose = socket.onerror = () => {
      clearTimeout(timer);
      if (epoch !== deck.epoch) return reject(Error());
      if (ready) stopPlayback(false, "Receiver disconnected. Playback stopped.");
      else reject(Error());
    };
    socket.onmessage = (event) => {
      if (epoch !== deck.epoch) return;
      if (!ready) {
        if (event.data !== "READY " + boardStream) {
          clearTimeout(timer);
          reject(Error());
          return;
        }
        clearTimeout(timer);
        ready = true;
        resolve();
      } else if (/^ACK [0-9]+$/.test(event.data)) {
        deck.received = Number(event.data.slice(4));
      }
    };
  });
}
async function streamOutput(board, epoch) {
  const ctx = deck.context;
  if (!ctx.audioWorklet || ctx.sampleRate !== 48000) throw Error();
  if (!deck.node) {
    await ctx.audioWorklet.addModule("./js/pcm-worklet.js");
    if (epoch !== deck.epoch) return;
    deck.node = new AudioWorkletNode(ctx, "betty-pcm", {
      channelCount: 2,
      channelCountMode: "explicit",
    });
    deck.node.connect(ctx.destination);
  }
  await openReceiver(board, epoch);
  if (epoch !== deck.epoch) return;
  deck.sent = deck.received = 0;
  deck.node.port.onmessage = ({ data }) => {
    if (epoch !== deck.epoch || deck.audio.paused) return;
    if (deck.socket?.readyState !== WebSocket.OPEN) {
      stopPlayback(false, "Receiver disconnected. Playback stopped.");
      return;
    }
    if (deck.socket.bufferedAmount > 38400 || deck.sent - deck.received >= 50) {
      stopPlayback(false, "Receiver stalled. Playback stopped.");
      return;
    }
    deck.socket.send(data);
    deck.sent++;
  };
  deck.gain.connect(deck.node);
  deck.node.port.postMessage(true);
}
async function startPlayback() {
  const epoch = ++deck.epoch;
  deck.message = "";
  deck.busy = true;
  drawPlayer();
  try {
    await setupOutput();
    if (epoch !== deck.epoch) return;
    deck.gain.disconnect();
    if (deck.target) {
      const board = playerBoard();
      if (!board) throw Error();
      await streamOutput(board, epoch);
    } else deck.gain.connect(deck.context.destination);
    if (epoch !== deck.epoch) return;
    deck.gain.connect(deck.analyser);
    deck.gain.connect(deck.split);
    await deck.audio.play();
  } catch {
    if (epoch === deck.epoch)
      stopPlayback(
        false,
        deck.target
          ? "Stream unavailable. Check the gateway and secure connection."
          : "Unable to play this file.",
      );
  } finally {
    if (epoch === deck.epoch) {
      deck.busy = false;
      drawPlayer();
    }
  }
}
function togglePlayback() {
  if (!deck.audio.paused) {
    stopPlayback();
    return;
  }
  if (!deck.url || deck.busy) return;
  if (!deck.target) {
    startPlayback();
    return;
  }
  const board = playerBoard();
  if (!board) return;
  modal(
    "Stream this file?",
    `<p>Send stereo audio from ${esc(deck.name)} to ${esc(board.name)} (${esc(board.id)}) through this gateway. ${board.simulated ? "This simulator discards the samples." : "Check the destination level first."}</p>`,
    "Start stream",
    () => {
      startPlayback();
    },
  );
}
for (const event of ["loadedmetadata", "durationchange", "timeupdate", "play", "pause", "seeked"])
  deck.audio.addEventListener(event, drawPlayer);
deck.audio.addEventListener("ended", () => stopPlayback());
deck.audio.addEventListener("error", () => {
  if (deck.url && deck.audio.error) stopPlayback(false, "Unsupported or unreadable file.");
});
window.addEventListener("pagehide", () => stopPlayback());
document.addEventListener("dragover", (e) => {
  if (e.target.closest(".player-view")) e.preventDefault();
});
document.addEventListener("drop", (e) => {
  if (!e.target.closest(".player-view")) return;
  e.preventDefault();
  const file = e.dataTransfer.files[0];
  if (file) loadTrack(file);
});

function paintPlayer(t) {
  if (t - (deck.lastMeter || 0) < 50 || !deck.analyser) return;
  deck.lastMeter = t;
  for (const { side, meter, samples } of deck.meters) {
    meter.getFloatTimeDomainData(samples);
    let peak = 0;
    for (const v of samples) peak = Math.max(peak, Math.abs(v));
    $("playMeter" + side).style.width = clamp((60 + 20 * Math.log10(peak)) / 60, 0, 1) * 100 + "%";
  }
  if (
    !$("playBars").getClientRects().length &&
    !document.querySelector(".play-spectrum")?.offsetHeight
  )
    return;
  deck.analyser.getFloatFrequencyData(deck.bins);
  const { levels } = readBins(deck.bins, deck.context.sampleRate, deck.analyser.fftSize);
  const path = levels
    .map(
      ([, db], i) =>
        `M${((i + 0.5) * 1000) / levels.length},126v-${clamp(((db + 96) * 126) / 96, 1, 126)}`,
    )
    .join("");
  $("playBars").setAttribute("d", path);
}
