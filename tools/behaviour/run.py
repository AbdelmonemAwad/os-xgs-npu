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

Each test is sent three times, its text on standard input, in this order:

  state    reads the box, and keeps what restore will need. Exit 0: the box has what the test needs.
           Exit 2: it does not - the test is SKIPPED and no other step is sent.
  test     makes the state, measures, judges. Exit 0: the behaviour is the one the plugin relies on.
           Exit 1: it is not. Anything else, or cut at --timeout: it could not be measured.
  restore  puts the box back as state found it. Sent after every test that was started, whatever the
           test answered, timed out included.

Over ssh each step is the line `env STEP=<step> BEHAVIOUR=<name> lockf -k -t <wait> <lock> timeout -k 5
<seconds> sh -s` - an appliance's root shell is csh, and that line is all it is asked to read. The box
itself cuts a step at --timeout, whatever happens to the session, and the lock (--lock) makes each step
wait until the one before it has ended there: restore never runs beside a test whose ssh was cut. The
text is sent as one `{ ... } < /dev/null` group, so sh has read all of it before any of it runs and
nothing in it reads the rest of the script as its input.

Around the steps the runner keeps and reads the box itself. Before state it reads the checksum of
config.xml (--conf), the list of its backups (the backup directory beside it), the OPNsense version, the
plugin's installed.json, and what runs: pf's rule and NAT counts, anchors and tables, ipfw's rules and
dummynet's pipes and queues where they are loaded, the kernel modules, the interfaces, the jails and the
daemons (the processes whose parent is init). Then it keeps config.xml and a tar of the backups in a
directory of its own (--keep). After restore it reads all of it again - a daemon gone by the end
counts only if it had run a minute when the box was read before: a short-lived process another job
started has init as its parent too once its own parent has ended, and its end during a test failed the
test as 'daemons -ping' or '-strings' (issue 1377). A daemon a test starts, and one it stops and leaves
stopped, are still found:

  - config.xml not as it was: the test FAILS, and the runner puts it back from its copy (nothing is
    reloaded); backups made or removed since are put back too, a PASS kept.
  - anything else not as it was: the test FAILS as 'leftover', with what changed.
  - the box not read before: nothing is sent and the test FAILS; not read after: it FAILS, and the copy
    is left where --keep says.

When every test has run, the runner takes away what it made on the box: the --keep directory once it
is empty - a copy left there for a test it could not put back stays, with the directory - and the lock
file, which lockf -k keeps between the steps, from the last step that holds it. Until 2026-12-02 both
were left (an empty /root/behaviour-keep and /tmp/behaviour.lock after a run).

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
KEEP = '/root/behaviour-keep'
LOCK = '/tmp/behaviour.lock'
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
# timeout(1) on the box: the step was cut at --timeout
TIMED_OUT = 124
# lockf(1) -t: the lock was still held when the wait ran out
LOCK_BUSY = 75
# ssh's own exit when it could not reach the box, or the session was cut
SSH_FAILED = 255
# seconds timeout(1) waits after its TERM before it sends KILL
KILL_AFTER = 5
# seconds the runner's own reads and copies may take on the box
JOB_LIMIT = 120

# What the runner reads before state and after restore. Sent to sh, not to the root shell.
LOOK = r'''
words() { sed 's/^[[:space:]]*//' | sort -u | tr '\n' ' '; }
if [ -f "$CONF" ]; then echo "conf: $(cksum < "$CONF")"; else echo "conf: none"; fi
b=${CONF%/*}/backup
if [ -d "$b" ]; then echo "backup: $(ls "$b" | wc -l | tr -d ' ') entries, $(ls "$b" | cksum)"; else echo "backup: none"; fi
v=$(opnsense-version 2>/dev/null) || v="not OPNsense: $(uname -sr)"
echo "opnsense: $v"
if [ -f "/usr/local/share/$PLUGIN/installed.json" ]; then
	echo "plugin: $(tr -s '\n\t ' '   ' < "/usr/local/share/$PLUGIN/installed.json")"
else
	echo "plugin: not installed"
fi
echo "pf-rules: $(pfctl -sr 2>/dev/null | wc -l | tr -d ' ')"
echo "pf-nat: $(pfctl -sn 2>/dev/null | wc -l | tr -d ' ')"
echo "pf-anchors: $(pfctl -sA 2>/dev/null | words)"
echo "pf-tables: $(pfctl -sT 2>/dev/null | words)"
if kldstat -q -m ipfw 2>/dev/null; then
	echo "ipfw: $(ipfw list 2>/dev/null | wc -l | tr -d ' ') rules, $(ipfw list 2>/dev/null | cksum)"
else
	echo "ipfw: not loaded"
fi
if kldstat -q -m dummynet 2>/dev/null; then
	p=$(dnctl pipe show 2>/dev/null | awk '/^[0-9]+:/ {print "pipe-" $1}')
	q=$(dnctl queue show 2>/dev/null | awk '/^q[0-9]/ {print "queue-" $1}')
	echo "dummynet: $(printf '%s\n%s\n' "$p" "$q" | words)"
else
	echo "dummynet: not loaded"
fi
echo "modules: $(kldstat 2>/dev/null | awk 'NR > 1 {print $5}' | words)"
echo "interfaces: $(ifconfig -l 2>/dev/null | tr ' ' '\n' | words)"
echo "jails: $(jls name 2>/dev/null | words)"
echo "daemons: $(ps -A -o ppid= -o comm= 2>/dev/null | awk '$1 == 1 {print $2}' | words)"
echo "daemons-settled: $(ps -A -o ppid= -o etimes= -o comm= 2>/dev/null |
	awk '$1 == 1 && $2 >= 60 {print $3}' | words)"
'''
# What is compared after restore beyond config.xml, and which of it is a set of words.
RUNTIME = ('pf-rules', 'pf-nat', 'pf-anchors', 'pf-tables', 'ipfw', 'dummynet', 'modules', 'interfaces',
           'jails', 'daemons')
SETS = ('pf-anchors', 'pf-tables', 'dummynet', 'modules', 'interfaces', 'jails', 'daemons')
# pfctl makes a table for each rule with a list of addresses, by a new name at every load of the rules. The one
# of the rules before goes when the last state of its rule has ended: at any moment after a filter reload.
PF_OWN_TABLE = '__automatic_'

# config.xml and a tar of its backups, kept before state in a directory only root reads.
KEEP_IT = r'''
umask 077
d=${CONF%/*}
rm -rf "$KEEP" && mkdir -p "$KEEP" || { echo "$KEEP could not be made"; exit 1; }
if [ -f "$CONF" ]; then cp -p "$CONF" "$KEEP/config.xml" || exit 1; fi
if [ -d "$d/backup" ]; then
	ls "$d/backup" > "$KEEP/backup.list" && tar -cf "$KEEP/backup.tar" -C "$d" backup || exit 1
fi
echo "kept in $KEEP"
'''
# Put back what the test left: config.xml by a copy beside it and a rename, the backups as kept (those
# made since removed, those removed taken from the tar).
PUT_BACK = r'''
d=${CONF%/*}
if [ -f "$KEEP/config.xml" ] && ! cmp -s "$KEEP/config.xml" "$CONF"; then
	cp -p "$KEEP/config.xml" "$CONF.behaviour" && mv -f "$CONF.behaviour" "$CONF" ||
	    { echo "config.xml could not be put back"; exit 1; }
	echo "put back: config.xml"
fi
if [ -f "$KEEP/backup.list" ]; then
	ls "$d/backup" > "$KEEP/backup.now"
	if ! cmp -s "$KEEP/backup.list" "$KEEP/backup.now"; then
		n=0
		for f in $(comm -13 "$KEEP/backup.list" "$KEEP/backup.now"); do
			rm -f "$d/backup/$f"
			n=$((n + 1))
		done
		tar -xpf "$KEEP/backup.tar" -C "$d" || { echo "the backups could not be put back"; exit 1; }
		echo "put back: the backups, $n made since removed"
	fi
	rm -f "$KEEP/backup.now"
fi
'''
CLEAN = r'''
rm -rf "$KEEP"
'''
# After the last test: the --keep directory if it is empty, and the lock file - taken away while this
# step holds it, as lockf(1) without -k takes its file away after the command it ran. Sent over ssh only
# (a --local run has no lock): $LOCK is the one the step's own lockf holds.
TIDY = r'''
rmdir "$KEEP" 2> /dev/null && echo "taken away: $KEEP"
if [ -n "$LOCK" ] && [ -f "$LOCK" ] && [ ! -s "$LOCK" ]; then rm -f "$LOCK" && echo "taken away: $LOCK"; fi
exit 0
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

    def __init__(self, name, ssh=None, local=False, timeout=300, lock=LOCK):
        self.name = name
        self.ssh = ssh or SSH
        self.local = local
        self.timeout = timeout
        self.lock = lock
        # How long a step waits for the lock: as long as the longest step before it can still run.
        self.wait = max(timeout, JOB_LIMIT) + KILL_AFTER + 5

    def send(self, text, env, limit=None):
        """(exit, output) of text run by sh -s with env on the box; exit None when no answer came here
        in time."""
        limit = limit or self.timeout
        for k, v in env.items():
            if not SAFE.match(v):
                raise ValueError('%s=%r: not a plain value' % (k, v))
        body = '{\n%s\n} < /dev/null\n' % text.rstrip('\n')
        if self.local:
            cmd, child_env, here = ['sh', '-s'], dict(os.environ, **env), limit
        else:
            words = ['env'] + ['%s=%s' % kv for kv in sorted(env.items())]
            words += ['lockf', '-k', '-t', str(self.wait), self.lock,
                      'timeout', '-k', str(KILL_AFTER), str(limit), 'sh', '-s']
            cmd, child_env = self.ssh + [self.name, ' '.join(words)], None
            # The box cuts the step itself; this is only for a session that stopped answering.
            here = self.wait + limit + KILL_AFTER + 15
        # A session of its own, so a timeout here takes whatever the step started on this side with it.
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             env=child_env, start_new_session=hasattr(os, 'killpg'))
        try:
            out, _ = p.communicate(body.encode(), timeout=here)
            return p.returncode, out.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired:
            if hasattr(os, 'killpg'):
                os.killpg(p.pid, signal.SIGKILL)
            else:
                p.kill()
            try:
                out, _ = p.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                out = b''
            return None, out.decode('utf-8', 'replace')

    def look(self, env):
        """({key: value} as the box answers, '') or ({}, why) when it did not."""
        rc, out = self.send(LOOK, dict(env, JOB='look'), limit=60)
        seen = {}
        for line in out.splitlines():
            key, sep, value = line.partition(':')
            if sep and key in ('conf', 'backup', 'opnsense', 'plugin', 'daemons-settled') + RUNTIME:
                seen[key] = value.strip()
        if rc != 0 or 'conf' not in seen:
            return {}, said('look', rc, out)
        return seen, ''

    def job(self, which, text, env):
        return self.send(text, dict(env, JOB=which), limit=JOB_LIMIT)


def last_line(out):
    lines = [x.strip() for x in (out or '').splitlines() if x.strip()]
    return lines[-1] if lines else ''


def said(step, rc, out):
    if rc is None:
        why = 'no answer in time'
    elif rc == TIMED_OUT:
        why = 'cut at --timeout on the box'
    elif rc == LOCK_BUSY:
        why = 'exit %d, the lock still held by a step before it' % rc
    elif rc == SSH_FAILED:
        why = 'exit %d, ssh: the box not reached or the session cut' % rc
    else:
        why = 'exit %d' % rc
    tail = last_line(out)
    return '%s: %s%s' % (step, why, (' - ' + tail) if tail else '')


def left(before, after):
    """{key: what changed} for what runs on the box and is not as it was."""
    out = {}
    for key in RUNTIME:
        a, b = before.get(key), after.get(key)
        if a == b:
            continue
        if key in SETS and a is not None and b is not None:
            was, is_ = set(a.split()), set(b.split())
            added, gone = is_ - was, was - is_
            if key == 'daemons' and before.get('daemons-settled') is not None:
                # gone counts only for a daemon that had run a minute before the test (issue 1377)
                gone &= set(before['daemons-settled'].split())
            if key == 'pf-tables':
                added, gone = ({w for w in words if not w.startswith(PF_OWN_TABLE)} for words in (added, gone))
            if not added and not gone:
                continue
            out[key] = '%s %s' % (key, ' '.join(['+' + w for w in sorted(added)] +
                                                ['-' + w for w in sorted(gone)]))
        else:
            out[key] = '%s %s -> %s' % (key, a if a is not None else '(none)', b if b is not None else '(none)')
    return out


def run_one(box, plugin, path, conf, keep_root, log=None):
    """One test, state -> test -> restore: its result as the summary holds it."""
    name = os.path.basename(path)[:-3]
    with open(path, encoding='utf-8') as f:
        text = f.read()
    head = header(text)
    result = {'name': name, 'behaviour': head.get('behaviour', ''), 'needs': head.get('needs', ''),
              'restore': head.get('restore', ''), 'status': None, 'why': None, 'detail': '',
              'steps': {}, 'config_same': None, 'left': {}, 'put_back': [], 'seconds': 0}
    bad = problems(path, text)
    if bad:
        result.update(status='FAIL', why='header', detail='; '.join(bad))
        return result
    started = time.monotonic()
    keep = '%s/%s-%s' % (keep_root, plugin, name)
    env = {'BEHAVIOUR': name}
    jobs = {'BEHAVIOUR': name, 'CONF': conf, 'KEEP': keep, 'PLUGIN': plugin}
    outputs = {}

    def done(**kw):
        result.update(kw)
        result['seconds'] = round(time.monotonic() - started, 1)
        return result

    def step(which):
        rc, out = box.send(text, dict(env, STEP=which))
        result['steps'][which] = rc
        outputs[which] = out
        if log:
            with open(os.path.join(log, '%s-%s-%s.txt' % (plugin, name, which)), 'w', encoding='utf-8') as f:
                f.write(out)
        return rc, out

    before, why = box.look(jobs)
    result['box'] = before
    if not before:
        return done(status='FAIL', why='look', detail='the box was not read before the test, nothing sent - ' + why)
    rc, out = box.job('keep', KEEP_IT, jobs)
    if rc != 0:
        return done(status='FAIL', why='keep',
                    detail='config.xml and its backups not kept, nothing sent - ' + said('keep', rc, out))
    rc, out = step('state')
    if rc == SKIPPED:
        box.job('clean', CLEAN, jobs)
        return done(status='SKIP', why='needs', detail=last_line(out) or 'the box lacks what it needs')
    failed = []
    if rc != 0:
        failed.append(('error', said('state', rc, out)))
    else:
        rc, out = step('test')
        if rc == 1:
            failed.append(('differs', last_line(out) or 'test: exit 1'))
        elif rc is None or rc == TIMED_OUT:
            failed.append(('timeout', said('test', rc, out)))
        elif rc != 0:
            failed.append(('error', said('test', rc, out)))
    rc, out = step('restore')
    if rc != 0:
        failed.append(('restore', said('restore', rc, out)))
    after, why = box.look(jobs)
    copy_left = False
    if not after:
        copy_left = True
        failed.append(('look', 'the box was not read after the test, config.xml and what runs unchecked; '
                               'the copy of config.xml is in %s - %s' % (keep, why)))
    else:
        result['config_same'] = before['conf'] == after['conf']
        changed = left(before, after)
        if changed:
            result['left'] = {k: [before.get(k), after.get(k)] for k in changed}
        if not result['config_same'] or before.get('backup') != after.get('backup'):
            rc, out = box.job('put-back', PUT_BACK, jobs)
            result['put_back'] = [x[len('put back: '):] for x in out.splitlines() if x.startswith('put back: ')]
            again = box.look(jobs)[0] if rc == 0 else {}
            if rc != 0 or again.get('conf') != before['conf'] or again.get('backup') != before.get('backup'):
                copy_left = True
                failed.append(('config', 'config.xml and its backups are not as they were, and the runner '
                                         'could not put them back: the copy is in %s - %s'
                                         % (keep, said('put-back', rc, out))))
            elif not result['config_same']:
                failed.append(('config', 'config.xml was not as it was before the test: put back from '
                                         'the runner\'s copy, nothing reloaded'))
        if changed:
            failed.append(('leftover', 'left changed on the box: ' + '; '.join(changed.values())))
    if not copy_left:
        box.job('clean', CLEAN, jobs)
    if failed:
        return done(status='FAIL', why=failed[0][0], detail='; '.join(d for _, d in failed))
    detail = last_line(outputs.get('test'))
    if result['put_back']:
        detail += ' (put back by the runner: %s)' % ', '.join(result['put_back'])
    return done(status='PASS', detail=detail)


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
    ap = argparse.ArgumentParser(prog='run.py', description='Run a plugin\'s behaviour tests on an appliance.',
                                 epilog='run.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)',
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('tree', help='the plugin\'s tree')
    ap.add_argument('box', nargs='?', help='the appliance, as ssh is given it')
    ap.add_argument('--check', action='store_true', help='check the tests\' headers and syntax, no box')
    ap.add_argument('--only', action='append', metavar='NAME', help='this test only (repeatable)')
    ap.add_argument('--ssh', help='the ssh command, words split as a shell would')
    ap.add_argument('--local', action='store_true', help='run every step here with sh, not over ssh')
    ap.add_argument('--conf', default=CONF, help='the config.xml that must come back, its backups in the '
                                                 'backup directory beside it (%(default)s)')
    ap.add_argument('--keep', default=KEEP, help='where the box keeps the runner\'s copy of config.xml and '
                                                 'its backups during a test (%(default)s)')
    ap.add_argument('--lock', default=LOCK, help='the lock file on the box that keeps steps apart (%(default)s)')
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
    for opt in ('conf', 'keep', 'lock'):
        value = getattr(args, opt)
        if not SAFE.match(value) or not value.startswith('/') or not value.strip('/'):
            print('--%s %r: not a plain absolute path' % (opt, value), file=sys.stderr)
            return 2
    if args.timeout < 1:
        print('--timeout must be 1 or more', file=sys.stderr)
        return 2
    if args.log:
        os.makedirs(args.log, exist_ok=True)
    box = Box(args.box, ssh=shlex.split(args.ssh) if args.ssh else None, local=args.local,
              timeout=args.timeout, lock=args.lock)
    plugin = plugin_of(args.tree)
    if not SAFE.match(plugin):
        print('%s: not a plain plugin name' % plugin, file=sys.stderr)
        return 2
    found = tests_of(args.tree, args.only)
    if args.only:
        missing = set(args.only) - {os.path.basename(p)[:-3] for p in found}
        if missing:
            print('no such test: %s' % ', '.join(sorted(missing)), file=sys.stderr)
            return 2
    summary = {'plugin': plugin, 'box': args.box, 'started': now(), 'finished': None,
               'passed': 0, 'failed': 0, 'skipped': 0, 'tests': []}
    for path in found:
        r = run_one(box, plugin, path, args.conf, args.keep.rstrip('/'), args.log)
        summary['tests'].append(r)
        summary[{'PASS': 'passed', 'FAIL': 'failed', 'SKIP': 'skipped'}[r['status']]] += 1
        print('%-5s %s/%s: %s' % (r['status'], plugin, r['name'], r['detail']), flush=True)
    if not found:
        print('no behaviour tests in %s' % args.tree)
    else:
        tidy = {'KEEP': args.keep.rstrip('/'), 'PLUGIN': plugin}
        if not args.local:
            tidy['LOCK'] = args.lock
        box.job('tidy', TIDY, tidy)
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
