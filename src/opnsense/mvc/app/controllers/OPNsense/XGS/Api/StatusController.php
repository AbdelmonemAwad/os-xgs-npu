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

/**
 * The coprocessor's state, as the script reports it.
 *
 * Read-only on purpose. The datapath this page describes carries the firewall's traffic, and a
 * page that could reconfigure it would be a poor trade for a table of numbers; the sysctls that
 * do change things are deliberately not reachable from here.
 */
class StatusController extends ApiControllerBase
{
    /**
     * The coprocessor's state as scripts/xgs/status.py reports it, for XGS: Overview.
     */
    public function getAction()
    {
        $response = (new Backend())->configdRun('xgs status');
        $decoded = json_decode($response, true);
        if ($decoded === null) {
            return ['present' => false, 'message' => gettext('the status backend returned nothing readable')];
        }
        $resets = $this->resets();
        foreach ($decoded['reset']['bits'] ?? [] as $at => $bit) {
            $decoded['reset']['reasons'][$at] = $resets[$bit] ?? gettext('no published meaning');
        }
        return $decoded;
    }

    /**
     * What each bit of the chipset's record of the last restart means, in the page's language, by the
     * bit's number. scripts/xgs/reset_reason.py has them in English, for the system log and the problem
     * reports as well; tools/test-views.py holds the two together.
     */
    private function resets(): array
    {
        return [
            0 => gettext('the thermal trip pin'),
            1 => gettext('the power button held for four seconds'),
            2 => gettext('the shutdown pin'),
            4 => gettext('a remote power-off (ASF)'),
            9 => gettext('the processor\'s own thermal limit'),
            16 => gettext('the system reset pin'),
            17 => gettext('a software PCI reset'),
            18 => gettext('software wrote 0x4 to port 0xCF9'),
            19 => gettext('software wrote 0x6 to port 0xCF9, as a reboot does'),
            20 => gettext('software wrote 0xE to port 0xCF9'),
            21 => gettext('a sleep-state transition (ACPI)'),
            22 => gettext('the keyboard reset pin'),
            23 => gettext('the processor shut down, as after a triple fault'),
            24 => gettext('the boot failed before its timer ran out'),
            25 => gettext('the hardware watchdog expired'),
            26 => gettext('a remote reset (ASF)'),
            27 => gettext('a sync flood after an uncorrected error'),
            29 => gettext('the chipset and the processor\'s power controller failed the warm-reset handshake'),
            30 => gettext('a parity error'),
            31 => gettext('a sync flood asked for by software'),
        ];
    }

    /**
     * The Overview's graphs: the coprocessor's load, memory in use and connections in hardware,
     * one sample every five minutes for seven days, as scripts/xgs/health.py keeps them.
     */
    public function historyAction()
    {
        $decoded = json_decode((new Backend())->configdRun('xgs healthhistory'), true);
        return is_array($decoded) ? $decoded : ['samples' => [], 'step' => 300];
    }

    /**
     * The system disk where it is an eMMC, for the Overview's System disk rows: the wear the card
     * estimates for itself, read from its EXT_CSD, and OPNsense's own settings that write less to
     * it, as scripts/xgs/emmc.py reads them; {"emmc": false} where the system disk is no eMMC.
     * Read only: nothing on the card, nothing in config.xml is written.
     */
    public function emmcAction()
    {
        $decoded = json_decode((new Backend())->configdRun('xgs emmc'), true);
        return is_array($decoded) ? $decoded : ['emmc' => false, 'error' => 'unread'];
    }

    /**
     * The coprocessor itself, for the Overview's Coprocessor tab - its software and versions, its
     * chips, its flash and eMMC - as scripts/xgs/coprocessor.py reads them: what was read last on a
     * GET; on a POST read again, with `read` "collect", or with "slots" also opening each eMMC
     * partition nothing has mounted read-only for a moment. Everything it runs reads; nothing on the
     * coprocessor is written. Since 2026-11-06 the POST starts the read in the background and answers
     * at once, as the GET does, with "reading" while a read is under way: over the coprocessor's
     * console a read takes longer than configd answers for, and the tab was told nothing could be read.
     */
    public function coprocessorAction()
    {
        $what = 'show';
        if ($this->request->isPost()) {
            $asked = (string)$this->request->getPost('read');
            $what = in_array($asked, ['collect', 'slots'], true) ? $asked : 'collect';
        }
        $decoded = json_decode((new Backend())->configdRun('xgs coprocessor ' . $what), true);
        return is_array($decoded) ? $decoded : ['error' => 'unread'];
    }

    /**
     * The coprocessor's fast-path counters that are not zero, named for its software, as
     * scripts/xgs/fpcounters.py reads them - for the Datapath counters tab. Read only; zeroing them
     * is OffloadController's fpclearAction, behind the settings privilege.
     */
    public function fastpathAction()
    {
        $decoded = json_decode((new Backend())->configdRun('xgs fpcounters show'), true);
        return is_array($decoded) ? $decoded : ['error' => 'unread', 'counters' => []];
    }

    /**
     * What each datapath counter counts, in the page's language. The status script describes them in
     * English, for the console as well; a counter that has no line here keeps the script's words.
     * tools/test-views.py holds the two together.
     */
    private function counts(): array
    {
        return [
            'rx_done' => gettext('frames taken off the receive rings'),
            'rx_seen' => gettext('frames the ring reported'),
            'rx_resync' => gettext('times the read index was moved past a gap'),
            'rx_skipped' => gettext('descriptors skipped by a resync'),
            'credit_capped' => gettext('times a receive grant was held back at the ring size'),
            'tx_posted' => gettext('frames posted to the coprocessor'),
            'oq_busy' => gettext('output-queue service passes that found work'),
            'intr_taken' => gettext('interrupts delivered'),
            'intr_drained' => gettext('interrupts that found the ring empty'),
            'rxwd_runs' => gettext('receive watchdog runs'),
            'giu.rx_packets' => gettext('frames taken off the receive rings'),
            'giu.rx_bytes' => gettext('bytes received'),
            'giu.tx_packets' => gettext('frames posted to the coprocessor'),
            'giu.tx_bytes' => gettext('bytes posted'),
            'giu.rx_dropped' => gettext('frames the receive path dropped'),
            'giu.rx_bad' => gettext('malformed frames'),
            'giu.rx_nobuf' => gettext('frames with no receive buffer'),
            'flow.cand_pushed' => gettext('flow candidates seen in punted frames'),
            'flow.auto_made' => gettext('flows accelerated on their own, by the sweep and between sweeps'),
            'ipsec.offered' => gettext('IPsec associations the kernel offered to a front port'),
        ];
    }

    /**
     * The datapath counters as rows for the Overview's grid: the name, the value, and what it
     * counts.
     */
    public function countersAction()
    {
        $counts = $this->counts();
        $rows = [];
        foreach (($this->getAction()['datapath'] ?? []) as $name => $counter) {
            $rows[] = [
                'name' => (string)$name,
                'value' => (int)($counter['value'] ?? 0),
                'description' => (string)($counts[$name] ?? $counter['description'] ?? ''),
            ];
        }
        return $this->searchRecordsetBase($rows);
    }
}
