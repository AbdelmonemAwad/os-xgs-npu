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
"""The parts of scripts/xgs/ja4_cut.py that decide which connections are cut, on Suricata's and pf's
own output.

    python3 tools/test-ja4-cut.py

A state wrongly matched is a connection cut for nothing, and one missed stays open with a listed
fingerprint; both are decided here, from eve.json lines and `pfctl -ss -vv` text, without Suricata or pf.
"""
import importlib.util
import os
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    'ja4_cut', os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'ja4_cut.py'))
jc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jc)

failures = 0


def check(what, got, want):
    global failures
    if got != want:
        failures += 1
        print(f'FAIL {what}: got {got!r}, want {want!r}')
    else:
        print(f'ok   {what}')


CURL = 't13i2011h1_2b729b4bf6f3_36bf25f296df'
OTHER = 't13d1516h2_8daaf6152771_e5627efa2ab1'

for fp in (CURL, OTHER, 'q13d0312h3_55b375c5d22e_06cda9e17597', 't12d1209h1_d34a8e72043a_b39be8c56a14'):
    check(f'a JA4 fingerprint: {fp}', bool(jc.JA4.match(fp)), True)
for bad in ('t13i2011h1_2b729b4bf6f3', 'T13i2011h1_2b729b4bf6f3_36bf25f296df', 't13x2011h1_2b729b4bf6f3_36bf25f296df',
            't13i2011h1_2b729b4bf6f3_36bf25f296dz', '771,4865-4866,0-23,29-23,0'):
    check(f'not a JA4 fingerprint: {bad}', bool(jc.JA4.match(bad)), False)


def eve(ts, src, sport, dst, dport, fp=None, kind='tls', proto='TCP'):
    tls = '{"ja4":"%s"}' % fp if fp else '{"version":"TLS 1.3"}'
    return ('{"timestamp":"%s","flow_id":1,"in_iface":"oxp0","event_type":"%s","src_ip":"%s","src_port":%d,'
            '"dest_ip":"%s","dest_port":%d,"proto":"%s","tls":%s}\n' % (ts, kind, src, sport, dst, dport, proto, tls))


T0 = '2026-10-19T03:03:00.641496+0000'
t0 = jc.stamp(T0)
check("Suricata's timestamp read", t0,
      datetime(2026, 10, 19, 3, 3, 0, 641496, tzinfo=timezone.utc).timestamp())
check('a timestamp that is not one', jc.stamp('yesterday'), None)

# pfctl -ss -vv as an OPNsense appliance prints it: the connection 192.168.1.20:51515 -> 203.0.113.7:443
# has a state on each interface it crosses, the second translated; another connection to the same
# server; an IPv6 one; a UDP one on the same ports as the first; and a TCP connection that has ended.
SS = """all tcp 203.0.113.7:443 <- 192.168.1.20:51515       ESTABLISHED:ESTABLISHED
   [2628974272 + 65187] wscale 7  [590325212 + 65792] wscale 8
   age 00:00:57, expires in 24:00:00, 23:33 pkts, 3561:6023 bytes, rule 96
   id: 352ad56a00000000 creatorid: 41397420
   origif: oxp0
all tcp 198.51.100.1:31001 (192.168.1.20:51515) -> 203.0.113.7:443       ESTABLISHED:ESTABLISHED
   age 00:00:57, expires in 24:00:00, 120:118 pkts, 90123:1201 bytes, rule 51
   id: 452ad56a00000000 creatorid: 41397420
all tcp 203.0.113.7:443 <- 192.168.1.21:40000       ESTABLISHED:ESTABLISHED
   age 00:00:54, expires in 24:00:00, 10:10 pkts, 1000:1000 bytes, rule 96
   id: 552ad56a00000000 creatorid: 41397420
all tcp 2001:db8:2::2[443] <- 2001:db8:3::2[49812]       ESTABLISHED:ESTABLISHED
   age 01:00:12, expires in 24:00:00, 10:10 pkts, 1000:1000 bytes, rule 90
   id: 652ad56a00000000 creatorid: 41397420
all udp 203.0.113.7:443 <- 192.168.1.20:51515       MULTIPLE:MULTIPLE
   age 00:00:57, expires in 00:00:30, 4:4 pkts, 400:400 bytes, rule 96
   id: 752ad56a00000000 creatorid: 41397420
all tcp 203.0.113.7:443 <- 192.168.1.25:40005       FIN_WAIT_2:FIN_WAIT_2
   age 00:00:57, expires in 00:01:30, 40:40 pkts, 4000:4000 bytes, rule 96
   id: 852ad56a00000000 creatorid: 41397420
"""
st = jc.states(SS)
check('six states read', len(st), 6)
check('both ends of a state, with ports', st[0][2], {('203.0.113.7', 443), ('192.168.1.20', 51515)})
check('a translated state also carries the end it was translated from', st[1][2],
      {('198.51.100.1', 31001), ('192.168.1.20', 51515), ('203.0.113.7', 443)})
check('IPv6 ends, the port in brackets', st[3][2], {('2001:db8:2::2', 443), ('2001:db8:3::2', 49812)})
check("a state's age in seconds", (st[0][3], st[3][3]), (57, 3612))
check('the protocol', (st[0][1], st[4][1]), ('tcp', 'udp'))
check('a connection that has ended', (st[0][4], st[4][4], st[5][4]), (False, False, True))

# the connection's log line came 2 seconds after its states were made (the ClientHello follows the
# handshake); "now" is 55 seconds after the line
now = t0 + 55
ev = {'ja4': CURL, 'at': t0, 'proto': 'tcp', 'src': ('192.168.1.20', 51515), 'dst': ('203.0.113.7', 443)}
check("both of the connection's states, on each interface, and not the UDP one on the same ports",
      sorted(jc.to_cut([ev], st, now)), ['352ad56a00000000', '452ad56a00000000'])
later = dict(ev, at=t0 - 30)    # the line is older than these states: they are a later connection's
check('states made after the log line are a later connection on the same ports',
      sorted(jc.to_cut([later], st, now)), [])
ev6 = {'ja4': OTHER, 'at': t0 - 3559, 'proto': 'tcp', 'src': ('2001:db8:3::2', 49812), 'dst': ('2001:db8:2::2', 443)}
check('an IPv6 connection', sorted(jc.to_cut([ev6], st, now)), ['652ad56a00000000'])
check('no event, nothing cut', jc.to_cut([], st, now), {})
over = dict(ev, src=('192.168.1.25', 40005))
check('a connection that has ended is not cut', jc.to_cut([over], st, now), {})

# A whole Watch against files of its own and a pf that answers from SS and records what it is asked
# to kill.
work = tempfile.mkdtemp()
try:
    jc.CONFIG = os.path.join(work, 'config.xml')
    jc.EVE = os.path.join(work, 'eve.json')
    jc.STATE_DIR = work
    jc.STATUS = os.path.join(work, 'status.json')
    logged, killed = [], []
    jc.log = logged.append

    class Done:
        def __init__(self, out='', rc=0):
            self.stdout, self.returncode, self.stderr = out, rc, ''

    ss_fails = []

    def fake_run(cmd, **kw):
        if cmd[1:] == ['-ss', '-vv']:
            return Done('', 1) if ss_fails else Done(SS)
        if cmd[1:3] == ['-k', 'id']:
            killed.append(cmd[4])
            return Done()
        return Done('', 1)
    jc.subprocess.run = fake_run
    real_time = time.time
    jc.time.time = lambda: now

    def config(listed, ids=True, tls=True, ja4=True):
        with open(jc.CONFIG, 'w', encoding='utf-8') as fh:
            fh.write('<opnsense><OPNsense><XGS><general><cut_ja4>%s</cut_ja4></general></XGS>'
                     '<IDS><general><enabled>%d</enabled><eveLog><tls><enable>%d</enable><custom>%s</custom></tls>'
                     '</eveLog></general></IDS></OPNsense></opnsense>'
                     % (listed, ids, tls, 'ja4' if ja4 else ''))
        t = os.stat(jc.CONFIG).st_mtime + 1
        os.utime(jc.CONFIG, (t, t))

    config(CURL + '\n' + 'not-one, ' + CURL)
    check('the listed fingerprints, once each, and what is not one',
          jc.settings()[0::2], ([CURL], ['not-one']))
    config(CURL, ids=False)
    check('Intrusion Detection off is said', jc.settings()[1], 'Intrusion Detection is off')
    config(CURL, ja4=False)
    check('a TLS log without JA4 is said', jc.settings()[1], "the Intrusion Detection's TLS log has no JA4")

    with open(jc.EVE, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(eve(T0, '192.168.1.20', 51515, '203.0.113.7', 443, CURL))
        fh.write(eve(T0, '192.168.1.21', 40000, '203.0.113.7', 443, OTHER))
        fh.write(eve(T0, '192.168.1.22', 40001, '203.0.113.7', 443))                 # no JA4
        fh.write(eve(T0, '192.168.1.23', 40002, '203.0.113.7', 443, CURL, kind='alert'))
    config('')
    w = jc.Watch()
    s = w.once()
    check('nothing listed: nothing read, nothing cut', (s['read'], s['cut'], killed), (0, 0, []))

    # pf's states could not be read: nothing cut, and the reading has not moved - the same lines are
    # matched again at the next one (until 2026-11-06 the offset moved first and they were lost)
    config(CURL)
    ss_fails.append(1)
    s = w.once()
    check('pf states not read: nothing cut, said', (s['cut'], killed, s.get('error')),
          (0, [], 'pfctl -ss could not be read'))
    ss_fails.clear()
    s = w.once()
    check('a fingerprint newly listed is looked for in the whole log, and its connection cut',
          (s['read'], s['matched'], sorted(killed)), (2, 1, ['352ad56a00000000', '452ad56a00000000']))
    check('the XGS log names the fingerprint and the connection', logged[-1],
          CURL + ': 192.168.1.20:51515 -> 203.0.113.7:443 cut (2 states)')
    check('the message', w.message(dict(s)), 'cut by TLS fingerprint: 1 fingerprint listed, 1 connection cut now, 1 in all')

    killed.clear()
    s = w.once()
    check('the next reading starts where the last stopped: nothing again', (s['read'], killed), (0, []))

    with open(jc.EVE, 'a', encoding='utf-8', newline='\n') as fh:
        fh.write(eve(T0, '192.168.1.21', 40000, '203.0.113.7', 443, CURL))
        fh.write(eve(T0, '192.168.1.24', 40003, '203.0.113.7', 443, CURL)[:60])     # still being written
    s = w.once()
    check('a line added since is read; a line not yet ended is left for the next reading',
          (s['read'], killed), (1, ['552ad56a00000000']))

    killed.clear()
    config(CURL + ',' + OTHER)
    s = w.once()
    check("a second fingerprint listed: its older line is read again, the first's are not",
          (s['matched'], killed), (1, ['552ad56a00000000']))

    killed.clear()
    os.remove(jc.EVE)
    with open(jc.EVE, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('x' * 10 + '\n')
        fh.write(eve(T0, '2001:db8:3::2', 49812, '2001:db8:2::2', 443, OTHER, proto='TCP'))
    w.status['offset'] = 10 ** 6    # a log rotated: smaller than where the last reading stopped
    s = w.once()
    check('a rotated log is read from its start', killed, ['652ad56a00000000'])
    check('an IPv6 connection in the XGS log', logged[-1],
          OTHER + ': [2001:db8:3::2]:49812 -> [2001:db8:2::2]:443 cut (1 state)')

    w.save()
    check('the cut connections counted by fingerprint', jc.load(jc.STATUS, {})['totals'], {CURL: 2, OTHER: 2})
    check('the fingerprints seen', [r['ja4'] for r in jc.seen()['seen']], [OTHER])

    # Two connections cut in one reading, with "Cut in hardware" on (no config.xml: the default), and
    # a third in hardware that is neither: its client used the first's port to the second's server
    # (the review of 2026-11-06, D12). Only the two are dropped on the coprocessor - until then the
    # ends of every state cut were one set, and the third, its source the first's and its
    # destination the second's, was dropped with them.
    SS2 = ''.join('all tcp %s <- %s       ESTABLISHED:ESTABLISHED\n'
                  '   age 00:00:57, expires in 24:00:00, 10:10 pkts, 1000:1000 bytes, rule 96\n'
                  '   id: %s creatorid: 41397420\n' % (dst, src, sid)
                  for sid, src, dst in (('a52ad56a00000000', '192.168.1.40:50000', '203.0.113.20:443'),
                                        ('b52ad56a00000000', '192.168.1.41:50001', '203.0.113.21:443'),
                                        ('c52ad56a00000000', '192.168.1.40:50000', '203.0.113.21:443')))

    def word(ip):
        """The XGS 3300's table writes an IPv4 address as its 32-bit word, low byte first."""
        return '0x' + bytes(reversed([int(x) for x in ip.split('.')])).hex()

    TABLE = ''.join('%4d rev 1  proto 6  sweep asks pf with the orig tuple, list 1\n'
                    '      orig  %s:%d -> %s:%d  slot 7 rev 1  active  in oxp2\n'
                    '      reply %s:%d -> %s:%d  slot 8 rev 1  active  in oxp3\n'
                    % (i, word(s), sp, word(d), dp, word(d), dp, word(s), sp)
                    for i, s, sp, d, dp in ((2, '192.168.1.40', 50000, '203.0.113.20', 443),
                                            (3, '192.168.1.41', 50001, '203.0.113.21', 443),
                                            (4, '192.168.1.40', 50000, '203.0.113.21', 443)))
    verdicts, said = [], ['']

    def fake_run_hw(cmd, **kw):
        if cmd[0] == jc.PFCTL and cmd[1:] == ['-ss', '-vv']:
            return Done(SS2)
        if cmd[0] == jc.PFCTL and cmd[1:3] == ['-k', 'id']:
            killed.append(cmd[4])
            return Done()
        if cmd[0] == '/sbin/sysctl' and cmd[1] == '-n':
            if cmd[2] == 'dev.octep.0.dp.flow_table':
                return Done(TABLE)
            return Done(said[0]) if cmd[2] == 'dev.octep.0.dp.flow_verdict' else Done('', 1)
        if cmd[0] == '/sbin/sysctl':
            value = cmd[1].split('=', 1)[1]
            verdicts.append(value)
            said[0] = 'connection %s: verdict 1 (drop) on the coprocessor\n' % value.split()[0]
            return Done()
        return Done('', 1)
    jc.subprocess.run = fake_run_hw
    killed.clear()
    jc.STATUS = os.path.join(work, 'status-hw.json')
    with open(jc.EVE, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(eve(T0, '192.168.1.40', 50000, '203.0.113.20', 443, CURL))
        fh.write(eve(T0, '192.168.1.41', 50001, '203.0.113.21', 443, CURL))
        fh.write(eve(T0, '192.168.1.40', 50000, '203.0.113.21', 443, OTHER))
    config(CURL)
    s = jc.Watch().once()
    check('two connections cut in pf, and not the third', sorted(killed), ['a52ad56a00000000', 'b52ad56a00000000'])
    check('on the coprocessor too: those two dropped, not the one with an end of each',
          (s.get('dropped'), verdicts), (2, ['2 1 1', '3 1 1']))

    # Suricata's IPS drops (ff-10): an alert logged as blocked cuts its connection as a listed
    # fingerprint does, with no fingerprint listed; an alert that was not blocked cuts nothing.
    def alert(ts, src, sport, dst, dport, action, sid=2019401, proto='TCP'):
        return ('{"timestamp":"%s","flow_id":2,"event_type":"alert","src_ip":"%s","src_port":%d,"dest_ip":"%s",'
                '"dest_port":%d,"proto":"%s","alert":{"action":"%s","signature_id":%d,"signature":"x"}}\n'
                % (ts, src, sport, dst, dport, proto, action, sid))

    # OPNsense 26.7's IDS model names the capture mode general.mode (pcap is IDS, netmap and divert
    # IPS); until 2026-11-14 this read general.ips, which it does not have (the review of 2026-11-14)
    def config_drops(on, mode='netmap', ips=None):
        with open(jc.CONFIG, 'w', encoding='utf-8') as fh:
            fh.write('<opnsense><OPNsense><XGS><general><cut_ja4></cut_ja4><cut_ips_drops>%d</cut_ips_drops>'
                     '</general></XGS><IDS><general><enabled>1</enabled>%s%s</general></IDS></OPNsense>'
                     '</opnsense>' % (on, '<mode>%s</mode>' % mode if mode else '',
                                       '<ips>%d</ips>' % ips if ips is not None else ''))
        t = os.stat(jc.CONFIG).st_mtime + 2
        os.utime(jc.CONFIG, (t, t))

    config_drops(1, mode='pcap')
    check('in IDS mode (pcap) the drops are said to cut nothing', jc.drops_setting(),
          (True, 'the Intrusion Detection is in IDS mode and drops nothing'))
    config_drops(1, mode='divert')
    check('Divert is IPS too', jc.drops_setting(), (True, None))
    config_drops(1, mode=None, ips=1)
    check('an older OPNsense: its IPS switch', jc.drops_setting(), (True, None))
    config_drops(1)
    check('in IPS mode (netmap) nothing keeps them', jc.drops_setting(), (True, None))
    killed.clear()
    verdicts.clear()
    jc.STATUS = os.path.join(work, 'status-drops.json')
    # the watch's first reading: a blocked alert logged before it began is history, not a cut
    with open(jc.EVE, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(alert(T0, '192.168.1.40', 50000, '203.0.113.20', 443, 'blocked'))
    w = jc.Watch()
    s = w.once()
    check('turned on: a drop logged before it began is not cut', (killed, w.status.get('drops_since')), ([], now))
    T1 = '2026-10-19T03:04:00.641496+0000'      # five seconds after the watch began
    with open(jc.EVE, 'a', encoding='utf-8', newline='\n') as fh:
        fh.write(alert(T1, '192.168.1.40', 50000, '203.0.113.20', 443, 'blocked'))
        fh.write(alert(T1, '192.168.1.41', 50001, '203.0.113.21', 443, 'allowed'))
        fh.write(alert(T1, '192.168.1.41', 50001, '203.0.113.21', 443, 'blocked', proto='UDP'))
        fh.write(alert(T1, '192.168.1.41', 50001, '203.0.113.21', 443, 'blocked', sid=2210045))
    jc.time.time = lambda: now + 6
    s = w.once()
    check('a blocked alert cuts its connection; an allowed one nothing; UDP and an event rule not',
          killed, ['a52ad56a00000000'])
    check('dropped on the coprocessor first', verdicts, ['2 1 1'])
    check('counted as a drop, not as a fingerprint, and the two left counted',
          (w.status.get('drops_cut'), w.status.get('totals', {}), w.status.get('drops_left')), (1, {}, 2))
    check('the message says what was left', 'drops not cut' in w.message(s), True)
    killed.clear()
    s = w.once()
    check('read once: not cut again at the next reading', killed, [])
    config_drops(0)
    killed.clear()
    s = w.once()
    check('off: nothing read, nothing cut, the start forgotten', (killed, s['read'], 'drops_since' in w.status),
          ([], 0, False))
    # back on: what Suricata blocked while it was off is not reached back for
    with open(jc.EVE, 'a', encoding='utf-8', newline='\n') as fh:
        fh.write(alert(T1, '192.168.1.41', 50001, '203.0.113.21', 443, 'blocked'))
    config_drops(1)
    jc.time.time = lambda: now + 60
    s = w.once()
    check('back on: a drop logged while it was off is not cut', killed, [])
    config_drops(1, mode='pcap')
    s = w.once()
    check('in IDS mode the log is not read for drops', (s['read'], 'drops_since' in w.status), (0, False))
    # Turned on by a save half a minute before the watch's next reading (cron's next minute): what was
    # blocked after that save is cut, though the watch began later (seen on the XGS 136, 2026-11-14:
    # the start was the watch's own, and an alert five seconds before it was taken for history).
    config_drops(1)
    os.utime(jc.CONFIG, (now + 400, now + 400))
    jc.time.time = lambda: now + 430
    w2 = jc.Watch()
    w2.status = {}
    w2.reload()
    w2.once()
    check('the start is the save that turned it on', w2.status.get('drops_since'), now + 400)
    os.utime(jc.CONFIG, (now - 5000, now - 5000))
    w3 = jc.Watch()
    w3.status = {}
    w3.reload()
    w3.once()
    check('two minutes back at most, should its own record have gone', w3.status.get('drops_since'), now + 430 - 120)
    jc.time.time = real_time

    # Which drops are a connection's (Q3, 2026-11-29): each rule's scope as Suricata's engine analysis
    # writes it in rules.json - these lines are Suricata 8.0's, cut to the keys read - and the
    # decision made from it. Until then a signature id range and TCP alone stood for it.
    RULES_JSON = '\n'.join([
        # an ET content rule on a TCP stream, no scope named: pkt_stream
        '{"class":"threat detection","raw":"drop tcp ...","id":2019401,"gid":1,"rev":5,"msg":"x",'
        '"app_proto":"unknown","requirements":["payload","flow"],'
        '"match_policy":{"actions":["alert","drop"],"scope":"flow_if_stateful"},"type":"pkt_stream"}',
        # a DNS query rule (a sticky buffer): app_tx, the flow
        '{"id":2027863,"gid":1,"rev":3,"msg":"x","app_proto":"dns",'
        '"match_policy":{"actions":["alert","drop"],"scope":"flow"},"type":"app_tx"}',
        # Suricata's own decoder event: the frame
        '{"id":2200003,"gid":1,"rev":2,"msg":"SURICATA IPv4 truncated packet",'
        '"match_policy":{"actions":["alert","drop"],"scope":"packet"},"type":"de_only"}',
        # one of its application-layer events of a transaction, in the same range: the flow
        '{"id":2221002,"gid":1,"rev":1,"msg":"SURICATA HTTP request field too long",'
        '"match_policy":{"actions":["alert","drop"],"scope":"flow"},"type":"app_tx"}',
        # a UDP content rule, drop udp ... (content:"..."): Suricata 8.0.8 types it as a content rule
        # that may match a stream, pkt_stream, as an appliance's analysis read it on 2026-12-01 -
        # not pkt, as this line said before
        '{"id":2100000,"gid":1,"rev":1,"msg":"x",'
        '"match_policy":{"actions":["alert","drop"],"scope":"flow_if_stateful"},"type":"pkt_stream"}',
        # a rule that names its scope, drop:packet on an app-layer match
        '{"id":3000001,"gid":1,"rev":1,"msg":"x",'
        '"match_policy":{"actions":["alert","drop"],"scope":"packet"},"type":"app_tx"}',
        # an older Suricata's line, with no match_policy: its type decides
        '{"id":3000002,"gid":1,"rev":1,"msg":"x","type":"ip_only"}',
        # a rule of another generator with the same signature id as a first one
        '{"id":2019401,"gid":3,"rev":1,"msg":"x","match_policy":{"scope":"packet"},"type":"pkt"}',
        'not json', '{"gid":1,"msg":"no id"}', '{"id":3000003,"type":"something new"}', ''])
    scopes = jc.read_scopes(RULES_JSON.splitlines(True))
    check("each rule's scope from rules.json, by generator and signature id", scopes, {
        '1:2019401': 'flow_if_stateful', '1:2027863': 'flow', '1:2200003': 'packet', '1:2221002': 'flow',
        '1:2100000': 'flow_if_stateful', '1:3000001': 'packet', '1:3000002': 'flow', '3:2019401': 'packet'})

    def blocked(sid, proto='tcp', stream=None, gid=1):
        return {'ja4': None, 'drop': sid, 'gid': gid, 'stream': stream, 'proto': proto}
    for what, ev, want in (
            ('a TCP content rule: the flow, its match taken as one on the stream', blocked(2019401), None),
            ('the same, the alert saying it matched the stream', blocked(2019401, stream=1), None),
            ('the same, the alert saying it matched the frame alone', blocked(2019401, stream=0), 'the frame alone'),
            ('a UDP DNS rule whose drop is the flow: cut', blocked(2027863, proto='udp'), None),
            ("Suricata's decoder event: the frame alone", blocked(2200003), 'the frame alone'),
            ("an application-layer event in Suricata's range that drops the flow: cut",
             blocked(2221002), None),
            ('a UDP content rule, flow_if_stateful by its type: the frame alone, no stream on UDP',
             blocked(2100000, proto='udp'), 'the frame alone'),
            ('the same, the alert saying it matched the frame alone (payloads logged)',
             blocked(2100000, proto='udp', stream=0), 'the frame alone'),
            ('drop:packet named by the rule: the frame alone', blocked(3000001), 'the frame alone'),
            ('a stream rule on UDP is no stateful match', blocked(2019401, proto='udp'), 'the frame alone'),
            ('the generator is part of the rule', blocked(2019401, gid=3), 'the frame alone'),
            ('a rule the analysis did not have, TCP: as before, cut', blocked(2019999), None),
            ('a rule the analysis did not have, UDP: as before, not', blocked(2019998, proto='udp'), 'not TCP'),
            ("a rule the analysis did not have in Suricata's range: as before, not",
             blocked(2210045), "an event rule of Suricata's")):
        check('scope: ' + what, jc.drop_left(ev, scopes), want)
    check('no scopes read: the event range as before', jc.drop_left(blocked(2221002)), "an event rule of Suricata's")
    check('no scopes read: UDP as before', jc.drop_left(blocked(2027863, proto='udp')), 'not TCP')

    # the alert's own words: gid and stream, as Suricata 8.0 writes them (stream only with payloads)
    AL = ('{"timestamp":"%s","flow_id":3,"event_type":"alert","src_ip":"192.0.2.50","src_port":53000,'
          '"dest_ip":"203.0.113.53","dest_port":53,"proto":"UDP","alert":{"action":"blocked","gid":1,'
          '"signature_id":2027863,"rev":3,"signature":"x"}%s}\n')
    with open(jc.EVE, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(AL % (T1, ''))
        fh.write(AL % (T1, ',"payload_printable":"x","stream":0'))
    with open(jc.EVE, 'rb') as fh:
        _, evs = jc.tls_events(fh, drops=True)
    check("a blocked alert's generator and stream read", [(e['gid'], e['stream'], e['proto']) for e in evs],
          [(1, None, 'udp'), (1, 0, 'udp')])

    # The watch with the scopes written: a UDP connection Suricata dropped for the flow is cut, a TCP
    # one whose drop was the frame alone is not, and a new record is read at the next reading.
    jc.SCOPES = os.path.join(work, 'rule-scopes.json')
    jc.save(jc.SCOPES, {'made': int(now), 'rules': 3, 'scopes': {
        'flow': ['1:2027863'], 'packet': ['1:2100000', '1:2200003']}})
    SS3 = ('all udp 203.0.113.53:53 <- 192.0.2.50:53000       MULTIPLE:SINGLE\n'
           '   age 00:00:03, expires in 00:00:30, 1:1 pkts, 70:120 bytes, rule 96\n'
           '   id: d52ad56a00000000 creatorid: 41397420\n'
           'all tcp 203.0.113.80:80 <- 192.0.2.51:41000       ESTABLISHED:ESTABLISHED\n'
           '   age 00:00:03, expires in 24:00:00, 10:10 pkts, 1000:1000 bytes, rule 96\n'
           '   id: e52ad56a00000000 creatorid: 41397420\n')

    def fake_run3(cmd, **kw):
        if cmd[0] == jc.PFCTL and cmd[1:] == ['-ss', '-vv']:
            return Done(SS3)
        if cmd[0] == jc.PFCTL and cmd[1:3] == ['-k', 'id']:
            killed.append(cmd[4])
            return Done()
        return Done('', 1)
    jc.subprocess.run = fake_run3
    jc.STATUS = os.path.join(work, 'status-scopes.json')
    T2 = '2026-10-19T03:05:00.641496+0000'
    t2 = jc.stamp(T2)
    jc.time.time = lambda: t2 + 1
    config_drops(1)
    with open(jc.EVE, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n')
    w = jc.Watch()
    w.status = {}
    w.once()
    w.status['drops_since'] = t2 - 10
    killed.clear()
    with open(jc.EVE, 'a', encoding='utf-8', newline='\n') as fh:
        fh.write(AL % (T2, ''))
        fh.write(alert(T2, '192.0.2.51', 41000, '203.0.113.80', 80, 'blocked', sid=2100000))
        fh.write(alert(T2, '192.0.2.51', 41000, '203.0.113.80', 80, 'blocked', sid=2200003))
    jc.time.time = lambda: t2 + 4
    s = w.once()
    check("with the rules' scopes: the UDP flow dropped is cut, the TCP frames dropped alone are not",
          killed, ['d52ad56a00000000'])
    check('the drops left counted by why', (w.status.get('drops_left'), w.status.get('drops_left_why')),
          (2, {'the frame alone': 2}))
    check('the message says where the scopes came from', "rule scopes from Suricata's analysis of" in w.message(s), True)
    killed.clear()
    jc.save(jc.SCOPES, {'made': int(now), 'rules': 1, 'scopes': {'flow': ['1:2100000']}})
    os.utime(jc.SCOPES, ns=(os.stat(jc.SCOPES).st_mtime_ns + 10 ** 9,) * 2)
    with open(jc.EVE, 'a', encoding='utf-8', newline='\n') as fh:
        fh.write(alert(T2, '192.0.2.51', 41000, '203.0.113.80', 80, 'blocked', sid=2100000))
    s = w.once()
    check('scopes written again are read at the next reading', killed, ['e52ad56a00000000'])
    config_drops(0)
    w.once()
    check("drops not cut: the rules' scopes not kept in memory", w.scopes, {})
    config_drops(1)
    w.once()
    check('cut again: read again', w.scopes, {'1:2100000': 'flow'})
    os.remove(jc.SCOPES)
    w.once()
    check('no scopes: the message says the approximation stands', 'rule scopes not read yet' in w.message({}), True)
    jc.time.time = real_time

    # --rule-scopes: Suricata's engine analysis run on its rules, only when they changed in content and
    # have been left alone, with Suricata settled and memory free for it (the review of 2026-11-29); its
    # scopes kept; what it was asked to do checked against what keeps it apart from the running Suricata.
    etc = os.path.join(work, 'etc')
    os.makedirs(os.path.join(etc, 'opnsense.rules'))
    files = {'suricata.yaml': 'default-rule-path: x\n', 'installed_rules.yaml': 'rule-files:\n - a.rules\n',
             os.path.join('opnsense.rules', 'a.rules'): 'drop tcp any any -> any any (sid:2019401;)\n',
             'suricata': 'a program'}
    for name, text in files.items():
        with open(os.path.join(etc, name), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)
    jc.SURICATA = os.path.join(etc, 'suricata')
    jc.RULES_INPUTS = (os.path.join(etc, 'suricata.yaml'), os.path.join(etc, 'installed_rules.yaml'),
                       os.path.join(etc, 'opnsense.rules'), os.path.join(etc, 'conf.d'), jc.SURICATA)
    jc.ANALYSIS_DIR = os.path.join(work, 'analysis')
    jc.ANALYSIS_LOCK = os.path.join(work, 'analysis.lock')
    runs, kills, consoles = [], [], []
    answer = {'rc': 0, 'json': RULES_JSON, 'said': '', 'waits': 0, 'during': None}
    MiB = 1 << 20
    PAGE = 4096
    procs = [(3 * 3600, 900 * MiB)]     # the IPS Suricata as ps lists it: (seconds run, resident bytes)
    MEM = {'hw.physmem': 4096 * MiB, 'hw.pagesize': PAGE, 'vm.stats.vm.v_free_count': 1024 * MiB // PAGE,
           'vm.stats.vm.v_inactive_count': 512 * MiB // PAGE, 'kstat.zfs.misc.arcstats.size': 1024 * MiB,
           'kstat.zfs.misc.arcstats.c_min': 256 * MiB}
    mem = dict(MEM)

    class FakeAnalysis:
        """Suricata's engine analysis as Popen starts it: rules.json written in its log directory, its
        words in the file it was given, and an exit after answer['waits'] looks that find it running."""

        def __init__(self, cmd, stdin=None, stdout=None, stderr=None, **kw):
            runs.append(cmd)
            consoles.append((getattr(stdout, 'name', None), stderr))
            self.left, self.killed, self.rc = answer['waits'], False, None
            if answer['json'] is not None:
                with open(os.path.join(cmd[cmd.index('-l') + 1], 'rules.json'), 'a', encoding='utf-8') as fh:
                    fh.write(answer['json'])
            if answer['said']:
                stdout.write(answer['said'].encode('utf-8'))

        def wait(self, timeout=None):
            if self.killed:
                self.rc = -9
                return self.rc
            if self.left:
                self.left -= 1
                if answer['during']:
                    answer['during']()
                raise jc.subprocess.TimeoutExpired('suricata', timeout)
            self.rc = answer['rc']
            return self.rc

        def poll(self):
            return self.rc

        def kill(self):
            self.killed = True
            kills.append(1)

    def fake_system(cmd, **kw):
        if cmd[0] == jc.PS:
            return Done(''.join('%8d %8d suricata\n' % (age, rss // 1024) for age, rss in procs)
                        + '      50     3000 python3.11\n')
        if cmd[0] == jc.SYSCTL:
            return Done(''.join('%s: %d\n' % (k, mem[k]) for k in cmd[2:] if k in mem))
        return Done('', 1)
    real_popen = jc.subprocess.Popen
    jc.subprocess.run = fake_system
    jc.subprocess.Popen = FakeAnalysis
    jc.peak_of_children = lambda: 700 * MiB
    clock = [real_time() + 2 * jc.SETTLE]
    jc.time.time = lambda: clock[0]

    def add(line, name='a.rules'):
        """A rule written now, by the clock the script reads."""
        path = os.path.join(etc, 'opnsense.rules', name)
        with open(path, 'a', encoding='utf-8', newline='\n') as fh:
            fh.write(line)
        os.utime(path, (clock[0], clock[0]))

    check("ps's elapsed time, as etimes and as etime",
          [jc.seconds_of(t) for t in ('332', '05:32', '01:05:32', '3-01:05:32', 'x')], [332, 332, 3932, 263132, None])
    check('the running Suricata from ps, nothing else', jc.suricatas(), [(3 * 3600, 900 * MiB)])
    check('free: the free and inactive pages, the ARC above its floor; and the RAM', jc.memory(),
          ((1024 + 512 + 768) * MiB, 4096 * MiB))
    del mem['kstat.zfs.misc.arcstats.size']
    check('without ZFS, no ARC', jc.memory()[0], (1024 + 512) * MiB)
    mem.update(MEM)
    check('the margin: RAM / 32, never under 64 MiB', (jc.low_water(4096 * MiB), jc.low_water(1024 * MiB)),
          (128 * MiB, 64 * MiB))
    check('a failure tried again after an hour, then two, four, up to a day; one stopped, not',
          [jc.retry_wait({'tries': n}) for n in (1, 2, 3, 6, 40)] + [jc.retry_wait({'final': True})],
          [3600, 7200, 14400, 86400, 86400, None])

    logged.clear()
    config_drops(0)
    r = jc.refresh_scopes()
    check('drops not cut: no analysis', (runs, r['message']),
          ([], "rule scopes: not read - what the IPS drops is not cut"))
    config_drops(1, mode='pcap')
    check('IDS mode: no analysis', (jc.refresh_scopes(), runs),
          ({'message': 'rule scopes: not read - the Intrusion Detection is in IDS mode and drops nothing'}, []))
    config_drops(1)
    r = jc.refresh_scopes()
    cmd = runs[0] if runs else []
    check('the analysis is run once', len(runs), 1)
    check('at the lowest priority, on the configuration Suricata runs with',
          cmd[:7], [jc.NICE, '-n', '20', jc.SURICATA, '-c', jc.SURICATA_CONF, '--engine-analysis'])
    check('its log and data directory its own, and nothing to its syslog',
          (cmd[cmd.index('-l') + 1], cmd[cmd.index('--data-dir') + 1], 'logging.outputs.0.syslog.enabled=no' in cmd),
          (jc.ANALYSIS_DIR, jc.ANALYSIS_DIR, True))
    check('rules.json asked for, the fast-pattern report not',
          ('engine-analysis.rules=warnings-only' in cmd, 'engine-analysis.rules-fast-pattern=no' in cmd), (True, True))
    check('what it says goes to a file of its directory, not a pipe',
          consoles[0], (os.path.join(jc.ANALYSIS_DIR, 'console.txt'), jc.subprocess.STDOUT))
    check('its directory removed after', os.path.exists(jc.ANALYSIS_DIR), False)
    got, rec = jc.load_scopes()
    check('the scopes kept, as read, with the memory it took', (got, rec.get('rules'), rec.get('peak')),
          (scopes, len(scopes), 700 * MiB))
    check('the XGS log says what was read', logged[-1].startswith("the rules' scopes read from Suricata's engine analysis"), True)
    check('the summary says it', r['message'].startswith("rule scopes from Suricata's analysis of"), True)
    jc.refresh_scopes()
    check('the rules unchanged: not run again', len(runs), 1)
    # OPNsense's rule update writes the same rules again: a new time, the same bytes
    rules = os.path.join(etc, 'opnsense.rules', 'a.rules')
    st0 = os.stat(rules)
    os.utime(rules, ns=(st0.st_mtime_ns + 5 * 10 ** 9,) * 2)
    jc.refresh_scopes()
    check('the same rules written again: not run again', len(runs), 1)

    # Not beside Suricata's own load of the same rules: OPNsense reloads them at once after writing them
    # (pkill -USR2), and a start, at boot or after an update of the program, loads them too.
    n = len(logged)
    add('drop udp any any -> any any (sid:2027863;)\n')
    clock[0] += 60
    r = jc.refresh_scopes()
    check('a rule added a minute ago: put off until the rules are left alone, said in the summary',
          (len(runs), r.get('waiting'),
           r['message'].endswith('a new analysis waits: the rules changed less than 10 minutes ago')), (1, 'settle', True))
    clock[0] += jc.SETTLE
    jc.refresh_scopes()
    check('ten minutes after the rule: run', (len(runs), 'waiting' in jc.load_scopes()[1]), (2, False))
    add('drop tcp any any -> any any (sid:9003001;)\n')
    clock[0] += jc.SETTLE + 1
    procs[:] = []
    r = jc.refresh_scopes()
    check('no Suricata running (before its start at boot, say): put off', (len(runs), r.get('waiting')), (2, 'stopped'))
    procs[:] = [(120, 900 * MiB)]
    r = jc.refresh_scopes()
    check('Suricata started two minutes ago: put off, its own load of the rules first',
          (len(runs), r.get('waiting')), (2, 'starting'))
    check('those waits are not in the XGS log', len(logged), n + 1)
    procs[:] = [(jc.SETTLE + 5, 900 * MiB)]
    jc.refresh_scopes()
    check('Suricata running for ten minutes: run', len(runs), 3)

    # Memory: as much free or reclaimable as the running Suricata holds, and the margin
    add('drop tcp any any -> any any (sid:9003002;)\n')
    clock[0] += jc.SETTLE + 1
    mem.update({'vm.stats.vm.v_free_count': 300 * MiB // PAGE, 'vm.stats.vm.v_inactive_count': 100 * MiB // PAGE,
                'kstat.zfs.misc.arcstats.size': 456 * MiB})
    n = len(logged)
    r = jc.refresh_scopes()
    check('less free than Suricata holds: put off, and said in the XGS log',
          (len(runs), r.get('waiting'), len(logged) - n,
           'put off: too little memory free (600 MiB free or reclaimable, 1028 MiB needed)' in logged[-1]),
          (3, 'memory', 1, True))
    clock[0] += 60
    jc.refresh_scopes()
    check('said once, not every minute', (len(runs), len(logged) - n), (3, 1))
    procs[:] = [(jc.SETTLE + 5, 2200 * MiB)]     # Suricata in the middle of a slow reload: two engines
    mem.update(MEM)
    r = jc.refresh_scopes()
    check('Suricata holding two engines: what is free is not enough for a third', (len(runs), r.get('waiting')),
          (3, 'memory'))
    procs[:] = [(jc.SETTLE + 5, 900 * MiB)]
    jc.refresh_scopes()
    check('the memory back: run', len(runs), 4)

    # A failure: tried again after an hour, then two, four, up to a day
    with open(os.path.join(etc, 'opnsense.rules', 'b.rules'), 'w', encoding='utf-8') as fh:
        fh.write('')
    clock[0] += jc.SETTLE + 1
    answer.update(rc=1, json=None, said='Notice: x\nError: detect: failed to load rules <b>\n')
    jc.refresh_scopes()
    check('a rule file added: run again', len(runs), 5)
    got2, rec2 = jc.load_scopes()
    check("a failed analysis keeps the scopes before it, and says why in its record and the XGS log",
          (got2 == scopes, rec2['failed']['problem'], 'failed' in logged[-1]),
          (True, 'exited 1 with 0 rules read: Error: detect: failed to load rules <b>', True))
    check('the XGS log says when it is tried again', logged[-1].endswith('again in 1 hour or when the rules change'), True)
    check("its words are not in the summary shown on the page", '<b>' in jc.scopes_said(rec2), False)
    clock[0] += 1800
    jc.refresh_scopes()
    check('a failed analysis of the same rules is not tried again within the hour', len(runs), 5)
    clock[0] += 1800
    jc.refresh_scopes()
    check('an hour after: tried again', (len(runs), jc.load_scopes()[1]['failed']['tries']), (6, 2))
    check('failed again: the wait doubled', logged[-1].endswith('again in 2 hours or when the rules change'), True)
    clock[0] += 3600
    jc.refresh_scopes()
    check('an hour after the second failure: not yet', len(runs), 6)
    clock[0] += 3600
    jc.refresh_scopes()
    check('two hours after it: tried again', (len(runs), jc.load_scopes()[1]['failed']['tries']), (7, 3))

    # Killed by a signal (the OOM killer's -9, say), stopped for time or for memory: not again on the
    # same rules
    clock[0] += 4 * 3600
    answer.update(rc=-9, said='Notice: loading rules\n')
    jc.refresh_scopes()
    f = jc.load_scopes()[1]['failed']
    check('killed by a signal: not tried again until the rules change',
          (len(runs), f['problem'], f['final'], logged[-1].endswith('not again until the rules change')),
          (8, 'killed by signal 9: Notice: loading rules', True, True))
    clock[0] += 3 * 86400
    jc.refresh_scopes()
    check('not even days later', len(runs), 8)
    add('drop tcp any any -> any any (sid:9003003;)\n', name='b.rules')
    clock[0] += jc.SETTLE + 1
    answer.update(rc=0, json=RULES_JSON, said='')
    jc.refresh_scopes()
    check('the rules changed: tried again, and read', (len(runs), 'failed' in jc.load_scopes()[1]), (9, False))
    add('drop tcp any any -> any any (sid:9003004;)\n')
    clock[0] += jc.SETTLE + 1
    jc.ANALYSIS_TIMEOUT = -1
    answer.update(waits=3)
    jc.refresh_scopes()
    jc.ANALYSIS_TIMEOUT = 900
    f = jc.load_scopes()[1]['failed']
    check('no answer in time: stopped, and not tried again until the rules change',
          (len(runs), len(kills), f['problem'].startswith('no answer in'), f['final']), (10, 1, True, True))
    add('drop tcp any any -> any any (sid:9003005;)\n')
    clock[0] += jc.SETTLE + 1

    def squeeze():
        mem.update({'vm.stats.vm.v_free_count': 40 * MiB // PAGE, 'vm.stats.vm.v_inactive_count': 0,
                    'kstat.zfs.misc.arcstats.size': 256 * MiB})
    answer.update(waits=3, during=squeeze)
    jc.refresh_scopes()
    mem.update(MEM)
    f = jc.load_scopes()[1]['failed']
    check('what is free fell under the margin while it ran: stopped, not tried again until the rules change',
          (len(runs), len(kills), f['problem'], f['final']), (11, 2, 'stopped with 40 MiB free or reclaimable', True))

    # The rules changed while it ran: its map would be of half of them
    add('drop tcp any any -> any any (sid:9003006;)\n')
    clock[0] += jc.SETTLE + 1
    answer.update(waits=3, during=lambda: add('drop tcp any any -> any any (sid:9003007;)\n'))
    r = jc.refresh_scopes()
    rec3 = jc.load_scopes()[1]
    check('the rules changed while it ran: stopped, its result thrown away, no failure of its own',
          (len(runs), len(kills), r.get('waiting'), rec3['failed']['problem'], 'the rules changed while it ran' in logged[-1]),
          (12, 3, 'changed', 'stopped with 40 MiB free or reclaimable', True))
    answer.update(waits=0, during=None)
    jc.refresh_scopes()
    check('right after: the rules not yet left alone', len(runs), 12)
    clock[0] += jc.SETTLE + 1
    jc.refresh_scopes()
    check('once they are: run, and read', (len(runs), 'failed' in jc.load_scopes()[1]), (13, False))

    # Exit 0 with no rule read: no rule set installed yet (the XGS 136 with nothing downloaded)
    answer.update(json=None)
    r = jc.refresh_scopes(force=True)
    got3, rec3 = jc.load_scopes()
    check('exit 0 with no rule read: a map with nothing in it, no failure',
          (len(runs), got3, rec3.get('rules'), 'failed' in rec3, '(0 rules)' in r['message']), (14, {}, 0, False, True))
    clock[0] += 60
    jc.refresh_scopes()
    check('kept: not run again every minute', len(runs), 14)
    answer.update(json='not json\n')
    jc.refresh_scopes(force=True)
    check('exit 0 with lines none of which was read: a failure', jc.load_scopes()[1]['failed']['problem'],
          'exited 0 with none of its 1 lines read')

    # --force, by hand: whatever the setting, the rules, Suricata and the last failure - but not the memory
    answer.update(json=RULES_JSON)
    procs[:] = []
    mem.update({'vm.stats.vm.v_free_count': 300 * MiB // PAGE, 'vm.stats.vm.v_inactive_count': 0,
                'kstat.zfs.misc.arcstats.size': 256 * MiB})
    r = jc.refresh_scopes(force=True)
    check('--force with no Suricata running: as much free as the last analysis took', (len(runs), r.get('waiting')),
          (15, 'memory'))
    mem.update(MEM)
    config_drops(0)
    add('drop tcp any any -> any any (sid:9003008;)\n')
    jc.refresh_scopes(force=True)
    check('--force runs it with the setting off, no Suricata running and the rules just changed', len(runs), 16)
    config_drops(1)

    def broken():
        raise RuntimeError('a look that failed')
    answer.update(waits=3, during=broken)
    try:
        jc.analyse()
        raised = None
    except RuntimeError as e:
        raised = str(e)
    answer.update(waits=0, during=None)
    check('stopped for any other reason: the analysis not left running, its directory removed',
          (raised, len(kills), os.path.exists(jc.ANALYSIS_DIR)), ('a look that failed', 4, False))
    jc.subprocess.Popen = real_popen
    jc.time.time = real_time
    before = jc.rules_fingerprint(), jc.rules_fingerprint(content=True)
    os.remove(rules)
    after = jc.rules_fingerprint(), jc.rules_fingerprint(content=True)
    check('both fingerprints move with a rule file gone', (before[0] != after[0], before[1] != after[1]), (True, True))
    newest = os.path.join(work, 'newest')
    os.makedirs(newest)
    one = os.path.join(newest, 'x.rules')
    open(one, 'w').close()
    os.utime(one, (1000, 1000))
    os.utime(newest, (1000, 1000))
    check('the time of the last change to the rules: the newest of them', jc.rules_newest(inputs=(newest,)), 1000)
    os.remove(one)
    check("a file removed: its folder's time, which moved", jc.rules_newest(inputs=(newest,)) > 1000, True)
finally:
    shutil.rmtree(work, ignore_errors=True)

print('all passed' if not failures else f'{failures} failed')
sys.exit(1 if failures else 0)
