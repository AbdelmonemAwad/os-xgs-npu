<!-- reviewed: 2026-12-02 -->
# OCTEON TX2 98XX - Marvell CN98XX

    PCI id     177d:b100
    driver     none here
    platforms  shares the OCTEON TX2 platforms
    hardware   NONE. Nothing has been powered on.
    state      documented from the vendor's own tables

**This is its own family, not a variant of OCTEON TX2.** It has a separate branch in the vendor's
`xgs-host-startup.sh`, and that branch counts how many devices carry the id, because on these boards
**the id appears more than once**. Folding it into TX2 loses that, which is why the table keeps the
two apart.

Everything in [octeon-tx2.md](octeon-tx2.md) about shared module builds, runtime family selection and
mainline `octeon_ep` applies here as well - mainline's id table covers `0xB100` explicitly. The
vendor's fast-path binary for 98XX differs from the TX2 one only in compiler-generated local symbol
numbering, so even in user space the 98XX distinction is made at runtime rather than by separate code.

## The models

From the vendor's board files and class tools; each has [its page on the
site](https://npuforge.org/devices/#others), from those files alone.

| model | assembly, class | coprocessor | front ports |
|---|---|---|---|
| XGS 7500 | AMDA0205-0001, a | CN9880 | 8 x 1G RJ45, 12 SFP+, 2 QSFP28 at 40G |
| XGS 8500 | AMDA0205-0001, b | CN9880 | the same, the QSFP28 at 100G |
| XGS 7580 | AMDA0226-0001, b | CN9880 | 4 x 2.5G and 2 x 10G RJ45, 4 SFP+, 8 SFP28, 2 QSFP28 |

The vendor's settings for the XGS 7580 name the OCTEON TX2 family; its board file's chip and its
platform are this family's, and the board file is taken.

## How an appliance of it is named (since 2026-12-02)

`board.sh` and `scripts/xgs/models.py` name every model of the range, this family's too, by the host's
SMBIOS system version - `<number>[W]r<revision>` under the system product `XGS`, the key the vendor's
own installer picks a model by. On one of these `board.sh` prints `<system version> octeontx2-98xx nodriver`
and exits 2, and the installer says which model it is and why, and installs nothing. Every script that
touches the hardware acts only on the two families with a driver, so nothing runs on it. The problem
reporter expects no driver there either, and a report from one names its board by that system version.
`models.py --json` gives its model, family, its coprocessor and `driver: null`, and no ports.

## What is held here

| material | detail |
|---|---|
| hardware | none |
| fast path | `usfp` for this family, **6.9 MB, with full symbols and DWARF** - a distinct binary, not a copy of the TX2 one |
| firmware | from BSP 21.0.0.169 and 22.0.2.546 |
| launcher | `usfp_startup_octtx2_98xx.sh`, with its own `usfp_rh.ko` |

That the binary and the launcher are separate from OCTEON TX2's is the concrete evidence for treating
this as its own family rather than a variant, which is also how the vendor's own probe treats it.

Its boards' coprocessor waits for the host before NetAgent starts, as the 2U boards' does:
[octeon-tx2.md](octeon-tx2.md#the-2u-boards-wait-for-the-host).
