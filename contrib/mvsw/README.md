# mvsw - the switch behind the panel ports

Ten of the XGS 3300's twelve panel ports hang off a Marvell 88E6193X, and the switch is reachable
only from the coprocessor. `mvsw` runs there and talks to it.

```
mvsw 0 2 id                          the switch identifier
mvsw 0 2 dump [first last]           every port's control, status, VLAN map and PHY
mvsw 0 2 read  <dev> <reg>           a switch register
mvsw 0 2 write <dev> <reg> <val>     a switch register
mvsw 0 2 phyr  <phy> <page> <reg>    an internal PHY register
mvsw 0 2 phyw  <phy> <page> <reg> <val>
mvsw 0 2 up    <port>                bring a copper port up
mvsw 0 2 down  <port>
```

`0 2` is the MDIO bus and the switch's SMI address, and they are not a guess: the board file says
`npu0.device1.mdio=mdio22:0:2`, in the format the BSP's own parser defines - clause 22, bus 0,
address 2.

## Why it exists

The switch was first reached with a shell loop driving the MDIO controller's registers through
busybox `devmem` over a 115200 console. That is fine for a read or two and useless for anything
more: roughly half the reads came back wrong, a register reading `0x007f` on one pass and `0x0000`
on the next, because nothing was polling the controller's busy bit properly between operations. A
read-modify-write built on one of those bad reads wrote `0 | 3` into a port's control register and
**took down a working gigabit link**.

`/dev/mvmdio-uio` removes the problem rather than papering over it. It is a character device from
the vendor's own `mvmdio_uio` module, and its read and write paths call the kernel's `mdiobus_read`
and `mdiobus_write`, so the controller handshake is the kernel's business. The interface is one
struct passed in the buffer of a read or a write:

```c
struct { int bus_id; int phy_id; int reg; unsigned short data; }
```

A **read** must have that buffer already carrying bus, phy and reg, because the driver copies the
request out of it before doing anything. That is why this cannot be `dd`, a shell, or the
coprocessor's Lua: each of them hands the kernel a buffer whose contents it does not control. It
has to be a program.

## Building it, and why it is freestanding

The coprocessor has a `cc` with no `cc1`, so nothing can be built there. It runs **glibc 2.27**,
while the cross toolchain to hand targets a far newer one - so a dynamically linked binary will not
load, and a statically linked one is seven hundred kilobytes. The only way onto the box is base64
through the same 115200 console.

With no libc at all it is sixty-odd kilobytes, uses five system calls and its own hex printer, and
runs on any aarch64 Linux:

```
make                     # aarch64-linux-gnu-gcc, freestanding, static
make mvsw.b64            # what goes over the console
```

`CC`, `CFLAGS` and `LDFLAGS`, from the environment or the command line, are honoured: `CFLAGS` and
`LDFLAGS` are added after the Makefile's own flags, never in their place, and `CC` replaces the
cross compiler. `CROSS` picks the toolchain's prefix (`aarch64-linux-gnu-` unless given). A build asked
for debugging information - `make CFLAGS=-g`, or `-g3`, `-gdwarf-4`; not `-g0` - keeps it and is not
stripped, and `make STRIP=` keeps the symbols of an ordinary build. With none of them given, the
command is the one it always was and so is the binary: checked by `checks.yml`, which also builds it
with `CFLAGS=-g` and finds its DWARF and its symbol table there.

**The binary is in the repository** since 2026-10-17, because the appliances need it and cannot build it: the host is FreeBSD on amd64 and the coprocessor has a `cc` with no `cc1`. `scripts/xgs/switch-jumbo.sh` puts it on the coprocessor's `/persistent` and runs it at every boot. The one committed was built with `make` in WSL (Ubuntu's gcc-aarch64-linux-gnu): ~~66,128 bytes, md5 `29afcdb5a328aaa82f30a3f0fef602ca`, the same file that has run on both coprocessors since 2026-09-30~~ - that was the first build; the per-port counters of 2026-10-20 (#614) made the one committed now, 66,200 bytes, md5 `5b81de69b23de1da7ed7883d35725f04`, sha256 `7518303b80929e74b4f5bb63a16c6e3f015f7296f652ed6190cc757cec5d6685`. A rebuild with another compiler may differ byte for byte; the script compares the copy on the coprocessor with whatever the host carries, so a new build replaces the old one at the next boot.

**It is what its source builds, and every pull request checks it** (since 2026-11-02). Freestanding, with no build id and stripped, the build is reproducible: `make` with aarch64-linux-gnu-gcc 15.2.0 (Ubuntu 26.04) gives this file again, byte for byte, and `checks.yml` builds it so in an Ubuntu 26.04 container on every pull request and fails when the two differ. A change to `mvsw.c` therefore comes with its rebuilt binary, made the same way.

One trap worth naming, because it costs an afternoon and looks like something else: **the entry
point must not be an ordinary C function.** Written as one it gets a prologue, the prologue moves
the stack pointer, and what the program then reads as `argc` is whatever the prologue left there -
so it runs, prints its usage and looks like an argument-parsing bug. `__attribute__((naked))` would
express it but aarch64 gcc ignores the attribute with a warning, so `_start` is a file-scope
assembly block instead.

## On the XGS 136 as well

The same binary runs on the ARMADA appliance's coprocessor (2026-10-14): the same 88E6193X at
bus 0, SMI address 2, `id` 0x0193 revision 0, the same port isolation and the same jumbo modes
as the 3300. One thing differs there: **about one read in ten returns the data of another
transaction** - the coprocessor's network agent polls the same MDIO bus, and the multi-chip
access is a command write followed by a data read, so an access of its own between the two steps
hands this tool the other one's answer. Read a register three times and take the majority; never
write on the strength of a single read on that box. Shipping it over the console there: 500
characters a line, not 1,000 (those arrived with a garbled byte), and mind that `fold` leaves the
last line without a newline, which `read` then skips.

**On that family, do not run it on an appliance in use: it can take a linked port down.** The mix goes
the other way too, and there three reads do not help: the network agent takes an answer meant for this
tool for the state of a port, and keeps it until that port's link changes. Reads alone are enough, and
it is rare: 300 of them in 26 seconds took one port down for two seconds, and two runs before that
none ([2026-10-24](../../docs/measurements/switch-frame-limit-2026-10-24.md)). In a test that read and
wrote the switch by hand on 2026-11-30 the agent reported Port8 down for 4 min 27 s while it was
linked and frames kept arriving on it, and later F2's empty cage up for 3 min 10 s, during a pass that
only read ([#1240](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1240)). On 2026-12-28 one read in
sixteen by this tool came back wrong, 182 of 3,000, and none of 3,000 by the coprocessor's own register
tool, which takes its turn on the bus
([measured](../../docs/measurements/coprocessor-agent-2026-12-28.md#the-switchs-bus)). OPNsense goes by what
the agent reports, and takes such a port for one without a cable. After such a run compare every
port's `ifconfig` with its cable: `ifconfig <port> media autoselect` - or the medium the port is set
to - put Port8 right that day, and a restart of the appliance puts all of them right. Nothing that
os-xgs-npu or its plugins run by themselves uses this tool on the XGS 87 to 138; `switch.sh` and
`switch_qos.py show`, which are run by hand, say this before they ask the switch.

## What it knows about the switch

Every number came from the vendor's own sources in the GPL drop, not from a datasheet:

| thing | where |
|---|---|
| clause 22, bus 0, SMI address 2 | the board file, parsed by the BSP's own `sscanf` format |
| multi-chip addressing: register 0 is a command, 1 its data | one SMI address for the whole chip |
| busy `0x8000`, clause at bit 12, op at bit 10, device at bit 5 | `umsd/include/driver/msdHwAccess.h` |
| Global2 is device `0x1C`; SMI PHY command `0x18`, data `0x19` | `Amethyst_msdDrvSwRegs.h` |
| port control `0x04`, state in bits [1:0], 3 forwarding | `Amethyst_gprtSetPortState` |
| a 1G port is the bridging state **and** PHY register 0 bit 11 | the vendor's own `umsd_port_up` |

**The page is the trap.** Reading a copper PHY returns flat zeros - not `0xffff`, which would mean
nobody home - until register 22 is set to page 0. The vendor's routine saves register 22, does its
paged write and puts the page back, and that is why. An hour went into concluding there was no PHY
there at all before the page was tried, so every PHY access here is paged.

## What it produced

```
port  control  status   vlanmap  phy0     state
  0    0x017f   0x0f4d   0x07fe   0x0000   forwarding, link
  1    0x007f   0x0e0f   0x0001   0x1140   forwarding, link
  2    0x007f   0x000f   0x0001   0x1140   forwarding, no link
  ...
  9    0x007c   0x0249   0x0001   0x0000   disabled, no link
 10    0x007c   0x0249   0x0001   0x0000   disabled, no link
```

Port 0 is the coprocessor's uplink. Ports 1 to 8 are the eight RJ45 panel ports, all forwarding
with their PHYs powered, and the one with a cable in it is linked at a gigabit. Ports 9 and 10 are
the two SFP cages, which are SERDES rather than copper and are left alone - the copper path above
does not apply to them.

The port-based VLAN map needs nothing: `0x07fe` on the uplink and `0x0001` on each panel port is
the reset default, and it already says each panel port may forward only to the coprocessor and the
coprocessor to all of them.
