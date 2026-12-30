<!-- reviewed: 2026-12-29 -->
# Before you install

Everything to know before OPNsense goes onto a Sophos XGS with this project, on one page.

## 1. Two updates every appliance needs once

- **os-xgs-npu 0.1.0-alpha.15 or later** (2026-11-07), the first release that is signed, and checked before
  it is installed. [How to check yours](https://npuforge.org/news/update-once-signed-releases/).
- **OPNsense 26.7.8 or later**, which closes PHP2Shell (2026-10-21) - on a test appliance too, and right after
  installing a ready-made image, which starts from an older OPNsense.
  [What PHP2Shell is](https://npuforge.org/news/update-opnsense-php2shell/).

Both, step by step: [updating](updating.md).

## 2. The vendor version it ran last

The coprocessor keeps the software that the appliance's last vendor install put there, and installing
OPNsense leaves it as it is.

| last vendor version | with this project |
|---|---|
| 21 or 22 | best: the most stable |
| 23 | supported |
| 19.5 | handled as version 21 ([#1397](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1397), [#1237](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1237)) |
| 19.0 or 20 | not supported yet ([#1303](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1303)): install vendor version 21 or 22 once, before the image |

More: [which vendor version it ran last](step-by-step.md#which-vendor-version-it-ran-last).

## 3. MGMT on a subnet of its own

Leave MGMT on its default address, 192.168.100.1/24. Never give it an address in LAN's subnet, and never put
it in a bridge with the front ports: the interface set up last would answer nothing
([measured](../measurements/subnets-check-2026-10-31.md)). Several front ports in one network are one bridge,
the address on the bridge. [Why, and the rest](installing.md#the-first-boot-assigns-the-front-ports).

## 4. Your appliance, your decision

Nothing here carries a warranty of any kind, and no one else is answerable for what it does to your hardware,
your network or your data. If you load it, that decision and its consequences are yours. Try a release on an
appliance you can reach before you trust it with a network you depend on.

## 5. Official source and licence

os-xgs-npu and its plugins are developed and tested by Abdelmonem Awad. Reusing the code is welcome under its
BSD-2-Clause licence: the copyright notice, the licence text and its disclaimer stay with every copy, and with
every work made from it or from any part of it. Builds from other sources are not tested by this project, and a
modified kernel driver can stop an appliance or damage its data: install only this project's signed releases.
[The full notice](https://npuforge.org/notice/).

## 6. What is not complete yet

The main part of the work is done, and what is left arrives as updates. Completion, weighed by each family's
table: [**XGS 3300: 96.9%**](../families/octeon-tx-reference.md#where-this-stands) and
[**XGS 136: 95.5%**](../families/armada.md#where-this-stands). What each still lacks is on
[parity.md](../families/parity.md), and why the figures went down on 2026-10-22 and came back is in
[the discoveries of that day](../findings/discoveries-2026-10-22.md).

The other supported models have not been run here yet, and owners run most of them: the
[table of models](https://npuforge.org/devices/) says which, with a link to what each owner wrote.
Appliances of these models will be bought to test on; until then, each one marked untested is confirmed or
corrected by its first owner's report.
