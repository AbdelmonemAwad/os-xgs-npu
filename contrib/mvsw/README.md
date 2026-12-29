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
mvsw 0 2 stats [first last]          each port's counters, one line a port
mvsw 0 2 turns                       whether the coprocessor's programs take turns with it on the bus
mvsw 0 2 turns mend                  give back a turn that one of those programs has left taken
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

## Turns on the bus

An access is two steps: a command, and then its data. The coprocessor's network agent follows the front
ports' links through the same two registers, all the time. Unless the two take turns, each can be handed
the other's answer. For this tool that is a wrong value, which reading three times finds out. For the agent
it is a wrong state of a port, which it tells the host and keeps, for seconds or for minutes.

The coprocessor's own programs take turns by named semaphores: one for a single access, and one for each
group of registers that is itself reached by a command and its data, the PHYs' and the counters' among them.
Since 2026-12-29 the tool takes the same ones, in the same order
([#1504](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1504)):

- for one access, or for the few that make up one of a PHY's or a counter's;
- where the semaphores are not there, nobody is there to take turns with, and it works as it did before;
- a turn that is not free is waited for, three seconds at most. Then nothing more is read or written, the
  tool says "the switch's bus stayed taken by the coprocessor's own programs" and ends with 1.

**A run must not go away with a turn**, because most of the coprocessor's programs wait for theirs without
end. A run that was killed outright in the middle of an access, on an XGS 3300 on the same day, stopped the
switch's agent and three more programs, and the network agent answered the host no more until the turn was
given back by hand. So signals are held back while the tool has one. For the signal that nothing holds back,
the work is done by a child: the run waits for its end and gives back what a killed one has left, and when
the run is killed its child ends too, once it has given back what it has. Who has a turn is noted in
`/dev/shm/os-xgs-npu.mvsw`, so what a run left that was killed together with its child is given back by the
next one, once it has stayed taken for 1.2 seconds: in eleven minutes on each of two appliances nobody had a
turn for longer than 50 ms.

`turns` says which of the three it found. `switch.sh` and `switch_qos.py` see to it, before they ask the
switch, that the tool on the coprocessor is the one this host carries; an older one takes no turns.

Measured on 2026-12-29, 18,000 reads of one register that never changes by each tool, in turn: on an XGS 136 the
tool of before read 1,403 wrong and this one none, and the agent called two ports without a cable "up" beside
the first and none beside the second; on an XGS 3300 it was 9 and none
([the page](../../docs/measurements/switch-bus-2026-12-29.md)).

### A turn that one of the coprocessor's own programs has left

Those programs leave their turn taken when they are ended in the middle of an access, and nobody on the
coprocessor gives it back. On an XGS 3300 on 2026-12-29 the coprocessor's reader of its PHYs' temperatures was
ended by SIGTERM at different moments: after 13 of 34 runs a turn stayed taken, and the network agent answered
the host no more ([#1534](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1534)). Where it is the turn of
the PHYs alone the agent goes on, and each program that reads a PHY's temperature stays there for good.

`turns mend` gives such a turn back. It looks at all eleven of them for ten seconds, and a turn that was free
once in that time is left alone. The one for a single access comes first, and the others are then looked at for
ten seconds more, because a program that has a group's turn may only be waiting for that one. It says what it
gave back, or `no turn is left taken`. When there are more turns than one, it takes the others away: that is what is
left when the program with that turn was alive after all. In the first ten minutes after the coprocessor's start
it does nothing and says so, because nobody has measured how long a turn lasts while the ports are set up.

The host asks for it on three occasions. `scripts/xgs/fastpath.py`, which OPNsense's cron runs once a minute,
starts `scripts/xgs/turns.py` when the network agent answers nothing while the fast path does, and every ten
minutes otherwise. `scripts/xgs/npu-run.sh` asks for it when it has ended a command on the coprocessor's console
that was not through in its time.

## Building it, and why it is freestanding

The coprocessor has a `cc` with no `cc1`, so nothing can be built there. It runs **glibc 2.27**,
while the cross toolchain to hand targets a far newer one - so a dynamically linked binary will not
load, and a statically linked one is seven hundred kilobytes. The only way onto the box is base64
through the same 115200 console.

With no libc at all it is sixty-odd kilobytes, uses seventeen system calls and its own hex printer, and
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

**The binary is in the repository** since 2026-10-17, because the appliances need it and cannot build it: the host is FreeBSD on amd64 and the coprocessor has a `cc` with no `cc1`. `scripts/xgs/switch-jumbo.sh` puts it on the coprocessor's `/persistent` and runs it at every boot. The one committed was built with `make` in WSL (Ubuntu's gcc-aarch64-linux-gnu): 66,280 bytes, md5 `07911a47f0da6a2d667fbed8f53fd62c`, sha256 `5b8441b1753a425a2295de856888324e0c953cce279e580069b617b8c5b9a052`. A rebuild with another compiler may differ byte for byte; the script compares the copy on the coprocessor with whatever the host carries, so a new build replaces the old one at the next boot, or before `switch.sh` or `switch_qos.py` next asks the switch.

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
as the 3300. Shipping it over the console there: 500 characters a line, not 1,000 (those arrived with a
garbled byte), and mind that `fold` leaves the last line without a newline, which `read` then skips.

**The tool of before 2026-12-29 can take a linked port down there.** It took no turns, and the network
agent took an answer meant for it for the state of a port. 300 reads in 26 seconds took one port down for
two seconds, and two runs before that none
([2026-10-24](../../docs/measurements/switch-frame-limit-2026-10-24.md)). In a test that read and wrote the
switch by hand on 2026-11-30 the agent reported Port8 down for 4 min 27 s while it was linked and frames
kept arriving on it, and later F2's empty cage up for 3 min 10 s, during a pass that only read
([#1240](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1240)). OPNsense goes by what the agent
reports, and takes such a port for one without a cable. After a run of that tool compare every port's
`ifconfig` with its cable: `ifconfig <port> media autoselect` - or the medium the port is set to - put Port8
right that day, and a restart of the appliance puts all of them right. Nothing that os-xgs-npu or its
plugins run by themselves uses the tool on the XGS 87 to 138: `switch.sh` and `switch_qos.py show`, which
are run by hand, put this one there first.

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
