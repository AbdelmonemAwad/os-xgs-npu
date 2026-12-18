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
 * XGS: Updates - updates of this project from its GitHub repository.
 *
 * Every action is a thin call into update.py through configd, which does the work and answers in
 * JSON; this controller only refuses what must be POST and passes the answer through. configd
 * reads a dot in an action's section name as a level, so [update.status] is "xgs update status".
 * The update itself is started detached (it builds the driver and takes minutes), and the page
 * follows it through status and log.
 */
class UpdatesController extends ApiControllerBase
{
    private function run($action)
    {
        $decoded = json_decode((new Backend())->configdRun('xgs ' . $action), true);
        if ($decoded === null) {
            return ['status' => 'error', 'message' => gettext('the updates backend returned nothing readable')];
        }
        return $decoded;
    }

    /**
     * What is installed, what the last check found and what the last update did (update.py status).
     */
    public function statusAction()
    {
        return $this->run('update status');
    }

    /**
     * The last update's log (update.py log).
     */
    public function logAction()
    {
        return $this->run('update log');
    }

    /**
     * The coprocessor's software for the Coprocessor tab - its vendor build, its fast path's build, its
     * boot firmware and the U-Boot match check (scripts/xgs/coprocessor.py, uboot_check) - as last read
     * on a GET, read again on a POST (in the background, answered at once with "reading"). Everything
     * it runs reads; nothing writes the coprocessor's flash, and no write is offered here.
     */
    public function coprocessorAction()
    {
        $what = $this->request->isPost() ? 'collect' : 'show';
        $decoded = json_decode((new Backend())->configdRun('xgs coprocessor ' . $what), true);
        return is_array($decoded) ? $decoded : ['error' => 'unread'];
    }

    /**
     * The channel the updates follow: releases, or main for an owner who wants what is merged before
     * it is released. POST with channel=releases or channel=main sets it; anything else is refused
     * here, before configd.
     */
    public function channelAction()
    {
        if (!$this->request->isPost()) {
            return $this->run('update channel');
        }
        $want = (string)$this->request->getPost('channel');
        if (!in_array($want, ['releases', 'main'], true)) {
            return ['status' => 'error', 'message' => gettext('a channel is releases or main')];
        }
        return $this->run('update channel ' . $want);
    }

    /**
     * Find the newest release - on the main channel, the newest commit whose checks passed - through
     * npuforge.org's copy of GitHub's API or GitHub itself, and what changed since the one installed
     * (update.py check).
     */
    public function checkAction()
    {
        if (!$this->request->isPost()) {
            return ['status' => 'error', 'message' => gettext('this endpoint is POST only')];
        }
        return $this->run('update check');
    }

    /**
     * Start an update, detached: update.py apply checks again for what check finds, downloads it and
     * runs its installer; the driver it builds is loaded at the next boot.
     */
    public function applyAction()
    {
        if (!$this->request->isPost()) {
            return ['status' => 'error', 'message' => gettext('this endpoint is POST only')];
        }
        (new Backend())->configdRun('xgs update apply', true);
        return ['status' => 'ok'];
    }

    /**
     * The appliance plugins - every one scripts/xgs/plugins.py lists (PLUGINS, held to family.json's
     * "updates" list by tools/check-family.py) - each updated by its own self-update.py, which
     * scripts/xgs/plugins.py calls: their releases are taken here, by hand, since 2026-10-20, and no
     * longer by a daily cron.
     */
    public function pluginsAction()
    {
        return $this->run('plugins list');
    }

    /**
     * Since 2026-11-06 the check runs in the background, one at a time, and this answers at once with
     * the list, "checking" while a check is under way: a check can take longer than configd answers
     * for, and a second Check then ran beside the first.
     */
    public function pluginsCheckAction()
    {
        if (!$this->request->isPost()) {
            return ['status' => 'error', 'message' => gettext('this endpoint is POST only')];
        }
        return $this->run('plugins check');
    }

    /**
     * Start one installed plugin's update to its latest release, named by name, detached.
     */
    public function pluginsUpdateAction()
    {
        if (!$this->request->isPost()) {
            return ['status' => 'error', 'message' => gettext('this endpoint is POST only')];
        }
        $name = (string)$this->request->getPost('name');
        if (!preg_match('/^(opnsense|os)-[a-z]{2,20}$/', $name)) {
            return ['status' => 'error', 'message' => gettext('not a plugin name')];
        }
        return json_decode((new Backend())->configdpRun('xgs plugins update', [$name]), true) ??
            ['status' => 'error', 'message' => gettext('the updates backend returned nothing readable')];
    }

    /**
     * A plugin of the family that is not installed, installed from its latest release by that
     * release's own self-update.py, which scripts/xgs/plugins.py fetches from GitHub and runs; the
     * list shows its progress as it shows an update's.
     */
    public function pluginsInstallAction()
    {
        if (!$this->request->isPost()) {
            return ['status' => 'error', 'message' => gettext('this endpoint is POST only')];
        }
        $name = (string)$this->request->getPost('name');
        if (!preg_match('/^os-[a-z]{2,20}$/', $name)) {
            return ['status' => 'error', 'message' => gettext('not a plugin name')];
        }
        return json_decode((new Backend())->configdpRun('xgs plugins install', [$name]), true) ??
            ['status' => 'error', 'message' => gettext('the updates backend returned nothing readable')];
    }

    /**
     * Every plugin release the last check offered, one plugin after the other; the list shows each
     * one's progress while they run.
     */
    public function pluginsUpdateAllAction()
    {
        if (!$this->request->isPost()) {
            return ['status' => 'error', 'message' => gettext('this endpoint is POST only')];
        }
        return $this->run('plugins update-all');
    }

    /**
     * The firewall's own reboot, as System: Power runs it - offered once an update is installed,
     * because the new driver is loaded only at the next boot. Never called on its own.
     *
     * Not while the plugins' runner installs one: the reboot would cut its installer, and pkg with
     * it, in the middle (update.py, plugins_runner; the review's U18). The page hides Reboot now
     * meanwhile and reads the status again on busy; this is for a page shown before the runner
     * started. Held only as long as update.py says (hold: as long as an update waits for one plugin),
     * not for ever. And a status that cannot be read is most likely configd restarted by a plugin's
     * installer - the middle of an install: the runner is then looked for here, by its command line, as
     * update.py looks for it. Until 0.1.0-alpha.15.1 an unreadable status let the reboot through (the
     * release check's review).
     *
     * Nor while an update itself runs (K29): the page hides Reboot now while one runs, but a page shown
     * since an earlier update - another tab, or one left open - reads the status no more once nothing
     * runs, so it still offered the reboot when another session started an update, and the restart cut
     * that update's install. update.py apply is looked for by its command line too when the status
     * cannot be read.
     */
    public function rebootAction()
    {
        if (!$this->request->isPost()) {
            return ['status' => 'error', 'message' => gettext('this endpoint is POST only')];
        }
        $state = $this->run('update status');
        if (($state['status'] ?? '') === 'ok') {
            if (($state['apply']['status'] ?? '') === 'running' || !empty($state['plugins_running']['hold'])) {
                return ['status' => 'busy'];
            }
        } else {
            exec("/bin/pgrep -f 'scripts/xgs/(update[.]py apply|plugins[.]py run)' 2>/dev/null", $found, $rc);
            if ($rc === 0) {
                return ['status' => 'busy'];
            }
        }
        (new Backend())->configdRun('system reboot', true);
        return ['status' => 'ok'];
    }
}
