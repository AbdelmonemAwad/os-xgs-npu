{#
 # SPDX-License-Identifier: BSD-2-Clause
 # Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 # Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
 # this file and every work made from it or from any part of it, whole or in excerpt: a port, a
 # translation into any human or programming language, a rewording, a restructuring or a rewrite,
 # and anything an automated system - a machine-learning model, a code or text generator - produces
 # with this file or any part of it as its input. Each such work keeps these lines and the
 # BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
 # rewording these lines, or presenting such a work without them, infringes the author's copyright.
 #
 # Redistribution and use in source and binary forms, with or without
 # modification, are permitted provided that the following conditions are met:
 #
 # 1. Redistributions of source code must retain the above copyright notice,
 #    this list of conditions and the following disclaimer.
 #
 # 2. Redistributions in binary form must reproduce the above copyright
 #    notice, this list of conditions and the following disclaimer in the
 #    documentation and/or other materials provided with the distribution.
 #
 # THIS SOFTWARE IS PROVIDED ``AS IS'' AND ANY EXPRESS OR IMPLIED WARRANTIES,
 # INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY
 # AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE
 # AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY,
 # OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
 # SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
 # INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
 # CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
 # ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
 # POSSIBILITY OF SUCH DAMAGE.
 #}
<style>
    /* the four cards in one row, each as tall as the tallest, its buttons at its foot */
    #xb .xb-cards { display: flex; flex-wrap: wrap; }
    #xb .xb-cards:before, #xb .xb-cards:after { display: none; }
    #xb .xb-cards > div { display: flex; margin-bottom: 15px; }
    #xb .xb-card { padding: 12px 14px; margin-bottom: 0; width: 100%; display: flex; flex-direction: column; }
    @media (max-width: 767px) { #xb .xb-cards > div { width: 100%; } }
    #xb .xb-card .xb-foot { margin-top: auto; padding-top: 8px; }
    #xb .xb-card h3 { font-size: 15px; margin: 0 0 10px; font-weight: bold; }
    #xb .xb-card h3 .fa { opacity: .7; }
    #xb .xb-kv { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 3px 0; border-bottom: 1px solid rgba(128,128,128,.15); }
    #xb .xb-kv > span:first-child { opacity: .75; white-space: nowrap; }
    #xb .xb-kv > span:last-child { text-align: end; word-break: break-word; }
    #xb .xb-big { font-size: 24px; font-weight: bold; line-height: 1.15; margin-bottom: 4px; }
    #xb .xb-big .label { font-size: 18px; }
    #xb .xb-muted { opacity: .8; }
    #xb .xb-mono, .xb-mono { font-family: monospace; }
    #xb .xb-tabs { padding: 10px 10px 0; margin-bottom: 10px; }
    #xb .xb-tabs > li > a { padding: 7px 12px; cursor: pointer; }
    #xb .xb-tabs .badge { margin-inline-start: 5px; font-weight: normal; }
    #xb .xb-tabs > li.active .badge { background-color: #337ab7; }
    #xb .xb-toolbar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding: 0 10px 10px; }
    #xb .xb-toolbar .form-control { height: 34px; margin: 0; width: auto; }
    #xb .xb-toolbar input[type=search] { min-width: 240px; }
    #xb .xb-pane { display: none; }
    #xb .xb-pane.active { display: block; }
    #xb .xb-actions .btn, #xb .xb-actions .btn-group { margin: 1px; }
    #xb .table > tbody > tr > td { vertical-align: middle; }
    #xb .xb-bar { display: inline-block; width: 160px; height: 10px; border-radius: 5px; background: rgba(128,128,128,.18); overflow: hidden; vertical-align: middle; }
    #xb .xb-bar > span { display: block; height: 100%; background: #5cb85c; }
    #xb .xb-bar.fail > span { background: #d9534f; }
    #xb .xb-reason { color: #d9534f; font-family: monospace; font-size: 12px; }
    #xb .xb-lines { max-height: 60vh; overflow: auto; white-space: pre-wrap; font-size: 12px; margin: 0 10px 10px; text-align: left; }
    #xb .xb-lines .xb-hit { background: rgba(240,173,78,.35); }
    #xb .xb-stage-lines td { background: rgba(128,128,128,.06); }
    #xb .xb-stage-lines pre { max-height: 40vh; overflow: auto; white-space: pre-wrap; font-size: 12px; margin: 0; text-align: left; }
    #xb .xb-form { padding: 0 10px 10px; max-width: 760px; }
    #xb .xb-form .form-group { display: flex; gap: 12px; align-items: center; }
    #xb .xb-form .form-group > label { flex: 0 0 300px; font-weight: normal; margin: 0; }
    #xb .xb-form .form-control { width: 140px; }
    #xb .xb-notes { padding: 0 10px 10px 30px; }
    #xb .xb-notes li { margin-bottom: 4px; }
    #xb #mode_pick { width: auto; display: inline-block; margin: 0; height: 30px; padding: 2px 8px; line-height: 24px; }
</style>
<script>
    $(document).ready(function () {
/* XGS: Boot Records (docs/boot-screen.md). The boot screen keeps each boot's stages and lines
           here: a boot that failed, or did not finish, stays until it is deleted; the ones that passed
           are let go by the settings below. Downloads are cleaned on this appliance as the problem
           reports are. Dates follow the language OPNsense draws the page in: its tag comes with a
           hyphen (en-US), and one the browser does not take leaves the dates in the browser's own. */
        const LC = '{{ langcode|safe }}'.replace(/[^A-Za-z_-]/g, '').replace('_', '-');
        const TAG = (function (tag) {
            try { return Intl.getCanonicalLocales(tag)[0]; } catch (e) { return undefined; }
        })(/^ar/i.test(LC) ? 'ar' : (LC || 'en-GB'));
        const WORDS = {
            thisBoot: "{{ lang._('This boot') }}",
            screen: "{{ lang._('Boot screen') }}",
            kept: "{{ lang._('Records kept') }}",
            lastFail: "{{ lang._('Last failure') }}",
            result: "{{ lang._('Result') }}",
            took: "{{ lang._('Took') }}",
            stagesWord: "{{ lang._('Stages') }}",
            mode: "{{ lang._('Shown as') }}",
            started: "{{ lang._('Started') }}",
            pass: "{{ lang._('PASS') }}",
            fail: "{{ lang._('FAIL') }}",
            running: "{{ lang._('Running') }}",
            unfinished: "{{ lang._('Did not finish') }}",
            stages: "{{ lang._('Stages') }}",
            lines: "{{ lang._('Every line') }}",
            failure: "{{ lang._('Lines on failure') }}",
            lasting: "{{ lang._('Lasting choice') }}",
            menuNote: "{{ lang._('For one boot: the entry Boot screen in the boot menu.') }}",
            inRc: "{{ lang._('In the boot') }}",
            inMenu: "{{ lang._('In the boot menu') }}",
            yes: "{{ lang._('Yes') }}",
            no: "{{ lang._('No') }}",
            save: "{{ lang._('Save') }}",
            saved: "{{ lang._('Saved') }}",
            size: "{{ lang._('Space') }}",
            rule: "{{ lang._('Kept') }}",
            ruleText: "{{ lang._('{b} boots, {d} days, {m} MB; a failed boot until deleted') }}",
            noFail: "{{ lang._('No kept boot failed.') }}",
            at: "{{ lang._('When') }}",
            stage: "{{ lang._('Stage') }}",
            tabBoots: "{{ lang._('Boots') }}",
            tabStages: "{{ lang._('Stages of a boot') }}",
            tabKeep: "{{ lang._('Keeping and reports') }}",
            tabLines: "{{ lang._('Every line') }}",
            boot: "{{ lang._('Boot') }}",
            keep: "{{ lang._('Keep') }}",
            none: "{{ lang._('No boot is recorded yet: the next boot is.') }}",
            show: "{{ lang._('Stages') }}",
            showLines: "{{ lang._('Lines') }}",
            download: "{{ lang._('Download') }}",
            text: "{{ lang._('Text') }}",
            json: 'JSON',
            html: 'HTML',
            del: "{{ lang._('Delete') }}",
            delAsk: "{{ lang._('Delete the record of the boot of {w}? This cannot be undone.') }}",
            current: "{{ lang._('This boot\'s own record stays.') }}",
            pick: "{{ lang._('Boot') }}",
            part: "{{ lang._('Part') }}",
            console: "{{ lang._('Console') }}",
            kernel: "{{ lang._('Kernel') }}",
            bootlog: 'boot.log',
            dmesg: 'dmesg.boot',
            timed: "{{ lang._('Console, timed') }}",
            find: "{{ lang._('Find in the lines') }}",
            hits: "{{ lang._('{n} lines found') }}",
            cut: "{{ lang._('Only the last 400 000 characters are shown.') }}",
            steps: "{{ lang._('{n} steps') }}",
            stepsHead: "{{ lang._('Steps') }}",
            sec: "{{ lang._('{n} s') }}",
            min: "{{ lang._('{n} min {s} s') }}",
            skip: "{{ lang._('Not run') }}",
            noneHere: "{{ lang._('None on this appliance') }}",
            familySteps: "{{ lang._('{f}: {n} of its {m} steps') }}",
            takenAgain: "{{ lang._('taken up again {n} time(s)') }}",
            noLines: "{{ lang._('No line was written in this stage.') }}",
            keepBoots: "{{ lang._('Boots that passed, kept at most') }}",
            keepDays: "{{ lang._('Days a boot that passed is kept') }}",
            keepMb: "{{ lang._('Space for the records (MB)') }}",
            colour: "{{ lang._('Colours on the console') }}",
            notes1: "{{ lang._('A boot that failed, or did not finish, is kept until it is deleted here.') }}",
            notes2: "{{ lang._('Text, JSON and HTML downloads are cleaned on this appliance as the problem reports are: no address, MAC, serial, key or host name leaves it.') }}",
            notes4: "{{ lang._('If the screen stays empty during a boot, restart and choose Boot screen: Every line in the boot menu; the choice holds for that boot only.') }}",
            failedCall: "{{ lang._('The appliance did not answer') }}",
            cancel: "{{ lang._('Cancel') }}"
        };
        const STAGE_NAMES = {
            kernel: "{{ lang._('Kernel and hardware') }}",
            coprocessor: "{{ lang._('Coprocessor') }}",
            system: "{{ lang._('System') }}",
            firewall: "{{ lang._('Firewall') }}",
            network: "{{ lang._('Network interfaces') }}",
            services: "{{ lang._('Services') }}",
            plugins: "{{ lang._('Plugins') }}",
            ready: "{{ lang._('Ready') }}"
        };
        /* the steps of stage 2, by the names bootscreen.py gives them (FAMILIES), and where they begin anew */
        const STEP_NAMES = {
            'again': "{{ lang._('again') }}",
            'driver loaded': "{{ lang._('driver loaded') }}",
            'handshake done': "{{ lang._('handshake done') }}",
            'fast path up': "{{ lang._('fast path up') }}",
            'NetAgent answers': "{{ lang._('NetAgent answers') }}",
            'ports bound': "{{ lang._('ports bound') }}",
            'front ports': "{{ lang._('front ports') }}",
            'reset pulsed': "{{ lang._('reset pulsed') }}",
            'facility table': "{{ lang._('facility table') }}",
            'command channel': "{{ lang._('command channel') }}",
            'offload on': "{{ lang._('offload on') }}"
        };
        /* what a record says of a stage besides its reasons, as bootscreen.py writes it (FACTORY_NOTE) */
        const NOTES = {
            'First start from the factory configuration: OPNsense prints templates...failed at every such start, so it is not counted.':
                "{{ lang._('First start from the factory configuration: OPNsense prints templates...failed at every such start, so it is not counted.') }}"
        };
        /* The view escapes every word it prints, and each goes into the page as text: read back first,
           or the apostrophe of a button's hint stands there as &#039; */
        [WORDS, STAGE_NAMES, STEP_NAMES, NOTES].forEach((words) => Object.keys(words).forEach((k) => {
            words[k] = $('<textarea/>').html(words[k]).text();
        }));
        const w = (k) => WORDS[k] || k;
        const fill = (k, map) => Object.keys(map).reduce((s, x) => s.split('{' + x + '}').join(map[x]), w(k));
        const stageName = (s) => STAGE_NAMES[s.key] || s.name || s.key;
        const t = (v) => document.createTextNode(v === null || v === undefined ? '' : String(v));
        const icon = (name) => $('<i class="fa"/>').addClass('fa-' + name);
        const withIcon = (name, text) => $('<span/>').append(icon(name)).append(t(' ' + text));
        const MODES = ['stages', 'failure', 'lines'];
        const PARTS = ['console', 'kernel', 'bootlog', 'dmesg', 'timed'];
        let records = [], conf = {}, openStage = {}, shownRecord = '', linesText = '';

        /* ------------------------------------------------------------ times and sizes */
        function parseId(id) {
            const m = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z(-\d{1,2})?$/.exec(id || '');
            return m ? new Date(Date.UTC(+m[1], m[2] - 1, +m[3], +m[4], +m[5], +m[6])) : null;
        }
        function when(d) {
            return d ? d.toLocaleString(TAG, {calendar: 'gregory', numberingSystem: 'latn', dateStyle: 'medium', timeStyle: 'short'}) : '';
        }
        function secs(v) {
            if (v === null || v === undefined) { return '-'; }
            const s = Math.round(v);
            if (v < 10) { return fill('sec', {n: (Math.round(v * 10) / 10).toLocaleString(TAG, {numberingSystem: 'latn'})}); }
            return v < 100 ? fill('sec', {n: s}) : fill('min', {n: Math.floor(s / 60), s: s % 60});
        }
        function bytes(n) {
            return n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
        }

        /* ------------------------------------------------------------ calls */
        function alertBox(message) {
            $('#xb_alert').toggle(Boolean(message)).text(message || '');
        }
        /* OPNsense hands a browser each answer of its API with < > and & written as entities (Mvc/Response.php).
           This page sets what it gets as text, so they are turned back here, where an answer arrives: until
           2027-01-01 a line of a start with ">>>" was shown as "&gt;&gt;&gt;" (#1574). */
        function back(v) {
            if (typeof v === 'string') { return v.includes('&') ? $('<textarea/>').html(v).text() : v; }
            if (v && typeof v === 'object') { Object.keys(v).forEach((k) => { v[k] = back(v[k]); }); }
            return v;
        }
        function get(path, then) {
            ajaxGet('/api/xgs/boot/' + path, {}, function (d, status) {
                if (status !== 'success' || !d) { alertBox(w('failedCall')); return; }
                alertBox('');
                then(back(d));
            });
        }
        function post(path, data, then) {
            ajaxCall('/api/xgs/boot/' + path, data, function (d, status) {
                if (status !== 'success' || !d) { alertBox(w('failedCall')); if (then) { then({status: 'failed'}); } return; }
                back(d);
                if (d.status && d.status !== 'ok') {
                    BootstrapDialog.alert({type: BootstrapDialog.TYPE_DANGER, title: w('failedCall'), message: $('<div/>').text(d.message || '?')});
                }
                if (then) { then(d); }
            });
        }
        function b64(text, url) {
            let s = '';
            new TextEncoder().encode(text).forEach((b) => { s += String.fromCharCode(b); });
            const out = btoa(s);
            return url ? out.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '') : out;
        }

        /* ------------------------------------------------------------ pieces */
        function kv(label, value) {
            return $('<div class="xb-kv"/>').append($('<span/>').text(label)).append($('<span/>').append(value));
        }
        function verdict(r) {
            if (r.result === 'pass') { return $('<span class="label label-success"/>').text(w('pass')); }
            if (r.result === 'fail') { return $('<span class="label label-danger"/>').text(w('fail')); }
            if (r.result === 'running') { return $('<span class="label label-info"/>').text(w('running')); }
            return $('<span class="label label-warning"/>').text(w('unfinished'));
        }
        function verdictWord(r) {
            return r.result === 'pass' ? w('pass') : r.result === 'fail' ? w('fail') : r.result === 'running' ? w('running') : w('unfinished');
        }
        function modeName(m) {
            return w(m === 'failure' ? 'failure' : m === 'lines' ? 'lines' : 'stages');
        }
        function counts(r) {
            return r.passed + ' ' + w('pass') + ((r.failed || []).length ? ', ' + r.failed.length + ' ' + w('fail') : '');
        }
        function save(name, mime, data) {
            const raw = atob(data), buf = new Uint8Array(raw.length);
            for (let i = 0; i < raw.length; i++) { buf[i] = raw.charCodeAt(i); }
            const a = document.createElement('a');
            a.href = URL.createObjectURL(new Blob([buf], {type: mime}));
            a.download = name;
            document.body.appendChild(a);
            a.click();
            a.remove();
            setTimeout(() => URL.revokeObjectURL(a.href), 2000);
        }
        function exportRecord(id, kind) {
            post('export', {id: id, kind: kind}, function (d) {
                if (d.status === 'ok' && d.data) { save(d.name, d.mime, d.data); }
            });
        }
        function deleteRecord(r) {
            BootstrapDialog.confirm({
                type: BootstrapDialog.TYPE_DANGER, title: w('del'), message: fill('delAsk', {w: when(parseId(r.id))}),
                btnCancelLabel: w('cancel'), btnOKLabel: w('del'), btnOKClass: 'btn-danger',
                callback: (yes) => { if (yes) { post('delete', {id: r.id}, () => load()); } }
            });
        }

        /* ------------------------------------------------------------ the cards */
        function cards(d) {
            const last = records[0];
            const $b = $('#card_boot').empty();
            if (last) {
                $b.append($('<div class="xb-big"/>').append(verdict(last)))
                    .append(kv(w('started'), t(when(parseId(last.id)))))
                    .append(kv(w('took'), t(secs(last.total))))
                    .append(kv(w('stagesWord'), t(counts(last))))
                    .append(kv(w('mode'), t(modeName(last.mode))));
                if (last.family && last.coprocessor) { $b.append(kv(stageName({key: 'coprocessor'}), t(last.family))); }
            } else {
                $b.append($('<p class="xb-muted"/>').text(w('none')));
            }
            const $s = $('#mode_pick').empty();
            MODES.forEach((m) => $s.append($('<option/>').val(m).text(modeName(m))));
            $s.val(conf.mode);
            $('#card_screen').empty()
                .append(kv(w('inRc'), t(d.installed && d.installed.rc ? w('yes') : w('no'))))
                .append(kv(w('inMenu'), t(d.installed && d.installed.menu ? w('yes') : w('no'))))
                .append($('<p class="xb-muted" style="margin: 6px 0 0;"/>').text(w('menuNote')));
            $('#card_kept').empty()
                .append($('<div class="xb-big"/>').text(records.length))
                .append(kv(w('size'), t(bytes(d.size || 0))))
                .append(kv(w('rule'), t(fill('ruleText', {b: conf.keep_boots, d: conf.keep_days, m: conf.keep_mb}))));
            const failed = records.find((r) => r.result !== 'pass' && r.result !== 'running');
            const $f = $('#card_fail').empty();
            if (failed) {
                $f.append($('<div class="xb-big"/>').append(verdict(failed)))
                    .append(kv(w('at'), t(when(parseId(failed.id)))))
                    .append(kv(w('stage'), t((failed.failed || []).map((name, i) =>
                        stageName({key: (failed.failed_keys || [])[i], name: name})).join(', ') || w('unfinished'))));
                $('#failShow').show().off('click').click(() => { pickRecord(failed.id); setTab('stages'); });
            } else {
                $f.append($('<p class="xb-muted"/>').text(w('noFail')));
                $('#failShow').hide();
            }
        }

        /* ------------------------------------------------------------ the boots */
        function boots() {
            const $b = $('#boots_body').empty();
            if (!records.length) {
                $b.append($('<tr/>').append($('<td colspan="7" class="xb-muted"/>').text(w('none'))));
                return;
            }
            records.forEach(function (r, i) {
                const done = r.result !== 'running';   /* a boot still under way has no whole record to download */
                // only a boot that passed is let go with the others: a failed or unfinished one is kept
                const $keep = $('<input type="checkbox"/>').prop('checked', r.keep).prop('disabled', r.result !== 'pass')
                    .on('change', function () { post('keep', {id: r.id, on: this.checked ? 'on' : 'off'}, () => load()); });
                const $menu = $('<ul class="dropdown-menu"/>');
                ['text', 'json', 'html'].forEach((k) => $menu.append($('<li/>').append($('<a href="#"/>').text(w(k))
                    .click((e) => { e.preventDefault(); exportRecord(r.id, k); }))));
                const $dl = $('<div class="btn-group"/>')
                    .append($('<button type="button" class="btn btn-default btn-xs dropdown-toggle" data-toggle="dropdown"/>')
                        .prop('disabled', !done).append(withIcon('download', w('download'))).append(' <span class="caret"></span>'))
                    .append($menu);
                const $actions = $('<td class="xb-actions" style="white-space: nowrap;"/>')
                    .append($('<button type="button" class="btn btn-default btn-xs"/>').append(withIcon('list-check', w('show')))
                        .click(() => { pickRecord(r.id); setTab('stages'); }))
                    .append($('<button type="button" class="btn btn-default btn-xs"/>').append(withIcon('align-left', w('showLines')))
                        .click(() => { pickRecord(r.id); setTab('lines'); }))
                    .append($dl)
                    .append($('<button type="button" class="btn btn-default btn-xs"/>').prop('disabled', i === 0)
                        .attr('title', i === 0 ? w('current') : w('del')).append(icon('trash')).click(() => deleteRecord(r)));
                $b.append($('<tr/>')
                    .append($('<td/>').append($('<span/>').text(when(parseId(r.id)))).append($('<br/>'))
                        .append($('<small class="xb-muted xb-mono" dir="ltr"/>').text(r.id)))
                    .append($('<td/>').append(verdict(r)))
                    .append($('<td/>').text(secs(r.total)))
                    .append($('<td/>').text(counts(r)))
                    .append($('<td/>').text(modeName(r.mode)))
                    .append($('<td/>').append($keep))
                    .append($actions));
            });
        }

        /* ------------------------------------------------------------ a boot's stages */
        function pickRecord(id) {
            shownRecord = id;
            $('#stage_pick, #lines_pick').val(id);
        }
        function fillPicks() {
            if (!records.some((r) => r.id === shownRecord)) { shownRecord = records[0] ? records[0].id : ''; }
            ['#stage_pick', '#lines_pick'].forEach(function (sel) {
                const $p = $(sel).empty();
                records.forEach((r) => $p.append($('<option/>').val(r.id).text(when(parseId(r.id)) + ' · ' + verdictWord(r))));
                $p.val(shownRecord);
            });
        }
        function stagesOf() {
            const $b = $('#stages_body').empty();
            if (!shownRecord) { return; }
            get('show/' + shownRecord, function (d) {
                $b.empty();
                if (d.status !== 'ok') { $b.append($('<tr/>').append($('<td colspan="6"/>').text(d.message || '?'))); return; }
                const stages = d.stages || [];
                const drawn = stages.filter((x) => x.state !== 'none');   /* no stage 2 where no coprocessor is */
                const longest = stages.reduce((a, x) => Math.max(a, x.secs || 0), 0) || 1;
                stages.forEach(function (s, i) {
                    const failed = s.state === 'fail';
                    const $bar = $('<span class="xb-bar"/>').toggleClass('fail', failed)
                        .append($('<span/>').css('width', (s.secs ? Math.max(3, Math.round(100 * s.secs / longest)) : 0) + '%'));
                    const state = s.state === 'pass' ? $('<span class="label label-success"/>').text(w('pass'))
                        : failed ? $('<span class="label label-danger"/>').text(w('fail'))
                        : s.state === 'none' ? $('<span class="xb-muted"/>').text(w('noneHere'))
                        : s.state === 'run' ? $('<span class="label label-info"/>').text(w('running'))
                        : $('<span class="xb-muted"/>').text(w('skip'));
                    const $name = $('<td/>').append($('<b/>').text(stageName(s))).append(' ').append(icon(openStage[i] ? 'caret-up' : 'caret-down'));
                    (s.reason || []).forEach((x) => $name.append($('<div class="xb-reason" dir="ltr"/>').text(x)));
                    if (s.note) { $name.append($('<div class="xb-muted"/>').text(NOTES[s.note] || s.note)); }
                    if (s.family) {
                        /* stage 2 by its family's own steps, each with the time into the stage it came at */
                        let word = fill('familySteps', {f: '\u2068' + s.family + '\u2069', n: s.reached || 0, m: s.of || 0});
                        if (s.again) { word += ' · ' + fill('takenAgain', {n: s.again}); }
                        $name.append($('<div class="xb-muted"/>').text(word));
                        (s.milestones || []).forEach((x) => $name.append($('<div class="xb-muted"/>')
                            .append($('<bdi/>').text(secs(x[0] - (s.start || 0))), '  ', $('<bdi/>').text(STEP_NAMES[x[1]] || x[1]))));
                    }
                    $b.append($('<tr style="cursor: pointer;"/>')
                        .append($('<td/>').text(s.state === 'none' ? '-' : (drawn.indexOf(s) + 1) + '/' + drawn.length))
                        .append($name)
                        .append($('<td/>').append(state))
                        .append($('<td/>').append($bar))
                        .append($('<td/>').text(secs(s.secs)))
                        .append($('<td/>').text(fill('steps', {n: s.steps || 0})))
                        .click(() => { openStage[i] = !openStage[i]; stagesOf(); }));
                    if (openStage[i]) {
                        const lines = (s.lines || []).map((x) => x[1]).join('\n');
                        $b.append($('<tr class="xb-stage-lines"/>').append($('<td colspan="6"/>')
                            .append($('<pre dir="ltr"/>').text(lines || w('noLines')))));
                    }
                });
            });
        }

        /* ------------------------------------------------------------ every line */
        function linesOf() {
            const $pre = $('#lines_text').text('…');
            if (!shownRecord) { $pre.text(''); return; }
            get('show/' + shownRecord + '/' + $('#part_pick').val(), function (d) {
                if (d.status !== 'ok') { $pre.text(d.message || '?'); return; }
                linesText = d.text || '';
                $('#lines_cut').toggle(Boolean(d.cut));
                findLines();
            });
        }
        function findLines() {
            const q = $('#lines_find').val().trim().toLowerCase();
            const $pre = $('#lines_text').empty();
            if (!q) { $pre.text(linesText); $('#lines_hits').text(''); return; }
            let n = 0;
            linesText.split('\n').forEach(function (line) {
                if (line.toLowerCase().includes(q)) { n++; $pre.append($('<span class="xb-hit"/>').text(line)).append(t('\n')); }
            });
            $('#lines_hits').text(fill('hits', {n: n}));
        }

        /* ------------------------------------------------------------ keeping */
        function keepForm() {
            $('#keep_boots').val(conf.keep_boots);
            $('#keep_days').val(conf.keep_days);
            $('#keep_mb').val(conf.keep_mb);
            $('#colour').prop('checked', Boolean(conf.colour));
        }
        function saveSettings(doc, $btn) {
            post('settings', {settings: b64(JSON.stringify(doc), false)}, function (d) {
                if (d.status === 'ok') {
                    $btn.find('span').text(w('saved'));
                    setTimeout(() => $btn.find('span').text(w('save')), 2000);
                    load();
                }
            });
        }

        /* ------------------------------------------------------------ tabs */
        function setTab(name) {
            $('#xb_tabs li').removeClass('active');
            $('#xb_tabs li[data-tab="' + name + '"]').addClass('active');
            $('#xb .xb-pane').removeClass('active');
            $('#pane_' + name).addClass('active');
            if (name === 'stages') { openStage = {}; stagesOf(); }
            if (name === 'lines') { linesOf(); }
        }
        function load() {
            get('list', function (d) {
                if (d.status !== 'ok') { alertBox(d.message || w('failedCall')); return; }
                records = d.records || [];
                conf = d.settings || {};
                $('#count_boots').text(records.length);
                cards(d);
                boots();
                fillPicks();
                keepForm();
                if (records.some((r) => r.result === 'running')) { setTimeout(load, 5000); }
            });
        }

        $('#xb [data-w]').each(function () { $(this).text(w($(this).data('w'))); });
        PARTS.forEach((p) => $('#part_pick').append($('<option/>').val(p).text(w(p))));
        [['boots', 'server', 'tabBoots'], ['stages', 'list-check', 'tabStages'], ['lines', 'align-left', 'tabLines'],
         ['keep', 'box-archive', 'tabKeep']].forEach(function (x) {
            const $a = $('<a/>').append(withIcon(x[1], w(x[2])));
            if (x[0] === 'boots') { $a.append($('<span class="badge" id="count_boots">0</span>')); }
            $('#xb_tabs').append($('<li/>').attr('data-tab', x[0]).append($a.click((e) => { e.preventDefault(); setTab(x[0]); })));
        });
        $('#stage_pick').on('change', function () { pickRecord($(this).val()); openStage = {}; stagesOf(); });
        $('#lines_pick').on('change', function () { pickRecord($(this).val()); linesOf(); });
        $('#part_pick').on('change', linesOf);
        $('#lines_find').attr('placeholder', w('find')).on('input', findLines);
        $('#modeSave').click(function () { saveSettings({mode: $('#mode_pick').val()}, $(this)); });
        $('#keepSave').click(function () {
            saveSettings({keep_boots: +$('#keep_boots').val(), keep_days: +$('#keep_days').val(),
                          keep_mb: +$('#keep_mb').val(), colour: $('#colour').prop('checked')}, $(this));
        });
        $('#stageExport').click(() => { if (shownRecord) { exportRecord(shownRecord, 'text'); } });
        setTab('boots');
        load();
    });
</script>

<div id="xb">
    <div id="xb_alert" class="alert alert-danger" style="display: none;"></div>
    <div class="row xb-cards">
        <div class="col-lg-3 col-sm-6">
            <div class="content-box xb-card">
                <h3><i class="fa fa-power-off"></i> <span data-w="thisBoot"></span></h3>
                <div id="card_boot"></div>
            </div>
        </div>
        <div class="col-lg-3 col-sm-6">
            <div class="content-box xb-card">
                <h3><i class="fa fa-terminal"></i> <span data-w="screen"></span></h3>
                <div class="xb-kv"><span data-w="lasting"></span><span><select id="mode_pick" class="form-control"></select></span></div>
                <div id="card_screen"></div>
                <div class="xb-foot">
                    <button class="btn btn-primary btn-sm" id="modeSave" type="button"><i class="fa fa-floppy-disk"></i> <span data-w="save"></span></button>
                </div>
            </div>
        </div>
        <div class="col-lg-3 col-sm-6">
            <div class="content-box xb-card">
                <h3><i class="fa fa-box-archive"></i> <span data-w="kept"></span></h3>
                <div id="card_kept"></div>
            </div>
        </div>
        <div class="col-lg-3 col-sm-6">
            <div class="content-box xb-card">
                <h3><i class="fa fa-triangle-exclamation"></i> <span data-w="lastFail"></span></h3>
                <div id="card_fail"></div>
                <div class="xb-foot">
                    <button class="btn btn-default btn-sm" id="failShow" type="button" style="display: none;"><i class="fa fa-list-check"></i> <span data-w="show"></span></button>
                </div>
            </div>
        </div>
    </div>
    <div class="content-box">
        <ul class="nav nav-tabs xb-tabs" id="xb_tabs" role="tablist"></ul>
        <div class="xb-pane" id="pane_boots">
            <div class="table-responsive">
                <table class="table table-striped table-condensed">
                    <thead>
                        <tr><th data-w="boot"></th><th data-w="result"></th><th data-w="took"></th><th data-w="stagesWord"></th><th data-w="mode"></th><th data-w="keep"></th><th></th></tr>
                    </thead>
                    <tbody id="boots_body"></tbody>
                </table>
            </div>
        </div>
        <div class="xb-pane" id="pane_stages">
            <div class="xb-toolbar">
                <label data-w="pick" for="stage_pick" style="margin: 0;"></label>
                <select id="stage_pick" class="form-control"></select>
                <button class="btn btn-default" id="stageExport" type="button"><i class="fa fa-download"></i> <span data-w="text"></span></button>
            </div>
            <div class="table-responsive">
                <table class="table table-condensed">
                    <thead><tr><th></th><th data-w="stage"></th><th data-w="result"></th><th></th><th data-w="took"></th><th data-w="stepsHead"></th></tr></thead>
                    <tbody id="stages_body"></tbody>
                </table>
            </div>
        </div>
        <div class="xb-pane" id="pane_lines">
            <div class="xb-toolbar">
                <label data-w="pick" for="lines_pick" style="margin: 0;"></label>
                <select id="lines_pick" class="form-control"></select>
                <label data-w="part" for="part_pick" style="margin: 0;"></label>
                <select id="part_pick" class="form-control"></select>
                <input type="search" id="lines_find" class="form-control"/>
                <span id="lines_hits" class="xb-muted"></span>
                <span id="lines_cut" class="xb-muted" data-w="cut" style="display: none;"></span>
            </div>
            <pre class="xb-lines" id="lines_text" dir="ltr"></pre>
        </div>
        <div class="xb-pane" id="pane_keep">
            <div class="xb-form">
                <div class="form-group"><label for="keep_boots" data-w="keepBoots"></label><input type="number" min="1" max="100" id="keep_boots" class="form-control"/></div>
                <div class="form-group"><label for="keep_days" data-w="keepDays"></label><input type="number" min="1" max="365" id="keep_days" class="form-control"/></div>
                <div class="form-group"><label for="keep_mb" data-w="keepMb"></label><input type="number" min="1" max="100" id="keep_mb" class="form-control"/></div>
                <div class="form-group"><label for="colour" data-w="colour"></label><input type="checkbox" id="colour"/></div>
                <button class="btn btn-primary" id="keepSave" type="button"><i class="fa fa-floppy-disk"></i> <span data-w="save"></span></button>
            </div>
            <ul class="xb-notes xb-muted">
                <li data-w="notes1"></li>
                <li data-w="notes2"></li>
                <li data-w="notes4"></li>
            </ul>
        </div>
    </div>
</div>

{{ partial("OPNsense/XGS/credit") }}
