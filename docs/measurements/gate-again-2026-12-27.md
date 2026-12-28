<!-- reviewed: 2026-12-28 -->
# Hardware offloading switched off and on again, measured, 2026-12-27

Issue [#1501](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1501): **Hardware offloading** in **XGS: Settings**
switched off and on again while a download is in hardware. **Measured with v0.2.0-alpha.5: on the XGS 136 the download
stood still from then on, for good. On the XGS 3300 one that pauses between its answers did; one that never pauses
went on.** The script that writes the gate now has the driver let go of every connection in hardware as the gate is
shut, as each load of the rules does. The same downloads then go on, with about a second at most without a byte.

## Why it stood still

`offload.sh` writes one bit of the fast path's configuration, its gate. With the gate shut every frame goes to the
host and no new connection goes into hardware. A connection that was there already kept its entry in the fast path's
table.

In that entry the fast path follows the sequence numbers of a TCP connection, and a segment outside the window it has
seen is dropped. It sees nothing of what the host carries. After three seconds the next segments lie far outside: with
the gate open again they are dropped, and so is every one sent again.

Leaving the gate shut for longer is no way round it. After three minutes the entries were still in the driver's table
on both appliances: on the XGS 3300 the connection was lost all the same, on the XGS 136 both downloads went on.

A load of the firewall's rules is one. The driver lets go of every connection before each, and a download that had
stood still went on within four seconds of it.

On the XGS 3300 a download that never pauses went on. The fast path gave that connection up by its own rule of equal
segments, and the driver put it back into hardware without the check of the window, as it does with every connection
given up so (`dp.flow_revived` and `dp.tcp_unchecked`, one more each).

## Measured

One TCP connection a row, carried from port to port and in hardware. In its middle the gate was shut for three seconds
and opened again, with the script the appliance had. In every second row the driver was told to let go of its
connections right after the gate was shut, which is what the script does now. A connection that went on was looked at
for 25 seconds.

| appliance | the download | its entry | longest time without a byte | the connection |
|---|---|---|---|---|
| XGS 136 | one long one | kept, as before | 240 s, the test's own limit | the server gave it up after 80 s, the client was never told |
| XGS 136 | one long one | let go of | 0.4 s | went on, in hardware again |
| XGS 136 | 2,000,000 bytes at a time | kept, as before | 79.7 s | the client gave it up |
| XGS 136 | 2,000,000 bytes at a time | let go of | 0.0 s | went on, in hardware again |
| XGS 3300 | one long one | kept, as before | 0.0 s | went on, in hardware again |
| XGS 3300 | one long one | let go of | 0.9 s | went on, in hardware again |
| XGS 3300 | 2,000,000 bytes at a time | kept, as before | 21.6 s | the client gave it up |
| XGS 3300 | 2,000,000 bytes at a time | let go of | 0.0 s | went on, in hardware again |

![The XGS 136 with the driver of v0.2.0-alpha.5: with their entries kept both downloads are carried by nobody four seconds after the gate is open again and are given up; let go of, both go on in hardware](../images/measurements/gate-again-2026-12-27/136.png)

![The XGS 3300 with the driver of v0.2.0-alpha.5: with its entry kept the download of 2,000,000 bytes at a time is carried by nobody and given up after 21.6 seconds, and the long one goes on; let go of, both go on in hardware](../images/measurements/gate-again-2026-12-27/3300.png)

"Hardware" and "nobody" were read from the driver's table: what the coprocessor counted on the connection in two
seconds. "The host" was read from the port's own counter while the gate was shut.

The pause of about a second is that of a connection at full speed that is taken into hardware again. It is there at a
load of the rules too: with the gate left open and the driver told to let go of its connections it was 0.5, 0.0 and
0.0 seconds on the XGS 3300. So the download that never pauses, which had gone on by itself there, now has one.

### The script as it is now

| appliance | the download | longest time without a byte | the connection |
|---|---|---|---|
| XGS 136 | one long one | 0.0 s | went on, in hardware again |
| XGS 136 | 2,000,000 bytes at a time | 0.0 s | went on; with the host four seconds after, in hardware later |
| XGS 3300 | one long one | 1.1 s | went on, in hardware again |
| XGS 3300 | 2,000,000 bytes at a time | 0.0 s | went on, in hardware again |

![The XGS 3300 with the driver of v0.2.0-alpha.5 and the script as it is now: both downloads are in hardware again four seconds after the gate is open, the long one after 1.1 seconds without a byte](../images/measurements/gate-again-2026-12-27/3300-new.png)

### With the script of before: the gate shut for longer, and a load of the rules

| appliance | the download | what was done | longest time without a byte | the connection |
|---|---|---|---|---|
| XGS 3300 | 2,000,000 bytes at a time | shut for 180 seconds | 240 s, the test's own limit | never went on |
| XGS 136 | 2,000,000 bytes at a time | shut for 180 seconds | 0.1 s | went on, in hardware again |
| XGS 136 | one long one | shut for 180 seconds | 0.4 s | went on, in hardware again |
| XGS 3300 | 2,000,000 bytes at a time | the rules loaded 8 seconds after the gate was open | 12.0 s | went on, in hardware again |
| XGS 136 | 2,000,000 bytes at a time | the same | 9.6 s | went on, in hardware again |
| XGS 136 | one long one | the same | 9.4 s | went on, in hardware again |

## What it settles, and what not

- Both appliances ran the driver of v0.2.0-alpha.5. The last table's rows and the three loads of the rules are of a
  later build on the XGS 3300, which gave 0.1, 0.5, 21.6 and 0.0 seconds in the first table's rows. The XGS 87 to 126
  run the XGS 136's driver, the XGS 2100 to 3100 the XGS 3300's.
- The one long download with the gate shut for three minutes was not run on the XGS 3300, nor a load of the rules
  after it.
- TCP over IPv4 without translation. On the XGS 3300 a connection through a port forward stood still in the same way
  with its entry kept.
- UDP was not tried. The fast path checks no sequence numbers there.
