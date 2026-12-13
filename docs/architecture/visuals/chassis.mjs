// SPDX-License-Identifier: MIT
// Takachi UCS, 238 x 80 x 140, R3. See ADR-008. Millimetres from each face's top left.
// Reserved rectangles include project allowances. These are not cutouts or tolerance limits.
import assert from 'node:assert/strict';
export const body = {
  width: 238,
  height: 80,
  depth: 140,
  rack: 482.6,
  rackUnit: 44.45,
  insideWidth: 227,
  insideHeight: 75,
  insideDepth: 130,
};
const marginX = (body.width - body.insideWidth) / 2,
  marginY = (body.height - body.insideHeight) / 2;
export const limits = {
  left: marginX,
  right: body.width - marginX,
  top: marginY,
  bottom: body.height - marginY,
};
export const depthZones = [35, body.insideDepth - 35 - 45, 45];
export const columns = Array.from({ length: 7 }, (_, i) => 21.2 + i * 28);
export const rows = [23, 57];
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
    const name = c === 6 ? ['MAIN L', 'MAIN R'][r] : 'I/O ' + String(6 * r + c + 1).padStart(2, '0');
    return feature('front', name, x, y, 25.6, 28.8, r * 180, r ? -1.6 : 1.6);
  }),
);
export const screen = feature('front', 'DISPLAY', 218, 16, 24, 16);
export const lamps = ['USB', 'LAN', 'SYNC', 'SYS', 'SIG'].map((n, i) =>
  feature('front', n, 210, 29 + i * 5.5, 4, 4),
);
export const monitor = feature('front', 'MAIN PHONES', 218, 64, 10, 10);
export const tx = feature('rear', 'MON TX', 61, 57, 55, 10);
export const rearFeatures = [
  ['antenna', 16, 40, 'WI-FI 1', 'WI-FI 1', 12, 12],
  ['usb', 44, 24, 'USB-C', 'PC 3.0', 16, 10],
  ['host', 74, 24, 'USB-A', 'HOST', 20, 12],
  ['jack', 112, 24, 'CONTROL / LAN', 'CONTROL', 29, 23],
  ['link', 154, 24, 'LINK A', 'LINK A', 27, 31],
  ['link', 192, 24, 'LINK B', 'LINK B', 27, 31],
  ['antenna', 222, 40, 'WI-FI 2', 'WI-FI 2', 12, 12],
  ['dc', 112, 57, 'DC IN', 'DC IN', 20, 20],
  ['rocker', 154, 57, 'POWER', 'POWER', 18, 26],
].map(([shape, x, y, name, title, w, h]) => ({ ...feature('rear', name, x, y, w, h), shape, title }));
const items = [...analog, screen, ...lamps, monitor, ...rearFeatures, tx];
const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-6, a + ' vs ' + b);
export function panelSchedule() {
  assert.equal(items.length, 31);
  assert.equal(new Set(items.map((p) => p.face + p.name)).size, items.length);
  close(
    depthZones.reduce((a, b) => a + b),
    body.insideDepth,
  );
  close(body.rackUnit * 2 - body.height, 8.9);
  close(analog[0].top - limits.top, 7.7);
  close(limits.bottom - analog[7].bottom, 7.7);
  for (let i = 0; i < 7; i++) {
    close(analog[i + 7].top - analog[i].bottom, 2);
    if (i) close(analog[i].left - analog[i - 1].right, 2.4);
  }
  for (const [i, a] of items.entries()) {
    assert.ok(a.left < a.x && a.x < a.right && a.top < a.y && a.y < a.bottom);
    assert.ok(
      a.left >= limits.left && a.right <= limits.right && a.top >= limits.top && a.bottom <= limits.bottom,
      a.name + ' outside nominal inside span',
    );
    for (const b of items.slice(0, i)) {
      if (a.face !== b.face) continue;
      assert.ok(
        a.right < b.left || a.left > b.right || a.bottom < b.top || a.top > b.bottom,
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
