<!-- reviewed: 2026-12-18 -->
# The boot screen of 0.2.0-alpha.4 on the XGS 136 and the second XGS 3300, 2026-12-18

Before 0.2.0-alpha.4 was released, its candidate was installed on the XGS 136 and the second XGS 3300
the way an owner updates (XGS: Updates, following the branch `rc-0.2.0-alpha.4`), each appliance was
restarted, and its serial console was read at 38400 baud. The boot screen is described in
[boot-screen.md](../boot-screen.md); the pictures below are the last frame each console drew, its lines
as they came over the serial line.

## Two families, eight stages each

![The XGS 136's serial console at 15:47 UTC: the heading XGS image - based on OPNsense 26.7, XGS 136 - ARMADA; eight stages, each PASS, the coprocessor's in 45.2 s; boot done in 74.4 s, 8 PASS, kept in XGS: Boot Records, and the credit line](../images/measurements/boot-screen-2026-12-18/02-xgs136-stages.png)

![The second XGS 3300's serial console at 15:47 UTC: XGS 3300 - OCTEON TX; eight stages, each PASS; under the coprocessor's, OCTEON TX, taken up again once: front ports ready after 216s; boot done in 4 min 8 s](../images/measurements/boot-screen-2026-12-18/01-xgs3300-stages.png)

| | family | boot | stage 2, the coprocessor | stages | record |
|---|---|---|---|---|---|
| XGS 136 | ARMADA | 74.4 s | 45.2 s | 8 PASS | `20261218T154739Z` |
| second XGS 3300 | OCTEON TX | 4 min 8 s | 3 min 35 s, taken up again once | 8 PASS | `20261218T154730Z` |

On the XGS 3300 the coprocessor's readiness register lost its magic during the bring-up, as it has on
this appliance before ([768](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/768)); the bring-up
took it up again by itself ([1340](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1340)) and the front
ports were ready at 216 s. Before 1340 the same boot ended with no front ports until `recover.sh` was run
by hand. Why the coprocessor resets there is still not known.

## A copy whose credit line was changed

On the XGS 3300 the credit line in `bootscreen.py` was changed by hand and the appliance restarted.
The boot screen drew no stage: every line of the boot went to the console, as before 0.2.0-alpha.4,
and the boot's record says why (`mode` `lines`, `design` `altered: its credit, origin, stages or panel
frame are not this project's, so the boot is shown with every line`). The file was then put back as
released.

![The second XGS 3300's serial console at 15:57 UTC, with the credit line changed: the bring-up's own lines one after another, from loaded /boot/modules/octep.ko to the coprocessor taken as gone and taken up again, then the login prompt; no stage drawn](../images/measurements/boot-screen-2026-12-18/03-xgs3300-altered-copy.png)

| | boot | stage 2 | shown | record |
|---|---|---|---|---|
| second XGS 3300, credit changed | 4 min 8 s | 215 s | every line, no stage | `20261218T155704Z`, `mode` `lines`, `design` `altered` |

The check is a mark, not a lock: it sits in the same file, and a copy that changes both the design and
the check passes it. What it does is keep a copy that only renames from drawing this design as its own.

## The rest of the release, on the same two appliances

| what | where | result |
|---|---|---|
| A port check while another caller holds the coprocessor's console ([1339](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1339)) | XGS 136 | `not_asked`, `console_busy` after 5 s; the holder finished |
| `oxips0` given an address and the address taken away ([1341](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1341)) | both | both commands returned 0, no kernel stop. On the XGS 3300 the old call did not fault - it wrote into the driver's own memory - so there this shows only that nothing else stops the kernel; on the XGS 136, whose driver is the one #1334's appliance has, it is the change itself |
| A driver rebuild with no kernel sources to be had ([1345](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1345)) | XGS 136 | rc 1, the module built for `/boot/kernel` kept, no `/boot/nextboot.conf` |
| `verify.sh` | both | XGS 136: 15 passed, 0 failed; XGS 3300: 10 passed, 0 failed |
| 30 minutes of connections through the XGS 3300 by `soak.sh`, for [1341](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1341)'s change to `octep_dp.c` | second XGS 3300 | PASS: 19,881,255 connections, 599,584 of them made in hardware, no port frozen, the table's peak 427 of 2,000,000; the path carried 544 and 621 Mbit/s before and 476 and 578 after, over its floor of 420 |

## After the review, the same boots again

The candidate was corrected after a review of its pull requests and installed again on both appliances
at 18:39 UTC by the same update path (commit `30539be2`); neither armed a fall-back boot. The
appliances were restarted, and the XGS 136 was also restarted with the boot shown with every line.

| when (UTC) | where | boot | result |
|---|---|---|---|
| 18:40-18:44 | second XGS 3300 | stages | 8 PASS in 249.0 s; stage 2 6 of 6, the coprocessor taken up again once, front ports ready after 216 s; the front panel's last frame "Boot done 4m 9s" |
| 18:41-18:42 | XGS 136 | stages | 8 PASS in 75.2 s; stage 2 6 of 6 |
| 18:46 | XGS 136 | every line | 8 PASS in 81.4 s, but the console's timed copy began with 507 lines of the boot before, still in the kernel's buffer after the warm restart, so that boot's drawn rows showed in XGS: Boot Records under this boot's stages. Fixed: the copy now starts at this boot's own mark |
| 18:47 | second XGS 3300 | - | `verify.sh`: 10 passed, 0 failed |
| 18:50-18:52 | XGS 136 | every line, with the fix | 8 PASS in 81.7 s; 446 lines, all of this boot, no drawn row among them. Put back on stages |

## What it settles, and what not

- **Both families draw their own stage 2**, from their own bring-up's steps, on the serial console; the
  XGS 136 has no front panel and none was drawn there.
- **The serial console only.** Each record says the stages were written to the screen (`ttyv0`) as
  well, and the XGS 3300's to its front panel too; neither was looked at on these boots.
- ~~**One boot each.**~~ **Two boots each in stages**, and two of the XGS 136 with every line. A boot that fails a stage was not seen on these two; the page on the boot screen
  says what such a boot shows, and that was tested by `tools/test-bootscreen.py`, not on an appliance.
- **The XGS 3300's coprocessor reset under the bring-up on ~~both~~ all three of its boots** (15:47, 15:57 and 18:40 UTC).
  The boot recovered by itself both times; the cause is open. The driver's line for the reset still
  goes into a problem report as a failure, though the boot recovered
  ([1346](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1346)).
