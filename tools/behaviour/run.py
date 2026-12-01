#!/usr/bin/env python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
#
"""A plugin's behaviour tests, run on an appliance: what OPNsense does that the plugin relies on and that no
file of either shows - the direction a counter counts in, what a pf table holds, Unbound's blocklist, the
captive portal's accounting. A new OPNsense can change any of them with every file the plugin reads still
where it was. docs/behaviour-tests.md says how a plugin writes one.

    tools/behaviour/run.py <plugin tree> <box>               every tests/behaviour/*.sh of the tree
    tools/behaviour/run.py <plugin tree> <box> --only NAME   one of them (NAME without .sh; repeatable)
    tools/behaviour/run.py --check <plugin tree>             the tests' headers and syntax, no box

<box> is what ssh is given: a name from ~/.ssh/config, or user@host. --ssh replaces the ssh command
(default: ssh -o BatchMode=yes -o ConnectTimeout=20), and --local runs every step here with sh instead,
the box then only a label: for a run on the appliance itself.

Each test is sent as `env STEP=<step> BEHAVIOUR=<name> sh -s` with its text on standard input - an
appliance's root shell is csh, and that line is all it is asked to read - three times, in the order
lab-box.sh's STEP=state, keep and restore set:

  state    reads the box, and keeps what restore will need. Exit 0: the box has what the test needs.
           Exit 2: it does not - the test is SKIPPED and nothing else is sent.
  test     makes the state, measures, judges. Exit 0: the behaviour is the one the plugin relies on.
           Exit 1: it is not. Anything else, or no answer within --timeout: it could not be measured.
  restore  puts the box back as state found it. Sent after every test that was started, whatever the
           test answered, timed out included.

Before state and after restore a few lines read the box: the checksum of config.xml (--conf), the
OPNsense version and the plugin's installed.json. A config.xml that restore did not put back fails the
test even where the behaviour held.

Printed: one line per test - PASS, FAIL or SKIP, the plugin and the test, and the last line the test
printed, or why it failed - then the summary in JSON (also to --json FILE). --log DIR keeps every step's
whole output. Exit 0 when every test passed, 1 when one failed, 3 when none failed and one was skipped,
2 for a usage error.
"""
import argparse
import datetime
import glob
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time

SSH = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=20']
CONF = '/conf/config.xml'
STEPS = ('state', 'test', 'restore')
# A test's header: a comment block after the shebang, one "# key: value" line each, a value carried on
# to lines indented by two spaces or more after the '#'.
REQUIRED = ('behaviour', 'needs', 'restore')
OPTIONAL = ('relies',)
KEY = re.compile(r'^#\s*([a-z]+):\s*(.*)$')
MORE = re.compile(r'^#\s{2,}(\S.*)$')
NAME = re.compile(r'^[a-z0-9][a-z0-9-]*$')
SAFE = re.compile(r'^[A-Za-z0-9_./-]+$')
CASE = re.compile(r'^\s*(state|test|restore)\)', re.M)
SKIPPED = 2
# ssh's own exit when it could not reach the box or the remote command could not start
SSH_FAILED = 255

# What is read before state and after restore. Sent to sh, not to the root shell.
LOOK = r'''
if [ -f "$CONF" ]; then echo "conf: $(cksum < "$CONF")"; else echo "conf: none"; fi
v=$(opnsense-version 2>/dev/null) || v="not OPNsense: $(uname -sr)"
echo "opnsense: $v"
if [ -f "/usr/local/share/$PLUGIN/installed.json" ]; then
	echo "plugin: $(tr -s '\n\t ' '   ' < "/usr/local/share/$PLUGIN/installed.json")"
else
	echo "plugin: not installed"
fi
'''


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def header(text):
    """{key: value} of a test's header."""
    out = {}
    last = None
    for i, line in enumerate(text.splitlines()):
        if i == 0 and line.startswith('#!'):
            continue
        if not line.startswith('#'):
            break
        m = KEY.match(line)
        if m and m.group(1) in REQUIRED + OPTIONAL:
            last = m.group(1)
            out[last] = m.group(2).strip()
            continue
        m = MORE.match(line)
        if m and last:
            out[last] = (out[last] + ' ' + m.group(1).strip()).strip()
            continue
        last = None
    return out


def problems(path, text):
    """What is wrong with a test before it is sent anywhere: [] when nothing."""
    out = []
    name = os.path.basename(path)[:-3]
    if not NAME.match(name):
        out.append('its name must be lower-case letters, digits and dashes')
    if not text.startswith('#!/bin/sh'):
        out.append('it must start with #!/bin/sh')
    head = header(text)
    for key in REQUIRED:
        if not head.get(key):
            out.append('its header has no "# %s:" line' % key)
    steps = set(CASE.findall(text))
    for step in STEPS:
        if step not in steps:
            out.append('it has no %s) case' % step)
    parsed = subprocess.run(['sh', '-n'], input=text.encode(), stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)
    if parsed.returncode != 0:
        out.append('sh -n: ' + parsed.stdout.decode('utf-8', 'replace').strip().replace('\n', ' '))
    return out


def tests_of(tree, only=None):
    found = sorted(glob.glob(os.path.join(tree, 'tests', 'behaviour', '*.sh')))
    if only:
        found = [p for p in found if os.path.basename(p)[:-3] in only]
    return found


def plugin_of(tree):
    """os-<PLUGIN_NAME> from the tree's Makefile, or the tree's directory name."""
    try:
        with open(os.path.join(tree, 'Makefile'), encoding='utf-8') as f:
            for line in f:
                m = re.match(r'^PLUGIN_NAME\s*=\s*(\S+)', line)
                if m:
                    return 'os-' + m.group(1)
    except OSError:
        pass
    return os.path.basename(os.path.abspath(tree))


class Box:
    """Where the steps go: over ssh, or to sh here."""

    def __init__(self, name, ssh=None, local=False, timeout=300):
        self.name = name
        self.ssh = ssh or SSH
        self.local = local
        self.timeout = timeout

    def send(self, text, env, timeout=None):
        """(exit, output) of text run by sh -s with env on the box; exit None when it timed out."""
        for k, v in env.items():
            if not SAFE.match(v):
                raise ValueError('%s=%r: not a plain value' % (k, v))
        if self.local:
            cmd, child_env = ['sh', '-s'], dict(os.environ, **env)
        else:
            line = 'env ' + ' '.join('%s=%s' % kv for kv in sorted(env.items())) + ' sh -s'
            cmd, child_env = self.ssh + [self.name, line], None
        # A session of its own, so a timeout takes whatever the step started on this side with it.
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             env=child_env, start_new_session=hasattr(os, 'killpg'))
        try:
            out, _ = p.communicate(text.encode(), timeout=timeout or self.timeout)
            return p.returncode, out.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired:
            if hasattr(os, 'killpg'):
                os.killpg(p.pid, signal.SIGKILL)
            else:
                p.kill()
            out, _ = p.communicate()
            return None, out.decode('utf-8', 'replace')

    def look(self, plugin, conf):
        """{'conf', 'opnsense', 'plugin'} as the box answers, or {} when it did not."""
        rc, out = self.send(LOOK, {'CONF': conf, 'PLUGIN': plugin}, timeout=60)
        if rc != 0:
            return {}
        seen = {}
        for line in out.splitlines():
            key, _, value = line.partition(': ')
            if key in ('conf', 'opnsense', 'plugin'):
                seen[key] = value.strip()
        return seen


def last_line(out):
    lines = [x.strip() for x in (out or '').splitlines() if x.strip()]
    return lines[-1] if lines else ''


def said(step, rc, out):
    why = 'no answer in time' if rc is None else 'exit %d' % rc
    if rc == SSH_FAILED:
        why += ', the box not reached'
    tail = last_line(out)
    return '%s: %s%s' % (step, why, (' - ' + tail) if tail else '')


def run_one(box, plugin, path, conf, log=None):
    """One test, state -> test -> restore: its result as the summary holds it."""
    name = os.path.basename(path)[:-3]
    with open(path, encoding='utf-8') as f:
        text = f.read()
    head = header(text)
    result = {'name': name, 'behaviour': head.get('behaviour', ''), 'needs': head.get('needs', ''),
              'restore': head.get('restore', ''), 'status': None, 'why': None, 'detail': '',
              'steps': {}, 'config_same': None, 'seconds': 0}
    bad = problems(path, text)
    if bad:
        result.update(status='FAIL', why='header', detail='; '.join(bad))
        return result
    started = time.monotonic()
    env = {'BEHAVIOUR': name}
    outputs = {}

    def step(which):
        rc, out = box.send(text, dict(env, STEP=which))
        result['steps'][which] = rc
        outputs[which] = out
        if log:
            with open(os.path.join(log, '%s-%s-%s.txt' % (plugin, name, which)), 'w', encoding='utf-8') as f:
                f.write(out)
        return rc, out

    before = box.look(plugin, conf)
    result['box'] = before
    rc, out = step('state')
    if rc == SKIPPED:
        result.update(status='SKIP', why='needs', detail=last_line(out) or 'the box lacks what it needs',
                      seconds=round(time.monotonic() - started, 1))
        return result
    failed = []
    if rc != 0:
        failed.append(('error', said('state', rc, out)))
    else:
        rc, out = step('test')
        if rc == 1:
            failed.append(('differs', last_line(out) or 'test: exit 1'))
        elif rc is None:
            failed.append(('timeout', said('test', rc, out)))
        elif rc != 0:
            failed.append(('error', said('test', rc, out)))
    rc, out = step('restore')
    if rc != 0:
        failed.append(('restore', said('restore', rc, out)))
    after = box.look(plugin, conf)
    if before.get('conf') and after.get('conf'):
        result['config_same'] = before['conf'] == after['conf']
        if not result['config_same']:
            failed.append(('config', 'config.xml is not as it was before the test'))
    if failed:
        result.update(status='FAIL', why=failed[0][0], detail='; '.join(d for _, d in failed))
    else:
        result.update(status='PASS', detail=last_line(outputs.get('test')))
    result['seconds'] = round(time.monotonic() - started, 1)
    return result


def check(tree):
    """--check: every test's problems, printed. 0 when there are none."""
    found = tests_of(tree)
    if not found:
        print('no behaviour tests in %s' % tree)
        return 0
    bad = 0
    for path in found:
        with open(path, encoding='utf-8') as f:
            text = f.read()
        wrong = problems(path, text)
        rel = os.path.relpath(path, tree).replace(os.sep, '/')
        if wrong:
            bad += 1
            print('BAD   %s: %s' % (rel, '; '.join(wrong)))
        else:
            print('ok    %s: %s' % (rel, header(text)['behaviour']))
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog='run.py', description='Run a plugin\'s behaviour tests on an appliance.')
    ap.add_argument('tree', help='the plugin\'s tree')
    ap.add_argument('box', nargs='?', help='the appliance, as ssh is given it')
    ap.add_argument('--check', action='store_true', help='check the tests\' headers and syntax, no box')
    ap.add_argument('--only', action='append', metavar='NAME', help='this test only (repeatable)')
    ap.add_argument('--ssh', help='the ssh command, words split as a shell would')
    ap.add_argument('--local', action='store_true', help='run every step here with sh, not over ssh')
    ap.add_argument('--conf', default=CONF, help='the config.xml whose checksum must come back (%(default)s)')
    ap.add_argument('--timeout', type=int, default=300, help='seconds a step may take (%(default)s)')
    ap.add_argument('--json', metavar='FILE', help='write the summary here too')
    ap.add_argument('--log', metavar='DIR', help='keep every step\'s output in this directory')
    args = ap.parse_args(argv)
    if not os.path.isdir(args.tree):
        print('%s: not a directory' % args.tree, file=sys.stderr)
        return 2
    if args.check:
        return check(args.tree)
    if not args.box:
        ap.print_usage(sys.stderr)
        print('run.py: a box is needed, or --check', file=sys.stderr)
        return 2
    if not SAFE.match(args.conf):
        print('--conf %r: not a plain path' % args.conf, file=sys.stderr)
        return 2
    if args.log:
        os.makedirs(args.log, exist_ok=True)
    box = Box(args.box, ssh=shlex.split(args.ssh) if args.ssh else None, local=args.local,
              timeout=args.timeout)
    plugin = plugin_of(args.tree)
    found = tests_of(args.tree, args.only)
    if args.only:
        missing = set(args.only) - {os.path.basename(p)[:-3] for p in found}
        if missing:
            print('no such test: %s' % ', '.join(sorted(missing)), file=sys.stderr)
            return 2
    summary = {'plugin': plugin, 'box': args.box, 'started': now(), 'finished': None,
               'passed': 0, 'failed': 0, 'skipped': 0, 'tests': []}
    for path in found:
        r = run_one(box, plugin, path, args.conf, args.log)
        summary['tests'].append(r)
        summary[{'PASS': 'passed', 'FAIL': 'failed', 'SKIP': 'skipped'}[r['status']]] += 1
        print('%-5s %s/%s: %s' % (r['status'], plugin, r['name'], r['detail']), flush=True)
    if not found:
        print('no behaviour tests in %s' % args.tree)
    summary['finished'] = now()
    text = json.dumps(summary, indent=2)
    print(text)
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            f.write(text + '\n')
    if summary['failed']:
        return 1
    return 3 if summary['skipped'] else 0


if __name__ == '__main__':
    sys.exit(main())
