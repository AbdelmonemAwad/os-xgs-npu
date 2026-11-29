#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
"""scripts/xgs/status.py's exception_policy on a made-up suricata.yaml and conf.d: what Suricata does
at its own limits, as XGS: Settings shows it beside "Drop when the inspection stops".

    python3 tools/test-exception-policy.py

A value read from the wrong place is a page that says Suricata drops new connections at a memory
limit when it lets them through, or the other way round.
"""
import importlib.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs')
sys.path.insert(0, SCRIPTS)
spec = importlib.util.spec_from_file_location('status', os.path.join(SCRIPTS, 'status.py'))
st = importlib.util.module_from_spec(spec)
spec.loader.exec_module(st)

failures = 0


def check(what, got, want):
    global failures
    if got != want:
        failures += 1
        print('FAIL %s: got %r, want %r' % (what, got, want))
    else:
        print('ok   %s' % what)


MAIN = """%YAML 1.1
---
# exception-policy: drop-flow  (a comment, not a setting)
exception-policy: ignore   # the master switch
stream:
  memcap: 64mb
  midstream: false
  midstream-policy: ignore
  reassembly:
    memcap: 256mb
    memcap-policy: "drop-flow"
    depth: 1mb
flow:
  memcap: 128mb
netmap:
  - interface: default
    threads: auto
app-layer:
  error-policy: drop-packet
"""

OVERLAY = "stream.midstream: true\nstream.midstream-policy: pass-flow\n"


with tempfile.TemporaryDirectory() as tmp:
    main = os.path.join(tmp, 'suricata.yaml')
    confd = os.path.join(tmp, 'conf.d')
    os.makedirs(confd)

    check('no suricata.yaml: nothing read', st.exception_policy(main, confd), None)

    with open(main, 'w', encoding='utf-8') as f:
        f.write(MAIN)
    got = st.exception_policy(main, confd)
    check('the master switch, its comment cut', got['master'], 'ignore')
    check('each limit set apart, by its path from the indent', got['set'], {
        'stream.midstream-policy': 'ignore',
        'stream.reassembly.memcap-policy': 'drop-flow',
        'app-layer.error-policy': 'drop-packet',
    })

    with open(os.path.join(confd, 'xgs-inspector.yaml'), 'w', encoding='utf-8') as f:
        f.write(OVERLAY)
    got = st.exception_policy(main, confd)
    check('a dotted key in conf.d wins over suricata.yaml', got['set']['stream.midstream-policy'], 'pass-flow')
    check('and leaves the master switch', got['master'], 'ignore')

    with open(main, 'w', encoding='utf-8') as f:
        f.write('%YAML 1.1\n---\nstream:\n  memcap: 64mb\n')
    got = st.exception_policy(main, confd)
    check('no master switch: None, the page says Suricata\'s default', got['master'], None)

print('%d failure(s)' % failures if failures else 'every check passed')
sys.exit(1 if failures else 0)
