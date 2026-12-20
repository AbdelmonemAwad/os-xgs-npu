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
 * The modules in the front cages and their diagnostics, as scripts/xgs/transceivers.py read them
 * on the coprocessor - every five minutes from the plugin's cron, or now when the page asks.
 */
class TransceiversController extends ApiControllerBase
{
    private function read($action)
    {
        $decoded = json_decode((new Backend())->configdRun('xgs transceivers ' . $action), true);
        return is_array($decoded) ? $decoded : ['at' => null, 'modules' => [],
            'error' => gettext('the backend returned nothing readable')];
    }

    /**
     * The modules in the front cages and their diagnostics, as last read.
     */
    public function getAction()
    {
        return $this->read('show');
    }

    /**
     * Read the cages again now. A POST, because it talks to the coprocessor - over its console on
     * the XGS 3300, for up to a minute.
     */
    public function refreshAction()
    {
        if (!$this->request->isPost()) {
            return ['status' => 'failed'];
        }
        return $this->read('collect');
    }

    /**
     * The same modules as rows for the page's grid, each with its port's MAC address.
     */
    public function searchAction()
    {
        $data = $this->read('show');
        /* each cage's port address, by the name on the chassis, as the Ports page has it */
        $macs = [];
        $ports = json_decode((new Backend())->configdRun('xgs ports'), true) ?? [];
        foreach (($ports['ports'] ?? []) as $p) {
            $macs[(string)($p['label'] ?? '')] = (string)($p['mac'] ?? '');
        }
        $rows = [];
        foreach (($data['modules'] ?? []) as $m) {
            $dom = $m['dom'] ?? [];
            /* the medium at the rate the module is made for, the other where that one is not known */
            $medium = $m['medium'] ?? [];
            $order = ($m['rate_mbd'] ?? 0) >= 10000 ? ['10g', '1g'] : ['1g', '10g'];
            $carries = (string)($medium[$order[0]] ?? $medium[$order[1]] ?? '');
            $rows[] = [
                'port' => (string)($m['port'] ?? ''),
                'mac' => $macs[(string)($m['port'] ?? '')] ?? '',
                'present' => !empty($m['present']) ? '1' : '0',
                'vendor' => (string)($m['vendor'] ?? ''),
                'part' => (string)($m['part'] ?? ''),
                'serial' => (string)($m['serial'] ?? ''),
                'type' => implode(', ', $m['types'] ?? []),
                'medium' => $carries,
                'medium_by' => $carries !== '' ? (string)($medium['by'] ?? '') : '',
                'rate' => isset($m['rate_mbd']) ? (string)$m['rate_mbd'] : '',
                'diagnostics' => !empty($m['diagnostics']) ? '1' : '0',
                'temp' => isset($dom['temp_c']) ? sprintf('%.1f', $dom['temp_c']) : '',
                'vcc' => isset($dom['vcc_v']) ? sprintf('%.3f', $dom['vcc_v']) : '',
                'bias' => isset($dom['bias_ma']) ? sprintf('%.2f', $dom['bias_ma']) : '',
                'tx' => isset($dom['tx_dbm']) ? sprintf('%.2f', $dom['tx_dbm']) : (isset($dom['tx_mw']) ? '-inf' : ''),
                'rx' => isset($dom['rx_dbm']) ? sprintf('%.2f', $dom['rx_dbm']) : (isset($dom['rx_mw']) ? '-inf' : ''),
                /*
                 * Forward error correction, read only and never written. No path reads it safely yet:
                 * the network agent's port attribute 0x0b is FEC, and asking it once - a GET - stopped
                 * the agent until the coprocessor restarted, so both drivers refuse it (octep_nwa.c,
                 * docs/families/octeon-tx.md, docs/npuep/netagent.md). Empty is "not read"; a reading
                 * the transceivers script gives one day ('fec') is shown as it comes.
                 */
                'fec' => (string)($m['fec'] ?? ''),
            ];
        }
        return $this->searchRecordsetBase($rows);
    }
}
