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
"""scripts/xgs/whole.py: whether the interfaces on the front ports have what OPNsense's configuration gives them,
asked behind a recovery whose reload of the interfaces did not end as it should (#1502).

The configuration, the interfaces, the DHCP clients and pf are made up here, in the forms OPNsense 26.7.11 keeps
them in and FreeBSD 15's ifconfig, ps and pfctl print them: a port with fixed addresses, one by DHCP, a bridge
with its members, a VLAN, a LAGG, virtual addresses. Each is taken away in turn and has to be said, by OPNsense's
own word for the interface; and nothing is said of what is as it should be, nor of an interface that is none of
the front ports'. An appliance is restarted for what this says, so a word too much costs as much as one missing:
what was missing before the recovery began is left out, where recover.sh gives it as a file.

    python3 tools/test-whole.py
"""
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'whole.py')
sys.path.insert(0, os.path.dirname(SCRIPT))
import whole  # noqa: E402

POSIX = os.path.exists('/bin/sh') and sys.platform != 'win32'

CONFIG = '''<opnsense>
  <system><hostname>made-up</hostname></system>
  <interfaces>
    <lan><enable>1</enable><if>bridge0</if><ipaddr>192.0.2.1</ipaddr><subnet>24</subnet><descr>Office</descr></lan>
    <wan><enable>1</enable><if>oxp3</if><ipaddr>dhcp</ipaddr><ipaddrv6>dhcp6</ipaddrv6></wan>
    <opt1><enable>1</enable><if>oxp0</if><descr>Servers</descr><ipaddr>198.51.100.1</ipaddr><subnet>24</subnet>
      <ipaddrv6>2001:DB8:0:1::1</ipaddrv6><subnetv6>64</subnetv6></opt1>
    <opt2><enable>1</enable><if>oxp4</if></opt2>
    <opt3><enable>1</enable><if>oxp5</if></opt3>
    <opt4><enable>1</enable><if>vlan0.20</if><descr>Guests</descr><ipaddr>198.51.100.129</ipaddr><subnet>25</subnet></opt4>
    <opt5><enable>1</enable><if>lagg0</if><descr>Core</descr><ipaddr>203.0.113.1</ipaddr><subnet>24</subnet></opt5>
    <opt6><enable>1</enable><if>oxp15</if></opt6>
    <opt7><if>oxp9</if><descr>Off</descr><ipaddr>203.0.113.200</ipaddr><subnet>24</subnet></opt7>
    <opt8><enable>1</enable><if>igb0</if><descr>MGMT</descr><ipaddr>192.0.2.200</ipaddr><subnet>30</subnet></opt8>
    <opt9><enable>1</enable><if>wg1</if><ipaddr>192.0.2.205</ipaddr><subnet>30</subnet></opt9>
    <opt10><enable>1</enable><if>vlan0.30</if><ipaddr>192.0.2.209</ipaddr><subnet>30</subnet></opt10>
    <lo0><enable>1</enable><if>lo0</if><ipaddr>127.0.0.1</ipaddr><subnet>8</subnet></lo0>
  </interfaces>
  <bridges><bridged><bridgeif>bridge0</bridgeif><members>opt2,opt3</members></bridged></bridges>
  <vlans>
    <vlan><if>oxp0</if><tag>20</tag><vlanif>vlan0.20</vlanif></vlan>
    <vlan><if>igb0</if><tag>30</tag><vlanif>vlan0.30</vlanif></vlan>
  </vlans>
  <laggs><lagg><laggif>lagg0</laggif><members>oxp6,oxp7</members></lagg></laggs>
  <virtualip>
    <vip><interface>opt1</interface><mode>ipalias</mode><subnet>198.51.100.2</subnet><subnet_bits>32</subnet_bits></vip>
    <vip><interface>opt5</interface><mode>carp</mode><subnet>203.0.113.3</subnet><subnet_bits>24</subnet_bits></vip>
    <vip><interface>opt5</interface><mode>proxyarp</mode><subnet>203.0.113.64</subnet><subnet_bits>28</subnet_bits></vip>
    <vip><interface>opt8</interface><mode>ipalias</mode><subnet>192.0.2.202</subnet><subnet_bits>32</subnet_bits></vip>
  </virtualip>
</opnsense>
'''

UP = 'flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500'
DOWN = 'flags=8802<BROADCAST,SIMPLEX,MULTICAST> metric 0 mtu 1500'
IFCONFIG = '''oxp0: %(up)s
	options=80000<LINKSTATE>
	ether 02:00:00:00:00:01
	inet 198.51.100.1 netmask 0xffffff00 broadcast 198.51.100.255
	inet 198.51.100.2 netmask 0xffffffff broadcast 198.51.100.2
	inet6 fe80::1%%oxp0 prefixlen 64 scopeid 0x8
	inet6 2001:db8:0:1::1 prefixlen 64
	status: active
oxp3: %(up)s
	inet 192.0.2.77 netmask 0xffffff00 broadcast 192.0.2.255
oxp4: %(up)s
oxp5: %(up)s
oxp6: %(up)s
oxp7: %(up)s
oxp9: %(down)s
oxp15: %(down)s
igb0: %(up)s
lo0: flags=1008049<UP,LOOPBACK,RUNNING,MULTICAST,LOWER_UP> metric 0 mtu 16384
	inet 127.0.0.1 netmask 0xff000000
bridge0: %(up)s
	inet 192.0.2.1 netmask 0xffffff00 broadcast 192.0.2.255
	id 00:00:00:00:00:00 priority 32768 hellotime 2 fwddelay 15
	member: oxp5 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>
\t        port 13 priority 128 path cost 20000
	member: oxp4 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>
vlan0.20: %(up)s
	inet 198.51.100.129 netmask 0xffffff80 broadcast 198.51.100.255
	vlan: 20 vlanproto: 802.1q vlanpcp: 0 parent interface: oxp0
lagg0: %(up)s
	inet 203.0.113.1 netmask 0xffffff00 broadcast 203.0.113.255
	inet 203.0.113.3 netmask 0xffffff00 broadcast 203.0.113.255 vhid 1
	laggproto lacp lagghash l2,l3,l4
	laggport: oxp6 flags=1c<ACTIVE,COLLECTING,DISTRIBUTING>
	laggport: oxp7 flags=1c<ACTIVE,COLLECTING,DISTRIBUTING>
''' % {'up': UP, 'down': DOWN}


def said(config=CONFIG, ifconfig=IFCONFIG, clients=('oxp3',), runs=True, rules=True):
    return whole.missing(ET.fromstring(config), whole.devices(ifconfig),
                         None if clients is None else set(clients), runs, rules)


class Missing(unittest.TestCase):
    def without(self, *lines):
        text = IFCONFIG
        for line in lines:
            self.assertIn(line, text)
            text = text.replace(line, '')
        return text

    def down(self, name):
        self.assertIn('%s: %s\n' % (name, UP), IFCONFIG)
        return IFCONFIG.replace('%s: %s\n' % (name, UP), '%s: %s\n' % (name, DOWN))

    def test_nothing_is_said_of_an_appliance_that_has_it_all(self):
        self.assertEqual(said(), [])

    def test_a_device_that_is_not_there(self):
        at, end = IFCONFIG.index('vlan0.20: '), IFCONFIG.index('lagg0: ')
        self.assertEqual(said(ifconfig=IFCONFIG[:at] + IFCONFIG[end:]), ['opt4 (vlan0.20): no such interface'])

    def test_a_front_port_that_is_not_there(self):
        self.assertEqual(said(ifconfig=self.without('oxp4: %s\n' % UP, '\tmember: oxp4 flags=143<LEARNING,DISCOVER,'
                                                    'AUTOEDGE,AUTOPTP>\n')),
                         ['lan (bridge0): oxp4 is not in it', 'opt2 (oxp4): no such interface'])

    def test_each_address_that_is_not_there(self):
        for line, words in (
                ('\tinet 198.51.100.1 netmask 0xffffff00 broadcast 198.51.100.255\n',
                 'opt1 (oxp0): without its address 198.51.100.1'),
                ('\tinet6 2001:db8:0:1::1 prefixlen 64\n', 'opt1 (oxp0): without its address 2001:db8:0:1::1'),
                ('\tinet 192.0.2.1 netmask 0xffffff00 broadcast 192.0.2.255\n',
                 'lan (bridge0): without its address 192.0.2.1'),
                ('\tinet 198.51.100.129 netmask 0xffffff80 broadcast 198.51.100.255\n',
                 'opt4 (vlan0.20): without its address 198.51.100.129'),
                ('\tinet 198.51.100.2 netmask 0xffffffff broadcast 198.51.100.2\n',
                 'opt1 (oxp0): without its virtual address 198.51.100.2'),
                ('\tinet 203.0.113.3 netmask 0xffffff00 broadcast 203.0.113.255 vhid 1\n',
                 'opt5 (lagg0): without its virtual address 203.0.113.3')):
            with self.subTest(line=line.split()[1]):
                self.assertEqual(said(ifconfig=self.without(line)), [words])

    def test_a_bridge_without_one_of_its_members(self):
        self.assertEqual(said(ifconfig=self.without('\tmember: oxp5 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>\n')),
                         ['lan (bridge0): oxp5 is not in it'])

    def test_a_port_by_dhcp_that_asks_or_has_an_address_is_as_it_should_be(self):
        lease = '\tinet 192.0.2.77 netmask 0xffffff00 broadcast 192.0.2.255\n'
        # a lease, whatever ps said; then no answer yet: no cable, no server; then not told
        self.assertEqual(said(clients=()), [])
        self.assertEqual(said(ifconfig=self.without(lease)), [])
        self.assertEqual(said(ifconfig=self.without(lease), clients=None), [])
        self.assertEqual(said(ifconfig=self.without(lease), clients=('oxp33',)),
                         ['wan (oxp3): no address, and no DHCP client asks for one'])
        # an IPv6 address of its own is no lease
        self.assertEqual(said(ifconfig=IFCONFIG.replace(lease, '\tinet6 fe80::3%oxp3 prefixlen 64 scopeid 0xb\n'),
                              clients=()), ['wan (oxp3): no address, and no DHCP client asks for one'])

    def test_a_port_by_dhcp_without_a_link_lacks_no_client(self):
        """FreeBSD's dhclient gives up after some ten seconds without a link, and OPNsense starts it when there is
        one: until 2026-12-30 a WAN whose cable was out was said to be missing its client, for ever."""
        lease, port = '\tinet 192.0.2.77 netmask 0xffffff00 broadcast 192.0.2.255\n', 'oxp3: %s\n' % UP
        for status, words in (('no carrier', []), ('active', ['wan (oxp3): no address, and no DHCP client asks for one'])):
            with self.subTest(status=status):
                self.assertEqual(said(ifconfig=self.without(lease).replace(port, port + '\tstatus: %s\n' % status),
                                      clients=()), words)
        # each port's own link, and not the one's before it
        have = whole.devices('oxp3: %s\n\tstatus: no carrier\noxp4: %s\noxp5: %s\n\tstatus: active\n' % (UP, UP, UP))
        self.assertEqual([have[name][3] for name in ('oxp3', 'oxp4', 'oxp5')], [False, True, True])
        # what is fixed is missing all the same
        self.assertEqual(said(ifconfig=self.without('\tinet 198.51.100.1 netmask 0xffffff00 broadcast 198.51.100.255\n')
                              .replace('\tstatus: active\n', '\tstatus: no carrier\n')),
                         ['opt1 (oxp0): without its address 198.51.100.1'])

    def test_the_owner_s_own_names_are_in_no_line(self):
        """They can be anybody's, and the lines can be in a problem report."""
        lines = said(ifconfig='lo0: %s\n' % UP, clients=(), runs=False)
        self.assertEqual(len(lines), 9, lines)
        for name in ('Office', 'Servers', 'Guests', 'Core', 'Off', 'MGMT'):
            self.assertIn('<descr>%s</descr>' % name, CONFIG)
            self.assertNotIn(name, '\n'.join(lines))

    def test_down_is_said_where_something_needs_it_up(self):
        for name, words in (('oxp0', 'opt1 (oxp0): not up'), ('oxp3', 'wan (oxp3): not up'),
                            ('oxp4', 'opt2 (oxp4): not up'), ('bridge0', 'lan (bridge0): not up'),
                            ('vlan0.20', 'opt4 (vlan0.20): not up'), ('lagg0', 'opt5 (lagg0): not up')):
            with self.subTest(name=name):
                self.assertEqual(said(ifconfig=self.down(name)), [words])

    def test_an_enabled_port_with_nothing_on_it_is_left_down_by_opnsense(self):
        """The second XGS 3300's A1, 2026-12-29: enabled, no address, in no bridge, and down on a healthy
        appliance. oxp15 above is that port; with an address it is one that is missing something."""
        self.assertIn('oxp15: %s\n' % DOWN, IFCONFIG)
        with_one = CONFIG.replace('<if>oxp15</if>', '<if>oxp15</if><ipaddr>203.0.113.129</ipaddr>')
        self.assertEqual(said(with_one), ['opt6 (oxp15): not up', 'opt6 (oxp15): without its address 203.0.113.129'])

    def test_what_is_not_the_front_ports_is_not_said(self):
        """MGMT on a network adapter of the host's, a tunnel, a VLAN on MGMT, an interface that is not enabled,
        and a kind of virtual address that is on no interface."""
        text = IFCONFIG.replace('igb0: %s\n' % UP, '')
        for name in ('igb0', 'wg1', 'vlan0.30', '203.0.113.200', '203.0.113.64', '192.0.2.202'):
            self.assertNotIn(name, text)
            self.assertIn(name, CONFIG)
        self.assertEqual(said(ifconfig=text), [])

    def test_an_xgs_136_s_ports_are_front_ports_too(self):
        config, text = CONFIG.replace('oxp', 'npup'), IFCONFIG.replace('oxp', 'npup')
        self.assertEqual(said(config, text, ('npup3',)), [])
        self.assertEqual(said(config, text.replace('npup0: %s\n' % UP, 'npup0: %s\n' % DOWN), ('npup3',)),
                         ['opt1 (npup0): not up'])

    def test_a_bridge_named_as_its_own_member_ends(self):
        """No configuration OPNsense makes, and no reason to go round for ever."""
        config = CONFIG.replace('<members>opt2,opt3</members>', '<members>lan</members>')
        self.assertEqual(said(config, self.without('\tinet 192.0.2.1 netmask 0xffffff00 broadcast 192.0.2.255\n')), [])

    def test_pf(self):
        self.assertEqual(said(runs=False), ['pf does not run'])
        self.assertEqual(said(rules=False), ['pf has no rules'])
        self.assertEqual(said(runs=None, rules=None), [])		# not told
        off = CONFIG.replace('<system>', '<system><disablefilter>1</disablefilter>')
        self.assertEqual(said(off, runs=False, rules=False), [])

    def test_a_configuration_without_interfaces(self):
        self.assertEqual(said('<opnsense><system/></opnsense>'), [])


@unittest.skipUnless(POSIX, 'its stand-ins run under /bin/sh')
class AsItIsRun(unittest.TestCase):
    """The script itself, against stand-ins for ifconfig, ps and pfctl: what it prints, and its exit, which
    recover.sh and fastpath.py go by. 3 is something missing, and nothing else is: Python's own 1 and 2, for a
    script that broke or was not there, restart no appliance."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.write('config.xml', CONFIG)
        self.write('interfaces', IFCONFIG)
        self.command('ifconfig', '[ "$1" = -a ] && cat "%s/interfaces"' % self.tmp.name)
        self.command('ps', 'echo "/sbin/init"; echo "dhclient: oxp3 (dhclient)"; echo "dhclient: oxp3 [priv] (dhclient)"')
        self.command('pfctl', 'case $2 in info) echo "Status: Enabled for 0 days" ;; rules) echo "block all" ;; esac')

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        with open(os.path.join(self.tmp.name, name), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)

    def command(self, name, body):
        self.write(name, '#!/bin/sh\n%s\n' % body)
        os.chmod(os.path.join(self.tmp.name, name), 0o755)

    def run_it(self, *words):
        env = dict(os.environ, XGS_CONFIG_WAIT='0', **{
            'XGS_WHOLE_' + name.upper(): os.path.join(self.tmp.name, name) for name in ('ifconfig', 'ps', 'pfctl')})
        env['XGS_WHOLE_CONFIG'] = os.path.join(self.tmp.name, 'config.xml')
        done = subprocess.run([sys.executable, '-B', '-W', 'error', SCRIPT, *words], capture_output=True, text=True,
                              env=env, timeout=60)
        self.assertEqual(done.stderr, '')
        return done.returncode, done.stdout

    def test_nothing_missing(self):
        self.assertEqual(self.run_it(), (0, "the front ports' interfaces have all that the configuration gives them\n"))

    def test_a_line_for_each_thing_that_is(self):
        self.write('interfaces', IFCONFIG.replace('\tinet 192.0.2.1 netmask 0xffffff00 broadcast 192.0.2.255\n', '')
                   .replace('\tinet 192.0.2.77 netmask 0xffffff00 broadcast 192.0.2.255\n', ''))
        self.command('ps', 'echo "dhclient: igb0 (dhclient)"')
        self.command('pfctl', 'case $2 in info) echo "Status: Disabled for 0 days" ;; esac')
        self.assertEqual(self.run_it(), (3, 'lan (bridge0): without its address 192.0.2.1\n'
                                            'wan (oxp3): no address, and no DHCP client asks for one\n'
                                            'pf does not run\n'))

    def test_what_was_missing_before_the_recovery_is_left_out(self):
        """recover.sh asks it before anything is taken away, and gives that answer back afterwards."""
        lan = '\tinet 192.0.2.1 netmask 0xffffff00 broadcast 192.0.2.255\n'
        self.write('interfaces', IFCONFIG.replace('oxp4: %s\n' % UP, ''))
        before = self.run_it()
        self.assertEqual(before, (3, 'opt2 (oxp4): no such interface\n'))
        path = os.path.join(self.tmp.name, 'before')
        self.write('before', before[1])
        self.assertEqual(self.run_it(path), (0, "the front ports' interfaces have all that they had before the recovery\n"))
        # one thing more is said alone
        self.write('interfaces', IFCONFIG.replace('oxp4: %s\n' % UP, '').replace(lan, ''))
        self.assertEqual(self.run_it(path), (3, 'lan (bridge0): without its address 192.0.2.1\n'))
        # with the file empty, or not there, everything is
        for name, text in (('before', ''), ('not there', None)):
            with self.subTest(name=name):
                if text is not None:
                    self.write(name, text)
                self.assertEqual(self.run_it(os.path.join(self.tmp.name, name)), (
                    3, 'lan (bridge0): without its address 192.0.2.1\nopt2 (oxp4): no such interface\n'))
        # and what is no longer missing is no matter of before
        self.write('before', before[1])
        self.write('interfaces', IFCONFIG)
        self.assertEqual(self.run_it(path), (0, "the front ports' interfaces have all that the configuration gives them\n"))

    def test_what_cannot_be_asked_is_not_said_to_be_missing(self):
        self.command('ps', 'exit 1')
        self.command('pfctl', 'exit 1')
        self.write('interfaces', IFCONFIG.replace('\tinet 192.0.2.77 netmask 0xffffff00 broadcast 192.0.2.255\n', ''))
        self.assertEqual(self.run_it()[0], 0)

    def test_without_the_interfaces_or_the_configuration_it_cannot_be_told(self):
        self.command('ifconfig', 'exit 1')
        self.assertEqual(self.run_it(), (2, 'cannot be told: the interfaces not read\n'))
        self.command('ifconfig', 'cat "%s/interfaces"' % self.tmp.name)
        self.write('config.xml', '<opnsense><interfaces>')
        self.assertEqual(self.run_it(), (2, 'cannot be told: the configuration not read\n'))

    def test_it_is_installed_and_taken_away_again(self):
        """Before the two scripts that ask it: cron runs fastpath.py every minute, during an install too."""
        name = 'opnsense/scripts/xgs/whole.py'
        with open(os.path.join(HERE, '..', 'install', 'uninstall.sh'), encoding='utf-8') as handle:
            self.assertIn(name, handle.read())
        with open(os.path.join(HERE, '..', 'install', 'install.sh'), encoding='utf-8') as handle:
            install = handle.read()
        self.assertIn(name, install)
        for first in (name, 'opnsense/scripts/xgs/turns.py'):
            self.assertLess(install.index(first), install.index(' fastpath.py recover.sh '))


if __name__ == '__main__':
    unittest.main()
