#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
"""The moving picture that a release's notes open with: what the release brings and how it held, in figures.

    python3 tools/release-picture.py 1.0.0-beta.2          draw it from its figures (needs Pillow, and Chrome,
                                                           Chromium or Edge for light.png)
    python3 tools/release-picture.py --notes 1.0.0-beta.2  print the lines of the notes that show it
    python3 tools/release-picture.py --check               exit 1 when a release has none, or one that is
                                                           not drawn from its figures

A release's figures are docs/images/releases/<version>/figures.json, and its picture stands beside them: dark, light
and, for a phone, narrow-dark and narrow-light, as SVG, and light.png for a mail program, which shows no SVG. What
stands still in the picture is the whole result; what moves writes it anew once a turn. With less motion asked for in
the reader's system nothing moves. The letters are IBM Plex, cut to what such a picture needs (letters/, with their
licence), and travel inside each picture, so it looks the same everywhere.

Six figures, or three where a release is small. Each has `figure`, the line that is read first; `says`, what it is, in
two lines at most; `alt`, the same for who does not see it; and `kind`, what is drawn below:

    minutes  something a second over half an hour, a line for each appliance: `top`, and a list under its name
    bars     bars in groups, each group with its name: [name, [[whose, how much, what stands at its end], ...]]
    seconds  which seconds of so many had it: `of`, and [name, whose, how many]
    sheets   a page of text for each of `count`, in two languages

`whose` is an appliance's name, for its colour, or "before" for the release before, which is grey.

release.yml puts the picture on top of the notes of every release, and a request that adds a release to CHANGELOG.md
without one does not pass the checks. RELEASING.md has when it is drawn.
"""
import base64
import hashlib
import html
import json
import math
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RELEASES = ROOT / 'docs' / 'images' / 'releases'
RAW = 'https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/main/docs/images/releases'
SINCE = '1.0.0-beta.2'      # the first one with figures of its own here; 1.0.0-beta.1's are its release check's
FORMS = ('dark', 'light', 'narrow-dark', 'narrow-light')
COUNT = {3: 'three', 6: 'six'}
TURN, BACK = 15.0, .6       # seconds: a whole turn, and how long what stood there takes to go

SANS = 'IBM Plex Sans,Segoe UI,Helvetica,Arial,sans-serif'
MONO = 'IBM Plex Mono,Consolas,Menlo,monospace'
# An appliance has its colour in every picture, and the release before is grey.
WHOSE = {'XGS 136': 'a', 'XGS 3300': 'b', 'before': 'old'}
THEMES = {
    'dark': dict(bg=('#0b1017', '#111924'), card='#10161f', line='#263140', grid='#1f2935', fg='#f3f6fa',
                 sub='#a9b5c3', mute='#7d8a9a', old='#8794a4', a='#338ced', b='#e76624', c='#00a888', ring='#0b1017',
                 eyebrow='#39c2c6', gold='#f2c14e', trace='#e8834a', faint='.24'),
    'light': dict(bg=('#f4f7fb', '#e9eff7'), card='#ffffff', line='#cfd8e4', grid='#e4eaf1', fg='#171c22',
                  sub='#465160', mute='#697686', old='#8b97a6', a='#257de0', b='#f47230', c='#00b894', ring='#ffffff',
                  eyebrow='#0b7480', gold='#a96c08', trace='#c2571a', faint='.22'),
}
# The appliances' fronts are the site's own drawings (website/devices.py), which take their colours from its pages.
FRONT = ('.nf-hw-panel{fill:#1a1f25;stroke:#4a5563;stroke-width:1.5}.nf-hw-fixture{fill:none;stroke:#5d6978;'
         'stroke-width:1.2}.nf-hw-bay{fill:none;stroke:#98a2af;stroke-width:1;stroke-dasharray:4 3}'
         '.nf-hw-jack{fill:#0d0f12;stroke:#98a2af;stroke-width:1.6}.nf-hw-latch{fill:#343c47}'
         '.nf-hw-ear{fill:#15191e;stroke:#343c47;stroke-width:1.2}.nf-hw-hole{fill:#0d0f12;stroke:#343c47}'
         '.nf-hw-poe{fill:#e8834a}.nf-hw-label{fill:#98a2af;font:600 9px %(s)s}'
         '.nf-hw-muted{fill:#98a2af;font:400 10px %(s)s}.nf-hw-ledlabel{fill:#98a2af;font:600 7px %(s)s}'
         '.nf-led{fill:#2a3038}.nf-led--link,.nf-led--al{fill:#3ccb86}.nf-led--act{fill:#e9b04c}'
         '.nf-led--link10{fill:#3b9cff}.nf-led--act10{fill:#f5841f}') % {'s': SANS}
# A few conductors of a board, in the picture's corner.
WAYS = ((846, 'V34L890 78H1200'), (880, 'V22L914 56H1200'), (914, 'V12L936 34H1200'), (1010, 'V6L1016 12H1200'),
        (812, 'V52L860 100H1056L1092 136H1200'), (778, 'V66L834 122H1010'))

LETTERS = {('IBM Plex Sans', 500): 'IBMPlexSans-Medium', ('IBM Plex Sans', 600): 'IBMPlexSans-SemiBold',
           ('IBM Plex Sans', 700): 'IBMPlexSans-Bold', ('IBM Plex Mono', 600): 'IBMPlexMono-Medium'}
_sizes = {}


def letters():
    """The four styles of IBM Plex as a picture carries them."""
    out = ['/* letters: IBM Plex, Copyright 2017 IBM Corp., SIL Open Font License 1.1, https://openfontlicense.org */']
    for (family, weight), name in LETTERS.items():
        data = base64.b64encode((RELEASES / 'letters' / (name + '.woff2')).read_bytes()).decode()
        out.append('@font-face{font-family:"%s";font-weight:%d;src:url(data:font/woff2;base64,%s) format("woff2")}'
                   % (family, weight, data))
    return ''.join(out)


def wide(words, size, weight=500):
    """How wide a line of letters is; a letter that the pictures do not carry ends the run."""
    from PIL import ImageFont
    key = (weight, round(size * 4))
    if key not in _sizes:
        name = LETTERS['IBM Plex Sans', weight] + '.woff2'
        _sizes[key] = ImageFont.truetype(str(RELEASES / 'letters' / name), key[1])
    font = _sizes[key]
    none = bytes(font.getmask('\uffff'))
    for c in set(words) - {' '}:
        if bytes(font.getmask(c)) == none:
            sys.exit('"%s": docs/images/releases/letters has no %r' % (words, c))
    return font.getlength(words) / 4


def wrapped(words, size, most, weight=500):
    """The words in lines that are no wider than `most`."""
    lines = ['']
    for w in re.findall(r'XGS \d\S*|\S+', words):
        if lines[-1] and wide(lines[-1] + ' ' + w, size, weight) > most:
            lines.append(w)
        else:
            lines[-1] = (lines[-1] + ' ' + w).strip()
    return lines


def text(x, y, words, size, fill, weight=500, anchor='start', mono=False, cls='', extra=''):
    return '<text%s x="%.1f" y="%.1f" font-family="%s" font-size="%g" font-weight="%d" fill="%s"%s%s>%s</text>' % (
        ' class="%s"' % cls if cls else '', x, y, MONO if mono else SANS, size, weight, fill,
        ' text-anchor="%s"' % anchor if anchor != 'start' else '', extra, html.escape(words))


def rect(x, y, w, h, fill, r=0.0, extra=''):
    return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%g" fill="%s"%s/>' % (x, y, w, h, r, fill, extra)


def line(x1, y1, x2, y2, stroke, w=1.0):
    return '<path d="M%.1f %.1fL%.1f %.1f" stroke="%s" stroke-width="%g" fill="none"/>' % (x1, y1, x2, y2, stroke, w)


def bar(x, y, w, h, fill):
    """A bar that stands on its line at the left and is round at its end."""
    w = max(w, 2.5)
    r = min(4, w, h / 2)
    return ('<path d="M%.1f %.1fh%.1fa%g %g 0 0 1 %g %gv%.1fa%g %g 0 0 1 %g %gh%.1fz" fill="%s"/>'
            % (x, y, w - r, r, r, r, r, h - 2 * r, r, r, -r, r, -(w - r), fill))


def smooth(points):
    """A line through the points that never leaves them: monotone from each to the next."""
    n = len(points) - 1
    h = [points[i + 1][0] - points[i][0] for i in range(n)]
    s = [(points[i + 1][1] - points[i][1]) / h[i] for i in range(n)]
    m = [s[0]] + [0 if s[i - 1] * s[i] <= 0 else 2 * s[i - 1] * s[i] / (s[i - 1] + s[i]) for i in range(1, n)] + [s[-1]]
    out = ['M%.1f %.1f' % points[0]]
    for i in range(n):
        (x, y), (x1, y1) = points[i], points[i + 1]
        out.append('C%.1f %.1f %.1f %.1f %.1f %.1f' % (x + h[i] / 3, y + m[i] * h[i] / 3, x1 - h[i] / 3,
                                                       y1 - m[i + 1] * h[i] / 3, x1, y1))
    return ''.join(out)


class Motion:
    """The picture's one clock: every part that moves runs on the same turn, so nothing drifts apart."""
    def __init__(self):
        self.css, self.names = [], {}

    def run(self, points, ease='cubic-bezier(.6,0,.2,1)'):
        """points: (second, what it is then[, how it goes on from there]); the class that carries it."""
        steps = ''.join('%s%%{%s;animation-timing-function:%s}' % (
            ('%.3f' % min(100, p[0] / TURN * 100)).rstrip('0').rstrip('.'), p[1], p[2] if len(p) > 2 else ease)
            for p in points)
        if steps not in self.names:
            name = self.names[steps] = 'k%d' % (len(self.names) + 1)
            self.css.append('@keyframes %s{%s}.%s{animation:%s %gs infinite both}' % (name, steps, name, name, TURN))
        return self.names[steps]

    def again(self, start, at, took, full='transform:none', ease='cubic-bezier(.2,.7,.2,1)'):
        """Goes back to `start` when the turn begins, and is itself again from second `at` on."""
        return self.run([(0, full, 'cubic-bezier(.5,0,.8,.5)'), (BACK, start), (max(at, BACK), start, ease),
                         (max(at, BACK) + took, full), (TURN, full)])

    def grows(self, x, what, at, took):
        """A bar that grows from its line at x."""
        return '<g class="%s" style="transform-origin:%.1fpx 0">%s</g>' % (
            self.again('transform:scaleX(0)', at, took), x, what)

    def lit(self, at, took=.25, dim=.16):
        return self.again('opacity:%g' % dim, at, took, 'opacity:1', 'linear')

    def along(self, points, at, took):
        """A point that runs along a line at an even pace and goes out at its end."""
        there = ['transform:translate(%.1fpx,%.1fpx)' % p for p in points]
        n = len(points) - 1
        return self.run([(0, 'opacity:0;' + there[0]), (at - .01, 'opacity:0;' + there[0], 'linear')]
                        + [(at + took * i / n, 'opacity:1;' + p, 'linear') for i, p in enumerate(there)]
                        + [(at + took + .35, 'opacity:0;' + there[-1]), (TURN, 'opacity:0;' + there[-1])])


# ---- what is drawn below a figure: each at (x, y), w wide and 94 high, its motion from second `at` on

def draw_minutes(f, t, m, x, y, w, at):
    left, low, high, took = 34, y + 74, y + 6, 4.5
    out = [line(x + left, low, x + w, low, t['line']), line(x + left, high, x + w, high, t['grid']),
           text(x + left - 9, low + 4.5, '0', 12.5, t['mute'], anchor='end'),
           text(x + left - 9, high + 4.5, '%gK' % (f['top'] / 1000), 12.5, t['mute'], anchor='end')]

    def across(minute):
        return x + left + (w - left) * (minute - .5) / 30
    for minute, words, anchor in ((1, 'minute 1', 'start'), (10, '10', 'middle'), (20, '20', 'middle'),
                                  (30, '30', 'end')):
        out.append(text(across(minute), low + 20, words, 12.5, t['mute'], anchor=anchor))
    first, last = across(1), across(30)
    out.append('<clipPath id="half-hour"><rect class="%s" style="transform-origin:%.1fpx 0" x="%.1f" y="%.1f" '
               'width="%.1f" height="%.1f"/></clipPath>' % (m.again('transform:scaleX(0)', at, took, ease='linear'),
                                                            first - 2, first - 2, high - 12, last - first + 4,
                                                            low - high + 14))
    areas, faint, bright, points = [], [], [], []
    for box in ('XGS 136', 'XGS 3300'):
        p = [(across(i + 1), low - (low - high) * v / f['top']) for i, v in enumerate(f[box])]
        colour, way = t[WHOSE[box]], smooth(p)
        areas.append('<path d="%sL%.1f %.1fL%.1f %.1fZ" fill="%s" opacity=".13"/>'
                     % (way, last, low, first, low, colour))
        faint.append('<path d="%s" fill="none" stroke="%s" stroke-width="2" opacity=".3"/>' % (way, colour))
        bright.append('<path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-linejoin="round" '
                      'stroke-linecap="round"/>' % (way, colour))
        points.append('<g class="%s" opacity="0"><circle r="11" fill="%s" opacity=".25"/><circle r="5" fill="#ffffff" '
                      'stroke="%s" stroke-width="2"/></g>' % (m.along(p, at, took), colour, colour))
    return out + faint + ['<g clip-path="url(#half-hour)">%s</g>' % ''.join(areas + bright)] + points


def draw_bars(f, t, m, x, y, w, at):
    groups, out = f['rows'], []
    each = max(len(bars) for _, bars in groups)
    pitch = 94 / len(groups)
    high = min(18, (pitch - (9 if len(groups) < 3 else 4)) / each - 2)
    size = 13.5 if high > 12 else 12
    left = max(wide(name, size + .5, 600) for name, _ in groups) + 14
    # the longest bar with its words ends where the tile does, and all bars have the one scale
    scale = min((w - left - 8 - wide(words, size, 700)) / v for _, bars in groups for _, v, words in bars)
    n = 0
    for i, (name, bars) in enumerate(groups):
        top = y + 2 + pitch * i + (pitch - len(bars) * (high + 2)) / 2
        middle = top + len(bars) * (high + 2) / 2 - 1
        out.append(text(x, middle + size * .36, name, size + .5, t['fg'], 600))
        for k, (whose, v, words) in enumerate(bars):
            at_y = top + k * (high + 2)
            out.append(m.grows(x + left, bar(x + left, at_y, v * scale, high, t[WHOSE[whose]]), at + .2 * n, 1.2))
            out.append(text(x + left + max(v * scale, 2.5) + 7, at_y + high / 2 + size * .35, words, size,
                            t['sub'] if whose == 'before' else t['fg'], 500 if whose == 'before' else 700,
                            cls=m.lit(at + .9 + .2 * n, .25, .3)))
            n += 1
    return out


def draw_seconds(f, t, m, x, y, w, at):
    left, out = max(wide(row[0], 13.5, 600) for row in f['rows']) + 14, []
    step = (w - left) / f['of']
    for i, (name, whose, had) in enumerate(f['rows']):
        out.append(text(x, y + 17 + 25 * i, name, 13.5, t['fg'], 600))
        for k in range(f['of']):
            at_x = x + left + step * k
            out.append(rect(at_x, y + 4 + 25 * i, step - 2, 17, t['grid'], 1.6))
            if k < had:
                out.append('<g class="%s">%s</g>' % (m.lit(at + .11 * k, .15, 0),
                                                     rect(at_x, y + 4 + 25 * i, step - 2, 17, t[WHOSE[whose]], 1.6)))
    low = y + 25 * len(f['rows']) + 15
    return out + [text(x + left, low, 'second 1', 12.5, t['mute']),
                  text(x + w - 2, low, str(f['of']), 12.5, t['mute'], anchor='end')]


def draw_sheets(f, t, m, x, y, w, at):
    row = 12 if w < 330 else 13
    step, out = (w + 3) / row, []
    for i in range(f['count']):
        at_x, at_y, pair = x + step * (i % row), y + 4 + 30 * (i // row), []
        for k, colour in enumerate((t['c'], t['gold'])):
            s = at_x + 12.2 * k
            lines = ''.join('M%.1f %.1fh%g' % (s + 2.3 if k == 0 else s + 8.3 - long, at_y + 4.6 + 3.4 * j, long)
                            for j, long in enumerate((6, 6, 3.6)))
            pair.append(rect(s, at_y, 10.6, 16, colour, 2,
                             ' fill-opacity=".14" stroke="%s" stroke-width="1.1"' % colour)
                        + '<path d="%s" stroke="%s" stroke-width="1.5" fill="none"/>' % (lines, colour))
        out.append('<g class="%s">%s</g>' % (m.lit(at + .09 * i, .15), ''.join(pair)))
    return out


DRAWS = {'minutes': draw_minutes, 'bars': draw_bars, 'seconds': draw_seconds, 'sheets': draw_sheets}


def fronts():
    """The two appliances' fronts as the site draws them: (the drawing, how wide it is) each, 114 high."""
    sys.path.insert(0, str(ROOT / 'website'))
    import devices
    words = json.loads((ROOT / 'website' / 'i18n' / 'en.json').read_text(encoding='utf-8'))['devices']
    out = []
    for model, ear in (('XGS 136', 0), ('XGS 3300', 26)):
        page = next(p for p in devices.load()['pages'] if p['model'] == model)
        parts, w, _ = devices.panel_parts(page, words, lcd='@', lit={p['label'] for p in page['ports']})
        body = re.sub(r'<title>[^<]*</title>|<text[^>]*>@</text>| style="animation-delay[^"]*"', '', ''.join(parts))
        body = re.sub(r'<a [^>]*>', '<g>', body).replace('</a>', '</g>')
        ears = ''.join('<rect class="nf-hw-ear" x="%d" y="4" width="%d" height="106" rx="3"/>' % (at, ear)
                       + ''.join('<circle class="nf-hw-hole" cx="%g" cy="%d" r="4.5"/>' % (at + ear / 2, hole)
                                 for hole in (26, 88)) for at in ((0, ear + w) if ear else ()))
        out.append(('%s<g transform="translate(%d 0)"><rect class="nf-hw-panel" x="1" y="1" width="%d" height="112" '
                    'rx="6"/>%s</g>' % (ears, ear, w - 2, body), w + 2 * ear))
    return out


def conductors(t, m, W, narrow):
    """A few conductors of a board in the corner, and what runs along them, one after another."""
    k = .30 if narrow else .536
    still = ''.join('<path d="M%d 0%s"/>' % way for way in WAYS)
    runs = []
    for i, way in enumerate(WAYS):
        at = .4 + 1.9 * i
        runs.append('<path class="%s" opacity="0" pathLength="1" stroke-dasharray=".12 2" d="M%d 0%s"/>' % ((m.run([
            (0, 'stroke-dashoffset:.12;opacity:0'), (at, 'stroke-dashoffset:.12;opacity:0', 'linear'),
            (at + .1, 'stroke-dashoffset:.06;opacity:1', 'cubic-bezier(.4,0,.5,1)'),
            (at + 1.9, 'stroke-dashoffset:-1;opacity:1'), (at + 2, 'stroke-dashoffset:-1;opacity:0'),
            (TURN, 'stroke-dashoffset:-1;opacity:0')]),) + way))
    return ('<g fill="none" stroke="%s" stroke-width="3" transform="translate(%.1f -3) scale(%g)"><g opacity="%s">%s'
            '<circle cx="1015" cy="122" r="4.5"/></g><g stroke="%s" stroke-linecap="round">%s</g></g>'
            % (t['trace'], W - 1200 * k, k, t['faint'], still, t['gold'], ''.join(runs)))


def said(figures):
    """The picture in words, for who does not see it."""
    return '%s in %s figures, measured on an XGS 136 and an XGS 3300: %s' % (
        figures['version'], COUNT[len(figures['figures'])], '; '.join(f['alt'] for f in figures['figures']))


def year(figures):
    """The year in the picture's notice: the one it was measured in."""
    return re.findall(r'\b20\d\d\b', figures['measured'])[-1]


def digest(figures):
    return hashlib.sha256(json.dumps(figures, sort_keys=True).encode()).hexdigest()[:16]


def picture(figures, form, panels, still=False):
    """One of the picture's four forms; `still` is what light.png is taken of, which gets its notice in a strip."""
    narrow, t, m = form.startswith('narrow-'), THEMES[form.split('-')[-1]], Motion()
    W, M = (430, 20) if narrow else (1200, 48)
    w, version = W - 2 * M, figures['version']
    # the release's number, and when its figures were measured
    pill, top = 9.3 * len(version) + (24 if narrow else 32), 20 if narrow else 30
    out = ['<rect width="%d" height="@H@" fill="url(#bg)"/>' % W, conductors(t, m, W, narrow),
           '<rect x="%d" y="%d" width="%.1f" height="28" rx="14" fill="none" stroke="%s" stroke-width="1.5"/>'
           % (M, top, pill, t['eyebrow']),
           text(M + pill / 2, top + 19.5, version, 15.5, t['eyebrow'], 600, 'middle', True)]
    out.append(text(M, top + 48, figures['measured'], 14, t['sub']) if narrow
               else text(M + pill + 16, top + 19.5, figures['measured'], 15.5, t['sub']))
    size, y = (25, top + 82) if narrow else (37, 108)
    for words in wrapped('%s in %s figures' % (version, COUNT[len(figures['figures'])]), size, w, 700):
        out.append(text(M - 2, y, words, size, t['fg'], 700, extra=' letter-spacing="-.%d"' % (3 if narrow else 6)))
        y += size + 6
    y, size = (y, 15) if narrow else (y - 10, 18)
    for words in wrapped(figures['line'], size, w):
        out.append(text(M, y, words, size, t['sub']))
        y += size + 6.5
    # the two appliances
    y, gap = y + (8 if narrow else -5), 24
    k = (w - gap) / sum(width for _, width in panels)
    at_x, size = M, 13 if narrow else 15.5
    for (drawing, width), box in zip(panels, ('XGS 136', 'XGS 3300')):
        out.append('<g transform="translate(%.1f %.1f) scale(%.4f)">%s</g>' % (at_x, y, k, drawing))
        low = y + 114 * k + size + 8
        out.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s"/>' % (at_x + 6, low - size * .35, t[WHOSE[box]]))
        out.append(text(at_x + 18, low, box, size, t['fg'], 600))
        at_x += width * k + gap
    y += 114 * k + (38 if narrow else 42)
    # the figures
    cols, gap, high = (1, 14, 214) if narrow else (3, 21, 214)
    wide_each = (w - gap * (cols - 1)) / cols
    for i, f in enumerate(figures['figures']):
        x, at_y = M + (wide_each + gap) * (i % cols), y + (high + gap) * (i // cols)
        out.append(rect(x, at_y, wide_each, high, t['card'], 12, ' stroke="%s"' % t['line']))
        out.append(text(x + 18, at_y + 48, f['figure'], 34, t['fg'], 700, extra=' letter-spacing="-.6"'))
        lines = wrapped(f['says'], 14.5, wide_each - 36)
        if len(lines) > 2:
            sys.exit('%s: "%s" takes %d lines, and there is room for two' % (version, f['says'], len(lines)))
        for q, words in enumerate(lines):
            out.append(text(x + 19, at_y + 71 + 19 * q, words, 14.5, t['sub']))
        out += DRAWS[f['kind']](f, t, m, x + 18, at_y + 104, wide_each - 36, .8 + .55 * i)
    y += (high + gap) * math.ceil(len(figures['figures']) / cols) - gap + (26 if narrow else 30)
    # where the figures are from
    size, step = (12.5, 18) if narrow else (14.5, 22)
    out.append(line(M, y, W - M, y, t['line']))
    for words in wrapped(figures['where'], size, w):
        y += step
        out.append(text(M, y, words, size, t['mute']))
    if not still:
        y += step + 4
        out.append(text(W / 2 if narrow else W - M, y, '\u00a9 %s Abdelmonem Awad \u00b7 github.com/AbdelmonemAwad '
                        '\u00b7 CC BY 4.0' % year(figures), 11.5 if narrow else 13.5, t['mute'],
                        anchor='middle' if narrow else 'end'))
    H = math.ceil(y + 18)
    shown = (640, round(H * 640 / W)) if narrow else (W, H)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" '
            'data-figures="%s" aria-label="%s"><style>%s%s%s@media (prefers-reduced-motion:reduce){*{animation:none'
            '!important}}</style><defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" '
            'stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient><clipPath id="round"><rect width="%d" '
            'height="%d" rx="%d"/></clipPath></defs><g clip-path="url(#round)">%s</g></svg>\n'
            % (W, H, *shown, digest(figures), html.escape(said(figures)), letters(), FRONT, ''.join(m.css), *t['bg'],
               W, H, 0 if still else 9 if narrow else 14, ''.join(out).replace('@H@', str(H))))


def read(version):
    """A release's figures, or nothing where it has none."""
    try:
        return json.loads((RELEASES / version / 'figures.json').read_text(encoding='utf-8'))
    except FileNotFoundError:
        return None


def browser():
    """Chrome, Chromium or Edge: BROWSER where it is set, else the first one there is."""
    names = [os.environ.get('BROWSER') or '', 'chromium', 'chromium-browser', 'google-chrome', 'chrome', 'msedge']
    for where in ('PROGRAMFILES', 'PROGRAMFILES(X86)'):
        for name in ('Google/Chrome/Application/chrome.exe', 'Microsoft/Edge/Application/msedge.exe'):
            names.append(os.path.join(os.environ.get(where) or '', *name.split('/')))
    return next((found for found in map(shutil.which, filter(None, names)) if found), None)


def stamped(png, figures):
    """A PNG with the figures' digest in it, as a text of its own before the picture's data."""
    body = b'tEXtFigures\0' + digest(figures).encode()
    at = png.index(b'IDAT') - 4
    return png[:at] + struct.pack('>I', len(body) - 4) + body + struct.pack('>I', zlib.crc32(body)) + png[at:]


def photograph(figures, panels, path):
    """The light picture as a browser shows it at twice its size, nothing moving, with its notice in a strip below."""
    from PIL import Image
    made = picture(figures, 'light', panels, still=True)
    w, h = (int(v) for v in re.search(r' width="(\d+)" height="(\d+)"', made).groups())
    program = browser()
    if not program:
        sys.exit('light.png is not made: no Chrome, Chromium or Edge here (BROWSER names one)')
    with tempfile.TemporaryDirectory() as tmp:
        page, shot = pathlib.Path(tmp, 'picture.html'), pathlib.Path(tmp, 'shot.png')
        page.write_text('<!doctype html><meta charset="utf-8"><style>body{margin:0}svg{display:block}</style>' + made,
                        encoding='utf-8')
        # the window is taller than the picture: some versions count their own bars in
        subprocess.run([program, '--headless', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=2',
                        '--force-prefers-reduced-motion', '--user-data-dir=' + str(pathlib.Path(tmp, 'profile')),
                        '--window-size=%d,%d' % (w, h + 200), '--screenshot=' + str(shot), page.as_uri()],
                       check=True, capture_output=True, timeout=90)
        with Image.open(shot) as seen:
            seen.convert('RGB').crop((0, 0, 2 * w, 2 * h)).save(path)
    subprocess.run([sys.executable, str(ROOT / 'tools' / 'mark-images.py'), '--year', year(figures), str(path)],
                   check=True, capture_output=True)
    path.write_bytes(stamped(path.read_bytes(), figures))


def draw(version):
    figures = read(version)
    if not figures:
        sys.exit('docs/images/releases/%s/figures.json: not there' % version)
    panels, at = fronts(), RELEASES / version
    for form in FORMS:
        (at / (form + '.svg')).write_text(picture(figures, form, panels), encoding='utf-8', newline='\n')
    photograph(figures, panels, at / 'light.png')
    print('docs/images/releases/%s: %s.svg and light.png. Look at each of them.' % (version, '.svg, '.join(FORMS)))


def wrong(version):
    """What is not as it should be with a release's picture, in words; nothing when all is."""
    figures = read(version)
    if not figures:
        return ['it has no figures.json']
    out = []
    if figures.get('version') != version:
        out.append('its figures are those of %s' % figures.get('version'))
    if len(figures['figures']) not in COUNT:
        out.append('it has %d figures: six, or three' % len(figures['figures']))
        return out
    for form in FORMS:
        path = RELEASES / version / (form + '.svg')
        made = path.read_text(encoding='utf-8') if path.exists() else ''
        if not made:
            out.append('%s.svg is not there' % form)
        elif 'data-figures="%s"' % digest(figures) not in made or html.escape(said(figures)) not in made:
            out.append('%s.svg is not drawn from these figures' % form)
    path = RELEASES / version / 'light.png'
    if not path.exists():
        out.append('light.png is not there')
    elif b'tEXtFigures\0' + digest(figures).encode() not in path.read_bytes():
        out.append('light.png is not taken of these figures')
    return out


def released(changelog):
    """The versions of CHANGELOG.md that carry a picture of their own, newest first."""
    out = []
    for version in re.findall(r'^## (\d\S*) - \d{4}-\d\d-\d\d$', changelog, re.M):
        out.append(version)
        if version == SINCE:
            return out
    raise ValueError('CHANGELOG.md has no section %s' % SINCE)


def check():
    found = [(v, w) for v in released((ROOT / 'CHANGELOG.md').read_text(encoding='utf-8')) for w in wrong(v)]
    for version, what in found:
        print('the picture of %s: %s' % (version, what))
    if found:
        print('python3 tools/release-picture.py <version> draws it: RELEASING.md, "The release\'s picture"')
    return 1 if found else 0


def notes(version):
    """The lines that show the picture, dark or light as the reader has it, and the narrow one on a phone."""
    at = '%s/%s' % (RAW, version)
    source = '  <source media="%s(prefers-color-scheme: %s)" srcset="' + at + '/%s.svg">'
    large = '(min-width: 641px) and '
    return '\n'.join(['<picture>', source % (large, 'dark', 'dark'), source % (large, 'light', 'light'),
                      source % ('', 'dark', 'narrow-dark'), source % ('', 'light', 'narrow-light'),
                      '  <img src="%s/light.png" alt="%s" width="100%%">' % (at, html.escape(said(read(version)))),
                      '</picture>'])


def main(argv):
    if argv == ['--check']:
        return check()
    if len(argv) == 2 and argv[0] == '--notes':
        for what in wrong(argv[1]):
            sys.exit('the picture of %s: %s' % (argv[1], what))
        print(notes(argv[1]) + '\n')
        return 0
    if len(argv) == 1 and re.fullmatch(r'\d[\w.-]*', argv[0]):
        draw(argv[0])
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
