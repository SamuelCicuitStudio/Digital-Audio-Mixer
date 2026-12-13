// SPDX-License-Identifier: MIT
// Run with Node.js from any directory. Produces editable, self-contained SVG artwork.
// Concept proportions in 4 drawing units per mm. Never use for fabrication.
import { writeFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import {
  body,
  limits,
  depthZones,
  columns,
  dividers,
  rows,
  analog,
  screen,
  lamps,
  monitor,
  rearFeatures,
  tx,
  panelSchedule,
} from './chassis.mjs';
const repeat = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join('\n');
const rect = (x, y, w, h, fill, r = 0, attr = '') =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" ${attr}/>`;
const dot = (x, y, r, fill, stroke = 'none', width = 1) =>
  `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${width}"/>`;
const path = (d, stroke, width = 2, fill = 'none', more = '') =>
  `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round" ${more}/>`;
const white = '#f6fbff',
  cyan = '#50d9fc',
  dark = '#112433',
  muted = '#41596a',
  sea = '#067894',
  bg = '#eef3f6',
  gold = '#ffbe60',
  green = '#66eda6';
const label = (x, y, s, n = 20, color = white, anchor = 'middle', weight = 700, space = 0.5) =>
  `<text x="${x}" y="${y}" font-family="Arial,Helvetica,sans-serif" font-size="${n}" font-weight="${weight}" fill="${color}" text-anchor="${anchor}" letter-spacing="${space}">${s}</text>`;
const g = (tx, ty, s, k = 1, extra = '') =>
  `<g transform="translate(${tx} ${ty}) scale(${k})" ${extra}>${s}</g>`;
const use = (id, x = 0, y = 0, scale = 1, extra = '') =>
  `<use xlink:href="#${id}" transform="translate(${x} ${y}) scale(${scale})" ${extra}/>`;
const def = (id, content) => `<g id="${id}">${content}</g>`;
const paint = (id) => 'url(#' + id + ')';
const grad = (id, cols, x2 = 0, y2 = 1) =>
  `<linearGradient id="${id}" x2="${x2}" y2="${y2}">${cols.map((v, i) => `<stop offset="${i / (cols.length - 1)}" stop-color="${v}"/>`).join('')}</linearGradient>`;
const paints = [
  grad('panel', ['#24282e', '#181b20', '#101317']),
  grad('edge', ['#444a51', '#1f2429', '#13171c', '#3e464d'], 1, 0),
  grad('alloy', ['#60666e', '#ccd1d5', '#fff', '#888f92', '#3a3c40', '#e3edf3', '#6e7279'], 0.45, 1),
  grad('bezel', ['#4a525c', '#15181d', '#030508', '#292d32'], 0.6, 1),
  grad('darkmetal', ['#20242b', '#4d5660', '#262b31', '#0d0e11'], 1, 0.4),
  grad('inner', ['#07090d', '#0e1014', '#363a40'], 0.6, 1),
  grad('brass', ['#935d29', '#fff1b1', '#ad7841'], 1, 0.7),
  grad('top', ['#41474d', '#191d22'], 0.6, 1),
].join('\n');
const bolt =
  dot(0, 0, 7, '#050609', '#434950') +
  dot(0, 0, 5.3, paint('darkmetal')) +
  path('M-3 0H3M0 -3V3', '#03070a', 2.2);
const flange = () =>
  path(
    'M-40 -49 H-2 Q48 -49 48 1 V40 Q48 50 37 50 H0 Q-49 50 -49 0 V-38 Q-49 -49 -40 -49Z',
    '#656c71',
    1.5,
    paint('bezel'),
  ) +
  use('bolt', -39.6, -39.6) +
  use('bolt', 39.6, 39.6);
const rim =
  dot(0, 1, 48, '#050608') +
  dot(0, 0, 42, paint('inner'), paint('alloy'), 4) +
  dot(0, 0, 36, '#07090c', '#181b20', 4);
const combo =
  flange() +
  dot(0, 0, 47, paint('inner'), '#636970', 2) +
  dot(0, 0, 42, '#050608', '#111316', 4) +
  dot(0, 0, 36, paint('darkmetal'), '#585f64', 1.3) +
  rect(-14, -65, 28, 24, paint('alloy'), 3) +
  rect(-11, -61, 22, 7, '#545960', 1) +
  [
    [-20, -12],
    [20, -12],
    [0, 23],
  ]
    .map(([x, y]) => dot(x, y, 8, '#060709', '#53575a', 2) + dot(x, y, 4.5, '#000', '#1f2429', 1.3))
    .join('') +
  dot(0, 0, 17, paint('bezel'), '#101114', 4) +
  dot(0, 0, 12, '#020304', paint('alloy'), 3) +
  dot(1, 2, 8, '#000');
const xlr =
  flange() +
  rim +
  rect(-7, -38, 14, 4, '#aaafb1', 2) +
  [
    [-17, -10],
    [17, -10],
    [0, 19],
  ]
    .map(
      ([x, y]) =>
        dot(x, y + 5, 8, '#010203', '#22262c', 2) +
        rect(x - 5.2, y - 6, 10.4, 12, paint('brass'), 2, 'data-part="pin"') +
        dot(x, y - 6, 5.2, paint('alloy')) +
        dot(x - 1, y - 7, 3.4, '#fff1bb'),
    )
    .join('');
function render(file, w, h, title, description, content, defs = '') {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${file.startsWith('print-') ? '297mm' : w}" height="${file.startsWith('print-') ? '210mm' : h}" viewBox="0 0 ${w} ${h}" role="img" aria-labelledby="title desc">
<title id="title">${title}</title><desc id="desc">${description}</desc>
<defs>${defs}</defs>\n${content}\n</svg>\n`;
  writeFileSync(new URL(file + '.svg', import.meta.url), svg);
}
const page = (num, title, w = 1500) =>
  label(60, 72, title, 38, dark, 'start', 700, -1) +
  label(w - 60, 68, 'CONCEPT   /   ' + num, 18, sea, 'end', 700, 2) +
  path(`M60 101H${w - 60}`, '#c7d1d7', 2);
const paper = (w, h) => rect(0, 0, w, h, bg);
const led = (x, y, c) =>
  g(
    x,
    y,
    dot(0, 0, 7, '#06080a', '#47494b', 1) + dot(0, 0, 5, c) + dot(-1.5, -1, 1.4, '#ffffff70'),
    1,
    'class="status-led"',
  );
const two = (n) => String(n).padStart(2, '0');
const ink = (x, y, txt, n = 23, c = dark, w = 700) => label(x, y, txt, n, c, 'start', w, 0);
const note = (x, y, t, n = 22) => ink(x, y, t, n, muted, 400);
const heading = (num, title, w, h) => paper(w, h) + page(num, title, w);
const draw = (num, name, title, w, h, description, body, art = paints) =>
  render(two(num) + '-' + name, w, h, title, description, heading(two(num), title, w, h) + body, art);
const jack =
  rect(-32, -28, 64, 56, paint('alloy'), 4) +
  path('M-26 -22H26V12H12V21H-12V12H-26Z', '#222', 1, '#040608') +
  repeat(8, (i) => rect(-20 + 5.4 * i, -22, 2.8, 15, paint('brass'), 1));
const link =
  rect(-52, -60, 104, 120, '#090d0f', 9, 'stroke="#3cbbe9" stroke-width="3"') +
  use('bolt', -39, -47) +
  use('bolt', 39, 47) +
  dot(0, 0, 45, paint('inner'), paint('alloy'), 4) +
  dot(0, 0, 40, '#071219', '#23bae5', 4) +
  use('jack', 0, 0, 0.88) +
  rect(-15, -55, 30, 11, paint('alloy'), 3);
const antenna =
  path('M-20 -12L0 -23L20 -12V12L0 23L-20 12Z', '#403224', 2, paint('brass')) +
  dot(0, 0, 15, '#433429', paint('brass'), 3) +
  dot(0, 0, 10, '#dfd3be', '#352616', 2) +
  dot(0, 0, 4, '#130f09', '#d2a160', 3);
const usb =
  rect(-24, -11, 48, 22, '#05070a', 11, 'stroke="url(#alloy)" stroke-width="5"') +
  rect(-18, -2.8, 36, 5.6, '#48b8db', 2.8);
const dc =
  dot(0, 0, 36, '#070b0e', paint('alloy'), 5) +
  dot(0, 0, 27, paint('darkmetal'), '#080d0e', 3) +
  dot(0, 0, 18, '#030508', paint('alloy'), 3) +
  dot(0, 0, 6, paint('brass'));
const rocker =
  rect(-32, -49, 64, 98, '#060709', 7, 'stroke="#485156" stroke-width="2"') +
  rect(-24, -42, 48, 84, paint('darkmetal'), 5) +
  path('M0 -31V-15', white, 3) +
  dot(0, 21, 8, 'none', white, 3);
const host =
  rect(-31, -15, 62, 30, '#03050b', 2, 'stroke="url(#alloy)" stroke-width="4"') +
  rect(-25, -11, 50, 10, '#aebfc7', 1) +
  repeat(4, (i) => rect(-18 + i * 11, -9, 5, 6, paint('brass')));
const dim = (x, y, w, s) =>
  path('M' + x + ' ' + (y - 9) + 'v18m0 -9h' + w + 'm0 -9v18', '#6b8794', 1.8) +
  label(x + w / 2, y - 12, s, 22, muted);

const rule = (y, w = 1500) => path('M60 ' + y + 'H' + (w - 60), '#c1d1d9');
const arrow = (x, y, u, v, c = sea, both = false, sw = 4) => {
  const end = (a, b, t) =>
    '<g transform="translate(' +
    a +
    ' ' +
    b +
    ') rotate(' +
    t +
    ')">' +
    path('M-12 -7L0 0L-12 7', c, sw) +
    '</g>';
  const t = (Math.atan2(v - y, u - x) * 180) / Math.PI;
  return path('M' + x + ' ' + y + 'L' + u + ' ' + v, c, sw) + end(u, v, t) + (both ? end(x, y, t + 180) : '');
};

// All housing dimensions use four units per mm, including the receiver.
// One set of connector centres drives the views, plug study and patch cords.
const mm = (n) => +(n * 4).toFixed(4);
const W = mm(body.width),
  D = mm(body.depth),
  H = mm(body.height),
  ear = mm((body.rack - body.width) / 2);
writeFileSync(new URL('panel-centres.csv', import.meta.url), panelSchedule());
// Only the outline and rack slot centres use manufacturer dimensions. Omit undimensioned screws.
const casework = (w, h) =>
  rect(0, 0, w, h, '#0b0d10', 5) +
  rect(3, 3, w - 6, h - 6, paint('panel'), 4) +
  [1, w - 13].map((x) => rect(x, 1, 12, h - 2, paint('edge'), 2)).join('');
const rowY = rows.map(mm),
  inputX = columns.slice(0, 6).map(mm),
  outputX = columns.slice(6).map(mm);
const sockets = analog
  .map(
    ({ x, y, name, rotation }) =>
      use(
        name.startsWith('IN ') ? 'combo' : 'xlr',
        mm(x),
        mm(y),
        rotation ? -1 : 1,
        'data-port="' + name + '"',
      ) + label(mm(x), mm(rotation ? 83.5 : 7.5), name, 18, name.startsWith('MAIN') ? cyan : white),
  )
  .join('');
const summary =
  rect(
    mm(screen.left),
    mm(screen.top),
    mm(screen.right - screen.left),
    mm(screen.bottom - screen.top),
    '#030811',
    5,
    'stroke="#50555b" stroke-width="2" data-control="summary"',
  ) +
  label(mm(screen.x), 86, 'M01', 20, cyan) +
  label(mm(screen.x), 104, 'LINK OK', 13) +
  label(mm(screen.x), 120, 'CUE TX', 12, green);
const phones = g(
  mm(monitor.x),
  mm(monitor.y),
  dot(0, 0, 20, paint('alloy')) +
    dot(0, 0, 15, '#06080b') +
    dot(0, 0, 8, '#010101', '#4b5057', 2) +
    label(0, 42, 'MAIN', 15),
  1,
  'data-monitor="MAIN L/R"',
);
const front =
  casework(W, H) +
  sockets +
  path(dividers.map((x) => 'M' + mm(x) + ' 21V332').join(''), cyan, 3) +
  summary +
  lamps
    .map(
      ({ x, y, name }, i) =>
        led(mm(x), mm(y), [green, green, cyan, green, green][i]) +
        label(mm(x) + 15, mm(y) + 5, name, 14, white, 'start'),
    )
    .join('') +
  phones;
const holeInset = mm((body.rack - body.slotsX) / 2),
  mountY = [H / 2 - mm(body.slotsY) / 2, H / 2 + mm(body.slotsY) / 2];
const ears = [-ear, W]
  .map((x, i) =>
    g(
      x,
      0,
      rect(0, 0, ear, H, paint('panel'), 6, 'stroke="#595f64" stroke-width="2"') +
        mountY
          .map((y) =>
            rect(
              (i ? ear - holeInset : holeInset) - 21,
              y - 13.6,
              42,
              27.2,
              '#070a0e',
              13,
              'stroke="#838a91" stroke-width="3"',
            ),
          )
          .join(''),
    ),
  )
  .join('');
const rearPorts = rearFeatures.map((p) => [p.shape, mm(p.x), p.name, p.title]);
const rearX = Object.fromEntries(rearPorts.map(([, x, name]) => [name, x])),
  rearY = mm(rearFeatures[0].y);
const rear =
  casework(W, H) +
  path('M216 61V287M790 61V287M1210 61V287M1540 61V287', '#464e57', 3) +
  rect(rearX['CONTROL / LAN'] - 56.5, rearY - 44.5, 113, 89, 'none', 7, 'stroke="#93eeca" stroke-width="3"') +
  rearPorts
    .map(
      ([shape, x, name, title]) =>
        use(shape, x, rearY, 1, 'data-port="' + name + '"') +
        label(x, 274, title, 21, shape === 'link' ? cyan : shape === 'jack' ? green : white),
    )
    .join('') +
  rect(mm(tx.left), mm(tx.top), mm(tx.right - tx.left), mm(tx.bottom - tx.top), '#080c10', 10) +
  path('M302 88H330M460 88H488', cyan, 3) +
  label(mm(tx.x), 95, 'MON TX', 20, cyan) +
  label(rearX['CONTROL / LAN'], 90, 'LAN', 20, green) +
  label(1007.6, 90, 'EXPANSION', 20, cyan) +
  label(1395.6, 90, 'POWER', 20);
const wall = casework(D, H);
const lid =
  rect(0, 0, W, D, paint('top'), 5) +
  [2, W - 14].map((x) => rect(x, 2, 12, D - 4, paint('edge'), 2)).join('') +
  [mm(body.bracket / 2), D - mm(body.bracket / 2)].map((y) => rect(10, y, W - 20, 3, '#454a50')).join('');

const core = paints + def('bolt', bolt),
  faces = core + def('combo', combo) + def('xlr', xlr) + def('front', front) + def('ears', ears),
  backs =
    core +
    def('usb', usb) +
    def('host', host) +
    def('jack', jack) +
    def('dc', dc) +
    def('link', link) +
    def('rocker', rocker) +
    def('antenna', antenna) +
    def('rear', rear),
  sides = core + def('wall', wall);
const all = faces + backs.slice(core.length) + sides.slice(core.length);
const mounted = (x, y, k, id = 'front') => g(x + ear * k, y, use('ears') + use(id), k);
const caption = (y, a, b) => ink(62, y, a, 27) + note(62, y + 43, b);
draw(
  2,
  'front',
  'Front   /   All analog audio',
  2110,
  700,
  'Left to right, twelve female combo inputs, twelve male AUX outputs, two male Main outputs and a fixed Main headphone jack. Removable ears flank the face.',
  mounted(90, 180, 1) +
    ink(169, 602, '12   /   MIC OR LINE INPUTS', 26, sea) +
    ink(951, 602, '12   /   AUX OUTPUTS', 26, sea) +
    ink(1647, 602, 'MAIN L + R', 24, sea) +
    ink(1867, 602, 'STATUS', 22, sea) +
    note(169, 648, 'XLR or 6.35 mm jack', 22) +
    note(951, 648, 'Balanced male XLR', 22) +
    note(1647, 648, 'PA pair', 22) +
    note(1867, 648, 'Main jack', 22),
  faces,
);
draw(
  3,
  'rear',
  'Rear   /   Equipment connections',
  1980,
  700,
  'Rear Wi-Fi jacks, monitor transmitter window, USB-C for the PC, USB-A host, control LAN, two dedicated audio links, DC inlet and switch.',
  use('rear', 106, 166) +
    caption(
      586,
      'USB-C to the computer   ·   USB-A to the faders   ·   Green for control   ·   Cyan for expansion',
      'Keep the rear accessible for the power switch, individual DC feeds and antenna positioning. MON TX marks a flush transmitter window.',
    ),
  backs,
);
draw(
  4,
  'enclosure',
  'Hammond RMCS19038BK1   /   Top',
  1500,
  862,
  'Unvented lid, with the front facing the viewer. Body dimensions exclude the removable flanges and connected equipment.',
  g(267, 202, lid, 0.56) +
    label(750, 162, 'REAR   /   EQUIPMENT CONNECTIONS', 21, sea) +
    label(750, 711, 'FRONT   /   ALL ANALOG AUDIO', 21, sea) +
    note(
      62,
      791,
      '431.80 × 203.44 mm body. Add clearance for plugs, cable bends, fasteners and antenna movement.',
    ),
);
draw(
  5,
  'side',
  'Hammond RMCS19038BK1   /   Sides',
  1500,
  758,
  'Unvented side profiles without the rack ears or feet. No side cables.',
  ink(63, 169, 'LEFT', 22, sea) +
    ink(787, 169, 'RIGHT', 22, sea) +
    use('wall', 61, 204, 0.8) +
    use('wall', 781, 204, 0.8) +
    label(709, 596, 'FRONT →', 18, muted, 'end') +
    ink(782, 596, '← FRONT', 18, muted) +
    caption(
      664,
      'Both sides stay clear of cables',
      '203.44 mm deep. The stock case is unvented. Test cooling in a populated rack.',
    ),
  sides,
);
// Two faces share the same sleeve, controls, edge openings and clip.
const shell = (w, h, r = 19) =>
  rect(0, 0, w, h, paint('edge'), r) +
  rect(2, 2, w - 4, h - 4, paint('panel'), r - 1, 'stroke="#737b82" stroke-width="1.6"');
const wheel = (x, y, w) =>
  rect(x, y, w, 66, '#080a0e', 6) +
  rect(x + 1, y + 4, w - 2, 58, paint('edge'), 4) +
  repeat(14, (i) => rect(x + 1, y + 6 + i * 4, w - 2, 1.5, i === 7 ? cyan : '#899096'));
const receiver = (advanced) =>
  shell(180, 260) +
  rect(10, 10, 160, 240, '#171b21', 14, 'stroke="#30373e" stroke-width="1"') +
  path('M26 27H154', cyan, 2) +
  dot(33, 49, 4, cyan) +
  label(43, 53, 'LINK', 11, white, 'start') +
  label(132, 53, 'BAT', 11, white, 'end') +
  dot(145, 49, 4, green) +
  (advanced
    ? rect(23, 70, 134, 70, '#04090f', 7, 'stroke="#343842" stroke-width="2"') +
      label(90, 101, 'IN 04', 27, cyan) +
      label(90, 124, 'VOCAL', 13)
    : '') +
  rect(23, 156, 57, 34, paint('darkmetal'), 9) +
  rect(100, 156, 57, 34, paint('darkmetal'), 9) +
  path('M46 173L56 166V180Z', white, 1.5, white) +
  path('M134 173L124 166V180Z', white, 1.5, white) +
  rect(23, 201, 134, 34, paint('darkmetal'), 9) +
  label(90, 223, 'MUTE', 14) +
  wheel(168, 64, 12);
const clip =
  shell(180, 260) +
  rect(18, 19, 144, 18, '#0d1116', 8) +
  rect(49, 49, 82, 173, '#050608', 13) +
  rect(53, 43, 74, 176, paint('edge'), 12) +
  rect(56, 47, 68, 166, paint('darkmetal'), 10) +
  rect(61, 51, 58, 22, '#14181d', 5) +
  path('M63 197H117', '#88919a', 2);
const rxSide =
  shell(60, 260, 13) +
  wheel(12, 64, 36) +
  rect(20, 172, 20, 39, paint('darkmetal'), 8, 'stroke="#697178" stroke-width="1.5"') +
  path('M30 182v7M26 186a6 6 0 1 0 8 0', white, 1.6) +
  path('M58 54h7q5 0 5 9v133l-5 17', '#646b73', 4);
const rxTop =
  shell(180, 60, 13) +
  dot(47, 30, 15, paint('alloy')) +
  dot(47, 30, 9, '#090c10') +
  label(112, 34, '3.5 mm', 13);
const rxBottom = shell(180, 60, 13) + use('usb', 90, 30, 0.82);
const rx =
  paints +
  def('usb', usb) +
  def('mini', receiver(false)) +
  def('pro', receiver(true)) +
  def('clip', clip) +
  def('rxSide', rxSide) +
  def('rxTop', rxTop) +
  def('rxBottom', rxBottom);
const combined = all + rx.slice((paints + def('usb', usb)).length);
draw(
  8,
  'receivers',
  'Receiver   /   Two display options',
  1500,
  1090,
  'Screen-free receiver and OLED receiver. Both have link and battery indicators, range arrows, mute, a side wheel and power.',
  use('mini', 106, 191, 2.55) +
    use('pro', 855, 191, 2.55) +
    ink(105, 928, 'Minimal   /   Screen-free', 31) +
    note(105, 978, 'Choose the cue in the app. The arrows', 22) +
    note(105, 1012, 'step through wireless ranges.', 22) +
    ink(854, 928, 'Advanced   /   Optional OLED', 31) +
    note(854, 978, 'Read the app’s source on the screen.', 22) +
    note(854, 1012, 'Use the arrows to review the radio range.', 22),
  rx,
);

const vertical = (x, y, w, t) =>
  '<g transform="translate(' + x + ' ' + (y + w) + ') rotate(-90)">' + dim(0, 0, w, t) + '</g>';
const detail = (x, y, t, a, b) => ink(x, y, t, 24, sea) + ink(x, y + 41, a, 24) + note(x, y + 78, b, 20);
draw(
  6,
  'connectors',
  'Connector guide',
  1850,
  1170,
  'Patch all analog inputs and outputs on the front. Connect USB, control, expansion, antennas and power at the rear.',
  ink(62, 164, 'FRONT    /    SHOW PATCH', 22, sea) +
    mounted(60, 194, 0.895) +
    detail(63, 566, 'IN 1–12', 'Female XLR or 6.35 mm jack', 'Use the app for gain and phantom status.') +
    detail(780, 566, 'AUX 1–12', 'Balanced male XLR', 'For monitors and zones.') +
    detail(
      1285,
      566,
      'MAIN L + R   /   HEADPHONES',
      'PA pair and a separate listen jack',
      'All three carry the main mix.',
    ) +
    rule(700, 1850) +
    ink(62, 759, 'REAR    /    COMPUTER, CONTROL, EXPANSION AND POWER', 22, sea) +
    use('rear', 96, 794, 0.935),
  all,
);

const plugOverlay = (xs, diameter) =>
  rowY.map((y) => xs.map((x) => dot(x, y, 2 * diameter, '#008799bd', '#87f1fe', 2)).join('')).join('');
draw(
  7,
  'dimensions',
  'Hammond RMCS19038BK1   /   Plug access',
  1840,
  1330,
  '431.80 mm wide, 203.44 mm deep and 88.34 mm high before ears. Circles show the cable shells. All clearances are provisional.',
  dim(142, 186, W * 0.88, '431.80 mm body') +
    vertical(106, 220, H * 0.88, '88.34 mm') +
    g(142, 220, use('front') + plugOverlay(inputX, 19) + plugOverlay(outputX, 19.2), 0.88) +
    ink(144, 588, '12 inputs   /   19 mm plug shells', 25) +
    ink(857, 588, '14 outputs   /   19.2 mm plug shells', 25) +
    note(144, 633, '10 mm horizontal gap between shells.') +
    note(857, 633, '9.8 mm horizontal gap between shells.') +
    rule(693, 1840) +
    dim(125, 807, D * 0.8, '203.44 mm depth') +
    use('wall', 125, 839, 0.8) +
    ink(125, 1192, '2U   /   88.90 mm rack allocation', 25, sea) +
    note(125, 1235, 'The body leaves 0.56 mm in total.') +
    detail(
      886,
      795,
      'CENTRE SPACING',
      '29 mm along each bank   ·   34 mm between rows',
      'Leave 31 mm between banks and before the Main column.',
    ) +
    detail(
      886,
      960,
      'RACK EARS',
      '482.6 mm overall width',
      'Check rail fit and case lid clearance with the actual cables.',
    ) +
    detail(
      886,
      1125,
      'HAND ACCESS',
      'Test both rows with every plug inserted',
      'Confirm boot clearance, label visibility and latch access.',
    ),
  all,
);
draw(
  9,
  'receiver-views',
  'Receiver   /   Shared controls and clip',
  1500,
  970,
  'Advanced front, rear clothing clip, right edge with volume and power, headphone outlet on top and charging below.',
  use('pro', 70, 191, 1.85) +
    use('clip', 497, 191, 1.85) +
    use('rxSide', 918, 191, 1.85) +
    use('rxTop', 1137, 235, 1.52) +
    use('rxBottom', 1137, 497, 1.52) +
    label(236, 728, 'FRONT', 21, sea) +
    label(664, 728, 'REAR   /   CLIP', 21, sea) +
    label(977, 728, 'RIGHT', 21, sea) +
    label(1272, 207, 'TOP', 20, sea) +
    label(1272, 369, 'Stereo headphones', 21, dark) +
    label(1272, 472, 'BASE', 20, sea) +
    label(1272, 631, 'USB-C charging', 21, dark) +
    rule(775) +
    caption(
      845,
      'Roll the wheel for volume. Press the lower side button for power.',
      'Use the arrows for wireless range selection. MUTE silences only these headphones. The antenna stays inside.',
    ),
  rx,
);
draw(
  10,
  'receiver-dimensions',
  'Receiver   /   Size targets',
  1500,
  905,
  'Both concepts share a 45 mm wide by 65 mm tall body and target 18 mm including the closed clip. Weight target below 80 grams.',
  use('pro', 140, 230, 2) +
    dim(140, 202, 360, '45 mm') +
    vertical(112, 230, 520, '65 mm') +
    use('rxSide', 634, 230, 2) +
    dim(634, 202, 144, '18 mm') +
    dim(634, 815, 120, '15 mm') +
    detail(878, 271, 'BODY   /   BOTH VERSIONS', '45 × 65 × 15 mm', 'Allow 3 mm more for the closed clip.') +
    detail(
      878,
      445,
      'WEIGHT TARGET',
      'Below 80 g including clip',
      'Include the rechargeable battery when weighing.',
    ) +
    detail(
      878,
      617,
      'WEAR TEST',
      'Check seated and standing use',
      'Fit, mass and clamp travel remain unverified.',
    ),
  rx,
);
draw(
  13,
  'comparison',
  'Product family   /   Same scale',
  1650,
  680,
  'Mixer without ears and two receivers at the same scale. Widths 442 and 45 mm, heights 86 and 65 mm.',
  dim(63, 194, W * 0.69, '431.80 mm without ears') +
    dim(1309, 194, 180 * 0.69, '45 mm') +
    dim(1453, 194, 180 * 0.69, '45 mm') +
    use('front', 63, 240, 0.69) +
    use('mini', 1309, 240 + (H - 260) * 0.69, 0.69) +
    use('pro', 1453, 240 + (H - 260) * 0.69, 0.69) +
    path('M56 480H1583', '#79838d', 2) +
    label(665, 539, 'MIXER   /   88.34 mm HIGH', 21, sea) +
    label(1441, 539, 'PACKS   /   65 mm HIGH', 18, sea) +
    note(
      64,
      620,
      'Receiver dimensions are targets. Rack ears, plugs, antennas and cable bends add to the installed size.',
    ),
  combined,
);
const modes = [
  ['Standard mixer', 6, 6],
  ['Recording', 9, 3],
  ['Extended input', 12, 0],
  ['Monitoring', 3, 9],
  ['Output expansion', 0, 12],
  ['Full-duplex candidate', 12, 12],
];
const inColor = '#146c52',
  outColor = '#1f61a2',
  off = '#d9e1e7';
const modeCells = (x, y, total, n, color, main = false) =>
  repeat(total, (i) =>
    g(
      x + i * 46,
      y,
      rect(0, 0, 41, 45, i < n ? color : off, 5) +
        label(20.5, 30, main ? ['L', 'R'][i] : String(i + 1), 19, i < n ? white : '#536776') +
        (i < n ? '' : path('M8 38L34 7', '#465966', 1.6)),
      1,
      'data-state="' + (i < n ? 'on' : 'off') + '"',
    ),
  );
draw(
  19,
  'allocation',
  'Software channel allocation',
  1720,
  1030,
  'Six proposed channel maps. All inputs remain inputs and all outputs remain outputs. Mains stay active.',
  ink(64, 168, 'Operating mode', 24) +
    ink(415, 168, 'INPUTS   /   12', 23, inColor) +
    ink(1029, 168, 'AUX   /   12', 23, outColor) +
    ink(1583, 168, 'MAIN', 22, outColor) +
    modes
      .map(([name, n, m], i) =>
        g(
          0,
          191 + 99 * i,
          rect(48, 0, 1634, 88, white, 9) +
            ink(68, 35, name, 24) +
            ink(68, 68, n + ' in   /   ' + m + ' AUX   /   2 main', 20, muted, 400) +
            modeCells(415, 22, 12, n, inColor) +
            modeCells(1029, 22, 12, m, outColor) +
            modeCells(1583, 22, 2, 2, outColor, true),
          1,
          'data-mode="' + i + '"',
        ),
      )
      .join('') +
    rect(48, 806, 1634, 95, dark, 10) +
    label(77, 863, 'APP   /   IN 4', 22, white, 'start') +
    [
      [green, 'Signal present'],
      [gold, 'Near limit'],
      ['#ff6d7c', 'Clip'],
      ['#ff6d7c', '48 V on'],
      ['#becbd6', 'Slashed = disabled'],
    ]
      .map(([c, t], i) => dot(323 + i * 260, 854, 9, c) + label(346 + i * 260, 863, t, 21, white, 'start'))
      .join('') +
    note(
      62,
      969,
      'Examples use consecutive slots. Full duplex needs engineering validation. Signal and phantom flags appear in software.',
    ),
);
const ribbon = (d, c = '#0bafd7', w = 12) =>
  path(d, '#041324', w + 5) +
  path(d, c, w) +
  path(d, '#ffffff42', w * 0.24, 'none', 'transform="translate(-1 -1)"');
const plug =
  dot(0, 0, 16, paint('darkmetal'), '#04070a', 2) +
  rect(-10, -3, 20, 24, paint('darkmetal'), 5) +
  rect(-8, 15, 16, 18, '#101820', 3) +
  repeat(4, (i) => rect(-8, 17 + i * 4, 16, 1.6, '#61727b', 0.4)) +
  rect(-11, 6, 22, 6, cyan, 1);
const trackColors = ['#25c3dc', '#25c3dc', '#6ecfa7', '#6ecfa7', '#ecac58', '#ecac58', '#b9a6fc', '#b9a6fc'];
const daw =
  rect(0, 0, 496, 304, '#09131f', 10, 'stroke="url(#alloy)" stroke-width="5"') +
  rect(12, 14, 472, 276, '#142637', 4) +
  label(27, 41, 'LIVE  /  USB', 15, white, 'start') +
  label(459, 41, '01:03:12.00', 16, cyan, 'end') +
  dot(252, 36, 7, '#ff6f68') +
  path('M214 29L226 36L214 43Z', green, 1, green) +
  repeat(8, (i) =>
    g(
      19,
      55 + i * 28,
      rect(0, 0, 455, 25, '#203444', 1) +
        rect(0, 0, 6, 25, trackColors[i]) +
        label(17, 17, String(i + 1).padStart(2, '0'), 14, white, 'start') +
        repeat(3, (k) => rect(54 + k * 129, 1, 125, 23, trackColors[i], 2, 'opacity=".12"')) +
        repeat(126, (j) => {
          const n =
            (1 + Math.sin(0.2 * j + i) * 0.4) *
            (2 + Math.abs(Math.sin(i * 7.5 + j * 0.69) * Math.sin(j * 0.37)) * 6);
          return path('M' + (59 + j * 3.03) + ' ' + (12 - n) + 'v' + n * 2, trackColors[i], 1.5);
        }),
    ),
  ) +
  path('M218 50V280', '#f8fcfa', 2);
const laptopBase =
  path('M-17 303H513L540 337H-44Z', '#232832', 2, paint('alloy')) +
  path('M11 307H485L497 324H-1Z', '#41484b', 1, '#1b2329') +
  repeat(19, (i) => path('M' + (15 + 25 * i) + ' 309v14', '#66717a', 1.2)) +
  rect(192, 327, 112, 8, '#959fa6', 3) +
  rect(-44, 337, 584, 7, paint('darkmetal'), 3);
const laptop = daw + laptopBase;
const topo = (count, master, y) => {
  const step = 235,
    beg = 750 - (step * (count - 1)) / 2;
  return g(
    0,
    y,
    repeat(count, (i) => {
      const x = beg + i * step,
        m = i === master - 1;
      return g(
        x,
        0,
        rect(-89, -70, 178, 140, m ? '#075974' : dark, 11) +
          label(0, -31, 'M' + (i + 1), 26) +
          label(0, 6, m ? 'MASTER' : 'LINKED', 19, m ? white : cyan) +
          label(-68, 47, 'A', 17) +
          label(68, 47, 'B', 17) +
          (i < count - 1 ? arrow(90, 40, step - 90, 40, sea, true, 3) : '') +
          (m ? arrow(0, -73, 0, -113, '#7550a0', true, 3) + label(0, -131, 'USB · PC', 21, '#7550a0') : ''),
        1,
        'data-node="' + (i + 1) + '" data-role="' + (m ? 'master' : 'linked') + '"',
      );
    }),
    1,
    'data-topology="' + count + '"',
  );
};
draw(
  20,
  'daisy',
  'Daisy chain with the master at one end',
  1500,
  1020,
  'Two and six identical mixers with the USB master at the first position. Each link carries bidirectional synchronized audio and control.',
  ink(62, 170, 'TWO MODULES', 21, sea) +
    topo(2, 1, 310) +
    rule(434) +
    ink(62, 498, 'SIX MODULES   /   MAXIMUM', 21, sea) +
    topo(6, 1, 653) +
    ink(62, 818, 'Automatic discovery', 28) +
    note(
      62,
      867,
      'Identify neighbors on A and B, collect stable unit IDs and assign channel slots in the control app.',
    ) +
    note(
      62,
      910,
      'Use one USB-C connection for the group. Leave the unused expansion ports at each end open.',
    ) +
    note(62, 952, 'The engineer should see one set of channel names on the phone, tablet and computer.'),
);
draw(
  21,
  'middle',
  'Master in the middle',
  1500,
  1020,
  'The same chain with the computer on unit two of three or unit three of six. Both links on the master forward audio.',
  ink(62, 170, 'THREE MODULES', 21, sea) +
    topo(3, 2, 310) +
    rule(434) +
    ink(62, 498, 'SIX MODULES   /   MAXIMUM', 21, sea) +
    topo(6, 3, 653) +
    ink(62, 818, 'One coordinator, two branches', 28) +
    note(
      62,
      867,
      'M3 receives from M2 on LINK A and M4 on LINK B. Keep the CONTROL port free for LAN access.',
    ) +
    note(62, 910, 'The longest route to M3 spans three links. An end-to-end route can still span five.') +
    note(62, 952, 'The chain has no return cable. Test discovery with the computer in either position.'),
);
const faders = (n, h = 149) =>
  repeat(n, (i) => {
    const v = [0.7, 0.57, 0.6, 0.88, 0.63, 0.36, 0.39, 0.75][i];
    return g(
      i * 55,
      0,
      rect(0, 0, 51, h + 72, '#1f3042', 4) +
        rect(1, 0, 49, 5, trackColors[i], 2) +
        label(25, 27, i < 6 ? '0' + (i + 1) : ['L', 'R'][i - 6], 16, white) +
        rect(7, 37, 10, h, '#0f141d', 2) +
        repeat(16, (k) =>
          rect(
            8,
            38 + ((15 - k) * h) / 16,
            8,
            h / 16 - 2,
            k / 16 > v ? '#13202d' : k > 13 ? '#ff6750' : k > 10 ? gold : green,
          ),
        ) +
        rect(31, 37, 5, h, '#091523', 2) +
        repeat(9, (k) => path('M22 ' + (42 + (k * (h - 10)) / 8) + 'h4', '#758696', 1)) +
        rect(23, 28 + (1 - v) * h, 22, 24, paint('alloy'), 4) +
        path('M24 ' + (40 + (1 - v) * h) + 'h19', '#141618', 3) +
        rect(6, h + 46, 39, 19, i === 3 ? '#0a829c' : '#35495e', 3) +
        label(26, h + 60, 'CUE', 11, white),
    );
  });
const graph =
  rect(0, 0, 380, 110, '#102332', 4) +
  repeat(10, (i) => path('M' + i * 38 + ' 0v110', '#2c3d4b', 1)) +
  repeat(5, (i) => path('M0 ' + (i * 22 + 11) + 'h380', '#2c3d4b', 1)) +
  path('M2 96C35 96 28 44 71 44 S95 73 132 73 S181 22 225 22 S292 55 324 55H376', cyan, 3) +
  [
    [71, 44],
    [132, 73],
    [225, 22],
    [324, 55],
  ]
    .map(([x, y]) => dot(x, y, 6, cyan, '#fff', 1.5))
    .join('');
const tablet =
  rect(0, 0, 430, 344, '#070d14', 23, 'stroke="url(#alloy)" stroke-width="6"') +
  label(26, 40, 'PARAMETRIC EQ', 17, white, 'start') +
  label(405, 40, '04', 18, cyan, 'end') +
  g(25, 56, graph) +
  g(40, 179, faders(6, 63), 1.08);
const phone =
  rect(0, 0, 213, 376, '#060b12', 28, 'stroke="url(#alloy)" stroke-width="6"') +
  rect(10, 11, 193, 355, '#122336', 22) +
  rect(78, 18, 55, 6, '#030508', 3) +
  label(26, 60, '04   Vocal', 23, white, 'start') +
  rect(25, 79, 162, 6, '#182f43', 2) +
  rect(25, 79, 123, 6, green, 2) +
  label(24, 118, 'GAIN', 15, white, 'start') +
  label(191, 118, '+24 dB', 16, cyan, 'end') +
  label(24, 153, '48 V', 15, white, 'start') +
  label(191, 153, 'ON', 16, '#ff7a84', 'end') +
  label(24, 188, 'COMP', 15, white, 'start') +
  label(191, 188, '3 : 1', 16, cyan, 'end') +
  g(25, 204, graph, 0.425) +
  rect(24, 268, 165, 40, '#0b7b95', 10) +
  label(106, 294, 'MAIN L + R', 17) +
  rect(26, 334, 161, 5, '#37455b', 2) +
  rect(26, 334, 79, 5, cyan, 2) +
  dot(105, 336, 8, white);
const cans =
  path('M16 150V111a105 105 0 0 1 210 0v39', '#1a1c21', 19) +
  path('M16 145V111a105 105 0 0 1 210 0v34', '#818e95', 5) +
  path('M32 58a104 104 0 0 1 178 0', '#202b31', 28) +
  repeat(2, (i) =>
    g(
      24 + i * 185,
      127,
      rect(-19, 8, 57, 107, paint('darkmetal'), 26) +
        rect(i ? -30 : 19, -1, 49, 128, paint('bezel'), 19) +
        rect(i ? -33 : 61, 6, 10, 111, '#16191e', 5),
    ),
  );
const mic =
  rect(-24, -66, 48, 147, paint('edge'), 13) +
  rect(-34, 56, 68, 79, paint('darkmetal'), 31, 'stroke="#161d25" stroke-width="3"') +
  repeat(9, (i) => path('M-27 ' + (69 + i * 6) + 'h54', '#969da4', 1.8)) +
  repeat(8, (i) => path('M' + (-24 + i * 7) + ' 67v52', '#7c848b', 1)) +
  rect(-36, 90, 72, 9, '#1b242e', 4) +
  rect(-25, 35, 50, 8, '#52616c') +
  rect(-17, -93, 34, 55, paint('darkmetal'), 4);
const pa =
  rect(0, 0, 128, 212, paint('panel'), 14) +
  rect(13, 15, 102, 59, '#07090b', 16) +
  dot(64, 44, 18, paint('inner'), '#313945', 2) +
  dot(64, 140, 53, '#0f1113', '#515c62', 2) +
  dot(64, 140, 45, paint('inner'), '#090b0e', 7) +
  dot(64, 140, 21, paint('bezel')) +
  rect(58, 212, 12, 46, '#25272c');
const wifi =
  path('M-34 -32Q0 -61 34 -32M-23 -20Q0 -40 23 -20M-12 -9Q0 -19 12 -9', sea, 5) + dot(0, 2, 4, sea);
const button = (x, y, w, s, c = '#304354') =>
  rect(x, y, w, 27, c, 4, 'stroke="#071520" stroke-width="1.5"') + label(x + w / 2, y + 19, s, 14);
const surface =
  rect(0, 0, 1010, 576, paint('darkmetal'), 24) +
  rect(18, 12, 974, 550, paint('panel'), 16) +
  repeat(8, (i) =>
    g(
      39 + i * 102,
      38,
      rect(0, 0, 93, 490, '#141c26', 6) +
        rect(8, 6, 77, 36, '#0c3c4c', 3) +
        label(46, 30, i === 3 ? 'VOX 04' : 'CH ' + two(i + 1), 16, cyan) +
        dot(46, 87, 30, paint('darkmetal'), '#060809', 4) +
        path('M46 62v13', white, 3) +
        button(9, 137, 74, 'MUTE', i === 6 ? '#af3646' : '#354351') +
        button(9, 171, 74, 'SOLO', i === 3 ? '#995a08' : '#354351') +
        button(9, 205, 74, 'SELECT', i === 3 ? '#057893' : '#354351') +
        rect(50, 256, 9, 206, '#05090b', 4) +
        repeat(20, (k) =>
          rect(
            15,
            454 - k * 10,
            14,
            7,
            k > 13 + (i % 6) ? '#2b3442' : k > 17 ? '#ef626d' : k > 13 ? gold : green,
            2,
          ),
        ) +
        repeat(10, (j) => path('M69 ' + (262 + j * 21) + 'h12', '#9da9b3', 1.6)) +
        g(
          54,
          [327, 300, 388, 282, 330, 362, 419, 310][i],
          rect(-19, -28, 38, 57, paint('alloy'), 6) + path('M-16 0H16', '#082333', 5),
          1,
          'data-fader="' + (i + 1) + '"',
        ),
    ),
  ) +
  label(919, 96, 'BANK', 19, cyan) +
  button(869, 122, 98, 'PREVIOUS') +
  button(869, 161, 98, 'NEXT') +
  label(919, 289, '01 – 08', 20) +
  rect(870, 320, 96, 40, '#0c3c4c', 5) +
  label(918, 346, 'LINKED', 16, green);

// The second view shows the same six modules from behind, with B joined to the next A.
const z = 0.43,
  sy = 192,
  sx = 1028,
  rackStep = mm(2 * body.rackUnit) * z;
const groupFaces = repeat(5, (i) => def('front' + (i + 2), front.replace('>M01<', '>M0' + (i + 2) + '<')));
const faceId = (i) => (i ? 'front' + (i + 1) : 'front');
const stack = repeat(6, (i) =>
  g(
    0,
    sy + i * rackStep,
    ink(48, (H * z) / 2 + 8, 'M' + (i + 1), 23, i === 0 ? sea : dark) +
      mounted(113, 0, z, faceId(i)) +
      use('rear', sx, 0, z),
    1,
    'data-module="' + (i + 1) + '"',
  ),
);
const jumpers = repeat(5, (i) => {
  const y = sy + i * rackStep + rearY * z,
    xb = sx + rearX['LINK B'] * z,
    xa = sx + rearX['LINK A'] * z;
  return g(
    0,
    0,
    ribbon(
      'M' + xb + ' ' + y + 'c0 77 -' + (xb - xa) + ' 77 -' + (xb - xa) + ' ' + rackStep,
      i % 2 ? '#4aabff' : '#2bcad5',
      7,
    ) +
      use('plug', xb, y, 0.59) +
      use('plug', xa, y + rackStep, 0.59),
    1,
    'data-cable="B' + (i + 1) + '-A' + (i + 2) + '"',
  );
});
draw(
  16,
  'stack',
  'Six modules   /   One rack, two views',
  1910,
  1530,
  'Six 2U positions, front and rear. Five dedicated expansion cables join B to the next A. M1 connects to a single PC.',
  ink(115, 155, 'FRONT   /   72 INPUTS, 72 AUX AND 12 MAIN OUTPUTS', 21, sea) +
    ink(1028, 155, 'REAR   /   FIVE LINKS AND ONE USB-C CABLE', 21, sea) +
    stack +
    jumpers +
    g(1359, 1180, laptop, 0.77) +
    ribbon(
      'M' +
        (sx + rearX['USB-C'] * z) +
        ' ' +
        (sy + rearY * z) +
        'H985Q972 266 972 281V1420Q972 1439 991 1439H1327',
      '#8e62ba',
      7,
    ) +
    detail(
      112,
      1201,
      'INSTALLATION',
      'Six identical modules   /   12U nominal',
      'Allow extra rack space for cable support and cooling.',
    ) +
    detail(112, 1366, 'REAR CABLES', 'LINK B → LINK A', 'Leave A1 and B6 free. Power each unit separately.') +
    ink(1022, 1245, 'M1   /   MASTER', 22, sea) +
    ink(1022, 1291, 'USB-C 3.0 to PC', 26) +
    note(1022, 1340, 'One group in the DAW.', 20),
  all + groupFaces + def('plug', plug),
);
const cuePhone =
  shell(270, 488, 32) +
  rect(9, 10, 252, 468, '#102130', 25) +
  rect(99, 20, 72, 7, '#090b0e', 3) +
  label(25, 69, 'Private cue', 25, white, 'start') +
  label(25, 105, 'RECEIVER  01', 17, cyan, 'start') +
  ['IN 04   Vocal', 'AUX 02   Band', 'Main L + R', 'Personal 1']
    .map(
      (t, i) =>
        rect(22, 130 + i * 57, 227, 49, i ? '#203649' : '#026782', 10) +
        label(36, 162 + i * 57, t, 19, white, 'start') +
        (i ? '' : path('M212 156l6 6 13 -16', green, 3)),
    )
    .join('') +
  label(25, 393, 'Pre-fader', 18, white, 'start') +
  label(244, 393, 'PFL', 17, cyan, 'end') +
  rect(23, 416, 222, 37, '#253945', 7) +
  label(134, 441, 'Edit channel', 17);
const headset = (x, y, k) => g(x, y, cans, k);
const monitorPair = (x, y, kind) =>
  g(
    x,
    y,
    use(kind) +
      headset(302, 24, 0.9) +
      ribbon('M47 0v-21q0 -10 11 -10h173q16 0 16 16v190q0 18 18 18h57', dark, 5) +
      rect(42, -16, 10, 17, paint('darkmetal'), 3),
  );
draw(
  17,
  'listening',
  'Main monitoring and a private receiver cue',
  1600,
  1170,
  'The mixer jack and direct playback on a phone or computer are fixed to Main L and R. In the other mode the phone controls the mixer while audio travels directly from the mixer to a receiver and wired headphones.',
  ink(61, 170, '01    /    MAIN L + R ONLY     ·     MIXER JACK, PHONE OR COMPUTER', 23, sea) +
    use('front', 65, 280, 0.263) +
    arrow(557, 324, 785, 324, sea) +
    label(670, 298, 'Main L + R', 20, sea) +
    label(670, 367, 'Wi-Fi or LAN', 19, muted) +
    g(825, 197, phone, 0.72) +
    label(1014, 337, 'OR', 20, muted) +
    g(1090, 246, laptop, 0.46) +
    headset(1415, 255, 0.52) +
    ribbon('M1337 399H1375v-24h47', dark, 4) +
    headset(656, 383, 0.34) +
    ribbon('M904 468v16H666v-39', dark, 4) +
    headset(544, 391, 0.34) +
    ribbon('M495 350h26v101h32', dark, 4) +
    note(
      63,
      542,
      'The front MAIN jack and the phone or PC monitor always play the stereo mains. Receiver selections leave all three unchanged.',
    ) +
    rule(590, 1600) +
    ink(61, 657, '02    /    SELECTABLE AUDIO     ·     DEDICATED RECEIVER ONLY', 23, sea) +
    g(73, 704, cuePhone, 0.68) +
    arrow(278, 854, 456, 854, '#8655a3', true) +
    label(367, 824, 'Select cue', 20, '#734085') +
    label(367, 895, 'Control only', 18, muted) +
    use('front', 488, 815, 0.228) +
    arrow(916, 854, 1091, 854, sea) +
    label(1000, 824, 'Audio', 20, sea) +
    label(1000, 895, 'Wireless', 18, muted) +
    g(1117, 757, monitorPair(0, 0, 'pro'), 0.81) +
    note(
      63,
      1108,
      'The mixer sends the selected source to the belt unit. Use the app to change feeds. The pack only receives audio.',
    ),
  combined,
);

const keys =
  rect(0, 0, 222, 103, paint('panel'), 7) +
  repeat(14, (i) => rect(7 + i * 15, 37, 14, 59, '#f0f3f6', 1)) +
  [1, 2, 4, 5, 6, 8, 9, 11, 12, 13].map((i) => rect(2 + i * 15, 36, 10, 35, '#05080f', 1)).join('') +
  repeat(6, (i) => dot(17 + i * 14, 20, 5, paint('alloy'))) +
  rect(160, 12, 47, 14, '#38cce2', 3);
const earpieces =
  path('M10 19C-34 -21 -12 -44 6 -44C48 -44 11 74 65 74S80 -44 122 -44C152 -44 150 -11 123 19', dark, 4) +
  [12, 119].map((x) => dot(x, 14, 19, paint('darkmetal')) + dot(x, 14, 9, sea)).join('');
const people = (x, y) =>
  g(
    x,
    y,
    dot(0, 0, 43, '#cfdfe6') +
      dot(0, -6, 18, '#526876') +
      path('M-31 29Q0 -6 31 29Q0 54 -31 29', 'none', 0, '#526876') +
      dot(-17, -5, 5, sea) +
      path('M-17 -8Q-29 -10 -22 16', dark, 3),
  );
const center = (x, y, s, c = dark, n = 22) => label(x, y, s, n, c);
draw(
  18,
  'ecosystem',
  'From stage to headphones',
  1820,
  1690,
  'Standalone mixer with microphone and keyboard to stereo PA and a musician’s wired in-ears. Up to six linked mixers with USB computer, phone and tablet, faders, a control network and dedicated wireless receivers.',
  ink(60, 166, '01   /   STANDALONE SHOW', 22, sea) +
    g(105, 369, '<g transform="rotate(180)">' + mic + '</g>', 0.84) +
    g(196, 289, keys, 0.77) +
    center(226, 496, 'Mic and keys') +
    arrow(389, 342, 537, 342) +
    center(465, 318, 'IN', sea, 19) +
    use('front', 567, 281, 0.342) +
    center(868, 496, 'One mixer') +
    arrow(1200, 287, 1410, 287) +
    center(1303, 262, 'MAIN L + R', sea, 19) +
    g(1450, 162, pa, 0.72) +
    g(1588, 162, pa, 0.72) +
    center(1732, 260, 'PA') +
    arrow(1200, 438, 1400, 438) +
    center(1298, 414, 'AUX 1', sea, 19) +
    rect(1426, 406, 122, 65, dark, 9) +
    center(1487, 447, 'IEM amp', white, 18) +
    path('M1548 438H1625', dark, 4) +
    g(1633, 436, earpieces, 0.48) +
    people(1755, 439) +
    center(1590, 524, 'Musician   /   wired in-ears', dark, 20) +
    rule(568, 1820) +
    ink(60, 629, '02   /   CONTROL AND RECORDING', 22, sea) +
    g(80, 748, phone, 0.47) +
    g(223, 738, tablet, 0.57) +
    g(251, 695, wifi, 0.62) +
    center(279, 991, 'Phone and tablet') +
    arrow(495, 828, 617, 828, '#805398', true) +
    center(555, 793, 'Wi-Fi', muted, 20) +
    use('rear', 661, 769, 0.34) +
    center(960, 968, 'Master   /   rear panel') +
    g(1349, 681, laptop, 0.69) +
    ribbon('M768 829H736V692H1289Q1305 692 1305 707V908H1324', '#875dba', 6) +
    center(1532, 970, 'USB 3.0   /   One DAW device') +
    g(72, 1060, surface, 0.46) +
    ribbon('M474 1062V1016H625Q640 1016 640 1000V843H823V829', '#368270', 6) +
    center(305, 1364, 'USB-A   /   Motorized faders') +
    ink(688, 1103, 'One mixer or a chain of up to six', 25) +
    repeat(
      6,
      (i) =>
        use(faceId(i), 690 + i * 175, 1159, 0.086) +
        (i === 5 ? '' : path('M' + (842 + i * 175) + ' 1174h23', sea, 4)) +
        center(766 + i * 175, 1239, 'M' + (i + 1), i ? muted : sea, 18),
    ) +
    note(689, 1306, 'Five B-to-A jumpers. Use the green CONTROL jack for a wired network.', 21) +
    rule(1405, 1820) +
    ink(60, 1461, '03   /   MONITORING', 21, sea) +
    ink(60, 1535, 'Main L + R only', 25) +
    note(60, 1576, 'Mixer jack, phone and PC.', 21) +
    note(60, 1611, 'Choose private feeds for packs only.', 21) +
    g(550, 1494, monitorPair(0, 0, 'pro'), 0.56) +
    center(965, 1556, 'Engineer', dark, 21) +
    center(965, 1590, 'Vocal cue', muted, 19) +
    use('mini', 1180, 1494, 0.56) +
    path('M1206 1494v-18h97q15 0 15 16v67h77', dark, 4) +
    g(1400, 1550, earpieces, 0.61) +
    people(1536, 1557) +
    center(1665, 1541, 'Musician', dark, 21) +
    center(1665, 1576, 'Personal mix', muted, 19) +
    center(1665, 1609, 'Wireless', sea, 18),
  combined + groupFaces,
);
draw(
  22,
  'surface',
  'Motorized control surface',
  1800,
  1060,
  'Eight motor faders and USB-A control with a compatible external surface. Motor feedback and software display the same changes.',
  g(65, 176, surface, 0.96) +
    use('rear', 1112, 242, 0.36) +
    ribbon('M937 178V139H1321V306H1283', sea, 7) +
    rect(1275, 301, 16, 10, dark, 3) +
    ink(1137, 561, 'USB-A host   /   control and feedback', 25, sea) +
    note(1137, 607, 'A matching surface can also use CONTROL over LAN.') +
    ink(1137, 678, 'One set of settings', 25, sea) +
    note(1137, 721, 'Keep live audio independent of the controller.') +
    rule(772, 1800) +
    ['Surface', 'Mixer settings', 'Phone + PC']
      .map((s, i) => rect(80 + i * 610, 811, 420, 79, dark, 8) + label(290 + i * 610, 860, s, 26))
      .join('') +
    arrow(517, 850, 670, 850, sea, true) +
    arrow(1127, 850, 1280, 850, sea, true) +
    note(
      77,
      950,
      'Candidates include standard MIDI, MIDI Learn mappings, Mackie Control Universal, OSC and HUI if needed.',
    ) +
    note(
      77,
      998,
      'Test moving faders, bank changes, displays and button feedback for each controller before claiming support.',
    ),
  backs,
);

// Two A4 sheets share a strip of the same full-scale front and rear artwork.
// Align the crosses at 217.4 mm on the body, between AUX 1 and AUX 2.
const fullSize = (file, title, content, art) =>
  render(
    file,
    1188,
    840,
    title,
    'A4 landscape. Print at actual size. Check the 50 mm reference. For mock-ups only.',
    rect(0, 0, 1188, 840, white) +
      ink(74, 56, title, 17) +
      dim(773, 62, 200, '50 mm') +
      content +
      ink(
        216,
        802,
        'A4 landscape   /   Actual size   /   Check the bar before use   /   Concept only',
        15,
        muted,
      ),
    art,
  );
const tileWidth = 1044,
  trimX = mm((columns[6] + columns[7]) / 2);
function panelTile(right) {
  const origin = right ? W + ear - tileWidth : -ear;
  const cross = 72 + trimX - origin;
  const align = (y) => path('M' + (cross - 9) + ' ' + y + 'h18m-9 -9v18', dark, 1.7);
  const window = (y, scene) =>
    '<svg x="72" y="' +
    y +
    '" width="' +
    tileWidth +
    '" height="' +
    H +
    '" viewBox="' +
    origin +
    ' 0 ' +
    tileWidth +
    ' ' +
    H +
    '" overflow="hidden">' +
    scene +
    '</svg>';
  fullSize(
    right ? 'print-right' : 'print-panels',
    right
      ? '2   /   Right ends    ·    Trim at crosses and overlay sheet 1'
      : '1   /   Left ends    ·    Align crosses with sheet 2',
    window(74, use('ears') + use('front')) + window(430, use('rear')) + align(62) + align(796),
    faces + backs.slice(core.length),
  );
}
panelTile(false);
panelTile(true);
fullSize(
  'print-sides',
  '3   /   Side walls and receiver faces',
  use('wall', 72, 74) +
    use('wall', 72, 430) +
    use('mini', 922, 94) +
    use('pro', 922, 460) +
    ink(924, 398, 'MINIMAL', 15) +
    ink(924, 757, 'ADVANCED', 15),
  sides + rx.slice(paints.length),
);

assert.equal((front.match(/data-port=/g) || []).length, 26);
assert.equal((front.match(/href="#combo"/g) || []).length, 12);
assert.equal((front.match(/href="#xlr"/g) || []).length, 14);
assert.equal((front.match(/class="status-led"/g) || []).length, 5);
assert.equal(new Set(rearPorts.map((p) => p[2])).size, 9);
assert.equal((stack.match(/data-module=/g) || []).length, 6);
assert.equal((jumpers.match(/data-cable=/g) || []).length, 5);

// The front spans both rails. Remove the two ears for table use.
const screws = [holeInset, W + 2 * ear - holeInset]
  .map((x) => mountY.map((y) => use('bolt', x, y, 2.35)).join(''))
  .join('');
const gear = rect(-14, -6, 1958, H + 12, '#090c10', 8) + g(ear, 0, use('ears') + use('front')) + screws;
draw(
  23,
  'rack',
  'Rack installation   /   Front and top',
  1540,
  1180,
  'Removable ears support a full-width mixer. All stage audio routes out the front. Allow clearance at the rear for equipment cables and antennas.',
  dim(75, 186, 1930.4 * 0.72, '19 in   /   482.6 mm across the ears') +
    g(74, 232, gear, 0.72) +
    label(294, 536, 'IN 1–12', 22, sea) +
    label(882, 536, 'AUX 1–12', 22, sea) +
    label(1244, 536, 'MAIN L + R', 22, sea) +
    label(1395, 536, 'STATUS', 17, sea) +
    rule(581, 1540) +
    g(
      64,
      716,
      g(ear, 0, lid) +
        rect(0, D - 10, W + 2 * ear, 25, paint('edge'), 5) +
        repeat(6, (i) => path('M' + (ear + inputX[i]) + ' ' + (D + 15) + 'v105', sea, 15)) +
        repeat(7, (i) => path('M' + (ear + outputX[i]) + ' ' + (D + 15) + 'v105', '#286ab0', 15)) +
        rearPorts
          .filter((q) => q[2] !== 'POWER')
          .map(([, x]) => path('M' + (ear + W - x) + ' 0v-103', muted, 14))
          .join('') +
        label(965, 410, '431.80 × 203.44 mm', 46, white),
      0.395,
    ) +
    label(446, 647, 'REAR    /    EQUIPMENT LEADS', 19, sea) +
    label(446, 1130, 'FRONT    /    STAGE AUDIO', 19, sea) +
    detail(
      954,
      689,
      '2U   /   RMCS19038BK1',
      '88.34 mm body height',
      'Check rack rails and fixing clearances.',
    ) +
    detail(
      954,
      851,
      'FRONT ACCESS',
      'Separate input and output looms',
      'Keep release tabs and the screen visible.',
    ) +
    detail(
      954,
      1013,
      'REAR ACCESS',
      'Route the permanent wiring here',
      'Check antenna swing and cable bends.',
    ),
  faces,
);
const tuning = receiver(true).replace('>IN 04<', '>B<').replace('>VOCAL<', '>RANGE<');
const arrowHint = (x, y, k) =>
  g(x, y, rect(17, 150, 146, 46, 'none', 12, 'stroke="#50d9fc" stroke-width="3"'), k);
draw(
  24,
  'range',
  'Choose the feed and set the radio range',
  1620,
  1060,
  'The phone sets input four for receiver one. Use the receiver arrows for a compatible regional range. The source stays on input four. The mixer headphone jack remains on the main mix.',
  ink(68, 172, '01     /     APP', 22, sea) +
    ink(577, 172, '02     /     RECEIVER', 22, sea) +
    ink(1091, 172, '03     /     LISTEN', 22, sea) +
    g(105, 212, cuePhone, 0.9) +
    g(606, 220, tuning, 1.63) +
    arrowHint(606, 220, 1.63) +
    use('pro', 1136, 220, 1.63) +
    arrow(402, 439, 538, 439, sea) +
    arrow(943, 439, 1079, 439, sea) +
    ink(69, 720, 'Select the source', 28) +
    ink(578, 720, 'Match the range', 28) +
    ink(1092, 720, 'Check the cue', 28) +
    note(69, 768, 'Send IN 04 to Receiver 01.', 21) +
    note(69, 803, 'Only the app chooses the mix.', 21) +
    note(578, 768, 'Use the arrows for the same range', 21) +
    note(578, 803, 'as the mixer’s monitor transmitter.', 21) +
    note(1092, 768, 'When LINK returns, the screen shows', 21) +
    note(1092, 803, 'the same vocal. Set volume locally.', 21) +
    rect(62, 861, 1495, 130, dark, 13) +
    label(95, 914, 'Mixer jack, phone and PC monitoring   /   Always Main L + R', 25, white, 'start') +
    label(
      95,
      957,
      'Range B is an example label. Available ranges depend on the region. A range change can interrupt headphone audio.',
      21,
      cyan,
      'start',
    ),
  rx,
);

const capacity = repeat(6, (i) => {
  const n = i + 1;
  return g(
    0,
    211 + 98 * i,
    rect(56, 0, 1388, 86, white, 9) +
      center(149, 53, String(n), dark, 28) +
      repeat(n, (k) => rect(209 + k * 39, 24, 34, 39, sea, 3)) +
      [12 * n, 12 * n, 2 * n, 14 * n, n - 1]
        .map((value, k) =>
          center(
            [556, 742, 951, 1160, 1350][k],
            52,
            String(value),
            k === 0 ? inColor : k === 4 ? dark : outColor,
            28,
          ),
        )
        .join(''),
    1,
    'data-size="' + n + '"',
  );
});
draw(
  25,
  'scale',
  'One to six modules   /   Physical capacity',
  1500,
  984,
  'Six complete mixers provide 72 input sockets and 84 XLR outputs. Every module also has a stereo Main listening jack.',
  ['MODULES', 'INPUTS', 'AUX', 'MAIN L + R', 'ALL XLR OUT', 'LINKS']
    .map((title, i) => center([153, 556, 742, 951, 1160, 1350][i], 172, title, muted, 20))
    .join('') +
    capacity +
    ink(62, 860, 'The master counts as one of the six.', 26) +
    note(
      62,
      908,
      'The extra MAIN listening jack mirrors the stereo mains. Active channels and independent mixes remain unverified.',
    ),
);

// Packaging drawing. The rear terminal envelopes are asymmetric about the socket axes.
const zoneColors = ['#146c59', '#205c94', '#714992', '#3a4e5a'];
const reserve = (p, c) => rect(p.left, p.top, p.right - p.left, p.bottom - p.top, c, 1);
const facePlan =
  rect(0, 0, body.width, body.height, '#cbd5df', 1) +
  rect(limits.left, limits.top, limits.right - limits.left, body.opening, '#f9fbfc') +
  analog
    .map((p, i) => {
      const k = i % 13,
        c = zoneColors[k < 6 ? 0 : k < 12 ? 1 : 2];
      return (
        reserve(p, c) +
        dot(p.x, p.y, 9.65, 'none', '#ffffff85', 0.36) +
        label(p.x, p.y + 1.7, k === 12 ? p.name.at(-1) : p.name.split(' ')[1], 5, white, 'middle', 700, 0)
      );
    })
    .join('') +
  reserve(screen, dark) +
  lamps.map((p) => reserve(p, dark)).join('') +
  dot(monitor.x, monitor.y, 5, dark) +
  columns.map((x) => label(x, 8.8, x.toFixed(1), 4.9, dark, 'middle', 700, 0)).join('') +
  label(screen.x, 26, '24 × 16', 4.3, white, 'middle', 700, 0) +
  label(99.4, 84.5, 'INPUTS', 5.2, zoneColors[0]) +
  label(275.4, 84.5, 'AUX', 5.2, zoneColors[1]) +
  label(columns[12], 84.5, 'MAIN', 5.2, zoneColors[2]) +
  label(410, 84.5, 'STATUS', 4.4, dark);
const profileScale = 5.4;
const section = g(
  151,
  737,
  rect(0, 0, 70, body.height, '#d0d9e1', 1) +
    rect(0, limits.top, 70, body.opening, white) +
    [0, 13]
      .map((i, k) => {
        const p = analog[i],
          end = k ? p.top : p.bottom;
        return (
          rect(8, p.top, 48, p.bottom - p.top, zoneColors[0], 1) +
          rect(8, k ? end : end - 3.5, 48, 3.5, '#ffbd65') +
          path('M4 ' + p.y + 'H65', '#8ca4b2', 0.28, 'none', 'stroke-dasharray="1.6 1.1"') +
          label(32, p.y - 2.3, k ? 'LOWER  /  180°' : 'UPPER  /  0°', 3.3, white, 'middle', 700, 0)
        );
      })
      .join('') +
    label(35, 8.2, 'TOP BRACKET', 3.3, muted, 'middle', 700, 0) +
    label(35, 83.1, 'BOTTOM BRACKET', 3.3, muted, 'middle', 700, 0),
  profileScale,
);
const zBar = (x, y) => {
  const scale = 3.32;
  return (
    dim(x, y - 28, body.insideDepth * scale, '198.92 inside depth') +
    depthZones
      .map((d, i) => {
        const a = x + depthZones.slice(0, i).reduce((a, b) => a + b, 0) * scale,
          w = d * scale;
        return (
          rect(a, y, w, 154, [zoneColors[0], dark, zoneColors[1]][i]) +
          label(a + w / 2, y + 65, ['FRONT', 'CENTRE', 'REAR'][i], 19, white) +
          label(a + w / 2, y + 104, Number(d.toFixed(2)).toString(), 26, white)
        );
      })
      .join('') +
    [0, body.insideDepth - body.bracket]
      .map(
        (t) =>
          rect(x + t * scale, y, body.bracket * scale, 12, gold) +
          rect(x + t * scale, y + 142, body.bracket * scale, 12, gold),
      )
      .join('') +
    dim(
      x + body.bracket * scale,
      y + 60 + 154,
      (body.insideDepth - 2 * body.bracket) * scale,
      '164.00 between bracket lines',
    )
  );
};
draw(
  26,
  'chassis',
  'Hammond RMCS19038BK1    /    19-inch, 2U',
  1680,
  1410,
  'All dimensions in millimetres. Front axes in two rows and thirteen columns. The 59.60 mm stack fits between brackets by 1.085 mm per edge before tolerances. Depth zones are design reservations.',
  ink(64, 160, 'FRONT    /    431.80 wide × 88.34 high', 26, sea) +
    label(1615, 160, 'X from left body edge    ·    Y from top    ·    mm', 21, muted, 'end') +
    g(135, 208, facePlan, 3.28) +
    rows.map((y) => label(114, 208 + y * 3.28 + 7, y.toFixed(2), 19, muted, 'end')).join('') +
    note(
      136,
      557,
      '29 mm between adjacent centres    ·    31 mm between banks    ·    34 mm between rows    ·    Rack ears omitted',
      22,
    ) +
    rule(613, 1680) +
    ink(64, 677, 'VERTICAL CLEARANCE    /    Behind the face', 25, sea) +
    section +
    vertical(114, 737 + limits.top * profileScale, body.opening * profileScale, '61.77 opening') +
    ink(563, 811, '1.085 mm', 25) +
    note(563, 845, 'to upper bracket', 19) +
    ink(563, 969, '2.00 mm', 25) +
    note(563, 1003, 'between terminals', 19) +
    ink(563, 1130, '1.085 mm', 25) +
    note(563, 1164, 'to lower bracket', 19) +
    ink(882, 677, 'DEPTH    /    203.44 outside', 25, sea) +
    zBar(882, 828) +
    note(882, 1129, 'Reserve 35 mm behind the front and 45 mm at the rear.', 21) +
    note(882, 1168, 'Gold marks the brackets at the top and bottom edges.', 21) +
    rule(1261, 1680) +
    ink(
      64,
      1321,
      'Layout limits only. Check actual brackets, fasteners, latches and terminals before cutting.',
      24,
    ) +
    note(64, 1363, 'Hammond drawing RMCS19038, details A and D   /   Nominal dimensions   /   ADR-008', 20),
  '',
);
