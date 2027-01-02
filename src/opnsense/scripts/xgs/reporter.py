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
"""
Problem reports: what went wrong on this appliance, found in its own logs and state, cleaned of
anything that identifies the machine or its networks, and filed as a GitHub issue in the repository
of the part it belongs to - through a relay, so that nobody needs a GitHub account to report one.

    reporter.py collect          find new problems and queue them; send them if sending is automatic
    reporter.py boot             at boot: whether the last boot ended cleanly, then collect
    reporter.py list             the queue as JSON, for the page
    reporter.py show <id>        exactly what is sent for one report, as JSON
    reporter.py send <id>        send one report now, whatever the mode (the page's Send)
    reporter.py dismiss <id>     forget one report; it is not sent, and comes back only if it recurs -
                                 a condition once it has cleared and come back, or changed
    reporter.py manual <b64>     a report written by the owner: base64 of JSON {title, description, part}
    reporter.py acknowledge      the owner has seen how reporting works; the notice goes away
    reporter.py system           the appliance block every report carries, as JSON

WHAT IS LOOKED AT, and nothing else (docs/problem-reports.md lists it for the owner):
  - the system log, this plugin's log and configd's: a line of severity error or worse from one of
    the parts' own programs, a kernel line from the coprocessor's drivers that says something failed,
    and a configd action of one of the parts that failed;
  - what such a line says was missing, a Python module or an action's python3, looked for again: what was
    away only while pkg replaced Python is not filed (#1457). For that, when pkg last changed a package;
    the record of a plugin's self-check, for a part it switched off meanwhile; and OPNsense's own firmware
    run, by its lock and the first and last lines of its output, for an action that failed inside it and
    does not say why;
  - PHP's error log, for a line in one of the parts' pages;
  - a kernel crash dump in /var/crash (read, never removed: OPNsense's own crash reporter owns it), a
    panic's or the record of a stop (stop_record.py);
  - at boot, whether the boot before ended in a shutdown at all, and what the host's chipset
    recorded as the cause of the reset (scripts/xgs/reset_reason.py);
  - the coprocessor's driver: attached on a board that has one, and ready ten minutes after boot;
  - its heartbeat with the fast path: taken as stopped since boot (scripts/xgs/fastpath.py);
  - the front ports' counters at each look, kept for the last hour and for the boot before, and a front
    port silent from the boot on: nothing received since the boot's first look, for ten minutes with its
    link and an address of its own while sending, where the boot before it did receive (#1238);
  - the driver module's kernel stamp against the running kernel;
  - the last update of this plugin, and a fan incident of os-fanctl.
Each part is looked at only when it is installed, and each one's reports go to its own repository.

WHAT LEAVES THE MACHINE is the text the page shows under View, and only that: built here, cleaned
here, posted as it is. Addresses (IPv4, IPv6, MAC), e-mail addresses, the SMBIOS serials and UUID,
the host and domain names, key material - the key of a business edition's subscription too - and
fingerprints are replaced before anything is stored.
The appliance is named by a hash that cannot be turned back into its serial.

THE MODE is the owner's: manual (the default since 2026-10-23: reports wait for Send), automatic
(each sent as it is found) or off (nothing is looked at and nothing is sent). It is read from the
settings, never assumed, and nothing leaves the machine unless the owner chose it.
"""

import base64
import datetime
import glob
import hashlib
import ipaddress
import json
import os
import re
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request

try:
    import fcntl
except ImportError:		# only away from the appliance, in the tests
    fcntl = None

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xgs_config  # noqa: E402

STATE = os.environ.get('XGS_REPORT_STATE', '/var/db/os-xgs-npu/reports')
QUEUE = os.path.join(STATE, 'queue')
CONFIG = os.environ.get('XGS_REPORT_CONFIG', '/conf/config.xml')
ROOT = os.environ.get('XGS_REPORT_ROOT', '')		# a prefix for every file read, for the tests
RELAY = 'https://reports.npuforge.org/v1/report'
RELAY_OVERRIDE = '/usr/local/etc/os-xgs-npu/report-relay'
OWNER = 'AbdelmonemAwad'
SCHEMA = 1

NEW_PER_DAY = 5			# new issues a day from one appliance, at most
UPDATES_PER_DAY = 20		# "seen again" notes a day, at most
RESEND_AFTER = 86400		# a report that recurs is mentioned again at most once a day
KEEP = 200			# reports kept in the queue
SCAN_LIMIT = 4 * 1024 * 1024	# bytes of one log read in one pass
EVIDENCE_LINES = 30
CRASH_EVIDENCE_LINES = 60	# a crash dump's: the trap, what came before it, and the backtrace
EVIDENCE_WIDTH = 400
READY_AFTER = 600		# seconds after boot by which the driver must be ready
# held by recover.sh for as long as it runs
RECOVER_LOCK = '/var/run/xgs-recover.lock'
INSTALL_LOG = '/var/db/os-xgs-npu/install-build.log'	# the installer's build of the module (install.sh)
BUILD_LOG_LINES = 12	# of it, the last lines a report of a driver that is not attached carries

# Each part, how to tell it is installed, the programs it logs under, the kernel devices it owns,
# and the paths that name it in PHP's error log and in configd's.
PARTS = [
    {
        'name': 'os-xgs-npu',
        'present': '/usr/local/opnsense/scripts/xgs',
        'tags': ('octep', 'octep-follow', 'octep-stop', 'npuep', 'npuctl', 'xgs-assign', 'xgs-switch'),
        'kernel': re.compile(r'^(?:octep|npuep)\d+:|^(?:oxp|npup)\d+:|^mvmgmt\d+:'),
        'paths': ('/OPNsense/XGS/', '/scripts/xgs/', '/scripts/octep/', '/scripts/npuctl/'),
    },
    {
        'name': 'os-fanctl',
        'present': '/usr/local/opnsense/scripts/fanctl',
        'tags': ('fanctl',),
        'kernel': None,
        'paths': ('/OPNsense/FanCtl/', '/scripts/fanctl/'),
    },
    {
        'name': 'os-frontpanel',
        'present': '/usr/local/opnsense/scripts/frontpanel',
        # "front-panel": its rc script's name from its first release, its screen client's and its
        # menu's since its 1.0.10. Those two logged as "frontpanel" before, which holds "ntp", and
        # OPNsense's NTP filter, program("ntp"), matches anywhere in a name: an older plugin's lines
        # under it are in the NTP log, which is not read here, and none of them is an error. The old
        # name stays in the list all the same.
        'tags': ('front-panel', 'frontpanel', 'LCDd'),
        'kernel': None,
        'paths': ('/OPNsense/FrontPanel/', '/scripts/frontpanel/'),
    },
    {
        'name': 'os-linkhealth',
        'present': '/usr/local/opnsense/scripts/linkhealth',
        'tags': ('linkhealth',),
        'kernel': None,
        'paths': ('/OPNsense/LinkHealth/', '/scripts/linkhealth/'),
    },
    {
        'name': 'os-netreport',
        'present': '/usr/local/opnsense/scripts/netreport',
        'tags': ('netreport',),
        'kernel': None,
        'paths': ('/OPNsense/NetReport/', '/scripts/netreport/'),
    },
    {
        'name': 'os-watchdog',
        'present': '/usr/local/opnsense/scripts/watchdog',
        'tags': ('os-watchdog',),
        'kernel': None,
        'paths': ('/OPNsense/Watchdog/', '/scripts/watchdog/'),
    },
    {
        'name': 'os-kernelfollow',
        'present': '/usr/local/opnsense/scripts/kernelfollow',
        'tags': ('kernelfollow',),
        'kernel': None,
        'paths': ('/OPNsense/KernelFollow/', '/scripts/kernelfollow/'),
    },
    {
        'name': 'os-blocklists',
        'present': '/usr/local/opnsense/scripts/blocklists',
        'tags': ('blocklists',),
        'kernel': None,
        'paths': ('/OPNsense/BlockLists/', '/scripts/blocklists/'),
    },
    {
        'name': 'os-portguard',
        'present': '/usr/local/opnsense/scripts/portguard',
        'tags': ('portguard',),
        'kernel': None,
        'paths': ('/OPNsense/PortGuard/', '/scripts/portguard/'),
    },
    {
        'name': 'os-fallbackcrypto',
        'present': '/usr/local/opnsense/scripts/fallbackcrypto',
        'tags': ('fallbackcrypto',),
        'kernel': None,
        'paths': ('/OPNsense/FallbackCrypto/', '/scripts/fallbackcrypto/'),
    },
    {
        'name': 'os-trafficpriority',
        'present': '/usr/local/opnsense/scripts/trafficpriority',
        # its rules hook logs under OPNsense's own name, "opnsense" (the filter reload's PHP; seen on the
        # second XGS 3300 on 2026-11-17), which every other part of OPNsense shares: those lines are not
        # taken by program, its PHP errors and configd's lines by path. Its self-check (docs/selfcheck.md,
        # 2026-12-02) logs under a name of its own
        'tags': ('trafficpriority',),
        'kernel': None,
        'paths': ('/OPNsense/TrafficPriority/', '/scripts/trafficpriority/', '/plugins.inc.d/trafficpriority.inc'),
    },
    {
        'name': 'os-appcontrol',
        'present': '/usr/local/opnsense/scripts/appcontrol',
        # its classifier and its cut (classify.py, cut.py). Not ndpiReader, of OPNsense's package ndpi:
        # the classifier runs it over each window's capture and reads what it prints (ndpi.py), and it
        # logs nothing of its own. Nor suricata, OPNsense's own Intrusion Detection, which carries the
        # Rules tab's rules among every other rule of its: its lines are not this part's alone
        'tags': ('appcontrol',),
        'kernel': None,
        'paths': ('/OPNsense/AppControl/', '/scripts/appcontrol/', '/plugins.inc.d/appcontrol.inc'),
    },
    {
        'name': 'os-useridentity',
        'present': '/usr/local/opnsense/scripts/useridentity',
        # its collector, the minute's expiry and its alerts (collector.py, expire.py, outbox.py); its
        # firewall hook logs under OPNsense's own name, "opnsense", as traffic priority's does: those
        # lines are not taken by program, its PHP errors and configd's lines by path
        'tags': ('useridentity',),
        'kernel': None,
        'paths': ('/OPNsense/UserIdentity/', '/scripts/useridentity/', '/plugins.inc.d/useridentity.inc'),
    },
    {
        'name': 'os-quota',
        'present': '/usr/local/opnsense/scripts/quota',
        # its minute's accounting (account.py); its block rules hook logs under OPNsense's own name,
        # "opnsense", as traffic priority's does: those lines are not taken by program
        'tags': ('quota',),
        'kernel': None,
        'paths': ('/OPNsense/Quota/', '/scripts/quota/', '/plugins.inc.d/quota.inc'),
    },
    {
        'name': 'os-modsecurity',
        'present': '/usr/local/opnsense/scripts/modsecurity',
        # its scripts log nothing of their own but the update, taken by its name in the message, and its
        # self-check (docs/selfcheck.md, 2026-12-02), under a name of its own. Apache's httpd, of the
        # package apache24 it runs with ModSecurity, writes its errors and the audit log to files of its
        # own (httpd.conf, through rotatelogs), not to the system log
        'tags': ('modsecurity',),
        'kernel': None,
        'paths': ('/OPNsense/ModSecurity/', '/scripts/modsecurity/', '/plugins.inc.d/modsecurity.inc'),
    },
    {
        'name': 'os-configaudit',
        'present': '/usr/local/opnsense/scripts/configaudit',
        # its audit (audit.py), under "cfgcheck": syslog-ng files "config" and "audit" by name in logs of
        # their own
        'tags': ('cfgcheck',),
        'kernel': None,
        'paths': ('/OPNsense/ConfigAudit/', '/scripts/configaudit/'),
    },
    {
        'name': 'os-whoisonline',
        'present': '/usr/local/opnsense/scripts/whoisonline',
        # its list and its Disconnect, under its own name
        'tags': ('whoisonline',),
        'kernel': None,
        'paths': ('/OPNsense/WhoIsOnline/', '/scripts/whoisonline/'),
    },
    {
        'name': 'os-filetypes',
        'present': '/usr/local/opnsense/scripts/filetypes',
        # its rules and their reload (make_rules.py, common.py). Not suricata, OPNsense's own Intrusion
        # Detection, which carries its rules among every other
        'tags': ('filetypes',),
        'kernel': None,
        'paths': ('/OPNsense/FileTypes/', '/scripts/filetypes/'),
    },
    {
        'name': 'os-hotspotpolicy',
        'present': '/usr/local/opnsense/scripts/hotspotpolicy',
        # its scripts and its rules hook, both under its own name
        'tags': ('hotspotpolicy',),
        'kernel': None,
        'paths': ('/OPNsense/HotspotPolicy/', '/scripts/hotspotpolicy/', '/plugins.inc.d/hotspotpolicy.inc'),
    },
    {
        'name': 'os-pimd',
        'present': '/usr/local/opnsense/scripts/pimd',
        # pimd, of OPNsense's package pimd, which it runs; its rules hook logs under OPNsense's own name,
        # "opnsense", as traffic priority's does: those lines are not taken by program
        'tags': ('pimd',),
        'kernel': None,
        'paths': ('/OPNsense/Pimd/', '/scripts/pimd/', '/plugins.inc.d/pimd.inc'),
    },
    {
        'name': 'os-sflow',
        'present': '/usr/local/opnsense/scripts/sflow',
        # its agent (agent.py, started by its rc script)
        'tags': ('sflow',),
        'kernel': None,
        'paths': ('/OPNsense/Sflow/', '/scripts/sflow/', '/plugins.inc.d/sflow.inc'),
    },
    {
        'name': 'os-clientless',
        'present': '/usr/local/opnsense/scripts/clientless',
        # its bridge (bridge.py, started by its rc script). Not "audit", which its sign-ins are logged
        # under: that is OPNsense's own audit log's name
        'tags': ('clientless',),
        'kernel': None,
        'paths': ('/OPNsense/Clientless/', '/scripts/clientless/', '/plugins.inc.d/clientless.inc'),
    },
    {
        'name': 'os-openwisp',
        'present': '/usr/local/opnsense/scripts/openwisp',
        # its status and its sync (status.py); the OpenWISP server runs elsewhere
        'tags': ('os-openwisp',),
        'kernel': None,
        'paths': ('/OPNsense/OpenWISP/', '/scripts/openwisp/'),
    },
]

# A driver line is a problem when it says something failed. device_printf carries no severity, so
# the words are what there is; these are the ones the two drivers use when something did not work.
# Not "not ready": octep prints "NPU not ready yet" while it waits for the coprocessor at every boot
# (twelve times in eight days of the XGS 3300's log, every one a normal boot), and the real failure
# says "refusing to start". A driver still not ready ten minutes after boot is from_driver()'s.
DRIVER_TROUBLE = re.compile(
    r'\b(?:failed|failure|timed out|refusing|refused|did not complete|giving up|'
    r'stuck|lost|stopped answering|never appeared|panic|error -?\d+)\b', re.IGNORECASE)
# A tally is not a failure. npuep prints "nwa: 44332 commands, 0 refused, 0 timed out" when it is
# unloaded, and two of its words are DRIVER_TROUBLE's - an unload on 2026-10-20 was reported as one
# (#599). A count of none is taken out of the line before the words are looked for.
NONE_COUNTED = re.compile(
    r'\b(?:0|no|none) (?:failed|failures?|timed out|refused|lost|stuck)\b', re.IGNORECASE)
# A port whose link went down is no failure of the driver's either: npuep says "Port7 lost its link:
# 16 connection(s) leaving by it taken back to the host" (octep the same in other words, "link down:
# ..."), what it does when a cable is pulled or the other end restarts. Its "lost" made it a driver
# problem on the XGS 136 - seventeen lines from 2026-11-15 to 11-18, each a lab restart or speed test
# (#1196).
LINK_LOST = re.compile(r'\blost its link\b', re.IGNORECASE)
# A duplicate IPv6 address on a port belongs to the owner's network, not to the driver. FreeBSD's
# neighbour discovery logs it under the port's name at error level, in three lines:
#   "npup1: DAD detected duplicate IPv6 address fd00::1: NS in/out/loopback=0/1/0, NA in=1"
#   "npup1: DAD complete for fd00::1 - duplicate found"
#   "npup1: manual intervention required"
# An XGS 107W's went out as the driver's three times (#1246).
# On the lab's XGS 136, 2026-12-07:
# - a port's address was re-added forty times while the far end asked for it every half second;
#   the port received no answer for its own address (0 of 40);
# - a second holder of the address on the far end gave those three lines every time (5 of 5).
# The driver sends no neighbour advertisement and tells the coprocessor no address.
# A link-local duplicate is still reported: it says two ports or two boxes share a hardware address,
# and the ports' hardware addresses are the driver's.
DAD_DUPLICATE = re.compile(r'^(\S+): DAD (?:detected duplicate IPv6 address|complete for) (\S+?):? ')
DAD_AFTER = re.compile(r'^(\S+): manual intervention required$')
# A coprocessor taken as gone under the bring-up of a boot, and taken up again by it, is not a failure
# of the driver's either. octep says "the coprocessor is taken as gone: its readiness register in BAR0
# lost its magic: it is being reset" (#768), and its "lost" made it one. Since #1340 the boot hook's
# bring-up takes such a coprocessor up again, and the boot comes up with its front ports; on the
# second XGS 3300 the report counted twelve of these lines by 2026-12-18, the last two from boots
# that ended "front ports ready after 216s" and "... 214s", 13 s before syslog-ng started (#1346).
# The line is one of the message buffer's: the bring-up runs from an early boot hook, before
# syslog-ng, which writes the buffer into the log when it starts, under its own time and after the
# kernel's "---<<BOOT>>---". Such a line is taken for the bring-up's when it is among those, and the
# bring-up's own log, the last line it had before that time, says the front ports were ready, with
# the coprocessor taken up again in the time that line gives. Any other is a failure, as before: a
# bring-up that did not finish, a coprocessor taken as gone once the boot is done, npuep's, or a line
# whose buffer this pass did not see begin.
TAKEN_AS_GONE = re.compile(r'^octep\d+: the coprocessor is taken as gone\b')
BOOT_MARK = '---<<BOOT>>---'
BUFFER_SECONDS = 10  # syslog-ng writes this boot's buffer within this of its first line
BRINGUP_LOG = '/var/log/octep-bringup.log'
BRINGUP_SCAN = 256 * 1024  # bytes of the bring-up's log read from its end
BRINGUP_LINE = re.compile(r'^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d) (.*)$')
BRINGUP_READY = re.compile(r'^front ports ready after (\d+)s\b')
BRINGUP_RETAKE = 'it is taken up again here'
BRINGUP_TO_SYSLOG = 600  # the bring-up's end at most this long before syslog-ng's start

SYSLOG = re.compile(r'^<(\d{1,3})>1 (\S+) \S+ (\S+) \S+ \S+ (?:\[[^\]]*\] )?(.*)$')
KERNEL_TEXT = re.compile(r'^(?:<(\d{1,3})>)?(?:\[\d+\] )?(.*)$')
PHP_LINE = re.compile(r'^\[([^\]]+)\] (PHP [A-Za-z ]+?):\s+(.*)$')


# ------------------------------------------------------------------------------------- small pieces

def path(p):
    return ROOT + p if ROOT else p


def run(argv, timeout=10):
    """A command's output, or '' when it is not there or fails: every source here is optional."""
    try:
        out = subprocess.run(argv, capture_output=True, text=True, errors='replace', timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return ''
    return out.stdout if out.returncode == 0 else ''


def succeeds(argv, timeout=30):
    """Whether a command exits 0 - savecore -C says whether a dump is waiting by its status alone."""
    try:
        return subprocess.run(argv, capture_output=True, timeout=timeout).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def sysctl(name):
    return run(['/sbin/sysctl', '-n', name]).strip()


def read(p, limit=None):
    try:
        with open(path(p), 'r', encoding='utf-8', errors='replace') as handle:
            return handle.read(limit) if limit else handle.read()
    except OSError:
        return ''


def load(name, default):
    try:
        with open(os.path.join(STATE, name), 'r', encoding='utf-8') as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return default


def save(name, value):
    os.makedirs(STATE, exist_ok=True)
    target = os.path.join(STATE, name)
    with open(target + '.new', 'w', encoding='utf-8') as handle:
        json.dump(value, handle, indent=1, sort_keys=True)
    os.replace(target + '.new', target)


def today():
    return time.strftime('%Y-%m-%d', time.gmtime())


def iso(ts):
    return time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime(ts)) if ts else ''


def boot_time():
    raw = sysctl('kern.boottime')
    match = re.search(r'sec = (\d+)', raw)
    return int(match.group(1)) if match else 0


# -------------------------------------------------------------------------------------- the settings

def settings():
    """The owner's choices from config.xml; manual when the plugin has never been saved."""
    out = {'mode': 'manual', 'email': ''}
    root = xgs_config.root(path(CONFIG))
    node = root.find('OPNsense/XGS/reporting') if root is not None else None
    if node is not None:
        mode = (node.findtext('mode') or '').strip()
        if mode in ('automatic', 'manual', 'off'):
            out['mode'] = mode
        out['email'] = (node.findtext('email') or '').strip()
    return out


def relay_url():
    override = read(RELAY_OVERRIDE).strip()
    return override if override.startswith('https://') else RELAY


# ------------------------------------------------------------------------------------- the cleaning

KEY_BLOCK = re.compile(r'-----BEGIN [A-Z ]+-----.*?-----END [A-Z ]+-----', re.DOTALL)
EMAIL = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')
# A MAC may be followed by a colon that is the sentence's ("... 02:00:00:00:53:01: moved"), and until
# 2026-12-02 such a MAC went out whole, as the IPv6 address below did (#1246): a colon after it keeps it
# whole now only when more of the token follows.
MAC = re.compile(r'(?<![0-9A-Fa-f:])(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}(?![0-9A-Fa-f])(?!:[0-9A-Fa-f:])')
# A MAC may also follow a word and a colon - "mac:02:00:00:00:53:01" - which the colon before it keeps
# whole above, or be written as three groups of four with dots - 0200.0000.5301. Until 2026-12-07 both
# went out whole; the relay takes them out too (#1264). These are the relay's two patterns
# (relay/worker.js, MAC and MAC_DOTTED), taken after the IPv6 addresses, as the relay takes them: an
# address's last six groups can read as a MAC ("2001:db8:de:ad:be:ef:00:01"), and taken first they
# would leave the address's start behind. A run of more than six pairs stays whole, as above: a pair
# before its colon keeps what follows unless the pair ends a word ("mac:" does, "7f:" does not).
MAC_AFTER_WORD = re.compile(r'(?<![0-9A-Fa-f])(?<!(?<!\w)[0-9A-Fa-f]{2}[:-])(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}'
                            r'(?![0-9A-Fa-f])(?![:-][0-9A-Fa-f])')
MAC_DOTTED = re.compile(r'(?<![0-9A-Fa-f.])(?:[0-9A-Fa-f]{4}\.){2}[0-9A-Fa-f]{4}(?![0-9A-Fa-f])(?!\.[0-9A-Fa-f])')
# An address may end a sentence, and a full stop after it is not a fifth part: "at 192.0.2.51." went
# out whole when a dot after the address kept it. What keeps a longer dotted number - 1.2.3.4.5 - is
# a digit beyond the dot, on either side. An IPv6 address may follow a word and a colon ("peer:..."),
# which kept it whole as well; a match that is not an address is put back by address() either way.
# And it may be followed by a colon that is the sentence's, as the kernel's duplicate-address line
# has it ("duplicate IPv6 address fd00::1: NS in/out..."): until 2026-12-02 such an address went out
# whole (#1246); the colon is matched with it and address() puts it back. A colon followed by more of
# the token still keeps it from matching, as before.
IPV4 = re.compile(r'(?<!\d)(?<!\d\.)(?:\d{1,3}\.){3}\d{1,3}(?:/\d{1,2})?(?!\.?\d)')
IPV6 = re.compile(r'(?<![\w.])(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f]{0,4}(?:%[\w.]+)?(?:/\d{1,3})?(?!\w)(?!:[\w:])')
# A disk's or a module's serial as the kernel and the tools print it, "Serial Number S3Z9...": the
# machine's own serials are taken out by name, a disk's are not known by name (the support bundle's
# dmesg.txt carried them).
SERIAL_NUMBER = re.compile(r'(?i)\b(serial number|s/n)(\s*[:=]?\s*)[\w-]{4,}')
# Where GEOM names a disk by its serial, the serial is a part of each line about it: diskid/DISK-S3Z9...p2. The
# partition behind it stays. And a number made with the time of day, as gpart gives one to each partition
# (gptid/...), ends in the address of a network card. OPNsense switches both kinds of name off; an owner may not.
DISK_LABEL = re.compile(r'\b(diskid/DISK-)[^\s/:,;()\[\]"\'<>]+?((?:p|s)\d{1,2}[a-h]?)?(?=\.?(?:[\s/:,;()\[\]"\'<>]|$))')
TIMED_UUID = re.compile(r'(?i)(?<![\w-])[0-9a-f]{8}-[0-9a-f]{4}-1[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}(?![\w-])')
# The number FreeBSD makes of the board's UUID and prints at each boot, "Setting hostid: 0x...": the UUID is taken
# out by name, and this one stays with the machine as long. A boot record carried it until 2026-12-30.
HOST_ID = re.compile(r'(?i)\b(hostid)(\s*[:=]\s*)(?:0x[0-9a-f]+|-?\d+)')
# The vendor's coprocessor build is a version of four parts that can read as an address -
# 21.0.0.169 - and the appliance table names it so: the table's own words keep it, and the support
# bundle's keys for it too (until 2026-11-22 its system.json and coprocessor.json had <ipv4> there).
VENDOR_BUILD = re.compile(r'(?:vendor build |\bsfversion |"(?:vendor_build|sfversion)":\s*")$')
# An OpenSSH public key on one line - its type, then base64 (AAAA at its start, unless a console that
# drops characters lost one) - and the same base64 alone, as a command that looks for the key in
# authorized_keys quotes it. Until 2026-11-22 both went out whole in an XGS 87's support bundle.
SSH_KEY = re.compile(r'\b((?:ssh|ecdsa|sk)-[\w@.-]+)\s+[A-Za-z0-9+/]{40,}={0,3}')
BARE_KEY = re.compile(r'(?<![A-Za-z0-9+/])AAAA[A-Za-z0-9+/]{40,}={0,2}')
# A key's fingerprint as the boot banner prints it - "SHA256" and sixteen hex pairs for the GUI's
# certificate, "SHA256" and base64 for an SSH host key - and the second line of pairs it runs onto.
FINGERPRINT = re.compile(r'\b(SHA256|SHA1|MD5)[: ]+(?:(?:[0-9A-Fa-f]{2}[ :]?){8,}|[A-Za-z0-9+/=]{16,})')
HEX_PAIRS = re.compile(r'\b(?:[0-9A-Fa-f]{2}[ :]){7,}[0-9A-Fa-f]{2}\b')
LONG_HEX = re.compile(r'\b[0-9A-Fa-f]{32,}\b')
# The subscription of OPNsense's business edition is a key, in five groups as a UUID's. OPNsense makes it
# a folder of its mirror's address - https://<mirror>/<key>/FreeBSD:15:amd64/... (its scripts/firmware/
# repos/OPNsense.php) - and pkg and fetch quote the whole address in what they print when they fail. This
# appliance's own is taken out wherever it stands (Scrubber). Whatever the configuration says - it may be
# unreadable at that moment, or hold another key by the time a log is read - one goes between two slashes,
# as OPNsense's own reader of the update's log takes it out (its scripts/firmware/read.sh), as the first
# folder of an address whatever follows it, and behind the word "subscription" on its line. Any other word
# of that form stays: configd names each request by one, GitHub a picture. Until 2026-12-28 all went out.
SUBSCRIPTION = r'[a-z0-9]{8}(?:-[a-z0-9]{4}){3}-[a-z0-9]{12}'
SUBSCRIPTION_KEY = re.compile(SUBSCRIPTION, re.IGNORECASE)
KEY_IN_ADDRESS = re.compile(r'(?<=/)' + SUBSCRIPTION + r'(?=/)', re.IGNORECASE)
KEY_FIRST_FOLDER = re.compile(r'(https?://[^\s/]+/)' + SUBSCRIPTION, re.IGNORECASE)
SUBSCRIPTION_NAMED = re.compile(r'subscription[^\n]*', re.IGNORECASE)


def kept_address(text):
    """Loopback, unspecified and link-local addresses say nothing about anybody's network - unless an
    IPv6 one carries a MAC address folded in by the EUI-64 rule (ff:fe in the middle of its last 64
    bits), which names the hardware exactly as the MAC does, and MACs are taken out (#844)."""
    try:
        addr = ipaddress.ip_address(text.split('%')[0].split('/')[0])
    except ValueError:
        return None
    if addr.version == 6 and addr.packed[11:13] == b'\xff\xfe':
        return False
    return addr.is_loopback or addr.is_unspecified or addr.is_link_local


class Scrubber:
    """Everything that names this machine or its networks, taken out of a piece of text."""

    def __init__(self):
        words = []
        for key in ('smbios.system.serial', 'smbios.system.uuid', 'smbios.planar.serial',
                    'smbios.chassis.serial', 'smbios.memory.serial'):
            value = run(['/bin/kenv', '-q', key]).strip()
            if len(value) >= 4 and value.lower() not in ('default string', 'none', 'unknown'):
                words.append(value)
        for line in read('/var/db/os-xgs-npu/npu-platform.txt').splitlines():
            key, _, value = line.partition('=')
            if key.endswith('.serial') and len(value.strip()) >= 4:
                words.append(value.strip())
        host = domain = ''
        root = xgs_config.root(path(CONFIG))
        system = root.find('system') if root is not None else None
        if system is not None:
            host = (system.findtext('hostname') or '').strip()
            domain = (system.findtext('domain') or '').strip()
            # "local" and the placeholder OPNsense's page offers are words, not keys: they stay.
            subscription = (system.findtext('firmware/subscription') or '').strip()
            if SUBSCRIPTION_KEY.fullmatch(subscription):
                words.append(subscription)
        names = []
        if host and domain:
            names.append('%s.%s' % (host, domain))
        if '.' in domain:
            names.append(domain)
        # A hostname left at a common word is not a name, and replacing it would eat the text.
        if len(host) >= 4 and host.lower() not in ('opnsense', 'firewall', 'localhost', 'router', 'gateway'):
            names.append(host)
        self.words = sorted(set(words), key=len, reverse=True)
        # The machine's names are taken whole, where a serial is taken wherever it stands: until
        # 2026-11-06 a host named "home" turned "homepage" into "<withheld>page". A label may stand
        # before one with its dot - vpn.example.org is withheld as vpn.<withheld>.
        self.names = [re.compile(r'(?<![\w-])%s(?![\w-])' % re.escape(name), re.IGNORECASE)
                      for name in sorted(set(names), key=len, reverse=True)]

    def __call__(self, text):
        if not text:
            return text
        text = str(text)
        # Whole things first: an address whose domain went first would leave its local part behind.
        text = KEY_BLOCK.sub('<key withheld>', text)
        text = SSH_KEY.sub(lambda m: m.group(1) + ' <key withheld>', text)
        text = BARE_KEY.sub('<key withheld>', text)
        text = KEY_IN_ADDRESS.sub('<key withheld>', text)
        text = KEY_FIRST_FOLDER.sub(r'\1<key withheld>', text)
        text = SUBSCRIPTION_NAMED.sub(lambda m: SUBSCRIPTION_KEY.sub('<key withheld>', m.group(0)), text)
        text = EMAIL.sub('<e-mail>', text)
        for word in self.words:
            text = re.sub(re.escape(word), '<withheld>', text, flags=re.IGNORECASE)
        for name in self.names:
            text = name.sub('<withheld>', text)
        text = FINGERPRINT.sub(lambda m: m.group(1) + ' <withheld>', text)
        text = MAC.sub('<mac>', text)
        text = HEX_PAIRS.sub('<withheld>', text)
        text = SERIAL_NUMBER.sub(lambda m: m.group(1) + m.group(2) + '<withheld>', text)
        text = DISK_LABEL.sub(lambda m: m.group(1) + '<withheld>' + (m.group(2) or ''), text)
        text = TIMED_UUID.sub('<withheld>', text)
        text = HOST_ID.sub(lambda m: m.group(1) + m.group(2) + '<withheld>', text)
        text = IPV6.sub(lambda m: address(m, '<ipv6>'), text)
        text = MAC_AFTER_WORD.sub('<mac>', text)
        text = MAC_DOTTED.sub('<mac>', text)
        text = IPV4.sub(lambda m: m.group(0) if VENDOR_BUILD.search(m.string, max(0, m.start() - 24), m.start())
                        else address(m, '<ipv4>'), text)
        text = LONG_HEX.sub('<hex>', text)
        return text


def address(match, label):
    """An address replaced by its label; something that only looks like one, or names nobody, kept.
    A link-local one made from a MAC is said to be link-local and keeps its zone and prefix length -
    fe80::...%pppoe0/64 becomes <ipv6 link-local>%pppoe0/64 - so the line still says what it was."""
    text = match.group(0)
    tail = ''
    kept = kept_address(text)
    if kept is None and text.endswith(':') and label == '<ipv6>':
        text, tail = text[:-1], ':'		# the sentence's colon, not the address's (#1246)
        kept = kept_address(text)
    if kept is None or kept:
        return match.group(0)
    bare = text.split('%')[0].split('/')[0]
    if label == '<ipv6>' and ipaddress.ip_address(bare).is_link_local:
        return '<ipv6 link-local>' + text[len(bare):] + tail
    return label + tail


def normalise(text):
    """What stays the same when the same problem happens again: no numbers, addresses or names."""
    text = str(text).lower()
    # A request id, as configd puts in every line: its four-digit groups are not caught below.
    text = re.sub(r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b', '#', text)
    text = re.sub(r'<[a-z -]+>', '#', text)
    text = re.sub(r'0x[0-9a-f]+', '#', text)
    text = re.sub(r'\b[0-9a-f]{8,}\b', '#', text)
    text = re.sub(r'\d+', '#', text)
    # A failed command as Python's subprocess and configd quote it - "Command '/usr/local/opnsense/
    # scripts/xgs/portstats.py show ' returned non-zero exit status 127" - keeps the program it ran; its
    # arguments go, as every other quoted string below. Until 2026-11-06 it went whole, and all the
    # failing configd actions of a part were one problem: three scripts that failed on 2026-10-18 and
    # 20 were three issues only while the request id still told them apart (#481, #581, #623).
    text = re.sub(r"\bcommand '(/[^\s']+)[^']*'", r'command \1', text)
    text = re.sub(r"'[^']*'|\"[^\"]*\"", '#', text)
    return ' '.join(text.split())


def brief(text, width):
    """text for a title, in width characters at most: cut between two words, and three dots say that it was.
    Until 2027-01-01 it was cut at the character - "its build failed (/var/db/os-xgs-npu/install" (#1417)."""
    if len(text) <= width:
        return text
    cut = text[:width - 3]
    at = cut.rfind(' ')
    return (cut[:at] if at > width // 2 else cut).rstrip(' ,;:-(\'"') + '...'


def fingerprint(part, kind, signature, key=None):
    """`key`, when a problem has one, is what names its subject - a model's assembly number - and is
    taken as it is: normalise() drops numbers, and two models' reports were one (#786)."""
    raw = '%s|%s|%s' % (part, kind, normalise(signature))
    if key:
        raw += '|' + str(key)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:16]


# --------------------------------------------------------------------------------- the appliance

def appliance_id():
    """A name for this machine that cannot be turned back into its serial."""
    parts = [run(['/bin/kenv', '-q', key]).strip()
             for key in ('smbios.planar.serial', 'smbios.system.uuid')]
    raw = 'xgs-report|' + '|'.join(parts)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:12]


def installed(name):
    try:
        record = json.loads(read('/usr/local/share/%s/installed.json' % name) or '{}')
    except ValueError:
        record = {}
    if not record:
        return None
    return {
        'commit': str(record.get('commit', ''))[:12],
        'date': str(record.get('date', '')),
        'source': str(record.get('source', '')),
    }


# The plugin's own folders. A file in one that its installer did not write is named as well, where the
# manifest is the installer's own list of what it copied: manifest.sources beside it, since 2026-12-02
# (install/manifest.sh, #1245). A manifest from before was every file in these folders, so none was.
PLUGIN_FOLDERS = ('/usr/local/opnsense/scripts/xgs', '/usr/local/opnsense/scripts/octep',
                  '/usr/local/opnsense/scripts/npuctl', '/usr/local/opnsense/mvc/app/controllers/OPNsense/XGS',
                  '/usr/local/opnsense/mvc/app/models/OPNsense/XGS', '/usr/local/opnsense/mvc/app/views/OPNsense/XGS')
# And its files among the system's own, by the names it gives them: the leftovers that run, as #1245's
# did - a cron job, an rc.syshook hook, a configd action. No other plugin of this project names a file so;
# the XGS image's first-boot hook does, and is not named.
PLUGIN_NAMED = ('/usr/local/etc/cron.d/xgs-*', '/usr/local/etc/cron.d/octep', '/usr/local/etc/cron.d/npuctl',
                '/usr/local/etc/rc.syshook.d/*/*-xgs-*', '/usr/local/etc/rc.syshook.d/*/*-octep*',
                '/usr/local/etc/rc.syshook.d/*/*-npuep*', '/usr/local/etc/rc.syshook.d/*/*-npuctl*',
                '/usr/local/opnsense/service/conf/actions.d/actions_xgs*.conf')
NOT_THE_PLUGINS = ('/usr/local/etc/rc.syshook.d/start/00-xgs-image-firstboot',)
NOT_WRITTEN_NAMED = 20


def modified_files():
    """The plugin's own files that differ from what its installer wrote, and those it did not write, by
    name only."""
    manifest = read('/usr/local/share/os-xgs-npu/manifest.sha256')
    if not manifest:
        return None
    changed = []
    listed = set()
    for line in manifest.splitlines():
        # sha256 -r: the digest, a space, the path
        digest, _, name = line.strip().partition(' ')
        name = name.strip()
        if not name:
            continue
        listed.add(name)
        try:
            with open(path(name), 'rb') as handle:
                now = hashlib.sha256(handle.read()).hexdigest()
        except OSError:
            changed.append(name + ' (missing)')
            continue
        if now != digest:
            changed.append(name)
    if os.path.exists(path('/usr/local/share/os-xgs-npu/manifest.sources')):
        # The leftovers that run come first: with them after the folders' files, twenty hand backups
        # in the folders took every name and a hand-made cron job was only counted (#1379).
        others = []
        for pattern in PLUGIN_NAMED:
            for found in sorted(glob.glob(path(pattern))):
                name = found[len(ROOT):] if ROOT else found
                if os.path.isfile(found) and name not in listed and name not in NOT_THE_PLUGINS \
                        and name not in others:
                    others.append(name)
        for folder in PLUGIN_FOLDERS:
            for top, folders, files in os.walk(path(folder)):
                folders[:] = sorted(entry for entry in folders if entry != '__pycache__')
                for entry in sorted(files):
                    name = os.path.join(top, entry)[len(ROOT):] if ROOT else os.path.join(top, entry)
                    if not entry.endswith('.pyc') and name not in listed and name not in others:
                        others.append(name)
        changed.extend(name + ' (not from the installer)' for name in others[:NOT_WRITTEN_NAMED])
        if len(others) > NOT_WRITTEN_NAMED:
            changed.append('and %d more not from the installer' % (len(others) - NOT_WRITTEN_NAMED))
    return changed


def module_stamp():
    """Whether the coprocessor's driver was built for the kernel that is running."""
    running = sysctl('kern.version').splitlines()
    running = running[0].strip() if running else ''
    for module in ('octep', 'npuep'):
        stamp = read('/boot/modules/%s.ko.kernel' % module).strip().splitlines()
        if stamp:
            return {'module': module, 'built_for': stamp[0].strip(), 'running': running,
                    'matches': stamp[0].strip() == running}
    return None


# The version a kernel file carries, read as install/kernel-follow.sh reads it for the stamp it writes
# (version_of_kernel_file) and install/verify.sh to tell a module that waits for its reboot.
KERNEL_VERSION = '/usr/bin/strings -a "$1" 2>/dev/null | /usr/bin/grep -m1 -E \'^FreeBSD [0-9].*stable/[^ ]+\''


def waits_for_its_reboot(stamp):
    """The kernel follower's state between an update and its reboot: the module rebuilt and stamped for
    the kernel in /boot, which the next boot runs, and the one it replaced kept as <module>.ko.prev,
    stamped for the running kernel - the one the bring-up loads (bringup.sh, 07-npuep) should the driver
    be loaded again before that boot. Neither then loads a module built for another kernel. A module
    built for the running kernel waits for nothing, whatever .prev an earlier update left beside it."""
    if stamp['matches']:
        return False
    ko = '/boot/modules/%s.ko' % stamp['module']
    kept = read(ko + '.prev.kernel').strip().splitlines()
    if not kept or kept[0].strip() != stamp['running'] or not os.path.isfile(path(ko + '.prev')):
        return False
    in_boot = run(['/bin/sh', '-c', KERNEL_VERSION, 'sh', path('/boot/kernel/kernel')]).strip()
    return stamp['built_for'] == in_boot


def kenv(key):
    value = run(['/bin/kenv', '-q', key]).strip()
    return '' if value.lower() == 'default string' else ' '.join(value.split())


PCI_LINE = re.compile(r'^([a-z]+)(\d+)@pci\S+\s+class=(0x[0-9a-f]+) rev=0x([0-9a-f]+) \S+ '
                      r'vendor=0x([0-9a-f]+) device=0x([0-9a-f]+)')


def pci_devices():
    """
    The host's network controllers and the coprocessor, as PCI reports them: the device, its ids,
    its revision and the name it gives itself. Two XGS 3300 boards differ here - the management
    port is an I210 on one and an I211 on the other - and a plugin that knew only one missed the
    other, so a report says which this one has.
    """
    out = []
    current = None
    for line in run(['/usr/sbin/pciconf', '-lv']).splitlines():
        match = PCI_LINE.match(line)
        if match:
            driver, unit, klass, rev, vendor, device = match.groups()
            wanted = klass.startswith('0x02') or driver in ('octep', 'npuep') or vendor in ('177d', '11ab')
            # The coprocessors by their ids first: the ARMADA's (11ab:7080) says it is a network
            # controller, and reports listed it as one, with "none seen" for the coprocessor.
            coprocessor = (vendor, device) in (('11ab', '7080'), ('177d', 'a300')) or driver in ('octep', 'npuep')
            current = {'device': driver + unit,
                       'class': 'coprocessor' if coprocessor or not klass.startswith('0x02') else 'network',
                       'id': '%s:%s' % (vendor, device), 'revision': rev, 'model': ''} if wanted else None
            if current is not None:
                out.append(current)
            continue
        named = re.match(r"^\s+device\s+=\s+'(.*)'", line)
        if current is not None and named:
            current['model'] = named.group(1).strip()
    return out


def driver_reading(generation, shift):
    """How the driver reads the coprocessor's software from its command numbering - the generation and
    the command shift coprocessor.py keeps beside the vendor build: a vendor version it knows, or none,
    and then what it sends of the commands from 36 on (the drivers' numbering header: 36 to 45 moved as
    the platform block was found, none from 46 on). '' when the driver has not said. A build of a
    version the driver has no row for shows here how it was taken: an owner's XGS 126 reported vendor
    build 20.0.0.222 on #812 (2026-11-07), and the driver knows 21, 22 and 23.

    Generation 0 with no shift placed, or a shift below 0, is not read as "no version it knows": before
    a driver has read the coprocessor's platform block - npuep once its channel is open, octep once the
    coprocessor is rpc_ready - it holds generation 0 and shift -1 too, and coprocessor.py may keep such a
    reading. All it says is that the numbering has not been placed."""
    if generation in (None, ''):
        return ''
    if str(generation) != '0':
        return 'read by the driver as vendor version %s' % generation
    try:
        step = int(shift)
    except (TypeError, ValueError):
        return 'the driver has not placed its command numbering'
    if step < 0:
        return 'the driver has not placed its command numbering; no command from 36 on is sent'
    return 'read by the driver as no vendor version it knows; commands 36 to 45 sent %s, none from 46 on' % (
        'as numbered' if step == 0 else '%d higher' % step)


def coprocessor_software():
    """The coprocessor's vendor build and its fast path's build, as scripts/xgs/coprocessor.py last
    read them, or {} before it has. A last look that could not read the coprocessor has none: the
    reading before it is kept beside it for this (until 2026-11-06 a report then had no vendor build)."""
    software = {}
    for name in ('coprocessor.json', 'coprocessor.last-good.json'):
        try:
            software = (json.loads(read('/var/db/os-xgs-npu/' + name) or '{}').get('software')) or {}
        except ValueError:
            software = {}
        if software:
            break
    fastpath = software.get('fastpath') or {}
    sdk = software.get('sdk') or {}
    # said only when a system copy comes from another SDK than the U-Boot that boots it (2026-10-29)
    differ = ', '.join('%s %s' % (p, (sdk.get('systems') or {}).get(p, '')) for p in sdk.get('differ') or [])
    return {'vendor_build': software.get('sfversion') or '',
            'fastpath': ('%s (%s)' % (fastpath['build'], fastpath.get('kind', ''))) if fastpath.get('build') else '',
            'driver_reads': driver_reading(software.get('generation'), software.get('cmd_shift')),
            'sdk_differ': ('U-Boot of SDK %s, system copies of another: %s' % (sdk.get('uboot'), differ)) if differ else '',
            'uboot_check': uboot_check_text(software.get('uboot_check'))}


def uboot_check_text(check):
    """The U-Boot match check (coprocessor.py, uboot_check), said only when it does not match."""
    check = check or {}
    if check.get('state') == 'other_sdk':
        return "U-Boot in the flash %s, not from the running copy's SDK %s" % (check.get('flash'), check.get('expected_sdk'))
    if check.get('state') == 'flash_changed':
        return 'U-Boot in the flash %s, last booted %s' % (check.get('flash'), check.get('booted'))
    return ''


def coprocessor_memory():
    """The coprocessor's memory errors as scripts/xgs/health.py last read its EDAC counters, every five
    minutes (svc-5-09, 2026-11-14): 'not read on this model' where it registers none (the ARMADA family)."""
    try:
        health = json.loads(read('/var/db/os-xgs-npu/health.json') or '{}')
    except ValueError:
        health = {}
    edac = health.get('edac') if isinstance(health, dict) else None
    if not isinstance(edac, dict):
        return 'not read yet'
    if not edac.get('counters'):
        return 'not read on this model'
    return '%s corrected, %s uncorrected (%s counters, the coprocessor up %s h)' % (
        edac.get('corrected'), edac.get('uncorrected'), edac.get('counters'), int(health.get('uptime_s') or 0) // 3600)


def kernel_row(version, build):
    """The report's Kernel row: the running kernel's release and the commit it was built from, both out
    of kern.version, and the kernel on disk beside it where an update has put another there for the
    next boot. Until 2026-11-06 the release came from freebsd-version -k, which reads the kernel on
    disk, and the commit from the running one: between an update and its reboot the row named a kernel
    that does not exist (the review's P10)."""
    release = re.search(r'^FreeBSD (\S+)', version[0]) if version else None
    row = ' '.join(filter(None, [release.group(1) if release else '', build.group(1) if build else '']))
    on_disk = run(['/bin/freebsd-version', '-k']).strip()
    if on_disk and release and on_disk != release.group(1):
        row += ' (the next boot takes %s, installed)' % on_disk
    return row or on_disk


def edition():
    """OPNsense's edition, 'business' or 'community', from its product's name: opnsense, opnsense-devel
    or opnsense-business. The relay files a report from the Business Edition in a private repository
    (relay/worker.js, place()); in one from a release before this it reads the version instead."""
    product = run(['/usr/local/sbin/opnsense-version', '-n']).strip()
    return 'business' if product.endswith('-business') else 'community'


def system_block():
    """What every report says about the machine it came from. Names and versions; no serials."""
    board = run(['/bin/sh', '/usr/local/opnsense/scripts/xgs/board.sh']).split()
    # A model of the range this project has no driver for (board.sh's "nodriver") is named by its system
    # version, not by an assembly number: its first word is that version. Nothing here reads its
    # coprocessor, if it has one, so a coprocessor's record on its disk is another appliance's.
    nodriver = len(board) > 2 and board[2] == 'nodriver'
    platform = {}
    for line in ('' if nodriver else read('/var/db/os-xgs-npu/npu-platform.txt')).splitlines():
        key, _, value = line.partition('=')
        # Names, revisions and vendors only: the serial and the MACs in the same file are never read.
        if key in ('npu0.device0', 'npu0.device1', 'npu0.assembly.partno', 'npu0.assembly.revision',
                   'npu0.assembly.vendor') or re.match(r'^npu0\.slot\w+\.assembly\.(vendor|partno|revision)$', key):
            platform[key] = value.strip()
    expansion = []
    try:
        ports = json.loads(run(['/usr/local/opnsense/scripts/xgs/portmap.py'], timeout=30) or '{}')
    except ValueError:
        ports = {}
    for bay, slot in sorted(((ports.get('module') or {}).get('slots') or {}).items()):
        expansion.append({'bay': bay, 'part': slot.get('assembly.partno', ''),
                          'revision': slot.get('assembly.revision', ''),
                          'vendor': slot.get('assembly.vendor') or platform.get('npu0.slot%s.assembly.vendor' % bay, '')})
    # The board's vendor is the first three letters of its SMBIOS serial (LAA, NEA - the two XGS 3300
    # here differ), and it is also in the coprocessor's record; the rest of the serial is never kept.
    serial_vendor = re.match(r'^([A-Z]{3})', kenv('smbios.planar.serial'))
    driver = ''
    for node in ('dev.octep.0', 'dev.npuep.0'):
        desc = sysctl(node + '.%desc')
        if desc:
            driver = node.split('.')[1]
            break
    try:
        memory = '%d GB' % round(int(kenv('smbios.memory.enabled')) / 1048576)
    except ValueError:
        memory = ''
    version = sysctl('kern.version').splitlines()
    build = re.search(r'-n\d+-([0-9a-f]{12})', version[0]) if version else None
    plugins = {}
    for part in PARTS[1:]:
        if os.path.isdir(path(part['present'])):
            plugins[part['name']] = installed(part['name']) or {'commit': 'unknown'}
    boot = boot_time()
    return {
        'model': ' '.join(filter(None, [kenv('smbios.system.maker'), kenv('smbios.system.product'),
                                        kenv('smbios.system.version')])),
        'board': {
            'assembly': platform.get('npu0.assembly.partno') or ('' if nodriver or not board else board[0]),
            'system_version': board[0] if nodriver else '',
            'revision': platform.get('npu0.assembly.revision') or kenv('smbios.planar.version'),
            'smbios_revision': kenv('smbios.planar.version'),
            'vendor': platform.get('npu0.assembly.vendor') or (serial_vendor.group(1) if serial_vendor else ''),
            'family': board[1] if len(board) > 1 else '',
            'research_and_development': len(board) > 2 and board[2] == 'rnd',
        },
        'pci': pci_devices(),
        'bios': ' '.join(filter(None, [kenv('smbios.bios.version'), kenv('smbios.bios.reldate')])),
        'processor': kenv('smbios.processor.version'),
        'memory': memory,
        'coprocessor': {
            'device': platform.get('npu0.device0', ''),
            'switch': platform.get('npu0.device1', ''),
            'driver': driver,
            'description': sysctl('dev.%s.0.%%desc' % driver) if driver else '',
            'barmap': sysctl('dev.octep.0.barmap_version') if driver == 'octep' else '',
            'ready': sysctl('dev.octep.0.ready') if driver == 'octep' else ('1' if driver else ''),
            # Its software as XGS: Overview last read it (scripts/xgs/coprocessor.py, at every boot):
            # the vendor build, and the build its fast path carries, which tells two appliances on
            # one vendor version apart (2026-10-29).
            'software': coprocessor_software(),
            # its memory's error counters (scripts/xgs/health.py), since 2026-11-14
            'memory_errors': coprocessor_memory(),
        },
        'expansion': expansion,
        'opnsense': run(['/usr/local/sbin/opnsense-version', '-v']).strip(),
        'edition': edition(),
        'kernel': kernel_row(version, build),
        'module': module_stamp(),
        'os-xgs-npu': installed('os-xgs-npu'),
        # an update that stopped before it finished: what it copied is in the modified files below
        'update_unfinished': update_unfinished(),
        'plugins': plugins,
        'modified': modified_files(),
        'uptime': int(time.time()) - boot if boot else None,
    }


def system_table(system):
    def ago(seconds):
        if seconds is None:
            return ''
        hours, rest = divmod(int(seconds), 3600)
        return '%d h %d m' % (hours, rest // 60)
    board = system.get('board') or {}
    cop = system.get('coprocessor') or {}
    soft = cop.get('software') or {}
    module = system.get('module') or {}
    own = system.get('os-xgs-npu') or {}
    stopped = system.get('update_unfinished') or {}
    if stopped:
        stopped = '; an update to %s started %s and did not finish' % (
            ('%s (%s)' % (stopped['tag'], stopped['sha'])) if stopped.get('tag') else stopped.get('sha', ''),
            iso(stopped.get('started_at')))
    def pci(kind):
        return '; '.join('%s: %s (%s rev %s)' % (d['device'], d['model'] or 'unnamed', d['id'], d['revision'])
                         for d in system.get('pci') or [] if d['class'] == kind) or 'none seen'
    revision = board.get('revision', '')
    if board.get('smbios_revision') and board['smbios_revision'] != revision:
        revision += ' (SMBIOS says %s)' % board['smbios_revision']
    rows = [
        ('Model', system.get('model', '')),
        ('Board', ', '.join(filter(None, [board.get('assembly', ''),
                                          ('vendor ' + board['vendor']) if board.get('vendor') else '',
                                          board.get('family', ''),
                                          ('system version %s, a model this project has no driver for'
                                           % board['system_version']) if board.get('system_version') else '']))),
        # On a line of its own: two XGS 3300 boards here are revision 17 and 09, and a plugin that
        # matched the first by its revision did not know the second.
        ('Board revision', revision or 'not read'),
        ('Processor', ', '.join(filter(None, [system.get('processor', ''), system.get('memory', '')]))),
        ('BIOS', system.get('bios', '')),
        ('Network controllers', pci('network')),
        ('Coprocessor', ', '.join(filter(None, [cop.get('device', ''),
                                                ('switch ' + cop['switch']) if cop.get('switch') else '',
                                                cop.get('description', ''),
                                                ('barmap ' + cop['barmap']) if cop.get('barmap') else '',
                                                ('ready ' + cop['ready']) if cop.get('ready') else '']))),
        ('Coprocessor on PCI', pci('coprocessor')),
        ('Coprocessor software', ', '.join(filter(None, [
            ('vendor build ' + soft['vendor_build']) if soft.get('vendor_build') else '',
            ('fast path ' + soft['fastpath']) if soft.get('fastpath') else '',
            soft.get('driver_reads', ''),
            soft.get('sdk_differ', ''),
            soft.get('uboot_check', '')])) or 'not read yet'),
        ('Coprocessor memory errors', cop.get('memory_errors') or 'not read yet'),
        ('Expansion', ', '.join('bay %s: %s rev %s%s' % (e['bay'], e['part'], e['revision'],
                                                         (', vendor ' + e['vendor']) if e.get('vendor') else '')
                                for e in system.get('expansion') or []) or 'none'),
        ('OPNsense', system.get('opnsense', '') + (', Business Edition' if system.get('edition') == 'business' else '')),
        ('Kernel', system.get('kernel', '')),
        ('Driver module', ('%s.ko, built for the running kernel: %s' % (
            module['module'], 'yes' if module.get('matches') else 'NO')) if module else 'not installed'),
        ('os-xgs-npu', (' '.join(filter(None, [own.get('commit', ''), own.get('date', ''),
                                               ('(%s)' % own['source']) if own.get('source') else ''])) or 'unknown')
         + (stopped or '')),
        ('Plugins', ', '.join('%s %s' % (name, (rec or {}).get('commit', ''))
                              for name, rec in sorted((system.get('plugins') or {}).items())) or 'none'),
        ('Modified files', 'not recorded' if system.get('modified') is None else
         (', '.join(system['modified']) or 'none')),
        ('Uptime', ago(system.get('uptime'))),
    ]
    lines = ['| | |', '|---|---|']
    for key, value in rows:
        lines.append('| %s | %s |' % (key, str(value).replace('|', '/')))
    return '\n'.join(lines)


# --------------------------------------------------------------------------------- the queue

def lock():
    os.makedirs(QUEUE, exist_ok=True)
    handle = open(os.path.join(STATE, 'lock'), 'w')
    if fcntl is not None:
        fcntl.flock(handle, fcntl.LOCK_EX)
    return handle


def entries():
    out = {}
    for name in glob.glob(os.path.join(QUEUE, '*.json')):
        try:
            with open(name, 'r', encoding='utf-8') as handle:
                entry = json.load(handle)
            out[entry['id']] = entry
        except (OSError, ValueError, KeyError):
            continue
    return out


def store(entry):
    os.makedirs(QUEUE, exist_ok=True)
    target = os.path.join(QUEUE, entry['id'] + '.json')
    with open(target + '.new', 'w', encoding='utf-8') as handle:
        json.dump(entry, handle, indent=1, sort_keys=True)
    os.replace(target + '.new', target)


def remember(found, scrub, problem, held=None):
    """A problem found, added to the queue or counted on the report it is a repeat of.

    A problem with a 'condition' is a state that holds from one look to the next - a driver not
    attached, a fast path taken as stopped, a module built for another kernel, a fan incident - and the
    condition names which one it is: the boot, the stop, the two kernels, the incident. `held` is what
    held at the last look, {fingerprint: condition}, or None before a look has kept it (collect()).
    Found as it held, it is the occurrence it was; one the last look did not find, or one that is not
    what it was, is a new occurrence."""
    part, kind = problem['part'], problem['kind']
    ident = fingerprint(part, kind, problem['signature'], problem.get('key'))
    now = int(time.time())
    evidence = [scrub(line)[:EVIDENCE_WIDTH] for line in problem.get('evidence', [])]
    keep = problem.get('evidence_lines', EVIDENCE_LINES)
    condition = problem.get('condition')
    entry = found.get(ident)
    if entry is None:
        entry = {
            'id': ident, 'part': part, 'kind': kind,
            'title': brief(scrub(problem['title']), 150),
            'summary': scrub(problem.get('summary', '')),
            'evidence': evidence[-keep:],
            'first_seen': problem.get('at') or now, 'last_seen': problem.get('at') or now,
            'count': 1, 'status': 'new', 'issue': None, 'sent_at': 0, 'sent_count': 0, 'error': '',
        }
    elif condition is not None and (held is None or held.get(ident) == condition):
        # Still the one occurrence: its state as it is now, nothing counted, its time still the one it
        # began at, and a dismissal kept. Until 2026-11-06 a condition was counted again at every look,
        # 288 times a day; a dismissal of it lasted until the next look; and the repeat that went once
        # a day carried a sighting from after any fix, so the relay reopened a closed issue as "seen
        # again after a fix" for something that had never gone away (relay/worker.js, lastSeen()).
        entry['summary'] = scrub(problem.get('summary', ''))
        entry['evidence'] = evidence[-keep:]
        if held is None and entry['sent_count']:
            # The first look of a queue kept from before then: what it finds is what held, and what
            # the looks before counted again of it is not sent as a repeat.
            entry['sent_count'] = entry['count']
    else:
        entry['count'] += 1
        entry['last_seen'] = max(entry['last_seen'], problem.get('at') or now)
        if problem.get('occurrence') or condition is not None:
            # A reset or a panic is an event of its own each time: the repeat says which boot it
            # ended and carries that one's lines. Merged into the first, a second reset was reported
            # as the first boot's, the two boots' lines mixed and the second's chipset reading cut
            # (#701). A condition's new occurrence carries its own state the same way.
            entry['summary'] = scrub(problem.get('summary', ''))
            entry['evidence'] = evidence[-keep:]
        else:
            entry['evidence'] = (entry['evidence'] + [line for line in evidence
                                                      if line not in entry['evidence']])[-keep:]
        if entry['status'] == 'dismissed':
            entry['status'] = 'new'		# it came back: a dismissal is for what was seen then
    found[ident] = entry
    store(entry)
    return entry


def drop(found, entry):
    """A report out of the queue."""
    try:
        os.unlink(os.path.join(QUEUE, entry['id'] + '.json'))
    except OSError:
        pass
    found.pop(entry['id'], None)


def prune(found, holding=()):
    # A condition that holds is kept whatever its age: its time is the one it began at, and dropped it
    # would be found at the next look as a report of its own.
    ordered = sorted(found.values(), key=lambda e: (e['id'] in holding, e['last_seen']), reverse=True)
    for entry in ordered[KEEP:]:
        drop(found, entry)


# ---------------------------------------------------------------------------------- the sources

def parts_present():
    return [part for part in PARTS if os.path.isdir(path(part['present']))]


def log_files():
    files = []
    for pattern in ('/var/log/system/system_*.log', '/var/log/xgs/xgs_*.log',
                    '/var/log/configd/configd_*.log'):
        files.extend(sorted(glob.glob(path(pattern)))[-2:])
    return files


def new_text(cursor, name, first_run):
    """What was appended to one file since the last pass; on the very first pass, nothing."""
    try:
        size = os.path.getsize(name)
    except OSError:
        return ''
    if name not in cursor:
        cursor[name] = size if first_run else 0
    start = cursor[name]
    if size < start:
        start = 0		# the file was replaced under the same name
    if size == start:
        return ''
    with open(name, 'r', encoding='utf-8', errors='replace') as handle:
        handle.seek(max(start, size - SCAN_LIMIT))
        text = handle.read(SCAN_LIMIT)
    cursor[name] = size
    return text


# Lines one program logs within this many seconds of each other are one event: the kernel follower
# explains a failed build over four lines, and until 2026-10-19 that was four issues (#509).
EVENT_SECONDS = 3


def owners_network(text, at, duplicates):
    """Whether a port's kernel line is about the owner's network rather than the driver.

    That is a duplicate of an address that is not link-local, and the line FreeBSD writes after it.
    duplicates maps a port to when its last such duplicate was seen.
    """
    match = DAD_DUPLICATE.match(text)
    if match:
        try:
            link_local = ipaddress.IPv6Address(match.group(2).split('%')[0]).is_link_local
        except ValueError:
            return False
        if link_local:
            return False
        duplicates[match.group(1)] = at
        return True
    match = DAD_AFTER.match(text)
    if match:
        last = duplicates.get(match.group(1))
        return last is not None and 0 <= at - last <= EVENT_SECONDS
    return False


def taken_up_again_at_boot(buffer_at):
    """Whether the boot whose message buffer syslog-ng wrote at buffer_at had its coprocessor taken up
    again under the bring-up, and the bring-up then ended with the front ports ready (TAKEN_AS_GONE).

    The boot hook writes the bring-up's last line, with the seconds it took from its start; the
    bring-up started again after a retake is in those seconds. Its lines are in local time, as
    date(1) writes them there.
    """
    name = path(BRINGUP_LOG)
    try:
        with open(name, 'r', encoding='utf-8', errors='replace') as handle:
            handle.seek(max(0, os.path.getsize(name) - BRINGUP_SCAN))
            text = handle.read()
    except OSError:
        return False
    lines = []
    for raw in text.splitlines():
        match = BRINGUP_LINE.match(raw)
        if not match:
            continue  # a line that goes on over two, or the first, cut by the seek
        try:
            at = time.mktime(time.strptime(match.group(1), '%Y-%m-%dT%H:%M:%S'))
        except (ValueError, OverflowError):
            continue
        if at <= buffer_at:
            lines.append((at, match.group(2)))
    if not lines:
        return False
    end, last = lines[-1]
    ready = BRINGUP_READY.match(last)
    if not ready or buffer_at - end > BRINGUP_TO_SYSLOG:
        return False
    start = end - int(ready.group(1)) - 1
    return any(at >= start and BRINGUP_RETAKE in line for at, line in lines)


# OPNsense's own firmware runs - System: Firmware's or the console's - hold FIRMWARE_LOCK while they run
# and write their output into it, from two first lines: "***GOT REQUEST TO <what>***" and "Currently
# running <version> at <date(1)>" (OPNsense's scripts/firmware/config.sh, output_request()), to a last one,
# output_done()'s or output_reboot()'s. An upgrade, and an update that ends in a reboot or fails part-way,
# copy it to FIRMWARE_LOG; any other run is told by the lock file alone, until the next request writes that
# anew. A run that changes packages has pkg replace Python and the libraries it loads under
# every program that runs on them, and a configd action that stops inside one with exit status 1 says no
# more than that: it is the run's and is not filed. What says its cause is asked about it instead (below).
FIRMWARE_LOCK = '/tmp/pkg_upgrade.progress'
FIRMWARE_LOG = '/var/cache/opnsense-update/.update.log'
FIRMWARE_HEAD = 4096        # bytes read from the start of a run's output, for its first lines
FIRMWARE_TAIL = 256         # and from its end, for its last
FIRMWARE_REQUEST = re.compile(r'^\*\*\*GOT REQUEST TO ([A-Z ]+)\*\*\*\s*$', re.MULTILINE)
FIRMWARE_STARTED = re.compile(r'^Currently running .* at [A-Z][a-z]{2} ([A-Z][a-z]{2}) +(\d{1,2}) '
                              r'(\d\d:\d\d:\d\d) (\S+) (\d{4})\s*$', re.MULTILINE)
# The requests that install, replace or remove packages; a check for updates or an audit changes none.
FIRMWARE_CHANGES = ('UPDATE', 'UPGRADE', 'INSTALL', 'REINSTALL', 'REMOVE', 'SYNC', 'RESYNC')
FIRMWARE_REBOOT = '***REBOOT***'    # output_reboot()'s last line, written before rc.reboot
FIRMWARE_DONE = '***DONE***'        # and output_done()'s
FIRMWARE_AFTER = 120        # seconds after a run's output was last written in which a line is still its own
FIRMWARE_TO_BOOT = 1800     # a boot this soon after a run that ended in its reboot is that reboot

# A LINE WHOSE CAUSE IS OVER IS NOT FILED. Four reports of an XGS 107r1 on 2026-12-23 (#1457,
# AbdelmonemAwad/os-useridentity#16, AbdelmonemAwad/os-configaudit#19, AbdelmonemAwad/os-whoisonline#19)
# are lines of one hour, 18:27 to 19:26 UTC, in which the parts' programs could not run: configd's actions
# of XGS: Updates failed for a few seconds, with exit status 1 once and then 127, the shell finding no
# python3, and then Python could not load its XML parser ("No module named expat"), which stopped
# os-useridentity's job every minute and two plugins' self-checks. The reporter reads config.xml with that
# parser, so its first look was after the restart at 19:28, when all of it was there again, and it filed four
# issues. What such a line says was missing is therefore looked for again as the line is read, and the line is
# set aside where it is there now and packages were changed, or the appliance started, after the line: a
# program that has run since before that fails on, and its lines are filed. What is still missing is filed,
# from inside a firmware run too: a self-check says once that it switched a part off, and a part whose module
# went for good stays off. So may one whose module is there again, for a fault the self-check's next look finds
# and logs as a notice: that line is kept until the self-check has looked again, and its record tells which
# (still_off()). It is the same for a part a self-check only warns of. An exit status 1 says no cause: beside a line set aside, by two minutes at most, it goes with
# it.
PYTHON3 = '/usr/local/bin/python3'
PACKAGES = '/var/db/pkg/local.sqlite'       # what is installed: pkg writes it as it changes a package
MODULE_GONE = re.compile(r"\bNo module named '?([A-Za-z_]\w*(?:\.\w+)*)")
LIBRARY_GONE = re.compile(r'\bnot found, required by "([A-Za-z_]\w*)\.cpython-')
ACTION_FAILED = re.compile(r"\bScript action failed with Command '(\S+)[^']*' returned non-zero exit status (1|127)\b")
OVER_NEAR = 120             # seconds between a line set aside and an exit status 1 that goes with it
# What a plugin's self-check (docs/selfcheck.md) logs of a part it switches off, or only warns of ("nothing
# switched off"), by the check that failed.
SWITCHED_OFF = re.compile(r'(self-check: .+? switched off: )(\S+) failed: ')
SELFCHECK_RECORD = '/var/db/%s/selfcheck.json'
SELFCHECK_WAIT = 86400      # seconds such a line is kept at most: a self-check looks every hour while a part is off
# A compiled module is loaded, since its file stays while a library it needs is away; any other is only looked
# for. -I: a module of the reporter's own folder is not taken for one of Python's.
MODULE_TEST = ('import importlib.util, sys\n'
               'how, name = sys.argv[1:]\n'
               'sys.exit(0 if (__import__(name) if how == "load" else importlib.util.find_spec(name)) else 1)')


def cause(message):
    """What a line says was missing, as (how to look for it, its name): 'find' a module Python did not find,
    'load' a compiled one whose library was not there, 'run' the script of an action the shell had nothing to
    run with (exit status 127); None of any other line."""
    match = MODULE_GONE.search(message)
    if match:
        # xml.etree's words for a pyexpat that does not load
        return ('load', 'pyexpat') if match.group(1) == 'expat' else ('find', match.group(1))
    match = LIBRARY_GONE.search(message)
    if match:
        return 'load', match.group(1)
    match = ACTION_FAILED.search(message)
    return ('run', match.group(1)) if match and match.group(2) == '127' else None


def is_there(how, name):
    """Whether what a line's cause() names is there now: a module this appliance's Python finds or loads, or a
    script of Python's that can be run, with the interpreter its first line names."""
    if how != 'run':
        return succeeds([path(PYTHON3), '-I', '-c', MODULE_TEST, how, name], timeout=10)
    try:
        with open(path(name), 'rb') as handle:
            first = handle.readline(200).decode('utf-8', 'replace')
    except OSError:
        return False
    words = first[2:].split() if first.startswith('#!') else []
    return bool(words) and 'python3' in words[0] and os.access(path(name), os.X_OK) and os.path.exists(path(words[0]))


def causes_over(texts, tags, runs):
    """Of the log's new text: the (cause, time) of each line whose cause is over. Asked of the parts' own lines
    and configd's alone, or a program of the owner's that fails every minute would hide an action's failure."""
    logged = set()
    for text in texts:
        for match in filter(None, map(SYSLOG.match, text.splitlines())):
            if match.group(3) in tags or match.group(3).startswith('configd'):
                logged.add((cause(match.group(4)), parse_stamp(match.group(2))))
    logged = {(missing, at) for missing, at in logged if missing}
    if not logged:
        return logged
    changed = last_change()
    logged = {(missing, at) for missing, at in logged if at <= changed or during(runs, at)}
    there = {missing for missing in {missing for missing, _ in logged} if is_there(*missing)}
    return {(missing, at) for missing, at in logged if missing in there}


def last_change():
    """When a package was last changed, or this boot began where that is later."""
    try:
        changed = int(os.path.getmtime(path(PACKAGES)))
    except OSError:
        changed = 0
    return max(changed, boot_time())


def still_off(part, message, at):
    """Of a line whose cause is over: what a self-check that says in it that it switched a part off, or that a
    part it only warns of fails, has found since, by its record. '' where the part is in order again, and for a
    line that says no such thing. None where it has not looked since the line and the last change, or could not.
    Else when it looked, and what fails of the part now."""
    match = SWITCHED_OFF.match(message)
    kept = load_json(SELFCHECK_RECORD % part['name']) if match else {}
    off, checks = (kept.get('off'), kept.get('checks')) if isinstance(kept, dict) else (None, None)
    if not isinstance(off, dict) or not isinstance(checks, list):
        return ''
    failing = kept.get('failing')       # the parts it only warns of, which are never off
    held = set(off) | set(failing if isinstance(failing, dict) else ())
    checks = [check for check in checks if isinstance(check, dict)]
    # the parts of the check the line names; of all, where an update took that check away
    named = {check.get('part') for check in checks if check.get('id') == match.group(2)} or held
    looked = kept.get('run')
    if not named & held:
        return ''
    if not isinstance(looked, int) or looked <= max(at, last_change()):
        return None
    failed = ['%s failed: %s' % (check.get('id'), check.get('reason')) for check in checks
              if check.get('part') in named & held and check.get('ok') is False]
    return (looked, failed) if failed else None


def during(runs, at):
    """Whether a time falls in one of OPNsense's firmware runs."""
    return any(start <= at <= end for start, end in runs)


def lock_held(p):
    """Whether a run holds the lock file p now. The lock is taken and let go here at once; a machine
    without fcntl, or no such file, holds none. The file is only read here, never created."""
    if fcntl is None:
        return False
    try:
        fd = os.open(path(p), os.O_RDONLY)
    except OSError:
        return False
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return True
    finally:
        os.close(fd)
    return False


def firmware_started(head):
    """When a firmware run that changes packages began, read from its first lines; None where they do
    not say, or say another request."""
    request = FIRMWARE_REQUEST.search(head)
    match = FIRMWARE_STARTED.search(head)
    if not request or request.group(1).strip() not in FIRMWARE_CHANGES or not match:
        return None
    month, day, clock, zone, year = match.groups()
    try:
        when = time.strptime('%s %s %s %s' % (month, day, year, clock), '%b %d %Y %H:%M:%S')
    except ValueError:
        return None
    if zone in ('UTC', 'GMT'):
        return int(datetime.datetime(*when[:6], tzinfo=datetime.timezone.utc).timestamp())
    # date(1) writes the time of the appliance's zone, which the reporter runs in too
    return int(time.mktime(when))


def firmware_runs():
    """OPNsense's firmware runs that change packages and that this appliance's files still tell of, as
    (start, end) in seconds: the one that holds FIRMWARE_LOCK now, until now; the last one to end, until
    FIRMWARE_AFTER past the last write of its output, or until this boot where the run ended in the
    reboot this boot is.

    That last write is the file's time as the first look to find the run ended reads it, which
    firmware.json keeps by the run's start. The file's time does not go on saying it: OPNsense's running.sh
    touches FIRMWARE_LOCK each time System: Firmware is opened, and read at every look an install of days
    ago lasted until the page was last opened, so that a fault of a part's own from that minute was taken
    for the install's and not filed. An output that has its last line is of a run that ended, whoever holds
    the lock: running.sh does for an instant."""
    runs = []
    now = int(time.time())
    boot = None
    kept = load('firmware.json', {})
    kept = {k: v for k, v in kept.items() if isinstance(v, int)} if isinstance(kept, dict) else {}
    ended = {}
    for name in (FIRMWARE_LOG, FIRMWARE_LOCK):
        try:
            with open(path(name), 'rb') as handle:
                head = handle.read(FIRMWARE_HEAD).decode('utf-8', 'replace')
                status = os.fstat(handle.fileno())
                handle.seek(max(0, status.st_size - FIRMWARE_TAIL))
                tail = handle.read().decode('utf-8', 'replace')
        except OSError:
            continue
        start = firmware_started(head)
        if start is None:
            continue
        over = FIRMWARE_DONE in tail or FIRMWARE_REBOOT in tail
        if name == FIRMWARE_LOCK and not over and lock_held(FIRMWARE_LOCK):
            end = now
        else:
            key, written = str(start), int(status.st_mtime)
            written = ended[key] = min(written, kept.get(key, written), ended.get(key, written))
            end = written + FIRMWARE_AFTER
            if FIRMWARE_REBOOT in tail:
                boot = boot_time() if boot is None else boot
                if written <= boot <= written + FIRMWARE_TO_BOOT:
                    end = max(end, boot)
        if start <= end:
            runs.append((start, end))
    if ended != kept:
        save('firmware.json', ended)
    return runs


def from_logs(parts, cursor, first_run, runs=()):
    """What the parts' programs logged since the last look and is a problem, and the lines the last look kept
    for now (still_off()). runs: OPNsense's firmware runs (firmware_runs()), inside which an action's exit
    status 1 is the run's."""
    problems = []
    tags = {}
    events = {}         # (part, program) -> the problem its last line went into
    duplicates = {}     # port -> when the owner's network last gave it a duplicate address
    buffer_at = None    # when syslog-ng wrote the last boot's message buffer seen in this pass
    retaken = {}        # buffer_at -> taken_up_again_at_boot(buffer_at)

    def add(key, at, problem):
        last = events.get(key)
        if last is not None and 0 <= at - last['_last'] <= EVENT_SECONDS:
            last['evidence'].extend(problem['evidence'])
            last['_last'] = at
            return
        problem['_last'] = at
        problems.append(problem)
        events[key] = problem

    for part in parts:
        for tag in part['tags']:
            tags[tag] = part
    texts = ['\n'.join(cursor.pop('waiting', []))] + [new_text(cursor, name, first_run) for name in log_files()]
    waiting = []        # what this look keeps for the next, in the cursor: saved with it, or the last look's stay
    over = causes_over(texts, tags, runs)
    for text in texts:
        for line in text.splitlines():
            match = SYSLOG.match(line)
            if not match:
                continue
            severity = int(match.group(1)) & 7
            stamp, program, message = match.group(2), match.group(3), match.group(4).strip()
            at = parse_stamp(stamp)
            if program == 'kernel':
                inner = KERNEL_TEXT.match(message)
                level, text = inner.group(1), inner.group(2).strip()
                if text == BOOT_MARK:
                    buffer_at = at
                    continue
                for part in parts:
                    if part['kernel'] is None or not part['kernel'].search(text):
                        continue
                    if owners_network(text, at, duplicates):
                        break
                    if TAKEN_AS_GONE.match(text) and buffer_at is not None and \
                            0 <= at - buffer_at <= BUFFER_SECONDS:
                        if buffer_at not in retaken:
                            retaken[buffer_at] = taken_up_again_at_boot(buffer_at)
                        if retaken[buffer_at]:
                            break
                    if (level is not None and int(level) & 7 <= 3) or \
                            DRIVER_TROUBLE.search(LINK_LOST.sub('', NONE_COUNTED.sub('', text))):
                        line_text = '%s kernel: %s' % (stamp, text)
                        add((part['name'], 'kernel'), at, {
                            'part': part['name'], 'kind': 'driver', 'at': at,
                            'title': 'driver: ' + text,
                            'summary': 'The coprocessor driver logged a failure.',
                            'evidence': [line_text],
                            'signature': text,
                        })
                    break
                continue
            if severity > 3:
                continue
            part = tags.get(program)
            if part is None and program == 'self-update':
                part = next((p for p in parts if p['name'] in message), None)
            if part is None and program.startswith('configd'):
                part = next((p for p in parts if any(m in message for m in p['paths'])), None)
            if part is None:
                continue
            evidence = ['%s %s: %s' % (stamp, program, message)]
            if (cause(message), at) in over:
                since = still_off(part, message, at)
                if since is None and int(time.time()) - at < SELFCHECK_WAIT:
                    waiting.append(line)
                    continue
                if since == '':
                    continue
                if since:
                    at, failures = since
                    message = SWITCHED_OFF.match(message).group(1) + failures[0]
                    evidence += ["the self-check's record, %s: %s" % (iso(at), failure) for failure in failures]
            failed = ACTION_FAILED.search(message)
            if failed and failed.group(2) == '1' and \
                    (during(runs, at) or any(abs(at - when) <= OVER_NEAR for _, when in over)):
                continue
            add((part['name'], program), at, {
                'part': part['name'], 'kind': 'log-error', 'at': at,
                'title': '%s: %s' % (program, message),
                'summary': 'A program of this part logged an error.',
                'evidence': evidence,
                'signature': program + ' ' + message,
            })
    if waiting:
        cursor['waiting'] = waiting
    for problem in problems:
        problem.pop('_last', None)
    return problems


def parse_stamp(stamp):
    """syslog-ng's RFC 5424 time, offset included, as seconds since the epoch."""
    try:
        return int(datetime.datetime.fromisoformat(stamp).timestamp())
    except ValueError:
        return int(time.time())


def from_php(parts, cursor, first_run):
    problems = []
    name = path('/var/lib/php/tmp/PHP_errors.log')
    for line in new_text(cursor, name, first_run).splitlines():
        match = PHP_LINE.match(line.strip())
        if not match:
            continue
        part = next((p for p in parts if any(m in match.group(3) for m in p['paths'])), None)
        if part is None:
            continue
        problems.append({
            'part': part['name'], 'kind': 'php', 'title': '%s: %s' % (match.group(2), match.group(3)),
            'summary': 'A page or script of this part failed in PHP.',
            'evidence': [line.strip()], 'signature': match.group(2) + ' ' + match.group(3),
        })
    return problems


# An update from XGS: Updates that the appliance restarted under: its record still 'running', and
# started before this boot. update.py calls it failed only when its page is opened (settled(), #661);
# until 2026-12-20 nothing here said it at all. A report sent in between named the files that update
# had already copied as modified, under the release from before - the XGS 116r2 of #1237 named four
# files of 0.2.0-alpha.3.1 under 0.2.0-alpha.3's image. A record of this boot is left alone: its
# update may be running.
# A title keeps 100 characters of its message, so this one says what fits there whole; the rest is
# in the summary.
STOPPED_MESSAGE = 'the update stopped before it finished - the appliance restarted under it'
STOPPED_SUMMARY = ('The update from XGS: Updates did not complete: the appliance restarted under it, and '
                   'nothing after the step it was at was done.')
TAG_FORM = re.compile(r'^v[0-9][0-9A-Za-z.-]{0,40}$')


def update_lock_held():
    """Whether an update holds its apply lock (update.py's take_apply_lock), so that it runs. The lock
    is taken and let go here at once; a machine without fcntl, or no lock file, holds none. The file
    is only read here, never created."""
    return lock_held('/var/db/os-xgs-npu/update/apply.lock')


def runs_this_boot(record):
    """update.py's runs_this_boot: an update that belongs to this boot, and whose own process is still
    there. A process number from before this boot names nobody, or somebody else."""
    try:
        started = int(record.get('started_at') or 0)
        if started and started < boot_time():
            return False
        pid = int(record.get('pid') or 0)
        if pid <= 0:
            return False
        os.kill(pid, 0)
        return True
    except (OSError, ValueError, TypeError):
        return False


def update_unfinished():
    """The update that stopped before it finished, as apply.json and check.json say it - its commit,
    its release where the last check named one, and when it started - or None."""
    record = load_json('/var/db/os-xgs-npu/update/apply.json')
    if record.get('status') != 'running':
        return None
    try:
        started = int(record.get('started_at') or 0)
    except (TypeError, ValueError):
        return None
    # A clock stepped forward within this boot can move kern.boottime past the start of an update
    # that still runs (#1391). An update holds the apply lock from its first step to its last, and
    # update.py's settled() leaves a record as it is while the lock is held or runs_this_boot() says
    # it is this boot's: the reporter calls neither stopped.
    if update_lock_held() or runs_this_boot(record):
        return None
    boot = boot_time()
    if not started or not boot or started >= boot:
        return None
    sha = str(record.get('sha') or '')
    if not re.match(r'^[0-9a-f]{7,40}$', sha):
        return None
    target = load_json('/var/db/os-xgs-npu/update/check.json').get('target') or {}
    tag = str(target.get('tag') or '') if target.get('sha') == sha else ''
    return {'sha': sha[:12], 'tag': tag if TAG_FORM.match(tag) else '', 'started_at': started}


def from_update(cursor):
    record = load_json('/var/db/os-xgs-npu/update/apply.json')
    stopped = update_unfinished()
    if record.get('status') != 'failed' and not stopped:
        return []
    # One failed attempt is one sighting. apply.json keeps it until the next attempt, and until
    # 2026-11-04 every collect read it again: one failed download was "seen 7 time(s)" between two
    # collects half an hour apart, its times the collects' and not its own (#971). An update that
    # stopped is the same attempt when its page later calls it failed: kept by its start, which
    # settled() leaves as it was.
    sha = record.get('sha') or record.get('target') or ''
    begun = '%s %s' % (sha, record.get('started_at') or '')
    attempt = begun if stopped else '%s %s' % (sha, record.get('finished_at') or record.get('started_at') or '')
    if cursor.get('update_failed') in (attempt, begun):
        return []
    cursor['update_failed'] = attempt
    log = read('/var/db/os-xgs-npu/update/apply.log').splitlines()[-EVIDENCE_LINES:]
    # A driver that was not rebuilt: why is in the installer's build log. The update's log names it and
    # carries its last four lines, but its own last EVIDENCE_LINES did not reach them on an XGS 107Wr1 on
    # 2026-12-22, ten plugins' lines coming after (#1417), so its last lines are added after the update's.
    built = []
    if not stopped and 'everything but the driver' in str(record.get('message', '')):
        built = [line for line in read(INSTALL_LOG).splitlines() if line.strip()][-BUILD_LOG_LINES:]
        if built:
            built = ['', '%s, its last %d lines:' % (INSTALL_LOG, len(built))] + ['  ' + line for line in built]
    target = str(record.get('target') or record.get('sha') or '')[:12]
    # urllib gives its reason in angle brackets - "<urlopen error [Errno 51] Network is unreachable>" -
    # and the strip of tags below took it whole: #971's title ended at "the download failed: ".
    message = re.sub(r'<urlopen error (.*?)>', r'\1', STOPPED_MESSAGE if stopped else str(record.get('message', '')))
    return [{
        'part': 'os-xgs-npu', 'kind': 'update-failed',
        'title': 'update to %s failed: %s' % (target or 'the checked version',
                                               brief(re.sub(r'<[^>]+>', '', message), 100)),
        'summary': STOPPED_SUMMARY if stopped else 'The update from XGS: Updates did not complete.',
        'at': record.get('finished_at') or None,
        'evidence': log + built, 'evidence_lines': EVIDENCE_LINES + len(built),
        'signature': 'update failed: ' + update_cause(message),
    }]


def update_cause(message):
    """What made an update fail, as its message names it before the details: the words before the first
    ':', ';', '(' or ' - ' - "the download failed", "install/install.sh installed everything but the
    driver", "the update stopped before it finished" - with a release's tag taken out first, and for an
    error that stopped the update, the error's type. Until 2026-12-21 a failed update's signature was
    "update failed <commit>", and normalise() drops the commit: every failed update of every appliance
    was one problem, whatever its cause, and a driver that was not rebuilt on an XGS 107Wr1 was noted
    on #971, closed, whose cause had been a download (#1403)."""
    text = re.sub(r'\bv[0-9][0-9A-Za-z.-]*', 'the release', str(message))
    crash = re.match(r'(the update stopped on an error: \w+)', text)
    if crash:
        return crash.group(1)
    return re.split(r'[:;(]| - ', text, maxsplit=1)[0].strip()


def load_json(p):
    try:
        return json.loads(read(p) or '{}')
    except ValueError:
        return {}


def from_fanctl(parts):
    """A fan incident: os-fanctl's restore could not hand a fan channel back to the hardware, and wrote
    /var/db/fanctl/incident.json - {"at": its time, "failed": [{"channel", "detail"}], "restored":
    [channels]}, the one shape it has ever written - which stays until a restore succeeds. Until 2026-11-06 this read "what", "reason" and "message", which that file never had:
    every incident was titled "a restore did not complete", whatever had failed, and dated by the look
    that found it."""
    if not any(p['name'] == 'os-fanctl' for p in parts):
        return []
    incident = load_json('/var/db/fanctl/incident.json')
    if not isinstance(incident, dict) or not incident:
        return []
    text = json.dumps(incident, sort_keys=True)
    failed = incident.get('failed') if isinstance(incident.get('failed'), list) else []
    said = '; '.join(str(item.get('detail') or item.get('channel') or '')
                     for item in failed if isinstance(item, dict))
    try:
        at = int(float(incident.get('at')))
    except (TypeError, ValueError):
        at = None
    return [{
        'part': 'os-fanctl', 'kind': 'fan-incident', 'at': at,
        'title': 'fan incident: %s' % brief(said or 'a restore did not complete', 100),
        'summary': 'Fan control recorded an incident: the fans may not be back under hardware control.',
        'evidence': [text[i:i + EVIDENCE_WIDTH] for i in range(0, min(len(text), 4000), EVIDENCE_WIDTH)],
        # what the keys it was read from always gave it: the fingerprint its issues were filed under
        'signature': 'fan incident ',
        # the incident itself, as os-fanctl's own page keys its dismissal on it: a restore that fails
        # again writes another
        'condition': hashlib.sha256(text.encode('utf-8')).hexdigest()[:16],
    }]


def module_state(module):
    """What became of the driver's module: installed or not, built for which kernel, loaded or not,
    and the last lines of the installer's build of it. A report of a driver that did not attach carried
    only the kernel's messages about it, and on an XGS 126 whose module was never built there were none
    (#625): why - no kernel sources, and no network to fetch them - was in the build log (#628, #657)."""
    lines = []
    ko = '/boot/modules/%s.ko' % module
    if not os.path.exists(path(ko)):
        lines.append('module: %s is not installed' % ko)
    else:
        stamp = read(ko + '.kernel').strip().splitlines()
        running = sysctl('kern.version').splitlines()
        lines.append('module: %s, built for %s' % (ko, stamp[0].strip() if stamp else 'a kernel it does not name'))
        lines.append('running: %s' % (running[0].strip() if running else 'unknown'))
        # by the module's name, pci/<driver> (its DRIVER_MODULE): a driver loaded from its .prev file is
        # not a file named <driver>.ko
        lines.append('loaded: %s' % ('yes' if succeeds(['/sbin/kldstat', '-q', '-m', 'pci/' + module]) else 'no'))
    tail = [line for line in read(INSTALL_LOG).splitlines() if line.strip()][-BUILD_LOG_LINES:]
    if tail:
        lines.append('%s, its last %d lines:' % (INSTALL_LOG, len(tail)))
        lines += ['  ' + line for line in tail]
    else:
        lines.append('%s: not there' % INSTALL_LOG)
    return lines


def installed_this_boot(module, boot):
    """The installer built and installed this module during this boot, and nothing has loaded it
    since: a first install - by hand, or by an image's first boot, whose start hook runs install.sh
    after the early hook that loads the driver - waiting for the restart install.sh asks for, not a
    driver that failed. An XGS 2300 installed by hand was reported so at 00:55 UTC on 2026-11-02, and
    its driver attached at the boot after (#818). Only when the module and the installer's log are
    both newer than the boot, the module is stamped for the running kernel, and this boot's kernel
    messages have no line of the driver: one that attached in this boot and is gone is reported."""
    ko = '/boot/modules/%s.ko' % module
    try:
        built = os.path.getmtime(path(ko))
        logged = os.path.getmtime(path(INSTALL_LOG))
    except OSError:
        return False
    stamp = read(ko + '.kernel').strip().splitlines()
    running = sysctl('kern.version').splitlines()
    if not stamp or not running or stamp[0].strip() != running[0].strip():
        return False
    this_boot = run(['/sbin/dmesg']).split('---<<BOOT>>---')[-1]
    attached = re.search(r'^(?:<\d{1,3}>)?(?:\[\d+\] )?%s\d+: ' % module, this_boot, re.MULTILINE)
    return built >= boot and logged >= boot and not attached


def drop_first_installs(found):
    """A 'driver-absent' that still waits to be sent, of the start in which the driver was installed for
    the first time: nothing had failed, and the driver is attached now. Nothing is found for such a start
    since #818 (installed_this_boot()), but a release from before it had queued one, and without the front
    ports it had no way to send it: on 2026-12-31 the release after it sent one from an XGS 136 two days
    later, with a table that said the driver was there (#625). Its evidence tells it from one that failed
    (module_state()): no line of the kernel or of the driver's early hook before the module's, the module
    built for the kernel that ran and not loaded, and the installer's log of the first one built here."""
    boot = boot_time()
    for entry in list(found.values()):
        lines = entry.get('evidence') or ['']
        module = re.match(r'module: /boot/modules/(octep|npuep)\.ko, built for (.+)', lines[0])
        if entry.get('kind') != 'driver-absent' or entry.get('sent_count') or not module:
            continue
        if (lines[1:3] == ['running: ' + module.group(2), 'loaded: no']
                and any(line.strip() == 'module stamp   : <none>' for line in lines)
                and any(line.endswith('stamped for the kernel the next boot will use') for line in lines)
                and entry['last_seen'] < boot and sysctl('dev.%s.0.%%desc' % module.group(1))):
            drop(found, entry)


def from_driver():
    """The driver attached on a board that has a coprocessor, and ready once the boot is long done."""
    board = run(['/bin/sh', '/usr/local/opnsense/scripts/xgs/board.sh']).split()
    if len(board) < 2 or board[1] not in ('armada', 'octeontx') or 'nodriver' in board[2:]:
        # Not a board this project drives - one it does not know ("untested"), or a model of the range it
        # has no driver for ("nodriver": the OCTEON TX2 and 98XX families, and TOPAZ and GR, which have
        # no coprocessor at all): nothing is expected of a driver there.
        return []
    family = board[1]
    node = 'dev.octep.0' if family == 'octeontx' else 'dev.npuep.0'
    boot = boot_time()
    if lock_held(RECOVER_LOCK):
        # The coprocessor is being taken up again in place: the driver holds it as gone, is unloaded and
        # loaded again within these minutes, and is neither absent nor not ready. What led to it was found
        # before it began (fastpath.py, collect_report), and what is left behind it the next look finds.
        return []
    if not boot or time.time() - boot < READY_AFTER:
        # Not the readiness checks yet, but the heartbeat at once: a fast path can stop in the first
        # minutes, and the restart the owner asked for would take its counters with that boot.
        return from_heartbeat(node, family, boot)
    if not sysctl(node + '.%desc'):
        if installed_this_boot(node.split('.')[1], boot):
            return []		# installed in this boot: the next boot loads it (#818)
        return [{
            'part': 'os-xgs-npu', 'kind': 'driver-absent',
            'title': 'the %s driver is not attached ten minutes after boot' % node.split('.')[1],
            'summary': 'The board has a coprocessor and its driver is not attached: the module did not '
                       'load, or declined to attach.',
            # this boot's lines alone: the message buffer outlives a reboot, and until 2026-11-06 a
            # driver that attached in the boot before could stand as evidence for one that did not.
            # dmesg -a, not dmesg: the early boot hooks decide whether the module loads, and what they
            # say is on the console alone, before syslog-ng runs - npuctl's, 07-npuep's, 08-octep's
            # (#1045, since 2026-11-21)
            # Only this family's: its unit's kernel lines, the kernel linker's, and what its own early
            # hooks said - not rc.syshook's ">>> Invoking" lines, nor the other family's hook saying it
            # has no endpoint here, which would push the kernel's own lines out.
            'evidence': ([line for line in run(['/sbin/dmesg', '-a']).split('---<<BOOT>>---')[-1].splitlines()
                          if '>>> Invoking' not in line and re.search(
                              r'KLD|\b%s0: |(^|\] )(npuctl|%s): ' % ((node.split('.')[1],) * 2), line)]
                         [-(EVIDENCE_LINES - BUILD_LOG_LINES - 4):]
                         + module_state(node.split('.')[1])),
            'signature': 'driver absent ' + family,
            # one occurrence a boot at most: each boot loads the driver again (remember())
            'condition': 'boot %d' % boot,
        }]
    if family == 'octeontx' and sysctl(node + '.ready') == '0':
        state = sysctl(node + '.sdp.hs_state')
        evidence = ['hs_state: ' + state,
                    'target_status: ' + sysctl(node + '.target_status'),
                    'host_status: ' + sysctl(node + '.host_status')]
        this_boot = [line for line in run(['/sbin/dmesg']).split('---<<BOOT>>---')[-1].splitlines()
                     if re.search(r'\boctep0: ', line)]
        if state.startswith('completed'):
            # Readiness lost after a handshake that completed. On 2026-12-21 an XGS 3300's driver took the
            # coprocessor as gone, its readiness register in BAR0 having lost its magic (#1397), and this
            # check's report from the same appliance six minutes later said "the handshake did not
            # complete" over evidence reading "hs_state: completed", grouped under #560 with handshakes
            # that never completed (#1403). This boot's lines of the driver say what it saw.
            return [{
                'part': 'os-xgs-npu', 'kind': 'driver-not-ready',
                'title': 'octep is attached and its handshake completed, but it is not ready ten minutes '
                         'after boot',
                'summary': 'The handshake with the coprocessor completed, and the coprocessor was lost '
                           'after it: the driver no longer takes it as ready. The driver\'s lines of this '
                           'boot are below.',
                'evidence': evidence + this_boot[-(EVIDENCE_LINES - len(evidence)):],
                'signature': 'driver not ready after its handshake octeontx',
                'condition': 'boot %d' % boot,
            }]
        summary = 'The handshake with the coprocessor did not complete.'
        if sysctl(node + '.gone') == '1':
            # Once the driver holds the coprocessor as gone it reads nothing from it, and gives all ones for
            # the handshake's register (octep_sdp_hs_read). On 2026-12-22 an XGS 3300's report had "timed out
            # - nobody was listening (scratch 0xffffffffffffffff)" at 13:54:01 and not a word of its driver
            # having taken the coprocessor as gone at 13:48:20 (#1397), so the all ones read as something the
            # coprocessor had written. No handshake was made in that boot all the same: it is the same
            # problem, and the report says whose value that is, since when, and what the driver said.
            summary += (' The driver has since taken the coprocessor as gone and reads nothing from it: all '
                        'ones in the state below is the driver\'s own value, not one the coprocessor wrote. '
                        'The driver\'s lines of this boot are below.')
            evidence += ['gone: 1', 'gone_at: %s s after the boot' % (sysctl(node + '.gone_at') or '?')]
            evidence += this_boot[-(EVIDENCE_LINES - len(evidence)):]
        return [{
            'part': 'os-xgs-npu', 'kind': 'driver-not-ready',
            'title': 'octep is attached but not ready ten minutes after boot',
            'summary': summary,
            'evidence': evidence,
            'signature': 'driver not ready octeontx',
            'condition': 'boot %d' % boot,
        }]
    return from_heartbeat(node, family, boot)


def from_heartbeat(node, family, boot):
    """The fast path taken as stopped since boot: its heartbeat went dead_ms without an answer.

    The driver asks the fast path every five seconds and counts each time it goes that long
    unanswered (heartbeat.deaths); the moment it happens is in the system log, and what is done
    about it is scripts/xgs/fastpath.py's, the owner's setting. Read whatever the state is now: a
    fast path that came back is still worth a report. Either family: on the XGS 136 the answer is
    the beat taken off the host's queue, its fast path dropping the message itself.
    """
    hb = node + '.heartbeat'
    deaths = sysctl(hb + '.deaths')
    if not deaths or not deaths.isdigit() or int(deaths) == 0:
        return []
    keys = ('state', 'since_answer_ms', 'sent', 'answered', 'unmatched', 'lates', 'deaths',
            'revivals', 'rtt_us', 'rtt_max_us', 'period_ms', 'late_ms', 'dead_ms')
    lines = ['%s: %s' % (k, sysctl('%s.%s' % (hb, k))) for k in keys]
    # This boot's lines only: the message buffer survives a warm restart, the counters do not.
    boot_lines = run(['/sbin/dmesg']).split('---<<BOOT>>---')[-1].splitlines()
    lines += [line for line in boot_lines if 'heartbeat:' in line][-10:]
    state = sysctl(hb + '.state')
    return [{
        'part': 'os-xgs-npu', 'kind': 'fast-path-stopped',
        'title': "the coprocessor's fast path stopped answering its heartbeat",
        'summary': ("The driver asks the coprocessor's fast path every five seconds; it went %s ms "
                    "without an answer %s time(s) since boot, and is %s now."
                    % (sysctl(hb + '.dead_ms'), deaths, 'answering again' if state == 'alive' else state)),
        'evidence': lines,
        'signature': 'fast path stopped ' + family,
        # The driver counts a stop as the beat goes dead, not while it stays so: one more is another
        # stop after it had answered again. Its counters start again with the driver's load, so a
        # look between a reload and the next stop finds none, and the next is a new occurrence too.
        'condition': 'boot %d, %s stop(s)' % (boot, deaths),
    }]


# A FRONT PORT THAT RECEIVES NOTHING (#1238). One boot of an XGS 136 left F1 answering nothing for 12 h
# 43 min - its link up, its address set, its own frames going out - and a reboot cured it; #676 was the
# same on Port1, one boot in eight. Whether its frames reached the host and were dropped there, or never
# reached it, could not be told: the counters went with the boot. So each look keeps the front ports'
# counters - each interface's own, and the driver's: on the ARMADA family the frames the coprocessor
# handed it for each front port (giu.rx_port) and those it could give no port or dropped (rx_untagged,
# rx_dropped, rx_nobuf); on the OCTEON TX, which counts no frame by front port, its totals for them all
# (dp.rx_done, dp.rx_untagged, dp.rx_untagged_other) - for the last hour of this boot with its first
# look, and the first and the last look of the boot before.
#
# WHAT IS REPORTED IS THE SHAPE OF #1238 AND #676, AND NO MORE: a front port silent from the boot on. One
# that has counted nothing in since this boot's first look, made within FIRST_LOOK_WITHIN of the boot,
# while it has had its link and an address of its own and sent, for SILENT_FOR seconds - and that did
# receive in the boot before, so that its segment is one with something on it that talks. A port that
# received this boot and then went quiet is an ordinary quiet segment, not this fault - a dedicated
# pfsync link whose peer is the backup, a LAN at night where only the router advertisements go out, a
# port where only the multicast querier speaks - and a port that received nothing in the boot before
# either has nothing on it to send; neither is reported, though its counters are kept all the same.
# Once a boot: from the look that first finds it to the first frame the port counts in, whatever its link
# does meanwhile, it is the one occurrence, and once the port has counted a frame in it cannot be found
# again before the next boot. Read only: ifconfig, netstat and sysctl; nothing is written to the ports
# or the driver.
PORTS_RECORD = 'ports.json'
PORT_LOOKS = 12			# the last hour of this boot, at the cron's five minutes
SILENT_FOR = 600		# seconds of nothing received that make a report
FIRST_LOOK_WITHIN = 900		# seconds after the boot: a first look later than that is not "from the boot"
PORTS_BOOT = 'xgs.report.ports'	# kenv: which boot the record is of (kern.boottime moves when the clock steps)
FRONT_PORT = re.compile(r'^(?:npup|oxp)\d+$')
PER_PORT = 'dev.npuep.0.giu.rx_port.'
DRIVER_RX = ('dev.npuep.0.giu.rx_port', 'dev.npuep.0.giu.rx_untagged', 'dev.npuep.0.giu.rx_dropped',
             'dev.npuep.0.giu.rx_nobuf', 'dev.octep.0.dp.rx_done', 'dev.octep.0.dp.rx_untagged',
             'dev.octep.0.dp.rx_untagged_other')
NETSTAT_KEYS = (('in', 'received-packets'), ('in_errors', 'received-errors'), ('in_dropped', 'dropped-packets'),
                ('out', 'sent-packets'), ('out_errors', 'send-errors'))


def port_look():
    """The front ports now - each one's link, whether it has an address of its own (not a link-local
    one), its counters - and the driver's receive counters; None where there is no front port."""
    ports = {}
    name = None
    for line in run(['/sbin/ifconfig']).splitlines():
        head = re.match(r'^(\S+): flags=', line)
        if head:
            name = head.group(1) if FRONT_PORT.match(head.group(1)) else None
            if name:
                ports[name] = {'link': '', 'address': False}
            continue
        words = line.split()
        if not name or not words:
            continue
        if words[0] == 'status:':
            ports[name]['link'] = ' '.join(words[1:])
        elif words[0] == 'inet' or (words[0] == 'inet6' and len(words) > 1
                                    and not words[1].lower().startswith('fe80')):
            ports[name]['address'] = True
    if not ports:
        return None
    try:
        # not -d: with it the output drops are a second "dropped-packets" in each row (FreeBSD 15.1)
        rows = json.loads(run(['/usr/bin/netstat', '-i', '-b', '-n', '--libxo', 'json']) or '{}')
        rows = rows.get('statistics', {}).get('interface', [])
    except (ValueError, AttributeError):
        rows = []
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict) and row.get('name') in ports and str(row.get('network', '')).startswith('<Link'):
            for key, field in NETSTAT_KEYS:
                if isinstance(row.get(field), int):
                    ports[row['name']][key] = row[field]
    driver = {}
    for node in DRIVER_RX:
        for line in run(['/sbin/sysctl', node]).splitlines():
            key, sep, value = line.partition(':')
            if sep and value.strip().isdigit():
                driver[key.strip()] = int(value.strip())
    return {'at': int(time.time()), 'ports': ports, 'driver': driver}


def port_line(look, name, boot):
    """One look at one port, for a report."""
    port = look.get('ports', {}).get(name)
    if not isinstance(port, dict):
        return '%s: %s not there' % (iso(look.get('at')), name)
    after = ' (%d s after the boot)' % (look['at'] - boot) if boot and look.get('at', 0) >= boot else ''
    return '%s%s: %s link %s, %s, in %s (errors %s, dropped %s), out %s (errors %s)' % (
        iso(look.get('at')), after, name, port.get('link') or 'not read',
        'an address' if port.get('address') else 'no address of its own',
        port.get('in', '?'), port.get('in_errors', '?'), port.get('in_dropped', '?'),
        port.get('out', '?'), port.get('out_errors', '?'))


def driver_lines(look, which):
    """The driver's receive counters at one look, shortened, in two lines: first those for no port in
    particular (rx_untagged 2, rx_dropped 0 ...), then, on the ARMADA family, those per front port
    (Port1 5, PortF1 0 ...) - so that a line cut at EVIDENCE_WIDTH loses a port's count, never the
    frames the driver could give no port."""
    driver = look.get('driver') or {}
    if not driver:
        return ['the driver, %s: no receive counters read' % which]
    def short(key):
        return re.sub(r'^dev\.(?:npuep|octep)\.0\.(?:giu\.rx_port\.|giu\.|dp\.)', '', key)
    counted = sorted(driver.items())
    totals = ['%s %s' % (short(key), value) for key, value in counted if not key.startswith(PER_PORT)]
    ports = ['%s %s' % (short(key), value) for key, value in counted if key.startswith(PER_PORT)]
    lines = []
    if totals:
        lines.append('the driver, %s, not by port: %s' % (which, ', '.join(totals)))
    if ports:
        lines.append('the driver, %s, per front port: %s' % (which, ', '.join(ports)))
    return lines


def silent_port_driver(look):
    """What the driver's counters of this family can tell of a silent port, for a report's summary."""
    driver = look.get('driver') or {}
    if any(key.startswith(PER_PORT) for key in driver):
        return ('The driver\'s counters are below as well: the frames the coprocessor handed it for each '
                'front port, and those it could give no port or dropped. A frame the driver counted for '
                'this port that the port did not count was lost in the host; one the driver never counted '
                'did not reach it.')
    if driver:
        return ('The driver\'s counters are below as well, but this family\'s are totals for every front '
                'port - the frames it took from the coprocessor, and those carrying a port tag no interface '
                'claims - and count no frame by front port: they cannot tell whether this port\'s frames '
                'reached the host.')
    return 'No receive counter of the driver was read.'


def from_ports():
    """Each look's counters kept (PORTS_RECORD); a front port silent from the boot on - nothing counted in
    since this boot's first look, for SILENT_FOR seconds with its link and an address while it sent, and
    something received in the boot before - reported, once a boot."""
    look = port_look()
    if look is None:
        return []
    boot = boot_time()
    record = load(PORTS_RECORD, None)
    if not isinstance(record, dict) or not record.get('mark') or kenv(PORTS_BOOT) != record['mark']:
        before = None
        if isinstance(record, dict) and record.get('recent'):
            before = {'boot': record.get('boot'), 'first': record.get('first'), 'last': record['recent'][-1]}
        mark = '%d.%d' % (boot, os.getpid())
        run(['/bin/kenv', '%s=%s' % (PORTS_BOOT, mark)])
        record = {'mark': mark, 'boot': boot, 'first': look, 'recent': [], 'before': before, 'reported': []}
    record['recent'] = (record.get('recent') or [])[-(PORT_LOOKS - 1):] + [look]
    save(PORTS_RECORD, record)

    first = record['first']
    before = record.get('before') or {}
    before_ports = (before.get('last') or {}).get('ports') or {}
    reported = record.get('reported') if isinstance(record.get('reported'), list) else []
    # the boot's first look, soon enough after the boot that silent since then is silent from the boot
    from_boot = bool(record.get('boot')) and 0 <= first['at'] - record['boot'] <= FIRST_LOOK_WITHIN
    # this boot's looks, oldest first, each time once
    looks = sorted({l['at']: l for l in [first] + record['recent']}.values(), key=lambda l: l['at'])
    problems = []
    for name, now in sorted(look['ports'].items()):
        at_first = first['ports'].get(name) or {}
        if not isinstance(now.get('in'), int) or now['in'] != at_first.get('in'):
            continue		# it has counted a frame in since the boot's first look: not this, this boot
        if name not in reported:
            if not from_boot or now.get('link') != 'active' or not now.get('address'):
                continue
            then = before_ports.get(name) or {}
            if not isinstance(then.get('in'), int) or then['in'] <= 0:
                continue		# nothing came in the boot before either: nothing on it talks
            # back from this look, as long as the port had its link and counted nothing more in
            since = look
            for earlier in reversed(looks):
                port = earlier['ports'].get(name) or {}
                if port.get('link') != 'active' or port.get('in') != now['in']:
                    break
                since = earlier
            sent = (since['ports'].get(name) or {}).get('out')
            if look['at'] - since['at'] < SILENT_FOR or not isinstance(sent, int) \
                    or not isinstance(now.get('out'), int) or now['out'] <= sent:
                continue
            reported.append(name)
            record['reported'] = reported
            save(PORTS_RECORD, record)
        minutes = (look['at'] - first['at']) // 60
        out = now['out'] - at_first['out'] if isinstance(now.get('out'), int) \
            and isinstance(at_first.get('out'), int) else '?'
        evidence = [port_line(l, name, boot) for l in looks]
        evidence += driver_lines(first, 'at the first look of this boot') + driver_lines(look, 'now')
        if before.get('first') and before.get('last'):
            evidence += ['the boot before, from %s:' % iso(before.get('boot')),
                         port_line(before['first'], name, before.get('boot')),
                         port_line(before['last'], name, before.get('boot'))]
            evidence += driver_lines(before['last'], 'at its last look')
        problems.append({
            'part': 'os-xgs-npu', 'kind': 'port-silent',
            'title': '%s has received nothing since the boot, with its link and an address, for %d minutes'
                     % (name, minutes),
            'summary': ('%s has counted no frame in since this boot\'s first look, %d minutes ago, and sent '
                        '%s, with its link up and an address of its own; in the boot before it did receive '
                        '(#1238). Its counters at each look of this boot are below, and the boot before\'s. %s'
                        % (name, minutes, out, silent_port_driver(look))),
            'evidence': evidence,
            'evidence_lines': len(evidence),
            'signature': 'port silent ' + name,
            # once a boot: found again at each look until the port counts a frame in, which it cannot stop
            # having done before the next boot; the record of this one is in that boot's report
            'condition': 'boot %s' % record['mark'],
        })
    return problems


def confirmed_table(result):
    """What a port check that agrees confirmed, as a key: this appliance, the model, each port's binding
    and the agent's front tags the table does not have - not a port's link, which comes and goes, nor
    whether a LAGG's address made the driver's tag the way to tell. The appliance's own name is in it, so
    a disk copied into another unit of the model says the agreement there too: the state is the disk's."""
    rows = [{k: v for k, v in r.items() if k not in ('link', 'by_tag')} for r in result.get('ports') or []]
    text = json.dumps([appliance_id(), result.get('assembly'), rows,
                       result.get('agent_front_tags_not_in_table') or []], sort_keys=True)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


# State files that say a report was made, written only once the queue holding that report is saved
# (collect(), queue_saved()): a look that fails between the two leaves the report to be made again at
# the next look, not marked as said and lost.
AFTER_QUEUE = {}


def queue_saved():
    for name, value in list(AFTER_QUEUE.items()):
        save(name, value)
    AFTER_QUEUE.clear()


def from_untested_model():
    """A model this project has not been run on (board.sh's "rnd"): once a boot, ten minutes in, its
    driver's ports held against what its coprocessor reports - scripts/xgs/portcheck.py, which compares
    on the appliance and prints only labels, tags and interface names. Its first owner's report is what
    confirms the model's table, or shows where it is wrong.

    A table that agrees is said once from an appliance: an agreement is sent when what it confirmed
    (confirmed_table()) is not what the last agreement sent from this appliance confirmed - another
    table after an update, the agent's front tags beyond it, another unit the disk was copied into - and
    never for the same table again, whatever was found between (a table that disagreed and agrees again
    unchanged is not news). Until 2026-11-07 it was sent from every boot: two owners' XGS 126s found
    "they agree" forty times between them, and #812 took seventeen notes of it and was reopened as if a
    fix had failed. The answer of a model whose front ports are all behind the switch, which has none of
    the coprocessor's own to compare, is said once in the same way (since 2026-11-25)."""
    board = run(['/bin/sh', '/usr/local/opnsense/scripts/xgs/board.sh']).split()
    if len(board) < 3 or board[2] != 'rnd':
        return []
    boot = boot_time()
    last = load('untested.json', {})
    if not boot or time.time() - boot < READY_AFTER or last.get('boot') == boot:
        return []
    # Nothing to hold the table against without the driver: the XGS 2300 of #818 sent "the coprocessor
    # could not be read" from the boot its driver was installed in (#657, 2026-11-02). Not this boot's
    # look either, so it is made once the driver is there.
    if not sysctl(('dev.octep.0' if board[1] == 'octeontx' else 'dev.npuep.0') + '.%desc'):
        return []
    try:
        import portcheck
        result = portcheck.check()
    except Exception:		# a check that cannot run says nothing; the driver's own report covers it
        return []
    # A coprocessor not asked, because another caller had its console, is not this boot's look: nothing
    # is sent and nothing kept, and the next look asks again. Until 2026-12-18 it was sent as "the
    # coprocessor did not answer" and the boot's look was spent on it (#1337).
    if result.get('verdict') == 'not_asked':
        return []
    # Every other verdict - not read, two interfaces on one address, disagrees - keeps what the last
    # agreement sent confirmed: the same table agreeing again after it is not news.
    # A model whose front ports are all behind the switch (portcheck.py's "switch_only": its coprocessor
    # answered with its link to the switch alone, and there is none of the coprocessor's own to compare)
    # is said the same way, once from an appliance and for what it found, under a signature of its own: it
    # is all the check can say of such a model, and once said it is not news. Until 2026-11-25 it was
    # "unread", the signature of a coprocessor that did not answer, from every boot of an XGS 107 and an
    # XGS 107w: noted again each day, and never to be closed by an agreement (#880, #1177).
    state = {'boot': boot, 'agreed': last.get('agreed'), 'switch_only': last.get('switch_only')}
    if result['verdict'] in ('agrees', 'switch_only'):
        held = 'agreed' if result['verdict'] == 'agrees' else 'switch_only'
        table = confirmed_table(result)
        if table == last.get(held):
            save('untested.json', state)
            return []
        state[held] = table
    AFTER_QUEUE['untested.json'] = state
    # The relay (relay/worker.js, confirms()) and the site (website/build.py) tell an agreement and a
    # model behind the switch by these words, "port by port: they agree." and "port by port: the
    # coprocessor answered, and lists only its link to the switch - ": they change together.
    said = {'agrees': 'they agree', 'disagrees': 'they do NOT agree - the table is wrong for this model',
            'unclear': 'not all of them can be judged - two of its interfaces carry one address',
            'switch_only': 'the coprocessor answered, and lists only its link to the switch - every front port '
                           'of this model is behind the switch, which this check does not compare'}
    # why it could not be read, since 2026-10-26 (#657); the signature stays the verdict's, so a
    # report keeps reaching the issue it reached before
    unread = {'no_answer': 'the coprocessor did not answer',
              'no_table': 'the coprocessor answered, but without its list of ports',
              'empty_table': "the coprocessor answered, and its list of ports was empty",
              'cut_short': 'the coprocessor answered, but its answer was cut short',
              'no_front_ports': 'the coprocessor answered, and its list of ports has no front port'}
    said['unread'] = unread.get(result.get('why'), 'the coprocessor could not be read')
    return [{
        'part': 'os-xgs-npu', 'kind': 'untested-model',
        'title': ('%s (%s): added untested - its coprocessor answers, and its front ports are all behind the switch'
                  if result['verdict'] == 'switch_only' else
                  '%s (%s): added untested - its ports as its coprocessor reports them')
                 % (result.get('model'), result.get('assembly')),
        'summary': "This model was added from the vendor's board files without being tested: there is no "
                   "such appliance here. This holds its driver's port table against what its coprocessor "
                   "reports, port by port: %s." % said.get(result['verdict'], 'the coprocessor could not be read'),
        'evidence': result['lines'],
        'signature': 'untested model %s %s' % (result.get('assembly'), result['verdict']),
        'key': result.get('assembly'),
    }]


def from_module():
    stamp = module_stamp()
    # A module waiting for its reboot is the follower's work done, not a rebuild it missed: until
    # 2026-11-06 it was reported as one at every look until that reboot (#881).
    if stamp is None or stamp['matches'] or waits_for_its_reboot(stamp):
        return []
    return [{
        'part': 'os-xgs-npu', 'kind': 'module-mismatch',
        'title': '%s.ko was built for another kernel' % stamp['module'],
        'summary': 'The driver module does not match the running kernel: the kernel follower did not '
                   'rebuild it, and a module built for another kernel can load and misread its structures.',
        'evidence': ['built for: ' + stamp['built_for'], 'running:   ' + stamp['running']],
        'signature': 'module mismatch',
        # one occurrence while these two stay, across boots: it is the files on the disk
        'condition': 'built for %s, running %s' % (stamp['built_for'], stamp['running']),
    }]


def from_driver_back():
    """The driver of the release installed gave its place to the one that last worked here, or got it back when that one
    did no better (octep/driver-kept.sh). Once for each driver that did so: what it left behind says which."""
    said = {}
    for line in read('/var/db/os-xgs-npu/driver-back').splitlines():
        key, _, value = line.partition('=')
        said[key] = value.strip()
    module = os.path.basename(said.get('module', ''))
    if module not in ('octep.ko', 'npuep.ko') or not said.get('out'):
        return []
    again = said.get('again', '').isdigit()
    built_for = read('/boot/modules/%s.kernel' % module).strip()
    # What the kernel had said of the driver when it was put out: by the time of this look the message buffer
    # holds the other one's lines, and after a restart it may hold none of either.
    kernel = [line for line in read('/var/db/os-xgs-npu/driver-back.said').splitlines() if line.strip()]
    return [{
        'part': 'os-xgs-npu', 'kind': 'driver-back',
        'title': '%s of the release installed did not work here' % module,
        'summary': ('The driver that last worked here took its place and did no better, so the release\'s own is '
                    'there again: the driver may not be the reason.' if again else
                    'The driver that last worked here was put in its place.'),
        'evidence': ['why: ' + said.get('why', 'not written down'),
                     'at: ' + (iso(int(said['at'])) if said.get('at', '').isdigit() else 'not written down'),
                     'the release\'s driver: %s, its sources %s' % (said['out'][:16], said.get('outsources', '')[:16] or
                                                                   'not known'),
                     'the driver that last worked: ' + (said.get('kept', '')[:16] or 'not known'),
                     'built for: ' + (built_for or 'not known')] +
                    (['the kernel\'s last lines about it:'] + kernel[-(EVIDENCE_LINES - 6):] if kernel else
                     ['the kernel\'s lines about it: none were left']),
        'signature': 'driver back' + (' again' if again else ''),
        # one occurrence for each driver that did not work, however many boots the other one then runs
        'condition': '%s%s' % (said['out'][:16], ' again' if again else ''),
    }]


# The frames every panic shares - the debugger's entry, the panic, the trap, and the lock code a
# panic about a lock passes through - say nothing about where it happened. Until 2026-10-18 the
# fingerprint was the first three frames, which for every page fault are kdb_enter, panic and
# trap_pfault: two different crashes on two appliances were filed as one issue (#467).
GENERIC_FRAMES = re.compile(r'^(?:kdb_\w+|vpanic|panic|trap|trap_\w+|calltrap|db_\w+|doreti\w*|fork_\w+'
                            r'|Xfast\w*|propagate_priority|turnstile_\w+|_*mtx_\w+|_*sx_\w+|sleepq_\w+'
                            r'|witness_\w+)$')
# A frame of the coprocessor's drivers: octep, and the npuep module's parts - npurpc, npuflow, npupf,
# npugiu, npunwa, npunhop - which a match on "npuep" alone missed (#468).
DRIVER_FRAME = re.compile(r'\b(?:octep|npu(?:ep|rpc|flow|pf|giu|nwa|nhop|mgmt|ctl)|mvmgmt)\w*\(\) at ')
# A backtrace's lines in the message buffer, each with the uptime the kernel puts before it there
# ("[11178] "): a frame, as ddb.txt's are told (from_crash), and what ddb writes between frames - the
# trap or system call they crossed ("--- trap 0xc, rip = ...") and, on arm64, a frame's own registers
# on the lines under it.
BACKTRACE_FRAME = re.compile(r'^(?:\[\d+\] )?\S+\(\) at ')
BACKTRACE_BETWEEN = re.compile(r'^(?:\[\d+\] )?(?:--- |\s)')
# How far below the kernel's own panic line the backtrace's heading is: vpanic() writes "cpuid = N"
# and "time = N" between them. A program's own "panic: " line, which dmesg -a holds too with the
# console's output, has no backtrace under it.
PANIC_TO_BACKTRACE = 5


def kernel_panic_line(lines):
    """Where the kernel's own panic line is in the message buffer - the last "panic: " line with the
    backtrace's heading within PANIC_TO_BACKTRACE lines under it - or None."""
    found = None
    for i, line in enumerate(lines):
        if re.search(r'\bpanic: ', line) and any(
                'KDB: stack backtrace:' in later for later in lines[i + 1:i + 1 + PANIC_TO_BACKTRACE]):
            found = i
    return found


def msgbuf_evidence(lines, before=10, block_max=40, tail=15, frames=20):
    """The message buffer's lines worth a report: what the kernel logged just before the trap, the
    trap itself - its fault address, instruction pointer and process, up to the panic line - and the
    buffer's last lines, each once. The last lines alone are the end of the backtrace, which ddb.txt
    already has, and a page fault reported with them only could not say what faulted or what had
    happened just before it (#755).

    Where the trap is followed by the backtrace the panic wrote ("KDB: stack backtrace:"), it is that
    backtrace from its heading, its first `frames` frames and the lines between them, in place of the
    last lines: those began below the function that faulted and the one that called it, and a restart
    without a dump was reported without either (#1334). `frames` counts frames as from_crash counts
    ddb.txt's.

    A panic with no trap before it - panic() called by the kernel itself, a failed assertion or a lock
    taken twice - is taken from its own panic line as a trap is: the lines before it, the panic line,
    and the backtrace after it (#1348). Until 2026-12-20 it kept the buffer's last lines alone, the
    backtrace's end, without the panic line or the frames that name what called it. With neither a trap
    nor the kernel's panic line (kernel_panic_line()), the buffer's last lines, as before. With tail=0 -
    a dump whose ddb.txt has the backtrace - no backtrace and no last lines."""
    trap = None
    for i, line in enumerate(lines):
        if re.search(r'Fatal trap \d+', line):
            trap = i
    if trap is None:
        trap = kernel_panic_line(lines)
    else:
        # The buffer can hold an earlier boot's trap and then the panic that made the dump, which has
        # no trap: that panic comes after the trap's own block, which ends at its own "panic: " line.
        # The trap's own "panic: " line is the first one after it, however far below it lies: a
        # same-boot trap whose panic line is past block_max keeps its trap.
        panic = kernel_panic_line(lines)
        own = next((j for j in range(trap, len(lines)) if re.search(r'\bpanic: ', lines[j])), None)
        if panic is not None and own is not None and panic > own:
            trap = panic
    if trap is None:
        return lines[-tail:] if tail else []
    end = min(len(lines), trap + block_max)
    for i in range(trap, end):
        if re.search(r'\bpanic: ', lines[i]):
            end = i + 1
            break
    start = max(0, trap - before)
    if tail:
        for i in range(end, len(lines)):
            if 'KDB: stack backtrace:' in lines[i]:
                trace, taken = [lines[i]], 0
                for line in lines[i + 1:]:
                    if not BACKTRACE_FRAME.match(line) and not BACKTRACE_BETWEEN.match(line):
                        break
                    trace.append(line)
                    if BACKTRACE_FRAME.match(line):
                        taken += 1
                        if taken == frames:
                            break
                return lines[start:end] + trace
    return lines[start:end] + lines[max(end, len(lines) - tail):]


# THE RECORD OF A STOP (scripts/xgs/stop_record.py): a dump the kernel's debugger wrote because the host's
# programs had not run, and not because the kernel had panicked. ddb writes above each command's output
# the script it is of ("db:1:stop.full>  acttrace"), and above each thread's trace whose it is: `bt` the
# thread that entered the debugger, `acttrace` and `alltrace` the command, and its processor where it is
# on one. `show allpcpu` has the thread's own name, which for the kernel's threads says more than "kernel".
DDB_COMMAND = re.compile(r'^db:\d+:\S+> +(\S.*?) *$')
DDB_THREAD = re.compile(r'^Tracing (?:command (.*) )?pid (-?\d+) tid (\d+) td \S+(?: \(CPU (\d+)\))?$')
DDB_FRAME = re.compile(r'^(\S+)\(\) at (\S+?)(?:/frame \S+)?$')
DDB_CURRENT = re.compile(r'^curthread += \S+: pid -?\d+ tid (\d+) .*"(.*)"$')
DDB_PROCESS = re.compile(r'^ *(\d+) +\d+ +\d+ +\d+ +(\S+) +(.*?) *(?:0x[0-9a-f]+)? +watchdogd$')
# What the kernel writes to its message buffer as it enters the debugger, and what of it is a stop's alone: its
# clock found the timer not patted (sys/dev/watchdog/watchdog.c). ddb's `bt` does not say so: of the thread that
# entered, it leaves out the function that called the debugger, here wd_timeout_cb (both appliances, 2026-12-29).
ENTERED = 'KDB: enter: '
FOUND_STOPPED = re.compile(r'KDB: enter: watchdog \w+-timeout')
# How a processor is stopped for the debugger, on top of what it was doing: a non-maskable interrupt.
NMI_FRAME = re.compile(r'^(?:cpustop_handler|ipi_nmi_handler|nmi_\w+|trap)\+')
# The scheduler's own functions carry its name between the words: sched_ule_idletd, sched_ule_sswitch.
IDLE_FRAME = re.compile(r'^(?:acpi_cpu_|cpu_idle|cpu_mwait|mwait_|sched_\w*idletd)')
# Every thread that waits is in these; what it waits for is below them.
SWITCH_FRAME = re.compile(r'^(?:sched_\w*switch|mi_switch|sleepq_\w+|_*m?sleep\w*|turnstile_wait)\+')
# A line of the message buffer that a program wrote on the console, or sent to the system log: its priority
# is of another facility than the kernel's, which is 0 to 7. dmesg leaves the same ones out.
PROGRAM_LINE = re.compile(r'^<(?:[89]|\d{2,})>')
STOP_FRAMES = 8         # of one thread, innermost first
STOP_PROCESSORS = 24    # with a line of their own; the idle ones share one
STOP_KERNEL_LINES = 15  # the kernel's last before it


def debugger_sections(lines):
    """ddb.txt by command: {command: the lines under it}, the first of a command that ran twice."""
    sections, now = {}, []
    for line in lines:
        command = DDB_COMMAND.match(line)
        if command:
            now = []
            sections.setdefault(command.group(1), now)
        else:
            now.append(line)
    return sections


def debugger_threads(lines):
    """The threads traced in one command's output: whose each is, its processor or None, the functions it
    was in, innermost first ("name+0x1f"), and `answered`: whether its processor stopped when the debugger
    told it to. The functions of that interrupt are left out: under them is what it was doing. A processor
    that did not answer has a trace too, of where its thread was last switched out."""
    threads = []
    for line in lines:
        head, frame = DDB_THREAD.match(line), DDB_FRAME.match(line)
        if head:
            threads.append({'command': head.group(1) or '', 'pid': head.group(2), 'tid': head.group(3),
                            'cpu': int(head.group(4)) if head.group(4) else None, 'frames': [], 'answered': False})
        elif threads and frame:
            threads[-1]['frames'].append(frame.group(2))
        elif threads and line.startswith('--- trap') and any(NMI_FRAME.match(f) for f in threads[-1]['frames']):
            threads[-1].update(frames=[], answered=True)
    return threads


def stop_found(msgbuf):
    """Whether a dump is a stop's record, by its msgbuf.txt: the last entry of the debugger there, which wrote
    the dump, was the clock's over a timer that had not been patted."""
    entered = [line for line in msgbuf if ENTERED in line]
    return bool(entered) and FOUND_STOPPED.search(entered[-1]) is not None


def stop_told(lines):
    """What a stop's record, ddb.txt, says: (a line for each processor and one for watchdogd, what follows
    from them in a sentence or two, what tells this stop from another - for the signature)."""
    sections = debugger_sections(lines)
    names = dict(found.groups() for found in map(DDB_CURRENT.match, sections.get('show allpcpu', [])) if found)
    entered = {thread['tid'] for thread in debugger_threads(sections.get('bt', []))}

    def doing(frames, none='no trace'):
        return ' < '.join(frames[:STOP_FRAMES]) or none

    def whose(thread):
        name = names.get(thread['tid']) or thread['command']
        return name + (' (pid %s)' % thread['pid'] if name == thread['command'] else
                       ' (%s, pid %s)' % (thread['command'], thread['pid']))

    silent, busy, idle, clock = [], [], [], []
    for thread in sorted((t for t in debugger_threads(sections.get('acttrace', [])) if t['cpu'] is not None),
                         key=lambda t: t['cpu']):
        if thread['tid'] in entered:
            clock.append(thread)
        elif not thread['answered']:
            silent.append(thread)
        elif thread['frames'] and thread['command'] == 'idle' and IDLE_FRAME.match(thread['frames'][0]):
            idle.append(thread)
        else:
            busy.append(thread)
    told = ['cpu %d: DID NOT STOP when the debugger told it to; %s, when last switched out: %s' % (
        t['cpu'], whose(t), doing(t['frames'])) for t in silent]
    told += ['cpu %d: %s: %s' % (t['cpu'], whose(t), doing(t['frames'], 'in its own program, not in the kernel'))
             for t in busy]
    if len(told) > STOP_PROCESSORS:
        told[STOP_PROCESSORS:] = ['and %d more processors at work' % (len(told) - STOP_PROCESSORS)]
    told += ['cpu %d: the kernel\'s clock, which wrote this' % t['cpu'] for t in clock]
    told += ['cpu %s: idle' % ', '.join(str(t['cpu']) for t in idle)] if idle else []

    follows, sign = [], ''
    if silent:
        follows.append('Processor %s did not stop when the debugger told it to.' % ', '.join(
            str(t['cpu']) for t in silent))
        sign = 'silent ' + (names.get(silent[0]['tid']) or silent[0]['command'])
    pats = next((found for found in map(DDB_PROCESS.match, sections.get('ps', [])) if found), None)
    if 'ps' not in sections:
        told.append('the processes and the other threads were not written: the host was restarted first')
    elif not pats:
        told.append('watchdogd: not among the processes')
        follows.append('watchdogd was not running.')
        sign = sign or 'no watchdogd'
    else:
        where = next((t['frames'] for t in debugger_threads(sections.get('alltrace', []))
                      if t['pid'] == pats.group(1)), [])
        under = [f for f in where if not SWITCH_FRAME.match(f)]
        told.append('watchdogd (pid %s): state %s%s: %s' % (
            pats.group(1), pats.group(2), ', "%s"' % pats.group(3) if pats.group(3) else '', doing(under or where)))
        if pats.group(2)[0] in 'DLS':
            follows.append('watchdogd was waiting%s.' % (' ("%s")' % pats.group(3) if pats.group(3) else ''))
            sign = sign or 'waiting ' + ' '.join(f.split('+')[0] for f in under[:3])
        elif pats.group(2)[0] == 'R':
            follows.append('watchdogd was ready to run, and was not run.')
        elif pats.group(2)[0] == 'T':
            follows.append('watchdogd had been stopped, as a signal stops a program.')
            sign = sign or 'watchdogd stopped'
    ours = [(t['cpu'], f) for t in silent + busy for f in t['frames'] if DRIVER_FRAME.match(f.split('+')[0] + '() at ')]
    follows.append('Processor %d was in the coprocessor\'s driver (%s).' % (ours[0][0], ours[0][1].split('+')[0]) if ours
                   else 'No processor was in the coprocessor\'s drivers.')
    if not sign and ours:
        sign = 'in ' + ours[0][1].split('+')[0]
    return told, ' '.join(follows), sign


def kernel_before_stop(msgbuf):
    """What the kernel had said last when it found that the host had stopped: its message buffer up to the
    clock's own backtrace, of this boot alone, without what programs had written on the console: after a boot
    that is the console's own page of addresses, and nothing of what came before the stop."""
    end = next((i for i in range(len(msgbuf) - 1, -1, -1) if 'KDB: stack backtrace:' in msgbuf[i]), len(msgbuf))
    start = next((i + 1 for i in range(end - 1, -1, -1) if '---<<BOOT>>---' in msgbuf[i]), 0)
    return [line for line in msgbuf[start:end] if line.strip() and not PROGRAM_LINE.match(line)][-STOP_KERNEL_LINES:]


def from_stop(number, saved, info, ddb, msgbuf):
    """The report of a stop: the appliance restarted without a shutdown, and this one left a record of what
    it had been doing (#988, #1005, #1297). When the boot that ended last wrote is said where the record is
    of the boot before this one, by the record's own time and the starts the look at boot kept."""
    told, follows, sign = stop_told(ddb)
    boots, written = load('boots.json', {}), dump_time(info)
    ended, began = boots.get('previous') or 0, boots.get('last_boot') or 0
    last = (last_written(ended, began) if ended and written is not None and began <= saved
            and ended - DUMP_SLACK <= written <= began + DUMP_SLACK else '')
    return {
        'part': 'os-xgs-npu', 'kind': 'unexpected-reset', 'at': saved, 'occurrence': True,
        'title': 'the host stopped, and its kernel wrote down what each processor was doing',
        'summary': ('The host\'s programs stopped: watchdogd, which tells the hardware watchdog every second that '
                    'they run, had not run for as long as the watchdog waits. The kernel\'s clock still '
                    'ran: it wrote down what each processor was doing, below, before the watchdog restarted the host. '
                    '%s The whole record is textdump.tar.%s in /var/crash.%s' % (follows, number, last)),
        'evidence': told + ['msgbuf: ' + line for line in kernel_before_stop(msgbuf)],
        'evidence_lines': CRASH_EVIDENCE_LINES,
        'signature': ('host stopped ' + sign).strip(),
    }


def from_crash(seen):
    """A kernel crash dump, read where savecore left it: a panic's, or the record of a stop (from_stop()).
    Nothing in /var/crash is removed here."""
    problems = []
    for info in sorted(glob.glob(path('/var/crash/info.*'))):
        # info.last is savecore's link to the newest dump, not a dump of its own: read it as one and
        # the newest crash is counted twice (#469 said three times for two).
        if not re.search(r'\.\d+$', info):
            continue
        try:
            mtime = int(os.path.getmtime(info))
        except OSError:
            continue
        key = '%s@%d' % (os.path.basename(info), mtime)
        if key in seen:
            continue
        seen.append(key)
        text = read(info[len(ROOT):] if ROOT else info)
        # Empty in a dump the debugger wrote without a panic: the line after it is not the panic's.
        panic = re.search(r'Panic String:[ \t]*(.*)', text)
        panic = panic.group(1).strip() if panic else ''
        number = info.rsplit('.', 1)[-1]
        frames = []
        trace = []
        msgbuf = []
        ddb = []
        textdump = path('/var/crash/textdump.tar.%s' % number)
        if os.path.exists(textdump):
            try:
                with tarfile.open(textdump) as tar:
                    for member in ('ddb.txt', 'msgbuf.txt'):
                        try:
                            body = tar.extractfile(member).read().decode('utf-8', 'replace')
                        except (KeyError, AttributeError):
                            continue
                        lines = body.splitlines()
                        if member == 'ddb.txt':
                            ddb = lines
                            trace = [l for l in lines if re.match(r'^\S+\(\) at ', l)]
                            frames = [f for f in (l.split('()')[0] for l in trace)
                                      if not GENERIC_FRAMES.match(f)][:8]
                        else:
                            msgbuf = lines
            except (OSError, tarfile.TarError):
                pass
        if not panic and stop_found(msgbuf):
            problems.append(from_stop(number, mtime, info, ddb, msgbuf))
            continue
        panic = panic or 'unknown'
        # In the order a reader needs it, as the report keeps the last lines: what the kernel said
        # before the trap and the trap, then the backtrace - and the message buffer's last lines
        # only when there is no ddb backtrace, since they are the same backtrace's end.
        evidence = ['panic: ' + panic]
        evidence += ['msgbuf: ' + l for l in msgbuf_evidence(msgbuf, tail=0 if trace else 15)]
        evidence += ['ddb: ' + l for l in trace[:20]]
        names_driver = any(DRIVER_FRAME.search(l) for l in evidence)
        problems.append({
            'part': 'os-xgs-npu', 'kind': 'kernel-panic', 'at': mtime, 'occurrence': True,
            'title': 'kernel panic: %s' % panic,
            'summary': 'The kernel panicked and saved a crash dump. ' + (
                'The backtrace names the coprocessor\'s driver.' if names_driver else
                'The backtrace does not name the coprocessor\'s drivers.'),
            'evidence': evidence, 'evidence_lines': CRASH_EVIDENCE_LINES,
            'signature': 'panic %s %s' % (panic, ' '.join(frames[:3])),
        })
    return problems


# -------------------------------------------------------------------------------- the reset check

# In the kernel's environment, this boot's start as its look wrote it down - boots.json's last_boot
# (from_reset). The stop hook 90-xgs-report copies it into its line, and the next look knows by it which
# boot that line ended, whatever the clock did within that boot (#701). The loader gives every boot an
# environment of its own, so the name is this boot's or not there: no clock step moves it.
LOOKED = 'xgs.report.boot'


def clean_since(previous, until=None):
    """Whether the boot that started at `previous` ended in an orderly shutdown - began one: what is
    read here is written as a shutdown starts, and the kernel's part comes after it (from_reset).
    `until`: the next boot's start, where that boot is not this one but one that went before it got as
    far as this check - its end is then found before it or not at all."""
    # Written by rc.syshook.d/stop/90-xgs-report, which rc.reboot, rc.halt and rc.shutdown all run:
    # the time, and the boot it ended as that boot's look wrote it down (LOOKED), where the look ran.
    try:
        with open(os.path.join(STATE, 'clean-shutdown'), 'r', encoding='utf-8') as handle:
            words = handle.read().split()
    except OSError:
        words = []
    # A LINE THAT NAMES ITS BOOT ENDED THAT BOOT, AND NO OTHER, WHATEVER THE CLOCK SAID. Told by its time
    # alone, a line written after the clock went back within the boot falls before the boot's start: an
    # XGS 126's started by a clock an hour ahead, the clock was put back, and its reboot was filed as a
    # reset (#701, 2026-11-14). The kernel's sync in the message buffer says it too (kernel_rebooted()),
    # but only where the restart kept the buffer, and the second XGS 3300 did not keep it through one of
    # its orderly reboots of 2026-11-29. The other way, a clock put forward within a boot puts its line
    # after the start of a later boot that went before its own look, and told by the time the line was
    # taken for that later boot's end. A line with its time alone - a boot whose look did not run, or a
    # stop hook from before 2026-11-30 - is told by the clock, as before.
    if len(words) > 1 and words[1].isdigit():
        if int(words[1]) == previous:
            return True
    elif words and words[0].isdigit() and int(words[0]) >= previous and (until is None or int(words[0]) < until):
        return True
    # A shutdown that did not pass through rc.syshook (reboot(8) at a shell) still leaves its utx
    # record. last(1) prints it with the year when asked, before the time - "shutdown time  Sat Oct
    # 17 2026 06:57", read on the XGS 3300 - and to the minute it fell in, its seconds cut off: only a
    # minute that starts at or after the boot's start can hold that boot's end. The minute the start
    # fell in cannot tell the two apart, and a record there is taken for the shutdown that ended the
    # boot before, written moments before this one started; this boot's own comes from a shell, long
    # after its first minute. Until 2026-11-06 a record up to a minute before the start counted too,
    # and a boot that crashed after a quick restart was taken for one that had ended in order. Before
    # `until`, the same way: a record whose minute starts before the next boot does is taken for this
    # boot's end - the next one's own, in its first minute, would make this one's crash a miss, never a
    # crash where there was none.
    for line in run(['/usr/bin/last', '-y', '-n', '30']).splitlines():
        if not line.startswith('shutdown time'):
            continue
        match = re.search(r'(\w{3} \w{3} +\d+ \d{4} \d\d:\d\d)', line)
        if not match:
            continue
        try:
            when = int(time.mktime(time.strptime(' '.join(match.group(1).split()), '%a %b %d %Y %H:%M')))
        except ValueError:
            continue
        if when >= previous and (until is None or when < until):
            return True
    return False


# Whose lines an unexpected reset's evidence may carry: the kernel's, the logger's, the devices' and
# address clients', and this plugin's own. Other programs write the names an owner chose - a gateway's
# (dpinger), a user's (sshd, sudo, the GUI's audit), a tunnel's, a dynamic DNS host's - which the
# cleaner does not know, and those lines went into public issues (#601).
RESET_EVIDENCE_FROM = re.compile(r'^(kernel|syslog-ng|devd|dhclient|dhcp6c|xgs[\w.-]*|npuctl|npuep[\w.-]*|'
                                 r'octep[\w.-]*)$')


def lost_its_time(started, until):
    """Whether the boot after the one that began at `started` began, at `until`, by a clock not set yet
    (CLOCK_SET_BY), as one that lost its time with the power does: the times of its own lines are years
    before those of the boot that ended."""
    return until < CLOCK_SET_BY <= started


def lines_of(started, until):
    """The system log's lines from the boot that ran from `started` until `until`, the next boot's start,
    told by their times: (the time, the match), as they were written. From the last two daily files that
    can hold one, by the day in their names, which is the appliance's own: a boot loop left for days is
    judged at its end, and the last lines of the boot before it are in the file of the day it began."""
    names = sorted(glob.glob(path('/var/log/system/system_*.log')))
    lost = lost_its_time(started, until)
    if not lost:
        newest = time.strftime('system_%Y%m%d.log', time.localtime(until))
        names = [name for name in names if os.path.basename(name) <= newest]
    for name in names[-2:]:
        with open(name, 'r', encoding='utf-8', errors='replace') as handle:
            for line in handle:
                match = SYSLOG.match(line.rstrip('\n'))
                if match:
                    when = parse_stamp(match.group(2))
                    if started <= when and (lost or when < until - 5):
                        yield when, match


def last_lines_before(boot, since=0):
    """The system log's last lines before this boot: what the machine was doing when it went. Only
    the boot that ended, from `since`: a line from a boot before it is about another one (#701).
    Only the programs RESET_EVIDENCE_FROM names."""
    return ['%s %s: %s' % (match.group(2), match.group(3), match.group(4).strip())
            for _, match in lines_of(since, boot) if RESET_EVIDENCE_FROM.match(match.group(3))][-20:]


def span(seconds):
    """A stretch of time as a report says it: 45 s, 12 min, 46 h 50 min."""
    seconds = max(0, int(seconds))
    if seconds < 60:
        return '%d s' % seconds
    if seconds < 3600:
        return '%d min' % (seconds // 60)
    return '%d h %d min' % (seconds // 3600, seconds % 3600 // 60)


def last_written(started, until):
    """When the boot that ran from `started` until `until`, the next boot's start, last wrote: the system
    log's last line in it, of any program - its time alone, so no program's words go out this way - and
    the problem reporter's last look in it, by the time of summary.json, which every look saves, at boot
    and every five minutes after, reporting on or off. Both by this appliance's clock.

    A reset of a machine at work comes a minute or two after both, the firmware's start before the
    kernel's among them; one of a machine that had stopped long before shows hours. An XGS 136r2's
    restarts on #601 were of both kinds - some within two minutes of the last line, some after one or
    two days in which it wrote not one line of the system log - and its reports did not tell them
    apart, nor whether the logger alone had stopped or everything had (2026-12-07). Where the log holds
    no line of that boot, it says so, not that the boot wrote none: a /var/log kept in memory loses them
    all at a reset. A summary.json saved again in this boot, by a look before the one at boot, is left out.

    A next boot that began by a clock not set yet (lost_its_time(), #1454) is years before both times, so
    how long before it they were is not known, and both are given without it. Where the boot that ended
    began by such a clock itself, or the clock was put back between the two starts, a time does not say
    which boot a line is of, and none is given."""
    if started < CLOCK_SET_BY:
        return (' When that boot wrote last cannot be told: it began by a clock not set yet, and the times of '
                'its lines do not tell them from an earlier boot\'s.')
    lost = lost_its_time(started, until)
    if until <= started and not lost:
        return ' When that boot wrote last cannot be told: the next boot began by an earlier clock than it did.'
    logged = max((when for when, _ in lines_of(started, until)), default=None)
    said = ['the system log holds no line of that boot' if logged is None else
            'the system log at %s' % iso(logged) if lost else
            'the system log at %s, %s before the next boot began' % (iso(logged), span(until - logged))]
    try:
        looked = int(os.path.getmtime(os.path.join(STATE, 'summary.json')))
    except OSError:
        looked = None
    if looked is not None and started <= looked and (lost or looked < until):
        said.append('the problem reporter\'s five-minute look at %s' % iso(looked) +
                    ('' if lost else ', %s before it' % span(until - looked)))
    elif looked is not None and CLOCK_SET_BY <= looked < started:
        said.append('no five-minute look of the problem reporter in that boot')
    return ' What that boot wrote last, by this appliance\'s clock: %s.%s' % (
        '; '.join(said), ' The next boot began by a clock not set yet, so how long before it that was is not '
                         'known.' if lost else '')


# In the kernel's environment, the record reset_reason.py kept at this boot, by its read_at: set as the
# record is kept, and moved by no clock step (reset_reason.py, WHICH BOOT A RECORD IS).
RESET_MARK = 'xgs.reset_reason.read_at'


def reset_reason(boot):
    """What the host's chipset recorded as the cause of the reset that started this boot, as the
    start hook 06-xgs-reset-reason kept it (scripts/xgs/reset_reason.py); None when nothing was kept
    for this boot - no such register on this host, or a hook that has not run. This boot's record is
    the one the kernel's environment names (RESET_MARK), whatever the clock did after it was kept;
    where none is named, the one whose boot is `boot`, this boot's start, within five seconds - which a
    clock step after 65-xgs-report's `follow` moves away from it."""
    kept = load_json('/var/db/os-xgs-npu/reset-reason.json')
    if not isinstance(kept, dict):
        return None
    mark = kenv(RESET_MARK)
    if mark:
        return kept if mark == str(kept.get('read_at')) else None
    if not boot or abs(int(kept.get('boot') or 0) - boot) > 5:
        return None
    return kept


# What the kernel prints as it syncs the disks in an orderly reboot (bufshutdown() in vfs_bio.c). A
# panic does not sync them unless kern.sync_on_panic is set, which it is not by default.
KERNEL_SYNC = re.compile(r'Syncing disks|All buffers synced|Final sync complete|Giving up on \d+ buffers')
# The chipset's bits for a reboot (19: software wrote 0x6 to port 0xCF9) and for a reset that came
# after one began: the reset pin (16) and the hardware watchdog (25).
REBOOT_BIT = 19
WATCHDOG_BIT = 25
RESET_AFTER_BITS = (16, WATCHDOG_BIT)


def kernel_rebooted(prior, kernel, reason):
    """Whether the boot that ended went by the kernel's own orderly reboot (#701): its message buffer,
    `prior` - the lines the kernel itself wrote, `kernel` - shows the disks' sync and no panic, and the
    chipset recorded a reboot (bit 19) and neither the reset pin nor the watchdog after it (16, 25).
    A host with no such record (`reason` None) is not judged this way."""
    if not isinstance(reason, dict):
        return False
    bits = {b.get('bit') for b in reason.get('bits', []) if isinstance(b, dict)}
    if REBOOT_BIT not in bits or bits.intersection(RESET_AFTER_BITS):
        return False
    return any(KERNEL_SYNC.search(line) for line in prior if line in kernel)


# The boots that went before this check, judged at the next that gets as far, at most: each is judged
# from the system log, read again for it, and a boot loop left for days is a thousand of them. The first
# is one of those judged, the last boot this check ran in: how that one ended is how the loop began.
UNREPORTED_KEEP = 20


def unreported_boots(previous, boot):
    """The boots that began after `previous`, the last one this check ran in, and before `boot`, this
    one, and never got as far as this check: oldest first, each one's start as the early hook
    05-xgs-report wrote it down."""
    try:
        with open(os.path.join(STATE, 'boots-unreported'), 'r', encoding='utf-8') as handle:
            words = handle.read().split()
    except OSError:
        words = []
    return sorted({int(w) for w in words if w.isdigit() and previous < int(w) < boot})


def unread_end(started, until):
    """The report of a boot that did not end in order and is not the one just before this: the boot
    after it, which began at `until`, went too before it got as far as this check (from_reset). The
    message buffer, a crash dump and the chipset's record are of the last reset, so the system log's
    last lines before that boot are all that is known of how this one ended."""
    return {
        'part': 'os-xgs-npu', 'kind': 'unexpected-reset', 'at': until, 'occurrence': True,
        'title': 'the appliance restarted without a shutdown',
        'summary': ('The boot that started at %s ended without an orderly shutdown, and the boot after '
                    'it, which started at %s, went too before the problem reporter could look at boot. '
                    'The message buffer, a crash dump and the chipset\'s record are of the later reset, '
                    'so what the system log had last before that boot is all that is known of how this '
                    'one ended.' % (iso(started), iso(until))) + last_written(started, until),
        'evidence': last_lines_before(until, started),
        'signature': 'unexpected reset unread',
    }


def stop_record_state():
    """What a stop of the host leaves in this boot, as scripts/xgs/stop_record.py has it armed: {"stops":
    the seconds after which the kernel writes its record, or None, "panics", "device"}; None where the
    script is not there or says nothing."""
    try:
        state = json.loads(run(['/usr/local/opnsense/scripts/xgs/stop_record.py', 'show']) or 'null')
    except ValueError:
        return None
    return state if isinstance(state, dict) else None


# What the kernel says as it enters the debugger for a stop (kdb_enter(), sys/dev/watchdog/watchdog.c).
RECORD_BEGUN = 'KDB: enter: watchdog'


def no_record(armed, begun):
    """Why a boot the hardware watchdog ended left no record of its stop, in a sentence for its report:
    `armed`, stop_record_state() as that boot's look found it, and `begun`, whether its message buffer
    shows that the kernel had begun to write. A record that was armed and was not written says what the
    watchdog alone does not: the kernel's own clock had stopped too, not the host's programs only."""
    if armed is None:
        return ''
    if not isinstance(armed.get('stops'), int):
        return ' No record of a stop was armed as that boot began.'
    what = 'to %s what each processor was doing' % (armed.get('device') or 'its dump device')
    if begun:
        return (' The host\'s programs had not run for %d s when its kernel began to write %s, as its message '
                'buffer shows; the record did not get there.' % (armed['stops'], what))
    return (' A record of a stop was armed as that boot began: %d s after the host\'s programs last ran%s, its '
            'kernel was to write %s. None was written: the kernel\'s own clock had stopped as well, or that disk '
            'took nothing.' % (armed['stops'], ', or at a panic' if armed.get('panics') else '', what))


DUMP_SLACK = 5         # seconds either side of a boot's bounds, for a dump's own time against them


def dumps_saved():
    """The crash dumps savecore has saved, {"info.N@<its file's time>": its path}, named as from_crash()
    names them: info.last, savecore's link to the newest, is not one of its own."""
    out = {}
    for info in glob.glob(path('/var/crash/info.*')):
        if not re.search(r'\.\d+$', info):
            continue
        try:
            out['%s@%d' % (os.path.basename(info), int(os.path.getmtime(info)))] = info
        except OSError:
            continue
    return out


def dump_time(info):
    """A dump's own time, savecore's "Dumptime: 2026-11-05 07:57:12 +0000" in its info.N - by the clock
    of the kernel that wrote it - or None when it cannot be read."""
    found = re.search(r'Dumptime:\s*(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d{4})',
                      read(info[len(ROOT):] if ROOT else info))
    if not found:
        return None
    try:
        return datetime.datetime.strptime(found.group(1), '%Y-%m-%d %H:%M:%S %z').timestamp()
    except ValueError:
        return None


def dumped_between(started, until, seen=None):
    """Whether a crash dump savecore saved was written in the boot that ran from `started` to `until`,
    by the dump's own time: the second way of telling it (saved_this_boot() is the first). By the time
    this runs, rc's savecore has taken the dump off the dump device - savecore -C then finds none - and
    from_crash() reports it. An info.N with no time read is not taken as this boot's here.

    A dump the last look had seen (`seen`, as boots.json keeps it; None before a look kept it) was saved
    by the time that look ran - in the boot that ended or one before it - so it was written in a boot
    before the one that ended, whatever its own time says. Its time is by the clock of the kernel that
    wrote it: one seventy minutes ahead, as an XGS 126's was (#1217), puts it inside the boot that ended,
    and a reset of that boot with no dump of its own went unreported (the review of 2026-11-25)."""
    if not started or not until:
        return False
    for key, info in dumps_saved().items():
        if seen is not None and key in seen:
            continue
        when = dump_time(info)
        if when is not None and started - DUMP_SLACK <= when <= until + DUMP_SLACK:
            return True
    return False


def saved_this_boot(started, boot, seen, left, looked):
    """Whether savecore saved, at this boot, a crash dump that the boot which started at `started` - the
    one that just ended - wrote: told by when the dump was saved and what was on the device before it,
    not by the dump's own time, which is by the clock of the kernel that crashed.

    OPNsense's /etc/rc runs savecore (rc.subr.d/crashdump) before the early hooks and the start hooks,
    so every boot that got as far as 05-xgs-report has taken what was on the dump device off it. A dump
    saved at this boot was written after the boot that ended had its own savecore - in that boot -
    unless that savecore left one on the device unsaved (a full /var/crash, say). The look at each boot
    keeps what it found (boots.json): `seen`, the dumps saved by then, and `left`, whether one was still
    on the device; both None before a look kept them. `looked`: the boot that ended is the one that look
    ran in, with no boot between whose own savecore could have saved a dump.

    Saved at this boot is a dump that look had not seen, when `looked`; otherwise one it had not seen
    whose file is from this boot's start or after, by this boot's clock. And where one may have been
    left on the device - that look did not find none there, or a boot went between - a dump whose own
    time puts it before the boot that ended began is a boot further back's, saved only now: it does not
    stand for this restart (the review of 2026-11-18)."""
    for key, info in dumps_saved().items():
        if seen is not None and key in seen:
            continue
        if not (looked and seen is not None) and int(key.rsplit('@', 1)[1]) < boot:
            continue
        if not (looked and left is False):
            when = dump_time(info)
            if when is not None and when < started - DUMP_SLACK:
                continue
        return True
    return False


def from_reset():
    boot = boot_time()
    record = load('boots.json', {})
    previous = record.get('last_boot', 0)
    # EVERY BOOT SINCE THE LAST LOOK, not only the last one it ran in. The early hook 05-xgs-report
    # writes each boot down as it begins, and this takes the record away (below), so one left is a boot
    # that went before the start hook ran this - a panic in a driver's load, a hang a watchdog ended.
    # Until 2026-11-06 nothing wrote such a boot down: the end of the boot before it was judged
    # instead, with this one's evidence, and found orderly, and the crash went unreported (the review's
    # P18). Each is judged between its start and the next one's: the boot just before this one with
    # everything that tells how it ended, the others with their last lines.
    chain = ([previous] if previous else []) + unreported_boots(previous, boot)
    # cut to UNREPORTED_KEEP as pairs, each boot with the one that began after it: cut before that, the
    # last boot this ran in was judged up to the start of a boot days later in the loop, and by its lines
    pairs = list(zip(chain, chain[1:]))
    problems = [unread_end(started, until) for started, until in pairs[:1] + pairs[1:][1 - UNREPORTED_KEEP:]
                if not clean_since(started, until)]
    # The boot that ended is the one the last look ran in when no other went between them.
    looked = bool(previous) and len(chain) == 1
    seen = record.get('dumps') if isinstance(record.get('dumps'), list) else None
    left = record.get('dump_left') if isinstance(record.get('dump_left'), bool) else None
    armed = record.get('stop_record') if looked and isinstance(record.get('stop_record'), dict) else None
    previous = chain[-1] if chain else 0
    # A look run again in the boot whose look wrote `previous` down - by hand, after the clock was
    # stepped and moved kern.boottime - is in that same boot: none ended since (LOOKED).
    ended = bool(previous and boot and previous != boot and kenv(LOOKED) != str(previous))
    orderly = ended and clean_since(previous)
    boots = run(['/sbin/dmesg', '-a']).split('---<<BOOT>>---') if ended else []
    kept = len(boots) > 2
    # What the kernel said last in the boot that ended, when the buffer kept it: a panic that wrote
    # no dump is there and nowhere else - the kernel restarts the machine itself, which reads as a
    # reboot to the chipset (2026-10-26: an XGS 126 reset a minute into a boot, bit 19 alone).
    prior = boots[-2].splitlines() if kept else []
    # Whether it panicked, from the kernel's own records alone: dmesg -a holds what was written to the
    # console and the syslog records too, so a program's own "panic: " line there filed a panic of the
    # kernel, and in automatic mode sent it (the release check's review of 2026-11-07, K5). The lines
    # shown as evidence stay -a's, which say more of what led to it.
    # The boot's own lines, as dmesg -a splits them, those of them the kernel itself wrote: not dmesg's own
    # split, whose boot markers can number fewer - a warm restart glues the next boot's marker onto a
    # console line still open ("Configuring interfaces..."), and dmesg drops that line, marker and all,
    # so its second-to-last part was a boot before, and that boot's panic was filed for this one (the
    # release check's review of 0.1.0-alpha.15.1, reproduced in its stand-ins).
    kernel = set(run(['/sbin/dmesg']).splitlines()) if kept else set()
    panicked = any(re.search(r'Fatal trap \d+|\bpanic: ', line) for line in prior if line in kernel)
    # AND A REBOOT THE KERNEL CARRIED OUT IN ORDER ENDED IN ORDER, WHATEVER THE CLOCK SAID OF IT. The
    # shutdown's record is told from the boot's start by the clock, and a clock stepped back within the
    # boot puts the record before the start: an XGS 126 started at 14:15:33 by a clock an hour ahead,
    # the clock was put back, and its reboot was filed as a reset (#701, 2026-11-14). The kernel's own
    # sync in the buffer the restart kept, and the chipset's record of a reboot (kernel_rebooted()), say
    # it without the clock.
    if ended and not orderly and not panicked and kernel_rebooted(prior, kernel, reset_reason(boot)):
        orderly = True
    # AND A SHUTDOWN THAT BEGAN IN ORDER IS NOT ONE THAT ENDED IN ORDER. Its record is written as the
    # stop hooks run, and reboot(8)'s as that starts: OPNsense's last hook, shutdown(8) and the
    # kernel's own part - the disks' sync, every driver's shutdown method - all come after it. A panic
    # there is in the message buffer the restart kept, and is reported; until 2026-11-06 the record was
    # taken for the end, and the panic was not (the review's P13). A hang there that only the power
    # ended leaves nothing a boot can read - the disks were synced with the record on them, and the
    # buffer went with the memory - and still reads as orderly.
    # A PANIC THAT SAVED A DUMP IS ONE PROBLEM, NOT TWO. rc's savecore runs before this and takes the
    # dump off the device, so the check below found none and filed this restart too, saying "No crash
    # dump was written" beside the dump's own report saying one was saved: the XGS 136's panics of
    # 2026-11-03 and 11-05, each queued twice (#1197). A dump written in the boot that ended - one that panicked
    # in its shutdown too - is reported by from_crash(), and that report is this restart's record.
    # Which boot wrote it is told first by when savecore saved it, at this boot (saved_this_boot()), and
    # only then by the own time of a dump the last look had not seen, against the two boots' starts
    # (dumped_between()). The dump's time is by the clock of the kernel that crashed, and the window's
    # end by this boot's: an XGS 126 whose clock moved by more than an hour within a boot (a note it sent
    # to #812 carried a time seventy minutes after the note's own) had its panic of 2026-11-24 filed
    # twice, as the dump's report and as a restart with "No crash dump was written" (#1217, #601).
    saved = ended and (saved_this_boot(previous, boot, seen, left, looked)
                      or dumped_between(previous, boot, seen))
    # A dump still on the device after this boot's savecore is one it did not save: said below for this
    # restart, and kept for the next boot's look, whose savecore may save it.
    dumpdev = sysctl('kern.shutdown.dumpdevname')
    on_device = bool(dumpdev) and succeeds(['/sbin/savecore', '-C', '/dev/' + dumpdev])
    if ended and (not orderly or panicked) and not saved:
        dumped = not orderly and on_device
        # The chipset's own record names the cause where the logs cannot (#454); its named bits go
        # into the signature, so that a watchdog reset and a sync flood are two problems, not one.
        reason = reset_reason(boot)
        named, said = [], ''
        if reason:
            bits = [b for b in reason.get('bits', []) if isinstance(b, dict)]
            named = [str(b.get('bit')) for b in bits if 'no published meaning' not in str(b.get('reason'))]
            said = (' The host\'s chipset recorded the reset as: %s (FCH S5_RESET_STATUS %s).' % (
                '; '.join(str(b.get('reason')) for b in bits), reason.get('value'))
                if bits else ' The host\'s chipset recorded no cause for the reset (FCH S5_RESET_STATUS 0).')
        begun = any(RECORD_BEGUN in line for line in prior if line in kernel)
        if begun or str(WATCHDOG_BIT) in named:
            said += no_record(armed, begun)
        if orderly:
            why = ('Its shutdown began in order - its stop hooks ran, or reboot(8) wrote its record - but '
                   'the message buffer the restart kept holds a kernel panic, below: the kernel panicked '
                   'after that, and restarted the machine itself.')
        elif dumped:
            why = 'A crash dump is waiting on the dump device: the kernel panicked, and the dump is reported on its own once savecore has saved it.'
        elif panicked:
            why = ('No crash dump was written, but the message buffer survived and holds a kernel panic - '
                   'below: the kernel panicked and restarted the machine itself.')
        elif kept:
            why = ('No crash dump was written and the message buffer survived: the machine was reset '
                   'without losing power, by a watchdog, a reset line or a reset button.')
        elif dumpdev and named == [str(REBOOT_BIT)]:
            # A restart by software alone, as the chipset recorded it, is no loss of power, whatever
            # became of the memory: an XGS 136r2 kept no message buffer across any of its thirteen such
            # restarts on #601, and each report said it had lost power or been reset by its hardware. A
            # shutdown may still have begun: one whose records the disk did not take reads the same.
            why = ('No crash dump was written and the message buffer did not survive, but the host\'s '
                   'chipset recorded a restart by software, not a loss of power (below): the machine was '
                   'restarted the way the kernel restarts it, after a panic too, with no shutdown recorded '
                   'before it, and no dump reached ' + dumpdev + '. This host did not keep its memory across '
                   'that restart.')
        elif dumpdev:
            # After a restart by the watchdog, a panic would have left a dump only where its record was armed:
            # OPNsense's own script is still printing on the two consoles of these appliances when the timer
            # ends (docs/measurements/panic-record-2026-11-05.md).
            why = ('No crash dump was written and the message buffer did not survive, so memory was '
                   'cleared: the machine lost power or was reset by its hardware. ' + (
                       'A kernel panic can end the same way: with two consoles the debugger is still printing when '
                       'the watchdog restarts the host, and has written no dump.'
                       if str(WATCHDOG_BIT) in named and not (armed or {}).get('panics') else
                       'A kernel panic would have written a dump to ' + dumpdev + '.'))
        else:
            why = ('No crash dump device is configured, so a panic cannot be told apart from a loss of '
                   'power; the message buffer did ' + ('' if kept else 'not ') + 'survive.')
        evidence = ((['reset reason: ' + reason.get('value', '') + ' - ' + '; '.join(
            'bit %s: %s' % (b.get('bit'), b.get('reason')) for b in reason.get('bits', []))]
            if reason else []) + last_lines_before(boot, previous)
            + ['kernel: ' + line for line in msgbuf_evidence(prior, tail=10)])
        problems.append({
            'part': 'os-xgs-npu', 'kind': 'unexpected-reset', 'at': boot, 'occurrence': True,
            'title': ('the appliance panicked while it shut down' if orderly else
                      'the appliance restarted without a shutdown'),
            'summary': ('The boot that started at %s began an orderly shutdown and did not finish it. %s%s'
                        if orderly else 'The boot that started at %s ended without an orderly shutdown. %s%s') % (
                iso(previous), why, said) + last_written(previous, boot),
            'evidence': evidence,
            # A panic's lines whole: cut to the usual 30 from the front, #1334 kept the backtrace's end
            # and lost its reset reason, the system log's last lines and what the kernel said before the
            # trap. At most 1 + 20 + 50 + 1 + 20 frames and the lines between them; a dump's are kept to
            # CRASH_EVIDENCE_LINES instead (from_crash).
            'evidence_lines': len(evidence) if panicked else EVIDENCE_LINES,
            'signature': 'unexpected reset ' + ('panic in shutdown' if orderly else 'dump' if dumped else
                                                'panic' if panicked else 'warm' if kept else 'cold')
                         + (' bits ' + ','.join(named) if named else ''),
        })
    # and what this boot's savecore saved and left, for the next boot's look to tell a dump of its own, and
    # what a stop of this boot would leave (no_record())
    save('boots.json', {'last_boot': boot, 'previous': previous, 'dumps': sorted(dumps_saved()),
                        'dump_left': on_device, 'stop_record': stop_record_state()})
    # and this boot as written down there, for its stop hook to name in its line (LOOKED)
    if boot:
        run(['/bin/kenv', '%s=%d' % (LOOKED, boot)])
    # The shutdown's record, this boot's own from the early hook, and the boots judged above: this
    # boot got as far as its look.
    for name in ('clean-shutdown', 'boot-started', 'boots-unreported'):
        try:
            os.unlink(os.path.join(STATE, name))
        except OSError:
            pass
    return problems


# ------------------------------------------------------------------------------------ the sending

# A TIME BEFORE THIS PROJECT'S FIRST CODE IS BY A CLOCK NOT SET YET. No part of os-xgs-npu wrote a line,
# and this reporter saw nothing, before 2026-09-25, the day of the project's first commit. An XGS 107r1
# sent a report seen "between 2020-07-01 00:20:12 UTC and 2020-07-01 00:20:12 UTC": its clock read
# 2020-07-01 when its look saw the problem, in the boot that sent the report, 25 minutes after it began
# (#1454). Told by such a time, the sighting falls years before this boot's start, and the sentence on
# the table below (#1405) would call its readings another boot's. A time that cannot be right is not
# judged so: the report says what its times are, and that they do not tell which boot the table is of - on a
# firewall that waits for its owner's Send it can be a later one. A crash dump's is not such a time: it is its
# file's, and savecore can have left it long before os-xgs-npu was installed. A dump is judged as
# before, and is always of a boot before this one. The line "Seen ... between ..." keeps its form: the
# relay reads the last sighting from it.
CLOCK_SET_BY = 1790294400  # 2026-09-25 00:00:00 UTC


def payload(entry, mode, system, scrub):
    # The table is read as the report is sent (system_block()), so a problem last seen in a boot before
    # this one goes out with this boot's readings beside its evidence. On 2026-12-21 a coprocessor seen
    # not ready went out after a restart with "ready 1" and an uptime of one minute in its table (#1403).
    # The boot's start as the table has it, with a minute's room: a report dated by the start of this
    # boot, as a reset's is, is of this boot.
    uptime = system.get('uptime')
    dump = entry['kind'] == 'kernel-panic'
    unset_last = not dump and entry['last_seen'] < CLOCK_SET_BY
    unset_first = not dump and entry['first_seen'] < CLOCK_SET_BY
    later = uptime is not None and not unset_last and entry['last_seen'] < int(time.time()) - uptime - 60
    unset = ("by the appliance's clock before it was set, and not when the problem was seen: %s earlier "
             "than 2026-09-25, the day of os-xgs-npu's first code." % ('they are' if unset_last else 'it is'))
    body = '\n'.join([
        '### What happened', '', entry['summary'] or entry['title'], '',
        '### Evidence', '', '```text', '\n'.join(entry['evidence']) or '(none)', '```', '',
        '### The appliance', '', system_table(system), '',
    ] + (['The table is read as this report is sent, in a boot that started after the problem was last '
          'seen: its readings are of that boot, not of the one the evidence comes from.', ''] if later else []) + (
        ['The times below are ' + unset + ' They do not tell whether the table, read as this report is sent, is of '
         'the boot the evidence comes from or of a later one.', ''] if unset_last else
        ['The first time below is ' + unset, ''] if unset_first else []) + [
        'Seen %d time(s) between %s and %s. Sent %s by the problem reporter of os-xgs-npu.' % (
            entry['count'], iso(entry['first_seen']), iso(entry['last_seen']),
            'automatically' if mode == 'automatic' else 'by its owner'),
    ])
    return {
        'schema': SCHEMA,
        'owner': OWNER,
        'repo': entry['part'],
        'fingerprint': entry['id'],
        'kind': entry['kind'],
        'title': brief('[%s] %s' % (entry['kind'], entry['title']), 200),
        'body': scrub(body),
        'appliance': appliance_id(),
        'model': system.get('model', ''),
        'edition': system.get('edition'),
        'count': entry['count'],
        'mode': mode,
        'contact': settings()['email'] or None,
    }


def post(document):
    request = urllib.request.Request(
        relay_url(), data=json.dumps(document).encode('utf-8'), method='POST',
        headers={'Content-Type': 'application/json', 'User-Agent': 'os-xgs-npu-reporter/1'})
    try:
        with urllib.request.urlopen(request, timeout=20) as answer:
            return json.loads(answer.read().decode('utf-8') or '{}')
    except urllib.error.HTTPError as err:
        try:
            detail = json.loads(err.read().decode('utf-8') or '{}').get('message', '')
        except ValueError:
            detail = ''
        return {'status': 'failed', 'code': err.code, 'message': 'the relay answered %d %s' % (err.code, detail)}
    except (urllib.error.URLError, OSError, ValueError) as err:
        return {'status': 'failed', 'message': 'the relay could not be reached: %s' % err}


# The relay's answer to a report it does not take as it stands: one of its checks of the report itself
# (relay/worker.js, validate()) - a repository it does not file in, a contact address it does not
# accept - made before any of its allowances is looked at. Sent again, the same report is refused again.
REFUSED = 400


def send(entry, mode, system, scrub, budget):
    first = entry['sent_count'] == 0
    key = 'new' if first else 'updates'
    if budget[key] <= 0:
        entry['error'] = 'the day\'s allowance of reports is used up; it goes tomorrow'
        store(entry)
        return False
    answer = post(payload(entry, mode, system, scrub))
    entry.pop('refused', None)
    if answer.get('code') == REFUSED:
        # Kept here, with why, spending nothing, and left to the owner's Send (due()). Until 2026-11-06
        # a refusal spent one of the day's five new reports and was sent again at the next look, so one
        # report the relay refused used up every day's five within half an hour: the reports of the
        # five plugins it did not file for yet (#794) held back every other new report.
        entry['status'] = 'failed'
        entry['refused'] = int(time.time())
        entry['error'] = ('%s: it is kept here, and sent again only when Send is pressed'
                          % answer.get('message', 'the relay refused it'))[:300]
        store(entry)
        return False
    budget[key] -= 1
    if answer.get('status') == 'ok':
        entry['status'] = 'sent'
        # The issue's address is kept only as an https address, which is what the relay gives
        # (relay/worker.js): XGS: Problem Reports makes it a link. Until 2026-11-06 any answer was
        # kept as it came, javascript: as well (the review's G6).
        # An issue in the private repository has no address, and the relay says why.
        url = answer.get('url')
        entry['issue'] = {'number': answer.get('issue'),
                          'url': url if isinstance(url, str) and url.startswith('https://') else None,
                          'private': answer.get('private') is True}
        entry['sent_at'] = int(time.time())
        entry['sent_count'] = entry['count']
        entry['error'] = ''
    else:
        entry['status'] = 'failed'
        entry['error'] = str(answer.get('message', 'the relay did not accept it'))[:300]
    store(entry)
    return entry['status'] == 'sent'


def allowance():
    record = load('sends.json', {})
    if record.get('day') != today():
        record = {'day': today(), 'new': NEW_PER_DAY, 'updates': UPDATES_PER_DAY}
    return record


def due(entry):
    """Automatic sending: a new report at once, a repeat at most once a day, a failure again - not
    one the relay refused, which would be refused again (send())."""
    if entry.get('refused'):
        return False
    if entry['status'] in ('new', 'failed') and entry['sent_count'] == 0:
        return True
    if entry['status'] in ('sent', 'failed', 'new') and entry['count'] > entry['sent_count']:
        return time.time() - entry['sent_at'] >= RESEND_AFTER
    return False


def summary(found, mode):
    """What the header's status needs, in one small file it can read on every page."""
    save('summary.json', {
        'mode': mode,
        'notice_seen': os.path.exists(os.path.join(STATE, 'notice-seen')),
        # not one the relay refused: the header says these are tried again, or wait for their Send
        'waiting': len([e for e in found.values() if e['status'] in ('new', 'failed') and not e.get('refused')]),
        'last_problem': max([e['last_seen'] for e in found.values() if e['status'] != 'dismissed'] or [0]),
        'sent_today': len([e for e in found.values()
                           if e['sent_at'] and time.time() - e['sent_at'] < 86400]),
    })


# ----------------------------------------------------------------------------------- the commands

def collect(at_boot=False):
    config = settings()
    handle = lock()
    try:
        AFTER_QUEUE.clear()		# a look that failed before its queue was saved marks nothing
        found = entries()
        if at_boot:
            resets = from_reset()		# kept up to date even with reporting off
        else:
            resets = []
        runs = firmware_runs()		# and with reporting off too: when a run ended is read at the first look after it
        if config['mode'] == 'off':
            summary(found, config['mode'])
            return {'status': 'ok', 'mode': 'off', 'found': 0, 'sent': 0}
        scrub = Scrubber()
        parts = parts_present()
        cursor = load('cursor.json', None)
        first_run = cursor is None
        cursor = cursor or {}
        crashes = load('crashes.json', [])
        problems = resets + from_logs(parts, cursor, first_run, runs) + from_php(parts, cursor, first_run)
        problems += from_update(cursor) + from_fanctl(parts) + from_driver() + from_untested_model() + from_module() + from_crash(crashes)
        problems += from_ports()
        problems += from_driver_back()
        save('cursor.json', cursor)
        save('crashes.json', crashes[-50:])
        # What held at the last look, to tell a condition that still holds from one that came back
        # (remember()); None before the first look that kept it.
        held = load('conditions.json', None)
        if not isinstance(held, dict):
            held = None
        holding = {}
        for problem in problems:
            entry = remember(found, scrub, problem, held)
            if problem.get('condition') is not None:
                holding[entry['id']] = problem['condition']
        queue_saved()		# each report is in the queue (remember()): what marks it as made can be kept
        save('conditions.json', holding)
        drop_first_installs(found)
        prune(found, holding)
        sent = 0
        # XGS_REPORT_NO_SEND: find and queue, send nothing - for trying it on an appliance by hand, and
        # fastpath.py's before a recovery or a restart, when every frame would go through the fast path
        # that has stopped.
        if config['mode'] == 'automatic' and not os.environ.get('XGS_REPORT_NO_SEND'):
            waiting = [e for e in found.values() if due(e)]
            if waiting:
                system = system_block()
                budget = allowance()
                for entry in sorted(waiting, key=lambda e: e['first_seen']):
                    sent += 1 if send(entry, config['mode'], system, scrub, budget) else 0
                save('sends.json', budget)
        summary(found, config['mode'])
        return {'status': 'ok', 'mode': config['mode'], 'found': len(problems), 'sent': sent}
    finally:
        handle.close()


def listing():
    found = entries()
    rows = []
    for entry in sorted(found.values(), key=lambda e: e['last_seen'], reverse=True):
        rows.append({
            'id': entry['id'], 'part': entry['part'], 'kind': entry['kind'], 'title': entry['title'],
            'count': entry['count'], 'first_seen': iso(entry['first_seen']),
            'last_seen': iso(entry['last_seen']), 'status': entry['status'],
            'issue': (entry.get('issue') or {}).get('number') or '',
            'url': (entry.get('issue') or {}).get('url') or '', 'error': entry.get('error', ''),
            'private': bool((entry.get('issue') or {}).get('private')),
            'repeat': entry['status'] == 'sent' and entry['count'] > entry['sent_count'],
            'refused': bool(entry.get('refused')),
        })
    config = settings()
    return {'status': 'ok', 'mode': config['mode'], 'rows': rows, 'edition': edition(),
            'notice_seen': os.path.exists(os.path.join(STATE, 'notice-seen')), 'relay': relay_url()}


def one(ident):
    if not re.match(r'^[0-9a-f]{16}$', ident or ''):
        return None
    return entries().get(ident)


def main(argv):
    command = argv[1] if len(argv) > 1 else ''
    if command == 'collect':
        out = collect()
    elif command == 'boot':
        out = collect(at_boot=True)
    elif command == 'list':
        out = listing()
    elif command == 'system':
        out = system_block()
    elif command == 'acknowledge':
        os.makedirs(STATE, exist_ok=True)
        with open(os.path.join(STATE, 'notice-seen'), 'w', encoding='utf-8') as handle:
            handle.write('%d\n' % int(time.time()))
        summary(entries(), settings()['mode'])
        out = {'status': 'ok'}
    elif command in ('show', 'send', 'dismiss'):
        entry = one(argv[2] if len(argv) > 2 else '')
        if entry is None:
            out = {'status': 'failed', 'message': 'no such report'}
        elif command == 'show':
            mode = settings()['mode']
            out = {'status': 'ok', 'relay': relay_url(),
                   'payload': payload(entry, 'automatic' if mode == 'automatic' else 'manual',
                                      system_block(), Scrubber())}
        elif command == 'dismiss':
            handle = lock()
            try:
                entry['status'] = 'dismissed'
                store(entry)
                summary(entries(), settings()['mode'])
            finally:
                handle.close()
            out = {'status': 'ok'}
        elif entry['status'] == 'sent' and entry['count'] <= entry['sent_count']:
            out = {'status': 'ok', 'issue': entry.get('issue'),
                   'message': 'already sent, and nothing new has happened since'}
        else:
            handle = lock()
            try:
                budget = allowance()
                budget['new'] = max(budget['new'], 1)		# the owner's own Send is never refused
                budget['updates'] = max(budget['updates'], 1)
                ok = send(entry, 'manual', system_block(), Scrubber(), budget)
                save('sends.json', budget)
                summary(entries(), settings()['mode'])
            finally:
                handle.close()
            out = {'status': 'ok' if ok else 'failed', 'issue': entry.get('issue'),
                   'message': entry.get('error', '')}
    elif command == 'manual':
        try:
            request = json.loads(base64.b64decode(argv[2] if len(argv) > 2 else '').decode('utf-8'))
        except (ValueError, UnicodeDecodeError):
            request = {}
        title = brief(' '.join(str(request.get('title', '')).split()), 150)
        description = str(request.get('description', ''))[:4000]
        part = request.get('part') if request.get('part') in [p['name'] for p in PARTS] else 'os-xgs-npu'
        if not title or not description:
            out = {'status': 'failed', 'message': 'a title and a description are needed'}
        else:
            handle = lock()
            try:
                found = entries()
                # A report written by hand is its owner's own (issue 975). Its signature used to
                # carry the time to keep it apart, but normalise() turns every number into '#', so
                # two reports with one title were one: the second's text was dropped here, or, from
                # another appliance, filed under the first owner's issue. The key is taken as it
                # is: this appliance, the title and the text. The same report sent again from here
                # is counted on the first; any other report is a report of its own.
                key = hashlib.sha256(('%s|%s|%s' % (appliance_id(), title, description))
                                     .encode('utf-8')).hexdigest()[:16]
                problem = {'part': part, 'kind': 'manual', 'title': title,
                           'summary': description, 'evidence': [],
                           'signature': 'manual %s' % title, 'key': key}
                entry = remember(found, Scrubber(), problem)
                summary(found, settings()['mode'])
            finally:
                handle.close()
            out = {'status': 'ok', 'id': entry['id']}
    else:
        sys.stderr.write(__doc__)
        sys.stderr.write('reporter.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)\n')
        return 2
    json.dump(out, sys.stdout, indent=1)
    sys.stdout.write('\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
