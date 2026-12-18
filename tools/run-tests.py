#!/usr/bin/env python3
#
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
"""The whole off-appliance suite in one command, as checks.yml runs it: `make check` calls this.

checks.yml stays the one list, and each test keeps its own step there (CONTRIBUTING.md). Each step is
read, and the lines of its run block that are a plain `python3 tools/<name>.py [words]` or
`node <file>.mjs` are run here, in checks.yml's order, each once. Nothing else in a run block is ever
run here - not a git clone, not an apt-get, not a pip install: a step with no such line (a clone of
another repository, the cross-compile of the switch tool, OPNsense's trees) is named as left to CI,
and so is one that needs the pull request's token, and one that runs after a step of its job has put
what it installed on the job's PATH or in its environment (GITHUB_PATH, GITHUB_ENV): the style job's
test, which needs the checkers that job fetches. A step whose block installs PHP, jinja2, PyYAML or
pyflakes first is skipped, and said, where that is not here; --strict makes a skip fail the run.

GIT_DIR, GIT_WORK_TREE and GIT_INDEX_FILE are taken out of every test's environment: a test that makes
its own repository under a temporary directory would otherwise write into whichever one they name.

--coverage DIR runs the same steps under coverage.py, statements and branches: every Python process a
test starts - a hook's script run by `python3`, a tool run by sys.executable - measures itself, through
coverage.py's .pth file and COVERAGE_PROCESS_START, with DIR/bin first in PATH so that `python3` is
this interpreter. A test that runs a copy of a file from a temporary tree is counted against the
file it copied. The report covers every Python file of src/, tools/ and website/, a file no test runs
at 0%, the tests themselves left out, with a total for each of the three; --fail-under fails a total
under the floor. coverage.py is pinned with its hashes: tools/requirements-coverage.txt. On GitHub's
runner the totals and each file's figures also go into the run's summary. --shard K/N runs every Nth
step from the Kth, so N runners can share the work and one --report-only run puts their data together.

    python3 tools/run-tests.py                  # every step; exit 1 if any fails
    python3 tools/run-tests.py --list           # what would run here, and what is left to CI
    python3 tools/run-tests.py --only switch    # the steps whose command contains 'switch'
    python3 tools/run-tests.py --skip switch-qos
    python3 tools/run-tests.py --orphans        # exit 1 if a tools/test-*.py has no step in checks.yml
    python3 tools/run-tests.py --coverage coverage [--fail-under N] [--shard K/N | --report-only]
"""

import argparse
import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The only lines ever run: a Python tool of this tree, or a node test, with plain words after it.
COMMAND = re.compile(r'^(?:python3 (tools/[A-Za-z0-9_./-]+\.py)|node ([A-Za-z0-9_./-]+\.mjs))'
                     r'((?: [A-Za-z0-9_.=/-]+)*)$')

# What a step's block installs before its command, the word that says so, and how to tell it is here.
NEEDS = (
    ('php', 'php-cli', lambda: shutil.which('php') is not None),
    ('jinja2', 'jinja2', lambda: importlib.util.find_spec('jinja2') is not None),
    ('pyyaml', 'pyyaml', lambda: importlib.util.find_spec('yaml') is not None),
    ('pyflakes', 'pyflakes', lambda: importlib.util.find_spec('pyflakes') is not None),
)

GIT_ENV = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE')


def steps(checks):
    """(job, step name, [commands], [needs], why it is left to CI or '') for each step, in order"""
    out = []
    job = cur = block = None
    # the jobs a step of which has written to GITHUB_PATH or GITHUB_ENV: the steps after it run with what
    # that step installed there, which is not here
    installed = set()

    def close():
        if cur is None:
            return
        text = '\n'.join(cur['lines'] + cur['other'])
        cmds = [ln for ln in cur['lines'] if COMMAND.match(ln)]
        needs = [name for name, word, _ in NEEDS if word in text]
        why = ''
        if 'GH_TOKEN' in text or 'github.token' in text:
            why = "needs the pull request's token"
        elif not cmds:
            why = 'nothing in its block that runs here'
        elif cur['job'] in installed:
            why = 'needs what an earlier step of its job installed'
        if 'GITHUB_PATH' in text or 'GITHUB_ENV' in text:
            installed.add(cur['job'])
        out.append((cur['job'], cur['name'], cmds, needs, why))

    with open(checks, encoding='utf-8') as fh:
        for raw in fh:
            line = raw.rstrip('\n')
            stripped = line.strip()
            indent = len(line) - len(line.lstrip(' '))
            if block is not None:
                if stripped == '' or indent > block:
                    if stripped and not stripped.startswith('#'):
                        cur['lines'].append(stripped)
                    continue
                block = None
            m = re.match(r'^  ([A-Za-z0-9_-]+):\s*$', line)
            if m:
                close()
                job, cur = m.group(1), None
                continue
            m = re.match(r'^\s+- name:\s*(.+)$', line)
            if m and job:
                close()
                cur = {'job': job, 'name': m.group(1).strip().strip('"\''), 'lines': [], 'other': []}
                continue
            m = re.match(r'^(\s+)(?:- )?run:\s*(.*)$', line)
            if m and cur is not None:
                rest = m.group(2).strip()
                if rest in ('|', '>', '|-', '>-'):
                    block = len(m.group(1))
                else:
                    cur['lines'].append(rest)
                continue
            if cur is not None and stripped and not stripped.startswith('#'):
                cur['other'].append(stripped)
    close()
    return out


def plan(checks, only=(), skip=()):
    """(runs, left): runs = [(job, step, command)], each command once; left = [(job, step, why)]"""
    runs, left, seen = [], [], set()
    for job, name, cmds, needs, why in steps(checks):
        if why:
            left.append((job, name, why))
            continue
        missing = [n for n, _, here in NEEDS if n in needs and not here()]
        for cmd in cmds:
            if cmd in seen:
                continue
            seen.add(cmd)
            if only and not any(o in cmd for o in only):
                continue
            if cmd.startswith('python3 tools/run-tests.py') and cmd != 'python3 tools/run-tests.py --orphans':
                left.append((job, name, 'this runner itself'))
            elif any(s in cmd for s in skip):
                left.append((job, name, 'skipped: --skip'))
            elif missing:
                left.append((job, name, 'skipped: no %s here' % ', '.join(missing)))
            else:
                runs.append((job, name, cmd))
    return runs, left


def orphans(root, checks):
    """Each tools/test-*.py that no step of checks.yml runs"""
    named = {COMMAND.match(c).group(1) for _j, _n, cmds, _d, _w in steps(checks) for c in cmds}
    have = sorted('tools/' + f for f in os.listdir(os.path.join(root, 'tools'))
                  if f.startswith('test-') and f.endswith('.py'))
    return [t for t in have if t not in named]


def environment(cov_dir=None):
    env = {k: v for k, v in os.environ.items() if k not in GIT_ENV}
    if cov_dir:
        env['COVERAGE_PROCESS_START'] = os.path.join(cov_dir, 'coveragerc')
        env['PATH'] = os.path.join(cov_dir, 'bin') + os.pathsep + env.get('PATH', '')
    return env


def coverage_setup(root, cov_dir, keep=False):
    if importlib.util.find_spec('coverage') is None:
        sys.exit('--coverage needs coverage.py in this Python: %s -m pip install --require-hashes -r '
                 'tools/requirements-coverage.txt' % sys.executable)
    rc, shim = os.path.join(cov_dir, 'coveragerc'), os.path.join(cov_dir, 'bin', 'python3')
    os.makedirs(os.path.dirname(shim), exist_ok=True)
    if not keep:
        for f in os.listdir(cov_dir):
            if f.startswith('.coverage'):
                os.unlink(os.path.join(cov_dir, f))
    if keep and os.path.lexists(shim) and os.path.exists(rc):
        return  # another shard set it up
    if os.path.lexists(shim):
        os.unlink(shim)
    # A script, not a link: a link to a virtual environment's python starts the base Python without the
    # environment's packages, coverage.py among them, and its child would go unmeasured.
    with open(shim, 'w', encoding='utf-8') as fh:
        fh.write('#!/bin/sh\nexec %s "$@"\n' % shlex.quote(sys.executable))
    os.chmod(shim, 0o755)
    # Not [run] source: several tests run a copy of a tool or of models.py from a temporary tree, and
    # source would leave the copy unmeasured. Everything is measured; [paths] gives a copy's lines to
    # the file it was copied from, and the report keeps to the tree. A file no test runs at all is
    # added at 0% after the combine (coverage_report), not left out.
    tmp = tempfile.gettempdir()
    with open(rc, 'w', encoding='utf-8') as fh:
        fh.write('[run]\nbranch = True\nparallel = True\ndata_file = %s\n' % os.path.join(cov_dir, '.coverage') +
                 'disable_warnings = no-data-collected, module-not-measured, couldnt-parse\n'
                 '[paths]\ntools =\n    %s/tools/\n    %s/**/tools/\n' % (root, tmp) +
                 'xgs =\n    %s/src/opnsense/scripts/xgs/\n    %s/**/lib/xgs/\n' % (root, tmp) +
                 '    %s/**/usr/local/opnsense/scripts/xgs/\n' % tmp +
                 '[report]\ninclude =\n    %s/src/*\n    %s/tools/*\n    %s/website/*\n' % ((root,) * 3) +
                 'omit =\n    %s/tools/test-*.py\n    */test_*.py\n    */__pycache__/*\n' % root +
                 'precision = 1\n')


def unrun(root):
    """Every Python file of src/, tools/ and website/ that the report should hold, tests left out"""
    for top in ('src', 'tools', 'website'):
        for d, dirs, files in os.walk(os.path.join(root, top)):
            dirs[:] = [x for x in dirs if x != '__pycache__']
            for f in files:
                if f.endswith('.py') and not f.startswith(('test-', 'test_')):
                    yield os.path.join(d, f)


def areas(root, cov_json, never=()):
    """[(top folder, statements, run, branches, taken, files, files never run)] from coverage.json, the
    last row all of them; never: the files no test ran"""
    with open(cov_json, encoding='utf-8') as fh:
        files = json.load(fh)['files']
    never = {os.path.normcase(os.path.abspath(f)) for f in never}
    tot = {}
    for name, f in files.items():
        path = os.path.abspath(os.path.join(os.path.dirname(cov_json), name))  # name: absolute, or from here
        top = os.path.relpath(path, root).replace(os.sep, '/').split('/')[0] + '/'
        n = f['summary']
        t = tot.setdefault(top, [0, 0, 0, 0, 0, 0])
        for i, v in enumerate((n['num_statements'], n['covered_lines'], n.get('num_branches', 0),
                               n.get('covered_branches', 0), 1, os.path.normcase(path) in never)):
            t[i] += int(v)
    out = [(top,) + tuple(t) for top, t in sorted(tot.items())]
    out.append(('all',) + tuple(sum(r[i] for r in out) for i in range(1, 7)))
    return out


def share(part, whole):
    return '%.1f%%' % (100.0 * part / whole) if whole else '-'


def area_lines(rows):
    return ['%-8s %s of %d statements, %s of %d branches; %d files, %d never run'
            % (top, share(run, st), st, share(taken, br), br, nf, never)
            for top, st, run, br, taken, nf, never in rows]


def coverage_report(root, cov_dir, fail_under=None):
    rcfile = os.path.join(cov_dir, 'coveragerc')
    rc = '--rcfile=' + rcfile
    py = [sys.executable, '-m', 'coverage']
    subprocess.run(py + ['combine', '--quiet', rc], cwd=cov_dir)
    import coverage  # here: only a measured run needs it
    cov = coverage.Coverage(config_file=rcfile)
    cov.load()
    data = cov.get_data()
    seen = set(data.measured_files())
    never = [f for f in unrun(root) if f not in seen]
    data.touch_files(never)
    cov_json = os.path.join(cov_dir, 'coverage.json')
    subprocess.run(py + ['json', '--quiet', rc, '-o', cov_json], cwd=cov_dir)
    args = py + ['report', rc, '--skip-covered', '--sort=cover']
    if fail_under is not None:
        args.append('--fail-under=%s' % fail_under)
    returncode = subprocess.run(args, cwd=cov_dir).returncode
    totals = area_lines(areas(root, cov_json, never))
    print('\n'.join(totals))
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        table = subprocess.run(py + ['report', rc, '--format=markdown', '--sort=cover'], cwd=cov_dir,
                               stdout=subprocess.PIPE, text=True).stdout
        floor = ('The floor: %s%% of statements and branches together.' % fail_under
                 if fail_under is not None else '')
        text = ['## Python: what the tests run', '', '```'] + totals + ['```', '', floor, '', table]
        with open(summary, 'a', encoding='utf-8') as fh:
            fh.write('\n'.join(text) + '\n')
    return returncode


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--root', default=ROOT, help=argparse.SUPPRESS)
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--only', action='append', default=[])
    ap.add_argument('--skip', action='append', default=[])
    ap.add_argument('--strict', action='store_true')
    ap.add_argument('--orphans', action='store_true')
    ap.add_argument('--timeout', type=int, default=1800)
    ap.add_argument('--coverage', metavar='DIR')
    ap.add_argument('--fail-under', type=float)
    ap.add_argument('--shard', metavar='K/N')
    ap.add_argument('--report-only', action='store_true')
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root)
    checks = os.path.join(root, '.github', 'workflows', 'checks.yml')

    if a.orphans:
        lost = orphans(root, checks)
        for t in lost:
            print('%s has no step in checks.yml - give it one (CONTRIBUTING.md)' % t)
        print('every tools/test-*.py has its step' if not lost else '%d without a step' % len(lost))
        return 1 if lost else 0

    cov_dir = os.path.abspath(os.path.join(root, a.coverage)) if a.coverage else None
    if a.report_only:
        if not cov_dir:
            ap.error('--report-only goes with --coverage DIR')
        coverage_setup(root, cov_dir, keep=True)  # the parts' data, brought here, kept
        return 1 if coverage_report(root, cov_dir, a.fail_under) else 0

    runs, left = plan(checks, a.only, a.skip)
    if a.shard:
        k, n = (int(x) for x in a.shard.split('/'))
        if not 1 <= k <= n:
            ap.error('--shard K/N takes K from 1 to N')  # 0/4 would run the last step alone
        runs = runs[k - 1::n]
    if a.list:
        for job, _name, cmd in runs:
            print('run   %-10s %s' % (job, cmd))
        for job, name, why in left:
            print('left  %-10s %s (%s)' % (job, name, why))
        return 0

    if cov_dir:
        coverage_setup(root, cov_dir, keep=bool(a.shard))
    env = environment(cov_dir)
    failed, took = [], []
    for i, (job, name, cmd) in enumerate(runs, 1):
        argv = cmd.split()
        if argv[0] == 'python3':
            argv[0] = sys.executable
        print('[%d/%d] %s' % (i, len(runs), cmd), flush=True)
        t0 = time.monotonic()
        try:
            p = subprocess.run(argv, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=a.timeout)
            rc, out = p.returncode, p.stdout
        except subprocess.TimeoutExpired as e:
            rc, out = 'timeout', e.stdout or b''
        took.append((time.monotonic() - t0, cmd))
        if rc != 0:
            failed.append(cmd)
            sys.stdout.write(out.decode('utf-8', 'replace')[-6000:])
            print('FAILED (%s) %s - %s: %s' % (rc, job, name, cmd), flush=True)
    for dt, cmd in sorted(took, reverse=True)[:5]:
        print('%7.1f s  %s' % (dt, cmd))
    skipped = [x for x in left if x[2].startswith('skipped')]
    for job, name, why in left:
        print('not here: %s - %s (%s)' % (job, name, why))
    print('%d run, %d failed, %d skipped, %d left to CI' % (len(runs), len(failed), len(skipped),
                                                            len(left) - len(skipped)))
    for cmd in failed:
        print('failed: %s' % cmd)
    rc = 1 if failed or (a.strict and skipped) else 0
    if cov_dir and not a.shard:
        rc = max(rc, 1 if coverage_report(root, cov_dir, a.fail_under) else 0)
    return rc


if __name__ == '__main__':
    sys.exit(main())
