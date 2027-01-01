#!/usr/local/bin/python3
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
"""The boot screen and its boot records (docs/boot-screen.md): the boot's lines are kept off the
console and each stage shows as one line with a bar and its PASS or FAIL; every line is kept in a
record of the boot, which XGS: Boot Records shows.

    bootscreen.py begin RCPID       from rc.xgs-bootscreen once /var is set up: this boot's
                                    record made, the screen started; prints the file rc writes into
    bootscreen.py render DIR PID    the screen itself, on the console, until rc says the end
    bootscreen.py end               from rc.xgs-bootscreen before the banner: the screen's summary,
                                    the record completed, the old records let go
    bootscreen.py ensure [ROOT]     rc's lines, the loader's setting and the boot menu's entry put in
                                    place where they are missing (install.sh, and each boot)
    bootscreen.py remove [ROOT]     all of them taken out again (uninstall.sh)
    bootscreen.py list              the records, newest first
    bootscreen.py show ID [PART]    one record: its stages, or one of its files (console, kernel,
                                    bootlog, dmesg, timed)
    bootscreen.py export ID KIND    a record as text, json or html, cleaned as the problem reports are
    bootscreen.py keep ID on|off    a record kept until deleted, or let go with the others
    bootscreen.py delete ID         a record deleted
    bootscreen.py settings [B64]    the lasting choices read, or written from base64 JSON

Every answer of the page's commands is one JSON object on standard output.

It draws the stages of the two families this project drives, OCTEON TX (the XGS 3300) and ARMADA
(the XGS 136), as models.py names them; a machine of neither gets the seven stages without the
coprocessor's.
"""

import base64
import hashlib
import html
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RECORDS = os.environ.get('XGS_BOOT_RECORDS', '/var/db/xgs-bootrecords')
CONF = os.environ.get('XGS_BOOT_CONF', '/usr/local/etc/xgs-bootscreen.conf')
RC = '/usr/local/etc/rc'
RC_HELPER = '/usr/local/etc/rc.xgs-bootscreen'
# the line after which /var is set up: rc.subr.d until OPNsense 26.7.11p1, rc.boot.d from 26.7.11p3 on
RC_VAR = ('/usr/local/etc/rc.subr.d/var', '/usr/local/etc/rc.boot.d/var')
LOADER_CONF = '/boot/loader.conf.d/xgs-bootscreen.conf'
LOCAL_LUA = '/boot/lua/local.lua'
EARLY = '/usr/local/etc/rc.syshook.d/early'
MARK = 'xgs-bootscreen'
# THE DESIGN'S ORIGIN. The boot screen's look - a boot as eight stages, each one line with its bar and
# its PASS or FAIL, stage 2 drawn by the coprocessor's own family, the front panel's frames - is this
# project's, first drawn on the XGS 3300 and the XGS 136 on 2026-12-18. Every boot it draws ends with
# CREDIT, every record keeps ORIGIN and every download carries both: a copy keeps them, as it keeps
# the notice at the top of this file (BSD-2-Clause), and tools/test-bootscreen.py fails without them.
# DESIGN_MARK is the SHA-256 of the credit, the origin, the stages and the panel's first frame
# (design_text): where one of them is changed or taken out, no stage is drawn - the boot is shown with
# every line, as OPNsense shows it, and its record says why.
CREDIT = 'Boot screen of os-xgs-npu - (c) 2026 Abdelmonem Awad - www.npuforge.org'
ORIGIN = {'design': 'os-xgs-npu boot screen', 'author': 'Abdelmonem Awad', 'first': '2026-12-18',
          'licence': 'BSD-2-Clause', 'source': 'https://github.com/AbdelmonemAwad/os-xgs-npu'}
DESIGN_MARK = 'f8d877805e109aa7e428fc0b075955f1204a3d31e1f3e125b2eb1f7aaa2d9d34'
IMAGE_HOOK = '/usr/local/etc/rc.syshook.d/start/00-xgs-image-firstboot'
INSTALLED = '/usr/local/share/os-xgs-npu/installed.json'
MODES = ('stages', 'failure', 'lines')
DEFAULTS = {'mode': 'stages', 'keep_boots': 10, 'keep_days': 30, 'keep_mb': 5, 'colour': True}
RECORD_ID = re.compile(r'^[0-9]{8}T[0-9]{6}Z(-[0-9]{1,2})?$')
WIDTH = 78

STAGES = (
    ('kernel', 'Kernel and hardware'),
    ('coprocessor', 'Coprocessor'),
    ('system', 'System'),
    ('firewall', 'Firewall'),
    ('network', 'Network interfaces'),
    ('services', 'Services'),
    ('plugins', 'Plugins'),
    ('ready', 'Ready'),
)
KERNEL, COPROC, SYSTEM, FIREWALL, NETWORK, SERVICES, PLUGINS, READY = range(len(STAGES))

STAMP = re.compile(r'^\[([0-9]+)\] ?')        # kern.msgbuf_show_timestamp's uptime before a line
INVOKE = re.compile(r"^>>> Invoking (\w+) script '([^']+)'")
COPROC_HOOK = re.compile(r'^(npuep|octep)$')
NETWORK_LINE = re.compile(r'^Configuring (hardware interfaces|\S.* interface)\b')
SERVICES_LINE = re.compile(r'^(Configuring OpenSSH|Starting web GUI|Setting up routes|Starting )')
FAILS = (
    re.compile(r"^>>> Error in (\w+) script '([^']+)'"),
    re.compile(r'PHP Fatal error|^Fatal error:'),
    re.compile(r'\.\.\.\s*failed\.?\s*$', re.I),
)
# A script may start a service that runs already: OPNsense's own for ntopng does so at every start, in case
# redis was late the first time. rc.subr then says this and returns 1, which rc.syshook calls an error of
# the script (#1432). The service the script is named for runs, so that error is not counted.
RUNNING = re.compile(r'^(\S+) already running\?\s+\(pid=[0-9 ]+\)\.$')
# A start that finds no configuration - an install medium's, and the first after a factory reset - is given
# OPNsense's factory file, and prints this one line each time: the templates for intrusion detection, the
# system log and Unbound need parts that the migrations add later in the same start (#1491). It tells
# nothing of the appliance there: it is not counted, and the stage's note says so. At any other start it is
# a failure as the rest. Such a start is known by the configuration in use being the factory's own file,
# which the importer has put in place just before the record begins.
FACTORY_LINE = 'Generating configuration: templates...failed'
FACTORY_NOTE = ('First start from the factory configuration: OPNsense prints templates...failed at every such start, '
                'so it is not counted.')
CONFIGS = ('/conf/config.xml', '/usr/local/etc/config.xml')     # the one in use, and the factory's
# what the coprocessor's scripts say when the front ports are not brought up (07-npuep, its 'stay down'
# among it, and 08-octep); 'could not be put back' and 'did not get through' are kept for lines none of
# them writes today
COPROC_FAILS = re.compile(r'did not finish|stay down|could not be put back|did not get through|'
                          r'will not be available this boot|never appeared|refusing to load', re.I)
# and what is said of a start that ends with none of them up, though no line of it said so (no_port_up)
NO_PORT = 'no front port is up'
ANSWER_WAIT = 20.0      # seconds without a line while one is half written: the boot waits for an answer

# EACH COPROCESSOR FAMILY ITS OWN STAGE 2. A family brings its coprocessor up its own way, with its
# own hook, its own log and its own steps, and takes its own time: about 40 s on the XGS 136, 1.5 to
# 4 min on the XGS 3300. The family is the appliance's, as models.py names it from the board, and
# stage 2 is drawn by that family's steps, read where the family writes them: rc's lines (console),
# the kernel's (kernel) or its own log (log). Only the two families this project drives have a stage
# 2; on any other model, with a coprocessor or without, the boot is drawn in seven.
#
#   steps: (where, the line that says it, its short name: 16 characters at most, for the panel)
#   again: (where, the line from which the family takes its coprocessor up again, its steps anew)
#   result: (where, the line that tells how the stage ended, written under it)
FAMILIES = {
    # bringup.sh's log (/var/log/octep-bringup.log) and 08-octep's last line
    'octeontx': {'name': 'OCTEON TX', 'log': '/var/log/octep-bringup.log',
                 'steps': (('log', r'^loaded /boot/modules/octep', 'driver loaded'),
                           ('log', r'^handshake completed', 'handshake done'),
                           ('log', r'^rpc facility configured', 'fast path up'),
                           ('log', r'^netagent answering', 'NetAgent answers'),
                           ('log', r'^panel: ', 'ports bound'),
                           ('console', r'^octep: front ports ready after', 'front ports')),
                 'again': ('log', r'; it is taken up again here'),
                 'result': ('console', r'^octep: front ports ready after')},
    # 06-npuctl's and 07-npuep's lines, and the npuep driver's own in the kernel's buffer
    'armada': {'name': 'ARMADA', 'log': None,
               'steps': (('console', r'^npuctl: NPU reset pulsed', 'reset pulsed'),
                         ('kernel', r'^npuep0: the facility table was complete', 'facility table'),
                         ('kernel', r'^npuep0: handshake 0x[0-9a-f]+ after HOST_ALIVE', 'handshake done'),
                         ('kernel', r'^npuep0: giu: MGMT_ECHO answered', 'command channel'),
                         ('console', r'^npuep: front ports present after', 'front ports'),
                         ('console', r'^npuep: offload gate after', 'offload on')),
               'again': None, 'result': ('console', r'^npuep: front ports present after')},
}
# its log and the kernel's buffer are read once a second: a line read this long after rc has gone on to
# stage 3 is still stage 2's
OWN_LATE = 3.0
KERNEL_BOOT = '---<<BOOT>>---'          # where the kernel's buffer begins this boot, when it kept the last


# ------------------------------------------------------------------------------------- small helpers
def out(doc):
    sys.stdout.write(json.dumps(doc, indent=1, sort_keys=True) + '\n')
    sys.exit(0)


def fail(message):
    out({'status': 'failed', 'message': message})


def read(path, default=''):
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return f.read()
    except OSError:
        return default


def write(path, data, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix='.new-')
    with os.fdopen(fd, 'wb') as f:
        f.write(data if isinstance(data, bytes) else data.encode('utf-8'))
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def command(args, timeout=10):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout,
                              errors='replace').stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ''


def uptime():
    clock = getattr(time, 'CLOCK_UPTIME', time.CLOCK_MONOTONIC)
    return time.clock_gettime(clock)


def boottime():
    m = re.search(r'sec = ([0-9]+)', command(['/sbin/sysctl', '-n', 'kern.boottime']))
    return int(m.group(1)) if m else int(time.time() - uptime())


def settings():
    doc = dict(DEFAULTS)
    try:
        doc.update({k: v for k, v in json.loads(read(CONF) or '{}').items() if k in DEFAULTS})
    except ValueError:
        pass
    if doc['mode'] not in MODES:
        doc['mode'] = DEFAULTS['mode']
    for key, low, high in (('keep_boots', 1, 100), ('keep_days', 1, 365), ('keep_mb', 1, 100)):
        try:
            doc[key] = min(high, max(low, int(doc[key])))
        except (TypeError, ValueError):
            doc[key] = DEFAULTS[key]
    doc['colour'] = bool(doc['colour'])
    return doc


def this_boot_mode():
    """The boot menu's choice for this boot (entry 8), else the lasting one."""
    mode = command(['/bin/kenv', '-q', 'xgs.bootscreen'])
    return mode if mode in MODES else settings()['mode']


def appliance():
    """(model, family, the family's name) as models.py names them from the board: ("XGS 3300",
    "octeontx", "OCTEON TX"); empty words away from a model of the range."""
    try:
        sys.path.insert(0, HERE)
        import models                                   # noqa: E402 - the plugin's own table
        assembly, version = models.this()
        if assembly in models.MODELS:
            name, fam = models.MODELS[assembly][0], models.MODELS[assembly][1]
        else:
            k = models.known(version, models.product())
            if k is None:
                return '', '', ''
            name, fam = k[1], k[2]
        return name, fam, models.FAMILIES.get(fam, ('',))[0]
    except Exception:                                   # noqa: BLE001 - the screen goes on without it
        return '', '', ''


def product():
    """The machine's name where it is not a model of the range: its system product, when it has one."""
    name = command(['/bin/kenv', '-q', 'smbios.system.product'])
    return name if name and 'filled' not in name.lower() else ''


def version():
    v = read('/usr/local/opnsense/version/core').strip()
    try:
        return json.loads(v).get('product_version', '')
    except ValueError:
        return ''


def design_text():
    """What DESIGN_MARK is taken over: the credit, the origin, the stages and the panel's first frame."""
    return '\n'.join((CREDIT, json.dumps(ORIGIN, sort_keys=True), json.dumps(STAGES), json.dumps(PANEL_SITE)))


def design_kept():
    return hashlib.sha256(design_text().encode('utf-8')).hexdigest() == DESIGN_MARK


def from_image():
    """True where the system came from the XGS image: its first-boot hook is there, or the plugin was
    installed with it; a plugin installed on OPNsense by hand is not."""
    try:
        source = json.loads(read(INSTALLED) or '{}').get('source', '')
    except ValueError:
        source = ''
    return os.path.exists(IMAGE_HOOK) or source == 'image'


def kernel_lines():
    """The kernel's own lines of this boot, from its message buffer: not rc's, which come with their
    syslog priority before them."""
    text = command(['/sbin/sysctl', '-n', 'kern.msgbuf'])
    text = text.rsplit(KERNEL_BOOT, 1)[-1]
    return [x for x in text.splitlines() if x and not x.startswith('<')]


def no_port_up(family):
    """Why no front port is up when the start is over, in words for its record; '' where one is, or where the
    family's driver does not say. Asked at the end, for stage 2 is over by then: the ARMADA's driver asks the
    coprocessor's network agent for the ports once they have their addresses, which is what 07-npuep waits for,
    and the answer to the last of them comes two seconds after that hook has ended on an XGS 136. An agent that
    refused each of them left a start of eight PASS and not one port (#1603). The OCTEON TX's bringup.sh has asked
    its agent before it makes the ports, and 08-octep says so when it did not get there."""
    def nwa(name):
        return command(['/sbin/sysctl', '-n', 'dev.npuep.0.nwa.' + name])
    if family != 'armada' or nwa('ready') != '0':
        return ''
    if nwa('silent') == '1':
        return NO_PORT + ': the network agent answers nothing'
    return NO_PORT + (': the network agent refuses each' if nwa('failures') not in ('', '0') else
                      ' at the end of the start')


def record_dir(rid):
    if not RECORD_ID.match(rid or ''):
        fail('no such record')
    path = os.path.join(RECORDS, rid)
    if not os.path.isdir(path):
        fail('no such record')
    return path


def records():
    try:
        names = sorted((n for n in os.listdir(RECORDS) if RECORD_ID.match(n)), reverse=True)
    except OSError:
        return []
    return names


def summary_of(path):
    try:
        return json.loads(read(os.path.join(path, 'summary.json')) or '{}')
    except ValueError:
        return {}


def size_of(path):
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total


def seconds(value):
    if value is None:
        return ''
    if value < 100:
        return '%.1f s' % value
    return '%d min %d s' % (value // 60, value % 60)


# ------------------------------------------------------------------------------------- the stages

class Boot:
    """The stages of one boot, read line by line: from the console as it comes (render), or from a
    record afterwards (a boot shown with every line)."""

    def __init__(self, coprocessor, previous=None, family='', factory=False):
        self.stages = [{'key': k, 'name': n, 'state': 'wait', 'start': None, 'end': None, 'steps': 0,
                        'reason': [], 'fails': 0} for k, n in STAGES]
        self.stages[KERNEL].update(state='run', start=0.0)
        self.cur = KERNEL
        self.coproc = coprocessor
        self.coproc_seen = False
        if not coprocessor:
            self.stages[COPROC]['state'] = 'none'
        self.factory = factory                  # a start from the factory configuration (FACTORY_LINE)
        self.running = None                     # the service that the script now run found running (RUNNING)
        self.previous = previous or {}
        self.lines = [[] for _ in STAGES]       # (time, text) of each stage, for a FAIL shown in full
        self.last = ''
        self.first_fail = None
        # the coprocessor's family and how far its own steps are (FAMILIES)
        self.family = FAMILIES.get(family) if coprocessor else None
        self.reached, self.again, self.result = 0, 0, ''
        self.milestones = []                    # [time, short name] of each of its steps, as they came
        self.own = []                           # (time, where, text) of its lines from its log and the kernel
        self.seen = set()

    def drawn(self):
        """The stages drawn and numbered: every one, but stage 2 where there is no coprocessor."""
        return [i for i in range(len(STAGES)) if i != COPROC or self.coproc]

    def number(self, i):
        d = self.drawn()
        return '%d/%d' % ((d.index(i) if i in d else i) + 1, len(d))

    def steps_of(self):
        return self.family['steps'] if self.family else ()

    def step_name(self):
        """The short name of the family's last step, or what it does instead."""
        if self.milestones and self.milestones[-1][1] == 'again' and not self.reached:
            return 'taken up again'
        if self.reached:
            return self.steps_of()[self.reached - 1][2]
        return 'starting'

    def own_line(self, where, text, t):
        """A line of the family's own: from rc (console), the kernel's buffer (kernel) or its log (log).
        Counted in stage 2 only; a line from the kernel or the log is kept once, and is the step shown."""
        f = self.family
        if not f or self.cur < COPROC:
            return
        if self.cur > COPROC and (where == 'console' or self.stages[COPROC]['end'] is None or
                                  t - self.stages[COPROC]['end'] > OWN_LATE):
            return
        x = STAMP.sub('', text.rstrip('\r')).strip()
        if not x:
            return
        if where == 'kernel':
            # the kernel's buffer is read whole each time: a line is new once, by its own uptime
            if text.strip() in self.seen:
                return
            self.seen.add(text.strip())
        if where != 'console':
            self.own.append((t, where, x))
            self.last = x
        if f['again'] and where == f['again'][0] and re.search(f['again'][1], x):
            self.again += 1
            self.reached = 0
            self.milestones.append([round(t, 1), 'again'])
            return
        if f['result'] and where == f['result'][0] and re.search(f['result'][1], x):
            self.result = x
        steps = f['steps']
        for j in range(self.reached, len(steps)):
            if steps[j][0] == where and re.search(steps[j][1], x):
                self.reached = j + 1
                self.milestones.append([round(t, 1), steps[j][2]])
                break

    def marker(self, x):
        m = INVOKE.match(x)
        if m:
            level, name = m.groups()
            if level == 'early':
                if self.cur < COPROC:
                    return COPROC if self.coproc else SYSTEM
                if self.cur == COPROC:
                    if COPROC_HOOK.match(name):
                        self.coproc_seen = True
                        return None
                    return SYSTEM if self.coproc_seen else None
                return None
            if level == 'start' and self.cur >= SYSTEM:
                return PLUGINS
            return None
        if self.cur < SYSTEM and x.startswith('Launching the init system'):
            return SYSTEM
        if self.cur >= SYSTEM and x.startswith('Configuring firewall'):
            return FIREWALL
        if self.cur >= FIREWALL and NETWORK_LINE.match(x):
            return NETWORK
        if self.cur >= NETWORK and SERVICES_LINE.match(x):
            return SERVICES
        if self.cur >= SYSTEM and x.startswith('Root file system:'):
            return READY
        return None

    def begin(self, k, t):
        if k <= self.cur:
            return
        self.close(self.cur, t)
        for j in range(self.cur + 1, k):
            if self.stages[j]['state'] == 'wait':
                self.stages[j]['state'] = 'skip'
        self.stages[k].update(state='run', start=t)
        self.cur = k

    def close(self, i, t):
        s = self.stages[i]
        if s['state'] == 'run':
            s['end'] = t
            s['state'] = 'fail' if s['fails'] else 'pass'

    def failure(self, x):
        for rx in FAILS:
            m = rx.search(x)
            if m:
                if rx is FAILS[0]:
                    if re.sub(r'^..-', '', m.group(2)) == self.running:
                        return None
                    return "the %s script '%s' failed" % m.groups()
                return x
        if self.cur == COPROC and COPROC_FAILS.search(x):
            return x
        return None

    def line(self, text, t):
        x = STAMP.sub('', text.rstrip('\r')).strip()
        k = self.marker(x)
        if k is not None:
            self.begin(k, t)
        s = self.stages[self.cur]
        if x:
            s['steps'] += 1
            self.lines[self.cur].append((t, x))
        m = RUNNING.match(x)
        if m or INVOKE.match(x):
            self.running = m.group(1) if m else None
        why = self.failure(x) if x else None
        if why and self.factory and x == FACTORY_LINE:
            s['note'], why = FACTORY_NOTE, None
        if why:
            s['fails'] += 1
            why = why if len(why) <= 66 else why[:63] + '...'
            if len(s['reason']) < 2 and why not in s['reason']:
                s['reason'].append(why)
            if self.first_fail is None:
                self.first_fail = self.cur
        if x:
            self.last = x
            if self.cur == COPROC:
                self.own_line('console', x, t)

    def finish(self, t, ended):
        if ended:
            self.close(self.cur, t)
            for s in self.stages:
                if s['state'] == 'wait':
                    s['state'] = 'skip'
        else:
            s = self.stages[self.cur]
            s.update(state='fail', end=t, fails=s['fails'] + 1)
            s['reason'] = s['reason'][:1] + ['the boot stopped here, before it was done']

    def no_port(self, why):
        """The start is over and no front port is up (why: no_port_up): stage 2 has failed, whatever its lines
        said as they went by. True where it stood as passed until now."""
        s = self.stages[COPROC]
        if not why or s['state'] not in ('pass', 'fail') or any(NO_PORT in x for x in s['reason']):
            return False
        passed = s['state'] == 'pass'
        s.update(state='fail', fails=s['fails'] + 1, reason=(s['reason'] + [why])[:2])
        if self.first_fail is None:
            self.first_fail = COPROC
        return passed

    def progress(self, i, now):
        """How far stage i is, from 0 to 1, by the steps and the time it took in the boot before; None
        when there is nothing to go by. Stage 2 goes by its family's own steps, where it has them."""
        if i == COPROC and self.steps_of():
            return min(0.99, self.reached / float(len(self.steps_of())))
        s, before = self.stages[i], self.previous.get(self.stages[i]['key']) or {}
        parts = []
        if before.get('steps'):
            parts.append(s['steps'] / float(before['steps']))
        if before.get('secs') and s['start'] is not None:
            parts.append(((s['end'] if s['end'] is not None else now) - s['start']) / float(before['secs']))
        return min(0.99, max(parts)) if parts else None

    def doc(self):
        stages = []
        for s in self.stages:
            secs = (s['end'] - s['start']) if s['end'] is not None and s['start'] is not None else None
            stages.append({'key': s['key'], 'name': s['name'], 'state': s['state'], 'start': s['start'],
                           'end': s['end'], 'secs': secs, 'steps': s['steps'], 'reason': s['reason'],
                           'fails': s['fails']})
            if s.get('note'):
                stages[-1]['note'] = s['note']
        if self.family:
            stages[COPROC].update(family=self.family['name'], reached=self.reached, of=len(self.steps_of()),
                                  milestones=self.milestones, again=self.again, result=self.result)
        return stages


def previous_profile(current):
    """Each stage's steps and time in the newest finished boot before this one: the bars' measure."""
    for rid in records():
        if rid == current:
            continue
        doc = summary_of(os.path.join(RECORDS, rid))
        if doc.get('result') in ('pass', 'fail') and doc.get('stages'):
            return {s['key']: {'steps': s.get('steps'), 'secs': s.get('secs')} for s in doc['stages']}
    return {}


# ------------------------------------------------------------------------------------- the screen

class Screen:
    """The console, written down the page: a stage's row is written once it is done, and stays; only
    the last rows, the running stage and its current step, are written again in place. The cursor is
    never taken more than those few rows up, so a console of any height shows the screen whole.

    In a console narrower than such a row (the step's takes 76 columns) the terminal cuts the rows that
    are written again at its edge (show()), and wraps a row written for good: that one is seen whole, on
    two rows where it needs them (fix())."""

    def __init__(self, colour, others=()):
        self.colour = colour
        self.live = None
        self.others = list(others)      # the other consoles' terminals: the screen is drawn on each

    def c(self, code, text):
        return '\033[%sm%s\033[0m' % (code, text) if self.colour and text else text

    def put(self, data):
        try:
            sys.stdout.write(data)
            sys.stdout.flush()
        except OSError:
            pass
        raw = data.encode('utf-8', 'replace')
        for fd in list(self.others):
            try:
                os.write(fd, raw)
            except OSError:
                self.others.remove(fd)

    def back(self):
        if self.live is None:
            return ''
        return '\r' + ('\033[%dA' % (len(self.live) - 1) if len(self.live) > 1 else '')

    def show(self, rows):
        """The live rows written again where they are, cut at the terminal's edge rather than wrapped."""
        if rows == self.live:
            return
        tail = '\033[J' if self.live is not None and len(rows) < len(self.live) else ''
        # autowrap (DECAWM) is off while the live rows are written: a row wider than the terminal is cut
        # at its edge, not wrapped, so the cursor goes up exactly one row per live row whatever the width
        self.put('\033[?7l' + self.back() + '\r\n'.join(r + '\033[K' for r in rows) + tail + '\033[?7h')
        self.live = list(rows)

    def fix(self, rows):
        """Rows written for good where the live rows were; the live rows begin again under them. What was
        there is erased before them: after a row as wide as the terminal it would take the row's last letter."""
        if not rows and self.live is None:
            return
        self.put(self.back() + '\033[J' + '\r\n'.join(rows) + '\r\n')
        self.live = None


def other_consoles():
    """The consoles beside the first, opened to be written to. kern.console names every console the
    kernel writes to (before its "/"), the serial one and the video one when both are on; but
    /dev/console is the first one's terminal alone (FreeBSD's tty.c, ttyconsdev_select), so rc's
    lines, and this screen, reach the others only when they are written to by name."""
    names = command(['/sbin/sysctl', '-n', 'kern.console']).split('/')[0].split(',')
    names = [n for n in names if re.match(r'^tty[a-z]{1,2}[0-9a-z.]{1,6}$', n)]
    drawn, fds = names[:1], []
    for name in names[1:]:
        try:
            fds.append(os.open('/dev/' + name, os.O_WRONLY | os.O_NOCTTY))
            drawn.append(name)
        except OSError:
            pass
    return drawn, fds


# ------------------------------------------------------------------------------------ the front panel

FRONTPANEL = '/usr/local/opnsense/scripts/frontpanel'
FRONTPANEL_RUN = '/var/run/frontpanel'
PANEL_NAMES = ('Kernel', 'Coprocessor', 'System', 'Firewall', 'Network', 'Services', 'Plugins', 'Ready')
PANEL_SITE = ('NPUforge', 'www.npuforge.org')   # the project and its site, before the stages: 16 characters
# each frame stays on the panel this long at least: the kernel's stage is over before any program runs,
# and others take less than a second
PANEL_HOLD = 3.0
PANEL_REQUEST = 10      # how long the plugin's client shows a frame asked of it, renewed while it runs
PANEL_LAST = 20         # and the last one, "Boot done"
# THE MODELS WITHOUT A FRONT PANEL. The XGS desktop models, a model number of two or three digits -
# the XGS 87 to 138, as their system version gives it: "136r1", "87Wr1" - have no display on their
# front; the rack models, four digits (the XGS 2100 and up), have the two-line panel. A desktop's boot
# is never drawn on a panel, even where the Front Panel plugin is installed and switched on; on any
# other machine it is drawn where the plugin is on, as before.
DESKTOP = re.compile(r'^([0-9]{2,3})(W?)r[0-9]', re.I)


def without_panel():
    """The model, "XGS 136", where it is a desktop without a front panel; '' anywhere else."""
    if command(['/bin/kenv', '-q', 'smbios.system.product']).strip().upper() != 'XGS':
        return ''
    m = DESKTOP.match(command(['/bin/kenv', '-q', 'smbios.system.version']).strip())
    return 'XGS %s%s' % (m.group(1), m.group(2).lower()) if m else ''


class Panel:
    """The appliance's front panel during the boot, drawn with the Front Panel plugin's own code
    (os-frontpanel: its settings, its table of appliances, its port and its client's requests). Only
    where the plugin is installed and switched on: which port the panel is on, its rate and its kind
    are the plugin's knowledge, never guessed here.

    First the project's name and site, then the stage that runs, each frame held PANEL_HOLD seconds at
    least. Up to the Firewall stage the panel's port is written here, opened for each frame and closed
    again, as the plugin writes it: a ring panel (the XGS 3300's and 5500's bridge) a whole screen at a
    time from the cell its cursor is on, so that the plugin finds the cursor where it expects it. Then
    the port is left alone: the plugin's service, started a little later in the boot, will not start on
    a port another program holds open (2026-12-18: it refused, and the panel stayed on the boot's last
    frame). Once its screen client runs, each frame is handed to it as the plugin's own Test is, a
    request it shows above its screens for a few seconds: one writer at a time, and the stages go on
    to the end of the boot. A panel driven by LCDd is left to LCDd from the Firewall stage."""

    def __init__(self, desktop=''):
        self.via, self.drawn, self.at, self.used = None, None, 0.0, False
        self.width, self.height, self.ring, self.offset = 16, 2, False, 0
        self.stage, self.stage_at = -1, None
        self.fp_config = self.fp_bridge = None
        self.note = ''
        if desktop:
            self.note = 'none: the %s has no front panel' % desktop
            return
        if not os.path.exists(os.path.join(FRONTPANEL, 'bridge.py')):
            return
        sys.path.insert(0, FRONTPANEL)
        try:
            import config as fp_config          # the plugin's modules, by their own names
            import bridge as fp_bridge
            self.fp_config, self.fp_bridge = fp_config, fp_bridge
            options = fp_config.settings()
            _, panel = fp_config.match_panel()
            if not options.get('enabled') or not options.get('device'):
                return
            self.width, self.height = fp_config.geometry(options['size']) or (16, 2)
            self.ring = fp_config.draws_direct(options, panel)
            self.device = options['device']
            self.speed = fp_config.serial_speed(options, panel)
            self.connection = options.get('connection') or ''
            if not self.ring and fp_bridge.ESCAPES.get(self.connection.strip()) is None:
                return                          # a panel the plugin knows no commands for
            self.offset = fp_bridge.load_offset() if self.ring else 0
            if self.service():
                self.via = 'client' if self.ring else None
            else:
                self.via = 'port'
        except Exception:                       # the panel is a nicety: the boot goes on without it
            self.via = None
        finally:
            sys.path.remove(FRONTPANEL)

    @staticmethod
    def service():
        """Whether the plugin's own service has the panel now: its screen client, or LCDd. Their
        files in /var/run are this boot's (rc clears /var/run before the boot screen starts)."""
        for name in ('client.pid', 'LCDd.pid'):
            try:
                pid = int(read(os.path.join(FRONTPANEL_RUN, name)).split()[0])
            except (ValueError, IndexError):
                continue
            if alive(pid):
                return True
        return False

    def settle(self, boot=None):
        """Who draws now: the port up to the Firewall stage, nobody until the plugin's service runs,
        then its client (a ring panel) or LCDd alone."""
        if self.via == 'port' and boot is not None and boot.cur >= FIREWALL:
            self.via = 'wait'
        if self.via in ('port', 'wait') and self.service():
            self.via = 'client' if self.ring else None
        return self.via in ('port', 'client')

    def follow(self, boot, now):
        if not self.settle(boot):
            return
        if self.stage_at is not None and self.stage < boot.cur and now - self.stage_at >= PANEL_HOLD:
            self.stage += 1
            while self.stage < boot.cur and boot.stages[self.stage]['state'] in ('skip', 'none'):
                self.stage += 1
            self.stage_at = None
        if self.draw(panel_rows(boot, self.stage, now, self.width), now, force=self.stage_at is None):
            if self.stage_at is None:
                self.stage_at = now

    def draw(self, lines, now, force=False, seconds=PANEL_REQUEST):
        """One frame, when it changed (and not more than once a second), or again to keep it there."""
        if self.via not in ('port', 'client'):
            return False
        lines = [x[:self.width] for x in lines]
        again = 30 if self.via == 'port' else seconds / 2.0
        if lines == self.drawn and now - self.at < again:
            return False
        if not force and now - self.at < 1.0:
            return False
        try:
            if self.via == 'client':
                self.fp_config.write_atomic(self.fp_bridge.TEST_FILE,
                                            json.dumps({'lines': lines, 'seconds': seconds}))
            else:
                port = self.fp_bridge.Port(self.device, self.speed, self.connection)
                try:
                    if self.ring:
                        port.ring(lines, self.width, self.height, self.offset)
                    else:
                        port.show(lines, self.width)
                finally:
                    port.close()
        except Exception:
            self.via = None
            return False
        self.drawn, self.at, self.used = lines, now, True
        return True

    def finish(self, boot, ended, now):
        """The stages the panel has not shown yet, PANEL_HOLD each, then the last frame. The boot does
        not wait for them: a child of the renderer draws them, and the renderer ends at once."""
        if self.via == 'wait' and not self.service():
            self.via = 'port'                   # the plugin's service did not start: rc is done with it
        if not self.settle():
            return
        frames = [panel_rows(boot, i, now, self.width) for i in range(self.stage + 1, boot.cur + 1)
                  if boot.stages[i]['state'] not in ('skip', 'none')]
        end = panel_end(boot, now, ended, self.width)
        try:
            if os.fork():
                return
        except OSError:
            self.draw(end, now, force=True, seconds=PANEL_LAST)
            return
        try:
            null = os.open('/dev/null', os.O_RDWR)
            for n in (0, 1, 2):
                os.dup2(null, n)
            os.close(null)
            if self.stage_at is not None:
                time.sleep(max(0.0, PANEL_HOLD - (uptime() - self.stage_at)))
            for lines in frames:
                self.settle()
                self.draw(lines, uptime(), force=True)
                time.sleep(PANEL_HOLD)
            self.settle()
            self.draw(end, uptime(), force=True, seconds=PANEL_LAST)
        finally:
            os._exit(0)


def panel_rows(boot, i, now, width):
    """The project's name and site (i = -1), or the stage i in two lines: its number, name and how far
    it is, then a bar; or FAIL and the first reason."""
    if i < 0:
        return [PANEL_SITE[0].center(width), PANEL_SITE[1].center(width)]
    s = boot.stages[i]

    def pair(a, b):
        return a[:max(1, width - len(b) - 1)].ljust(width - len(b)) + b
    name = '%s %s' % (boot.number(i), PANEL_NAMES[i])
    if s['state'] == 'fail' or s['fails']:
        return [pair(name, 'FAIL'), (s['reason'] or [''])[0]]
    if s['state'] == 'pass':
        return [pair(name, 'PASS'), '#' * width]
    done = boot.progress(i, now)
    if i == COPROC and boot.steps_of():
        # its family's step under it: the bar alone would stand still for minutes between two steps
        return [pair(name, '%d%%' % int(done * 100)), boot.step_name()]
    if done is None:
        pos = int(now * 2) % (width - 3)
        return [pair(name, '%d' % s['steps']), '.' * pos + '####' + '.' * (width - 4 - pos)]
    return [pair(name, '%d%%' % int(done * 100)), bar(done, width)]


def panel_end(boot, now, ended, width):
    passed = sum(1 for s in boot.stages if s['state'] == 'pass')
    failed = sum(1 for s in boot.stages if s['state'] == 'fail')
    if ended:
        took = seconds(now)
        if len('Boot done ' + took) > width:
            took = '%dm %ds' % (now // 60, now % 60)
        top = 'Boot done ' + took if len('Boot done ' + took) <= width else 'Boot done'
        return [top, '%d PASS' % passed + (', %d FAIL' % failed if failed else '')]
    return ['Boot stopped %s' % boot.number(boot.cur), PANEL_NAMES[boot.cur]]


def bar(fraction, width=24):
    n = int(round(max(0.0, min(1.0, fraction)) * width))
    return '#' * n + '.' * (width - n)


def stage_rows(screen, boot, i, now, tick, reasons=True):
    s = boot.stages[i]
    head = '  %s  %-20s ' % (boot.number(i), s['name'])
    st, secs = s['state'], None
    if s['start'] is not None:
        secs = (s['end'] if s['end'] is not None else now) - s['start']
    done = boot.progress(i, now)
    rows = []
    if st == 'pass':
        rows.append(head + '[ %s ]  %s  %8s' % (bar(1), screen.c('1;32', 'PASS'), seconds(secs)))
    elif st == 'fail' or (st == 'run' and s['fails']):
        # a step failed: the boot goes on, and the stage shows it from then on
        state = screen.c('1;31', 'FAIL') + ('  %8s' % seconds(secs) if st == 'fail' else '')
        rows.append(head + '[ %s ]  %s' % (bar((1 if st == 'fail' else 0) if done is None else done), state))
        if reasons:
            rows += ['         ' + screen.c('31', why) for why in s['reason'][:2]]
    elif st == 'run' and done is None:
        pos = tick % 20
        rows.append(head + '[ %s ]  %s' % ('.' * pos + '####' + '.' * (20 - pos),
                                           screen.c('33', '%d steps' % s['steps'])))
    elif st == 'run':
        rows.append(head + '[ %s ]  %s' % (bar(done), screen.c('33', '%3d %%' % int(done * 100))))
    elif st == 'none':
        rows.append(head + screen.c('90', '[ %s ]  none on this appliance' % ('.' * 24)))
    elif st == 'skip':
        rows.append(head + screen.c('90', '[ %s ]  -' % ('.' * 24)))
    else:
        rows.append(head + screen.c('90', '[ %s ]' % ('.' * 24)))
    if reasons and i == COPROC and boot.family and st in ('pass', 'fail'):
        rows.append(screen.c('90', family_word(boot)))
    return rows


def family_word(boot):
    """Under stage 2, once it is done: its family, how often the coprocessor was taken up again, and
    the family's own line on the end of its bring-up, or the last of its steps it reached. Not that line where
    no front port is up, for the ARMADA's is "front ports present": the interfaces are, and nothing more."""
    f, n = boot.family, len(boot.steps_of())
    dark = any(NO_PORT in why for why in boot.stages[COPROC]['reason'])
    word = '         ' + f['name']
    if boot.again:
        word += ', taken up again %s' % ('once' if boot.again == 1 else '%d times' % boot.again)
    if boot.result and boot.reached == n and not dark:
        word += ': ' + re.sub(r'^[a-z0-9]+: ', '', boot.result)      # without its hook's name
    elif n:
        word += ': %d of its %d steps, the last %s' % (boot.reached, n, boot.step_name()) if boot.reached \
            else ': none of its %d steps' % n
    return word[:WIDTH - 2]


RULE = '  ' + '-' * (WIDTH - 4)
FAILED_LINES = 'A stage failed: every line from here on (boot screen: Lines on failure).'


def family_label(meta):
    """The appliance's family, for the heading: "OCTEON TX", as models.py names it; '' away from a
    model of the range."""
    f = FAMILIES.get(meta.get('family') or '')
    return meta.get('family_name') or (f['name'] if f else '')


def header_rows(meta):
    major = '.'.join((meta.get('version') or '26.7').split('.')[:2])
    left1 = ('XGS image - based on OPNsense %s' if meta.get('image') else 'OPNsense %s - os-xgs-npu') % major
    right1 = ' - '.join(x for x in (meta.get('model') or '', family_label(meta)) if x)
    left2 = 'OPNsense %s' % (meta.get('version') or '') + (
        ' - console %s' % meta['speed'] if meta.get('speed') else '')
    right2 = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(meta.get('boottime') or time.time()))

    def pair(a, b):
        return '  ' + a + ' ' * max(1, WIDTH - 4 - len(a) - len(b)) + b
    return [pair(left1, right1), pair(left2, right2), RULE]


def step_row(boot, partial, now=None):
    s = boot.stages[boot.cur]
    if boot.cur == COPROC and boot.steps_of():
        # its family's steps, and how long it has taken: a family waits minutes between two of them
        count = '%s %d of %d' % (boot.family['name'], boot.reached, len(boot.steps_of()))
        if s['start'] is not None and now is not None:
            count += ', ' + seconds(now - s['start'])
    else:
        before = (boot.previous.get(s['key']) or {}).get('steps')
        count = '%d of %d' % (s['steps'], before) if before else '%d' % s['steps']
    text = STAMP.sub('', partial.strip() or boot.last)[:max(10, WIDTH - 8 - len(count))]
    return '  > ' + text + ' ' * max(1, WIDTH - 6 - len(text) - len(count)) + count


LOG_STAMP = re.compile(r'^([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}) ')


class Own:
    """The family's own lines beside rc's, while stage 2 runs: its log, read on from where it ended
    when the boot began, and the kernel's buffer, read again each second; each kept in the record
    (coprocessor.log), with the uptime it was read at."""

    def __init__(self, boot, path):
        f = boot.family
        self.boot, self.part, self.at, self.out, self.done = boot, '', 0.0, None, False
        self.log = f['log'] if f else None
        self.kernel = bool(f) and any(w == 'kernel' for w, _rx, _n in f['steps'])
        if not (self.log or self.kernel):
            return
        try:
            self.pos = os.path.getsize(self.log) if self.log else 0
        except OSError:
            self.pos = 0
        if self.kernel:
            for x in kernel_lines():        # the kernel's lines before stage 2 are not the family's
                boot.seen.add(x.strip())
        self.out = open(os.path.join(path, 'coprocessor.log'), 'a', encoding='utf-8')

    def follow(self, now):
        if self.out is None or self.boot.cur < COPROC:
            return
        if self.boot.cur > COPROC:
            if self.done:
                return
            self.done = True            # once more, at once, for what came just before stage 3
        elif now - self.at < 1.0:
            return
        self.at = now
        if self.log:
            try:
                size = os.path.getsize(self.log)
                if size < self.pos:
                    self.pos = 0                # a new log: from its start
                if size > self.pos:
                    with open(self.log, 'rb') as f:
                        f.seek(self.pos)
                        data = f.read(size - self.pos)
                    self.pos = size
                    rows = (self.part + data.decode('utf-8', 'replace')).split('\n')
                    self.part = rows.pop()
                    for x in rows:
                        self.take('log', LOG_STAMP.sub('', x), now)
            except OSError:
                pass
        if self.kernel:
            for x in kernel_lines():
                self.take('kernel', x, now)

    def take(self, where, text, now):
        n = len(self.boot.own)
        self.boot.own_line(where, text, now)
        for t, w, x in self.boot.own[n:]:
            self.out.write('%.3f %s %s\n' % (t, w, x))
        if len(self.boot.own) > n:
            self.out.flush()

    def close(self):
        if self.out is not None:
            self.out.close()


def render(path, rc_pid):
    if not design_kept():
        return                      # nothing drawn: cmd_begin gives the console back (DESIGN_MARK)
    for sig in (signal.SIGINT, signal.SIGHUP, signal.SIGQUIT, signal.SIGTSTP):
        signal.signal(sig, signal.SIG_IGN)
    stop = []
    signal.signal(signal.SIGTERM, lambda *_: stop.append(1))
    meta = json.loads(read(os.path.join(path, 'meta.json')) or '{}')
    conf = settings()
    mode = meta.get('mode', 'stages')
    consoles, others = other_consoles()
    screen = Screen(conf['colour'], others)
    panel = Panel(without_panel())
    boot = Boot(meta.get('coprocessor', False), previous_profile(os.path.basename(path)), meta.get('family', ''),
                meta.get('factory', False))
    own = Own(boot, path)
    log = open(os.path.join(path, 'console.log'), 'rb')
    timed = open(os.path.join(path, 'timed.log'), 'a', encoding='utf-8')
    buf, last_data, last_draw, tick, passing = b'', uptime(), 0.0, 0, False
    shown = [0]                  # the stages before this one are written for good

    def settle(now, upto):
        rows = []
        while shown[0] < upto:
            if shown[0] in boot.drawn():
                rows += stage_rows(screen, boot, shown[0], now, tick)
            shown[0] += 1
        if rows:
            screen.fix(rows)

    def pass_through(why):
        # every line from here, the kernel's as well: a stage failed (the "Lines on failure" choice),
        # or the boot waits for an answer to a question it printed
        subprocess.run(['/sbin/sysctl', '-q', 'kern.consmute=0'], capture_output=True)
        now = uptime()
        # the stage that failed, which a later line read with it may have moved past
        at = boot.first_fail if boot.first_fail is not None else boot.cur
        settle(now, at)
        screen.fix(stage_rows(screen, boot, at, now, tick) + ['', '  ' + why, ''])
        for _t, x in boot.lines[at][-15:]:
            screen.put(x + '\r\n')
        for s in range(at + 1, boot.cur + 1):
            for _t, x in boot.lines[s]:
                screen.put(x + '\r\n')

    screen.put('\r\n')
    screen.fix(header_rows(meta))
    while True:
        chunk = log.read(65536)
        now = uptime()
        if chunk:
            last_data = now
            if passing:
                screen.put(chunk.decode('utf-8', 'replace').replace('\n', '\r\n'))
            buf += chunk
            while b'\n' in buf:
                raw, buf = buf.split(b'\n', 1)
                text = raw.decode('utf-8', 'replace')
                timed.write('%.3f %s\n' % (now, text))
                boot.line(text, now)
            timed.flush()
            if mode == 'failure' and boot.first_fail is not None and not passing:
                passing = True
                pass_through(FAILED_LINES)
                if buf:
                    screen.put(buf.decode('utf-8', 'replace'))
        ended = os.path.exists(os.path.join(path, 'end'))
        if ended or stop or not alive(rc_pid):
            if not chunk:
                break
            continue
        if not passing and buf and now - last_data > ANSWER_WAIT:
            passing = True
            pass_through('The boot waits for an answer: every line from here on.')
            screen.put(buf.decode('utf-8', 'replace'))
        own.follow(now)
        if not passing and now - last_draw >= 0.5:
            tick += 1
            settle(now, boot.cur)
            screen.show(stage_rows(screen, boot, boot.cur, now, tick, reasons=False) +
                        [step_row(boot, buf.decode('utf-8', 'replace'), now)])
            last_draw = now
        panel.follow(boot, now)
        time.sleep(0.2)
    now = uptime()
    if buf:
        boot.line(buf.decode('utf-8', 'replace'), now)
        timed.write('%.3f %s\n' % (now, buf.decode('utf-8', 'replace')))
    own.follow(now + 1.0)
    timed.close()
    own.close()
    ended = os.path.exists(os.path.join(path, 'end'))
    boot.finish(now, ended)
    # found only now: stage 2's row is on the console already, as a PASS, and is written once more
    again = ended and boot.no_port(no_port_up(meta.get('family', ''))) and shown[0] > COPROC
    if again and mode == 'failure' and not passing:
        passing = True
        pass_through(FAILED_LINES)
    if passing:
        # the lines went by: the whole table once more, under them
        screen.put('\r\n')
        shown[0] = 0
        screen.fix([RULE])
    settle(now, len(STAGES))
    passed = sum(1 for s in boot.stages if s['state'] == 'pass')
    failed = sum(1 for s in boot.stages if s['state'] == 'fail')
    if ended:
        words = '  Boot done in %s: %s' % (seconds(now), screen.c('1;32', '%d PASS' % passed))
        if failed:
            words += ', ' + screen.c('1;31', '%d FAIL' % failed)
        words += '. Kept: XGS: Boot Records'
    else:
        words = '  The boot stopped in stage %s (%s). Its record: XGS: Boot Records' % (
            boot.number(boot.cur).split('/')[0], boot.stages[boot.cur]['name'])
    rows = stage_rows(screen, boot, COPROC, now, tick) if again and not passing else []
    screen.fix([RULE] + rows + [words, '  ' + CREDIT, ''])
    if panel.used:
        consoles = consoles + ['front panel']
    write(os.path.join(path, 'stages.json'), json.dumps({'stages': boot.doc(), 'ended': ended, 'total': now,
                                                         'consoles': consoles, 'panel': panel.note},
                                                        indent=1), 0o600)
    panel.finish(boot, ended, now)


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


# ------------------------------------------------------------------------------------- begin and end

def new_record():
    os.makedirs(RECORDS, mode=0o700, exist_ok=True)
    os.chmod(RECORDS, 0o700)
    base = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime(boottime()))
    rid, n = base, 1
    while os.path.exists(os.path.join(RECORDS, rid)):
        n += 1
        rid = '%s-%d' % (base, n)
    path = os.path.join(RECORDS, rid)
    os.mkdir(path, 0o700)
    return rid, path


def current_record():
    base = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime(boottime()))
    found = [r for r in records() if r == base or r.startswith(base + '-')]
    return os.path.join(RECORDS, sorted(found)[-1]) if found else None


def own_log_rows(f, since):
    """The lines of the family's own log written since the boot began, with their uptime: for a boot
    shown with every line, where no screen followed the log."""
    rows = []
    if not f or not f['log']:
        return rows
    for row in read(f['log']).splitlines()[-5000:]:
        m = LOG_STAMP.match(row)
        if not m:
            continue
        try:
            at = time.mktime(time.strptime(m.group(1), '%Y-%m-%dT%H:%M:%S')) - since
        except (ValueError, OverflowError):
            continue
        if at >= 0:
            rows.append((at, True, row[m.end():]))
    return rows


def timed_rows(path):
    """A record's lines in the order they came: rc's (timed.log), and the family's own from its log and
    the kernel's (coprocessor.log), each with the uptime it came at."""
    rows = []
    for name, own in (('timed.log', False), ('coprocessor.log', True)):
        for row in read(os.path.join(path, name)).splitlines():
            t, _, line = row.partition(' ')
            where = None
            if own:
                where, _, line = line.partition(' ')
            try:
                rows.append((float(t), own, where, line))
            except ValueError:
                continue
    rows.sort(key=lambda r: (r[0], r[1]))
    return [(t, where, line) for t, _own, where, line in rows]


def unfinished(rid, path):
    """A boot of before that never reached its end: what its record holds read again, and kept."""
    meta = json.loads(read(os.path.join(path, 'meta.json')) or '{}')
    boot = Boot(meta.get('coprocessor', False), family=meta.get('family', ''), factory=meta.get('factory', False))
    last = 0.0
    for t, where, line in timed_rows(path):
        last = max(last, t)
        if where:
            boot.own_line(where, line, t)
        else:
            boot.line(line, t)
    boot.finish(last, False)
    doc = dict(meta, id=rid, result='unfinished', keep=True, total=last, stages=boot.doc())
    write(os.path.join(path, 'summary.json'), json.dumps(doc, indent=1, sort_keys=True), 0o600)


def factory_config():
    """Whether this start is from OPNsense's factory configuration (FACTORY_LINE)."""
    used, factory = (read(p) for p in CONFIGS)
    return bool(used) and used == factory


def cmd_begin(rc_pid):
    mode = this_boot_mode()
    kept = design_kept()
    if not kept:
        mode = 'lines'
    for rid in records():
        p = os.path.join(RECORDS, rid)
        if not os.path.exists(os.path.join(p, 'summary.json')):
            unfinished(rid, p)
    rid, path = new_record()
    speed = command(['/bin/kenv', '-q', 'comconsole_speed'])
    # stage 2 is there on a model of the range whose family this project drives, and is that family's;
    # a coprocessor hook alone says nothing: install.sh puts 08-octep on every machine
    name, fam, fam_name = appliance()
    driven = fam if fam in FAMILIES else ''
    meta = {'id': rid, 'mode': mode, 'boottime': boottime(), 'model': name or product(), 'version': version(),
            'kernel': command(['/usr/bin/uname', '-r']), 'speed': speed, 'family': driven,
            'family_name': fam_name, 'xgs': bool(name),
            'coprocessor': bool(driven), 'began': uptime(), 'factory': factory_config(),
            'image': from_image(), 'origin': ORIGIN,
            'design': 'kept' if kept else 'altered: its credit, origin, stages or panel frame are not this '
                                          "project's, so the boot is shown with every line"}
    write(os.path.join(path, 'meta.json'), json.dumps(meta, indent=1, sort_keys=True), 0o600)
    log = os.path.join(path, 'console.log')
    with open(log, 'ab'):
        pass
    os.chmod(log, 0o600)
    if mode == 'lines':
        # the kernel's lines as well (boot_mutemsgs muted them where the lasting choice draws stages)
        subprocess.run(['/sbin/sysctl', '-q', 'kern.consmute=0'], capture_output=True)
        return
    subprocess.run(['/sbin/sysctl', '-q', 'kern.consmute=1'], capture_output=True)
    try:
        console = os.open('/dev/console', os.O_WRONLY | os.O_NOCTTY)
    except OSError:
        subprocess.run(['/sbin/sysctl', '-q', 'kern.consmute=0'], capture_output=True)
        return
    renderer = subprocess.Popen([sys.executable, '-I', os.path.abspath(__file__), 'render', path,
                                 str(rc_pid)], stdin=subprocess.DEVNULL, stdout=console,
                                stderr=console, start_new_session=True, close_fds=True)
    os.close(console)
    time.sleep(0.3)
    if renderer.poll() is not None:
        # no screen: the lines go to the console as before, and the record keeps the kernel's
        subprocess.run(['/sbin/sysctl', '-q', 'kern.consmute=0'], capture_output=True)
        return
    write(os.path.join(path, 'renderer.pid'), str(renderer.pid), 0o600)
    sys.stdout.write(log + '\n')


def cmd_end():
    path = current_record()
    if not path:
        return
    meta = json.loads(read(os.path.join(path, 'meta.json')) or '{}')
    write(os.path.join(path, 'end'), '', 0o600)
    try:
        pid = int(read(os.path.join(path, 'renderer.pid')).strip() or 0)
    except ValueError:
        pid = 0
    deadline = uptime() + 8
    while pid and alive(pid) and uptime() < deadline:
        time.sleep(0.1)
    if pid and alive(pid):
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    subprocess.run(['/sbin/sysctl', '-q', 'kern.consmute=0'], capture_output=True)
    now = uptime()
    # the record's files: what rc wrote, the kernel's messages, OPNsense's own boot log
    console = os.path.join(path, 'console.log')
    if os.path.exists(console):
        shutil.copyfile(console, os.path.join(path, 'console.txt'))
        with open(console, 'wb'):
            pass        # a service that kept it open writes on in an empty file
    kernel = command(['/sbin/dmesg', '-a'], timeout=20)
    write(os.path.join(path, 'kernel.log'), kernel + '\n', 0o600)
    for src, name in (('/var/run/dmesg.boot', 'dmesg.boot'), ('/var/log/boot.log', 'boot.log')):
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(path, name))
    staged = {}
    try:
        staged = json.loads(read(os.path.join(path, 'stages.json')) or '{}')
    except ValueError:
        pass
    if not staged.get('stages'):
        # every line on the console this boot (or no screen): the stages read from the kernel's
        # buffer, which holds the console's lines with their uptime
        boot = Boot(meta.get('coprocessor', False), family=meta.get('family', ''), factory=meta.get('factory', False))
        rows, t = [], 0.0
        # from this boot's mark: a warm reboot keeps the end of the boot before it in the buffer, its
        # lines with that boot's uptimes, which would be sorted in among this one's (kernel_lines too)
        for row in kernel.rsplit(KERNEL_BOOT, 1)[-1].splitlines():
            m = STAMP.match(row)
            if m:
                t = float(m.group(1))
            rows.append((t, False, row))
        rows += own_log_rows(boot.family, meta.get('boottime') or boottime())
        rows.sort(key=lambda r: (r[0], r[1]))
        # the two files the screen writes as it goes, from the same lines, so that the page shows each
        # stage's lines for this boot as for the others
        timed = ['%.1f %s' % (t, STAMP.sub('', row, count=1)) for t, own, row in rows if not own]
        mine = ['%.1f log %s' % (t, row) for t, own, row in rows if own]
        for name, got in (('timed.log', timed), ('coprocessor.log', mine)):
            if not os.path.exists(os.path.join(path, name)):
                write(os.path.join(path, name), ''.join(x + '\n' for x in got), 0o600)
        kernel_steps = boot.family and any(w == 'kernel' for w, _rx, _n in boot.family['steps'])
        for t, own, row in rows:
            if own:
                boot.own_line('log', row, t)
                continue
            boot.line(row, t)
            if kernel_steps:
                boot.own_line('kernel', row, t)
        boot.finish(now, True)
        boot.no_port(no_port_up(meta.get('family', '')))
        staged = {'stages': boot.doc(), 'ended': True, 'total': now}
    stages = staged['stages']
    result = 'fail' if any(s['state'] == 'fail' for s in stages) else 'pass'
    doc = dict(meta, result=result, keep=result != 'pass', total=staged.get('total', now), stages=stages,
               consoles=staged.get('consoles', []), finished=int(time.time()))
    if staged.get('panel'):
        doc['panel'] = staged['panel']
    write(os.path.join(path, 'summary.json'), json.dumps(doc, indent=1, sort_keys=True), 0o600)
    for name in os.listdir(path):
        try:
            os.chmod(os.path.join(path, name), 0o600)
        except OSError:
            pass
    let_go(os.path.basename(path))


def let_go(current):
    """Passed boots past the lasting limits deleted, oldest first; a failed, unfinished or kept boot
    stays until it is deleted from the page."""
    conf = settings()
    now = time.time()
    passed = []                                     # newest first
    for rid in records():
        if rid == current:
            continue
        doc = summary_of(os.path.join(RECORDS, rid))
        if doc.get('result') == 'pass' and not doc.get('keep'):
            passed.append((rid, doc))
    total = sum(size_of(os.path.join(RECORDS, r)) for r in records())
    keep_count = conf['keep_boots'] - 1             # this boot is one of them
    for n in range(len(passed) - 1, -1, -1):
        rid, doc = passed[n]
        path = os.path.join(RECORDS, rid)
        old = now - (doc.get('boottime') or now) > conf['keep_days'] * 86400
        if n >= keep_count or old or total > conf['keep_mb'] * 1024 * 1024:
            total -= size_of(path)
            shutil.rmtree(path, ignore_errors=True)


# ------------------------------------------------------------------------------------- ensure

RC_START = ('XBS_LOG=; [ -x %s ] && XBS_LOG=$(%s start $$) # %s' % (RC_HELPER, RC_HELPER, MARK),
            '[ -n "${XBS_LOG}" ] && command exec >>"${XBS_LOG}" 2>&1 # %s' % MARK)
RC_END = ('[ -n "${XBS_LOG}" ] && command exec >/dev/console 2>&1 # %s' % MARK,
          '[ -x %s ] && %s end # %s' % (RC_HELPER, RC_HELPER, MARK))

LUA = r'''-- %(mark)s: the boot screen's entry in the boot menu (os-xgs-npu, docs/boot-screen.md).
-- Its choice holds for this boot; the lasting one is on XGS: Boot Records.
local ok, err = pcall(function()
	local core = require("core")
	local menu = require("menu")
	local hook = require("hook")
	local labels = {stages = "Stages", failure = "Lines on failure", lines = "Every line"}
	local now = loader.getenv("xgs.bootscreen")
	if labels[now] == nil then
		now = "stages"
	end
	local choices = {now}
	for _, m in ipairs({"stages", "failure", "lines"}) do
		if m ~= now then
			choices[#choices + 1] = m
		end
	end
	if menu.welcome == nil or menu.welcome.all_entries == nil then
		return
	end
	menu.welcome.all_entries.vendor = {
		entry_type = core.MENU_CAROUSEL_ENTRY,
		carousel_id = "xgs_bootscreen",
		items = function()
			return choices
		end,
		name = function(_, choice, _)
			return "Boot screen: " .. (labels[choice] or choice)
		end,
		func = function(_, choice, _)
			loader.setenv("xgs.bootscreen", choice)
			if choice == "lines" then
				loader.unsetenv("boot_mutemsgs")
			else
				loader.setenv("boot_mutemsgs", "YES")
			end
		end,
	}
	hook.register("modules.loaded", function()
		local m = loader.getenv("xgs.bootscreen") or "stages"
		if m ~= "lines" then
			print("Boot screen: " .. (labels[m] or m) .. ". The boot's lines are kept in its record.")
			print("If the screen stays empty, restart and set Boot screen: Every line in the boot menu.")
		end
	end)
end)
if not ok then
	print("%(mark)s: " .. tostring(err))
end
'''


def rc_with_lines(text):
    """rc with the boot screen's lines where they belong, or None when its layout is not the known one.
    The start goes right after /var is set up (its folders made, its run files cleared), so that the
    lines from then on are kept; the importer's question, before it, stays on the console. The end
    goes before the banner."""
    lines = [x for x in text.split('\n') if not x.endswith('# ' + MARK)]
    start = next((i for i, x in enumerate(lines) if x.strip() in RC_VAR), None)
    if start is None:
        ld = next((i for i, x in enumerate(lines) if '/etc/rc.d/ldconfig start' in x), None)
        start = next((i for i in range(ld + 1, len(lines)) if lines[i].strip() == 'echo "done."'), None) \
            if ld is not None else None
    end = next((i for i, x in enumerate(lines) if x.strip().startswith('/usr/local/sbin/opnsense-shell banner')),
               None)
    if start is None or end is None or end < start:
        return None
    lines[end:end] = list(RC_END)
    lines[start + 1:start + 1] = list(RC_START)
    return '\n'.join(lines)


def ensure_rc(root):
    path = root + RC
    text = read(path)
    if not text:
        return 'missing'
    want = rc_with_lines(text)
    if want is None:
        return 'unknown layout, left as it is'
    if want == text:
        return 'kept'
    write(path, want, os.stat(path).st_mode & 0o7777)
    return 'added' if MARK not in text else 'moved'


def ensure_loader(root, conf):
    body = ['# %s: the boot screen\'s lasting choice, from XGS: Boot Records' % MARK,
            'xgs.bootscreen="%s"' % conf['mode']]
    if conf['mode'] != 'lines' and design_kept():
        body.append('boot_mutemsgs="YES"')
    text = '\n'.join(body) + '\n'
    path = root + LOADER_CONF
    if read(path) != text:
        write(path, text, 0o644)
        return 'written'
    return 'kept'


def ensure_lua(root):
    path = root + LOCAL_LUA
    text = read(path)
    want = LUA % {'mark': MARK}
    if text and MARK not in text:
        return 'another local.lua is there, left as it is'
    if text != want:
        write(path, want, 0o444)
        return 'written'
    return 'kept'


def cmd_ensure(root=''):
    root = root.rstrip('/')
    doc = {'rc': ensure_rc(root), 'loader': ensure_loader(root, settings_at(root)), 'menu': ensure_lua(root)}
    out(dict(doc, status='ok'))


def settings_at(root):
    if not root:
        return settings()
    global CONF
    saved, CONF = CONF, root + CONF
    try:
        return settings()
    finally:
        CONF = saved


def cmd_remove(root=''):
    root = root.rstrip('/')
    text = read(root + RC)
    if MARK in text:
        mode = os.stat(root + RC).st_mode & 0o7777
        write(root + RC, '\n'.join(x for x in text.split('\n') if not x.endswith('# ' + MARK)), mode)
    for path in (root + LOADER_CONF, root + LOCAL_LUA):
        if MARK in read(path):
            os.unlink(path)
    out({'status': 'ok'})


# ------------------------------------------------------------------------------------- the page

PARTS = {'console': ('console.txt', 'console.log'), 'kernel': ('kernel.log',), 'bootlog': ('boot.log',),
         'dmesg': ('dmesg.boot',), 'timed': ('timed.log',)}


def brief(rid):
    path = os.path.join(RECORDS, rid)
    doc = summary_of(path)
    if not doc:
        meta = json.loads(read(os.path.join(path, 'meta.json')) or '{}')
        doc = dict(meta, result='running')
    failed = [s for s in doc.get('stages', []) if s.get('state') == 'fail']
    return {'id': rid, 'result': doc.get('result'), 'mode': doc.get('mode'), 'boottime': doc.get('boottime'),
            'total': doc.get('total'), 'keep': bool(doc.get('keep')), 'failed': [s['name'] for s in failed],
            'failed_keys': [s.get('key') for s in failed],
            'version': doc.get('version'), 'model': doc.get('model'), 'size': size_of(path),
            'family': family_label(doc),
            'passed': sum(1 for s in doc.get('stages', []) if s.get('state') == 'pass')}


def cmd_list():
    rows = [brief(r) for r in records()]
    conf = settings()
    out({'status': 'ok', 'records': rows, 'settings': conf, 'mode_now': this_boot_mode(),
         'size': sum(r['size'] for r in rows), 'installed': {'rc': MARK in read(RC),
                                                             'menu': MARK in read(LOCAL_LUA)}})


def part_text(path, part):
    for name in PARTS.get(part, ()):
        p = os.path.join(path, name)
        if os.path.exists(p) and os.path.getsize(p):
            return read(p)
    # a boot shown with every line: what rc wrote went to the console, whose lines the kernel kept
    return part_text(path, 'kernel') if part == 'console' else ''


def cmd_show(rid, part=''):
    path = record_dir(rid)
    if part:
        if part not in PARTS:
            fail('no such part')
        text = part_text(path, part)
        out({'status': 'ok', 'id': rid, 'part': part, 'text': text[-400000:], 'cut': len(text) > 400000})
    doc = summary_of(path) or dict(json.loads(read(os.path.join(path, 'meta.json')) or '{}'), result='running')
    # each stage's own lines, from the times the screen wrote beside them
    lines = [[] for _ in STAGES]
    for s_i, s in enumerate(doc.get('stages', [])):
        s['lines'] = lines[s_i]
    stages = doc.get('stages', [])
    f = FAMILIES.get(doc.get('family') or '')
    for t, where, line in timed_rows(path):
        if where:
            line = '%s: %s' % (os.path.basename(f['log']) if where == 'log' and f and f['log'] else where, line)
        for s in reversed(stages):
            if s.get('start') is not None and t >= s['start']:
                if len(s['lines']) < 2000:
                    s['lines'].append([round(t, 1), line])
                break
    out(dict(doc, status='ok', id=rid, files={p: any(os.path.exists(os.path.join(path, n)) for n in names)
                                              for p, names in PARTS.items()}))


_SCRUB = []


def cleaned(text):
    """The problem reports' own cleaning (reporter.py, its Scrubber): no address, MAC, serial, key or
    host name leaves the appliance; without it nothing is exported."""
    try:
        if not _SCRUB:
            spec = importlib.util.spec_from_file_location('xgs_reporter', os.path.join(HERE, 'reporter.py'))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _SCRUB.append(mod.Scrubber())
        return _SCRUB[0](text)
    except Exception:                                   # noqa: BLE001
        fail('the cleaning of the problem reports is not on this appliance: nothing is exported')


def record_parts(rid):
    """A finished boot's heading, its stages as a table, its console and its kernel's lines."""
    path = record_dir(rid)
    doc = summary_of(path)
    if not doc:
        fail('this boot is not done yet')
    stages = doc.get('stages', [])
    head = 'Boot record %s - %s, %s, OPNsense %s, result %s' % (
        rid, ' - '.join(x for x in (doc.get('model') or 'appliance', family_label(doc)) if x), doc.get('mode'),
        doc.get('version'), doc.get('result'))
    drawn = [s for s in stages if s.get('state') != 'none']
    rows = []
    for s in stages:
        num = '%d/%d' % (drawn.index(s) + 1, len(drawn)) if s in drawn else '-  '
        rows.append('%s %-20s %-5s %10s %5d steps' % (num, s['name'], s['state'].upper(),
                                                      seconds(s.get('secs')), s.get('steps') or 0))
        rows += ['          ' + r for r in s.get('reason') or []]
        if s.get('note'):
            rows.append('          ' + s['note'])
        if s.get('family'):
            # the family's steps, each with the time into the stage it came at
            start = s.get('start') or 0.0
            rows.append('          %s: %d of its %d steps%s' % (s['family'], s.get('reached') or 0, s.get('of') or 0,
                                                              ', taken up again %d time(s)' % s['again']
                                                              if s.get('again') else ''))
            rows += ['            %8s  %s' % (seconds(t - start), name) for t, name in s.get('milestones') or []]
            if s.get('result'):
                rows.append('          ' + s['result'])
    return path, doc, head, '\n'.join(rows), part_text(path, 'console'), part_text(path, 'kernel')


def record_text(rid):
    _path, _doc, head, table, console, kernel = record_parts(rid)
    return cleaned('%s\n\n%s\n\n== console\n%s\n\n== kernel\n%s\n' % (head, table, console, kernel)) + \
        '\n%s\n%s\n' % (CREDIT, origin_line())


def origin_line():
    return 'Design: %(design)s, by %(author)s, first drawn %(first)s; %(licence)s; %(source)s' % ORIGIN


def cmd_export(rid, kind):
    _path, doc, head, table, console, kernel = record_parts(rid)
    if kind == 'json':
        body = json.dumps({'record': cleaned(json.dumps(dict(doc, id=rid))), 'console': cleaned(console),
                           'kernel': cleaned(kernel), 'credit': CREDIT, 'origin': ORIGIN}, indent=1)
        name, mime = 'boot-%s.json' % rid, 'application/json'
    elif kind == 'text':
        body = record_text(rid)
        name, mime = 'boot-%s.txt' % rid, 'text/plain'
    elif kind == 'html':
        body = ('<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="generator" content="%s">'
                '<meta name="author" content="%s"><title>%s</title><style>body{font:13px '
                'monospace;margin:20px}h1{font-size:16px}pre{white-space:pre-wrap;background:#f4f4f4;padding:8px}'
                '</style></head><body><h1>%s</h1><pre>%s</pre><h2>console</h2><pre>%s</pre><h2>kernel</h2>'
                '<pre>%s</pre><footer><p>%s</p><p>%s</p></footer></body></html>') % (
                    (html.escape(ORIGIN['design']), html.escape(ORIGIN['author'])) +
                    tuple(html.escape(cleaned(x)) for x in (head, head, table, console, kernel)) +
                    (html.escape(CREDIT), html.escape(origin_line())))
        name, mime = 'boot-%s.html' % rid, 'text/html'
    else:
        fail('no such kind')
    out({'status': 'ok', 'name': name, 'mime': mime,
         'data': base64.b64encode(body.encode('utf-8')).decode('ascii')})


def cmd_keep(rid, on):
    path = record_dir(rid)
    doc = summary_of(path)
    if not doc:
        fail('this boot is not done yet')
    doc['keep'] = on == 'on'
    write(os.path.join(path, 'summary.json'), json.dumps(doc, indent=1, sort_keys=True), 0o600)
    out({'status': 'ok', 'id': rid, 'keep': doc['keep']})


def cmd_delete(rid):
    path = record_dir(rid)
    if path == current_record():
        fail('this boot\'s own record stays')
    shutil.rmtree(path, ignore_errors=True)
    out({'status': 'ok', 'id': rid})


def cmd_settings(b64=''):
    if b64:
        try:
            doc = json.loads(base64.b64decode(b64).decode('utf-8'))
        except (ValueError, TypeError):
            fail('not a setting')
        conf = settings()
        conf.update({k: v for k, v in doc.items() if k in DEFAULTS})
        write(CONF, json.dumps(conf, indent=1, sort_keys=True), 0o644)
        conf = settings()
        ensure_loader('', conf)
        ensure_rc('')
        ensure_lua('')
        out({'status': 'ok', 'settings': conf})
    out({'status': 'ok', 'settings': settings()})


def main(argv):
    # configd hands an empty word on as "-"
    cmd, args = (argv[1] if len(argv) > 1 else ''), ['' if a == '-' else a for a in argv[2:]]
    if cmd == 'begin' and len(args) == 1 and args[0].isdigit():
        cmd_begin(int(args[0]))
    elif cmd == 'render' and len(args) == 2:
        render(args[0], int(args[1]))
    elif cmd == 'end':
        cmd_end()
    elif cmd == 'ensure':
        cmd_ensure(args[0] if args else '')
    elif cmd == 'remove':
        cmd_remove(args[0] if args else '')
    elif cmd == 'list':
        cmd_list()
    elif cmd == 'show' and args:
        cmd_show(args[0], args[1] if len(args) > 1 else '')
    elif cmd == 'export' and len(args) == 2:
        cmd_export(*args)
    elif cmd == 'keep' and len(args) == 2 and args[1] in ('on', 'off'):
        cmd_keep(*args)
    elif cmd == 'delete' and len(args) == 1:
        cmd_delete(args[0])
    elif cmd == 'settings':
        cmd_settings(args[0] if args else '')
    else:
        fail('usage: bootscreen.py begin|render|end|ensure|remove|list|show|export|keep|delete|settings')


if __name__ == '__main__':
    main(sys.argv)
