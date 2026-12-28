<!-- reviewed: 2026-12-28 -->
# Captive Portal clients after a recovery in place, measured, 2026-12-28

Issue [#1510](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1510). After the coprocessor had been recovered in
place, the connections of a client logged in at the Captive Portal were made in hardware and given back at once, again
and again, and the host carried them. **With the changed drivers the first download after a recovery is in hardware,
with nothing done by hand.** Measured on an XGS 3300; the driver of the XGS 87 to 138 has the same change and was not
measured for it.

## Why

Each logged-in client is given to the coprocessor as a user of its own, and a connection made with a user it does not
have is given back at its next frame. `cp_users.py` compares the driver's list with the portal's sessions every two
seconds and writes it where it differs. After a recovery the driver is new and its list empty, so it was written two
seconds after the driver had attached, while commands can be sent only about 90 seconds later. The driver kept the list
and added nobody. It looked right from then on, so nobody wrote it again.

Now the list is refused until commands can be sent, and it holds only the users the coprocessor has taken. The next
look, two seconds later, writes what is missing.

## Measured

A computer logged in at the portal of the second XGS 3300 (vendor version 22) downloads for 12 seconds through a port
of 1 Gbit/s. "Made" is how many connections the whole appliance made in hardware meanwhile; the download's place is
looked at eight times.

With the driver as it was, the state after a recovery made by hand, the client missing from the coprocessor's table:

| the client in the table | made | in hardware | Mbit/s |
|---|---|---|---|
| yes | 2 | 8 of 8 | 896 |
| no | 13 | 0 of 8 | 933, by the host |

With the changed driver, around a recovery that was caused on purpose:

| | the client in the table | made | in hardware | Mbit/s | the host's processors busy |
|---|---|---|---|---|---|
| before it | yes | 2 | 8 of 8 | 939 | 1.9 % |
| straight after it | yes | 2 | 8 of 8 | 729 | 1.7 % |
| half a minute later | yes | 2 | 8 of 8 | 988 | 1.5 % |

![The XGS 3300: a Captive Portal client's download is in hardware at eight looks of eight before the coprocessor is stopped on purpose, straight after the fast path is taken up in place in 193 seconds, and half a minute later](../images/measurements/portal-recovery-2026-12-28/3300.png)

The first download after the recovery was slower than the others. That was seen once and not looked into.

## Until the change is on an appliance

After a recovery, in **XGS: Settings** turn **Captive Portal clients in hardware** off and save, then on and save. The
list is written again and the next connections stay in hardware: 8 looks of 8 and 942 Mbit/s with the driver as it was.
