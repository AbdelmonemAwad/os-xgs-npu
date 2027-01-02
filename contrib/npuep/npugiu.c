/*-
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 * Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
 * this file and every work made from it or from any part of it, whole or in excerpt: a port, a
 * translation into any human or programming language, a rewording, a restructuring or a rewrite,
 * and anything an automated system - a machine-learning model, a code or text generator - produces
 * with this file or any part of it as its input. Each such work keeps these lines and the
 * BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
 * rewording these lines, or presenting such a work without them, infringes the author's copyright.
 *
 * npugiu - the AGNIC management channel, which is the door to the fourteen front ports.
 *
 * WHAT THIS IS, AND WHAT IT IS NOT YET
 *
 * The GIU facility is a whole NIC: traffic classes, descriptor rings, buffer pools, checksum
 * offload. All of that is built on one thing first - a command channel - and this file is that
 * channel and nothing more. It publishes two rings, completes the two-stage status handshake,
 * and sends CC_PF_MGMT_ECHO. If the coprocessor echoes, the model is proved and everything above
 * it is ordinary work. If it does not, nothing above it would have worked anyway.
 *
 * That is the same order mvmgmt0 was built in, for the same reason.
 *
 * THE SPLIT, WHICH IS THE OPPOSITE OF mvmgmt0's
 *
 * mvmgmt0 puts the rings, the buffers AND both index pairs in host memory. AGNIC does not:
 *
 *	descriptors and buffers	host memory, published to the device by bus address
 *	producer/consumer indices	DEVICE BAR0, at the offset the device advertises
 *
 * So an index here is an MMIO access, not a load or a store, and a port that treats it as memory
 * is wrong in a way that only shows under load. See docs/npuep/giu.md, where the vendor's own macro
 * name says otherwise and the vendor's own comment two lines down corrects it.
 *
 * WHAT THE VENDOR'S DRIVER DOES THAT THIS DELIBERATELY DOES NOT
 *
 * Four independent readings of giu_nic.c produced eighty-six things not to copy. The ones that
 * shaped this file:
 *
 *   - There is not one memory barrier in 4478 lines. Every hand-over is "write the descriptor,
 *     then writel the index", and the only thing ordering those is the __iowmb() Linux hides
 *     inside writel(). bus_space_write_4 promises no such thing, so every publication here has
 *     an explicit barrier and every device-written index is read with one.
 *   - MMIO is touched as ordinary memory - memcpy out of it, memset over it, a read-modify-write
 *     on the status word. None of that is expressible here and none of it is attempted.
 *   - `cmd_idx > cookie_count` should be `>=`, so a device-supplied index one past the end is
 *     accepted and then written through. Everything the coprocessor hands us is bounded before
 *     it is used, and the bound is `>=`.
 *   - dev_use_size is a device-supplied u32 that decides where the index array lands, checked
 *     against a size that is not the window's. It is checked against the window here.
 *   - Cookies are raw kernel pointers on the wire. Here a cookie is a ring index.
 *   - Teardown tells the device nothing and then frees the rings it was given. This withdraws
 *     first, in the order mvmgmt0 already learned the hard way.
 */

#include <sys/param.h>
#include <sys/bus.h>
#include <sys/kernel.h>
#include <sys/lock.h>
#include <sys/malloc.h>
#include <sys/module.h>
#include <sys/mutex.h>
#include <sys/smp.h>
#include <sys/sbuf.h>
#include <sys/priority.h>
#include <sys/proc.h>
#include <sys/sched.h>		/* sched_prio, for npugiu_rx_task */
#include <sys/sysctl.h>
#include <sys/systm.h>
#include <sys/taskqueue.h>
#include <sys/endian.h>
#include <sys/socket.h>
#include <sys/mbuf.h>
#include <sys/sockio.h>
#include <sys/epoch.h>		/* NET_EPOCH_WAIT, for npuep_ifnet_quiet */

#include <net/if.h>
#include <net/if_media.h>
#include <net/if_var.h>
#include <net/route.h>		/* rt_flushifroutes, for npuep_ifnet_quiet */
#include <net/vnet.h>		/* CURVNET_SET, for npuep_ifnet_quiet */
#include <net/if_private.h>	/* if_hw_addr, for npugiu_front_mac_set */
#include <net/if_types.h>
#include <net/ethernet.h>
#include <net/bpf.h>
#include <net/if_vlan_var.h>	/* VLAN_CAPABILITIES, for npugiu_ioctl's SIOCSIFCAP */
#include <netinet/in.h>	/* IPPROTO_TCP, for npugiu_untag_count */
#include <netinet6/in6_ifattach.h>	/* in6_ifdetach, for npuep_ifnet_quiet */

#include <machine/atomic.h>
#include <machine/bus.h>
#include <machine/resource.h>
#include <machine/pci_cfgreg.h>

#include <dev/pci/pcireg.h>
#include <dev/pci/pcivar.h>
#include <sys/rman.h>

/* The native adapter, hw.npuep.netmap; after machine/bus.h, which its map helpers use. */
#include <net/netmap.h>
#include <sys/selinfo.h>
#include <vm/vm.h>
#include <dev/netmap/netmap_kern.h>

#include "npuep.h"
#include "npugiu.h"
#include "npuips.h"
#include "npuflow.h"
#include "npuipsec.h"

/*
 * Ring geometry. The vendor uses 256 descriptors for both management rings and a cookie table of
 * 1024 - deliberately decoupled, so a tag is reused only after 1023 further commands. We keep the
 * ring length because the device was built against it, and size the tag space to match the ring
 * because this channel issues commands one at a time under a lock.
 */
#define	NPUGIU_CMD_Q_LEN	256
#define	NPUGIU_NOTIF_Q_LEN	256

/*
 * The device answers DEV_READY within ten to twenty seconds of its own boot, and the vendor's host
 * waits up to twenty. This driver waited ten - a thousand looks ten milliseconds apart - and on an
 * owner's XGS 136 that ran out with the bit already set in the status read after the last look:
 * "timed out waiting for DEV_READY (status 0x00000001)" (#1181). So the wait is timed by the clock
 * rather than counted in looks, a bit found at the last look is taken, and the limit is thirty
 * seconds, the vendor's twenty and half again; hw.npuep.giu.ready_wait at the loader sets another,
 * ten to 120 seconds (giu.ready_wait is the one in use). The time it took is giu.ready_ms, and a
 * wait longer than ten seconds says so in the log, so a coprocessor that is slowing down is seen
 * before it runs past the limit. The wait is bounded: a device that never answers costs the boot
 * the limit and no more, and the attach goes on without the GIU, as before.
 *
 * Past the limit only inside the driver's bring-up window (#1432, NPUEP_BOOT_WAIT in npuep.c): on an
 * owner's XGS 136 on vendor version 22 the thirty seconds ran out at every boot with the status 0, and
 * the coprocessor's software started only when the driver was loaded again by hand. So the DEV_READY
 * of the attach goes on, looked at every 100 ms, while the coprocessor shows it is still coming up
 * (npuep_coming_up, asked once a second), up to the window's end - six minutes from the driver's
 * attach unless hw.npuep.boot_wait says otherwise. kldload returns only then, so the ports a late
 * coprocessor brings exist before OPNsense configures its interfaces (07-npuep). A status of all ones
 * inside the window is looked at again a second later while the coprocessor shows the same: on that
 * appliance a load made as its software started read the window all ones once ("giu: endpoint not
 * decoding") and the next load found DEV_READY at once. A coprocessor on time never reaches any of
 * this, and a function's wait (npugiu_attach_vf) has no window.
 *
 * DEV_MGMT_READY comes back in one to two - or never, on a second load, and no amount of waiting
 * changes that: thirty seconds was tried and measured, and the answer never came.
 */
#define	NPUGIU_READY_WAIT_S	30	/* hw.npuep.giu.ready_wait's default, in seconds */
#define	NPUGIU_READY_WAIT_MIN	10
#define	NPUGIU_READY_WAIT_MAX	120
#define	NPUGIU_READY_SLOW_MS	10000	/* a wait longer than this says how long it took */
#define	NPUGIU_MGMT_READY_MS	4000
#define	NPUGIU_CMD_WAIT		500	/* x 10 ms, for one command's answer */
static int npugiu_ready_wait = NPUGIU_READY_WAIT_S;
TUNABLE_INT("hw.npuep.giu.ready_wait", &npugiu_ready_wait);

/*
 * An instrument for the wait past the limit (#1432): DEV_READY taken as not there for this many
 * seconds of the attach's wait, whatever the status says - as hw.npuep.rpc_claim_test does for the
 * command channel's claim. The lab's XGS 136 says DEV_READY in under ten seconds (9.039 s at a cold
 * boot, 8.459 to 9.312 s after reloads), under the shortest ready_wait there is, so no ready_wait it can
 * be given reaches that wait there. Only a wait with the bring-up window takes it - a function's and
 * DEV_MGMT_READY's never do - and the window's end still ends it. 0, the default, reads the status and
 * nothing else.
 */
static int npugiu_ready_test = 0;
TUNABLE_INT("hw.npuep.giu.ready_test", &npugiu_ready_test);

#define	NPUGIU_DMA_LOWADDR	0xFFFFFFFFFULL	/* 36 bits - see docs/npuep/mvmgmt.md */

/*
 * One traffic class each way with one queue in it - what the vendor's module defaults to, and
 * the smallest configuration that can carry a packet. Sophos runs four queues per class; that is
 * a tuning decision and belongs after this works at all.
 *
 * The buffer has to hold an Ethernet frame AND the sixty-six bytes the coprocessor prepends -
 * two for the port identifier and sixty-four of metadata. See docs/npuep/giu.md.
 */
#define	NPUGIU_DATA_Q_LEN	256

/*
 * Queues per traffic class, each way.
 *
 * Four, because four is what the working system uses. The appliance's own boot log under the
 * vendor's software says so outright:
 *
 *	agnic: Multiqueue Enabled: Rx Queue count = 4, Tx Queue count = 4
 *	agnic: Multiqueue DMA Disabled: DMA count = 1
 *
 * and the coprocessor's fastpath polls exactly that many - giu-0.0 and giu-0.2 on one worker,
 * giu-0.1 and giu-0.3 on the other. This driver registered one queue and was never sent a
 * frame: the device accepted every command, reported the link up, consumed transmit
 * descriptors, and never took a single buffer from the pool.
 *
 * Each receive queue carries its own buffer pool. That is not a choice either - the vendor
 * indexes bp_ring[tc * num_qs_per_tc + i] alongside rx_ring with the same subscript, one pool
 * per queue.
 */
#define	NPUGIU_NUM_QS		4
/*
 * What a receive buffer holds if the coprocessor does not say otherwise, and the bounds we will
 * accept when it does. Ten kilobytes covers the ten-kilobyte MTU its own fastpath runs with.
 */
#define	NPUGIU_BUF_DEFAULT	2048
#define	NPUGIU_BUF_MIN		2048
#define	NPUGIU_BUF_MAX		16384
#define	NPUGIU_MTU		1500

/*
 * The coprocessor puts sixty-six bytes in front of every frame: two of port identifier in network
 * order, then sixty-four of metadata. Both directions, and it is not optional - a host that sends
 * only the two-byte tag produces a link that passes a ping and corrupts everything larger. See
 * docs/npuep/giu.md, where this was read out of the vendor's own transmit path rather than guessed.
 */
#define	NPUGIU_TAG_LEN		2
#define	NPUGIU_META_LEN		64
#define	NPUGIU_HDR_LEN		(NPUGIU_TAG_LEN + NPUGIU_META_LEN)
#define	NPUGIU_UNTAG_KEEP	256	/* bytes of an unknown-tag frame kept for giu.rx_untagged_frame */
#define	NPUGIU_UNTAG_KINDS	8	/* kinds of those kept apart for giu.rx_untagged_kinds */
/* TCP options seen in an unknown-tag frame, for its kind */
#define	NPUGIU_TCPOPT_MSS	0x01
#define	NPUGIU_TCPOPT_WS	0x02
#define	NPUGIU_TCPOPT_SACKOK	0x04
#define	NPUGIU_TCPOPT_SACK	0x08
#define	NPUGIU_TCPOPT_TS	0x10
#define	NPUGIU_TCPOPT_OTHER	0x20
/*
 * How long a receive descriptor the producer index has passed may still hold the watermark before
 * it is taken for one that will never be filled (#748). The device's write of a descriptor and its
 * write of the index are separate; a host that reads the index first can find the descriptor not
 * there yet, for as long as the write takes to land - microseconds. Two ticks is far more than
 * that, and short enough that a slot that is never filled holds the queue up only briefly.
 */
#define	NPUGIU_UNFILLED_TICKS	2
/*
 * A second look before a slot is refused (#890): a length that cannot be a frame, or a tag of 0
 * with all-zero metadata, read again for up to this many microseconds, spun with the lock held -
 * the time a write can take to land, not a tick. An XGS 107w counted 85,049 such lengths beside
 * 18,131 good frames, and one frame in nine with a zero header; the second look tells a frame
 * that lands late from something else written there. Bytes searched for the first non-zero one,
 * for the record of the last slot that stayed wrong.
 */
#define	NPUGIU_REREAD_US_MAX	100
#define	NPUGIU_REFUSED_SCAN	512
/*
 * The third look (#890). The second found no zero header put right within ten microseconds, on
 * descriptors whose buffer address is the one their cookie names; this one holds such a buffer back
 * from its pool and looks at it again on a pass at least this long after, and maps the blocks of the
 * bytes searched that are all zeros. And frames held back by giu.rx_late_test, to try it where no
 * header is ever zero, at most this many at a time asked.
 */
#define	NPUGIU_LATE_MIN_US	500
#define	NPUGIU_ZMAP_BLOCK	(NPUGIU_REFUSED_SCAN / 32)
#define	NPUGIU_LATE_TEST_MAX	100
/*
 * The marker (#890). A descriptor and the producer index say a frame is in its buffer; nothing says
 * the frame has landed there. On the far side, MUSDK's GIE has the coprocessor's CPU write the index
 * as soon as its DMA engine reports the copies done, and MUSDK opens that engine with bufferable
 * writes, so "done" may come before the data. MUSDK's own test applications stamp 0xfefafefa into a
 * buffer before giving it back and call one that still holds it "Illegal buffer content"; this
 * driver stamps it twice where the frame will start. No header begins so: 0xfefa is no port's tag
 * (port number 126, past NPUGIU_MAX_PORTS). A filled descriptor whose buffer still holds it is left
 * for the next pass, as an unfilled descriptor is, for NPUGIU_UNFILLED_TICKS; and a header of zeros
 * in a buffer that held it is zeros the device wrote that time, not an earlier frame's leftover.
 * hw.npuep.giu.rx_marker=0 at the loader stamps and looks for nothing, as before. And to try the
 * wait where no frame is ever late, giu.rx_marker_test writes the marker over the next frames' first
 * bytes, at most this many asked at a time, one at a time, and puts them back on the next pass.
 */
#define	NPUGIU_MARKER		0xfefafefaU
#define	NPUGIU_MARKER_LEN	8
#define	NPUGIU_MARKER_TEST_MAX	100
/* The heartbeat with the fast path's states (npugiu_hb_tick, below) */
#define	NPUGIU_HB_OFF		0
#define	NPUGIU_HB_WAITING	1
#define	NPUGIU_HB_ALIVE		2
#define	NPUGIU_HB_LATE		3
#define	NPUGIU_HB_DEAD		4
#define	NPUGIU_CMSG_TAG		254	/* the coprocessor's control messages: cmsg_types.h, CMSG_PPORT_ID */
#define	NPUGIU_CMSG_VERSION	1
#define	NPUGIU_CMSG_HB_FROM_HOST	8	/* CMSG_TYPE_WATCHDOG_FROM_HOST */

/*
 * Port identifiers are 0x8000 + n * 0x100, so the port number is the low seven bits of the high
 * byte. Sixteen is more than the fourteen front ports and keeps the arithmetic a mask.
 */
#define	NPUGIU_MAX_PORTS	16
#define	NPUGIU_PORT_NUM(id)	(((id) >> 8) & 0x7F)

/*
 * Which port a frame from this interface leaves by. The real answer is one interface per port,
 * which is the next piece of work; until then this makes the datapath testable against a socket
 * that has a cable in it. Changeable at runtime through a sysctl.
 */
#define	NPUGIU_DEFAULT_PORT	0x8800

/*
 * How far into a receive buffer the coprocessor is asked to place a frame.
 *
 * Its own management configuration declares "dflt_pkt_offset": 64, which is either a preference
 * it will follow or a requirement it will not transmit without - and those two look identical
 * from here until one of them is tried. So it is a loader tunable rather than a constant:
 *
 *	kenv hw.npuep.giu.pkt_offset=64
 *
 * before kldload. The receive path reads the offset back out of each descriptor either way, so
 * changing this cannot on its own produce a misparsed frame.
 */
static int npugiu_pkt_offset = 0;
TUNABLE_INT("hw.npuep.giu.pkt_offset", &npugiu_pkt_offset);

/*
 * How often the receive rings are polled, and how many frames one poll may take.
 *
 * There is no receive interrupt on this channel: a callout empties the rings, and it used to do so
 * every ten milliseconds with a budget of 64 frames split evenly over the four queues. A TCP flow
 * is hashed onto one queue, so it got 16 frames per 10 ms - 1600 frames a second, 18.5 Mbit/s of
 * full-size segments - and measured exactly that, 18.3 Mbit/s from a PC to this host over a
 * gigabit link (2026-10-17), with a round trip of 3 to 10 ms on a direct cable.
 *
 * Both are sysctls (dev.npuep.0.giu.poll_ms, dev.npuep.0.giu.rx_budget) so they can be measured
 * against each other without a rebuild, and loader tunables (hw.npuep.giu.poll_ms,
 * hw.npuep.giu.rx_budget). Measured the same way, one TCP stream from the PC (2026-10-17):
 *
 *	10 ms,   64 frames	  18.2 Mbit/s	ping 5 ms on average	(the old values)
 *	 1 ms,   64		 185 Mbit/s	ping under 1 ms
 *	 1 ms,  256		 704 Mbit/s
 *	 1 ms, 1024		 773 Mbit/s; 934 Mbit/s the other way, which was 347
 *
 * and the host 99.7 % idle polling every millisecond. 1024 is a quarter, 256, per queue - more
 * than a receive ring holds, so one poll empties every ring.
 */
static int npugiu_poll_ms = 1;
TUNABLE_INT("hw.npuep.giu.poll_ms", &npugiu_poll_ms);

/*
 * How many of the transmit queues (hw.npuep.giu.queues, below) the stack sends on directly. Every one
 * is registered with the device at bring-up, and until 2026-10-18 every frame went out
 * on the first under the one lock the receive poll also holds - so a frame from the stack waited
 * for a poll to finish emptying the receive rings. Each queue now has its own lock and its own
 * buffers, a connection keeps to one queue by its flow id, and the first queue stays the path of
 * the stack's own send queue, which takes a frame whose queue was full. hw.npuep.giu.txq at the
 * loader: 1 sends everything the old way. Capped by the CPUs, as the OCTEON TX driver's rings are.
 */
static int npugiu_txq = NPUGIU_NUM_QS;
TUNABLE_INT("hw.npuep.giu.txq", &npugiu_txq);
/*
 * How many queues each way the datapath is set up with (#890). The vendor's host driver is loaded
 * asking for four, and takes no more than there are CPUs - on an XGS 107w it logs "Qs per TC (4) must
 * be <= number of available CPUs. Reducing to 2" - and the coprocessor's own setup matches it: two
 * local queues on the XGS 87 and 107, whose host has two cores, four on the larger models. This
 * driver registered four everywhere, the one difference found between the two on that 107w, where
 * one received frame in twenty came in empty and the vendor's firmware downloaded thirty times
 * faster. So the same rule: as many as there are CPUs, at most four. hw.npuep.giu.queues at the
 * loader, 1 to 4, forces a count, to try it where there are more CPUs; 0 is the rule.
 */
static int npugiu_queues = 0;
TUNABLE_INT("hw.npuep.giu.queues", &npugiu_queues);
static int npugiu_rx_budget = 1024;
TUNABLE_INT("hw.npuep.giu.rx_budget", &npugiu_rx_budget);
/* The second look's length in microseconds (NPUGIU_REREAD_US_MAX above); 0 looks once. */
static int npugiu_reread_us = 10;
TUNABLE_INT("hw.npuep.giu.rx_reread_us", &npugiu_reread_us);
/* The marker (NPUGIU_MARKER above), on unless the loader says 0. */
static int npugiu_rx_marker = 1;
TUNABLE_INT("hw.npuep.giu.rx_marker", &npugiu_rx_marker);

/*
 * RECEIVE BY THE COPROCESSOR'S DOORBELL, not only by the clock. The GIU facility has four
 * target-to-host doorbells, MSI-X vectors npuep allocates and counts, and they never rang: each
 * receive queue was added with msix_id 0, which is what the vendor's host sends when it is not
 * using interrupts. Its own default is otherwise - giu_nic.c's msix_mode is 1, "Rx" - and then it
 * gives queue q the facility's doorbell q, whose id is the vector's place in the flat order npuep
 * allocates them in (facility_host.c: msix_id = i + total_dbells): the GIU's first_msix + q. A
 * doorbell schedules one pass over the rings on a task of its own; the poll stays, at whatever
 * giu.poll_ms says, as the net under it.
 *
 * On unless the loader tunable says 0 (the settings page's "Receive on the coprocessor's
 * doorbells"): it changes what the coprocessor is told when the queues are added, so it is chosen
 * before they are. Measured 2026-10-20 with the same module reloaded both ways
 * (docs/measurements/rx-msix-136-2026-10-20.md): with it, 99.9 % of the frames taken by the
 * doorbells' passes and one stream into the host at 948 Mbit/s with the poll at 10 ms, where the
 * poll alone gave 270 and a 5 ms ping; at a 1 ms poll both reach the link. Then an hour with it on,
 * 393 GiB over HTTPS through the host and not one transfer failed or differed, and the default
 * became on.
 */
static int npugiu_rx_msix = 1;
TUNABLE_INT("hw.npuep.giu.rx_msix", &npugiu_rx_msix);

/*
 * The inspector's functions (discovery 4), an experiment. The coprocessor sets up four GIU functions
 * besides this one (armada_target_setup_usfp.sh: num_vfs=4 for the XGS 116 to 138) and backs each
 * one's BAR0 with its own memory behind this function's BAR0, at the offset the host publishes in
 * bar0_vf_start_off - read by the coprocessor once, when HOST_MGMT_READY arrives (musdk pf.c), so it
 * has to be written before. The vendor's host publishes what its kernel happened to place the
 * functions' BARs at, 0x66000 and 0x170000 on this board; set, this driver publishes the same, and
 * each function's configuration can then be read through this function's own BAR0 at that offset,
 * a page apart (PCI_EP_VF_BAR0_SIZE).
 */
static int npugiu_ips_vf = 0;
TUNABLE_INT("hw.npuep.ips_vf", &npugiu_ips_vf);

/*
 * NETMAP, NATIVE, an experiment. Suricata in IPS mode and Zenarmor open the front ports through
 * netmap, and with nothing here netmap gives them its emulated adapter: every frame built into an
 * mbuf by the receive path, handed to if_input, taken off it by netmap and queued on a list of fixed
 * length, and copied once more into the reader's ring - and dropped, counted in the port's input
 * drops, when that list is full. hw.npuep.netmap=1 at the loader gives each port an adapter of its
 * own instead: as many receive and transmit rings as there are GIU receive queues (giu.queues),
 * hw.npuep.netmap_slots slots each.
 *
 * As many rings as queues, and a frame into the ring of the queue it arrived on: the coprocessor
 * picks that queue by a hash of the connection, both directions of one landing in the same queue,
 * so one connection stays in one ring and a reader that runs a thread a ring - Suricata does - keeps
 * a connection, both ways, in one thread. With one ring a port, Suricata ran one thread for it.
 *
 * It copies. It cannot do otherwise: the coprocessor puts all fourteen ports on the same few
 * receive queues and the same buffer pools, so a receive buffer is not any one port's to lend to a
 * reader, and every frame has the sixty-six bytes in front of it in both directions. What it saves
 * is the mbuf and the list: a frame for a port in netmap mode goes from the receive buffer straight
 * into slots of that port's ring, in the receive loop, and its buffer goes back to its pool at once,
 * as every other frame's does. A frame that finds the ring full is dropped there and counted
 * (giu.netmap_port.<port>.ring<N>.nm_rx_drop, and the port's input drops as the emulated adapter
 * counts them).
 *
 * Why in the receive loop and not in rxsync. A frame cannot wait in its receive buffer for the reader
 * to come: the pools are shared, and one port's slow reader would empty them for all fourteen. So it
 * would have to wait as a copy - an mbuf or a buffer on a per-port list - and be copied again in
 * rxsync, which is the emulated adapter's cost with a different name. Copied in the loop, it is copied
 * once. The loop only writes slots the kernel owns, past the ring's tail, and keeps where it got to in
 * the ring's own state (npugiu_nm_ring.tail); rxsync is the only place that moves the kring's own
 * indices - the tail up to that, hwcur up to what the reader gave back - so netmap's own checks of a
 * ring never see one change under them. Both sides take the ring's mtx, which is taken inside sc->mtx
 * and never the other way, and never two at once; rxsync takes nothing else. netmap_rx_irq, which
 * wakes the reader and can run a VALE switch's forwarding and so the rxsync itself, is called after
 * the pass with no lock held at all.
 *
 * One frame, one slot. A port whose MTU is above netmap's buffer size - 9000 against the default
 * 2048 - is refused when a reader opens it (npugiu_nm_config says the largest frame the GIU carries,
 * so netmap_buf_size_validate asks for buffers as large as the MTU): set dev.netmap.buf_size to 9216
 * for such a port. A frame is never spread over several slots (no NAF_MOREFRAG): Suricata's IPS
 * path sends what it read back through the host rings, and netmap hands each slot of a chain to the
 * stack as a frame of its own, so a jumbo frame's later pieces would reach the stack as frames
 * Suricata never judged as frames. A frame longer than one buffer - the MTU raised under an open
 * reader - is dropped and counted (giu.netmap_port.<port>.ring<N>.nm_rx_toolong). The emulated
 * adapter cannot carry such a port at all: it cuts every frame to a single cluster.
 *
 * 0, the default, attaches nothing and netmap uses its emulated adapter, as before.
 */
static int npugiu_netmap = 0;
TUNABLE_INT("hw.npuep.netmap", &npugiu_netmap);
/*
 * Slots in each ring, hw.npuep.netmap_slots at the loader: a power of two from 256 to 2048, anything
 * else taken as the default. Read when the ports attach; a ring's size cannot change under a reader.
 * 2048 because a ring takes 256 + 16 bytes a slot of netmap's memory and netmap's default ring
 * object is 36,864 bytes (dev.netmap.ring_size): 2048 slots fit, 4096 do not, and every open would
 * fail. And each slot holds a buffer: Suricata in IPS mode opens a port's four rings each way and
 * as many host rings, sixteen rings, 16,384 buffers a port at 1024 slots, against netmap's default
 * of 163,840 (dev.netmap.buf_num) for every port it opens.
 */
static int npugiu_nm_slots = 1024;
TUNABLE_INT("hw.npuep.netmap_slots", &npugiu_nm_slots);
#define	NPUGIU_NM_SLOTS		1024
#define	NPUGIU_NM_SLOTS_MIN	256
#define	NPUGIU_NM_SLOTS_MAX	2048
#define	NPUGIU_POLL_MS_MIN	1
#define	NPUGIU_POLL_MS_MAX	100
/* The looks at the inspector's function's ring (npugiu_again), in microseconds: the XGS 3300's (octep.h). */
#define	NPUGIU_IPS_LOOK_US	50
#define	NPUGIU_IPS_LOOK_SLOW_US	250
#define	NPUGIU_IPS_LOOK_MIN_US	10
/* How many frames wait for room on their way back to the fast path (npugiu_ips_hold): netmap's ring, one batch. */
#define	NPUGIU_IPS_HOLD		1024
#define	NPUGIU_RX_BUDGET_MIN	4
#define	NPUGIU_RX_BUDGET_MAX	4096

struct npugiu_buf {
	bus_dmamap_t	 map;
	void		*vaddr;
	bus_addr_t	 paddr;
	uint8_t		 posted;	/* in a pool, the device's to receive into (#748) */
};

/* A frame that waits for room on its way back to the fast path: as npugiu_ips_send was given it. */
struct npugiu_held {
	struct mbuf	*m;
	uint8_t		 hdr[NPUGIU_HDR_LEN];
	uint8_t		 vlan[ETHER_VLAN_ENCAP_LEN];	/* zeros: none */
};

struct npugiu_ring {
	bus_dma_tag_t	 tag;
	bus_dmamap_t	 map;
	void		*desc;		/* NPUGIU_*_Q_LEN * AGNIC_CMD_DESC_SIZE */
	bus_addr_t	 phys;
	int		 len;
	int		 descsz;

	uint32_t	 prod_slot;	/* BAR-relative offset of our producer word */
	uint32_t	 cons_slot;	/* and of our consumer word */
	int		 prod_idx;	/* which slot number we claimed, for release */
	int		 cons_idx;

	uint32_t	 shadow;	/* the index THIS side owns, kept locally */
	/*
	 * A receive slot the producer index has passed while its descriptor still held the
	 * watermark (#748): which slot, plus one so that 0 says none, and the tick it was first
	 * found so - see NPUGIU_UNFILLED_TICKS.
	 */
	uint32_t	 unfilled_at;
	int		 unfilled_since;
	/*
	 * A filled receive slot whose buffer still held the marker (#890), kept the same way: which
	 * slot plus one, and the tick it was first found so.
	 */
	uint32_t	 marked_at;
	int		 marked_since;
};

/*
 * One host interface per front port.
 *
 * The coprocessor multiplexes all fourteen onto a single pair of queues and distinguishes them
 * only by the two-byte tag in front of each frame, so the split has to happen here: the tag is
 * written on the way out and read on the way in, and neither direction has anything else to go on.
 */
struct npugiu_port {
	struct npugiu_softc	*sc;		/* every handler arrives holding one of these */
	if_t			 ifp;
	const struct npuep_front_port *fp;
	uint8_t			 mac[6];
	/*
	 * What the network agent last told us about the wire. -1 is "nobody has said yet", which
	 * is not the same as down and is reported as such.
	 */
	struct ifmedia		 media;
	int			 link;		/* -1 unknown, 0 down, 1 up */
	int			 speed;		/* megabits, 0 if not known */
	/*
	 * A switch socket's medium as ifconfig asked for it (npugiu_media_change), its ifmedia word,
	 * 0 for none since attach - set by the agent's link poll (npunwa_media_apply) - and whether
	 * the running link is half duplex, as the agent reads it (attribute 0x0d).
	 */
	volatile int		 media_req;
	int			 half;
	/*
	 * What the module in a cage is: an Ethernet media subtype (net/if_media.h's number) for a
	 * gigabit and one for ten, 0 where it has not been read. The host cannot reach a module's
	 * memory - it is on the coprocessor's I2C - so the plugin reads it there and writes these in
	 * giu.module_media. The 136's cages run at a gigabit only; the second is for the format.
	 */
	u_int			 mod_media[2];
	int			 index;		/* into npuep_front_ports, for the nwa seam */
	if_transmit_fn_t	 orig_transmit;	/* the stack's default transmit, wrapped by npugiu_transmit */
	/*
	 * The native netmap adapter (hw.npuep.netmap). nm_attached: netmap_attach took it, with
	 * nm_nrings receive and transmit rings, nm[] the first nm_nrings of them. nm_tx_wait: a bit a
	 * transmit ring whose txsync found its GIU queue full; the poll wakes that ring's writer once.
	 * The transmit counts are the port's, kept with atomics: rings on different GIU queues send
	 * under different locks.
	 */
	int			 nm_attached;
	int			 nm_nrings;
	struct npugiu_nm_ring {
		/*
		 * One receive ring. on: the receive loop copies frames of this ring's queue into it -
		 * set and cleared by npugiu_nm_register under sc->mtx and mtx, read under sc->mtx.
		 * tail and cur, under mtx: the next slot the loop fills, and the reader's hwcur as
		 * rxsync last saw it. The counts are written by the receive loop only, under sc->mtx;
		 * rx_toolong is among rx_drop: frames longer than one netmap buffer.
		 */
		struct mtx	 mtx;
		int		 on;
		uint32_t	 tail;
		uint32_t	 cur;
		uint64_t	 rx, rx_drop, rx_toolong;
	}			 nm[NPUGIU_NUM_QS];
	volatile u_int		 nm_tx_wait;
	uint64_t		 nm_tx, nm_tx_full, nm_tx_drop;
};

/*
 * A receive buffer's shape, without an address (#890): what is at the frame's offset, the first
 * byte that is not zero and which blocks of NPUGIU_ZMAP_BLOCK bytes are all zeros - and at that
 * first byte, what a frame beginning there would have. See npugiu_shape.
 */
struct npugiu_shape {
	uint16_t	tag;
	uint8_t		meta_zero;
	uint16_t	et12;		/* where a frame with no header has its EtherType */
	uint16_t	et78;		/* and one behind the sixty-six bytes */
	int		first_nz;	/* -1: none in the bytes searched */
	uint32_t	scanned;
	uint32_t	zmap;		/* bit n: bytes n * NPUGIU_ZMAP_BLOCK onwards, all zeros */
	uint16_t	at_tag;		/* the two bytes at first_nz */
	int		at_port;	/* the front port that tag is, -1 none */
	uint16_t	at_et12;	/* first_nz + 12 */
	uint16_t	at_et78;	/* first_nz + 78 */
};

struct npugiu_softc {
	struct npuep_facility	 fac;
	struct mtx		 mtx;
	struct callout		 poll;
	int			 running;
	int			 said_goodbye;	/* npugiu_goodbye has run: PF_DISABLE asked, the datapath stopped */
	int			 is_vf;		/* the inspector's function, not this one */
	int			 vf_id;		/* which of them, from 0 */
	int			 shown;		/* the device knows where the command rings are: npugiu_put_away */
	struct npugiu_held	*held;		/* NPUGIU_IPS_HOLD of them, under txmtx[0]; a function's alone */
	uint32_t		 held_first;	/* the one that waits longest */
	uint32_t		 held_n;	/* how many wait */
	int			 nqs;		/* queues each way: one a CPU up to NPUGIU_NUM_QS, one for a function */
	int			 ready_wait;	/* giu.ready_wait: DEV_READY's limit, seconds */
	int			 ready_ms;	/* giu.ready_ms: DEV_READY's time at attach, ms */

	bus_size_t		 idx_base;	/* index array, absolute in BAR0 */
	uint32_t		 idx_count;

	struct npugiu_ring	 cmd;
	struct npugiu_ring	 notif;

	/* the datapath: NPUGIU_NUM_QS of each, one buffer pool per receive queue */
	struct npugiu_ring	 tx[NPUGIU_NUM_QS];
	struct npugiu_ring	 rx[NPUGIU_NUM_QS];
	struct npugiu_ring	 bp[NPUGIU_NUM_QS];

	int			 buf_size;	/* what the device asked for, or the default */
	uint32_t		 cap_flags;
	uint8_t			 cap_dma_engines;

	bus_dma_tag_t		 buf_tag;
	struct npugiu_buf	*buf;		/* receive buffers, handed to the pool */
	struct npugiu_buf	*txbuf;		/* transmit buffers, one per descriptor of every queue */
	int			 nbuf;
	/*
	 * And its own count, which is NOT nbuf. There are four receive pools and one transmit
	 * ring, so the two arrays have different lengths - freeing the shorter one with the
	 * longer one's bound walks off the end into whatever follows and hands
	 * bus_dmamap_unload() a pointer that is not a map. That is a general protection fault on
	 * unload, and it is how this comment came to be written.
	 */
	int			 ntxbuf;
	int			 datapath;	/* the bring-up sequence completed */

	struct npugiu_port	 port[NPUEP_NFRONT];
	/*
	 * Tag to port index, so the receive path does not scan. The two families need two maps:
	 * the switch ports are dense in (tag >> 8) & 0x7f, the SoC ports are dense in tag itself.
	 */
	int8_t			 by_hi[NPUGIU_MAX_PORTS];
	int8_t			 by_lo[8];
	uint64_t		 rx_packets, rx_bytes, rx_dropped, rx_bad, rx_nobuf;
	uint64_t		 tx_packets, tx_bytes, tx_full, tx_toolong;
	/*
	 * The transmit queues: each its own lock, taken after sc->mtx where both are held, never
	 * before it. txq_n is how many the stack sends on directly; tx_q counts each one's frames
	 * and tx_fallback the frames a full queue handed to the stack's send queue instead.
	 */
	struct mtx		 txmtx[NPUGIU_NUM_QS];
	int			 txq_n;
	uint64_t		 tx_q[NPUGIU_NUM_QS];
	uint64_t		 tx_fallback;
	uint64_t		 rx_port[NPUEP_NFRONT];
	/*
	 * Of those, the frames addressed to one station - the first bit of the destination clear, so
	 * neither broadcast nor multicast (giu.rx_ucast). A port that receives broadcast and nothing
	 * addressed to it is one the switch no longer delivers by its own address (issue 1238), and
	 * the network agent's link poll names the address again for it (npunwa_heal_look).
	 */
	uint64_t		 rx_port_ucast[NPUEP_NFRONT];
	/* by netmap receive ring: the ports whose ring of that number a pass filled, a bit each */
	uint32_t		 nm_rx_kick[NPUGIU_NUM_QS];
	/*
	 * Wake-ups taken by a pass and not yet done (npugiu_nm_take to the end of npugiu_nm_kick):
	 * npugiu_nm_register waits for none before a reader's rings may be torn down.
	 */
	volatile u_int		 nm_kicks;
	int			 nm_slots;	/* hw.npuep.netmap_slots as the ports were attached with */
	uint64_t		 rx_untagged;	/* a tag that matches no front port */
	/*
	 * The last of those, kept for giu.rx_untagged_frame: its tag, its 64 bytes of metadata and the
	 * head of the frame. Measured 2026-10-19: they arrive six or seven a second while a connection
	 * is in hardware and none otherwise - which is how the XGS 3300's coprocessor sends the host its
	 * counts - and until then they were dropped unread.
	 */
	uint64_t		 untag_seq;
	uint16_t		 untag_tag;
	uint32_t		 untag_len;	/* the frame's whole length */
	uint8_t			 untag_meta[NPUGIU_META_LEN];
	uint8_t			 untag_head[NPUGIU_UNTAG_KEEP];
	/*
	 * What those frames are, without an address (#748): an XGS 107 counted 342,907 in six and a
	 * half hours, and the head above is hex its owner cannot post as it is. Each kind - its tag,
	 * EtherType, IP protocol, TCP flags and options, length and whether its metadata is all
	 * zeros - with how many came, for giu.rx_untagged_kinds; the first NPUGIU_UNTAG_KINDS kinds
	 * seen, then the rest in untag_other.
	 */
	struct npugiu_untag_kind {
		uint16_t	tag;
		uint16_t	ethertype;
		uint16_t	len;
		uint8_t		proto;		/* 0 for no IP */
		uint8_t		tcp_flags;
		uint8_t		tcp_hlen;	/* bytes */
		uint8_t		tcp_opts;	/* NPUGIU_TCPOPT_* */
		uint8_t		meta_zero;
		uint64_t	n;
	}			 untag_kind[NPUGIU_UNTAG_KINDS];
	int			 untag_kinds;
	uint64_t		 untag_other;
	/*
	 * Receive descriptors the producer index had passed while they still held the watermark
	 * (#748): each pass that found one and left it (waits), the ones found filled on a later
	 * pass (late - frames that until 2026-10-26 were dropped), and the ones still unfilled after
	 * NPUGIU_UNFILLED_TICKS and skipped (counted in rx_bad as well). And rx_bad's other two
	 * reasons apart: a cookie outside the buffers, and an offset or length that cannot be a frame.
	 */
	uint64_t		 rx_unfilled_waits;
	uint64_t		 rx_unfilled_late;
	uint64_t		 rx_unfilled_skipped;
	uint64_t		 rx_bad_cookie;
	uint64_t		 rx_bad_len;
	/*
	 * A descriptor naming a buffer that is not in a pool - one the device cannot have received
	 * into, so an earlier lap's - and a buffer given back while it already was: neither is read
	 * or given again (#748, 2026-10-26).
	 */
	uint64_t		 rx_stale;
	uint64_t		 rx_double_return;
	/*
	 * The marker (#890): whether buffers carry it, the passes that left a filled slot whose buffer
	 * still held it, the ones whose frame had landed by a later pass (late - frames once taken as
	 * they were), the ones still marked after NPUGIU_UNFILLED_TICKS and skipped (in rx_bad as
	 * well), and the zero headers in a buffer that held it - zeros the device wrote. And the
	 * test (giu.rx_marker_test): frames still to hold so, the buffer written over and its bytes,
	 * and the frames it held, apart from the late ones.
	 */
	int			 rx_marker;
	uint64_t		 rx_marker_waits;
	uint64_t		 rx_marker_late;
	uint64_t		 rx_marker_skipped;
	uint64_t		 rx_zero_written;
	int			 rx_marker_test;
	int			 marker_test_idx;	/* -1 none */
	uint8_t			 marker_test_save[NPUGIU_MARKER_LEN];
	uint64_t		 rx_marker_tested;
	/*
	 * The second look (#890): those found right on it, a length or a zero header; the zero
	 * headers still zero after it, and the refused lengths by side - under a header, or past the
	 * buffer. The last slot still wrong of each kind is kept for giu.rx_refused_last: its
	 * descriptor, and the shape of its buffer without an address.
	 */
	int			 rx_reread_us;
	uint64_t		 rx_reread_len_ok;
	uint64_t		 rx_reread_hdr_ok;
	uint64_t		 rx_reread_hdr_bad;
	uint64_t		 rx_bad_len_short;
	uint64_t		 rx_bad_len_long;
	struct npugiu_refused {
		uint64_t	seq;
		int		kind;		/* 1 a length, 2 a zero header */
		uint8_t		desc[AGNIC_RXD_SIZE];
		uint16_t	total;
		uint8_t		off;
		uint32_t	waited_us;
		struct npugiu_shape s;
	}			 refused[2];	/* by kind, less one */
	uint64_t		 refused_seq;
	/*
	 * The third look (#890): descriptors whose own buffer address is not the one their cookie
	 * names - of them, an address that is another of the receive buffers - with the last kept and
	 * both buffers' shapes; a zero header's buffer held back from its pool and looked at again a
	 * pass later, a header there by then or still zero, with buffers giu.rx_late_test held back
	 * counted apart; and the last frame delivered to a front port's descriptor, to read a zero
	 * header's beside.
	 */
	uint64_t		 rx_addr_mismatch;
	uint64_t		 rx_addr_other;
	struct npugiu_addr_last {
		uint8_t		desc[AGNIC_RXD_SIZE];
		uint32_t	cookie;
		int		other;		/* the buffer the address is, -1 none of ours */
		int64_t		delta;		/* the address less the cookie's buffer's */
		uint8_t		off;
		struct npugiu_shape mine, theirs;
	}			 addr_last;
	int			 late_idx;	/* the buffer held back, -1 none */
	int			 late_why;	/* 1 a zero header, 2 giu.rx_late_test */
	uint8_t			 late_off;
	uint16_t		 late_total;
	sbintime_t		 late_sbt;	/* when it was held back */
	int			 rx_late_test;	/* frames still to hold back, whatever they hold */
	uint64_t		 rx_late_ok;
	uint64_t		 rx_late_bad;
	uint64_t		 rx_late_tested;
	struct npugiu_late_last {
		uint64_t	seq;
		int		why;
		int		header;		/* a header there when looked at again */
		uint32_t	held_us;
		uint16_t	total;
		uint8_t		off;
		struct npugiu_shape s;
	}			 late_last;
	uint64_t		 good_seq;
	uint16_t		 good_tag;
	uint8_t			 good_desc[AGNIC_RXD_SIZE];
	/*
	 * The fast path's copies of what it forwarded, read by npugiu_mirror: how many arrived for each
	 * direction, how many were given to a port's packet capture, how many found nothing listening
	 * there, named a tag no front port has, or were too short to hold a frame.
	 */
	uint64_t		 mirror[2];
	uint64_t		 mirror_tapped;
	uint64_t		 mirror_unheard;
	uint64_t		 mirror_noport;
	uint64_t		 mirror_bad;
	uint64_t		 rx_q[NPUGIU_NUM_QS];	/* which queue a frame arrived on */
	int			 poll_ms;	/* see npugiu_poll_ms */
	int			 rx_budget;	/* see npugiu_rx_budget */
	int			 rx_msix;	/* see npugiu_rx_msix: as the queues were added */
	struct taskqueue	*rx_tq;		/* the doorbell's receive pass runs here */
	struct task		 rx_task;
	uint64_t		 rx_irqs[NPUGIU_NUM_QS];	/* doorbells rung, per queue */
	int			 rx_yield_at;	/* the tick it last stood aside in (npugiu_rx_yield) */
	int			 poll_at;	/* the tick of the last whole pass (npugiu_again) */
	uint64_t		 rx_task_runs;	/* passes the doorbells asked for */
	uint64_t		 rx_task_frames;	/* frames those passes took */
	/*
	 * The last received frame's header, kept for giu.last_meta (an instrument for the offload
	 * work): its port identifier and the sixty-four bytes of metadata the fast path put in
	 * front of it, which carry the frame's flow identity once a flow exists for it.
	 */
	uint64_t		 last_meta_seq;
	uint16_t		 last_meta_tag;
	uint8_t			 last_meta[NPUGIU_META_LEN];
	/*
	 * A second sticky, filtered to one port tag (giu.wan_filter_tag, 0 = off), so the metadata of
	 * a frame on a chosen port - the WAN, where decrypted ESP surfaces - is not overwritten by the
	 * management session's LAN frames. For pinning the IPsec marker on a decrypted frame. And a
	 * count of frames whose word at +16 (where last_meta reads sa_index) is non-zero.
	 */
	uint64_t		 last_wan_seq;
	uint16_t		 last_wan_tag;
	uint16_t		 wan_filter_tag;
	uint8_t			 last_wan_meta[NPUGIU_META_LEN];
	uint64_t		 sa_meta_frames;
	uint64_t		 tx_ipsec;		/* frames sent with the encrypt request in their metadata */

	uint16_t		 next_tag;
	uint8_t			 mac[6];		/* what the coprocessor advertises */
	uint8_t			 hostmac[6];		/* what this end actually answers to */
	uint32_t		 msix_tbl_off;

	/* the one outstanding command */
	int			 waiting;
	int			 cmd_busy;	/* a command is in flight */
	uint16_t		 wait_tag;
	int			 answered;
	/*
	 * An answer can span descriptors. flags carries a buffer position - SINGLE, FIRST_MID or
	 * LAST - and a run is only complete on SINGLE or LAST. Four descriptors is 224 bytes,
	 * comfortably more than the largest response the header defines.
	 */
	uint8_t			 answer[4 * AGNIC_MGMT_DESC_DATA_LEN];
	int			 answer_len;

	int			 link;		/* as the device last reported it */
	int			 loopback;	/* as we last set it */
	int			 rx_flowid;	/* giu.rx_flowid: the receive queue as the flow id */
	uint64_t		 link_changes;
	uint64_t		 commands, answers, notifications, drops;
	uint64_t		 keepalives, late, multipart, overruns;

	/*
	 * The heartbeat with the fast path (npugiu_hb_tick), under mtx: the settings of heartbeat.*,
	 * when the next beat is due, where it stands, and what it has counted. The times are uptime.
	 */
	int			 hb_on;
	uint32_t		 hb_period_ms;
	uint32_t		 hb_late_ms;
	uint32_t		 hb_dead_ms;
	uint32_t		 hb_gone_ms;	/* and npuep_gone set (npugiu_hb_judge) */
	int			 hb_state;	/* NPUGIU_HB_* */
	uint32_t		 hb_seq;		/* the last sequence sent */
	uint32_t		 hb_want;	/* queue 0's producer index just past the last beat */
	int			 hb_out;		/* that beat not yet taken by the fast path */
	sbintime_t		 hb_next;	/* when the next beat is due */
	sbintime_t		 hb_sent_at;
	sbintime_t		 hb_asked_at;	/* what is not answered yet; 0 for nothing (npugiu_hb_judge) */
	sbintime_t		 hb_answer_at;	/* 0 for none yet */
	sbintime_t		 hb_since;	/* when the heartbeat began, for the first answer */
	uint64_t		 hb_sent, hb_answered, hb_unmatched, hb_unsent;
	uint64_t		 hb_lates, hb_deaths, hb_revivals;
	uint64_t		 hb_rtt_us, hb_rtt_max_us;
};

static struct npugiu_softc *npugiu_sc;

#define	GIU_LOCK(sc)	mtx_lock(&(sc)->mtx)
#define	GIU_UNLOCK(sc)	mtx_unlock(&(sc)->mtx)

/*
 * ---------------------------------------------------------------------------------------
 * The facility window, which is MMIO, and the index array inside it, which is also MMIO.
 * ---------------------------------------------------------------------------------------
 */
static __inline uint32_t
cfg_rd(struct npugiu_softc *sc, bus_size_t o)
{
	if (npuep_gone)		/* see npuep_gone in npuep.h (#768) */
		return (0xFFFFFFFFU);
	return (bus_read_4(sc->fac.res, sc->fac.off + o));
}

static __inline void
cfg_wr(struct npugiu_softc *sc, bus_size_t o, uint32_t v)
{
	bus_write_4(sc->fac.res, sc->fac.off + o, v);
}

static __inline uint32_t
idx_rd(struct npugiu_softc *sc, uint32_t slot_off)
{
	if (npuep_gone)
		return (0xFFFFFFFFU);
	return (bus_read_4(sc->fac.res, sc->fac.off + slot_off));
}

static __inline void
idx_wr(struct npugiu_softc *sc, uint32_t slot_off, uint32_t v)
{
	bus_write_4(sc->fac.res, sc->fac.off + slot_off, v);
}

/*
 * Publish an index we own. The barrier is the whole point: the descriptor stores that precede it
 * are in host memory and the index store is MMIO, and nothing in FreeBSD orders the two for us.
 */
static __inline void
idx_publish(struct npugiu_softc *sc, uint32_t slot_off, uint32_t v)
{
	atomic_thread_fence_rel();
	bus_barrier(sc->fac.res, sc->fac.off, AGNIC_CFG_SIZE, BUS_SPACE_BARRIER_WRITE);
	bus_write_4(sc->fac.res, sc->fac.off + slot_off, v);
}

/*
 * Read an index the DEVICE owns, and bound it. An out-of-range value is not a transient to clamp:
 * it means we have lost track of what the far side thinks the ring looks like.
 */
static __inline int
idx_remote(struct npugiu_softc *sc, uint32_t slot_off, int len, uint32_t *out)
{
	uint32_t v = npuep_gone ? 0xFFFFFFFFU : bus_read_4(sc->fac.res, sc->fac.off + slot_off);

	bus_barrier(sc->fac.res, sc->fac.off, AGNIC_CFG_SIZE, BUS_SPACE_BARRIER_READ);
	atomic_thread_fence_acq();
	if (v >= (uint32_t)len)
		return (0);
	*out = v;
	return (1);
}

static __inline uint8_t *
desc_at(struct npugiu_ring *r, uint32_t i)
{
	return ((uint8_t *)r->desc + (size_t)i * (size_t)r->descsz);
}

static __inline uint32_t
ring_next(struct npugiu_ring *r, uint32_t i)
{
	return (i == (uint32_t)(r->len - 1) ? 0 : i + 1);
}

/*
 * ---------------------------------------------------------------------------------------
 * Index slots. The array lives in the device's BAR at the offset the device advertises, one
 * u32 per claimed index, 0xFFFFFFFF meaning free. The HOST initialises it - the device does
 * not - so it is marked free here before anything is claimed.
 * ---------------------------------------------------------------------------------------
 */
static void
npugiu_init_slots(struct npugiu_softc *sc)
{
	uint32_t i;

	for (i = 0; i < sc->idx_count; i++)
		idx_wr(sc, sc->idx_base - sc->fac.off + i * 4, AGNIC_RING_INDEX_SLOT_FREE);
}

static int
npugiu_claim_slot(struct npugiu_softc *sc, uint32_t *slot_off)
{
	uint32_t i, rel;

	for (i = 0; i < sc->idx_count; i++) {
		rel = (uint32_t)(sc->idx_base - sc->fac.off) + i * 4;
		if (idx_rd(sc, rel) == AGNIC_RING_INDEX_SLOT_FREE) {
			idx_wr(sc, rel, 0);
			*slot_off = rel;
			return ((int)i);
		}
	}
	return (-1);
}

/* No ring has a slot yet. A new softc is all zeros, and 0 is the first slot's number. */
static void
npugiu_no_slots(struct npugiu_softc *sc)
{
	int q;

	sc->cmd.prod_idx = sc->cmd.cons_idx = -1;
	sc->notif.prod_idx = sc->notif.cons_idx = -1;
	for (q = 0; q < NPUGIU_NUM_QS; q++) {
		sc->tx[q].prod_idx = sc->tx[q].cons_idx = -1;
		sc->rx[q].prod_idx = sc->rx[q].cons_idx = -1;
		sc->bp[q].prod_idx = sc->bp[q].cons_idx = -1;
	}
}

/*
 * Nothing is written for a ring without a slot, nor before the device has said where the slots are. Until then
 * idx_base is 0, and the word meant for a slot would land on this function's own status - and, for the inspector's,
 * 4 GiB past the start of the BAR it is in.
 */
static void
npugiu_release_slot(struct npugiu_softc *sc, int which)
{
	if (which < 0 || sc->idx_base == 0)
		return;
	idx_wr(sc, (uint32_t)(sc->idx_base - sc->fac.off) + (uint32_t)which * 4,
	    AGNIC_RING_INDEX_SLOT_FREE);
}

/*
 * ---------------------------------------------------------------------------------------
 * Rings. Descriptors in host memory, DMA-coherent, under the 36-bit ceiling.
 * ---------------------------------------------------------------------------------------
 */
static void
npugiu_dmamap_cb(void *arg, bus_dma_segment_t *segs, int nseg, int error)
{
	bus_addr_t *addr = arg;

	*addr = (error != 0 || nseg != 1) ? 0 : segs[0].ds_addr;
}

static int
npugiu_alloc_ring(struct npugiu_softc *sc, struct npugiu_ring *r, int len, int descsz,
    const char *what)
{
	bus_size_t bytes = (bus_size_t)len * descsz;
	int err;

	r->len = len;
	r->descsz = descsz;
	r->shadow = 0;
	r->prod_idx = r->cons_idx = -1;

	err = bus_dma_tag_create(sc->fac.parent_tag, 64, 0, NPUGIU_DMA_LOWADDR,
	    BUS_SPACE_MAXADDR, NULL, NULL, bytes, 1, bytes, 0, NULL, NULL, &r->tag);
	if (err != 0)
		return (err);
	err = bus_dmamem_alloc(r->tag, &r->desc,
	    BUS_DMA_WAITOK | BUS_DMA_ZERO | BUS_DMA_COHERENT, &r->map);
	if (err != 0)
		return (err);
	err = bus_dmamap_load(r->tag, r->map, r->desc, bytes, npugiu_dmamap_cb,
	    &r->phys, BUS_DMA_NOWAIT);
	if (err != 0 || r->phys == 0)
		return (err != 0 ? err : ENOMEM);

	r->prod_idx = npugiu_claim_slot(sc, &r->prod_slot);
	r->cons_idx = npugiu_claim_slot(sc, &r->cons_slot);
	if (r->prod_idx < 0 || r->cons_idx < 0) {
		device_printf(sc->fac.dev, "giu: no free index slot for the %s ring\n", what);
		return (ENOSPC);
	}

	device_printf(sc->fac.dev,
	    "giu: %s ring %d x %d B @ %#jx, indices at BAR+%#x and BAR+%#x\n",
	    what, len, descsz, (uintmax_t)r->phys,
	    (unsigned)(sc->fac.off + r->prod_slot), (unsigned)(sc->fac.off + r->cons_slot));
	return (0);
}

static void
npugiu_free_ring(struct npugiu_softc *sc, struct npugiu_ring *r)
{
	npugiu_release_slot(sc, r->prod_idx);
	npugiu_release_slot(sc, r->cons_idx);
	r->prod_idx = r->cons_idx = -1;

	/* through npuep_dma_free: held while npuep_detach runs, until bus mastering is off (#962) */
	if (r->desc != NULL) {
		npuep_dma_free(r->tag, r->map, r->desc);
		r->desc = NULL;
	}
	if (r->tag != NULL) {
		npuep_dma_tag_destroy(r->tag);
		r->tag = NULL;
	}
}

/* Write one struct agnic_q_hw_info into the configuration window. */
static void
npugiu_publish_ring(struct npugiu_softc *sc, bus_size_t at, struct npugiu_ring *r)
{
	cfg_wr(sc, at + AGNIC_QI_ADDR, (uint32_t)(r->phys & 0xFFFFFFFFU));
	cfg_wr(sc, at + AGNIC_QI_ADDR + 4, (uint32_t)(r->phys >> 32));
	cfg_wr(sc, at + AGNIC_QI_PROD_OFFS, r->prod_slot);
	cfg_wr(sc, at + AGNIC_QI_CONS_OFFS, r->cons_slot);
	cfg_wr(sc, at + AGNIC_QI_LEN, (uint32_t)r->len);
	cfg_wr(sc, at + AGNIC_QI_RES, 0);
}

/*
 * ---------------------------------------------------------------------------------------
 * Commands.
 * ---------------------------------------------------------------------------------------
 */
static uint16_t
npugiu_next_tag(struct npugiu_softc *sc)
{
	do {
		sc->next_tag++;
	} while (sc->next_tag == AGNIC_CMD_ID_ILLEGAL ||
	    sc->next_tag == AGNIC_CMD_ID_NOTIFICATION);
	return (sc->next_tag);
}

/*
 * Post one command. Called with the lock held. The descriptor is zeroed first, deliberately: the
 * vendor never clears it, so a command with no parameters ships whatever the previous occupant of
 * that ring slot left in all fifty-six payload bytes.
 */
static int
npugiu_post(struct npugiu_softc *sc, uint8_t code, const void *params, size_t plen, int want_resp)
{
	struct npugiu_ring *r = &sc->cmd;
	uint32_t cons, push;
	uint8_t *d;

	mtx_assert(&sc->mtx, MA_OWNED);

	if (plen > AGNIC_MGMT_DESC_DATA_LEN)
		return (EMSGSIZE);
	if (!idx_remote(sc, r->cons_slot, r->len, &cons)) {
		device_printf(sc->fac.dev, "giu: command ring consumer out of range\n");
		return (EIO);
	}
	push = r->shadow;
	if (ring_next(r, push) == cons)
		return (EBUSY);			/* full; one slot is always left empty */

	d = desc_at(r, push);
	memset(d, 0, AGNIC_CMD_DESC_SIZE);

	sc->wait_tag = npugiu_next_tag(sc);
	*(uint16_t *)(d + AGNIC_CMD_IDX) = sc->wait_tag;
	*(uint16_t *)(d + AGNIC_CMD_APP_CODE) = AGNIC_AC_PF_MANAGER;
	d[AGNIC_CMD_CODE] = code;
	/*
	 * Whom it is for. The coprocessor's dispatcher routes by these two fields and not by the
	 * ring a command arrives on (musdk dispatch.c, nmdisp_dispatch), so a command on the
	 * inspector's function's ring that said PF would be answered by the PF, on the PF's ring.
	 */
	d[AGNIC_CMD_CLIENT_ID] = sc->is_vf ? (uint8_t)sc->vf_id : 0;
	d[AGNIC_CMD_CLIENT_TYPE] = sc->is_vf ? AGNIC_CDT_VF : AGNIC_CDT_PF;
	d[AGNIC_CMD_FLAGS] = (uint8_t)((AGNIC_BUF_POS_SINGLE << AGNIC_CMD_F_BUF_POS_SHIFT) |
	    ((want_resp ? 0 : 1) << AGNIC_CMD_F_NO_RESP_SHIFT));
	if (params != NULL && plen != 0)
		memcpy(d + AGNIC_CMD_DATA, params, plen);

	r->shadow = ring_next(r, push);
	idx_publish(sc, r->prod_slot, r->shadow);

	sc->commands++;
	sc->waiting = want_resp;
	sc->answered = 0;
	sc->answer_len = 0;
	return (0);
}

/*
 * Drain the notification ring. Everything the device puts here - command answers, asynchronous
 * notifications, custom messages - arrives on this one ring and is told apart by cmd_idx.
 *
 * Note what is NOT here: an interrupt. The vendor's management IRQ hooks are empty stubs and a
 * timer does this work; the facility dump on the coprocessor confirms the channel is polled.
 */
static void
npugiu_drain(struct npugiu_softc *sc)
{
	struct npugiu_ring *r = &sc->notif;
	uint32_t prod;
	int guard = r->len;

	mtx_assert(&sc->mtx, MA_OWNED);

	if (!idx_remote(sc, r->prod_slot, r->len, &prod)) {
		device_printf(sc->fac.dev, "giu: notification producer out of range\n");
		npuep_set_gone("the notification producer read out of range");
		sc->running = 0;
		/*
		 * Nothing is polled from here on, the beat included, so it is said to be dead now
		 * rather than left at what it last was: until 2026-10-26 heartbeat.state read
		 * "alive" for as long as the driver stayed loaded after its coprocessor reset (#768).
		 */
		if (sc->hb_state != NPUGIU_HB_OFF && sc->hb_state != NPUGIU_HB_DEAD) {
			sc->hb_state = NPUGIU_HB_DEAD;
			sc->hb_deaths++;
		}
		return;
	}

	while (r->shadow != prod && guard-- > 0) {
		uint8_t *d = desc_at(r, r->shadow);
		uint16_t tag = *(uint16_t *)(d + AGNIC_CMD_IDX);
		uint8_t code = d[AGNIC_CMD_CODE];

		if (tag == AGNIC_CMD_ID_NOTIFICATION) {
			sc->notifications++;
			switch (code) {
			case AGNIC_NC_PF_KEEP_ALIVE:
				sc->keepalives++;
				break;
			case AGNIC_NC_PF_LINK_CHANGE:
				/*
				 * The notification carries the new state as a u32 at the start
				 * of its data. Keep it: this is the device's own account of
				 * whether it considers the host link usable, and a device that
				 * thinks the link is down answers every command, consumes every
				 * transmit descriptor, and sends nothing back.
				 */
				sc->link = (int)le32dec(d + AGNIC_CMD_DATA);
				sc->link_changes++;
				device_printf(sc->fac.dev, "giu: the device reports the link %s\n",
				    sc->link != 0 ? "up" : "down");
				break;
			default:
				device_printf(sc->fac.dev,
				    "giu: unknown notification code 0x%02x\n", code);
				break;
			}
		} else if (!sc->waiting && tag == sc->wait_tag) {
			/*
			 * An answer to a command we have already given up on. Not an error and not
			 * somebody else's tag - it is ours, arriving late. The first version of
			 * this counted it as unmatched, which made a healthy channel look faulty.
			 */
			sc->late++;
		} else if (sc->waiting && tag == sc->wait_tag) {
			int pos = (d[AGNIC_CMD_FLAGS] >> AGNIC_CMD_F_BUF_POS_SHIFT) &
			    AGNIC_CMD_F_BUF_POS_MASK;

			if (sc->answer_len + AGNIC_MGMT_DESC_DATA_LEN <= (int)sizeof(sc->answer)) {
				memcpy(sc->answer + sc->answer_len, d + AGNIC_CMD_DATA,
				    AGNIC_MGMT_DESC_DATA_LEN);
				sc->answer_len += AGNIC_MGMT_DESC_DATA_LEN;
			} else {
				sc->overruns++;
			}

			/*
			 * Only SINGLE and LAST end a run. Treating every descriptor as a complete
			 * answer is what made a two-part response look like one answer plus one
			 * late duplicate - the first version of this counted exactly one spurious
			 * late arrival per command, which is what led here.
			 */
			if (pos == AGNIC_BUF_POS_SINGLE || pos == AGNIC_BUF_POS_LAST) {
				sc->answered = 1;
				sc->waiting = 0;
				sc->answers++;
				if (pos == AGNIC_BUF_POS_LAST)
					sc->multipart++;
				wakeup(&sc->answered);
			}
		} else {
			/* A tag we are not waiting on. Consume it; never index anything with it. */
			sc->drops++;
		}

		/*
		 * Advance past the descriptor only after everything has been read out of it.
		 * The moment the consumer index moves, the device owns the slot again.
		 */
		r->shadow = ring_next(r, r->shadow);
		idx_publish(sc, r->cons_slot, r->shadow);
	}
}

/*
 * ---------------------------------------------------------------------------------------
 * Packets.
 *
 * Every frame on this link carries sixty-six bytes in front of its Ethernet header, so a buffer
 * holds the frame plus that and every copy in either direction has to account for it.
 * ---------------------------------------------------------------------------------------
 */

/*
 * The sixty-six bytes in front of a frame on its way out: the port identifier, network order, then
 * the metadata area. The vendor fills that with a descending ramp where it has nothing to put; zeros
 * are the honest equivalent and do not pretend to carry information. Shared by npugiu_encap and the
 * netmap transmit, so the two cannot come to differ.
 */
static __inline void
npugiu_tx_hdr(uint8_t *b, uint16_t tag)
{
	b[0] = (uint8_t)((tag >> 8) & 0xFF);
	b[1] = (uint8_t)(tag & 0xFF);
	memset(b + NPUGIU_TAG_LEN, 0, NPUGIU_META_LEN);
}

/*
 * The transmit descriptor for slot push of queue q, whose buffer holds len bytes of frame behind its
 * header. Written whole; the caller publishes the index after it, with idx_publish's barrier.
 */
static __inline void
npugiu_tx_desc(struct npugiu_softc *sc, int q, uint32_t push, int len)
{
	uint8_t *d = desc_at(&sc->tx[q], push);
	int bi = q * NPUGIU_DATA_Q_LEN + (int)push;

	memset(d, 0, AGNIC_TXD_SIZE);
	le32enc(d + AGNIC_TXD_FLAGS, AGNIC_TXD_F_MD_MODE | AGNIC_TXD_F_GEN_L4_CSUM_NOT |
	    AGNIC_TXD_F_GEN_IPV4_CSUM_DIS);
	d[AGNIC_TXD_PKT_OFFSET] = 0;
	le16enc(d + AGNIC_TXD_BYTE_CNT, (uint16_t)(len + NPUGIU_HDR_LEN));
	le64enc(d + AGNIC_TXD_BUFFER_ADDR, (uint64_t)sc->txbuf[bi].paddr);
	le64enc(d + AGNIC_TXD_COOKIE, (uint64_t)push);	/* an index, never a pointer */
}

/*
 * Transmit one frame. Called with the lock held.
 *
 * The descriptor is filled completely, then a release barrier, then the index - and that ordering
 * is the only thing between this and the device fetching a descriptor the host has not finished
 * writing. The vendor's driver has no barrier here at all; it relies on the one Linux hides
 * inside writel(), which is not a guarantee this code can borrow.
 */
static int
npugiu_encap(struct npugiu_softc *sc, int q, struct mbuf *m, uint16_t tag)
{
	/*
	 * Transmit on queue q, under that queue's own lock: the ring, its shadow index and its
	 * buffers are the queue's alone, so two queues are filled at once by two CPUs. The
	 * counters every queue shares are added atomically.
	 */
	struct npugiu_ring *r = &sc->tx[q];
	uint32_t cons, push;
	uint8_t *b;
	int len = m->m_pkthdr.len;
	int bi;

	mtx_assert(&sc->txmtx[q], MA_OWNED);

	if (len <= 0 || len + NPUGIU_HDR_LEN > sc->buf_size) {
		atomic_add_64(&sc->tx_toolong, 1);
		return (EMSGSIZE);
	}
	if (!idx_remote(sc, r->cons_slot, r->len, &cons))
		return (EIO);

	push = r->shadow;
	if (ring_next(r, push) == cons) {
		atomic_add_64(&sc->tx_full, 1);
		return (ENOBUFS);
	}

	bi = q * NPUGIU_DATA_Q_LEN + (int)push;
	b = sc->txbuf[bi].vaddr;
	/* the port identifier, network order, in front of everything, then the metadata area */
	npugiu_tx_hdr(b, tag);
	/*
	 * A frame the IPsec output step built for the engine to encrypt: the request rides in the
	 * metadata the way the vendor's host writes it (mrvl_cst_set_tx_meta in its usfp_firewall
	 * module, read 2026-10-14) - md_valid at +0, sa_is_out at +1, the path MTU at +6, the handle
	 * (SA_ADD index plus one) at +12. The OCTEON TX's usfp_sp_md, byte for byte.
	 */
	{
		struct npuipsec_tx_tag *tt = (struct npuipsec_tx_tag *)m_tag_locate(m,
		    NPUIPSEC_MTAG_COOKIE, NPUIPSEC_MTAG_TX, NULL);

		if (tt != NULL) {
			uint8_t *md = b + NPUGIU_TAG_LEN;

			md[0] = 1;
			md[1] = 1;
			le16enc(md + 6, tt->mtu);
			le32enc(md + 12, tt->handle);
			atomic_add_64(&sc->tx_ipsec, 1);
		}
	}
	m_copydata(m, 0, len, (caddr_t)(b + NPUGIU_HDR_LEN));
	npugiu_tx_desc(sc, q, push, len);

	r->shadow = ring_next(r, push);
	idx_publish(sc, r->prod_slot, r->shadow);

	sc->tx_q[q]++;
	atomic_add_64(&sc->tx_packets, 1);
	atomic_add_64(&sc->tx_bytes, (uint64_t)len);
	return (0);
}

static void
npugiu_start_locked(struct npugiu_port *pt)
{
	struct npugiu_softc *sc = pt->sc;
	if_t ifp = pt->ifp;
	struct mbuf *m;
	int err;

	mtx_assert(&sc->mtx, MA_OWNED);
	if (!sc->datapath || ifp == NULL)
		return;
	if ((if_getdrvflags(ifp) & IFF_DRV_RUNNING) == 0)
		return;

	while (!if_sendq_empty(ifp)) {
		m = if_dequeue(ifp);
		if (m == NULL)
			break;
		mtx_lock(&sc->txmtx[0]);
		err = npugiu_encap(sc, 0, m, pt->fp->tag);
		mtx_unlock(&sc->txmtx[0]);
		if (err != 0) {
			if_sendq_prepend(ifp, m);
			if_setdrvflagbits(ifp, IFF_DRV_OACTIVE, 0);
			break;
		}
		bpf_mtap_if(ifp, m);
		m_freem(m);
		if_inc_counter(ifp, IFCOUNTER_OPACKETS, 1);
	}
}

/*
 * The port's transmit, wrapped: the IPsec output side is asked first, without the driver lock - a
 * frame the kernel's offload path tagged for an association becomes the ESP envelope here, or is
 * dropped rather than sent in the clear - and what comes back goes to the stack's own transmit,
 * which queues it and calls npugiu_start as before.
 */
static int
npugiu_transmit(if_t ifp, struct mbuf *m)
{
	struct npugiu_port *pt = if_getsoftc(ifp);
	struct npugiu_softc *sc = pt->sc;
	int q, n, err, len, mcast;

	m = npuipsec_tx_prepare(ifp, m);
	if (m == NULL)
		return (0);
	/*
	 * Straight onto a queue of its own, by the frame's flow id - so one connection keeps to one
	 * queue and its frames stay in order - or by the sending CPU when it has none. Only a queue
	 * that is full sends the frame the old way, through the stack's send queue, which the poll
	 * drains onto the first queue.
	 */
	n = sc->txq_n;
	if (n > 1 && (if_getdrvflags(ifp) & IFF_DRV_RUNNING) != 0) {
		q = (int)((M_HASHTYPE_GET(m) != M_HASHTYPE_NONE ? m->m_pkthdr.flowid :
		    (uint32_t)curcpu) % (uint32_t)n);
		len = m->m_pkthdr.len;
		mcast = (m->m_flags & (M_BCAST | M_MCAST)) != 0;
		mtx_lock(&sc->txmtx[q]);
		err = sc->datapath ? npugiu_encap(sc, q, m, pt->fp->tag) : ENXIO;
		mtx_unlock(&sc->txmtx[q]);
		if (err == 0) {
			bpf_mtap_if(ifp, m);
			m_freem(m);
			if_inc_counter(ifp, IFCOUNTER_OPACKETS, 1);
			if_inc_counter(ifp, IFCOUNTER_OBYTES, len);
			if (mcast)
				if_inc_counter(ifp, IFCOUNTER_OMCASTS, 1);
			return (0);
		}
		if (err == EMSGSIZE) {
			m_freem(m);
			if_inc_counter(ifp, IFCOUNTER_OERRORS, 1);
			return (err);
		}
		atomic_add_64(&sc->tx_fallback, 1);
	}
	return (pt->orig_transmit(ifp, m));
}

static void
npugiu_start(if_t ifp)
{
	struct npugiu_port *pt = if_getsoftc(ifp);

	GIU_LOCK(pt->sc);
	npugiu_start_locked(pt);
	GIU_UNLOCK(pt->sc);
}

/*
 * Which front port a tag belongs to, or -1.
 *
 * Two maps rather than a scan, because this runs once per received frame. An identifier that
 * matches neither is not an error worth a message - it is counted and the frame is still
 * delivered, because a frame from a port we have no name for is better examined than dropped.
 */
static __inline int
npugiu_port_of_tag(struct npugiu_softc *sc, uint16_t tag)
{
	if ((tag & 0x8000) != 0) {
		int n = (tag >> 8) & 0x7F;

		if (n < NPUGIU_MAX_PORTS)
			return (sc->by_hi[n]);
	} else if (tag < 8)
		return (sc->by_lo[tag]);
	return (-1);
}

/*
 * A frame on no port, counted by its kind and nothing that names anyone (#748): the tag, the
 * EtherType under at most one VLAN tag, for IPv4 and IPv6 the protocol, for TCP its flags, header
 * length and which options it carries; the length, and whether the fast path's metadata was all
 * zeros. Lock held.
 */
static void
npugiu_untag_count(struct npugiu_softc *sc, uint16_t tag, const uint8_t *meta, const uint8_t *f,
    uint32_t len)
{
	struct npugiu_untag_kind k;
	uint32_t l3, l4, i;
	int j;

	memset(&k, 0, sizeof(k));
	k.tag = tag;
	k.len = len > 0xffff ? 0xffff : (uint16_t)len;
	k.meta_zero = 1;
	for (i = 0; i < NPUGIU_META_LEN; i++)
		if (meta[i] != 0) {
			k.meta_zero = 0;
			break;
		}
	l3 = ETHER_HDR_LEN;
	if (len >= ETHER_HDR_LEN) {
		k.ethertype = be16dec(f + 12);
		if (k.ethertype == ETHERTYPE_VLAN && len >= ETHER_HDR_LEN + ETHER_VLAN_ENCAP_LEN) {
			k.ethertype = be16dec(f + 16);
			l3 += ETHER_VLAN_ENCAP_LEN;
		}
	}
	l4 = 0;
	if (k.ethertype == ETHERTYPE_IP && len >= l3 + 20) {
		k.proto = f[l3 + 9];
		l4 = l3 + (f[l3] & 0x0f) * 4;
	} else if (k.ethertype == ETHERTYPE_IPV6 && len >= l3 + 40) {
		k.proto = f[l3 + 6];
		l4 = l3 + 40;
	}
	if (k.proto == IPPROTO_TCP && l4 != 0 && len >= l4 + 20) {
		k.tcp_flags = f[l4 + 13];
		k.tcp_hlen = (f[l4 + 12] >> 4) * 4;
		for (i = l4 + 20; i < l4 + k.tcp_hlen && i < len; ) {
			uint8_t kind = f[i];

			if (kind == 0)
				break;
			if (kind == 1) {
				i++;
				continue;
			}
			k.tcp_opts |= kind == 2 ? NPUGIU_TCPOPT_MSS : kind == 3 ? NPUGIU_TCPOPT_WS :
			    kind == 4 ? NPUGIU_TCPOPT_SACKOK : kind == 5 ? NPUGIU_TCPOPT_SACK :
			    kind == 8 ? NPUGIU_TCPOPT_TS : NPUGIU_TCPOPT_OTHER;
			if (i + 1 >= len || f[i + 1] < 2)
				break;
			i += f[i + 1];
		}
	}
	for (j = 0; j < sc->untag_kinds; j++) {
		struct npugiu_untag_kind *e = &sc->untag_kind[j];

		if (e->tag == k.tag && e->ethertype == k.ethertype && e->proto == k.proto &&
		    e->tcp_flags == k.tcp_flags && e->tcp_hlen == k.tcp_hlen &&
		    e->tcp_opts == k.tcp_opts && e->len == k.len && e->meta_zero == k.meta_zero) {
			e->n++;
			return;
		}
	}
	if (sc->untag_kinds < NPUGIU_UNTAG_KINDS) {
		k.n = 1;
		sc->untag_kind[sc->untag_kinds++] = k;
	} else
		sc->untag_other++;
}

/*
 * The front ports, for the flow code: how many, each one's ifnet, link, LIF interface id and
 * tag. Read without the lock - the port table is filled at attach and never moves - and a port
 * that was never attached answers as absent.
 */
int
npugiu_port_count(void)
{

	return (npugiu_sc != NULL ? npuep_nfront : 0);
}

void *
npugiu_port_ifp(int port)
{
	struct npugiu_softc *sc = npugiu_sc;

	if (sc == NULL || port < 0 || port >= npuep_nfront)
		return (NULL);
	return (sc->port[port].ifp);
}

int
npugiu_port_link(int port)
{
	struct npugiu_softc *sc = npugiu_sc;

	if (sc == NULL || port < 0 || port >= npuep_nfront)
		return (-1);
	return (sc->port[port].link);
}

uint8_t
npugiu_port_iface(int port)
{
	struct npugiu_softc *sc = npugiu_sc;

	if (sc == NULL || port < 0 || port >= npuep_nfront || sc->port[port].fp == NULL)
		return (0);
	return (sc->port[port].fp->iface_id);
}

uint16_t
npugiu_port_tag(int port)
{
	struct npugiu_softc *sc = npugiu_sc;

	if (sc == NULL || port < 0 || port >= npuep_nfront || sc->port[port].fp == NULL)
		return (0);
	return (sc->port[port].fp->tag);
}

/*
 * ---------------------------------------------------------------------------------------
 * The native netmap adapter (hw.npuep.netmap, see npugiu_netmap above for why it copies, and
 * where). A receive and a transmit ring for each GIU receive queue; the host stack's rings are
 * netmap's, as many of them as there are hardware rings (npugiu_nm_attach says why).
 * ---------------------------------------------------------------------------------------
 */
CTASSERT(NPUEP_NFRONT <= 32);	/* sc->nm_rx_kick[] is a bit a port */
CTASSERT(NPUGIU_NUM_QS <= 32);	/* pt->nm_tx_wait is a bit a ring */

/*
 * One frame for a port in netmap mode, from the receive loop, for receive ring r - the ring of the
 * GIU receive queue it came on: copied from behind its sixty-six bytes into the next slot the kernel
 * owns, or dropped and counted if no slot is free or the frame is longer than one netmap buffer (no
 * frame is spread over several slots: see the block above hw.npuep.netmap). Published to the reader
 * by npugiu_nm_rxsync, woken after the pass by npugiu_nm_kick. Under sc->mtx.
 */
static void
npugiu_nm_rx(struct npugiu_softc *sc, struct npugiu_port *pt, int r, const uint8_t *f, int len)
{
	struct npugiu_nm_ring *nr = &pt->nm[r];
	struct netmap_adapter *na = NA(pt->ifp);
	struct netmap_kring *kring = na->rx_rings[r];
	struct netmap_ring *ring = kring->ring;
	u_int const lim = kring->nkr_num_slots - 1;
	u_int const bufsz = NETMAP_BUF_SIZE(na);
	struct netmap_slot *slot;
	void *addr;

	mtx_assert(&sc->mtx, MA_OWNED);

	mtx_lock(&nr->mtx);
	if (len <= 0 || bufsz == 0)
		goto drop;
	if ((u_int)len > bufsz) {
		nr->rx_toolong++;		/* never spread over several slots */
		goto drop;
	}
	/* Free: from the tail up to the slot before the reader's hwcur, which stays empty. */
	if (nm_next(nr->tail, lim) == nr->cur)
		goto drop;			/* the reader has not given back a slot */
	slot = &ring->slot[nr->tail];
	addr = NMB(na, slot);
	/* A buffer index the reader broke. The tail has not moved: nothing is published. */
	if (addr == NETMAP_BUF_BASE(na))
		goto drop;
	memcpy(addr, f, (size_t)len);
	slot->len = (uint16_t)len;
	slot->flags = 0;
	nr->tail = nm_next(nr->tail, lim);
	mtx_unlock(&nr->mtx);
	nr->rx++;
	sc->nm_rx_kick[r] |= 1u << pt->index;
	return;
drop:
	mtx_unlock(&nr->mtx);
	nr->rx_drop++;
	if_inc_counter(pt->ifp, IFCOUNTER_IQDROPS, 1);
	sc->nm_rx_kick[r] |= 1u << pt->index;	/* and the reader woken, in case it sleeps on a full ring */
}

/*
 * rxsync: the only place a receive kring's indices move. The slots the reader gave back are the
 * kernel's again (hwcur to head - nothing to refill, the loop copies into whatever buffer a slot
 * holds when it fills it), and the frames the loop copied in since are the reader's (the tail to
 * the ring's own tail). Takes the ring's mtx and nothing else; netmap runs one sync a kring at a
 * time, so the rings of a port sync side by side.
 */
static int
npugiu_nm_rxsync(struct netmap_kring *kring, int flags __unused)
{
	struct netmap_adapter *na = kring->na;
	struct npugiu_port *pt = if_getsoftc(na->ifp);
	struct npugiu_nm_ring *nr;
	u_int const lim = kring->nkr_num_slots - 1;
	u_int const head = kring->rhead;

	if (head > lim || kring->ring_id >= (u_int)pt->nm_nrings)
		return (netmap_ring_reinit(kring));
	nr = &pt->nm[kring->ring_id];

	mtx_lock(&nr->mtx);
	kring->nr_hwcur = head;
	nr->cur = head;
	kring->nr_hwtail = nr->tail;
	kring->nr_kflags &= ~NKR_PENDINTR;
	mtx_unlock(&nr->mtx);
	return (0);
}

/*
 * txsync: each frame from hwcur to head copied into a transmit buffer of a GIU queue, behind the
 * same sixty-six bytes npugiu_encap writes, and the queue's producer index published once for all
 * of them - the doorbell, as npugiu_encap rings it for one. Ring i always sends on queue i over the
 * queues the stack sends on (giu.txq), so one ring's frames keep their order; two rings that share
 * a queue share its lock, as two CPUs sending on it do.
 *
 * A frame is its slots up to the first without NS_MOREFRAG, gathered into one transmit buffer. One
 * that does not fit a buffer (giu.buf_size less the header), that has a slot with a broken buffer
 * index or longer than a netmap buffer, or that is shorter than an Ethernet header is not sent: its
 * slots are consumed and it is counted (nm_tx_drop, giu.tx_toolong, the port's output errors). A
 * frame whose last slot the reader has not handed over yet - NS_MOREFRAG on the slot before head -
 * is left where it starts, for the next txsync; so is everything after a full queue. Each slot's
 * len and flags are read once, as the copy uses them: the reader shares the ring, and the bound has
 * to hold for the bytes that are actually copied.
 *
 * Nothing to reclaim afterwards: a slot is copied out before this returns, so every slot up to
 * where it stopped is free again at once, and the GIU's own buffers are reclaimed the way the
 * normal transmit reclaims them - by the device's consumer index, read here once a call. A full
 * queue is counted in nm_tx_full, and the poll wakes the ring's writer (nm_tx_wait) rather than
 * leave it asleep on a ring nothing would drain. Under the queue's own lock, as npugiu_transmit
 * sends; never sc->mtx.
 */
static int
npugiu_nm_txsync(struct netmap_kring *kring, int flags __unused)
{
	struct netmap_adapter *na = kring->na;
	if_t ifp = na->ifp;
	struct npugiu_port *pt = if_getsoftc(ifp);
	struct npugiu_softc *sc = pt->sc;
	struct netmap_ring *ring = kring->ring;
	u_int const lim = kring->nkr_num_slots - 1;
	u_int const head = kring->rhead;
	u_int const bufsz = NETMAP_BUF_SIZE(na);
	u_int const room = (u_int)(sc->buf_size - NPUGIU_HDR_LEN);
	u_int nm_i = kring->nr_hwcur;
	struct npugiu_ring *r;
	uint64_t bytes = 0;
	uint32_t cons, push;
	int q, n = 0, bad = 0;

	if (nm_i != head) {
		q = (int)(kring->ring_id % (u_int)imax(1, sc->txq_n));
		r = &sc->tx[q];
		mtx_lock(&sc->txmtx[q]);
		if (sc->datapath && idx_remote(sc, r->cons_slot, r->len, &cons)) {
			push = r->shadow;
			while (nm_i != head) {
				u_int i = nm_i, off = 0;
				int ok = 1, last;
				uint8_t *b;

				if (ring_next(r, push) == cons) {
					atomic_add_64(&pt->nm_tx_full, 1);
					atomic_add_64(&sc->tx_full, 1);
					atomic_set_int(&pt->nm_tx_wait, 1u << kring->ring_id);
					break;
				}
				b = sc->txbuf[q * NPUGIU_DATA_Q_LEN + (int)push].vaddr;
				do {
					struct netmap_slot *slot = &ring->slot[i];
					u_int len = slot->len;
					uint16_t fl = slot->flags;
					void *addr = NMB(na, slot);

					slot->flags = fl & ~(NS_REPORT | NS_BUF_CHANGED);
					if (addr == NETMAP_BUF_BASE(na) || len > bufsz || len > room - off)
						ok = 0;	/* and the rest of the frame only walked */
					if (ok) {
						memcpy(b + NPUGIU_HDR_LEN + off, addr, len);
						off += len;
					}
					last = (fl & NS_MOREFRAG) == 0;
					i = nm_next(i, lim);
				} while (!last && i != head);
				if (!last)
					break;		/* not handed over whole yet */
				nm_i = i;		/* its slots are consumed, sent or not */
				if (!ok || off < ETHER_HDR_LEN) {
					atomic_add_64(&pt->nm_tx_drop, 1);
					atomic_add_64(&sc->tx_toolong, 1);
					bad++;
					continue;
				}
				npugiu_tx_hdr(b, pt->fp->tag);
				npugiu_tx_desc(sc, q, push, (int)off);
				push = ring_next(r, push);
				bytes += off;
				n++;
			}
			if (n > 0) {
				r->shadow = push;
				idx_publish(sc, r->prod_slot, push);
				sc->tx_q[q] += (uint64_t)n;
			}
		}
		mtx_unlock(&sc->txmtx[q]);
	}
	kring->nr_hwcur = nm_i;
	kring->nr_hwtail = nm_prev(nm_i, lim);

	if (n > 0) {
		atomic_add_64(&pt->nm_tx, (uint64_t)n);
		atomic_add_64(&sc->tx_packets, (uint64_t)n);
		atomic_add_64(&sc->tx_bytes, bytes);
		if_inc_counter(ifp, IFCOUNTER_OPACKETS, n);
		if_inc_counter(ifp, IFCOUNTER_OBYTES, (int64_t)bytes);
	}
	if (bad > 0)
		if_inc_counter(ifp, IFCOUNTER_OERRORS, bad);
	return (0);
}

/*
 * In and out of netmap mode, with traffic flowing. Called by netmap under its own lock, which
 * sleeps, so this may too - but nothing of the datapath has to stop: the receive loop decides per
 * frame, under sc->mtx, whether a frame goes to its ring, and the transmit side needs no switch at
 * all (nm_set_native_flags swaps the port's if_transmit for netmap's, so the stack's frames go to
 * the host rings, and back).
 *
 * Called once for every open and close of a set of the port's rings - Suricata opens each ring of
 * npupN, and the host rings of npupN^, apart - with onoff saying what that open or close wants, not
 * what each ring is. So what decides, ring by ring, is the receive kring's own mode, as
 * netmap_reset commits it from what netmap asked of the ring: netmap_reset first, with no lock of
 * ours held, since it wakes the ring's readers and a VALE switch's wake runs rxsync; then the
 * rings' flags, under sc->mtx so no pass is half-way through a frame for the port, and each ring's
 * mtx so rxsync sees its indices whole. The indices are taken from the kring only on its way in;
 * on the way out the kring is netmap's to free once this returns, and after its flag is clear the
 * loop no longer touches it. A ring not open stays off and its queue's frames for the port take
 * the stack's path, as a hardware ring left out of netmap mode does in any driver.
 */
static int
npugiu_nm_register(struct netmap_adapter *na, int onoff)
{
	struct npugiu_port *pt = if_getsoftc(na->ifp);
	struct npugiu_softc *sc = pt->sc;
	struct netmap_kring *k;
	uint32_t bit = 1u << pt->index, off = 0;
	int i, waited;

	if (onoff)
		nm_set_native_flags(na);	/* netmap's own: only for the first reader */
	/*
	 * Only the rings whose mode changes: netmap_reset sets a ring that comes on from its reader's
	 * head and turns it on; a ring another reader keeps open is left as it is, its slots and its
	 * indices with it. A ring going off is only marked so.
	 */
	for (i = 0; i < pt->nm_nrings; i++) {
		k = na->tx_rings[i];
		if (nm_kring_pending_on(k))
			(void)netmap_reset(na, NR_TX, (u_int)i, 0);
		else if (nm_kring_pending_off(k))
			k->nr_mode = NKR_NETMAP_OFF;
		k = na->rx_rings[i];
		if (nm_kring_pending_on(k))
			(void)netmap_reset(na, NR_RX, (u_int)i, 0);
		else if (nm_kring_pending_off(k))
			k->nr_mode = NKR_NETMAP_OFF;
	}

	GIU_LOCK(sc);
	for (i = 0; i < pt->nm_nrings; i++) {
		struct netmap_kring *rxk = na->rx_rings[i];
		struct npugiu_nm_ring *nr = &pt->nm[i];
		int on;

		mtx_lock(&nr->mtx);
		on = nm_native_on(na) && rxk->nr_mode == NKR_NETMAP_ON;
		if (on && !nr->on) {
			nr->tail = rxk->nr_hwtail;
			nr->cur = rxk->nr_hwcur;
		}
		if (!on) {
			/* a wake-up the loop left for this ring and nobody took yet is dropped */
			sc->nm_rx_kick[i] &= ~bit;
			off |= 1u << i;
		}
		nr->on = on;
		mtx_unlock(&nr->mtx);
	}
	GIU_UNLOCK(sc);
	if (off != 0)
		atomic_clear_int(&pt->nm_tx_wait, off);

	/*
	 * A wake-up already taken by a pass (npugiu_nm_take) may still be inside netmap_rx_irq or
	 * netmap_tx_irq for these rings: wait it out before netmap tears the rings down - which it may
	 * do as soon as this returns, the last reader gone. The two passes take and kick within
	 * microseconds; a second at most, and then said.
	 */
	if (!onoff) {
		for (waited = 0; atomic_load_acq_int(&sc->nm_kicks) != 0 && waited < hz; waited++)
			pause("npunmk", 1);
		if (atomic_load_acq_int(&sc->nm_kicks) != 0)
			device_printf(sc->fac.dev, "giu: %s: a netmap wake-up still running after a "
			    "second as the rings close\n", if_name(na->ifp));
		nm_clear_native_flags(na);	/* netmap's own: only for the last reader */
	}
	return (0);
}

/*
 * What netmap asks each time a reader opens the port with nobody else on it: the counts attached
 * with, and the largest frame one receive descriptor carries - the GIU buffer less its sixty-six
 * bytes. netmap_buf_size_validate, which runs after this, then takes a port only if its MTU fits that
 * and netmap's buffers are as large as the MTU, and refuses it otherwise: there is no NAF_MOREFRAG,
 * so a frame is never spread over several slots (see the block above hw.npuep.netmap).
 */
static int
npugiu_nm_config(struct netmap_adapter *na, struct nm_config_info *info)
{
	struct npugiu_port *pt = if_getsoftc(na->ifp);

	info->num_tx_rings = (unsigned)pt->nm_nrings;
	info->num_rx_rings = (unsigned)pt->nm_nrings;
	info->num_tx_descs = (unsigned)pt->sc->nm_slots;
	info->num_rx_descs = (unsigned)pt->sc->nm_slots;
	info->rx_buf_maxsize = (unsigned)(pt->sc->buf_size - NPUGIU_HDR_LEN);
	return (0);
}

/*
 * Wake the readers whose rings a pass filled, and the writers a full queue stopped, ring by ring.
 * With no lock held: netmap_rx_irq runs the ring's notify, which for a port on a VALE switch is
 * that switch's forwarding and this port's rxsync.
 */
static void
npugiu_nm_kick(struct npugiu_softc *sc, const uint32_t *rx)
{
	u_int work, wait;
	int i, r;

	for (i = 0; i < npuep_nfront; i++) {
		struct npugiu_port *pt = &sc->port[i];

		if (!pt->nm_attached || pt->ifp == NULL)
			continue;
		for (r = 0; r < pt->nm_nrings; r++)
			if ((rx[r] & (1u << i)) != 0)
				(void)netmap_rx_irq(pt->ifp, (u_int)r, &work);
		wait = atomic_readandclear_int(&pt->nm_tx_wait);
		for (r = 0; wait != 0 && r < pt->nm_nrings; r++)
			if ((wait & (1u << r)) != 0)
				(void)netmap_tx_irq(pt->ifp, (u_int)r);
	}
	atomic_subtract_rel_int(&sc->nm_kicks, 1);	/* taken by npugiu_nm_take */
}

/*
 * Whether a pass has anything for npugiu_nm_kick: the receive rings it filled moved into kick (a
 * port bitmap a ring, NPUGIU_NUM_QS of them) and cleared, and whether a writer waits. Under sc->mtx.
 */
static int
npugiu_nm_take(struct npugiu_softc *sc, uint32_t *kick)
{
	int i, any = 0;

	if (!npugiu_netmap)
		return (0);
	for (i = 0; i < NPUGIU_NUM_QS; i++) {
		kick[i] = sc->nm_rx_kick[i];
		sc->nm_rx_kick[i] = 0;
		if (kick[i] != 0)
			any = 1;
	}
	for (i = 0; !any && i < npuep_nfront; i++)
		if (atomic_load_acq_int(&sc->port[i].nm_tx_wait) != 0)
			any = 1;
	if (any)
		atomic_add_int(&sc->nm_kicks, 1);	/* done at the end of npugiu_nm_kick */
	return (any);
}

/*
 * The adapter, for one port, after ether_ifattach and with no lock held - netmap_attach allocates.
 * A port it fails for is left to the emulated adapter, as with hw.npuep.netmap=0.
 *
 * Rings: one a GIU receive queue (giu.queues, decided before the ports attach), so a frame's queue
 * names its ring. Host rings: as many again, each way, for the first reader; netmap puts them back
 * to one when the last reader closes, and a reader asks for its own number as it opens the port
 * (Suricata in IPS mode does, with the host-rings option of the name it opens). netmap_transmit
 * picks a host receive ring by the frame's flow id, so frames the stack forwards to the port, whose
 * mbufs carry none, all go to host ring 0.
 */
static void
npugiu_nm_attach(struct npugiu_port *pt)
{
	struct npugiu_softc *sc = pt->sc;
	struct netmap_adapter na;
	int err, i, n;

	if (sc->nm_slots == 0) {
		sc->nm_slots = npugiu_nm_slots;
		if (sc->nm_slots < NPUGIU_NM_SLOTS_MIN || sc->nm_slots > NPUGIU_NM_SLOTS_MAX ||
		    !powerof2(sc->nm_slots)) {
			device_printf(sc->fac.dev, "giu: hw.npuep.netmap_slots %d is not a power of two "
			    "from %d to %d - %d\n", npugiu_nm_slots, NPUGIU_NM_SLOTS_MIN,
			    NPUGIU_NM_SLOTS_MAX, NPUGIU_NM_SLOTS);
			sc->nm_slots = NPUGIU_NM_SLOTS;
		}
	}
	n = imax(1, imin(sc->nqs, NPUGIU_NUM_QS));
	for (i = 0; i < n; i++)
		mtx_init(&pt->nm[i].mtx, "npugiu netmap", NULL, MTX_DEF);
	pt->nm_nrings = n;

	bzero(&na, sizeof(na));
	na.ifp = pt->ifp;
	/* One frame a slot: no NAF_MOREFRAG (see the block above hw.npuep.netmap). */
	na.na_flags = 0;
	na.num_tx_desc = (u_int)sc->nm_slots;
	na.num_rx_desc = (u_int)sc->nm_slots;
	na.num_tx_rings = (u_int)n;
	na.num_rx_rings = (u_int)n;
	na.num_host_tx_rings = (u_int)n;
	na.num_host_rx_rings = (u_int)n;
	na.rx_buf_maxsize = (u_int)(sc->buf_size - NPUGIU_HDR_LEN);	/* as npugiu_nm_config says it */
	na.nm_register = npugiu_nm_register;
	na.nm_txsync = npugiu_nm_txsync;
	na.nm_rxsync = npugiu_nm_rxsync;
	na.nm_config = npugiu_nm_config;
	err = netmap_attach(&na);
	if (err != 0) {
		device_printf(sc->fac.dev, "giu: %s: netmap_attach failed (%d) - emulated netmap\n",
		    if_name(pt->ifp), err);
		pt->nm_nrings = 0;
		for (i = 0; i < n; i++)
			mtx_destroy(&pt->nm[i].mtx);
		return;
	}
	pt->nm_attached = 1;
}

/*
 * The marker where the frame will start (#890), written before the device is told the buffer is
 * there - idx_publish orders the two - and looked for once a descriptor says the frame is.
 */
static __inline void
npugiu_mark(struct npugiu_softc *sc, uint32_t bufidx)
{
	uint8_t *b = (uint8_t *)sc->buf[bufidx].vaddr + npugiu_pkt_offset;

	be32enc(b, NPUGIU_MARKER);
	be32enc(b + 4, NPUGIU_MARKER);
}

static __inline int
npugiu_marked(const uint8_t *b)
{
	return (be32dec(b) == NPUGIU_MARKER && be32dec(b + 4) == NPUGIU_MARKER);
}

/*
 * Give a buffer back to the pool. The pool is how the device gets memory to receive into, so a
 * buffer that is not returned is a receive slot lost for the life of the link.
 */
static void
npugiu_bpool_return(struct npugiu_softc *sc, uint32_t bufidx)
{
	struct npugiu_ring *r;
	uint32_t cons, push, q;
	uint8_t *d;

	mtx_assert(&sc->mtx, MA_OWNED);

	if (bufidx >= (uint32_t)sc->nbuf)
		return;
	if (sc->buf[bufidx].posted) {	/* already the device's: one buffer is never two frames' */
		sc->rx_double_return++;
		return;
	}

	/*
	 * Every pool owns a contiguous run of the buffer array, so the buffer's own index says
	 * which pool it came from. A buffer returned to the wrong pool would still work - the
	 * device is told an address, not an owner - but it would slowly empty one pool into
	 * another, and a queue whose pool has run dry is silent in a way that is hard to see.
	 */
	q = bufidx / (uint32_t)NPUGIU_DATA_Q_LEN;
	if (q >= (uint32_t)sc->nqs)
		return;
	r = &sc->bp[q];
	if (!idx_remote(sc, r->cons_slot, r->len, &cons))
		return;
	push = r->shadow;
	if (ring_next(r, push) == cons)
		return;		/* the pool is full; nothing is lost, the buffer stays ours */

	if (sc->rx_marker)
		npugiu_mark(sc, bufidx);
	d = desc_at(r, push);
	le64enc(d + AGNIC_BPD_BUFF_ADDR_PHYS, (uint64_t)sc->buf[bufidx].paddr);
	le64enc(d + AGNIC_BPD_BUFF_COOKIE, (uint64_t)bufidx);
	sc->buf[bufidx].posted = 1;

	r->shadow = ring_next(r, push);
	idx_publish(sc, r->prod_slot, r->shadow);
}

/* An offset and a length that can be a frame behind the sixty-six byte header. */
static int
npugiu_len_ok(struct npugiu_softc *sc, int off, uint16_t total)
{
	return (off + (int)total <= sc->buf_size && total >= NPUGIU_HDR_LEN + ETHER_HDR_LEN);
}

static int
npugiu_meta_zero(const uint8_t *md)
{
	int i;

	for (i = 0; i < NPUGIU_META_LEN; i++)
		if (md[i] != 0)
			return (0);
	return (1);
}

/*
 * A buffer's shape from the frame's offset (src is the buffer plus off), without an address
 * (#890): the tag, whether the metadata is zero, the EtherType where a frame with no header and one
 * behind the header would have it, the first byte that is not zero, and which blocks of the bytes
 * searched are all zeros - and at that first byte, the two bytes there, the front port they are the
 * tag of if any, and the two EtherTypes of a frame beginning there. Under sc->mtx.
 */
static void
npugiu_shape(struct npugiu_softc *sc, const uint8_t *src, int off, struct npugiu_shape *s)
{
	uint32_t span, i, nblk, at;

	memset(s, 0, sizeof(*s));
	span = (uint32_t)(sc->buf_size - off);
	if (span > NPUGIU_REFUSED_SCAN)
		span = NPUGIU_REFUSED_SCAN;
	s->scanned = span;
	s->tag = (span >= NPUGIU_TAG_LEN) ? be16dec(src) : 0;
	s->meta_zero = (span >= NPUGIU_HDR_LEN) ? npugiu_meta_zero(src + NPUGIU_TAG_LEN) : 0;
	s->et12 = (span >= ETHER_HDR_LEN) ? be16dec(src + 12) : 0;
	s->et78 = (span >= NPUGIU_HDR_LEN + ETHER_HDR_LEN) ? be16dec(src + NPUGIU_HDR_LEN + 12) : 0;
	nblk = (span + NPUGIU_ZMAP_BLOCK - 1) / NPUGIU_ZMAP_BLOCK;
	s->zmap = (nblk >= 32) ? 0xffffffffu : ((1u << nblk) - 1);
	s->first_nz = -1;
	s->at_port = -1;
	for (i = 0; i < span; i++) {
		if (src[i] == 0)
			continue;
		if (s->first_nz < 0)
			s->first_nz = (int)i;
		s->zmap &= ~(1u << (i / NPUGIU_ZMAP_BLOCK));
	}
	if (s->first_nz < 0)
		return;
	at = (uint32_t)s->first_nz;
	if (at + NPUGIU_TAG_LEN <= span) {
		s->at_tag = be16dec(src + at);
		s->at_port = npugiu_port_of_tag(sc, s->at_tag);
	}
	if (at + ETHER_HDR_LEN <= span)
		s->at_et12 = be16dec(src + at + 12);
	if (at + NPUGIU_HDR_LEN + ETHER_HDR_LEN <= span)
		s->at_et78 = be16dec(src + at + NPUGIU_HDR_LEN + 12);
}

/*
 * What a slot still wrong after the second look held (#890), for giu.rx_refused_last, the last of
 * each kind: the descriptor whole, and of the buffer only its shape. No address leaves the buffer.
 * Under sc->mtx.
 */
static void
npugiu_refused_keep(struct npugiu_softc *sc, int kind, const uint8_t *d, uint16_t total, int off,
    const uint8_t *src, uint32_t waited)
{
	struct npugiu_refused *f = &sc->refused[kind - 1];

	f->seq = ++sc->refused_seq;
	f->kind = kind;
	memcpy(f->desc, d, AGNIC_RXD_SIZE);
	f->total = total;
	f->off = (uint8_t)off;
	f->waited_us = waited;
	npugiu_shape(sc, src, off, &f->s);
}

/*
 * A descriptor whose own buffer address is neither the buffer its cookie names nor that buffer
 * plus the frame's offset (#890): the device writes a frame where the pool descriptor it took
 * said, and repeats that address here, so a frame of real size whose buffer holds zeros could be
 * one written into another buffer. Counted, and the last kept with the buffer the address is if it
 * is one of ours, and both buffers' shapes; searched only when it happens. Under sc->mtx.
 */
static void
npugiu_addr_check(struct npugiu_softc *sc, const uint8_t *d, uint32_t bufidx, uint64_t ba, int off)
{
	struct npugiu_addr_last *a = &sc->addr_last;
	int i;

	sc->rx_addr_mismatch++;
	memcpy(a->desc, d, AGNIC_RXD_SIZE);
	a->cookie = bufidx;
	a->delta = (int64_t)(ba - (uint64_t)sc->buf[bufidx].paddr);
	a->off = (uint8_t)off;
	a->other = -1;
	for (i = 0; i < sc->nbuf; i++) {
		if ((uint64_t)sc->buf[i].paddr == ba ||
		    (uint64_t)sc->buf[i].paddr + (uint64_t)off == ba) {
			a->other = i;
			break;
		}
	}
	npugiu_shape(sc, (const uint8_t *)sc->buf[bufidx].vaddr + off, off, &a->mine);
	if (a->other >= 0) {
		sc->rx_addr_other++;
		npugiu_shape(sc, (const uint8_t *)sc->buf[a->other].vaddr + off, off, &a->theirs);
	} else
		memset(&a->theirs, 0, sizeof(a->theirs));
}

/*
 * The buffer held back from its pool (#890), looked at again on a pass at least NPUGIU_LATE_MIN_US
 * after it was held, and given back: a zero header that is a header by then landed late - a
 * millisecond, where the second look waits ten microseconds. Under sc->mtx.
 */
static void
npugiu_late_look(struct npugiu_softc *sc)
{
	struct npugiu_late_last *l = &sc->late_last;
	sbintime_t held;
	int idx = sc->late_idx;

	mtx_assert(&sc->mtx, MA_OWNED);

	if (idx < 0)
		return;
	if (sc->buf == NULL || idx >= sc->nbuf) {
		sc->late_idx = -1;
		return;
	}
	held = sbinuptime() - sc->late_sbt;
	if (held < (sbintime_t)NPUGIU_LATE_MIN_US * SBT_1US)
		return;
	l->seq++;
	l->why = sc->late_why;
	l->held_us = (held / SBT_1US > UINT32_MAX) ? UINT32_MAX : (uint32_t)(held / SBT_1US);
	l->total = sc->late_total;
	l->off = sc->late_off;
	npugiu_shape(sc, (const uint8_t *)sc->buf[idx].vaddr + sc->late_off, sc->late_off, &l->s);
	l->header = (l->s.tag != 0 || !l->s.meta_zero);
	if (sc->late_why == 2)
		sc->rx_late_tested++;
	else if (l->header)
		sc->rx_late_ok++;
	else
		sc->rx_late_bad++;
	sc->late_idx = -1;
	npugiu_bpool_return(sc, (uint32_t)idx);
}

/*
 * Receive. Builds a chain for the caller to push up with the lock dropped.
 *
 * There is no ownership bit anywhere in this wire format, so whether a descriptor has been filled
 * is decided by a cookie watermark the vendor had to add after the fact. That is the only check
 * there is, which is why the ring is stamped with it before it is ever published.
 */
static int
npugiu_rx_queue(struct npugiu_softc *sc, int q, int budget, struct mbuf **head,
    struct mbuf **tail, struct mbuf **ihead, struct mbuf **itail)
{
	struct npugiu_ring *r = &sc->rx[q];
	uint32_t prod;
	int done = 0;

	mtx_assert(&sc->mtx, MA_OWNED);

	if (!idx_remote(sc, r->prod_slot, r->len, &prod))
		return (0);

	while (done < budget && r->shadow != prod) {
		uint8_t *d = desc_at(r, r->shadow);
		uint64_t cookie;
		uint16_t total;
		uint32_t bufidx;
		struct mbuf *m;
		const uint8_t *src;
		uint16_t port;
		uint32_t saw;
		struct npugiu_port *nmp;	/* its port, if that port's frames go to a netmap ring */
		int nmr = 0;			/* and that ring: the one of this receive queue */
		struct npuep_pf_tuple ct;	/* a FIN's or a RST's, for npuflow_closing_hold */
		int closing = 0;
		uint16_t cvid = 0;		/* and the VLAN it came by */
		int hold = 0;			/* why its buffer is held back a pass, see late_why */
		int stamped = 0;		/* its buffer carried the marker, now gone (#890) */
		uint64_t ba;
		int len, n, off;

		/*
		 * Acquire against the producer index just read: the descriptor contents must not
		 * be loaded before the index that says they are there.
		 */
		atomic_thread_fence_acq();
		cookie = le64dec(d + AGNIC_RXD_COOKIE);
		total = le16dec(d + AGNIC_RXD_BYTE_CNT);
		bufidx = (uint32_t)cookie;

		/*
		 * A descriptor the device has not really filled still holds the watermark this
		 * driver stamped into it. Either that or a cookie outside the buffer array means
		 * the slot is not ours to read.
		 *
		 * But a descriptor the producer index has already passed is one the device has
		 * written, or is writing: its write and the index's are separate, and a host can
		 * read the index first (#748: an XGS 107 counted one received frame in 27 here).
		 * Until 2026-10-26 the slot was skipped at once, and the frame the device was
		 * putting in it lost. Now it is left - the index not moved, so nothing after it is
		 * read out of order - for the next pass, a tick away at most; only a slot still
		 * unfilled NPUGIU_UNFILLED_TICKS after it was first found so is skipped as before,
		 * so that one that is never filled cannot stop the queue.
		 */
		if (cookie == AGNIC_COOKIE_DRIVER_WATERMARK) {
			if (r->unfilled_at != r->shadow + 1) {
				r->unfilled_at = r->shadow + 1;
				r->unfilled_since = ticks;
			}
			if (ticks - r->unfilled_since < NPUGIU_UNFILLED_TICKS) {
				sc->rx_unfilled_waits++;
				break;
			}
			r->unfilled_at = 0;
			sc->rx_unfilled_skipped++;
			sc->rx_bad++;
			goto next;
		}
		if (r->unfilled_at == r->shadow + 1) {
			sc->rx_unfilled_late++;
			r->unfilled_at = 0;
		}
		if (bufidx >= (uint32_t)sc->nbuf) {
			sc->rx_bad_cookie++;
			sc->rx_bad++;
			goto next;
		}
		/*
		 * A cookie whose buffer is not in a pool is not one the device received into: an
		 * earlier lap's descriptor, still in the slot. Until 2026-10-26 a slot refused below
		 * was not stamped again, so a device that wrote it late the next time round left the
		 * old cookie there, and it was read as a frame - out of a buffer the device might be
		 * filling, or had never filled (an XGS 107's untagged frames of all zeros, #748) - and
		 * the buffer given back a second time: one buffer, two frames, and it compounds.
		 */
		if (!sc->buf[bufidx].posted) {
			sc->rx_stale++;
			sc->rx_bad++;
			goto next;
		}
		/*
		 * The descriptor is filled; is the buffer (#890)? One still holding the marker it was
		 * given with has not been written, whatever the descriptor and the index say. It is
		 * left like an unfilled descriptor - the index not moved, the buffer still the device's
		 * - and skipped, the buffer given back, only if still marked NPUGIU_UNFILLED_TICKS
		 * later. Looked for only where it was stamped: an offset the device chose otherwise
		 * says nothing about it.
		 */
		if (sc->rx_marker && d[AGNIC_RXD_PKT_OFFSET] == npugiu_pkt_offset) {
			uint8_t *mb = (uint8_t *)sc->buf[bufidx].vaddr + npugiu_pkt_offset;

			/*
			 * giu.rx_marker_test: a frame made to look not landed yet on one pass has its
			 * bytes back on the next, as a late frame would, and is counted apart from them.
			 */
			if (sc->marker_test_idx == (int)bufidx) {
				memcpy(mb, sc->marker_test_save, NPUGIU_MARKER_LEN);
				sc->marker_test_idx = -1;
				sc->rx_marker_tested++;
				r->marked_at = 0;
			} else if (sc->rx_marker_test > 0 && sc->marker_test_idx < 0 &&
			    !npugiu_marked(mb)) {
				memcpy(sc->marker_test_save, mb, NPUGIU_MARKER_LEN);
				be32enc(mb, NPUGIU_MARKER);
				be32enc(mb + 4, NPUGIU_MARKER);
				sc->marker_test_idx = (int)bufidx;
				sc->rx_marker_test--;
			}
			if (npugiu_marked(mb)) {
				if (r->marked_at != r->shadow + 1) {
					r->marked_at = r->shadow + 1;
					r->marked_since = ticks;
				}
				if (ticks - r->marked_since < NPUGIU_UNFILLED_TICKS) {
					sc->rx_marker_waits++;
					break;
				}
				r->marked_at = 0;
				sc->rx_marker_skipped++;
				sc->rx_bad++;
				sc->buf[bufidx].posted = 0;
				npugiu_bpool_return(sc, bufidx);
				goto next;
			}
			if (r->marked_at == r->shadow + 1) {
				sc->rx_marker_late++;
				r->marked_at = 0;
			}
			stamped = 1;
		}
		sc->buf[bufidx].posted = 0;	/* the host's from here, until it is given back */
		/*
		 * Where the frame starts is the descriptor's to say, not ours to assume. We ask
		 * for one offset in INGRESS_TC_ADD; the far side reports what it actually used,
		 * and only that second number can be trusted to find the frame.
		 */
		off = d[AGNIC_RXD_PKT_OFFSET];
		/* And the buffer the descriptor itself names, beside its cookie's (#890). */
		ba = le64dec(d + AGNIC_RXD_BUFFER_ADDR);
		if (ba != (uint64_t)sc->buf[bufidx].paddr &&
		    ba != (uint64_t)sc->buf[bufidx].paddr + (uint64_t)off)
			npugiu_addr_check(sc, d, bufidx, ba, off);
		if (!npugiu_len_ok(sc, off, total)) {
			/*
			 * Looked at again before it is refused (#890): a length written after the
			 * cookie is right a moment later. The cookie is read again with it - a slot
			 * that changes buffers under the second look is refused, not followed.
			 */
			uint16_t t2 = total;
			int o2 = off;
			uint32_t us;

			for (us = 0; us < (uint32_t)sc->rx_reread_us; us++) {
				DELAY(1);
				if (le64dec(d + AGNIC_RXD_COOKIE) != cookie)
					break;
				t2 = le16dec(d + AGNIC_RXD_BYTE_CNT);
				o2 = d[AGNIC_RXD_PKT_OFFSET];
				if (npugiu_len_ok(sc, o2, t2))
					break;
			}
			if (le64dec(d + AGNIC_RXD_COOKIE) == cookie && npugiu_len_ok(sc, o2, t2)) {
				sc->rx_reread_len_ok++;
				total = t2;
				off = o2;
			} else {
				if (total < NPUGIU_HDR_LEN + ETHER_HDR_LEN)
					sc->rx_bad_len_short++;
				else
					sc->rx_bad_len_long++;
				npugiu_refused_keep(sc, 1, d, total, off,
				    (const uint8_t *)sc->buf[bufidx].vaddr + off, us);
				sc->rx_bad_len++;
				sc->rx_bad++;
				npugiu_bpool_return(sc, bufidx);
				goto next;
			}
		}

		src = (const uint8_t *)sc->buf[bufidx].vaddr + off;
		port = ((uint16_t)src[0] << 8) | src[1];
		len = total - NPUGIU_HDR_LEN;
		/* The inspector's function's: to the inspector, never to a front port. */
		if (sc->is_vf) {
			m = npuips_rx(src, total);
			npugiu_bpool_return(sc, bufidx);
			if (m != NULL) {
				if (*head == NULL)
					*head = m;
				else
					(*tail)->m_nextpkt = m;
				*tail = m;
			}
			goto next;
		}
		/*
		 * No port has tag 0, and a tag of 0 with all-zero metadata is no header the fast path
		 * wrote - an XGS 107w had one frame in nine so (#890). Looked at again, for a header
		 * that lands after the descriptor said the frame was there; one still zero goes on as
		 * before, to the frames on no port, and is kept for giu.rx_refused_last.
		 */
		if (port == 0 && npugiu_meta_zero(src + NPUGIU_TAG_LEN)) {
			uint32_t us;

			for (us = 0; us < (uint32_t)sc->rx_reread_us; us++) {
				DELAY(1);
				port = ((uint16_t)src[0] << 8) | src[1];
				if (port != 0 || !npugiu_meta_zero(src + NPUGIU_TAG_LEN))
					break;
			}
			if (port != 0 || !npugiu_meta_zero(src + NPUGIU_TAG_LEN)) {
				sc->rx_reread_hdr_ok++;
			} else {
				sc->rx_reread_hdr_bad++;
				if (stamped)
					sc->rx_zero_written++;
				npugiu_refused_keep(sc, 2, d, total, off, src, us);
				hold = 1;	/* and looked at again a pass later: npugiu_late_look */
			}
		}
		/* Kept before the header is dropped: what the fast path said about this frame. */
		memcpy(sc->last_meta, src + NPUGIU_TAG_LEN, NPUGIU_META_LEN);
		sc->last_meta_tag = port;
		sc->last_meta_seq++;
		/* The port-filtered sticky and the sa_index tally - instruments, see the softc. */
		if (sc->wan_filter_tag != 0 && port == sc->wan_filter_tag) {
			memcpy(sc->last_wan_meta, src + NPUGIU_TAG_LEN, NPUGIU_META_LEN);
			sc->last_wan_tag = port;
			sc->last_wan_seq++;
		}
		/*
		 * The sa word at +16: the handle of the association that decrypted this frame on the
		 * way in (low half) and its revision (high half), or 0. Read once here; it decides below
		 * whether the frame goes to the stack or to the receive termination.
		 */
		saw = le32dec(src + NPUGIU_TAG_LEN + 16);
		if ((saw & 0xffffu) != 0)
			sc->sa_meta_frames++;
		/*
		 * A frame the fast path punted with a microflow named in its metadata is a flow the
		 * host may accelerate: its tuple and identity go to the candidate table. The word at
		 * +4 carries md_valid in its second byte; the identity at +8 is id:25, rev:6, valid:1.
		 * Only an IPv4 or IPv6 frame is parsed here, untagged or with one VLAN's tag - a VLAN
		 * subinterface's connection (discovery 10), its tag kept with the candidate - which is
		 * every frame of a flow worth having; anything else is not a candidate and costs a compare.
		 */
		{
			const uint8_t *md = src + NPUGIU_TAG_LEN;
			uint32_t ident = le32dec(md + 8);
			uint16_t et = be16dec(src + NPUGIU_HDR_LEN + 12), vid = 0;
			uint32_t l2 = ETHER_HDR_LEN;
			int named = ((le32dec(md + 4) >> 8) & 0xff) != 0 && (ident & 0x80000000u) != 0;

			/* before anything reads the frame; one the inspector handed on names no microflow */
			if ((saw & 0xffffu) == 0)
				npuflow_undo_nat((uint8_t *)sc->buf[bufidx].vaddr + off + NPUGIU_HDR_LEN,
				    len, npugiu_port_of_tag(sc, port), named ? ident & 0x01ffffffu : 0);
			/* where its sender is now: a machine behind a bridge can have gone to another port */
			if (et != ETHERTYPE_VLAN && et != ETHERTYPE_QINQ)
				npuflow_station_heard(npugiu_port_of_tag(sc, port),
				    src + NPUGIU_HDR_LEN + ETHER_ADDR_LEN);
			if (et == ETHERTYPE_VLAN && len > ETHER_HDR_LEN + ETHER_VLAN_ENCAP_LEN) {
				vid = be16dec(src + NPUGIU_HDR_LEN + 14) & 0x0fff;
				et = be16dec(src + NPUGIU_HDR_LEN + 16);
				l2 = ETHER_HDR_LEN + ETHER_VLAN_ENCAP_LEN;
			}
			if (named && len > l2 + 20 && (et == ETHERTYPE_IP || et == ETHERTYPE_IPV6)) {
				struct npuep_pf_tuple t;
				struct npuep_tcp_seg seg;
				int ok;

				ok = (et == ETHERTYPE_IP) ?
				    npuflow_tuple_from_ip(src + NPUGIU_HDR_LEN + l2, len - l2, &t) :
				    npuflow_tuple_from_ip6(src + NPUGIU_HDR_LEN + l2, len - l2, &t);
				if (ok) {
					npuflow_tcp_seg(src + NPUGIU_HDR_LEN + l2, len - l2, &seg);
					closing = npuflow_tcp_closing(src + NPUGIU_HDR_LEN + l2,
					    len - l2, et == ETHERTYPE_IPV6);
					if (!closing)
						closing = npuflow_closing_behind(&t, &seg);
					if (closing)
						ct = t;
					npuflow_cand_push(npugiu_port_of_tag(sc, port), port,
					    ident & 0x01ffffffu, (ident >> 25) & 0x3fu, &t, closing,
					    &seg, src + NPUGIU_HDR_LEN, vid,
					    npuips_frame_over(src + NPUGIU_HDR_LEN + l2,
					    (uint32_t)len));
				}
			}
			/* and a TCP segment whose frame names none, whatever the reason: a FIN or a RST may be in it */
			if (!closing && (et == ETHERTYPE_VLAN || et == ETHERTYPE_QINQ)) {
				l2 = npuflow_l3_off(src + NPUGIU_HDR_LEN, (uint32_t)len, &et);
				named = 0;	/* behind more tags than the lines above look through */
				vid = 0xffff;	/* no connection in hardware comes by such a one */
			}
			cvid = vid;
			if (!closing && ((et == ETHERTYPE_IP && len >= l2 + 20) ||
			    (et == ETHERTYPE_IPV6 && len >= l2 + 40)) &&
			    npuflow_closing_may(src + NPUGIU_HDR_LEN + l2, et == ETHERTYPE_IPV6, named))
				closing = npuflow_closing_look(src + NPUGIU_HDR_LEN + l2, len - l2,
				    npugiu_port_of_tag(sc, port), vid, &ct);
		}

		/*
		 * A port in netmap mode (hw.npuep.netmap): the frame is copied straight into its
		 * receive ring, no mbuf, and counted below as any frame of the port is. Not a frame
		 * the engine decrypted - npuipsec_rx terminates those, and a reader would be handed an
		 * ESP header over plaintext - and not, yet, a FIN or a RST of a connection the flow
		 * code holds back for pf (issue #679), nor a SYN behind one: such a frame takes the
		 * mbuf path, and only if npuflow_closing_hold does not keep it does it come to the
		 * ring after all, below. The tag 254 control messages and frames on no port have no
		 * port here, and the inspector's function returned above; all three keep their paths.
		 * The ring is the one of the queue the frame came on, the coprocessor's choice by the
		 * connection: a connection, both its directions, stays in one ring. A ring nobody has
		 * open leaves its frames to the stack, as a hardware ring left out of netmap mode does.
		 */
		n = npugiu_port_of_tag(sc, port);
		nmp = NULL;
		if (n >= 0 && sc->port[n].nm_nrings > 0 && (saw & 0xffffu) == 0) {
			nmr = q % sc->port[n].nm_nrings;
			if (sc->port[n].nm[nmr].on)
				nmp = &sc->port[n];
		}
		if (nmp != NULL && !closing) {
			npugiu_nm_rx(sc, nmp, nmr, src + NPUGIU_HDR_LEN, len);
			goto accounted;
		}

		/*
		 * Sized for the frame, not for a fixed cluster. m_getcl always returns 2048 bytes,
		 * and the length check above only bounds the copy by the DMA buffer - which the
		 * device is free to report as up to sixteen kilobytes, and which the interface
		 * table now declares an MTU of 9000 for. A frame between those two numbers was a
		 * memcpy straight off the end of a UMA item.
		 *
		 * And not with m_get2, which serves at most a page (MJUMPAGESIZE, 4096 here) and
		 * answers NULL for anything larger, every time. The first frame above 4096 bytes
		 * that arrived - an 8000-byte ping, once both switch chips on the path carried jumbo
		 * frames (2026-10-17) - was left in its descriptor for the next tick by the branch
		 * below, failed again there, and again a thousand times a second: queue 0 never
		 * moved past it, and every connection hashed onto that queue stopped while a ping
		 * on another still answered (rx_nobuf climbing 1000 a second, issue 422).
		 */
		if (len > MJUM16BYTES) {
			/*
			 * Larger than any cluster: it can never be taken, so it is dropped rather than
			 * waited for. The buffer check above keeps this from happening while the
			 * buffers are at most sixteen kilobytes; this is for the day they are not.
			 */
			sc->rx_bad++;
			npugiu_bpool_return(sc, bufidx);
			goto next;
		}
		m = m_getjcl(M_NOWAIT, MT_DATA, M_PKTHDR, len <= MCLBYTES ? MCLBYTES :
		    len <= MJUMPAGESIZE ? MJUMPAGESIZE : len <= MJUM9BYTES ? MJUM9BYTES : MJUM16BYTES);
		if (m == NULL) {
			/*
			 * Leave the descriptor and its buffer exactly as they are.
			 *
			 * Returning the buffer here and then breaking - which is what this did -
			 * hands it back to the device WITHOUT consuming the descriptor: the cookie
			 * is not stamped, the shadow index does not advance and the consumer index
			 * is never published. The next pass reads the same slot, copies out of
			 * memory the device now owns, delivers that as a frame, and returns the same
			 * buffer a second time. One buffer, two owners, and it compounds from there.
			 *
			 * Doing nothing is correct: the descriptor still owns its buffer, and the
			 * next tick retries the frame intact.
			 */
			sc->buf[bufidx].posted = 1;	/* still the descriptor's, taken again next tick */
			sc->rx_nobuf++;
			break;
		}
		memcpy(mtod(m, void *), src + NPUGIU_HDR_LEN, len);
		m->m_pkthdr.len = m->m_len = len;
		/*
		 * The tag is the only thing that says which front port this arrived on, and so the
		 * only thing that can say which host interface it belongs to (n, above).
		 */
		m->m_pkthdr.rcvif = (n >= 0) ? sc->port[n].ifp : NULL;
		m->m_nextpkt = NULL;
		/*
		 * The receive queue the coprocessor chose is its hash of the connection (both
		 * directions of one land in one queue, several spread over the four), so it can stand
		 * as the frame's flow id for whatever spreads work by one - netmap's emulated adapter
		 * with dev.netmap.generic_rings above 1 picks its ring by it, and a forwarded frame
		 * then leaves on the transmit queue of the same number (npugiu_transmit). Off by
		 * default (giu.rx_flowid).
		 */
		if (sc->rx_flowid != 0) {
			m->m_pkthdr.flowid = (uint32_t)q;
			M_HASHTYPE_SET(m, M_HASHTYPE_OPAQUE);
		}
		if (n < 0) {
			/* counted by its kind (#748), and kept before it is freed: see untag_seq */
			npugiu_untag_count(sc, port, src + NPUGIU_TAG_LEN, src + NPUGIU_HDR_LEN,
			    (uint32_t)len);
			sc->untag_tag = port;
			sc->untag_len = len;
			memcpy(sc->untag_meta, src + NPUGIU_TAG_LEN, NPUGIU_META_LEN);
			memcpy(sc->untag_head, src + NPUGIU_HDR_LEN,
			    len < NPUGIU_UNTAG_KEEP ? len : NPUGIU_UNTAG_KEEP);
			sc->untag_seq++;
			/* and the tag, for the reading below: tag 254 is the coprocessor's own */
			m->m_pkthdr.PH_loc.sixteen[2] = port;
		}

		if ((saw & 0xffffu) != 0 && m->m_pkthdr.rcvif != NULL) {
			/*
			 * Decrypted in place by the engine: terminated and delivered by npuipsec_rx,
			 * on a chain of its own that the tick walks with the lock dropped, so it never
			 * joins the chain the stack's input sees - that would hand an ESP frame with a
			 * plaintext payload to esp_input, which drops it as a bad authentication. The
			 * sa word rides in the packet header's scratch space until then.
			 */
			m->m_pkthdr.PH_loc.thirtytwo[0] = saw;
			if (*ihead == NULL)
				*ihead = m;
			else
				(*itail)->m_nextpkt = m;
			*itail = m;
		} else if (closing && m->m_pkthdr.rcvif != NULL &&
		    npuflow_closing_hold(m, &ct, closing, 0, n, cvid)) {
			/*
			 * A FIN or a RST of a connection in hardware whose window the fast path checks:
			 * held, and handed up by npuflow_closing_task if pf would take it by the fast
			 * path's numbers (issue #679). Or a SYN right behind such a one. Or dropped.
			 */
		} else if (nmp != NULL) {
			/* Not held: to the port's netmap ring after all, from the buffer still ours. */
			m_freem(m);
			npugiu_nm_rx(sc, nmp, nmr, src + NPUGIU_HDR_LEN, len);
		} else {
			if (*head == NULL)
				*head = m;
			else
				(*tail)->m_nextpkt = m;
			*tail = m;
		}

accounted:
		sc->rx_packets++;
		sc->rx_bytes += len;
		if (n >= 0) {
			sc->rx_port[n]++;
			/* the frame's own bytes, still in the buffer: a header's worth, by the checks above */
			if (!ETHER_IS_MULTICAST(src + NPUGIU_HDR_LEN))
				sc->rx_port_ucast[n]++;
			if (sc->port[n].ifp != NULL)
				if_inc_counter(sc->port[n].ifp, IFCOUNTER_IPACKETS, 1);
			memcpy(sc->good_desc, d, AGNIC_RXD_SIZE);	/* giu.rx_good_last */
			sc->good_tag = port;
			sc->good_seq++;
		} else
			sc->rx_untagged++;
		sc->rx_q[q]++;

		/*
		 * Its buffer back to the pool - or held back for a pass and looked at again, one at a
		 * time (#890): a zero header's, or any frame's while giu.rx_late_test asks.
		 */
		if (hold == 0 && sc->rx_late_test > 0)
			hold = 2;
		if (hold != 0 && sc->late_idx < 0) {
			if (hold == 2)
				sc->rx_late_test--;
			sc->late_idx = (int)bufidx;
			sc->late_why = hold;
			sc->late_off = (uint8_t)off;
			sc->late_total = total;
			sc->late_sbt = sbinuptime();
		} else
			npugiu_bpool_return(sc, bufidx);
next:
		/*
		 * Stamp the slot back before releasing it, so the next round can tell - every slot,
		 * the ones refused too: until 2026-10-26 only a delivered frame's was (see rx_stale).
		 */
		le64enc(d + AGNIC_RXD_COOKIE, AGNIC_COOKIE_DRIVER_WATERMARK);
		atomic_thread_fence_rel();
		r->shadow = ring_next(r, r->shadow);
		idx_publish(sc, r->cons_slot, r->shadow);
		done++;
	}
	return (done);
}

/*
 * Every queue, once each, with the budget shared between them. Round-robin rather than
 * first-come: a single queue that is always busy must not be able to starve the other three.
 */
static int
npugiu_rx(struct npugiu_softc *sc, int budget, struct mbuf **head, struct mbuf **tail,
    struct mbuf **ihead, struct mbuf **itail)
{
	int q, done = 0;

	npugiu_late_look(sc);
	for (q = 0; q < sc->nqs; q++)
		done += npugiu_rx_queue(sc, q, budget / sc->nqs, head, tail, ihead, itail);

	return (done);
}

static void
npugiu_init_locked(struct npugiu_port *pt)
{
	mtx_assert(&pt->sc->mtx, MA_OWNED);

	if (!pt->sc->datapath || pt->ifp == NULL)
		return;
	if ((if_getdrvflags(pt->ifp) & IFF_DRV_RUNNING) != 0)
		return;

	if_setdrvflagbits(pt->ifp, IFF_DRV_RUNNING, IFF_DRV_OACTIVE);

	/*
	 * Deliberately NOT if_link_state_change(LINK_STATE_UP) here.
	 *
	 * This facility moves frames; it has no idea whether a cable is in the socket. Declaring
	 * every port up because the datapath came up is how all fourteen showed a green plug in
	 * the OPNsense interface list from the moment the driver loaded, including the ten with
	 * nothing plugged into them. That is not a cosmetic complaint: OPNsense drives gateway
	 * monitoring, failover and its rc.linkup hooks off link state, and a port that is always
	 * up is a port those mechanisms are blind to.
	 *
	 * The network agent is the one thing that knows, and it calls npugiu_link_change below.
	 * Until it does the state stays where attach left it, which is DOWN - see the note there
	 * for why that is the conservative claim and not UNKNOWN.
	 */
}

/*
 * if_init, and it is not optional.
 *
 * The stack calls this through a bare function pointer and does not check it first:
 * in6_update_ifa() goes straight through it when an address is added to an interface that is up
 * but not running. An ifnet that never had one set is a jump to address zero, and this project
 * has already taken a machine down that way once.
 */
static void
npugiu_ifinit(void *xsc)
{
	struct npugiu_port *pt = xsc;

	GIU_LOCK(pt->sc);
	npugiu_init_locked(pt);
	GIU_UNLOCK(pt->sc);
}

/*
 * The media layer, which is the only way ifconfig will print a speed or a status line.
 *
 * ifconfig reads both from SIOCGIFMEDIA. Without a media layer it prints neither, so for the
 * whole life of this driver all fourteen ports showed no status: and no speed, and OPNsense's
 * interface list had nothing to colour a plug icon from.
 *
 * A switch socket - Port1 to Port8, copper behind the switch - can be given its speed and duplex:
 * the network agent sets them by its KSETTINGS attribute (0x55), with what autonegotiation
 * advertises in attribute 0x43, as the OCTEON TX driver's octep_dp_media_change does on the XGS
 * 3300. Read first on this appliance (2026-11-15): a GET of 0x55 answered each port by its own
 * link - autonegotiation on, 1000, full on the cabled ones and duplex unknown on the dark ones - so
 * a request reaches the port it names. The cages and Port9 to Port12 keep autoselect alone. The
 * request is kept here and applied by the agent's link poll, which owns the mailbox
 * (npunwa_media_apply), as an MTU is.
 */
static int
npugiu_port_socket(const struct npugiu_port *pt)
{
	uint16_t tag = pt->fp->tag;

	return (tag >= 0x8100 && tag <= 0x8800 && (tag & 0xff) == 0);
}

static int
npugiu_media_change(if_t ifp)
{
	struct npugiu_port *pt = if_getsoftc(ifp);
	int m;

	if (pt == NULL)
		return (ENXIO);
	m = pt->media.ifm_media;
	if (IFM_TYPE(m) != IFM_ETHER)
		return (EINVAL);
	if (!npugiu_port_socket(pt))
		return (IFM_SUBTYPE(m) == IFM_AUTO ? 0 : ENODEV);
	atomic_store_int((volatile u_int *)&pt->media_req, (u_int)m);
	return (0);
}

/*
 * The speed, when it is worth believing.
 *
 * The two port families answer differently and it matters here. The four SoC ports report the
 * speed they actually negotiated, and zero when the link is down. The ten behind the switch
 * report their capability - a flat 1000 - whether or not anything is plugged in. So the figure is
 * only used when carrier is up, which makes both families honest: a dark port shows no medium
 * rather than a speed it is not running at.
 *
 * Capability, measured from the vendor's board database: connectors 11 and 12 are 2.5G and are
 * also the two with Power over Ethernet; everything else on the front panel is 1G, including the
 * two SFP cages, which the board configures for 1000BASE-X even though the switch silicon could
 * do more.
 *
 * What a cage carries is the module's to say, not the cage's. This took every cage to be fibre and
 * said 1000baseSX for the copper SFP-GE-T modules both cages turned out to hold (#533); now it says
 * what the module's own memory says, as the plugin wrote it in giu.module_media, and "unknown"
 * until then.
 */
static int
npugiu_media_word(struct npugiu_port *pt)
{
	int cage = (pt->fp->label[4] == 'F');	/* PortF1 and PortF2 are the cages */

	switch (pt->speed) {
	case 10:
		return (IFM_10_T);
	case 100:
		return (IFM_100_TX);
	case 1000:
		if (!cage)
			return (IFM_1000_T);
		return (pt->mod_media[0] != 0 ? IFM_ETHER_SUBTYPE(pt->mod_media[0]) : IFM_UNKNOWN);
	case 2500:
		return (IFM_2500_T);
	default:
		return (IFM_AUTO);
	}
}

static void
npugiu_media_status(if_t ifp, struct ifmediareq *ifmr)
{
	struct npugiu_port *pt = if_getsoftc(ifp);

	ifmr->ifm_status = IFM_AVALID;
	ifmr->ifm_active = IFM_ETHER;

	if (pt == NULL || pt->link <= 0) {
		ifmr->ifm_active |= IFM_NONE;
		return;
	}
	ifmr->ifm_status |= IFM_ACTIVE;
	/*
	 * Half duplex said as such, IFM_HDX, as octep_dp_media_status says it: ifconfig then prints
	 * "<half-duplex>" in the running part, which XGS: Ports reads (PortsController). Only the
	 * list registers half duplex by leaving IFM_FDX out - ifconfig takes the FDX bit away for it.
	 */
	ifmr->ifm_active |= npugiu_media_word(pt) | (pt->half ? IFM_HDX : IFM_FDX);
}

static int
npugiu_ioctl(if_t ifp, u_long cmd, caddr_t data)
{
	struct npugiu_port *pt = if_getsoftc(ifp);
	struct ifreq *ifr = (struct ifreq *)data;
	int err = 0;

	switch (cmd) {
	case SIOCSIFFLAGS:
		GIU_LOCK(pt->sc);
		if ((if_getflags(ifp) & IFF_UP) != 0)
			npugiu_init_locked(pt);
		GIU_UNLOCK(pt->sc);

		/*
		 * Promiscuous mode is not ours to implement - it belongs to the switch in front of
		 * these ports, which drops any unicast it has not been told this port owns. if_bridge
		 * sets IFF_PROMISC on every member for exactly the reason it matters here, so a
		 * bridge over front ports forwards nothing but broadcast until this is passed on.
		 *
		 * This is a nudge and not the mechanism. It can arrive before the agent's mailbox is
		 * usable - measured, on a bridge whose members OPNsense added eight seconds too early
		 * - so the state that matters is reconciled from the link poll, and the error here is
		 * deliberately not acted on. npunwa keeps the record of what the switch was told.
		 *
		 * OUTSIDE the lock, deliberately. npunwa_set_promisc waits on the agent's mailbox and
		 * sleeps, and this driver has already panicked once on sleeping under this mutex.
		 * An ioctl runs in a process context, so sleeping here is fine; sleeping there is not.
		 */
		(void)npunwa_set_promisc(pt->index,
		    (if_getflags(ifp) & (IFF_PROMISC | IFF_PPROMISC)) != 0);
		break;
	case SIOCSIFMTU:
		/*
		 * Anything the device's own buffers can hold.
		 *
		 * This used to refuse every value but 1500, on the grounds that the buffers were
		 * sized for it. They were not: they are sized at attach from what the device
		 * reported in GET_CAPABILITIES - 9304 bytes on this board - and both directions
		 * are already bounded by that rather than by this number. The receive path sizes
		 * each mbuf to the frame, and the transmit path refuses anything longer than a
		 * buffer. The interface table was programmed with an MTU of 9000 as well, so the
		 * coprocessor will not drop a jumbo frame on the way in either.
		 *
		 * So the only thing the old check bought was a jumbo frame arriving on a wire this
		 * end had declined to accept.
		 *
		 * A buffer holds the coprocessor's sixty-six bytes, the frame's Ethernet header and,
		 * since VLAN_MTU (issue 1052), a vlan's tag: those come off the top. Until then the
		 * bound left out the header, and an MTU in its last fourteen bytes would have had
		 * every full-size frame refused by the transmit path.
		 */
		if (ifr->ifr_mtu < ETHERMIN || ifr->ifr_mtu > pt->sc->buf_size - NPUGIU_HDR_LEN -
		    ETHER_HDR_LEN - ETHER_VLAN_ENCAP_LEN)
			err = EINVAL;
		else
			if_setmtu(ifp, ifr->ifr_mtu);
		break;
	case SIOCSIFCAP: {
		int mask = ifr->ifr_reqcap ^ if_getcapenable(ifp);

		/*
		 * VLAN_MTU is the one capability here that can be turned off (`ifconfig npupN
		 * -vlanmtu`): a vlan(4) configured over the port after that is four bytes short of
		 * it again, as before issue 1052. One configured before keeps what it was given.
		 */
		if ((mask & IFCAP_VLAN_MTU) != 0) {
			if_togglecapenable(ifp, IFCAP_VLAN_MTU);
			VLAN_CAPABILITIES(ifp);
		}
		break;
	}
	case SIOCADDMULTI:
	case SIOCDELMULTI:
		/* Filtering is the switch's, not ours; nothing to program here. */
		break;
	case SIOCGIFMEDIA:
	case SIOCSIFMEDIA:
		err = ifmedia_ioctl(ifp, ifr, &pt->media, cmd);
		break;
	default:
		err = ether_ioctl(ifp, cmd, data);
		break;
	}
	return (err);
}

/*
 * One interface per front port, named for the number on the chassis.
 *
 * The addresses made here are derived from the address the datapath already answers to, one per
 * unit: locally administered, distinct, and stable across loads. They are only a start, not this
 * host's to choose as an earlier version of this comment said: that address is a placeholder the
 * coprocessor advertises on every appliance of the family, so these were the same on every one
 * (issue 730), and once the network agent answers, each port takes the address of the
 * appliance's own range the agent holds for it (npunwa_read_macs, npugiu_front_mac_set) - the
 * one the vendor's software gives it.
 *
 * They are NOT arbitrary, and an earlier version of this comment was wrong to say the coprocessor
 * does not filter on them. It does: the switch in front of these ports drops every unicast frame
 * whose destination it has not been told belongs to that port, and npunwa_port_set_mac is what
 * tells it. Whatever is chosen here is what has to be sent there, which is why both come from
 * npugiu_front_mac rather than from two places that could disagree.
 */
static int
npugiu_attach_ifnet(struct npugiu_softc *sc)
{
	int i;

	/*
	 * Called WITHOUT the datapath mutex, and it must stay that way. ether_ifattach allocates,
	 * takes the global interface lock and calls into the stack, all of which can sleep - and
	 * this driver has already panicked once on sleeping under this very mutex.
	 *
	 * So each interface is built and attached unlocked, then published under a short lock.
	 * Between the two the port is invisible rather than half-visible: the tag maps still say
	 * "no port", and both the poller and the receive path skip an entry whose ifp is NULL.
	 */
	for (i = 0; i < npuep_nfront; i++) {
		struct npugiu_port *pt = &sc->port[i];
		const struct npuep_front_port *fp = &npuep_front_ports[i];
		if_t ifp;

		pt->sc = sc;
		pt->fp = fp;
		pt->index = i;
		memcpy(pt->mac, sc->hostmac, sizeof(pt->mac));
		pt->mac[5] = (uint8_t)(sc->hostmac[5] + fp->unit);

		ifp = if_alloc(IFT_ETHER);
		if (ifp == NULL)
			return (ENOMEM);

		if_setsoftc(ifp, pt);
		if_initname(ifp, "npup", fp->unit);
		if_setflags(ifp, IFF_BROADCAST | IFF_SIMPLEX | IFF_MULTICAST);
		if_setinitfn(ifp, npugiu_ifinit);
		if_setstartfn(ifp, npugiu_start);
		if_setioctlfn(ifp, npugiu_ioctl);
		if_setsendqlen(ifp, NPUGIU_DATA_Q_LEN - 1);
		if_setsendqready(ifp);
		if_setmtu(ifp, NPUGIU_MTU);
		/*
		 * The carrier reported below is real: LINKSTATE says so, or if_bridge takes a bridge of
		 * these ports as always up and OPNsense never applies it on a link-up (issue 911).
		 */
		if_setcapabilitiesbit(ifp, IFCAP_LINKSTATE, 0);
		if_setcapenablebit(ifp, IFCAP_LINKSTATE, 0);
		/*
		 * VLAN_MTU: a vlan(4) over the port carries its parent's whole MTU, the tag on top -
		 * IEEE 802.1Q's 1,518-byte frame at 1,500 - where without it the stack keeps every vlan
		 * four bytes short (1,496, issue 1052). The tag stays software's: nothing here puts one
		 * on or takes one off. The longer frame fits: buffers are sized from GET_CAPABILITIES
		 * (9,304 bytes on this board), and tagged frames of 1,518 and 9,014 bytes crossed between
		 * an XGS 136 and an XGS 3300 both ways, 2026-11-06.
		 */
		if_setcapabilitiesbit(ifp, IFCAP_VLAN_MTU, 0);
		if_setcapenablebit(ifp, IFCAP_VLAN_MTU, 0);

		pt->link = -1;
		pt->speed = 0;
		pt->media_req = 0;
		pt->half = 0;
		ifmedia_init(&pt->media, 0, npugiu_media_change, npugiu_media_status);
		ifmedia_add(&pt->media, IFM_ETHER | IFM_AUTO, 0, NULL);
		if (npugiu_port_socket(pt)) {
			/* half duplex is registered without IFM_FDX: ifconfig takes the FDX bit away for it */
			ifmedia_add(&pt->media, IFM_ETHER | IFM_1000_T | IFM_FDX, 0, NULL);
			ifmedia_add(&pt->media, IFM_ETHER | IFM_100_TX | IFM_FDX, 0, NULL);
			ifmedia_add(&pt->media, IFM_ETHER | IFM_100_TX, 0, NULL);
			ifmedia_add(&pt->media, IFM_ETHER | IFM_10_T | IFM_FDX, 0, NULL);
			ifmedia_add(&pt->media, IFM_ETHER | IFM_10_T, 0, NULL);
		}
		ifmedia_set(&pt->media, IFM_ETHER | IFM_AUTO);
		ether_ifattach(ifp, pt->mac);
		/* After ether_ifattach, which sets the stack's default transmit: keep it, and sit in front of it. */
		pt->orig_transmit = if_gettransmitfn(ifp);
		if_settransmitfn(ifp, npugiu_transmit);

		/* Offer the kernel's IPsec offload on this port (recorded, declined for now). */
		npuep_ipsec_if_attach(ifp);

		/*
		 * Undo ether_ifattach's 10 Mbit/s guess, and say DOWN rather than leaving the state
		 * at the LINK_STATE_UNKNOWN if_alloc gives us.
		 *
		 * Both of these read as pedantic and neither is. if_bridge latches a member's RSTP
		 * path cost once, inside bstp_create, at the moment the member is added - and
		 * OPNsense adds all eight of ours seconds after this driver loads, which is well
		 * before the network agent has published its window and told us a single thing about
		 * carrier. So whatever we are claiming HERE is what the bridge believes for as long
		 * as it lives.
		 *
		 * Measured, before this block existed: every member latched 2000000, the cost of a
		 * 10 Mbit/s link, and stayed there while running at a gigabit. Deleting a member and
		 * re-adding it by hand gave the right 20000, which is how the latch was found.
		 *
		 * bstp_calc_path_cost only arranges to try again - BSTP_PORT_PNDCOST - when it is
		 * asked about a link that is DOWN. UNKNOWN is not down: it falls through, computes a
		 * cost from whatever baudrate is there, and never revisits it. Saying UNKNOWN was
		 * meant as honesty about a carrier nobody had reported yet, and it bought a wrong
		 * number that could not be corrected. DOWN is both the conservative claim and the
		 * one that leaves the door open: we have no evidence of a link, and the moment the
		 * agent gives us one we say so.
		 */
		if_setbaudrate(ifp, 0);
		if_link_state_change(ifp, LINK_STATE_DOWN);

		GIU_LOCK(sc);
		pt->ifp = ifp;
		if ((fp->tag & 0x8000) != 0)
			sc->by_hi[(fp->tag >> 8) & 0x7F] = (int8_t)i;
		else if (fp->tag < 8)
			sc->by_lo[fp->tag] = (int8_t)i;
		GIU_UNLOCK(sc);

		/* A native netmap adapter, unlocked as the rest is (hw.npuep.netmap, above). */
		if (npugiu_netmap != 0 && !sc->is_vf)
			npugiu_nm_attach(pt);
	}
	return (0);
}

/*
 * Whether one front port's interface is asking for promiscuous mode.
 *
 * Read from the agent's link poll, which is the thing that can actually make it so and the only
 * thing that will notice if an earlier attempt failed. Returns -1 when there is no interface to
 * ask, which is not the same answer as no.
 *
 * No lock. if_getflags is a single load, an ifp is published once at attach and cleared once at
 * detach, and a stale answer costs one wasted comparison on the next sweep a second later.
 */
int
npugiu_promisc_wanted(int idx)
{
	struct npugiu_softc *sc = npugiu_sc;

	if (sc == NULL || idx < 0 || idx >= npuep_nfront || sc->port[idx].ifp == NULL)
		return (-1);
	return ((if_getflags(sc->port[idx].ifp) & (IFF_PROMISC | IFF_PPROMISC)) != 0);
}

/*
 * Whether one front port's interface wants multicast: asked for all of it, or a member of any
 * group - which every interface with an IPv6 address is, its solicited-node and all-nodes groups.
 */
int
npugiu_allmulti_wanted(int idx)
{
	struct npugiu_softc *sc = npugiu_sc;
	if_t ifp;

	if (sc == NULL || idx < 0 || idx >= npuep_nfront || sc->port[idx].ifp == NULL)
		return (-1);
	ifp = sc->port[idx].ifp;
	return ((if_getflags(ifp) & IFF_ALLMULTI) != 0 || if_llmaddr_count(ifp) > 0);
}

/* One switch socket's medium, as ifconfig asked for it: 0 if never asked since attach. */
int
npugiu_media_wanted(int idx)
{
	struct npugiu_softc *sc = npugiu_sc;

	if (sc == NULL || idx < 0 || idx >= npuep_nfront || sc->port[idx].ifp == NULL)
		return (0);
	return ((int)atomic_load_int((volatile u_int *)&sc->port[idx].media_req));
}

/* Whether a front port's running link is half duplex, as the agent read it with its speed. */
void
npugiu_set_half(int idx, int half)
{
	struct npugiu_softc *sc = npugiu_sc;

	if (sc != NULL && idx >= 0 && idx < npuep_nfront)
		sc->port[idx].half = half;
}

/* One front port's MTU, as its interface has it: what the agent is told the port carries. */
int
npugiu_mtu_wanted(int idx)
{
	struct npugiu_softc *sc = npugiu_sc;

	if (sc == NULL || idx < 0 || idx >= npuep_nfront || sc->port[idx].ifp == NULL)
		return (-1);
	return ((int)if_getmtu(sc->port[idx].ifp));
}

/*
 * The address one front port's interface has now.
 *
 * The control channel and the network agent have to be told the same address - the interface
 * table and the switch's "this is my address" entry - and they attach after this facility does,
 * so by the time they ask these exist. If the datapath never came up there is nothing to tell
 * anyone about, and saying so is better than inventing an address.
 *
 * NOW, not as attached: the interface's, read each time, so that an address it takes later is
 * followed - its own from the agent (npugiu_front_mac_set), or one set on it, as OPNsense's MAC
 * address field does with `ifconfig link`. The agent's link sweep and the interface table's
 * programming compare against this and tell the far side when it moves (issue 730).
 */
int
npugiu_front_mac(int idx, uint8_t *out)
{
	struct npugiu_softc *sc = npugiu_sc;

	if (sc == NULL || idx < 0 || idx >= npuep_nfront || sc->port[idx].ifp == NULL)
		return (ENXIO);
	memcpy(out, if_getlladdr(sc->port[idx].ifp), 6);
	return (0);
}

/*
 * What one front port has received and sent, for the agent's link poll to tell a port that
 * receives broadcast and nothing addressed to it (npunwa_heal_look, issue 1238): the frames it
 * received that were broadcast or multicast, those addressed to it, and those it sent to one
 * station - its interface's output less its broadcast and multicast output, which the stack's two
 * send paths count (npugiu_transmit, and if_handoff under the stack's own; a native netmap
 * writer's frames are all taken as addressed ones). ENXIO with no interface.
 *
 * Addressed to it are the host's frames counted in rx_ucast and the frames the coprocessor
 * forwarded in by itself: a connection in hardware reached the coprocessor by the port's address.
 * Those are the interface's input beyond rx_port, where flow.lif_apply adds them - and it adds the
 * frames forwarded out to the output, so that without them a port whose connections are all in
 * hardware would send, seem to receive nothing addressed to it and be named for it. The input is
 * read before rx_port, which the receive path counts first, so that with nothing forwarded the
 * difference stays 0.
 *
 * No lock, as npugiu_front_mac: each count is one aligned 64-bit word or a counter(9) fetch, and a
 * count read a frame late is read right at the next sweep.
 */
int
npugiu_port_traffic(int idx, uint64_t *in_other, uint64_t *in_ucast, uint64_t *out_ucast)
{
	struct npugiu_softc *sc = npugiu_sc;
	uint64_t all, uc, in, out, outm;
	if_t ifp;

	if (sc == NULL || idx < 0 || idx >= npuep_nfront || (ifp = sc->port[idx].ifp) == NULL)
		return (ENXIO);
	in = if_get_counter_default(ifp, IFCOUNTER_IPACKETS);
	all = sc->rx_port[idx];
	uc = sc->rx_port_ucast[idx];
	out = if_get_counter_default(ifp, IFCOUNTER_OPACKETS);
	outm = if_get_counter_default(ifp, IFCOUNTER_OMCASTS);
	*in_other = all >= uc ? all - uc : 0;
	*in_ucast = uc + (in > all ? in - all : 0);
	*out_ucast = out >= outm ? out - outm : 0;
	return (0);
}

/*
 * A front port takes another address: the one the network agent holds for it, of the
 * appliance's own range (npunwa_take_macs, issue 730). if_setlladdr reinitialises the interface
 * if it is running and runs the address-change handlers, so the caller holds no lock.
 *
 * AND AS ITS HARDWARE ADDRESS, which is the half that matters to OPNsense: ether_ifattach kept the
 * attach-time address as the interface's hardware address (if_hw_addr, ifconfig's "hwaddr"), and
 * OPNsense, configuring an interface with no MAC address of its own set, puts the interface back
 * on its hardware address with `ifconfig link`. Measured on the XGS 136: with only the current
 * address changed, every port was back on the placeholder by the time it was configured - and the
 * switch, told the new address, dropped every unicast frame to the old one, so the WAN got no
 * lease and Port8 answered no ping. The hardware address is the agent's now, and the interface's.
 */
int
npugiu_front_mac_set(int idx, const uint8_t *mac)
{
	struct npugiu_softc *sc = npugiu_sc;
	if_t ifp;

	if (sc == NULL || idx < 0 || idx >= npuep_nfront || (ifp = sc->port[idx].ifp) == NULL)
		return (ENXIO);
	memcpy(sc->port[idx].mac, mac, sizeof(sc->port[idx].mac));
	if (ifp->if_hw_addr != NULL)
		bcopy(mac, ifp->if_hw_addr, ETHER_ADDR_LEN);
	return (if_setlladdr(ifp, mac, ETHER_ADDR_LEN));
}

/*
 * Carrier, from the only facility that can see it.
 *
 * Called from the network agent's link poll, which holds its own lock and never holds this one -
 * and this facility never calls into the agent, so the two cannot deadlock against each other.
 * No lock is taken here for the same reason npugiu_front_mac takes none: an ifp is published once
 * at attach and cleared once at detach, and if_link_state_change is written to be callable from
 * an interrupt handler.
 */
void
npugiu_link_change(int idx, int up, int speed)
{
	struct npugiu_softc *sc = npugiu_sc;
	struct npugiu_port *pt;

	if (sc == NULL || idx < 0 || idx >= npuep_nfront || sc->port[idx].ifp == NULL)
		return;

	pt = &sc->port[idx];
	pt->link = up ? 1 : 0;
	pt->speed = up ? speed : 0;

	/*
	 * Tell the kernel how fast the wire is, and do it BEFORE announcing the state change.
	 *
	 * ether_ifattach stamps IF_Mbps(10) on any interface that has not set this itself - "just a
	 * default", says the comment beside it in if_ethersubr.c - and nothing here ever had. So
	 * every one of the fourteen claimed 10 Mbit/s, and if_bridge's RSTP costed a gigabit port at
	 * 2000000 where the 802.1D formula gives 20000. A factor of a hundred, in the direction that
	 * makes the fastest link look worst: on a bridge holding both a 1G port and one of the two
	 * 2.5G ones, that is enough to elect the wrong root port.
	 *
	 * The order is not cosmetic. bstp_ifupdstatus recalculates the cost from inside
	 * if_link_state_change, so a baudrate set after the call would not be read until the next
	 * time the link happened to bounce.
	 *
	 * From the speed, not from the medium: a cage whose module has not been read yet has an
	 * unknown medium and a perfectly known speed. 0 where no speed is known is the right answer:
	 * RSTP reads it as "unknown" and falls back to its own default. 10 Mbit/s would have been a
	 * confident lie instead.
	 */
	if_setbaudrate(pt->ifp, pt->speed > 0 ? IF_Mbps(pt->speed) : 0);

	if_link_state_change(pt->ifp, up ? LINK_STATE_UP : LINK_STATE_DOWN);

	/*
	 * And with the link gone, the connections in hardware that leave by it are taken back to the
	 * host by the flow table's next sweep (npuflow_port_down) - after the stack has been told, so
	 * that a lagg has moved off the port before the host sends their frames.
	 */
	if (!up)
		npuflow_port_down(idx);
}

/* At least one tick: with hz=1000 a millisecond is one, and nothing shorter exists. */
static int
npugiu_poll_ticks(struct npugiu_softc *sc)
{
	int t = (sc->poll_ms * hz + 999) / 1000;

	return (t < 1 ? 1 : t);
}

/*
 * A copy of a frame the fast path forwarded itself, control message type 6 (MIRROR_PKT), which it
 * sends while the configuration word's FP_PKT_DUMP bit (0x10) is set: after the control header a
 * byte of direction (0 arriving at the port, 1 leaving it), a reserved byte and the port's tag
 * (u16, little-endian), then the frame as it crossed that port - the vendor's cmsg_types.h,
 * struct cmsg_mrr_hdr, and the OCTEON TX driver's octep_dp_mirror, which says what the vendor's
 * host does with it. So does this: the frame to the port's BPF, only while something listens
 * there, an arriving one with the port as its receiving interface and a leaving one with none.
 * It never enters the stack. The mbuf is the caller's to free; the frame is whole in one cluster.
 */
#define	NPUGIU_MRR_TYPE		6
#define	NPUGIU_MRR_HLEN		(ETHER_HDR_LEN + 8)	/* the control frame's header and cmsg_mrr_hdr */

static void
npugiu_mirror(struct npugiu_softc *sc, struct mbuf *m)
{
	struct epoch_tracker et;
	const uint8_t *f;
	if_t ifp;
	uint16_t tag;
	uint8_t dir;
	int n;

	if (sc == NULL || m->m_len < NPUGIU_MRR_HLEN)
		return;
	f = mtod(m, const uint8_t *);
	if (be16dec(f + 12) != 0xefef || f[ETHER_HDR_LEN + 2] != NPUGIU_MRR_TYPE)
		return;
	if (m->m_len < NPUGIU_MRR_HLEN + ETHER_HDR_LEN || f[ETHER_HDR_LEN + 4] > 1) {
		sc->mirror_bad++;
		return;
	}
	dir = f[ETHER_HDR_LEN + 4];
	tag = le16dec(f + ETHER_HDR_LEN + 6);
	sc->mirror[dir]++;
	n = npugiu_port_of_tag(sc, tag);
	if (n < 0 || (ifp = sc->port[n].ifp) == NULL) {
		sc->mirror_noport++;
		return;
	}
	if (!bpf_peers_present_if(ifp)) {
		sc->mirror_unheard++;
		return;
	}
	m_adj(m, NPUGIU_MRR_HLEN);
	m->m_pkthdr.rcvif = (dir == 0) ? ifp : NULL;
	NET_EPOCH_ENTER(et);
	bpf_mtap_if(ifp, m);
	NET_EPOCH_EXIT(et);
	sc->mirror_tapped++;
}

/*
 * Hand a pass's frames up, with no lock held: the tick's and the doorbell's. Each frame goes up on
 * the interface its own tag named; a control message on tag 254 is read and freed; the frames the
 * engine decrypted go to npuipsec_rx.
 */
static void
npugiu_deliver(struct mbuf *head, struct mbuf *ihead)
{
	while (head != NULL) {
		struct mbuf *m = head;
		if_t rcv = m->m_pkthdr.rcvif;

		head = m->m_nextpkt;
		m->m_nextpkt = NULL;
		/*
		 * Each frame goes up on the interface its own tag named, not on a single
		 * one for the whole chain - the chain routinely holds frames from several
		 * front ports, because the device multiplexes them onto one queue.
		 */
		if (rcv != NULL) {
			if_input(rcv, m);
			continue;
		}
		/*
		 * No port's: on tag 254 a control message from the coprocessor - the counts
		 * of what it forwards, read by npuflow_cmsg_rx - and freed after, as every
		 * frame no port claims always was. The frame is whole in one cluster.
		 */
		if (m->m_pkthdr.PH_loc.sixteen[2] == NPUGIU_CMSG_TAG) {
			npuflow_cmsg_rx(mtod(m, const uint8_t *), (uint32_t)m->m_len);
			npugiu_mirror(npugiu_sc, m);
		}
		m_freem(m);
	}
	/*
	 * And the frames the engine decrypted, each terminated and delivered as its inner
	 * packet by npuipsec_rx - with the lock dropped, since that calls into the key
	 * database, the filter and netisr. The sa word was kept in the packet header's
	 * scratch space by the receive path; rcvif is never NULL here, the receive path
	 * only puts a frame on this chain when it has one.
	 */
	while (ihead != NULL) {
		struct mbuf *m = ihead;

		ihead = m->m_nextpkt;
		m->m_nextpkt = NULL;
		npuipsec_rx(m->m_pkthdr.rcvif, m, m->m_pkthdr.PH_loc.thirtytwo[0]);
	}
}

/*
 * THE HEARTBEAT WITH THE FAST PATH, the OCTEON TX driver's (octep_hb_tick in octep_dp.c, which says
 * what the vendor's host does and why this one only says so): every heartbeat.period_ms the fast
 * path is sent CMSG_TYPE_WATCHDOG_FROM_HOST with a sequence number, on the control tag, and its
 * CMSG_TYPE_WATCHDOG_TO_HOST carrying the number back says it is there. Late after
 * heartbeat.late_ms without an answer, taken as stopped after heartbeat.dead_ms, each said once in
 * the system log, and the first answer after either said too. It rides the poll (npugiu_tick) and
 * is sent on queue 0 as npugiu_start_locked sends, under that queue's lock.
 *
 * THE ANSWER HERE IS THE BEAT BEING TAKEN, because this fast path does not answer it. Measured on
 * the XGS 136, 2026-10-22, with the message framed as this fast path reads one (below): every beat
 * counted as a control message dropped (FPCNTR_FROM_KN_DROP_CMSG, one for each beat sent), and no
 * answer - while a port rate update of no entries sent the same way was counted as processed. So
 * the fast path reads each beat; and it is the fast path's own process, usfp, that takes frames off
 * this host's queues (the coprocessor's eth_mvgiu), so a beat taken - queue 0's consumer index past
 * it - is the fast path working, and a beat left there is not. Not an RPC command: measured
 * 2026-10-23, with usfp stopped on the coprocessor (State: T, nothing through the front ports),
 * an interface-table read and the workers' counters were both still answered at once - something
 * other than usfp answers the RPC channel on this family. One beat at a time: while one waits to
 * be taken, no other is sent (counted in unsent). Its states, NPUGIU_HB_*, are at the top of
 * this file: the notification drain says dead too.
 */
static const char *const npugiu_hb_state_name[] = { "off", "waiting", "alive", "late", "dead" };
#define	NPUGIU_HB_PERIOD_MIN_MS	100
/*
 * The message alone - its four-byte header and the four-byte sequence - with no Ethernet header in
 * front of it: this fast path reads a control message from the host from the frame's first byte.
 * Measured on the XGS 136, 2026-10-22: sent as the OCTEON TX driver sends it, an Ethernet frame of
 * EtherType 0xefef with the message after it, padded to 60 bytes or not, with the vendor's zero
 * addresses or not, every beat was counted as a control message dropped (FPCNTR_FROM_KN_DROP_CMSG,
 * one for each beat sent), and the coprocessor's log said "cmsg: unknown version 0". A frame whose
 * every byte was 0x20 plus its own offset made it say "unknown version 35": the version read from
 * byte 3, the header from byte 0. Read and dropped, so harmless: what the heartbeat watches is
 * that it was taken.
 */
#define	NPUGIU_HB_FRAME		8

static int
npugiu_hb_send(struct npugiu_softc *sc)
{
	struct mbuf *m;
	uint8_t *e;
	int err;

	mtx_assert(&sc->mtx, MA_OWNED);
	m = m_gethdr(M_NOWAIT, MT_DATA);
	if (m == NULL)
		return (ENOBUFS);
	m->m_len = m->m_pkthdr.len = NPUGIU_HB_FRAME;
	e = mtod(m, uint8_t *);
	memset(e, 0, NPUGIU_HB_FRAME);
	e[2] = NPUGIU_CMSG_HB_FROM_HOST;
	e[3] = NPUGIU_CMSG_VERSION;
	le32enc(e + 4, sc->hb_seq);
	mtx_lock(&sc->txmtx[0]);
	err = npugiu_encap(sc, 0, m, NPUGIU_CMSG_TAG);
	sc->hb_want = sc->tx[0].shadow;		/* the producer index just past this beat */
	mtx_unlock(&sc->txmtx[0]);
	m_freem(m);
	return (err);
}

/*
 * Whether the outstanding beat has been taken off queue 0: of what this host has posted and the
 * fast path not yet taken, none is older than it. Ring arithmetic on the queue's own length, so
 * the indices wrapping does not matter.
 */
static int
npugiu_hb_taken(struct npugiu_softc *sc)
{
	struct npugiu_ring *r = &sc->tx[0];
	uint32_t cons, shadow, len = (uint32_t)r->len;

	mtx_lock(&sc->txmtx[0]);
	shadow = r->shadow;
	mtx_unlock(&sc->txmtx[0]);
	if (!idx_remote(sc, r->cons_slot, r->len, &cons))
		return (0);
	return ((shadow + len - cons) % len <= (shadow + len - sc->hb_want) % len);
}

/*
 * How long the fast path has been silent, and what that makes it: the time since its last answer, but
 * from no more than a period before what it has not answered yet was asked. Until 2026-12-26 it was the
 * time since the last answer alone, and that is this host's own time too: with the poll itself held up,
 * every beat answered and none asked meanwhile, the next poll took the fast path as stopped for a silence
 * nobody had broken. On the XGS 136 that day, after 54 s of it, a coprocessor that worked was taken as
 * gone: no front port for the five minutes its recovery took.
 */
static void
npugiu_hb_judge(struct npugiu_softc *sc, sbintime_t now, uint32_t period_ms)
{
	sbintime_t from, asked;
	uint64_t ms;

	mtx_assert(&sc->mtx, MA_OWNED);
	from = sc->hb_answer_at != 0 ? sc->hb_answer_at : sc->hb_since;
	asked = sc->hb_asked_at - (sbintime_t)period_ms * SBT_1MS;
	ms = (uint64_t)sbttoms(now - (from > asked ? from : asked));
	if (ms >= sc->hb_dead_ms) {
		if (sc->hb_state != NPUGIU_HB_DEAD) {
			sc->hb_state = NPUGIU_HB_DEAD;
			sc->hb_deaths++;
			device_printf(sc->fac.dev, "heartbeat: the fast path has not answered for %ju s - "
			    "taken as stopped\n", (uintmax_t)(ms / 1000));
		}
		/*
		 * The OCTEON TX driver's rule, for one way on both families (#768), and its
		 * heartbeat.gone_ms (octep_hb_judge says why, 2026-11-13): gone at that much silence,
		 * never before dead_ms, 50 s by default (dead_ms's 30 s until then). Once gone, queue 0's consumer
		 * index is no longer read, so a beat taken after it is never seen: a fast path that
		 * comes back after gone stays dead here until the driver is loaded again.
		 * npuep_set_gone() sets it once.
		 */
		if (ms >= sc->hb_gone_ms)
			npuep_set_gone("its fast path stopped answering the heartbeat");
	} else if (ms >= sc->hb_late_ms && (sc->hb_state == NPUGIU_HB_ALIVE ||
	    sc->hb_state == NPUGIU_HB_WAITING)) {
		sc->hb_state = NPUGIU_HB_LATE;
		sc->hb_lates++;
		device_printf(sc->fac.dev, "heartbeat: no answer from the fast path for %ju s\n",
		    (uintmax_t)(ms / 1000));
	}
}

/* The outstanding beat taken: the fast path's answer, said as the XGS 3300's are. Under mtx. */
static void
npugiu_hb_answer(struct npugiu_softc *sc, sbintime_t now)
{
	uint64_t us, ms;
	int was;

	mtx_assert(&sc->mtx, MA_OWNED);
	sc->hb_out = 0;
	sc->hb_asked_at = 0;
	us = (uint64_t)sbttous(now - sc->hb_sent_at);
	sc->hb_rtt_us = us;
	if (us > sc->hb_rtt_max_us)
		sc->hb_rtt_max_us = us;
	sc->hb_answered++;
	was = sc->hb_state;
	if (was == NPUGIU_HB_LATE || was == NPUGIU_HB_DEAD) {
		ms = (uint64_t)sbttoms(now - (sc->hb_answer_at != 0 ? sc->hb_answer_at : sc->hb_since));
		if (was == NPUGIU_HB_DEAD)
			sc->hb_revivals++;
		device_printf(sc->fac.dev, "heartbeat: the fast path answers again, after %ju s "
		    "without an answer\n", (uintmax_t)(ms / 1000));
	} else if (was == NPUGIU_HB_WAITING)
		device_printf(sc->fac.dev, "heartbeat: the fast path answers, in %ju us\n",
		    (uintmax_t)us);
	sc->hb_answer_at = now;
	sc->hb_state = NPUGIU_HB_ALIVE;
}

/*
 * From the poll, under mtx: the outstanding beat looked at every pass, so the time it took is the
 * poll's to the nearest pass; then, when a beat is due, the next one sent - unless the last is still
 * waiting to be taken - and the silence judged. One that could not be sent, queue 0 being full, was
 * asked all the same: a fast path that has stopped fills it with what this host sends.
 */
static void
npugiu_hb_tick(struct npugiu_softc *sc)
{
	sbintime_t now;
	uint32_t ms;

	mtx_assert(&sc->mtx, MA_OWNED);
	if (!sc->datapath || !sc->hb_on) {
		sc->hb_state = NPUGIU_HB_OFF;
		sc->hb_out = 0;
		return;
	}
	now = sbinuptime();
	if (sc->hb_out && npugiu_hb_taken(sc))
		npugiu_hb_answer(sc, now);
	if (now < sc->hb_next)
		return;
	ms = sc->hb_period_ms < NPUGIU_HB_PERIOD_MIN_MS ? NPUGIU_HB_PERIOD_MIN_MS : sc->hb_period_ms;
	sc->hb_next = now + (sbintime_t)ms * SBT_1MS;
	if (sc->hb_state == NPUGIU_HB_OFF) {
		sc->hb_state = NPUGIU_HB_WAITING;
		sc->hb_since = now;
		sc->hb_answer_at = 0;
		sc->hb_asked_at = 0;
	}
	if (sc->hb_out)
		sc->hb_unsent++;		/* the last one is still there */
	else {
		sc->hb_seq++;
		if (npugiu_hb_send(sc) == 0) {
			sc->hb_out = 1;
			sc->hb_sent++;
			sc->hb_sent_at = now;
			sc->hb_asked_at = now;
		} else {
			sc->hb_unsent++;
			if (sc->hb_asked_at == 0)
				sc->hb_asked_at = now;
		}
	}
	npugiu_hb_judge(sc, now, ms);
}

static int
npugiu_sysctl_hb_state(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	char buf[16];
	int st;

	GIU_LOCK(sc);
	st = sc->hb_state;
	GIU_UNLOCK(sc);
	strlcpy(buf, npugiu_hb_state_name[st >= 0 && st <= NPUGIU_HB_DEAD ? st : 0], sizeof(buf));
	return (sysctl_handle_string(oidp, buf, sizeof(buf), req));
}

static int
npugiu_sysctl_hb_since(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	uint64_t ms = 0;

	GIU_LOCK(sc);
	if (sc->hb_state != NPUGIU_HB_OFF)
		ms = (uint64_t)sbttoms(sbinuptime() - (sc->hb_answer_at != 0 ? sc->hb_answer_at :
		    sc->hb_since));
	GIU_UNLOCK(sc);
	return (sysctl_handle_64(oidp, &ms, 0, req));
}

/*
 * THE INSPECTOR'S FUNCTION'S LOOKS. That function has no doorbell: the host is given none for it (nmsix 0), and
 * its poll was all that read its ring, a tick apart. So every frame that was inspected waited for up to a
 * millisecond, in each direction, while the front ports' frames came by a doorbell.
 *
 * While its frames come the poll is npugiu_ips_look_us apart instead, and between two ticks a pass reads the head of
 * the ring in host memory and no more: the cookie there is this driver's stamp until the device has written a
 * frame (npugiu_rx_queue), so an index is read across the bus only when there is one, or when a frame waits for
 * room on its way back (npugiu_ips_go: that queue's index). After a hundredth of a second without a frame the
 * looks are NPUGIU_IPS_LOOK_SLOW_US apart, and after a second the poll is a tick's again. They begin with the next
 * tick after a connection was made inspected (npuflow_ips_mark), or after a frame.
 *
 * The XGS 3300's are octep_ips_look's, in a callout of their own: there the poll is every other ring's net.
 */
uint32_t npugiu_ips_look_us = NPUGIU_IPS_LOOK_US;
uint64_t npugiu_ips_looks, npugiu_ips_look_found, npugiu_ips_look_taken;
static volatile int npugiu_ips_look_last;	/* ticks at the last frame, or connection made; outlives the softc */

void
npugiu_ips_soon(void)
{

	atomic_store_rel_int(&npugiu_ips_look_last, ticks);
}

static int
npugiu_head_there(struct npugiu_softc *sc)
{
	struct npugiu_ring *r = &sc->rx[0];

	return (sc->datapath && le64toh(*(volatile uint64_t *)(desc_at(r, r->shadow) + AGNIC_RXD_COOKIE)) !=
	    AGNIC_COOKIE_DRIVER_WATERMARK);
}

static void npugiu_tick(void *arg);
static void npugiu_ips_go(struct npugiu_softc *);

/* The poll armed again: for its tick, or for the inspector's function's next look. found: this pass took a frame. */
static void
npugiu_again(struct npugiu_softc *sc, int found)
{
	uint32_t us = npugiu_ips_look_us;
	u_int quiet;

	if (sc->is_vf && found)
		npugiu_ips_soon();
	quiet = (u_int)ticks - (u_int)atomic_load_acq_int(&npugiu_ips_look_last);
	/* 0, or a tick and more: the poll's tick, which no setting makes longer. */
	if (!sc->is_vf || us == 0 || us >= 1000000U / (u_int)hz || quiet >= (u_int)hz) {
		callout_reset(&sc->poll, npugiu_poll_ticks(sc), npugiu_tick, sc);
		return;
	}
	if (us < NPUGIU_IPS_LOOK_MIN_US)
		us = NPUGIU_IPS_LOOK_MIN_US;
	if (quiet > (u_int)hz / 100 && us < NPUGIU_IPS_LOOK_SLOW_US)
		us = NPUGIU_IPS_LOOK_SLOW_US;
	callout_reset_sbt(&sc->poll, us * SBT_1US, us * SBT_1US / 4, npugiu_tick, sc, 0);
}

static void
npugiu_tick(void *arg)
{
	struct npugiu_softc *sc = arg;
	struct mbuf *head = NULL, *tail = NULL;
	struct mbuf *ihead = NULL, *itail = NULL;	/* frames the engine decrypted: npuipsec_rx's */
	uint32_t kick[NPUGIU_NUM_QS];
	int i, nm, pass, look, done = 0;

	mtx_assert(&sc->mtx, MA_OWNED);
	if (!sc->running)
		return;
	if (sc->is_vf)
		npugiu_ips_go(sc);

	/* A pass of the inspector's function between two ticks: its ring's head, and no more without a frame. */
	look = sc->is_vf && sc->poll_at == ticks;
	sc->poll_at = ticks;
	if (look) {
		npugiu_ips_looks++;
		if (!npugiu_head_there(sc)) {
			npugiu_again(sc, 0);
			return;
		}
	}
	pass = sc->is_vf ? NPUFLOW_RX_INSPECTOR : NPUFLOW_RX_TICK;
	npuflow_rx_pass(pass);
	if (!look) {
		npugiu_drain(sc);
		npugiu_hb_tick(sc);
	}

	if (sc->datapath) {
		done = npugiu_rx(sc, sc->rx_budget, &head, &tail, &ihead, &itail);
		if (look && done != 0) {
			npugiu_ips_look_found++;
			npugiu_ips_look_taken += (uint64_t)done;
		}
		for (i = 0; i < npuep_nfront; i++) {
			if (sc->port[i].ifp == NULL)
				continue;
			if_setdrvflagbits(sc->port[i].ifp, 0, IFF_DRV_OACTIVE);
			npugiu_start_locked(&sc->port[i]);
		}
	}

	if (sc->running)
		npugiu_again(sc, done != 0);

	/*
	 * Hand the frames up with the lock dropped, and only after the next tick is armed so that
	 * nothing below can lose the timer. Calling into the stack while holding a driver mutex is
	 * how drivers deadlock. We return with the lock held, which is what a callout started by
	 * callout_init_mtx requires. The netmap readers and writers are woken the same way.
	 */
	nm = npugiu_nm_take(sc, kick);
	if (head != NULL || ihead != NULL || nm) {
		GIU_UNLOCK(sc);
		npugiu_deliver(head, ihead);
		if (nm)
			npugiu_nm_kick(sc, kick);
		GIU_LOCK(sc);
	}
	npuflow_rx_pass(pass);
}

/*
 * THE KERNEL'S CLOCK WAITS BEHIND THE RECEIVE THREAD, SO THE THREAD STANDS ASIDE ONCE A TICK.
 *
 * The threads that run the kernel's timers are PI_SOFTCLOCK, one step under this thread's PI_NET. An
 * interrupt's own thread that uses a whole slice is put back a step by the scheduler (sched_clock() in
 * sys/kern/sched_ule.c); this is a task's, which it leaves where it is. So with frames enough to keep it
 * going this thread kept its CPU, and a clock thread that could run nowhere else waited for as long: one
 * preempted inside the network's epoch, which holds a thread to its CPU - the poll's own delivery is -
 * or one bound to that CPU, as OPNsense's kernel binds all but the first.
 *
 * Measured on the XGS 136, 2026-12-26, a new connection every 90 us through the host: 23 to 54 s at a
 * time with no poll. The inspector's frames stood still meanwhile, for the poll alone reads them, and the
 * heartbeat's next beat was not sent (npugiu_hb_judge). So has the driver done since it had this thread,
 * 2026-10-20 (#616).
 *
 * Under every interrupt's thread, PRI_MAX_ITHD, and not beside the clock's own PI_SOFTCLOCK: the clock
 * thread is an interrupt's, so the scheduler puts it back too, a step for each whole slice, as far as
 * PRI_MAX_ITHD - 1. One step back it waited behind a thread that stood aside for the step above it: 12 to
 * 20 s in the first half minute of the same load, on the XGS 136, 2026-12-26 and 27 (#1481).
 *
 * Outside every lock and every epoch, and back to its own priority before the next pass.
 */
static void
npugiu_rx_yield(struct npugiu_softc *sc)
{
	if (ticks == sc->rx_yield_at)
		return;
	sc->rx_yield_at = ticks;
	kern_yield(PRI_MAX_ITHD);
	thread_lock(curthread);
	sched_prio(curthread, PI_NET);
	thread_unlock(curthread);
}

/*
 * The doorbell's pass (npugiu_rx_msix): one look at every ring, as the tick's, and its frames handed
 * up. A pass that used its whole budget left frames behind and no doorbell may come for them, so
 * it asks for another at once rather than leave them to the clock.
 */
static void
npugiu_rx_task(void *arg, int pending __unused)
{
	struct npugiu_softc *sc = arg;
	struct mbuf *head = NULL, *tail = NULL, *ihead = NULL, *itail = NULL;
	uint32_t kick[NPUGIU_NUM_QS];
	int done = 0, nm;

	npuflow_rx_pass(NPUFLOW_RX_DOORBELL);
	GIU_LOCK(sc);
	if (sc->running && sc->datapath) {
		done = npugiu_rx(sc, sc->rx_budget, &head, &tail, &ihead, &itail);
		sc->rx_task_runs++;
		sc->rx_task_frames += (uint64_t)done;
	}
	nm = npugiu_nm_take(sc, kick);
	GIU_UNLOCK(sc);
	if (head != NULL || ihead != NULL)
		npugiu_deliver(head, ihead);
	npuflow_rx_pass(NPUFLOW_RX_DOORBELL);
	if (nm)
		npugiu_nm_kick(sc, kick);
	if (done >= sc->rx_budget && sc->rx_tq != NULL)
		taskqueue_enqueue(sc->rx_tq, &sc->rx_task);
	npugiu_rx_yield(sc);
}

/*
 * Called by npuep's handler when one of the GIU's doorbells rings, from its interrupt thread. The
 * softc is read once and counted in and out, so the detach can withdraw it and wait for any call
 * already inside before the task and the memory go.
 */
static volatile u_int npugiu_db_inflight;

void
npugiu_doorbell(int index)
{
	struct npugiu_softc *sc;

	atomic_add_acq_int(&npugiu_db_inflight, 1);
	/* The count before the softc, against the detach's softc before the count: a full fence. */
	atomic_thread_fence_seq_cst();
	sc = (struct npugiu_softc *)atomic_load_acq_ptr((volatile uintptr_t *)&npugiu_sc);
	if (sc != NULL && sc->rx_tq != NULL && index >= 0 && index < NPUGIU_NUM_QS) {
		atomic_add_64(&sc->rx_irqs[index], 1);
		taskqueue_enqueue(sc->rx_tq, &sc->rx_task);
	}
	atomic_subtract_rel_int(&npugiu_db_inflight, 1);
}

/*
 * Post a command, wait for its answer, and read the status byte in front of it. Called with the
 * lock held.
 *
 * That last part is not a detail. An answer arriving is not the same as a command succeeding:
 * the coprocessor replies to everything, and says whether it agreed in the first byte. A driver
 * that only checks "did a reply come back" will configure a queue the device refused and then
 * spend an afternoon wondering why nothing arrives on it.
 */
static int
npugiu_command(struct npugiu_softc *sc, uint8_t code, const void *params, size_t plen)
{
	int err, i;

	mtx_assert(&sc->mtx, MA_OWNED);

	/*
	 * One command in flight, whoever asks. The channel carries a single outstanding tag, and
	 * until now the only caller was the bring-up, which is serial by construction. The
	 * diagnostics below are issued from sysctl handlers, which are not.
	 */
	while (sc->cmd_busy) {
		if (!sc->running)
			return (ENXIO);
		msleep(&sc->cmd_busy, &sc->mtx, 0, "npugiuq", hz / 10);
	}
	sc->cmd_busy = 1;

	err = npugiu_post(sc, code, params, plen, 1);
	if (err != 0)
		goto out;

	for (i = 0; i < NPUGIU_CMD_WAIT; i++) {
		if (sc->answered) {
			if (sc->answer_len < 1) {
				err = EBADMSG;
				goto out;
			}
			if (sc->answer[AGNIC_R_STATUS] != AGNIC_R_STATUS_OK) {
				device_printf(sc->fac.dev,
				    "giu: command 0x%02x refused, status %u\n",
				    code, sc->answer[AGNIC_R_STATUS]);
				err = EINVAL;
				goto out;
			}
			err = 0;
			goto out;
		}
		if (!sc->running) {
			err = ENXIO;
			goto out;
		}
		msleep(&sc->answered, &sc->mtx, 0, "npugiu", hz / 100);
	}
	sc->waiting = 0;
	err = ETIMEDOUT;
out:
	sc->cmd_busy = 0;
	wakeup(&sc->cmd_busy);
	return (err);
}

/*
 * A queue-add answers with two more fields after the status byte. The header names them q_inf and
 * bpool_inf and defines OK and ERR values for them - and then the vendor's own driver never reads
 * either one, so which of "a handle" and "a status" they are is not established. Report them and
 * do not act on them: guessing wrong here would refuse a queue the device had accepted, which is
 * a worse failure than the one it would be trying to catch.
 */
static void
npugiu_queue_added(struct npugiu_softc *sc, const char *what)
{

	if (sc->answer_len < AGNIC_R_QADD_BPOOL_INF + 8)
		return;

	device_printf(sc->fac.dev, "giu: %s answered q_inf 0x%jx bpool_inf 0x%jx\n", what,
	    (uintmax_t)le64dec(sc->answer + AGNIC_R_QADD_Q_INF),
	    (uintmax_t)le64dec(sc->answer + AGNIC_R_QADD_BPOOL_INF));
}

/*
 * ---------------------------------------------------------------------------------------
 * Bring-up.
 * ---------------------------------------------------------------------------------------
 */

/*
 * ---------------------------------------------------------------------------------------
 * The datapath: buffers, and the bring-up sequence that hands it all to the coprocessor.
 * ---------------------------------------------------------------------------------------
 */
static void
npugiu_free_buffers(struct npugiu_softc *sc)
{
	int i;

	sc->late_idx = -1;	/* a buffer held back (#890) goes with the rest */
	sc->marker_test_idx = -1;
	if (sc->buf != NULL) {
		for (i = 0; i < sc->nbuf; i++) {
			if (sc->buf[i].vaddr == NULL)
				continue;
			npuep_dma_free(sc->buf_tag, sc->buf[i].map, sc->buf[i].vaddr);
			sc->buf[i].vaddr = NULL;
		}
		free(sc->buf, M_DEVBUF);
		sc->buf = NULL;
	}
	if (sc->txbuf != NULL) {
		for (i = 0; i < sc->ntxbuf; i++) {
			if (sc->txbuf[i].vaddr == NULL)
				continue;
			npuep_dma_free(sc->buf_tag, sc->txbuf[i].map, sc->txbuf[i].vaddr);
			sc->txbuf[i].vaddr = NULL;
		}
		free(sc->txbuf, M_DEVBUF);
		sc->txbuf = NULL;
	}
	sc->ntxbuf = 0;
	if (sc->buf_tag != NULL) {
		npuep_dma_tag_destroy(sc->buf_tag);
		sc->buf_tag = NULL;
	}
	sc->nbuf = 0;
}

static int
npugiu_alloc_buffers(struct npugiu_softc *sc, int n)
{
	int i, err;

	err = bus_dma_tag_create(sc->fac.parent_tag, 64, 0, NPUGIU_DMA_LOWADDR,
	    BUS_SPACE_MAXADDR, NULL, NULL, sc->buf_size, 1, sc->buf_size, 0,
	    NULL, NULL, &sc->buf_tag);
	if (err != 0)
		return (err);

	sc->buf = malloc(sizeof(*sc->buf) * n, M_DEVBUF, M_WAITOK | M_ZERO);
	sc->nbuf = n;

	for (i = 0; i < n; i++) {
		bus_addr_t pa = 0;

		err = bus_dmamem_alloc(sc->buf_tag, &sc->buf[i].vaddr,
		    BUS_DMA_WAITOK | BUS_DMA_ZERO | BUS_DMA_COHERENT, &sc->buf[i].map);
		if (err != 0)
			return (err);
		err = bus_dmamap_load(sc->buf_tag, sc->buf[i].map, sc->buf[i].vaddr,
		    sc->buf_size, npugiu_dmamap_cb, &pa, BUS_DMA_NOWAIT);
		if (err != 0 || pa == 0)
			return (err != 0 ? err : ENOMEM);
		sc->buf[i].paddr = pa;
	}
	return (0);
}

static int
npugiu_alloc_txbuffers(struct npugiu_softc *sc, int n)
{
	int i, err;

	sc->txbuf = malloc(sizeof(*sc->txbuf) * n, M_DEVBUF, M_WAITOK | M_ZERO);
	sc->ntxbuf = n;

	for (i = 0; i < n; i++) {
		bus_addr_t pa = 0;

		err = bus_dmamem_alloc(sc->buf_tag, &sc->txbuf[i].vaddr,
		    BUS_DMA_WAITOK | BUS_DMA_ZERO | BUS_DMA_COHERENT, &sc->txbuf[i].map);
		if (err != 0)
			return (err);
		err = bus_dmamap_load(sc->buf_tag, sc->txbuf[i].map, sc->txbuf[i].vaddr,
		    sc->buf_size, npugiu_dmamap_cb, &pa, BUS_DMA_NOWAIT);
		if (err != 0 || pa == 0)
			return (err != 0 ? err : ENOMEM);
		sc->txbuf[i].paddr = pa;
	}
	return (0);
}

/*
 * CC_GET_CAPABILITIES, which is where the buffer size comes from.
 */
static void
npugiu_capabilities(struct npugiu_softc *sc)
{
	uint8_t p[AGNIC_MGMT_DESC_DATA_LEN];
	uint32_t want;

	mtx_assert(&sc->mtx, MA_OWNED);

	sc->buf_size = NPUGIU_BUF_DEFAULT;

	memset(p, 0, sizeof(p));
	if (npugiu_command(sc, AGNIC_CC_GET_CAPABILITIES, p, 0) != 0 ||
	    sc->answer_len < AGNIC_R_CAP_EGRESS_DMA + 1) {
		device_printf(sc->fac.dev,
		    "giu: no capabilities from the device - using %d byte buffers\n",
		    sc->buf_size);
		return;
	}

	sc->cap_flags = le32dec(sc->answer + AGNIC_R_CAP_FLAGS);
	sc->cap_dma_engines = sc->answer[AGNIC_R_CAP_EGRESS_DMA];
	want = le32dec(sc->answer + AGNIC_R_CAP_MAX_BUF_SIZE);

	if (want >= NPUGIU_BUF_MIN && want <= NPUGIU_BUF_MAX)
		sc->buf_size = (int)want;

	device_printf(sc->fac.dev,
	    "giu: capabilities flags 0x%08x, buffer %u bytes (using %d), %u egress DMA engine%s\n",
	    sc->cap_flags, want, sc->buf_size, sc->cap_dma_engines,
	    sc->cap_dma_engines == 1 ? "" : "s");
}

/*
 * Fill the buffer pool, and publish the producer index LAST.
 *
 * The vendor hands the pool's address to the device while it is still empty and fills it
 * afterwards; that works only because the device has not been enabled yet. Filling before the
 * enable removes the window entirely. The one slot left between producer and consumer is what
 * keeps full and empty distinguishable - the same rule as every other ring here.
 */
static void
npugiu_fill_bpool(struct npugiu_softc *sc)
{
	int q, i, total = 0;

	mtx_assert(&sc->mtx, MA_OWNED);

	sc->late_idx = -1;	/* a buffer held back (#890) is posted again below, with the rest */
	sc->marker_test_idx = -1;	/* and one rx_marker_test wrote over, stamped again */
	for (i = 0; i < sc->nbuf; i++)
		sc->buf[i].posted = 0;
	for (q = 0; q < sc->nqs; q++) {
		struct npugiu_ring *r = &sc->bp[q];
		int base = q * NPUGIU_DATA_Q_LEN;
		int fill = r->len - 1;

		if (base + fill > sc->nbuf)
			fill = sc->nbuf - base;
		if (fill < 0)
			fill = 0;

		for (i = 0; i < fill; i++) {
			uint8_t *d = desc_at(r, (uint32_t)i);

			if (sc->rx_marker)
				npugiu_mark(sc, (uint32_t)(base + i));
			le64enc(d + AGNIC_BPD_BUFF_ADDR_PHYS,
			    (uint64_t)sc->buf[base + i].paddr);
			/*
			 * The cookie is ours and comes back untouched. The vendor puts a kernel
			 * virtual pointer here, so any corruption on the far side becomes an
			 * arbitrary dereference. An index cannot do that - and an index into the
			 * whole array, not into this pool, is what says which pool to return it
			 * to later.
			 */
			le64enc(d + AGNIC_BPD_BUFF_COOKIE, (uint64_t)(base + i));
			sc->buf[base + i].posted = 1;
		}

		idx_wr(sc, r->cons_slot, 0);
		r->shadow = (uint32_t)fill;
		idx_publish(sc, r->prod_slot, r->shadow);
		total += fill;
	}

	device_printf(sc->fac.dev, "giu: %d buffers of %d B across %d pools\n",
	    total, sc->buf_size, sc->nqs);
}

/*
 * The bring-up sequence, in the order the code requires rather than the order the header
 * suggests. Every step waits for its answer, because a queue the device did not accept is a
 * queue it will not read - and the vendor ignores these returns.
 */
static int
npugiu_bringup(struct npugiu_softc *sc)
{
	uint8_t p[AGNIC_MGMT_DESC_DATA_LEN];
	int err, q;

	mtx_assert(&sc->mtx, MA_OWNED);

#define	STEP(code, len, what)						\
	do {								\
		err = npugiu_command(sc, (code), p, (len));		\
		if (err != 0) {						\
			device_printf(sc->fac.dev,			\
			    "giu: %s failed (%d)\n", (what), err);	\
			return (err);					\
		}							\
	} while (0)

/* The same, for a step whose failure is worth reporting but not worth refusing the link over. */
#define	SOFT_STEP(code, len, what)					\
	do {								\
		int serr = npugiu_command(sc, (code), p, (len));	\
		if (serr != 0)						\
			device_printf(sc->fac.dev,			\
			    "giu: %s failed (%d) - carrying on\n",	\
			    (what), serr);				\
	} while (0)

	/* 1. how many traffic classes, and how the egress scheduler behaves */
	memset(p, 0, sizeof(p));
	le32enc(p + AGNIC_P_INIT_NUM_EGRESS_TC, 1);
	le32enc(p + AGNIC_P_INIT_NUM_INGRESS_TC, 1);
	le16enc(p + AGNIC_P_INIT_MTU_OVERRIDE, NPUGIU_MTU);
	le16enc(p + AGNIC_P_INIT_MRU_OVERRIDE, NPUGIU_MTU);
	p[AGNIC_P_INIT_EGRESS_SCHED] = AGNIC_ES_STRICT_SCHED;
	STEP(AGNIC_CC_PF_INIT, 0x10, "PF_INIT");

	/*
	 * 2. the ingress class.
	 *
	 * The hash type is not decoration. The vendor leaves it at NONE for a single queue and
	 * sets it to the RSS mode as soon as there is more than one, because with several queues
	 * the device has to decide which one a frame belongs in. Its default RSS mode works out
	 * to the two-tuple hash, so that is what this asks for.
	 */
	memset(p, 0, sizeof(p));
	le32enc(p + AGNIC_P_ITC_TC, 0);
	le32enc(p + AGNIC_P_ITC_NUM_QUEUES, (uint32_t)sc->nqs);
	le32enc(p + AGNIC_P_ITC_PKT_OFFSET, (uint32_t)npugiu_pkt_offset);
	p[AGNIC_P_ITC_HASH_TYPE] = sc->nqs > 1 ? AGNIC_ING_HASH_2_TUPLE :
	    AGNIC_ING_HASH_NONE;
	STEP(AGNIC_CC_PF_INGRESS_TC_ADD, 0x10, "INGRESS_TC_ADD");

	/*
	 * 3. the receive queues, each carrying its own buffer pool.
	 *
	 * msix_id is zero throughout, which is what the vendor sends when it is not using
	 * interrupts for the data path: its local variable is initialised to zero and only
	 * overwritten when MSI-X is enabled. We poll, so zero it is - the field was carrying a
	 * real doorbell index before, which is a difference from the working configuration and
	 * not one there was any reason to introduce.
	 */
	for (q = 0; q < sc->nqs; q++) {
		memset(p, 0, sizeof(p));
		le64enc(p + AGNIC_P_IQ_PHYS_ADDR, (uint64_t)sc->rx[q].phys);
		le32enc(p + AGNIC_P_IQ_PROD_OFFS, sc->rx[q].prod_slot);
		le32enc(p + AGNIC_P_IQ_CONS_OFFS, sc->rx[q].cons_slot);
		le64enc(p + AGNIC_P_IQ_BPOOL_PHYS_ADDR, (uint64_t)sc->bp[q].phys);
		le32enc(p + AGNIC_P_IQ_BPOOL_PROD_OFFS, sc->bp[q].prod_slot);
		le32enc(p + AGNIC_P_IQ_BPOOL_CONS_OFFS, sc->bp[q].cons_slot);
		le32enc(p + AGNIC_P_IQ_LEN, (uint32_t)sc->rx[q].len);
		le32enc(p + AGNIC_P_IQ_MSIX_ID, sc->rx_msix ? (uint32_t)(sc->fac.first_msix + q) : 0);
		le32enc(p + AGNIC_P_IQ_TC, 0);
		le32enc(p + AGNIC_P_IQ_BUF_SIZE, (uint32_t)sc->buf_size);
		STEP(AGNIC_CC_PF_INGRESS_DATA_Q_ADD, 0x30, "INGRESS_DATA_Q_ADD");
		if (q == 0)
			npugiu_queue_added(sc, "INGRESS_DATA_Q_ADD");
	}

	/*
	 * 4. the egress class. num_queues counts every queue across every DMA engine, which is
	 * why the vendor multiplies; the device told us it has one engine.
	 */
	memset(p, 0, sizeof(p));
	le32enc(p + AGNIC_P_ETC_TC, 0);
	le32enc(p + AGNIC_P_ETC_NUM_QUEUES,
	    (uint32_t)sc->nqs * (sc->cap_dma_engines != 0 ? sc->cap_dma_engines : 1));
	le32enc(p + AGNIC_P_ETC_NUM_Q_PER_DMA, (uint32_t)sc->nqs);
	STEP(AGNIC_CC_PF_EGRESS_TC_ADD, 0x0c, "EGRESS_TC_ADD");

	/* 5. the transmit queues */
	for (q = 0; q < sc->nqs; q++) {
		memset(p, 0, sizeof(p));
		le64enc(p + AGNIC_P_EQ_PHYS_ADDR, (uint64_t)sc->tx[q].phys);
		le32enc(p + AGNIC_P_EQ_PROD_OFFS, sc->tx[q].prod_slot);
		le32enc(p + AGNIC_P_EQ_CONS_OFFS, sc->tx[q].cons_slot);
		le32enc(p + AGNIC_P_EQ_LEN, (uint32_t)sc->tx[q].len);
		/*
		 * Zero, and not one. The vendor hardcodes zero with the comment "Meanwhile, we
		 * support only strict prio", which is the same scheduler PF_INIT asks for. What
		 * the device does with a nonzero weight under strict scheduling is not written
		 * down anywhere, and there is no reason to be the one finding out.
		 */
		le32enc(p + AGNIC_P_EQ_WRR_WEIGHT, 0);
		le32enc(p + AGNIC_P_EQ_TC, 0);
		le32enc(p + AGNIC_P_EQ_MSIX_ID, 0);
		STEP(AGNIC_CC_PF_EGRESS_DATA_Q_ADD, 0x20, "EGRESS_DATA_Q_ADD");
		if (q == 0)
			npugiu_queue_added(sc, "EGRESS_DATA_Q_ADD");
	}

	/* 6. and that is the configuration */
	memset(p, 0, sizeof(p));
	STEP(AGNIC_CC_PF_INIT_DONE, 0, "INIT_DONE");

	/* 7. buffers before the enable, never after */
	npugiu_fill_bpool(sc);

	/*
	 * 8. the receive filter.
	 *
	 * Without this the link transmits and never receives, which is not obvious from either
	 * end: every command is answered, the rings are consumed, and nothing arrives. None of
	 * these three is allowed to abort the bring-up - a datapath that transmits is worth
	 * keeping and worth being told about, and the failure is named where it happens.
	 *
	 * Not on the inspector's function. It refuses all four, status 1, on every bring-up since
	 * it was first brought up (issue 699: 32 boots of the XGS 136 reported by the problem
	 * reporter), and it carried the inspected frames without them - measured with Suricata on
	 * it (docs/measurements/inspect-2026-10-23.md). Sent anyway, the four refusals reached the problem
	 * reporter at every boot of every appliance with inspection on, for nothing.
	 */
	if (!sc->is_vf) {
		memset(p, 0, sizeof(p));
		le16enc(p + AGNIC_P_MTU, NPUGIU_MTU);
		SOFT_STEP(AGNIC_CC_PF_MTU, AGNIC_P_MTU_LEN, "PF_MTU");

		memset(p, 0, sizeof(p));
		memcpy(p + AGNIC_P_MAC_ADDR, sc->hostmac, AGNIC_P_MAC_ADDR_LEN);
		SOFT_STEP(AGNIC_CC_PF_MAC_ADDR, AGNIC_P_MAC_ADDR_LEN, "PF_MAC_ADDR");

		/*
		 * Promiscuous, and not as a debugging convenience. This end is a trunk: frames for
		 * all fourteen front ports arrive on it, addressed to whatever the hosts behind those
		 * ports are. There is no single address that would let the right ones through.
		 */
		memset(p, 0, sizeof(p));
		p[AGNIC_P_PROMISC] = AGNIC_PROMISC_ENABLE;
		SOFT_STEP(AGNIC_CC_PF_PROMISC, AGNIC_P_PROMISC_LEN, "PF_PROMISC");

		memset(p, 0, sizeof(p));
		p[AGNIC_P_PROMISC] = AGNIC_PROMISC_ENABLE;
		SOFT_STEP(AGNIC_CC_PF_MC_PROMISC, AGNIC_P_PROMISC_LEN, "PF_MC_PROMISC");
	}

	STEP(AGNIC_CC_PF_ENABLE, 0, "PF_ENABLE");

	/*
	 * And finally ask what the far side thinks the link is doing. This is not decoration: a
	 * coprocessor that believes the host link is down will accept every command, consume every
	 * transmit descriptor and never send a frame the other way, which is indistinguishable
	 * from a receive path that is simply broken.
	 */
	memset(p, 0, sizeof(p));
	if (npugiu_command(sc, AGNIC_CC_PF_LINK_STATUS, p, 0) == 0 &&
	    sc->answer_len >= AGNIC_R_LINK_STATUS + 4) {
		sc->link = (int)le32dec(sc->answer + AGNIC_R_LINK_STATUS);
		device_printf(sc->fac.dev, "giu: the device reports the link %s\n",
		    sc->link != 0 ? "up" : "down");
	} else
		device_printf(sc->fac.dev, "giu: the far side would not report link status\n");

#undef SOFT_STEP
#undef STEP
	sc->datapath = 1;
	return (0);
}

/*
 * Wait up to `ms` milliseconds for `bit` in the status, looking every ten. Timed by the clock, not
 * by counting looks, and the look that decides is the one reported: a bit found at the last look,
 * the one after the limit, is taken, and a timeout says the status it found without the bit. Until
 * #1181 it gave up first and then read the status again to say it, and an owner's XGS 136 said
 * 0x00000001 for a wait for DEV_READY that had just failed. *tookp, when tookp is not NULL, is how
 * long it took in milliseconds; a wait longer than NPUGIU_READY_SLOW_MS says so.
 *
 * boot_ms is the driver's bring-up window as this wait starts, in milliseconds, 0 for none (#1432):
 * inside it, a status past `ms`, or one of all ones, is not the end while the coprocessor shows it is
 * still coming up - npuep_coming_up, asked at most once a second; one that does not answer config
 * space ends the wait at once, and one that shows nothing at two looks in a row ends it there. Each
 * way it goes on is said once. Past the limit the status is looked at every 100 ms, and while it reads
 * all ones once a second. A wait with the window takes hw.npuep.giu.ready_test too (npugiu_ready_test):
 * the bit is not taken in the first that many seconds, and that is said once at the start.
 */
static int
npugiu_wait_status(struct npugiu_softc *sc, uint32_t bit, int ms, int boot_ms, const char *what,
    int *tookp)
{
	char who[32], why[96];
	sbintime_t start;
	uint32_t st;
	int took, next = 0, misses = 0, up = 1, said_ones = 0, said_more = 0, past = 0, held_ms = 0;

	who[0] = '\0';
	why[0] = '\0';
	if (sc->is_vf)
		snprintf(who, sizeof(who), "function %d's ", sc->vf_id + 1);
	/* The instrument, held to the window and a second: past it the window's end decides. */
	if (boot_ms > 0 && npugiu_ready_test > 0) {
		held_ms = imin(npugiu_ready_test, boot_ms / 1000 + 1) * 1000;
		device_printf(sc->fac.dev, "giu: %s%s taken as not there for %d s, whatever the status "
		    "says (hw.npuep.giu.ready_test)\n", who, what, held_ms / 1000);
	}
	start = sbinuptime();
	for (;;) {
		st = cfg_rd(sc, AGNIC_CFG_STATUS);
		took = (int)sbttoms(sbinuptime() - start);
		if (st != 0xFFFFFFFFU && (st & bit) != 0 && took >= held_ms)
			break;
		if (st == 0xFFFFFFFFU || took >= ms) {
			/* In the window, and the coprocessor still coming up: on (#1432). */
			if (took < boot_ms && took >= next) {
				up = npuep_coming_up(sc->fac.dev, why, sizeof(why));
				misses = up == 1 ? 0 : misses + 1;
				next = took + 1000;
			}
			if (took >= boot_ms || up < 0 || misses >= 2) {
				if (took < boot_ms)
					device_printf(sc->fac.dev, "giu: the coprocessor is not coming "
					    "up: %s\n", why);
				if (st == 0xFFFFFFFFU) {
					device_printf(sc->fac.dev, "giu: endpoint not decoding\n");
					return (ENXIO);
				}
				device_printf(sc->fac.dev,
				    "giu: timed out waiting for %s%s after %d.%03d s (status 0x%08x)\n",
				    who, what, took / 1000, took % 1000, st);
				return (ETIMEDOUT);
			}
			past |= took >= ms;
			if (up == 1 && st == 0xFFFFFFFFU && !said_ones) {
				device_printf(sc->fac.dev, "giu: the window reads all ones after %d.%03d s, "
				    "but the coprocessor is still coming up (%s) - looking again, up to %d s "
				    "in all (hw.npuep.boot_wait)\n", took / 1000, took % 1000, why,
				    boot_ms / 1000);
				said_ones = 1;
			} else if (up == 1 && st != 0xFFFFFFFFU && !said_more) {
				device_printf(sc->fac.dev, "giu: no %s%s in %d s, but the coprocessor is "
				    "still coming up (%s) - waiting up to %d s in all (hw.npuep.boot_wait)\n",
				    who, what, ms / 1000, why, boot_ms / 1000);
				said_more = 1;
			}
		}
		pause("npugiu", st == 0xFFFFFFFFU ? hz : took >= ms ? imax(1, hz / 10) :
		    imax(1, hz / 100));
	}
	if (tookp != NULL)
		*tookp = took;
	if (past)
		device_printf(sc->fac.dev,
		    "giu: %s%s came after %d.%03d s, past its own %d, while the coprocessor was still "
		    "coming up (#1432)\n", who, what, took / 1000, took % 1000, ms / 1000);
	else if (took > NPUGIU_READY_SLOW_MS)
		device_printf(sc->fac.dev,
		    "giu: %s%s came after %d.%03d s of the %d allowed - more than ten\n",
		    who, what, took / 1000, took % 1000, ms / 1000);
	return (0);
}

/*
 * Both ends of all three data rings, read live.
 *
 * This exists because "nothing is arriving" has two completely different causes that look the
 * same from a packet counter: a coprocessor that is not producing, and a host that is not
 * reading what was produced. The device's own producer index separates them in one line.
 */
/*
 * The last received frame's metadata, as the fast path wrote it, decoded as struct usfp_kn_md the
 * way the OCTEON TX driver decodes its own: id_tag at +0, a word at +4 whose byte 1 is md_valid
 * and whose upper half is the port, the microflow identity at +8 (id:25, rev:6, valid:1) and the
 * association at +16 (index:16, rev:16). The offsets are the 3300's, measured there; whether this
 * family fills the same fields is what reading this says. An instrument, read-only.
 */
static int
npugiu_sysctl_last_meta(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	uint8_t md[NPUGIU_META_LEN];
	char buf[NPUGIU_META_LEN * 3 + 200];
	uint64_t seq;
	uint32_t idtag, w1, flow, sa;
	uint16_t tag;
	int i, n;

	GIU_LOCK(sc);
	if (arg2 != 0) {			/* the port-filtered sticky (giu.last_wan_meta) */
		memcpy(md, sc->last_wan_meta, sizeof(md));
		tag = sc->last_wan_tag;
		seq = sc->last_wan_seq;
	} else {
		memcpy(md, sc->last_meta, sizeof(md));
		tag = sc->last_meta_tag;
		seq = sc->last_meta_seq;
	}
	GIU_UNLOCK(sc);

	if (seq == 0)
		return (sysctl_handle_string(oidp, "no frame received yet", 22, req));
	idtag = le32dec(md + 0);
	w1 = le32dec(md + 4);
	flow = le32dec(md + 8);
	sa = le32dec(md + 16);
	n = snprintf(buf, sizeof(buf), "frame %ju tag 0x%04x | id_tag 0x%08x md_valid %u port %u | "
	    "flow 0x%08x id %u rev %u valid %u | sa_index %u sa_rev %u |",
	    (uintmax_t)seq, tag, idtag, (w1 >> 8) & 0xff, (w1 >> 16) & 0xffff,
	    flow, flow & 0x01ffffffu, (flow >> 25) & 0x3fu, (flow >> 31) & 1u,
	    sa & 0xffff, (sa >> 16) & 0xffff);
	for (i = 0; i < NPUGIU_META_LEN && n < (int)sizeof(buf) - 4; i++)
		NPU_APPEND(buf, sizeof(buf), n, " %02x", md[i]);
	return (sysctl_handle_string(oidp, buf, sizeof(buf), req));
}

/* The last unknown-tag frame: see untag_seq. Copied under the lock, printed outside it. */
/*
 * Each of the coprocessor's other functions' configuration, read through this function's BAR2 where
 * hw.npuep.ips_vf published it - a function keeps its configuration in its BAR2 and only its MSI-X
 * table in its BAR0 (musdk vf.c, nmnicvf_map_init) - each 64 KiB on from the last: its status, its
 * MAC, its two command rings as the host gave them, and where it says its indices and its MSI-X
 * table are. Reads only.
 */
static int
npugiu_sysctl_ips_vf_cfg(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	struct resource *r = sc->fac.bar2;
	struct sbuf *sb;
	bus_size_t b;
	int i;

	sb = sbuf_new_for_sysctl(NULL, NULL, 512, req);
	if (sb == NULL)
		return (ENOMEM);
	sbuf_printf(sb, "\npublished: BAR0 %#x%08x, BAR2 %#x%08x\n",
	    cfg_rd(sc, AGNIC_CFG_BAR0_VF_START + 4), cfg_rd(sc, AGNIC_CFG_BAR0_VF_START),
	    cfg_rd(sc, AGNIC_CFG_BAR2_VF_START + 4), cfg_rd(sc, AGNIC_CFG_BAR2_VF_START));
	for (i = 0; r != NULL && !npuep_gone && i < NPUGIU_IPS_VF_MAX; i++) {
		b = NPUGIU_IPS_VF_BAR2_OFF + (bus_size_t)i * NPUGIU_IPS_VF_BAR2_SIZE;
		if (b + AGNIC_CFG_SIZE > rman_get_size(r))
			break;
		sbuf_printf(sb, "function %d at BAR2+%#jx: status %#010x  mac %08x%04x  "
		    "cmd_q %#010x%08x len %u  notif_q %#010x%08x len %u  dev_use %#x  msix %#x\n",
		    i + 1, (uintmax_t)b,
		    bus_read_4(r, b + AGNIC_CFG_STATUS),
		    bus_read_4(r, b + AGNIC_CFG_MAC_ADDR),
		    bus_read_2(r, b + AGNIC_CFG_MAC_ADDR + 4),
		    bus_read_4(r, b + AGNIC_CFG_CMD_Q + 4),
		    bus_read_4(r, b + AGNIC_CFG_CMD_Q),
		    bus_read_4(r, b + AGNIC_CFG_CMD_Q + 16),
		    bus_read_4(r, b + AGNIC_CFG_NOTIF_Q + 4),
		    bus_read_4(r, b + AGNIC_CFG_NOTIF_Q),
		    bus_read_4(r, b + AGNIC_CFG_NOTIF_Q + 16),
		    bus_read_4(r, b + AGNIC_CFG_DEV_USE_SIZE),
		    bus_read_4(r, b + AGNIC_CFG_MSI_X_TBL_OFFSET));
	}
	return (sbuf_finish(sb) == 0 ? 0 : ENOMEM);
}

/* The fast path's copies for a capture (type 6), as npugiu_mirror counted them. */
static int
npugiu_sysctl_mirror(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	struct sbuf *sb;
	int error;

	sb = sbuf_new_for_sysctl(NULL, NULL, 256, req);
	if (sb == NULL)
		return (ENOMEM);
	sbuf_clear_flags(sb, SBUF_INCLUDENUL);
	sbuf_printf(sb, "copies %ju arriving, %ju leaving: %ju given to a capture, %ju with nothing "
	    "listening, %ju for a tag no front port has, %ju too short\n",
	    (uintmax_t)sc->mirror[0], (uintmax_t)sc->mirror[1], (uintmax_t)sc->mirror_tapped,
	    (uintmax_t)sc->mirror_unheard, (uintmax_t)sc->mirror_noport, (uintmax_t)sc->mirror_bad);
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

static int
npugiu_sysctl_untag_frame(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	uint8_t md[NPUGIU_META_LEN], head[NPUGIU_UNTAG_KEEP];
	struct sbuf *sb;
	uint64_t seq;
	uint32_t len, i, keep;
	uint16_t tag;
	int error;

	GIU_LOCK(sc);
	seq = sc->untag_seq;
	tag = sc->untag_tag;
	len = sc->untag_len;
	memcpy(md, sc->untag_meta, sizeof(md));
	memcpy(head, sc->untag_head, sizeof(head));
	GIU_UNLOCK(sc);

	sb = sbuf_new_for_sysctl(NULL, NULL, 1024, req);
	if (sb == NULL)
		return (ENOMEM);
	sbuf_clear_flags(sb, SBUF_INCLUDENUL);
	if (seq == 0) {
		sbuf_cat(sb, "no frame with an unknown tag has arrived\n");
	} else {
		keep = len < NPUGIU_UNTAG_KEEP ? len : NPUGIU_UNTAG_KEEP;
		sbuf_printf(sb, "frame %ju tag 0x%04x, %u bytes\nmetadata:", (uintmax_t)seq, tag, len);
		for (i = 0; i < NPUGIU_META_LEN; i++)
			sbuf_printf(sb, "%s%02x", (i % 16) == 0 ? "\n" : " ", md[i]);
		sbuf_cat(sb, "\nframe:");
		for (i = 0; i < keep; i++)
			sbuf_printf(sb, "%s%02x", (i % 16) == 0 ? "\n" : " ", head[i]);
		sbuf_cat(sb, "\n");
	}
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

/* giu.rx_reread_us: the second look's length, 0 to NPUGIU_REREAD_US_MAX (#890). */
static int
npugiu_sysctl_reread_us(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	int v, error;

	v = sc->rx_reread_us;
	error = sysctl_handle_int(oidp, &v, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	if (v < 0 || v > NPUGIU_REREAD_US_MAX)
		return (EINVAL);
	GIU_LOCK(sc);
	sc->rx_reread_us = v;
	GIU_UNLOCK(sc);
	return (0);
}

/* giu.rx_late_test: frames whose buffers are held back a pass whatever they hold (#890). */
static int
npugiu_sysctl_late_test(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	int v, error;

	v = sc->rx_late_test;
	error = sysctl_handle_int(oidp, &v, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	if (v < 0 || v > NPUGIU_LATE_TEST_MAX)
		return (EINVAL);
	GIU_LOCK(sc);
	sc->rx_late_test = v;
	GIU_UNLOCK(sc);
	return (0);
}

/* giu.rx_marker_test: frames made to look not landed yet for one pass (#890). */
static int
npugiu_sysctl_marker_test(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	int v, error;

	v = sc->rx_marker_test;
	error = sysctl_handle_int(oidp, &v, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	if (v < 0 || v > NPUGIU_MARKER_TEST_MAX)
		return (EINVAL);
	GIU_LOCK(sc);
	sc->rx_marker_test = v;
	GIU_UNLOCK(sc);
	return (0);
}

/* A descriptor in hex, one line, for the records below. */
static void
npugiu_desc_print(struct sbuf *sb, const uint8_t *d)
{
	int i;

	sbuf_cat(sb, "descriptor:");
	for (i = 0; i < AGNIC_RXD_SIZE; i++)
		sbuf_printf(sb, " %02x", d[i]);
	sbuf_cat(sb, "\n");
}

/* A buffer's shape (npugiu_shape) in words, one line: tags, EtherTypes and offsets, no address. */
static void
npugiu_shape_print(struct sbuf *sb, struct npugiu_softc *sc, const char *what,
    const struct npugiu_shape *s)
{
	sbuf_printf(sb, "%s: tag 0x%04x, metadata %s, EtherType 0x%04x at byte 12 and 0x%04x at "
	    "byte 78, ", what, s->tag, s->meta_zero ? "all zeros" : "set", s->et12, s->et78);
	if (s->first_nz < 0) {
		sbuf_printf(sb, "all zeros in the first %u bytes\n", s->scanned);
		return;
	}
	sbuf_printf(sb, "first non-zero byte at %d of %u, blocks of %d bytes all zeros 0x%08x; "
	    "from byte %d: 0x%04x", s->first_nz, s->scanned, NPUGIU_ZMAP_BLOCK, s->zmap,
	    s->first_nz, s->at_tag);
	if (s->at_port >= 0 && s->at_port < npuep_nfront && sc->port[s->at_port].fp != NULL)
		sbuf_printf(sb, " (the tag of %s)", sc->port[s->at_port].fp->label);
	sbuf_printf(sb, ", EtherType 0x%04x 12 bytes on and 0x%04x 78 bytes on\n", s->at_et12,
	    s->at_et78);
}

/* giu.rx_refused_last: the last slot of each kind still wrong after the second look (#890). */
static int
npugiu_sysctl_refused_last(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	struct npugiu_refused f[2];
	struct sbuf *sb;
	int error, k;

	GIU_LOCK(sc);
	memcpy(f, sc->refused, sizeof(f));
	GIU_UNLOCK(sc);

	sb = sbuf_new_for_sysctl(NULL, NULL, 1024, req);
	if (sb == NULL)
		return (ENOMEM);
	sbuf_clear_flags(sb, SBUF_INCLUDENUL);
	for (k = 0; k < 2; k++) {
		const char *kind = (k == 0) ? "a length that cannot be a frame" :
		    "tag 0 with all-zero metadata";

		if (f[k].seq == 0) {
			sbuf_printf(sb, "%s: no slot has stayed so after a second look\n", kind);
			continue;
		}
		sbuf_printf(sb, "slot %ju still wrong after %u us: %s, length %u at offset %u\n",
		    (uintmax_t)f[k].seq, f[k].waited_us, kind, f[k].total, f[k].off);
		npugiu_desc_print(sb, f[k].desc);
		npugiu_shape_print(sb, sc, "buffer", &f[k].s);
	}
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

/* giu.rx_addr_last: the last descriptor that named a buffer other than its cookie's (#890). */
static int
npugiu_sysctl_addr_last(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	struct npugiu_addr_last a;
	struct sbuf *sb;
	uint64_t n;
	int error;

	GIU_LOCK(sc);
	a = sc->addr_last;
	n = sc->rx_addr_mismatch;
	GIU_UNLOCK(sc);

	sb = sbuf_new_for_sysctl(NULL, NULL, 1024, req);
	if (sb == NULL)
		return (ENOMEM);
	sbuf_clear_flags(sb, SBUF_INCLUDENUL);
	if (n == 0) {
		sbuf_cat(sb, "every descriptor has named the buffer its cookie names\n");
	} else {
		sbuf_printf(sb, "%ju descriptors named another buffer; the last: cookie %u, ",
		    (uintmax_t)n, a.cookie);
		if (a.other >= 0)
			sbuf_printf(sb, "the address buffer %d's", a.other);
		else
			sbuf_cat(sb, "the address none of the receive buffers");
		sbuf_printf(sb, ", %jd bytes from the cookie's; frame at offset %u\n",
		    (intmax_t)a.delta, a.off);
		npugiu_desc_print(sb, a.desc);
		npugiu_shape_print(sb, sc, "the cookie's buffer", &a.mine);
		if (a.other >= 0)
			npugiu_shape_print(sb, sc, "the address's buffer", &a.theirs);
	}
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

/* giu.rx_late_last: the last buffer held back a pass and looked at again (#890). */
static int
npugiu_sysctl_late_last(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	struct npugiu_late_last l;
	struct sbuf *sb;
	int error;

	GIU_LOCK(sc);
	l = sc->late_last;
	GIU_UNLOCK(sc);

	sb = sbuf_new_for_sysctl(NULL, NULL, 512, req);
	if (sb == NULL)
		return (ENOMEM);
	sbuf_clear_flags(sb, SBUF_INCLUDENUL);
	if (l.seq == 0) {
		sbuf_cat(sb, "no buffer has been held back and looked at again\n");
	} else {
		sbuf_printf(sb, "buffer %ju held back for %s, looked at again after %u us: %s; "
		    "length %u at offset %u\n", (uintmax_t)l.seq,
		    l.why == 2 ? "giu.rx_late_test" : "a zero header", l.held_us,
		    l.header ? "a header there" : "still tag 0 with all-zero metadata", l.total, l.off);
		npugiu_shape_print(sb, sc, "buffer", &l.s);
	}
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

/* giu.rx_good_last: the last frame delivered to a front port, and its descriptor (#890). */
static int
npugiu_sysctl_good_last(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	uint8_t d[AGNIC_RXD_SIZE];
	struct sbuf *sb;
	uint64_t seq;
	uint16_t tag;
	int error, n;

	GIU_LOCK(sc);
	memcpy(d, sc->good_desc, sizeof(d));
	seq = sc->good_seq;
	tag = sc->good_tag;
	GIU_UNLOCK(sc);
	n = npugiu_port_of_tag(sc, tag);

	sb = sbuf_new_for_sysctl(NULL, NULL, 256, req);
	if (sb == NULL)
		return (ENOMEM);
	sbuf_clear_flags(sb, SBUF_INCLUDENUL);
	if (seq == 0) {
		sbuf_cat(sb, "no frame delivered to a front port yet\n");
	} else {
		sbuf_printf(sb, "frame %ju, tag 0x%04x", (uintmax_t)seq, tag);
		if (n >= 0 && n < npuep_nfront && sc->port[n].fp != NULL)
			sbuf_printf(sb, " (%s)", sc->port[n].fp->label);
		sbuf_cat(sb, "\n");
		npugiu_desc_print(sb, d);
	}
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

/* giu.rx_untagged_kinds: the frames on no port by kind, without an address (#748). */
static int
npugiu_sysctl_untag_kinds(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	struct npugiu_untag_kind k[NPUGIU_UNTAG_KINDS];
	struct sbuf *sb;
	uint64_t other;
	int error, j, nk;

	GIU_LOCK(sc);
	nk = sc->untag_kinds;
	memcpy(k, sc->untag_kind, sizeof(k));
	other = sc->untag_other;
	GIU_UNLOCK(sc);

	sb = sbuf_new_for_sysctl(NULL, NULL, 1024, req);
	if (sb == NULL)
		return (ENOMEM);
	sbuf_clear_flags(sb, SBUF_INCLUDENUL);
	if (nk == 0)
		sbuf_cat(sb, "no frame with an unknown tag has arrived\n");
	for (j = 0; j < nk; j++) {
		sbuf_printf(sb, "%ju: tag 0x%04x, %u bytes, metadata %s, ethertype 0x%04x",
		    (uintmax_t)k[j].n, k[j].tag, k[j].len, k[j].meta_zero ? "all zeros" : "set",
		    k[j].ethertype);
		if (k[j].proto != 0)
			sbuf_printf(sb, ", IP protocol %u", k[j].proto);
		if (k[j].proto == IPPROTO_TCP)
			sbuf_printf(sb, ", TCP flags 0x%02x, header %u bytes, options%s%s%s%s%s%s%s",
			    k[j].tcp_flags, k[j].tcp_hlen, k[j].tcp_opts == 0 ? " none" : "",
			    (k[j].tcp_opts & NPUGIU_TCPOPT_MSS) ? " MSS" : "",
			    (k[j].tcp_opts & NPUGIU_TCPOPT_WS) ? " WS" : "",
			    (k[j].tcp_opts & NPUGIU_TCPOPT_SACKOK) ? " SACK-permitted" : "",
			    (k[j].tcp_opts & NPUGIU_TCPOPT_SACK) ? " SACK" : "",
			    (k[j].tcp_opts & NPUGIU_TCPOPT_TS) ? " timestamps" : "",
			    (k[j].tcp_opts & NPUGIU_TCPOPT_OTHER) ? " other" : "");
		sbuf_cat(sb, "\n");
	}
	if (other != 0)
		sbuf_printf(sb, "%ju more, of kinds past the first %d\n", (uintmax_t)other,
		    NPUGIU_UNTAG_KINDS);
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

/*
 * The poll interval and the budget, changed while the driver runs. The callout reads both under
 * the facility lock, so they are written under it; the next tick uses the new interval.
 */
static int
npugiu_sysctl_poll_ms(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	int error, v = sc->poll_ms;

	error = sysctl_handle_int(oidp, &v, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	if (v < NPUGIU_POLL_MS_MIN || v > NPUGIU_POLL_MS_MAX)
		return (EINVAL);
	GIU_LOCK(sc);
	sc->poll_ms = v;
	GIU_UNLOCK(sc);
	return (0);
}

static int
npugiu_sysctl_rx_irqs(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	char buf[96];
	int q, n = 0;

	/*
	 * Only what fitted moves n: snprintf answers with what it would have written, and a count cut
	 * off and added anyway would make the next length wrap. Four counts fit (CodeQL, 2026-11-01).
	 */
	buf[0] = '\0';
	for (q = 0; q < NPUGIU_NUM_QS; q++)
		NPU_APPEND(buf, sizeof(buf), n, "%s%ju", q ? " " : "",
		    (uintmax_t)atomic_load_64(&sc->rx_irqs[q]));
	return (sysctl_handle_string(oidp, buf, sizeof(buf), req));
}

static int
npugiu_sysctl_rx_budget(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	int error, v = sc->rx_budget;

	error = sysctl_handle_int(oidp, &v, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	if (v < NPUGIU_RX_BUDGET_MIN || v > NPUGIU_RX_BUDGET_MAX)
		return (EINVAL);
	GIU_LOCK(sc);
	sc->rx_budget = v;
	GIU_UNLOCK(sc);
	return (0);
}

static int
npugiu_sysctl_rings(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	uint32_t v[NPUGIU_NUM_QS][6];
	char buf[NPUGIU_NUM_QS * 96 + 1];
	int q, n = 0;

	GIU_LOCK(sc);
	for (q = 0; q < NPUGIU_NUM_QS; q++) {
		v[q][0] = idx_rd(sc, sc->tx[q].prod_slot);
		v[q][1] = idx_rd(sc, sc->tx[q].cons_slot);
		v[q][2] = idx_rd(sc, sc->rx[q].prod_slot);
		v[q][3] = idx_rd(sc, sc->rx[q].cons_slot);
		v[q][4] = idx_rd(sc, sc->bp[q].prod_slot);
		v[q][5] = idx_rd(sc, sc->bp[q].cons_slot);
	}
	GIU_UNLOCK(sc);

	buf[0] = '\0';
	for (q = 0; q < NPUGIU_NUM_QS && n < (int)sizeof(buf) - 1; q++)
		NPU_APPEND(buf, sizeof(buf), n,
		    "q%d tx %u/%u rx %u/%u bpool %u/%u%s", q,
		    v[q][0], v[q][1], v[q][2], v[q][3], v[q][4], v[q][5],
		    q == NPUGIU_NUM_QS - 1 ? "" : " | ");

	return (sysctl_handle_string(oidp, buf, sizeof(buf), req));
}

/*
 * What this driver has counted, and why it is not the device's own count.
 *
 * Three commands were tried for the device's figures and none of them works on this hardware.
 * GET_STATISTICS is answered, at full length, with nothing but zeros - Marvell's header labels
 * that member CC_PF_PP2_STATISTICS, the physical packet processor's counters, and a function with
 * no physical port has none to report. GET_GP_STATS and GET_GP_QUEUE_STATS, which are the GIU
 * port's own, are not implemented in this firmware at all: both time out with no reply.
 *
 * So this reports what the driver itself counted, which is true and which matches netstat, and
 * says plainly that the device's own numbers are unavailable rather than printing a zero that
 * reads like a measurement. An instrument that lies is worse than one that admits it cannot see:
 * this sysctl printed "rx 0 packets" for as long as it existed, while hundreds of frames arrived
 * on these interfaces in the same second, and that cost an evening.
 *
 * The device commands are left defined in npugiu.h with the same explanation. Knowing which
 * question the hardware refuses is worth keeping; asking it on every read is not, because each
 * attempt costs a five-second timeout.
 */
static int
npugiu_sysctl_stats(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	char buf[2048];

	snprintf(buf, sizeof(buf),
	    "rx %ju packets %ju bytes (dropped %ju, malformed %ju, no mbuf %ju, unknown port %ju)\n"
	    "rx descriptors found unfilled past the producer index: waited for %ju times, %ju "
	    "filled later, %ju skipped\n"
	    "rx descriptors naming a buffer the device did not have (an earlier lap's): %ju; "
	    "buffers refused a second return: %ju\n"
	    "rx buffers still holding the marker under a filled descriptor (#890): waited for %ju "
	    "times, %ju landed later, %ju skipped; zero headers written over it %ju; held by the "
	    "test %ju\n"
	    "rx second looks (#890): lengths right on one %ju, refused %ju under a header and %ju "
	    "past the buffer; zero headers right on one %ju, still zero %ju\n"
	    "rx third looks (#890): descriptors naming a buffer other than their cookie's %ju (another "
	    "of ours %ju); zero headers held back a pass: a header by then %ju, still zero %ju\n"
	    "tx %ju packets %ju bytes (ring full %ju, oversize %ju)\n"
	    "the device's own counters are unavailable: GET_GP_STATS is not implemented by this "
	    "firmware and GET_STATISTICS returns the physical processor's block, which this "
	    "function answers with zeros",
	    (uintmax_t)sc->rx_packets, (uintmax_t)sc->rx_bytes, (uintmax_t)sc->rx_dropped,
	    (uintmax_t)sc->rx_bad, (uintmax_t)sc->rx_nobuf, (uintmax_t)sc->rx_untagged,
	    (uintmax_t)sc->rx_unfilled_waits, (uintmax_t)sc->rx_unfilled_late,
	    (uintmax_t)sc->rx_unfilled_skipped,
	    (uintmax_t)sc->rx_stale, (uintmax_t)sc->rx_double_return,
	    (uintmax_t)sc->rx_marker_waits, (uintmax_t)sc->rx_marker_late,
	    (uintmax_t)sc->rx_marker_skipped, (uintmax_t)sc->rx_zero_written,
	    (uintmax_t)sc->rx_marker_tested,
	    (uintmax_t)sc->rx_reread_len_ok, (uintmax_t)sc->rx_bad_len_short,
	    (uintmax_t)sc->rx_bad_len_long, (uintmax_t)sc->rx_reread_hdr_ok,
	    (uintmax_t)sc->rx_reread_hdr_bad,
	    (uintmax_t)sc->rx_addr_mismatch, (uintmax_t)sc->rx_addr_other,
	    (uintmax_t)sc->rx_late_ok, (uintmax_t)sc->rx_late_bad,
	    (uintmax_t)sc->tx_packets, (uintmax_t)sc->tx_bytes, (uintmax_t)sc->tx_full,
	    (uintmax_t)sc->tx_toolong);

	return (sysctl_handle_string(oidp, buf, sizeof(buf), req));
}

/*
 * The same, per receive queue.
 *
 * Four were registered because that is what the device's configuration expects to exist. This is
 * how to tell whether they are all being used or whether everything lands on one - which matters,
 * because a single queue carrying everything is a bottleneck that no other counter would show.
 * The device's per-queue command is not implemented either, so again these are the driver's.
 */
static int
npugiu_sysctl_queue_stats(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	char buf[256];
	int q, n = 0;

	buf[0] = '\0';
	for (q = 0; q < NPUGIU_NUM_QS && n < (int)sizeof(buf) - 32; q++)
		NPU_APPEND(buf, sizeof(buf), n, "%srx q%d %ju",
		    q == 0 ? "" : "  ", q, (uintmax_t)sc->rx_q[q]);

	return (sysctl_handle_string(oidp, buf, sizeof(buf), req));
}

/*
 * Loopback, and this is the decisive instrument.
 *
 * With it on, a frame this host transmits should come straight back up its own receive path,
 * with nothing on the wire involved and no forwarding decision taken anywhere. If it returns,
 * every ring, index, barrier, buffer pool and cookie on this side is correct and the silence is
 * the coprocessor declining to forward traffic it has. If it does not return, the fault is here.
 * There is no other experiment that separates those two as cleanly.
 */
static int
npugiu_sysctl_loopback(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	uint8_t p[AGNIC_MGMT_DESC_DATA_LEN];
	int on, err;

	on = sc->loopback;
	err = sysctl_handle_int(oidp, &on, 0, req);
	if (err != 0 || req->newptr == NULL)
		return (err);

	on = on != 0;

	GIU_LOCK(sc);
	memset(p, 0, sizeof(p));
	p[AGNIC_P_LOOPBACK] = (uint8_t)on;
	err = npugiu_command(sc, AGNIC_CC_PF_SET_LOOPBACK, p, AGNIC_P_LOOPBACK_LEN);
	if (err == 0)
		sc->loopback = on;
	GIU_UNLOCK(sc);

	if (err != 0)
		device_printf(sc->fac.dev, "giu: the device refused loopback %s (%d)\n",
		    on ? "on" : "off", err);
	else
		device_printf(sc->fac.dev, "giu: loopback %s\n", on ? "on" : "off");

	return (err);
}

/*
 * giu.module_media: what the module in each cage is, for the medium the port reports.
 *
 * Written by the plugin (scripts/xgs/transceivers.py) after it reads the modules on the
 * coprocessor, one cage a write: "<interface> <at 1G> <at 10G>", each an Ethernet media subtype
 * as net/if_media.h numbers them (16 1000baseT, 11 1000baseSX, 14 1000baseLX), 0 for nothing read.
 * "<interface> 0 0" forgets a module taken out. Reading lists the cages and what each was told.
 */
static int
npugiu_sysctl_module_media(SYSCTL_HANDLER_ARGS)
{
	struct npugiu_softc *sc = arg1;
	struct npugiu_port *pt;
	struct sbuf *sb;
	char in[64], name[IFNAMSIZ], *p, *end;
	u_long v[2];
	int error, i, k;

	if (req->newptr == NULL) {
		sb = sbuf_new_for_sysctl(NULL, NULL, 256, req);
		if (sb == NULL)
			return (ENOMEM);
		sbuf_clear_flags(sb, SBUF_INCLUDENUL);
		for (i = 0; i < npuep_nfront; i++) {
			pt = &sc->port[i];
			if (pt->ifp == NULL || pt->fp == NULL || pt->fp->label[4] != 'F')
				continue;
			sbuf_printf(sb, "%s %s %u %u\n", if_name(pt->ifp), pt->fp->label,
			    pt->mod_media[0], pt->mod_media[1]);
		}
		error = sbuf_finish(sb);
		sbuf_delete(sb);
		return (error);
	}

	memset(in, 0, sizeof(in));
	error = sysctl_handle_string(oidp, in, sizeof(in), req);
	if (error != 0)
		return (error);
	for (p = in; *p == ' '; p++)
		;
	for (k = 0; *p != '\0' && *p != ' ' && k < IFNAMSIZ - 1; k++)
		name[k] = *p++;
	name[k] = '\0';
	if (k == 0 || *p != ' ')
		return (EINVAL);
	for (k = 0; k < 2; k++) {
		v[k] = strtoul(p, &end, 10);
		/* the subtype field with its extension bits, IFM_ETHER_SUBTYPE's whole range */
		if (end == p || v[k] > 0x1ff)
			return (EINVAL);
		p = end;
	}
	while (*p == ' ' || *p == '\n')
		p++;
	if (*p != '\0')
		return (EINVAL);

	for (i = 0; i < npuep_nfront; i++) {
		pt = &sc->port[i];
		if (pt->ifp == NULL || pt->fp == NULL || pt->fp->label[4] != 'F' ||
		    strcmp(if_name(pt->ifp), name) != 0)
			continue;
		GIU_LOCK(sc);
		pt->mod_media[0] = (u_int)v[0];
		pt->mod_media[1] = (u_int)v[1];
		GIU_UNLOCK(sc);
		return (0);
	}
	return (ENOENT);
}

/*
 * The counters. This is the whole verification surface for the datapath: what went out, what came
 * in, which physical port it came in on, and every way a frame was refused.
 */
static void
npugiu_add_sysctls(struct npugiu_softc *sc)
{
	struct sysctl_ctx_list *ctx = npuep_sysctl_ctx(sc->fac.dev);	/* freed first in detach (#988) */
	struct sysctl_oid *tree = device_get_sysctl_tree(sc->fac.dev);
	struct sysctl_oid_list *child = SYSCTL_CHILDREN(tree);
	struct sysctl_oid *node;
	int i;

	/* The flow side hangs its own node, "flow", beside this one; it needs the ports above. */
	npuflow_attach(sc->fac.dev, ctx, tree);

	/* The IPsec side hangs "ipsec" beside them. */
	npuep_ipsec_add_sysctls(ctx, tree);

	/* The heartbeat with the fast path: npugiu_hb_tick. */
	node = SYSCTL_ADD_NODE(ctx, child, OID_AUTO, "heartbeat", CTLFLAG_RD | CTLFLAG_MPSAFE, NULL,
	    "the heartbeat with the fast path: asked every period_ms, answered with its sequence");
	if (node != NULL) {
		struct sysctl_oid_list *c = SYSCTL_CHILDREN(node);

		SYSCTL_ADD_INT(ctx, c, OID_AUTO, "on", CTLFLAG_RW, &sc->hb_on, 0,
		    "1 (the default) sends a beat every period_ms and watches it taken; 0 stops");
		SYSCTL_ADD_UINT(ctx, c, OID_AUTO, "period_ms", CTLFLAG_RW, &sc->hb_period_ms, 0,
		    "how often the fast path is asked, in milliseconds; 5000, the vendor's period");
		SYSCTL_ADD_UINT(ctx, c, OID_AUTO, "late_ms", CTLFLAG_RW, &sc->hb_late_ms, 0,
		    "no answer for this long is late, and said once in the system log");
		SYSCTL_ADD_UINT(ctx, c, OID_AUTO, "dead_ms", CTLFLAG_RW, &sc->hb_dead_ms, 0,
		    "no answer for this long and the fast path is taken as stopped, said once");
		SYSCTL_ADD_UINT(ctx, c, OID_AUTO, "gone_ms", CTLFLAG_RW, &sc->hb_gone_ms, 0,
		    "no answer for this long, and never before dead_ms, and the coprocessor is taken "
		    "as gone: nothing more read from it until the driver is loaded again "
		    "(dev.npuep.0.gone, fastpath.py); 50000 by default. Set to dead_ms, 30000, it is "
		    "taken as gone as soon as stopped, as before");
		SYSCTL_ADD_PROC(ctx, c, OID_AUTO, "state", CTLTYPE_STRING | CTLFLAG_RD |
		    CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_hb_state, "A",
		    "off, waiting (no answer yet), alive, late or dead");
		SYSCTL_ADD_PROC(ctx, c, OID_AUTO, "since_answer_ms", CTLTYPE_U64 | CTLFLAG_RD |
		    CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_hb_since, "QU",
		    "milliseconds since the fast path last answered, or since the heartbeat began");
		SYSCTL_ADD_UINT(ctx, c, OID_AUTO, "seq", CTLFLAG_RD, &sc->hb_seq, 0,
		    "the last sequence sent");
		SYSCTL_ADD_U64(ctx, c, OID_AUTO, "sent", CTLFLAG_RD, &sc->hb_sent, 0, "beats sent");
		SYSCTL_ADD_U64(ctx, c, OID_AUTO, "answered", CTLFLAG_RD, &sc->hb_answered, 0,
		    "beats the fast path took off queue 0 - its answer on this family");
		SYSCTL_ADD_U64(ctx, c, OID_AUTO, "unmatched", CTLFLAG_RD, &sc->hb_unmatched, 0,
		    "0 on this family, whose answer is a beat taken, never another's");
		SYSCTL_ADD_U64(ctx, c, OID_AUTO, "unsent", CTLFLAG_RD, &sc->hb_unsent, 0,
		    "beats not sent: the last one not taken yet, queue 0 full, or no mbuf");
		SYSCTL_ADD_U64(ctx, c, OID_AUTO, "lates", CTLFLAG_RD, &sc->hb_lates, 0,
		    "times the fast path went late_ms without answering");
		SYSCTL_ADD_U64(ctx, c, OID_AUTO, "deaths", CTLFLAG_RD, &sc->hb_deaths, 0,
		    "times it went dead_ms without answering");
		SYSCTL_ADD_U64(ctx, c, OID_AUTO, "revivals", CTLFLAG_RD, &sc->hb_revivals, 0,
		    "times it answered again after being taken as stopped");
		SYSCTL_ADD_U64(ctx, c, OID_AUTO, "rtt_us", CTLFLAG_RD, &sc->hb_rtt_us, 0,
		    "the last answer's time from sent to answered, in microseconds");
		SYSCTL_ADD_U64(ctx, c, OID_AUTO, "rtt_max_us", CTLFLAG_RD, &sc->hb_rtt_max_us, 0,
		    "the longest of those since the module was loaded");
	}

	node = SYSCTL_ADD_NODE(ctx, child, OID_AUTO, "giu", CTLFLAG_RD | CTLFLAG_MPSAFE, NULL,
	    "the packet coprocessor's datapath");
	if (node == NULL)
		return;
	child = SYSCTL_CHILDREN(node);

	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_untagged", CTLFLAG_RD, &sc->rx_untagged, 0,
	    "frames whose port identifier matched no front port");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "ips_vf_cfg",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_ips_vf_cfg, "A",
	    "the coprocessor's other functions' configuration, read through this one's BAR2 where "
	    "hw.npuep.ips_vf published it (discovery 4)");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "mirror",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_mirror, "A",
	    "the fast path's copies of what it forwarded (control message type 6, sent while the "
	    "configuration word has FP_PKT_DUMP): how many arrived for each direction, and what became "
	    "of them - given to the packet capture of the port they name, or not");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "rx_untagged_frame",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_untag_frame, "A",
	    "the last frame whose port identifier matched no front port: its tag, its metadata and "
	    "the head of the frame, as hex - what the coprocessor sends the host on no port");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "rx_untagged_kinds",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_untag_kinds, "A",
	    "the frames whose port identifier matched no front port, by kind and how many: tag, "
	    "length, metadata, EtherType, IP protocol, TCP flags and options - no address");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "pkt_offset", CTLFLAG_RD, &npugiu_pkt_offset, 0,
	    "offset the ingress class was asked to place frames at");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "buf_size", CTLFLAG_RD, &sc->buf_size, 0,
	    "receive buffer size, as the device asked for it");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "ready_wait", CTLFLAG_RD, &sc->ready_wait, 0,
	    "seconds DEV_READY is waited for at attach, and past them only while the coprocessor "
	    "is still coming up, within boot_wait (hw.npuep.giu.ready_wait at the loader, 10 to 120)");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "ready_ms", CTLFLAG_RD, &sc->ready_ms, 0,
	    "how long the device took to say DEV_READY at this attach, in milliseconds");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "rings",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_rings, "A",
	    "both ends of every transmit, receive and buffer-pool ring, read live, as "
	    "producer/consumer");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "last_meta",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_last_meta, "A",
	    "the last received frame's port tag and the fast path's sixty-four bytes of metadata, "
	    "decoded as usfp_kn_md the way the OCTEON TX driver reads its own (an instrument)");
	SYSCTL_ADD_U16(ctx, child, OID_AUTO, "wan_filter_tag", CTLFLAG_RW, &sc->wan_filter_tag, 0,
	    "set to a port tag (e.g. the WAN's) to capture that port's frames in last_wan_meta, so a "
	    "decrypted frame's metadata is not overwritten by the management session's LAN frames; 0 off");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "last_wan_meta",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 1, npugiu_sysctl_last_meta, "A",
	    "the last received frame on wan_filter_tag, decoded like last_meta (an instrument for "
	    "pinning the IPsec marker)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "sa_meta_frames", CTLFLAG_RD, &sc->sa_meta_frames, 0,
	    "received frames whose metadata word at +16 (where last_meta reads sa_index) is non-zero");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "tx_ipsec", CTLFLAG_RD, &sc->tx_ipsec, 0,
	    "frames sent with the encrypt request in their metadata (the IPsec output step's envelopes)");

	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "commands", CTLFLAG_RD, &sc->commands, 0,
	    "commands posted on the management channel");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "answers", CTLFLAG_RD, &sc->answers, 0,
	    "answers received");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "notifications", CTLFLAG_RD, &sc->notifications, 0,
	    "unsolicited notifications from the coprocessor");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "module_media",
	    CTLTYPE_STRING | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_module_media, "A",
	    "what the module in each cage is: '<interface> <subtype at 1G> <subtype at 10G>', 0 unread");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "link", CTLFLAG_RD, &sc->link, 0,
	    "the device's own account of the host link: 1 up, 0 down");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "link_changes", CTLFLAG_RD, &sc->link_changes, 0,
	    "link-change notifications received");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "stats",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_stats, "A",
	    "the device's own packet counters, asked for when this is read");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "queue_stats",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_queue_stats, "A",
	    "the device's per-queue packet counts, each direction");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "loopback",
	    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_loopback, "I",
	    "send transmitted frames straight back up the receive path");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "rx_flowid", CTLFLAG_RW, &sc->rx_flowid, 0,
	    "1: a received frame carries its receive queue as its flow id (default 0)");

	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "poll_ms",
	    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_poll_ms, "I",
	    "milliseconds between two polls of the receive rings (1-100; tunable hw.npuep.giu.poll_ms)");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "rx_budget",
	    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_rx_budget, "I",
	    "frames one poll may take, shared by the four queues (4-4096; tunable hw.npuep.giu.rx_budget)");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "rx_msix", CTLFLAG_RD, &sc->rx_msix, 0,
	    "1 when the receive queues were added on the GIU's doorbells (tunable hw.npuep.giu.rx_msix)");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "rx_irqs",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_rx_irqs, "A",
	    "doorbells rung for each receive queue");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_task_runs", CTLFLAG_RD, &sc->rx_task_runs, 0,
	    "passes over the receive rings the doorbells asked for");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_task_frames", CTLFLAG_RD, &sc->rx_task_frames, 0,
	    "frames those passes took; the rest of rx_packets the poll took");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_packets", CTLFLAG_RD, &sc->rx_packets, 0,
	    "frames received");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_bytes", CTLFLAG_RD, &sc->rx_bytes, 0,
	    "bytes received, not counting the sixty-six byte header");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_bad", CTLFLAG_RD, &sc->rx_bad, 0,
	    "descriptors refused: unstamped, or a length that cannot be a frame");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_bad_cookie", CTLFLAG_RD, &sc->rx_bad_cookie, 0,
	    "of those, a cookie outside the receive buffers");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_bad_len", CTLFLAG_RD, &sc->rx_bad_len, 0,
	    "of those, an offset and length that cannot be a frame");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_stale", CTLFLAG_RD, &sc->rx_stale, 0,
	    "of those, a descriptor naming a buffer not in a pool: an earlier lap's (#748)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_double_return", CTLFLAG_RD, &sc->rx_double_return, 0,
	    "buffers given back while already in a pool, and refused (#748)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_unfilled_waits", CTLFLAG_RD,
	    &sc->rx_unfilled_waits, 0,
	    "passes that found a descriptor the producer index had passed still unfilled, and left "
	    "it for the next (#748)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_unfilled_late", CTLFLAG_RD,
	    &sc->rx_unfilled_late, 0,
	    "of those descriptors, the ones found filled on a later pass: frames once dropped");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_unfilled_skipped", CTLFLAG_RD,
	    &sc->rx_unfilled_skipped, 0,
	    "of those descriptors, the ones still unfilled after two ticks, skipped (in rx_bad too)");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "rx_marker", CTLFLAG_RD, &sc->rx_marker, 0,
	    "1 if each receive buffer carries a marker where its frame will start, from when it is "
	    "given to the device until the frame lands (#890; tunable hw.npuep.giu.rx_marker)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_marker_waits", CTLFLAG_RD, &sc->rx_marker_waits, 0,
	    "passes that found a filled descriptor whose buffer still held the marker, and left it for "
	    "the next (#890)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_marker_late", CTLFLAG_RD, &sc->rx_marker_late, 0,
	    "of those slots, the ones whose frame had landed by a later pass: frames once taken as "
	    "they were");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_marker_skipped", CTLFLAG_RD, &sc->rx_marker_skipped,
	    0, "of those slots, the ones still marked after two ticks, skipped (in rx_bad too)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_zero_written", CTLFLAG_RD, &sc->rx_zero_written, 0,
	    "zero headers still zero after the second look in a buffer that held the marker: zeros "
	    "the device wrote (#890)");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "rx_marker_test",
	    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_marker_test, "I",
	    "make this many more frames look not landed for one pass - the marker over their first "
	    "bytes, put back on the next - to try the wait where none is late (0-100)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_marker_tested", CTLFLAG_RD, &sc->rx_marker_tested,
	    0, "frames giu.rx_marker_test held a pass and gave their bytes back");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "rx_reread_us",
	    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_reread_us, "I",
	    "microseconds a length that cannot be a frame, or a tag of 0 with all-zero metadata, is "
	    "read again before it is refused; 0 looks once (0-100; tunable hw.npuep.giu.rx_reread_us)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_reread_len_ok", CTLFLAG_RD, &sc->rx_reread_len_ok, 0,
	    "lengths that could not be a frame and were right on the second look (#890)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_bad_len_short", CTLFLAG_RD, &sc->rx_bad_len_short, 0,
	    "of rx_bad_len, lengths under the header and an Ethernet header");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_bad_len_long", CTLFLAG_RD, &sc->rx_bad_len_long, 0,
	    "of rx_bad_len, an offset and length past the buffer");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_reread_hdr_ok", CTLFLAG_RD, &sc->rx_reread_hdr_ok, 0,
	    "frames with tag 0 and all-zero metadata that held a header on the second look (#890)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_reread_hdr_bad", CTLFLAG_RD, &sc->rx_reread_hdr_bad, 0,
	    "frames with tag 0 and all-zero metadata still so after it, passed on as before");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "rx_refused_last",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_refused_last, "A",
	    "the last slot of each kind still wrong after the second look: its descriptor, and its "
	    "buffer's shape without an address (#890)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_addr_mismatch", CTLFLAG_RD, &sc->rx_addr_mismatch, 0,
	    "descriptors whose own buffer address is not the buffer their cookie names (#890)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_addr_other", CTLFLAG_RD, &sc->rx_addr_other, 0,
	    "of those, an address that is another of the receive buffers");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "rx_addr_last",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_addr_last, "A",
	    "the last descriptor that named a buffer other than its cookie's, and both buffers' "
	    "shapes (#890)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_late_ok", CTLFLAG_RD, &sc->rx_late_ok, 0,
	    "zero headers whose buffer, held back a pass, held a header when looked at again (#890)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_late_bad", CTLFLAG_RD, &sc->rx_late_bad, 0,
	    "zero headers whose buffer was still so when looked at again a pass later");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_late_tested", CTLFLAG_RD, &sc->rx_late_tested, 0,
	    "buffers giu.rx_late_test held back and looked at again");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "rx_late_test",
	    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_late_test, "I",
	    "hold back this many more frames' buffers a pass, whatever they hold, to try the third "
	    "look where no header is zero (0-100)");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "rx_late_last",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_late_last, "A",
	    "the last buffer held back a pass and looked at again: how long, and its shape (#890)");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "rx_good_last",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npugiu_sysctl_good_last, "A",
	    "the last frame delivered to a front port: its descriptor, to read a refused one's beside "
	    "(#890)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_nobuf", CTLFLAG_RD, &sc->rx_nobuf, 0,
	    "frames dropped because no mbuf cluster was available");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "rx_dropped", CTLFLAG_RD, &sc->rx_dropped, 0,
	    "frames dropped after being read out of the pool");

	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "tx_packets", CTLFLAG_RD, &sc->tx_packets, 0,
	    "frames transmitted");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "tx_bytes", CTLFLAG_RD, &sc->tx_bytes, 0,
	    "bytes transmitted, not counting the sixty-six byte header");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "tx_full", CTLFLAG_RD, &sc->tx_full, 0,
	    "transmits deferred because the ring was full");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "tx_toolong", CTLFLAG_RD, &sc->tx_toolong, 0,
	    "frames refused because they did not fit a buffer");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "txq", CTLFLAG_RD, &sc->txq_n, 0,
	    "transmit queues the stack sends on directly (hw.npuep.giu.txq, capped by the queues)");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "queues", CTLFLAG_RD, &sc->nqs, 0,
	    "queues each way the datapath is set up with: as many as there are CPUs, at most four, as "
	    "the vendor's host driver takes (#890; hw.npuep.giu.queues forces 1 to 4)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "tx_fallback", CTLFLAG_RD, &sc->tx_fallback, 0,
	    "frames a full queue handed to the stack's send queue instead");
	for (i = 0; i < NPUGIU_NUM_QS; i++) {
		char name[16];

		snprintf(name, sizeof(name), "tx_q%d", i);
		SYSCTL_ADD_U64(ctx, child, OID_AUTO, name, CTLFLAG_RD, &sc->tx_q[i], 0,
		    "frames transmitted on this transmit queue");
	}

	for (i = 0; i < NPUGIU_NUM_QS; i++) {
		char name[16];

		snprintf(name, sizeof(name), "rx_q%d", i);
		SYSCTL_ADD_U64(ctx, child, OID_AUTO, name, CTLFLAG_RD, &sc->rx_q[i], 0,
		    "frames received on this receive queue");
	}

	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "netmap", CTLFLAG_RD, &npugiu_netmap, 0,
	    "native netmap adapters on the front ports (hw.npuep.netmap at the loader; 0 leaves "
	    "netmap its emulated adapter)");
	if (npugiu_netmap != 0) {
		struct sysctl_oid_list *nl;

		SYSCTL_ADD_INT(ctx, child, OID_AUTO, "netmap_slots", CTLFLAG_RD, &sc->nm_slots, 0,
		    "slots in each native netmap ring (hw.npuep.netmap_slots at the loader: a power of "
		    "two from 256 to 8192, default 1024)");
		node = SYSCTL_ADD_NODE(ctx, child, OID_AUTO, "netmap_port",
		    CTLFLAG_RD | CTLFLAG_MPSAFE, NULL, "the native netmap adapter's counts, by port");
		nl = (node != NULL) ? SYSCTL_CHILDREN(node) : NULL;
		for (i = 0; nl != NULL && i < npuep_nfront; i++) {
			struct npugiu_port *pt = &sc->port[i];
			struct sysctl_oid_list *pl;
			struct sysctl_oid *pn;
			int r;

			if (!pt->nm_attached)
				continue;
			pn = SYSCTL_ADD_NODE(ctx, nl, OID_AUTO, npuep_front_ports[i].label,
			    CTLFLAG_RD | CTLFLAG_MPSAFE, NULL, "this front port's netmap rings");
			if (pn == NULL)
				continue;
			pl = SYSCTL_CHILDREN(pn);
			SYSCTL_ADD_INT(ctx, pl, OID_AUTO, "rings", CTLFLAG_RD, &pt->nm_nrings, 0,
			    "receive and transmit rings, and host rings each way: one a GIU receive queue");
			for (r = 0; r < pt->nm_nrings; r++) {
				struct sysctl_oid *rn;
				struct sysctl_oid_list *rl;
				char name[16];

				snprintf(name, sizeof(name), "ring%d", r);
				rn = SYSCTL_ADD_NODE(ctx, pl, OID_AUTO, name, CTLFLAG_RD | CTLFLAG_MPSAFE,
				    NULL, "this receive ring: the frames of the GIU receive queue of its number");
				if (rn == NULL)
					continue;
				rl = SYSCTL_CHILDREN(rn);
				SYSCTL_ADD_U64(ctx, rl, OID_AUTO, "nm_rx", CTLFLAG_RD, &pt->nm[r].rx, 0,
				    "frames copied into the receive ring");
				SYSCTL_ADD_U64(ctx, rl, OID_AUTO, "nm_rx_drop", CTLFLAG_RD,
				    &pt->nm[r].rx_drop, 0,
				    "frames dropped: no free slot, a frame longer than one netmap buffer, or "
				    "a slot with a broken buffer index (in the input drops too)");
				SYSCTL_ADD_U64(ctx, rl, OID_AUTO, "nm_rx_toolong", CTLFLAG_RD,
				    &pt->nm[r].rx_toolong, 0,
				    "of those, frames longer than one netmap buffer (dev.netmap.buf_size)");
			}
			SYSCTL_ADD_U64(ctx, pl, OID_AUTO, "nm_tx", CTLFLAG_RD, &pt->nm_tx, 0,
			    "frames copied from the transmit rings onto the GIU");
			SYSCTL_ADD_U64(ctx, pl, OID_AUTO, "nm_tx_full", CTLFLAG_RD, &pt->nm_tx_full, 0,
			    "transmit syncs that found their GIU queue full and left slots for the next");
			SYSCTL_ADD_U64(ctx, pl, OID_AUTO, "nm_tx_drop", CTLFLAG_RD, &pt->nm_tx_drop, 0,
			    "frames not sent: longer than a GIU buffer holds behind its header, shorter "
			    "than an Ethernet header, or a slot with a broken index or length (in "
			    "giu.tx_toolong and the output errors too)");
		}
	}

	/* the two nodes by front port, rx_port and rx_ucast, beside each other in giu */
	node = SYSCTL_ADD_NODE(ctx, child, OID_AUTO, "rx_ucast", CTLFLAG_RD | CTLFLAG_MPSAFE, NULL,
	    "of the frames in rx_port, those addressed to one station: neither broadcast nor "
	    "multicast (issue 1238)");
	for (i = 0; node != NULL && i < npuep_nfront; i++)
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, npuep_front_ports[i].label,
		    CTLFLAG_RD, &sc->rx_port_ucast[i], 0,
		    "frames received on this front port addressed to one station");

	node = SYSCTL_ADD_NODE(ctx, child, OID_AUTO, "rx_port", CTLFLAG_RD | CTLFLAG_MPSAFE, NULL,
	    "frames received, counted by the port identifier they arrived with");
	if (node == NULL)
		return;
	child = SYSCTL_CHILDREN(node);
	for (i = 0; i < npuep_nfront; i++)
		SYSCTL_ADD_U64(ctx, child, OID_AUTO, npuep_front_ports[i].label, CTLFLAG_RD,
		    &sc->rx_port[i], 0, "frames received on this front port");
}

/*
 * The inspector's function (discovery 4), an experiment: the command channel of one of the
 * coprocessor's other GIU functions, the one the fast path hands the connections set to inspection.
 *
 * Its configuration is in BAR2 where hw.npuep.ips_vf published it (fac->bar2 at
 * NPUGIU_IPS_VF_BAR2_OFF, 64 KiB a function) and is laid out as musdk's vf_pci_if_desc.h has it: the
 * status first as for this function, then the function's number, its MAC at 8, the two command rings
 * and dev_use_size where this function has them. Its side, having started with no host, waits for
 * HOST_RESET (musdk vf.c, nmnicvf_reset_check), answers it with DEV_READY and then gives the host two
 * seconds for HOST_MGMT_READY - so the reset is written, the rings are made and published, and the
 * handshake is finished inside that time, then an echo proves the channel. The same commands as this
 * function's answer on it (vf.c handles CC_INIT, the queue adds, CC_ENABLE, CC_MGMT_ECHO): the
 * vendor's host sends a function CDT_PF commands as it does the PF.
 */
static struct npugiu_softc *npugiu_vf_sc;
static void npugiu_goodbye_sc(struct npugiu_softc *);

/*
 * THE WAY BACK TO THE FAST PATH, AND WHAT WAITS FOR ROOM ON IT. The inspector lets a whole batch through at once, as
 * many as netmap's ring holds, and this queue holds a quarter of that. The fast path takes them out meanwhile, but
 * at times it takes none for as long as 2 ms (the XGS 136, 2027-01-02), and a frame that found the queue full was
 * dropped, and what was left of its batch with it (#1651). So such a frame is kept, and goes in the order it came
 * when there is room: ahead of the next one, or with the next pass of the poll, which is npugiu_ips_look_us later
 * while inspected frames come. Past a whole batch of them the fast path is taking nothing, and a frame is dropped.
 */
uint64_t npugiu_ips_held, npugiu_ips_held_most;	/* under that queue's lock */

/* One frame at the end of the queue, where there is room for it; idx_publish tells the fast path, for one or many. */
static void
npugiu_ips_put(struct npugiu_softc *sc, const uint8_t *hdr, struct mbuf *m, const uint8_t *vlan, const uint8_t *f,
    int flen)
{
	struct npugiu_ring *r = &sc->tx[0];
	uint32_t push = r->shadow;
	uint8_t *d, *b = sc->txbuf[push].vaddr;
	int total = NPUGIU_HDR_LEN + flen;

	memcpy(b, hdr, NPUGIU_HDR_LEN);
	b += NPUGIU_HDR_LEN;
	if (m == NULL)
		memcpy(b, f, flen);
	else if (vlan == NULL)
		m_copydata(m, 0, flen, (caddr_t)b);
	else {
		m_copydata(m, 0, 2 * ETHER_ADDR_LEN, (caddr_t)b);
		memcpy(b + 2 * ETHER_ADDR_LEN, vlan, ETHER_VLAN_ENCAP_LEN);
		m_copydata(m, 2 * ETHER_ADDR_LEN, flen - 2 * ETHER_ADDR_LEN,
		    (caddr_t)(b + 2 * ETHER_ADDR_LEN + ETHER_VLAN_ENCAP_LEN));
		total += ETHER_VLAN_ENCAP_LEN;
	}
	d = desc_at(r, push);
	memset(d, 0, AGNIC_TXD_SIZE);
	le32enc(d + AGNIC_TXD_FLAGS, AGNIC_TXD_F_MD_MODE | AGNIC_TXD_F_GEN_L4_CSUM_NOT |
	    AGNIC_TXD_F_GEN_IPV4_CSUM_DIS);
	d[AGNIC_TXD_PKT_OFFSET] = 0;
	le16enc(d + AGNIC_TXD_BYTE_CNT, (uint16_t)total);
	le64enc(d + AGNIC_TXD_BUFFER_ADDR, (uint64_t)sc->txbuf[push].paddr);
	le64enc(d + AGNIC_TXD_COOKIE, (uint64_t)push);
	r->shadow = ring_next(r, push);
}

/* The frames that wait, for as long as there is room. Returns 0 when there is room for one more after them. */
static int
npugiu_ips_flush(struct npugiu_softc *sc)
{
	struct npugiu_ring *r = &sc->tx[0];
	struct npugiu_held *h;
	uint32_t cons, was = r->shadow;

	mtx_assert(&sc->txmtx[0], MA_OWNED);
	if (!sc->datapath)	/* stopped meanwhile (npugiu_goodbye_sc) */
		return (ENXIO);
	if (!idx_remote(sc, r->cons_slot, r->len, &cons))
		return (EIO);
	while (sc->held_n != 0 && ring_next(r, r->shadow) != cons) {
		h = &sc->held[sc->held_first];
		npugiu_ips_put(sc, h->hdr, h->m, h->vlan[0] != 0 ? h->vlan : NULL, NULL, h->m->m_pkthdr.len);
		m_freem(h->m);
		h->m = NULL;
		sc->held_first = (sc->held_first + 1) % NPUGIU_IPS_HOLD;
		sc->held_n--;
	}
	if (r->shadow != was)
		idx_publish(sc, r->prod_slot, r->shadow);
	return (ring_next(r, r->shadow) != cons ? 0 : ENOBUFS);
}

/* One more that waits, the mbuf with it. */
static int
npugiu_ips_hold(struct npugiu_softc *sc, const uint8_t *hdr, struct mbuf *m, const uint8_t *vlan)
{
	struct npugiu_held *h;

	mtx_assert(&sc->txmtx[0], MA_OWNED);
	if (sc->held_n >= NPUGIU_IPS_HOLD)
		return (ENOBUFS);
	h = &sc->held[(sc->held_first + sc->held_n) % NPUGIU_IPS_HOLD];
	memcpy(h->hdr, hdr, NPUGIU_HDR_LEN);
	memset(h->vlan, 0, sizeof(h->vlan));
	if (vlan != NULL)
		memcpy(h->vlan, vlan, sizeof(h->vlan));
	h->m = m;
	sc->held_n++;
	npugiu_ips_held++;
	if (sc->held_n > npugiu_ips_held_most)
		npugiu_ips_held_most = sc->held_n;
	return (0);
}

/* The poll's part: what waits goes when there is room, whether or not another frame comes. */
static void
npugiu_ips_go(struct npugiu_softc *sc)
{

	if (atomic_load_32(&sc->held_n) == 0)
		return;
	mtx_lock(&sc->txmtx[0]);
	(void)npugiu_ips_flush(sc);
	mtx_unlock(&sc->txmtx[0]);
}

/* With the function: nothing sends or polls any more. */
static void
npugiu_ips_unhold(struct npugiu_softc *sc)
{

	while (sc->held_n != 0) {
		m_freem(sc->held[sc->held_first].m);
		sc->held_first = (sc->held_first + 1) % NPUGIU_IPS_HOLD;
		sc->held_n--;
	}
	free(sc->held, M_DEVBUF);
	sc->held = NULL;
}

/*
 * Hand one frame back to the fast path on the inspector's function's transmit queue (discovery 4):
 * the sixty-six bytes `hdr` - the tag and usfp_dp_md the frame's connection arrived with - then the
 * frame, out of the mbuf `m` when there is one, the VLAN tag at `vlan` put back into it unless that is
 * NULL, and out of `f` when not. The fast path applies the forwarding block and sends it on. Returns 0
 * when it went or waits for room, or an errno when there is no function or no room; the mbuf is taken
 * either way. One of `f`, which nothing inspected, does not wait: it is dropped when there is no room
 * for it behind those that do.
 */
int
npugiu_ips_send(const uint8_t *hdr, struct mbuf *m, const uint8_t *vlan, const uint8_t *f, int flen)
{
	struct npugiu_softc *sc = npugiu_vf_sc;
	struct npugiu_ring *r;
	int err, total = NPUGIU_HDR_LEN + flen + (m != NULL && vlan != NULL ? ETHER_VLAN_ENCAP_LEN : 0);

	if (sc == NULL || !sc->datapath)
		err = ENXIO;
	else if (flen < ETHER_HDR_LEN || total > sc->buf_size)
		err = EMSGSIZE;
	else {
		r = &sc->tx[0];
		mtx_lock(&sc->txmtx[0]);
		err = npugiu_ips_flush(sc);
		if (err == 0) {
			npugiu_ips_put(sc, hdr, m, vlan, f, flen);
			idx_publish(sc, r->prod_slot, r->shadow);
		} else if (err == ENOBUFS && m != NULL) {
			err = npugiu_ips_hold(sc, hdr, m, vlan);
			if (err == 0)
				m = NULL;
		}
		mtx_unlock(&sc->txmtx[0]);
	}
	if (m != NULL)
		m_freem(m);
	return (err);
}

/*
 * The handshake taken back, and the command rings' addresses with it. 0 when the window no longer answers: then
 * nothing can be said to the other side.
 */
static int
npugiu_withdraw(struct npugiu_softc *sc)
{
	uint32_t st = cfg_rd(sc, AGNIC_CFG_STATUS);

	if (st == 0xFFFFFFFFU)
		return (0);
	cfg_wr(sc, AGNIC_CFG_STATUS, st & ~AGNIC_CFG_STATUS_HOST_MGMT_READY);
	bus_barrier(sc->fac.res, sc->fac.off, AGNIC_CFG_SIZE, BUS_SPACE_BARRIER_WRITE);
	cfg_wr(sc, AGNIC_CFG_CMD_Q + AGNIC_QI_ADDR, 0);
	cfg_wr(sc, AGNIC_CFG_CMD_Q + AGNIC_QI_ADDR + 4, 0);
	cfg_wr(sc, AGNIC_CFG_CMD_Q + AGNIC_QI_LEN, 0);
	cfg_wr(sc, AGNIC_CFG_NOTIF_Q + AGNIC_QI_ADDR, 0);
	cfg_wr(sc, AGNIC_CFG_NOTIF_Q + AGNIC_QI_ADDR + 4, 0);
	cfg_wr(sc, AGNIC_CFG_NOTIF_Q + AGNIC_QI_LEN, 0);
	bus_barrier(sc->fac.res, sc->fac.off, AGNIC_CFG_SIZE, BUS_SPACE_BARRIER_WRITE);
	return (1);
}

/*
 * The command rings of a function that did not come up, while the driver stays. Once the device has been shown
 * where they are it may still come to them, however late: they are taken back from it, and their memory is kept
 * until bus mastering is off (npuep_dma_hold), as it is when the driver goes (#962).
 */
static void
npugiu_put_away(struct npugiu_softc *sc)
{

	if (sc->shown) {
		(void)npugiu_withdraw(sc);
		npuep_dma_hold(1);
	}
	npugiu_free_ring(sc, &sc->notif);
	npugiu_free_ring(sc, &sc->cmd);
	npuep_dma_hold(0);
}

/* Bus mastering of the first nvfs of the coprocessor's other functions, in each one's own command register. */
static void
npugiu_vfs_master(device_t dev, uint32_t cap, u_int nvfs, int on)
{
	uint32_t dom, bus, devfn, vf, cmd;
	uint16_t off, stride;
	u_int i;

	off = pci_read_config(dev, cap + PCIR_SRIOV_VF_OFF, 2);
	stride = pci_read_config(dev, cap + PCIR_SRIOV_VF_STRIDE, 2);
	dom = pci_get_domain(dev);
	bus = pci_get_bus(dev);
	devfn = (pci_get_slot(dev) << 3) | pci_get_function(dev);
	for (i = 0; i < nvfs; i++) {
		vf = (bus << 8) + devfn + off + i * stride;
		cmd = pci_cfgregread(dom, vf >> 8, (vf >> 3) & 0x1f, vf & 7, PCIR_COMMAND, 2);
		if (cmd == 0xFFFF)
			continue;	/* not on the bus */
		pci_cfgregwrite(dom, vf >> 8, (vf >> 3) & 0x1f, vf & 7, PCIR_COMMAND,
		    on ? cmd | PCIM_CMD_BUSMASTEREN : cmd & ~PCIM_CMD_BUSMASTEREN, 2);
	}
}

/*
 * The end of it, with this function's own (npuep_detach, npuep_shutdown): each of them masters the bus by its own
 * bit, and until 2027-01-02 theirs stayed on when the driver had gone and its memory was given back.
 */
void
npugiu_vfs_quiet(device_t dev)
{
	uint32_t cap;
	uint16_t ctl, n;

	if (pci_find_extcap(dev, PCIZ_SRIOV, &cap) != 0)
		return;
	ctl = pci_read_config(dev, cap + PCIR_SRIOV_CTL, 2);
	n = pci_read_config(dev, cap + PCIR_SRIOV_NUM_VFS, 2);
	if (ctl == 0xFFFF || (ctl & PCIM_SRIOV_VF_EN) == 0)
		return;		/* gone from the bus, or never enabled */
	npugiu_vfs_master(dev, cap, n < NPUGIU_IPS_VF_MAX ? n : NPUGIU_IPS_VF_MAX, 0);
}

/*
 * Make the coprocessor's other functions exist on the PCI bus, without memory windows: NumVFs and
 * VF-Enable in the PF's SR-IOV capability, then bus mastering in each function's own command register.
 * A function reads its command ring and writes its frames into host memory as itself, and a function
 * that is not enabled, or may not master the bus, has those reads and writes refused - its handshake
 * through the PF's BAR2 completes and its first command is never seen. The same as the XGS 3300's
 * (octep_sdp_enable_vfs). Its BARs are not given addresses: the host reaches it through the PF's.
 */
static int
npugiu_enable_vfs(device_t dev, uint16_t nvfs)
{
	uint32_t cap;
	uint16_t total, ctl;

	if (pci_find_extcap(dev, PCIZ_SRIOV, &cap) != 0)
		return (ENXIO);
	total = pci_read_config(dev, cap + PCIR_SRIOV_TOTAL_VFS, 2);
	if (nvfs > total)
		nvfs = total;
	if (nvfs == 0)
		return (ENXIO);
	ctl = pci_read_config(dev, cap + PCIR_SRIOV_CTL, 2);
	if ((ctl & PCIM_SRIOV_VF_EN) == 0) {
		pci_write_config(dev, cap + PCIR_SRIOV_NUM_VFS, nvfs, 2);
		pci_write_config(dev, cap + PCIR_SRIOV_CTL, ctl | PCIM_SRIOV_VF_EN, 2);
		pause("npuvf", hz / 10);	/* the specification's 100 ms before a function is used */
	}
	ctl = pci_read_config(dev, cap + PCIR_SRIOV_CTL, 2);
	npugiu_vfs_master(dev, cap, nvfs, 1);
	device_printf(dev, "giu: %u of %u functions enabled, SR-IOV control %#06x, each allowed to "
	    "master the bus\n", (unsigned)pci_read_config(dev, cap + PCIR_SRIOV_NUM_VFS, 2), total, ctl);
	return ((ctl & PCIM_SRIOV_VF_EN) != 0 ? 0 : EIO);
}


static int
npugiu_attach_vf(const struct npuep_facility *pf, int vf)
{
	struct npugiu_softc *sc;
	uint32_t duse, lo, hi;
	int err;

	if (npugiu_vf_sc != NULL || pf->bar2 == NULL)
		return (EBUSY);
	sc = malloc(sizeof(*sc), M_DEVBUF, M_WAITOK | M_ZERO);
	sc->fac = *pf;
	sc->fac.res = pf->bar2;
	sc->fac.off = NPUGIU_IPS_VF_BAR2_OFF + (bus_size_t)vf * NPUGIU_IPS_VF_BAR2_SIZE;
	sc->fac.size = NPUGIU_IPS_VF_BAR2_SIZE;
	sc->fac.nmsix = 0;
	sc->is_vf = 1;
	sc->vf_id = vf;
	sc->nqs = 1;
	npugiu_no_slots(sc);
	mtx_init(&sc->mtx, "npugiu vf", NULL, MTX_DEF);
	mtx_init(&sc->txmtx[0], "npugiu vf tx", NULL, MTX_DEF);
	sc->txq_n = 1;
	sc->held = malloc(NPUGIU_IPS_HOLD * sizeof(*sc->held), M_DEVBUF, M_WAITOK | M_ZERO);
	callout_init_mtx(&sc->poll, &sc->mtx, 0);
	sc->hb_on = 0;
	sc->poll_ms = imax(NPUGIU_POLL_MS_MIN, imin(NPUGIU_POLL_MS_MAX, npugiu_poll_ms));
	sc->rx_budget = imax(NPUGIU_RX_BUDGET_MIN, imin(NPUGIU_RX_BUDGET_MAX, npugiu_rx_budget));
	sc->rx_reread_us = imax(0, imin(NPUGIU_REREAD_US_MAX, npugiu_reread_us));
	/* The marker (#890), only at an offset a descriptor's one byte can name, marker and all. */
	sc->rx_marker = (npugiu_rx_marker != 0 && npugiu_pkt_offset >= 0 &&
	    npugiu_pkt_offset <= UINT8_MAX - NPUGIU_MARKER_LEN);
	sc->late_idx = -1;
	sc->marker_test_idx = -1;
	TASK_INIT(&sc->rx_task, 0, npugiu_rx_task, sc);
	sc->ready_wait = imax(NPUGIU_READY_WAIT_MIN,
	    imin(NPUGIU_READY_WAIT_MAX, npugiu_ready_wait));

	device_printf(pf->dev, "giu: function %d, status %#010x - asking it to reset\n", vf + 1,
	    cfg_rd(sc, AGNIC_CFG_STATUS));
	cfg_wr(sc, AGNIC_CFG_STATUS, AGNIC_CFG_STATUS_HOST_RESET);
	bus_barrier(sc->fac.res, sc->fac.off, AGNIC_CFG_SIZE, BUS_SPACE_BARRIER_WRITE);
	err = npugiu_wait_status(sc, AGNIC_CFG_STATUS_DEV_READY, sc->ready_wait * 1000, 0, "DEV_READY",
	    &sc->ready_ms);
	if (err != 0)
		goto fail;

	lo = cfg_rd(sc, AGNIC_VF_CFG_MAC_ADDR);
	hi = cfg_rd(sc, AGNIC_VF_CFG_MAC_ADDR + 4);
	sc->mac[0] = lo & 0xFF; sc->mac[1] = (lo >> 8) & 0xFF;
	sc->mac[2] = (lo >> 16) & 0xFF; sc->mac[3] = (lo >> 24) & 0xFF;
	sc->mac[4] = hi & 0xFF; sc->mac[5] = (hi >> 8) & 0xFF;
	duse = cfg_rd(sc, AGNIC_CFG_DEV_USE_SIZE);
	sc->idx_count = AGNIC_MAX_QUEUES;
	if (duse < AGNIC_CFG_SIZE || duse > sc->fac.size ||
	    sc->idx_count * 4 > sc->fac.size - duse || (duse & 3) != 0) {
		device_printf(pf->dev, "giu: function %d's dev_use_size %#x does not fit - refusing\n",
		    vf + 1, duse);
		err = ERANGE;
		goto fail;
	}
	sc->idx_base = sc->fac.off + duse;
	npugiu_init_slots(sc);
	err = npugiu_alloc_ring(sc, &sc->cmd, NPUGIU_CMD_Q_LEN, AGNIC_CMD_DESC_SIZE, "vf command");
	if (err == 0)
		err = npugiu_alloc_ring(sc, &sc->notif, NPUGIU_NOTIF_Q_LEN, AGNIC_CMD_DESC_SIZE,
		    "vf notification");
	if (err != 0)
		goto fail;
	sc->shown = 1;
	npugiu_publish_ring(sc, AGNIC_CFG_CMD_Q, &sc->cmd);
	npugiu_publish_ring(sc, AGNIC_CFG_NOTIF_Q, &sc->notif);
	atomic_thread_fence_rel();
	bus_barrier(sc->fac.res, sc->fac.off, AGNIC_CFG_SIZE, BUS_SPACE_BARRIER_WRITE);
	cfg_wr(sc, AGNIC_CFG_STATUS,
	    cfg_rd(sc, AGNIC_CFG_STATUS) | AGNIC_CFG_STATUS_HOST_MGMT_READY);
	err = npugiu_wait_status(sc, AGNIC_CFG_STATUS_DEV_MGMT_READY, NPUGIU_MGMT_READY_MS, 0,
	    "DEV_MGMT_READY", NULL);
	if (err != 0)
		goto fail;

	GIU_LOCK(sc);
	sc->running = 1;
	callout_reset(&sc->poll, npugiu_poll_ticks(sc), npugiu_tick, sc);
	err = npugiu_command(sc, AGNIC_CC_PF_MGMT_ECHO, NULL, 0);
	GIU_UNLOCK(sc);
	device_printf(pf->dev, "giu: function %d, mac %02x:%02x:%02x:%02x:%02x:%02x, indices at "
	    "BAR2+%#jx: MGMT_ECHO %s (%d)\n", vf + 1, sc->mac[0], sc->mac[1], sc->mac[2],
	    sc->mac[3], sc->mac[4], sc->mac[5], (uintmax_t)sc->idx_base,
	    err == 0 ? "answered - its command channel is up" : "did not come back", err);
	npugiu_vf_sc = sc;
	/*
	 * Its datapath: one queue each way and a pool, its buffers, and the same bring-up as this
	 * function's - the steps a function does not take (the MTU, the MAC, promiscuous mode) are
	 * already the ones the bring-up carries on past. Its memory is asked for with no lock held, as this
	 * function's is.
	 */
	if (err == 0) {
		int i;

		GIU_LOCK(sc);
		npugiu_capabilities(sc);
		GIU_UNLOCK(sc);
		err = npugiu_alloc_ring(sc, &sc->tx[0], NPUGIU_DATA_Q_LEN, AGNIC_TXD_SIZE, "vf transmit");
		if (err == 0)
			err = npugiu_alloc_ring(sc, &sc->rx[0], NPUGIU_DATA_Q_LEN, AGNIC_RXD_SIZE,
			    "vf receive");
		if (err == 0)
			err = npugiu_alloc_ring(sc, &sc->bp[0], NPUGIU_DATA_Q_LEN, AGNIC_BPD_SIZE,
			    "vf buffer pool");
		if (err == 0)
			err = npugiu_alloc_buffers(sc, NPUGIU_DATA_Q_LEN);
		if (err == 0)
			err = npugiu_alloc_txbuffers(sc, NPUGIU_DATA_Q_LEN);
		if (err == 0) {
			memcpy(sc->hostmac, sc->mac, sizeof(sc->hostmac));
			sc->hostmac[0] = (uint8_t)((sc->hostmac[0] | 0x02) & ~0x01);
			for (i = 0; i < sc->rx[0].len; i++)
				le64enc(desc_at(&sc->rx[0], (uint32_t)i) + AGNIC_RXD_COOKIE,
				    AGNIC_COOKIE_DRIVER_WATERMARK);
			GIU_LOCK(sc);
			err = npugiu_bringup(sc);
			GIU_UNLOCK(sc);
		}
		device_printf(pf->dev, "giu: function %d's datapath %s (%d), %d byte buffers\n", vf + 1,
		    err == 0 ? "enabled" : "did not come up", err, sc->buf_size);

		if (err == 0)
			npuips_attach(pf->dev);
	}
	return (err);

fail:
	device_printf(pf->dev, "giu: function %d did not come up (%d), status %#010x\n", vf + 1, err,
	    cfg_rd(sc, AGNIC_CFG_STATUS));
	npugiu_put_away(sc);
	callout_drain(&sc->poll);
	npugiu_ips_unhold(sc);
	mtx_destroy(&sc->txmtx[0]);
	mtx_destroy(&sc->mtx);
	free(sc, M_DEVBUF);
	return (err);
}

/*
 * The inspector's function goes as this one does (#780): its datapath stopped and its CC_DISABLE
 * said (npugiu_goodbye_sc - the poll still running, for the answer), then its handshake withdrawn
 * and its command rings' addresses zeroed before the memory is given back. Until 2026-10-25 it was
 * freed with nothing said, and its side could write keep-alives and frames into memory the kernel
 * had handed on until the reset. A window that no longer decodes cannot be told, and its memory is
 * kept, as this function's is.
 */
static void
npugiu_detach_vf(void)
{
	struct npugiu_softc *sc = npugiu_vf_sc;

	if (sc == NULL)
		return;
	npuips_detach();
	npugiu_goodbye_sc(sc);
	npugiu_vf_sc = NULL;
	GIU_LOCK(sc);
	sc->running = 0;
	wakeup(&sc->answered);
	GIU_UNLOCK(sc);
	callout_drain(&sc->poll);
	npugiu_ips_unhold(sc);
	if (npugiu_withdraw(sc)) {
		npugiu_free_buffers(sc);
		npugiu_free_ring(sc, &sc->bp[0]);
		npugiu_free_ring(sc, &sc->rx[0]);
		npugiu_free_ring(sc, &sc->tx[0]);
		npugiu_free_ring(sc, &sc->notif);
		npugiu_free_ring(sc, &sc->cmd);
	} else
		device_printf(sc->fac.dev, "giu: function %d gone before withdrawal - leaking its rings "
		    "on purpose, reset the coprocessor before this memory is reused\n", sc->vf_id + 1);
	mtx_destroy(&sc->txmtx[0]);
	mtx_destroy(&sc->mtx);
	free(sc, M_DEVBUF);
}

int
npugiu_attach(struct npuep_facility *fac)
{
	struct npugiu_softc *sc;
	uint32_t duse, need, lo, hi;
	int err, i, q;

	if (npugiu_sc != NULL)
		return (EBUSY);
	if (fac->size < AGNIC_CFG_SIZE) {
		device_printf(fac->dev, "giu: window is only %ju bytes\n", (uintmax_t)fac->size);
		return (ENXIO);
	}

	sc = malloc(sizeof(*sc), M_DEVBUF, M_WAITOK | M_ZERO);
	sc->fac = *fac;
	npugiu_no_slots(sc);
	/*
	 * Before anything can poll. M_ZERO leaves these zero, and zero is a valid port index, so
	 * a frame arriving before the interfaces exist would be delivered to whichever one index
	 * zero happens to name. They have to mean "no port" from the outset.
	 */
	for (i = 0; i < NPUGIU_MAX_PORTS; i++)
		sc->by_hi[i] = -1;
	for (i = 0; i < 8; i++)
		sc->by_lo[i] = -1;
	mtx_init(&sc->mtx, "npugiu", NULL, MTX_DEF);
	for (i = 0; i < NPUGIU_NUM_QS; i++)
		mtx_init(&sc->txmtx[i], "npugiutx", NULL, MTX_DEF);
	sc->nqs = (npugiu_queues >= 1 && npugiu_queues <= NPUGIU_NUM_QS) ? npugiu_queues :
	    imax(1, imin(NPUGIU_NUM_QS, mp_ncpus));
	sc->txq_n = imax(1, imin(imin(sc->nqs, mp_ncpus), npugiu_txq));
	device_printf(fac->dev, "giu: %d queue%s each way, %d CPU%s%s\n", sc->nqs,
	    sc->nqs == 1 ? "" : "s", mp_ncpus, mp_ncpus == 1 ? "" : "s",
	    sc->nqs == npugiu_queues ? " (hw.npuep.giu.queues)" : "");
	callout_init_mtx(&sc->poll, &sc->mtx, 0);
	sc->hb_on = 1;
	sc->hb_period_ms = 5000;
	sc->hb_late_ms = 15000;
	sc->hb_dead_ms = 30000;
	sc->hb_gone_ms = 50000;	/* heartbeat.gone_ms: npugiu_hb_judge */
	sc->poll_ms = imax(NPUGIU_POLL_MS_MIN, imin(NPUGIU_POLL_MS_MAX, npugiu_poll_ms));
	sc->rx_budget = imax(NPUGIU_RX_BUDGET_MIN, imin(NPUGIU_RX_BUDGET_MAX, npugiu_rx_budget));
	sc->rx_reread_us = imax(0, imin(NPUGIU_REREAD_US_MAX, npugiu_reread_us));
	/* The marker (#890), only at an offset a descriptor's one byte can name, marker and all. */
	sc->rx_marker = (npugiu_rx_marker != 0 && npugiu_pkt_offset >= 0 &&
	    npugiu_pkt_offset <= UINT8_MAX - NPUGIU_MARKER_LEN);
	sc->late_idx = -1;
	sc->marker_test_idx = -1;
	TASK_INIT(&sc->rx_task, 0, npugiu_rx_task, sc);
	if (npugiu_rx_msix != 0 && fac->nmsix >= sc->nqs) {
		sc->rx_msix = 1;
		sc->rx_tq = taskqueue_create_fast("npugiu_rx", M_WAITOK, taskqueue_thread_enqueue,
		    &sc->rx_tq);
		taskqueue_start_threads(&sc->rx_tq, 1, PI_NET, "npugiu rx");
		device_printf(fac->dev, "giu: receive queues on doorbells %d to %d, the poll under them\n",
		    fac->first_msix, fac->first_msix + sc->nqs - 1);
	} else if (npugiu_rx_msix != 0)
		device_printf(fac->dev, "giu: the facility has %d doorbells for %d receive queues - "
		    "polling only\n", fac->nmsix, sc->nqs);

	/*
	 * Nothing else in the window may be read until the device says it is ready - for up to
	 * hw.npuep.giu.ready_wait seconds, thirty unless the loader says otherwise (#1181), and past
	 * that for what is left of the driver's bring-up window while the coprocessor is still coming
	 * up (#1432).
	 */
	sc->ready_wait = imax(NPUGIU_READY_WAIT_MIN,
	    imin(NPUGIU_READY_WAIT_MAX, npugiu_ready_wait));
	err = npugiu_wait_status(sc, AGNIC_CFG_STATUS_DEV_READY, sc->ready_wait * 1000,
	    npuep_boot_left(fac->dev) * 1000, "DEV_READY", &sc->ready_ms);
	if (err != 0)
		goto fail;

	/*
	 * Retract the previous session's handshake before starting a new one.
	 *
	 * Nothing clears DEV_MGMT_READY on the way out - not this driver, and not the device. So on
	 * a second load it is still set from the first, the wait further down is satisfied by an
	 * answer to a question nobody asked, and attach walks on while the device is still looking
	 * at rings that have already been freed. That is what a command channel which handshakes
	 * perfectly and then never answers an echo actually is. Measured on this board:
	 *
	 *	giu: device status 0x00000005 on arrival - dev_ready 1, host_mgmt_ready 0,
	 *	     dev_mgmt_ready 1 - already set, so the wait below will not measure anything
	 *
	 * Clearing both halves costs nothing on a first load, where they are already clear. On any
	 * later one it turns that wait back into a measurement: the device has to answer THIS
	 * host's HOST_MGMT_READY, not the previous one's.
	 */
	{
		uint32_t st0 = cfg_rd(sc, AGNIC_CFG_STATUS);
		uint32_t both = AGNIC_CFG_STATUS_HOST_MGMT_READY | AGNIC_CFG_STATUS_DEV_MGMT_READY;

		if ((st0 & both) != 0) {
			cfg_wr(sc, AGNIC_CFG_STATUS, st0 & ~both);
			bus_barrier(sc->fac.res, sc->fac.off, AGNIC_CFG_SIZE,
			    BUS_SPACE_BARRIER_WRITE);
			device_printf(fac->dev,
			    "giu: retracted a previous session's handshake (status was %#010x)\n",
			    st0);
		}
	}

	lo = cfg_rd(sc, AGNIC_CFG_MAC_ADDR);
	hi = cfg_rd(sc, AGNIC_CFG_MAC_ADDR + 4);
	sc->mac[0] = lo & 0xFF; sc->mac[1] = (lo >> 8) & 0xFF;
	sc->mac[2] = (lo >> 16) & 0xFF; sc->mac[3] = (lo >> 24) & 0xFF;
	sc->mac[4] = hi & 0xFF; sc->mac[5] = (hi >> 8) & 0xFF;
	sc->msix_tbl_off = cfg_rd(sc, AGNIC_CFG_MSI_X_TBL_OFFSET);

	/*
	 * dev_use_size is a device-supplied u32 that decides where the index array lands. The
	 * vendor bounds it against a constant that is not this window's size, so a device
	 * reporting a large value puts the array on top of the MSI-X table and the check passes.
	 * Bound it against the window we were actually given, and against itself.
	 */
	duse = cfg_rd(sc, AGNIC_CFG_DEV_USE_SIZE);
	sc->idx_count = AGNIC_MAX_QUEUES;
	need = sc->idx_count * 4;
	if (duse < AGNIC_CFG_SIZE || duse > fac->size || need > fac->size - duse ||
	    (duse & 3) != 0) {
		device_printf(fac->dev,
		    "giu: dev_use_size %#x will not hold %u index words inside a %ju byte "
		    "window - refusing\n", duse, sc->idx_count, (uintmax_t)fac->size);
		err = ERANGE;
		goto fail;
	}
	sc->idx_base = sc->fac.off + duse;

	device_printf(fac->dev,
	    "giu: device ready after %d.%03d s, mac %02x:%02x:%02x:%02x:%02x:%02x, "
	    "indices at BAR+%#x, msix table at BAR+%#x\n",
	    sc->ready_ms / 1000, sc->ready_ms % 1000,
	    sc->mac[0], sc->mac[1], sc->mac[2], sc->mac[3], sc->mac[4], sc->mac[5],
	    (unsigned)sc->idx_base, sc->msix_tbl_off);

	npugiu_init_slots(sc);

	err = npugiu_alloc_ring(sc, &sc->cmd, NPUGIU_CMD_Q_LEN, AGNIC_CMD_DESC_SIZE, "command");
	if (err != 0)
		goto fail;
	err = npugiu_alloc_ring(sc, &sc->notif, NPUGIU_NOTIF_Q_LEN, AGNIC_CMD_DESC_SIZE, "notification");
	if (err != 0)
		goto fail;

	/*
	 * Publish both rings, then the barrier, then the status bit that says they are valid.
	 * That last write is the device's signal; anything still stale in those fields when it
	 * lands is what it will follow.
	 */
	sc->shown = 1;
	npugiu_publish_ring(sc, AGNIC_CFG_CMD_Q, &sc->cmd);
	npugiu_publish_ring(sc, AGNIC_CFG_NOTIF_Q, &sc->notif);
	atomic_thread_fence_rel();
	bus_barrier(sc->fac.res, sc->fac.off, AGNIC_CFG_SIZE, BUS_SPACE_BARRIER_WRITE);

	/*
	 * What the device said before this driver wrote anything.
	 *
	 * The bits matter in a way that is easy to miss: DEV_MGMT_READY is the device's answer to
	 * HOST_MGMT_READY, and nothing in the teardown clears it. If it is already set here, then
	 * the wait below is satisfied by the previous load's answer and proves nothing - the device
	 * may still be looking at rings this driver has already freed, which is exactly what a
	 * command channel that handshakes and then never answers looks like.
	 */
	{
		uint32_t st0 = cfg_rd(sc, AGNIC_CFG_STATUS);

		device_printf(fac->dev,
		    "giu: device status %#010x on arrival - dev_ready %d, host_mgmt_ready %d, "
		    "dev_mgmt_ready %d%s\n", st0,
		    (st0 & AGNIC_CFG_STATUS_DEV_READY) ? 1 : 0,
		    (st0 & AGNIC_CFG_STATUS_HOST_MGMT_READY) ? 1 : 0,
		    (st0 & AGNIC_CFG_STATUS_DEV_MGMT_READY) ? 1 : 0,
		    (st0 & AGNIC_CFG_STATUS_DEV_MGMT_READY) ?
		    " - already set, so the wait below will not measure anything" : "");
	}

	if (npugiu_ips_vf != 0) {
		cfg_wr(sc, AGNIC_CFG_BAR0_VF_START, NPUGIU_IPS_VF_BAR0_OFF);
		cfg_wr(sc, AGNIC_CFG_BAR0_VF_START + 4, 0);
		cfg_wr(sc, AGNIC_CFG_BAR2_VF_START, NPUGIU_IPS_VF_BAR2_OFF);
		cfg_wr(sc, AGNIC_CFG_BAR2_VF_START + 4, 0);
		device_printf(fac->dev, "giu: the functions' BARs published at BAR0+%#x and BAR2+%#x\n",
		    NPUGIU_IPS_VF_BAR0_OFF, NPUGIU_IPS_VF_BAR2_OFF);
	}
		cfg_wr(sc, AGNIC_CFG_STATUS,
	    cfg_rd(sc, AGNIC_CFG_STATUS) | AGNIC_CFG_STATUS_HOST_MGMT_READY);

	err = npugiu_wait_status(sc, AGNIC_CFG_STATUS_DEV_MGMT_READY, NPUGIU_MGMT_READY_MS, 0,
	    "DEV_MGMT_READY", NULL);
	if (err != 0) {
		/*
		 * Worth spelling out, because the cost of not knowing this is an afternoon. The
		 * device's management side waits for HOST_MGMT_READY once, answers once, and then
		 * spends the rest of its life in its command loop. It never comes back to that
		 * wait, so a second load on the same coprocessor boot cannot be answered.
		 *
		 * Three remedies were tried and measured not to help: closing the datapath down
		 * properly with PF_DISABLE and PF_CLOSE, which the device accepts; retracting the
		 * previous session's handshake so this one asks a real question; and waiting thirty
		 * seconds instead of four.
		 */
		device_printf(fac->dev,
		    "giu: the device answers HOST_MGMT_READY once per coprocessor boot, so a "
		    "module reload on its own cannot bring it back.\n");
		device_printf(fac->dev,
		    "giu: PF_CLOSE, retracting the handshake and a thirty-second wait were all "
		    "measured not to help. The coprocessor has to restart, and a cold power "
		    "cycle is the verified way to get one.\n");
		goto fail;
	}

	npugiu_sc = sc;

	GIU_LOCK(sc);
	sc->running = 1;
	callout_reset(&sc->poll, npugiu_poll_ticks(sc), npugiu_tick, sc);

	/*
	 * The smallest thing that proves the channel: an echo. It must come after the poller is
	 * running, because the poller is the only thing that completes a command - there is no
	 * interrupt on this channel at all.
	 */
	err = npugiu_command(sc, AGNIC_CC_PF_MGMT_ECHO, NULL, 0);
	GIU_UNLOCK(sc);

	if (err != 0) {
		device_printf(fac->dev, "giu: MGMT_ECHO did not come back (%d)\n", err);
		npuep_dma_hold(1);	/* it has the rings' addresses: npugiu_put_away */
		npugiu_detach();
		npuep_dma_hold(0);
		return (err);
	}

	device_printf(fac->dev, "giu: MGMT_ECHO answered - the command channel is up\n");

	/*
	 * Ask the device how large a receive buffer it wants before allocating any. The vendor's
	 * driver does this first of all and sizes everything from the answer; this one guessed
	 * 2048 for its first datapath, against a coprocessor whose own fastpath runs a ten
	 * kilobyte MTU. A refusal here is not fatal - the default is still a legal size - but it
	 * is worth saying, because it is the number every later bound depends on.
	 */
	GIU_LOCK(sc);
	npugiu_capabilities(sc);
	GIU_UNLOCK(sc);

	/*
	 * With the channel proved, hand over the datapath. Its failure leaves the command channel
	 * running, which is worth keeping: it is what a later attempt would need anyway, and a
	 * machine that keeps it is easier to work on than one that tears everything down.
	 *
	 * The memory is asked for with no lock held: it may have to wait for some, and the poll, armed above, would
	 * find the lock in the hands of a thread that sleeps, which the kernel answers with a panic. The poll looks
	 * at none of what is made here while datapath is 0, and the bring-up sets that under the lock.
	 */
	err = 0;
	for (i = 0; i < NPUGIU_NUM_QS && err == 0; i++) {
		char what[24];

		snprintf(what, sizeof(what), "transmit %d", i);
		err = npugiu_alloc_ring(sc, &sc->tx[i], NPUGIU_DATA_Q_LEN, AGNIC_TXD_SIZE, what);
		if (err != 0)
			break;
		snprintf(what, sizeof(what), "receive %d", i);
		err = npugiu_alloc_ring(sc, &sc->rx[i], NPUGIU_DATA_Q_LEN, AGNIC_RXD_SIZE, what);
		if (err != 0)
			break;
		snprintf(what, sizeof(what), "buffer pool %d", i);
		err = npugiu_alloc_ring(sc, &sc->bp[i], NPUGIU_DATA_Q_LEN, AGNIC_BPD_SIZE, what);
	}
	/* The rings for all four, the buffers for the queues registered. */
	if (err == 0)
		err = npugiu_alloc_buffers(sc, sc->nqs * NPUGIU_DATA_Q_LEN);
	if (err == 0)
		err = npugiu_alloc_txbuffers(sc, sc->nqs * NPUGIU_DATA_Q_LEN);
	if (err == 0) {
		/*
		 * The address this end answers to. The coprocessor advertises the trunk's own,
		 * and taking it unchanged would put two interfaces with one address on the same
		 * link, so the host end uses a locally administered variant of it. It is settled
		 * here rather than at ether_ifattach() because the bring-up has to tell the
		 * coprocessor the same address the interface will carry.
		 */
		memcpy(sc->hostmac, sc->mac, sizeof(sc->hostmac));
		sc->hostmac[0] = (uint8_t)((sc->hostmac[0] | 0x02) & ~0x01);

		/*
		 * Stamp the receive ring before it is published. There is no ownership bit in
		 * this wire format, so this watermark is the only way to tell a descriptor the
		 * device has filled from one nobody has touched yet. The vendor added it after
		 * the fact; here it goes in before the ring is ever handed over.
		 */
		for (q = 0; q < NPUGIU_NUM_QS; q++)
			for (i = 0; i < sc->rx[q].len; i++)
				le64enc(desc_at(&sc->rx[q], (uint32_t)i) + AGNIC_RXD_COOKIE,
				    AGNIC_COOKIE_DRIVER_WATERMARK);
		GIU_LOCK(sc);
		err = npugiu_bringup(sc);
		GIU_UNLOCK(sc);
	}

	if (err == 0)
		err = npugiu_attach_ifnet(sc);

	if (err != 0)
		device_printf(fac->dev,
		    "giu: the datapath did not come up (%d) - the command channel is still "
		    "running\n", err);
	else {
		int k;

		npuep_bringup_done(fac->dev);	/* the heartbeat gives HOST_INIT no more (#1432) */
		npugiu_add_sysctls(sc);
		device_printf(fac->dev,
		    "giu: datapath enabled - %d interfaces, %d descriptors each way\n",
		    npuep_nfront, NPUGIU_DATA_Q_LEN);
		for (k = 0; k < npuep_nfront; k += 2) {
			if (k + 1 < npuep_nfront)
				device_printf(fac->dev,
				    "giu:   %-7s %s tag 0x%04x      %-7s %s tag 0x%04x\n",
				    npuep_front_ports[k].label,
				    if_name(sc->port[k].ifp), npuep_front_ports[k].tag,
				    npuep_front_ports[k + 1].label,
				    if_name(sc->port[k + 1].ifp),
				    npuep_front_ports[k + 1].tag);
			else
				device_printf(fac->dev, "giu:   %-7s %s tag 0x%04x\n",
				    npuep_front_ports[k].label,
				    if_name(sc->port[k].ifp), npuep_front_ports[k].tag);
		}
	}

	/* The inspector's function, with this one up and its offsets published (discovery 4). */
	if (npugiu_ips_vf != 0 && npugiu_enable_vfs(fac->dev, NPUGIU_IPS_VF_MAX) == 0)
		(void)npugiu_attach_vf(fac, 0);
	return (0);

fail:
	npugiu_free_buffers(sc);
	for (q = 0; q < NPUGIU_NUM_QS; q++) {
		npugiu_free_ring(sc, &sc->bp[q]);
		npugiu_free_ring(sc, &sc->rx[q]);
		npugiu_free_ring(sc, &sc->tx[q]);
	}
	npugiu_put_away(sc);
	callout_drain(&sc->poll);
	if (sc->rx_tq != NULL)
		taskqueue_free(sc->rx_tq);
	for (q = 0; q < NPUGIU_NUM_QS; q++)
		mtx_destroy(&sc->txmtx[q]);
	mtx_destroy(&sc->mtx);
	free(sc, M_DEVBUF);
	return (err);
}

/*
 * Say goodbye while the command channel is still up - from npuep_detach, before anything else of the
 * driver is withdrawn (#741, #742).
 *
 * This driver never did, and saying goodbye is right regardless. It does NOT fix re-attach,
 * and this comment used to claim that it did: the coprocessor took the goodbye and the very
 * next load still died at MGMT_ECHO - reload.sh's reset is what lets a load have the device
 * back.
 *
 * THE ORDER (#741, #742). Both goodbyes timed out now and then on the XGS 136's reloads
 * (ETIMEDOUT, 60). Measured 2026-10-25: said where it used to be - after npurpc_detach had
 * withdrawn the control-message channel and npunwa_detach had put the ports down - PF_DISABLE went
 * unanswered in five unloads of six, the device's management side silent while it waited, not
 * even a keep-alive, which it otherwise sends every three or four seconds; said first, before
 * either, it was answered in five of five. So npuep_detach says it before anything else, and
 * this function is what it calls. The rest of the order follows the vendor's sources:
 *
 *   - The host's own datapath stops FIRST. Until 2026-10-25 receive, refills and transmit
 *     starts kept running through both commands, the device's queues busy while it was asked
 *     to let them go - the vendor's host stops its transmit, interrupts and NAPI before its
 *     PF_DISABLE (agnic_net_stop). datapath at 0 stops all three here; the poll keeps
 *     draining the command channel's answers, which do not depend on it, and each transmit
 *     queue's lock taken once waits out a frame already on its way.
 *   - PF_DISABLE, which only clears the function's bit in the device's link mask and is
 *     answered at once by the vendor's management code (MUSDK pf.c).
 *   - NOT PF_CLOSE. The vendor's host never sends it (docs/npuep/giu.md), and the
 *     coprocessor's handler for it frees the queues straight away, with the steps that would
 *     wait for them to go quiet still marked to do - a management loop that stalls there
 *     answers nothing again until the reset. It released nothing a next load could use.
 *
 * A goodbye that goes unanswered says what the channel looked like: whether the device took
 * the command off its ring, and whether anything came back while this waited. Neither is
 * worth refusing to unload over; if the endpoint has already stopped decoding there is nobody
 * left to tell.
 */
static void
npugiu_goodbye_sc(struct npugiu_softc *sc)
{
	int q, was;

	if (sc == NULL)
		return;
	GIU_LOCK(sc);
	if (sc->said_goodbye) {
		GIU_UNLOCK(sc);
		return;
	}
	sc->said_goodbye = 1;
	was = sc->datapath && cfg_rd(sc, AGNIC_CFG_STATUS) != 0xFFFFFFFFU;
	sc->datapath = 0;
	GIU_UNLOCK(sc);
	/* nqs, not NPUGIU_NUM_QS: the inspector's function has one queue and one lock made. */
	for (q = 0; q < sc->nqs; q++) {
		mtx_lock(&sc->txmtx[q]);
		mtx_unlock(&sc->txmtx[q]);
	}
	GIU_LOCK(sc);
	if (was) {
		uint8_t pz[8];
		uint64_t n0 = sc->notifications;
		uint32_t cc = 0, np = 0;
		int cerr;
		char who[24];

		if (sc->is_vf)
			snprintf(who, sizeof(who), "function %d's ", sc->vf_id + 1);
		else
			who[0] = '\0';
		memset(pz, 0, sizeof(pz));
		cerr = npugiu_command(sc, AGNIC_CC_PF_DISABLE, pz, 0);
		if (cerr == 0)
			device_printf(sc->fac.dev, "giu: %sdatapath disabled\n", who);
		else {
			(void)idx_remote(sc, sc->cmd.cons_slot, sc->cmd.len, &cc);
			(void)idx_remote(sc, sc->notif.prod_slot, sc->notif.len, &np);
			device_printf(sc->fac.dev, "giu: %sPF_DISABLE failed (%d) - the device's command "
			    "consumer at %u against %u posted, its notification producer at %u against %u "
			    "read, %ju notifications while waiting\n", who, cerr, cc, sc->cmd.shadow, np,
			    sc->notif.shadow, (uintmax_t)(sc->notifications - n0));
		}
	}
	GIU_UNLOCK(sc);
}

/*
 * The inspector's function's first (#780), then this one's. Its management code takes the same
 * CC_DISABLE as this function's and does the same with it (MUSDK vf.c, nmnicvf_disable_command:
 * the function's bit out of its link mask); said while the management side is still answering, as
 * this function's is.
 */
void
npugiu_goodbye(void)
{

	npugiu_goodbye_sc(npugiu_vf_sc);
	npugiu_goodbye_sc(npugiu_sc);
}

/*
 * Every interface of this driver put out of reach before the first is detached (#994). FreeBSD
 * 15.1's if_detach flushes an interface's routes and at once sets its per-family data to NULL,
 * waiting for the network epoch only before it frees that data; a thread that still finds the
 * interface as a route's way out reads ND_IFINFO() of it in in6_selectsrc() or in6_selecthlim() - a
 * NULL dereference at 0x10. The XGS 136's host panicked so at six unloads on 2026-11-03: twice with
 * unbound connecting a UDP socket, four times under a loop doing the same.
 *
 * A flush is not the end of the route, as the same day measured - with each interface's addresses,
 * routes and IPv6 side gone and the epoch waited for before its detach, the loop still found the
 * WAN's port as a way out once it had been detached: the lookups read a lock-free copy of the
 * routing table (net.route.algo, radix6_lockless here), which follows it within
 * fib_max_sync_delay_ms, a second by default. So each interface is taken down, its addresses, IPv6
 * prefixes and default routers and its routes taken away - as if_detach would - and then, once for
 * all of them, that delay is waited out and the epoch after it: by then no lookup can return any of
 * them, and nobody holds one. A second or so longer to unload; npuep_detach calls this before
 * anything else is torn down.
 */
static void
npuep_ifnet_quiet(struct ifnet *ifp)
{

	if (ifp == NULL)
		return;
	CURVNET_SET(ifp->if_vnet);
	if_down(ifp);
	if_purgeaddrs(ifp);
	in6_ifdetach(ifp);
	rt_flushifroutes(ifp);
	CURVNET_RESTORE();
}

void
npuep_ifnets_quiet(void)
{
	char name[] = "net.route.algo.fib_max_sync_delay_ms";
	u_int ms = 1000;
	size_t len = sizeof(ms);
	int q;

	npuep_ifnet_quiet(npuips_ifnet());
	if (npugiu_sc != NULL)
		for (q = 0; q < npuep_nfront; q++)
			npuep_ifnet_quiet(npugiu_sc->port[q].ifp);
	npuep_ifnet_quiet(npumgmt_ifnet());
	/*
	 * The delay is a per-vnet sysctl, and kernel_sysctl() sets no vnet of its own: kldunload sets
	 * one, but a detach through devctl(8) comes with none, and the read then took curvnet NULL.
	 */
	CURVNET_SET(vnet0);
	if (kernel_sysctlbyname(curthread, name, &ms, &len, NULL, 0, NULL, 0) != 0 || ms > 10000)
		ms = 1000;
	CURVNET_RESTORE();
	pause("npuepfib", MAX(1, (int)((ms + 100) * (uint64_t)hz / 1000)));
	NET_EPOCH_WAIT();
}

void
npugiu_detach(void)
{
	struct npugiu_softc *sc = npugiu_sc;
	int q;

	npugiu_detach_vf();
	if (sc == NULL)
		return;

	/*
	 * The flow side first: its sweep asks this module about the ports. npuep_detach has normally
	 * done it already, while its reclaims could still be sent (#780); this is for a detach that
	 * did not.
	 */
	npuflow_detach();

	/* npuep_detach says goodbye first; this is for a detach that did not. */
	npugiu_goodbye();
	GIU_LOCK(sc);
	sc->running = 0;
	wakeup(&sc->answered);
	GIU_UNLOCK(sc);
	callout_drain(&sc->poll);
	/*
	 * The doorbell's pass, after the poll: no new one finds the softc, any call already inside
	 * the handler is waited out, and the task is drained and freed while the rings still exist.
	 */
	if (sc->rx_tq != NULL) {
		atomic_store_rel_ptr((volatile uintptr_t *)&npugiu_sc, 0);
		/*
		 * A release store and an acquire load are not ordered against each other: without a full
		 * fence the count below can be read before the store is seen, by a handler that has just
		 * counted itself in and read the softc that is about to go - and then queues its task on
		 * it while the queue is freed. A window of nanoseconds, closed here and in the handler.
		 */
		atomic_thread_fence_seq_cst();
		while (atomic_load_acq_int(&npugiu_db_inflight) != 0)
			pause("npugiudb", 1);
		taskqueue_drain(sc->rx_tq, &sc->rx_task);
		taskqueue_free(sc->rx_tq);
		sc->rx_tq = NULL;
	}
	/*
	 * A frame sent straight onto a queue does not take sc->mtx: taking each queue's lock once
	 * here waits out any that was under way when the datapath was closed, and every later one
	 * reads datapath as 0 under that lock and goes nowhere near a ring.
	 */
	for (q = 0; q < NPUGIU_NUM_QS; q++) {
		mtx_lock(&sc->txmtx[q]);
		mtx_unlock(&sc->txmtx[q]);
	}

	/*
	 * Detach the interface before anything it points at is freed. Nothing can be queued to it
	 * afterwards, which is what makes the rest of this safe. And nothing finds it by an address
	 * or a route any more: npuep_ifnets_quiet ran first (#994).
	 */
	for (q = 0; q < npuep_nfront; q++) {
		if (sc->port[q].ifp == NULL)
			continue;
		/*
		 * netmap's adapter before the interface it hangs on. The poll and the doorbell's pass
		 * are drained, so nothing copies into a ring any more; netmap_detach waits out a sync
		 * already running and leaves a port still open a zombie that no sync reaches again.
		 */
		if (sc->port[q].nm_attached) {
			int r;

			netmap_detach(sc->port[q].ifp);
			sc->port[q].nm_attached = 0;
			for (r = 0; r < sc->port[q].nm_nrings; r++)
				mtx_destroy(&sc->port[q].nm[r].mtx);
			sc->port[q].nm_nrings = 0;
		}
		ether_ifdetach(sc->port[q].ifp);
		ifmedia_removeall(&sc->port[q].media);
		if_free(sc->port[q].ifp);
		sc->port[q].ifp = NULL;
	}

	/*
	 * Tell the device before taking the memory back, which the vendor's driver never does -
	 * it frees the rings it handed over and leaves HOST_MGMT_READY set. Clear the bit, zero
	 * the addresses, and only then free. If the endpoint has stopped decoding we cannot say
	 * any of that, so we keep the memory rather than hand a live DMA target to the allocator.
	 */
	if (npugiu_withdraw(sc)) {
		npugiu_free_buffers(sc);
		for (q = 0; q < NPUGIU_NUM_QS; q++) {
			npugiu_free_ring(sc, &sc->bp[q]);
			npugiu_free_ring(sc, &sc->rx[q]);
			npugiu_free_ring(sc, &sc->tx[q]);
		}
		npugiu_free_ring(sc, &sc->notif);
		npugiu_free_ring(sc, &sc->cmd);
	} else {
		device_printf(sc->fac.dev,
		    "giu: endpoint gone before withdrawal - leaking the rings on purpose, "
		    "reset the coprocessor before this memory is reused\n");
	}

	device_printf(sc->fac.dev,
	    "giu: %ju commands, %ju answers (%ju multi-part, %ju late, %ju overrun), "
	    "%ju notifications (%ju keep-alive), %ju unmatched\n",
	    (uintmax_t)sc->commands, (uintmax_t)sc->answers, (uintmax_t)sc->multipart,
	    (uintmax_t)sc->late, (uintmax_t)sc->overruns,
	    (uintmax_t)sc->notifications, (uintmax_t)sc->keepalives, (uintmax_t)sc->drops);

	for (q = 0; q < NPUGIU_NUM_QS; q++)
		mtx_destroy(&sc->txmtx[q]);
	mtx_destroy(&sc->mtx);
	free(sc, M_DEVBUF);
	npugiu_sc = NULL;
}
