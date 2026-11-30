#!/usr/bin/env python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
#
"""The issue .github/workflows/upstream.yml raises when OPNsense releases a version compat.json does not
record, and which of its issues it closes.

    upstream-issue.py title --latest 26.7.10 --tested 26.7.9
    upstream-issue.py body  --latest 26.7.10 --tested 26.7.9 [--diff kernel-diff.md] [--source <commit>]
    upstream-issue.py tidy  --tested 26.7.10 [--latest 26.7.11 --new 1250] [--since <commit>] < issues.json

tidy reads the open issues the workflow opened (gh issue list --json number,title) and prints one JSON
object a line, {"number": N, "comment": "..."}, for each to close: one of a release compat.json has
reached, and one of a release a newer one has overtaken, where the newer one's issue is given.

WHY. Until 2026-12-01 the issue asked for the follow by hand - build.sh, install.sh, the coprocessor
restarted with reload.sh, verify.sh, then "update compat.json" - which the appliances had long done by
themselves: on the second XGS 3300 the update to 26.7.10 (issue 1243) was followed with nothing done by
hand. It says now what an appliance does by itself, what the new kernel changed for the drivers, what
to check after the update and how the record is written; and it closes itself once compat.json has
caught up, where a person closed it before.
"""
import argparse
import json
import re
import sys

TITLE = 'OPNsense %s is out; this is verified against %s'
TITLED = re.compile(r'^OPNsense (\S+) is out; this is verified against (\S+)$')
REPO = 'https://github.com/AbdelmonemAwad/os-xgs-npu'


def key(version):
    """26.7.10 as (26, 7, 10), to compare as releases compare"""
    return tuple(int(n) for n in re.findall(r'\d+', version or ''))


def title(latest, tested):
    return TITLE % (latest, tested)


def body(latest, tested, diff=None, source=None):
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


def tidy(issues, tested, latest=None, new=None, since=None):
    """[(number, comment)] of the issues to close"""
    closing = []
    for issue in issues:
        m = TITLED.match(issue.get('title') or '')
        if not m:
            continue
        number, release = issue['number'], m.group(1)
        if key(release) <= key(tested):
            closing.append((number, 'compat.json records OPNsense %s%s: every board it lists has been seen to run '
                                    'that release\'s kernel, or a later one, with its driver built for it. Closed '
                                    'by the upstream workflow.' % (tested, ' since %s' % since[:12] if since else '')))
        elif latest and new and number != new and key(release) < key(latest):
            closing.append((number, 'OPNsense %s is out since, and #%s follows it from here: an appliance updated '
                                    'now takes %s. Closed by the upstream workflow.' % (latest, new, latest)))
    return closing


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('what', choices=('title', 'body', 'tidy'))
    ap.add_argument('--latest')
    ap.add_argument('--tested', required=True)
    ap.add_argument('--diff', help="tools/kernel-diff.py's output")
    ap.add_argument('--source', help="the commit of the new release's kernel in github.com/opnsense/src")
    ap.add_argument('--new', type=int, help="the number of the new release's issue")
    ap.add_argument('--since', help='the commit that last changed compat.json')
    args = ap.parse_args(argv)
    if args.what == 'title':
        print(title(args.latest, args.tested))
    elif args.what == 'body':
        diff = None
        if args.diff:
            try:
                with open(args.diff, encoding='utf-8') as f:
                    diff = f.read()
            except OSError:
                diff = None
        sys.stdout.write(body(args.latest, args.tested, diff, args.source))
    else:
        for number, comment in tidy(json.load(sys.stdin), args.tested, args.latest, args.new, args.since):
            print(json.dumps({'number': number, 'comment': comment}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
