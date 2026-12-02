<!-- reviewed: 2026-12-02 -->
# TOPAZ

    probe      /proc/cpuinfo contains "Atom C11"
    assembly   AMDA0220 to AMDA0223
    driver     ~~not needed~~ none of this project's: the copper ports are Intel I226 controllers, which FreeBSD's igc(4) is written for - not run on one
    hardware   NONE
    state      there is no coprocessor to drive; named, nothing installed

TOPAZ boards have **no PCIe coprocessor at all**. The vendor's `xgs-host-startup.sh` detects them by
CPU model rather than by a PCI id, and their branch does none of the endpoint work the other families
need: no facility table, no doorbell, no handshake, because the host owns the ports directly.

Nothing in this repository applies to such a board, and nothing needs to. It is listed so the family
table is complete, and so that somebody reading the vendor's startup script finds the same six names
here that they find there.

## What is held here

~~Nothing, and nothing is needed.~~ Nothing of a coprocessor's. A TOPAZ board has no PCIe
coprocessor, so there is no fast path, no U-Boot image and no target module for it. The family exists
in this documentation so that the probe which identifies it is written down, so that nobody spends an
afternoon looking for a coprocessor that was never fitted - and, since 2026-12-02, so that its models
are named.

## The models

From the vendor's board file for each assembly and its installer's model table (vendor versions 22
and 23); each has [its page on the site](https://npuforge.org/devices/#others).

| model | assembly | front ports | host, by the installer's settings |
|---|---|---|---|
| XGS 88, 88w | AMDA0220-0001, -0002 | 4 x 2.5G RJ45 | 2 threads, 4 GB, eMMC |
| XGS 108, 108w | AMDA0221-0001, -0002 | 6 x 2.5G RJ45, 1 SFP | 2 threads, 6 GB |
| XGS 118, 118w | AMDA0222-0001, -0002 | 9 x 2.5G RJ45, 1 SFP | 4 threads, 8 GB, a host bay (5G) |
| XGS 128, 128w | AMDA0223-0001, -0002 | 9 x 2.5G RJ45, 1 SFP | 4 threads, 8 GB, a host bay (5G) |

Each copper port is an Intel I226 of the host's own; the SFP cage is behind an RTL8211 PHY on a
controller of the host's whose kind the board file does not say. The ports are on the back. Wi-Fi on
the w models. Not known: the processor's full name (the vendor's probe looks only for "Atom C11"),
which socket the chassis prints WAN beside, and whether the planar serial carries the assembly.

## How an appliance of it is named (since 2026-12-02)

`board.sh` and `scripts/xgs/models.py` name every model of the range, this family's too, by the host's
SMBIOS system version - `<number>[W]r<revision>` under the system product `XGS`, the key the vendor's
own installer picks a model by. On one of these `board.sh` prints `<system version> topaz nodriver`
and exits 2, and the installer says which model it is and why, and installs nothing. Every script that
touches the hardware acts only on the two families with a driver, so nothing runs on it. The problem
reporter expects no driver there either, and a report from one names its board by that system version.
`models.py --json` gives its model, family, `has_coprocessor: false` and `driver: null`, and no ports.
