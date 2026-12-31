<!-- reviewed: 2026-12-30 -->
# Many connections in the inspection at once, and the frames lost there, measured, 2026-12-27

Issue [1482](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1482): with **Inspect, then hardware** on and
the Intrusion Detection in IPS mode, about two inspected frames in a thousand were lost under a load of many new
connections. Suricata had passed them. The driver no longer knew how to hand them back to the fast path.

**The driver keeps what each connection's frames need on their way back in a table, and two connections could
have one entry. Each place of the table holds four now, and the place is found with a better hash. Under the
same load one frame of 4,795,813 was lost on the XGS 136, and none of 1,412,361 on the XGS 3300.**

## What is kept, and how it was lost

The fast path puts its own header in front of every frame it sends to be inspected. Suricata gets the frame
without it. When the frame comes back, the driver puts the header on again, and it finds it by the frame's
addresses and ports: a table of 16,384 entries, one for each value of a hash. Where the frames of two
connections gave the same value, the later one's header took the place of the earlier one's. A frame of the
earlier one that was with Suricata at that moment came back to nothing, and was dropped. TCP sends it again. A UDP
datagram is gone.

The hash made it worse than chance. It was the kernel's `hash32_buf`, which multiplies by 33, and two ports
223 apart give it the same value. A computer that takes its ports one after another meets itself in the table
all the time.

## By calculation

How many of the directions being inspected have to share more room than there is, counted with the kernel's
own two hashes over made-up connections to one HTTPS port:

| who | connections in the inspection | one entry, `hash32_buf` | four entries, `hash32_buf` | four entries, `murmur3_32_hash` |
|---|---|---|---|---|
| one computer, ports in a row | 500 | 93.2 % | 1.0 % | 0 % |
| | 1,500 | 98.0 % | 61.9 % | 0.9 % |
| | 4,000 | 99.3 % | 88.3 % | 13.2 % |
| one computer, any port | 500 | 7.4 % | 0 % | 0 % |
| | 1,500 | 23.7 % | 1.0 % | 0.3 % |
| | 4,000 | 50.7 % | 12.0 % | 13.9 % |
| 200 computers | 500 | 6.2 % | 0 % | 0 % |
| | 1,500 | 18.5 % | 1.0 % | 0.7 % |
| | 4,000 | 39.5 % | 14.3 % | 14.5 % |

The first column of figures is the driver as it was, the last as it is. Sharing alone loses nothing: a frame is
lost only where the other's passes while it is with Suricata. A connection is in the inspection until its first
megabyte has passed or it ends, so 4,000 at once is a heavy load.

The table has as many entries as before, 16,384, now as 4,096 places of four. The entry used longest ago is
the one given up.

## Under load

Half an hour with a hundred streams each way through the appliance and new HTTP connections without a pause, about
10,000 a second. For the first twenty minutes OPNsense's Intrusion Detection, in IPS mode, inspected new ones:

![Frames given to Suricata in twenty minutes, and lost because the driver no longer knew the way back: on the XGS 136 7,862 of 4,819,774 before and 1 of 4,795,813 with the change, on the XGS 3300 3,534 of 1,452,459 before and none of 1,412,361 with the change](../images/measurements/inspect-table-2026-12-27/01-lost.png)

Before, one inspected frame in 613 was lost on the XGS 136, and one in 411 on the XGS 3300. With the change it was
one in the twenty minutes on the first, and none on the second.

## What it settles, and what not

- The counters are `dev.octep.0.dp.ips_nomd` and `dev.npuep.0.ips.nomd`, beside `dp.ips_rx` and `ips.rx`.
- A frame Suricata itself drops is not in them. Nor is one that never reaches it: netmap's queue in front of
  Suricata holds 1,024 frames and drops what arrives while it is full, which `netstat -id` counts for `oxips0`
  ([how many that is](release-check-2026-12-29.md#under-load-with-the-intrusion-detection-on)).
- The half hour before the change and after it ran the same commands. The number of connections in the
  inspection at one moment was not counted.
- `tools/test-inspector.py` fills one place with four connections and a fifth, and a table with 1,500 of a
  computer that takes its ports in a row.
