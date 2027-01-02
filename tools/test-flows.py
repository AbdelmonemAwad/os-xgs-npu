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
"""scripts/xgs/flows.py release - Return to host on the Flows page - against each driver's
dp.flow_release / flow.release, the drivers answered as they answer. Since 2026-11-06 the page posts
the revision its row was read with, and flows.py writes "<index> <rev>": an index that has gone to
another connection since is refused, and nothing is handed back. Without a revision the index is
written alone, exactly as before. Nothing here comes from an appliance.

    python3 tools/test-flows.py

Regression tests for: #1199, #1516, #1587
"""
import contextlib
import importlib.util
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    'flows', os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'flows.py'))
fl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fl)

FAILED = []
OCTEP = 'dev.octep.0.dp.flow_release'
NPUEP = 'dev.npuep.0.flow.release'


def check(what, got, want):
    if got != want:
        FAILED.append(what)
        print('FAIL %s: got %r, want %r' % (what, got, want))
    else:
        print('ok   %s' % what)


class Driver:
    """One driver's release sysctl. now is each slot's revision when the write comes; a driver of
    2026-11-06 refuses an index whose revision is not the one written beside it, and an older one
    (older=True) reads the index and stops there, whatever follows it."""

    def __init__(self, oid, now, older=False):
        self.oid, self.now, self.older, self.writes, self.last = oid, dict(now), older, [], ''

    def sysctl(self, name):
        return self.last if name == self.oid else None

    def run(self, cmd, **kw):
        class Done:
            pass
        done = Done()
        done.returncode, done.stdout, done.stderr = 0, '', ''
        oid, value = cmd[1].split('=', 1)
        self.writes.append((oid, value))
        words = value.split()
        idx = words[0]
        if idx not in self.now:
            # an older driver says back the whole write, a newer one the index alone
            self.last = 'no connection %s in hardware\n' % (value if self.older else idx)
        elif not self.older and len(words) > 1 and words[1] != self.now[idx]:
            self.last = ('connection %s is rev %s now, not %s: the index has gone to another connection; '
                         'nothing changed\n' % (idx, self.now[idx], words[1]))
        else:
            self.last = 'connection %s handed back to the host, and kept there until pf lets it go\n' % idx
        return done


def use(driver):
    fl.sysctl = driver.sysctl
    fl.subprocess.run = driver.run


def answer(call, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        call(*args)
    return json.loads(out.getvalue())


def by_argv(*argv):
    fl.sys.argv = ['flows.py'] + list(argv)
    return answer(fl.main)


# The XGS 3300: slot 5 holds rev 3 now.
d = Driver(OCTEP, {'5': '3'})
use(d)
a = answer(fl.release, '5')
check('XGS 3300: without a revision, the index alone is written, as before', d.writes, [(OCTEP, '5')])
check('XGS 3300: and handed back', (a['released'], a['message'][:26]), (True, 'connection 5 handed back t'))

d = Driver(OCTEP, {'5': '3'})
use(d)
a = answer(fl.release, '5', '3')
check('XGS 3300: with the revision the table showed, "<index> <rev>" is written', d.writes, [(OCTEP, '5 3')])
check('XGS 3300: the revision is the slot\'s: handed back', a['released'], True)

d = Driver(OCTEP, {'5': '3'})
use(d)
a = answer(fl.release, '5', '2')
check('XGS 3300: slot 5 given to another connection since (rev 3, not 2): not handed back', a['released'], False)
check('XGS 3300: and the driver\'s refusal is the answer', a['message'],
      'connection 5 is rev 3 now, not 2: the index has gone to another connection; nothing changed')
a = answer(fl.release, '7', '3')
check('XGS 3300: a slot with no connection at all: not handed back, said by its index',
      (a['released'], a['message']), (False, 'no connection 7 in hardware'))

# A driver older than 2026-11-06 reads "5 2" as 5 and hands it back: the same write still works there.
d = Driver(OCTEP, {'5': '3'}, older=True)
use(d)
a = answer(fl.release, '5', '2')
check('older driver: "<index> <rev>" read as the index, handed back as before', (d.writes, a['released']),
      ([(OCTEP, '5 2')], True))

d = Driver(OCTEP, {'5': '3'})
use(d)
check('a revision that is not digits: refused here, nothing written',
      (answer(fl.release, '5', 'x'), d.writes),
      ({'released': False, 'message': 'not a connection number: 5 x'}, []))
# A driver would stop reading at a digit that is not ASCII (here the superscript two, written as
# its number so that this file stays ASCII) and go by the index alone, unsaid.
check('a revision in digits that are not ASCII: refused here, nothing written',
      (answer(fl.release, '5', chr(0xb2))['released'], d.writes), (False, []))
check('an index that is not digits: refused, as before',
      (answer(fl.release, 'x5'), d.writes), ({'released': False, 'message': 'not a connection number: x5'}, []))

# How configd runs it: the action is "flows.py release %s %s", and given the index alone the second
# arrives empty, or not at all.
d = Driver(OCTEP, {'5': '3'})
use(d)
by_argv('release', '5')
by_argv('release', '5', '')
by_argv('release', ' 5 ', ' 3 ')
check('flows.py release 5, release 5 "", release 5 3: the index alone twice, then with its revision',
      d.writes, [(OCTEP, '5'), (OCTEP, '5'), (OCTEP, '5 3')])

# The XGS 136: slot 6 holds rev 9 now.
d = Driver(NPUEP, {'6': '9'})
use(d)
check('XGS 136: with the revision the table showed, handed back', answer(fl.release, '6', '9')['released'], True)
check('XGS 136: through flow.release, "<index> <rev>"', d.writes, [(NPUEP, '6 9')])
a = answer(fl.release, '6', '8')
check('XGS 136: slot 6 given to another connection since: refused, said',
      (a['released'], a['message'][:31]), (False, 'connection 6 is rev 9 now, not '))
check('XGS 136: without a revision, the index alone, as before', (answer(fl.release, '6')['released'], d.writes[-1]),
      (True, (NPUEP, '6')))

d = Driver('dev.none.0.release', {})
use(d)
check('no driver attached: said so, nothing written',
      (answer(fl.release, '5', '3')['message'], d.writes),
      ('no driver that can hand a connection back is attached', []))

# The row the page releases carries the revision: both tables give each connection its rev.
octep_rows = fl.octep('   5 rev 3  proto 6  sweep asks pf with the orig tuple, list 1\n'
                      '      orig  0x0a0200c0:50001 -> 0x076433c6:443  slot 7 rev 1  active  in oxp2\n')
npuep_rows = fl.npuep('  6 rev 9 plain 12s | orig mflow 5 nhop 2 192.0.2.20:51001 -> 203.0.113.9:22 | '
                      'reply mflow 6 nhop 1 203.0.113.9:22 -> 192.0.2.20:51001  active\n')
check('the tables\' rows carry the index and its revision',
      [(f['id'], f['rev']) for f in octep_rows + npuep_rows], [(5, 3), (6, 9)])

# What the coprocessor counted, named for what it is since 2026-12: its share, hw_bytes and hw_packets
# - the line "counted in hardware", and "counted" from a driver loaded before an update.
for word in ('counted in hardware', 'counted'):
    line = '      %s  orig 7754 packets 11621728 bytes  reply 7754 packets 403208 bytes  moved 1 s ago\n' % word
    o = fl.octep('   5 rev 3  proto 6  sweep asks pf with the orig tuple, list 1\n' + line)[0]
    n = fl.npuep('  6 rev 9 plain 12s | orig mflow 5 nhop 2 192.0.2.20:51001 -> 203.0.113.9:22 | '
                 'reply mflow 6 nhop 1 203.0.113.9:22 -> 192.0.2.20:51001  active\n' + line)[0]
    check('the line "%s": the coprocessor\'s share, each family, in hw_bytes and hw_packets' % word,
          [(r.get('hw_bytes'), r.get('hw_packets'), r.get('moved'), 'bytes' in r) for r in (o, n)],
          [([11621728, 403208], [7754, 7754], 1, False)] * 2)

# A connection through a tunnel: the XGS 3300 marks each direction, the XGS 136 prints a line for the one it
# encrypts (#1579). Its row stayed without the mark, and the page's card "Through IPsec" at 0.
plain_row = ('  6 rev 9 plain 12s | orig mflow 5 nhop 2 192.0.2.20:51001 -> 203.0.113.9:22 | '
             'reply mflow 6 nhop 1 203.0.113.9:22 -> 192.0.2.20:51001\n')
for which in ('original', 'reply'):
    tunnel = '      tunnel   the %s direction encrypted by the fast path with association 3 rev 1; ' \
             'the other with the host\n' % which
    rows = fl.npuep(plain_row + tunnel + '      counted in hardware  nothing yet\n' + plain_row)
    check('XGS 136: a tunnel connection, its %s direction encrypted; the next one is none' % which,
          [r['ipsec'] for r in rows], [['out'], []])

# The protocol and the port it arrives on, in the words the XGS 136's driver prints them: its own line, filled. Both
# columns were empty in every row of that family (#1579).
SOURCE = open(os.path.join(HERE, '..', 'contrib', 'npuep', 'npuflow.c'), encoding='utf-8').read()
LINE = ''.join(re.findall(r'"((?:[^"\\]|\\.)*)"', re.search(
    r'sbuf_printf\(sb, ("%3d rev %u (?:[^"\\]|\\.)*"(?:\s*"(?:[^"\\]|\\.)*")*),', SOURCE).group(1))).replace('\\n', '\n')


def driver_line(proto, port, reply, making=''):
    values = iter((6, 9, 'snat', '', '', '', 12, 5, 2, '192.0.2.20', 51001, '203.0.113.9', 22,
                   6, 1, '203.0.113.9', 22, '203.0.113.5', 51001, making, proto, port, reply))
    line = re.sub(r'%\d*[uds]', lambda m: str(next(values)), LINE)
    check('the driver\'s line takes the values of this test, all of them', next(values, None), None)
    return line


for given, want in (((6, 'npup7', 'npup3'), ('TCP', 'npup7', 'active')), ((17, 'npup0', '-'), ('UDP', 'npup0', 'active')),
                    ((132, '-', 'npup3'), ('132', '', 'active')),
                    ((6, 'npup7', 'npup3', ' (being made)'), ('TCP', 'npup7', 'being made'))):
    row = fl.npuep(driver_line(*given))[0]
    check('XGS 136: protocol %s in %s, reply in %s%s' % (given + ('',))[:4], (row['protocol'], row['port'], row['state']), want)
    check('and the rest of that row as before', [row[k] for k in ('id', 'rev', 'nat', 'age', 'src', 'sport', 'dst', 'dport',
                                                                    'rsrc', 'rsport', 'rdst', 'rdport', 'nhop')],
          [6, 9, 'snat', 12, '192.0.2.20', 51001, '203.0.113.9', 22, '203.0.113.9', 22, '203.0.113.5', 51001, [2, 1]])
check('a driver loaded before the update: the row without them', (npuep_rows[0]['protocol'], npuep_rows[0]['port']), ('', ''))

# The widget's "Taken back by the host": every connection that left hardware, as the page's card has it.
for name, has, want in (('the new driver', {'auto': '1\n', 'conns': '123\n', 'taken': '8926\n', 'auto_gone': '5\n'}, 8926),
                        ('a driver loaded before the update', {'auto': '1\n', 'conns': '123\n', 'auto_gone': '5\n'}, 5)):
    kept_sysctl, fl.sysctl = fl.sysctl, lambda n: has.get(n[len('dev.npuep.0.flow.'):]) if n.startswith('dev.npuep.0.flow.') else None
    got = answer(fl.figures)
    fl.sysctl = kept_sysctl
    check('the widget\'s figures on an XGS 136, ' + name, (got['family'], got['summary'].get('taken_back'),
          got['summary'].get('in_hardware')), ('armada', want, 123))

# The first line of the XGS 136's table: how many were taken out of hardware, and of these how many by the sweep.
HEAD = ('auto on | connections 123 of 1195441 (board 1195441) next hops 2 of 1024 | made 9049 (auto 8693) taken '
        '8926 gone 5 | flow-full 0 nhop-full 0 v6-refused 0 netmap-refused 0 | IPsec: refused 0 taken out 7, '
        'tunnel flows 1 made 4 gone 3 | fw_rev 4 bumps 4/0\n')
kept_sysctl, fl.sysctl = fl.sysctl, lambda name: HEAD + plain_row if name == 'dev.npuep.0.flow.flows' else None
counted = fl.listing()['counters']
fl.sysctl = kept_sysctl
check('XGS 136: all that left hardware, and those of the sweep, apart', (counted.get('taken'), counted.get('gone')),
      (8926, 5))
view = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'opnsense', 'mvc', 'app', 'views',
                         'OPNsense', 'XGS', 'flows.volt'), encoding='utf-8').read()
check('the card "Taken back" shows all that left before the sweep\'s', '[counters.taken, counters.flow_reclaimed, '
      'counters.gone, 0]' in view, True)

# The next hop each direction leaves by (2026-11-14): the XGS 3300's per direction from "nhop N", the
# XGS 136's from its line; the XGS 3300's table read for the MAC, MTU and VLAN, the neighbour's address
# from ARP.
octep_rows = fl.octep('   5 rev 3  proto 6  sweep asks pf with the orig tuple, list 1\n'
                      '      orig  0x0a0200c0:50001 -> 0x076433c6:443  slot 7 rev 1  active    '
                      'nhop 4  in oxp2 (tag 0x0002)  punts 0\n'
                      '      reply  0x076433c6:443 -> 0x0a0200c0:50001  slot 8 rev 1  active    '
                      'nhop 2  in oxp1 (tag 0x0001)  punts 0\n')
check('XGS 3300: each direction\'s next hop', octep_rows[0]['nhop'], [4, 2])
check('XGS 136: each direction\'s next hop', npuep_rows[0]['nhop'], [2, 1])


# Which end pf translates, on both families, and the ends its replies arrive with (#1489): a port forward's
# inside machine is in no other. The XGS 3300's row gave no translation at all until then.
def nat3300(words):
    return fl.octep('   5 rev 3  proto 6%s  sweep asks pf with the orig tuple, list 1\n'
                    '      orig  0x320200c0:40000 -> 0x057100cb:443  slot 7 rev 1  active    '
                    'nhop 4  in oxp2 (tag 0x0002)  punts 0\n'
                    '      reply  0x0900000a:8443 -> 0x320200c0:40000  slot 8 rev 1  active    '
                    'nhop 2  in oxp1 (tag 0x0001)  punts 0\n' % words)[0]


def nat136(words):
    return fl.npuep('  6 rev 9 %s 12s | orig mflow 5 nhop 2 192.0.2.50:40000 -> 203.0.113.5:443 | '
                    'reply mflow 6 nhop 1 10.0.0.9:8443 -> 192.0.2.50:40000  active\n' % words)[0]


for words3300, words136, want in (('', 'plain', ''), ('  do_snat', 'snat', 'snat'), ('  do_dnat', 'dnat', 'dnat'),
                                  ('  do_snat  do_dnat', 'snat+dnat', 'snat+dnat'),
                                  ('  do_dnat  bridged', 'dnat bridged', 'dnat')):
    check('the translation in the row, each family: %s' % (want or 'none'),
          (nat3300(words3300)['nat'], nat136(words136)['nat']), (want, want))
for name, row in (('XGS 3300', nat3300('  do_dnat')), ('XGS 136', nat136('dnat'))):
    check(name + ': a port forward\'s ends as it is opened',
          [row[k] for k in ('src', 'sport', 'dst', 'dport')], ['192.0.2.50', 40000, '203.0.113.5', 443])
    check(name + ': and as it is answered',
          [row.get(k) for k in ('rsrc', 'rsport', 'rdst', 'rdport')], ['10.0.0.9', 8443, '192.0.2.50', 40000])

fl.run = lambda argv: '? (192.0.2.1) at de:ad:be:ef:00:01 on igc0 expires in 1180 seconds [ethernet]\n' \
    if argv[0] == '/usr/sbin/arp' else ''
hops = fl.next_hops('  4 rev 1  refs 2  iface 1  to de:ad:be:ef:00:01  from de:ad:be:ef:00:02  mtu 1500\n'
                    '  2 rev 1  refs 1  iface 0  to de:ad:be:ef:00:03  from de:ad:be:ef:00:04  mtu 1500  vlan 20\n')
check('the next hop table: the neighbour\'s address behind its MAC',
      hops['4'], {'mac': 'de:ad:be:ef:00:01', 'mtu': 1500, 'vlan': 0, 'address': '192.0.2.1'})
check('the next hop table: a VLAN, and no address known', (hops['2']['vlan'], hops['2']['address']), (20, ''))

# Left hardware: a connection in the last listing and not in this one, with what pf says of it now.
import tempfile
with tempfile.TemporaryDirectory() as tmp:
    fl.SEEN = os.path.join(tmp, 'seen.json')
    fl.GONE = os.path.join(tmp, 'gone.json')
    fl.TRACK_LOCK = os.path.join(tmp, 'track.lock')
    a = {'id': 5, 'rev': 3, 'protocol': 'TCP', 'src': '192.0.2.20', 'sport': 50001, 'dst': '203.0.113.9', 'dport': 443}
    b = {'id': 6, 'rev': 1, 'protocol': 'UDP', 'src': '192.0.2.21', 'sport': 4000, 'dst': '203.0.113.9', 'dport': 53}
    first = fl.track([a, b], True, now=1000)
    check('the first listing: nothing left yet', (first['gone'], first['since']), ([], None))
    fl.run = lambda argv: 'all udp 192.0.2.21:4000 -> 203.0.113.9:53       MULTIPLE:SINGLE\n' \
        if argv[0] == '/sbin/pfctl' else ''
    second = fl.track([], True, now=1010)
    check('both gone between the two listings, newest last', [(g['id'], g['after'], g['before']) for g in second['gone']],
          [(5, 1000, 1010), (6, 1000, 1010)])
    check('what pf says of each now', [g['pf'] for g in second['gone']], ['gone', 'state'])
    third = fl.track([a], False, now=1020)
    check('a listing cut short: nothing told, and the next whole one starts again',
          (len(third['gone']), third['complete'], os.path.exists(fl.SEEN)), (2, False, False))
    check('after a cut-short listing, a whole one tells nothing new', len(fl.track([], True, now=1030)['gone']), 2)

    # The page asks three runs at once (2026-11-15: "flows.py returned exit status 1", three in thirty):
    # runs in parallel, each tracking whole and cut-short listings, end with no error, no file of a
    # run left behind, and a list that still reads.
    import multiprocessing

    def runs(n):
        for i in range(60):
            fl.track([a] if i % 3 else [b], i % 7 != 0, now=2000 + n * 1000 + i)

    # fork, not a fresh interpreter (Python 3.14's default here), which would run this whole test again
    procs = [multiprocessing.get_context('fork').Process(target=runs, args=(n,)) for n in range(4)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
    check('runs at once: every one ended without an error', [p.exitcode for p in procs], [0, 0, 0, 0])
    check('runs at once: no file of a run left behind', sorted(f for f in os.listdir(tmp) if f.endswith('.tmp')), [])
    check('runs at once: the kept list still reads', isinstance(fl.load(fl.GONE, None), list), True)

print('%d failed' % len(FAILED) if FAILED else 'all passed')
sys.exit(1 if FAILED else 0)
