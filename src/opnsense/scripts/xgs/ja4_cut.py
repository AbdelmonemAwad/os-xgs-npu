#!/usr/local/bin/python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
"""Cut the TLS connections whose client presents a listed JA4 fingerprint.

JA4 is a fingerprint of a TLS ClientHello - the versions, ciphers, extensions and protocols a client
offers - so it names the software that opened a connection rather than the address it went to: a
program that changes its server every hour keeps the ClientHello it was built with. OPNsense's
Intrusion Detection (Suricata) writes one for every TLS connection it sees once its TLS log carries
the JA4 field (Services: Intrusion Detection: Administration, advanced mode: "Enable eve TLS logging",
and "ja4" in "Eve TLS custom logging"); IDS mode, which only listens, is enough. XGS: Settings names
the fingerprints to cut (general.cut_ja4): for each connection the log shows with one of them, every
pf state of that connection is killed by id, and the coprocessor lets go of it with its state.

The ClientHello is a connection's first data, and the flow maker puts a connection into hardware
after it, so the log has the fingerprint of a connection however fast it then runs - measured in
docs/measurements/ja4-cut-2026-10-19.md.

    ja4_cut.py              read what the log gained since the last run, cut, print a JSON summary
                            (XGS: Settings's apply)
    ja4_cut.py --for 58     the same every 2 seconds for 58 seconds (cron, every minute), so a
                            connection is cut within seconds of its ClientHello
    ja4_cut.py --status     print the last run's record
    ja4_cut.py --seen       the fingerprints in the log now, the most frequent first, each with the
                            last connection that presented it - to find the one to list
    ja4_cut.py --rule-scopes
                            Suricata's engine analysis run again if the rules it loads have changed,
                            while its drops are cut (cron, every minute), once they and Suricata
                            have been left alone for ten minutes and memory is free for it; --force
                            runs it anyway, and puts it off only for memory

SURICATA'S DROPS CUT IN HARDWARE TOO (ff-10, since 2026-11-14). XGS: Settings "Cut what the IPS drops"
(general.cut_ips_drops): an alert the Intrusion Detection logs as blocked - its IPS policy dropped a
frame of that connection - is cut the same way, its pf states killed and, with "Cut in hardware" on,
its flow given the DROP verdict on the coprocessor first, when Suricata dropped the whole connection
with that frame. Suricata drops only the frames it sees; a connection already carried by the
coprocessor, or put there after the inspector's depth ("Inspect, then hardware"), would otherwise go on
there. It acts only while the Intrusion Detection runs in IPS mode (Netmap or Divert; in IDS mode
nothing is logged as blocked), and only on what was logged since it began to: turned on, or back on,
it does not reach back.

WHICH DROPS ARE A CONNECTION'S (since 2026-11-29, Q3 of the plan's page check). Suricata decides it per
rule: a drop rule that names its scope (drop:flow, drop:packet) has that one, and one that does not
takes its type's - the whole flow for a rule on addresses alone, on the protocol detected or on
application-layer data; the flow if the match was stateful for one on the content of a TCP stream; the
frame alone for one on a single frame or a decoder event (FlowApplySignatureActions(), at
`if (s->action_scope == ACTION_SCOPE_FLOW)` - src/detect-engine-alert.c:507 in suricata-8.0.8 - and
signature_properties[], src/detect-engine.c:116 there). Its engine analysis writes each rule's scope
(rules.json, match_policy.scope: EngineAnalysisRules2(), src/detect-engine-analyzer.c:1131 there), so
`--rule-scopes` runs `suricata --engine-analysis` on the rules it loads - at the lowest priority, with
a log and a data directory of its own and nothing sent to its syslog - whenever what they are made of
(RULES_INPUTS) has changed in content, and keeps the scopes in rule-scopes.json for the watch. A
stateful match is one made on the reassembled stream or on a transaction: the alert's "stream" says
which when the Intrusion Detection logs payloads (AlertJson(), at `SCJbSetUint(jb, "stream", stream)`,
src/output-json-alert.c:831 there); when it does not, a TCP match is taken as one on the stream, since
Suricata inspects a segment it has added to its stream there and not on the frame
(DetectEngineInspectRulePayloadMatches(), at `(p->flags & PKT_STREAM_ADD)`, src/detect-engine.c:1898
there). Until 2026-11-29 UDP was never cut, its frames being easily forged with another's addresses;
it is now, for a rule whose drop is the flow's, because Suricata drops that connection itself: a frame
forged to match such a rule costs the connection as much through Suricata alone. A rule on the content
of UDP datagrams is not one of those: Suricata types it as it does a content rule that may match a
stream (pkt_stream, so its scope reads flow_if_stateful: SignatureSetType(), at
`s->type = SIG_TYPE_PKT_STREAM`, src/detect-engine-build.c:1697 there), but only a TCP rule's content
is looked for in a stream (SigConsolidateTcpBuffer(), src/detect-parse.c:2973 there), so its match is
never stateful and its drop is the datagram's alone. An ICMP alert names no ports and matches no
state. Until the analysis has been read, and for a rule it did not have, the approximation of
2026-11-14 stands: only TCP, and not Suricata's own event rules by their signature ids
(2200000-2299999) - some of which, the application-layer events of a transaction (an HTTP request's,
say), in fact drop the flow.

WHEN THE ANALYSIS RUNS (the review of 2026-11-29). It loads a second detection engine next to the IPS's
own, Hyperscan's compile included, and nice limits only its processor time. So it waits until the rules
have been left alone for SETTLE (ten minutes): installRules.py has written them all, and OPNsense's
reload of them, sent at once after it (`installRules.py && pkill -USR2 suricata`, its ids reload and
update actions), has had that long. A reload swaps the engine inside the running Suricata, whose start
stays before the rules' time, so that start alone cannot say the load is over; it waits as long after
Suricata's start too (at boot, or after an update of the program: a start loads the rules), and not at
all while no Suricata runs (no drop is logged then). It needs as much memory free or reclaimable - free
and inactive pages, and the ZFS ARC above its floor - as the running Suricata holds, and a margin of
RAM / LOW_WATER; otherwise it is put off, said once in the XGS log, and looked at again each minute.
While it runs it is stopped if the rules change (its map would be of half of them: it runs again once
they are left alone), if what is free falls under that margin, or after ANALYSIS_TIMEOUT. A failed
analysis is tried again after an hour, then two, four and on up to a day; one stopped for time or
memory, or killed by a signal, not until the rules change. One that exits 0 with no rule read - no rule
set installed yet - is a map with nothing in it, kept until the rules change. Until 2026-11-29 it ran
in the first minute after any change, beside Suricata's own load of the same rules, and a failure was
tried again every hour whatever its cause.

The block lists of os-blocklists and XGS: Settings' own lists are cut by their addresses (lists_cut.py,
and os-blocklists' cut.py for the lists it owns), not here.

A fingerprint newly listed is looked for in the whole log since it was last rotated, so listing one
cuts what is already open with it. A state is cut only when pf made it no later than the log line
that names its connection, so a later connection that happens to reuse the same ports is never taken
for it. Never fails its caller; what it could not do is in the summary and in the XGS log.
"""
import fcntl
import hashlib
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hwdrop  # noqa: E402
import xgs_config  # noqa: E402

CONFIG = '/conf/config.xml'
EVE = '/var/log/suricata/eve.json'
STATE_DIR = '/var/db/os-xgs-npu/ja4'
STATUS = os.path.join(STATE_DIR, 'status.json')
LOCK = os.path.join(STATE_DIR, 'lock')
PFCTL = '/sbin/pfctl'
TAG = 'xgs-ja4'
EVERY = 2           # seconds between two readings of the log in --for
SLACK = 5           # seconds a state may be younger than its log line: Suricata stamps the packet

# Suricata's engine analysis of the rules it loads (--rule-scopes): what each rule's drop applies to.
SURICATA = '/usr/local/bin/suricata'
SURICATA_CONF = '/usr/local/etc/suricata/suricata.yaml'
# What the rules Suricata loads are made of on OPNsense 26.7: its configuration (the template, which
# includes installed_rules.yaml and conf.d/*.yaml), the rule files and datasets installRules.py writes
# to opnsense.rules, and the program itself, whose rule types may change with its version. A folder
# stands for the files in it.
RULES_INPUTS = ('/usr/local/etc/suricata/suricata.yaml', '/usr/local/etc/suricata/installed_rules.yaml',
                '/usr/local/etc/suricata/opnsense.rules', '/usr/local/etc/suricata/conf.d', SURICATA)
SCOPES = os.path.join(STATE_DIR, 'rule-scopes.json')
ANALYSIS_DIR = os.path.join(STATE_DIR, 'analysis')      # its log and data directory, emptied each run
ANALYSIS_LOCK = os.path.join(STATE_DIR, 'analysis.lock')
ANALYSIS_TIMEOUT = 900      # seconds; it loads the rules as Suricata's own start does
NICE = '/usr/bin/nice'
PS = '/bin/ps'
SYSCTL = '/sbin/sysctl'
# When an analysis may run (the review of 2026-11-29): it is a second detection engine next to the
# IPS's, so only once Suricata's own load of the same rules is over and memory is free for it.
SETTLE = 600                # seconds the rules, and the running Suricata, must have been left alone
RETRY = 3600                # seconds before an analysis that failed on the same rules is tried again,
RETRY_MAX = 86400           # doubled with each failure up to a day
POLL = 2                    # seconds between two looks at a running analysis
LOW_WATER = 32              # a running analysis is stopped when what is free falls under RAM / this,
LOW_WATER_MIN = 64 << 20    # and never under this many bytes
# what is free or reclaimable now: free and inactive pages, and the ZFS ARC above its floor
MEMORY_OIDS = ('hw.physmem', 'hw.pagesize', 'vm.stats.vm.v_free_count', 'vm.stats.vm.v_inactive_count',
               'kstat.zfs.misc.arcstats.size', 'kstat.zfs.misc.arcstats.c_min')

# protocol, TLS version, SNI or not, cipher and extension counts, the ALPN's first and last character;
# then the two truncated hashes - https://github.com/FoxIO-LLC/ja4
JA4 = re.compile(r'^[tqd][0-9a-z]{2}[di][0-9]{4}[0-9A-Za-z]{2}_[0-9a-f]{12}_[0-9a-f]{12}$')


def log(message):
    try:
        subprocess.run(['/usr/bin/logger', '-t', TAG, '-p', 'daemon.notice', message], timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass


def settings():
    """(the fingerprints listed, what is wrong with the IDS's TLS log for this, entries not read); None
    where config.xml cannot be read."""
    root = xgs_config.root(CONFIG)
    if root is None:
        return None
    listed, bad = [], []
    for item in re.split(r'[\s,]+', root.findtext('OPNsense/XGS/general/cut_ja4') or ''):
        if not item:
            continue
        if JA4.match(item):
            if item not in listed:
                listed.append(item)
        else:
            bad.append(item)
    ids = root.find('OPNsense/IDS/general')
    problem = None
    if ids is None or (ids.findtext('enabled') or '0') != '1':
        problem = 'Intrusion Detection is off'
    elif (ids.findtext('eveLog/tls/enable') or '0') != '1':
        problem = 'the Intrusion Detection does not log TLS'
    elif 'ja4' not in (ids.findtext('eveLog/tls/custom') or '').split(','):
        problem = 'the Intrusion Detection\'s TLS log has no JA4'
    return listed, problem, bad


# The Intrusion Detection's capture modes that make Suricata an IPS (OPNsense's IDS model, general.mode:
# pcap is IDS). Until 2026-11-14 this read general.ips, which OPNsense 26.7 does not have: in IPS mode
# the summary said "IDS mode" (the review of 2026-11-14).
IPS_MODES = ('netmap', 'divert')
# Suricata's own event rules - decoder, stream and application-layer events (decoder-events.rules,
# stream-events.rules and the rest of its rules folder) - take signature ids 2200000-2299999 by its
# convention. Until 2026-11-29 their blocked alerts were never cuts, as dropping the frame and not the
# connection (their action applies to the packet, Suricata 8.0 detect-engine-build.c): true of the
# decoder's and the stream's, which are matched on the packet, but not of an application-layer event
# of a transaction, which goes in the app-layer-events buffer (DetectAppLayerEventSetup(), at
# `g_applayer_events_list_id) == NULL`, src/detect-app-layer-event.c:287 in suricata-8.0.8), makes its
# rule an app_tx one and drops the flow. The range is now only the approximation used for a rule whose
# scope has not been read from Suricata (drop_left).
EVENT_SIDS = range(2200000, 2300000)

# The scope of a rule's drop by its type, for a rules.json without match_policy.scope (Suricata before
# 8.0): suricata-8.0.8's signature_properties[] (src/detect-engine.c:116), which is what
# match_policy.scope says for a rule that names none.
TYPE_SCOPE = {'ip_only': 'flow', 'like_ip_only': 'flow', 'pd_only': 'flow', 'de_only': 'packet',
              'pkt': 'packet', 'pkt_stream': 'flow_if_stateful', 'stream': 'flow_if_stateful',
              'app_layer': 'flow', 'app_tx': 'flow'}


def drops_setting():
    """(whether Suricata's drops are cut, what keeps them from being logged): cut_ips_drops, and the
    Intrusion Detection on in IPS mode; None where config.xml cannot be read."""
    root = xgs_config.root(CONFIG)
    if root is None:
        return None
    on = (root.findtext('OPNsense/XGS/general/cut_ips_drops') or '0') == '1'
    ids = root.find('OPNsense/IDS/general')
    if ids is None or (ids.findtext('enabled') or '0') != '1':
        return on, 'Intrusion Detection is off'
    if (ids.findtext('mode') or '').strip() not in IPS_MODES and (ids.findtext('ips') or '0') != '1':
        return on, 'the Intrusion Detection is in IDS mode and drops nothing'
    return on, None


def rule_key(gid, sid):
    return '%d:%d' % (gid, sid)


def drop_left(ev, scopes=None):
    """Why a blocked alert is not a cut, or None when it is one: Suricata dropped the whole connection
    with its frame. scopes is {rule_key: scope} from Suricata's engine analysis; a rule it has no
    scope for is decided as until 2026-11-29 - only TCP, and not one of Suricata's own event rules by
    their signature ids."""
    scope = (scopes or {}).get(rule_key(ev.get('gid') or 1, ev.get('drop') or 0))
    if scope is None:
        if ev.get('proto') != 'tcp':
            return 'not TCP'
        if ev.get('drop') in EVENT_SIDS:
            return 'an event rule of Suricata\'s'
        return None
    if scope == 'flow':
        return None
    # a stateful match: on the stream or a transaction. The alert says which only while payloads are
    # logged ("stream", 0 or 1); otherwise a TCP match is taken as one on the stream - Suricata
    # matches a segment it has added to its stream there and not on the frame. A UDP content rule
    # is flow_if_stateful by its type (pkt_stream) too, but only TCP has a stream: its drop is the
    # datagram's alone
    if scope == 'flow_if_stateful' and ev.get('proto') == 'tcp' and ev.get('stream') != 0:
        return None
    return 'the frame alone'


def stamp(text):
    """Suricata's timestamp, 2026-10-19T03:03:00.641496+0000, as seconds since the epoch."""
    try:
        return datetime.strptime(text, '%Y-%m-%dT%H:%M:%S.%f%z').timestamp()
    except (TypeError, ValueError):
        return None


def tls_events(fh, drops=False):
    """(offset of the next whole line, [event]) for every TLS line with a JA4 from fh's position, and
    with drops every alert the IPS logged as blocked (its 'drop' the rule's signature id, with its
    'gid', and 'stream' as the alert says it, or None); a last line not yet ended is left for the next
    reading."""
    out = []
    pos = fh.tell()
    for raw in iter(fh.readline, b''):
        if not raw.endswith(b'\n'):
            break
        pos += len(raw)
        if drops and b'"event_type":"alert"' in raw and b'"blocked"' in raw:
            try:
                ev = json.loads(raw)
                if ev['alert'].get('action') != 'blocked':
                    continue
                stream = ev.get('stream')
                out.append({
                    'ja4': None, 'drop': int(ev['alert'].get('signature_id') or 0),
                    'gid': int(ev['alert'].get('gid') or 1),
                    'stream': int(stream) if isinstance(stream, int) else None,
                    'at': stamp(ev.get('timestamp')), 'proto': str(ev.get('proto', '')).lower(),
                    'src': (str(ipaddress.ip_address(ev['src_ip'])), int(ev['src_port'])),
                    'dst': (str(ipaddress.ip_address(ev['dest_ip'])), int(ev['dest_port'])),
                    'offset': pos - len(raw),
                })
            except (ValueError, KeyError, TypeError, AttributeError):
                pass
            continue
        if b'"event_type":"tls"' not in raw or b'"ja4"' not in raw:
            continue
        try:
            ev = json.loads(raw)
            fp = ev['tls']['ja4']
            out.append({
                'ja4': fp, 'at': stamp(ev.get('timestamp')), 'proto': str(ev.get('proto', '')).lower(),
                'src': (str(ipaddress.ip_address(ev['src_ip'])), int(ev['src_port'])),
                'dst': (str(ipaddress.ip_address(ev['dest_ip'])), int(ev['dest_port'])),
                'offset': pos - len(raw),
            })
        except (ValueError, KeyError, TypeError):
            continue
    return pos, out


ENDPOINT_V6 = re.compile(r'^([0-9A-Fa-f:.]+)\[(\d+)\]$')
AGE = re.compile(r'\bage (\d+):(\d{2}):(\d{2})\b')
# both halves of a TCP state in one of these: the connection is over, and pf only waits out its end
OVER = {'FIN_WAIT_2', 'TIME_WAIT', 'CLOSED'}


def endpoint(tok):
    """(address, port) from a `pfctl -ss` token: IPv4 address:port, IPv6 address[port]."""
    tok = tok.strip('()')
    m = ENDPOINT_V6.match(tok)
    if m:
        addr, port = m.group(1), m.group(2)
    elif tok.count(':') == 1 and '.' in tok:
        addr, port = tok.split(':', 1)
    else:
        return None
    try:
        return str(ipaddress.ip_address(addr)), int(port)
    except ValueError:
        return None


def states(text):
    """[(id, protocol, {(address, port)}, age in seconds or None, over)] from `pfctl -ss -vv`: both
    ends, and the one a translated state was translated from; over when the connection has ended."""
    out, cur = [], None
    for line in text.splitlines():
        if line and not line[0].isspace():
            words = line.split()
            ends = {e for e in (endpoint(t) for t in words[2:]) if e}
            halves = words[-1].split(':') if words else []
            cur = {'proto': words[1] if len(words) > 1 else '', 'ends': ends, 'age': None,
                   'over': bool(halves) and all(h in OVER for h in halves)}
            continue
        if cur is None:
            continue
        m = AGE.search(line)
        if m:
            cur['age'] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
        m = re.match(r'\s+id: ([0-9a-f]+)', line)
        if m:
            out.append((m.group(1), cur['proto'], cur['ends'], cur['age'], cur['over']))
            cur = None
    return out


def to_cut(events, all_states, now):
    """{state id: event}: the states of the connections the events name, made no later than the event
    and not yet over - a connection that has ended is not one cut."""
    out = {}
    for sid, proto, ends, age, over in all_states:
        if over:
            continue
        for ev in events:
            if ev['proto'] and proto != ev['proto']:
                continue
            if ev['src'] not in ends or ev['dst'] not in ends:
                continue
            if age is not None and ev['at'] is not None and now - age > ev['at'] + SLACK:
                continue    # made after the line: a later connection on the same ports
            out[sid] = ev
            break
    return out


def load(path, default):
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def save(path, data):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, indent=1, sort_keys=True)
    os.replace(tmp, path)


def rules_files(inputs=None):
    """The files RULES_INPUTS stand for, each folder by the files in it, in a fixed order."""
    out = []
    for top in RULES_INPUTS if inputs is None else inputs:
        if os.path.isdir(top):
            try:
                names = sorted(os.listdir(top))
            except OSError:
                names = []
            out += [p for p in (os.path.join(top, n) for n in names) if os.path.isfile(p)]
        else:
            out.append(top)
    return out


def rules_fingerprint(content=False, inputs=None):
    """A digest of what the rules Suricata loads are made of: every file's path with its size and time
    of change, or with content its bytes - so a rule update that writes the same rules again (OPNsense's
    does, every time) is told from a change. A file that is not there counts as such."""
    h = hashlib.sha256()
    for path in rules_files(inputs):
        h.update(path.encode('utf-8', 'replace') + b'\0')
        try:
            if content:
                with open(path, 'rb') as fh:
                    for block in iter(lambda: fh.read(1 << 20), b''):
                        h.update(block)
            else:
                st = os.stat(path)
                h.update(b'%d %d' % (st.st_size, st.st_mtime_ns))
        except OSError:
            h.update(b'-')
        h.update(b'\n')
    return h.hexdigest()


def read_scopes(fh):
    """{rule_key: scope} from the lines of Suricata's rules.json, one rule a line: match_policy.scope,
    or the scope of the rule's type where there is none (TYPE_SCOPE)."""
    out = {}
    for line in fh:
        try:
            r = json.loads(line)
            key = rule_key(int(r.get('gid') or 1), int(r['id']))
            policy = r.get('match_policy')
            scope = policy.get('scope') if isinstance(policy, dict) else None
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        scope = scope or TYPE_SCOPE.get(r.get('type'))
        if isinstance(scope, str):
            out[key] = scope
    return out


def rules_newest(inputs=None):
    """The time of the last change to what the rules are made of: RULES_INPUTS themselves, a folder's
    time moving when a file in it is added or removed, and the files in each folder; None if none is
    there."""
    newest = None
    for path in list(RULES_INPUTS if inputs is None else inputs) + rules_files(inputs):
        try:
            m = os.stat(path).st_mtime
        except OSError:
            continue
        newest = m if newest is None else max(newest, m)
    return newest


def seconds_of(text):
    """ps's elapsed time as seconds: etimes' decimal seconds, or etime's [[dd-]hh:]mm:ss; None if neither."""
    text = text.strip()
    if text.isdigit():
        return int(text)
    m = re.match(r'^(?:(\d+)-)?(?:(\d+):)?(\d+):(\d+)$', text)
    if not m:
        return None
    days, hours, minutes, secs = m.groups()
    return int(days or 0) * 86400 + int(hours or 0) * 3600 + int(minutes) * 60 + int(secs)


def suricatas():
    """[(seconds it has run, its resident memory in bytes)] for every Suricata process now - the IPS,
    and nothing of this script's, since an analysis is looked for only under its lock with none running;
    None when ps could not be read. Each column its own -o: FreeBSD's ps takes the rest of an argument
    after '=' as the header."""
    try:
        done = subprocess.run([PS, '-ax', '-o', 'etimes=', '-o', 'rss=', '-o', 'comm='], capture_output=True,
                              text=True, errors='replace', timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    out = []
    for line in (done.stdout or '').splitlines():
        parts = line.split(None, 2)
        if len(parts) != 3 or parts[2].strip() != 'suricata':
            continue
        age = seconds_of(parts[0])
        if age is not None and parts[1].isdigit():
            out.append((age, int(parts[1]) * 1024))     # ps's rss is in KiB
    return out


def memory():
    """(bytes free or reclaimable now, bytes of RAM), or (None, None) when sysctl does not say them: the
    free and inactive pages, and the ZFS ARC above its floor (c_min), which it gives back when memory
    runs short - on a box that has run a while the ARC holds most of what is not in use. -i: a box
    without ZFS has no arcstats."""
    try:
        done = subprocess.run([SYSCTL, '-i'] + list(MEMORY_OIDS), capture_output=True, text=True,
                              errors='replace', timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None, None
    vals = {}
    for line in (done.stdout or '').splitlines():
        name, sep, value = line.partition(':')
        if sep and value.strip().isdigit():
            vals[name.strip()] = int(value.strip())
    try:
        free = (vals['vm.stats.vm.v_free_count'] + vals['vm.stats.vm.v_inactive_count']) * vals['hw.pagesize']
        ram = vals['hw.physmem']
    except KeyError:
        return None, None
    arc, floor = vals.get('kstat.zfs.misc.arcstats.size'), vals.get('kstat.zfs.misc.arcstats.c_min')
    if arc is not None and floor is not None:
        free += max(0, arc - floor)
    return free, ram


def low_water(ram):
    """The bytes an analysis leaves free: RAM / LOW_WATER, never under LOW_WATER_MIN."""
    return max(LOW_WATER_MIN, (ram or 0) // LOW_WATER)


def peak_of_children():
    """The largest resident memory, in bytes, of a child this run has waited for: the analysis's, the
    others (ps, sysctl, nice's exec of Suricata is the same process) being small. None if not known."""
    try:
        import resource
        kib = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss    # KiB on FreeBSD and Linux
    except (ImportError, OSError, ValueError, AttributeError):
        return None
    return kib * 1024 if kib > 0 else None


def last_line(path):
    """The last line that is not blank in the last 64 KiB of path, at most 300 characters; '' if none."""
    try:
        with open(path, 'rb') as fh:
            fh.seek(0, os.SEEK_END)
            fh.seek(max(0, fh.tell() - 65536))
            text = fh.read().decode('utf-8', 'replace')
    except OSError:
        return ''
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[-1][:300] if lines else ''


def analyse(quick=None):
    """Suricata's engine analysis of the rules it loads, as a dict: scopes ({rule_key: scope}, or None when
    it failed), took (seconds), problem (what went wrong, or None), final (stopped for time or memory, or
    killed by a signal: the same rules are not tried again), changed (the rules changed while it ran, its
    result thrown away) and peak (its largest resident memory in bytes, or None).

    It is Suricata loading its configuration and rules as at its start, and stopping there: at the lowest
    priority, with ANALYSIS_DIR as its log directory (rules.json and rules_analysis.txt, only the warnings
    in that one) and as its data directory (where a dataset a rule saves would be written at its exit,
    rather than over the running Suricata's), the fast-pattern report off, the detection engine's grouping
    at its smallest (a rule's type is set from the rule alone, SignatureSetType() in
    src/detect-engine-build.c), and nothing to its syslog, where the running Suricata's lines are: what it
    says goes to a file there (not a pipe, which a long list of rules it refuses would fill), and its last
    line into the record when it fails. Looked at every POLL seconds: stopped after ANALYSIS_TIMEOUT, when
    the rules' quick fingerprint moves from quick, or when what is free falls under low_water(); and
    never left running when this stops for any other reason. An exit 0 with no rule read (no
    rules.json: Suricata writes a line a rule) is a map with nothing in it; one whose lines were not read
    is a failure. Both directories are removed after."""
    shutil.rmtree(ANALYSIS_DIR, ignore_errors=True)
    os.makedirs(ANALYSIS_DIR, mode=0o700)
    cmd = [NICE, '-n', '20', SURICATA, '-c', SURICATA_CONF, '--engine-analysis',
           '-l', ANALYSIS_DIR, '--data-dir', ANALYSIS_DIR,
           '--set', 'engine-analysis.rules=warnings-only', '--set', 'engine-analysis.rules-fast-pattern=no',
           '--set', 'detect.profile=low', '--set', 'detect.sgh-mpm-context=single',
           '--set', 'logging.outputs.0.syslog.enabled=no']
    out = {'scopes': None, 'took': 0.0, 'problem': None, 'final': False, 'changed': False, 'peak': None}
    console = os.path.join(ANALYSIS_DIR, 'console.txt')
    started = time.monotonic()
    proc = None
    try:
        try:
            with open(console, 'wb') as said:
                proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=said, stderr=subprocess.STDOUT)
        except (OSError, subprocess.SubprocessError, ValueError) as e:
            out['problem'] = 'could not be run: %s' % e
            out['took'] = time.monotonic() - started
            return out
        stop = None
        while True:
            try:
                rc = proc.wait(timeout=POLL)
                break
            except subprocess.TimeoutExpired:
                pass
            if time.monotonic() - started > ANALYSIS_TIMEOUT:
                stop = ('no answer in %d seconds' % ANALYSIS_TIMEOUT, True, False)
            elif quick is not None and rules_fingerprint() != quick:
                stop = ('the rules changed while it ran', False, True)
            else:
                free, ram = memory()
                if free is not None and free < low_water(ram):
                    stop = ('stopped with %d MiB free or reclaimable' % (free >> 20), True, False)
            if stop:
                proc.kill()
                proc.wait()
                break
        out['took'] = time.monotonic() - started
        out['peak'] = peak_of_children()
        tail = last_line(console)
        if stop:
            out['problem'], out['final'], out['changed'] = stop
            return out
        lines = [0]

        def counted(fh):
            for line in fh:
                if line.strip():
                    lines[0] += 1
                yield line
        try:
            with open(os.path.join(ANALYSIS_DIR, 'rules.json'), encoding='utf-8', errors='replace') as fh:
                scopes = read_scopes(counted(fh))
        except OSError:
            scopes = {}
        if rc < 0:
            out['problem'], out['final'] = 'killed by signal %d%s' % (-rc, (': ' + tail) if tail else ''), True
        elif rc != 0:
            out['problem'] = 'exited %d with %d rules read%s' % (rc, len(scopes), (': ' + tail) if tail else '')
        elif lines[0] and not scopes:
            out['problem'] = 'exited 0 with none of its %d lines read%s' % (lines[0], (': ' + tail) if tail else '')
        else:
            out['scopes'] = scopes
        return out
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait()
        shutil.rmtree(ANALYSIS_DIR, ignore_errors=True)


def retry_wait(failed):
    """Seconds before an analysis that failed on these rules is tried again - RETRY, doubled with each
    failure on them up to RETRY_MAX - or None: not until they change."""
    if failed.get('final'):
        return None
    tries = min(20, max(1, int(failed.get('tries') or 1)))
    return min(RETRY * 2 ** (tries - 1), RETRY_MAX)


def due(failed, now):
    wait = retry_wait(failed)
    return wait is not None and now - (failed.get('at') or 0) >= wait


def hours(seconds):
    n = max(1, int(round(seconds / 3600.0)))
    return '%d hour%s' % (n, '' if n == 1 else 's')


# Why an analysis waits, in a few words of this script's own (the summary is shown on XGS: Settings);
# those marked True are said in the XGS log, once for the same rules and the same reason.
WAITS = {
    'settle': ('the rules changed less than %d minutes ago' % (SETTLE // 60), False),
    'starting': ('Suricata started less than %d minutes ago' % (SETTLE // 60), False),
    'stopped': ('Suricata is not running', False),
    'processes': ("Suricata's processes could not be listed", True),
    'memory': ('too little memory free', True),
    'memory-unknown': ('the free memory could not be read', True),
    'changed': ('the rules changed while it ran', True),
}


def put_off(rec, kind, now, quick=None, content=None, detail=None):
    """The analysis put off for kind (WAITS): kept in the record, and said in the XGS log, only when the
    reason or the rules are new - not every minute."""
    old = rec.get('waiting') or {}
    if old.get('kind') != kind or old.get('content') != content:
        rec['waiting'] = {'kind': kind, 'since': int(now), 'fingerprint': quick, 'content': content}
        save(SCOPES, rec)
        if WAITS[kind][1]:
            log("Suricata's engine analysis of its rules put off: %s%s; looked at again every minute" % (
                WAITS[kind][0], (' (%s)' % detail) if detail else ''))
    return {'message': scopes_said(rec), 'waiting': kind}


def refresh_scopes(force=False):
    """--rule-scopes: Suricata's engine analysis run again when the rules it loads have changed in
    content, while Suricata's drops are cut; its scopes kept in SCOPES for the watch. A summary.

    Every minute the files' sizes and times (quick); their content only when those moved and have been
    left alone for SETTLE; the analysis only when the content moved, Suricata has run for SETTLE, and
    memory is free for it (memory(): as much as the running Suricata holds - or, with none running, as
    the last analysis took - and low_water() more). force (by hand) runs it whatever the rules, the
    setting, Suricata and the last failure, and is put off only for memory."""
    on, problem = drops_setting() or (False, 'config.xml could not be read')
    if not (on and not problem) and not force:
        return {'message': 'rule scopes: not read - ' + (problem or 'what the IPS drops is not cut')}
    os.makedirs(STATE_DIR, exist_ok=True)
    lock = open(ANALYSIS_LOCK, 'w')
    try:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return {'message': 'rule scopes: an analysis is running'}
        rec = load(SCOPES, {})
        failed = rec.get('failed') or {}
        made = 'made' in rec        # an analysis read, a map with no rule in it included
        now = time.time()
        quick = rules_fingerprint()
        if not force and made and rec.get('fingerprint') == quick:
            return {'message': scopes_said(rec)}
        if not force and failed.get('fingerprint') == quick and not due(failed, now):
            return {'message': scopes_said(rec)}
        # left alone for SETTLE: installRules.py has written them all, and the reload OPNsense sends
        # after it has had that long. A time ahead of the clock (set back since) does not hold it.
        newest = rules_newest()
        if not force and newest is not None and 0 <= now - newest < SETTLE:
            return put_off(rec, 'settle', now)
        waiting = rec.get('waiting') or {}
        if waiting.get('content') and waiting.get('fingerprint') == quick:
            content = waiting['content']        # put off on these rules before: not hashed again
        else:
            content = rules_fingerprint(content=True)
        if not force and made and rec.get('content') == content:
            rec['fingerprint'] = quick      # written again, the same rules: nothing to read
            rec.pop('waiting', None)
            save(SCOPES, rec)
            return {'message': scopes_said(rec)}
        if not force and failed.get('content') == content and not due(failed, now):
            failed['fingerprint'] = quick
            rec.pop('waiting', None)
            save(SCOPES, rec)
            return {'message': scopes_said(rec)}
        running = suricatas()
        if not force:
            if running is None:
                return put_off(rec, 'processes', now, quick, content)
            if not running:
                return put_off(rec, 'stopped', now, quick, content)
            if min(age for age, _rss in running) < SETTLE:
                return put_off(rec, 'starting', now, quick, content)
        need = max(rss for _age, rss in running) if running else (rec.get('peak') or failed.get('peak') or 0)
        free, ram = memory()
        if free is None:
            return put_off(rec, 'memory-unknown', now, quick, content)
        if free < need + low_water(ram):
            return put_off(rec, 'memory', now, quick, content, '%d MiB free or reclaimable, %d MiB needed' % (
                free >> 20, (need + low_water(ram)) >> 20))
        got = analyse(quick)
        now = int(time.time())
        if got['changed']:
            return put_off(rec, 'changed', now, None, content)
        if got['scopes'] is None:
            tries = (int(failed.get('tries') or 1) + 1) if failed.get('content') == content else 1
            rec['failed'] = {'fingerprint': quick, 'content': content, 'at': now, 'took': round(got['took'], 1),
                             'problem': got['problem'], 'tries': tries, 'final': got['final'],
                             'peak': got['peak'] or failed.get('peak')}
            rec.pop('waiting', None)
            save(SCOPES, rec)
            wait = retry_wait(rec['failed'])
            log("Suricata's engine analysis of its rules failed, the rules' scopes not read: %s; %s" % (
                got['problem'], 'not again until the rules change' if wait is None
                else 'again in %s or when the rules change' % hours(wait)))
            return {'message': scopes_said(rec)}
        scopes = got['scopes']
        by = {}
        for key, scope in scopes.items():
            by.setdefault(scope, []).append(key)
        rec = {'fingerprint': quick, 'content': content, 'made': now, 'took': round(got['took'], 1),
               'rules': len(scopes), 'scopes': {s: sorted(keys) for s, keys in by.items()},
               'peak': got['peak'] or rec.get('peak')}
        save(SCOPES, rec)
        log("the rules' scopes read from Suricata's engine analysis in %d s%s: %d rules%s" % (
            round(got['took']), (', %d MiB at most' % (got['peak'] >> 20)) if got['peak'] else '',
            len(scopes), ''.join(', %d %s' % (len(by[s]), s) for s in sorted(by))))
        return {'message': scopes_said(rec), 'rules': len(scopes)}
    finally:
        lock.close()


def load_scopes():
    """{rule_key: scope} from SCOPES, and the record without them."""
    rec = load(SCOPES, {})
    scopes = {}
    for scope, keys in (rec.pop('scopes', None) or {}).items():
        if isinstance(keys, list):
            for key in keys:
                scopes[key] = scope
    return scopes, rec


def scopes_said(rec):
    """The state of the rules' scopes in a few words, for the summary (shown on XGS: Settings after
    an apply, so never with Suricata's own words in it: those are in the XGS log and in SCOPES)."""
    failed = rec.get('failed') or {}
    if rec.get('made'):
        text = "rule scopes from Suricata's analysis of %s UTC (%d rules)" % (
            time.strftime('%Y-%m-%d %H:%M', time.gmtime(rec['made'])), rec.get('rules', 0))
        if failed.get('at', 0) > rec['made']:
            text += ", its analysis of the rules since failed (the XGS log says why)"
    elif failed:
        text = ("rule scopes not read, Suricata's analysis failed (the XGS log says why): "
                "only TCP cut, not Suricata's event rules")
    else:
        text = "rule scopes not read yet: only TCP cut, not Suricata's event rules"
    kind = (rec.get('waiting') or {}).get('kind')
    if kind in WAITS:
        text += '; a new analysis waits: ' + WAITS[kind][0]
    return text


class Watch:
    """One reading of the log at a time, with where the last one stopped kept in memory and saved
    when something was cut and at the end - not every two seconds."""

    def __init__(self):
        self.status = load(STATUS, {})
        self.config_mtime = None
        self.known = False      # whether the settings have been read
        self.listed, self.problem, self.bad = [], None, []
        self.drops, self.drops_problem = False, None
        self.scopes, self.scopes_rec, self.scopes_mtime = {}, {}, None

    def reload(self):
        try:
            m = os.stat(CONFIG).st_mtime
        except OSError:
            m = None
        if m != self.config_mtime:
            found, drops = settings(), drops_setting()
            if found and drops:         # else what is known stands, and the next look reads it again
                self.config_mtime = m
                self.listed, self.problem, self.bad = found
                self.drops, self.drops_problem = drops
                self.known = True
        # the rules' scopes, while Suricata's drops are cut: read again when --rule-scopes has
        # written them
        if not (self.drops and not self.drops_problem):
            self.scopes, self.scopes_rec, self.scopes_mtime = {}, {}, None
            return
        try:
            m = os.stat(SCOPES).st_mtime_ns
        except OSError:
            m = -1
        if m != self.scopes_mtime:
            self.scopes_mtime = m
            self.scopes, self.scopes_rec = load_scopes()

    def once(self):
        self.reload()
        if not self.known:
            # The record stays as it is: by one that says nothing is listed, the next look would take
            # every fingerprint for a new one and go through the log from its start again.
            return {'run': int(time.time()), 'listed': 0, 'read': 0, 'matched': 0, 'cut': 0,
                    'error': 'config.xml could not be read'}
        st = self.status
        listed = self.listed
        before = set(st.get('listed', []))
        summary = {'run': int(time.time()), 'listed': len(listed), 'read': 0, 'matched': 0, 'cut': 0}
        # Suricata's drops are read only while they are cut and the Intrusion Detection runs in IPS
        # mode, and only those logged since the save that made it so - config.xml's time, which is
        # read when the watch sees it on: cron's next minute, or the settings page's apply at once -
        # two minutes back at most, should the watch's own record have gone. Until 2026-11-14 it took
        # every blocked alert since the log's last reading, so turning it on cut connections Suricata
        # had blocked long before that and were still open.
        drops = self.drops and not self.drops_problem
        if drops and not st.get('drops_since'):
            now = time.time()
            st['drops_since'] = min(now, max(self.config_mtime or 0, now - 120))
        elif not drops:
            st.pop('drops_since', None)
        if not listed and not drops:
            st['listed'] = []
            return summary
        fresh = [f for f in listed if f not in before]
        try:
            info = os.stat(EVE)
        except OSError:
            summary['error'] = 'no Suricata log at ' + EVE
            return summary
        same_file = st.get('inode') == info.st_ino and st.get('offset', 0) <= info.st_size
        known = st.get('offset', 0) if same_file else 0
        start = 0 if fresh else known
        if start >= info.st_size:
            st['listed'] = listed
            return summary
        with open(EVE, 'rb') as fh:
            fh.seek(start)
            end, events = tls_events(fh, drops=drops)
        summary['read'] = len(events)
        want = set(listed)
        matched = [e for e in events if e['ja4'] in want and (e['ja4'] in fresh or e['offset'] >= known)]
        # a drop only once: from where the last reading stopped, never again with a fresh fingerprint;
        # logged since the watch began; and only one that is a cut (drop_left), counted by why not
        since = st.get('drops_since') or 0
        new_drops = [e for e in events if e.get('drop') is not None and e['offset'] >= known
                     and e['at'] is not None and e['at'] >= since]
        why_left = {}
        for e in new_drops:
            why = drop_left(e, self.scopes)
            if why:
                why_left[why] = why_left.get(why, 0) + 1
            else:
                matched.append(e)
        if why_left:
            summary['drops_left'] = sum(why_left.values())
            st['drops_left'] = st.get('drops_left', 0) + summary['drops_left']
            totals_left = st.setdefault('drops_left_why', {})
            for why, n in why_left.items():
                totals_left[why] = totals_left.get(why, 0) + n
        summary['matched'] = len(matched)
        read_to = {'inode': info.st_ino, 'offset': end, 'listed': listed}
        if not matched:
            st.update(read_to)
            return summary
        # Where the reading stopped is kept only once pf's states are read: until 2026-11-06 it moved
        # first, and a failed read lost those connections for good. Now the same lines are read again.
        # The time the states are listed at: their ages are counted back from it. Until 2026-11-14 it
        # was read after the listing and its parsing, and on a large table a connection made just
        # before its log line was taken for a later one and not cut.
        listed_at = time.time()
        try:
            done = subprocess.run([PFCTL, '-ss', '-vv'], capture_output=True, text=True, errors='replace', timeout=120)
            if done.returncode != 0:
                raise OSError('pfctl -ss exited %d' % done.returncode)
            text = done.stdout
        except (OSError, subprocess.SubprocessError):
            summary['error'] = 'pfctl -ss could not be read'
            log(f"{len(matched)} connection{'' if len(matched) == 1 else 's'} with a listed fingerprint "
                "not cut: pfctl -ss could not be read; again at the next reading")
            return summary
        st.update(read_to)
        all_states = states(text)
        cuts = to_cut(matched, all_states, listed_at)
        # On the coprocessor first, at once and both ways, when "Cut in hardware" is on: every
        # connection both of whose ends belong to one state being cut, as pf names them - original
        # and translated - so a translated connection is found by either side's addresses. Each
        # state's ends are kept apart (hwdrop.drop_ends): until 2026-11-06 they were one set; and with
        # its protocol, where the table says it (the XGS 3300's), since 2026-11-14.
        groups = [(proto, st_ends) for sid, proto, st_ends, _age, _over in all_states if sid in cuts]
        summary['dropped'] = hwdrop.drop_ends(groups) if groups else 0
        per_conn = {}
        totals = st.setdefault('totals', {})
        for sid, ev in cuts.items():
            r = subprocess.run([PFCTL, '-k', 'id', '-k', sid], capture_output=True, timeout=30)
            if r.returncode != 0:
                continue
            summary['cut'] += 1
            key = (ev['ja4'] or 'IPS drop (signature %d)' % ev['drop'], ev['src'], ev['dst'])
            per_conn[key] = per_conn.get(key, 0) + 1
        for (fp, src, dst), n in per_conn.items():
            if fp.startswith('IPS drop'):
                st['drops_cut'] = st.get('drops_cut', 0) + 1
            else:
                totals[fp] = totals.get(fp, 0) + 1
            log(f"{fp}: {fmt(src)} -> {fmt(dst)} cut ({n} state{'' if n == 1 else 's'})"
                + (f", {summary['dropped']} dropped in hardware first" if summary.get('dropped') else ''))
        summary['connections'] = len(per_conn)
        if per_conn:
            self.save()
        return summary

    def message(self, summary):
        if 'error' in summary:
            text = summary['error']
        elif not self.listed:
            text = 'no fingerprint listed'
        else:
            n = len(self.listed)
            text = (f"{n} fingerprint{'' if n == 1 else 's'} listed, "
                    f"{summary.get('connections', 0)} connection{'' if summary.get('connections', 0) == 1 else 's'} cut now, "
                    f"{sum(self.status.get('totals', {}).get(f, 0) for f in self.listed)} in all")
        if self.listed and self.problem:
            text += ' - ' + self.problem
        if self.bad:
            text += ' - not a JA4 fingerprint: ' + ', '.join(self.bad[:3])
        if self.drops:
            text += '; what the IPS drops: %d connection%s cut in all' % (
                self.status.get('drops_cut', 0), '' if self.status.get('drops_cut', 0) == 1 else 's')
            if self.status.get('drops_left'):
                why = self.status.get('drops_left_why') or {}
                text += ', %d drop%s not cut%s' % (
                    self.status['drops_left'], '' if self.status['drops_left'] == 1 else 's',
                    ' (%s)' % ', '.join('%s: %d' % (w, why[w]) for w in sorted(why)) if why else '')
            if self.drops_problem:
                text += ' - ' + self.drops_problem
            else:
                text += '; ' + scopes_said(self.scopes_rec)
        return 'cut by TLS fingerprint: ' + text

    def save(self):
        save(STATUS, self.status)


def fmt(end):
    addr, port = end
    return f'[{addr}]:{port}' if ':' in addr else f'{addr}:{port}'


def seen(limit=50):
    """The fingerprints in the log now, the most frequent first."""
    counts, last = {}, {}
    try:
        with open(EVE, 'rb') as fh:
            _, events = tls_events(fh)
    except OSError:
        return {'message': 'no Suricata log at ' + EVE, 'seen': []}
    for e in events:
        counts[e['ja4']] = counts.get(e['ja4'], 0) + 1
        last[e['ja4']] = e
    rows = sorted(counts, key=lambda f: (-counts[f], f))[:limit]
    return {'seen': [{'ja4': f, 'connections': counts[f], 'last': f"{fmt(last[f]['src'])} -> {fmt(last[f]['dst'])}"}
                     for f in rows]}


def main(argv):
    if '--status' in argv:
        print(json.dumps(load(STATUS, {}), sort_keys=True))
        return 0
    if '--seen' in argv:
        print(json.dumps(seen(), indent=1))
        return 0
    if '--rule-scopes' in argv:
        try:
            print(json.dumps(refresh_scopes(force='--force' in argv), sort_keys=True))
        except Exception as e:      # never fail cron
            log(f'rule scopes: stopped - {e}')
            print(json.dumps({'message': f'rule scopes: stopped - {e}'}))
        return 0
    seconds = 0
    if '--for' in argv:
        try:
            seconds = max(0, int(argv[argv.index('--for') + 1]))
        except (IndexError, ValueError):
            seconds = 0
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        lock = open(LOCK, 'w')
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            # the minute's watcher is reading: it takes a changed list within two seconds
            last = load(STATUS, {}).get('last', {})
            print(json.dumps({'message': last.get('message', 'cut by TLS fingerprint: watched every two seconds'),
                              'cut': 0}))
            return 0
        w = Watch()
        until = time.monotonic() + seconds
        cut = conns = 0
        while True:
            summary = w.once()
            cut += summary['cut']
            conns += summary.get('connections', 0)
            if w.known and not w.listed and not (w.drops and not w.drops_problem) and seconds:
                break       # nothing to watch: the next minute's run looks again
            if time.monotonic() + EVERY > until:
                break
            time.sleep(EVERY)
        summary['cut'], summary['connections'] = cut, conns
        summary['message'] = w.message(summary)
        w.status['last'] = summary
        w.save()
        print(json.dumps(summary, sort_keys=True))
    except Exception as e:      # never fail the caller: cron or the settings page
        log(f'stopped: {e}')
        print(json.dumps({'message': f'cut by TLS fingerprint: stopped - {e}', 'cut': 0}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
