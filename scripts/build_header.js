/**
 * Builds assets/header.svg, the looping LED-scoreboard header at the top of the README.
 *
 *     node scripts/build_header.js
 *
 * It looks like a video but is one SVG file: no JavaScript, no external files, so it
 * autoplays inside a GitHub README. The board is a 200x50 grid of LEDs. Every scene is
 * drawn on that grid, and one shared CSS clock (LOOP seconds) moves the scenes in whole-LED
 * steps. The name is on the board at both 0s and LOOP, so the loop has no visible seam.
 *
 * To change what it says, edit the "copy" block. The build fails if a line is too wide.
 */

const fs = require("fs");
const path = require("path");

const OUT = path.join(__dirname, "..", "assets", "header.svg");

// ---------------------------------------------------------------- copy

const NAME = "ADRIAN SHAHNAZARI";
const SUBTITLE = "COMP ENG @ LASSONDE";
const ROLES = ["HARDWARE", "SOFTWARE", "HACKATHONS"];
const PROJECTS = [
  { icon: "hive", name: "HIVELANE", line: "NO MORE AI AGENT COLLISIONS" },
  { icon: "ball", name: "PICKS", line: "ME VS MY OWN C++ MODEL" },
];
// After the WINNER flash, one page per win. `cup` adds a small trophy at that column.
const WIN_FLASH = "WINNER";
const WINS = [
  { icon: "cup", name: "ELENCHUS", lines: ["BEST USE OF ELEVENLABS", "CURSOR X TORONTO TECH WEEK"] },
  { icon: "face", name: "HUMANCRAFT", lines: ["HACK THE NORTH 2026", "PLAY MINECRAFT AS YOURSELF"], cup: 170 },
];
const CLOSER = ["LOOKING FOR", "2027 INTERNSHIPS"];
const ALT =
  "Adrian Shahnazari Darcheh, computer engineering at Lassonde, York University. Hardware, software, hackathons. " +
  "Projects: Hivelane, Picks. Winner: Elenchus, Best Use of ElevenLabs at Cursor x Toronto Tech Week, and HumanCraft at Hack the North 2026. " +
  "Looking for 2027 internships.";

// ---------------------------------------------------------------- board

const COLS = 200;
const ROWS = 50;
const PITCH = 6.4; // SVG units per LED: 1280 x 320
const LOOP = 16.4;

const WHITE = "#f5f8ff";
const BLUE = "#4d9bff";
const AMBER = "#ffc12e";
const GREEN = "#4fd46b";
const SKIN = "#e0a47c";
const BROWN = "#8a5a35";
const BOARD = "#050a16";
const UNLIT = "#111c33";

// ---------------------------------------------------------------- type: 7 rows tall, drawn by hand

const FONT = {
  A: ".###. #...# #...# ##### #...# #...# #...#",
  B: "####. #...# #...# ####. #...# #...# ####.",
  C: ".###. #...# #.... #.... #.... #...# .###.",
  D: "####. #...# #...# #...# #...# #...# ####.",
  E: "##### #.... #.... ####. #.... #.... #####",
  F: "##### #.... #.... ####. #.... #.... #....",
  G: ".###. #...# #.... #.### #...# #...# .###.",
  H: "#...# #...# #...# ##### #...# #...# #...#",
  I: "### .#. .#. .#. .#. .#. ###",
  J: "..### ...#. ...#. ...#. ...#. #..#. .##..",
  K: "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
  L: "#.... #.... #.... #.... #.... #.... #####",
  M: "#...# ##.## #.#.# #.#.# #...# #...# #...#",
  N: "#...# ##..# ##..# #.#.# #..## #..## #...#",
  O: ".###. #...# #...# #...# #...# #...# .###.",
  P: "####. #...# #...# ####. #.... #.... #....",
  Q: ".###. #...# #...# #...# #.#.# #..#. .##.#",
  R: "####. #...# #...# ####. #.#.. #..#. #...#",
  S: ".#### #.... #.... .###. ....# ....# ####.",
  T: "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
  U: "#...# #...# #...# #...# #...# #...# .###.",
  V: "#...# #...# #...# #...# #...# .#.#. ..#..",
  W: "#...# #...# #...# #.#.# #.#.# ##.## #...#",
  X: "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
  Y: "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
  Z: "##### ....# ...#. ..#.. .#... #.... #####",
  0: ".###. #...# #..## #.#.# ##..# #...# .###.",
  1: ".#. ##. .#. .#. .#. .#. ###",
  2: ".###. #...# ....# ...#. ..#.. .#... #####",
  3: ".###. #...# ....# ..##. ....# #...# .###.",
  4: "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
  5: "##### #.... ####. ....# ....# #...# .###.",
  6: ".###. #.... #.... ####. #...# #...# .###.",
  7: "##### ....# ...#. ..#.. ..#.. ..#.. ..#..",
  8: ".###. #...# #...# .###. #...# #...# .###.",
  9: ".###. #...# #...# .#### ....# ....# .###.",
  "@": ".###. #...# #.### #.#.# #.### #.... .###.",
  "+": "..... ..#.. ..#.. ##### ..#.. ..#.. .....",
  "-": "..... ..... ..... ##### ..... ..... .....",
  " ": "... ... ... ... ... ... ...",
};

// 12x12 icons, drawn at double size. Letters map to colours in ICON_COLORS.
const ICON_COLORS = { w: WHITE, b: BLUE, a: AMBER, g: GREEN, s: SKIN, n: BROWN };
const ICONS = {
  hive: [
    ".....aa.....",
    "...aaaaaa...",
    ".aaaa..aaaa.",
    ".aa......aa.",
    ".aa..ww..aa.",
    ".aa.wwww.aa.",
    ".aa.wwww.aa.",
    ".aa..ww..aa.",
    ".aa......aa.",
    ".aaaa..aaaa.",
    "...aaaaaa...",
    ".....aa.....",
  ],
  face: [
    ".nnnnnnnnnn.",
    ".nnnnnnnnnn.",
    ".nnnnnnnnnn.",
    ".nnssssssnn.",
    ".nssssssssn.",
    ".ssssssssss.",
    ".swbssssbws.",
    ".ssssnnssss.",
    ".ssnssssnss.",
    ".ssnnnnnnss.",
    ".ssnnnnnnss.",
    "............",
  ],
  cup: [
    "..aaaaaaaa..",
    "aaaaaaaaaaaa",
    "a.aawaaaaa.a",
    "a.aawaaaaa.a",
    "aaaawaaaaaaa",
    "..aaaaaaaa..",
    "...aaaaaa...",
    "....aaaa....",
    ".....aa.....",
    ".....aa.....",
    "...aaaaaa...",
    "..aaaaaaaa..",
  ],
};

// ---------------------------------------------------------------- bitmaps: arrays of rows of colour|null

function textBitmap(text) {
  const rows = Array.from({ length: 7 }, () => []);
  [...text].forEach((ch, i) => {
    const glyph = FONT[ch];
    if (!glyph) throw new Error(`No glyph for "${ch}" in "${text}"`);
    glyph.split(" ").forEach((r, y) => {
      if (i) rows[y].push(null);
      rows[y].push(...[...r].map((c) => (c === "#" ? 1 : null)));
    });
  });
  return rows;
}

/**
 * EPX/Scale2x and Scale3x: enlarge pixel art and round the stair-steps on diagonals.
 * Square corners stay square, otherwise a D turns into an O.
 */
function enlarge(bmp, n) {
  if (n === 1) return bmp;
  if (n === 4) return enlarge(enlarge(bmp, 2), 2);
  const at = (x, y) => (bmp[y] && bmp[y][x]) || null;
  const out = Array.from({ length: bmp.length * n }, () => []);
  bmp.forEach((row, y) =>
    row.forEach((_, x) => {
      const [A, B, C, D, E, F, G, H, I] = [-1, 0, 1].flatMap((j) => [-1, 0, 1].map((i) => at(x + i, y + j)));
      const square = E && ((B && D) || (B && F) || (H && D) || (H && F));
      const edge = B !== H && D !== F && !square;
      const px =
        n === 2
          ? [
              [edge && D === B ? D : E, edge && B === F ? F : E],
              [edge && D === H ? D : E, edge && H === F ? F : E],
            ]
          : [
              [
                edge && D === B ? D : E,
                edge && ((D === B && E !== C) || (B === F && E !== A)) ? B : E,
                edge && B === F ? F : E,
              ],
              [
                edge && ((D === B && E !== G) || (D === H && E !== A)) ? D : E,
                E,
                edge && ((B === F && E !== I) || (H === F && E !== C)) ? F : E,
              ],
              [
                edge && D === H ? D : E,
                edge && ((D === H && E !== I) || (H === F && E !== G)) ? H : E,
                edge && H === F ? F : E,
              ],
            ];
      px.forEach((r, j) => r.forEach((v, i) => (out[y * n + j][x * n + i] = v)));
    })
  );
  return out;
}

/** Lit LEDs as horizontal runs. A dashed, round-capped stroke turns each run into dots. */
function draw(bmp, x0, y0, color) {
  const paths = {};
  bmp.forEach((row, y) => {
    for (let x = 0; x < row.length; x++) {
      if (!row[x]) continue;
      const c = color || row[x];
      let end = x;
      while (end + 1 < row.length && row[end + 1] === row[x]) end++;
      (paths[c] ||= []).push(`M${x0 + x} ${y0 + y}h${end - x}.01`);
      x = end;
    }
  });
  return Object.entries(paths)
    .map(([c, d]) => `<path stroke="${c}" d="${d.join("")}"/>`)
    .join("");
}

function text(str, { y, size = 1, color = WHITE, x = null }) {
  const bmp = enlarge(textBitmap(str), size);
  const w = bmp[0].length;
  const left = x === null ? Math.round((COLS - w) / 2) : x;
  if (left < 2 || left + w > COLS - 2) throw new Error(`"${str}" is ${w} LEDs wide and does not fit`);
  return draw(bmp, left, y, color);
}

/** A 24x24 football: white disc, dark centre pentagon, seams, and five panels cut by the edge. */
function football() {
  const c = 11.5;
  const spokes = [0, 1, 2, 3, 4].map((i) => ((i * 72 - 90) * Math.PI) / 180);
  return Array.from({ length: 24 }, (_, y) =>
    Array.from({ length: 24 }, (_, x) => {
      const [dx, dy] = [x - c, y - c];
      const r = Math.hypot(dx, dy);
      if (r > 11.9) return null;
      // Inside a regular pentagon when every edge normal (opposite a corner) is within reach.
      if (spokes.every((a) => -(dx * Math.cos(a) + dy * Math.sin(a)) < 3.4)) return null;
      const dark = spokes.some((a) => {
        const along = dx * Math.cos(a) + dy * Math.sin(a);
        const across = Math.abs(dy * Math.cos(a) - dx * Math.sin(a));
        return along > 0 && (across < 0.5 || (along > 8.6 && across < 1.2 + (along - 8.6) * 1.3));
      });
      return dark && r < 11 ? null : WHITE;
    })
  );
}

function icon(name, x, y, size = 2) {
  if (name === "ball") return draw(football(), x, y);
  const bmp = ICONS[name].map((r) => [...r].map((c) => ICON_COLORS[c] || null));
  return draw(enlarge(bmp, size), x, y);
}

// ---------------------------------------------------------------- animation

const css = [];
let uid = 0;

/** frames: [seconds, css, timing to next frame]. Holds the first and last value to 0s and LOOP. */
function animate(inner, frames) {
  const f = [...frames];
  if (f[0][0] > 0) f.unshift([0, f[0][1], "step-end"]);
  if (f[f.length - 1][0] < LOOP) f.push([LOOP, f[f.length - 1][1]]);
  const id = `a${uid++}`;
  const body = f
    .map(([t, props, ease = "step-end"]) => `${+((t / LOOP) * 100).toFixed(3)}%{${props};animation-timing-function:${ease}}`)
    .join("");
  css.push(`@keyframes ${id}{${body}}.${id}{animation:${id} ${LOOP}s infinite}`);
  return `<g class="${id}">${inner}</g>`;
}

const at = (x, y, on = 1) => `transform:translate(${x}px,${y}px);opacity:${on}`;
const ROLL = 0.4;
const rollSteps = "steps(25,end)";
const slideSteps = "steps(40,end)";

/** Show between two times, with no movement. */
const flash = (inner, from, to) => animate(inner, [[0, "opacity:0"], [from, "opacity:1"], [to, "opacity:0"]]);

/** Roll up from below, hold, roll out of the top: how a scoreboard changes page. */
function roll(inner, tIn, tOut) {
  return animate(inner, [
    [0, at(0, ROWS)],
    [tIn, at(0, ROWS), rollSteps],
    [tIn + ROLL, at(0, 0)],
    [tOut, at(0, 0), rollSteps],
    [tOut + ROLL, at(0, -ROWS)],
  ]);
}

/** Slide in from the right, hold, slide out to the left. */
function slide(inner, tIn, tOut) {
  return animate(inner, [
    [0, at(COLS, 0)],
    [tIn, at(COLS, 0), slideSteps],
    [tIn + ROLL, at(0, 0)],
    [tOut, at(0, 0), slideSteps],
    [tOut + ROLL, at(-COLS, 0)],
  ]);
}

// ---------------------------------------------------------------- scenes

const T = { roles: 2.4, projects: 5.9, win: 9.1, closer: 14.2, name: LOOP - ROLL };

/** A small ball dribbles along the bottom of the board while the name is up. */
function dribble() {
  const ball = draw([" ### ", "#####", "#####", "#####", " ### "].map((r) => [...r].map((c) => (c === "#" ? 1 : null))), 0, 43, AMBER);
  const [from, to, hops] = [0.2, 2.3, 7];
  const step = (to - from) / hops;
  const bounce = [[0, at(0, 0)]];
  for (let i = 0; i < hops; i++) {
    bounce.push([from + i * step, at(0, 0), "steps(3,end)"], [from + (i + 0.5) * step, at(0, -3), "steps(3,end)"]);
  }
  bounce.push([to, at(0, 0)]);
  return animate(animate(ball, bounce), [
    [0, at(-8, 0)],
    [from, at(-8, 0), "steps(104,end)"],
    [to, at(COLS, 0)],
  ]);
}

function sceneName() {
  const board = text(NAME, { y: 9, size: 2 }) + text(SUBTITLE, { y: 30, color: BLUE });
  return animate(board, [
    [0, at(0, 0)],
    [T.roles, at(0, 0), rollSteps],
    [T.roles + ROLL, at(0, -ROWS)],
    [T.name, at(0, ROWS), rollSteps],
    [LOOP, at(0, 0)],
  ]);
}

/** Show only the part of a drawing inside a box, measured in LEDs. */
function crop(inner, x, y, w, h) {
  const id = `k${uid++}`;
  return `<clipPath id="${id}"><rect x="${x - 0.5}" y="${y - 0.5}" width="${w}" height="${h}"/></clipPath><g clip-path="url(#${id})">${inner}</g>`;
}

/** One role at a time in big type, with a bar per role that fills like a shot clock. */
function sceneRoles() {
  const colors = [BLUE, WHITE, AMBER];
  const start = T.roles + ROLL;
  const each = (T.projects - start) / ROLES.length;
  const [swap, travel] = [0.24, 34];
  const [barW, gap, barY] = [56, 4, 39];
  const left = Math.round((COLS - ROLES.length * barW - (ROLES.length - 1) * gap) / 2);
  const bar = (color) => draw(Array.from({ length: 3 }, () => Array(barW).fill(1)), 0, 0, color);

  const words = ROLES.map((role, i) => {
    const [from, to] = [start + i * each, start + (i + 1) * each];
    const frames = i ? [[0, at(0, travel)], [from, at(0, travel), "steps(17,end)"], [from + swap, at(0, 0)]] : [[0, at(0, 0)]];
    if (i < ROLES.length - 1) frames.push([to, at(0, 0), "steps(17,end)"], [to + swap, at(0, -travel)]);
    return animate(text(role, { y: 9, size: 3, color: colors[i % colors.length] }), frames);
  }).join("");

  const bars = ROLES.map((_, i) => {
    const x = left + i * (barW + gap);
    const fill = animate(bar(colors[i % colors.length]), [
      [0, at(-barW - 2, 0)],
      [start + i * each, at(-barW - 2, 0), `steps(${barW / 2 + 1},end)`],
      [start + (i + 1) * each, at(0, 0)],
    ]);
    return `<g transform="translate(${x} ${barY})">${bar("#1d3157")}${crop(fill, 0, 0, barW, 3)}</g>`;
  }).join("");

  return animate(crop(words, 0, 0, COLS, travel) + bars, [
    [0, at(0, ROWS)],
    [T.roles, at(0, ROWS), rollSteps],
    [start, at(0, 0)],
    [T.projects, at(0, 0), slideSteps],
    [T.projects + ROLL, at(-COLS, 0)],
  ]);
}

function sceneProjects() {
  const each = (T.win - T.projects) / PROJECTS.length;
  return PROJECTS.map(({ icon: pic, name, line }, i) => {
    const start = T.projects + i * each;
    const board =
      icon(pic, 8, 13) + text(name, { x: 40, y: 13, size: 2 }) + text(line, { x: 40, y: 31, color: BLUE });
    // Each page pushes the previous one off the board.
    return slide(board, start, i === PROJECTS.length - 1 ? T.win - ROLL : start + each);
  }).join("");
}

function sceneWin() {
  const t = T.win;
  const solid = Array.from({ length: ROWS }, () => Array(COLS).fill(1));
  const word = enlarge(textBitmap(WIN_FLASH), 4);
  const x0 = Math.round((COLS - word[0].length) / 2);
  const y0 = Math.round((ROWS - word.length) / 2);
  word.forEach((r, y) => r.forEach((v, x) => v && (solid[y0 + y][x0 + x] = null)));
  const inverted = draw(solid, 0, 0, AMBER);
  const plain = draw(word, x0, y0, AMBER);
  const page = t + 0.9;
  const each = (T.closer - page) / WINS.length;
  const pages = WINS.map(({ icon: pic, name, lines: [a, b], cup }, i) => {
    const board =
      icon(pic, 8, 13) +
      text(name, { x: 40, y: 7, size: 2 }) +
      text(a, { x: 40, y: 25, color: AMBER }) +
      text(b, { x: 40, y: 36, color: BLUE }) +
      (cup ? icon("cup", cup, 8, 1) : "");
    const start = page + i * each;
    const last = i === WINS.length - 1;
    return animate(board, [
      ...(i ? [[0, at(COLS, 0)], [start, at(COLS, 0), slideSteps], [start + ROLL, at(0, 0)]] : [[0, at(0, 0, 0)], [start, at(0, 0)]]),
      [start + each, at(0, 0), last ? rollSteps : slideSteps],
      [start + each + ROLL, last ? at(0, -ROWS) : at(-COLS, 0)],
    ]);
  });
  return (
    // Two flashes in 0.9s, under the three-per-second photosensitivity limit.
    flash(inverted, t, t + 0.3) + flash(plain, t + 0.3, t + 0.6) + flash(inverted, t + 0.6, page) +
    pages.join("")
  );
}

function sceneCloser() {
  const [a, b] = CLOSER;
  return roll(text(a, { y: 11, color: BLUE }) + text(b, { y: 23, size: 2 }), T.closer, T.name);
}

// ---------------------------------------------------------------- output

function build() {
  const scenes = sceneName() + dribble() + sceneRoles() + sceneProjects() + sceneWin() + sceneCloser();
  const unlit = Array.from({ length: ROWS }, (_, y) => `M0 ${y}h${COLS - 1}.01`).join("");
  const w = COLS * PITCH;
  const h = ROWS * PITCH;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${ALT}">
<style>${css.join("\n")}
@media (prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}</style>
<clipPath id="c"><rect width="${w}" height="${h}" rx="18"/></clipPath>
<g clip-path="url(#c)"><rect width="${w}" height="${h}" fill="${BOARD}"/>
<g transform="translate(${PITCH / 2} ${PITCH / 2}) scale(${PITCH})" fill="none" stroke-width=".86" stroke-linecap="round" stroke-dasharray=".001 .999">
<path stroke="${UNLIT}" d="${unlit}"/>
${scenes}
</g></g>
<rect x="1" y="1" width="${w - 2}" height="${h - 2}" rx="17" fill="none" stroke="#24324f" stroke-width="2"/>
</svg>
`;
}

if (require.main === module) {
  const svg = build();
  fs.writeFileSync(OUT, svg);
  console.log(`wrote assets/header.svg (${(svg.length / 1024).toFixed(1)} KB, ${LOOP}s loop)`);
}

module.exports = { build, LOOP, ALT };
