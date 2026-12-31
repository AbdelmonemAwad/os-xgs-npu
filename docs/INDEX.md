<!-- reviewed: generated -->
# Every page, and when it is read again

> Written by `tools/docs-index.py` from the pages themselves - do not edit it by hand, run the
> tool. Each page's date is the line at its top; how long it may go unread is set by its kind,
> in [REVIEW.md](REVIEW.md). Where to start reading is [README.md](README.md).
>
> The documents at the top of the repository are not listed here: how decisions are made and who
> does what is [GOVERNANCE.md](../GOVERNANCE.md), and [the README](../README.md#documentation)
> names the rest. What the security rests on is [assurance-case.md](assurance-case.md), below.

**309 pages** in 10 kinds. The next one due is [How the pages are kept current](REVIEW.md), on 2027-01-04.

**Jump to:** [The hub and the pages beside it](#kind-top) &middot; [The guide - what the README used to carry](#kind-guide) &middot; [The coprocessor families](#kind-families) &middot; [The appliances as objects](#kind-hardware) &middot; [The ARMADA driver](#kind-npuep) &middot; [The OCTEON TX driver](#kind-octep) &middot; [OCTEON TX provenance](#kind-octeontx) &middot; [The measurements](#kind-measurements) &middot; [The findings, dated](#kind-findings) &middot; [Images](#kind-images)

| | page | pages | read every | reviewed | due |
|--:|:---|--:|--:|:-:|:-:|
| | <a name="kind-top"></a>**The hub and the pages beside it** &nbsp;<sub>`docs/`</sub> | **17** | **60 days** | | |
| 1 | [The documentation](README.md) | | | 2026-12-11 | 2027-02-09 |
| 2 | [How the pages are kept current](REVIEW.md) | | | 2026-11-05 | 2027-01-04 |
| 3 | [Advisories checked against the appliances](advisories.md) | | | 2026-12-27 | 2027-02-25 |
| 4 | [The assurance case](assurance-case.md) | | | 2026-12-10 | 2027-02-08 |
| 5 | [Behaviour tests](behaviour-tests.md) | | | 2026-12-01 | 2027-01-30 |
| 6 | [The boot screen and its records](boot-screen.md) | | | 2026-12-27 | 2027-02-25 |
| 7 | [Dependencies: what reads them, and what a finding waits for](dependency-policy.md) | | | 2026-12-21 | 2027-02-19 |
| 8 | [Every interface, as the code has it](interfaces.md) | | | 2026-12-10 | 2027-02-08 |
| 9 | [Problem reports](problem-reports.md) | | | 2026-12-18 | 2027-02-16 |
| 10 | [Where the knowledge in this tree came from](provenance.md) | | | 2026-12-18 | 2027-02-16 |
| 11 | [Regression tests for the fixes of the last six months](regression-tests.md) | | | 2026-12-11 | 2027-02-09 |
| 12 | [Making a published build again](reproducible-build.md) | | | 2026-12-11 | 2027-02-09 |
| 13 | [Secrets and credentials](secrets.md) | | | 2026-12-11 | 2027-02-09 |
| 14 | [The plugins' self-check](selfcheck.md) | | | 2026-12-26 | 2027-02-24 |
| 15 | [How the code is written, and what holds it there](style.md) | | | 2026-12-11 | 2027-02-09 |
| 16 | [Running the tests](testing.md) | | | 2026-12-11 | 2027-02-09 |
| 17 | [How it was found](the-road.md) | | | 2026-12-18 | 2027-02-16 |
| | <a name="kind-guide"></a>**The guide - what the README used to carry** &nbsp;<sub>`docs/guide/`</sub> | **13** | **60 days** | | |
| 18 | [Background, and what the two appliances are](guide/background.md) | | | 2026-12-18 | 2027-02-16 |
| 19 | [Before you install](guide/before-you-install.md) | | | 2026-12-29 | 2027-02-27 |
| 20 | [Families and hardware](guide/families-and-hardware.md) | | | 2026-12-20 | 2027-02-18 |
| 21 | [Questions people ask](guide/faq.md) | | | 2026-12-18 | 2027-02-16 |
| 22 | [The words these pages use](guide/glossary.md) | | | 2026-12-18 | 2027-02-16 |
| 23 | [How it works, briefly](guide/how-it-works.md) | | | 2026-12-18 | 2027-02-16 |
| 24 | [Installing, the pages, updating](guide/installing.md) | | | 2026-12-10 | 2027-02-08 |
| 25 | [What it cannot do](guide/limitations.md) | | | 2026-12-18 | 2027-02-16 |
| 26 | [Every badge, as the README carried them until 2026-10-18](guide/measured.md) | | | 2026-12-18 | 2027-02-16 |
| 27 | [Installing, step by step](guide/step-by-step.md) | | | 2026-12-18 | 2027-02-16 |
| 28 | [The pages, one by one](guide/the-pages.md) | | | 2026-11-08 | 2027-01-07 |
| 29 | [Updating an appliance, step by step](guide/updating.md) | | | 2026-12-18 | 2027-02-16 |
| 30 | [What works](guide/what-works.md) | | | 2026-12-20 | 2027-02-18 |
| | <a name="kind-families"></a>**The coprocessor families** &nbsp;<sub>`docs/families/`</sub> | **15** | **90 days** | | |
| 31 | [Families](families/README.md) | | | 2026-12-18 | 2027-03-18 |
| 32 | [ARMADA - Marvell CN913x](families/armada.md) | | | 2026-10-20 | 2027-01-18 |
| 33 | [Each board's own limits](families/board-limits.md) | | | 2026-10-18 | 2027-01-16 |
| 34 | [Every model's front ports, by the number on its board](families/front-ports-by-model.md) | | | 2026-12-02 | 2027-03-02 |
| 35 | [GR](families/gr.md) | | | 2026-12-02 | 2027-03-02 |
| 36 | [The crypto path, and why a host frame is refused](families/octeon-tx-crypto-path.md) | | | 2026-10-11 | 2027-01-09 |
| 37 | [The rest of the appliance, and what driving each piece would need](families/octeon-tx-peripherals.md) | | | 2026-10-17 | 2027-01-15 |
| 38 | [OCTEON TX - the reference](families/octeon-tx-reference.md) | | | 2026-10-20 | 2027-01-18 |
| 39 | [The RPC facility, and the LIF gate behind the return direction](families/octeon-tx-rpc.md) | | | 2026-10-07 | 2027-01-05 |
| 40 | [OCTEON TX - Cavium CN83XX](families/octeon-tx.md) | | | 2026-10-11 | 2027-01-09 |
| 41 | [OCTEON TX2 98XX - Marvell CN98XX](families/octeon-tx2-98xx.md) | | | 2026-12-02 | 2027-03-02 |
| 42 | [OCTEON TX2 - Marvell CN9xxx](families/octeon-tx2.md) | | | 2026-12-02 | 2027-03-02 |
| 43 | [What one appliance has and the other does not](families/parity.md) | | | 2026-10-24 | 2027-01-22 |
| 44 | [How each vendor version numbers the control channel's commands, and how the drivers tell](families/rpc-numbering.md) | | | 2026-10-25 | 2027-01-23 |
| 45 | [TOPAZ](families/topaz.md) | | | 2026-12-02 | 2027-03-02 |
| | <a name="kind-hardware"></a>**The appliances as objects** &nbsp;<sub>`docs/hardware/`</sub> | **2** | **90 days** | | |
| 46 | [The XGS 136](hardware/xgs136.md) | | | 2026-10-20 | 2027-01-18 |
| 47 | [The XGS 3300](hardware/xgs3300.md) | | | 2026-10-16 | 2027-01-14 |
| | <a name="kind-npuep"></a>**The ARMADA driver** &nbsp;<sub>`docs/npuep/`</sub> | **10** | **90 days** | | |
| 48 | [The facility protocol](npuep/facility-protocol.md) | | | 2026-10-11 | 2027-01-09 |
| 49 | [GIU, the datapath that owns the fourteen front ports](npuep/giu.md) | | | 2026-10-11 | 2027-01-09 |
| 50 | [The management link gets its place in OPNsense](npuep/mvmgmt-in-opnsense.md) | | | 2026-10-21 | 2027-01-19 |
| 51 | [mvmgmt0, the management interface](npuep/mvmgmt.md) | | | 2026-10-11 | 2027-01-09 |
| 52 | [The NetAgent mailbox, and per-port control](npuep/netagent.md) | | | 2026-10-11 | 2027-01-09 |
| 53 | [Bringing the NPU out of reset](npuep/npu-bring-up.md) | | | 2026-12-30 | 2027-03-30 |
| 54 | [Offload on the ARMADA family: the plan](npuep/offload-plan.md) | | | 2026-10-20 | 2027-01-18 |
| 55 | [Porting notes](npuep/porting-notes.md) | | | 2026-10-11 | 2027-01-09 |
| 56 | [The control channel's payloads on the ARMADA, beside the OCTEON TX's](npuep/rpc-payloads.md) | | | 2026-10-14 | 2027-01-12 |
| 57 | [The control channel, and the tables that make receive work](npuep/rpc.md) | | | 2026-10-11 | 2027-01-09 |
| | <a name="kind-octep"></a>**The OCTEON TX driver** &nbsp;<sub>`docs/octep/`</sub> | **11** | **90 days** | | |
| 58 | [The appliance in OPNsense's own settings](octep/appliance-defaults.md) | | | 2026-10-17 | 2027-01-15 |
| 59 | [The coprocessor's section of the menu](octep/coprocessor-section.md) | | | 2026-10-22 | 2027-01-20 |
| 60 | [Expansion modules: every port the coprocessor reports, named as the coprocessor names it](octep/expansion-modules.md) | | | 2026-10-18 | 2027-01-16 |
| 61 | [Binding an offloaded flow to a `pf` state](octep/flow-lifecycle.md) | | | 2026-10-17 | 2027-01-15 |
| 62 | [Plan: the front ports assign themselves at the first boot, with a countdown](octep/interface-assignment.md) | | | 2026-11-01 | 2027-01-30 |
| 63 | [`if_ipsec_accel_methods`: the six calls, their contracts, and the order that must not be got wrong](octep/ipsec-offload-surface.md) | | | 2026-10-11 | 2027-01-09 |
| 64 | [The LIF table: what has to be created, in what order, and why one entry was found](octep/lif-provisioning.md) | | | 2026-10-16 | 2027-01-14 |
| 65 | [Offloading, as a setting the owner decides](octep/offload-is-a-setting.md) | | | 2026-10-17 | 2027-01-15 |
| 66 | [Where a flow has to come from](octep/pf-state-to-flow.md) | | | 2026-10-11 | 2027-01-09 |
| 67 | [Where OPNsense reloads `pf`, and where a revision bump has to attach](octep/ruleset-reload.md) | | | 2026-10-16 | 2027-01-14 |
| 68 | [Suricata's verdict, the application and pf's tag in the hardware flow (hw-08): a design](octep/verdict-and-app-in-the-flow.md) | | | 2026-12-18 | 2027-03-18 |
| | <a name="kind-octeontx"></a>**OCTEON TX provenance** &nbsp;<sub>`docs/octeontx/`</sub> | **2** | **90 days** | | |
| 69 | [Where the OCTEON TX knowledge came from](octeontx/provenance.md) | | | 2026-10-12 | 2027-01-10 |
| 70 | [Capturing the XGS 3300 while it runs its own firmware](octeontx/sfos-capture-plan.md) | | | 2026-10-11 | 2027-01-09 |
| | <a name="kind-measurements"></a>**The measurements** &nbsp;<sub>`docs/measurements/`</sub> | **163** | **180 days** | | |
| 71 | [Measurements, by appliance](measurements/README.md) | | | 2026-10-24 | 2027-04-22 |
| 72 | [A network agent that answers nothing, on the XGS 136, 2026-12-29](measurements/agent-silent-2026-12-29.md) | | | 2026-12-29 | 2027-06-27 |
| 73 | [Unusual traffic, reported, measured, 2026-10-19](measurements/anomaly-2026-10-19.md) | | | 2026-10-19 | 2027-04-17 |
| 74 | [Three appliances on one bench, 2026-10-17](measurements/bench-2026-10-17.md) | | | 2026-10-17 | 2027-04-15 |
| 75 | [The boot screen of 0.2.0-alpha.4 on the XGS 136 and the second XGS 3300, 2026-12-18](measurements/boot-screen-2026-12-18.md) | | | 2026-12-18 | 2027-06-16 |
| 76 | [Thirty boots of the XGS 136, Port1 receiving after every one, 2026-10-25](measurements/boot-series-676-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 77 | [Bridged connections in hardware, measured on the XGS 3300 and the XGS 136, 2026-10-24](measurements/bridged-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 78 | [What a cage carries, read from its module, measured, 2026-10-19](measurements/cage-medium-2026-10-19.md) | | | 2026-10-19 | 2027-04-17 |
| 79 | [Copies for a packet capture on the second XGS 3300: every frame to 500 Mbit/s on one boot, checked at the PC's 10G cards, 2026-11-11](measurements/capture-10g-2026-11-11.md) | | | 2026-11-11 | 2027-05-10 |
| 80 | [A packet capture and a datagram longer than its way out, measured, 2026-12-27](measurements/capture-long-2026-12-27.md) | | | 2026-12-28 | 2027-06-26 |
| 81 | [A CARP failover with a TCP connection in hardware: it dies without the numbers for pfsync and goes on with them, 2026-11-15](measurements/carp-failover-2026-11-15.md) | | | 2026-11-15 | 2027-05-14 |
| 82 | [The command channel waited for, not looked at once, 2026-10-24](measurements/channel-claim-wait-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 83 | [A frame that comes in damaged, and the checksum it leaves the XGS 3300 with, measured, 2026-12-26](measurements/checksum-2026-12-26.md) | | | 2026-12-26 | 2027-06-24 |
| 84 | [The ciphers nobody had tried: SHA-384 taken, ChaCha20 refused, 2026-10-25](measurements/cipher-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 85 | [A blind reset into a connection in hardware, judged by pf again, measured, 2026-10-24](measurements/closing-check-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 86 | [A line on the console and the receive rings, measured, 2026-12-28](measurements/console-line-2026-12-28.md) | | | 2026-12-28 | 2027-06-26 |
| 87 | [A logger for the coprocessor's console, built and measured, 2026-10-25](measurements/console-logger-2026-10-25.md) | | | 2026-10-27 | 2027-04-25 |
| 88 | [The coprocessor's own watchdog and memory error reports, 2026-10-25](measurements/copro-health-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 89 | [The management link, the switch's bus and a recovery without the network agent, 2026-12-28](measurements/coprocessor-agent-2026-12-28.md) | | | 2026-12-28 | 2027-06-26 |
| 90 | [The coprocessor's watchdog feeder, looked after from the host, 2026-10-27](measurements/coprocessor-feeder-2026-10-27.md) | | | 2026-11-02 | 2027-05-01 |
| 91 | [A coprocessor's reset seen coming, or slowed down, 2026-11-02](measurements/coprocessor-quiesce-2026-11-02.md) | | | 2026-11-03 | 2027-05-02 |
| 92 | [The coprocessor taken up again in place, on both families, 2026-10-26](measurements/coprocessor-recovery-2026-10-26.md) | | | 2026-10-26 | 2027-04-24 |
| 93 | [A coprocessor's reset and BAR2, and the guard that keeps the host up, 2026-11-04](measurements/coprocessor-reset-bar2-2026-11-04.md) | | | 2026-12-30 | 2027-06-28 |
| 94 | [The coprocessor's state kept the moment its fast path stops, and a recovery that waits for the new boot, 2026-10-31](measurements/coprocessor-stop-capture-2026-10-31.md) | | | 2026-10-31 | 2027-04-29 |
| 95 | [The coprocessor's counters cleared, on the XGS 136 and both XGS 3300s, 2026-10-25](measurements/counters-clear-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 96 | [Captive Portal clients in hardware, measured, 2026-10-24](measurements/cp-hardware-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 97 | [Connections that "Cut in hardware" did not stop, measured, 2026-12-28](measurements/cut-kept-2026-12-28.md) | | | 2026-12-28 | 2027-06-26 |
| 98 | [What wakes a deaf ring: three tries and the vendor's way, on the second XGS 3300, 2026-10-27](measurements/deaf-ring-wakes-2026-10-27.md) | | | 2026-11-03 | 2027-05-02 |
| 99 | [A ring's memory given back only once the coprocessor is known to have stopped with it, on the first XGS 3300 and the XGS 136, 2026-11-01](measurements/dma-teardown-2026-11-01.md) | | | 2026-11-02 | 2027-05-01 |
| 100 | [Does the coprocessor drop an address it is given? Measured, 2026-10-19](measurements/dos-probe-2026-10-19.md) | | | 2026-10-20 | 2027-04-18 |
| 101 | [Dragonfly turned on: it inspects, its exports reach nothing seen, and it loses a tunnel's traffic, 2026-10-25](measurements/dragonfly-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 102 | [Extended sequence numbers on the XGS 136's engine, both ways. Measured, 2026-10-20](measurements/esn-136-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 103 | [Extended sequence numbers arriving on the XGS 3300's engine. Measured, 2026-10-20](measurements/esn-3300-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 104 | [A first install reported as a driver that failed, and a reporter that no longer does, 2026-11-05](measurements/first-install-2026-11-05.md) | | | 2026-12-18 | 2027-06-16 |
| 105 | [pf's DSCP mark kept in hardware, measured on the XGS 3300 and the XGS 136, 2026-10-24](measurements/flow-dscp-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 106 | [pf's DSCP mark through an IPsec tunnel, measured on the XGS 3300 and the XGS 136, 2026-12-30](measurements/flow-dscp-tunnel-2026-12-30.md) | | | 2026-12-30 | 2027-06-28 |
| 107 | [pf's DSCP mark on IPv6, measured on the XGS 3300 and the XGS 136, 2026-10-24](measurements/flow-dscp6-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 108 | [The receive queue as the flow id: four netmap rings for Suricata on the XGS 136, 2026-11-11](measurements/flowid-136-2026-11-11.md) | | | 2026-11-11 | 2027-05-10 |
| 109 | [Two front ports: nothing crosses in the switch, and the host's rules decide, 2026-10-25](measurements/frontports-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 110 | [Hardware offloading switched off and on again, measured, 2026-12-27](measurements/gate-again-2026-12-27.md) | | | 2026-12-28 | 2027-06-26 |
| 111 | [The datapath's goodbye at unload, answered once it is said first, 2026-10-25](measurements/giu-goodbye-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 112 | [A connection dropped by a cut, handed back when its address leaves the list. Measured, 2026-11-17](measurements/hand-back-2026-11-17.md) | | | 2026-11-17 | 2027-05-16 |
| 113 | [The heartbeat with the fast path. Measured, 2026-10-22](measurements/heartbeat-2026-10-22.md) | | | 2026-12-26 | 2027-06-24 |
| 114 | [A host stopped on purpose on the XGS 136 and the XGS 3300: what its restart leaves, 2026-12-29](measurements/host-stop-2026-12-29.md) | | | 2026-12-29 | 2027-06-27 |
| 115 | [What the coprocessor counts of a connection, measured, 2026-10-19](measurements/hw-counters-2026-10-19.md) | | | 2026-10-19 | 2027-04-17 |
| 116 | [What the Intrusion Detection sees of a connection in hardware, measured - and the pages that say so, 2026-10-24](measurements/ids-note-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 117 | [Why the front ports' interface table is not confirmed, said by the driver, 2026-10-24](measurements/iftable-why-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 118 | [An image from the builder on the XGS 136: installed, updated, its configuration restored. 2026-10-21](measurements/image-136-2026-10-21.md) | | | 2026-10-21 | 2027-04-19 |
| 119 | [Where a connection sent to inspection goes, measured - and then the inspector made, 2026-10-23](measurements/inspect-2026-10-23.md) | | | 2026-12-26 | 2027-06-24 |
| 120 | [Many connections in the inspection at once, and the frames lost there, measured, 2026-12-27](measurements/inspect-table-2026-12-27.md) | | | 2026-12-30 | 2027-06-28 |
| 121 | [IPS on XGS 136 with Inspect, then hardware: 948 Mbit/s at 2 % CPU against 934 at 36 %, and TLS recognised in both modes, 2026-11-11](measurements/ips-speed-2026-11-11.md) | | | 2026-11-11 | 2027-05-10 |
| 122 | [Inspection threads per port: four netmap rings give Suricata four threads a port, and five times the inspected rate where one thread was the limit, 2026-11-15](measurements/ips-threads-2026-11-15.md) | | | 2026-11-15 | 2027-05-14 |
| 123 | [IPsec in both engines, XGS 3300 and XGS 136: no gap between directions, and twenty IKE handshakes in 0.28 s, 2026-11-11](measurements/ipsec-directions-2026-11-11.md) | | | 2026-11-11 | 2027-05-10 |
| 124 | [An offloaded association's state kept in step: the three commands measured, 2026-10-25](measurements/ipsec-step-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 125 | [IPsec over IPv6 on the XGS 136's engine, outside and inside. Measured, 2026-10-20](measurements/ipv6-136-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 126 | [IPv6 through the coprocessor, and the XGS 136's transmit queues, 2026-10-18](measurements/ipv6-and-queues-2026-10-18.md) | | | 2026-10-18 | 2027-04-16 |
| 127 | [Connections cut by their TLS fingerprint (JA4), measured, 2026-10-19](measurements/ja4-cut-2026-10-19.md) | | | 2026-10-19 | 2027-04-17 |
| 128 | [A destination behind a lagg on the XGS 136: refused, and in hardware now; and a port's connections taken back when its link goes, 2026-11-15](measurements/lag-136-2026-11-15.md) | | | 2026-11-15 | 2027-05-14 |
| 129 | [A lagg over the second XGS 3300's front ports: no unicast at first, both members carrying traffic in hardware after the change, 2026-11-15](measurements/lag-3300-2026-11-15.md) | | | 2026-11-15 | 2027-05-14 |
| 130 | [A lagg member lost on the second XGS 3300: connections in hardware sent into the dead port for up to half a minute, and taken back to the host now, 2026-11-15](measurements/lag-member-loss-3300-2026-11-15.md) | | | 2026-11-15 | 2027-05-14 |
| 131 | [An interface entry removed, on the XGS 136, 2026-10-24](measurements/lif-delete-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 132 | [A block list that cuts the connections already open, measured, 2026-10-19](measurements/lists-cut-2026-10-19.md) | | | 2026-10-19 | 2027-04-17 |
| 133 | [A ring left with a burst: the interrupt raised, the handler never run. Measured, 2026-10-21](measurements/lost-interrupt-2026-10-21.md) | | | 2026-10-21 | 2027-04-19 |
| 134 | [Live users: a user's logout takes their connections out of hardware, measured, 2026-10-23](measurements/luid-2026-10-23.md) | | | 2026-10-24 | 2027-04-22 |
| 135 | [The XGS 3300's own MACs counted on XGS: Ports, 2026-10-20](measurements/mac-counters-3300-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 136 | [The thousand-connection run's lost clients: the bench, not the appliance, 2026-10-27](measurements/many-connections-time-wait-2026-10-27.md) | | | 2026-10-27 | 2027-04-25 |
| 137 | [Six IPsec tunnels at once through the XGS 136, 2026-10-20](measurements/many-tunnels-136-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 138 | [Sixteen IPsec tunnels at once between the two XGS 3300s, 2026-10-20](measurements/many-tunnels-3300-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 139 | [A switch socket's speed and duplex set from the XGS 136's side, 2026-11-15](measurements/media-136-2026-11-15.md) | | | 2026-11-15 | 2027-05-14 |
| 140 | [A switch socket's speed and duplex set from the second XGS 3300's side, 2026-11-15](measurements/media-3300-2026-11-15.md) | | | 2026-11-15 | 2027-05-14 |
| 141 | [How the measurements are taken](measurements/methods.md) | | | 2026-10-21 | 2027-04-19 |
| 142 | [The XGS 3300's coprocessor reached over its management link. Measured, 2026-10-23](measurements/mgmt-link-2026-10-23.md) | | | 2026-10-23 | 2027-04-21 |
| 143 | [Copies for a packet capture, measured on the XGS 136 and both XGS 3300s, 2026-10-25](measurements/mirror-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 144 | [The MTU, from 576 to 9000, on the three-appliance bench](measurements/mtu-2026-10-17.md) | | | 2026-10-17 | 2027-04-15 |
| 145 | [The appliance's own traffic through a tunnel moved to a narrower path. Measured, 2026-10-21](measurements/narrow-path-2026-10-21.md) | | | 2026-10-21 | 2027-04-19 |
| 146 | [A translated connection and a frame longer than its port takes, measured, 2026-12-27](measurements/nat-long-2026-12-27.md) | | | 2026-12-27 | 2027-06-25 |
| 147 | [netmap on the XGS 136's own rings: four of them, and jumbo frames through Suricata, 2026-11-11](measurements/native-netmap-136-2026-11-11.md) | | | 2026-11-11 | 2027-05-10 |
| 148 | [A marker in each receive buffer, on the XGS 136 first, 2026-11-01](measurements/npuep-marker-2026-11-01.md) | | | 2026-11-01 | 2027-04-30 |
| 149 | [As many queues as the coprocessor is set up for: the XGS 107w's empty frames made on the XGS 136, 2026-11-01](measurements/npuep-queues-2026-11-01.md) | | | 2026-11-01 | 2027-04-30 |
| 150 | [A second look at a receive slot that cannot be a frame, on the XGS 136 first, 2026-10-31](measurements/npuep-second-look-2026-10-31.md) | | | 2026-10-31 | 2027-04-29 |
| 151 | [A third look at the XGS 107w's zero headers, on the XGS 136 first, 2026-10-31](measurements/npuep-third-look-2026-10-31.md) | | | 2026-10-31 | 2027-04-29 |
| 152 | [The XGS 136's host panics at the driver's unload, 2026-11-03](measurements/npuep-unload-panics-2026-11-03.md) | | | 2026-11-03 | 2027-05-02 |
| 153 | [The appliance's own traffic into an offloaded tunnel, in the association's lifetime, 2026-10-25](measurements/own-traffic-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 154 | [A panic's record on XGS 3300 and XGS 136: watchdog, VGA console and debugger script, 2026-11-05](measurements/panic-record-2026-11-05.md) | | | 2026-12-18 | 2027-06-16 |
| 155 | [The coprocessor's PCIe relaxed ordering and no-snoop, cleared by the driver, 2026-10-25](measurements/pcie-order-2026-10-25.md) | | | 2026-10-26 | 2027-04-24 |
| 156 | [pfsync to a peer: a UDP connection in hardware lost its state about a minute in, and keeps it now, 2026-11-15](measurements/pfsync-2026-11-15.md) | | | 2026-11-15 | 2027-05-14 |
| 157 | [pfsync to a peer: a TCP connection's numbers stood still at the make, and a peer taking over refused it; written for the peer now, 2026-11-15](measurements/pfsync-numbers-2026-11-15.md) | | | 2026-11-15 | 2027-05-14 |
| 158 | [Hardware Watchdog 1.0.2 and Kernel Follower 1.0.3, checked before their release, 2026-11-06](measurements/plugin-releases-2026-11-06.md) | | | 2026-11-06 | 2027-05-05 |
| 159 | [Power over Ethernet switched from XGS: Ports on the XGS 136. Measured, 2026-10-20](measurements/poe-136-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 160 | [Power over Ethernet with a device on each port of the XGS 136, measured, 2026-10-29](measurements/poe-136-2026-10-29.md) | | | 2026-10-29 | 2027-04-27 |
| 161 | [A tunnel brought up over a connection in the XGS 136's hardware. Measured, 2026-10-20](measurements/policy-guard-136-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 162 | [The network agent's polling mode: refused by all three, and not about the switch's bus, 2026-10-25](measurements/pollmode-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 163 | [An error only the switch sees, counted on XGS: Ports, 2026-10-20](measurements/port-errors-136-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 164 | [A port forward in hardware, measured, 2026-12-27](measurements/port-forward-2026-12-27.md) | | | 2026-12-28 | 2027-06-26 |
| 165 | [A port's rate, a connection's priority and the QoS commands, measured on the XGS 3300, 2026-10-24](measurements/port-qos-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 166 | [Captive Portal clients after a recovery in place, measured, 2026-12-28](measurements/portal-recovery-2026-12-28.md) | | | 2026-12-28 | 2027-06-26 |
| 167 | [Front ports that stay dark brought back by the appliance itself, and a reload that did not finish, XGS 136 and XGS 3300, 2026-12-30](measurements/ports-back-2026-12-30.md) | | | 2026-12-30 | 2027-06-28 |
| 168 | [Front ports that say their link state is real, on both families, 2026-10-31](measurements/ports-linkstate-2026-10-31.md) | | | 2026-10-31 | 2027-04-29 |
| 169 | [The front ports' own addresses on the XGS 136, measured, 2026-10-24](measurements/ports-own-addresses-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 170 | [PPPoE through the second XGS 3300: carried by the host at the gigabit link's rate, none of it in hardware, 2026-11-14](measurements/pppoe-3300-2026-11-14.md) | | | 2026-11-14 | 2027-05-13 |
| 171 | [The switch's queue scheduling: every frame from the coprocessor waits in queue 0, 2026-10-25](measurements/qsched-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 172 | [Eight receive-path and offload tries that gained nothing or met a limit, XGS 136 and XGS 3300, 2026-11-10 to 2026-11-11](measurements/receive-path-limits-2026-11-11.md) | | | 2026-11-11 | 2027-05-10 |
| 173 | [OPNsense's reload in a recovery in place, under a time limit of 300 s, the second XGS 3300, 2026-11-30](measurements/recover-reload-limit-3300-2026-11-30.md) | | | 2026-12-29 | 2027-06-27 |
| 174 | [Five recoveries in place on the XGS 3300: the Intrusion Detection's log, and a channel that was not open, 2026-12-28](measurements/recovery-3300-2026-12-28.md) | | | 2026-12-28 | 2027-06-26 |
| 175 | [The XGS 3300's fail-to-wire relay: read, and driven on its failure path, 2026-11-11](measurements/relay-3300-2026-11-11.md) | | | 2026-11-11 | 2027-05-10 |
| 176 | [The review before the next release, 2026-11-03](measurements/release-check-2026-11-03.md) | | | 2026-11-04 | 2027-05-03 |
| 177 | [The check of 0.2.0-alpha.6 before its release, 2026-12-29](measurements/release-check-2026-12-29.md) | | | 2026-12-30 | 2027-06-28 |
| 178 | [The check of 1.0.0-beta.1 before its release, 2026-12-31](measurements/release-check-2026-12-31.md) | | | 2026-12-31 | 2027-06-29 |
| 179 | [The check before 0.1.0-alpha.15.1, 2026-11-07](measurements/release-check-alpha15-1-2026-11-07.md) | | | 2026-11-07 | 2027-05-06 |
| 180 | [The check before 0.1.0-alpha.15.2, 2026-11-07](measurements/release-check-alpha15-2-2026-11-07.md) | | | 2026-11-07 | 2027-05-06 |
| 181 | [A reload of the module puts OPNsense's interfaces back, XGS 136, 2026-10-20](measurements/reload-136-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 182 | [The first wait after a give-back, 1,000 ms against 250 ms on the XGS 136: no clear difference, 2026-10-27](measurements/remake-wait-136-2026-10-27.md) | | | 2026-10-27 | 2027-04-25 |
| 183 | [Reviving at the end of a receive pass, on the XGS 136: no difference, 2026-10-27](measurements/revive-after-136-2026-10-27.md) | | | 2026-10-27 | 2027-04-25 |
| 184 | [A connection given back is revived every time on the XGS 136, measured, 2026-10-24](measurements/revive-hold-136-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 185 | [A connection a rule sends by a gateway, kept on that gateway in hardware. Measured, 2026-11-17](measurements/route-to-2026-11-17.md) | | | 2026-11-17 | 2027-05-16 |
| 186 | [A posted command stays in its slot, measured, 2026-10-19](measurements/rpc-bounds-2026-10-19.md) | | | 2026-10-19 | 2027-04-17 |
| 187 | [Spanning tree across the front ports, 2026-11-02](measurements/rstp-2026-11-02.md) | | | 2026-11-02 | 2027-05-01 |
| 188 | [The XGS 136's receive rings on the coprocessor's doorbells, 2026-10-20](measurements/rx-msix-136-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 189 | [An offloaded tunnel's counts, from the connections' statistics messages, 2026-10-25](measurements/sa-counts-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 190 | [IPsec associations on vendor version 23's coprocessor software: refused, then taken, 2026-10-25](measurements/sa23-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 191 | [A rule's tag kept out of hardware, router advertisements from listed senders only, a certificate import page and five more additions, each run as a save runs it, 2026-11-15](measurements/settings-batch-2026-11-15.md) | | | 2026-11-15 | 2027-05-14 |
| 192 | [The coprocessor's vendor version found by the drivers, 2026-10-25](measurements/sfos-versions-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 193 | [Fibre modules in the XGS 136's cages: a loop at 1 Gbit/s, and a BiDi module, 2026-12-08](measurements/sfp-fibre-136-2026-12-08.md) | | | 2026-12-22 | 2027-06-20 |
| 194 | [The Traffic Shaper and a connection in hardware, measured, 2026-10-20](measurements/shaper-3300-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 195 | [The plugins' signed releases, run on the first XGS 3300, 2026-11-07](measurements/signed-plugin-releases-2026-11-07.md) | | | 2026-11-07 | 2027-05-06 |
| 196 | [Signed releases, run on the first XGS 3300, 2026-11-07](measurements/signed-releases-2026-11-07.md) | | | 2026-11-07 | 2027-05-06 |
| 197 | [An hour of TLS through the XGS 136's IPsec engine, every byte checked, 2026-10-20](measurements/soak-ipsec-136-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 198 | [The XGS 126 and 136's status light, lit once the appliance is up, 2026-10-27](measurements/status-light-2026-10-27.md) | | | 2026-10-27 | 2027-04-25 |
| 199 | [Interfaces sharing a subnet: what it does, and a warning that names it, 2026-10-31](measurements/subnets-check-2026-10-31.md) | | | 2026-10-31 | 2027-04-29 |
| 200 | [The XGS 136's switch chip mirrors a port, limits a port and switches two ports, with no link changed, 2026-11-11](measurements/switch-136-2026-11-11.md) | | | 2026-11-11 | 2027-05-10 |
| 201 | [Inside the XGS 3300's switch chip: two front ports switched to each other, one mirrored and limited, and the network agent's VLAN and bridge deletes refused, 2026-11-10](measurements/switch-3300-2026-11-10.md) | | | 2026-11-10 | 2027-05-09 |
| 202 | [Inside the XGS 3300's switch chip: two ports bridged at 938 Mbit/s past the firewall, a VLAN in its table, an exact mirror, egress steps and one TCAM rule, 2026-11-11](measurements/switch-3300-2026-11-11.md) | | | 2026-11-11 | 2027-05-10 |
| 203 | [The switch read beside the coprocessor's own programs, 2026-12-29](measurements/switch-bus-2026-12-29.md) | | | 2026-12-29 | 2027-06-27 |
| 204 | [The switch's frame limit set by the network agent on the XGS 136, measured, 2026-10-24](measurements/switch-frame-limit-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 205 | [The switch's queues read and set at the same moment, 2026-12-29](measurements/switch-readers-2026-12-29.md) | | | 2026-12-29 | 2027-06-27 |
| 206 | [Switch weights on the second XGS 3300: the shares follow the table once port 0's pause is off, 2026-11-19](measurements/switch-weights-2026-11-19.md) | | | 2026-11-19 | 2027-05-18 |
| 207 | [TACACS+ as a server type of System: Access: Servers, through FreeBSD's own libtacplus: PAP, ASCII and CHAP answered, 2026-11-15](measurements/tacacs-2026-11-15.md) | | | 2026-11-15 | 2027-05-14 |
| 208 | [A connection taken out of hardware gives pf its last counts, measured, 2026-11-18](measurements/takeout-counts-2026-11-18.md) | | | 2026-11-18 | 2027-05-17 |
| 209 | [The TCP window of a connection in hardware, checked there. Measured, 2026-10-22](measurements/tcp-window-2026-10-22.md) | | | 2026-10-22 | 2027-04-20 |
| 210 | [The TCP window checked in hardware on IPv6 and on a translated connection, XGS 3300, 2026-10-27](measurements/tcp-window-v6-nat-2026-10-27.md) | | | 2026-11-03 | 2027-05-02 |
| 211 | [Tunnel connections in the XGS 136's flow table. Measured, 2026-10-20](measurements/tunflows-136-2026-10-20.md) | | | 2026-10-20 | 2027-04-18 |
| 212 | [The XGS 136 keeps the state of a UDP connection in hardware now, 2026-11-15](measurements/udp-state-136-2026-11-15.md) | | | 2026-11-15 | 2027-05-14 |
| 213 | [The ARMADA driver's unload: connections taken back while the channel is up, 2026-10-25](measurements/unload-780-2026-10-25.md) | | | 2026-10-25 | 2027-04-23 |
| 214 | [The driver stays loaded once a tunnel has been given its transform, XGS 136, 2026-11-28](measurements/unload-refusal-136-2026-11-28.md) | | | 2026-11-28 | 2027-05-27 |
| 215 | [The userland review's fixes, run on the lab appliances, 2026-11-06](measurements/userland-review-2026-11-06.md) | | | 2026-11-06 | 2027-05-05 |
| 216 | [A connection cut on the coprocessor itself, by its verdict. Measured, 2026-10-23](measurements/verdict-2026-10-23.md) | | | 2026-10-23 | 2027-04-21 |
| 217 | [VLAN connections in hardware, measured on the XGS 3300 and the XGS 136, 2026-10-24](measurements/vlan-2026-10-24.md) | | | 2026-10-24 | 2027-04-22 |
| 218 | [A vlan's whole MTU over a front port, on the XGS 136 and both XGS 3300s, 2026-11-06](measurements/vlan-mtu-2026-11-06.md) | | | 2026-11-06 | 2027-05-05 |
| 219 | [The hardware watchdog armed by install.sh. Tried, 2026-11-17](measurements/watchdog-install-2026-11-17.md) | | | 2026-11-17 | 2027-05-16 |
| 220 | [WireGuard on XGS 136 and XGS 3300: 855 to 901 Mbit/s on host CPUs, and UDP to its port carried in hardware across, 2026-11-11](measurements/wireguard-2026-11-11.md) | | | 2026-11-11 | 2027-05-10 |
| 221 | [Slow minutes on the XGS 136, looked for, 2026-10-19](measurements/xgs136-after-boot-2026-10-19.md) | | | 2026-10-20 | 2027-04-18 |
| 222 | [What the XGS 136's coprocessor says about the traffic it forwards, measured, 2026-10-19](measurements/xgs136-counts-2026-10-19.md) | | | 2026-10-19 | 2027-04-17 |
| 223 | [A connection given back by the XGS 136's fast path, and made again at once, measured, 2026-10-19](measurements/xgs136-giveback-2026-10-19.md) | | | 2026-10-19 | 2027-04-17 |
| 224 | [The XGS 136 forwarding by its coprocessor, measured, 2026-10-18](measurements/xgs136-hardware-2026-10-18.md) | | | 2026-10-18 | 2027-04-16 |
| 225 | [XGS 136 host with every coprocessor access timed: HTTP thirty times, six recoveries in place, 2026-11-04](measurements/xgs136-host-stops-2026-11-04.md) | | | 2026-11-04 | 2027-05-03 |
| 226 | [HTTP through the XGS 136 the datasheet's way - 512 KiB a response, a thousand connections, 2026-10-29](measurements/xgs136-http-2026-10-29.md) | | | 2026-10-29 | 2027-04-27 |
| 227 | [Two hours of TLS through the XGS 136, every byte checked, 2026-10-19](measurements/xgs136-soak-2026-10-19.md) | | | 2026-10-19 | 2027-04-17 |
| 228 | [A thousand connections at once through the XGS 3300, measured, 2026-10-19](measurements/xgs3300-many-2026-10-19.md) | | | 2026-10-20 | 2027-04-18 |
| 229 | [XGS 3300 - what has been measured on it](measurements/xgs3300.md) | | | 2026-10-17 | 2027-04-15 |
| 230 | [Work on killahop's XGS 87: its eMMC under FreeBSD, and IPsec in its coprocessor's engine](measurements/xgs87-killahop/README.md) | | | 2026-12-20 | 2027-06-18 |
| 231 | [Readings from killahop's XGS 87: the appliance, its counters, its updates and an IPsec test](measurements/xgs87-killahop/appliance.md) | | | 2026-12-20 | 2027-06-18 |
| 232 | [Readings from killahop's XGS 87: the eMMC under FreeBSD, from the fault to the install](measurements/xgs87-killahop/emmc.md) | | | 2026-12-20 | 2027-06-18 |
| 233 | [Readings from killahop's XGS 87: the eMMC's EXT_CSD, by Linux and by FreeBSD](measurements/xgs87-killahop/ext-csd.md) | | | 2026-12-20 | 2027-06-18 |
| | <a name="kind-findings"></a>**The findings, dated** &nbsp;<sub>`docs/findings/`</sub> | **75** | **365 days** | | |
| 234 | [AES-CBC with an HMAC runs at two thirds of GCM's rate](findings/a-block-cipher-at-two-thirds.md) | | | 2026-10-12 | 2027-10-12 |
| 235 | [AES-CBC with an HMAC on the ARMADA: the four hashes taken, both ways in hardware](findings/a-block-cipher-on-the-armada.md) | | | 2026-10-20 | 2027-10-20 |
| 236 | [Every command cost ten milliseconds on the ARMADA](findings/a-command-cost-ten-milliseconds-on-the-armada.md) | | | 2026-10-18 | 2027-10-18 |
| 237 | [A connection that collides with itself](findings/a-connection-that-collides-with-itself.md) | | | 2026-10-11 | 2027-10-11 |
| 238 | [A flow the host named, dropped by the ARMADA's fast path: the first action on this family](findings/a-flow-dropped-by-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 239 | [A frame was accelerated](findings/a-frame-was-accelerated.md) | | | 2026-10-11 | 2027-10-11 |
| 240 | [A give-back is answered at once](findings/a-give-back-is-answered-at-once.md) | | | 2026-10-11 | 2027-10-11 |
| 241 | [A hundred polls a second](findings/a-hundred-polls-a-second-on-the-armada.md) | | | 2026-10-17 | 2027-10-17 |
| 242 | [A packet is not a buffer](findings/a-packet-is-not-a-buffer.md) | | | 2026-10-11 | 2027-10-11 |
| 243 | [A ring that fills](findings/a-ring-that-fills.md) | | | 2026-10-12 | 2027-10-12 |
| 244 | [A sleeping thread held the RPC lock: the control channel's lock had to be sleepable](findings/a-sleeping-thread-held-the-rpc-lock.md) | | | 2026-10-14 | 2027-10-14 |
| 245 | [A slot holds both directions](findings/a-slot-holds-both-directions.md) | | | 2026-10-12 | 2027-10-12 |
| 246 | [A state that sees nothing runs out](findings/a-state-that-sees-nothing-runs-out.md) | | | 2026-10-11 | 2027-10-11 |
| 247 | [A takeout took nothing out on the ARMADA, and what came back stopped at pf](findings/a-takeout-took-nothing-out-on-the-armada.md) | | | 2026-10-18 | 2027-10-18 |
| 248 | [A visit is not a pass](findings/a-visit-is-not-a-pass.md) | | | 2026-10-12 | 2027-10-12 |
| 249 | [A replay window on the ARMADA: the engine's check, measured with a replayed frame](findings/a-window-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 250 | [A window wider than 256 ends the coprocessor's replay drops](findings/a-window-wider-than-256.md) | | | 2026-10-12 | 2027-10-12 |
| 251 | [Accelerating a flow breaks it, and it always has](findings/accelerating-a-flow-breaks-it.md) | | | 2026-10-11 | 2027-10-11 |
| 252 | [AMD's platform crypto engine breaks IPsec AES-GCM on the XGS 136 host](findings/amd-ccp-breaks-ipsec-gcm-on-the-xgs-136-host.md) | | | 2026-10-17 | 2027-10-17 |
| 253 | [Asking pf, and two ways of reaching it that do not work](findings/asking-pf.md) | | | 2026-10-11 | 2027-10-11 |
| 254 | [Both ends exist, and the counter means something smaller than it was read as](findings/both-ends-exist.md) | | | 2026-10-11 | 2027-10-11 |
| 255 | [What the hardware can do that was not known - the discoveries of 2026-10-22](findings/discoveries-2026-10-22.md) | | | 2026-12-20 | 2027-12-20 |
| 256 | [Under ESN, what arrives stays with the kernel](findings/esn-inbound-stays-with-the-kernel.md) | | | 2026-10-20 | 2027-10-20 |
| 257 | [ESP behind UDP on the ARMADA: NAT-T, both ways in hardware](findings/esp-behind-udp-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 258 | [The UDP header is the host's to write](findings/esp-behind-udp.md) | | | 2026-10-12 | 2027-10-12 |
| 259 | [Every next hop named an empty cage on the ARMADA, and the entries the flow maker needed](findings/every-next-hop-named-an-empty-cage-on-the-armada.md) | | | 2026-10-18 | 2027-10-18 |
| 260 | [Fragmentation before the envelope on the ARMADA, and a neighbour not yet resolved](findings/fragmentation-before-the-envelope-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 261 | [GCM-12 is the kernel's no, transport mode the vendor's](findings/gcm-12-and-transport-are-not-ours.md) | | | 2026-10-12 | 2027-10-12 |
| 262 | [Installed first, taken second](findings/installed-first-taken-second.md) | | | 2026-10-12 | 2027-10-12 |
| 263 | [IPv6 inside the tunnel, delivered](findings/ipv6-inside-the-tunnel.md) | | | 2026-10-20 | 2027-10-20 |
| 264 | [A connection made between polls](findings/made-between-polls.md) | | | 2026-10-11 | 2027-10-11 |
| 265 | [`LO_MFLOW_READ`: a claim withdrawn, and the instrument decoded two days later](findings/mflow-read-is-not-decoded.md) | | | 2026-10-11 | 2027-10-11 |
| 266 | [The NetAgent transaction is not serialised, and `npuep` already fixed it](findings/nwa-transaction-lock.md) | | | 2026-10-16 | 2027-10-16 |
| 267 | [One connection, two microflows: the table the coprocessor expects](findings/one-connection-two-microflows.md) | | | 2026-10-11 | 2027-10-11 |
| 268 | [One encryptor per association](findings/one-encryptor-per-association.md) | | | 2026-10-12 | 2027-10-12 |
| 269 | [One next hop for many flows on the ARMADA: the next-hop table is shared](findings/one-next-hop-for-many-flows-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 270 | [Half the connections kept one strict state](findings/one-state-strict.md) | | | 2026-10-11 | 2027-10-11 |
| 271 | [Reading the frame settled it, and the fault was in the request all along](findings/reading-the-frame-settled-it.md) | | | 2026-10-11 | 2027-10-11 |
| 272 | [The bridge cannot be asked, so the flow answers](findings/the-bridge-cannot-be-asked.md) | | | 2026-10-11 | 2027-10-11 |
| 273 | [The association belongs to an interface, and that was the whole refusal](findings/the-crypto-engine-is-fed.md) | | | 2026-10-11 | 2027-10-11 |
| 274 | [The crypto path completes, and the counter that said otherwise was never the one to read](findings/the-crypto-path-completes.md) | | | 2026-10-11 | 2027-10-11 |
| 275 | [The decrypted frame is dropped on the ARMADA: ~~the receive model is not the OCTEON TX's~~](findings/the-decrypted-frame-is-dropped-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 276 | [The driver accelerates a flow on the ARMADA: FLOW_CREATE_FP, and the microflow goes active](findings/the-driver-accelerates-a-flow-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 277 | [The eMMC of the XGS 87 and FreeBSD's bus test](findings/the-emmc-of-the-xgs-87-and-the-bus-test.md) | | | 2026-11-22 | 2027-11-22 |
| 278 | [The engine accepts the frame, and no completion path is armed](findings/the-engine-accepts-and-nothing-returns.md) | | | 2026-10-11 | 2027-10-11 |
| 279 | [The engine decrypts inbound ESP on the ARMADA: an accepted association, decrypting in hardware](findings/the-engine-decrypts-inbound-esp-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 280 | [The engine encrypts outbound ESP on the ARMADA: the transmit side, and the two doors to it](findings/the-engine-encrypts-outbound-esp-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 281 | [The engine hands up the decrypted frame on the ARMADA: the OCTEON TX's receive model after all](findings/the-engine-hands-up-the-decrypted-frame-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 282 | [The engine takes an association on the ARMADA: SA_ADD is accepted](findings/the-engine-takes-an-association-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 283 | [The entry first, then the gate, then the flow table: the ARMADA's chain, measured](findings/the-entry-then-the-gate-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 284 | [The flow carries the association](findings/the-flow-carries-the-association.md) | | | 2026-10-20 | 2027-10-20 |
| 285 | [The driver's flow table on the ARMADA begins: the candidates, and the vnet that killed the sweep](findings/the-flow-table-on-the-armada-begins.md) | | | 2026-10-14 | 2027-10-14 |
| 286 | [The frames arrive, and TCP will not have them](findings/the-frames-arrive.md) | | | 2026-10-11 | 2027-10-11 |
| 287 | [The handle is the index plus one](findings/the-handle-is-the-index-plus-one.md) | | | 2026-10-11 | 2027-10-11 |
| 288 | [The handlers were readable all along](findings/the-handlers-were-readable.md) | | | 2026-10-11 | 2027-10-11 |
| 289 | [The host answers through the tunnel on the ARMADA: the receive termination](findings/the-host-answers-through-the-tunnel-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 290 | [The kernel drives the coprocessor](findings/the-kernel-drives-the-coprocessor.md) | | | 2026-10-12 | 2027-10-12 |
| 291 | [The kernel offers an association on the ARMADA: the IPsec offload contract is wired](findings/the-kernel-offers-an-association-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 292 | [The MTU is the LIF's, and a frame is as many buffers as it needs](findings/the-mtu-is-the-lifs.md) | | | 2026-10-17 | 2027-10-17 |
| 293 | [The outbound half was programmed without its translation](findings/the-outbound-half-was-untranslated.md) | | | 2026-10-11 | 2027-10-11 |
| 294 | [The outer header can be IPv6](findings/the-outer-header-can-be-ipv6.md) | | | 2026-10-20 | 2027-10-20 |
| 295 | [The poll waited behind the receive thread](findings/the-poll-waited-behind-the-receive-thread-on-the-armada.md) | | | 2026-12-27 | 2027-12-27 |
| 296 | [The recovery stood in the driver's unload](findings/the-recovery-stood-in-the-unload-on-the-armada.md) | | | 2026-12-27 | 2027-12-27 |
| 297 | [The resolver asked lo0 for a neighbour: `looutput: af=35 unexpected`, once a second](findings/the-resolver-asked-lo0-for-a-neighbour.md) | | | 2026-10-14 | 2027-10-14 |
| 298 | [The revision barrier on the ARMADA: a ruleset reload discards every offloaded flow](findings/the-revision-barrier-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 299 | [The receive ring was the ceiling](findings/the-ring-was-the-ceiling.md) | | | 2026-10-11 | 2027-10-11 |
| 300 | [The second acknowledge: measured, and made unnecessary](findings/the-second-acknowledge.md) | | | 2026-10-11 | 2027-10-11 |
| 301 | [The sensors answer on the host's own bus, and the bus had been there all along](findings/the-sensors-answer-on-the-host-bus.md) | | | 2026-10-13 | 2027-10-13 |
| 302 | [A microflow is inert until its state says `MF_ACTIVE`](findings/the-state-is-the-gate.md) | | | 2026-10-11 | 2027-10-11 |
| 303 | [The sweep accelerates flows on its own on the ARMADA: flow.auto, a flow table, and a keepalive](findings/the-sweep-accelerates-on-its-own-on-the-armada.md) | | | 2026-10-14 | 2027-10-14 |
| 304 | [A flow table, a sweep, and the panic that came with them](findings/the-sweep-and-the-panic.md) | | | 2026-10-11 | 2027-10-11 |
| 305 | [The switch dropped IPv6's neighbour solicitations on the ARMADA](findings/the-switch-drops-multicast-on-the-armada.md) | | | 2026-10-18 | 2027-10-18 |
| 306 | [The encrypted frames are not lost, and the trigger cannot keep up](findings/the-trigger-is-capture-limited.md) | | | 2026-10-11 | 2027-10-11 |
| 307 | [The way back keeps up](findings/the-way-back-keeps-up.md) | | | 2026-10-12 | 2027-10-12 |
| 308 | [Address translation lives in the connection, not the microflow](findings/translation-is-in-the-connection.md) | | | 2026-10-11 | 2027-10-11 |
| | <a name="kind-images"></a>**Images** &nbsp;<sub>`docs/images/`</sub> | **1** | **90 days** | | |
| 309 | [Images](images/README.md) | | | 2026-10-19 | 2027-01-17 |
