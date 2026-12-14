// SPDX-License-Identifier: MIT
// Local strokes in a common 24-unit view box.
"use strict";
const paths = {
  Mixer: "M5 3v6m0 5v7M12 3v11m0 5v2M19 3v2m0 5v11M2 9h6v5H2zM9 14h6v5H9zM16 5h6v5h-6z",
  Patch: "M4 4h16v16H4z M8 12a4 4 0 1 0 8 0 4 4 0 1 0-8 0M11 11h.1M13 11h.1M12 13.4h.1",
  Routing: "M3 4h5v5H3zM16 15h5v5h-5zM8 6.5h4c3 0 0 11 4 11M15 4h6v6m0-6-5 5M3 15v5h5m-5 0 5-5",
  Player:
    "M9 17V5l11-2v12M9 8l11-2M9 17a3.5 3 0 1 1-7 0 3.5 3 0 1 1 7 0M20 15a3.5 3 0 1 1-7 0 3.5 3 0 1 1 7 0",
  Boards: "M12 21a9 9 0 1 1 9-9M12 17a5 5 0 1 1 5-5M12 12l7-7M15 16h7v5h-7z",
  stop: "M5 5h14v14H5z",
  loop: "M4 10V8a3 3 0 0 1 3-3h12l-3-3m3 3-3 3M20 14v2a3 3 0 0 1-3 3H5l3 3m-3-3 3-3",
  Scenes: "M3 6h7l2 2h9v12H3zM5 3h7l2 2h5",
  System: "M3 5h18v6H3zM3 14h18v6H3zM6 8h.2M6 17h.2M16 8h2M16 17h2",
  undo: "M3 10h12a5 5 0 0 1 0 10h-4M9 4l-6 6 6 6",
  redo: "M21 10H9a5 5 0 0 0 0 10h4M15 4l6 6-6 6",
  down: "m6 9 6 6 6-6",
  next: "m9 6 6 6-6 6",
  prev: "m15 6-6 6 6 6",
  close: "M6 6l12 12M6 18 18 6",
  plus: "M5 12h14M12 5v14",
  copy: "M8 8h12v13H8zM4 16V4h12",
  mute: "M3 9h4l5-4v14l-5-4H3zM16 9l6 6m0-6-6 6",
  power: "M12 3v9M7 6a8 8 0 1 0 10 0",
  mic: "M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0zM5 10a7 7 0 0 0 14 0M12 17v5M9 22h6",
  line: "M2 12h4l3-9 5 18 3-9h5",
  send: "M4 12h15m-6-6 6 6-6 6",
  save: "M4 3h13l4 4v14H4zM8 3v6h8V3M8 20v-7h9v7",
  reset: "M4 10a8 8 0 1 1 1 7M4 4v6h6",
  eq: "M2 15C8 15 7 5 12 5s4 10 10 10M2 19h20",
  phones: "M3 16v-4a9 9 0 0 1 18 0v4M3 14h4v7H5a2 2 0 0 1-2-2zM21 14h-4v7h2a2 2 0 0 0 2-2z",
  check: "m4 12 5 5L20 6",
  trash: "M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7",
  wifi: "M2 8a16 16 0 0 1 20 0M5 12a11 11 0 0 1 14 0M8 16a6 6 0 0 1 8 0M12 20h.1",
  pause: "M8 5v14m8-14v14",
  play: "M6 4l13 8-13 8z",
  edit: "M4 16 16 4l4 4L8 20H4zM14 6l4 4",
  grid: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
};
const icon = (name, size = 18) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name]}"/></svg>`;
