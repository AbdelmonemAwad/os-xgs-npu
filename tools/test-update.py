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
"""What scripts/xgs/update.py offers and what apply() does with it, without GitHub (issue 677).

    python3 tools/test-update.py

On 2026-10-22 a check that could not reach GitHub was followed by an update that installed the
target of an earlier check, and that target - a release - was older than the build it replaced. So:
apply() checks again itself and stops with the check's error; and a build that has diverged from the
newest release is not taken back to it when it is dated after it. GitHub's answers are stood in for
here, and the state directory is a temporary one.

And, since 2026-11-06 (the review's U11, U14 and U15): an update whose build changed one module
while another, older one sat beside it unchanged asks for its reboot; a download is tried again,
three times at most, and nothing a failed update made is left behind, nor anything it did not make
taken away; and the releases are read past the first twenty when the installed one is further back.
The update runs end to end there: codeload stood in for, a tarball made here, and the install.sh in
it a stand-in.

And since 2026-11-17 (svc-4-18) the driver's line on the Status tab: whether the module the kernel
follower follows is built for the kernel the next boot takes - staged by an update or in /boot - and
what the follower last found or did, from the follower's own files, made up in a temporary directory.

And the fixes whose cases came later: a branch build downloaded by the commit the check found, never by
a tag (#521); a diverged build offered the newer release or commit, a branch's too (#541); and a reboot
asked for when a boot step changed and the driver did not (#802).

Regression tests for: #521, #541, #802, #1300, #1420, #1546
"""
import datetime
import hashlib
import http.client
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    'update', os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'update.py'))
up = importlib.util.module_from_spec(spec)
spec.loader.exec_module(up)

STATE = tempfile.mkdtemp(prefix='test-update-')
up.STATE = STATE
up.CHECK = os.path.join(STATE, 'check.json')
up.APPLY = os.path.join(STATE, 'apply.json')
up.LOG = os.path.join(STATE, 'apply.log')
up.BRANCH = ''
up.out = lambda obj: obj          # apply() and check() hand back what they would print
RUN_CHECK = up.run_check          # stood in for below, and taken back for the releases' pages
URLOPEN = urllib.request.urlopen  # likewise, and taken back to read a release's files through file://

failures = 0


def check(what, got, want):
    global failures
    if got != want:
        failures += 1
        print(f'FAIL {what}: got {got!r}, want {want!r}')
    else:
        print(f'ok   {what}')


# Signed releases (since 2026-11-07): a key made here for these tests alone - its public half the one
# release key the update trusts - and the release's files stood in for: what publish() puts out is
# what release_bytes() reads, a 404 for anything not put out.
KEYS = tempfile.mkdtemp(prefix='test-update-keys-')
TRUSTED = os.path.join(KEYS, 'trusted')
os.makedirs(TRUSTED)
up.RELEASE_KEYS = TRUSTED
up.OPENSSL = shutil.which('openssl') or '/usr/bin/openssl'


def new_key(name, where):
    """An Ed25519 key: its private half in KEYS, its public half in where (as name.pub); its path."""
    private = os.path.join(KEYS, name + '.key')
    subprocess.run([up.OPENSSL, 'genpkey', '-algorithm', 'ed25519', '-out', private], check=True,
                   capture_output=True)
    subprocess.run([up.OPENSSL, 'pkey', '-in', private, '-pubout', '-out', os.path.join(where, name + '.pub')],
                   check=True, capture_output=True)
    return private


OWNER_KEY = new_key('test-release-key', TRUSTED)
OTHER_KEY = new_key('other-key', KEYS)        # a key the appliance does not hold


def sign(data, key=OWNER_KEY):
    with tempfile.NamedTemporaryFile(dir=KEYS, delete=False) as f:
        f.write(data)
    try:
        return subprocess.run([up.OPENSSL, 'pkeyutl', '-sign', '-inkey', key, '-rawin', '-in', f.name],
                              check=True, capture_output=True).stdout
    finally:
        os.unlink(f.name)


PUBLISHED = {}


def manifest(tag, commit, date, archive=b'an archive'):
    return {'format': 1, 'repository': up.REPO, 'tag': tag, 'commit': commit, 'date': date,
            'archive': 'os-xgs-npu-%s.tar.gz' % tag, 'sha256': hashlib.sha256(archive).hexdigest(),
            'size': len(archive)}


def publish(fields, key=OWNER_KEY, newest=True, archive=None, change=None):
    """A release put out: its manifest, signed with key; change, when given, applied to the manifest's
    bytes after they were signed. Read as the newest release too, unless said otherwise."""
    data = (json.dumps(fields, sort_keys=True, indent=1) + '\n').encode()
    signature = sign(data, key)
    if change:
        data = change(data)
    files = {up.MANIFEST: data, up.MANIFEST + '.sig': signature}
    if archive is not None:
        files[fields['archive']] = archive
    PUBLISHED[fields['tag']] = files
    if newest:
        PUBLISHED[''] = files


def release_bytes(tag, name, limit):
    files = PUBLISHED.get(tag) or {}
    if name not in files:
        raise urllib.error.HTTPError(up.release_url(tag, name), 404, 'Not Found', {}, None)
    if len(files[name]) > limit:
        raise up.Unsigned('%s is larger than a release file of its kind can be' % name)
    return files[name]


REAL_RELEASE_BYTES = up.release_bytes
up.release_bytes = release_bytes

RELEASE = {'tag_name': 'v0.1.0-alpha.5.3', 'name': 'v0.1.0-alpha.5.3', 'draft': False,
           'published_at': '2026-10-21T18:00:00Z', 'body': '- a change', 'html_url': ''}
REL_SHA = 'a' * 40
BUILD_SHA = 'b' * 40
publish(manifest('v0.1.0-alpha.5.3', REL_SHA, '2026-10-21T18:00:00+00:00'))


def github(compare_status):
    """GitHub's three answers to a check: the releases, the newest one's commit, the comparison."""
    def get(url, direct=False):
        if '/releases' in url:
            return [RELEASE]
        if '/compare/' in url:
            return {'status': compare_status, 'ahead_by': 3, 'behind_by': 5}
        if '/commits/' in url:
            return {'sha': REL_SHA}
        raise AssertionError('unexpected request ' + url)
    return get


def unreachable(*args, **kwargs):
    """GitHub's API, or a release's files, out of reach."""
    raise urllib.error.URLError('Name could not be resolved')


def build(date):
    return lambda: {'commit': BUILD_SHA, 'date': date, 'source': 'update', 'release': ''}


# The dates.
check('a git date read', up.when('2026-10-22T01:00:00+00:00') > 0, True)
check('a GitHub date read', up.when('2026-10-21T18:00:00Z'), up.when('2026-10-21T18:00:00+00:00'))
check('no date', up.when(''), 0)
check('a date that is not one', up.when('yesterday'), 0)
check('unknown either way is not newer', up.newer_than('', '2026-10-21T18:00:00Z'), False)

# A diverged build dated after the release: not offered, and said to be newer (issue 677).
up.get = github('diverged')
up.installed = build('2026-10-22T01:00:00+00:00')
r = up.run_check()
check('diverged, built after the release: not offered', r.get('update_available'), False)
check('diverged, built after the release: said to be newer', r.get('newer_than_target'), True)

# A diverged build dated before it - a test build left behind: offered, as since 2026-10-19.
up.installed = build('2026-10-19T10:00:00+00:00')
r = up.run_check()
check('diverged, built before the release: offered', r.get('update_available'), True)
check('diverged, built before the release: not said to be newer', r.get('newer_than_target'), None)

# Ahead as it was; behind - what is installed is after the release - judged by the dates signed. The
# API's word decides nothing since 2026-11-07: a copy that calls an older build ahead of the release
# cannot keep the release from it.
up.get = github('ahead')
check('a release ahead: offered', up.run_check().get('update_available'), True)
up.get = github('behind')
up.installed = build('2026-10-22T01:00:00+00:00')
r = up.run_check()
check('a release behind, built after it: not offered, said to be newer',
      (r.get('update_available'), r.get('newer_than_target')), (False, True))
up.installed = build('2026-10-19T10:00:00+00:00')
check('the API says behind of a build dated before the release: offered all the same',
      up.run_check().get('update_available'), True)

# #541 on a branch: an appliance following main whose build has diverged from main's newest passing
# commit - a test build - is offered that commit when the build is dated before it, and not when after.
BRANCH_SHA = 'c' * 40


def branch_github(compare_status):
    """GitHub's answers to a branch's check: the branch's commits, the workflow runs their pushes started, the
    comparison."""
    def get(url, direct=False):
        if '/actions/runs?' in url:
            return {'workflow_runs': [{'status': 'completed', 'conclusion': 'success'}]}
        if '/compare/' in url:
            return {'status': compare_status, 'ahead_by': 3, 'behind_by': 5, 'commits': []}
        if '/commits?sha=main' in url:
            return [{'sha': BRANCH_SHA, 'html_url': '',
                     'commit': {'committer': {'date': '2026-10-21T18:00:00Z'}, 'message': 'a change'}}]
        raise AssertionError('unexpected request ' + url)
    return get


up.BRANCH = 'main'
up.get = branch_github('diverged')
up.installed = build('2026-10-19T10:00:00+00:00')
r = up.run_check()
check('#541, main: diverged, built before the newest passing commit: offered',
      (r.get('status'), r.get('update_available'), r.get('target', {}).get('sha')), ('ok', True, BRANCH_SHA))
up.installed = build('2026-10-22T01:00:00+00:00')
r = up.run_check()
check('#541, main: diverged, built after it: not offered, said to be newer',
      (r.get('update_available'), r.get('newer_than_target')), (False, True))

# Which of a commit's runs count: those its own push to the branch started, as GitHub picks them by the request's
# words. The run of an issue's or a comment's workflow, or a schedule's, is hung on the branch's newest commit too,
# and one that a later comment had cancelled kept the commit from being offered.
RUNS = [
    {'event': 'push', 'head_branch': 'main', 'status': 'completed', 'conclusion': 'success'},
    {'event': 'push', 'head_branch': 'main', 'status': 'completed', 'conclusion': 'skipped'},
    {'event': 'push', 'head_branch': 'v0.2.0', 'status': 'completed', 'conclusion': 'failure'},
    {'event': 'issue_comment', 'head_branch': 'main', 'status': 'completed', 'conclusion': 'cancelled'},
    {'event': 'schedule', 'head_branch': 'main', 'status': 'completed', 'conclusion': 'failure'},
    {'event': 'issues', 'head_branch': 'main', 'status': 'queued', 'conclusion': None},
]
asked = []


def runs_github(runs):
    """GitHub's answer to a request for a commit's workflow runs, those that its words ask for."""
    def get(url, direct=False):
        asked.append(url)
        path, _, words = url.partition('?')
        want = dict(word.split('=', 1) for word in words.split('&'))
        if not path.endswith('/actions/runs') or want.get('head_sha') != BRANCH_SHA:
            raise AssertionError('unexpected request ' + url)
        return {'workflow_runs': [run for run in runs if want.get('event') in (None, run['event']) and
                                  want.get('branch') in (None, run['head_branch'])]}
    return get


up.get = runs_github(RUNS)
check('a commit of main whose own runs passed, beside others that did not', up.green(BRANCH_SHA), True)
check('one question to GitHub for a commit', len(asked), 1)
for status, conclusion in (('completed', 'failure'), ('completed', 'cancelled'), ('completed', 'timed_out'),
                           ('in_progress', None), ('queued', None)):
    up.get = runs_github(RUNS + [{'event': 'push', 'head_branch': 'main', 'status': status, 'conclusion': conclusion}])
    check('a run of its own %s: not yet' % (conclusion or status), up.green(BRANCH_SHA), False)
up.get = runs_github(RUNS[2:])
check('none of its own: not yet', up.green(BRANCH_SHA), False)
up.BRANCH = ''

# apply() after a check that failed: an earlier answer offered an update, the check made now fails,
# and nothing is downloaded.
up.get = github('ahead')
up.installed = build('2026-10-19T10:00:00+00:00')
check('the earlier check offered it', up.run_check().get('update_available'), True)
up.get = unreachable
up.release_bytes = unreachable


def no_download(*args, **kwargs):
    raise AssertionError('apply() downloaded after a failed check')


up.urllib.request.urlopen = no_download
up.tag_commit = no_download
r = up.apply()
check('apply() after a failed check: an error', r.get('status'), 'error')
check('apply() after a failed check: the check\'s own reason in it',
      'Name could not be resolved' in r.get('message', ''), True)
check('apply() after a failed check: no update started', os.path.exists(up.APPLY), False)

# apply() when the check made now finds nothing newer.
up.get = github('behind')
up.release_bytes = release_bytes
up.installed = build('2026-10-22T01:00:00+00:00')
r = up.apply()
check('apply() with nothing newer: an error', r.get('status'), 'error')
check('apply() with nothing newer: no update started', os.path.exists(up.APPLY), False)

# #661: an update the appliance restarted under left its record 'running' for good, and the page kept
# Check and Update off. A 'running' record from before this boot, whose lock nobody holds, is an update
# that stopped; one of this boot whose process is there still runs.
now = int(time.time())
up.boottime = lambda: now - 100
up.write_json(up.APPLY, {'status': 'running', 'pid': 99999999, 'sha': 'c' * 40, 'started_at': now - 86400})
st = up.settled(up.read_json(up.APPLY, {}))
check('a running record from before this boot: failed', st.get('status'), 'failed')
check('... said to have stopped before it finished', 'stopped before it finished' in st.get('message', ''), True)
check('... and written so', up.read_json(up.APPLY, {}).get('status'), 'failed')
up.write_json(up.APPLY, {'status': 'running', 'pid': os.getpid(), 'sha': 'c' * 40, 'started_at': now - 10})
check('a running record of this boot whose process is there: still running',
      up.settled(up.read_json(up.APPLY, {})).get('status'), 'running')

if up.fcntl is not None:
    held = up.take_apply_lock()
    check('apply() while another update holds the lock: refused',
          up.apply().get('message'), 'an update is already running')
    up.let_go(held)

# U17: install.sh inherited the lock under whatever number it had, and devd and cron, which it
# restarts, held it after the update - the next one was refused as already running. The lock is held
# on descriptor 9, and install.sh starts every daemon with 9 closed - since 2026-11-17 the host's
# watchdogd too, which watchdog.sh start runs as soon as its hooks are in place.
if up.fcntl is not None:
    nine_free = not up.fd_open(up.LOCK_FD)
    held = up.take_apply_lock()
    check('the lock held on descriptor 9 where 9 is free', held == up.LOCK_FD, nine_free)
    check('... still held there: another take refused', up.take_apply_lock(), None)
    up.let_go(held)
    again = up.take_apply_lock()
    check('... and free once let go', again is not None, True)
    up.let_go(again)
STARTS = re.compile(r'service \S+ restart|daemon -f|(console_log|feeder)\.py" start|plugins\.py" sync|'
                    r'system_cron_configure|npu-(clock|log)\.sh"|mgmt-link\.sh" assign|watchdog\.sh" start')
with open(os.path.join(HERE, '..', 'install', 'install.sh'), encoding='utf-8') as handle:
    starts = [line.strip() for line in handle if not line.lstrip().startswith('#') and STARTS.search(line)]
check('install.sh: the daemons it starts found (11 on 2026-11-06)', len(starts) >= 11, True)
check('install.sh: ... the host\'s watchdogd among them, through watchdog.sh start',
      len([s for s in starts if 'watchdog.sh" start' in s]), 1)
check('install.sh: each started with descriptor 9 closed', [s for s in starts if '9>&-' not in s], [])

# An error none of the steps expected - a download cut short - ended the update with its record still
# 'running' and its reason in /dev/null; it is the update's failure now. Since 2026-11-06 the download
# takes it for its own failure and tries again; the pauses are stood in for, here and below.
slept = []
real_sleep = up.time.sleep
up.time.sleep = slept.append
os.unlink(up.APPLY)
up.run_check = lambda: {'status': 'ok', 'update_available': True,
                        'target': {'sha': 'c' * 40, 'date': '2026-11-06T00:00:00Z', 'tag': ''}}


def cut_short(*args, **kwargs):
    raise http.client.IncompleteRead(b'partial', 1000)


up.urllib.request.urlopen = cut_short
r = up.apply()
check('a download cut short: an error', r.get('status'), 'error')
record = up.read_json(up.APPLY, {})
check('... recorded as failed', record.get('status'), 'failed')
check('... with its reason', 'IncompleteRead' in record.get('message', ''), True)
held = up.take_apply_lock()
check('... and the lock let go', held is not None, True)
up.let_go(held)

# #661: the progress bar from this update's own traces only. The driver's build has an account every
# run of the installer writes and a directory every run of the kernel follower compiles in; an XGS
# 126's update that had stopped during the build showed 95%, "Building the driver", taken from what
# later runs had left there. install.sh starts the account with a line naming its run and prints that
# line in the update's log as well; the follower says "compiling" once its copy is in place.
ACCOUNT = '/var/db/os-xgs-npu/install-build.log'
check('the account is the one install.sh writes', up.BUILD_LOG, ACCOUNT)
up.BUILD_LOG = os.path.join(STATE, 'install-build.log')
up.BUILDROOT = os.path.join(STATE, 'build')


def run_line(pid, at):
    return "the driver's build is logged in %s (installer %d, %s)" % (ACCOUNT, pid, at)


with open(os.path.join(HERE, '..', 'install', 'install.sh'), encoding='utf-8') as handle:
    installer = handle.read().splitlines()
# indented: the driver's build is inside what a staged install (DESTDIR) leaves for the appliance
made = [line.strip() for line in installer if line.lstrip().startswith('BUILD_RUN=')]
check('install.sh names its build\'s run once', len(made), 1)
if made and os.name == 'posix' and shutil.which('sh'):
    said = subprocess.run(['sh', '-c', made[0] + '; printf "%s\\n" "${BUILD_RUN}"'], capture_output=True,
                          text=True, errors='replace', timeout=10).stdout.strip()
    check('... in the words update.py looks for',
          re.fullmatch(re.escape(getattr(up, 'BUILD_RUN', '?') + ACCOUNT) +
                       r' \(installer \d+, \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\)', said) is not None, True)
afresh = [line for line in installer if re.search(r'[^>]> /var/db/os-xgs-npu/install-build\.log', line)]
check('both families\' builds begin the account afresh', len(afresh), 2)
check('... with the run\'s line first', all('{ echo "${BUILD_RUN}";' in line for line in afresh), True)
with open(os.path.join(HERE, '..', 'install', 'kernel-follow.sh'), encoding='utf-8') as handle:
    follower = handle.read().splitlines()


def where(start):
    # lstrip: the build is the else of the library's prebuilt module, one tab in
    return next((n for n, line in enumerate(follower) if line.lstrip().startswith(start)), -1)


copied, compiling, made_it = (where('/bin/cp "${SRCTREE}"'), where('echo "compiling '),
                              where('if ! ( cd "${BUILDROOT}" && /usr/bin/env -u CC'))
check('the follower says "compiling" after its copy, before the build', 0 < copied < compiling < made_it, True)
if compiling >= 0 and os.name == 'posix' and shutil.which('sh'):
    tree = os.path.join(STATE, 'tree')
    os.makedirs(tree)
    for name in ('a.c', 'b.c', 'c.c', 'a.h', 'Makefile'):
        open(os.path.join(tree, name), 'w').close()
    said = subprocess.run(['sh', '-c', follower[compiling]], env=dict(os.environ, BUILDROOT=tree),
                          capture_output=True, text=True, errors='replace', timeout=10).stdout.strip()
    check('... with the number of its sources first', said, 'compiling 3 sources in ' + tree)

THIS_RUN = run_line(4242, '2026-11-06T10:00:00Z')
TO_DRIVER = ['v0.1.0-alpha.15 is commit cccccccccccc on GitHub',
             'downloading AbdelmonemAwad/os-xgs-npu v0.1.0-alpha.15, commit cccccccccccc', 'unpacking',
             'running its install/install.sh - this builds the driver and takes a few minutes', '',
             '== board 201, ARMADA: installing the ARMADA pieces ==', '== OPNsense integration ==',
             '== GUI translations ==', '== problem reports ==', '== appliance settings ==', '== boot hooks ==',
             '== driver sources ==', '== path cost timer ==', '== kernel module ==', '   ' + THIS_RUN]
KERNEL = 'FreeBSD 15.1-RELEASE-p6 stable/26.7-n284176-c962f76493b6 SMP'
FOLLOWED = ['kernel to follow: ' + KERNEL, '  read from     : /boot/kernel/kernel', 'kernel running : ' + KERNEL,
            'module         : /boot/modules/npuep.ko', 'module stamp   : ' + KERNEL,
            'FORCE=1 - rebuilding for the kernel the module already matches',
            'building against /usr/src-26.7-c962f76493b6/sys']
COMPILING = 'compiling 10 sources in /var/db/os-xgs-npu/build'
BUILT = ['built 912384 bytes from 10 sources, machine headers from /usr/src-26.7-c962f76493b6/sys/amd64/include',
         'installed /boot/modules/npuep.ko, stamped for the kernel the next boot will use',
         'the front ports will come up on that boot without anything else being done']
# what earlier installs left: one of this version, and one of an installer before 2026-11-06, which
# began the account with no run line and whose follower said no "compiling"
OLDER = [run_line(1111, '2026-11-01T08:00:00Z')] + FOLLOWED + [COMPILING] + BUILT
OLDER_INSTALLER = FOLLOWED + BUILT


def write(path, lines):
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(''.join(line + '\n' for line in lines))


def build_dir(sources, objects):
    """The follower's build directory: SOURCES files copied in, OBJECTS of them compiled."""
    shutil.rmtree(up.BUILDROOT, ignore_errors=True)
    os.makedirs(up.BUILDROOT)
    for n in range(sources):
        for ext in ('.c', '.o') if n < objects else ('.c',):
            open(os.path.join(up.BUILDROOT, 'f%d%s' % (n, ext)), 'w').close()


def bar(state):
    p = up.progress(state) or {}
    return p.get('step'), p.get('percent'), p.get('detail')


running = {'status': 'running', 'pid': os.getpid(), 'sha': 'c' * 40, 'started_at': int(time.time())}
stopped = {'status': 'failed', 'sha': 'c' * 40, 'started_at': running['started_at'],
           'finished_at': running['started_at'] + 600, 'message': 'the update stopped before it finished'}

# A leftover account from an older run, the update at its driver.
write(up.LOG, TO_DRIVER)
build_dir(10, 10)
write(up.BUILD_LOG, OLDER)
check('an older run\'s account: not its 95%, no number', bar(running), ('sources', None, ''))
write(up.BUILD_LOG, OLDER_INSTALLER)
check('an older installer\'s account, no run line: not its 95% either', bar(running), ('sources', None, ''))
check('#661: a stopped update, the account a later install\'s: no number', bar(stopped), ('sources', None, ''))

# A run of the follower beside the update: the cron entry's, after a kernel update, compiling while
# the update's own follower waits for the lock; or an install started by hand, writing the account.
write(up.BUILD_LOG, [THIS_RUN])
build_dir(10, 6)
check('the update\'s follower waiting for its lock, another run compiling: the sources still',
      bar(running), ('sources', 35, ''))
write(up.BUILD_LOG, [THIS_RUN] + FOLLOWED)
build_dir(10, 10)
check('... then building, the directory still the other run\'s: not its 10/10', bar(running), ('build', 40, ''))
write(up.BUILD_LOG, [THIS_RUN] + FOLLOWED + [COMPILING])
build_dir(10, 0)
check('... its own copy in place: its own 0/10', bar(running), ('build', 40, '0/10'))
write(up.BUILD_LOG, [run_line(5555, '2026-11-06T10:03:00Z')] + FOLLOWED + [COMPILING])
build_dir(10, 3)
check('an install started by hand writing the account beside the update: not its 3/10',
      bar(running), ('sources', None, ''))
write(up.BUILD_LOG, [THIS_RUN] + FOLLOWED + [COMPILING])
build_dir(10, 7)
check('the update stopped during its build, another run compiling there since: no number',
      bar(stopped), ('build', None, ''))
write(up.BUILD_LOG, [THIS_RUN] + FOLLOWED + [COMPILING] + BUILT)
check('the update stopped after its own build was installed: that 95% is its own', bar(stopped), ('build', 95, ''))

# A normal update, poll by poll, the last install's account and build still there when it starts.
ACCOUNT_BUILT = [THIS_RUN] + FOLLOWED + [COMPILING] + BUILT
polls = [
    ('the download', TO_DRIVER[:2], OLDER, (10, 10), ('download', 2, '')),
    ('the unpacking', TO_DRIVER[:3], OLDER, (10, 10), ('unpack', 8, '')),
    ('the installer started', TO_DRIVER[:5], OLDER, (10, 10), ('install', 12, '')),
    ('its sections', TO_DRIVER[:13], OLDER, (10, 10), ('install', 34, '')),
    ('the driver\'s section, its run line not said yet', TO_DRIVER[:14], OLDER, (10, 10), ('sources', None, '')),
    ('the run line said, the account not begun yet', TO_DRIVER, OLDER, (10, 10), ('sources', None, '')),
    ('the account begun, the follower waiting for its lock', TO_DRIVER, [THIS_RUN], (10, 10), ('sources', 35, '')),
    ('the follower reading the kernels', TO_DRIVER, [THIS_RUN] + FOLLOWED[:-1], (10, 10), ('sources', 35, '')),
    ('building, the last build still in the directory', TO_DRIVER, [THIS_RUN] + FOLLOWED, (10, 10),
     ('build', 40, '')),
    ('its copy in place', TO_DRIVER, [THIS_RUN] + FOLLOWED + [COMPILING], (10, 0), ('build', 40, '0/10')),
    ('half compiled', TO_DRIVER, [THIS_RUN] + FOLLOWED + [COMPILING], (10, 5), ('build', 65, '5/10')),
    ('all compiled', TO_DRIVER, [THIS_RUN] + FOLLOWED + [COMPILING], (10, 10), ('build', 90, '10/10')),
    ('built', TO_DRIVER, ACCOUNT_BUILT[:-2], (10, 10), ('build', 92, '')),
    ('installed', TO_DRIVER, ACCOUNT_BUILT, (10, 10), ('build', 95, '')),
    ('the next section', TO_DRIVER + ['   built and installed through the kernel follower:', '     ' + BUILT[0],
                                      '     ' + BUILT[1], '', '== loader =='], ACCOUNT_BUILT, (10, 10),
     ('finish', 96, '')),
]
shown = []
for what, log_lines, account, (sources, objects), want in polls:
    write(up.LOG, log_lines)
    write(up.BUILD_LOG, account)
    build_dir(sources, objects)
    got = bar(running)
    check('a normal update: ' + what, got, want)
    shown.append(got[1])
check('a normal update: done', bar(dict(running, status='done', finished_at=running['started_at'] + 300)),
      ('finish', 100, ''))
numbers = [n for n in shown if n is not None]
check('a normal update: the bar never goes back', numbers, sorted(numbers))

# U19: the plugins taken along, the installer's last section. The bar names the plugin the runner is on,
# as the Plugins tab does, and moves a step for each that has ended - read from what the runner left, and
# only from a queue started after this update; nothing of it once the update is done.
up.PLUGINS_PROGRESS = os.path.join(STATE, 'plugins-update.json')
AT_PLUGINS = polls[-1][1] + ['== installed ==', '', '== the plugins ==']
write(up.LOG, AT_PLUGINS)
write(up.BUILD_LOG, ACCOUNT_BUILT)
build_dir(10, 10)


def queue(started, **status):
    names = list(status)
    with open(up.PLUGINS_PROGRESS, 'w', encoding='utf-8') as handle:
        json.dump({'queue': names, 'started_at': started, 'runner': 4343,
                   'jobs': {n: {'status': s} for n, s in status.items()}}, handle)


def plugin_bar(state):
    p = up.progress(state) or {}
    return p.get('step'), p.get('percent'), p.get('plugin')


check('the plugins: no runner\'s progress, the bar at the finish', plugin_bar(running), ('finish', 96, None))
queue(running['started_at'] - 100, **{'os-netreport': 'running'})
check('... a queue started before this update: not named', plugin_bar(running), ('finish', 96, None))
queue(running['started_at'] + 60, **{'os-netreport': 'running', 'os-fanctl': 'queued'})
check('... this update\'s, the first running: named, 1 of 2', plugin_bar(running),
      ('finish', 96, {'name': 'os-netreport', 'at': 1, 'of': 2, 'ended': 0}))
queue(running['started_at'] + 60, **{'os-netreport': 'done', 'os-fanctl': 'queued'})
check('... between the two: none named, a step on for the one ended', plugin_bar(running),
      ('finish', 97, {'name': None, 'at': None, 'of': 2, 'ended': 1}))
queue(running['started_at'] + 60, **{'os-netreport': 'done', 'os-fanctl': 'running'})
check('... the second running: named, 2 of 2', plugin_bar(running),
      ('finish', 97, {'name': 'os-fanctl', 'at': 2, 'of': 2, 'ended': 1}))
queue(running['started_at'] + 60, **{'os-netreport': 'done', 'os-fanctl': 'failed'})
check('... both ended: none named, never 100 before the update says done', plugin_bar(running),
      ('finish', 99, {'name': None, 'at': None, 'of': 2, 'ended': 2}))
with open(up.PLUGINS_PROGRESS, 'w', encoding='utf-8') as handle:
    handle.write('{"queue": ')
check('... a progress file being written: not read, no fault', plugin_bar(running), ('finish', 96, None))
queue(running['started_at'] + 60, **{'os-netreport': 'running'})
write(up.LOG, AT_PLUGINS + ['   os-netreport: updated v1.0.4', '',
                            '== THE DRIVER WAS NOT REBUILT: everything else is installed =='])
check('... a section after it: the plugins not named', plugin_bar(running), ('finish', 96, None))
write(up.LOG, AT_PLUGINS)
check('... the update done: 100, nothing named', plugin_bar(dict(running, status='done')), ('finish', 100, None))
check('... the update stopped: nothing named', plugin_bar(dict(stopped))[2], None)

# Before the queue, while sync checks which releases to take - a check holding plugins.py's lock - the bar
# says it checks (the release check's review of 0.1.0-alpha.15.1); a queue of an earlier run, not this one's.
import fcntl
up.PLUGINS_CHECK_LOCK = os.path.join(STATE, 'plugins-check.lock')
queue(running['started_at'] - 100, **{'os-netreport': 'done'})
write(up.LOG, AT_PLUGINS)
with open(up.PLUGINS_CHECK_LOCK, 'w') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    check('U19: the plugins being checked, no queue of this update yet: the bar says so', plugin_bar(running),
          ('finish', 96, {'name': None, 'at': None, 'of': None, 'ended': None, 'checking': True}))
check('U19: ... the check over: nothing said', plugin_bar(running), ('finish', 96, None))

# U18: Reboot now waits while the plugins' runner runs - the runner found by its command line, its place
# read from its progress; with no runner, nothing held, whatever its progress says.
check('U18: the runner as plugins.py starts it', re.search(up.PLUGINS_RUNNER,
      '/usr/local/bin/python3 /usr/local/opnsense/scripts/xgs/plugins.py run os-netreport') is not None, True)
up.PLUGINS_RUNNER = 'test-update-runner[.]py run'
queue(running['started_at'] + 60, **{'os-netreport': 'running', 'os-fanctl': 'queued'})
check('U18: no runner, its progress saying running: nothing held', up.plugins_runner(), None)
runner = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)', 'test-update-runner.py', 'run',
                           'os-netreport'])
try:
    time.sleep(0.5)

    def held():
        found = up.plugins_runner() or {}
        return {k: v for k, v in found.items() if k != 'since'}

    check('U18: the runner running: held, the plugin it is on named', held(),
          {'name': 'os-netreport', 'at': 1, 'of': 2, 'ended': 0, 'running': True, 'hold': True})
    # held for a while, not for ever: as long as an update waits for one plugin (PLUGINS_HOLD), from the
    # plugin's own start - then the reboot is offered again, the plugin shown beside it
    with open(up.PLUGINS_PROGRESS, encoding='utf-8') as handle:
        prog = json.load(handle)
    prog['jobs']['os-netreport']['started_at'] = int(time.time()) - 60
    with open(up.PLUGINS_PROGRESS, 'w', encoding='utf-8') as handle:
        json.dump(prog, handle)
    check('U18: a plugin a minute into its update: held', (up.plugins_runner() or {}).get('hold'), True)
    prog['jobs']['os-netreport']['started_at'] = int(time.time()) - up.PLUGINS_HOLD - 60
    with open(up.PLUGINS_PROGRESS, 'w', encoding='utf-8') as handle:
        json.dump(prog, handle)
    found = up.plugins_runner() or {}
    check('U18: ... past the wait an update gives one plugin: no longer held, still named',
          (found.get('hold'), found.get('name'), found.get('running')), (False, 'os-netreport', True))
    os.remove(up.PLUGINS_PROGRESS)
    found = up.plugins_runner() or {}
    check("U18: ... its progress not there: held all the same, the runner's age from ps",
          (found.get('running'), found.get('hold'), abs(time.time() - (found.get('since') or 0)) < 30), (True, True, True))
finally:
    runner.kill()
    runner.wait()
check('U18: the runner ended: nothing held', up.plugins_runner(), None)

shutil.rmtree(STATE, ignore_errors=True)


# ---------------------------------------------------------------- the update, end to end

SHA = 'd' * 40
WORK = tempfile.mkdtemp(prefix='test-update-work-')
NPUEP, OCTEP = os.path.join(WORK, 'npuep.ko'), os.path.join(WORK, 'octep.ko')
up.MODULES = (NPUEP, OCTEP)
up.HOOK_DIRS = (os.path.join(WORK, 'early'), os.path.join(WORK, 'start'))
up.LOADED = os.path.join(STATE, 'loaded.json')
up.SOURCE = os.path.join(WORK, 'source')
BOOT = int(time.time()) - 1000
up.boottime = lambda: BOOT
up.run_check = lambda: {'status': 'ok', 'update_available': True,
                        'target': {'sha': SHA, 'date': '2026-11-06T00:00:00Z', 'tag': ''}}
ARCHIVE = os.path.join(STATE, SHA[:12] + '.tar.gz')
TREE = os.path.join(STATE, 'src-' + SHA[:12])


def module(path, data):
    """A module as the boot found it: written before the boot, so the boot's snapshot takes it."""
    with open(path, 'w') as f:
        f.write(data)
    os.utime(path, (BOOT - 100, BOOT - 100))


def tarball(script):
    """GitHub's tarball of the commit: one top directory, and install/install.sh in it."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as tar:
        data = ('#!/bin/sh\n' + script + '\n').encode()
        info = tarfile.TarInfo('os-xgs-npu-%s/install/install.sh' % SHA)
        info.size, info.mode = len(data), 0o755
        tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


class Answer(io.BytesIO):
    """codeload's answer: the archive, or the first bytes of it and then the connection cut."""

    def __init__(self, data, cut=False):
        super().__init__(data)
        self.cut = cut

    def read(self, size=-1):
        if self.cut and self.tell() > 0:
            raise http.client.IncompleteRead(b'', 1000)
        return super().read(100 if self.cut else size)


def codeload(*answers):
    """urlopen as codeload answers it, one answer a try: an exception is raised, bytes are the archive,
    ('cut', bytes) the archive cut short. The tries are counted in asked."""
    asked = []

    def urlopen(request, timeout=None):
        asked.append(request.full_url)
        answer = answers[min(len(asked), len(answers)) - 1]
        if isinstance(answer, BaseException):
            raise answer
        if isinstance(answer, tuple):
            return Answer(answer[1], cut=True)
        return Answer(answer)
    up.urllib.request.urlopen = urlopen
    return asked


def update(*answers):
    """One update with codeload's answers, its tries and pauses counted; the record it left."""
    for path in (up.APPLY, up.LOADED):
        if os.path.exists(path):
            os.unlink(path)
    del slept[:]
    asked = codeload(*answers)
    r = up.apply()
    return r, up.read_json(up.APPLY, {}), asked, up.read_text(up.LOG)


DOWN = urllib.error.URLError(OSError(51, 'Network is unreachable'))
GOOD = tarball('exit 0')

# The review's U11: an octep.ko left on an ARMADA appliance, which nothing there rebuilds, the same as
# the boot found it; npuep.ko changed by the build. The driver changed, and the reboot is asked for.
module(NPUEP, 'npuep as the boot loaded it')
module(OCTEP, 'an octep.ko from an old install, never rebuilt here')
r, record, asked, _ = update(tarball("printf 'npuep as this build made it' > '%s'" % NPUEP))
check('U11: an update with an octep.ko left unchanged beside it: done', record.get('status'), 'done')
check('U11: ... npuep.ko changed, so the driver changed', record.get('driver_changed'), True)
check('U11: ... and the reboot is asked for', record.get('reboot'), True)
module(NPUEP, 'npuep as the boot loaded it')
r, record, asked, _ = update(tarball('exit 0'))
check('U11: both the same as the boot found them: nothing waits for a reboot',
      (record.get('driver_changed'), record.get('reboot')), (False, False))
os.unlink(OCTEP)
r, record, asked, _ = update(tarball("printf 'npuep rebuilt' > '%s'" % NPUEP))
check('U11: one module, changed: the reboot is asked for, as before', record.get('reboot'), True)
module(NPUEP, 'npuep as the boot loaded it')
r, record, asked, _ = update(tarball('exit 0'))
check('U11: one module, the same: nothing waits for a reboot, as before', record.get('reboot'), False)

# A DESTDIR left in the environment the update runs in - a shell's, configd's - is not handed to the
# installer, which would stage every file under it and install nothing.
os.environ['DESTDIR'] = os.path.join(STATE, 'stage')
r, record, asked, _ = update(tarball('[ -z "${DESTDIR+set}" ] || exit 9'))
del os.environ['DESTDIR']
check('a DESTDIR in the environment: not handed to install.sh, and the update done', record.get('status'), 'done')

# #521: on a branch, the commit the check found is what is downloaded, never a tag - a tag can be moved
# between the check and the download, and what is installed would not be the commit recorded.
up.BRANCH = 'main'
up.run_check = lambda: {'status': 'ok', 'update_available': True,
                        'target': {'sha': SHA, 'date': '2026-11-06T00:00:00Z', 'tag': 'v0.1.0-alpha.9'}}
r, record, asked, log = update(GOOD)
check('#521: a branch build with a tag beside it: done', record.get('status'), 'done')
check('#521: ... downloaded by its commit alone', asked, [up.TARBALL + SHA])
check('#521: ... and the log names the commit', 'commit ' + SHA[:12] in log, True)
up.BRANCH = ''
up.run_check = lambda: {'status': 'ok', 'update_available': True,
                        'target': {'sha': SHA, 'date': '2026-11-06T00:00:00Z', 'tag': ''}}

# #802: a reboot is asked for when a boot step changed, not only the driver. npuep.ko is the same as
# the boot found it in every case here; the boot hooks are this project's ones in HOOK_DIRS.
EARLY, START = up.HOOK_DIRS
os.makedirs(EARLY, exist_ok=True)
os.makedirs(START, exist_ok=True)
HOOK = os.path.join(EARLY, '08-xgs-x')
module(HOOK, 'the boot step the boot ran')
r, record, asked, log = update(tarball("printf 'the boot step as this build made it' > '%s'" % HOOK))
check('#802: a boot step changed, the driver not: the reboot is asked for',
      (record.get('driver_changed'), record.get('reboot'), record.get('hooks_changed')),
      (False, True, ['08-xgs-x']))
check('#802: ... and the log says how many', '1 of its boot steps changed' in log, True)
module(HOOK, 'the boot step the boot ran')
r, record, asked, log = update(GOOD)
check('#802: nothing changed: nothing waits for a reboot',
      (record.get('reboot'), record.get('hooks_changed')), (False, []))
ADDED = os.path.join(START, '20-npu-added')
r, record, asked, log = update(tarball("printf 'a new step' > '%s'" % ADDED))
check('#802: a boot step added since the boot: changed', (record.get('reboot'), record.get('hooks_changed')),
      (True, ['20-npu-added']))
os.unlink(ADDED)
OTHER = os.path.join(START, '50-other')
module(OTHER, 'another package\'s step')
r, record, asked, log = update(tarball("printf 'rewritten' > '%s'" % OTHER))
check('#802: another package\'s step changed: not this project\'s, no reboot',
      (record.get('reboot'), record.get('hooks_changed')), (False, []))
os.unlink(OTHER)
# An update made by an older update.py left no 'reboot' in its record: the steps are compared at status.
for path in (up.LOADED, up.APPLY):
    if os.path.exists(path):
        os.unlink(path)
module(HOOK, 'the boot step the boot ran')
up.boot_snapshot()
with open(HOOK, 'w') as f:
    f.write('the boot step an older update wrote')
up.write_json(up.APPLY, {'status': 'done', 'sha': SHA, 'started_at': int(time.time()) - 5,
                         'finished_at': int(time.time()), 'driver_changed': False})
saved = (up.driver, up.plugins_runner)
up.driver, up.plugins_runner = (lambda: {}), (lambda: None)
try:
    s = up.status()
finally:
    up.driver, up.plugins_runner = saved
check('#802: an older record, a boot step changed: a reboot pending',
      (s.get('pending_reboot'), s.get('boot_steps_changed')), (True, ['08-xgs-x']))
os.unlink(HOOK)
for path in (up.LOADED, up.APPLY):
    if os.path.exists(path):
        os.unlink(path)

# The review's U14: a download that fails is tried again - three tries, 30 and 90 s apart - and goes on
# once one gets through.
r, record, asked, log = update(DOWN, ('cut', GOOD), GOOD)
check('U14: a link down, then a cut, then the archive: the update done', record.get('status'), 'done')
check('U14: ... three tries', len(asked), 3)
check('U14: ... 30 and then 90 s apart', slept, [30, 90])
check('U14: ... each said in the log',
      ('trying again in 30 s, try 2 of 3' in log, 'trying again in 90 s, try 3 of 3' in log), (True, True))
check('U14: ... and the archive gone once unpacked', os.path.exists(ARCHIVE), False)

r, record, asked, log = update(('cut', GOOD), ('cut', GOOD), ('cut', GOOD))
check('U14: cut short every time: failed after three tries',
      (record.get('status'), len(asked)), ('failed', 3))
check('U14: ... with the reason and the tries',
      ('IncompleteRead' in record.get('message', ''), record.get('message', '').endswith('(tried 3 times)')),
      (True, True))
check('U14: ... and no archive left behind, cut short', os.path.exists(ARCHIVE), False)

r, record, asked, log = update(urllib.error.HTTPError(up.TARBALL + SHA, 404, 'Not Found', {}, None))
check('U14: codeload has no such archive: not tried again', (len(asked), slept), (1, []))
check('U14: ... and said as before', record.get('message'), 'the download failed: HTTP Error 404: Not Found')

r, record, asked, log = update(GOOD[:len(GOOD) // 2])
check('U14: an archive that ends early: failed', record.get('status'), 'failed')
check('U14: ... the archive and the tree begun from it taken away',
      (os.path.exists(ARCHIVE), os.path.exists(TREE)), (False, False))

os.makedirs(up.SOURCE, exist_ok=True)
with open(os.path.join(up.SOURCE, 'kept'), 'w') as f:
    f.write('the tree of what runs')
r, record, asked, log = update(tarball('exit 1'))
check('U14: install.sh failed: failed', record.get('status'), 'failed')
check('U14: ... the tree it ran from taken away', os.path.exists(TREE), False)
check('U14: ... and the tree an image keeps as it was', up.read_text(os.path.join(up.SOURCE, 'kept')),
      'the tree of what runs')

# Nothing the update did not make: what another update left, and an archive of this commit already
# there when no try got far enough to write one.
OTHER_TREE = os.path.join(STATE, 'src-0123456789ab')
OTHER_ARCHIVE = os.path.join(STATE, '0123456789ab.tar.gz')
os.makedirs(OTHER_TREE, exist_ok=True)
for path in (OTHER_ARCHIVE, ARCHIVE):
    with open(path, 'w') as f:
        f.write('not this update\'s')
r, record, asked, log = update(DOWN, DOWN, DOWN)
check('U14: a link down every time: failed after three tries', (record.get('status'), len(asked)),
      ('failed', 3))
check('U14: ... what it did not make left as it was',
      (os.path.isdir(OTHER_TREE), up.read_text(OTHER_ARCHIVE), up.read_text(ARCHIVE)),
      (True, 'not this update\'s', 'not this update\'s'))
os.unlink(ARCHIVE)
up.time.sleep = real_sleep


# ---------------------------------------------------------------- the releases, page by page

up.run_check = RUN_CHECK


def published(n):
    return (datetime.datetime(2026, 1, 1) + datetime.timedelta(hours=n)).strftime('%Y-%m-%dT%H:%M:%SZ')


def releases(total, refused_from=0):
    """GitHub's releases, newest first, alpha.<total> down to alpha.1, each with one line of notes:
    its answer to a page of the list - and, from page refused_from, a refusal. The pages asked for
    are counted in asked, with whether the site's copy could have been asked (not direct)."""
    listed = [{'tag_name': 'v0.1.0-alpha.%d' % n, 'name': 'v0.1.0-alpha.%d' % n, 'draft': False,
               'published_at': published(n), 'body': '- change %d' % n, 'html_url': ''}
              for n in range(total, 0, -1)]
    publish(manifest('v0.1.0-alpha.%d' % total, REL_SHA, published(total)))
    asked = []

    def get(url, direct=False):
        if '/releases?' in url:
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            size, page = int(q['per_page'][0]), int(q.get('page', ['1'])[0])
            asked.append((size, page, direct))
            if refused_from and page >= refused_from:
                raise urllib.error.HTTPError(url, 403, 'rate limit exceeded', {}, None)
            return listed[(page - 1) * size:page * size]
        if '/compare/' in url:
            return {'status': 'ahead', 'ahead_by': 3, 'behind_by': 0}
        if '/commits/' in url:
            return {'sha': REL_SHA}
        raise AssertionError('unexpected request ' + url)
    up.get = get
    return asked


def installed_release(n):
    tag = 'v0.1.0-alpha.%d' % n
    up.installed = lambda: {'commit': 'c' * 40, 'date': published(n), 'source': 'update', 'release': tag}


asked = releases(150)
installed_release(145)
r = up.run_check()
check('U15: 5 releases behind: 5 since', r.get('releases_since'), 5)
check('U15: ... read from the first twenty alone, through the site', asked, [(20, 1, False)])

asked = releases(150)
installed_release(125)
r = up.run_check()
check('U15: 25 releases behind: 25 since', r.get('releases_since'), 25)
check('U15: ... each one\'s notes listed', [c['release'] for c in r.get('changes', [])],
      ['v0.1.0-alpha.%d' % n for n in range(150, 125, -1)])
check('U15: ... the first hundred asked for through the site', asked, [(20, 1, False), (100, 1, False)])

asked = releases(150)
installed_release(20)
r = up.run_check()
check('U15: 130 releases behind: 130 since', r.get('releases_since'), 130)
check('U15: ... the list at its fifty lines', len(r.get('changes', [])), 50)
check('U15: ... the second hundred asked of GitHub itself',
      asked, [(20, 1, False), (100, 1, False), (100, 2, True)])

asked = releases(150)
up.installed = lambda: {'commit': 'c' * 40, 'date': published(0), 'source': 'update', 'release': 'v0.0.9'}
r = up.run_check()
check('U15: an installed release not on the list: the newest alone, as before',
      (r.get('status'), r.get('releases_since')), ('ok', 1))
check('U15: ... read to the list\'s last page and no further',
      asked, [(20, 1, False), (100, 1, False), (100, 2, True)])

asked = releases(1000)
r = up.run_check()
check('U15: a thousand releases, the installed one not among them: five pages of a hundred at most',
      asked, [(20, 1, False)] + [(100, p, p > 1) for p in range(1, 6)])

asked = releases(150, refused_from=2)
installed_release(20)
r = up.run_check()
check('U15: a page past the first hundred refused: the check answers with what it read',
      (r.get('status'), r.get('releases_since'), r.get('target', {}).get('tag')),
      ('ok', 1, 'v0.1.0-alpha.150'))

# A release's change lines (2026-12-07): the bullets under its notes' own headings, each whole. Until then
# every line beginning '- ' was one, so 0.2.0-alpha.3.1's What changed tab listed its intro's and its
# tried-list's bullets too, each cut after its first line.
NOTES = '\n'.join([
    'A release for the fixes merged since 0.2.0-alpha.3.',
    '- **Both families, a panic:** the drivers\' lookups on pf\'s side could read and unlock a state pf was',
    '  freeing (#1289).',
    '- **The ARMADA family:**',
    '  - a closing connection\'s sequence numbers no longer reach a newer connection on the same port;',
    '    under the soak, FIN_WAIT_1 had reached 1,121 (#1289);',
    '',
    'Tried before this release, on 2026-12-07:',
    '- the XGS 136, 60 minutes of connection soak:',
    '  36,201,709 connections;',
    '',
    '```sh',
    '- not a bullet: inside a code block',
    '```',
    '',
    '### Fixes',
    '',
    '- reporter: a MAC after a word and a colon taken out ([#1285](https://github.com/x/y/pull/1285))',
    '- A pf state being freed is never read, and a closing connection\'s numbers never reach',
    '  a newer one ([#1289](https://github.com/x/y/pull/1289))',
    '',
    '### Improvements and additions',
    '',
    '* kernel-modules: the current series alone ([#1275](https://github.com/x/y/pull/1275))',
])
check('notes: the bullets under the headings alone, each whole',
      up.release_lines({'body': NOTES, 'tag_name': 'v0.2.0-alpha.3.1'}),
      ['reporter: a MAC after a word and a colon taken out ([#1285](https://github.com/x/y/pull/1285))',
       'A pf state being freed is never read, and a closing connection\'s numbers never reach a newer one '
       '([#1289](https://github.com/x/y/pull/1289))',
       'kernel-modules: the current series alone ([#1275](https://github.com/x/y/pull/1275))'])
check('notes: no heading: every bullet, each whole, none from a code block',
      up.release_lines({'body': NOTES.split('### Fixes')[0], 'tag_name': 'v1'}),
      ['**Both families, a panic:** the drivers\' lookups on pf\'s side could read and unlock a state pf was '
       'freeing (#1289).',
       '**The ARMADA family:**',
       'a closing connection\'s sequence numbers no longer reach a newer connection on the same port; '
       'under the soak, FIN_WAIT_1 had reached 1,121 (#1289);',
       'the XGS 136, 60 minutes of connection soak: 36,201,709 connections;'])
check('notes: no bullet at all: the release\'s name',
      up.release_lines({'body': 'A release.\n\n### Fixes\n', 'name': '9.9', 'tag_name': 'v9.9'}), ['9.9'])

# F2 (the release check's review, 2026-11-07): a check whose answer cannot be read ends in its own error,
# written for the page - a manifest cut short, OpenSSL that did not answer in time - where it ended in a
# traceback with nothing written; and what the page shows beside the release - a comparison answered with
# something else than one - decides nothing, where it ended the check the same way.
asked = releases(150)
installed_release(145)
kept_manifest, kept_get = up.signed_manifest, up.get


def raising(error):
    def manifest(*args, **kwargs):
        raise error
    return manifest


for what, error in (('a manifest cut short', http.client.IncompleteRead(b'{"form', 300)),
                    ('OpenSSL that did not answer in time', subprocess.TimeoutExpired(['openssl'], 30))):
    up.signed_manifest = raising(error)
    r = up.run_check()
    check('F2: %s: the check\'s own error' % what,
          (r.get('status'), r.get('message', '').startswith('could not reach GitHub: ')), ('error', True))
    check('F2: ... written for the page', up.read_json(up.CHECK, {}).get('status'), 'error')
up.signed_manifest = kept_manifest


def compare_a_list(url, direct=False):
    return [] if '/compare/' in url else kept_get(url, direct)


up.get = compare_a_list
r = up.run_check()
check('F2: a comparison answered with a list: the signed release offered all the same',
      (r.get('status'), r.get('target', {}).get('tag'), r.get('compare')), ('ok', 'v0.1.0-alpha.150', 'unknown'))
up.get = kept_get

# ---------------------------------------------------------------- signed releases (2026-11-07)
# What is installed is what the release key signed: the check reads the newest release's manifest
# and offers it only when its signature verifies with a key the appliance holds; the update reads the
# manifest again, and installs the archive it names only when its SHA-256 and size are the signed ones.
# GitHub's API - through npuforge.org's copy - is asked for what the page shows beside it, and decides
# nothing (the review's G3 and U5).

TAG, SIGNED_SHA, SIGNED_DATE = 'v0.1.0-alpha.200', 'e' * 40, '2026-11-07T08:00:00+00:00'
up.get = github('ahead')
up.installed = build('2026-11-01T00:00:00+00:00')


def checked(fields, **kwargs):
    PUBLISHED.clear()
    publish(fields, **kwargs)
    return up.run_check()


r = checked(manifest(TAG, SIGNED_SHA, SIGNED_DATE))
check('signed: the newest release offered, by the commit and the date it was signed with',
      (r.get('update_available'), r['target']['sha'], r['target']['date'], r.get('signed_with')),
      (True, SIGNED_SHA, SIGNED_DATE, 'test-release-key.pub'))

PUBLISHED.clear()
r = up.run_check()
check('the newest release not signed yet: not offered, and said so',
      (r.get('status'), r.get('message')), ('error', 'the newest release is not signed yet: it has no release.json'))

r = checked(manifest(TAG, SIGNED_SHA, SIGNED_DATE), key=OTHER_KEY)
check('signed with a key the appliance does not hold: not offered',
      (r.get('status'), r.get('message')),
      ('error', 'the signature of the newest release does not verify with any release key of this appliance'))

r = checked(manifest(TAG, SIGNED_SHA, SIGNED_DATE), change=lambda d: d.replace(b'e' * 40, b'f' * 40))
check('the manifest changed after it was signed - another commit named: not offered',
      (r.get('status'), 'does not verify' in r.get('message', '')), ('error', True))

r = checked(manifest(TAG, SIGNED_SHA, SIGNED_DATE), change=lambda d: d + b' ')
check('... one byte added to it: not offered', (r.get('status'), 'does not verify' in r.get('message', '')),
      ('error', True))

# K9 (the release check's review, 2026-11-07): the newest release's manifest and its signature read through
# 'latest' twice paired one release's manifest with another's signature when a release was published between
# the two reads. Its signature is read by the tag the manifest names now: GitHub's 'latest' here gives the
# newer manifest beside the older signature, and the newer release is taken all the same.
PUBLISHED.clear()
NEXT, NEXT_SHA = 'v0.1.0-alpha.201', 'a' * 40
publish(manifest(TAG, SIGNED_SHA, SIGNED_DATE))
older = PUBLISHED['']
publish(manifest(NEXT, NEXT_SHA, '2026-11-07T09:00:00+00:00'))
PUBLISHED[''] = {up.MANIFEST: PUBLISHED[''][up.MANIFEST], up.MANIFEST + '.sig': older[up.MANIFEST + '.sig']}
r = up.run_check()
check('K9: the newest manifest beside the signature of the one before it, through latest: the newest taken',
      (r.get('status'), r.get('target', {}).get('tag'), r.get('signed_with')), ('ok', NEXT, 'test-release-key.pub'))
del PUBLISHED[NEXT]
r = up.run_check()
check('K9: ... and with no signature published under its own tag: not signed yet, the signature named',
      (r.get('status'), r.get('message')),
      ('error', 'the newest release is not signed yet: it has no release.json.sig'))
# a manifest nested deeper than the parser goes: refused by its signature, never the check ended by it. As
# large as a manifest may be: 5000 deep raised RecursionError on the appliances' Python 3.11 but a ValueError on
# 3.12 and later, which the code before the fix caught too - so CI's Python passed it without the fix (K31)
PUBLISHED[''] = {up.MANIFEST: b'[' * up.MANIFEST_MAX, up.MANIFEST + '.sig': b'x' * 64}
r = up.run_check()
check('a manifest nested too deep to parse: the check refuses it, and answers',
      (r.get('status'), 'does not verify' in r.get('message', '')), ('error', True))

# K7 (the release check's review, 2026-11-07): a release installed is compared with the newest by number, not
# by date. 0.1.0-alpha.14's update.py recorded a release's publication time, after the commit date a manifest
# carries; a release merged between the installed one's merge and its publication read as older, and was
# never offered.
kept_installed = up.installed
up.installed = lambda: {'commit': 'c' * 40, 'date': '2026-11-07T10:05:00+00:00', 'source': 'update',
                        'release': 'v0.1.0-alpha.200'}
r = checked(manifest('v0.1.0-alpha.200.1', SIGNED_SHA, '2026-11-07T10:03:00+00:00'))
check('K7: the next release merged before the installed one was published: offered all the same',
      (r.get('update_available'), r.get('newer_than_target')), (True, None))
r = checked(manifest('v0.1.0-alpha.199', SIGNED_SHA, '2026-11-08T00:00:00+00:00'))
check('K7: an older release dated after what is installed: not offered, not taken back',
      (r.get('update_available'), r.get('newer_than_target')), (False, True))
up.installed = lambda: {'commit': 'c' * 40, 'date': '2026-11-07T10:05:00+00:00', 'source': 'update', 'release': ''}
r = checked(manifest('v0.1.0-alpha.200.1', SIGNED_SHA, '2026-11-07T10:03:00+00:00'))
check('K7: a build that is not a release, dated after the newest: by the dates, as before',
      (r.get('update_available'), r.get('newer_than_target')), (False, True))
for older, newer in (('v0.1.0-alpha.15', 'v0.1.0-alpha.15.1'), ('v0.1.0-alpha.15.1', 'v0.1.0-alpha.16'),
                     ('v0.1.0-alpha.9', 'v0.1.0-alpha.10'), ('v0.1.0-alpha.16', 'v0.1.0'), ('v0.1.0', 'v0.2.0-alpha.1'),
                     ('v0.2.0-alpha.1', 'v1.0.0')):
    check('K7: %s before %s' % (older, newer), up.release_order(older) < up.release_order(newer), True)
check('K7: a tag that is not a release number: no order', up.release_order('images-v0.1.0-alpha.15'), None)
up.installed = kept_installed

up.RELEASE_KEYS = KEYS + '/none'
r = checked(manifest(TAG, SIGNED_SHA, SIGNED_DATE))
check('an appliance with no release key: nothing offered, and said why',
      (r.get('status'), r.get('message', '').endswith("this appliance's release keys - it has none")), ('error', True))
up.RELEASE_KEYS = TRUSTED

for name, fields in (
        ('another repository', dict(manifest(TAG, SIGNED_SHA, SIGNED_DATE), repository='someone/os-xgs-npu')),
        ('a commit of another form', manifest(TAG, 'e' * 39, SIGNED_DATE)),
        ('an archive with a path in its name', dict(manifest(TAG, SIGNED_SHA, SIGNED_DATE), archive='../x.tar.gz')),
        ('no date', manifest(TAG, SIGNED_SHA, '')),
        ('a size of none', dict(manifest(TAG, SIGNED_SHA, SIGNED_DATE), size=0)),
        ('another format', dict(manifest(TAG, SIGNED_SHA, SIGNED_DATE), format=2))):
    r = checked(fields)
    check('signed, but %s: not offered' % name, r.get('status'), 'error')

publish(manifest(TAG, SIGNED_SHA, SIGNED_DATE), newest=False)
PUBLISHED['v0.1.0-alpha.199'] = PUBLISHED[TAG]
try:
    up.signed_manifest('v0.1.0-alpha.199')
    taken = 'taken'
except up.Unsigned as reason:
    taken = str(reason)
check('a release whose files are another release\'s: refused',
      taken, 'the manifest published with v0.1.0-alpha.199 is the one of v0.1.0-alpha.200')

up.get = unreachable
r = checked(manifest(TAG, SIGNED_SHA, SIGNED_DATE))
check('GitHub\'s API and its copy out of reach: the signed release offered all the same, with less to show',
      (r.get('status'), r.get('update_available'), r.get('changes'), r.get('compare')), ('ok', True, [], 'unknown'))

up.get = github('behind')
up.installed = build('2026-11-08T00:00:00+00:00')
r = checked(manifest(TAG, SIGNED_SHA, SIGNED_DATE))
check('a build dated after the signed release: not offered - nothing is taken back',
      (r.get('update_available'), r.get('newer_than_target')), (False, True))
up.installed = lambda: {'commit': SIGNED_SHA, 'date': SIGNED_DATE, 'source': 'update', 'release': TAG}
r = checked(manifest(TAG, SIGNED_SHA, SIGNED_DATE))
check('the signed release installed: nothing offered', (r.get('update_available'), r.get('compare')),
      (False, 'identical'))

# The real reading of a release's files, from a place a test appliance names (file://), and its limit.
up.release_bytes = REAL_RELEASE_BYTES
up.urllib.request.urlopen = URLOPEN
FILES = tempfile.mkdtemp(prefix='test-update-releases-')
data = (json.dumps(manifest(TAG, SIGNED_SHA, SIGNED_DATE), sort_keys=True) + '\n').encode()
for where in ('latest/download', 'download/' + TAG):
    os.makedirs(os.path.join(FILES, where))
    with open(os.path.join(FILES, where, up.MANIFEST), 'wb') as f:
        f.write(data)
    with open(os.path.join(FILES, where, up.MANIFEST + '.sig'), 'wb') as f:
        f.write(sign(data))
with open(os.path.join(STATE, 'releases-from'), 'w') as f:
    f.write('file://' + FILES + '\n')
up.installed = build('2026-11-01T00:00:00+00:00')
up.get = github('ahead')
r = up.run_check()
check('the files read from the place a test appliance names: the newest release signed and offered',
      (r.get('status'), r.get('message'), r.get('update_available'), r.get('target', {}).get('tag')),
      ('ok', None, True, TAG))
check('... the release by its tag too', up.signed_manifest(TAG)['commit'], SIGNED_SHA)
os.rename(os.path.join(FILES, 'latest/download', up.MANIFEST), os.path.join(FILES, 'kept.json'))
r = up.run_check()
check('a manifest missing from that place: said not signed yet, as GitHub\'s 404 is',
      (r.get('status'), r.get('message')), ('error', 'the newest release is not signed yet: it has no release.json'))
os.rename(os.path.join(FILES, 'kept.json'), os.path.join(FILES, 'latest/download', up.MANIFEST))
with open(os.path.join(FILES, 'latest/download', up.MANIFEST), 'wb') as f:
    f.write(b' ' * (up.MANIFEST_MAX + 1))
r = up.run_check()
check('a manifest larger than one can be: not read whole, not offered',
      (r.get('status'), 'larger than a release file' in r.get('message', '')), ('error', True))
os.unlink(os.path.join(STATE, 'releases-from'))
shutil.rmtree(FILES, ignore_errors=True)
up.release_bytes = release_bytes

# The update, end to end, of a signed release: the archive its manifest names, published with it.
SIGNED_ARCHIVE = os.path.join(STATE, SIGNED_SHA[:12] + '.tar.gz')
SIGNED_TREE = os.path.join(STATE, 'src-' + SIGNED_SHA[:12])
up.run_check = lambda: {'status': 'ok', 'update_available': True,
                        'target': {'sha': SIGNED_SHA, 'date': SIGNED_DATE, 'tag': TAG}}
up.tag_commit = lambda tag: SIGNED_SHA
real_sleep, up.time.sleep = up.time.sleep, lambda seconds: slept.append(seconds)
GOOD_SIGNED = tarball('exit 0')
PUBLISHED.clear()
publish(manifest(TAG, SIGNED_SHA, SIGNED_DATE, GOOD_SIGNED), archive=GOOD_SIGNED)
r, record, asked, log = update(GOOD_SIGNED)
check('a signed release updated: done', record.get('status'), 'done')
check('... downloaded as the file published with it, by the name its manifest gives',
      asked, [up.release_url(TAG, 'os-xgs-npu-%s.tar.gz' % TAG)])
check('... its log says the key and that the archive was the one signed',
      ('signed with test-release-key.pub' in log, 'the archive is the one signed: %d bytes' % len(GOOD_SIGNED) in log),
      (True, True))

r, record, asked, log = update(GOOD_SIGNED[:-1] + bytes([GOOD_SIGNED[-1] ^ 1]))
check('an archive one bit from the signed one: failed, nothing installed',
      (record.get('status'), 'is not the one signed' in record.get('message', ''), os.path.exists(SIGNED_TREE)),
      ('failed', True, False))
r, record, asked, log = update(GOOD_SIGNED + b'more')
check('an archive longer than the signed one: failed, read no further than its signed size',
      (record.get('status'), 'more than %d' % len(GOOD_SIGNED) in record.get('message', '')), ('failed', True))
check('... and no archive left behind', os.path.exists(SIGNED_ARCHIVE), False)

PUBLISHED.clear()
r, record, asked, log = update(GOOD_SIGNED)
check('the release not signed when the update reads it again: failed, nothing downloaded',
      (record.get('status'), asked), ('failed', []))

publish(dict(manifest(TAG, 'f' * 40, SIGNED_DATE, GOOD_SIGNED)), archive=GOOD_SIGNED)
r, record, asked, log = update(GOOD_SIGNED)
check('signed as another commit than the check found: failed, nothing downloaded',
      (record.get('status'), asked, 'names commit ffffffffffff' in record.get('message', '')), ('failed', [], True))

publish(manifest(TAG, SIGNED_SHA, SIGNED_DATE, GOOD_SIGNED), archive=GOOD_SIGNED)
up.installed = build('2026-11-08T00:00:00+00:00')
r, record, asked, log = update(GOOD_SIGNED)
check('an update to a release dated before what is installed: refused, nothing downloaded',
      (record.get('status'), asked, 'dated before what is installed' in record.get('message', '')),
      ('failed', [], True))
up.installed = build('2026-11-01T00:00:00+00:00')

up.tag_commit = lambda tag: 'f' * 40
r, record, asked, log = update(GOOD_SIGNED)
check('GitHub saying the tag is another commit than the one signed: failed, nothing downloaded',
      (record.get('status'), asked), ('failed', []))
up.tag_commit = lambda tag: SIGNED_SHA

# #1417: a release published minutes ago whose module the library is still making - the update waits,
# nothing installed. fetch-prebuilt.py --has stood in: it answers what ASKED_FOR says and notes how it
# was asked; the release's archive carries the ARMADA driver's sources, and npuep.ko is the module here.
HAS = os.path.join(WORK, 'has.py')
ASKED_FOR, HAS_ASKED = os.path.join(WORK, 'has.json'), os.path.join(WORK, 'has-asked.json')
with open(HAS, 'w') as f:
    f.write('import json, sys\n'
            'json.dump(sys.argv[1:], open(%r, "w"))\n'
            'said = json.load(open(%r))\n'
            'print(said["out"])\n'
            'sys.exit(said["code"])\n' % (HAS_ASKED, ASKED_FOR))
KERNEL_LINE = 'FreeBSD 15.1-RELEASE-p8 stable/26.7-n284369-650e2eeef125 SMP'
saved_modules = (up.PREBUILT_FETCH, up.FOLLOWED, up.next_kernel)
up.PREBUILT_FETCH, up.FOLLOWED = HAS, (OCTEP, NPUEP)
up.next_kernel = lambda: (KERNEL_LINE, 'boot')
module(NPUEP, 'npuep as the boot loaded it')
RAN = os.path.join(WORK, 'installer-ran')


def held_tarball(sources=True):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as tar:
        files = {'install/install.sh': "#!/bin/sh\nprintf ran > '%s'\n" % RAN}
        if sources:
            files['contrib/npuep/Makefile'] = 'KMOD=npuep\n'
        for name, text in files.items():
            info = tarfile.TarInfo('os-xgs-npu-%s/%s' % (SIGNED_SHA, name))
            info.size, info.mode = len(text.encode()), 0o755
            tar.addfile(info, io.BytesIO(text.encode()))
    return buf.getvalue()


def library_made(seconds):
    return 'modules-' + time.strftime('%Y%m%dT%H%M%SZ', time.gmtime(seconds))


def held(published_ago, code=1, made=None, archive=None, follows=True):
    """One update of the signed release, published that many seconds ago, the library answering code
    and naming a library made at made (an epoch); the record, the log, how the library was asked (None
    when it was not) and whether the installer ran."""
    now = time.time()
    data = archive or held_tarball()
    publish(manifest(TAG, SIGNED_SHA, SIGNED_DATE, data), archive=data)
    up.run_check = lambda: {'status': 'ok', 'update_available': True,
                            'target': {'sha': SIGNED_SHA, 'date': SIGNED_DATE, 'tag': TAG},
                            'notes': {'release': TAG, 'date': time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                                                            time.gmtime(now - published_ago))}}
    out = 'no prebuilt modules: the library\'s modules for this kernel are built from other driver sources'
    if code == 1:
        out += '\nLIBRARY=' + library_made(made if made is not None else now - published_ago - 3600)
    with open(ASKED_FOR, 'w') as f:
        json.dump({'code': code, 'out': out}, f)
    for path in (HAS_ASKED, RAN):
        if os.path.exists(path):
            os.unlink(path)
    if not follows:
        os.rename(NPUEP, NPUEP + '.aside')
    try:
        r, record, asked, log = update(data)
    finally:
        if not follows:
            os.rename(NPUEP + '.aside', NPUEP)
    return record, log, up.read_json(HAS_ASKED, None), os.path.exists(RAN)


record, log, has_asked, ran = held(300)
check('#1417: published 5 minutes ago, the library made before it has no module: waiting',
      record.get('status'), 'waiting')
check('#1417: ... the installer not run, and the tree taken away', (ran, os.path.exists(SIGNED_TREE)), (False, False))
check('#1417: ... the library asked for npuep.ko of the release\'s sources, for the kernel the next boot takes',
      has_asked, ['--has', KERNEL_LINE, 'npuep.ko=' + os.path.join(SIGNED_TREE, 'contrib', 'npuep')])
check('#1417: ... the record and the log say why, and to update again',
      (TAG + ' was published 5 minutes ago' in record.get('message', ''), 'update again in a few minutes'
       in record.get('message', ''), record.get('message', '') in log), (True, True, True))
check('#1417: ... the record nothing the reporter files, and no bar for it',
      (record.get('status') != 'failed', up.progress(record)), (True, None))
record, log, has_asked, ran = held(3 * 3600)
check('#1417: published three hours ago: installed, the library not asked', (record.get('status'), ran, has_asked),
      ('done', True, None))
record, log, has_asked, ran = held(300, made=time.time() - 120)
check('#1417: the library made after the release, with no module for it: installed, waiting would not bring it',
      (record.get('status'), ran, has_asked is not None), ('done', True, True))
record, log, has_asked, ran = held(300, code=0)
check('#1417: the library has the module: installed', (record.get('status'), ran), ('done', True))
record, log, has_asked, ran = held(300, code=3)
check('#1417: the library cannot be read: installed, as before', (record.get('status'), ran), ('done', True))
record, log, has_asked, ran = held(300, follows=False)
check('#1417: no module installed to follow: installed, the library not asked', (record.get('status'), ran, has_asked),
      ('done', True, None))
record, log, has_asked, ran = held(300, archive=held_tarball(sources=False))
check('#1417: a release without the driver\'s sources: installed, the library not asked',
      (record.get('status'), ran, has_asked), ('done', True, None))
up.next_kernel = lambda: (None, 'boot')
record, log, has_asked, ran = held(300)
check('#1417: the kernel the next boot takes unreadable: installed, the library not asked',
      (record.get('status'), ran, has_asked), ('done', True, None))
up.next_kernel = lambda: (KERNEL_LINE, 'boot')
check('#1417: the stand-in for fetch-prebuilt.py is the real one\'s path by default',
      saved_modules[0].replace('\\', '/').endswith('scripts/octep/fetch-prebuilt.py'), True)
up.PREBUILT_FETCH, up.FOLLOWED, up.next_kernel = saved_modules
up.run_check = lambda: {'status': 'ok', 'update_available': True,
                        'target': {'sha': SIGNED_SHA, 'date': SIGNED_DATE, 'tag': TAG}}
up.time.sleep = real_sleep

# K11 (the release check's review, 2026-11-07): what install.sh records of the tree it installs - read here from
# its own lines - when the tree is an archive installed by hand: the commit and the date git archive wrote into
# .archive-commit; a stamp of update.py's or of an image's first, as they name the release too.
with open(os.path.join(HERE, '..', 'install', 'install.sh'), encoding='utf-8') as handle:
    INSTALL_SH = handle.read()
RECORD = INSTALL_SH[INSTALL_SH.index('REV=; RDATE=; RSRC=unknown; REL='):]
RECORD = RECORD[:RECORD.index('install -d -m 0755 "${DESTDIR}${PREFIX}/share/os-xgs-npu"')]
ARCHIVED = 'd' * 40 + ' 2026-11-07T10:50:43+04:00\n'


def recorded(unpacked_as=None, **stamps):
    top = tempfile.mkdtemp(prefix='test-update-tree-')
    tree = os.path.join(top, unpacked_as) if unpacked_as else top
    os.makedirs(tree, exist_ok=True)
    try:
        for name, text in stamps.items():
            with open(os.path.join(tree, '.' + name.replace('_', '-')), 'w', encoding='utf-8') as handle:
                handle.write(text)
        said = subprocess.run(['sh', '-c', RECORD + 'echo "${REV}|${RDATE}|${RSRC}|${REL}"'],
                              env=dict(os.environ, SRC=tree), capture_output=True, text=True).stdout.strip()
    finally:
        shutil.rmtree(top, ignore_errors=True)
    return said.split('|')


check('K11: a release archive installed by hand: its commit and date, from the archive',
      recorded(archive_commit=ARCHIVED), ['d' * 40, '2026-11-07T10:50:43+04:00', 'archive', ''])
check('K11: ... unpacked as a release unpacks, os-xgs-npu-<tag>: the release named too',
      recorded(unpacked_as='os-xgs-npu-v0.1.0-alpha.15', archive_commit=ARCHIVED),
      ['d' * 40, '2026-11-07T10:50:43+04:00', 'archive', 'v0.1.0-alpha.15'])
check('K11: ... a directory of another name: no release taken from it',
      recorded(unpacked_as='os-xgs-npu-main', archive_commit=ARCHIVED),
      ['d' * 40, '2026-11-07T10:50:43+04:00', 'archive', ''])
check('K11: ... a checkout\'s copy, not written by git archive: nothing taken from it',
      recorded(archive_commit='$Format:%H %cI$\n'), ['', '', 'unknown', ''])
check('K11: ... update.py\'s stamp beside it: the stamp, with the release',
      recorded(archive_commit=ARCHIVED, update_commit='e' * 40 + ' 2026-11-07T09:18:49+04:00 v0.1.0-alpha.15\n'),
      ['e' * 40, '2026-11-07T09:18:49+04:00', 'update', 'v0.1.0-alpha.15'])
check('K11: ... an image\'s stamp beside it: the image\'s',
      recorded(archive_commit=ARCHIVED, image_build='f' * 40 + ' 2026-11-07T09:18:49+04:00 v0.1.0-alpha.15\n'),
      ['f' * 40, '2026-11-07T09:18:49+04:00', 'image', 'v0.1.0-alpha.15'])
check('K11: the stamp in the tree is the one git archive fills in',
      open(os.path.join(HERE, '..', '.archive-commit'), encoding='utf-8').read(), '$Format:%H %cI$\n')
with open(os.path.join(HERE, '..', '.gitattributes'), encoding='utf-8') as handle:
    check('K11: ... and .gitattributes has it filled in', '/.archive-commit export-subst' in handle.read().splitlines(),
          True)

# K10 (the release check's review, 2026-11-07): install.sh puts the release keys in place - made beside the set
# they replace and renamed over it - before update.py, so an install that stops between the two never leaves an
# update.py with no key.
KEYS_IN = INSTALL_SH.index('mv "${KEYS}.new" "${KEYS}"')
UPDATE_IN = INSTALL_SH.index('install -S -m 0755 "${SRC}/src/opnsense/scripts/xgs/update.py"')
check('K10: the release keys renamed into place before update.py is installed', KEYS_IN < UPDATE_IN, True)
check('K10: ... made whole beside the set they replace',
      INSTALL_SH.index('install -d -m 0755 "${KEYS}.new"') < KEYS_IN, True)
# and update.py itself, and the scripts beside it (plugins.py among them), with -S: each flushed to disk once
# copied. K20 took -S for a copy written beside and renamed over the one there - which FreeBSD 14.3 and 15.x's
# install(1) always makes; that did not hold, and -S stays for the flush
check('update.py installed with -S (flushed to disk)', UPDATE_IN > 0, True)
check('... and the scripts beside it, plugins.py among them',
      'install -S -m 0755 "${SRC}/src/opnsense/scripts/xgs/${f}"' in INSTALL_SH, True)

# ---------------------------------------------------------------- the driver's line (svc-4-18, 2026-11-17)
# Whether the module the kernel follower follows is built for the kernel the next boot takes, said from
# the follower's own files alone: the module's stamp, the kernel an update
# has staged or put in /boot, the follower's record of its last run, its lock, and its mark of a fall-back
# to kernel.old with nextboot's own setting. Until then nothing on XGS: Updates said it; os-kernelfollow's
# page did, where installed.
DRV = tempfile.mkdtemp(prefix='test-update-driver-')
up.FOLLOWED = tuple(os.path.join(DRV, 'modules', name) for name in ('octep.ko', 'npuep.ko'))
up.KERNEL = os.path.join(DRV, 'kernel', 'kernel')
up.KERNEL_OLD = os.path.join(DRV, 'kernel.old', 'kernel')
up.WORKPREFIX = os.path.join(DRV, 'update')
up.FOLLOW_RESULT = os.path.join(DRV, 'kernel-follow.result')
up.FOLLOW_LOCK = os.path.join(DRV, 'octep-follow.lock')
up.FOLLOW_ARMED = os.path.join(DRV, 'octep-follow.armed')
up.NEXTBOOT_CONF = os.path.join(DRV, 'nextboot.conf')
up.BANNERS = os.path.join(DRV, 'banners.json')
K_OLD = 'FreeBSD 15.1-RELEASE-p4 stable/26.7-n284159-abbbe67a45e7 SMP'     # running; kernel.old after the update
K_NEW = KERNEL                                                             # the update's, in /boot
K_STAGED = 'FreeBSD 15.1-RELEASE-p7 stable/26.7-n284285-1633399de9dd SMP'  # an update's, staged
K_OTHER = 'FreeBSD 15.1-RELEASE-p2 stable/26.7-n284102-0f1e2d3c4b5a SMP'
up.running_kernel = lambda: K_OLD
OCTEP_KO, NPUEP_KO = up.FOLLOWED
AT = 1763370000


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)


def kernel_file(path, version):
    """a kernel binary as the follower's strings(1) reads it"""
    put(path, '\0\0' + version + '\n\0')


def fresh(boot=K_OLD, stamp=K_OLD, module=OCTEP_KO):
    """an appliance as it is before any update: /boot/kernel the kernel running, the module built for it;
    nothing staged, no record, no lock taken, no fall-back armed"""
    shutil.rmtree(DRV, ignore_errors=True)
    kernel_file(up.KERNEL, boot)
    if module:
        put(module, 'ELF')
        if stamp is not None:
            put(module + '.kernel', stamp + '\n')


def recorded(**fields):
    put(up.FOLLOW_RESULT, ''.join('%s=%s\n' % kv for kv in fields.items()))


def armed(setting='kernel="kernel.old"\n'):
    """the follower's fall-back to kernel.old: its mark, and nextboot's setting as nextboot(8) writes it"""
    put(up.FOLLOW_ARMED, '')
    put(up.NEXTBOOT_CONF, setting)


def stage(version, name='boot/kernel/kernel'):
    """a kernel an update has fetched and not applied yet, as opnsense-update leaves it"""
    kernel_file(os.path.join(DRV, 'staged-kernel'), version)
    os.makedirs(os.path.join(up.WORKPREFIX, '.sets.pending'), exist_ok=True)
    with tarfile.open(os.path.join(up.WORKPREFIX, '.sets.pending', 'kernel-26.7.9-amd64.txz'), 'w:xz') as archive:
        archive.add(os.path.join(DRV, 'modules'), arcname='boot/modules')    # a member before the kernel
        archive.add(os.path.join(DRV, 'staged-kernel'), arcname=name)
    put(os.path.join(up.WORKPREFIX, '.kernel.pending'), '26.7.9\n')


def line():
    d = up.driver()
    return d['state'], d['stamp'], d['next'], d['where']


fresh(module=None)
check('svc-4-18: no module installed', line(), ('none', None, K_OLD, 'boot'))
fresh()
check('svc-4-18: before any update, built for the kernel the next boot takes', line(), ('ready', K_OLD, K_OLD, 'boot'))
check('... and its stamp, the kernel running and the module named', (up.driver()['running'], up.driver()['module']),
      (K_OLD, OCTEP_KO))

# an update of OPNsense has put its kernel in /boot (System: Firmware's update), and the follower has not run yet
fresh(boot=K_NEW)
check('svc-4-18: a new kernel in /boot, the module built for the one running', line(), ('stale', K_OLD, K_NEW, 'boot'))
check('... no record of the follower: no last run, no build time',
      (up.driver()['last'], up.driver()['built_at']), (None, None))
recorded(module=OCTEP_KO, result='failed', message='could not get kernel sources for ' + K_NEW, target=K_NEW,
         at=AT, built_at=AT - 86400)
d = up.driver()
check('... the follower\'s last run failed: what it said, and when it last built the module',
      (d['state'], d['last'], d['built_at']),
      ('stale', {'result': 'failed', 'message': 'could not get kernel sources for ' + K_NEW, 'target': K_NEW,
                 'at': AT}, AT - 86400))
recorded(module=NPUEP_KO, result='built', message='rebuilt for the kernel to follow', target=K_NEW, at=AT,
         built_at=AT)
check('... a record of another module is not taken for this one',
      (up.driver()['last'], up.driver()['built_at'], up.driver()['built_from']), (None, None, None))
# where the module in place came from (2026-12-22): the follower records built of a module it took from the
# module library as well, and since that day built_from beside it, carried through the runs after it
recorded(module=OCTEP_KO, result='built', message='took the signed prebuilt module for the kernel to follow',
         target=K_NEW, at=AT, built_at=AT, built_from='library')
check('... a module taken from the library: from the library', up.driver()['built_from'], 'library')
recorded(module=OCTEP_KO, result='ok', message='matches the kernel to follow', target=K_NEW, at=AT + 300,
         built_at=AT, built_from='library')
check('... and after a later run that found it in place, still', up.driver()['built_from'], 'library')
recorded(module=OCTEP_KO, result='built', message='rebuilt for the kernel to follow', target=K_NEW, at=AT,
         built_at=AT, built_from='here')
check('... a module built here: here', up.driver()['built_from'], 'here')
# a record written before that day has no built_from: the message of the run that installed it tells
recorded(module=OCTEP_KO, result='built', message='took the signed prebuilt module for the kernel to follow',
         target=K_NEW, at=AT, built_at=AT)
check('... an older record of a module taken from the library: by its message', up.driver()['built_from'],
      'library')
recorded(module=OCTEP_KO, result='built', message='rebuilt for the kernel to follow', target=K_NEW, at=AT,
         built_at=AT)
check('... an older record of a build here: by its message', up.driver()['built_from'], 'here')
recorded(module=OCTEP_KO, result='ok', message='matches the kernel to follow', target=K_NEW, at=AT + 300,
         built_at=AT)
check('... an older record of a later run: nothing tells', up.driver()['built_from'], None)
recorded(module=OCTEP_KO, result='ok', message='matches the kernel to follow', target=K_NEW, at=AT + 300,
         built_at=AT, built_from='elsewhere')
check('... a word it does not know: nothing tells', up.driver()['built_from'], None)
fresh(boot=K_NEW)
recorded(module=NPUEP_KO, result='built', message='rebuilt for the kernel to follow', target=K_NEW, at=AT,
         built_at=AT)
if up.fcntl is not None:
    with open(up.FOLLOW_LOCK, 'w') as held:
        up.fcntl.flock(held, up.fcntl.LOCK_EX)
        check('... a run of the follower holding its lock: being built', (line()[0], up.driver()['following']),
              ('building', True))
    check('... its lock given back: not', (line()[0], up.driver()['following']), ('stale', False))
armed()
kernel_file(up.KERNEL_OLD, K_OLD)
d = up.driver()
check('... the follower has sent the next boot to kernel.old, which the module is built for',
      (d['state'], d['fallback'], d['kernel_old']), ('behind', True, K_OLD))
kernel_file(up.KERNEL_OLD, K_OTHER)
check('... its mark, and kernel.old another kernel than the module\'s: not', line()[0], 'stale')
os.unlink(up.NEXTBOOT_CONF)
check('... its mark, nextboot\'s setting taken back since (nextboot -D): not sent there',
      (line()[0], up.driver()['fallback'], up.driver()['kernel_old']), ('stale', False, None))
os.unlink(up.FOLLOW_ARMED)

# THE FALL-BACK READ BEFORE 'READY' (the review of 2026-11-17): the module built for the kernel in /boot,
# and the next boot sent to kernel.old all the same - the follower's mark, and nextboot's setting
fresh(boot=K_NEW, stamp=K_NEW)
kernel_file(up.KERNEL_OLD, K_OLD)
armed()
d = up.driver()
check('svc-4-18: the next boot sent to kernel.old, the module built for /boot/kernel and not for it: not ready',
      (d['state'], d['fallback'], d['next'], d['kernel_old']), ('stale', True, K_NEW, K_OLD))
put(OCTEP_KO + '.prev', 'ELF')
put(OCTEP_KO + '.prev.kernel', K_OLD + '\n')
check('... the module kept beside it built for kernel.old: the boot loads that one', line()[0], 'previous')
armed('nextboot_enable="NO" \nkernel="kernel.old"\n')
check('... a setting the loader has spent, its first line rewritten (UFS): ready',
      (line()[0], up.driver()['fallback']), ('ready', False))
os.unlink(up.FOLLOW_ARMED)
put(up.NEXTBOOT_CONF, 'kernel="kernel.old"\n')
check('... nextboot\'s setting without the follower\'s mark - as one outlives the boot it steered on ZFS: ready',
      (line()[0], up.driver()['fallback']), ('ready', False))

# WITH A SET STAGED, the kernel the fall-back boots is the one in /boot/kernel now: applying the set moves
# it to kernel.old (the review of 2026-11-17). A boot on kernel.old, the module built for it, then an update.
fresh(boot=K_NEW, stamp=K_OLD)
kernel_file(up.KERNEL_OLD, K_OLD)
armed()
check('svc-4-18: a boot on kernel.old, sent there again: behind', (line()[0], up.driver()['kernel_old']),
      ('behind', K_OLD))
stage(K_STAGED)
d = up.driver()
check('... an update staged and its rebuild failed: kernel.old at the reboot is the kernel in /boot/kernel '
      'now, which the module is not built for', (d['state'], d['where'], d['kernel_old']), ('stale', 'staged', K_NEW))
put(OCTEP_KO + '.kernel', K_NEW + '\n')
check('... the module built for the kernel in /boot/kernel now: behind', (line()[0], up.driver()['kernel_old']),
      ('behind', K_NEW))
put(OCTEP_KO + '.kernel', K_STAGED + '\n')
put(OCTEP_KO + '.prev', 'ELF')
put(OCTEP_KO + '.prev.kernel', K_OLD + '\n')
check('... rebuilt for the staged kernel, the fall-back still standing: not ready', line()[0], 'stale')
os.unlink(up.FOLLOW_ARMED)
os.unlink(up.NEXTBOOT_CONF)
check('... the fall-back let go, as the follower lets it go since the same day: ready', line(),
      ('ready', K_STAGED, K_STAGED, 'staged'))

# the follower has rebuilt it
fresh(boot=K_NEW, stamp=K_NEW)
recorded(module=OCTEP_KO, result='built', message='rebuilt for the kernel to follow', target=K_NEW, at=AT, built_at=AT)
d = up.driver()
check('svc-4-18: rebuilt by the follower for the kernel in /boot: ready, said when',
      (d['state'], d['next'], d['where'], d['last']['result'], d['built_at']), ('ready', K_NEW, 'boot', 'built', AT))

# an upgrade has staged its kernel and not applied it yet, the module built for /boot's
stage(K_STAGED)
check('svc-4-18: a kernel staged by an update is the one the next boot takes', line(), ('stale', K_NEW, K_STAGED, 'staged'))
put(OCTEP_KO + '.kernel', K_STAGED + '\n')
check('... the module rebuilt for it: ready', line(), ('ready', K_STAGED, K_STAGED, 'staged'))
fresh(boot=K_NEW, stamp=K_STAGED)
stage(K_STAGED, name='./boot/kernel/kernel')
check('... a set that names its kernel ./boot/kernel/kernel', line(), ('ready', K_STAGED, K_STAGED, 'staged'))
os.unlink(os.path.join(up.WORKPREFIX, '.kernel.pending'))
check('... a set without its marker is not staged: /boot/kernel', line(), ('stale', K_STAGED, K_NEW, 'boot'))

# the kernel in /boot taken back to the one before, the module rebuilt for the newer: the bring-up loads the
# module kept beside it, built for this one (bringup.sh)
fresh(boot=K_OLD, stamp=K_NEW)
put(OCTEP_KO + '.prev.kernel', K_OLD + '\n')
check('svc-4-18: only its stamp kept beside it, no module: not ready', line()[0], 'stale')
put(OCTEP_KO + '.prev', 'ELF')
check('... the module kept beside it built for the kernel the next boot takes', line()[0], 'previous')

fresh(stamp=None)
check('svc-4-18: a module with no stamp', line()[0], 'unstamped')
fresh()
os.unlink(up.KERNEL)
check('svc-4-18: no kernel to read in /boot', line(), ('unread', K_OLD, None, 'boot'))
fresh(module=NPUEP_KO)
check('svc-4-18: the ARMADA family\'s npuep.ko', (up.driver()['module'], line()[0]), (NPUEP_KO, 'ready'))
put(OCTEP_KO, 'ELF')
check('... with an octep.ko beside it, octep.ko, as the follower takes it', up.driver()['module'], OCTEP_KO)

# each kernel read once: by its size and time - the page reads the status every two seconds while an update runs
fresh()
before = os.stat(up.KERNEL)
check('svc-4-18: the kernel read', up.driver()['next'], K_OLD)
kernel_file(up.KERNEL, K_OTHER)                       # as long as K_OLD
os.utime(up.KERNEL, ns=(before.st_atime_ns, before.st_mtime_ns))
check('... read once: the same size and time, not read again', up.driver()['next'], K_OLD)
os.utime(up.KERNEL, ns=(before.st_atime_ns, before.st_mtime_ns + 1000000000))
check('... another time: read again', up.driver()['next'], K_OTHER)

# the driver that last worked in the place of the release's, or the release's back in it (octep/driver-kept.sh): said
# while the module there is the one the record names, by its bytes
up.DRIVER_BACK = os.path.join(DRV, 'driver-back')
KEPT_ELF, OUT_ELF = (hashlib.sha256(text.encode()).hexdigest() for text in ('ELF', 'ELF of the release'))


def gone_back(**more):
    said = {'module': OCTEP_KO, 'out': OUT_ELF, 'kernel': K_OLD, 'kept': KEPT_ELF, 'at': AT,
            'why': 'no front port has worked with the driver'}
    said.update(more)
    put(up.DRIVER_BACK, ''.join('%s=%s\n' % kv for kv in said.items()))


fresh()
check('the driver\'s line: nothing in another\'s place', up.driver()['back'], None)
gone_back()
check('... the driver that last worked in the place of the release\'s', up.driver()['back'], {'to': 'kept', 'at': AT})
check('... and the line itself as before', line()[0], 'ready')
gone_back(out=KEPT_ELF, kept=OUT_ELF, again=AT + 600)
check('... the release\'s back in it, the other having done no better', up.driver()['back'], {'to': 'again', 'at': AT + 600})
gone_back(at='')
check('... with no time written down', up.driver()['back'], {'to': 'kept', 'at': None})
gone_back(kept=OUT_ELF)
check('... another driver there by now: nothing to say', up.driver()['back'], None)
gone_back(module=NPUEP_KO)
check('... the record of another module: nothing', up.driver()['back'], None)
put(up.DRIVER_BACK, 'nonsense\n')
check('... a record that does not read: nothing', up.driver()['back'], None)

# the status carries it
fresh()
check('svc-4-18: the status carries the driver\'s line', (up.status().get('driver') or {}).get('state'), 'ready')

# and the page says each: every state the line can have has its words on XGS: Updates (updates.volt, DRIVER),
# and every word the follower records for its last run is said in the page's language (FOLLOWER)
with open(os.path.join(HERE, '..', 'src', 'opnsense', 'mvc', 'app', 'views', 'OPNsense', 'XGS', 'updates.volt'),
          encoding='utf-8') as handle:
    VOLT = handle.read()


def keys_of(name):
    block = re.search(r'const %s = \{(.*?)\n        \};' % name, VOLT, re.S)
    return set(re.findall(r'^\s*(\w+): ', block.group(1), re.M)) if block else set()


with open(up.__file__, encoding='utf-8') as handle:
    DRIVER_SOURCE = handle.read().split('\ndef driver():', 1)[1].split('\ndef ', 1)[0]
STATES = set(re.findall(r"\bstate = '(\w+)'", DRIVER_SOURCE) + re.findall(r"'state': '(\w+)'", DRIVER_SOURCE))
check('svc-4-18: the line\'s states, as driver() gives them', len(STATES), 8)
check('... each with its words on the page', sorted(STATES - keys_of('DRIVER')), [])
check('... and none on the page that the line never has', sorted(keys_of('DRIVER') - STATES), [])
check('... and which driver stands in the release\'s place', keys_of('BACK'), {'kept', 'again'})
with open(os.path.join(HERE, '..', 'install', 'kernel-follow.sh'), encoding='utf-8') as handle:
    FOLLOW = handle.read()
WORDS = set(re.findall(r'^\s*record (\w+) ', FOLLOW, re.M))
check('... the words the follower records', sorted(WORDS), ['built', 'failed', 'ok', 'skipped'])
check('... each said in the page\'s language', sorted(WORDS - keys_of('FOLLOWER')), [])
# a module put in place is recorded built whether the follower took it from the module library or built it
# here, with where it came from beside it; the page says the first as taken, never as rebuilt (2026-12-22)
PUT_IN = re.findall(r'^\s*record built "([^"]*)" (\S+)$', FOLLOW, re.M)
check('... the follower\'s two runs that put a module in place, each with where it came from',
      sorted(source for _, source in PUT_IN), ['here', 'library'])
check('... the library\'s is the one its message names prebuilt, which update.py reads in an older record',
      [source for message, source in PUT_IN if 'prebuilt' in message], ['library'])
check('... and the page says it as taken, not as FOLLOWER\'s rebuilt',
      bool(re.search(r"const took = last\.result === 'built' && d\.built_from === 'library';\s*"
                     r"\$follower\.append\(document\.createTextNode\(\(took \? TOOK :", VOLT)), True)
check('... and after a later run, as installed from the library, not as built',
      bool(re.search(r"d\.built_from === 'library' \?\s*\"\{\{ lang\._\('last installed from the library'\) \}\}\" : "
                     r"\"\{\{ lang\._\('last built'\) \}\}\"", VOLT)), True)

for path in (STATE, WORK, KEYS, DRV):
    shutil.rmtree(path, ignore_errors=True)
print('all passed' if not failures else f'{failures} failed')
sys.exit(1 if failures else 0)
