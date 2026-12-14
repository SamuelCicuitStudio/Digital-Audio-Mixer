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
  wall: 2.5,
  innerRadius: 3,
  panel: 1.5,
  foot: 3,
  grooveOffset: 3,
  grooveWidth: 2,
  grooveDepth: 1,
};
export const outerRadius = body.innerRadius + body.wall;
export const panelInset = body.grooveOffset + (body.grooveWidth - body.panel) / 2;
export const analogFit = { halfWidth: 12.8, outer: 12.8, terminal: 16.1, bore: 22, fixing: 3.2, pitch: 19.8 };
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
    // Rear-mounted body and pins only. The latch is outside the panel.
    const { halfWidth, outer, terminal } = analogFit;
    return feature(
      'front',
      name,
      x,
      y,
      2 * halfWidth,
      outer + terminal,
      r * 180,
      ((r ? -1 : 1) * (terminal - outer)) / 2,
    );
  }),
);
export const screen = feature('front', 'DISPLAY', 218, 15, 24, 20, 0, 2);
export const lamps = ['USB', 'LAN', 'SYNC', 'SYS', 'SIG'].map((n, i) =>
  feature('front', n, 210, 30 + i * 5.5, 4, 4),
);
export const monitor = feature('front', 'MAIN PHONES', 218, 64, 14, 13);
// Viewed from the rear. The same centreline keeps all service leads easy to trace.
// FLEX reserves access for the optional kit. The standard panel has a blank at this position.
export const rearFeatures = [
  ['antenna', 16, 'WI-FI', 'HOTSPOT', 12, 12],
  ['usb', 43, 'USB-C', 'TO PC', 16, 10],
  ['jack', 72, 'ETHERNET', 'CONTROL', 29, 34],
  ['link', 106, 'LINK A', '', 27, 34],
  ['link', 138, 'LINK B', '', 27, 34],
  ['dc', 169, 'DC IN', '', 20, 20],
  ['toggle', 195, 'POWER', 'ON / OFF', 18, 26],
  ['blank', 222, 'FLEX', 'RESERVED', 12, 12],
].map(([shape, x, name, legend, w, h]) => ({
  ...feature('rear', name, x, body.height / 2, w, h),
  shape,
  legend,
}));
const items = [...analog, screen, ...lamps, monitor, ...rearFeatures];
const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-6, a + ' vs ' + b);
export function panelSchedule() {
  assert.equal(items.length, 29);
  assert.deepEqual(
    rearFeatures.map((p) => p.name),
    ['WI-FI', 'USB-C', 'ETHERNET', 'LINK A', 'LINK B', 'DC IN', 'POWER', 'FLEX'],
  );
  assert.deepEqual(
    rearFeatures.filter((p) => p.shape === 'antenna').map((p) => p.legend),
    ['HOTSPOT'],
  );
  assert.equal(new Set(items.map((p) => p.face + p.name)).size, items.length);
  close(
    depthZones.reduce((a, b) => a + b),
    body.insideDepth,
  );
  close(body.rackUnit * 2 - body.height, 8.9);
  close(body.rackUnit * 2 - body.height - body.foot, 5.9);
  close(body.depth - 2 * (panelInset + body.panel), 130.5);
  close(body.height - 2 * body.wall, body.insideHeight);
  close(rows[0] - 16.413 - body.wall, 4.087);
  close(analog[0].top - limits.top, 7.7);
  close(limits.bottom - analog[7].bottom, 7.7);
  for (let i = 0; i < 7; i++) {
    close(analog[i + 7].top - analog[i].bottom, 1.8);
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
