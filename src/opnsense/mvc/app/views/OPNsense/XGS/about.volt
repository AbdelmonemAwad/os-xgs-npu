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
 #
 # XGS: About. The same facts the README, the site's Legal and Contact pages and SECURITY.md give,
 # in the GUI, in tabs: nothing here says more than those do.
 #}

<style>
    /* Releases: each one folds, its notes are English and run from left to right in every language */
    #releases .rel-top { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 14px; padding: 12px; }
    #rel-find { width: 100%; max-width: 360px; margin: 0; }
    .rel { border-top: 1px solid rgba(128, 128, 128, 0.25); }
    .rel > summary { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; padding: 10px 12px;
                     cursor: pointer; list-style: none; }
    .rel > summary::-webkit-details-marker { display: none; }
    .rel > summary:hover { background-color: rgba(128, 128, 128, 0.08); }
    .rel > summary > .fa { transition: transform 0.15s; }
    .rel[open] > summary > .fa { transform: rotate(90deg); }
    html[dir=rtl] .rel:not([open]) > summary > .fa { transform: rotate(180deg); }
    .rel > summary > a { margin-inline-start: auto; }
    .rel-notes { max-width: 1000px; padding: 2px 40px 12px; line-height: 1.6; text-align: left;
                 overflow-wrap: break-word; }
    .rel-notes p { margin: 0 0 10px; }
    .rel-notes h4 { margin: 16px 0 6px; font-size: 14px; font-weight: bold; }
    .rel-notes ul { margin: 0 0 10px; padding-left: 18px; }
    .rel-notes li { margin-bottom: 6px; }
    .rel-notes li.below { margin-left: 18px; }
    .rel-notes code { white-space: normal; }
    ::highlight(rel-found) { background-color: #f0ad4e; color: #000; }
    @media (max-width: 767px) {
        .rel-notes { padding: 2px 12px 12px; }
    }
</style>

<script>
    $(document).ready(function () {
        /* the tab in the address, as the other pages keep it */
        if (window.location.hash !== '') {
            $('a[href="' + window.location.hash + '"]').tab('show');
        }
        $('.nav-tabs a').on('shown.bs.tab', function (e) {
            history.pushState(null, null, e.target.hash);
        });

        /* The search in Releases. A paragraph or an item stays where it holds every word, or its release's number and
           date do; a heading stays over one that does, and a release with none of them goes. What is left is unfolded,
           its words marked where the browser can (CSS.highlights); with the field empty again every release stands as
           it did before. */
        const $releases = $('#releases details');
        let before = null;
        $('#rel-find').on('input', function () {
            const words = $(this).val().toLowerCase().split(/\s+/).filter(Boolean);
            const found = [];
            before = before || $releases.map(function () { return this.open; }).get();
            $releases.each(function (n) {
                const head = $(this).children('summary').text().toLowerCase() + ' ';
                let $heading = $();
                let any = false;
                $(this).find('p, h4, li:not(.below)').each(function () {
                    const $row = $(this).add($(this).nextUntil('li:not(.below)', 'li.below'));
                    const text = head + $row.text().toLowerCase();
                    const stays = words.every(function (word) { return text.includes(word); });
                    $row.prop('hidden', !stays);
                    if ($row.is('h4')) {
                        $heading = $row;
                    } else if (stays) {
                        $heading.prop('hidden', false);
                        any = true;
                        found.push(...$row.get());
                    }
                });
                $(this).prop('hidden', !any);
                this.open = words.length ? any : before[n];
            });
            before = words.length ? before : null;
            $('#rel-none').prop('hidden', found.length > 0);
            mark(words, found);
        });

        function mark(words, rows) {
            if (!window.CSS || !CSS.highlights) {
                return;
            }
            const ranges = [];
            rows.forEach(function (row) {
                const texts = document.createTreeWalker(row, NodeFilter.SHOW_TEXT);
                while (texts.nextNode()) {
                    const text = texts.currentNode.data.toLowerCase();
                    words.forEach(function (word) {
                        for (let at = text.indexOf(word); at >= 0; at = text.indexOf(word, at + word.length)) {
                            const range = new Range();
                            range.setStart(texts.currentNode, at);
                            range.setEnd(texts.currentNode, at + word.length);
                            ranges.push(range);
                        }
                    });
                }
            });
            CSS.highlights.set('rel-found', new Highlight(...ranges));
        }
    });
</script>

<ul class="nav nav-tabs" data-tabs="tabs" id="maintabs">
    <li class="active"><a data-toggle="tab" href="#project">{{ lang._('Project') }}</a></li>
    <li><a data-toggle="tab" href="#developer">{{ lang._('Developer') }}</a></li>
    <li><a data-toggle="tab" href="#links">{{ lang._('Links') }}</a></li>
    <li><a data-toggle="tab" href="#contact">{{ lang._('Contact') }}</a></li>
    <li><a data-toggle="tab" href="#disclaimer">{{ lang._('Disclaimer') }}</a></li>
    <li><a data-toggle="tab" href="#licences">{{ lang._('Licences') }}</a></li>
    <li><a data-toggle="tab" href="#releases">{{ lang._('Releases') }}</a></li>
</ul>

<div class="tab-content content-box">
    <div id="project" class="tab-pane active table-responsive">
        <table class="table table-striped opnsense_standard_table_form">
            <colgroup><col class="col-md-3"/><col class="col-md-9"/></colgroup>
            <tbody>
                <tr>
                    <td><b>os-xgs-npu</b></td>
                    <td>{{ lang._('OPNsense on Sophos XGS appliances. The appliance is two computers in one box: an x86 host, and a coprocessor that owns every front port. This project is the two FreeBSD drivers for that coprocessor - npuep for the ARMADA family (the XGS 136), octep for the OCTEON TX family (the XGS 3300) - and this plugin around them: the ports, connections and IPsec forwarded by the coprocessor itself, the transceivers, the problem reports and the updates.') }}</td>
                </tr>
                <tr>
                    <td>{{ lang._('Status') }}</td>
                    <td>{{ lang._('Beta. The main part of the work is done; what each appliance still lacks is listed, measured, on the parity page.') }}
                        <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/blob/main/docs/families/parity.md" target="_blank" rel="noopener noreferrer">{{ lang._('Parity') }}</a></td>
                </tr>
                <tr>
                    <td>{{ lang._('Installed') }}</td>
                    <td>{% if release != '' %}<b><bdi>{{ release|escape }}</bdi></b> {% endif %}{% if commit != '' %}<bdi><code>{{ commit|escape }}</code></bdi> {% endif %}<span class="text-muted"><bdi>{{ installedDate|escape }}</bdi></span>
                        {% if release == '' and commit == '' %}<span class="text-muted">{{ lang._('not recorded') }}</span>{% endif %}
                        &middot; <a href="/ui/xgs/updates" style="unicode-bidi: isolate;">{{ lang._('XGS: Updates') }}</a></td>
                </tr>
                <tr>
                    <td>{{ lang._('Purpose') }}</td>
                    <td>{{ lang._('An open-source project, run privately and without any commercial purpose: nothing is sold and nothing is advertised. It gives hardware whose vendor support has ended a second life as a firewall.') }}</td>
                </tr>
            </tbody>
        </table>
    </div>

    <div id="developer" class="tab-pane table-responsive">
        <table class="table table-striped opnsense_standard_table_form">
            <colgroup><col class="col-md-3"/><col class="col-md-9"/></colgroup>
            <tbody>
                <tr>
                    <td>{{ lang._('Author') }}</td>
                    <td><b>Abdelmonem Awad</b> &middot;
                        <a href="https://github.com/AbdelmonemAwad" target="_blank" rel="noopener noreferrer">github.com/AbdelmonemAwad</a></td>
                </tr>
                <tr>
                    <td>{{ lang._('How it is worked on') }}</td>
                    <td>{{ lang._('One person, in the evenings: an answer takes days, not hours. Every measurement on the project pages was taken on the appliances of the lab of the author, and is photographed.') }}</td>
                </tr>
                <tr>
                    <td>{{ lang._('By the same author') }}</td>
                    <td>{{ lang._('The appliance plugins this one works with: the Arabic translation and right-to-left layout of OPNsense, fan control, the front panel, link health, the network report and the XGS theme - each in its own repository, under Links.') }}</td>
                </tr>
            </tbody>
        </table>
    </div>

    <div id="links" class="tab-pane table-responsive">
        <table class="table table-striped table-condensed">
            <tbody>
                <tr><td style="width: 30%;">{{ lang._('The site') }}</td><td><a href="https://npuforge.org" target="_blank" rel="noopener noreferrer">npuforge.org</a></td></tr>
                <tr><td>{{ lang._('The source') }}</td><td><a href="https://github.com/AbdelmonemAwad/os-xgs-npu" target="_blank" rel="noopener noreferrer">github.com/AbdelmonemAwad/os-xgs-npu</a></td></tr>
                <tr><td>{{ lang._('Releases') }}</td><td><a href="https://github.com/AbdelmonemAwad/os-xgs-npu/releases" target="_blank" rel="noopener noreferrer">github.com/AbdelmonemAwad/os-xgs-npu/releases</a></td></tr>
                <tr><td>{{ lang._('What changed') }}</td><td><a href="https://github.com/AbdelmonemAwad/os-xgs-npu/blob/main/CHANGELOG.md" target="_blank" rel="noopener noreferrer">CHANGELOG.md</a></td></tr>
                <tr><td>{{ lang._('Documentation') }}</td><td><a href="https://npuforge.org/docs/" target="_blank" rel="noopener noreferrer">npuforge.org/docs</a> &middot; <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/wiki" target="_blank" rel="noopener noreferrer">{{ lang._('the wiki') }}</a></td></tr>
                <tr><td>{{ lang._('An installation image') }}</td><td><a href="https://build.npuforge.org/" target="_blank" rel="noopener noreferrer">build.npuforge.org</a></td></tr>
                <tr><td>{{ lang._('Issues') }}</td><td><a href="https://github.com/AbdelmonemAwad/os-xgs-npu/issues" target="_blank" rel="noopener noreferrer">github.com/AbdelmonemAwad/os-xgs-npu/issues</a></td></tr>
                <tr><td>{{ lang._('The plugins') }}</td><td>
                    <a href="https://github.com/AbdelmonemAwad/opnsense-arabic" target="_blank" rel="noopener noreferrer">opnsense-arabic</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/opnsense-rtl" target="_blank" rel="noopener noreferrer">opnsense-rtl</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-fanctl" target="_blank" rel="noopener noreferrer">os-fanctl</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-frontpanel" target="_blank" rel="noopener noreferrer">os-frontpanel</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-linkhealth" target="_blank" rel="noopener noreferrer">os-linkhealth</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-netreport" target="_blank" rel="noopener noreferrer">os-netreport</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-watchdog" target="_blank" rel="noopener noreferrer">os-watchdog</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-kernelfollow" target="_blank" rel="noopener noreferrer">os-kernelfollow</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-blocklists" target="_blank" rel="noopener noreferrer">os-blocklists</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-portguard" target="_blank" rel="noopener noreferrer">os-portguard</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-fallbackcrypto" target="_blank" rel="noopener noreferrer">os-fallbackcrypto</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-trafficpriority" target="_blank" rel="noopener noreferrer">os-trafficpriority</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-appcontrol" target="_blank" rel="noopener noreferrer">os-appcontrol</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-useridentity" target="_blank" rel="noopener noreferrer">os-useridentity</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-quota" target="_blank" rel="noopener noreferrer">os-quota</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-modsecurity" target="_blank" rel="noopener noreferrer">os-modsecurity</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-configaudit" target="_blank" rel="noopener noreferrer">os-configaudit</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-whoisonline" target="_blank" rel="noopener noreferrer">os-whoisonline</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-filetypes" target="_blank" rel="noopener noreferrer">os-filetypes</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-hotspotpolicy" target="_blank" rel="noopener noreferrer">os-hotspotpolicy</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-pimd" target="_blank" rel="noopener noreferrer">os-pimd</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-sflow" target="_blank" rel="noopener noreferrer">os-sflow</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-clientless" target="_blank" rel="noopener noreferrer">os-clientless</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-openwisp" target="_blank" rel="noopener noreferrer">os-openwisp</a> &middot;
                    <a href="https://github.com/AbdelmonemAwad/os-theme-xgs" target="_blank" rel="noopener noreferrer">os-theme-xgs</a></td></tr>
            </tbody>
        </table>
    </div>

    <div id="contact" class="tab-pane table-responsive">
        <table class="table table-striped table-condensed">
            <tbody>
                <tr>
                    <td style="width: 30%;">{{ lang._('A question, an idea, an appliance not listed') }}</td>
                    <td><a href="mailto:contact@npuforge.org">contact@npuforge.org</a> &middot;
                        <a href="https://npuforge.org/contact/" target="_blank" rel="noopener noreferrer">{{ lang._('the form on the site') }}</a></td>
                </tr>
                <tr>
                    <td>{{ lang._('Something wrong on this appliance') }}</td>
                    <td><a href="/ui/xgs/reports">{{ lang._('XGS: Problem Reports') }}</a>{{ lang._(', which sends what is needed and nothing private - or an issue on GitHub.') }}</td>
                </tr>
                <tr>
                    <td>{{ lang._('A security problem') }}</td>
                    <td>{{ lang._('Privately, never in an issue:') }}
                        <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/security/advisories/new" target="_blank" rel="noopener noreferrer">{{ lang._('report a vulnerability on GitHub') }}</a> -
                        {{ lang._('or without a GitHub account') }} <a href="mailto:security@npuforge.org">security@npuforge.org</a></td>
                </tr>
                <tr>
                    <td>{{ lang._('A rights holder') }}</td>
                    <td><a href="mailto:contact@npuforge.org">contact@npuforge.org</a>{{ lang._(': it is looked at promptly, and corrected or taken down if it should be.') }}</td>
                </tr>
            </tbody>
        </table>
    </div>

    <div id="disclaimer" class="tab-pane" style="padding: 15px;">
        <p><b>{{ lang._('No warranty.') }}</b> {{ lang._('The software is provided as is, without a warranty of any kind, as its licence says in full. Installing another operating system on an appliance replaces the one of its vendor, may end the support of the vendor for it, and can leave it unable to start until it is recovered. No one else is answerable for what it does to your hardware, your network or your data: if you load it, that decision and its consequences are yours. Try a release on an appliance you can reach before you trust it with a network you depend on.') }}</p>
        <p>{{ lang._('The measurements were taken on the appliances named on each page, in the conditions each page describes. They say what happened there, not what any other appliance or network will do.') }}</p>
        <p><b>{{ lang._('Independent.') }}</b> {{ lang._('This project is not affiliated with, endorsed by or sponsored by Deciso B.V., Sophos Ltd. or Marvell, and their names are used only to say what this software runs on and works with. OPNsense is a registered trademark of Deciso B.V.; Sophos and XGS are trademarks of Sophos Ltd.; Marvell, ARMADA, OCTEON and Cavium are trademarks of Marvell. Every other name belongs to whoever owns it.') }}</p>
        <p>{{ lang._('No Sophos software or firmware is distributed here. The drivers are written by this project; where code of a vendor was read to learn how the hardware behaves, or a fact was read from software on the appliance, the provenance pages say what was read and why.') }}
            <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/blob/main/docs/provenance.md" target="_blank" rel="noopener noreferrer">{{ lang._('Provenance') }}</a></p>
    </div>

    <div id="licences" class="tab-pane table-responsive">
        <table class="table table-striped table-condensed">
            <tbody>
                <tr>
                    <td style="width: 30%;">{{ lang._('The software and its documentation') }}</td>
                    <td><a href="https://github.com/AbdelmonemAwad/os-xgs-npu/blob/main/LICENSE" target="_blank" rel="noopener noreferrer">BSD-2-Clause</a> &middot; Copyright &copy; 2026 Abdelmonem Awad</td>
                </tr>
                <tr>
                    <td>{{ lang._('The photographs and screenshots') }}</td>
                    <td><a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a>{{ lang._(': use them freely, naming the author and linking to the project.') }}</td>
                </tr>
                <tr>
                    <td>{{ lang._('Each plugin') }}</td>
                    <td>{{ lang._('Under the licence of its own repository.') }}</td>
                </tr>
                <tr>
                    <td>OPNsense</td>
                    <td>{{ lang._('OPNsense belongs to Deciso B.V. and is under its own licence; its footer below is left as it is.') }}</td>
                </tr>
            </tbody>
        </table>
    </div>

    <div id="releases" class="tab-pane">
        {% if releases|length == 0 %}
        <table class="table table-striped table-condensed"><tbody><tr><td class="text-muted">
            {{ lang._('This install keeps no list of the releases; the releases page on GitHub has them all.') }}
            <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/releases" target="_blank" rel="noopener noreferrer">github.com/AbdelmonemAwad/os-xgs-npu/releases</a>
        </td></tr></tbody></table>
        {% else %}
        <div class="rel-top">
            <input type="search" class="form-control" id="rel-find" autocomplete="off" placeholder="{{ lang._('Search') }}" aria-label="{{ lang._('Search') }}">
            <span class="text-muted" id="rel-none" hidden>{{ lang._('No results found') }}</span>
        </div>
        {% endif %}
        {% for r in releases %}
        <details class="rel"{% if loop.first or r['version'] == installedVersion %} open{% endif %}>
            <summary>
                <i class="fa fa-chevron-right fa-fw text-muted"></i>
                <b><bdi>{{ r['version']|escape }}</bdi></b>
                <span class="text-muted"><bdi>{{ r['date']|escape }}</bdi></span>
                {% if r['version'] == installedVersion %}<span class="label label-success">{{ lang._('installed here') }}</span>{% endif %}
                <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/releases/tag/v{{ r['version']|escape }}" target="_blank" rel="noopener noreferrer">GitHub</a>
            </summary>
            <div class="rel-notes" dir="ltr" lang="en">
                {% for g in r['groups'] %}
                {% if g['tag'] == 'list' %}<ul>{% endif %}
                {% for row in g['rows'] %}
                {% if g['tag'] == 'list' %}<li{% if row['below'] %} class="below"{% endif %}>{% elseif g['tag'] == 'heading' %}<h4>{% else %}<p>{% endif %}
                {%- for x in row['parts'] -%}
                {%- if x['url'] != '' %}<a href="{{ x['url']|escape }}" target="_blank" rel="noopener noreferrer">{% endif -%}
                {%- if x['bold'] %}<b>{% endif %}{% if x['struck'] %}<s>{% endif %}{% if x['code'] %}<code>{% endif -%}
                {%- if g['tag'] == 'heading' and x['text'] == 'Fixes' %}{{ lang._('Fixes') }}
                {%- elseif g['tag'] == 'heading' and x['text'] == 'Improvements and additions' %}{{ lang._('Improvements and additions') }}
                {%- elseif g['tag'] == 'heading' and x['text'] == 'Documentation' %}{{ lang._('Documentation') }}
                {%- else %}{{ x['text']|escape }}{% endif -%}
                {%- if x['code'] %}</code>{% endif %}{% if x['struck'] %}</s>{% endif %}{% if x['bold'] %}</b>{% endif -%}
                {%- if x['url'] != '' %}</a>{% endif -%}
                {%- endfor -%}
                {% if g['tag'] == 'list' %}</li>{% elseif g['tag'] == 'heading' %}</h4>{% else %}</p>{% endif %}
                {% endfor %}
                {% if g['tag'] == 'list' %}</ul>{% endif %}
                {% endfor %}
            </div>
        </details>
        {% endfor %}
    </div>
</div>

{{ partial("OPNsense/XGS/credit") }}
