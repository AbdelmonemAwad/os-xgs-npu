<!-- reviewed: 2026-12-30 -->
# Front ports that stay dark brought back by the appliance itself, and a reload that did not finish, XGS 136 and XGS 3300, 2026-12-30

Two gaps in the recovery of the coprocessor were open. An appliance that starts without a front port, though its
coprocessor's fast path answers, was left as it was: nothing brought the ports back but a restart by hand
([1503](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1503)). And a recovery whose last step, OPNsense's own
reload of its interfaces, ended with an error counted as failed, whatever the ports had
([1502](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1502)). What is done now stands in
[the appliance's defaults](../octep/appliance-defaults.md). Here each case was made on purpose, on an XGS 136 (vendor
version 21) and on the second XGS 3300 of the lab (vendor version 22), both with OPNsense 26.7.11.

## A start without a front port

On the XGS 136 the coprocessor's network agent was stopped by a signal before the driver's first request, for good:
the driver was built with a wait there, for the trial alone. On the XGS 3300 the driver's bring-up was ended by hand
right after the network agent had answered, before it made a port. Nothing else was done by hand.

| | XGS 136 | XGS 3300 | XGS 3300, with the driver of v0.2.0-alpha.6 |
|---|---|---|---|
| the start ends without a front port, after the boot | 72 s | 77 s | 77 s |
| the recovery begins, after that | 409 s | 389 s | 442 s |
| it is over within | 92 s | 195 s | 189 s |
| front ports after it | 14 of 14 | 16 of 16 | 16 of 16 |
| the ports have what the configuration gives them | yes | yes | yes |
| the appliance restarted | no | no | no |

The check runs once a minute and asks for five minutes without a front port, counted from its own first look.

![Two starts of the XGS 136 with the coprocessor's network agent stopped for good, as the appliance has them. The first: its record says failed, Coprocessor; at 00:53:01 no front port has worked for 5 minutes, the coprocessor is reset, the ports are back after 45 s and the fast path answers again, taken up in place in 92 s. The second, with the agent behind the reset stopped as well: at 01:08:06 no front port works, and the appliance restarts itself; the start of 01:08:46 passed every step](../images/measurements/ports-back-2026-12-30/start-136.png)

## How the five minutes are counted

Two runs on the XGS 136 before the one in the table began their recovery only 927 and 1,055 seconds after the start had
ended. The check went by the frames that the front ports had received: one more, and the five minutes began anew. None
had come in. FreeBSD counts the multicasts that an appliance sends itself among the received ones, and the WAN's DHCPv6
client goes on sending them, each time after about twice the wait. One that sends router advertisements as well would
have waited longer still. So the check goes by the link now: as long as `ifconfig` has a front port as active, nothing
is done.

## An agent that stays silent after the reset too

The same start was made once more on the XGS 136, and this time the agent that comes up after the recovery's reset was
stopped before the driver's first request as well. The recovery began 407 seconds after the start had ended without a
port. 184 seconds later it said that the fast path answers again, that the network agent does not, and that no front
port works, and the appliance restarted itself at once. In the start that followed all 14 front ports were there 50
seconds after the kernel had begun, with everything that the configuration gives them, and no further restart came.

## A recovery whose reload does not finish

OPNsense's own reload of its interfaces (`rc.reload_all`) was made to end with an error once it had done its work. Then
the fast path was stopped on purpose, so that the appliance took the coprocessor up again by itself.

| the reload ends with an error | what the front ports have | what the appliance does | XGS 136 | XGS 3300 |
|---|---|---|---|---|
| once | everything | asks for it once more, and that one goes through | over in 133 s | over in 214 s |
| twice | everything | says so, and the recovery goes on | over in 122 s | over in 212 s |
| twice | one port without its address | names the port and what it lacks, and restarts itself | restarted in the same second | restarted a second later |

The third row's port lost its address by hand behind each of the two reloads. In the picture it is called by the name
its owner gave it; since later that day the log has OPNsense's own word for it, `opt3` or the like.

![The third row on the XGS 3300, from its log: the reload did not finish, is asked once more for 300 s at most, did not finish the second time either; missing: Port6 to 136 Port7 (oxp7), without its address; the appliance restarts itself a second later; and in the boot after it 16 front ports, the address on its port, and whole.py's line that the front ports' interfaces have all that the configuration gives them](../images/measurements/ports-back-2026-12-30/reload-3300.png)

After the restart all front ports were there again, the one that had lost its address with it: on the XGS 3300 90 seconds
after the start, on the XGS 136 50.

Before this change a recovery like the second row's counted as failed, and one like the third row's left the port without
its address until somebody restarted the appliance ([measured](recovery-3300-2026-12-28.md#a-recovery-that-does-not-finish)).

## Where the host does not reset the coprocessor

On an XGS 87, 87w, 107, 107w and 138 the host leaves the coprocessor as power-on left it: its reset values have run at
no boot there ([1050](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1050)). So whether the reset would be done is
asked before the driver is unloaded for it. With the answer no, nothing is touched, and the appliance restarts instead.

A copy of the recovery's script was run on the XGS 136 as if no front port worked, once with the board number of an XGS
107w and once with that of an XGS 138. Both times it said that the host does not reset the coprocessor of this model,
unloaded nothing and stopped nothing, and the front ports went on working. With the appliance's own number the same copy
went on to the driver's unload, where a stand-in ended it.

A restart of the appliance does start the coprocessor of an XGS 87 anew. Its owner's support bundle of 2026-11-21
([1204](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204)) has the coprocessor's own uptime every twenty seconds:
1,028 seconds at 22:20:53, then a restart of the appliance without its power taken away, and 162 seconds at 22:24:10. It
had begun 35 seconds after the first of the two, and nothing had pulsed its reset.

## Not tried

- An XGS 87, 107, 116, 126 or 138, and an XGS 2100 or 2300; vendor versions 21 and 23 on the XGS 3300, 22 and 23 on the
  XGS 136.
- An agent that did not come by itself, and one that refuses every port: `tools/test-fastpath.py` and
  `tools/test-agent-silent.py` alone.
- A reload ended at its limit of 300 seconds, and a recovery ended whole at its fifteen minutes: `tools/test-recover.py`
  and `tools/test-fastpath.py` alone.
- An appliance on which no front port has ever worked: `tools/test-fastpath.py` alone.
