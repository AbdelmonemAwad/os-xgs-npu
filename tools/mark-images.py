#!/usr/bin/env python3
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
# SPDX-License-Identifier: BSD-2-Clause
"""Mark the photographs and screenshots with their owner and their licence.

Every PNG, JPEG and WebP under the folders given (docs/images by default) gets a strip added below it -
under the picture, never over it, so a measurement photographed is still exactly what the screen
showed and an appliance's labels and lights are not covered - reading

    © 2026 Abdelmonem Awad  ·  github.com/AbdelmonemAwad  ·  CC BY 4.0

and the same notice inside the file (a PNG text chunk, the EXIF Copyright and Artist of a JPEG and of a
WebP). A JPEG's other EXIF - the camera's, where it was taken - is not kept. A WebP, the user guide's
form for a page of the web interface, is written without loss. An image already marked is left alone,
so this can run after every new photograph, and the check finds one that was not.

    python3 tools/mark-images.py [dir|file ...]          mark what is not marked yet (needs Pillow)
    python3 tools/mark-images.py --owner NAME --account LOGIN dir|file ...
                                                         photographs someone else took: the taker's own
                                                         notice, their name and GitHub account; with
                                                         --cc0, ones they gave away under CC0 1.0
    python3 tools/mark-images.py --check [dir|file ...]  name every image not marked; exit 1 if any
                                                         (reads the files' bytes only, no Pillow)

The year is the one the tool runs in; --year YEAR gives the one the pictures were taken in.

A PHOTOGRAPH IS ITS TAKER'S. One that an appliance's owner took and gives the project carries the taker's
notice, not the project's (2026-11-18, #1178): --owner and --account put the taker's name and GitHub
account in the strip and in the file, under the same licence -

    © 2026 Sam Taker  ·  github.com/samtaker  ·  CC BY 4.0

- and --check takes any such notice for a marked image. The name, which may be the account itself, is
ASCII, for the notice goes into the JPEG's EXIF too, which holds ASCII alone. What --owner is given is
there and holds a PNG or a JPEG, or it is refused: a name mistyped, a *.jpg the shell left as it is, or
a folder of a phone's .heic would otherwise be left unmarked with nothing said.

ONE GIVEN AWAY KEEPS THAT. A taker may give a photograph away altogether, under CC0 1.0. Its strip and
its file then name the taker and that licence, and claim no copyright: --cc0, beside --owner and
--account -

    Sam Taker, 2026  ·  github.com/samtaker  ·  CC0 1.0
"""
import argparse
import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = ['docs/images']
EXT = ('.png', '.jpg', '.jpeg', '.webp')
OWNER = 'Abdelmonem Awad'
ACCOUNT = 'AbdelmonemAwad'
LICENCE = '. Licensed CC BY 4.0: https://creativecommons.org/licenses/by/4.0/'
GIVEN = '. Given away under CC0 1.0: https://creativecommons.org/publicdomain/zero/1.0/'
NAME = r"[A-Za-z0-9](?:[A-Za-z0-9 ._'-]{0,48}[A-Za-z0-9.])?"
LOGIN = r'[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}'
# any owner's notice as notice() writes it - ASCII, as EXIF wants it - which the check looks for in
# either kind of file
ANY_NOTICE = re.compile(('(?:Copyright 20[0-9]{2} ' + NAME + re.escape(LICENCE) +
                         '|Taken in 20[0-9]{2} by ' + NAME + re.escape(GIVEN) + ')').encode('ascii'))


def visible(owner, account, year, given=False):
    who = f'{owner}, {year}' if given else f'\u00a9 {year} {owner}'
    return f'{who}  \u00b7  github.com/{account}  \u00b7  ' + ('CC0 1.0' if given else 'CC BY 4.0')


def notice(owner, year, given=False):
    return f'Taken in {year} by {owner}{GIVEN}' if given else f'Copyright {year} {owner}{LICENCE}'


BAND = (21, 23, 28)
INK = (196, 200, 208)
FONTS = ['C:/Windows/Fonts/segoeui.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
         '/usr/local/share/fonts/dejavu/DejaVuSans.ttf']


def images(dirs):
    for d in dirs:
        d = os.path.join(ROOT, d)
        if os.path.isfile(d):
            if d.lower().endswith(EXT):
                yield d
            continue
        for base, _, files in os.walk(d):
            for f in sorted(files):
                if f.lower().endswith(EXT):
                    yield os.path.join(base, f)


def marked(path):
    with open(path, 'rb') as fh:
        return ANY_NOTICE.search(fh.read()) is not None


def font(size):
    from PIL import ImageFont
    for f in FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)


def mark(path, owner, account, year, given=False):
    from PIL import Image, ImageDraw, ImageOps
    from PIL.PngImagePlugin import PngInfo

    shown, written = visible(owner, account, year, given), notice(owner, year, given)

    src = Image.open(path)
    # MPO is Pillow's name for a JPEG with a second picture in it, as a phone writes one for the bright
    # parts or the depth. The first picture is the photograph; taken for anything but a JPEG, it would
    # be written as a PNG under its .jpg name, and not turned upright.
    jpeg = src.format in ('JPEG', 'MPO')
    im = ImageOps.exif_transpose(src) if jpeg else src.copy()
    w, h = im.size
    band = max(22, round(h * 0.03))
    size = round(band * 0.58)
    f = font(size)
    pad = round(band * 0.5)
    while size > 9 and f.getlength(shown) > w - 2 * pad:
        size -= 1
        f = font(size)
    mode = 'RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB'
    out = Image.new(mode, (w, h + band), BAND + ((255,) if mode == 'RGBA' else ()))
    out.paste(im.convert(mode), (0, 0))
    d = ImageDraw.Draw(out)
    top, bottom = f.getbbox(shown)[1], f.getbbox(shown)[3]
    d.text((pad, h + (band - (bottom - top)) / 2 - top), shown, font=f, fill=INK)
    if jpeg or src.format == 'WEBP':
        exif = Image.Exif()
        exif[0x8298] = written      # Copyright
        exif[0x013B] = owner        # Artist
        how = {'format': 'JPEG', 'quality': 92} if jpeg else {'format': 'WEBP', 'lossless': True, 'quality': 100, 'method': 6}
        out.save(path, exif=exif.tobytes(), **how)
    else:
        info = PngInfo()
        info.add_text('Copyright', written)
        info.add_text('Author', owner)
        out.save(path, 'PNG', pnginfo=info, optimize=True)


def options(argv):
    """The command line read; one that cannot be meant ends the run with exit status 2, nothing marked."""
    this_year = datetime.date.today().year
    ap = argparse.ArgumentParser(
        description='Mark the photographs and screenshots with their owner and their licence.', allow_abbrev=False,
        epilog='mark-images.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)')
    ap.add_argument('paths', nargs='*', metavar='dir|file', help=f'from the tree\'s root; {DEFAULT[0]} when none is given')
    ap.add_argument('--check', action='store_true', help='name every image not marked; exit 1 if any')
    ap.add_argument('--owner', metavar='NAME', help='who took the photographs, when it is not the project')
    ap.add_argument('--account', metavar='LOGIN', help='their GitHub account')
    ap.add_argument('--cc0', action='store_true', help='their taker gave them away under CC0 1.0')
    ap.add_argument('--year', type=int, help='the year the pictures were taken in, when it is not this one')
    a = ap.parse_args(argv)
    if (a.owner is None) != (a.account is None):
        ap.error("--owner and --account go together: the taker's name and GitHub account")
    if a.check and (a.owner is not None or a.year is not None or a.cc0):
        ap.error('--check marks nothing: it takes any owner\'s notice, of any year')
    if a.cc0 and a.owner is None:
        ap.error('--cc0 is the taker\'s own word: with --owner and --account')
    if a.year is not None and not 2000 <= a.year <= this_year:
        ap.error(f'--year: from 2000 to {this_year}')
    if a.owner is not None:
        if not re.fullmatch(NAME, a.owner):
            ap.error("--owner: at most 50 ASCII letters, digits, spaces, dots, hyphens, underscores and '; "
                     'the GitHub account will do for a name that needs more')
        if not re.fullmatch(LOGIN, a.account):
            ap.error('--account: a GitHub account, without the @')
        if not a.paths:
            ap.error('--owner marks what is named, never the whole of ' + DEFAULT[0])
        for p in a.paths:
            if next(images([p]), None) is None:
                ap.error('no PNG, JPEG or WebP there: ' + os.path.join(ROOT, p).replace(os.sep, '/'))
    a.year = a.year or this_year
    return a


def main(argv):
    a = options(argv)
    todo = [p for p in images(a.paths or DEFAULT) if not marked(p)]
    if a.check:
        for p in todo:
            print('not marked:', os.path.relpath(p, ROOT).replace(os.sep, '/'))
        print(f'{len(todo)} image(s) not marked' if todo else 'every image is marked')
        return 1 if todo else 0
    whose = (a.owner or OWNER, a.account or ACCOUNT, a.year) + ((True,) if a.cc0 else ())
    for p in todo:
        mark(p, *whose)
        print('marked', os.path.relpath(p, ROOT).replace(os.sep, '/'))
    print(f'{len(todo)} image(s) marked')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
