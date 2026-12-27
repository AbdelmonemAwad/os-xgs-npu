<!-- reviewed: 2026-12-20 -->
# Families and hardware

*Moved here from the [README](../../README.md) on 2026-10-18, word for word, when the README was
made shorter. Struck claims stay struck, with what replaced them beside them; links were only
re-pointed to work from this folder.*

## 🧩 Families

Sophos XGS appliances are not one machine with a range of speeds. The coprocessor behind the front
ports belongs to one of **six** families, and the firmware picks the family by probing for a single
PCI id or a CPU model string - `xgs-host-startup.sh` in the vendor's own tooling is where that table
lives. Two of the six have no coprocessor at all.

The table is what has been **run**, not what has been read. A row with no hardware means exactly
that: the constants are carried because the vendor's tables give them, and nothing has been powered
on.

| family | probed by | platforms | driver | binds? | hardware here? | what works |
|---|---|---|---|---|---|---|
| [ARMADA](../families/armada.md) | `11ab:7080` | `xgsdt1`, `xgsdt2-116`, `xgsdt2-126136`, `xgsdt2-138` | `npuep` | yes | **XGS 136** | **all 14 front ports**, flow and IPsec offload |
| [OCTEON TX](../families/octeon-tx.md) | `177d:a300` | `xgs1us` | `octep` | yes | **XGS 3300** | **all 12 front ports** and the module's, flow and IPsec offload |
| [OCTEON TX2](../families/octeon-tx2.md) | `177d:b200` | `xgs1ul`, `xgs1ul_4x80`, `xgs2u`, `xgs2ub` | being written, in no release | no | in the lab | nothing yet - documented only |
| [OCTEON TX2 98XX](../families/octeon-tx2-98xx.md) | `177d:b100` | shares the TX2 platforms | none | no | no | nothing - documented only |
| [TOPAZ](../families/topaz.md) | `Atom C11` in `/proc/cpuinfo` | - | ~~not needed~~ none | - | no | no coprocessor exists |
| [GR](../families/gr.md) | `Atom` **and** `P69` | `AMDA0004-*` | ~~not needed~~ none | - | no | no coprocessor exists; FreeBSD support of its switch not known |

**Every model of the six is named (2026-12-02).** The installer and the scripts recognise every model
of the range: the two families with a driver by the assembly number, the four others by the host's
system version, which is named, given its family and left alone - nothing is installed on it. Every
model has its page on the site where the vendor's files describe its board:
[every model](https://npuforge.org/devices/).

**Both drivers carry a datapath, and the table says so.** On both families every front port is an
ordinary FreeBSD interface with its own address, and both drivers put connections and IPsec
tunnels into the coprocessor. `octep` brings up a management link, completes the SDP handshake,
drives NetAgent and reads every front port's link, and its SDP rings carry frames both ways. What
one appliance has and the other does not is listed in [parity.md](../families/parity.md).
Both are taken from the project's signed library of
prebuilt modules when it holds one for the running kernel, and built on the appliance against that kernel's own
sources otherwise - see
[docs/families/octeon-tx.md](../families/octeon-tx.md) for how to build and start `octep`,
including why its handshake is a separate step you have to ask for.

**`177d:b100` is its own family and not a variant of TX2.** It has a separate branch in the vendor's
startup script, and that branch counts how many times the id appears, because on those boards it
appears more than once. Calling it OCTEON TX2 loses that.

**The two families are genuinely different protocols, not one protocol with two PCI ids.** ARMADA
keeps its facility table at a fixed offset in a BAR and guards it with a cookie; OCTEON publishes a
pointer to its table in a CSR and guards it with a different magic word. Their facility records have
different fields in a different order. ARMADA raises target-to-host doorbells as MSI-X vectors; on
OCTEON every facility reports that it has none. That is why there are two drivers and not one with a
switch in it - see [docs/families/](../families/) for each one.

<!-- every other model: written by tools/devices-table.py -->

## Every other model

*Moved here from the [README](../../README.md#every-model) on 2026-12-20, word for word; the README keeps the models with a driver. [tools/devices-table.py](../../tools/devices-table.py) writes both, from [`models.py`](../../src/opnsense/scripts/xgs/models.py) and [tools/device_facts.py](../../tools/device_facts.py).*

Every other model of the range, by its family. This project names one by its system version when it is installed on it, and installs nothing there ([`models.py`](../../src/opnsense/scripts/xgs/models.py), `KNOWN`). Each whose board the vendor's files describe whole has a page too, from those files alone - the board with its class letter where two models share one:

| model | family | board | coprocessor | front ports | state |
|---|---|---|---|---|---|
| [XGS 4300](https://npuforge.org/devices/xgs-4300/) | OCTEON TX2 | `AMDA0203-0001` | CN9265 | 12: 8 RJ45, 4 SFP+ | no driver |
| [XGS 4500](https://npuforge.org/devices/xgs-4500/) | OCTEON TX2 | `AMDA0203-0002` | CN9265 | 12: 8 RJ45, 4 SFP+ | no driver |
| [XGS 5500](https://npuforge.org/devices/xgs-5500/) | OCTEON TX2 | `AMDA0204-0001` | CN9670 | 16: 8 RJ45, 8 SFP+ | no driver |
| [XGS 5580](https://npuforge.org/devices/xgs-5580/) | OCTEON TX2 | `AMDA0228-0003a` | CN9670 | 12: 8 RJ45, 4 SFP28 | no driver |
| [XGS 6500](https://npuforge.org/devices/xgs-6500/) | OCTEON TX2 | `AMDA0204-0002` | CN9670 | 20: 8 RJ45, 12 SFP+ | no driver |
| [XGS 7500](https://npuforge.org/devices/xgs-7500/) | OCTEON TX2 98XX | `AMDA0205-0001a` | CN9880 | 22: 8 RJ45, 12 SFP+, 2 QSFP28 | no driver |
| [XGS 7580](https://npuforge.org/devices/xgs-7580/) | OCTEON TX2 98XX | `AMDA0226-0001b` | CN9880 | 20: 6 RJ45, 4 SFP+, 8 SFP28, 2 QSFP28 | no driver |
| [XGS 8500](https://npuforge.org/devices/xgs-8500/) | OCTEON TX2 98XX | `AMDA0205-0001b` | CN9880 | 22: 8 RJ45, 12 SFP+, 2 QSFP28 | no driver |
| [XGS 88, 88w](https://npuforge.org/devices/xgs-88/) | TOPAZ | `AMDA0220-0001, 0002` | none | 4: 4 RJ45 | no driver |
| [XGS 108, 108w](https://npuforge.org/devices/xgs-108/) | TOPAZ | `AMDA0221-0001, 0002` | none | 7: 6 RJ45, 1 SFP | no driver |
| [XGS 118, 118w](https://npuforge.org/devices/xgs-118/) | TOPAZ | `AMDA0222-0001, 0002` | none | 10: 9 RJ45, 1 SFP | no driver |
| [XGS 128, 128w](https://npuforge.org/devices/xgs-128/) | TOPAZ | `AMDA0223-0001, 0002` | none | 10: 9 RJ45, 1 SFP | no driver |
| [XGS 2180](https://npuforge.org/devices/xgs-2180/) | GR | `AMDA0004-0001` | none | 12: 8 RJ45, 2 SFP, 2 SFP+ | no driver |
| [XGS 2380](https://npuforge.org/devices/xgs-2380/) | GR | `AMDA0004-0002a` | none | 12: 8 RJ45, 2 SFP, 2 SFP+ | no driver |
| [XGS 3180](https://npuforge.org/devices/xgs-3180/) | GR | `AMDA0004-0002b` | none | 12: 8 RJ45, 2 SFP+, 2 SFP28 | no driver |
| [XGS 3380](https://npuforge.org/devices/xgs-3380/) | GR | `AMDA0004-0003a` | none | 12: 8 RJ45, 2 SFP+, 2 SFP28 | no driver |

And the ones a page waits for, for what is not known of them:

| family | model | board | coprocessor | front ports | module bays | not known |
|---|---|---|---|---|:-:|---|
| OCTEON TX2 | XGS 4380 | - | ? | 8 RJ45, 4 SFP28 | A, B | its board, its coprocessor, what each port is on |
| OCTEON TX2 | XGS 4580 | - | ? | 8 RJ45, 4 SFP28 | A, B | its board, its coprocessor, what each port is on |
| OCTEON TX2 | XGS 5510 | - | ? | ? | ? | its board, which ports, what each port is on |
| OCTEON TX2 | XGS 6510 | - | ? | ? | ? | its board, its family, which ports, what each port is on |
| OCTEON TX2 | XGS 6580 | `AMDA0225-0001` | CN9670 | ? | A-D | which ports |

<!-- /every other model -->

## 🖥️ Hardware

Two appliances, running OPNsense 26.7 on FreeBSD 15.1:

- **XGS 136** - assembly AMDA0201, Marvell CN9131, ARMADA family, 14 ports. All fourteen
  carry traffic.
- **XGS 3300** - assembly AMDA0202-0004, Cavium OCTEON TX CN83XX, 12 panel
  ports - of which ten are ports of an on-board 88E6193X switch and only two attach to the
  coprocessor directly, see [the family
  page](../families/octeon-tx.md#how-the-ports-are-actually-wired) - plus a host-side Intel
  management NIC. Its management link to the coprocessor is up, the SDP handshake completes, the
  host drives SDP datapath rings, traffic crosses in both directions, and the front ports are
  ordinary FreeBSD interfaces - one per front port, each with that port's own address: the twelve
  on the panel, and an expansion module's ports after them, `A1` to `A4` for a 4x10G module in
  bay A ([expansion modules](../octep/expansion-modules.md)).

Everything below in this section is about the XGS 136 and the ARMADA reset tables.

The per-board reset values are a table, not a constant — the polarity is inverted between board
generations — and the board is read from its own assembly number, which sits inside the SMBIOS
type 2 serial (`src/opnsense/scripts/xgs/board.sh`). Values are carried for AMDA0200, AMDA0201
(XGS 126/136), AMDA0202-0205 - AMDA0202 being the XGS 3300's own OCTEON TX assembly, carried here
because the reset table is per assembly and not per family - AMDA0208 (XGS 116) and AMDA0224
(XGS 138). **AMDA0201 and AMDA0208 have been driven on real hardware** - the XGS 136 here and an
owner's XGS 116 - **and the tool drives the pins on those two only.** AMDA0200 and AMDA0224 are
driven when `XGS_NPUCTL_RND=1` asks for it, for a run with the console watched, and every other
board is refused, the 1U ones included. The others come from the vendor tool and should be
treated as unverified.

An earlier version of this section said the board was already read and looked up. It was not: the
tool carried AMDA0201 as a constant, and on an XGS 3300 that sent the 136's values to a bridge
wired to the coprocessor's reset and boot flash. The coprocessor dropped off the bus until the
bridge was put back to its power-up state with `mcp2210.py restore`.
