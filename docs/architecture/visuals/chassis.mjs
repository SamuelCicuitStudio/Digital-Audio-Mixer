// SPDX-License-Identifier: MIT
// Hammond RMCS19038BK1. See ADR-008 for drawing sources, assumptions and release checks.
// All values in mm, looking into each face. These are packaging limits, not panel cutouts.
import assert from 'node:assert/strict';

export const body = {
  width: 431.8,
  height: 88.34,
  depth: 203.44,
  rack: 482.6,
  slotsX: 466.09,
  slotsY: 44.45,
  rackUnit: 44.45,
  insideWidth: 425.45,
  insideHeight: 84.12,
  insideDepth: 198.92,
  opening: 61.77,
  bracket: 17.46,
};
const mid = body.height / 2;
const side = (body.width - body.insideWidth) / 2 + 5;
export const limits = {
  left: side,
  right: body.width - side,
  top: mid - body.opening / 2,
  bottom: mid + body.opening / 2,
};
export const depthZones = [35, body.insideDepth - 35 - 45, 45];
export const columns = [
  26.9, 55.9, 84.9, 113.9, 142.9, 171.9, 202.9, 231.9, 260.9, 289.9, 318.9, 347.9, 378.9,
];
export const dividers = [(columns[5] + columns[6]) / 2, (columns[11] + columns[12]) / 2, 394];
export const rows = [mid - 17, mid + 17];
export const lights = ['USB', 'LAN', 'SYNC', 'SYS', 'SIG'];
// x,y locate the connector axis or the centre of a rectangular feature.
// The lower row faces the other way so the two terminal fields point toward each other.
const feature = (face, name, x, y, w, h, rotation = 0, offset = 0) => ({
  face,
  name,
  x,
  y,
  rotation,
  left: x - w / 2,
  right: x + w / 2,
  top: y - h / 2 + offset,
  bottom: y + h / 2 + offset,
});
export const analog = rows.flatMap((y, r) =>
  columns.map((x, c) => {
    const name = c === 12 ? ['MAIN L', 'MAIN R'][r] : (c < 6 ? 'IN ' : 'AUX ') + (r * 6 + (c % 6) + 1);
    return feature('front', name, x, y, 25.6, 28.8, 180 * r, r ? -1.6 : 1.6);
  }),
);
export const screen = feature('front', 'DISPLAY', 410, 24, 24, 16);
export const lamps = lights.map((name, i) => feature('front', name, 400, 35.5 + i * 5.5, 4, 4));
export const monitor = feature('front', 'MAIN PHONES', 409, 67, 10, 10);
export const tx = feature('rear', 'MON TX', 98.9, 22, 55, 10);
export const rearFeatures = [
  ['antenna', 26.9, 'WI-FI 1', 'WI-FI 1', 12, 12],
  ['usb', 78.9, 'USB-C', 'PC 3.0', 16, 10],
  ['host', 118.9, 'USB-A', 'HOST', 20, 12],
  ['jack', 166.9, 'CONTROL / LAN', 'CONTROL', 29, 23],
  ['link', 230.9, 'LINK A', 'LINK A', 27, 31],
  ['link', 272.9, 'LINK B', 'LINK B', 27, 31],
  ['dc', 331.9, 'DC IN', 'DC IN', 20, 20],
  ['rocker', 365.9, 'POWER', 'POWER', 18, 26],
  ['antenna', 404.9, 'WI-FI 2', 'WI-FI 2', 12, 12],
].map(([shape, x, name, title, w, h]) => ({ ...feature('rear', name, x, mid, w, h), shape, title }));
const items = [...analog, screen, ...lamps, monitor, ...rearFeatures, tx];
const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-6, a + ' vs ' + b);
export function panelSchedule() {
  assert.equal(items.length, 43);
  assert.equal(new Set(items.map((p) => p.face + p.name)).size, items.length);
  close(limits.right - limits.left, 415.45);
  close(body.rackUnit * 2 - body.height, 0.56);
  close(body.insideDepth - 2 * body.bracket, 164);
  close(
    depthZones.reduce((a, b) => a + b),
    body.insideDepth,
  );
  close(analog[0].top - limits.top, 1.085);
  close(limits.bottom - analog[13].bottom, 1.085);
  for (let i = 0; i < 13; i++) {
    close(analog[i + 13].top - analog[i].bottom, 2);
    if (i) close(analog[i].left - analog[i - 1].right, i % 6 ? 3.4 : 5.4);
  }
  for (const a of items.filter((p) => p.face === 'front')) {
    assert.ok(
      dividers.every((x) => a.right < x || a.left > x),
      a.name + ' crosses bank divider',
    );
  }
  for (const [i, a] of items.entries()) {
    assert.ok(
      a.left < a.x && a.x < a.right && a.top < a.y && a.y < a.bottom,
      a.name + ' axis outside reserve',
    );
    assert.ok(
      a.left >= limits.left && a.right <= limits.right && a.top >= limits.top && a.bottom <= limits.bottom,
      a.name + ' outside projected opening',
    );
    for (const b of items.slice(0, i)) {
      if (a.face !== b.face) continue;
      assert.ok(
        a.right <= b.left || a.left >= b.right || a.bottom <= b.top || a.top >= b.bottom,
        a.name + ' overlaps ' + b.name,
      );
    }
  }
  const fixed = (n) => n.toFixed(3);
  return (
    [
      'face,feature,axis_x_mm,axis_y_mm,rotation_deg,reserve_left_mm,reserve_top_mm,reserve_right_mm,reserve_bottom_mm',
      ...items.map((p) =>
        [
          p.face,
          p.name,
          fixed(p.x),
          fixed(p.y),
          p.rotation,
          ...[p.left, p.top, p.right, p.bottom].map(fixed),
        ].join(','),
      ),
    ].join('\n') + '\n'
  );
}
