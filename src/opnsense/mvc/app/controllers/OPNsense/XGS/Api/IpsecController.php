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
 * THIS SOFTWARE IS PROVIDED ``AS IS' AND ANY EXPRESS OR IMPLIED WARRANTIES,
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

namespace OPNsense\XGS\Api;

use OPNsense\Base\ApiControllerBase;
use OPNsense\Core\Backend;
use OPNsense\XGS\XGS;

/**
 * IPsec in the coprocessor's engine, as the script reports it. Read-only.
 */
class IpsecController extends ApiControllerBase
{
    /**
     * The IPsec engine's state as scripts/xgs/ipsec.py reads it, with what XGS: Settings asks for
     * beside what the driver was started with, and the associations it holds, counted in words.
     */
    public function getAction()
    {
        $decoded = json_decode((new Backend())->configdRun('xgs ipsec'), true);
        if ($decoded === null) {
            return ['present' => false, 'message' => gettext('the backend returned nothing readable')];
        }
        /*
         * What Settings asks for against what the driver was started with: the tunable is read
         * when the driver attaches, so a change waits for the next reboot, and the page says so.
         */
        $mdl = new XGS();
        $decoded['setting'] = [
            'ipsec_offload' => (string)$mdl->general->ipsec_offload,
            'ipsec_flows' => (string)$mdl->general->ipsec_flows,
        ];
        $booted = (string)($decoded['tunable']['value'] ?? '0') === '1' ? '1' : '0';
        $decoded['reboot_pending'] = !empty($decoded['family']) && $decoded['setting']['ipsec_offload'] !== $booted;
        /*
         * The associations the engine holds, counted as the Overview's card counts them and worded
         * with the plural form of the page's language: "1 association", and in Arabic each of its
         * six forms. A page template has gettext() alone, so "1 associations" was all it could say.
         * A catalogue that translates the page but has no entry for this count yet (an
         * opnsense-arabic older than it) gives the English forms back; the count then goes with
         * the plural word as the card wrote it before, which that catalogue does translate.
         */
        $held = (int)($decoded['summary']['live_encrypt'] ?? 0) + (int)($decoded['summary']['live_decrypt'] ?? 0);
        $words = ngettext('%s association', '%s associations', $held);
        if (in_array($words, ['%s association', '%s associations'], true) && gettext('associations') !== 'associations') {
            $decoded['held_text'] = $held . ' ' . gettext('associations');
        } else {
            $decoded['held_text'] = sprintf($words, $held);
        }
        return $decoded;
    }

    /**
     * The associations as rows for the page's grid, as scripts/xgs/ipsec.py made them for either
     * family: on the XGS 3300 what its engine table holds, on the XGS 136 what the kernel still has
     * of the associations offered to a front port, each saying whether the engine took it.
     */
    public function associationsAction()
    {
        $d = $this->getAction();
        $rows = [];
        foreach (($d['rows'] ?? []) as $r) {
            $rows[] = [
                'direction' => (string)($r['direction'] ?? ''),
                'spi' => (string)($r['spi'] ?? ''),
                'tunnel' => (string)($r['tunnel'] ?? ''),
                'port' => (string)($r['port'] ?? ''),
                'window' => (string)($r['window'] ?? ''),
                'handle' => (string)($r['handle'] ?? ''),
                'engine' => !empty($r['engine']) ? '1' : '0',
                'bytes' => isset($r['bytes']) ? (int)$r['bytes'] : null,
                'packets' => isset($r['packets']) ? (int)$r['packets'] : null,
                'hw_packets' => isset($r['hw_packets']) ? (int)$r['hw_packets'] : null,
                'note' => (string)($r['note'] ?? ''),
                'cipher' => (string)($r['cipher'] ?? ''),
                'mode' => (string)($r['mode'] ?? ''),
                'reason' => (string)($r['reason'] ?? ''),
                'reason_word' => (string)($r['reason_word'] ?? ''),
            ];
        }
        return $this->searchRecordsetBase($rows);
    }

    /**
     * The encryption profile as OPNsense configured it under VPN: IPsec, one row per child: its
     * ESP proposals, whether the engine takes them, its mode, the connection's IKE proposals and
     * dead peer detection. Read from the swanctl.conf OPNsense writes; nothing is set here.
     */
    public function profileAction()
    {
        $d = $this->getAction();
        $rows = [];
        foreach (($d['profile'] ?? []) as $i => $p) {
            $esp = [];
            foreach (($p['esp'] ?? []) as $e) {
                $esp[] = (string)($e['proposal'] ?? '') . '=' . (string)($e['verdict'] ?? '');
            }
            $rows[] = [
                'id' => (string)$i,
                'connection' => (string)($p['connection'] ?? ''),
                'child' => (string)($p['child'] ?? ''),
                'mode' => (string)($p['mode'] ?? ''),
                'esp' => implode(',', $esp),
                'verdict' => (string)($p['verdict'] ?? ''),
                'ike' => (string)($p['ike'] ?? ''),
                'dpd' => (string)($p['dpd'] ?? ''),
                'rekey' => (string)($p['rekey'] ?? ''),
            ];
        }
        return $this->searchRecordsetBase($rows);
    }

    /**
     * What each counter counts, short and in the page's language. The driver's own description,
     * English and longer, stands for a counter that has no line here. tools/test-ipsec.py holds
     * the lines to the counters of both drivers.
     */
    private function counts(): array
    {
        return [
            /* settings the subtree carries beside its counters */
            'on' => gettext('setting: 1 accepts the associations the kernel offers, 0 declines them all'),
            'flows' =>
                gettext('setting: what of a tunnelled connection the coprocessor forwards: 0 none, 1 outbound, 2 both'),
            'esn_decrypt' =>
                gettext('setting: 1 takes inbound associations with extended sequence numbers, 0 does not'),
            'accept_decrypt' => gettext('setting: 1 puts decrypt associations in the engine'),
            'accept_encrypt' => gettext('setting: 1 puts encrypt associations in the engine'),
            'probe' => gettext('setting, a test aid: each offer handed to the engine and taken straight back'),
            'interposed' => gettext('1 once an association runs through the driver: it stays loaded until a restart'),
            'rx_last_word' => gettext('the association word of the last decrypted frame'),
            /* associations */
            'sa_installed' => gettext('associations the engine took'),
            'sa_refused' => gettext('associations declined by the port that owns one of their ends'),
            'sa_other_port' => gettext('offers made to a port that owns neither end: not refusals'),
            'sa_removed' => gettext('associations taken out again'),
            'sa_failed' => gettext('installs the engine answered with an error'),
            'sa_full' => gettext('offers declined for want of a free place in the engine'),
            'sa_let_go' => gettext('outbound installs given up: the kernel let the association go meanwhile'),
            'seq_overlap' =>
                gettext('outbound installs whose sequence numbers overlapped those of the kernel: should read 0'),
            'install_us' => gettext('microseconds the last outbound association took to install'),
            'settle_us' =>
                gettext('microseconds of the last outbound install spent waiting for packets inside the kernel cipher'),
            'offered' => gettext('associations the kernel offered to a front port that owns an end'),
            'offered_decrypt' => gettext('offers of inbound associations'),
            'offered_encrypt' => gettext('offers of outbound associations'),
            'accepted' => gettext('decrypt associations installed in the engine'),
            'accepted_encrypt' => gettext('encrypt associations installed in the engine'),
            'accept_fail' => gettext('decrypt associations the engine refused, or with no free place'),
            'accept_encrypt_fail' => gettext('encrypt associations declined'),
            'removed' => gettext('decrypt associations the kernel removed later'),
            'removed_encrypt' => gettext('encrypt associations the kernel removed later'),
            'esn_refused' => gettext('inbound associations with extended sequence numbers left to the kernel'),
            'esn_taken_decrypt' => gettext('inbound associations with extended sequence numbers in the engine'),
            'esn_taken_encrypt' => gettext('outbound associations with extended sequence numbers in the engine'),
            'win_refused' =>
                gettext('decrypt associations left to the kernel: a replay window the engine does not take'),
            'probe_ok' => gettext('test offers the engine accepted'),
            'probe_fail' => gettext('test offers the engine refused'),
            'lifetime_pushes' =>
                gettext('times what tunnel flows encrypted was added to the lifetime of an association'),
            'stat_polls' => gettext('times the engine was asked for the counts of an association: stays 0'),
            'stat_pushed' => gettext('times the counts of an association were handed to the kernel'),
            'stat_rebase' => gettext('engine counts taken as a new start rather than told to the kernel: stays 0'),
            /* receive */
            'rx_done' => gettext('frames the engine decrypted, delivered to IP'),
            'rx_v6' => gettext('decrypted frames carrying IPv6 inside'),
            'rx_bad' => gettext('frames that did not parse as ESP'),
            'rx_blocked' => gettext('decrypted packets the enc0 rules refused'),
            'rx_noenc' => gettext('decrypted frames dropped: enc0 does not exist'),
            'rx_nokey' => gettext('decrypted frames whose association the kernel no longer has'),
            'rx_nosa' => gettext('decrypted frames that name no association of the driver'),
            'rx_queuefail' => gettext('decrypted packets the network stack would not queue'),
            /* transmit */
            'tx_encrypt' => gettext('ESP frames handed to the engine to encrypt'),
            'tx_taken' => gettext('forwarded packets handed to the engine to encrypt'),
            'tx_accel' => gettext('packets of this host handed to the engine to encrypt'),
            'out_taken' => gettext('packets handed to the engine in place of the kernel cipher'),
            'tx_bypass' => gettext('frames the kernel marked as needing no IPsec, sent as they were'),
            'tx_nosa' => gettext('frames for an association this port does not hold: dropped, never sent in the clear'),
            'tx_natt' => gettext('frames written with the NAT-T UDP header'),
            'tx_toobig' => gettext('frames too big for the port once encrypted, dropped'),
            'tx_drop' => gettext('packets dropped: not ready, a bundle, or a short packet'),
            'tx_nobuf' => gettext('packets dropped: no buffer for the encrypted frame'),
            'out_drop' => gettext('packets dropped, not encrypted: the association leaving, a bundle, or no memory'),
            'out_orig' => gettext('packets left to the kernel cipher: their association is not in the engine'),
            'tx_orig' => gettext('packets left to the kernel cipher: their association is not in the engine'),
            'out_own_df' =>
                gettext('IPv4 packets of this host too big for the tunnel with DF set, fragmented all the same'),
            'tx_own_df' =>
                gettext('IPv4 packets of this host too big for the tunnel with DF set, fragmented all the same'),
            'out_own_refused' => gettext('IPv6 packets of this host too big for the tunnel, dropped'),
            'tx_own_refused' => gettext('IPv6 packets of this host too big for the tunnel, dropped'),
            'out_nonhop' => gettext('packets dropped: no next hop yet for the far end of the tunnel'),
            'tx_nonhop' => gettext('packets dropped: no next hop yet for the far end of the tunnel'),
            'out_needfrag' => gettext('packets too big for the tunnel with DF set: answered with ICMP and dropped'),
            'tx_needfrag' => gettext('packets too big for the tunnel with DF set: answered with ICMP and dropped'),
            'out_fragmented' => gettext('packets too big for the tunnel without DF: fragmented before encryption'),
            'tx_fragmented' => gettext('packets too big for the tunnel without DF: fragmented before encryption'),
            /* tunnelled connections in the flow table */
            'flow_made' => gettext('connections a policy covers put in the flow table with their association'),
            'flow_policy' => gettext('connections a policy covers that were not accelerated, for any reason'),
            'flow_nosa' =>
                gettext('connections not accelerated: the association the kernel would use is not in the engine'),
            'flow_shape' => gettext('connections not accelerated: not one ESP tunnel over IPv4 with matching ends'),
            'flow_clear' =>
                gettext('connections not accelerated: a frame came in the clear where the policy wants it decrypted'),
            'flow_wait' => gettext('polls on which a tunnelled connection waited for its other direction'),
            'flow_backoff' =>
                gettext('polls on which a connection was held back, only its encrypting direction in hardware'),
            'flow_repoint' => gettext('directions moved to the successor of an association being removed'),
            'flow_gone' => gettext('tunnelled connections taken out: their association went with no successor'),
            'flow_reval' => gettext('tunnelled connections taken out because the kernel policies changed'),
            'flow_audit' => gettext('tunnelled connections the once-a-second audit took out'),
        ];
    }

    /**
     * Every counter of the engine's IPsec subtree, with the group it belongs to and what it
     * counts; the ones at zero only when the page asks for them (zeros=1), because most of them
     * are, most of the time.
     */
    public function countersAction()
    {
        $d = $this->getAction();
        $zeros = (string)$this->request->get('zeros') === '1';
        $groups = [
            /* the XGS 3300's names and the XGS 136's: sa_installed there, accepted here */
            [gettext('Associations'), '/^sa_|^seq_|^install|^offered|^accept|^removed|^probe|^esn|^win_/'],
            [gettext('Receive'), '/^rx_/'],
            [gettext('Transmit'), '/^tx_|^out_/'],
            [gettext('Flows'), '/^flow/'],
            [gettext('Other'), '/./'],
        ];
        $described = $this->counts() + (is_array($d['descriptions'] ?? null) ? $d['descriptions'] : []);
        $rows = [];
        $taken = [];
        foreach ($groups as $group) {
            $names = [];
            foreach (($d['counters'] ?? []) as $name => $value) {
                if (!isset($taken[$name]) && preg_match($group[1], $name)) {
                    $taken[$name] = true;
                    $names[$name] = (int)$value;
                }
            }
            ksort($names);
            foreach ($names as $name => $value) {
                if ($zeros || $value !== 0) {
                    $rows[] = ['group' => $group[0], 'name' => $name, 'value' => $value,
                        'description' => (string)($described[$name] ?? '')];
                }
            }
        }
        return $this->searchRecordsetBase($rows);
    }
}
