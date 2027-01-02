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
    /* Summary cards, as on the Overview: one for each thing a glance is for, in the theme's
       colours (its text and a faint tint of it), so they read the same in both themes. */
    .xgs-cards { display: flex; flex-wrap: wrap; gap: 12px; padding: 15px; }
    .xgs-card { flex: 1 1 200px; min-width: 190px; border: 1px solid rgba(128, 128, 128, 0.25);
                border-inline-start: 4px solid #9e9e9e; border-radius: 3px; padding: 10px 14px;
                background-color: rgba(128, 128, 128, 0.04); }
    .xgs-card.ok { border-inline-start-color: #5cb85c; }
    .xgs-card.warn { border-inline-start-color: #f0ad4e; }
    .xgs-card.bad { border-inline-start-color: #d9534f; }
    .xgs-card .k { font-size: 11px; text-transform: uppercase; letter-spacing: .04em; opacity: 0.6; }
    .xgs-card .v { font-size: 19px; font-weight: 600; line-height: 1.3; margin: 2px 0; }
    .xgs-card .s { font-size: 12px; opacity: 0.7; }
    .xgs-card .fa { opacity: 0.35; float: inline-end; font-size: 18px; margin-top: 2px; }
    /* A theme's line of one pixel beside a grid's rows makes them wider than the grid, and a bar stood under each
       table: without that line a bar is there when a column is out of view, and it leads to it. */
    .tabulator .tabulator-tableholder, .tabulator .tabulator-tableholder .tabulator-table { border-left-width: 0; border-right-width: 0; }
    /* a title of two words takes two lines; a word is never parted */
    .tabulator .tabulator-header .tabulator-col .tabulator-col-content .tabulator-col-title { white-space: normal; word-break: normal; }
    /* On a phone a port's three buttons stood outside the screen: they have a line of their own there,
       under the port's values. */
    @media (max-width: 767px) {
        #xgs_poe table { display: grid; grid-template-columns: repeat(6, auto); }
        #xgs_poe thead, #xgs_poe tbody, #xgs_poe tfoot, #xgs_poe tr { display: contents; }
        #xgs_poe [colspan], #xgs_poe_rows td:last-child { grid-column: 1 / -1; }
        #xgs_poe_rows td:last-child { border-top: 0; }
        #xgs_poe thead th:empty { display: none; }
    }
</style>

<script>
    $(document).ready(function () {
        /* OPNsense's own grid, the one Interfaces: Overview uses, so the page searches, sorts,
           chooses columns and exports like every other list in the GUI. The API escapes what it
           returns; nothing here escapes it again. */
        $('#grid-ports').UIBootgrid({
            search: '/api/xgs/ports/search',
            options: {
                selection: false,
                /* a name or an address longer than its column goes on in a second line: a cell with a small word
                   beside its value has no tooltip of the grid's that would say the rest */
                responsive: true,
                formatters: {
                    status: function (column, row) {
                        const up = row.status === 'up';
                        return '<i class="fa fa-plug ' + (up ? 'text-success' : 'text-danger') + '" title="' +
                            (up ? "{{ lang._('up') }}" : "{{ lang._('down') }}") + '" data-toggle="tooltip"></i>';
                    },
                    port: function (column, row) {
                        return '<b>' + row.port + '</b>' + (row.bay ? ' <small class="text-muted">' +
                            "{{ lang._('bay') }}" + ' ' + row.bay + '</small>' : '');
                    },
                    assigned: function (column, row) {
                        return row.assigned ? row.assigned + ' <small class="text-muted">(' + row.key + ')</small>' :
                            '<span class="text-muted">' + "{{ lang._('not assigned') }}" + '</span>';
                    },
                    vlans: function (column, row) {
                        return row.vlans ? '<small>' + row.vlans + '</small>' : '';
                    },
                    speed: function (column, row) {
                        /* half duplex and a speed fixed on the interface's page are said; full and negotiated are the rule */
                        if (row.status !== 'up') {
                            return '';
                        }
                        return (row.speed || "{{ lang._('up') }}") +
                            (row.duplex === 'half' ? ', ' + "{{ lang._('half duplex') }}" : '') +
                            (row.fixed ? ' <small class="text-muted">' + "{{ lang._('fixed') }}" + '</small>' : '');
                    }
                }
            }
        });

        function card(cls, icon, key, value, sub) {
            return '<div class="xgs-card ' + cls + '"><i class="fa ' + icon + '"></i>' +
                '<div class="k">' + key + '</div><div class="v"><bdi>' + value + '</bdi></div>' +
                '<div class="s">' + (sub || '&nbsp;') + '</div></div>';
        }

        /* Where the page writes with .text() or .attr(), which take what they are given as it stands,
           the API's text is read back to text first, and a translated string, which Volt escapes, the
           same way: until 2026-11-06 an & in a description or a reason read &amp; there (the review's G9). */
        function plain(value) {
            return $('<textarea/>').html(value === null || value === undefined ? '' : String(value)).text();
        }

        /* What a script of the boot wrote down of the switch chip, "2027-01-01 06:49 UTC ports 1-10 at 10,240 bytes,
           confirmed": its words in the page's language. Words that are not here stand as they were written;
           tools/test-views.py holds the list and scripts/xgs/switch-jumbo.sh together. */
        const WROTE = {
            "ports 1-10 at 10,240 bytes, confirmed": "{{ lang._("ports 1-10 at 10,240 bytes, confirmed") }}",
            "set by the network agent from each port's MTU": "{{ lang._("set by the network agent from each port's MTU") }}",
            "looked at: the network agent sets each port's limit from its MTU": "{{ lang._("set by the network agent from each port's MTU") }}",
            "off on the settings page: the switch ports stay at 2,048 bytes": "{{ lang._("off on the settings page: the switch ports stay at 2,048 bytes") }}",
            "not set: the coprocessor's port control did not answer on this boot": "{{ lang._("not set: the coprocessor's port control did not answer on this boot") }}",
            "not set: the coprocessor did not come up on this boot": "{{ lang._("not set: the coprocessor did not come up on this boot") }}",
            "not set: the coprocessor's console stayed busy": "{{ lang._("not set: the coprocessor's console stayed busy") }}",
            "not set: the coprocessor's console was kept for the watch over it": "{{ lang._("not set: the coprocessor's console was kept for the watch over it") }}",
            "not set: no Linux prompt on the coprocessor's console": "{{ lang._("not set: no Linux prompt on the coprocessor's console") }}",
            "not set: no UART at I/O port 0x3e8 for the coprocessor's console": "{{ lang._("not set: no UART at I/O port 0x3e8 for the coprocessor's console") }}"
        };
        /* [the time, the words, whether the page has them] of such a line */
        function wrote(line) {
            const m = /^(\d{4}-\d\d-\d\d \d\d:\d\d UTC) (.*)$/.exec(line) || [null, '', line];
            const left = /^not confirmed after three rounds on ports(.*)$/.exec(m[2]);
            const words = left ? "{{ lang._("not confirmed after three rounds on ports") }}" + left[1] : WROTE[m[2]];
            return [m[1], words || m[2], !!words];
        }
        /* What the boot hook wrote down of the fail-to-wire pair, "2027-01-01 06:49 UTC at boot: trigger latched at boot,
           left as is (...): normal, not armed, relay watchdog off, ...": [the time, at a boot, the mode, armed] of it,
           the pair's state as it was left. No mode: the pair was not read. */
        function ftwWrote(line) {
            const m = /^(\d{4}-\d\d-\d\d \d\d:\d\d UTC) (at boot|now): (.*)$/.exec(line) || [null, '', '', line];
            const left = /(?:^|[:;] )(normal|in bypass), (armed|not armed), relay watchdog/.exec(m[3]) || [];
            return [m[1], m[2] === 'at boot', left[1] || null, left[2] ? left[2] === 'armed' : null];
        }

        /*
         * Interfaces sharing a subnet (issue 911): the one applied last loses the subnet's route and
         * answers nothing from it, cable in or not. Each group as the backend found it, from the
         * addresses the system has - a DHCP address counts - and the route it keeps for each subnet.
         */
        function subnetsWarning(groups) {
            const $box = $('#xgs_subnets').empty();
            if (!groups || !groups.length) {
                return;
            }
            const $alert = $('<div class="alert alert-warning" role="alert"/>');
            $alert.append($('<strong/>').text("{{ lang._('Interfaces sharing a subnet') }}"));
            $alert.append($('<p/>').text("{{ lang._('Two interfaces in one subnet share one route, and the one applied last loses it, cable in or not: it answers nothing from that subnet. Give each interface a subnet of its own, or take the address off the one you do not use.') }}"));
            $.each(groups, function (_, group) {
                const $list = $('<ul/>');
                $.each(group.members || [], function (_, m) {
                    const name = (m.descr ? m.descr + ' (' + m.device + ')' : m.device) + ' ' + m.address;
                    let state = "{{ lang._('holds the route') }}";
                    if (m.lost && m.lost.length) {
                        state = $.map(m.lost, function (l) {
                            return "{{ lang._('answers nothing from %s: its replies leave by %s') }}"
                                .replace('%s', l.network).replace('%s', l.route || '-');
                        }).join('; ');
                    }
                    $list.append($('<li/>').append($('<b/>').text(plain(name))).append(document.createTextNode(' - ' + plain(state))));
                });
                $alert.append($list);
            });
            $box.append($alert);
        }

        /*
         * The management port mixed with the coprocessor's ports (issue 911), in red: MGMT reaches the
         * host's CPU on its own and the coprocessor's ports only through the coprocessor, so in their
         * bridge or in a subnet they use the host has two ways into one network and keeps one route.
         */
        function mgmtWarning(all) {
            const $box = $('#xgs_mgmt').empty();
            const label = function (m) {
                return m.descr ? m.descr + ' (' + m.device + ')' : m.device;
            };
            /* the coprocessor's management link in a bridge (scripts/xgs/subnets.py, how "link") */
            const links = $.grep(all || [], function (m) { return m.how === 'link'; });
            const mixed = $.grep(all || [], function (m) { return m.how !== 'link'; });
            if (links.length) {
                const $link = $('<div class="alert alert-danger" role="alert"/>');
                $link.append($('<strong/>').text("{{ lang._('The management link to the coprocessor is in a bridge') }}"));
                $link.append($('<p/>').text("{{ lang._('NPUMGMT is a link between the host and the coprocessor alone, with addresses of its own. Never put it in a bridge: the bridge carries it into another network. Take it out of the bridge in Interfaces: Devices: Bridge.') }}"));
                const $items = $('<ul/>');
                $.each(links, function (_, m) {
                    $items.append($('<li/>').text(plain("{{ lang._('%s is in a bridge: %s') }}".replace('%s', label(m))
                        .replace('%s', $.map(m.others || [], label).join(', ')))));
                });
                $box.append($link.append($items));
            }
            if (!mixed.length) {
                return;
            }
            const $alert = $('<div class="alert alert-danger" role="alert"/>');
            $alert.append($('<strong/>').text("{{ lang._('The management port mixed with the ports of the coprocessor') }}"));
            $alert.append($('<p/>').text("{{ lang._('MGMT is a port of the host itself, not of the coprocessor. Never give it an address in a subnet the ports of the coprocessor use, and never put it in a bridge with them: the host then has two ways into one network, keeps one route for it, and one of the two answers nothing. Give MGMT a subnet of its own, such as its default 192.168.100.1/24.') }}"));
            const $list = $('<ul/>');
            $.each(mixed, function (_, m) {
                const text = m.how === 'bridge' ?
                    "{{ lang._('%s is in a bridge with ports of the coprocessor: %s') }}" :
                    "{{ lang._('%s shares a subnet with ports of the coprocessor: %s') }}";
                $list.append($('<li/>').text(plain(text.replace('%s', label(m))
                    .replace('%s', $.map(m.others || [], label).join(', ')))));
            });
            $box.append($alert.append($list));
        }

        ajaxGet('/api/xgs/ports/get', {}, function (data) {
            mgmtWarning(data && data.mgmt_mixed);
            subnetsWarning(data && data.overlaps);
            const slots = (data && data.module && data.module.slots) || {};
            /* the summary: link, assignment, the expansion module, the switch chip */
            const plist = (data && data.ports) || [];
            const up = plist.filter(function (p) { return String(p.status || '').indexOf('active') === 0; }).length;
            const assigned = plist.filter(function (p) { return p.assigned && (p.assigned.key || p.assigned.descr); }).length;
            const fitted = Object.keys(slots);
            const swText = (data && data.switch) || '';
            const vUsed = Number((data && data.vlans_used) || 0), vMax = Number((data && data.vlans_max) || 64);
            $('#row_ftw').toggle(!!(data && data.family === 'octeontx'));
            $('#xgs_cards').html(
                card(up > 0 ? 'ok' : 'warn', 'fa-plug', "{{ lang._('Front ports') }}", up + ' / ' + plist.length,
                    "{{ lang._('with link') }}") +
                card(assigned > 0 ? 'ok' : 'warn', 'fa-tags', "{{ lang._('Assigned') }}", assigned + ' / ' + plist.length,
                    "{{ lang._('in Interfaces: Assignments') }}") +
                card(fitted.length ? 'ok' : '', 'fa-th-large', "{{ lang._('Expansion module') }}",
                    fitted.length ? (slots[fitted[0]]['assembly.partno'] || '?') : "{{ lang._('none fitted') }}",
                    fitted.length ? "{{ lang._('bay') }}" + ' ' + fitted.join(', ') : '') +
                /* on the XGS 136 the network agent sets the switch's limit from each port's MTU (issue 706) */
                card(swText.indexOf('10,240') >= 0 || swText.indexOf('network agent') >= 0 ? 'ok' : '', 'fa-sitemap', "{{ lang._('Switch chip') }}",
                    swText.indexOf('network agent') >= 0 ? "{{ lang._('Follows the MTU') }}" :
                    swText.indexOf('10,240') >= 0 ? "{{ lang._('Jumbo frames') }}" : "{{ lang._('2,048 bytes') }}",
                    swText ? '<bdi dir="ltr">' + swText.split(' ').slice(0, 3).join(' ') + '</bdi>' : "{{ lang._('set at the end of each boot') }}") +
                /* the drivers' table of VLAN subinterfaces on the front ports: 64, the rest stay with the host */
                card(vUsed > vMax ? 'warn' : (vUsed ? 'ok' : ''), 'fa-tag', "{{ lang._('VLANs in hardware') }}",
                    Math.min(vUsed, vMax) + ' / ' + vMax,
                    vUsed > vMax ? (vUsed - vMax) + ' ' + "{{ lang._('more stay with the host') }}" :
                    "{{ lang._('VLAN interfaces on the front ports') }}"));
            /* what the boot hook found of the fail-to-wire pair, if this board has one; its own line, with the
               relay's registers, is the title */
            const $ftw = $('#xgs_ftw_boot').empty();
            if (data && data.ftw_boot) {
                const line = plain(data.ftw_boot), f = ftwWrote(line);
                $ftw.attr('title', line).append($('<bdi dir="ltr"/>').text(f[0])).append(document.createTextNode(
                    (f[1] ? " {{ lang._('at boot') }}" : '') + ': ' + (f[2] === null ? plain("{{ lang._('not read') }}") :
                    plain(f[2] === 'normal' ? "{{ lang._('normal') }}" : "{{ lang._('bypass: the two ports are joined') }}") + ' \u00b7 ' +
                    plain(f[3] ? "{{ lang._('armed') }}" : "{{ lang._('not armed') }}"))));
            }
            const bays = Object.keys(slots).map(function (bay) {
                const s = slots[bay];
                return "{{ lang._('bay') }}" + ' ' + bay + ': ' + (s['assembly.partno'] || '?') +
                    (s['assembly.revision'] ? ' rev ' + s['assembly.revision'] : '');
            });
            $('#xgs_module').html(bays.length ? bays.join('<br/>') :
                '<span class="text-muted">' + "{{ lang._('none fitted') }}" + '</span>');
            const sw = plain(data && data.switch);
            $('#xgs_switch').html(sw ? (sw.indexOf('network agent') >= 0 ?
                '<i class="fa fa-check text-success"></i> ' + "{{ lang._('Follows the MTU') }}" :
                sw.indexOf('10,240') >= 0 ?
                '<i class="fa fa-check text-success"></i> ' + "{{ lang._('jumbo, 10,240 bytes') }}" :
                "{{ lang._('2,048 bytes') }}") + ' <small class="text-muted"></small>' :
                '<span class="text-muted">' + "{{ lang._('set at the end of each boot') }}" + '</span>');
            if (sw) {
                const s = wrote(sw);
                $('#xgs_switch small').append($('<bdi dir="ltr"/>').text(s[0])).append(document.createTextNode(' '))
                    .append($(s[2] ? '<span/>' : '<bdi dir="ltr"/>').text(plain(s[1])));
            }
        });
        /* the fail-to-wire pair, read on a click: one session through the coprocessor's console */
        $('#xgs_ftw_read').click(function () {
            const btn = $(this).prop('disabled', true);
            $('#xgs_ftw').html('<i class="fa fa-spinner fa-pulse"></i>');
            ajaxGet('/api/xgs/ports/ftw', {}, function (r) {
                btn.prop('disabled', false);
                r = r || {};
                if (r.relay !== '1') {
                    $('#xgs_ftw').html('<span class="text-muted"></span>').find('span').text(
                        plain("{{ lang._('not read') }}") + (r.reason ? ': ' + plain(r.reason) : ''));
                    return;
                }
                const bypass = r.mode === 'bypass';
                const armed = r.armed === '1';
                $('#xgs_ftw').html(
                    '<span class="label label-' + (bypass ? 'danger' : 'success') + '"></span> ' +
                    '<span class="label label-' + (armed ? 'warning' : 'default') + '"></span> ' +
                    '<small class="text-muted"></small> ');
                $('#xgs_ftw .label').eq(0).text(bypass ? plain("{{ lang._('bypass: the two ports are joined') }}") :
                    (r.mode === 'normal' ? plain("{{ lang._('normal') }}") : plain("{{ lang._('not read') }}")));
                $('#xgs_ftw .label').eq(1).text(armed ? plain("{{ lang._('armed') }}") :
                    (r.armed === '0' ? plain("{{ lang._('not armed') }}") : plain("{{ lang._('not read') }}")));
                $('#xgs_ftw small').text((r.pair || '') + (r.cause_text ? ' - ' + r.cause_text : ''));
            });
        });

        /*
         * Power over Ethernet, in a tab of its own: where the appliance has it (labels 11 and 12 on
         * the XGS 136) read from the controller each time the page opens, through the coprocessor;
         * elsewhere the tab says so. Switching a port is granted with XGS: Settings; a user who may
         * only read is told so by the answer.
         */
        /* in an element of its own direction: on an Arabic page "0 W, 53.9 V, 6 mA" stood torn */
        function poeCell(text, cls) {
            return $('<td/>').append($('<bdi/>').text(text === undefined || text === null ? '' : String(text))).addClass(cls || '');
        }
        function poeLoad() {
            ajaxGet('/api/xgs/ports/poe', {}, function (data) {
                if (!data || !data.present) {
                    $('#xgs_poe thead tr').eq(1).hide();
                    $('#xgs_poe_note').hide();
                    $('#xgs_poe_error').attr('class', data && data.error ? 'text-warning' : 'text-muted')
                        .text(plain((data && data.error) || "{{ lang._('Not available on this appliance.') }}")).show();
                    return;
                }
                $('#xgs_poe thead tr').eq(1).show();
                $('#xgs_poe_note').show();
                $('#xgs_poe_error').attr('class', 'text-warning').text(plain(data.error)).toggle(!!data.error);
                $('#xgs_poe_module').text((data.modules || []).map(function (m) {
                    return "{{ lang._('module') }}" + ' ' + m.id + ': ' + m.status + ', ' +
                        "{{ lang._('budget') }}" + ' ' + m.budget_w + ' W';
                }).join(' · '));
                const $rows = $('#xgs_poe_rows').empty();
                (data.ports || []).forEach(function (p) {
                    const powered = String(p.enabled).toLowerCase() === 'yes';
                    let state, cls;
                    if (p.kept_off) {
                        state = p.switched_off ? "{{ lang._('switched off') }}" : "{{ lang._('switched off in the settings, still on') }}";
                        cls = p.switched_off ? 'text-muted' : 'text-warning';
                    } else if (p.switched_off) {
                        state = "{{ lang._('off, not by this page') }}";
                        cls = 'text-warning';
                    } else {
                        state = powered ? "{{ lang._('on, delivering power') }}" : "{{ lang._('on, no device powered') }}";
                        cls = powered ? 'text-success' : '';
                    }
                    const drawn = [p.power_w ? p.power_w + '\u00a0W' : '', p.voltage_v ? p.voltage_v + '\u00a0V' : '',
                        p.current_ma ? p.current_ma + '\u00a0mA' : ''].filter(Boolean).join(', ');
                    const $act = $('<td/>');
                    $('<button type="button" class="btn btn-xs btn-default xgs-poe"/>')
                        .attr('data-label', p.label).attr('data-do', p.kept_off ? 'on' : 'off')
                        .text(p.kept_off ? "{{ lang._('Switch on') }}" : "{{ lang._('Switch off') }}").appendTo($act);
                    $act.append(' ');
                    $('<button type="button" class="btn btn-xs btn-default xgs-poe"/>')
                        .attr('data-label', p.label).attr('data-do', 'cycle').prop('disabled', !!p.kept_off)
                        .text("{{ lang._('Power cycle') }}").appendTo($act);
                    /* the limit the owner chose, kept in the configuration: 15.4 W (af) or 30 W (at) */
                    $act.append(' ');
                    $('<button type="button" class="btn btn-xs btn-default xgs-poe"/>')
                        .attr('data-label', p.label).attr('data-do', p.kept_af ? 'at' : 'af')
                        .text(p.kept_af ? "{{ lang._('Allow 30 W') }}" : "{{ lang._('Limit to 15.4 W') }}").appendTo($act);
                    const lim = String(p.limit_w || '').toUpperCase();
                    const limText = lim === 'AT' ? "{{ lang._('30 W (AT)') }}" :
                        (lim === 'AF' ? "{{ lang._('15.4 W (AF)') }}" : p.limit_w);
                    $('<tr/>').append(poeCell(p.label).css('font-weight', 'bold'), poeCell(state, cls),
                        poeCell(p.detection), poeCell(p['class']), poeCell(drawn || '—'),
                        poeCell(limText), $act).appendTo($rows);
                });
            });
        }
        poeLoad();

        /*
         * The switch's own counters for the ports behind it (scripts/xgs/portstats.py): what a port
         * took in with a bad checksum, too short or too long, or dropped - frames that never reach
         * the host. Read by the plugin's cron every five minutes; "Read now" asks the coprocessor.
         */
        const errNames = {
            in_fcs_err: "{{ lang._('bad checksum') }}", in_rx_err: "{{ lang._('receive error') }}",
            in_undersize: "{{ lang._('too short') }}", in_fragments: "{{ lang._('fragments') }}",
            in_oversize: "{{ lang._('too long') }}", in_jabber: "{{ lang._('jabber') }}",
            in_bad_octets: "{{ lang._('bytes in bad frames') }}", in_discards: "{{ lang._('dropped') }}",
            out_fcs_err: "{{ lang._('sent with a bad checksum') }}", collisions: "{{ lang._('collisions') }}",
            late: "{{ lang._('late collisions') }}", excessive: "{{ lang._('excessive collisions') }}",
            in_errors: "{{ lang._('received in error') }}", in_fifo_drop: "{{ lang._('dropped, receive buffer full') }}",
            out_underflow: "{{ lang._('sent short of data') }}"
        };
        /* The switch's names, then the coprocessor's own MACs' (F1, F2 and the module's ports on an
           XGS 3300): a port has one set or the other. */
        const inErr = ['in_fcs_err', 'in_rx_err', 'in_undersize', 'in_fragments', 'in_oversize', 'in_jabber', 'in_errors'];
        const outErr = ['out_fcs_err', 'collisions', 'late', 'excessive', 'out_underflow'];
        function num(v) {
            return (v === undefined || v === null) ? '?' : Number(v).toLocaleString();
        }
        function bytes(v) {
            if (v === undefined || v === null) {
                return '?';
            }
            const u = ['B', 'KB', 'MB', 'GB', 'TB'];
            let i = 0;
            while (v >= 1000 && i < u.length - 1) {
                v /= 1000;
                i++;
            }
            return (i ? v.toFixed(1) : String(v)) + ' ' + u[i];
        }
        function errCell(c, names, moved) {
            const parts = names.filter(function (n) { return c[n]; }).map(function (n) {
                return errNames[n] + ' ' + num(c[n]);
            });
            const fresh = names.reduce(function (a, n) { return a + ((moved || {})[n] || 0); }, 0);
            const $td = $('<td/>');
            if (!parts.length) {
                return $td.append($('<span class="text-success"/>').text('0'));
            }
            $td.append($('<span/>').addClass(fresh ? 'text-danger' : 'text-warning').text(parts.join(', ')));
            if (fresh) {
                $td.append(' ', $('<small class="text-danger"/>').append($('<bdi dir="ltr"/>').text('+' + num(fresh)),
                    ' ' + "{{ lang._('since the reading before') }}"));
            }
            return $td;
        }
        function countersShow(data) {
            const $rows = $('#xgs_counters_rows').empty();
            const ports = (data && data.ports) || {};
            const rank = function (n) {
                return ({F: 100, A: 200, B: 300}[n.charAt(0)] || 0) + parseInt(n.replace(/\D/g, ''), 10);
            };
            const order = Object.keys(ports).sort(function (a, b) {
                return rank(a) - rank(b);
            });
            order.forEach(function (name) {
                const c = ports[name], moved = ((data.since || {})[name]) || {};
                const inFrames = c.in_frames !== undefined ? c.in_frames :
                    (c.in_unicast || 0) + (c.in_broadcast || 0) + (c.in_multicast || 0);
                const outFrames = c.out_frames !== undefined ? c.out_frames :
                    (c.out_unicast || 0) + (c.out_broadcast || 0) + (c.out_multicast || 0);
                $('<tr/>').append(
                    $('<td/>').css('font-weight', 'bold').text(name),
                    $('<td/>').text(num(inFrames) + ' · ' + bytes(c.in_good_octets)),
                    $('<td/>').text(num(outFrames) + ' · ' + bytes(c.out_octets)),
                    errCell(c, inErr, moved),
                    errCell(c, ['in_discards', 'in_fifo_drop'], moved),
                    errCell(c, outErr, moved)
                ).appendTo($rows);
            });
            const when = data && (data.read_at || data.at);
            $('#xgs_counters_when').text(when && order.length ? "{{ lang._('read') }}" + ' ' + new Date(when * 1000).toLocaleString() : '');
            /* Nothing to show is said in words, the reason on hover: the script's own message is for
               the log, not for the page. */
            $('#xgs_counters_error').text(order.length ? '' : "{{ lang._('Not available on this appliance.') }}")
                .attr('title', plain(data && data.error)).toggle(!order.length);
            $('#xgs_counters thead tr').eq(1).toggle(order.length > 0);
            $('#xgs_counters').show();
        }
        function countersRead(done) {
            const $b = $('#xgs_counters_read').prop('disabled', true);
            ajaxCall('/api/xgs/ports/countersRead', {}, function (data) {
                $b.prop('disabled', false);
                countersShow(data || {});
                if (done) {
                    done();
                }
            });
        }
        /* What the cron kept, and when nothing was kept yet - a boot or an update ago - a reading now. */
        ajaxGet('/api/xgs/ports/counters', {}, function (data) {
            if (data && data.ports && Object.keys(data.ports).length) {
                countersShow(data);
                return;
            }
            countersRead();
        });
        $('#xgs_counters_read').click(function () {
            countersRead();
        });

        /* the tab in the address, as the other pages keep it */
        if (window.location.hash !== '') {
            $('a[href="' + window.location.hash + '"]').tab('show');
        }
        $('.nav-tabs a').on('shown.bs.tab', function (e) {
            history.pushState(null, null, e.target.hash);
        });

        $(document).on('click', '.xgs-poe', function () {
            const label = String($(this).data('label')), act = String($(this).data('do'));
            const run = function () {
                $('.xgs-poe').prop('disabled', true);
                ajaxCall('/api/xgs/poe/set', {label: label, do: act}, function (data) {
                    /* A request a privilege does not reach is answered with OPNsense's page, as HTML
                       with status 200, which ajaxCall hands on as the request itself - measured on an
                       XGS 3300, 2026-11-06, on XGS: Overview's Clear. Every answer of poe.py carries
                       `at`; one without it is that refusal. Until 2026-11-06 a refusal drew no
                       warning, as if the port had been switched (the review's G8). */
                    if (!data || typeof data.at === 'undefined' || data.error || data.result === 'failed') {
                        BootstrapDialog.show({
                            type: BootstrapDialog.TYPE_WARNING,
                            title: "{{ lang._('Power over Ethernet') }}",
                            message: $('<div/>').text(plain((data && data.error) ||
                                "{{ lang._('No answer: this account may lack the XGS: Settings privilege.') }}")),
                            buttons: [{label: "{{ lang._('Close') }}", action: function (dialog) { dialog.close(); }}]
                        });
                    }
                    poeLoad();
                    /* a limit changed makes the controller look for the device again: read it once more */
                    if (act === 'af' || act === 'at') {
                        setTimeout(poeLoad, 5000);
                    }
                });
            };
            /* switching on takes nothing from a device, so it asks nothing; a limit changed either
               way makes the controller look for the device again, which restarts it */
            if (act === 'on') {
                run();
                return;
            }
            const ask = {
                off: ["{{ lang._('Switch this port off? A device it powers goes dark, and the port stays off, also after a reboot, until it is switched on here.') }}",
                    "{{ lang._('Switch off') }}"],
                cycle: ["{{ lang._('Switch this port off and, three seconds later, on again? A device it powers restarts.') }}",
                    "{{ lang._('Power cycle') }}"],
                af: ["{{ lang._('Limit this port to 15.4 W (IEEE 802.3af)? A device it powers restarts, one that needs more stays without power, and the limit stays, also after a reboot, until it is lifted here.') }}",
                    "{{ lang._('Limit to 15.4 W') }}"],
                at: ["{{ lang._('Allow this port 30 W (IEEE 802.3at)? A device it powers restarts.') }}",
                    "{{ lang._('Allow 30 W') }}"]
            }[act];
            stdDialogConfirm("{{ lang._('Power over Ethernet') }}", ask[0], ask[1],
                "{{ lang._('Cancel') }}", run, 'warning');
        });
    });
</script>

<ul class="nav nav-tabs" data-tabs="tabs" id="maintabs">
    <li class="active"><a data-toggle="tab" href="#ports">{{ lang._('Ports') }}</a></li>
    <li><a data-toggle="tab" href="#poe">{{ lang._('Power over Ethernet') }}</a></li>
    <li><a data-toggle="tab" href="#counters">{{ lang._('Counters') }}</a></li>
</ul>

<div class="tab-content content-box">
    <div id="ports" class="tab-pane active">
        <div class="xgs-cards" id="xgs_cards"></div>
        <div id="xgs_mgmt"></div>
        <div id="xgs_subnets"></div>
        <table id="grid-ports" class="table table-bordered table-condensed table-hover table-striped table-responsive">
            <thead>
                <tr>
                    <th data-column-id="status" data-width="6em" data-formatter="status" data-type="string">{{ lang._('Status') }}</th>
                    <th data-column-id="port" data-formatter="port" data-type="string">{{ lang._('Port') }}</th>
                    <th data-column-id="assigned" data-formatter="assigned" data-type="string">{{ lang._('Assigned as') }}</th>
                    <th data-column-id="address" data-type="string">{{ lang._('Address') }}</th>
                    <th data-column-id="mac" data-type="string" data-width="11em">{{ lang._('MAC address') }}</th>
                    <th data-column-id="speed" data-formatter="speed" data-type="string" data-width="13em">{{ lang._('Speed') }}</th>
                    <th data-column-id="media" data-type="string" data-visible="false">{{ lang._('Media') }}</th>
                    <th data-column-id="mtu" data-type="string" data-width="6em">{{ lang._('MTU') }}</th>
                    <th data-column-id="bridge" data-type="string" data-width="7em">{{ lang._('Bridge') }}</th>
                    <th data-column-id="vlans" data-formatter="vlans" data-type="string">{{ lang._('VLANs') }}</th>
                    <th data-column-id="device" data-identifier="true" data-type="string" data-width="7em">{{ lang._('Device') }}</th>
                </tr>
            </thead>
            <tbody></tbody>
            <tfoot></tfoot>
        </table>
        <table class="table table-striped opnsense_standard_table_form">
            <colgroup><col class="col-md-3"/><col class="col-md-9"/></colgroup>
            <tbody>
                <tr>
                    <td><i class="fa fa-info-circle fa-fw text-muted"></i> <b>{{ lang._('Expansion module') }}</b></td>
                    <td id="xgs_module">&hellip;</td>
                </tr>
                <tr>
                    <td><i class="fa fa-info-circle fa-fw text-muted"></i> <b>{{ lang._('Switch chip') }}</b></td>
                    <td id="xgs_switch">&hellip;</td>
                </tr>
                <tr id="row_ftw" style="display: none;">
                    <td><i class="fa fa-info-circle fa-fw text-muted"></i> <b>{{ lang._('Fail-to-wire') }}</b></td>
                    <td>
                        <span id="xgs_ftw"><span class="text-muted">{{ lang._('Port1 and Port2 behind relays that join them when the appliance fails, if armed.') }}</span></span>
                        <button class="btn btn-xs btn-default" id="xgs_ftw_read" type="button"><i class="fa fa-fw fa-refresh"></i> {{ lang._('Read the relay') }}</button>
                        <br/><small class="text-muted" id="xgs_ftw_boot" dir="auto"></small>
                    </td>
                </tr>
                <tr>
                    <td colspan="2" class="text-muted"><small>{{ lang._('Interfaces, VLANs and bridges are set in OPNsense (Interfaces: Assignments, Interfaces: Devices); this page shows them on each front port. The coprocessor carries the VLAN interfaces of up to 64 front-port VLANs, not those in a bridge; the host forwards the rest.') }}</small></td>
                </tr>
            </tbody>
        </table>
    </div>

    <div id="poe" class="tab-pane">
        <div id="xgs_poe">
            <table class="table table-striped table-condensed">
                <thead>
                    <tr>
                        <th colspan="7">
                            <i class="fa fa-bolt fa-fw text-muted"></i> {{ lang._('Power over Ethernet') }}
                            <small class="text-muted" id="xgs_poe_module"></small>
                        </th>
                    </tr>
                    <tr>
                        <th>{{ lang._('Port') }}</th>
                        <th>{{ lang._('Power') }}</th>
                        <th>{{ lang._('Detection') }}</th>
                        <th>{{ lang._('Class') }}</th>
                        <th>{{ lang._('Drawn now') }}</th>
                        <th>{{ lang._('Limit') }}</th>
                        <th></th>
                    </tr>
                </thead>
                <tbody id="xgs_poe_rows"></tbody>
                <tfoot>
                    <tr>
                        <td colspan="7">
                            <div class="text-warning" id="xgs_poe_error" style="display: none;"></div>
                            <small class="text-muted" id="xgs_poe_note">{{ lang._('Read from the PoE controller when the page opens. A port switched off, or limited to 15.4 W, stays so after a reboot; a power cycle is not kept. The controller on this module takes no priority.') }}</small>
                        </td>
                    </tr>
                </tfoot>
            </table>
        </div>
    </div>

    <div id="counters" class="tab-pane">
        <div id="xgs_counters" style="display: none;">
            <table class="table table-striped table-condensed">
                <thead>
                    <tr>
                        <th colspan="6">
                            <i class="fa fa-exclamation-triangle fa-fw text-muted"></i> {{ lang._('Errors and drops on the ports') }}
                            <small class="text-muted" id="xgs_counters_when"></small>
                            <button type="button" class="btn btn-xs btn-default pull-right" id="xgs_counters_read">{{ lang._('Read now') }}</button>
                        </th>
                    </tr>
                    <tr>
                        <th>{{ lang._('Port') }}</th>
                        <th>{{ lang._('Received, frames and bytes') }}</th>
                        <th>{{ lang._('Sent, frames and bytes') }}</th>
                        <th>{{ lang._('Received in error') }}</th>
                        <th>{{ lang._('Dropped on arrival') }}</th>
                        <th>{{ lang._('Errors sending') }}</th>
                    </tr>
                </thead>
                <tbody id="xgs_counters_rows"></tbody>
                <tfoot>
                    <tr>
                        <td colspan="6">
                            <div class="text-muted" id="xgs_counters_error" style="display: none; margin-bottom: 4px;"></div>
                            <small class="text-muted">{{ lang._("The switch chip counts these itself for the ports behind it: Port1 to Port8 and two of the cages. On an XGS 3300 the coprocessor's own MACs count F1, F2 and the expansion module's ports. A frame taken in with a bad checksum, too short or too long, or dropped, never reaches the host or its interface counters. Counted since the coprocessor last started; read every five minutes.") }}</small>
                        </td>
                    </tr>
                </tfoot>
            </table>
        </div>
    </div>
</div>

{{ partial("OPNsense/XGS/credit") }}
