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
"""The coprocessor's platform database, read over a console that loses a stretch of it
(src/opnsense/scripts/octep/npu-platform.sh, #1575), without an appliance.

npu-run.sh is made up: it runs what the script asks for in a shell of its own, as the coprocessor does,
with an xgs-platform that prints a database made up here, and then loses from each answer what the test
says. So the command itself is tried too - its sort, and the sum behind it.

    python3 tools/test-npu-platform.py"""
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'octep', 'npu-platform.sh')

# In the coprocessor's own order, which is not a sorted one; with a line that is not the database's.
DATABASE = ['npu0.board=made-up', 'npu0.eth9.mac=02:00:00:00:00:09', 'npu0.eth10.mac=02:00:00:00:00:10']
for eth, name in ((10, 'F1'), (11, 'F2'), (12, 'A4'), (13, 'A3'), (14, 'A2'), (15, 'A1')):
    DATABASE += ['npu0.eth%d.mac=02:00:00:00:00:%02d' % (eth, eth), 'npu0.eth%d.lifport=%d' % (eth, eth),
                 'npu0.eth%d.init_speed=10G' % eth, 'npu0.phy%d.label=%s' % (eth, name),
                 'npu0.phy%d.eth=%d' % (eth, eth), 'npu0.phy%d.pin.los=gpio:0:%d' % (eth, 40 + eth)]
WHOLE = sorted(set(DATABASE), key=lambda line: line.encode())

NPU_RUN = r"""#!/bin/sh
# the seconds, and the command for the coprocessor
n=$(($(cat "$DIR/asked" 2>/dev/null || echo 0) + 1)); echo "$n" > "$DIR/asked"
[ -e "$DIR/lose.$n" ] || [ ! -e "$DIR/refuse" ] || { echo "no answer" >&2; exit 75; }
PATH="$DIR/bin:$PATH" sh -c "$2" > "$DIR/said"
if [ -s "$DIR/lose.$n" ]; then
    python3 - "$DIR/said" "$DIR/lose.$n" <<'X'
import sys
text = open(sys.argv[1]).read()
for line in open(sys.argv[2]).read().splitlines():
    start, end = line.split(' -> ')
    a = text.index(start)
    text = text[:a] + text[text.index(end, a):]
sys.stdout.write(text)
X
else
    cat "$DIR/said"
fi
"""


@unittest.skipUnless(shutil.which('cksum') and os.name == 'posix', 'a POSIX machine with cksum is needed')
class Platform(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name
        os.makedirs(os.path.join(self.dir, 'bin'))
        os.makedirs(os.path.join(self.dir, 'db'))
        self.out = os.path.join(self.dir, 'db', 'npu-platform.txt')
        self.put('bin/xgs-platform', '#!/bin/sh\ncat <<X\nversion 1\n%s\nX\n' % '\n'.join(DATABASE))
        self.put('npu-run.sh', NPU_RUN)
        with open(SCRIPT, encoding='utf-8') as f:
            text = f.read()
        run = '/usr/local/opnsense/scripts/xgs/npu-run.sh'
        self.assertEqual(text.count(run), 1)
        self.put('npu-platform.sh', text.replace(run, os.path.join(self.dir, 'npu-run.sh')))

    def put(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        os.chmod(path, 0o755)

    def read(self, *losses, refuse=False):
        """The script run with each reading losing what stands at its place: pairs "from -> up to". What it
        said on both outputs, its exit, and the lines it kept."""
        for n, loss in enumerate(losses, 1):
            self.put('lose.%d' % n, ''.join('%s -> %s\n' % pair for pair in loss))
        if refuse:
            self.put('refuse', '')
        p = subprocess.run(['sh', os.path.join(self.dir, 'npu-platform.sh'), self.out], capture_output=True,
                           text=True, env=dict(os.environ, DIR=self.dir, NPU_PLATFORM_PAUSE='0'))
        self.assertEqual(os.listdir(os.path.join(self.dir, 'db')), ['npu-platform.txt'] if p.returncode == 0 else [],
                         'nothing of the readings stays behind')
        kept = []
        if p.returncode == 0:
            with open(self.out, encoding='utf-8') as f:
                kept = f.read().splitlines()
        return p, kept

    def asked(self):
        with open(os.path.join(self.dir, 'asked'), encoding='utf-8') as f:
            return int(f.read())

    def again(self, *losses, refuse=False):
        """The next start: the script run once more, with what the one before left. What read() gives, how often it
        asked, and the lines of the last answer as the coprocessor sent it."""
        for name in os.listdir(self.dir):
            if name == 'asked' or name.startswith('lose.'):
                os.unlink(os.path.join(self.dir, name))
        p, kept = self.read(*losses, refuse=refuse)
        with open(os.path.join(self.dir, 'said'), encoding='utf-8') as f:
            return p, kept, self.asked(), f.read().splitlines()

    # a stretch that takes the end of one line, whole lines and the beginning of another, as it was lost
    A3 = ('0.eth13.lifport=13', 'eth14.init')

    def test_a_whole_reading_is_taken_at_once(self):
        p, kept = self.read([])
        self.assertEqual(kept, WHOLE)
        self.assertEqual((self.asked(), p.stderr), (1, ''))
        self.assertIn('%d keys' % len(WHOLE), p.stdout)

    def test_a_reading_with_a_gap_is_asked_again(self):
        p, kept = self.read([self.A3], [])
        self.assertEqual(kept, WHOLE)
        self.assertEqual(self.asked(), 2)
        self.assertIn('is not whole; asked again', p.stderr)

    def test_gaps_at_different_places_are_filled_from_each_other(self):
        """Three readings, none whole: what two of them have is all of it, and its sum says so."""
        p, kept = self.read([self.A3], [('phy10.label', 'phy10.pin')], [('board', 'eth10.init')])
        self.assertEqual(kept, WHOLE)
        self.assertEqual(self.asked(), 3)
        self.assertIn('joined from 3 readings', p.stdout)

    def test_what_an_earlier_start_left_is_asked_for_by_its_sum(self):
        self.read([])
        before = os.stat(self.out)
        p, kept, asked, said = self.again([])
        self.assertEqual((kept, asked, p.stderr), (WHOLE, 1, ''))
        self.assertEqual(len(said), 1, 'the sum comes, and no line of the database')
        self.assertIn('as an earlier start left them', p.stdout)
        after = os.stat(self.out)
        self.assertEqual((after.st_ino, after.st_mtime_ns), (before.st_ino, before.st_mtime_ns))

    def test_a_sum_that_did_not_arrive_is_asked_for_again(self):
        self.read([])
        size = sum(len(line) + 1 for line in WHOLE)
        p, kept, asked, said = self.again([(' %d' % size, '\n')], [])
        self.assertEqual((kept, asked, len(said)), (WHOLE, 2, 1))

    def test_another_module_brings_its_own_lines(self):
        self.read([])
        other = [line.replace('=A3', '=B3') for line in DATABASE]
        self.put('bin/xgs-platform', '#!/bin/sh\ncat <<X\n%s\nX\n' % '\n'.join(other))
        p, kept, asked, said = self.again([])
        self.assertEqual((kept, asked), (sorted(set(other), key=lambda line: line.encode()), 1))
        self.assertIn('npu0.phy13.label=B3', kept)

    def test_what_was_left_and_was_not_whole_is_read_anew(self):
        """As the releases before this one have left it on an appliance."""
        self.put('db/npu-platform.txt', '\n'.join(line for line in WHOLE if 'phy13' not in line) + '\n')
        p, kept = self.read([])
        self.assertEqual((kept, self.asked()), (WHOLE, 1))

    def test_a_cut_sum_is_not_a_sum(self):
        """The gap may fall in the sum itself: a later reading brings it."""
        size = sum(len(line) + 1 for line in WHOLE)
        p, kept = self.read([(' %d' % size, '\n')], [])
        self.assertEqual(kept, WHOLE)
        self.assertEqual(self.asked(), 2)

    def test_a_coprocessor_without_cksum(self):
        """No sum comes: a reading is taken when the one before it was the same."""
        self.put('bin/cksum', '#!/bin/sh\necho "sh: cksum: not found" >&2\nexit 127\n')
        p, kept = self.read([self.A3], [], [])
        self.assertEqual(kept, WHOLE)
        self.assertEqual(self.asked(), 3)
        self.assertIn('twice the same', p.stdout)
        # and at the next start one reading is enough, where it is what is there already
        p, kept, asked, said = self.again([])
        self.assertEqual((kept, asked), (WHOLE, 1))
        p, kept, asked, said = self.again([self.A3], [])
        self.assertEqual((kept, asked), (WHOLE, 2))

    def test_nothing_whole_takes_the_longest_and_says_so(self):
        same = ('board', 'eth10.init')
        p, kept = self.read([same], [same, self.A3], [same], [same], [same])
        self.assertEqual(self.asked(), 5)
        self.assertEqual(p.returncode, 0)
        self.assertIn('none of 5 readings was whole', p.stderr)
        self.assertIn('npu0.phy13.label=A3', kept)
        self.assertIn('npu0.eth13.lifport=13', kept)

    def test_no_answer_writes_nothing(self):
        p, kept = self.read(refuse=True)
        self.assertEqual((p.returncode, self.asked(), kept), (1, 5, []))
        self.assertIn('did not answer in 5 tries', p.stderr)

    def test_one_answer_late(self):
        """The console is another reader's at first: the one answer that comes, whole, is enough."""
        self.put('lose.3', '')
        p, kept = self.read(refuse=True)
        self.assertEqual((kept, self.asked()), (WHOLE, 3))


if __name__ == '__main__':
    unittest.main(verbosity=2)
