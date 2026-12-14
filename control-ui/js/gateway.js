// SPDX-License-Identifier: MIT
"use strict";
// An app can inject the bridge before UI startup and use its own discovery and
// controller transports. A browser only asks the gateway that served this UI.
const appBridge = () => window.BettyApp;
async function gateway(method, body) {
  const bridge = appBridge();
  const ctl = new AbortController();
  let timer;
  try {
    const timeout = new Promise((_, reject) => {
      timer = setTimeout(() => {
        ctl.abort();
        reject(Error("Controller timeout"));
      }, 5000);
    });
    const send = async () => {
      if (bridge) return bridge.request(method, body);
      const scan = method === "discover",
        write = method === "save";
      const url = scan
        ? "/api/betty/boards"
        : "/api/betty/scenes" + (method === "load" ? "/" + encodeURIComponent(body.id) : "");
      const response = await fetch(url, {
        method: write ? "POST" : "GET",
        cache: "no-store",
        redirect: "error",
        signal: ctl.signal,
        ...(write
          ? { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
          : {}),
      });
      if (!response.ok) throw Error("Gateway rejected request");
      return response.json();
    };
    return await Promise.race([send(), timeout]);
  } finally {
    clearTimeout(timer);
  }
}
function rosterGroup(raw, boards) {
  if (
    !raw ||
    !Array.isArray(raw.members) ||
    raw.members.length < 1 ||
    raw.members.length > 6 ||
    !raw.members.includes(raw.master) ||
    new Set(raw.members).size !== raw.members.length ||
    !raw.members.every((id) => boards.some((b) => b.id === id && b.flex === 12))
  )
    return null;
  return { master: raw.master, members: raw.members.slice(), scenes: raw.scenes === true };
}
const sameGroup = (a, b) =>
  !!a &&
  !!b &&
  a.master === b.master &&
  a.members.length === b.members.length &&
  a.members.every((id, i) => b.members[i] === id);
const boundGroup = () =>
  sameGroup(state.roster, fleet.group) && state.count === fleet.group.members.length;
const groupRates = (group) =>
  [48, 96, 192].filter(
    (rate) =>
      !group ||
      group.members.every((id) => fleet.boards.find((b) => b.id === id)?.rates.includes(rate)),
  );
const pcProfile = (s = state) => fleet.boards.find((b) => b.id === s.roster?.members[s.pc]);
const masterBoard = () => fleet.boards.find((b) => b.id === fleet.group?.master);
function joinBoards() {
  const group = fleet.group;
  if (!group) return;
  const rates = groupRates(group);
  if (!rates.length) return notify("No common sample rate for these boards.");
  if (boundGroup()) {
    go("Scenes");
    return;
  }
  modal(
    "Open this chain?",
    `<p>${group.members.length} × Betty · Master ${esc(masterBoard().name)}. Replace the preview with a muted 8 in / 4 out setup on each unit. Recall saved settings from Scenes.</p>`,
    "Open muted",
    () => {
      const s = demo();
      s.count = group.members.length;
      s.units = group.members.map((_, i) => unit(i));
      s.roster = clone(group);
      s.units.forEach((u, i) => {
        const b = fleet.boards.find((b) => b.id === group.members[i]);
        for (const c of u.channels) c.bands = c.bands.slice(0, b.eqBands || 0);
      });
      s.pc = group.members.indexOf(group.master);
      s.network = !!masterBoard().network;
      s.usb = !!masterBoard().usb && (s.count === 1 || s.network);
      s.rate = rates.includes(96) ? 96 : rates[0];
      restoreScene(s);
      go("Scenes");
    },
  );
}

function channelProfile(c) {
  if (!state.roster || c.i === -1) return null;
  if (!boundGroup()) return {};
  return fleet.boards.find((b) => b.id === state.roster.members[c.box]) || {};
}
function allowPhantom(c) {
  const b = channelProfile(c);
  return c.role === "input" && c.source === "Mic XLR" && (!b || b.phantom === true);
}
function eqCapacity(c) {
  const b = channelProfile(c);
  return b ? Math.min(8, b.eqBands || 0) : 8;
}
function compatibleBands(c, settings) {
  if (!settings.bands || settings.bands.length <= eqCapacity(c)) return true;
  notify("This profile accepts up to " + eqCapacity(c) + " bands.");
  return false;
}
