// SPDX-License-Identifier: MIT
// Run with Node.js from any directory. Produces editable, self-contained SVG artwork.
// Concept proportions in 4 drawing units per mm. Never use for fabrication.
import { readFileSync, writeFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import {
  body,
  lidMark,
  limits,
  depthZones,
  columns,
  rows,
  analog,
  frontFeatures,
  grips,
  acEntry, iecEntry,
  rearFeatures,
  outerRadius,
  analogFit,
  panelInset,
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
// Rear-mount bodies are hidden by the panel. The visible fixing diagonal is
// mirrored from Neutrik's rear-face cutout view.
const screwOffset = (4 * analogFit.pitch) / 2;
const flange = () =>
  use('bolt', -screwOffset, -screwOffset, 1.48) + use('bolt', screwOffset, screwOffset, 1.48);
const rim =
  dot(0, 0, 44, '#06070a') +
  dot(0, 0, 41, paint('inner'), paint('alloy'), 3.8) +
  dot(0, 0, 34, '#07090c', '#181b20', 4);
const combo =
  flange() +
  dot(0, 0, 44, '#050608', '#636970', 1) +
  dot(0, 0, 41, paint('inner'), '#111316', 3) +
  dot(0, 0, 34, paint('darkmetal'), '#585f64', 1.3) +
  rect(-20, -65.65, 40, 25, paint('alloy'), 9) +
  path('M-12 -54H12', '#545960', 3) +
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
const [fw,fh,,fr] = acEntry.flange;
const ac =
  rect(-fw*2,-fh*2,fw*4,fh*4,'#161c24',fr*4,'stroke="#4a5159" stroke-width="2"') +
  [-1,1].map(s=>[-1,1].map(t=>dot(100*s,48.8*t,7,'#10141b','#89929a',2)).join('')).join('') +
  acEntry.sockets.map(([x,d],i)=>g(x*4,0,
    dot(0,0,d*2,'#303943','#697580',2) + dot(0,0,d*2-8,'#080b11') +
    rect(-8,-d*2+4,16,12,'#080b11') + dot(0,0,d*2-17,'#141a20','#626b74',4) +
    dot(0,0,i?9:6,i?'#06090c':'#bec5ce','#7a848d',2))).join('');
const [ax,ay,aw,ah] = iecEntry.rocker;
const [iw,ih,,ir] = iecEntry.flange;
const iec =
  rect(-iw*2,-ih*2,iw*4,ih*4,'#161c24',ir*4,'stroke="#4a5159" stroke-width="2"') +
  rect(-76,-49,82,98,'#06080a',5) +
  rect((ax-aw/2)*4,(ay-ah/2)*4,aw*4,ah*4,paint('bezel'),6) +
  path('M-58 0h13',white,3) + dot(-17,0,6,'none',white,2.5) +
  path('M'+iecEntry.socket.map(([x,y])=>[x*4,-y*4].join(' ')).join('L')+'Z','#39434d',3,'#050609') +
  iecEntry.blades.map(([x,y])=>rect(4*x-8,-4*y-4,16,8,paint('alloy'),1)).join('');
const dim = (x, y, w, s) =>
  path('M' + x + ' ' + (y - 9) + 'v18m0 -9h' + w + 'm0 -9v18', '#6b8794', 1.8) +
  label(x + w / 2, y - 12, s, 22, muted);

const vertical = (x, y, w, t) =>
  '<g transform="translate(' + x + ' ' + (y + w) + ') rotate(-90)">' + dim(0, 0, w, t) + '</g>';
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

// All housing dimensions use four units per mm, including the control strip.
// One set of connector centres drives the views, plug study and patch cords.
const mm = (n) => +(n * 4).toFixed(4);
const W = mm(body.width),
  H = mm(body.height),
  D = mm(body.depth);
writeFileSync(new URL('panel-centres.csv', import.meta.url), panelSchedule());
const casework = (w, h) => {
  const t = mm(body.wall);
  return (
    rect(0, 0, w, h, paint('edge'), mm(outerRadius)) +
    rect(
      t,
      t,
      w - 2 * t,
      h - 2 * t,
      paint('panel'),
      mm(body.innerRadius),
      'stroke="#090b0e" stroke-width="1.2"',
    ) +
    path('M0 ' + h / 2 + 'h' + t + 'M' + (w - t) + ' ' + h / 2 + 'h' + t, '#080b10', 1.6)
  );
};
// The same paper artwork is embedded in the CAD viewer and printed at 1:1.
const overlay = (face) => {
  const file = new URL('../../../mechanical/labels/' + face + '.svg', import.meta.url);
  const artwork = readFileSync(file, 'utf8').match(
    /<g data-layer="art">([\s\S]*?)<\/g>\s*<g data-layer="cuts"/,
  );
  assert.ok(artwork, 'Missing panel artwork in ' + face);
  return g(0, 0, artwork[1].replaceAll('\r\n', '\n'), mm(1));
};
const sockets = analog
  .map(({ x, y, name, rotation }) =>
    use(
      name.startsWith('I/O') ? 'combo' : 'xlr',
      mm(x),
      mm(y),
      rotation ? -1 : 1,
      'data-port="' + name + '"',
    ),
  )
  .join('');
const wings = (frontView) =>
  [-mm(grips.offset), W + mm(grips.offset)]
    .map((x) =>
      g(
        x,
        0,
        rect(-40, 4, 80, H - 8, paint('panel'), 9) +
          [-1, 1]
            .map((i) =>
              frontView
                ? dot(0, (H + i * mm(grips.pitch)) / 2, 24, paint('darkmetal'), '#05090b', 2)
                : use('bolt', 0, (H + i * mm(grips.pitch)) / 2, 1.5),
            )
            .join('') +
          (frontView ? rect(-16, 16, 32, 288, paint('grip'), 16, 'stroke="#424b50" stroke-width="1"') : ''),
      ),
    )
    .join('');
const front =
  casework(W, H) +
  overlay('front') +
  sockets +
  frontFeatures
    .map(({ shape, x, y, name }) => {
      const art = {
        antenna: use('antenna'),
        jack:
          use('bolt', -39.6, -39.6) +
          use('bolt', 39.6, 39.6) +
          dot(0, 0, 43, paint('inner'), green, 3) +
          use('jack', 0, 0, 0.85) +
          rect(-15, -57, 30, 15, paint('alloy'), 4),
        usb: use('usb', 0, 0, 0.8),
        phones:
          dot(0, 0, mm(14.55 / 2), paint('alloy')) +
          dot(0, 0, 21.8, paint('inner')) +
          dot(0, 0, mm(6.35 / 2), '#020304', paint('alloy'), 2),
        level: dot(0, 0, 23, paint('darkmetal'), '#778490', 2) + path('M-6 -9L-12 -18', white, 3),
      };
      return g(mm(x), mm(y), art[shape], 1, 'data-front="' + name + '"');
    })
    .join('');

const rearX = Object.fromEntries(rearFeatures.map((p) => [p.name, mm(p.x)])),
  rearY = mm(rearFeatures.find((p) => p.name === 'LINK A').y);
const rear =
  casework(W, H) +
  overlay('rear') +
  rect(mm(157),mm(2.9),mm(66),mm(39.1),'#344758',3) +
  rearFeatures
    .map(({ shape, x, y, name }) => use(shape, mm(x), mm(y), 1, 'data-port="' + name + '"'))
    .join('') +
  rect(mm(185),mm(42),mm(18.5),mm(32),'#344758',3);
// Same operator-facing hardware in the two mechanically exclusive states.
const wall =
  rect(0, 0, D, H, paint('panel')) +
  rect(0, 0, D, mm(outerRadius), paint('edge')) +
  rect(0, H - mm(outerRadius), D, mm(outerRadius), paint('edge')) +
  path('M0 ' + H / 2 + 'H' + D, '#080b10', 2.4);
const markArt = readFileSync(new URL('../../../mechanical/labels/Betty.svg', import.meta.url), 'utf8').match(
  /<\/title>\s*([\s\S]*?)<\/svg>/,
)[1];
const markSize = mm(lidMark.size);
const lid =
  rect(0, 0, W, D, paint('top')) +
  g((W - markSize) / 2, (D - markSize) / 2, markArt, markSize / 180) +
  [0, W - mm(outerRadius)].map((x) => rect(x, 0, mm(outerRadius), D, paint('edge'))).join('');
const core =
    paints +
    def('bolt', bolt) +
    grad('grip', ['#586167', '#fcffff', '#aaaeb1', '#616771', '#eaeef2'], 1, 0) +
    def('grips', wings(true)) +
    def('brackets', wings(false)),
  common = core + def('jack', jack),
  faces =
    common +
    def('usb', usb) +
    def('antenna', antenna) +
    def('combo', combo) +
    def('xlr', xlr) +
    def('front', front),
  backs = common + def('setup', '<circle r="'+mm(1.5)+'" fill="#060c10"/><circle r="'+mm(1.1)+'" fill="#cbd6da"/>') + def('link', link) + def('ac', ac) + def('iec', iec) + def('rear', rear),
  sides = core + def('wall', wall);
const all = faces + backs.slice(common.length) + sides.slice(core.length);

// A functional boundary drawing. No conductor routing, contact assignments or mains diagram.
{
  const block = (x,y,w,title,sub) =>
    rect(x,y,w,87,'#ffffff',10,'stroke="#b9d3dd" stroke-width="2"') +
    ink(x+20,y+35,title,24) + note(x+20,y+65,sub,19);
  const cards = (rack,x) =>
    rect(x,142,660,252,dark,15) +
    ink(x+30,189,rack?'02    Rack dock':'01    Desk cord',27,rack?gold:cyan) +
    ink(x+30,239,rack?'Dock occupies C14':'C13 fits the switched C14',23,white) +
    ink(x+30,281,rack?'Local off can leave OUT live.':'The rack dock is removed.',19,'#bfced9',400) +
    ink(x+30,319,rack?'One feed for a qualified chain.':'USB can still carry audio.',19,'#bfced9',400) +
    g(x+497,322,use('iec'),.96) +
    (rack ? rect(x+398,155,253,150,'#344758',4)+g(x+525,230,use('ac'),.94)+
      rect(x+505,301,72,78,'#344758',4)+
      label(x+467,246,'IN',18,white)+label(x+574,246,'OUT',18,gold)
     : label(x+498,230,'DOCK REMOVED',16,'#a7c5d1'));
  draw(31,'power-map','BETTY   /   One switched inlet, two ways to use it',1500,945,
    'The desk cord and dock cannot occupy the same C14. The local rocker controls only the mixer. Isolated DC goes to MAIN. Cooling and USB limits are monitored on the DC side.',
    cards(false,60)+cards(true,780)+
    label(750,442,'BOTH MODES USE THE SAME LOCAL ROCKER',18,sea,'middle',700,2)+
    block(60,481,300,'Switched C14','KEB2 4302.2002')+arrow(370,525,441,525)+
    block(452,481,310,'RPS-65-24','65 W before derating')+arrow(775,525,942,525)+
    label(855,506,'W09  ·  24 V',19,sea)+
    block(957,481,483,'MAIN  /  J109','Isolated DC input and local converters')+
    rule(612)+
    ink(60,659,'LOW-VOLTAGE SUPERVISION',19,sea)+
    block(60,689,390,'J110  /  Fan','W11   ·   5 V, PWM and tachometer')+
    block(480,689,390,'J111  /  Supply air','W12   ·   10 kΩ temperature probe')+
    block(900,689,540,'STM32  /  Load limits','Faults block requests. No mains switching.')+
    rect(60,819,1380,82,'#ffecd2',12)+
    ink(88,868,'Unpowered study. The dock, protective measures and chain rating still require independent review.',23,'#78431a'),
    backs);
}
const caption = (y, a, b) => ink(62, y, a, 27) + note(62, y + 43, b);
draw(
  2,
  'front',
  'Betty   /   Stage patch and control',
  1500,
  816,
  'Twelve FLEX sockets, two fixed Main XLRs, one Wi-Fi antenna, NETWORK, USB-C and PHONES with LEVEL.',
  g(155, 159, use('grips') + use('front'), 1.25) +
    caption(
      647,
      'I/O 01–12    /    Choose input or output for each XLR or TRS socket in the app',
      'The dedicated XLRs always carry Main L/R. LEVEL changes only the 6.35 mm stereo PHONES jack.',
    ) +
    note(
      62,
      743,
      'Use a tablet for control. NETWORK carries system audio. USB-C targets local audio and wired management.',
    ),
  faces,
);
draw(
  3,
  'rear',
  'Betty   /   Expansion and AC power',
  1500,
  816,
  'Recessed Wi-Fi setup, two LINK sockets, an IEC inlet with a rocker and a TRUE1 TOP inlet and outlet. Front handles project beyond both sides of the body.',
  g(155, 159, use('brackets') + use('rear'), 1.25) +
    caption(
      647,
      'LINK B → LINK A    /    Connect each mixer to the next',
      'Rack dock shown. Remove it for a standard IEC desk cord. Keep the prototype unpowered.',
    ) +
    note(
      62,
      743,
      'The dock moves the rack connectors 53 mm rearward. Allow more space for plugs and cable bends.',
    ),
  backs,
);
draw(
  4,
  'enclosure',
  'Compact mixer   /   Top',
  1500,
  910,
  'Takachi UCS study, 238 mm wide and 140 mm deep. A recessed silver Betty monogram with three coloured faders faces the front.',
  g(274, 189, lid) +
    vertical(229, 189, D, '140 mm') +
    dim(274, 829, W, '238 mm') +
    label(750, 153, 'REAR   /   EQUIPMENT CONNECTIONS', 19, sea) +
    label(750, 776, 'FRONT   /   ALL ANALOG AUDIO', 17, sea) +
    note(
      62,
      864,
      `Betty   /   ${lidMark.size} mm artwork centred on the lid   ·   ${lidMark.depth} mm recess   ·   Forming trial pending.`,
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
      '83 mm with S feet. Joint and screw details need confirmation on the configured enclosure.',
    ),
  sides,
);
const detail = (x, y, t, a, b) => ink(x, y, t, 24, sea) + ink(x, y + 41, a, 24) + note(x, y + 78, b, 20);

draw(
  6,
  'connectors',
  'Which cable goes where?',
  1730,
  1180,
  'Each NCJ6FA-H accepts XLR or TRS for the software-selected direction. The two male XLRs carry Main L/R. Rear services use separate ports.',
  ink(62, 154, 'FRONT    /    STAGE PATCH', 22, sea) +
    use('front', 60, 190, 1.14) +
    detail(1190, 212, 'INPUT', 'XLR or 6.35 mm TRS', '48 V only for a compatible XLR mic.') +
    detail(1190, 344, 'OUTPUT', 'Balanced XLR or TRS send', 'Custom XLR lead with a male mixer end.') +
    detail(1190, 476, 'FIXED PAIR', 'Main L and R on male XLR', '6.35 mm stereo PHONES follows Main L/R.') +
    rule(610, 1730) +
    ink(62, 672, 'REAR    /    EQUIPMENT', 22, sea) +
    use('rear', 60, 709, 1.14) +
    detail(1190, 729, 'POWER', 'IEC or TRUE1 TOP', 'One source at a time.') +
    detail(1190, 859, 'LINK A AND B', 'Mixer expansion only', 'Use NETWORK for computer audio.') +
    detail(1190, 989, 'FRONT CONTROL', 'Wi-Fi, NETWORK and USB-C', 'Wi-Fi carries control only.') +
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
    use('wall', 131, 827, 1) +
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
      '19 mm on I/O   ·   19.2 mm on Main L/R',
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
  'Six examples for the same twelve sockets. Green IN, blue OUT. The two Main XLRs are fixed outputs.',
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
    note(63, 962, 'Main L/R remains available for all 4,096 FLEX maps. PHONES follows the Main bus.'),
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
  label(27, 41, 'BETTY  /  NETWORK', 15, white, 'start') +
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
          (m ? arrow(0, -73, 0, -113, '#7550a0', true, 3) + label(0, -131, 'NETWORK', 21, '#7550a0') : ''),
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
  'Two and six identical mixers with the network master at the first position. Each link carries synchronised audio and timing.',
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
      'Connect the PC to NETWORK on the master. Leave the unused expansion ports at each end open.',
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
    note(62, 867, 'M3 receives from M2 on LINK A and M4 on LINK B. NETWORK carries PC audio and control.') +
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
const stack = repeat(6, (i) =>
  g(
    0,
    sy + i * rackStep,
    ink(48, (H * z) / 2 + 8, 'M' + (i + 1), 23, i === 0 ? sea : dark) +
      rect(112, 0, 785, H * z + 6, '#ced9e0', 4) +
      use('grips', 276, 0, z) +
      use('front', 276, 0, z) +
      use('brackets', sx, 0, z) +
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
  ink(115, 155, 'FRONT   /   72 FLEX SOCKETS AND 12 MAIN OUTPUTS', 21, sea) +
    ink(1028, 155, 'REAR   /   AUDIO AND POWER PATHS', 21, sea) +
    stack +
    jumpers +
    repeat(5, (i) => {
      const y = sy+i*rackStep+mm(22)*z;
      const a = sx+mm(202.8)*z, b = sx+mm(174.8)*z;
      return ribbon('M'+a+' '+y+'c0 79 -'+(a-b)+' 79 -'+(a-b)+' '+rackStep,'#f5ab44',7) +
        dot(a,y,7,'#f5ab44')+dot(b,y+rackStep,7,'#f5ab44');
    }) +
    g(1359, 1272, laptop, 0.77) +
    ribbon(
      'M' +
        (276 + mm(217.5) * z) +
        ' ' +
        (sy + mm(34) * z) +
        'H959Q972 257 972 270V1512Q972 1531 991 1531H1327',
      '#8e62ba',
      7,
    ) +
    detail(
      112,
      1292,
      'INSTALLATION',
      'One per 2U tray   /   12U nominal',
      'Standard units shown with Wi-Fi whips removed.',
    ) +
    detail(112, 1448, 'REAR CABLES', 'LINK B → LINK A', 'Teal / audio. Amber / proposed AC through. Rating pending.') +
    ink(1022, 1327, 'M1   /   MASTER', 22, sea) +
    ink(1022, 1373, 'NETWORK to PC', 26) +
    note(1022, 1422, 'One group in the DAW.', 20),
  all + def('plug', plug),
);
// Operating modes, with the same front panel and label artwork as the fit study.
const lanes = [
  ['USB-C', 'One box', 'Local audio + wired management', 'USB 2.0 High-Speed  ·  UAC2 target', '#225eab'],
  [
    'NETWORK',
    'Whole group',
    'Computer audio, discovery and control',
    'Gigabit Ethernet  ·  Virtual Soundcard',
    sea,
  ],
  ['LINK A / B', 'Next box', 'Synchronous audio in both directions', 'Rear connectors  ·  B to A', '#93511e'],
  ['WI-FI', 'Remote control', 'Tablet, phone or computer control', 'No audio stream', '#6945a2'],
];
draw(
  18,
  'ecosystem',
  'BETTY   /   Four ways to connect',
  1600,
  1120,
  'USB-C serves one mixer. The master shares Gigabit Ethernet for computer audio and control. LINK carries inter-unit sound and timing. Wi-Fi serves control.',
  g(118, 205, use('grips') + use('front'), 0.83) +
    g(1090, 163, tablet, 0.83) +
    g(1008, 336, wifi, 1.16) +
    label(1266, 498, 'App or browser', 24, dark) +
    lanes
      .map(([port, scope, action, protocol, color], i) =>
        g(
          62,
          565 + 128 * i,
          rect(0, 0, 1476, 108, white, 10) +
            rect(0, 0, 10, 108, color, 4) +
            ink(38, 65, port, 27, color) +
            ink(338, 65, scope, 26) +
            ink(710, 45, action, 25) +
            note(710, 82, protocol, 21),
        ),
      )
      .join(''),
  faces,
);
draw(
  17,
  'listening',
  'Listening on stage   /   Wired audio',
  1560,
  970,
  'The engineer uses PHONES for Main L/R. The band gets AUX mixes on wired sends. Wi-Fi allows control only.',
  g(397, 184, use('grips') + use('front'), 0.8) +
    g(118, 213, cans, 0.72) +
    g(1297, 187, pa, 0.8) +
    rule(514, 1560) +
    [
      [
        66,
        '01   /   ENGINEER',
        'PHONES',
        '6.35 mm stereo TRS',
        'Main L/R on the local jack.',
        'LEVEL changes this jack only.',
      ],
      [
        568,
        '02   /   BAND',
        'AUX sends',
        'FLEX sockets in OUT mode',
        'Feed powered wedges or wired',
        'in-ear amplifiers with line audio.',
      ],
      [
        1060,
        '03   /   PA',
        'Main L/R',
        'Dedicated male XLRs',
        'The stereo PA feed stays',
        'available in every patch.',
      ],
    ]
      .map(([x, role, port, cable, a, b]) =>
        g(
          x,
          600,
          ink(0, 0, role, 21, sea) +
            ink(0, 59, port, 34) +
            note(0, 106, cable, 22) +
            note(0, 163, a) +
            note(0, 198, b),
        ),
      )
      .join('') +
    ink(66, 903, 'Phones and tablets control the mix over Wi-Fi. All stage listening stays wired.', 24, sea),
  faces,
);
const profiles = [1, 2, 3, 4, 5, 6];
draw(
  25,
  'scale',
  'One to six units   /   Direct channel map',
  1580,
  1020,
  'Six inputs and six outputs per unit at 96 kHz, 32-bit slots, excluding separate Main streams. Bandwidth is per direction.',
  note(
    64,
    166,
    'Starting patch   ·   Six inputs and six outputs on each unit   ·   96 kHz   ·   32-bit transport slots',
    25,
  ) +
    ['Units', 'FLEX sockets', 'Record', 'Play back', 'Mbit/s each way']
      .map((t, i) => ink([80, 294, 594, 846, 1125][i], 255, t, 23, sea))
      .join('') +
    profiles
      .map((n) =>
        g(
          60,
          290 + (n - 1) * 96,
          rect(0, 0, 1460, 82, n === 6 ? dark : white, 8) +
            [n, 12 * n, 6 * n, 6 * n, ((6 * n * 96 * 32) / 1000).toFixed(2)]
              .map((v, i) => ink([20, 234, 534, 786, 1065][i], 52, String(v), 27, n === 6 ? white : dark))
              .join('') +
            rect(1210, 34, 35 * n, 14, n === 6 ? cyan : sea, 5),
        ),
      )
      .join('') +
    note(
      64,
      924,
      'Fixed Main L/R sockets need no extra network channels when the mixer builds the Main mix.',
      22,
    ) +
    note(
      64,
      967,
      'Payload excludes protocol overhead. Recording and playback use separate full-duplex directions.',
      22,
    ),
);
draw(
  28,
  'network',
  'Inside the master   /   One shared NETWORK port',
  1610,
  1020,
  'One Gigabit link feeds a classifier. The FPGA handles timed packets. Control and configuration use a separate queue.',
  g(76, 239, laptop, 0.66) +
    ink(78, 554, 'Computer', 27) +
    note(78, 596, 'BETTY Virtual Soundcard', 22) +
    note(78, 632, 'Apps and browser', 22) +
    arrow(440, 375, 611, 375, sea, true, 5) +
    label(525, 342, '1 Gb/s', 21, sea) +
    g(
      620,
      245,
      rect(0, 0, 335, 265, dark, 14) +
        label(167, 68, 'NETWORK', 25, cyan) +
        label(167, 124, 'Gigabit PHY', 25) +
        label(167, 165, 'to FPGA MAC', 23) +
        label(167, 220, 'FPGA classifier', 20, cyan),
    ) +
    arrow(962, 318, 1092, 252, sea, true, 5) +
    arrow(962, 449, 1092, 542, '#6945a2', true, 5) +
    g(
      1106,
      148,
      rect(0, 0, 445, 225, '#d6ede9', 12) +
        ink(28, 53, 'FPGA', 29, sea) +
        ink(28, 103, 'Audio and timing', 23) +
        note(28, 149, 'Bounded queues and buffers', 21) +
        note(28, 186, 'Local DSP and LINK A / B', 21),
    ) +
    g(
      1106,
      448,
      rect(0, 0, 445, 225, '#e3e3f6', 12) +
        ink(28, 53, 'Controller', 29, '#6945a2') +
        ink(28, 103, 'Management', 23) +
        note(28, 149, 'Control, meters and discovery', 21) +
        note(28, 186, 'Configuration and updates', 21),
    ) +
    rule(744, 1610) +
    ink(69, 813, 'Wi-Fi carries control. USB-C carries local audio and wired control.', 26, sea) +
    note(
      69,
      874,
      'Test the worst traffic burst with the user interface busy. Verify clock stability and uninterrupted local mixing.',
    ) +
    note(69, 925, 'The Ethernet audio protocol, clock scheme and host drivers are still under review.'),
  faces,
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
  '1   /   Front and rear    ·    238 mm body   /   278 mm with handles',
  use('grips', 118, 95) + use('front', 118, 95) + use('brackets', 118, 448) + use('rear', 118, 448),
  all,
);
// Print pale outlines instead of solid black panels. Show depth allowances on the footprint.
const paperOutline = (x, y, w, h) => rect(x, y, w, h, 'none', 0, 'stroke="#152a38" stroke-width="1.6"');
const paperSide = (y, side, frontOnRight) =>
  paperOutline(84, y, D, H) +
  path('M84 ' + (y + H / 2) + 'h' + D, '#8797a5', 1) +
  label(84 + D / 2, y + H / 2 - 8, side, 21, dark) +
  label(84 + D / 2, y + H / 2 + 29, '140 × 80 mm', 19, muted) +
  label(84 + D / 2, y + H - 35, frontOnRight ? 'FRONT →' : '← FRONT', 16, sea);
fullSize(
  'print-sides',

  '2   /   Side profiles and front connections',
  paperSide(95, 'LEFT', true) +
    paperSide(448, 'RIGHT', false) +
    ink(722, 147, 'FRONT', 20, sea) +
    note(722, 197, 'USB-C  /  Local audio and control', 17) +
    note(722, 239, 'NETWORK  /  Audio and control', 17) +
    note(722, 281, 'Wi-Fi  /  Control only', 17) +
    note(722, 323, 'PHONES  /  Main L and R', 17) +
    ink(722, 499, 'REAR', 20, sea) +
    note(722, 549, 'LINK B to LINK A on the next unit', 17) +
    note(722, 591, 'AC OUT to next IN', 17) +
    note(722, 687, 'Allow room for plugs, airflow', 17) +
    note(722, 717, 'and the antenna.', 17),
  sides,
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
assert.equal((front.match(/class="status-led"/g) || []).length, 0);
assert.equal((front.match(/data-front=/g) || []).length, 5);
assert.equal((rear.match(/data-port=/g) || []).length, 5);
assert.ok(rear.includes('data-port="WIFI SETUP"') && rear.includes('href="#setup"'));
assert.ok(rear.includes('href="#iec"'));
for (const id of ['usb', 'antenna']) {
  assert.ok(front.includes('href="#' + id + '"') && !rear.includes('href="#' + id + '"'));
}
assert.ok(rear.includes('href="#ac"'));
assert.equal((front.match(/data-front="WI-FI"/g) || []).length, 1);
assert.equal((rear.match(/href="#link"/g) || []).length, 2);
assert.equal((stack.match(/data-module=/g) || []).length, 6);
assert.equal((jumpers.match(/data-cable=/g) || []).length, 5);

const tray =
  rect(0, 0, mm(body.rack), 355.6, '#455462', 4) +
  rect(66, 6, mm(body.rack) - 132, 336, '#152331', 4) +
  [33, mm(body.rack) - 33].map((x) => [85, 265].map((y) => use('bolt', x, y, 2.4)).join('')).join('') +
  use('grips', (mm(body.rack) - W) / 2, 15) +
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
    detail(70, 665, 'WIDTH', '278 mm across both handles', 'The rails and tray sides need space too.') +
    detail(
      788,
      665,
      'HEIGHT',
      '80 mm body in a 2U pitch of 88.90 mm',
      'S feet add 3 mm. Just 5.90 mm remains for the tray and gaps.',
    ) +
    detail(70, 853, 'FRONT', 'Keep both rows clear', 'Check antenna height and the front cover.') +
    detail(
      788,
      853,
      'REAR',
      'Leave room beyond the 140 mm body',
      'Allow for the AC lead and both LINK cables.',
    ) +
    note(70, 1020, 'Concept tray. Verify retention, cooling, weight and access before a live installation.'),
  faces,
);
const reserve = (p, c) => rect(p.left, p.top, p.right - p.left, p.bottom - p.top, c, 1);
const facePlan =
  rect(0, 0, body.width, body.height, '#cbd5df', outerRadius) +
  rect(limits.left, limits.top, body.insideWidth, body.insideHeight, white) +
  analog
    .map(
      (p) =>
        reserve(p, p.name.startsWith('MAIN') ? dark : sea) +
        dot(p.x, p.y, 9.4, 'none', '#ffffff90', 0.32) +
        label(p.x, p.y + 1.5, p.name.split(' ')[1], 4.5, white),
    )
    .join('') +
  frontFeatures
    .map(
      (p) =>
        reserve(p, dark) +
        label(
          p.x,
          p.y + 0.95,
          { 'MAIN PHONES': 'JACK', 'PHONES LEVEL': 'VOL', NETWORK: 'NET' }[p.name] || p.name,
          2.85,
          white,
          'middle',
          700,
          0,
        ),
    )
    .join('');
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
  'Takachi UCS238-80-140BB3KS   /   Fit study',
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
      '28 mm across   ·   34 mm between rows   ·   2.4 mm between adjacent bodies   ·   1.8 mm between terminal fields',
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
    note(849, 1114, 'R3 inside. R5.5 outside assumes a uniform 2.5 mm wall.', 21) +
    rule(1190, 1600) +
    ink(66, 1252, 'Proposed fit only. Verify assembly and cooling before cutting panels.', 23),
  '',
);

// Shared engineering views. The daylight opening is an extrusion study, not the blank size.
const footPair = (length) =>
  [16, length - 16]
    .map((pos) => g(mm(pos), H, path('M-21.6 0H21.6L20.4 12H-20.4Z', 'none', 0, '#111820')))
    .join('');
const frontProfile = use('front') + footPair(body.width);
const sideProfile =
  use('wall') +
  footPair(body.depth) +
  rows
    .map((y, i) =>
      rect(
        -mm(7.713 - panelInset - body.panel),
        mm(y + (i ? 11 : -16.413)),
        mm(7.713 - panelInset - body.panel),
        mm(5.413),
        '#667988',
        3,
      ),
    )
    .join('');
draw(
  29,
  'envelope',
  'UCS238-80-140BB3KS   /   Orthographic fit study',
  1930,
  1470,
  'Front, right and top at the same scale. R3 inner bend, nominal 2.5 mm wall, 238 by 80 by 140 mm bare body. Proposed S feet add 3 mm. No cables or antennas.',
  ink(124, 163, 'TOP', 23, sea) +
    g(123.6, 204, lid, 1.03) +
    vertical(84, 204, D * 1.03, '140 mm') +
    dim(123.6, 826, W * 1.03, '238 mm') +
    ink(1180, 164, 'CASE REFERENCE    /    MILLIMETRES', 22, sea) +
    detail(1180, 245, 'EXTRUSION', '2.5 wall   ·   R3 inside', 'R5.5 outside assumes constant thickness.') +
    detail(1180, 403, 'PANEL', '1.5 sheet in a 2.0 groove', 'Shown centred, face 3.25 behind the rim.') +
    detail(
      1180,
      561,
      '2U RACK PITCH',
      '88.90 − 80 − 3 = 5.90',
      'Allow for the tray, retention and clearance.',
    ) +
    note(1180, 759, `Betty lid mark   ·   ${lidMark.depth} mm recess proposed.`, 22) +
    rule(862, 1930) +
    ink(124, 921, 'FRONT', 23, sea) +
    ink(1260, 921, 'RIGHT    /    FRONT AT LEFT', 23, sea) +
    g(123.6, 951, frontProfile, 1.03) +
    vertical(88, 951, H * 1.03, '80 mm') +
    g(1260, 951, sideProfile, 1.03) +
    vertical(1209, 951, mm(83) * 1.03, '83 mm') +
    dim(1260, 1346, D * 1.03, '140 mm') +
    note(124, 1359, 'S feet shown at example positions. Recess and latch travel need a physical check.', 21) +
    note(
      124,
      1420,
      'Case envelope only. Allow extra depth for the latch, rear hardware, antenna, plugs and cable bends.',
      23,
    ),
  all,
);
const referenceFace =
  rect(0, 0, W, H, white, mm(outerRadius), 'stroke="#112433" stroke-width="1.4"') +
  rect(
    mm(body.wall),
    mm(body.wall),
    W - 2 * mm(body.wall),
    H - 2 * mm(body.wall),
    'none',
    mm(body.innerRadius),
    'stroke="#7a9aa9" stroke-width="1"',
  ) +
  analog
    .map((p) =>
      g(
        mm(p.x),
        mm(p.y),
        dot(0, 0, mm(analogFit.bore / 2), 'none', sea, 1.5) +
          [-1, 1]
            .map((i) => dot(i * screwOffset, i * screwOffset, mm(analogFit.fixing / 2), 'none', dark, 1.3))
            .join('') +
          path('M-12 0h24M0 -12v24', muted, 0.8) +
          label(0, 26, p.name, 11, dark),
        1,
        'data-pattern="' + p.name + '"',
      ),
    )
    .join('') +
  frontFeatures
    .map((p) =>
      rect(
        mm(p.left),
        mm(p.top),
        mm(p.right - p.left),
        mm(p.bottom - p.top),
        'none',
        2,
        'stroke="#855314" stroke-dasharray="5 4" stroke-width="1.4"',
      ),
    )
    .join('');
fullSize(
  'print-reference',
  '4   /   Front reference    ·    Outside view',
  g(118, 127, referenceFace) +
    dim(118, 496, W, '238 mm case rim') +
    vertical(86, 127, H, '80 mm') +
    ink(85, 565, 'CONNECTOR PATTERN     /     mm', 18, sea) +
    note(85, 604, '14 × Ø22 min   ·   28 × Ø3.2 min', 18) +
    note(85, 638, 'Fixings span 19.8 in both X and Y.', 18) +
    note(85, 672, 'Centres at ±9.9 on the shown diagonal.', 18) +
    ink(614, 565, 'REFERENCE ONLY', 18, sea) +
    note(614, 604, 'Rows at 23 and 57. Column pitch 28.', 18) +
    note(614, 638, 'Dashed outlines reserve device space.', 18) +
    note(614, 672, 'Outer outline is the case rim. Confirm blank size.', 18) +
    ink(85, 739, 'STEP contacts near fixings. Check both socket types on a sample first.', 18, dark),
  '',
);

const warningInk = '#af461c';
const flagContact = (x, main) => {
  const hits = main
    ? [[8.12, 10.0]]
    : [
        [-8.68, 6.69],
        [8.47, 9.15],
      ];
  const at = (x, y, body) => g(x * 16, y * 16, body);
  return g(
    x,
    481,
    rect(-237, -237, 474, 474, white, 14, 'stroke="#cbd9df" stroke-width="2"') +
      dot(0, 0, 176, '#e2eef2', sea, 2.6) +
      path('M-205 0H205M0 -205V205', '#9bb8c3', 1.7, 'none', 'stroke-dasharray="6 6"') +
      [-1, 1]
        .map((i) => at(i * 9.9, i * 9.9, dot(0, 0, 25.6, bg, dark, 2) + path('M-9 0H9M0 -9V9', dark, 1.5)))
        .join('') +
      label(0, -43, 'Ø22', 27, sea) +
      label(0, 48, 'Socket axis', 19, muted) +
      hits
        .map(([x, y], i) =>
          at(
            x,
            y,
            dot(0, 0, 16, '#e367253e', warningInk, 1.6) +
              dot(0, 0, 5, warningInk) +
              label(x < 0 ? -26 : -25, y >= 9 ? -23 : 39, main ? 'C' : i ? 'B' : 'A', 21, warningInk),
          ),
        )
        .join(''),
    1,
    'data-check="' + (main ? 'main' : 'combo') + '"',
  );
};
draw(
  30,
  'panel-check',
  'Panel check   /   Contact near the fixings',
  1660,
  1040,
  'Approximate regions where the two connector solids intersect a 1.5 mm panel at the nominal mounting plane. Marks are enlarged and are not drilling instructions.',
  ink(70, 171, 'UPPER ROW    /    OUTSIDE VIEW', 21, sea) +
    ink(75, 220, 'NCJ6FA-H    ·    I/O 01–06', 25) +
    ink(632, 220, 'NC3MAH    ·    MAIN L', 25) +
    flagContact(308, false) +
    flagContact(867, true) +
    detail(1154, 268, 'OPENINGS', 'Ø22 centre   ·   Ø3.2 fixings', '19.8 mm pitch along each axis.') +
    ink(1154, 429, 'MAXIMUM OVERLAP DEPTH', 21, warningInk) +
    ink(1154, 477, 'A     0.026 mm', 24) +
    ink(1154, 524, 'B     0.245 mm', 24) +
    ink(1154, 571, 'C     0.507 mm', 24) +
    note(1154, 632, 'STEP intersections at nominal seating.', 21) +
    note(1154, 671, 'Markers enlarged for visibility.', 21) +
    rule(777, 1660) +
    ink(71, 839, 'Rotate the marked positions 180° for the lower row.', 24, sea) +
    note(
      71,
      889,
      'Check the actual seating face, mounting hardware and both rows on a 1.5 mm sample before releasing cutouts.',
      22,
    ) +
    note(
      71,
      938,
      'The figures show local overlap in the imported models. They do not specify a machining allowance.',
      22,
    ),
  '',
);
