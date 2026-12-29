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
"""scripts/xgs/switch-jumbo.sh away from the appliance, over a management link that is a stand-in: the
switch's ten Port Control 2 registers are a file, and contrib/mvsw's answers come from it - a value, or
one of the tool's own error lines ("switch command register stayed busy"). What is written, what is
logged and what the Ports page's state file says. Until 2026-11-06 two error lines for a port were its
majority, and the shell stopped on the word: nothing logged, and the state left at an earlier boot's
"confirmed". On the XGS 87 to 138, whose network agent sets the limit, that nothing is asked of the
switch at all, before the agent is there least of all (#1240). And --tool, which switch.sh and
switch_qos.py call: the tool put there and nothing else, and whether it takes turns on the bus (#1504).
In a copy of the script whose paths point at the stand-ins; /bin/sh, so on Linux.

    python3 tools/test-switch-jumbo.py

Regression tests for: #1536
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'switch-jumbo.sh')
MD5 = '0123456789abcdef0123456789abcdef'
EARLIER = '2026-11-01 08:00 UTC ports 1-10 at 10,240 bytes, confirmed'

# The coprocessor's end of the link: `mgmt-link.sh ssh <command>`, answered from the registers' file.
LINK = r'''
import json, os, re, sys
path = os.environ['FAKE_SWITCH']
with open(path) as f:
    st = json.load(f)
cmd = sys.argv[2] if len(sys.argv) > 2 else ''
st['calls'].append(cmd)
if 'md5sum' in cmd:
    if st['md5']:
        print('%s  /persistent/os-xgs-npu/mvsw' % st['md5'])
elif 'cat > ' in cmd:
    st['shipped'].append(sys.stdin.read())
    st['md5'] = st['arrives']
elif cmd.endswith(' turns'):
    print(st['turns'])
elif 'for p in' in cmd:
    for p in range(1, 11):
        for i in range(3):
            print(p, st['errors'].get(str(p)) or st['regs'][str(p)])
else:
    for port, value in re.findall(r' write (\d+) 8 (0x[0-9a-f]+);', cmd):
        st['writes'].append([int(port), value])
        if str(port) not in st['refuse']:
            st['regs'][port] = value
with open(path, 'w') as f:
    json.dump(st, f)
'''


class SwitchJumbo(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.log = os.path.join(self.dir, 'log')
        self.state = os.path.join(self.dir, 'switch-jumbo.state')
        open(self.log, 'w').close()

    def tearDown(self):
        self.tmp.cleanup()

    def file(self, rel, body, mode=0o755):
        path = os.path.join(self.dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', newline='\n') as f:
            f.write(body)
        os.chmod(path, mode)
        return path

    BOARD = '300 octeontx'
    LINK_ANSWERS = True
    # sysctl's answers: a name, the sleep of the script's from which on it is there, and its value - and
    # further pairs of the two for a value that changes
    SYSCTL = {}

    def slept(self):
        """How often the script slept."""
        try:
            with open(os.path.join(self.dir, 'slept')) as f:
                return len(f.readlines())
        except FileNotFoundError:
            return 0

    # the tool on the coprocessor when a run begins, what it is once it has been sent, and what it says of turns
    THERE, ARRIVES = MD5, MD5
    TURNS = "turns with the coprocessor's own programs: bus yes, PHYs yes, counters yes"

    def run_script(self, regs, errors=None, refuse=(), check=False, tool=False):
        switch = os.path.join(self.dir, 'switch.json')
        with open(switch, 'w') as f:
            json.dump({'regs': {str(p): v for p, v in regs.items()}, 'errors': errors or {}, 'md5': self.THERE,
                       'arrives': self.ARRIVES, 'turns': self.TURNS, 'shipped': [],
                       'refuse': [str(p) for p in refuse], 'calls': [], 'writes': []}, f)
        link = self.file('link.py', LINK, 0o644)
        self.file('lib/xgs/board.sh', '#!/bin/sh\necho "%s"\n' % self.BOARD)
        self.file('lib/xgs/console-dev.sh', '#!/bin/sh\necho /dev/cuau2\n')
        self.file('lib/npuctl/mgmt-link.sh', '#!/bin/sh\n[ "$2" = true ] && exit %d\nexec "%s" "%s" "$@"\n'
                  % (0 if self.LINK_ANSWERS else 1, sys.executable, link))
        for name, steps in self.SYSCTL.items():
            self.file('sys/' + name, ''.join('%d %s\n' % step for step in zip(steps[::2], steps[1::2])), 0o644)
        sysctl = self.file('sysctl', '#!/bin/sh\n[ -f "%s/sys/$2" ] || exit 1\nslept=$(cat "%s/slept" 2>/dev/null | wc -l)\n'
                           'now=\nwhile read -r since value; do [ "$slept" -ge "$since" ] && now=$value; done < "%s/sys/$2"\n'
                           '[ -n "$now" ] || exit 1\necho "$now"\n' % (self.dir, self.dir, self.dir))
        pgrep = self.file('pgrep', '#!/bin/sh\nexit 1\n')
        php = self.file('php', '#!/bin/sh\necho 1\n')
        logger = self.file('logger', '#!/bin/sh\nshift 4\necho "$*" >> "%s"\n' % self.log)
        self.file('bin/md5', '#!/bin/sh\necho %s\n' % MD5)
        self.file('bin/sleep', '#!/bin/sh\necho "$1" >> "%s/slept"\n' % self.dir)
        mvsw = self.file('mvsw', 'not the tool\n', 0o644)
        with open(self.state, 'w') as f:
            f.write(EARLIER + '\n')
        with open(SCRIPT, encoding='utf-8') as f:
            text = f.read()
        for real, fake in {'LIB=/usr/local/opnsense/scripts': 'LIB=' + os.path.join(self.dir, 'lib'),
                           '/var/db/os-xgs-npu/switch-jumbo.state': self.state,
                           '/var/run/': self.dir + '/run-',
                           '/sbin/sysctl': sysctl, '/bin/pgrep': pgrep,
                           '/usr/local/bin/php': php, '/usr/bin/logger': logger}.items():
            text = text.replace(real, fake)
        script = self.file('switch-jumbo.sh', text)
        env = dict(os.environ, PATH=os.path.join(self.dir, 'bin') + os.pathsep + os.environ.get('PATH', ''),
                   MVSW=mvsw, FAKE_SWITCH=switch)
        done = subprocess.run(['/bin/sh', script] + (['--check'] if check else ['--tool'] if tool else []), env=env,
                              capture_output=True, text=True, errors='replace', timeout=60)
        with open(switch) as f, open(self.state) as g, open(self.log) as h:
            return done, json.load(f), g.read().strip(), h.read()

    def tool_alone(self, switch, state):
        """What --tool may not do: ask the switch, write it, or say anything of its ports."""
        self.assertEqual([c for c in switch['calls'] if ' read ' in c or ' write ' in c], [])
        self.assertEqual((switch['writes'], state), ([], EARLIER))

    def test_the_tool_alone(self):
        """Already there: looked at. Missing or another: sent once, then looked at again."""
        for there, sent in ((MD5, 0), ('', 1), ('f' * 32, 1)):
            for turns, rc in ((self.TURNS, 0), (self.TURNS.replace('yes', 'no'), 3), ('usage: mvsw <bus>', 3), ('', 3)):
                with self.subTest(there=there, turns=turns):
                    self.THERE, self.TURNS = there, turns
                    done, switch, state, log = self.run_script({p: '0x1480' for p in range(1, 11)}, tool=True)
                    self.assertEqual(done.returncode, rc, done.stdout + done.stderr)
                    self.assertEqual(switch['shipped'], ['not the tool\n'] * sent)
                    self.assertEqual('nobody there to take turns with' in done.stdout, rc == 3)
                    self.tool_alone(switch, state)
            del self.THERE, self.TURNS

    def test_the_tool_alone_that_does_not_arrive(self):
        self.THERE, self.ARRIVES = '', 'e' * 32
        done, switch, state, log = self.run_script({p: '0x1480' for p in range(1, 11)}, tool=True)
        self.assertEqual(done.returncode, 1)
        self.assertIn('does not match', done.stdout.splitlines()[-1])
        self.tool_alone(switch, state)
        # and the boot's run: said, nothing written, no failure of the boot
        done, switch, state, log = self.run_script({p: '0x1480' for p in range(1, 11)})
        self.assertEqual((done.returncode, switch['writes']), (0, []))
        self.assertIn('does not match', log)

    def test_ports_at_2048_are_written_and_confirmed(self):
        done, switch, state, log = self.run_script({p: '0x1480' for p in range(1, 11)})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(sorted(p for p, _ in switch['writes']), list(range(1, 11)))
        self.assertEqual({v for _, v in switch['writes']}, {'0x2480'})
        self.assertTrue(state.endswith('ports 1-10 at 10,240 bytes, confirmed'), state)
        self.assertNotEqual(state, EARLIER)

    def test_an_error_line_is_no_value(self):
        """Port 3 answers with the tool's error on every read: it is never written, the rest are, the
        log says what the tool said, and the state says port 3 is not confirmed."""
        regs = {p: '0x1480' for p in range(1, 11)}
        done, switch, state, log = self.run_script(regs, errors={'3': 'switch command register stayed busy'})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn('Illegal number', done.stderr)
        self.assertNotIn(3, [p for p, _ in switch['writes']])
        self.assertEqual(sorted({p for p, _ in switch['writes']}), [1, 2, 4, 5, 6, 7, 8, 9, 10])
        self.assertIn('said "switch command register stayed busy"', log)
        self.assertTrue(state.endswith('not confirmed after three rounds on ports 3'), state)

    def test_a_tool_that_cannot_open_the_bus_leaves_the_state_said(self):
        errors = {str(p): 'cannot open /dev/mvmdio-uio' for p in range(1, 11)}
        done, switch, state, log = self.run_script({p: '0x1480' for p in range(1, 11)}, errors=errors)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(switch['writes'], [])
        self.assertIn('said "cannot open /dev/mvmdio-uio"', log)
        self.assertTrue(state.endswith('not confirmed after three rounds on ports 1 2 3 4 5 6 7 8 9 10'), state)

    def test_check_reads_past_an_error_line(self):
        regs = {p: '0x2480' for p in range(1, 11)}
        regs[5] = '0x1480'
        done, switch, state, log = self.run_script(regs, errors={'7': 'mdio read failed'}, check=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(switch['writes'], [])
        self.assertIn(' 5:0x1480 ', log)
        self.assertIn(' 7:? ', log)
        self.assertEqual(state, EARLIER)		# --check writes no state

    def test_a_port_that_refuses_the_write_is_named(self):
        done, switch, state, log = self.run_script({p: '0x1480' for p in range(1, 11)}, refuse=(9,))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(state.endswith('not confirmed after three rounds on ports 9'), state)


class SwitchOfTheXgs136(SwitchJumbo):
    """The XGS 87 to 138: the network agent sets the limit from each port's MTU, and its driver says so in
    a sysctl that is there only once it has found the agent. The link answers all along, as it does on a
    boot or a recovery whose agent comes late; the switch's stand-in would answer whatever asked it."""
    BOARD = '201 armada'
    DRIVER = {'dev.npuep.0.%driver': (0, 'npuep'), 'dev.npuep.0.boot_wait': (0, '360')}
    AT_2048 = {p: '0x1480' for p in range(1, 11)}

    def agent(self, since=0, follow='1', up=0):
        """The agent's window found after since sleeps, and its ports up after up more: nwa.ready 0, then 1."""
        self.SYSCTL = dict(self.DRIVER, **{'dev.npuep.0.nwa.ready': (since, '0', since + up, '1')})
        if follow is not None:
            self.SYSCTL['dev.npuep.0.nwa.mtu_follow'] = (since, follow)

    def nothing_asked(self, switch):
        self.assertEqual((switch['calls'], switch['writes']), ([], []))

    def test_the_tool_alone_whatever_the_agent_does(self):
        """Put there for switch.sh with the agent setting the limits, and with none that answers: at once."""
        for there in (True, False):
            with self.subTest(agent=there):
                self.agent() if there else setattr(self, 'SYSCTL', dict(self.DRIVER))
                self.THERE = ''
                done, switch, state, log = self.run_script(self.AT_2048, tool=True)
                self.assertEqual((done.returncode, len(switch['shipped']), self.slept()), (0, 1, 0), done.stdout)
                self.tool_alone(switch, state)

    def test_the_agent_sets_it_and_nothing_is_asked(self):
        self.agent()
        done, switch, state, log = self.run_script(self.AT_2048)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.nothing_asked(switch)
        self.assertTrue(state.endswith("set by the network agent from each port's MTU"), state)
        self.assertEqual(self.slept(), 0)
        self.assertNotIn('waited for', log)

    def test_an_agent_that_comes_late_is_waited_for(self):
        self.agent(since=8)
        done, switch, state, log = self.run_script(self.AT_2048)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.nothing_asked(switch)
        self.assertEqual(self.slept(), 8)
        self.assertEqual(log.count('the network agent has not answered yet - waited for, up to 360 s'), 1, log)
        self.assertTrue(state.endswith("set by the network agent from each port's MTU"), state)

    def test_an_agent_still_bringing_the_ports_up_is_waited_for(self):
        """Its window is there, and it is on the bus for one port after the other."""
        for follow in ('1', '0'):
            with self.subTest(follow=follow):
                if os.path.exists(os.path.join(self.dir, 'slept')):
                    os.remove(os.path.join(self.dir, 'slept'))
                self.agent(up=2, follow=follow)
                done, switch, state, log = self.run_script(self.AT_2048)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn('the network agent has not answered yet - waited for', log)
                self.assertGreaterEqual(self.slept(), 2)
                if follow == '1':
                    self.nothing_asked(switch)
                    self.assertEqual(self.slept(), 2)
                os.remove(self.log)

    def test_an_agent_that_never_comes_leaves_the_switch_alone(self):
        self.SYSCTL = dict(self.DRIVER)
        done, switch, state, log = self.run_script(self.AT_2048)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.nothing_asked(switch)
        self.assertEqual(self.slept(), 72)          # 360 s in steps of 5
        self.assertIn('the network agent has not answered - nothing read or written', log)
        self.assertTrue(state.endswith("not set: the coprocessor's port control did not answer on this boot"),
                        state)
        # the pages take these words for a limit that follows the MTU, and for jumbo frames
        self.assertNotIn('network agent', state)
        self.assertNotIn('10,240', state)

    def test_a_driver_that_names_no_window_is_given_a_minute(self):
        self.SYSCTL = {'dev.npuep.0.%driver': (0, 'npuep')}
        done, switch, state, log = self.run_script(self.AT_2048)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.nothing_asked(switch)
        self.assertEqual(self.slept(), 12)

    def test_check_does_not_wait_for_the_agent(self):
        self.SYSCTL = dict(self.DRIVER)
        done, switch, state, log = self.run_script(self.AT_2048, check=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.nothing_asked(switch)
        self.assertEqual(self.slept(), 0)
        self.assertIn('nothing read or written', log)
        self.assertEqual(state, EARLIER)

    def test_a_driver_told_to_give_the_agent_nothing_has_the_ports_written(self):
        # dev.npuep.0.nwa.mtu_follow at 0, by hand: the ports as before 2026-10-24, once the agent is there
        for late in (0, 3):
            self.agent(since=late, follow='0')
            done, switch, state, log = self.run_script(self.AT_2048)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(sorted(p for p, _ in switch['writes']), list(range(1, 11)))
            self.assertTrue(state.endswith('ports 1-10 at 10,240 bytes, confirmed'), state)

    def test_a_driver_without_the_sysctl_has_the_ports_written(self):
        self.agent(follow=None)
        done, switch, state, log = self.run_script(self.AT_2048)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(sorted(p for p, _ in switch['writes']), list(range(1, 11)))

    def test_without_the_driver_as_before(self):
        self.LINK_ANSWERS = False
        done, switch, state, log = self.run_script(self.AT_2048)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.nothing_asked(switch)
        self.assertEqual(self.slept(), 0)
        self.assertIn('the coprocessor has not come up on this boot - its console is left alone', log)
        self.assertTrue(state.endswith('not set: the coprocessor did not come up on this boot'), state)


for name in [n for n in dir(SwitchJumbo) if n.startswith('test_')]:
    # the ports read and written are the XGS 3300's way: the XGS 136's own tests are above
    setattr(SwitchOfTheXgs136, name, None)


if __name__ == '__main__':
    unittest.main(verbosity=1)
