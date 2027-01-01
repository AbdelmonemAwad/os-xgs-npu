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
"""Draw the README's banner, its status board and its contributors, each in a dark and a light version.

    python3 tools/readme-art.py

Writes docs/images/readme/{banner,status}-{dark,light}.svg, the status board in a narrow form for a
phone too. The README shows the version that matches the reader's GitHub theme through <picture>. The drawing is the one the author's profile
uses, so the two read as one family.

Every number below is copied from a page in docs/ that carries the measurement and how it was
taken; the comment beside each one says which. Each card's weighted completion is not copied: it is
computed here from its family page's table (WEIGHED), so re-weighing a row is all it takes.

    python3 tools/readme-art.py               write the SVGs into docs/images/readme
    python3 tools/readme-art.py --out DIR     write them into DIR (website/build.py, for npuforge.org)
    python3 tools/readme-art.py --contributors
                                              draw docs/images/readme/contributors{,-narrow}-{dark,light}.svg
                                              from PEOPLE, with each one's GitHub picture inside
    python3 tools/readme-art.py --contributors --of os-frontpanel --out DIR
                                              the same for a plugin's own README: its people alone
    python3 tools/readme-art.py --check       say whether every page that states a completion states
                                              the one its table weighs, whether every contributor in
                                              AUTHORS has a card and the contributors drawings are
                                              the cards', and fail when one is not

The README shows the status board from npuforge.org, which draws it at every build of the site, so
the picture follows the tables without a commit.
"""
import base64
import html
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = README_ART = ROOT / 'docs' / 'images' / 'readme'
DOCS = ROOT / 'docs'

# The page whose table weighs each card's completion.
WEIGHED = {'XGS 3300': 'families/octeon-tx-reference.md', 'XGS 136': 'families/armada.md'}


def weighed(page):
    """A family page's completion: its last table - the one above its last 'Weights sum to N' -
    each row's done (the value left when the struck ones are taken out) times its weight, over N.
    The weights must add up to the N the page says, or the table is not what the page claims."""
    text = (DOCS / page).read_text(encoding='utf-8').replace('\r\n', '\n')
    end = text.rindex('\nWeights sum to ')
    total = int(re.match(r'\nWeights sum to (\d+)', text[end:]).group(1))
    done = weights = 0
    for line in reversed(text[:end].rstrip('\n').split('\n')):
        if not line.startswith('|'):
            break
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if not cells[0].isdigit():
            continue
        pct = int(re.search(r'(\d+)%', re.sub(r'~~.*?~~', '', cells[2])).group(1))
        done += pct * int(cells[3])
        weights += int(cells[3])
    if weights != total:
        sys.exit('%s: the weights add up to %d, and the page says %d' % (page, weights, total))
    return done / total


def tenth(x):
    """A completion as every page shows it since 2026-12-21: one decimal, a half rounded up."""
    return int(x * 10 + 0.5) / 10


def stated(text):
    """The percentage a sentence states once its struck values are taken out, as a number."""
    m = re.search(r'(\d+(?:\.\d+)?)%', re.sub(r'~~.*?~~', '', text))
    return float(m.group(1)) if m else None


def check():
    """Every place a completion is written down, against the table it comes from."""
    bad = []
    for name, page in WEIGHED.items():
        want = tenth(weighed(page))
        text = (DOCS / page).read_text(encoding='utf-8').replace('\r\n', '\n')
        line = text[text.rindex('\nWeights sum to '):].split('\n')[1]
        # what is left of the line once every struck value is out, from its "Weighted:" on
        live = re.sub(r'~~.*?~~', '', line)
        places = [('its "Weighted"', stated(live.split('Weighted:', 1)[-1].split('(')[0]))]
        m = re.search(r'^ +state .*\n +(.*) by the table below', text, re.M)
        if m:
            places.append(('its header', stated(m.group(1))))
        parity = (DOCS / 'families' / 'parity.md').read_text(encoding='utf-8')
        m = re.search(r'((?:~~\*\*[\d.]+%\*\*~~ )*\*\*[\d.]+%\*\*) for the ' + re.escape(name), parity)
        if m:
            places.append(('parity.md', stated(m.group(1))))
        before = (DOCS / 'guide' / 'before-you-install.md').read_text(encoding='utf-8')
        m = re.search(r'\*\*' + re.escape(name) + r': ([\d.]+%)\*\*', before)
        places.append(('guide/before-you-install.md', stated(m.group(1)) if m else 0))
        for where, got in places:
            if got != want:
                bad.append('%s: %s says %g%%, its table weighs %.1f%%' % (page if where.startswith('its') else name, where, got, want))
    bad += check_figures() + check_people()
    for b in bad:
        print(b)
    print('%d place(s) out of step with their tables' % len(bad) if bad else
          'every stated completion is the one its table weighs: ' +
          ', '.join('%s %.1f%%' % (n, tenth(weighed(p))) for n, p in WEIGHED.items()))
    return not bad

# ---------------------------------------------------------------- data ----
STAGES = [  # (label, state)  state: done | now | next
    ('Discovery', 'done'),
    ('Front ports', 'done'),
    ('Offload', 'done'),
    ('Integration', 'done'),             # the work-in-progress notice lifted on 2026-10-18 (#461)
    ('Completing, as updates', 'now'),
]
STAGE_NOTE = '&#8220;The main part is done; what is left arrives as updates.&#8221;'

# ------------------------------------------------------------ features ----
# The FEATURES rows are not written here. Each is read from docs/families/parity.md at every drawing:
# its circle from the marks of the parity rows it stands for, and its words from those rows' cells -
# so a row in that table changed, or a mark moved from ⬜ to ✅, is the board changed, as the weighted
# completion follows the family pages. Written by hand until 2026-10-20, the XGS 136's IPsec row still
# said "no IPv6" the day IPv6 was built and measured (#572).
#
#   (label, parity row)                    one row: the circle from its mark, the words from its cell
#   (label, [(parity row, short), ...])    a group: full when every row is built and run, half when some
#                                          are, empty when none; the words name what is built, what is
#                                          partly, what is not. A row the hardware lacks (➖) is left out.
FEATURES = [
    ('Front ports', 'every front port an interface'),
    ('Receive', 'receive'),
    ('Transmit', 'transmit'),
    ('Flow table', 'a table the board\'s size'),
    ('Flow writes', 'flow writes posted without a wait'),
    ('IPv6 flows', 'IPv6'),
    ('Handed back', 'a connection handed back, revived in place'),
    ('IPsec', [('AES-GCM, both ways', 'GCM'), ('AES-CBC with an HMAC', 'CBC'), ('NAT traversal', 'NAT-T'),
               ('IPv6, outside and inside', 'IPv6'), ('extended sequence numbers', 'ESN')]),
    ('Tunnel flows', 'tunnel connections in the flow table'),
    ('Appliance', [('temperatures in OPNsense', 'sensors'), ('front panel', 'panel'),
                   ('hardware watchdog', 'watchdog'), ('PoE', 'PoE')]),
]
CARD_W = 400       # a card's width, here because the rows are fitted to it
MARKS = {'✅': 'ok', '🟡': 'wip', '⬜': 'no', '❌': 'no', '➖': 'none'}
# What a cell with no words of its own says, by its mark.
SAYS = {'ok': 'built and run', 'wip': 'partly', 'no': 'not built yet', 'none': 'none on this model'}


def parity_table():
    """{feature: [cell for the XGS 3300, cell for the XGS 136]} from parity.md's table, each cell with
    its struck values taken out and its links reduced to their words."""
    rows = {}
    for line in (DOCS / 'families' / 'parity.md').read_text(encoding='utf-8').split('\n'):
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) != 4 or not line.startswith('|'):
            continue
        live = []
        for c in cells[2:]:
            c = re.sub(r'~~.*?~~', '', c)
            live.append(re.sub(r'\s+', ' ', c).strip())
        rows[cells[1]] = live
    return rows


def cell_mark(cell):
    """The mark a cell opens with, once its struck values are out, as ok | wip | no | none."""
    for m, state in MARKS.items():
        if cell.startswith(m):
            return state, cell[len(m):].strip(' -:')
    raise SystemExit('parity.md: a cell without a mark: %r' % cell[:60])


def fits(label, size=12.5):
    """How many characters of the value's monospace fit beside a label on a card. The widths are
    the drawing's, measured on it rendered: the label's 13.5 px semibold about 6.3 px a character
    (6.4 taken), the value's monospace 0.552 of its size, 10 px kept between them."""
    room = (CARD_W - 22) - (48 + len(label) * 6.4 + 10)
    return int(room / (size * 0.552))


def phrase(words, limit):
    """The first thing a cell says, short enough for the card: up to its first link, bracket, dash or
    colon, then cut back clause by clause - at a comma, then before 'from', 'when', 'with', 'since' -
    until it fits. None when nothing does."""
    words = re.split(r'\[| \(|;| - |: ', words)[0].strip(' ,.')
    while words and len(words) > limit:
        if ', ' in words:
            words = words[:words.rindex(', ')]
            continue
        m = re.search(r' (?:from|when|with|since|by|after|until|as) ', words[8:])
        if not m:
            break
        words = words[:8 + m.start()]
    return words if words and len(words) <= limit else None


def feature_rows(column):
    """The FEATURES rows of one card - column 0 the XGS 3300's, 1 the XGS 136's - as the drawing wants
    them: (state, label, value), value in the SVG's entities."""
    table = parity_table()
    out = []
    for label, what in FEATURES:
        limit = fits(label)
        if isinstance(what, str):
            if what not in table:
                raise SystemExit('parity.md has no row %r for the board\'s %s' % (what, label))
            state, words = cell_mark(table[what][column])
            value = phrase(words, limit) or SAYS[state]
            out.append(('no' if state == 'none' else state, label, value))
            continue
        done, part, none = [], [], []
        for row, short in what:
            if row not in table:
                raise SystemExit('parity.md has no row %r for the board\'s %s' % (row, label))
            state, words = cell_mark(table[row][column])
            if state == 'ok':
                done.append(short)
            elif state == 'wip':
                part.append((short, phrase(words.split(',')[0], limit)))   # "read", "outbound only"
            elif state == 'no':
                none.append(short)
        state = 'ok' if not part and not none else ('wip' if done or part else 'no')
        tries = []
        for detailed in (True, False):
            v = ' &#183; '.join(done)
            if part:
                p = ', '.join('%s %s' % (s, w) if detailed and w else '%s partly' % s for s, w in part)
                v = '%s, %s' % (v, p) if v else p
            if none:
                v = '%s, no %s' % (v, ' &#183; '.join(none)) if v else 'not built yet'
            tries.append(v)
        value = next((v for v in tries if len(v.replace('&#183;', '.')) <= limit), tries[-1])
        out.append((state, label, value))
    return [(s, l, v.replace('\'', '&#8217;')) for s, l, v in out]


# ------------------------------------------------------------ measured ----
# The MEASURED rows: the same topics on both cards, as the features are, each figure read from the
# measurement page that carries it - a line at the head of the page,
#
#     <!-- board: <topic> | <appliance> | <the figure, as the board shows it> -->
#
# - and, when more than one page carries a topic for an appliance, the newest page's (by the date in
# its name). A new measurement page with such a line is the board changed; nothing is written here.
# --check holds every figure to its page: each number in it must be in the page's own text. Until
# 2026-10-20 these rows were written here by hand, and the XGS 136's had no IPv6 beside the XGS
# 3300's, though both had been measured.
MEASURED = ['IPv6, flows in hardware', 'IPsec, MTU 9000', '1,024 connections at once']
BOARD = re.compile(r'^<!-- board: (.+?) \| (.+?) \| (.+?) -->$', re.M)


def board_lines():
    """Every board line in docs/measurements: (topic, appliance, figure, page, date)."""
    out = []
    for page in sorted((DOCS / 'measurements').glob('*.md')):
        date = re.search(r'(\d{4}-\d{2}-\d{2})', page.name)
        for topic, who, figure in BOARD.findall(page.read_text(encoding='utf-8')):
            out.append((topic, who, figure, page, date.group(1) if date else '0000-00-00'))
    return out


def measured_rows(name):
    """One card's MEASURED rows: for each topic, the newest page's figure for that appliance."""
    lines = board_lines()
    rows = []
    for topic in MEASURED:
        mine = sorted((l for l in lines if l[0] == topic and l[1] == name), key=lambda l: l[4])
        rows.append(('m', topic, mine[-1][2]) if mine else ('no', topic, 'not measured yet'))
    return rows


def check_figures():
    """Each board line's numbers, in its own page's text (the line itself left out)."""
    bad = []
    for topic, who, figure, page, _ in board_lines():
        text = BOARD.sub('', page.read_text(encoding='utf-8'))
        for n in re.findall(r'\d[\d,.]*\d|\d', figure.replace('&#183;', ' ')):
            if n not in text:
                bad.append('%s: the board line for %s, %s says %s, and the page does not' %
                           (page.name, who, topic, n))
        if len(figure.replace('&#183;', '.')) > fits(topic):
            bad.append('%s: the board line for %s, %s is %d characters, and the card has room for %d' %
                       (page.name, who, topic, len(figure.replace('&#183;', '.')), fits(topic)))
    return bad


CARDS = [
    {
        'name': 'XGS 3300',
        'chip': 'Cavium OCTEON TX &#183; CN83XX',
        'rows': [  # ('section', title) or (state, label, value); state: ok | wip | no | m
            # The same rows, in the same order, on both cards - docs/families/parity.md - so a gap
            # on one shows as a half or an empty circle beside the other's full one.
            ('section', 'FEATURES'),
            ('features', 0),
            ('section', 'MEASURED'),
            ('measured', 'XGS 3300'),
        ],
    },
    {
        'name': 'XGS 136',
        'chip': 'Marvell CN9131 &#183; ARMADA',
        'rows': [
            ('section', 'FEATURES'),
            ('features', 1),
            ('section', 'MEASURED'),
            ('measured', 'XGS 136'),
        ],
    },
]

# Each card's completion, weighed by its family page's table, and its feature rows, read from
# parity.md - neither written here by hand.
for _card in CARDS:
    _card['done'] = tenth(weighed(WEIGHED[_card['name']]))
    _rows = []
    for _r in _card['rows']:
        _rows.extend(feature_rows(_r[1]) if _r[0] == 'features' else
                     measured_rows(_r[1]) if _r[0] == 'measured' else [_r])
    _card['rows'] = _rows

FAMILIES = [  # (family, where it stands, its circle)
    ('OCTEON TX2', 'in the lab, its driver being written', 'wip'),
    ('OCTEON TX2 98XX', 'described only, no hardware yet', 'no'),
    ('TOPAZ &#183; GR', 'no coprocessor, nothing to drive', 'no'),
]

STATS = [
    ('3,186 GiB', 'over TLS on both, not a byte changed'),  # measurements/xgs3300 2,391 + xgs136-soak 795
    ('6,108', 'give-backs revived, none refused'),        # measurements/xgs3300
    ('10 &#183; 19', 'claims withdrawn &#183; dead ends recorded'),  # the-road
]

# --------------------------------------------------------------- theme ----
THEMES = {
    'dark': dict(bg='#0D1117', card='#161B22', line='#30363D', fg='#E6EDF3', sub='#8B949E',
                 kk='#6E7681', acc='#E3B341', ok='#3FB950', wip='#58A6FF', no='#6E7681',
                 track='#21262D', grad='#161B22', dot='#FFFFFF', warn='#F85149', warnbg='#2D1214'),
    'light': dict(bg='#FFFFFF', card='#F6F8FA', line='#D0D7DE', fg='#1F2328', sub='#59636E',
                  kk='#6E7781', acc='#9A6700', ok='#1A7F37', wip='#0969DA', no='#8C959F',
                  track='#EAEEF2', grad='#F6F8FA', dot='#1F2328', warn='#CF222E', warnbg='#FFEBE9'),
}
SANS = 'ui-sans-serif,-apple-system,Segoe UI,Inter,Helvetica,Arial,sans-serif'
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,monospace'

W = 900
ROW, SECTION = 28, 36
CARD_Y = 214
CARD_H = 92 + max(sum(SECTION if r[0] == 'section' else ROW for r in c['rows']) for c in CARDS) + 100
NOTE_Y = CARD_Y + CARD_H + 26
FAM_Y = NOTE_Y + 37
STAT_Y = FAM_Y + 74
H = STAT_Y + 74
# The narrow board: the same parts below one another, 440 units shown 640 wide.
NW, NM = 440, 20
NSTAGE_Y, NSTAGE = 150, 32
NCARD_Y = NSTAGE_Y + NSTAGE * (len(STAGES) - 1) + 62
NNOTE_Y = NCARD_Y + 2 * (CARD_H + 18) + 12
NFAM_Y = NNOTE_Y + 78
NSTAT_Y = NFAM_Y + 62 * len(FAMILIES) + 8
NH = NSTAT_Y + 36 * len(STATS) + 18

NOTE = ('The same features on both cards: a full circle is run on that appliance, a half is built or partial, '
        'an empty one is not built yet.',
        'Every row is in docs/families/parity.md; every figure on a page in docs/measurements, with a photograph '
        'of the run.')


# ------------------------------------------------------------- motion ----
# Once a turn the track runs to the stage the project is at, every row's mark is set again and the bars of
# completion fill. The words and the figures stand still all the while, and a reader whose system asks for
# less motion sees the finished board: it is what the elements are without their classes.
TURN, BACK = 14.0, 0.5   # seconds: a turn, and the time in which what stood there goes back
TRACK, ROWS, FILL = 0.7, 2.3, 4.6   # when the track starts, the first row's mark, the bars


class Motion:
    """The classes a drawing's moving parts wear, and their keyframes."""

    def __init__(self):
        self.names = {}

    def run(self, frames, total=TURN):
        """[(second, css), ...] of one round, as a class."""
        steps = ''.join('%.4g%%{%s}' % (100 * at / total, css) for at, css in frames)
        return self.names.setdefault((steps, total), 'm%d' % len(self.names))

    def again(self, start, at, took, full='transform:none'):
        """An element that goes back to `start` when the turn begins and is itself again from `at` on."""
        ease = ';animation-timing-function:cubic-bezier(.2,.7,.2,1)'
        return self.run([(0, full), (BACK, start), (at, start + ease), (at + took, full), (TURN, full)])

    def style(self):
        rules = ''.join('@keyframes %s{%s}.%s{animation:%s %gs infinite}' % (n, steps, n, n, total)
                        for (steps, total), n in self.names.items())
        return '<style>%s@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>' % rules


def moves(name, x, y, what, extra=''):
    """`what` in a group that wears the class, turned and scaled about (x, y)."""
    return f'<g class="{name}" style="transform-origin:{x:g}px {y:g}px"{extra}>{what}</g>'


def wrapped(words, limit):
    """`words` in lines of at most `limit` characters."""
    lines = ['']
    for w in words.split(' '):
        if len(lines[-1]) + 1 + len(w) > limit:
            lines.append(w)
        else:
            lines[-1] = (lines[-1] + ' ' + w).strip()
    return lines


def text(x, y, s, size, fill, weight=400, anchor='start', mono=False, extra=''):
    fam = MONO if mono else SANS
    return (f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{extra}>{s}</text>')


def state_icon(cx, cy, state, t, m=None, at=0.0):
    """A row's mark; with a Motion, set again at second `at` of each turn."""
    pop = m.again('opacity:.2;transform:scale(.45)', at, 0.35, 'opacity:1;transform:none') if m else ''
    if state == 'ok':
        disc = f'<circle cx="{cx}" cy="{cy}" r="8" fill="{t["ok"]}"/>'
        tick = m.again('stroke-dashoffset:1', at + 0.2, 0.3, 'stroke-dashoffset:0') if m else ''
        return ((moves(pop, cx, cy, disc) if m else disc) +
                f'<path d="M{cx-3.6} {cy+0.2} l2.4 2.5 l4.8 -5" fill="none" stroke="{t["card"]}" '
                f'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"' +
                (f' pathLength="1" stroke-dasharray="1 1.2" class="{tick}"/>' if m else '/>'))
    if state == 'm':
        out = []
        for i, h in enumerate((5, 8.5, 12)):
            b = f'<rect x="{cx - 6 + i * 4.6:.1f}" y="{cy + 6 - h}" width="3" height="{h}" rx="1" fill="{t["acc"]}"/>'
            out.append(moves(m.again('transform:scaleY(.12)', at + 0.12 * i, 0.45), cx, cy + 6, b) if m else b)
        return ''.join(out)
    if state == 'wip':
        mark = (f'<circle cx="{cx}" cy="{cy}" r="7.2" fill="none" stroke="{t["wip"]}" stroke-width="1.6"/>'
                f'<path d="M{cx} {cy-7.2} A7.2 7.2 0 0 1 {cx} {cy+7.2} Z" fill="{t["wip"]}"/>')
    else:
        mark = f'<circle cx="{cx}" cy="{cy}" r="7.2" fill="none" stroke="{t["no"]}" stroke-width="1.6"/>'
    return moves(pop, cx, cy, mark) if m else mark


def chip_tile(x, y, t, m=None):
    """A coprocessor glyph in a rounded tile: the package, its die, three pins a side and a pin-one mark.
    With a Motion, light goes in at one pair of sides and out at the other."""
    size, body, die = 56, 28, 12
    cx, cy = x + size / 2, y + size / 2
    bx, by = cx - body / 2, cy - body / 2
    out = [f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="12" fill="{t["bg"]}" stroke="{t["line"]}"/>']
    for k in (-8, 0, 8):
        out.append(f'<path d="M{cx+k} {by-2} v-5 M{cx+k} {by+body+2} v5 M{bx-2} {cy+k} h-5 M{bx+body+2} {cy+k} h5" '
                   f'stroke="{t["sub"]}" stroke-width="1.6" stroke-linecap="round" fill="none"/>')
    for i, (dx, dy) in enumerate(((1, 0), (0, 1)) if m else ()):
        beat = m.run([(0, 'opacity:0'), (0.7 * i + 0.05, 'opacity:0'), (0.7 * i + 0.35, 'opacity:1'),
                      (0.7 * i + 0.75, 'opacity:0'), (2.0, 'opacity:0')], 2.0)
        far, way = body / 2 + 2, 'h' if dx else 'v'
        pins = ' '.join(f'M{cx + k * dy - dx * far} {cy + k * dx - dy * far} {way}-5 '
                        f'M{cx + k * dy + dx * far} {cy + k * dx + dy * far} {way}5' for k in (-8, 0, 8))
        out.append(f'<path class="{beat}" d="{pins}" stroke="{t["acc"]}" stroke-width="2" stroke-linecap="round" '
                   f'fill="none" opacity="0"/>')
    out.append(f'<rect x="{bx}" y="{by}" width="{body}" height="{body}" rx="5" fill="{t["acc"]}" fill-opacity="0.10" '
               f'stroke="{t["acc"]}" stroke-width="1.8"/>')
    out.append(f'<rect x="{cx-die/2}" y="{cy-die/2}" width="{die}" height="{die}" rx="2.5" fill="{t["acc"]}"/>')
    out.append(f'<circle cx="{bx+5}" cy="{by+5}" r="1.6" fill="{t["acc"]}"/>')
    return ''.join(out)


def card(x, y, c, t, m):
    out = [f'<rect x="{x}" y="{y}" width="{CARD_W}" height="{CARD_H}" rx="12" fill="{t["card"]}" stroke="{t["line"]}"/>',
           chip_tile(x + 22, y + 14, t, m),
           text(x + 92, y + 39, c['name'], 20, t['fg'], 700),
           text(x + 92, y + 59, c['chip'], 12.5, t['sub']),
           f'<line x1="{x+22}" y1="{y+80}" x2="{x+CARD_W-22}" y2="{y+80}" stroke="{t["line"]}"/>']
    ry, at = y + 92, ROWS
    for row in c['rows']:
        if row[0] == 'section':
            ry += SECTION
            out.append(text(x + 22, ry - 9, row[1], 10.5, t['kk'], 700, mono=True, extra=' letter-spacing="1.6"'))
            continue
        state, label, value = row
        ry += ROW
        out.append(state_icon(x + 30, ry - 4, state, t, m, at))
        at += 0.17
        out.append(text(x + 48, ry, label, 13.5, t['fg'], 600))
        out.append(text(x + CARD_W - 22, ry, value, 12.5, t['sub'], anchor='end', mono=True))
    by = y + CARD_H - 52
    out.append(f'<line x1="{x+22}" y1="{by-18}" x2="{x+CARD_W-22}" y2="{by-18}" stroke="{t["line"]}"/>')
    out.append(text(x + 22, by, 'Weighted completion', 12.5, t['sub']))
    bw = CARD_W - 44
    out.append(text(x + CARD_W - 22, by + 1, f'{c["done"]:.1f} %', 17, t['fg'], 700, anchor='end'))
    out.append(f'<rect x="{x+22}" y="{by+12}" width="{bw}" height="9" rx="4.5" fill="{t["track"]}"/>')
    full = f'<rect x="{x + 22}" y="{by + 12}" width="{bw * c["done"] / 100:.1f}" height="9" rx="4.5" fill="{t["ok"]}"/>'
    out.append(moves(m.again('transform:scaleX(.02)', FILL, 1.5), x + 22, by + 12, full))
    return ''.join(out)


def stage_track(t, m, narrow=False):
    """The stages on one line, or below one another in the narrow board."""
    at = [(NM + 12, NSTAGE_Y + NSTAGE * i) for i in range(len(STAGES))] if narrow else \
         [(100 + 175 * i, 132) for i in range(len(STAGES))]
    last = max(i for i, (_, s) in enumerate(STAGES) if s in ('done', 'now'))

    def way(i, colour):
        return (f'<line x1="{at[0][0]}" y1="{at[0][1]}" x2="{at[i][0]}" y2="{at[i][1]}" '
                f'stroke="{colour}" stroke-width="2"/>')

    took = 0.35 * last
    back = 'transform:scale(1,0)' if narrow else 'transform:scale(0,1)'
    out = [way(len(STAGES) - 1, t['line']), moves(m.again(back, TRACK, took), *at[0], way(last, t['ok']))]
    for i, ((x, y), (label, state)) in enumerate(zip(at, STAGES)):
        reached = TRACK + took * (1 - (1 - i / last) ** 0.6) if i <= last else 0
        if state == 'done':
            out.append(f'<circle cx="{x}" cy="{y}" r="8.5" fill="{t["bg"]}"/>')
            out.append(state_icon(x, y, 'ok', dict(t, card=t['bg']), m, reached))
            colour, weight = t['fg'], 500
        elif state == 'now':
            beat = m.run([(0, 'opacity:.55;transform:scale(1)'), (1.6, 'opacity:0;transform:scale(2)'),
                          (2.8, 'opacity:0;transform:scale(2)')], 2.8)
            out.append(moves(beat, x, y, f'<circle cx="{x}" cy="{y}" r="12" fill="none" stroke="{t["acc"]}" '
                             f'stroke-width="1.6"/>', ' opacity="0"'))
            out.append(f'<circle cx="{x}" cy="{y}" r="12" fill="{t["bg"]}" stroke="{t["acc"]}" stroke-width="2"/>'
                       f'<circle cx="{x}" cy="{y}" r="5" fill="{t["acc"]}"/>')
            colour, weight = t['acc'], 700
        else:
            out.append(f'<circle cx="{x}" cy="{y}" r="8" fill="{t["bg"]}" stroke="{t["no"]}" stroke-width="1.6"/>')
            colour, weight = t['sub'], 500
        out.append(text(x + 24, y + 4.5, label, 13.5, colour, weight) if narrow else
                   text(x, y + 30, label, 12.5, colour, weight, anchor='middle'))
    out.append(text(NM, at[-1][1] + 38, STAGE_NOTE, 12.5, t['sub'], extra=' font-style="italic"') if narrow else
               text(W / 2, 190, STAGE_NOTE, 12.5, t['sub'], anchor='middle', extra=' font-style="italic"'))
    return ''.join(out)


def alt_text():
    parts = ['os-xgs-npu status. Stage: discovery, front ports, offload and integration done, the '
             'work-in-progress notice lifted; what is left being completed as updates.']
    for c in CARDS:
        rows = '; '.join(f'{r[1]}: {r[2]}' for r in c['rows'] if r[0] != 'section')
        parts.append(f'{c["name"]}, {c["chip"]}: {rows}; weighted completion {c["done"]:.1f} per cent.')
    parts.append('OCTEON TX2 is in the lab, its driver being written; TX2 98XX described only; TOPAZ and GR '
                 'have no coprocessor.')
    parts.append('; '.join(f'{a} {b}' for a, b in STATS) + '.')
    s = ' '.join(parts)
    for a, b in (('&#183;', 'and'), ('&#8217;', "'"), ('&amp;', 'and'), ('&#8220;', ''), ('&#8221;', '')):
        s = s.replace(a, b)
    return s.replace('"', '')


def family(x, y, w, name, desc, state, t, m):
    """A family without a card of its own; round the one that is being worked on the line moves."""
    worked = state == 'wip'
    walks = m.run([(0, 'stroke-dashoffset:8;animation-timing-function:linear'), (0.9, 'stroke-dashoffset:0')], 0.9)
    return (f'<rect x="{x}" y="{y}" width="{w}" height="52" rx="10" fill="none" stroke="{t["wip" if worked else "line"]}" '
            f'stroke-dasharray="4 4"' + (f' class="{walks}"/>' if worked else '/>') +
            state_icon(x + 22, y + 20, state, t) + text(x + 40, y + 24, name, 13, t['fg'], 600) +
            text(x + 40, y + 42, desc, 11.5, t['sub']))


def status(theme, narrow=False):
    t, m = THEMES[theme], Motion()
    w, h, x = (NW, NH, NM) if narrow else (W, H, 40)
    says = ('WHAT RUNS ON EACH APPLIANCE,', 'AND HOW FAR ALONG IT IS')
    px, py = (x, 92) if narrow else (672, 33)
    out = [f'<rect width="{w}" height="{h}" rx="14" fill="{t["bg"]}"/>',
           f'<rect x="{x}" y="{26 if narrow else 34}" width="3" height="20" rx="1.5" fill="{t["acc"]}"/>',
           text(x + 16, 43 if narrow else 51, 'os-xgs-npu &#8212; where it stands', 20, t['fg'], 700)]
    for i, words in enumerate(says if narrow else (' '.join(says),)):
        out.append(text(x + 16, 63 + 15 * i if narrow else 74, words, 11 if narrow else 11.5, t['kk'], mono=True,
                        extra=' letter-spacing="1.4"'))
    out += [f'<rect x="{px}" y="{py}" width="188" height="28" rx="14" fill="none" stroke="{t["wip"]}" stroke-width="1.4"/>',
            text(px + 94, py + 19, 'BEING COMPLETED', 11.5, t['wip'], 700, anchor='middle', mono=True, extra=' letter-spacing="1.6"'),
            stage_track(t, m, narrow)]
    for i, c in enumerate(CARDS):
        out.append(card(NM, NCARD_Y + i * (CARD_H + 18), c, t, m) if narrow else card(40 + 420 * i, CARD_Y, c, t, m))
    lines = [q for words in NOTE for q in wrapped(words, 72)] if narrow else NOTE
    for i, words in enumerate(lines):
        out.append(text(x, (NNOTE_Y if narrow else NOTE_Y) + (16 if narrow else 17) * i, words, 11.5, t['sub']))
    for i, (name, desc, state) in enumerate(FAMILIES):
        out.append(family(NM, NFAM_Y + 62 * i, NW - 2 * NM, name, desc, state, t, m) if narrow else
                   family(40 + i * 280, FAM_Y, 260, name, desc, state, t, m))
    for i, (big, small) in enumerate(STATS):
        if narrow:
            out.append(text(x, NSTAT_Y + 26 + 36 * i, big, 21, t['acc'], 700) + text(x + 122, NSTAT_Y + 24 + 36 * i, small, 12.5, t['sub']))
        else:
            out.append(text(40 + i * 280, STAT_Y + 26, big, 22, t['acc'], 700) + text(40 + i * 280, STAT_Y + 48, small, 12, t['sub']))
    size = 'width="640" height="%d"' % round(NH * 640 / NW) if narrow else f'width="{W}" height="{H}"'
    return '\n'.join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" {size} role="img" '
                      f'aria-label="{alt_text()}">', m.style()] + out + ['</svg>']) + '\n'


def banner(theme, name='os-xgs-npu', says='Sophos XGS hardware, back as OPNsense firewalls',
           more='FreeBSD drivers &#183; OCTEON TX &amp; ARMADA &#183; flow &amp; IPsec offload &#183; Arabic &amp; RTL'):
    """The README's banner - this repository's, or another's with its name and its line on it
    (website/anniversary.py)."""
    t = THEMES[theme]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 300" width="1200" height="300" role="img" aria-label="{name} - {says}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg']}"/>
      <stop offset="100%" stop-color="{t['grad']}"/>
    </linearGradient>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1.1" fill="{t['dot']}" opacity="0.05"/>
    </pattern>
  </defs>
  <rect width="1200" height="300" rx="14" fill="url(#bg)"/>
  <rect width="1200" height="300" rx="14" fill="url(#dots)"/>
  <g transform="translate(904 46) scale(2)">{chip_tile(0, 0, dict(t, bg=t['card'])).replace('rx="12"', 'rx="16"')}</g>
  <g fill="none" stroke="{t['acc']}" stroke-width="1.5">
    <path d="M960 196 L1060 226 L960 256 L860 226 Z" opacity="0.55"/>
    <path d="M960 214 L1060 244 L960 274 L860 244 Z" opacity="0.25"/>
  </g>
  <rect x="80" y="96" width="4" height="108" rx="2" fill="{t['acc']}"/>
  <text x="108" y="140" font-family="{SANS}" font-size="54" font-weight="700" fill="{t['fg']}" letter-spacing="-1">{name}</text>
  <text x="110" y="182" font-family="{SANS}" font-size="22" font-weight="500" fill="{t['sub']}">{says}</text>
  <text x="110" y="216" font-family="{MONO}" font-size="15" fill="{t['kk']}">{more}</text>
</svg>
'''


# The security notice of the two news posts, website/news/2026-11-07-update-once-signed-releases.md and
# 2026-10-25-update-opnsense-php2shell.md, which carry the links and the detail. Its words were the README's
# caution block's, shortened, until 2026-12-20, when the README stopped showing the drawing and its two
# blocks became one short box that links the two posts.
NOTICE = {
    'title': 'Update once - the releases are signed now',
    'chip': 'SECURITY &#183; SIGNED RELEASES SINCE 0.1.0-alpha.15 &#183; KEY 13ed7f86',
    'lines': [
        ('Since 0.1.0-alpha.15 a release is installed only when its signature verifies with the project&#8217;s key.', 'fg'),
        ('On 0.1.0-alpha.14 or earlier nothing checks a signature: update once, and every update after it is checked.', 'sub'),
        ('XGS &#8250; Updates &#8250; Check for updates &#8250; Update - every appliance, a test one too.', 'fg'),
        ('And OPNsense 26.7.8 or later for PHP2Shell - right after installing a ready-made image too.', 'sub'),
    ],
    'check': 'installed  &#8594;  0.1.0-alpha.15 or later',
    'label': 'update os-xgs-npu once to 0.1.0-alpha.15 or later, whose releases are signed, and OPNsense to 26.7.8 or later',
}
# Until 2026-11-07 the notice was PHP2Shell's alone (2026-10-25): its words are in the site's news post.


def notice(theme):
    t = THEMES[theme]
    n = NOTICE
    h = 300
    lines = ''.join(text(150, 136 + 30 * i, s, 17, t[c]) + '\n  ' for i, (s, c) in enumerate(n['lines']))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {h}" width="1200" height="{h}" role="img" aria-label="{n['title']}: {n['label']}">
  <rect x="1" y="1" width="1198" height="{h - 2}" rx="14" fill="{t['warnbg']}" stroke="{t['warn']}" stroke-width="2"/>
  <rect x="1" y="1" width="10" height="{h - 2}" rx="5" fill="{t['warn']}"/>
  <g transform="translate(52 44)">
    <path d="M36 4 L70 64 L2 64 Z" fill="none" stroke="{t['warn']}" stroke-width="5" stroke-linejoin="round"/>
    <rect x="33" y="24" width="6" height="22" rx="3" fill="{t['warn']}"/>
    <circle cx="36" cy="54" r="3.6" fill="{t['warn']}"/>
  </g>
  {text(150, 74, n['title'], 32, t['fg'], 700, extra=' letter-spacing="-0.5"')}
  {text(152, 102, n['chip'], 14, t['warn'], 600, mono=True)}
  {lines}<rect x="150" y="{h - 52}" width="380" height="34" rx="8" fill="{t['card']}" stroke="{t['line']}"/>
  {text(166, h - 29, n['check'], 15, t['fg'], mono=True)}
</svg>
'''


# -------------------------------------------------------- contributors ----
# Work on hardware not yet supported: one line and the same tags for each person who does it.
NOT_YET = dict(line='Readings, tests, photos and help completing a driver for hardware not yet supported',
               tags=('Readings', 'Tests', 'Photos', 'Driver'))
# One card per person whose work is in the repository or in one of its plugins, in the order of their
# first contribution. 'changes' are their pull requests in main, 'plugins' those in a plugin's main as
# (repository, number), each one named in their entry in AUTHORS; the checks fail when AUTHORS names a
# contributor who has no card here, when a card names a change their entry does not, and when the
# drawings in docs/images/readme are not the ones these cards draw.
# A '{changes}' in a line is the number of its changes, in words.
PEOPLE = [
    dict(login='AbdelmonemAwad', uid=25832699, name='Abdelmonem Awad', role='Developer', since=None,
         line='Drivers, plugins, tools and docs',
         tags=('Code', 'Tests', 'Docs', 'Tools'), changes=()),
    dict(login='Joka07', uid=108748104, name='Joka07', role='Contributor', since='Nov 2026',
         line='XGS\u00a0116 r1 reset guard and its test: first outside contribution',
         tags=('Code', 'Tests', 'Reports'), changes=(1040,)),
    dict(login='killahop', uid=25725842, name='killahop', role='Contributor', since='Nov 2026',
         line='Readings, updates and tests on an XGS\u00a087, under CC BY 4.0',
         tags=('Readings', 'Tests', 'Docs', 'Reports'), changes=(1374,)),
    dict(login='rmamao', uid=342066566, name='rmamao', role='Contributor', since='Nov 2026',
         changes=(), **NOT_YET),
    dict(login='sovking', uid=15155775, name='sovking', role='Contributor', since='Dec 2026',
         line='XGS\u00a0136 and first fibre modules in its cages, measured',
         tags=('Reports', 'Readings', 'Docs'), changes=(1335,)),
    dict(login='jay23606', uid=4602056, name='jay23606', role='Contributor', since='Dec 2026',
         line='{changes} changes with tests: problem reporter, updates, checks',
         tags=('Code', 'Tests'), changes=(1322, 1355, 1384, 1388, 1396, 1410, 1452, 1467)),
    dict(login='Redders03', uid=17726896, name='Redders03', role='Contributor', since='Dec 2026',
         changes=(), **NOT_YET),
    dict(login='FazlyMR', uid=69378798, name='FazlyMR', role='Contributor', since='Dec 2026',
         line='XGS\u00a0136\'s two SPI flash chips, read out and photographed',
         tags=('Readings', 'Photos', 'Docs'), changes=(1523,)),
    dict(login='Beehtrix', uid=26940511, name='Beehtrix', role='Contributor', since='Jan 2027',
         line='Front Panel in Arabic: device paths in their right order, with a test',
         tags=('Code', 'Tests'), changes=(), plugins=(('os-frontpanel', 95),)),
]
WORDS = ('No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten')
# The card's own colours: the page behind the cards and the cards themselves; the rest is THEMES'.
PANEL = {'dark': dict(panel='#161B22', raise_='#1C2128', shade=0.35),
         'light': dict(panel='#F6F8FA', raise_='#FFFFFF', shade=0.07)}
PW, PAD, GAP, COLS = 1200, 46, 20, 3
PCW = (PW - 2 * PAD - (COLS - 1) * GAP) / COLS     # a card's width
PCH = 338                                           # a card's height
GRID_Y = 150
LINE_CHARS = 44   # a card's line at 14.5 px: about 7 px a character, inside the card's 320 px
# On a phone the cards stand below one another, and so do a plugin's one or two in the wide form: the
# picture at the left, the words beside it, every measure of such a card times Z.
PNW, PNPAD = 640, 24
Z_NARROW, Z_WIDE = 1.5, 1.25
# Once a turn a light goes from card to card, round its edge and round its picture. The words stand
# still, and a reader whose system asks for less motion sees the cards without it.
LIT = 2.6   # seconds each card is lit


def people_of(of):
    """The cards of a repository: all of them, or the developer's and those of a plugin's own people."""
    return [p for p in PEOPLE if of == 'os-xgs-npu' or p['role'] == 'Developer' or
            any(repo == of for repo, _ in p.get('plugins', ()))]


def merged(p, of):
    """A card's changes counted in a drawing: every one in os-xgs-npu's, a plugin's own in its."""
    return ((len(p['changes']) if of == 'os-xgs-npu' else 0) +
            sum(1 for repo, _ in p.get('plugins', ()) if of in ('os-xgs-npu', repo)))


def outside(of):
    n = sum(merged(p, of) for p in people_of(of))
    return n, 'outside change%s merged' % ('' if n == 1 else 's')


def whose(of):
    return 'People whose work is in os-xgs-npu and its plugins' if of == 'os-xgs-npu' else 'People whose work is in ' + of


def people_line(p):
    n = len(p['changes'])
    return p['line'].replace('{changes}', WORDS[n] if n < len(WORDS) else str(n))


def people_alt(of='os-xgs-npu'):
    cards = people_of(of)
    parts = ['%s contributors, by first contribution: %d people, %d %s.' % ((of, len(cards)) + outside(of))]
    for p in cards:
        who = p['role'].lower() + (' since ' + p['since'] if p['since'] else '')
        parts.append('%s, %s: %s (%s).' % (p['name'], who, people_line(p).replace('\u00a0', ' '),
                                           ', '.join(p['tags']).lower()))
    return ' '.join(parts).replace('"', '')


def avatar(uid):
    """A contributor's GitHub picture as a data: URI. An SVG shown as an image never fetches the
    pictures it links to, so each one goes inside the drawing."""
    url = 'https://avatars.githubusercontent.com/u/%d?s=216&v=4' % uid
    with urllib.request.urlopen(url, timeout=30) as r:
        data = r.read()
    kinds = {b'\x89PNG': 'png', b'\xff\xd8\xff': 'jpeg', b'GIF8': 'gif', b'RIFF': 'webp'}
    kind = next((k for magic, k in kinds.items() if data.startswith(magic)), None)
    if not kind:
        sys.exit('%s: not a picture this drawing knows' % url)
    return 'data:image/%s;base64,%s' % (kind, base64.b64encode(data).decode('ascii'))


def shade(x, y, w, h, r, pc):
    """A card's shadow: laid in steps, where a blur would be worked out again for every step of the light."""
    return ''.join(f'<rect x="{x - s:.1f}" y="{y - s + 6:.1f}" width="{w + 2 * s:.1f}" height="{h + 2 * s:.1f}" '
                   f'rx="{r + s}" fill="#000000" opacity="{pc["shade"] / 6:.3f}"/>' for s in (11, 8, 5, 2, 0))


def lit(m, i, cards, shape):
    """`shape`, an outline, as the light that goes round it once while it is card i's turn."""
    total, at = LIT * cards, LIT * i
    frames = [(at, 'opacity:0;stroke-dashoffset:0'), (at + 0.3, 'opacity:1'), (at + LIT - 0.4, 'opacity:1'),
              (at + LIT, 'opacity:0;stroke-dashoffset:-100')]
    if i:
        frames.insert(0, (0, 'opacity:0;stroke-dashoffset:0'))
    if i < cards - 1:
        frames.append((total, 'opacity:0;stroke-dashoffset:-100'))
    return shape.replace('/>', f' fill="none" stroke-linecap="round" pathLength="100" stroke-dasharray="24 76" '
                               f'opacity="0" class="{m.run(frames, total)}"/>')


def face(i, p, cx, cy, r, t, pc, pictures, m, cards, k=1.0):
    """A person's picture in its ring, r its radius."""
    acc = t['wip'] if p['role'] == 'Developer' else t['ok']
    return (f'<clipPath id="face{i}"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}"/></clipPath>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 6 * k:.1f}" fill="{acc}"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 3 * k:.1f}" fill="{pc["raise_"]}"/>'
            f'<image href="{pictures[p["uid"]]}" x="{cx - r:.1f}" y="{cy - r:.1f}" width="{2 * r:.1f}" '
            f'height="{2 * r:.1f}" preserveAspectRatio="xMidYMid slice" clip-path="url(#face{i})"/>' +
            lit(m, i, cards, f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 4.5 * k:.1f}" stroke="{t["acc"]}" '
                             f'stroke-width="{3 * k:g}"/>'))


def sheet(i, p, x, y, w, h, t, pc, m, cards):
    """A card before anything is written on it: its shadow, its edge, the bar along its top, its light."""
    acc = t['wip'] if p['role'] == 'Developer' else t['ok']
    edge = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="16"'
    return (f'<clipPath id="card{i}">{edge}/></clipPath>' + shade(x, y, w, h, 16, pc) +
            f'{edge} fill="{pc["raise_"]}" stroke="{t["line"]}"/>'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="6" fill="{acc}" clip-path="url(#card{i})"/>' +
            lit(m, i, cards, f'{edge} stroke="{t["acc"]}" stroke-width="2.4"/>'))


def person(i, p, t, pc, pictures, m, cards):
    """A card of the grid: the picture above, the words centred below it."""
    col, row = i % COLS, i // COLS
    x, y = PAD + col * (PCW + GAP), GRID_Y + row * (PCH + GAP)
    cx, cy = x + PCW / 2, y + 88
    acc = t['wip'] if p['role'] == 'Developer' else t['ok']
    lines = wrapped(people_line(p), LINE_CHARS)
    if len(lines) > 2:
        sys.exit('%s: the card line takes %d lines, and the card has room for 2' % (p['login'], len(lines)))
    pill = len(p['role']) * 6.4 + 24
    since = len(p['since']) * 6.3 if p['since'] else 0
    px = cx - (pill + (10 + since if since else 0)) / 2
    out = [sheet(i, p, x, y, PCW, PCH, t, pc, m, cards),
           face(i, p, cx, cy, 52, t, pc, pictures, m, cards),
           text(f'{cx:.1f}', y + 180, html.escape(p['name']), 21, t['fg'], 700, anchor='middle'),
           f'<rect x="{px:.1f}" y="{y + 197}" width="{pill:.1f}" height="26" rx="13" fill="{acc}"/>',
           text(f'{px + pill / 2:.1f}', y + 214.5, p['role'], 12.5, t['bg'], 600, anchor='middle')]
    if p['since']:
        out.append(text(f'{px + pill + 10:.1f}', y + 214.5, 'since ' + p['since'], 13, t['sub']))
    for k, s in enumerate(lines):
        out.append(text(f'{cx:.1f}', y + 252 + 21 * k, html.escape(s), 14.5, t['fg'], anchor='middle'))
    widths = [len(tag) * 6.6 + 22 for tag in p['tags']]
    tx = cx - (sum(widths) + 6 * (len(widths) - 1)) / 2
    for tag, w in zip(p['tags'], widths):
        out.append(f'<rect x="{tx:.1f}" y="{y + PCH - 42}" width="{w:.1f}" height="24" rx="8" fill="{t["track"]}"/>')
        out.append(text(f'{tx + w / 2:.1f}', y + PCH - 25.5, tag, 12, t['fg'], 600, anchor='middle'))
        tx += w + 6
    return ''.join(out)


def beside_lines(p, w, z):
    return wrapped(people_line(p), int((w - 122 * z) / (7.05 * z)))


def beside_height(p, w, z):
    return (136 + 21 * (len(beside_lines(p, w, z)) - 1)) * z


def beside(i, p, x, y, w, h, z, t, pc, pictures, m, cards):
    """A card with the picture at the left and the words beside it."""
    acc = t['wip'] if p['role'] == 'Developer' else t['ok']
    tx, pill = x + 106 * z, (len(p['role']) * 6.4 + 22) * z
    out = [sheet(i, p, x, y, w, h, t, pc, m, cards),
           face(i, p, x + 54 * z, y + 58 * z, 32 * z, t, pc, pictures, m, cards, z * 0.7),
           text(f'{tx:.1f}', f'{y + 36 * z:.1f}', html.escape(p['name']), f'{20 * z:g}', t['fg'], 700),
           f'<rect x="{tx:.1f}" y="{y + 46 * z:.1f}" width="{pill:.1f}" height="{22 * z:.1f}" rx="{11 * z:.1f}" fill="{acc}"/>',
           text(f'{tx + pill / 2:.1f}', f'{y + 61.3 * z:.1f}', p['role'], f'{12.4 * z:g}', t['bg'], 600, anchor='middle')]
    if p['since']:
        out.append(text(f'{tx + pill + 9 * z:.1f}', f'{y + 61.3 * z:.1f}', 'since ' + p['since'], f'{13 * z:g}', t['sub']))
    lines = beside_lines(p, w, z)
    for k, s in enumerate(lines):
        out.append(text(f'{tx:.1f}', f'{y + (89 + 21 * k) * z:.1f}', html.escape(s), f'{15 * z:g}', t['fg']))
    ty = y + (100 + 21 * (len(lines) - 1)) * z
    for tag in p['tags']:
        tw = (len(tag) * 6.5 + 18) * z
        out.append(f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{tw:.1f}" height="{21 * z:.1f}" rx="{7 * z:.1f}" fill="{t["track"]}"/>')
        out.append(text(f'{tx + tw / 2:.1f}', f'{ty + 14.7 * z:.1f}', tag, f'{11.8 * z:g}', t['fg'], 600, anchor='middle'))
        tx += tw + 6 * z
    return ''.join(out)


def people(theme, pictures, narrow=False, of='os-xgs-npu'):
    t, pc, m, cards = THEMES[theme], PANEL[theme], Motion(), people_of(of)
    w, pad = (PNW, PNPAD) if narrow else (PW, PAD)
    stats = [(str(len(cards)), 'contributors'), (str(outside(of)[0]), outside(of)[1])]
    drawn, tiles = [], []
    if narrow:
        y = 262
        for i, p in enumerate(cards):
            h = beside_height(p, w - 2 * pad, Z_NARROW)
            drawn.append(beside(i, p, pad, y, w - 2 * pad, h, Z_NARROW, t, pc, pictures, m, len(cards)))
            y += h + 18
        foot = y + 26
        for k, s in enumerate((whose(of) + ',', 'by first contribution')):
            tiles.append(text(pad, 104 + 28 * k, s, 21, t['sub']))
        for k, (big, small) in enumerate(stats):
            tw = (w - 2 * pad - 16) / 2
            tx = pad + k * (tw + 16)
            tiles.append(f'<rect x="{tx:.1f}" y="154" width="{tw:.1f}" height="84" rx="14" fill="{pc["raise_"]}" stroke="{t["line"]}"/>')
            tiles.append(text(f'{tx + tw / 2:.1f}', 193, big, 32, t['fg'], 700, anchor='middle'))
            tiles.append(text(f'{tx + tw / 2:.1f}', 222, small, 19, t['sub'], anchor='middle'))
    else:
        if len(cards) <= 2:
            cw = (w - 2 * pad - GAP) / 2
            h = max(beside_height(p, cw, Z_WIDE) for p in cards)
            drawn = [beside(i, p, pad + i * (cw + GAP), GRID_Y, cw, h, Z_WIDE, t, pc, pictures, m, len(cards))
                     for i, p in enumerate(cards)]
            foot = GRID_Y + h + 40
        else:
            drawn = [person(i, p, t, pc, pictures, m, len(cards)) for i, p in enumerate(cards)]
            rows = -(-len(cards) // COLS)
            foot = GRID_Y + rows * PCH + (rows - 1) * GAP + 40
        tiles.append(text(pad, 114, whose(of) + ', by first contribution', 16, t['sub']))
        sx = w - pad
        for big, small in reversed(stats):
            tw = len(small) * 7 + 40
            sx -= tw
            tiles.append(f'<rect x="{sx:.1f}" y="36" width="{tw:.1f}" height="66" rx="14" fill="{pc["raise_"]}" stroke="{t["line"]}"/>')
            tiles.append(text(f'{sx + tw / 2:.1f}', 69, big, 24, t['fg'], 700, anchor='middle'))
            tiles.append(text(f'{sx + tw / 2:.1f}', 90, small, 12.5, t['sub'], anchor='middle'))
            sx -= 14
    h, size = round(foot + (30 if narrow else 34)), 19 if narrow else 13
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'role="img" aria-label="{people_alt(of)}">', m.style(),
           f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="20" fill="{pc["panel"]}" stroke="{t["line"]}"/>',
           text(pad, 68 if narrow else 84, 'Contributors', 38 if narrow else 34, t['fg'], 700, extra=' letter-spacing="-0.5"')]
    out += tiles + drawn
    out.append(text(pad, f'{foot:.0f}', 'What each wrote is in AUTHORS', size, t['sub']))
    if not narrow:
        out.append(text(w - pad, f'{foot:.0f}', 'github.com/AbdelmonemAwad/' + of, size, t['sub'], anchor='end'))
    out.append('</svg>')
    return '\n'.join(out) + '\n'


def people_files(of='os-xgs-npu'):
    """{file name: (theme, narrow)} of a repository's contributors' drawings."""
    return {'contributors%s-%s.svg' % ('-narrow' if narrow else '', theme): (theme, narrow)
            for narrow in (False, True) for theme in THEMES}


def check_people():
    """The cards against AUTHORS, and the drawings in docs/images/readme against the cards."""
    bad = []
    authors = (ROOT / 'AUTHORS').read_text(encoding='utf-8').replace('\r\n', '\n')
    entries = {}
    for e in authors.split('\nContributors\n', 1)[-1].split('\n- ')[1:]:
        m = re.match(r'\S+ \(https://github\.com/([^)/]+)\)', e)
        if m:
            entries[m.group(1)] = e
    cards = {p['login'] for p in PEOPLE}
    for login in entries:
        if login not in cards:
            bad.append('AUTHORS: %s is a contributor, and the contributors drawing has no card for them' % login)
    for p in PEOPLE:
        for n in ['#%d' % n for n in p['changes']] + ['%s#%d' % c for c in p.get('plugins', ())]:
            if not re.search(r'%s\b' % re.escape(n), entries.get(p['login'], '')):
                bad.append('AUTHORS: the card for %s names %s, and their entry does not' % (p['login'], n))
    for name in people_files():
        f = README_ART / name
        if not f.exists() or f'aria-label="{people_alt()}"' not in f.read_text(encoding='utf-8'):
            bad.append('docs/images/readme/%s is not the drawing of the cards in tools/readme-art.py: '
                       'python3 tools/readme-art.py --contributors draws it' % f.name)
    return bad


if __name__ == '__main__':
    if '--check' in sys.argv:
        sys.exit(0 if check() else 1)
    if '--out' in sys.argv:
        OUT = pathlib.Path(sys.argv[sys.argv.index('--out') + 1])
    OUT.mkdir(parents=True, exist_ok=True)
    if '--contributors' in sys.argv:
        of = sys.argv[sys.argv.index('--of') + 1] if '--of' in sys.argv else 'os-xgs-npu'
        pictures = {p['uid']: avatar(p['uid']) for p in people_of(of)}
        for name, (theme, narrow) in people_files(of).items():
            (OUT / name).write_text(people(theme, pictures, narrow, of), encoding='utf-8', newline='\n')
        print(f'wrote {OUT}/contributors{{,-narrow}}-{{dark,light}}.svg: {len(people_of(of))} cards')
        sys.exit(0)
    for theme in THEMES:
        (OUT / f'status-{theme}.svg').write_text(status(theme), encoding='utf-8', newline='\n')
        (OUT / f'status-narrow-{theme}.svg').write_text(status(theme, narrow=True), encoding='utf-8', newline='\n')
        (OUT / f'banner-{theme}.svg').write_text(banner(theme), encoding='utf-8', newline='\n')
        (OUT / f'notice-{theme}.svg').write_text(notice(theme), encoding='utf-8', newline='\n')
    print(f'wrote {OUT}/{{banner,status,status-narrow,notice}}-{{dark,light}}.svg (status {W}x{H}), '
          + ', '.join(f"{c['name']} {c['done']:.1f}%" for c in CARDS))
