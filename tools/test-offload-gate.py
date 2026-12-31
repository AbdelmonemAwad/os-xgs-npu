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
"""The XGS 136's offload gate after its coprocessor is reset under the running host - taken up again
in place by scripts/xgs/recover.sh, or by contrib/npuep/reload.sh (the review of 2026-11-06, A6). The
coprocessor forgets the gate at each of its boots, and until then:

  - the gate's write after the reset, the boot hook's settings (early/07-npuep settings), waited the
    boot's twenty seconds for the rpc channel, and no start hook came after it to write the gate
    again: a later channel left offloading off with the setting on. The driver itself gives its
    channel 120 seconds from its attach;
  - the word offload.sh kept from before the reset still read as this boot's to status.py: the page
    said the gate was on while the coprocessor had it off.

And with a coprocessor that comes up late (#1432, #1434): the driver goes on waiting for its channel past
its 120 seconds, within its bring-up window, while the coprocessor shows it is still coming up, so the
gate's waits - the boot hook's after a reset and the start hook's, start/07-npuep-gate - go on past
theirs while its interface table says "not yet", for its window at most, and end at their own once it
has given up. And once kldload has returned with no datapath, the boot hook does not wait for ports no
one will make.

On both families, what becomes of the connections in hardware as the gate is shut: the driver is told to
let go of them, once the coprocessor has accepted the word and not before. One that kept its entry stood
still once the gate was open again (measured 2026-12-27, class GateShut).

And the boot hook's own word of a network agent that has not answered: no front port is up then, which the
boot's record did not say (#1503).

Each script runs as a copy whose paths point at stand-ins - the driver's sysctls, ifconfig, pciconf,
the loader, the reset bridge - under /bin/sh, so on Linux. sleep is a stand-in that does not sleep,
so a second of the scripts' is one read of the channel here. What the page would show is status.py's
own reader's answer. Nothing here comes from an appliance.

    python3 tools/test-offload-gate.py

Regression tests for: #1231, #1450, #1452, #1511, #1537
"""
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EARLY = os.path.join(ROOT, 'src', 'etc', 'rc.syshook.d', 'early', '07-npuep')
OFFLOAD = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs', 'offload.sh')
RECOVER = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs', 'recover.sh')
RELOAD = os.path.join(ROOT, 'contrib', 'npuep', 'reload.sh')
START_GATE = os.path.join(ROOT, 'src', 'etc', 'rc.syshook.d', 'start', '07-npuep-gate')
STATUS = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs', 'status.py')
POSIX = os.path.exists('/bin/sh') and sys.platform != 'win32'
BEFORE = '0123456789abcdef'	# the token of the coprocessor's boot before the reset
NEVER = 1000			# a channel that does not open while anything here waits


@unittest.skipUnless(POSIX, 'the scripts run under /bin/sh')
class Appliance(unittest.TestCase):
    """A made-up XGS 136 in a temporary directory, its coprocessor having accepted fw_cfg 0x3 - the gate
    on, Cut in hardware off - before the reset, kept as offload.sh keeps it with that boot's token. The
    settings page now says the gate on and Cut in hardware on: 0x7 is what a write after the reset
    gives it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.dir = self.tmp.name
        self.bin = os.path.join(d, 'bin')
        os.makedirs(self.bin)
        os.makedirs(os.path.join(d, 'scripts', 'xgs'))
        self.token = os.path.join(d, 'xgs-npuep-boot')
        self.state = os.path.join(d, 'offload-fw_cfg')
        self.write('xgs-npuep-boot', BEFORE)
        self.write('offload-fw_cfg', BEFORE + ' 3')
        self.write('polls', '0')
        self.channel_opens_after(0)
        self.write('pulse', '0')
        self.write('macs', '14')
        self.write('config-space', '708011ab')
        for name in ('calls', 'logged', 'commands'):
            self.write(name, None)

        # The driver's sysctls: the rpc channel's state says "not open" for open-after reads, then
        # "open"; a command written by hand is answered rc 0, as the driver words it.
        self.script(os.path.join(self.bin, 'sysctl'), r'''D="%s"
if [ "$1" = -n ]; then
	case $2 in
	dev.npuep.0.rpc_channel.state)
		n=$(($(cat "$D/polls") + 1))
		echo $n > "$D/polls"
		if [ $n -gt "$(cat "$D/open-after")" ]; then word=open; else word='not open'; fi
		printf '%%s  magic 0x00000000  revision 351  hi_rings 1  reconfig_done 1\n' "$word"
		printf '  low ring:  posted 0 done 0 (this driver has posted 0)\n' ;;
	dev.npuep.0.rpc_channel.command) cat "$D/answer" 2>/dev/null || echo 'nothing sent yet' ;;
	dev.npuep.0.nwa.macs_from_agent) cat "$D/macs" ;;
	dev.npuep.0.nwa.ready) cat "$D/ready" 2> /dev/null || echo 1 ;;
	dev.npuep.0.gone) echo 1 ;;
	dev.npuep.0.heartbeat.state) echo alive ;;
	dev.npuep.0.ipsec.interposed|dev.npuep.0.ipsec.accepted_encrypt|dev.npuep.0.iftable|\
	dev.npuep.0.boot_wait|dev.npuep.0.giu.ready_ms|dev.npuep.0.nwa.silent)
		f="$D/${2##*.}"; [ -f "$f" ] || exit 1; cat "$f" ;;
	*) exit 1 ;;
	esac
	exit 0
fi
for a; do
	case $a in
	dev.npuep.0.rpc_channel.command=*)
		echo "${a#*=}" >> "$D/commands"
		echo 'command 2, 4 payload bytes -> answered, rc 0, 0 bytes back:' > "$D/answer" ;;
	esac
done
exit 0''' % d)
        self.script(os.path.join(self.bin, 'ifconfig'),
                    "case $1 in\nnpup1) [ ! -f \"%s\" ] ;;\nmvmgmt0) exit 0 ;;\n-l) echo 'npup1 npup2 mvmgmt0' ;;\n"
                    "-g) ;;\n*) exit 1 ;;\nesac" % os.path.join(d, 'no-ports'))
        self.script(os.path.join(self.bin, 'pciconf'),
                    "case $1 in\n-l) printf 'npuep0@pci0:1:0:0:\\tclass=0x020000 card=0x00000000 "
                    "chip=0x708011ab rev=0x00 hdr=0x00\\n' ;;\n-r) cat \"%s\" ;;\nesac"
                    % os.path.join(d, 'config-space'))
        self.script(os.path.join(self.bin, 'logger'),
                    'for m in "$@"; do :; done\necho "$m" >> "%s"' % os.path.join(d, 'logged'))
        self.script(os.path.join(self.bin, 'sleep'), 'exit 0')
        self.script(os.path.join(self.bin, 'php'), 'echo 0')
        self.script(os.path.join(self.bin, 'config'), 'echo 1')	# offload.sh's reader: the gate on
        self.script(os.path.join(self.bin, 'uname'), 'echo "FreeBSD 15.0 a made-up kernel"')
        self.script(os.path.join(d, 'scripts', 'xgs', 'board.sh'), "echo '201 armada'")
        # the reset bridge, mcp2210.py run by python3: its answer is the pulse file's
        self.stub('python3', 'exit $(cat "%s")' % os.path.join(d, 'pulse'))
        # the driver loaded, until kldunload unloads it and kldload loads it again - as kldstat -m reads it
        # (reload.sh asks after its unload, and resets nothing under a driver still loaded)
        unloaded = os.path.join(d, 'unloaded')
        self.stub('kldstat', 'case "$*" in *npuep.ko.prev*) exit 1 ;; *pci/npuep*) [ ! -f "%s" ] ;; esac'
                  % unloaded)
        self.stub('kldstat-none', 'exit 1')
        for name in ('configctl', 'daemon', 'dmesg', 'kenv'):
            self.stub(name)
        self.stub('kldunload', 'touch "%s"' % unloaded)
        self.stub('kldload', 'rm -f "%s"' % unloaded)
        self.stub('rc.reload_all', where=d)
        self.env = dict(os.environ, PATH=self.bin + os.pathsep + '/usr/bin:/bin', XGS_RECOVER_LOCKED='1',
                        STATE=self.state, BOOT_TOKEN=self.token, CONFIG_READER=os.path.join(self.bin, 'config'),
                        XGS_CUT_HW='1', XGS_COPIES='0')

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        with open(os.path.join(self.dir, name), 'w', encoding='utf-8', newline='\n') as f:
            if text is not None:
                f.write(text + '\n')

    def read(self, name):
        with open(os.path.join(self.dir, name), encoding='utf-8') as f:
            return f.read().strip()

    def lines(self, name):
        return self.read(name).splitlines()

    def channel_opens_after(self, reads):
        self.write('open-after', str(reads))

    def script(self, path, body):
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write('#!/bin/sh\n%s\n' % body)
        os.chmod(path, 0o755)
        return path

    def stub(self, name, body='exit 0', where=None):
        """A command that writes down each call, with the token as it reads at that moment."""
        return self.script(os.path.join(where or self.bin, name),
                           'echo "%s $* [$(cat "%s" 2>/dev/null)]" >> "%s"\n%s'
                           % (name, self.token, os.path.join(self.dir, 'calls'), body))

    def token_at(self, name):
        """The token as it read when name was first called, or None if it was not."""
        for line in self.lines('calls'):
            if line.split(' ', 1)[0] == name:
                return re.search(r'\[([^\]]*)\]$', line).group(1)
        return None

    def copy(self, src, name, stands, optional=()):
        """src with each path in stands pointing at its stand-in; those in optional need not be there."""
        with open(src, encoding='utf-8') as f:
            text = f.read()
        for real, fake in stands:
            self.assertIn(real, text, 'nothing in %s to stand in for: %s' % (src, real))
            text = text.replace(real, fake)
        for real, fake in optional:
            text = text.replace(real, fake)
        return self.script(os.path.join(self.dir, name), text.split('\n', 1)[1])

    def offload(self):
        """offload.sh itself: the gate written by hand on the channel, its word kept with the token."""
        return self.copy(OFFLOAD, 'offload.sh', [('/sbin/sysctl', os.path.join(self.bin, 'sysctl')),
                                                 ('/usr/bin/logger', os.path.join(self.bin, 'logger'))])

    def early(self, offload):
        """The boot hook, early/07-npuep, writing the gate with offload."""
        d, b = self.dir, self.bin
        return self.copy(EARLY, '07-npuep', [
            ('/sbin/sysctl', os.path.join(b, 'sysctl')), ('/sbin/ifconfig', os.path.join(b, 'ifconfig')),
            ('/usr/bin/logger', os.path.join(b, 'logger')), ('/usr/local/bin/php', os.path.join(b, 'php')),
            ('/usr/bin/uname', os.path.join(b, 'uname')), ('/bin/kenv', os.path.join(b, 'kenv')),
            ('/usr/local/opnsense/scripts/xgs/offload.sh', offload),
            ('/usr/local/opnsense/scripts/xgs/flow_exclude.php', os.path.join(d, 'not-there.php')),
            ('/usr/local/opnsense/scripts/xgs/tunables-kenv.sh', os.path.join(d, 'not-there.sh')),
            ('/var/run/os-xgs-npu.oxips0', os.path.join(d, 'oxips0')),
            ('/var/db/os-xgs-npu', os.path.join(d, 'db'))])

    def run_sh(self, script, *args, **env):
        done = subprocess.run(['/bin/sh', script] + list(args), capture_output=True, text=True,
                              errors='replace', timeout=120, env=dict(self.env, **env))
        return done

    def shown(self):
        """What status.py's own reader makes of the word kept and the token: the word, or None."""
        spec = importlib.util.spec_from_file_location('xgs_status', STATUS)
        status = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(status)
        status.NPUEP_BOOT_TOKEN, status.NPUEP_FW_CFG_STATE = self.token, self.state
        return status.npuep_fw_cfg_written()


class GateShut(Appliance):
    """The connections in hardware, as offload.sh shuts the gate and opens it. The driver's sysctls are a
    stand-in of either family that writes down each write in its order, and answers the gate's word as the
    test says: accepted, refused, or not at all."""

    FAMILIES = {
        'armada': ('dev.npuep.0.rpc_channel.command=02 %02x 00 00 00', 'dev.npuep.0.flow.fw_rev_bump=1',
                   {'accepted': 'command 2, 4 payload bytes -> answered, rc 0, 0 bytes back:',
                    'refused': 'command 2, 4 payload bytes -> answered, rc 5, 0 bytes back:',
                    'silent': 'command 2, 4 payload bytes -> no answer'}),
        'octeontx': ('dev.octep.0.rpc.post=1', 'dev.octep.0.rpc.fw_rev_bump=1',
                     {'accepted': 'cmd 2 rc 0x0000 len 0', 'refused': 'cmd 2 rc 0x0005 len 0',
                      'silent': 'cmd 2 did not complete: error 60'}),
    }

    def shut(self, family, way, answer='accepted', word=7):
        """offload.sh <way> on an appliance of the family whose word is word: what it said, and the writes."""
        d = self.dir
        self.write('writes', None)
        self.write('answer-next', self.FAMILIES[family][2][answer])
        self.write('word', str(word))
        self.script(os.path.join(self.bin, 'sysctl'), r'''D="%s"
if [ "$1" = -n ]; then
	case "%s $2" in
	'armada dev.npuep.0.rpc_channel.state') echo 'open  magic 0x00000000  revision 351' ;;
	'armada dev.npuep.0.rpc_channel.command'|'octeontx dev.octep.0.rpc.last') cat "$D/answer-next" ;;
	'octeontx dev.octep.0.rpc.ready') echo 1 ;;
	'octeontx dev.octep.0.rpc.fw_cfg') cat "$D/word" ;;
	'octeontx dev.octep.0.rpc.allow_write') echo 0 ;;
	*) exit 1 ;;
	esac
	exit 0
fi
for a; do echo "$a" >> "$D/writes"; done
exit 0''' % (d, family))
        done = self.run_sh(self.offload(), way, OCTEP_RPC_LOCKED='1')
        return done.stdout, self.lines('writes')

    def test_shut_every_connection_is_let_go_of_after_the_word(self):
        for family, (command, let_go, _) in self.FAMILIES.items():
            with self.subTest(family=family):
                said, writes = self.shut(family, 'off')
                self.assertIn('"applied":true,"offload":0', said)
                self.assertEqual(writes.count(let_go), 1, writes)
                word = command % 6 if '%' in command else command
                self.assertLess(writes.index(word), writes.index(let_go), 'let go of before the gate was shut: a '
                                'connection made again in between would have kept its entry')

    def test_opened_none_is(self):
        for family, (_, let_go, _) in self.FAMILIES.items():
            for word in (2, 7):
                with self.subTest(family=family, word=word):
                    said, writes = self.shut(family, 'on', word=word)
                    self.assertIn('"applied":true,"offload":1', said)
                    self.assertNotIn(let_go, writes)

    def test_a_word_not_taken_leaves_them_where_they_are(self):
        for family, (_, let_go, _) in self.FAMILIES.items():
            for answer in ('refused', 'silent'):
                with self.subTest(family=family, answer=answer):
                    said, writes = self.shut(family, 'off', answer)
                    self.assertIn('"applied":false', said)
                    self.assertNotIn(let_go, writes, 'the gate is still open, and they are carried behind it')


class GateWait(Appliance):
    """early/07-npuep's wait for the rpc channel before it writes the gate, offload.sh a stand-in that
    says whether the channel was open when it was asked."""

    def setUp(self):
        super().setUp()
        self.answer = self.stub('offload', 'if [ "$(cat "%s")" -gt "$(cat "%s")" ]; then echo \'{"applied":true}\'; '
                                'else echo \'{"applied":false}\'; fi'
                                % (os.path.join(self.dir, 'polls'), os.path.join(self.dir, 'open-after')))

    def gate(self, *args, **env):
        done = self.run_sh(self.early(self.answer), *args, **env)
        self.assertEqual(done.returncode, 0, done.stderr)
        return [line for line in self.lines('logged') if line.startswith('offload gate after')]

    def test_after_a_reset_a_late_channel_is_waited_for(self):
        """Until 2026-11-06 the settings wrote the gate after twenty seconds, the channel still shut."""
        self.channel_opens_after(30)
        self.assertEqual(self.gate('settings'), ['offload gate after 30s: {"applied":true}'])

    def test_after_a_reset_the_wait_is_the_drivers_own(self):
        """The driver leaves its channel shut 120 seconds after its attach: no longer than that."""
        self.channel_opens_after(NEVER)
        self.assertEqual(self.gate('settings'), ['offload gate after 120s: {"applied":false}'])
        self.assertEqual(self.read('polls'), '120')

    def boot(self):
        """The boot hook at boot, the module loaded by it; the gate's lines it logged."""
        module = os.path.join(self.dir, 'npuep.ko')
        self.write('npuep.ko', '')
        self.write('npuep.ko.kernel', 'FreeBSD 15.0 a made-up kernel')
        return self.gate(MODULE=module, KLDSTAT=os.path.join(self.bin, 'kldstat-none'),
                         KLDLOAD=os.path.join(self.bin, 'kldload'))

    def test_at_boot_the_wait_stays_twenty_seconds(self):
        """The boot hook holds up the interfaces' configuration, and the start hook writes the gate again."""
        self.channel_opens_after(NEVER)
        self.assertEqual(self.boot(), ['offload gate after 20s: {"applied":false}'])
        self.assertEqual(self.read('polls'), '20')

    # #1432: a coprocessor that comes up late.
    STILL = 'not yet - nothing on the coprocessor has claimed the channel\'s window yet'
    GAVE_UP = 'the channel was not opened: nothing on the coprocessor claimed its window in 120 s (state 0x00000000)'

    def test_after_a_reset_a_channel_the_driver_still_waits_for_is_waited_for(self):
        """Until #1432 the gate was written after 120 seconds, while the driver still waited for its channel."""
        self.write('boot_wait', '360')
        self.write('iftable', self.STILL)
        self.channel_opens_after(200)
        self.assertEqual(self.gate('settings'), ['offload gate after 200s: {"applied":true}'])

    def test_after_a_reset_no_longer_than_the_drivers_window(self):
        self.write('boot_wait', '360')
        self.write('iftable', self.STILL)
        self.channel_opens_after(NEVER)
        self.assertEqual(self.gate('settings'), ['offload gate after 360s: {"applied":false}'])
        self.assertEqual(self.read('polls'), '360')

    def test_after_a_reset_a_driver_that_gave_up_ends_it_at_120_seconds(self):
        self.write('boot_wait', '360')
        self.write('iftable', self.GAVE_UP)
        self.channel_opens_after(NEVER)
        self.assertEqual(self.gate('settings'), ['offload gate after 120s: {"applied":false}'])

    def test_after_a_reset_a_window_below_120_seconds_is_120(self):
        self.write('boot_wait', '60')
        self.write('iftable', self.STILL)
        self.channel_opens_after(NEVER)
        self.assertEqual(self.gate('settings'), ['offload gate after 120s: {"applied":false}'])

    # The network agent's first answer: the boot waits thirty seconds for it, for the ports' own addresses.
    def agent(self, macs):
        self.write('macs', macs)
        self.boot()
        logged = self.lines('logged')
        return ([line for line in logged if line.startswith("the ports' own addresses")],
                [line for line in logged if line.startswith('no front port is up')])

    def test_an_agent_that_has_not_answered_is_told(self):
        said, warned = self.agent('-1')
        self.assertEqual(said, ["the ports' own addresses after 30s: -1 of 2 taken from the network agent"])
        self.assertEqual(warned, ['no front port is up: the network agent has not answered in 30s - they stay '
                                  'down until it does'])

    def test_an_agent_that_has_answered_is_not(self):
        for macs in ('14', '0'):
            with self.subTest(macs=macs):
                self.write('logged', None)
                said, warned = self.agent(macs)
                self.assertEqual(said, ["the ports' own addresses after 0s: %s of 2 taken from the network agent"
                                        % macs])
                self.assertEqual(warned, [])

    def test_nor_an_agent_whose_silence_the_driver_has_seen_meanwhile_is_passed_over(self):
        """Its wait for the addresses is over then, with none of them, as with an agent that gave none."""
        told = ['no front port is up: the network agent answers nothing - they stay down until it does']
        for ready, silent, warns in (('0', '1', told), ('1', '1', []), ('0', '0', []), ('0', None, [])):
            with self.subTest(ready=ready, silent=silent):
                self.write('logged', None)
                self.write('ready', ready)
                self.write('silent', silent)
                said, warned = self.agent('0')
                self.assertEqual(said, ["the ports' own addresses after 0s: 0 of 2 taken from the network agent"])
                self.assertEqual(warned, warns)

    def test_nor_a_driver_that_does_not_say(self):
        """An older one, without that sysctl."""
        said, warned = self.agent(None)
        self.assertEqual(said, ["the ports' own addresses after 30s: not asked of 2 taken from the network agent"])
        self.assertEqual(warned, [])

    def test_at_boot_a_driver_without_its_datapath_is_not_waited_for(self):
        """kldload returns once the attach is done: no datapath then, no port later. Until #1432 the hook
        waited 45 seconds for npup1 all the same."""
        self.write('no-ports', '')
        self.script(os.path.join(self.bin, 'sleep'), 'echo 1 >> "%s"' % os.path.join(self.dir, 'slept'))
        self.assertEqual(self.boot(), [])
        logged = self.lines('logged')
        self.assertIn("the driver's datapath did not come up in its attach - the front ports will not be "
                      "available this boot; carrying on so the firewall still boots - see the npuep messages "
                      "in dmesg for why", logged)
        self.assertFalse([line for line in logged if 'never appeared' in line], logged)
        self.assertFalse(os.path.exists(os.path.join(self.dir, 'slept')))

    def test_at_boot_ports_still_to_come_from_a_datapath_are_waited_for(self):
        self.write('no-ports', '')
        self.write('ready_ms', '287000')
        self.assertEqual(self.boot(), [])
        self.assertIn('waited 45s and npup1 never appeared; carrying on so the firewall still boots - see the '
                      'npuep messages in dmesg for why', self.lines('logged'))


class StartGate(Appliance):
    """start/07-npuep-gate: the gate written again once syslogd runs, waiting longer for the channel. The
    hook's first read of the channel's state - whether there is an ARMADA driver at all - is one of the
    polls, so a channel that opens on poll n + 1 is the loop's n - 1."""

    def setUp(self):
        super().setUp()
        self.answer = self.stub('offload', 'if [ "$(cat "%s")" -gt "$(cat "%s")" ]; then echo \'{"applied":true}\'; '
                                'else echo \'{"applied":false}\'; fi'
                                % (os.path.join(self.dir, 'polls'), os.path.join(self.dir, 'open-after')))

    def gate(self):
        hook = self.copy(START_GATE, '07-npuep-gate', [('/sbin/sysctl', os.path.join(self.bin, 'sysctl')),
                                                      ('/usr/bin/logger', os.path.join(self.bin, 'logger'))])
        done = self.run_sh(hook, OFFLOAD=self.answer)
        self.assertEqual(done.returncode, 0, done.stderr)
        return [line for line in self.lines('logged') if line.startswith('offload gate at start')]

    def test_a_late_channel_is_waited_for(self):
        self.channel_opens_after(31)
        self.assertEqual(self.gate(), ['offload gate at start, channel waited 30s: {"applied":true}'])

    def test_ninety_seconds_from_a_driver_without_a_window(self):
        self.channel_opens_after(NEVER)
        self.assertEqual(self.gate(), ['offload gate at start, channel waited 90s: {"applied":false}'])

    def late(self):
        """A coprocessor that came up late: the datapath up after 287 s, the driver still waiting."""
        self.write('boot_wait', '360')
        self.write('ready_ms', '287000')
        self.write('iftable', GateWait.STILL)

    def test_a_channel_the_driver_still_waits_for_is_waited_for(self):
        """Until #1432 the gate was written after 90 seconds, while the driver still waited for its channel."""
        self.late()
        self.channel_opens_after(201)
        self.assertEqual(self.gate(), ['offload gate at start, channel waited 200s: {"applied":true}'])

    def test_no_longer_than_the_drivers_window(self):
        self.late()
        self.channel_opens_after(NEVER)
        self.assertEqual(self.gate(), ['offload gate at start, channel waited 360s: {"applied":false}'])

    def test_with_no_datapath_the_boot_is_not_held_past_ninety_seconds(self):
        self.late()
        os.remove(os.path.join(self.dir, 'ready_ms'))
        self.channel_opens_after(NEVER)
        self.assertEqual(self.gate(), ['offload gate at start, channel waited 90s: {"applied":false}'])

    def test_a_driver_that_gave_up_ends_it_at_ninety_seconds(self):
        self.late()
        self.write('iftable', GateWait.GAVE_UP)
        self.channel_opens_after(NEVER)
        self.assertEqual(self.gate(), ['offload gate at start, channel waited 90s: {"applied":false}'])


class Recovery(Appliance):
    """scripts/xgs/recover.sh taking the XGS 136's coprocessor up again in place."""

    def recover(self, hook):
        d = self.dir
        # the installed module, with no stamp: recover.sh refuses before the reset when there is none to load
        # again (the release check's review of 0.1.0-alpha.15.1, K26)
        os.makedirs(os.path.join(d, 'modules'), exist_ok=True)
        self.write(os.path.join('modules', 'npuep.ko'), 'a module')
        script = self.copy(RECOVER, 'recover.sh', [
            ('PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin',
             'PATH=%s:/usr/bin:/bin' % self.bin),
            ('LIB=/usr/local/opnsense/scripts', 'LIB=%s' % os.path.join(d, 'scripts')),
            ('CON=/var/log/xgs/npu-console.log', 'CON=%s' % os.path.join(d, 'npu-console.log')),
            ('LOCK=/var/run/xgs-recover.lock', 'LOCK=%s' % os.path.join(d, 'recover.lock')),
            ('/var/db/os-xgs-npu/switch-jumbo.state', os.path.join(d, 'switch-jumbo.state')),
            ('/usr/local/etc/rc.syshook.d/early/07-npuep', hook),
            ('/usr/local/etc/rc.reload_all', os.path.join(d, 'rc.reload_all')),
            ('/boot/modules/', os.path.join(d, 'modules') + '/'),
            ('/usr/bin/uname', os.path.join(self.bin, 'uname'))],
            # the token's path is not asked for: a recover.sh without one is what these are against
            optional=[('/var/run/xgs-npuep-boot', self.token), ('/var/run/xgs-recover.lacked', os.path.join(d, 'recover.lacked'))])
        return self.run_sh(script)

    def test_the_gate_after_a_late_channel_is_what_is_shown(self):
        """The whole recovery, the boot hook and offload.sh themselves, the channel open thirty seconds
        after the ports: the gate written again, kept with the coprocessor's new boot, and shown."""
        self.channel_opens_after(30)
        done = self.recover(self.early(self.offload()))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        token = self.read('xgs-npuep-boot')
        self.assertRegex(token, '^[0-9a-f]{16}$')
        self.assertNotEqual(token, BEFORE)
        self.assertEqual(self.token_at('kldload'), token, 'made again before the driver was loaded again')
        self.assertEqual(self.lines('commands'), ['02 07 00 00 00'])
        self.assertEqual(self.shown(), 7)

    def test_the_token_is_sixteen_digits_where_od_pads_a_word_with_spaces(self):
        """#1440: FreeBSD's od pads a -tx8 word with spaces, and tr -d ' ' then takes a word whose first
        digit is 0 down to fifteen digits. A FreeBSD-style od stands in for it here, and the token must
        still be sixteen digits."""
        self.script(os.path.join(self.bin, 'od'), r'''case " $* " in
*" -tx8 "*) echo " 706050403020100" ;;
*) exec /usr/bin/od "$@" ;;
esac''')
        self.channel_opens_after(30)
        done = self.recover(self.early(self.offload()))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertRegex(self.read('xgs-npuep-boot'), '^[0-9a-f]{16}$')

    def test_a_channel_that_never_opens_shows_no_word(self):
        """The gate not written after the reset: the page shows none, not the one from before it."""
        self.channel_opens_after(NEVER)
        done = self.recover(self.early(self.offload()))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.lines('commands'), [])
        self.assertIn('gate not written: the rpc channel to the coprocessor is not open yet, so the gate '
                      'cannot be written', self.lines('logged'))
        self.assertIsNone(self.shown())

    def test_a_recovery_that_fails_after_the_reset_shows_no_word(self):
        self.write('config-space', 'ffffffff')
        done = self.recover(self.early(self.offload()))
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('never answered its config space', done.stdout)
        self.assertIsNone(self.shown())

    def test_a_driver_without_its_datapath_is_not_waited_for(self):
        """#1432: the load is over when kldload returns; with no datapath in it no port comes later."""
        self.write('no-ports', '')
        done = self.recover(self.early(self.offload()))
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("the ports did not come back: the driver's datapath did not come up in its attach",
                      done.stdout)
        self.assertNotIn('in 150 s', done.stdout)

    def test_a_reset_refused_keeps_the_word(self):
        """Nothing was reset (#1050): the coprocessor still holds what it accepted."""
        self.write('pulse', '2')
        done = self.recover(self.early(self.offload()))
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('not reset', done.stdout)
        self.assertEqual(self.read('xgs-npuep-boot'), BEFORE)
        self.assertEqual(self.shown(), 3)


class Reload(Appliance):
    """contrib/npuep/reload.sh: the module unloaded, the coprocessor reset, the module loaded again."""

    def reload(self):
        """A copy of reload.sh in the test's directory, its installed module there too, under boot/."""
        d = self.dir
        os.makedirs(os.path.join(d, 'boot'), exist_ok=True)
        return self.copy(RELOAD, 'reload.sh', [
            ('/usr/local/opnsense/scripts/npuctl', os.path.join(d, 'scripts', 'npuctl')),
            ('/usr/local/etc/rc.syshook.d/early/07-npuep', self.early(self.offload())),
            ('/usr/local/bin/php', os.path.join(self.bin, 'php')),
            ('/usr/local/opnsense/scripts/xgs', os.path.join(d, 'scripts', 'xgs')),
            ('/boot/modules/npuep.ko', os.path.join(d, 'boot', 'npuep.ko')),
            ('/usr/bin/uname', os.path.join(self.bin, 'uname'))])

    def loaded(self):
        """What kldload was given, each call."""
        return [line.split()[1] for line in self.lines('calls') if line.startswith('kldload ')]

    def test_the_gate_after_a_late_channel_is_what_is_shown(self):
        self.channel_opens_after(30)
        script = self.reload()
        self.write('npuep.ko', '')		# beside the script, as in a build directory
        done = self.run_sh(script)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        token = self.read('xgs-npuep-boot')
        self.assertNotEqual(token, BEFORE)
        self.assertEqual(self.token_at('kldload'), token, 'made again before the module was loaded again')
        self.assertEqual(self.lines('commands'), ['02 07 00 00 00'])
        self.assertEqual(self.shown(), 7)
        self.assertEqual(self.loaded(), [os.path.join(self.dir, 'npuep.ko')])

    def test_a_driver_without_its_datapath_is_not_waited_for(self):
        """#1432, as for recover.sh."""
        self.write('no-ports', '')
        script = self.reload()
        self.write('npuep.ko', '')
        done = self.run_sh(script)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("the ports did not come back: the driver's datapath did not come up in its attach;",
                      done.stdout)
        self.assertNotIn('in 60 s', done.stdout)

    def test_with_no_module_to_load_again_nothing_is_unloaded_or_reset(self):
        """#1072, A15 (2026-11-06): run from the plugin's source tree, as verify.sh told an owner to, it
        unloaded the driver and reset the coprocessor, found no module beside it, and left the XGS 136
        without its front ports until a restart."""
        script = self.reload()
        done = self.run_sh(script)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('nothing is unloaded and the coprocessor is not reset', done.stdout)
        called = [line.split(' ', 1)[0] for line in self.lines('calls')] if os.path.exists(
            os.path.join(self.dir, 'calls')) else []
        self.assertNotIn('kldunload', called)
        self.assertNotIn('python3', called, 'the reset asked for')

    def test_from_the_source_tree_the_installed_module_is_loaded_again(self):
        script = self.reload()
        self.write('boot/npuep.ko', '')
        self.write('boot/npuep.ko.kernel', 'FreeBSD 15.0 a made-up kernel')
        done = self.run_sh(script)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.loaded(), [os.path.join(self.dir, 'boot', 'npuep.ko')])

    def test_the_installed_prev_where_it_is_the_one_for_this_kernel(self):
        """As the boot hook chooses: npuep.ko built for another kernel, npuep.ko.prev for this one."""
        script = self.reload()
        self.write('boot/npuep.ko', '')
        self.write('boot/npuep.ko.kernel', 'FreeBSD 15.1 the kernel an update brought')
        self.write('boot/npuep.ko.prev', '')
        self.write('boot/npuep.ko.prev.kernel', 'FreeBSD 15.0 a made-up kernel')
        done = self.run_sh(script)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.loaded(), [os.path.join(self.dir, 'boot', 'npuep.ko.prev')])

    def test_an_installed_npuep_ko_with_no_stamp_is_loaded_not_prev(self):
        """As the boot hook loads it: an npuep.ko with no stamp - copied in by hand - is npuep.ko, whatever
        .prev is built for (the release check's review of 0.1.0-alpha.15.1)."""
        script = self.reload()
        self.write('boot/npuep.ko', '')
        self.write('boot/npuep.ko.prev', '')
        self.write('boot/npuep.ko.prev.kernel', 'FreeBSD 15.0 a made-up kernel')
        done = self.run_sh(script)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.loaded(), [os.path.join(self.dir, 'boot', 'npuep.ko')])

    # The release check's review, 2026-11-07: a module stamped for another kernel is refused before anything
    # is unloaded, as 07-npuep refuses it at boot; and no reset under a driver still loaded after the unload.
    def called(self):
        return [line.split(' ', 1)[0] for line in self.lines('calls')] if os.path.exists(
            os.path.join(self.dir, 'calls')) else []

    def test_a_module_stamped_for_another_kernel_is_refused_before_the_unload(self):
        script = self.reload()
        self.write('npuep.ko', '')
        self.write('npuep.ko.kernel', 'FreeBSD 15.1 the kernel an update brought')
        done = self.run_sh(script)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('is built for another kernel (FreeBSD 15.1 the kernel an update brought): nothing is '
                      'unloaded and the coprocessor is not reset', done.stdout)
        self.assertNotIn('kldunload', self.called())
        self.assertNotIn('python3', self.called(), 'the reset asked for')

    def test_force_loads_a_module_stamped_for_another_kernel(self):
        script = self.reload()
        self.write('npuep.ko', '')
        self.write('npuep.ko.kernel', 'FreeBSD 15.1 the kernel an update brought')
        self.env['FORCE'] = '1'
        done = self.run_sh(script)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.loaded(), [os.path.join(self.dir, 'npuep.ko')])

    def test_a_driver_still_loaded_after_the_unload_gets_no_reset(self):
        self.stub('kldunload', 'exit 0')		# it says it unloaded; kldstat still finds the driver
        script = self.reload()
        self.write('npuep.ko', '')
        done = self.run_sh(script)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('the driver is still loaded (kldstat -m pci/npuep): the coprocessor is not reset',
                      done.stdout + done.stderr)
        self.assertEqual(self.asked_of_the_bridge(), ['can-pulse'])
        self.assertEqual(self.loaded(), [])

    def asked_of_the_bridge(self):
        return [line.split()[2] for line in self.lines('calls') if line.startswith('python3 ')]

    def test_where_the_coprocessor_would_not_be_reset_nothing_is_unloaded(self):
        """Boards 200 and 224 (#1050), and an appliance without the bridge: a driver loaded again onto a
        coprocessor that was not reset brings no front port back."""
        for answer in ('2', '1'):
            with self.subTest(answer=answer):
                self.write('calls', None)
                self.write('pulse', answer)
                script = self.reload()
                self.write('npuep.ko', '')
                done = self.run_sh(script)
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertIn('Nothing is unloaded: restart the appliance instead.', done.stderr)
                self.assertEqual(self.asked_of_the_bridge(), ['can-pulse'])
                self.assertNotIn('kldunload', self.called())
                self.assertEqual((self.loaded(), self.read('xgs-npuep-boot')), ([], BEFORE))

    # #1230: once an IPsec association's transform points into the driver, it stays loaded until the
    # appliance restarts, and reload.sh asks before anything is taken down - from the driver's
    # ipsec.interposed, or from ipsec.accepted_encrypt when the loaded driver predates that node.
    def refused_whole(self, done):
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("an outbound IPsec association has been given the driver's ESP transform since it loaded: "
                      "it stays loaded until the appliance restarts", done.stdout + done.stderr)
        self.assertNotIn('kldunload', self.called())
        self.assertNotIn('python3', self.called(), 'the reset asked for')
        self.assertEqual(self.loaded(), [])
        self.assertEqual(self.read('xgs-npuep-boot'), BEFORE)

    def test_a_driver_an_association_points_into_is_not_unloaded(self):
        script = self.reload()
        self.write('npuep.ko', '')
        self.write('interposed', '1')
        self.refused_whole(self.run_sh(script))

    def test_a_driver_from_before_the_node_that_took_an_association_is_not_unloaded(self):
        script = self.reload()
        self.write('npuep.ko', '')
        self.write('accepted_encrypt', '2')
        self.refused_whole(self.run_sh(script))

    def test_force_does_not_unload_a_driver_an_association_points_into(self):
        script = self.reload()
        self.write('npuep.ko', '')
        self.write('npuep.ko.kernel', 'FreeBSD 15.1 the kernel an update brought')
        self.write('interposed', '1')
        self.env['FORCE'] = '1'
        self.refused_whole(self.run_sh(script))

    def test_a_driver_nothing_points_into_is_loaded_again(self):
        script = self.reload()
        self.write('npuep.ko', '')
        self.write('interposed', '0')
        self.write('accepted_encrypt', '2')	# not asked: the node answers
        done = self.run_sh(script)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.loaded(), [os.path.join(self.dir, 'npuep.ko')])


if __name__ == '__main__':
    sys.exit(0 if unittest.main(exit=False).result.wasSuccessful() else 1)
