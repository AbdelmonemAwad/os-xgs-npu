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
    /* Summary cards, as on the other coprocessor pages. */
    .xgs-cards { display: flex; flex-wrap: wrap; gap: 12px; padding: 15px; }
    .xgs-card { flex: 1 1 200px; min-width: 190px; border: 1px solid rgba(128, 128, 128, 0.25);
                border-inline-start: 4px solid #9e9e9e; border-radius: 3px; padding: 10px 14px;
                background-color: rgba(128, 128, 128, 0.04); }
    .xgs-card.ok { border-inline-start-color: #5cb85c; }
    .xgs-card.warn { border-inline-start-color: #f0ad4e; }
    .xgs-card .k { font-size: 11px; text-transform: uppercase; letter-spacing: .04em; opacity: 0.6; }
    .xgs-card .v { font-size: 19px; font-weight: 600; line-height: 1.3; margin: 2px 0; }
    .xgs-card .s { font-size: 12px; opacity: 0.7; }
    .xgs-card .fa { opacity: 0.35; float: inline-end; font-size: 18px; margin-top: 2px; }
    /* A theme's line of one pixel beside a grid's rows makes them wider than the grid, and a bar stood under each
       table: without that line a bar is there when a column is out of view, and it leads to it. */
    .tabulator .tabulator-tableholder, .tabulator .tabulator-tableholder .tabulator-table { border-left-width: 0; border-right-width: 0; }
    /* a title of two words takes two lines; a word is never parted */
    .tabulator .tabulator-header .tabulator-col .tabulator-col-content .tabulator-col-title { white-space: normal; word-break: normal; }
    /* Several tables stand in one view: the page's bar has its room from the start, or a table drawn before the bar
       came would stay wider than the page. */
    html { scrollbar-gutter: stable; }
</style>

<script>
    $(document).ready(function () {
        function plain(value) {
            return $('<textarea/>').html(value === null || value === undefined ? '' : String(value)).text();
        }

        function card(cls, icon, key, value, sub) {
            return $('<div class="xgs-card"/>').addClass(cls)
                .append($('<i class="fa"/>').addClass(icon))
                .append($('<div class="k"/>').text(plain(key)))
                .append($('<div class="v"/>').append($('<bdi/>').text(plain(value))))
                .append($('<div class="s"/>').text(plain(sub || ' ')));
        }

        /* bytes as people read them, in powers of a thousand as the interfaces' graphs show them */
        function size(n) {
            n = Number(n);
            const units = ['B', 'kB', 'MB', 'GB', 'TB'];
            let i = 0;
            while (n >= 1000 && i < units.length - 1) {
                n /= 1000;
                i++;
            }
            return (i === 0 ? String(n) : n.toFixed(n < 10 ? 2 : (n < 100 ? 1 : 0))) + ' ' + units[i];
        }

        /* Return to host, with the row's revision beside its index: see the click below. OPNsense 26.7's
           grid draws the column whose id is "commands" with the formatter of that name alone, whatever its
           data-formatter says (opnsense_bootgrid.js, _parseColumns): until 2026-11-06 this one was named
           "release" only, and the button was never drawn - found trying it for #1090. Given under both
           names, for a grid that still reads data-formatter. */
        function release_button(column, row) {
            return '<button type="button" class="btn btn-xs btn-default xgs-release" data-row-id="' +
                plain(row.id).replace(/[^0-9]/g, '') + '" data-row-rev="' +
                plain(row.rev).replace(/[^0-9]/g, '') + '" title="' + "{{ lang._('Return to host') }}" +
                '"><i class="fa fa-fw fa-reply"></i></button>';
        }

        $('#grid-flows').UIBootgrid({
            search: '/api/xgs/flows/search',
            options: {
                selection: false,
                /* the two ends of a connection are longer than their column in most windows: the cells
                   wrap, so that the second is read whole instead of ending in three dots, and the column
                   is never narrower than one address with its port */
                responsive: true,
                formatters: {
                    /*
                     * Addresses, arrows and sizes read left to right in every language: in an
                     * Arabic page, without dir="ltr", the arrow pointed from the destination to the
                     * source and a size lost its number to the far end of the cell.
                     */
                    connection: function (column, row) {
                        /*
                         * a connection a bridge carries: made with its frames left as they are (discovery 9);
                         * one by a VLAN subinterface: its tag written by the coprocessor (discovery 10)
                         */
                        return '<span dir="ltr"><code>' + row.source + '</code> &rarr; <code>' + row.destination + '</code></span>' +
                            (row.bridged ? ' <span class="label label-default" title="' +
                            "{{ lang._('Carried by a bridge: its frames keep their own MACs and TTL.') }}" + '">' +
                            "{{ lang._('bridged') }}" + '</span>' : '') +
                            (row.vlan ? ' <span class="label label-default" title="' +
                            "{{ lang._('By a VLAN: the coprocessor writes its tag - adds, replaces or takes it off.') }}" + '">' +
                            "{{ lang._('VLAN') }}" + '</span>' : '');
                    },
                    ipsec: function (column, row) {
                        if (!row.ipsec) {
                            return '';
                        }
                        return '<i class="fa fa-lock text-success"></i> ' + row.ipsec.split(',').map(function (d) {
                            return d === 'out' ? "{{ lang._('encrypted out') }}" : "{{ lang._('decrypted in') }}";
                        }).join(' &middot; ');
                    },
                    traffic: function (column, row) {
                        if (row.bytes === '') {
                            return '<span class="text-muted">' + "{{ lang._('not counted yet') }}" + '</span>';
                        }
                        /* each way in one piece, where the cell is too narrow for both */
                        return '<span dir="ltr" title="' + "{{ lang._('from the opener') }}" + ' / ' + "{{ lang._('back to it') }}" + '">' +
                            '<span class="text-nowrap">' + size(row.bytes_orig) + ' &rarr;</span> / ' +
                            '<span class="text-nowrap">&larr; ' + size(row.bytes_reply) + '</span></span>';
                    },
                    state: function (column, row) {
                        return row.state === 'active'
                            ? '<i class="fa fa-bolt text-success"></i> ' + "{{ lang._('in hardware') }}"
                            : '<span class="text-muted">' + row.state + '</span>';
                    },
                    /* the next hop each direction leaves by, as the driver keeps it per flow */
                    nhop: function (column, row) {
                        const out = row.nhop_orig ? '&rarr; <code>' + row.nhop_orig + '</code>' : '';
                        const back = row.nhop_reply ? '&larr; <code>' + row.nhop_reply + '</code>' : '';
                        return '<span dir="ltr">' + [out, back].filter(Boolean).join('<br/>') + '</span>';
                    },
                    /* what the coprocessor counts for it added to its pf state (Settings: count_to_pf) */
                    pf: function (column, row) {
                        if (row.pf === 'counted') {
                            return '<i class="fa fa-check text-success"></i> ' + "{{ lang._('counted in pf') }}";
                        }
                        return '<span class="text-muted">' + (row.pf === 'off' ? "{{ lang._('not given to pf') }}" :
                            "{{ lang._('nothing counted yet') }}") + '</span>';
                    },
                    commands: release_button,
                    release: release_button
                }
            }
        });

        /* the connections that left hardware between two readings of this page, newest first */
        function when(t) {
            return t ? new Date(t * 1000).toLocaleString() : '';
        }

        $('#grid-left').UIBootgrid({
            search: '/api/xgs/flows/left',
            options: {
                selection: false,
                responsive: true,
                formatters: {
                    connection: function (column, row) {
                        return '<span dir="ltr"><code>' + row.source + '</code> &rarr; <code>' + row.destination + '</code></span>';
                    },
                    between: function (column, row) {
                        const at = function (t) { return '<bdi dir="ltr" class="text-nowrap">' + when(t) + '</bdi>'; };
                        return row.after ? at(row.after) + ' &ndash; ' + at(row.before) : "{{ lang._('before') }}" + ' ' + at(row.before);
                    },
                    pf: function (column, row) {
                        return row.pf === 'gone' ? "{{ lang._('its pf state is gone: closed, killed or expired') }}" :
                            "{{ lang._('pf still has its state: the host carries it') }}";
                    }
                }
            }
        });

        function load() {
            ajaxGet('/api/xgs/flows/get', {}, function (data) {
                const flows = (data && Array.isArray(data.flows)) ? data.flows : [];
                const counters = (data && data.counters) || {};
                const sealed = flows.filter(function (f) { return (f.ipsec || []).length; }).length;
                /* The count is the driver's own: the listing below stops at the first 4,096. */
                const inUse = counters.flows !== undefined ? counters.flows : flows.length;
                const v6 = flows.filter(function (f) { return String(f.src || '').indexOf(':') >= 0; }).length;
                /* Every connection that has left hardware. The XGS 136's driver counts beside them those its
                   sweep took out, "gone", and the card showed that one: 5 of 8,926 (#1579). */
                const left = [counters.taken, counters.flow_reclaimed, counters.gone, 0].find(function (n) {
                    return n !== undefined;
                });
                $('#xgs_cards').empty()
                    .append(card(inUse ? 'ok' : '', 'fa-bolt', "{{ lang._('In hardware now') }}",
                        Number(inUse).toLocaleString(), counters.conn_max !== undefined ?
                            "{{ lang._('of') }}" + ' ' + Number(counters.conn_max).toLocaleString() + ' ' + "{{ lang._('the table holds') }}" :
                            "{{ lang._('connections the coprocessor forwards by itself') }}"))
                    .append(card(v6 ? 'ok' : '', 'fa-globe', "{{ lang._('IPv6') }}", String(v6),
                        counters.flow_v6_refused ? Number(counters.flow_v6_refused).toLocaleString() + ' ' + "{{ lang._('translated ones left with the host') }}" :
                            "{{ lang._('connections in hardware, as they are') }}"))
                    .append(card(data && data.auto ? 'ok' : '', 'fa-magic', "{{ lang._('Flow maker') }}",
                        data && data.auto ? "{{ lang._('on') }}" : "{{ lang._('off') }}",
                        "{{ lang._('hands settled connections to the coprocessor') }}"))
                    .append(card(sealed ? 'ok' : '', 'fa-lock', "{{ lang._('Through IPsec') }}", String(sealed),
                        "{{ lang._('with their association in hardware') }}"))
                    .append(card('', 'fa-history', "{{ lang._('Taken back') }}",
                        Number(left).toLocaleString(),
                        "{{ lang._('since the driver loaded') }}"))
                    .append(card(counters.flow_excluded || counters.flow_released ? 'warn' : '', 'fa-shield',
                        "{{ lang._('Kept with the host') }}",
                        Number(counters.flow_released || 0).toLocaleString() + ' ' + "{{ lang._('returned by hand') }}",
                        "{{ lang._('the never-offloaded list said no') }}" + ' ' +
                        Number(counters.flow_excluded || 0).toLocaleString() + ' ' + "{{ lang._('times') }}"));
                /* A firewall with a PPPoE link: why its connections out of it are never listed here. */
                if (counters.flow_ppp_refused) {
                    $('#xgs_cards').append(card('', 'fa-plug', "{{ lang._('PPP links') }}",
                        Number(counters.flow_ppp_refused).toLocaleString() + ' ' + "{{ lang._('times') }}",
                        "{{ lang._('a connection out of PPPoE stays with the host: the coprocessor has no field for its header') }}"));
                }
                $('#xgs_note').text(flows.length ? '' : plain("{{ lang._('No connection is forwarded by the coprocessor right now. With the flow maker on, a connection the firewall has let through is handed to it once it has settled.') }}"));
            });
        }

        /*
         * One connection back to the firewall: the coprocessor lets it go and the host forwards it
         * until pf lets its state go - the flow maker does not take it again. Granted with the
         * settings, not with this page: a user who may only read is told so by the answer.
         *
         * With the revision the row was read with, so the driver refuses an index that has gone to
         * another connection since, and its answer says so. Until 2026-11-06 the index went alone,
         * and the connection handed back could be the one made after this row's had closed.
         */
        $(document).on('click', '.xgs-release', function () {
            const id = String($(this).data('row-id'));
            const rev = String($(this).attr('data-row-rev') || '');
            stdDialogConfirm("{{ lang._('Return to host') }}",
                "{{ lang._('Take this connection out of the coprocessor? The firewall forwards it from now on, and the flow maker leaves it alone until it closes.') }}",
                "{{ lang._('Return to host') }}", "{{ lang._('Cancel') }}", function () {
                    ajaxCall('/api/xgs/offload/release/' + id, rev ? {rev: rev} : {}, function (data) {
                        BootstrapDialog.show({
                            type: data && data.released ? BootstrapDialog.TYPE_SUCCESS : BootstrapDialog.TYPE_WARNING,
                            title: "{{ lang._('Return to host') }}",
                            message: $('<div/>').text(plain((data && data.message) ||
                                "{{ lang._('No answer: this account may lack the XGS: Settings privilege.') }}")),
                            buttons: [{label: "{{ lang._('Close') }}", action: function (dialog) { dialog.close(); }}]
                        });
                        load();
                        $('#grid-flows').bootgrid('reload');
                    });
                }, 'warning');
        });

        $('#refreshAct').click(function () {
            load();
            $('#grid-flows').bootgrid('reload');
            $('#grid-left').bootgrid('reload');
        });

        load();
    });
</script>

<div class="tab-content content-box">
    <div class="xgs-cards" id="xgs_cards"></div>
    <div style="padding: 0 15px 10px;" class="text-muted">
        <span id="xgs_note"></span>
        <button id="refreshAct" class="btn btn-xs btn-default pull-right" type="button" title="{{ lang._('Refresh') }}">
            <i class="fa fa-fw fa-refresh"></i> {{ lang._('Refresh') }}
        </button>
    </div>
    <table id="grid-flows" class="table table-bordered table-condensed table-hover table-striped table-responsive">
        <thead>
            <tr>
                <th data-column-id="id" data-identifier="true" data-type="numeric" data-width="6em">{{ lang._('Slot') }}</th>
                <th data-column-id="protocol" data-type="string" data-width="8em">{{ lang._('Protocol') }}</th>
                <th data-column-id="connection" data-formatter="connection" data-sortable="false" data-type="string" data-min-width="190">{{ lang._('Connection') }}</th>
                <th data-column-id="source" data-type="string" data-visible="false">{{ lang._('Source') }}</th>
                <th data-column-id="destination" data-type="string" data-visible="false">{{ lang._('Destination') }}</th>
                <th data-column-id="port" data-type="string" data-width="7em">{{ lang._('Arrives on') }}</th>
                <th data-column-id="nat" data-type="string" data-width="6em">{{ lang._('NAT') }}</th>
                <th data-column-id="ipsec" data-formatter="ipsec" data-type="string">{{ lang._('IPsec') }}</th>
                <th data-column-id="state" data-formatter="state" data-type="string" data-width="9em">{{ lang._('State') }}</th>
                <th data-column-id="punts" data-type="numeric" data-width="6em" data-visible="false">{{ lang._('Handed back') }}</th>
                <th data-column-id="nhop" data-formatter="nhop" data-sortable="false" data-type="string">{{ lang._('Next hop') }}</th>
                <th data-column-id="bytes" data-formatter="traffic" data-type="numeric" data-width="13em">{{ lang._('Counted in hardware') }}</th>
                <th data-column-id="pf" data-formatter="pf" data-type="string" data-width="10em">{{ lang._('In pf') }}</th>
                <th data-column-id="packets" data-type="numeric" data-width="8em" data-visible="false">{{ lang._('Packets in hardware') }}</th>
                <th data-column-id="commands" data-formatter="release" data-sortable="false" data-width="8em">{{ lang._('Commands') }}</th>
            </tr>
        </thead>
        <tbody></tbody>
        <tfoot></tfoot>
    </table>
    <div style="padding: 15px 15px 5px;"><div class="xgs-head"><b>{{ lang._('Left hardware') }}</b></div></div>
    <table id="grid-left" class="table table-condensed table-hover table-striped table-responsive">
        <thead>
            <tr>
                <th data-column-id="n" data-identifier="true" data-type="numeric" data-visible="false">#</th>
                <th data-column-id="protocol" data-type="string" data-width="8em">{{ lang._('Protocol') }}</th>
                <th data-column-id="connection" data-formatter="connection" data-sortable="false" data-type="string" data-min-width="190">{{ lang._('Connection') }}</th>
                <th data-column-id="source" data-type="string" data-visible="false">{{ lang._('Source') }}</th>
                <th data-column-id="destination" data-type="string" data-visible="false">{{ lang._('Destination') }}</th>
                <th data-column-id="before" data-formatter="between" data-type="numeric">{{ lang._('Left between') }}</th>
                <th data-column-id="pf" data-formatter="pf" data-type="string">{{ lang._('Why, as pf tells it now') }}</th>
            </tr>
        </thead>
        <tbody></tbody>
        <tfoot></tfoot>
    </table>
    <div class="text-muted" style="padding: 0 15px 10px;">
        <small>{{ lang._('The drivers count why connections leave hardware but keep no record of each, so this page keeps one: a connection in its last reading and not in this one left between the two. A killed state leaves hardware within two seconds. The last 100 are kept; none are told while the table lists only part of what is in hardware.') }}</small>
    </div>
</div>

{{ partial("OPNsense/XGS/credit") }}
