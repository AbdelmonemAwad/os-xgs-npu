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
    /* the heading of a section, as OPNsense's base_form draws one */
    .xgs-head { padding-top: 5px; padding-bottom: 5px; font-size: 16px; }
    /* The summary as cards, one for each thing a glance is for; the colours are the theme's text
       and a faint tint of it, so the cards read the same in the light theme and the dark one. */
    /* A grid rather than PAGE-DESIGN's flex row: six cards, so the sixth keeps the others' width
       on a row of its own instead of stretching across it. */
    .xgs-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 12px; padding: 15px; }
    .xgs-card { flex: 1 1 200px; min-width: 190px; border: 1px solid rgba(128, 128, 128, 0.25);
                border-inline-start: 4px solid #9e9e9e; border-radius: 3px; padding: 10px 14px;
                background-color: rgba(128, 128, 128, 0.04); }
    .xgs-card.ok { border-inline-start-color: #5cb85c; }
    .xgs-card.warn { border-inline-start-color: #f0ad4e; }
    .xgs-card .k { font-size: 11px; text-transform: uppercase; letter-spacing: .04em; opacity: 0.6; }
    .xgs-card .v { font-size: 19px; font-weight: 600; line-height: 1.3; margin: 2px 0; }
    .xgs-card .s { font-size: 12px; opacity: 0.7; }
    .xgs-card .fa { opacity: 0.35; float: inline-end; font-size: 18px; margin-top: 2px; }
    .xgs-card.bad { border-inline-start-color: #d9534f; }
    /* The chassis, drawn: every front port in the order the panel has them, each with its link as a
       light. Left to right in every language, as the metal is. The colours are the theme's where it
       gives them (XGS Silicon does), and the plugin's own judgement colours where it does not. */
    .xgs-panel { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 18px; padding: 15px 15px 0; direction: ltr; }
    .xgs-panel-group { display: flex; flex-direction: column; align-items: center; gap: 4px; }
    .xgs-panel-ports { display: flex; gap: 5px; }
    .xgs-port { display: inline-flex; flex-direction: column; align-items: center; justify-content: space-between;
                width: 30px; height: 34px; padding: 4px 0; box-sizing: border-box; border-radius: 4px;
                border: 1px solid rgba(128, 128, 128, 0.45); background-color: rgba(128, 128, 128, 0.10); }
    .xgs-port:hover, .xgs-port:focus { border-color: var(--xgs-copper, #c03e14); text-decoration: none; }
    .xgs-port .jack { width: 16px; height: 10px; border-radius: 2px; background-color: rgba(0, 0, 0, 0.55); }
    .xgs-port.cage .jack { width: 20px; height: 7px; border-radius: 1px; }
    .xgs-port .led { width: 6px; height: 6px; border-radius: 3px; background-color: rgba(128, 128, 128, 0.45); }
    .xgs-port.up .led { background-color: var(--xgs-up, #5cb85c); box-shadow: 0 0 4px var(--xgs-up, #5cb85c); }
    .xgs-panel-label { font-size: 11px; opacity: 0.65; font-family: monospace; }
    /* how much of what the board holds is in use, under the figure */
    .xgs-bar { height: 6px; border-radius: 3px; background-color: rgba(128, 128, 128, 0.20); margin-top: 5px; max-width: 360px; }
    .xgs-bar > span { display: block; height: 6px; border-radius: 3px; min-width: 2px;
                      background-color: var(--xgs-signal, #31708f); }
    /* A theme's line of one pixel beside a grid's rows makes them wider than the grid, and a bar stood under each
       table: without that line a bar is there when a column is out of view, and it leads to it. */
    .tabulator .tabulator-tableholder, .tabulator .tabulator-tableholder .tabulator-table { border-left-width: 0; border-right-width: 0; }
    /* a title of two words takes two lines; a word is never parted */
    .tabulator .tabulator-header .tabulator-col .tabulator-col-content .tabulator-col-title { white-space: normal; word-break: normal; }
    .xgs-fp-index { width: 4em; }
    .xgs-fp-value { width: 14em; }
    /* On a phone the fast path's counters stood outside the screen, for a name was one long word: it breaks
       behind an underscore there, and the value's column is as wide as its values. */
    @media (max-width: 767px) {
        #fp_rows code { white-space: normal; }
        .xgs-fp-index { width: 3em; }
        .xgs-fp-value { width: 1%; }
        #fp_rows td:last-child { white-space: nowrap; }
        #fp_rows td[colspan] { white-space: normal; }
        /* the last of twelve front ports stood outside it too */
        .xgs-panel-ports { flex-wrap: wrap; gap: 3px; }
        .xgs-port { width: 27px; }
    }
</style>

<script>
    $(document).ready(function () {
        /* Laid out as OPNsense's own status pages are: tabs, a striped table of what the coprocessor
           and its driver report, the datapath counters in OPNsense's grid, and the technical details
           in a table of their own. The API escapes every string it returns, so a value is inserted
           as it comes; only what this page builds itself is escaped here. */
        function val(s) {
            return (s === null || s === undefined || s === '') ? '&mdash;' : String(s);
        }

        /* The vendor version the driver detected (rpc.sfos), and what it does with the commands from
           36 on (rpc.cmd_shift). Both arrive as strings: "0" is a coprocessor it did not recognise,
           and a shift of -1 means it sends none of those commands. Null when the driver has neither. */
        function generation(gen) {
            if (gen === null || gen === undefined || gen === '') {
                return null;
            }
            return String(gen) === '0' ? "{{ lang._('not recognised') }}" : String(gen);
        }
        function generation_shift(gen, shift) {
            const g = generation(gen), s = Number(shift);
            if (g === null || shift === null || shift === undefined || shift === '' || isNaN(s) || s === 0) {
                return g;
            }
            return g + ' &mdash; ' + (s < 0 ? "{{ lang._('commands 36+ not sent') }}" :
                s === 1 ? "{{ lang._('commands 36+ shifted by one') }}" :
                "{{ lang._('commands 36+ shifted by %s') }}".replace('%s', s));
        }

        function badge(on, yes, no) {
            return '<span class="label label-' + (on ? 'success' : 'default') + '">' + (on ? yes : no) + '</span>';
        }

        /* A value without a letter of a right-to-left script is set left to right on its own: in an
           Arabic page the bidirectional algorithm would otherwise draw "8 / 16" as "16 / 8",
           "1.6 MB / 90.0 MB" as "MB / 90.0 MB 1.6" and "1.0.0-beta.1" as "beta.1-1.0.0". One that
           holds an element is left as it is: whoever made it has set its parts. */
        function figures(v) {
            return /[<\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFF]/.test(String(v)) ? v : '<bdi dir="ltr">' + v + '</bdi>';
        }

        /* The direction of a line that begins with a name. dir="auto" goes by the first letter alone: an
           Arabic line that begins with "NetFlow" or with a port's name was set left to right, its words
           torn apart. Here one letter of a right-to-left script anywhere in the line is enough. */
        function line_dir(text) {
            return /[\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFF]/.test(String(text)) ? 'rtl' : 'auto';
        }

        function card(cls, icon, key, value, sub) {
            return '<div class="xgs-card ' + cls + '"><i class="fa ' + icon + '"></i>' +
                '<div class="k">' + key + '</div><div class="v">' + figures(value) + '</div>' +
                '<div class="s">' + (sub || '&nbsp;') + '</div></div>';
        }

        /* A row is [label, value] or [label, value, share]: a share from 0 to 1 draws a bar of how
           much of what the board holds is in use. */
        function rows($body, list) {
            $body.empty();
            list.forEach(function (r) {
                let bar = '';
                if (typeof r[2] === 'number' && isFinite(r[2])) {
                    bar = '<div class="xgs-bar"><span style="width: ' +
                        Math.max(0, Math.min(100, r[2] * 100)).toFixed(1) + '%;"></span></div>';
                }
                $body.append('<tr><td style="width: 30%;">' + r[0] + '</td><td>' + figures(val(r[1])) + bar + '</td></tr>');
            });
        }

        function share(used, max) {
            return (max === null || max === undefined || Number(max) <= 0) ? undefined :
                Number(used || 0) / Number(max);
        }

        /* The front panel: the ports in the order the driver made them, which is the panel's own -
           the two cages, Port1 to Port8, the other two cages and the expansion module on the XGS
           3300; Port1 to Port12 and the two cages on the XGS 136 - in a group for each kind. */
        function panel(ports) {
            const list = (ports && ports.ports) || [];
            const groups = [];
            list.forEach(function (p) {
                const name = String(p.label || p.device || '');
                const kind = /^Port\d/.test(name) ? 'copper' : (/^F\d/.test(name) ? 'cage' : 'module');
                if (!groups.length || groups[groups.length - 1].kind !== kind) {
                    groups.push({kind: kind, ports: []});
                }
                groups[groups.length - 1].ports.push(p);
            });
            if (!groups.length) {
                return '';
            }
            let html = '<div class="xgs-panel" role="img" aria-label="{{ lang._('The front panel') }}">';
            groups.forEach(function (g) {
                html += '<div class="xgs-panel-group"><div class="xgs-panel-ports">';
                g.ports.forEach(function (p) {
                    const up = String(p.status || '').indexOf('active') === 0;
                    /* What OPNsense assigned the port as comes as its key, description and address
                       (portmap.py, assignments()), and until 2026-11-06 it was joined as it came: the
                       tooltip read "[object Object]" (the review's G7). The description, as XGS: Ports
                       names it. The API escapes all but a quote, which would end the attribute. */
                    const title = [p.label, p.assigned && p.assigned.descr, up ? p.media : "{{ lang._('no link') }}", p.mac]
                        .filter(function (s) { return s; }).join(' - ').replace(/"/g, '&quot;');
                    html += '<a class="xgs-port' + (g.kind === 'copper' ? '' : ' cage') + (up ? ' up' : '') +
                        '" href="/ui/xgs/ports" title="' + title + '"><span class="jack"></span><span class="led"></span></a>';
                });
                const first = g.ports[0].label, last = g.ports[g.ports.length - 1].label;
                html += '</div><div class="xgs-panel-label">' + (first === last ? first : first + ' - ' + last) + '</div></div>';
            });
            return html + '</div>';
        }

        /* The last restart, as the host's chipset recorded it at this boot (reset_reason.py): the
           cause that matters most among the bits it set, judged as the cards are. */
        /* What the driver says of its link, in the page's language, with the driver's own words small behind it
           where they say more: the register the handshake was read from, and who has set its part of it. */
        function handshake(s) {
            if (!s) {
                return null;
            }
            const done = /^completed\b/.test(s), rest = done ? s.replace(/^completed[;,]?\s*/, '') : s;
            return badge(done, "{{ lang._('completed') }}", "{{ lang._('not completed') }}") +
                (rest ? ' <small class="text-muted"><bdi dir="ltr">' + rest + '</bdi></small>' : '');
        }
        /* The line under it: how many of its rings one family's driver uses, whether its link is up on the other. */
        function rings(s) {
            const m = /^(\d+) of (\d+) rings\b/.exec(s || '');
            if (/^link (up|down)$/.test(s || '')) {
                return ["{{ lang._('Link') }}", badge(s === 'link up', "{{ lang._('up') }}", "{{ lang._('down') }}")];
            }
            return ["{{ lang._('Rings in use') }}", m ? m[1] + " {{ lang._('of') }} " + m[2] : s];
        }
        /* And of the technical details: one family's driver counts heartbeats where the other has a status word. */
        function beats(s) {
            const m = /^(\d+) heartbeats$/.exec(s || '');
            return m ? ["{{ lang._('Heartbeats') }}", Number(m[1]).toLocaleString()] : ["{{ lang._('Host status') }}", s];
        }

        function restart(r) {
            if (!r) {
                return card('off', 'fa-power-off', "{{ lang._('Last restart') }}", "{{ lang._('not recorded') }}",
                    "{{ lang._('read from the chipset at each boot') }}");
            }
            const bits = r.bits || [];
            const has = function (list) { return list.some(function (b) { return bits.indexOf(b) >= 0; }); };
            let cls = 'ok', what = "{{ lang._('power on') }}";
            if (has([27, 31, 30])) { cls = 'bad'; what = "{{ lang._('an uncorrected hardware error') }}"; }
            else if (has([23])) { cls = 'bad'; what = "{{ lang._('the processor shut down') }}"; }
            else if (has([0, 9])) { cls = 'bad'; what = "{{ lang._('overheating') }}"; }
            else if (has([25])) { cls = 'warn'; what = "{{ lang._('the hardware watchdog') }}"; }
            else if (has([24, 29])) { cls = 'warn'; what = "{{ lang._('a failed boot') }}"; }
            else if (has([16, 22, 26])) { cls = 'warn'; what = "{{ lang._('the reset pin') }}"; }
            else if (has([1, 2, 4])) { cls = 'warn'; what = "{{ lang._('the power button') }}"; }
            else if (has([17, 18, 19, 20])) { what = "{{ lang._('a reboot') }}"; }
            else if (has([21])) { what = "{{ lang._('a sleep state') }}"; }
            const when = r.boot ? new Date(r.boot * 1000).toLocaleString() : '';
            return card(cls, 'fa-power-off', "{{ lang._('Last restart') }}", what,
                when ? "{{ lang._('since') }}" + ' ' + '<bdi dir="ltr">' + when + '</bdi>' : '');
        }

        /* The board's own health, as status.py's appliance() reads it: its temperatures, fans, power
           supplies and reset button - the XGS 3300's from its CPLD, board 201's from its coprocessor's
           driver, os-fanctl and its board controller. The card says Normal, or the first thing wrong:
           a supply not good, a fan under speed; the rows below the cards say all of it. */
        const HEALTH_NAMES = {
            cpu: "{{ lang._('CPU') }}",
            coprocessor: "{{ lang._('Coprocessor') }}",
            inlet: "{{ lang._('Inlet air') }}",
            memory: "{{ lang._('Coprocessor memory') }}",
            switch: "{{ lang._('Switch chip') }}",
            sfp_phy: "{{ lang._('F1/F2 PHY') }}",
            module_phy: "{{ lang._('Module PHY') }}"
        };
        function degrees(c) {
            return '<bdi dir="ltr">' + Number(c).toFixed(1) + '&nbsp;&deg;C</bdi>';
        }
        function fan_name(f) {
            return f.number !== undefined ? "{{ lang._('Fan %s') }}".replace('%s', f.number) : val(f.name);
        }
        function fan_speed(f) {
            return '<bdi dir="ltr">' + Number(f.rpm).toLocaleString() + ' rpm' +
                (f.duty !== undefined && f.duty !== null ? ', ' + f.duty + '%' : '') + '</bdi>';
        }
        function appliance_card(a) {
            if (!a || (!(a.temperatures || []).length && !(a.fans || []).length)) {
                return '';
            }
            let cls = 'ok', what = "{{ lang._('Normal') }}";
            const slow = (a.fans || []).filter(function (f) { return f.under; });
            const internal = (a.power || []).filter(function (p) { return p.name === 'internal'; })[0];
            if (internal && !internal.good) {
                cls = 'bad';
                what = "{{ lang._('Internal supply') }}" + ': ' + "{{ lang._('not good') }}";
            } else if (slow.length) {
                cls = 'warn';
                what = fan_name(slow[0]) + ': ' + "{{ lang._('under speed') }}";
            }
            const sub = (a.temperatures || []).filter(function (t) { return t.name === 'cpu' || t.name === 'coprocessor'; })
                .map(function (t) { return HEALTH_NAMES[t.name] + ' ' + degrees(t.celsius); }).join(' &middot; ');
            return card(cls, 'fa-heartbeat', "{{ lang._('Appliance health') }}", what, sub);
        }
        function appliance_rows(a) {
            if (!a) {
                return [];
            }
            const list = (a.temperatures || []).map(function (t) {
                return [HEALTH_NAMES[t.name] || val(t.name), degrees(t.celsius)];
            });
            (a.fans || []).forEach(function (f) {
                list.push([fan_name(f), fan_speed(f) + (f.under ? ' <span class="label label-warning">' +
                    "{{ lang._('under speed') }}" + '</span>' : '')]);
            });
            (a.power || []).forEach(function (p) {
                list.push([p.name === 'internal' ? "{{ lang._('Internal supply') }}" : "{{ lang._('External supply') }}",
                    p.good ? "{{ lang._('good') }}" : (p.name === 'internal' ?
                        '<span class="label label-danger">' + "{{ lang._('not good') }}" + '</span>' :
                        "{{ lang._('not good or absent') }}")]);
            });
            if (a.reset_button !== undefined) {
                list.push(["{{ lang._('Reset button') }}", a.reset_button ? "{{ lang._('pressed') }}" : "{{ lang._('not pressed') }}"]);
            }
            if (a.reset_flag1) {
                list.push(["{{ lang._('Reset flag 1') }}", "{{ lang._('raised') }}"]);
            }
            if (a.cpld) {
                list.push(["{{ lang._('CPLD') }}", '<code>' + val(a.cpld) + '</code>']);
            }
            return list;
        }

        /*
         * The coprocessor's own Linux as scripts/xgs/health.py last read it, every five minutes: up
         * for how long, its load on its cores, its memory. A coprocessor that restarted on its own
         * is up for less time than the host.
         */
        function health(h) {
            if (!h || (h.uptime_s === undefined && !h.error)) {
                return '<span class="text-muted">' + "{{ lang._('not read yet') }}" + '</span>';
            }
            if (h.uptime_s === undefined) {
                /* as the API escaped it, like every value here: escaped again by .text() until
                   2026-11-06, a < in the reason read &lt; (the review's G9) */
                return '<span class="text-warning">' + h.error + '</span>';
            }
            const d = Math.floor(h.uptime_s / 86400), hh = Math.floor(h.uptime_s % 86400 / 3600),
                mm = Math.floor(h.uptime_s % 3600 / 60);
            const up = (d ? d + ' ' + "{{ lang._('d') }}" + ' ' : '') + hh + ' ' + "{{ lang._('h') }}" + ' ' + mm + ' ' + "{{ lang._('min') }}";
            const parts = ["{{ lang._('up') }}" + ' ' + up];
            if (h.load) {
                /* one sentence, not three words: "on" alone is a switch's state in other languages */
                parts.push((h.cpus ? "{{ lang._('load {load} on {n} cores') }}".replace('{n}', h.cpus)
                    : "{{ lang._('load {load}') }}").replace('{load}', h.load.join(' / ')));
            }
            if (h.mem_total_kb) {
                parts.push("{{ lang._('memory') }}" + ' ' + Math.round((h.mem_available_kb || 0) / 1024).toLocaleString() + ' ' +
                    "{{ lang._('of') }}" + ' ' + Math.round(h.mem_total_kb / 1024).toLocaleString() + ' MB ' + "{{ lang._('available') }}");
            }
            return parts.join(' &middot; ') + ' <small class="text-muted">' + "{{ lang._('read') }}" + ' ' +
                new Date(h.at * 1000).toLocaleTimeString() + '</small>';
        }

        /*
         * The heartbeat with the fast path, as the driver keeps it (dev.octep.0.heartbeat): asked every
         * five seconds, late after 15 without an answer, taken as stopped at 30 - on the XGS 136 an
         * answer is the beat taken off the host's queue. "Not asked" when heartbeat.on is 0, and on an
         * OCTEON TX coprocessor of vendor version 21, whose fast path has no answer to it.
         */
        function heartbeat(h) {
            if (!h || h.on === 0 || h.state === 'off') {
                return '<span class="text-muted">' + "{{ lang._('not asked') }}" + '</span>';
            }
            const secs = Math.round((h.since_answer_ms || 0) / 1000);
            let text;
            if (h.state === 'alive') {
                text = '<span class="text-success">' + "{{ lang._('answering') }}" + '</span>' +
                    (h.rtt_us !== null && h.rtt_us !== undefined ? ' &middot; <bdi dir="ltr">' + h.rtt_us + ' µs</bdi>' : '');
            } else if (h.state === 'waiting') {
                text = '<span class="text-muted">' + "{{ lang._('asked, no answer yet') }}" + '</span>';
            } else if (h.state === 'late') {
                text = '<span class="text-warning">' + "{{ lang._('no answer for') }}" + ' ' + secs + ' ' + "{{ lang._('s') }}" + '</span>';
            } else {
                text = '<span class="text-danger">' + "{{ lang._('taken as stopped') }}" + ' &middot; ' +
                    "{{ lang._('no answer for') }}" + ' ' + secs + ' ' + "{{ lang._('s') }}" + '</span>';
            }
            if (h.deaths) {
                text += ' <small class="text-muted">' + "{{ lang._('times taken as stopped since boot') }}" + ': ' + h.deaths + '</small>';
            }
            return text;
        }

        /* The Intrusion Detection, when what the coprocessor carries no longer reaches it (status.py,
           intrusion_detection): said here and on XGS: Settings, because nothing else says it. */
        function ids_note(ids) {
            if (!ids || ids.uninspected !== true) {
                return '';
            }
            /* the interfaces' names as the API escaped them, not escaped again as they were until
               2026-11-06 (the review's G9) */
            const where = (ids.interfaces || []).join(', ');
            let text = '<p><b>' + "{{ lang._('The Intrusion Detection does not see what the coprocessor carries') }}" + '</b></p><p>' +
                (ids.mode === 'ids' ?
                    "{{ lang._('It listens on %s in IDS mode. A connection the coprocessor carries no longer crosses this firewall, so Suricata sees how each one starts and nothing after it: an alert that would come later does not come.') }}" :
                    "{{ lang._('It inspects %s in IPS mode. A connection the coprocessor carries no longer crosses this firewall, so Suricata sees how each one starts and nothing after it, and cannot drop what comes later.') }}"
                ).replace('%s', where) + '</p>';
            if (ids.mode !== 'ids') {
                text += '<p>' + "{{ lang._('Inspect, then hardware, on the Security tab of XGS: Settings, sends each new connection through it first, for its first megabyte; it needs the Netmap mode and Cut in hardware.') }}" + '</p>';
            }
            text += '<p>' + "{{ lang._('For Suricata to see every frame, list what it must see under Never offloaded, or turn Accelerate connections automatically off: this firewall then carries it, at its own speed.') }}" + '</p>';
            return '<div class="alert alert-warning" role="alert" style="margin: 15px 15px 0;">' + text + '</div>';
        }

        /* A port the Intrusion Detection inspects in IPS mode at an MTU its netmap adapter cuts
           (status.py, intrusion_detection.mtu_over, from ids_mtu.py). The emulated adapter carries a
           frame in one 2,048-byte buffer; at MTU 9000 larger frames are cut and Suricata may exit
           without a word (measured on an XGS 136, 2026-11-11). Also in the log at each apply. */
        function mtu_note(ids) {
            const over = (ids && ids.on === true && ids.mtu_over) || [];
            if (!over.length) {
                return '';
            }
            const rows = over.map(function (p) {
                /* filled in one pass, so a name holding %s is not filled in again */
                const vals = [p.interface, p.device, p.mtu,
                    p.adapter === 'native' ? "{{ lang._('native netmap adapter') }}" : "{{ lang._('emulated netmap adapter') }}",
                    p.carries];
                let n = 0;
                const said = "{{ lang._('%s (%s): MTU %s, the largest its %s carries is %s') }}"
                    .replace(/%s/g, function () { return String(vals[n++]); });
                return '<li dir="' + line_dir(said) + '">' + said + '</li>';
            }).join('');
            const text = '<p dir="auto"><b>' + "{{ lang._('Intrusion Detection cuts large frames on these ports') }}" + '</b></p>' +
                '<ul>' + rows + '</ul><p dir="auto">' +
                "{{ lang._('In IPS mode Suricata reads a port through netmap, and a frame larger than its adapter carries is cut; Suricata may not start at all.') }}" +
                '</p><p dir="auto">' +
                "{{ lang._('Set the MTU of the ports the Intrusion Detection inspects to 1500, or, on the XGS 136, use the native adapter: hw.npuep.netmap at 1 and dev.netmap.buf_size at 9216 in System: Settings: Tunables, then reboot.') }}" +
                '</p>';
            return '<div class="alert alert-warning" role="alert" style="margin: 15px 15px 0;">' + text + '</div>';
        }

        /* What the Hardware offloading card's Off means. Both settings are on in a new install
           since 2026-11-14 (XGS.xml), and an appliance installed before keeps what it saved; until
           both are on no connection runs in hardware: what the coprocessor can do for a connection
           waits for them. Said in a sentence,
           because a grey card does not say it. Each paragraph takes its direction from its own
           text (dir="auto"): a sentence not yet translated keeps its full stop at its end on a
           right-to-left page. */
        function offload_note(off, g) {
            const offOn = off && off.offload_bit_requested === true;
            const autoOn = g && g.flow_auto === '1';
            if (offOn && autoOn) {
                return '';
            }
            const text = '<p dir="auto"><b>' + "{{ lang._('Connections run on this firewall') }}" + '</b></p><p dir="auto">' +
                (offOn ?
                    "{{ lang._('Hardware offloading is on, but Accelerate connections automatically is off, so no connection is put in hardware.') }}" :
                    "{{ lang._('Hardware offloading is off: the coprocessor passes every frame to this firewall and runs no connection itself.') }}") +
                '</p><p dir="auto"><a href="/ui/xgs/settings#xgs-acceleration">' + "{{ lang._('Both are on the Acceleration tab of XGS: Settings.') }}" + '</a></p>';
            return '<div class="alert alert-info" role="alert" style="margin: 15px 15px 0;">' + text + '</div>';
        }

        /* The fast path's share of the frames that arrived on the front ports, since the driver
           attached, and each reason the flow maker left a connection with this firewall, as the
           driver counts it (status.py, fastpath_share): only the counters this family's driver has.
           netmap and netmap_cut count a connection on any port in netmap mode, whatever reads it
           there: the driver sees the port's netmap capability, not its reader, so one count holds
           the ports the Intrusion Detection reads in IPS mode and those Zenarmor protects, and the
           rows name both (until 2026-12-22 they named the first alone). */
        const REASONS = {
            excluded: "{{ lang._('Never offloaded, as set on XGS: Settings') }}",
            netmap: "{{ lang._('On a port in netmap mode: the Intrusion Detection in IPS mode, or Zenarmor') }}",
            netmap_cut: "{{ lang._('Inspected, on a port in netmap mode: the Intrusion Detection in IPS mode, or Zenarmor') }}",
            divert: "{{ lang._('Handed to the Intrusion Detection by a firewall rule (Divert-to)') }}",
            ipv6: "{{ lang._('IPv6 that pf translates') }}",
            nat_both: "{{ lang._('Source and destination both translated by pf, as with NAT reflection') }}",
            ppp: "{{ lang._('Out of a PPP link, such as PPPoE') }}",
            ipsec: "{{ lang._('Covered by an IPsec policy') }}",
            bridged: "{{ lang._('Bridged, and not a pair the coprocessor can bridge') }}",
            vlan: "{{ lang._('On a VLAN the coprocessor does not carry') }}",
            dscp: "{{ lang._('A DSCP mark the coprocessor cannot write: on IPv6, or into an IPsec tunnel\'s own header') }}",
            table_full: "{{ lang._('The flow table was full') }}",
            next_hops_full: "{{ lang._('The next-hop table was full') }}",
            remake_held: "{{ lang._('Given back soon after it was made, held a while') }}",
            refused: "{{ lang._('Refused by the coprocessor') }}"
        };
        function fastpath_card(fp) {
            const s = fp && typeof fp.share === 'number' ? fp.share : null;
            return card('', 'fa-tachometer', "{{ lang._('Fast path share') }}",
                s === null ? '&mdash;' : (s * 100).toFixed(s > 0 && s < 0.01 ? 2 : 1) + ' %',
                s === null ? "{{ lang._('nothing counted yet') }}" : "{{ lang._('of the frames since the driver started') }}");
        }
        /* While the Intrusion Detection is on in IPS mode: what the driver put on the inspected path, and what was
           lost in front of Suricata on everything it reads, because it was late and the queue there was full
           (status.py, intrusion_detection.lost: the interfaces count it, and no other page shows it) */
        function inspected_rows(ids) {
            const lost = (ids && ids.lost) || [];
            const n = function (v) { return '<bdi dir="ltr">' + Number(v).toLocaleString() + '</bdi>'; };
            const list = [];
            if (ids && ids.handed !== null && ids.handed !== undefined) {
                list.push(["{{ lang._('Frames handed to the Intrusion Detection') }}" + ' <small class="text-muted"><code>oxips0</code></small>',
                    n(ids.handed)]);
            }
            if (lost.length) {
                const where = lost.filter(function (p) { return Number(p.frames) > 0; }).map(function (p) {
                    return '<bdi>' + (p.interface ? p.interface + ' (' + p.device + ')' : p.device) + ': ' + n(p.frames) + '</bdi>';
                });
                list.push(["{{ lang._('Lost in front of the Intrusion Detection, because it was late') }}" +
                    ' <small class="text-muted"><code>Idrop</code></small>',
                    n(lost.reduce(function (sum, p) { return sum + Number(p.frames); }, 0)) +
                    (where.length ? ' <small class="text-muted">' + where.join(' &middot; ') + '</small>' : '')]);
            }
            return list;
        }
        function fastpath_rows(fp, ids) {
            if (!fp) {
                return inspected_rows(ids);
            }
            const n = function (v) { return '<bdi dir="ltr">' + Number(v).toLocaleString() + '</bdi>'; };
            let list = [];
            if (fp.forwarded_frames !== null && fp.forwarded_frames !== undefined) {
                list.push(["{{ lang._('Frames the coprocessor forwarded itself') }}", n(fp.forwarded_frames),
                    typeof fp.share === 'number' ? fp.share : undefined]);
            }
            if (fp.host_frames !== null && fp.host_frames !== undefined) {
                list.push(["{{ lang._('Frames handed to this firewall') }}", n(fp.host_frames)]);
            }
            list = list.concat(inspected_rows(ids));
            (fp.reasons || []).forEach(function (r) {
                list.push([(REASONS[r.key] || val(r.key)) + ' <small class="text-muted"><code>' + r.counter + '</code></small>',
                    n(r.count) + ' ' + (r.unit === 'connections' ? "{{ lang._('connections') }}" : "{{ lang._('attempts') }}")]);
            });
            return list;
        }

        /*
         * The coprocessor's memory errors (hw-10), in a block of its own under the cards: its EDAC
         * counters as scripts/xgs/health.py reads them every five minutes - the errors corrected and
         * the ones not - against XGS: Settings' alert. Only the XGS 3300 registers these counters; the
         * ARMADA family none, so there they are not read.
         */
        function ecc_card(fam, h, g) {
            const key = "{{ lang._('Memory errors (ECC)') }}";
            if (fam === 'armada' || (h && h.edac && !h.edac.counters)) {
                return card('', 'fa-shield', key, '&mdash;', "{{ lang._('not read on this model') }}");
            }
            if (!h || !h.edac) {
                return card('', 'fa-shield', key, '&mdash;', "{{ lang._('not read yet') }}");
            }
            /* the settings are XGS: Settings' to read: without them the alert is not named */
            const e = h.edac, known = g.ecc_alert !== undefined && g.ecc_alert !== '', limit = Number(g.ecc_alert);
            const sub = (!known ? "{{ lang._('corrected / uncorrected') }}" :
                limit > 0 ? "{{ lang._('corrected / uncorrected; alert at %s corrected') }}".replace('%s', limit) :
                "{{ lang._('corrected / uncorrected; no alert for corrected errors') }}") +
                (h.ecc_alert_at ? ' &middot; ' + "{{ lang._('last alert') }}" + ' ' + new Date(h.ecc_alert_at * 1000).toLocaleString() : '');
            return card(e.uncorrected ? 'bad' : (h.ecc_alert_at || (known && limit > 0 && e.corrected >= limit) ? 'warn' : 'ok'),
                'fa-shield', key, e.corrected + ' / ' + e.uncorrected, sub);
        }

        function render(st, ports, ipsec, settings) {
            $('#xgs_ids').html(ids_note(st && st.intrusion_detection));
            $('#xgs_ids_mtu').html(mtu_note(st && st.intrusion_detection));
            /* the board's health whether or not the driver attached: its fans and supplies are not the
               coprocessor's */
            /* not named health: that is the coprocessor's own Linux, drawn under Coprocessor link */
            const board_rows = appliance_rows(st && st.appliance);
            rows($('#xgs_health'), board_rows);
            $('#xgs_health_head').toggle(board_rows.length > 0);
            if (!st || st.present !== true) {
                $('#xgs_cards').html(card('warn', 'fa-microchip', "{{ lang._('Coprocessor') }}",
                    "{{ lang._('not attached') }}",
                    st && st.message ? st.message : "{{ lang._('the coprocessor driver is not attached') }}") +
                    appliance_card(st && st.appliance));
                $('#xgs_link, #xgs_limits, #xgs_fastpath, #xgs_rpc, #xgs_raw, #xgs_offload, #xgs_ecc').empty();
                $('#xgs_fastpath_head').hide();
                return;
            }
            const b = st.board || {}, dr = st.driver || {}, hs = st.handshake || {},
                rpc = st.rpc || {}, nwa = st.netagent || {}, off = st.offload || {},
                g = (settings && settings.xgs && settings.xgs.general) || {};
            $('#xgs_offload').html(offload_note(off, g));
            const family = b.family === 'octeontx' ? 'OCTEON TX' : (b.family === 'armada' ? 'ARMADA' : val(b.family));
            const linked = String(hs.state || '').indexOf('completed') === 0 || dr.ready === 1;
            const plist = (ports && ports.ports) || [];
            const up = plist.filter(function (p) { return String(p.status || '').indexOf('active') === 0; }).length;
            const extra = (ports && ports.module && ports.module.extra) || [];
            /* what the engine holds now, as scripts/xgs/ipsec.py counts it for either family */
            const sas = ipsec && ipsec.summary ?
                Number(ipsec.summary.live_encrypt || 0) + Number(ipsec.summary.live_decrypt || 0) : 0;
            const ipsecOn = ipsec && ipsec.tunable && ipsec.tunable.value === '1';
            const offOn = off.offload_bit_requested === true;
            const sw = (ports && ports.switch) || '';

            let cards = '';
            const stopped = st.heartbeat && st.heartbeat.state === 'dead';
            cards += card(linked && !stopped ? 'ok' : 'warn', 'fa-microchip', "{{ lang._('Coprocessor') }}", family,
                stopped ? "{{ lang._('its fast path is not answering') }}" :
                (linked ? "{{ lang._('attached, link up') }}" : "{{ lang._('not attached') }}"));
            cards += appliance_card(st.appliance);
            cards += card(offOn ? 'ok' : 'off', 'fa-bolt', "{{ lang._('Hardware offloading') }}",
                offOn ? "{{ lang._('On') }}" : "{{ lang._('Off') }}",
                /* with offloading off nothing is accelerated, whatever the flow maker's setting says */
                offOn && g.flow_auto === '1' ? "{{ lang._('connections accelerated automatically') }}" : "{{ lang._('no automatic acceleration') }}");
            cards += fastpath_card(st.fastpath);
            cards += card(ipsecOn ? 'ok' : 'off', 'fa-lock', "{{ lang._('IPsec engine') }}",
                ipsecOn ? (ipsec.held_text || String(sas)) : "{{ lang._('Off') }}",
                ipsecOn ? "{{ lang._('in the coprocessor') }}" : "{{ lang._('the host encrypts') }}");
            cards += card(up > 0 ? 'ok' : 'warn', 'fa-plug', "{{ lang._('Front ports') }}",
                up + ' / ' + plist.length, extra.length ? extra.length + ' ' + "{{ lang._('on the expansion module') }}" : "{{ lang._('with link') }}");
            /* on the XGS 136 the network agent sets the switch's limit from each port's MTU (issue 706) */
            cards += card(sw.indexOf('10,240') >= 0 || sw.indexOf('network agent') >= 0 ? 'ok' : 'off', 'fa-sitemap', "{{ lang._('Switch chip') }}",
                sw.indexOf('network agent') >= 0 ? "{{ lang._('Follows the MTU') }}" :
                sw.indexOf('10,240') >= 0 ? "{{ lang._('Jumbo frames') }}" : (g.switch_jumbo === '0' ? "{{ lang._('2,048 bytes') }}" : '&mdash;'),
                sw ? sw.split(' ').slice(0, 3).join(' ') : "{{ lang._('set at the end of each boot') }}");
            if (b.rnd) {
                cards += card('warn', 'fa-flask', "{{ lang._('This model') }}", b.model ? b.model : ('AMDA0' + b.assembly),
                    "{{ lang._('untested: research and development, no appliance to test on') }}");
            }
            cards += restart(st.reset);
            $('#xgs_cards').html(cards);
            $('#xgs_ecc').html(ecc_card(b.family, st.health, g));
            $('#xgs_panel').html(panel(ports));
            rows($('#xgs_link'), [
                ["{{ lang._('Board') }}", b.assembly ? (b.model ? b.model + ', ' : '') + 'AMDA0' + b.assembly + ' (' + family + ')' : null],
                /* as the API returns it, which has escaped it already - escaped again it read &amp;lt; */
                ["{{ lang._('Serial number') }}", b.serial ? '<code>' + b.serial + '</code>' : null],
                ["{{ lang._('Driver') }}", dr.description],
                ["{{ lang._('Handshake') }}", handshake(hs.state)],
                rings(hs.rings_in_use),
                ["{{ lang._('Virtual functions') }}", hs.vfs],
                ["{{ lang._('Its own Linux') }}", health(st.health)],
                ["{{ lang._('Fast path') }}", heartbeat(st.heartbeat)]
            ]);
            /* What the board itself says it holds, and what this host allocated of it and uses now. */
            const lim = st.limits || {};
            function num(n) { return (n === null || n === undefined) ? null : Number(n).toLocaleString(); }
            function of(used, max) {
                return (max === null || max === undefined) ? null :
                    num(used === null || used === undefined ? 0 : used) + ' ' + "{{ lang._('of') }}" + ' ' + num(max);
            }
            rows($('#xgs_limits'), [
                ["{{ lang._('Platform') }}", lim.platform],
                ["{{ lang._('Connections the board holds') }}", num(lim.board_connections)],
                ["{{ lang._('Connections in hardware') }}", of(lim.connections_in_use, lim.connections_max),
                    share(lim.connections_in_use, lim.connections_max)],
                ["{{ lang._('Next hops in use') }}", of(lim.next_hops_in_use, lim.next_hops_max),
                    share(lim.next_hops_in_use, lim.next_hops_max)],
                ["{{ lang._('IPsec associations the board holds') }}", num(lim.board_associations)],
                ["{{ lang._('Transmit queues') }}", lim.transmit_queues],
                ["{{ lang._('Flow writes') }}", lim.flow_writes === 'posted on the high-priority ring' ?
                    "{{ lang._('posted on the high-priority ring') }}" :
                    (lim.flow_writes ? "{{ lang._('each one waited for') }}" : null)],
                ["{{ lang._('Connections made at most') }}", lim.made_at_most === null || lim.made_at_most === undefined ? null :
                    num(lim.made_at_most) + ' ' + (lim.made_per === 'second' ? "{{ lang._('a second') }}" : "{{ lang._('a sweep, one sweep a second') }}")],
                ["{{ lang._('IPv6 connections left with the host') }}", num(lim.ipv6_refused)]
            ].filter(function (r) { return r[1] !== null && r[1] !== undefined; }));
            const fp_rows = fastpath_rows(st.fastpath, st.intrusion_detection);
            rows($('#xgs_fastpath'), fp_rows);
            $('#xgs_fastpath_head').toggle(fp_rows.length > 0);
            rows($('#xgs_rpc'), [
                ["{{ lang._('Control facility ready') }}", badge(rpc.ready === 1, "{{ lang._('yes') }}", "{{ lang._('no') }}")],
                ["{{ lang._('Port control ready') }}", badge(nwa.ready === 1 && nwa.silent !== 1, "{{ lang._('yes') }}", "{{ lang._('no') }}")],
                ["{{ lang._('Port commands issued') }}", nwa.commands],
                ["{{ lang._('Port command timeouts') }}", nwa.timeouts],
                ["{{ lang._('Last command') }}", rpc.last]
            ]);
            rows($('#xgs_raw'), (dr.pcie_order !== undefined && dr.pcie_order !== null ?
                [["{{ lang._('PCIe ordering') }}", dr.pcie_order]] : []).concat([
                ["{{ lang._('Rings') }}", hs.rings],
                beats(dr.host_status),
                ["{{ lang._('Target status') }}", dr.target_status],
                ["{{ lang._('Writes permitted') }}", rpc.allow_write],
                ["fw_cfg", off.fw_cfg_requested],
                ["fw_rev", (off.fw_rev_posted !== undefined) ? off.fw_rev_posted + ' / ' + off.fw_rev_bumps : null],
                ["{{ lang._('Last restart, as the chipset recorded it') }}", st.reset ?
                    ['<code>' + st.reset.value + '</code>'].concat(st.reset.reasons || []).join('<br/>') : null],
                ["{{ lang._('Note') }}", off.note ? "{{ lang._('fw_cfg cannot be read back from the coprocessor: this is what it was last given.') }}" : null]
            ]));
        }

        /* The one question about what this appliance sends (docs/problem-reports.md). Nothing leaves
           it unless its owner chooses, so it is asked here once - until it is answered here, on XGS:
           Problem Reports, or by closing the header's notice - with the model's tested status beside
           it: a model the project has never run is seen only through its reports. Not asked of
           somebody whose privileges do not reach the reports page; its answer would not be saved. */
        let asked = false;
        function ask(b) {
            if (asked) {
                return;
            }
            asked = true;
            ajaxGet('/api/xgs/reports/state', {}, function (rs) {
                if (!rs || rs.status !== 'ok' || rs.notice_seen) {
                    return;
                }
                const name = b.model ? b.model : (b.assembly ? 'AMDA0' + b.assembly : "{{ lang._('This model') }}");
                const tested = (b.rnd ?
                    "{{ lang._('%s has never been run by the project: what breaks on it reaches the project only through its reports.') }}" :
                    "{{ lang._('%s is a model the project is built and measured on.') }}").replace('%s', name);
                $('#xgs_ask').html('<div class="alert alert-info" role="alert" style="margin: 15px 15px 0;">' +
                    '<p><b>' + "{{ lang._('Nothing leaves this appliance unless you choose') }}" + '</b></p>' +
                    '<p>' + "{{ lang._('Its problem reports - what goes wrong here, with every address, serial and name taken out - wait on XGS: Problem Reports until you send them, and npuforge.org does not count it. Both can be turned on here, once, or there at any time.') }}" + '</p>' +
                    '<p>' + tested + '</p>' +
                    '<p><b>' + "{{ lang._('Help it get better: one report from this appliance can fix a problem for everyone who runs the same model.') }}" + '</b></p>' +
                    '<button type="button" class="btn btn-primary btn-sm" id="xgs_ask_send">' +
                    "{{ lang._('Send reports and count this appliance') }}" + '</button> ' +
                    '<button type="button" class="btn btn-default btn-sm" id="xgs_ask_keep">' +
                    "{{ lang._('Keep everything here') }}" + '</button> ' +
                    '<a href="/ui/xgs/reports" style="margin-inline-start: 8px;">' +
                    "{{ lang._('Choose each one on XGS: Problem Reports') }}" + '</a></div>');
            });
        }

        function answered() {
            ajaxCall('/api/xgs/reports/acknowledge', {}, function () {
                $('#xgs_ask').empty();
                if (typeof updateSystemStatus === 'function') {
                    updateSystemStatus();
                }
            });
        }

        $(document).on('click', '#xgs_ask_send', function () {
            $('#xgs_ask button').prop('disabled', true);
            ajaxCall('/api/xgs/reports/set', {'xgs': {'reporting': {'mode': 'automatic', 'count': '1'}}}, function (data) {
                if (data && data.result === 'saved') {
                    answered();
                } else {
                    $('#xgs_ask button').prop('disabled', false);
                }
            });
        });

        $(document).on('click', '#xgs_ask_keep', function () {
            $('#xgs_ask button').prop('disabled', true);
            answered();
        });

        /* The settings, or null where they cannot be read. They are XGS: Settings' to read, a
           privilege of its own (ACL.xml), and this page wants two words of them for its cards:
           whether connections are accelerated automatically, and whether the switch was left at
           2,048 bytes. Until 2026-11-06 a settings read refused to somebody who may read this page
           and not that one failed the whole $.when below, and its fallback drew the status alone -
           the front ports 0 / 0 with no panel, the IPsec engine off - though this page's own
           privilege reads both. A read refused, or failed, now counts as no settings, which the
           cards take as the defaults. A refusal is not a fault - who may read what is the owner's
           choice - so nothing is said of it. */
        function settings_or_none() {
            const read = $.Deferred();
            $.ajax({url: '/api/xgs/settings/get', dataType: 'json'}).done(function (data) {
                read.resolve(data);
            }).fail(function () {
                read.resolve(null);
            });
            return read.promise();
        }

        function refresh() {
            const $button = $('#refreshAct').prop('disabled', true);
            emmc();
            $.when(
                $.ajax({url: '/api/xgs/status/get', dataType: 'json'}),
                $.ajax({url: '/api/xgs/ports/get', dataType: 'json'}),
                $.ajax({url: '/api/xgs/ipsec/get', dataType: 'json'}),
                settings_or_none()
            ).always(function () {
                $button.prop('disabled', false);
            }).done(function (st, ports, ipsec, settings) {
                /* an $.ajax arrives as [data, status, request], settings_or_none() as the data alone */
                render(st[0], ports[0], ipsec[0], settings);
                ask((st[0] && st[0].board) || {});
            }).fail(function () {
                ajaxGet('/api/xgs/status/get', {}, function (st) {
                    render(st, null, null, null);
                    ask((st && st.board) || {});
                });
            });
        }

        $('#grid-counters').UIBootgrid({
            search: '/api/xgs/status/counters',
            options: {
                selection: false,
                /* a counter's words are longer than their column: they go on in a second line */
                responsive: true,
                formatters: {
                    mono: function (column, row) {
                        return '<code>' + row.name + '</code>';
                    },
                    number: function (column, row) {
                        return Number(row.value).toLocaleString();
                    }
                }
            }
        });

        /* The recommended settings (XGS::RECOMMENDED): on in a new install since 2026-11-14, and an
           appliance installed before keeps what it saved. While any of them differs here, a card says
           so and lists them, each with its condition; Apply recommended sets exactly those, saves and
           applies them (api/xgs/settings/applyRecommended), and says what it changed and what waits
           for a reboot. Nothing changes until it is pressed. XGS: Settings' privilege: a refused read
           shows no card. */
        const RECOMMENDED = {
            offload: ["{{ lang._('Hardware offloading') }}", "{{ lang._('a port the Intrusion Detection reads in IPS mode stays with this firewall') }}"],
            flow_auto: ["{{ lang._('Accelerate connections automatically') }}", "{{ lang._('with Hardware offloading, on the same condition') }}"],
            cut_in_hardware: ["{{ lang._('Cut in hardware') }}", ''],
            flood_cut: ["{{ lang._('Cut floods by the firewall\'s own limits') }}", "{{ lang._('the limits are the rules\' own') }}"],
            cp_hardware: ["{{ lang._('Captive Portal clients in hardware') }}", ''],
            anomaly_watch: ["{{ lang._('Watch for unusual traffic') }}", "{{ lang._('reports, never blocks') }}"],
            inspect_then_hardware: ["{{ lang._('Inspect, then hardware') }}", "{{ lang._('does nothing while the Intrusion Detection is off') }}"],
            failclose: ["{{ lang._('Drop when the inspection stops') }}", "{{ lang._('acts only while the Intrusion Detection runs in IPS mode') }}"],
            ipsec_offload: ["{{ lang._('IPsec in the coprocessor\'s engine') }}", ''],
            ipsec_flows: ["{{ lang._('Outbound tunnel flows forwarded by the coprocessor') }}", '']
        };
        function decode(v) {
            return $('<textarea/>').html(v).text();
        }
        function rec_item(f, reboot) {
            const r = RECOMMENDED[f] || [f, ''];
            const $li = $('<li dir="auto"/>').append($('<b/>').text(decode(r[0])));
            if (r[1]) {
                $li.append(document.createTextNode(' - ' + decode(r[1])));
            }
            if (reboot) {
                $li.append(document.createTextNode(' - ' + decode("{{ lang._('takes effect after a reboot') }}")));
            }
            return $li;
        }
        function recommended() {
            $.ajax({url: '/api/xgs/settings/recommended', dataType: 'json'}).done(function (d) {
                const differ = (d && d.differ) || [];
                if (!differ.length) {
                    $('#xgs_recommended').empty();
                    return;
                }
                const $ul = $('<ul/>');
                differ.forEach(function (x) { $ul.append(rec_item(x.field, x.reboot)); });
                const $box = $('<div class="alert alert-info" role="alert" style="margin: 15px 15px 0;"/>')
                    .append($('<p dir="auto"/>').append($('<b/>').text(decode("{{ lang._('The recommended settings are on in new installs') }}"))))
                    .append($('<p dir="auto"/>').text(decode("{{ lang._('This appliance keeps what it saved. These differ here, and Apply recommended turns on exactly these:') }}")))
                    .append($ul)
                    .append($('<button type="button" class="btn btn-primary btn-sm" id="xgs_rec_apply"/>')
                        .text(decode("{{ lang._('Apply recommended') }}")))
                    .append(' <a href="/ui/xgs/settings" style="margin-inline-start: 8px;">' + "{{ lang._('Choose each one on XGS: Settings') }}" + '</a>');
                $('#xgs_recommended').empty().append($box);
            }).fail(function () {
                $('#xgs_recommended').empty();
            });
        }
        $(document).on('click', '#xgs_rec_apply', function () {
            const $b = $(this).prop('disabled', true);
            $b.append(' <i class="fa fa-spinner fa-pulse"></i>');
            ajaxCall('/api/xgs/settings/applyRecommended', {}, function (d) {
                const ok = d && d.status === 'ok';
                const $msg = $('<div/>');
                if (ok) {
                    const $ul = $('<ul/>');
                    (d.changed || []).forEach(function (f) { $ul.append(rec_item(f, (d.reboot || []).indexOf(f) >= 0)); });
                    $msg.append($('<p dir="auto"/>').text(decode("{{ lang._('Turned on and applied:') }}"))).append($ul);
                    if ((d.reboot || []).length) {
                        $msg.append($('<p dir="auto"/>').append($('<b/>').text(decode("{{ lang._('Reboot to finish: the settings marked so take effect after it.') }}"))));
                    }
                    if (d.apply && d.apply.message) {
                        $msg.append($('<p dir="auto"/>').append($('<small/>').html(d.apply.message)));
                    }
                } else {
                    $msg.text(decode("{{ lang._('Nothing was changed.') }}") + ' ' + (d && d.message ? decode(d.message) : ''));
                }
                BootstrapDialog.show({
                    type: ok ? BootstrapDialog.TYPE_SUCCESS : BootstrapDialog.TYPE_WARNING,
                    title: "{{ lang._('Apply recommended') }}",
                    message: $msg,
                    buttons: [{label: "{{ lang._('Close') }}", action: function (dialog) { dialog.close(); }}]
                });
                recommended();
                refresh();
            });
        });
        recommended();

        /* The system disk where it is an eMMC (scripts/xgs/emmc.py, api/xgs/status/emmc): the wear the
           card estimates for itself, read from its EXT_CSD at each refresh, under Appliance health; and
           OPNsense's own settings that write less to it, those that differ here in a row of their own,
           each with its page (docs/guide/writes-to-the-emmc.md). Nothing here changes one, and Apply
           recommended does not either. Worn, it is said at the top of the page as well. Where the system
           disk is no eMMC, nothing is shown. The script answers in codes; the words are this page's. Each
           setting: its name, its page, what it is now and what is suggested, and what that brings and
           costs. A suggestion alone was read as what is set (killahop on an XGS 87, #1218). */
        const EMMC_WRITES = {
            var_log_ram: ["{{ lang._('/var/log RAM disk') }}", '/system_advanced_misc.php', "{{ lang._('now: off, suggested: on') }}",
                "{{ lang._('The logs then go to memory, and are lost at each reboot.') }}"],
            tmp_ram: ["{{ lang._('/tmp RAM disk') }}", '/system_advanced_misc.php', "{{ lang._('now: off, suggested: on') }}",
                "{{ lang._('Temporary files then go to memory, and take more of it as they grow.') }}"],
            swap_file: ["{{ lang._('Swap file') }}", '/system_advanced_misc.php', "{{ lang._('now: on, suggested: off') }}",
                "{{ lang._('Nothing is paged out to the eMMC then, not even when memory runs short.') }}"],
            remote_log: ["{{ lang._('Logging') }}: {{ lang._('Remote') }}", '/ui/syslog', "{{ lang._('now: no target, suggested: one') }}",
                "{{ lang._('The logs are in memory now, and only a copy elsewhere outlives a reboot.') }}"],
            logs_kept: ["{{ lang._('Logging') }}: {{ lang._('Maximum preserved files') }}", '/ui/syslog', "{{ lang._('now: %s, suggested: 7 or fewer') }}",
                "{{ lang._('The logs are in memory now, and old ones hold less of it.') }}"],
            health_graphs: ["{{ lang._('Reporting') }}: {{ lang._('Health') }}", '/ui/diagnostics/systemhealth', "{{ lang._('now: on, suggested: off') }}",
                "{{ lang._('Its graphs are then no longer written every minute, nor drawn.') }}"],
            netflow_local: ["{{ lang._('NetFlow') }}: {{ lang._('Capture local') }}", '/ui/diagnostics/netflow', "{{ lang._('now: on, suggested: off') }}",
                "{{ lang._('The flows are then no longer written to the eMMC, and Insight shows none.') }}"]
        };
        /* The line of a setting after its name. Only the two RAM disks are ever pending: one switched on
           since the boot needs nothing but the reboot, and one switched off since then is still there. */
        function emmc_says(s) {
            if (!s.differs) {
                return "{{ lang._('takes effect after a reboot') }}";
            }
            const w = EMMC_WRITES[s.id];
            return (s.pending ? "{{ lang._('off from the next reboot, suggested: on') }}" : w[2].replace('%s', s.value)) + '. ' + w[3];
        }
        const EMMC_STATE = {
            undefined: "{{ lang._('not defined by the card') }}",
            reserved: "{{ lang._('a value the standard reserves') }}",
            exceeded: "{{ lang._('beyond its estimated life') }}",
            normal: "{{ lang._('normal') }}",
            warning: "{{ lang._('warning: %s of them used') }}".replace('%s', '80 %'),
            urgent: "{{ lang._('urgent') }}"
        };
        function emmc_life(l) {
            return l.state === 'used' ? figures(l.low + '-' + l.high + ' %') : (EMMC_STATE[l.state] || val(l.state));
        }
        function emmc_rows(d) {
            const c = d.card || {}, list = [];
            let what = '<code>' + d.disk + '</code>';
            if (c.version) {
                what += ' &middot; <bdi dir="ltr">eMMC ' + c.version + '</bdi>';
            }
            if (c.bytes) {
                what += ' &middot; <bdi dir="ltr">' + size_kb(c.bytes / 1024) + '</bdi>';
            }
            list.push(["{{ lang._('eMMC') }}", what]);
            const life = "{{ lang._('Estimated life used') }}";
            if (!d.read) {
                list.push([life, "{{ lang._('not read from the card') }}" + ' <small class="text-muted">' + (d.reason || '') + '</small>']);
            } else if (!c.estimate) {
                list.push([life, "{{ lang._('not kept by a card before eMMC 5.0') }}"]);
            } else {
                const mark = c.level === 'danger' ? ' <span class="label label-danger">' + "{{ lang._('not good') }}" + '</span>' :
                    c.level === 'warn' ? ' <span class="label label-warning">' + "{{ lang._('warning') }}" + '</span>' : '';
                const high = Math.max(c.life_a.high || 0, c.life_b.high || 0, (c.life_a.state === 'exceeded' || c.life_b.state === 'exceeded') ? 100 : 0);
                list.push([life, "{{ lang._('type A') }}" + ': ' + emmc_life(c.life_a) + ' &middot; ' +
                    "{{ lang._('type B') }}" + ': ' + emmc_life(c.life_b) + mark, high / 100]);
                list.push(["{{ lang._('Reserved blocks') }}", EMMC_STATE[c.pre_eol.state] || val(c.pre_eol.state)]);
            }
            return list;
        }
        function emmc_writes(list) {
            const $ul = $('<ul class="list-unstyled" style="margin-bottom: 4px;"/>');
            (list || []).filter(function (s) { return s.differs || s.pending; }).forEach(function (s) {
                const w = EMMC_WRITES[s.id];
                if (!w) {
                    return;
                }
                const name = decode(w[0]), says = decode(emmc_says(s));
                $ul.append($('<li/>').attr('dir', line_dir(name + says)).append(
                    $('<a/>').attr('href', w[1]).append($('<b/>').text(name)), document.createTextNode(' - ' + says)));
            });
            if (!$ul.children().length) {
                return null;
            }
            return $('<tr/>').append($('<td/>').text(decode("{{ lang._('Settings that write less to it') }}")),
                $('<td/>').append($ul, $('<small class="text-muted"/>').text(
                    decode("{{ lang._('Each is chosen on its own page; nothing here changes it.') }}"))));
        }
        /* The card's own warning, at the top of the page: the rows stand far below. */
        function emmc_worn(level) {
            if (level !== 'warn' && level !== 'danger') {
                return null;
            }
            return $('<div class="alert" role="alert" dir="auto" style="margin: 15px 15px 0;"/>')
                .addClass(level === 'danger' ? 'alert-danger' : 'alert-warning')
                .append($('<b/>').text(decode(level === 'danger' ?
                    "{{ lang._('The eMMC that holds the system is at the end of its estimated life.') }}" :
                    "{{ lang._('The eMMC that holds the system is near the end of its estimated life.') }}")))
                .append(document.createTextNode(' ' + decode("{{ lang._('Keep a copy of the configuration off the appliance; its wear is under System disk below.') }}")));
        }
        function emmc() {
            $.ajax({url: '/api/xgs/status/emmc', dataType: 'json'}).done(function (d) {
                const on = !!(d && d.emmc === true);
                rows($('#xgs_disk'), on ? emmc_rows(d) : []);
                $('#xgs_disk').append(on ? emmc_writes(d.settings) : null);
                $('#xgs_disk_head').toggle(on);
                $('#xgs_emmc_worn').empty().append(on && d.read ? emmc_worn((d.card || {}).level) : null);
            }).fail(function () {
                rows($('#xgs_disk'), []);
                $('#xgs_disk_head').hide();
                $('#xgs_emmc_worn').empty();
            });
        }

        $('#refreshAct').click(function () {
            refresh();
            $('#grid-counters').bootgrid('reload');
        });
        refresh();

        /* The Coprocessor tab: what scripts/xgs/coprocessor.py read on the coprocessor - its software,
           its chips, its flash and eMMC - kept from the last read and read again on a button. The
           script answers in codes; the words are this page's, in the page's language. */
        const COPRO = {
            roles: {
                root_running: "{{ lang._('Running system, read-only') }}",
                root_other: "{{ lang._('Other system copy: written by updates, holds the previous or same build') }}",
                persistent: "{{ lang._('Persistent partition, read-write: kept across restarts') }}",
                maker: "{{ lang._('Board maker Linux, no vendor build: likely factory or recovery') }}",
                unknown: "{{ lang._('Not known') }}"
            },
            parts: {
                host: "{{ lang._('Host') }}",
                coprocessor: "{{ lang._('Coprocessor') }}",
                'switch': "{{ lang._('Switch') }}",
                phy: "{{ lang._('PHY') }}",
                cpld: "{{ lang._('CPLD') }}"
            },
            sources: {
                host: "{{ lang._('Host') }}",
                board_file: "{{ lang._('Vendor board file and coprocessor') }}",
                photographed: "{{ lang._('Photographed on this model') }}",
                family: "{{ lang._('Photographed on another model') }}"
            },
            unread: "{{ lang._('Not read: coprocessor started before console logging') }}"
        };

        function size_kb(kb) {
            if (kb === null || kb === undefined || kb === '') {
                return null;
            }
            kb = Number(kb);
            if (kb < 1024) {
                return kb.toFixed(0) + ' KB';
            }
            return kb >= 1048576 ? (kb / 1048576).toFixed(2) + ' GB' : (kb / 1024).toFixed(kb >= 102400 ? 0 : 1) + ' MB';
        }

        /* The tab's summary, as the Status tab's: a card for each thing a glance is for - its build,
           its chip, the copy of its system it runs, its eMMC, its persistent partition, its boot
           firmware - with the tables under them for the rest. */
        function copro_cards(d) {
            const sw = d.software, fw = sw.firmware || {};
            const chip = (d.chips || []).filter(function (c) { return c.part === 'coprocessor'; })[0] || {};
            const disk = (d.emmc || [])[0] || {};
            const parts = disk.partitions || [];
            const running = parts.filter(function (p) { return p.role === 'root_running'; })[0] || {};
            const other = parts.filter(function (p) { return p.role === 'root_other'; })[0] || {};
            const keep = parts.filter(function (p) { return p.role === 'persistent'; })[0] || {};
            let cards = card(sw.sfversion ? 'ok' : 'warn', 'fa-tag', "{{ lang._('Vendor build') }}", val(sw.sfversion),
                generation(sw.generation) ? "{{ lang._('Detected generation') }}" + ': ' + generation(sw.generation) : '');
            cards += card('', 'fa-microchip', "{{ lang._('Coprocessor') }}", val(chip.name),
                chip.cpus ? chip.cpus + ' ' + "{{ lang._('cores') }}" + ', ' + size_kb(chip.memkb) : '');
            cards += card(running.slot ? 'ok' : '', 'fa-code-fork', "{{ lang._('Running copy') }}",
                running.slot ? "{{ lang._('Copy {name}') }}".replace('{name}', running.slot) : val(running.partition),
                other.partition ? (other.inside && other.inside.sfversion ?
                    "{{ lang._('Other copy holds') }}" + ' ' + other.inside.sfversion :
                    "{{ lang._('Other copy holds') }}" + ': ' + "{{ lang._('not read yet') }}") : '');
            cards += card('', 'fa-hdd-o', 'eMMC', val(size_kb(disk.kb)),
                [disk.maker, disk.name, disk.date].filter(function (x) { return x; }).join(' &middot; '));
            cards += card('', 'fa-archive', "{{ lang._('Persistent partition') }}",
                keep.partition ? val(size_kb(keep.used_kb)) + ' / ' + val(size_kb(keep.kb)) : '&mdash;', "{{ lang._('In use') }}");
            const boot = fw.uboot ? 'U-Boot ' + fw.uboot.split('-')[0] : ((fw.atf || fw.atf_flash) ?
                'ATF ' + String(fw.atf || fw.atf_flash).split('(')[0] : '&mdash;');
            cards += card(fw.uboot || fw.atf || fw.atf_flash ? '' : 'warn', 'fa-cogs', "{{ lang._('Boot firmware') }}", boot,
                fw.uboot && (fw.atf || fw.atf_flash) ? 'ATF ' + String(fw.atf || fw.atf_flash).split('(')[0] : (fw.uboot ? '' : "{{ lang._('U-Boot not read') }}"));
            const h = d.health, e = h ? h.edac : null;
            /* a reading kept from before these two were read has nothing to say about them */
            cards += card(!h ? '' : (h.fed_by ? 'ok' : 'warn'), 'fa-heartbeat', "{{ lang._('Watchdog') }}",
                h ? val(h.watchdog) : '&mdash;', !h ? "{{ lang._('Not read yet') }}" : (h.fed_by ?
                "{{ lang._('fed every') }}" + ' ' + (h.feed_every || '?') + ' ' + "{{ lang._('s') }}" : "{{ lang._('not fed') }}"));
            cards += card(!e ? '' : (e.uncorrected ? 'bad' : (e.corrected ? 'warn' : 'ok')), 'fa-shield',
                "{{ lang._('Memory errors') }}", e && e.counters ? e.corrected + ' / ' + e.uncorrected : '&mdash;',
                !h ? "{{ lang._('Not read yet') }}" : (e && e.counters ? "{{ lang._('corrected / uncorrected') }}" :
                "{{ lang._('no EDAC') }}"));
            $('#copro_cards').html(cards);
        }

        function copro(d) {
            if (!d || d.error || !d.software) {
                $('#copro_cards').html(card('warn', 'fa-microchip', "{{ lang._('Coprocessor') }}", '&mdash;',
                    d && d.error ? "{{ lang._('Unreadable over management link and console') }}" :
                    "{{ lang._('Not read yet') }}"));
                rows($('#copro_sw'), [["{{ lang._('Coprocessor') }}", d && d.error ?
                    "{{ lang._('Unreadable over management link and console') }}" :
                    "{{ lang._('Not read yet') }}"]]);
                $('#copro_chips, #copro_flash, #copro_emmc_dev, #copro_emmc').empty();
                $('#copro_when').text('');
                return;
            }
            copro_cards(d);
            const sw = d.software, fw = sw.firmware || {};
            rows($('#copro_sw'), [
                ["{{ lang._('Vendor build') }}", sw.sfversion],
                /* the build the fast path carries, finer than the vendor build (2026-10-29) */
                ["{{ lang._('Fast path build') }}", sw.fastpath ? sw.fastpath.build + ' (' + sw.fastpath.kind + ')' : null],
                ["{{ lang._('Detected generation') }}", generation_shift(sw.generation, sw.cmd_shift)],
                ["{{ lang._('Linux') }}", sw.kernel],
                ["{{ lang._('System') }}", sw.os],
                ['U-Boot', fw.uboot || COPRO.unread],
                /* the two dates coprocessor.py reads off the boot banners (#859): two appliances on
                   one vendor version can carry different builds */
                ["{{ lang._('U-Boot built') }}", fw.uboot_built],
                ["{{ lang._('Boot image built') }}", fw.image_built],
                /* whether U-Boot and each system copy come from one SDK (2026-10-29) */
                ["{{ lang._('U-Boot and system SDK') }}", !sw.sdk ? null : (sw.sdk.differ.length === 0 ?
                    sw.sdk.uboot + ' - ' + "{{ lang._('the same') }}" :
                    'U-Boot ' + sw.sdk.uboot + ' - ' + "{{ lang._('not the same on') }}" + ' ' +
                    sw.sdk.differ.map(function (p) { return p + ' (' + sw.sdk.systems[p] + ')'; }).join(', '))],
                ["{{ lang._('ARM Trusted Firmware') }}", fw.atf || fw.atf_flash || COPRO.unread],
                ["{{ lang._('DDR PHY firmware') }}", fw.ddr_phy],
                ['BDK', fw.bdk]
            ].filter(function (r) { return r[1] !== undefined && r[1] !== null && r[1] !== ''; }));

            $('#copro_chips').empty();
            (d.chips || []).forEach(function (c) {
                let what = '<b>' + val(c.name) + '</b>';
                if (c.detail) {
                    what += ' &mdash; ' + c.detail;
                }
                if (c.cpus) {
                    what += ' &mdash; <bdi>' + c.cpus + ' ' + "{{ lang._('cores') }}" + ', ' + size_kb(c.memkb) + ' ' +
                        "{{ lang._('memory') }}" + '</bdi>';
                }
                if (c.where) {
                    what += ' &mdash; <bdi dir="ltr">' + c.where + '</bdi>';
                }
                if (c.source !== 'host') {
                    what += '<br><small style="opacity: 0.7;">' + (COPRO.sources[c.source] || val(c.source)) + '</small>';
                }
                $('#copro_chips').append('<tr><td style="width: 30%;">' + (COPRO.parts[c.part] || val(c.part)) +
                    '</td><td>' + what + '</td></tr>');
            });

            rows($('#copro_flash'), (d.flash || []).map(function (m) {
                return [m.device, m.name + ' &mdash; ' + size_kb(m.bytes / 1024)];
            }));

            const devs = d.emmc || [];
            rows($('#copro_emmc_dev'), devs.map(function (e) {
                return [e.device, figures([size_kb(e.kb), e.maker, e.name, e.date].filter(function (x) { return x; }).join(' &mdash; ')) +
                    (e.boot_areas && e.boot_areas.length ? '<br><small style="opacity: 0.7;">' + "{{ lang._('Boot areas') }}" + ': ' +
                    figures(e.boot_areas.map(function (b) { return b.device + ' ' + size_kb(b.kb); }).join(', ')) + '</small>' : '')];
            }));
            $('#copro_emmc').empty();
            devs.forEach(function (e) {
                (e.partitions || []).forEach(function (p) {
                    let role = COPRO.roles[p.role] || val(p.role);
                    if (p.slot) {
                        role = "{{ lang._('Copy {name}') }}".replace('{name}', p.slot) + ' &mdash; ' + role;
                    }
                    let holds = [];
                    if (p.role === 'root_running' && d.software.sfversion) {
                        holds.push("{{ lang._('Vendor build') }}" + ' ' + d.software.sfversion);
                    }
                    if (p.holds) {
                        holds.push(p.holds.join(', '));
                    }
                    if (p.inside) {
                        if (p.inside.sfversion) {
                            holds.push("{{ lang._('Vendor build') }}" + ' ' + p.inside.sfversion);
                        }
                        if (p.inside.os) {
                            holds.push(p.inside.os);
                        }
                        if (p.inside.boot) {
                            holds.push('<small>' + figures('/boot: ' + p.inside.boot) + '</small>');
                        }
                    }
                    const used = p.used_kb !== null && p.used_kb !== undefined ? p.used_kb :
                        (p.inside && p.inside.usedkb ? p.inside.usedkb : null);
                    $('#copro_emmc').append('<tr><td>' + p.partition + '</td><td>' + val(size_kb(p.kb)) + '</td><td>' + role +
                        '</td><td>' + (p.mounted ? figures(p.mounted) + ' (' + (p.rw ? "{{ lang._('read-write') }}" : "{{ lang._('read-only') }}") + ')' :
                        "{{ lang._('no') }}") + '</td><td>' + val(size_kb(used)) + '</td><td>' + val(holds.map(figures).join('<br>')) + '</td></tr>');
                });
            });
            $('#copro_when').text("{{ lang._('Read') }}" + ' ' + new Date(d.at * 1000).toLocaleString() +
                (d.slots_at ? ' - ' + "{{ lang._('closed partitions read') }}" + ' ' + new Date(d.slots_at * 1000).toLocaleString() : ''));
        }

        /* The read itself runs in the background since 2026-11-06 - over the coprocessor's console it
           takes longer than configd answers for, and the tab was told nothing could be read - and every
           answer is the last reading, with "reading" while one is under way: the buttons stay off, the
           refresh icon turns, and the tab asks again every three seconds until the read is done. */
        let copro_next = null;
        function copro_follow(d) {
            copro(d);
            const busy = !!(d && d.reading);
            $('#coproReadAct, #coproSlotsAct').prop('disabled', busy);
            $('#coproReadAct i').toggleClass('fa-spin', busy);
            clearTimeout(copro_next);
            copro_next = busy ? setTimeout(function () {
                ajaxGet('/api/xgs/status/coprocessor', {}, copro_follow);
            }, 3000) : null;
        }
        function copro_read(what) {
            $('#coproReadAct, #coproSlotsAct').prop('disabled', true);
            ajaxCall('/api/xgs/status/coprocessor', {'read': what}, copro_follow);
        }
        ajaxGet('/api/xgs/status/coprocessor', {}, copro_follow);
        $('#coproReadAct').on('click', function () { copro_read('collect'); });
        $('#coproSlotsAct').on('click', function () { copro_read('slots'); });

        /* The coprocessor's fast-path counters, named, under the driver's grid: read when the tab is
           first opened and on Read now, zeroed on the coprocessor on Clear (scripts/xgs/fpcounters.py). */
        function fp(d) {
            const $b = $('#fp_rows').empty();
            if (!d || d.error) {
                $b.append('<tr><td colspan="3">' + "{{ lang._('Unreadable over management link and console') }}" + '</td></tr>');
                $('#fp_when').text('');
                return;
            }
            if (!(d.counters || []).length) {
                $b.append('<tr><td colspan="3">' + "{{ lang._('All zero') }}" + '</td></tr>');
            }
            (d.counters || []).forEach(function (c) {
                $b.append('<tr><td>' + c.index + '</td><td><code>' + String(val(c.name)).replace(/_/g, '_<wbr>') + '</code></td><td>' +
                    Number(c.value).toLocaleString() + '</td></tr>');
            });
            $('#fp_when').text("{{ lang._('Read') }}" + ' ' + new Date(d.at * 1000).toLocaleString() +
                (d.cleared ? ' - ' + "{{ lang._('cleared first') }}" : '') +
                (generation(d.generation) ? ' - ' + "{{ lang._('Detected generation') }}" + ' ' + generation(d.generation) : ''));
        }
        let fp_loaded = false;
        function fp_read(clear) {
            $('#fpReadAct, #fpClearAct').prop('disabled', true);
            const done = function (d) {
                $('#fpReadAct, #fpClearAct').prop('disabled', false);
                fp_loaded = true;
                fp(d);
            };
            if (clear) {
                /* Zeroing them is XGS: Settings' (api/xgs/offload, ACL.xml), reading them this page's.
                   A request a privilege does not reach is answered with OPNsense's page, as HTML
                   with status 200, which ajaxCall hands on as the request itself (status
                   "parsererror") - measured on an XGS 3300 with a user holding this page and not
                   XGS: Settings, 2026-11-06. Every reading of the counters carries `at`; an answer
                   without it is that refusal. Until 2026-11-06 it was drawn as "All zero", read at an
                   Invalid Date, as if they had been zeroed (the review's G8). Said as the Flows page
                   says it, and the counters read again as they are. */
                ajaxCall('/api/xgs/offload/fpclear', {}, function (d) {
                    if (!d || typeof d.at === 'undefined') {
                        BootstrapDialog.show({
                            type: BootstrapDialog.TYPE_WARNING,
                            title: "{{ lang._('Fast-path counters') }}",
                            message: "{{ lang._('No answer: this account may lack the XGS: Settings privilege.') }}",
                            buttons: [{label: "{{ lang._('Close') }}", action: function (dialog) { dialog.close(); }}]
                        });
                        fp_read(false);
                        return;
                    }
                    done(d);
                });
            } else {
                ajaxGet('/api/xgs/status/fastpath', {}, done);
            }
        }
        $('a[href="#counters"]').on('shown.bs.tab', function () {
            if (!fp_loaded) {
                fp_read(false);
            }
        });
        $('#fpReadAct').on('click', function () { fp_read(false); });
        $('#fpClearAct').on('click', function () {
            stdDialogConfirm("{{ lang._('Fast-path counters') }}", "{{ lang._('Zero them on the coprocessor?') }}",
                "{{ lang._('Clear') }}", "{{ lang._('Cancel') }}", function () { fp_read(true); });
        });

        /* the selected tab in the address, as on OPNsense's own tabbed pages */
        if (window.location.hash !== '') {
            $('a[href="' + window.location.hash + '"]').tab('show');
        }
        $('.nav-tabs a').on('shown.bs.tab', function (e) {
            history.pushState(null, null, e.target.hash);
        });
    });
</script>

<ul class="nav nav-tabs" data-tabs="tabs" id="maintabs">
    <li class="active"><a data-toggle="tab" href="#status">{{ lang._('Status') }}</a></li>
    <li><a data-toggle="tab" href="#counters">{{ lang._('Datapath counters') }}</a></li>
    <li><a data-toggle="tab" href="#coprocessor">{{ lang._('Coprocessor') }}</a></li>
    <li><a data-toggle="tab" href="#graphs">{{ lang._('Graphs') }}</a></li>
    <li><a data-toggle="tab" href="#details">{{ lang._('Technical details') }}</a></li>
</ul>

<div class="tab-content content-box">
    <div id="status" class="tab-pane active table-responsive">
        <div id="xgs_ask"></div>
        <div id="xgs_recommended"></div>
        <div id="xgs_emmc_worn"></div>
        <div id="xgs_ids"></div>
        <div id="xgs_ids_mtu"></div>
        <div id="xgs_offload"></div>
        <div id="xgs_panel"></div>
        <div class="xgs-cards" id="xgs_cards"></div>
        <div class="xgs-cards" id="xgs_ecc" style="padding-top: 0;"></div>
        <table class="table table-striped table-condensed">
            <thead>
                <tr>
                    <th colspan="2">
                        <div class="xgs-head">
                            <b>{{ lang._('Coprocessor link') }}</b>
                            <span class="pull-right">
                                <button class="btn btn-xs btn-default" id="refreshAct" type="button" title="{{ lang._('Refresh') }}"><i class="fa fa-fw fa-refresh"></i></button>
                            </span>
                        </div>
                    </th>
                </tr>
            </thead>
            <tbody id="xgs_link"></tbody>
            <thead id="xgs_health_head" style="display: none;">
                <tr><th colspan="2"><div class="xgs-head"><b>{{ lang._('Appliance health') }}</b></div></th></tr>
            </thead>
            <tbody id="xgs_health"></tbody>
            <thead id="xgs_disk_head" style="display: none;">
                <tr><th colspan="2"><div class="xgs-head"><b>{{ lang._('System disk') }}</b></div></th></tr>
            </thead>
            <tbody id="xgs_disk"></tbody>
            <thead>
                <tr><th colspan="2"><div class="xgs-head"><b>{{ lang._('This board\'s limits') }}</b></div></th></tr>
            </thead>
            <tbody id="xgs_limits"></tbody>
            <thead id="xgs_fastpath_head" style="display: none;">
                <tr><th colspan="2"><div class="xgs-head"><b>{{ lang._('The fast path, and what stayed with this firewall') }}</b></div></th></tr>
            </thead>
            <tbody id="xgs_fastpath"></tbody>
            <thead>
                <tr><th colspan="2"><div class="xgs-head"><b>{{ lang._('Control facility') }}</b></div></th></tr>
            </thead>
            <tbody id="xgs_rpc"></tbody>
        </table>
    </div>

    <div id="counters" class="tab-pane">
        <table id="grid-counters" class="table table-condensed table-hover table-striped table-responsive">
            <thead>
                <tr>
                    <th data-column-id="name" data-formatter="mono" data-type="string" data-identifier="true" data-width="14em">{{ lang._('Counter') }}</th>
                    <th data-column-id="value" data-formatter="number" data-type="numeric" data-width="10em">{{ lang._('Value') }}</th>
                    <th data-column-id="description" data-type="string">{{ lang._('What it counts') }}</th>
                </tr>
            </thead>
            <tbody></tbody>
            <tfoot></tfoot>
        </table>
        <table class="table table-striped table-condensed">
            <thead>
                <tr>
                    <th colspan="3">
                        <div class="xgs-head">
                            <b>{{ lang._('Fast-path counters') }}</b>
                            <span class="pull-right">
                                <button class="btn btn-xs btn-default" id="fpReadAct" type="button">
                                    <i class="fa fa-fw fa-refresh"></i> {{ lang._('Read now') }}
                                </button>
                                <button class="btn btn-xs btn-default" id="fpClearAct" type="button">
                                    <i class="fa fa-fw fa-eraser"></i> {{ lang._('Clear') }}
                                </button>
                            </span>
                        </div>
                    </th>
                </tr>
                <tr>
                    <th class="xgs-fp-index">#</th>
                    <th>{{ lang._('Counter') }}</th>
                    <th class="xgs-fp-value">{{ lang._('Value') }}</th>
                </tr>
            </thead>
            <tbody id="fp_rows"></tbody>
        </table>
        <div id="fp_when" style="padding: 0 10px 10px; opacity: 0.7;"></div>
    </div>

    <div id="coprocessor" class="tab-pane table-responsive">
        <div class="xgs-cards" id="copro_cards"></div>
        <table class="table table-striped table-condensed">
            <thead>
                <tr>
                    <th colspan="2">
                        <div class="xgs-head">
                            <b>{{ lang._('Software') }}</b>
                            <span class="pull-right">
                                <button class="btn btn-xs btn-default" id="coproReadAct" type="button">
                                    <i class="fa fa-fw fa-refresh"></i> {{ lang._('Read now') }}
                                </button>
                                <button class="btn btn-xs btn-default" id="coproSlotsAct" type="button"
                                        title="{{ lang._('Mounts unmounted partitions read-only, briefly') }}">
                                    <i class="fa fa-fw fa-folder-open-o"></i> {{ lang._('Read closed partitions') }}
                                </button>
                            </span>
                        </div>
                    </th>
                </tr>
            </thead>
            <tbody id="copro_sw"></tbody>
            <thead>
                <tr><th colspan="2"><div class="xgs-head"><b>{{ lang._('Chips') }}</b></div></th></tr>
            </thead>
            <tbody id="copro_chips"></tbody>
            <thead>
                <tr><th colspan="2"><div class="xgs-head"><b>{{ lang._('Flash') }}</b></div></th></tr>
            </thead>
            <tbody id="copro_flash"></tbody>
            <thead>
                <tr><th colspan="2"><div class="xgs-head"><b>{{ lang._('eMMC') }}</b></div></th></tr>
            </thead>
            <tbody id="copro_emmc_dev"></tbody>
        </table>
        <table class="table table-striped table-condensed">
            <thead>
                <tr>
                    <th>{{ lang._('Partition') }}</th>
                    <th>{{ lang._('Size') }}</th>
                    <th>{{ lang._('Role') }}</th>
                    <th>{{ lang._('Mounted') }}</th>
                    <th>{{ lang._('In use') }}</th>
                    <th>{{ lang._('Contents') }}</th>
                </tr>
            </thead>
            <tbody id="copro_emmc"></tbody>
        </table>
        <table class="table table-striped table-condensed">
            <thead>
                <tr><th><div class="xgs-head"><b>{{ lang._('Actions') }}</b></div></th></tr>
            </thead>
            <tbody>
                <tr><td>{{ lang._('Read-only. Not offered: choosing the boot copy (U-Boot environment, a mistake leaves the coprocessor unbootable), restarting the coprocessor alone (every front port stops until it is taken up again; since 0.1.0-alpha.14 the host of an XGS 3300 stays up through such a reset, #1030), writing its flash or eMMC. Safe changes have their own pages: PoE on XGS: Ports, port identify on Link Health.') }}</td></tr>
            </tbody>
        </table>
        <div id="copro_when" style="padding: 0 10px 10px; opacity: 0.7;"></div>
    </div>

    <div id="details" class="tab-pane table-responsive">
        <table class="table table-striped table-condensed">
            <tbody id="xgs_raw"></tbody>
        </table>
    </div>

    <!-- The Graphs tab (2026-11-14): its own block, with its own script below the page. -->
    <div id="graphs" class="tab-pane">
        <table class="table table-condensed">
            <thead>
                <tr>
                    <th>
                        <div class="xgs-head">
                            <b>{{ lang._('Coprocessor load') }}</b>
                            <button class="btn btn-default btn-xs pull-right" id="graphsReadAct" type="button"><i class="fa fa-refresh"></i></button>
                        </div>
                    </th>
                </tr>
            </thead>
            <tbody><tr><td><div style="position: relative; height: 200px;"><canvas id="graph_load"></canvas></div></td></tr></tbody>
            <thead><tr><th><div class="xgs-head"><b>{{ lang._('Coprocessor memory in use') }}</b></div></th></tr></thead>
            <tbody><tr><td><div style="position: relative; height: 200px;"><canvas id="graph_memory"></canvas></div></td></tr></tbody>
            <thead><tr><th><div class="xgs-head"><b>{{ lang._('Connections in hardware') }}</b></div></th></tr></thead>
            <tbody><tr><td><div style="position: relative; height: 200px;"><canvas id="graph_flows"></canvas></div></td></tr></tbody>
        </table>
        <div class="text-muted" style="padding: 0 10px 10px;">
            <small id="graphs_none" style="display: none;">{{ lang._('Nothing kept yet: the first reading comes within five minutes.') }}<br/></small>
            <small>{{ lang._('Read every five minutes and kept for seven days. The same figures go to Reporting: Health, under System, while its collection is on (Reporting: Settings).') }}</small>
        </div>
    </div>
</div>

<!-- The Graphs tab's script: OPNsense's own Chart.js, as Reporting: Traffic loads it. -->
<script src="{{ cache_safe('/ui/js/chart.umd.min.js') }}"></script>
<script src="{{ cache_safe('/ui/js/moment-with-locales.min.js') }}"></script>
<script src="{{ cache_safe('/ui/js/chartjs-adapter-moment.min.js') }}"></script>
<script>
    $(document).ready(function () {
        /*
         * The coprocessor's load, memory in use and connections in hardware, one sample every five
         * minutes for seven days, as scripts/xgs/health.py keeps them ([time, load, memory %,
         * connections]). A sample that could not be read, or one missing, is a gap, not a line
         * drawn across it.
         */
        const charts = {};

        function series(samples, index, step) {
            const points = [];
            let last = null;
            samples.forEach(function (s) {
                if (last !== null && s[0] - last > 2 * step) {
                    points.push({x: (last + step) * 1000, y: null});
                }
                points.push({x: s[0] * 1000, y: s[index] === null || s[index] === undefined ? null : Number(s[index])});
                last = s[0];
            });
            return points;
        }

        function draw(id, label, points, max) {
            if (charts[id]) {
                charts[id].data.datasets[0].data = points;
                charts[id].update('none');
                return;
            }
            charts[id] = new Chart(document.getElementById(id).getContext('2d'), {
                type: 'line',
                data: {datasets: [{label: label, data: points, borderColor: '#337ab7',
                    backgroundColor: 'rgba(51, 122, 183, 0.15)', fill: true, borderWidth: 1.5,
                    pointRadius: 0, spanGaps: false, tension: 0}]},
                options: {
                    animation: false, maintainAspectRatio: false, normalized: true,
                    interaction: {mode: 'nearest', axis: 'x', intersect: false},
                    plugins: {legend: {display: false}},
                    scales: {
                        x: {type: 'time', time: {tooltipFormat: 'lll'}},
                        y: Object.assign({beginAtZero: true}, max ? {max: max} : {})
                    }
                }
            });
        }

        function read_graphs() {
            ajaxGet('/api/xgs/status/history', {}, function (d) {
                const samples = (d && Array.isArray(d.samples)) ? d.samples : [];
                const step = (d && d.step) ? Number(d.step) : 300;
                $('#graphs_none').toggle(samples.length === 0);
                draw('graph_load', "{{ lang._('Coprocessor load') }}", series(samples, 1, step));
                draw('graph_memory', "{{ lang._('Coprocessor memory in use') }}", series(samples, 2, step), 100);
                draw('graph_flows', "{{ lang._('Connections in hardware') }}", series(samples, 3, step));
            });
        }

        /* drawn when the tab is first shown: a canvas in a hidden pane has no size */
        let drawn = false;
        $('a[href="#graphs"]').on('shown.bs.tab', function () {
            if (!drawn) {
                drawn = true;
                read_graphs();
            }
        });
        if (window.location.hash === '#graphs') {
            drawn = true;
            read_graphs();
        }
        $('#graphsReadAct').on('click', read_graphs);
    });
</script>

{{ partial("OPNsense/XGS/credit") }}
