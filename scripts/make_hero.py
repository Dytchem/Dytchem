#!/usr/bin/env python3
"""Generate the profile hero SVGs (light + dark).

Usage:
    uv run --with fonttools python3 scripts/make_hero.py

Writes assets/hero-light-v3.svg and assets/hero-dark-v3.svg.

Notes
- The 未来皆云 title is emitted as outlines taken from Noto Serif CJK SC
  SemiBold (SIL OFL 1.1), so it renders identically on every device instead
  of depending on whichever CJK serif the viewer happens to have installed.
- The terminal types itself once, then idles. Characters never move: each one
  is placed at a fixed x and only its opacity flips, so there is no sub-pixel
  drift (that is what made text look distorted when the card used to float).
- Everything stops under prefers-reduced-motion.
- Bump the -v3 suffix whenever the artwork changes: GitHub's image CDN caches
  by URL, so editing a file in place can keep serving the old picture.
"""
import html
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

TITLE = "未来皆云"
FONT_FILE = "/usr/share/fonts/opentype/noto/NotoSerifCJK-SemiBold.ttc"
FONT_FAMILY = "Noto Serif CJK SC"
TITLE_SIZE = 104
TITLE_X = 88
TITLE_BASELINE = 284
TITLE_SPACING = 8

# (text, colour key, per-character delay)
TERM_LINES = [
    ("$ ssh me@cloud", "term1", 0.050),
    ("> no local machine needed", "term2", 0.018),
    ("status: online, from anywhere", "term1", 0.018),
]
TERM_X = 24
TERM_ADV = 9.9          # fixed advance per character, independent of font metrics
TERM_Y = [70, 100, 130]
TERM_START = 0.5        # seconds before the first keystroke
TERM_PAUSE = 0.3        # pause between the command and its output


def title_paths():
    """Outline the four title glyphs so no CJK font is needed at view time."""
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.ttLib import TTCollection

    ttc = TTCollection(FONT_FILE)
    # the collection stores "Noto Serif CJK SC SemiBold", so match by prefix
    font = next(f for f in ttc.fonts if (f["name"].getDebugName(1) or "").startswith(FONT_FAMILY))
    upm = font["head"].unitsPerEm
    cmap = font.getBestCmap()
    glyphs = font.getGlyphSet()
    scale = TITLE_SIZE / upm

    parts, x = [], TITLE_X
    for ch in TITLE:
        name = cmap[ord(ch)]
        pen = SVGPathPen(glyphs)
        glyphs[name].draw(pen)
        parts.append(
            f'<path transform="translate({x:.1f},{TITLE_BASELINE}) '
            f'scale({scale:.4f},{-scale:.4f})" d="{pen.getCommands()}"/>'
        )
        x += font["hmtx"][name][0] * scale + TITLE_SPACING
    return "\n".join(parts)


def terminal(p):
    """Type-once terminal.

    Every character sits at a fixed x and only its opacity flips, and the
    cursor is a stack of rects that hand over to each other by opacity too.
    Nothing is ever translated, so no glyph can drift by a sub-pixel (that is
    what made the text look distorted back when the card used to float), and
    it renders the same in browsers that ignore transform animation inside
    images.
    """
    t = TERM_START
    chars, steps = [], [(0.0, TERM_X, TERM_Y[0] - 16)]
    for i, (text, colour, per) in enumerate(TERM_LINES):
        if i == 1:
            t += TERM_PAUSE
        for j, ch in enumerate(text):
            chars.append(
                f'<text class="ch" x="{TERM_X + j * TERM_ADV:.1f}" y="{TERM_Y[i]}" '
                f'fill="{p[colour]}" style="animation-delay:{t:.3f}s">{html.escape(ch)}</text>'
            )
            t += per
            steps.append((t, TERM_X + (j + 1) * TERM_ADV + 3.0, TERM_Y[i] - 16))

    total = t
    cursors = [
        f'<rect class="cs" x="{x:.1f}" y="{y:.1f}" width="9" height="19" fill="#7ee0a3" '
        f'style="animation-duration:{nxt - now:.3f}s;animation-delay:{now:.3f}s"/>'
        for (now, x, y), (nxt, _, _) in zip(steps, steps[1:])
    ]
    end_x, end_y = steps[-1][1], steps[-1][2]
    cursors.append(
        f'<rect class="cur" x="{end_x:.1f}" y="{end_y:.1f}" width="9" height="19" fill="#7ee0a3"/>'
    )

    css = (
        ".ch { animation: reveal .01s linear both; }\n"
        "@keyframes reveal { from { opacity: 0; } to { opacity: 1; } }\n"
        # no fill-mode on purpose: once the window is over the rect falls back to
        # its base opacity 0. Chrome was observed holding the `from` value of a
        # finished forwards-filled animation for the later cursors.
        ".cs { opacity: 0; animation: curShow .05s step-end; }\n"
        "@keyframes curShow { from { opacity: 1; } to { opacity: 0; } }\n"
        f".cur {{ animation: reveal .01s linear both {total:.2f}s, "
        f"blink 1.15s step-end infinite {total + 0.3:.2f}s; }}\n"
    )
    body = (
        '<g font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="16.5">\n'
        + "\n".join(chars)
        + "\n"
        + "\n".join(cursors)
        + "\n</g>"
    )
    return css, body


CSS_HEAD = """
<style>
.drift-a { animation: driftA 13s ease-in-out infinite alternate; }
.drift-b { animation: driftB 19s ease-in-out infinite alternate; }
.drift-c { animation: driftC 9s ease-in-out infinite alternate; }
@keyframes driftA { from { transform: translateX(-16px); } to { transform: translateX(22px); } }
@keyframes driftB { from { transform: translateX(14px); } to { transform: translateX(-20px); } }
@keyframes driftC { from { transform: translateX(-8px); } to { transform: translateX(30px); } }
.tw1 { animation: tw 3.2s ease-in-out infinite alternate; }
.tw2 { animation: tw 4.6s ease-in-out infinite alternate; }
.tw3 { animation: tw 5.8s ease-in-out infinite alternate; }
@keyframes tw { from { opacity: .25; } to { opacity: 1; } }
.blink { animation: blink 1.15s step-end infinite; }
@keyframes blink { 0%,49% { opacity: 1; } 50%,100% { opacity: 0; } }
.pulse { animation: pulse 2.4s ease-in-out infinite alternate; }
@keyframes pulse { from { opacity: .45; } to { opacity: 1; } }
.spin { animation: spin 26s linear infinite; transform-box: fill-box; transform-origin: center; }
@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
text { user-select: none; }
"""

CSS_TAIL = """@media (prefers-reduced-motion: reduce) {
  * { animation: none !important; }
}
</style>
"""


def clouds(layer):
    y, fill, opacity, cls, items = layer
    return "\n".join(
        f'<g transform="translate({x},{y}) scale({s})" opacity="{opacity}">'
        f'<use href="#cloud" class="{cls}" fill="{fill}"/></g>'
        for (x, s) in items
    )


def stars():
    rnd = random.Random(7)
    parts = []
    for _ in range(46):
        x = rnd.randint(10, 1190)
        y = rnd.randint(8, 250)
        r = rnd.choice([1.1, 1.5, 2.0, 2.4])
        cls = rnd.choice(["tw1", "tw2", "tw3"])
        parts.append(f'<circle class="{cls}" cx="{x}" cy="{y}" r="{r}" fill="#dfe9f7"/>')
    return "\n".join(parts)


def birds():
    parts = []
    for (x, y, s, o) in [(250, 84, 1.0, .55), (320, 112, .7, .4), (185, 118, .6, .35)]:
        parts.append(
            f'<g transform="translate({x},{y}) scale({s})" opacity="{o}">'
            f'<path d="M0 0 Q7 -7 14 0 Q21 -7 28 0" fill="none" stroke="#33505f" '
            f'stroke-width="2.4" stroke-linecap="round"/></g>'
        )
    return "\n".join(parts)


def build(theme, p, title, term_css, term_body):
    sky = stars() if theme == "dark" else birds()
    if theme == "light":
        orb = ('<circle cx="988" cy="104" r="88" fill="url(#glow)"/>'
               '<circle cx="988" cy="104" r="42" fill="#ffb85c" opacity=".9"/>')
    else:
        orb = ('<circle cx="988" cy="104" r="96" fill="url(#glow)"/>'
               '<circle cx="988" cy="104" r="37" fill="#e9eff8"/>')

    body = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 560" width="1200" height="560" role="img">
<title>未来皆云 — The future is cloud. A physics mind, learning to build on it.</title>
<desc>Dytchem — 未来皆云 · The future is cloud. Physics by training, building above a sea of clouds.</desc>
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="{p['sky0']}"/><stop offset=".48" stop-color="{p['sky1']}"/>
<stop offset=".78" stop-color="{p['sky2']}"/><stop offset="1" stop-color="{p['sky3']}"/>
</linearGradient>
<radialGradient id="glow" cx=".5" cy=".5" r=".5">
<stop offset="0" stop-color="{p['glow']}" stop-opacity=".55"/><stop offset="1" stop-color="{p['glow']}" stop-opacity="0"/>
</radialGradient>
<g id="cloud">
<ellipse cx="0" cy="0" rx="95" ry="30"/><ellipse cx="-58" cy="10" rx="58" ry="20"/>
<ellipse cx="62" cy="11" rx="64" ry="22"/><ellipse cx="5" cy="-16" rx="58" ry="26"/>
<rect x="-95" y="-2" width="190" height="30" rx="15"/>
</g>
</defs>
{CSS_HEAD}{term_css}{CSS_TAIL}
<rect width="1200" height="560" fill="url(#sky)"/>
{sky}
{orb}
<g transform="translate(458,76) scale(.4)" opacity=".55"><use href="#cloud" class="drift-c" fill="{p['puff']}"/></g>
<g transform="translate(1080,300) scale(.5)" opacity=".7"><use href="#cloud" class="drift-b" fill="{p['puff']}"/></g>
<ellipse cx="600" cy="438" rx="580" ry="86" fill="url(#glow)"/>

<g transform="translate(104,150)">
<g class="spin" stroke="{p['accent']}" fill="none" stroke-width="3">
<ellipse rx="36" ry="13"/><ellipse rx="36" ry="13" transform="rotate(60)"/><ellipse rx="36" ry="13" transform="rotate(120)"/>
</g><circle r="5.5" fill="{p['accent']}"/></g>
<text x="152" y="158" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="15" letter-spacing="6" fill="{p['accent']}">PHYSICS × CODE</text>

<g fill="{p['ink']}" aria-label="未来皆云">
{title}
</g>
<text x="94" y="334" font-family="'Segoe UI',Helvetica,Arial,sans-serif" font-size="21" letter-spacing="10" fill="{p['ink']}" opacity=".85">THE FUTURE IS CLOUD</text>
<text x="94" y="374" font-family="Georgia,'Times New Roman','Songti SC','Noto Serif CJK SC',SimSun,serif" font-style="italic" font-size="21" fill="{p['ink']}" opacity=".68">A physics mind, learning to build on it.</text>

<g transform="translate(702,168)"><g>
<rect width="372" height="156" rx="14" fill="{p['card']}" stroke="{p['cardline']}" stroke-width="1.5"/>
<circle cx="24" cy="22" r="5.5" fill="#ff5f57"/><circle cx="44" cy="22" r="5.5" fill="#febc2e"/>
<circle class="pulse" cx="64" cy="22" r="5.5" fill="#7ee0a3"/>
<line x1="14" y1="38" x2="358" y2="38" stroke="{p['cardline']}" stroke-width="1"/>
{term_body}
</g></g>

{clouds(p['far'])}
{clouds(p['mid'])}
{clouds(p['near'])}
</svg>
"""
    path = OUT / f"hero-{theme}-v3.svg"
    path.write_text(body, encoding="utf-8")
    print(path, len(body))


LIGHT = dict(
    sky0="#fdfbf4", sky1="#eef3f6", sky2="#ffe9c2", sky3="#f9e7c8", glow="#ffc06a",
    ink="#1e2b34", accent="#b96a1e", puff="#ffffff", card="#12202b", cardline="#3a4a56",
    term1="#cfe3d8", term2="#8fd8ae",
    far=(452, "#ffffff", .72, "drift-a", [(-90, 1.25), (190, 1.35), (470, 1.2), (750, 1.3), (1030, 1.25), (1280, 1.3)]),
    mid=(496, "#ffffff", .92, "drift-b", [(-80, 1.5), (230, 1.45), (530, 1.55), (830, 1.5), (1130, 1.45)]),
    near=(542, "#ffffff", 1.0, "drift-a", [(-110, 1.7), (250, 1.7), (620, 1.75), (990, 1.7), (1320, 1.7)]),
)
DARK = dict(
    sky0="#070d18", sky1="#0e1a2b", sky2="#22344d", sky3="#42536e", glow="#7fb2d9",
    ink="#f2eee1", accent="#9fc7e8", puff="#26395a", card="#0a121e", cardline="#39506e",
    term1="#cfe3d8", term2="#8fd8ae",
    far=(452, "#1d2f4d", .9, "drift-a", [(-90, 1.25), (190, 1.35), (470, 1.2), (750, 1.3), (1030, 1.25), (1280, 1.3)]),
    mid=(496, "#273d5f", .96, "drift-b", [(-80, 1.5), (230, 1.45), (530, 1.55), (830, 1.5), (1130, 1.45)]),
    near=(542, "#31496e", 1.0, "drift-a", [(-110, 1.7), (250, 1.7), (620, 1.75), (990, 1.7), (1320, 1.7)]),
)

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    title = title_paths()
    for theme, palette in (("light", LIGHT), ("dark", DARK)):
        term_css, term_body = terminal(palette)
        build(theme, palette, title, term_css, term_body)
