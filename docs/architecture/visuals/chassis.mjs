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
// Centred 180-unit artwork, displacement of both lid faces and illustrative colour film.
export const lidMark = { size: 84, depth: 0.6, fill: 0.03 };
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
// Controls fit in the strip beyond the Main pair. Dimensions refer to the body.
export const frontFeatures = [
  ['antenna', 210.5, 10.5, 'WI-FI', 12, 12],
  ['blank', 225.5, 10.5, 'FLEX', 12, 12],
  ['jack', 217.5, 34, 'ETHERNET', 29, 34],
  ['usb', 210.5, 56, 'USB-C', 15.5, 9],
  ['phones', 209.75, 69.25, 'MAIN PHONES', 14.7, 15.2],
  ['level', 225.5, 64.5, 'PHONES LEVEL', 13, 17],
].map(([shape, x, y, name, w, h]) => ({ ...feature('front', name, x, y, w, h), shape }));
export const grips = { extension: 20, pitch: 64, reach: 35, diameter: 8, offset: 10 };
export const rearFeatures = [
  ['link', 106, 'LINK A', 27, 34],
  ['link', 138, 'LINK B', 27, 34],
  ['ac', 186, 'AC IN', 44.5, 30],
].map(([shape, x, name, w, h]) => ({
  ...feature('rear', name, x, shape === 'ac' ? 23 : body.height / 2, w, h),
  shape,
}));
const items = [...analog, ...frontFeatures, ...rearFeatures];
const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-6, a + ' vs ' + b);
export function panelSchedule() {
  assert.equal(items.length, 23);
  assert.deepEqual(
    rearFeatures.map((p) => p.name),
    ['LINK A', 'LINK B', 'AC IN'],
  );
  assert.deepEqual(
    frontFeatures.map((p) => p.name),
    ['WI-FI', 'FLEX', 'ETHERNET', 'USB-C', 'MAIN PHONES', 'PHONES LEVEL'],
  );
  assert.equal(new Set(items.map((p) => p.face + p.name)).size, items.length);
  close(
    depthZones.reduce((a, b) => a + b),
    body.insideDepth,
  );
  close(body.width + grips.extension * 2, 278);
  close((body.height - grips.pitch) / 2, 8);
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
