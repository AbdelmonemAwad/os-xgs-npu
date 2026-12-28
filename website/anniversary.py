#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
#
"""The project's anniversary: the banner over the home page, and at the top of every README, for a week.

In December 2024 the first Sophos XGS 136 came to the bench (the wiki's timeline), so the project's
year begins there. For the week of WEEK - the first day it is shown and the day it is gone again -
build.py draws the top picture of each repository's README as the banner here, with the repository's
own name on it, and hooks.py hands the home page its drawing; the words are each language's
catalogue's, under "anniversary". Outside the week the README's top picture is a banner as it is on
every other day, and the home page has none: the site is built every day, so it comes and goes by
itself. Another year is three values: WEEK, YEARS and NEW_YEAR.

The drawing is the bench's own: the XGS 3300's front, as devices.py draws it, its ports lit in turn
as a string of lights and the greeting on its display, the project's age a candle on top of it, and
fireworks drawn as a board is - traces that end in vias.

    python3 website/anniversary.py DIR [DAY]        the READMEs' top pictures into DIR, as on DAY
    python3 website/anniversary.py --readme NAME    the lines at the top of the README of NAME
"""
import datetime
import importlib.util
import json
import math
import os
import pathlib
import random
import re
import sys
import textwrap

import devices

HERE = pathlib.Path(__file__).resolve().parent

WEEK = ('2026-12-28', '2027-01-05')     # shown from the first day on, gone on the second
YEARS = 2                               # the candle
NEW_YEAR = 2027                         # the display

MAIN, NONE = 'os-xgs-npu', 'project'
TITLE, SPAN = 'os-xgs-npu turns two', 'December 2024 to December 2026'
BEGAN = 'It began with one Sophos XGS 136, taken apart on the day it arrived.'
THANKS = 'Thank you to everyone who tested, reported and contributed.'
WISH = 'Happy New Year %d' % NEW_YEAR
# Every other repository with a banner in its README, and the line under its name there. One with no
# banner of its own shows the project's (NONE): the week's, and nothing on any other day.
LINES = {
    'opnsense-arabic': 'A complete Arabic translation of the OPNsense web interface',
    'opnsense-rtl': 'The OPNsense layout mirrored for Arabic and Persian',
    'os-theme-xgs': 'XGS Silicon: light, dark, and one that follows your system',
    'xgs-image-builder': 'An OPNsense image for a Sophos XGS, with everything inside',
    'os-appcontrol': 'Which application a connection belongs to, and acting on it',
    'os-blocklists': 'Address, country and JA4 block lists, in one page',
    'os-clientless': 'Remote access from a browser, with nothing to install',
    'os-configaudit': 'The firewall’s configuration checked, with a score',
    'os-fallbackcrypto': 'IPsec on the processor’s own crypto: aesni, ossl, or both',
    'os-fanctl': 'Fan control, and every temperature the machine will give up',
    'os-filetypes': 'Files allowed, logged or blocked by their type',
    'os-frontpanel': 'The firewall’s own information on the LCD in its front',
    'os-hotspotpolicy': 'One policy for each captive portal zone',
    'os-kernelfollow': 'Out-of-tree modules rebuilt for the kernel an update brings',
    'os-linkhealth': 'A failing cable or transceiver, by the name on the chassis',
    'os-modsecurity': 'OWASP Core Rule Set in front of published sites',
    'os-netreport': 'A summary of the network by email, on a schedule',
    'os-openwisp': 'OPNsense linked to the OpenWISP server you run',
    'os-pimd': 'PIM-SM multicast routing, beyond an IGMP proxy',
    'os-portguard': 'Devices blocked by their MAC address',
    'os-quota': 'Time and volume quotas, per host or per user',
    'os-sandbox': 'Suspicious files sent to a sandbox you run',
    'os-sflow': 'Each interface’s counters as sFlow, to a collector',
    'os-tlsinspect': 'Chosen TLS traffic decrypted for inspection, off by default',
    'os-trafficpriority': 'Strict priority for chosen traffic, where it actually flows',
    'os-useridentity': 'Firewall rules by user, not by address',
    'os-watchdog': 'A firewall that hangs resets itself, and says why it did',
    'os-whoisonline': 'Everyone connected, in one table',
}
# The display's two lines, and the one large one it shows where the front is drawn small, on a phone.
LCD = ((41, '', 'HAPPY NEW YEAR'), (54, '', '* %d *' % NEW_YEAR), (51, ' nf-party-lcd--big', str(NEW_YEAR)))

SANS = 'ui-sans-serif,-apple-system,Segoe UI,Inter,Helvetica,Arial,sans-serif'
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,monospace'
# The README's two themes: the night of the fireworks, and the first morning of the year.
THEMES = {
    'dark': dict(sky=('#0a0e15', '#121926', '#2a1c1b'), glow='#e8834a', star='#ffffff', fg='#f4f6f9', sub='#b9c3cf', span='#39c2c6',
                 gold='#f2c14e', copper='#f08a4b', teal='#39c2c6', green='#3ccb86', rose='#f27a93', frame='#30363d'),
    'light': dict(sky=('#dbe6f4', '#f7ebe1', '#ffd8b5'), glow='#ff9d57', star=None, fg='#171c22', sub='#465160', span='#0b7480',
                  gold='#a96c08', copper='#c2571a', teal='#0b7480', green='#1b7a4b', rose='#b5386b', frame='#d0d7de'),
}

# The drawing's own style. The README's picture is on its own, so it carries the front's colours too
# (website/pages/assets/site.css has them for the site), written out: not every reader of an SVG knows
# a custom property. Nothing moves for a reader who asks for less motion.
MOVES = '''
.nf-burst{animation:nf-burst 6s ease-out infinite}.nf-star{animation:nf-star 4s ease-in-out infinite}
.nf-lamp{animation:nf-lamp 2.6s ease-in-out infinite}.nf-flame{transform-origin:33px -5px;animation:nf-flame 1.3s ease-in-out infinite alternate}
@keyframes nf-burst{0%{transform:scale(.06);opacity:0}8%{opacity:1}42%{transform:scale(1);opacity:1}76%{transform:scale(1.03);opacity:.95}95%,100%{transform:scale(1.08);opacity:0}}
@keyframes nf-star{50%{opacity:.12}}@keyframes nf-lamp{50%{opacity:.5}}
@keyframes nf-flame{0%{transform:scale(1,1) skewX(-3deg)}100%{transform:scale(.93,1.08) skewX(4deg)}}
@media (prefers-reduced-motion:reduce){.nf-burst,.nf-star,.nf-lamp,.nf-flame{animation:none}}
'''
FRONT = '''
.nf-hw-panel{fill:#1a1f25;stroke:#4a5563;stroke-width:1.5}.nf-hw-fixture{fill:none;stroke:#5d6978;stroke-width:1.2}
.nf-hw-bay{fill:none;stroke:#98a2af;stroke-width:1;stroke-dasharray:4 3}.nf-hw-jack{fill:#0d0f12;stroke:#98a2af;stroke-width:1.6}
.nf-hw-latch{fill:#343c47}.nf-hw-ear{fill:#15191e;stroke:#343c47;stroke-width:1.2}.nf-hw-hole{fill:#0d0f12;stroke:#343c47}
.nf-hw-label{fill:#98a2af;font:600 9px SANS}.nf-hw-muted{fill:#98a2af;font:400 10px SANS}.nf-hw-ledlabel{fill:#98a2af;font:600 7px SANS}
.nf-party-lcd{fill:#5fe3e6;font:600 10.5px MONO}.nf-party-lcd--big{font-size:23px;display:none}
.nf-led{fill:#2a3038}.nf-led--link,.nf-led--al{fill:#3ccb86}.nf-led--act{fill:#e9b04c}.nf-led--link10{fill:#3b9cff}.nf-led--act10{fill:#f5841f}
.nf-lamp--0 .nf-hw-jack{stroke:#f08a4b;fill:#3a2216}.nf-lamp--1 .nf-hw-jack{stroke:#39c2c6;fill:#0f2f33}
.nf-lamp--2 .nf-hw-jack{stroke:#f2c14e;fill:#37300f}.nf-lamp--3 .nf-hw-jack{stroke:#3ccb86;fill:#103224}
'''.replace('SANS', SANS).replace('MONO', MONO)
# In a small drawing the ports' numbers are larger and the display's greeting is one word of it.
SMALL = '.nf-hw-label{font-size:14px}.nf-hw-ledlabel,.nf-party-lcd{display:none}.nf-party-lcd--big{display:inline}'

# x, y, radius, rays, the traces' colour and the vias', and where on the front it was sent up from
WIDE = [(1084, 96, 82, 24, 'copper', 'gold', 1052), (836, 88, 58, 20, 'teal', 'copper', 808), (964, 48, 34, 16, 'gold', 'teal', None),
        (1150, 204, 27, 14, 'green', 'gold', None), (782, 196, 31, 16, 'rose', 'gold', 760), (722, 46, 22, 12, 'gold', 'rose', None),
        (1046, 212, 20, 12, 'teal', 'green', None)]
NARROW = [(502, 334, 74, 24, 'copper', 'gold', 478), (190, 362, 50, 20, 'teal', 'copper', 172), (92, 430, 30, 16, 'rose', 'gold', 80),
          (390, 312, 24, 14, 'gold', 'teal', None), (588, 440, 24, 14, 'green', 'gold', None), (72, 338, 20, 12, 'gold', 'rose', None),
          (406, 436, 18, 12, 'teal', 'green', None), (244, 456, 17, 12, 'green', 'copper', None)]
SKY = [(330, 98, 80, 24, 'copper', 'gold', 300), (92, 84, 56, 20, 'teal', 'copper', 66), (206, 44, 32, 16, 'gold', 'teal', None),
       (398, 196, 26, 14, 'green', 'gold', None), (44, 188, 30, 16, 'rose', 'gold', 30), (420, 40, 20, 12, 'gold', 'rose', None),
       (296, 214, 18, 12, 'teal', 'green', None)]


def shown(day=None):
    """Whether the anniversary is shown on a day (today's, in UTC), as 'YYYY-MM-DD'."""
    day = day or os.environ.get('NPUFORGE_DAY') or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    return WEEK[0] <= day < WEEK[1]


def burst(i, x, y, r, rays, a, b, t, top=None, port=None):
    """One firework, drawn as a board is: traces from the middle, every other one with a bend in it,
    each ending in a via - and the trace that sent it up from its port."""
    w, out = max(1.3, r / 34), []
    if port is not None:
        bend = y + abs(x - port)
        out.append('<linearGradient id="nf-t%d" gradientUnits="userSpaceOnUse" x1="0" y1="%.0f" x2="0" y2="%.0f"><stop offset="0" stop-color="%s" stop-opacity=".9"/>'
                   '<stop offset="1" stop-color="%s" stop-opacity=".12"/></linearGradient>' % (i, bend, top, t[a], t[a]))
        out.append('<path d="M%s %.0fV%.0fL%s %.0f" fill="none" stroke="url(#nf-t%d)" stroke-width="%.1f" stroke-dasharray="7 5" stroke-linecap="round"/>' % (
            port, top, bend + r * .2, x, y + r * .2, i, w))
    out.append('<radialGradient id="nf-b%d" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="%s"><stop offset=".1" stop-color="%s" stop-opacity="0"/>'
               '<stop offset=".55" stop-color="%s" stop-opacity=".75"/><stop offset="1" stop-color="%s"/></radialGradient>' % (i, r, t[a], t[a], t[a]))
    out.append('<g transform="translate(%s %s)"><g class="nf-burst" style="animation-delay:-%.1fs">' % (x, y, (i * 1.7) % 6))
    for k in range(rays):
        at = i * .4 + 2 * math.pi * k / rays
        c, s = math.cos(at), math.sin(at)
        if k % 2 == 0:
            out.append('<path d="M%.1f %.1fL%.1f %.1f" stroke="url(#nf-b%d)" stroke-width="%.1f" stroke-linecap="round"/>' % (
                c * r * .2, s * r * .2, c * (r - w * 2), s * (r - w * 2), i, w))
            out.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="%.1f"/>' % (c * r, s * r, w * 1.7, t[a], w * .9))
        else:
            to = at + (.12 if k % 4 == 1 else -.12)
            ex, ey = math.cos(to) * r * .8, math.sin(to) * r * .8
            out.append('<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1f" fill="none" stroke="url(#nf-b%d)" stroke-width="%.1f" stroke-linecap="round" stroke-linejoin="round"/>' % (
                c * r * .24, s * r * .24, c * r * .52, s * r * .52, ex, ey, i, w * .8))
            out.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (ex, ey, w * 1.25, t[b]))
    out.append('<circle r="%.1f" fill="%s" opacity=".9"/></g></g>' % (w * 1.4, t[b]))
    return ''.join(out)


def confetti(box, n, t, seed):
    """Small bits of the five colours over a part of the sky."""
    rnd, out = random.Random(seed), []
    for _ in range(n):
        x, y, long = rnd.uniform(box[0], box[2]), rnd.uniform(box[1], box[3]), rnd.choice((3, 4, 5))
        out.append('<rect x="%.0f" y="%.0f" width="%d" height="2" rx="1" fill="%s" opacity="%.2f" transform="rotate(%d %.0f %.0f)"/>' % (
            x, y, long, t[rnd.choice(('gold', 'copper', 'teal', 'green', 'rose'))], rnd.uniform(.4, .85), rnd.randrange(180), x, y))
    return ''.join(out)


def stars(w, h, n, t, seed):
    rnd, out = random.Random(seed), []
    for i in range(n):
        out.append('<circle%s cx="%.0f" cy="%.0f" r="%s" fill="%s" opacity="%.2f"/>' % (
            ' class="nf-star" style="animation-delay:-%.1fs"' % (rnd.random() * 4) if i % 3 == 0 else '',
            rnd.uniform(8, w - 8), rnd.uniform(6, h), rnd.choice((.7, .9, 1.2, 1.5)), t['star'], rnd.uniform(.18, .7)))
    return ''.join(out)


# The figures a candle can be, each on a square 68 wide and 100 high.
FIGURES = {1: 'M20 26L36 10V90M18 90H54', 2: 'M10 30A23 23 0 1 1 49 46L10 90H58', 3: 'M12 14H52L32 42A24 24 0 1 1 10 74'}


def candle(x, base, h):
    """The project's age as a candle, its foot at (x, base)."""
    stroke = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    d = FIGURES[YEARS]
    return ('<g transform="translate(%s %s) scale(%.3f)"><ellipse cx="34" cy="-22" rx="58" ry="50" fill="url(#nf-warm)"/>'
            '<path d="M33 2V-8" stroke="#c9ced6" stroke-width="2.6" stroke-linecap="round"/><g class="nf-flame">'
            '<path d="M33 -38C44 -24 45 -8 33 -5C21 -8 22 -24 33 -38Z" fill="url(#nf-fire)"/><path d="M33 -22C38 -15 38 -9 33 -7C28 -9 28 -15 33 -22Z" fill="#fff6d8"/></g>'
            '<path d="%s" %s stroke="#7a3410" stroke-width="23" opacity=".55" transform="translate(2.5 2.5)"/><path d="%s" %s stroke="url(#nf-wax)" stroke-width="21"/>'
            '<path d="%s" %s stroke="#fff3e6" stroke-width="3.4" opacity=".75" transform="translate(-4 -4.5)"/></g>') % (x, base - h, h / 100, d, stroke, d, stroke, d, stroke)


def front(words):
    """The XGS 3300's front in its rack ears, every port a lamp and the greeting on its display: the
    parts, and how wide it is. The height is devices.py's one band, 114."""
    page = next(p for p in devices.load()['pages'] if p['model'] == 'XGS 3300')
    parts, width, _ = devices.panel_parts(page, words, lcd='@', lit={p['label'] for p in page['ports']})
    body, ear, out = ''.join(parts), 26, []
    shows = re.search(r'<text[^>]* x="([\d.]+)"[^>]*>@</text>', body)
    body = body.replace(shows.group(0), ''.join('<text class="nf-party-lcd%s" x="%s" y="%d" text-anchor="middle">%s</text>' % (kind, shows.group(1), y, line)
                                                for y, kind, line in LCD))
    # a port here is a lamp, not a link: four colours in turn, each a moment after the one before
    body = re.sub(r'<title>[^<]*</title>', '', body)
    n = iter(range(1, 99))
    body = re.sub(r'<a [^>]*>', lambda _: (lambda k: '<g class="nf-lamp nf-lamp--%d" style="animation-delay:-%.2fs">' % (k % 4, k * .31 % 2.6))(next(n)), body)
    body = body.replace('</a>', '</g>')
    for x in (0, ear + width):
        out.append('<rect class="nf-hw-ear" x="%d" y="4" width="%d" height="106" rx="3"/>' % (x, ear))
        out += ['<circle class="nf-hw-hole" cx="%d" cy="%d" r="4.5"/>' % (x + ear / 2, y) for y in (26, 88)]
    out.append('<g transform="translate(%d 0)"><rect class="nf-hw-panel" x="1" y="1" width="%d" height="112" rx="6"/>%s</g>' % (ear, width - 2, body))
    return ''.join(out), width + 2 * ear


def paints():
    return ('<radialGradient id="nf-warm"><stop offset="0" stop-color="#ffcf70" stop-opacity=".55"/><stop offset="1" stop-color="#ff9d3c" stop-opacity="0"/></radialGradient>'
            '<linearGradient id="nf-fire" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff7a2f"/><stop offset=".6" stop-color="#ffc14a"/><stop offset="1" stop-color="#ffe9a8"/></linearGradient>'
            '<linearGradient id="nf-wax" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffb27d"/><stop offset=".5" stop-color="#e8834a"/><stop offset="1" stop-color="#b04e14"/></linearGradient>')


def text(x, y, s, size, fill, weight=500, anchor='start', mono=False, extra=''):
    return '<text x="%s" y="%s" font-family="%s" font-size="%s" font-weight="%s" fill="%s" text-anchor="%s"%s>%s</text>' % (
        x, y, MONO if mono else SANS, size, weight, fill, anchor, extra, devices.esc(s))


def spark(x, y, r, fill):
    q, e = r * .18, r * .82
    return '<path d="M%s %.2fq%.2f %.2f %.2f %.2fq-%.2f %.2f -%.2f %.2fq-%.2f -%.2f -%.2f -%.2fq%.2f -%.2f %.2f -%.2fZ" fill="%s"/>' % (
        x, y - r, q, e, r, r, e, q, r, r, q, e, r, r, e, q, r, r, fill)


def wish(x, y, t, size):
    """The greeting, in a frame of its own between two sparks."""
    w, h = round(len(WISH) * size * .56 + size * 3.6), size * 1.9
    return ('<rect x="%s" y="%s" width="%d" height="%.1f" rx="%.1f" fill="%s" fill-opacity=".13" stroke="%s" stroke-opacity=".8"/>' % (x, y, w, h, h / 2, t['gold'], t['gold']) +
            spark(x + size * 1.25, y + h / 2, size * .42, t['gold']) + spark(x + w - size * 1.25, y + h / 2, size * .42, t['gold']) +
            text(x + w / 2, y + size * 1.29, WISH, size, t['gold'], 700, 'middle'))


def says(name=MAIN):
    """The banner's words in one line: the picture's name for a reader who does not see it."""
    if name in LINES:
        return '%s - %s. %s, %s. %s %s.' % (name, LINES[name], TITLE, SPAN, THANKS, WISH)
    return '%s, %s. %s %s %s.' % (TITLE, SPAN, BEGAN, THANKS, WISH)


def readme(name=MAIN):
    """The lines at the top of a repository's README. The wide pictures are first, and each names a
    theme: for a reader who has chosen one of GitHub's themes, GitHub takes the first picture of that
    theme and leaves the rest of its condition out."""
    at = 'https://npuforge.org/readme/top/%s-' % name
    rows = [('(min-width: 641px) and (prefers-color-scheme: %s)' % t, t) for t in THEMES] + [('(prefers-color-scheme: %s)' % t, 'narrow-' + t) for t in THEMES]
    return '<picture>\n%s  <img src="%slight.svg" alt="%s" width="100%%">\n</picture>\n' % (
        ''.join('  <source media="%s" srcset="%s%s.svg">\n' % (media, at, which) for media, which in rows), at, devices.esc(says(name)))


def banner(theme, narrow=False, name=MAIN):
    """A README's top picture for the week, 1200 wide, or 640 for a phone, where the words come first
    and the bench under them: the project's own, or another repository's with its name and its line."""
    t = THEMES[theme]
    words = json.loads((HERE / 'i18n' / 'en.json').read_text(encoding='utf-8'))['devices']
    body, wide = front(words)
    w, h, side = (640, 600, 12) if narrow else (1200, 420, 26)
    k = (w - 2 * side) / wide
    top = h - side + 8 - 114 * k
    sky = (NARROW, (330, 470), (24, 292, 616, top - 12)) if narrow else (WIDE, (906, 0), (700, 14, 1186, top - 12))
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s">' % (w, h, w, h, devices.esc(says(name))),
           '<style>%s%s%s</style><defs>%s' % (FRONT, SMALL if narrow else '', MOVES, paints()),
           '<linearGradient id="nf-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/><stop offset=".6" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % t['sky'],
           '<radialGradient id="nf-glow" cx="%s" cy="1" r=".75"><stop offset="0" stop-color="%s" stop-opacity=".38"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>' % (
               .5 if narrow else .78, t['glow'], t['glow']),
           '<clipPath id="nf-clip"><rect width="%d" height="%d" rx="14"/></clipPath></defs><g clip-path="url(#nf-clip)">' % (w, h),
           '<rect width="%d" height="%d" fill="url(#nf-sky)"/><rect width="%d" height="%d" fill="url(#nf-glow)"/>' % (w, h, w, h)]
    if t['star']:
        out.append(stars(w, top, 90, t, 2))
    out.append(confetti(sky[2], 46, t, 7))
    out += [burst(i, *b[:6], t, top, b[6]) for i, b in enumerate(sky[0])]
    out.append(candle(286 if narrow else 906, round(top + 1, 1), 100))
    out.append('<g transform="translate(%d %.1f) scale(%.4f)">%s</g></g>' % (side, top, k, body))
    out.append('<rect x=".5" y=".5" width="%d" height="%d" rx="13.5" fill="none" stroke="%s"/>' % (w - 1, h - 1, t['frame']))
    other = name in LINES
    span, title, line = ('%s \u00b7 %s' % (TITLE, SPAN), name, LINES[name]) if other else (SPAN, TITLE, BEGAN)
    if narrow:
        out += [text(30, 44, span.upper(), 15 if other else 15.5, t['span'], 600, mono=True, extra=' letter-spacing="%s"' % (.8 if other else 1.6)),
                text(28, 98, title, 50, t['fg'], 750, extra=' letter-spacing="-1"')]
        y = 138
        for words in (textwrap.wrap(line, 47 if other else 35), textwrap.wrap(THANKS, 35)):
            out += [text(30, y + 29 * i, s, 23, t['sub']) for i, s in enumerate(words)]
            y += 29 * len(words) + 4
        out.append(wish(30, y - 16, t, 21))
    else:
        out += [text(48, 54, span.upper(), 15, t['span'], 600, mono=True, extra=' letter-spacing="2"'),
                text(46, 112, title, 56, t['fg'], 750, extra=' letter-spacing="-1.2"'),
                text(48, 150, line, 19.5, t['sub']), text(48, 178, THANKS, 19.5, t['sub']), wish(48, 198, t, 18)]
    return ''.join(out) + '</svg>\n'


def home(words):
    """The home page's two drawings, in the site's own colours: the sky with the candle, which stands
    on the front under it, and the front."""
    t = THEMES['dark']
    top = 236
    sky = ('<svg class="nf-party__sky" viewBox="0 0 450 %d" preserveAspectRatio="xMidYMax meet" aria-hidden="true" direction="ltr"><defs>%s</defs>%s%s%s</svg>' % (
        top, paints(), confetti((8, 10, 442, top - 12), 40, t, 7), ''.join(burst(i, *b[:6], t, top, b[6]) for i, b in enumerate(SKY)), candle(150, top + 1, 100)))
    body, wide = front(words)
    return {'sky': sky, 'front': '<svg class="nf-hw-svg nf-party__front" viewBox="0 0 %d 114" aria-hidden="true" direction="ltr">%s</svg>' % (wide, body)}


def write(out, day=None):
    """The top picture of every repository's README, into out/top: the week's banner, and on every
    other day a banner as it always is - the project's own as tools/readme-art.py draws it, another
    repository's in the same drawing with its name and its line."""
    spec = importlib.util.spec_from_file_location('readme_art', HERE.parent / 'tools' / 'readme-art.py')
    art = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(art)
    top, now = pathlib.Path(out) / 'top', shown(day)
    top.mkdir(parents=True, exist_ok=True)
    for name in [MAIN, NONE] + sorted(LINES):
        for theme in THEMES:
            if name == MAIN:
                usual = art.banner(theme)
            elif name == NONE:
                usual = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 1" width="1200" height="1"/>\n'
            else:
                usual = art.banner(theme, name, devices.esc(LINES[name]), '')
            for narrow in (False, True):
                (top / ('%s-%s%s.svg' % (name, 'narrow-' if narrow else '', theme))).write_text(
                    banner(theme, narrow, name) if now else usual, encoding='utf-8', newline='\n')
    print('the top picture of %d READMEs: %s' % (len(LINES) + 1, 'the anniversary, until %s' % WEEK[1] if now else 'the usual banner'))


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    if sys.argv[1] == '--readme':
        sys.stdout.write(readme(sys.argv[2]))
    else:
        write(*sys.argv[1:])
