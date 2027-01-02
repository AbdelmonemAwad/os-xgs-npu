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
"""scripts/xgs/portcheck.py's reading of the XGS 136's coprocessor ports, with what the coprocessor prints
made up: a line of its ports short of its interface - a field its shell printed empty - is said and the
others read, where until 2026-11-06 it raised IndexError, which the problem reporter took in silence and
ran the check again at its next look, a minute over the console every five minutes (the review of
2026-11-06, D10). And an answer with the coprocessor's link to the switch alone in it: a list that could
not be read on a model with front ports on the coprocessor's own MACs, and the whole answer on one whose
front ports are all behind the switch (#880, #1177). Nothing here comes from an appliance.

    python3 tools/test-portcheck.py

Regression tests for: #1221, #1339
"""
import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs')
sys.path.insert(0, SCRIPTS)
spec = importlib.util.spec_from_file_location('portcheck', os.path.join(SCRIPTS, 'portcheck.py'))
portcheck = importlib.util.module_from_spec(spec)
spec.loader.exec_module(portcheck)

WHOLE = 'soc 1 3 eth1 cp0/config-space/ethernet@0/eth1 de:ad:be:ef:00:01'
SHORT = 'soc 2 3'
# the agent's whole answer, with its link to the switch alone in it
SWITCH_ONLY = 'answered\ncount 1\nsoc 0 2 eth0 cp0/config-space/ethernet@0/eth0 de:ad:be:ef:00:00\nfinished\n'


class ShortLine(unittest.TestCase):

    def setUp(self):
        self.real = {name: getattr(portcheck, name) for name in ('run', 'host_macs', 'laggs', 'link')}
        self.said, self.reason, self.rc = '', '', 0

        def run(argv, timeout=90, why=False, code=False):
            text = self.said if argv[:2] == ['/bin/sh', portcheck.NPU_RUN] else ''
            if not why:
                return text
            return (text, self.reason, self.rc) if code else (text, self.reason)
        portcheck.run = run
        portcheck.host_macs = lambda prefix: {}
        portcheck.laggs = lambda: {}
        portcheck.link = lambda dev: 'active'
        self.models = portcheck.models
        self.table = []		# the model's ports as models.ports() gives them: none unless a test gives some
        portcheck.models = type('models', (), {'ports': staticmethod(lambda assembly: list(self.table))})

    def tearDown(self):
        for name, value in self.real.items():
            setattr(portcheck, name, value)
        portcheck.models = self.models

    def test_a_short_line_is_said_and_the_rest_read(self):
        self.said = 'answered\ncount 2\n%s\n%s\nfinished\n' % (WHOLE, SHORT)
        found = portcheck.check_armada('201')
        self.assertIn("a line of the coprocessor's ports could not be read: %s" % SHORT, found['lines'])
        self.assertEqual([r['tag'] for r in found['ports'] if 'tag' in r], [1])

    def test_whole_lines_read_as_before(self):
        self.said = 'answered\ncount 1\n%s\nfinished\n' % WHOLE
        found = portcheck.check_armada('201')
        self.assertFalse([l for l in found['lines'] if 'could not be read' in l])
        self.assertEqual([r['tag'] for r in found['ports'] if 'tag' in r], [1])

    def test_an_answer_cut_short_is_not_read_as_the_list(self):
        """An XGS 87's console ran the read and not npu-run.sh's end marker (its support bundle, 2026-11-21):
        the switch link alone came, and a check that compared no front port said they agree."""
        self.said = 'answered\ncount 1\nsoc 0 2 eth0 cp0/config-space/ethernet@0/eth0 de:ad:be:ef:00:00\n'
        self.reason = "the coprocessor's console did not answer within 60s"
        found = portcheck.check_armada('201')
        self.assertEqual((found['verdict'], found['why'], found['ports']), ('unread', 'cut_short', []))
        self.assertEqual(found['lines'], ["the coprocessor answered, but its answer was cut short: "
                                          "the coprocessor's console did not answer within 60s"])

    def test_the_switch_link_alone_is_not_an_agreement(self):
        """An XGS 87's agent listed only its link to the switch (its support bundle, 2026-11-21): read whole,
        no front port was compared, and 0 of 0 "agreed" - which the untested-model report would keep as the
        table confirmed. On a model with front ports on the coprocessor's own MACs - two of the XGS 136's
        here - that answer is a list without them, which the check could not read."""
        self.table = [{'device': 'npup1', 'label': 'Port1', 'tag': 0x8100, 'unit': 1},
                      {'device': 'npup9', 'label': 'Port9', 'tag': 1, 'unit': 9}]
        self.said = SWITCH_ONLY
        found = portcheck.check_armada('201')
        self.assertEqual((found['verdict'], found['why'], found['ports']), ('unread', 'no_front_ports', []))
        self.assertIn('no front port (num_of_ports 1)', found['lines'][0])
        # and with no table at all, as before
        self.table = []
        found = portcheck.check_armada('201')
        self.assertEqual((found['verdict'], found['why']), ('unread', 'no_front_ports'))

    def test_the_switch_link_alone_is_the_whole_answer_where_every_port_is_behind_the_switch(self):
        """An XGS 107's and an XGS 107w's every boot filed that answer as a coprocessor that did not answer
        (#880, #1177): their front ports are all behind the switch, and the agent has nothing else to list.
        The coprocessor answered; there is nothing of its own to compare, and nothing is said to agree."""
        self.table = [{'device': 'npup%d' % n, 'label': 'Port%d' % n, 'tag': 0x8000 | n << 8, 'unit': n}
                      for n in range(1, 9)] + [{'device': 'npup9', 'label': 'F1', 'tag': 0x8900, 'unit': 9}]
        self.said = SWITCH_ONLY
        found = portcheck.check_armada('200')
        self.assertEqual(found['verdict'], 'switch_only')
        self.assertNotIn('why', found)
        self.assertEqual(found['ports'], [{'tag': 0, 'eth': 'eth0', 'mac': 'CP0 eth0', 'address': '0:0',
                                           'switch_link': True}])
        self.assertEqual(found['lines'][0], 'coprocessor port 0 (eth0, CP0 eth0 = 0:0): the link to the switch')
        self.assertIn('(num_of_ports 1): every front port of this model is behind the switch', found['lines'][-1])
        # the same model's coprocessor not answering is still that, and an answer cut short too
        self.said, self.reason = '', "the coprocessor's console shows no Linux prompt; nothing was sent"
        found = portcheck.check_armada('200')
        self.assertEqual((found['verdict'], found['why']), ('unread', 'no_answer'))
        self.said = SWITCH_ONLY.replace('finished\n', '')
        found = portcheck.check_armada('200')
        self.assertEqual((found['verdict'], found['why']), ('unread', 'cut_short'))

    def test_a_console_another_caller_had_is_not_a_coprocessor_that_did_not_answer(self):
        """An XGS 126w's first boot (#1337, 2026-12-17): npu-run.sh did not get the console within its
        wait and gave up with exit 75, lockf's "already locked" its last word. The coprocessor was not
        asked, and that is not read as an answer of any kind."""
        self.said, self.rc = '', portcheck.NOT_ASKED
        self.reason = 'lockf: /var/run/xgs-npu-console.lock: already locked'
        found = portcheck.check_armada('201')
        self.assertEqual((found['verdict'], found['why'], found['ports']), ('not_asked', 'console_busy', []))
        self.assertEqual(found['lines'], ["the coprocessor was not asked - its console was another caller's: "
                                          "lockf: /var/run/xgs-npu-console.lock: already locked"])
        # kept for the watch over the coprocessor: the same
        self.reason = 'the console is kept for the watch over the coprocessor'
        self.assertEqual(portcheck.check_armada('201')['verdict'], 'not_asked')
        # a console that answered nothing, with any other exit, is still a coprocessor that did not answer
        self.rc, self.reason = 69, "the coprocessor's console shows no Linux prompt; nothing was sent"
        found = portcheck.check_armada('201')
        self.assertEqual((found['verdict'], found['why']), ('unread', 'no_answer'))

    def test_the_serial_ports_there_are_stand_on_lines_of_their_own(self):
        """An XGS 116 in a start without the console's port where it was looked for (#1178): what npu-run.sh says then
        names every serial port of the host. The report cuts a line at 400 characters, so each list has its own."""
        self.said, self.rc = '', 1
        self.reason = ("the coprocessor's console is not used, nothing was opened: no UART at I/O port 0x3e8 (devinfo "
                       "-rv), and no uart2: /dev/cuau2 is not the console's port; the serial ports there are: uart1 at "
                       r"0x2f8-0x2ff irq 3, uart0 at 0x3f8-0x3ff irq 4 (\_SB_.PCI0.SBRG.UAR1); without a driver: "
                       r"\_SB_.PCI0.SBRG.UAR2 (disabled), \_SB_.PCI0.UAR1 (disabled), \_SB_.PCI0.UAR2 (disabled), "
                       r"\_SB_.PCI0.UAR3 (disabled), \_SB_.PCI0.UAR4 (disabled)")
        self.assertGreater(len(self.reason), 400)
        found = portcheck.check_armada('208')
        self.assertEqual((found['verdict'], found['why']), ('unread', 'no_answer'))
        self.assertEqual(found['lines'], [
            "the coprocessor did not answer: the coprocessor's console is not used, nothing was opened: no UART at I/O "
            "port 0x3e8 (devinfo -rv), and no uart2: /dev/cuau2 is not the console's port",
            r'the serial ports there are: uart1 at 0x2f8-0x2ff irq 3, uart0 at 0x3f8-0x3ff irq 4 '
            r'(\_SB_.PCI0.SBRG.UAR1)',
            r'without a driver: \_SB_.PCI0.SBRG.UAR2 (disabled), \_SB_.PCI0.UAR1 (disabled), \_SB_.PCI0.UAR2 '
            r'(disabled), \_SB_.PCI0.UAR3 (disabled), \_SB_.PCI0.UAR4 (disabled)'])
        # a reason without them stays one line, its own semicolon in it
        self.reason = "the coprocessor's console shows no Linux prompt; nothing was sent"
        self.assertEqual(portcheck.check_armada('208')['lines'],
                         ['the coprocessor did not answer: ' + self.reason])

    def test_which_models_have_every_front_port_behind_the_switch(self):
        """From the table itself: the boards AMDA0200 and AMDA0208 put every front port behind the switch;
        every other ARMADA board has some on the coprocessor's own MACs."""
        behind = sorted(a for a, (_, family, _, _) in self.models.MODELS.items()
                        if family == 'armada' and portcheck.behind_the_switch(
                            {p['device']: p for p in self.models.ports(a)}))
        self.assertEqual(behind, ['AMDA0200-0001', 'AMDA0200-0002', 'AMDA0200-0003', 'AMDA0200-0004',
                                  'AMDA0208-0001', 'AMDA0208-0002'])
        self.assertFalse(portcheck.behind_the_switch({}))


if __name__ == '__main__':
    sys.exit(0 if unittest.main(exit=False).result.wasSuccessful() else 1)
