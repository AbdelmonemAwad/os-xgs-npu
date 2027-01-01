<!-- reviewed: 2026-12-18 -->
# Questions people ask

Short answers, each with the page that says it in full.

## Which appliances does it run on?

The XGS 136 and the XGS 3300 have been run here, and everything on this site was measured on them.
Every other model of their two families - the XGS 87, 107, 116, 126 and 138, and the XGS 2100, 2300
and 3100 - installs, its ports from the vendor's board files. Owners run most of these models with this
project already: such a model is marked **run by an owner**, with a link to what its owner wrote, and one
that nobody has reported yet is marked **added, untested**. The larger families have no driver yet.
[Every model](https://npuforge.org/devices/), and [what works on each](what-works.md).

Whatever the model, the coprocessor runs the software of the appliance's last vendor install, and
installing OPNsense leaves it as it is. Vendor versions 21 and 22 are best - the most stable with this
project - and 23 works too. What a vendor 19.5 install leaves is read by the drivers as vendor version 21
and handled as 21 ([#1397](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1397),
[#1237](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1237)). **Vendor versions 19.0 and 20 are not
supported yet**; support for both is coming
([#1303](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1303)). An appliance whose last
vendor install was one of them takes vendor version 21 or 22 once first:
[which vendor version it ran last](step-by-step.md#which-vendor-version-it-ran-last).

## What does installing change on the appliance?

**Installing erases the appliance's internal disk**, and with it the Sophos firmware and its
settings; the host then runs OPNsense, and this project's drivers bring up the coprocessor and its
front ports. The guide does not go back the other way.
[Step by step](step-by-step.md).

## Is it made by Sophos, or by OPNsense?

No. This project is independent: it is not affiliated with, endorsed by or sponsored by either, and
their names are used only to say what it runs on and works with. No Sophos software or firmware is
distributed here. [Legal](../../website/pages/legal.md).

## What does it cost?

Nothing. The code is under the BSD-2-Clause licence, and everything the guide uses - OPNsense, this
project, GitHub's build, the tools to write the stick and open the console - is free.

## How stable is it?

It is a beta since 1.0.0-beta.1, after ten weeks of alphas numbered 0.1.0 and 0.2.0, and it comes with no
warranty. The project's own XGS 136 and XGS 3300 run it every day, and since 0.2.0-alpha.5 each release has
carried half an hour of full load on both before it went out; the other models run what their owners
have tried. Try a release on an appliance you can reach before you trust it with a network you depend on.
What is not finished, for each appliance, is in its family page's table - [ARMADA](../families/armada.md#where-this-stands) and
[OCTEON TX](../families/octeon-tx-reference.md).

## What runs in the coprocessor's hardware?

Connections, once the firewall has let them through - the fast path forwards them port to port - and
IPsec, whose associations the coprocessor's engine encrypts and decrypts. What has to be seen by the
host stays with it: a connection the traffic shaper or the captive portal names is kept on the host -
a captive portal zone runs in hardware since 2026-10-24 if XGS: Settings **Captive Portal clients in
hardware** is on, each login a live user of the coprocessor whose connections leave hardware when its
session ends ([measured](../measurements/cp-hardware-2026-10-24.md)) - and Suricata sees a connection before it goes into hardware - how it starts, and nothing after. **Suricata's inline IPS and the offload
work together since 2026-10-23, as an experiment**: XGS: Settings **Inspect, then hardware**, on in
a new install since 2026-11-14, has OPNsense's Intrusion Detection in IPS mode see every frame of a
new connection in hardware until it has let a quarter more than Suricata's own stream depth through
(the depth is 1 MiB by default), drop what its rules drop, and leave the rest to the
hardware - measured with the service itself on both appliances ([measured](../measurements/inspect-2026-10-23.md#the-setting-and-the-intrusion-detection-service)).
It does nothing while the Intrusion Detection is off or in IDS mode. Without it, what the IPS must
see in full goes in **Never offloaded** on XGS: Settings, or acceleration stays off. In the Intrusion
Detection's Divert mode, what a firewall rule's *Divert-to* hands it must stay with the host as well: an XGS 87
to 138 keeps it there by itself after 1.0.0-beta.1, and a tag on the rule does it on every model
([measured](../measurements/divert-to-2027-01-01.md)). How the two
work together: the coprocessor's fast path has a verdict that sends a connection's start to an
inspector and carries the rest itself, found on 2026-10-22 and tried on
2026-10-23: it hands the frames to a PCIe virtual function that the vendor's host makes, and they
were lost until the drivers made one too
([the discoveries](../findings/discoveries-2026-10-22.md#inspection-then-hardware),
[measured](../measurements/inspect-2026-10-23.md)). On the XGS 3300 the driver made one the same day,
and Suricata inspected connections in hardware through it - their first megabyte, then the hardware
carried the rest ([measured](../measurements/inspect-2026-10-23.md#then-made-on-the-xgs-3300)); the XGS 136
has it too since the same evening ([measured](../measurements/inspect-2026-10-23.md#then-made-on-the-xgs-136)),
and the setting above since later that evening.
[What works](what-works.md), [the shaper, measured](../measurements/shaper-3300-2026-10-20.md),
[a TLS fingerprint, cut](../measurements/ja4-cut-2026-10-19.md).

## How fast is it?

As fast as the links it was measured on allow. On the XGS 3300, 1,024 connections at once filled the
10 Gbit/s link at 9,837 Mbit/s with the CPUs 7.8 % busy, and sixteen IPsec tunnels carried 9,019 Mbit/s
from one 10G port. On the XGS 136, its gigabit link stayed full for hours - 945 Mbit/s over two hours
of TLS. [Every measurement](../measurements/README.md), and
[how they are taken](../measurements/methods.md).

## How is it installed, and kept current?

An image from [the image builder](https://npuforge.org/build/) - a ready one, published with each main release, or one it builds for you - written to a USB stick, installed from it -
[step by step](step-by-step.md); or the installer, on an OPNsense already there -
[installing](installing.md). Releases arrive in the web interface, on the XGS: Updates page -
[updating](updating.md).

## It stops at a single-user prompt at boot

On OPNsense 26.7 itself - the version the images install - 0.1.0-alpha.10 and alpha.11 stop the
firewall's reload at boot once the coprocessor's management link is assigned: the plugin asks OPNsense
for a method only 26.7.3 and later have, and the boot ends at a single-user prompt
([issue 969](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/969)). The fix came with
0.1.0-alpha.12, on 2026-11-02. On an appliance already stopped there, at that prompt:

    mount -u /
    sed -i '' 's/registerDestinationNatRule(/registerForwardRule(/' /usr/local/etc/inc/plugins.inc.d/xgs.inc
    exit

The boot then goes on. Update OPNsense (System: Firmware) and the plugin (XGS: Updates) once it is up.

## How do I report a problem, or my appliance?

The plugin finds what goes wrong and keeps each report in XGS: Problem Reports until you press its
**Send** - or sends it as it is found, if you choose that, or never looks, if you switch it off -
[problem reports](../problem-reports.md). An appliance of a model nobody has reported yet, and what works on it:
[the compatibility form](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/new?template=appliance.yml).
Anything else: [an issue](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/new/choose), or
[write to the project](../../website/pages/contact.md).
