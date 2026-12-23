<?php

/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 * Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
 * this file and every work made from it or from any part of it, whole or in excerpt: a port, a
 * translation into any human or programming language, a rewording, a restructuring or a rewrite,
 * and anything an automated system - a machine-learning model, a code or text generator - produces
 * with this file or any part of it as its input. Each such work keeps these lines and the
 * BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
 * rewording these lines, or presenting such a work without them, infringes the author's copyright.
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions are met:
 *
 * 1. Redistributions of source code must retain the above copyright notice,
 *    this list of conditions and the following disclaimer.
 *
 * 2. Redistributions in binary form must reproduce the above copyright
 *    notice, this list of conditions and the following disclaimer in the
 *    documentation and/or other materials provided with the distribution.
 *
 * THIS SOFTWARE IS PROVIDED ``AS IS'' AND ANY EXPRESS OR IMPLIED WARRANTIES,
 * INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY
 * AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE
 * AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY,
 * OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
 * SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
 * INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
 * CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
 * ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
 * POSSIBILITY OF SUCH DAMAGE.
 */

/*
 * The plugin hooks, which is how this package reaches OPNsense without editing any of its files.
 *
 * plugins_scan() picks up every file in this directory and calls the functions named after it, so
 * everything here is discovered rather than registered. That matters for an out-of-tree package:
 * nothing it does can be undone by an OPNsense update, and nothing an update does has to be
 * re-applied here.
 *
 * Only hooks with something real to do are present. There is an 'ipsec' configure hook available -
 * plugins_configure('ipsec') is fired whenever OPNsense reconfigures IPsec - and it is deliberately
 * not taken yet, because the driver does not advertise IPSEC_OFFLOAD and a hook that did nothing
 * would read like a feature.
 */

/*
 * The allowed router advertisement senders (XGS: Settings, ra_allowed): the link-local addresses in
 * $list - separated by spaces, commas or semicolons - each in its short form, once, and what is not a
 * link-local IPv6 address (fe80::/10) apart, to be named and left out.
 */
function xgs_ra_allowed(string $list): array
{
    $ok = [];
    $refused = [];
    foreach (preg_split('/[\s,;]+/', trim($list), -1, PREG_SPLIT_NO_EMPTY) as $item) {
        $bin = @inet_pton($item);
        if ($bin !== false && strlen($bin) === 16 && ord($bin[0]) === 0xfe && (ord($bin[1]) & 0xc0) === 0x80) {
            $ok[inet_ntop($bin)] = true;
        } else {
            $refused[] = $item;
        }
    }
    return [array_keys($ok), $refused];
}

function xgs_firewall($fw)
{
    /*
     * Discard every offloaded flow, because the ruleset those flows were authorised under is being
     * replaced.
     *
     * This hook is the only one that covers every reload. plugins_firewall($fw) is called from
     * inside filter_configure_sync(), which is where all ten reload paths converge - the GUI, the
     * API, three calls during rc.bootup, a WAN lease renewal through rc.newwanip, a routing change
     * - so there is nothing to register and nothing an OPNsense update can undo. Hooking the
     * individual callers instead would miss nine of them, and a missed reload is a hole rather than
     * a slow path: the coprocessor would keep forwarding under a ruleset that no longer exists.
     *
     * It fires BEFORE pfctl -f, which is the right side to be on. The table is discarded while the
     * old ruleset is still live, so between here and the load the host filters every frame with the
     * old rules - correct, just slower. A post-load hook would leave the new ruleset live with the
     * hardware still holding flows the old one permitted, and that window is the hole itself.
     *
     * One sysctl per family, write-only and taking no operand: the driver owns the revision, posts
     * the command, and reports what happened in its counters. Nothing here opens the write gate,
     * stages a command or sequences three separate writes - see docs/octep/ruleset-reload.md for why
     * that shape was rejected. The OCTEON TX appliance has octep and the ARMADA one has npuep; a box
     * has at most one, and the write to the absent driver is a no-op.
     *
     * Muted, and the result ignored on purpose. There may be no coprocessor: the module may not be
     * loaded, may have declined to attach, or - the common case for the first of a boot's three
     * reloads - may not have handshaken yet. All of those are normal, and a hook that logged them
     * would log once per reload forever.
     *
     * Contributes no rules, so $fw is returned untouched.
     */
    mwexecf('/sbin/sysctl -q %s=1', ['dev.octep.0.rpc.fw_rev_bump'], true);
    mwexecf('/sbin/sysctl -q %s=1', ['dev.npuep.0.flow.fw_rev_bump'], true);

    /*
     * The management link to the coprocessor (issue 374): mvmgmt0 on the XGS 136, oxmgmt0 on the
     * XGS 3300 since 2026-10-23. A point-to-point link over PCIe with a fixed link-local pair,
     * 169.254.254.1 at this end and .2 at the coprocessor, assigned as an OPNsense interface
     * (scripts/npuctl/mgmt-link.sh). Without a rule the default deny drops everything the
     * coprocessor sends in - measured: its echo requests arrived and were logged as blocked
     * while the host's own went through. Two rules, on whichever interface key carries the link:
     * ICMP, and TCP 22 for the coprocessor's sshd, both from the coprocessor's address to this
     * host alone; and since 2026-10-28 its log, port 514, redirected to syslog-ng (below).
     * Nothing is forwarded, nothing else enters, and a machine with no such assignment gets no
     * rule at all.
     *
     * A rule this hook cannot register must not stop the ruleset from loading. The hook runs
     * inside filter_configure_sync(), so an error escaping it ends the whole reload - and at boot,
     * rc.bootup's, which leaves the machine at a single-user prompt (issue 969). The link's rules
     * are left out instead, and why is logged.
     */
    /*
     * IPv6 router advertisements only from allowed senders (plan 01, package 3.3; XGS: Settings): on
     * each interface ra_guard names, ICMPv6 type 134 passes from the link-local addresses ra_allowed
     * lists and is blocked, and logged, from any other - so a host on the network cannot make itself
     * its router. Priority 0, ahead of OPNsense's own RFC 4890 rules (filter.lib.inc, priority 1),
     * which pass any link-local sender's. By address: pf has no rule on a sender's MAC. A rule that
     * cannot be registered is left out and logged, as the management link's are below, so the
     * reload goes on.
     */
    $xg = config_read_array('OPNsense')['XGS']['general'] ?? [];
    $guard = array_values(array_filter(explode(',', (string)($xg['ra_guard'] ?? ''))));
    if (!empty($guard)) {
        [$allowed, $refused] = xgs_ra_allowed((string)($xg['ra_allowed'] ?? ''));
        if (!empty($refused)) {
            syslog(LOG_WARNING, 'xgs: allowed router advertisement senders, not link-local and left out: ' .
                implode(', ', $refused));
        }
        foreach ($guard as $key) {
            try {
                $ra = ['interface' => $key, 'direction' => 'in', 'ipprotocol' => 'inet6',
                    'protocol' => 'ipv6-icmp', 'icmp6-type' => '134', 'quick' => true];
                if (!empty($allowed)) {
                    $fw->registerFilterRule(0, ['from' => implode(',', $allowed), 'statetype' => 'keep',
                        'descr' => 'XGS: router advertisements from the allowed senders'], $ra);
                }
                $fw->registerFilterRule(0, ['type' => 'block', 'log' => true,
                    'descr' => 'XGS: router advertisements from any other sender'], $ra);
            } catch (\Throwable $e) {
                syslog(LOG_ERR, 'xgs: the router advertisement rules for ' . $key . ' were left out: ' .
                    $e->getMessage());
            }
        }
    }

    foreach (config_read_array('interfaces') as $key => $intf) {
        if (empty($intf['if']) || !in_array($intf['if'], ['mvmgmt0', 'oxmgmt0'], true) ||
            empty($intf['enable'])) {
            continue;
        }
        try {
            $baserule = [
                'interface' => $key,
                'direction' => 'in',
                'ipprotocol' => 'inet',
                'from' => '169.254.254.2',
                'to' => '(self)',
                'quick' => true,
                'log' => !isset(config_read_array('syslog')['nologdefaultpass']),
                'descr' => 'allow the coprocessor on the management link',
            ];
            $fw->registerFilterRule(1, ['protocol' => 'icmp'], $baserule);
            $fw->registerFilterRule(1, ['protocol' => 'tcp', 'to_port' => 22], $baserule);
            /*
             * The coprocessor's own log (2026-10-28, scripts/xgs/npu-log.sh): its forwarder sends
             * every line to this end, port 514 - by TCP, and by UDP while TCP is refused. syslog-ng
             * cannot listen on 169.254.254.1 itself: it starts before the interfaces have their
             * addresses, and one source that cannot bind stops it whole. So it listens on
             * 127.0.0.1:5140 (etc/syslog-ng.conf.d/xgs-coprocessor.conf), and the link's port 514
             * is redirected there, from the coprocessor's address alone - the way a transparent
             * proxy is reached.
             *
             * OPNsense 26.7.3 renamed registerForwardRule() to registerDestinationNatRule() and
             * keeps the old name only until 27.1, while OPNsense 26.7 itself - the images' - has
             * only the old one. So the redirect goes through whichever this OPNsense has (issue
             * 969); tools/test-firewall-hook.py holds the hook to both, and to 27.1.
             */
            $rdr = method_exists($fw, 'registerDestinationNatRule') ? 'registerDestinationNatRule' :
                'registerForwardRule';
            $fw->$rdr(1, [
                'interface' => $key,
                'ipprotocol' => 'inet',
                'protocol' => 'tcp/udp',
                'from' => '169.254.254.2',
                'to' => '169.254.254.1',
                'to_port' => '514',
                'target' => '127.0.0.1',
                'local-port' => '5140',
                /* "rdr pass": no filter rule needed. A string, as OPNsense's own: true compares
                   equal to its 'rule' and is dropped (measured 2026-10-28, the rule came out
                   without pass) */
                'pass' => 'pass',
                'descr' => 'the coprocessor\'s log to syslog-ng',
            ]);
        } catch (\Throwable $e) {
            syslog(LOG_ERR, 'xgs: the management link\'s rules were left out: ' . $e->getMessage());
        }
        break;
    }

    return $fw;
}

function xgs_configure()
{
    /*
     * At boot, once OPNsense has configured its interfaces: give the coprocessor its end of the
     * management link. The coprocessor's root filesystem is read-only and forgets every
     * address at its reset, and nothing on its side knows the pair, so this host tells it over
     * the console - the one path that exists before the link carries anything. The hook that
     * loads the driver has already brought mvmgmt0 up (07-npuep); this is the other half.
     */
    return [
        'bootup' => ['xgs_mgmt_link_bootup'],
        'ipsec' => ['xgs_ipsec_configure'],
    ];
}

function xgs_ipsec_configure($verbose = false)
{
    /*
     * XGS: Settings' additions to OPNsense's swanctl.conf (plan 01, package 3.4): swanctl/conf.d/xgs.conf,
     * which swanctl.conf includes, naming connections and children by their uuids - written again here,
     * each time OPNsense configures IPsec, so a child added or taken away is never left out of it nor
     * named by it. OPNsense has written swanctl.conf and reloaded strongSwan by then
     * (ipsec_configure_do; the plugins are configured in their files' order), so strongSwan is
     * reloaded once more when, and only when, this file changed. Never fails the configure.
     */
    $f = '/usr/local/etc/swanctl/conf.d/xgs.conf';
    $before = @file_get_contents($f);
    try {
        (new \OPNsense\Core\Backend())->configdRun('template reload OPNsense/XGS');
    } catch (\Throwable $e) {
        syslog(LOG_ERR, 'xgs: swanctl/conf.d/xgs.conf not written: ' . $e->getMessage());
        return;
    }
    if (@file_get_contents($f) !== $before && isvalidpid('/var/run/charon.pid')) {
        mwexecfb('/usr/local/etc/rc.d/strongswan onereload');
    }
}

function xgs_mgmt_link_bootup()
{
    /*
     * In the background on both families, rather than holding the boot (mwexecfb, daemon(8); there
     * is no mwexec_bg on 26.7 - its call stopped this hook once). The XGS 3300's link is started by
     * the script once its coprocessor is ready, which can be a minute after this runs; and on both
     * the script waits for the console's lock and tells the coprocessor again until it answers over
     * the link (#1010) - the XGS 136's, told here and now until then, went once and blind.
     */
    mwexecfb('/usr/local/opnsense/scripts/npuctl/mgmt-link.sh coprocessor');
}

function xgs_devices()
{
    /*
     * The front ports, as a device class.
     *
     * No 'function' and no 'names' key, which is what keeps this safe: interfaces.inc skips an
     * entry without them when it creates or reloads devices, and list_assign_options.php only adds
     * entries that carry 'names'. So nothing here invents an interface or changes the assignment
     * list - these ports are real hardware that the driver brings up, not something OPNsense makes.
     *
     * What it does do is set spoofmac false. A MAC written to a front port goes to the coprocessor
     * as a NetAgent attribute and becomes that port's hardware filter, and a filter that does not
     * match the traffic silently drops every frame - measured, and it looks exactly like a dead
     * cable. Declining the capability is better than leaving a switch in the GUI that breaks a
     * port.
     *
     * And every device the two drivers make is volatile, as OPNsense's own VLANs, LAGGs and USB NICs
     * are: a device that is not there at every boot. The front ports, the management link to the
     * coprocessor (oxmgmt0, mvmgmt0 - install.sh assigns it) and the inspector's port (oxips0) exist
     * only once the coprocessor is up, and rc.bootup asks for an interface assignment when a device
     * it does not take as volatile is missing: on the console, and when nobody presses a key in time
     * it makes one itself and writes it to config.xml. Measured on the second XGS 3300 (2026-11-06),
     * one boot with the driver held off by a device hint and the front ports volatile but not
     * oxmgmt0: "Default interfaces not found", nobody at the console, and config.xml was left with
     * lan on igb0 and nothing else assigned - the WAN, the front ports and MGMT gone. console.inc's
     * is_interface_mismatch() is the one place OPNsense reads the key. The second entry has the form
     * of OPNsense's own for USB NICs and tunnels, a pattern and nothing else, so the ARMADA ports'
     * MAC setting stays as it was.
     */
    return [[
        'pattern' => '^oxp[0-9]',
        'configurable' => true,
        'spoofmac' => false,
        'volatile' => true,
        'type' => 'xgs',
        'descr' => gettext('XGS front port'),
    ], [
        'pattern' => '^npup[0-9]|^oxmgmt[0-9]|^mvmgmt[0-9]|^oxips[0-9]',
        'volatile' => true,
    ]];
}

function xgs_syslog()
{
    /*
     * Every tag the plugin logs under, so the Log File page of the coprocessor's menu section shows
     * them all: 'octep' (the XGS 3300's bring-up, and through syslog-ng's unanchored match also
     * octep-follow, octep-stop and octep-boot), 'npuep' and 'npuctl' (the XGS 136's driver hook, gate and
     * reset), 'xgs-assign' (the first-boot port assignment) and 'xgs-switch' (the switch chip's
     * jumbo mode). Without this the messages are only in the general log and nobody finds them.
     * The same list as the filter in templates/OPNsense/Syslog/local/xgs.conf, which is what
     * syslog-ng writes /var/log/xgs from - the two had drifted apart, and eight tags, the XGS
     * 3300's power supply and fan flags among them, reached neither (2026-10-28). And five more
     * since 2026-12-23, which went to the general log alone: 'xgs-carp' (the flow maker on a CARP
     * change), 'xgs-failclose' (the IPS loop's fail-closed knob), 'xgs-gateway' (the gateway
     * alerts), 'xgs-ftw' (the XGS 3300's fail-to-wire relay put back to normal) and 'fchemmc-guard'
     * (the XGS 87's eMMC boot guard).
     */
    $logfacilities = [];

    $logfacilities['xgs'] = ['facility' => [
        'octep', 'npuep', 'npuctl', 'xgs-assign', 'xgs-switch', 'xgs-lists', 'xgs-ja4', 'xgs-anomaly',
        'xgs-sensors', 'xgs-npu-clock', 'xgs-feeder', 'xgs-console', 'xgs-watchdog', 'xgs-poe',
        'xgs-cp', 'xgs-reset-reason', 'xgs-bundle', 'xgs-count', 'xgs-npu-log', 'xgs-defaults',
        'xgs-coprocessor', 'xgs-carp', 'xgs-failclose', 'xgs-gateway', 'xgs-ftw', 'fchemmc-guard',
    ]];

    return $logfacilities;
}

function xgs_cron()
{
    /*
     * Problem reports (scripts/xgs/reporter.py, docs/problem-reports.md): every five minutes, a look
     * at what was logged since the last one, and the reports sent if sending is automatic. With
     * reporting off it reads the setting and stops.
     *
     * The coprocessor's temperatures, fed to the driver every minute so they reach OPNsense's own
     * temperature widget: scripts/xgs/temperatures.sh. It exits at once on a box without the
     * driver's temperature nodes, and the driver refuses a reading five minutes old.
     *
     * The front cages' modules and their diagnostics, every five minutes and within a minute of a
     * cage's link changing, for the Transceivers page: scripts/xgs/transceivers.py, two commands on
     * the coprocessor each time it reads; the minute's look at the links in between is ifconfig.
     */
    $jobs = [];

    $jobs[]['autocron'] = ['/usr/local/opnsense/scripts/xgs/reporter.py collect > /dev/null', '*/5'];
    $jobs[]['autocron'] = ['/bin/sh /usr/local/opnsense/scripts/xgs/temperatures.sh', '*'];
    /* the coprocessor's clock kept to this host's, which nothing else sets (scripts/xgs/npu-clock.sh) */
    $jobs[]['autocron'] = ['/bin/sh /usr/local/opnsense/scripts/xgs/npu-clock.sh', '*/10'];
    /* the coprocessor's own log sent here, told again after a restart in place (scripts/xgs/npu-log.sh) */
    $jobs[]['autocron'] = ['/bin/sh /usr/local/opnsense/scripts/xgs/npu-log.sh', '*/10'];
    $jobs[]['autocron'] = ['/usr/local/opnsense/scripts/xgs/transceivers.py collect-due > /dev/null', '*'];
    /* the coprocessor's own uptime, load and memory, for the Overview (scripts/xgs/health.py) */
    $jobs[]['autocron'] = ['/usr/local/opnsense/scripts/xgs/health.py collect > /dev/null', '*/5'];
    /* the switch's counters for the panel ports - errors and drops - for XGS: Ports (scripts/xgs/portstats.py),
     * two minutes after the others that use the coprocessor, so they do not queue for its console */
    $jobs[]['autocron'] = ['/usr/local/opnsense/scripts/xgs/portstats.py collect > /dev/null', '2-59/5'];
    /* the coprocessor's fast path taken as stopped by its heartbeat: the appliance restarted if XGS:
     * Settings says so, never more than three times a day (scripts/xgs/fastpath.py); with the
     * setting at its default it reads one setting and stops */
    $jobs[]['autocron'] = ['/usr/local/opnsense/scripts/xgs/fastpath.py check > /dev/null', '*'];
    /*
     * What the Traffic Shaper and the Captive Portal decide in ipfw, kept with the host: their pages
     * call nothing of this plugin, so the never-offloaded list is made again every minute and written
     * when it changed (scripts/xgs/flow_exclude.php --if-changed).
     */
    $jobs[]['autocron'] = ['/usr/local/bin/php /usr/local/opnsense/scripts/xgs/flow_exclude.php --if-changed > /dev/null', '*'];

    /*
     * A scheduled PPPoE reconnect (plan 01, package 3.7): each day at the time XGS: Settings names,
     * every enabled PPPoE interface configured again (scripts/xgs/pppoe_reconnect.php). No job without
     * a time; apply.php restarts cron when it changes, so this list is read again.
     */
    /*
     * Gateway quality alerts (plan 01, package 3.8): scripts/xgs/gw_probe.py each minute, which stops
     * at once while neither alert is set.
     */
    $jobs[]['autocron'] = ['/usr/local/opnsense/scripts/xgs/gw_probe.py > /dev/null', '*'];

    $at = (string)(config_read_array('OPNsense')['XGS']['general']['pppoe_reconnect'] ?? '');
    if (preg_match('/^([01][0-9]|2[0-3]):([0-5][0-9])$/', trim($at), $m)) {
        $jobs[]['autocron'] = ['/usr/local/bin/php /usr/local/opnsense/scripts/xgs/pppoe_reconnect.php > /dev/null',
            (string)(int)$m[2], (string)(int)$m[1]];
    }

    return $jobs;
}
