---
date: 2026-12-31
slug: the-first-beta
title: "The first beta"
summary: "os-xgs-npu 1.0.0-beta.1 is out: what beta means here, what is new in it, and where to read what is still missing."
---

# The first beta

**1.0.0-beta.1** is out, two and a half months after the first release, 0.1.0-alpha.1 of 18 October 2026.

<!-- more -->

## What beta means here

The main part of the work is done and holds. Connections and IPsec tunnels run in the coprocessor's hardware beside the
firewall's own rules, and its Intrusion Detection sees how each connection starts. A coprocessor that stops is taken up
again, or the appliance restarts for it, and an appliance is updated from signed releases, on its own page.

It does not mean that every model has everything. What the XGS 3300 and the XGS 136, the two we measure on, still lack is
on the [parity page](https://github.com/AbdelmonemAwad/os-xgs-npu/blob/main/docs/families/parity.md), and what is known
not to work on any model is on the page of
[limitations](https://github.com/AbdelmonemAwad/os-xgs-npu/blob/main/docs/guide/limitations.md). It comes with no
warranty: try it on an appliance you can reach before you trust it with a network you depend on.

## What is new in it

- **Front ports that stay dark** after a start: about seven minutes later the appliance takes its coprocessor up again by
  itself, once, and restarts where that does not help, three times at most.
- **Connections through an IPsec tunnel** go into hardware beside Traffic Priority. One that is given a mark stays with
  the firewall, and the tunnel's own header now carries that mark, so that a provider sees it.
- **What ends a connection in hardware** is judged by the drivers themselves. Connections through a tunnel are left out
  of this, as before.
- **An appliance that stops** can write down what its processors were doing, where it has AMD's watchdog timer and a dump
  device, for a report its owner may send or not.

All of it is in the [release's notes](https://github.com/AbdelmonemAwad/os-xgs-npu/releases/tag/v1.0.0-beta.1), and how it
was checked before it went out, with the figures, is on
[a page of its own](https://github.com/AbdelmonemAwad/os-xgs-npu/blob/main/docs/measurements/release-check-2026-12-31.md).

## Getting it

An appliance that runs os-xgs-npu finds it in **XGS: Updates**; restart it after the update, for both drivers changed. A
[ready-made image](https://github.com/AbdelmonemAwad/xgs-image-builder/releases) of it follows within hours of the
release.

Owners run the XGS 87, 107, 107w, 116, 116w, 126, 136, 2100, 2300 and 3100, and much of what was mended since the autumn
began with a report of theirs. Thank you.
