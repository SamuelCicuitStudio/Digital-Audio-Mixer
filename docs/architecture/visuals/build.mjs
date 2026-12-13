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
  rows,
  analog,
  screen,
  lamps,
  monitor,
  rearFeatures,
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
  H = mm(body.height),
  D = mm(body.depth);
writeFileSync(new URL('panel-centres.csv', import.meta.url), panelSchedule());
const casework = (w, h) => rect(0, 0, w, h, '#070c11', 12) + rect(3, 3, w - 6, h - 6, paint('panel'), 10);
const sockets = analog
  .map(({ x, y, name, rotation }) => {
    const flex = name.startsWith('I/O');
    return (
      use(flex ? 'combo' : 'xlr', mm(x), mm(y), rotation ? -1 : 1, 'data-port="' + name + '"') +
      label(mm(x), mm(rotation ? 77 : 5.9), name, 14, flex ? white : cyan)
    );
  })
  .join('');
const summary =
  rect(mm(screen.left), mm(screen.top), 96, 64, '#04101b', 6, 'data-control="summary"') +
  label(mm(screen.x), 59, 'M01', 21, cyan) +
  label(mm(screen.x), 82, '6 IN  6 OUT', 13, green);
const phones = g(
  mm(monitor.x),
  mm(monitor.y),
  dot(0, 0, 20, paint('alloy')) +
    dot(0, 0, 15, '#06080b') +
    dot(0, 0, 8, '#010101', '#4b5057', 2) +
    label(0, 49, 'PHONES', 13),
  1,
  'data-monitor="MAIN L/R"',
);
const front =
  casework(W, H) +
  sockets +
  path('M700.8 18V302M815 18V302', cyan, 2) +
  summary +
  lamps
    .map(
      ({ x, y, name }, i) =>
        led(mm(x), mm(y), [green, green, cyan, green, green][i]) +
        label(mm(x) + 16, mm(y) + 5, name, 14, white, 'start'),
    )
    .join('') +
  phones;
const rearX = Object.fromEntries(rearFeatures.map((p) => [p.name, mm(p.x)])),
  rearY = mm(rearFeatures.find((p) => p.name === 'LINK A').y);
const violet = '#cfafff';
const hotspotInk = '#6945a2',
  monitorInk = '#915000';
const rear =
  casework(W, H) +
  rect(rearX.ETHERNET - 56.5, rearY - 44.5, 113, 89, 'none', 7, 'stroke="#93eeca" stroke-width="3"') +
  rearFeatures
    .map(({ shape, x, y, name, legend }) => {
      const color =
        shape === 'antenna'
          ? name === 'WI-FI'
            ? violet
            : gold
          : shape === 'link'
            ? cyan
            : shape === 'jack'
              ? green
              : white;
      return (
        (shape === 'antenna' ? dot(mm(x), mm(y), 32, 'none', color, 3) : '') +
        use(shape, mm(x), mm(y), 1, 'data-port="' + name + '"') +
        label(mm(x), shape === 'antenna' ? 233 : 65, name, 17, color) +
        (legend ? label(mm(x), 263, legend, 14, shape === 'antenna' ? color : white) : '')
      );
    })
    .join('') +
  path('M393 245v12h29M554 257h30v-12', cyan, 2) +
  label((rearX['LINK A'] + rearX['LINK B']) / 2, 263, 'MIXER CHAIN', 14, cyan);
// Show removable antennas on the orientation views. The printable panel shows the mounting centres only.
const whip = (name, angle, color) =>
  g(
    rearX[name],
    rearY,
    '<g transform="rotate(' +
      angle +
      ')">' +
      rect(-14, -315, 28, 280, paint('edge'), 14, 'stroke="#0a1015" stroke-width="2"') +
      rect(-19, -124, 38, 116, paint('darkmetal'), 8, 'stroke="#0a1015" stroke-width="2"') +
      rect(-19, -103, 38, 10, color, 2) +
      repeat(4, (i) => rect(-19, -66 + 9 * i, 38, 4, '#111821', 1)) +
      dot(0, 0, 25, paint('darkmetal'), '#0c1117', 3) +
      dot(0, 0, 18, paint('inner'), color, 2) +
      dot(0, 0, 9, paint('edge')) +
      '</g>',
    1,
    'data-whip="' + name + '"',
  );
const equipped = use('rear') + whip('WI-FI', -12, violet) + whip('RF TX', 12, gold);
const wall = casework(D, H);
const lid =
  rect(0, 0, W, D, paint('top'), 7) +
  [2, W - 14].map((x) => rect(x, 2, 12, D - 4, paint('edge'), 2)).join('');
const core = paints + def('bolt', bolt),
  faces = core + def('combo', combo) + def('xlr', xlr) + def('front', front),
  backs =
    core +
    def('usb', usb) +
    def('jack', jack) +
    def('dc', dc) +
    def('link', link) +
    def('rocker', rocker) +
    def('antenna', antenna) +
    def('rear', rear),
  sides = core + def('wall', wall);
const all = faces + backs.slice(core.length) + sides.slice(core.length);
const caption = (y, a, b) => ink(62, y, a, 27) + note(62, y + 43, b);

draw(
  2,
  'front',
  'Front   /   Twelve assignable sockets and Main L/R',
  1500,
  816,
  'Two rows of six NCJ6FA-H sockets. Either XLR or TRS can carry the selected direction. Main L and Main R are two separate male XLRs at right next to the display, shared lights and Main headphone jack.',
  use('front', 83.6, 159, 1.4) +
    caption(
      696,
      'I/O 01–12    /    Set each socket to input or output in the app',
      'The screen shows a 6 in, 6 out example. Main L and R stay outputs. PHONES always follows the mains.',
    ),
  faces,
);
draw(
  3,
  'rear',
  'Rear panel   /   One antenna for each job',
  1640,
  1130,
  'Left, the Wi-Fi antenna connects the control app. USB-C to the PC, Ethernet control, LINK A and B, DC in and power. Right, the dedicated RF antenna sends the selected audio to the belt receiver.',
  g(106, 407, equipped, 1.5) +
    ink(263, 217, 'WI-FI HOTSPOT', 28, hotspotInk) +
    note(263, 262, 'Connect the phone or tablet.', 23) +
    path('M236 210H139', hotspotInk, 3) +
    label(1377, 217, 'MONITOR RF TX', 28, monitorInk, 'end') +
    label(1377, 262, 'Send the cue to the engineer’s receiver.', 23, muted, 'end', 400, 0) +
    path('M1404 210H1501', monitorInk, 3) +
    ink(106, 968, 'USB-C   /   PC', 23, sea) +
    note(106, 1013, 'Mixer acts as the USB device.', 21) +
    ink(493, 968, 'ETHERNET', 23, sea) +
    note(493, 1013, 'Wired app control.', 21) +
    ink(800, 968, 'LINK A + B', 23, sea) +
    note(800, 1013, 'Join adjacent mixers.', 21) +
    ink(1190, 968, 'POWER', 23, sea) +
    note(1190, 1013, 'DC inlet and on/off switch.', 21) +
    note(106, 1082, 'Rear view. Antenna lengths and mounting angles are illustrative.', 19),
  backs,
);
draw(
  4,
  'enclosure',
  'Compact mixer   /   Top',
  1500,
  910,
  'Takachi UCS study, 238 mm wide and 140 mm deep.',
  g(274, 189, lid) +
    label(750, 153, 'REAR   /   EQUIPMENT CONNECTIONS', 19, sea) +
    label(750, 794, 'FRONT   /   ALL ANALOG AUDIO', 19, sea) +
    note(
      62,
      864,
      '238 × 140 mm footprint. Include antenna swing, plugs and cable bends when checking a case.',
    ),
);
draw(
  5,
  'side',
  'Compact mixer   /   Both sides',
  1500,
  748,
  'Both side profiles with no external connections. Feet and supports omitted.',
  ink(88, 173, 'LEFT', 22, sea) +
    ink(799, 173, 'RIGHT', 22, sea) +
    use('wall', 88, 203, 1.09) +
    use('wall', 799, 203, 1.09) +
    label(698, 592, 'FRONT →', 18, muted, 'end') +
    ink(799, 592, '← FRONT', 18, muted) +
    caption(
      656,
      '140 mm deep   ·   80 mm high',
      'Keep cables off the sides. Check cooling with the unit secured on a 19-inch rack tray.',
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
  'Engineer’s receiver   /   Two display options',
  1500,
  1090,
  'Screen-free and OLED options for the sound engineer’s receiver. Both have link and battery indicators, range arrows, mute, a side wheel and power.',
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
  'Which cable goes where?',
  1730,
  1180,
  'Each NCJ6FA-H accepts XLR or TRS for the software-selected direction. The two male Main XLRs stay outputs. Rear services use separate ports.',
  ink(62, 154, 'FRONT    /    STAGE PATCH', 22, sea) +
    use('front', 60, 190, 1.14) +
    detail(1190, 212, 'INPUT', 'XLR or 6.35 mm TRS', '48 V only for a compatible XLR mic.') +
    detail(1190, 344, 'OUTPUT', 'Balanced XLR or TRS send', 'Custom XLR lead with a male mixer end.') +
    detail(1190, 476, 'FIXED', 'Main L and R on male XLR', 'PHONES carries Main L/R only.') +
    rule(610, 1730) +
    ink(62, 672, 'REAR    /    EQUIPMENT', 22, sea) +
    use('rear', 60, 709, 1.14) +
    detail(1190, 729, 'USB-C', 'Mixer to PC', 'The PC is the USB host.') +
    detail(1190, 859, 'NETWORK', 'Ethernet for wired control', 'LINK A and B connect other mixers.') +
    detail(
      1190,
      989,
      'ANTENNA MOUNTS',
      'Wi-Fi on the left for the app',
      'RF TX for the engineer’s receiver.',
    ) +
    note(
      60,
      1137,
      'NCJ6FA-H    /    Select IN or OUT in software. Use one plug at a time and mute before changing the patch.',
    ),
  all,
);
draw(
  7,
  'dimensions',
  'Compact mixer   /   Cable access',
  1600,
  1175,
  '238 × 80 × 140 mm. Circles indicate example XLR shells at every position.',
  dim(170, 186, W * 1.32, '238 mm body') +
    vertical(129, 222, H * 1.32, '80 mm') +
    g(
      170,
      222,
      use('front') +
        analog
          .map((p) => dot(mm(p.x), mm(p.y), p.name.startsWith('MAIN') ? 38.4 : 38, '#008799bd', '#87f1fe', 2))
          .join(''),
      1.32,
    ) +
    dim(131, 799, D, '140 mm depth') +
    use('wall', 131, 827, 0.98) +
    detail(
      799,
      763,
      'CENTRES',
      '28 mm across    ·    34 mm between rows',
      'Lower row turned 180° for outward releases.',
    ) +
    detail(
      799,
      896,
      'XLR SHELLS IN THIS STUDY',
      '19 mm on I/O   ·   19.2 mm on mains',
      '9 mm between adjacent combo plug shells.',
    ) +
    detail(
      799,
      1029,
      'PHYSICAL CHECK',
      'Test custom XLR leads and TRS boots',
      'Test both rows and every latch at full occupancy.',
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
  728,
  '238 mm compact mixer alongside two 45 mm receiver variants.',
  dim(62, 192, W * 1.08, '238 mm') +
    dim(1157, 192, 180 * 1.08, '45 mm') +
    dim(1395, 192, 180 * 1.08, '45 mm') +
    use('front', 62, 224, 1.08) +
    use('mini', 1157, 224 + (H - 260) * 1.08, 1.08) +
    use('pro', 1395, 224 + (H - 260) * 1.08, 1.08) +
    label(576, 620, 'MIXER   /   80 mm HIGH', 21, sea) +
    label(1372, 620, 'RX OPTIONS   /   65 mm HIGH', 18, sea) +
    note(64, 687, 'Proposed dimensions. The two rows of six share twelve roles. The Main pair is separate.'),
  combined,
);

// A mask encodes one independent direction per physical position. A set bit is an input.
const modes = [
  ['Starting patch', 0x03f],
  ['Mixed rows', 0xa95],
  ['More inputs', 0x1ff],
  ['More sends', 0x007],
  ['All inputs', 0xfff],
  ['All sends', 0],
];
const inColor = '#10694e',
  outColor = '#205999';
const cells = (mask) => Array.from({ length: 12 }, (_, i) => (mask >> i) & 1);
draw(
  19,
  'allocation',
  'One direction per socket',
  1650,
  1032,
  'Six examples for the same twelve sockets. Green IN, blue OUT. Two additional Main sockets are fixed outputs.',
  ink(63, 171, 'EXAMPLE', 20, sea) +
    ink(343, 171, 'UPPER ROW', 20, sea) +
    ink(842, 171, 'LOWER ROW', 20, sea) +
    ink(1356, 171, 'MAIN', 20, sea) +
    modes
      .map(([name, mask], i) => {
        const io = cells(mask),
          n = io.reduce((a, b) => a + b, 0);
        return g(
          0,
          198 + 111 * i,
          rect(50, 0, 1550, 98, white, 8) +
            ink(68, 40, name, 23) +
            note(68, 74, n + ' in  /  ' + (12 - n) + ' out', 20) +
            repeat(14, (k) => {
              const main = k >= 12,
                t = main ? ['L', 'R'][k - 12] : two(k + 1);
              return g(
                342 + 79 * k + (k > 5 ? 25 : 0) + (main ? 43 : 0),
                11,
                rect(0, 0, 72, 76, main ? dark : io[k] ? inColor : outColor, 6) +
                  label(36, 30, t, 23) +
                  label(36, 59, main || !io[k] ? 'OUT' : 'IN', 18, main ? cyan : white),
                1,
                'data-state="' + (main ? 'main' : io[k] ? 'input' : 'output') + '"',
              );
            }),
          1,
          'data-mode="' + name + '"',
        );
      })
      .join('') +
    ink(63, 911, 'Select any numbered socket in the app. The rows only tell you where to plug in.', 25) +
    note(
      63,
      962,
      'I/O 01–12 share a total of twelve roles. Main L/R always stays available. The headphone jack mirrors Main L/R.',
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
    note(62, 867, 'M3 receives from M2 on LINK A and M4 on LINK B. Use ETHERNET for wired control.') +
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
// The second view shows the same six modules from behind, with B joined to the next A.

const z = 0.48,
  sy = 192,
  sx = 1028,
  rackStep = mm(body.rackUnit * 2) * z;
const groupFaces = repeat(5, (i) => def('front' + (i + 2), front.replace('>M01<', '>M0' + (i + 2) + '<')));
const faceId = (i) => (i ? 'front' + (i + 1) : 'front');
const stack = repeat(6, (i) =>
  g(
    0,
    sy + i * rackStep,
    ink(48, (H * z) / 2 + 8, 'M' + (i + 1), 23, i === 0 ? sea : dark) +
      rect(112, 0, 785, H * z + 6, '#ced9e0', 4) +
      use(faceId(i), 276, 0, z) +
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
  1630,
  'Six 2U positions, front and rear. Five dedicated expansion cables join B to the next A. M1 connects to a single PC.',
  ink(115, 155, 'FRONT   /   72 ASSIGNABLE SOCKETS AND 12 MAINS', 21, sea) +
    ink(1028, 155, 'REAR   /   FIVE LINKS AND ONE USB-C CABLE', 21, sea) +
    stack +
    jumpers +
    g(1359, 1272, laptop, 0.77) +
    ribbon(
      'M' +
        (sx + rearX['USB-C'] * z) +
        ' ' +
        (sy + rearY * z) +
        'V177H985Q972 177 972 193V1512Q972 1531 991 1531H1327',
      '#8e62ba',
      7,
    ) +
    detail(
      112,
      1292,
      'INSTALLATION',
      'One per 2U tray   /   12U nominal',
      'Whips omitted here. Check clearance on each tray.',
    ) +
    detail(112, 1448, 'REAR CABLES', 'LINK B → LINK A', 'Leave A1 and B6 free. Power each unit separately.') +
    ink(1022, 1327, 'M1   /   MASTER', 22, sea) +
    ink(1022, 1373, 'USB-C 3.0 to PC', 26) +
    note(1022, 1422, 'One group in the DAW.', 20),
  all + groupFaces + def('plug', plug),
);
const cuePhone =
  shell(270, 488, 32) +
  rect(9, 10, 252, 468, '#102130', 25) +
  rect(99, 20, 72, 7, '#090b0e', 3) +
  label(25, 69, 'Private cue', 25, white, 'start') +
  label(25, 105, 'ENGINEER RX', 17, cyan, 'start') +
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
// The same stereo AUX example appears in the listening and show diagrams.
const wiredIEM = (x, y, scale) =>
  g(
    x,
    y,
    rect(0, -52, 212, 104, paint('panel'), 12) +
      rect(9, -43, 194, 86, '#172d3d', 7) +
      label(105, -7, 'IEM AMP', 25) +
      dot(37, 19, 5, green) +
      dot(58, 19, 5, green) +
      dot(145, 16, 20, paint('darkmetal'), '#738695', 2) +
      path('M145 3v8', white, 3) +
      rect(210, -7, 21, 14, dark, 4) +
      path('M230 0h9q13 0 13 13v48q0 25 25 25H347q16 0 16 -16v-14', dark, 5) +
      path('M363 56Q334 53 319 6M363 56Q392 53 407 6', dark, 4) +
      [312, 414]
        .map((x) =>
          g(
            x,
            0,
            path('M0 7C-42 -29 -3 -62 19 -32Q31 -14 8 3', dark, 4) +
              dot(0, 0, 20, paint('darkmetal')) +
              dot(0, 0, 10, sea),
          ),
        )
        .join('') +
      g(
        515,
        0,
        dot(0, 0, 43, '#cfdfe6') +
          dot(0, -6, 18, '#526876') +
          path('M-31 29Q0 -6 31 29Q0 54 -31 29', 'none', 0, '#526876') +
          dot(-17, -5, 5, sea) +
          path('M-17 -8Q-29 -10 -22 16', dark, 3),
      ),
    scale,
    'data-monitor="wired-band"',
  );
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
  'Monitoring   /   Main, engineer and band',
  1600,
  1600,
  'The mixer jack, phone and computer monitor Main L/R. Only the sound engineer uses the wireless receiver. The band hears wired AUX mixes through physical outputs.',
  ink(61, 170, '01    /    MAIN L + R ONLY     ·     MIXER JACK, PHONE OR COMPUTER', 23, sea) +
    use('front', 65, 248, 0.47) +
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
    ribbon('M475 368h46v83h32', dark, 4) +
    note(
      63,
      542,
      'The front PHONES jack and the phone or PC monitor always play the stereo mains. Receiver selections leave all three unchanged.',
    ) +
    rule(590, 1600) +
    ink(61, 657, '02    /    SOUND ENGINEER ONLY     ·     WIRELESS RECEIVER', 23, sea) +
    g(73, 704, cuePhone, 0.68) +
    arrow(278, 854, 456, 854, '#8655a3', true) +
    label(367, 824, 'Select cue', 20, '#734085') +
    label(367, 895, 'Control only', 18, muted) +
    use('front', 488, 788, 0.405) +
    arrow(916, 854, 1091, 854, sea) +
    label(1000, 824, 'RF TX', 20, monitorInk) +
    label(1000, 895, 'Wireless', 18, muted) +
    g(1117, 757, monitorPair(0, 0, 'pro'), 0.81) +
    note(
      63,
      1108,
      'The engineer selects a cue in the app. The mixer sends it directly to the receiver. The band keeps hearing its wired mix.',
    ) +
    rule(1155, 1600) +
    ink(61, 1221, '03    /    LIVE BAND     ·     WIRED AUX OUTPUTS', 23, sea) +
    use('front', 65, 1304, 0.47) +
    label(659, 1332, 'I/O 09 + 10', 21, sea) +
    path('M535 1362H791M535 1396H791', sea, 5) +
    label(659, 1453, 'Stereo AUX', 20, muted) +
    wiredIEM(790, 1379, 1.18) +
    note(
      63,
      1548,
      'Example for one musician. Two line outputs feed a wired in-ear amplifier. The band’s mix continues if the radio link drops.',
    ),
  combined,
);

const keys =
  rect(0, 0, 222, 103, paint('panel'), 7) +
  repeat(14, (i) => rect(7 + i * 15, 37, 14, 59, '#f0f3f6', 1)) +
  [1, 2, 4, 5, 6, 8, 9, 11, 12, 13].map((i) => rect(2 + i * 15, 36, 10, 35, '#05080f', 1)).join('') +
  repeat(6, (i) => dot(17 + i * 14, 20, 5, paint('alloy'))) +
  rect(160, 12, 47, 14, '#38cce2', 3);
const center = (x, y, s, c = dark, n = 22) => label(x, y, s, n, c);
draw(
  18,
  'ecosystem',
  'From stage to headphones',
  1820,
  1690,
  'Standalone mixer with microphone and keyboard to stereo PA and a musician’s wired in-ears. Up to six linked mixers with USB computer, phone and tablet, Ethernet control and a wireless receiver for the sound engineer only.',
  ink(60, 166, '01   /   STANDALONE SHOW', 22, sea) +
    g(105, 369, '<g transform="rotate(180)">' + mic + '</g>', 0.84) +
    g(196, 289, keys, 0.77) +
    center(226, 496, 'Mic and keys') +
    arrow(389, 342, 537, 342) +
    center(465, 318, 'IN', sea, 19) +
    use('front', 567, 238, 0.63) +
    center(868, 496, 'One mixer') +
    arrow(1200, 287, 1410, 287) +
    center(1303, 262, 'MAIN L + R', sea, 19) +
    g(1450, 162, pa, 0.72) +
    g(1588, 162, pa, 0.72) +
    center(1732, 260, 'PA') +
    path('M1200 426H1390M1200 448H1390', sea, 4) +
    center(1296, 399, 'I/O 09 + 10', sea, 19) +
    wiredIEM(1390, 437, 0.65) +
    center(1573, 536, 'Musician   /   wired in-ears', dark, 20) +
    rule(568, 1820) +
    ink(60, 629, '02   /   CONTROL AND RECORDING', 22, sea) +
    g(80, 748, phone, 0.47) +
    g(223, 738, tablet, 0.57) +
    g(251, 695, wifi, 0.62) +
    center(279, 991, 'Phone and tablet') +
    arrow(495, 828, 617, 828, '#805398', true) +
    center(555, 793, 'Wi-Fi', muted, 20) +
    use('rear', 661, 724, 0.62) +
    center(960, 968, 'Master   /   rear panel') +
    g(1349, 681, laptop, 0.69) +
    ribbon(
      'M' +
        (661 + rearX['USB-C'] * 0.62) +
        ' ' +
        (724 + rearY * 0.62) +
        'V692H1289Q1305 692 1305 707V908H1324',
      '#875dba',
      6,
    ) +
    center(1532, 970, 'USB 3.0   /   One DAW device') +
    ink(63, 1103, 'Two antennas', 25) +
    ink(63, 1155, 'WI-FI   /   Hotspot', 22, hotspotInk) +
    note(63, 1194, 'Connect the app to control the mixer.', 20) +
    ink(63, 1268, 'RF TX   /   Engineer’s receiver', 22, monitorInk) +
    note(63, 1306, 'Send the engineer’s cue over the air.', 20) +
    ink(688, 1103, 'One mixer or a chain of up to six', 25) +
    repeat(
      6,
      (i) =>
        use(faceId(i), 690 + i * 175, 1147, 0.158) +
        (i === 5 ? '' : path('M' + (842 + i * 175) + ' 1174h23', sea, 4)) +
        center(766 + i * 175, 1239, 'M' + (i + 1), i ? muted : sea, 18),
    ) +
    note(689, 1306, 'Five B-to-A jumpers. Use the green Ethernet jack for wired control.', 21) +
    rule(1405, 1820) +
    ink(60, 1461, '03   /   MONITORING', 21, sea) +
    ink(60, 1535, 'Main L + R only', 25) +
    note(60, 1576, 'Mixer jack, phone and PC.', 21) +
    note(60, 1611, 'Unaffected by cue selection.', 21) +
    g(500, 1494, monitorPair(0, 0, 'pro'), 0.56) +
    center(945, 1541, 'Sound engineer', dark, 21) +
    center(945, 1576, 'Private cue', muted, 19) +
    center(945, 1609, 'Wireless RX', monitorInk, 18) +
    path('M1130 1544H1175M1130 1562H1175', sea, 4) +
    wiredIEM(1175, 1553, 0.64) +
    center(1652, 1541, 'Live band', dark, 21) +
    center(1652, 1576, 'AUX mix', muted, 19) +
    center(1652, 1609, 'Wired', sea, 18),
  combined + groupFaces,
);
draw(
  22,
  'radio',
  'Sound engineer   /   Wireless control and monitoring',
  1600,
  1030,
  'The engineer chooses a private feed on the phone over Wi-Fi or wired Ethernet. The mixer sends that signal to the receive-only belt pack via the separate monitor antenna.',
  ink(70, 168, '01   /   CHOOSE THE FEED', 22, hotspotInk) +
    ink(668, 168, '02   /   MIXER', 22, sea) +
    ink(1197, 168, '03   /   LISTEN', 22, monitorInk) +
    g(81, 246, cuePhone, 0.81) +
    g(429, 379, equipped, 0.78) +
    use('pro', 1298, 316, 1.16) +
    arrow(316, 502, 409, 502, hotspotInk, true, 4) +
    label(362, 474, 'Wi-Fi', 20, hotspotInk) +
    arrow(1192, 502, 1280, 502, monitorInk, false, 4) +
    label(1236, 474, 'RF', 20, monitorInk) +
    ink(64, 721, 'App on phone or tablet', 25) +
    note(64, 763, 'Choose IN 04 for Engineer RX.', 21) +
    note(64, 800, 'The phone still hears Main L/R.', 21) +
    ink(578, 721, 'Two separate radios', 25) +
    note(578, 763, 'The hotspot receives the selection.', 21) +
    note(578, 800, 'RF TX sends the audio to the pack.', 21) +
    ink(1101, 721, 'Receive-only belt pack', 25) +
    note(1101, 763, 'Match the transmitter range.', 21) +
    note(1101, 800, 'Adjust volume or mute locally.', 21) +
    rule(863, 1600) +
    ink(64, 923, 'Wired control', 23, sea) +
    note(
      64,
      970,
      'Use Ethernet for the same controls. USB-C connects to the computer for recording and playback.',
      22,
    ),
  combined,
);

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

fullSize(
  'print-panels',
  '1   /   Front and rear    ·    238 × 80 mm',
  use('front', 118, 95) + use('rear', 118, 448),
  all,
);
// Print pale outlines instead of solid black panels. Show depth allowances on the footprint.
const paperOutline = (x, y, w, h) => rect(x, y, w, h, 'none', 5, 'stroke="#152a38" stroke-width="1.6"');
const paperSide = (y, side, frontOnRight) =>
  paperOutline(84, y, D, H) +
  label(84 + D / 2, y + H / 2 - 8, side, 21, dark) +
  label(84 + D / 2, y + H / 2 + 29, '140 × 80 mm', 19, muted) +
  label(84 + D / 2, y + H - 35, frontOnRight ? 'FRONT →' : '← FRONT', 16, sea);
fullSize(
  'print-sides',
  '2   /   Sides and receivers',
  paperSide(95, 'LEFT', true) +
    paperSide(448, 'RIGHT', false) +
    use('mini', 708, 115) +
    use('pro', 920, 115) +
    use('clip', 708, 481) +
    use('rxSide', 963, 481) +
    ink(708, 411, 'MINIMAL', 15) +
    ink(920, 411, 'ADVANCED', 15) +
    ink(708, 764, 'CLIP', 15) +
    ink(963, 764, 'SIDE', 15),
  sides + rx.slice(paints.length),
);
fullSize(
  'print-plan',
  '3   /   Top    ·    238 × 140 mm',
  paperOutline(118, 140, W, D) +
    label(594, 106, 'REAR', 17, sea) +
    label(594, 749, 'FRONT', 17, sea) +
    depthZones
      .map((depth, i) => {
        const y =
          140 + (D - mm(body.insideDepth)) / 2 + mm(depthZones.slice(i + 1).reduce((a, b) => a + b, 0));
        return (
          rect(
            118 + mm(limits.left),
            y,
            mm(body.insideWidth),
            mm(depth),
            'none',
            0,
            'stroke="#789baa" stroke-dasharray="5 5"',
          ) +
          label(
            594,
            y + mm(depth) / 2 + 7,
            ['FRONT CONNECTORS', 'CENTRE', 'REAR SERVICES'][i] + '   /   ' + depth + ' mm',
            19,
            sea,
          )
        );
      })
      .join(''),
  paints,
);
assert.equal((front.match(/data-port=/g) || []).length, 14);
assert.equal((front.match(/href="#combo"/g) || []).length, 12);
assert.equal((front.match(/href="#xlr"/g) || []).length, 2);
assert.equal((front.match(/class="status-led"/g) || []).length, 5);
assert.equal((rear.match(/data-port=/g) || []).length, 8);
assert.equal((rear.match(/href="#usb"/g) || []).length, 1);
assert.equal((rear.match(/href="#antenna"/g) || []).length, 2);
assert.equal((rear.match(/href="#link"/g) || []).length, 2);
assert.equal((equipped.match(/data-whip=/g) || []).length, 2);
assert.equal((stack.match(/data-module=/g) || []).length, 6);
assert.equal((jumpers.match(/data-cable=/g) || []).length, 5);

const tray =
  rect(0, 0, mm(body.rack), 355.6, '#455462', 4) +
  rect(66, 6, mm(body.rack) - 132, 336, '#152331', 4) +
  [33, mm(body.rack) - 33].map((x) => [85, 265].map((y) => use('bolt', x, y, 2.4)).join('')).join('') +
  use('front', (mm(body.rack) - W) / 2, 15);
draw(
  23,
  'rack',
  'Rack mounting   /   One module per tray',
  1540,
  1080,
  '238 mm body centred in a 19-inch tray, with space for restraints. Two bodies need 476 mm of clear inside width.',
  dim(75, 186, mm(body.rack) * 0.72, '482.60 mm across the rack flanges') +
    g(74, 208, tray, 0.72) +
    dim(426, 526, W * 0.72, '238 mm body') +
    rule(589, 1540) +
    detail(70, 665, 'WIDTH', 'Two bodies span 476 mm', 'The rails and tray sides need space too.') +
    detail(
      788,
      665,
      'HEIGHT',
      '80 mm body in a 2U pitch of 88.90 mm',
      'Check tray thickness, supports and top clearance.',
    ) +
    detail(70, 853, 'FRONT', 'Keep both rows clear', 'Support the cable bundles below the mixer.') +
    detail(
      788,
      853,
      'REAR',
      'Leave room beyond the 140 mm body',
      'Check the cover with cables and antennas installed.',
    ) +
    note(70, 1020, 'Concept tray. Verify retention, cooling, weight and access before a live installation.'),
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
  'The sound engineer selects input four for the wireless receiver. Use the receiver arrows for a compatible regional range. The source stays on input four. The mixer headphone jack remains on the main mix.',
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
    note(69, 768, 'Send IN 04 to Engineer RX.', 21) +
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
      'Range B is an example. Changing range can interrupt the engineer’s cue. The band’s wired AUX mixes continue.',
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
      [12 * n, 6 * n, 6 * n, 2 * n, n - 1]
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
  'Six complete mixers provide 72 assignable sockets and 12 fixed Main outputs. Every module also has a stereo Main listening jack.',
  ['MODULES', 'I/O POOL', 'IN AT 6/6', 'OUT AT 6/6', 'MAIN XLR', 'LINKS']
    .map((title, i) => center([153, 556, 742, 951, 1160, 1350][i], 172, title, muted, 20))
    .join('') +
    capacity +
    ink(62, 860, 'Each module adds 12 assignable sockets and two fixed Main outputs.', 26) +
    note(
      62,
      908,
      'The middle columns show the starting patch. Changing one input to an output trades one for the other.',
    ),
);

const reserve = (p, c) => rect(p.left, p.top, p.right - p.left, p.bottom - p.top, c, 1);
const facePlan =
  rect(0, 0, body.width, body.height, '#cbd5df', 3) +
  rect(limits.left, limits.top, body.insideWidth, body.insideHeight, white) +
  analog
    .map(
      (p) =>
        reserve(p, p.name.startsWith('MAIN') ? dark : sea) +
        dot(p.x, p.y, 9.4, 'none', '#ffffff90', 0.32) +
        label(p.x, p.y + 1.5, p.name.split(' ')[1], 4.5, white),
    )
    .join('') +
  reserve(screen, dark) +
  label(screen.x, screen.y + 1, '24 × 16', 3.8, white) +
  lamps.map((p) => reserve(p, dark)).join('') +
  dot(monitor.x, monitor.y, 5, dark);
const zPlan = depthZones
  .map((d, i) => {
    const x = depthZones.slice(0, i).reduce((a, b) => a + b, 0) * 5.3,
      w = d * 5.3;
    return (
      rect(x, 0, w, 164, [sea, dark, outColor][i]) +
      label(x + w / 2, 65, ['FRONT', 'CENTRE', 'REAR'][i], 20, white) +
      label(x + w / 2, 110, d + ' mm', 23, white)
    );
  })
  .join('');
draw(
  26,
  'chassis',
  'Compact chassis   /   Takachi UCS, R3',
  1600,
  1310,
  'Front coordinates in millimetres from the upper left. Columns at 28 mm pitch. Interior depth split between front, centre and rear.',
  ink(64, 159, 'FRONT    /    238 mm wide × 80 mm high', 25, sea) +
    label(1536, 159, 'Origin at top left    ·    Millimetres', 21, muted, 'end') +
    g(133.6, 242, facePlan, 5.6) +
    columns.map((x) => label(133.6 + x * 5.6, 222, x.toFixed(1), 21, dark)).join('') +
    rows.map((y) => label(112, 249 + y * 5.6, String(y), 21, muted, 'end')).join('') +
    note(
      134,
      751,
      '28 mm across   ·   34 mm between rows   ·   2.4 mm between adjacent bodies   ·   2 mm between terminal fields',
      21,
    ) +
    rule(799, 1600) +
    ink(64, 856, 'DEPTH    /    140 mm outside', 25, sea) +
    g(86, 908, zPlan) +
    dim(86, 1139, 689, '130 mm inside') +
    detail(
      849,
      930,
      'MIDDLE ZONE',
      '227 × 50 mm before routing and mounts',
      'Maximum nominal internal height is 75 mm.',
    ) +
    note(849, 1075, 'Check the side joints, panel grooves and cable exits.', 21) +
    note(849, 1114, 'The coloured spaces are layout allowances.', 21) +
    rule(1190, 1600) +
    ink(66, 1252, 'Proposed fit only. Verify assembly and cooling before cutting panels.', 23),
  '',
);
