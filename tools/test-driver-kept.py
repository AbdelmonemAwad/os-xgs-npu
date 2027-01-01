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
"""The driver that last worked, kept, and put back when a new one does not work (scripts/octep/driver-kept.sh).

The script itself runs, on files of a temporary folder: a module is a few bytes here, sha256 and uname are
stand-ins, and a boot is what the boot hooks ask of it, "start" and then what became of that start.

    python3 tools/test-driver-kept.py"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'octep', 'driver-kept.sh')
sys.path.insert(0, os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs'))
import bootscreen  # noqa: E402
KERNEL = 'FreeBSD 15.1-RELEASE-p3 stable/26.7 SMP'
NEXT = 'FreeBSD 15.1-RELEASE-p4 stable/26.7 SMP'
OLD, NEW, THIRD = b'the driver of the release before', b'the driver of this release', b'the driver of the release after'


class Kept(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='driver-kept-')
        self.addCleanup(shutil.rmtree, self.dir)
        self.module = self.at('npuep.ko')
        self.stand_in('uname', 'echo "%s"' % KERNEL)
        self.stand_in('sha', 'sha256sum ${2+"$2"} 2>/dev/null | cut -d" " -f1')     # of a file, or of what it is given
        self.stand_in('stat', 'stat -c %Y "$3"')                                    # stat -f %m
        self.stand_in('dmesg', 'cat "%s" 2>/dev/null' % self.at('messages'))
        self.env = dict(os.environ, DB=self.at('db'), RUN=self.at('run.driver'), UNAME=self.at('uname'),
                        SHA='/bin/sh ' + self.at('sha'), FSYNC='true', STAT='/bin/sh ' + self.at('stat'),
                        SOURCES=self.at('share'), DMESG='/bin/sh ' + self.at('dmesg'), CRASH=self.at('crash'))

    def at(self, name):
        return os.path.join(self.dir, name)

    def stand_in(self, name, text):
        with open(self.at(name), 'w', encoding='utf-8', newline='\n') as handle:
            handle.write('#!/bin/sh\n%s\n' % text)
        os.chmod(self.at(name), 0o755)

    def install(self, what, kernel=KERNEL):
        """As kernel-follow.sh leaves it: the module and its stamp."""
        self.write(self.module, what)
        self.write(self.module + '.kernel', (kernel + '\n').encode())

    @staticmethod
    def write(path, what):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + '.tmp', 'wb') as handle:
            handle.write(what)
        os.replace(path + '.tmp', path)

    def read(self, name=''):
        try:
            with open(self.module + name, 'rb') as handle:
                return handle.read()
        except FileNotFoundError:
            return None

    def note(self, name):
        try:
            with open(self.at('db/' + name), encoding='utf-8') as handle:
                return dict(line.rstrip('\n').split('=', 1) for line in handle)
        except FileNotFoundError:
            return None

    def ask(self, *words, rc=0, **more):
        done = subprocess.run(['/bin/sh', SCRIPT] + list(words), env=dict(self.env, **more), text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20)
        self.assertEqual(done.returncode, rc, done.stdout)
        return done.stdout

    def boot(self, *after):
        """One start of the driver that is there, and what became of it: 'worked', 'through' or nothing."""
        said = self.ask('start', self.module)
        for word in after:
            said += self.ask(word)
        return said

    def worked_with(self, what):
        self.install(what)
        self.boot('worked')
        self.assertEqual(self.read('.kept'), what)

    def leftovers(self):
        return sorted(n for n in os.listdir(self.dir) if n.startswith('npuep.ko') and
                      n not in ('npuep.ko', 'npuep.ko.kernel', 'npuep.ko.kept', 'npuep.ko.kept.kernel'))

    # ------------------------------------------------------------------ keeping

    def test_a_driver_that_works_is_kept_with_its_stamp(self):
        self.install(OLD)
        self.assertIn('is kept as', self.boot('worked'))
        self.assertEqual(self.read('.kept'), OLD)
        self.assertEqual(self.read('.kept.kernel'), (KERNEL + '\n').encode())
        self.assertIsNone(self.note('driver-trial'))
        self.assertEqual(self.boot('worked'), '')           # and at the next boot there is nothing to say

    def test_one_that_was_written_over_since_the_boot_is_not(self):
        self.worked_with(OLD)
        self.boot()
        self.install(NEW)                                   # an update; what runs is still the one before
        self.assertEqual(self.ask('worked'), '')
        self.assertEqual(self.read('.kept'), OLD)

    def test_nor_is_anything_said_of_it_where_none_was_kept_before(self):
        self.install(OLD)
        self.boot()
        self.install(NEW)
        self.assertEqual(self.ask('worked'), '')
        self.assertIsNone(self.read('.kept'))

    def test_nor_one_built_for_the_next_kernel(self):
        self.install(OLD, NEXT)
        self.boot('worked')
        self.assertIsNone(self.read('.kept'))

    def test_nor_is_one_built_for_the_next_kernel_given_away(self):
        self.worked_with(OLD)
        self.install(NEW, NEXT)
        for _ in range(6):
            self.boot()
        self.ask('dark', self.module, rc=1)
        self.assertEqual(self.read(), NEW)
        self.assertIsNone(self.note('driver-back'))         # nor was it, and taken back

    def test_a_copy_that_has_no_stamp_gets_it(self):
        self.worked_with(OLD)
        os.unlink(self.module + '.kept.kernel')             # the power went between the two
        self.boot('worked')
        self.assertEqual(self.read('.kept.kernel'), (KERNEL + '\n').encode())

    # ------------------------------------------------------------------ going back

    def test_two_starts_that_did_not_get_through_and_the_kept_one_is_back(self):
        self.worked_with(OLD)
        self.install(NEW)
        self.assertEqual(self.boot(), '')
        self.assertEqual(self.boot(), '')
        self.assertEqual(self.read(), NEW)
        self.assertIn('the last 2 starts of the driver ended in a panic', self.boot())
        self.assertEqual(self.read(), OLD)
        self.assertEqual(self.read('.out'), NEW)
        self.assertEqual(self.read('.kernel'), (KERNEL + '\n').encode())
        back = self.note('driver-back')
        self.assertEqual(back['module'], self.module)
        self.assertNotEqual(back['out'], back['kept'])
        self.assertTrue(back['why'] and back['at'].isdigit())
        self.assertEqual(self.note('driver-trial')['driver'], back['kept'])

    def test_an_orderly_stop_with_a_port_working_begins_the_count_anew(self):
        self.worked_with(OLD)
        self.install(NEW)
        for _ in range(5):
            self.boot('through')
        self.boot()
        self.boot('through')
        self.boot()
        self.assertEqual(self.read(), NEW)

    def test_with_none_kept_there_is_nothing_to_go_back_to(self):
        self.install(NEW)
        for _ in range(6):
            self.assertEqual(self.boot(), '')
        self.assertEqual(self.read(), NEW)
        self.assertEqual(self.leftovers(), [])

    def test_nor_to_one_kept_for_another_kernel(self):
        self.worked_with(OLD)
        self.stand_in('uname', 'echo "%s"' % NEXT)
        self.install(NEW, NEXT)
        for _ in range(6):
            self.boot()
        self.ask('refused', self.module, rc=1)
        self.ask('dark', self.module, rc=1)
        self.assertEqual(self.read(), NEW)
        self.assertIsNone(self.note('driver-back'))

    def test_a_driver_the_kernel_refuses_is_replaced_at_once(self):
        self.worked_with(OLD)
        self.install(NEW)
        self.boot()
        self.assertIn('the kernel did not take the driver', self.ask('refused', self.module))
        self.assertEqual(self.read(), OLD)
        self.ask('worked')
        self.assertEqual(self.read('.kept'), OLD)
        self.assertEqual(self.boot('worked'), '')
        self.assertEqual(self.read(), OLD)

    def test_and_the_kept_one_refused_is_not_replaced_by_itself(self):
        self.worked_with(OLD)
        self.ask('refused', self.module, rc=1)
        self.ask('dark', self.module, rc=1)
        self.assertEqual(self.leftovers(), [])

    def test_ports_that_stay_dark_with_a_new_driver(self):
        self.worked_with(OLD)
        self.install(NEW)
        self.boot()
        self.assertIn('no front port has worked with the driver', self.ask('dark', self.module))
        self.assertEqual(self.read(), OLD)
        self.assertEqual(self.note('driver-trial'), {'driver': self.sum(OLD), 'starts': '1'})   # its own first start

    def test_put_in_before_a_restart_the_kept_one_has_both_its_starts(self):
        """Asked by fastpath.py: the boot goes on with the new one until the restart, so nothing that is said of the
        driver meanwhile is said of the kept one."""
        self.worked_with(OLD)
        self.install(NEW)
        self.boot()
        self.assertIn('no front port has worked with the driver', self.ask('dark', self.module, 'next'))
        self.assertEqual((self.read(), self.read('.out')), (OLD, NEW))
        self.assertEqual(self.note('driver-trial'), {'driver': self.sum(OLD), 'starts': '0'})
        for word in ('through', 'worked'):
            self.assertEqual(self.ask(word), '')
        self.assertEqual(self.note('driver-trial'), {'driver': self.sum(OLD), 'starts': '0'})
        for starts in ('1', '2'):
            self.boot()
            self.assertEqual((self.read(), self.note('driver-trial')['starts']), (OLD, starts))
        self.assertIn('the reason is not the driver', self.boot())
        self.assertEqual(self.read(), NEW)

    # what the kernel had said of it, for the report

    BOOT = '---<<BOOT>>---'

    def kernel_says(self, *lines):
        self.write(self.at('messages'), ''.join(line + '\n' for line in lines).encode())

    def said(self):
        try:
            with open(self.at('db/driver-back.said'), encoding='utf-8') as handle:
                return handle.read().splitlines()
        except FileNotFoundError:
            return None

    def test_the_kernel_s_words_about_the_one_put_out_are_kept(self):
        self.worked_with(OLD)
        self.install(NEW)
        self.boot()
        mine = ['[6] npuep: XGS 136: 14 front ports', '[7] npuep0: PCIe relaxed ordering cleared',
                '[60] npuep0: nwa: Port1 refused to come up']
        self.kernel_says(self.BOOT, '[6] npuep0: the driver that worked, in the boot before', self.BOOT,
                         '[1] CPU: a processor', mine[0], '[6] pci1: <PCI bus> on pcib1', mine[1],
                         '[7] octep: no endpoint here', '[8] igb0: link state changed to UP', mine[2])
        self.ask('dark', self.module)
        self.assertEqual(self.said(), mine)
        self.ask('worked')                                  # the kept one works: what was said of the other stays
        self.assertEqual(self.said(), mine)
        self.install(THIRD)
        self.boot('worked')                                 # another one works: it is over
        self.assertEqual((self.said(), self.note('driver-back')), (None, None))

    def test_and_why_it_was_not_taken_or_what_stopped_the_boots_before(self):
        for word, lines in (('refused', ['[5] KLD npuep.ko: depends on kernel - not available or version mismatch',
                                         '[5] linker_load_file: /boot/modules/npuep.ko - unsupported file type',
                                         '[5] link_elf_obj: symbol npu_not_there undefined']),
                            ('start', ['[9] npuep0: giu: device ready', '[9] panic: npuep: stopped on purpose',
                                       'Fatal trap 12: page fault while in kernel mode'])):
            with self.subTest(word):
                self.worked_with(OLD)
                self.install(NEW)
                self.boot()
                self.boot()
                before, now = '[90] npuep0: of the boot before', '[2] npuep0: of this one'
                self.kernel_says(self.BOOT, *((before, self.BOOT, *lines) if word == 'refused' else
                                              (*lines, self.BOOT, now)))
                self.ask(word, self.module)
                self.assertEqual(self.read(), OLD)
                self.assertEqual(self.said(), lines)

    def test_no_line_of_it_makes_the_record_of_a_start_say_that_the_coprocessor_failed(self):
        with open(SCRIPT, encoding='utf-8') as handle:
            said = [line.strip() for line in handle if re.search(r'\b(log|back) "|\bwhy="', line)]
        self.assertGreaterEqual(len(said), 11)
        for line in said:
            for words in bootscreen.FAILS + (bootscreen.COPROC_FAILS,):
                self.assertIsNone(words.search(line), line)

    def test_and_the_panics_since_it_was_installed_whose_lines_the_reset_took_away(self):
        dump = '  Dumptime: 2027-01-01 0%d:00:00 +0000\n  Hostname: a\n  Panic String: %s\n  Dump Parity: 1\n'
        for word, said in (('start', ['panic: npuep: stopped on purpose (2027-01-01 01:00:00 +0000)',
                                      'panic: page fault (2027-01-01 03:00:00 +0000)']), ('dark', None)):
            with self.subTest(word):
                self.worked_with(OLD)
                self.install(NEW)
                self.boot()
                self.boot()
                there = os.stat(self.module).st_mtime
                for n, (seconds, what) in enumerate(((-60, 'of another driver'), (60, 'npuep: stopped on purpose'),
                                                     (120, ''), (180, 'page fault'))):
                    self.write(self.at('crash/info.%d' % n), (dump % (n, what)).encode())
                    os.utime(self.at('crash/info.%d' % n), (there + seconds, there + seconds))
                self.kernel_says(self.BOOT, '[1] CPU: a processor')
                self.ask(word, self.module)
                self.assertEqual(self.read(), OLD)
                self.assertEqual(self.said(), said)

    def test_the_last_twenty_of_them_and_none_of_an_older_exchange(self):
        self.worked_with(OLD)
        self.install(NEW)
        self.boot()
        self.kernel_says(*['[%d] npuep0: line %d' % (n, n) for n in range(100)])      # the buffer went round
        self.ask('dark', self.module)
        self.assertEqual(self.said(), ['[%d] npuep0: line %d' % (n, n) for n in range(80, 100)])
        self.ask('worked')
        self.install(THIRD)
        self.boot()
        self.kernel_says('[1] CPU: a processor')            # nothing about it: the older lines are not its
        self.ask('dark', self.module)
        self.assertEqual(self.read(), OLD)
        self.assertIsNone(self.said())

    def test_a_kept_driver_that_was_cut_short_is_not_put_in(self):
        self.worked_with(OLD)
        self.install(NEW)
        self.stand_in('sha', 'case "$2" in *.new) echo short ;; *) sha256sum "$2" 2>/dev/null | cut -d" " -f1 ;; esac')
        self.assertIn('nothing exchanged', self.ask('dark', self.module, rc=1))
        self.assertEqual(self.read(), NEW)
        self.assertEqual(self.leftovers(), [])

    # ------------------------------------------------------------------ and after it

    def gone_back(self):
        self.worked_with(OLD)
        self.install(NEW)
        for _ in range(3):
            self.boot()
        self.assertEqual(self.read(), OLD)

    def test_the_kept_one_does_no_better_so_the_new_one_goes_back_in_once(self):
        self.gone_back()
        self.boot()
        self.assertIn('the reason is not the driver', self.boot())
        self.assertEqual(self.read(), NEW)
        self.assertEqual(self.leftovers(), [])
        for _ in range(8):
            self.boot()
        self.ask('dark', self.module, rc=1)
        self.assertEqual(self.read(), NEW)                  # nothing is exchanged after that
        self.install(THIRD)
        for _ in range(3):
            self.boot()
        self.assertEqual(self.read(), OLD)                  # until another driver is installed

    def test_only_the_one_that_was_put_out_goes_back_in(self):
        self.gone_back()
        self.write(self.module + '.out', THIRD)             # what an exchange cut off by a power failure leaves
        for _ in range(8):
            self.boot()
        self.assertEqual(self.read(), OLD)

    def test_the_kept_one_that_gave_the_place_back_is_installed_again_and_works(self):
        self.gone_back()
        for _ in range(2):
            self.boot()
        self.assertEqual(self.read(), NEW)
        self.install(OLD)                                   # the owner goes back to the release before
        self.boot('worked')
        self.assertIsNone(self.note('driver-back'))

    def test_a_stop_says_nothing_of_a_driver_this_boot_did_not_start(self):
        self.install(NEW)
        self.boot()
        os.unlink(self.at('run.driver'))                    # a boot with the .prev of another kernel
        self.ask('through')
        self.assertEqual(self.note('driver-trial')['starts'], '1')

    def test_that_a_start_got_through_is_written_down_once(self):
        self.install(NEW)
        self.boot('through')
        self.assertEqual(self.note('driver-trial')['starts'], '0')
        before = os.stat(self.at('db/driver-trial')).st_ino
        self.ask('through')
        self.assertEqual(os.stat(self.at('db/driver-trial')).st_ino, before)

    def test_the_kept_one_works_so_the_new_one_stays_out(self):
        self.gone_back()
        self.ask('worked')
        self.assertIsNone(self.read('.out'))
        self.assertIsNotNone(self.note('driver-back'))      # still what the page says
        for _ in range(8):
            self.boot()                                     # power cuts, months later
        self.assertEqual(self.read(), OLD)

    def test_the_next_driver_that_works_ends_it(self):
        self.gone_back()
        self.ask('worked')
        self.install(THIRD)
        self.boot('worked')
        self.assertIsNone(self.note('driver-back'))
        self.assertEqual(self.read('.kept'), THIRD)
        self.assertEqual(self.leftovers(), [])

    def test_the_same_driver_installed_again_is_tried_again(self):
        self.gone_back()
        self.ask('worked')
        self.install(NEW)
        self.boot('worked')
        self.assertEqual(self.read('.kept'), NEW)
        self.assertIsNone(self.note('driver-back'))

    def test_the_one_put_out_does_not_go_back_in_for_another_kernel(self):
        self.gone_back()
        self.stand_in('uname', 'echo "%s"' % NEXT)          # the kernel's update, and the follower's build for it
        self.install(b'the kept driver, built for the next kernel', NEXT)
        self.write(self.at('db/driver-back'), self.raw('driver-back').replace(
            self.note('driver-back')['kept'], self.sum(self.read())).encode())
        for _ in range(8):
            self.boot()
        self.assertEqual(self.read(), b'the kept driver, built for the next kernel')

    # ------------------------------------------------------------------ what a driver was built from

    def raw(self, name):
        with open(self.at('db/' + name), encoding='utf-8') as handle:
            return handle.read()

    @staticmethod
    def sum(what):
        return hashlib.sha256(what).hexdigest()

    def sources(self, what, name='npuep'):
        """The driver's sources as an installer lays them down; their sum."""
        d = os.path.join(self.dir, 'share', name)
        shutil.rmtree(d, ignore_errors=True)
        files = {'Makefile': b'KMOD=npuep\n', 'b.c': what, 'a.c': b'int a;\n', 'z.h': b'#define Z\n'}
        for file, text in files.items():
            self.write(os.path.join(d, file), text)
            os.utime(os.path.join(d, file), (1, 1))         # before the module that is built from them
        return self.sum(files['Makefile'] + files['a.c'] + files['b.c'] + files['z.h'])

    def built(self, driver, source):
        """As kernel-follow.sh leaves one it built: the module, its stamp and its line in driver-sources."""
        s = self.sources(source)
        self.install(driver)
        before = self.raw('driver-sources') if os.path.exists(self.at('db/driver-sources')) else ''
        self.write(self.at('db/driver-sources'), (before + '%s %s\n' % (self.sum(driver), s)).encode())
        return s

    def kept_source(self):
        try:
            with open(self.at('share/npuep.kept/b.c'), 'rb') as handle:
                return handle.read()
        except FileNotFoundError:
            return None

    def test_the_sources_of_the_driver_that_works_are_kept_with_it(self):
        self.built(OLD, b'old')
        self.boot('worked')
        self.assertEqual(self.kept_source(), b'old')
        self.assertEqual(sorted(os.listdir(self.at('share/npuep.kept'))), ['Makefile', 'a.c', 'b.c', 'z.h'])
        new = self.built(NEW, b'new')                       # the next release, and two starts that lead nowhere
        for _ in range(3):
            self.boot()
        self.assertEqual(self.read(), OLD)
        self.assertEqual(self.note('driver-back')['outsources'], new)
        self.ask('worked')
        self.assertEqual(self.kept_source(), b'old')        # and the release's are where they were
        with open(self.at('share/npuep/b.c'), 'rb') as handle:
            self.assertEqual(handle.read(), b'new')
        self.built(THIRD, b'third')
        self.boot('worked')
        self.assertEqual(self.kept_source(), b'third')
        self.assertEqual(sorted(os.listdir(self.at('share'))), ['npuep', 'npuep.kept'])

    def test_sources_that_are_not_the_driver_s_are_not_kept_as_its(self):
        self.built(OLD, b'old')
        self.boot('worked')
        self.built(NEW, b'new')
        self.sources(b'the next release, whose build failed')
        self.assertNotIn('could not be kept', self.boot('worked'))
        self.assertEqual(self.read('.kept'), NEW)
        self.assertIsNone(self.kept_source())               # none, and those of the driver before are gone too

    def test_a_driver_of_a_release_that_wrote_no_sums_down(self):
        for age, module, kept in ((0, self.module, b'old'), (3600, self.module, None), (0, '/other.ko', None)):
            with self.subTest(age=age, module=module):
                shutil.rmtree(self.at('db'), ignore_errors=True)
                self.sources(b'old')
                shutil.rmtree(self.at('share/npuep.kept'), ignore_errors=True)
                self.install(OLD)
                built = int(os.stat(self.module).st_mtime) + age
                self.write(self.at('db/kernel-follow.result'), ('result=ok\nmodule=%s\nbuilt_at=%d\n' % (
                    module, built)).encode())
                self.boot('worked')
                self.assertEqual(self.read('.kept'), OLD)
                self.assertEqual(self.kept_source(), kept)

    def test_and_they_are_still_its_own_after_the_next_driver_was_built(self):
        # An XGS 136, 2026-12-31: a release's driver brought up no port and gave its place back, and at the next
        # install the sources of the one that works were gone: what had said whose they are was about the new one.
        self.sources(b'old')
        self.install(OLD)
        at = os.stat(self.module).st_mtime
        self.write(self.at('db/kernel-follow.result'), ('result=ok\nmodule=%s\nbuilt_at=%d\n' % (self.module, at)).encode())
        self.boot('worked')
        self.built(NEW, b'new')
        self.write(self.at('db/kernel-follow.result'), ('result=built\nmodule=%s\nbuilt_at=%d\n' % (
            self.module, at + 3600)).encode())
        self.boot()
        self.ask('dark', self.module)
        self.assertEqual(self.read(), OLD)
        for _ in range(2):                                  # at the end of its ten minutes, and at the next install
            self.ask('worked')
            self.assertEqual(self.kept_source(), b'old')

    def test_what_this_boot_loaded_is_told_where_no_hook_wrote_it_down(self):
        self.install(OLD)
        self.assertEqual(self.ask('worked'), '')            # nothing says what runs
        self.assertIsNone(self.read('.kept'))
        self.ask('loaded', self.module)
        self.ask('worked')
        self.assertEqual(self.read('.kept'), OLD)
        self.install(NEW)
        self.ask('loaded', self.module)                     # what the boot wrote down stands
        self.ask('worked')
        self.assertEqual(self.read('.kept'), OLD)

    def test_a_place_for_the_sources_that_is_not_there(self):
        self.built(OLD, b'old')
        self.assertIn('is kept as', self.boot('worked', 'worked'))
        self.built(NEW, b'new')
        os.chmod(self.at('share'), 0o555)
        self.addCleanup(os.chmod, self.at('share'), 0o755)
        said = self.boot('worked')
        self.assertEqual(self.read('.kept'), NEW)
        if os.geteuid():
            self.assertIn('could not be kept in', said)

    # ------------------------------------------------------------------ what it may not do

    def test_a_place_it_cannot_write_to_stops_no_boot(self):
        self.worked_with(OLD)
        self.install(NEW)
        self.write(self.at('file'), b'')
        self.assertIn('is not counted', self.ask('start', self.module, DB=self.at('file')))
        self.assertEqual(self.read(), NEW)

    def test_a_record_that_does_not_read(self):
        self.worked_with(OLD)
        self.install(NEW)
        self.boot()
        text = 'driver=%s\nstarts=many\n' % self.note('driver-trial')['driver']
        self.write(self.at('db/driver-trial'), text.encode())
        self.boot()
        self.assertEqual(self.note('driver-trial')['starts'], '1')

    def test_no_module_and_no_word(self):
        self.ask('start', self.module)
        self.ask('refused', self.module, rc=1)
        self.ask('worked')
        self.ask('through')
        self.ask(rc=2)
        self.assertFalse(os.path.exists(self.at('db')))


class TheHooks(unittest.TestCase):
    """early/07-npuep and bringup.sh as a boot runs them, up to the driver's load: kldload is a stand-in that says
    which driver it was given, and takes it or not."""

    HOOKS = (('npuep.ko', os.path.join('etc', 'rc.syshook.d', 'early', '07-npuep')),
             ('octep.ko', os.path.join('opnsense', 'scripts', 'octep', 'bringup.sh')))

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='driver-kept-')
        self.addCleanup(shutil.rmtree, self.dir)
        self.kernel = subprocess.run(['uname', '-v'], capture_output=True, text=True, check=True).stdout

    def at(self, name):
        return os.path.join(self.dir, name)

    def write(self, name, what):
        with open(self.at(name), 'w', encoding='utf-8', newline='\n') as handle:
            handle.write(what)
        os.chmod(self.at(name), 0o755)

    def boot(self, module, hook, refused='none', **more):
        """The drivers kldload was given in this boot, in order, and what the hook said."""
        self.write('sha', 'sha256sum "$2" 2>/dev/null | cut -d" " -f1\n')
        self.write('kldload', '#!/bin/sh\n[ "$1" = -n ] && exit 0\ncat "$1" >> "%s"\necho >> "%s"\n'
                   '[ "$(cat "$1")" != "%s" ]\n' % (self.at('loads'), self.at('loads'), refused))
        self.write('loads', '')
        env = dict(os.environ, MODULE=self.at(module), KEPT=SCRIPT, DB=self.at('db'), RUN=self.at('run.driver'),
                   SHA='/bin/sh ' + self.at('sha'), FSYNC='true', KLDSTAT='false', KLDLOAD=self.at('kldload'),
                   LOGFILE=self.at('log'), BOOTING='1', WAIT='0')
        env.update(more)
        done = subprocess.run(['/bin/sh', os.path.join(HERE, '..', 'src', hook)], env=env, text=True, timeout=60,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return self.read('loads').split(), done.stdout + self.read('log')

    def read(self, name):
        try:
            with open(self.at(name), encoding='utf-8') as handle:
                return handle.read()
        except FileNotFoundError:
            return ''

    def fresh(self, module):
        for name in os.listdir(self.dir):
            path = self.at(name)
            shutil.rmtree(path) if os.path.isdir(path) else os.unlink(path)
        for name, what in ((module, 'new'), (module + '.kept', 'old')):
            self.write(name, what)
            self.write(name + '.kernel', self.kernel)

    def test_two_starts_then_the_one_that_last_worked(self):
        for module, hook in self.HOOKS:
            with self.subTest(hook=os.path.basename(hook)):
                self.fresh(module)
                self.assertEqual(self.boot(module, hook)[0], ['new'])
                self.assertEqual(self.boot(module, hook)[0], ['new'])
                loads, said = self.boot(module, hook)
                self.assertEqual(loads, ['old'], said)
                self.assertIn('the driver that last worked here is in its place', said)
                self.assertEqual(self.boot(module, hook)[0], ['old'])

    def test_one_that_is_refused_gives_its_place_in_the_same_boot(self):
        for module, hook in self.HOOKS:
            with self.subTest(hook=os.path.basename(hook)):
                self.fresh(module)
                loads, said = self.boot(module, hook, refused='new')
                self.assertEqual(loads, ['new', 'old'], said)
                self.assertIn('the kernel did not take the driver', said)
                self.assertNotIn('kldload', said)

    def test_both_refused(self):
        for module, hook in self.HOOKS:
            with self.subTest(hook=os.path.basename(hook)):
                self.fresh(module)
                os.unlink(self.at(module + '.kept'))
                loads, said = self.boot(module, hook, refused='new')
                self.assertEqual(loads, ['new'], said)
                self.assertIn('kldload %s failed' % self.at(module), said)

    def test_a_look_that_loads_nothing_counts_nothing(self):
        for module, hook in self.HOOKS:
            with self.subTest(hook=os.path.basename(hook)):
                self.fresh(module)
                for _ in range(4):
                    self.assertEqual(self.boot(module, hook, CHECK='1')[0], [])
                self.assertFalse(os.path.exists(self.at('db')))

    def test_the_module_kept_for_another_kernel_is_none_of_its_business(self):
        for module, hook in self.HOOKS:
            with self.subTest(hook=os.path.basename(hook)):
                self.fresh(module)
                os.rename(self.at(module), self.at(module + '.prev'))
                os.rename(self.at(module + '.kernel'), self.at(module + '.prev.kernel'))
                self.write(module, 'next')
                self.write(module + '.kernel', 'the next kernel\n')
                for _ in range(4):
                    self.assertEqual(self.boot(module, hook)[0], ['new'])
                self.assertEqual(self.read(module), 'next')
                self.assertFalse(os.path.exists(self.at('db')))

    def test_a_bring_up_by_hand_or_begun_over_counts_nothing(self):
        module, hook = self.HOOKS[1]
        self.fresh(module)
        for more in ({'BOOTING': '0'}, {'OCTEP_RETAKEN': '1'}):
            for _ in range(4):
                self.assertEqual(self.boot(module, hook, **more)[0], ['new'])
        self.assertFalse(os.path.exists(self.at('db')))


if __name__ == '__main__':
    unittest.main(verbosity=2)
