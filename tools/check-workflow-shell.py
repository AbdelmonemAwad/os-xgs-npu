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
"""Every shell step of every workflow parses: `bash -n` over each run block that bash or sh runs.

A run block is parsed when its step runs, and some steps run only on a day that comes rarely. The step
of upstream.yml that reads a new OPNsense release's kernel against the drivers runs only when a release
is out: it was written on 2026-11-30, and the first release it met, 26.7.11 on 2026-12-08, failed it
before it read anything - an apostrophe in ${old:-compat.json's kernel} inside double quotes, which
bash takes for the start of a quoted string - so no issue was raised for that release. `bash -n` finds
that on any day. It parses and runs nothing; ${{ }} expressions are left as they are, which bash
parses as an expansion it never makes.

    python3 tools/check-workflow-shell.py [workflow.yml ...]

With no argument, every .github/workflows/*.yml. Exit 1 with each block that does not parse, or where
no shell step was read at all; 0 otherwise.
"""

import glob
import os
import subprocess
import sys
import tempfile

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def shell_steps(path):
    """(job, step name, run text) of each step that bash or sh runs"""
    with open(path, encoding='utf-8') as fh:
        wf = yaml.safe_load(fh) or {}
    default = ((wf.get('defaults') or {}).get('run') or {}).get('shell', 'bash')
    for job, spec in (wf.get('jobs') or {}).items():
        job_shell = ((spec.get('defaults') or {}).get('run') or {}).get('shell', default)
        for i, step in enumerate(spec.get('steps') or []):
            if 'run' not in step:
                continue
            shell = str(step.get('shell', job_shell))
            if shell.split()[0] not in ('bash', 'sh'):
                continue
            yield job, step.get('name') or 'step %d' % (i + 1), step['run']


def parses(text):
    """'' where bash parses text, else what bash said"""
    with tempfile.NamedTemporaryFile('w', suffix='.sh', delete=False, encoding='utf-8', newline='\n') as fh:
        fh.write(text)
        name = fh.name
    try:
        p = subprocess.run(['bash', '-n', name], capture_output=True, text=True)
    finally:
        os.unlink(name)
    return '' if p.returncode == 0 else (p.stderr.replace(name, 'the block').strip() or 'exit %d' % p.returncode)


def main(paths):
    paths = paths or sorted(glob.glob(os.path.join(ROOT, '.github', 'workflows', '*.yml')))
    read = failed = 0
    for path in paths:
        for job, name, text in shell_steps(path):
            read += 1
            said = parses(text)
            if said:
                failed += 1
                print('%s, job %s, "%s": %s' % (os.path.basename(path), job, name, said))
    if read == 0:
        print('no shell step read in %s' % ', '.join(paths))
        return 1
    print('%d shell steps read, %d do not parse' % (read, failed))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
