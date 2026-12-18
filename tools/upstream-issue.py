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
"""The issue .github/workflows/upstream.yml raises when OPNsense releases a version compat.json does not
record, and which of its issues it closes.

    upstream-issue.py newer --latest 26.7.10 --tested 26.7.9
    upstream-issue.py title --latest 26.7.10 --tested 26.7.9
    upstream-issue.py body  --latest 26.7.10 --tested 26.7.9 [--diff kernel-diff.md] [--source <commit>]
                            [--contracts contracts.md]
    upstream-issue.py tidy  --tested 26.7.10 [--latest 26.7.11 --new 1250] [--since <commit>] < issues.json
    upstream-issue.py plugins --list family.json

newer prints yes where the latest release is a later one than the one compat.json records, and no
otherwise - also where it is an earlier one, which a short tag list or a record written ahead of the
newest tag gives: an issue raised then would be closed by the same run, as of a release compat.json has
reached, and raised again the next day. tidy reads the open issues the workflow opened (gh issue list
--json number,title) and prints one JSON object a line, {"number": N, "comment": "..."}, for each to
close: one of a release compat.json has reached; and, where the new release's issue is given, one of a
release a newer one has overtaken, and an older one of the same release - never the new one itself.

WHY. Until 2026-11-30 the issue asked for the follow by hand - build.sh, install.sh, the coprocessor
restarted with reload.sh, verify.sh, then "update compat.json" - which the appliances had long done by
themselves: on the second XGS 3300 the update to 26.7.10 (issue 1243) was followed with nothing done by
hand. It says now what an appliance does by itself, what the new kernel changed for the drivers, what
to check after the update and how the record is written; and it closes itself once compat.json has
caught up, where a person closed it before.

THE PLUGINS (since 2026-12-01). The kernel is not all a release changes: a plugin relies on OPNsense's
files, classes, configd actions, hooks and templates, and a release that renamed one broke the plugin
with nobody told but its owners. --contracts puts in the issue what tools/contract-check.py found when
upstream.yml read every plugin's contract.json against the new release's trees: a line a plugin, and
each entry that no longer holds. plugins prints the plugins it reads, a name a line, from the file that
lists the family.

THE SIZE. GitHub refuses an issue whose body is over 65,536 characters, and a release that breaks a base
class breaks every plugin at once; gh issue create would then fail and no issue be raised at all, the
kernel's included. The body is kept under LIMIT: past it, the plugins' section keeps a line a plugin
without its entries, and then each section is cut, saying the rest is in the run's log.
"""
import argparse
import json
import re
import sys

TITLE = 'OPNsense %s is out; this is verified against %s'
LIMIT = 60000
CUT = '\n\n(cut here: the rest is in the run\'s log)\n'
TITLED = re.compile(r'^OPNsense (\S+) is out; this is verified against (\S+)$')
REPO = 'https://github.com/AbdelmonemAwad/os-xgs-npu'


def key(version):
    """26.7.10 as (26, 7, 10), to compare as releases compare"""
    return tuple(int(n) for n in re.findall(r'\d+', version or ''))


def title(latest, tested):
    return TITLE % (latest, tested)


def summary(contracts):
    # the plugins' section with a line a plugin and none of the entries under it
    return '\n'.join(line for line in contracts.splitlines() if not line.startswith('  ')) + \
        '\n\nEach entry that no longer holds is in the run\'s log.\n'


def cut(text, room):
    return text if len(text) <= room else text[:max(room - len(CUT), 0)].rstrip() + CUT


def body(latest, tested, diff=None, source=None, contracts=None):
    text = compose(latest, tested, diff, source, contracts)
    if len(text) <= LIMIT:
        return text
    contracts = summary(contracts or '') if (contracts or '').strip() else contracts
    text = compose(latest, tested, diff, source, contracts)
    if len(text) <= LIMIT:
        return text
    # what is left for the two sections, shared alike
    rest = len(compose(latest, tested, '-', source, '-')) - 2
    room = max((LIMIT - rest) // 2, 1000)
    return compose(latest, tested, cut((diff or '').strip(), room) if (diff or '').strip() else diff, source,
                   cut((contracts or '').strip(), room) if (contracts or '').strip() else contracts)


def compose(latest, tested, diff=None, source=None, contracts=None):
    out = []
    say = out.append
    say('OPNsense **%s** is out. `compat.json` records **%s**: the release whose kernel every board it lists '
        'has been seen to run, with its driver built for that kernel.' % (latest, tested))
    say('')
    say('**What an appliance does by itself.** An update from System: Firmware installs the release\'s kernel '
        'in `/boot/kernel` and reboots. Before that reboot os-xgs-npu\'s kernel follower '
        '(`install/kernel-follow.sh`) rebuilds the driver against the new kernel\'s own sources - in its '
        'five-minute run, or in the reboot\'s stop hook, which holds the reboot until the build is done, for '
        'ten minutes at most. Before it fetches anything it sends the next boot to `/boot/kernel.old`, which '
        'the installed driver is built for, and it lets that go once the new build is installed: an appliance '
        'whose build could not finish comes up one kernel behind, with its front ports, and builds again from '
        'there. Nothing is built, installed or reloaded by hand '
        '([measured](%s/blob/main/docs/measurements/xgs3300.md#a-kernel-update-must-not-cost-the-front-ports)).'
        % REPO)
    say('')
    say('**The new kernel\'s sources, read against the drivers** (`tools/kernel-diff.py`)')
    say('')
    say((diff or '').strip() or 'Not read this time: the run could not fetch them. The drivers are rebuilt for '
        'the new kernel on every appliance whatever it would have said.')
    say('')
    say('**The plugins, read against %s** (`tools/contract-check.py`: each plugin\'s `contract.json` - the files, '
        'classes and methods, configd actions, hooks, templates and database columns of OPNsense\'s it relies on - '
        'against opnsense/core and opnsense/plugins at the tag, and its PHP loaded against them)' % latest)
    say('')
    say((contracts or '').strip() or 'Not checked this time: the run could not fetch the trees or the plugins. A '
        'plugin\'s own checks still run against the release `compat.json` records.')
    say('')
    say('**After the update, on an appliance**')
    say('')
    ending = (' - expected to end in `-%s SMP`, the commit the tag %s names in github.com/opnsense/src -'
              % (source[:12], latest) if source else '')
    say('1. `sysctl -n kern.version` names the new kernel%s and not the one before it, which is what a boot sent '
        'to `/boot/kernel.old` runs.' % ending)
    say('2. The driver\'s stamp is the same line: `cat /boot/modules/octep.ko.kernel` on the OCTEON TX family, '
        '`cat /boot/modules/npuep.ko.kernel` on the ARMADA one.')
    say('3. `sh /usr/local/opnsense/scripts/npuctl/verify.sh` ends with "The chain is intact.", 0 failed.')
    say('4. The front ports that had link before the update have it after.')
    say('')
    say('**How this issue closes.** On the project\'s appliances `tools/collect-update-record.sh` is run before '
        'and after the update, and `tools/record-update.py` writes `compat.json`, the badges and the machine '
        'pages from what each appliance reports - or refuses, and says why, where one of the four above does '
        'not hold. It moves `upstream_release` to %s once every board in `compat.json` runs that release\'s '
        'kernel, and this workflow then closes this issue.' % latest)
    return '\n'.join(out) + '\n'


def newer(latest, tested):
    """whether latest is a later release than tested - not merely another one"""
    return key(latest) > key(tested)


def tidy(issues, tested, latest=None, new=None, since=None):
    """[(number, comment)] of the issues to close - never new, the one this run raised or found open.

    One of a release compat.json has reached; and, where the new one is given, one of a release it
    has overtaken, or one of its own release raised against an older record: its title says "verified
    against" the release compat.json recorded then, so when upstream_release moves to a release in
    between, the next run finds no issue of that title and opens one beside it, and the older one goes."""
    closing = []
    for issue in issues:
        m = TITLED.match(issue.get('title') or '')
        if not m:
            continue
        number, release = issue['number'], m.group(1)
        if new and number == new:
            continue
        if key(release) <= key(tested):
            closing.append((number, 'compat.json records OPNsense %s%s: every board it lists has been seen to run '
                                    'that release\'s kernel, or a later one, with its driver built for it. Closed '
                                    'by the upstream workflow.' % (tested, ' since %s' % since[:12] if since else '')))
        elif latest and new and key(release) < key(latest):
            closing.append((number, 'OPNsense %s is out since, and #%s follows it from here: an appliance updated '
                                    'now takes %s. Closed by the upstream workflow.' % (latest, new, latest)))
        elif latest and new and key(release) == key(latest):
            closing.append((number, 'compat.json records OPNsense %s now, and #%s follows %s from there. Closed by '
                                    'the upstream workflow.' % (tested, new, latest)))
    return closing


def plugins(path):
    """the plugins whose contracts upstream.yml reads, from the file that lists the family: family.json's
    repositories of the kind plugin, or plugins.py's PLUGINS, its os-* names"""
    with open(path, encoding='utf-8') as f:
        text = f.read()
    if path.endswith('.json'):
        return [r['name'] for r in json.loads(text).get('repositories', []) if r.get('kind') == 'plugin']
    m = re.search(r'^PLUGINS = \[(.*?)^\]', text, re.M | re.S)
    return re.findall(r"\('(os-[\w-]+)'", m.group(1)) if m else []


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                 epilog='upstream-issue.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)',
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('newer', 'title', 'body', 'tidy', 'plugins'))
    ap.add_argument('--latest')
    ap.add_argument('--tested')
    ap.add_argument('--list', help='plugins: family.json, or src/opnsense/scripts/xgs/plugins.py')
    ap.add_argument('--diff', help="tools/kernel-diff.py's output")
    ap.add_argument('--source', help="the commit of the new release's kernel in github.com/opnsense/src")
    ap.add_argument('--contracts', help="tools/contract-check.py's --markdown, the plugins read against the release")
    ap.add_argument('--new', type=int, help="the number of the new release's issue")
    ap.add_argument('--since', help='the commit that last changed compat.json')
    args = ap.parse_args(argv)
    if args.what == 'plugins':
        for name in plugins(args.list):
            print(name)
        return 0
    if not args.tested:
        ap.error('--tested is needed by %s' % args.what)
    if args.what == 'newer':
        print('yes' if newer(args.latest, args.tested) else 'no')
    elif args.what == 'title':
        print(title(args.latest, args.tested))
    elif args.what == 'body':
        diff, contracts = None, None
        if args.diff:
            try:
                with open(args.diff, encoding='utf-8') as f:
                    diff = f.read()
            except OSError:
                diff = None
        if args.contracts:
            try:
                with open(args.contracts, encoding='utf-8') as f:
                    contracts = f.read()
            except OSError:
                contracts = None
        sys.stdout.write(body(args.latest, args.tested, diff, args.source, contracts))
    else:
        for number, comment in tidy(json.load(sys.stdin), args.tested, args.latest, args.new, args.since):
            print(json.dumps({'number': number, 'comment': comment}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
