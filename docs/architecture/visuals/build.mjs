// SPDX-License-Identifier: MIT
// Run with Node.js from any directory. Produces editable, self-contained SVG artwork.
// Concept proportions in 4 drawing units per mm. Never use for fabrication.
import { writeFileSync } from 'node:fs';
import assert from 'node:assert/strict';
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
  grad('side', ['#444a51', '#1f2429', '#13171c', '#3e464d'], 1, 0),
  grad('alloy', ['#60666e', '#ccd1d5', '#fff', '#888f92', '#3a3c40', '#e3edf3', '#6e7279'], 0.45, 1),
  grad('bezel', ['#4a525c', '#15181d', '#030508', '#292d32'], 0.6, 1),
  grad('darkmetal', ['#20242b', '#4d5660', '#262b31', '#0d0e11'], 1, 0.4),
  grad('inner', ['#07090d', '#0e1014', '#363a40'], 0.6, 1),
  grad('brass', ['#935d29', '#fff1b1', '#ad7841'], 1, 0.7),
  grad('board', ['#145554', '#0f3034'], 1, 1),
  grad('top', ['#41474d', '#191d22'], 0.6, 1),
].join('\n');
const bolt =
  dot(0, 0, 7, '#050609', '#434950') +
  dot(0, 0, 5.3, paint('darkmetal')) +
  path('M-3 0H3M0 -3V3', '#03070a', 2.2);
const flange = (w, h) =>
  rect(-w / 2, -h / 2, w, h, '#08090d', 10, 'stroke="#444a50" stroke-width="1.6"') +
  rect(3 - w / 2, 3 - h / 2, w - 6, h - 6, paint('bezel'), 8) +
  use('bolt', -37, -44) +
  use('bolt', 37, 44);
const rim =
  dot(0, 1, 48, '#050608') +
  dot(0, 0, 44, paint('inner'), paint('alloy'), 6) +
  dot(0, 0, 36, '#07090c', '#181b20', 4);
const combo =
  flange(108, 120) +
  dot(0, 0, 47, paint('inner'), '#636970', 2) +
  dot(0, 0, 42, '#050608', '#111316', 4) +
  dot(0, 0, 36, paint('darkmetal'), '#585f64', 1.3) +
  rect(-14, -52, 28, 16, paint('alloy'), 3) +
  rect(-11, -49, 22, 7, '#545960', 1) +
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
  flange(104, 124) +
  rim +
  rect(-7, -38, 14, 4, '#aaafb1', 2) +
  [
    [-17, -10],
    [17, -10],
    [0, 19],
  ]
    .map(
      ([x, y]) =>
        dot(x, y, 8, '#010203', '#22262c', 2) +
        dot(x - 1, y - 2, 5.8, paint('alloy')) +
        dot(x - 2, y - 4, 4.2, paint('brass')) +
        dot(x - 3, y - 5, 1.6, '#fff9da'),
    )
    .join('');
const base =
  rect(0, 0, 1320, 432, '#090c10', 18) +
  rect(22, 4, 1276, 424, paint('panel'), 9, 'stroke="#454a51" stroke-width="2"') +
  [0, 1283]
    .map(
      (x) =>
        rect(x, 0, 37, 432, paint('side'), 11) +
        rect(x + 8, 10, 4, 412, paint('alloy'), 2) +
        use('bolt', x + 21, 28) +
        use('bolt', x + 21, 404),
    )
    .join('') +
  path('M43 11H1276', '#50545a') +
  path('M43 421H1276', '#07090c', 4);
// Face center lines are shared by the panel drawings and the event cables.
const frontX = [124, 280, 436, 596, 742, 888, 1034];
const rowY = [149, 331];
const split = (x) => path('M' + x + ' 29V402', '#3b434a', 2);
const led = (x, y, c) =>
  g(
    x,
    y,
    dot(0, 0, 7, '#06080a', '#47494b', 1) + dot(0, 0, 5, c) + dot(-1.5, -1, 1.4, '#ffffff70'),
    1,
    'class="status-led"',
  );
const front =
  use('base') +
  split(518) +
  split(960) +
  split(1108) +
  label(67, 44, 'MIC / LINE', 20, cyan, 'start', 700, 2) +
  label(544, 44, 'AUX OUT', 20, cyan, 'start', 700, 2) +
  label(1034, 44, 'MAIN', 20, cyan) +
  label(1195, 44, 'STATUS', 19, cyan) +
  path('M67 56H491M544 56H933M986 56H1082M1134 56H1254', '#36bae3', 3) +
  repeat(2, (r) =>
    repeat(7, (c) => {
      const n = r * 3 + c + 1,
        x = frontX[c],
        y = rowY[r],
        key = c < 3 ? 'IN ' + n : c < 6 ? 'AUX ' + (n - 3) : 'MAIN ' + ['L', 'R'][r];
      return label(x, y - 66, key, 21) + use(c < 3 ? 'combo' : 'xlr', x, y, 1, `data-port="${key}"`);
    }),
  ) +
  ['USB', 'LAN', 'SYNC', 'SYSTEM']
    .map(
      (s, i) =>
        led(1144, 82 + i * 30, [green, green, cyan, green][i]) +
        label(1162, 88 + i * 30, s, 17, white, 'start'),
    )
    .join('') +
  label(1195, 218, 'PHONES', 18, cyan) +
  path('M1154 299a49 49 0 1 1 82 0', '#8c959e', 3) +
  dot(1195, 271, 41, paint('darkmetal'), '#07090c', 5) +
  dot(1195, 271, 34, paint('bezel'), '#616970', 1) +
  path('M1172 243l11 13', white, 4) +
  dot(1195, 360, 25, paint('alloy'), '#05070a', 5) +
  dot(1195, 360, 16, '#07090b', '#5b636e', 3) +
  dot(1195, 360, 12, '#010203');
const common = paints + def('bolt', bolt) + def('base', base) + def('combo', combo) + def('xlr', xlr);
function render(file, w, h, title, description, content, defs = '') {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-labelledby="title desc">
<title id="title">${title}</title><desc id="desc">${description}</desc>
<defs>${defs}</defs>\n${content}\n</svg>\n`;
  writeFileSync(new URL(file + '.svg', import.meta.url), svg);
}
const page = (num, title, w = 1500) =>
  label(60, 72, title, 38, dark, 'start', 700, -1) +
  label(w - 60, 68, 'CONCEPT   /   ' + num, 18, sea, 'end', 700, 2) +
  path(`M60 101H${w - 60}`, '#c7d1d7', 2);
const paper = (w, h) => rect(0, 0, w, h, bg);
const feet = rect(72, 430, 104, 14, '#12161b', 5) + rect(1144, 430, 104, 14, '#12161b', 5);
render(
  '02-front',
  1500,
  712,
  'Six-channel mixer · front',
  'Six shared microphone and line inputs, six AUX outputs, two main outputs and one optional headphone socket.',
  paper(1500, 712) +
    page('02', 'Front panel') +
    g(90, 152, feet + use('front')) +
    label(90, 660, '6 × mic / line', 24, dark, 'start') +
    label(608, 660, '6 × AUX', 24, dark, 'start') +
    label(1048, 660, 'Main L / R', 24, dark, 'start') +
    label(1390, 660, 'Local cue', 24, dark, 'end'),
  common + def('front', front),
);

// Rear connectors are repeated as one group in the chain view.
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
const rearX = [111, 262, 445, 632, 785, 948, 1080, 1212],
  rearY = 221;
const rearPorts = ['WI-FI 1', 'USB-C', 'CONTROL / LAN', 'LINK A', 'LINK B', 'DC IN', 'POWER', 'WI-FI 2'];
const rear =
  use('base') +
  split(175) +
  split(539) +
  split(864) +
  split(1148) +
  label(355, 63, 'HOST', 19, cyan) +
  label(703, 63, 'AUDIO EXPANSION', 19, cyan) +
  label(1006, 63, 'SUPPLY', 19, cyan) +
  path('M198 83H514M564 83H838M886 83H1126', '#36bae3', 3) +
  repeat(
    8,
    (i) =>
      label(rearX[i], 133, rearPorts[i], i === 2 ? 18 : 20) +
      use(
        ['aerial', 'usb', 'jack', 'link', 'link', 'dc', 'rocker', 'aerial'][i],
        rearX[i],
        rearY,
        1,
        'data-port="' + rearPorts[i] + '"',
      ),
  ) +
  label(262, 337, 'USB 3.0', 17) +
  label(445, 337, '1 GbE', 17) +
  label(706, 337, 'DIGITAL AUDIO', 17, cyan) +
  label(948, 337, '24 V', 17);
const rearDefs =
  paints +
  def('bolt', bolt) +
  def('base', base) +
  def('usb', usb) +
  def('jack', jack) +
  def('link', link) +
  def('aerial', antenna) +
  def('dc', dc) +
  def('rocker', rocker) +
  def('rear', rear);
render(
  '03-rear',
  1500,
  712,
  'Rear panel · control and expansion',
  'Two Wi-Fi antenna jacks, one USB-C, one Gigabit control LAN, two locking links, DC input and power switch.',
  paper(1500, 712) +
    page('03', 'Rear panel') +
    g(90, 152, feet + use('rear')) +
    label(90, 659, 'Dual-band Wi-Fi', 23, dark, 'start') +
    label(452, 659, 'USB audio + LAN', 23, dark) +
    label(792, 659, 'LINK A / B', 23, sea) +
    label(1400, 659, 'External DC supply proposed', 23, dark, 'end'),
  rearDefs,
);
const vents = repeat(9, (i) =>
  rect(208 + i * 38, 101, 16, 218, '#050709', 8, 'stroke="#5a5f65" stroke-width="2"'),
);
const sideWall =
  rect(0, 0, 720, 432, paint('top'), 12) +
  vents +
  rect(0, 0, 28, 432, paint('side'), 8) +
  rect(692, 0, 28, 432, paint('side'), 8);
const topPlate =
  rect(0, 0, 1320, 720, paint('top'), 13) +
  rect(2, 2, 1316, 716, 'none', 13, 'stroke="#42464c" stroke-width="4"') +
  repeat(2, (i) => rect(2 + i * 1284, 0, 32, 720, paint('side'), 9)) +
  rect(16, 701, 1288, 18, paint('side'), 4);
const ear =
  rect(0, 0, 72, 432, paint('darkmetal'), 5) +
  rect(62, 2, 8, 428, paint('alloy'), 3) +
  [42, 215, 388].map((y) => rect(16, y - 14, 33, 28, bg, 12, 'stroke="#06080a" stroke-width="5"')).join('');
const dim = (x, y, w, s) =>
  path('M' + x + ' ' + (y - 9) + 'v18m0 -9h' + w + 'm0 -9v18', '#6b8794', 1.8) +
  label(x + w / 2, y - 12, s, 22, muted);
render(
  '04-enclosure',
  1500,
  875,
  'Enclosure study · top and right side',
  'A closed top, feet, end guards and a vented side. A removable pair of rack brackets shown separately.',
  paper(1500, 875) +
    page('04', 'Enclosure and mounting') +
    label(66, 168, 'TOP', 20, sea, 'start') +
    label(905, 168, 'RIGHT SIDE', 20, sea, 'start') +
    g(
      65,
      223,
      topPlate +
        rect(1160, 719, 67, 21, paint('darkmetal'), 3) +
        [95, 1198].map((x) => rect(x, -18, 29, 19, paint('brass'), 2)).join(''),
      0.58,
    ) +
    dim(65, 710, 765.6, '330 mm') +
    g(
      905,
      222,
      sideWall +
        rect(55, 432, 99, 14, dark, 3) +
        rect(566, 432, 99, 14, dark, 3) +
        rect(-18, 242, 19, 60, paint('darkmetal'), 3),
      0.62,
    ) +
    dim(905, 561, 446.4, '180 mm') +
    label(1387, 359, '108', 20, muted) +
    label(1387, 382, 'mm', 18, muted) +
    g(905, 601, ear, 0.31) +
    g(979, 601, ear, '-0.31 0.31') +
    label(1013, 646, 'Optional rack brackets', 23, dark, 'start') +
    label(1013, 682, 'Side vents stay clear when stacked.', 20, muted, 'start', 400) +
    path('M62 770H1438', '#c7d1d7') +
    label(
      62,
      828,
      'Illustrative body dimensions only. Allow extra space for feet, plugs, antennas and cable bends.',
      23,
      muted,
      'start',
      400,
    ),
  paints,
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
  label(27, 41, 'LIVE  /  36 IN', 15, white, 'start') +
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
// Derive all cable endpoints from the port centers, including the USB cable.
const stackScale = 0.51,
  stackX = 754,
  stackY = 149,
  pitch = 231;
const port = (i, j) => [stackX + rearX[j] * stackScale, stackY + pitch * i + rearY * stackScale];
const chain = repeat(6, (i) => {
  const y = stackY + i * pitch;
  return (
    g(stackX, y, feet + use('rear'), stackScale, 'data-module="' + (i + 1) + '"') +
    label(710, y + 94, String(i + 1).padStart(2, '0'), 31, i === 0 ? sea : dark, 'end') +
    label(710, y + 126, i ? 'LINKED' : 'MASTER', 16, muted, 'end', 700, 1.3) +
    label(710, y + 161, i * 6 + 1 + '–' + (i * 6 + 6), 21, sea, 'end')
  );
});
const cables = repeat(5, (i) => {
  const [x, y] = port(i, 4),
    [u, v] = port(i + 1, 3);
  return (
    '<g data-cable="B' +
    (i + 1) +
    '-A' +
    (i + 2) +
    '">' +
    ribbon(
      'M' +
        x +
        ' ' +
        (y + 24) +
        'C' +
        x +
        ' ' +
        (y + 173) +
        ' ' +
        u +
        ' ' +
        (v - 173) +
        ' ' +
        u +
        ' ' +
        (v - 24),
    ) +
    use('plug', x, y) +
    use('plug', u, v, '1 -1') +
    '</g>'
  );
});
const [usbX, usbY] = port(0, 1);
const cableUSB =
  ribbon(
    'M533 389 C634 366 446 126 656 126 H794 Q' + usbX + ' 126 ' + usbX + ' 218 V' + usbY,
    '#9568d9',
    10,
  ) +
  rect(usbX - 11, usbY - 31, 22, 34, paint('darkmetal'), 5) +
  rect(usbX - 10, usbY - 29, 20, 6, '#b38aff') +
  rect(508, 374, 31, 21, '#21212e', 4);
const info = (x, y, a, b, c) =>
  label(x, y, a, 19, sea, 'start', 700, 1.1) +
  label(x, y + 48, b, 31, dark, 'start', 700, -0.6) +
  label(x, y + 88, c, 21, muted, 'start', 400);
render(
  '05-chain',
  1500,
  1660,
  'Six mixers into one DAW interface',
  'Five blue jumpers connect LINK B to the following LINK A. A single USB cable runs from module one to a laptop. Power leads and antennas omitted.',
  paper(1500, 1660) +
    page('05', 'Six modules, one recording interface') +
    chain +
    cables +
    cableUSB +
    g(92, 190, laptop, 0.84) +
    info(66, 568, '01    HOST', 'One USB 3.0 connection', 'Only the master connects to the DAW.') +
    info(66, 760, '02    EXPANSION', 'Five digital audio links', 'LINK B feeds the next unit’s LINK A.') +
    info(66, 952, '03    CAPTURE', '36 microphone inputs', 'Six consecutive channels per module.') +
    info(66, 1144, '04    USB TARGET', 'Up to 64 × 64', 'Proposed recording and playback capacity.') +
    info(
      66,
      1336,
      '05    POWER',
      'Six independent supplies',
      'Power leads and antennas omitted for clarity.',
    ) +
    path('M60 1554H1440', '#becdd8') +
    label(
      62,
      1611,
      'Channel ranges appear beside each module. The end ports stay free. No return cable connects module 6 to module 1.',
      21,
      muted,
      'start',
      400,
    ),
  rearDefs + def('plug', plug),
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
const deskScreen =
  rect(0, 0, 496, 304, '#070a10', 11, 'stroke="url(#alloy)" stroke-width="6"') +
  label(25, 40, 'LIVE MIX', 19, cyan, 'start') +
  label(470, 40, 'CH 04   /   VOX', 17, white, 'end') +
  g(30, 60, faders(8)) +
  laptopBase;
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
  label(191, 153, 'ON', 16, gold, 'end') +
  label(24, 188, 'COMP', 15, white, 'start') +
  label(191, 188, '3 : 1', 16, cyan, 'end') +
  g(25, 204, graph, 0.425) +
  rect(24, 268, 165, 40, '#0b7b95', 10) +
  label(106, 294, 'CUE   /   ON', 17) +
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
  rect(-24, -66, 48, 147, paint('side'), 13) +
  rect(-34, 56, 68, 79, paint('darkmetal'), 31, 'stroke="#161d25" stroke-width="3"') +
  repeat(9, (i) => path('M-27 ' + (69 + i * 6) + 'h54', '#969da4', 1.8)) +
  repeat(8, (i) => path('M' + (-24 + i * 7) + ' 67v52', '#7c848b', 1)) +
  rect(-36, 90, 72, 9, '#1b242e', 4) +
  rect(-25, 35, 50, 8, '#52616c') +
  rect(-17, -93, 34, 55, paint('darkmetal'), 4);
const iem =
  path('M16 0L1 -67', '#0f1924', 7) +
  rect(0, 0, 302, 70, paint('panel'), 7) +
  rect(22, 14, 126, 41, '#053b4b', 3) +
  label(84, 41, 'IEM    TX', 17, cyan) +
  dot(260, 35, 22, paint('darkmetal'), '#51606b', 2) +
  repeat(3, (i) => dot(181 + i * 15, 32, 4, green));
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
const mX = 270,
  mY = 628,
  mScale = 0.95;
const liveWire = (row, col, toX, toY, color, side = 0) => {
  const x = mX + frontX[col] * mScale,
    y = mY + rowY[row] * mScale;
  const bend = side ? 'Q' + x + ' ' + (y + 55) + ' ' + (x + side) + ' ' + (y + 55) + 'V1038' : '';
  return (
    ribbon(
      'M' + x + ' ' + (y + 20) + bend + 'C' + (x + side) + ' 1110 ' + toX + ' 1068 ' + toX + ' ' + toY,
      color,
      12,
    ) + use('plug', x, y, 1.45)
  );
};
render(
  '06-ecosystem',
  1800,
  1480,
  'Control and listening during a show',
  'Two microphones, two in-ear transmitters and a stereo PA. A wired laptop, tablet and phone share the mixer. Headphones connect to the phone.',
  paper(1800, 1480) +
    page('06', 'At the show', 1800) +
    label(353, 157, 'LAPTOP   /   WIRED CONTROL', 19, sea) +
    label(916, 157, 'TABLET   /   EQ + FADERS', 19, sea) +
    label(1456, 157, 'PHONE   /   PRIVATE CUE', 19, sea) +
    ribbon('M105 514V556Q105 585 141 585H722Q766 585 766 644', '#273e51', 9) +
    g(102, 196, deskScreen) +
    g(689, 196, tablet) +
    g(1191, 175, phone) +
    ribbon('M1296 551V571Q1296 590 1324 590H1527Q1556 590 1556 548V442', '#131d24', 7) +
    g(1513, 239, cans) +
    label(144, 571, 'Rear CONTROL / LAN', 18, muted, 'start') +
    g(857, 617, wifi, 0.91) +
    label(910, 617, 'Wi-Fi hotspot', 19, sea, 'start') +
    g(mX, mY, feet + use('front'), mScale) +
    liveWire(1, 0, 167, 1197, '#323d4a') +
    liveWire(1, 1, 361, 1197, '#323d4a') +
    g(167, 1286, mic) +
    g(361, 1286, mic) +
    liveWire(1, 3, 647, 1230, '#139ab5') +
    liveWire(1, 4, 995, 1230, '#139ab5') +
    g(551, 1227, iem) +
    g(903, 1227, iem) +
    liveWire(0, 6, 1374, 1132, '#ce8427', -70) +
    liveWire(1, 6, 1594, 1132, '#ce8427') +
    g(1310, 1132, pa) +
    g(1530, 1132, pa) +
    label(260, 1451, 'Vocal mics   /   IN 4 + 5', 22, dark) +
    label(877, 1354, 'IEM transmitters   /   AUX 4 + 5', 23, dark) +
    label(877, 1396, 'Each transmitter receives its own mono mix.', 20, muted, 'middle', 400) +
    label(1486, 1451, 'Active PA   /   MAIN L + R', 22, dark),
  common + def('plug', plug) + def('front', front),
);

// Cabinet depth recedes upward. The layers indicate functions only.
const oblique = (x, y, content) =>
  '<g transform="matrix(.76 .06 -.36 .33 ' + x + ' ' + y + ')">' + content + '</g>';
const chip = (x, y, w, h, name = '') =>
  g(
    x,
    y,
    rect(-8, -8, w + 16, h + 16, '#141f29', 5) +
      repeat(
        Math.floor(w / 9),
        (i) => rect(i * 9 + 1, -12, 4, 12, paint('alloy')) + rect(i * 9 + 1, h, 4, 12, paint('alloy')),
      ) +
      repeat(
        Math.floor(h / 9),
        (i) => rect(-12, i * 9 + 1, 12, 4, paint('alloy')) + rect(w, i * 9 + 1, 12, 4, paint('alloy')),
      ) +
      rect(0, 0, w, h, paint('bezel'), 4, 'stroke="#64717e" stroke-width="1.2"') +
      dot(10, 10, 4, '#85909a') +
      label(w / 2, h / 2 + 8, name, Math.min(w / 5, 25), '#c0cacf'),
  );
const cap = (x, y) =>
  g(
    x,
    y,
    dot(4, 8, 15, '#061e26') +
      dot(0, 0, 14, '#090d12', '#96a6ac', 2) +
      dot(0, 0, 10, paint('alloy')) +
      path('M-7 0H7M0 -7V7', '#646a6e', 1.5),
  );
const parts = (x, y, n) =>
  g(
    x,
    y,
    repeat(
      n,
      (i) =>
        rect(0, i * 15, 23, 9, paint('alloy'), 2) + rect(5, i * 15, 13, 9, i % 2 ? '#8e7056' : '#151d20', 1),
    ),
  );
const pcb = (w, h, color = paint('board')) =>
  rect(0, 14, w, h, '#072325', 9) +
  rect(0, 0, w, h, color, 9, 'stroke="#9eb3ab" stroke-width="2"') +
  [16, w - 16]
    .map((x) => dot(x, 16, 7, '#0a1822', '#c8a870', 4) + dot(x, h - 16, 7, '#0a1822', '#c8a870', 4))
    .join('');
const badge = (x, y, n) => dot(x, y, 24, '#f5fcff', '#0986a1', 3) + label(x, y + 8, String(n), 23, sea);
const digitals =
  g(
    19,
    30,
    pcb(262, 240, '#573f2a') +
      repeat(3, (i) => cap(52 + i * 67, 48) + cap(52 + i * 67, 191) + chip(30 + i * 68, 92, 50, 52)),
  ) +
  g(
    306,
    30,
    pcb(645, 240) +
      repeat(
        3,
        (i) =>
          rect(52 + 117 * i, 9, 84, 80, paint('alloy'), 5) +
          chip(58 + 117 * i, 128, 71, 70) +
          parts(138 + i * 117, 122, 6),
      ) +
      chip(465, 62, 115, 112, 'USB') +
      parts(416, 70, 9),
  ) +
  g(
    988,
    30,
    pcb(298, 240, '#343353') +
      rect(64, 47, 172, 146, paint('alloy'), 5) +
      rect(70, 55, 159, 131, '#89919a', 3) +
      label(149, 126, 'RF', 31, '#27323d') +
      dot(37, 57, 12, '#c9974b') +
      dot(261, 57, 12, '#c9974b'),
  ) +
  g(
    68,
    307,
    pcb(1176, 371) +
      chip(94, 84, 170, 165, 'LINUX') +
      parts(45, 61, 17) +
      parts(287, 77, 15) +
      repeat(3, (i) => chip(365, 55 + i * 105, 82, 58)) +
      chip(574, 56, 237, 235, 'FPGA') +
      parts(527, 48, 19) +
      parts(838, 48, 19) +
      repeat(5, (i) => cap(915 + i * 47, 49) + cap(915 + i * 47, 305)) +
      rect(943, 135, 125, 85, paint('alloy'), 8) +
      label(1006, 186, 'CLK', 26, dark) +
      parts(1100, 109, 9),
  );
const analog =
  g(
    26,
    392,
    pcb(493, 291, '#144943') +
      repeat(6, (i) =>
        g(36 + 75 * i, 0, cap(22, 236) + cap(22, 185) + chip(0, 91, 44, 51) + parts(7, 21, 3)),
      ),
  ) +
  g(
    540,
    392,
    pcb(315, 291) +
      chip(39, 90, 94, 110, 'ADC') +
      chip(184, 90, 94, 110, 'DAC') +
      repeat(5, (i) => cap(60 + i * 49, 40) + cap(60 + i * 49, 242)),
  ) +
  g(
    875,
    392,
    pcb(425, 291, '#144943') +
      repeat(8, (i) =>
        g(
          35 + 96 * (i % 4),
          40 + 127 * Math.floor(i / 4),
          chip(0, 0, 51, 50) + parts(63, 0, 4) + cap(24, 85),
        ),
      ),
  );
const plane = (y, art) => oblique(90, y, art);
const loc = (y, x, v, n) => badge(90 + x * 0.76 - v * 0.36, y + x * 0.06 + 0.33 * v, n);
const rails = [
  [90, 380],
  [349, 143],
  [1352, 222],
  [1093, 459],
]
  .map(([x, y]) => path('M' + x + ' ' + y + 'v938', '#a3b5c0', 1.7, 'none', 'stroke-dasharray="9 9"'))
  .join('');
const layerLabels = [
  ['HOUSING', 'Folded metal lid', 'Protective rails and side vents'],
  ['01   POWER', 'DC conversion', 'Regulation and sequencing'],
  ['02   NETWORK', 'LAN and expansion', 'Control and two audio links'],
  ['03   USB', 'Dedicated USB controller', 'SuperSpeed device interface'],
  ['04   RADIO', 'Dual-band Wi-Fi', 'Two external antenna feeds'],
  ['05   CONTROL', 'Embedded Linux', 'Remote control and metering'],
  ['06   AUDIO', 'Real-time FPGA', 'Distributed mixing and DSP'],
  ['07   TIMING', 'Low-jitter clock', 'Local and linked timing'],
  ['08   INPUT', 'Six mic preamps', 'Individual 48 V switching'],
  ['09   CONVERSION', 'Audio ADC and DAC', 'Six inputs and eight line outs'],
  ['10   OUTPUT', 'Balanced line drivers', 'Six AUX and stereo mains'],
];
const legend = layerLabels
  .map(([id, a, b], i) =>
    g(
      1410,
      158 + i * 123,
      label(0, 0, id, 17, sea, 'start') +
        label(0, 33, a, 25, dark, 'start') +
        label(0, 63, b, 20, muted, 'start', 400),
    ),
  )
  .join('');
const lower =
  plane(
    1230,
    rect(0, -720, 1320, 720, paint('top'), 10) +
      repeat(3, (i) => path('M30 ' + (-140 - i * 200) + 'h1260', '#606972', 2)),
  ) +
  '<g transform="matrix(.36 -.33 0 .76 1093.2 1309.2)">' +
  sideWall +
  '</g>' +
  '<g transform="matrix(.76 .06 0 .76 90 1230)">' +
  feet +
  use('front') +
  '</g>';
const upper =
  plane(390, rect(0, -720, 1320, 720, paint('top'), 13) + path('M14 -10h1290', '#656e74', 3)) +
  path('M90 390l1003 79 259 -238v24l-259 238L90 414Z', '#414c56', 2, '#171c23') +
  path('M1093 469v22', '#828d97', 2);
render(
  '07-exploded',
  1850,
  1760,
  'Exploded functional layout',
  'Conceptual separation of power, network, radio, digital processing, analog inputs and outputs. Component placement and board outlines are illustrative.',
  paper(1850, 1760) +
    page('07', 'Inside the module', 1850) +
    rails +
    lower +
    plane(1136, g(0, -720, analog)) +
    loc(1136, 238, -328, 8) +
    loc(1136, 699, -328, 9) +
    loc(1136, 1094, -328, 10) +
    plane(805, g(0, -720, digitals)) +
    loc(805, 150, -694, 1) +
    loc(805, 490, -694, 2) +
    loc(805, 825, -694, 3) +
    loc(805, 1130, -694, 4) +
    loc(805, 247, -48, 5) +
    loc(805, 764, -48, 6) +
    loc(805, 1085, -48, 7) +
    upper +
    legend +
    label(1409, 1547, 'PANEL', 17, sea, 'start') +
    label(1409, 1580, 'Metal chassis', 25, dark, 'start') +
    label(1409, 1610, 'Front audio connector panel', 20, muted, 'start', 400) +
    label(1410, 1689, 'Functional study only', 24, dark, 'start') +
    label(1410, 1720, 'PCB layout remains open.', 20, muted, 'start', 400),
  common + def('front', front),
);

const sizes = [1, 2, 3, 6];
const scaleRows = sizes
  .map((count, i) => {
    const y = 225 + i * 225;
    const n = count * 6;
    return g(
      0,
      y,
      rect(46, 0, 1408, 207, i === 3 ? '#112b3b' : '#ffffff', 14) +
        label(96, 118, String(count), 56, i === 3 ? cyan : sea, 'start') +
        repeat(count, (j) =>
          use('front', 186 + (j % 2) * 215, 106 - Math.ceil(count / 2) * 33 + Math.floor(j / 2) * 66, 0.145),
        ) +
        [n, n, count * 2, count * 8]
          .map((num, k) => label([704, 886, 1092, 1320][k], 123, String(num), 54, i === 3 ? white : dark))
          .join('') +
        label(
          1092,
          158,
          count + (count === 1 ? ' pair' : ' pairs'),
          21,
          i === 3 ? cyan : muted,
          'middle',
          400,
        ),
    );
  })
  .join('');
const scaleHead = ['Units', 'Mic / line', 'AUX', 'Main L / R', 'All XLR outs']
  .map((s, i) => label([112, 704, 886, 1092, 1320][i], 184, s, 24, muted))
  .join('');
render(
  '08-scale',
  1500,
  1320,
  'Modular capacity',
  'One, two, three and six modules give 6, 12, 18 and 36 inputs, the same number of auxiliary outputs, and 2, 4, 6 and 12 main output connectors respectively.',
  paper(1500, 1320) +
    page('08', 'Physical connections by system size') +
    scaleHead +
    scaleRows +
    label(60, 1182, 'USB audio objective', 26, sea, 'start') +
    label(60, 1227, 'One interface with up to 64 recording and 64 playback channels.', 27, dark, 'start') +
    label(
      60,
      1272,
      'Totals count physical connectors. Shared bus routing and simultaneous stream limits remain open.',
      23,
      muted,
      'start',
      400,
    ),
  common + def('front', front),
);
assert.equal((front.match(/href="#combo"/g) || []).length, 6);
assert.equal((front.match(/href="#xlr"/g) || []).length, 8);
assert.equal((chain.match(/data-module=/g) || []).length, 6);
assert.equal((cables.match(/data-cable=/g) || []).length, 5);
assert.equal(new Set(rearPorts).size, 8);
assert.equal((front.match(/class="status-led"/g) || []).length, 4);
assert.deepEqual(
  [...front.matchAll(/data-port="([^"]+)"/g)].map((m) => m[1]),
  [
    'IN 1',
    'IN 2',
    'IN 3',
    'AUX 1',
    'AUX 2',
    'AUX 3',
    'MAIN L',
    'IN 4',
    'IN 5',
    'IN 6',
    'AUX 4',
    'AUX 5',
    'AUX 6',
    'MAIN R',
  ],
);
