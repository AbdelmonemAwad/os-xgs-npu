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
"""When a turn on the switch's bus that a program of the coprocessor's left taken is looked for, and what is asked
for it (scripts/xgs/turns.py, #1534): hours of made-up minutes of a network agent that answers, that fails now and
then and that answers nothing, on both families; and the work itself against stand-ins of the management link, of
the script that puts the switch tool there, and of the log.

    python3 tools/test-turns.py

Regression tests for: #1542
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'turns.py')


class Clock:
    """The host's clock since its boot, for what turns.py asks of the time module."""

    def __init__(self):
        self.now = 90.0
        self.slept = None

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds
        if self.slept:
            self.slept(seconds)


class Case(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('turns', SCRIPT)
        self.turns = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.turns)
        self.dir = tempfile.mkdtemp(prefix='turns-')
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.clock = self.turns.time = Clock()
        self.turns.STATE = os.path.join(self.dir, 'state.json')
        self.turns.LOCK = os.path.join(self.dir, 'lock')
        self.nodes = {}


class Look(Case):
    """fastpath.py's check, minute by minute."""

    def setUp(self):
        super().setUp()
        self.turns.number = self.nodes.get
        self.begun, self.saves = [], 0
        self.minute = 0
        save = self.turns.save

        def counted(kept):
            self.saves += 1
            save(kept)

        class Sub:
            DEVNULL = subprocess.DEVNULL

            @staticmethod
            def Popen(args, **kw):
                self.assertTrue(kw['start_new_session'])
                self.assertEqual(args[:2], [sys.executable, os.path.abspath(SCRIPT)])
                self.begun.append((self.minute, args[2:]))
        self.turns.save = counted
        self.turns.subprocess = Sub

    def octeon(self, minutes, sent, failed):
        """So many minutes, with so many requests sent and failed in each."""
        for _ in range(minutes):
            self.minute += 1
            self.clock.now += 60
            for name, more in (('commands', sent), ('timeouts', failed)):
                node = 'dev.octep.0.nwa.' + name
                self.nodes[node] = self.nodes.get(node, 0) + more
            self.turns.look('octep')

    def armada(self, minutes, silent):
        for _ in range(minutes):
            self.minute += 1
            self.clock.now += 60
            self.nodes['dev.npuep.0.nwa.silent'] = silent
            self.turns.look('npuep')

    def mends(self):
        return [(at, words) for at, words in self.begun if words[0] == 'mend']

    def test_an_agent_that_answers_has_the_turns_looked_at_every_ten_minutes(self):
        """A turn of the PHYs' alone keeps no request of the host's waiting. Written once in those ten minutes, and at
        the first look: when it was, and on the OCTEON TX what the driver had counted."""
        for driver, minutes in (('octep', lambda n: self.octeon(n, 85, 0)), ('npuep', lambda n: self.armada(n, 0))):
            with self.subTest(driver=driver):
                self.setUp()
                minutes(300)
                self.assertEqual(self.begun, [(at, ['look', driver]) for at in range(11, 301, 10)])
                self.assertEqual(self.saves, 1 + 29)

    def test_a_request_that_fails_now_and_then_is_no_silence(self):
        for _ in range(40):
            self.octeon(6, 85, 0)
            self.octeon(1, 60, 3)
            self.octeon(2, 30, 20)
        self.assertEqual(self.mends(), [])

    def test_the_octeon_tx_silence_is_seen_by_its_second_minute(self):
        """The first has the last requests that were answered in it."""
        self.octeon(120, 85, 0)
        self.octeon(1, 40, 25)
        self.assertEqual(self.mends(), [])
        self.octeon(1, 0, 55)
        self.assertEqual(self.mends(), [(122, ['mend', 'octep'])])

    def test_one_that_was_sent_and_not_answered_is_silence_too(self):
        self.octeon(5, 85, 0)
        self.octeon(1, 1, 2)
        self.octeon(1, 1, 2)
        self.assertEqual(self.begun, [(7, ['mend', 'octep'])])

    def test_the_armada_driver_says_it_itself(self):
        self.armada(4, 0)
        self.armada(1, 1)
        self.assertEqual(self.begun, [(5, ['mend', 'npuep'])])

    def test_every_ten_minutes_and_three_times_for_one_silence(self):
        self.armada(400, 1)
        self.assertEqual([at for at, _ in self.begun], [1, 11, 21])
        self.begun, self.minute = [], 0
        self.octeon(400, 0, 50)
        # the first look has nothing to hold it against; and at least ten minutes after the other family's last
        self.assertEqual([at for at, _ in self.mends()], [2, 12, 22])

    def test_a_new_silence_is_looked_at_again_but_not_within_ten_minutes(self):
        self.armada(25, 1)
        self.assertEqual([at for at, _ in self.begun], [1, 11, 21])
        self.armada(1, 0)
        self.armada(60, 1)
        self.assertEqual([at for at, _ in self.mends()], [1, 11, 21, 31, 41, 51])

    def test_the_driver_loaded_again_counts_from_nothing(self):
        """Whether it has by then counted more failures than before, or fewer."""
        for before, after in ((30, 2), (1, 5)):
            with self.subTest(before=before, after=after):
                self.setUp()
                self.octeon(30 - before, 85, 0)
                self.octeon(before, 85, 1)
                for node in self.nodes:
                    self.nodes[node] = 0
                self.octeon(1, 3, after)
                self.octeon(5, 85, 0)
                self.assertEqual(self.mends(), [])

    def test_a_driver_without_the_counters_has_no_silence(self):
        for driver in ('octep', 'npuep'):
            for _ in range(11):
                self.clock.now += 60
                self.turns.look(driver)
        self.assertEqual([words for _, words in self.begun], [['look', 'octep'], ['look', 'npuep']])

    def test_what_it_kept_can_be_anything(self):
        for text in ('', '[]', '{', '\xe4', '{"tries": 1}'):
            with open(self.turns.STATE, 'w', encoding='utf-8') as handle:
                handle.write(text)
            self.begun = []
            self.armada(1, 1)
            self.assertEqual(len(self.begun), 1, text)
        self.turns.STATE = os.path.join(self.dir, 'no', 'such')
        self.armada(1, 1)						# where it cannot be kept it is not forgotten to try
        self.assertEqual(len(self.begun), 2)

    def test_what_is_kept(self):
        self.octeon(1, 85, 0)
        self.octeon(2, 0, 9)
        with open(self.turns.STATE, encoding='ascii') as handle:
            self.assertEqual(json.load(handle), {'looked': 150, 'counted': [18, 85], 'tries': 1, 'at': 210})


@unittest.skipUnless(os.path.exists('/bin/sh') and shutil.which('sh'), 'a POSIX shell')
class Work(Case):
    """What is started for it."""
    LEFT = 'a turn that was left taken, given back: the PHYs'
    NONE = 'no turn is left taken'
    MORE = 'one turn too many, taken away: the PHYs'
    YOUNG = 'the coprocessor started 42 s ago: no turn is given back before 600'
    SILENT = "the coprocessor's network agent answers nothing: "
    BUS = "the switch's bus on the coprocessor: "

    def setUp(self):
        super().setUp()
        self.answered = 0			# the looks at the driver after which the agent answers again
        self.turns.number = self.number
        self.nodes.update({'dev.octep.0.nwa.commands': 100, 'dev.octep.0.nwa.timeouts': 60, 'dev.npuep.0.nwa.silent': 1})
        self.clock.slept = self.passed
        # what the n-th look says, in said.n, and its exit, in exit.n where it is not 0
        self.script('link.sh', 'echo "link $*" >> "{0}/calls"\nn=$(grep -c "^link" "{0}/calls")\n'
                               'cat "{0}/said.$n" 2>/dev/null\nexit "$(cat "{0}/exit.$n" 2>/dev/null || echo 0)"'
                    .format(self.dir))
        self.script('put.sh', 'echo "put $*" >> "%s/calls"\nexit "$(cat "%s/put")"' % ((self.dir,) * 2))
        self.script('logger', 'echo "log $*" >> "%s/calls"' % self.dir)
        self.turns.LINK, self.turns.PUT_TOOL, self.turns.LOGGER = (
            os.path.join(self.dir, name) for name in ('link.sh', 'put.sh', 'logger'))
        self.set(put=0)

    def script(self, name, body):
        with open(os.path.join(self.dir, name), 'w', encoding='ascii', newline='\n') as handle:
            handle.write('#!/bin/sh\n' + body + '\n')
        os.chmod(os.path.join(self.dir, name), 0o755)

    def set(self, **files):
        for name, value in files.items():
            name = name.replace('said', 'said.').replace('exit', 'exit.')
            with open(os.path.join(self.dir, name), 'w', encoding='ascii', newline='\n') as handle:
                handle.write('%s\n' % value)

    def number(self, name):
        return self.nodes.get(name)

    def passed(self, seconds):
        """The driver goes on while the look waits: requests that fail, until the agent answers."""
        self.answered -= 1
        self.nodes['dev.octep.0.nwa.commands'] += 7 if self.answered == 0 else 0
        self.nodes['dev.octep.0.nwa.timeouts'] += 0 if self.answered <= 0 else seconds
        if self.answered == 0:
            self.nodes['dev.npuep.0.nwa.silent'] = 0

    def calls(self):
        try:
            with open(os.path.join(self.dir, 'calls'), encoding='utf-8') as handle:
                return handle.read().splitlines()
        except OSError:
            return []

    ASKED = 'link ssh /persistent/os-xgs-npu/mvsw 0 2 turns mend'
    PUT = 'put --tool'

    @staticmethod
    def logged(text):
        return 'log -t xgs-switch -p daemon.notice ' + text

    def test_given_back_and_it_answers_again(self):
        for driver in ('octep', 'npuep'):
            with self.subTest(driver=driver):
                self.setUp()
                self.answered = 2
                self.set(said1=self.LEFT, said2=self.NONE)
                self.assertEqual(self.turns.work('mend', driver), 0)
                self.assertEqual(self.calls(), [self.ASKED] * 2
                                 + [self.logged(self.SILENT + self.LEFT + '; it answers again')])
                self.assertEqual(self.clock.now, 100)

    def test_the_one_with_that_turn_was_alive(self):
        self.set(said1=self.LEFT, said2=self.MORE + '\n' + self.NONE)
        self.answered = 1
        self.assertEqual(self.turns.work('mend', 'npuep'), 0)
        self.assertEqual(self.calls()[-1], self.logged(self.SILENT + self.LEFT + '; it answers again; ' + self.MORE))

    def test_no_turn_was_left(self):
        for driver in ('octep', 'npuep'):
            with self.subTest(driver=driver):
                self.setUp()
                self.answered = 1000
                self.set(said1=self.NONE)
                self.assertEqual(self.turns.work('mend', driver), 0)
                self.assertEqual(self.calls(), [self.ASKED, self.logged(self.SILENT + self.NONE
                                                                        + '; it still answers nothing')])
                self.assertEqual(self.clock.now, 90 + 40)

    def test_more_than_one(self):
        self.answered = 1
        self.set(said1='a turn that was left taken, given back: an access\n\n' + self.LEFT)
        self.turns.work('mend', 'octep')
        self.assertEqual(self.calls()[-1], self.logged(self.SILENT + 'a turn that was left taken, given back: an access; '
                                                       + self.LEFT + '; it answers again'))

    def test_looked_for_where_nothing_is_wrong(self):
        """Said when there was one, after a second look, forty seconds later. Otherwise nothing is said."""
        for first, second, says in ((self.LEFT, self.NONE, self.LEFT),
                                    (self.LEFT, self.MORE + '\n' + self.NONE, self.LEFT + '; ' + self.MORE),
                                    (self.MORE + '\n' + self.NONE, self.NONE, self.MORE + '; ' + self.NONE)):
            with self.subTest(first):
                self.setUp()
                self.set(said1=first, said2=second)
                self.assertEqual(self.turns.work('look', 'octep'), 0)
                self.assertEqual(self.calls(), [self.ASKED] * 2 + [self.logged(self.BUS + says)])
                self.assertEqual(self.clock.now, 90 + 40)
        for said in (self.NONE, self.YOUNG):
            with self.subTest(said):
                self.setUp()
                self.set(said1=said)
                self.assertEqual(self.turns.work('look', 'npuep'), 0)
                self.assertEqual((self.calls(), self.clock.now), ([self.ASKED], 90))

    def test_the_tool_is_put_there_where_it_is_missing_or_an_older_one(self):
        """The releases up to 0.2.0-alpha.5 have one that answers with how it is used, and exits 1."""
        for said, code in (('', 127), ('', 126), ('usage: mvsw <bus> <smi> <command>\n  id', 1)):
            with self.subTest(said=said, code=code):
                self.setUp()
                self.set(said1=said, exit1=code, said2=self.NONE)
                self.assertEqual(self.turns.work('look', 'npuep'), 0)
                self.assertEqual(self.calls(), [self.ASKED, self.PUT, self.ASKED])
                self.setUp()
                self.set(said1=said, exit1=code, said2=said, exit2=code, said3=self.NONE)
                self.assertEqual(self.turns.work('look', 'npuep'), 1)
                self.assertEqual(self.calls(), [self.ASKED, self.PUT, self.ASKED])
        for put in (1, 3):		# it did not get there; it is there and has nobody to take turns with
            self.setUp()
            self.set(exit1=127, put=put)
            self.assertEqual(self.turns.work('mend', 'octep'), 1)
            self.assertEqual(self.calls(), [self.ASKED, self.PUT])

    def test_nothing_is_put_on_a_coprocessor_that_does_not_answer(self):
        """Without the management link that script would go by the coprocessor's console."""
        for code in (255, 1, 0):
            for kind in ('mend', 'look'):
                with self.subTest(code=code, kind=kind):
                    self.setUp()
                    self.set(exit1=code)
                    self.assertEqual(self.turns.work(kind, 'octep'), 1)
                    self.assertEqual(self.calls(), [self.ASKED])

    def test_one_at_a_time(self):
        if self.turns.fcntl is None:
            self.skipTest('no fcntl here')
        other = os.open(self.turns.LOCK, os.O_CREAT | os.O_RDWR, 0o600)
        self.addCleanup(os.close, other)
        self.turns.fcntl.flock(other, self.turns.fcntl.LOCK_EX)
        self.assertEqual(self.turns.work('mend', 'octep'), 1)
        self.assertEqual(self.calls(), [])

    def test_a_link_that_hangs_is_not_waited_for(self):
        self.script('link.sh', 'exec sleep 30')
        self.assertEqual(self.turns.ask(['/bin/sh', self.turns.LINK, 'ssh', 'x'], 0.5), (None, []))
        ask = self.turns.ask
        self.turns.ask = lambda command, seconds: ask(command, 0.5)
        self.assertEqual(self.turns.work('look', 'octep'), 1)
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.turns.ask([os.path.join(self.dir, 'no-such')], 5), (None, []))

    def test_the_driver_is_read_as_sysctl_prints_it(self):
        spec = importlib.util.spec_from_file_location('turns', SCRIPT)
        turns = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(turns)
        self.script('sysctl', 'case "$1 $2" in "-n a") echo 17 ;; "-n b") echo off ;; *) exit 1 ;; esac')
        turns.SYSCTL = os.path.join(self.dir, 'sysctl')
        self.assertEqual([turns.number(name) for name in 'abc'], [17, None, None])
        turns.SYSCTL = os.path.join(self.dir, 'no-such')
        self.assertIsNone(turns.number('a'))

    def test_other_words_are_refused(self):
        for words in ([], ['mend'], ['mend', 'em0'], ['give', 'octep'], ['look', 'octep', 'npuep']):
            done = subprocess.run([sys.executable, '-B', SCRIPT] + words, capture_output=True, text=True, timeout=60)
            self.assertEqual((done.returncode, done.stdout), (64, ''))
            self.assertIn('usage: turns.py mend|look', done.stderr)

    def test_it_is_installed_and_taken_away_again(self):
        for script in ('install.sh', 'uninstall.sh'):
            with open(os.path.join(HERE, '..', 'install', script), encoding='utf-8') as handle:
                self.assertIn('opnsense/scripts/xgs/turns.py', handle.read())


if __name__ == '__main__':
    unittest.main(verbosity=2)
