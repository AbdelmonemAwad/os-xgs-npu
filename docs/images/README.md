<!-- reviewed: 2026-10-19 -->
# Images

Every image in the repository, in one place and by kind. The pages use them from here, and so
does the [wiki](https://github.com/AbdelmonemAwad/os-xgs-npu/wiki), which keeps no images of its
own. Each photograph was taken on the appliances themselves; what each one shows is the alt text
its page gives it, and the pages that use it are named beside it.

This page is written by `tools/images-index.py`, and the checks fail when it is out of date: add an
image to its folder, use it on a page, and run the tool.

**Licence.** The photographs and screenshots are &copy; 2026 Abdelmonem Awad, under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): use them freely, naming the author and
linking here. Each carries that notice in a strip added below it - never over the picture, so a
measurement is still what the screen showed - and in its metadata: `tools/mark-images.py` adds both
to a new image, and the checks fail on one without them. A photograph an appliance's owner took
and gives the project stays its taker's: it carries the taker's own notice, under the same licence
(`tools/mark-images.py --owner NAME --account LOGIN`,
[#1178](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1178)) - or, where its taker gave it away,
the taker's name and [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sponsor's logo in
[readme/](readme/) is Holistec Systems' own, shown with its leave and under none of these licences.

| folder | what it holds | images |
|---|---|---|
| [screens/](screens/) | The web interface, page by page, in English and in Arabic | 167 |
| [manual/](manual/) | The [user guide](../manual/README.md)'s, a folder for each of its pages | 98 |
| [hardware/](hardware/) | Photographs and drawings of the appliances, one folder each | 43 |
| [measurements/](measurements/) | Each measurement's photographs, in a folder named after its page | 1095 |
| [releases/](releases/) | The picture that each release's notes open with, drawn by tools/release-picture.py | 1 |
| [readme/](readme/) | The README's banner and contributors, drawn by tools/readme-art.py, its thanks, its sponsor, and an appliance's second life | 22 |

1465 images in all.

## The web interface

Full screen, dark theme, photographed on 2026-10-19 on the second XGS 3300. Each page is described
in [docs/guide/the-pages.md](../guide/the-pages.md), English first and Arabic under it.

<table>
<tr><th width="20%">page</th><th width="40%">English</th><th width="40%">Arabic</th></tr>
<tr><td valign="top"><sub>Lobby: Dashboard on the second XGS 3300: the system information, memory and disk, the gateways, a drawing of two appliances, the interface statistics, the interfaces, the services, the firewall's rules and the traffic graph, and the widgets of this project and its plugins - XGS Coprocessor, XGS IPsec Engine, XGS Offloaded Flows, XGS Ports, Fan Control and Link Health</sub></td><td valign="top"><a href="screens/en/00-lobby-dashboard.png"><img src="screens/en/00-lobby-dashboard.png" alt="Lobby: Dashboard on the second XGS 3300: the system information, memory and disk, the gateways, a drawing of two appliances, the interface statistics, the interfaces, the services, the firewall's rules and the traffic graph, and the widgets of this project and its plugins - XGS Coprocessor, XGS IPsec Engine, XGS Offloaded Flows, XGS Ports, Fan Control and Link Health - English" width="100%"></a></td><td valign="top"><a href="screens/ar/00-lobby-dashboard.png"><img src="screens/ar/00-lobby-dashboard.png" alt="Lobby: Dashboard on the second XGS 3300: the system information, memory and disk, the gateways, a drawing of two appliances, the interface statistics, the interfaces, the services, the firewall's rules and the traffic graph, and the widgets of this project and its plugins - XGS Coprocessor, XGS IPsec Engine, XGS Offloaded Flows, XGS Ports, Fan Control and Link Health - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>The question on XGS: Overview, on the second XGS 3300 as a new install shows it: problem reports waiting for their Send, the appliance not counted, the model's tested status, "Help it get better", and the two answers</sub></td><td valign="top"><a href="screens/en/01-xgs-overview-question.png"><img src="screens/en/01-xgs-overview-question.png" alt="The question on XGS: Overview, on the second XGS 3300 as a new install shows it: problem reports waiting for their Send, the appliance not counted, the model's tested status, "Help it get better", and the two answers - English" width="100%"></a></td><td valign="top"><a href="screens/ar/01-xgs-overview-question.png"><img src="screens/ar/01-xgs-overview-question.png" alt="The question on XGS: Overview, on the second XGS 3300 as a new install shows it: problem reports waiting for their Send, the appliance not counted, the model's tested status, "Help it get better", and the two answers - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Overview on an XGS 3300: the front panel drawn with each port's link, cards for the coprocessor, hardware offloading, the IPsec engine, the front ports, the switch chip and the last restart, and the board's limits</sub></td><td valign="top"><a href="screens/en/01-xgs-overview.png"><img src="screens/en/01-xgs-overview.png" alt="XGS: Overview on an XGS 3300: the front panel drawn with each port's link, cards for the coprocessor, hardware offloading, the IPsec engine, the front ports, the switch chip and the last restart, and the board's limits - English" width="100%"></a></td><td valign="top"><a href="screens/ar/01-xgs-overview.png"><img src="screens/ar/01-xgs-overview.png" alt="XGS: Overview on an XGS 3300: the front panel drawn with each port's link, cards for the coprocessor, hardware offloading, the IPsec engine, the front ports, the switch chip and the last restart, and the board's limits - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Overview's Coprocessor tab on the second XGS 3300: eight cards - vendor build 22.0.2.546, the CN8365 with 20 cores and 3.09 GB, copy A running with the other copy holding 22.0.2.546, the Micron eMMC of 3.64 GB, the persistent partition, U-Boot 2019.10, the watchdog fed every 5 s, no memory errors - then the software: fast path build 51f76d3b, generation 22, U-Boot and system SDK 10.22.03, the same; the chips; and the flash and the eMMC, each partition with what it is</sub></td><td valign="top"><a href="screens/en/01b-xgs-overview-coprocessor.png"><img src="screens/en/01b-xgs-overview-coprocessor.png" alt="XGS: Overview's Coprocessor tab on the second XGS 3300: eight cards - vendor build 22.0.2.546, the CN8365 with 20 cores and 3.09 GB, copy A running with the other copy holding 22.0.2.546, the Micron eMMC of 3.64 GB, the persistent partition, U-Boot 2019.10, the watchdog fed every 5 s, no memory errors - then the software: fast path build 51f76d3b, generation 22, U-Boot and system SDK 10.22.03, the same; the chips; and the flash and the eMMC, each partition with what it is - English" width="100%"></a></td><td valign="top"><a href="screens/ar/01b-xgs-overview-coprocessor.png"><img src="screens/ar/01b-xgs-overview-coprocessor.png" alt="XGS: Overview's Coprocessor tab on the second XGS 3300: eight cards - vendor build 22.0.2.546, the CN8365 with 20 cores and 3.09 GB, copy A running with the other copy holding 22.0.2.546, the Micron eMMC of 3.64 GB, the persistent partition, U-Boot 2019.10, the watchdog fed every 5 s, no memory errors - then the software: fast path build 51f76d3b, generation 22, U-Boot and system SDK 10.22.03, the same; the chips; and the flash and the eMMC, each partition with what it is - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Overview's Datapath counters tab on the second XGS 3300: the driver's nine counters with what each counts, then the coprocessor's fast-path counters, with Read now and Clear</sub></td><td valign="top"><a href="screens/en/01c-xgs-overview-fast-path.png"><img src="screens/en/01c-xgs-overview-fast-path.png" alt="XGS: Overview's Datapath counters tab on the second XGS 3300: the driver's nine counters with what each counts, then the coprocessor's fast-path counters, with Read now and Clear - English" width="100%"></a></td><td valign="top"><a href="screens/ar/01c-xgs-overview-fast-path.png"><img src="screens/ar/01c-xgs-overview-fast-path.png" alt="XGS: Overview's Datapath counters tab on the second XGS 3300: the driver's nine counters with what each counts, then the coprocessor's fast-path counters, with Read now and Clear - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Overview's Technical details tab on the second XGS 3300: the rings, the host's and the target's status, writes permitted 0, fw_cfg and fw_rev, the last restart as the chipset recorded it - 0x00080800, a reboot by software - and a note that fw_cfg is write-only on this coprocessor</sub></td><td valign="top"><a href="screens/en/01d-xgs-overview-details.png"><img src="screens/en/01d-xgs-overview-details.png" alt="XGS: Overview's Technical details tab on the second XGS 3300: the rings, the host's and the target's status, writes permitted 0, fw_cfg and fw_rev, the last restart as the chipset recorded it - 0x00080800, a reboot by software - and a note that fw_cfg is write-only on this coprocessor - English" width="100%"></a></td><td valign="top"><a href="screens/ar/01d-xgs-overview-details.png"><img src="screens/ar/01d-xgs-overview-details.png" alt="XGS: Overview's Technical details tab on the second XGS 3300: the rings, the host's and the target's status, writes permitted 0, fw_cfg and fw_rev, the last restart as the chipset recorded it - 0x00080800, a reboot by software - and a note that fw_cfg is write-only on this coprocessor - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Overview's Graphs tab on the second XGS 3300: the coprocessor's load, near 19 all along; its memory in use, steady; and the connections in hardware, a little over 200 once the traffic began</sub></td><td valign="top"><a href="screens/en/01e-xgs-overview-graphs.png"><img src="screens/en/01e-xgs-overview-graphs.png" alt="XGS: Overview's Graphs tab on the second XGS 3300: the coprocessor's load, near 19 all along; its memory in use, steady; and the connections in hardware, a little over 200 once the traffic began - English" width="100%"></a></td><td valign="top"><a href="screens/ar/01e-xgs-overview-graphs.png"><img src="screens/ar/01e-xgs-overview-graphs.png" alt="XGS: Overview's Graphs tab on the second XGS 3300: the coprocessor's load, near 19 all along; its memory in use, steady; and the connections in hardware, a little over 200 once the traffic began - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Settings on the second XGS 3300: the Acceleration tab - offloading and IPsec on in the coprocessor now, hardware offloading, the flow maker and both counts on, copies for packet capture off, no address never offloaded, the tag hotspot_limit named as a rule's tag, and the Captive Portal with its zone Guest rooms in hardware</sub></td><td valign="top"><a href="screens/en/02-xgs-settings.png"><img src="screens/en/02-xgs-settings.png" alt="XGS: Settings on the second XGS 3300: the Acceleration tab - offloading and IPsec on in the coprocessor now, hardware offloading, the flow maker and both counts on, copies for packet capture off, no address never offloaded, the tag hotspot_limit named as a rule's tag, and the Captive Portal with its zone Guest rooms in hardware - English" width="100%"></a></td><td valign="top"><a href="screens/ar/02-xgs-settings.png"><img src="screens/ar/02-xgs-settings.png" alt="XGS: Settings on the second XGS 3300: the Acceleration tab - offloading and IPsec on in the coprocessor now, hardware offloading, the flow maker and both counts on, copies for packet capture off, no address never offloaded, the tag hotspot_limit named as a rule's tag, and the Captive Portal with its zone Guest rooms in hardware - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Settings on the second XGS 3300, the Security tab: two lists named under Cut open connections when listed, Cut in hardware, Cut floods by the firewall's own limits and Inspect, then hardware on, what Suricata does at its own limits, the threads of the inspection, Watch for unusual traffic, the router advertisements and the ready-made service aliases</sub></td><td valign="top"><a href="screens/en/02b-xgs-settings-security.png"><img src="screens/en/02b-xgs-settings-security.png" alt="XGS: Settings on the second XGS 3300, the Security tab: two lists named under Cut open connections when listed, Cut in hardware, Cut floods by the firewall's own limits and Inspect, then hardware on, what Suricata does at its own limits, the threads of the inspection, Watch for unusual traffic, the router advertisements and the ready-made service aliases - English" width="100%"></a></td><td valign="top"><a href="screens/ar/02b-xgs-settings-security.png"><img src="screens/ar/02b-xgs-settings-security.png" alt="XGS: Settings on the second XGS 3300, the Security tab: two lists named under Cut open connections when listed, Cut in hardware, Cut floods by the firewall's own limits and Inspect, then hardware on, what Suricata does at its own limits, the threads of the inspection, Watch for unusual traffic, the router advertisements and the ready-made service aliases - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Settings on the second XGS 3300, the Hardware tab: the flow table's size, jumbo frames on the switch ports and the hardware watchdog on, what is done when the fast path stops - taken up again, or restarted - the memory errors that raise an alert, the three WAN settings, and assigning the ports again</sub></td><td valign="top"><a href="screens/en/02c-xgs-settings-hardware.png"><img src="screens/en/02c-xgs-settings-hardware.png" alt="XGS: Settings on the second XGS 3300, the Hardware tab: the flow table's size, jumbo frames on the switch ports and the hardware watchdog on, what is done when the fast path stops - taken up again, or restarted - the memory errors that raise an alert, the three WAN settings, and assigning the ports again - English" width="100%"></a></td><td valign="top"><a href="screens/ar/02c-xgs-settings-hardware.png"><img src="screens/ar/02c-xgs-settings-hardware.png" alt="XGS: Settings on the second XGS 3300, the Hardware tab: the flow table's size, jumbo frames on the switch ports and the hardware watchdog on, what is done when the fast path stops - taken up again, or restarted - the memory errors that raise an alert, the three WAN settings, and assigning the ports again - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Settings on the second XGS 3300, the IPsec tab: IPsec in the coprocessor's engine and outbound tunnel flows forwarded by the coprocessor, both on, the random margin off the rekey times and the tunnels compressed, both empty</sub></td><td valign="top"><a href="screens/en/02d-xgs-settings-ipsec.png"><img src="screens/en/02d-xgs-settings-ipsec.png" alt="XGS: Settings on the second XGS 3300, the IPsec tab: IPsec in the coprocessor's engine and outbound tunnel flows forwarded by the coprocessor, both on, the random margin off the rekey times and the tunnels compressed, both empty - English" width="100%"></a></td><td valign="top"><a href="screens/ar/02d-xgs-settings-ipsec.png"><img src="screens/ar/02d-xgs-settings-ipsec.png" alt="XGS: Settings on the second XGS 3300, the IPsec tab: IPsec in the coprocessor's engine and outbound tunnel flows forwarded by the coprocessor, both on, the random margin off the rekey times and the tunnels compressed, both empty - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Ports on the second XGS 3300: 5 of 16 front ports with a link, 16 assigned, the expansion module AMDA0207-0001 in bay A, the switch chip in its jumbo-frame mode, no VLAN in hardware, then each port with its link, assignment, address, MAC address, speed, MTU, bridge, VLANs and device</sub></td><td valign="top"><a href="screens/en/03-xgs-ports.png"><img src="screens/en/03-xgs-ports.png" alt="XGS: Ports on the second XGS 3300: 5 of 16 front ports with a link, 16 assigned, the expansion module AMDA0207-0001 in bay A, the switch chip in its jumbo-frame mode, no VLAN in hardware, then each port with its link, assignment, address, MAC address, speed, MTU, bridge, VLANs and device - English" width="100%"></a></td><td valign="top"><a href="screens/ar/03-xgs-ports.png"><img src="screens/ar/03-xgs-ports.png" alt="XGS: Ports on the second XGS 3300: 5 of 16 front ports with a link, 16 assigned, the expansion module AMDA0207-0001 in bay A, the switch chip in its jumbo-frame mode, no VLAN in hardware, then each port with its link, assignment, address, MAC address, speed, MTU, bridge, VLANs and device - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Ports on the XGS 136, its Power over Ethernet tab: port 11 on with no device powered, port 12 on and delivering power, each with its limit of 30 W, and Switch off, Power cycle and Limit to 15.4 W</sub></td><td valign="top"><a href="screens/en/03b-xgs-ports-poe.png"><img src="screens/en/03b-xgs-ports-poe.png" alt="XGS: Ports on the XGS 136, its Power over Ethernet tab: port 11 on with no device powered, port 12 on and delivering power, each with its limit of 30 W, and Switch off, Power cycle and Limit to 15.4 W - English" width="100%"></a></td><td valign="top"><a href="screens/ar/03b-xgs-ports-poe.png"><img src="screens/ar/03b-xgs-ports-poe.png" alt="XGS: Ports on the XGS 136, its Power over Ethernet tab: port 11 on with no device powered, port 12 on and delivering power, each with its limit of 30 W, and Switch off, Power cycle and Limit to 15.4 W - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Ports' Counters tab on the second XGS 3300: errors and drops on Port1 to Port8, F1 to F4 and A1 to A4 - frames and bytes received and sent, F1 with 154,416 frames received in error and 12,631 of them since the reading before, in red, A2 with one, every other count at 0</sub></td><td valign="top"><a href="screens/en/03c-xgs-ports-counters.png"><img src="screens/en/03c-xgs-ports-counters.png" alt="XGS: Ports' Counters tab on the second XGS 3300: errors and drops on Port1 to Port8, F1 to F4 and A1 to A4 - frames and bytes received and sent, F1 with 154,416 frames received in error and 12,631 of them since the reading before, in red, A2 with one, every other count at 0 - English" width="100%"></a></td><td valign="top"><a href="screens/ar/03c-xgs-ports-counters.png"><img src="screens/ar/03c-xgs-ports-counters.png" alt="XGS: Ports' Counters tab on the second XGS 3300: errors and drops on Port1 to Port8, F1 to F4 and A1 to A4 - frames and bytes received and sent, F1 with 154,416 frames received in error and 12,631 of them since the reading before, in red, A2 with one, every other count at 0 - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Transceivers on the second XGS 3300: modules in 6 of 8 cages, all 6 reporting their diagnostics, the warmest F1 at 70.1 C; F2, A4, A3 and A2 receiving no light and F3 -26.99 dBm, all five in red</sub></td><td valign="top"><a href="screens/en/04-xgs-transceivers.png"><img src="screens/en/04-xgs-transceivers.png" alt="XGS: Transceivers on the second XGS 3300: modules in 6 of 8 cages, all 6 reporting their diagnostics, the warmest F1 at 70.1 C; F2, A4, A3 and A2 receiving no light and F3 -26.99 dBm, all five in red - English" width="100%"></a></td><td valign="top"><a href="screens/ar/04-xgs-transceivers.png"><img src="screens/ar/04-xgs-transceivers.png" alt="XGS: Transceivers on the second XGS 3300: modules in 6 of 8 cages, all 6 reporting their diagnostics, the warmest F1 at 70.1 C; F2, A4, A3 and A2 receiving no light and F3 -26.99 dBm, all five in red - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: IPsec on the second XGS 3300: the engine on, two associations - one to encrypt, one to decrypt - 6 installed since this boot and no offer left to the host</sub></td><td valign="top"><a href="screens/en/05-xgs-ipsec.png"><img src="screens/en/05-xgs-ipsec.png" alt="XGS: IPsec on the second XGS 3300: the engine on, two associations - one to encrypt, one to decrypt - 6 installed since this boot and no offer left to the host - English" width="100%"></a></td><td valign="top"><a href="screens/ar/05-xgs-ipsec.png"><img src="screens/ar/05-xgs-ipsec.png" alt="XGS: IPsec on the second XGS 3300: the engine on, two associations - one to encrypt, one to decrypt - 6 installed since this boot and no offer left to the host - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: IPsec, Associations on the second XGS 3300: one association each way through the tunnel to the XGS 136, on oxp9, both encrypted in hardware with AES-GCM-16 - 129,285 packets decrypted, and 90,927 encrypted, every one of them by the coprocessor</sub></td><td valign="top"><a href="screens/en/05b-xgs-ipsec-associations.png"><img src="screens/en/05b-xgs-ipsec-associations.png" alt="XGS: IPsec, Associations on the second XGS 3300: one association each way through the tunnel to the XGS 136, on oxp9, both encrypted in hardware with AES-GCM-16 - 129,285 packets decrypted, and 90,927 encrypted, every one of them by the coprocessor - English" width="100%"></a></td><td valign="top"><a href="screens/ar/05b-xgs-ipsec-associations.png"><img src="screens/ar/05b-xgs-ipsec-associations.png" alt="XGS: IPsec, Associations on the second XGS 3300: one association each way through the tunnel to the XGS 136, on oxp9, both encrypted in hardware with AES-GCM-16 - 129,285 packets decrypted, and 90,927 encrypted, every one of them by the coprocessor - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: IPsec, Counters on the second XGS 3300: the seventeen counters not at zero, each with what it counts - 6 associations taken, 2,808,530 frames decrypted on arrival (rx_done), 3,056 encrypted on the way out (tx_encrypt), 169 connections put in the flow table with their association</sub></td><td valign="top"><a href="screens/en/05c-xgs-ipsec-counters.png"><img src="screens/en/05c-xgs-ipsec-counters.png" alt="XGS: IPsec, Counters on the second XGS 3300: the seventeen counters not at zero, each with what it counts - 6 associations taken, 2,808,530 frames decrypted on arrival (rx_done), 3,056 encrypted on the way out (tx_encrypt), 169 connections put in the flow table with their association - English" width="100%"></a></td><td valign="top"><a href="screens/ar/05c-xgs-ipsec-counters.png"><img src="screens/ar/05c-xgs-ipsec-counters.png" alt="XGS: IPsec, Counters on the second XGS 3300: the seventeen counters not at zero, each with what it counts - 6 associations taken, 2,808,530 frames decrypted on arrival (rx_done), 3,056 encrypted on the way out (tx_encrypt), 169 connections put in the flow table with their association - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: IPsec, Encryption profile on the second XGS 3300: the two connections, each in tunnel mode with the proposal aes256gcm16, which the engine encrypts in hardware</sub></td><td valign="top"><a href="screens/en/05d-xgs-ipsec-profile.png"><img src="screens/en/05d-xgs-ipsec-profile.png" alt="XGS: IPsec, Encryption profile on the second XGS 3300: the two connections, each in tunnel mode with the proposal aes256gcm16, which the engine encrypts in hardware - English" width="100%"></a></td><td valign="top"><a href="screens/ar/05d-xgs-ipsec-profile.png"><img src="screens/ar/05d-xgs-ipsec-profile.png" alt="XGS: IPsec, Encryption profile on the second XGS 3300: the two connections, each in tunnel mode with the proposal aes256gcm16, which the engine encrypts in hardware - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Offloaded Flows on the second XGS 3300: 214 connections in hardware of the 2,000,000 the table holds, 24 of them IPv6 and 15 through IPsec, the flow maker on, 6,585 taken back since the driver loaded; then each connection with its port, its next hops, what the coprocessor counted each way and Return to host, and under them the last connections that left hardware, and why</sub></td><td valign="top"><a href="screens/en/06-xgs-offloaded-flows.png"><img src="screens/en/06-xgs-offloaded-flows.png" alt="XGS: Offloaded Flows on the second XGS 3300: 214 connections in hardware of the 2,000,000 the table holds, 24 of them IPv6 and 15 through IPsec, the flow maker on, 6,585 taken back since the driver loaded; then each connection with its port, its next hops, what the coprocessor counted each way and Return to host, and under them the last connections that left hardware, and why - English" width="100%"></a></td><td valign="top"><a href="screens/ar/06-xgs-offloaded-flows.png"><img src="screens/ar/06-xgs-offloaded-flows.png" alt="XGS: Offloaded Flows on the second XGS 3300: 214 connections in hardware of the 2,000,000 the table holds, 24 of them IPv6 and 15 through IPsec, the flow maker on, 6,585 taken back since the driver loaded; then each connection with its port, its next hops, what the coprocessor counted each way and Return to host, and under them the last connections that left hardware, and why - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS, Updates on an appliance</sub></td><td valign="top"><a href="screens/en/07-xgs-updates.png"><img src="screens/en/07-xgs-updates.png" alt="XGS, Updates on an appliance - English" width="100%"></a></td><td valign="top"><a href="screens/ar/07-xgs-updates.png"><img src="screens/ar/07-xgs-updates.png" alt="XGS, Updates on an appliance - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Updates' Plugins tab on the second XGS 3300: the twenty-four plugins, twenty-three of them installed at their newest release, each with what its last update did, os-watchdog not installed and offered with Install, and Check for updates and Update all</sub></td><td valign="top"><a href="screens/en/07b-xgs-updates-plugins.png"><img src="screens/en/07b-xgs-updates-plugins.png" alt="XGS: Updates' Plugins tab on the second XGS 3300: the twenty-four plugins, twenty-three of them installed at their newest release, each with what its last update did, os-watchdog not installed and offered with Install, and Check for updates and Update all - English" width="100%"></a></td><td valign="top"><a href="screens/ar/07b-xgs-updates-plugins.png"><img src="screens/ar/07b-xgs-updates-plugins.png" alt="XGS: Updates' Plugins tab on the second XGS 3300: the twenty-four plugins, twenty-three of them installed at their newest release, each with what its last update did, os-watchdog not installed and offered with Install, and Check for updates and Update all - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Updates' Plugins tab on the first XGS 3300 with Port Guard removed, in a photograph of 25 October 2026: its row reads not installed, its latest release v1.0.0, and Install</sub></td><td valign="top"><a href="screens/en/07c-xgs-updates-plugins-install.png"><img src="screens/en/07c-xgs-updates-plugins-install.png" alt="XGS: Updates' Plugins tab on the first XGS 3300 with Port Guard removed, in a photograph of 25 October 2026: its row reads not installed, its latest release v1.0.0, and Install - English" width="100%"></a></td><td valign="top"><sub>English only</sub></td></tr>
<tr><td valign="top"><sub>XGS: Updates' What changed tab on the second XGS 3300: nothing newer to install, and the changes v1.0.0-beta.2 carries, each linked to its pull request</sub></td><td valign="top"><a href="screens/en/07d-xgs-updates-changelog.png"><img src="screens/en/07d-xgs-updates-changelog.png" alt="XGS: Updates' What changed tab on the second XGS 3300: nothing newer to install, and the changes v1.0.0-beta.2 carries, each linked to its pull request - English" width="100%"></a></td><td valign="top"><a href="screens/ar/07d-xgs-updates-changelog.png"><img src="screens/ar/07d-xgs-updates-changelog.png" alt="XGS: Updates' What changed tab on the second XGS 3300: nothing newer to install, and the changes v1.0.0-beta.2 carries, each linked to its pull request - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Updates' Installer log tab on the second XGS 3300: v1.0.0-beta.2's commit and signature confirmed, the archive downloaded and unpacked, then the steps of its install.sh</sub></td><td valign="top"><a href="screens/en/07e-xgs-updates-installer.png"><img src="screens/en/07e-xgs-updates-installer.png" alt="XGS: Updates' Installer log tab on the second XGS 3300: v1.0.0-beta.2's commit and signature confirmed, the archive downloaded and unpacked, then the steps of its install.sh - English" width="100%"></a></td><td valign="top"><a href="screens/ar/07e-xgs-updates-installer.png"><img src="screens/ar/07e-xgs-updates-installer.png" alt="XGS: Updates' Installer log tab on the second XGS 3300: v1.0.0-beta.2's commit and signature confirmed, the archive downloaded and unpacked, then the steps of its install.sh - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Updates' Coprocessor tab on the second XGS 3300: vendor build 22.0.2.546, fast path build 51f76d3b, Linux 4.14.207, U-Boot 2019.10-10.22.03 in the flash and at its last boot, the SDK it is expected from the same, and no way offered to write it</sub></td><td valign="top"><a href="screens/en/07f-xgs-updates-coprocessor.png"><img src="screens/en/07f-xgs-updates-coprocessor.png" alt="XGS: Updates' Coprocessor tab on the second XGS 3300: vendor build 22.0.2.546, fast path build 51f76d3b, Linux 4.14.207, U-Boot 2019.10-10.22.03 in the flash and at its last boot, the SDK it is expected from the same, and no way offered to write it - English" width="100%"></a></td><td valign="top"><a href="screens/ar/07f-xgs-updates-coprocessor.png"><img src="screens/ar/07f-xgs-updates-coprocessor.png" alt="XGS: Updates' Coprocessor tab on the second XGS 3300: vendor build 22.0.2.546, fast path build 51f76d3b, Linux 4.14.207, U-Boot 2019.10-10.22.03 in the flash and at its last boot, the SDK it is expected from the same, and no way offered to write it - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Problem Reports on the second XGS 3300: sending manual, 2 reports waiting and none sent, the last problem on 2026-12-30, a contact address, Count this appliance on, the two reports with what each found and how often, Report a problem and Look now, and the support bundle</sub></td><td valign="top"><a href="screens/en/08-xgs-problem-reports.png"><img src="screens/en/08-xgs-problem-reports.png" alt="XGS: Problem Reports on the second XGS 3300: sending manual, 2 reports waiting and none sent, the last problem on 2026-12-30, a contact address, Count this appliance on, the two reports with what each found and how often, Report a problem and Look now, and the support bundle - English" width="100%"></a></td><td valign="top"><a href="screens/ar/08-xgs-problem-reports.png"><img src="screens/ar/08-xgs-problem-reports.png" alt="XGS: Problem Reports on the second XGS 3300: sending manual, 2 reports waiting and none sent, the last problem on 2026-12-30, a contact address, Count this appliance on, the two reports with what each found and how often, Report a problem and Look now, and the support bundle - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Certificate Import on the second XGS 3300: the file, its password and a description, Read the file and Import into System: Trust, and under them the list of what the file holds, empty until one is read</sub></td><td valign="top"><a href="screens/en/08b-xgs-certificate-import.png"><img src="screens/en/08b-xgs-certificate-import.png" alt="XGS: Certificate Import on the second XGS 3300: the file, its password and a description, Read the file and Import into System: Trust, and under them the list of what the file holds, empty until one is read - English" width="100%"></a></td><td valign="top"><a href="screens/ar/08b-xgs-certificate-import.png"><img src="screens/ar/08b-xgs-certificate-import.png" alt="XGS: Certificate Import on the second XGS 3300: the file, its password and a description, Read the file and Import into System: Trust, and under them the list of what the file holds, empty until one is read - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Coprocessor Ping on the second XGS 3300: the firewall's own address on the line between the two computers of the appliance, and the four answers the coprocessor had from it</sub></td><td valign="top"><a href="screens/en/08c-xgs-coprocessor-ping.png"><img src="screens/en/08c-xgs-coprocessor-ping.png" alt="XGS: Coprocessor Ping on the second XGS 3300: the firewall's own address on the line between the two computers of the appliance, and the four answers the coprocessor had from it - English" width="100%"></a></td><td valign="top"><a href="screens/ar/08c-xgs-coprocessor-ping.png"><img src="screens/ar/08c-xgs-coprocessor-ping.png" alt="XGS: Coprocessor Ping on the second XGS 3300: the firewall's own address on the line between the two computers of the appliance, and the four answers the coprocessor had from it - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Log File on the second XGS 3300: at the Warning filter over the last day, three lines of the driver octep, from the lab's trials of a coprocessor that stops - it had taken the coprocessor as gone, or its bring-up had not finished, and each time it took the coprocessor up again in place</sub></td><td valign="top"><a href="screens/en/09-xgs-log-file.png"><img src="screens/en/09-xgs-log-file.png" alt="XGS: Log File on the second XGS 3300: at the Warning filter over the last day, three lines of the driver octep, from the lab's trials of a coprocessor that stops - it had taken the coprocessor as gone, or its bring-up had not finished, and each time it took the coprocessor up again in place - English" width="100%"></a></td><td valign="top"><a href="screens/ar/09-xgs-log-file.png"><img src="screens/ar/09-xgs-log-file.png" alt="XGS: Log File on the second XGS 3300: at the Warning filter over the last day, three lines of the driver octep, from the lab's trials of a coprocessor that stops - it had taken the coprocessor as gone, or its bring-up had not finished, and each time it took the coprocessor up again in place - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: About on the second XGS 3300: the project, its status, the release installed - v1.0.0-beta.2 - and its purpose</sub></td><td valign="top"><a href="screens/en/09b-xgs-about.png"><img src="screens/en/09b-xgs-about.png" alt="XGS: About on the second XGS 3300: the project, its status, the release installed - v1.0.0-beta.2 - and its purpose - English" width="100%"></a></td><td valign="top"><a href="screens/ar/09b-xgs-about.png"><img src="screens/ar/09b-xgs-about.png" alt="XGS: About on the second XGS 3300: the project, its status, the release installed - v1.0.0-beta.2 - and its purpose - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: About, its Contact tab, on the second XGS 3300: where a question, something wrong on the appliance, a security problem and a rights holder go</sub></td><td valign="top"><a href="screens/en/09c-xgs-about-contact.png"><img src="screens/en/09c-xgs-about-contact.png" alt="XGS: About, its Contact tab, on the second XGS 3300: where a question, something wrong on the appliance, a security problem and a rights holder go - English" width="100%"></a></td><td valign="top"><a href="screens/ar/09c-xgs-about-contact.png"><img src="screens/ar/09c-xgs-about-contact.png" alt="XGS: About, its Contact tab, on the second XGS 3300: where a question, something wrong on the appliance, a security problem and a rights holder go - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: About, its Disclaimer tab, on the second XGS 3300: no warranty, what the measurements say, independence and the trademarks, no vendor software distributed</sub></td><td valign="top"><a href="screens/en/09d-xgs-about-disclaimer.png"><img src="screens/en/09d-xgs-about-disclaimer.png" alt="XGS: About, its Disclaimer tab, on the second XGS 3300: no warranty, what the measurements say, independence and the trademarks, no vendor software distributed - English" width="100%"></a></td><td valign="top"><a href="screens/ar/09d-xgs-about-disclaimer.png"><img src="screens/ar/09d-xgs-about-disclaimer.png" alt="XGS: About, its Disclaimer tab, on the second XGS 3300: no warranty, what the measurements say, independence and the trademarks, no vendor software distributed - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Coprocessor Console on the second XGS 3300, in a photograph of 8 November 2026: the logger's start, then the coprocessor's lines - its 10G link up and down, its BGX lanes' receive adaptation completed - each with the host's date and its writer, the severity empty</sub></td><td valign="top"><a href="screens/en/09e-xgs-coprocessor-console.png"><img src="screens/en/09e-xgs-coprocessor-console.png" alt="XGS: Coprocessor Console on the second XGS 3300, in a photograph of 8 November 2026: the logger's start, then the coprocessor's lines - its 10G link up and down, its BGX lanes' receive adaptation completed - each with the host's date and its writer, the severity empty - English" width="100%"></a></td><td valign="top"><a href="screens/ar/09e-xgs-coprocessor-console.png"><img src="screens/ar/09e-xgs-coprocessor-console.png" alt="XGS: Coprocessor Console on the second XGS 3300, in a photograph of 8 November 2026: the logger's start, then the coprocessor's lines - its 10G link up and down, its BGX lanes' receive adaptation completed - each with the host's date and its writer, the severity empty - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Coprocessor Log on the second XGS 3300: at the Warning filter over the last day, two lines of the coprocessor's kernel - its BGX lanes' receive adaptation completed - each with the host's date, its severity and its writer</sub></td><td valign="top"><a href="screens/en/09f-xgs-coprocessor-log.png"><img src="screens/en/09f-xgs-coprocessor-log.png" alt="XGS: Coprocessor Log on the second XGS 3300: at the Warning filter over the last day, two lines of the coprocessor's kernel - its BGX lanes' receive adaptation completed - each with the host's date, its severity and its writer - English" width="100%"></a></td><td valign="top"><a href="screens/ar/09f-xgs-coprocessor-log.png"><img src="screens/ar/09f-xgs-coprocessor-log.png" alt="XGS: Coprocessor Log on the second XGS 3300: at the Warning filter over the last day, two lines of the coprocessor's kernel - its BGX lanes' receive adaptation completed - each with the host's date, its severity and its writer - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Boot Records on the second XGS 3300: this boot passed in 2 min 1 s, in eight stages; the boot screen's lasting choice, Stages; 10 records kept in 1.4 MB and no kept boot that failed; then the ten boots, each with its result, its time, its stages, Keep, and Stages, Lines, Download and Delete</sub></td><td valign="top"><a href="screens/en/09g-xgs-boot-records.png"><img src="screens/en/09g-xgs-boot-records.png" alt="XGS: Boot Records on the second XGS 3300: this boot passed in 2 min 1 s, in eight stages; the boot screen's lasting choice, Stages; 10 records kept in 1.4 MB and no kept boot that failed; then the ten boots, each with its result, its time, its stages, Keep, and Stages, Lines, Download and Delete - English" width="100%"></a></td><td valign="top"><a href="screens/ar/09g-xgs-boot-records.png"><img src="screens/ar/09g-xgs-boot-records.png" alt="XGS: Boot Records on the second XGS 3300: this boot passed in 2 min 1 s, in eight stages; the boot screen's lasting choice, Stages; 10 records kept in 1.4 MB and no kept boot that failed; then the ten boots, each with its result, its time, its stages, Keep, and Stages, Lines, Download and Delete - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Boot Records' Stages of a boot tab on the second XGS 3300: the eight stages, each with its time; the second, the coprocessor, took 86 s and is open with its six steps, from the driver loaded at 2 s to the front ports at 86 s</sub></td><td valign="top"><a href="screens/en/09h-xgs-boot-records-stages.png"><img src="screens/en/09h-xgs-boot-records-stages.png" alt="XGS: Boot Records' Stages of a boot tab on the second XGS 3300: the eight stages, each with its time; the second, the coprocessor, took 86 s and is open with its six steps, from the driver loaded at 2 s to the front ports at 86 s - English" width="100%"></a></td><td valign="top"><a href="screens/ar/09h-xgs-boot-records-stages.png"><img src="screens/ar/09h-xgs-boot-records-stages.png" alt="XGS: Boot Records' Stages of a boot tab on the second XGS 3300: the eight stages, each with its time; the second, the coprocessor, took 86 s and is open with its six steps, from the driver loaded at 2 s to the front ports at 86 s - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Network Report on the second XGS 3300: four schedules, all enabled - every morning, the week, the month for the accounts, and security alone in Arabic - each with its time, its period, its language and who gets it; 6 sent and none failed, the last an alert, by a mail server of its own</sub></td><td valign="top"><a href="screens/en/10-network-report.png"><img src="screens/en/10-network-report.png" alt="XGS: Network Report on the second XGS 3300: four schedules, all enabled - every morning, the week, the month for the accounts, and security alone in Arabic - each with its time, its period, its language and who gets it; 6 sent and none failed, the last an alert, by a mail server of its own - English" width="100%"></a></td><td valign="top"><a href="screens/ar/10-network-report.png"><img src="screens/ar/10-network-report.png" alt="XGS: Network Report on the second XGS 3300: four schedules, all enabled - every morning, the week, the month for the accounts, and security alone in Arabic - each with its time, its period, its language and who gets it; 6 sent and none failed, the last an alert, by a mail server of its own - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Network Report's History tab on the second XGS 3300: the four reports and two alerts of os-quota, each with its time, its subject, who got it and what became of it</sub></td><td valign="top"><a href="screens/en/10b-network-report-history.png"><img src="screens/en/10b-network-report-history.png" alt="XGS: Network Report's History tab on the second XGS 3300: the four reports and two alerts of os-quota, each with its time, its subject, who got it and what became of it - English" width="100%"></a></td><td valign="top"><a href="screens/ar/10b-network-report-history.png"><img src="screens/ar/10b-network-report-history.png" alt="XGS: Network Report's History tab on the second XGS 3300: the four reports and two alerts of os-quota, each with its time, its subject, who got it and what became of it - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Fan Control on the second XGS 3300: the hottest the coprocessor at 77.6 C, the fans at 6,900 and 7,200 rpm and held by the hardware, watched only, the temperatures over the last hour - 16 of 16 read - and under them both fans with their lowest, mean and highest speed</sub></td><td valign="top"><a href="screens/en/11-fan-control.png"><img src="screens/en/11-fan-control.png" alt="XGS: Fan Control on the second XGS 3300: the hottest the coprocessor at 77.6 C, the fans at 6,900 and 7,200 rpm and held by the hardware, watched only, the temperatures over the last hour - 16 of 16 read - and under them both fans with their lowest, mean and highest speed - English" width="100%"></a></td><td valign="top"><a href="screens/ar/11-fan-control.png"><img src="screens/ar/11-fan-control.png" alt="XGS: Fan Control on the second XGS 3300: the hottest the coprocessor at 77.6 C, the fans at 6,900 and 7,200 rpm and held by the hardware, watched only, the temperatures over the last hour - 16 of 16 read - and under them both fans with their lowest, mean and highest speed - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Front Panel on the second XGS 3300: the service running, an hd44780 20x2 panel on /dev/cuau1, seven screens in the rotation, the keys being read, and the panel's settings</sub></td><td valign="top"><a href="screens/en/12-front-panel.png"><img src="screens/en/12-front-panel.png" alt="XGS: Front Panel on the second XGS 3300: the service running, an hd44780 20x2 panel on /dev/cuau1, seven screens in the rotation, the keys being read, and the panel's settings - English" width="100%"></a></td><td valign="top"><a href="screens/ar/12-front-panel.png"><img src="screens/ar/12-front-panel.png" alt="XGS: Front Panel on the second XGS 3300: the service running, an hd44780 20x2 panel on /dev/cuau1, seven screens in the rotation, the keys being read, and the panel's settings - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Front Panel's Preview tab on the second XGS 3300: the seven screens as the 20x2 panel draws them - name and address, internet, throughput, processor, memory and uptime, temperature, port health and a message</sub></td><td valign="top"><a href="screens/en/12b-front-panel-preview.png"><img src="screens/en/12b-front-panel-preview.png" alt="XGS: Front Panel's Preview tab on the second XGS 3300: the seven screens as the 20x2 panel draws them - name and address, internet, throughput, processor, memory and uptime, temperature, port health and a message - English" width="100%"></a></td><td valign="top"><a href="screens/ar/12b-front-panel-preview.png"><img src="screens/ar/12b-front-panel-preview.png" alt="XGS: Front Panel's Preview tab on the second XGS 3300: the seven screens as the 20x2 panel draws them - name and address, internet, throughput, processor, memory and uptime, temperature, port health and a message - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Link Health on the second XGS 3300: 6 of 17 ports with a link - two clean, four without traffic enough for a verdict - and no port with errors; each port with its interface, its link, its errors in the window and its verdict</sub></td><td valign="top"><a href="screens/en/13-link-health.png"><img src="screens/en/13-link-health.png" alt="XGS: Link Health on the second XGS 3300: 6 of 17 ports with a link - two clean, four without traffic enough for a verdict - and no port with errors; each port with its interface, its link, its errors in the window and its verdict - English" width="100%"></a></td><td valign="top"><a href="screens/ar/13-link-health.png"><img src="screens/ar/13-link-health.png" alt="XGS: Link Health on the second XGS 3300: 6 of 17 ports with a link - two clean, four without traffic enough for a verdict - and no port with errors; each port with its interface, its link, its errors in the window and its verdict - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Link Health's Front panel tab on the second XGS 3300: the copper block, the SFP cages on the switch, the SFP+ cages on the coprocessor, the management port and the expansion module, those with a link lit, under a warning that the arrangement has not been checked against the metal yet</sub></td><td valign="top"><a href="screens/en/13b-link-health-front-panel.png"><img src="screens/en/13b-link-health-front-panel.png" alt="XGS: Link Health's Front panel tab on the second XGS 3300: the copper block, the SFP cages on the switch, the SFP+ cages on the coprocessor, the management port and the expansion module, those with a link lit, under a warning that the arrangement has not been checked against the metal yet - English" width="100%"></a></td><td valign="top"><a href="screens/ar/13b-link-health-front-panel.png"><img src="screens/ar/13b-link-health-front-panel.png" alt="XGS: Link Health's Front panel tab on the second XGS 3300: the copper block, the SFP cages on the switch, the SFP+ cages on the coprocessor, the management port and the expansion module, those with a link lit, under a warning that the arrangement has not been checked against the metal yet - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Link Health's Port detail tab on the second XGS 3300: Port3, clean over 13,662 frames - what it is, which socket it is, with its light to blink for 30 seconds, what it can do, its link changes, and a load test</sub></td><td valign="top"><a href="screens/en/13c-link-health-port-detail.png"><img src="screens/en/13c-link-health-port-detail.png" alt="XGS: Link Health's Port detail tab on the second XGS 3300: Port3, clean over 13,662 frames - what it is, which socket it is, with its light to blink for 30 seconds, what it can do, its link changes, and a load test - English" width="100%"></a></td><td valign="top"><a href="screens/ar/13c-link-health-port-detail.png"><img src="screens/ar/13c-link-health-port-detail.png" alt="XGS: Link Health's Port detail tab on the second XGS 3300: Port3, clean over 13,662 frames - what it is, which socket it is, with its light to blink for 30 seconds, what it can do, its link changes, and a load test - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Hardware Watchdog on the XGS 136: armed by os-xgs-npu with 136 s, the AMD FCH timer, the last restart a reboot, the chipset's value 0x00080800 read by os-xgs-npu, and the settings</sub></td><td valign="top"><a href="screens/en/14-hardware-watchdog.png"><img src="screens/en/14-hardware-watchdog.png" alt="XGS: Hardware Watchdog on the XGS 136: armed by os-xgs-npu with 136 s, the AMD FCH timer, the last restart a reboot, the chipset's value 0x00080800 read by os-xgs-npu, and the settings - English" width="100%"></a></td><td valign="top"><a href="screens/ar/14-hardware-watchdog.png"><img src="screens/ar/14-hardware-watchdog.png" alt="XGS: Hardware Watchdog on the XGS 136: armed by os-xgs-npu with 136 s, the AMD FCH timer, the last restart a reboot, the chipset's value 0x00080800 read by os-xgs-npu, and the settings - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Hardware Watchdog's Last restart tab on the XGS 136: the two bits the chipset had set, one without a published meaning and one for a reboot by software</sub></td><td valign="top"><a href="screens/en/14b-hardware-watchdog-last-restart.png"><img src="screens/en/14b-hardware-watchdog-last-restart.png" alt="XGS: Hardware Watchdog's Last restart tab on the XGS 136: the two bits the chipset had set, one without a published meaning and one for a reboot by software - English" width="100%"></a></td><td valign="top"><a href="screens/ar/14b-hardware-watchdog-last-restart.png"><img src="screens/ar/14b-hardware-watchdog-last-restart.png" alt="XGS: Hardware Watchdog's Last restart tab on the XGS 136: the two bits the chipset had set, one without a published meaning and one for a reboot by software - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Kernel Follower on the second XGS 3300: the kernel running and the one the next boot takes, the same, one module, one tree of kernel sources; os-xgs-npu's own module octep, built for that kernel and followed by os-xgs-npu</sub></td><td valign="top"><a href="screens/en/15-kernel-follower.png"><img src="screens/en/15-kernel-follower.png" alt="XGS: Kernel Follower on the second XGS 3300: the kernel running and the one the next boot takes, the same, one module, one tree of kernel sources; os-xgs-npu's own module octep, built for that kernel and followed by os-xgs-npu - English" width="100%"></a></td><td valign="top"><a href="screens/ar/15-kernel-follower.png"><img src="screens/ar/15-kernel-follower.png" alt="XGS: Kernel Follower on the second XGS 3300: the kernel running and the one the next boot takes, the same, one module, one tree of kernel sources; os-xgs-npu's own module octep, built for that kernel and followed by os-xgs-npu - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Block Lists on the second XGS 3300: one address list, the sources of what the IPS dropped, with 440 packets blocked since the tables were loaded, one DNS list, no web category, and one JA4 fingerprint listed</sub></td><td valign="top"><a href="screens/en/16-block-lists.png"><img src="screens/en/16-block-lists.png" alt="XGS: Block Lists on the second XGS 3300: one address list, the sources of what the IPS dropped, with 440 packets blocked since the tables were loaded, one DNS list, no web category, and one JA4 fingerprint listed - English" width="100%"></a></td><td valign="top"><a href="screens/ar/16-block-lists.png"><img src="screens/ar/16-block-lists.png" alt="XGS: Block Lists on the second XGS 3300: one address list, the sources of what the IPS dropped, with 440 packets blocked since the tables were loaded, one DNS list, no web category, and one JA4 fingerprint listed - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Port Guard on the second XGS 3300: three devices listed, one of them seen now and its address blocked, 3,112 packets blocked since the table was loaded, 33 devices seen</sub></td><td valign="top"><a href="screens/en/17-port-guard.png"><img src="screens/en/17-port-guard.png" alt="XGS: Port Guard on the second XGS 3300: three devices listed, one of them seen now and its address blocked, 3,112 packets blocked since the table was loaded, 33 devices seen - English" width="100%"></a></td><td valign="top"><a href="screens/ar/17-port-guard.png"><img src="screens/ar/17-port-guard.png" alt="XGS: Port Guard on the second XGS 3300: three devices listed, one of them seen now and its address blocked, 3,112 packets blocked since the table was loaded, 33 devices seen - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Port Guard's Devices seen tab on the second XGS 3300, searched for LAN: each device with its interface, its hardware address, its IP address, its maker and Block; one of them is blocked. The hardware addresses of real devices are masked</sub></td><td valign="top"><a href="screens/en/17b-port-guard-seen.png"><img src="screens/en/17b-port-guard-seen.png" alt="XGS: Port Guard's Devices seen tab on the second XGS 3300, searched for LAN: each device with its interface, its hardware address, its IP address, its maker and Block; one of them is blocked. The hardware addresses of real devices are masked - English" width="100%"></a></td><td valign="top"><a href="screens/ar/17b-port-guard-seen.png"><img src="screens/ar/17b-port-guard-seen.png" alt="XGS: Port Guard's Devices seen tab on the second XGS 3300, searched for LAN: each device with its interface, its hardware address, its IP address, its maker and Block; one of them is blocked. The hardware addresses of real devices are masked - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Fallback Crypto on the second XGS 3300: the Ryzen V1780B, aesni as the provider, two IPsec SAs in the kernel with AES-GCM, aesni only at the next boot, and the processor's features</sub></td><td valign="top"><a href="screens/en/18-fallback-crypto.png"><img src="screens/en/18-fallback-crypto.png" alt="XGS: Fallback Crypto on the second XGS 3300: the Ryzen V1780B, aesni as the provider, two IPsec SAs in the kernel with AES-GCM, aesni only at the next boot, and the processor's features - English" width="100%"></a></td><td valign="top"><a href="screens/ar/18-fallback-crypto.png"><img src="screens/ar/18-fallback-crypto.png" alt="XGS: Fallback Crypto on the second XGS 3300: the Ryzen V1780B, aesni as the provider, two IPsec SAs in the kernel with AES-GCM, aesni only at the next boot, and the processor's features - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>The build page on npuforge.org: a ready image to download, or one built for you</sub></td><td valign="top"><a href="screens/en/20-builder-page-dark.png"><img src="screens/en/20-builder-page-dark.png" alt="The build page on npuforge.org: a ready image to download, or one built for you - English" width="100%"></a></td><td valign="top"><sub>English only</sub></td></tr>
<tr><td valign="top"><sub>The build page on npuforge.org: a ready image to download, or one built for you</sub></td><td valign="top"><a href="screens/en/20-builder-page.png"><img src="screens/en/20-builder-page.png" alt="The build page on npuforge.org: a ready image to download, or one built for you - English" width="100%"></a></td><td valign="top"><sub>English only</sub></td></tr>
<tr><td valign="top"><sub>The build page's form: OPNsense release, console speed, driver release and front panel, a build on its way under it</sub></td><td valign="top"><a href="screens/en/21-builder-form-dark.png"><img src="screens/en/21-builder-form-dark.png" alt="The build page's form: OPNsense release, console speed, driver release and front panel, a build on its way under it - English" width="100%"></a></td><td valign="top"><sub>English only</sub></td></tr>
<tr><td valign="top"><sub>The build page's form: OPNsense release, console speed, driver release and front panel, a build on its way under it</sub></td><td valign="top"><a href="screens/en/21-builder-form.png"><img src="screens/en/21-builder-form.png" alt="The build page's form: OPNsense release, console speed, driver release and front panel, a build on its way under it - English" width="100%"></a></td><td valign="top"><sub>English only</sub></td></tr>
<tr><td valign="top"><sub>XGS: Traffic Priority on the second XGS 3300: six classes, all on - voice calls and voice streams first, then the office PC, laptops, television and games, and the backups last - their rules loaded in pf, 819 connections marked now, and both queues of the switch set</sub></td><td valign="top"><a href="screens/en/22-traffic-priority.png"><img src="screens/en/22-traffic-priority.png" alt="XGS: Traffic Priority on the second XGS 3300: six classes, all on - voice calls and voice streams first, then the office PC, laptops, television and games, and the backups last - their rules loaded in pf, 819 connections marked now, and both queues of the switch set - English" width="100%"></a></td><td valign="top"><a href="screens/ar/22-traffic-priority.png"><img src="screens/ar/22-traffic-priority.png" alt="XGS: Traffic Priority on the second XGS 3300: six classes, all on - voice calls and voice streams first, then the office PC, laptops, television and games, and the backups last - their rules loaded in pf, 819 connections marked now, and both queues of the switch set - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Traffic Priority's Applied tab on the second XGS 3300: each class with its DSCP, what pf has counted for it, and its queue in the switch - 7 for the voice, 6 for the office PC - or why it has none</sub></td><td valign="top"><a href="screens/en/22b-traffic-priority-applied.png"><img src="screens/en/22b-traffic-priority-applied.png" alt="XGS: Traffic Priority's Applied tab on the second XGS 3300: each class with its DSCP, what pf has counted for it, and its queue in the switch - 7 for the voice, 6 for the office PC - or why it has none - English" width="100%"></a></td><td valign="top"><a href="screens/ar/22b-traffic-priority-applied.png"><img src="screens/ar/22b-traffic-priority-applied.png" alt="XGS: Traffic Priority's Applied tab on the second XGS 3300: each class with its DSCP, what pf has counted for it, and its queue in the switch - 7 for the voice, 6 for the office PC - or why it has none - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Application Control on the second XGS 3300: 54 applications named in 25,142 connections, 107 connections unknown; each application with its category, its connections and when it was last seen, BitTorrent and Instagram among them as blocked; then the tables of the categories, and the rules with a gateway</sub></td><td valign="top"><a href="screens/en/23-application-control.png"><img src="screens/en/23-application-control.png" alt="XGS: Application Control on the second XGS 3300: 54 applications named in 25,142 connections, 107 connections unknown; each application with its category, its connections and when it was last seen, BitTorrent and Instagram among them as blocked; then the tables of the categories, and the rules with a gateway - English" width="100%"></a></td><td valign="top"><a href="screens/ar/23-application-control.png"><img src="screens/ar/23-application-control.png" alt="XGS: Application Control on the second XGS 3300: 54 applications named in 25,142 connections, 107 connections unknown; each application with its category, its connections and when it was last seen, BitTorrent and Instagram among them as blocked; then the tables of the categories, and the rules with a gateway - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Application Control's Rules tab on the second XGS 3300: TikTok blocked for the guests, Instagram for the kitchen tablet, and an alert when Telegram is used, all three in force</sub></td><td valign="top"><a href="screens/en/23b-application-control-rules.png"><img src="screens/en/23b-application-control-rules.png" alt="XGS: Application Control's Rules tab on the second XGS 3300: TikTok blocked for the guests, Instagram for the kitchen tablet, and an alert when Telegram is used, all three in force - English" width="100%"></a></td><td valign="top"><a href="screens/ar/23b-application-control-rules.png"><img src="screens/ar/23b-application-control-rules.png" alt="XGS: Application Control's Rules tab on the second XGS 3300: TikTok blocked for the guests, Instagram for the kitchen tablet, and an alert when Telegram is used, all three in force - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: User Identity on the second XGS 3300: five users present, each with the address, the groups the directory gives and the source that saw the logon, one source of one heard; and a table of its own for one user</sub></td><td valign="top"><a href="screens/en/24-user-identity.png"><img src="screens/en/24-user-identity.png" alt="XGS: User Identity on the second XGS 3300: five users present, each with the address, the groups the directory gives and the source that saw the logon, one source of one heard; and a table of its own for one user - English" width="100%"></a></td><td valign="top"><a href="screens/ar/24-user-identity.png"><img src="screens/ar/24-user-identity.png" alt="XGS: User Identity on the second XGS 3300: five users present, each with the address, the groups the directory gives and the source that saw the logon, one source of one heard; and a table of its own for one user - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: User Identity's Groups tab on the second XGS 3300: three groups, each a table with the addresses of its users - none of the guests now, four of the office, two of the studio - and a field that asks the directory about one user</sub></td><td valign="top"><a href="screens/en/24b-user-identity-groups.png"><img src="screens/en/24b-user-identity-groups.png" alt="XGS: User Identity's Groups tab on the second XGS 3300: three groups, each a table with the addresses of its users - none of the guests now, four of the office, two of the studio - and a field that asks the directory about one user - English" width="100%"></a></td><td valign="top"><a href="screens/ar/24b-user-identity-groups.png"><img src="screens/ar/24b-user-identity-groups.png" alt="XGS: User Identity's Groups tab on the second XGS 3300: three groups, each a table with the addresses of its users - none of the guests now, four of the office, two of the studio - and a field that asks the directory about one user - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Quotas on the second XGS 3300: seven devices, each with its quota, how much of it is used and when it starts again; one over its quota and blocked, one near the limit, 98.4 GB counted in this cycle</sub></td><td valign="top"><a href="screens/en/25-quotas.png"><img src="screens/en/25-quotas.png" alt="XGS: Quotas on the second XGS 3300: seven devices, each with its quota, how much of it is used and when it starts again; one over its quota and blocked, one near the limit, 98.4 GB counted in this cycle - English" width="100%"></a></td><td valign="top"><a href="screens/ar/25-quotas.png"><img src="screens/ar/25-quotas.png" alt="XGS: Quotas on the second XGS 3300: seven devices, each with its quota, how much of it is used and when it starts again; one over its quota and blocked, one near the limit, 98.4 GB counted in this cycle - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Configuration Audit on the second XGS 3300: a score of 68 of 100, six findings open and two accepted, searched for the three of medium weight: root may log in over SSH, an administrator logs in without a second factor, and the Intrusion Detection sees only how connections start; each with a link to the page that fixes it</sub></td><td valign="top"><a href="screens/en/26-configuration-audit.png"><img src="screens/en/26-configuration-audit.png" alt="XGS: Configuration Audit on the second XGS 3300: a score of 68 of 100, six findings open and two accepted, searched for the three of medium weight: root may log in over SSH, an administrator logs in without a second factor, and the Intrusion Detection sees only how connections start; each with a link to the page that fixes it - English" width="100%"></a></td><td valign="top"><a href="screens/ar/26-configuration-audit.png"><img src="screens/ar/26-configuration-audit.png" alt="XGS: Configuration Audit on the second XGS 3300: a score of 68 of 100, six findings open and two accepted, searched for the three of medium weight: root may log in over SSH, an administrator logs in without a second factor, and the Intrusion Detection sees only how connections start; each with a link to the page that fixes it - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Who Is Online on the second XGS 3300: three guests of the captive portal and one IPsec tunnel, each with its user, its address and since when; OpenVPN and WireGuard not running</sub></td><td valign="top"><a href="screens/en/27-who-is-online.png"><img src="screens/en/27-who-is-online.png" alt="XGS: Who Is Online on the second XGS 3300: three guests of the captive portal and one IPsec tunnel, each with its user, its address and since when; OpenVPN and WireGuard not running - English" width="100%"></a></td><td valign="top"><a href="screens/ar/27-who-is-online.png"><img src="screens/ar/27-who-is-online.png" alt="XGS: Who Is Online on the second XGS 3300: three guests of the captive portal and one IPsec tunnel, each with its user, its address and since when; OpenVPN and WireGuard not running - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: File Types on the second XGS 3300: the Intrusion Detection in IPS mode with 41 rules, 119 matches today and 7 of them blocked; the seven file types, each with what is done and by what it is known - programs, documents with macros and Android packages blocked, scripts, archives and PDF documents logged, Office documents allowed</sub></td><td valign="top"><a href="screens/en/28-file-types.png"><img src="screens/en/28-file-types.png" alt="XGS: File Types on the second XGS 3300: the Intrusion Detection in IPS mode with 41 rules, 119 matches today and 7 of them blocked; the seven file types, each with what is done and by what it is known - programs, documents with macros and Android packages blocked, scripts, archives and PDF documents logged, Office documents allowed - English" width="100%"></a></td><td valign="top"><a href="screens/ar/28-file-types.png"><img src="screens/ar/28-file-types.png" alt="XGS: File Types on the second XGS 3300: the Intrusion Detection in IPS mode with 41 rules, 119 matches today and 7 of them blocked; the seven file types, each with what is done and by what it is known - programs, documents with macros and Android packages blocked, scripts, archives and PDF documents logged, Office documents allowed - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: File Types' Matches tab on the second XGS 3300: the files the rules matched, the newest first, each with its time, its type, what was done, its source, its destination and its name</sub></td><td valign="top"><a href="screens/en/28b-file-types-matches.png"><img src="screens/en/28b-file-types-matches.png" alt="XGS: File Types' Matches tab on the second XGS 3300: the files the rules matched, the newest first, each with its time, its type, what was done, its source, its destination and its name - English" width="100%"></a></td><td valign="top"><a href="screens/ar/28b-file-types-matches.png"><img src="screens/ar/28b-file-types-matches.png" alt="XGS: File Types' Matches tab on the second XGS 3300: the files the rules matched, the newest first, each with its time, its type, what was done, its source, its destination and its name - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Hotspot Policy on the second XGS 3300: one policy, in force for the zone Guest rooms: any destination, 20 Mbit/s down and 10 Mbit/s up for each client, and three clients logged in</sub></td><td valign="top"><a href="screens/en/29-hotspot-policy.png"><img src="screens/en/29-hotspot-policy.png" alt="XGS: Hotspot Policy on the second XGS 3300: one policy, in force for the zone Guest rooms: any destination, 20 Mbit/s down and 10 Mbit/s up for each client, and three clients logged in - English" width="100%"></a></td><td valign="top"><a href="screens/ar/29-hotspot-policy.png"><img src="screens/ar/29-hotspot-policy.png" alt="XGS: Hotspot Policy on the second XGS 3300: one policy, in force for the zone Guest rooms: any destination, 20 Mbit/s down and 10 Mbit/s up for each client, and three clients logged in - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Web Application Firewall on the second XGS 3300: the service running with the Core Rule Set 4.25.2 on port 8081, and three sites - a shop and a help desk blocking, a wiki in detection only - each with its host name and where it is</sub></td><td valign="top"><a href="screens/en/30-web-application-firewall.png"><img src="screens/en/30-web-application-firewall.png" alt="XGS: Web Application Firewall on the second XGS 3300: the service running with the Core Rule Set 4.25.2 on port 8081, and three sites - a shop and a help desk blocking, a wiki in detection only - each with its host name and where it is - English" width="100%"></a></td><td valign="top"><a href="screens/ar/30-web-application-firewall.png"><img src="screens/ar/30-web-application-firewall.png" alt="XGS: Web Application Firewall on the second XGS 3300: the service running with the Core Rule Set 4.25.2 on port 8081, and three sites - a shop and a help desk blocking, a wiki in detection only - each with its host name and where it is - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Web Application Firewall's Incidents tab on the second XGS 3300: what the rules found, the newest first - the site, the client, the request, whether it was blocked or only detected, with its score, and the rules' numbers</sub></td><td valign="top"><a href="screens/en/30b-web-application-firewall-incidents.png"><img src="screens/en/30b-web-application-firewall-incidents.png" alt="XGS: Web Application Firewall's Incidents tab on the second XGS 3300: what the rules found, the newest first - the site, the client, the request, whether it was blocked or only detected, with its score, and the rules' numbers - English" width="100%"></a></td><td valign="top"><a href="screens/ar/30b-web-application-firewall-incidents.png"><img src="screens/ar/30b-web-application-firewall-incidents.png" alt="XGS: Web Application Firewall's Incidents tab on the second XGS 3300: what the rules found, the newest first - the site, the client, the request, whether it was blocked or only detected, with its score, and the rules' numbers - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: OpenWISP on the second XGS 3300: its Settings tab, before a server is given: the server, its API token, the timeout, and the RADIUS clients</sub></td><td valign="top"><a href="screens/en/31-openwisp.png"><img src="screens/en/31-openwisp.png" alt="XGS: OpenWISP on the second XGS 3300: its Settings tab, before a server is given: the server, its API token, the timeout, and the RADIUS clients - English" width="100%"></a></td><td valign="top"><a href="screens/ar/31-openwisp.png"><img src="screens/ar/31-openwisp.png" alt="XGS: OpenWISP on the second XGS 3300: its Settings tab, before a server is given: the server, its API token, the timeout, and the RADIUS clients - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: PIM Multicast on the second XGS 3300: pimd running on two interfaces with this firewall as the rendezvous point, one group joined and its two routes, and no other PIM router next to it</sub></td><td valign="top"><a href="screens/en/32-pim-multicast.png"><img src="screens/en/32-pim-multicast.png" alt="XGS: PIM Multicast on the second XGS 3300: pimd running on two interfaces with this firewall as the rendezvous point, one group joined and its two routes, and no other PIM router next to it - English" width="100%"></a></td><td valign="top"><a href="screens/ar/32-pim-multicast.png"><img src="screens/ar/32-pim-multicast.png" alt="XGS: PIM Multicast on the second XGS 3300: pimd running on two interfaces with this firewall as the rendezvous point, one group joined and its two routes, and no other PIM router next to it - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: sFlow on the second XGS 3300: the counters of 19 interfaces sent every 20 seconds to one collector, the number each interface has there, and the settings</sub></td><td valign="top"><a href="screens/en/33-sflow.png"><img src="screens/en/33-sflow.png" alt="XGS: sFlow on the second XGS 3300: the counters of 19 interfaces sent every 20 seconds to one collector, the number each interface has there, and the settings - English" width="100%"></a></td><td valign="top"><a href="screens/ar/33-sflow.png"><img src="screens/ar/33-sflow.png" alt="XGS: sFlow on the second XGS 3300: the counters of 19 interfaces sent every 20 seconds to one collector, the number each interface has there, and the settings - Arabic" width="100%"></a></td></tr>
<tr><td valign="top"><sub>XGS: Clientless Access on the second XGS 3300: its Settings tab, before it is turned on: the name, where Guacamole is, the authentication servers, the one-time password required, the group, the networks allowed, the certificate, and when a sign-in is refused or ends</sub></td><td valign="top"><a href="screens/en/34-clientless-access.png"><img src="screens/en/34-clientless-access.png" alt="XGS: Clientless Access on the second XGS 3300: its Settings tab, before it is turned on: the name, where Guacamole is, the authentication servers, the one-time password required, the group, the networks allowed, the certificate, and when a sign-in is refused or ends - English" width="100%"></a></td><td valign="top"><a href="screens/ar/34-clientless-access.png"><img src="screens/ar/34-clientless-access.png" alt="XGS: Clientless Access on the second XGS 3300: its Settings tab, before it is turned on: the name, where Guacamole is, the authentication servers, the one-time password required, the group, the networks allowed, the certificate, and when a sign-in is refused or ends - Arabic" width="100%"></a></td></tr>
</table>

## The user guide

Each picture is there light and dark, as a wide window and as a phone show the page, in English and in
Arabic (`ar/`); `marks.json` says where its numbers stand. [npuforge.org](https://npuforge.org/docs/manual/)
chooses among them by the reader's screen. The moving ones are drawings made of the same photographs.

### manual/application-control/ (2)

| image | what it shows | used on |
|---|---|---|
| [applications.webp](manual/application-control/applications.webp) | The Applications tab: each program, its kind, and how many connections it had | [application-control.md](../manual/application-control.md) |
| [rules.webp](manual/application-control/rules.webp) | The Rules tab: two rules that block and one that only reports | [application-control.md](../manual/application-control.md) |

### manual/block-lists/ (4)

| image | what it shows | used on |
|---|---|---|
| [lists.webp](manual/block-lists/lists.webp) | The Lists tab: each list with its entries, and what it has blocked in both directions | [block-lists.md](../manual/block-lists.md) |
| [lookup.webp](manual/block-lists/lookup.webp) | The Lookup tab: an address was searched, and the list that holds it | [block-lists.md](../manual/block-lists.md) |
| [settings.webp](manual/block-lists/settings.webp) | The Settings tab: the address lists chosen, how often they are fetched, and the direction | [block-lists.md](../manual/block-lists.md) |
| [web-categories.webp](manual/block-lists/web-categories.webp) | The Web categories tab: three kinds chosen, and under them how many names a kind has and how much memory it takes | [block-lists.md](../manual/block-lists.md) |

### manual/clientless-access/ (2)

| image | what it shows | used on |
|---|---|---|
| [settings.webp](manual/clientless-access/settings.webp) | The page: the cards above say what is there and what is missing | [clientless-access.md](../manual/clientless-access.md) |
| [sign-ins.webp](manual/clientless-access/sign-ins.webp) | The Sign-ins tab: who signed in, from where, and who was refused | [clientless-access.md](../manual/clientless-access.md) |

### manual/configuration-audit/ (2)

| image | what it shows | used on |
|---|---|---|
| [accepted.webp](manual/configuration-audit/accepted.webp) | The Accepted tab: two findings, each with its reason | [configuration-audit.md](../manual/configuration-audit.md) |
| [findings.webp](manual/configuration-audit/findings.webp) | The Configuration Audit page: the score, and each finding with its severity and a way to its page | [configuration-audit.md](../manual/configuration-audit.md) |

### manual/fallback-crypto/ (1)

| image | what it shows | used on |
|---|---|---|
| [page.webp](manual/fallback-crypto/page.webp) | The Fallback Crypto page: the processor, the program in use, and the choice | [fallback-crypto.md](../manual/fallback-crypto.md) |

### manual/fan-control/ (2)

| image | what it shows | used on |
|---|---|---|
| [quiet.webp](manual/fan-control/quiet.webp) | The Settings tab with Board fan curve set to Quiet | [fan-control.md](../manual/fan-control.md) |
| [readings.webp](manual/fan-control/readings.webp) | The Readings tab: four cards, then a bar for each temperature with its lowest, mean and highest value | [fan-control.md](../manual/fan-control.md) |

### manual/file-types/ (2)

| image | what it shows | used on |
|---|---|---|
| [matches.webp](manual/file-types/matches.webp) | The Matches tab: each file that was seen, from where, and whether it was stopped | [file-types.md](../manual/file-types.md) |
| [types.webp](manual/file-types/types.webp) | The Types tab: seven kinds of files, and what is done with each | [file-types.md](../manual/file-types.md) |

### manual/front-panel/ (3)

| image | what it shows | used on |
|---|---|---|
| [buttons.webp](manual/front-panel/buttons.webp) | The Buttons tab: the drawing of the display with its four keys, and what each one does | [front-panel.md](../manual/front-panel.md) |
| [preview.webp](manual/front-panel/preview.webp) | The Preview tab: every screen of the rotation, as the display draws it | [front-panel.md](../manual/front-panel.md) |
| [settings.webp](manual/front-panel/settings.webp) | The Settings tab: the screens in the rotation, and the two lines of the message | [front-panel.md](../manual/front-panel.md) |

### manual/hardware-watchdog/ (1)

| image | what it shows | used on |
|---|---|---|
| [page.webp](manual/hardware-watchdog/page.webp) | The page: the watchdog is on, and the last restart was an ordinary one | [hardware-watchdog.md](../manual/hardware-watchdog.md) |

### manual/hotspot-policy/ (1)

| image | what it shows | used on |
|---|---|---|
| [policies.webp](manual/hotspot-policy/policies.webp) | The Policies page: one zone, with its destinations and the speed of each guest | [hotspot-policy.md](../manual/hotspot-policy.md) |

### manual/kernel-follower/ (1)

| image | what it shows | used on |
|---|---|---|
| [page.webp](manual/kernel-follower/page.webp) | The Kernel Follower page: the kernel running, the one of the next boot, and the drivers built for them | [kernel-follower.md](../manual/kernel-follower.md) |

### manual/link-health/ (3)

| image | what it shows | used on |
|---|---|---|
| [faceplate.webp](manual/link-health/faceplate.webp) | The Front panel tab: the appliance drawn, each socket in the colour of its verdict | [link-health.md](../manual/link-health.md) |
| [ports.webp](manual/link-health/ports.webp) | The Ports tab: four cards, then each port with its errors, its verdict and the reason | [link-health.md](../manual/link-health.md) |
| [settings.webp](manual/link-health/settings.webp) | The Settings tab: who is told, and from which count of errors | [link-health.md](../manual/link-health.md) |

### manual/network-report/ (3)

| image | what it shows | used on |
|---|---|---|
| [report.webp](manual/network-report/report.webp) | A report as it arrives in the mail | [network-report.md](../manual/network-report.md) |
| [schedules.webp](manual/network-report/schedules.webp) | The Schedules tab: four reports, each with how often it goes out, its time, the period it covers and its language | [network-report.md](../manual/network-report.md) |
| [settings.webp](manual/network-report/settings.webp) | The Settings tab: the name of the network, who gets the mail, and the mail server | [network-report.md](../manual/network-report.md) |

### manual/openwisp/ (1)

| image | what it shows | used on |
|---|---|---|
| [access-points.webp](manual/openwisp/access-points.webp) | The Access points tab: each one with its health, its settings and its clients | [openwisp.md](../manual/openwisp.md) |

### manual/pim-multicast/ (2)

| image | what it shows | used on |
|---|---|---|
| [interfaces.webp](manual/pim-multicast/interfaces.webp) | The Interfaces tab: the network of the cameras and the network of the televisions | [pim-multicast.md](../manual/pim-multicast.md) |
| [status.webp](manual/pim-multicast/status.webp) | The Status tab: the streams that run now, and who asked for them | [pim-multicast.md](../manual/pim-multicast.md) |

### manual/port-guard/ (2)

| image | what it shows | used on |
|---|---|---|
| [blocked-devices.webp](manual/port-guard/blocked-devices.webp) | The Blocked devices tab: three devices, each with its reason | [port-guard.md](../manual/port-guard.md) |
| [devices-seen.webp](manual/port-guard/devices-seen.webp) | The Devices seen tab: each device with its address and its maker, and a Block button | [port-guard.md](../manual/port-guard.md) |

### manual/quotas/ (2)

| image | what it shows | used on |
|---|---|---|
| [form.webp](manual/quotas/form.webp) | The form of a quota: for whom, how much, how long, and for which period | [quotas.md](../manual/quotas.md) |
| [quotas.webp](manual/quotas/quotas.webp) | The Quotas page: four cards, and for each device what it has used of its quota | [quotas.md](../manual/quotas.md) |

### manual/sflow/ (1)

| image | what it shows | used on |
|---|---|---|
| [page.webp](manual/sflow/page.webp) | The page: four cards, and below them the settings | [sflow.md](../manual/sflow.md) |

### manual/traffic-priority/ (2)

| image | what it shows | used on |
|---|---|---|
| [applied.webp](manual/traffic-priority/applied.webp) | The Applied tab: for each class its connections now, and its lane in the switch | [traffic-priority.md](../manual/traffic-priority.md) |
| [classes.webp](manual/traffic-priority/classes.webp) | The Classes tab: six classes, each with its traffic and its mark | [traffic-priority.md](../manual/traffic-priority.md) |

### manual/user-identity/ (3)

| image | what it shows | used on |
|---|---|---|
| [groups.webp](manual/user-identity/groups.webp) | The Groups tab: three groups, the table of each, and how many addresses are in it | [user-identity.md](../manual/user-identity.md) |
| [settings.webp](manual/user-identity/settings.webp) | The Settings tab: the domain controller, the directory and the time a name is kept | [user-identity.md](../manual/user-identity.md) |
| [users.webp](manual/user-identity/users.webp) | The Users tab: each address with the person seen on it last | [user-identity.md](../manual/user-identity.md) |

### manual/web-application-firewall/ (2)

| image | what it shows | used on |
|---|---|---|
| [incidents.webp](manual/web-application-firewall/incidents.webp) | The Incidents tab: each request that looked like an attack, and what was done with it | [web-application-firewall.md](../manual/web-application-firewall.md) |
| [sites.webp](manual/web-application-firewall/sites.webp) | The Sites tab: three sites, where each one stands, and what is done with an attack | [web-application-firewall.md](../manual/web-application-firewall.md) |

### manual/who-is-online/ (1)

| image | what it shows | used on |
|---|---|---|
| [page.webp](manual/who-is-online/page.webp) | The Who Is Online page: a card for each service, and under it the people connected now | [who-is-online.md](../manual/who-is-online.md) |

### manual/xgs-about/ (2)

| image | what it shows | used on |
|---|---|---|
| [contact.webp](manual/xgs-about/contact.webp) | The Contact tab: where a question, a fault, a security problem and a rights holder go | [xgs-about.md](../manual/xgs-about.md) |
| [releases.webp](manual/xgs-about/releases.webp) | The Releases tab: the installed release at the top, with its changes, and the older ones folded under it | [xgs-about.md](../manual/xgs-about.md) |

### manual/xgs-boot-records/ (3)

| image | what it shows | used on |
|---|---|---|
| [lines.webp](manual/xgs-boot-records/lines.webp) | Every line of one start, with a search | [xgs-boot-records.md](../manual/xgs-boot-records.md) |
| [page.webp](manual/xgs-boot-records/page.webp) | The Boot Records page: four cards, then a row for each start with its result, its time and its stages | [xgs-boot-records.md](../manual/xgs-boot-records.md) |
| [stages.webp](manual/xgs-boot-records/stages.webp) | The stages of one start, each with its result and its time | [xgs-boot-records.md](../manual/xgs-boot-records.md) |

### manual/xgs-certificate-import/ (1)

| image | what it shows | used on |
|---|---|---|
| [page.webp](manual/xgs-certificate-import/page.webp) | The Certificate Import page: a file chosen, and the certificates read from it | [xgs-certificate-import.md](../manual/xgs-certificate-import.md) |

### manual/xgs-coprocessor-ping/ (1)

| image | what it shows | used on |
|---|---|---|
| [page.webp](manual/xgs-coprocessor-ping/page.webp) | The Coprocessor Ping page: the firewall's own address on the inner line, and three answers | [xgs-coprocessor-ping.md](../manual/xgs-coprocessor-ping.md) |

### manual/xgs-flows/ (3)

| image | what it shows | used on |
|---|---|---|
| [ask-return.webp](manual/xgs-flows/ask-return.webp) | The question before a connection goes back to the firewall: it is forwarded there from now on, until it closes | [xgs-flows.md](../manual/xgs-flows.md) |
| [left.webp](manual/xgs-flows/left.webp) | The lower table: the connections that left hardware, when, and what the firewall says of them now | [xgs-flows.md](../manual/xgs-flows.md) |
| [page.webp](manual/xgs-flows/page.webp) | The Offloaded Flows page: six cards, then a row for each connection in hardware | [xgs-flows.md](../manual/xgs-flows.md) |

### manual/xgs-ipsec/ (3)

| image | what it shows | used on |
|---|---|---|
| [associations.webp](manual/xgs-ipsec/associations.webp) | The Associations tab: a row for each direction of each tunnel, and who encrypts it | [xgs-ipsec.md](../manual/xgs-ipsec.md) |
| [profile.webp](manual/xgs-ipsec/profile.webp) | The Encryption profile tab: each connection with its proposals, and who would encrypt each one | [xgs-ipsec.md](../manual/xgs-ipsec.md) |
| [status.webp](manual/xgs-ipsec/status.webp) | The Status tab of XGS: IPsec: the engine on, the associations in it, how many were installed since the boot, and how many it did not take | [xgs-ipsec.md](../manual/xgs-ipsec.md) |

### manual/xgs-logs/ (3)

| image | what it shows | used on |
|---|---|---|
| [coprocessor-console.webp](manual/xgs-logs/coprocessor-console.webp) | XGS: Coprocessor Console with a search for eth0: the coprocessor's own link comes up after a start | [xgs-logs.md](../manual/xgs-logs.md) |
| [coprocessor-log.webp](manual/xgs-logs/coprocessor-log.webp) | XGS: Coprocessor Log at Informational, with a search for Link: when a port's link came and went | [xgs-logs.md](../manual/xgs-logs.md) |
| [log-file.webp](manual/xgs-logs/log-file.webp) | XGS: Log File: the search field, the choice of severity, the choice of time, and the lines | [xgs-logs.md](../manual/xgs-logs.md) |

### manual/xgs-overview/ (7)

| image | what it shows | used on |
|---|---|---|
| [cards.webp](manual/xgs-overview/cards.webp) | The top of the Overview: the front panel drawn port by port, a green light where there is a link, and the cards under it with their numbers | [xgs-overview.md](../manual/xgs-overview.md) |
| [coprocessor.webp](manual/xgs-overview/coprocessor.webp) | The Coprocessor tab: eight cards for its software, memory and watchdog, then its software, its chips and its eMMC | [xgs-overview.md](../manual/xgs-overview.md) |
| [counters.webp](manual/xgs-overview/counters.webp) | The Datapath counters tab: the driver's counters with what each counts, and the coprocessor's own under them | [xgs-overview.md](../manual/xgs-overview.md) |
| [fastpath.webp](manual/xgs-overview/fastpath.webp) | The table of what the coprocessor forwarded, what it handed over, and each reason for which a connection stayed with the firewall | [xgs-overview.md](../manual/xgs-overview.md) |
| [graphs.webp](manual/xgs-overview/graphs.webp) | The Graphs tab: the coprocessor's load, its memory in use and the connections in hardware over seven days | [xgs-overview.md](../manual/xgs-overview.md) |
| [link.webp](manual/xgs-overview/link.webp) | The Coprocessor link table: the board, the driver, the coprocessor's own Linux, and the fast path answering | [xgs-overview.md](../manual/xgs-overview.md) |
| [recommended.webp](manual/xgs-overview/recommended.webp) | The box with the recommended settings: what differs on this appliance, and the two ways to answer | [xgs-overview.md](../manual/xgs-overview.md) |

### manual/xgs-ports/ (4)

| image | what it shows | used on |
|---|---|---|
| [ask-cycle.webp](manual/xgs-ports/ask-cycle.webp) | The question before a power cycle: a device the port powers restarts | [xgs-ports.md](../manual/xgs-ports.md) |
| [counters.webp](manual/xgs-ports/counters.webp) | The Counters tab: for each port what it received and sent, what arrived damaged, and what was dropped | [xgs-ports.md](../manual/xgs-ports.md) |
| [poe.webp](manual/xgs-ports/poe.webp) | The Power over Ethernet tab: a row for each port with its power, and the buttons that switch it | [xgs-ports.md](../manual/xgs-ports.md) |
| [ports.webp](manual/xgs-ports/ports.webp) | The Ports tab: five cards, then a row for each port with its link, assignment, address and speed | [xgs-ports.md](../manual/xgs-ports.md) |

### manual/xgs-problem-reports/ (3)

| image | what it shows | used on |
|---|---|---|
| [page.webp](manual/xgs-problem-reports/page.webp) | The Problem Reports page: four cards, the setting for sending, and the list of reports | [xgs-problem-reports.md](../manual/xgs-problem-reports.md) |
| [report-a-problem.webp](manual/xgs-problem-reports/report-a-problem.webp) | Report a problem: which part, a title, and what happened | [xgs-problem-reports.md](../manual/xgs-problem-reports.md) |
| [what-is-sent.webp](manual/xgs-problem-reports/what-is-sent.webp) | What is sent: what happened, the evidence and the appliance, with every address replaced | [xgs-problem-reports.md](../manual/xgs-problem-reports.md) |

### manual/xgs-settings/ (4)

| image | what it shows | used on |
|---|---|---|
| [acceleration.webp](manual/xgs-settings/acceleration.webp) | The Acceleration tab: the four tabs, the state of the coprocessor now, a setting with its help opened, and the Apply button | [xgs-settings.md](../manual/xgs-settings.md) |
| [hardware.webp](manual/xgs-settings/hardware.webp) | The Hardware tab: the flow table, the switch chip, the watchdog, the coprocessor's guards and the line's | [xgs-settings.md](../manual/xgs-settings.md) |
| [ipsec.webp](manual/xgs-settings/ipsec.webp) | The IPsec tab: the engine, the tunnels' outbound connections, and two settings for the tunnels themselves | [xgs-settings.md](../manual/xgs-settings.md) |
| [security.webp](manual/xgs-settings/security.webp) | The Security tab: what is cut, what is inspected, and what is watched | [xgs-settings.md](../manual/xgs-settings.md) |

### manual/xgs-transceivers/ (1)

| image | what it shows | used on |
|---|---|---|
| [page.webp](manual/xgs-transceivers/page.webp) | The Transceivers page: four cards, then a row for each cage with its module, temperature and light | [xgs-transceivers.md](../manual/xgs-transceivers.md) |

### manual/xgs-updates/ (20)

| image | what it shows | used on |
|---|---|---|
| [ask-main.webp](manual/xgs-updates/ask-main.webp) | The question before the Test channel: use it on an appliance you can reach, not on one in service | [xgs-updates.md](../manual/xgs-updates.md) |
| [ask-plugin.webp](manual/xgs-updates/ask-plugin.webp) | The question before a plugin's update: the web GUI restarts while it runs | [xgs-updates.md](../manual/xgs-updates.md) |
| [ask-reboot.webp](manual/xgs-updates/ask-reboot.webp) | The question before the reboot: traffic stops until the firewall is back, a few minutes | [xgs-updates.md](../manual/xgs-updates.md) |
| [ask-update.webp](manual/xgs-updates/ask-update.webp) | The question before an update: the driver that is running stays until the next boot, so the firewall keeps forwarding | [xgs-updates.md](../manual/xgs-updates.md) |
| [changes.webp](manual/xgs-updates/changes.webp) | The What changed tab: the date, the release and the change on each line, and their number beside the tab's name | [xgs-updates.md](../manual/xgs-updates.md) |
| [check-failed.webp](manual/xgs-updates/check-failed.webp) | A check that failed: could not reach GitHub, in the Latest row | [xgs-updates.md](../manual/xgs-updates.md) |
| [coprocessor.webp](manual/xgs-updates/coprocessor.webp) | The Coprocessor tab: the versions the coprocessor runs, and that its boot loader matches | [xgs-updates.md](../manual/xgs-updates.md) |
| [done.webp](manual/xgs-updates/done.webp) | The update is done in 1:39 and waits for a reboot: Reboot now stands beside the sentence that says so | [xgs-updates.md](../manual/xgs-updates.md) |
| [failed.webp](manual/xgs-updates/failed.webp) | An update that stopped at Download: the reason in red, and the step it stopped at | [xgs-updates.md](../manual/xgs-updates.md) |
| [log.webp](manual/xgs-updates/log.webp) | The Installer log: the signature, the archive's size and SHA-256, every part the installer put in place, and the plugins | [xgs-updates.md](../manual/xgs-updates.md) |
| [main.webp](manual/xgs-updates/main.webp) | The Status tab on the Test channel: an amber sentence under the choice, and six changes offered | [xgs-updates.md](../manual/xgs-updates.md) |
| [move.svg](manual/xgs-updates/move-dark.svg) | An update from start to end, moving: the mouse presses Check for updates, opens What changed, presses Update and confirms; the bar fills through its six steps and the plugins after them; Reboot now is pressed, and after the boot the page reads Installed, and loaded by the boot since | [xgs-updates.md](../manual/xgs-updates.md) |
| [page.webp](manual/xgs-updates/page.webp) | XGS: Updates as it opens: the menu entry, the five tabs, and the two buttons under the table | [xgs-updates.md](../manual/xgs-updates.md) |
| [plugin-install.webp](manual/xgs-updates/plugin-install.webp) | os-sflow is not installed: its row offers Install | [xgs-updates.md](../manual/xgs-updates.md) |
| [plugin-running.webp](manual/xgs-updates/plugin-running.webp) | os-watchdog being updated: its own bar and steps under its row, its clock and the installer's last line | [xgs-updates.md](../manual/xgs-updates.md) |
| [plugins-all.webp](manual/xgs-updates/plugins-all.webp) | Update all at work: a bar for the whole above the list, and a bar under the plugin in hand | [xgs-updates.md](../manual/xgs-updates.md) |
| [plugins.webp](manual/xgs-updates/plugins.webp) | The Plugins tab: six plugins with a newer release, their Update buttons, and the two buttons under the list | [xgs-updates.md](../manual/xgs-updates.md) |
| [running-plugins.webp](manual/xgs-updates/running-plugins.webp) | The last step: the driver's part is done, and the second of five plugins is being updated | [xgs-updates.md](../manual/xgs-updates.md) |
| [running.webp](manual/xgs-updates/running.webp) | An update at work: the bar at 34 percent, two of six steps done, the third in hand with its clock | [xgs-updates.md](../manual/xgs-updates.md) |
| [status.webp](manual/xgs-updates/status.webp) | The Status tab with its nine parts numbered | [xgs-updates.md](../manual/xgs-updates.md) |

## Hardware

### hardware/bench/ - The bench the appliances are measured on (2)

<table>
<tr>
<td width="25%" valign="top"><a href="hardware/bench/desk-2026-10-22.jpg"><img src="hardware/bench/desk-2026-10-22.jpg" alt="The bench where they are taken, 2026-10-22: the driver's code on one screen, a run of the measurements on the other, and below them the XGS 136, opened, and the XGS 3300" width="100%"></a><br><sub>The bench where they are taken, 2026-10-22: the driver's code on one screen, a run of the measurements on the other, and below them the XGS 136, opened, and the XGS 3300</sub></td>
<td width="25%" valign="top"><a href="hardware/bench/three-appliances-2026-10-17.jpg"><img src="hardware/bench/three-appliances-2026-10-17.jpg" alt="The bench: the XGS 136 at the top, the second XGS 3300 in the middle with its 4x10G module, the first XGS 3300 at the bottom" width="100%"></a><br><sub>The bench: the XGS 136 at the top, the second XGS 3300 in the middle with its 4x10G module, the first XGS 3300 at the bottom</sub></td>
</tr>
</table>

### hardware/xg330/ - The XG 330, where the story starts (1)

<table>
<tr>
<td width="25%" valign="top"><a href="hardware/xg330/xg330-front.jpg"><img src="hardware/xg330/xg330-front.jpg" alt="xg330-front.jpg" width="100%"></a><br><sub>xg330-front.jpg</sub></td>
</tr>
</table>

### hardware/xgs136/ - The XGS 136: the board, its parts, and the USB adapter that kept it reachable (24)

<table>
<tr>
<td width="25%" valign="top"><a href="hardware/xgs136/88e6193x.jpg"><img src="hardware/xgs136/88e6193x.jpg" alt="The 88E6193X" width="100%"></a><br><sub>The 88E6193X</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/88f8215.jpg"><img src="hardware/xgs136/88f8215.jpg" alt="The second Marvell part" width="100%"></a><br><sub>The second Marvell part</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/aqr412c.jpg"><img src="hardware/xgs136/aqr412c.jpg" alt="The AQR412C" width="100%"></a><br><sub>The AQR412C</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/bios.jpg"><img src="hardware/xgs136/bios.jpg" alt="The BIOS flash and the serial label" width="100%"></a><br><sub>The BIOS flash and the serial label</sub></td>
</tr>
<tr>
<td width="25%" valign="top"><a href="hardware/xgs136/bios1-mx25u6432f.jpg"><img src="hardware/xgs136/bios1-mx25u6432f.jpg" alt="BIOS1, the host's SPI flash, photographed by FazlyMR" width="100%"></a><br><sub>BIOS1, the host's SPI flash, photographed by FazlyMR</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/board-map.svg"><img src="hardware/xgs136/board-map.svg" alt="The XGS 136, part by part" width="100%"></a><br><sub>The XGS 136, part by part</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/bottom.jpg"><img src="hardware/xgs136/bottom.jpg" alt="The XGS 136 from below" width="100%"></a><br><sub>The XGS 136 from below</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/channels.svg"><img src="hardware/xgs136/channels.svg" alt="What reaches the XGS 136's coprocessor, and from where" width="100%"></a><br><sub>What reaches the XGS 136's coprocessor, and from where</sub></td>
</tr>
<tr>
<td width="25%" valign="top"><a href="hardware/xgs136/cn8-jp11.jpg"><img src="hardware/xgs136/cn8-jp11.jpg" alt="CN8, JP11 and a flash" width="100%"></a><br><sub>CN8, JP11 and a flash</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/cn9130.jpg"><img src="hardware/xgs136/cn9130.jpg" alt="The CN9130" width="100%"></a><br><sub>The CN9130</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/ddr4-jp12.jpg"><img src="hardware/xgs136/ddr4-jp12.jpg" alt="DDR4 and JP12" width="100%"></a><br><sub>DDR4 and JP12</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/emmc.jpg"><img src="hardware/xgs136/emmc.jpg" alt="The eMMC" width="100%"></a><br><sub>The eMMC</sub></td>
</tr>
<tr>
<td width="25%" valign="top"><a href="hardware/xgs136/j1-leds.jpg"><img src="hardware/xgs136/j1-leds.jpg" alt="J1, J2 and the LEDs" width="100%"></a><br><sub>J1, J2 and the LEDs</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/label.jpg"><img src="hardware/xgs136/label.jpg" alt="The assembly label" width="100%"></a><br><sub>The assembly label</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/nct6779d.jpg"><img src="hardware/xgs136/nct6779d.jpg" alt="The Nuvoton NCT6779D" width="100%"></a><br><sub>The Nuvoton NCT6779D</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/pd69104.jpg"><img src="hardware/xgs136/pd69104.jpg" alt="The PoE controller" width="100%"></a><br><sub>The PoE controller</sub></td>
</tr>
<tr>
<td width="25%" valign="top"><a href="hardware/xgs136/port-chain.svg"><img src="hardware/xgs136/port-chain.svg" alt="The XGS 136's fourteen front ports, end to end" width="100%"></a><br><sub>The XGS 136's fourteen front ports, end to end</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/ryzen.jpg"><img src="hardware/xgs136/ryzen.jpg" alt="The host CPU" width="100%"></a><br><sub>The host CPU</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/top-annotated.jpg"><img src="hardware/xgs136/top-annotated.jpg" alt="The XGS 136 from above, with its parts numbered" width="100%"></a><br><sub>The XGS 136 from above, with its parts numbered</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/top.jpg"><img src="hardware/xgs136/top.jpg" alt="The XGS 136 from above" width="100%"></a><br><sub>The XGS 136 from above</sub></td>
</tr>
<tr>
<td width="25%" valign="top"><a href="hardware/xgs136/trs213.jpg"><img src="hardware/xgs136/trs213.jpg" alt="The RS-232 transceiver" width="100%"></a><br><sub>The RS-232 transceiver</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/u12-mx25l3233f.jpg"><img src="hardware/xgs136/u12-mx25l3233f.jpg" alt="U12, the coprocessor's SPI flash, photographed by FazlyMR" width="100%"></a><br><sub>U12, the coprocessor's SPI flash, photographed by FazlyMR</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/usb-adapter-label.jpg"><img src="hardware/xgs136/usb-adapter-label.jpg" alt="Its label: WL-NWU330GCA, Rev.a, the serial number pixelated" width="100%"></a><br><sub>Its label: WL-NWU330GCA, Rev.a, the serial number pixelated</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs136/usb-adapter-top.jpg"><img src="hardware/xgs136/usb-adapter-top.jpg" alt="The WAVLINK WL-NWU330GCA USB to 2.5G Ethernet adapter" width="100%"></a><br><sub>The WAVLINK WL-NWU330GCA USB to 2.5G Ethernet adapter</sub></td>
</tr>
</table>

### hardware/xgs3300/ - The XGS 3300: the board, its parts and its front panel (16)

<table>
<tr>
<td width="25%" valign="top"><a href="hardware/xgs3300/amd-v1780b.jpg"><img src="hardware/xgs3300/amd-v1780b.jpg" alt="The host CPU" width="100%"></a><br><sub>The host CPU</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs3300/board-map.svg"><img src="hardware/xgs3300/board-map.svg" alt="The XGS 3300, part by part" width="100%"></a><br><sub>The XGS 3300, part by part</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs3300/fail-to-wire-relays.jpg"><img src="hardware/xgs3300/fail-to-wire-relays.jpg" alt="The bypass relays" width="100%"></a><br><sub>The bypass relays</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs3300/front-panel-chain.svg"><img src="hardware/xgs3300/front-panel-chain.svg" alt="The front panel, end to end" width="100%"></a><br><sub>The front panel, end to end</sub></td>
</tr>
<tr>
<td width="25%" valign="top"><a href="hardware/xgs3300/front-panel-controller.jpg"><img src="hardware/xgs3300/front-panel-controller.jpg" alt="The GIFAR bridge on the front panel board" width="100%"></a><br><sub>The GIFAR bridge on the front panel board</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs3300/i210-management-nic.jpg"><img src="hardware/xgs3300/i210-management-nic.jpg" alt="The Intel i210" width="100%"></a><br><sub>The Intel i210</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs3300/inside-numbered.jpg"><img src="hardware/xgs3300/inside-numbered.jpg" alt="The XGS 3300 opened, with its parts numbered" width="100%"></a><br><sub>The XGS 3300 opened, with its parts numbered</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs3300/juart1-rs232.jpg"><img src="hardware/xgs3300/juart1-rs232.jpg" alt="JUART1 and its transceiver" width="100%"></a><br><sub>JUART1 and its transceiver</sub></td>
</tr>
<tr>
<td width="25%" valign="top"><a href="hardware/xgs3300/lattice-cpld.jpg"><img src="hardware/xgs3300/lattice-cpld.jpg" alt="The Lattice device" width="100%"></a><br><sub>The Lattice device</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs3300/marvell-88x5113.jpg"><img src="hardware/xgs3300/marvell-88x5113.jpg" alt="The 88X5113 PHY" width="100%"></a><br><sub>The 88X5113 PHY</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs3300/ncb-xg330d.jpg"><img src="hardware/xgs3300/ncb-xg330d.jpg" alt="NCB-XG330D" width="100%"></a><br><sub>NCB-XG330D</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs3300/octeon-tx-cn8365.jpg"><img src="hardware/xgs3300/octeon-tx-cn8365.jpg" alt="The OCTEON TX coprocessor" width="100%"></a><br><sub>The OCTEON TX coprocessor</sub></td>
</tr>
<tr>
<td width="25%" valign="top"><a href="hardware/xgs3300/service-headers.jpg"><img src="hardware/xgs3300/service-headers.jpg" alt="The service headers" width="100%"></a><br><sub>The service headers</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs3300/service-headers.svg"><img src="hardware/xgs3300/service-headers.svg" alt="What each header is and what it takes" width="100%"></a><br><sub>What each header is and what it takes</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs3300/xgs3300-inside-annotated.jpg"><img src="hardware/xgs3300/xgs3300-inside-annotated.jpg" alt="The XGS 3300 opened" width="100%"></a><br><sub>The XGS 3300 opened</sub></td>
<td width="25%" valign="top"><a href="hardware/xgs3300/xgs3300-inside.jpg"><img src="hardware/xgs3300/xgs3300-inside.jpg" alt="Inside the appliance" width="100%"></a><br><sub>Inside the appliance</sub></td>
</tr>
</table>

## Measurements

Each folder holds one measurement's photographs - the windows the runs were taken in, as they
finished - and is named after the page that tables them.

### measurements/agent-silent-2026-12-29/ (1)

The page: [agent-silent-2026-12-29.md](../measurements/agent-silent-2026-12-29.md).

| image | what it shows | used on |
|---|---|---|
| [136.png](measurements/agent-silent-2026-12-29/136.png) | The XGS 136's own records: with the driver as it was a start of 1,756 seconds that is called passed and ends with 0 of 14 ports up; with the driver as it is now one of 98.7 seconds that is called failed with the reason, and 14 of 14 ports up three seconds after the agent answered; healthy starts of 77.2 and 77.5 seconds | [agent-silent-2026-12-29.md](../measurements/agent-silent-2026-12-29.md) |

### measurements/anomaly-136-2026-10-19/ (1)

| image | what it shows | used on |
|---|---|---|
| [01-xgs136-unusual-traffic.png](measurements/anomaly-136-2026-10-19/01-xgs136-unusual-traffic.png) | The XGS 136: the port scan, the sweep and a stream in hardware, all reported | [anomaly-2026-10-19.md](../measurements/anomaly-2026-10-19.md) |

### measurements/anomaly-2026-10-19/ (3)

The page: [anomaly-2026-10-19.md](../measurements/anomaly-2026-10-19.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs3300-scan-sweep-volume.png](measurements/anomaly-2026-10-19/01-xgs3300-scan-sweep-volume.png) | Run 1: the port scan and the volume reported, the sweep missed | [anomaly-2026-10-19.md](../measurements/anomaly-2026-10-19.md) |
| [02-xgs3300-readings-every-ten-seconds.png](measurements/anomaly-2026-10-19/02-xgs3300-readings-every-ten-seconds.png) | Run 2: readings every ten seconds - the port scan, the sweep and the volume, all reported | [anomaly-2026-10-19.md](../measurements/anomaly-2026-10-19.md) |
| [03-xgs3300-log-page.png](measurements/anomaly-2026-10-19/03-xgs3300-log-page.png) | XGS: Log File filtered on xgs-anomaly: the scans, the sweep and the volumes of both runs | [anomaly-2026-10-19.md](../measurements/anomaly-2026-10-19.md) |

### measurements/behind-a-bridge-2027-01-01/ (3)

The page: [behind-a-bridge-2027-01-01.md](../measurements/behind-a-bridge-2027-01-01.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs136-before-and-after.png](measurements/behind-a-bridge-2027-01-01/01-xgs136-before-and-after.png) | The runs on the XGS 136, the driver of 1.0.0-beta.1 beside the driver of this change: a machine that goes to the other port of its bridge, five networks, five files | [behind-a-bridge-2027-01-01.md](../measurements/behind-a-bridge-2027-01-01.md) |
| [02-xgs3300-and-a-call.png](measurements/behind-a-bridge-2027-01-01/02-xgs3300-and-a-call.png) | Runs on the XGS 3300 with the driver of 1.0.0-beta.1, in hardware, by the host and with the machine's network in Never offloaded, and the call on the XGS 136 with both drivers | [behind-a-bridge-2027-01-01.md](../measurements/behind-a-bridge-2027-01-01.md) |
| [03-xgs3300-with-the-change.png](measurements/behind-a-bridge-2027-01-01/03-xgs3300-with-the-change.png) | The same on the XGS 3300 with both drivers: how long nothing reaches the machine | [behind-a-bridge-2027-01-01.md](../measurements/behind-a-bridge-2027-01-01.md) |

### measurements/bench-2026-10-17/ (16)

The page: [bench-2026-10-17.md](../measurements/bench-2026-10-17.md).

| image | what it shows | used on |
|---|---|---|
| [01-clear-pc-to-old3300.png](measurements/bench-2026-10-17/01-clear-pc-to-old3300.png) | clear text, PC to the first XGS 3300, one stream: 1.85 Gbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [02-clear-old3300-to-pc.png](measurements/bench-2026-10-17/02-clear-old3300-to-pc.png) | clear text, the first XGS 3300 to the PC, one stream: 3.00 Gbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [03-clear-pc-to-old3300-p4.png](measurements/bench-2026-10-17/03-clear-pc-to-old3300-p4.png) | clear text, PC to the first XGS 3300, four streams: 2.68 Gbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [04-clear-old3300-to-pc-p4.png](measurements/bench-2026-10-17/04-clear-old3300-to-pc-p4.png) | clear text, the first XGS 3300 to the PC, four streams: 4.60 Gbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [05-clear-pc-to-136.png](measurements/bench-2026-10-17/05-clear-pc-to-136.png) | clear text, PC to the XGS 136 before issue 415: 18.3 Mbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [06-clear-136-to-pc.png](measurements/bench-2026-10-17/06-clear-136-to-pc.png) | clear text, the XGS 136 to the PC before issue 415: 347 Mbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [20-ipsec-sw-pc-to-old3300.png](measurements/bench-2026-10-17/20-ipsec-sw-pc-to-old3300.png) | IPsec, the second 3300 in software, PC to the first XGS 3300: 1.25 Gbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [21-ipsec-sw-old3300-to-pc.png](measurements/bench-2026-10-17/21-ipsec-sw-old3300-to-pc.png) | IPsec, the second 3300 in software, the first XGS 3300 to the PC: 2.73 Gbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [22-ipsec-new-sw-136-hw-pc-to-136.png](measurements/bench-2026-10-17/22-ipsec-new-sw-136-hw-pc-to-136.png) | IPsec, the second 3300 in software and the 136 in hardware, PC to the XGS 136: 668 Mbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [23-ipsec-new-sw-136-hw-136-to-pc.png](measurements/bench-2026-10-17/23-ipsec-new-sw-136-hw-136-to-pc.png) | IPsec, the second 3300 in software and the 136 in hardware, the XGS 136 to the PC: 893 Mbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [30-ipsec-hw-pc-to-old3300.png](measurements/bench-2026-10-17/30-ipsec-hw-pc-to-old3300.png) | IPsec in hardware, PC to the first XGS 3300: 1.85 Gbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [31-ipsec-hw-old3300-to-pc.png](measurements/bench-2026-10-17/31-ipsec-hw-old3300-to-pc.png) | IPsec in hardware, the first XGS 3300 to the PC: 2.42 Gbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [32-ipsec-hw-pc-to-old3300-p4.png](measurements/bench-2026-10-17/32-ipsec-hw-pc-to-old3300-p4.png) | IPsec in hardware, PC to the first XGS 3300, four streams: 2.01 Gbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [33-ipsec-hw-old3300-to-pc-p4.png](measurements/bench-2026-10-17/33-ipsec-hw-old3300-to-pc-p4.png) | IPsec in hardware, the first XGS 3300 to the PC, four streams: 2.58 Gbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [34-ipsec-hw-pc-to-136.png](measurements/bench-2026-10-17/34-ipsec-hw-pc-to-136.png) | IPsec in hardware, PC to the XGS 136: 902 Mbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |
| [35-ipsec-hw-136-to-pc.png](measurements/bench-2026-10-17/35-ipsec-hw-136-to-pc.png) | IPsec in hardware, the XGS 136 to the PC: 893 Mbit/s | [bench-2026-10-17.md](../measurements/bench-2026-10-17.md) |

### measurements/boot-screen-2026-12-18/ (3)

The page: [boot-screen-2026-12-18.md](../measurements/boot-screen-2026-12-18.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs3300-stages.png](measurements/boot-screen-2026-12-18/01-xgs3300-stages.png) | The second XGS 3300's serial console at 15:47 UTC: XGS 3300 - OCTEON TX; eight stages, each PASS; under the coprocessor's, OCTEON TX, taken up again once: front ports ready after 216s; boot done in 4 min 8 s | [boot-screen-2026-12-18.md](../measurements/boot-screen-2026-12-18.md) |
| [02-xgs136-stages.png](measurements/boot-screen-2026-12-18/02-xgs136-stages.png) | The XGS 136's serial console at 15:47 UTC: the heading XGS image - based on OPNsense 26.7, XGS 136 - ARMADA; eight stages, each PASS, the coprocessor's in 45.2 s; boot done in 74.4 s, 8 PASS, kept in XGS: Boot Records, and the credit line | [boot-screen-2026-12-18.md](../measurements/boot-screen-2026-12-18.md) |
| [03-xgs3300-altered-copy.png](measurements/boot-screen-2026-12-18/03-xgs3300-altered-copy.png) | The second XGS 3300's serial console at 15:57 UTC, with the credit line changed: the bring-up's own lines one after another, from loaded /boot/modules/octep.ko to the coprocessor taken as gone and taken up again, then the login prompt; no stage drawn | [boot-screen-2026-12-18.md](../measurements/boot-screen-2026-12-18.md) |

### measurements/boot-series-676-2026-10-25/ (2)

The page: [boot-series-676-2026-10-25.md](../measurements/boot-series-676-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-sfos21-20-boots.png](measurements/boot-series-676-2026-10-25/01-sfos21-20-boots.png) | Twenty boots of the XGS 136 from 12:45 to 13:41 UTC: each with Port1's link active, one address, the gateway answering five of five pings, five to seven frames more in, and the network agent's failures at 0; twenty of twenty received on Port1 | [boot-series-676-2026-10-25.md](../measurements/boot-series-676-2026-10-25.md) |
| [02-sfos21-every-boot.png](measurements/boot-series-676-2026-10-25/02-sfos21-every-boot.png) | The whole log: the ten boots from 12:14 to 12:41 UTC, run before the photographed twenty and not photographed while they ran, then the twenty - thirty boots, every one receiving on Port1 | [boot-series-676-2026-10-25.md](../measurements/boot-series-676-2026-10-25.md) |

### measurements/bridged-2026-10-24/ (14)

The page: [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-before-bridge-no-address.png](measurements/bridged-2026-10-24/01-3300-before-bridge-no-address.png) | Before: the bridge with no address - both directions given the WAN's gateway as their next hop, nothing reached the XGS 136 | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [02-3300-before-bridge-with-address.png](measurements/bridged-2026-10-24/02-3300-before-bridge-with-address.png) | Before: the bridge with an address - delivered, but every frame from the bridge's MAC with its TTL lowered, both ways | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [03-3300-after-bridge-no-address.png](measurements/bridged-2026-10-24/03-3300-after-bridge-no-address.png) | After: the bridge with no address - made bridged, each direction out of the other's port, the frames from the sender's MAC with TTL 64 both ways | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [04-3300-after-bridge-with-address.png](measurements/bridged-2026-10-24/04-3300-after-bridge-with-address.png) | After: the bridge with an address - bridged the same way | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [05-3300-after-ipv6.png](measurements/bridged-2026-10-24/05-3300-after-ipv6.png) | After: IPv6 across the bridge - bridged, the hop limit 64 both ways | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [06-3300-after-routed-through-the-members.png](measurements/bridged-2026-10-24/06-3300-after-routed-through-the-members.png) | After: a connection the XGS 3300 routes through the same two member ports - still routed, its frames from the ports' own MACs with the TTL lowered | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [07-3300-after-bridge-flows-off.png](measurements/bridged-2026-10-24/07-3300-after-bridge-flows-off.png) | After, dp.bridge_flows 0: nothing in hardware, the host's bridge carries the connection | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [08-136-before.png](measurements/bridged-2026-10-24/08-136-before.png) | Before: the XGS 136's bridge carried every frame of the connection itself | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [09-136-after.png](measurements/bridged-2026-10-24/09-136-after.png) | After: both of iperf3's connections made bridged, the frames from the PC's own MAC with its TTL, the host's bridge taking a fraction of them | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [10-136-after-bridge-flows-off.png](measurements/bridged-2026-10-24/10-136-after-bridge-flows-off.png) | After, flow.bridge_flows 0: the host's bridge carries the connection, as before | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [11-136-after-state-killed.png](measurements/bridged-2026-10-24/11-136-after-state-killed.png) | The XGS 136: two connections in the table, their four states killed at second 6, none three seconds later, the stream at 0 | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [12-3300-after-state-killed.png](measurements/bridged-2026-10-24/12-3300-after-state-killed.png) | The XGS 3300: the connection in hardware, its four states killed at second 6, out of hardware three seconds later, the stream at 0 | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [13-3300-give-backs-bridged-and-routed.png](measurements/bridged-2026-10-24/13-3300-give-backs-bridged-and-routed.png) | Give-backs at 1,500-byte frames: a bridged stream and a routed one, each revived 22 times in ten seconds | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |
| [14-136-half-bridged-half-routed.png](measurements/bridged-2026-10-24/14-136-half-bridged-half-routed.png) | Half bridged, half routed: the replies addressed to the XGS 136 itself; the driver keeps the connection with the host and says why | [bridged-2026-10-24.md](../measurements/bridged-2026-10-24.md) |

### measurements/cage-medium-2026-10-19/ (3)

The page: [cage-medium-2026-10-19.md](../measurements/cage-medium-2026-10-19.md).

| image | what it shows | used on |
|---|---|---|
| [01-cage-medium-before.png](measurements/cage-medium-2026-10-19/01-cage-medium-before.png) | Before: the 136's F1 says 1000baseSX with a 1000BASE-T module in it; the XGS 3300's F1 and F2 say 10Gbase-SR with copper modules | [cage-medium-2026-10-19.md](../measurements/cage-medium-2026-10-19.md) |
| [02-cage-medium-after.png](measurements/cage-medium-2026-10-19/02-cage-medium-after.png) | After: every cage's port reports its module's medium | [cage-medium-2026-10-19.md](../measurements/cage-medium-2026-10-19.md) |
| [03-xgs136-module-media.png](measurements/cage-medium-2026-10-19/03-xgs136-module-media.png) | The XGS 136's module_media: what it refuses, a cage told nothing, and put back | [cage-medium-2026-10-19.md](../measurements/cage-medium-2026-10-19.md) |

### measurements/capture-10g-2026-11-11/ (8)

The page: [capture-10g-2026-11-11.md](../measurements/capture-10g-2026-11-11.md).

| image | what it shows | used on |
|---|---|---|
| [01-pktmon-counts.png](measurements/capture-10g-2026-11-11/01-pktmon-counts.png) | pktmon at the PC's two cards, filter UDP port 5371, 20:01-20:04 UTC: in each 100 Mbit/s run the bench VM's port sent and Ethernet 9 received the same count, 89,476, 89,361, 89,369 and 89,512; 357,718 in all, no events lost | [capture-10g-2026-11-11.md](../measurements/capture-10g-2026-11-11.md) |
| [02-copies-off-100.png](measurements/capture-10g-2026-11-11/02-copies-off-100.png) | 100 Mbit/s, the copies off: the cards counted 89,490 frames sent and 89,490 received; tcpdump on the 3300 saw 27,433 frames on each port, and its host took 27,547 from the coprocessor | [capture-10g-2026-11-11.md](../measurements/capture-10g-2026-11-11.md) |
| [03-copies-on-100.png](measurements/capture-10g-2026-11-11/03-copies-on-100.png) | The copies on, the coprocessor accepting the word 0x17; at 100 Mbit/s the cards counted 89,375 and 89,375; tcpdump saw 88,290 frames on F2 and 88,453 on F1, by its printed lines; the host took 150,328 frames from the coprocessor | [capture-10g-2026-11-11.md](../measurements/capture-10g-2026-11-11.md) |
| [04-copies-on-100-again.png](measurements/capture-10g-2026-11-11/04-copies-on-100-again.png) | The copies on, 100 Mbit/s a second time: Ethernet 10 sent 89,384 frames and Ethernet 9 received 89,383; tcpdump saw 88,852 and 88,905, by its printed lines; the host took 146,083 frames | [capture-10g-2026-11-11.md](../measurements/capture-10g-2026-11-11.md) |
| [05-copies-off-100-again.png](measurements/capture-10g-2026-11-11/05-copies-off-100-again.png) | The copies put back off, the word 0x7; at 100 Mbit/s the cards counted 89,526 and 89,526; tcpdump saw 32,773 frames on each port; the host took 32,860 | [capture-10g-2026-11-11.md](../measurements/capture-10g-2026-11-11.md) |
| [06-teardown-100.png](measurements/capture-10g-2026-11-11/06-teardown-100.png) | The teardown after the 100 Mbit/s runs: no iperf3 server left on the bench VM, the 3300's word 7 as before the test, no tcpdump left, the capture on the cards stopped | [capture-10g-2026-11-11.md](../measurements/capture-10g-2026-11-11.md) |
| [07-copies-on-500.png](measurements/capture-10g-2026-11-11/07-copies-on-500.png) | 500 Mbit/s with the copies on: the cards counted 447,078 frames sent and 447,078 received; tcpdump on the 3300 captured 447,065 frames on each port and the kernel dropped 0 and 0; the host took 721,188 frames from the coprocessor | [capture-10g-2026-11-11.md](../measurements/capture-10g-2026-11-11.md) |
| [08-copies-off-500.png](measurements/capture-10g-2026-11-11/08-copies-off-500.png) | 500 Mbit/s with the copies put back off: the cards counted 443,882 and 443,882; tcpdump captured 140,234 frames on each port, the kernel dropped 0 and 0; then the teardown, the word 7 as before the test | [capture-10g-2026-11-11.md](../measurements/capture-10g-2026-11-11.md) |

### measurements/capture-long-2026-12-27/ (3)

The page: [capture-long-2026-12-27.md](../measurements/capture-long-2026-12-27.md).

| image | what it shows | used on |
|---|---|---|
| [3300-load.png](measurements/capture-long-2026-12-27/3300-load.png) | The XGS 3300 under load: with Port8 at 9,000 bytes no connection is in hardware while a capture runs and 419 are twelve seconds after it; with both ports at 1,500 all stay; a load of the rules leaves 406 slots resting, and none three seconds later | [capture-long-2026-12-27.md](../measurements/capture-long-2026-12-27.md) |
| [3300-off.png](measurements/capture-long-2026-12-27/3300-off.png) | The XGS 3300: with copies_gate 1 all 200 datagrams come by the host; with 0 none comes, no front port passes a frame 13 seconds later, the heartbeat is given up after 59 seconds, and the ports pass frames again after 339 | [capture-long-2026-12-27.md](../measurements/capture-long-2026-12-27.md) |
| [3300.png](measurements/capture-long-2026-12-27/3300.png) | The XGS 3300 with the change: 200 of 200 datagrams come in every row with a capture or the setting on, by the host where the ports' MTUs differ or the connection goes through IPsec, and in hardware where both ports are at 1,500 | [capture-long-2026-12-27.md](../measurements/capture-long-2026-12-27.md) |

### measurements/carp-failover-2026-11-15/ (3)

The page: [carp-failover-2026-11-15.md](../measurements/carp-failover-2026-11-15.md).

| image | what it shows | used on |
|---|---|---|
| [01-numbers-off-the-connection-dies.png](measurements/carp-failover-2026-11-15/01-numbers-off-the-connection-dies.png) | Numbers off: the XGS 3300 demoted at 15 s, the XGS 136's copy refusing 29 segments, the stream dead | [carp-failover-2026-11-15.md](../measurements/carp-failover-2026-11-15.md) |
| [02-numbers-on-the-connection-goes-on.png](measurements/carp-failover-2026-11-15/02-numbers-on-the-connection-goes-on.png) | Numbers on: the stream going on through the failover, all 18.8 MB delivered | [carp-failover-2026-11-15.md](../measurements/carp-failover-2026-11-15.md) |
| [03-the-hook-empties-the-old-master.png](measurements/carp-failover-2026-11-15/03-the-hook-empties-the-old-master.png) | Numbers on and the carp hook: the XGS 3300's hardware emptied at once, the stream still about 5 s and then on, no segment refused | [carp-failover-2026-11-15.md](../measurements/carp-failover-2026-11-15.md) |

### measurements/channel-claim-wait-2026-10-24/ (3)

The page: [channel-claim-wait-2026-10-24.md](../measurements/channel-claim-wait-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [03-136-before-the-change-claimed-in-time.png](measurements/channel-claim-wait-2026-10-24/03-136-before-the-change-claimed-in-time.png) | The module before the change, reloaded with the inspection function off: the data path at second 132, the channel open and the table confirmed at 132, the heartbeat at 138, a ping across Port8 answered | [channel-claim-wait-2026-10-24.md](../measurements/channel-claim-wait-2026-10-24.md) |
| [04-136-the-wait-20-seconds.png](measurements/channel-claim-wait-2026-10-24/04-136-the-wait-20-seconds.png) | The wait: unclaimed at second 128, the heartbeat at 134, claimed after 20 seconds at 148, the channel open and the table confirmed at 148; the line every 3 s - not reached yet, not yet, confirmed; a ping answered | [channel-claim-wait-2026-10-24.md](../measurements/channel-claim-wait-2026-10-24.md) |
| [05-136-the-wait-given-up.png](measurements/channel-claim-wait-2026-10-24/05-136-the-wait-given-up.png) | Given up: unclaimed at 387, nothing claimed in 120 seconds at 507; the line naming the channel as not opened and why; three pings lost | [channel-claim-wait-2026-10-24.md](../measurements/channel-claim-wait-2026-10-24.md) |

### measurements/checksum-2026-12-26/ (8)

The page: [checksum-2026-12-26.md](../measurements/checksum-2026-12-26.md).

| image | what it shows | used on |
|---|---|---|
| [01-before.png](measurements/checksum-2026-12-26/01-before.png) | Eight frames each way between the XGS 3300 and the XGS 136 before the change: a wrong TCP or UDP checksum leaves the XGS 3300 made right, and leaves the XGS 136 as it was | [checksum-2026-12-26.md](../measurements/checksum-2026-12-26.md) |
| [02-after.png](measurements/checksum-2026-12-26/02-after.png) | The same eight frames after the change: a wrong checksum leaves both appliances as it was, and the receiver throws the frame away | [checksum-2026-12-26.md](../measurements/checksum-2026-12-26.md) |
| [03-3300-inspected.png](measurements/checksum-2026-12-26/03-3300-inspected.png) | The XGS 3300 with the change, Inspect, then hardware: every TCP connection whole, by a port and by a VLAN, with longer frames and without | [checksum-2026-12-26.md](../measurements/checksum-2026-12-26.md) |
| [04-3300-paths.png](measurements/checksum-2026-12-26/04-3300-paths.png) | Eight paths through and from the XGS 3300 with the change: 200,000,000 bytes each way whole on every one, 140 of 140 datagrams the same, none thrown away for a wrong checksum | [checksum-2026-12-26.md](../measurements/checksum-2026-12-26.md) |
| [05-stream-before.png](measurements/checksum-2026-12-26/05-stream-before.png) | The XGS 3300 before the change, UDP and TCP, translated and not, carried by the host alone, inspected first and in hardware: about 124 damaged frames in each of the twelve runs, every one left with its checksum made right | [checksum-2026-12-26.md](../measurements/checksum-2026-12-26.md) |
| [06-stream-after.png](measurements/checksum-2026-12-26/06-stream-after.png) | The same twelve runs with the change: every damaged frame left with the checksum it came with, none made right, and every other frame as it was | [checksum-2026-12-26.md](../measurements/checksum-2026-12-26.md) |
| [07-downloads-before.png](measurements/checksum-2026-12-26/07-downloads-before.png) | Nine downloads of 20,000,000 bytes by HTTPS through the XGS 3300 before the change, every 200th full segment damaged on its way in: every one ended in bad record mac after 114,643 to 278,483 bytes, none thrown away for a wrong checksum | [checksum-2026-12-26.md](../measurements/checksum-2026-12-26.md) |
| [08-downloads-after.png](measurements/checksum-2026-12-26/08-downloads-after.png) | The same nine downloads with the change: every one whole and the same as on the server, 208 or 209 damaged frames in each three thrown away by the client and sent again | [checksum-2026-12-26.md](../measurements/checksum-2026-12-26.md) |

### measurements/cipher-2026-10-25/ (6)

The page: [cipher-2026-10-25.md](../measurements/cipher-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-sha384-sfos22-engine.png](measurements/cipher-2026-10-25/01-sha384-sfos22-engine.png) | The second XGS 3300, vendor version 22, its engine against the first board's kernel with AES-256-CBC and HMAC-SHA-384: 40 pings answered, 932 Mbit/s one way and 886 the other | [cipher-2026-10-25.md](../measurements/cipher-2026-10-25.md) |
| [02-sha384-sfos23-engine.png](measurements/cipher-2026-10-25/02-sha384-sfos23-engine.png) | The first XGS 3300, vendor version 23, its engine against the second board's kernel: 40 pings answered, 850 and 990 Mbit/s | [cipher-2026-10-25.md](../measurements/cipher-2026-10-25.md) |
| [03-sha384-sfos21-engine.png](measurements/cipher-2026-10-25/03-sha384-sfos21-engine.png) | The XGS 136, vendor version 21, its engine against the second XGS 3300's kernel: 40 pings answered, the engine decrypting and encrypting all of them | [cipher-2026-10-25.md](../measurements/cipher-2026-10-25.md) |
| [04-chacha-sfos22-engine.png](measurements/cipher-2026-10-25/04-chacha-sfos22-engine.png) | The second XGS 3300's engine with ChaCha20-Poly1305: no ping answered; its fast path's CRYPTO_DROP_SADB_PRE_ERR up by 50 | [cipher-2026-10-25.md](../measurements/cipher-2026-10-25.md) |
| [05-chacha-sfos23-engine.png](measurements/cipher-2026-10-25/05-chacha-sfos23-engine.png) | The first XGS 3300's engine: no ping answered; its CRYPTO_DROP_SADB_PRE_ERR up by 50 | [cipher-2026-10-25.md](../measurements/cipher-2026-10-25.md) |
| [06-chacha-sfos21-engine.png](measurements/cipher-2026-10-25/06-chacha-sfos21-engine.png) | The XGS 136's engine: no ping answered; its CRYPTO_DROP_SADB_PRE_ERR up by 40 | [cipher-2026-10-25.md](../measurements/cipher-2026-10-25.md) |

### measurements/closing-check-2026-10-24/ (9)

The page: [closing-check-2026-10-24.md](../measurements/closing-check-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-136-blind-reset-check-off.png](measurements/closing-check-2026-10-24/01-136-blind-reset-check-off.png) | XGS 136, the check off: the blind RST taken, both states TIME_WAIT, the line after the idle time never arrives | [closing-check-2026-10-24.md](../measurements/closing-check-2026-10-24.md) |
| [02-136-blind-reset-check-on.png](measurements/closing-check-2026-10-24/02-136-blind-reset-check-on.png) | XGS 136, the check on: the RST refused, state-mismatch +1, the states ESTABLISHED through the idle time, the line arrives | [closing-check-2026-10-24.md](../measurements/closing-check-2026-10-24.md) |
| [03-136-twenty-connections-ending.png](measurements/closing-check-2026-10-24/03-136-twenty-connections-ending.png) | Twenty connections ending at once each way through the XGS 136: 897 and 39 FINs and RSTs judged with the fast path's numbers, none handed up without them, state-mismatch +0 | [closing-check-2026-10-24.md](../measurements/closing-check-2026-10-24.md) |
| [04-3300-blind-reset-check-off.png](measurements/closing-check-2026-10-24/04-3300-blind-reset-check-off.png) | XGS 3300, the check off: the blind RST taken, the states gone after the idle time, the line never arrives | [closing-check-2026-10-24.md](../measurements/closing-check-2026-10-24.md) |
| [05-3300-blind-reset-check-on.png](measurements/closing-check-2026-10-24/05-3300-blind-reset-check-on.png) | XGS 3300, the check on: the RST refused, the states ESTABLISHED, the line arrives | [closing-check-2026-10-24.md](../measurements/closing-check-2026-10-24.md) |
| [06-3300-connection-given-back.png](measurements/closing-check-2026-10-24/06-3300-connection-given-back.png) | The XGS 3300 with the changed driver: with tcp_revive 0 pf refuses one closing of three, no state or a half closed one is left and the connection is out of hardware; with tcp_revive 3 it refuses all three, the states are ESTABLISHED, the connection is back in hardware and its next line is answered | [closing-check-2026-10-24.md](../measurements/closing-check-2026-10-24.md) |
| [07-136-connection-given-back.png](measurements/closing-check-2026-10-24/07-136-connection-given-back.png) | The XGS 136 with the changed driver: the same four rows, one closing of three refused with tcp_revive 0 and the next line lost or the connection out of hardware, all three refused with tcp_revive 3 and the connection back in hardware | [closing-check-2026-10-24.md](../measurements/closing-check-2026-10-24.md) |
| [08-reset-and-syn-release.png](measurements/closing-check-2026-10-24/08-reset-and-syn-release.png) | Eight rows with the drivers of v0.2.0-alpha.5: with the closing check on, 57, 56 and 14 of 60 on the XGS 3300 and 46 and 45 of 60 on the XGS 136 are slow; with it off none is | [closing-check-2026-10-24.md](../measurements/closing-check-2026-10-24.md) |
| [09-reset-and-syn-with-the-change.png](measurements/closing-check-2026-10-24/09-reset-and-syn-with-the-change.png) | The same eight rows with the changed drivers: none of 60 is slow in any | [closing-check-2026-10-24.md](../measurements/closing-check-2026-10-24.md) |

### measurements/console-line-2026-12-28/ (2)

The page: [console-line-2026-12-28.md](../measurements/console-line-2026-12-28.md).

| image | what it shows | used on |
|---|---|---|
| [3300-changed.png](measurements/console-line-2026-12-28/3300-changed.png) | The XGS 3300 under the same load with the changed driver and the console as delivered: no line printed, no processor still for more than 1.1 milliseconds, 3, 2 and 4 stalls in 30 seconds | [console-line-2026-12-28.md](../measurements/console-line-2026-12-28.md) |
| [3300.png](measurements/console-line-2026-12-28/3300.png) | The XGS 3300 under load, 30 seconds a row: with the console as delivered one line a second takes 37 milliseconds, a processor stands still for 128 and the rings stall 19 and 14 times; with the console muted the line takes none and they stall 4 times | [console-line-2026-12-28.md](../measurements/console-line-2026-12-28.md) |

### measurements/console-logger-2026-10-25/ (7)

The page: [console-logger-2026-10-25.md](../measurements/console-logger-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-sfos22-sfos21-a-minute-of-silence.png](measurements/console-logger-2026-10-25/01-sfos22-sfos21-a-minute-of-silence.png) | The second XGS 3300 and the XGS 136: a minute of each coprocessor's console, read only, with nothing happening - 0 bytes on both | [console-logger-2026-10-25.md](../measurements/console-logger-2026-10-25.md) |
| [02-sfos23-the-console-logged-through-a-watchdog-reset.png](measurements/console-logger-2026-10-25/02-sfos23-the-console-logged-through-a-watchdog-reset.png) | The vendor's way, dd reading the console with O_SYNC, os-xgs-npu's logger stopped for it: the coprocessor's feeder stopped, the host silent at 65 s and back after 222 s, 0 bytes kept this time | [console-logger-2026-10-25.md](../measurements/console-logger-2026-10-25.md) |
| [03-three-boards-console_log.png](measurements/console-logger-2026-10-25/03-three-boards-console_log.png) | console_log.py on the three boards, vendor version 22, 23 and 21: started; a line written to the coprocessor's console and one from its kernel, both kept; npu-run.sh over the console with the logger running, answered in 26-27 s, the pause gone after; the logger reading again | [console-logger-2026-10-25.md](../measurements/console-logger-2026-10-25.md) |
| [04-sfos23-console_log-through-a-watchdog-reset.png](measurements/console-logger-2026-10-25/04-sfos23-console_log-through-a-watchdog-reset.png) | console_log.py through the same reset: nothing of the coprocessor's boot kept, its next start at the boot | [console-logger-2026-10-25.md](../measurements/console-logger-2026-10-25.md) |
| [05-sfos23-console_log-through-a-watchdog-reset-again.png](measurements/console-logger-2026-10-25/05-sfos23-console_log-through-a-watchdog-reset-again.png) | console_log.py through the same reset again: nothing kept | [console-logger-2026-10-25.md](../measurements/console-logger-2026-10-25.md) |
| [06-sfos23-console_log-through-a-watchdog-reset-a-third-time.png](measurements/console-logger-2026-10-25/06-sfos23-console_log-through-a-watchdog-reset-a-third-time.png) | console_log.py through the reset a third time: the coprocessor's boot stub kept up to its fifth line - OcteonTX SOC, Locking L2 cache, PASS: CRC32 verification, Transferring to thread scheduler - before the host froze | [console-logger-2026-10-25.md](../measurements/console-logger-2026-10-25.md) |
| [07-sfos22-what-console_log-kept-across-a-reboot.png](measurements/console-logger-2026-10-25/07-sfos22-what-console_log-kept-across-a-reboot.png) | What console_log.py kept on the second XGS 3300 across its own reboot: its coprocessor's kernel reporting one of its 10 Gbit/s ports down and up, five times, each when the first XGS 3300 at the cable's other end restarted, then the logger started again at the boot | [console-logger-2026-10-25.md](../measurements/console-logger-2026-10-25.md) |

### measurements/copro-health-2026-10-25/ (2)

The page: [copro-health-2026-10-25.md](../measurements/copro-health-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-three-boards-the-watchdog-and-edac.png](measurements/copro-health-2026-10-25/01-three-boards-the-watchdog-and-edac.png) | The three coprocessors: an sbsa-gwdt watchdog in each, kept fed by busybox "watchdog -t 5"; on both XGS 3300s the memory controller's EDAC and nine cache controllers, 19 corrected-error and 19 uncorrected-error counters, all 0; on the XGS 136 no EDAC controller at all | [copro-health-2026-10-25.md](../measurements/copro-health-2026-10-25.md) |
| [02-sfos23-the-feeder-stopped.png](measurements/copro-health-2026-10-25/02-sfos23-the-feeder-stopped.png) | The first XGS 3300, vendor version 23: the coprocessor's feeder stopped at 05:35:43; the host answering, the heartbeat alive and the coprocessor answering until 56 s; at 63 s the host no longer answers; it booted 220 s after the stop, and its chipset recorded why: the hardware watchdog expired | [copro-health-2026-10-25.md](../measurements/copro-health-2026-10-25.md) |

### measurements/coprocessor-agent-2026-12-28/ (2)

The page: [coprocessor-agent-2026-12-28.md](../measurements/coprocessor-agent-2026-12-28.md).

| image | what it shows | used on |
|---|---|---|
| [01-management-link.png](measurements/coprocessor-agent-2026-12-28/01-management-link.png) | The XGS 136's own log: with the driver of v0.2.0-alpha.5 the link goes from 0x83 to 0x81 and 0x80 and stays there for 314 seconds, until the host's end is set down and up; with the changed driver it is answered at once and is at 0x83 seven seconds after it went down. Below, one register of the switch read 300 times by each tool, two times: 19 and 17 wrong values by the mvsw tool, none by the coprocessor's own | [coprocessor-agent-2026-12-28.md](../measurements/coprocessor-agent-2026-12-28.md) |
| [02-recovery.png](measurements/coprocessor-agent-2026-12-28/02-recovery.png) | The five recoveries as the XGS 136 wrote them down: with the agent there the ports are up after 107 s with either scripts; missing once, after two resets and 215 s; missing for good, none in ten minutes with the delivered scripts and a recovery "done in 117 s", and a restart of the appliance with the changed ones, after which five ports are up | [coprocessor-agent-2026-12-28.md](../measurements/coprocessor-agent-2026-12-28.md) |

### measurements/coprocessor-feeder-2026-10-27/ (4)

The page: [coprocessor-feeder-2026-10-27.md](../measurements/coprocessor-feeder-2026-10-27.md).

| image | what it shows | used on |
|---|---|---|
| [01-first-3300-the-host-before-it-freezes.png](measurements/coprocessor-feeder-2026-10-27/01-first-3300-the-host-before-it-freezes.png) | The first XGS 3300, its coprocessor's watchdog feeder stopped at 17:02:06: the host's own log of its last twelve seconds - 0 to 4 octep interrupts a half second, its processors 97 to 100 % idle but for one half second at 42 %, the heartbeat alive, the latch not set - then nothing; the host answering again at 17:07:19, booted at 17:05:43 | [coprocessor-feeder-2026-10-27.md](../measurements/coprocessor-feeder-2026-10-27.md) |
| [02-first-3300-feeder-stopped-then-killed.png](measurements/coprocessor-feeder-2026-10-27/02-first-3300-feeder-stopped-then-killed.png) | The first XGS 3300 with feeder.py: the feeder stopped at 17:35:59, in state T at 3 s and running again at 23 s; killed at 17:38:31, gone at 3 s and a new one running at 18 s; the coprocessor's uptime counting on throughout, the heartbeat alive, the host answering; what feeder.py said in the system log | [coprocessor-feeder-2026-10-27.md](../measurements/coprocessor-feeder-2026-10-27.md) |
| [03-second-3300-feeder-stopped-then-killed.png](measurements/coprocessor-feeder-2026-10-27/03-second-3300-feeder-stopped-then-killed.png) | The second XGS 3300 with feeder.py: the feeder stopped at 17:52:21, running again at 13 s; killed at 17:54:53, a new one running at 9 s; the coprocessor's uptime counting on, the heartbeat alive | [coprocessor-feeder-2026-10-27.md](../measurements/coprocessor-feeder-2026-10-27.md) |
| [04-136-feeder-stopped-then-killed.png](measurements/coprocessor-feeder-2026-10-27/04-136-feeder-stopped-then-killed.png) | The XGS 136 with feeder.py, the end of the run: a new feeder running 12 s after the kill; the PC's looks unanswered at times from 15 s to 82 s; the coprocessor's uptime counting on to 885 s and its heartbeat never dying; what feeder.py said for the stop and for the kill | [coprocessor-feeder-2026-10-27.md](../measurements/coprocessor-feeder-2026-10-27.md) |

### measurements/coprocessor-quiesce-2026-11-02/ (18)

The page: [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md).

| image | what it shows | used on |
|---|---|---|
| [01-second-3300-completion-timeout-1-to-10-ms.png](measurements/coprocessor-quiesce-2026-11-02/01-second-3300-completion-timeout-1-to-10-ms.png) | The second XGS 3300, 21:16:17 UTC: the root port's completion timeout set to 1 to 10 ms and CRS Software Visibility on, the coprocessor's watchdog feeder stopped; the coprocessor answering until 58 s, the host frozen at its reset - its logger's last line at 61.2 s - and booted again by its hardware watchdog; the port's registers back after the boot | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [02-second-3300-bus-mastering-off.png](measurements/coprocessor-quiesce-2026-11-02/02-second-3300-bus-mastering-off.png) | The second XGS 3300, 21:24:39 UTC: the watchdog feeder stopped, the coprocessor's bus mastering turned off at 47 s - the PC losing the host it reaches through that coprocessor - and the host's logger running on to 62.8 s, the console's log growing as the coprocessor reset; booted again by its hardware watchdog | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [03-first-3300-a-silent-linux-seen-coming.png](measurements/coprocessor-quiesce-2026-11-02/03-first-3300-a-silent-linux-seen-coming.png) | The first XGS 3300 with the watch, 18:51:35 UTC: octep told 46 s after the stop; the coprocessor reset by its own watchdog and taken up again in place in 145 s; the host never restarted, its logger's 773 lines over 421 s with no gap over 3.7 s; one alarm, and the management link answering again | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [04-second-3300-a-silent-linux-seen-coming.png](measurements/coprocessor-quiesce-2026-11-02/04-second-3300-a-silent-linux-seen-coming.png) | The second XGS 3300 with the watch, 18:42:55 UTC: octep told 38 s after the stop; taken up again in place in 236 s; the host never restarted, its logger's 777 lines over 423 s, the longest gap 3.8 s while the device attached again; the PC losing the host while its coprocessor was down, its only way in | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [05-second-3300-stopped-before-the-watch-was-steady.png](measurements/coprocessor-quiesce-2026-11-02/05-second-3300-stopped-before-the-watch-was-steady.png) | The second XGS 3300, 18:31:00 UTC: the stop 42 s after feeder.py started, before its two minutes of steady link - the watch rightly idle, the host frozen at about 61 s and booted again by its hardware watchdog | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [06-136-a-silent-linux-left-to-its-own-way.png](measurements/coprocessor-quiesce-2026-11-02/06-136-a-silent-linux-left-to-its-own-way.png) | The XGS 136, 18:53:39 UTC: the watch idle (no quiesce switch), the coprocessor taken up in place - and the host stopping to answer at 403 s, booted again by its hardware watchdog (issue 988) | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [07-136-again-watched-15-minutes.png](measurements/coprocessor-quiesce-2026-11-02/07-136-again-watched-15-minutes.png) | The XGS 136 again, 19:12:25 UTC, watched for 15 minutes: taken up again in place in 88 s, the host up throughout, its logger's longest gap 1.1 s | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [08-first-3300-a-panic-froze-the-host.png](measurements/coprocessor-quiesce-2026-11-02/08-first-3300-a-panic-froze-the-host.png) | The first XGS 3300, 19:36:05 UTC: the panic asked for over the management link, the host no longer answering at 11 s and booted again by its hardware watchdog; the coprocessor's console with its "Kernel panic - not syncing" and "Rebooting in 1 seconds" at 19:36:09; the host's logger stopping at 3.1 s | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [09-first-3300-a-panic-with-the-watch.png](measurements/coprocessor-quiesce-2026-11-02/09-first-3300-a-panic-with-the-watch.png) | The first XGS 3300, 19:51:52 UTC, the watch running: the host frozen 13 s in, booted again by its hardware watchdog (bit 25), no dump, its logger's last line at 6.7 s | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [10-first-3300-a-panic-that-did-not-happen.png](measurements/coprocessor-quiesce-2026-11-02/10-first-3300-a-panic-that-did-not-happen.png) | The first XGS 3300, 19:56:22 UTC: a try that tested nothing - the coprocessor up only 111 s, the heartbeat alive and the latch 0 throughout, no panic | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [11-first-3300-a-panic-without-the-watch.png](measurements/coprocessor-quiesce-2026-11-02/11-first-3300-a-panic-without-the-watch.png) | The first XGS 3300, 20:10:19 UTC, feeder.py stopped: the host frozen the same way, booted again by its hardware watchdog, no dump, its logger's last line at 6.7 s | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [12-second-3300-a-panic.png](measurements/coprocessor-quiesce-2026-11-02/12-second-3300-a-panic.png) | The second XGS 3300, 20:28:58 UTC: the host frozen the same way, booted again by its hardware watchdog, no dump, its logger's last line at 6.7 s | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [13-first-3300-a-panic-slowed-down.png](measurements/coprocessor-quiesce-2026-11-02/13-first-3300-a-panic-slowed-down.png) | The first XGS 3300, 20:17:54 UTC, kernel.panic 60: the heartbeat late 23 s after the panic and dead, the latch set, 33 s after it; taken up again in place; the host never restarted, its logger's longest gap 3.7 s | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [14-first-3300-a-panic-slowed-down-again.png](measurements/coprocessor-quiesce-2026-11-02/14-first-3300-a-panic-slowed-down-again.png) | The first XGS 3300 again, 20:23:30 UTC, kernel.panic 60: the latch set 36 s after the panic, taken up again in place, the host never restarted | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [15-second-3300-a-panic-slowed-down.png](measurements/coprocessor-quiesce-2026-11-02/15-second-3300-a-panic-slowed-down.png) | The second XGS 3300, 20:36:23 UTC, kernel.panic 60: taken as gone when its heartbeat died, taken up again in place, the host never restarted, its logger's longest gap 4.0 s | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [16-second-3300-a-panic-the-watch-slowed-down.png](measurements/coprocessor-quiesce-2026-11-02/16-second-3300-a-panic-the-watch-slowed-down.png) | The second XGS 3300, 21:11:33 UTC, kernel.panic set to 60 by feeder.py itself: taken as gone when its heartbeat died, taken up again in place, the host never restarted, its logger's longest gap 3.6 s | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [17-first-3300-the-watch-armed-at-its-start.png](measurements/coprocessor-quiesce-2026-11-02/17-first-3300-the-watch-armed-at-its-start.png) | The first XGS 3300, 05:34:38 UTC: its coprocessor up for nine hours; feeder.py started again, and 20 s later the coprocessor's end of the management link taken down for 45 s, everything else running - the watch asked the console at 32 s of silence, 68 s after its start, and left the coprocessor as it was | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |
| [18-second-3300-a-stop-20-s-into-the-watch.png](measurements/coprocessor-quiesce-2026-11-02/18-second-3300-a-stop-20-s-into-the-watch.png) | The second XGS 3300, 05:38:07 UTC: feeder.py started again and the coprocessor's Linux stopped 23 s later - octep told 39 s after the stop, the coprocessor taken up again in place in 161 s, the host never restarted (775 lines over 424 s, the longest gap 3.8 s), and no second alarm after the recovery | [coprocessor-quiesce-2026-11-02.md](../measurements/coprocessor-quiesce-2026-11-02.md) |

### measurements/coprocessor-reach-2026-12-27/ (2)

| image | what it shows | used on |
|---|---|---|
| [01-xgs136-from-port11.png](measurements/coprocessor-reach-2026-12-27/01-xgs136-from-port11.png) | XGS 136: its coprocessor's Linux asked from a machine on Port11 - no ping and no SSH connection answered, over IPv6 or IPv4, and no frame received since it started | [advisories.md](../advisories.md) |
| [02-xgs3300-from-port3.png](measurements/coprocessor-reach-2026-12-27/02-xgs3300-from-port3.png) | XGS 3300: its coprocessor's Linux asked from a machine on Port3 - no ping and no SSH connection answered, over IPv6 or IPv4, and no frame received since it started | [advisories.md](../advisories.md) |

### measurements/coprocessor-recovery-2026-10-26/ (4)

The page: [coprocessor-recovery-2026-10-26.md](../measurements/coprocessor-recovery-2026-10-26.md).

| image | what it shows | used on |
|---|---|---|
| [01-vendor23-first-3300-console-reboot.png](measurements/coprocessor-recovery-2026-10-26/01-vendor23-first-3300-console-reboot.png) | The first XGS 3300 on 0.1.0-alpha.8.7: its fast path stopped at 20:20:13; taken as gone at 30 s; fastpath.py's recovery from 20:21:00 - its console asked at 20:23:00, the new boot waiting for the host at 20:23:17, the driver up at 20:24:35, the fast path answering again 250 s into the recovery; the host's boot time unchanged, not restarted; the management link up; a ping from the PC through its bridge and one from the second XGS 3300 to oxp0, none lost | [coprocessor-recovery-2026-10-26.md](../measurements/coprocessor-recovery-2026-10-26.md) |
| [02-vendor21-136-reset-before-unload.png](measurements/coprocessor-recovery-2026-10-26/02-vendor21-136-reset-before-unload.png) | The XGS 136 on 0.1.0-alpha.8.7: its fast path and watchdog feeder stopped at 20:16:33; the host unreachable over its LAN from 7 s; fastpath.py's recovery from 20:18:01 - the coprocessor reset from the host, its config space answering at once, the driver unloaded and loaded, up at 20:18:51, the fast path answering again 86 s into the recovery; the host's boot time unchanged, not restarted; the management link answering; the receive path with no frame refused | [coprocessor-recovery-2026-10-26.md](../measurements/coprocessor-recovery-2026-10-26.md) |
| [03-vendor23-first-3300-ipsec-device-reattached.png](measurements/coprocessor-recovery-2026-10-26/03-vendor23-first-3300-ipsec-device-reattached.png) | The first XGS 3300 on octep.ko 54a32be8: the tunnel's two associations mirrored on the coprocessor, five pings into it encrypted there; its fast path stopped at 20:45:36, taken as gone at 30 s; fastpath.py's recovery - the console asked, the new boot waiting for the host, the driver staying loaded with IPsec associations pointing into it, its device detached and attached again, the fast path answering 279 s into the recovery; not restarted; the management link up; five pings into the tunnel encrypted by the kernel, the second XGS 3300's inbound association 420 bytes more; both pings through the appliance answered | [coprocessor-recovery-2026-10-26.md](../measurements/coprocessor-recovery-2026-10-26.md) |
| [04-vendor22-second-3300-ipsec-device-reattached.png](measurements/coprocessor-recovery-2026-10-26/04-vendor22-second-3300-ipsec-device-reattached.png) | The second XGS 3300 on octep.ko 54a32be8, its own record: usfp and the watchdog feeder stopped; the heartbeat dead and the coprocessor gone at 28 s, alive again at 209 s; recover.sh - the coprocessor booted again by its own watchdog and waiting for the host, the driver staying loaded with IPsec associations pointing into it, its device detached and attached again, the fast path answering 202 s into the recovery; two associations mirrored on its coprocessor again; the management link up; the host's boot the same as the run's | [coprocessor-recovery-2026-10-26.md](../measurements/coprocessor-recovery-2026-10-26.md) |

### measurements/coprocessor-reset-bar2-2026-11-04/ (26)

The page: [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md).

| image | what it shows | used on |
|---|---|---|
| [131-first-3300-768-stage0.png](measurements/coprocessor-reset-bar2-2026-11-04/131-first-3300-768-stage0.png) | Stage 0, first try: the root port read; then octep unloaded first, and the console refused - not a result | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [132-first-3300-768-stage0-b.png](measurements/coprocessor-reset-bar2-2026-11-04/132-first-3300-768-stage0-b.png) | Stage 0, second try: the script's wait ended early - not a result | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [133-first-3300-768-stage0-c.png](measurements/coprocessor-reset-bar2-2026-11-04/133-first-3300-768-stage0-c.png) | Stage 0, 17:20: the root port read (0a), then octep unloaded and the coprocessor's watchdog left to reset it - the console shows its new boot at 17:21:18, and the port's five registers did not change once in 2,769 reads | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [134-first-3300-768-stage1-cto1ms.png](measurements/coprocessor-reset-bar2-2026-11-04/134-first-3300-768-stage1-cto1ms.png) | Stage 1, 17:53: one read of BAR0 3 s into the reset - 0 in 1,462 ns; the host lived | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [135-first-3300-768-stage1b.png](measurements/coprocessor-reset-bar2-2026-11-04/135-first-3300-768-stage1b.png) | Stage 1b, 18:02: BAR0 and BAR2 read ten times a second - BAR0 read 0 at 43.6 s, and the read under way when the host stopped was BAR2's | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [136-first-3300-768-stage1c-guard.png](measurements/coprocessor-reset-bar2-2026-11-04/136-first-3300-768-stage1c-guard.png) | Stage 1c, run 1, 18:15: BAR2 read only while BAR0 holds its magic - BAR0 said reset at 45.13 s, BAR2 left alone 414 times, read again from 88.12 s; the host lived | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [137-first-3300-768-stage1c-guard-2.png](measurements/coprocessor-reset-bar2-2026-11-04/137-first-3300-768-stage1c-guard-2.png) | Stage 1c, run 2, 18:23 | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [138-first-3300-768-stage1c-guard-3.png](measurements/coprocessor-reset-bar2-2026-11-04/138-first-3300-768-stage1c-guard-3.png) | Stage 1c, run 3, 18:31 | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [139-first-3300-768-stage1d-loop.png](measurements/coprocessor-reset-bar2-2026-11-04/139-first-3300-768-stage1d-loop.png) | Stage 1d: ended by the recovery limit's orderly restart before the reset - not a result | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [141-first-3300-768-u1-guard-2.png](measurements/coprocessor-reset-bar2-2026-11-04/141-first-3300-768-u1-guard-2.png) | U1, 18:58-19:02, the end of the run: heartbeat dead, gone 1, then gone 0 and the heartbeat alive again after the recovery - the rest is the script's own fault, see the corrections | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [142-first-3300-768-guard-verify.png](measurements/coprocessor-reset-bar2-2026-11-04/142-first-3300-768-guard-verify.png) | install/verify.sh on 1030's source tree: 8 passed, 0 failed, exit 0 | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [143-first-3300-768-guard-pages.png](measurements/coprocessor-reset-bar2-2026-11-04/143-first-3300-768-guard-pages.png) | The fourteen data sources of the XGS pages right after a start: thirteen ok, transceivers show meeting the console held by feeder.py's first look | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [144-first-3300-768-guard-stream.png](measurements/coprocessor-reset-bar2-2026-11-04/144-first-3300-768-guard-stream.png) | Traffic through octep: one stream and four, three passes each, the coprocessor not taken as gone | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [145-first-3300-768-guard-stop-checks.png](measurements/coprocessor-reset-bar2-2026-11-04/145-first-3300-768-guard-stop-checks.png) | The stop checks' first run: no traffic arrived at the box | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [146-first-3300-768-guard-stop-checks-2.png](measurements/coprocessor-reset-bar2-2026-11-04/146-first-3300-768-guard-stop-checks-2.png) | RELEASING.md's two stop checks: the detach refusals exit 0, the stop-writes check with frames arriving exit 0 | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [147-first-3300-768-guard-pages-2.png](measurements/coprocessor-reset-bar2-2026-11-04/147-first-3300-768-guard-pages-2.png) | The same five minutes after a start: fourteen of fourteen | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [148-first-3300-768-u4-guard.png](measurements/coprocessor-reset-bar2-2026-11-04/148-first-3300-768-u4-guard.png) | U4, 19:21: the coprocessor's kernel made to panic with kernel.panic 1, nothing announcing it - octep took it as gone from BAR0 and the host lived | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [149-second-3300-768-u1-guard.png](measurements/coprocessor-reset-bar2-2026-11-04/149-second-3300-768-u1-guard.png) | The second XGS 3300, U1, 19:41-19:47: octep took the coprocessor as gone from BAR0 at its reset, the recovery took it up again in place, and the host lived | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [150-second-3300-768-u4-guard.png](measurements/coprocessor-reset-bar2-2026-11-04/150-second-3300-768-u4-guard.png) | The second XGS 3300's first U4: started on a host that was shutting down - not a result | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [151-second-3300-768-guard-verify.png](measurements/coprocessor-reset-bar2-2026-11-04/151-second-3300-768-guard-verify.png) | The second XGS 3300 on main with 1030: install/verify.sh 8 passed, 0 failed, sixteen front ports | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [152-second-3300-768-guard-pages.png](measurements/coprocessor-reset-bar2-2026-11-04/152-second-3300-768-guard-pages.png) | The second XGS 3300: the fourteen data sources of the XGS pages, fourteen of fourteen | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [153-second-3300-768-u4-guard.png](measurements/coprocessor-reset-bar2-2026-11-04/153-second-3300-768-u4-guard.png) | The second XGS 3300, U4, 19:53-19:59: a panic with kernel.panic 1, nothing announcing it - gone from BAR0 at the restart, and the host lived | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [154-second-3300-768-u4-guard-recovery.png](measurements/coprocessor-reset-bar2-2026-11-04/154-second-3300-768-u4-guard-recovery.png) | The second XGS 3300, U4 with console_log.py back 5 s after the panic, 20:05-20:12: the heartbeat alive again at 168 s, the coprocessor taken up in place. Its verdict line "the host restarted" is the script's own fault - see the corrections | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [155-first-3300-768-comments-verify.png](measurements/coprocessor-reset-bar2-2026-11-04/155-first-3300-768-comments-verify.png) | 1032's source tree on the first XGS 3300: install/verify.sh 8 passed, 0 failed | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [156-first-3300-768-stage1e-loop.png](measurements/coprocessor-reset-bar2-2026-11-04/156-first-3300-768-stage1e-loop.png) | Stage 1e, 20:24-20:25: main with 1030, octep working, the loop reading BAR0 and guarded BAR2 every 10 us through the reset - the screen ends at the loop's start; the box's record above has the rest | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |
| [157-second-3300-768-six-resets.png](measurements/coprocessor-reset-bar2-2026-11-04/157-second-3300-768-six-resets.png) | The six resets as the XGS 3300 has written them: how fast BAR2 was read before each, the longest call around it and when the front ports were back; the reader's own record around the first; and the root port's limit for an answer | [coprocessor-reset-bar2-2026-11-04.md](../measurements/coprocessor-reset-bar2-2026-11-04.md) |

### measurements/counters-clear-2026-10-25/ (1)

The page: [counters-clear-2026-10-25.md](../measurements/counters-clear-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-three-boards.png](measurements/counters-clear-2026-10-25/01-three-boards.png) | The three boards: on the second XGS 3300 (vendor version 22) the fast-path clear went out as 48 and the counters fell from a sum of 4,443 to 312 two seconds later; on the first (vendor version 23) as 49, from 12,349 to 2; on the XGS 136 (vendor version 21) as 47, from 43,920 to 21; the other clears 47, 49, 50 and 48, 50, 51; on the XGS 136 the direct-forwarding clear not sent, vendor version 21 having none | [counters-clear-2026-10-25.md](../measurements/counters-clear-2026-10-25.md) |

### measurements/cp-hardware-2026-10-24/ (10)

The page: [cp-hardware-2026-10-24.md](../measurements/cp-hardware-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-hardware.png](measurements/cp-hardware-2026-10-24/01-3300-hardware.png) | XGS 3300: a zone in hardware; logged off at second 11, the client out of the portal's table at 13 and out of the driver's at 14, the stream at nothing from second 13 | [cp-hardware-2026-10-24.md](../measurements/cp-hardware-2026-10-24.md) |
| [02-3300-hard.png](measurements/cp-hardware-2026-10-24/02-3300-hard.png) | XGS 3300: a two-minute hard timeout; the session ended 124 s after the login, the stream in hardware until then | [cp-hardware-2026-10-24.md](../measurements/cp-hardware-2026-10-24.md) |
| [03-3300-idle.png](measurements/cp-hardware-2026-10-24/03-3300-idle.png) | XGS 3300: a one-minute idle timeout through a 100-second stream in hardware: ipfw alone last saw the client up to 41 s before, the portal 3 to 6 s before, and the session stayed | [cp-hardware-2026-10-24.md](../measurements/cp-hardware-2026-10-24.md) |
| [04-3300-radius.png](measurements/cp-hardware-2026-10-24/04-3300-radius.png) | XGS 3300: RADIUS accounting; the interim and stop messages carry 36.1 and 38.3 GB from the client, nearly all of it carried by the coprocessor | [cp-hardware-2026-10-24.md](../measurements/cp-hardware-2026-10-24.md) |
| [05-3300-guard.png](measurements/cp-hardware-2026-10-24/05-3300-guard.png) | XGS 3300: the guard; the portal's file replaced by an unknown version - the zone back to the host and the stream through it - then the release's file back and the zone in hardware again | [cp-hardware-2026-10-24.md](../measurements/cp-hardware-2026-10-24.md) |
| [06-136-hardware.png](measurements/cp-hardware-2026-10-24/06-136-hardware.png) | XGS 136: a zone in hardware; logged off at second 11, the client out of both tables by second 13, the user deleted and its connections taken out | [cp-hardware-2026-10-24.md](../measurements/cp-hardware-2026-10-24.md) |
| [07-136-hard.png](measurements/cp-hardware-2026-10-24/07-136-hard.png) | XGS 136: a two-minute hard timeout, the session ended 123 s after the login; the portal's count of 13 GB is the coprocessor's | [cp-hardware-2026-10-24.md](../measurements/cp-hardware-2026-10-24.md) |
| [08-136-idle.png](measurements/cp-hardware-2026-10-24/08-136-idle.png) | XGS 136: a one-minute idle timeout; the session stayed through a 100-second stream in hardware, which ipfw alone last saw up to 95 s before, and ended 81 s after the stream did | [cp-hardware-2026-10-24.md](../measurements/cp-hardware-2026-10-24.md) |
| [09-136-radius.png](measurements/cp-hardware-2026-10-24/09-136-radius.png) | XGS 136: RADIUS accounting; the interim and stop messages carry 7.5 and 8.9 GB to the client, the driver's count 8.9 GB | [cp-hardware-2026-10-24.md](../measurements/cp-hardware-2026-10-24.md) |
| [10-136-guard.png](measurements/cp-hardware-2026-10-24/10-136-guard.png) | XGS 136: the guard; an unknown version of the portal's file sends the zone to the host, the release's file brings it back | [cp-hardware-2026-10-24.md](../measurements/cp-hardware-2026-10-24.md) |

### measurements/cut-kept-2026-12-28/ (6)

The page: [cut-kept-2026-12-28.md](../measurements/cut-kept-2026-12-28.md).

| image | what it shows | used on |
|---|---|---|
| [136-changed.png](measurements/cut-kept-2026-12-28/136-changed.png) | The XGS 136 with the script as it is now: all three connections stop in the second of the cut, whether the setting was turned on three seconds before it or off five seconds after it | [cut-kept-2026-12-28.md](../measurements/cut-kept-2026-12-28.md) |
| [136-driver.png](measurements/cut-kept-2026-12-28/136-driver.png) | The XGS 136 with the changed driver as well: the three connections stop in the second of the cut | [cut-kept-2026-12-28.md](../measurements/cut-kept-2026-12-28.md) |
| [136.png](measurements/cut-kept-2026-12-28/136.png) | The XGS 136 with the script of v0.2.0-alpha.5: a connection made while the setting was on stops in the second of the cut; one made while it was off goes on with about 50 datagrams a second; one that was cut goes on five seconds later, when the setting is turned off | [cut-kept-2026-12-28.md](../measurements/cut-kept-2026-12-28.md) |
| [3300-changed.png](measurements/cut-kept-2026-12-28/3300-changed.png) | The XGS 3300 with the script as it is now: all three connections stop in the second of the cut, whether the setting was turned on three seconds before it or off five seconds after it | [cut-kept-2026-12-28.md](../measurements/cut-kept-2026-12-28.md) |
| [3300-driver.png](measurements/cut-kept-2026-12-28/3300-driver.png) | The XGS 3300 with the changed driver as well: the three connections without a tunnel stop in the second of the cut, and the two through the IPsec tunnel, with the setting on and with it off, in the second after it | [cut-kept-2026-12-28.md](../measurements/cut-kept-2026-12-28.md) |
| [3300.png](measurements/cut-kept-2026-12-28/3300.png) | The XGS 3300 with the script of v0.2.0-alpha.5: a connection without a tunnel stops in the second of the cut; one through a tunnel, and one made while the setting was off, go on with 50 datagrams a second; one that was cut goes on five seconds later, when the setting is turned off | [cut-kept-2026-12-28.md](../measurements/cut-kept-2026-12-28.md) |

### measurements/deaf-ring-wakes-2026-10-27/ (2)

The page: [deaf-ring-wakes-2026-10-27.md](../measurements/deaf-ring-wakes-2026-10-27.md).

| image | what it shows | used on |
|---|---|---|
| [01-second-3300-what-wakes-a-deaf-ring.png](measurements/deaf-ring-wakes-2026-10-27/01-second-3300-what-wakes-a-deaf-ring.png) | The five settings side by side on the second XGS 3300: 152 or 153 passes each, medians 3,071 to 3,196 Mbit/s; stalls 1, 2, 2, 0 and 2; rings the look found 100, 68, 81, 94 and 85; tries 33, 53 and 73, of which 0, 0 and 4 woke the handler; and the look's log of the MSI-X run, ring 5's handler entries 10,251,108 before the try and 10,251,109 after | [deaf-ring-wakes-2026-10-27.md](../measurements/deaf-ring-wakes-2026-10-27.md) |
| [02-second-3300-the-pending-bit-while-masked.png](measurements/deaf-ring-wakes-2026-10-27/02-second-3300-the-pending-bit-while-masked.png) | The second XGS 3300, 08:53:26 UTC, dp.look_wake 4, twenty minutes of the trigger-on soak: 152 passes, 45 tries at a deaf ring and the pending bit down in all 45 - look_pba_up 0, look_pba_down 45 - the handler run after 2; the look's log entries ending "woken with 4: pending 0" | [deaf-ring-wakes-2026-10-27.md](../measurements/deaf-ring-wakes-2026-10-27.md) |

### measurements/discoveries-2026-10-22/ (4)

| image | what it shows | used on |
|---|---|---|
| [01-xgs3300-switch-tcam.png](measurements/discoveries-2026-10-22/01-xgs3300-switch-tcam.png) | The XGS 3300's switch read through the coprocessor: the TCAM on for ports 1 to 10, 254 of 256 entries in use, entries 0, 1 and 254 decoded, every port's queues weighted | [discoveries-2026-10-22.md](../findings/discoveries-2026-10-22.md) |
| [02-xgs3300-coprocessor-log.png](measurements/discoveries-2026-10-22/02-xgs3300-coprocessor-log.png) | The XGS 3300's coprocessor log: Dragonfly starting with nDPI and its rules, its settings directory, its flow settings, and the transmit rate limit set for each front port | [discoveries-2026-10-22.md](../findings/discoveries-2026-10-22.md) |
| [03-xgs136-coprocessor-log.png](measurements/discoveries-2026-10-22/03-xgs136-coprocessor-log.png) | The XGS 136's coprocessor log: no Dragonfly and no /tmp/df_etc, the rate limit disabled, a random number generator and a watchdog | [discoveries-2026-10-22.md](../findings/discoveries-2026-10-22.md) |
| [where-each-capability-lives.svg](measurements/discoveries-2026-10-22/where-each-capability-lives.svg) | Where each capability found on 2026-10-22 lives: the host, the coprocessor's fast path and its own software, the switch and the front ports, with what is on both appliances and what on the XGS 3300 only | [discoveries-2026-10-22.md](../findings/discoveries-2026-10-22.md) |

### measurements/divert-to-2027-01-01/ (2)

The page: [divert-to-2027-01-01.md](../measurements/divert-to-2027-01-01.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs136-before-and-after.png](measurements/divert-to-2027-01-01/01-xgs136-before-and-after.png) | The runs on the XGS 136, the driver of 1.0.0-beta.1 beside the driver of this change: words that a rule of Suricata drops, sent late in a connection under a rule with Divert-to, and its speed | [divert-to-2027-01-01.md](../measurements/divert-to-2027-01-01.md) |
| [02-xgs3300-before-and-after.png](measurements/divert-to-2027-01-01/02-xgs3300-before-and-after.png) | The same on the XGS 3300: the words that a rule of Suricata drops, and the speed, with both drivers | [divert-to-2027-01-01.md](../measurements/divert-to-2027-01-01.md) |

### measurements/dos-probe-2026-10-19/ (2)

The page: [dos-probe-2026-10-19.md](../measurements/dos-probe-2026-10-19.md).

| image | what it shows | used on |
|---|---|---|
| [02-xgs3300-the-answers.png](measurements/dos-probe-2026-10-19/02-xgs3300-the-answers.png) | The DoS commands, with the coprocessor's answers: each not dispatched, and the stream untouched | [dos-probe-2026-10-19.md](../measurements/dos-probe-2026-10-19.md) |
| [03-xgs136-the-answers.png](measurements/dos-probe-2026-10-19/03-xgs136-the-answers.png) | The XGS 136's answers to the DoS commands: each refused with rc 0x8006, the stream untouched; the PC's address blurred | [dos-probe-2026-10-19.md](../measurements/dos-probe-2026-10-19.md) |

### measurements/dragonfly-2026-10-25/ (4)

The page: [dragonfly-2026-10-25.md](../measurements/dragonfly-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-sfos22-on-for-the-pcs-port.png](measurements/dragonfly-2026-10-25/01-sfos22-on-for-the-pcs-port.png) | The second XGS 3300, vendor version 22: Dragonfly turned on for oxp0, the PC's port - pings, DNS and HTTPS to the board answered, a stream through it at 9.67 Gbit/s; 1,621,926 more packets inspected, 6 flows exported in 2 messages, none failed; nothing on any of the host's 24 interfaces, its rings or the coprocessor's own interfaces | [dragonfly-2026-10-25.md](../measurements/dragonfly-2026-10-25.md) |
| [02-sfos22-the-tunnels-port.png](measurements/dragonfly-2026-10-25/02-sfos22-the-tunnels-port.png) | The second XGS 3300, vendor version 22: Dragonfly on for oxp12, where the tunnel's ESP from the first board arrives - plain traffic on the link answered and streamed at 9.02 Gbit/s, the tunnel's 10 pings none; the 10 replies received, sent for decryption, through Dragonfly, and counted nowhere after; off again, the tunnel answered | [dragonfly-2026-10-25.md](../measurements/dragonfly-2026-10-25.md) |
| [03-sfos23-the-tunnels-port.png](measurements/dragonfly-2026-10-25/03-sfos23-the-tunnels-port.png) | The first XGS 3300, vendor version 23: the same on oxp0, the tunnel's other end - plain traffic 5 of 5 and 8.89 Gbit/s, the tunnel 0 of 10; the 10 pings received, sent for decryption, through Dragonfly, and nothing after; off again, 5 of 5 | [dragonfly-2026-10-25.md](../measurements/dragonfly-2026-10-25.md) |
| [04-sfos21-xgs136-no-dragonfly.png](measurements/dragonfly-2026-10-25/04-sfos21-xgs136-no-dragonfly.png) | The XGS 136, vendor version 21: no line naming Dragonfly in its coprocessor's log, no /tmp/df_etc, no /opt/sophos/dragonfly; 176 fast-path counters, none of them Dragonfly's; no command to read its counters in vendor version 21's numbering | [dragonfly-2026-10-25.md](../measurements/dragonfly-2026-10-25.md) |

### measurements/driver-kept-2027-01-01/ (3)

The page: [driver-kept-2027-01-01.md](../measurements/driver-kept-2027-01-01.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs-updates-the-driver-row.png](measurements/driver-kept-2027-01-01/01-xgs-updates-the-driver-row.png) | XGS: Updates on the XGS 136: the row Driver says that the driver of the installed release did not work here, so the one that last worked is in its place | [driver-kept-2027-01-01.md](../measurements/driver-kept-2027-01-01.md) |
| [02-the-log.png](measurements/driver-kept-2027-01-01/02-the-log.png) | The log of the XGS 136: at 23:40:01 no front port has worked for 6 minutes, at 23:40:05 the driver that last worked here is in its place | [driver-kept-2027-01-01.md](../measurements/driver-kept-2027-01-01.md) |
| [03-xgs-problem-reports.png](measurements/driver-kept-2027-01-01/03-xgs-problem-reports.png) | XGS: Problem Reports on the XGS 136: a row with the kind "driver put back" | [driver-kept-2027-01-01.md](../measurements/driver-kept-2027-01-01.md) |

### measurements/esn-136-2026-10-20/ (9)

The page: [esn-136-2026-10-20.md](../measurements/esn-136-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-plain.png](measurements/esn-136-2026-10-20/01-plain.png) | The plain tunnel, for comparison | [esn-136-2026-10-20.md](../measurements/esn-136-2026-10-20.md) |
| [02-mode-esn.png](measurements/esn-136-2026-10-20/02-mode-esn.png) | The child made again with extended sequence numbers: the 3300 selects AES_GCM_16_256/EXT_SEQ; the 136's outbound association on the engine, its inbound one left to the kernel | [esn-136-2026-10-20.md](../measurements/esn-136-2026-10-20.md) |
| [03-esn-outbound.png](measurements/esn-136-2026-10-20/03-esn-outbound.png) | ESN outbound only: 866 Mbit/s from the 136, the 3300's kernel taking every frame the 136 encrypted | [esn-136-2026-10-20.md](../measurements/esn-136-2026-10-20.md) |
| [04-mode-esn-inbound.png](measurements/esn-136-2026-10-20/04-mode-esn-inbound.png) | The child made again with esn_decrypt on: the inbound association accepted by the engine | [esn-136-2026-10-20.md](../measurements/esn-136-2026-10-20.md) |
| [05-esn-both-ways.png](measurements/esn-136-2026-10-20/05-esn-both-ways.png) | ESN both ways for 90 seconds: 984 and 979 Mbit/s | [esn-136-2026-10-20.md](../measurements/esn-136-2026-10-20.md) |
| [06-esn-inbound-long.png](measurements/esn-136-2026-10-20/06-esn-inbound-long.png) | ESN inbound, four streams for three minutes: 985 Mbit/s, rx_bad and rx_nosa 0 | [esn-136-2026-10-20.md](../measurements/esn-136-2026-10-20.md) |
| [07-default-mode.png](measurements/esn-136-2026-10-20/07-default-mode.png) | The build that ships, after a reboot: both ESN associations accepted by the engine | [esn-136-2026-10-20.md](../measurements/esn-136-2026-10-20.md) |
| [08-default-run.png](measurements/esn-136-2026-10-20/08-default-run.png) | The build that ships: 387 and 983 Mbit/s | [esn-136-2026-10-20.md](../measurements/esn-136-2026-10-20.md) |
| [09-3300-kernel.png](measurements/esn-136-2026-10-20/09-3300-kernel.png) | The 3300's kernel ESP at the end: 5,796,289 in, no authentication failure, no replay | [esn-136-2026-10-20.md](../measurements/esn-136-2026-10-20.md) |

### measurements/esn-3300-2026-10-20/ (1)

The page: [esn-3300-2026-10-20.md](../measurements/esn-3300-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-esn-arriving-on-the-engine.png](measurements/esn-3300-2026-10-20/01-esn-arriving-on-the-engine.png) | The second XGS 3300 on module f7eede10, nothing set: an ESN association arriving on its engine through the 2026-10-12 sequence at 983 to 985 Mbit/s, then three minutes of 1,500-byte frames at 905 Mbit/s, 15,169,983 frames decrypted, no drop or authentication counter moved | [esn-3300-2026-10-20.md](../measurements/esn-3300-2026-10-20.md) |

### measurements/first-install-2026-11-05/ (1)

The page: [first-install-2026-11-05.md](../measurements/first-install-2026-11-05.md).

| image | what it shows | used on |
|---|---|---|
| [01-first-3300-first-install-not-reported.png](measurements/first-install-2026-11-05/01-first-3300-first-install-not-reported.png) | First XGS 3300: a module installed in this boot and never loaded - main's reporter files driver-absent, this change's does not; a module older than the boot is still reported | [first-install-2026-11-05.md](../measurements/first-install-2026-11-05.md) |

### measurements/flow-dscp-2026-10-24/ (6)

The page: [flow-dscp-2026-10-24.md](../measurements/flow-dscp-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-pf-mark-host-before-after.png](measurements/flow-dscp-2026-10-24/01-3300-pf-mark-host-before-after.png) | EF on the host path, then in hardware as before today - the mark lost both ways - and in hardware with pf's mark | [flow-dscp-2026-10-24.md](../measurements/flow-dscp-2026-10-24.md) |
| [02-3300-pf-mark-values.png](measurements/flow-dscp-2026-10-24/02-3300-pf-mark-values.png) | AF41 and CS1 carried both ways; 0xB9 kept with the host by the driver; no rule, no mark | [flow-dscp-2026-10-24.md](../measurements/flow-dscp-2026-10-24.md) |
| [03-3300-pf-mark-ecn.png](measurements/flow-dscp-2026-10-24/03-3300-pf-mark-ecn.png) | The sender asking for ECN: the data frames 0xba on the host path and in hardware, the acknowledgements 0xb8 | [flow-dscp-2026-10-24.md](../measurements/flow-dscp-2026-10-24.md) |
| [04-3300-override-instrument.png](measurements/flow-dscp-2026-10-24/04-3300-override-instrument.png) | The override by hand: off 0x0; 46, 184 and 10 written as 0xb8, 0xe0 and 0x28 | [flow-dscp-2026-10-24.md](../measurements/flow-dscp-2026-10-24.md) |
| [05-3300-final-build.png](measurements/flow-dscp-2026-10-24/05-3300-final-build.png) | The module as merged, 0fec828d: EF lost in hardware as before, and carried both ways with pf's mark | [flow-dscp-2026-10-24.md](../measurements/flow-dscp-2026-10-24.md) |
| [06-136-pf-mark.png](measurements/flow-dscp-2026-10-24/06-136-pf-mark.png) | The XGS 136: EF on the host path, lost in hardware as before, carried with pf's mark; AF41 carried; 0xB9 kept with the host | [flow-dscp-2026-10-24.md](../measurements/flow-dscp-2026-10-24.md) |

### measurements/flow-dscp-tunnel-2026-12-30/ (6)

The page: [flow-dscp-tunnel-2026-12-30.md](../measurements/flow-dscp-tunnel-2026-12-30.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-before.png](measurements/flow-dscp-tunnel-2026-12-30/01-3300-before.png) | The XGS 3300 with v0.2.0-alpha.6: a marked connection stays with the host, and the tunnel's header is 0x00 in every row | [flow-dscp-tunnel-2026-12-30.md](../measurements/flow-dscp-tunnel-2026-12-30.md) |
| [02-3300-after.png](measurements/flow-dscp-tunnel-2026-12-30/02-3300-after.png) | The XGS 3300 now: a mark of 0 goes into hardware, and the header around a packet of the host's has its DSCP | [flow-dscp-tunnel-2026-12-30.md](../measurements/flow-dscp-tunnel-2026-12-30.md) |
| [03-136-before.png](measurements/flow-dscp-tunnel-2026-12-30/03-136-before.png) | The XGS 136 with v0.2.0-alpha.6: the same twelve rows | [flow-dscp-tunnel-2026-12-30.md](../measurements/flow-dscp-tunnel-2026-12-30.md) |
| [04-136-after.png](measurements/flow-dscp-tunnel-2026-12-30/04-136-after.png) | The XGS 136 now: the same | [flow-dscp-tunnel-2026-12-30.md](../measurements/flow-dscp-tunnel-2026-12-30.md) |
| [05-host-ipv6-natt.png](measurements/flow-dscp-tunnel-2026-12-30/05-host-ipv6-natt.png) | Encrypted by the host's own code, by the coprocessor over IPv6, and by the coprocessor behind UDP, on both appliances | [flow-dscp-tunnel-2026-12-30.md](../measurements/flow-dscp-tunnel-2026-12-30.md) |
| [06-3300-switch-queue.png](measurements/flow-dscp-tunnel-2026-12-30/06-3300-switch-queue.png) | The switch's own counter for EF, before and now | [flow-dscp-tunnel-2026-12-30.md](../measurements/flow-dscp-tunnel-2026-12-30.md) |

### measurements/flow-dscp6-2026-10-24/ (4)

The page: [flow-dscp6-2026-10-24.md](../measurements/flow-dscp6-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-ipv6-mark-kept-with-the-host.png](measurements/flow-dscp6-2026-10-24/01-3300-ipv6-mark-kept-with-the-host.png) | IPv6 through the second XGS 3300: no rule, no mark; EF on the host path, written by pf both ways; EF as the driver keeps it, with the host | [flow-dscp6-2026-10-24.md](../measurements/flow-dscp6-2026-10-24.md) |
| [02-3300-override-ipv4-then-ipv6.png](measurements/flow-dscp6-2026-10-24/02-3300-override-ipv4-then-ipv6.png) | The override by hand on one path and one build: IPv4 0xb8 both ways, IPv6 0x00 both ways at 46 and at 10 | [flow-dscp6-2026-10-24.md](../measurements/flow-dscp6-2026-10-24.md) |
| [03-136-ipv6-mark-in-hardware.png](measurements/flow-dscp6-2026-10-24/03-136-ipv6-mark-in-hardware.png) | IPv6 through the XGS 136: no rule, no mark; EF on the host path; EF kept with the host as the driver has it; EF and AF41 made in hardware with the mark, and lost | [flow-dscp6-2026-10-24.md](../measurements/flow-dscp6-2026-10-24.md) |
| [04-both-final-builds.png](measurements/flow-dscp6-2026-10-24/04-both-final-builds.png) | The modules as merged: IPv6 with EF kept with the host on both, 0xb8; the XGS 136's instrument, in hardware, 0x00 | [flow-dscp6-2026-10-24.md](../measurements/flow-dscp6-2026-10-24.md) |

### measurements/flowid-136-2026-11-11/ (9)

The page: [flowid-136-2026-11-11.md](../measurements/flowid-136-2026-11-11.md).

| image | what it shows | used on |
|---|---|---|
| [01-ips-udp8-flowid0.png](measurements/flowid-136-2026-11-11/01-ips-udp8-flowid0.png) | IPS, eight UDP flows, the setting at 0: 232 Mbit/s received, 62 % dropped at the ring | [flowid-136-2026-11-11.md](../measurements/flowid-136-2026-11-11.md) |
| [02-ips-udp8-flowid1.png](measurements/flowid-136-2026-11-11/02-ips-udp8-flowid1.png) | IPS, eight UDP flows, the setting at 1: 283 Mbit/s received, 26 % dropped at the ring, the CPUs 95 % busy | [flowid-136-2026-11-11.md](../measurements/flowid-136-2026-11-11.md) |
| [03-ips-tcp8-flowid0.png](measurements/flowid-136-2026-11-11/03-ips-tcp8-flowid0.png) | IPS, eight TCP streams, the setting at 0: 935 Mbit/s | [flowid-136-2026-11-11.md](../measurements/flowid-136-2026-11-11.md) |
| [04-ips-tcp8-flowid1.png](measurements/flowid-136-2026-11-11/04-ips-tcp8-flowid1.png) | IPS, eight TCP streams, the setting at 1: 936 Mbit/s | [flowid-136-2026-11-11.md](../measurements/flowid-136-2026-11-11.md) |
| [05-ips-udp1-flowid1.png](measurements/flowid-136-2026-11-11/05-ips-udp1-flowid1.png) | IPS, one UDP flow, the setting at 1: every frame in one queue, 227 Mbit/s | [flowid-136-2026-11-11.md](../measurements/flowid-136-2026-11-11.md) |
| [06-plain-tcp8-flowid0.png](measurements/flowid-136-2026-11-11/06-plain-tcp8-flowid0.png) | No IPS, eight TCP streams, the setting at 0: 938 Mbit/s | [flowid-136-2026-11-11.md](../measurements/flowid-136-2026-11-11.md) |
| [07-plain-tcp8-flowid1.png](measurements/flowid-136-2026-11-11/07-plain-tcp8-flowid1.png) | No IPS, eight TCP streams, the setting at 1: 949 Mbit/s | [flowid-136-2026-11-11.md](../measurements/flowid-136-2026-11-11.md) |
| [08-plain-udp8-flowid0.png](measurements/flowid-136-2026-11-11/08-plain-udp8-flowid0.png) | No IPS, eight UDP flows, the setting at 0: 358 Mbit/s, the CPUs 58 % busy | [flowid-136-2026-11-11.md](../measurements/flowid-136-2026-11-11.md) |
| [09-plain-udp8-flowid1.png](measurements/flowid-136-2026-11-11/09-plain-udp8-flowid1.png) | No IPS, eight UDP flows, the setting at 1: 387 Mbit/s, the CPUs 48 % busy | [flowid-136-2026-11-11.md](../measurements/flowid-136-2026-11-11.md) |

### measurements/frontports-2026-10-25/ (5)

The page: [frontports-2026-10-25.md](../measurements/frontports-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-sfos22-a-frame-for-the-other-port.png](measurements/frontports-2026-10-25/01-sfos22-a-frame-for-the-other-port.png) | The second XGS 3300, vendor version 22: ten frames into its Port6 addressed to the MAC of the device on its Port8 - the switch took in 10 at port 6 and sent out none at port 8, none arrived, none on the host's captures, and the fast path dropped all ten as not addressed to the port | [frontports-2026-10-25.md](../measurements/frontports-2026-10-25.md) |
| [02-sfos22-routed-a-rule-the-states-killed.png](measurements/frontports-2026-10-25/02-sfos22-routed-a-rule-the-states-killed.png) | The second XGS 3300: routed between Port6 and Port8 - pings and a connect through, a stream at 710 Mbit/s in hardware; the block rule: the stream on at 712 and 713, new pings none and the connect refused, the rule's count 7; the states killed: the stream at 0 and out of hardware; the rule removed: through again | [frontports-2026-10-25.md](../measurements/frontports-2026-10-25.md) |
| [03-sfos21-xgs136-a-frame-for-the-other-port.png](measurements/frontports-2026-10-25/03-sfos21-xgs136-a-frame-for-the-other-port.png) | The XGS 136, vendor version 21: the same into its Port7 - the switch took in 10 at port 7 and sent out none at port 8, none arrived, and the host saw the ten on Port7 | [frontports-2026-10-25.md](../measurements/frontports-2026-10-25.md) |
| [04-sfos21-xgs136-routed-a-rule-the-states-killed.png](measurements/frontports-2026-10-25/04-sfos21-xgs136-routed-a-rule-the-states-killed.png) | The XGS 136: the same between its Port7 and Port8 - the stream at 912 Mbit/s in hardware; with the rule, on at 899 and 893 while new pings and the connect were refused; the states killed: 0, out of hardware; the rule removed: through again | [frontports-2026-10-25.md](../measurements/frontports-2026-10-25.md) |
| [05-three-boards-the-tcam.png](measurements/frontports-2026-10-25/05-three-boards-the-tcam.png) | Each board's TCAM as its firmware leaves it: on for ports 1 to 10 and off for port 0 on all three; 254 of 256 entries in use on both XGS 3300s, vendor version 22 and 23, and on the XGS 136 a walk of the entries that did not end | [frontports-2026-10-25.md](../measurements/frontports-2026-10-25.md) |

### measurements/full-disk-2027-01-01/ (2)

The page: [full-disk-2027-01-01.md](../measurements/full-disk-2027-01-01.md).

| image | what it shows | used on |
|---|---|---|
| [01-taken-up-again-on-a-full-disk.png](measurements/full-disk-2027-01-01/01-taken-up-again-on-a-full-disk.png) | The console of the XGS 136: the fast path taken as stopped at 11:17:22, the coprocessor taken up again from 11:17:43, its fast path back at 11:18:25, and the recovery over after 87 s; beside it 0 KB left before, 1,417,888 KB while the recovery runs and 0 KB behind it, the addresses 7, 2 and 7 again | [full-disk-2027-01-01.md](../measurements/full-disk-2027-01-01.md) |
| [02-xgs-log-file.png](measurements/full-disk-2027-01-01/02-xgs-log-file.png) | XGS: Log File on the XGS 136, searched for "disk is full": at 11:17:43 and 11:20:09 the coprocessor is taken up again with room taken from what ZFS keeps back, at 11:26:21 that is not done because nothing is left, and at 11:34:01 the restart is not done because OPNsense would start without its network | [full-disk-2027-01-01.md](../measurements/full-disk-2027-01-01.md) |

### measurements/gate-again-2026-12-27/ (3)

The page: [gate-again-2026-12-27.md](../measurements/gate-again-2026-12-27.md).

| image | what it shows | used on |
|---|---|---|
| [136.png](measurements/gate-again-2026-12-27/136.png) | The XGS 136 with the driver of v0.2.0-alpha.5: with their entries kept both downloads are carried by nobody four seconds after the gate is open again and are given up; let go of, both go on in hardware | [gate-again-2026-12-27.md](../measurements/gate-again-2026-12-27.md) |
| [3300-new.png](measurements/gate-again-2026-12-27/3300-new.png) | The XGS 3300 with the driver of v0.2.0-alpha.5 and the script as it is now: both downloads are in hardware again four seconds after the gate is open, the long one after 1.1 seconds without a byte | [gate-again-2026-12-27.md](../measurements/gate-again-2026-12-27.md) |
| [3300.png](measurements/gate-again-2026-12-27/3300.png) | The XGS 3300 with the driver of v0.2.0-alpha.5: with its entry kept the download of 2,000,000 bytes at a time is carried by nobody and given up after 21.6 seconds, and the long one goes on; let go of, both go on in hardware | [gate-again-2026-12-27.md](../measurements/gate-again-2026-12-27.md) |

### measurements/giu-goodbye-2026-10-25/ (1)

The page: [giu-goodbye-2026-10-25.md](../measurements/giu-goodbye-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [02-sfos21-six-reloads-goodbye-first.png](measurements/giu-goodbye-2026-10-25/02-sfos21-six-reloads-goodbye-first.png) | Six reloads of the XGS 136 with npuep.ko a20cdaf6 in /root/giu741: the first unloads the previous build and its PF_DISABLE fails, the command never taken; the other five say "giu: datapath disabled"; each new load has all fourteen ports confirmed and a ping to the second XGS 3300 answered | [giu-goodbye-2026-10-25.md](../measurements/giu-goodbye-2026-10-25.md) |

### measurements/gone-quick-2026-12-27/ (1)

| image | what it shows | used on |
|---|---|---|
| [01-136-three-recoveries.png](measurements/gone-quick-2026-12-27/01-136-three-recoveries.png) | XGS 136, three recoveries with 1,000 downloads in hardware: with v0.2.0-alpha.5's driver the unload took 113 and 121 s and the front ports were back after 139 and 145 s; with the driver mended 1 s and 41 s. The fan-control service was ended by its watchdog in the first and went on in the other two | [the-recovery-stood-in-the-unload-on-the-armada.md](../findings/the-recovery-stood-in-the-unload-on-the-armada.md) |

### measurements/hand-back-2026-11-17/ (2)

The page: [hand-back-2026-11-17.md](../measurements/hand-back-2026-11-17.md).

| image | what it shows | used on |
|---|---|---|
| [01-main-stays-dropped.png](measurements/hand-back-2026-11-17/01-main-stays-dropped.png) | hwdrop.py as on main: the stream dropped by the cut stays dropped after its address leaves the list | [hand-back-2026-11-17.md](../measurements/hand-back-2026-11-17.md) |
| [02-branch-handed-back.png](measurements/hand-back-2026-11-17/02-branch-handed-back.png) | With release_addresses: handed back at the next run of cut.py, and on again at 128 MB each 5 s | [hand-back-2026-11-17.md](../measurements/hand-back-2026-11-17.md) |

### measurements/heartbeat-2026-10-22/ (12)

The page: [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-state.png](measurements/heartbeat-2026-10-22/01-3300-state.png) | XGS 3300, octep.ko 7937346d: 1,092 beats sent, 1,084 answered and 8 answered too late (unmatched), the fast path's own count of control messages from the host 1,092; one late, one taken as stopped and one revival, from the run below; the first answer of the boot in 139 microseconds | [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md) |
| [02-3300-a-minute-of-beats.png](measurements/heartbeat-2026-10-22/02-3300-a-minute-of-beats.png) | XGS 3300, a minute of beats: every one answered, 129 to 139 microseconds | [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md) |
| [03-3300-four-streams-through-it.png](measurements/heartbeat-2026-10-22/03-3300-four-streams-through-it.png) | XGS 3300, four streams down through it at 6.13 Gbit/s: every beat answered, 20 to 131 microseconds | [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md) |
| [04-3300-fast-path-stopped-45-s.png](measurements/heartbeat-2026-10-22/04-3300-fast-path-stopped-45-s.png) | XGS 3300, usfp stopped on the coprocessor for 45 seconds: late after 19 s, taken as stopped at 30 s, alive again after 48 s without an answer, revivals 1; the eight beats sent while it was stopped answered when it came back, as unmatched; the longest answer 3.85 s, the beat sent just before it went on | [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md) |
| [05-136-state.png](measurements/heartbeat-2026-10-22/05-136-state.png) | XGS 136, npuep.ko 925b6378, as installed: the heartbeat off, nothing sent, the fast path counting no control message from the host | [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md) |
| [06-136-heartbeat-turned-on-30-s.png](measurements/heartbeat-2026-10-22/06-136-heartbeat-turned-on-30-s.png) | XGS 136, the heartbeat turned on for 30 seconds: 7 beats sent, none answered, the fast path's FROM_KN_DROP_CMSG 7 - waiting, late at 15 s, taken as stopped at 30 s - then off again | [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md) |
| [07-3300-four-streams-heartbeat-off.png](measurements/heartbeat-2026-10-22/07-3300-four-streams-heartbeat-off.png) | XGS 3300, the same four streams with the heartbeat off: 5.90 Gbit/s | [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md) |
| [08-3300-stopped-restart-after-2-min.png](measurements/heartbeat-2026-10-22/08-3300-stopped-restart-after-2-min.png) | XGS 3300, set to restart after 2 minutes: usfp stopped for 200 seconds - late, then taken as stopped at 30 s, the appliance gone at 158 s without an answer, and back after the boot with the heartbeat answering | [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md) |
| [09-3300-after-the-restart.png](measurements/heartbeat-2026-10-22/09-3300-after-the-restart.png) | XGS 3300 after it: the watcher's line in the log - not answered for 158 s, restarting as XGS: Settings says - two restarts in 24 hours (this and a first test), the fast-path-stopped report in the queue, and both shutdowns clean | [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md) |
| [10-136-state-beats-taken.png](measurements/heartbeat-2026-10-22/10-136-state-beats-taken.png) | XGS 136, npuep.ko a38947c1: 46 beats sent, 46 taken and 46 counted by the fast path; two stops of 40 seconds, each late, then taken as stopped, then answering again after 41 and 44 s | [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md) |
| [11-136-fast-path-stopped-40-s.png](measurements/heartbeat-2026-10-22/11-136-fast-path-stopped-40-s.png) | XGS 136, usfp stopped for 40 seconds, sampled on the appliance itself - this PC reaches it through the fast path: the beat sent at the stop not taken, late at 15 s, taken as stopped at 30 s, and taken, answering again, once usfp went on | [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md) |
| [12-136-what-answers-with-usfp-stopped.png](measurements/heartbeat-2026-10-22/12-136-what-answers-with-usfp-stopped.png) | XGS 136, usfp stopped for 25 seconds and everything asked: the ping through the front ports lost, the RPC channel's two reads answered at once, the heartbeat's beat waiting to be taken - late at 15 s - and taken once usfp went on | [heartbeat-2026-10-22.md](../measurements/heartbeat-2026-10-22.md) |

### measurements/host-stop-2026-12-29/ (2)

The page: [host-stop-2026-12-29.md](../measurements/host-stop-2026-12-29.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs-3300.png](measurements/host-stop-2026-12-29/01-xgs-3300.png) | The XGS 3300 after its three restarts: the chipset's record names the hardware watchdog each time, and the timer does not run; watchdogd stopped as released ends with 1 s left at +128 s, and with the change goes on at +130 s with 30 s left; two records in /var/crash, 543,232 and 488,960 bytes, and the report of each: the host stopped, and its kernel wrote down what each processor was doing, with watchdogd as stopped by a signal, and a kernel panic | [host-stop-2026-12-29.md](../measurements/host-stop-2026-12-29.md) |
| [02-xgs-136.png](measurements/host-stop-2026-12-29/02-xgs-136.png) | The XGS 136 after its five restarts: the chipset's record names the hardware watchdog each time, and the timer does not run; three records in /var/crash, the report of the stop, and the report of the last restart, made with the kernel's clock stopped: a record was armed and none was written, for the clock had stopped as well or the disk took nothing | [host-stop-2026-12-29.md](../measurements/host-stop-2026-12-29.md) |

### measurements/hw-counters-2026-10-19/ (8)

The page: [hw-counters-2026-10-19.md](../measurements/hw-counters-2026-10-19.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs3300-4gb.png](measurements/hw-counters-2026-10-19/01-xgs3300-4gb.png) | Run 1: 4,000,000,000 bytes, counted by the coprocessor and by pf, against what the VM received | [hw-counters-2026-10-19.md](../measurements/hw-counters-2026-10-19.md) |
| [02-xgs3300-4gb-retransmissions.png](measurements/hw-counters-2026-10-19/02-xgs3300-4gb-retransmissions.png) | Run 2: the same, with the PC's retransmission count | [hw-counters-2026-10-19.md](../measurements/hw-counters-2026-10-19.md) |
| [03-xgs3300-reused-slot.png](measurements/hw-counters-2026-10-19/03-xgs3300-reused-slot.png) | Run 3: a connection on a slot that had just carried a stream, counted from its own first byte | [hw-counters-2026-10-19.md](../measurements/hw-counters-2026-10-19.md) |
| [04-xgs3300-given-to-pf.png](measurements/hw-counters-2026-10-19/04-xgs3300-given-to-pf.png) | Run 4: the coprocessor's counts given to pf - its states, and the rules that passed them | [hw-counters-2026-10-19.md](../measurements/hw-counters-2026-10-19.md) |
| [05-xgs3300-port-counts.png](measurements/hw-counters-2026-10-19/05-xgs3300-port-counts.png) | The port counts, summed over every message: a stream in hardware, and the same through the host | [hw-counters-2026-10-19.md](../measurements/hw-counters-2026-10-19.md) |
| [06-xgs3300-sessions-page.png](measurements/hw-counters-2026-10-19/06-xgs3300-sessions-page.png) | Firewall: Diagnostics: Sessions with the coprocessor's counts given to pf: each stream at 80 GB and more | [hw-counters-2026-10-19.md](../measurements/hw-counters-2026-10-19.md) |
| [07-xgs3300-port-counts-applied.png](measurements/hw-counters-2026-10-19/07-xgs3300-port-counts-applied.png) | The port counts added to the interfaces' counters: without, the host's interfaces saw 45 packets of a 6.65 GB stream; with, the whole of it | [hw-counters-2026-10-19.md](../measurements/hw-counters-2026-10-19.md) |
| [08-xgs3300-traffic-graph.png](measurements/hw-counters-2026-10-19/08-xgs3300-traffic-graph.png) | Reporting: Traffic for F1 and F2 with the port counts added: two streams in hardware at about 4.5 Gbit/s | [hw-counters-2026-10-19.md](../measurements/hw-counters-2026-10-19.md) |

### measurements/ids-note-2026-10-24/ (6)

The page: [ids-note-2026-10-24.md](../measurements/ids-note-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-ids-mode-and-the-coprocessor.png](measurements/ids-note-2026-10-24/01-3300-ids-mode-and-the-coprocessor.png) | XGS 3300: the Intrusion Detection in IDS mode on F1; with the flow maker on, a 10 s stream of 4.24 GB in hardware and 63 packets captured by Suricata; with it off, 2,148,522 | [ids-note-2026-10-24.md](../measurements/ids-note-2026-10-24.md) |
| [02-136-ids-mode-and-the-coprocessor.png](measurements/ids-note-2026-10-24/02-136-ids-mode-and-the-coprocessor.png) | XGS 136: the same on Port8; with the flow maker on, 92,123 packets captured - about the first second of the stream; with it off, 1,613,702 | [ids-note-2026-10-24.md](../measurements/ids-note-2026-10-24.md) |
| [03-3300-overview-the-note.png](measurements/ids-note-2026-10-24/03-3300-overview-the-note.png) | XGS 3300, XGS: Overview: the Intrusion Detection listens on F1 in IDS mode, and the warning above the page says what Suricata does not see and what to do | [ids-note-2026-10-24.md](../measurements/ids-note-2026-10-24.md) |
| [04-3300-overview-the-note-arabic.png](measurements/ids-note-2026-10-24/04-3300-overview-the-note-arabic.png) | The same in Arabic | [ids-note-2026-10-24.md](../measurements/ids-note-2026-10-24.md) |
| [05-3300-settings-the-note.png](measurements/ids-note-2026-10-24/05-3300-settings-the-note.png) | XGS 3300, XGS: Settings: the same warning above the tabs, over the settings it names | [ids-note-2026-10-24.md](../measurements/ids-note-2026-10-24.md) |
| [06-136-overview-the-note.png](measurements/ids-note-2026-10-24/06-136-overview-the-note.png) | XGS 136, XGS: Overview: the warning for its Port8 | [ids-note-2026-10-24.md](../measurements/ids-note-2026-10-24.md) |

### measurements/iftable-why-2026-10-24/ (2)

The page: [iftable-why-2026-10-24.md](../measurements/iftable-why-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-136-the-line-and-verify.png](measurements/iftable-why-2026-10-24/01-136-the-line-and-verify.png) | The XGS 136: dev.npuep.0.iftable reading confirmed, and verify.sh passing with the model, assembly AMDA0201-0003 and board revision 08 at the top | [iftable-why-2026-10-24.md](../measurements/iftable-why-2026-10-24.md) |
| [02-136-verify-printing-a-table-not-confirmed.png](measurements/iftable-why-2026-10-24/02-136-verify-printing-a-table-not-confirmed.png) | verify.sh with the sample line: FAIL, the reason under it, the driver's messages from the boot under that | [iftable-why-2026-10-24.md](../measurements/iftable-why-2026-10-24.md) |

### measurements/image-136-2026-10-21/ (1)

The page: [image-136-2026-10-21.md](../measurements/image-136-2026-10-21.md).

| image | what it shows | used on |
|---|---|---|
| [01-installed-updated-restored.png](measurements/image-136-2026-10-21/01-installed-updated-restored.png) | The XGS 136's own record: the release the image installed, the driver built at the first boot from
the sources the image carries, the update to 26.7.7 with the reboot held until the driver was built
for the new kernel, and the IPsec offload, ports and route after the restored configuration | [image-136-2026-10-21.md](../measurements/image-136-2026-10-21.md) |

### measurements/inspect-2026-10-23/ (15)

The page: [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-tcp-to-the-inspector.png](measurements/inspect-2026-10-23/01-3300-tcp-to-the-inspector.png) | XGS 3300, TCP, sent to the inspector: 30 frames counted as sent, no error, none back, nothing delivered; the stream at 3,720 Mbit/s again once forwarded | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [02-3300-udp-to-the-inspector.png](measurements/inspect-2026-10-23/02-3300-udp-to-the-inspector.png) | XGS 3300, UDP at 300 Mbit/s: 167,677 frames sent to the inspector in six seconds, no error, none back, the last frame with an unclaimed tag a control message | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [03-136-tcp-to-the-inspector.png](measurements/inspect-2026-10-23/03-136-tcp-to-the-inspector.png) | XGS 136, TCP: 48 frames sent to the inspector, none back, nothing delivered; 1,006 Mbit/s again once forwarded | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [04-136-udp-to-the-inspector.png](measurements/inspect-2026-10-23/04-136-udp-to-the-inspector.png) | XGS 136, UDP at 300 Mbit/s: 151,867 frames sent to the inspector, no error, none back | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [05-3300-tcp-inspected-and-back.png](measurements/inspect-2026-10-23/05-3300-tcp-inspected-and-back.png) | XGS 3300, a TCP stream set to inspection and handed straight back by the driver: 4,856 Mbit/s, every frame through this host and back, none dropped | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [06-3300-udp-inspected-and-back.png](measurements/inspect-2026-10-23/06-3300-udp-inspected-and-back.png) | XGS 3300, a UDP stream at 300 Mbit/s, the same: all of it delivered | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [07-3300-suricata-blocks-udp-passes-tcp.png](measurements/inspect-2026-10-23/07-3300-suricata-blocks-udp-passes-tcp.png) | XGS 3300, Suricata in IPS mode on oxips0: the UDP stream to port 5204 blocked by its rule, a TCP stream through it at 3,230 Mbit/s | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [08-3300-inspected-then-hardware.png](measurements/inspect-2026-10-23/08-3300-inspected-then-hardware.png) | XGS 3300, inspection then hardware: a new TCP stream inspected by Suricata for its first megabyte, then forwarded in hardware at 3.82 Gbit/s; a new UDP stream to the blocked port dropped by Suricata | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [09-136-tcp-inspected-and-back.png](measurements/inspect-2026-10-23/09-136-tcp-inspected-and-back.png) | XGS 136, a TCP stream set to inspection and handed straight back by the driver through the inspector's function: the link full, 401,868 frames there and back, none dropped | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [10-136-udp-inspected-and-back.png](measurements/inspect-2026-10-23/10-136-udp-inspected-and-back.png) | XGS 136, a UDP stream at 300 Mbit/s, the same: 326 Mbit/s at the far end, all of it | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [11-136-inspected-then-hardware.png](measurements/inspect-2026-10-23/11-136-inspected-then-hardware.png) | XGS 136, inspection then hardware: a new TCP stream through Suricata, then forwarded in hardware at 930 Mbit/s; a new UDP stream to the blocked port dropped by Suricata, 199,507 drop events | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [12-136-the-ids-service-on-oxips0.png](measurements/inspect-2026-10-23/12-136-the-ids-service-on-oxips0.png) | XGS 136, Inspect, then hardware through OPNsense's Intrusion Detection service: a new TCP stream inspected, alerted on, then carried in hardware at 941 Mbit/s; a new UDP stream blocked by a drop rule | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [13-3300-the-ids-service-on-oxips0.png](measurements/inspect-2026-10-23/13-3300-the-ids-service-on-oxips0.png) | XGS 3300, Inspect, then hardware through OPNsense's Intrusion Detection service: a new TCP stream inspected, alerted on, then carried in hardware at 3.98 Gbit/s; a new UDP stream blocked by a drop rule | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [14-3300-longer-frames-and-vlans.png](measurements/inspect-2026-10-23/14-3300-longer-frames-and-vlans.png) | XGS 3300, octep.ko 9a93d9bf, inspected, then in hardware: between two ports and from a VLAN, with ordinary frames and with longer ones, every TCP connection whole; longer frames lose two of 3,000 datagrams and the connection is given back to the host once | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |
| [15-136-longer-frames-and-vlans.png](measurements/inspect-2026-10-23/15-136-longer-frames-and-vlans.png) | XGS 136, npuep.ko cf6801c9, inspected, then in hardware: by a port and by a VLAN, with ordinary frames and with longer ones, every TCP connection whole and at most one of 3,000 datagrams missing; with longer frames given back to the host once | [inspect-2026-10-23.md](../measurements/inspect-2026-10-23.md) |

### measurements/inspect-queue-2027-01-02/ (1)

The page: [inspect-queue-2027-01-02.md](../measurements/inspect-queue-2027-01-02.md).

| image | what it shows | used on |
|---|---|---|
| [01-before-and-after.png](measurements/inspect-queue-2027-01-02/01-before-and-after.png) | The queue in front of the Intrusion Detection with 1,024 packets and with 4,096, load by load: on the XGS 136 34,001 of 39,737,006 packets lost with 1,024 and none of 108,863,398 with 4,096, on the XGS 3300 822 of 22,707,198 and none of 24,866,753 | [inspect-queue-2027-01-02.md](../measurements/inspect-queue-2027-01-02.md) |

### measurements/inspect-table-2026-12-27/ (1)

The page: [inspect-table-2026-12-27.md](../measurements/inspect-table-2026-12-27.md).

| image | what it shows | used on |
|---|---|---|
| [01-lost.png](measurements/inspect-table-2026-12-27/01-lost.png) | Frames given to Suricata in twenty minutes, and lost because the driver no longer knew the way back: on the XGS 136 7,862 of 4,819,774 before and 1 of 4,795,813 with the change, on the XGS 3300 3,534 of 1,452,459 before and none of 1,412,361 with the change | [inspect-table-2026-12-27.md](../measurements/inspect-table-2026-12-27.md) |

### measurements/inspector-ring-2027-01-02/ (1)

The page: [inspector-ring-2027-01-02.md](../measurements/inspector-ring-2027-01-02.md).

| image | what it shows | used on |
|---|---|---|
| [01-before-and-after.png](measurements/inspector-ring-2027-01-02/01-before-and-after.png) | The same traffic inspected with the clock alone and with a look every 50 microseconds: one upload 188 and 646 Mbit/s in the middle on the XGS 3300, 278 and 565 on the XGS 136 | [inspector-ring-2027-01-02.md](../measurements/inspector-ring-2027-01-02.md) |

### measurements/ips-speed-2026-11-11/ (2)

The page: [ips-speed-2026-11-11.md](../measurements/ips-speed-2026-11-11.md).

| image | what it shows | used on |
|---|---|---|
| [01-tcp8-both-modes.png](measurements/ips-speed-2026-11-11/01-tcp8-both-modes.png) | XGS 136, IPS on Port8, eight TCP streams: 934 Mbit/s with the host carrying every frame, CPUs 36 % busy; 948 Mbit/s with Inspect, then hardware, 7,621 frames through the inspector, CPUs 2 % busy | [ips-speed-2026-11-11.md](../measurements/ips-speed-2026-11-11.md) |
| [02-tls-both-modes.png](measurements/ips-speed-2026-11-11/02-tls-both-modes.png) | Twenty HTTPS requests through the XGS 136 in each mode, all answered; Suricata's statistics held no TLS count yet at either read | [ips-speed-2026-11-11.md](../measurements/ips-speed-2026-11-11.md) |

### measurements/ips-threads-2026-11-15/ (5)

The page: [ips-threads-2026-11-15.md](../measurements/ips-threads-2026-11-15.md).

| image | what it shows | used on |
|---|---|---|
| [01-eight-streams-one-ring-and-four.png](measurements/ips-threads-2026-11-15/01-eight-streams-one-ring-and-four.png) | The XGS 3300, IPS on Port4, eight TCP streams: one ring, 941 Mbit/s and one thread; saved at 4, Suricata restarted with 16 worker threads; four rings, 941 Mbit/s over four threads | [ips-threads-2026-11-15.md](../measurements/ips-threads-2026-11-15.md) |
| [02-four-rules-one-ring-and-four.png](measurements/ips-threads-2026-11-15/02-four-rules-one-ring-and-four.png) | The XGS 3300, four synthetic rules, sixteen senders of 1 MiB: one ring, 6 Mbit/s and 10 connections failed, one thread at 99.9 %; four rings, 31 and 29 Mbit/s and none failed; one ring again, 5 Mbit/s and 16 failed | [ips-threads-2026-11-15.md](../measurements/ips-threads-2026-11-15.md) |
| [03-a-connection-on-one-ring.png](measurements/ips-threads-2026-11-15/03-a-connection-on-one-ring.png) | The XGS 3300's eight receive rings' interrupts over a run: one connection on one ring, four and eight spread over several | [ips-threads-2026-11-15.md](../measurements/ips-threads-2026-11-15.md) |
| [04-the-setting.png](measurements/ips-threads-2026-11-15/04-the-setting.png) | XGS: Settings on the second XGS 3300, the Security tab with full help: Inspection threads per port, empty | [ips-threads-2026-11-15.md](../measurements/ips-threads-2026-11-15.md) |
| [05-the-setting-in-arabic.png](measurements/ips-threads-2026-11-15/05-the-setting-in-arabic.png) | XGS: Settings on the second XGS 3300 in Arabic, the Security tab with full help: Inspection threads per port | [ips-threads-2026-11-15.md](../measurements/ips-threads-2026-11-15.md) |

### measurements/ipsec-directions-2026-11-11/ (9)

The page: [ipsec-directions-2026-11-11.md](../measurements/ipsec-directions-2026-11-11.md).

| image | what it shows | used on |
|---|---|---|
| [01-2026-11-10-tunnel-pc-to-136.png](measurements/ipsec-directions-2026-11-11/01-2026-11-10-tunnel-pc-to-136.png) | 2026-11-10, PC to XGS 136 through the tunnel: 923 Mbit/s, its engine decrypting 130,023 packets, its CPUs 8 % busy | [ipsec-directions-2026-11-11.md](../measurements/ipsec-directions-2026-11-11.md) |
| [02-2026-11-10-tunnel-136-to-pc.png](measurements/ipsec-directions-2026-11-11/02-2026-11-10-tunnel-136-to-pc.png) | 2026-11-10, XGS 136 to PC through the tunnel: 767 Mbit/s, its CPUs 5 % busy | [ipsec-directions-2026-11-11.md](../measurements/ipsec-directions-2026-11-11.md) |
| [03-2026-11-10-clear-pc-to-136.png](measurements/ipsec-directions-2026-11-11/03-2026-11-10-clear-pc-to-136.png) | 2026-11-10, PC to XGS 136 in clear on the other link, to 10.99.67.x: 853 Mbit/s, its engine unused, its CPUs 26 % busy | [ipsec-directions-2026-11-11.md](../measurements/ipsec-directions-2026-11-11.md) |
| [04-2026-11-10-clear-136-to-pc.png](measurements/ipsec-directions-2026-11-11/04-2026-11-10-clear-136-to-pc.png) | 2026-11-10, XGS 136 to PC in clear on the other link: 840 Mbit/s, its CPUs 14 % busy | [ipsec-directions-2026-11-11.md](../measurements/ipsec-directions-2026-11-11.md) |
| [05-tunnel-one-stream-each-way.png](measurements/ipsec-directions-2026-11-11/05-tunnel-one-stream-each-way.png) | 2026-11-11, tunnel up, one stream each way: 771 Mbit/s into the XGS 136, 967 out of it, its CPUs 7 % busy both times | [ipsec-directions-2026-11-11.md](../measurements/ipsec-directions-2026-11-11.md) |
| [06-four-streams-and-udp.png](measurements/ipsec-directions-2026-11-11/06-four-streams-and-udp.png) | Four streams, 985 and 977 Mbit/s; UDP at 900 Mbit/s through the tunnel, 0.58 % lost into the XGS 136 and 15 % out of it, its engine given every datagram it sent | [ipsec-directions-2026-11-11.md](../measurements/ipsec-directions-2026-11-11.md) |
| [07-pc-udp-without-tunnel.png](measurements/ipsec-directions-2026-11-11/07-pc-udp-without-tunnel.png) | XGS 3300's host straight to the PC over F1, no tunnel: 14 % of the UDP lost at 900 Mbit/s, 0.61 % at 700 | [ipsec-directions-2026-11-11.md](../measurements/ipsec-directions-2026-11-11.md) |
| [08-ike-twenty-handshakes.png](measurements/ipsec-directions-2026-11-11/08-ike-twenty-handshakes.png) | Twenty IKE handshakes in a row, XGS 3300 to XGS 136: 0.28 s, AES-GCM-256 with Curve25519, CPUs 3 and 8 % busy across the loop | [ipsec-directions-2026-11-11.md](../measurements/ipsec-directions-2026-11-11.md) |
| [09-clear-udp-failed.png](measurements/ipsec-directions-2026-11-11/09-clear-udp-failed.png) | Clear UDP comparison failed: iperf3 lost its control connection both ways; in the run from the XGS 136 its engine was given 2,921,797 packets to encrypt | [ipsec-directions-2026-11-11.md](../measurements/ipsec-directions-2026-11-11.md) |

### measurements/ipsec-step-2026-10-25/ (3)

The page: [ipsec-step-2026-10-25.md](../measurements/ipsec-step-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-old-sfos23.png](measurements/ipsec-step-2026-10-25/01-3300-old-sfos23.png) | The first XGS 3300, vendor version 23: the outbound association's counts read 0 bytes and 0 packets while the engine's sequence was 4,023,430, then 4,023,441 after ten pings; streams out at 2.24 to 3.11 Gbit/s before the first ask and 1.97 to 3.04 after; SA_REPLAY_UPDATE with sequence 1 answered 0x13; 40 pings after, decrypted by the kernel | [ipsec-step-2026-10-25.md](../measurements/ipsec-step-2026-10-25.md) |
| [02-3300-new-sfos22.png](measurements/ipsec-step-2026-10-25/02-3300-new-sfos22.png) | The second XGS 3300, vendor version 22: counts of 4,353,708 packets while the engine's sequence was 5,538,588, then 5,538,599 after ten pings; streams out at 8.16 to 8.17 Gbit/s before and 7.79 to 8.19 after; SA_REPLAY_UPDATE 0x13; 40 pings after, decrypted by the kernel | [ipsec-step-2026-10-25.md](../measurements/ipsec-step-2026-10-25.md) |
| [03-136-sfos21.png](measurements/ipsec-step-2026-10-25/03-136-sfos21.png) | The XGS 136, vendor version 21: both associations' counts 0 bytes and 0 packets; the outbound one's sequence 0x100017, then 0x100022 after ten pings; SA_HOST_STAT_SYNC answered rc 0 | [ipsec-step-2026-10-25.md](../measurements/ipsec-step-2026-10-25.md) |

### measurements/ipv6-and-queues-2026-10-18/ (3)

The page: [ipv6-and-queues-2026-10-18.md](../measurements/ipv6-and-queues-2026-10-18.md).

| image | what it shows | used on |
|---|---|---|
| [xgs136-txq-2026-10-18-four-queues.png](measurements/ipv6-and-queues-2026-10-18/xgs136-txq-2026-10-18-four-queues.png) | Four queues: 937, 941 and 941 Mbit/s, one stream's frames all on one queue and eight streams' spread over all four, nothing falling back | [ipv6-and-queues-2026-10-18.md](../measurements/ipv6-and-queues-2026-10-18.md) |
| [xgs136-txq-2026-10-18-one-queue.png](measurements/ipv6-and-queues-2026-10-18/xgs136-txq-2026-10-18-one-queue.png) | One queue: 936, 941 and 941 Mbit/s, every frame on the first queue | [ipv6-and-queues-2026-10-18.md](../measurements/ipv6-and-queues-2026-10-18.md) |
| [xgs3300-ipv6.png](measurements/ipv6-and-queues-2026-10-18/xgs3300-ipv6.png) | The run: 9.24 Gbit/s from the PC to the server and 9.27 back, eighteen IPv6 directions listed and all eighteen active in hardware each time | [ipv6-and-queues-2026-10-18.md](../measurements/ipv6-and-queues-2026-10-18.md) |

### measurements/ja4-cut-136-2026-10-19/ (1)

| image | what it shows | used on |
|---|---|---|
| [01-xgs136-ja4-cut.png](measurements/ja4-cut-136-2026-10-19/01-xgs136-ja4-cut.png) | The XGS 136: the listed stream cut at second 10, the one beside it ran on | [ja4-cut-2026-10-19.md](../measurements/ja4-cut-2026-10-19.md) |

### measurements/ja4-cut-2026-10-19/ (2)

The page: [ja4-cut-2026-10-19.md](../measurements/ja4-cut-2026-10-19.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs3300-now.png](measurements/ja4-cut-2026-10-19/01-xgs3300-now.png) | XGS 3300, the fingerprint listed at second 10 | [ja4-cut-2026-10-19.md](../measurements/ja4-cut-2026-10-19.md) |
| [02-xgs3300-listed.png](measurements/ja4-cut-2026-10-19/02-xgs3300-listed.png) | XGS 3300, the fingerprint listed before the streams | [ja4-cut-2026-10-19.md](../measurements/ja4-cut-2026-10-19.md) |

### measurements/lag-136-2026-11-15/ (4)

The page: [lag-136-2026-11-15.md](../measurements/lag-136-2026-11-15.md).

| image | what it shows | used on |
|---|---|---|
| [01-before-the-lagg-jail-sending.png](measurements/lag-136-2026-11-15/01-before-the-lagg-jail-sending.png) | Before, npuep.ko 520d842b, the lagg jail sending: none of the jail's connections in hardware, the CPUs 30 % busy | [lag-136-2026-11-15.md](../measurements/lag-136-2026-11-15.md) |
| [02-before-the-far-jail-sending.png](measurements/lag-136-2026-11-15/02-before-the-far-jail-sending.png) | Before, npuep.ko 520d842b, the far jail sending: none in hardware, the CPUs 27 % busy | [lag-136-2026-11-15.md](../measurements/lag-136-2026-11-15.md) |
| [03-after-both-ways.png](measurements/lag-136-2026-11-15/03-after-both-ways.png) | After, npuep.ko 03554cd2, both ways: 11 and 8 of the jail's connections in hardware, the CPUs 4 % busy | [lag-136-2026-11-15.md](../measurements/lag-136-2026-11-15.md) |
| [04-port7-link-lost.png](measurements/lag-136-2026-11-15/04-port7-link-lost.png) | Port7's link lost: 11 connections taken back to the host | [lag-136-2026-11-15.md](../measurements/lag-136-2026-11-15.md) |

### measurements/lag-3300-2026-11-15/ (3)

The page: [lag-3300-2026-11-15.md](../measurements/lag-3300-2026-11-15.md).

| image | what it shows | used on |
|---|---|---|
| [01-lacp-the-lagg-side-sends.png](measurements/lag-3300-2026-11-15/01-lacp-the-lagg-side-sends.png) | LACP, the lagg side sending: 915 to 922 Mbit/s, both members carrying traffic, the CPUs 1 to 4 % busy | [lag-3300-2026-11-15.md](../measurements/lag-3300-2026-11-15.md) |
| [02-lacp-the-lagg-side-receives.png](measurements/lag-3300-2026-11-15/02-lacp-the-lagg-side-receives.png) | LACP, the lagg side receiving: 796 to 859 Mbit/s, both members carrying traffic, the CPUs 0 to 2 % busy | [lag-3300-2026-11-15.md](../measurements/lag-3300-2026-11-15.md) |
| [03-failover-the-master-lost-and-back.png](measurements/lag-3300-2026-11-15/03-failover-the-master-lost-and-back.png) | Failover: the master lost at the switch at second 10 and brought back at 20, the rate 892 to 952 Mbit/s throughout | [lag-3300-2026-11-15.md](../measurements/lag-3300-2026-11-15.md) |

### measurements/lag-member-loss-3300-2026-11-15/ (2)

The page: [lag-member-loss-3300-2026-11-15.md](../measurements/lag-member-loss-3300-2026-11-15.md).

| image | what it shows | used on |
|---|---|---|
| [01-before-the-far-jail-sending.png](measurements/lag-member-loss-3300-2026-11-15/01-before-the-far-jail-sending.png) | Before, octep.ko 2cec49f9, the far jail sending: four connections stood still 30 seconds of 40 | [lag-member-loss-3300-2026-11-15.md](../measurements/lag-member-loss-3300-2026-11-15.md) |
| [02-after-the-far-jail-sending.png](measurements/lag-member-loss-3300-2026-11-15/02-after-the-far-jail-sending.png) | After, octep.ko 92ee29bb, the far jail sending: the connections leaving by Port3 taken back, each still 2 to 3 seconds | [lag-member-loss-3300-2026-11-15.md](../measurements/lag-member-loss-3300-2026-11-15.md) |

### measurements/lag-member-out-2027-01-02/ (1)

The page: [lag-member-out-2027-01-02.md](../measurements/lag-member-out-2027-01-02.md).

| image | what it shows | used on |
|---|---|---|
| [01-before-and-after.png](measurements/lag-member-out-2027-01-02/01-before-and-after.png) | Twelve streams through a LAGG of two ports of which one is taken out, with the driver of 1.0.0-beta.1 and with this change | [lag-member-out-2027-01-02.md](../measurements/lag-member-out-2027-01-02.md) |

### measurements/lif-delete-2026-10-24/ (1)

The page: [lif-delete-2026-10-24.md](../measurements/lif-delete-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-136-an-interface-entry-removed.png](measurements/lif-delete-2026-10-24/01-136-an-interface-entry-removed.png) | On the XGS 136: an entry created (rc 0, it reads back flags 0x0009), removed (rc 0, it reads back with its forwarding mode 0 - flags 0x0008), removed again (refused, rc 0x9), created again over it (rc 0) and removed; the front ports' table confirmed throughout | [lif-delete-2026-10-24.md](../measurements/lif-delete-2026-10-24.md) |

### measurements/lists-cut-2026-10-19/ (4)

The page: [lists-cut-2026-10-19.md](../measurements/lists-cut-2026-10-19.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs136-now.png](measurements/lists-cut-2026-10-19/01-xgs136-now.png) | XGS 136, cut at once | [lists-cut-2026-10-19.md](../measurements/lists-cut-2026-10-19.md) |
| [02-xgs136-cron.png](measurements/lists-cut-2026-10-19/02-xgs136-cron.png) | XGS 136, cut by the minute's cron | [lists-cut-2026-10-19.md](../measurements/lists-cut-2026-10-19.md) |
| [03-xgs3300-now.png](measurements/lists-cut-2026-10-19/03-xgs3300-now.png) | XGS 3300, cut at once | [lists-cut-2026-10-19.md](../measurements/lists-cut-2026-10-19.md) |
| [04-xgs3300-cron.png](measurements/lists-cut-2026-10-19/04-xgs3300-cron.png) | XGS 3300, cut by the minute's cron | [lists-cut-2026-10-19.md](../measurements/lists-cut-2026-10-19.md) |

### measurements/lost-interrupt-2026-10-21/ (4)

The page: [lost-interrupt-2026-10-21.md](../measurements/lost-interrupt-2026-10-21.md).

| image | what it shows | used on |
|---|---|---|
| [01-ten-stalls-each-ring-left-clean.png](measurements/lost-interrupt-2026-10-21/01-ten-stalls-each-ring-left-clean.png) | The first soak's report: 456 passes, rxwd_stalls +10, and eight stall records - each ring left by the visit before with int_status 0x0 and cnts 0x0, then holding 44 to 166 packets with its status bit and the count's interrupt bit 62 set, the vector unmasked, nothing pending, and the handler's entry count unchanged | [lost-interrupt-2026-10-21.md](../measurements/lost-interrupt-2026-10-21.md) |
| [03-the-look-four-stalls-548-found.png](measurements/lost-interrupt-2026-10-21/03-the-look-four-stalls-548-found.png) | The soak with the look: 456 passes, rxwd_stalls +4, rxpeek_found +548 taking 7,310 packets, istat_others +37,967,104, and the look's records - ring 4 found with 6 and 11 packets, its status bit and bit 62 set and the handler not run, and lone packets with a count of 1 and bit 62 clear | [lost-interrupt-2026-10-21.md](../measurements/lost-interrupt-2026-10-21.md) |
| [04-the-final-build.png](measurements/lost-interrupt-2026-10-21/04-the-final-build.png) | The soak on the final build: 456 passes, rxwd_stalls +7, rxpeek_found +544 taking 14,189 packets, the watchdog's longest gap 213 ticks, two stall records, and the look's own log - ring 1 found four times in a row, 19, 25, 29 and 37 packets, its status bit and bit 62 set, the handler's entry count 3,468,184 each time | [lost-interrupt-2026-10-21.md](../measurements/lost-interrupt-2026-10-21.md) |
| [05-resend-on.png](measurements/lost-interrupt-2026-10-21/05-resend-on.png) | The soak with RESEND written at every leave: 456 passes, rxwd_stalls +6, rxpeek_found +526, and the look's log - ring 7 found four times in a row with 8 to 11 packets, its status bit and bit 62 set, the handler's entry count 6,985,379 each time | [lost-interrupt-2026-10-21.md](../measurements/lost-interrupt-2026-10-21.md) |

### measurements/luid-2026-10-23/ (2)

The page: [luid-2026-10-23.md](../measurements/luid-2026-10-23.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-a-user-logged-out.png](measurements/luid-2026-10-23/01-3300-a-user-logged-out.png) | XGS 3300: user 5 logged in, set on a connection carrying 4.5 to 6.1 Gbit/s, then logged out - the connection given back, 144 frames to the host, then made again by the driver at once | [luid-2026-10-23.md](../measurements/luid-2026-10-23.md) |
| [02-136-a-user-logged-out.png](measurements/luid-2026-10-23/02-136-a-user-logged-out.png) | XGS 136: the same at a gigabit - at the logout 50,452 frames went to the host before the driver made the connection again | [luid-2026-10-23.md](../measurements/luid-2026-10-23.md) |

### measurements/mac-counters-3300-2026-10-20/ (1)

The page: [mac-counters-3300-2026-10-20.md](../measurements/mac-counters-3300-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-the-macs-and-the-host.png](measurements/mac-counters-3300-2026-10-20/01-the-macs-and-the-host.png) | The XGS 3300's F1, F2 and module ports counted by the coprocessor's MACs beside the host's own counts: F2's 1,956 frames and 125,726 bytes in and 1,546 out on both sides | [mac-counters-3300-2026-10-20.md](../measurements/mac-counters-3300-2026-10-20.md) |

### measurements/many-connections-time-wait-2026-10-27/ (5)

The page: [many-connections-time-wait-2026-10-27.md](../measurements/many-connections-time-wait-2026-10-27.md).

| image | what it shows | used on |
|---|---|---|
| [01-the-pc-sent-every-syn-and-all-arrived.png](measurements/many-connections-time-wait-2026-10-27/01-the-pc-sent-every-syn-and-all-arrived.png) | The PC's capture against the second XGS 3300's oxp0, nine runs of 2026-10-27: three with lost clients (2, 6 and 5); for each of the thirteen lost connections the PC sent five SYNs at about 0, 1, 3, 7 and 15 s, all five arrived on the second 3300's oxp0, and no SYN-ACK came back | [many-connections-time-wait-2026-10-27.md](../measurements/many-connections-time-wait-2026-10-27.md) |
| [02-pf-on-both-hosts-five-in-nothing-back.png](measurements/many-connections-time-wait-2026-10-27/02-pf-on-both-hosts-five-in-nothing-back.png) | pf's state of each lost connection 25 s into the run, on both XGS 3300s: CLOSED:SYN_SENT, 5:0 packets on each; the first 3300's TCP in those runs: syncache entries the same as connections accepted, fifteen drop counters all +0 | [many-connections-time-wait-2026-10-27.md](../measurements/many-connections-time-wait-2026-10-27.md) |
| [03-freebsd-tcp-twcheck-and-the-pc-syn-options.png](measurements/many-connections-time-wait-2026-10-27/03-freebsd-tcp-twcheck-and-the-pc-syn-options.png) | FreeBSD 15.1's tcp_twcheck from the kernel source OPNsense 26.7 builds from: a SYN for a connection in TIME_WAIT starts a new one only with a newer timestamp or a sequence number above rcv_nxt, otherwise goto drop; the first XGS 3300's net.inet.tcp.msl 30000; the PC's Windows TCP timestamps "allowed"; the 981 SYNs the PC sent in one run carried options 2, 3 and 4 - no timestamp | [many-connections-time-wait-2026-10-27.md](../measurements/many-connections-time-wait-2026-10-27.md) |
| [04-every-lost-connection-met-a-time-wait.png](measurements/many-connections-time-wait-2026-10-27/04-every-lost-connection-met-a-time-wait.png) | The first XGS 3300's TIME_WAIT just before the clients started, eleven runs: three connections met one, in the runs of 03:29 and 03:40 UTC, and they were the three lost; the lost connections' four-tuples were in TIME_WAIT on the first 3300 before their run | [many-connections-time-wait-2026-10-27.md](../measurements/many-connections-time-wait-2026-10-27.md) |
| [05-runs-after-the-time-wait-drained.png](measurements/many-connections-time-wait-2026-10-27/05-runs-after-the-time-wait-drained.png) | Fifteen runs, each after the first XGS 3300's TIME_WAIT to the servers' ports had drained (0 to 25 s): 1024 of 1024 streams in each, no client lost | [many-connections-time-wait-2026-10-27.md](../measurements/many-connections-time-wait-2026-10-27.md) |

### measurements/many-tunnels-136-2026-10-20/ (1)

The page: [many-tunnels-136-2026-10-20.md](../measurements/many-tunnels-136-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-six-tunnels.png](measurements/many-tunnels-136-2026-10-20/01-six-tunnels.png) | Six IPsec tunnels at once through the XGS 136: 6 of 6 established, 12 associations in its engine, 915 Mbit/s together | [many-tunnels-136-2026-10-20.md](../measurements/many-tunnels-136-2026-10-20.md) |

### measurements/many-tunnels-3300-2026-10-20/ (1)

The page: [many-tunnels-3300-2026-10-20.md](../measurements/many-tunnels-3300-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-sixteen-tunnels.png](measurements/many-tunnels-3300-2026-10-20/01-sixteen-tunnels.png) | Sixteen IPsec tunnels at once between the two XGS 3300s: 16 of 16 established, 34 and 32 associations in the engines, 9,019 Mbit/s together | [many-tunnels-3300-2026-10-20.md](../measurements/many-tunnels-3300-2026-10-20.md) |

### measurements/media-136-2026-11-15/ (2)

The page: [media-136-2026-11-15.md](../measurements/media-136-2026-11-15.md).

| image | what it shows | used on |
|---|---|---|
| [01-port8-set-from-the-136.png](measurements/media-136-2026-11-15/01-port8-set-from-the-136.png) | Port8 set from the XGS 136's side: 100 and 10 half, 1000baseT and autoselect, TCP through each | [media-136-2026-11-15.md](../measurements/media-136-2026-11-15.md) |
| [02-the-ports-page-says-it.png](measurements/media-136-2026-11-15/02-the-ports-page-says-it.png) | XGS: Ports on the XGS 136 with Port8 set to 100baseTX: "100M, half duplex", fixed | [media-136-2026-11-15.md](../measurements/media-136-2026-11-15.md) |

### measurements/media-3300-2026-11-15/ (2)

The page: [media-3300-2026-11-15.md](../measurements/media-3300-2026-11-15.md).

| image | what it shows | used on |
|---|---|---|
| [01-port3-set-from-the-3300.png](measurements/media-3300-2026-11-15/01-port3-set-from-the-3300.png) | Port3 set from the XGS 3300's side: 100 and 10 half with TCP through them, 1000baseT, autoselect, and a cage refusing | [media-3300-2026-11-15.md](../measurements/media-3300-2026-11-15.md) |
| [02-a-half-partner-said-half.png](measurements/media-3300-2026-11-15/02-a-half-partner-said-half.png) | The second XGS 3300's Port8, autoselect, facing the XGS 136's Port8 set by hand: half at 100 and 10, full at 1000 and autoselect, a ping through each | [media-3300-2026-11-15.md](../measurements/media-3300-2026-11-15.md) |

### measurements/mgmt-link-2026-10-23/ (6)

The page: [mgmt-link-2026-10-23.md](../measurements/mgmt-link-2026-10-23.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-state.png](measurements/mgmt-link-2026-10-23/01-3300-state.png) | XGS 3300, octep.ko 12f1ea6d: oxmgmt0 up with 169.254.254.1/30, the driver's link up (mgmt_up 1, host and target status 2), 21 interfaces in the configuration with lan on bridge0 and the link as opt17 (NPUMGMT); the two rules, the coprocessor answering ping and ssh | [mgmt-link-2026-10-23.md](../measurements/mgmt-link-2026-10-23.md) |
| [02-3300-the-boot.png](measurements/mgmt-link-2026-10-23/02-3300-the-boot.png) | XGS 3300, the third boot of three: oxmgmt0 made at second 6 and down; the link started at second 125, the boot hook at 124; the switch's jumbo frames written and confirmed at 134 and 136; the coprocessor answering at 169.254.254.2 at second 149 | [mgmt-link-2026-10-23.md](../measurements/mgmt-link-2026-10-23.md) |
| [03-3300-one-command-link-and-console.png](measurements/mgmt-link-2026-10-23/03-3300-one-command-link-and-console.png) | XGS 3300, one command on the coprocessor: 0.73 to 0.77 seconds over the link, 11.01 over the console, five times each | [mgmt-link-2026-10-23.md](../measurements/mgmt-link-2026-10-23.md) |
| [04-3300-the-transceivers-read.png](measurements/mgmt-link-2026-10-23/04-3300-the-transceivers-read.png) | XGS 3300, the Transceivers page's read: 1.80 seconds over the link, 36.19 over the console; seven modules read, in F1, F2, F3 and A1 to A4 | [mgmt-link-2026-10-23.md](../measurements/mgmt-link-2026-10-23.md) |
| [05-136-state.png](measurements/mgmt-link-2026-10-23/05-136-state.png) | XGS 136, npuep.ko a38947c1, with the scripts that now serve both families: mvmgmt0 with 169.254.254.1/30, 18 interfaces with lan on bridge0 and the link as opt15 (NPUMGMT), the two rules, ping and ssh answered | [mgmt-link-2026-10-23.md](../measurements/mgmt-link-2026-10-23.md) |
| [06-136-one-command-link-and-console.png](measurements/mgmt-link-2026-10-23/06-136-one-command-link-and-console.png) | XGS 136, one command on the coprocessor: 0.49 to 0.53 seconds over the link, 11.01 to 11.02 over the console | [mgmt-link-2026-10-23.md](../measurements/mgmt-link-2026-10-23.md) |

### measurements/mirror-2026-10-25/ (5)

The page: [mirror-2026-10-25.md](../measurements/mirror-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-new-sfos22.png](measurements/mirror-2026-10-25/01-3300-new-sfos22.png) | The second XGS 3300 over vendor version 22, after a boot with the setting on: tcpdump counted 22,928 replies but only 1,560 of the stream's data frames; 1,254,606 copies a direction at 8.96 Gbit/s, 8.94 Gbit/s without | [mirror-2026-10-25.md](../measurements/mirror-2026-10-25.md) |
| [02-3300-old-sfos23.png](measurements/mirror-2026-10-25/02-3300-old-sfos23.png) | The first XGS 3300 over vendor version 23, octep.ko 7b22d527: tcpdump on F1 and F2 counted 138,349 data frames arriving and 138,939 replies, the coprocessor sent 277,790 copies a direction; 1.03 Gbit/s at full rate with the copies, 1.02 without | [mirror-2026-10-25.md](../measurements/mirror-2026-10-25.md) |
| [03-136-sfos21.png](measurements/mirror-2026-10-25/03-136-sfos21.png) | The XGS 136, npuep.ko 68c476f1: tcpdump on Port13 and Port8 counted 137,365 data frames and 137,369 replies; the host itself received 9,968 and 9,753 of them, the coprocessor sent 255,193 copies a direction; at full rate 914 Mbit/s with the copies, 809 without | [mirror-2026-10-25.md](../measurements/mirror-2026-10-25.md) |
| [04-setting-saved-and-booted.png](measurements/mirror-2026-10-25/04-setting-saved-and-booted.png) | The second XGS 3300 and the XGS 136 after a boot with the setting on: the word 23 written by the boot on both, and 23,328 copies a direction over a 3-second stream through the XGS 136; then the setting saved off, on and off on the three boards, the word 7, 23, 7 | [mirror-2026-10-25.md](../measurements/mirror-2026-10-25.md) |
| [05-setting-saved-136.png](measurements/mirror-2026-10-25/05-setting-saved-136.png) | The XGS 136's saves, after two of its connections did not answer in the run above: off, on, off - the word 7, 23, 7 - and the save's report | [mirror-2026-10-25.md](../measurements/mirror-2026-10-25.md) |

### measurements/mtu-2026-10-17/ (65)

The page: [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md).

| image | what it shows | used on |
|---|---|---|
| [drops-old3300-to-pc.png](measurements/mtu-2026-10-17/drops-old3300-to-pc.png) | sender retransmits against the PC NIC's discards, one stream at each MTU, and four streams at 9000 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1000-136-clear-in.png](measurements/mtu-2026-10-17/mtu1000-136-clear-in.png) | MTU 1000, clear text, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1000-136-clear-out.png](measurements/mtu-2026-10-17/mtu1000-136-clear-out.png) | MTU 1000, clear text, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1000-136-ipsec-in.png](measurements/mtu-2026-10-17/mtu1000-136-ipsec-in.png) | MTU 1000, IPsec, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1000-136-ipsec-out.png](measurements/mtu-2026-10-17/mtu1000-136-ipsec-out.png) | MTU 1000, IPsec, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1000-old3300-clear-in.png](measurements/mtu-2026-10-17/mtu1000-old3300-clear-in.png) | MTU 1000, clear text, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1000-old3300-clear-out.png](measurements/mtu-2026-10-17/mtu1000-old3300-clear-out.png) | MTU 1000, clear text, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1000-old3300-ipsec-in.png](measurements/mtu-2026-10-17/mtu1000-old3300-ipsec-in.png) | MTU 1000, IPsec, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1000-old3300-ipsec-out.png](measurements/mtu-2026-10-17/mtu1000-old3300-ipsec-out.png) | MTU 1000, IPsec, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1280-136-clear-in.png](measurements/mtu-2026-10-17/mtu1280-136-clear-in.png) | MTU 1280, clear text, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1280-136-clear-out.png](measurements/mtu-2026-10-17/mtu1280-136-clear-out.png) | MTU 1280, clear text, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1280-136-ipsec-in.png](measurements/mtu-2026-10-17/mtu1280-136-ipsec-in.png) | MTU 1280, IPsec, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1280-136-ipsec-out.png](measurements/mtu-2026-10-17/mtu1280-136-ipsec-out.png) | MTU 1280, IPsec, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1280-old3300-clear-in.png](measurements/mtu-2026-10-17/mtu1280-old3300-clear-in.png) | MTU 1280, clear text, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1280-old3300-clear-out.png](measurements/mtu-2026-10-17/mtu1280-old3300-clear-out.png) | MTU 1280, clear text, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1280-old3300-ipsec-in.png](measurements/mtu-2026-10-17/mtu1280-old3300-ipsec-in.png) | MTU 1280, IPsec, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1280-old3300-ipsec-out.png](measurements/mtu-2026-10-17/mtu1280-old3300-ipsec-out.png) | MTU 1280, IPsec, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1500-136-clear-in.png](measurements/mtu-2026-10-17/mtu1500-136-clear-in.png) | MTU 1500, clear text, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1500-136-clear-out.png](measurements/mtu-2026-10-17/mtu1500-136-clear-out.png) | MTU 1500, clear text, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1500-136-ipsec-in.png](measurements/mtu-2026-10-17/mtu1500-136-ipsec-in.png) | MTU 1500, IPsec, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1500-136-ipsec-out.png](measurements/mtu-2026-10-17/mtu1500-136-ipsec-out.png) | MTU 1500, IPsec, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1500-old3300-clear-in.png](measurements/mtu-2026-10-17/mtu1500-old3300-clear-in.png) | MTU 1500, clear text, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1500-old3300-clear-out.png](measurements/mtu-2026-10-17/mtu1500-old3300-clear-out.png) | MTU 1500, clear text, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1500-old3300-ipsec-in.png](measurements/mtu-2026-10-17/mtu1500-old3300-ipsec-in.png) | MTU 1500, IPsec, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu1500-old3300-ipsec-out.png](measurements/mtu-2026-10-17/mtu1500-old3300-ipsec-out.png) | MTU 1500, IPsec, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu2000-136-clear-in.png](measurements/mtu-2026-10-17/mtu2000-136-clear-in.png) | MTU 2000, clear text, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu2000-136-clear-out.png](measurements/mtu-2026-10-17/mtu2000-136-clear-out.png) | MTU 2000, clear text, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu2000-136-ipsec-in.png](measurements/mtu-2026-10-17/mtu2000-136-ipsec-in.png) | MTU 2000, IPsec, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu2000-136-ipsec-out.png](measurements/mtu-2026-10-17/mtu2000-136-ipsec-out.png) | MTU 2000, IPsec, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu2000-old3300-clear-in.png](measurements/mtu-2026-10-17/mtu2000-old3300-clear-in.png) | MTU 2000, clear text, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu2000-old3300-clear-out.png](measurements/mtu-2026-10-17/mtu2000-old3300-clear-out.png) | MTU 2000, clear text, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu2000-old3300-ipsec-in.png](measurements/mtu-2026-10-17/mtu2000-old3300-ipsec-in.png) | MTU 2000, IPsec, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu2000-old3300-ipsec-out.png](measurements/mtu-2026-10-17/mtu2000-old3300-ipsec-out.png) | MTU 2000, IPsec, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu4000-136-clear-in.png](measurements/mtu-2026-10-17/mtu4000-136-clear-in.png) | MTU 4000, clear text, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu4000-136-clear-out.png](measurements/mtu-2026-10-17/mtu4000-136-clear-out.png) | MTU 4000, clear text, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu4000-136-ipsec-in.png](measurements/mtu-2026-10-17/mtu4000-136-ipsec-in.png) | MTU 4000, IPsec, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu4000-136-ipsec-out.png](measurements/mtu-2026-10-17/mtu4000-136-ipsec-out.png) | MTU 4000, IPsec, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu4000-old3300-clear-in.png](measurements/mtu-2026-10-17/mtu4000-old3300-clear-in.png) | MTU 4000, clear text, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu4000-old3300-clear-out.png](measurements/mtu-2026-10-17/mtu4000-old3300-clear-out.png) | MTU 4000, clear text, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu4000-old3300-ipsec-in.png](measurements/mtu-2026-10-17/mtu4000-old3300-ipsec-in.png) | MTU 4000, IPsec, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu4000-old3300-ipsec-out.png](measurements/mtu-2026-10-17/mtu4000-old3300-ipsec-out.png) | MTU 4000, IPsec, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu576-136-clear-in.png](measurements/mtu-2026-10-17/mtu576-136-clear-in.png) | MTU 576, clear text, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu576-136-clear-out.png](measurements/mtu-2026-10-17/mtu576-136-clear-out.png) | MTU 576, clear text, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu576-136-ipsec-in.png](measurements/mtu-2026-10-17/mtu576-136-ipsec-in.png) | MTU 576, IPsec, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu576-136-ipsec-out.png](measurements/mtu-2026-10-17/mtu576-136-ipsec-out.png) | MTU 576, IPsec, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu576-old3300-clear-in.png](measurements/mtu-2026-10-17/mtu576-old3300-clear-in.png) | MTU 576, clear text, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu576-old3300-clear-out.png](measurements/mtu-2026-10-17/mtu576-old3300-clear-out.png) | MTU 576, clear text, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu576-old3300-ipsec-in.png](measurements/mtu-2026-10-17/mtu576-old3300-ipsec-in.png) | MTU 576, IPsec, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu576-old3300-ipsec-out.png](measurements/mtu-2026-10-17/mtu576-old3300-ipsec-out.png) | MTU 576, IPsec, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu6000-136-clear-in.png](measurements/mtu-2026-10-17/mtu6000-136-clear-in.png) | MTU 6000, clear text, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu6000-136-clear-out.png](measurements/mtu-2026-10-17/mtu6000-136-clear-out.png) | MTU 6000, clear text, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu6000-136-ipsec-in.png](measurements/mtu-2026-10-17/mtu6000-136-ipsec-in.png) | MTU 6000, IPsec, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu6000-136-ipsec-out.png](measurements/mtu-2026-10-17/mtu6000-136-ipsec-out.png) | MTU 6000, IPsec, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu6000-old3300-clear-in.png](measurements/mtu-2026-10-17/mtu6000-old3300-clear-in.png) | MTU 6000, clear text, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu6000-old3300-clear-out.png](measurements/mtu-2026-10-17/mtu6000-old3300-clear-out.png) | MTU 6000, clear text, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu6000-old3300-ipsec-in.png](measurements/mtu-2026-10-17/mtu6000-old3300-ipsec-in.png) | MTU 6000, IPsec, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu6000-old3300-ipsec-out.png](measurements/mtu-2026-10-17/mtu6000-old3300-ipsec-out.png) | MTU 6000, IPsec, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu9000-136-clear-in.png](measurements/mtu-2026-10-17/mtu9000-136-clear-in.png) | MTU 9000, clear text, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu9000-136-clear-out.png](measurements/mtu-2026-10-17/mtu9000-136-clear-out.png) | MTU 9000, clear text, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu9000-136-ipsec-in.png](measurements/mtu-2026-10-17/mtu9000-136-ipsec-in.png) | MTU 9000, IPsec, PC to the XGS 136 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu9000-136-ipsec-out.png](measurements/mtu-2026-10-17/mtu9000-136-ipsec-out.png) | MTU 9000, IPsec, the XGS 136 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu9000-old3300-clear-in.png](measurements/mtu-2026-10-17/mtu9000-old3300-clear-in.png) | MTU 9000, clear text, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu9000-old3300-clear-out.png](measurements/mtu-2026-10-17/mtu9000-old3300-clear-out.png) | MTU 9000, clear text, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu9000-old3300-ipsec-in.png](measurements/mtu-2026-10-17/mtu9000-old3300-ipsec-in.png) | MTU 9000, IPsec, PC to the first XGS 3300 | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |
| [mtu9000-old3300-ipsec-out.png](measurements/mtu-2026-10-17/mtu9000-old3300-ipsec-out.png) | MTU 9000, IPsec, the first XGS 3300 to the PC | [mtu-2026-10-17.md](../measurements/mtu-2026-10-17.md) |

### measurements/narrow-path-2026-10-21/ (4)

The page: [narrow-path-2026-10-21.md](../measurements/narrow-path-2026-10-21.md).

| image | what it shows | used on |
|---|---|---|
| [01-the-driver-before.png](measurements/narrow-path-2026-10-21/01-the-driver-before.png) | The XGS 136 on its driver before, npuep.ko 8e18c257: the tunnel moved to 10.99.67.x on Port7, nothing arrives, tx_needfrag 7,142,536 and 294,324 more a second later, the sender at 91.7 % of a CPU and still there after kill -9 | [narrow-path-2026-10-21.md](../measurements/narrow-path-2026-10-21.md) |
| [02-the-fixed-driver.png](measurements/narrow-path-2026-10-21/02-the-fixed-driver.png) | The XGS 136 on the fixed driver, npuep.ko 29b665c7: the same move, 915 Mbit/s through the narrow path, tx_own_df 258,592, tx_needfrag 0, the sender ended | [narrow-path-2026-10-21.md](../measurements/narrow-path-2026-10-21.md) |
| [03-the-3300-before.png](measurements/narrow-path-2026-10-21/03-the-3300-before.png) | The second XGS 3300 on its driver before, octep.ko f7eede10: the tunnel moved to 10.99.67.x, nothing arrives, out_needfrag 15,873,474 and 819,077 more a second later, the sender at 93.8 % of a CPU and still there after kill -9 | [narrow-path-2026-10-21.md](../measurements/narrow-path-2026-10-21.md) |
| [04-the-3300-fixed.png](measurements/narrow-path-2026-10-21/04-the-3300-fixed.png) | The second XGS 3300 on the fixed driver, octep.ko 4c8b4162: the same move, 914 Mbit/s, out_own_df 129,436, out_needfrag 0, the sender ended | [narrow-path-2026-10-21.md](../measurements/narrow-path-2026-10-21.md) |

### measurements/nat-long-2026-12-27/ (4)

The page: [nat-long-2026-12-27.md](../measurements/nat-long-2026-12-27.md).

| image | what it shows | used on |
|---|---|---|
| [136-before.png](measurements/nat-long-2026-12-27/136-before.png) | The XGS 136 before the change: the same four downloads stop at 0 of 2,000,000 bytes | [nat-long-2026-12-27.md](../measurements/nat-long-2026-12-27.md) |
| [136-mended.png](measurements/nat-long-2026-12-27/136-mended.png) | The XGS 136 with the change: the same seven rows, all whole, and none dropped by pf | [nat-long-2026-12-27.md](../measurements/nat-long-2026-12-27.md) |
| [3300-before.png](measurements/nat-long-2026-12-27/3300-before.png) | The XGS 3300 before the change: all four downloads of a translated connection in hardware, inspected first or not, stop at 0 of 2,000,000 bytes, their long frames dropped by pf, while the uploads and the download carried by the host come whole | [nat-long-2026-12-27.md](../measurements/nat-long-2026-12-27.md) |
| [3300-mended.png](measurements/nat-long-2026-12-27/3300-mended.png) | The XGS 3300 with the change: every download and upload of a translated connection comes whole, in hardware, inspected first or not, with 2 or 13 frames given their own address back and none dropped by pf | [nat-long-2026-12-27.md](../measurements/nat-long-2026-12-27.md) |

### measurements/native-netmap-136-2026-11-11/ (10)

The page: [native-netmap-136-2026-11-11.md](../measurements/native-netmap-136-2026-11-11.md).

| image | what it shows | used on |
|---|---|---|
| [01-udp8-first.png](measurements/native-netmap-136-2026-11-11/01-udp8-first.png) | Eight UDP flows through Suricata on the four rings: 311 Mbit/s received, 16 % dropped at the rings, the CPUs 92 % busy | [native-netmap-136-2026-11-11.md](../measurements/native-netmap-136-2026-11-11.md) |
| [02-udp8-second.png](measurements/native-netmap-136-2026-11-11/02-udp8-second.png) | The same, a second run: 322 Mbit/s, 15 % dropped | [native-netmap-136-2026-11-11.md](../measurements/native-netmap-136-2026-11-11.md) |
| [03-tcp8.png](measurements/native-netmap-136-2026-11-11/03-tcp8.png) | Eight TCP streams: 936 Mbit/s, nothing dropped, the CPUs 38 % busy | [native-netmap-136-2026-11-11.md](../measurements/native-netmap-136-2026-11-11.md) |
| [04-tcp1.png](measurements/native-netmap-136-2026-11-11/04-tcp1.png) | One TCP stream: every frame in one ring | [native-netmap-136-2026-11-11.md](../measurements/native-netmap-136-2026-11-11.md) |
| [05-mtu9000-buffers-2048-refused.png](measurements/native-netmap-136-2026-11-11/05-mtu9000-buffers-2048-refused.png) | Port8 at MTU 9000 with netmap's buffers of 2,048 bytes: the open refused, Suricata not running | [native-netmap-136-2026-11-11.md](../measurements/native-netmap-136-2026-11-11.md) |
| [06-mtu9000-buffers-9216.png](measurements/native-netmap-136-2026-11-11/06-mtu9000-buffers-9216.png) | With buffers of 9,216 bytes: pings of 8,972 bytes 5 of 5 through Suricata, eight TCP streams at 935 Mbit/s | [native-netmap-136-2026-11-11.md](../measurements/native-netmap-136-2026-11-11.md) |
| [07-restart-under-load.png](measurements/native-netmap-136-2026-11-11/07-restart-under-load.png) | Intrusion Detection restarted twice under the eight UDP flows: two dips, nothing in the kernel's log, the host up | [native-netmap-136-2026-11-11.md](../measurements/native-netmap-136-2026-11-11.md) |
| [08-reload-under-suricata.png](measurements/native-netmap-136-2026-11-11/08-reload-under-suricata.png) | The driver reloaded with Suricata on its rings: the host up, the driver back with new rings, which Suricata does not read | [native-netmap-136-2026-11-11.md](../measurements/native-netmap-136-2026-11-11.md) |
| [09-release-reload-under-suricata.png](measurements/native-netmap-136-2026-11-11/09-release-reload-under-suricata.png) | The same reload with the release's module and netmap's emulated adapter: Suricata's log 637,848 lines in 20 seconds, the CPUs 67 % busy | [native-netmap-136-2026-11-11.md](../measurements/native-netmap-136-2026-11-11.md) |
| [10-soak-10-minutes.png](measurements/native-netmap-136-2026-11-11/10-soak-10-minutes.png) | Ten minutes of eight TCP streams through Suricata on the four rings, every frame through the host: 927 Mbit/s, the rings' frames before and after, none dropped, the kernel memory the same (the run's log) | [native-netmap-136-2026-11-11.md](../measurements/native-netmap-136-2026-11-11.md) |

### measurements/npuep-unload-panics-2026-11-03/ (15)

The page: [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md).

| image | what it shows | used on |
|---|---|---|
| [01-136-a-panic-in-the-recovery.png](measurements/npuep-unload-panics-2026-11-03/01-136-a-panic-in-the-recovery.png) | The XGS 136, 06:13:30 UTC, npuep.ko 12b01440: the stop, the recovery, and the host back at 06:16 with a new boot time - booted again; the logger's last line in the recovery, the heartbeat dead and recover.sh running | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [02-136-the-same-panic-again.png](measurements/npuep-unload-panics-2026-11-03/02-136-the-same-panic-again.png) | The XGS 136, 06:35:31 UTC, npuep.ko 12b01440 again: the host restarted in the recovery once more, the logger's last line with the heartbeat dead and recover.sh running - labelled four loops, which did not run | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [03-136-the-change-through-a-recovery.png](measurements/npuep-unload-panics-2026-11-03/03-136-the-change-through-a-recovery.png) | The XGS 136, 06:47:31 UTC, npuep.ko fe1fcd89 with four loops: 1,491,245 reads, the coprocessor taken up again in place in 94 s, the host never restarted | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [04-136-the-change-a-panic-in-ipv6.png](measurements/npuep-unload-panics-2026-11-03/04-136-the-change-a-panic-in-ipv6.png) | The XGS 136, 06:55:02 UTC, npuep.ko fe1fcd89 with four loops: the host restarted in the recovery; the trace printed under it is the 06:37 panic's, read from the message buffer by mistake - its own is an IPv6 one | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [05-136-the-change-through-a-reload.png](measurements/npuep-unload-panics-2026-11-03/05-136-the-change-through-a-reload.png) | The XGS 136, 07:04:38 UTC, npuep.ko fe1fcd89 reloaded under four loops: 324,758 reads, the module back, the heartbeat alive, bridge0 with its ten members | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [06-136-the-change-a-reload-and-the-ipv6-panic.png](measurements/npuep-unload-panics-2026-11-03/06-136-the-change-a-reload-and-the-ipv6-panic.png) | The XGS 136, 07:07:04 UTC, the same reload: the host restarted 5 s in; the reload.sh lines shown are the previous run's file, left on the disk by the panic; the panic in IPv6 source selection, by unbound | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [07-136-the-panics-as-the-kernel-wrote-them.png](measurements/npuep-unload-panics-2026-11-03/07-136-the-panics-as-the-kernel-wrote-them.png) | The four crash dumps of the morning, each with its own trap: 06:15:03 and 06:37:03 in npugiu_sysctl_hb_state, a sysctl process, at 0x488; 06:57:03 and 07:07:09 in in6_selectsrc, unbound, at 0x10, each as bridge0 went down | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [08-136-a-loop-like-unbound-the-same-panic.png](measurements/npuep-unload-panics-2026-11-03/08-136-a-loop-like-unbound-the-same-panic.png) | The XGS 136, 07:21 UTC, npuep.ko fe1fcd89 reloaded under four loops connecting UDP over IPv6: the host restarted 5 s in, the panic in in6_selectsrc by the loop's own process | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [09-136-addresses-and-routes-away-not-enough.png](measurements/npuep-unload-panics-2026-11-03/09-136-addresses-and-routes-away-not-enough.png) | The XGS 136, 07:26 UTC, npuep.ko 8118f01f - each port's addresses and routes away and the epoch waited for before its detach: the same panic | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [10-136-its-ipv6-side-detached-not-enough.png](measurements/npuep-unload-panics-2026-11-03/10-136-its-ipv6-side-detached-not-enough.png) | The XGS 136, 07:35:31 UTC, npuep.ko 66a30c95 - each port also taken down and its IPv6 side detached: the same panic | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [11-136-which-interface-and-when.png](measurements/npuep-unload-panics-2026-11-03/11-136-which-interface-and-when.png) | The instrumented unload's dump, 07:42:45 UTC: oxips0 and npup1 put out of reach in turn, npup2 begun - and the panic's interface (rdi) npup1's own pointer; below, the lookups' lock-free algorithms and their sync delay of 1000 ms | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [12-136-the-fix-reload-1.png](measurements/npuep-unload-panics-2026-11-03/12-136-the-fix-reload-1.png) | The XGS 136, 07:51:21 UTC, npuep.ko 4b721602 reloaded under four sysctl loops and four UDP over IPv6 loops: 98,699 reads and 16,658,340 connects, the module back, the heartbeat alive, bridge0 with its ten members, the host never restarted | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [13-136-the-fix-reload-2.png](measurements/npuep-unload-panics-2026-11-03/13-136-the-fix-reload-2.png) | The same, the second reload: 100,154 reads and 16,760,770 connects, the host up | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [14-136-the-fix-reload-3.png](measurements/npuep-unload-panics-2026-11-03/14-136-the-fix-reload-3.png) | The same, the third reload: 143,733 reads and 22,656,298 connects, the host up | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |
| [15-second-3300-octep-recovery-under-the-same-loops.png](measurements/npuep-unload-panics-2026-11-03/15-second-3300-octep-recovery-under-the-same-loops.png) | The second XGS 3300, 08:23:26 UTC, octep.ko a6ad497f: the driver told the coprocessor is gone and recover.sh run under four loops connecting UDP over IPv6 out of oxp3, oxp9 and oxp0 - 129,042,726 connects, taken up again in place in 350 s, no panic | [npuep-unload-panics-2026-11-03.md](../measurements/npuep-unload-panics-2026-11-03.md) |

### measurements/own-traffic-2026-10-25/ (6)

The page: [own-traffic-2026-10-25.md](../measurements/own-traffic-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-sfos21-before.png](measurements/own-traffic-2026-10-25/01-sfos21-before.png) | The XGS 136 on npuep.ko c79fa33b: 2,000 pings of 1,428 bytes sent through its tunnel, the kernel's outbound count 0 bytes 0 packets before and after | [own-traffic-2026-10-25.md](../measurements/own-traffic-2026-10-25.md) |
| [02-sfos22-before.png](measurements/own-traffic-2026-10-25/02-sfos22-before.png) | The second XGS 3300 on octep.ko 80925b28: 7.17 GBytes sent from its own host through the tunnel, the kernel's outbound count 9,425,673,494 bytes before and after | [own-traffic-2026-10-25.md](../measurements/own-traffic-2026-10-25.md) |
| [03-sfos23-before.png](measurements/own-traffic-2026-10-25/03-sfos23-before.png) | The first XGS 3300 on octep.ko 80925b28: 2.61 GBytes sent from its own host through the tunnel, the kernel's outbound count 0 bytes 0 packets before and after | [own-traffic-2026-10-25.md](../measurements/own-traffic-2026-10-25.md) |
| [04-sfos21-after.png](measurements/own-traffic-2026-10-25/04-sfos21-after.png) | The XGS 136 on npuep.ko 873a6662: 2,000 pings of 1,428 bytes, the kernel's outbound count 2,856,000 bytes 2,000 packets after | [own-traffic-2026-10-25.md](../measurements/own-traffic-2026-10-25.md) |
| [05-sfos22-after.png](measurements/own-traffic-2026-10-25/05-sfos22-after.png) | The second XGS 3300 on octep.ko 536e3602: 8.69 GBytes sent from its own host, the kernel's outbound count 9,391,103,681 bytes 1,057,224 packets after | [own-traffic-2026-10-25.md](../measurements/own-traffic-2026-10-25.md) |
| [06-sfos23-after.png](measurements/own-traffic-2026-10-25/06-sfos23-after.png) | The first XGS 3300 on octep.ko 536e3602: its inbound count 9,391,103,681 bytes 1,057,224 packets - the second board's outbound to the byte; 3.35 GBytes sent from its own host, its outbound count from 54,975,996 to 3,681,369,280 bytes | [own-traffic-2026-10-25.md](../measurements/own-traffic-2026-10-25.md) |

### measurements/panic-record-2026-11-05/ (3)

The page: [panic-record-2026-11-05.md](../measurements/panic-record-2026-11-05.md).

| image | what it shows | used on |
|---|---|---|
| [01-136-pre-timeout-panic-textdump-kept.png](measurements/panic-record-2026-11-05/01-136-pre-timeout-panic-textdump-kept.png) | XGS 136: watchdogd stopped, the pre-timeout's panic at +60 s, the textdump kept by savecore | [panic-record-2026-11-05.md](../measurements/panic-record-2026-11-05.md) |
| [02-136-pre-timeout-panic-backtrace.png](measurements/panic-record-2026-11-05/02-136-pre-timeout-panic-backtrace.png) | XGS 136: the textdump's backtrace - wd_timeout_cb's panic - and the message buffer's last lines | [panic-record-2026-11-05.md](../measurements/panic-record-2026-11-05.md) |
| [03-first-3300-panic-two-consoles-and-serial-only.png](measurements/panic-record-2026-11-05/03-first-3300-panic-two-consoles-and-serial-only.png) | First XGS 3300: a panic with both consoles (watchdog restart, no textdump), then with the serial console only (textdump, the debugger's restart) | [panic-record-2026-11-05.md](../measurements/panic-record-2026-11-05.md) |

### measurements/pcie-order-2026-10-25/ (3)

The page: [pcie-order-2026-10-25.md](../measurements/pcie-order-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-sfos21-before-the-change.png](measurements/pcie-order-2026-10-25/01-sfos21-before-the-change.png) | The XGS 136 on npuep.ko 590205fb: no line in the kernel's log, no pcie_order sysctl, and pciconf's PCI-Express line ending in RO NS - the two attributes on, as the firmware left them | [pcie-order-2026-10-25.md](../measurements/pcie-order-2026-10-25.md) |
| [02-sfos21-cleared-at-attach-and-measured.png](measurements/pcie-order-2026-10-25/02-sfos21-cleared-at-attach-and-measured.png) | The XGS 136 on npuep.ko c79fa33b: the driver's line "PCIe relaxed ordering and no-snoop cleared (device control 0x2040, was 0x2850)", RO NS gone from pciconf's line; as the driver leaves them it received 1000 MB at 959 Mbit/s and sent at 991; with the two set back on, 990 and 991; malformed 0 and unknown port 0 throughout | [pcie-order-2026-10-25.md](../measurements/pcie-order-2026-10-25.md) |
| [03-sfos21-ten-receives-alternated.png](measurements/pcie-order-2026-10-25/03-sfos21-ten-receives-alternated.png) | Ten 1 GB receives by the XGS 136 each way, alternated: cleared 990 once and 991 nine times; on 991 eight times, 950 and 943 once each; the receive path's malformed and unknown port counts 0 at the end | [pcie-order-2026-10-25.md](../measurements/pcie-order-2026-10-25.md) |

### measurements/pfsync-2026-11-15/ (2)

The page: [pfsync-2026-11-15.md](../measurements/pfsync-2026-11-15.md).

| image | what it shows | used on |
|---|---|---|
| [01-before-the-state-replaced.png](measurements/pfsync-2026-11-15/01-before-the-state-replaced.png) | Before the change, octep.ko 8c359419: the stream's state 1:06 old at second 68, then 0:01 at second 73 - replaced | [pfsync-2026-11-15.md](../measurements/pfsync-2026-11-15.md) |
| [02-after-the-state-kept.png](measurements/pfsync-2026-11-15/02-after-the-state-kept.png) | After it, octep.ko 2cec49f9: the state's age rising from 0:05 to 1:45, never replaced | [pfsync-2026-11-15.md](../measurements/pfsync-2026-11-15.md) |

### measurements/pfsync-numbers-2026-11-15/ (6)

The page: [pfsync-numbers-2026-11-15.md](../measurements/pfsync-numbers-2026-11-15.md).

| image | what it shows | used on |
|---|---|---|
| [01-before-the-copy-stands-still.png](measurements/pfsync-numbers-2026-11-15/01-before-the-copy-stands-still.png) | Before the change: the XGS 3300's state and the XGS 136's copy at the make's numbers, the copy strict, 250 MB behind at the end | [pfsync-numbers-2026-11-15.md](../measurements/pfsync-numbers-2026-11-15.md) |
| [02-before-the-live-segment-refused.png](measurements/pfsync-numbers-2026-11-15/02-before-the-live-segment-refused.png) | Before: a segment with the live numbers refused by the XGS 136's strict copy, state-mismatch 1687 to 1688 | [pfsync-numbers-2026-11-15.md](../measurements/pfsync-numbers-2026-11-15.md) |
| [03-after-the-copy-follows.png](measurements/pfsync-numbers-2026-11-15/03-after-the-copy-follows.png) | After: the XGS 3300's numbers written at each pass and the XGS 136's copy following; the stream stood still from about 18 s, the test machine's adapters | [pfsync-numbers-2026-11-15.md](../measurements/pfsync-numbers-2026-11-15.md) |
| [04-after-the-live-segment-passed.png](measurements/pfsync-numbers-2026-11-15/04-after-the-live-segment-passed.png) | After, octep.ko 9b42f139: the strict copy a gigabyte past its right edge, the live segment passed and the old one refused | [pfsync-numbers-2026-11-15.md](../measurements/pfsync-numbers-2026-11-15.md) |
| [05-after-unchecked-the-room-from-the-make.png](measurements/pfsync-numbers-2026-11-15/05-after-unchecked-the-room-from-the-make.png) | After, a connection made unchecked: the copy's room from the make, the live segment 7 MB ahead passed | [pfsync-numbers-2026-11-15.md](../measurements/pfsync-numbers-2026-11-15.md) |
| [06-the-xgs-136-writes-them-too.png](measurements/pfsync-numbers-2026-11-15/06-the-xgs-136-writes-them-too.png) | The XGS 136 carrying: its own state's numbers written at each keepalive pass | [pfsync-numbers-2026-11-15.md](../measurements/pfsync-numbers-2026-11-15.md) |

### measurements/plugin-releases-2026-11-06/ (7)

The page: [plugin-releases-2026-11-06.md](../measurements/plugin-releases-2026-11-06.md).

| image | what it shows | used on |
|---|---|---|
| [01-watchdog-1.0.2-hung-stop-first-3300.png](measurements/plugin-releases-2026-11-06/01-watchdog-1.0.2-hung-stop-first-3300.png) | First XGS 3300, Hardware Watchdog 1.0.2: the hang in the stop hooks ended by the timer, reset reason bit 25 | [plugin-releases-2026-11-06.md](../measurements/plugin-releases-2026-11-06.md) |
| [02-watchdog-1.0.1-hung-stop-first-3300.png](measurements/plugin-releases-2026-11-06/02-watchdog-1.0.1-hung-stop-first-3300.png) | First XGS 3300, Hardware Watchdog 1.0.1: the timer disarmed first, the 420 s pause sat out, reset reason bit 19 | [plugin-releases-2026-11-06.md](../measurements/plugin-releases-2026-11-06.md) |
| [03-watchdog-1.0.2-hung-stop-136.png](measurements/plugin-releases-2026-11-06/03-watchdog-1.0.2-hung-stop-136.png) | XGS 136, Hardware Watchdog 1.0.2: bit 25, the boot 170 s after the pause, and the stop hooks' times from the system log - the console's read at the end failed on the lab script's own fault, fixed after this run | [plugin-releases-2026-11-06.md](../measurements/plugin-releases-2026-11-06.md) |
| [04-kernelfollow-lock-first-3300.png](measurements/plugin-releases-2026-11-06/04-kernelfollow-lock-first-3300.png) | First XGS 3300, Kernel Follower 1.0.2 and 1.0.3 in turn: with the lock held 1.0.2 armed nothing and said otherwise, 1.0.3 armed the fall-back | [plugin-releases-2026-11-06.md](../measurements/plugin-releases-2026-11-06.md) |
| [05-ordinary-restarts.png](measurements/plugin-releases-2026-11-06/05-ordinary-restarts.png) | Ordinary restarts, the old releases and the candidates in turn on both appliances | [plugin-releases-2026-11-06.md](../measurements/plugin-releases-2026-11-06.md) |
| [06-soak.png](measurements/plugin-releases-2026-11-06/06-soak.png) | The soak: 20 and 22 restarts in an hour, every one ordinary | [plugin-releases-2026-11-06.md](../measurements/plugin-releases-2026-11-06.md) |
| [07-updated-to-the-releases.png](measurements/plugin-releases-2026-11-06/07-updated-to-the-releases.png) | The first XGS 3300 and the XGS 136 updated to Hardware Watchdog 1.0.2 and Kernel Follower 1.0.3 through the plugins' own update | [plugin-releases-2026-11-06.md](../measurements/plugin-releases-2026-11-06.md) |

### measurements/poe-136-2026-10-20/ (2)

The page: [poe-136-2026-10-20.md](../measurements/poe-136-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-switched-from-xgs-ports.png](measurements/poe-136-2026-10-20/01-switched-from-xgs-ports.png) | PoE switched from XGS: Ports on the XGS 136: port 12 off from the page, switched on behind its back and off again by the start hook, a power cycle of port 11, the refusals, and what the vendor's tool refuses on this module | [poe-136-2026-10-20.md](../measurements/poe-136-2026-10-20.md) |
| [02-xgs-ports-poe.png](measurements/poe-136-2026-10-20/02-xgs-ports-poe.png) | XGS: Ports on the XGS 136, its Power over Ethernet section: port 11 on with no device, port 12 switched off, each with Switch off or on and Power cycle | [poe-136-2026-10-20.md](../measurements/poe-136-2026-10-20.md) |

### measurements/poe-136-2026-10-29/ (3)

The page: [poe-136-2026-10-29.md](../measurements/poe-136-2026-10-29.md).

| image | what it shows | used on |
|---|---|---|
| [01-both-ports-powered.png](measurements/poe-136-2026-10-29/01-both-ports-powered.png) | PoE on the XGS 136 with a device on Port11 and one on Port12: both delivering, power good, detection Good, class 0, limit AT; Port11 1 W at 53.8 V and 31 mA, Port12 0 W at 53.9 V and 6 mA; the controller's own registers: ports 1 and 2 good and class 0, both enabled with power good, all four in its own auto mode; neither port has a link | [poe-136-2026-10-29.md](../measurements/poe-136-2026-10-29.md) |
| [02-xgs-ports-poe.jpg](measurements/poe-136-2026-10-29/02-xgs-ports-poe.jpg) | XGS: Ports on the XGS 136, its Power over Ethernet tab: ports 11 and 12 on and delivering power, Good(1), Class 0(1), 1 W at 53.9 V and 31 mA and 0 W at 53.9 V and 6 mA, limit AT | [poe-136-2026-10-29.md](../measurements/poe-136-2026-10-29.md) |
| [03-xgs-ports-limit-af.jpg](measurements/poe-136-2026-10-29/03-xgs-ports-limit-af.jpg) | XGS: Ports on the XGS 136 after Port12 was limited from the page: Port12 on and delivering power at 0 W, 53.8 V and 6 mA, its limit 15.4 W (AF) and its button Allow 30 W; Port11 at 30 W (AT) with Limit to 15.4 W | [poe-136-2026-10-29.md](../measurements/poe-136-2026-10-29.md) |

### measurements/policy-guard-136-2026-10-20/ (4)

The page: [policy-guard-136-2026-10-20.md](../measurements/policy-guard-136-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-before-the-guard.png](measurements/policy-guard-136-2026-10-20/01-before-the-guard.png) | The build before: the stream stays in the flow table after the policy, and stops | [policy-guard-136-2026-10-20.md](../measurements/policy-guard-136-2026-10-20.md) |
| [02-with-the-guard.png](measurements/policy-guard-136-2026-10-20/02-with-the-guard.png) | With the guard: taken out of the flow table, no frame in the clear, the stream goes on at 916 Mbit/s | [policy-guard-136-2026-10-20.md](../measurements/policy-guard-136-2026-10-20.md) |
| [03-the-counts.png](measurements/policy-guard-136-2026-10-20/03-the-counts.png) | The counts after the run: 5 taken out, 40 refused, every frame of it through the engine | [policy-guard-136-2026-10-20.md](../measurements/policy-guard-136-2026-10-20.md) |
| [04-on-the-xgs-3300.png](measurements/policy-guard-136-2026-10-20/04-on-the-xgs-3300.png) | The XGS 3300: the stream in the clear on the 136's Port7 until the tunnel covers it, then none, the 3300's flow_reval at 2 | [policy-guard-136-2026-10-20.md](../measurements/policy-guard-136-2026-10-20.md) |

### measurements/poll-held-2026-12-26/ (1)

| image | what it shows | used on |
|---|---|---|
| [01-136-log.png](measurements/poll-held-2026-12-26/01-136-log.png) | XGS 136, the heartbeat's lines in its own log: five silences of 23 to 49 s with the change under test, then 41 and 54 s with v0.2.0-alpha.5's driver and the coprocessor taken as gone; with the driver mended 1,629 beats sent and answered, none late, after 45 minutes of the same load | [the-poll-waited-behind-the-receive-thread-on-the-armada.md](../findings/the-poll-waited-behind-the-receive-thread-on-the-armada.md) |

### measurements/poll-held-2026-12-27/ (1)

| image | what it shows | used on |
|---|---|---|
| [01-136-runs.png](measurements/poll-held-2026-12-27/01-136-runs.png) | XGS 136, the longest time since the fast path's last answer in six runs that begin with the whole path check, a beat being due every 5 seconds: 12.9, 20.0 and 11.6 s with the first mend, 4.4, 4.7 and 4.7 s with this one | [the-poll-waited-behind-the-receive-thread-on-the-armada.md](../findings/the-poll-waited-behind-the-receive-thread-on-the-armada.md) |

### measurements/pollmode-2026-10-25/ (1)

The page: [pollmode-2026-10-25.md](../measurements/pollmode-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-three-boards-set-polling-mode.png](measurements/pollmode-2026-10-25/01-three-boards-set-polling-mode.png) | SET_POLLING_MODE asked of all three coprocessors, payload 0 and 1, beside a link query: the link query answered with status 0 and twelve bytes on each; SET_POLLING_MODE answered with status 1, an error, and eight bytes, every time, on vendor version 22, 23 and 21 | [pollmode-2026-10-25.md](../measurements/pollmode-2026-10-25.md) |

### measurements/port-errors-136-2026-10-20/ (2)

The page: [port-errors-136-2026-10-20.md](../measurements/port-errors-136-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-too-long-counted.png](measurements/port-errors-136-2026-10-20/01-too-long-counted.png) | An error only the switch sees: port 8's frame limit at 1,522 bytes, ten frames of 3,042 bytes lost and counted as too long, the limit put back | [port-errors-136-2026-10-20.md](../measurements/port-errors-136-2026-10-20.md) |
| [02-carrier-against-the-reads.png](measurements/port-errors-136-2026-10-20/02-carrier-against-the-reads.png) | The XGS 136's carrier changes against the cron that reads the switch's counters: every change outside a reload and a boot in the first seconds of the cron's minutes, and four ports still "no carrier" at 18:58 with their traffic crossing them | [port-errors-136-2026-10-20.md](../measurements/port-errors-136-2026-10-20.md) |

### measurements/port-forward-2026-12-27/ (3)

The page: [port-forward-2026-12-27.md](../measurements/port-forward-2026-12-27.md).

| image | what it shows | used on |
|---|---|---|
| [136.png](measurements/port-forward-2026-12-27/136.png) | The XGS 136 with the change: twelve kinds of connection with a port forward, a source translation or none come whole and in hardware, from 9,000 to 1,500 and inspected first too, and the one translated at both ends comes whole by the host | [port-forward-2026-12-27.md](../measurements/port-forward-2026-12-27.md) |
| [3300-before.png](measurements/port-forward-2026-12-27/3300-before.png) | The XGS 3300 with v0.2.0-alpha.5: every kind of port forward comes whole and is carried by the host, and only a source translation or none is in hardware | [port-forward-2026-12-27.md](../measurements/port-forward-2026-12-27.md) |
| [3300.png](measurements/port-forward-2026-12-27/3300.png) | The XGS 3300 with the change: ten kinds of connection with a port forward, a source translation or none come whole and in hardware, and the one translated at both ends comes whole by the host | [port-forward-2026-12-27.md](../measurements/port-forward-2026-12-27.md) |

### measurements/port-qos-2026-10-24/ (4)

The page: [port-qos-2026-10-24.md](../measurements/port-qos-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-port-speed-message.png](measurements/port-qos-2026-10-24/01-3300-port-speed-message.png) | The port-speed message for Port8 at 100: taken as a control message, and the stream through Port8 at 1,005 Mbit/s before and after it | [port-qos-2026-10-24.md](../measurements/port-qos-2026-10-24.md) |
| [02-3300-priority-bit.png](measurements/port-qos-2026-10-24/02-3300-priority-bit.png) | Two connections sharing Port8: the priority bit on the one to 5001 at second 14, read back from the fast path's entry, and the two at 304-310 and 690-697 Mbit/s before and after | [port-qos-2026-10-24.md](../measurements/port-qos-2026-10-24.md) |
| [03-3300-qos-commands.png](measurements/port-qos-2026-10-24/03-3300-qos-commands.png) | The seven QoS commands, each answered rc 0x8006, not dispatched | [port-qos-2026-10-24.md](../measurements/port-qos-2026-10-24.md) |
| [04-3300-coprocessor-rate-limit-log.png](measurements/port-qos-2026-10-24/04-3300-coprocessor-rate-limit-log.png) | The coprocessor's own log: the fast path started with -r 0, each queue's limit refused at boot with "bigger than link speed= 0", and no rate set since | [port-qos-2026-10-24.md](../measurements/port-qos-2026-10-24.md) |

### measurements/portal-recovery-2026-12-28/ (1)

The page: [portal-recovery-2026-12-28.md](../measurements/portal-recovery-2026-12-28.md).

| image | what it shows | used on |
|---|---|---|
| [3300.png](measurements/portal-recovery-2026-12-28/3300.png) | The XGS 3300: a Captive Portal client's download is in hardware at eight looks of eight before the coprocessor is stopped on purpose, straight after the fast path is taken up in place in 193 seconds, and half a minute later | [portal-recovery-2026-12-28.md](../measurements/portal-recovery-2026-12-28.md) |

### measurements/ports-back-2026-12-30/ (2)

The page: [ports-back-2026-12-30.md](../measurements/ports-back-2026-12-30.md).

| image | what it shows | used on |
|---|---|---|
| [reload-3300.png](measurements/ports-back-2026-12-30/reload-3300.png) | The third row on the XGS 3300, from its log: the reload did not finish, is asked once more for 300 s at most, did not finish the second time either; missing: Port6 to 136 Port7 (oxp7), without its address; the appliance restarts itself a second later; and in the boot after it 16 front ports, the address on its port, and whole.py's line that the front ports' interfaces have all that the configuration gives them | [ports-back-2026-12-30.md](../measurements/ports-back-2026-12-30.md) |
| [start-136.png](measurements/ports-back-2026-12-30/start-136.png) | Two starts of the XGS 136 with the coprocessor's network agent stopped for good, as the appliance has them. The first: its record says failed, Coprocessor; at 00:53:01 no front port has worked for 5 minutes, the coprocessor is reset, the ports are back after 45 s and the fast path answers again, taken up in place in 92 s. The second, with the agent behind the reset stopped as well: at 01:08:06 no front port works, and the appliance restarts itself; the start of 01:08:46 passed every step | [ports-back-2026-12-30.md](../measurements/ports-back-2026-12-30.md) |

### measurements/ports-own-addresses-2026-10-24/ (4)

The page: [ports-own-addresses-2026-10-24.md](../measurements/ports-own-addresses-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-136-before-every-port-on-the-placeholder.png](measurements/ports-own-addresses-2026-10-24/01-136-before-every-port-on-the-placeholder.png) | Before: all fourteen ports on the placeholder 02:01:02:03:04:06 onwards, the agent's own addresses different, a stream in hardware leaving with the placeholder | [ports-own-addresses-2026-10-24.md](../measurements/ports-own-addresses-2026-10-24.md) |
| [02-136-after-every-port-on-its-own-address.png](measurements/ports-own-addresses-2026-10-24/02-136-after-every-port-on-its-own-address.png) | After: all fourteen ports on their own addresses, the same as the agent's; link-local addresses made from them; a new DHCP lease on the WAN; a stream in hardware leaving with Port8's own address | [ports-own-addresses-2026-10-24.md](../measurements/ports-own-addresses-2026-10-24.md) |
| [03-136-before-an-address-set-by-hand.png](measurements/ports-own-addresses-2026-10-24/03-136-before-an-address-set-by-hand.png) | Before: Port8 given an address by hand - no ping across it, no stream; back on its hardware address, the ping again | [ports-own-addresses-2026-10-24.md](../measurements/ports-own-addresses-2026-10-24.md) |
| [04-136-after-an-address-set-by-hand.png](measurements/ports-own-addresses-2026-10-24/04-136-after-an-address-set-by-hand.png) | After: Port8 given an address by hand - the switch told within a sweep, the ping crosses, a stream in hardware leaves with the address set by hand; back on its own address, told again | [ports-own-addresses-2026-10-24.md](../measurements/ports-own-addresses-2026-10-24.md) |

### measurements/powerd-2026-10-17/ (8)

| image | what it shows | used on |
|---|---|---|
| [01-off-pc-to-3300.png](measurements/powerd-2026-10-17/01-off-pc-to-3300.png) |  | [appliance-defaults.md](../octep/appliance-defaults.md) |
| [02-off-3300-to-pc.png](measurements/powerd-2026-10-17/02-off-3300-to-pc.png) |  | [appliance-defaults.md](../octep/appliance-defaults.md) |
| [05-off-pc-to-3300-mtu1500.png](measurements/powerd-2026-10-17/05-off-pc-to-3300-mtu1500.png) |  | [appliance-defaults.md](../octep/appliance-defaults.md) |
| [06-off-3300-to-pc-mtu1500.png](measurements/powerd-2026-10-17/06-off-3300-to-pc-mtu1500.png) |  | [appliance-defaults.md](../octep/appliance-defaults.md) |
| [07-on-pc-to-3300-mtu1500.png](measurements/powerd-2026-10-17/07-on-pc-to-3300-mtu1500.png) |  | [appliance-defaults.md](../octep/appliance-defaults.md) |
| [08-on-3300-to-pc-mtu1500.png](measurements/powerd-2026-10-17/08-on-3300-to-pc-mtu1500.png) |  | [appliance-defaults.md](../octep/appliance-defaults.md) |
| [09-on-pc-to-3300-mtu9000.png](measurements/powerd-2026-10-17/09-on-pc-to-3300-mtu9000.png) |  | [appliance-defaults.md](../octep/appliance-defaults.md) |
| [10-on-3300-to-pc-mtu9000.png](measurements/powerd-2026-10-17/10-on-3300-to-pc-mtu9000.png) |  | [appliance-defaults.md](../octep/appliance-defaults.md) |

### measurements/pppoe-3300-2026-11-14/ (8)

The page: [pppoe-3300-2026-11-14.md](../measurements/pppoe-3300-2026-11-14.md).

| image | what it shows | used on |
|---|---|---|
| [01-a-ethernet-maker-on-jail-sends.png](measurements/pppoe-3300-2026-11-14/01-a-ethernet-maker-on-jail-sends.png) | A, Ethernet, maker on, the jail sends: 934 to 941 Mbit/s, 99 % wire to wire, the CPUs 1 to 3 % busy | [pppoe-3300-2026-11-14.md](../measurements/pppoe-3300-2026-11-14.md) |
| [02-a-ethernet-maker-on-jail-receives.png](measurements/pppoe-3300-2026-11-14/02-a-ethernet-maker-on-jail-receives.png) | A, Ethernet, maker on, the jail receives: 798 to 941 Mbit/s, 99 % wire to wire | [pppoe-3300-2026-11-14.md](../measurements/pppoe-3300-2026-11-14.md) |
| [03-b-ethernet-maker-off-jail-sends.png](measurements/pppoe-3300-2026-11-14/03-b-ethernet-maker-off-jail-sends.png) | B, Ethernet, maker off, the jail sends: 803 to 941 Mbit/s, every frame to the host, the CPUs 9 to 13 % busy | [pppoe-3300-2026-11-14.md](../measurements/pppoe-3300-2026-11-14.md) |
| [04-b-ethernet-maker-off-jail-receives.png](measurements/pppoe-3300-2026-11-14/04-b-ethernet-maker-off-jail-receives.png) | B, Ethernet, maker off, the jail receives: 853 to 941 Mbit/s, the busiest CPU 19 to 36 % | [pppoe-3300-2026-11-14.md](../measurements/pppoe-3300-2026-11-14.md) |
| [05-c-pppoe-maker-on-jail-sends.png](measurements/pppoe-3300-2026-11-14/05-c-pppoe-maker-on-jail-sends.png) | C, PPPoE, maker on, the jail sends: 835 to 931 Mbit/s, none in hardware, flow_nonhop up 176 to 188 a run | [pppoe-3300-2026-11-14.md](../measurements/pppoe-3300-2026-11-14.md) |
| [06-c-pppoe-maker-on-jail-receives.png](measurements/pppoe-3300-2026-11-14/06-c-pppoe-maker-on-jail-receives.png) | C, PPPoE, maker on, the jail receives: 909 to 933 Mbit/s, one CPU 54 to 73 % busy | [pppoe-3300-2026-11-14.md](../measurements/pppoe-3300-2026-11-14.md) |
| [07-d-pppoe-maker-off-jail-sends.png](measurements/pppoe-3300-2026-11-14/07-d-pppoe-maker-off-jail-sends.png) | D, PPPoE, maker off, the jail sends: 909 to 933 Mbit/s, none in hardware | [pppoe-3300-2026-11-14.md](../measurements/pppoe-3300-2026-11-14.md) |
| [08-d-pppoe-maker-off-jail-receives.png](measurements/pppoe-3300-2026-11-14/08-d-pppoe-maker-off-jail-receives.png) | D, PPPoE, maker off, the jail receives: 856 to 933 Mbit/s, one CPU 54 to 63 % busy | [pppoe-3300-2026-11-14.md](../measurements/pppoe-3300-2026-11-14.md) |

### measurements/qsched-2026-10-25/ (4)

The page: [qsched-2026-10-25.md](../measurements/qsched-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-sfos22-the-queue-the-frames-wait-in.png](measurements/qsched-2026-10-25/01-sfos22-the-queue-the-frames-wait-in.png) | The second XGS 3300, vendor version 22: switch port 8's eight egress queues - empty idle; with the two connections in hardware crossing it, 457 to 511 frames in queue 0 and none in the other seven; with the host's EF and unmarked streams, the same; with port 0's ingress map sending priority 0 to queue 3, still queue 0 | [qsched-2026-10-25.md](../measurements/qsched-2026-10-25.md) |
| [02-sfos22-ef-and-unmarked-weighted-and-strict.png](measurements/qsched-2026-10-25/02-sfos22-ef-and-unmarked-weighted-and-strict.png) | The second XGS 3300: the host's EF and unmarked streams sharing port 8 - weighted, 438 to 472 against 463 to 502 Mbit/s; strict for all eight, 456 to 548 against 388 to 476; strict with port 0 taking a frame's priority from its IP header first, 407 to 441 against 499 to 535 | [qsched-2026-10-25.md](../measurements/qsched-2026-10-25.md) |
| [03-sfos22-the-priority-bit-strict.png](measurements/qsched-2026-10-25/03-sfos22-the-priority-bit-strict.png) | The second XGS 3300: strict for all eight, the fast path's priority bit set on the connection to 5001 at second 8 - read back from the entry, and the two at 304 to 310 and 693 to 699 Mbit/s after it as before, three seconds before it apart | [qsched-2026-10-25.md](../measurements/qsched-2026-10-25.md) |
| [04-three-boards-the-switch-as-left.png](measurements/qsched-2026-10-25/04-three-boards-the-switch-as-left.png) | Each board's switch as its coprocessor's firmware leaves it: on the XGS 3300s, vendor version 22 and 23, and the XGS 136, vendor version 21 - port 0 in DSA mode with its priority from the tag then the IP header, port 8 the same in normal mode, default priority 0, and every port's scheduling weighted | [qsched-2026-10-25.md](../measurements/qsched-2026-10-25.md) |

### measurements/receive-path-limits-2026-11-11/ (25)

The page: [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md).

| image | what it shows | used on |
|---|---|---|
| [01-queues-one-stream.png](measurements/receive-path-limits-2026-11-11/01-queues-one-stream.png) | One TCP stream from the PC through the XGS 136 to the second XGS 3300, host mode, the release module: 903 Mbit/s; the host took 1,550,605 frames in q0 and almost none in the others, 775,329 from F1 and 775,314 from Port8 | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [02-queues-four-streams.png](measurements/receive-path-limits-2026-11-11/02-queues-four-streams.png) | Four streams: 938 Mbit/s; 442,317, 53, 812,296 and 363,484 frames in q0 to q3 | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [03-queues-one-stream-reverse.png](measurements/receive-path-limits-2026-11-11/03-queues-one-stream-reverse.png) | One stream from the second XGS 3300 to the PC: 930 Mbit/s; 878,578 frames in q0, 79,885 from F1 and 798,745 from Port8 | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [04-queues-eight-streams-reverse.png](measurements/receive-path-limits-2026-11-11/04-queues-eight-streams-reverse.png) | Eight streams from the second XGS 3300 to the PC: 937 Mbit/s; 358,041, 135,854, 359,412 and 123,633 frames in q0 to q3 | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [05-netmap-queue-1024-tcp8.png](measurements/receive-path-limits-2026-11-11/05-netmap-queue-1024-tcp8.png) | IPS on Port8, netmap queue of 1,024 slots, eight TCP streams: 935 Mbit/s, 812,115 frames in, 0 dropped, the CPUs 36 % busy | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [06-netmap-queue-1024-udp.png](measurements/receive-path-limits-2026-11-11/06-netmap-queue-1024-udp.png) | Netmap queue of 1,024 slots, one UDP flow at 800 Mbit/s in 256-byte datagrams: 224 Mbit/s received, 68 % lost, 1,665,304 of 3,414,090 frames dropped at the queue, the CPUs 49 % busy | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [07-netmap-queue-2048-udp.png](measurements/receive-path-limits-2026-11-11/07-netmap-queue-2048-udp.png) | Netmap queue of 2,048 slots, the same flood: 232 Mbit/s, 67 % lost, 1,532,531 of 3,416,831 dropped, 47 % busy | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [08-netmap-queue-4096-udp.png](measurements/receive-path-limits-2026-11-11/08-netmap-queue-4096-udp.png) | Netmap queue of 4,096 slots, the same flood: 255 Mbit/s, 63 % lost, 1,535,023 of 3,417,844 dropped, 49 % busy | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [09-netmap-queue-4096-tcp8.png](measurements/receive-path-limits-2026-11-11/09-netmap-queue-4096-tcp8.png) | Netmap queue of 4,096 slots, eight TCP streams: 825 Mbit/s, 717,407 frames in, 0 dropped, 47 % busy | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [10-ips-mtu9000-buffers-2048.png](measurements/receive-path-limits-2026-11-11/10-ips-mtu9000-buffers-2048.png) | Port8 at MTU 9,000, netmap's buffers of 2,048 bytes: netmap refuses the port, "netmap buf size (2048) < device MTU (9000)", and Suricata does not run | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [11-ips-mtu9000-buffers-9216.png](measurements/receive-path-limits-2026-11-11/11-ips-mtu9000-buffers-9216.png) | Buffers of 9,216 bytes, 36,864 of them, 324 MB: Suricata runs on Port8 at MTU 9,000; the refusal line shown is the earlier one's | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [12-ips-buffers-9216-jumbo-lost.png](measurements/receive-path-limits-2026-11-11/12-ips-buffers-9216-jumbo-lost.png) | With the 9,216-byte buffers: pings of 56 and 1,472 bytes 5 of 5, of 8,972 bytes 0 of 5; eight TCP streams through Suricata at 937 Mbit/s, 0 dropped | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [13-no-ips-jumbo-crosses.png](measurements/receive-path-limits-2026-11-11/13-no-ips-jumbo-crosses.png) | Without IPS: pings of 8,972 bytes 5 of 5; eight TCP streams at 935 Mbit/s | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [14-ips-packet-size-9018-jumbo-lost.png](measurements/receive-path-limits-2026-11-11/14-ips-packet-size-9018-jumbo-lost.png) | Suricata's packet size at 9,018 as well: pings of 8,972 bytes still 0 of 5; TCP at 935 Mbit/s | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [15-kernel-log-cut-to-2048.png](measurements/receive-path-limits-2026-11-11/15-kernel-log-cut-to-2048.png) | The kernel's log: "nm_os_generic_xmit_frame size 2048 < len 9014", seven lines, rate-limited - netmap's emulated transmit cutting each frame to its 2,048-byte cluster | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [16-csum-forwarded-pc-to-3300.png](measurements/receive-path-limits-2026-11-11/16-csum-forwarded-pc-to-3300.png) | Forwarded from the PC through the XGS 136 to the second XGS 3300, test build de6c6e3e: Port8's offload off, 945 Mbit/s at 31 %; on, 943 Mbit/s at 26 %, 817,243 frames checked by the coprocessor, 0 bad, 0 checksums computed | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [17-csum-own-send-without.png](measurements/receive-path-limits-2026-11-11/17-csum-own-send-without.png) | The XGS 136's own TCP to the second XGS 3300 without checksum offload, test build efc82f38: 990 Mbit/s, the CPUs 7 % busy | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [18-csum-own-receive-without.png](measurements/receive-path-limits-2026-11-11/18-csum-own-receive-without.png) | The XGS 136 receiving without checksum offload: 914 Mbit/s, 21 % busy | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [19-csum-own-send-with.png](measurements/receive-path-limits-2026-11-11/19-csum-own-send-with.png) | The XGS 136 sending with checksum offload, test build de6c6e3e: 990 Mbit/s, 7 % busy, 138,442 checksums computed by the coprocessor | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [20-csum-own-receive-with.png](measurements/receive-path-limits-2026-11-11/20-csum-own-receive-with.png) | The XGS 136 receiving with checksum offload: 990 Mbit/s, 6 % busy, 138,844 checked, 0 bad | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [21-five-tuple-tcp-one-queue.png](measurements/receive-path-limits-2026-11-11/21-five-tuple-tcp-one-queue.png) | Test build 493cb635, the five-tuple hash, IPS on four rings, one TCP stream: 852 Mbit/s, 807,184 frames in q2 and 39 in q3, 0 dropped, 37 % busy | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [22-five-tuple-udp8-three-runs.png](measurements/receive-path-limits-2026-11-11/22-five-tuple-udp8-three-runs.png) | The five-tuple hash, eight UDP flows three times: 259, 310 and 276 Mbit/s received, 16, 12 and 11 % dropped at the ring, the CPUs 95, 93 and 92 % busy | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [23-vlan-bridge-setting-0-and-1.png](measurements/receive-path-limits-2026-11-11/23-vlan-bridge-setting-0-and-1.png) | A bridge over VLAN 100 on the XGS 136, test build de6c6e3e. Setting 0: 928 Mbit/s, nothing made, the host taking 832,138 and 440,204 frames at 24 % busy. Setting 1: 934 Mbit/s, 9 made, the host taking 247,292 and 133,869 at 8 % | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [24-vlan-bridge-setting-2-and-reverse.png](measurements/receive-path-limits-2026-11-11/24-vlan-bridge-setting-2-and-reverse.png) | Setting 2: 934 Mbit/s, 9 made, the host taking 177,999 and 97,836 frames at 5 %. Setting 1 from the jail: 920 Mbit/s, 9 made, 335,889 and 334,651 at 21 % | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |
| [25-vlan-bridge-30-seconds.png](measurements/receive-path-limits-2026-11-11/25-vlan-bridge-30-seconds.png) | Setting 1 for 30 seconds each way: 933 and 922 Mbit/s, 17 made each time, the host taking 1,122,364 and 602,461 frames, then 1,194,172 and 1,191,748 | [receive-path-limits-2026-11-11.md](../measurements/receive-path-limits-2026-11-11.md) |

### measurements/receive-poll-2026-10-17/ (5)

| image | what it shows | used on |
|---|---|---|
| [10ms-64.png](measurements/receive-poll-2026-10-17/10ms-64.png) | 10 ms and 64 frames: 18.2 Mbit/s | [a-hundred-polls-a-second-on-the-armada.md](../findings/a-hundred-polls-a-second-on-the-armada.md) |
| [1ms-1024-reverse.png](measurements/receive-poll-2026-10-17/1ms-1024-reverse.png) | 1 ms and 1024 frames, the other way: 934 Mbit/s | [a-hundred-polls-a-second-on-the-armada.md](../findings/a-hundred-polls-a-second-on-the-armada.md) |
| [1ms-1024.png](measurements/receive-poll-2026-10-17/1ms-1024.png) | 1 ms and 1024 frames: 773 Mbit/s | [a-hundred-polls-a-second-on-the-armada.md](../findings/a-hundred-polls-a-second-on-the-armada.md) |
| [1ms-256.png](measurements/receive-poll-2026-10-17/1ms-256.png) | 1 ms and 256 frames: 704 Mbit/s | [a-hundred-polls-a-second-on-the-armada.md](../findings/a-hundred-polls-a-second-on-the-armada.md) |
| [1ms-64.png](measurements/receive-poll-2026-10-17/1ms-64.png) | 1 ms and 64 frames: 185 Mbit/s | [a-hundred-polls-a-second-on-the-armada.md](../findings/a-hundred-polls-a-second-on-the-armada.md) |

### measurements/recover-reload-limit-3300-2026-11-30/ (4)

The page: [recover-reload-limit-3300-2026-11-30.md](../measurements/recover-reload-limit-3300-2026-11-30.md).

| image | what it shows | used on |
|---|---|---|
| [01-the-reload-ended-at-300-s-its-step-its-waiter-and-the-lock-holder-named.png](measurements/recover-reload-limit-3300-2026-11-30/01-the-reload-ended-at-300-s-its-step-its-waiter-and-the-lock-holder-named.png) | The reload held in Unbound's stop, ended at 300 s: recover.sh names the step it began (unbound_configure_do), the flock waiting in lockf, the process holding Unbound's start lock, the reload's last lines and what it left undone, then taken up in place in 573 s - and fstat of the lock with the waiter's kernel stack | [recover-reload-limit-3300-2026-11-30.md](../measurements/recover-reload-limit-3300-2026-11-30.md) |
| [02-a-reload-in-time-says-none-of-it.png](measurements/recover-reload-limit-3300-2026-11-30/02-a-reload-in-time-says-none-of-it.png) | A recovery with no lock held: the reload ends in time and recover.sh says none of the new lines - taken up in place in 313 s | [recover-reload-limit-3300-2026-11-30.md](../measurements/recover-reload-limit-3300-2026-11-30.md) |
| [03-what-the-reload-waits-in-the-lock-s-holder-first-each-with-its-kernel-stack.png](measurements/recover-reload-limit-3300-2026-11-30/03-what-the-reload-waits-in-the-lock-s-holder-first-each-with-its-kernel-stack.png) | The log after 120 seconds of a reload that waits for Unbound's start lock: the lock's holder first, then the recovery's processes, the waiting flock, configd and Unbound, each with its wait channel and its kernel stack | [recover-reload-limit-3300-2026-11-30.md](../measurements/recover-reload-limit-3300-2026-11-30.md) |
| [04-the-recovery-s-own-lines-and-one-with-nothing-held.png](measurements/recover-reload-limit-3300-2026-11-30/04-the-recovery-s-own-lines-and-one-with-nothing-held.png) | The same recovery's own lines, ended at 300 s and taken up in place in 576 s, and one with nothing held: no line of what it waits in, taken up in place in 312 s | [recover-reload-limit-3300-2026-11-30.md](../measurements/recover-reload-limit-3300-2026-11-30.md) |

### measurements/recovery-3300-2026-12-28/ (1)

The page: [recovery-3300-2026-12-28.md](../measurements/recovery-3300-2026-12-28.md).

| image | what it shows | used on |
|---|---|---|
| [01-recoveries.png](measurements/recovery-3300-2026-12-28/01-recoveries.png) | The XGS 3300's own logs: the five recoveries with what the Intrusion Detection wrote meanwhile, 2,226,799 lines and 422,035,167 bytes before the change and 4 to 6 lines after it; and the second of them, where the driver saw no acknowledgement in 3,000 ms at 06:49:35 and the bring-up went on at 06:49:36 as if it had, until the channel was asked for once more by hand and acknowledged after 8 ms | [recovery-3300-2026-12-28.md](../measurements/recovery-3300-2026-12-28.md) |

### measurements/relay-3300-2026-11-11/ (3)

The page: [relay-3300-2026-11-11.md](../measurements/relay-3300-2026-11-11.md).

| image | what it shows | used on |
|---|---|---|
| [01-relay-status.png](measurements/relay-3300-2026-11-11/01-relay-status.png) | The read: Port1 and Port2 the only pair, bypass disabled, unarmed, the watchdog disabled, the last trigger a power fault | [relay-3300-2026-11-11.md](../measurements/relay-3300-2026-11-11.md) |
| [02-relay-failure-path.png](measurements/relay-3300-2026-11-11/02-relay-failure-path.png) | The failure path: armed, the watchdog at 3 s, the relay in bypass 3.8 s later, the WAN gateway silent for 9 s while the link stayed up, released by -d | [relay-3300-2026-11-11.md](../measurements/relay-3300-2026-11-11.md) |
| [03-relay-after.png](measurements/relay-3300-2026-11-11/03-relay-after.png) | After: the relay as found but bit 0x800, the tool's -u leaving it, the host's WAN as before | [relay-3300-2026-11-11.md](../measurements/relay-3300-2026-11-11.md) |

### measurements/release-check-2026-11-03/ (110)

The page: [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md).

| image | what it shows | used on |
|---|---|---|
| [01-first-3300-verify-after-boot.png](measurements/release-check-2026-11-03/01-first-3300-verify-after-boot.png) | The first XGS 3300, vendor version 23, after its boot on the candidate: install/verify.sh with 8 checks passed, 0 failed, exit 0 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [02-136-verify-after-boot.png](measurements/release-check-2026-11-03/02-136-verify-after-boot.png) | The XGS 136, vendor version 21, after its boot on the candidate: install/verify.sh with 13 checks passed, 0 failed, exit 0 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [03-first-3300-pages-data.png](measurements/release-check-2026-11-03/03-first-3300-pages-data.png) | The first XGS 3300: the 14 configd actions the XGS pages read, as the pages run them, each valid JSON with no error | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [04-second-3300-verify-after-boot.png](measurements/release-check-2026-11-03/04-second-3300-verify-after-boot.png) | The second XGS 3300, vendor version 22, after its boot on the candidate: install/verify.sh with 8 checks passed, 0 failed, exit 0 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [05-second-3300-pages-data.png](measurements/release-check-2026-11-03/05-second-3300-pages-data.png) | The second XGS 3300: the 14 configd actions the XGS pages read, each valid | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [06-136-pages-data.png](measurements/release-check-2026-11-03/06-136-pages-data.png) | The XGS 136: 12 of the 14 actions valid, portstats not read on the XGS 136 on purpose, poe "console busy" twice and valid the third time | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [10-136-perf-B-b1.png](measurements/release-check-2026-11-03/10-136-perf-B-b1.png) | The XGS 136, B's first boot (11:24, npuep d0d9952c): the series - idle, iperf3, the round trip and HTTP - one stream down at 52-62 Mbit/s in that boot; its HTTP close run 2 has no figures, the run in which the host stopped (1005); the script's error line came from reading the second XGS 3300's uptime while it restarted | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [100-first-3300-w2-l6-plain-stop-2.png](measurements/release-check-2026-11-03/100-first-3300-w2-l6-plain-stop-2.png) | The first XGS 3300, 11:41: the same, taken up in place in 173 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [101-second-3300-w2-l0.png](measurements/release-check-2026-11-03/101-second-3300-w2-l0.png) | The second XGS 3300 after the install: the same, looks at +13, +34 and +55 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [102-136-w2-l0.png](measurements/release-check-2026-11-03/102-136-w2-l0.png) | The XGS 136 after the install: the same with npuep 147248cf, looks at +11, +32 and +52 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [103-second-3300-w2-l1-1.png](measurements/release-check-2026-11-03/103-second-3300-w2-l1-1.png) | The second XGS 3300, 12:00: not a result - the stop, sent over a console the slow looks held, was refused by the console's lock and never sent; nothing happened for 420 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [104-first-3300-w2-b.png](measurements/release-check-2026-11-03/104-first-3300-w2-b.png) | The first XGS 3300, a boot with its coprocessor's sshd refusing for 180 s from its first answer: no quiesce, gone 0, nothing said | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [105-136-w2-l10-feeder.png](measurements/release-check-2026-11-03/105-136-w2-l10-feeder.png) | The XGS 136, 12:02: the feeder stopped, the link down - continued over the console at 32 s, no reset; the link stayed down after it (1022) | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [106-second-3300-w2-l1-1-again.png](measurements/release-check-2026-11-03/106-second-3300-w2-l1-1-again.png) | The second XGS 3300, 12:21-12:30: 1012's stop again, the stop's script waiting 40 s for the console now - octep told at 33 s; the recovery found six recoveries in 24 hours and restarted the appliance | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [107-first-3300-w2-l7.png](measurements/release-check-2026-11-03/107-first-3300-w2-l7.png) | The first XGS 3300, 12:24-12:31: the coprocessor's watchdog feeder stopped as soon as its ssh answered, 113 s into the host's boot - continued 8 s later, no reset | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [108-first-3300-w2-l3-1002-1.png](measurements/release-check-2026-11-03/108-first-3300-w2-l3-1002-1.png) | The first XGS 3300, 12:31: 1002's case - left as it is and the feeder continued over the console 24 s after the stop, the address given again at 45 s, the link back | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [109-second-3300-w2-l1-2.png](measurements/release-check-2026-11-03/109-second-3300-w2-l1-2.png) | The second XGS 3300, 12:33-12:45: 1012's stop - octep told at 34 s, taken up in place in 211 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [11-136-perf-A-a1.png](measurements/release-check-2026-11-03/11-136-perf-A-a1.png) | The XGS 136, A's first boot (12:09, npuep 12b01440): the same series, one stream down at 423-533 Mbit/s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [110-first-3300-w2-l3-1002-2-retell-held.png](measurements/release-check-2026-11-03/110-first-3300-w2-l3-1002-2-retell-held.png) | The first XGS 3300, 12:38: the same within ten minutes of that - the feeder continued at 23 s, the address given again at 12:42:17, 602 s after the first | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [111-second-3300-w2-l1-3.png](measurements/release-check-2026-11-03/111-second-3300-w2-l1-3.png) | The second XGS 3300, 12:45-12:57: the same - octep told at 34 s, taken up in place in 190 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [112-136-w2-hour.png](measurements/release-check-2026-11-03/112-136-w2-hour.png) | The XGS 136, 12:45-13:45: feeder.py every five minutes for an hour - one process, two threads, 21,308 to 21,312 KB, 4.5 s of CPU, gone 0, the link answering | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [113-first-3300-w2-l5-f6-report-only.png](measurements/release-check-2026-11-03/113-first-3300-w2-l5-f6-report-only.png) | The first XGS 3300, 12:49: the userland stopped, the link answering - said and not acted on 32 s after the stop; the host froze at the coprocessor's reset and came back by its watchdog, as on main | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [114-second-3300-w2-l4-1002-behind-portstats.png](measurements/release-check-2026-11-03/114-second-3300-w2-l4-1002-behind-portstats.png) | The second XGS 3300, 12:57: 1002's case with portstats.py started 8 s after the stop - still trying the link when the watch asked, so the watch had the console first; continued at 24 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [115-first-3300-w2-l1.png](measurements/release-check-2026-11-03/115-first-3300-w2-l1.png) | The first XGS 3300, 12:59-13:11: the same - octep told at 32 s, taken up in place in 175 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [116-second-3300-w2-l4-1002-behind-portstats-2.png](measurements/release-check-2026-11-03/116-second-3300-w2-l4-1002-behind-portstats-2.png) | The second XGS 3300, 13:09: the same with portstats.py on the console from 13:09:10 to 13:09:37 - the watch waited behind it and continued the feeder at 13:09:47, 44 s after the stop; no reset | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [117-first-3300-1018-boots.png](measurements/release-check-2026-11-03/117-first-3300-1018-boots.png) | The first XGS 3300, 14:14-14:19: two restarts with the fix - switch-jumbo.sh waited for the link at +105 s and used it 5 s later, the link answering at +115 and +116 s; the list of the console's sessions in this photo is a script's error, taken from earlier days, and is read again in the next | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [118-second-3300-1018-boots.png](measurements/release-check-2026-11-03/118-second-3300-1018-boots.png) | The second XGS 3300, 14:14-14:20: two restarts with the fix - switch-jumbo.sh waited at +135 and +137 s and used the link 5 s later, the link answering at +146 and +148 s, the address the one session on the console | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [119-136-1018-boots.png](measurements/release-check-2026-11-03/119-136-1018-boots.png) | The XGS 136, 14:13-14:18: two restarts with the fix - the link answering at +86 s both times, the address the one session on the console | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [12-136-perf-B-b2.png](measurements/release-check-2026-11-03/12-136-perf-B-b2.png) | The XGS 136, B's second boot (12:29, npuep d0d9952c): the same series, one stream down at 443-552 Mbit/s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [120-first-3300-1018-boot-2-console-order.png](measurements/release-check-2026-11-03/120-first-3300-1018-boot-2-console-order.png) | The first XGS 3300, the second of those boots read again with the console's sessions of that day only: the address the one session, ended at 14:19:00 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [121-first-3300-alpha13-verify.png](measurements/release-check-2026-11-03/121-first-3300-alpha13-verify.png) | The first XGS 3300 before the release, main f5a2eeb installed as an update installs it: install/verify.sh with 8 checks passed, 0 failed, exit 0 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [122-second-3300-alpha13-verify.png](measurements/release-check-2026-11-03/122-second-3300-alpha13-verify.png) | The second XGS 3300 before the release, main f5a2eeb: install/verify.sh with 8 checks passed, 0 failed, exit 0 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [123-136-alpha13-verify.png](measurements/release-check-2026-11-03/123-136-alpha13-verify.png) | The XGS 136 before the release, main f5a2eeb: install/verify.sh with 13 checks passed, 0 failed, exit 0 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [124-first-3300-1004-race-main.png](measurements/release-check-2026-11-03/124-first-3300-1004-race-main.png) | The first XGS 3300, 16:16, not a result: the octep module on the disk written after the boot, the host stopping inside the first cycle | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [125-first-3300-alpha13-update.png](measurements/release-check-2026-11-03/125-first-3300-alpha13-update.png) | The first XGS 3300, 16:24, after XGS: Updates installed v0.1.0-alpha.13 from the releases channel: installed from update, nothing waits for a reboot, octep 4adb8488 loaded; install/verify.sh 8 passed, 0 failed, exit 0. The CPU read 91.6 C right after the update's build, and 50 C half a minute later | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [126-second-3300-alpha13-update.png](measurements/release-check-2026-11-03/126-second-3300-alpha13-update.png) | The second XGS 3300, 16:29, after the update and the page's reboot: v0.1.0-alpha.13 installed from update, octep 4adb8488 in place before the boot and loaded; install/verify.sh 8 passed, 0 failed, exit 0 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [127-136-alpha13-update.png](measurements/release-check-2026-11-03/127-136-alpha13-update.png) | The XGS 136, 16:29, after the update and the page's reboot: v0.1.0-alpha.13 installed from update, npuep 147248cf in place before the boot and loaded; install/verify.sh 13 passed, 0 failed, exit 0 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [128-first-3300-1004-race-alpha13.png](measurements/release-check-2026-11-03/128-first-3300-1004-race-alpha13.png) | The first XGS 3300, 16:32, v0.1.0-alpha.13's octep 4adb8488 in place before the boot: the stream at 11,192 Mbit/s, three cycles of taking the twelve ports away and adding them again, then the host stopped inside the fourth; it booted again at 16:34:58 and kept no trap text | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [129-first-3300-1004-race-fix.png](measurements/release-check-2026-11-03/129-first-3300-1004-race-fix.png) | The first XGS 3300, 16:43-16:45, 1027's octep 210b416c in place before the boot: the stream at 11,898 Mbit/s, 40 of 40 cycles with 12 ports back each time, the host not restarted | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [13-136-one-stream-down-where-it-loses.png](measurements/release-check-2026-11-03/13-136-one-stream-down-where-it-loses.png) | The XGS 136, 12:47: where one stream down loses - its part a went through the host, not the fast path, the flow maker being off then ("flows in the table now: 0"), and is a second host-path run; part c the second XGS 3300's host sending straight to the PC, 533-616 Mbit/s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [130-first-3300-1004-race-fix-2.png](measurements/release-check-2026-11-03/130-first-3300-1004-race-fix-2.png) | The same boot, 16:46-16:48: 40 more cycles under a stream at 11,602 Mbit/s, the host not restarted | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [14-136-perf-A-a2.png](measurements/release-check-2026-11-03/14-136-perf-A-a2.png) | The XGS 136, A's second boot (13:16, npuep 12b01440): the same series, one stream down at 106-155 Mbit/s; the sender, the second XGS 3300, was on A's octep 1709a70f in this series | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [15-second-3300-host-sending-boot-1253.png](measurements/release-check-2026-11-03/15-second-3300-host-sending-boot-1253.png) | The second XGS 3300, 13:35, its boot of 12:53 on A's octep 1709a70f: its host sending straight to the PC over its F1, no XGS 136 between - one stream at 516-1,198 Mbit/s, four at 9,241 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [16-ab-comparison.png](measurements/release-check-2026-11-03/16-ab-comparison.png) | The A against B tables as rc-ab-report.py printed them, for both boxes | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [20-136-n1-devctl-detach-candidate.png](measurements/release-check-2026-11-03/20-136-n1-devctl-detach-candidate.png) | The XGS 136, 11:48:45, npuep d0d9952c: devctl detach npuep0 with debug.debugger_on_panic 0 - the host restarted and wrote a dump, a page fault; the last two lines are the script's own errors (it was changed while it ran), and the trap is in the next photo | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [21-136-n1-the-trap.png](measurements/release-check-2026-11-03/21-136-n1-the-trap.png) | The XGS 136: the dump's trap - fault virtual address 0x28, process devctl, sysctl_root from kernel_sysctlbyname from npuep_ifnets_quiet | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [22-136-n1-devctl-detach-the-fix.png](measurements/release-check-2026-11-03/22-136-n1-devctl-detach-the-fix.png) | The XGS 136, 12:07:27: devctl detach npuep0 on the fix's module 4780b80e, loaded since the boot of 11:53 - the first line names the file on the disk by then, 12b01440, alpha.12's for the next boot; devctl exit 0 and the clean restart 75 s on: the host lived the detach. The dump lines after that are the candidate's of 11:48, read by the script's mistake; this run wrote none (next photo) | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [23-136-n1-the-fix-the-next-boot.png](measurements/release-check-2026-11-03/23-136-n1-the-fix-the-next-boot.png) | The XGS 136, the boot after the fix's run: devctl's exit 0, npuep0 detached with 4,662 DMA allocations given back, the line the host wrote when it had lived, and no dump newer than the candidate's; npuep 12b01440 is A's, loaded at this boot | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [24-136-F1-ten-reloads.png](measurements/release-check-2026-11-03/24-136-F1-ten-reloads.png) | The XGS 136, 14:15-14:37, npuep d0d9952c checked at every run: ten reloads under four sysctl loops and four IPv6 connect loops, every one lived, devbuf 2,389 allocations and 551,610,352 bytes before and after each - the K after that figure is a label error, the unit is bytes; a path on the PC in its header is masked | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [25-136-F2-stop-1.png](measurements/release-check-2026-11-03/25-136-F2-stop-1.png) | The XGS 136, F2 run 1, 14:41: not a result - the host's link to its coprocessor was down after the reloads by hand (the last reload's one blind try to give its address was not answered, 1010), so the stop never reached the coprocessor | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [25-136-F2-stop-2.png](measurements/release-check-2026-11-03/25-136-F2-stop-2.png) | The XGS 136, F2 run 2: the coprocessor's Linux stopped under four sysctl loops, taken as gone and taken up in place in 90 s, the host never restarted; the recovery's lines carry the tag octep: on the XGS 136 too | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [25-136-F2-stop-3.png](measurements/release-check-2026-11-03/25-136-F2-stop-3.png) | The XGS 136, F2 run 3: the same, taken up in place in 99 s; after it the host's link to its coprocessor stayed down (1010) | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [26-136-F9-http-close-six-runs.png](measurements/release-check-2026-11-03/26-136-F9-http-close-six-runs.png) | The XGS 136: six HTTP runs of 1,024 connections with a new one for each response, pf's states flushed before each - all lived, 553 then 954-963 Mbit/s, 1 response of about 51,000 failed | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [30-second-3300-perf-B-b1.png](measurements/release-check-2026-11-03/30-second-3300-perf-B-b1.png) | The second XGS 3300, B's first boot (11:46, octep e109669f): idle, the round trip and the eight-minute soak, 61 of 61 passes | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [31-second-3300-perf-A-a1.png](measurements/release-check-2026-11-03/31-second-3300-perf-A-a1.png) | The second XGS 3300, A's boot (12:53, v0.1.0-alpha.12's octep): the same series, 61 of 61 passes | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [32-second-3300-perf-B-b2.png](measurements/release-check-2026-11-03/32-second-3300-perf-B-b2.png) | The second XGS 3300, B's second boot (13:37, octep e109669f): the same series, 61 of 61 passes | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [41-second-3300-F8-releasing-checks.png](measurements/release-check-2026-11-03/41-second-3300-F8-releasing-checks.png) | The second XGS 3300, octep e109669f: test-detach-refusal.sh and test-stop-writes.sh under a stream, both exit 0 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [42-second-3300-F3-stop-1.png](measurements/release-check-2026-11-03/42-second-3300-F3-stop-1.png) | The second XGS 3300, F3 run 1, 15:28: quiesced 39 s after the stop, SysRq sent after it, then the host froze in the recovery; the photo ends while the host was down - it booted again at 15:34:35, reset by the hardware watchdog (1004) | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [42-second-3300-F3-stop-2.png](measurements/release-check-2026-11-03/42-second-3300-F3-stop-2.png) | The second XGS 3300, F3 run 2, 15:39: no quiesce before the coprocessor's reset, and the host froze | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [42-second-3300-F3-stop-3.png](measurements/release-check-2026-11-03/42-second-3300-F3-stop-3.png) | The second XGS 3300, F3 run 3, 15:48: quiesced 39 s after the stop, taken up in place in 172 s; its "booted again: YES" is false - the boot time moved by one second, a step of the clock | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [43-second-3300-F4-panic-1.png](measurements/release-check-2026-11-03/43-second-3300-F4-panic-1.png) | The second XGS 3300, F4 run 1: a panic of the coprocessor's Linux, the host up, the coprocessor back in 213 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [43-second-3300-F4-panic-2.png](measurements/release-check-2026-11-03/43-second-3300-F4-panic-2.png) | The second XGS 3300, F4 run 2: the same, back in 236 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [44-second-3300-F7-recovery-udp6-1.png](measurements/release-check-2026-11-03/44-second-3300-F7-recovery-udp6-1.png) | The second XGS 3300, F7 run 1: an octep recovery under four IPv6 connect loops, 123.6 million connects, taken up in place in 332 s, no panic | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [44-second-3300-F7-recovery-udp6-2.png](measurements/release-check-2026-11-03/44-second-3300-F7-recovery-udp6-2.png) | The second XGS 3300, F7 run 2: the same, 125.1 million connects, taken up in place in 334 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [45-second-3300-F3b-O1-candidate.png](measurements/release-check-2026-11-03/45-second-3300-F3b-O1-candidate.png) | The second XGS 3300, F3b with main's feeder.py (md5 7c1a4728, sha256 7a3ac402), 16:24-16:30: its coprocessor's sshd stopped and a look taking 13.0 s, then the stop, sent over the console - which left the console answering; no quiesce, and the host froze | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [46-second-3300-F3b-O1-the-fix.png](measurements/release-check-2026-11-03/46-second-3300-F3b-O1-the-fix.png) | The second XGS 3300, F3b with 1008's feeder.py as it was then (md5 4cc9303d, sha256 28b2edbe, the same logic), 16:40-16:46: the same; its watch asked the console, was answered and left the coprocessor, and the host froze at the reset of its stopped watchdog feeder | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [47-second-3300-F5-early-stop-1.png](measurements/release-check-2026-11-03/47-second-3300-F5-early-stop-1.png) | The second XGS 3300, F5 run 1, 16:59: the stop as soon as the link answered after a boot - no quiesce, and the host froze | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [47-second-3300-F5-early-stop-2.png](measurements/release-check-2026-11-03/47-second-3300-F5-early-stop-2.png) | The second XGS 3300, F5 run 2, 17:10: the same | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [48-second-3300-F6-userland-stopped.png](measurements/release-check-2026-11-03/48-second-3300-F6-userland-stopped.png) | The second XGS 3300, F6, 17:19: the coprocessor's userland stopped, its kernel answering every echo - no quiesce, and the host froze at the watchdog's reset | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [50-second-3300-F3-the-fix-two-runs-logged.png](measurements/release-check-2026-11-03/50-second-3300-F3-the-fix-two-runs-logged.png) | The second XGS 3300, 17:31 and 17:38, the two F3 runs with 1008's feeder.py (sha256 1843b3a4) as the run's script logged them: quiesced at 32 s of silence, the coprocessor's kernel not asked for its state, taken up in place in 176 and 178 s, booted again: no | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [60-soak-two-parts.png](measurements/release-check-2026-11-03/60-soak-two-parts.png) | The soak in its two parts - the XGS 136's streams from Port3, then from F1 - and the first, middle and last looks at each box | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [61-soak-kernel-lines-and-port3.png](measurements/release-check-2026-11-03/61-soak-kernel-lines-and-port3.png) | What the three kernels logged in the soak's hours, and the PC's own record of its link on the XGS 136's Port3 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [62-136-L1-main-console-held.png](measurements/release-check-2026-11-03/62-136-L1-main-console-held.png) | The XGS 136, 23:43, F11 run 1: main's mgmt-link.sh coprocessor while feeder.py's look held the console - its login typed into that session and refused there as a command, its address command run there; the test's holder could not get the console | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [63-136-L1-main-session-held.png](measurements/release-check-2026-11-03/63-136-L1-main-session-held.png) | The XGS 136, 23:46, F11 run 2: main's script while the test's holder held the console - it ended in 10 s with the coprocessor not answering, and its typing ran later in the holder's shell, leaving the console at a password prompt | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [64-136-L1-fix-session-held.png](measurements/release-check-2026-11-03/64-136-L1-fix-session-held.png) | The XGS 136, 23:47, F11 run 3: the fix's script, md5 52a8850a, with no blind writer - the holder found the password prompt and gave up; the fix logged in in its own session and the coprocessor answered in 31 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [65-136-L1-fix-session-held-2.png](measurements/release-check-2026-11-03/65-136-L1-fix-session-held-2.png) | The XGS 136, 23:48, F11 run 4: the fix's script while the holder held the console for 25 s and a look of feeder.py came after it - it waited through both, the holder read its own line undisturbed, and the coprocessor answered in 78 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [66-136-F1-1007-three-reloads.png](measurements/release-check-2026-11-03/66-136-F1-1007-three-reloads.png) | The XGS 136, 23:54-00:00, F1 again with 1007's npuep 4780b80e, checked at every run: three reloads under the same loops, every one lived, reload.sh exit 0, devbuf 6,629 allocations and 560,351,632 bytes before and after each | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [67-first-3300-merged-verify-after-boot.png](measurements/release-check-2026-11-03/67-first-3300-merged-verify-after-boot.png) | The first XGS 3300 after its boot on the four merged: install/verify.sh with 8 checks passed, 0 failed, exit 0, from the source tree 5f4e4b0 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [68-first-3300-merged-pages-data.png](measurements/release-check-2026-11-03/68-first-3300-merged-pages-data.png) | The first XGS 3300 on the four merged: the 14 configd actions the pages read, each valid with no error | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [69-first-3300-merged-traffic.png](measurements/release-check-2026-11-03/69-first-3300-merged-traffic.png) | The first XGS 3300 on the four merged, octep 71a6c3f0: three passes of one stream and three of four through the second XGS 3300's fast path, then everything set up taken away | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [70-136-merged-verify-after-boot.png](measurements/release-check-2026-11-03/70-136-merged-verify-after-boot.png) | The XGS 136 after its boot on the four merged: install/verify.sh with 13 checks passed, 0 failed, exit 0 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [71-136-merged-pages-data.png](measurements/release-check-2026-11-03/71-136-merged-pages-data.png) | The XGS 136 on the four merged: 13 of the 14 actions valid, portstats not read on the XGS 136 on purpose | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [72-second-3300-F3b-late-1.png](measurements/release-check-2026-11-03/72-second-3300-F3b-late-1.png) | The second XGS 3300, F3b again run 1, 00:33-00:45 UTC: sshd stopped and a look taking 13.1 s, the stop sent at 00:37:59, the host lost at 00:39:50 and booted again; the run's own report ends in a syntax error - its script was edited while it ran | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [73-second-3300-F3b-late-2.png](measurements/release-check-2026-11-03/73-second-3300-F3b-late-2.png) | The second XGS 3300, F3b again run 2, 00:49-01:01 UTC: a look taking 27.4 s, the stop sent at 00:54:02, no quiesce - gone 0 at the logger's last line - and the host booted again | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [74-second-3300-F3b-late-2-timeline.png](measurements/release-check-2026-11-03/74-second-3300-F3b-late-2-timeline.png) | The second XGS 3300, F3b again run 2's timeline: the link's echo and the console's holder at each change, the console's sessions - the look reading T (stopped) at 00:55:08 - feeder.py's lines and the reset reason | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [75-second-3300-1002-main.png](measurements/release-check-2026-11-03/75-second-3300-1002-main.png) | The second XGS 3300, F12 with main's feeder.py b09fdad5, 01:07-01:17: the watchdog feeder stopped and the link down, no quiesce - the console answered - and the host booted again | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [76-second-3300-1002-fix-1.png](measurements/release-check-2026-11-03/76-second-3300-1002-fix-1.png) | The second XGS 3300, F12 with the fix prepared for 1002 (feeder.py a8e42b96), run 1, 01:18-01:29: left as it is and the watchdog feeder continued over its console at 01:21:23; the host up throughout | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [77-second-3300-1002-main-timeline.png](measurements/release-check-2026-11-03/77-second-3300-1002-main-timeline.png) | The second XGS 3300, F12 with main's feeder.py, its timeline: the watch's ask from 36.1 s answered alive, the next look's session from 54.6 s, the logger's last line at 58.4 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [78-second-3300-1002-fix-1-timeline.png](measurements/release-check-2026-11-03/78-second-3300-1002-fix-1-timeline.png) | The second XGS 3300, F12 with the fix, run 1's first 100 s: the link silent from 4.3 s, the watch's ask from 36.1 s, the next looks reading the feeder sleeping | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [79-second-3300-1002-fix-2.png](measurements/release-check-2026-11-03/79-second-3300-1002-fix-2.png) | The second XGS 3300, F12 with the fix, run 2, 01:29-01:40: the same, the feeder continued at 01:32:57; the host up throughout | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [80-second-3300-1002-fix-2-timeline.png](measurements/release-check-2026-11-03/80-second-3300-1002-fix-2-timeline.png) | The second XGS 3300, F12 with the fix, run 2's first 100 s: the link silent from 4.3 s, the watch's ask from 35.9 s, the next looks reading the feeder sleeping | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [81-first-3300-994-octep-main.png](measurements/release-check-2026-11-03/81-first-3300-994-octep-main.png) | The first XGS 3300, 02:58: main's octep 71a6c3f0 - devctl detach octep0 under four loops connecting UDP over IPv6: exit 0 in 5 s, 4,829,114 connects, the host up. The header's "octep loaded 4adb8488" is the file put on the disk for the next boot, not the module that ran; the kernel line is cut at 170 characters, and the figure it loses, the longest a ring took to stop, was 0 us | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [82-first-3300-994-octep-fix.png](measurements/release-check-2026-11-03/82-first-3300-994-octep-fix.png) | The first XGS 3300, 03:02: 1016's octep 4adb8488, loaded at this boot - the same detach: exit 0 in 6 s, 5,673,744 connects, the host up; the longest a ring took to stop, cut off here, was 0 us | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [83-136-F1-fence-three-reloads.png](measurements/release-check-2026-11-03/83-136-F1-fence-three-reloads.png) | The XGS 136, 03:00-03:07: three reloads under F1's loads with 1015's npuep 147248cf - every one lived, reload.sh exit 0, devbuf 2,389 allocations and 551,610,352 bytes before and after each. The module run 1 unloaded was 1007's 4780b80e, loaded at that boot, though the header names only 147248cf; the paths on the PC in the header are masked | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [84-first-3300-962-octep-fix-quiesced.png](measurements/release-check-2026-11-03/84-first-3300-962-octep-fix-quiesced.png) | The first XGS 3300, 03:06, F14: the coprocessor quiesced first - gone 1, its heartbeat alive - then the same detach: exit 0 in 5 s, 5,332,668 connects, the host up. Its section for the kernel's lines came back empty; the next photo has them from the system log | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [85-first-3300-962-octep-fix-kernel-lines.png](measurements/release-check-2026-11-03/85-first-3300-962-octep-fix-kernel-lines.png) | The first XGS 3300, F14's kernel lines from the system log, 03:06:24-03:06:39: taken as gone, the management link down with its buffers kept, ring 1 down, the RPC's buffers kept, detached. The lines are cut at 194 characters; the longest a ring took to stop was 0 us | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [86-first-3300-octep-fix-verify.png](measurements/release-check-2026-11-03/86-first-3300-octep-fix-verify.png) | The first XGS 3300, 03:10, the boot after F14, source ad48cca: verify.sh - the chain intact, 8 passed, 0 failed, 1 worth a look (no ARMADA endpoint, as on every XGS 3300), exit 0 | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [87-first-3300-octep-fix-pages-data.png](measurements/release-check-2026-11-03/87-first-3300-octep-fix-pages-data.png) | The same boot: the 14 data sources of the XGS pages, each answering in a second or less | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [88-first-3300-octep-fix-traffic.png](measurements/release-check-2026-11-03/88-first-3300-octep-fix-traffic.png) | The same boot, 03:10-03:13: the PC downloading from an iperf3 server on the first XGS 3300 through the second's translation - one stream 2,145, 2,094 and 3,663 Mbit/s, four streams 9,733, 9,849 and 9,750 Mbit/s; afterwards gone 0 and no receive watchdog stall on either box. Its 3 kernel lines naming a timeout are one line of octep giving the board's microflow timeout, once for each of the three boots its message buffer kept | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [89-first-3300-octep-fix-releasing-checks.png](measurements/release-check-2026-11-03/89-first-3300-octep-fix-releasing-checks.png) | The first XGS 3300, 03:17-03:20, 1016's octep 4adb8488 loaded at this boot: RELEASING.md's checks - test-detach-refusal.sh refused if_del, stop, rx_quiesce and kldunload while a ring was held, exit 0; test-stop-writes.sh under a stream toward the box, 4,564 words written in the second before the rings stopped and 0 in the second after, exit 0; 12 front ports and the datapath up after the restart | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [90-first-3300-1010-boots.png](measurements/release-check-2026-11-03/90-first-3300-1010-boots.png) | The first XGS 3300, 03:24-03:30, mgmt-link.sh c33cd5f5: two restarts, oxmgmt0 up 96 and 95 s after the boot, the coprocessor answering at +128 s both times | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [91-second-3300-1010-boots.png](measurements/release-check-2026-11-03/91-second-3300-1010-boots.png) | The second XGS 3300, 03:25-03:32, c33cd5f5: oxmgmt0 up at +127 and +126 s, the coprocessor answering at +159 s both times | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [92-136-1010-boots.png](measurements/release-check-2026-11-03/92-136-1010-boots.png) | The XGS 136, 03:25-03:30, c33cd5f5: the coprocessor answering at +98 and +99 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [93-first-3300-1010-boots-3s.png](measurements/release-check-2026-11-03/93-first-3300-1010-boots-3s.png) | The first XGS 3300, 03:33-03:41, a84cf06c, merged as 1017: oxmgmt0 up at +95 s, the coprocessor answering at +184 and +210 s - in both, a look of feeder.py and switch-jumbo.sh had the console first | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [94-second-3300-1010-boots-3s.png](measurements/release-check-2026-11-03/94-second-3300-1010-boots-3s.png) | The second XGS 3300, 03:33-03:41, a84cf06c: the coprocessor answering at +147 s with the address first, and at +263 s with a look of feeder.py first | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [95-136-1010-boots-3s.png](measurements/release-check-2026-11-03/95-136-1010-boots-3s.png) | The XGS 136, 03:33-03:38, a84cf06c: the coprocessor answering at +87 and +86 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [96-971-reporter-three-boxes.png](measurements/release-check-2026-11-03/96-971-reporter-three-boxes.png) |  | *no page yet* |
| [97-first-3300-w2-l0.png](measurements/release-check-2026-11-03/97-first-3300-w2-l0.png) | The first XGS 3300 after the install, 11:19-11:25: feeder.py 44b17f7e, npu-run.sh 1aaed7e5 and octep 4adb8488 in place before the boot, feeder.py with two threads, looks at +12, +32 and +54 s, the link answering | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [98-first-3300-w2-l9-a.png](measurements/release-check-2026-11-03/98-first-3300-w2-l9-a.png) | The first XGS 3300, 11:27-11:32: npu-run.sh on the box - the console's mark, a stopped getty (exit 69), the coprocessor's sshd stopped, a continuation prompt cleared by the Ctrl-C (the console's log shows "> ^C" and then "~#"), and the look of feeder.py that met one; the password prompt could not be made | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |
| [99-first-3300-w2-l6-plain-stop-1.png](measurements/release-check-2026-11-03/99-first-3300-w2-l6-plain-stop-1.png) | The first XGS 3300, 11:33: #768's plain stop - found silent at 19 s and again at 31 s, octep told at 33 s, taken up in place in 170 s | [release-check-2026-11-03.md](../measurements/release-check-2026-11-03.md) |

### measurements/release-check-2026-12-29/ (6)

The page: [release-check-2026-12-29.md](../measurements/release-check-2026-12-29.md).

| image | what it shows | used on |
|---|---|---|
| [gate136.png](measurements/release-check-2026-12-29/gate136.png) | The same in four downloads through the XGS 136: each went on | [release-check-2026-12-29.md](../measurements/release-check-2026-12-29.md) |
| [gate3300.png](measurements/release-check-2026-12-29/gate3300.png) | Hardware offloading switched off for three seconds in four downloads through the XGS 3300: each went on | [release-check-2026-12-29.md](../measurements/release-check-2026-12-29.md) |
| [loads.png](measurements/release-check-2026-12-29/loads.png) | The XGS 3300 loses 30.6 and 26.4 inspected frames a second with 0.2.0-alpha.5 and none with the candidate, and its slowest echoes come after 17 to 34 ms instead of 154 and 160; the XGS 136 loses 36.3 and 44.3 a second with 0.2.0-alpha.5 and 0.0 to 1.2 with the candidate | [release-check-2026-12-29.md](../measurements/release-check-2026-12-29.md) |
| [losses.png](measurements/release-check-2026-12-29/losses.png) | Seven stops of the coprocessor, five on the XGS 3300 and two on the XGS 136: taken up in place each time, no appliance restarted; the front ports back after 141 to 213 seconds on the XGS 3300 and 103 and 104 on the XGS 136 | [release-check-2026-12-29.md](../measurements/release-check-2026-12-29.md) |
| [soaks.png](measurements/release-check-2026-12-29/soaks.png) | Two soaks of 30 minutes, both passed: 21,594,565 connections through the XGS 136 and 17,547,369 through the XGS 3300, no closing refused wrongly and no front port that stopped | [release-check-2026-12-29.md](../measurements/release-check-2026-12-29.md) |
| [speeds.png](measurements/release-check-2026-12-29/speeds.png) | 0.2.0-alpha.5 and the candidate side by side on both appliances: in all fourteen rows each median lies within the other release's own scatter | [release-check-2026-12-29.md](../measurements/release-check-2026-12-29.md) |

### measurements/release-check-2026-12-31/ (37)

The page: [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md).

| image | what it shows | used on |
|---|---|---|
| [ends-dark.svg](measurements/release-check-2026-12-31/ends-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [ends-light.svg](measurements/release-check-2026-12-31/ends-light.svg) | 17,285 connections that the server ended in four rounds, thousands at one moment, every client told within 0.31 s; and 1,739,477 ends of connections under full load that the drivers judged, none of them refused | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [ends-narrow-dark.svg](measurements/release-check-2026-12-31/ends-narrow-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [ends-narrow-light.svg](measurements/release-check-2026-12-31/ends-narrow-light.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [half-hour-dark.svg](measurements/release-check-2026-12-31/half-hour-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [half-hour-light.svg](measurements/release-check-2026-12-31/half-hour-light.svg) | Half an hour under full load on the XGS 136 and on the XGS 3300: new connections a second, minute by minute, and the totals: 21,108,425 and 17,464,458 connections, no end of a connection refused wrongly, no front port stopped | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [half-hour-narrow-dark.svg](measurements/release-check-2026-12-31/half-hour-narrow-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [half-hour-narrow-light.svg](measurements/release-check-2026-12-31/half-hour-narrow-light.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [loads-dark.svg](measurements/release-check-2026-12-31/loads-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [loads-light.svg](measurements/release-check-2026-12-31/loads-light.svg) | Three loads at once on both appliances with the Intrusion Detection on: 1.0.0-beta.1 opens, answers and inspects as much as 0.2.0-alpha.6 | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [loads-narrow-dark.svg](measurements/release-check-2026-12-31/loads-narrow-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [loads-narrow-light.svg](measurements/release-check-2026-12-31/loads-narrow-light.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [loads.png](measurements/release-check-2026-12-31/loads.png) | New connections a second beside the other loads: 11,312 to 11,888 through the XGS 136 with 0.2.0-alpha.6 and 11,230 to 11,532 with 1.0.0-beta.1, 9,050 to 11,874 and 10,330 to 10,968 through the XGS 3300 | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [pages-dark.svg](measurements/release-check-2026-12-31/pages-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [pages-light.svg](measurements/release-check-2026-12-31/pages-light.svg) | 37 pages with their tabs opened on both appliances in English and in Arabic; the only failed requests are those of a plugin that is not installed on that appliance | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [pages-narrow-dark.svg](measurements/release-check-2026-12-31/pages-narrow-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [pages-narrow-light.svg](measurements/release-check-2026-12-31/pages-narrow-light.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [poster-dark.png](measurements/release-check-2026-12-31/poster-dark.png) |  | *no page yet* |
| [poster-dark.svg](measurements/release-check-2026-12-31/poster-dark.svg) |  | *no page yet* |
| [poster-light.png](measurements/release-check-2026-12-31/poster-light.png) |  | *no page yet* |
| [poster-light.svg](measurements/release-check-2026-12-31/poster-light.svg) |  | *no page yet* |
| [poster-narrow-dark.svg](measurements/release-check-2026-12-31/poster-narrow-dark.svg) |  | *no page yet* |
| [poster-narrow-light.svg](measurements/release-check-2026-12-31/poster-narrow-light.svg) |  | *no page yet* |
| [pppoe-dark.svg](measurements/release-check-2026-12-31/pppoe-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [pppoe-light.svg](measurements/release-check-2026-12-31/pppoe-light.svg) | A WAN by PPPoE: 555 and 856 Mbit/s through the XGS 136, 880 and 919 through the XGS 3300; 2,500 connections closed, reset or refused as they should be | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [pppoe-narrow-dark.svg](measurements/release-check-2026-12-31/pppoe-narrow-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [pppoe-narrow-light.svg](measurements/release-check-2026-12-31/pppoe-narrow-light.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [recovery-dark.svg](measurements/release-check-2026-12-31/recovery-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [recovery-light.svg](measurements/release-check-2026-12-31/recovery-light.svg) | A coprocessor stopped on purpose: the XGS 136 took it up again in 87 s and the XGS 3300 in 172 s, neither restarted; a client had no answer for 110 s and 135 s | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [recovery-narrow-dark.svg](measurements/release-check-2026-12-31/recovery-narrow-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [recovery-narrow-light.svg](measurements/release-check-2026-12-31/recovery-narrow-light.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [soaks.png](measurements/release-check-2026-12-31/soaks.png) | Two soaks of 30 minutes, both passed: 21,108,425 connections through the XGS 136 and 17,464,458 through the XGS 3300, no closing refused wrongly and no front port that stopped | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [speed-dark.svg](measurements/release-check-2026-12-31/speed-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [speed-light.svg](measurements/release-check-2026-12-31/speed-light.svg) | Speed of 1.0.0-beta.1 against 0.2.0-alpha.6 on both appliances: every median lies inside the spread of the runs | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [speed-narrow-dark.svg](measurements/release-check-2026-12-31/speed-narrow-dark.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [speed-narrow-light.svg](measurements/release-check-2026-12-31/speed-narrow-light.svg) |  | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |
| [speeds.png](measurements/release-check-2026-12-31/speeds.png) | 0.2.0-alpha.6 and 1.0.0-beta.1 on the same two appliances: in all fourteen rows each median lies within the other release's own scatter | [release-check-2026-12-31.md](../measurements/release-check-2026-12-31.md) |

### measurements/release-check-2027-01-02/ (31)

The page: [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md).

| image | what it shows | used on |
|---|---|---|
| [ends-dark.svg](measurements/release-check-2027-01-02/ends-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [ends-light.svg](measurements/release-check-2027-01-02/ends-light.svg) | 17,354 connections that the server ended in four rounds, thousands at one moment, every client told within 0.28 s; and 2,083,110 ends of connections under full load that the drivers judged, none of them refused | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [ends-narrow-dark.svg](measurements/release-check-2027-01-02/ends-narrow-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [ends-narrow-light.svg](measurements/release-check-2027-01-02/ends-narrow-light.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [half-hour-dark.svg](measurements/release-check-2027-01-02/half-hour-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [half-hour-light.svg](measurements/release-check-2027-01-02/half-hour-light.svg) | Half an hour under full load on the XGS 136 and on the XGS 3300: new connections a second, minute by minute, and the totals: 20,923,068 and 21,621,087 connections, no end of a connection refused wrongly, no front port stopped | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [half-hour-narrow-dark.svg](measurements/release-check-2027-01-02/half-hour-narrow-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [half-hour-narrow-light.svg](measurements/release-check-2027-01-02/half-hour-narrow-light.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [loads-dark.svg](measurements/release-check-2027-01-02/loads-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [loads-light.svg](measurements/release-check-2027-01-02/loads-light.svg) | Three loads at once on both appliances with the Intrusion Detection on: 1.0.0-beta.2 opens, answers and inspects as much as 1.0.0-beta.1 through the XGS 136, and more through the XGS 3300 | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [loads-narrow-dark.svg](measurements/release-check-2027-01-02/loads-narrow-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [loads-narrow-light.svg](measurements/release-check-2027-01-02/loads-narrow-light.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [loads.png](measurements/release-check-2027-01-02/loads.png) | Three loads together with the Intrusion Detection on, four runs of each release on each appliance: connections opened, requests answered, the streams, an echo, the processor, the frames inspected and what the driver lost | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [pages-dark.svg](measurements/release-check-2027-01-02/pages-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [pages-light.svg](measurements/release-check-2027-01-02/pages-light.svg) | 37 pages with their tabs opened on both appliances in English and in Arabic; the only failed requests are those of a plugin that is not installed on that appliance | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [pages-narrow-dark.svg](measurements/release-check-2027-01-02/pages-narrow-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [pages-narrow-light.svg](measurements/release-check-2027-01-02/pages-narrow-light.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [pppoe-dark.svg](measurements/release-check-2027-01-02/pppoe-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [pppoe-light.svg](measurements/release-check-2027-01-02/pppoe-light.svg) | A WAN by PPPoE: 555 and 845 Mbit/s through the XGS 136, 917 and 931 through the XGS 3300; 2,500 connections closed, reset or refused as they should be | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [pppoe-narrow-dark.svg](measurements/release-check-2027-01-02/pppoe-narrow-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [pppoe-narrow-light.svg](measurements/release-check-2027-01-02/pppoe-narrow-light.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [recovery-dark.svg](measurements/release-check-2027-01-02/recovery-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [recovery-light.svg](measurements/release-check-2027-01-02/recovery-light.svg) | A coprocessor stopped on purpose: the XGS 136 took it up again in 86 s and the XGS 3300 in 183 s, neither restarted; a client had no answer for 107 s and 141 s | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [recovery-narrow-dark.svg](measurements/release-check-2027-01-02/recovery-narrow-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [recovery-narrow-light.svg](measurements/release-check-2027-01-02/recovery-narrow-light.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [soaks.png](measurements/release-check-2027-01-02/soaks.png) | Two soaks of 30 minutes, both passed: 20,923,068 connections through the XGS 136 and 21,621,087 through the XGS 3300, no closing refused wrongly and no front port that stopped | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [speed-dark.svg](measurements/release-check-2027-01-02/speed-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [speed-light.svg](measurements/release-check-2027-01-02/speed-light.svg) | Speed of 1.0.0-beta.2 against 1.0.0-beta.1 on both appliances: every median lies inside the spread of the runs | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [speed-narrow-dark.svg](measurements/release-check-2027-01-02/speed-narrow-dark.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [speed-narrow-light.svg](measurements/release-check-2027-01-02/speed-narrow-light.svg) |  | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |
| [speeds.png](measurements/release-check-2027-01-02/speeds.png) | 1.0.0-beta.1 and 1.0.0-beta.2 on the same two appliances: in all fourteen rows each median lies within the other release's own scatter | [release-check-2027-01-02.md](../measurements/release-check-2027-01-02.md) |

### measurements/release-check-alpha15-1-2026-11-07/ (5)

The page: [release-check-alpha15-1-2026-11-07.md](../measurements/release-check-alpha15-1-2026-11-07.md).

| image | what it shows | used on |
|---|---|---|
| [01-first-3300-user-path-0dc9bb2a.png](measurements/release-check-alpha15-1-2026-11-07/01-first-3300-user-path-0dc9bb2a.png) | The first XGS 3300, vendor version 23: from v0.1.0-alpha.15 to the candidate through XGS: Updates, the bar's steps to its end, a restart, verify.sh 9 passed and 0 failed | [release-check-alpha15-1-2026-11-07.md](../measurements/release-check-alpha15-1-2026-11-07.md) |
| [02-second-3300-user-path-0dc9bb2a.png](measurements/release-check-alpha15-1-2026-11-07/02-second-3300-user-path-0dc9bb2a.png) | The second XGS 3300, vendor version 22: the update to the candidate, its driver rebuilt, a restart, verify.sh 9 passed and 0 failed | [release-check-alpha15-1-2026-11-07.md](../measurements/release-check-alpha15-1-2026-11-07.md) |
| [03-136-user-path-0dc9bb2a.png](measurements/release-check-alpha15-1-2026-11-07/03-136-user-path-0dc9bb2a.png) | The XGS 136, vendor version 21: the update to the candidate, the driver it built the one running, a restart, verify.sh 14 passed and 0 failed with 14 front ports | [release-check-alpha15-1-2026-11-07.md](../measurements/release-check-alpha15-1-2026-11-07.md) |
| [04-soak-2h-0dc9bb2a.png](measurements/release-check-alpha15-1-2026-11-07/04-soak-2h-0dc9bb2a.png) | Two hours on 0dc9bb2a: 1215 passes and none failed on the three paths, the hourly medians, and each appliance's driver counters and kernel memory at its first and last look | [release-check-alpha15-1-2026-11-07.md](../measurements/release-check-alpha15-1-2026-11-07.md) |
| [05-three-take-the-release.png](measurements/release-check-alpha15-1-2026-11-07/05-three-take-the-release.png) | The three appliances taking v0.1.0-alpha.15.1 from the releases channel: the release's commit, its signature checked with the release key, the archive's size and SHA-256 the signed ones, and verify.sh after it | [release-check-alpha15-1-2026-11-07.md](../measurements/release-check-alpha15-1-2026-11-07.md) |

### measurements/release-check-alpha15-2-2026-11-07/ (5)

The page: [release-check-alpha15-2-2026-11-07.md](../measurements/release-check-alpha15-2-2026-11-07.md).

| image | what it shows | used on |
|---|---|---|
| [01-first-3300-user-path-ac1d51d1.png](measurements/release-check-alpha15-2-2026-11-07/01-first-3300-user-path-ac1d51d1.png) | The first XGS 3300, vendor version 23: from v0.1.0-alpha.15.1 to the candidate through XGS: Updates, the driver rebuilt, a restart, verify.sh 9 passed and 0 failed | [release-check-alpha15-2-2026-11-07.md](../measurements/release-check-alpha15-2-2026-11-07.md) |
| [02-second-3300-user-path-ac1d51d1.png](measurements/release-check-alpha15-2-2026-11-07/02-second-3300-user-path-ac1d51d1.png) | The second XGS 3300, vendor version 22: the update to the candidate, a restart, verify.sh 9 passed and 0 failed | [release-check-alpha15-2-2026-11-07.md](../measurements/release-check-alpha15-2-2026-11-07.md) |
| [03-136-user-path-ac1d51d1.png](measurements/release-check-alpha15-2-2026-11-07/03-136-user-path-ac1d51d1.png) | The XGS 136, vendor version 21: the update to the candidate, a restart, verify.sh 14 passed and 0 failed with 14 front ports | [release-check-alpha15-2-2026-11-07.md](../measurements/release-check-alpha15-2-2026-11-07.md) |
| [04-soak-2h-ac1d51d1.png](measurements/release-check-alpha15-2-2026-11-07/04-soak-2h-ac1d51d1.png) | Two hours on ac1d51d1: the passes on the three paths, and each appliance's driver counters and kernel memory at its first and last look | [release-check-alpha15-2-2026-11-07.md](../measurements/release-check-alpha15-2-2026-11-07.md) |
| [05-three-take-the-release.png](measurements/release-check-alpha15-2-2026-11-07/05-three-take-the-release.png) | The three appliances taking v0.1.0-alpha.15.2 from the releases channel: the release's commit, its signature checked with the release key, the archive's size and SHA-256 the signed ones, and verify.sh after it | [release-check-alpha15-2-2026-11-07.md](../measurements/release-check-alpha15-2-2026-11-07.md) |

### measurements/reload-136-2026-10-20/ (2)

The page: [reload-136-2026-10-20.md](../measurements/reload-136-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-the-interfaces-come-back.png](measurements/reload-136-2026-10-20/01-the-interfaces-come-back.png) | A reload of npuep.ko on the XGS 136: the script's own log, then the bridge with its 10 members and address, every interface's address and the management link back | [reload-136-2026-10-20.md](../measurements/reload-136-2026-10-20.md) |
| [02-the-transform-put-back.png](measurements/reload-136-2026-10-20/02-the-transform-put-back.png) | A reload with the tunnel's association on the engine: the panic before the fix, then three reloads with the fix that lived, and the associations freed after them | [reload-136-2026-10-20.md](../measurements/reload-136-2026-10-20.md) |

### measurements/remake-wait-136-2026-10-27/ (3)

The page: [remake-wait-136-2026-10-27.md](../measurements/remake-wait-136-2026-10-27.md).

| image | what it shows | used on |
|---|---|---|
| [01-136-far-side-sends-first-wait-in-turn.png](measurements/remake-wait-136-2026-10-27/01-136-far-side-sends-first-wait-in-turn.png) | Sixteen runs, flow.remake_wait_ms 1000 and 250 in turn: 8,593 to 560,802 frames to the host at 1000, 17,745 to 413,497 at 250, 915 to 947 Mbit/s | [remake-wait-136-2026-10-27.md](../measurements/remake-wait-136-2026-10-27.md) |
| [02-136-far-side-sends-first-wait-in-turn.png](measurements/remake-wait-136-2026-10-27/02-136-far-side-sends-first-wait-in-turn.png) | Sixteen more, the same: 140,012 to 576,307 frames to the host at 1000, 309 to 566,417 at 250, 905 to 948 Mbit/s | [remake-wait-136-2026-10-27.md](../measurements/remake-wait-136-2026-10-27.md) |
| [03-136-first-wait-250-the-counters.png](measurements/remake-wait-136-2026-10-27/03-136-first-wait-250-the-counters.png) | Two runs at 250 ms with every counter: the first 201,087 frames to the host - 106,861 given back, 94,106 for a connection not yet active - revived 5 times; the second 78,553, of which 78,320 not yet active and 158 given back, revived never | [remake-wait-136-2026-10-27.md](../measurements/remake-wait-136-2026-10-27.md) |

### measurements/revive-after-136-2026-10-27/ (2)

The page: [revive-after-136-2026-10-27.md](../measurements/revive-after-136-2026-10-27.md).

| image | what it shows | used on |
|---|---|---|
| [01-136-far-side-sends-revive-after-in-turn.png](measurements/revive-after-136-2026-10-27/01-136-far-side-sends-revive-after-in-turn.png) | Sixteen runs, flow.revive_after 0 and 1 in turn, the PC on the XGS 136's F1: 246 to 551,446 frames to the host either way, 904 to 949 Mbit/s, kicks kept 0 in every run | [revive-after-136-2026-10-27.md](../measurements/revive-after-136-2026-10-27.md) |
| [02-136-far-side-sends-revive-after-in-turn.png](measurements/revive-after-136-2026-10-27/02-136-far-side-sends-revive-after-in-turn.png) | Sixteen more, the same: 3,921 to 528,923 frames to the host either way, kicks kept 0 in every run | [revive-after-136-2026-10-27.md](../measurements/revive-after-136-2026-10-27.md) |

### measurements/revive-hold-136-2026-10-24/ (2)

The page: [revive-hold-136-2026-10-24.md](../measurements/revive-hold-136-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-136-far-side-sends-hold-in-turn.png](measurements/revive-hold-136-2026-10-24/01-136-far-side-sends-hold-in-turn.png) | Twelve runs, flow.revive_hold 0 and 1 in turn: with 1, four of six runs nearly all through the host and taken out at a streak; with 0, none | [revive-hold-136-2026-10-24.md](../measurements/revive-hold-136-2026-10-24.md) |
| [02-136-pc-sends-hold-off.png](measurements/revive-hold-136-2026-10-24/02-136-pc-sends-hold-off.png) | The PC's own way with flow.revive_hold 0: in hardware, as before | [revive-hold-136-2026-10-24.md](../measurements/revive-hold-136-2026-10-24.md) |

### measurements/route-to-2026-11-17/ (2)

The page: [route-to-2026-11-17.md](../measurements/route-to-2026-11-17.md).

| image | what it shows | used on |
|---|---|---|
| [01-route-to.png](measurements/route-to-2026-11-17/01-route-to.png) | route-to: by Port8 with the rule, by Port6 without it, in hardware each time | [route-to-2026-11-17.md](../measurements/route-to-2026-11-17.md) |
| [02-reply-to.png](measurements/route-to-2026-11-17/02-reply-to.png) | reply-to: the replies by Port8 with the rule, by Port6 without it, in hardware each time | [route-to-2026-11-17.md](../measurements/route-to-2026-11-17.md) |

### measurements/rpc-bounds-2026-10-19/ (1)

The page: [rpc-bounds-2026-10-19.md](../measurements/rpc-bounds-2026-10-19.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs3300-the-posted-bound.png](measurements/rpc-bounds-2026-10-19/01-xgs3300-the-posted-bound.png) | The posted commands with flow_len 0, 600 and 5000: posted, sent on the low ring, refused | [rpc-bounds-2026-10-19.md](../measurements/rpc-bounds-2026-10-19.md) |

### measurements/rstp-2026-11-02/ (2)

The page: [rstp-2026-11-02.md](../measurements/rstp-2026-11-02.md).

| image | what it shows | used on |
|---|---|---|
| [01-rstp-across-the-front-ports.png](measurements/rstp-2026-11-02/01-rstp-across-the-front-ports.png) | Spanning tree across the front ports, 19:47:55 UTC: three links, each with a one-member RSTP bridge at both ends - after 12 s one end of each sees the other as root, its port root forwarding, the root's port designated forwarding; then F1 and F2 of the first XGS 3300 and A4 and A2 of the second in one bridge each, a loop - within 3 s the second's A2 alternate discarding, and over 10 s five packets out of each of the first's two ports and none in; the links answering afterwards | [rstp-2026-11-02.md](../measurements/rstp-2026-11-02.md) |
| [02-rstp-each-end-the-root-once.png](measurements/rstp-2026-11-02/02-rstp-each-end-the-root-once.png) | Each end the root once, 20:08:33 UTC: the three links with default priorities, then with the second XGS 3300's bridges at priority 4096 - each end seeing the other as root in turn, no member flagged EDGE; the loop with the first XGS 3300 the root, the second's A2 alternate discarding, and with the second the root, the first's F2 alternate discarding; the root's ports quiet, the links answering afterwards | [rstp-2026-11-02.md](../measurements/rstp-2026-11-02.md) |

### measurements/rx-msix-136-2026-10-20/ (3)

The page: [rx-msix-136-2026-10-20.md](../measurements/rx-msix-136-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-doorbells-and-the-poll.png](measurements/rx-msix-136-2026-10-20/01-doorbells-and-the-poll.png) | The XGS 136's receive on the coprocessor's doorbells against the poll alone: with the doorbells the rate and the ping hold at 10 and 100 ms; without them they fall at 10 ms | [rx-msix-136-2026-10-20.md](../measurements/rx-msix-136-2026-10-20.md) |
| [02-an-hour-on-the-doorbells.png](measurements/rx-msix-136-2026-10-20/02-an-hour-on-the-doorbells.png) | An hour of TLS through the XGS 136 with its receive on the coprocessor's doorbells: 393 passes of 1 GiB, none failed or differed, 932 Mbit/s on average | [rx-msix-136-2026-10-20.md](../measurements/rx-msix-136-2026-10-20.md) |
| [03-the-defaults.png](measurements/rx-msix-136-2026-10-20/03-the-defaults.png) | Fifteen minutes of TLS through the XGS 136 on the driver's new defaults: the doorbells on and the poll at 1 ms, no pass failed or differed | [rx-msix-136-2026-10-20.md](../measurements/rx-msix-136-2026-10-20.md) |

### measurements/sa-counts-2026-10-25/ (3)

The page: [sa-counts-2026-10-25.md](../measurements/sa-counts-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-sfos22-before-from-sa-get-stats.png](measurements/sa-counts-2026-10-25/01-sfos22-before-from-sa-get-stats.png) | The second XGS 3300 on main's octep.ko 6cde3fde: a stream from the PC through the tunnel, 758 MBytes; the kernel's outbound count 794,211,781 bytes 88,806 packets; by flows since install 798,999,634 bytes 89,394 packets, pushed 10 times, SA_GET_STATS asked 22 times | [sa-counts-2026-10-25.md](../measurements/sa-counts-2026-10-25.md) |
| [02-sfos22-from-the-statistics-messages.png](measurements/sa-counts-2026-10-25/02-sfos22-from-the-statistics-messages.png) | The second XGS 3300 on octep.ko 80925b28: a stream of 9.17 GBytes at 9.82 Gbit/s; by flows since install 9,890,905,575 bytes 1,106,887 packets, the kernel's outbound count 9,892,943,604 bytes 1,136,460 packets, pushed 9 times, SA_GET_STATS asked 0 times | [sa-counts-2026-10-25.md](../measurements/sa-counts-2026-10-25.md) |
| [03-sfos23-the-tunnel-it-ends-and-its-messages.png](measurements/sa-counts-2026-10-25/03-sfos23-the-tunnel-it-ends-and-its-messages.png) | The first XGS 3300 on octep.ko 80925b28, vendor version 23: a stream from the PC, 7.99 GBytes, decrypted and counted by its host (in 9,423,935,398 bytes); a stream back, 1.36 GBytes, and the kernel's outbound count still 0 bytes 0 packets; then a flow test through it: dp.hw_counted 163 before, 325 after | [sa-counts-2026-10-25.md](../measurements/sa-counts-2026-10-25.md) |

### measurements/sa23-2026-10-25/ (2)

The page: [sa23-2026-10-25.md](../measurements/sa23-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-before.png](measurements/sa23-2026-10-25/01-before.png) | Before: the first XGS 3300 over vendor version 23, octep.ko fdc4e281 - no association mirrored; the coprocessor refused the inbound and the outbound association, rc 0x0001; 40 pings through the tunnel answered, the kernel's ESP counts rising, the engine's not | [sa23-2026-10-25.md](../measurements/sa23-2026-10-25.md) |
| [02-after.png](measurements/sa23-2026-10-25/02-after.png) | After: octep.ko 4c844f00 - the inbound association at coprocessor index 1 and the outbound at index 2, the outbound started a million numbers past the kernel's counter; 40 pings through the tunnel, decrypted and encrypted by the engine, 40 and 40, and none by the kernel | [sa23-2026-10-25.md](../measurements/sa23-2026-10-25.md) |

### measurements/settings-batch-2026-11-15/ (18)

The page: [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md).

| image | what it shows | used on |
|---|---|---|
| [01-a-rules-tag-on-the-xgs-3300.png](measurements/settings-batch-2026-11-15/01-a-rules-tag-on-the-xgs-3300.png) | The second XGS 3300: the tagged port 5211 not in hardware and refused 75 times, the untagged 5212 in, 5211 in with the setting empty, and two of three connections in hardware six seconds after the setting was cleared | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [02-a-rules-tag-on-the-xgs-136.png](measurements/settings-batch-2026-11-15/02-a-rules-tag-on-the-xgs-136.png) | The XGS 136: names the driver refuses and takes; the tagged port 5316 not in hardware and refused 76 times, the untagged 5317 in, 5316 in with the tag empty | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [03-router-advertisements.png](measurements/settings-batch-2026-11-15/03-router-advertisements.png) | The second XGS 3300: router advertisements guarded on Port4, one from a sender not listed blocked, one from a listed sender passed, a global address refused by the field | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [04-rekey-margin.png](measurements/settings-batch-2026-11-15/04-rekey-margin.png) | The second XGS 3300: rand_time 1800 written for both connections and their children, a child to rekey in 2357 s, and one at 3359 s once the setting was emptied | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [05-ipcomp-only-on-the-host.png](measurements/settings-batch-2026-11-15/05-ipcomp-only-on-the-host.png) | The second XGS 3300: IPComp on a chosen child not written while IPsec is in the coprocessor's engine, written with the engine off, strongSwan loading it without error | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [06-certificate-files.png](measurements/settings-batch-2026-11-15/06-certificate-files.png) | The second XGS 3300: fourteen test files through the converter, each read as its kind or refused with its reason | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [07-pppoe-probe-aliases.png](measurements/settings-batch-2026-11-15/07-pppoe-probe-aliases.png) | The second XGS 3300: the PPPoE reconnect's cron line, the TCP probe's alert at the third failure and its success, and the thirteen service aliases added | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [08-certificate-import-read.png](measurements/settings-batch-2026-11-15/08-certificate-import-read.png) | XGS: Certificate Import on the second XGS 3300, in a photograph of 15 November 2026: a PKCS#12 file read, a certificate with its key and its authority listed | [the-pages.md](../guide/the-pages.md), [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [09-certificate-import-added.png](measurements/settings-batch-2026-11-15/09-certificate-import-added.png) | XGS: Certificate Import: both added to System: Trust, the Import button off | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [10-in-system-trust.png](measurements/settings-batch-2026-11-15/10-in-system-trust.png) | System: Trust: Certificates: the imported certificate, its issuer the imported authority | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [11-settings-acceleration.png](measurements/settings-batch-2026-11-15/11-settings-acceleration.png) | XGS: Settings, the Acceleration tab with full help: Never offloaded and Never offloaded: a rule's tag, empty | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [12-settings-security.png](measurements/settings-batch-2026-11-15/12-settings-security.png) | XGS: Settings, the Security tab: router advertisements only from allowed senders, no interface chosen, the allowed senders empty, and the ready-made service aliases off | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [13-settings-ipsec.png](measurements/settings-batch-2026-11-15/13-settings-ipsec.png) | XGS: Settings, the IPsec tab: the random margin off rekey times empty and IPComp for no child | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [14-settings-acceleration-in-arabic.png](measurements/settings-batch-2026-11-15/14-settings-acceleration-in-arabic.png) | XGS: Settings in Arabic, the Acceleration tab with full help: a rule's tag | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [15-settings-security-in-arabic.png](measurements/settings-batch-2026-11-15/15-settings-security-in-arabic.png) | XGS: Settings in Arabic, the Security tab: router advertisements and the service aliases | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [16-settings-ipsec-in-arabic.png](measurements/settings-batch-2026-11-15/16-settings-ipsec-in-arabic.png) | XGS: Settings in Arabic, the IPsec tab: the rekey margin and IPComp | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [17-settings-hardware-in-arabic.png](measurements/settings-batch-2026-11-15/17-settings-hardware-in-arabic.png) | XGS: Settings in Arabic, the Hardware tab: the PPPoE reconnect, the gateway jitter alert and the TCP probe | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |
| [18-certificate-import-in-arabic.png](measurements/settings-batch-2026-11-15/18-certificate-import-in-arabic.png) | XGS: Certificate Import in Arabic: a PKCS#12 file read, a certificate with its key and its authority listed | [settings-batch-2026-11-15.md](../measurements/settings-batch-2026-11-15.md) |

### measurements/sfos-versions-2026-10-25/ (8)

The page: [sfos-versions-2026-10-25.md](../measurements/sfos-versions-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-136-sfos21.png](measurements/sfos-versions-2026-10-25/01-136-sfos21.png) | On the XGS 136, npuep.ko d949a608: the platform block at command 36, 228 bytes, version 9a31cacb7d1 - vendor version 21; all fourteen front ports confirmed; a ping across Port8 to the second XGS 3300 answered | [sfos-versions-2026-10-25.md](../measurements/sfos-versions-2026-10-25.md) |
| [02-136-counters.png](measurements/sfos-versions-2026-10-25/02-136-counters.png) | On the XGS 136: tools/npuep-fpcnt.sh picks the vendor version 21 list by itself and reads 176 counters; command 44 sent by hand answers as before | [sfos-versions-2026-10-25.md](../measurements/sfos-versions-2026-10-25.md) |
| [03-136-retry.png](measurements/sfos-versions-2026-10-25/03-136-retry.png) | On the XGS 136 with hw.npuep.rpc_dbell_drop=30: the empty configuration not acknowledged, the channel opened on attempt 3, 15 seconds after attach; vendor version 21 found, all fourteen ports confirmed | [sfos-versions-2026-10-25.md](../measurements/sfos-versions-2026-10-25.md) |
| [04-136-unknown.png](measurements/sfos-versions-2026-10-25/04-136-unknown.png) | On the XGS 136 with hw.npuep.rpc_platform_test=1: no platform block at commands 37 to 40, cmd_shift -1, sfos 0; the table written but not read back; a ping across Port8 to the second XGS 3300 still answered | [sfos-versions-2026-10-25.md](../measurements/sfos-versions-2026-10-25.md) |
| [05-3300-sfos22.png](measurements/sfos-versions-2026-10-25/05-3300-sfos22.png) | On the second XGS 3300, octep.ko 8564b25d: the platform block at command 36, 232 bytes, UNKNOWN_VERSION - vendor version 22; num_mflows 4,001,450 read from offset 224; tools/octep-fpcnt.sh read 182 counters by the vendor version 22 list | [sfos-versions-2026-10-25.md](../measurements/sfos-versions-2026-10-25.md) |
| [06-3300-old-sfos23.png](measurements/sfos-versions-2026-10-25/06-3300-old-sfos23.png) | On the first XGS 3300, octep.ko 62e2f6b3: the platform block at command 37, 232 bytes, UNKNOWN_VERSION - vendor version 23, every command from 36 on sent one higher; num_mflows 4,001,450; the high ring configured; tools/octep-fpcnt.sh read 184 counters by the vendor version 23 list | [sfos-versions-2026-10-25.md](../measurements/sfos-versions-2026-10-25.md) |
| [07-3300-old-sfos23-flow.png](measurements/sfos-versions-2026-10-25/07-3300-old-sfos23-flow.png) | On the first XGS 3300, vendor version 23, octep.ko 8564b25d: one stream, 1.03 Gbit/s; two flows made by themselves, both directions active, orig in oxp0 and reply in oxp1; 3,556,621 frames cut through by the coprocessor; both flows taken back when the connections closed | [sfos-versions-2026-10-25.md](../measurements/sfos-versions-2026-10-25.md) |
| [08-3300-old-sfos23-flow-four.png](measurements/sfos-versions-2026-10-25/08-3300-old-sfos23-flow-four.png) | The same with four streams: 2.20 Gbit/s; five flows ten seconds in, the four streams and iperf3's own connection; 7,567,414 frames cut through; every flow taken back | [sfos-versions-2026-10-25.md](../measurements/sfos-versions-2026-10-25.md) |

### measurements/shaper-3300-2026-10-20/ (2)

The page: [shaper-3300-2026-10-20.md](../measurements/shaper-3300-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-before.png](measurements/shaper-3300-2026-10-20/01-before.png) | Before: a 100 Mbit/s shaper, the stream in hardware at 8,816 Mbit/s | [shaper-3300-2026-10-20.md](../measurements/shaper-3300-2026-10-20.md) |
| [02-after.png](measurements/shaper-3300-2026-10-20/02-after.png) | After: the same shaper, the stream with the host at 99.5 Mbit/s | [shaper-3300-2026-10-20.md](../measurements/shaper-3300-2026-10-20.md) |

### measurements/signed-plugin-releases-2026-11-07/ (11)

The page: [signed-plugin-releases-2026-11-07.md](../measurements/signed-plugin-releases-2026-11-07.md).

| image | what it shows | used on |
|---|---|---|
| [01-eight-plugins-not-signed-yet-first-3300.png](measurements/signed-plugin-releases-2026-11-07/01-eight-plugins-not-signed-yet-first-3300.png) | First XGS 3300: eight plugins whose latest release on GitHub is not signed yet | [signed-plugin-releases-2026-11-07.md](../measurements/signed-plugin-releases-2026-11-07.md) |
| [02-eight-plugins-signed-with-another-key-not-offered-first-3300.png](measurements/signed-plugin-releases-2026-11-07/02-eight-plugins-signed-with-another-key-not-offered-first-3300.png) | Signed with a key the firewall does not hold: none of the eight offered | [signed-plugin-releases-2026-11-07.md](../measurements/signed-plugin-releases-2026-11-07.md) |
| [03-eight-archives-one-byte-changed-refused-first-3300.png](measurements/signed-plugin-releases-2026-11-07/03-eight-archives-one-byte-changed-refused-first-3300.png) | An archive one byte from the signed one: each update stopped, nothing installed | [signed-plugin-releases-2026-11-07.md](../measurements/signed-plugin-releases-2026-11-07.md) |
| [04-the-last-of-the-eight-refused-first-3300.png](measurements/signed-plugin-releases-2026-11-07/04-the-last-of-the-eight-refused-first-3300.png) | The last of the eight, and Update all offering them again | [signed-plugin-releases-2026-11-07.md](../measurements/signed-plugin-releases-2026-11-07.md) |
| [05-eight-signed-releases-installed-first-3300.png](measurements/signed-plugin-releases-2026-11-07/05-eight-signed-releases-installed-first-3300.png) | The eight installed as signed | [signed-plugin-releases-2026-11-07.md](../measurements/signed-plugin-releases-2026-11-07.md) |
| [06-arabic-and-rtl-archives-refused-first-3300.png](measurements/signed-plugin-releases-2026-11-07/06-arabic-and-rtl-archives-refused-first-3300.png) | opnsense-arabic and opnsense-rtl: an archive one byte from the signed one, both updates stopped | [signed-plugin-releases-2026-11-07.md](../measurements/signed-plugin-releases-2026-11-07.md) |
| [07-all-eleven-installed-as-signed-first-3300.png](measurements/signed-plugin-releases-2026-11-07/07-all-eleven-installed-as-signed-first-3300.png) | All eleven plugins installed as signed | [signed-plugin-releases-2026-11-07.md](../measurements/signed-plugin-releases-2026-11-07.md) |
| [08-a-plugin-not-here-not-signed-yet-first-3300.png](measurements/signed-plugin-releases-2026-11-07/08-a-plugin-not-here-not-signed-yet-first-3300.png) | A plugin that is not here, whose latest release is not signed: listed with the reason, Install not offered | [signed-plugin-releases-2026-11-07.md](../measurements/signed-plugin-releases-2026-11-07.md) |
| [09-a-plugin-not-here-installed-as-signed-first-3300.png](measurements/signed-plugin-releases-2026-11-07/09-a-plugin-not-here-installed-as-signed-first-3300.png) | The same plugin installed by Install from its signed archive | [signed-plugin-releases-2026-11-07.md](../measurements/signed-plugin-releases-2026-11-07.md) |
| [10-nine-releases-taken-by-the-three.png](measurements/signed-plugin-releases-2026-11-07/10-nine-releases-taken-by-the-three.png) | The three lab appliances taking the nine releases by Update all: each plugin at its release's commit | [signed-plugin-releases-2026-11-07.md](../measurements/signed-plugin-releases-2026-11-07.md) |
| [11-new-self-update-checks-the-release-key.png](measurements/signed-plugin-releases-2026-11-07/11-new-self-update-checks-the-release-key.png) | Each appliance's new self-update.py of three plugins, asked to check: the release installed, its signature verified with the release key, the one key it carries | [signed-plugin-releases-2026-11-07.md](../measurements/signed-plugin-releases-2026-11-07.md) |

### measurements/signed-releases-2026-11-07/ (5)

The page: [signed-releases-2026-11-07.md](../measurements/signed-releases-2026-11-07.md).

| image | what it shows | used on |
|---|---|---|
| [01-signed-with-another-key-not-offered-first-3300.png](measurements/signed-releases-2026-11-07/01-signed-with-another-key-not-offered-first-3300.png) | First XGS 3300: a release signed with a key the appliance does not hold, not offered | [signed-releases-2026-11-07.md](../measurements/signed-releases-2026-11-07.md) |
| [02-not-signed-yet-not-offered-first-3300.png](measurements/signed-releases-2026-11-07/02-not-signed-yet-not-offered-first-3300.png) | The newest release not signed yet: not offered | [signed-releases-2026-11-07.md](../measurements/signed-releases-2026-11-07.md) |
| [03-an-archive-one-byte-changed-refused-first-3300.png](measurements/signed-releases-2026-11-07/03-an-archive-one-byte-changed-refused-first-3300.png) | An archive one byte from the signed one: the update stopped, nothing installed | [signed-releases-2026-11-07.md](../measurements/signed-releases-2026-11-07.md) |
| [04-the-signed-release-offered-first-3300.png](measurements/signed-releases-2026-11-07/04-the-signed-release-offered-first-3300.png) | The signed release offered | [signed-releases-2026-11-07.md](../measurements/signed-releases-2026-11-07.md) |
| [05-the-signed-release-installed-its-log-first-3300.png](measurements/signed-releases-2026-11-07/05-the-signed-release-installed-its-log-first-3300.png) | Its update: signed with the key, the same commit on GitHub, the archive the signed one, then the installer | [signed-releases-2026-11-07.md](../measurements/signed-releases-2026-11-07.md) |

### measurements/soak-ipsec-136-2026-10-20/ (2)

The page: [soak-ipsec-136-2026-10-20.md](../measurements/soak-ipsec-136-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-an-hour-through-the-tunnel.png](measurements/soak-ipsec-136-2026-10-20/01-an-hour-through-the-tunnel.png) | An hour of TLS through the XGS 136's IPsec engine: 378 passes of 1 GiB, none failed and none changed, 895 Mbit/s on average | [soak-ipsec-136-2026-10-20.md](../measurements/soak-ipsec-136-2026-10-20.md) |
| [02-two-hours-through-the-tunnel.png](measurements/soak-ipsec-136-2026-10-20/02-two-hours-through-the-tunnel.png) | Two hours of TLS through the XGS 136's IPsec engine: 756 passes of 1 GiB, none failed and none changed, 899 Mbit/s on average | [soak-ipsec-136-2026-10-20.md](../measurements/soak-ipsec-136-2026-10-20.md) |

### measurements/status-light-2026-10-27/ (2)

The page: [status-light-2026-10-27.md](../measurements/status-light-2026-10-27.md).

| image | what it shows | used on |
|---|---|---|
| [01-136-lit-green-3300-refused.png](measurements/status-light-2026-10-27/01-136-lit-green-3300-refused.png) | The XGS 136, board 201, vendor version 21: the green blinking (0x29) and the red dark before; lit green; read back lit two seconds later. The first XGS 3300, board 202: no controller at 0x40 on that bus, nothing written | [status-light-2026-10-27.md](../measurements/status-light-2026-10-27.md) |
| [02-136-after-a-restart-the-hook-lit-it.png](measurements/status-light-2026-10-27/02-136-after-a-restart-the-hook-lit-it.png) | The XGS 136 restarted at 17:51:30 after its light was set blinking: the start hook xgs-statusled run 79 s into the boot, the light read lit green (0x01), the tool and the hook installed | [status-light-2026-10-27.md](../measurements/status-light-2026-10-27.md) |

### measurements/switch-136-2026-11-11/ (3)

The page: [switch-136-2026-11-11.md](../measurements/switch-136-2026-11-11.md).

| image | what it shows | used on |
|---|---|---|
| [01-mirror-port8-into-port7.png](measurements/switch-136-2026-11-11/01-mirror-port8-into-port7.png) | The mirror tool's read of the chip, no mirror set and three ports' reads not agreeing; then port 8 mirrored both ways into port 7 during a 100 Mbit/s stream: 99.8 Mbit/s received, 85,900 frames into the second XGS 3300's port 6, the registers written back, 130 link-change lines before and after | [switch-136-2026-11-11.md](../measurements/switch-136-2026-11-11.md) |
| [02-egress-limit-100.png](measurements/switch-136-2026-11-11/02-egress-limit-100.png) | Port 8's egress limited to 100 Mbit/s: 0x8005 written, the stream at 96.0 Mbit/s, 0x8000 written back, 130 link-change lines before and after | [switch-136-2026-11-11.md](../measurements/switch-136-2026-11-11.md) |
| [03-ports-7-and-8-switched.png](measurements/switch-136-2026-11-11/03-ports-7-and-8-switched.png) | Ports 7 and 8 switched to each other in the chip: 0 broadcast frames at the second XGS 3300's port 6 without the bridge, the 2 ARP requests with it; the maps and TCAM modes written back, 130 link-change lines before and after | [switch-136-2026-11-11.md](../measurements/switch-136-2026-11-11.md) |

### measurements/switch-3300-2026-11-10/ (4)

The page: [switch-3300-2026-11-10.md](../measurements/switch-3300-2026-11-10.md).

| image | what it shows | used on |
|---|---|---|
| [01-ports-6-and-8-switched-in-the-chip.png](measurements/switch-3300-2026-11-10/01-ports-6-and-8-switched-in-the-chip.png) | The second XGS 3300's switch, ports 6 and 8 read three times at each step: 0 ARP frames across as found, 3 with port 6's map 0x0101, port 8's 0x0041 and TCAM mode 0, 3 after Port6 lost its carrier, 0 after the put-back, and the 3300 answered on both links | [switch-3300-2026-11-10.md](../measurements/switch-3300-2026-11-10.md) |
| [02-mirror-port8-into-port6.png](measurements/switch-3300-2026-11-10/02-mirror-port8-into-port6.png) | Port8 mirrored in both directions into port 6 during a 100 Mbit/s stream: port 6 sent 0 frames before, 85,900 frames (67,762,767 bytes) with the mirror, 0 after; the stream at 99.8 to 99.9 Mbit/s throughout | [switch-3300-2026-11-10.md](../measurements/switch-3300-2026-11-10.md) |
| [03-egress-limit-steps.png](measurements/switch-3300-2026-11-10/03-egress-limit-steps.png) | Port 8's register 0x0a written 0x8000 plus N and read three times: 880 Mbit/s as found, 262 kbit/s at N = 1000, 784 kbit/s at 500, 4.71 Mbit/s at 100, 47.9 at 10, 480 at 1, and 934 with 0x8000 put back | [switch-3300-2026-11-10.md](../measurements/switch-3300-2026-11-10.md) |
| [04-network-agent-vlan-bridge-delete.png](measurements/switch-3300-2026-11-10/04-network-agent-vlan-bridge-delete.png) | The network agent's answers to VLAN_DELETE of VLAN 4094 and BRIDGE_DELETE of bridge 0: marker 0x14, status 1 (error), reply 8 bytes each; after both, Port8 and Port6 active and the 136 answering 2 of 2 | [switch-3300-2026-11-10.md](../measurements/switch-3300-2026-11-10.md) |

### measurements/switch-3300-2026-11-11/ (19)

The page: [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md).

| image | what it shows | used on |
|---|---|---|
| [01-bridge-as-found.png](measurements/switch-3300-2026-11-11/01-bridge-as-found.png) | The XGS 136 as two machines, its host on npup8 (10.99.68.x) and a jail on npup7 (10.99.68.x); the 3300's ports 6 and 8 as found, VLAN maps 0x0001 and TCAM mode 0x0001; the jail's pings to the host, 0 of 3 | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [02-bridge-on-tcp.png](measurements/switch-3300-2026-11-11/02-bridge-on-tcp.png) | Ports 6 and 8 switched to each other in the chip, maps 0x0101 and 0x0041 and TCAM mode 0: pings 3 of 3, four TCP streams 938 Mbit/s received; the chip sent 826,307 frames out of port 6 while the 3300's host took in 0 frames on oxp7 and oxp9, with no pf state and its CPUs 0 % busy | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [03-bridge-on-tcp-reverse.png](measurements/switch-3300-2026-11-11/03-bridge-on-tcp-reverse.png) | The same, jail to host: 817 Mbit/s received; the chip sent 791,555 frames out of port 6 and 793,928 out of port 8, the 3300's host 0 frames on oxp7 and oxp9, no pf state, its CPUs 4 % busy | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [04-bridge-off-put-back.png](measurements/switch-3300-2026-11-11/04-bridge-off-put-back.png) | The switching off: maps and TCAM mode back to 0x0001, pings 0 of 3; the 136 put back, its config.xml as before, and the 3300 reaching it on Port6 and Port8, 2 of 2 | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [05-vtu-census-before.png](measurements/switch-3300-2026-11-11/05-vtu-census-before.png) | Before the VLAN runs, read only: ports 6 and 8 with control 0x007f, map 0x0001, control-2 0x2480 and TCAM mode 0x0001; every port on FID 0; no VTU or STU entry | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [06-vtu-vlan300-tcp.png](measurements/switch-3300-2026-11-11/06-vtu-vlan300-tcp.png) | Four TCP streams over VLAN 300, switched by the chip's VLAN table with TCAM mode 0: 934 Mbit/s received; the chip sent 823,115 frames out of port 6 while the 3300's host took in 0 frames on oxp7 and oxp9, with no pf state and its CPUs 0 % busy | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [07-vtu-put-back-first-part.png](measurements/switch-3300-2026-11-11/07-vtu-put-back-first-part.png) | Put back, first part: TCAM mode 0x0001 on ports 6 and 8; VID 300 deleted, FID 300's learned addresses flushed, the ATU FID register back to 0x0000 and the STU entry purged | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [08-vtu-teardown-census-after.png](measurements/switch-3300-2026-11-11/08-vtu-teardown-census-after.png) | After: the 136 without its jail and VLANs, its config.xml as before, nothing kept on the 3300; ports 6 and 8, every port's FID, the VTU and the STU read as before | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [09-tcam-census.png](measurements/switch-3300-2026-11-11/09-tcam-census.png) | The 3300's switch tables, read only: no VTU entry; TCAM entries 0, 1, 2, 4, 5 and 6; 254 of 256 entries in use, 3 and 255 free | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [10-tcam-broadcast-before-load.png](measurements/switch-3300-2026-11-11/10-tcam-broadcast-before-load.png) | 100 frames of EtherType 0x88b5 out of the 136's npup7 into Port6: 501 lines at the 3300's host before the rule, pings 3 of 3; then the rule loaded in entry 3 and read back | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [11-tcam-broadcast-with-flush-after.png](measurements/switch-3300-2026-11-11/11-tcam-broadcast-with-flush-after.png) | With the rule in entry 3, the same frames: still 501 lines; entry 3 flushed and read back free; 501 lines after | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [12-tcam-unicast-before-load.png](measurements/switch-3300-2026-11-11/12-tcam-unicast-before-load.png) | The frames addressed to oxp7's own address: 501 lines before the rule, pings 3 of 3; the rule loaded in entry 3 | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [13-tcam-unicast-with-flush-after.png](measurements/switch-3300-2026-11-11/13-tcam-unicast-with-flush-after.png) | Addressed to oxp7, with the rule in entry 3: 1 line, pings over Port6 3 of 3; entry 3 flushed and free; 501 lines after | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [14-mirror-none-then-both.png](measurements/switch-3300-2026-11-11/14-mirror-none-then-both.png) | Port8 into Port6 during a 100 Mbit/s stream: no mirror, port 6 sent 0 frames; both directions, port 8 took in 43,039 and sent 43,043 and port 6 sent 86,082 frames, the registers back to 0x041f, 0x2480 and 0x301f after | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [15-mirror-ingress-then-egress.png](measurements/switch-3300-2026-11-11/15-mirror-ingress-then-egress.png) | Ingress only: port 8 took in 42,948 frames and port 6 sent 42,948; egress only: port 8 sent 42,952 and port 6 sent 42,952 | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [16-egress-limit-by-mbits.png](measurements/switch-3300-2026-11-11/16-egress-limit-by-mbits.png) | The egress limit asked in Mbit/s: 300 gave 240, 200 gave 160, 100 gave 96.2, 50 gave 48.0, 10 gave 9.95 and 1 gave 784 kbit/s, with 0x8000 read back after each | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [17-egress-limit-top-bits.png](measurements/switch-3300-2026-11-11/17-egress-limit-top-bits.png) | N = 10 under the four values of the register's top two bits, 0x000a, 0x400a, 0x800a and 0xc00a: 931, 47.4, 47.9 and 48.6 Mbit/s | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [18-egress-limit-top-bits-00.png](measurements/switch-3300-2026-11-11/18-egress-limit-top-bits-00.png) | The top bits at 00: 0x0064 (N = 100) 939 Mbit/s, 0x03e8 (1000) 726, 0x0fa0 (4000) 183 | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |
| [19-egress-limit-top-bits-00-more.png](measurements/switch-3300-2026-11-11/19-egress-limit-top-bits-00-more.png) | The top bits at 00: 0x0320 (N = 800) 847 Mbit/s, 0x07d0 (2000) 364; then 0x8000 left on port 8 | [switch-3300-2026-11-11.md](../measurements/switch-3300-2026-11-11.md) |

### measurements/switch-bus-2026-12-29/ (6)

The page: [switch-bus-2026-12-29.md](../measurements/switch-bus-2026-12-29.md).

| image | what it shows | used on |
|---|---|---|
| [136.png](measurements/switch-bus-2026-12-29/136.png) | The XGS 136: in six rounds of 3,000 reads each the tool as it was read 1,403 of 18,000 values wrong and the tool as it is now none; eight lines about a link came meanwhile with the first and none with the second | [switch-bus-2026-12-29.md](../measurements/switch-bus-2026-12-29.md) |
| [3300.png](measurements/switch-bus-2026-12-29/3300.png) | The XGS 3300: 9 of 18,000 values wrong with the tool as it was, none with the tool as it is now; and after 120 runs killed outright while they had a turn, each next run read right, 1.3 seconds later at the most | [switch-bus-2026-12-29.md](../measurements/switch-bus-2026-12-29.md) |
| [console.png](measurements/switch-bus-2026-12-29/console.png) | The XGS 3300 with a root shell left open on the coprocessor's console, eight rounds: after a command was ended at its limit the next caller was not answered with the script of 0.2.0-alpha.5, the watch's second ask freed the console each time in nine or ten seconds, and with the script as it is now the next caller was answered in three or four seconds each time | [switch-bus-2026-12-29.md](../measurements/switch-bus-2026-12-29.md) |
| [left-136.png](measurements/switch-bus-2026-12-29/left-136.png) | The XGS 136, three rounds: a turn for an access and the PHYs' turn stay taken, are free again after 72, 52 and 51 seconds, and the project's log says what was given back | [switch-bus-2026-12-29.md](../measurements/switch-bus-2026-12-29.md) |
| [left-3300.png](measurements/switch-bus-2026-12-29/left-3300.png) | The XGS 3300, three rounds: all turns are free again after 30, 68 and 27 seconds, and the project's log says what was given back | [switch-bus-2026-12-29.md](../measurements/switch-bus-2026-12-29.md) |
| [turns.png](measurements/switch-bus-2026-12-29/turns.png) | Eleven minutes on each appliance: on the XGS 136 62,715 turns for an access, the longest 49.5 ms, on the XGS 3300 219, the longest 20.1 ms; the reading program itself was away for 25.1 and 39.7 ms at the most | [switch-bus-2026-12-29.md](../measurements/switch-bus-2026-12-29.md) |

### measurements/switch-frame-limit-2026-10-24/ (3)

The page: [switch-frame-limit-2026-10-24.md](../measurements/switch-frame-limit-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-136-boot-frame-limit-by-the-agent.png](measurements/switch-frame-limit-2026-10-24/01-136-boot-frame-limit-by-the-agent.png) | A clean boot: the agent sets the frame limit from each port's MTU, carrier changes only while the links came up, 8,000 bytes across Port8 | [switch-frame-limit-2026-10-24.md](../measurements/switch-frame-limit-2026-10-24.md) |
| [02-136-the-old-hooks-reads-alone.png](measurements/switch-frame-limit-2026-10-24/02-136-the-old-hooks-reads-alone.png) | The old hook's reads alone: 300 reads, Port7 reported down for two seconds while its far end stayed up | [switch-frame-limit-2026-10-24.md](../measurements/switch-frame-limit-2026-10-24.md) |
| [03-136-a-read-and-a-port-taken-down.png](measurements/switch-frame-limit-2026-10-24/03-136-a-read-and-a-port-taken-down.png) | The boot before: a read of the switch at second 130, Port7 reported down at second 131 | [switch-frame-limit-2026-10-24.md](../measurements/switch-frame-limit-2026-10-24.md) |

### measurements/switch-readers-2026-12-29/ (1)

The page: [switch-readers-2026-12-29.md](../measurements/switch-readers-2026-12-29.md).

| image | what it shows | used on |
|---|---|---|
| [3300.png](measurements/switch-readers-2026-12-29/3300.png) | The XGS 3300: with the tool as it was, 8 of 18 answers to three readings at once said that the switch had changed, and five of six Applies with a reading beside them were refused and put back; with the tool as it is now, no answer said so and all six were set | [switch-readers-2026-12-29.md](../measurements/switch-readers-2026-12-29.md) |

### measurements/tacacs-2026-11-15/ (2)

The page: [tacacs-2026-11-15.md](../measurements/tacacs-2026-11-15.md).

| image | what it shows | used on |
|---|---|---|
| [01-the-tool.png](measurements/tacacs-2026-11-15/01-the-tool.png) | The second XGS 3300: xgs-tacauth against the lab TACACS+ server - PASS with the right password and FAIL with a wrong one for PAP, ASCII and CHAP, FAIL for an unknown user, ERROR for a wrong secret, a stopped server and an IPv6 address, no temporary folder left | [tacacs-2026-11-15.md](../measurements/tacacs-2026-11-15.md) |
| [02-through-opnsense.png](measurements/tacacs-2026-11-15/02-through-opnsense.png) | The second XGS 3300: the TACACS+ type in OPNsense's list of server types with its five fields, and authenticate() accepting the right password and refusing a wrong one with each method, and refusing when the server is stopped | [tacacs-2026-11-15.md](../measurements/tacacs-2026-11-15.md) |

### measurements/takeout-counts-2026-11-18/ (16)

The page: [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md).

| image | what it shows | used on |
|---|---|---|
| [136-b3-after.png](measurements/takeout-counts-2026-11-18/136-b3-after.png) | After: a stream handed back at its third second, the XGS 136 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [136-b3-before.png](measurements/takeout-counts-2026-11-18/136-b3-before.png) | Before: a stream handed back at its third second, the XGS 136 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [136-build.png](measurements/takeout-counts-2026-11-18/136-build.png) | npuep.ko built on the XGS 136 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [136-down.png](measurements/takeout-counts-2026-11-18/136-down.png) | The kept module put back on the XGS 136 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [136-up.png](measurements/takeout-counts-2026-11-18/136-up.png) | The fixed module on the XGS 136 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [3300-a1-control.png](measurements/takeout-counts-2026-11-18/3300-a1-control.png) | The control: the same stream never handed back, the XGS 3300 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [3300-a4check-after.png](measurements/takeout-counts-2026-11-18/3300-a4check-after.png) | After: 20 short connections, the XGS 3300 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [3300-a4check-before.png](measurements/takeout-counts-2026-11-18/3300-a4check-before.png) | Before: 20 short connections, the XGS 3300 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [3300-a5i-after.png](measurements/takeout-counts-2026-11-18/3300-a5i-after.png) | After: a stream handed back at its third second, the XGS 3300 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [3300-a5i-before.png](measurements/takeout-counts-2026-11-18/3300-a5i-before.png) | Before: a stream handed back at its third second, the XGS 3300 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [3300-build.png](measurements/takeout-counts-2026-11-18/3300-build.png) | octep.ko built on the XGS 3300 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [3300-down.png](measurements/takeout-counts-2026-11-18/3300-down.png) | The kept module put back on the XGS 3300 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [3300-reclaim-answer.png](measurements/takeout-counts-2026-11-18/3300-reclaim-answer.png) | The reclaim's answer read as counters, the XGS 3300 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [3300-rest.png](measurements/takeout-counts-2026-11-18/3300-rest.png) | What pf counts for connections in hardware on the XGS 3300: with conn_rest 0 two of three reloads of the rules leave every connection short, and small connections are counted at up to 461 per cent; with 3 every count is right | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [3300-status.png](measurements/takeout-counts-2026-11-18/3300-status.png) | The take-out's counters after the runs, the XGS 3300 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |
| [3300-up.png](measurements/takeout-counts-2026-11-18/3300-up.png) | The fixed module on the XGS 3300 | [takeout-counts-2026-11-18.md](../measurements/takeout-counts-2026-11-18.md) |

### measurements/tcp-window-2026-10-22/ (21)

The page: [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-segments-outside-the-window-check-on.png](measurements/tcp-window-2026-10-22/01-3300-segments-outside-the-window-check-on.png) | XGS 3300, octep.ko 7cd98513, the check on: five segments 64 MiB ahead and five 2 GiB ahead each counted FROM_WIRE_DROP_TCP_SEQ_CHK_INVALID +5 and TX_DROP +5; the RST handed to the host, TCP_FIN_SYN_RST +1, and the connection given back | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [02-3300-segments-outside-the-window-check-off.png](measurements/tcp-window-2026-10-22/02-3300-segments-outside-the-window-check-off.png) | XGS 3300, the check off (tcp_window 0, as before the fix): none of the eleven dropped | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [03-3300-take-back-upload.png](measurements/tcp-window-2026-10-22/03-3300-take-back-upload.png) | XGS 3300, the PC uploading: the stream's connection handed back at second 8; pf's two states for it lose their sloppy mark and take the fast path's numbers, and ten seconds later have moved on, state-mismatch +0; 1.76 Gbit/s | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [04-3300-take-back-download.png](measurements/tcp-window-2026-10-22/04-3300-take-back-download.png) | XGS 3300, the PC downloading: the connection had been given back and revived unchecked before second 8 (TCP_MAX_RETRANS), so pf's states stay sloppy; state-mismatch +0 | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [05-3300-take-back-both-ways.png](measurements/tcp-window-2026-10-22/05-3300-take-back-both-ways.png) | XGS 3300, both ways at once: handed back, two pf states took the fast path's numbers, state-mismatch +0; 7.28 and 6.24 Gbit/s | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [06-136-segments-outside-the-window-check-on.png](measurements/tcp-window-2026-10-22/06-136-segments-outside-the-window-check-on.png) | XGS 136, npuep.ko 0806653b, the check on: 5 and 5 dropped, FROM_WIRE_DROP_TCP_SEQ_CHK_INVALID +5 each time; the RST handed to the host; 938 Mbit/s | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [07-136-segments-outside-the-window-check-off.png](measurements/tcp-window-2026-10-22/07-136-segments-outside-the-window-check-off.png) | XGS 136, the check off: none dropped, 934 Mbit/s | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [08-136-take-back-upload.png](measurements/tcp-window-2026-10-22/08-136-take-back-upload.png) | XGS 136, the PC uploading: handed back, two pf states took the fast path's numbers, the sloppy mark gone, state-mismatch +0 over ten seconds with the host; 929 Mbit/s | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [09-136-take-back-download.png](measurements/tcp-window-2026-10-22/09-136-take-back-download.png) | XGS 136, the PC downloading: handed back, two states took the numbers, state-mismatch +0; 937 Mbit/s | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [10-136-take-back-both-ways.png](measurements/tcp-window-2026-10-22/10-136-take-back-both-ways.png) | XGS 136, both ways: handed back, two states took the numbers, state-mismatch +0 | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [11-3300-four-streams-down-check-on.png](measurements/tcp-window-2026-10-22/11-3300-four-streams-down-check-on.png) | XGS 3300, four streams down, the check on: 9.91 Gbit/s, no segment dropped by the check | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [12-3300-four-streams-down-check-off.png](measurements/tcp-window-2026-10-22/12-3300-four-streams-down-check-off.png) | XGS 3300, four streams down, the check off: 9.78 Gbit/s | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [13-136-four-streams-down-check-on.png](measurements/tcp-window-2026-10-22/13-136-four-streams-down-check-on.png) | XGS 136, four streams down, the check on: 941 Mbit/s, no segment dropped by the check | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [14-136-four-streams-down-check-off.png](measurements/tcp-window-2026-10-22/14-136-four-streams-down-check-off.png) | XGS 136, four streams down, the check off: 933 Mbit/s | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [15-3300-four-streams-down-revival-from-segments.png](measurements/tcp-window-2026-10-22/15-3300-four-streams-down-revival-from-segments.png) | XGS 3300, tcp_revive 2, four streams down: 9.79 Gbit/s, 100 windows made from segments, and 11 ordinary segments dropped by the check | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [16-3300-segments-outside-the-window-revival-from-segments.png](measurements/tcp-window-2026-10-22/16-3300-segments-outside-the-window-revival-from-segments.png) | XGS 3300, tcp_revive 2, segments outside the window: 5 and 5 dropped - in a run in which the connection was not given back before them | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [17-136-four-streams-down-revival-from-segments.png](measurements/tcp-window-2026-10-22/17-136-four-streams-down-revival-from-segments.png) | XGS 136, tcp_revive 2, four streams down: 949 Mbit/s, four connections made with a window from segments, none dropped | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [18-3300-take-back-upload-at-second-3.png](measurements/tcp-window-2026-10-22/18-3300-take-back-upload-at-second-3.png) | XGS 3300, uploading, the take-back at second 3: the connection had been revived unchecked already, left sloppy, state-mismatch +0 | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [19-3300-take-back-download-at-second-3.png](measurements/tcp-window-2026-10-22/19-3300-take-back-download-at-second-3.png) | XGS 3300, downloading, at second 3: given back already, left sloppy, state-mismatch +0 | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [20-3300-take-back-both-ways-at-second-3.png](measurements/tcp-window-2026-10-22/20-3300-take-back-both-ways-at-second-3.png) | XGS 3300, both ways, at second 3: handed back, two pf states took the numbers, state-mismatch +0 | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |
| [21-3300-a-connection-through-the-tunnel.png](measurements/tcp-window-2026-10-22/21-3300-a-connection-through-the-tunnel.png) | XGS 3300, a connection through the lab tunnel with ipsec.flows 1: made unchecked - tcp_unchecked +2, the stream's and iperf3's own - and encrypted on the coprocessor, 1,719,926 frames, 8.15 Gbit/s | [tcp-window-2026-10-22.md](../measurements/tcp-window-2026-10-22.md) |

### measurements/tcp-window-v6-nat-2026-10-27/ (8)

The page: [tcp-window-v6-nat-2026-10-27.md](../measurements/tcp-window-v6-nat-2026-10-27.md).

| image | what it shows | used on |
|---|---|---|
| [01-second-3300-ipv6-check-on.png](measurements/tcp-window-v6-nat-2026-10-27/01-second-3300-ipv6-check-on.png) | IPv6, the check on: five segments 64 MiB ahead and five 2 GiB ahead each counted FROM_WIRE_DROP_TCP_SEQ_CHK_INVALID +5 and TX_DROP +5; the RST handed to the host, TCP_FIN_SYN_RST +1, and the connection given back | [tcp-window-v6-nat-2026-10-27.md](../measurements/tcp-window-v6-nat-2026-10-27.md) |
| [02-second-3300-ipv6-check-off.png](measurements/tcp-window-v6-nat-2026-10-27/02-second-3300-ipv6-check-off.png) | IPv6, the check off: none of the eleven dropped; the RST handed to the host | [tcp-window-v6-nat-2026-10-27.md](../measurements/tcp-window-v6-nat-2026-10-27.md) |
| [03-second-3300-nat-check-on.png](measurements/tcp-window-v6-nat-2026-10-27/03-second-3300-nat-check-on.png) | Translated, the check on: 5 and 5 dropped, FROM_WIRE_DROP_TCP_SEQ_CHK_INVALID +5 each time; the RST handed to the host, and pf's state-mismatch count up by one; 9.01 Gbit/s | [tcp-window-v6-nat-2026-10-27.md](../measurements/tcp-window-v6-nat-2026-10-27.md) |
| [04-second-3300-nat-check-off.png](measurements/tcp-window-v6-nat-2026-10-27/04-second-3300-nat-check-off.png) | Translated, the check off: none dropped; the RST handed to the host; 8.54 Gbit/s | [tcp-window-v6-nat-2026-10-27.md](../measurements/tcp-window-v6-nat-2026-10-27.md) |
| [05-136-ipv6-check-on.png](measurements/tcp-window-v6-nat-2026-10-27/05-136-ipv6-check-on.png) | The XGS 136, IPv6, the check on: five segments 64 MiB ahead and five 2 GiB ahead each counted FROM_WIRE_DROP_TCP_SEQ_CHK_INVALID +5; the RST handed to the host, TCP_FIN_SYN_RST +1, CONN_RECLAIM_PENDING +377; pf state-mismatch 0 to 1; 300 Mbit/s for 24 s | [tcp-window-v6-nat-2026-10-27.md](../measurements/tcp-window-v6-nat-2026-10-27.md) |
| [06-136-ipv6-check-off.png](measurements/tcp-window-v6-nat-2026-10-27/06-136-ipv6-check-off.png) | The XGS 136, IPv6, the check off: none dropped; the RST handed to the host; pf state-mismatch unchanged | [tcp-window-v6-nat-2026-10-27.md](../measurements/tcp-window-v6-nat-2026-10-27.md) |
| [07-136-nat-check-on.png](measurements/tcp-window-v6-nat-2026-10-27/07-136-nat-check-on.png) | The XGS 136, translated, the check on: 5 and 5 dropped; the RST handed to the host, CONN_RECLAIM_PENDING +1,049; pf state-mismatch 1 to 2; the translation gone after | [tcp-window-v6-nat-2026-10-27.md](../measurements/tcp-window-v6-nat-2026-10-27.md) |
| [08-136-nat-check-off.png](measurements/tcp-window-v6-nat-2026-10-27/08-136-nat-check-off.png) | The XGS 136, translated, the check off: none dropped; the RST handed to the host; pf state-mismatch unchanged; 844 Mbit/s | [tcp-window-v6-nat-2026-10-27.md](../measurements/tcp-window-v6-nat-2026-10-27.md) |

### measurements/tunflows-136-2026-10-20/ (6)

The page: [tunflows-136-2026-10-20.md](../measurements/tunflows-136-2026-10-20.md).

| image | what it shows | used on |
|---|---|---|
| [01-through-the-host.png](measurements/tunflows-136-2026-10-20/01-through-the-host.png) | Through the host: some 333,000 frames handed to the engine every look, the CPUs 23 % busy | [tunflows-136-2026-10-20.md](../measurements/tunflows-136-2026-10-20.md) |
| [02-in-hardware.png](measurements/tunflows-136-2026-10-20/02-in-hardware.png) | In hardware: no frame through the host, the CPUs 11 % busy, the rekey taking the connections out and making them again | [tunflows-136-2026-10-20.md](../measurements/tunflows-136-2026-10-20.md) |
| [03-nothing-in-the-clear.png](measurements/tunflows-136-2026-10-20/03-nothing-in-the-clear.png) | The same, with what reached the 3300 in the clear counted: none | [tunflows-136-2026-10-20.md](../measurements/tunflows-136-2026-10-20.md) |
| [04-set-in-xgs-settings.png](measurements/tunflows-136-2026-10-20/04-set-in-xgs-settings.png) | The build that ships, the setting made in XGS: Settings and taken at boot: the same | [tunflows-136-2026-10-20.md](../measurements/tunflows-136-2026-10-20.md) |
| [05-lifetime-before.png](measurements/tunflows-136-2026-10-20/05-lifetime-before.png) | Before: the stream in hardware, the kernel's associations counting nothing | [tunflows-136-2026-10-20.md](../measurements/tunflows-136-2026-10-20.md) |
| [06-lifetime-after.png](measurements/tunflows-136-2026-10-20/06-lifetime-after.png) | After: the kernel's associations counting what the engine encrypted, 57 hand-overs | [tunflows-136-2026-10-20.md](../measurements/tunflows-136-2026-10-20.md) |

### measurements/udp-state-136-2026-11-15/ (2)

The page: [udp-state-136-2026-11-15.md](../measurements/udp-state-136-2026-11-15.md).

| image | what it shows | used on |
|---|---|---|
| [01-before-the-state-replaced.png](measurements/udp-state-136-2026-11-15/01-before-the-state-replaced.png) | Before, npuep.ko 520d842b: the state replaced at second 64, and the stream out of hardware from then on | [udp-state-136-2026-11-15.md](../measurements/udp-state-136-2026-11-15.md) |
| [02-after-the-state-kept.png](measurements/udp-state-136-2026-11-15/02-after-the-state-kept.png) | After, npuep.ko 03554cd2: the state's age rising to 1:46, the stream in hardware throughout | [udp-state-136-2026-11-15.md](../measurements/udp-state-136-2026-11-15.md) |

### measurements/unload-780-2026-10-25/ (3)

The page: [unload-780-2026-10-25.md](../measurements/unload-780-2026-10-25.md).

| image | what it shows | used on |
|---|---|---|
| [01-sfos21-flow-takeouts-old-place.png](measurements/unload-780-2026-10-25/01-sfos21-flow-takeouts-old-place.png) | Three reloads of the XGS 136 with the comparison build npuep.ko 89d6b526: five connections in the flow table before each; every new load with all fourteen front ports confirmed and the second XGS 3300 answering a ping | [unload-780-2026-10-25.md](../measurements/unload-780-2026-10-25.md) |
| [02-sfos21-unload-path-fixed.png](measurements/unload-780-2026-10-25/02-sfos21-unload-path-fixed.png) | Four reloads with npuep.ko 68a87305, the change: five connections in the flow table before each, all fourteen front ports confirmed after each load, the second XGS 3300 answering | [unload-780-2026-10-25.md](../measurements/unload-780-2026-10-25.md) |
| [03-sfos21-each-unload-from-the-log.png](measurements/unload-780-2026-10-25/03-sfos21-each-unload-from-the-log.png) | The board's system log, each reload's mark and the unload's lines after it: with 68a87305, "5 connection(s) taken back from the fast path at unload, 0 reclaim(s) not sent or not answered" six times; with the comparison build 89d6b526, "5 reclaim(s) not sent or not answered" twice; "function 1's datapath disabled" whenever the inspector's function was there, and "datapath disabled" at every unload | [unload-780-2026-10-25.md](../measurements/unload-780-2026-10-25.md) |

### measurements/unload-refusal-136-2026-11-28/ (3)

The page: [unload-refusal-136-2026-11-28.md](../measurements/unload-refusal-136-2026-11-28.md).

| image | what it shows | used on |
|---|---|---|
| [01-the-new-reload-sh-refuses-the-release-driver.png](measurements/unload-refusal-136-2026-11-28/01-the-new-reload-sh-refuses-the-release-driver.png) | The new reload.sh against the release's 0.2.0-alpha.1.2 with a tunnel up: no ipsec.interposed on that module, its accepted_encrypt 1, and reload.sh refuses before anything, exit 1 | [unload-refusal-136-2026-11-28.md](../measurements/unload-refusal-136-2026-11-28.md) |
| [02-a-tunnel-up-kldunload-and-reload-sh-refused.png](measurements/unload-refusal-136-2026-11-28/02-a-tunnel-up-kldunload-and-reload-sh-refused.png) | The tunnel to the second XGS 3300 brought up, both associations on the engine, ipsec.interposed 1, and test-unload-refusal.sh: kldunload and reload.sh refused, 14 of 14 checks | [unload-refusal-136-2026-11-28.md](../measurements/unload-refusal-136-2026-11-28.md) |
| [03-kldunload-f-the-module-stays.png](measurements/unload-refusal-136-2026-11-28/03-kldunload-f-the-module-stays.png) | kldunload -f with an association interposed: the devices detached, the module refused and stayed, ten minutes alive with two associations in the kernel, then the restart | [unload-refusal-136-2026-11-28.md](../measurements/unload-refusal-136-2026-11-28.md) |

### measurements/userland-review-2026-11-06/ (22)

The page: [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md).

| image | what it shows | used on |
|---|---|---|
| [01-recovery-in-place-first-3300.png](measurements/userland-review-2026-11-06/01-recovery-in-place-first-3300.png) | First XGS 3300: the fast path stopped on purpose and taken up again in place in 279 s, OPNsense's reload run to its end | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [02-flow-maker-row-first-3300.png](measurements/userland-review-2026-11-06/02-flow-maker-row-first-3300.png) | First XGS 3300: the hand-set row kept by main's Apply and winning at the next boot; removed by the change's Apply, the page's setting kept through a restart | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [03-refused-clear-said-first-3300.jpg](measurements/userland-review-2026-11-06/03-refused-clear-said-first-3300.jpg) | First XGS 3300, a user without XGS: Settings: the refused Clear said in a warning, the counters read again | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [04-update-lock-held-main-first-3300.png](measurements/userland-review-2026-11-06/04-update-lock-held-main-first-3300.png) | First XGS 3300, main: after the update, six processes the installer started hold the update's lock | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [05-update-lock-free-change-first-3300.png](measurements/userland-review-2026-11-06/05-update-lock-free-change-first-3300.png) | First XGS 3300, the change: after the update nobody holds it, and another update could take it at once | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [06-no-fall-back-across-a-major-release-first-3300.png](measurements/userland-review-2026-11-06/06-no-fall-back-across-a-major-release-first-3300.png) | First XGS 3300: main's follower sends the next boot to a 14.3 kernel.old under 15.1; the change's does not | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [07-download-tried-again-first-3300.png](measurements/userland-review-2026-11-06/07-download-tried-again-first-3300.png) | First XGS 3300: the download's first try refused, the second taken 30 s later, the update done | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [08-stray-octep-taken-off-136.png](measurements/userland-review-2026-11-06/08-stray-octep-taken-off-136.png) | XGS 136: four stand-in octep.ko files taken off by the change's installer in an update | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [09-index-and-rev-in-hardware-136.png](measurements/userland-review-2026-11-06/09-index-and-rev-in-hardware-136.png) | XGS 136: a verdict and a hand-back with the wrong revision refused, with the right one taken | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [10-flows-no-return-to-host-main-first-3300.png](measurements/userland-review-2026-11-06/10-flows-no-return-to-host-main-first-3300.png) | XGS: Offloaded Flows as main drew it on OPNsense 26.7: a connection in hardware and no Return to host | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [11-flows-return-to-host-drawn-first-3300.png](measurements/userland-review-2026-11-06/11-flows-return-to-host-drawn-first-3300.png) | The same page with the change: Return to host in the Commands column | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [12-flows-handed-back-first-3300.png](measurements/userland-review-2026-11-06/12-flows-handed-back-first-3300.png) | Pressed and confirmed: the connection handed back to the host, the table empty | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [13-management-link-unassigned-main-136.png](measurements/userland-review-2026-11-06/13-management-link-unassigned-main-136.png) | XGS 136, main: the management link left without an assignment or an address after the boot | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [14-management-link-assigned-at-boot-136.png](measurements/userland-review-2026-11-06/14-management-link-assigned-at-boot-136.png) | XGS 136, the change: the link assigned by the early hook in the same boot, the coprocessor's clock and log handled over it | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [15-a-missing-port-renames-the-rest-main-second-3300.png](measurements/userland-review-2026-11-06/15-a-missing-port-renames-the-rest-main-second-3300.png) | Second XGS 3300, main, A4 given no address: A3, A2 and A1 each a name down, with the assignment of the port before them, both links silent | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [16-each-port-keeps-its-name-second-3300.png](measurements/userland-review-2026-11-06/16-each-port-keeps-its-name-second-3300.png) | The change, the same gap: oxp12 left empty, every other port its own name and assignment, the link over A2 answering | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [17-a-cut-reaches-the-first-page-only-main-first-3300.png](measurements/userland-review-2026-11-06/17-a-cut-reaches-the-first-page-only-main-first-3300.png) | First XGS 3300, main: two connections printed and three more counted; main's hwdrop.py drops the two, three downloads go on | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [18-a-cut-reaches-every-page-first-3300.png](measurements/userland-review-2026-11-06/18-a-cut-reaches-every-page-first-3300.png) | The change: all five read by the pages and dropped, no download moves after | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [19-a-cut-reaches-every-page-136.png](measurements/userland-review-2026-11-06/19-a-cut-reaches-every-page-136.png) | XGS 136, the change: every connection of the address read by the pages and dropped, no download moves after | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [20-an-update-ends-after-15-minutes-of-a-plugin-first-3300.png](measurements/userland-review-2026-11-06/20-an-update-ends-after-15-minutes-of-a-plugin-first-3300.png) | First XGS 3300, the change: the update ended 15 minutes after the plugin's update began, the new driver waiting for a reboot | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [21-its-log-the-plugin-goes-on-first-3300.png](measurements/userland-review-2026-11-06/21-its-log-the-plugin-goes-on-first-3300.png) | Its log: os-netreport still being updated, not stopped, going on after the update | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |
| [22-the-plugin-updated-after-it-first-3300.png](measurements/userland-review-2026-11-06/22-the-plugin-updated-after-it-first-3300.png) | The Plugins tab two minutes later: os-netreport updated to v1.0.5 by the runner that went on | [userland-review-2026-11-06.md](../measurements/userland-review-2026-11-06.md) |

### measurements/v6-136-2026-10-20/ (9)

| image | what it shows | used on |
|---|---|---|
| [01-outer4-mode.png](measurements/v6-136-2026-10-20/01-outer4-mode.png) | The IPv4 tunnel, for comparison: the associations on the engine | [ipv6-136-2026-10-20.md](../measurements/ipv6-136-2026-10-20.md) |
| [02-outer4-run.png](measurements/v6-136-2026-10-20/02-outer4-run.png) | The IPv4 tunnel: 396 into the 136, the first stream since its boot, and 955 out of it | [ipv6-136-2026-10-20.md](../measurements/ipv6-136-2026-10-20.md) |
| [03-outer6-mode.png](measurements/v6-136-2026-10-20/03-outer6-mode.png) | The tunnel moved to its IPv6 addresses: both associations inet6, accepted by the engine | [ipv6-136-2026-10-20.md](../measurements/ipv6-136-2026-10-20.md) |
| [04-outer6-run.png](measurements/v6-136-2026-10-20/04-outer6-run.png) | IPv6 outside, IPv4 inside: 961 and 972 Mbit/s | [ipv6-136-2026-10-20.md](../measurements/ipv6-136-2026-10-20.md) |
| [05-inner-on-mode.png](measurements/v6-136-2026-10-20/05-inner-on-mode.png) | IPv6 inside as well: the selectors widened, the runtime rule loaded | [ipv6-136-2026-10-20.md](../measurements/ipv6-136-2026-10-20.md) |
| [06-inner6-run.png](measurements/v6-136-2026-10-20/06-inner6-run.png) | IPv6 outside and inside: 873 and 872 with IPv6 inside, rx_v6 counting | [ipv6-136-2026-10-20.md](../measurements/ipv6-136-2026-10-20.md) |
| [07-inner6-routed.png](measurements/v6-136-2026-10-20/07-inner6-routed.png) | The 136's route by Port8: 979 both ways with IPv6 inside, through the offload path | [ipv6-136-2026-10-20.md](../measurements/ipv6-136-2026-10-20.md) |
| [08-cbc.png](measurements/v6-136-2026-10-20/08-cbc.png) | AES-CBC with HMAC-SHA-256 over IPv6: 961 to 977 Mbit/s | [ipv6-136-2026-10-20.md](../measurements/ipv6-136-2026-10-20.md) |
| [09-back.png](measurements/v6-136-2026-10-20/09-back.png) | The IPv4 tunnel put back: 985 and 984 into the 136 | [ipv6-136-2026-10-20.md](../measurements/ipv6-136-2026-10-20.md) |

### measurements/verdict-2026-10-23/ (13)

The page: [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-tcp-cut-on.png](measurements/verdict-2026-10-23/01-3300-tcp-cut-on.png) | XGS 3300, TCP, Cut in hardware on: 2 connections dropped in hardware first, 32 dropped on the coprocessor, 10 frames to the host, the stream at 0 from second 12 | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |
| [02-3300-udp-flood-cut-on.png](measurements/verdict-2026-10-23/02-3300-udp-flood-cut-on.png) | XGS 3300, UDP at 400 Mbit/s, on: 690,389 frames dropped on the coprocessor, 10 to the host, its CPUs 0.3 % busy, the connection still in hardware at second 22 | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |
| [03-3300-udp-flood-cut-off.png](measurements/verdict-2026-10-23/03-3300-udp-flood-cut-off.png) | XGS 3300, UDP at 400 Mbit/s, off: the connection taken out, 610,533 frames to the host for pf to drop | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |
| [04-136-tcp-cut-on.png](measurements/verdict-2026-10-23/04-136-tcp-cut-on.png) | XGS 136, TCP, on: 2 dropped in hardware first, 49 on the coprocessor, 40 frames to the host, nothing delivered after the cut | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |
| [05-136-udp-flood-cut-on.png](measurements/verdict-2026-10-23/05-136-udp-flood-cut-on.png) | XGS 136, UDP at 300 Mbit/s, on: 355,968 frames dropped on the coprocessor, 36 to the host, its CPUs 0.4 % busy | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |
| [06-136-udp-flood-cut-off.png](measurements/verdict-2026-10-23/06-136-udp-flood-cut-off.png) | XGS 136, UDP at 300 Mbit/s, off: 280,202 frames to the host, its CPUs 7.0 % busy | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |
| [07-3300-verdict-under-fwd-unasked.png](measurements/verdict-2026-10-23/07-3300-verdict-under-fwd-unasked.png) | XGS 3300, flows made FWD with the IPS switch off: the verdict set to DROP and the stream going on at 5,228 Mbit/s - the fast path never asks | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |
| [08-3300-verdict-drop-and-back.png](measurements/verdict-2026-10-23/08-3300-verdict-drop-and-back.png) | XGS 3300, flows made IPS with the switch on: DROP - 0 Mbit/s for the six seconds, pf's state kept, nothing to the host - then CUT_THRU and 5,036 Mbit/s again | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |
| [09-136-verdict-drop-and-back.png](measurements/verdict-2026-10-23/09-136-verdict-drop-and-back.png) | XGS 136, the same: 0 Mbit/s for the six seconds, then 608 Mbit/s again | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |
| [10-3300-thousand-fwd.png](measurements/verdict-2026-10-23/10-3300-thousand-fwd.png) | XGS 3300, a thousand connections, FWD | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |
| [11-3300-thousand-ips.png](measurements/verdict-2026-10-23/11-3300-thousand-ips.png) | XGS 3300, a thousand connections, IPS | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |
| [12-136-thousand-fwd.png](measurements/verdict-2026-10-23/12-136-thousand-fwd.png) | XGS 136, a thousand connections, FWD | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |
| [13-136-thousand-ips.png](measurements/verdict-2026-10-23/13-136-thousand-ips.png) | XGS 136, a thousand connections, IPS | [verdict-2026-10-23.md](../measurements/verdict-2026-10-23.md) |

### measurements/vlan-2026-10-24/ (6)

The page: [vlan-2026-10-24.md](../measurements/vlan-2026-10-24.md).

| image | what it shows | used on |
|---|---|---|
| [01-3300-before.png](measurements/vlan-2026-10-24/01-3300-before.png) | Before: VLAN 50 has no logical interface - the connection is not made, the host routes every frame | [vlan-2026-10-24.md](../measurements/vlan-2026-10-24.md) |
| [02-136-before.png](measurements/vlan-2026-10-24/02-136-before.png) | Before: no logical interface for VLAN 60 - nothing in hardware, every reply crossing the host, its processors a third busy | [vlan-2026-10-24.md](../measurements/vlan-2026-10-24.md) |
| [03-3300-after.png](measurements/vlan-2026-10-24/03-3300-after.png) | After: both directions in hardware, the tag written - the reply's next hop leaves by VLAN 50 and every reply arrives tagged | [vlan-2026-10-24.md](../measurements/vlan-2026-10-24.md) |
| [04-3300-after-vlan-flows-off.png](measurements/vlan-2026-10-24/04-3300-after-vlan-flows-off.png) | After, dp.vlan_flows 0: the VLAN's entry switched off, the host routes the connection, the VLAN still carrying it | [vlan-2026-10-24.md](../measurements/vlan-2026-10-24.md) |
| [05-136-after.png](measurements/vlan-2026-10-24/05-136-after.png) | After: both of iperf3's connections in hardware, the data tagged VLAN 60 with the TTL lowered, no reply reaching the host, the processors 0.9 % busy | [vlan-2026-10-24.md](../measurements/vlan-2026-10-24.md) |
| [06-136-after-vlan-flows-off.png](measurements/vlan-2026-10-24/06-136-after-vlan-flows-off.png) | After, flow.vlan_flows 0: the VLAN's entry shut, the host routes the connection as before | [vlan-2026-10-24.md](../measurements/vlan-2026-10-24.md) |

### measurements/vlan-mtu-2026-11-06/ (9)

The page: [vlan-mtu-2026-11-06.md](../measurements/vlan-mtu-2026-11-06.md).

| image | what it shows | used on |
|---|---|---|
| [01-tagged-frames-cross.png](measurements/vlan-mtu-2026-11-06/01-tagged-frames-cross.png) | Tagged frames of 1,518 and 9,014 bytes cross between the XGS 136 and the XGS 3300 both ways | [vlan-mtu-2026-11-06.md](../measurements/vlan-mtu-2026-11-06.md) |
| [02-vlan-lif-1496.png](measurements/vlan-mtu-2026-11-06/02-vlan-lif-1496.png) | With the VLAN's LIF at 1,496, a tagged 1,518 is refused and a 1,514 passes | [vlan-mtu-2026-11-06.md](../measurements/vlan-mtu-2026-11-06.md) |
| [03-vlan-lif-switched-off.png](measurements/vlan-mtu-2026-11-06/03-vlan-lif-switched-off.png) | The same with VLAN LIFs switched off: the entry, kept at 1,496, still refuses | [vlan-mtu-2026-11-06.md](../measurements/vlan-mtu-2026-11-06.md) |
| [06-no-vlan-lif.png](measurements/vlan-mtu-2026-11-06/06-no-vlan-lif.png) | A VLAN id never seen, no VLAN LIF: the port's LIF of 1,500 lets the tagged 1,518 through | [vlan-mtu-2026-11-06.md](../measurements/vlan-mtu-2026-11-06.md) |
| [07-fix-136.png](measurements/vlan-mtu-2026-11-06/07-fix-136.png) | XGS 136 with the fix: a vlan over a port of 1,500 takes 1,500 and its full-size frames cross | [vlan-mtu-2026-11-06.md](../measurements/vlan-mtu-2026-11-06.md) |
| [08-fix-first-3300.png](measurements/vlan-mtu-2026-11-06/08-fix-first-3300.png) | First XGS 3300 with the fix: the same, and its VLAN LIF at 1,500 | [vlan-mtu-2026-11-06.md](../measurements/vlan-mtu-2026-11-06.md) |
| [09-fix-no-vlan-lif.png](measurements/vlan-mtu-2026-11-06/09-fix-no-vlan-lif.png) | First XGS 3300 with the fix: a VLAN id never seen passes 1,514 and 1,518 at a port of 1,500 | [vlan-mtu-2026-11-06.md](../measurements/vlan-mtu-2026-11-06.md) |
| [10-fix-both-3300s.png](measurements/vlan-mtu-2026-11-06/10-fix-both-3300s.png) | Both XGS 3300s with the fix, ports at 1,500 | [vlan-mtu-2026-11-06.md](../measurements/vlan-mtu-2026-11-06.md) |
| [11-fix-top-and-bridge.png](measurements/vlan-mtu-2026-11-06/11-fix-top-and-bridge.png) | A vlan over a bridge member takes 1,500 with the fix; raising the member itself is refused on both families | [vlan-mtu-2026-11-06.md](../measurements/vlan-mtu-2026-11-06.md) |

### measurements/watchdog-install-2026-11-17/ (1)

The page: [watchdog-install-2026-11-17.md](../measurements/watchdog-install-2026-11-17.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs136.png](measurements/watchdog-install-2026-11-17/01-xgs136.png) | The steps on the XGS 136, each with what install.sh said and what holds the timer after | [watchdog-install-2026-11-17.md](../measurements/watchdog-install-2026-11-17.md) |

### measurements/wireguard-2026-11-11/ (6)

The page: [wireguard-2026-11-11.md](../measurements/wireguard-2026-11-11.md).

| image | what it shows | used on |
|---|---|---|
| [01-tunnel-made.png](measurements/wireguard-2026-11-11/01-tunnel-made.png) | Tunnel made: wglab0 at the two ends of 10.99.230.x, MTU 1420, if_wg not loaded before, two pass rules on each host; 3 of 3 pings through it | [wireguard-2026-11-11.md](../measurements/wireguard-2026-11-11.md) |
| [02-tunnel-removed.png](measurements/wireguard-2026-11-11/02-tunnel-removed.png) | Tunnel taken away: no interface or rule left, if_wg unloaded, config.xml unchanged on both hosts | [wireguard-2026-11-11.md](../measurements/wireguard-2026-11-11.md) |
| [03-cipher-on-each-host.png](measurements/wireguard-2026-11-11/03-cipher-on-each-host.png) | openssl on each host, 1,420-byte blocks: ChaCha20-Poly1305 at 5,912 and 7,232 Mbit/s on one core of the XGS 136 and the XGS 3300, AES-256-GCM at 13,944 and 16,418 | [wireguard-2026-11-11.md](../measurements/wireguard-2026-11-11.md) |
| [04-tunnel-3300-to-136.png](measurements/wireguard-2026-11-11/04-tunnel-3300-to-136.png) | XGS 3300 to XGS 136 through the tunnel: 855 Mbit/s with one stream, the XGS 136's CPUs 81 % busy; 899 with four, 72 % | [wireguard-2026-11-11.md](../measurements/wireguard-2026-11-11.md) |
| [05-tunnel-136-to-3300.png](measurements/wireguard-2026-11-11/05-tunnel-136-to-3300.png) | XGS 136 to XGS 3300 through the tunnel: 901 Mbit/s with one stream and with four, the XGS 136's CPUs 70 and 72 % busy | [wireguard-2026-11-11.md](../measurements/wireguard-2026-11-11.md) |
| [06-crossing-udp-51820.png](measurements/wireguard-2026-11-11/06-crossing-udp-51820.png) | UDP to port 51820 across the XGS 3300 at 500 Mbit/s: its entries active in the flow table, none of 446,392 datagrams lost, 219 frames to its host over the run | [wireguard-2026-11-11.md](../measurements/wireguard-2026-11-11.md) |

### measurements/xgs136-after-boot-2026-10-19/ (8)

The page: [xgs136-after-boot-2026-10-19.md](../measurements/xgs136-after-boot-2026-10-19.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs136-f1-down-and-up.png](measurements/xgs136-after-boot-2026-10-19/01-xgs136-f1-down-and-up.png) | F1 down for 5 seconds and up again: no slow minutes | [xgs136-after-boot-2026-10-19.md](../measurements/xgs136-after-boot-2026-10-19.md) |
| [02-xgs136-port8-down-and-up.png](measurements/xgs136-after-boot-2026-10-19/02-xgs136-port8-down-and-up.png) | Port8 down for 5 seconds and up again: no slow minutes | [xgs136-after-boot-2026-10-19.md](../measurements/xgs136-after-boot-2026-10-19.md) |
| [03-xgs136-the-minutes-after-a-boot.png](measurements/xgs136-after-boot-2026-10-19/03-xgs136-the-minutes-after-a-boot.png) | The first watch: nothing recorded | [xgs136-after-boot-2026-10-19.md](../measurements/xgs136-after-boot-2026-10-19.md) |
| [04-xgs136-ten-minutes-three-ways.png](measurements/xgs136-after-boot-2026-10-19/04-xgs136-ten-minutes-three-ways.png) | Ten minutes three ways: nothing slow | [xgs136-after-boot-2026-10-19.md](../measurements/xgs136-after-boot-2026-10-19.md) |
| [05-xgs136-the-minutes-after-a-boot.png](measurements/xgs136-after-boot-2026-10-19/05-xgs136-the-minutes-after-a-boot.png) | A boot watched: nothing slow, the host quiet, the coprocessor's fourth core nearly idle | [xgs136-after-boot-2026-10-19.md](../measurements/xgs136-after-boot-2026-10-19.md) |
| [06-cold-right-after-boot.png](measurements/xgs136-after-boot-2026-10-19/06-cold-right-after-boot.png) | A minute after a boot: every path at the link's rate | [xgs136-after-boot-2026-10-19.md](../measurements/xgs136-after-boot-2026-10-19.md) |
| [07-cold-after-an-hour-the-pc-slow.png](measurements/xgs136-after-boot-2026-10-19/07-cold-after-an-hour-the-pc-slow.png) | After an idle hour: the 136 at the link's rate with the PC out of the path, the PC slow on both of its cards | [xgs136-after-boot-2026-10-19.md](../measurements/xgs136-after-boot-2026-10-19.md) |
| [08-cold-thirteen-minutes-later.png](measurements/xgs136-after-boot-2026-10-19/08-cold-thirteen-minutes-later.png) | Thirteen minutes later: every path fast again | [xgs136-after-boot-2026-10-19.md](../measurements/xgs136-after-boot-2026-10-19.md) |

### measurements/xgs136-counts-2026-10-19/ (10)

The page: [xgs136-counts-2026-10-19.md](../measurements/xgs136-counts-2026-10-19.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs136-untagged-frames.png](measurements/xgs136-counts-2026-10-19/01-xgs136-untagged-frames.png) | The unknown-tag count each second: none idle, 6 or 7 with a stream in hardware, none with the same stream through the host | [xgs136-counts-2026-10-19.md](../measurements/xgs136-counts-2026-10-19.md) |
| [02-xgs136-the-frames-read.png](measurements/xgs136-counts-2026-10-19/02-xgs136-the-frames-read.png) | The frames read once a second through a stream in hardware, decoded: connection counts for slot 2, then interface counts | [xgs136-counts-2026-10-19.md](../measurements/xgs136-counts-2026-10-19.md) |
| [03-xgs136-counted-against-the-wire.png](measurements/xgs136-counts-2026-10-19/03-xgs136-counted-against-the-wire.png) | The first reader: F1 counted 5,455,724 bytes more than the PC sent, four a frame | [xgs136-counts-2026-10-19.md](../measurements/xgs136-counts-2026-10-19.md) |
| [04-xgs136-counted-the-other-way.png](measurements/xgs136-counts-2026-10-19/04-xgs136-counted-the-other-way.png) | The first reader the other way: Port8 counted 5,564,860 bytes more than the XGS 3300 sent | [xgs136-counts-2026-10-19.md](../measurements/xgs136-counts-2026-10-19.md) |
| [05-xgs136-counted-against-the-wire-fcs-off.png](measurements/xgs136-counts-2026-10-19/05-xgs136-counted-against-the-wire-fcs-off.png) | With the FCS taken off: F1 to 42 bytes of what the PC sent | [xgs136-counts-2026-10-19.md](../measurements/xgs136-counts-2026-10-19.md) |
| [06-xgs136-counted-the-other-way-fcs-off.png](measurements/xgs136-counts-2026-10-19/06-xgs136-counted-the-other-way-fcs-off.png) | Before the fix: 73 remakes, and pf 117,531 packets short | [xgs136-counts-2026-10-19.md](../measurements/xgs136-counts-2026-10-19.md) |
| [07-xgs136-counted-the-other-way-given-before-remake.png](measurements/xgs136-counts-2026-10-19/07-xgs136-counted-the-other-way-given-before-remake.png) | XGS 3300 to PC through the 136 in hardware: pf's state equal to what the XGS 3300 sent, to the byte, through 18 remakes | [xgs136-counts-2026-10-19.md](../measurements/xgs136-counts-2026-10-19.md) |
| [08-xgs136-counted-against-the-wire-final.png](measurements/xgs136-counts-2026-10-19/08-xgs136-counted-against-the-wire-final.png) | PC to XGS 3300 through the 136 in hardware: pf's state 0 packets and 6 bytes from what the XGS 3300 received; every interface to the frame | [xgs136-counts-2026-10-19.md](../measurements/xgs136-counts-2026-10-19.md) |
| [09-xgs136-counted-where-it-came-in.png](measurements/xgs136-counts-2026-10-19/09-xgs136-counted-where-it-came-in.png) | What each port was given before and after: a stream that goes one way was missing on the port it came in by | [xgs136-counts-2026-10-19.md](../measurements/xgs136-counts-2026-10-19.md) |
| [10-xgs3300-counted-where-it-came-in.png](measurements/xgs136-counts-2026-10-19/10-xgs3300-counted-where-it-came-in.png) | The same on the XGS 3300, with both drivers | [xgs136-counts-2026-10-19.md](../measurements/xgs136-counts-2026-10-19.md) |

### measurements/xgs136-giveback-2026-10-19/ (10)

The page: [xgs136-giveback-2026-10-19.md](../measurements/xgs136-giveback-2026-10-19.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs136-given-back-which-way.png](measurements/xgs136-giveback-2026-10-19/01-xgs136-given-back-which-way.png) | The first look: the remakes come with the XGS 3300 sending, not the other way | [xgs136-giveback-2026-10-19.md](../measurements/xgs136-giveback-2026-10-19.md) |
| [02-xgs136-where-the-frames-go.png](measurements/xgs136-giveback-2026-10-19/02-xgs136-where-the-frames-go.png) | The XGS 3300 sending three ways: frames lost between F1 and the PC through the host too, and in hardware hundreds of retransmissions with none lost | [xgs136-giveback-2026-10-19.md](../measurements/xgs136-giveback-2026-10-19.md) |
| [03-xgs136-out-of-order.png](measurements/xgs136-giveback-2026-10-19/03-xgs136-out-of-order.png) | Before: the XGS 3300 sending through the 136 in hardware, 789 Mbit/s, 2,110 retransmissions and 29 remakes, against 887 through the host | [xgs136-giveback-2026-10-19.md](../measurements/xgs136-giveback-2026-10-19.md) |
| [04-xgs136-out-of-order-with-the-wait.png](measurements/xgs136-giveback-2026-10-19/04-xgs136-out-of-order-with-the-wait.png) | The first build: the XGS 3300 sending in hardware fell to 365 Mbit/s | [xgs136-giveback-2026-10-19.md](../measurements/xgs136-giveback-2026-10-19.md) |
| [05-xgs136-out-of-order-held-out-of-the-table.png](measurements/xgs136-giveback-2026-10-19/05-xgs136-out-of-order-held-out-of-the-table.png) | The second build, the run two minutes after its boot: the PC's way slow in the same way | [xgs136-giveback-2026-10-19.md](../measurements/xgs136-giveback-2026-10-19.md) |
| [06-xgs136-out-of-order-held-again.png](measurements/xgs136-giveback-2026-10-19/06-xgs136-out-of-order-held-again.png) | The second build: 812 Mbit/s the XGS 3300's way, and still 1,367 retransmissions | [xgs136-giveback-2026-10-19.md](../measurements/xgs136-giveback-2026-10-19.md) |
| [07-xgs136-a-minute-the-other-way.png](measurements/xgs136-giveback-2026-10-19/07-xgs136-a-minute-the-other-way.png) | The second build over a minute: 851 Mbit/s and 6,073 retransmissions | [xgs136-giveback-2026-10-19.md](../measurements/xgs136-giveback-2026-10-19.md) |
| [08-xgs136-out-of-order-held-both-ways.png](measurements/xgs136-giveback-2026-10-19/08-xgs136-out-of-order-held-both-ways.png) | The first run on the published build, two minutes after its boot: the PC's way at a third of its speed, both paths | [xgs136-giveback-2026-10-19.md](../measurements/xgs136-giveback-2026-10-19.md) |
| [09-xgs136-a-minute-held-both-ways.png](measurements/xgs136-giveback-2026-10-19/09-xgs136-a-minute-held-both-ways.png) | After, over a minute: the holds thinning out, the retransmissions falling, 861 Mbit/s | [xgs136-giveback-2026-10-19.md](../measurements/xgs136-giveback-2026-10-19.md) |
| [10-xgs136-out-of-order-held-both-ways-settled.png](measurements/xgs136-giveback-2026-10-19/10-xgs136-out-of-order-held-both-ways-settled.png) | After: 877 Mbit/s in hardware the XGS 3300's way, no remake, and the PC's way unchanged | [xgs136-giveback-2026-10-19.md](../measurements/xgs136-giveback-2026-10-19.md) |

### measurements/xgs136-hardware-2026-10-18/ (4)

The page: [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md).

| image | what it shows | used on |
|---|---|---|
| [01-host-pc-to-3300.png](measurements/xgs136-hardware-2026-10-18/01-host-pc-to-3300.png) | The host, PC to the XGS 3300 | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [02-host-3300-to-pc.png](measurements/xgs136-hardware-2026-10-18/02-host-3300-to-pc.png) | The host, the XGS 3300 to the PC | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [03-hardware-pc-to-3300.png](measurements/xgs136-hardware-2026-10-18/03-hardware-pc-to-3300.png) | The coprocessor, PC to the XGS 3300 | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [04-hardware-3300-to-pc.png](measurements/xgs136-hardware-2026-10-18/04-hardware-3300-to-pc.png) | The coprocessor, the XGS 3300 to the PC | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |

### measurements/xgs136-hardware-2026-10-18/ipv6/ (5)

The page: [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md).

| image | what it shows | used on |
|---|---|---|
| [01-v6-host-pc-to-3300.png](measurements/xgs136-hardware-2026-10-18/ipv6/01-v6-host-pc-to-3300.png) | IPv6: the host, PC to the XGS 3300, the first run | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [01b-v6-host-pc-to-3300-again.png](measurements/xgs136-hardware-2026-10-18/ipv6/01b-v6-host-pc-to-3300-again.png) | IPv6: the host, PC to the XGS 3300, again | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [02-v6-host-3300-to-pc.png](measurements/xgs136-hardware-2026-10-18/ipv6/02-v6-host-3300-to-pc.png) | IPv6: the host, the XGS 3300 to the PC | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [03-v6-hardware-pc-to-3300.png](measurements/xgs136-hardware-2026-10-18/ipv6/03-v6-hardware-pc-to-3300.png) | IPv6: the coprocessor, PC to the XGS 3300 | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [04-v6-hardware-3300-to-pc.png](measurements/xgs136-hardware-2026-10-18/ipv6/04-v6-hardware-3300-to-pc.png) | IPv6: the coprocessor, the XGS 3300 to the PC | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |

### measurements/xgs136-hardware-2026-10-18/many/ (18)

The page: [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md).

| image | what it shows | used on |
|---|---|---|
| [many-1024-hardware-16384.png](measurements/xgs136-hardware-2026-10-18/many/many-1024-hardware-16384.png) | A thousand connections: the coprocessor, 16,384 candidate slots | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [many-1024-hardware-posted.png](measurements/xgs136-hardware-2026-10-18/many/many-1024-hardware-posted.png) | 1,024 connections, flow writes posted | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [many-1024-hardware-sloppy.png](measurements/xgs136-hardware-2026-10-18/many/many-1024-hardware-sloppy.png) | 1,024 connections, everything fixed | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [many-1024-hardware.png](measurements/xgs136-hardware-2026-10-18/many/many-1024-hardware.png) | A thousand connections: the coprocessor, 1,024 candidate slots | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [many-1024-host.png](measurements/xgs136-hardware-2026-10-18/many/many-1024-host.png) | A thousand connections: the host | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [many-1024-series-1-posted.png](measurements/xgs136-hardware-2026-10-18/many/many-1024-series-1-posted.png) | 1,024 connections, series 1, posted | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [many-1024-series-2-waited.png](measurements/xgs136-hardware-2026-10-18/many/many-1024-series-2-waited.png) | 1,024 connections, series 2, waited | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [many-1024-series-3-posted.png](measurements/xgs136-hardware-2026-10-18/many/many-1024-series-3-posted.png) | 1,024 connections, series 3, posted | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [many-1024-series-4-waited.png](measurements/xgs136-hardware-2026-10-18/many/many-1024-series-4-waited.png) | 1,024 connections, series 4, waited | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [teardown-invalidate-type-0-1-posted.png](measurements/xgs136-hardware-2026-10-18/many/teardown-invalidate-type-0-1-posted.png) | Teardown, invalidate type 0, posted | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [teardown-invalidate-type-0-2-waited.png](measurements/xgs136-hardware-2026-10-18/many/teardown-invalidate-type-0-2-waited.png) | Teardown, invalidate type 0, waited | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [teardown-keepalive-1-posted.png](measurements/xgs136-hardware-2026-10-18/many/teardown-keepalive-1-posted.png) | Teardown, the walk fixed, posted | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [teardown-keepalive-2-posted.png](measurements/xgs136-hardware-2026-10-18/many/teardown-keepalive-2-posted.png) | Teardown, the walk fixed, posted, again | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [teardown-keepalive-3-waited.png](measurements/xgs136-hardware-2026-10-18/many/teardown-keepalive-3-waited.png) | Teardown, the walk fixed, waited | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [teardown-reclaim-1-posted.png](measurements/xgs136-hardware-2026-10-18/many/teardown-reclaim-1-posted.png) | Teardown, reclaimed, posted | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [teardown-reclaim-2-waited.png](measurements/xgs136-hardware-2026-10-18/many/teardown-reclaim-2-waited.png) | Teardown, reclaimed, waited | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [teardown-reclaim-3-posted.png](measurements/xgs136-hardware-2026-10-18/many/teardown-reclaim-3-posted.png) | Teardown, reclaimed, posted, again | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [teardown-reclaim-4-waited.png](measurements/xgs136-hardware-2026-10-18/many/teardown-reclaim-4-waited.png) | Teardown, reclaimed, waited, again | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |

### measurements/xgs136-hardware-2026-10-18/nat/ (4)

The page: [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md).

| image | what it shows | used on |
|---|---|---|
| [01-nat-host-pc-to-3300wan.png](measurements/xgs136-hardware-2026-10-18/nat/01-nat-host-pc-to-3300wan.png) | Translated: the host, PC to the WAN address | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [02-nat-host-3300wan-to-pc.png](measurements/xgs136-hardware-2026-10-18/nat/02-nat-host-3300wan-to-pc.png) | Translated: the host, the WAN address to the PC | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [03-nat-hardware-pc-to-3300wan.png](measurements/xgs136-hardware-2026-10-18/nat/03-nat-hardware-pc-to-3300wan.png) | Translated: the coprocessor, PC to the WAN address | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [04-nat-hardware-3300wan-to-pc.png](measurements/xgs136-hardware-2026-10-18/nat/04-nat-hardware-3300wan-to-pc.png) | Translated: the coprocessor, the WAN address to the PC | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |

### measurements/xgs136-hardware-2026-10-18/revive/ (6)

The page: [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md).

| image | what it shows | used on |
|---|---|---|
| [01-host-pc-to-3300.png](measurements/xgs136-hardware-2026-10-18/revive/01-host-pc-to-3300.png) | Revived: the host, PC to the XGS 3300 | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [02-host-3300-to-pc.png](measurements/xgs136-hardware-2026-10-18/revive/02-host-3300-to-pc.png) | Revived: the host, the XGS 3300 to the PC | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [03-hardware-pc-to-3300.png](measurements/xgs136-hardware-2026-10-18/revive/03-hardware-pc-to-3300.png) | Revived: the coprocessor, PC to the XGS 3300 | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [04-hardware-3300-to-pc.png](measurements/xgs136-hardware-2026-10-18/revive/04-hardware-3300-to-pc.png) | Revived: the coprocessor, the XGS 3300 to the PC | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [05-hardware-3300-to-pc-by-second.png](measurements/xgs136-hardware-2026-10-18/revive/05-hardware-3300-to-pc-by-second.png) | Revived: the coprocessor, the XGS 3300 to the PC, second by second | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [06-hardware-3300-to-pc-by-second-attached.png](measurements/xgs136-hardware-2026-10-18/revive/06-hardware-3300-to-pc-by-second-attached.png) | Tried: one direction attached at a time, second by second | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |

### measurements/xgs136-hardware-2026-10-18/takeout/ (7)

The page: [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md).

| image | what it shows | used on |
|---|---|---|
| [01-killed-state-invalidate-type-0.png](measurements/xgs136-hardware-2026-10-18/takeout/01-killed-state-invalidate-type-0.png) | A killed state, the takeout refused | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [02-killed-state-conn-reclaim.png](measurements/xgs136-hardware-2026-10-18/takeout/02-killed-state-conn-reclaim.png) | A killed state, the connection reclaimed | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [03-return-to-host-reclaim-pf-window-stale.png](measurements/xgs136-hardware-2026-10-18/takeout/03-return-to-host-reclaim-pf-window-stale.png) | Return to host, pf judging the window | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [04-return-to-host-pf-sloppy.png](measurements/xgs136-hardware-2026-10-18/takeout/04-return-to-host-pf-sloppy.png) | Return to host, pf states sloppy | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [05-killed-state-pf-sloppy.png](measurements/xgs136-hardware-2026-10-18/takeout/05-killed-state-pf-sloppy.png) | A killed state, the connection reclaimed, pf states sloppy | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [06-return-to-host-pf-strict.png](measurements/xgs136-hardware-2026-10-18/takeout/06-return-to-host-pf-strict.png) | Return to host, flow.pf_sloppy 0 | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |
| [07-return-to-host-pf-sloppy.png](measurements/xgs136-hardware-2026-10-18/takeout/07-return-to-host-pf-sloppy.png) | Return to host, flow.pf_sloppy 1 | [xgs136-hardware-2026-10-18.md](../measurements/xgs136-hardware-2026-10-18.md) |

### measurements/xgs136-host-stops-2026-11-04/ (7)

The page: [xgs136-host-stops-2026-11-04.md](../measurements/xgs136-host-stops-2026-11-04.md).

| image | what it shows | used on |
|---|---|---|
| [157-136-988-runA.png](measurements/xgs136-host-stops-2026-11-04/157-136-988-runA.png) | Run A, 21:04-21:31 UTC: thirty runs of HTTP with a new connection for each response through F1 - each line a run: the link, Mbit/s delivered, responses complete and each client's share, failures, the host's processors busy, the device accesses with those slower than 100 us since the boot and the run's slowest, the coprocessor's console log and its gone latch; the host stopped in none | [xgs136-host-stops-2026-11-04.md](../measurements/xgs136-host-stops-2026-11-04.md) |
| [158-136-988-runB-B01.png](measurements/xgs136-host-stops-2026-11-04/158-136-988-runB-B01.png) | Run B01, the stop at 21:45:20 UTC: taken as gone at 21:46:23, taken up again in place in 87 s by 21:48:27, the host not booted again; its last line's "clock job: nothing" is wrong - the job set the clock back at 21:50:01 | [xgs136-host-stops-2026-11-04.md](../measurements/xgs136-host-stops-2026-11-04.md) |
| [159-136-988-runB-B02.png](measurements/xgs136-host-stops-2026-11-04/159-136-988-runB-B02.png) | Run B02, 21:55:20: taken up again in place in 87 s; the clock set back at 22:00:01; the host lived | [xgs136-host-stops-2026-11-04.md](../measurements/xgs136-host-stops-2026-11-04.md) |
| [160-136-988-runB-B03.png](measurements/xgs136-host-stops-2026-11-04/160-136-988-runB-B03.png) | Run B03, 22:05:20: taken up again in place in 87 s; the clock set back at 22:10:01; the host lived | [xgs136-host-stops-2026-11-04.md](../measurements/xgs136-host-stops-2026-11-04.md) |
| [161-136-988-runB-B04.png](measurements/xgs136-host-stops-2026-11-04/161-136-988-runB-B04.png) | Run B04, 22:15:20: taken up again in place in 87 s; the clock set back at 22:20:01; the host lived | [xgs136-host-stops-2026-11-04.md](../measurements/xgs136-host-stops-2026-11-04.md) |
| [162-136-988-runB-B05.png](measurements/xgs136-host-stops-2026-11-04/162-136-988-runB-B05.png) | Run B05, 22:25:20: taken up again in place in 88 s; the clock set back at 22:30:01; the host lived | [xgs136-host-stops-2026-11-04.md](../measurements/xgs136-host-stops-2026-11-04.md) |
| [163-136-988-runB-B06.png](measurements/xgs136-host-stops-2026-11-04/163-136-988-runB-B06.png) | Run B06, 22:35:20: taken up again in place in 87 s; the clock set back at 22:40:01; the host lived | [xgs136-host-stops-2026-11-04.md](../measurements/xgs136-host-stops-2026-11-04.md) |

### measurements/xgs136-http-2026-10-29/ (4)

The page: [xgs136-http-2026-10-29.md](../measurements/xgs136-http-2026-10-29.md).

| image | what it shows | used on |
|---|---|---|
| [01-hardware-keepalive.png](measurements/xgs136-http-2026-10-29/01-hardware-keepalive.png) | HTTP through the XGS 136, 1,024 connections kept open, the coprocessor forwarding: all 1,024 in hardware at second 20, the CPUs 1.0 % busy, the host received 520 frames in ten seconds, 989 Mbit/s at the PC, 9,090 responses, none failed | [xgs136-http-2026-10-29.md](../measurements/xgs136-http-2026-10-29.md) |
| [02-host-keepalive.png](measurements/xgs136-http-2026-10-29/02-host-keepalive.png) | The same, the host forwarding: the CPUs 27.0 % busy, the host received 1,287,603 frames and sent 1,287,606 in ten seconds, 988 Mbit/s at the PC, 9,010 responses, none failed | [xgs136-http-2026-10-29.md](../measurements/xgs136-http-2026-10-29.md) |
| [03-hardware-close.png](measurements/xgs136-http-2026-10-29/03-hardware-close.png) | A new connection for each response, the coprocessor forwarding: 2,334 connections in its table at second 20, 2,106 revived, the CPUs 26.7 % busy, the host received 962,826 frames, 987 Mbit/s at the PC, 9,000 responses, 225 connections a second | [xgs136-http-2026-10-29.md](../measurements/xgs136-http-2026-10-29.md) |
| [04-host-close.png](measurements/xgs136-http-2026-10-29/04-host-close.png) | A new connection for each response, the host forwarding: the CPUs 28.7 % busy, the host received 1,308,305 frames, 987 Mbit/s at the PC, 8,935 responses, 223 connections a second | [xgs136-http-2026-10-29.md](../measurements/xgs136-http-2026-10-29.md) |

### measurements/xgs136-soak-2026-10-19/ (1)

The page: [xgs136-soak-2026-10-19.md](../measurements/xgs136-soak-2026-10-19.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs136-two-hours-of-tls.png](measurements/xgs136-soak-2026-10-19/01-xgs136-two-hours-of-tls.png) | Two hours of TLS through the XGS 136: 795 passes of 1 GiB, none failed and none changed, 945 Mbit/s on average, the CPUs 2.5 % busy | [xgs136-soak-2026-10-19.md](../measurements/xgs136-soak-2026-10-19.md) |

### measurements/xgs3300-many-2026-10-19/ (18)

The page: [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md).

| image | what it shows | used on |
|---|---|---|
| [01-xgs3300-a-thousand-connections.png](measurements/xgs3300-many-2026-10-19/01-xgs3300-a-thousand-connections.png) | The first run: 10,386 Mbit/s, more than the link carries - the reading's interval, not the traffic | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [02-xgs3300-a-thousand-connections-read-right.png](measurements/xgs3300-many-2026-10-19/02-xgs3300-a-thousand-connections-read-right.png) | The second run: the rate right at 9,816 Mbit/s, the connections counted three times over | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [03-xgs3300-a-thousand-connections-counted-right.png](measurements/xgs3300-many-2026-10-19/03-xgs3300-a-thousand-connections-counted-right.png) | A thousand connections through the XGS 3300: 1,032 in hardware, 9,837 Mbit/s, the CPUs 7.8 % busy | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [04-plain-128-connections.png](measurements/xgs3300-many-2026-10-19/04-plain-128-connections.png) | 128 connections, plain: none revived, the CPUs 0.5 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [05-plain-256-connections.png](measurements/xgs3300-many-2026-10-19/05-plain-256-connections.png) | 256 connections, plain: 2 revived | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [06-plain-512-connections.png](measurements/xgs3300-many-2026-10-19/06-plain-512-connections.png) | 512 connections, plain: 58 revived, the CPUs 0.6 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [07-plain-1024-connections.png](measurements/xgs3300-many-2026-10-19/07-plain-1024-connections.png) | 1,024 connections, plain: made 3.3 times and revived 13.7 times each, the CPUs 12 %, 9,800 Mbit/s | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [08-through-the-tunnel-1024-connections.png](measurements/xgs3300-many-2026-10-19/08-through-the-tunnel-1024-connections.png) | 1,024 connections through the tunnel: made once each, none revived, the CPUs 20.1 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [09-revive-hold-off-0950-utc.png](measurements/xgs3300-many-2026-10-19/09-revive-hold-off-0950-utc.png) | 1,024 connections, plain, dp.revive_hold off, 09:50 UTC: revived 16,067, the CPUs 7.4 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [10-revive-hold-on-0951-utc.png](measurements/xgs3300-many-2026-10-19/10-revive-hold-on-0951-utc.png) | 1,024 connections, plain, dp.revive_hold on, 09:51 UTC: revived 734, the CPUs 0.7 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [11-revive-hold-off-0952-utc.png](measurements/xgs3300-many-2026-10-19/11-revive-hold-off-0952-utc.png) | 1,024 connections, plain, dp.revive_hold off, 09:52 UTC: revived 1,332, the CPUs 1.1 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [12-revive-hold-on-0953-utc.png](measurements/xgs3300-many-2026-10-19/12-revive-hold-on-0953-utc.png) | 1,024 connections, plain, dp.revive_hold on, 09:53 UTC: revived 2,316, the CPUs 1.9 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [13-revive-hold-off-0954-utc.png](measurements/xgs3300-many-2026-10-19/13-revive-hold-off-0954-utc.png) | 1,024 connections, plain, dp.revive_hold off, 09:54 UTC: revived 288, the CPUs 1.2 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [14-revive-hold-on-0955-utc.png](measurements/xgs3300-many-2026-10-19/14-revive-hold-on-0955-utc.png) | 1,024 connections, plain, dp.revive_hold on, 09:55 UTC: revived 4,939, the CPUs 7.1 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [15-revive-hold-off-0956-utc.png](measurements/xgs3300-many-2026-10-19/15-revive-hold-off-0956-utc.png) | 1,024 connections, plain, dp.revive_hold off, 09:56 UTC: revived 528, the CPUs 1.3 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [16-revive-hold-on-0957-utc.png](measurements/xgs3300-many-2026-10-19/16-revive-hold-on-0957-utc.png) | 1,024 connections, plain, dp.revive_hold on, 09:57 UTC: revived 1,281, the CPUs 1.0 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [17-revive-hold-off-0959-utc.png](measurements/xgs3300-many-2026-10-19/17-revive-hold-off-0959-utc.png) | 1,024 connections, plain, dp.revive_hold off, 09:59 UTC: revived 10,807, the CPUs 8.7 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |
| [18-revive-hold-on-1000-utc.png](measurements/xgs3300-many-2026-10-19/18-revive-hold-on-1000-utc.png) | 1,024 connections, plain, dp.revive_hold on, 10:00 UTC: revived 8,346, the CPUs 16.0 % | [xgs3300-many-2026-10-19.md](../measurements/xgs3300-many-2026-10-19.md) |

## Releases

The picture that each release's notes open with: what the release brings and how it held, in figures.
`tools/release-picture.py` draws it from the `figures.json` beside it, light and dark, wide and narrow.

| release | what its picture says |
|---|---|
| [1.0.0-beta.2](https://github.com/AbdelmonemAwad/os-xgs-npu/releases/tag/v1.0.0-beta.2) | 26,022,453 connections in two half hours with the Intrusion Detection in IPS mode, and no front port stopped; one upload with every packet inspected at 646 Mbit/s on the XGS 3300 instead of 188, and at 565 on the XGS 136 instead of 278; the Intrusion Detection sees all 30 seconds of a UDP stream that a rule with Divert-to hands to it, where it had seen 4; a stream follows a machine to another port of its bridge within 1.1 s on the XGS 136 and 1.0 s on the XGS 3300, where it had not followed at all; six drivers broken on purpose, three on each appliance: each time the appliance itself put the last good one back, and the front ports were up after 1 to 22 minutes; 35 pages of user guide, one for every page that the project and its plugins add to the web interface, each in English and in Arabic |

## The README's drawings

| image | used on |
|---|---|
| [banner-dark.svg](readme/banner-dark.svg) | *no page yet* |
| [banner-light.svg](readme/banner-light.svg) | *no page yet* |
| [contributors-dark.svg](readme/contributors-dark.svg) | [README.md](../../README.md) |
| [contributors-light.svg](readme/contributors-light.svg) | [README.md](../../README.md) |
| [contributors-narrow-dark.svg](readme/contributors-narrow-dark.svg) | [README.md](../../README.md) |
| [contributors-narrow-light.svg](readme/contributors-narrow-light.svg) | [README.md](../../README.md) |
| [life-dark.svg](readme/life-dark.svg) | [README.md](../../README.md) |
| [life-light.svg](readme/life-light.svg) | [README.md](../../README.md) |
| [life-narrow-dark.svg](readme/life-narrow-dark.svg) | [README.md](../../README.md) |
| [life-narrow-light.svg](readme/life-narrow-light.svg) | [README.md](../../README.md) |
| [notice-dark.svg](readme/notice-dark.svg) | [2026-10-25-update-opnsense-php2shell.md](../../website/news/2026-10-25-update-opnsense-php2shell.md), [2026-11-07-update-once-signed-releases.md](../../website/news/2026-11-07-update-once-signed-releases.md) |
| [notice-light.svg](readme/notice-light.svg) | [2026-10-25-update-opnsense-php2shell.md](../../website/news/2026-10-25-update-opnsense-php2shell.md), [2026-11-07-update-once-signed-releases.md](../../website/news/2026-11-07-update-once-signed-releases.md) |
| [sponsor-dark.svg](readme/sponsor-dark.svg) | [README.md](../../README.md) |
| [sponsor-light.svg](readme/sponsor-light.svg) | [README.md](../../README.md) |
| [sponsor-narrow-dark.svg](readme/sponsor-narrow-dark.svg) | [README.md](../../README.md) |
| [sponsor-narrow-light.svg](readme/sponsor-narrow-light.svg) | [README.md](../../README.md) |
| [status-dark.svg](readme/status-dark.svg) | *no page yet* |
| [status-light.svg](readme/status-light.svg) | *no page yet* |
| [thanks-dark.svg](readme/thanks-dark.svg) | [README.md](../../README.md) |
| [thanks-light.svg](readme/thanks-light.svg) | [README.md](../../README.md) |
| [thanks-narrow-dark.svg](readme/thanks-narrow-dark.svg) | [README.md](../../README.md) |
| [thanks-narrow-light.svg](readme/thanks-narrow-light.svg) | [README.md](../../README.md) |

## Not on any page yet

Kept for a page that will use them - or for the wiki, which links here:

- [hardware/xg330/xg330-front.jpg](hardware/xg330/xg330-front.jpg)
- [measurements/release-check-2026-11-03/96-971-reporter-three-boxes.png](measurements/release-check-2026-11-03/96-971-reporter-three-boxes.png)
- [measurements/release-check-2026-12-31/poster-dark.png](measurements/release-check-2026-12-31/poster-dark.png)
- [measurements/release-check-2026-12-31/poster-dark.svg](measurements/release-check-2026-12-31/poster-dark.svg)
- [measurements/release-check-2026-12-31/poster-light.png](measurements/release-check-2026-12-31/poster-light.png)
- [measurements/release-check-2026-12-31/poster-light.svg](measurements/release-check-2026-12-31/poster-light.svg)
- [measurements/release-check-2026-12-31/poster-narrow-dark.svg](measurements/release-check-2026-12-31/poster-narrow-dark.svg)
- [measurements/release-check-2026-12-31/poster-narrow-light.svg](measurements/release-check-2026-12-31/poster-narrow-light.svg)
- [readme/banner-dark.svg](readme/banner-dark.svg)
- [readme/banner-light.svg](readme/banner-light.svg)
- [readme/status-dark.svg](readme/status-dark.svg)
- [readme/status-light.svg](readme/status-light.svg)
