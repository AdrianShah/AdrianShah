#!/usr/bin/env python3
"""Generate the animated profile banners.

assets/banner.svg is the looping intro: name, interests, projects, then CE at York.
assets/picks-banner.svg sits under it and shows the live picks record.

Both are animated SVGs with no JavaScript, so they play inside a GitHub
README image. Motion is CSS keyframes. Blur uses SMIL because Safari does
not animate CSS blur on SVG. Fonts and screenshots are inlined, since an
SVG loaded as an image cannot fetch other files.

    python3 scripts/build_banner.py
"""

import argparse
import base64
import json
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

PICK_STEPS = [
    ("01", "pick", "made on my phone"),
    ("02", "lock", "at kickoff"),
    ("03", "score", "on this page"),
]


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


def soccer_ball(cx, cy, r=34):
    """A simple ball: white disc, dark pentagon, and seams."""
    return (
        f'<g transform="translate({cx} {cy})">'
        f'<circle r="{r}" fill="#f7f7f4" stroke="#d5e4f6" stroke-width="1.5"/>'
        f'<polygon points="0,-13 12,-4 8,11 -8,11 -12,-4" fill="#1d1d1f"/>'
        f'<path d="M0,-13 L0,-{r - 2} M12,-4 L{r - 4},-16 M8,11 L18,{r - 8} M-8,11 L-18,{r - 8} M-12,-4 L-{r - 4},-16" '
        f'fill="none" stroke="#1d1d1f" stroke-width="2.2" stroke-linecap="round"/>'
        f'<path d="M-22,-8 Q0,-2 22,-8 M-16,20 Q0,14 16,20" fill="none" stroke="#1d1d1f" stroke-width="1.6"/>'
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


def git_graph(cx, cy):
    """A small commit graph: a main line, a branch, and a merge."""
    return (
        f'<g transform="translate({cx} {cy})" fill="none" stroke="#ffffff" stroke-width="3" stroke-linecap="round">'
        '<path d="M-8,-36 V36"/>'
        '<path d="M-8,-8 C18,-8 22,4 22,16"/>'
        '<path d="M22,16 C22,28 8,32 -8,32"/>'
        '<circle cx="-8" cy="-36" r="6" fill="#034694"/>'
        '<circle cx="-8" cy="-8" r="6" fill="#034694"/>'
        '<circle cx="22" cy="16" r="6" fill="#034694"/>'
        '<circle cx="-8" cy="32" r="6" fill="#ffffff"/>'
        "</g>"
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
        f'<image href="data:image/png;base64,{crest}" x="168" y="78" width="92" height="92"/>'
        + soccer_ball(292, 124, 32)
        + f'<text class="sans" x="248" y="214" font-size="24" text-anchor="middle" fill="{INK}">soccer</text>'
    )
    games = (
        controller(640, 118)
        + f'<text class="sans" x="640" y="214" font-size="24" text-anchor="middle" fill="{INK}">videogames</text>'
    )
    engineering = (
        git_graph(1000, 118)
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


def build_picks():
    stats = picks_stats()
    banner = Banner(8.0)
    height = 280
    record = f"{stats['correct']}/{stats['total']}" if stats["total"] else "no results yet"
    pct = f"{stats['pct']}%" if stats["total"] else ""
    if stats["both"]:
        versus = (
            f"me {stats['mine']}/{stats['both']} ({stats['minePct']}%)"
            f"   vs   model {stats['theirs']}/{stats['both']} ({stats['theirsPct']}%)"
        )
    else:
        versus = "me vs the model starts after the first shared result"

    title = (
        f'<text class="serif" x="72" y="78" font-size="52" letter-spacing="-1" fill="{INK}">picks</text>'
        f'<text class="sans" x="72" y="112" font-size="18" fill="{MUTED}">calls lock at kickoff</text>'
    )
    score = (
        f'<text class="serif" x="1208" y="86" font-size="56" letter-spacing="-1" text-anchor="end" fill="{INK}">{record}</text>'
        f'<text class="sans" x="1208" y="118" font-size="20" text-anchor="end" fill="{MUTED}">{pct} correct</text>'
    )
    steps = []
    left = 72
    gap = 24
    card_w = (W - left * 2 - gap * 2) / 3
    for i, (num, name, detail) in enumerate(PICK_STEPS):
        x = left + i * (card_w + gap)
        card = (
            f'<rect x="{x}" y="142" width="{card_w}" height="78" rx="16" fill="#ffffff" fill-opacity=".08" '
            f'stroke="{LINE}" stroke-opacity=".7"/>'
            f'<text class="sans" x="{x + 22}" y="174" font-size="16" fill="{MUTED}">{num}</text>'
            f'<text class="serif" x="{x + 22}" y="202" font-size="28" fill="{INK}">{name}</text>'
            f'<text class="sans" x="{x + card_w - 18}" y="200" font-size="16" text-anchor="end" fill="{MUTED}">{detail}</text>'
        )
        steps.append(banner.rise(card, 0.25 + i * 0.12, 8.0, y=180, rise=10, amount=6, settle=0.35, hold=True))
    footer = (
        f'<text class="sans" x="{W / 2}" y="252" font-size="18" text-anchor="middle" fill="{MUTED}">{versus}</text>'
    )
    body = "\n".join(
        [
            glow(banner, height),
            banner.rise(title, 0.05, 8.0, y=80, rise=8, amount=6, hold=True),
            banner.rise(score, 0.15, 8.0, y=90, rise=8, amount=6, hold=True),
            *steps,
            banner.rise(footer, 0.55, 8.0, y=244, rise=6, amount=5, hold=True),
        ]
    )
    label = (
        f"Picks record {record} {pct}. Calls are made on my phone, lock at kickoff, and are scored on this page. {versus}."
    )
    out = ROOT / "assets" / "picks-banner.svg"
    out.write_text(svg_doc(banner, height, label, body))
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--picks-only", action="store_true")
    args = parser.parse_args()
    if not args.picks_only:
        build_main()
    build_picks()
