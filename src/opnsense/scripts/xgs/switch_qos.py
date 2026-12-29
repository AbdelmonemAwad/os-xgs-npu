#!/usr/local/bin/python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
#
"""
The switch chip's queues (88E6193X, Marvell's UMSD "Amethyst" family), for the plugins that give
traffic a priority or a share of a port - os-trafficpriority first. A sibling of switch.sh, which sets
a mirror and an egress limit by hand and writes no TCAM entry; this one writes what a caller asks for
in a settings file, keeps what it found, puts it back, and sets it again after every coprocessor boot.

    switch_qos.py show [--json]      read only: port 0's TCAM mode and its pause, entries 3 and 255 and
                                     their hits, the vendor's entries around them, each front port's
                                     scheduling and egress limit, the chip's weights, what the state keeps
    switch_qos.py apply              the settings file into the chip; what is there read first and kept
    switch_qos.py reapply [--boot]   the same after a coprocessor boot (the start hook, recover.sh); with
                                     no settings file, what the state still holds put back
    switch_qos.py clear              the settings file removed first, then everything this tool set put
                                     back as found
    switch_qos.py check [--json]     read only: whether entries 3 and 255 - every register written -,
                                     port 0's TCAM mode and its pause still hold what this tool set
                                     (the caller's status page)
    switch_qos.py can                no bus: whether this model takes writes, and its ports behind the
                                     switch with their devices, as JSON (for the caller's page)
    switch_qos.py words              no bus: the register words the settings file makes, as JSON

THE SETTINGS FILE, /var/db/os-xgs-npu/switch-qos.json, written by the caller (os-trafficpriority's
apply.py), read here and never written but by "clear", which removes it before it puts anything back:

    {"owner": "os-trafficpriority",
     "classes": [{"dscp": 46, "mask": 63, "queue": 7}],     at most two: TCAM entries 3 and 255
     "scheduling": {"*": 1},                                "*" every front port behind the switch,
                                                            or a front port's name; UMSD's mode 0-7
     "weights": [7, 0, 6, ...],                             the chip's WRR sequence, or none
     "limits": {"Port2": 100000}}                           a front port's egress limit, in kbit/s;
                                                            with weights or a limit, port 0's pause
                                                            is turned off

WHY A TCAM ENTRY ON PORT 0. Every frame the coprocessor sends into the switch waits in queue 0
(docs/measurements/qsched-2026-10-25.md): it carries a 4-byte DSA tag whose priority is 0 on a frame
without a VLAN, and the switch takes the frame's queue from the tag, not from its DSCP, whatever port
0's DSCP table and priority source say. A TCAM entry on port 0 keyed on the frame's DSCP behind that
tag sets the queue instead. Measured on the second XGS 3300 (vendor version 22): on 2026-11-11 EF from
the coprocessor in queue 7 with this very entry; on 2026-11-17 again, with the TCAM counter counting
exactly the frames queue 7 sent (120,471 of 120,471), and at TCP line rate in 33 runs of 60 s the two
streams together held 916 to 987 Mbit/s - the collapse to about 370 seen on 2026-10-25 did not come
back. One entry serves every front port at once: the queue is set where the frame enters the switch,
for EVERY frame carrying the DSCP, whoever marked it - which frames carry it is the caller's to see to.

THE ENTRY, as measured (one per class; mask and queue are the caller's):
    page 0  reg 0x02 0xc740    frame type 1 (the coprocessor's DSA-tagged frames) under its mask
            reg 0x03 0xff01    from port 0 only
            reg 0x16 0xff08, reg 0x17 0xff00    EtherType 0x0800 at octets 16-17, behind the tag
            reg 0x19 (mask << 2) << 8 | dscp << 2   the TOS byte, the ECN bits left out
    page 2  reg 0x03 0x0080 | queue << 4       QPri override, the queue
            reg 0x1b 0x4000 | counter << 12    IncTcamCtr: entry 3 counts in TCAMCounter1 (measured),
                                               entry 255 in TCAMCounter2 (not measured)
    every other page-0 and page-2 register written 0; loaded as UMSD's Amethyst_msdTCAM.c (BSD-3) and
    Linux's mv88e6390_tcam_entry_add load one: flush, page 2, page 1, page 0 last, which makes it valid.
    Then port 0's TCAM mode (port register 0x0d bits 1:0) set to 1, 48 bytes; its other bits kept.
    What is compared when an entry is read back is every register written, on all three pages
    (P0_CHECKED, P1_CHECKED, P2_CHECKED): the lab read every one of them back after loads on the second
    XGS 3300 on 2026-11-29, each as written, the zeros among them. Before that only seven were
    compared, the ones read back on 2026-11-17 (page 0's 0x02, 0x03, 0x16, 0x17 and 0x19, page 2's 0x03
    and 0x1b);
    and on 2026-11-29, in two windows of 60 s, an entry that read as set in those seven, and port 0's
    mode as set, counted not one frame while EF crossed it (TCAMCounter1 and queue 7 +0), where three
    later runs of the same sequence classified. Its other registers were not read in those windows and
    the cause was not found: a word of another entry's left in a key register not compared - a frame
    octet under a mask, from an operation of the agent's between two of this tool's - would do it.
The vendor's own entries all key frame type 0, so they never see port 0's frames; only entries 3 and
255 were free on the XGS 3300 (all 256 read on 2026-11-11, 254 in use). Two classes at most, then.
Entry 255 sits behind the vendor's drop-all 254, which keys type 0 too: that it works is expected,
not measured. IPv4 only: an IPv6 key needs EtherType 0x86dd and a traffic class across two octets,
an entry of its own; not offered. An entry in use by anything else is never touched: the run is
refused.

THE TCAM ENGINE IS SHARED. The coprocessor's network agent loads entries through the same command
engine (it arms a port's address with one). The switch tool takes turns with it, but access by access
(contrib/mvsw/mvsw.c), not for the several that load an entry, so an operation of the agent's between
two of these could mix two entries' words. So, in the same session as
each load, the entry is read back - every register written - and flushed at once when it does not read
as written; the vendor's entries beside ours - 0, 1, 2, 4 and 254 - and the TCAM's get-next after 2
and after 3 are read before anything is written and again after, and a run that finds them changed is
refused, its writes put back; and "check" reads entries 3 and 255 and port 0's mode again whenever the
caller asks. A get-next answer counts only when two get-next operations in a row agree (since
2026-12-07: one answer of 15 where 3 was right, on 2026-11-30, #1239), and a run that sets things and
finds one that never agreed before its writes writes nothing; the next run reads them again.

THE HITS. An entry counts the frames it matches in its TCAM counter, port 0's TCAMCounter1 for entry 3
and TCAMCounter2 for entry 255; the counter is not cleared when an entry is loaded, and holds what
earlier entries counted since the coprocessor's boot (1,404,734 frames on an entry just loaded, on the
second XGS 3300 on 2026-11-29). So each load reads the counter first, in its own session, and the
state keeps that value with the entry; "show" gives the frames counted since the load, and the
counter as read.

SCHEDULING, per egress port: Queue Control (port register 0x1c), pointer 0, written as
0x8000 | pointer << 8 | data and read by writing the pointer alone (UMSD Amethyst_msdQueueCtrl.c,
gprtSetQueueCtrl / gprtSetPortSched). 0 weighted on all eight queues (as the vendor leaves every port);
1 to 6 the top 1 to 6 queues strict and the rest weighted; 7 strict on all. Measured on port 8 of the
second XGS 3300 on 2026-11-17: 0, 1 and 7 written, read back and put back. Port 0, the coprocessor's
uplink, is never set here.

THE WEIGHTS, one sequence for the whole chip: Global2 register 0x1c, the QoS weight table - a
sequence of up to 128 queue numbers, two to a pointer (pointer i << 8, data bits 2:0 and 6:4), its
length at pointer 0x40, written last (UMSD gsysSetQoSWeight / gsysGetQoSWeight). A weighted port
serves its queues in this order, each as often as it appears, passing over a queue with no frame
waiting. Every port in weighted mode takes the same sequence, port 0 among them; a sequence here must
name each of the eight queues at least once, so that none is ever shut out. On the second XGS 3300
(2026-11-19) the vendor's sequence read 99 turns, UMSD's default weights 33, 25, 17, 12, 6, 3, 2 and 1
for queues 7 to 0, and one of 105 - queue 7 30 turns, 6 20, 0 50, 1 to 5 one each - was written, read
back and put back. But into a front port the queues took the table's shares only with port 0's pause
off: with it on, the queue a class fills first held all the backlog port 0's flow control lets in, and
the other queue's frames were discarded as they arrived - empty at its turns. Into Port8, 30 against
20 turns gave 87.2 against 9.6 Mbit/s by UDP with the pause on and 57.9 against 38.7 with it off; by
TCP at line rate 913.6 against 17.7, then 534.5 against 370.5; 30 against queue 0's 50 gave 36.4
against 60.3 and 352.4 against 568.9 with it off. The cost, the same day: 1 to 3 % of the line rate
for two streams, 4 % for one alone, and more retransmissions (switch-weights-2026-11-19.md in
docs/measurements).

PORT 0'S PAUSE: port 0's flow control, port register 0x02 (Limit and Pause Control) pointer 0x10,
written as 0x8000 | pointer << 8 | data and read by writing the pointer alone (UMSD
Amethyst_msdPortCtrl.c, gprtSetFlowCtrl). The coprocessor leaves 0x8c there (read as 0x108c): forced
(bit 3), on (bit 2), both ways (bits 1:0), and bit 7, the queue controller's path. With weights or an
egress limit in the settings this tool writes 0x88 - after the weights, before a limit - the pause off,
as gprtSetFlowCtrl has it with en false, bit 7 kept: 0x9088, read back 0x1088 - and only over a 0x8c
read three times alike; any other value refuses the run. The switch then discards at port 0's input
what the coprocessor sends beyond what a port takes, instead of pausing the coprocessor. With neither -
strict classes alone - the pause is left as found, and one this tool turned off is put back, 0x908c
read back 0x108c: first, before anything else a run puts back but a limit, which goes before it. A
coprocessor boot puts the switch's registers back as it leaves them, and reapply turns the pause off
again with the rest. Measured with this tool on the second XGS 3300 on 2026-11-19, through
os-trafficpriority's Apply: 0x1088 with minimums and the shares as above, 0x108c with strict classes
alone, the pause off again after a full reboot (the coprocessor's start had left 0x8c), 0x108c and
nothing left once off.

A LIMIT AND THE PAUSE. With the pause on, a front port held to an egress limit and full held back what
the coprocessor sent to the other ports as well. Measured on the second XGS 3300 (vendor version 22) on
2026-11-29: Port8 limited to 100 Mbit/s (0x0a 0x8005) and filled by two TCP streams, a third one out
of Port6 fell from 934 Mbit/s alone to 5.3, 6.2, 12.3 and 257 Mbit/s with the pause on and no class,
and to 649 and 911 with a strict class; with the pause off (weights written by this tool, the same
limit) it kept 861 to 877, with 4.7 to 11.7 thousand retransmissions a minute. Without a limit, Port8
filled at line rate, Port6 kept 617 and 856 with the pause on and 709 with it off. So a limit turns the
pause off as weights do, and is set only once the pause is off and taken away before it is put back.
Measured with this tool on the same appliance on 2026-11-30, by UDP alone: a strict class and Port8's
limit, the pause turned off before the limit (read back 0x1088), port 0 sent no pause frame (141 to
482 thousand a window with the pause on), and the class kept 99.65 to 100 % of its frames (90.8 to
93.8 % with the pause on, at the higher load). By UDP Port6 held beside the full Port8 with the pause
on as well, so the TCP stall itself, with the pause turned off by this tool, is not measured yet.
On the XGS 136 (vendor version 21), where this tool writes nothing, the same registers were set by
hand on 2026-11-30, and the pause cost more there. Port8 at 0x0a 0x8005 with port 0's pause on and no
class, 160 Mbit/s offered by UDP from the host for 15 s: 61.4 % of the frames left Port8, 95.8 Mbit/s,
and the switch discarded none; the other 38.5 % were lost inside the coprocessor and counted nowhere -
the host's interface and its ring to the coprocessor dropped none. F1, the port that model is reached
through, whose frames to and from the host cross port 0 as well, lost 5 of 70 pings and answered
others in 231 to 234 ms during the send. With a class's entry on port 0 too (DSCP 46 to queue 7), the
pause still on, the same load reached the switch whole: every EF frame left in queue 7, the switch
discarded what DSCP 0 sent beyond the limit at Port8 (84,707 frames), and F1 lost nothing. So a limit
there turns the pause off as here, should that family ever take writes (ONE MODEL WRITES, below).

THE EGRESS LIMIT, per port, not per queue: port register 0x09 bits 6:0 (eDec) and 0x0a bits 15:14
(count mode: 2, layer-2 bytes) and 13:0 (N). UMSD's scale (Amethyst_msdPortCtrl.c,
grcSetEgressRate and its macro): eDec = the rate in 64 kbit/s below 1 Mbit/s, in Mbit/s to 100, in
10 Mbit/s to 1 Gbit/s, in 100 Mbit/s above; N = 8,000,000 * eDec / (16 * kbit/s), rounded up; so
100 Mbit/s is eDec 100 and N 500, 480 Mbit/s eDec 48 and N 50, 900 eDec 90 and N 50. A rate between
the steps is taken down to one. 0x09 is read first and only its bits 6:0 are changed. Measured with
eDec 1 as the vendor leaves it (switch.sh's 480/N steps, docs/measurements/switch-3300-2026-11-11.md),
and on Port8 of the second XGS 3300 on 2026-11-29 with eDec 90 and 70 (N 50), port 0's pause on:
written by hand, UDP filling the port gave 897.7 and 900.4 Mbit/s at layer 2, and 696.7 and 699.8;
written by this tool for 900 and 700 Mbit/s asked, 892.5 and 699.0. A limit turns port 0's pause off
(A LIMIT AND THE PAUSE, above). A port with a limit that is not this tool's - switch.sh's, or
anything else's - is refused.

READS AND WRITES as switch.sh makes them, on the coprocessor through npu-run.sh and contrib/mvsw -
whose presence there is asked first: every value read three times in a row and used only when the
three agree, in up to four rounds (the network agent polls the same bus); every register written was
read in the same run; every write read back and compared, and logged with its words (tag xgs-switch).
Why a run did not do what it set out to - a refusal, a step that did not read back and what it read,
a session not answered - goes to that log too, besides stderr: the boot hook runs reapply under
daemon -f, which drops stderr (#1239). At boot each try that fails is logged with its number.
A run refused - an entry or a limit not this tool's, port 0's pause not as the coprocessor leaves it, a
value that never read the same - writes nothing.
A run that sets things and cannot write all it set out to puts back what it changed, reads again, and
says so. A run that puts things back - clear, or a reapply with no settings file - never sets again
what it has put back: what it could not put back stays in the state for the next run.

ONE RUN AT A TIME asks the switch anything, "show" and "check" among them, under switch.sh's lock: a TCAM
entry, a pointer and a counter are read through the registers they are written through. "show" and
"check" took no lock until 2026-12-29. On the second XGS 3300 that day, two "check" at once read one
entry's words for the other's and said that the switch had changed, which it had not; and a run that
set an entry while "show" read the TCAM found a register not as written, and put everything back. A run
waits for the one before it for 60 seconds, and "check", which a page waits for, for 30: "ok" is null
then, and nothing was read.

THE STATE, /var/db/os-xgs-npu/switch-qos.state (JSON), one item for each thing this tool has a hand
in: "found", what was there before this tool ever wrote it - what is put back; "set", what this tool
last wrote and read back; and, while a run writes, "pending", what it is writing. The pending value is
kept before the run writes, and becomes the set one only once it has read back; a run cut short - the
link gone, the host stopped - leaves it, and the next run takes the chip's value as this tool's when it
is the found, the set or the pending one (or anything, for a value written in several words, the
weights and a limit), and finishes or puts back from there: what was found is never lost. An entry's
item keeps besides, as "counted", its counter as read before its load (THE HITS). A coprocessor boot
erases the switch's registers; reapply then finds the found values back and sets the settings file's
again.

ONE MODEL WRITES. Only the XGS 3300 (assembly AMDA0202-0004), the model all of this was measured on,
takes writes. The others of its family - the XGS 2100, 2300 and 3100 - read only, until they are run.
The XGS 136's family is read only as well: its switch is the same chip, but its network agent shares the
bus, and reads of the host's took ports down there (#639, #706) until the switch tool took turns with
it (2026-12-29, #1504); only reads have been tried on that family since. Its TCAM was read and loaded
once, by hand, on 2026-11-30 (vendor version 21): the vendor's entries in the XGS 3300's layout, 3 and
255 free, and entry 3 as above classified every EF frame of a window (53,570, TCAMCounter1 the same).
But in that hour the agent took two ports' state wrongly again. It reported Port8 down for 4 min 27 s,
just after that window's put-back and counter reads, while its link was up (the switch's status for
it read 0x0e0f, linked, three times, and the far end stayed up), and the host sent nothing out of it
until the agent answered up again, two seconds after a medium request that found the port's settings
in place; and it reported F2's empty cage up for 3 min 10 s during a read-only pass over the vendor's
entries (its status read 0x0249, no link, five times).
So "show" there reads port registers alone - port 0's 0x04, 0x08 and 0x0d - and no TCAM operation at
all, and where the coprocessor has nothing to take turns by it says first, on stderr and in the system
log, what even those reads can do to the agent's port states (SHARED); apply, reapply and clear refuse
before anything is asked, and check asks nothing.
A limit asked there is refused with the rest, before port 0's pause is ever in question (A LIMIT AND
THE PAUSE, above).
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import time

LIB = os.environ.get('XGS_LIB', '/usr/local/opnsense/scripts')
PY = os.environ.get('XGS_PYTHON', '/usr/local/bin/python3')
NPU_RUN = os.path.join(LIB, 'xgs', 'npu-run.sh')
MODELS = os.path.join(LIB, 'xgs', 'models.py')
MVSW = os.environ.get('XGS_SWITCH_MVSW', '/persistent/os-xgs-npu/mvsw')
TOOL = os.environ.get('XGS_SWITCH_TOOL', '/usr/local/share/os-xgs-npu/mvsw')          # this host's copy of it
PUT_TOOL = os.path.join(LIB, 'xgs', 'switch-jumbo.sh')                                # and what puts it there
CONF = os.environ.get('XGS_SWITCH_QOS_CONF', '/var/db/os-xgs-npu/switch-qos.json')
STATE = os.environ.get('XGS_SWITCH_QOS_STATE', '/var/db/os-xgs-npu/switch-qos.state')
HAND = os.environ.get('XGS_SWITCH_STATE', '/var/db/os-xgs-npu/switch.state')      # switch.sh's state
LOCK = os.environ.get('XGS_SWITCH_LOCK', '/var/run/xgs-switch.lock')                # switch.sh's lock
WAIT = int(os.environ.get('XGS_SWITCH_WAIT', '60'))                 # seconds the run before is waited for
CHECK_WAIT = min(30, WAIT)
LOGGER = os.environ.get('XGS_SWITCH_LOGGER', '/usr/bin/logger')
# at boot, the coprocessor's link and the switch's frame limit go first: the processes waited for
BOOT_WAIT = int(os.environ.get('XGS_SWITCH_QOS_BOOT_WAIT', '600'))
BOOT_TRIES = int(os.environ.get('XGS_SWITCH_QOS_BOOT_TRIES', '3'))
BOOT_PAUSE = int(os.environ.get('XGS_SWITCH_QOS_BOOT_PAUSE', '30'))
BEFORE_US = ('mgmt-link.sh coprocessor', 'switch-jumbo.sh')
# the one model all of this was measured on, and the only one that takes writes
WRITES = 'AMDA0202-0004'
# said before the switch of the XGS 136's family is read where nobody takes turns on its bus (ONE MODEL
# WRITES, above; switch.sh says the same)
SHARED = ("note: the coprocessor's network agent follows the front ports' links on the bus this reads the "
          'switch on, takes no turns on it here, and may now report a linked port down, or an empty one up, '
          "for minutes. A port that says 'no carrier' with its cable in: ifconfig <port> media autoselect (or "
          'the medium it is set to) has put it right, a restart does')

ENTRIES = (3, 255)
COUNTER = {3: 1, 255: 2}               # IncTcamCtr's counter for each entry; TCAMCounterN is bank 1 0x08 + N
P0_REGS = list(range(0x02, 0x1c))      # keys 0x02-0x05, then frame octets 0-21 at 0x06-0x1b: all written
P1_REGS = list(range(0x02, 0x1c))      # frame octets 22-47: all written 0
P2_REGS = [0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x1b]
# what a load is compared with when read back: every register written, on the three pages - all read
# back as written after loads on the second XGS 3300 (2026-11-29)
P0_CHECKED = tuple(P0_REGS)
P1_CHECKED = tuple(P1_REGS)
P2_CHECKED = tuple(P2_REGS)
CENSUS = (0, 1, 2, 4, 254)             # the vendor's entries around ours, read before and after a write
FREE = 0x00ff                          # page 0 keys1 of an entry not in use (UMSD: no valid entry)
KEYS1 = 0xc740                         # frame type mask 11, source-port mask 0x7xx, frame type 1
KEYS2 = 0xff01                         # source-port mask 0xff, port 0
OP_FLUSH, OP_LOAD, OP_NEXT, OP_READ = 2, 3, 4, 5
WEIGHT_LEN = 0x40                      # the weight table's length pointer
FC = 0x10                              # port 0's flow control: port register 0x02, this pointer
PAUSE_ON, PAUSE_OFF = 0x8c, 0x88       # as the coprocessor leaves it; the pause off (bit 2), bit 7 kept
MODES = {0: 'weighted, all eight queues', 1: 'queue 7 strict, the rest weighted',
         2: 'queues 7-6 strict, the rest weighted', 3: 'queues 7-5 strict, the rest weighted',
         4: 'queues 7-4 strict, the rest weighted', 5: 'queues 7-3 strict, the rest weighted',
         6: 'queues 7-2 strict, the rest weighted', 7: 'strict, all eight queues'}
NOREAD = 'did not read the same three times in four rounds (the bus is shared with the network agent)'


class Refused(Exception):
    """Nothing was written, and why."""


class Failed(Exception):
    """Something could not be read or written."""


def x4(value):
    return '0x%04x' % (value & 0xffff)


# ---- the register words: what each setting writes ----

def tos_word(dscp, mask):
    """Page 0's octet-19 register: the TOS byte under its mask, mask << 8 | data, the ECN bits out."""
    tos_mask = (mask << 2) & 0xfc
    return (tos_mask << 8) | ((dscp << 2) & tos_mask)


def tcam_words(dscp, mask, queue, counter):
    """The entry for one class: ({page-0 register: word}, {page-2 register: word}), every register of
    both pages named, the ones not set 0."""
    page0 = dict.fromkeys(P0_REGS, 0)
    page0.update({0x02: KEYS1, 0x03: KEYS2, 0x16: 0xff08, 0x17: 0xff00, 0x19: tos_word(dscp, mask)})
    page2 = dict.fromkeys(P2_REGS, 0)
    page2.update({0x03: 0x0080 | ((queue & 7) << 4), 0x1b: 0x4000 | ((counter & 3) << 12)})
    return page0, page2


def checked(meta, entry):
    """What a loaded entry reads back as, in the registers compared: {'p0': {reg: word}, 'p1': ...,
    'p2': ...}, the registers as strings (JSON's keys); None for a free entry (meta None)."""
    if meta is None:
        return None
    page0, page2 = tcam_words(meta['dscp'], meta['mask'], meta['queue'], COUNTER[entry])
    return {'p0': {str(r): page0[r] for r in P0_CHECKED}, 'p1': {str(r): 0 for r in P1_CHECKED},
            'p2': {str(r): page2[r] for r in P2_CHECKED}}


def tcam_op(op, entry, page=0):
    """The TCAM operation register's word: busy, the operation, the page, the entry."""
    return 0x8000 | (op << 12) | (page << 10) | (entry & 0xff)


def sched_word(mode):
    """Queue Control's write of the scheduling, pointer 0 (UMSD gprtSetQueueCtrl)."""
    return 0x8000 | (0 << 8) | (mode & 0xff)


def weight_words(sequence):
    """The weight table's writes, in order: each pair of queue numbers at its pointer, a last one alone,
    then the length at pointer 0x40 (UMSD gsysSetQoSWeight)."""
    out = []
    for i in range(len(sequence) // 2):
        out.append(0x8000 | (i << 8) | (sequence[2 * i] & 7) | ((sequence[2 * i + 1] & 7) << 4))
    if len(sequence) % 2:
        out.append(0x8000 | ((len(sequence) // 2) << 8) | (sequence[-1] & 7))
    out.append(0x8000 | (WEIGHT_LEN << 8) | len(sequence))
    return out


def pause_word(byte):
    """Port 0's flow-control write, pointer 0x10 (UMSD gprtSetFlowCtrl): 0x9088 the pause off, 0x908c
    on as the coprocessor leaves it."""
    return 0x8000 | (FC << 8) | (byte & 0xff)


def egress(kbit):
    """UMSD's egress limit for a rate in kbit/s, taken down to its step: (eDec, N, kbit/s it gives),
    or None below 64 kbit/s or above 10 Gbit/s (grcSetEgressRate, AMETHYST_MSD_GET_RATE_LIMIT_PER_BYTE)."""
    if not isinstance(kbit, int) or isinstance(kbit, bool) or kbit < 64 or kbit > 10000000:
        return None
    if kbit < 1000:
        step = 64
    elif kbit <= 100000:
        step = 1000
    elif kbit <= 1000000:
        step = 10000
    else:
        step = 100000
    rate = kbit // step * step
    edec = rate // step
    n = (8000000 * edec + 16 * rate - 1) // (16 * rate)
    return edec, n, 500000 * edec // n


def limit_words(kbit, found09):
    """(0x09, 0x0a) for a limit: eDec in 0x09's bits 6:0, its other bits as found; layer-2 bytes and N
    in 0x0a."""
    edec, n, _ = egress(kbit)
    return (found09 & ~0x7f & 0xffff) | edec, 0x8000 | (n & 0x3fff)


def limit_kbit(r09, r0a):
    """What a port's egress limit gives, from its registers: kbit/s, None for no limit, or a word for a
    count mode other than layer-2 bytes."""
    n = r0a & 0x3fff
    if n == 0:
        return None
    edec = r09 & 0x7f
    mode = (r0a >> 14) & 3
    if mode == 0:
        return 'frames'
    return 500000 * edec // n if edec else 0


# ---- the settings file ----

def parse_conf(conf, ports):
    """The caller's settings, checked: {'classes': [(dscp, mask, queue)], 'sched': {sw: mode},
    'weights': [..] or None, 'limits': {sw: kbit}}. ports: {label: switch port}."""
    if not isinstance(conf, dict):
        raise Refused('the settings file is not a JSON object')
    out = {'classes': [], 'sched': {}, 'weights': None, 'limits': {}}
    classes = conf.get('classes') or []
    if not isinstance(classes, list) or len(classes) > len(ENTRIES):
        raise Refused('at most %d classes: TCAM entries 3 and 255 are the only ones free' % len(ENTRIES))
    seen = set()
    for c in classes:
        if not isinstance(c, dict):
            raise Refused('a class is not an object')
        dscp, mask, queue = c.get('dscp'), c.get('mask', 63), c.get('queue')
        if not all(isinstance(v, int) and not isinstance(v, bool) for v in (dscp, mask, queue)):
            raise Refused('a class needs a whole dscp, mask and queue')
        if not (0 <= dscp <= 63 and 1 <= mask <= 63 and 0 <= queue <= 7):
            raise Refused('dscp 0-63, mask 1-63, queue 0-7: %s' % json.dumps(c, sort_keys=True))
        if (dscp & mask, mask) in seen:
            raise Refused('two classes with the same DSCP %d' % dscp)
        seen.add((dscp & mask, mask))
        out['classes'].append((dscp & mask, mask, queue))
    sched = conf.get('scheduling') or {}
    if not isinstance(sched, dict):
        raise Refused('scheduling is not an object')
    # every port first, then each one named
    for name, mode in sorted(sched.items(), key=lambda kv: kv[0] != '*'):
        if not isinstance(mode, int) or isinstance(mode, bool) or not 0 <= mode <= 7:
            raise Refused('a scheduling mode is 0 to 7: %s' % name)
        for sw in (sorted(set(ports.values())) if name == '*' else [port_of(name, ports)]):
            out['sched'][sw] = mode
    weights = conf.get('weights')
    if weights is not None:
        if (not isinstance(weights, list) or not 1 <= len(weights) <= 128 or
                not all(isinstance(q, int) and not isinstance(q, bool) and 0 <= q <= 7 for q in weights)):
            raise Refused('weights: 1 to 128 queue numbers, each 0 to 7')
        missing = sorted(set(range(8)) - set(weights))
        if missing:
            raise Refused('weights: every queue at least once, or a weighted port never serves it - '
                          'missing %s' % ', '.join(str(q) for q in missing))
        out['weights'] = list(weights)
    limits = conf.get('limits') or {}
    if not isinstance(limits, dict):
        raise Refused('limits is not an object')
    for name, kbit in limits.items():
        sw = port_of(name, ports)
        if egress(kbit) is None:
            raise Refused('%s: an egress limit from 64 kbit/s to 10 Gbit/s' % name)
        out['limits'][sw] = kbit
    return out


def port_of(name, ports):
    for label, sw in ports.items():
        if label.lower() == str(name).lower():
            return sw
    raise Refused('%s: not a front port behind the switch here - those are: %s' % (name, ' '.join(sorted(ports))))


# ---- the appliance ----

PREFIX = {'octeontx': 'oxp', 'armada': 'npup'}      # models.py's PREFIX: a front port's device


def model(devices=None):
    """(assembly, family, {label: switch port} of the front ports behind the switch), from models.py; and
    their devices into devices, {device: label}, when it is given."""
    def run(*args):
        try:
            done = subprocess.run([PY, MODELS] + list(args), capture_output=True, text=True, errors='replace',
                                  timeout=30)
        except (OSError, subprocess.SubprocessError):
            return ''
        return done.stdout if done.returncode == 0 else ''
    head = run().split()
    assembly = head[0] if head else ''
    family = head[1] if len(head) > 1 else ''
    ports = {}
    for line in run('--ports').splitlines():
        f = line.split()
        if len(f) >= 4 and re.match(r'^0x[0-9a-fA-F]{4}$', f[1]):
            tag = int(f[1], 16)
            if tag & 0x8000 and (tag >> 8) & 0x1f:
                ports[f[3]] = (tag >> 8) & 0x1f
                if devices is not None and family in PREFIX and f[0].isdigit():
                    devices[PREFIX[family] + f[0]] = f[3]
    return assembly, family, ports


def writable(assembly, family, ports):
    """'' when this appliance's switch takes writes here, else why not: read-only (the XGS 136's family),
    untested-model (the XGS 3300's family, a model nothing was run on), no-switch."""
    if family == 'armada' and ports:
        return 'read-only'
    if family != 'octeontx' or not ports:
        return 'no-switch'
    return '' if assembly == WRITES else 'untested-model'


def syslog(message):
    try:
        subprocess.run([LOGGER, '-t', 'xgs-switch', '-p', 'daemon.notice', message], timeout=10,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        pass


def log(message):
    syslog(message)
    print(message)


def warn(message):
    """Why a run did not do what it set out to: on stderr, for the caller that runs this tool and reads
    it, and in the system log as well. The boot hook and recover.sh run reapply under daemon -f, which
    drops stderr, so until 2026-12-07 a boot try that failed left no reason anywhere (#1239)."""
    syslog('switch-qos: ' + message.replace('\n', '; '))
    print(message, file=sys.stderr)


# The coprocessor's side, one line as switch.sh has it:
#   r dev reg / w dev reg value     mvsw once
#   h value                         a value is 0x and four hex digits (mvsw prints its errors as words)
#   b dev reg                       wait for bit 15 (busy) to clear, up to 50 reads
#   t <reader> ...                  three reads that agree, up to four rounds; "bad" otherwise
#   q dev ptr                       a pointer register (Queue Control, the weight table): the pointer
#                                   written alone, then read
#   f dev ptr                       a flow-control pointer (port register 0x02): the same
#   o word                          a TCAM operation, waited for
#   c port counter bank             an RMON counter (UMSD statsReadCounter), read once
PRE = ('M=%s; ' % MVSW +
       'r(){ $M 0 2 read $1 $2;}; w(){ $M 0 2 write $1 $2 $3 >/dev/null;}; '
       'h(){ case $1 in 0x[0-9a-fA-F][0-9a-fA-F][0-9a-fA-F][0-9a-fA-F]) return 0;; esac; return 1;}; '
       'b(){ _i=0; while [ $_i -lt 50 ]; do _v=$(r $1 $2); h "$_v" && [ $((_v & 0x8000)) -eq 0 ] && return 0; '
       '_i=$((_i+1)); done; return 1;}; '
       't(){ _n=0; while [ $_n -lt 4 ]; do _a=$("$@"); _c=$("$@"); _d=$("$@"); h "$_a" && [ "$_a" = "$_c" ] && '
       '[ "$_c" = "$_d" ] && { echo $_a; return 0;}; _n=$((_n+1)); done; echo bad; return 1;}; '
       'q(){ b $1 0x1c || { echo busy; return;}; w $1 0x1c $(printf 0x%04x $(($2 << 8))); r $1 0x1c;}; '
       'f(){ b $1 0x02 || { echo busy; return;}; w $1 0x02 $(printf 0x%04x $(($2 << 8))); r $1 0x02;}; '
       'o(){ b 0x1f 0x00 || return 1; w 0x1f 0x00 $1; b 0x1f 0x00;}; '
       'c(){ b 0x1b 0x1d || { echo busy; return;}; w 0x1b 0x1d $(printf 0x%04x $((0x8000 | (4 << 12) | '
       '(($1 + 1) << 5) | ($2 & 0x1f) | ($3 << 10)))); b 0x1b 0x1d || { echo busy; return;}; '
       'echo $(( ($(r 0x1b 0x1e) << 16) | $(r 0x1b 0x1f) ));};')


def put_tool():
    """This host's switch tool put on the coprocessor where it is missing or another one is (switch-jumbo.sh
    --tool). True where it takes turns on the switch's bus with the network agent. Failed without it."""
    try:
        done = subprocess.run(['/bin/sh', PUT_TOOL, '--tool'], stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, errors='replace', timeout=900)
    except (OSError, subprocess.SubprocessError) as exc:
        raise Failed('the switch tool could not be put on the coprocessor: %s' % exc)
    if done.returncode not in (0, 3):
        raise Failed('the switch tool is not on the coprocessor, and could not be put there: %s - nothing read '
                     'or written' % (done.stdout.strip().splitlines() or ['exit %d' % done.returncode])[-1])
    return done.returncode == 0


def session(commands, md5):
    """The one line that runs on the coprocessor: the commands, if the switch tool there is this host's."""
    return '%s X=$(md5sum $M 2>/dev/null); if [ "${X%%%% *}" = %s ]; then %s; else echo nomvsw=1; fi' % (
        PRE, md5, commands.strip().rstrip(';'))


def ask(seconds, commands, put=False):
    """Run on the coprocessor; its key=value lines as a dict. Failed when it does not answer. The switch
    tool there has to be this host's, which takes turns on the bus: another one, or none, is replaced
    first, and nothing at all is asked of the switch where that cannot be done."""
    try:
        with open(TOOL, 'rb') as handle:
            md5 = hashlib.md5(handle.read(), usedforsecurity=False).hexdigest()
    except OSError:
        raise Failed('the switch tool is not on this host (%s): nothing read or written' % TOOL)
    try:
        done = subprocess.run(['/bin/sh', NPU_RUN, str(seconds), session(commands, md5)],
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, errors='replace',
                              timeout=seconds + 60)
    except (OSError, subprocess.SubprocessError) as exc:
        raise Failed('the coprocessor could not be asked: %s' % exc)
    if done.returncode != 0:
        said = (done.stderr.strip().splitlines() or [''])[-1]
        raise Failed('the coprocessor did not answer (npu-run.sh exit %d: %s)' % (done.returncode, said))
    out = {}
    for line in done.stdout.replace('\r', '').splitlines():
        if '=' in line:
            key, value_ = line.split('=', 1)
            out.setdefault(key.strip(), value_.strip())
    if out.get('nomvsw') == '1':
        if put:
            raise Failed('the switch tool is not on the coprocessor (%s) - nothing read or written' % MVSW)
        put_tool()
        return ask(seconds, commands, put=True)
    return out


def value(res, key):
    v = res.get(key, '')
    if not re.match(r'^0x[0-9a-fA-F]{4}$', v):
        raise Refused('%s %s (read as %r): nothing written' % (key, NOREAD, v))
    return int(v, 16)


# ---- reading ----

def read_entry_cmds(entry, tag='e'):
    """An entry's page-0 keys; the rest of the compared registers, on the three pages, only when it is
    in use."""
    regs0 = ' '.join(str(r) for r in P0_CHECKED if r != 0x02)
    pages = ''.join(' o %s && for g in %s; do echo %s%dp%dr$g=$(t r 0x1f $g); done;' % (
        x4(tcam_op(OP_READ, entry, page)), ' '.join(str(r) for r in regs), tag, entry, page)
        for page, regs in ((1, P1_CHECKED), (2, P2_CHECKED)))
    return ('o %s && { k=$(t r 0x1f 0x02); echo %s%dp0r2=$k; if [ "$k" != %s ]; then for g in %s; do '
            'echo %s%dp0r$g=$(t r 0x1f $g); done;%s fi; };' % (x4(tcam_op(OP_READ, entry, 0)), tag, entry, x4(FREE),
                                                            regs0, tag, entry, pages))


def entry_from(res, entry, tag='e'):
    """An entry as read, in the registers compared: None when it is free."""
    keys1 = value(res, '%s%dp0r2' % (tag, entry))
    if keys1 == FREE:
        return None
    return {'p%d' % page: {str(r): value(res, '%s%dp%dr%d' % (tag, entry, page, r)) for r in regs}
            for page, regs in ((0, P0_CHECKED), (1, P1_CHECKED), (2, P2_CHECKED))}


def census_cmds(tag):
    """The vendor's entries around ours - their page-0 keys - and the TCAM's get-next after 2 and 3.

    A get-next answer counts only when two get-next operations in a row give the same one, in up to
    four rounds; else it is 'bad'. Until 2026-12-07 one operation's answer was taken: on the second
    XGS 3300 on 2026-11-30 one census read "get-next after 2: 15" where three later ones read 3
    (#1239), and an answer like that, read after a run's writes, makes the run look moved and puts it
    back. The operation register is read three times either way (t); what can differ is an operation
    of the network agent's between ours and those reads. The entries' keys are read with one operation
    each, as before: every operation of ours on the shared engine is one more that can fall between
    two of the agent's."""
    cmd = ''
    for e in CENSUS:
        cmd += ' o %s && { echo %s%dk1=$(t r 0x1f 0x02); echo %s%dk2=$(t r 0x1f 0x03); };' % (
            x4(tcam_op(OP_READ, e, 0)), tag, e, tag, e)
    # gn: a get-next operation and its answer, again until two in a row agree; four rounds at most
    cmd += (' gn(){ _gp=x; _gk=0; while [ $_gk -lt 4 ]; do _ga=$(o $1 && t r 0x1f 0x00); '
            '[ "$_ga" = "$_gp" ] && h "$_ga" && { echo $_ga; return 0;}; _gp=$_ga; _gk=$((_gk+1)); done; echo bad;};')
    for after in (2, 3):
        cmd += ' echo %sn%d=$(gn %s);' % (tag, after, x4(tcam_op(OP_NEXT, after)))
    return cmd


def census_from(res, tag):
    """The census as read: {name: word}; a value that did not read the same is 'bad'."""
    out = {}
    for e in CENSUS:
        for k in ('k1', 'k2'):
            out['%d%s' % (e, k)] = res.get('%s%d%s' % (tag, e, k), 'none')
    for after in (2, 3):
        v = res.get('%sn%d' % (tag, after), 'none')
        # the operation register after a get-next: its entry, in bits 7:0
        out['next%d' % after] = ('%d' % (int(v, 16) & 0xff)) if re.match(r'^0x[0-9a-fA-F]{4}$', v) else v
    return out


def census_moved(before, after, entry3_valid):
    """What of the census changed during a run - the vendor's entries, and the get-next after 3 - and
    whether the get-next after 2 fits entry 3 as this run leaves it: 3 when 3 is in use, else the one
    after 3. Empty when nothing did."""
    moved = []
    for key in sorted(before):
        if key == 'next2':
            continue
        if before[key] != after.get(key) or 'bad' in (before[key], after.get(key)):
            moved.append('%s %s -> %s' % (key, before[key], after.get(key)))
    want2 = '3' if entry3_valid else after.get('next3')
    if after.get('next2') != want2:
        moved.append('get-next after 2 %s, not %s' % (after.get('next2'), want2))
    return moved


def read_weights_cmds():
    return ('n=$(t q 0x1c %d); echo wn=$n; if h "$n"; then k=$(( (($n & 0xff) + 1) / 2 )); i=0; '
            'while [ $i -lt $k ]; do echo w$i=$(t q 0x1c $i); i=$((i+1)); done; fi;' % WEIGHT_LEN)


def weights_from(res):
    n = value(res, 'wn') & 0xff
    seq = []
    for i in range((n + 1) // 2):
        v = value(res, 'w%d' % i)
        seq.append(v & 7)
        seq.append((v >> 4) & 7)
    return seq[:n]


def read_cmds(keys):
    """The reads of the items named, and of port 0's TCAM mode and both entries always."""
    cmd = 'echo m0=$(t r 0 0x0d);'
    for e in ENTRIES:
        cmd += read_entry_cmds(e)
    for key in sorted(keys):
        kind, _, arg = key.partition(':')
        if kind == 'sched':
            cmd += ' echo s%s=$(t q %s 0);' % (arg, arg)
        elif kind == 'limit':
            cmd += ' echo d%s=$(t r %s 0x09); echo l%s=$(t r %s 0x0a);' % (arg, arg, arg, arg)
    if 'weights' in keys:
        cmd += read_weights_cmds()
    if 'pause' in keys:
        cmd += ' echo p0=$(t f 0 %d);' % FC
    return cmd


def current(key, res):
    """An item's value as read: an entry's compared words or None, port 0's 0x0d, a port's scheduling,
    the weight sequence, a port's [0x09, 0x0a], port 0's flow-control byte."""
    kind, _, arg = key.partition(':')
    if kind == 'entry':
        return entry_from(res, int(arg))
    if kind == 'mode':
        return value(res, 'm0')
    if kind == 'sched':
        return value(res, 's%s' % arg) & 0xff
    if kind == 'weights':
        return weights_from(res)
    if kind == 'limit':
        return [value(res, 'd%s' % arg), value(res, 'l%s' % arg)]
    if kind == 'pause':
        word = value(res, 'p0')
        if word >> 8 != FC:
            raise Refused('port 0\'s flow control (port register 0x02) read as %s, not as pointer 0x%02x\'s: '
                          'nothing written' % (x4(word), FC))
        return word & 0xff
    raise ValueError(key)


# ---- the state ----

def load_state():
    """The state, {'items': {key: item}, 'owner', 'applied'}; an older form, or none, is no items."""
    try:
        with open(STATE, encoding='utf-8') as f:
            state = json.load(f)
    except (OSError, ValueError):
        return {'items': {}}
    if not isinstance(state, dict) or not isinstance(state.get('items'), dict):
        return {'items': {}}
    return state


def save_state(items, owner=''):
    if not items:
        try:
            os.remove(STATE)
        except FileNotFoundError:
            pass
        return
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE + '.new', 'w', encoding='utf-8') as f:
        json.dump({'items': items, 'owner': owner, 'applied': stamp()}, f, indent=1, sort_keys=True)
        f.write('\n')
        f.flush()
        os.fsync(f.fileno())
    os.replace(STATE + '.new', STATE)


def same(key, a, b):
    """Whether two values of an item are the same as the chip has them: an entry by its compared words
    (a value kept is a class's dscp, mask and queue, one read the words), port 0's mode by bits 1:0, a
    limit by eDec and 0x0a."""
    kind, _, arg = key.partition(':')
    if kind == 'entry':
        a = checked(a, int(arg)) if a is not None and 'dscp' in a else a
        b = checked(b, int(arg)) if b is not None and 'dscp' in b else b
        return a == b
    if a is None or b is None:
        return a is b
    if kind == 'mode':
        return (a & 3) == (b & 3)
    if kind == 'limit':
        return (a[0] & 0x7f, a[1]) == (b[0] & 0x7f, b[1])
    return a == b


# ---- deciding ----

def hand_limits():
    """The ports switch.sh keeps an egress limit on."""
    try:
        with open(HAND, encoding='utf-8', errors='replace') as f:
            return {int(m.group(1)) for m in re.finditer(r'^limit port=([0-9]+) ', f.read(), re.M)}
    except OSError:
        return set()


def wanted(want):
    """Each item the settings ask for, by key: an entry's class, port 0's mode ('on'), a port's
    scheduling, the weights, a port's limit in kbit/s, and with the weights or a limit port 0's pause
    ('off')."""
    out = {}
    for i, (dscp, mask, queue) in enumerate(want['classes']):
        out['entry:%d' % ENTRIES[i]] = {'dscp': dscp, 'mask': mask, 'queue': queue}
    if want['classes']:
        out['mode'] = 'on'
    for p, mode in want['sched'].items():
        out['sched:%d' % p] = mode
    if want['weights'] is not None:
        out['weights'] = want['weights']
    for p, kbit in want['limits'].items():
        out['limit:%d' % p] = kbit
    if want['weights'] is not None or want['limits']:
        # the table's shares hold into a front port only while port 0 does not pause the coprocessor; and
        # a full port held to a limit, with the pause on, held back the coprocessor's other ports too
        out['pause'] = 'off'
    return out


def port_name(key, ports):
    """A port item's front port, as the Ports page names it, and its switch port."""
    arg = key.partition(':')[2]
    names = {sw: label for label, sw in ports.items()}
    return '%s (switch port %s)' % (names.get(int(arg), '?'), arg) if arg.isdigit() else ''


def describe(key, target, ports):
    kind, _, arg = key.partition(':')
    port = port_name(key, ports) if kind != 'entry' else ''
    if kind == 'entry':
        return ('entry %s: DSCP %d mask 0x%02x -> queue %d' % (arg, target['dscp'], target['mask'], target['queue'])
                if target else 'entry %s flushed' % arg)
    if kind == 'mode':
        return 'port 0 TCAM mode %s' % ('48 bytes' if target & 3 == 1 else 'as found (%d)' % (target & 3))
    if kind == 'sched':
        return '%s scheduling %d (%s)' % (port, target, MODES.get(target, '?'))
    if kind == 'weights':
        return 'the chip\'s weights, %d turns' % len(target)
    if kind == 'pause':
        return 'port 0 pause %s' % ('on, as found' if target & 0x04 else 'off (no pause frames to the coprocessor)')
    if kind == 'limit':
        rate = limit_kbit(target[0], target[1])
        return '%s egress limit %s' % (port, 'none' if rate is None else '%s kbit/s (eDec %d, N %d)' % (
            rate, target[0] & 0x7f, target[1] & 0x3fff))
    return key


def plan(want, state, res, ports):
    """What to write, from what is wanted, what this tool keeps and what the chip holds now:
    (steps, items after, items while writing, items as they stand, notes). A step is (key, before,
    after); a conflict is Refused. An item's pending value, left by a run cut short, is taken as set
    when the chip holds it; the items as they stand are the kept ones once that is settled - what a run
    that is not kept goes back to."""
    asked = wanted(want)
    kept = {k: dict(v) for k, v in state.get('items', {}).items()}
    steps, notes, refused = [], [], []
    after, during, base = {}, {}, {}
    hand = hand_limits()
    for key in sorted(set(asked) | set(kept)):
        kind, _, arg = key.partition(':')
        cur = current(key, res)
        item = kept.get(key)
        cut = False
        if item is not None and 'pending' in item:
            # a run was cut while it wrote this: its value counts as this tool's either way
            cut = True
            if same(key, cur, item['pending']):
                item['set'] = item['pending']
            del item['pending']
        known = item is not None and (cut or same(key, cur, item.get('set')) or same(key, cur, item.get('found')))
        if kind == 'entry' and item is not None and cut and cur is not None and \
                not same(key, cur, item.get('set')):
            known = False           # an entry reads free, as set, or as pending: anything else is not ours
        if kind == 'pause' and cut and not (same(key, cur, item.get('set')) or same(key, cur, item.get('found'))):
            known = False           # one word: as found, as set or as pending, nothing else
        # an entry's counter as read before its load, while the entry stays as that load left it
        counted = item.get('counted') if item is not None and kind == 'entry' and cur is not None and \
            same(key, cur, item.get('set')) else None
        if item is not None and known:
            base[key] = {'found': item['found'], 'set': recognised(key, cur, item)}
            if counted is not None:
                base[key]['counted'] = counted
        if key in asked:
            target = asked[key]
            if kind == 'mode':
                if cur & 3 not in (0, 1):
                    refused.append('port 0 is in TCAM mode %d, not as measured: nothing written' % (cur & 3))
                    continue
                target = (cur & ~3 & 0xffff) | 1
            elif kind == 'limit':
                if int(arg) in hand:
                    refused.append('%s has an egress limit switch.sh keeps (switch.sh limit off first): '
                                   'nothing written' % port_name(key, ports))
                    continue
                target = list(limit_words(target, cur[0]))
            elif kind == 'weights' and not cur:
                refused.append('the weight table reads empty: nothing written')
                continue
            elif kind == 'pause':
                # off only over what the coprocessor leaves there: as found now, or as this tool found it
                was = item['found'] if item is not None and known else cur
                if was != PAUSE_ON:
                    refused.append('port 0\'s pause: its flow control (0x02 pointer 0x%02x) %s 0x%02x, not 0x%02x as '
                                   'the coprocessor leaves it: nothing written' % (
                                       FC, 'was found' if item is not None and known else 'reads', was, PAUSE_ON))
                    continue
                target = was & ~0x04 & 0xff
            if item is None:
                if kind == 'entry' and cur is not None and not same(key, cur, target):
                    refused.append('TCAM entry %s is in use by something else (page 0 keys %s %s): nothing written'
                                   % (arg, x4(cur['p0']['2']), x4(cur['p0']['3'])))
                    continue
                if kind == 'limit' and cur[1] & 0x3fff and not same(key, cur, target):
                    refused.append('%s has an egress limit already (0x09 %s, 0x0a %s), not this tool\'s: '
                                   'nothing written' % (port_name(key, ports), x4(cur[0]), x4(cur[1])))
                    continue
                item = {'found': None if kind == 'entry' else cur, 'set': None if kind == 'entry' else cur}
            elif not known:
                if kind in ('entry', 'limit'):
                    refused.append('%s holds what this tool did not write (%s): nothing written' % (
                        key.replace(':', ' '), json.dumps(cur, sort_keys=True)))
                    continue
                notes.append('%s changed since by something else (%s): taken as what to put back' % (
                    key.replace(':', ' '), json.dumps(cur)))
                item = {'found': cur, 'set': cur}
            before = recognised(key, cur, item)
            after[key] = {'found': item['found'], 'set': target}
            if same(key, cur, target):
                if counted is not None:
                    after[key]['counted'] = counted
                continue
            during[key] = {'found': item['found'], 'set': before, 'pending': target}
            steps.append((key, before, target))
        else:
            # kept and no longer asked for: put back what was found
            found = item['found']
            if kind == 'mode':
                found = (cur & ~3 & 0xffff) | (found & 3)
            elif kind == 'limit':
                found = [(cur[0] & ~0x7f & 0xffff) | (found[0] & 0x7f), found[1]]
            if same(key, cur, found):
                continue
            if not known:
                notes.append('%s changed since by something else: left as it is' % key.replace(':', ' '))
                continue
            before = recognised(key, cur, item)
            during[key] = {'found': item['found'], 'set': before, 'pending': found}
            steps.append((key, before, found))
    if refused:
        raise Refused('\n'.join(refused))
    return order(steps), after, during, base, notes


def recognised(key, cur, item):
    """What the chip holds of an item, as this tool can write it again: an entry's class (or None when
    free), else the value read."""
    if key.startswith('entry:'):
        if cur is None:
            return None
        for v in (item.get('set'), item.get('pending')):
            if v is not None and same(key, cur, v):
                return v
        return None
    return cur


def order(steps):
    """Safe order: a limit taken away first, then port 0's pause put back, before anything else; the
    scheduling; then the entries taken away with port 0's TCAM mode put back before them, or loaded
    with the mode set after them; the weights; port 0's pause turned off after the weights it is there
    for; and a limit set last, once the pause is off - a full port held to a limit, with the pause on,
    held back the coprocessor's other ports too."""
    def rank(step):
        kind = step[0].partition(':')[0]
        if kind == 'pause':
            return -1 if step[2] & 0x04 else 7
        if kind == 'limit':
            return 8 if step[2][1] & 0x3fff else -2
        if kind == 'sched':
            return 1
        if kind == 'mode':
            return 2 if (step[2] & 3) != 1 else 5
        if kind == 'entry':
            return 3 if step[2] is None else 4
        return 6
    return sorted(steps, key=rank)


# ---- writing ----

def entry_cmds(entry, meta):
    """An entry flushed, and loaded with a class's words when there is one: its counter read first
    (base<entry>=, THE HITS), then page 2, page 1, page 0 last - then, in the same session, every
    register written read back, and the entry flushed at once if one does not read as written. Not a
    word of it while the engine stays busy - no exit either, which on the console would end its
    shell."""
    cmd = ['w 0x1f 0x01 0x0000', 'o %s' % x4(tcam_op(OP_FLUSH, entry))]
    if meta is not None:
        page0, page2 = tcam_words(meta['dscp'], meta['mask'], meta['queue'], COUNTER[entry])
        cmd.insert(0, 'echo base%d=$(c 0 %d 1)' % (entry, 0x08 + COUNTER[entry]))
        cmd.append('o %s' % x4(tcam_op(OP_READ, entry, 2)))
        cmd += ['w 0x1f %s %s' % (hex(r), x4(page2[r])) for r in P2_REGS]
        cmd.append('o %s' % x4(tcam_op(OP_LOAD, entry, 2)))
        cmd.append('o %s' % x4(tcam_op(OP_READ, entry, 1)))
        cmd.append('for g in %s; do w 0x1f $g 0x0000; done' % ' '.join(str(r) for r in P1_REGS))
        cmd.append('o %s' % x4(tcam_op(OP_LOAD, entry, 1)))
        cmd.append('o %s' % x4(tcam_op(OP_READ, entry, 0)))
        cmd += ['w 0x1f %s %s' % (hex(r), x4(page0[r])) for r in P0_REGS if r not in (0x02, 0x03)]
        cmd += ['w 0x1f 0x2 %s' % x4(page0[0x02]), 'w 0x1f 0x3 %s' % x4(page0[0x03])]
        cmd.append('o %s' % x4(tcam_op(OP_LOAD, entry, 0)))
        # the agent's operations share the engine: read the entry back now, in this session
        # the registers written 0 in one loop a page, so that the session stays one line short enough
        # for the console's (npu-run.sh types it there when the management link is down)
        verify = ['_ok=1']
        for page, words in ((0, page0), (1, dict.fromkeys(P1_CHECKED, 0)), (2, page2)):
            regs = (P0_CHECKED, P1_CHECKED, P2_CHECKED)[page]
            verify.append('o %s' % x4(tcam_op(OP_READ, entry, page)))
            verify.append('for g in %s; do [ "$(t r 0x1f $g)" = 0x0000 ] || _ok=0; done' % ' '.join(
                str(r) for r in regs if not words[r]))
            verify += ['[ "$(t r 0x1f %s)" = %s ] || _ok=0' % (hex(r), x4(words[r])) for r in regs if words[r]]
        verify.append('if [ $_ok = 0 ]; then o %s; echo verify%d=flushed; fi' % (x4(tcam_op(OP_FLUSH, entry)), entry))
        cmd += verify
    return 'if b 0x1f 0x00; then %s; else echo tcam%d=busy; fi;' % ('; '.join(cmd), entry)


def step_cmds(step, value_):
    key = step[0]
    kind, _, arg = key.partition(':')
    if kind == 'entry':
        return entry_cmds(int(arg), value_)
    if kind == 'mode':
        return 'w 0 0xd %s;' % x4(value_)
    if kind == 'sched':
        return 'b %s 0x1c && w %s 0x1c %s;' % (arg, arg, x4(sched_word(value_)))
    if kind == 'weights':
        return ' '.join('b 0x1c 0x1c && w 0x1c 0x1c %s;' % x4(v) for v in weight_words(value_))
    if kind == 'pause':
        return 'b 0 0x02 && w 0 0x02 %s;' % x4(pause_word(value_))
    if kind == 'limit':
        r09, r0a = value_
        # a limit is set with eDec first, then N; taken away with N first, then eDec
        if r0a & 0x3fff:
            return 'w %s 0x09 %s; w %s 0x0a %s;' % (arg, x4(r09), arg, x4(r0a))
        return 'w %s 0x0a %s; w %s 0x09 %s;' % (arg, x4(r0a), arg, x4(r09))
    raise ValueError(kind)


def change(step):
    """A step's register words, before and after, for the log."""
    key, before, after = step
    kind, _, arg = key.partition(':')

    def entry(meta):
        if meta is None:
            return 'free'
        page0, page2 = tcam_words(meta['dscp'], meta['mask'], meta['queue'], COUNTER[int(arg)])
        return 'page 0 %s, page 2 %s' % (' '.join('%s %s' % (hex(r), x4(v)) for r, v in sorted(page0.items()) if v),
                                         ' '.join('%s %s' % (hex(r), x4(v)) for r, v in sorted(page2.items()) if v))
    if kind == 'entry':
        return 'TCAM entry %s: %s -> %s' % (arg, entry(before), entry(after))
    if kind == 'mode':
        return 'port 0 register 0xd %s -> %s' % (x4(before), x4(after))
    if kind == 'sched':
        return 'Queue Control pointer 0 %d -> %d (%s)' % (before, after, x4(sched_word(after)))
    if kind == 'weights':
        return 'Global2 0x1c, %d turns -> %d (%s)' % (len(before), len(after),
                                                    ' '.join(x4(w) for w in weight_words(after)))
    if kind == 'pause':
        return 'port 0 register 0x02 pointer 0x%02x 0x%02x -> 0x%02x (%s)' % (FC, before, after,
                                                                          x4(pause_word(after)))
    if kind == 'limit':
        return '0x09 %s 0x0a %s -> 0x09 %s 0x0a %s' % (x4(before[0]), x4(before[1]), x4(after[0]), x4(after[1]))
    return ''


def unread(step, which, got, said, lost):
    """Why a step did not read back as written, for the log: what its own session said - it did not
    answer, the TCAM engine stayed busy, the entry was flushed there - and what was read after."""
    key, target = step[0], step[which]
    kind, _, arg = key.partition(':')
    why = []
    if key in lost:
        why.append('its session did not answer')
    if kind == 'entry' and said.get('tcam%s' % arg) == 'busy':
        why.append('the TCAM engine stayed busy, so nothing of it was written')
    if kind == 'entry' and said.get('verify%s' % arg) == 'flushed':
        why.append('a register did not read as written in its own session, and the entry was flushed there')
    if got == 'unreadable':
        why.append(NOREAD)
    elif kind == 'entry' and got is None:
        why.append('reads free')
    elif kind == 'entry' and target is None:
        why.append('reads in use (page 0 keys %s %s)' % (x4(got['p0']['2']), x4(got['p0']['3'])))
    elif kind == 'entry':
        words = checked(target, int(arg))
        diff = ['page %s 0x%02x %s, not %s' % (page[1], int(r), x4(v), x4(words[page][r]))
                for page in ('p0', 'p1', 'p2') for r, v in sorted(got[page].items(), key=lambda i: int(i[0]))
                if v != words[page][r]]
        why.append('reads ' + ', '.join(diff[:4]) + (' and %d more' % (len(diff) - 4) if len(diff) > 4 else ''))
    elif isinstance(got, int):
        why.append('reads %s' % x4(got))
    elif kind == 'limit':
        why.append('reads 0x09 %s 0x0a %s' % (x4(got[0]), x4(got[1])))
    else:
        why.append('reads %s' % json.dumps(got))
    return ', '.join(why)


def write(steps, which):
    """Write each step's value (which: 2 the new one, 1 the one before), one session each, and read
    them all back with the census after them: (the steps that did not read back as written, the census
    as read after, whether entry 3 is in use after - or None for those two when it could not be read -,
    what the writing sessions said, an entry's counter before its load among it, and why each step
    that did not read back did not, by its key)."""
    said, lost = {}, set()
    for s in steps:
        try:
            said.update(ask(120, step_cmds(s, s[which]) + ' echo done=1'))
        except Failed as exc:
            warn(str(exc))
            lost.add(s[0])
    try:
        res = ask(240, read_cmds({s[0] for s in steps}) + census_cmds('a') + ' echo end=1')
    except Failed as exc:
        warn(str(exc))
        return list(steps), None, None, said, {s[0]: 'the read-back session did not answer' for s in steps}
    bad, why = [], {}
    for s in steps:
        try:
            got = current(s[0], res)
        except Refused:
            got = 'unreadable'
        if got == 'unreadable' or not same(s[0], got, s[which]):
            bad.append(s)
            why[s[0]] = unread(s, which, got, said, lost)
    try:
        valid3 = entry_from(res, 3) is not None
    except Refused:
        valid3 = None
    return bad, census_from(res, 'a'), valid3, said, why


# ---- the commands ----

def converge(want, why, sets):
    """Bring the chip to what is wanted. sets: a run that sets things - its failure puts back what it
    changed; else a run that only puts things back (clear, a reapply with no settings file), which never
    sets again what it has put back. Exit status."""
    assembly, family, ports = model()
    why_not = writable(assembly, family, ports)
    if why_not == 'read-only':
        warn('the XGS 136 family: this tool only reads the switch here (its bus is shared with the network '
             'agent, #639, #706); nothing written')
        return 2
    if why_not == 'untested-model':
        warn('%s: nothing of this was run on this model - only the XGS 3300 (%s) takes writes; nothing '
             'written' % (assembly, WRITES))
        return 2
    if why_not:
        warn('not an appliance whose switch this tool knows: nothing written')
        return 2
    state = load_state()
    owner = OWNER['value'] or state.get('owner', '')
    try:
        want = parse_conf(want, ports)
        # a run that asks for nothing only puts back, whoever calls it
        sets = sets and bool(wanted(want))
        keys = set(wanted(want)) | set(state.get('items', {}))
        res = ask(240, read_cmds(keys) + census_cmds('b') + ' echo end=1')
        if res.get('end') != '1':
            raise Failed('the reads did not run to their end on the coprocessor')
        steps, after, during, base, notes = plan(want, state, res, ports)
    except (Refused, Failed) as exc:
        warn(str(exc))
        return 1
    census_before = census_from(res, 'b')
    for note in notes:
        log('switch-qos: ' + note)
    if not steps:
        save_state(after, owner)
        print('the switch holds this already (%s)' % why)
        return 0
    # a census answer that did not read the same before the writes is always found moved after them
    # (census_moved), and the run put back: a run that sets writes nothing then, and the next run - a
    # boot's next try - reads it again first. The get-next after 2 is not compared before and after.
    unsure = sorted(k for k, v in census_before.items() if k != 'next2' and v == 'bad')
    if sets and unsure:
        warn('the vendor\'s TCAM entries around ours did not read the same before the writes (%s): nothing '
             'written; the next run reads them again' % ', '.join(unsure))
        return 1
    # what was found, and what this run writes, kept BEFORE it writes: a run cut short leaves both
    save_state(dict(after, **during), owner)
    bad, census_after, valid3, said, why_bad = write(steps, 2)
    moved = census_moved(census_before, census_after, valid3) if census_after is not None else []
    if not bad and not moved:
        for s in steps:
            log('switch-qos: %s - %s (%s)' % (describe(s[0], s[2], ports), change(s), why))
            kind, _, arg = s[0].partition(':')
            counted = said.get('base%s' % arg, '')
            if kind == 'entry' and s[2] is not None and counted.isdigit():
                # the entry's counter before its load: show counts its hits from there
                after[s[0]]['counted'] = int(counted)
        save_state(after, owner)
        return 0
    if moved:
        print('the vendor\'s TCAM entries changed while this ran (%s): the coprocessor\'s network agent loads '
              'entries through the same engine, unlocked - this run is not kept' % '; '.join(moved), file=sys.stderr)
        log('switch-qos: the vendor\'s TCAM entries changed during a run (%s)' % '; '.join(moved))
    if bad:
        warn('not read back as written: %s' % '; '.join('%s - %s' % (describe(s[0], s[2], ports), why_bad[s[0]])
                                                         for s in bad))
    if not sets:
        # putting back: what read back as found is done, the rest left for the next run - never set again
        kept = dict(after)
        bad_keys = {s[0] for s in bad}
        for key, item in during.items():
            if key in bad_keys:
                kept[key] = item
        for s in steps:
            if s[0] not in bad_keys:
                log('switch-qos: %s - %s (%s)' % (describe(s[0], s[2], ports), change(s), why))
        save_state(kept, owner)
        if bad:
            log('switch-qos: could not put back %s; kept to put back at the next run'
                % '; '.join(describe(s[0], s[2], ports) for s in bad))
        return 1
    undo = list(reversed(steps))
    left, _, _, _, why_left = write(undo, 1)
    if left:
        print('PUT BACK DIFFERS: %s - the state keeps what was found and what this run wrote; switch_qos.py '
              'show, then clear' % '; '.join(describe(s[0], s[1], ports) for s in left), file=sys.stderr)
        log('switch-qos: a run that was not kept could not put back %s'
            % '; '.join('%s - %s' % (describe(s[0], s[1], ports), why_left[s[0]]) for s in left))
        return 1
    log('switch-qos: a run that was not kept was put back as found: %s'
        % '; '.join('%s - %s, then back' % (describe(s[0], s[2], ports), change(s)) for s in steps))
    save_state(base, owner)
    return 1


OWNER = {'value': ''}


def stamp():
    return time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())


def read_conf():
    try:
        with open(CONF, encoding='utf-8') as f:
            conf = json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise Refused('%s cannot be read: %s' % (CONF, exc))
    if isinstance(conf, dict):
        OWNER['value'] = str(conf.get('owner', ''))[:64]
    return conf


def locked(fn, wait=WAIT, say=warn):
    """fn's exit status, the lock held while it runs (ONE RUN AT A TIME); 75 where another run keeps it for
    longer than wait seconds: nothing asked of the switch then, and said."""
    import fcntl
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    with open(LOCK, 'a') as handle:
        deadline = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() > deadline:
                    say('another run holds %s: nothing done' % LOCK)
                    return 75
                time.sleep(0.2)
        return fn()


def cmd_apply(why='apply'):
    try:
        conf = read_conf()
    except Refused as exc:
        warn(str(exc))
        return 1
    if conf is None:
        if load_state().get('items'):
            return converge({}, why + ', no settings file: put back', False)
        print('no settings file (%s): nothing to set' % CONF)
        return 0
    return converge(conf, why, True)


def cmd_clear():
    """The settings file goes first, whatever follows: nothing sets the switch again from it - not the
    boot hook either. Then what the state holds is put back; what cannot be stays in the state."""
    try:
        os.remove(CONF)
    except FileNotFoundError:
        pass
    if not load_state().get('items'):
        print('nothing of this tool\'s is left in the switch')
        return 0
    rc = converge({}, 'clear', False)
    if rc == 0:
        print('nothing of this tool\'s is left in the switch')
    return rc


def cmd_reapply(boot):
    if not os.path.exists(CONF) and not load_state().get('items'):
        return 0
    if not boot:
        return locked(lambda: cmd_apply('reapply'))
    # at boot: after the coprocessor's link is given its address and the frame limit is set
    waited = 0
    while waited < BOOT_WAIT and any(busy(p) for p in BEFORE_US):
        time.sleep(5)
        waited += 5
    rc = 1
    for i in range(BOOT_TRIES):
        rc = locked(lambda: cmd_apply('after a coprocessor boot'))
        if rc in (0, 2):
            break
        if i + 1 < BOOT_TRIES:
            # the try's own reason is in the log above this line (warn)
            log('switch-qos: try %d of %d after the coprocessor boot did not set it (exit %d); the next in %d s'
                % (i + 1, BOOT_TRIES, rc, BOOT_PAUSE))
            time.sleep(BOOT_PAUSE)
    if rc not in (0, 2):
        log('switch-qos: not set again after the coprocessor boot (%d tries); switch_qos.py reapply' % BOOT_TRIES)
    return rc


def busy(pattern):
    try:
        return subprocess.run(['/bin/pgrep', '-f', pattern], capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def cmd_can():
    devices = {}
    assembly, family, ports = model(devices)
    why = writable(assembly, family, ports)
    print(json.dumps({'assembly': assembly, 'family': family, 'writes': why == '', 'why': why,
                      'ports': sorted(ports, key=lambda k: ports[k]), 'devices': devices,
                      'entries': len(ENTRIES)}, sort_keys=True))
    return 0


def cmd_words():
    _, _, ports = model()
    try:
        conf = read_conf() or {}
        want = parse_conf(conf, ports)
    except Refused as exc:
        print(json.dumps({'error': str(exc)}))
        return 1
    out = {'entries': {}, 'sched': {}, 'weights': None, 'pause': None, 'limits': {}}
    for i, (dscp, mask, queue) in enumerate(want['classes']):
        e = ENTRIES[i]
        p0, p2 = tcam_words(dscp, mask, queue, COUNTER[e])
        out['entries'][str(e)] = {'page0': {hex(r): x4(v) for r, v in p0.items() if v},
                                  'page2': {hex(r): x4(v) for r, v in p2.items() if v}}
    for p, mode in want['sched'].items():
        out['sched'][str(p)] = x4(sched_word(mode))
    if want['weights'] is not None:
        out['weights'] = [x4(v) for v in weight_words(want['weights'])]
    if 'pause' in wanted(want):
        out['pause'] = x4(pause_word(PAUSE_OFF))
    for p, kbit in want['limits'].items():
        edec, n, got = egress(kbit)
        out['limits'][str(p)] = {'edec': edec, 'n': n, 'kbit': got, '0x0a': x4(0x8000 | n)}
    print(json.dumps(out, sort_keys=True))
    return 0


def cmd_check(as_json):
    """Whether entries 3 and 255 - every register written -, port 0's TCAM mode and its pause still
    hold what this tool set, for the caller's status. Nothing read when this tool keeps nothing, or on a
    model it does not write; nor while another run has the switch, and ok is None then, not known."""
    out = {'ok': True, 'changed': [], 'read': False}

    def kept():
        return {k: item for k, item in load_state().get('items', {}).items()
                if k.startswith('entry:') or k in ('mode', 'pause')}

    def look():
        # the state read here, not before: a run that was waited for may have changed it
        items = kept()
        if not items:
            return 0
        try:
            res = ask(60, read_cmds({k for k in items if k == 'pause'}) + ' echo end=1')
            out['read'] = True
            for key, item in sorted(items.items()):
                cur = current(key, res)
                if not same(key, cur, item.get('set')) and not same(key, cur, item.get('pending', item.get('set'))):
                    out['ok'] = False
                    out['changed'].append(key)
        except (Refused, Failed) as exc:
            out['ok'] = False
            out['error'] = str(exc)
        return 0 if out['ok'] else 1

    rc = 0
    if kept() and not writable(*model()):
        rc = locked(look, CHECK_WAIT, lambda said: out.update(ok=None, error=said))
    if as_json:
        print(json.dumps(out, sort_keys=True))
    elif 'error' in out:
        print('not read: %s' % out['error'])
    elif not out['read']:
        print('nothing of this tool\'s to check')
    else:
        print('the switch holds what this tool set' if out['ok'] else
              'changed since this tool set it: %s' % ', '.join(out['changed']))
    return rc


def cmd_show(as_json):
    assembly, family, ports = model()
    if family not in ('armada', 'octeontx') or not ports:
        print('not an appliance whose switch this tool knows', file=sys.stderr)
        return 1
    if family == 'armada':
        # port registers alone: no TCAM operation at all - the engine is shared with the network agent
        cmd = 'echo p4=$(t r 0 0x04); echo p8=$(t r 0 0x08); echo m0=$(t r 0 0x0d); echo end=1'
        try:
            turns = put_tool()
        except Failed as exc:
            print(str(exc), file=sys.stderr)
            return 1
        if not turns:
            syslog('switch-qos: show, by hand; ' + SHARED)
            print(SHARED, file=sys.stderr)
    else:
        cmd = 'echo m0=$(t r 0 0x0d); echo p0=$(t f 0 %d);' % FC
        for e in ENTRIES:
            cmd += read_entry_cmds(e)
            cmd += ' echo h%d=$(c 0 %d 1);' % (e, 0x08 + COUNTER[e])
        cmd += census_cmds('c')
        for p in sorted(set(ports.values())):
            cmd += ' echo s%d=$(t q %d 0); echo d%d=$(t r %d 0x09); echo l%d=$(t r %d 0x0a);' % (p, p, p, p, p, p)
        cmd += read_weights_cmds() + ' echo end=1'
    try:
        res = ask(240, cmd)
    except Failed as exc:
        print(str(exc), file=sys.stderr)
        return 1
    out = shown(assembly, family, ports, res)
    if as_json:
        print(json.dumps(out, sort_keys=True))
    else:
        for line in out['lines']:
            print(line)
    return 0 if not out['unreadable'] else 1


def pause_said(byte, item):
    """Port 0's pause as show says it: on or off, and as found or as this tool set it."""
    said = '%s (0x%02x)' % ({0x0c: 'on', 0x08: 'off'}.get(byte & 0x0c, 'not forced'), byte)
    if item and byte in (item.get('set'), item.get('pending')) and byte != item.get('found'):
        return said + ', by this tool; found 0x%02x' % item['found']
    if not item or byte == item.get('found'):
        return said + ', as found' + ('; this tool sets it off again at its next reapply' if item else '')
    return said + ', neither as found nor as this tool set it'


def hits_since(raw, counted):
    """The frames an entry counted since its load: its counter now less what it read before the load;
    None without a count kept, or with a counter that reads below it (cleared, or gone round)."""
    if not isinstance(counted, int) or isinstance(counted, bool) or not str(raw or '').isdigit():
        return None
    return int(raw) - counted if int(raw) >= counted else None


def hits_said(raw, since, counted, counter):
    """An entry's hits as show says them."""
    if since is not None:
        return '%d frames since it was loaded (TCAMCounter%d %s)' % (since, counter, raw)
    if isinstance(counted, int) and str(raw or '').isdigit():
        return 'TCAMCounter%d %s frames, below the %d it read before the load: cleared or gone round since' % (
            counter, raw, counted)
    return 'TCAMCounter%d %s frames since the coprocessor\'s boot, what earlier entries counted among them' % (
        counter, raw if raw is not None else '?')


def shown(assembly, family, ports, res):
    """What show read, as lines and as values."""
    lines, out, bad = [], {'assembly': assembly, 'family': family}, []

    def get(key):
        v = res.get(key, '')
        if re.match(r'^0x[0-9a-fA-F]{4}$', v):
            return int(v, 16)
        bad.append(key)
        return None
    m0 = get('m0')
    out['tcam_mode'] = None if m0 is None else m0 & 3
    lines.append('port 0 (the coprocessor) TCAM mode: %s' % (
        'unreadable' if m0 is None else {0: 'off', 1: '48-byte', 2: '96-byte', 3: 'mode 3'}[m0 & 3]))
    state = load_state()
    items = state.get('items', {})
    out['entries'] = {}
    if family == 'armada':
        p4, p8 = get('p4'), get('p8')
        out['port0'] = {'0x04': p4, '0x08': p8, '0x0d': m0}
        lines.append('port 0: 0x04 %s, 0x08 %s, 0x0d %s' % tuple('unreadable' if v is None else x4(v)
                                                                for v in (p4, p8, m0)))
        lines.append('the XGS 136 family: port registers alone - the TCAM is not read here, its engine being '
                     'shared with the network agent - and nothing is written')
    else:
        p0 = get('p0')
        if p0 is not None and p0 >> 8 != FC:
            bad.append('p0')
            p0 = None
        out['pause'] = None if p0 is None else {'value': p0 & 0xff, 'on': (p0 & 0x0c) == 0x0c,
                                                'what': pause_said(p0 & 0xff, items.get('pause'))}
        lines.append('port 0 (the coprocessor) pause: %s' % ('unreadable' if p0 is None else out['pause']['what']))
        for e in ENTRIES:
            try:
                cur = entry_from(res, e)
            except Refused:
                bad.append('entry %d' % e)
                lines.append('TCAM entry %d: unreadable' % e)
                continue
            item = items.get('entry:%d' % e)
            raw = res.get('h%d' % e)
            since = None
            if cur is None:
                what = 'free'
            elif item and same('entry:%d' % e, cur, item.get('set')):
                since = hits_since(raw, item.get('counted'))
                what = 'this tool\'s: DSCP %d mask 0x%02x -> queue %d, %s' % (
                    item['set']['dscp'], item['set']['mask'], item['set']['queue'],
                    hits_said(raw, since, item.get('counted'), COUNTER[e]))
            else:
                what = 'in use by something else (keys %s %s)' % (x4(cur['p0']['2']), x4(cur['p0']['3']))
            out['entries'][str(e)] = {'what': what, 'hits': raw, 'since_load': since}
            lines.append('TCAM entry %d: %s' % (e, what))
        census = census_from(res, 'c')
        out['census'] = census
        lines.append('the vendor\'s entries around them: %s; get-next after 2: %s, after 3: %s' % (
            ', '.join('%d keys %s %s' % (e, census['%dk1' % e], census['%dk2' % e]) for e in CENSUS),
            census['next2'], census['next3']))
        out['ports'] = {}
        for label, p in sorted(ports.items(), key=lambda kv: kv[1]):
            s, d, l_ = get('s%d' % p), get('d%d' % p), get('l%d' % p)
            if None in (s, d, l_):
                lines.append('%s (switch port %d): unreadable' % (label, p))
                continue
            rate = limit_kbit(d, l_)
            lim = 'none' if rate is None else ('frame mode, N %d' % (l_ & 0x3fff) if rate == 'frames' else
                                               '%d kbit/s (eDec %d, N %d)' % (rate, d & 0x7f, l_ & 0x3fff))
            out['ports'][label] = {'sched': s & 0xff, 'limit_kbit': rate}
            lines.append('%s (switch port %d): scheduling %d (%s); egress limit %s' % (
                label, p, s & 0xff, MODES.get(s & 0xff, '?'), lim))
        try:
            seq = weights_from(res)
            out['weights'] = seq
            counts = ', '.join('%d: %d' % (q, seq.count(q)) for q in range(7, -1, -1))
            lines.append('weights: %d turns - queue %s' % (len(seq), counts))
        except Refused:
            bad.append('weights')
            lines.append('weights: unreadable')
    lines.append('kept by this tool: %s' % (json.dumps(items, sort_keys=True) if items else 'nothing'))
    out['unreadable'] = bad
    out['lines'] = lines
    return out


def usage():
    print(__doc__.split('THE SETTINGS FILE')[0].strip().split('\n\n', 1)[1], file=sys.stderr)
    print('switch_qos.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)', file=sys.stderr)
    return 64


def main(argv):
    if not argv:
        return usage()
    cmd, rest = argv[0], argv[1:]
    if cmd == 'show' and rest in ([], ['--json']):
        return locked(lambda: cmd_show(rest == ['--json']))
    if cmd == 'check' and rest in ([], ['--json']):
        return cmd_check(rest == ['--json'])
    if cmd == 'apply' and not rest:
        return locked(cmd_apply)
    if cmd == 'reapply' and rest in ([], ['--boot']):
        return cmd_reapply(rest == ['--boot'])
    if cmd == 'clear' and not rest:
        return locked(cmd_clear)
    if cmd == 'can' and not rest:
        return cmd_can()
    if cmd == 'words' and not rest:
        return cmd_words()
    return usage()


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
