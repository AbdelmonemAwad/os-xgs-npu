#!/usr/bin/env python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
#
"""tools/record-update.py on made-up copies of compat.json, the two badge pages and the two machine pages
- what they held before OPNsense 26.7.10, cut to what the record touches - from records as
tools/collect-update-record.sh prints them: the update to 26.7.10 followed on an XGS 3300 and then on an
XGS 136 - each board's fields, badges and page, and the top-level fields only once both run the new
kernel - and every record it refuses, leaving every file as it was. Then the pages as they are now, with
a kernel no appliance has run yet: everything the record needs is still where it looks for it. And
collect-update-record.sh itself, its commands stood in for: what it reads, and no address.

    python3 tools/test-record-update.py
"""
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
COLLECT = os.path.join(HERE, 'collect-update-record.sh')
spec = importlib.util.spec_from_file_location('record_update', os.path.join(HERE, 'record-update.py'))
ru = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ru)

OLD = 'FreeBSD 15.1-RELEASE-p6 stable/26.7-n284285-1633399de9dd SMP'
NEW = 'FreeBSD 15.1-RELEASE-p7 stable/26.7-n284337-9d35d0d196e4 SMP'
OLDER = 'FreeBSD 15.1-RELEASE-p6 stable/26.7-n284176-c962f76493b6 SMP'
FILES = ('compat.json', 'README.md', 'docs/guide/measured.md', 'docs/families/armada.md',
         'docs/measurements/xgs3300.md')
# 2026-11-30 21:25:35 UTC; the boot at 21:21:37; the build at 21:20:55
TAKEN, BOOTED, BUILT = 1796073935, 1796073697, 1796073655

# The five files as they stood before 26.7.10, cut to what a record reads and writes.
SHIELDS = 'https://img.shields.io/badge/'
BADGES = {
    'opnsense': 'alt="OPNsense 26.7.9" src="' + SHIELDS + 'OPNsense-26.7.9-d94f00.svg?style=flat-square"',
    'freebsd': 'alt="FreeBSD 15.1-RELEASE-p6" src="' + SHIELDS + 'FreeBSD-15.1--RELEASE--p6-ab2b28.svg?style=flat-square"',
    'k136': ('alt="kernel 26.7-n284285, followed across the update" src="' + SHIELDS +
             'kernel-26.7--n284285%20followed-6e5494.svg?style=flat-square"'),
    'k3300': ('alt="kernel 26.7-n284285, its module built for it" src="' + SHIELDS +
              'kernel-26.7--n284285%20module%20built%20for%20it-6e5494.svg?style=flat-square"'),
}
README = '\n'.join([
    '# os-xgs-npu', '', '<table>', '<tr>',
    '<td><a href="compat.json"><img %(opnsense)s></a></td>',
    '<td><a href="docs/measurements/xgs3300.md#the-machine"><img %(opnsense)s></a></td>',
    '</tr>', '<tr>',
    '<td><a href="compat.json"><img %(freebsd)s></a></td>',
    '<td><a href="docs/measurements/xgs3300.md#the-machine"><img %(freebsd)s></a></td>',
    '</tr>', '<tr>',
    '<td><a href="docs/families/armada.md#building-and-running-it"><img %(k136)s></a></td>',
    '<td><a href="docs/measurements/xgs3300.md#a-kernel-update-must-not-cost-the-front-ports"><img %(k3300)s></a></td>',
    '</tr>', '</table>', '']) % BADGES
MEASURED = '\n'.join([
    '<p align="center">',
    '  <a href="../../compat.json"><img %(opnsense)s></a>',
    '  <a href="../../compat.json"><img %(freebsd)s></a>',
    '  <a href="../families/armada.md#building-and-running-it"><img %(k136)s></a>',
    '</p>', '', '<p align="center">',
    '  <a href="../measurements/xgs3300.md#the-machine"><img %(opnsense)s></a>',
    '  <a href="../measurements/xgs3300.md#the-machine"><img %(freebsd)s></a>',
    '  <a href="../measurements/xgs3300.md#a-kernel-update-must-not-cost-the-front-ports"><img %(k3300)s></a>',
    '</p>', '']) % BADGES
ARMADA = '\n'.join([
    '# ARMADA', '', '| # | area | completion |', '|---|---|---|',
    '| 6 | persistence - the kernel followed through 26.7 to ~~26.7.8~~ 26.7.9 ([measured](#building-and-running-it) '
    'on ~~2026-10-30~~ 2026-11-16) with nothing done by hand | 100% |', '',
    '## Building and running it', '', '`npuep` is built on the appliance.', '',
    'Measured again on 2026-10-30, on the XGS 136: the update from OPNsense 26.7.7 to 26.7.8 brought the kernel',
    "from p4 (n284159) to p6 (n284176). The README's kernel badge carried ~~n284159~~ until that day.", '',
    'Measured again on 2026-11-16, on the XGS 136: the update from OPNsense 26.7.8 to 26.7.9 brought a new',
    "kernel under the same label. The README's kernel badge carried", '~~n284176~~ until that day.', '',
    'Corrected on 2026-12-01: the paragraphs of 2026-10-30 and 2026-11-16 said the module was built from',
    'the staged set.', '',
    'Since 2026-10-30 the fall-back to `kernel.old` is held until the module matches.', '',
    '    sh install/install.sh', '', '## The coprocessor from the host', '', 'Its console.', ''])
XGS3300 = '\n'.join([
    '# XGS 3300', '', '## The machine', '', '| | |', '|---|---|',
    '| operating system | OPNsense 26.7.8 / `%s`, read 2026-10-30 - the badges carried ~~26.7.7 and n284159~~ until '
    'that day and carry these ~~since~~ until 2026-11-16; OPNsense 26.7.9 / `%s`, read 2026-11-16 after the update '
    'on the second XGS 3300 - the badges carried ~~26.7.8 and n284176~~ until that day and carry these since |',
    '| driver | `octep` |', '',
    '## A kernel update must not cost the front ports', '',
    'Measured on 2026-10-30, on both XGS 3300s: the update from OPNsense 26.7.7 to 26.7.8 brought the kernel from '
    'p4 (n284159) to p6 (n284176).', '',
    'Measured on 2026-11-16, on the second XGS 3300: the update from OPNsense 26.7.8 to 26.7.9 brought a new kernel '
    'under the same label - p6, from n284176 to n284285.', '',
    'Corrected on 2026-12-01: the paragraphs of 2026-10-30 and 2026-11-16 said `octep` was built from the staged set.',
    '',
    'Measured on 2026-10-30, on the first XGS 3300: **the fall-back now holds until the module matches.**', '',
    '## Where the time goes', '', 'A boot.', '']) % (OLDER, OLD)
COMPAT = json.dumps({
    '_comment': ['what this was last verified against'],
    'opnsense': '26.7.9', 'upstream_release': '26.7.9', 'freebsd': '15.1-RELEASE-p6', 'kern_version': OLD,
    'kern_osreldate': 1501000,
    'kernel_sources': 'github.com/opnsense/src at 1633399de9dd, fetched on each appliance by its kernel follower',
    'boards': [
        {'board': 'Sophos XGS 136', 'assembly': 'AMDA0201', 'family': 'ARMADA', 'driver': 'npuep', 'kernel': OLD,
         'verified_on': '2026-11-16', 'verified_how': 'an update from 26.7.8 to 26.7.9 on the XGS 136'},
        {'board': 'Sophos XGS 3300', 'assembly': 'AMDA0202-0004', 'family': 'OCTEON_TX', 'driver': 'octep',
         'kernel': OLD, 'verified_on': '2026-11-16',
         'verified_how': 'an update from 26.7.8 to 26.7.9 on the second XGS 3300'}],
    'version_sensitive': ['contrib/npuep/*.c']}, indent=2) + '\n'
MADE_UP = {'compat.json': COMPAT, 'README.md': README, 'docs/guide/measured.md': MEASURED,
           'docs/families/armada.md': ARMADA, 'docs/measurements/xgs3300.md': XGS3300}

VERIFY = '''== the appliance ==
  FreeBSD 15.1-RELEASE-p7
  OPNsense 26.7.10p1 (amd64)

== OCTEON TX side: XGS 2100, 2300, 3100, 3300 ==
  ok    octep.ko is installed in /boot/modules
  ok    octep matches this kernel
  ok    octep is loaded
  ok    16 front-port interfaces
  ok    the coprocessor's fast path answers its heartbeat

== summary ==
  %(passed)s passed, %(failed)s failed, 1 worth a look
  %(last)s'''


def capture(**over):
    """collect-update-record.sh's output: the second XGS 3300 after the update to 26.7.10, unless told
    otherwise"""
    rec = dict(record='1', taken_at=TAKEN, opnsense='OPNsense 26.7.10p1 (amd64)', freebsd='15.1-RELEASE-p7',
               kern_version=NEW, kern_osreldate='1501000', boot_kernel=NEW, booted=BOOTED, assembly='AMDA0202',
               family='OCTEON_TX', model='XGS 3300', driver='octep', module_stamp=NEW, module_prev_stamp=OLD,
               module_loaded='1', heartbeat='alive', ports='16', ports_active='7', follow_result='ok',
               follow_target=NEW, follow_at=TAKEN - 34, follow_built_at=BUILT)
    passed, failed = over.pop('passed', 10), over.pop('failed', 0)
    exit_ = over.pop('verify_exit', 0 if failed == 0 else 1)
    last = over.pop('last', 'The chain is intact.' if failed == 0 else 'The chain to the front ports is intact; '
                    'what failed is above, and is not the ports.')
    rec.update(over)
    return ('#### record\n' + ''.join('%s=%s\n' % kv for kv in rec.items()) + '#### verify.sh\n' +
            VERIFY % dict(passed=passed, failed=failed, last=last) + '\n#### verify.sh exit\nverify_exit=%s\n'
            '#### end\n' % exit_)


def before_3300(**over):
    rec = dict(opnsense='OPNsense 26.7.9_1 (amd64)', freebsd='15.1-RELEASE-p6', kern_version=OLD, boot_kernel=OLD,
               module_stamp=OLD, module_prev_stamp=OLDER, follow_target=OLD, booted=BOOTED - 86400,
               follow_built_at=BUILT - 86400 * 14, taken_at=TAKEN - 600)
    rec.update(over)
    return capture(**rec)


def the_136(**over):
    rec = dict(assembly='AMDA0201', family='ARMADA', model='XGS 136', driver='npuep', ports='14', ports_active='5',
               taken_at=TAKEN + 86400, booted=BOOTED + 86400, follow_built_at=BUILT + 86400,
               follow_at=TAKEN + 86400 - 30)
    rec.update(over)
    return capture(**rec)


def before_136(**over):
    rec = dict(opnsense='OPNsense 26.7.9_1 (amd64)', freebsd='15.1-RELEASE-p6', kern_version=OLD, boot_kernel=OLD,
               module_stamp=OLD, module_prev_stamp=OLDER, follow_target=OLD, taken_at=TAKEN + 86000)
    rec.update(over)
    return the_136(**rec)


class Recorded(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='record-update-test-')
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        for f in FILES:
            os.makedirs(os.path.dirname(os.path.join(self.root, f)) or self.root, exist_ok=True)
            self.lay(f)
        self.start = self.snapshot()

    def lay(self, f):
        """one of the five files, as the test begins with it"""
        with open(os.path.join(self.root, f), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(MADE_UP[f])

    def snapshot(self):
        out = {}
        for f in FILES:
            with open(os.path.join(self.root, f), encoding='utf-8') as fh:
                out[f] = fh.read()
        return out

    def compat(self):
        with open(os.path.join(self.root, 'compat.json'), encoding='utf-8') as fh:
            return json.load(fh)

    def board(self, family):
        return next(b for b in self.compat()['boards'] if b['family'] == family)

    def record(self, name, after, before=None):
        return ru.record(self.root, name, ru.parse(after), ru.parse(before) if before else None)

    def refused(self, after, before=None, *reasons):
        with self.assertRaises(ru.Refused) as caught:
            self.record('the second XGS 3300', after, before)
        for reason in reasons:
            self.assertIn(reason, str(caught.exception))
        self.assertEqual(self.snapshot(), self.start, 'a file changed although the record was refused')

    def read(self, f):
        return self.snapshot()[f]

    # ------------------------------------------------------------ the records it writes

    def test_the_3300_first_moves_its_own_fields_and_badges_and_not_the_project_s(self):
        start = self.compat()
        changed = self.record('the second XGS 3300', capture(), before_3300())
        self.assertEqual(sorted(changed), ['README.md', 'compat.json', 'docs/guide/measured.md',
                                           'docs/measurements/xgs3300.md'])
        b = self.board('OCTEON_TX')
        self.assertEqual((b['kernel'], b['verified_on']), (NEW, '2026-11-30'))
        self.assertTrue(b['verified_how'].startswith(
            'an update from 26.7.9 to 26.7.10 on the second XGS 3300 brought the kernel from p6 (n284285) to p7 '
            '(n284337): install/kernel-follow.sh built octep for the new kernel in /boot/kernel at 21:20:55 UTC, '
            'before the boot that brought the host up on it at 21:21:37 - its stamp read n284337 afterwards, the '
            'n284285 one kept as .prev - and the host came up with the module loaded and the same 7 front ports '
            'with link as before; install/verify.sh read 10 passed, 0 failed.'), b['verified_how'])
        self.assertTrue(b['verified_how'].endswith('. Before that, 2026-11-16: an update from 26.7.8 to 26.7.9 on '
                                                   'the second XGS 3300'), b['verified_how'])
        # the XGS 136 has not run it yet, so the project is still verified against 26.7.9
        now = self.compat()
        for key in ('opnsense', 'upstream_release', 'freebsd', 'kern_version', 'kernel_sources'):
            self.assertEqual(now[key], start[key], key)
        self.assertEqual(now['boards'][0], start['boards'][0])
        readme = self.read('README.md')
        self.assertIn('<td><a href="docs/measurements/xgs3300.md#the-machine"><img alt="OPNsense 26.7.10" '
                      'src="https://img.shields.io/badge/OPNsense-26.7.10-d94f00.svg?style=flat-square"></a></td>',
                      readme)
        self.assertIn('<td><a href="docs/measurements/xgs3300.md#the-machine"><img alt="FreeBSD 15.1-RELEASE-p7" '
                      'src="https://img.shields.io/badge/FreeBSD-15.1--RELEASE--p7-ab2b28.svg?style=flat-square">'
                      '</a></td>', readme)
        self.assertIn('<img alt="kernel 26.7-n284337, its module built for it" src="https://img.shields.io/badge/'
                      'kernel-26.7--n284337%20module%20built%20for%20it-6e5494.svg?style=flat-square">', readme)
        # the XGS 136's column as it was
        self.assertIn('<td><a href="compat.json"><img alt="OPNsense 26.7.9" ', readme)
        self.assertIn('<img alt="kernel 26.7-n284285, followed across the update"', readme)
        measured = self.read('docs/guide/measured.md')
        self.assertEqual(measured.count('alt="OPNsense 26.7.10"'), 1)
        self.assertEqual(measured.count('alt="kernel 26.7-n284337, its module built for it"'), 1)
        page = self.read('docs/measurements/xgs3300.md')
        self.assertIn('and carry these ~~since~~ until 2026-11-30; OPNsense 26.7.10 / `%s`, read 2026-11-30 after '
                      'the update on the second XGS 3300 - the badges carried ~~26.7.9 and n284285~~ until that day '
                      'and carry these since |' % NEW, page)
        para = ('Measured on 2026-11-30, on the second XGS 3300: the update from OPNsense 26.7.9 to 26.7.10 brought '
                'the kernel from p6 (n284285) to p7 (n284337). The follower built `octep` for the new kernel in '
                '`/boot/kernel` at 21:20:55 UTC, before the boot that brought the host up on it at 21:21:37 - the '
                'module\'s stamp read n284337 afterwards and the n284285 one was kept as `octep.ko.prev` - and the '
                'host came up with the module loaded and the same 7 front ports with link as before; '
                '`install/verify.sh` read 10 passed, 0 failed. The README\'s kernel badge carried ~~n284285~~ until '
                'that day.')
        # after the paragraph of 2026-11-16 and the note that corrects it, before the next measurement
        self.assertIn('said `octep` was built from the staged set.\n\n' + para + '\n\nMeasured on 2026-10-30, on the '
                      'first XGS 3300: **the fall-back', page)
        self.assertEqual(page.count(para), 1)

    def test_the_136_after_it_moves_the_project_to_the_new_kernel(self):
        self.record('the second XGS 3300', capture(), before_3300())
        changed = self.record('the XGS 136', the_136(), before_136())
        self.assertEqual(sorted(changed), ['README.md', 'compat.json', 'docs/families/armada.md',
                                           'docs/guide/measured.md'])
        now = self.compat()
        self.assertEqual((now['opnsense'], now['upstream_release'], now['freebsd'], now['kern_version'],
                          now['kern_osreldate']), ('26.7.10', '26.7.10', '15.1-RELEASE-p7', NEW, 1501000))
        self.assertEqual(now['kernel_sources'],
                         'github.com/opnsense/src at 9d35d0d196e4, fetched on each appliance by its kernel follower '
                         'when the update to 26.7.10 installed that kernel (into /usr/src-26.7-9d35d0d196e4); every '
                         'board below runs that kernel since 2026-12-01')
        b = self.board('ARMADA')
        self.assertEqual((b['kernel'], b['verified_on']), (NEW, '2026-12-01'))
        self.assertIn('on the XGS 136 brought the kernel from p6 (n284285) to p7 (n284337): install/kernel-follow.sh '
                      'built npuep', b['verified_how'])
        readme = self.read('README.md')
        self.assertEqual(readme.count('alt="OPNsense 26.7.10"'), 2)
        self.assertEqual(readme.count('alt="FreeBSD 15.1-RELEASE-p7"'), 2)
        self.assertIn('<td><a href="compat.json"><img alt="OPNsense 26.7.10" ', readme)
        self.assertIn('<img alt="kernel 26.7-n284337, followed across the update" src="https://img.shields.io/badge/'
                      'kernel-26.7--n284337%20followed-6e5494.svg?style=flat-square">', readme)
        self.assertNotIn('26.7--n284285', readme)
        measured = self.read('docs/guide/measured.md')
        self.assertIn('<a href="../../compat.json"><img alt="FreeBSD 15.1-RELEASE-p7" ', measured)
        page = self.read('docs/families/armada.md')
        self.assertIn('the kernel followed through 26.7 to ~~26.7.8~~ ~~26.7.9~~ 26.7.10 ([measured]'
                      '(#building-and-running-it) on ~~2026-10-30~~ ~~2026-11-16~~ 2026-12-01)', page)
        para = page.split('Measured again on 2026-12-01, on the XGS 136:')
        self.assertEqual(len(para), 2, 'the paragraph is not there once')
        # after the paragraph of 2026-11-16 and the note that corrects it
        self.assertTrue(para[0].endswith('~~n284176~~ until that day.\n\nCorrected on 2026-12-01: the paragraphs of '
                                         '2026-10-30 and 2026-11-16 said the module was built from\nthe staged set.'
                                         '\n\n'), para[0][-300:])
        self.assertTrue(para[1].split('\n\n')[1].startswith('Since 2026-10-30 the fall-back'), para[1][:1200])
        text = ' '.join(para[1].split('\n\n')[0].split())
        self.assertEqual(text, 'the update from OPNsense 26.7.9 to 26.7.10 brought the kernel from p6 (n284285) to '
                               'p7 (n284337). The follower built the module for the new kernel in `/boot/kernel` at '
                               '21:20:55 UTC, before the boot that brought the host up on it at 21:21:37 - the n284285 '
                               'one kept as `npuep.ko.prev` with its stamp - and the host came up on n284337 with the '
                               'module loaded and the 5 front ports that had link before; `install/verify.sh` then '
                               'read 10 passed, 0 failed. The README\'s kernel badge carried ~~n284285~~ until that '
                               'day.')
        for line in para[1].split('\n\n')[0].split('\n'):
            self.assertLessEqual(len(line), 100, line)

    def test_the_same_record_twice_changes_nothing_the_second_time(self):
        self.record('the second XGS 3300', capture(), before_3300())
        once = self.snapshot()
        self.assertEqual(self.record('the second XGS 3300', capture(), before_3300()), {})
        self.assertEqual(self.snapshot(), once)

    def test_without_a_record_from_before_compat_json_s_release_is_the_one_it_came_from(self):
        self.record('the second XGS 3300', capture())
        b = self.board('OCTEON_TX')
        self.assertTrue(b['verified_how'].startswith('an update from 26.7.9 to 26.7.10'), b['verified_how'])
        self.assertIn('the host came up with the module loaded and 7 front ports with link;', b['verified_how'])

    def test_a_new_kernel_under_the_same_label_is_said_to_be(self):
        same = 'FreeBSD 15.1-RELEASE-p6 stable/26.7-n284300-0123456789ab SMP'
        self.record('the second XGS 3300', capture(kern_version=same, boot_kernel=same, module_stamp=same,
                                                   follow_target=same, freebsd='15.1-RELEASE-p6'), before_3300())
        self.assertIn('brought a new kernel under the same label - p6, from n284285 to n284300.',
                      self.read('docs/measurements/xgs3300.md'))

    def test_a_dry_run_writes_nothing(self):
        changed = ru.record(self.root, 'the second XGS 3300', ru.parse(capture()), ru.parse(before_3300()), dry=True)
        self.assertIn('compat.json', changed)
        self.assertEqual(self.snapshot(), self.start)

    # ------------------------------------------------------------ the records it refuses

    def test_a_boot_sent_to_kernel_old(self):
        self.refused(capture(kern_version=OLD, module_stamp=NEW), before_3300(),
                     'the host runs %s, not the kernel in /boot/kernel (%s)' % (OLD, NEW))

    def test_a_module_built_for_another_kernel(self):
        self.refused(capture(module_stamp=OLD), None, 'octep.ko is built for %s, not for the kernel running' % OLD)

    def test_a_module_not_loaded_and_a_fast_path_that_stopped(self):
        self.refused(capture(module_loaded='0', heartbeat='dead'), None, 'octep is not loaded',
                     "the coprocessor's fast path is dead, not alive")

    def test_verify_with_a_failure(self):
        self.refused(capture(failed=1, passed=9), None, 'install/verify.sh did not pass: exit 1, 9 passed, 1 failed')

    def test_verify_that_does_not_say_the_chain_is_intact(self):
        self.refused(capture(last='This appliance does not currently have working front ports.'), None,
                     'install/verify.sh did not say "The chain is intact."')

    def test_a_follower_whose_last_run_was_for_another_kernel(self):
        self.refused(capture(follow_target=OLD, follow_result='failed'), None,
                     "the follower's last run was failed for %s" % OLD)

    def test_a_module_built_after_the_boot_that_runs_it(self):
        self.refused(capture(follow_built_at=BOOTED + 60), None, 'the module was built after the boot that runs it')

    def test_fewer_front_ports_with_link_than_before(self):
        self.refused(capture(ports_active='6'), before_3300(), '6 front ports with link after the update, 7 before')

    def test_no_new_kernel_between_the_two(self):
        self.refused(capture(), capture(taken_at=TAKEN - 600), 'the record before the update has the same kernel')

    def test_an_appliance_compat_json_has_no_board_for(self):
        self.refused(capture(assembly='AMDA0215'), None, 'no board in compat.json with assembly AMDA0215')

    def test_text_that_is_not_a_record(self):
        with self.assertRaises(ru.Refused):
            ru.parse('== the appliance ==\n  FreeBSD 15.1-RELEASE-p7\n')

    def test_every_reason_is_said_at_once(self):
        why = ru.judge(ru.parse(capture(module_loaded='0', failed=2, passed=8, ports_active='1')),
                       ru.parse(before_3300()))
        self.assertEqual(len(why), 3, why)


class LivePages(unittest.TestCase):
    """The five files as they are in this checkout, with a kernel and a release no appliance has run: every
    place the record writes is still where record-update.py looks for it - a badge moved, a row reworded or
    a section renamed shows up here, not at the next update."""

    FUTURE = 'FreeBSD 15.1-RELEASE-p99 stable/26.7-n299999-0123456789ab SMP'

    def test_every_place_the_record_writes_is_found(self):
        with tempfile.TemporaryDirectory(prefix='record-update-live-') as root:
            for f in FILES:
                os.makedirs(os.path.dirname(os.path.join(root, f)) or root, exist_ok=True)
                shutil.copyfile(os.path.join(ROOT, f), os.path.join(root, f))
            with open(os.path.join(root, 'compat.json'), encoding='utf-8') as fh:
                now = json.load(fh)
            future = dict(kern_version=self.FUTURE, boot_kernel=self.FUTURE, module_stamp=self.FUTURE,
                          follow_target=self.FUTURE, module_prev_stamp=now['kern_version'],
                          opnsense='OPNsense 26.7.99 (amd64)', freebsd='15.1-RELEASE-p99')
            first = ru.record(root, 'the second XGS 3300', ru.parse(capture(**future)))
            then = ru.record(root, 'the XGS 136', ru.parse(the_136(**future)))
            self.assertEqual(sorted(first), ['README.md', 'compat.json', 'docs/guide/measured.md',
                                             'docs/measurements/xgs3300.md'])
            self.assertEqual(sorted(then), ['README.md', 'compat.json', 'docs/families/armada.md',
                                            'docs/guide/measured.md'])
            with open(os.path.join(root, 'compat.json'), encoding='utf-8') as fh:
                self.assertEqual(json.load(fh)['upstream_release'], '26.7.99')
            for f, count in (('README.md', 2), ('docs/guide/measured.md', 2)):
                with open(os.path.join(root, f), encoding='utf-8') as fh:
                    text = fh.read()
                self.assertEqual(text.count('alt="OPNsense 26.7.99"'), count, f)
                self.assertEqual(text.count('alt="FreeBSD 15.1-RELEASE-p99"'), count, f)
                self.assertEqual(text.count('alt="kernel 26.7-n299999,'), count, f)
            with open(os.path.join(root, 'docs/families/armada.md'), encoding='utf-8') as fh:
                text = fh.read()
            self.assertIn('~~ 26.7.99 ([measured](#building-and-running-it) on ', text)
            self.assertEqual(text.count('Measured again on 2026-12-01, on the XGS 136:'), 1)
            with open(os.path.join(root, 'docs/measurements/xgs3300.md'), encoding='utf-8') as fh:
                text = fh.read()
            self.assertIn('OPNsense 26.7.99 / `%s`, read 2026-11-30' % self.FUTURE, text)
            self.assertEqual(text.count('Measured on 2026-11-30, on the second XGS 3300:'), 1)


class Collect(unittest.TestCase):
    """collect-update-record.sh with its commands stood in for, as on an XGS 3300 after the update"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='collect-update-record-test-')
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        bin_ = os.path.join(self.dir, 'bin')
        os.makedirs(bin_)
        os.makedirs(os.path.join(self.dir, 'modules'))
        stubs = {
            'opnsense-version': 'echo "OPNsense 26.7.10p1 (amd64)"',
            'uname': 'case "$1" in -v) echo "%s " ;; -r) echo 15.1-RELEASE-p7 ;; esac' % NEW,
            'sysctl': ('case "$2" in kern.osreldate) echo 1501000 ;; kern.boottime) echo "{ sec = %d, usec = 0 } '
                       'Mon Nov 30 21:21:37 2026" ;; dev.octep.0.heartbeat.state) echo alive ;; *) exit 1 ;; esac'
                       % BOOTED),
            # strings(1): the printable runs of the file, one a line
            'strings': r'tr "\000" "\n" < "$2"',
            'python3': 'echo "AMDA0202 OCTEON_TX XGS_3300 12"',
            'kldstat': '[ "$3" = pci/octep ]',
            # four front ports, two of them with link, and the addresses an ifconfig shows
            'ifconfig': ('[ "$1" = -l ] && { echo "igb0 oxp0 oxp1 oxp2 oxp3 lo0 oxmgmt0"; exit 0; }\n'
                         'echo "$1: flags=8843<UP> mtu 1500"\necho "\tinet 192.0.2.17 netmask 0xffffff00"\n'
                         'echo "\tether de:ad:be:ef:00:01"\n'
                         'case "$1" in oxp0|oxp3) echo "\tstatus: active" ;; *) echo "\tstatus: no carrier" ;; esac'),
        }
        for name, body in stubs.items():
            path = os.path.join(bin_, name)
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                f.write('#!/bin/sh\n%s\n' % body)
            os.chmod(path, 0o755)
        self.write('kernel', '\0\0%s\n\0' % NEW)
        self.write('modules/octep.ko', 'ELF\n')
        self.write('modules/octep.ko.kernel', NEW + '\n')
        self.write('modules/octep.ko.prev.kernel', OLD + '\n')
        self.write('result', 'module=/boot/modules/octep.ko\nresult=ok\nmessage=matches the kernel to follow\n'
                             'target=%s\nat=%d\nbuilt_at=%d\n' % (NEW, TAKEN, BUILT))
        self.write('verify.sh', 'cat; echo "== summary =="; echo "  10 passed, 0 failed, 1 worth a look"\n'
                                'echo "  The chain is intact."\nexit 0\n')
        self.env = dict(os.environ, STANDINS=bin_, VERIFY=self.path('verify.sh'), MODELS=self.path('models.py'),
                        RESULT=self.path('result'), MODDIR=self.path('modules'), KERNEL=self.path('kernel'))

    def path(self, name):
        return os.path.join(self.dir, name)

    def write(self, name, text):
        with open(self.path(name), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)

    def collect(self):
        with open(COLLECT, encoding='utf-8') as script:
            # as ssh runs it: the script on standard input, with whatever follows it there
            p = subprocess.run(['sh', '-s'], input=script.read() + '\necho THE-REST-OF-STDIN\n', env=self.env,
                               capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout

    def test_what_it_reads(self):
        out = self.collect()
        rec = ru.parse(out)
        self.assertEqual({k: rec[k] for k in ('opnsense', 'freebsd', 'kern_version', 'kern_osreldate', 'boot_kernel',
                                              'booted', 'assembly', 'family', 'model', 'driver', 'module_stamp',
                                              'module_prev_stamp', 'module_loaded', 'heartbeat', 'ports',
                                              'ports_active', 'follow_result', 'follow_target', 'follow_built_at',
                                              'verify_exit')},
                         {'opnsense': 'OPNsense 26.7.10p1 (amd64)', 'freebsd': '15.1-RELEASE-p7', 'kern_version': NEW,
                          'kern_osreldate': '1501000', 'boot_kernel': NEW, 'booted': str(BOOTED),
                          'assembly': 'AMDA0202', 'family': 'OCTEON_TX', 'model': 'XGS 3300', 'driver': 'octep',
                          'module_stamp': NEW, 'module_prev_stamp': OLD, 'module_loaded': '1', 'heartbeat': 'alive',
                          'ports': '4', 'ports_active': '2', 'follow_result': 'ok', 'follow_target': NEW,
                          'follow_built_at': str(BUILT), 'verify_exit': '0'})
        self.assertEqual(rec['summary'], (10, 0, 1))
        self.assertTrue(rec['intact'])
        self.assertEqual(ru.judge(rec), [])

    def test_no_address_and_nothing_taken_from_standard_input(self):
        out = self.collect()
        for private in ('192.0.2.17', 'de:ad:be:ef:00:01', 'igb0', 'oxmgmt0'):
            self.assertNotIn(private, out)
        # verify.sh is given nothing to read, and the rest of the input is run, not swallowed
        self.assertNotIn('echo THE-REST-OF-STDIN', out)
        self.assertTrue(out.rstrip().endswith('THE-REST-OF-STDIN'), out[-200:])


if __name__ == '__main__':
    unittest.main(verbosity=2)
