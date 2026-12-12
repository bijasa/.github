#!/usr/bin/env python3
"""Build the animated SVGs for Bijasa's GitHub organisation profile.

Writes profile/assets/*.svg in a dark and a light version. Every asset is
self-contained: fonts are subset and embedded, so nothing loads from a third
party. Colours come only from the Bijasa logo (ink, bone, copper).

    python3 src/build.py            # uses live language totals from `gh`
    python3 src/build.py --offline  # uses the totals saved in src/languages.json

Needs fonttools + brotli for font subsetting (pip install fonttools brotli).
"""
import base64, io, json, math, random, subprocess, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUT = ROOT / "profile" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- palette
THEMES = {
    "dark": dict(
        bg="#18130e", bg2="#211a14", card="#1f1812", line="#3a3029", line2="#4b4036",
        fg="#f4f0e7", muted="#a6998a", faint="#6f6255",
        cu="#c3773e", cu2="#eba66d", cusoft="#3a2617",
    ),
    "light": dict(
        bg="#f4f0e7", bg2="#ebe3d6", card="#fbf8f2", line="#ddd2c1", line2="#c9baa5",
        fg="#18130e", muted="#4b4036", faint="#8a7b6a",
        cu="#c3773e", cu2="#94522a", cusoft="#f1dcc8",
    ),
}

# ---------------------------------------------------------------- fonts
FONT_FILES = {
    "display": ("Bricolage", "bricolage-grotesque-latin-opsz-normal.woff2"),
    "body": ("Archivo", "archivo-latin-wght-normal.woff2"),
    "hand": ("Caveat", "caveat-latin-wght-normal.woff2"),
    "mono": ("JBMono", "jetbrains-mono-latin-wght-normal.woff2"),
}
_font_cache = {}


def font_face(kind, text):
    key = (kind, text)
    if key in _font_cache:
        return _font_cache[key]
    from fontTools import subset
    family, fname = FONT_FILES[kind]
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt"]
    opts.name_IDs = []
    opts.notdef_outline = True
    font = subset.load_font(str(SRC / "fonts" / fname), opts)
    sub = subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    # Pin axes we do not animate, so each embedded font stays small.
    from fontTools.varLib import instancer
    pins = {"display": {"opsz": 48, "wght": (700, 800)}, "hand": {"wght": 500},
            "mono": {"wght": (400, 700)}, "body": {"wght": (400, 700)}}[kind]
    font = instancer.instantiateVariableFont(font, pins)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    css = (f"@font-face{{font-family:'{family}';src:url(data:font/woff2;base64,{b64}) format('woff2');"
           f"font-weight:100 900;font-display:block}}")
    _font_cache[key] = css
    return css


def used_chars(body):
    import html, re
    txt = html.unescape("".join(re.findall(r">([^<]+)<", body)))
    return "".join(sorted(set(txt) | set("0123456789 .")))


def fonts_css(body, *kinds):
    text = used_chars(body)
    return "".join(font_face(k, text) for k in kinds)


FAM = {
    "display": "'Bricolage',ui-sans-serif,system-ui,sans-serif",
    "body": "'Archivo',ui-sans-serif,system-ui,sans-serif",
    "hand": "'Caveat',cursive",
    "mono": "'JBMono',ui-monospace,SFMono-Regular,Menlo,monospace",
}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


PREVIEW_CSS = "*{animation-duration:1ms!important;animation-delay:0s!important}" if "--preview" in sys.argv else ""


def svg_doc(w, h, body, css, title, kinds=("display", "body", "mono")):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>'
        f"<style>{fonts_css(body, *kinds)}"
        f".d{{font-family:{FAM['display']}}}.b{{font-family:{FAM['body']}}}"
        f".h{{font-family:{FAM['hand']}}}.m{{font-family:{FAM['mono']}}}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        f"{css}{PREVIEW_CSS}</style>{body}</svg>"
    )


def write(name, theme, svg):
    out = Path("/private/tmp/claude-501/s/223051676455/scratchpad/preview") if PREVIEW_CSS else OUT
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"{name}-{theme}.svg"
    p.write_text(svg)
    return p


def grain(id_, opacity):
    return (f'<filter id="{id_}" x="0" y="0" width="100%" height="100%">'
            '<feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/>'
            '<feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .55 0"/>'
            f'<feComposite in2="SourceGraphic" operator="in"/></filter>'), opacity


def wrap(text, size, width, factor=0.52):
    max_chars = max(8, int(width / (size * factor)))
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > max_chars and cur:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def tspans(lines, x, lh):
    return "".join(f'<tspan x="{x}" dy="{0 if i == 0 else lh}">{esc(l)}</tspan>' for i, l in enumerate(lines))


# ---------------------------------------------------------------- logo
def wordmark(t, letters):
    """The Bijasa wordmark (pure strokes) with each stroke drawing in turn."""
    cu = t["cu"]
    sw = 'fill="none" stroke-linejoin="round" stroke-linecap="butt" stroke-miterlimit="40" pathLength="1"'
    parts = [
        ("path", f'd="M7.5 64V-14"', letters, 15),
        ("path", f'd="M7.5 -14V-26A11 14 0 0 1 29.5 -26C29.5 -12 19.5 -4 7.5 2"', cu, 13),
        ("circle", 'cx="32" cy="32" r="24.5"', letters, 15),
    ]
    g = [
        ("path", 'd="M7.5 0V64"', letters, 15),
        ("path", 'd="M29.5 0V70.5A16 16 0 0 1 13.5 86.5H9.5"', letters, 15),
        ("circle", 'cx="76" cy="32" r="24.5"', letters, 15),
        ("path", 'd="M100.5 0V64"', letters, 15),
        ("path", 'd="M149.021 12.900A14.5 12.25 0 1 0 137 32A14.5 12.25 0 1 1 124.979 51.100"', letters, 15),
        ("circle", 'cx="198" cy="32" r="24.5"', letters, 15),
        ("path", 'd="M222.5 0V64"', letters, 15),
    ]
    out, i = [], 0
    for tag, a, col, w in parts:
        out.append(f'<{tag} {a} stroke="{col}" stroke-width="{w}" {sw} class="draw" style="animation-delay:{0.15 + i * 0.16:.2f}s"/>')
        i += 1
    out.append('<g transform="translate(71 0)">')
    for tag, a, col, w in g:
        out.append(f'<{tag} {a} stroke="{col}" stroke-width="{w}" {sw} class="draw" style="animation-delay:{0.15 + i * 0.16:.2f}s"/>')
        i += 1
    out.append(f'<rect x="0" y="-24" width="37" height="15" fill="{cu}" class="dot" style="animation-delay:{0.25 + i * 0.16:.2f}s"/>')
    out.append("</g>")
    return "".join(out)


# ---------------------------------------------------------------- roots
def grow_roots(seed, origins, y0, ymax, xmin, xmax, depth_max=6):
    rnd = random.Random(seed)
    segs = []  # (d, depth, width, length)

    def branch(x, y, ang, length, width, depth):
        if depth > depth_max or y > ymax or width < 0.35:
            return
        nx = x + math.cos(ang) * length
        ny = y + math.sin(ang) * length
        ny = min(ny, ymax)
        nx = max(xmin, min(xmax, nx))
        cx = (x + nx) / 2 + rnd.uniform(-length, length) * 0.28
        cy = (y + ny) / 2 + rnd.uniform(-length, length) * 0.18
        segs.append((f"M{x:.1f} {y:.1f}Q{cx:.1f} {cy:.1f} {nx:.1f} {ny:.1f}", depth, width, length))
        kids = 2 if rnd.random() < (0.72 if depth < 3 else 0.5) else 1
        for k in range(kids):
            spread = rnd.uniform(0.25, 0.7) * (1 if k == 0 else -1)
            na = ang + spread + rnd.uniform(-0.2, 0.2)
            # roots prefer down and outward, never back up past horizontal
            na = max(0.06, min(math.pi - 0.06, na))
            branch(nx, ny, na, length * rnd.uniform(0.66, 0.86), width * 0.68, depth + 1)

    for (x, ang, length, width) in origins:
        branch(x, y0, ang, length, width, 0)
    return segs


def root_paths(segs, color, base_delay, step, cls="root"):
    out = []
    for d, depth, w, length in segs:
        op = max(0.28, 1 - depth * 0.12)
        out.append(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w:.2f}" stroke-linecap="round" '
            f'pathLength="1" class="{cls}" style="animation-delay:{base_delay + depth * step:.2f}s;opacity:{op:.2f}"/>'
        )
    return "".join(out)


DRAW_CSS = (
    ".draw{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.1s cubic-bezier(.65,0,.35,1) forwards}"
    ".root{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.4s cubic-bezier(.3,0,.2,1) forwards}"
    ".dot{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .5s cubic-bezier(.3,1.6,.5,1) forwards}"
    ".fade{opacity:0;animation:fade .9s ease forwards}"
    ".rise{opacity:0;animation:rise .9s cubic-bezier(.2,.7,.2,1) forwards}"
    "@keyframes draw{to{stroke-dashoffset:0}}"
    "@keyframes pop{from{opacity:0;transform:scale(.2)}to{opacity:1;transform:scale(1)}}"
    "@keyframes fade{to{opacity:1}}"
    "@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
)


# ---------------------------------------------------------------- hero
def hero(theme):
    t = THEMES[theme]
    W, H, G = 1200, 560, 262  # G = ground line
    s = 1.42
    tx, ty = 600 - 150.5 * s, G - 64 * s
    origins = [
        (tx + 7.5 * s, math.pi / 2 + 0.05, 62, 4.2),  # tap root under the b
        (tx + 10 * s, math.pi / 2 + 0.75, 70, 3.2),
        (tx + 10 * s, math.pi / 2 - 0.9, 70, 3.2),
        (tx + 107.5 * s, math.pi / 2 + 0.2, 58, 3.0),  # under the j
        (tx + 147 * s, math.pi / 2 - 0.35, 56, 3.0),
        (tx + 208 * s, math.pi / 2 + 0.45, 60, 3.0),
        (tx + 293.5 * s, math.pi / 2 - 0.1, 62, 3.6),  # under the last a
        (tx + 293.5 * s, math.pi / 2 - 0.85, 72, 3.0),
    ]
    segs = grow_roots(7, origins, G + 4, 520, 30, 1170, depth_max=7)
    roots = root_paths(segs, t["cu"], 1.3, 0.32)

    # nutrient pulses travelling up a few long chains
    pulses = []
    rnd = random.Random(3)
    deep = [sg for sg in segs if sg[1] >= 3]
    for i, sg in enumerate(rnd.sample(deep, min(9, len(deep)))):
        dur = rnd.uniform(2.6, 4.2)
        pulses.append(
            f'<circle r="2.6" fill="{t["cu2"]}" opacity="0"><animateMotion dur="{dur:.1f}s" begin="{4 + i * 0.7:.1f}s" '
            f'repeatCount="indefinite" keyPoints="1;0" keyTimes="0;1" calcMode="linear" path="{sg[0]}"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" dur="{dur:.1f}s" begin="{4 + i * 0.7:.1f}s" repeatCount="indefinite"/></circle>'
        )

    # soil specks
    specks = "".join(
        f'<circle cx="{rnd.uniform(20, 1180):.0f}" cy="{rnd.uniform(G + 14, 545):.0f}" r="{rnd.uniform(.6, 1.6):.1f}" fill="{t["faint"]}" opacity="{rnd.uniform(.2, .55):.2f}"/>'
        for _ in range(140)
    )
    gfilter, gop = grain("g", 1)
    halo = f'paint-order="stroke" stroke="{t["bg"]}" stroke-width="10" stroke-linejoin="round"'
    body = f"""
<defs>{gfilter}
<linearGradient id="soil" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['bg2']}"/><stop offset="1" stop-color="{t['bg']}"/></linearGradient>
<linearGradient id="gl" x1="0" x2="1"><stop offset="0" stop-color="{t['line2']}" stop-opacity="0"/><stop offset=".15" stop-color="{t['line2']}"/><stop offset=".85" stop-color="{t['line2']}"/><stop offset="1" stop-color="{t['line2']}" stop-opacity="0"/></linearGradient>
<radialGradient id="glow" cx=".5" cy="0" r=".6"><stop offset="0" stop-color="{t['cu']}" stop-opacity=".16"/><stop offset="1" stop-color="{t['cu']}" stop-opacity="0"/></radialGradient>
<clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="{t['bg']}"/>
<rect y="{G}" width="{W}" height="{H - G}" fill="url(#soil)"/>
<ellipse cx="600" cy="{G}" rx="560" ry="260" fill="url(#glow)" class="fade" style="animation-delay:1.2s"/>
<g class="fade" style="animation-delay:1s">{specks}</g>
<rect width="{W}" height="{H}" filter="url(#g)" opacity=".18"/>
<text x="48" y="58" class="m fade" font-size="15" fill="{t['muted']}" letter-spacing=".5">github.com/<tspan fill="{t['fg']}">bijasa</tspan></text>
<text x="1152" y="58" text-anchor="end" class="m fade" font-size="15" fill="{t['muted']}" letter-spacing=".5">Pune · Maharashtra · India</text>
<g transform="translate({tx:.1f} {ty:.1f}) scale({s})">{wordmark(t, t['fg'])}</g>
<line x1="0" y1="{G}" x2="{W}" y2="{G}" stroke="url(#gl)" stroke-width="1.4" class="draw" pathLength="1" style="animation-delay:.9s"/>
{roots}
{''.join(pulses)}
<text x="56" y="{G + 64}" class="d rise" font-size="46" font-weight="800" fill="{t['fg']}" letter-spacing="-1.2" {halo} style="animation-delay:2.6s">Deep roots.</text>
<text x="1144" y="{G + 64}" text-anchor="end" class="d rise" font-size="46" font-weight="800" fill="{t['cu']}" letter-spacing="-1.2" {halo} style="animation-delay:3.1s">Long reach.</text>
<text x="58" y="{G + 98}" class="b rise" font-size="18" fill="{t['muted']}" {halo} style="animation-delay:3.4s">Custom software, built from the roots up.</text>
<text x="1142" y="{G + 98}" text-anchor="end" class="b rise" font-size="18" fill="{t['muted']}" {halo} style="animation-delay:3.6s">Web · desktop · mobile · cloud · data &amp; AI</text>
<g class="fade" style="animation-delay:3.9s">
<text x="{tx - 36:.0f}" y="{ty - 14:.0f}" text-anchor="end" class="h" font-size="27" fill="{t['cu']}" transform="rotate(-4 {tx - 36:.0f} {ty - 14:.0f})">from bija, the seed</text>
<path d="M{tx - 30:.0f} {ty - 8:.0f} q 22 6 34 30" fill="none" stroke="{t['cu']}" stroke-width="1.6" stroke-linecap="round"/>
<path d="M{tx + 0:.0f} {ty + 14:.0f} l 4 9 l 5 -8" fill="none" stroke="{t['cu']}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
</g>
<text x="600" y="{H - 26}" text-anchor="middle" class="m fade" font-size="13" fill="{t['faint']}" letter-spacing="3" style="animation-delay:4.4s">MOST OF WHAT MAKES SOFTWARE GOOD IS THE PART NOBODY SEES</text>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="21.5" fill="none" stroke="{t['line']}"/>
"""
    return svg_doc(W, H, body, DRAW_CSS, "Bijasa. Deep roots. Long reach. Custom software, built from the roots up.",
                   ("display", "body", "mono", "hand"))


# ---------------------------------------------------------------- section header
def section(theme, key, num, branch, title, sub):
    t = THEMES[theme]
    W, H = 1200, 150
    body = f"""
<defs><linearGradient id="l" x1="0" x2="1"><stop offset="0" stop-color="{t['cu']}"/><stop offset="1" stop-color="{t['cu']}" stop-opacity="0"/></linearGradient></defs>
<circle cx="14" cy="34" r="7" fill="none" stroke="{t['cu']}" stroke-width="2.4" class="dot"/>
<circle cx="14" cy="34" r="12" fill="none" stroke="{t['cu']}" stroke-width="1" opacity=".0"><animate attributeName="r" values="7;18" dur="2.4s" repeatCount="indefinite"/><animate attributeName="opacity" values=".7;0" dur="2.4s" repeatCount="indefinite"/></circle>
<path d="M30 34H1200" stroke="url(#l)" stroke-width="1.6" pathLength="1" class="draw" style="animation-delay:.1s"/>
<circle r="3" fill="{t['cu2']}"><animateMotion dur="5s" repeatCount="indefinite" path="M30 34H900"/><animate attributeName="opacity" values="0;1;1;0" dur="5s" repeatCount="indefinite"/></circle>
<text x="40" y="24" class="m rise" font-size="14" fill="{t['muted']}" letter-spacing=".6" style="animation-delay:.2s"><tspan fill="{t['cu']}">{num}</tspan>  main · {esc(branch)}</text>
<text x="0" y="98" class="d rise" font-size="40" font-weight="800" fill="{t['fg']}" letter-spacing="-1" style="animation-delay:.35s">{esc(title)}</text>
<text x="2" y="132" class="b rise" font-size="19" fill="{t['muted']}" style="animation-delay:.5s">{esc(sub)}</text>
"""
    return svg_doc(W, H, body, DRAW_CSS, f"{title}. {sub}")


# ---------------------------------------------------------------- beliefs
BELIEFS = [
    ("deep_roots", "understand_the_work", "Understand the work before the code",
     "We start with the people who will use the software and how their work really runs. The gap between the document and reality is where projects go wrong."),
    ("deep_roots", "decide_hard_things_early", "Decide the hard things early",
     "Data model, permissions, integrations, failure cases. Invisible on a screen, most expensive to change later, so we settle them first."),
    ("deep_roots", "show_working_software", "Show working software, not slides",
     "Real screens on real data within the first weeks, and every few weeks after. Feedback arrives while it is still cheap to act on."),
    ("long_reach", "proven_tools", "Proven tools, new ones when they earn it",
     "Boring technology where reliability matters. AI where it measurably helps, with a person in the loop wherever a wrong answer costs something."),
    ("long_reach", "others_can_run_it", "Build it so others can run it",
     "Readable code, written decisions and a handover your team can run with. You should never need us just to understand what you have."),
    ("long_reach", "stay_after_launch", "Stay for what comes after launch",
     "Launch is the first day people depend on the software. We watch how it is used, fix what gets in the way and help it grow."),
]


def beliefs(theme):
    t = THEMES[theme]
    W, H = 1200, 770
    cw, ch, gap = 362, 340, 18
    out = []
    # trunk line connecting the two rows
    out.append(f'<path d="M20 30V{H - 30}" stroke="{t["line2"]}" stroke-width="1.4" stroke-dasharray="1" stroke-dashoffset="1" pathLength="1" class="draw"/>')
    labels = [("deep roots", "understanding, before anything shows above ground", 30),
              ("long reach", "what lets software last, change and grow", 390)]
    for name, sub, y in labels:
        out.append(f'<circle cx="20" cy="{y + 12}" r="6" fill="{t["cu"]}" class="dot"/>')
        out.append(f'<text x="40" y="{y + 19}" class="m fade" font-size="16" fill="{t["cu"]}" letter-spacing="1.5">{name.upper()}</text>')
        out.append(f'<text x="{40 + len(name) * 11.2 + 18:.0f}" y="{y + 19}" class="b fade" font-size="16" fill="{t["muted"]}">{esc(sub)}</text>')
    for i, (grp, key, title, text) in enumerate(BELIEFS):
        row, col = divmod(i, 3)
        x = 40 + col * (cw + gap) - (0 if col == 0 else 0)
        x = 44 + col * (cw + gap)
        y = 62 + row * 360
        delay = 0.4 + i * 0.22
        tl = wrap(title, 25, cw - 52, 0.53)
        bl = wrap(text, 16.5, cw - 52, 0.5)
        ty = y + 100
        by = ty + len(tl) * 30 + 16
        out.append(f'<g class="rise" style="animation-delay:{delay:.2f}s">')
        out.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch - 20}" rx="16" fill="{t["card"]}" stroke="{t["line"]}"/>')
        out.append(f'<path d="M{x + 16} {y}H{x + cw - 16}" stroke="{t["cu"]}" stroke-width="3" stroke-linecap="round" pathLength="1" class="draw" style="animation-delay:{delay + .4:.2f}s"/>')
        out.append(f'<text x="{x + 26}" y="{y + 44}" class="m" font-size="13.5" fill="{t["faint"]}">{grp}.<tspan fill="{t["muted"]}">{key}</tspan></text>')
        out.append(f'<text x="{x + cw - 22}" y="{y + ch - 40}" text-anchor="end" class="d" font-size="64" font-weight="800" fill="none" stroke="{t["cu"]}" stroke-width="1" opacity=".35">0{i + 1}</text>')
        out.append(f'<text x="{x + 26}" y="{ty}" class="d" font-size="25" font-weight="700" fill="{t["fg"]}" letter-spacing="-.4">{tspans(tl, x + 26, 30)}</text>')
        out.append(f'<text x="{x + 26}" y="{by}" class="b" font-size="16.5" fill="{t["muted"]}">{tspans(bl, x + 26, 24)}</text>')
        out.append("</g>")
    return svg_doc(W, H, "".join(out), DRAW_CSS, "Six beliefs: " + "; ".join(b[2] for b in BELIEFS))


# ---------------------------------------------------------------- service cards
def card_shell(t, W, H, kicker, title, text, link, glyph, delay=0):
    bl = wrap(text, 17, W - 64, 0.5)
    tl = wrap(title, 28, W - 64, 0.55)
    ty = 232
    return f"""
<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="20"/></clipPath>
<linearGradient id="sh" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['cu']}" stop-opacity=".10"/><stop offset=".5" stop-color="{t['cu']}" stop-opacity="0"/></linearGradient></defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="{t['card']}"/>
<rect width="{W}" height="{H}" fill="url(#sh)"/>
<rect width="{W}" height="196" fill="{t['bg2']}" opacity=".55"/>
<g class="fade">{glyph}</g>
<line x1="0" y1="196" x2="{W}" y2="196" stroke="{t['line']}"/>
<text x="32" y="{ty}" class="m rise" font-size="13" fill="{t['cu']}" letter-spacing="1.6" style="animation-delay:{delay + .2:.2f}s">{esc(kicker.upper())}</text>
<text x="32" y="{ty + 38}" class="d rise" font-size="28" font-weight="800" fill="{t['fg']}" letter-spacing="-.6" style="animation-delay:{delay + .3:.2f}s">{tspans(tl, 32, 32)}</text>
<text x="32" y="{ty + 38 + len(tl) * 32 + 2}" class="b rise" font-size="17" fill="{t['muted']}" style="animation-delay:{delay + .45:.2f}s">{tspans(bl, 32, 25)}</text>
<text x="32" y="{H - 30}" class="m rise" font-size="14" fill="{t['fg']}" style="animation-delay:{delay + .6:.2f}s">{esc(link)} <tspan fill="{t['cu']}">→</tspan></text>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="19.5" fill="none" stroke="{t['line']}"/>
"""


def glyph_web(t, W):
    cx = W / 2
    x0 = cx - 150
    blocks = []
    for i, (bx, by, bw, bh) in enumerate([(16, 42, 120, 12), (16, 64, 196, 8), (16, 80, 170, 8), (16, 104, 90, 26), (116, 104, 90, 26), (216, 42, 52, 88)]):
        blocks.append(f'<rect x="{x0 + bx}" y="{30 + by}" width="{bw}" height="{bh}" rx="3" fill="{t["cu"] if i in (0, 5) else t["line2"]}" opacity="{.9 if i in (0,5) else .7}">'
                      f'<animate attributeName="opacity" values=".25;{.95 if i in (0,5) else .7};{.95 if i in (0,5) else .7};.25" keyTimes="0;.2;.85;1" dur="4.5s" begin="{i * .18:.2f}s" repeatCount="indefinite"/></rect>')
    phone = cx + 92
    return f"""
<rect x="{x0}" y="30" width="284" height="140" rx="10" fill="{t['card']}" stroke="{t['line2']}"/>
<path d="M{x0} 52H{x0 + 284}" stroke="{t['line2']}"/>
<circle cx="{x0 + 14}" cy="41" r="3.5" fill="{t['cu']}"/><circle cx="{x0 + 26}" cy="41" r="3.5" fill="{t['line2']}"/><circle cx="{x0 + 38}" cy="41" r="3.5" fill="{t['line2']}"/>
<rect x="{x0 + 56}" y="36" width="140" height="10" rx="5" fill="{t['bg2']}" stroke="{t['line']}"/>
{''.join(blocks)}
<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -5;0 0" dur="5s" repeatCount="indefinite"/>
<rect x="{phone}" y="62" width="72" height="124" rx="12" fill="{t['card']}" stroke="{t['fg']}" stroke-width="2"/>
<rect x="{phone + 26}" y="68" width="20" height="4" rx="2" fill="{t['line2']}"/>
<rect x="{phone + 9}" y="82" width="54" height="30" rx="5" fill="{t['cu']}" opacity=".85"/>
<rect x="{phone + 9}" y="120" width="40" height="6" rx="3" fill="{t['line2']}"/>
<rect x="{phone + 9}" y="132" width="54" height="6" rx="3" fill="{t['line2']}"/>
<rect x="{phone + 9}" y="156" width="54" height="16" rx="8" fill="{t['fg']}"/>
</g>"""


def glyph_cloud(t, W):
    stages = ["commit", "build", "test", "deploy"]
    gapx = (W - 120) / 3
    nodes, ys = [], 100
    path = f"M60 {ys}H{W - 60}"
    for i, s in enumerate(stages):
        x = 60 + i * gapx
        nodes.append(f'<circle cx="{x:.0f}" cy="{ys}" r="22" fill="{t["card"]}" stroke="{t["line2"]}" stroke-width="2"/>')
        nodes.append(f'<circle cx="{x:.0f}" cy="{ys}" r="22" fill="none" stroke="{t["cu"]}" stroke-width="2.5" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1" transform="rotate(-90 {x:.0f} {ys})">'
                     f'<animate attributeName="stroke-dashoffset" values="1;1;0;0;1" keyTimes="0;{.05 + i * .2:.2f};{.2 + i * .2:.2f};.95;1" dur="5s" repeatCount="indefinite"/></circle>')
        nodes.append(f'<path d="M{x - 8:.0f} {ys}l6 6l11-12" fill="none" stroke="{t["cu"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" opacity="0">'
                     f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{.19 + i * .2:.2f};{.22 + i * .2:.2f};.95;1" dur="5s" repeatCount="indefinite"/></path>')
        nodes.append(f'<text x="{x:.0f}" y="{ys + 50}" text-anchor="middle" class="m" font-size="13" fill="{t["muted"]}">{s}</text>')
    cloud = f'<path d="M{W/2 - 46:.0f} 52a20 20 0 0 1 8-38a26 26 0 0 1 48-6a20 20 0 0 1 30 22a16 16 0 0 1-6 22z" fill="none" stroke="{t["line2"]}" stroke-width="2" transform="translate(0 -6)"/>'
    return f"""
<path d="{path}" stroke="{t['line2']}" stroke-width="2" stroke-dasharray="4 6"><animate attributeName="stroke-dashoffset" values="20;0" dur="1s" repeatCount="indefinite"/></path>
{''.join(nodes)}
<circle r="5" fill="{t['cu2']}"><animateMotion dur="5s" repeatCount="indefinite" path="{path}" keyPoints="0;0;1;1" keyTimes="0;.05;.8;1"/></circle>"""


def glyph_data(t, W):
    rnd = random.Random(11)
    cx = W / 2
    pts = []
    for i in range(26):
        x = rnd.uniform(cx - 170, cx - 40)
        y = rnd.uniform(40, 170)
        tx = cx + 40 + (i % 6) * 22
        ty = 160 - [30, 52, 44, 80, 70, 110][i % 6] + (i // 6) * 4
        pts.append(f'<circle r="3.2" fill="{t["cu"] if i % 4 == 0 else t["muted"]}" cx="{x:.0f}" cy="{y:.0f}">'
                   f'<animate attributeName="cx" values="{x:.0f};{x:.0f};{tx:.0f};{tx:.0f};{x:.0f}" keyTimes="0;.15;.5;.85;1" dur="6s" begin="{i * .03:.2f}s" repeatCount="indefinite" calcMode="spline" keySplines=".5 0 .2 1;.5 0 .2 1;.5 0 .2 1;.5 0 .2 1"/>'
                   f'<animate attributeName="cy" values="{y:.0f};{y:.0f};{ty:.0f};{ty:.0f};{y:.0f}" keyTimes="0;.15;.5;.85;1" dur="6s" begin="{i * .03:.2f}s" repeatCount="indefinite" calcMode="spline" keySplines=".5 0 .2 1;.5 0 .2 1;.5 0 .2 1;.5 0 .2 1"/></circle>')
    bars = "".join(f'<rect x="{cx + 33 + i * 22:.0f}" y="{160 - h}" width="14" height="{h}" rx="2" fill="{t["cusoft"]}" stroke="{t["line2"]}"/>' for i, h in enumerate([30, 52, 44, 80, 70, 110]))
    trend = f'M{cx + 40:.0f} 125 L{cx + 62:.0f} 105 L{cx + 84:.0f} 112 L{cx + 106:.0f} 78 L{cx + 128:.0f} 86 L{cx + 150:.0f} 46'
    return f"""
<rect x="{cx - 182:.0f}" y="30" width="154" height="150" rx="10" fill="none" stroke="{t['line']}" stroke-dasharray="3 5"/>
<text x="{cx - 105:.0f}" y="24" text-anchor="middle" class="m" font-size="11" fill="{t['faint']}">raw</text>
<text x="{cx + 95:.0f}" y="24" text-anchor="middle" class="m" font-size="11" fill="{t['faint']}">trusted</text>
<line x1="{cx + 26:.0f}" y1="162" x2="{cx + 170:.0f}" y2="162" stroke="{t['line2']}" stroke-width="1.5"/>
{bars}
<path d="{trend}" fill="none" stroke="{t['cu']}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"><animate attributeName="stroke-dashoffset" values="1;1;0;0;1" keyTimes="0;.45;.6;.9;1" dur="6s" repeatCount="indefinite"/></path>
{''.join(pts)}"""


SERVICES = [
    ("web", "Web, desktop & mobile", "Apps people rely on",
     "Products, portals and internal tools in any browser, on the desktop or on a phone. Fast as they grow.",
     "bijasa.com/services", glyph_web),
    ("cloud", "Cloud & DevOps", "Platforms that stay up",
     "Infrastructure as code, pipelines that ship safely, monitoring that wakes the right person.",
     "bijasa.com/services", glyph_cloud),
    ("data", "Data engineering & AI", "Data you can trust",
     "Pipelines that clean and trace data, and AI where it measurably helps, with a person in the loop.",
     "bijasa.com/services", glyph_data),
]


def service_card(theme, key):
    t = THEMES[theme]
    W, H = 380, 470
    _, kicker, title, text, link, gl = next(s for s in SERVICES if s[0] == key)
    return svg_doc(W, H, card_shell(t, W, H, kicker, title, text, link, gl(t, W)), DRAW_CSS, f"{kicker}: {title}. {text}")


# ---------------------------------------------------------------- product cards
def glyph_bijadex(t, W):
    cx = W / 2
    bars, x = [], cx - 150
    rnd = random.Random(5)
    while x < cx - 10:
        w = rnd.choice([2, 2, 3, 4, 6])
        bars.append(f'<rect x="{x:.0f}" y="54" width="{w}" height="96" fill="{t["fg"]}"/>')
        x += w + rnd.choice([2, 3, 4])
    lines = []
    items = [("Basmati rice 1.25 kg", "142.50"), ("Milk 1 L x 2", "128.00"), ("Atta 5 kg", "265.00"), ("GST incl.", "")]
    for i, (a, b) in enumerate(items):
        y = 78 + i * 20
        lines.append(f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{.12 + i * .14:.2f};{.16 + i * .14:.2f};.92;1" dur="6s" repeatCount="indefinite"/>'
                     f'<text x="{cx + 24:.0f}" y="{y}" class="m" font-size="11.5" fill="{t["muted"]}">{a}</text>'
                     f'<text x="{cx + 188:.0f}" y="{y}" text-anchor="end" class="m" font-size="11.5" fill="{t["fg"]}">{b}</text></g>')
    return f"""
<rect x="{cx - 166:.0f}" y="40" width="172" height="124" rx="8" fill="{t['card']}" stroke="{t['line2']}"/>
{''.join(bars)}
<rect x="{cx - 160:.0f}" y="52" width="160" height="3" fill="{t['cu']}" opacity=".9"><animate attributeName="y" values="52;148;52" dur="2.4s" repeatCount="indefinite" calcMode="spline" keyTimes="0;.5;1" keySplines=".45 0 .55 1;.45 0 .55 1"/></rect>
<text x="{cx - 80:.0f}" y="158" text-anchor="middle" class="m" font-size="10" fill="{t['faint']}">8 901234 567890</text>
<path d="M{cx + 12:.0f} 34h184v138l-10 -6-10 6-10 -6-10 6-10 -6-10 6-10 -6-10 6-10 -6-10 6-10 -6-10 6-10 -6-10 6-10 -6-10 6-10 -6-10 6-14 -6z" fill="{t['card']}" stroke="{t['line2']}"/>
<text x="{cx + 24:.0f}" y="56" class="m" font-size="12" font-weight="700" fill="{t['fg']}">COUNTER 1 · BILL</text>
{''.join(lines)}
<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;.7;.74;.92;1" dur="6s" repeatCount="indefinite"/>
<line x1="{cx + 24:.0f}" y1="150" x2="{cx + 188:.0f}" y2="150" stroke="{t['line2']}" stroke-dasharray="3 3"/>
<text x="{cx + 24:.0f}" y="166" class="m" font-size="12.5" font-weight="700" fill="{t['fg']}">TOTAL</text>
<text x="{cx + 188:.0f}" y="166" text-anchor="end" class="m" font-size="12.5" font-weight="700" fill="{t['cu']}">535.50</text></g>"""


def glyph_gearshift(t, W):
    cx = W / 2
    states = [("Inspect", t["line2"]), ("Parts", t["muted"]), ("Service", t["cu"]), ("Ready", t["fg"])]
    out = []
    for i in range(4):
        x = cx - 196 + i * 100
        out.append(f'<rect x="{x:.0f}" y="40" width="88" height="128" rx="10" fill="{t["card"]}" stroke="{t["line2"]}"/>')
        out.append(f'<text x="{x + 10:.0f}" y="60" class="m" font-size="11" fill="{t["faint"]}">BAY {i + 1}</text>')
        # little car
        out.append(f'<g transform="translate({x + 14:.0f} 82)"><path d="M0 26h60v-10l-10-4-8-10h-26l-10 10-6 2z" fill="none" stroke="{t["fg"]}" stroke-width="2" stroke-linejoin="round"/>'
                   f'<circle cx="14" cy="27" r="6" fill="{t["card"]}" stroke="{t["fg"]}" stroke-width="2"/><circle cx="46" cy="27" r="6" fill="{t["card"]}" stroke="{t["fg"]}" stroke-width="2"/></g>')
        # status pill cycling through states, offset per bay
        vals = ";".join(states[(i + k) % 4][1] for k in range(4)) + ";" + states[i % 4][1]
        out.append(f'<rect x="{x + 10:.0f}" y="134" width="68" height="20" rx="10" fill="{states[i % 4][1]}"><animate attributeName="fill" values="{vals}" dur="8s" repeatCount="indefinite" calcMode="discrete"/></rect>')
        for k in range(4):
            st = states[(i + k) % 4][0]
            kt = ";".join("1" if j == k else "0" for j in range(4)) + ";" + ("1" if k == 0 else "0")
            out.append(f'<text x="{x + 44:.0f}" y="148" text-anchor="middle" class="m" font-size="10.5" font-weight="700" fill="{t["bg"]}" opacity="{1 if k == 0 else 0}">{st}'
                       f'<animate attributeName="opacity" values="{kt}" dur="8s" repeatCount="indefinite" calcMode="discrete"/></text>')
    out.append(f'<text x="{cx - 196:.0f}" y="28" class="m" font-size="11" fill="{t["cu"]}" letter-spacing="1">● LIVE FLOOR</text>')
    return "".join(out)


def glyph_invoice(t, W):
    cx = W / 2
    x = cx - 92
    rows = "".join(
        f'<g><rect x="{x + 18}" y="{86 + i * 16}" width="{[96, 120, 80][i]}" height="6" rx="3" fill="{t["line2"]}"/><rect x="{x + 146}" y="{86 + i * 16}" width="34" height="6" rx="3" fill="{t["line2"]}"/>'
        f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{.1 + i * .1:.2f};{.16 + i * .1:.2f};.9;1" dur="6s" repeatCount="indefinite"/></g>'
        for i in range(3))
    return f"""
<rect x="{x + 16}" y="36" width="184" height="140" rx="6" fill="{t['bg2']}" stroke="{t['line']}" transform="rotate(4 {cx} 110)"/>
<rect x="{x}" y="30" width="200" height="148" rx="6" fill="{t['card']}" stroke="{t['line2']}"/>
<text x="{x + 18}" y="56" class="d" font-size="15" font-weight="800" fill="{t['fg']}">INVOICE</text>
<text x="{x + 182}" y="56" text-anchor="end" class="m" font-size="10.5" fill="{t['faint']}">INV-0042</text>
<rect x="{x + 18}" y="66" width="60" height="5" rx="2.5" fill="{t['cu']}"/>
{rows}
<line x1="{x + 18}" y1="140" x2="{x + 182}" y2="140" stroke="{t['line2']}"/>
<text x="{x + 18}" y="160" class="m" font-size="11" fill="{t['muted']}">Total</text>
<rect x="{x + 130}" y="152" width="50" height="9" rx="3" fill="{t['fg']}"><animate attributeName="width" values="0;0;50;50;0" keyTimes="0;.4;.5;.9;1" dur="6s" repeatCount="indefinite"/></rect>
<g transform="translate({x + 210} 78)"><g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;.55;.6;.9;1" dur="6s" repeatCount="indefinite"/>
<animateTransform attributeName="transform" type="scale" values="1.6;1.6;1;1;1" keyTimes="0;.55;.62;.9;1" dur="6s" repeatCount="indefinite"/>
<rect x="-6" y="-16" width="92" height="40" rx="6" fill="none" stroke="{t['cu']}" stroke-width="2.5" transform="rotate(-8)"/>
<text x="40" y="10" text-anchor="middle" class="m" font-size="14" font-weight="800" fill="{t['cu']}" transform="rotate(-8)">PDF ✓</text></g></g>
<text x="{x + 300}" y="150" text-anchor="middle" class="m" font-size="10.5" fill="{t['faint']}">no signup</text>
<text x="{x + 300}" y="166" text-anchor="middle" class="m" font-size="10.5" fill="{t['faint']}">stays in browser</text>"""


def glyph_typing(t, W):
    cx = W / 2
    word = "deep roots"
    n = len(word)
    dur = 6
    letters = []
    for i, ch in enumerate(word):
        k0 = .08 + i * .055
        letters.append(f'<tspan opacity="0">{esc(ch)}<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{k0:.3f};{k0 + .001:.3f};.9;1" dur="{dur}s" repeatCount="indefinite"/></tspan>')
    cw = 13.2
    caret_vals = ";".join(f"{cx - 66 + i * cw:.1f}" for i in range(n + 1))
    keys_rows = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
    keys = []
    for r, row in enumerate(keys_rows):
        for c, ch in enumerate(row):
            kx = cx - 150 + r * 12 + c * 30
            ky = 98 + r * 28
            hit = [i for i, w in enumerate(word) if w == ch]
            anim = ""
            if hit:
                kts, vals = ["0"], [t["card"]]
                for i in hit:
                    k0 = .08 + i * .055
                    kts += [f"{k0 - .002:.3f}", f"{k0:.3f}", f"{k0 + .04:.3f}"]
                    vals += [t["card"], t["cu"], t["card"]]
                kts.append("1"); vals.append(t["card"])
                anim = f'<animate attributeName="fill" values="{";".join(vals)}" keyTimes="{";".join(kts)}" dur="{dur}s" repeatCount="indefinite"/>'
            keys.append(f'<rect x="{kx:.0f}" y="{ky}" width="25" height="23" rx="5" fill="{t["card"]}" stroke="{t["line2"]}">{anim}</rect>'
                        f'<text x="{kx + 12.5:.0f}" y="{ky + 16}" text-anchor="middle" class="m" font-size="11" fill="{t["muted"]}">{ch}</text>')
    space_anim = f'<animate attributeName="fill" values="{t["card"]};{t["card"]};{t["cu"]};{t["card"]};{t["card"]}" keyTimes="0;{.08 + 4 * .055 - .002:.3f};{.08 + 4 * .055:.3f};{.08 + 4 * .055 + .04:.3f};1" dur="{dur}s" repeatCount="indefinite"/>'
    return f"""
<rect x="{cx - 80:.0f}" y="30" width="160" height="40" rx="8" fill="{t['card']}" stroke="{t['line2']}"/>
<text x="{cx - 66:.0f}" y="56" class="m" font-size="22" fill="{t['fg']}" xml:space="preserve">{''.join(letters)}</text>
<rect y="38" width="2" height="24" fill="{t['cu']}" x="{cx - 66:.0f}"><animate attributeName="x" values="{caret_vals}" keyTimes="{';'.join(f'{min(1, .08 + i * .055):.3f}' if i else '0' for i in range(n + 1))}" dur="{dur}s" repeatCount="indefinite" calcMode="discrete"/><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>
<text x="{cx + 92:.0f}" y="46" class="m" font-size="10.5" fill="{t['faint']}">EN · HI · MR</text>
<text x="{cx + 92:.0f}" y="62" class="m" font-size="10.5" fill="{t['cu']}">0 mistakes</text>
{''.join(keys)}
<rect x="{cx - 90:.0f}" y="182" width="180" height="20" rx="5" fill="{t['card']}" stroke="{t['line2']}">{space_anim}</rect>"""


PRODUCTS = [
    ("bijadex", "Desktop · Windows & Mac", "Bijadex",
     "Billing and stock for retail counters. Scan-first, weighed items, GST bills, cash, UPI, card and khata, LAN counters.",
     "download for Windows / Mac", glyph_bijadex),
    ("gearshift", "Desktop · Windows", "GearShift",
     "Runs a service workshop from check-in to handover: live floor of bays, job cards, customer approvals. Works offline.",
     "demos on request", glyph_gearshift),
    ("invoicing", "Web · free", "Bijasa Invoicing",
     "Invoices, quotations, credit notes, receipts and challans. No signup, records stay in your browser, three PDF templates.",
     "invoicing.bijasa.com", glyph_invoice),
    ("typing", "Web · free", "Bijasa Typing",
     "Typing practice and mock tests for Indian government exams in English, Hindi and Marathi, with mistake-level feedback.",
     "typing.bijasa.com", glyph_typing),
]


def product_card(theme, key):
    t = THEMES[theme]
    W, H = 580, 440
    _, kicker, title, text, link, gl = next(p for p in PRODUCTS if p[0] == key)
    return svg_doc(W, H, card_shell(t, W, H, kicker, title, text, link, gl(t, W)), DRAW_CSS, f"{title}: {text}")


# ---------------------------------------------------------------- stack + languages
LANG_FALLBACK = SRC / "languages.json"


def languages(offline):
    if not offline:
        try:
            names = subprocess.check_output(["gh", "repo", "list", "bijasa", "--limit", "100", "--json", "name", "-q", ".[].name"], text=True).split()
            tot = Counter()
            for n in names:
                if n == "demo-repository":
                    continue
                tot.update(json.loads(subprocess.check_output(["gh", "api", f"repos/bijasa/{n}/languages"], text=True)))
            LANG_FALLBACK.write_text(json.dumps(dict(tot), indent=2))
        except Exception as e:  # noqa
            print("gh unavailable, using saved totals:", e)
    return Counter(json.loads(LANG_FALLBACK.read_text()))


STACK = [
    ("Languages", ["TypeScript", "Python", "SQL", "HTML & CSS"]),
    ("Interfaces", ["React", "Vite", "Tailwind CSS", "Electron", "PWA / offline"]),
    ("Back end & data", ["Node.js", "Express", "PostgreSQL", "IndexedDB · Dexie", "Docker"]),
    ("Cloud & quality", ["Cloudflare Workers · D1", "Oracle Cloud", "Playwright", "Vitest", "Lighthouse CI"]),
]


def stack(theme, offline):
    t = THEMES[theme]
    W, H = 1200, 470
    lang = languages(offline)
    total = sum(lang.values())
    top = lang.most_common(5)
    other = total - sum(v for _, v in top)
    segs = top + ([("Other", other)] if other > 0 else [])
    cols = [t["cu"], t["fg"], t["cu2"], t["muted"], t["line2"], t["faint"]]
    out = [f'<text x="0" y="22" class="m fade" font-size="14" fill="{t["muted"]}" letter-spacing="1.4">WHAT OUR CODE IS WRITTEN IN · BY BYTES ACROSS OUR REPOSITORIES</text>']
    x, bw, by = 0, W, 44
    out.append(f'<rect x="0" y="{by}" width="{W}" height="22" rx="11" fill="{t["bg2"]}"/>')
    out.append(f'<clipPath id="bar"><rect x="0" y="{by}" width="{W}" height="22" rx="11"/></clipPath><g clip-path="url(#bar)">')
    legend = []
    for i, (name, v) in enumerate(segs):
        w = bw * v / total
        out.append(f'<rect x="{x:.1f}" y="{by}" width="{max(w, 2):.1f}" height="22" fill="{cols[i]}" class="grow" style="animation-delay:{.3 + i * .15:.2f}s"/>')
        x += w
    out.append("</g>")
    lx = 0
    for i, (name, v) in enumerate(segs):
        pct = 100 * v / total
        label = f"{name} {pct:.1f}%"
        legend.append(f'<g class="fade" style="animation-delay:{.6 + i * .12:.2f}s"><circle cx="{lx + 6}" cy="{by + 50}" r="6" fill="{cols[i]}"/>'
                      f'<text x="{lx + 20}" y="{by + 55}" class="m" font-size="14.5" fill="{t["fg"]}">{esc(name)} <tspan fill="{t["muted"]}">{pct:.1f}%</tspan></text></g>')
        lx += 34 + len(label) * 9.2
    out += legend
    # stack rows
    y = 170
    for r, (group, items) in enumerate(STACK):
        out.append(f'<text x="0" y="{y + 24}" class="m fade" font-size="14" fill="{t["cu"]}" letter-spacing="1.2" style="animation-delay:{.8 + r * .15:.2f}s">{esc(group.upper())}</text>')
        cx = 240
        for j, it in enumerate(items):
            w = len(it) * 9.6 + 34
            d = .9 + r * .15 + j * .06
            out.append(f'<g class="rise" style="animation-delay:{d:.2f}s"><rect x="{cx:.0f}" y="{y}" width="{w:.0f}" height="38" rx="19" fill="{t["card"]}" stroke="{t["line2"]}"/>'
                       f'<text x="{cx + w / 2:.0f}" y="{y + 25}" text-anchor="middle" class="b" font-size="16" font-weight="600" fill="{t["fg"]}">{esc(it)}</text></g>')
            cx += w + 12
        y += 70
    css = DRAW_CSS + ".grow{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:grow 1.2s cubic-bezier(.2,.7,.2,1) forwards}@keyframes grow{to{transform:scaleX(1)}}"
    return svg_doc(W, H, "".join(out), css, "Tools Bijasa builds with, and the languages across its repositories.")


# ---------------------------------------------------------------- buttons
BUTTONS = [
    ("site", "bijasa.com", True),
    ("email", "hello@bijasa.com", False),
    ("linkedin", "LinkedIn", False),
    ("internships", "Internships", False),
]


def icon(kind, col):
    if kind == "site":
        return f'<circle cx="0" cy="0" r="8" fill="none" stroke="{col}" stroke-width="1.8"/><ellipse cx="0" cy="0" rx="3.6" ry="8" fill="none" stroke="{col}" stroke-width="1.5"/><path d="M-8 0H8" stroke="{col}" stroke-width="1.5"/>'
    if kind == "email":
        return f'<rect x="-9" y="-6.5" width="18" height="13" rx="2" fill="none" stroke="{col}" stroke-width="1.8"/><path d="M-8.5 -5.5L0 1L8.5 -5.5" fill="none" stroke="{col}" stroke-width="1.8" stroke-linejoin="round"/>'
    if kind == "linkedin":
        return f'<rect x="-8.5" y="-8.5" width="17" height="17" rx="3" fill="none" stroke="{col}" stroke-width="1.8"/><path d="M-4.5 -1V4.5M-4.5 -4.2V-4M-0.5 4.5V-1M-0.5 1.4C-0.5 -1.6 4.6 -2.2 4.6 1.2V4.5" fill="none" stroke="{col}" stroke-width="1.8" stroke-linecap="round"/>'
    return f'<path d="M0 8V-2M0 -2C0 -6 -4 -8 -8 -8C-8 -4 -5 -2 0 -2ZM0 1C0 -3 4 -6 8 -6C8 -2 5 1 0 1Z" fill="none" stroke="{col}" stroke-width="1.7" stroke-linejoin="round"/>'


def button(theme, key):
    t = THEMES[theme]
    _, label, primary = next(b for b in BUTTONS if b[0] == key)
    W = int(len(label) * 10.2 + 78)
    H = 52
    fill = t["cu"] if primary else t["card"]
    fg = "#18130e" if primary else t["fg"]
    stroke = t["cu"] if primary else t["line2"]
    shine = ""
    if primary:
        shine = (f'<clipPath id="bc"><rect width="{W}" height="{H}" rx="26"/></clipPath>'
                 f'<g clip-path="url(#bc)"><rect x="-80" y="0" width="50" height="{H}" fill="#fff" opacity=".25" transform="skewX(-20)">'
                 f'<animate attributeName="x" values="-80;-80;{W + 40}" keyTimes="0;.7;1" dur="4s" repeatCount="indefinite"/></rect></g>')
    body = (f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="25" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>{shine}'
            f'<g transform="translate(30 26)">{icon(key, fg)}</g>'
            f'<text x="52" y="32" class="b" font-size="17" font-weight="700" fill="{fg}">{esc(label)}</text>')
    return svg_doc(W, H, body, "", label, ("body",))


# ---------------------------------------------------------------- footer
def footer(theme):
    t = THEMES[theme]
    W, H = 1200, 300
    G = 70
    origins = [(600, math.pi / 2, 46, 3.4), (600, math.pi / 2 + 1.0, 60, 2.6), (600, math.pi / 2 - 1.0, 60, 2.6),
               (600, math.pi / 2 + 1.35, 90, 2.0), (600, math.pi / 2 - 1.35, 90, 2.0)]
    segs = grow_roots(21, origins, G, 250, 40, 1160, depth_max=6)
    roots = root_paths(segs, t["cu"], .4, .28)
    halo = f'paint-order="stroke" stroke="{t["bg"]}" stroke-width="12" stroke-linejoin="round"'
    body = f"""
<defs><linearGradient id="gl" x1="0" x2="1"><stop offset="0" stop-color="{t['line2']}" stop-opacity="0"/><stop offset=".2" stop-color="{t['line2']}"/><stop offset=".8" stop-color="{t['line2']}"/><stop offset="1" stop-color="{t['line2']}" stop-opacity="0"/></linearGradient>
<clipPath id="c"><rect width="{W}" height="{H}" rx="22"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{t['bg']}"/>
<line x1="0" y1="{G}" x2="{W}" y2="{G}" stroke="url(#gl)" stroke-width="1.4"/>
<g transform="translate(600 {G})"><path d="M0 0C-2 -14 -10 -22 -22 -26C-20 -14 -12 -6 0 0ZM0 0C2 -18 12 -30 26 -32C24 -18 14 -6 0 0Z" fill="{t['cu']}" class="dot" style="animation-delay:2.2s"/><path d="M0 0V-14" stroke="{t['cu']}" stroke-width="2.4" class="draw" pathLength="1" style="animation-delay:2s"/></g>
{roots}
<text x="600" y="190" text-anchor="middle" class="d rise" font-size="44" font-weight="800" fill="{t['fg']}" letter-spacing="-1.2" {halo} style="animation-delay:2.4s">Deep roots. <tspan fill="{t['cu']}">Long reach.</tspan></text>
<text x="600" y="228" text-anchor="middle" class="b rise" font-size="18" fill="{t['muted']}" {halo} style="animation-delay:2.7s">Tell us what you want to change. One conversation first, working software soon after.</text>
<text x="600" y="270" text-anchor="middle" class="m rise" font-size="13" fill="{t['faint']}" letter-spacing="2" {halo} style="animation-delay:3s">PUNE · MAHARASHTRA · INDIA · © 2026 BIJASA</text>
</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="21.5" fill="none" stroke="{t['line']}"/>"""
    return svg_doc(W, H, body, DRAW_CSS, "Deep roots. Long reach. Tell us what you want to change.")


# ---------------------------------------------------------------- main
SECTIONS = [
    ("philosophy", "01", "philosophy", "Six beliefs, every project", "Most of what makes software good is the part nobody sees."),
    ("services", "02", "build", "What we build", "Any kind of custom software, built to the same standard."),
    ("process", "03", "how-we-work", "How we work", "Understand, shape, build, grow. Scope and cost agreed before work starts."),
    ("products", "04", "products", "Our own products", "Where we test our rules on ourselves: software we build and still run."),
    ("stack", "05", "stack", "What we build with", "Boring technology where reliability matters. New tools when they earn it."),
    ("contact", "06", "contact", "Start a conversation", "Pune-based, working with clients remotely and in person."),
]


def main():
    offline = "--offline" in sys.argv
    n = 0
    for theme in THEMES:
        write("hero", theme, hero(theme)); n += 1
        for key, num, br, title, sub in SECTIONS:
            write(f"section-{key}", theme, section(theme, key, num, br, title, sub)); n += 1
        write("beliefs", theme, beliefs(theme)); n += 1
        for s in SERVICES:
            write(f"service-{s[0]}", theme, service_card(theme, s[0])); n += 1
        for p in PRODUCTS:
            write(f"product-{p[0]}", theme, product_card(theme, p[0])); n += 1
        write("stack", theme, stack(theme, offline)); n += 1
        for b in BUTTONS:
            write(f"btn-{b[0]}", theme, button(theme, b[0])); n += 1
        write("footer", theme, footer(theme)); n += 1
    total = sum(p.stat().st_size for p in OUT.glob("*.svg"))
    print(f"wrote {n} SVGs, {total / 1024:.0f} KiB in {OUT}")


if __name__ == "__main__":
    main()
