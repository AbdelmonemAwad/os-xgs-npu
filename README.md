<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="https://npuforge.org/readme/top/os-xgs-npu-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="https://npuforge.org/readme/top/os-xgs-npu-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://npuforge.org/readme/top/os-xgs-npu-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://npuforge.org/readme/top/os-xgs-npu-narrow-light.svg">
  <img src="https://npuforge.org/readme/top/os-xgs-npu-light.svg" alt="os-xgs-npu turns two, December 2024 to December 2026. It began with one Sophos XGS 136, taken apart on the day it arrived. Thank you to everyone who tested, reported and contributed. Happy New Year 2027." width="100%">
</picture>

<p align="center">⚠️ <a href="docs/guide/before-you-install.md"><b>Before you install</b></a>: two required updates &middot; no warranty &middot; official source and licence</p>

<p align="center">
  <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/actions/workflows/checks.yml"><img alt="checks: syntax, nothing private, docs" src="https://github.com/AbdelmonemAwad/os-xgs-npu/actions/workflows/checks.yml/badge.svg"></a>
  <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/actions/workflows/upstream.yml"><img alt="upstream: watches for a new OPNsense release" src="https://github.com/AbdelmonemAwad/os-xgs-npu/actions/workflows/upstream.yml/badge.svg"></a>
  <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/actions/workflows/docs-review.yml"><img alt="docs review: pages past their review date" src="https://github.com/AbdelmonemAwad/os-xgs-npu/actions/workflows/docs-review.yml/badge.svg"></a>
  <a href="https://www.bestpractices.dev/projects/16202"><img alt="OpenSSF Best Practices: passing" src="https://www.bestpractices.dev/projects/16202/badge"></a>
  <br>
  <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/releases"><img alt="the newest release; beta while the number says so" src="https://img.shields.io/github/v/release/AbdelmonemAwad/os-xgs-npu?include_prereleases&amp;sort=semver&amp;style=flat-square&amp;label=release&amp;color=8250df"></a>
  <a href="CHANGELOG.md"><img alt="changelog: written from the commits" src="https://img.shields.io/badge/changelog-from%20the%20commits-8250df.svg?style=flat-square"></a>
  <a href="LICENSE"><img alt="licence: BSD-2-Clause" src="https://img.shields.io/badge/licence-BSD--2--Clause-blue.svg?style=flat-square"></a>
  <a href="docs/families/parity.md"><img alt="status: beta, being completed" src="https://img.shields.io/badge/status-beta%2C%20being%20completed-yellow.svg?style=flat-square"></a>
  <a href="docs/guide/families-and-hardware.md#-families"><img alt="families: 2 of 6 with hardware" src="https://img.shields.io/badge/families-2%20of%206%20with%20hardware-555555.svg?style=flat-square"></a>
  <a href="docs/families/README.md"><img alt="platforms: U-Boot for all 9" src="https://img.shields.io/badge/platforms-U--Boot%20for%20all%209-555555.svg?style=flat-square"></a>
  <a href="contrib/"><img alt="drivers: npuep and octep" src="https://img.shields.io/badge/drivers-npuep%20%2B%20octep-555555.svg?style=flat-square"></a>
  <a href="docs/guide/updating.md"><img alt="kernel modules: signed and prebuilt for every kernel of 26.7, else built on the appliance" src="https://img.shields.io/badge/kernel%20modules-signed%20prebuilt%20%C2%B7%20else%20built%20on%20the%20appliance-555555.svg?style=flat-square"></a>
</p>

Install OPNsense on a Sophos XGS and it boots to a working firewall with **no network interfaces at
all**. The appliance looks like one computer and is two: an x86 host, and a coprocessor behind a PCIe
endpoint that owns every front port. Sophos ships drivers for its own operating system and for Linux
only, so when support lapses the usual verdict on the hardware is e-waste.

**os-xgs-npu** is a pair of FreeBSD kernel modules, written against registers no vendor documents, and
an OPNsense plugin around them. They hand the front ports back - and then hand the coprocessor the
firewall's own connections and IPsec associations, so its fast path forwards them without the host.
Two of the six coprocessor families answer now, on silicon that shares nothing.

**Good hardware, a second life.** That is one of this project's goals. The United Nations counted 62 million
tonnes of electronic waste in 2022, and only 22.3% of it is documented as properly collected and recycled
([Global E-waste Monitor 2024](https://ewastemonitor.info/the-global-e-waste-monitor-2024/), ITU and UNITAR). An
appliance that goes back to work stays out of that pile, and no new one has to be made in its place, with the
materials and the emissions that takes.

<p align="center">
<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="docs/images/readme/life-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="docs/images/readme/life-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/life-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/readme/life-narrow-light.svg">
  <img src="docs/images/readme/life-light.svg" alt="Good hardware, a second life: one of the project’s goals. The United Nations counted 62 million tonnes of electronic waste in 2022, 22.3% of it documented as properly collected and recycled. An XGS 136 that was retired goes back to work, running OPNsense, and stays out of that pile. Source: Global E-waste Monitor 2024, ITU and UNITAR" width="100%">
</picture>
</p>

<p align="center">
  <a href="https://ewastemonitor.info/the-global-e-waste-monitor-2024/"><img alt="electronic waste in 2022: 62 million tonnes" src="https://img.shields.io/badge/e--waste%202022-62%20million%20tonnes-555555.svg?style=flat-square"></a>
  <a href="https://ewastemonitor.info/the-global-e-waste-monitor-2024/"><img alt="documented as properly collected and recycled: 22.3%" src="https://img.shields.io/badge/documented%20as%20recycled-22.3%25-yellow.svg?style=flat-square"></a>
<!-- models back at work: written by tools/devices-table.py -->
  <a href="#every-model"><img alt="models back at work: 11" src="https://img.shields.io/badge/models%20back%20at%20work-11-2ea44f.svg?style=flat-square"></a>
<!-- /models back at work -->
</p>

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="https://npuforge.org/readme/status-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="https://npuforge.org/readme/status-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://npuforge.org/readme/status-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://npuforge.org/readme/status-narrow-light.svg">
  <img src="https://npuforge.org/readme/status-light.svg" alt="os-xgs-npu status: the stage it is at, one card per appliance with what has been tested and measured on it and its weighted completion, where the other families stand, and the figures that keep it honest" width="100%">
</picture>

<p align="center"><b>Contents:</b> <a href="#at-a-glance">At a glance</a> &middot; <a href="#pages">Pages</a> &middot; <a href="#families">Families</a> &middot; <a href="#getting-it-onto-an-appliance">Getting it onto an appliance</a> &middot; <a href="#measured">Measured</a> &middot; <a href="#documentation">Documentation</a> &middot; <a href="#forms">Forms</a> &middot; <a href="#contributors">Contributors</a> &middot; <a href="#licence">Licence</a><br>
<b>Also:</b> <a href="https://npuforge.org"><b>npuforge.org</b>, the site</a> &middot; <a href="docs/README.md">the documentation</a> &middot; <a href="docs/images/README.md">every image</a> &middot; <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/wiki">the wiki</a> &middot; <a href="https://www.youtube.com/@npuforge">videos on YouTube</a> &middot; <a href="CHANGELOG.md">what changed</a></p>

## At a glance

- **Two families, every front port.** The XGS 3300 (OCTEON TX) has all twelve and its expansion module's; the
  XGS 136 (ARMADA) all fourteen - each an ordinary FreeBSD interface.
- **pf decides, the coprocessor forwards.** IPv4 with its translation, IPv6, bridged and VLAN connections in
  hardware; a block list or a listed TLS fingerprint cuts them ([block list](docs/measurements/lists-cut-2026-10-19.md),
  [JA4](docs/measurements/ja4-cut-2026-10-19.md)).
- **An IPS and the offload together, as an experiment.** **Inspect, then hardware**: 941 Mbit/s on the XGS 136,
  3.98 Gbit/s on the XGS 3300 ([measured](docs/measurements/inspect-2026-10-23.md#the-setting-and-the-intrusion-detection-service)).
- **Captive Portal clients in hardware.** A portal session's connections run in hardware, and a logout or a timeout
  takes them out at once ([measured on both](docs/measurements/cp-hardware-2026-10-24.md)).
- **Nothing leaves an appliance unless its owner chooses.** Problem reports wait for their Send, and the appliance
  is not counted until its owner says so ([problem-reports.md](docs/problem-reports.md#the-owner-decides)).
- **IPsec in the coprocessor's engine.** AES-GCM, AES-CBC with an HMAC, NAT traversal, IPv6 inside and out.
- **An OPNsense update keeps the front ports.** The driver module follows a new kernel before the reboot
  ([measured on the second XGS 3300](docs/measurements/xgs3300.md#a-kernel-update-must-not-cost-the-front-ports)).
- **The boot as eight stages on the console**, each with PASS or FAIL and its time, every line kept in
  **XGS: Boot Records** ([measured on both](docs/measurements/boot-screen-2026-12-18.md)).
- **It installs like part of OPNsense.** One section of the menu, every page in Arabic and English, the front ports
  assigned at the first boot, updates from this repository.
- **Kept honest.** Every figure is on a page with how it was taken and a photograph of the run
  ([the-road.md](docs/the-road.md)).

Each point at full length, with every measurement: [docs/guide/what-works.md](docs/guide/what-works.md#at-a-glance-in-full).

<p>
<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="docs/images/readme/thanks-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="docs/images/readme/thanks-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/thanks-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/readme/thanks-narrow-light.svg">
  <img src="docs/images/readme/thanks-light.svg" alt="With thanks to the OPNsense project and Deciso, for OPNsense itself, the open firewall this whole project is built on, and for the openness and advice they have given it along the way. os-xgs-npu is an independent project, not affiliated with or endorsed by OPNsense, Deciso or Sophos." width="100%">
</picture>
</p>

<p>
<a href="https://www.holistec.co.nz"><picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="docs/images/readme/sponsor-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="docs/images/readme/sponsor-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/sponsor-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/readme/sponsor-narrow-light.svg">
  <img src="docs/images/readme/sponsor-light.svg" alt="Proudly sponsored by Holistec Systems (www.holistec.co.nz) - mike@holistec.co.nz" width="100%">
</picture></a>
</p>

## Pages

<p>
<a href="docs/guide/the-pages.md"><picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="https://npuforge.org/readme/tour/os-xgs-npu-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="https://npuforge.org/readme/tour/os-xgs-npu-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://npuforge.org/readme/tour/os-xgs-npu-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://npuforge.org/readme/tour/os-xgs-npu-narrow-light.svg">
  <img src="https://npuforge.org/readme/tour/os-xgs-npu-light.svg" alt="XGS in OPNsense on an XGS 3300: the Overview with its tabs, Ports, IPsec, Offloaded Flows, Updates and Boot Records, one after the other, and under each page what was measured with 1.0.0-beta.1: 38,572,883 connections in two half hours, 926,825 of them in hardware, a stopped coprocessor taken up in 87 s, thousands of connections ended at one moment and every client told within 0.31 s, 919 Mbit/s over PPPoE, an update in 71 s" width="100%">
</picture></a>
</p>

**The XGS section** on the second XGS 3300 with the lab's own connections running through it, and under each page what
was measured with 1.0.0-beta.1 on the lab's two appliances. Fourteen of the fifteen pages of the section (Coprocessor
Ping is not described yet), the dashboard and the pages of the twenty-two plugins built so far, each with what it is for:
**[docs/guide/the-pages.md](docs/guide/the-pages.md)**.

**How to use each page, step by step:** the [user guide](docs/manual/README.md), with numbers on its pictures; in
[Arabic](https://npuforge.org/ar/manual/) too.

## Families

| family | coprocessor | boards | driver | hardware here | state |
|---|---|---|---|---|---|
| [ARMADA](docs/families/armada.md) | Marvell CN913x, `11ab:7080` | AMDA0200 XGS 87/107, AMDA0201 XGS 126/136, AMDA0208 XGS 116, AMDA0224 XGS 138 | `npuep` | **XGS 136** | all 14 front ports, flow and IPsec offload |
| [OCTEON TX](docs/families/octeon-tx.md) | Cavium CN83xx, `177d:a300` | AMDA0202 XGS 2100/2300/3100/3300 | `octep` | **XGS 3300** | all 12 front ports and the module's, flow and IPsec offload |
| [OCTEON TX2](docs/families/octeon-tx2.md) | `177d:b200` | AMDA0203 XGS 4300/4500, AMDA0204 XGS 5500/6500, AMDA0228 XGS 5580, AMDA0225 XGS 6580; board not known: XGS 4380/4580/5510/6510 | being written, in no release | in the lab | described from the vendor's binaries; named, nothing installed |
| [OCTEON TX2 98XX](docs/families/octeon-tx2-98xx.md) | `177d:b100` | AMDA0205 XGS 7500/8500, AMDA0226 XGS 7580 | none | no | described from the vendor's binaries; named, nothing installed |
| [TOPAZ](docs/families/topaz.md) | none | AMDA0220 XGS 88, AMDA0221 XGS 108, AMDA0222 XGS 118, AMDA0223 XGS 128 | none | no | no coprocessor: the host's own Intel I226 controllers; named, nothing installed |
| [GR](docs/families/gr.md) | none | AMDA0004 XGS 2180/2380/3180/3380 | none | no | no coprocessor: the host processor's own Intel switch, FreeBSD support not known; named, nothing installed |

<!-- devices: written by tools/devices-table.py -->

### Every model

The two families with a driver, model by model - the table the drivers and the first boot read ([`models.py`](src/opnsense/scripts/xgs/models.py), [front-ports-by-model.md](docs/families/front-ports-by-model.md)). **Run here** is an appliance this project has been run on. **Run by an owner** is a model whose owner runs one with this project and has said so, where the link leads. Every other model is **added, untested**: from the vendor's board files and device trees, with nobody's word yet that it runs. Neither of the two is in this project's lab: each installs, its status page says so, and its first boot checks its ports against what its coprocessor reports ([portcheck.py](src/opnsense/scripts/xgs/portcheck.py)). **Each model has a page on the site** - its ports drawn where they sit, the board drawn, every port's path, the vendor's figures - [every model on npuforge.org](https://npuforge.org/devices/).

| model | family | board | coprocessor | front ports | state |
|---|---|---|---|---|---|
| [XGS 87, 87w](https://npuforge.org/devices/xgs-87/) | ARMADA | `AMDA0200-0001, 0002` | CN9130 | 5: 4 RJ45, 1 SFP | run by an owner ([#1204](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204)); 87w: added, untested |
| [XGS 107, 107w](https://npuforge.org/devices/xgs-107/) | ARMADA | `AMDA0200-0003, 0004` | CN9130 | 9: 8 RJ45, 1 SFP | run by owners ([#1159](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1159), 107w [#952](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/952)) |
| [XGS 116, 116w](https://npuforge.org/devices/xgs-116/) | ARMADA | `AMDA0208-0001, 0002` | CN9131 | 9: 8 RJ45, 1 SFP | run by owners ([#1037](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1037), 116w [#1549](https://github.com/AbdelmonemAwad/os-xgs-npu/discussions/1549)) |
| [XGS 126, 126w](https://npuforge.org/devices/xgs-126/) | ARMADA | `AMDA0201-0001, 0002` | CN9131 | 14: 12 RJ45, 2 SFP | run by an owner ([#729](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/729)); 126w: added, untested |
| [**XGS 136**, 136w](https://npuforge.org/devices/xgs-136/) | ARMADA | `AMDA0201-0003, 0004` | CN9131 | 14: 12 RJ45, 2 SFP | **run here** (136w: added, untested) |
| [XGS 138](https://npuforge.org/devices/xgs-138/) | ARMADA | `AMDA0224-0001` | CN9131 | 8: 6 RJ45, 2 SFP+ | added, untested |
| [XGS 2100](https://npuforge.org/devices/xgs-2100/) | OCTEON TX | `AMDA0202-0001` | CN8360 | 10: 8 RJ45, 2 SFP | run by an owner ([#1193](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1193)) |
| [XGS 2300](https://npuforge.org/devices/xgs-2300/) | OCTEON TX | `AMDA0202-0002` | CN8360 | 10: 8 RJ45, 2 SFP | run by an owner ([#972](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/972)) |
| [XGS 3100](https://npuforge.org/devices/xgs-3100/) | OCTEON TX | `AMDA0202-0003` | CN8365 | 12: 8 RJ45, 2 SFP, 2 SFP+ | run by an owner ([#929](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/929)) |
| [**XGS 3300**](https://npuforge.org/devices/xgs-3300/) | OCTEON TX | `AMDA0202-0004` | CN8365 | 12: 8 RJ45, 2 SFP, 2 SFP+ | **run here** |

Every other model of the range - sixteen with a page, five waiting for one: [families-and-hardware.md](docs/guide/families-and-hardware.md#every-other-model) · [npuforge.org/devices](https://npuforge.org/devices/).

<!-- /devices -->

What has run on which board, and why there are two drivers and not one with a switch in it, is in
[the families page](docs/guide/families-and-hardware.md). **What one appliance has and the other does
not** - the same features listed for both, so every gap shows - is [parity.md](docs/families/parity.md).

## Getting it onto an appliance

Two roads, for two kinds of reader. Most people want a firewall: take the image. Those who want to
read, build and change the drivers themselves take the files.

### 💿 Ready-made image - for most people

<table>
<tr>
<td width="62%" valign="top">

**[Download a ready image](https://npuforge.org/build/)** - four are published with each main release,
the console at 38400 baud (the vendor's speed) or 115200 (OPNsense's), each with the front
panel plugin and without it - or, on the same page, choose the OPNsense release, the console speed,
the driver and the front panel, and the build hands you one of your own. Either is the
**XGS image - based on OPNsense 26.7, with os-xgs-npu preinstalled**, verified, with this project's
**newest release**, its plugins, the Arabic translation and the right-to-left layout already inside -
a ready image, the newest of the day it was published; XGS: Updates brings what came after it.

**Vendor version it ran last: 21 or 22.** 19.0 and 20 are not supported yet
([which one it ran](docs/guide/step-by-step.md#which-vendor-version-it-ran-last)).

Write it to a USB stick, boot the appliance from it and install to the disk. At the first boot from
the disk a thirty-second countdown on the console assigns the front ports by the names on the chassis:
**WAN** on Port2 (XGS 3300, XGS 87) or Port1 (XGS 136), every other front port in one bridge as **LAN** on
192.168.1.1, and the management port, where there is one, as **MGMT** on 192.168.100.1.

**MGMT stays on a subnet of its own**, never in a bridge with the front ports
([why](docs/guide/installing.md#the-first-boot-assigns-the-front-ports)).

From then on, **XGS - Updates** brings each new release.

**Never done this before?** [Installing, step by step](docs/guide/step-by-step.md) goes from nothing to
the first sign-in in order, with a picture for each step: the ready image, or the copy of the builder
and the build, then the USB stick, the console, the installer and the web interface.

</td>
<td width="38%" valign="top">

**The builder:** [xgs-image-builder](https://github.com/AbdelmonemAwad/xgs-image-builder) - its own
repository, its build page - [on npuforge.org](https://npuforge.org/build/) since 2026-11-01 - its
[ready images](https://github.com/AbdelmonemAwad/xgs-image-builder/releases/latest), and the
install steps, one by one.

**Tested:** an image built there installed on an XGS 3300 on 2026-10-16, which assigned its own front
ports at its first boot; and on an XGS 136 on 2026-10-21, its front ports up at the first boot, then
updated to OPNsense 26.7.7 from the GUI and its earlier configuration restored
([measured](docs/measurements/image-136-2026-10-21.md)). Burn an image and boot it before you rely on it.

</td>
</tr>
</table>

<a name="-experimental"></a>

### 🛠 For experts - files, directly

This road is for those who want to work on the drivers themselves. They are FreeBSD kernel modules
that drive an undocumented coprocessor, written from the outside with no vendor support on any
operating system, and a mistake in one can stop an appliance until it is power-cycled by hand - which
has happened here, more than once, during development. So it asks a little more than the image does:
**a serial console, an appliance you can reach, the source read before it is loaded, and a way to
reinstall.**

One installer reads the board's assembly number and installs only that board's pieces, on every board
of the ARMADA and OCTEON TX families - one this project has not been run on as research and development,
untested, which it says first; any other board gets nothing. The kernel module is built on the
appliance against the running kernel's own sources and stamped with it.

```sh
git clone https://github.com/AbdelmonemAwad/os-xgs-npu
cd os-xgs-npu
./install/install.sh
```

Then **XGS** in the menu: the fifteen pages of the XGS section
([the-pages.md](docs/guide/the-pages.md)), explained step by step in the
[user guide](docs/manual/README.md). Updates come from the [releases](https://github.com/AbdelmonemAwad/os-xgs-npu/releases),
not from every change merged. Everything about installing, the boot hooks, the pages, updating
and the first boot is in [docs/guide/installing.md](docs/guide/installing.md) - read its note on DNS
before blaming the driver for a network with no internet.

## Measured

Every badge links to the page that holds its number, and the page names the module build. One row is one feature, the same on both appliances, so what one has and the other does not shows in the row - the rows follow [parity.md](docs/families/parity.md).

<table>
<tr>
<th width="14%"></th>
<th width="43%">XGS 136 &nbsp;&middot;&nbsp; ARMADA CN913x &nbsp;&middot;&nbsp; <code>contrib/npuep</code></th>
<th width="43%">XGS 3300 &nbsp;&middot;&nbsp; OCTEON TX CN83xx &nbsp;&middot;&nbsp; <code>contrib/octep</code></th>
</tr>
<tr>
<td rowspan="9" valign="top"><b>platform</b></td>
<td><a href="docs/guide/what-works.md"><img alt="XGS 136: 14 of 14 front ports" src="https://img.shields.io/badge/XGS%20136%20(AMDA0201)-14%2F14%20front%20ports-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/families/octeon-tx.md"><img alt="XGS 3300: 12 of 12 front ports" src="https://img.shields.io/badge/XGS%203300%20(AMDA0202)-12%2F12%20front%20ports-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="compat.json"><img alt="OPNsense 26.7.11" src="https://img.shields.io/badge/OPNsense-26.7.11-d94f00.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300.md#the-machine"><img alt="OPNsense 26.7.11" src="https://img.shields.io/badge/OPNsense-26.7.11-d94f00.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="compat.json"><img alt="FreeBSD 15.1-RELEASE-p8" src="https://img.shields.io/badge/FreeBSD-15.1--RELEASE--p8-ab2b28.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300.md#the-machine"><img alt="FreeBSD 15.1-RELEASE-p8" src="https://img.shields.io/badge/FreeBSD-15.1--RELEASE--p8-ab2b28.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/families/armada.md#building-and-running-it"><img alt="kernel 26.7-n284369, followed across the update" src="https://img.shields.io/badge/kernel-26.7--n284369%20followed-6e5494.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300.md#a-kernel-update-must-not-cost-the-front-ports"><img alt="kernel 26.7-n284369, its module built for it" src="https://img.shields.io/badge/kernel-26.7--n284369%20module%20built%20for%20it-6e5494.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/families/armada.md#the-coprocessor-from-the-host"><img alt="coprocessor: console, tools, switch read from the host" src="https://img.shields.io/badge/coprocessor-console%20%C2%B7%20tools%20%C2%B7%20switch%20read-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/families/octeon-tx-peripherals.md#the-cpld-is-driven-now-and-it-was-holding-two-ports-dark"><img alt="coprocessor: its CPLD driven and its sensors read from the host" src="https://img.shields.io/badge/coprocessor-CPLD%20and%20sensors%20from%20the%20host-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/families/parity.md#the-table"><img alt="first boot: the front ports assigned by the names on the chassis" src="https://img.shields.io/badge/first%20boot-ports%20assigned%20by%20the%20chassis%20names-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/families/parity.md#the-table"><img alt="first boot: the front ports assigned by the names on the chassis" src="https://img.shields.io/badge/first%20boot-ports%20assigned%20by%20the%20chassis%20names-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/guide/updating.md"><img alt="updated to v0.1.0-alpha.2 from its own Updates page in 16 seconds; the driver it built was the one running" src="https://img.shields.io/badge/updates-from%20the%20page%2C%2016%20s%2C%20no%20reboot%20needed-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/guide/updating.md"><img alt="updated to v0.1.0-alpha.2 from its own Updates page in 17 seconds, then rebooted onto the new driver" src="https://img.shields.io/badge/updates-from%20the%20page%2C%2017%20s%2C%20then%20a%20reboot-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/problem-reports.md"><img alt="problem reports: sent to GitHub only when the owner chooses, without addresses or serials" src="https://img.shields.io/badge/problem%20reports-sent%20only%20when%20you%20choose%2C%20without%20addresses-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/problem-reports.md"><img alt="problem reports: sent to GitHub only when the owner chooses, without addresses or serials" src="https://img.shields.io/badge/problem%20reports-sent%20only%20when%20you%20choose%2C%20without%20addresses-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/image-136-2026-10-21.md"><img alt="an image from the builder: built, installed and booted on an XGS 136, then updated and its configuration restored" src="https://img.shields.io/badge/image-built%20and%20booted-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/families/parity.md#the-table"><img alt="an image from the builder: built, installed and booted on an XGS 3300" src="https://img.shields.io/badge/image-built%20and%20booted-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td rowspan="4" valign="top"><b>ports</b></td>
<td><a href="docs/measurements/mtu-2026-10-17.md#the-xgs-136-over-the-gigabit-link"><img alt="MTU 9000 through both switch chips: one stream 989 Mbit/s clear, 982 through the IPsec tunnel" src="https://img.shields.io/badge/MTU%209000-989%20clear%20%C2%B7%20982%20IPsec%20Mbit%2Fs-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300.md#the-mtu-from-72-to-9000-on-the-spot"><img alt="MTU: 72 to 9,000 per port, on the spot" src="https://img.shields.io/badge/MTU-72%20to%209%2C000%20per%20port-brightgreen.svg?style=flat-square"></a><br><a href="docs/measurements/mtu-2026-10-17.md"><img alt="jumbo frames through the switch chip: 10,240 bytes, written at every boot on the XGS 3300, set from each port's MTU by the network agent on the XGS 136" src="https://img.shields.io/badge/switch%20ports-jumbo%2010%2C240%3A%203300%20at%20boot%2C%20136%20by%20MTU-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/cage-medium-2026-10-19.md"><img alt="transceivers: two copper SFP-GE-T modules read on the coprocessor; the port reports 1000baseT, from the module" src="https://img.shields.io/badge/transceivers-copper%20SFP--GE--T%20x2%20%C2%B7%201000baseT-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/cage-medium-2026-10-19.md"><img alt="transceivers: seven modules read on the coprocessor with their diagnostics; each port reports its module's medium" src="https://img.shields.io/badge/transceivers-7%20modules%20%C2%B7%20diagnostics%20%C2%B7%2010Gbase--T%20or%20--SR-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/families/parity.md#the-table"><img alt="expansion bay: the host's, for a modem or Wi-Fi - no coprocessor ports" src="https://img.shields.io/badge/expansion%20bay-host--side%3A%20modem%20or%20Wi--Fi-inactive.svg?style=flat-square"></a></td>
<td><a href="docs/octep/expansion-modules.md"><img alt="expansion module: 4x10G, ports A1 to A4" src="https://img.shields.io/badge/expansion%20module-4x10G%2C%20ports%20A1%20to%20A4-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/families/parity.md#the-table"><img alt="port identify light: blinks" src="https://img.shields.io/badge/identify%20light-blinks-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/families/parity.md#the-table"><img alt="port identify light: blinks" src="https://img.shields.io/badge/identify%20light-blinks-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td rowspan="4" valign="top"><b>data path</b></td>
<td><a href="docs/findings/a-hundred-polls-a-second-on-the-armada.md"><img alt="host receive: one TCP stream 773 Mbit/s in and 934 out, was 18.3 and 347 with a 10 ms poll; issue 415" src="https://img.shields.io/badge/host%20receive-773%20in%20%C2%B7%20934%20out%20Mbit%2Fs%20(was%2018)%20%C2%B7%20%23415-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300.md#the-clear-text-path-at-a-gigabit-through-the-host-and-with-the-flow-table"><img alt="host path: 957 / 964 Mbit/s plain, four streams" src="https://img.shields.io/badge/host%20path-957%20%2F%20964%20Mbit%2Fs%20plain%2C%20four%20streams-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/rx-msix-136-2026-10-20.md"><img alt="receive: on coprocessor doorbells, a poll under them, on by default since 2026-10-20" src="https://img.shields.io/badge/receive-coprocessor%20doorbells-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/families/parity.md#the-table"><img alt="receive: an interrupt per ring" src="https://img.shields.io/badge/receive-an%20interrupt%20per%20ring-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/ipv6-and-queues-2026-10-18.md#the-xgs-136s-four-transmit-queues"><img alt="transmit: four queues in use, 941 Mbit/s, the link full" src="https://img.shields.io/badge/transmit-4%20queues%20in%20use%20%C2%B7%20941%20Mbit%2Fs-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/families/parity.md#the-table"><img alt="transmit: seven rings beside the first" src="https://img.shields.io/badge/transmit-seven%20rings%20beside%20the%20first-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/families/parity.md#the-table"><img alt="without a copy per frame: not yet, a copy each way" src="https://img.shields.io/badge/a%20copy%20per%20frame-still%20made%20each%20way-lightgrey.svg?style=flat-square"></a></td>
<td><a href="docs/families/parity.md#the-table"><img alt="without a copy per frame: not yet, a copy each way" src="https://img.shields.io/badge/a%20copy%20per%20frame-still%20made%20each%20way-lightgrey.svg?style=flat-square"></a></td>
</tr>
<tr>
<td rowspan="12" valign="top"><b>flow offload</b></td>
<td><a href="docs/measurements/xgs136-hardware-2026-10-18.md"><img alt="flow offload: a connection in hardware at 941 Mbit/s with the host's CPUs at 0.4 per cent, translated LAN to WAN too" src="https://img.shields.io/badge/flow%20offload-941%20Mbit%2Fs%20in%20hardware%20%C2%B7%20CPU%200.4%20%25%20%C2%B7%20NAT-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300.md#the-clear-text-path-at-a-gigabit-through-the-host-and-with-the-flow-table"><img alt="flow offload: 99.6 percent of frames in hardware" src="https://img.shields.io/badge/flow%20offload-99.6%20%25%20of%20frames%20in%20hardware-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/families/board-limits.md"><img alt="flow table: 1,195,441 connections, what the host's 8 GB hold of the board's 1,500,000" src="https://img.shields.io/badge/flow%20table-1%2C195%2C441%20connections%20(host%20memory)-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/families/board-limits.md"><img alt="flow table: 2,000,000 connections, the size the board itself states" src="https://img.shields.io/badge/flow%20table-2%2C000%2C000%20connections%20(board%20limit)-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/xgs136-hardware-2026-10-18.md#a-thousand-connections-at-once"><img alt="flow writes: posted on the high-priority ring, not waited for" src="https://img.shields.io/badge/flow%20writes-posted%2C%20no%20wait-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/families/parity.md#the-table"><img alt="flow writes: posted on the high-priority ring, not waited for" src="https://img.shields.io/badge/flow%20writes-posted%2C%20no%20wait-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/xgs136-hardware-2026-10-18.md#ipv6"><img alt="IPv6 flows: 929 and 919 Mbit/s in hardware through the XGS 136" src="https://img.shields.io/badge/IPv6%20flows-929%20%C2%B7%20919%20Mbit%2Fs%20in%20hardware-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/ipv6-and-queues-2026-10-18.md#ipv6-through-the-xgs-3300"><img alt="IPv6 flows: 9.24 and 9.27 Gbit/s, 18 of 18 directions in hardware" src="https://img.shields.io/badge/IPv6%20flows-9.24%20%C2%B7%209.27%20Gbit%2Fs%2C%2018%2F18%20in%20hardware-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/xgs136-giveback-2026-10-19.md"><img alt="a connection given back: revived in place, and held with the host when it keeps coming back - 1,521 retransmissions a minute, was 6,073" src="https://img.shields.io/badge/given%20back-revived%3B%201%2C521%20retransmits%2C%20was%206%2C073-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300.md#three-hours-of-tls-on-the-clear-text-path-with-the-trigger-on-and-then-off"><img alt="give-backs: 6,108 revived in place, 0 refused" src="https://img.shields.io/badge/give--backs-6%2C108%20revived%20%C2%B7%200%20refused-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/findings/the-revision-barrier-on-the-armada.md"><img alt="ruleset reload: every offloaded flow discarded by the revision barrier" src="https://img.shields.io/badge/ruleset%20reload-every%20flow%20discarded%20at%20once-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/octep/ruleset-reload.md"><img alt="ruleset reload: every offloaded flow voided" src="https://img.shields.io/badge/ruleset%20reload-every%20flow%20voided-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/xgs136-hardware-2026-10-18.md#a-thousand-connections-at-once"><img alt="a thousand connections at once: 953 of 1,024 in hardware, the link full at 996 Mbit/s" src="https://img.shields.io/badge/1%2C024%20connections-953%20in%20hardware%20%C2%B7%20996%20Mbit%2Fs-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300-many-2026-10-19.md"><img alt="a thousand connections at once: 1,032 in hardware, the 10 Gbit/s link full at 9,837 Mbit/s, the CPUs 7.8 per cent busy" src="https://img.shields.io/badge/1%2C024%20connections-1%2C032%20in%20hardware%20%C2%B7%209%2C837%20Mbit%2Fs%20%C2%B7%20CPU%207.8%20%25-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/xgs136-counts-2026-10-19.md#the-reader-measured"><img alt="connection counts from the coprocessor: pf's state equal to the wire, 0 packets apart in 1.37 million either way" src="https://img.shields.io/badge/connection%20counts-pf%20%3D%20the%20wire%2C%200%20in%201.37M%20both%20ways-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/hw-counters-2026-10-19.md"><img alt="connection counts from the coprocessor: with pf's, the wire to 14 packets in 2.74 million" src="https://img.shields.io/badge/connection%20counts-coprocessor%20%2B%20pf%20%3D%20the%20wire%2C%2014%20in%202.74M-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/xgs136-counts-2026-10-19.md#the-reader-measured"><img alt="interface counters: hardware traffic added, every frame both ways, the switch's four bytes taken off what comes in" src="https://img.shields.io/badge/interface%20counters-every%20frame%20both%20ways%2C%20switch%20tag%20off-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/hw-counters-2026-10-19.md#added-to-the-interfaces-counters"><img alt="interface counters: hardware traffic counted, the whole stream to 327 packets in 5.1 million" src="https://img.shields.io/badge/interface%20counters-hardware%20traffic%20counted%2C%20327%20in%205.1M-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/flow-dscp-2026-10-24.md#on-the-xgs-136"><img alt="pf's DSCP mark: kept on a connection in hardware, EF arriving as 0xb8 where it arrived as 0x0 before" src="https://img.shields.io/badge/DSCP%20mark-kept%20in%20hardware%2C%20EF%200xb8%20where%20it%20was%200x0-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/flow-dscp-2026-10-24.md"><img alt="pf's DSCP mark: kept on a connection in hardware both ways, EF, AF41 and CS1, the ECN bits as they came" src="https://img.shields.io/badge/DSCP%20mark-kept%20in%20hardware%20both%20ways%2C%20EF%20AF41%20CS1%2C%20ECN%20kept-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/bridged-2026-10-24.md#on-the-xgs-136"><img alt="bridged connections: made in hardware, the host's bridge taking 145,973 frames where it carried 1,933,880" src="https://img.shields.io/badge/bridged%20connections-in%20hardware%2C%20146k%20frames%20through%20the%20host%20for%201.93M-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/bridged-2026-10-24.md"><img alt="bridged connections: made in hardware with their MACs and TTL kept, where they had been sent out of the WAN port" src="https://img.shields.io/badge/bridged%20connections-in%20hardware%2C%20MACs%20and%20TTL%20kept%2C%20not%20out%20of%20the%20WAN-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/vlan-2026-10-24.md#on-the-xgs-136"><img alt="VLAN connections: made in hardware, the XGS 136's processors 0.9 per cent busy where they were 33.1" src="https://img.shields.io/badge/VLAN%20connections-in%20hardware%2C%20CPUs%200.9%20%25%20busy%20where%2033.1%20%25-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/vlan-2026-10-24.md"><img alt="VLAN connections: made in hardware with the tag written, the interrupts at 0.0 per cent where they were 2.9" src="https://img.shields.io/badge/VLAN%20connections-in%20hardware%2C%20tag%20written%2C%20interrupts%200.0%20%25%20where%202.9%20%25-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td rowspan="6" valign="top"><b>security</b></td>
<td><a href="docs/measurements/lists-cut-2026-10-19.md"><img alt="block list: a stream in hardware cut within two seconds of its address being listed" src="https://img.shields.io/badge/block%20list-stream%20cut%20within%202%20s%20of%20listing-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/lists-cut-2026-10-19.md"><img alt="block list: a stream in hardware cut within two seconds of its address being listed" src="https://img.shields.io/badge/block%20list-stream%20cut%20within%202%20s%20of%20listing-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/ja4-cut-2026-10-19.md#on-the-xgs-136"><img alt="TLS fingerprint (JA4): the listed stream cut in hardware at once, the one beside it ran on" src="https://img.shields.io/badge/TLS%20fingerprint%20%28JA4%29-listed%20stream%20cut%2C%20the%20other%20ran%20on-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/ja4-cut-2026-10-19.md"><img alt="TLS fingerprint (JA4): the listed stream cut, the one beside it ran on" src="https://img.shields.io/badge/TLS%20fingerprint%20(JA4)-listed%20stream%20cut%2C%20the%20other%20ran%20on-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/anomaly-2026-10-19.md#on-the-xgs-136"><img alt="unusual traffic: a port scan, an address sweep and a stream in hardware beyond its own normal, each reported within its minute; nothing blocked" src="https://img.shields.io/badge/unusual%20traffic-scan%2C%20sweep%2C%20volume%20reported-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/anomaly-2026-10-19.md"><img alt="unusual traffic: a port scan, an address sweep and a host beyond its own normal, each reported within its minute; nothing blocked" src="https://img.shields.io/badge/unusual%20traffic-scan%2C%20sweep%2C%20volume%20reported-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/dos-probe-2026-10-19.md#on-the-xgs-136"><img alt="an address dropped by the coprocessor's DoS table: not in the XGS 136's firmware either, the three commands not dispatched" src="https://img.shields.io/badge/address%20drop-not%20in%20firmware-lightgrey.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/dos-probe-2026-10-19.md"><img alt="an address dropped by the coprocessor's DoS table: not in its firmware, the three commands not dispatched" src="https://img.shields.io/badge/address%20drop-not%20in%20firmware-lightgrey.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/policy-guard-136-2026-10-20.md"><img alt="a connection an IPsec policy covers: kept out of hardware, and taken out when a tunnel comes to cover it - none of it in the clear, the connection on through the tunnel at 916 Mbit/s" src="https://img.shields.io/badge/IPsec%20policy-covered%20connections%20out%20of%20hardware%2C%20none%20in%20the%20clear-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/policy-guard-136-2026-10-20.md#on-the-xgs-3300"><img alt="a connection an IPsec policy covers: taken out of hardware when a tunnel comes to cover it, none of it in the clear after" src="https://img.shields.io/badge/IPsec%20policy-covered%20connections%20out%20of%20hardware%2C%20none%20in%20the%20clear-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/cp-hardware-2026-10-24.md#the-cases-on-the-xgs-136"><img alt="Captive Portal clients in hardware: a logout takes them out within two seconds; the RADIUS stop 8.87 GB, the driver's count 8.93" src="https://img.shields.io/badge/Captive%20Portal-logout%20out%20of%20hardware%20in%202%20s%2C%20RADIUS%208.87%20GB-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/cp-hardware-2026-10-24.md"><img alt="Captive Portal clients in hardware: the RADIUS stop 38.3 GB, of which ipfw alone counted 87 KB" src="https://img.shields.io/badge/Captive%20Portal-RADIUS%20stop%2038.3%20GB%2C%20ipfw%20alone%2087%20KB-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td rowspan="9" valign="top"><b>IPsec</b></td>
<td><a href="docs/findings/the-engine-encrypts-outbound-esp-on-the-armada.md"><img alt="IPsec offload: AES-GCM both ways in hardware, 20 of 20 in, 10 of 10 out, 10 of 10 forwarded" src="https://img.shields.io/badge/IPsec%20offload-AES--GCM%20both%20ways%20%C2%B7%2020%2F20%20in%20%C2%B7%2010%2F10%20out%20%C2%B7%2010%2F10%20forwarded-brightgreen.svg?style=flat-square"></a><br><a href="docs/findings/the-host-answers-through-the-tunnel-on-the-armada.md"><img alt="receive termination: every decrypted frame terminated, none refused" src="https://img.shields.io/badge/receive%20termination-70%20of%2070%20frames%2C%20none%20refused-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/mtu-2026-10-17.md"><img alt="IPsec, the engine at both ends: one stream 7.41 Gbit/s at MTU 9000 into an XGS 3300" src="https://img.shields.io/badge/IPsec%2C%20engine%20at%20both%20ends-7.41%20Gbit%2Fs%20one%20stream%20at%20MTU%209000-brightgreen.svg?style=flat-square"></a><br><a href="docs/measurements/xgs3300.md#a-ring-behind-the-block-build-by-build"><img alt="IPsec offload: AES-GCM both ways, 951 down / 946 up Mbit/s" src="https://img.shields.io/badge/IPsec%20offload-AES--GCM%20both%20ways%20%C2%B7%20951%20%2F%20946%20Mbit%2Fs-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/findings/a-block-cipher-on-the-armada.md"><img alt="AES-CBC with HMAC SHA-1/256/384/512: taken both ways in hardware, 10 of 10 from the peer each" src="https://img.shields.io/badge/AES--CBC%20%2B%20HMAC-SHA--1%2F256%2F384%2F512%20both%20ways%20%C2%B7%2010%2F10%20each-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300.md#aes-cbc-with-an-hmac-on-the-coprocessor"><img alt="AES-CBC with HMAC SHA-1/256/384/512: two thirds of GCM's rate" src="https://img.shields.io/badge/AES--CBC%20%2B%20HMAC-SHA--1%2F256%2F384%2F512%20%C2%B7%20%E2%85%94%20of%20GCM-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/findings/esp-behind-udp-on-the-armada.md"><img alt="NAT-T: ESP inside UDP 4500 both ways in hardware, 10 of 10 from the peer, 10 of 10 and 5 of 5 fragmented forwarded" src="https://img.shields.io/badge/NAT--T-ESP%20in%20UDP%204500%20both%20ways%20%C2%B7%2010%2F10%20%C2%B7%205%2F5%20fragmented-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300.md#an-association-behind-nat-on-the-coprocessor"><img alt="NAT-T: at the plain tunnel's rates" src="https://img.shields.io/badge/NAT--T-plain--tunnel%20rates-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/findings/a-window-on-the-armada.md"><img alt="replay window: the engine's check, a replayed frame dropped as a duplicate and as out of window" src="https://img.shields.io/badge/replay%20window-32%20to%204%2C096%20on%20the%20engine%20%C2%B7%20replayed%20frame%20dropped-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300.md#replay-windows-other-than-32"><img alt="replay window: up to 4,096" src="https://img.shields.io/badge/replay%20window-up%20to%204%2C096-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/findings/fragmentation-before-the-envelope-on-the-armada.md"><img alt="fragmentation before the envelope: 1,500-byte packets, 5 of 5 from the appliance and 10 of 10 forwarded, DF answered" src="https://img.shields.io/badge/fragmentation-1%2C500--byte%20packets%20%C2%B7%205%2F5%20%C2%B7%2010%2F10%20forwarded%20%C2%B7%20DF%20answered-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/families/parity.md#the-table"><img alt="fragmentation before the envelope" src="https://img.shields.io/badge/fragmentation-before%20the%20envelope-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/ipv6-136-2026-10-20.md"><img alt="IPsec over IPv6, outside and inside: both on the engine, both ways, 979 Mbit/s with IPv6 inside" src="https://img.shields.io/badge/IPv6-outer%20and%20inner%20%C2%B7%20979%20Mbit%2Fs%20both%20ways-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300.md#an-ipv6-outer-header"><img alt="IPv6: outer header and inner packets" src="https://img.shields.io/badge/IPv6-outer%20and%20inner-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/esn-136-2026-10-20.md"><img alt="extended sequence numbers: both ways on the engine, 4.3 million frames decrypted on one association, none failed" src="https://img.shields.io/badge/ESN-both%20ways%20%C2%B7%204.3M%20frames%2C%20none%20failed-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/esn-3300-2026-10-20.md"><img alt="extended sequence numbers: both ways on the engine, 20.7 million frames decrypted on one association, none failed" src="https://img.shields.io/badge/ESN-both%20ways-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/tunflows-136-2026-10-20.md"><img alt="tunnel connections in the flow table: the encrypting direction in hardware, the host handing it no frame, CPUs 11 % busy against 23 %, none in the clear" src="https://img.shields.io/badge/tunnel%20flows-outbound%20in%20hardware%2C%20CPU%2011%20%25%20vs%2023%20%25-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/findings/the-flow-carries-the-association.md"><img alt="flows with their association: one stream 680 to 750 Mbit/s with the host out of its data path" src="https://img.shields.io/badge/flows%20%2B%20IPsec-one%20stream%20680%E2%80%93750%20Mbit%2Fs%20in%20hardware-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/findings/amd-ccp-breaks-ipsec-gcm-on-the-xgs-136-host.md#the-fix-2026-10-17"><img alt="ccp: the host's AMD crypto engine failed software AES-GCM; IPsec now held to aesni at boot, 903 Mbit/s in software with ccp loaded; issue 399" src="https://img.shields.io/badge/ccp-IPsec%20held%20to%20aesni%20%C2%B7%20903%20Mbit%2Fs%20%C2%B7%20%23399-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/findings/gcm-12-and-transport-are-not-ours.md"><img alt="not offloaded: GCM-8 and GCM-12, transport mode" src="https://img.shields.io/badge/not%20offloaded-GCM--8%2F12%20%C2%B7%20transport-lightgrey.svg?style=flat-square"></a></td>
</tr>
<tr>
<td rowspan="5" valign="top"><b>the appliance</b></td>
<td><a href="docs/families/parity.md#the-table"><img alt="temperatures: the coprocessor's and the PHYs', in OPNsense's sensor list" src="https://img.shields.io/badge/temperatures-coprocessor%20and%20PHYs%2C%20in%20OPNsense-brightgreen.svg?style=flat-square"></a><br><a href="docs/families/parity.md#the-table"><img alt="fans: its one fan read from the host's Nuvoton chip by os-fanctl; not driven yet" src="https://img.shields.io/badge/fans-read%20from%20the%20host%2C%20not%20driven-yellow.svg?style=flat-square"></a></td>
<td><a href="docs/findings/the-sensors-answer-on-the-host-bus.md"><img alt="sensors: temperatures and fans, read from the host" src="https://img.shields.io/badge/sensors-CPU%20%C2%B7%20NPU%20%C2%B7%20inlet%20%C2%B7%20fans%2C%20from%20the%20host-brightgreen.svg?style=flat-square"></a><br><a href="docs/hardware/xgs3300.md#the-coprocessors-storage-read-on-the-coprocessor"><img alt="fans: read live; the board runs its own curve on the CPU, chosen from os-fanctl - standard or quiet - with no duty register" src="https://img.shields.io/badge/fans-read%20live%3B%20board%20curve%20chosen%2C%20no%20duty-yellow.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/families/parity.md#the-table"><img alt="front panel: none on this model" src="https://img.shields.io/badge/front%20panel-none%20on%20this%20model-inactive.svg?style=flat-square"></a></td>
<td><a href="docs/families/parity.md#the-table"><img alt="front panel: the LCD and its keys" src="https://img.shields.io/badge/front%20panel-LCD%20and%20keys-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/families/parity.md#the-table"><img alt="hardware watchdog: armed" src="https://img.shields.io/badge/watchdog-armed-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/families/parity.md#the-table"><img alt="hardware watchdog: armed" src="https://img.shields.io/badge/watchdog-armed-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/poe-136-2026-10-29.md"><img alt="PoE: a device on each port powered; switched and limited from XGS: Ports" src="https://img.shields.io/badge/PoE-two%20devices%20powered%2C%20limit%20set%20from%20XGS%3A%20Ports-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/families/parity.md#the-table"><img alt="PoE: none on this model" src="https://img.shields.io/badge/PoE-none%20on%20this%20model-inactive.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/families/parity.md#the-table"><img alt="fail-to-wire relay: none on this model" src="https://img.shields.io/badge/fail--to--wire-none%20on%20this%20model-inactive.svg?style=flat-square"></a></td>
<td><a href="docs/families/parity.md#the-table"><img alt="fail-to-wire relay: read, put back to normal at boot, never armed by the plugin" src="https://img.shields.io/badge/fail--to--wire-read%2C%20normal%20at%20boot%2C%20not%20armed%20by%20the%20plugin-yellow.svg?style=flat-square"></a></td>
</tr>
<tr>
<td rowspan="3" valign="top"><b>reliability</b></td>
<td><a href="docs/measurements/xgs136-soak-2026-10-19.md"><img alt="integrity soak: 795 GiB over TLS in two hours, 0 bytes changed" src="https://img.shields.io/badge/integrity%20soak-795%20GiB%20over%20TLS%20in%20two%20hours%20%C2%B7%200%20bytes%20changed-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/xgs3300.md#two-hours-of-tls-on-the-failures-own-path-translated-through-the-host"><img alt="integrity soaks: 2,391 GiB over TLS, 0 bytes changed" src="https://img.shields.io/badge/integrity%20soaks-2%2C391%20GiB%20over%20TLS%20%C2%B7%200%20bytes%20changed-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/measurements/rpc-bounds-2026-10-19.md#xgs-136"><img alt="posted commands: each kept in its slot" src="https://img.shields.io/badge/posted%20commands-kept%20in%20their%20slot-brightgreen.svg?style=flat-square"></a></td>
<td><a href="docs/measurements/rpc-bounds-2026-10-19.md#xgs-3300"><img alt="posted commands: each kept in its slot, an oversize one refused" src="https://img.shields.io/badge/posted%20commands-kept%20in%20their%20slot%2C%20an%20oversize%20one%20refused-brightgreen.svg?style=flat-square"></a></td>
</tr>
<tr>
<td><a href="docs/guide/limitations.md"><img alt="partial: a stream given back to the host is taken up again by the driver; the fast path's own rule for a retransmission still gives some back, issue 717 closed (issue 531 closed: the slow minutes were the bench PC's)" src="https://img.shields.io/badge/partial-the%20fast%20path%27s%20rule%20gives%20some%20streams%20back%20%28%23717%29-yellow.svg?style=flat-square"></a></td>
<td><a href="https://github.com/AbdelmonemAwad/os-xgs-npu/issues/361"><img alt="handled: an idle ring a burst finds is emptied by the receive watchdog, its cause still unknown, issue 361 closed" src="https://img.shields.io/badge/handled-an%20idle%20ring%20emptied%20by%20the%20watchdog%2C%20cause%20unknown%20%28%23361%29-yellow.svg?style=flat-square"></a><br><a href="docs/measurements/coprocessor-stop-capture-2026-10-31.md"><img alt="closed: every coprocessor stop reported came from one appliance, the lab's first XGS 3300, whose coprocessor memory fails; the next stop still keeps what it can, issue 819" src="https://img.shields.io/badge/closed-coprocessor%20stops%20from%20one%20appliance%27s%20memory%20%28%23819%29-yellow.svg?style=flat-square"></a></td>
</tr>
</table>

<p align="center"><sub>colours: <strong>green</strong> measured and working &middot; <strong>yellow</strong> partial, the link says which half &middot; <strong>light grey</strong> not built yet, or not offloaded, by whose refusal the link says &middot; <strong>grey</strong> the hardware has none &middot; <strong>orange</strong> an open fault &middot; <strong>dark grey</strong> a fact about the repository &middot; the version badges in their projects' colours. A badge is corrected the day a measurement contradicts it, the old figure struck beside the new in the section it links to, like everything else here.</sub></p>

## Documentation

| | |
|---|---|
| [**docs/README.md**](docs/README.md) | **Start here**: the documentation by what you want to do, and every folder by what it holds |
| [**docs/manual/**](docs/manual/README.md) | **The user guide**: each page of the web interface step by step - what it is for, how its work is done, what every part of it says, and what to do when something is wrong; in [Arabic](https://npuforge.org/ar/manual/) too |
| [docs/INDEX.md](docs/INDEX.md) | Every page, one line each, with the date it was last reviewed and when it is due again ([how pages are reviewed](docs/REVIEW.md)) |
| [docs/guide/the-pages.md](docs/guide/the-pages.md) | Every page of the web interface, photographed on an appliance in English and in Arabic, with what each one is for; the thirteen newer plugins' pages are described there, not photographed yet |
| [docs/images/README.md](docs/images/README.md) | Every image in the repository by kind - the appliances, the measurements, the web interface - with what it shows and the pages that use it |
| [The wiki](https://github.com/AbdelmonemAwad/os-xgs-npu/wiki) | How the project came to be, installing it step by step, and its photographs |
| [docs/guide/](docs/guide/) | What used to be this file, at full length: [what works](docs/guide/what-works.md), [how it works](docs/guide/how-it-works.md), [what it cannot do](docs/guide/limitations.md), [families and hardware](docs/guide/families-and-hardware.md), [installing](docs/guide/installing.md), [background](docs/guide/background.md), [every badge](docs/guide/measured.md) |
| [DESIGN.md](DESIGN.md) | The contract: the stages, the limits that are properties of the hardware, and every claim that turned out to be wrong |
| [docs/secrets.md](docs/secrets.md) | The project's secrets and tokens: what each is for, where it is kept, when it is replaced, and what is done when one may have been exposed |
| [docs/assurance-case.md](docs/assurance-case.md) | What the security rests on: what you can and cannot expect, the threat model and the attack surface, the issues that matter most and what is done about each, each trust boundary with its evidence, and the weaknesses countered and not |
| [docs/interfaces.md](docs/interfaces.md) | Every interface another program can use - the web API, the configd actions, the sysctls and loader tunables, the scripts and the files other software reads - written from the code and checked against it on every pull request |
| [docs/measurements/](docs/measurements/) | The numbers, with how each was taken and a photograph of the run |
| [docs/findings/](docs/findings/) | What was found, dated, one page per fault or discovery |
| [CHANGELOG.md](CHANGELOG.md) | What changed in each release, written from the commits; [RELEASING.md](RELEASING.md) says when a release is made - at once for a fix, gathered for improvements |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Building, testing on an appliance, what a change has to carry, and [small tasks for a first contribution](CONTRIBUTING.md#small-tasks-for-a-first-contribution) |
| [GOVERNANCE.md](GOVERNANCE.md) | How decisions are made, and who does what |

## Forms

Every form of os-xgs-npu, one link each - also at [npuforge.org/forms](https://npuforge.org/forms/), in English and Arabic.

| os-xgs-npu | |
|---|---|
| [Something does not work](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/new?template=problem.yml) | A driver, a page, an update or a boot that does not do what it should. |
| [My appliance, and what works on it](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/new?template=appliance.yml) | An XGS running os-xgs-npu - which model, and what works and what does not. It becomes a row of the [compatibility list](https://npuforge.org/compatibility/). |
| [A measurement or a hardware finding](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/new?template=measurement.yml) | A figure you took, or something about a board, a module or a chip that the pages do not say. |
| [An idea or a request](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/new?template=idea.yml) | Something the drivers or the pages could do, or another appliance they could support. |
| [A pull request](https://github.com/AbdelmonemAwad/os-xgs-npu/compare) | A change. Its template asks for the appliance, the version and the commit that ran - [how one is reviewed](CONTRIBUTING.md#how-a-pull-request-is-reviewed). |
| [A security vulnerability](https://github.com/AbdelmonemAwad/os-xgs-npu/security/advisories/new) | Privately, never in an issue; [SECURITY.md](SECURITY.md) says what to include. |
| [A question](https://github.com/AbdelmonemAwad/os-xgs-npu/discussions) | How to do something, or whether an appliance could work. |

Each plugin's and the image builder's forms, in English and Arabic: [npuforge.org/forms](https://npuforge.org/forms/).

A page string may come without its Arabic from a contributor who does not write it; [Strings waiting for Arabic](https://github.com/AbdelmonemAwad/opnsense-arabic/issues?q=is%3Aissue%20in%3Atitle%20%22Strings%20waiting%20for%20Arabic%22) lists every one still waiting.

<a name="contributors"></a>

## 🤝 Contributors

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="docs/images/readme/contributors-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="docs/images/readme/contributors-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme/contributors-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/readme/contributors-narrow-light.svg">
  <img src="docs/images/readme/contributors-light.svg" alt="os-xgs-npu contributors: Abdelmonem Awad, developer; Joka07, killahop and rmamao, contributors since November 2026; sovking, jay23606, Redders03 and FazlyMR, since December 2026; Beehtrix, since January 2027, in os-frontpanel" width="100%">
</picture>

<p align="center"><a href="https://github.com/AbdelmonemAwad"><b>Abdelmonem Awad</b></a> &middot; <a href="https://github.com/Joka07"><b>Joka07</b></a> (<a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1040">#1040</a>) &middot; <a href="https://github.com/killahop"><b>killahop</b></a> (<a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1374">#1374</a>) &middot; <a href="https://github.com/rmamao"><b>rmamao</b></a> &middot; <a href="https://github.com/sovking"><b>sovking</b></a> (<a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1335">#1335</a>) &middot; <a href="https://github.com/jay23606"><b>jay23606</b></a> (<a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1322">#1322</a>, <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1355">#1355</a>, <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1384">#1384</a>, <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1388">#1388</a>, <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1396">#1396</a>, <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1410">#1410</a>, <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1452">#1452</a>, <a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1467">#1467</a>) &middot; <a href="https://github.com/Redders03"><b>Redders03</b></a> &middot; <a href="https://github.com/FazlyMR"><b>FazlyMR</b></a> (<a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1523">#1523</a>) &middot; <a href="https://github.com/Beehtrix"><b>Beehtrix</b></a> (<a href="https://github.com/AbdelmonemAwad/os-frontpanel/pull/95">os-frontpanel#95</a>)</p>

What each wrote, file by file, is in [AUTHORS](AUTHORS). A fix, a test, or a reading from an
appliance of your own: each is a contribution. [CONTRIBUTING.md](CONTRIBUTING.md) says how a change is
made and reviewed, and the [small tasks for a first contribution](CONTRIBUTING.md#small-tasks-for-a-first-contribution)
are a place to start.

<a name="licence"></a>

## ⚖️ Licence

**BSD-2-Clause.** Every file carries the identifier; [LICENSE](LICENSE) is the whole of it.

The protocol it speaks was recovered from Marvell's GPL-2.0-only sources, published by Sophos in
its GPL source release, and from binaries the appliance ships. **No vendor code is included or
redistributed here.** Facts — offsets, command numbers, field widths — are transcribed; expression
is not copied, and `contrib/npuep/npugiu.h` is where that decision is visible and argued.

[**docs/provenance.md**](docs/provenance.md) sets out exactly what was read, from where, which four
sentences are quoted verbatim and why, and what is deliberately absent. Read it before reusing
this, and form your own view.

### Copyright, trademarks and credit

Copyright &copy; 2026 Abdelmonem Awad. The photographs and screenshots in
[docs/images](docs/images/README.md) are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/):
use them freely, naming the author and linking here; each carries that notice in a strip added below
it, never over the picture, and one its taker gave away says CC0 1.0 there. The sponsor's logo is
Holistec Systems' own, shown with its leave and under none of these licences. **OPNsense&reg;** is a
registered trademark of Deciso B.V.;
**Sophos&reg;** and **XGS** are trademarks of Sophos Ltd. This project is independent: it is not
affiliated with, endorsed by or sponsored by either, and their names are used only to say what this
software runs on.

No Sophos software or firmware is distributed here. The drivers are this project's own; where a
vendor's code was read to learn how the hardware behaves - Marvell's, published under the GPL - or a
fact was read from software on the appliance, [the provenance pages](docs/provenance.md) say what
was read and why. If you hold rights in anything here and think it should not be, write to
[contact@npuforge.org](mailto:contact@npuforge.org): it will be looked at promptly, and corrected or
taken down if it should be.

Each page the plugin adds ends with a one-line credit - the project, its author, its licence, and that
it is independent. OPNsense's own footer, with Deciso's copyright, is left exactly as it is.

### Reusing this code

The licence lets anyone use, change and ship this code, in another project and under another licence,
the GPL included. It asks one thing in return: **the copyright notice, the two conditions and the
disclaimer stay with the code**, in its source and in the documentation of what is shipped. A driver,
script or table ported from here keeps them at the top of each file that carries part of it, for
example:

```
Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
Derived from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu), BSD-2-Clause
```

with the licence's text beside it. A line in the project's README saying what came from here is asked
for too: the drivers, their names and the values they use are the result of long measurement on real
appliances, and the next owner who needs them should be able to find where they were measured.
Questions about reusing any part: [contact@npuforge.org](mailto:contact@npuforge.org).
