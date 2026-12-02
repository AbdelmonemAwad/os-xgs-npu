<!-- reviewed: 2026-12-02 -->
# GR

    probe      /proc/cpuinfo contains "Atom" AND "P69"
    assembly   AMDA0004-*
    driver     ~~not needed~~ none: the ports are on the processor's own Intel Ethernet switch, and whether FreeBSD can drive it is not known
    hardware   NONE
    state      there is no Marvell coprocessor; the silicon is Intel; named, nothing installed

Like [TOPAZ](topaz.md), a GR board has **no PCIe coprocessor** of the kind the rest of this project
exists to drive. It is detected by two CPU model strings together rather than by a PCI id, and its
assembly numbers are `AMDA0004-*` - which is why it is absent from the U-Boot platform map entirely:
there is no coprocessor bootloader to check.

What it does have is Intel accelerators, and Sophos publishes their drivers in the open-source ISO as
`kmods-xgs-gr-drivers`: QuickAssist crypto, an Intel Ethernet Switch driver, and a handful of
smaller ones. That source has been archived for reference, but nothing has been built or run, and
none of it belongs in this repository - it is Linux driver source ~~for silicon that needs no help from
us on FreeBSD~~. **Withdrawn 2026-12-02:** the front ports are not ordinary network controllers. The
board files put every one of them on the processor's own Intel Ethernet switch, the copper through a
GPY241 PHY each, and the vendor's Linux sets that switch up with its own drivers before any port
works. Whether FreeBSD's drivers know this silicon, and whether anything on FreeBSD can set the switch
up, is not known; nothing of this project drives it.

## What is held here

| material | detail |
|---|---|
| hardware | none ~~, and none is needed~~ |
| firmware | 5 files from BSP 22.0.2.546 |
| source | `kmods-xgs-gr-drivers` |

There is no coprocessor on a GR board, so nothing in this driver applies to one. The material is kept
so that a GR board can be **recognised** rather than driven.

**The models.** The vendor's firmware handling names them: the XGS 2180, 2380, 3180 and 3380, whose
firmware it keeps apart from the other boards' (vendor versions 22 and 23; read 2026-10-27).

| model | assembly, class | processor | front ports | host, by the installer's settings |
|---|---|---|---|---|
| XGS 2180 | AMDA0004-0001 | P6842 | 8 x 2.5G RJ45, 2 SFP, 2 SFP+ | 16 threads, 16 GB |
| XGS 2380 | AMDA0004-0002, a | P6852 | 8 x 2.5G RJ45, 2 SFP, 2 SFP+ | 20 threads, 16 GB |
| XGS 3180 | AMDA0004-0002, b | P6852 | 8 x 2.5G RJ45, 2 SFP+, 2 SFP28 | 20 threads, 32 GB |
| XGS 3380 | AMDA0004-0003, a | P6862 | 8 x 2.5G RJ45, 2 SFP+, 2 SFP28 | 24 threads, 32 GB |

The class letter is the one the vendor's class tools give where two models share an assembly; class b
of AMDA0004-0003 is another product line of the vendor's, not an XGS. Every model has a display and
a module bay, A, and the vendor's picture of each prints WAN beside Port2. Each has
[its page on the site](https://npuforge.org/devices/#others). Not known: the bypass pair the vendor's
settings name, the fans and sensors, the console's port on FreeBSD (the vendor's procedure uses its
fifth UART at 38400), and whether FreeBSD can drive the switch.

## How an appliance of it is named (since 2026-12-02)

`board.sh` and `scripts/xgs/models.py` name every model of the range, this family's too, by the host's
SMBIOS system version - `<number>[W]r<revision>` under the system product `XGS`, the key the vendor's
own installer picks a model by. On one of these `board.sh` prints `<system version> gr nodriver`
and exits 2, and the installer says which model it is and why, and installs nothing. Every script that
touches the hardware acts only on the two families with a driver, so nothing runs on it. The problem
reporter expects no driver there either, and a report from one names its board by that system version.
`models.py --json` gives its model, family, `has_coprocessor: false` and `driver: null`, and no ports.
