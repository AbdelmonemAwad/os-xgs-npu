<!-- reviewed: 2027-01-02 -->
# A port that its LAGG no longer sends by, with its link still up: what becomes of its connections in hardware, XGS 3300 and XGS 136, 2027-01-02

Each direction of a connection in hardware leaves by the port it was made with. When a port loses its link, both
drivers give its connections back to the host, and the LAGG sends them by another port. A port can also go out of use
with its link up: the other end takes it out of its LACP group, or in failover the first port is back and the second
waits again. By such a port the LAGG at the other end takes nothing in. Nothing told the drivers of that
([1642](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1642)).

![Twelve streams through a LAGG of two ports of which one is taken out, with the driver of 1.0.0-beta.1 and with this change](../images/measurements/lag-member-out-2027-01-02/01-before-and-after.png)

## How it was measured

- **The appliances**: an XGS 3300 (vendor version 22) and an XGS 136 (vendor version 21), OPNsense 26.7.11, two cables
  between them, and the two ports of each in one LAGG. Each was the sender in turn, and the other one the receiver.
  Before with the drivers of 1.0.0-beta.1, after with this change.
- **The traffic**: twelve streams at once, from a computer behind the sender to the receiver itself: four by TCP, four
  by UDP with an answer to each piece, and four by UDP one way. Each sends 1,000 bytes a hundred times a second, for 26
  seconds. It is test traffic in the lab.
- **The event**, after eight seconds: with LACP the receiver takes its second port out of its group, and the port keeps
  its link. In failover the first cable has no link when the streams begin, and gets it back.
- **The LAGGs were made by hand for the runs**, and OPNsense's link hook was held back. In the lab each of these ports
  is an interface of its own, which OPNsense sets up again at each return of its link, and then the port has its own
  address in the middle of the LAGG. OPNsense's own page takes no such port into a LAGG.
- **Of the four runs with this change** two were with `dev.octep.0.dp.link_extra` at 0 on the XGS 3300, a setting of the
  lab's own, and two with the default. The ports of a LAGG are read once a second with both.
- **What is read**: each end says what it got and where nothing came for a quarter of a second, and every frame that
  arrives at either port of the receiver is captured. So for each stream it is known which port it came by, and until
  when.

LACP has its short time-out on both sides: an end that hears nothing for three seconds stops sending by a port. With the
long one it takes up to 90 seconds, and until then the host's own frames are lost as well.

## With LACP: the other end takes the port out

Of the twelve streams of a run, with the longest pause of each:

| Sender | Carried with | Nothing more came | Stood still and went on | The pause, UDP | The pause, TCP | Undisturbed |
|---|---|---|---|---|---|---|
| XGS 3300 | 1.0.0-beta.1, two runs | 5 and 7 | none |  |  | 7 and 5 |
|  | this change, four runs | none | 8, 4, 5 and 5 | 5.9 to 6.5 s | 5.3 to 9.5 s | 4, 8, 7 and 7 |
|  | the host alone, three runs | 1, 0 and 0 | 11, 12 and 12 | 3.0 to 5.9 s | 3.1 to 9.3 s | none |
| XGS 136 | 1.0.0-beta.1, two runs | 4 and 4 | 3 and 3 |  | 0.5 to 0.8 s | 5 and 5 |
|  | this change, four runs | none | 9, 6, 8 and 4 | 5.9 to 6.4 s | 1.3 to 3.1 s | 3, 6, 4 and 8 |
|  | the host alone, three runs | 0, 0 and 1 | 12, 12 and 11 | 3.0 to 5.9 s | 3.1 to 9.3 s | none |

- What left by the port that was taken out is what stops with 1.0.0-beta.1, in hardware: the other streams left by the
  port that stays. On the XGS 136 a TCP connection helped itself: half a second without an answer, and it went back to
  the host. UDP did not.
- With the change these go on after 5.9 to 6.5 s. Six of them are LACP's own, with its short time-out: three until the
  port is out for want of an answer, and FreeBSD then sends nothing for three more, by either port, once the ports in
  use have changed. So by the host alone every stream stands still, those by the port that stays as well; in hardware
  they go on undisturbed. TCP begins again with its next try, and that can come later.
- By the host alone one TCP stream had not begun again when the run ended, in two of the six runs: TCP tries ever more
  seldom.

## In failover: the first port is back

| Sender | Carried with | Nothing more came | Stood still and went on | The pause, UDP | The pause, TCP | Undisturbed |
|---|---|---|---|---|---|---|
| XGS 3300 | 1.0.0-beta.1 | 12 | none |  |  | none |
|  | this change, four runs | none | 4, 4, 0 and 4 |  | 0.6 to 1.0 s | 8, 8, 12 and 8 |
|  | the host alone, three runs | none | 4, 4 and 12 | 0.4 s | 0.5 to 1.7 s | 8, 8 and 0 |
| XGS 136 | 1.0.0-beta.1 | 8 | 4 |  | 0.5 s | none |
|  | this change, four runs | none | 12, 12, 9 and 12 | 0.6 to 1.2 s | 0.5 to 1.3 s | 0, 0, 3 and 0 |
|  | the host alone, three runs | none | 4, 4 and 4 |  | 0.3 to 0.6 s | 8, 8 and 8 |

- While the first port is without a link, everything goes by the second one. Once the first is back, the LAGG sends by
  it again. With 1.0.0-beta.1 everything in hardware went on leaving by the second, and nothing of it arrived.
- With the change it goes on by the first port within 1.3 s. By the host alone UDP stood still for 0.4 s in one of the
  six runs and for less than a quarter of a second in the others, and a TCP connection for 0.3 to 1.7 s as well.
- The driver asks once a second, so the pause in hardware depends on when it asks: on the XGS 3300 less than a quarter
  of a second for UDP in all four runs, on the XGS 136 0.6 to 1.2 s.

## What the drivers do now

Once a second they ask the LAGG of each port that has a link whether it sends by that port. Where it does not, the
connections that leave by it go back to the host, and no connection is made that leaves by it until the LAGG sends by it
again. `dev.npuep.0.flow.port_down_out` on the XGS 87 to 138 and `dev.octep.0.dp.flow_port_down` on the XGS 2100 to
3300 count the connections given back, as they do for a port without a link.

**Half an hour under load**, on the XGS 3300 and on the XGS 136, with this change and the driver's other changes of
those days: no closing refused, and no front port that stopped receiving
([both](behind-a-bridge-2027-01-01.md#with-all-of-the-days-changes)).

## What was not measured

- A LAGG to a switch: the other end was the other appliance, and a LAGG as well. What the driver asks is its own side's.
  In failover a switch without a LAGG takes frames in by both ports, so that what is lost there is another thing.
- A LAGG of more than two ports.
- An XGS 87 to 126, 138, 2100, 2300 and 3100: the same two drivers run on them.
