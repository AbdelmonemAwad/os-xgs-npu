<!-- reviewed: 2027-01-02 -->
# ARMADA - Marvell CN913x

    PCI id     11ab:7080
    driver     npuep  (contrib/npuep)
    platforms  xgsdt1, xgsdt2-116, xgsdt2-126136, xgsdt2-138
    hardware   Sophos XGS 136, assembly AMDA0201, 14 ports - ON THE BENCH
    state      all fourteen front ports carry traffic, connections forwarded in hardware -
               ~~96%~~ ~~91%~~ ~~92%~~ ~~93%~~ ~~96%~~ ~~97%~~ ~~96%~~ **95.5%** by the table below (with one decimal since 2026-12-21; re-weighed 2026-10-22, after the discoveries, and up the same evening once the TCP window was checked in hardware, on 2026-10-23 with the heartbeat, on 2026-10-25 once the discoveries were all measured, on 2026-10-29 once HTTP was measured the datasheet's way, and down on 2026-12-20 once what was measured and found since was carried into it)

This is the family the project started on ~~and the only one where the datapath works. Everything in
the top-level README's "What works" section is this family~~ - the OCTEON TX family's XGS 3300 has all
its front ports as interfaces too, traffic on those with a cable, and flow and IPsec offload
([octeon-tx.md](octeon-tx.md)); what works on each is in [what-works.md](../guide/what-works.md) and
[parity.md](parity.md) (corrected 2026-12-23) - and the protocol documents describe it:

- [../facility-protocol.md](../npuep/facility-protocol.md) - the facility framework and the handshake
- [../giu.md](../npuep/giu.md) - the GIU datapath, which is what carries packets
- [../mvmgmt.md](../npuep/mvmgmt.md) - the management netdev
- [../netagent.md](../npuep/netagent.md) - the network agent and the switch
- [../rpc.md](../npuep/rpc.md) - the RPC facility
- [../npu-bring-up.md](../npuep/npu-bring-up.md) - what has to happen, in order

## Where this stands

First weighed on 2026-10-17, in the same form as [the XGS 3300's table](octeon-tx-reference.md#where-this-stands):
each row says what it covers, the percentage is a judgement, and the column beside it names what
holds the remainder.

| | component | done | weight | still missing | what holds it |
|---|---|---|---|---|---|
| 1 | the receive rate - one stream 773 Mbit/s in and 934 out with the 1 ms poll ([415](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/415)), 976 and 989 at MTU 9,000; a thousand connections at once through the box at MTU 1,500, the link full, in hardware ([measured](../measurements/xgs136-hardware-2026-10-18.md#a-thousand-connections-at-once), 2026-10-18); HTTP the datasheet's way - 512 KiB a response, a thousand connections - the link full, all in hardware with the connections kept open ([measured](../measurements/xgs136-http-2026-10-29.md), 2026-10-29) | ~~95%~~ 100% | 20 | ~~1.00~~ - | ~~nothing yet measured the way the datasheet measures - many connections through the box at MTU 1,500~~ ~~the datasheet's own method - many HTTP connections - not taken~~ taken 2026-10-29 |
| 2 | network interfaces - fourteen, assigned by the first boot itself (measured 2026-10-17: LAN bridge 192.168.1.1, WAN on Port1); IPv6 neighbours found on a routed port since 2026-10-18 ([455](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/455)) | ~~95%~~ 100% | 12 | ~~0.60~~ - | ~~the bridge is not rebuilt after a reload of the module - three `configctl` calls by hand~~ `reload.sh` puts the bridge, its members, every address and the management link back since 2026-10-20 ([measured](../measurements/reload-136-2026-10-20.md)); ~~one reload in sixteen stopped the host ([603](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/603))~~ a reload while the engine held the tunnel's encrypting association, ~~found and fixed the same evening~~ fixed the same evening for the associations the kernel deinstalls ([measured](../measurements/reload-136-2026-10-20.md#why-one-reload-stopped-the-host-and-the-fix)); a reload with a tunnel up stopped the host again on 2026-11-28 ([1230](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1230)), and since then the module stays loaded once an outbound association has been given its transform, and `reload.sh` refuses ([measured](../measurements/unload-refusal-136-2026-11-28.md)) - that stop, its kept dump not read yet, is weighed in row 7 since 2026-12-20, so this row's 100% is the interfaces' own |
| 3 | all fourteen front ports - bound, addressed, presented; F1 with a ~~1000BASE-SX~~ copper module, an SFP-GE-T, since 2026-10-19 (read from the coprocessor's own log; ~~the host still calls it fibre~~ its port reports `1000baseT`, read from the module, since [#533](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/533) - [measured](../measurements/cage-medium-2026-10-19.md)), two streams of 2 GB through it counted to the frame ([measured](../measurements/xgs136-counts-2026-10-19.md#how-it-was-measured)) | ~~90%~~ 95% | 8 | ~~0.80~~ 0.40 | ~~the two SFP cages, F1 and F2, have never had a module in them~~ ~~F2 has never had a module in it~~ F2 holds a module too, an SFP-GE-T, with nothing on its other end yet (2026-12-08, on an owner's XGS 136: F1 and F2 joined to each other by fibre, linked at 1 Gbit/s, traffic both ways with no frame lost - [measured](../measurements/sfp-fibre-136-2026-12-08.md)) |
| 4 | receive service - the rings polled every millisecond, 1,024 frames a pass | ~~90%~~ ~~95%~~ 100% | 6 | ~~0.60~~ ~~0.30~~ 0 | ~~receive is polled, not driven by the coprocessor's interrupts~~ the coprocessor's doorbells drive it since 2026-10-20 - 948 Mbit/s into the host with the poll at 10 ms, where the poll alone gave 270 ([measured](../measurements/rx-msix-136-2026-10-20.md)); ~~a loader tunable, off by default until a soak runs with it on~~ on by default since [an hour with it on](../measurements/rx-msix-136-2026-10-20.md#an-hour-with-the-doorbells-on) |
| 5 | performance - the gigabit link full from MTU 1,000 (908 to 961 clear, IPsec 2 to 8% below); HTTP the datasheet's way, the link full ([measured](../measurements/xgs136-http-2026-10-29.md), 2026-10-29) | 80% | 7 | 1.40 | the 2.5G labels 11 and 12 not measured at 2.5G; ~~the datasheet's way not taken~~ taken 2026-10-29 - and with a new connection for each response ~~three quarters of the frames still cross the host~~ three quarters of the frames crossed the host ([885](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/885)); **2026-12-20**: a busy new connection is made between sweeps since 0.2.0-alpha.2 ([1248](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1248)), and in that pull request's runs of 2026-12-01 the host took 62,179 to 171,800 frames in ten seconds against 614,062 to 693,591 with it off, its CPUs at most 24.7 % busy against 56.8 to 67.5 % - not on a measurement page with its photographs yet, so the row does not move for it; and every frame that crosses the host is copied once each way ([parity](parity.md)), which the XGS 3300's row 5 weighs and this row had not named |
| 6 | persistence - boot hook, a kernel stamp that is enforced, the kernel followed through 26.7 to ~~26.7.7~~ ~~26.7.8~~ ~~26.7.9~~ ~~26.7.10~~ 26.7.11 ([measured](#building-and-running-it) on ~~2026-10-30~~ ~~2026-11-16~~ ~~2026-11-30~~ 2026-12-08) with nothing done by hand, the switch's jumbo mode, IPsec offload and the temperature at every boot | ~~100%~~ **95%** | 5 | ~~-~~ **0.25** | **2026-12-20, down**: the fall-back to `kernel.old` after a sudden restart, which 0.2.0-alpha.3 brought, was tried on the second XGS 3300 alone, not on this board (CHANGELOG, 0.2.0-alpha.3) |
| 7 | resilience - two hours of TLS through the box with the flow maker on, 795 GiB and not a byte changed ([measured](../measurements/xgs136-soak-2026-10-19.md)); a connection the fast path gives back no longer loops ([measured](../measurements/xgs136-giveback-2026-10-19.md)); the coprocessor taken up again in place six times with the host living all six, and thirty runs of HTTP with a new connection each response, the host living all thirty ([measured](../measurements/xgs136-host-stops-2026-11-04.md), 2026-11-04) | ~~50%~~ ~~80%~~ ~~85%~~ ~~95%~~ ~~100%~~ **75%** | 4 | ~~2.00~~ ~~0.80~~ ~~0.60~~ ~~0.20~~ ~~-~~ **1.00** | ~~no long soak under load on this board yet~~ ~~a stream at a third of its speed for minutes after some boots ([531](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/531))~~ those slow minutes were the bench PC's, not the 136's ([measured](../measurements/xgs136-after-boot-2026-10-19.md#the-runs-that-settle-it-2026-10-20)); ~~no soak through the IPsec engine yet~~ an hour of TLS through the tunnel, 378 GiB and not a byte changed, 303 million frames decrypted on the engine and none bad ([measured](../measurements/soak-ipsec-136-2026-10-20.md)) - ~~an hour, where the clear-text soak ran two~~ and two hours the same evening, 756 GiB and not a byte changed, 605 million frames decrypted on the engine and none bad ([measured](../measurements/soak-ipsec-136-2026-10-20.md#two-hours-the-same-evening)); **2026-12-20, down**: the 100% weighed the soaks alone, and what has stopped this host since was not counted - a stop after a recovery in place ([988](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/988)) and one under 1,024 HTTP connections ([1005](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1005)), neither seen again in the runs of 2026-11-04; a panic at a reload with a tunnel up ([1230](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1230)), its kept dump not read yet - since then the module stays loaded once a tunnel's association has its transform, so with offloaded IPsec a recovery restarts the appliance instead of taking the coprocessor up in place ([its page](../measurements/unload-refusal-136-2026-11-28.md)); and two panics under the connection soak on 2026-12-07, fixed, an hour of it with no panic after ([1289](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1289)) |
| 8 | protocol and hardware understanding | ~~95%~~ ~~90%~~ 93% | 15 | ~~0.75~~ ~~1.50~~ 1.05 | **2026-10-25: every one of the discoveries measured on this board** ([680](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/680) closed); not yet understood: an XGS 107's frames tagged for no port ([748](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/748)) - closed by its owner on 2026-12-03, the 107 passing traffic normally since 0.2.0-alpha.1.3, and its owner's readings of 2026-12-15 showed connections in hardware, a gigabit each way with its processor about 2 % busy; why its frames were tagged for no port was not found, so it stays here (2026-12-20), and flow offload over vendor version 23 on this family, which no board here runs. **re-weighed 2026-10-22**: a sweep of the vendor's sources and the coprocessor's own log found capabilities this project had not understood - [the discoveries](../findings/discoveries-2026-10-22.md); [383](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/383) - another board of this family whose facility table never appears |
| 9 | the control plane | 100% | 10 | - | |
| 10 | the outbound datapath - on all four transmit queues since 2026-10-18, measured with every queue in use ([ipv6-and-queues-2026-10-18](../measurements/ipv6-and-queues-2026-10-18.md#the-xgs-136s-four-transmit-queues)) | 100% | 10 | - | |
| 11 | the rest of the appliance - the coprocessor's temperature in OPNsense's sensor list, ~~fan and PHY readings over the management link~~ the PHYs' temperatures over the management link and its one fan's speed from the host's own Super I/O, the NCT6779D, by os-fanctl - superio(4) loaded at every boot since 2026-10-28 ([865](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/865)) (corrected 2026-12-20: the fan is the host's, not read over the link), PoE ~~read~~ read and switched from XGS: Ports ([measured](../measurements/poe-136-2026-10-20.md)), the port identify light (seen working), the status light lit once the appliance is up ([measured](../measurements/status-light-2026-10-27.md)), and the reset button's flag read at every boot ([855](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/855)) | ~~80%~~ ~~85%~~ **80%** | 6 | ~~1.20~~ ~~0.90~~ **1.20** | the SFP cages' diagnostics, ~~unread without a module~~ ~~not read - both cages hold modules since 2026-10-19~~ read by the Transceivers page since 2026-10-19: the two SFP-GE-T modules carry none (their byte 92 is 0), so a module that does is still to be seen here; **2026-12-20, down**: the fan is read and not driven - its response and its floor not measured, as [parity](parity.md) says - which the row had not counted |
| 12 | flow offload - ~~the driver's sweep put 11 connections in hardware over 2 next-hop entries~~ (every next hop named an empty cage until 2026-10-18, so none delivered - [the finding](../findings/every-next-hop-named-an-empty-cage-on-the-armada.md)); since 2026-10-18 the table is the size the board states, 1,500,000 (capped since 2026-11-30 at 1,195,441 by the host's 8 GB, once the entry grew to 444 bytes - [1250](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1250); added 2026-12-23), its commands answered in 138 microseconds instead of ten milliseconds ([456](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/456)), IPv6 connections are made too, the flow maker opens the ports' entries itself, a connection given back is revived in place, and delivery is measured: 941 and 914 Mbit/s in hardware with the host's CPUs at 0.3 to 4 %, translated LAN to WAN as well ([measured](../measurements/xgs136-hardware-2026-10-18.md)); since 2026-10-19 what the coprocessor forwards is counted in pf and on the interfaces, to the packet ([measured](../measurements/xgs136-counts-2026-10-19.md#the-reader-measured)) | ~~85%~~ ~~92%~~ ~~95%~~ ~~97%~~ ~~98%~~ ~~100%~~ ~~95%~~ ~~98%~~ **95%** | 10 | ~~1.50~~ ~~0.80~~ ~~0.50~~ ~~0.30~~ ~~0.20~~ ~~-~~ ~~0.50~~ ~~0.20~~ **0.50** | ~~**since 2026-10-22: a connection in hardware has its TCP window checked neither by pf, which marks its state sloppy, nor by the coprocessor, which could - [the TCP window, in hardware](../findings/discoveries-2026-10-22.md#the-tcp-window-in-hardware), [679](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/679)**~~ the coprocessor checks it since the same evening, filled from pf's own numbers, and a take-back gives pf the fast path's numbers back ([measured](../measurements/tcp-window-2026-10-22.md)); still not checked: ~~a FIN or RST, which the fast path hands to the host, and~~ a connection after the fast path gave it back, which row 14 named too and is weighed here alone (2026-12-20); ~~IPv6 flows built, not yet measured through the box~~ IPv6 in hardware measured too ([IPv6](../measurements/xgs136-hardware-2026-10-18.md#ipv6)); ~~flow writes each waited for~~ flow writes posted on the high-priority ring since 2026-10-18 - and the 95% did not know that a takeout took nothing out and a connection handed back stopped at pf until then ([the finding](../findings/a-takeout-took-nothing-out-on-the-armada.md)); ~~tunnel connections not in the table~~ tunnel connections in the table since 2026-10-20, their encrypting direction forwarded and encrypted by the fast path, set in XGS: Settings ([measured](../measurements/tunflows-136-2026-10-20.md)); **2026-12-20, down**: a FIN or RST held until pf has the fast path's numbers since 2026-10-24, and a blind reset refused ([measured](../measurements/closing-check-2026-10-24.md)), on IPv6 and on a translated connection too ([measured](../measurements/tcp-window-v6-nat-2026-10-27.md)) - but such a reset, refused, still takes the connection out of hardware, and a revived connection's check, in a side table, failed its soak on this board ([679](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/679)), and since 2026-12-28 is done another way, by the numbers the fast path moves on ([how](../measurements/closing-check-2026-10-24.md#a-connection-given-back-and-revived), not yet measured); and four things the row had not counted: a connection a gateway rule sends ([1182](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1182)) and what the Traffic Shaper or the Captive Portal names, each written into this driver and not measured on it ([parity](parity.md)); part of a stream from the far side crossing the host when the fast path's rule for a retransmission hands it back ([limitations](../guide/limitations.md)); and a take-out with no reclaim answered leaving its tail in the slot for the next connection's counts ([1234](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1234)) |
| 13 | IPsec offload - AES-GCM and CBC with HMAC both ways in hardware, NAT-T, fragmentation before the envelope, replay windows to 4,096, every decrypted frame terminated; on by its setting since [418](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/418) | ~~85%~~ ~~95%~~ 100% | 10 | ~~1.50~~ ~~0.50~~ - | ~~IPv6, outside and inside, not yet taken on this board~~ IPv6 outside and inside, and extended sequence numbers both ways, taken on 2026-10-20 ([IPv6](../measurements/ipv6-136-2026-10-20.md), [ESN](../measurements/esn-136-2026-10-20.md)); ~~many tunnels not measured - tried on 2026-10-20, the lab's extra children were refused at the 3300's end ([the run](../measurements/many-tunnels-3300-2026-10-20.md#what-it-does-not-mean))~~ six tunnels at once the same evening, 6 of 6, 12 associations on the engine, 915 Mbit/s together ([measured](../measurements/many-tunnels-136-2026-10-20.md)) |
| 14 | what the vendor's firmware does with this hardware and this project does not yet - **found 2026-10-22**: the TCP window checked in hardware, inspection that hands a connection back to hardware, live users, ~~the fast path's heartbeat~~. The XGS 3300's deep packet inspection engine is not on this family, the transmit rate limit per port is in its firmware but switched off there, and its fast path drops the heartbeat message unanswered (measured 2026-10-22) | ~~0%~~ ~~15%~~ ~~20%~~ ~~35%~~ 100% | 6 | ~~6.00~~ ~~5.10~~ ~~4.80~~ ~~3.90~~ - | **2026-10-25**: the last two done on this board too - inspection that hands a connection back to hardware ([measured](../measurements/inspect-2026-10-23.md)) and live users ([measured](../measurements/luid-2026-10-23.md), the Captive Portal's [since 2026-10-24](../measurements/cp-hardware-2026-10-24.md)). [The discoveries](../findings/discoveries-2026-10-22.md) - worked on one at a time; the TCP window in hardware since 2026-10-22, not yet after a give-back ([measured](../measurements/tcp-window-2026-10-22.md)), weighed in row 12 (2026-12-20); ~~the heartbeat measured absent from this fast path, so the row has three left~~ the heartbeat since 2026-10-23, its answer the beat taken off the host's queue, a stopped fast path seen in 30 seconds ([measured](../measurements/heartbeat-2026-10-22.md#the-answer-on-this-family-the-beat-taken)) |

Weights sum to 129. ~~**Weighted: 91%** - re-weighed 2026-10-18 with row 12 at 92% (it was 85% on a delivery that was not happening): the remainder is 10.65 of 123, which is still 91%.~~ ~~**Weighted: 92%** - row 12 at 95% once IPv6 was measured through the box the same evening: the remainder is 10.35 of 123.~~ ~~**Weighted: 92%** - row 12 at 97% once the flow writes were posted and a takeout took a connection out, later the same evening: the remainder is 10.15 of 123.~~ ~~**Weighted: 92%** - re-weighed 2026-10-19 with row 3 at 95%, F1 carrying a module and measured, and row 12 at 98%, its counts reaching pf and the interfaces: the remainder is 9.65 of 123.~~ ~~**Weighted: 93%** - re-weighed 2026-10-20 with row 7 at 80%, once the integrity soak was run on this board: the remainder is 8.45 of 123.~~ ~~**Weighted: 94%** - re-weighed 2026-10-20 again, with row 12 at 100% once tunnel connections were in the table and row 13 at 95% once IPv6 and extended sequence numbers were taken:~~ ~~the remainder is 7.25 of 123.~~ ~~the remainder is 7.05 of 123 since row 7 went to 85% the same day, when the slow minutes of 531 were found to be the bench PC's - still 94%.~~ ~~**Weighted: 95%**~~ ~~- row 7 at 95% the same day, once an hour of TLS crossed the IPsec engine without a byte changed:~~ ~~the remainder is 6.65 of 123.~~ ~~the remainder is 6.45 of 123 since row 7 went to 100% the same evening, once the soak through the engine ran two hours - still 95%.~~ ~~The remainder is 5.85 of 123 since row 2 went to 100% too, once the reload that stopped the host was found and fixed - still 95%.~~ ~~The remainder is 5.85 of 123 since row 2 went to 100% too, once the reload that stopped the host was found and fixed, and 5.55 since row 4 went to 95% once the coprocessor's doorbells drove the receive - still 95%.~~ ~~**Weighted: 96%**~~ ~~- row 13 at 100% the same evening, once six tunnels ran at once through the engine:~~ ~~the remainder is 5.05 of 123.~~ ~~the remainder is 5.05 of 123, and 4.75 since row 4 went to 100% once an hour of TLS crossed the host on the doorbells and they became the default - still 96%.~~ ~~**Weighted: 91%**~~ ~~- **re-weighed down on purpose on 2026-10-22** after the discoveries: row 8 at 90%, row 12 at 95% and a new row 14 at 0%, the remainder 12.00 of 129.~~ ~~**Weighted: 92%**~~ ~~- row 12 at 98% and row 14 at 15% the same evening, once the first of them, the TCP window, was checked in hardware: the remainder 10.80 of 129.~~ ~~**Weighted: 93%**~~ ~~- row 14 at 35% on 2026-10-23, once the heartbeat answered on this family by the beat taken: the remainder 9.60 of 129.~~ ~~**Weighted: 96%**~~ ~~- row 14 at 100% and row 8 at 93% on 2026-10-25, once the discoveries were all measured: the remainder 5.25 of 129.~~ ~~**Weighted: 96%**~~ ~~- row 11 at 85% on 2026-10-27, once the status light was lit at the end of the boot and the reset button's flag read: the remainder 4.95 of 129. **Weighted: 97%** - row 1 at 100% on 2026-10-29, once HTTP was measured the datasheet's way: the remainder 3.95 of 129.~~ **Weighted: ~~96%~~ 95.5%** - re-weighed down on 2026-12-20, once what was measured, fixed and found since 2026-10-29 was carried into the table: rows 6, 7, 11 and 12 down, and rows 2, 5, 8 and 14 kept with what holds them named again; the remainder 5.80 of 129, written 96% that day and with one decimal since 2026-12-21, as every page that states it. The values before it on this line are struck the same day, some of them having been left standing. Not weighed in this table: the pages, which the XGS 3300's row 14 weighs - on this board the switch's own port counters were taken off XGS: Ports on 2026-10-20, reading them having made the network agent report linked ports down ([639](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/639)).

> **Why this figure went down on 2026-10-22 - and why that is good news.** A sweep of the vendor's own sources, its board package and the coprocessor's own log found capabilities of this hardware that this project had not known about: the TCP window checked in hardware, inspection that hands a connection back to hardware, live users, and a heartbeat with the fast path - and on the XGS 3300 also a deep packet inspection engine on the coprocessor and a transmit rate limit for each front port. It also showed that a connection in hardware has its TCP window checked nowhere today. These discoveries matter a great deal, so the table now counts them instead of leaving them out: row 8 (understanding) at 90%, row 12 (flow offload) at 95%, and a new row 14 at 0% for what the vendor's firmware does with this hardware and this project does not do yet. They will be worked on one at a time and arrive as updates; every one of them, with its evidence, is on [the discoveries page](../findings/discoveries-2026-10-22.md). **The first arrived the same evening:** the coprocessor checks the TCP window of a connection it holds, and a take-back gives pf its numbers back - row 12 at 98% and row 14 up for it ([measured](../measurements/tcp-window-2026-10-22.md)). **The second, the heartbeat, is not on this family:** its fast path reads the message and drops it, unanswered - row 14 at 20% for the three left, the remainder 10.50 of 129, still 92% ([measured](../measurements/heartbeat-2026-10-22.md)). **It is, the next day:** the answer here is the beat taken off the host's queue by the fast path's own process - row 14 at 35%, the remainder 9.60 of 129, **93%** ([measured](../measurements/heartbeat-2026-10-22.md#the-answer-on-this-family-the-beat-taken)). **The same day:** a connection a cut names, dropped on the coprocessor itself by its verdict (discovery 3) - a UDP flood cut sent the host 36 frames in ten seconds against 280,202 - which row 14 never weighed, so no figure moves for it ([measured](../measurements/verdict-2026-10-23.md)). **2026-10-24:** pf's DSCP mark kept on a connection in hardware (discovery 8) - a normalization rule's EF arrived as 0xb8, where a connection in hardware had left as 0x0 - which row 14 never weighed either ([measured](../measurements/flow-dscp-2026-10-24.md#on-the-xgs-136)). **The same day:** a connection its LAN bridge carries made a bridged flow in hardware (discovery 9), where the host's bridge had carried every frame of it - which row 14 never weighed either ([measured](../measurements/bridged-2026-10-24.md#on-the-xgs-136)). **The same day:** a connection routed by a VLAN subinterface made in hardware (discovery 10), the coprocessor writing its tag - where every VLAN's frames had crossed the host, its processors 32 to 39 % busy against 0.9 to 1.7 % - which row 14 never weighed either ([measured](../measurements/vlan-2026-10-24.md#on-the-xgs-136)). **2026-10-25, every discovery measured** ([680](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/680) closed): inspection then hardware and live users, the two row 14 still had, are done on this board too - row 14 at 100%, row 8 at 93%, the remainder 5.25 of 129, **96%**.

**Outside the weights** (2026-12-21). What this hardware or its firmware does not do is left out of the
table above - counted in no row, neither as done nor as missing - and listed here with what shows it:

| | out of reach | why | what shows it |
|---|---|---|---|
| 1 | an IPv6 connection pf translates (NAT66), in hardware | the connection block the fast path takes carries IPv4 addresses for a translation: made in hardware on a test build, such a connection stalled TCP, so the driver refuses it and the host carries it | [receive-path-limits-2026-11-11, case 7](../measurements/receive-path-limits-2026-11-11.md#7-icmpv6-through-the-flow-maker-works-nat66-in-hardware-stalls-tcp-so-the-refusal-stays) |
| 2 | the XGS 3300's deep packet inspection engine (row 14) | it is not on this family's coprocessor | [the discoveries](../findings/discoveries-2026-10-22.md#dragonfly-deep-packet-inspection-and-threat-detection) |
| 3 | a transmit rate limit for each front port (row 14) | this family's coprocessor log says the feature is off ("softnic port not found") | [the discoveries](../findings/discoveries-2026-10-22.md#a-transmit-rate-limit-for-each-front-port) |



## What is specific to this family

The facility table sits at a **fixed offset** in the window and is guarded by a cookie -
`0xAFACAFAC` for the facility itself, `0xD0FAC10D` for the barmap - and its facility records are
`{bar, type, offset, size}`. Target-to-host doorbells are **MSI-X vectors**, which `npuep` allocates.

A fifth facility, **GIU**, exists here and is what carries the front ports. It does not exist on
OCTEON at all, and its absence there is the clearest single sign that these are different protocols
rather than one protocol with two PCI ids.

GIU also has **four functions for an inspector**, which the coprocessor's startup script sets up
whether the host makes them or not (`giu-1` to `giu-4`). Each is backed by memory inside the PF's own
windows at an offset the host writes before its management rings are ready; its configuration is in
its second window, it answers once asked to reset, and every command it is sent names it as a function
- client type and number - or nothing answers. The host makes the first since 2026-10-23, when asked
to, for Suricata on `oxips0`: [inspection, then hardware](../measurements/inspect-2026-10-23.md#then-made-on-the-xgs-136).

The reset polarity is a per-board table rather than a constant, so the module reads the assembly
number out of the bridge's EEPROM and looks it up. Values are carried for AMDA0200, AMDA0201,
AMDA0202-0205, AMDA0208 and AMDA0224. **Only AMDA0201 has been tested on real hardware.**

## What is held here, and what it allows

| material | detail |
|---|---|
| hardware | **XGS 136 on the bench**, assembly AMDA0201 |
| coprocessor rootfs | complete, including `NPU-BSP-slot1/rootfs/` |
| fast path | `usfp` for this family, 1.9 MB, with symbols |
| firmware | U-Boot for all four ARMADA platforms, from BSP 21.0.0.169 and 22.0.2.546 |
| source | the Sophos GPL release, 794 files, including the `pcie_ep_armada` patches |
| launcher | `armada_target_setup_usfp.sh`, selected by `DP_DT1/DT2_STARTUP_SCRIPT` |

This is the family with the most complete material and the only one whose ports all carry traffic.

## Building and running it

`npuep` is not in the plugin's package, for the same reason `octep` is not: an out-of-tree module has
to be compiled against the headers of the kernel that is actually running, and OPNsense ships no kernel
sources. Since 0.2.0-alpha.3 it is first taken from the signed library of prebuilt modules, built on
GitHub for every kernel of 26.7, when that checks ([CONTRIBUTING.md](../../CONTRIBUTING.md)).
Otherwise it is built on the appliance. `install/install.sh` lays the sources down in
`/usr/local/share/os-xgs-npu/npuep` and builds through `install/kernel-follow.sh` - the same
follower that rebuilds the OCTEON TX module after every kernel update, which since 2026-10-13
follows whichever of the two modules is installed - and `07-npuep` loads it at boot, after
reading the kernel stamp beside it and refusing a module built for another kernel (the previous
module is kept as `npuep.ko.prev` for the kernel it was built for). Before that date the follower
answered every tick on this appliance with "the driver is not installed on this machine", the
upgrade and stop hooks were gated on the OCTEON TX's PCI identity alone, and the boot hook read
no stamp: a kernel update here would have loaded the old module unchecked.

Measured on 2026-10-13, on the XGS 136, with the update run from the GUI: OPNsense
26.7 to 26.7.7 brought the kernel from 15.1-RELEASE-p1 to p4. The reboot's stop hook ran the
follower; it read p4 from `/boot/kernel/kernel`, fetched that commit's sources, built the module
from the laid-down tree, kept the p1 module as `npuep.ko.prev` with its stamp, installed the p4
one and cleared the fall-back - 2 min 59 s in all - and the host came up on p4 with the module
loaded, all fourteen ports present and the WAN lease back, nothing done by hand.

Measured again on 2026-10-30, on the XGS 136: the update from OPNsense 26.7.7 to 26.7.8 brought the kernel
from p4 (n284159) to p6 (n284176). The follower built the module from ~~the staged set~~ the kernel
the update had put in `/boot/kernel` before the update's own reboot - the p4 one kept as
`npuep.ko.prev` with its stamp - and the host came up on p6 with the module loaded and the five front
ports that had link before; `install/verify.sh` then read 10 passed, 0 failed. The README's kernel
badge carried ~~n284159~~ until that day.

Measured again on 2026-11-16, on the XGS 136: the update from OPNsense 26.7.8 to 26.7.9 brought a new
kernel under the same label - p6, from n284176 to n284285. The follower built the module from
~~the staged set~~ the kernel the update had put in `/boot/kernel` before the update's own reboot -
the n284176 one kept as `npuep.ko.prev` with its stamp - and the host came up on n284285 with the
module loaded and the five front ports that had link before; `install/verify.sh` then read 14
passed, 0 failed. The README's kernel badge carried ~~n284176~~ until that day.

Corrected on 2026-11-30: the paragraphs of 2026-10-30 and 2026-11-16 said the module was built from
the staged set. An update of OPNsense stages no kernel set - it puts the new kernel in `/boot/kernel`
and reboots five seconds later, as [the pages](../guide/the-pages.md#xgs-updates) say from OPNsense's
own `update.sh`, and as the firmware log of the update to 26.7.10 on the second XGS 3300 read: the
base and kernel sets fetched, the kernel installed, then the base, then the reboot. Only an upgrade
to a new major release stages one. The follower reads `/boot/kernel/kernel` in that case, and built
from it.

Measured again on 2026-11-30, on the XGS 136: the update from OPNsense 26.7.9 to 26.7.10 brought the
kernel from p6 (n284285) to p7 (n284337). The follower built the module for the new kernel in
`/boot/kernel` at 21:51:43 UTC, before the boot that brought the host up on it at 21:52:31 - the
n284285 one kept as `npuep.ko.prev` with its stamp - and the host came up on n284337 with the module
loaded and the 5 front ports that had link before; `install/verify.sh` then read 15 passed, 0
failed. The README's kernel badge carried ~~n284285~~ until that day.

Measured again on 2026-12-08, on the XGS 136: the update from OPNsense 26.7.10 to 26.7.11 brought
the kernel from p7 (n284337) to p8 (n284369). The follower took the signed prebuilt module for the
new kernel in `/boot/kernel` from the module library at 18:39:52 UTC, before the boot that brought
the host up on it at 18:40:39 - the n284337 one kept as `npuep.ko.prev` with its stamp - and the
host came up on n284369 with the module loaded and 5 front ports with link, compared with nothing:
no record from before the update; `install/verify.sh` then read 15 passed, 0 failed. The README's
kernel badge carried ~~n284337~~ until that day.

Since 2026-10-30 the fall-back to `kernel.old` is held until the module matches, not for one boot
([measured on the first XGS 3300](../measurements/xgs3300.md#a-kernel-update-must-not-cost-the-front-ports));
the same follower runs here, and it has not been tried on this appliance yet. Since 0.2.0-alpha.3 it
also arms that fall-back at boot when the new kernel refuses the module, and first takes `npuep` from
the signed library of prebuilt modules; on the XGS 136 (vendor version 21) the digest of the
installed driver sources equals the release's and it took the prebuilt path, but the fall-back
after a sudden restart has not been tried here
([measured on the second XGS 3300](../measurements/xgs3300.md#a-kernel-update-must-not-cost-the-front-ports)).

    sh contrib/npuep/fetch-sources.sh
    sh install/install.sh

## The coprocessor from the host

The coprocessor's console is the second serial port of the host's Super I/O chip, at `0x3E8` with
interrupt 3, which FreeBSD finds through ACPI: `/dev/cuau2` on OPNsense at 115200 - the same
arrangement as the OCTEON TX appliance's. (Until 2027-01-02 this page gave `hint.uart.2` lines for
`/boot/loader.conf.local`; the port is found without them.) A newline answers with its login prompt; logged in, it
is a Buildroot 2018.11 userland over Linux 4.14.207, with 3 GB of
memory and `usfp` running. An idle coprocessor prints nothing, so silence is not death. Read on
2026-10-14 on the XGS 136.

The helper that runs one command and returns its reply (as on the OCTEON TX box: a background
reader on the line, the command between two echoed markers) has one difference here: the marker
is sent in two quoted halves, `echo "---MARK$$""---"`, because this shell echoes the command line
back wrapped at 80 columns and bracketed-paste codes around it, and a marker that appears whole in
that echo is taken for the first marker. Keep each command short and plain; some pipes with
quoted field separators came back empty through the line and were not understood.

What the console gives on this appliance, all of it read-only:

- **The vendor's tools are on the coprocessor**, not on the host as they were under the
  original firmware on the OCTEON TX box: `xgs-platform` (the platform store: assembly
  AMDA0201-0003, revision 08, the base MAC and 16 addresses), `xgs-ports -b` (the real MAC of
  every label), `xgs-phy-temperature -l <label>`, `xgs-poe -m all`, `xgs-sff-decode -l <label>`,
  `xgs-eeprom -r`, `xgs-i2c-reg`, `xgs-mdio` (clause 22 and 45), `xgs-reg` (raw NPU registers),
  `xgs-led <phy|all> <left> <right>` and `xgs-led-identify -l <label> <seconds>` (the identify
  light this project's Link Health page has no path to from the host - here it has one, through
  the console; not wired), `xgs-sgpio`. Two are never run: `xgs-healthmond` and
  `xgs-1us-led-bus-test`.
- **There is no CPLD on the XGS 136.** `xgs-cpld -t` and every register read answer "Error
  opening cpld handle. No such device". The 1U sensor block - CPU, NPU and inlet temperatures
  and two fans behind a SMBus address, the one the OCTEON TX appliance reads from its host bus -
  is not on this board. Its temperatures are the host's own (`amdtemp`, the NCT6779D), the
  coprocessor's thermal zones (`ap-thermal-ic` and `cpu0..3`, and the two CP dies at
  `f2400078`/`f4400078`, 41 to 50 C idle), and the PHYs: `xgs-phy-temperature` reads 55 C on
  label 1 (an 88E6193X PHY) and 49 to 53 C on labels 9 to 12 (the AQR412C lanes).
- **The port map, from the vendor's own platform data** (`AMDA0201-0003R00.txt` in the GPL
  release, confirmed by the tools): labels 1 to 8 are the 88E6193X's ports 1 to 8; F1 and F2
  are its ports 9 and 10, SFP cages on I2C buses 2 and 1 (0x50 and 0x51) with GPIO lines for
  presence, TX fault, TX disable, RX LOS and rate select
  ([line by line](../hardware/xgs136.md#the-two-sfp-cages)); labels 9 to 12 are the four
  lanes of the AQR412C on the CN9131's own ports, 9 and 10 rate-capped at 1G, 11 and 12 at
  2.5G and on the PoE module - one module, 62 W, status good, as `xgs-poe` reports.
- The fast path's syslog (tag `dpdk`) says `mrvl_mtu_set(): MTU too big, max MTU possible
  limited by current mbuf size` at start-up: the jumbo question for this family, unmeasured.
- `mvmgmt0`, the management link over PCIe, is up at the host and NO-CARRIER at the
  coprocessor and carries nothing (issue 374); the coprocessor runs `sshd`, so that link, once
  it works, is the fast channel. Until then the console is the only path.
- **Where to look, and what this was read from.** The parts named above are photographed on
  [the hardware page](../hardware/xgs136.md): the [88E6193X switch](../images/hardware/xgs136/88e6193x.jpg),
  the [AQR412C quad PHY](../images/hardware/xgs136/aqr412c.jpg), the [PD69104 PoE controller](../images/hardware/xgs136/pd69104.jpg),
  the [NCT6779D](../images/hardware/xgs136/nct6779d.jpg), the [CN9130 and its memory](../images/hardware/xgs136/cn9130.jpg),
  the [J1 LED header](../images/hardware/xgs136/j1-leds.jpg), with [the port chain](../images/hardware/xgs136/port-chain.svg)
  and [the board map](../images/hardware/xgs136/board-map.svg) drawn from them. The port map, the PoE
  module and the PHY addresses come from the vendor's own platform data file for this assembly,
  `data/AMDA0201-0003R00.txt` in the GPL release, read beside the tools' answers; the console
  helper and the link are on [mvmgmt.md](../npuep/mvmgmt.md) and
  [mvmgmt-in-opnsense.md](../npuep/mvmgmt-in-opnsense.md); the measurements of 2026-10-14 are
  on issues [374](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/374) and
  [372](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/372).
- **The plugins read and act over the link now.** With the management link in place, os-fanctl
  reads the coprocessor's seven thermal zones and the PHY behind every copper label in one
  command over it (nineteen readings in half a second, cached a minute; the groups `npu` and
  `nic` on its page), and Link Health identifies a front port by asking the coprocessor's own
  identify tool by the printed label - the chassis group says `identify: coprocessor`, and
  the capability is offered while the link's script is installed. Both measured on the XGS 136
  on 2026-10-14; the light itself was not yet watched.
- **The switch tool runs here unchanged.** `contrib/mvsw`, built for the OCTEON TX box, drives
  this board's 88E6193X through the same `mvmdio_uio` at bus 0, SMI address 2 (the board file's
  `mdio22:0:2`): `id` answers device 0x0193 revision 0; `dump` shows port 0 (the coprocessor's
  uplink) forwarding with link and a VLAN map to every port, every panel port forwarding with a
  VLAN map to port 0 alone - the same isolation as on the 3300 - and the two SFP cages at ports
  9 and 10; Port Control 2 reads jumbo mode 2 (10,240 bytes) on port 0 and mode 1 (2,048) on
  ports 1 to 10, the 3300's values exactly - as the coprocessor leaves them; ~~since 2026-10-17 a
  start hook writes 10,240 into ports 1 to 10 at every boot (`scripts/xgs/switch-jumbo.sh`)~~ from
  2026-10-17 a start hook wrote 10,240 into ports 1 to 10 at every boot (`scripts/xgs/switch-jumbo.sh`);
  since 2026-10-24 the network agent sets each port's limit from the port's MTU, and the host no
  longer touches the bus ([the measurement](../measurements/switch-frame-limit-2026-10-24.md)). It went over the console in base64, 500 characters
  a line, verified by checksum at both ends. One difference from the 3300: until 2026-12-29 up to one
  read in ten returned another transaction's data here - the coprocessor's own network agent follows the
  ports' links on the same MDIO bus, and the multi-chip access is a command write followed by a data
  read. The agent could take an answer meant for the tool as well, for a port's state: it has reported a
  linked port down for more than four minutes and an empty cage up. Since then the tool
  [takes turns with it](../../contrib/mvsw/README.md#turns-on-the-bus). A register is still read three
  times and the majority taken, nothing here writes on the strength of a single read, and nothing here
  runs the tool on this family by itself.
