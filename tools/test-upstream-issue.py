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
"""tools/upstream-issue.py: the issue upstream.yml raises asks for nothing an appliance does by itself and
says what to check, and the issues it closes are its own, of a release compat.json has reached, of one a
newer release has overtaken, or an older one of the new release's - never one of a release still ahead of
the record, the one the run raised, nor anyone else's. And upstream.yml's step that compares the tags with
compat.json, run with gh stood in for: it raises an issue for a later release only.

    python3 tools/test-upstream-issue.py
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
TOOL = os.path.join(HERE, 'upstream-issue.py')
spec = importlib.util.spec_from_file_location('upstream_issue', TOOL)
ui = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ui)

SOURCE = '9d35d0d196e41162383d4b3d72057e8c7a57e7a4'
DIFF = '- **No header a driver includes changed.**\n'


class Body(unittest.TestCase):

    def test_the_title_the_workflow_has_always_used(self):
        # the open issue is found by it: a new title would open a second one beside #1243
        self.assertEqual(ui.title('26.7.10', '26.7.9'), 'OPNsense 26.7.10 is out; this is verified against 26.7.9')

    def test_it_asks_for_nothing_by_hand(self):
        body = ui.body('26.7.10', '26.7.9', DIFF, SOURCE)
        for by_hand in ('build.sh', 'install.sh', 'reload.sh', 'update `compat.json`', 'Restart the coprocessor'):
            self.assertNotIn(by_hand, body)
        self.assertIn('Nothing is built, installed or reloaded by hand', body)
        self.assertIn('sends the next boot to `/boot/kernel.old`', body)

    def test_it_says_what_to_check_with_the_kernel_to_expect(self):
        body = ui.body('26.7.10', '26.7.9', DIFF, SOURCE)
        self.assertIn('1. `sysctl -n kern.version` names the new kernel - expected to end in `-9d35d0d196e4 SMP`, the '
                      'commit the tag 26.7.10 names in github.com/opnsense/src - and not the one before it', body)
        self.assertIn('3. `sh /usr/local/opnsense/scripts/npuctl/verify.sh` ends with "The chain is intact."', body)
        self.assertIn('tools/record-update.py', body)
        self.assertIn('moves `upstream_release` to 26.7.10 once every board', body)

    def test_the_kernel_s_sources_as_read_or_that_they_were_not(self):
        self.assertIn(DIFF.strip(), ui.body('26.7.10', '26.7.9', DIFF, SOURCE))
        body = ui.body('26.7.10', '26.7.9', '', None)
        self.assertIn('Not read this time', body)
        self.assertNotIn('expected to end in', body)

    def test_the_plugins_as_read_or_that_they_were_not(self):
        lines = '23 of 24 plugins hold against OPNsense 26.7.10.\n\n- **os-quota**: 1 of 54 entries no longer hold:\n'
        body = ui.body('26.7.10', '26.7.9', DIFF, SOURCE, lines)
        self.assertIn('**The plugins, read against 26.7.10**', body)
        self.assertIn(lines.strip(), body)
        # after the kernel's sources, before what to check on an appliance
        self.assertLess(body.index(DIFF.strip()), body.index(lines.strip()))
        self.assertLess(body.index(lines.strip()), body.index('**After the update, on an appliance**'))
        self.assertIn('Not checked this time', ui.body('26.7.10', '26.7.9', DIFF, SOURCE))

    def test_the_plugins_read_from_either_list_of_the_family(self):
        with tempfile.TemporaryDirectory() as tmp:
            family = os.path.join(tmp, 'family.json')
            with open(family, 'w', encoding='utf-8') as f:
                json.dump({'repositories': [{'name': 'os-xgs-npu', 'kind': 'drivers'},
                                            {'name': 'os-quota', 'kind': 'plugin'},
                                            {'name': 'os-sandbox', 'kind': 'plugin', 'built': False},
                                            {'name': 'os-theme-xgs', 'kind': 'theme'}]}, f)
            self.assertEqual(ui.plugins(family), ['os-quota', 'os-sandbox'])
            listed = os.path.join(tmp, 'plugins.py')
            with open(listed, 'w', encoding='utf-8') as f:
                f.write("X = 1\nPLUGINS = [\n    ('opnsense-arabic', '/a', 'b'),\n    ('os-fanctl', '/c', 'd'),\n"
                        "    ('os-quota', '/e', 'f'),\n]\nOWNER = 'x'\n")
            self.assertEqual(ui.plugins(listed), ['os-fanctl', 'os-quota'])
        # what upstream.yml reads today: the repository's own list
        self.assertIn('os-quota', ui.plugins(os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'plugins.py')))

    def test_a_release_that_breaks_every_plugin_stays_under_github_s_limit(self):
        # 24 plugins, five long entries each, as contract-check.py's --markdown writes them
        lines = '0 of 24 plugins hold against OPNsense 26.7.10.\n\n' + '\n'.join(
            '- **os-p%d**: 60 of 61 entries no longer hold:\n' % i +
            '\n'.join('  - classes `OPNsense\\Base\\X%d`: %s' % (j, 'no such class ' * 40) for j in range(5)) +
            '\n  - and 55 more, in the run\'s log' for i in range(24))
        body = ui.body('26.7.10', '26.7.9', DIFF, SOURCE, lines)
        self.assertLessEqual(len(body), ui.LIMIT)
        # a line a plugin still, without its entries, and where they are
        self.assertEqual(body.count('- **os-p'), 24)
        self.assertNotIn('OPNsense\\Base\\X0', body)
        self.assertIn("Each entry that no longer holds is in the run's log.", body)
        self.assertIn(DIFF.strip(), body)
        # and a kernel diff past the limit as well: both cut, and said so
        body = ui.body('26.7.10', '26.7.9', 'a changed line\n' * 8000, SOURCE, lines)
        self.assertLessEqual(len(body), ui.LIMIT)
        self.assertIn("(cut here: the rest is in the run's log)", body)
        self.assertIn('**After the update, on an appliance**', body)
        # a body that fits is left as it is
        self.assertEqual(ui.body('26.7.10', '26.7.9', DIFF, SOURCE, 'short'),
                         ui.compose('26.7.10', '26.7.9', DIFF, SOURCE, 'short'))

    def test_the_command_line_reads_the_plugins_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'contracts.md')
            with open(path, 'w', encoding='utf-8') as f:
                f.write('24 of 24 plugins hold against OPNsense 26.7.10.\n')
            p = subprocess.run([sys.executable, TOOL, 'body', '--latest', '26.7.10', '--tested', '26.7.9',
                                '--contracts', path], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn('24 of 24 plugins hold against OPNsense 26.7.10.', p.stdout)
            p = subprocess.run([sys.executable, TOOL, 'body', '--latest', '26.7.10', '--tested', '26.7.9',
                                '--contracts', os.path.join(tmp, 'none.md')], capture_output=True, text=True,
                               encoding='utf-8')
            self.assertIn('Not checked this time', p.stdout)


class Tidy(unittest.TestCase):

    ISSUES = [
        {'number': 1179, 'title': 'OPNsense 26.7.9 is out; this is verified against 26.7.8'},
        {'number': 1243, 'title': 'OPNsense 26.7.10 is out; this is verified against 26.7.9'},
        {'number': 1193, 'title': 'XGS2100'},
    ]

    def test_nothing_while_the_record_is_behind(self):
        self.assertEqual(ui.tidy(self.ISSUES[1:], '26.7.9'), [])

    def test_the_release_compat_json_has_reached_and_any_before_it(self):
        closing = ui.tidy(self.ISSUES, '26.7.10', since='0123456789abcdef')
        self.assertEqual([n for n, _ in closing], [1179, 1243])
        self.assertEqual(closing[1][1], 'compat.json records OPNsense 26.7.10 since 0123456789ab: every board it '
                                        'lists has been seen to run that release\'s kernel, or a later one, with its '
                                        'driver built for it. Closed by the upstream workflow.')

    def test_a_release_a_newer_one_has_overtaken(self):
        issues = self.ISSUES[1:] + [{'number': 1250, 'title': 'OPNsense 26.7.11 is out; this is verified against '
                                                              '26.7.9'}]
        closing = ui.tidy(issues, '26.7.9', latest='26.7.11', new=1250)
        self.assertEqual(closing, [(1243, 'OPNsense 26.7.11 is out since, and #1250 follows it from here: an '
                                          'appliance updated now takes 26.7.11. Closed by the upstream workflow.')])

    def test_not_overtaken_without_the_newer_one_s_issue(self):
        self.assertEqual(ui.tidy(self.ISSUES[1:], '26.7.9', latest='26.7.11'), [])

    def test_releases_compare_as_numbers(self):
        # 26.7.10 is after 26.7.9, although "26.7.10" < "26.7.9" as text
        self.assertEqual(ui.tidy([{'number': 1, 'title': 'OPNsense 26.7.10 is out; this is verified against 26.7.9'}],
                                 '26.7.9'), [])
        self.assertEqual([n for n, _ in ui.tidy([{'number': 2, 'title': 'OPNsense 26.7.9 is out; this is verified '
                                                                        'against 26.7.8'}], '26.7.10')], [2])

    def test_as_the_workflow_runs_it(self):
        p = subprocess.run([sys.executable, TOOL, 'tidy', '--tested', '26.7.10', '--since', 'abcdef0123456789'],
                           input=json.dumps(self.ISSUES), capture_output=True, text=True, check=True)
        lines = [json.loads(line) for line in p.stdout.splitlines()]
        self.assertEqual([x['number'] for x in lines], [1179, 1243])
        self.assertTrue(all('since abcdef012345' in x['comment'] for x in lines))

    def test_the_issue_this_run_raised_or_found_is_never_closed(self):
        # a record ahead of the newest tag: the run that raised it would close it, and raise it again
        # the next day
        issue = [{'number': 1300, 'title': 'OPNsense 26.7.10 is out; this is verified against 26.7.11'}]
        self.assertEqual(ui.tidy(issue, '26.7.11', latest='26.7.10', new=1300), [])

    def test_an_older_issue_of_the_same_release_goes_for_the_new_one(self):
        # upstream_release moved from 26.7.8 to 26.7.9 while 26.7.10's issue was open: the next run
        # finds no issue titled "... against 26.7.9" and opens one
        issues = [{'number': 1243, 'title': 'OPNsense 26.7.10 is out; this is verified against 26.7.8'},
                  {'number': 1301, 'title': 'OPNsense 26.7.10 is out; this is verified against 26.7.9'}]
        self.assertEqual(ui.tidy(issues, '26.7.9', latest='26.7.10', new=1301),
                         [(1243, 'compat.json records OPNsense 26.7.9 now, and #1301 follows 26.7.10 from there. '
                                 'Closed by the upstream workflow.')])
        # and none of them without the new one's issue
        self.assertEqual(ui.tidy(issues, '26.7.9', latest='26.7.10'), [])


class Newer(unittest.TestCase):
    """Whether the latest tag is a later release than the one compat.json records - and the
    workflow's step that asks it, run as the workflow runs it, with gh's tag list stood in for."""

    def test_only_a_later_release_is_newer(self):
        for latest, tested, answer in (('26.7.10', '26.7.9', True), ('26.7.9', '26.7.10', False),
                                       ('26.7.10', '26.7.10', False), ('26.7.1', '26.7', True),
                                       ('27.1', '26.7.12', True), ('v26.7.10', '26.7.10', False)):
            self.assertIs(ui.newer(latest, tested), answer, (latest, tested))
        p = subprocess.run([sys.executable, TOOL, 'newer', '--latest', '26.7.9', '--tested', '26.7.11'],
                           capture_output=True, text=True, check=True)
        self.assertEqual(p.stdout, 'no\n')

    def compare(self, tags, upstream_release):
        """GITHUB_OUTPUT of upstream.yml's compare step: compat.json recording upstream_release, the tags
        the ones opnsense/core publishes"""
        with open(os.path.join(HERE, '..', '.github', 'workflows', 'upstream.yml'), encoding='utf-8') as f:
            lines = f.read().split('\n')
        at = lines.index('      - name: Compare the latest OPNsense release with compat.json')
        at = next(i for i in range(at, len(lines)) if lines[i].strip() == 'run: |')
        step = []
        for line in lines[at + 1:]:
            if line.strip() and not line.startswith(' ' * 10):
                break
            step.append(line[10:])
        with tempfile.TemporaryDirectory(prefix='upstream-compare-') as tmp:
            os.makedirs(os.path.join(tmp, 'tools'))
            os.makedirs(os.path.join(tmp, 'bin'))
            shutil.copyfile(TOOL, os.path.join(tmp, 'tools', 'upstream-issue.py'))
            with open(os.path.join(tmp, 'compat.json'), 'w', encoding='utf-8') as f:
                json.dump({'opnsense': upstream_release, 'upstream_release': upstream_release}, f)
            stubs = {'gh': 'printf "%%s\\n" %s' % ' '.join(tags),
                     'python3': 'exec "%s" "$@"' % sys.executable.replace('\\', '/')}
            for name, body in stubs.items():
                with open(os.path.join(tmp, 'bin', name), 'w', encoding='utf-8', newline='\n') as f:
                    f.write('#!/bin/sh\n%s\n' % body)
                os.chmod(os.path.join(tmp, 'bin', name), 0o755)
            with open(os.path.join(tmp, 'step.sh'), 'w', encoding='utf-8', newline='\n') as f:
                f.write('\n'.join(step) + '\n')
            out = os.path.join(tmp, 'output')
            env = dict(os.environ, GITHUB_OUTPUT=out, GH_TOKEN='')
            env['PATH'] = os.path.join(tmp, 'bin') + os.pathsep + env['PATH']
            p = subprocess.run(['sh', 'step.sh'], cwd=tmp, env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(out, encoding='utf-8') as f:
                return dict(line.split('=', 1) for line in f.read().splitlines())

    def test_the_workflow_raises_for_a_later_release_only(self):
        self.assertEqual(self.compare(['27.1.a', '26.7.10', '26.7.9', '26.7'], '26.7.9'),
                         {'tested': '26.7.9', 'read': 'yes', 'moved': 'yes', 'latest': '26.7.10'})
        # a record written ahead of the newest tag, or a tag list read short
        self.assertEqual(self.compare(['26.7.10', '26.7.9'], '26.7.11'),
                         {'tested': '26.7.11', 'read': 'yes', 'moved': 'no'})
        self.assertEqual(self.compare(['26.7.9', '26.7.8'], '26.7.9'),
                         {'tested': '26.7.9', 'read': 'yes', 'moved': 'no'})


if __name__ == '__main__':
    unittest.main(verbosity=2)
