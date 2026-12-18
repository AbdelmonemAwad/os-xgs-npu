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
 */

/*
 * Dashboard widget: the coprocessor at a glance - whether it answers, whether offloading is on,
 * how many connections it forwards by itself, its load, how many of its front ports have a link,
 * and its temperatures.
 *
 * Everything comes from what the pages already read: /api/xgs/status/get for the driver and the
 * offload gate, /api/xgs/ports/search for the ports (the same rows the Ports page and the XGS Ports
 * widget count, expansion module included), /api/xgs/flows/summary for the connections in hardware (the
 * figure the XGS Offloaded Flows widget shows), the load as scripts/xgs/health.py last read it (status.health,
 * every five minutes), and OPNsense's own sensor list for the temperatures the drivers
 * publish (dev.octep.0.temperature.* on the XGS 3300, dev.npuep.0.temperature on the XGS 136).
 * Nothing is derived here that the page does not show; a line that has nothing to say is left out.
 */

export default class XGSCoprocessor extends BaseTableWidget {
    constructor() {
        super();
        this.tickTimeout = 15;
    }

    getMarkup() {
        const $container = $('<div></div>');
        $container.append(this.createTable('xgsCoprocessorTable', {headerPosition: 'left'}));
        return $container;
    }

    icon(good, text) {
        const cls = good === null ? 'fa-circle-o text-muted' : (good ? 'fa-check-circle text-success' : 'fa-times-circle text-danger');
        return `<i class="fa ${cls}"></i>&nbsp;${text}`;
    }

    async onWidgetTick() {
        const status = await this.ajaxCall('/api/xgs/status/get');
        if (!status || status.present === false) {
            $('#xgsCoprocessorTable').html(`<div class="error-message"><a href="/ui/xgs/status">${this.translations.absent}</a></div>`);
            return;
        }

        let ports = [];
        try {
            const found = await this.ajaxCall('/api/xgs/ports/search', JSON.stringify({current: 1, rowCount: -1}), 'POST');
            ports = (found && Array.isArray(found.rows)) ? found.rows : [];
        } catch (e) {
            ports = [];
        }

        let flows = {};
        try {
            flows = await this.ajaxCall('/api/xgs/flows/summary');
        } catch (e) {
            flows = {};
        }

        let temperatures = [];
        try {
            temperatures = await this.ajaxCall('/api/diagnostics/system/system_temperature');
        } catch (e) {
            temperatures = [];
        }

        if (!this.dataChanged('xgs-coprocessor', [status, ports, flows, temperatures])) {
            return;
        }

        const driver = status.driver || {};
        const offload = status.offload || {};
        const up = ports.filter(p => p.status === 'up').length;

        /* Answering is the driver ready AND its fast path answering, as the Overview's card has it: on
           the XGS 136 the driver reads ready while it is attached, and a fast path that stopped
           answering was "answering" here while that card said it was not. */
        const answering = Number(driver.ready) === 1 && !(status.heartbeat && status.heartbeat.state === 'dead');
        const rows = [];
        rows.push([this.translations.coprocessor,
            this.icon(answering, answering ? this.translations.answering : this.translations.silent)]);
        rows.push([this.translations.offloading,
            this.icon(offload.offload_bit_requested === true ? true : null,
                offload.offload_bit_requested === true ? this.translations.on : this.translations.off)]);
        const inHardware = flows && flows.summary ? flows.summary.in_hardware : undefined;
        if (inHardware !== undefined) {
            rows.push([this.translations.inhardware, Number(inHardware).toLocaleString()]);
        }
        /* the one-minute load on its cores, as the Overview's Graphs tab draws it */
        const health = status.health || {};
        if (Array.isArray(health.load) && health.load.length) {
            rows.push([this.translations.load, `<bdi dir="ltr">${Number(health.load[0]).toFixed(2)}</bdi>` +
                (health.cpus ? ` ${this.translations.oncores.replace('%s', health.cpus)}` : '')]);
        }
        if (ports.length) {
            // the figures on their own, left to right: in Arabic "8 / 16" would otherwise read "16 / 8"
            rows.push([this.translations.ports, `<bdi dir="ltr">${up} / ${ports.length}</bdi> ${this.translations.linked}`]);
        }

        /* the coprocessor's own die first, then its memory where its module has a sensor (#858), then
           the air it breathes */
        const names = [
            ['dev.octep.0.temperature.npu', this.translations.npu],
            ['dev.npuep.0.temperature', this.translations.npu],
            ['dev.octep.0.temperature.memory', this.translations.memory],
            ['dev.octep.0.temperature.inlet', this.translations.inlet]
        ];
        const read = Array.isArray(temperatures) ? temperatures : [];
        names.forEach(([device, label]) => {
            const t = read.find(item => item.device === device);
            const value = t ? parseFloat(t.temperature) : NaN;
            if (!isNaN(value)) {
                rows.push([label, `${value.toFixed(1)} &deg;C`]);
            }
        });

        $('#xgsCoprocessorTable .error-message').remove();
        this.updateTable('xgsCoprocessorTable', rows.map(r => [`<a href="/ui/xgs/status">${r[0]}</a>`, r[1]]));
    }
}
