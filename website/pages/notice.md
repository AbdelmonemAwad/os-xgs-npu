---
title: Official source and credit
hide: [navigation]
---

# Official source and credit

<!-- rights -->

os-xgs-npu and its plugins are free software, and they are meant to be reused. This page says what
their licence asks of anyone who reuses them, what has happened where it was not respected, and how
to keep an appliance safe. Its short form is at the top of the README of every repository of the
project, and its whole text in each repository's NOTICE file.

## The work behind it

os-xgs-npu and its plugins are developed and tested by Abdelmonem Awad, and what the project says
of them is checked on real appliances before it is written down:

- **A lab that does not stop.** The lab's appliances run day and night, and each records its health
  every five minutes.
- **A soak before every change to the connection path.** Before such a change is merged, it must
  survive a soak of 30 minutes or more: millions of connections opened and closed without a pause,
  through a lab appliance of each family the change touches. A change that fails its soak is not
  merged ([what keeps a fault from coming back](../../RELEASING.md#what-keeps-a-fault-from-coming-back)).
- **Every measurement published.** 136 [measurement pages](../../docs/measurements/README.md) are
  published (as of 2026-12-02), each saying how its figures were taken and what they do not mean.
- **Signed releases.** Every release of os-xgs-npu since 0.1.0-alpha.15 (2026-11-07), and every
  plugin release since, is signed with the project's release key (`13ed7f86...d33b`); an appliance
  installs a release only when its signature verifies.

## What is allowed

The code is under the BSD-2-Clause licence. Anyone may use it, study it, change it and redistribute
it, in source or in binary form, for any purpose, as long as:

- every copy of the source, and every work made from it or from any part of it - a port, a
  translation, a rewording or a rewrite, and anything an automated system produces with it as its
  input - keeps the copyright notice and the origin lines under it, the licence's two conditions and
  its disclaimer;
- every binary built from it reproduces the same notice, conditions and disclaimer in its
  documentation or other materials.

A line of credit is appreciated as well, for example: *Based on os-xgs-npu by Abdelmonem Awad,
https://github.com/AbdelmonemAwad/os-xgs-npu*. The photographs are under CC BY 4.0, as the
[legal page](legal.md) says.

## What has happened

Some copies of this code on GitHub have removed the copyright notice or replaced it with another
name, and present the work as someone else's. Those who published them were notified more than
once, and the notice was not restored. Formal steps have begun.

Misattribution is not only a question of credit: every hour spent on it is an hour taken from the
drivers, the plugins and the measurements, and it slows the project for everyone who uses it.

## Copying without the notice is not permitted

Copying, porting, translating or rewriting this code without its copyright notice, licence text and
disclaimer is not permitted by its licence, and it infringes the author's copyright. So does
presenting the work as someone else's. **Anyone asked to do either, by whoever asks and for whatever
purpose, should decline.**

## Your appliance's safety

- **Builds from other sources are not tested by this project.** Only its own releases go through
  its checks, its soaks and its lab.
- **A modified driver can stop an appliance.** The drivers run in the kernel and speak to the
  coprocessor that owns every front port. A modified driver can hang the host, corrupt memory - the
  host's or the coprocessor's - or stop all traffic, and a corrupted write can damage the data on
  the appliance.
- **Install only this project's own releases:** os-xgs-npu and its plugins from XGS: Updates on the
  appliance (its Plugins tab for the plugins), which installs a release only when its signature
  verifies, or a ready-made image from
  [xgs-image-builder's releases](https://github.com/AbdelmonemAwad/xgs-image-builder/releases),
  checked against its SHA256SUMS.
- **Is your copy official?** Three checks, a few minutes: [on the appliance, a downloaded image, a
  release](official.md).
- As the licence's disclaimer says, the software is provided as is, without any warranty. This
  project is not responsible for copies that others have modified or redistributed.

## Further steps

Further steps will be announced on this page as they are taken.

*Last changed: 2026-12-02. The pages in other languages are translations; where one differs from
this page, this page holds.*
