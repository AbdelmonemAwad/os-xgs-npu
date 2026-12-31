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
"""config.xml read while OPNsense saves it (scripts/xgs/xgs_config.py), and what each script that acts on
its settings does then.

A save empties the file, builds the new text and then writes it (OPNsense's Config::save()): read in between it
is empty, or without its end. The helper: a whole file read once, an emptied and a cut one looked at again until
whole, one that stays so given up after its bound, one that is not there at once; a lock held over a whole file
not waited for; and a process of its own that saves the file as OPNsense does, never met.

Then each reader that would act on its defaults, with a save under way that ends with the same settings: the
setting is the owner's, not the default. And with a file that stays empty: the Captive Portal's table, the
lists' records and the fingerprints' record stay as they are, no PoE port is switched, and each of these says
it. reload.sh and the PoE hook read it by OPNsense's config.inc, run here by PHP with a stand-in for it. Last,
no other script reads config.xml by itself but those named here, each with what it does when it cannot.

    python3 tools/test-config-read.py
"""
import contextlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs')
sys.path.insert(0, SCRIPTS)
import xgs_config  # noqa: E402

EMPTIED = ''
XML = '<?xml version="1.0"?>\n<opnsense>\n%s\n</opnsense>\n'


def general(settings, more=''):
    """A configuration with these settings of XGS: Settings, one element a line, as OPNsense writes it, and
    another plugin's or part's after them."""
    return XML % ('  <OPNsense>\n    <XGS version="1.3.0">\n      <general>\n%s\n      </general>\n    </XGS>\n%s  </OPNsense>'
                  % ('\n'.join('        <%s>%s</%s>' % (k, v, k) for k, v in settings.items()), more))


def script(name):
    """A script of scripts/xgs, loaded anew by its path."""
    spec = importlib.util.spec_from_file_location('config_read_' + name, os.path.join(SCRIPTS, name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def minute(module):
    """One minute's run of a watch as cron starts it, with what it prints left out."""
    with warnings.catch_warnings(), open(os.devnull, 'w') as quiet, contextlib.redirect_stdout(quiet):
        warnings.simplefilter('ignore', ResourceWarning)    # its lock is held until its process ends
        module.main(['--for', '40'])


class Clock:
    """The time a reader waits by: a second asked for has passed at once, and a save begun with saving() has
    written the file by the time it takes."""

    def __init__(self, path):
        self.path, self.now, self.waited, self.pending = path, 1000.0, 0.0, None

    def monotonic(self):
        return self.now

    def time(self):
        return 1766800000.0 + self.now

    def sleep(self, seconds):
        self.now += seconds
        self.waited += seconds
        if self.pending and self.now >= self.pending[0] - 1e-9:
            self.write(self.pending[1])
            self.pending = None

    def write(self, text):
        with open(self.path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        os.utime(self.path, (1766800000 + self.now, 1766800000 + self.now))

    def saving(self, text, seconds=0.3, now=EMPTIED):
        """The file emptied, or cut to `now`, and `text` written once so many seconds have been waited."""
        self.now += 1
        self.write(now)
        self.pending = (self.now + seconds, text)


class Bench(unittest.TestCase):

    def setUp(self):
        self.work = tempfile.mkdtemp(prefix='config-read-')
        self.config = os.path.join(self.work, 'config.xml')
        self.clock = Clock(self.config)
        xgs_config.time = self.clock

    def tearDown(self):
        xgs_config.time = time
        shutil.rmtree(self.work, ignore_errors=True)


class Helper(Bench):

    WHOLE = general({'offload': 1})

    def test_a_whole_file_is_read_once(self):
        self.clock.write(self.WHOLE)
        self.assertEqual(xgs_config.root(self.config).tag, 'opnsense')
        self.assertEqual(self.clock.waited, 0)

    def test_an_emptied_file_is_looked_at_again_until_it_is_whole(self):
        self.clock.saving(self.WHOLE)
        self.assertEqual(xgs_config.root(self.config).findtext('OPNsense/XGS/general/offload'), '1')
        self.assertAlmostEqual(self.clock.waited, 0.3)

    def test_a_file_cut_short_is_too(self):
        self.clock.saving(self.WHOLE, now=self.WHOLE[:len(self.WHOLE) // 2])
        self.assertEqual(xgs_config.root(self.config).findtext('OPNsense/XGS/general/offload'), '1')

    def test_one_that_stays_so_is_given_up(self):
        for text in (EMPTIED, self.WHOLE[:-3], 'not a configuration'):
            self.clock.write(text)
            self.clock.waited = 0.0
            self.assertIsNone(xgs_config.root(self.config))
            self.assertAlmostEqual(self.clock.waited, 5.0, delta=0.11)

    def test_the_caller_may_wait_for_less(self):
        self.clock.write(EMPTIED)
        self.assertIsNone(xgs_config.root(self.config, 2))
        self.assertAlmostEqual(self.clock.waited, 2.0, delta=0.11)

    def test_a_file_that_is_not_there_is_answered_at_once(self):
        self.assertIsNone(xgs_config.root(self.config))
        self.assertEqual(self.clock.waited, 0)

    def process(self, body):
        """A process of its own that works on the file, once it has said it is at it."""
        text = 'import fcntl, sys, time\npath = sys.argv[1]\n' + textwrap.dedent(body)
        child = subprocess.Popen([sys.executable, '-c', text, self.config], stdout=subprocess.PIPE, text=True)
        self.addCleanup(child.stdout.close)
        self.addCleanup(child.wait)
        self.addCleanup(child.kill)
        self.assertEqual(child.stdout.readline(), 'ready\n')
        return child

    def test_a_lock_over_a_whole_file_is_not_waited_for(self):
        """A page's action holds OPNsense's lock from its start, long before the file is written."""
        xgs_config.time = time
        self.clock.write(self.WHOLE)
        self.process('''
            with open(path, 'r+b') as handle:
                fcntl.flock(handle, fcntl.LOCK_EX)
                print('ready', flush=True)
                time.sleep(8)
            ''')
        began = time.monotonic()
        self.assertEqual(xgs_config.root(self.config).tag, 'opnsense')
        self.assertLess(time.monotonic() - began, 2)

    def test_a_process_that_saves_as_opnsense_does(self):
        """The file emptied, then written, both under its lock: a plain read meets it, the helper does not."""
        xgs_config.time = time
        self.clock.write(self.WHOLE)
        child = self.process('''
            with open(path, 'r+b') as handle:
                text = handle.read()
                print('ready', flush=True)
                while True:
                    fcntl.flock(handle, fcntl.LOCK_EX)
                    handle.seek(0)
                    handle.truncate(0)
                    handle.flush()
                    time.sleep(0.03)
                    handle.write(text[:40])
                    handle.flush()
                    time.sleep(0.03)
                    handle.write(text[40:])
                    handle.flush()
                    fcntl.flock(handle, fcntl.LOCK_UN)
                    time.sleep(0.03)
            ''')
        # It saves until this test has met three saves half done, or for 30 s: on a busy machine fifteen saves could
        # pass without one look of this process.
        met, answers, began = 0, set(), time.monotonic()
        while met < 3 and time.monotonic() - began < 30:
            self.assertIsNone(child.poll(), 'the process that saves has ended')
            with open(self.config, 'rb') as handle:
                met += not handle.read().rstrip().endswith(b'</opnsense>')
            root = xgs_config.root(self.config)
            answers.add(None if root is None else root.tag)
        self.assertGreater(met, 0, 'no save was met: the trial proves nothing')
        self.assertEqual(answers, {'opnsense'})


class Settings(Bench):
    """A setting that is not its default, asked while a save of the same configuration is under way."""

    def ask(self, name, settings, question):
        module = script(name)
        module.CONFIG = self.config
        self.clock.saving(general(settings))
        return question(module)

    def test_the_fast_paths_restart(self):
        """0 is "say so and nothing more": the default takes the coprocessor up again, and restarts the box."""
        self.assertEqual(self.ask('fastpath', {'fastpath_restart': 0}, lambda m: m.setting()), 0)
        self.assertEqual(self.ask('fastpath', {'fastpath_restart': 10}, lambda m: m.setting()), 10)

    def test_the_memory_errors_alert(self):
        self.assertEqual(self.ask('health', {'ecc_alert': 0}, lambda m: m.threshold()), 0)

    def test_the_watch_for_unusual_traffic(self):
        self.assertTrue(self.ask('anomaly', {'anomaly_watch': 1}, lambda m: m.enabled()))
        self.assertFalse(self.ask('anomaly', {'anomaly_watch': 0}, lambda m: m.enabled()))

    def test_cut_in_hardware(self):
        self.assertFalse(self.ask('hwdrop', {'cut_in_hardware': 0}, lambda m: m.enabled(self.config)))

    def test_cut_in_hardware_keeps_a_cut_waiting_two_seconds_at_most(self):
        self.clock.write(EMPTIED)
        self.assertTrue(script('hwdrop').enabled(self.config))
        self.assertAlmostEqual(self.clock.waited, 2.0, delta=0.11)

    def test_reporting(self):
        """Off is off, and a report the owner sends by themselves waits for nobody."""
        module = script('reporter')
        module.CONFIG, module.ROOT = self.config, ''
        for mode in ('off', 'automatic'):
            self.clock.saving(XML % '<OPNsense>\n<XGS>\n<reporting>\n<mode>%s</mode>\n</reporting>\n</XGS>\n</OPNsense>' % mode)
            self.assertEqual(module.settings()['mode'], mode)

    def test_the_ipsec_pages_names(self):
        """A connection and its child by the descriptions OPNsense keeps, not by their ends."""
        module = script('ipsec')
        module.CONFIG = self.config
        kept = XML % ('<OPNsense>\n<Swanctl>\n<Connections>\n<Connection uuid="c1">\n<description>Branch office</description>\n'
                      '</Connection>\n<Connection uuid="c2">\n<description/>\n</Connection>\n</Connections>\n<children>\n'
                      '<child uuid="k1">\n<description>Its network</description>\n</child>\n</children>\n</Swanctl>\n</OPNsense>')
        self.clock.saving(kept)
        self.assertEqual(module.descriptions(), {'c1': 'Branch office', 'k1': 'Its network'})
        self.clock.write(EMPTIED)
        self.assertEqual(module.descriptions(), {})
        os.unlink(self.config)
        self.assertEqual(module.descriptions(), {})

    def test_a_reports_names_are_withheld(self):
        module = script('reporter')
        module.CONFIG, module.ROOT = self.config, ''
        module.run = lambda argv, timeout=10: ''
        module.read = lambda p, limit=None: ''
        self.clock.saving(XML % '<system>\n<hostname>gatehouse</hostname>\n<domain>branch.example.net</domain>\n</system>')
        self.assertEqual(module.Scrubber()('gatehouse.branch.example.net: gatehouse said so'), '<withheld>: <withheld> said so')


class Portal(Bench):
    """cp_users.py: a zone of the Captive Portal in hardware, one client in it."""

    ZONES = ('  <OPNsense>\n    <captiveportal>\n      <zones>\n        <zone>\n          <enabled>1</enabled>\n'
             '          <zoneid>0</zoneid>\n          <description>Guests</description>\n        </zone>\n      </zones>\n'
             '    </captiveportal>\n    <XGS>\n      <general>\n        <cp_hardware>%d</cp_hardware>\n      </general>\n'
             '    </XGS>\n  </OPNsense>')
    LISTED = 'a4:c000020a=1'

    def setUp(self):
        super().setUp()
        cu = self.cu = script('cp_users')
        cu.CONFIG = self.config
        cu.STATE_DIR = self.work
        for name, file in (('STATE', 'users.json'), ('ZONES', 'zones.json'), ('COUNTS', 'hw-counts.json'),
                           ('STATUS', 'status.json'), ('LOCK', 'lock')):
            setattr(cu, name, os.path.join(self.work, file))
        self.table, self.written, self.excluded, self.said = '', [], [], []
        cu.driver = lambda: (cu.OIDS[0], 'live users\n' + self.table)
        cu.sessions = lambda: {(0, 'a'): {'ip': '192.0.2.10', 'ips': {'192.0.2.10'}}}
        cu.pf_table = lambda zoneid: {'192.0.2.10'}
        cu.log = self.said.append

        class Overlay:
            sync = staticmethod(lambda: {'on': True})
            status = staticmethod(lambda: {'on': True})
        cu.cp_overlay = Overlay

        class Done:
            returncode, stdout, stderr = 0, '', ''

        def run(argv, **kw):
            if argv[0] == '/sbin/sysctl':
                self.table = argv[1].split('=', 1)[1].replace(' ', '\n')
                self.written.append(self.table)
            else:
                self.excluded.append(argv)
            return Done

        class Subprocess:
            SubprocessError = subprocess.SubprocessError
        Subprocess.run = staticmethod(run)
        cu.subprocess = Subprocess
        cu.time = self.clock

    def zones(self):
        with open(self.cu.ZONES, encoding='utf-8') as handle:
            return [(z['name'], z['where']) for z in json.load(handle)['zones']]

    def test_a_save_under_way_leaves_the_clients_in_hardware(self):
        self.clock.write(XML % self.ZONES % 1)
        users = self.cu.Users()
        users.once()
        self.assertEqual((self.written, self.zones()), ([self.LISTED], [('Guests', 'hardware')]))
        self.clock.saving(XML % self.ZONES % 1)
        users.once()
        self.assertEqual((self.written, self.zones()), ([self.LISTED], [('Guests', 'hardware')]))
        self.assertEqual(len(self.excluded), 1, 'the zones moved')

    def test_its_settings_wait_by_themselves(self):
        self.clock.saving(XML % self.ZONES % 1)
        on, zones = self.cu.settings()
        self.assertEqual((on, len(zones)), (True, 1))

    def test_a_file_that_stays_empty_changes_nothing_and_is_read_again(self):
        self.clock.write(XML % self.ZONES % 1)
        users = self.cu.Users()
        users.once()
        self.clock.now += 1
        self.clock.write(EMPTIED)
        users.once()
        self.assertEqual((users.on, self.written, self.zones()), (True, [self.LISTED], [('Guests', 'hardware')]))
        # whole again within the same second, its time the same: it is read all the same
        at = os.stat(self.config).st_mtime
        self.clock.write(XML % self.ZONES % 0)
        os.utime(self.config, (at, at))
        users.once()
        self.assertEqual((users.on, self.written[-1], self.zones()), (False, '', [('Guests', 'host')]))

    def test_the_first_look_with_nothing_known(self):
        self.table = self.LISTED
        self.clock.write(EMPTIED)
        users = self.cu.Users()
        summary = users.once()
        self.assertEqual(self.cu.message(summary, users),
                         'Captive Portal clients in hardware: config.xml could not be read, nothing changed')
        self.assertEqual((self.written, self.excluded, os.path.exists(self.cu.ZONES)), ([], [], False))

    def test_a_minutes_watch_goes_on_until_it_is_read(self):
        self.clock.saving(XML % self.ZONES % 1, seconds=12)
        minute(self.cu)
        self.assertEqual((self.written, self.zones()), ([self.LISTED], [('Guests', 'hardware')]))
        with open(self.cu.STATUS, encoding='utf-8') as handle:
            self.assertEqual(json.load(handle)['message'],
                             'Captive Portal clients in hardware: 1 zone in hardware, 1 client listed')

    def test_switched_off_the_watch_ends_as_before(self):
        self.clock.write(XML % self.ZONES % 0)
        self.table = self.LISTED
        minute(self.cu)
        self.assertEqual((self.written, self.clock.waited), ([''], 0))


class Lists(Bench):
    """lists_cut.py: a list watched, its record kept from the run before."""

    TEXT = general({'cut_lists': 'aaaa-1'}, more='    <Firewall>\n      <Alias>\n        <aliases>\n          <alias uuid="aaaa-1">\n'
                   '            <enabled>1</enabled>\n            <name>blocked</name>\n          </alias>\n        </aliases>\n'
                   '      </Alias>\n    </Firewall>\n')

    def setUp(self):
        super().setUp()
        lc = self.lc = script('lists_cut')
        lc.CONFIG, lc.STATE_DIR, lc.STATUS = self.config, self.work, os.path.join(self.work, 'status.json')
        lc.table_entries = lambda name: {'203.0.113.7/32'}
        lc.log = lambda message: None
        self.asked = []

        class Done:
            returncode, stdout = 0, ''

        class Subprocess:
            SubprocessError = subprocess.SubprocessError
            run = staticmethod(lambda argv, **kw: self.asked.append(argv) or Done)
        lc.subprocess = Subprocess
        lc.hwdrop.drop_addresses = lambda match: 0
        self.clock.write(self.TEXT)
        lc.run()
        self.asked.clear()

    def kept(self):
        return sorted(name for name in os.listdir(self.work) if name.endswith('.json'))

    def test_a_save_under_way_keeps_the_lists_records(self):
        before = self.kept()
        self.assertEqual(before, ['blocked.json', 'status.json', 'virusprot.json'])
        self.clock.saving(self.TEXT)
        out = self.lc.run()
        self.assertEqual((out['watched'], out['flood'], self.kept(), self.asked), (['blocked'], ['virusprot'], before, []))

    def test_the_flood_tables_wait_by_themselves(self):
        """Asked after the lists in one look, whose wait would hide it."""
        self.clock.saving(self.TEXT)
        self.assertEqual(self.lc.flood_tables(self.config), ['virusprot'])

    def test_a_file_that_stays_empty_looks_at_no_list_and_forgets_none(self):
        before = self.kept()
        with open(self.lc.STATUS, encoding='utf-8') as handle:
            status = handle.read()
        self.clock.write(EMPTIED)
        self.assertEqual(self.lc.run(), {'message': 'cut when listed: config.xml could not be read, no list looked at', 'cut': 0})
        with open(self.lc.STATUS, encoding='utf-8') as handle:
            self.assertEqual((self.kept(), handle.read()), (before, status))


class Fingerprints(Bench):
    """ja4_cut.py: a TLS fingerprint listed and Suricata's drops cut, both watched since the run before."""

    JA4 = 't13d3113h2_e8f1e7e78f70_b26ce05bbdd6'
    TEXT = general({'cut_ja4': JA4, 'cut_ips_drops': 1},
                   more='    <IDS>\n      <general>\n        <enabled>1</enabled>\n        <mode>netmap</mode>\n        <eveLog>\n'
                        '          <tls>\n            <enable>1</enable>\n            <custom>ja4</custom>\n          </tls>\n'
                        '        </eveLog>\n      </general>\n    </IDS>\n')

    def setUp(self):
        super().setUp()
        jc = self.jc = script('ja4_cut')
        jc.CONFIG, jc.STATE_DIR = self.config, self.work
        jc.EVE = os.path.join(self.work, 'eve.json')
        jc.STATUS, jc.LOCK = os.path.join(self.work, 'status.json'), os.path.join(self.work, 'lock')
        jc.SCOPES = os.path.join(self.work, 'rule-scopes.json')
        jc.log = lambda message: None
        jc.time = self.clock
        with open(jc.EVE, 'w', encoding='utf-8') as handle:
            handle.write('{"event_type":"flow"}\n' * 10)
        self.clock.write(self.TEXT)
        first = jc.Watch()
        first.once()
        first.save()
        self.record = {k: first.status[k] for k in ('listed', 'offset', 'drops_since')}
        self.assertEqual(self.record['listed'], [self.JA4])

    def still(self, status):
        self.assertEqual({k: status.get(k) for k in self.record}, self.record)

    def test_a_save_under_way(self):
        self.clock.saving(self.TEXT)
        watch = self.jc.Watch()
        summary = watch.once()
        self.assertEqual((summary['listed'], 'error' in summary), (1, False))
        self.still(watch.status)

    def test_the_drops_setting_waits_by_itself(self):
        """Asked after the fingerprints in one look, whose wait would hide it."""
        self.clock.saving(self.TEXT)
        self.assertTrue(self.jc.drops_setting())

    def test_the_first_look_at_a_file_that_stays_empty(self):
        self.clock.write(EMPTIED)
        watch = self.jc.Watch()
        summary = watch.once()
        self.assertEqual(watch.message(summary), 'cut by TLS fingerprint: config.xml could not be read')
        self.still(watch.status)

    def test_a_later_look_goes_by_what_it_knew(self):
        watch = self.jc.Watch()
        watch.once()
        self.clock.now += 1
        self.clock.write(EMPTIED)
        summary = watch.once()
        self.assertEqual((summary['listed'], watch.listed, watch.drops), (1, [self.JA4], True))
        self.still(watch.status)
        at = os.stat(self.config).st_mtime
        self.clock.write(general({'cut_ja4': ''}))
        os.utime(self.config, (at, at))
        watch.once()
        self.assertEqual((watch.listed, watch.drops), ([], False))

    def test_a_minutes_watch_goes_on_until_it_is_read(self):
        self.clock.saving(self.TEXT, seconds=12)
        minute(self.jc)
        with open(self.jc.STATUS, encoding='utf-8') as handle:
            status = json.load(handle)
        self.still(status)
        self.assertEqual(status['last']['listed'], 1)

    def test_the_rules_scopes_say_why_they_are_not_read(self):
        self.clock.write(EMPTIED)
        self.assertEqual(self.jc.refresh_scopes(), {'message': 'rule scopes: not read - config.xml could not be read'})


class Poe(Bench):
    """poe.py: port 12 switched off by the owner, port 11 held to 15.4 W, and the controller as told."""

    TEXT = general({'poe_off': '12', 'poe_af': '11'})

    def setUp(self):
        super().setUp()
        poe = self.poe = script('poe')
        poe.CONFIG = self.config
        poe.family = lambda: 'armada'
        poe.log = lambda message: None
        poe.time = self.clock
        self.sent, self.said, self.asked = [], [], 0
        poe.log = self.said.append
        self.busy = ()                          # the asks, by their number, that find the console taken
        self.deaf = 0                           # how many commands the controller takes and does not follow
        self.on, self.limit = {'11': True, '12': False}, {'11': 'AF', '12': 'AT'}
        poe.coprocessor = self.coprocessor

    BUSY = 'the coprocessor\'s console is busy with another command'

    def coprocessor(self, seconds, command):
        self.asked += 1
        if self.asked in self.busy:
            return '', self.BUSY
        if command != 'xgs-poe -e':
            self.sent.append(command)
            if self.deaf:
                self.deaf -= 1
                return '', ''
            for port, to in re.findall(r'xgs-poe -p (\d+) -o (ON|OFF)', command):
                self.on[port] = to == 'ON'
            for port, to in re.findall(r'xgs-poe -p (\d+) -a (AT|AF)', command):
                self.limit[port] = to
            return '', ''
        width = 16
        lines = ['Port Label|' + ''.join(key.rjust(width - 1) + '|' for key in self.poe.PORT_KEYS[1:])]
        for port in ('11', '12'):
            row = ['no', 'no', 'Open Circuit' if self.on[port] else 'Unknown', '0', 'low', self.limit[port], '0', '54', '0']
            lines.append(port.rjust(len('Port Label')) + ' ' + ''.join(cell.rjust(width - 1) + ' ' for cell in row))
        return '\n'.join(lines) + '\n', ''

    def test_the_stand_in_is_read_as_the_tool_is(self):
        self.clock.write(self.TEXT)
        ports = self.poe.read()['ports']
        self.assertEqual([(p['label'], p['switched_off'], p['kept_off'], p['kept_af'], p['limit_w']) for p in ports],
                         [('11', False, False, True, 'AF'), ('12', True, True, False, 'AT')])

    def test_a_save_under_way_switches_nothing_on(self):
        self.clock.saving(self.TEXT)
        self.assertEqual((self.poe.apply()['changed'], self.sent), ([], []))

    def test_a_file_that_stays_empty_switches_nothing(self):
        self.clock.write(EMPTIED)
        for answer in (self.poe.apply(), self.poe.cycle('12')):
            self.assertEqual((answer['error'], self.sent),
                             ('config.xml could not be read, and with it what is set for each port', []))

    def test_the_boots_run_asks_again(self):
        self.on['12'] = True                    # as the controller starts
        self.clock.saving(self.TEXT, seconds=12)
        self.assertEqual((self.poe.apply(tries=9)['changed'], self.sent), (['12 off'], ['xgs-poe -p 12 -o OFF']))

    def test_what_the_owner_set_is_applied_as_before(self):
        self.on, self.limit = {'11': False, '12': True}, {'11': 'AT', '12': 'AF'}
        self.clock.write(self.TEXT)
        self.assertEqual(sorted(self.poe.apply()['changed']), ['11 af', '11 on', '12 at', '12 off'])
        self.assertEqual((self.on, self.limit), ({'11': True, '12': False}, {'11': 'AF', '12': 'AT'}))
        self.assertEqual(self.said, ['port %s, as XGS: Ports has it; it reads %s' % line for line in (
            ('11 limited to AF', 'AF'), ('12 limited to AT', 'AT'), ('11 switched on', 'Open Circuit'), ('12 switched off', 'Unknown'))])

    OFF = 'xgs-poe -p 12 -o OFF'

    def test_a_command_the_console_refused_is_given_again(self):
        # Behind a recovery on an XGS 136 on 2026-12-30: the look answered, then the console was the management link's
        # for some seconds, so the command and the look after it found it taken. The port stayed on, and the log said
        # it had been switched off.
        self.on['12'], self.busy = True, (2, 3)
        self.clock.write(self.TEXT)
        waited = self.clock.waited
        answer = self.poe.apply(tries=9)
        self.assertEqual((answer['changed'], answer['error'], self.sent, self.on['12']), (['12 off'], '', [self.OFF], False))
        self.assertEqual(self.clock.waited - waited, 20)
        self.assertEqual(self.said, ['port 12 switched off, as XGS: Ports has it; it reads Unknown'])

    def test_a_press_the_console_refused_says_so(self):
        self.on['12'], self.busy = True, (2,)
        self.clock.write(self.TEXT)
        answer = self.poe.apply()
        self.assertEqual((answer['changed'], answer['error'], self.sent, self.on['12']), ([], self.BUSY, [], True))
        self.assertEqual(self.said, ['port 12 NOT switched off, as XGS: Ports has it: ' + self.BUSY])

    def test_no_look_at_the_end_says_nothing_was_changed(self):
        self.on['12'], self.busy = True, (3,)
        self.clock.write(self.TEXT)
        answer = self.poe.apply()
        self.assertEqual((answer['changed'], answer['error'], self.sent), ([], self.BUSY, [self.OFF]))
        self.assertEqual(self.said, ['port 12 NOT switched off, as XGS: Ports has it: ' + self.BUSY])

    def test_a_port_that_stays_on_is_switched_off_again(self):
        self.on['12'], self.deaf = True, 2
        self.clock.write(self.TEXT)
        self.assertEqual((self.poe.apply(tries=9)['changed'], self.sent, self.on['12']), (['12 off'], [self.OFF] * 3, False))

    def test_it_ends_with_the_last_of_its_tries(self):
        self.on['12'], self.deaf = True, 99
        self.clock.write(self.TEXT)
        self.assertEqual((self.poe.apply(tries=4)['changed'], self.sent, self.on['12']), ([], [self.OFF] * 4, True))
        self.assertEqual(self.said, ['port 12 NOT switched off, as XGS: Ports has it: its power reads Open Circuit'])

    def test_a_limit_the_console_refused_is_set_again(self):
        self.limit['11'], self.busy = 'AT', (2, 3)
        self.clock.write(self.TEXT)
        self.assertEqual((self.poe.apply(tries=9)['changed'], self.sent, self.limit['11']),
                         (['11 af'], ['xgs-poe -p 11 -a AF'], 'AF'))

    def test_a_limit_the_tool_took_is_not_set_over_and_over(self):
        # each time takes the power of a device on the port for a second or two
        self.limit['11'], self.deaf = 'AT', 99
        self.clock.write(self.TEXT)
        self.assertEqual((self.poe.apply(tries=9)['changed'], self.sent), ([], ['xgs-poe -p 11 -a AF'] * 2))
        self.assertEqual(self.said, ['port 11 NOT limited to AF, as XGS: Ports has it: its limit reads AT'])
        # nor beside a port that is still to be switched off
        self.on['12'], self.sent = True, []
        self.poe.apply(tries=3)
        self.assertEqual(self.sent, ['xgs-poe -p 11 -a AF; ' + self.OFF, 'xgs-poe -p 11 -a AF', self.OFF, self.OFF])


@unittest.skipUnless(shutil.which('php'), 'no php here')
class ByConfigInc(unittest.TestCase):
    """The two readers that are PHP inside a shell script, with a config.inc that gives an array as OPNsense's
    does."""

    def setUp(self):
        self.work = tempfile.mkdtemp(prefix='config-read-')
        self.addCleanup(shutil.rmtree, self.work, ignore_errors=True)

    def php(self, path, config):
        """The PHP of the file's one `php -r` that reads the configuration, run with that configuration."""
        with open(os.path.join(ROOT, path), encoding='utf-8') as handle:
            code = [c for c in re.findall(r"/usr/local/bin/php -r '([^']*)'", handle.read()) if 'config' in c]
        self.assertEqual(len(code), 1, path)
        with open(os.path.join(self.work, 'config.inc'), 'w', encoding='utf-8') as handle:
            handle.write('<?php\n$config = json_decode(<<<\'JSON\'\n%s\nJSON\n, true);\n' % json.dumps(config))
        done = subprocess.run(['php', '-d', 'include_path=' + self.work, '-d', 'display_errors=stderr', '-r', code[0]],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.stderr, '')
        return done.returncode, done.stdout

    def test_reload_sh_names_every_interface_to_configure(self):
        interfaces = {
            'lan': {'if': 'bridge0', 'ipaddr': '192.0.2.1', 'subnet': '24'}, 'wan': {'if': 'npup1', 'ipaddr': 'dhcp'},
            'opt1': {'if': 'npup2'}, 'opt2': {'if': 'vlan01', 'ipaddr': '198.51.100.1'}, 'opt3': {'if': 'mvmgmt0', 'ipaddr': ''},
            'opt4': {'if': 'igc0', 'ipaddr': '203.0.113.1'}, 'opt5': '', 'lo0': {'if': 'lo0', 'ipaddr': '127.0.0.1'}}
        self.assertEqual(self.php('contrib/npuep/reload.sh', {'interfaces': interfaces}),
                         (0, 'lan bridge0 192.0.2.1\nwan npup1 dhcp\nopt1 npup2 \nopt2 vlan01 198.51.100.1\nopt3 mvmgmt0 \n'))
        self.assertEqual(self.php('contrib/npuep/reload.sh', {}), (0, ''))

    def test_the_poe_hook_runs_only_where_a_list_is_set(self):
        hook = 'src/etc/rc.syshook.d/start/66-xgs-poe'
        for general_, want in (({'poe_off': '12', 'poe_af': ''}, 0), ({'poe_off': '', 'poe_af': '11'}, 0),
                               ({'poe_off': '', 'poe_af': ''}, 1), ({}, 1)):
            self.assertEqual(self.php(hook, {'OPNsense': {'XGS': {'general': general_}}}), (want, ''), general_)
        self.assertEqual(self.php(hook, {}), (1, ''))


class Readers(unittest.TestCase):
    """Who reads config.xml by itself, and why that does no harm. A new reader asks xgs_config.root(), or
    OPNsense's own config.inc from PHP and shell: both wait for a save."""

    ALONE = {
        'src/opnsense/scripts/xgs/xgs_config.py': 'the helper',
        'src/opnsense/scripts/xgs/bootscreen.py': "only compared with the factory's, as a boot begins and nothing saves it yet",
        'src/opnsense/scripts/xgs/count.py': 'nothing is sent that day',
        'src/opnsense/scripts/xgs/cp_overlay.py': 'nothing is changed; asked again in two seconds',
        'src/opnsense/scripts/xgs/failclose.py': 'the knob is left as it is; asked again in two seconds',
        'src/opnsense/scripts/xgs/gw_probe.py': 'no look at the gateways that minute, its state kept',
        'src/opnsense/scripts/xgs/ids_mtu.py': 'a warning left out',
        'src/opnsense/scripts/xgs/portmap.py': "the interfaces' names left out of the page once",
        'src/opnsense/scripts/xgs/status.py': "the Intrusion Detection's line left out of the page once",
        'src/opnsense/scripts/xgs/watchdog.sh': 'its own wait, tools/test-watchdog.py',
        'src/opnsense/scripts/xgs/assign.php': 'its copy of the file, made once, at a first start, before any page is served',
        'src/opnsense/scripts/xgs/defaults.php': "OPNsense's own reader; what it reads by itself are the backups",
    }
    READS = re.compile(r'ET\.parse\(|ET\.fromstring\(|simplexml_load_file\(|/conf/config\.xml(?!\.)(?=["\'\s)]|$)')

    def test_every_reader_is_known(self):
        found = set()
        for top in ('src', 'install', 'contrib/npuep', 'contrib/octep'):
            for folder, _, names in os.walk(os.path.join(ROOT, top)):
                for name in names:
                    path = os.path.relpath(os.path.join(folder, name), ROOT).replace(os.sep, '/')
                    if path.endswith(('.py', '.php', '.inc', '.sh')) or '/rc.syshook.d/' in path:
                        with open(os.path.join(ROOT, path), encoding='utf-8', errors='replace') as handle:
                            code = re.sub(r'(?s)"""[\s\S]*?"""|/\*.*?\*/', '', handle.read())
                        lines = [line for line in code.splitlines() if not line.lstrip().startswith(('#', '//', 'CONFIG ='))]
                        if self.READS.search('\n'.join(lines)):
                            found.add(path)
        self.assertEqual(sorted(found - set(self.ALONE)), [], 'reads config.xml by itself: ask xgs_config.root(), or '
                         'config.inc from PHP and shell, or say in ALONE what it does when the file is being saved')
        self.assertEqual(sorted(set(self.ALONE) - found), [], 'named in ALONE and reads it no more')


if __name__ == '__main__':
    unittest.main(verbosity=1)
