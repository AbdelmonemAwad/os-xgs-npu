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
"""scripts/xgs/plugins.py's check against a made-up plugin in a temporary directory: a check that
fails is the check's answer and leaves the last update's record as it was; an update that finished
during the check keeps its own; and a failure an older check wrote there is not shown once a later
check has found the release. And since 2026-11-06 (the review's G10): one check at a time - one
asked while another runs waits for it and takes its answer - and the page's Check answered at once,
the check running on in the background.
    python3 tools/test-plugins.py

Regression tests for: #1410, #1416
"""
import fcntl
import json
import os
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'opnsense',
                                'scripts', 'xgs'))
import plugins  # noqa: E402

failures = 0


def check(name, got, want):
    global failures
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s' % ('ok  ' if ok else 'FAIL', name) + ('' if ok else ': got %r, want %r' % (got, want)))


root = tempfile.mkdtemp(prefix='plugins-test-')
share = os.path.join(root, 'share')
script = os.path.join(share, 'os-demo', 'self-update.py')
os.makedirs(os.path.dirname(script))
open(script, 'w').close()
plugins.SHARE = share
plugins.STATE = os.path.join(root, 'check.json')
plugins.PROGRESS = os.path.join(root, 'progress.json')
plugins.SEEN = os.path.join(root, 'seen.json')
plugins.CHECK_LOCK = os.path.join(root, 'check.lock')
plugins.CHECKING = os.path.join(root, 'checking.json')
plugins.START_LOCK = os.path.join(root, 'start.lock')
plugins.PLUGINS = [('os-demo', script, 'a demo')]
plugins.MIRROR = 'https://mirror.invalid'
plugins.remember_installed = lambda: None
plugins.running = lambda path: False
REAL_RUNNER_ALIVE = plugins.runner_alive
plugins.runner_alive = lambda prog: False
plugins.suits = lambda name: True
plugins.source_path = lambda path: None
plugins.RETRY_PAUSE = 0
LAST = os.path.join(share, 'os-demo', 'update.json')
UPDATED = {'status': 'updated', 'message': 'updated to v1.0.1 (abc)', 'tag': 'v1.0.1', 'sha': 'abc', 'at': 1000}
FOUND = {'tag': 'v1.0.1', 'sha': 'abc', 'take': False, 'compare': 'identical'}
with open(os.path.join(share, 'os-demo', 'installed.json'), 'w') as handle:
    json.dump({'commit': 'abc', 'date': '2026-10-30T09:00:00Z'}, handle)


def write_last(record):
    with open(LAST, 'w') as handle:
        json.dump(record, handle)


asked = []


def answers(*replies):
    """ask() as self-update.py check answers it: a failure written where the plugin keeps its last
    update's record, as its say() does; a release found, printed and not written. Each ask's API is
    kept in asked."""
    queue = list(replies)
    del asked[:]

    def ask(path, api):
        asked.append(api)
        reply = queue.pop(0)
        if reply.get('status') == 'failed':
            write_last(dict(reply, at=int(time.time())))
        elif reply.get('status') == 'updated':
            write_last(dict(reply, at=int(time.time())))
        return reply
    return ask


def row():
    return plugins.listing()['plugins'][0]


RESET = {'status': 'failed', 'message': 'could not reach GitHub: <urlopen error [Errno 54] Connection reset by peer>'}

# Both the copy and GitHub fail, each asked twice: the check's answer says so, the last update stays.
write_last(UPDATED)
plugins.ask = answers(RESET, RESET, RESET, RESET)
r = [p for p in plugins.check()['plugins'] if p['name'] == 'os-demo'][0]
check('a fast reset is asked again, of the copy and of GitHub', asked, [plugins.MIRROR, plugins.MIRROR, '', ''])
check('a failed check is the check\'s answer', (r['check_status'], r['check_message'][:22]), ('failed', 'could not reach GitHub'))
check('a failed check leaves the last update as it was', json.load(open(LAST)), UPDATED)
check('the page shows the last update, not the failure', (r['last_status'], r['last_message']), ('updated', UPDATED['message']))

# The copy fails twice, GitHub answers: no trace of the copy's failure.
write_last(UPDATED)
plugins.ask = answers(RESET, RESET, FOUND)
plugins.check()
r = row()
check('the copy failed and GitHub answered: the release found', r['latest'], 'v1.0.1')
check('the copy failed and GitHub answered: the last update as it was', json.load(open(LAST)), UPDATED)

# A plugin updated by its own program after the check, to a release the check did not see: what the
# check found is older than what is installed, and is not an update to it.
OLDER = {'plugins': {'os-demo': {'status': 'found', 'tag': 'v1.0.0', 'sha': 'old', 'take': True}}}
with open(plugins.STATE, 'w') as handle:
    json.dump(dict(OLDER, at=900), handle)
r = row()
check('updated after the check: nothing is offered', (r['take'], r['latest'], r['latest_sha']), (False, 'v1.0.1', 'abc'))
with open(plugins.STATE, 'w') as handle:
    json.dump(dict(OLDER, at=1100), handle)
r = row()
check('a check later than the update offers what it found', (r['take'], r['latest'], r['latest_sha']), (True, 'v1.0.0', 'old'))

# The same where the check had nothing to offer: the release it named was the one installed then.
with open(plugins.STATE, 'w') as handle:
    json.dump({'at': 900, 'plugins': {'os-demo': dict(OLDER['plugins']['os-demo'], take=False)}}, handle)
r = row()
check('updated after a check with nothing to offer: the newest known is the one installed',
      (r['take'], r['latest'], r['latest_sha']), (False, 'v1.0.1', 'abc'))

# A reset, then the copy answers on the second ask: GitHub is not asked at all.
plugins.ask = answers(RESET, FOUND)
plugins.check()
check('a reset, then the copy answers: asked twice, GitHub not at all', asked, [plugins.MIRROR, plugins.MIRROR])
check('a reset, then the copy answers: the release found', row()['latest'], 'v1.0.1')

# A refusal is no connection failure: not asked again.
REFUSED = {'status': 'failed', 'message': 'GitHub refused the request (403)'}
plugins.ask = answers(REFUSED, REFUSED)
plugins.check()
check('a refusal is not asked again', asked, [plugins.MIRROR, ''])

# A failure that took long - a timeout - is not asked again.
plugins.RETRY_FAST = -1
plugins.ask = answers(RESET, RESET)
plugins.check()
check('a slow failure is not asked again', asked, [plugins.MIRROR, ''])
plugins.RETRY_FAST = 15

# No update ever: a failed check leaves no record behind.
os.unlink(LAST)
plugins.ask = answers(RESET, RESET, RESET, RESET)
plugins.check()
check('no update ever: a failed check leaves no record', os.path.exists(LAST), False)

# An update that finished during the check keeps its own record.
write_last(UPDATED)
done = {'status': 'updated', 'message': 'updated to v1.0.2 (def)', 'tag': 'v1.0.2', 'sha': 'def'}
plugins.ask = answers(done, FOUND)
plugins.check()
check('an update that finished meanwhile keeps its record', json.load(open(LAST)).get('message'), done['message'])

# What a check before the fix wrote there: not shown once a later check has found the release.
write_last(dict(RESET, at=int(time.time()) - 3600))
plugins.ask = answers(FOUND)
plugins.check()
r = row()
check('an older failure is not shown after a check found the release', (r['last_status'], r['last_message']), ('', ''))
plugins.write_json(plugins.STATE, {'at': int(time.time()) - 7200, 'plugins': {'os-demo': FOUND}})
r = row()
check('a failure newer than the last check is still shown', r['last_status'], 'failed')

# One check at a time: a check asked while another runs waits for it, and takes its answer rather than
# asking again. Until 2026-11-06 a second Check ran beside the first, each putting back the other's
# failure where the plugin keeps its last update's record.
gate, began, slow_asks = threading.Event(), threading.Event(), []


def slow(path, api):
    """A self-update's check that answers once the gate opens: GitHub slow to answer."""
    slow_asks.append(api)
    began.set()
    gate.wait(20)
    return FOUND


plugins.ask = slow
check('nothing under way, no check said to be', plugins.listing()['checking'], None)
first = threading.Thread(target=plugins.check)
first.start()
began.wait(20)
check('while a check runs, the list says so', plugins.listing()['checking'] is not None, True)
second_answer = {}
second = threading.Thread(target=lambda: second_answer.update(plugins.check()))
second.start()
time.sleep(0.5)
check('a second check waits for the first rather than ask beside it', (second.is_alive(), len(slow_asks)), (True, 1))
gate.set()
first.join(20)
second.join(20)
check('and takes its answer, asking no one again', (len(slow_asks), second_answer['plugins'][0]['latest']),
      (1, 'v1.0.1'))
check('both done: no check under way', plugins.listing()['checking'], None)

# A check that comes for the lock while the list only looks at it - check_locked() holds it shared for a
# moment - waited for no check: it asks, rather than take the answer of the check before it as its own.
# Until 2026-12-21 it took that answer whenever the check before had ended in the same second; the
# page's Check below met it now and then, on GitHub's runners, and started a second check.
fast_asks = []
plugins.ask = lambda path, api: (fast_asks.append(api), FOUND)[1]
plugins.write_json(plugins.STATE, dict(plugins.read_json(plugins.STATE), at=int(time.time())))
look = os.open(plugins.CHECK_LOCK, os.O_RDONLY)
fcntl.flock(look, fcntl.LOCK_SH)
letgo = threading.Timer(0.3, os.close, (look,))
letgo.start()
plugins.check()
letgo.join()
check('a check that met only the list looking at the lock asks all the same', len(fast_asks), 1)
plugins.ask = slow

# The page's Check: started in the background, detached, and the list answered at once with the check
# under way; a second press while it runs starts nothing. daemon(8) is a thread here.
gate.clear()
began.clear()
del slow_asks[:]
started, threads = [], []


class Detached:
    """subprocess for plugins.py, its Popen a thread that runs the check daemon(8) would have started."""

    def __getattr__(self, name):
        return getattr(subprocess, name)

    @staticmethod
    def Popen(argv, **kwargs):
        started.append(argv)
        thread = threading.Thread(target=plugins.check)
        thread.start()
        threads.append(thread)


plugins.subprocess = Detached()
try:
    at = time.monotonic()
    answer = plugins.check_start()
    took = time.monotonic() - at
    check('the page\'s Check answers at once (%.2f s) with the check under way' % took,
          (took < 2, answer['checking'] is not None, answer['plugins'][0]['name']), (True, True, 'os-demo'))
    began.wait(20)
    again = plugins.check_start()
    check('a second press while it runs starts nothing, and says a check is under way',
          (len(started), again['checking'] is not None), (1, True))
    check('what is started is the check itself, detached', started[0][:2] + started[0][-1:],
          ['/usr/sbin/daemon', '-f', 'check'])
    gate.set()
    for thread in threads:
        thread.join(20)
    check('the check done: asked once, its answer kept, and no check under way',
          (len(slow_asks), row()['latest'], plugins.listing()['checking']), (1, 'v1.0.1', None))
    check('the mark of the press gone with it', os.path.exists(plugins.CHECKING), False)
finally:
    plugins.subprocess = subprocess

# The project's update waits for a plugin a while, not for ever (the review's U8). sync starts the
# runner, here a thread that writes PROGRESS as run() does - its runner this process, alive - and
# waits until it is through, or until one plugin has run SYNC_WAIT seconds: then it says which plugin
# is still at it and which are queued after it, and returns; the runner goes on with them, stopping
# none. A runner that never starts, or stops, leaves its jobs to say how far it got.
plugins.runner_alive = REAL_RUNNER_ALIVE
plugins.AUTO = os.path.join(root, 'auto')
plugins.PLUGINS = [('os-a', script, 'one'), ('os-b', script, 'two')]
# whole seconds, as run() writes a job's start: a wait of 2 s is over between 1 and 2 s after it
plugins.SYNC_WAIT, plugins.RUNNER_START, plugins.WAIT_STEP = 2, 2, 0.05
plugins.check = lambda: {'plugins': [{'name': 'os-a', 'take': True}, {'name': 'os-b', 'take': True}]}
runners = []


def runner(takes, pid=None, stop_after=None):
    """spawn(), as a thread doing what run() does: each name in turn running, for takes[name] seconds,
    then done; the runner given as pid, this process unless said; stop_after names the job after
    which it stops without a word, as a runner that was killed."""
    def spawn(names):
        def work():
            # the runner and its first job in one write, as a runner that stops right after
            # its start is seen to have started that job
            prog = plugins.read_json(plugins.PROGRESS)
            prog['runner'] = pid or os.getpid()
            for name in names:
                prog['jobs'][name] = {'status': 'running', 'started_at': int(time.time())}
                plugins.write_json(plugins.PROGRESS, prog)
                time.sleep(takes[name])
                if name == stop_after:
                    return
                prog['jobs'][name] = {'status': 'done', 'tag': 'v2.0.0'}
                plugins.write_json(plugins.PROGRESS, prog)
            prog['finished_at'] = int(time.time())
            prog['runner'] = None
            plugins.write_json(plugins.PROGRESS, prog)
        thread = threading.Thread(target=work)
        thread.start()
        runners.append(thread)
    return spawn


def synced(spawn):
    """sync() with spawn as its runner, the runners of the case before it through first."""
    for thread in runners:
        thread.join(20)
    plugins.write_json(plugins.PROGRESS, {})
    plugins.spawn = spawn
    at = time.monotonic()
    lines = plugins.sync()
    return lines, time.monotonic() - at


lines, took = synced(runner({'os-a': 0.1, 'os-b': 0.1}))
check('both done in time: each said updated, as before (%.1f s)' % took, lines,
      ['os-a: updated v2.0.0', 'os-b: updated v2.0.0'])

lines, took = synced(runner({'os-a': 4, 'os-b': 0.1}))
check('the first still at it after SYNC_WAIT: the update stops waiting (%.1f s), not after its 4 s' % took,
      took < 3.5, True)
check('and says it is still being updated, not stopped, and the second queued after it',
      [line.split(' - ')[0] if line.startswith('os-a') else line for line in lines],
      ['os-a: still being updated after 0 minutes, and not stopped', 'os-b: queued after os-a, and updated after it'])
check('the update is not waiting for it any more while it runs', runners[-1].is_alive(), True)
for thread in runners:
    thread.join(20)
check('the runner went on with both, and finished', (plugins.read_json(plugins.PROGRESS)['jobs']['os-a']['status'],
      plugins.read_json(plugins.PROGRESS)['jobs']['os-b']['status'], plugins.read_json(plugins.PROGRESS)['runner']),
      ('done', 'done', None))

lines, took = synced(lambda names: None)
check('a runner that never starts: waited for RUNNER_START (%.1f s), the jobs said not come to' % took,
      (took < 4, lines), (True, ['os-a: not updated - the runner of the updates did not come to it',
                                 'os-b: not updated - the runner of the updates did not come to it']))

gone = subprocess.Popen([sys.executable, '-c', 'pass'])
gone.wait()
lines, took = synced(runner({'os-a': 0.2, 'os-b': 0.1}, pid=gone.pid, stop_after='os-a'))
check('a runner that stops: the one it ran said stopped, the one after it not come to (%.1f s)' % took,
      lines, ['os-a: not updated - the runner of the updates stopped before it ended',
              'os-b: not updated - the runner of the updates did not come to it'])
for thread in runners:
    thread.join(20)

# The step a failed update's bar stops at, from its self-update's message (issue 1122, the review's U20):
# a step over in less than the runner's half second was never seen, and an archive refused after its
# download said Check for updates.
for message, seen, want in (
        ('the archive of v1.0.1 is not the one signed: 9 bytes; nothing was installed', 'check', 'download'),
        ('v1.0.1 has no install/install.sh; nothing was installed', 'download', 'unpack'),
        ('v1.0.1: install/install.sh failed with status 3; see update.log', 'unpack', 'install'),
        ('the latest release is not signed yet: it has no release.json', 'check', 'check'),
        ('the archive of v1.0.1 is not the one signed', 'install', 'install')):
    check('a failed update stops at the step its message names, never before the one seen: %s' % want,
          plugins.stopped_at(message, seen), want)

# K32 (the release check before 0.1.0-alpha.15.1, its third review): npuforge.org's copy answering cut short,
# or nested deeper than the parser goes. confirmed_copy says '' - the update then asks GitHub itself - where it
# raised, and run() ended with the job written as running.
import http.client  # noqa: E402

REAL_URLOPEN = plugins.urllib.request.urlopen


class CopyAnswer:
    def __init__(self, body=b'', cut=False):
        self.body, self.cut = body, cut

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        if self.cut:
            raise http.client.IncompleteRead(b'{"tag_na', 200)
        return self.body


for what, answer in (('cut short (IncompleteRead)', CopyAnswer(cut=True)),
                     ('nested deeper than the parser goes', CopyAnswer(body=b'[' * 65536))):
    plugins.urllib.request.urlopen = lambda request, timeout=None, given=answer: given
    try:
        got = plugins.confirmed_copy('os-demo')
    except Exception as error:  # what ended the runner
        got = 'raised %s' % type(error).__name__
    check('K32: the copy answering %s: no copy taken, nothing raised' % what, got, '')
plugins.urllib.request.urlopen = REAL_URLOPEN

# issue 1409: a second start asked in the moment before the runner of the first has written its process
# number found no runner, and spawned a second one over the first one's queue. Here the runner takes
# 0.3 s to write its number; the second start, asked 0.1 s after the first, must be busy, and one
# runner only spawned.
plugins.runner_alive = REAL_RUNNER_ALIVE
plugins.write_json(plugins.PROGRESS, {})
spawned, answered = [], {}


def slow_spawn(names):
    spawned.append(names)

    def late():
        time.sleep(0.3)
        prog = plugins.read_json(plugins.PROGRESS)
        prog['runner'] = os.getpid()
        plugins.write_json(plugins.PROGRESS, prog)
    thread = threading.Thread(target=late)
    thread.start()
    runners.append(thread)


plugins.spawn = slow_spawn
first = threading.Thread(target=lambda: answered.__setitem__('first', plugins.start(['os-a'])))
first.start()
time.sleep(0.1)
answered['second'] = plugins.start(['os-b'])
first.join(20)
check('a second update asked while the first runner is not up yet is busy, not started (issue 1409)',
      answered['second']['status'], 'busy')
check('and one runner only was spawned for the two', len(spawned), 1)
for thread in runners:
    thread.join(20)


# issue 1411: sync() started its runner as start() did before issue 1409 - its look for a runner, then the
# check and the fetches, then its queue and spawn(), none of it under START_LOCK. Its runner here, as a
# start's, says its number 0.3 s after it is spawned and is through 1 s later. A start asked while sync()
# checks must leave sync() nothing to spawn; a start asked just after sync() has spawned must be busy.
def said_late(names):
    spawned.append(names)

    def late():
        time.sleep(0.3)
        prog = plugins.read_json(plugins.PROGRESS)
        prog['runner'] = os.getpid()
        plugins.write_json(plugins.PROGRESS, prog)
        time.sleep(1)
        prog = plugins.read_json(plugins.PROGRESS)
        prog['finished_at'], prog['runner'] = int(time.time()) + 1, None
        plugins.write_json(plugins.PROGRESS, prog)
    thread = threading.Thread(target=late)
    thread.start()
    runners.append(thread)


REAL_CHECK = plugins.check
in_check = threading.Event()


def slow_check():
    in_check.set()
    time.sleep(0.3)
    return REAL_CHECK()


plugins.write_json(plugins.PROGRESS, {})
plugins.spawn, plugins.check = said_late, slow_check
spawned, answered = [], {}
syncing = threading.Thread(target=lambda: answered.__setitem__('sync', plugins.sync()))
syncing.start()
in_check.wait(20)
answered['start'] = plugins.start(['os-b'])
syncing.join(20)
check('a start from the Plugins tab while sync() checks: started, and sync() spawns no second runner (issue 1411)',
      (answered['start']['status'], len(spawned)), ('started', 1))
check('and sync() says the Plugins tab has them', (answered.get('sync') or [''])[-1].split(':')[0],
      'the Plugins tab started updates while this one looked')
for thread in runners:
    thread.join(20)

plugins.check = REAL_CHECK
plugins.write_json(plugins.PROGRESS, {})
spawned, answered = [], {}
spawned_once = threading.Event()


def said_late_seen(names):
    said_late(names)
    spawned_once.set()


plugins.spawn = said_late_seen
syncing = threading.Thread(target=lambda: answered.__setitem__('sync', plugins.sync()))
syncing.start()
spawned_once.wait(20)
time.sleep(0.05)
answered['start'] = plugins.start(['os-b'])
syncing.join(20)
check('a start from the Plugins tab just after sync() spawned its runner: busy, one runner only (issue 1411)',
      (answered['start']['status'], len(spawned)), ('busy', 1))
for thread in runners:
    thread.join(20)

# the runner's own first write: run() itself, on an empty queue (no update, so no network), says its
# process number before anything else is written to progress
REAL_WRITE_JSON = plugins.write_json
written = []


def recording_write(path, data):
    if path == plugins.PROGRESS:
        written.append(dict(data))
    REAL_WRITE_JSON(path, data)


plugins.write_json = recording_write
plugins.run([])
plugins.write_json = REAL_WRITE_JSON
check('run() writes its process number in its first write of progress (issue 1409)',
      written[0].get('runner') if written else None, os.getpid())

print('all passed' if failures == 0 else '%d failed' % failures)
sys.exit(1 if failures else 0)
