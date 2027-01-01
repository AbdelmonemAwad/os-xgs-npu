#!/usr/bin/env python3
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
"""tools/mark-images.py: the project's notice, and a photograph's taker's own (#1178, #1523).

A photograph an appliance's owner took and gives the project carries the taker's notice, not the
project's: --owner and --account name the taker. Checked here, in a temporary folder: --check takes the
project's notice and a taker's as marked, of any year, and neither a file without one nor one whose
licence text is not the notice's; what cannot be meant - one of the two words without the other, a name
EXIF cannot hold, a word the tool does not know, a year to come, a path with no picture in it - ends
the run with nothing marked; and the year is this one, or --year's. With Pillow, where there is one: a
PNG and a JPEG marked with a taker's notice carry it in the file - the PNG's Copyright and Author, the
JPEG's EXIF Copyright and Artist, and nothing of the camera's - and in a strip below the picture, the
picture above it unchanged; a phone's JPEG with a second picture in it stays a JPEG, turned upright; one
marked already is left alone; a WebP keeps every point of the picture. One its taker gave away under CC0 1.0 (--cc0) says that, in the strip and
in the file, and claims no copyright. And tools/images-index.py: what a new model's folder is called.

    python3 tools/test-mark-images.py
"""
import contextlib
import datetime
import importlib.util
import io
import os
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
YEAR = datetime.date.today().year


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), os.path.join(HERE, name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PILLOW = importlib.util.find_spec('PIL') is not None
SAM = ('--owner', 'Sam Taker', '--account', 'samtaker')
GREEN = (40, 120, 60)


class MarkImages(unittest.TestCase):

    def setUp(self):
        self.m = load('mark-images')
        self.dir = tempfile.mkdtemp(prefix='mark-images-')

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def path(self, name, data=None):
        p = os.path.join(self.dir, name)
        if data is not None:
            with open(p, 'wb') as handle:
                handle.write(data)
        return p

    def data(self, p):
        with open(p, 'rb') as handle:
            return handle.read()

    def main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                rc = self.m.main(list(argv))
            except SystemExit as stop:
                rc = stop.code
        return rc, out.getvalue(), err.getvalue()

    def test_the_two_notices(self):
        self.assertEqual(self.m.notice('Abdelmonem Awad', 2026), 'Copyright 2026 Abdelmonem Awad. Licensed CC BY 4.0: '
                                                                 'https://creativecommons.org/licenses/by/4.0/')
        self.assertEqual(self.m.visible('Sam Taker', 'samtaker', 2027),
                         '\u00a9 2027 Sam Taker  \u00b7  github.com/samtaker  \u00b7  CC BY 4.0')

    def test_check_takes_any_takers_notice(self):
        ours = self.path('ours.png', b'\x89PNG\r\n\x1a\n' + self.m.notice(self.m.OWNER, 2026).encode('ascii') + b'\x00rest')
        theirs = [self.path('theirs%d.jpg' % i, b'\xff\xd8\xff' + self.m.notice(name, 2025 + i).encode('ascii') + b'\x00')
                  for i, name in enumerate(('Sam Taker', "Sam O'Taker-Smith Jr.", 's', 'S' * 50))]
        none = self.path('none.png', b'\x89PNG\r\n\x1a\nnothing')
        other = self.path('other.jpg', b'\xff\xd8\xff' + b'Copyright 2026 Sam Taker. All rights reserved\x00')
        self.assertEqual([self.m.marked(p) for p in (ours, *theirs, none, other)], [True] * 5 + [False] * 2)
        rc, out, _ = self.main('--check', ours, *theirs)
        self.assertEqual((rc, out.strip().splitlines()[-1]), (0, 'every image is marked'))
        rc, out, _ = self.main('--check', self.dir)
        self.assertEqual(rc, 1)
        self.assertEqual(sorted(line.rsplit('/', 1)[-1] for line in out.splitlines() if line.startswith('not marked:')),
                         ['none.png', 'other.jpg'])

    def test_what_cannot_be_meant_marks_nothing(self):
        p = self.path('a.png', b'\x89PNG\r\n\x1a\n')
        empty = self.path('phone')
        os.mkdir(empty)
        heic = os.path.join(empty, 'a.heic')
        with open(heic, 'wb') as handle:
            handle.write(b'\x00\x00\x00\x18ftypheic')
        for argv, said in (
                (('--owner', 'Sam Taker', p), 'go together'), (('--account', 'samtaker', p), 'go together'),
                (('--owner', 'S\u00e4m Taker', '--account', 'samtaker', p), 'ASCII'),
                (('--owner', 'S' * 51, '--account', 'samtaker', p), 'at most 50'),
                (('--owner', 'Sam Taker\n', '--account', 'samtaker', p), 'ASCII'),
                (('--owner', '', '--account', 'samtaker', p), 'ASCII'),
                (('--owner', 'Sam Taker', '--account', 'not/an/account', p), 'a GitHub account'),
                (('--owner', 'Sam Taker', '--account', '@samtaker', p), 'without the @'),
                (('--owner', 'Sam Taker', '--account=-samtaker', p), 'a GitHub account'),
                (SAM, 'never the whole of'), ((*SAM, '--check', p), 'marks nothing'),
                (('--check', '--year', '2026', p), 'marks nothing'), (('--check', '--cc0', p), 'marks nothing'),
                (('--cc0', p), 'own word'),
                (('--ovner', 'Sam Taker', '--account', 'samtaker', p), 'unrecognized'), (('--chek', p), 'unrecognized'),
                ((*SAM, '--year', str(YEAR + 1), p), '--year'), ((*SAM, '--year', '1999', p), '--year'),
                ((*SAM, self.path('*.jpg')), 'no PNG, JPEG or WebP there'), ((*SAM, p, self.path('gone.jpg')), 'gone.jpg'),
                ((*SAM, empty), 'no PNG, JPEG or WebP there'), ((*SAM, heic), 'no PNG, JPEG or WebP there')):
            rc, out, err = self.main(*argv)
            self.assertEqual((rc, out), (2, ''), argv)
            self.assertIn(said, err, argv)
        self.assertEqual(self.data(p), b'\x89PNG\r\n\x1a\n', 'nothing written')

    def test_whose_notice_and_of_which_year(self):
        given = []
        self.m.mark = lambda *a: given.append(a[1:])
        p = self.path('a.png', b'\x89PNG\r\n\x1a\n')
        for argv in ((p,), (*SAM, p), ('--owner=Sam Taker', '--account=samtaker', p), (*SAM, '--year', '2025', self.dir),
                     ('--year', '2025', p)):
            rc, _, err = self.main(*argv)
            self.assertEqual(rc, 0, err)
        self.assertEqual(given, [('Abdelmonem Awad', 'AbdelmonemAwad', YEAR), ('Sam Taker', 'samtaker', YEAR),
                                 ('Sam Taker', 'samtaker', YEAR), ('Sam Taker', 'samtaker', 2025),
                                 ('Abdelmonem Awad', 'AbdelmonemAwad', 2025)])

    @unittest.skipUnless(PILLOW, 'no Pillow here')
    def test_a_takers_photograph_marked(self):
        from PIL import Image
        png, jpg = self.path('board.png'), self.path('board.jpg')
        Image.new('RGB', (640, 360), GREEN).save(png, 'PNG')
        camera = Image.Exif()
        camera[0x010F] = 'A phone'      # Make
        camera.get_ifd(0x8825)[1] = 'N'     # the position: its latitude's half of the globe
        Image.new('RGB', (640, 360), GREEN).save(jpg, 'JPEG', quality=95, exif=camera)
        drawn = []
        visible = self.m.visible
        self.m.visible = lambda *a: drawn.append(visible(*a)) or drawn[-1]
        rc, out, err = self.main(*SAM, '--year', '2025', png, jpg)
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.strip().splitlines()[-1], '2 image(s) marked')
        self.assertEqual(drawn, ['\u00a9 2025 Sam Taker  \u00b7  github.com/samtaker  \u00b7  CC BY 4.0'] * 2)
        written = 'Copyright 2025 Sam Taker. Licensed CC BY 4.0: https://creativecommons.org/licenses/by/4.0/'
        with Image.open(png) as im:
            self.assertEqual((im.format, im.text.get('Copyright'), im.text.get('Author')), ('PNG', written, 'Sam Taker'))
            self.strip(im, 640, 360)
        with Image.open(jpg) as im:
            exif = im.getexif()
            self.assertEqual((im.format, exif.get(0x8298), exif.get(0x013B)), ('JPEG', written, 'Sam Taker'))
            self.assertEqual((exif.get(0x010F), dict(exif.get_ifd(0x8825))), (None, {}), "nothing of the camera's")
            self.strip(im, 640, 360)
        for p in (png, jpg):
            self.assertNotIn(b'Abdelmonem Awad', self.data(p), p)
            self.assertTrue(self.m.marked(p))
        before = self.data(png)
        rc, out, _ = self.main(png)
        self.assertEqual((rc, self.data(png)), (0, before), 'marked already: left alone, by either notice')
        self.assertEqual(out.strip().splitlines()[-1], '0 image(s) marked')

    def test_one_given_away(self):
        written = ('Taken in 2025 by Sam Taker. Given away under CC0 1.0: '
                   'https://creativecommons.org/publicdomain/zero/1.0/')
        self.assertEqual(self.m.notice('Sam Taker', 2025, True), written)
        self.assertEqual(self.m.visible('Sam Taker', 'samtaker', 2025, True),
                         'Sam Taker, 2025  \u00b7  github.com/samtaker  \u00b7  CC0 1.0')
        given = self.path('given.jpg', b'\xff\xd8\xff' + written.encode('ascii') + b'\x00')
        half = self.path('half.jpg', b'\xff\xd8\xffTaken in 2025 by Sam Taker\x00')
        self.assertEqual([self.m.marked(p) for p in (given, half)], [True, False])
        self.assertEqual(self.main('--check', given)[0], 0)
        asked = []
        self.m.mark = lambda *a: asked.append(a[1:])
        rc, _, err = self.main(*SAM, '--cc0', '--year', '2025', half)
        self.assertEqual((rc, asked), (0, [('Sam Taker', 'samtaker', 2025, True)]), err)

    @unittest.skipUnless(PILLOW, 'no Pillow here')
    def test_one_given_away_marked(self):
        from PIL import Image
        written = 'Taken in 2025 by Sam Taker. Given away under CC0 1.0: https://creativecommons.org/publicdomain/zero/1.0/'
        png, jpg = self.path('board.png'), self.path('board.jpg')
        Image.new('RGB', (640, 360), GREEN).save(png, 'PNG')
        Image.new('RGB', (640, 360), GREEN).save(jpg, 'JPEG', quality=95)
        rc, _, err = self.main(*SAM, '--cc0', '--year', '2025', png, jpg)
        self.assertEqual(rc, 0, err)
        with Image.open(png) as im:
            self.assertEqual((im.text.get('Copyright'), im.text.get('Author')), (written, 'Sam Taker'))
            self.strip(im, 640, 360)
        with Image.open(jpg) as im:
            self.assertEqual((im.getexif().get(0x8298), im.getexif().get(0x013B)), (written, 'Sam Taker'))
            self.strip(im, 640, 360)
        for p in (png, jpg):
            self.assertNotIn(b'CC BY', self.data(p), p)
            self.assertTrue(self.m.marked(p))

    def strip(self, im, w, h):
        """The picture as it was, h high, and under it a strip with letters on it."""
        rgb = im.convert('RGB')
        self.assertEqual(rgb.size[0], w)
        self.assertGreater(rgb.size[1], h)
        for at in ((2, 2), (w // 2, h // 2), (w - 3, h - 4)):
            self.assertLess(max(abs(a - b) for a, b in zip(rgb.getpixel(at), GREEN)), 8, at)
        dark = sum(self.m.BAND)
        light = sum(1 for x in range(w) for y in range(h, rgb.size[1]) if sum(rgb.getpixel((x, y))) > dark + 200)
        self.assertGreater(light, 100, 'the notice is written in the strip')

    @unittest.skipUnless(PILLOW, 'no Pillow here')
    def test_a_phones_jpeg_with_a_second_picture(self):
        from PIL import Image
        p = self.path('phone.jpg')
        turned = Image.Exif()
        turned[0x0112] = 6      # Orientation: the camera held upright
        Image.new('RGB', (640, 360), GREEN).save(p, 'MPO', save_all=True, exif=turned,
                                                 append_images=[Image.new('RGB', (320, 180), (9, 9, 9))])
        with Image.open(p) as im:
            self.assertEqual(im.format, 'MPO', 'the case this is about')
        rc, _, err = self.main(*SAM, p)
        self.assertEqual(rc, 0, err)
        with Image.open(p) as im:
            self.assertEqual(im.format, 'JPEG')
            self.strip(im, 360, 640)

    @unittest.skipUnless(PILLOW, 'no Pillow here')
    def test_a_page_of_the_web_interface_as_webp(self):
        from PIL import Image
        p = self.path('page.webp')
        page = Image.new('RGB', (640, 360), GREEN)
        for x in range(640):
            page.putpixel((x, x % 360), (x % 256, 255 - x % 256, 90))
        page.save(p, 'WEBP', lossless=True)
        self.assertEqual(self.main('--check', p)[0], 1)
        rc, _, err = self.main('--year', '2025', p)
        self.assertEqual(rc, 0, err)
        with Image.open(p) as im:
            self.assertEqual((im.format, im.getexif().get(0x8298), im.getexif().get(0x013B)),
                             ('WEBP', self.m.notice(self.m.OWNER, 2025), self.m.OWNER))
            self.assertEqual(im.convert('RGB').crop((0, 0, 640, 360)).tobytes(), page.tobytes(), 'every point as it was')
        self.assertEqual(self.main('--check', p)[0], 0)

    def test_the_user_guides_pictures_are_listed_once(self):
        named = load('images-index').named
        base = 'docs/images/manual/updates/'
        for name in ('page.webp', 'page-dark.webp', 'page-phone.webp', 'page-phone-dark.webp', 'ar/page.webp', 'ar/page-phone-dark.webp'):
            self.assertEqual(named(base + name), base + 'page.webp', name)
        for name in ('move-dark.svg', 'move-narrow-light.svg', 'ar/move-narrow-dark.svg'):
            self.assertEqual(named(base + name), base + 'move.svg', name)
        for other in ('docs/images/screens/en/page-dark.webp', 'docs/images/readme/tour-dark.svg'):
            self.assertEqual(named(other), other)

    def test_what_a_new_models_folder_is_called(self):
        folder = load('images-index').folder
        self.assertEqual((folder('hardware/xgs116'), folder('hardware/xgs116w')), ('The XGS 116', 'The XGS 116w'))
        self.assertEqual(folder('hardware/bench'), 'The bench the appliances are measured on')
        self.assertEqual(folder('hardware/other'), '')


if __name__ == '__main__':
    unittest.main()
