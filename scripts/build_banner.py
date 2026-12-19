#!/usr/bin/env python3
"""Generate the animated profile banners.

assets/banner.svg is the looping intro: name, interests, projects, then CE at York.
assets/picks-banner.svg sits under it and shows the live picks record,
the head-to-head with the model, and the featured match.

Both are animated SVGs with no JavaScript, so they play inside a GitHub
README image. Motion is CSS keyframes. Blur uses SMIL because Safari does
not animate CSS blur on SVG. Fonts and screenshots are inlined, since an
SVG loaded as an image cannot fetch other files.

    python3 scripts/build_banner.py
"""

import argparse
import base64
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"
SHOTS = Path(__file__).resolve().parent / "assets" / "projects"
CREST = Path(__file__).resolve().parent / "assets" / "chelsea.png"

# Chelsea FC blue, with white type so the card stays readable.
BG = "#034694"
INK = "#ffffff"
MUTED = "#d5e4f6"
LINE = "#7eadd4"
CARD_LINE = "#d5e4f6"

W = 1280
LOOP = 13.0

EXPO_OUT = "cubic-bezier(.16,1,.3,1)"
EASE_IN = "cubic-bezier(.6,0,.9,.4)"
LINEAR = "linear"
STEP = "step-end"
SPLINES = {EXPO_OUT: ".16 1 .3 1", EASE_IN: ".6 0 .9 .4", LINEAR: "0 0 1 1"}

PROJECTS = [
    ("elenchus", "elenchus.jpg"),
    ("humancraft", "humancraft.jpg"),
    ("hivelane", "hivelane.jpg"),
]
CARD_W, CARD_H, CARD_GAP = 340, 188, 28

class Banner:
    def __init__(self, loop):
        self.loop = loop
        self.css = []
        self.filters = []
        self.n = 0

    def uid(self, prefix):
        self.n += 1
        return f"{prefix}{self.n}"

    def pct(self, t):
        return f"{t / self.loop * 100:.3f}%"

    def pad(self, frames):
        if frames[0][0] > 0:
            frames = [(0, frames[0][1], STEP)] + frames
        if frames[-1][0] < self.loop:
            frames = frames + [(self.loop, frames[-1][1], LINEAR)]
        return frames

    def anim(self, frames, extra="", once=False):
        name = self.uid("a")
        body = "".join(
            f"{self.pct(t)}{{{props};animation-timing-function:{ease}}}"
            for t, props, ease in self.pad(frames)
        )
        repeat = "1 forwards" if once else "infinite"
        self.css.append(f"@keyframes {name}{{{body}}}")
        self.css.append(f".{name}{{animation:{name} {self.loop}s {repeat};{extra}}}")
        return name

    def blur(self, frames, once=False):
        fid = self.uid("f")
        frames = self.pad(frames)
        values = ";".join(f"{v:g}" for _, v, _ in frames)
        times = ";".join(f"{t / self.loop:.4f}" for t, _, _ in frames)
        splines = ";".join(SPLINES.get(e, SPLINES[LINEAR]) for _, _, e in frames[:-1])
        repeat = "1" if once else "indefinite"
        fill = ' fill="freeze"' if once else ""
        self.filters.append(
            f'<filter id="{fid}" x="-20%" y="-60%" width="140%" height="220%">'
            f'<feGaussianBlur stdDeviation="{frames[0][1]:g}">'
            f'<animate attributeName="stdDeviation" dur="{self.loop}s" repeatCount="{repeat}"{fill} '
            f'values="{values}" keyTimes="{times}" calcMode="spline" keySplines="{splines}"/>'
            f"</feGaussianBlur></filter>"
        )
        toggle = [
            (t, f"filter:url(#{fid})" if v != frames[i + 1][1] else "filter:none", STEP)
            for i, (t, v, _) in enumerate(frames[:-1])
        ]
        return self.anim(toggle, once=once)

    def origin(self, y, cx=W / 2):
        return f"transform-box:view-box;transform-origin:{cx}px {y}px"

    def rise(self, inner, t_in, t_out, y, rise=16, amount=12, settle=0.45, exit=0.28, hold=False):
        """Fade a group up into focus, hold, then fade it away.

        hold=True leaves the group visible through the end of the loop, so an
        explanation card stays readable instead of blinking out.
        """
        sharp = 0.01
        motion = [
            (t_in, f"transform:translate(0px,{rise}px) scale(1.02);opacity:0", EXPO_OUT),
            (t_in + settle, "transform:translate(0px,0px) scale(1);opacity:1", LINEAR),
        ]
        blur_frames = [
            (t_in, amount, EXPO_OUT),
            (t_in + settle, sharp, LINEAR),
        ]
        if hold:
            motion.append((self.loop, "transform:translate(0px,0px) scale(1);opacity:1", LINEAR))
            blur_frames.append((self.loop, sharp, LINEAR))
        else:
            motion.extend(
                [
                    (t_out - exit, "transform:translate(0px,0px) scale(1);opacity:1", EASE_IN),
                    (t_out, f"transform:translate(0px,{-rise * 0.6}px) scale(0.99);opacity:0", STEP),
                ]
            )
            blur_frames.extend(
                [
                    (t_out - exit, sharp, EASE_IN),
                    (t_out, amount, STEP),
                ]
            )
        cls = self.anim(motion, self.origin(y), once=hold)
        fcls = self.blur(blur_frames, once=hold)
        return f'<g class="{fcls}"><g class="{cls}">{inner}</g></g>'


def font_face(family, file, weight=400, style="normal"):
    data = base64.b64encode((FONTS / file).read_bytes()).decode()
    return (
        f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:{style};"
        f"src:url(data:font/woff2;base64,{data}) format('woff2')}}"
    )


def fonts_css():
    return "\n".join(
        [
            font_face("IS", "instrument-serif-regular.woff2"),
            font_face("IS", "instrument-serif-italic.woff2", style="italic"),
            font_face("IM", "inter-500.woff2", 500),
            ".serif{font-family:'IS',Georgia,serif;font-weight:400}",
            ".sans{font-family:'IM',-apple-system,'Helvetica Neue',sans-serif;font-weight:500}",
        ]
    )


def glow(banner, height):
    specs = [
        (420, (80, 20), [(0, 0), (90, 30), (20, 70)], 10),
        (380, (1200, height - 10), [(0, 0), (-110, -30), (-20, -70)], 10),
    ]
    bits = []
    for r, (x, y), path, period in specs:
        n = len(path)
        frames = "".join(
            f"{i / n * 100:.2f}%{{transform:translate({dx}px,{dy}px)}}" for i, (dx, dy) in enumerate(path)
        )
        frames += f"100%{{transform:translate({path[0][0]}px,{path[0][1]}px)}}"
        name = banner.uid("g")
        banner.css.append(f"@keyframes {name}{{{frames}}}")
        banner.css.append(f".{name}{{animation:{name} {period}s ease-in-out infinite}}")
        bits.append(f'<circle class="{name}" cx="{x}" cy="{y}" r="{r}" fill="url(#glow)"/>')
    return "\n".join(bits)


def svg_doc(banner, height, label, body):
    style = "\n".join(
        [
            fonts_css(),
            *banner.css,
            "@media (prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}",
        ]
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="{label}">
<style>
{style}
</style>
<defs>
  <radialGradient id="glow"><stop offset="0" stop-color="#8eb6e4" stop-opacity=".38"/><stop offset=".55" stop-color="#8eb6e4" stop-opacity=".12"/><stop offset="1" stop-color="#8eb6e4" stop-opacity="0"/></radialGradient>
  <clipPath id="frame"><rect width="{W}" height="{height}" rx="24"/></clipPath>
  {"".join(banner.filters)}
</defs>
<g clip-path="url(#frame)">
  <rect width="{W}" height="{height}" fill="{BG}"/>
{body}
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{height - 1}" rx="23.5" fill="none" stroke="{LINE}"/>
</svg>
"""


def _norm(v):
    length = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    return (v[0] / length, v[1] / length, v[2] / length)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _ball_panels():
    """Pentagons and hexagons of a truncated icosahedron, on the unit sphere."""
    phi = (1 + math.sqrt(5)) / 2
    raw = []
    for i in (-1, 1):
        for j in (-1, 1):
            raw.extend(((0, i, j * phi), (i, j * phi, 0), (j * phi, 0, i)))
    verts = []
    for v in (_norm(p) for p in raw):
        if not any(_dot(v, u) > 0.999 for u in verts):
            verts.append(v)

    edge = min(math.dist(a, b) for i, a in enumerate(verts) for b in verts[i + 1 :])
    adj = {i: [] for i in range(len(verts))}
    edges = []
    for i, a in enumerate(verts):
        for j in range(i + 1, len(verts)):
            if abs(math.dist(a, verts[j]) - edge) < 1e-6:
                edges.append((i, j))
                adj[i].append(j)
                adj[j].append(i)

    faces = []
    for i in range(len(verts)):
        for j in adj[i]:
            if j <= i:
                continue
            for k in adj[i]:
                if k > j and k in adj[j]:
                    faces.append((i, j, k))

    # Cut each edge at one third, which turns vertices into pentagons and faces into hexagons.
    pts = {}
    for i, j in edges:
        pts[(i, j)] = _norm(_add(_mul(verts[i], 2), verts[j]))
        pts[(j, i)] = _norm(_add(verts[i], _mul(verts[j], 2)))

    pentagons = []
    for i, nbrs in adj.items():
        normal = verts[i]
        ref = (1, 0, 0) if abs(normal[0]) < 0.9 else (0, 1, 0)
        t1 = _norm(_cross(normal, ref))
        t2 = _cross(normal, t1)
        ordered = sorted(
            nbrs,
            key=lambda j: math.atan2(_dot(_sub(verts[j], normal), t2), _dot(_sub(verts[j], normal), t1)),
        )
        pentagons.append([pts[(i, j)] for j in ordered])

    hexagons = []
    for a, b, c in faces:
        normal = _cross(_sub(verts[b], verts[a]), _sub(verts[c], verts[a]))
        centroid = _norm(_add(_add(verts[a], verts[b]), verts[c]))
        if _dot(normal, centroid) < 0:
            b, c = c, b
        hexagons.append(
            [pts[(a, b)], pts[(b, a)], pts[(b, c)], pts[(c, b)], pts[(c, a)], pts[(a, c)]]
        )
    return pentagons, hexagons


def _rotate_to_front(p, axis):
    axis = _norm(axis)
    v = _cross(axis, (0, 0, 1))
    c = _dot(axis, (0, 0, 1))
    if c < -0.999999:
        return (-p[0], -p[1], -p[2])
    s = math.sqrt(_dot(v, v))
    if s < 1e-8:
        return p
    k = _mul(v, 1 / s)
    return _add(_add(_mul(p, c), _mul(_cross(k, p), s)), _mul(k, _dot(k, p) * (1 - c)))


def soccer_ball(cx, cy, r, uid):
    """A soccer ball drawn from the real panel layout, tilted so the seams read."""
    pentagons, hexagons = _ball_panels()
    center = (0, 0, 0)
    for p in pentagons[0]:
        center = _add(center, p)
    axis = _norm(center)
    tilt_x, tilt_y = math.radians(-16), math.radians(22)

    def orient(p):
        p = _rotate_to_front(p, axis)
        y = p[1] * math.cos(tilt_x) - p[2] * math.sin(tilt_x)
        z = p[1] * math.sin(tilt_x) + p[2] * math.cos(tilt_x)
        x = p[0] * math.cos(tilt_y) + z * math.sin(tilt_y)
        z = -p[0] * math.sin(tilt_y) + z * math.cos(tilt_y)
        return (x, y, z)

    stroke = max(1.05, r * 0.03)
    panels = []
    for faces, fill in ((hexagons, "#f4f6f8"), (pentagons, "#1c1c1e")):
        for face in faces:
            pts = [orient(p) for p in face]
            depth = sum(p[2] for p in pts) / len(pts)
            if depth < 0.08:
                continue
            poly = " ".join(f"{cx + p[0] * r:.2f},{cy - p[1] * r:.2f}" for p in pts)
            panels.append(
                (
                    depth,
                    f'<polygon points="{poly}" fill="{fill}" stroke="#1a1a1a" '
                    f'stroke-width="{stroke:.2f}" stroke-linejoin="round"/>',
                )
            )
    panels.sort(key=lambda item: item[0])
    body = "".join(panel for _, panel in panels)
    return (
        f"<g>"
        f'<clipPath id="{uid}c"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
        f'<radialGradient id="{uid}s" cx="36%" cy="30%" r="72%">'
        f'<stop offset="0" stop-color="#ffffff" stop-opacity=".5"/>'
        f'<stop offset=".55" stop-color="#ffffff" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="#0b1c33" stop-opacity=".26"/>'
        f"</radialGradient>"
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#eef2f6"/>'
        f'<g clip-path="url(#{uid}c)">{body}'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{uid}s)"/></g>'
        f'<circle cx="{cx}" cy="{cy}" r="{r - 0.6}" fill="none" stroke="#d7e3f2" stroke-width="1.3"/>'
        f"</g>"
    )


def controller(cx, cy):
    return (
        f'<g transform="translate({cx} {cy})" fill="none" stroke="#ffffff" stroke-width="3" stroke-linejoin="round">'
        '<path d="M-46,-8 C-52,-28 -28,-34 -16,-22 H16 C28,-34 52,-28 46,-8 C52,10 40,28 28,22 L18,8 H-18 L-28,22 C-40,28 -52,10 -46,-8 Z" fill="#ffffff" fill-opacity=".12"/>'
        '<path d="M-28,-6 H-16 M-22,-12 V0" stroke-linecap="round"/>'
        '<circle cx="22" cy="-8" r="3.2" fill="#ffffff" stroke="none"/>'
        '<circle cx="32" cy="2" r="3.2" fill="#ffffff" stroke="none"/>'
        '<circle cx="12" cy="2" r="3.2" fill="#ffffff" stroke="none"/>'
        '<circle cx="22" cy="10" r="3.2" fill="#ffffff" stroke="none"/>'
        "</g>"
    )


def gear(cx, cy):
    """An eight-tooth cog. The hole is cut out so the banner glow shows through."""
    teeth, outer, root, hole = 8, 36, 27, 11
    pts = []
    for i in range(teeth):
        start = (i / teeth) * math.tau - math.pi / 2
        span = math.tau / teeth
        tooth = span * 0.38
        chamfer = span * 0.045
        tooth_a = start + (span - tooth) / 2
        tooth_b = tooth_a + tooth
        for ang, rad in (
            (start, root),
            (tooth_a - chamfer, root),
            (tooth_a + chamfer * 0.3, outer),
            (tooth_b - chamfer * 0.3, outer),
            (tooth_b + chamfer, root),
        ):
            pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    ring = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    hole_path = (
        f"M{cx - hole:.2f},{cy:.2f} "
        f"a{hole},{hole} 0 1,0 {hole * 2},0 "
        f"a{hole},{hole} 0 1,0 {-hole * 2},0"
    )
    return (
        f'<path fill-rule="evenodd" fill="#ffffff" fill-opacity=".16" stroke="#ffffff" '
        f'stroke-width="2.8" stroke-linejoin="round" d="M{ring} Z {hole_path}"/>'
    )


def scene_intro(banner):
    name = (
        f'<text class="serif" x="{W / 2}" y="158" font-size="78" letter-spacing="-1.2" '
        f'text-anchor="middle" fill="{INK}">Adrian Shahnazari Darcheh</text>'
    )
    # Name is the loop point, already sharp at 0s. Welcome arrives just under it.
    name_cls = banner.anim(
        [
            (0, "transform:translate(0px,0px);opacity:1", STEP),
            (1.85, "transform:translate(0px,0px);opacity:1", EASE_IN),
            (2.15, "transform:translate(0px,-10px);opacity:0", STEP),
            (11.15, "transform:translate(0px,14px);opacity:0", EXPO_OUT),
            (11.65, "transform:translate(0px,0px);opacity:1", LINEAR),
        ],
        banner.origin(140),
    )
    name_blur = banner.blur(
        [
            (0, 0.01, STEP),
            (1.85, 0.01, EASE_IN),
            (2.15, 12, STEP),
            (11.15, 12, EXPO_OUT),
            (11.65, 0.01, LINEAR),
        ]
    )
    welcome = (
        f'<text class="sans" x="{W / 2}" y="214" font-size="26" letter-spacing="-.3" '
        f'text-anchor="middle" fill="{MUTED}">welcome to my github</text>'
    )
    # Welcome arrives under the name, leaves with it, and returns before the loop.
    welcome_cls = banner.anim(
        [
            (0, "opacity:1", STEP),
            (1.85, "opacity:1", EASE_IN),
            (2.1, "opacity:0", STEP),
            (11.7, "opacity:0", EXPO_OUT),
            (12.15, "opacity:1", LINEAR),
        ]
    )
    return (
        f'<g class="{name_blur}"><g class="{name_cls}">{name}</g></g>'
        f'<g class="{welcome_cls}">{welcome}</g>'
    )


def scene_interests(banner):
    crest = base64.b64encode(CREST.read_bytes()).decode()
    groups = []

    soccer = (
        f'<image href="data:image/png;base64,{crest}" x="156" y="82" width="84" height="84"/>'
        + soccer_ball(298, 124, 42, banner.uid("ball"))
        + f'<text class="sans" x="248" y="214" font-size="24" text-anchor="middle" fill="{INK}">soccer</text>'
    )
    games = (
        controller(640, 122)
        + f'<text class="sans" x="640" y="214" font-size="24" text-anchor="middle" fill="{INK}">videogames</text>'
    )
    engineering = (
        gear(1000, 122)
        + f'<text class="sans" x="1000" y="214" font-size="24" text-anchor="middle" fill="{INK}">engineering</text>'
    )
    for i, (art, x) in enumerate(((soccer, 248), (games, 640), (engineering, 1000))):
        groups.append(banner.rise(art, 2.3 + i * 0.12, 5.15, y=140, rise=16, amount=10))
    kicker = (
        f'<text class="sans" x="{W / 2}" y="48" font-size="18" letter-spacing="1.4" '
        f'text-anchor="middle" fill="{MUTED}">interests</text>'
    )
    return banner.rise(kicker, 2.25, 5.1, y=42, rise=8, amount=6) + "".join(groups)


def scene_projects(banner):
    left = (W - (3 * CARD_W + 2 * CARD_GAP)) / 2
    top = 36
    cards = []
    for i, (name, shot) in enumerate(PROJECTS):
        x = left + i * (CARD_W + CARD_GAP)
        cid = banner.uid("c")
        data = base64.b64encode((SHOTS / shot).read_bytes()).decode()
        card = (
            f'<clipPath id="{cid}"><rect x="{x}" y="{top}" width="{CARD_W}" height="{CARD_H}" rx="16"/></clipPath>'
            f'<image href="data:image/jpeg;base64,{data}" x="{x}" y="{top}" width="{CARD_W}" height="{CARD_H}" '
            f'preserveAspectRatio="xMidYMin slice" clip-path="url(#{cid})"/>'
            f'<rect x="{x + 0.5}" y="{top + 0.5}" width="{CARD_W - 1}" height="{CARD_H - 1}" rx="15.5" '
            f'fill="none" stroke="{CARD_LINE}" stroke-opacity=".7"/>'
            f'<text class="serif" x="{x + CARD_W / 2}" y="{top + CARD_H + 42}" font-size="32" '
            f'text-anchor="middle" fill="{INK}">{name}</text>'
        )
        t_in = 5.35 + i * 0.1
        cards.append(banner.rise(card, t_in, 8.25 + i * 0.04, y=top + CARD_H / 2, rise=18, amount=10))
    return "".join(cards)


def scene_status(banner):
    line1 = (
        f'<text class="serif" x="{W / 2}" y="142" font-size="64" letter-spacing="-1" '
        f'text-anchor="middle" fill="{INK}">CE at York</text>'
    )
    line2 = (
        f'<text class="sans" x="{W / 2}" y="196" font-size="28" letter-spacing="-.3" '
        f'text-anchor="middle" fill="{MUTED}">looking for 2027 internships</text>'
    )
    return banner.rise(line1, 8.45, 11.05, y=128, rise=14, amount=12) + banner.rise(
        line2, 8.65, 11.1, y=186, rise=12, amount=8
    )


def build_main():
    banner = Banner(LOOP)
    height = 300
    body = "\n".join(
        [
            glow(banner, height),
            scene_intro(banner),
            scene_interests(banner),
            scene_projects(banner),
            scene_status(banner),
        ]
    )
    label = (
        "Adrian Shahnazari Darcheh. Welcome to my GitHub. "
        "Interests: soccer, videogames, engineering. "
        "Projects: elenchus, humancraft, hivelane. CE at York, looking for 2027 internships."
    )
    out = ROOT / "assets" / "banner.svg"
    out.write_text(svg_doc(banner, height, label, body))
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size / 1024:.1f} KB)")


def picks_stats():
    raw = subprocess.check_output(
        ["node", str(ROOT / "scripts" / "picks_summary.js")],
        cwd=ROOT,
        stderr=subprocess.DEVNULL,
    )
    return json.loads(raw)


def xml(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def featured_match(featured):
    """One centered line: the match, with the picked side in white and nothing under it."""
    if not featured:
        return "", ""
    pick = featured["pick"]
    middle = featured["score"] if featured["kind"] == "latest" and featured["score"] else "vs"
    if pick == "Draw":
        middle = f"Draw  {middle}" if featured["kind"] == "latest" and featured["score"] else "Draw"
    left = featured["a"]
    right = featured["b"]
    plain = f"{left}   {middle}   {right}"
    size = 40 if len(plain) <= 34 else 32 if len(plain) <= 46 else 26

    def fill(name):
        if pick == "Draw":
            return INK
        return INK if name == pick else MUTED

    svg = (
        f'<text class="serif" x="{W / 2}" y="132" font-size="{size}" text-anchor="middle">'
        f'<tspan fill="{fill(left)}">{xml(left)}</tspan>'
        f'<tspan fill="{MUTED}">   {xml(middle)}   </tspan>'
        f'<tspan fill="{fill(right)}">{xml(right)}</tspan>'
        f"</text>"
    )
    return svg, plain


def build_picks():
    stats = picks_stats()
    banner = Banner(8.0)
    height = 300
    record = f"{stats['correct']}/{stats['total']}" if stats["total"] else "—"
    record_sub = f"{stats['pct']}% correct" if stats["total"] else "no results yet"
    if stats["both"]:
        mine = f"{stats['mine']}/{stats['both']}"
        theirs = f"{stats['theirs']}/{stats['both']}"
        mine_sub = f"{stats['minePct']}% of shared games"
        theirs_sub = f"{stats['theirsPct']}% of shared games"
    else:
        mine = theirs = "—"
        mine_sub = theirs_sub = "no shared games yet"
    match_svg, match_plain = featured_match(stats.get("featured"))

    title = f'<text class="serif" x="64" y="68" font-size="44" letter-spacing="-1" fill="{INK}">picks</text>'
    columns = (
        ("record", record, record_sub, 213),
        ("me", mine, mine_sub, 640),
        ("model", theirs, theirs_sub, 1067),
    )
    bits = []
    for label, value, sub, x in columns:
        bits.append(
            f'<text class="sans" x="{x}" y="196" font-size="15" letter-spacing="1.3" '
            f'text-anchor="middle" fill="{MUTED}">{xml(label)}</text>'
            f'<text class="serif" x="{x}" y="246" font-size="46" text-anchor="middle" fill="{INK}">{xml(value)}</text>'
            f'<text class="sans" x="{x}" y="274" font-size="16" text-anchor="middle" fill="{MUTED}">{xml(sub)}</text>'
        )
    rules = (
        f'<line x1="426" y1="184" x2="426" y2="278" stroke="{LINE}" stroke-opacity=".45"/>'
        f'<line x1="854" y1="184" x2="854" y2="278" stroke="{LINE}" stroke-opacity=".45"/>'
    )
    # The match lands first. The three columns wait until that entrance has finished.
    columns_in = 1.15 if match_svg else 0.35
    parts = [
        glow(banner, height),
        banner.rise(title, 0.05, 8.0, y=56, rise=8, amount=6, hold=True),
    ]
    if match_svg:
        parts.append(banner.rise(match_svg, 0.28, 8.0, y=120, rise=12, amount=8, settle=0.5, hold=True))
    parts.append(banner.rise(rules + "".join(bits), columns_in, 8.0, y=230, rise=12, amount=8, settle=0.5, hold=True))
    body = "\n".join(parts)
    featured_bit = f" {match_plain}." if match_plain else ""
    label = f"Picks record {record}, {record_sub}. Me {mine}, model {theirs}.{featured_bit}"
    out = ROOT / "assets" / "picks-banner.svg"
    svg = svg_doc(banner, height, xml(label), body)
    out.write_text(svg)
    stamp_picks_banner(svg)
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size / 1024:.1f} KB)")


def stamp_picks_banner(svg):
    """Point the README at this exact banner, so GitHub does not keep a cached copy."""
    digest = hashlib.sha256(svg.encode()).hexdigest()[:10]
    readme = ROOT / "README.md"
    text = readme.read_text()
    updated, count = re.subn(
        r'src="\./assets/picks-banner\.svg(?:\?v=[0-9a-f]+)?"',
        f'src="./assets/picks-banner.svg?v={digest}"',
        text,
        count=1,
    )
    if count != 1:
        raise SystemExit("README.md is missing the picks banner image")
    if updated != text:
        readme.write_text(updated)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--picks-only", action="store_true")
    args = parser.parse_args()
    if not args.picks_only:
        build_main()
    build_picks()
