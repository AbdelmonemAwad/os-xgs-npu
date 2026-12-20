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
"""The canary (docs/behaviour-tests.md, "The canary"): one lab appliance that takes each OPNsense release before
anyone else, once upstream.yml has seen it and every plugin's contract.json holds against it, and then runs
every plugin's behaviour tests on itself and keeps the record of the update.

PREPARED, NOT SWITCHED ON. Nothing runs it until its owner says so: the settings file says ENABLED=yes, and a
cron line and the start hook below are put in place by hand. It updates the appliance it runs on - an update
of a lab appliance by itself, which is the owner's word to give.

    canary.py status                  what it would do now; nothing changed
    canary.py run [--dry-run]         a release newer than this one whose issue says every plugin holds: the
                                      record before, then System: Firmware's own update (configctl firmware
                                      update), which reboots where the release needs it; and where an update it
                                      started is in and no firmware run, pkg or boot is going on - a release that
                                      changed packages alone, with no reboot - the check after-boot makes
    canary.py after-boot [--dry-run]  where an update it started has reached its release, once no firmware run,
                                      pkg or boot is going on (it waits up to WAIT_LIMIT; the daily run takes it
                                      after that): the record after, every plugin's behaviour tests
                                      (tools/behaviour/run.py --local), record-update.py --dry-run, the result in
                                      RESULT, and - only with a token file - a comment on the release's issue,
                                      which it closes where everything passed. A comment that could not be posted
                                      is said in RESULT and in the state (posted: false); the check is not run again

THE RECORD. record-update.py runs --dry-run here, and its answer is in the comment: what it would write in
compat.json and the "verified on" lines. Writing them is a signed commit, and the appliance holds no signing
key, so the record is written by hand from the comment, in a signed commit.

ONE AT A TIME. run and after-boot take LOCK, without waiting: a second one while the first goes on says so and
does nothing.

SETTINGS, KEY=value a line in /usr/local/etc/xgs-canary.conf (CANARY_CONF):
    ENABLED   yes to act; anything else: status only
    NAME      how the pages call this appliance, record-update.py's --name ("the second XGS 3300")
    BASE      its working folder: os-xgs-npu/ and plugins/<name>/, public clones, pulled at each use
    TOKEN     a file holding a token that may comment on and close os-xgs-npu's issues; none: nothing posted,
              the result kept for whoever reads it

THE GATE. The release is the one in the title of upstream.yml's open issue ("OPNsense X is out; this is
verified against Y"), and the issue's body must say every plugin read holds ("N of N plugins hold against"):
contract-check.py's own line. A release with no such issue, or a plugin that does not hold, is not taken.
upstream.yml titles a release N.N or N.N.N, as opnsense/core tags them; a title with a hotfix's _N is read
too, and compared as one more number (26.7.10_1 after 26.7.10).

Its cron line, once switched on (daily, before the owner's day):
    17 3 * * * root /usr/local/bin/python3 <BASE>/os-xgs-npu/tools/behaviour/canary.py run
and the after-boot run from a start hook of its own (/usr/local/etc/rc.syshook.d/start/95-canary, written by
hand), detached - the boot waits for each start hook, and the tests take up to an hour a plugin:
    /usr/sbin/daemon -f /usr/local/bin/python3 <BASE>/os-xgs-npu/tools/behaviour/canary.py after-boot
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

CONF = os.environ.get('CANARY_CONF', '/usr/local/etc/xgs-canary.conf')
STATE = os.environ.get('CANARY_STATE', '/var/db/xgs-canary/state.json')
RESULT = os.environ.get('CANARY_RESULT', '/var/db/xgs-canary/result.md')
REPO = 'AbdelmonemAwad/os-xgs-npu'
API = 'https://api.github.com'
LOCK = os.environ.get('CANARY_LOCK', '/var/db/xgs-canary/lock')
FIRMWARE_LOCK = '/tmp/pkg_upgrade.progress'     # held by OPNsense's firmware runs (scripts/firmware/launcher.sh)
BOOT_LOCK = '/var/run/booting'                  # held while rc.bootup runs (OPNsense's rc)
PGREP = '/bin/pgrep'
WAIT_LIMIT = 1800               # seconds after-boot waits for a firmware run, pkg or the boot to end
POLL = 10
TITLE = re.compile(r'^OPNsense (\d+\.\d+(?:\.\d+)?(?:_\d+)?) is out; this is verified against (\S+)$')
HOLD = re.compile(r'(\d+) of (\d+) plugins hold against')
PLUGINS = ('os-appcontrol', 'os-blocklists', 'os-clientless', 'os-configaudit', 'os-fallbackcrypto', 'os-fanctl',
           'os-filetypes', 'os-frontpanel', 'os-hotspotpolicy', 'os-kernelfollow', 'os-linkhealth', 'os-modsecurity',
           'os-netreport', 'os-openwisp', 'os-pimd', 'os-portguard', 'os-quota', 'os-sflow', 'os-trafficpriority',
           'os-useridentity', 'os-watchdog', 'os-whoisonline')


def settings(path=None):
    out = {'ENABLED': 'no', 'NAME': '', 'BASE': '/root/canary', 'TOKEN': ''}
    try:
        with open(path or CONF, encoding='utf-8') as handle:
            for line in handle:
                key, sep, value = line.strip().partition('=')
                if sep and not key.startswith('#'):
                    out[key.strip()] = value.strip().strip('"\'')
    except OSError:
        pass
    return out


def key(version):
    """26.7.10_2 as (26, 7, 10, 2): the release, its point and its hotfix, a part not there as 0."""
    found = re.match(r'\s*(\d+)\.(\d+)(?:\.(\d+))?(?:_(\d+))?', version or '')
    return tuple(int(p or 0) for p in found.groups()) if found else ()


def installed(run=subprocess.run):
    """This appliance's OPNsense, as opnsense-version -v prints it (26.7.10, or 26.7.10_2 with a hotfix)."""
    try:
        out = run(['/usr/local/sbin/opnsense-version', '-v'], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return ''
    return out.strip()


def held(path):
    """Whether a lock file is held by a run now; probed and let go at once, the file only opened to read."""
    import fcntl
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return False
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return True
    else:
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    finally:
        os.close(fd)


def quiet(run=subprocess.run):
    """Whether no firmware run, pkg or boot is going on: an update with no reboot is in once they end."""
    if held(FIRMWARE_LOCK) or held(BOOT_LOCK):
        return False
    try:
        return run([PGREP, '-a', '-x', 'pkg', 'pkg-static'], capture_output=True, text=True, timeout=10).returncode == 1
    except (OSError, subprocess.SubprocessError):
        return False


def get(url, token=None, data=None, method=None):
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header('Accept', 'application/vnd.github+json')
    if token:
        request.add_header('Authorization', 'Bearer ' + token)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode('utf-8') or 'null')


def release_issue(fetch=get):
    """(release, issue number, every plugin holds) of upstream.yml's open issue, or None."""
    issues = fetch('%s/repos/%s/issues?state=open&creator=app%%2Fgithub-actions&per_page=50' % (API, REPO))
    for issue in issues or []:
        found = TITLE.match(str(issue.get('title') or ''))
        if not found:
            continue
        held = HOLD.search(str(issue.get('body') or ''))
        holds = bool(held) and held.group(1) == held.group(2) and 'no longer hold' not in str(issue.get('body'))
        return found.group(1), issue.get('number'), holds
    return None


def load_state():
    try:
        with open(STATE, encoding='utf-8') as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def save_state(state):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE + '.new', 'w', encoding='utf-8') as handle:
        json.dump(state, handle, sort_keys=True)
    os.replace(STATE + '.new', STATE)


def pull(base, name, run=subprocess.run):
    """A public clone of one repository under base, brought to its main; True where it is there."""
    where = os.path.join(base, name if name == 'os-xgs-npu' else os.path.join('plugins', name))
    if os.path.isdir(os.path.join(where, '.git')):
        done = run(['git', '-C', where, 'pull', '--ff-only', '-q'], capture_output=True, text=True, timeout=300)
    else:
        os.makedirs(os.path.dirname(where), exist_ok=True)
        done = run(['git', 'clone', '-q', '--depth', '1', 'https://github.com/AbdelmonemAwad/%s.git' % name, where],
                   capture_output=True, text=True, timeout=600)
    return done.returncode == 0


def record(base, path, run=subprocess.run):
    """collect-update-record.sh's answer on this appliance, kept at path."""
    script = os.path.join(base, 'os-xgs-npu', 'tools', 'collect-update-record.sh')
    with open(path, 'w', encoding='utf-8') as handle:
        run(['/bin/sh', script], stdout=handle, stderr=subprocess.DEVNULL, timeout=300)


def plan(conf, state, version, issue, still=True):
    """What a run does now, as (what, why). still: no firmware run, pkg or boot is going on."""
    if conf.get('ENABLED') != 'yes':
        return 'nothing', 'not switched on (ENABLED=yes in %s)' % CONF
    if state.get('phase') == 'updating':
        target = state.get('target')
        if key(version) >= key(target) and still:
            return 'check', ('the update to %s it started is in, with nothing going on: checked now, as after-boot '
                             'does - a release with no reboot of its own' % target)
        return 'wait', 'an update to %s it started is not checked yet: after-boot does that' % target
    if issue is None:
        return 'nothing', 'no open issue of a new OPNsense release'
    release, number, holds = issue
    if key(release) <= key(version):
        return 'nothing', 'this appliance runs %s already, the release of issue #%s is %s' % (version, number, release)
    if not holds:
        return 'nothing', 'issue #%s does not say every plugin holds against %s' % (number, release)
    return 'update', 'OPNsense %s, issue #%s: every plugin holds' % (release, number)


def run_update(conf, dry, run=subprocess.run, fetch=get, now=time.time):
    state = load_state()
    version = installed(run)
    try:
        issue = release_issue(fetch)
    except Exception as e:
        issue = None
        print(json.dumps({'note': 'the issues could not be read: %s' % e}))
    still = state.get('phase') == 'updating' and quiet(run)
    what, why = plan(conf, state, version, issue, still)
    answer = {'what': what, 'why': why, 'installed': version}
    if what == 'check' and not dry:
        return dict(after_boot(conf, dry, run, fetch), why=why)
    if what != 'update' or dry:
        return answer
    base = conf['BASE']
    if not pull(base, 'os-xgs-npu', run):
        return dict(answer, what='nothing', why='os-xgs-npu could not be fetched')
    before = os.path.join(base, 'before-%s.txt' % issue[0])
    record(base, before, run)
    save_state({'phase': 'updating', 'target': issue[0], 'issue': issue[1], 'from': version, 'before': before,
                'at': int(now())})
    run(['/usr/local/sbin/configctl', 'firmware', 'update'], capture_output=True, text=True, timeout=120)
    return dict(answer, started=True)


def after_boot(conf, dry, run=subprocess.run, fetch=get, wait=0, sleep=time.sleep, clock=time.monotonic):
    state = load_state()
    version = installed(run)
    if conf.get('ENABLED') != 'yes' or state.get('phase') != 'updating':
        return {'what': 'nothing', 'why': 'no update of the canary\'s to check'}
    if key(version) < key(state.get('target')):
        return {'what': 'wait', 'why': 'runs %s, not %s yet' % (version, state.get('target'))}
    until = clock() + wait
    while not quiet(run):
        if clock() >= until:
            return {'what': 'wait', 'why': 'a firmware run, pkg or the boot is still going on: the daily run checks '
                                           'the update once they end'}
        sleep(POLL)
    base = conf['BASE']
    after = os.path.join(base, 'after-%s.txt' % state['target'])
    lines, failed = [], 0
    if not dry:
        pull(base, 'os-xgs-npu', run)
        record(base, after, run)
    runner = os.path.join(base, 'os-xgs-npu', 'tools', 'behaviour', 'run.py')
    for name in PLUGINS:
        if not os.path.isdir('/usr/local/opnsense/scripts/%s' % name[3:]) or (not dry and not pull(base, name, run)):
            continue
        tree = os.path.join(base, 'plugins', name)
        if not os.path.isdir(os.path.join(tree, 'tests', 'behaviour')):
            continue
        try:
            out = run([sys.executable, runner, tree, 'canary', '--local', '--json',
                       os.path.join(base, '%s.json' % name)], capture_output=True, text=True, timeout=3600)
        except subprocess.TimeoutExpired:
            # one plugin's tests that did not end are its failure, not the end of the check
            lines.append('FAIL  %s: its behaviour tests did not end within an hour' % name)
            failed += 1
            continue
        said = [line for line in out.stdout.splitlines() if line.startswith(('PASS', 'FAIL', 'SKIP'))]
        lines += said
        failed += out.returncode not in (0,)
    recorded = run([sys.executable, os.path.join(base, 'os-xgs-npu', 'tools', 'record-update.py'), '--name',
                    conf.get('NAME') or 'the canary', '--before', state['before'], '--after', after, '--dry-run'],
                   capture_output=True, text=True, timeout=300)
    text = ('OPNsense %s on %s, taken by the canary (tools/behaviour/canary.py):\n\n%s\n\nrecord-update.py --dry-run: '
            'exit %d\n\n```\n%s\n```\n' % (state['target'], conf.get('NAME') or 'the canary',
                                            '\n'.join('- ' + line for line in lines) or '- no behaviour test ran',
                                            recorded.returncode, (recorded.stdout + recorded.stderr)[-3000:]))
    passed = failed == 0 and recorded.returncode == 0
    posted, unposted = False, ''
    token = ''
    if conf.get('TOKEN') and os.path.isfile(conf['TOKEN']):
        with open(conf['TOKEN'], encoding='utf-8') as handle:
            token = handle.read().strip()
    if token and not dry:
        number = state.get('issue')
        # The check is done whatever GitHub answers: a comment that could not be posted is said, and kept
        # here, never a reason to run every test again at the next boot.
        try:
            fetch('%s/repos/%s/issues/%s/comments' % (API, REPO, number), token, json.dumps({'body': text}).encode(),
                  'POST')
            posted = True
            if passed:
                fetch('%s/repos/%s/issues/%s' % (API, REPO, number), token, json.dumps({'state': 'closed'}).encode(),
                      'PATCH')
        except Exception as e:
            unposted = '%s: %s' % ('the issue not closed' if posted else 'not posted', e)
    os.makedirs(os.path.dirname(RESULT), exist_ok=True)
    with open(RESULT, 'w', encoding='utf-8') as handle:
        handle.write(text + ('\n(%s)\n' % unposted if unposted else ''))
    if not dry:
        save_state({'phase': 'checked', 'target': state['target'], 'passed': passed, 'posted': posted,
                    'unposted': unposted})
    return {'what': 'checked', 'passed': passed, 'posted': posted, 'unposted': unposted, 'tests': len(lines),
            'failed': failed}


def take(path):
    """The canary's own lock, held for this run's life: an open file, or None where another run holds it."""
    import fcntl
    os.makedirs(os.path.dirname(path), exist_ok=True)
    handle = open(path, 'a')
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def main(argv):
    conf = settings()
    dry = '--dry-run' in argv
    command = argv[0] if argv else 'status'
    lock = None
    if command in ('run', 'after-boot'):
        lock = take(LOCK)
        if lock is None:
            print(json.dumps({'what': 'wait', 'why': 'another run of the canary is going on (%s)' % LOCK}))
            return 0
    if command == 'run':
        answer = run_update(conf, dry)
    elif command == 'after-boot':
        answer = after_boot(conf, dry, wait=WAIT_LIMIT)
    elif command == 'status':
        answer = run_update(conf, True)
        answer['state'] = load_state()
    else:
        sys.stderr.write(__doc__ + '\ncanary.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)\n')
        return 2
    print(json.dumps(answer, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
