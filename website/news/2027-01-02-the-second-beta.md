---
date: 2027-01-02
slug: the-second-beta
title: "The second beta"
summary: "os-xgs-npu 1.0.0-beta.2 is out: a driver that does not work gives its place back, connections in hardware follow a telephone and a LAGG to the right port, the Intrusion Detection inspects faster, and every page has a user guide."
---

# The second beta

**1.0.0-beta.2** is out. Most of it is mends of things that came up in the days around the first beta.

<!-- more -->

## What is new in it

- **An update can no longer leave an appliance without its front ports.** The driver that worked is kept until the new
  one has worked too. Where the new one does not, the kept one takes its place again by itself.
- **A full disk** no longer keeps the front ports away, neither at a start nor when the coprocessor stops.
- **A telephone that goes from one access point to another** keeps its call: what the hardware sends to it follows it to
  the other port of the bridge in about a second. And a port that its LAGG no longer sends by gives its connections back,
  so that nothing is lost on it.
- **The Intrusion Detection in IPS mode** no longer waits for the driver's clock. One upload that is inspected runs at
  646 Mbit/s on an XGS 3300 instead of 188, and at 565 on an XGS 136 instead of 278. In Divert mode it sees every packet
  of the connections that a firewall rule hands to it.
- **Every page has a guide**, in English and in Arabic, in plain steps and with pictures:
  [the user guide](/docs/manual/).

All of it is in the [release's notes](https://github.com/AbdelmonemAwad/os-xgs-npu/releases/tag/v1.0.0-beta.2).

## Getting it

An appliance that runs os-xgs-npu finds it in **XGS: Updates**; restart it after the update, for both drivers changed. A
[ready-made image](https://github.com/AbdelmonemAwad/xgs-image-builder/releases) of it follows within hours of the
release.

killahop's readings of an XGS 87 are behind the page that shows how worn its eMMC is. Thank you.
