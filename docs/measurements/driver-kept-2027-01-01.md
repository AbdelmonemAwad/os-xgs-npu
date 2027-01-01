<!-- reviewed: 2027-01-01 -->
# A driver that does not work, and the one before it back in its place, XGS 136 and XGS 3300, 2027-01-01

An update writes the driver of its release over the one that runs, and the next start of the appliance loads it. Where
that one does not work there is no WAN to fetch a mended one through, and the driver that had worked until then was
gone. Now the driver that last worked is kept, and takes its place again by itself
([what is done, and when](../octep/appliance-defaults.md)). Here each case was made on purpose on an XGS 136 (vendor
version 21) with OPNsense 26.7.11p3, and the drivers that do not work once more on an XGS 3300 (vendor version 22),
[further down](#the-same-on-an-xgs-3300).

The driver was this project's own with one place of its source changed for the trial. It was installed as an owner
installs a release, by the appliance's own updater, which builds the driver on the appliance, and then the appliance was
restarted in order. Nothing else was done by hand until its front ports were back. The driver of v1.0.0-beta.1 had
worked for more than ten minutes before the first trial, and was the one kept.

## Three drivers that do not work

| the driver installed | what its start did | the driver that last worked is in its place | front ports back |
|---|---|---|---|
| never brings a front port up | the boot ended after 75 s without a front port | after 6 min 57 s, in the same start | after 7 min 52 s |
| needs a function that no kernel has | the kernel did not take it | after 6 s, in the same start | after 64 s |
| stops the kernel as it starts | a panic after 7 s, and one more in the start behind it | 6 s into the third start | 70 s into the third start |

Each time is counted from the first line of the kernel in that start. A start with a driver that works has its front
ports after about the same 64 to 70 s. With the first driver the wait is the five minutes that a front port is given
before anything is done for it ([how they are counted](ports-back-2026-12-30.md#how-the-five-minutes-are-counted)); the
exchange itself lies between the unloading of the driver and the reset of the coprocessor.

The third driver kept the appliance away for 18 min 24 s in all. OPNsense's kernel debugger writes the trace of every
thread to the serial console before it restarts the appliance, and that took 7 min 40 s after each of the two panics.

The first of the three was tried twice. The second time, with the last state of this work, the exchange came after
7 min 29 s and the links of the front ports after 8 min 23 s.

## What the owner sees

**XGS: Updates** names it in the row of the driver, for as long as the driver of the installed release is not the one
in place:

![XGS: Updates on the XGS 136: the row Driver says that the driver of the installed release did not work here, so the one that last worked is in its place](../images/measurements/driver-kept-2027-01-01/01-xgs-updates-the-driver-row.png)

The log has the moment and both drivers, each by the first twelve figures of its checksum:

![The log of the XGS 136: at 23:40:01 no front port has worked for 6 minutes, at 23:40:05 the driver that last worked here is in its place](../images/measurements/driver-kept-2027-01-01/02-the-log.png)

**XGS: Problem Reports** has one report of it, which waits there until the owner sends it, as any other does:

![XGS: Problem Reports on the XGS 136: a row with the kind "driver put back"](../images/measurements/driver-kept-2027-01-01/03-xgs-problem-reports.png)

## A later release with the same driver

The release behind such a one can bring the same driver again, only with other words in its comments. It was installed
in the same way while the kept driver was in place. The updater built it, saw that it is the driver that did not work
here, and left the kept one where it was. Nothing waited for a restart. After a restart the kept driver had its front
ports again.

## A later release that works

Then came a release with the driver of v1.0.0-beta.1 itself, while that driver was in place as the kept one. The
updater took the signed prebuilt module, saw that it is the driver already running, and said that nothing waits for a
restart. **XGS: Updates** no longer said anything about the driver, and a restart brought it up as before.

A release with another driver that works was installed behind it and the appliance restarted. The driver kept was still
the one before it. Once the front ports of the new one had had their link for ten minutes, 11 min 17 s after the
kernel's first line, the new one was kept in its stead.

## Two that do not work, one after the other

The release behind that one brought no front port up again, with a driver other than the first. After 7 min 42 s the
driver of the release just before it was back in its place, not the older one of the first trials, and the front ports
had their link 50 s later. The report in **XGS: Problem Reports** is still one, and counts one more.

The same release was then installed once more. Its driver is known not to have worked here, so the updater left the kept
one where it was, and the restart behind it was like any other.

## Neither of the two works

Where the reason is not the driver, the one that worked before does no better. For this trial the kept driver was
exchanged by hand for one that brings no front port up, and a release with another such driver was installed.

| start | the driver | what was done | after |
|---|---|---|---|
| first | the release's | the coprocessor was taken up again, now with the kept driver | 7 min 26 s |
| | the kept one | no front port had come up a minute later: the appliance was restarted | 9 min 54 s |
| second | the kept one | the coprocessor was taken up again, and then the appliance restarted | 7 min 53 s, 10 min 20 s |
| third | the release's, put back before it was loaded | the same once more | 6 min 54 s, 9 min 22 s |
| fourth | the release's | nothing: the appliance was left up, for somebody to look at | 7 min 54 s |

Each time is counted from the kernel's first line in that start; all four together took 39 min 26 s. The boot itself
ended as usual each time, after 75 s. In the fourth start the log says:

```text
no front port has worked for 5 minutes, and nothing says that the fast path has stopped: the coprocessor's network
agent, which brings them up, refuses each, and 3 restarts of the appliance have not brought one back - left up for
somebody to look at
```

The row of the driver in **XGS: Updates** says from the third start on that the driver that last worked did no better,
so the driver is not the reason, and a second report in **XGS: Problem Reports** says the same. The trial was ended after 22 min of the fourth start, from the boot environment of
before, and there the front ports came up as always.

## The same on an XGS 3300

The XGS 3300 has the other of the two drivers, octep.ko, and the three were made of it in the same way. v1.0.0-beta.1
was running there, and its driver was kept by the update to the release that keeps one, for its front ports had had
their link for longer than ten minutes.

| the driver installed | what its start did | the driver that last worked is in its place | front ports back |
|---|---|---|---|
| does not start the coprocessor's data path | no front port came up, and the driver let go of the coprocessor 18 s after the kernel began | after 5 min 54 s, and the appliance was restarted | 2 min 2 s into the second start |
| needs a function that no kernel has | the kernel did not take it | after 7 s, in the same start | after 1 min 51 s |
| stops the kernel as it starts | a panic after 6 s, and one more in the start behind it | 8 s into the third start | 2 min 2 s into the third start |

Each time is counted from the first line of the kernel in that start. A start with a driver that works had its front
ports after 1 min 31 s to 2 min 2 s. The two traces of the third driver took 9 min 44 s and 9 min 56 s on the serial
console, and the appliance was away for 22 min 29 s in all.

**The first of the three showed a gap, which was closed before the table was measured.** The coprocessor that such a
driver has let go of looks like one that has stopped, and a stop is no reason to exchange a driver that worked. So the
appliance tried to take it up again, could not, and restarted with the same driver; the kept one came only behind the
second of two such starts, 13 min 23 s after the first line of the first, and the front ports after 15 min 7 s. Now it is
asked whether a front port has come up at all since the driver was loaded. Where none has, the kept driver is put in its
place by that first recovery: the front ports are back 8 min 25 s after the first line of the first start.

**Another driver that works** was installed behind them and the appliance restarted. A second restart came before its
front ports had had their link for ten minutes: the driver kept stayed the one before it, and the restart was not
counted against the new one. In the start behind that the new one was kept, 12 min 49 s after the kernel's first line.

## The next kernel

When OPNsense brings a new kernel, the driver has to be built for it before the restart. While the kept driver is in
place it is the one that is built, from its own sources, which are kept with it. Tried with the kernel before the one
running (26.7.11p2), on copies of the files:

| | the driver taken | built for the next kernel |
|---|---|---|
| with the library of prebuilt drivers | the kept one, signed | yes |
| without it | the kept one, built on the appliance from its ten sources | yes, 575,296 bytes, as before |

## Not tried

- **A hang of the appliance, and a reset by its hardware watchdog**, as the driver loads. Both are counted like a
  panic, as a start that did not get through; here it was the panic alone that was made.
- **No cable in any front port.** A driver counts as one that works once a port has had its link for ten minutes. With
  nothing plugged in for ten minutes the start counts as one that got through, and the driver kept stays the one before.
- **An XGS 87, 87w, 107, 107w and 138.** Their coprocessor is not taken up again while the appliance runs, so the kept
  driver comes back with a restart there. That was run with stand-ins for the appliance, not on one.
