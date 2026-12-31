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
"""The system disk's eMMC on XGS: Overview (scripts/xgs/emmc.py), without an eMMC.

The card is a stand-in for mmcsd's MMC_IOC_CMD that answers with killahop's EXT_CSD, the one they read
on their own XGS 87 under Linux (#1218), read from their file in docs/measurements/xgs87-killahop. It
checks what a card would be sent: the device opened read-only, struct mmc_ioc_cmd in its 72 bytes, CMD8
with the flags of an R1 answer with data, one block of 512 bytes, nothing written; and it answers into
the buffer data_ptr names, as mmcsd's copyout() does. Then the answer decoded as killahop's reading is;
a card that refuses the command, and a device that is not there, said and not fatal; a system disk that
is no eMMC, where the card is never asked; and the script run whole, where the device is a plain file
and the kernel's own ioctl refuses it.

The settings that cut writes, from made-up config.xml files: a new install's, where OPNsense's defaults
stand; one with every one of them chosen; a remote target that is disabled; a Maximum preserved files
that is not a number; Reporting: Health's switch saved off; and the RAM disks' mounts, a setting saved
since the boot said as pending either way. And every setting the script reports has its words on the
page, and every word there a setting.

system-disk.sh itself, with its own stand-ins, where /bin/sh is: UFS on OPNsense's gpt/rootfs label on
mmcsd0, and the same on a USB disk, where nothing is read.

    python3 tools/test-emmc.py"""
import ctypes
import errno
import importlib.util
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XGS = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs')
SCRIPT = os.path.join(XGS, 'emmc.py')
SYSTEMDISK = os.path.join(XGS, 'system-disk.sh')
VIEW = os.path.join(ROOT, 'src', 'opnsense', 'mvc', 'app', 'views', 'OPNsense', 'XGS', 'status.volt')
READINGS = os.path.join(ROOT, 'docs', 'measurements', 'xgs87-killahop', 'ext-csd.md')
spec = importlib.util.spec_from_file_location('emmc', SCRIPT)
emmc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(emmc)
SH = '/bin/sh' if os.path.exists('/bin/sh') else None

failures = 0


def check(name, got, want):
    global failures
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ' - got %r, want %r' % (got, want)))


def skip(name, why):
    print('skip %s - %s' % (name, why))


with open(READINGS, encoding='utf-8') as f:
    part = f.read().split('\n## Read by Linux', 1)[1].split('\n## ', 1)[0]
LINUX = bytes.fromhex(re.findall(r'^[0-9a-f]{1024}$', part, re.M)[0])

tmp = tempfile.TemporaryDirectory()
DEV = os.path.join(tmp.name, 'dev')
os.makedirs(DEV)
with open(os.path.join(DEV, 'mmcsd0'), 'wb'):
    pass
emmc.MMCDEV = DEV

# The card: what it was sent, and what it answers.
sent = []
opened = []
answer = {'data': LINUX, 'error': None}


def card(fd, request, arg):
    fields = struct.unpack('=iiII4IIII4IIQ', bytes(arg))
    sent.append({'request': request, 'size': len(arg), 'write_flag': fields[0], 'is_acmd': fields[1],
                 'opcode': fields[2], 'arg': fields[3], 'flags': fields[8], 'blksz': fields[9],
                 'blocks': fields[10]})
    if answer['error'] is not None:
        raise OSError(answer['error'], os.strerror(answer['error']))
    ctypes.memmove(fields[-1], answer['data'], len(answer['data']))
    return 0


real_open = os.open


def watched_open(path, flags, *rest):
    opened.append((os.path.basename(path), flags))
    return real_open(path, flags, *rest)


emmc.ioctl = card
os.open = watched_open
try:
    got = emmc.read_ext_csd('mmcsd0')
finally:
    os.open = real_open
check('the device opened read-only', opened, [('mmcsd0', os.O_RDONLY)])
check('MMC_IOC_CMD, _IOWR(\'M\', 0, 72 bytes): 0xc0484d00',
      [sent[0]['request'], (3 << 30) | (72 << 16) | (ord('M') << 8)], [0xc0484d00, 0xc0484d00])
check('struct mmc_ioc_cmd: 72 bytes, data_ptr at 64', [sent[0]['size'], struct.calcsize('=iiII4IIII4II')], [72, 64])
check('CMD8, SEND_EXT_CSD, argument 0, not an application command, nothing written',
      [sent[0][k] for k in ('opcode', 'arg', 'is_acmd', 'write_flag')], [8, 0, 0, 0])
check('the flags of an R1 answer with data, 0x35', sent[0]['flags'],
      (1 << 0) | (1 << 2) | (1 << 4) | (1 << 5))
check('one block of 512 bytes', [sent[0]['blksz'], sent[0]['blocks']], [512, 1])
check("the card's answer handed back whole", got, LINUX)

emmc.disks = lambda: ['mmcsd0']
emmc.memory_disks = lambda: set()
config = os.path.join(tmp.name, 'config.xml')
with open(config, 'w', encoding='utf-8', newline='') as f:
    f.write('<?xml version="1.0"?>\n<opnsense><system/></opnsense>\n')
emmc.CONFIG = config
out = emmc.report()
check('an eMMC as the system disk: said, with its name', [out['emmc'], out['disk'], out['read']], [True, 'mmcsd0', True])
check("its wear as killahop's reading decodes: 10 to 20 % used, the reserved blocks normal, type B not defined",
      [out['card']['life_a'], out['card']['pre_eol']['state'], out['card']['life_b']['state'], out['card']['level']],
      [{'value': 2, 'state': 'used', 'low': 10, 'high': 20}, 'normal', 'undefined', 'ok'])
check('the answer is JSON', json.loads(json.dumps(out, sort_keys=True)) == out, True)

answer['error'] = errno.EIO
out = emmc.report()
check('a card that fails the command: not read, why, and the settings still there',
      [out['read'], os.strerror(errno.EIO) in out['reason'], 'card' in out, len(out['settings'])], [False, True, False, 7])
answer['error'] = None
emmc.MMCDEV = os.path.join(tmp.name, 'none')
out = emmc.report()
check('a device that is not there: not read, and why', [out['read'], 'card' in out, bool(out['reason'])], [False, False, True])
emmc.MMCDEV = DEV

sent.clear()
for name, found in (('a USB disk', ['da0']), ('an SSD on NVMe', ['nda0']), ('nothing the script could follow', []),
                    ('a name that only starts like one', ['mmcsd0s1'])):
    emmc.disks = lambda found=found: found
    check('the system disk on %s: no eMMC, and nothing else said' % name, emmc.report(), {'emmc': False})
check('no card asked where the system disk is no eMMC', sent, [])
emmc.disks = lambda: ['mmcsd0']

emmc.CONFIG = os.path.join(tmp.name, 'missing.xml')
check('config.xml not read: the card still said, no settings', [emmc.report()['read'], emmc.report()['settings']], [True, None])


def settings(xml, tmpfs=frozenset()):
    return {s['id']: s for s in emmc.settings(ET.fromstring(xml), tmpfs)}


def differs(xml, tmpfs=frozenset()):
    return sorted(k for k, s in settings(xml, tmpfs).items() if s['differs'])


NEW = '<opnsense><system><hostname>fw</hostname></system><OPNsense><Syslog><general><enabled>1</enabled>' \
      '<loglocal>1</loglocal><maxpreserve>31</maxpreserve></general><destinations/></Syslog></OPNsense></opnsense>'
s = settings(NEW)
check('the order the page lists them in', list(s),
      ['var_log_ram', 'tmp_ram', 'swap_file', 'remote_log', 'logs_kept', 'health_graphs', 'netflow_local'])
check("a new install's: both RAM disks off, the health graphs on",
      differs(NEW), ['health_graphs', 'tmp_ram', 'var_log_ram'])
check('no remote target and 31 days kept are said once /var/log is in memory, not before',
      differs(NEW.replace('<hostname>', '<use_mfs_var>1</use_mfs_var><hostname>')),
      ['health_graphs', 'logs_kept', 'remote_log', 'tmp_ram'])
check('the swap file off and NetFlow not captured here, as OPNsense leaves them', [s['swap_file']['on'], s['netflow_local']['on']],
      [False, False])
check('what waits for a reboot: the RAM disks and the swap file', sorted(k for k, v in s.items() if v['reboot']),
      ['swap_file', 'tmp_ram', 'var_log_ram'])
check('31 kept, 7 the most', [s['logs_kept']['value'], s['logs_kept']['most']], [31, 7])
check('with no section at all, the models\' defaults: 31 kept, the health graphs on, NetFlow off',
      [settings('<opnsense/>')['logs_kept']['value'], settings('<opnsense/>')['health_graphs']['on'],
       settings('<opnsense/>')['netflow_local']['on']], [31, True, False])

ALL = '<opnsense><system><use_mfs_var>1</use_mfs_var><use_mfs_tmp>1</use_mfs_tmp></system><OPNsense>' \
      '<Syslog><general><maxpreserve>7</maxpreserve></general><destinations><destination uuid="a">' \
      '<enabled>1</enabled><transport>udp4</transport></destination></destinations></Syslog>' \
      '<SystemHealth><enabled>0</enabled></SystemHealth><Netflow><collect><enable>0</enable></collect></Netflow>' \
      '</OPNsense></opnsense>'
check('every one chosen, the RAM disks mounted: nothing differs, nothing pending',
      [differs(ALL, {'/var/log', '/tmp'}), [k for k, v in settings(ALL, {'/var/log', '/tmp'}).items() if v.get('pending')]],
      [[], []])
check('the RAM disks saved on since the boot: pending, and no longer differing',
      [(v['now'], v['pending'], v['differs']) for k, v in settings(ALL).items() if k in ('var_log_ram', 'tmp_ram')],
      [(False, True, False)] * 2)
check('/var/log still in memory after its setting was turned off: pending, and differing',
      [settings(NEW, {'/var/log'})['var_log_ram'][k] for k in ('now', 'pending', 'differs')], [True, True, True])
check('the mounts not read: nothing said pending', [settings(ALL, None)['var_log_ram'][k] for k in ('now', 'pending')],
      [None, False])
check('the swap file on: differs, and waits for a reboot',
      [(v['differs'], v['reboot']) for k, v in settings('<opnsense><system><use_swap_file>2048</use_swap_file></system>'
                                                         '</opnsense>').items() if k == 'swap_file'], [(True, True)])
check('a remote target that is disabled is none',
      settings(ALL.replace('<enabled>1</enabled><transport>', '<enabled>0</enabled><transport>'))['remote_log']['differs'], True)
check('a remote target with no enabled element is on, as its model has it',
      settings(ALL.replace('<enabled>1</enabled><transport>', '<transport>'))['remote_log']['differs'], False)
check('8 kept differs', settings(ALL.replace('<maxpreserve>7<', '<maxpreserve>8<'))['logs_kept']['differs'], True)
check('a Maximum preserved files that is no number: 31, as unset',
      settings(ALL.replace('<maxpreserve>7<', '<maxpreserve>x<'))['logs_kept']['value'], 31)
check("the health graphs' switch saved empty: off, as the model's isEmpty() reads it",
      settings(ALL.replace('<SystemHealth><enabled>0</enabled>', '<SystemHealth><enabled/>'))['health_graphs']['on'], False)
check('NetFlow captured here: differs',
      settings(ALL.replace('<enable>0</enable>', '<enable>1</enable>'))['netflow_local']['differs'], True)

# The page: every setting has its words, and nothing else does.
with open(VIEW, encoding='utf-8') as f:
    view = f.read()
block = re.search(r'const EMMC_WRITES = \{(.*?)\n        \};', view, re.S)
words = re.findall(r'^\s{12}(\w+): \[', block.group(1), re.M) if block else []
check("every setting the script reports has its words on XGS: Overview, and only those", words, list(s))
check('the page asks api/xgs/status/emmc', "'/api/xgs/status/emmc'" in view, True)

# The script run whole: the device a plain file, which the kernel's ioctl refuses. It needs a real
# fcntl.ioctl and /bin/sh, so not on Windows.
if SH and hasattr(os, 'fork'):
    stand_in = os.path.join(tmp.name, 'disks.sh')
    with open(stand_in, 'w', encoding='utf-8', newline='') as f:
        f.write("printf 'mmcsd0\\n'\n")
    mounts = os.path.join(tmp.name, 'mounts')
    with open(mounts, 'w', encoding='utf-8', newline='') as f:
        f.write('zroot/ROOT/default\t/\tzfs\trw\t0 0\ntmpfs\t/var/log\ttmpfs\trw,size=1\t0 0\n')
    allxml = os.path.join(tmp.name, 'all.xml')
    with open(allxml, 'w', encoding='utf-8', newline='') as f:
        f.write(ALL)
    env = dict(os.environ, SYSTEMDISK=stand_in, MOUNTS=mounts, XGS_EMMC_CONFIG=allxml, XGS_EMMC_DEV=DEV)
    done = subprocess.run([sys.executable, SCRIPT], env=env, capture_output=True, text=True, errors='replace', timeout=60)
    out = json.loads(done.stdout)
    check('run whole on a plain file: exit 0, the ioctl refused and said, the settings read',
          [done.returncode, out['emmc'], out['read'], bool(out['reason']), [k['id'] for k in out['settings'] if k.get('pending')]],
          [0, True, False, True, ['tmp_ram']])
    env['XGS_EMMC_CONFIG'] = os.path.join(tmp.name, 'broken.xml')
    with open(env['XGS_EMMC_CONFIG'], 'w', encoding='utf-8', newline='') as f:
        f.write('<opnsense><system>')
    out = json.loads(subprocess.run([sys.executable, SCRIPT], env=env, capture_output=True, text=True,
                                    errors='replace', timeout=60).stdout)
    check('run whole with a config.xml that does not parse: no settings, no failure', [out['emmc'], out['settings']], [True, None])

    # system-disk.sh itself, with its own stand-ins: UFS on gpt/rootfs, on the eMMC and on a USB disk.
    conftxt = os.path.join(tmp.name, 'conftxt')
    env = dict(os.environ, SYSTEMDISK=SYSTEMDISK, MOUNTS=os.path.join(tmp.name, 'ufs'), CONFTXT=conftxt,
               XGS_EMMC_CONFIG=allxml, XGS_EMMC_DEV=DEV)
    with open(env['MOUNTS'], 'w', encoding='utf-8', newline='') as f:
        f.write('/dev/gpt/rootfs\t/\tufs\trw\t1 1\ndevfs\t/dev\tdevfs\trw\t0 0\n')
    for disk, want in (('mmcsd0', True), ('da0', False)):
        with open(conftxt, 'w', encoding='utf-8', newline='') as f:
            f.write('0 DISK %s 15758000128 512 hd 0 sc 0\n1 PART %sp3 15000000000 512 i 3 o 1000000 ty freebsd-ufs\n'
                    '2 LABEL gpt/rootfs 15000000000 512 i 0 o 0\n' % (disk, disk))
        out = json.loads(subprocess.run([sys.executable, SCRIPT], env=env, capture_output=True, text=True,
                                        errors='replace', timeout=60).stdout)
        check('system-disk.sh: the root on gpt/rootfs on %s - %s' % (disk, 'an eMMC' if want else 'no eMMC'),
              [out['emmc'], out.get('disk')], [want, 'mmcsd0' if want else None])
else:
    skip('the script run whole, and system-disk.sh', 'no /bin/sh or no fork here')

tmp.cleanup()
print('%d failure(s)' % failures)
sys.exit(1 if failures else 0)
