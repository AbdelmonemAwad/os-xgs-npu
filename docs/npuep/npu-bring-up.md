<!-- reviewed: 2027-01-02 -->
# Bringing the NPU out of reset

On a desktop XGS the coprocessor (the NPU) is held in reset when the power comes on, and the host has to
release it. It does so through a small USB chip on the board. FreeBSD attaches that chip by itself, and no
vendor code is needed. This page says how the reset works, how to do it, and what to see afterwards.

## In short

- The reset hangs off an **MCP2210**, a USB-to-SPI bridge on the appliance's internal USB. Three of its pins
  reach the coprocessor: GP0, GP3 and GP5.
- A reset is a **pulse**: drive the three pins to the board's *hold* value, wait half a second, then drive
  them to its *release* value. After a cold start, the release value alone does nothing.
- The two values depend on the board: [the table](#the-per-board-table). On the XGS 126 and 136, *hold* is
  `0xFFFF` and *release* is `0xFFD7`, with the mask `0x0029`.
- A power cycle puts the coprocessor back into reset, so it gets the pulse at every boot. With os-xgs-npu
  installed, the boot hook `early/06-npuctl` gives it.
- On a running system, **unload the coprocessor's driver first**: [why, and in which
  order](#on-a-running-system).

os-xgs-npu's tool for this is `mcp2210.py`:

```sh
cd /usr/local/opnsense/scripts/npuctl
python3 mcp2210.py status     # reads the bridge and changes nothing
python3 mcp2210.py pulse      # hold, half a second, release: this resets the coprocessor
```

It gives the pulse only on boards where that has been done before, and says so where it refuses.

## The bridge

An **MCP2210 USB-to-SPI bridge**, USB ids `04d8:00de`, sits on the appliance's internal USB. FreeBSD sees it
without any help:

```
ugen0.2: <MCP2210 USB to SPI Master Microchip Technology, Inc.> at usbus0
usbhid0: <... MCP2210 USB to SPI Master ...> on usbus0
  hidbus0: <HID bus> on usbhid0
```

Nothing claims the bus below that, so there is no device node until `hidraw` is loaded:

```sh
kldload hidraw        # or hidraw_load="YES" in /boot/loader.conf.local
```

The bridge is then `/dev/hidraw0`, as long as no other HID device is plugged in. Every HID device gets a
node, numbered in the order in which they attach, so a USB keyboard or a UPS can be `hidraw0` instead.
`mcp2210.py` therefore finds the bridge by its USB ids, which each node shows in `dev.hidraw.N.%pnpinfo`.
FreeBSD's hidraw takes the same bare 64-byte reports as Linux's, with no report-ID byte in front.

Three of the bridge's nine pins are wired to the coprocessor: **GP0, GP3 and GP5**, mask `0x0029`. The
vendor's tool always drives the three together. Its code therefore does not show which pin is the reset
and which one switches the SPI bus.

**The XGS 3300 has this bridge too, but there it does not hold the coprocessor.** `mcp2210.py status` shows
all nine pins as inputs (`dir 0x01ff`), and every one of them reads 0. That is neither the *hold* nor the
*release* state of any board in the table. An OCTEON TX coprocessor starts by itself, and the pins are not
driven on those boards: the tool refuses. Everything below is about the ARMADA boards, where the
pins are outputs and the factory state is *hold*.

## It must be a pulse

After a cold start, writing the *release* value alone does nothing: the coprocessor stays silent, without a
single receive interrupt on its console. Driving the pins to *hold* first and then to *release* starts it
every time. The vendor's own tool writes the same pair:

```
gpio_write(hold value,    mask 0x0029)
wait 0.5 s
gpio_write(release value, mask 0x0029)
wait 1 s, then read the pins back
```

`gpio_write` does this for every pin in the mask: it makes the pin a GPIO, makes it an output, and puts the
wanted level into the output value. It writes these as the chip settings (`0x21`), and then writes the live
values (`0x30`). Pins outside the mask stay as they were.

These settings are **volatile**. A power cycle brings the factory state back, and the coprocessor is held
again.

**Do not write the *release* state into the bridge's NVRAM to make it last.** The NVRAM holds the state at
power-on, which decides whether the coprocessor comes up held, and a power cycle does not undo a write to
it. os-xgs-npu never writes it. Nor does it write the bridge's EEPROM, where the assembly number is.

## On a running system

**A reset under a loaded driver stops the host.** The driver reads the coprocessor's memory over PCIe, and a
read from an endpoint in reset never completes. There is no panic and no message, and only a power cycle
helps. The order is therefore:

1. If you can reach the coprocessor's own system, run `sync` there. To its file system on the eMMC, a reset
   is a power cut.
2. Unload the driver, and check that it is gone: `kldunload npuep; kldstat -m pci/npuep`. The front ports go
   with it.
3. Give the pulse.
4. Wait until the coprocessor's PCIe endpoint answers in **configuration space**. On the XGS 136,
   `pciconf -r pci0:1:0:0 0:1` reads all ones until then; it takes about half a minute. Configuration space
   is safe to poll. The endpoint's memory is not: reading it too early stops the host in the same way.
5. Load the driver: `kldload npuep`.

`contrib/npuep/reload.sh` does steps 2 to 5 and then puts the interfaces back.

## The protocol

64-byte reports, written to and read from the hidraw node.

| Command | What it does | Fields |
|---------|--------------|--------|
| `0x20` | reads the chip settings | reply `[4..12]` what each pin is, `[13..14]` output value LE16, `[15..16]` direction LE16 (**1 = input**), `[17]` other |
| `0x21` | writes the chip settings | the same fields, in the request |
| `0x30` | writes the pins' live values | request `[4]` low byte, `[5]` high byte. A reply of `0xFB` means that another master owns the bus |
| `0x31` | reads the pins' live values | reply `[4..5]` |
| `0x32` | **writes** the pins' live direction; it is not a read | request `[4..5]`, 1 = input |
| `0x33` | reads the pins' live direction. The one in `0x20` is the chip settings' copy | reply `[4..5]`, 1 = input |
| `0x50` | reads the EEPROM | `[1]` address in, `[2]` address and `[3]` data out |
| `0x61`, sub-command `0x20` | reads the power-on settings from the NVRAM | the same layout as `0x20` |

A command that the chip does not know is answered with the status `0xF9`.

### Replies that look right and are not

Three things were measured, and each of them gives data that looks correct:

- **A reply only rewrites the bytes it needs.** The rest of the 64 bytes is still the reply before it. A field
  that a command does not document shows old data in the right place.
- **The queue can get out of step.** After one report too many, every read returns the answer to the command
  before. After one too few, the next read waits until its time runs out, which looks as if the chip did
  not know the command.
- **The first command after opening the device is lost more often than not.**

So empty the queue before every command, check that the first byte of the reply is the command that was
sent, try again when it is not, and never read without a time limit. `mcp2210.py` does all four.

## The per-board table

The assembly number is in the bridge's own EEPROM, bytes 0 and 1, as `(byte0 << 8) | byte1`. It chooses the
values, and **they are not the same on every board**: *hold* on an XGS 116, 126, 136 and 138 is *release* on
an XGS 87 and 107.

| Assembly | Models | *hold* | *release* | Driven by this project |
|----------|--------|--------|-----------|------------------------|
| AMDA0200 | XGS 87, 107 | `0xFFD7` | `0xFFFF` | not yet: [#1050](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1050) |
| **AMDA0201** | **XGS 126, 136** | **`0xFFFF`** | **`0xFFD7`** | **yes, at every boot of the lab's XGS 136** |
| AMDA0202 to 0205 | the 1U and 2U models | `0xFFDF` | `0xFFF7` | no: the coprocessor starts by itself |
| AMDA0208 | XGS 116 | `0xFFFF` | `0xFFD7` | yes, on an owner's XGS 116: [#1040](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1040) |
| AMDA0224 | XGS 138 | `0xFFFF` | `0xFFD7` | not yet: [#1050](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1050) |

A model with Wi-Fi has the same assembly number as the one without. The values are the vendor's.

The number in the bridge also names the board while the coprocessor is still in reset. The host's SMBIOS has
it as well, in a less handy place: `smbios.planar.product` is `XGS` on every model,
`smbios.planar.version` is not the model either, and the assembly number is part of `smbios.planar.serial`,
together with the unit's serial number.

## What you should see

Once released, the coprocessor boots its own system. Its console is the host's `uart2`, at `0x3E8`, IRQ 3:

```
BootROM - 2.03
Starting CP-0 IOROM 1.07
Booting from SPI NOR flash 0
  Comphy lanes 0-3 as PCIe
  SVC: DEV ID: CN913x
mv_ddr: 10.22.03, SNPS DDR 1D and 2D training passed
NOTICE:  BL1: v2.2(release) (Marvell-10.22.03)
U-Boot 2019.10-10.22.03
  Net: eth0: mvpp2-0, eth1: mvpp2-2, ...
Linux 4.14.207-10.22.03
  Machine model: Sophos XGS126/136
  root=/dev/mmcblk0p3   isolcpus=1-3 nohz_full=1-3 rcu_nocbs=1-3
  armada-ep: pcinet: mvmgmt0: netdev registered
Waiting for host driver handshake to complete
```

The last line means that the coprocessor is up and waits for the host's driver.

### Reading that console without breaking it

FreeBSD finds that port by itself, through ACPI. It needs no line in the loader's files, on no model. Its number is
not the same everywhere: `uart2` on the XGS 136 r1, `uart4` on an XGS 107, where it has IRQ 5. On an XGS 116 it is at
`0x3E8` on some starts, and on others the port is at `0x2F8`
([#1178](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1178)). This prints the device, and where it was found:

```sh
sh /usr/local/opnsense/scripts/xgs/console-dev.sh -v
```

Then **turn the echo off before you read it**, here on the XGS 136 r1:

```sh
stty -f /dev/cuau2.init 115200 cs8 -parenb -cstopb clocal -crtscts -ixon -ixoff \
        -hupcl raw -echo -echoe -echok -echonl -isig -icanon -iexten -opost
```

Otherwise the host's terminal layer sends every byte that the coprocessor writes straight back to it. During
the three seconds before U-Boot starts Linux, that stops the boot, and U-Boot then takes the coprocessor's
own messages for commands:

```
Autoboot in 3 seconds - press SPACE to stop...
Marvell>> in RAM -o stop..
syntax error
```

The coprocessor then sits at the bootloader's prompt and tries to boot from the network. It looks like a
hardware fault, and it is not one.

**Never read the coprocessor's console with a blocking read from a session on the host's own console.** That
hangs the machine, and only a power cycle helps. Read it in the background, with a time limit.

## Corrections

- **2026-11-05:** this page called `0x32` a read of the pins' live values. It writes their direction.
  `mcp2210.py` had sent it with an empty payload, which made all nine pins outputs: after a boot's pulse on
  the XGS 136, `0x33` read `0x0000` while `0x20` said `0x01d6`. The page had also said that after the
  *release* value alone the pins read back correctly. What was read there was the reply before.
- **2026-12-30:** this page said that only AMDA0201 had been driven on hardware. AMDA0208 has been too, on an
  owner's XGS 116.
- **2026-12-31:** this page gave the UART lines without saying that they are the XGS 136's.
- **2027-01-02:** this page said that FreeBSD does not look for `uart2` on the XGS 136 by default, and gave four
  `hint.uart.2` lines for the loader. FreeBSD 15.1 finds the port there without them, and the lines are out.
