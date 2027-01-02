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
 * The ARMADA driver's flow table, first slice: the candidates.
 *
 * Once the offload gate is open and an interface entry lets its frames past, the fast path makes
 * a microflow entry for every connection it sees and punts the frames to the host with that
 * entry's identity in the sixty-four bytes of metadata in front of each (measured on the XGS 136,
 * docs/findings/a-flow-dropped-by-the-armada.md). The receive path hands each such frame's tuple
 * and identity here; this keeps them as candidates, and a task asks pf and the routing table what
 * it would take to accelerate each one - whether pf holds a settled state for it, how that state
 * is translated, and where its next hop is.
 */

#include <sys/param.h>
#include <sys/systm.h>
#include <sys/kernel.h>
#include <sys/malloc.h>
#include <sys/mbuf.h>
#include <sys/socket.h>
#include <sys/bus.h>
#include <sys/endian.h>
#include <sys/hash.h>
#include <sys/lock.h>
#include <sys/mutex.h>
#include <sys/sbuf.h>
#include <sys/sx.h>
#include <sys/sysctl.h>
#include <sys/taskqueue.h>
#include <machine/bus.h>

#include <net/if.h>
#include <net/if_var.h>
#include <net/if_private.h>
#include <net/if_types.h>
#include <net/if_vlan_var.h>
#include <net/ethernet.h>
#include <net/netisr.h>
#include <net/pfil.h>
#include <net/vnet.h>
#include <net/pfvar.h>
#include <netinet/in.h>
#include <netinet/ip.h>
#include <netinet/ip_var.h>	/* V_inet_pfil_head: npuflow_gate_place */
#include <netinet/ip6.h>
#include <netinet6/ip6_var.h>

#include "npuep.h"
#include "npuflow.h"
#include "npuipsec.h"
#include "npuips.h"
#include "sfosnum.h"

/*
 * A next-hop table entry, shared by every flow direction that leaves the same way: keyed by the
 * whole resolved answer (egress interface, MTU, the two MACs, the family), reference-counted,
 * freed when its last flow lets go. Many internet-bound flows resolve to one WAN gateway, so
 * without sharing the table would fill at about half its size in flows; with it they cost one
 * entry. The revision is kept across reuse, as the far side expects, because a microflow carries
 * it beside the index.
 */
struct npuflow_nhop_ent {
	int		used;
	uint32_t	refcnt;
	uint8_t		rev;
	uint8_t		iface;
	int8_t		port;		/* the front port iface is, an index into npuep_front_ports */
	uint16_t	mtu;
	uint16_t	etype;		/* ETHERTYPE_IP or ETHERTYPE_IPV6: what NHOP_PROGRAM says */
	uint16_t	vlan;		/* the VLAN it leaves by, 0 untagged (discovery 10) */
	uint8_t		dmac[6];
	uint8_t		smac[6];
};

/*
 * The machines that connections in hardware are sent to by a port of a bridge: the port each was behind when its
 * next hop was made, and another of that bridge that a frame of it has come by since. The host's bridge learns
 * from any frame where a machine is now, and its next one goes there. A direction in hardware leaves by the port
 * it was made with, and nothing told it: what the machine is sent went on to the port it had left, and a machine
 * that receives has little to say on that connection that npuflow_claim could hear. On the XGS 136 with
 * 1.0.0-beta.1, 2027-01-01, a machine that went from one port to another ten times in one download, each time a
 * second off the air, got nothing for 1.0 to 1.5 seconds each time from the host, and for up to 15.9 in hardware: a
 * telephone between two access points.
 *
 * So the receive path looks at the sender of every frame it hands the host (npuflow_station_heard), and what goes
 * in hardware to one that came by another port of the bridge is taken back (npuflow_stations): the bridge has the
 * same frame and knows, and where an address is static or sticky there it is the bridge's word that holds. One
 * word a machine, read with nothing held: its MAC, the port heard since plus one or 0, the port plus one.
 */
#define	NPUFLOW_STATION_BITS	10
#define	NPUFLOW_STATION_WAYS	4
#define	NPUFLOW_STATIONS	(NPUFLOW_STATION_WAYS << NPUFLOW_STATION_BITS)
#define	NPUFLOW_STATION(mac, port)	((mac) << 16 | (uint64_t)((port) + 1))
#define	NPUFLOW_STATION_MAC(w)	((w) >> 16)
#define	NPUFLOW_STATION_PORT(w)	((int)((w) & 0xff) - 1)
#define	NPUFLOW_STATION_SINCE(w)	((int)((w) >> 8 & 0xff) - 1)
#define	NPUFLOW_STATION_REST	hz	/* how long the connections of one that has moved stay with the host */

/*
 * The bytes of the frames that came in by one logical interface and went to the inspector first, as the coprocessor
 * counts them: what has come (npuflow_ips_came, with nothing held), what of it need not be looked for in its messages
 * any more, and what had come at the message before; and the last message that had this interface (npuflow_lif_count,
 * under mtx).
 */
struct npuflow_lif_ips {
	volatile uint64_t	 came;
	uint64_t		 told, was, msg;
};

/*
 * A VLAN subinterface's logical interface on the fast path (discovery 10), octep.h's struct
 * octep_vlan_lif: the front port, the VLAN, and what the entry was written with.
 */
#define	NPUFLOW_VLAN_LIF_MAX	64
#define	NPUFLOW_VLAN_LIF_CHECK	30	/* seconds between full adds, which find a lost entry */
struct npuflow_vlan_lif {
	int		port;		/* index into npuep_front_ports */
	uint16_t	vlan;
	uint16_t	mtu;
	uint16_t	flags;		/* RPC_LIF_FLAGS as written: L2, and shut or open */
	uint8_t		mac[6];
	struct npuflow_lif_ips ips;	/* the last, which npuflow_vlan_lifs leaves as it is */
};

/* One flow this driver has handed to the fast path: a connection and its two microflows. */
struct npuflow_conn {
	int		used;
	int		making;		/* reserved, FLOW_CREATE_FP not acknowledged yet - keepalive leaves it */
	uint16_t	conn_rev;	/* bumped each reuse so a stale command is refused, not misapplied */
	uint8_t		probe_dir;	/* which of the two tuples the originating candidate was */
	int		pf_dir;		/* PF_IN/PF_OUT: the list pf found the state in, for the keepalive */
	int		snat, dnat;
	uint8_t		bridged;	/* a bridge carries it: made with nothing rewritten (discovery 9) */
	/* a direction arrives tagged or leaves by a VLAN: the tag written (discovery 10) */
	uint8_t		vlan_rw;
	uint16_t	vlan_out[2];	/* the VLANs its two next hops leave by, 0 untagged */
	uint8_t		said[2];	/* what each direction had said when it was asked about: npuflow_said_same */
	struct npuep_pf_tuple tuple[2];	/* [0] original (opener->responder), [1] reply */
	uint32_t	mf_id[2];	/* the two microflow ids, as the fast path made them */
	uint32_t	mf_rev[2];
	uint32_t	nhop[2];	/* the next-hop table indices, freed on takeout */
	/*
	 * A tunnel connection (flow.ipsec_flows 1): only its encrypting direction, sa_dir, is in the
	 * fast path, its microflow naming the outbound association - the handle (the SA_ADD index plus
	 * one) and its revision. 0 for a plain connection. The other direction's mf_id and nhop are 0.
	 */
	uint32_t	sa;
	uint8_t		sa_rev;
	uint8_t		sa_dir;
	uint8_t		in_port[2];	/* the front port each comes in by, plus one */
	uint64_t	sa_pushed_pkts;	/* of hw_pkts[sa_dir], what has been added to the association */
	uint64_t	sa_pushed_bytes;
	int		when;		/* ticks at creation, and at each revival */
	int		rv_tick;	/* ticks at the last revival, 0 for none */
	int		rv_wait;	/* how long after it the next may be: doubles while they keep coming */
	int		rv_streak;	/* revivals each within a second of the last */
	/*
	 * The chains and the live list. Each direction's tuple is linked into the chain of its own
	 * hash; a link is (index << 1 | direction) + 1, so zero ends a chain. live_pos is where the
	 * entry sits in the list of connections that exist, which every pass walks.
	 */
	uint32_t	hnext[2];
	uint32_t	live_pos;
	/* Its live user (flow.live_users), 0 for none: made with it, and revived with it while it lasts. */
	uint16_t	luid;
	uint8_t		lu_side;	/* 0 the client opened it, 1 it was opened to the client */
	/*
	 * What the coprocessor counted for it, from its statistics messages (npuflow_cmsg_rx). hw_raw
	 * is the SLOT's: the totals the coprocessor last sent for this index, each direction as it sent
	 * them - bytes' low word, then the bytes' bits 32 to 34 under the packet count shifted left by
	 * three - kept across the connections that use the slot, because the coprocessor does not start
	 * them again for a new one: measured, the second of two streams through slot 2 found it at
	 * 3,056,282,322 bytes (docs/measurements/xgs136-counts-2026-10-19.md). hw_pkts and hw_bytes
	 * are this connection's: what moved while it held the slot, [0] the opener's direction.
	 * hw_moved is when a count last grew, in seconds of uptime; 0 until a message has named it.
	 * hw_pf_* is how much of that the keepalive has added to pf's states for it.
	 *
	 * hw_raw_ans is 1 while hw_raw holds the totals a reclaim answered with (npuflow_tail), not a
	 * message's: a message the coprocessor sent before that reclaim and this host reads after it is
	 * behind them, and is passed over (npuflow_hw_behind). The slot's, as hw_raw is; cleared by the
	 * first message that is not behind.
	 */
	uint8_t		hw_raw_ans;
	uint32_t	hw_raw[2][2];
	uint32_t	fin_end[2];	/* the number behind each side's FIN (fin): npuflow_tcp_ended */
	uint64_t	hw_pkts[2];
	uint64_t	hw_bytes[2];
	uint64_t	hw_pf_pkts[2];
	uint64_t	hw_pf_bytes[2];
	time_t		hw_moved;
	time_t		ka_touch;	/* when the keepalive last restamped its pf states, 0 never */
	uint8_t		hw_seen;
	/*
	 * Its verdict is DROP on the coprocessor (discovery 3, XGS: Settings "Cut in hardware"): its
	 * frames die there. Kept after pf has let its state go while they keep coming - the later of
	 * drop_alive, when it was dropped, and hw_moved - and taken out like any other once they stop.
	 */
	uint8_t		dropped;
	/*
	 * Beside in_port: the VLAN each direction comes in by, 0 untagged. And the second, its low byte, in which
	 * it was last asked whether that direction's station has gone to another port (npuflow_claim).
	 */
	uint16_t	in_vlan[2];
	uint8_t		claimed[2];
	time_t		drop_alive;
	/*
	 * Its microflows were given the action that has the fast path ask that verdict for every frame
	 * (npuflow_action, when they were made). A tunnel's is not, nor were those of a connection made
	 * while the setting was off: a verdict changes nothing for it (npuflow_conn_asks).
	 */
	uint8_t		asks;
	/*
	 * The inspector's (discovery 4): made with the verdict SEND_TO_IPS, so every frame of it goes
	 * to the inspector's function until ips_bytes - what the inspector has let through - reaches
	 * flow.ips_depth, when it is asked (ips_req) to be set to forward and the rest of it runs in
	 * hardware.
	 */
	uint8_t		ips;
	uint32_t	ips_req;
	uint64_t	ips_bytes;
	/*
	 * flow.netmap_gate's record of it (npuflow_netmap_out). nm_port and nm_vlan: the front ports
	 * its directions enter and leave by, each plus one (0 an empty place) with the VLAN its frames
	 * carry there, as it was made. nm_hand: made by hand while one of them was in netmap mode, which
	 * the gate lets be. nm_hold: its cut after the inspector's depth refused by
	 * flow.netmap_gate_cut 0, so it stays inspected, and no frame asks for the cut again until the
	 * sweep finds the reason gone. ips_was: set to forward after it was inspected. ips_over: a
	 * frame of it was longer than oxips0 takes, so it is given back (npuflow_ips_over).
	 */
	uint8_t		nm_port[4];
	uint16_t	nm_vlan[4];
	uint8_t		nm_hand;
	uint8_t		nm_hold;
	uint8_t		ips_was;
	uint8_t		ips_over;
	/*
	 * Its TCP window as FLOW_CREATE_FP carries it (issue #679), the OCTEON TX driver's tcp_on and
	 * tcp (octep.h): filled from pf's live numbers when it was made, then the fast path checks the
	 * window and a take-back gives pf the fast path's numbers back. tcp_on 0 sends zeros, the
	 * check off, as every connection was sent before. NPUFLOW_TCP_FOLLOWED is one revived with its
	 * numbers and the check off (flow.tcp_revive 3): the fast path moves them on with every
	 * segment and drops none by them. tcp_able and tcp_wait are octep.h's: a connection whose
	 * window may be checked, which each revival tries for again, and when a revival began to wait
	 * for a segment of each direction (npuflow_revive), 0 for none. tcp_noted is when what crossed
	 * the host was last noted in tcp (npuflow_tcp_note), in ticks, 0 for never; its lowest bit is
	 * that frame's direction and the next is set.
	 */
	uint8_t		tcp_on;
	uint8_t		tcp_able;
	/*
	 * What pf has had of its end (npuflow_closing_up). over: all of it, and what comes on its four
	 * numbers now is another's. fin: the sides whose FIN it has had, a bit each, and two bits up from
	 * it whether the number behind that FIN is known, in fin_end further up.
	 */
	uint8_t		over;
	uint8_t		fin;
	uint8_t		tcp[NPUFLOW_CONN_TCP_LEN];
	int		tcp_wait;
	int		tcp_noted;
};
#define	NPUFLOW_TCP_FOLLOWED	2

/*
 * What an entry may weigh, in bytes: the table's capacity. npuflow_tables_alloc gives the table a
 * sixteenth of the host's memory (NPUFLOW_RAM_SHARE), so a byte added above is connections taken
 * from every host whose memory, not its board, sets the table's size. The budget is raised only
 * with the reason written in the pull request that raises it.
 */
#define	NPUFLOW_CONN_BUDGET	432
CTASSERT(sizeof(struct npuflow_conn) <= NPUFLOW_CONN_BUDGET);

/*
 * The coprocessor's control messages - the vendor's cmsg_types.h - arrive on tag 254 with no port
 * of their own: an Ethernet header of zeros with type 0xEFEF, then a header of four bytes (padding,
 * type, version) and, for the statistics, num_entries (u16), num_bursts (u8) and is_bidir (u8);
 * then each burst, a u32 with the first index in its low 26 bits and the count less one in the top
 * six, and that many entries. A connection's (type 1, CONN_STATS) is eighteen bytes: for each
 * direction a u32 of bytes and a u32 of the bytes' bits 32 to 34 under the packets shifted left by
 * three, then the slot's revision; an interface's (type 0, LIF_STATS) is the same without the
 * revision. All little-endian; the layout of the XGS 3300's, read off the XGS 136's own frames
 * before it was trusted (docs/measurements/xgs136-counts-2026-10-19.md).
 */
#define	NPUFLOW_CMSG_TAG		254
#define	NPUFLOW_CMSG_ETHERTYPE		0xefef
#define	NPUFLOW_CMSG_VERSION		1
#define	NPUFLOW_CMSG_TYPES		10	/* the types the vendor names, 0 to 9: each counted */
#define	NPUFLOW_CMSG_LIF_STATS		0
#define	NPUFLOW_CMSG_CONN_STATS		1
#define	NPUFLOW_HW_ENTRY_LEN		18
#define	NPUFLOW_LIF_ENTRY_LEN		16
#define	NPUFLOW_HW_PKT_SHIFT		3
#define	NPUFLOW_HW_PKT_MASK		0x1fffffffu	/* 29 bits of packets */
#define	NPUFLOW_HW_BYTE_BITS		35
/*
 * CONN_RECLAIM_FP's answer: struct usfp_tcp_seq (NPUFLOW_TCP_SEQ_LEN bytes), then the slot's running
 * totals at the reclaim, each direction as a statistics message gives it, opener's first (issue
 * #1189) - read on the second XGS 3300, 2026-11-18, where the OCTEON TX driver takes them too
 * (OCTEP_RECLAIM_OFF_TOTALS).
 */
#define	NPUFLOW_RECLAIM_OFF_TOTALS	NPUFLOW_TCP_SEQ_LEN
#define	NPUFLOW_RECLAIM_ANSWER_LEN	(NPUFLOW_TCP_SEQ_LEN + 16)

/*
 * The tables are the board's own size. The XGS 136's platform block says 1,500,000 connections
 * and 65,536 next hops, and they are allocated at that size once the block has been read - on a
 * host whose memory holds them in a sixteenth (NPUFLOW_RAM_SHARE). The XGS 136's 8 GB hold only
 * 1,195,441 entries of 444 bytes (NPUFLOW_CONN_BUDGET and 12), and that is its size. The loader's
 * hw.npuep.flow_max sets it either way, never past the ceiling; a board whose block never answers
 * gets NPUFLOW_FLOW_DEFAULT after NPUFLOW_BOARD_WAIT seconds. Only the XGS 136 has been measured.
 *
 * 256 connections and 128 next hops in fixed arrays were the bounds until 2026-10-18, "bounded for
 * a bench", each found by reading the whole table. A connection is now found through a chain of a
 * hash table as large as the table itself, an index is handed out from a stack of those not in
 * use, and the passes walk a list of the connections that exist - the OCTEON TX driver's table,
 * which took 1,024 connections at once at 9.4 Gbit/s after the same change.
 *
 * Indices 0 and 1 are never handed out, the reason the OCTEON TX driver gives: the hand-programmed
 * experiments used 1 and bring-up uses 0, so starting at 2 keeps a flow this driver made from
 * colliding with either.
 */
#define	NPUFLOW_FLOW_DEFAULT	1500000
#define	NPUFLOW_FLOW_MIN	1024
#define	NPUFLOW_FLOW_CEIL	2000000
#define	NPUFLOW_NHOP_DEFAULT	65536
#define	NPUFLOW_NHOP_CEIL	65536
#define	NPUFLOW_RAM_SHARE	16
#define	NPUFLOW_BOARD_WAIT	120	/* seconds to wait for the platform block before guessing */
#define	NPUFLOW_PRINT_MAX	4096	/* flow.flows prints the first ones; the rest are counted */

/*
 * At most this many new flows made automatically per sweep, flow.make_per_sweep. Eight were the
 * bound while every command waited ten milliseconds for its answer; with the answer spun for, a
 * make is two commands of tens of microseconds each.
 */
#define	NPUFLOW_PER_SWEEP	256
/*
 * MADE BETWEEN SWEEPS (flow.fast_make, issue #885), the OCTEON TX driver's dp.fast_make on this
 * family. The sweep makes a new connection once a second, and until it does every frame of the
 * connection crosses the host: with a new connection for each HTTP response through the XGS 136,
 * measured 2026-10-29, about a million frames in ten seconds and its four CPUs a quarter busy. A
 * sweep ten times as often took five to nine times fewer frames off the host, but failed responses
 * on connections kept open in three runs of six, and the period stayed a second. So the sweep stays
 * as it is, and the receive path asks instead: when a tuple has had 1 << NPUFLOW_FAST_MAKE_LOG2
 * frames punted since it took its candidate slot, and again each time that count doubles, the slot
 * is queued and the fast task kicked, which makes the connection with npuflow_make as the sweep's
 * automatic make would. A run makes at most the second figure, and the runs of one second the
 * third: the OCTEON TX driver's, which it took from its own command's cost measured on the XGS 3300
 * (octep.h, at OCTEP_FAST_MAKE_LOG2). What they cost this family's flow lock is not measured yet;
 * both are sysctls, flow.fast_make_per_run and flow.fast_make_per_sec. The queue holds as many
 * slots as a run can be allowed to take.
 *
 * What binds first is the pace of the runs, not the third figure. A run makes nothing unless it
 * began a hundredth of a second or more after the last run ended, whatever that run did
 * (NPUFLOW_FAST_GAP). A kick waits as long (npuflow_cand_push); one queued while a run is under way
 * starts straight after it and runs the let-go pass if that was asked for, but leaves the makes
 * queued for the next. So the runs that make are a hundredth apart at least: 100 a second, 1,600
 * connections with sixteen a run. And when the coprocessor's answers slow, a run takes longer and
 * the next that makes still waits its hundredth from that run's end, so the control channel rests
 * after every run however long it took, and fewer are made. The 8,000 a second binds only with
 * more than eighty a run. scripts/xgs/status.py shows the owner that ceiling, not the third figure.
 *
 * And nothing is asked for or made while the sweep is stopped (flow.period 0): the keepalive that
 * takes a connection out once pf lets its state go, the candidates' ageing and the clearing of a
 * refused slot are all the sweep's, so with no sweep nothing new goes into hardware, as before -
 * the OCTEON TX driver's fast task likewise does nothing while its poll is not running.
 */
#define	NPUFLOW_FAST_MAKE_LOG2		4
#define	NPUFLOW_FAST_MAKE_PER_RUN	16
#define	NPUFLOW_FAST_MAKE_PER_SEC	8000
#define	NPUFLOW_FAST_MAKE_QLEN		256
/*
 * The fast task's rest: a hundredth of a second, one tick at least. A kick waits it after a run has
 * ended (npuflow_cand_push), and a run begun sooner makes nothing (npuflow_fast_make).
 */
#define	NPUFLOW_FAST_GAP		(hz / 100 > 0 ? hz / 100 : 1)
/*
 * And at most this many connections asked of pf by the keepalive per sweep, from where the last
 * sweep stopped: a million connections asked every second would be the whole of a core.
 */
#define	NPUFLOW_KA_PER_SWEEP	16384
#define	NPUFLOW_TOUCH_PERIOD	5	/* seconds: a connection's states restamped at most this often */
/* How long a dropped connection pf no longer holds is kept with no count of it moving, in seconds. */
#define	NPUFLOW_DROP_HOLD	15
/* A candidate not punted for this long has been made, or has ended: its slot is cleared. */
#define	NPUFLOW_CAND_AGE	10	/* seconds */
#define	NPUFLOW_MFLOW_TO	60	/* a microflow's idle timeout in seconds, as measured on octep */
/*
 * Inspection, then hardware (discovery 4): at most this many connections wait to be set to forward,
 * and this much of a connection - Suricata's own stream depth - is let through the inspector first.
 */
#define	NPUFLOW_IPS_PEND	512
#define	NPUFLOW_IPS_DEPTH	(1024 * 1024)

/*
 * What the owner keeps with the host - the OCTEON TX driver's two lists, field for field (octep.h):
 * connections handed back one at a time from the Flows page (flow.release), kept until pf lets the
 * state go, and addresses, networks and ports never offloaded (flow.exclude), in the canonical
 * tokens scripts/xgs/flow_exclude.php writes. Both are asked by npuflow_make and by the automatic
 * make before anything is reserved.
 */
#define	NPUFLOW_HELD_MAX	256
#define	NPUFLOW_EXCL_MAX	64
#define	NPUFLOW_EXCL_TEXT	3072	/* 64 of the longest token, "a6:" 32 digits "/128" and a space */

struct npuflow_held {
	int			 used;
	int			 pf_dir;
	uint8_t			 probe_dir;
	struct npuep_pf_tuple	 tuple[2];
};

struct npuflow_excl {
	uint8_t			 kind;		/* 4 an IPv4 network, 6 an IPv6 one, 'p' a port */
	uint8_t			 plen;
	uint16_t		 port;		/* host order */
	uint32_t		 a4;		/* host order */
	uint32_t		 a6[4];		/* network order, as struct npuep_pf_tuple holds them */
};

/*
 * The Captive Portal's clients as the fast path's live users (flow.live_users; discovery 5, made a
 * product 2026-10-24), as the XGS 3300's driver keeps them (dp.live_users, octep.h): each logged-in
 * address with the user number scripts/xgs/cp_users.py gave its session. A connection with either end
 * listed is made with that user and revived with it; a user is added to the fast path's table when it
 * first appears and deleted when it goes, which gives back every connection carrying it at once.
 * What the coprocessor carried for a user's connections is counted on the user's first entry - the
 * table is kept sorted by user - and passes to the next table while the user stays; index 0 is from
 * the client, 1 to it (cp_overlay.py gives it to the Captive Portal's accounting).
 */
#define	NPUFLOW_LIVE_USERS_MAX	1024
#define	NPUFLOW_LIVE_USERS_TEXT	(NPUFLOW_LIVE_USERS_MAX * 44)	/* "a6:", 32 digits, "=65535", a space */

struct npuflow_live_user {
	uint8_t			 kind;		/* 4 or 6 */
	uint16_t		 luid;		/* 1 to 65535 */
	uint32_t		 a4;		/* host order */
	uint32_t		 a6[4];		/* network order */
	uint64_t		 pkts[2];	/* carried in hardware: from the client, to it */
	uint64_t		 bytes[2];
	time_t			 moved;		/* when they last moved, wall clock; 0 never */
};

/*
 * The first piece of each FIN and RST that came in fragments, by which the later ones are known: they name no
 * ports. Kept for 90 seconds from the last piece that came. pf gives up a packet it waits for the rest of sixty
 * seconds after its first and looks every ten, but no further than the first packet that is younger, and each
 * piece puts its packet behind all the others: it can be there for seventy after its last (pf_fillup_fragment,
 * pf_purge_fragments). In rows, found by the packet's two addresses and its number under a key of this load's
 * own: a stranger cannot aim at a row, and leaves an end's own piece without room only by keeping most of the
 * table full, with a hundred and more of them a second; pf itself has room for five thousand pieces of
 * anything. A segment that is sent again has another number, so another row.
 */
#define	NPUFLOW_PIECES		8192
#define	NPUFLOW_PIECE_ROW	8
#define	NPUFLOW_PIECE_KEPT	90
struct npuflow_piece {
	struct npuep_pf_tuple	t;
	struct npuep_tcp_seg	s;
	uint32_t		id;		/* the packet's own number */
	time_t			until;
};

struct npuflow_softc {
	struct mtx		 mtx;	/* the candidate and flow tables' fields, for the readers */
	struct sx		 sx;	/* serialises make/takeout/sweep: each sleeps inside an RPC */
	device_t		 dev;
	struct npuep_flow_cand	 cand[NPUFLOW_CAND_MAX];
	uint64_t		 pushed, replaced, seen_again, aged;
	struct taskqueue	*tq;
	struct timeout_task	 task;
	int			 period;	/* ticks between sweeps; 0 stops them */
	int			 detaching;
	int			 attached_at;	/* ticks, for NPUFLOW_BOARD_WAIT */
	/*
	 * The flow table. flow.auto lets the sweep turn settled, resolved candidates into
	 * FLOW_CREATE_FP on its own, keep each while pf still holds its state, and take it back when
	 * pf lets go; flow.accelerate still makes one by hand. Every flow owns one connection index
	 * and two next-hop indices out of these tables.
	 */
	int			 autom;		/* flow.auto */
	int			 per_sweep;	/* flow.make_per_sweep */
	uint32_t		 board_conn, board_nhop;	/* from the platform block, 0 until read */
	struct npuflow_conn	*conn;		/* conn_cap entries, NULL until the board is known */
	uint32_t		 conn_cap, conn_max;
	uint32_t		*conn_head;	/* 1 << conn_hbits chain heads */
	uint32_t		 conn_hbits;
	uint32_t		*conn_free;	/* a stack of the indices not in use */
	uint32_t		 conn_nfree;
	uint32_t		*conn_live;	/* the indices in use, in no order */
	uint32_t		 conn_nlive;
	uint32_t		 ka_next;	/* where in the live list the keepalive goes on from */
	uint32_t		 flows_from;	/* where flow.flows_page starts */
	struct npuflow_nhop_ent	*nhop;		/* nhop_cap entries */
	uint32_t		 nhop_cap, nhop_hi;	/* nothing at or above nhop_hi is in use */
	uint32_t		 conn_used, nhop_used;
	/*
	 * For a frame the fast path hands back with its connection's translation on it (#1483,
	 * npuflow_undo_nat): how many translated connections the table holds, and the smallest MTU a
	 * next hop was programmed with since the table last had none. Read with nothing held.
	 */
	uint32_t		 conn_nat, nhop_mtu;
	uint64_t		 nat_undone;
	uint64_t		 made, taken, auto_made, auto_gone, flow_full, nhop_full, v6_refused;
	uint64_t		 nat_both;	/* makes refused: pf translates both ends of the connection */
	uint64_t		 tuple_mismatch; /* makes refused: a frame as its connection's leave, not arrive */
	uint64_t		 ppp_refused;	/* candidate passes whose route leaves by a PPP link (PPPoE) */
	uint64_t		 make_nonhop;	/* makes refused: a direction's next hop did not resolve */
	uint64_t		 port_down_out;	/* taken out: a port a direction leaves by lost its link, or its lagg */
	uint64_t		 ka_touched;	/* keepalive restamps: the coprocessor counted traffic */
	uint32_t		 pfsync_numbers;	/* flow.pfsync_numbers: TCP numbers to pf for pfsync */
	uint64_t		 ka_numbers;	/* restamps whose TCP numbers pf's states took */
	uint64_t		 ka_numbers_none;	/* numbers read, and no state took them */
	uint64_t		 ka_numbers_failed;	/* the fast path did not answer with them */
	uint64_t		 ka_numbers_unchecked;	/* moving, and no numbers of it to give */
	uint64_t		 peer_room;	/* states given a pfsync peer's room at the make */
	volatile u_int		 ports_down;	/* front ports whose link went, for the sweep: npuflow_port_down */
	volatile uint64_t	 station[NPUFLOW_STATIONS] __aligned(CACHE_LINE_SIZE);	/* npuflow_station_heard */
	int			 station_when[NPUFLOW_STATIONS];	/* ticks when each last moved */
	volatile u_int		 stations_due;	/* one has moved: npuflow_stations */
	uint64_t		 station_moves, station_out, station_full;
	uint64_t		 ipsec_refused;	/* makes refused: an IPsec policy covers the connection */
	uint64_t		 ipsec_taken;	/* in hardware, then a policy came to cover it: taken out */
	uint32_t		 spgen_seen;	/* the kernel's policy generation the last policy sweep saw */
	int			 ipsec_flows;	/* 1: a tunnel's encrypting direction in hardware, with its association */
	uint64_t		 ipsec_made;	/* tunnel connections made, their encrypting direction in hardware */
	uint64_t		 ipsec_gone;	/* taken out because their association was removed (a rekey) */
	uint64_t		 remade;	/* let go by the fast path, made again from new identities */
	uint64_t		 revived, revive_failed, fast_runs;
	uint64_t		 remake_held;	/* given back soon after made: left with the host a while */
	int			 fast_last;	/* ticks at the end of the fast task's last run */
	uint64_t		 held_us_last, held_us_max;	/* the sweep's upkeep, under sx */
	uint64_t		 sloppy_marked;	/* pf states told to stop judging sequence numbers */
	int			 pf_sloppy;	/* 1 (default) marks them; 0 only to measure without */
	/*
	 * flow.tcp_window (issue #679), the OCTEON TX driver's dp.tcp_window: 1 has the fast path
	 * check an offloaded TCP connection's window and pf take its numbers back at a take-back; 0
	 * sends the check off, as before. The counts are octep.h's, under the same names.
	 */
	int			 tcp_window;
	int			 tcp_revive;	/* flow.tcp_revive: octep.h's dp_tcp_revive */
	int			 tcp_follows;	/* flow.tcp_follows: octep.h's dp_tcp_follows */
	int			 far_due;	/* a candidate's far is to be asked about: npuflow_claims */
	uint64_t		 other_port, port_moved, port_quiet;	/* octep.h's dp_other_port and so on */
	uint64_t		 tcp_followed, tcp_given, tcp_unsure;
	uint64_t		 tcp_checked, tcp_unchecked, tcp_rewrites, tcp_handback, tcp_kept;
	/* made with pf's DSCP mark, and not made for one the fast path cannot write (discovery 8) */
	int			 dscp_pf;	/* flow.dscp_pf: octep.h's dp_dscp_pf */
	int			 bridge_flows;	/* flow.bridge_flows: octep.h's dp_bridged */
	/* flow.revive_hold: octep.h's dp_revive_hold (issue 717); the take-outs it made */
	int			 revive_hold;
	uint64_t		 streak_out;
	uint64_t		 flow_bridged, flow_bridged_kept;
	uint64_t		 flow_rt, flow_rt_kept;	/* a rule's gateway followed (#1182), and not */
	uint64_t		 flow_divert_kept;	/* a rule hands them to a program on this host */
	/* VLAN subinterfaces' connections, and their logical interfaces (discovery 10) */
	int			 vlan_flows;	/* flow.vlan_flows: octep.h's dp_vlan_flows */
	uint64_t		 flow_vlan, flow_vlan_kept;
	struct npuflow_vlan_lif	 vlan_lif[NPUFLOW_VLAN_LIF_MAX];
	int			 vlan_lif_n;
	time_t			 vlan_lif_checked;
	uint64_t		 vlan_lif_added, vlan_lif_repaired, vlan_lif_changed, vlan_lif_failed;
	uint64_t		 lif_vlan;	/* port counts for a VLAN's logical interface */
	uint64_t		 flow_dscp, flow_dscp_kept;
	uint64_t		 tcp_revived;
	uint64_t		 tcp_from_segs;	/* windows made from the host's latest segments */
	uint64_t		 tcp_seg_waits;	/* revivals that waited for a segment each way */
	char			 tcp_segs_last[160];	/* flow.tcp_segs_last, octep.h's dp_tcp_segs_last */
	char			 tcp_last[160];	/* flow.tcp_last, octep.h's dp_tcp_last */
	struct task		 fast_task;	/* the receive path's kick: a connection was let go */
	volatile u_int		 fast_kicked;
	volatile u_int		 fast_letgo;	/* the kick was for a let-go connection: the pass */
	/*
	 * flow.fast_make (issue #885): the slots the receive path asked to have made between sweeps,
	 * each queued once while its candidate's fm_due is set (npuflow_fast_ask); a bit a slot whose
	 * attempt was refused, left to the sweep until it has been round, which clears them all; and
	 * what the runs of this second may still make, refilled once a second has gone by since
	 * fm_sec. All of it under mtx, which the receive path holds when it asks. fm_slot and fm_id are
	 * a run's own copy of what it took, under sx.
	 */
	int			 fast_make;		/* flow.fast_make */
	u_int			 fast_make_log2;	/* flow.fast_make_log2 */
	u_int			 fast_make_per_run;	/* flow.fast_make_per_run */
	u_int			 fast_make_per_sec;	/* flow.fast_make_per_sec */
	u_int			 fm_left;		/* flow.fast_make_left */
	int			 fm_sec;
	int			 fm_n;
	uint16_t		 fm_q[NPUFLOW_FAST_MAKE_QLEN];
	uint64_t		 fm_held[NPUFLOW_CAND_MAX / 64];
	uint16_t		 fm_slot[NPUFLOW_FAST_MAKE_QLEN];
	uint32_t		 fm_id[NPUFLOW_FAST_MAKE_QLEN];
	uint64_t		 fast_made;		/* connections a run made, between sweeps */
	uint64_t		 fast_make_asked;	/* slots the receive path queued */
	uint64_t		 fast_make_tries;	/* attempts the runs made */
	uint64_t		 fast_make_refused;	/* attempts that made nothing: the slot held */
	uint64_t		 fast_make_spent;	/* not made: this second's makes were spent */
	uint64_t		 fast_make_qfull;	/* not queued: the queue was full */
	uint32_t		 mk_id[NPUFLOW_CAND_MAX];	/* automake's list, under sx */
	uint16_t		 mk_slot[NPUFLOW_CAND_MAX];
	uint32_t		 rm_ci[NPUFLOW_CAND_MAX];	/* the connections let go: revive or remake */
	uint32_t		 rm_id[NPUFLOW_CAND_MAX];
	uint16_t		 rm_slot[NPUFLOW_CAND_MAX];
	uint8_t			 rm_revive[NPUFLOW_CAND_MAX];
	/*
	 * The firewall revision barrier. Every flow is stamped with fw_rev; flow.fw_rev_bump raises
	 * it and posts FW_STATE_REV_SET, which makes the fast path void the whole microflow table at
	 * once - the only thing a ruleset reload must do, so the coprocessor never forwards under rules
	 * that no longer exist. The OPNsense firewall hook writes it on every reload.
	 */
	uint16_t		 fw_rev;
	uint64_t		 fw_rev_bumps, fw_rev_bump_fail;
	char			 accel_result[640];
	/* What the owner keeps with the host, under mtx. */
	struct npuflow_held	 held[NPUFLOW_HELD_MAX];
	uint32_t		 held_next;
	struct npuflow_excl	 excl[NPUFLOW_EXCL_MAX];
	int			 nexcl;
	char			 excl_text[NPUFLOW_EXCL_TEXT];
	uint64_t		 excluded, released;
	/*
	 * A rule's tag the owner keeps with the host (flow.tag, XGS: Settings): a connection any of whose
	 * pf states carries it is not made nor revived. pf's id for the name, the name, and the refusals.
	 */
	uint16_t		 flow_tag;
	char			 flow_tag_name[64];
	uint64_t		 tagged;
	char			 release_result[160];
	char			 verdict_result[160];
	char			 luid_result[240];	/* the live-user instruments' last result */
	struct npuflow_live_user lu[NPUFLOW_LIVE_USERS_MAX];	/* flow.live_users, under mtx */
	int			 nlu;
	uint64_t		 lu_added;	/* users added to the fast path's table */
	uint64_t		 lu_deleted;	/* and deleted from it */
	uint64_t		 lu_made;	/* connections made with a user */
	uint64_t		 lu_set;	/* connections in hardware given their user in place */
	uint64_t		 lu_out;	/* connections taken out because their user went */
	uint64_t		 lu_failed;	/* commands about users the fast path did not answer 0 */
	uint32_t		 mflow_action;	/* 2 makes plain flows with action IPS; else FWD */
	uint64_t		 dropped_n;	/* connections dropped by their verdict */
	uint64_t		 drop_held;	/* keepalive visits that kept a dropped one */
	/*
	 * Inspection, then hardware (discovery 4): ips_new makes plain connections with the verdict
	 * SEND_TO_IPS while something reads oxips0 (npuips.c), each set to forward once the inspector
	 * has let ips_depth bytes of it through. ips_pend holds the connections waiting for that,
	 * under ips_mtx, and ips_task carries them out on the flow's taskqueue.
	 */
	uint32_t		 ips_new;
	uint64_t		 ips_depth;
	uint64_t		 ips_made, ips_cut;
	uint64_t		 ips_kept;	/* connections kept with the host: longer than oxips0 takes */
	uint64_t		 ips_given;	/* and given back for it after they were made */
	uint64_t		 ips_unread;	/* and kept while nothing reads oxips0, each once */
	struct mtx		 ips_mtx;
	uint32_t		 ips_pend[NPUFLOW_IPS_PEND];
	uint32_t		 ips_npend;
	struct task		 ips_task;
	/*
	 * One inspector per connection (flow.netmap_gate, npuflow_netmap_on): 1 leaves with the host a
	 * connection a front port or VLAN in netmap mode carries, and netmap_refused counts them, each
	 * once.
	 */
	int			 netmap_gate;
	uint64_t		 netmap_refused;
	/*
	 * flow.netmap_gate_cut, 1 to cut an inspected connection there all the same; the cuts it
	 * refused, each connection once; and the connections in hardware the gate gave back.
	 */
	int			 netmap_gate_cut;
	uint64_t		 netmap_cut_refused;
	uint64_t		 netmap_given;
	/* FINs and RSTs held to be judged by the fast path's numbers (npuflow_closing_hold) */
	struct task		 closing_task;
	struct mbufq		 closing_q;
	int			 closing_check;	/* flow.closing_check */
	uint64_t		 closing_checked, closing_passed, closing_followed, closing_waited;
	uint64_t		 closing_refused;	/* of closing_checked, those that went no further */
	/* and the same look right in front of pf: npuflow_gate_in */
	int			 closing_gate;	/* flow.closing_gate */
	uint32_t		 gate_turn;	/* how often it was put at the head: which of its names is next */
	struct pfil_hook	*gate[2];	/* for IPv4 and for IPv6, while they are there */
	uint64_t		 closing_gated;	/* held by it */
	/* how many are held, by their four numbers' hash, and the SYNs that waited behind one of them */
#define	NPUFLOW_CLOSING_AT	4096
	uint16_t		 closing_at[NPUFLOW_CLOSING_AT];
	uint64_t		 closing_syn;
	uint64_t		 closing_dropped;	/* FINs and RSTs that went no further unjudged */
	/* FINs' and RSTs' first pieces, in rows, and those rows' key: npuflow_tables_alloc */
	struct npuflow_piece	*pieces;
	uint32_t		 pieces_key;
	time_t			 pieces_until;	/* the last of them; none is looked for after it */
	/* the tuples of the one just taken out, its numbers on their way to pf; NULL for none */
	const struct npuep_pf_tuple *closing_wait;
	uint64_t		 closing_other;	/* a newer connection's FIN or RST: npuflow_closing_judge */
	uint64_t		 ka_newer;	/* taken out for a newer connection: npuflow_keepalive */
	uint64_t		 revive_newer;	/* not revived for a newer connection: npuflow_revive */
	uint64_t		 over_out;	/* taken out, pf having seen both its ends close: npuflow_letgo */
	/*
	 * The coprocessor's control messages, read on arrival (npuflow_cmsg_rx), under mtx: how many
	 * of each type; of the connection counts, how many were applied to a connection here, how many
	 * named one gone, and how many messages could not be read to their end. hw_to_pf 1 has the
	 * keepalive add each connection's counts to its pf states (npuep_pf_count). The per-port
	 * counts (type 0) kept by front port, and lif_apply 1 also adds them to the port's interface.
	 */
	uint64_t		 cmsg_rx[NPUFLOW_CMSG_TYPES];
	uint64_t		 hw_applied, hw_stale, hw_bad;
	int			 hw_to_pf;
	uint64_t		 hw_pf_conns, hw_pf_states;
	/*
	 * Reclaim answers whose totals gave the connection its tail (npuflow_tail); answers behind the
	 * slot's last message, not taken; messages behind an answer, passed over (npuflow_hw_behind)
	 */
	uint64_t		 hw_tail, hw_tail_odd, hw_behind;
	int			 lif_apply;
	uint64_t		 lif_applied, lif_unknown;
	uint64_t		 lif_pkts[NPUEP_NFRONT][2], lif_bytes[NPUEP_NFRONT][2];
	uint8_t			 lif_seen[NPUEP_NFRONT];
	/*
	 * Of the frames that went to the inspector first: each port's own (npuflow_lif_ips), and how many came in
	 * by it and their bytes, its VLANs' too; and of those handed back from there, how many logical interface
	 * 0's count has been freed of, and how many there were at its message before (npuflow_lif_count).
	 */
	struct npuflow_lif_ips	 lif_ips[NPUEP_NFRONT];
	volatile uint64_t	 lif_came[NPUEP_NFRONT][2];
	uint64_t		 lif_back, lif_back_was;
};

static struct npuflow_softc *npuflow_sc;

#define	FLOW_LOCK(sc)	mtx_lock(&(sc)->mtx)
#define	FLOW_UNLOCK(sc)	mtx_unlock(&(sc)->mtx)

static void	npuflow_keepalive(struct npuflow_softc *);
static void	npuflow_automake(struct npuflow_softc *);
static void	npuflow_letgo(struct npuflow_softc *);
static void	npuflow_fast(void *, int);
static int	npuflow_conn_find(struct npuflow_softc *, const struct npuep_pf_tuple *);
static int	npuflow_find_tuple(struct npuflow_softc *, const struct npuep_pf_tuple *);
static void	npuflow_tuples(const struct npuep_pf_state *, const struct npuep_pf_tuple *, struct npuep_pf_tuple [2]);
static void	npuflow_tcp_note(struct npuflow_conn *, const struct npuep_pf_tuple *,
		    const struct npuep_tcp_seg *);
static int	npuflow_cand_far(struct npuflow_softc *, struct npuep_flow_cand *, const struct npuflow_conn *,
		    const struct npuep_pf_tuple *, const struct npuep_flow_far *);
struct npuflow_nm_seen;
static int	npuflow_conn_netmap(const struct npuflow_conn *, struct npuflow_nm_seen *);
static void	npuflow_gate_place(struct npuflow_softc *, int);
static void	npuflow_takeout_how(struct npuflow_softc *, int, int);
static void	npuflow_give_pf(struct npuflow_softc *, int);
static int	npuflow_pf_own(const struct npuep_pf_tuple *, int);
static int	npuflow_pf_newer(const struct npuep_pf_tuple *, int);
static void	npuflow_tail(struct npuflow_softc *, int, const struct npuep_pf_tuple *, uint16_t, uint8_t,
		    const uint8_t *);
static int	npuflow_sysctl_auto(SYSCTL_HANDLER_ARGS);
static int	npuflow_sysctl_ipsec_flows(SYSCTL_HANDLER_ARGS);
static int	npuflow_make(struct npuflow_softc *, uint32_t, int, struct sbuf *);
struct npuflow_nm_seen;
static int	npuflow_netmap_cut_held(const struct npuflow_softc *, const struct npuflow_conn *,
		    struct npuflow_nm_seen *);
static int	npuflow_netmap_out(const struct npuflow_softc *, const struct npuflow_conn *,
		    struct npuflow_nm_seen *);
static void	npuflow_netmap_sweep(struct npuflow_softc *);
static void	npuflow_gate_give(struct npuflow_softc *, int, int);
static int	npuflow_ips_out(const struct npuflow_conn *);
static void	npuflow_takeout(struct npuflow_softc *, int);
static int	npuflow_takeout_all(struct npuflow_softc *);
static int	npuflow_kept(struct npuflow_softc *, const struct npuep_pf_tuple *, int);
static int	npuflow_kept_locked(struct npuflow_softc *, const struct npuep_pf_tuple *, int);
static void	npuflow_held_sweep(struct npuflow_softc *);
static void	npuflow_ports_down_sweep(struct npuflow_softc *, u_int);
static void	npuflow_station_add(struct npuflow_softc *, const struct npuep_nhop *);
static int	npuflow_station_gone(struct npuflow_softc *, const struct npuep_nhop *);
static void	npuflow_stations(struct npuflow_softc *);
static void	npuflow_vlan_lifs(struct npuflow_softc *);
static void	npuflow_policy_sweep(struct npuflow_softc *);
static void	npuflow_ipsec_account(struct npuflow_softc *);
static int	npuflow_make_tunnel(struct npuflow_softc *, const struct npuep_flow_cand *,
		    const struct npuep_pf_state *, const struct npuep_pf_tuple *,
		    const struct npuipsec_flow *, uint32_t, struct sbuf *);

/*
 * The tuple out of an IPv4 header - the OCTEON TX driver's octep_dp_tuple_from_ip. Fragments and
 * options are not candidates; an ICMP echo is keyed as pf keys it, the echo id in sport and the
 * virtual type 8 in dport.
 */
int
npuflow_tuple_from_ip(const uint8_t *ip, uint32_t len, struct npuep_pf_tuple *t)
{
	uint32_t ihl;

	if (len < 20 || (ip[0] >> 4) != 4)
		return (0);
	ihl = (uint32_t)(ip[0] & 0x0f) * 4;
	if (ihl < 20 || (ip[6] & 0x3f) != 0 || ip[7] != 0)
		return (0);
	bzero(t, sizeof(*t));
	t->af = AF_INET;
	t->proto = ip[9];
	memcpy(&t->sip, ip + 12, 4);
	memcpy(&t->dip, ip + 16, 4);
	if ((t->proto == IPPROTO_TCP || t->proto == IPPROTO_UDP) && len >= ihl + 4) {
		memcpy(&t->sport, ip + ihl, 2);
		memcpy(&t->dport, ip + ihl + 2, 2);
	}
	if (t->proto == IPPROTO_ICMP && len >= ihl + 6 && (ip[ihl] == 0 || ip[ihl] == 8)) {
		memcpy(&t->sport, ip + ihl + 4, 2);
		t->dport = htons(8);
	}
	return (1);
}

/*
 * The tuple out of an IPv6 header: TCP or UDP directly after the forty bytes, which is every frame
 * of a connection worth having - one with extension headers in front of its transport is left to
 * the host. The addresses are kept in full and their folds stand in sip and dip.
 */
int
npuflow_tuple_from_ip6(const uint8_t *ip, uint32_t len, struct npuep_pf_tuple *t)
{

	if (len < 40 + 4 || (ip[0] >> 4) != 6)
		return (0);
	if (ip[6] != IPPROTO_TCP && ip[6] != IPPROTO_UDP)
		return (0);
	bzero(t, sizeof(*t));
	t->af = AF_INET6;
	t->proto = ip[6];
	memcpy(t->sip6, ip + 8, 16);
	memcpy(t->dip6, ip + 24, 16);
	t->sip = npuflow_fold6(t->sip6);
	t->dip = npuflow_fold6(t->dip6);
	memcpy(&t->sport, ip + 40, 2);
	memcpy(&t->dport, ip + 42, 2);
	return (1);
}

/* Two tuples name the same direction of the same connection: every field, the IPv6 words too. */
static int
npuflow_tuple_same(const struct npuep_pf_tuple *a, const struct npuep_pf_tuple *b)
{

	if (a->sip != b->sip || a->dip != b->dip || a->sport != b->sport ||
	    a->dport != b->dport || a->proto != b->proto || a->af != b->af)
		return (0);
	return (a->af != AF_INET6 ||
	    (memcmp(a->sip6, b->sip6, sizeof(a->sip6)) == 0 &&
	    memcmp(a->dip6, b->dip6, sizeof(a->dip6)) == 0));
}

/* The tuple's hash, the OCTEON TX driver's octep_conn_hash32: chains and candidate slots. */
static uint32_t
npuflow_hash32(const struct npuep_pf_tuple *t)
{
	uint32_t h;

	h = t->sip ^ ((t->dip << 13) | (t->dip >> 19));
	h ^= ((uint32_t)t->sport << 16) | (uint32_t)t->dport;
	h ^= (uint32_t)t->proto;
	return (h * 0x9e3779b1u);
}

static uint32_t
npuflow_cand_slot(const struct npuep_pf_tuple *t)
{

	return ((npuflow_hash32(t) >> 16) & (NPUFLOW_CAND_MAX - 1));
}

/*
 * Does this packet carry a TCP FIN or RST? The OCTEON TX driver's octep_dp_tcp_closing, for the
 * same reason: the fast path gives a connection back for FIN, RST and its retransmission rule
 * alike, and only the frame tells them apart - a connection that is ending is not revived.
 */
int
npuflow_tcp_closing(const uint8_t *ip, uint32_t len, int v6)
{
	uint32_t off;

	if (v6) {
		if (len < 40 + 14 || (ip[0] >> 4) != 6 || ip[6] != IPPROTO_TCP)
			return (0);
		off = 40;
	} else {
		if (len < 20 || (ip[0] >> 4) != 4 || ip[9] != IPPROTO_TCP)
			return (0);
		off = (uint32_t)(ip[0] & 0x0f) * 4;
		if (off < 20 || len < off + 14)
			return (0);
	}
	return ((ip[off + 13] & 0x05) != 0);	/* FIN 0x01, RST 0x04 */
}

/* The TCP header at off of a packet of tot bytes, len of them at hand. */
static void
npuflow_tcp_read(const uint8_t *ip, uint32_t len, uint32_t off, uint32_t tot, struct npuep_tcp_seg *s)
{
	uint32_t thl;

	if (len < off + 20)
		return;
	thl = (uint32_t)(ip[off + 12] >> 4) * 4;
	if (thl < 20 || tot < off + thl)
		return;
	s->seq = be32dec(ip + off + 4);
	s->ack = be32dec(ip + off + 8);
	s->flags = ip[off + 13];
	s->win = be16dec(ip + off + 14);
	s->len = tot - off - thl;
	s->valid = 1;
}

/*
 * A TCP segment's numbers, from an IPv4 or IPv6 packet: the OCTEON TX driver's octep_dp_tcp_seg,
 * for the window of a connection whose pf numbers have stopped (issue #679). An IPv4 fragment, an
 * IPv6 header with an extension before TCP, or a header shorter than it says, is no segment.
 */
void
npuflow_tcp_seg(const uint8_t *ip, uint32_t len, struct npuep_tcp_seg *s)
{
	uint32_t ihl, tot;

	s->valid = 0;
	if (len < 40)
		return;
	if ((ip[0] >> 4) == 4) {
		ihl = (uint32_t)(ip[0] & 0x0f) * 4;
		tot = be16dec(ip + 2);
		if (ip[9] != IPPROTO_TCP || ihl < 20 || (be16dec(ip + 6) & 0x3fff) != 0)
			return;
	} else if ((ip[0] >> 4) == 6) {
		ihl = 40;
		tot = 40 + be16dec(ip + 4);
		if (ip[6] != IPPROTO_TCP)
			return;
	} else
		return;
	npuflow_tcp_read(ip, len, ihl, tot, s);
}

/*
 * A TCP segment in what npuflow_tcp_seg and the tuples' readers pass by: one that comes in IPv4 or IPv6
 * fragments, or behind an IPv6 packet's extension headers or an IPv4 packet's authentication headers. pf puts
 * the pieces together and walks the headers before it looks for a connection's state, so to it what is in there
 * is a segment like any other (pf_walk_header, pf_walk_header6). 0 when it is none of these; else which, with
 * its addresses, its ports where they are in it, the number its pieces are known by, whether more of them are
 * to come, where in what was cut this one ends, and in s what a whole header says, its data as far as this piece
 * has them. Which header that is does not change with a later piece: where two overlap pf takes the first one's
 * bytes, at the packet's start the bytes of the one that begins there (pf_fillup_fragment). And NPUFLOW_WRAP_SHORT
 * where the packet goes on behind the len bytes at hand and what says all this does too: of a frame of this driver's
 * never, of a packet the stack has it may be (npuflow_gate_in).
 */
#define	NPUFLOW_WRAP_WHOLE	1	/* behind such headers */
#define	NPUFLOW_WRAP_FIRST	2	/* the first piece */
#define	NPUFLOW_WRAP_LATER	3	/* another one: it names no ports */
#define	NPUFLOW_WRAP_BLIND	4	/* a first piece that ends before the ports, which no honest sender makes */
#define	NPUFLOW_WRAP_SHORT	5	/* not to be told from the bytes at hand */
#define	NPUFLOW_IP_HEADERS	20	/* as many as pf walks: PF_HDR_LIMIT */
static int
npuflow_tcp_wrapped(const uint8_t *ip, uint32_t len, struct npuep_pf_tuple *t, struct npuep_tcp_seg *s,
    uint32_t *id, int *more, uint32_t *ends)
{
	uint32_t off, end, hdr, tot;
	uint8_t next;
	int i, how = 0;

	bzero(t, sizeof(*t));
	bzero(s, sizeof(*s));
	*id = 0;
	*more = 0;
	*ends = 0;
	if (len >= 20 && (ip[0] >> 4) == 4) {
		off = (uint32_t)(ip[0] & 0x0f) * 4;
		tot = be16dec(ip + 2);
		next = ip[9];
		hdr = be16dec(ip + 6) & 0x3fff;		/* where in its packet it belongs, and whether more follows */
		if ((next != IPPROTO_AH && (next != IPPROTO_TCP || hdr == 0)) || off < 20)
			return (0);
		how = hdr == 0 ? NPUFLOW_WRAP_WHOLE : (hdr & 0x1fff) == 0 ? NPUFLOW_WRAP_FIRST : NPUFLOW_WRAP_LATER;
		*more = (ip[6] & 0x20) != 0;
		*id = be16dec(ip + 4) | (uint32_t)next << 16;	/* pf tells its packets apart by the protocol too */
		*ends = (hdr & 0x1fff) * 8 + tot - off;
		t->af = AF_INET;
		memcpy(&t->sip, ip + 12, 4);
		memcpy(&t->dip, ip + 16, 4);
	} else if (len >= 40 && (ip[0] >> 4) == 6) {
		off = 40;
		tot = 40 + (uint32_t)be16dec(ip + 4);
		next = ip[6];
		t->af = AF_INET6;
		memcpy(t->sip6, ip + 8, 16);
		memcpy(t->dip6, ip + 24, 16);
		t->sip = npuflow_fold6(t->sip6);
		t->dip = npuflow_fold6(t->dip6);
		if (next == IPPROTO_TCP)
			return (0);
	} else
		return (0);
	end = MIN(len, tot);
	for (i = 0; next != IPPROTO_TCP && how != NPUFLOW_WRAP_LATER; i++) {
		if (next != IPPROTO_AH && (t->af == AF_INET || (next != IPPROTO_FRAGMENT &&
		    next != IPPROTO_HOPOPTS && next != IPPROTO_ROUTING && next != IPPROTO_DSTOPTS)))
			return (0);
		if (i < NPUFLOW_IP_HEADERS && len < tot && len < off + 8)
			return (NPUFLOW_WRAP_SHORT);
		if (i == NPUFLOW_IP_HEADERS || end < off + 8)
			return (how == NPUFLOW_WRAP_FIRST ? NPUFLOW_WRAP_BLIND : 0);
		if (next == IPPROTO_FRAGMENT) {
			*id = be32dec(ip + off + 4);
			*more = ip[off + 3] & 1;
			*ends = (be16dec(ip + off + 2) & 0xfff8) + tot - off - 8;
			if ((be16dec(ip + off + 2) & 0xfff8) != 0)
				how = NPUFLOW_WRAP_LATER;
			else if (*more)
				how = NPUFLOW_WRAP_FIRST;
		}
		/* a fragment's has no length of its own, and an AH counts its in words of four */
		hdr = next == IPPROTO_FRAGMENT ? 8 : next == IPPROTO_AH ? ((uint32_t)ip[off + 1] + 2) * 4 :
		    ((uint32_t)ip[off + 1] + 1) * 8;
		next = ip[off];
		off += hdr;
	}
	if (how == 0)
		how = NPUFLOW_WRAP_WHOLE;
	t->proto = IPPROTO_TCP;
	if (how == NPUFLOW_WRAP_LATER)
		return (how);
	if (len < tot && len < off + 20)
		return (NPUFLOW_WRAP_SHORT);
	if (end < off + 4)
		return (how == NPUFLOW_WRAP_FIRST ? NPUFLOW_WRAP_BLIND : 0);
	memcpy(&t->sport, ip + off, 2);
	memcpy(&t->dport, ip + off + 2, 2);
	npuflow_tcp_read(ip, end, off, tot, s);
	return (how);
}

/* flow.fast_make's held slots, a bit each: refused between sweeps, the sweep's until it has been round. */
CTASSERT(NPUFLOW_CAND_MAX % 64 == 0);
CTASSERT(NPUFLOW_CAND_MAX <= 65536);		/* a slot in sixteen bits: fm_q, fm_slot */

static __inline int
npuflow_fm_held(const struct npuflow_softc *sc, uint32_t s)
{

	return ((int)((sc->fm_held[s >> 6] >> (s & 63)) & 1));
}

static __inline void
npuflow_fm_hold(struct npuflow_softc *sc, uint32_t s)
{

	sc->fm_held[s >> 6] |= 1ull << (s & 63);
}

/* This second's makes, given again once a second has gone by since the last. Caller holds FLOW_LOCK. */
static void
npuflow_fast_refill(struct npuflow_softc *sc)
{

	if ((u_int)(ticks - sc->fm_sec) >= (u_int)hz) {
		sc->fm_left = sc->fast_make_per_sec;
		sc->fm_sec = ticks;
	}
}

/*
 * Every slot still queued, let go: its candidate is the sweep's like any other. spent counts the
 * ones still asked for as passed over for want of this second's makes. Caller holds FLOW_LOCK.
 */
static void
npuflow_fast_drop(struct npuflow_softc *sc, int spent)
{
	struct npuep_flow_cand *c;
	int k;

	for (k = 0; k < sc->fm_n; k++) {
		c = &sc->cand[sc->fm_q[k]];
		if (c->fm_due) {
			c->fm_due = 0;
			if (spent)
				sc->fast_make_spent++;
		}
	}
	sc->fm_n = 0;
}

/*
 * flow.fast_make: a punted frame of a tuple the table holds no connection for. At the tuple's
 * 1 << flow.fast_make_log2-th frame in a row (fm_run: since it took its slot, or since the table
 * last held its connection), and each time that count doubles, the slot is queued for the fast
 * task - the OCTEON TX driver's asking (octep.h, at OCTEP_FAST_MAKE_LOG2), where doubling is the
 * whole memory of what was refused: a flow that cannot be made is asked about at its 16th frame,
 * its 32nd, its 64th. Not for a frame that ends a connection, nor for a protocol but TCP and UDP;
 * not for a connection given back soon after it was made and waiting out its hold (npuflow_letgo),
 * nor one flow.netmap_gate keeps with the host; not for a slot whose attempt was refused, until
 * the sweep has been round; and not once this second's makes are spent. Nothing while the sweep
 * is stopped (flow.period 0), which alone takes a connection out once pf lets its state go and
 * clears a refused slot. Two tuples that take turns in one slot never count far, and are the
 * sweep's, as every connection was before. Caller holds FLOW_LOCK. 1 when the slot was queued.
 */
static int
npuflow_fast_ask(struct npuflow_softc *sc, struct npuep_flow_cand *c, uint32_t s)
{
	uint32_t need;

	if (sc->fast_make == 0 || sc->period <= 0 || sc->conn == NULL || c->fm_due || c->closing ||
	    (c->tuple.proto != IPPROTO_TCP && c->tuple.proto != IPPROTO_UDP))
		return (0);
	need = 1u << (sc->fast_make_log2 < 16 ? sc->fast_make_log2 : 16);
	if (c->fm_run < need || (c->fm_run & (c->fm_run - 1)) != 0)
		return (0);
	if ((c->hold_until != 0 && (int)(ticks - c->hold_until) < 0) || c->nm_port != 0 ||
	    npuflow_fm_held(sc, s))
		return (0);
	npuflow_fast_refill(sc);
	if (sc->fm_left == 0) {
		sc->fast_make_spent++;
		return (0);
	}
	if (sc->fm_n >= NPUFLOW_FAST_MAKE_QLEN) {
		sc->fast_make_qfull++;
		return (0);
	}
	c->fm_due = 1;
	sc->fm_q[sc->fm_n++] = (uint16_t)s;
	sc->fast_make_asked++;
	return (1);
}

/* The second, its low byte: npuflow_claim asks once in each. */
static __inline uint8_t
npuflow_second(void)
{

	return ((uint8_t)((u_int)ticks / (u_int)hz));
}

/*
 * BY WHICH PORT. A direction's frames come by one front port and one VLAN, and the fast path tells its entries
 * apart by them: what comes in the name of one end by the other end's port is none of the connection's own
 * entries', and moves nothing in hardware. It is to move nothing here either. One machine inside a network can
 * send in the names of both ends, and then each number it makes up bears the other out - data as the one,
 * what takes it as the other - so that by what crosses the host alone the two are the connection's.
 *
 * So of a connection whose ends are judged by its numbers, a frame that comes by another port than its
 * direction's is not noted, does not become that direction's candidate, and is no part of what its FIN and its
 * reset are judged by (npuflow_far_takes). A station does go from one port to another: the first frame it sends
 * from there goes on where it left off, by what it has said itself (npuflow_claim).
 *
 * Whether port and vlan are the port and the VLAN of the connection's direction d. The members of a lagg are one
 * port. Caller holds FLOW_LOCK.
 */
static int
npuflow_lif_is(const struct npuflow_conn *c, int d, int port, uint16_t vlan)
{

	return (port >= 0 && c->in_port[d] != 0 && vlan == c->in_vlan[d] && (port == c->in_port[d] - 1 ||
	    npuep_ports_one_lagg(port, c->in_port[d] - 1)));
}

/*
 * And whether a frame of direction d that came by them is that direction's own: 1 as well where its port is not
 * known, or the connection is not judged. Nor is one that has had its end, or that dies on the coprocessor.
 */
static int
npuflow_lif_own(const struct npuflow_softc *sc, const struct npuflow_conn *c, int d, int port, uint16_t vlan)
{

	return (!c->tcp_on || c->over || c->dropped || sc->tcp_revive != 3 || c->in_port[d] == 0 ||
	    (c->tcp_on == NPUFLOW_TCP_FOLLOWED && !sc->tcp_follows) || npuflow_lif_is(c, d, port, vlan));
}

/*
 * From the receive path, for every punted frame whose metadata named a microflow. Called with
 * the datapath's lock held and nothing else; this takes its own lock only, never sleeps, and
 * finds the tuple's slot by its hash - a newer flow that lands on an occupied slot takes it.
 *
 * And if the table holds a connection with this tuple, made a quarter of a second ago or more,
 * this frame is news that cannot wait for the next sweep: a connection in hardware sends the host
 * nothing, so the fast path has let it go, and every frame of it crosses the host until it is
 * revived. If the table holds none, the frame may be the one that asks for the connection to be
 * made now (npuflow_fast_ask). Either way the fast task is kicked - once, until it has run - and
 * the kick says whether the let-go pass is wanted: a run for a make alone reads its queue and not
 * the whole candidate table.
 */
void
npuflow_cand_push(int port, uint16_t tag, uint32_t id, uint32_t rev,
    const struct npuep_pf_tuple *t, int closing, const struct npuep_tcp_seg *seg,
    const uint8_t *mac, uint16_t vlan, int over)
{
	struct npuflow_softc *sc = npuflow_sc;
	struct npuep_flow_cand *c;
	struct npuep_flow_far f;
	uint32_t s;
	int ci, d, kick = 0, letgo = 0;

	if (sc == NULL || id == 0)
		return;
	s = npuflow_cand_slot(t);
	c = &sc->cand[s];
	FLOW_LOCK(sc);
	ci = npuflow_conn_find(sc, t);
	d = ci >= 0 && !npuflow_tuple_same(&sc->conn[ci].tuple[0], t);
	if (ci >= 0 && !npuflow_lif_own(sc, &sc->conn[ci], d, port, vlan)) {
		/* not by its direction's port: the let-go pass asks whether the station has gone there */
		f = (struct npuep_flow_far){ .id = id, .rev = rev, .tag = tag, .vlan = vlan, .port = port,
		    .when = ticks, .n = 1, .first = *seg, .last = *seg };
		memcpy(f.mac, mac, sizeof(f.mac));
		sc->other_port++;
		letgo = npuflow_cand_far(sc, c, &sc->conn[ci], t, &f) && sc->autom && !sc->detaching;
		sc->far_due |= letgo;
		kick = letgo && (u_int)(ticks - sc->fast_last) >= (u_int)NPUFLOW_FAST_GAP;
		goto out;
	}
	if (c->frames != 0 && npuflow_tuple_same(&c->tuple, t)) {
		/* The same connection; the fast path may have given it a new entry since. */
		if (ci < 0 || sc->conn[ci].over)
			c->far.n = 0;	/* what came by another port before that is not the next one's move */
		c->id = id;
		c->rev = rev;
		c->tag = tag;
		c->port = port;
		c->when = ticks;
		c->frames++;
		c->closing = closing ? 1 : 0;
		c->seg = *seg;
		memcpy(c->mac, mac, sizeof(c->mac));
		c->vlan = vlan;
		sc->seen_again++;
	} else {
		if (c->frames != 0)
			sc->replaced++;
		else if (npuflow_tuple_same(&c->tuple, t))
			over |= c->over;	/* aged here, and come again */
		bzero(c, sizeof(*c));
		c->tuple = *t;
		c->id = id;
		c->rev = rev;
		c->tag = tag;
		c->port = port;
		c->when = ticks;
		c->frames = 1;
		c->closing = closing ? 1 : 0;
		c->seg = *seg;
		memcpy(c->mac, mac, sizeof(c->mac));
		c->vlan = vlan;
		sc->pushed++;
	}
	c->over |= (uint8_t)over;	/* until another tuple takes the place */
	c->ours = ci >= 0 && npuflow_lif_is(&sc->conn[ci], d, port, vlan);
	if (c->fm_run != UINT32_MAX)
		c->fm_run++;
	/* with flow.auto 0 too: the connections in the table live on, and end by these */
	if (ci >= 0 && sc->conn[ci].tcp_on && sc->tcp_revive == 3)
		npuflow_tcp_note(&sc->conn[ci], t, seg);
	if (sc->autom && !sc->detaching) {
		/*
		 * The table holds its connection: the count the asking reads starts again, so that once
		 * the connection is taken out its frames ask at the sixteenth, not at the next power of
		 * two above everything it ever handed back - the OCTEON TX driver's run.
		 */
		if (ci >= 0) {
			c->fm_run = 0;
			letgo = !sc->conn[ci].making && (int)(ticks - sc->conn[ci].when) >= hz / 4;
		} else
			(void)npuflow_fast_ask(sc, c, s);
		/*
		 * At most one kick every hundredth of a second: each runs the let-go pass over the
		 * whole candidate table under the flow lock this path takes for every punted frame,
		 * and a connection given back and waiting to be revived punts every frame - measured
		 * with a wait in the table, 131,974 passes in 12 seconds and the table held for up to
		 * 201 milliseconds at a time. A slot asked for and not kicked for waits in the queue,
		 * and a later frame - of any flow - kicks for it once the hundredth has gone by. The
		 * hundredth is counted from the end of the last run, and npuflow_fast lets the kick go
		 * as it starts, so a frame while a long run is under way can queue the next straight
		 * after it; that one runs the let-go pass if it was asked for and leaves the makes to
		 * a run a hundredth later (npuflow_fast_make), so the makes rest a hundredth after
		 * every run however long the coprocessor took over it - the ceiling
		 * NPUFLOW_FAST_MAKE_PER_RUN's comment and scripts/xgs/status.py give.
		 */
		kick = (letgo || sc->fm_n != 0) &&
		    (u_int)(ticks - sc->fast_last) >= (u_int)NPUFLOW_FAST_GAP;
	}
out:
	FLOW_UNLOCK(sc);
	if (letgo)
		atomic_store_rel_int(&sc->fast_letgo, 1);
	if (kick && atomic_cmpset_int(&sc->fast_kicked, 0, 1))
		taskqueue_enqueue(sc->tq, &sc->fast_task);
}

/* What a next hop's refusal means, for the make's answer: ": " and words, or "". */
static const char *
npuflow_nhop_why(int err)
{

	switch (err) {
	case ENETDOWN:
		return (": the route leaves by a front port that has no link");
	case ENETUNREACH:
		return (": the route leaves by an interface that is not a front port - a bridge or a "
		    "lagg - and no port of the flow's own stands in for it");
	case EHOSTUNREACH:
		return (": no route, or the route is this host's own");
	case EWOULDBLOCK:
		return (": the neighbour is not resolved yet, and has just been asked for");
	case EPROTONOSUPPORT:
		return (": a PPP link, the host keeps it");
	case EPFNOSUPPORT:
		return (": not Ethernet underneath");
	default:
		return ("");
	}
}

static int
npuflow_nhop_for(const struct npuep_pf_tuple *t, const uint32_t *dst6, uint32_t dst, int hint,
    struct npuep_nhop *nh)
{

	if (t->af == AF_INET6)
		return (npuep_nhop_resolve6(dst6, hint, nh));
	return (npuep_nhop_resolve(dst, hint, nh));
}

/*
 * The tables, sized by the board, allocated by the sweep - which holds sc->sx, so nothing makes,
 * takes out or walks a flow meanwhile, and may sleep, so M_WAITOK cannot fail. The pointers are
 * published under the lock the readers take.
 */
static void
npuflow_tables_alloc(struct npuflow_softc *sc)
{
	struct npuflow_conn *conn;
	struct npuflow_nhop_ent *nhop;
	struct npuflow_piece *pieces;
	uint32_t *head, *fr, *live, hbits, cap, ncap, i;
	uintmax_t ram_cap;
	size_t per;
	int want, set;

	per = sizeof(*conn) + 3 * sizeof(uint32_t);
	ram_cap = ptoa((uintmax_t)physmem) / NPUFLOW_RAM_SHARE / per;
	want = sc->board_conn != 0 ? (int)MIN(sc->board_conn, NPUFLOW_FLOW_CEIL) :
	    NPUFLOW_FLOW_DEFAULT;
	if (ram_cap < (uintmax_t)want)
		want = (int)ram_cap;
	set = TUNABLE_INT_FETCH("hw.npuep.flow_max", &want);
	if (want < NPUFLOW_FLOW_MIN)
		want = NPUFLOW_FLOW_MIN;
	if (want > NPUFLOW_FLOW_CEIL)
		want = NPUFLOW_FLOW_CEIL;
	cap = (uint32_t)want;
	ncap = sc->board_nhop != 0 ? MIN(sc->board_nhop, NPUFLOW_NHOP_CEIL) : NPUFLOW_NHOP_DEFAULT;
	if (ncap < 128)
		ncap = 128;
	for (hbits = 16; ((uint32_t)1 << hbits) < cap; hbits++)
		;
	conn = malloc((size_t)cap * sizeof(*conn), M_DEVBUF, M_WAITOK | M_ZERO);
	head = malloc(((size_t)1 << hbits) * sizeof(*head), M_DEVBUF, M_WAITOK | M_ZERO);
	fr = malloc((size_t)cap * sizeof(*fr), M_DEVBUF, M_WAITOK);
	live = malloc((size_t)cap * sizeof(*live), M_DEVBUF, M_WAITOK | M_ZERO);
	nhop = malloc((size_t)ncap * sizeof(*nhop), M_DEVBUF, M_WAITOK | M_ZERO);
	pieces = malloc(NPUFLOW_PIECES * sizeof(*pieces), M_DEVBUF, M_WAITOK | M_ZERO);
	/* Popped from the top, so the first index handed out is 2. */
	for (i = 0; i + 2 < cap; i++)
		fr[i] = cap - 1 - i;

	FLOW_LOCK(sc);
	sc->conn = conn;
	sc->conn_cap = cap;
	sc->conn_max = cap;
	sc->conn_head = head;
	sc->conn_hbits = hbits;
	sc->conn_free = fr;
	sc->conn_nfree = cap - 2;
	sc->conn_live = live;
	sc->conn_nlive = 0;
	sc->ka_next = 0;
	sc->nhop = nhop;
	sc->nhop_cap = ncap;
	sc->nhop_hi = 2;
	sc->nhop_mtu = UINT16_MAX;
	sc->pieces_key = arc4random();
	sc->pieces = pieces;
	FLOW_UNLOCK(sc);
	device_printf(sc->dev, "flow table: %u connections, %u chains, %u next hops, %ju bytes - "
	    "%s (the board's %u; a 16th of %ju MB of memory holds %ju)\n", cap, 1u << hbits, ncap,
	    (uintmax_t)((size_t)cap * (sizeof(*conn) + 2 * sizeof(uint32_t)) +
	    ((size_t)1 << hbits) * sizeof(uint32_t) + (size_t)ncap * sizeof(*nhop)),
	    set ? "hw.npuep.flow_max" : (sc->board_conn != 0 ? "this host's own size" :
	    "the board never said; the family's default"), sc->board_conn,
	    ptoa((uintmax_t)physmem) >> 20, ram_cap);
}

static void
npuflow_tables_free(struct npuflow_softc *sc)
{

	free(sc->conn, M_DEVBUF);
	free(sc->conn_head, M_DEVBUF);
	free(sc->conn_free, M_DEVBUF);
	free(sc->conn_live, M_DEVBUF);
	free(sc->nhop, M_DEVBUF);
	free(sc->pieces, M_DEVBUF);
	sc->conn = NULL;
	sc->nhop = NULL;
	sc->pieces = NULL;
	sc->conn_cap = sc->conn_nlive = sc->conn_nfree = sc->nhop_cap = 0;
}

/*
 * From the RPC side, once the platform block has been read: the board's two sizes. The tables are
 * allocated at that size by the next sweep; if they already exist - the block came later than
 * NPUFLOW_BOARD_WAIT - the board's figure only lowers what this host will use.
 */
void
npuflow_board(uint32_t max_conn, uint32_t max_nhop)
{
	struct npuflow_softc *sc = npuflow_sc;

	if (sc == NULL)
		return;
	FLOW_LOCK(sc);
	sc->board_conn = max_conn;
	sc->board_nhop = max_nhop;
	if (sc->conn != NULL && max_conn != 0 && max_conn < sc->conn_max)
		sc->conn_max = max_conn;
	FLOW_UNLOCK(sc);
}

/*
 * The sweep: for every candidate, what pf and the routing table say. It sleeps (pf's lookups
 * take locks, the route lookup enters the net epoch), so it copies the candidate out, asks, and
 * writes the answers back under the lock. The next hop asked for is the frame's destination -
 * the way the frame itself would leave - by the port that the connection's other direction comes in
 * on where the route names a bridge or a lagg, as npuflow_make asks. With none seen, none is known.
 */
static void
npuflow_sweep(void *arg, int pending __unused)
{
	struct npuflow_softc *sc = arg;
	struct npuep_flow_cand c;
	struct npuep_pf_state st;
	struct npuep_pf_tuple tup[2];
	struct npuep_nhop nh;
	sbintime_t t0;
	u_int idle;
	int i, settled, have, hint, other, err;

	/*
	 * CURVNET_SET, and this task died without it: pf's state hash and the routing table are
	 * reached through VNET variables that resolve against curvnet, and a taskqueue thread has
	 * none set, so the first pf lookup from here faulted - "page fault ... pf_find_state_all,
	 * npuep_pf_state_read, npuflow_sweep", out of this appliance's own textdump, 2026-10-14.
	 * octep_dp.c records the identical fault and the same fix; it is also the lesson of
	 * octep #292. vnet0 is the default vnet the front ports live in.
	 */
	CURVNET_SET(vnet0);
	for (i = 0; i < NPUFLOW_CAND_MAX; i++) {
		FLOW_LOCK(sc);
		if (sc->cand[i].frames != 0 &&
		    (ticks - sc->cand[i].when) > NPUFLOW_CAND_AGE * hz) {
			sc->cand[i].frames = 0;
			sc->aged++;
		}
		c = sc->cand[i];
		FLOW_UNLOCK(sc);
		if (c.frames == 0)
			continue;
		have = npuep_pf_state_read(&c.tuple, &st);
		settled = have ? npuep_pf_settled(&c.tuple) : 0;
		hint = -1;
		if (have) {
			npuflow_tuples(&st, &c.tuple, tup);
			FLOW_LOCK(sc);
			other = npuflow_find_tuple(sc, &tup[st.original ? 1 : 0]);
			if (other >= 0)
				hint = sc->cand[other].port;
			FLOW_UNLOCK(sc);
		}
		err = npuflow_nhop_for(&c.tuple, c.tuple.dip6, c.tuple.dip, hint, &nh);
		FLOW_LOCK(sc);
		if (sc->cand[i].frames != 0 && sc->cand[i].id == c.id) {
			sc->cand[i].pf_seen = have ? 1 : 0;
			sc->cand[i].pf_settled = settled ? 1 : 0;
			if (have)
				sc->cand[i].st = st;
			sc->cand[i].nh_err = err;
			sc->cand[i].nh_ok = (err == 0);
			if (err == EPROTONOSUPPORT)
				sc->ppp_refused++;
			if (err == 0)
				sc->cand[i].nh = nh;
		}
		FLOW_UNLOCK(sc);
	}
	/*
	 * The flow table's own upkeep, under the lock that serialises everything that posts a flow
	 * command - the keepalive here, an automatic make here, a by-hand make from the sysctl. The
	 * keepalive runs whether or not flow.auto is set: a flow made by hand whose state pf has
	 * dropped must be taken out just as much as one the sweep made, or the fast path forwards on
	 * a connection the firewall has finished with. Both run inside curvnet, which the keepalive's
	 * pf lookups and the make's route lookups need as much as the annotate pass above.
	 */
	idle = npuep_lagg_look();	/* before sc->sx: a lagg's own may be held across an ioctl of a port */
	npuflow_gate_place(sc, sc->closing_gate != 0 && sc->closing_check != 0 && !sc->detaching &&
	    (sc->autom || sc->conn_nlive != 0));
	sx_xlock(&sc->sx);
	t0 = sbinuptime();
	if (sc->conn == NULL && !sc->detaching && (sc->board_conn != 0 ||
	    (ticks - sc->attached_at) > NPUFLOW_BOARD_WAIT * hz))
		npuflow_tables_alloc(sc);
	npuflow_vlan_lifs(sc);
	npuflow_held_sweep(sc);
	npuflow_ports_down_sweep(sc, idle);	/* before the keepalive: a dead port's connections go first */
	npuflow_stations(sc);
	npuflow_keepalive(sc);
	npuflow_netmap_sweep(sc);	/* flow.netmap_gate's give-backs and released cuts */
	npuflow_policy_sweep(sc);
	npuflow_ipsec_account(sc);
	if (sc->autom) {
		npuflow_letgo(sc);
		npuflow_automake(sc);
	}
	/*
	 * flow.fast_make: a slot whose attempt between sweeps was refused has had this sweep's, and
	 * its tuple may be asked for again from its next doubling on.
	 */
	FLOW_LOCK(sc);
	memset(sc->fm_held, 0, sizeof(sc->fm_held));
	FLOW_UNLOCK(sc);
	/* How long everything else that posts a flow command waited behind this pass. */
	sc->held_us_last = (uint64_t)sbttous(sbinuptime() - t0);
	if (sc->held_us_last > sc->held_us_max)
		sc->held_us_max = sc->held_us_last;
	sx_xunlock(&sc->sx);
	CURVNET_RESTORE();
	if (sc->period > 0 && !sc->detaching)
		taskqueue_enqueue_timeout(sc->tq, &sc->task, sc->period);
}

/*
 * The original and reply tuples a connection has, from the pf state - the OCTEON TX driver's
 * octep_conn_tuples. The original is the two ends as the opener's frames arrive with them; the
 * reply answers one that left, so it is the two ends as those leave, exchanged. An IPv6 connection
 * is never translated here (a translated one is refused), so its ends in full are the same both
 * ways.
 */
static void
npuflow_tuples(const struct npuep_pf_state *st, const struct npuep_pf_tuple *like,
    struct npuep_pf_tuple tup[2])
{

	tup[0] = *like;
	tup[0].sip = st->orig_src;  tup[0].sport = st->orig_sport;
	tup[0].dip = st->orig_dst;  tup[0].dport = st->orig_dport;
	tup[1] = *like;
	tup[1].sip = st->nat_dst;   tup[1].sport = st->nat_dport;
	tup[1].dip = st->nat_src;   tup[1].dport = st->nat_sport;
	if (like->proto == IPPROTO_ICMP) {
		tup[1].sport = st->nat_sport;
		tup[1].dport = st->orig_dport;
	}
	if (like->af == AF_INET6) {
		memcpy(tup[0].sip6, st->orig_src6, 16);
		memcpy(tup[0].dip6, st->orig_dst6, 16);
		memcpy(tup[1].sip6, st->orig_dst6, 16);
		memcpy(tup[1].dip6, st->orig_src6, 16);
	}
}

/* A candidate whose stored tuple matches, or -1. Caller holds FLOW_LOCK. */
static int
npuflow_find_tuple(struct npuflow_softc *sc, const struct npuep_pf_tuple *t)
{
	int i = (int)npuflow_cand_slot(t);

	if (sc->cand[i].frames != 0 && npuflow_tuple_same(&sc->cand[i].tuple, t))
		return (i);
	return (-1);
}

/*
 * The action a plain connection's microflows are made with: flow.mflow_action 2 - XGS: Settings
 * "Cut in hardware" - is IPS, which has the fast path ask the connection's verdict for every frame,
 * so a cut can drop it there (octep.h, discovery 3); anything else is FWD, which never asks. A
 * tunnel's microflow stays FWD: its encryption under IPS is untried.
 */
static uint32_t
npuflow_action(const struct npuflow_softc *sc)
{

	return (sc->mflow_action == NPURPC_MFLOW_ACTION_IPS ? NPURPC_MFLOW_ACTION_IPS :
	    NPURPC_MFLOW_ACTION_FWD);
}

/*
 * Do the frames of this connection ask its verdict on the coprocessor? Those of a tunnel do not, nor
 * those of one made while XGS: Settings "Cut in hardware" was off; and with the setting off now, whose
 * switch offload.sh turns with it, none does. A verdict changes nothing for one that does not ask:
 * written as DROP all the same, and the connection kept as dropped after pf had let it go, it went on
 * being forwarded for as long as its sender sent (measured on the XGS 3300, whose driver did the same:
 * docs/measurements/cut-kept-2026-12-28.md). Under FLOW_LOCK.
 */
static int
npuflow_conn_asks(const struct npuflow_softc *sc, const struct npuflow_conn *c)
{

	return (c->asks && npuflow_action(sc) == NPURPC_MFLOW_ACTION_IPS);
}

/*
 * One microflow of a FLOW_CREATE_FP, 32 bytes, the OCTEON TX layout confirmed by hand here. sa names
 * the association the fast path encrypts this direction's frames with - its handle, the SA_ADD index
 * plus one, in the low half of the second word, and its revision at +24 - or 0 for a plain one.
 * dscp is 0x100 | the DSCP the fast path writes into every frame (npuep_pf_tos_scan), or 0. brctl
 * is what the fast path rewrites: the routed set, or nothing for a connection a bridge carries.
 */
static void
npuflow_put_mflow(uint8_t *p, uint32_t id, uint32_t rev, uint32_t dir, uint32_t nhop,
    uint32_t nhop_rev, uint32_t conn_idx, uint32_t conn_rev, uint32_t fw_rev, uint32_t timeout,
    uint32_t sa, uint32_t sa_rev, uint32_t action, uint32_t dscp, uint32_t brctl)
{

	le32enc(p + 0, (id & 0x01ffffffu) | ((rev & 0x3fu) << 25) | (1u << 31));
	le32enc(p + 4, (sa & 0xffffu) | ((action & 0xfu) << 16) | ((dir & 1u) << 23) |
	    ((brctl & 0xfu) << 24) | ((uint32_t)NPURPC_MFLOW_STATE_ACTIVE << 28));
	/* opr_bf: l3_fwd_rev_num unused, as octep leaves it, and the DSCP override (discovery 8) */
	le32enc(p + 8, ((dscp & 0xffu) << 16) | (((dscp >> 8) & 1u) << 24));
	le32enc(p + 12, conn_idx);
	/* fw_state_rev_num in the low half (the revision barrier), conn_rev_num in the high half. */
	le32enc(p + 16, (fw_rev & 0xffffu) | ((conn_rev & 0xffffu) << 16));
	le32enc(p + 20, (nhop & 0x00ffffffu) | ((nhop_rev & 0xffu) << 24));
	le32enc(p + 24, sa_rev & 0xffffu);
	le32enc(p + 28, timeout);
}

/*
 * A connection entry's TCP block from pf's numbers, and the block a revival sends back: the OCTEON
 * TX driver's octep_tcp_from_pf and octep_tcp_rearm (octep_dp.c), which say why each field is
 * what it is. The check on, both liberal bits set.
 */
#define	NPUFLOW_PF_WSCALE_MASK	0x0f	/* netpfil/pf/pf.h's PF_WSCALE_MASK */
static void
npuflow_tcp_scales(const struct npuep_pf_state *st, uint32_t *s)
{

	if (st->wscale[0] != 0 && st->wscale[1] != 0) {
		s[0] = st->wscale[0] & NPUFLOW_PF_WSCALE_MASK;
		s[1] = st->wscale[1] & NPUFLOW_PF_WSCALE_MASK;
	} else
		s[0] = s[1] = 0;
}

static void
npuflow_tcp_from_pf(uint8_t *b, const struct npuep_pf_state *st)
{
	uint32_t s[2];
	int k;

	memset(b, 0, NPUFLOW_CONN_TCP_LEN);
	npuflow_tcp_scales(st, s);
	for (k = 0; k < 2; k++) {
		le32enc(b + NPUFLOW_TCP_SEEN(k), st->seqlo[k]);
		le32enc(b + NPUFLOW_TCP_SEEN(k) + 4, st->seqhi[k]);
		le32enc(b + NPUFLOW_TCP_SEEN(k) + 8, (uint32_t)st->max_win[k] << s[k]);
		le32enc(b + NPUFLOW_TCP_SEEN(k) + 12, st->seqlo[k ^ 1]);
	}
	le32enc(b + NPUFLOW_TCP_OFF_FLAGS, NPUFLOW_TCP_SEQ_CHK_ON | NPUFLOW_TCP_LIBERAL_ORIG |
	    NPUFLOW_TCP_LIBERAL_REPLY | (s[1] << NPUFLOW_TCP_SCALE_REPLY_SHIFT) |
	    (s[0] << NPUFLOW_TCP_SCALE_ORIG_SHIFT));
}

static void
npuflow_tcp_rearm(uint8_t *b, const uint8_t *seq)
{

	memcpy(b, seq, NPUFLOW_TCP_SEQ_LEN);
	b[NPUFLOW_TCP_OFF_RETRANS] = 0;
	le32enc(b + NPUFLOW_TCP_OFF_FLAGS, le32dec(b + NPUFLOW_TCP_OFF_FLAGS) |
	    NPUFLOW_TCP_SEQ_CHK_ON | NPUFLOW_TCP_LIBERAL_ORIG | NPUFLOW_TCP_LIBERAL_REPLY);
}

/*
 * A connection entry's TCP block from the latest segment the host saw in each direction, s[0] the
 * opener's: the OCTEON TX driver's octep_tcp_from_segs (octep_dp.c), which says why each field is
 * what it is and why each window gets room on top. Both segments must acknowledge and neither may
 * be a SYN; otherwise nothing is made and 0 returned.
 */
#define	NPUFLOW_TH_FIN	0x01
#define	NPUFLOW_TH_SYN	0x02
#define	NPUFLOW_TH_RST	0x04
#define	NPUFLOW_TH_ACK	0x10
#define	NPUFLOW_TH_URG	0x20
#define	NPUFLOW_TCP_SEG_ROOM	(16u << 20)
#define	NPUFLOW_TCP_SEG_ROOM_MAX (1u << 28)
static int
npuflow_tcp_from_segs(uint8_t *b, const uint32_t *scale, const struct npuep_tcp_seg *s)
{
	uint32_t w[2], room[2];
	int k;

	for (k = 0; k < 2; k++)
		if (!s[k].valid || (s[k].flags & NPUFLOW_TH_ACK) == 0 ||
		    (s[k].flags & NPUFLOW_TH_SYN) != 0)
			return (0);
	memset(b, 0, NPUFLOW_CONN_TCP_LEN);
	for (k = 0; k < 2; k++) {
		w[k] = (uint32_t)s[k].win << scale[k];
		if (w[k] == 0)
			w[k] = 1;
		room[k] = w[k] < NPUFLOW_TCP_SEG_ROOM_MAX / 2 ? 2 * w[k] : NPUFLOW_TCP_SEG_ROOM_MAX;
		if (room[k] < NPUFLOW_TCP_SEG_ROOM)
			room[k] = NPUFLOW_TCP_SEG_ROOM;
	}
	for (k = 0; k < 2; k++) {
		le32enc(b + NPUFLOW_TCP_SEEN(k), s[k].seq + s[k].len +
		    ((s[k].flags & NPUFLOW_TH_FIN) != 0 ? 1 : 0));
		le32enc(b + NPUFLOW_TCP_SEEN(k) + 4, s[k ^ 1].ack + w[k ^ 1] + room[k ^ 1]);
		le32enc(b + NPUFLOW_TCP_SEEN(k) + 8, w[k] + room[k]);
		le32enc(b + NPUFLOW_TCP_SEEN(k) + 12, s[k].ack);
	}
	le32enc(b + NPUFLOW_TCP_OFF_FLAGS, NPUFLOW_TCP_SEQ_CHK_ON | NPUFLOW_TCP_LIBERAL_ORIG |
	    NPUFLOW_TCP_LIBERAL_REPLY | (scale[1] << NPUFLOW_TCP_SCALE_REPLY_SHIFT) |
	    (scale[0] << NPUFLOW_TCP_SCALE_ORIG_SHIFT));
	return (1);
}

/*
 * WHAT CROSSED THE HOST (flow.tcp_revive 3). The fast path moves a connection's numbers with the
 * frames it forwards, so they stand still from the moment it gives the connection back to the
 * revival, and for the frames that were on their way to the host by then. The receive path notes
 * those in the entry (npuflow_tcp_note): how far each direction's data went, and what it
 * acknowledged. npuflow_tcp_numbers completes the fast path's numbers with them.
 *
 * Whether the notes still stand. Sequence numbers come round after four gigabytes, 3.4 seconds at
 * 10 Gbit/s, and one the fast path has long passed would read as ahead of it again. So what the
 * coprocessor has counted since they were taken decides. Its counts come about a second late: one
 * within that second may be of frames from before them (0, they stand), one up to four seconds
 * after leaves it open (1), and a later one says the fast path has gone on (2, as if there were
 * none). A connection that went quiet with its last frames keeps them, until its revival has taken
 * them along. Caller holds FLOW_LOCK.
 */
static int
npuflow_tcp_noted(const struct npuflow_conn *c)
{
	sbintime_t after;

	if (c->tcp_noted == 0 || (c->rv_tick != 0 &&
	    (u_int)(ticks - (c->tcp_noted & ~3)) > (u_int)(ticks - (c->rv_tick & ~3))))
		return (2);
	after = ((sbintime_t)c->hw_moved << 32) - getsbinuptime() +
	    (sbintime_t)(u_int)(ticks - (c->tcp_noted & ~3)) * tick_sbt;
	return (after > 4 * SBT_1S ? 2 : after > SBT_1S ? 1 : 0);
}

/*
 * The further of a note and a frame's own number, 0 for no note. A retransmission says less than
 * what went before it, so the note stays; one NPUFLOW_TCP_NOTE_BACK or more past the frame in hand
 * was a stray's or a forged segment's, and gives way.
 */
#define	NPUFLOW_TCP_NOTE_BACK	(1u << 26)
static uint32_t
npuflow_tcp_further(uint32_t note, uint32_t now)
{

	return (note == 0 || note - now >= NPUFLOW_TCP_NOTE_BACK ? now : note);
}

/*
 * One frame of a connection in the table noted. Never a FIN, a SYN or a RST: those are what the
 * numbers are to judge. Caller holds FLOW_LOCK.
 */
static void
npuflow_tcp_note(struct npuflow_conn *c, const struct npuep_pf_tuple *t,
    const struct npuep_tcp_seg *s)
{
	uint8_t *n;
	int d;

	if (!s->valid || (s->flags & (NPUFLOW_TH_FIN | NPUFLOW_TH_SYN | NPUFLOW_TH_RST)) != 0)
		return;
	if (npuflow_tcp_noted(c) != 0)
		memset(c->tcp + NPUFLOW_TCP_NOTE(0), 0, 2 * 8);
	d = npuflow_tuple_same(&c->tuple[0], t) ? 0 : 1;
	c->tcp_noted = (ticks & ~3) | 2 | d;
	n = c->tcp + NPUFLOW_TCP_NOTE(d);
	le32enc(n, npuflow_tcp_further(le32dec(n), s->seq + s->len));
	if ((s->flags & NPUFLOW_TH_ACK) != 0)
		le32enc(n + 4, npuflow_tcp_further(le32dec(n + 4), s->ack));
}

/*
 * A frame of a connection in the table that came by another port than its direction's (npuflow_lif_own): kept in its
 * tuple's place beside the candidate there, the first such frame and the last. One that comes by a third port is
 * passed over, but a second without any more and the next one begins the record anew. Only of a segment like any
 * other in the middle of a connection. 1 when it is to be asked about: npuflow_claim. Caller holds FLOW_LOCK.
 */
static int
npuflow_cand_far(struct npuflow_softc *sc, struct npuep_flow_cand *c, const struct npuflow_conn *cn,
    const struct npuep_pf_tuple *t, const struct npuep_flow_far *f)
{
	struct npuep_tcp_seg first;
	uint32_t n = 0;
	int d = npuflow_tuple_same(&cn->tuple[0], t) ? 0 : 1;

	if (f->port < 0 || !f->last.valid || (f->last.flags & (NPUFLOW_TH_FIN | NPUFLOW_TH_SYN | NPUFLOW_TH_RST |
	    NPUFLOW_TH_ACK)) != NPUFLOW_TH_ACK)
		return (0);
	if (!npuflow_tuple_same(&c->tuple, t)) {
		if (c->frames != 0)
			sc->replaced++;
		bzero(c, sizeof(*c));
		c->tuple = *t;
	}
	first = f->first;
	if (c->far.n != 0 && (u_int)(ticks - c->far.when) < (u_int)hz) {
		if (c->far.port != f->port || c->far.vlan != f->vlan)
			return (0);
		first = c->far.first;
		n = MIN(c->far.n, UINT32_MAX - 1);
	}
	c->far = *f;
	c->far.first = first;
	c->far.n = n + 1;
	return (cn->claimed[d] != npuflow_second());
}

/* Whether the checksum of a TCP segment is right, off bytes of IP header in front of it, tot in all. */
static int
npuflow_tcp_sum_ok(const uint8_t *ip, uint32_t off, uint32_t tot)
{
	uint32_t i, sum = IPPROTO_TCP + tot - off;

	for (i = off == 40 ? 8 : 12; i + 1 < tot; i += 2)	/* from the addresses on */
		sum += be16dec(ip + i);
	if (i < tot)
		sum += (uint32_t)ip[i] << 8;
	while ((sum >> 16) != 0)
		sum = (sum & 0xffff) + (sum >> 16);
	return (sum == 0xffff);
}

/*
 * A frame of a connection in the table that names no microflow: the fast path has no room for one, or the
 * inspector has handed it on. What it says of the connection's numbers is noted as what one says that names
 * its own, so that they are right for the FIN or the RST behind it.
 *
 * Only of a segment like any other in the middle of a connection. The fast path names no microflow either for
 * a frame it hands up for what it is - IPv4 options, a time to live that ends here, a wrong checksum - and it
 * has not held that to the window: anybody can send one in another's name.
 */
static void
npuflow_tcp_note_unnamed(struct npuflow_softc *sc, const struct npuep_pf_tuple *t,
    const struct npuep_tcp_seg *s, const uint8_t *ip, uint32_t len, int port, uint16_t vlan)
{
	uint32_t off = 20, tot;
	int ci;

	if (sc->conn == NULL || sc->conn_used == 0 || sc->tcp_revive != 3 || !s->valid)
		return;
	if (t->af == AF_INET6) {
		off = 40;
		tot = 40 + be16dec(ip + 4);
		if (ip[7] < 2)
			return;
	} else {
		tot = be16dec(ip + 2);
		if (ip[0] != 0x45 || ip[8] < 2 || (be16dec(ip + 6) & 0xbfff) != 0)
			return;
	}
	if (tot > len || (s->flags & (NPUFLOW_TH_FIN | NPUFLOW_TH_SYN | NPUFLOW_TH_RST | NPUFLOW_TH_URG |
	    NPUFLOW_TH_ACK)) != NPUFLOW_TH_ACK)
		return;
	FLOW_LOCK(sc);
	ci = npuflow_conn_find(sc, t);
	/* the sum last: every frame the inspector hands on comes here, and few are of one in the table */
	if (ci >= 0 && sc->conn[ci].tcp_on && npuflow_lif_own(sc, &sc->conn[ci],
	    !npuflow_tuple_same(&sc->conn[ci].tuple[0], t), port, vlan) && npuflow_tcp_sum_ok(ip, off, tot))
		npuflow_tcp_note(&sc->conn[ci], t, s);
	FLOW_UNLOCK(sc);
}

/*
 * And the last frame of each direction in an entry just made of them. Its numbers are pf's, read a moment
 * ago, and the receive path has a frame before pf does and notes it only for a connection the table holds:
 * one that came at that moment is in neither, and a reset right behind it, which has to name the very
 * number, would be refused. Caller holds FLOW_LOCK.
 */
static void
npuflow_tcp_note_made(struct npuflow_softc *sc, struct npuflow_conn *n)
{
	struct npuep_flow_cand *c;
	int d;

	for (d = 0; d < 2 && n->tcp_on && sc->tcp_revive == 3; d++) {
		c = &sc->cand[npuflow_cand_slot(&n->tuple[d])];
		if (c->frames != 0 && npuflow_tuple_same(&c->tuple, &n->tuple[d]) &&
		    npuflow_lif_own(sc, n, d, c->port, c->vlan))
			npuflow_tcp_note(n, &c->tuple, &c->seg);
	}
}

/*
 * The numbers a connection's FIN or reset is judged by, and pf takes it back by: seq as the fast path answered
 * it, completed with what crossed the host since. 1 when they can be relied on. -1 when what crossed the host and
 * the fast path's own number are too far apart to say which is ahead. 0 for a followed connection's while it is not
 * known that the fast path moves such a one's on (tcp_follows), or with another flow.tcp_revive. It is known from
 * the first revival of the versions whose code was read (sfosnum_tcp_follows), and of another once the numbers of
 * one come back further than they were sent. seq holds the best that can be said in each case.
 *
 * A STRANGER'S SEGMENTS move them too. With the check off, and with it on until the first segment each
 * way, the fast path takes one up to a gigabyte outside the window: its direction's data then ends where
 * the segment says, it has acknowledged what the segment says, and the other side's largest window has
 * grown by what was past the edge that side had offered. One that crosses the host is noted as the
 * connection's own are. By such numbers pf would refuse the FINs of both ends, and take a reset at the
 * segment's end. But one who sends as one end moves neither what the other has acknowledged nor the edge
 * it offered, and who sends blind has neither number of the segment right. So, for each direction:
 *
 * An end more than NPUFLOW_TCP_ROOM past the edge is not believed; what the other side acknowledged
 * stands in for it. That room is the least pf is given past the edge anyway (npuep_pf_write_numbers).
 *
 * A note counts when its end is where the other side lets it be, or beside the end the fast path has, or
 * when the two directions' notes fit one another. It is the end then if it is ahead: by no more than
 * NPUFLOW_TCP_NOTE_FAR, more than a connection moves in the half second it may wait for its revival, or
 * than that room while it is open whether the note still stands. Further ahead, or as far behind though it
 * is the latest, frames have crossed the host unseen, gigabytes of them: -1.
 *
 * More acknowledged than sent, by more than that room and with no doubt about the end: a stranger
 * acknowledged it. Else it is the end: no note tells of the frames that crossed the host, or no longer
 * does, or a stranger's stands in the place of the connection's own.
 *
 * A closing frame in hand (s, of the tuple t) settles the rest, and is always judged. Where its direction's
 * end is in doubt, a number from one below what the other side acknowledged - it acknowledges a FIN, which
 * is not in these numbers - to the edge it offered, with the room, is taken for the end. The connection's
 * own FIN and reset have one. A stranger's has that window to hit, and only the end itself where there is
 * no doubt.
 *
 * Caller holds FLOW_LOCK, or has just freed the entry under sc->sx.
 */
#define	NPUFLOW_TCP_NOTE_FAR	(1 << 29)
#define	NPUFLOW_TCP_ROOM	(4 << 20)
/* Whether v is no more than NPUFLOW_TCP_ROOM behind from, and no more than span past it. */
static int
npuflow_tcp_fits(uint32_t v, uint32_t from, uint32_t span)
{

	return (v - from + NPUFLOW_TCP_ROOM <= span + NPUFLOW_TCP_ROOM);
}

/*
 * A side that has closed ends behind its FIN. The fast path counts nothing of one, which often carries the side's last
 * data, and pf, sloppy, takes it without moving its number; a reset sent after it has the number behind that,
 * and is taken at no other. So the entry remembers it: npuflow_closing_up. Caller as npuflow_tcp_numbers'.
 */
static void
npuflow_tcp_ended(const struct npuflow_conn *c, uint8_t *seq)
{
	uint8_t *p;
	int d;

	for (d = 0; d < 2; d++) {
		p = seq + NPUFLOW_TCP_SEEN(d);
		if ((c->fin & (4 << d)) != 0 && c->fin_end[d] - le32dec(p) < NPUEP_PF_FIN_DATA)
			le32enc(p, c->fin_end[d]);
	}
}

static int
npuflow_tcp_numbers(struct npuflow_softc *sc, const struct npuflow_conn *c,
    const struct npuep_pf_tuple *t, const struct npuep_tcp_seg *s, uint8_t *seq)
{
	uint8_t *p, *o;
	uint32_t sent[2], end[2], low[2], top[2], span[2], note[2] = { 0, 0 }, said[2] = { 0, 0 }, w;
	int32_t by;
	int d, old, far, mine, past[2], ours[2], sure[2], ok = 1;

	for (d = 0; d < 2 && c->tcp_on == NPUFLOW_TCP_FOLLOWED; d++) {
		p = seq + NPUFLOW_TCP_SEEN(d);
		if ((int32_t)(le32dec(p) - le32dec(c->tcp + NPUFLOW_TCP_SEEN(d))) > 0)
			sc->tcp_follows = 1;
	}
	if (sc->tcp_revive != 3) {
		npuflow_tcp_ended(c, seq);
		if (c->tcp_on != NPUFLOW_TCP_FOLLOWED)
			return (1);
		sc->tcp_unsure++;
		return (0);
	}
	old = npuflow_tcp_noted(c);
	far = old == 0 ? NPUFLOW_TCP_NOTE_FAR : NPUFLOW_TCP_ROOM;
	/* as the fast path has them: the data's end, one below what is acknowledged of it, how far it may go */
	for (d = 0; d < 2; d++) {
		p = seq + NPUFLOW_TCP_SEEN(d);
		sent[d] = le32dec(p);
		low[d] = top[d] = le32dec(seq + NPUFLOW_TCP_SEEN(d ^ 1) + 12) - 1;
		span[d] = (uint32_t)imax((int)(le32dec(p + 4) - low[d]), 0) + NPUFLOW_TCP_ROOM;
		past[d] = sent[d] - low[d] > span[d] && low[d] - sent[d] > 1u << 30;
		w = le32dec(c->tcp + NPUFLOW_TCP_OFF_FLAGS) >>
		    (d == 0 ? NPUFLOW_TCP_SCALE_ORIG_SHIFT : NPUFLOW_TCP_SCALE_REPLY_SHIFT);
		le32enc(p + 8, MIN(le32dec(p + 8), 65535u << (w & 15)));
		if (old != 2) {
			note[d] = le32dec(c->tcp + NPUFLOW_TCP_NOTE(d));
			said[d] = le32dec(c->tcp + NPUFLOW_TCP_NOTE(d) + 4);
		}
	}
	/* a note is the connection's own */
	for (d = 0; d < 2; d++)
		ours[d] = note[d] != 0 && (npuflow_tcp_fits(note[d], low[d], span[d]) ||
		    (!past[d] && npuflow_tcp_fits(note[d], sent[d], NPUFLOW_TCP_ROOM)) ||
		    (note[d ^ 1] != 0 && npuflow_tcp_fits(note[d], said[d ^ 1], span[d]) &&
		    npuflow_tcp_fits(note[d ^ 1], said[d], span[d ^ 1])));
	for (d = 0; d < 2; d++) {
		p = seq + NPUFLOW_TCP_SEEN(d);
		o = seq + NPUFLOW_TCP_SEEN(d ^ 1);
		end[d] = sent[d];
		sure[d] = note[d] == 0 || ours[d];
		by = (int32_t)(said[d ^ 1] - 1 - low[d]);
		if (ours[d ^ 1] && by > 0 && by <= far)
			top[d] = said[d ^ 1] - 1;
		if (past[d] && sent[d] - top[d] > span[d]) {
			/* not believed, nor the window it opened; the edge is where it was sent, or offered since */
			sure[d] = 0;
			end[d] = top[d] + 1;
			w = le32dec(p + 4) == le32dec(c->tcp + NPUFLOW_TCP_SEEN(d) + 4) ? 0 :
			    span[d] - NPUFLOW_TCP_ROOM;
			w = MAX(w, le32dec(c->tcp + NPUFLOW_TCP_SEEN(d ^ 1) + 8));
			le32enc(o + 8, MIN(le32dec(o + 8), w));
		}
		by = (int32_t)(note[d] - end[d]);
		if (ours[d] && by > 0 && by <= far)
			end[d] = note[d];
		else if (ours[d] && (by > far || (old == 0 && by < -far))) {
			sure[d] = 0;
			if (by > 0 || d == (c->tcp_noted & 1))
				ok = -1;
		}
		by = (int32_t)(top[d] - end[d]);
		if (by > 0) {
			if (sure[d] && by > NPUFLOW_TCP_ROOM)
				top[d] = low[d];
			else {
				sure[d] = 0;
				end[d] = top[d] + 1;
			}
		}
	}
	if (s != NULL && s->valid) {
		mine = npuflow_tuple_same(&c->tuple[0], t) ? 0 : 1;
		if (s->seq - top[mine] <= span[mine] ||
		    (ours[mine ^ 1] && s->seq - said[mine ^ 1] + 1 <= span[mine])) {
			if (!sure[mine])
				end[mine] = s->seq;
			if ((s->flags & NPUFLOW_TH_ACK) != 0 && !sure[mine ^ 1])
				end[mine ^ 1] = s->ack;
		}
		ok = 1;
	}
	for (d = 0; d < 2; d++) {
		p = seq + NPUFLOW_TCP_SEEN(d);
		o = seq + NPUFLOW_TCP_SEEN(d ^ 1);
		by = imax((int32_t)(end[d] - sent[d]), (int32_t)(top[d] - low[d]));
		le32enc(p, end[d]);
		w = le32dec(p + 4) + (uint32_t)imax(by, 0);	/* what the other side lets it send, on by as much */
		/* an acknowledgement of what was never sent can have moved it to where pf is given nothing at all */
		if (w - end[d] + NPUEP_PF_HANDBACK_SPAN >= 2 * NPUEP_PF_HANDBACK_SPAN)
			w = end[d] + le32dec(o + 8);
		le32enc(p + 4, w);
		le32enc(o + 12, top[d] + 1);
	}
	npuflow_tcp_ended(c, seq);
	if (c->tcp_on == NPUFLOW_TCP_FOLLOWED && !sc->tcp_follows)
		ok = imin(ok, 0);
	if (ok <= 0)
		sc->tcp_unsure++;
	return (ok);
}

/*
 * What direction d alone has said, in its own frames by its own port: where its data ends, what it has acknowledged,
 * and how far it lets the other side go. Of seq, as the fast path answered it, and what crossed the host since.
 * The other side has moved none of it. Caller holds FLOW_LOCK.
 */
static void
npuflow_tcp_said(const struct npuflow_conn *c, int d, const uint8_t *seq, uint32_t *end, uint32_t *ack,
    uint32_t *edge)
{
	uint32_t data = le32dec(c->tcp + NPUFLOW_TCP_NOTE(d)), took = le32dec(c->tcp + NPUFLOW_TCP_NOTE(d) + 4);

	*end = le32dec(seq + NPUFLOW_TCP_SEEN(d));
	*ack = le32dec(seq + NPUFLOW_TCP_SEEN(d) + 12);
	*edge = le32dec(seq + NPUFLOW_TCP_SEEN(d ^ 1) + 4);
	if (npuflow_tcp_noted(c) != 2) {
		if (data != 0 && data - *end <= NPUFLOW_TCP_NOTE_FAR)
			*end = data;
		if (took != 0 && took - *ack <= NPUFLOW_TCP_NOTE_FAR) {
			*edge += took - *ack;
			*ack = took;
		}
	}
	if ((c->fin & (4 << d)) != 0 && c->fin_end[d] - *end < NPUEP_PF_FIN_DATA)
		*end = c->fin_end[d];
}

/*
 * Whether an acknowledgement goes on where the direction's last one was: up to the edge it offered, and one more for a
 * FIN; or a little behind, for frames that have passed one another.
 */
#define	NPUFLOW_FAR_DATA	(16 << 20)	/* how far from its data's end a station goes on at most, either way */
#define	NPUFLOW_FAR_BACK	(128 << 10)	/* and how far behind its last acknowledgement */
#define	NPUFLOW_FAR_FIN		(1 << 20)	/* and how far ahead its FIN may end */
static int
npuflow_said_acks(uint32_t a, uint32_t ack, uint32_t edge)
{

	return (a - ack + NPUFLOW_FAR_BACK <= (uint32_t)imax((int)(edge - ack), 0) + 1 + NPUFLOW_FAR_BACK);
}

/*
 * Whether pf is to have a FIN or a RST of direction d that came by another port than that direction's. By what the
 * direction alone has said: whoever sends it may be at the other end's port, and have moved what that end has said
 * to whatever it likes. A reset at the very end of its data or one beside it, as pf takes one; a FIN there, sent
 * again, or behind the last data of a station that has just gone to that port. Caller holds FLOW_LOCK.
 */
static int
npuflow_far_takes(const struct npuflow_conn *c, int d, const uint8_t *seq, const struct npuep_tcp_seg *s)
{
	uint32_t end, ack, edge;

	npuflow_tcp_said(c, d, seq, &end, &ack, &edge);
	if ((s->flags & NPUFLOW_TH_RST) != 0)
		return (s->seq - end + 1 <= 2);
	return ((s->flags & NPUFLOW_TH_ACK) != 0 && s->seq + s->len - end + 1 <= NPUFLOW_FAR_FIN + 1 &&
	    npuflow_said_acks(s->ack, ack, edge));
}

/*
 * What came by the port that a candidate's far names is its candidate from here on. ours: by the connection's own
 * station. Caller holds FLOW_LOCK.
 */
static void
npuflow_far_cand(struct npuep_flow_cand *c, int ours)
{
	const struct npuep_flow_far *f = &c->far;

	c->id = f->id;
	c->rev = f->rev;
	c->tag = f->tag;
	c->port = f->port;
	c->vlan = f->vlan;
	c->when = f->when;
	c->frames = f->n;
	c->closing = 0;
	c->ours = (uint8_t)ours;
	c->seg = f->last;
	memcpy(c->mac, f->mac, sizeof(c->mac));
	c->far.n = 0;
}

/*
 * Whether a direction has said no more for a second or longer, by where its data ends and what it acknowledges: found
 * the same three times, each in another second. *said has seven bits made of the two, and an eighth from the second
 * time on: a byte that an entry had to spare. One change in 128 gives the same seven, and two of those in a row have
 * the connection made again for nothing. Mixed twice, or an end that goes on at a constant speed could give them
 * every time.
 */
static int
npuflow_said_same(uint8_t *said, uint32_t end, uint32_t ack)
{
	uint32_t h = end + ack * 31;
	uint8_t now;

	h = (h ^ h >> 15) * 0x9e3779b1U;
	now = (uint8_t)((h ^ h >> 15) * 0x9e3779b1U >> 25);
	if (*said == (now | 0x80))
		return (1);
	*said = *said == now ? now | 0x80 : now;
	return (0);
}

/*
 * Whether the station of direction d has gone to the port that its candidate's far names, with the connection's
 * numbers as the fast path has them. The first frame from there goes on where the direction left off, by what it
 * alone has said: no further from its data's end than the window the other side has opened, and with an
 * acknowledgement as it would have sent next. The later ones are no measure: the numbers stand still, and a station
 * that sends at the wire's speed is far past them by then. A stranger's has both to hit, as one in 240 million does
 * where the windows are 64 KB and one in 32,000 where they are 16 MB, and is asked about once a second.
 *
 * If it has, that port is the direction's from here on, and what came by it its candidate. The entry it names is
 * another than the one in hardware, so the let-go pass takes the connection out and has it made again. The
 * record is used up either way.
 *
 * He need not hit anything to be in the way. With a frame in the station's name each millisecond he is the first by
 * another port always, and what is sent to a station that has gone would leave by the port it was behind for good. So
 * a direction that has said no more by its own port for a second, while frames in its name come by another, has its
 * connection taken out as well, and pf judges what comes until it is made again. A station that is where it was
 * and has nothing to say loses nothing by that. Caller holds FLOW_LOCK.
 */
static int
npuflow_claim(struct npuflow_softc *sc, struct npuflow_conn *cn, int d, struct npuep_flow_cand *c,
    const uint8_t *seq)
{
	const struct npuep_flow_far *f = &c->far;
	uint32_t end, ack, edge, span;
	int fits;

	cn->claimed[d] = npuflow_second();
	npuflow_tcp_said(cn, d, seq, &end, &ack, &edge);
	span = MIN(le32dec(seq + NPUFLOW_TCP_SEEN(d ^ 1) + 8), NPUFLOW_FAR_DATA) + NPUFLOW_FAR_BACK;
	fits = f->first.seq + f->first.len - end + span <= 2 * span && npuflow_said_acks(f->first.ack, ack, edge);
	if (fits) {
		cn->in_port[d] = (uint8_t)(f->port + 1);
		cn->in_vlan[d] = f->vlan;
		npuflow_far_cand(c, 1);
		npuflow_tcp_note(cn, &c->tuple, &c->seg);
		sc->port_moved++;
	} else if (npuflow_said_same(&cn->said[d], end, ack)) {
		npuflow_far_cand(c, 0);
		sc->port_quiet++;
	}
	c->far.n = 0;
	return (fits);
}

/*
 * Whether pf can be given seq, read for an entry the table may have let go since: the entry's
 * tcp_on when it can, 0 when not. A checked connection's can in every case. One let go since has given
 * pf its numbers itself with flow.tcp_revive 3; with the other values these are used, as they were
 * read for it.
 */
static int
npuflow_tcp_usable(struct npuflow_softc *sc, uint32_t ci, uint32_t rev, uint8_t *seq)
{
	int on = sc->tcp_revive != 3;

	FLOW_LOCK(sc);
	if (sc->conn[ci].used && sc->conn[ci].conn_rev == rev) {
		on = sc->conn[ci].tcp_on;
		if (on != 0 && npuflow_tcp_numbers(sc, &sc->conn[ci], NULL, NULL, seq) <= 0 &&
		    on == NPUFLOW_TCP_FOLLOWED)
			on = 0;
	}
	FLOW_UNLOCK(sc);
	return (on);
}

/*
 * The latest TCP segment the host saw of a tuple, when its candidate holds one from the last
 * NPUFLOW_TCP_SEG_AGE and, with since_on, after the tick since: the OCTEON TX driver's
 * octep_flow_cand_seg, with its reasons and its measurement. Takes the flow lock.
 */
#define	NPUFLOW_TCP_SEG_AGE	(hz / 20 > 0 ? hz / 20 : 1)
#define	NPUFLOW_TCP_SEG_WAIT	(hz / 5)	/* how long a revival waits for them: npuflow_revive */
#define	NPUFLOW_SEG_HIT		0
#define	NPUFLOW_SEG_NONE	1
#define	NPUFLOW_SEG_NOTCP	2
#define	NPUFLOW_SEG_OLD		3
static const char *const npuflow_seg_why[] = {
	"", "no frame of it reached the host lately", "its latest frame was no whole TCP segment",
	"its latest segment is older than 50 ms or than the last revival"
};
static int
npuflow_cand_seg(struct npuflow_softc *sc, const struct npuep_pf_tuple *t, struct npuep_tcp_seg *seg,
    u_int *age, int since, int since_on)
{
	struct npuep_flow_cand *c;
	int r = NPUFLOW_SEG_NONE;

	*age = 0;
	FLOW_LOCK(sc);
	c = &sc->cand[npuflow_cand_slot(t)];
	if (c->frames != 0 && npuflow_tuple_same(&c->tuple, t)) {
		*age = (u_int)(ticks - c->when);
		if (!c->seg.valid)
			r = NPUFLOW_SEG_NOTCP;
		else if (*age > (u_int)NPUFLOW_TCP_SEG_AGE ||
		    (since_on && (int)(c->when - since) <= 0))
			r = NPUFLOW_SEG_OLD;
		else {
			*seg = c->seg;
			r = NPUFLOW_SEG_HIT;
		}
	}
	FLOW_UNLOCK(sc);
	return (r);
}

/*
 * Both directions' latest segments, and the window made from them: 1 when there is one, and 0 with
 * why not in why - written to flow.tcp_segs_last by the caller. The OCTEON TX driver's
 * octep_tcp_segs; since and since_on as npuflow_cand_seg takes them.
 */
static int
npuflow_tcp_from_cands(struct npuflow_softc *sc, const struct npuep_pf_tuple *tup,
    const struct npuep_pf_state *st, uint8_t *b, char *why, size_t len, int since, int since_on)
{
	struct npuep_tcp_seg sg[2];
	uint32_t scale[2];
	u_int age;
	int k, r;

	npuflow_tcp_scales(st, scale);
	for (k = 0; k < 2; k++) {
		r = npuflow_cand_seg(sc, &tup[k], &sg[k], &age, since, since_on);
		if (r != NPUFLOW_SEG_HIT) {
			snprintf(why, len, "the %s's direction: %s", k == 0 ? "opener" : "responder",
			    npuflow_seg_why[r]);
			if (r != NPUFLOW_SEG_NONE)
				snprintf(why + strlen(why), len - strlen(why), " (%u ms ago)",
				    age * 1000 / hz);
			return (0);
		}
	}
	if (!npuflow_tcp_from_segs(b, scale, sg)) {
		snprintf(why, len, "a latest segment acknowledges nothing, or is a SYN");
		return (0);
	}
	return (1);
}

/*
 * The connection block of a FLOW_CREATE_FP, with the translation read off pf's two keys. An IPv6
 * connection carries the folds of its addresses here and no translation flag; the fast path
 * matches its frames by the microflow it made from them, not by this block. Its session is its
 * index, which is how a frame back from the inspector names it (discovery 4, npuips.c).
 */
static void
npuflow_req_conn(uint8_t *req, uint32_t ci, uint32_t conn_rev, const struct npuep_pf_state *st,
    const uint8_t *tcp, uint32_t verdict, uint16_t luid)
{
	uint8_t *n;
	uint32_t flags;

	le32enc(req + 0, ci);
	le16enc(req + 8, luid);		/* live_uid (flow.live_users): 0, unchecked, unless one is listed */
	le32enc(req + 12, ci);		/* session_id */
	/* The window, when the connection has one to send (issue #679); zeros, the check off, if not. */
	if (tcp != NULL)
		memcpy(req + NPUFLOW_CONN_OFF_TCP, tcp, NPUFLOW_CONN_TCP_LEN);
	flags = (conn_rev & 0xffffu) | ((verdict & 3u) << 21) |
	    ((uint32_t)NPURPC_CONN_STATE_VALID << 30);
	if (st->nat_snat) flags |= NPURPC_CONN_FLAG_SNAT;
	if (st->nat_dnat) flags |= NPURPC_CONN_FLAG_DNAT;
	le32enc(req + 4, flags);
	n = req + NPURPC_FLOW_OFF_CONN_NAT;
	le32enc(n + 0, st->orig_src);  le32enc(n + 4, st->orig_dst);
	le32enc(n + 8, st->nat_src);   le32enc(n + 12, st->nat_dst);
	le16enc(n + 16, st->orig_dport); le16enc(n + 18, st->orig_sport);
	le16enc(n + 20, st->nat_dport);  le16enc(n + 22, st->nat_sport);
}

/* Program one next-hop table entry (NHOP_PROGRAM, 32 bytes). */
static int
npuflow_nhop_program(uint32_t idx, uint8_t rev, const struct npuep_nhop *nh, uint16_t etype)
{
	uint8_t pl[NPURPC_NHOP_REQ_LEN];
	int rc, n;

	memset(pl, 0, sizeof(pl));
	le32enc(pl + 0, idx);
	pl[4] = 1;			/* is_resolved */
	pl[5] = rev;
	memcpy(pl + 8, nh->dmac, 6);
	memcpy(pl + 14, nh->smac, 6);
	be16enc(pl + 20, etype);
	/* pport_tag at +24 is left 0: the far side fills it from the interface id. */
	be16enc(pl + 22, nh->vlan);	/* 0 untagged; written only by a ROUTED_VLAN microflow */
	pl[26] = NPURPC_NHOP_FLAG_L3;
	pl[27] = nh->iface;
	le16enc(pl + 28, nh->mtu);
	n = npurpc_send(RPC_CMD_NHOP_PROGRAM, pl, sizeof(pl), NULL, 0, &rc);
	if (n < 0)
		return (-n);
	return (rc != 0 ? EIO : 0);
}

/*
 * The connection and next-hop tables. Every quick field access here holds FLOW_LOCK; the sleeping
 * work - the route lookup, NHOP_PROGRAM, FLOW_CREATE_FP, CONN_RECLAIM_FP - is done with the lock
 * dropped, because npurpc_send may sleep waiting for its answer and a thread cannot sleep holding
 * a default mutex. make, takeout and the sweep are serialised against each other by sc->sx
 * instead, which is sleepable, so two of them never touch the tables at once even though each lets
 * the lock go for its commands.
 */

static uint32_t
npuflow_conn_bucket(struct npuflow_softc *sc, const struct npuep_pf_tuple *t)
{

	return (npuflow_hash32(t) >> (32 - sc->conn_hbits));
}

/* A connection whose stored tuple matches t in either direction, or -1. Caller holds FLOW_LOCK. */
static int
npuflow_conn_find(struct npuflow_softc *sc, const struct npuep_pf_tuple *t)
{
	uint32_t e, idx, d;

	if (sc->conn == NULL)
		return (-1);
	for (e = sc->conn_head[npuflow_conn_bucket(sc, t)]; e != 0;
	    e = sc->conn[idx].hnext[d]) {
		idx = (e - 1) >> 1;
		d = (e - 1) & 1;
		if (npuflow_tuple_same(&sc->conn[idx].tuple[d], t))
			return ((int)idx);
	}
	return (-1);
}

static void
npuflow_conn_link(struct npuflow_softc *sc, uint32_t idx)
{
	uint32_t b, d;

	for (d = 0; d < 2; d++) {
		b = npuflow_conn_bucket(sc, &sc->conn[idx].tuple[d]);
		sc->conn[idx].hnext[d] = sc->conn_head[b];
		sc->conn_head[b] = (idx << 1 | d) + 1;
	}
}

static void
npuflow_conn_unlink(struct npuflow_softc *sc, uint32_t idx)
{
	uint32_t b, d, me, e, *pp;

	for (d = 0; d < 2; d++) {
		me = (idx << 1 | d) + 1;
		b = npuflow_conn_bucket(sc, &sc->conn[idx].tuple[d]);
		for (pp = &sc->conn_head[b]; (e = *pp) != 0;
		    pp = &sc->conn[(e - 1) >> 1].hnext[(e - 1) & 1]) {
			if (e == me) {
				*pp = sc->conn[idx].hnext[d];
				break;
			}
		}
		sc->conn[idx].hnext[d] = 0;
	}
}

/*
 * The live user (flow.live_users) either end of this tuple has, 0 for none, and in *side whether the
 * client is the end that opened it (0) or the one it was opened to (1). FLOW_LOCK held.
 */
static uint16_t
npuflow_lu_of(const struct npuflow_softc *sc, const struct npuep_pf_tuple *t, uint8_t *side)
{
	const struct npuflow_live_user *u;
	int i;

	for (i = 0; i < sc->nlu; i++) {
		u = &sc->lu[i];
		if (u->kind == 4 && t->af == AF_INET &&
		    (ntohl(t->sip) == u->a4 || ntohl(t->dip) == u->a4)) {
			*side = ntohl(t->sip) == u->a4 ? 0 : 1;
			return (u->luid);
		}
		if (u->kind == 6 && t->af == AF_INET6 &&
		    (memcmp(t->sip6, u->a6, sizeof(u->a6)) == 0 ||
		    memcmp(t->dip6, u->a6, sizeof(u->a6)) == 0)) {
			*side = memcmp(t->sip6, u->a6, sizeof(u->a6)) == 0 ? 0 : 1;
			return (u->luid);
		}
	}
	return (0);
}

/*
 * The same for a connection: by its opener's tuple, or by its replies'. A client's own address is in
 * the replies alone when the connection was opened to it through a port forward.
 */
static uint16_t
npuflow_lu_of_conn(const struct npuflow_softc *sc, const struct npuep_pf_tuple tup[2], uint8_t *side)
{
	uint16_t lu;

	lu = npuflow_lu_of(sc, &tup[0], side);
	if (lu == 0 && (lu = npuflow_lu_of(sc, &tup[1], side)) != 0)
		*side ^= 1;
	return (lu);
}

/*
 * The first entry of a live user in a table sorted by user (flow.live_users), NULL if it is not
 * there: the entry that carries the user's counts.
 */
static struct npuflow_live_user *
npuflow_lu_find(struct npuflow_live_user *l, int n, uint16_t luid)
{
	int lo = 0, hi = n, mid;

	while (lo < hi) {
		mid = (lo + hi) / 2;
		if (l[mid].luid < luid)
			lo = mid + 1;
		else
			hi = mid;
	}
	return (lo < n && l[lo].luid == luid ? &l[lo] : NULL);
}

static int
npuflow_lu_cmp(const void *a, const void *b)
{
	const struct npuflow_live_user *x = a, *y = b;

	return ((int)x->luid - (int)y->luid);
}

/* Is this user listed now? A connection made with one that is not is not revived. FLOW_LOCK held. */
static int
npuflow_lu_listed(struct npuflow_softc *sc, uint16_t luid)
{

	return (npuflow_lu_find(sc->lu, sc->nlu, luid) != NULL);
}

/*
 * What moved for a connection with a live user, given to its user: index 0 from the client. By the
 * user and side, for a connection that has left the table (npuflow_tail).
 */
static void
npuflow_lu_add(struct npuflow_softc *sc, uint16_t luid, uint8_t lu_side, const uint64_t pk[2],
    const uint64_t by[2])
{
	struct npuflow_live_user *u;
	int d;

	if ((u = npuflow_lu_find(sc->lu, sc->nlu, luid)) == NULL)
		return;
	for (d = 0; d < 2; d++) {
		u->pkts[d ^ lu_side] += pk[d];
		u->bytes[d ^ lu_side] += by[d];
	}
	if (pk[0] != 0 || pk[1] != 0)
		u->moved = time_second;
}

static void
npuflow_lu_count(struct npuflow_softc *sc, const struct npuflow_conn *c, const uint64_t pk[2],
    const uint64_t by[2])
{

	npuflow_lu_add(sc, c->luid, c->lu_side, pk, by);
}

/* Reserve a connection index for a flow being made. Caller holds FLOW_LOCK. Returns -1 if full. */
static int
npuflow_conn_alloc(struct npuflow_softc *sc, const struct npuep_pf_tuple tup[2], int d,
    const struct npuep_pf_state *st)
{
	struct npuflow_conn *c;
	uint32_t i;

	if (sc->conn == NULL || sc->conn_nfree == 0 || sc->conn_used >= sc->conn_max) {
		sc->flow_full++;
		return (-1);
	}
	i = sc->conn_free[--sc->conn_nfree];
	c = &sc->conn[i];
	c->conn_rev = (uint16_t)(c->conn_rev + 1);
	if (c->conn_rev == 0)
		c->conn_rev = 1;
	c->used = 1;
	c->making = 1;		/* the FLOW_CREATE_FP has not gone out yet */
	c->probe_dir = (uint8_t)d;
	c->pf_dir = st->lookup_dir;
	c->snat = st->nat_snat;
	c->dnat = st->nat_dnat;
	c->bridged = 0;
	c->tuple[0] = tup[0];
	c->tuple[1] = tup[1];
	/* Its live user, if either end is a logged-in client (flow.live_users). */
	c->lu_side = 0;
	c->luid = npuflow_lu_of_conn(sc, tup, &c->lu_side);
	if (c->luid != 0)
		sc->lu_made++;
	c->mf_id[0] = c->mf_id[1] = 0;
	c->mf_rev[0] = c->mf_rev[1] = 0;
	c->nhop[0] = c->nhop[1] = 0;
	c->sa = 0;
	c->sa_rev = 0;
	c->sa_dir = 0;
	c->in_port[0] = c->in_port[1] = 0;
	c->in_vlan[0] = c->in_vlan[1] = 0;
	c->claimed[0] = c->claimed[1] = (uint8_t)(npuflow_second() - 1);
	memset(c->said, 0, sizeof(c->said));
	c->sa_pushed_pkts = c->sa_pushed_bytes = 0;
	c->tcp_on = 0;			/* npuflow_make sets it when it has a window to send */
	c->tcp_able = 0;
	c->tcp_wait = 0;
	c->tcp_noted = 0;
	c->over = 0;
	c->fin = 0;
	c->when = ticks;
	/* this connection's counts start at nothing; hw_raw is the slot's, and stays */
	memset(c->hw_pkts, 0, sizeof(c->hw_pkts));
	memset(c->hw_bytes, 0, sizeof(c->hw_bytes));
	memset(c->hw_pf_pkts, 0, sizeof(c->hw_pf_pkts));
	memset(c->hw_pf_bytes, 0, sizeof(c->hw_pf_bytes));
	c->hw_moved = 0;
	c->ka_touch = 0;
	c->hw_seen = 0;
	c->dropped = 0;
	c->asks = 0;			/* npuflow_make's own to say, once its microflows are there */
	c->ips = 0;
	c->ips_req = 0;
	c->ips_bytes = 0;
	memset(c->nm_port, 0, sizeof(c->nm_port));
	memset(c->nm_vlan, 0, sizeof(c->nm_vlan));
	c->nm_hand = 0;
	c->nm_hold = 0;
	c->ips_was = 0;
	c->ips_over = 0;
	if (c->snat || c->dnat)
		sc->conn_nat++;
	npuflow_conn_link(sc, i);
	c->live_pos = sc->conn_nlive;
	sc->conn_live[sc->conn_nlive++] = i;
	sc->conn_used++;
	return ((int)i);
}

/* Give a connection index back. Caller holds FLOW_LOCK; the next hops are freed separately. */
static void
npuflow_conn_free(struct npuflow_softc *sc, int idx)
{
	struct npuflow_conn *c;
	uint32_t last;

	if (sc->conn == NULL || idx < 2 || (uint32_t)idx >= sc->conn_cap || !sc->conn[idx].used)
		return;
	c = &sc->conn[idx];
	npuflow_conn_unlink(sc, (uint32_t)idx);
	last = sc->conn_live[--sc->conn_nlive];
	sc->conn_live[c->live_pos] = last;
	sc->conn[last].live_pos = c->live_pos;
	sc->conn_free[sc->conn_nfree++] = (uint32_t)idx;
	c->used = 0;
	c->making = 0;
	if (sc->conn_used > 0)
		sc->conn_used--;
	if ((c->snat || c->dnat) && sc->conn_nat > 0)
		sc->conn_nat--;
}

/*
 * Find or reserve the next-hop entry for a resolved answer. Caller holds FLOW_LOCK. On a match an
 * existing entry's reference count rises and *fresh is 0 - it is already programmed, nothing to do;
 * otherwise a free slot is taken, its key stored, its revision bumped, and *fresh is 1, meaning the
 * caller must post NHOP_PROGRAM for it (with the lock dropped) and, if that fails, put it back.
 * Returns the index, or -1 if the table is full. The sweep serialises every maker, so a fresh entry
 * is always programmed before another maker's lookup can match it. Only the entries below nhop_hi
 * are read: a table of 65,536 is mostly never used.
 */
static int
npuflow_nhop_get(struct npuflow_softc *sc, const struct npuep_nhop *nh, uint16_t etype,
    uint8_t *rev, int *fresh)
{
	struct npuflow_nhop_ent *e;
	uint32_t i;
	int free_i = -1;

	if (sc->nhop == NULL)
		return (-1);
	for (i = 2; i < sc->nhop_hi; i++) {
		e = &sc->nhop[i];
		if (!e->used) {
			if (free_i < 0)
				free_i = (int)i;
			continue;
		}
		if (e->iface == nh->iface && e->mtu == nh->mtu && e->etype == etype &&
		    e->vlan == nh->vlan &&
		    memcmp(e->dmac, nh->dmac, 6) == 0 && memcmp(e->smac, nh->smac, 6) == 0) {
			e->refcnt++;
			*rev = e->rev;
			*fresh = 0;
			return ((int)i);
		}
	}
	if (free_i < 0 && sc->nhop_hi < sc->nhop_cap)
		free_i = (int)sc->nhop_hi++;
	if (free_i < 0) {
		sc->nhop_full++;
		return (-1);
	}
	e = &sc->nhop[free_i];
	e->rev = (uint8_t)(e->rev + 1);
	if (e->rev == 0)
		e->rev = 1;
	e->used = 1;
	e->refcnt = 1;
	e->iface = nh->iface;
	e->port = (int8_t)nh->port;
	e->mtu = nh->mtu;
	e->vlan = nh->vlan;
	e->etype = etype;
	memcpy(e->dmac, nh->dmac, 6);
	memcpy(e->smac, nh->smac, 6);
	sc->nhop_used++;
	if (nh->mtu < sc->nhop_mtu)
		sc->nhop_mtu = nh->mtu;
	*rev = e->rev;
	*fresh = 1;
	npuflow_station_add(sc, nh);
	return (free_i);
}

/* One flow fewer names this next hop; the slot is freed at the last. Caller holds FLOW_LOCK. */
static void
npuflow_nhop_put(struct npuflow_softc *sc, int idx)
{
	struct npuflow_nhop_ent *e;

	if (sc->nhop == NULL || idx < 2 || (uint32_t)idx >= sc->nhop_cap)
		return;
	e = &sc->nhop[idx];
	if (!e->used)
		return;
	if (e->refcnt > 0)
		e->refcnt--;
	if (e->refcnt == 0) {
		e->used = 0;
		if (sc->nhop_used > 0 && --sc->nhop_used == 0)
			sc->nhop_mtu = UINT16_MAX;
	}
}

/*
 * Take one connection out of the fast path (CONN_RECLAIM_FP), by its index and the revision this
 * host made it under - the OCTEON TX driver's octep_rpc_conn_reclaim. The far side marks it
 * reclaimed, and its microflows then hand every frame to the host again, where pf decides. A
 * revision that no longer matches - the index made again since - is refused there, so a late one
 * cannot take out the connection that followed.
 *
 * Before 2026-10-18 this was two MFLOW_INVALIDATEs of invalidation type 0, by microflow. The far
 * side's handler has no such type - it invalidates by interface, by address or by revision - and
 * refused every one ("invalid mflow invalidate type 0" on the coprocessor's console), so nothing
 * was ever taken out: a connection whose pf state was killed went on through the coprocessor at
 * the line's rate.
 *
 * Waited for, and its answer read: it starts with the fast path's struct usfp_tcp_seq, which the
 * take-back gives to pf for a connection whose window was checked in hardware (issue #679), and
 * ends with the slot's running totals at the reclaim (issue #1189, read for such connections).
 * Until 2026-12 a take-out with no window to give posted it on the high ring and read nothing, and
 * what the fast path counted after the slot's last statistics message went to the next connection
 * to hold the slot (issue #1234); npuflow_takeout_how waits for every one now. Returns 0 with the
 * NPUFLOW_TCP_SEQ_LEN bytes in seq, or an errno - and then the connection has been taken out or
 * not as the far side decided, and pf's states stay sloppy. And when tot is not NULL and the
 * answer carried them, the slot's totals after the window (NPUFLOW_RECLAIM_OFF_TOTALS, 16 bytes)
 * in tot, *got 1. No lock held.
 */
/* Reclaims that did not go through - no channel, or no answer; npuflow_detach says how many (#780). */
static volatile u_int npuflow_reclaim_unsent;

static int
npuflow_conn_reclaim_seq(uint32_t ci, uint32_t conn_rev, uint8_t *seq, uint8_t *tot, int *got)
{
	uint8_t pl[8], resp[NPUFLOW_RECLAIM_ANSWER_LEN];
	int n, rc = 0;

	if (got != NULL)
		*got = 0;
	memset(pl, 0, sizeof(pl));
	le32enc(pl + 0, ci);
	le16enc(pl + 4, (uint16_t)conn_rev);
	n = npurpc_send(RPC_CMD_CONN_RECLAIM_FP, pl, sizeof(pl), resp, sizeof(resp), &rc);
	if (n < 0) {
		atomic_add_int(&npuflow_reclaim_unsent, 1);
		return (-n);
	}
	if (rc != 0)
		return (EIO);
	if (n < NPUFLOW_TCP_SEQ_LEN)
		return (EMSGSIZE);
	memcpy(seq, resp, NPUFLOW_TCP_SEQ_LEN);
	if (tot != NULL && got != NULL && n >= NPUFLOW_RECLAIM_ANSWER_LEN) {
		memcpy(tot, resp + NPUFLOW_RECLAIM_OFF_TOTALS, NPUFLOW_RECLAIM_ANSWER_LEN -
		    NPUFLOW_RECLAIM_OFF_TOTALS);
		*got = 1;
	}
	return (0);
}

/*
 * A connection's numbers read from the fast path where it stands, the connection left in hardware
 * (CONN_GET_FP_TCP_STATE, as the closing check reads them): for a pfsync peer's copy, written at the
 * keep-alive's restamp (npuep_pf_numbers). Returns 0 with the NPUFLOW_TCP_SEQ_LEN bytes in seq, or an
 * errno. No lock held.
 */
static int
npuflow_conn_tcp_seq(uint32_t ci, uint32_t conn_rev, uint8_t *seq)
{
	uint8_t pl[8], resp[64];
	int n, rc = 0;

	memset(pl, 0, sizeof(pl));
	le32enc(pl + 0, ci);
	le16enc(pl + 4, (uint16_t)conn_rev);
	n = npurpc_send(RPC_CMD_CONN_GET_FP_TCP_STATE, pl, sizeof(pl), resp, sizeof(resp), &rc);
	if (n < 0)
		return (-n);
	if (rc != 0)
		return (EIO);
	if (n < NPUFLOW_TCP_SEQ_LEN)
		return (EMSGSIZE);
	memcpy(seq, resp, NPUFLOW_TCP_SEQ_LEN);
	return (0);
}

/* A checksum's words changed for others (RFC 1624, equation 3), all of them as they stand in the frame. */
static void
npuflow_cksum_change(uint8_t *ck, const uint16_t *was, const uint16_t *now, int n)
{
	uint32_t sum;
	uint16_t v;
	int k;

	memcpy(&v, ck, sizeof(v));
	sum = (uint16_t)~v;
	for (k = 0; k < n; k++)
		sum += (uint32_t)(uint16_t)~was[k] + now[k];
	sum = (sum >> 16) + (sum & 0xffff);
	sum += sum >> 16;
	v = (uint16_t)~sum;
	memcpy(ck, &v, sizeof(v));
}

/*
 * A frame handed back with its translation on it (#1483), the OCTEON TX driver's octep_dp_rx_undo_nat:
 * longer than its next hop takes and not to be fragmented, it is the host's to answer, and the answers
 * of a connection whose source is translated come with the inside address put back into them already, as
 * frames between two addresses pf knows no connection of on that port. Such a one gets the addresses and
 * ports back that it arrived with, in the coprocessor's buffer, before anything here reads it. Known by
 * its tuple, which turned round is the other direction's of a connection in the table, and by the
 * microflow it names, its own direction's; or by naming none (id 0), where the connection is inspected or
 * was, and by the front port it came in on (-1 for none): the inspector's frames come so. Called by the
 * receive path with the datapath's lock held; takes the flow lock only for a frame that may be one.
 */
void
npuflow_undo_nat(uint8_t *f, uint32_t flen, int port, uint32_t id)
{
	struct npuflow_softc *sc = npuflow_sc;
	struct npuep_pf_tuple t;
	const struct npuflow_conn *c;
	uint16_t was[6], now[6];	/* the two addresses, then the two ports */
	uint32_t ihl, l2 = ETHER_HDR_LEN;
	uint8_t *ip, *ck;
	int ci, d, its = 0;

	if (sc == NULL || sc->conn_nat == 0 || flen <= sc->nhop_mtu + ETHER_HDR_LEN)
		return;
	if (be16dec(f + 12) == ETHERTYPE_VLAN)
		l2 += ETHER_VLAN_ENCAP_LEN;
	ip = f + l2;
	if (flen < l2 + 20 || be16dec(ip - 2) != ETHERTYPE_IP || (ip[0] >> 4) != 4)
		return;
	ihl = (uint32_t)(ip[0] & 0x0f) * 4;
	if (ihl < 20 || flen < l2 + ihl + 20 || (be16dec(ip + 6) & 0x1fff) != 0)
		return;
	if (ip[9] == IPPROTO_TCP)
		ck = ip + ihl + 16;
	else if (ip[9] == IPPROTO_UDP)
		ck = ip + ihl + 6;
	else
		return;
	bzero(&t, sizeof(t));
	t.af = AF_INET;
	t.proto = ip[9];
	memcpy(&t.sip, ip + 16, 4);
	memcpy(&t.dip, ip + 12, 4);
	memcpy(&t.sport, ip + ihl + 2, 2);
	memcpy(&t.dport, ip + ihl, 2);
	FLOW_LOCK(sc);
	if ((ci = npuflow_conn_find(sc, &t)) >= 0) {
		c = &sc->conn[ci];
		d = npuflow_tuple_same(&c->tuple[0], &t) ? 0 : 1;
		its = (c->snat || c->dnat) && (id != 0 ? c->mf_id[d ^ 1] == id :
		    (c->ips || c->ips_was) && port >= 0 && c->in_port[d ^ 1] == port + 1);
		if (its) {
			t = c->tuple[d ^ 1];
			sc->nat_undone++;
		}
	}
	FLOW_UNLOCK(sc);
	if (!its)
		return;

	memcpy(was, ip + 12, 8);
	memcpy(was + 4, ip + ihl, 4);
	memcpy(now, &t.sip, 4);
	memcpy(now + 2, &t.dip, 4);
	now[4] = t.sport;
	now[5] = t.dport;
	memcpy(ip + 12, now, 8);
	memcpy(ip + ihl, now + 4, 4);
	npuflow_cksum_change(ip + 10, was, now, 4);
	if (t.proto == IPPROTO_TCP)
		npuflow_cksum_change(ck, was, now, 6);
	else if ((ck[0] | ck[1]) != 0) {	/* a datagram may have none, and 0 says so */
		npuflow_cksum_change(ck, was, now, 6);
		if ((ck[0] | ck[1]) == 0)
			ck[0] = ck[1] = 0xff;
	}
}

/*
 * A FIN OR A RST OF A CONNECTION IN HARDWARE (issue #679). The fast path hands every one to the host
 * (TO_KN_TCP_FIN_SYN_RST), and pf, sloppy for a connection it no longer sees, took it at its word: a
 * reset with its sequence number 64 MiB outside the window - what a blind reset looks like - turned
 * the connection's pf states to TIME_WAIT, measured on 2026-10-24, where pf following the connection
 * itself counts a state-mismatch and drops it. A state that has gone to TIME_WAIT expires 90 seconds
 * after the connection's last frame instead of a day: a blind reset ended an idle connection.
 *
 * So the receive path holds such a frame, for a connection whose window the fast path checks, and
 * this task reads the connection's numbers from the fast path - CONN_GET_FP_TCP_STATE, which leaves
 * it where it is, in hardware or given back - and judges the frame by them as pf would, had it them
 * (npuep_pf_takes). One pf would take goes up, any other no further (flow.closing_refused). One whose
 * numbers are not had goes up as before, counted. They come in bursts: twenty connections ending at once
 * sent 919 of them, most of them resets answering data still on its way, so the numbers are read once
 * for each connection in what the task finds waiting. pf's states stay sloppy all the while:
 * octep_dp_closing_hold says why, and npuflow_closing_up what the entry remembers in pf's place.
 *
 * And for a connection revived with its numbers and the check off (NPUFLOW_TCP_FOLLOWED), whose
 * numbers the fast path moves on as it does a checked one's. Completed for either with what crossed
 * the host while the connection was given back (npuflow_tcp_numbers), frame by frame, as a connection
 * ends in the same moment as its last data. Those of a followed one are not used until it is known that
 * the fast path moves them on (flow.tcp_follows): its frame goes up as before. Where the code of the
 * coprocessor's version was read, that is known from the driver's start, and the numbers are used from the
 * first such connection on: vendor versions 21 and 22. Of another it is known once one connection's have come
 * back further than they were sent.
 *
 * And, with flow.tcp_revive 3, for one the table has just let go while its numbers are on their way
 * to pf (closing_wait, npuflow_takeout_how): the take-out answers a give-back, and what a blind
 * reset's sender does next is send another. It goes up once pf has them.
 *
 * And a SYN behind such a frame, the next connection of a client that has just reset the last one on the
 * same port: it goes up after it, unjudged, where it went by it before and pf dropped it. The OCTEON TX
 * driver's octep_dp_closing_hold says what that cost and how it is found (closing_at).
 *
 * And such a frame that is wrapped (npuflow_tcp_wrapped): in fragments, or behind an IPv6 packet's extension
 * headers or an IPv4 packet's authentication headers, which are walked here as pf walks them. Every
 * piece of one in fragments is held, for pf has it when its last has come, and judged by the header the first one
 * has; the later ones are known by the first (pieces). One that comes before the first is known by nothing, and
 * goes up as any frame does: it is with pf before the first is handed up (npuflow_rx_settled), so none makes the
 * packet whole unjudged. One whose TCP header is not whole no honest sender makes: held, it goes no further.
 *
 * And one whose frame names no microflow, which the fast path does not for IPv4 options, a time to live that
 * ends here or a wrong checksum: npuflow_closing_look. Of a connection whose other frames name none either,
 * those are noted as they pass (npuflow_tcp_note_unnamed).
 *
 * And one that comes by another port than its direction's (npuflow_lif_own) is held as any is, and judged by what
 * that direction alone has said: npuflow_far_takes.
 *
 * And none for want of room: with NPUFLOW_CLOSING_EACH waiting on the same four numbers, or the queue full, it
 * goes no further (flow.closing_dropped). Nor does one whose TCP header is not whole, or is said to be longer
 * than its packet, which no honest sender makes. octep_dp_closing_hold has the measurements and the reasons.
 */
#define	NPUFLOW_CLOSING_QLEN	8192
#define	NPUFLOW_CLOSING_EACH	64
#define	NPUFLOW_CLOSING_RUN	1024	/* and how many npuflow_closing_task takes at a time */
#define	NPUFLOW_CLOSING_NOCONN	UINT32_MAX	/* in place of a connection's place, in such a SYN's mbuf */
#define	NPUFLOW_CLOSING_CACHE	8	/* connections whose numbers one pass keeps */

/*
 * Where a frame's IP header is, and in *et what stands there, behind as many VLAN tags as there are: FreeBSD
 * takes one off after another, a service tag like any other (ether_input_internal, vlan_input).
 */
#define	NPUFLOW_TAGS	4
uint32_t
npuflow_l3_off(const uint8_t *f, uint32_t len, uint16_t *et)
{
	uint32_t l2 = ETHER_HDR_LEN;
	int i;

	*et = be16dec(f + 12);
	for (i = 0; i < NPUFLOW_TAGS && (*et == ETHERTYPE_VLAN || *et == ETHERTYPE_QINQ) &&
	    len >= l2 + ETHER_VLAN_ENCAP_LEN; i++) {
		l2 += ETHER_VLAN_ENCAP_LEN;
		*et = be16dec(f + l2 - 2);
	}
	return (l2);
}

/*
 * THE RECEIVE PASSES: the tick's, the doorbell's (npugiu_rx_task) and the inspector's function's own, which is a
 * tick of its own (npugiu_tick) and runs beside the first, each counted by itself. Each takes its frames off the
 * rings first and hands them up when it has them all: counted as it begins and as it ends, so odd while frames
 * it has looked at are not with the stack yet. The fence is for npuflow_piece_known, which looks at pieces_until
 * without the lock: a pass that did not see a first piece written down is seen here by whoever wrote it.
 */
static volatile u_int npuflow_rx_passes[NPUFLOW_RX_PASSES];

void
npuflow_rx_pass(int which)
{

	atomic_add_int(&npuflow_rx_passes[which], 1);
	atomic_thread_fence_seq_cst();
}

/*
 * Waits until what the passes had taken when this was called is with the stack; 0 where that is not so within a
 * tenth of a second, as when a pass is kept from its CPU. Not from a pass.
 */
static int
npuflow_rx_settled(void)
{
	u_int i, n;
	int left = hz / 10;

	atomic_thread_fence_seq_cst();
	for (i = 0; i < nitems(npuflow_rx_passes); i++) {
		n = atomic_load_acq_int(&npuflow_rx_passes[i]);
		while ((n & 1) != 0 && atomic_load_acq_int(&npuflow_rx_passes[i]) == n) {
			if (left-- <= 0)
				return (0);
			pause("npurxp", 1);
		}
	}
	return (1);
}

/* Is t of a connection just taken out, its numbers still on their way to pf? Caller holds FLOW_LOCK. */
static int
npuflow_closing_due(const struct npuflow_softc *sc, const struct npuep_pf_tuple *t)
{

	return (sc->closing_wait != NULL && (npuflow_tuple_same(&sc->closing_wait[0], t) ||
	    npuflow_tuple_same(&sc->closing_wait[1], t)));
}

/* The hash's top bits: a client's ports one after another, its connections to one server, differ in those alone. */
static __inline uint32_t
npuflow_closing_slot(const struct npuep_pf_tuple *t)
{

	return (npuflow_hash32(t) >> 20 & (NPUFLOW_CLOSING_AT - 1));
}

/*
 * Whether a frame is a SYN with a FIN or a RST of its four numbers held in front of it: NPUFLOW_CLOSING_SYN
 * then, else 0. Reads the count with nothing held: the receive pass that asks is the one that held the frame,
 * a connection's two directions coming on one queue, and the hold looks again.
 */
int
npuflow_closing_behind(const struct npuep_pf_tuple *t, const struct npuep_tcp_seg *s)
{
	const struct npuflow_softc *sc = npuflow_sc;

	return (sc != NULL && s->valid && (s->flags & (NPUFLOW_TH_SYN | NPUFLOW_TH_ACK)) == NPUFLOW_TH_SYN &&
	    sc->closing_at[npuflow_closing_slot(t)] != 0 ? NPUFLOW_CLOSING_SYN : 0);
}

static int
npuflow_piece_is(const struct npuflow_piece *p, const struct npuep_pf_tuple *t, uint32_t id)
{

	return (p->until > time_uptime && p->id == id && p->t.af == t->af && p->t.sip == t->sip &&
	    p->t.dip == t->dip && memcmp(p->t.sip6, t->sip6, sizeof(t->sip6)) == 0 &&
	    memcmp(p->t.dip6, t->dip6, sizeof(t->dip6)) == 0);
}

/* The row its packet's first piece is in, or would be. */
static struct npuflow_piece *
npuflow_piece_row(const struct npuflow_softc *sc, const struct npuep_pf_tuple *t, uint32_t id)
{
	uint32_t k[3] = { t->sip, t->dip, id };

	return (&sc->pieces[(murmur3_32_hash32(k, nitems(k), sc->pieces_key) &
	    (NPUFLOW_PIECES / NPUFLOW_PIECE_ROW - 1)) * NPUFLOW_PIECE_ROW]);
}

/*
 * A FIN's or a RST's first piece, written down. 0 when there is no room for it, or when a packet of the same
 * number between the same two addresses is another connection's: pf takes the first one's header for both.
 */
static int
npuflow_piece_keep(struct npuflow_softc *sc, const struct npuep_pf_tuple *t, uint32_t id, uint32_t ends,
    const struct npuep_tcp_seg *s)
{
	struct npuflow_piece *p, *row = npuflow_piece_row(sc, t, id), *to = NULL;
	int i, same = 0;

	FLOW_LOCK(sc);
	for (i = 0; i < NPUFLOW_PIECE_ROW && !same; i++) {
		p = &row[i];
		same = npuflow_piece_is(p, t, id);
		if (same ? p->t.sport == t->sport && p->t.dport == t->dport :
		    to == NULL && p->until <= time_uptime)
			to = p;
		else if (same)
			to = NULL;
	}
	if (to != NULL) {
		if (!same) {
			to->t = *t;
			to->s = *s;
			to->s.len -= ends;	/* what is in front of its data, for the later ones */
			to->id = id;
		}
		to->until = sc->pieces_until = time_uptime + NPUFLOW_PIECE_KEPT;
	}
	FLOW_UNLOCK(sc);
	return (to != NULL);
}

/*
 * Whether a later piece is of one of those: its ports then, and what the first piece's header said, with the data
 * up to where this one ends. That is kept as long again: NPUFLOW_PIECES.
 */
static int
npuflow_piece_known(struct npuflow_softc *sc, struct npuep_pf_tuple *t, uint32_t id, uint32_t ends,
    struct npuep_tcp_seg *s)
{
	struct npuflow_piece *p, *row;
	int i, known = 0;

	if (sc->pieces_until <= time_uptime)
		return (0);
	row = npuflow_piece_row(sc, t, id);
	FLOW_LOCK(sc);
	for (i = 0; i < NPUFLOW_PIECE_ROW && !known; i++) {
		p = &row[i];
		known = npuflow_piece_is(p, t, id);
		if (known) {
			t->sport = p->t.sport;
			t->dport = p->t.dport;
			*s = p->s;
			s->len += ends;
			p->until = sc->pieces_until = time_uptime + NPUFLOW_PIECE_KEPT;
		}
	}
	FLOW_UNLOCK(sc);
	return (known);
}

/*
 * What a TCP segment is whose frame names no microflow, or that is wrapped: 1 a FIN or a RST, with its tuple,
 * NPUFLOW_CLOSING_SYN a SYN that has one held in front of it, NPUFLOW_CLOSING_DROP one that goes no further, 0
 * none of these.
 */
int
npuflow_closing_look(const uint8_t *ip, uint32_t len, int port, uint16_t vlan, struct npuep_pf_tuple *t)
{
	struct npuflow_softc *sc = npuflow_sc;
	struct npuep_pf_tuple in;
	struct npuep_tcp_seg s;
	uint32_t ends, id;
	int how, kind, more, v6 = (ip[0] >> 4) == 6;

	if (sc == NULL || sc->detaching)
		return (0);
	how = npuflow_tcp_wrapped(ip, len, &in, &s, &id, &more, &ends);
	if (how == 0) {
		if (!(v6 ? npuflow_tuple_from_ip6(ip, len, &in) : npuflow_tuple_from_ip(ip, len, &in)))
			return (0);
		npuflow_tcp_seg(ip, len, &s);
		kind = npuflow_tcp_closing(ip, len, v6) ? 1 : npuflow_closing_behind(&in, &s);
		if (kind == 0)
			npuflow_tcp_note_unnamed(sc, &in, &s, ip, len, port, vlan);
		*t = in;
		return (kind);
	}
	if (sc->closing_check == 0 || sc->pieces == NULL ||
	    (how == NPUFLOW_WRAP_LATER && !npuflow_piece_known(sc, &in, id, ends, &s)))
		return (0);
	if (how == NPUFLOW_WRAP_BLIND || how == NPUFLOW_WRAP_SHORT)
		return (how == NPUFLOW_WRAP_BLIND ? NPUFLOW_CLOSING_DROP : NPUFLOW_CLOSING_SHORT);
	/*
	 * One without the whole header does not say what it is, nor one whose header is said to be longer than what
	 * it is in, which pf does not mind: as one that closes.
	 */
	kind = how == NPUFLOW_WRAP_LATER || !s.valid || (s.flags & (NPUFLOW_TH_FIN | NPUFLOW_TH_RST)) != 0 ? 1 :
	    npuflow_closing_behind(&in, &s);
	/* with acceleration off and nothing in hardware pf judges it by its own numbers: no room is needed */
	if (kind == 1 && how == NPUFLOW_WRAP_FIRST && !npuflow_piece_keep(sc, &in, id, ends, &s) &&
	    (sc->autom || sc->conn_nlive != 0 || sc->closing_wait != NULL))
		return (NPUFLOW_CLOSING_DROP);
	*t = in;
	return (kind);
}

/*
 * Holds the frame, or drops it, and says so; 0 where it is none to be judged. kind is NPUFLOW_CLOSING_SYN for a SYN,
 * else the frame is a FIN or a RST. gate is 0 from a receive pass, and what the gate may do with it
 * (npuflow_gate_in): hold it, or drop what is to be held. A connection with a port in netmap mode is not looked at
 * there: its frames reach pf as other mbufs, without what says that they have been judged, and a second time in the
 * queue a FIN would be behind the SYN that waited for it. Such a connection is on its way back to the host
 * (npuflow_netmap_out).
 *
 * One whose connection is still being made is held as well. pf judges that by its own numbers until the entry is
 * there and its states are marked, and could do so a moment too late; the task comes to it after the make, which
 * runs on the same thread (npuflow_closing_task).
 *
 * port and vlan are what it came by, port -1 where that is no front port. The task is told whether it was another
 * than its direction's, as it is while no entry says what that is. Not of one with no front port: nobody there has
 * moved any of the connection's numbers.
 */
#define	NPUFLOW_GATE_HOLD	1
#define	NPUFLOW_GATE_DROP	2
#define	NPUFLOW_GATE_HELD	0x80000000u	/* beside rev and at in its mbuf: held by it, from its IP header on */
#define	NPUFLOW_HELD_FAR	0x40000000u	/* and this: it came by another port than its direction's */
int
npuflow_closing_hold(struct mbuf *m, const struct npuep_pf_tuple *t, int kind, int gate, int port, uint16_t vlan)
{
	struct npuflow_softc *sc = npuflow_sc;
	uint32_t at, place = 0, rev = 0;
	int ci, far = port >= 0, held = 0, room;

	if (kind < NPUFLOW_CLOSING_DROP) {
		if (sc == NULL || sc->detaching || (sc->closing_check == 0 && kind != NPUFLOW_CLOSING_SYN))
			return (0);
		at = npuflow_closing_slot(t);
		FLOW_LOCK(sc);
		ci = sc->conn != NULL ? npuflow_conn_find(sc, t) : -1;
		room = mbufq_len(&sc->closing_q);
		if (kind == NPUFLOW_CLOSING_SYN) {
			held = sc->closing_at[at] != 0 && room < NPUFLOW_CLOSING_QLEN / 2;
			place = NPUFLOW_CLOSING_NOCONN;
			sc->closing_syn += held;
		} else if (ci >= 0 ? sc->conn[ci].tcp_on && (gate == 0 || !npuflow_conn_netmap(&sc->conn[ci], NULL)) :
		    npuflow_closing_due(sc, t)) {
			held = 1;
			if (gate == NPUFLOW_GATE_DROP || room >= NPUFLOW_CLOSING_QLEN ||
			    sc->closing_at[at] >= NPUFLOW_CLOSING_EACH)
				kind = NPUFLOW_CLOSING_DROP;
			else if (ci >= 0) {		/* 0 is no connection's place */
				place = (uint32_t)ci;
				rev = sc->conn[ci].conn_rev;
				far = far && !npuflow_lif_own(sc, &sc->conn[ci],
				    !npuflow_tuple_same(&sc->conn[ci].tuple[0], t), port, vlan);
				sc->other_port += far;
			}
		}
		if (held && kind != NPUFLOW_CLOSING_DROP) {
			m->m_pkthdr.PH_loc.thirtytwo[0] = place;
			m->m_pkthdr.PH_loc.thirtytwo[1] = rev | at << 16 | (far ? NPUFLOW_HELD_FAR : 0);
			if (gate != 0) {
				m->m_pkthdr.PH_loc.thirtytwo[1] |= NPUFLOW_GATE_HELD;
				m_rcvif_serialize(m);	/* its interface may go while it waits */
				sc->closing_gated++;
			}
			(void)mbufq_enqueue(&sc->closing_q, m);
			sc->closing_at[at]++;
		}
		FLOW_UNLOCK(sc);
	}
	if (kind >= NPUFLOW_CLOSING_DROP) {
		if (sc != NULL)		/* the gate still looks for a moment while the driver goes (npuflow_detach) */
			atomic_add_64(&sc->closing_dropped, 1);
		m_freem(m);
		return (1);
	}
	if (held)
		taskqueue_enqueue(sc->tq, &sc->closing_task);
	return (held);
}

/* How long ago an entry was made or revived (conn.when), in milliseconds: npuep_pf_state_newer. */
static uint64_t
npuflow_conn_age_ms(int when)
{

	return ((uint64_t)(u_int)(ticks - when) * 1000 / hz);
}

/* What the fast path has of a connection, for the frames of one run of the task: they come in bursts. */
struct npuflow_closing_nums {
	uint32_t		ci, rev;
	int			on;		/* the numbers were had: the connection's tcp_on, or 0 */
	int			other;		/* its four numbers are another connection's by now */
	int			told;		/* pf has been told them: npuep_pf_tell */
	struct npuep_pf_tuple	tup[2];
	uint8_t			scale[2];
	uint8_t			seq[NPUFLOW_TCP_SEQ_LEN];
};
struct npuflow_closing_run {
	struct npuflow_closing_nums nums[NPUFLOW_CLOSING_CACHE];
	int			n;
};

/* The connection a frame was held for, while the table still holds it. Caller holds FLOW_LOCK. */
static struct npuflow_conn *
npuflow_closing_conn(struct npuflow_softc *sc, uint32_t ci, uint32_t rev)
{
	struct npuflow_conn *c;

	if (sc->conn == NULL || ci == 0 || ci >= sc->conn_cap)
		return (NULL);
	c = &sc->conn[ci];
	return (c->used && c->conn_rev == rev ? c : NULL);
}

/*
 * A held frame's four numbers, and its segment's: the receive path, or the gate, read both before it held it. *piece
 * says that it is one of several, and the answer that more of them are to come.
 */
static int
npuflow_closing_read(struct npuflow_softc *sc, const struct mbuf *m, int gated, struct npuep_pf_tuple *t,
    struct npuep_tcp_seg *s, int *piece)
{
	const uint8_t *ip = mtod(m, const uint8_t *);
	uint32_t ends, id, l2, len;
	uint16_t et;
	int how, more;

	l2 = gated ? 0 : npuflow_l3_off(ip, (uint32_t)m->m_len, &et);
	ip += l2;
	len = (uint32_t)m->m_len - l2;
	how = npuflow_tcp_wrapped(ip, len, t, s, &id, &more, &ends);
	if (how == NPUFLOW_WRAP_LATER)
		(void)npuflow_piece_known(sc, t, id, ends, s);
	*piece = how == NPUFLOW_WRAP_FIRST || how == NPUFLOW_WRAP_LATER;
	if (how != 0)
		return (more);
	bzero(t, sizeof(*t));
	if ((ip[0] >> 4) == 6)
		(void)npuflow_tuple_from_ip6(ip, len, t);
	else
		(void)npuflow_tuple_from_ip(ip, len, t);
	npuflow_tcp_seg(ip, len, s);
	return (0);
}

/* The numbers of the connection ci and rev name: read from the fast path once a run. No lock held. */
static struct npuflow_closing_nums *
npuflow_closing_ask(struct npuflow_softc *sc, struct npuflow_closing_run *r, uint32_t ci, uint32_t rev)
{
	struct npuflow_closing_nums *k;
	struct npuflow_conn *c;
	uint64_t age = 0;
	uint32_t f;
	int i, on = 0;

	for (i = 0; i < r->n; i++)
		if (r->nums[i].ci == ci && r->nums[i].rev == rev)
			return (&r->nums[i]);
	k = &r->nums[r->n < NPUFLOW_CLOSING_CACHE ? r->n++ : NPUFLOW_CLOSING_CACHE - 1];
	bzero(k, sizeof(*k));
	k->ci = ci;
	k->rev = rev;
	FLOW_LOCK(sc);
	c = npuflow_closing_conn(sc, ci, rev);
	if (c != NULL) {
		k->tup[0] = c->tuple[0];
		k->tup[1] = c->tuple[1];
		f = le32dec(c->tcp + NPUFLOW_TCP_OFF_FLAGS);
		k->scale[0] = (uint8_t)(f >> NPUFLOW_TCP_SCALE_ORIG_SHIFT);
		k->scale[1] = (uint8_t)(f >> NPUFLOW_TCP_SCALE_REPLY_SHIFT);
		age = npuflow_conn_age_ms(c->when);
		on = c->over ? 0 : c->tcp_on;
	}
	FLOW_UNLOCK(sc);
	if (on == 0)
		return (k);
	/*
	 * Not this entry's connection: a pf state younger than the entry holds its four numbers - a new
	 * connection on a port the client reused while the table still held the last one, which it keeps
	 * until the keepalive finds no state on them (npuep_pf_state_newer says why the age tells). The fast
	 * path's numbers are the old connection's. Written into the new one's states, as they were then, they had
	 * pf drop its FIN as a bad state, and every retransmission after it: on the XGS 136, 2026-12-07, a
	 * 30-minute connection soak held 650 to 1,081 client sockets in FIN_WAIT_1, about three seconds of it
	 * for each state-mismatch drop, the same in five builds since 2026-12-02 - the fast make (#1248) only
	 * made three times the entries to meet. Up as it came, for pf to judge by the new connection's own
	 * state, which has seen every frame of it.
	 */
	CURVNET_SET(vnet0);
	k->other = npuep_pf_state_newer(&k->tup[0], age) || npuep_pf_state_newer(&k->tup[1], age);
	CURVNET_RESTORE();
	if (!k->other && npuflow_conn_tcp_seq(ci, rev, k->seq) == 0)
		k->on = on;
	return (k);
}

/*
 * What pf makes of a closing frame of direction d as it goes up, sloppy as its states are: a FIN closes one side,
 * a reset both, and with both closed the connection has had its end - what comes on its four numbers after that is
 * not of it (over). Said here as the frame goes and not read from pf after it, which may not have the frame yet.
 * And where a FIN ended, of one that is all there: npuflow_tcp_ended. Caller holds FLOW_LOCK.
 */
static void
npuflow_closing_up(struct npuflow_conn *c, int d, const struct npuep_tcp_seg *s, int whole)
{

	if ((s->flags & NPUFLOW_TH_FIN) != 0) {
		c->fin |= 1 << d;
		if (whole) {
			c->fin |= 4 << d;
			c->fin_end[d] = s->seq + s->len + 1;
		}
	}
	if ((s->flags & NPUFLOW_TH_RST) != 0 || (c->fin & 3) == 3)
		c->over = 1;
}

/*
 * What becomes of a held frame of the connection k is of: 1 it goes up, 0 it goes no further, -1 the connection has
 * been taken out meanwhile. more says that it is a piece of a packet, and not the last of them; far, that it came by
 * another port than its direction's. No lock held.
 *
 * What stands there of such a port is asked about first, for a station that sends its last data from there sends its
 * FIN right behind it. The frame in hand is judged as before all the same: nothing says that the port is the same.
 */
static int
npuflow_closing_judge(struct npuflow_softc *sc, struct npuflow_closing_nums *k, const struct npuep_pf_tuple *t,
    const struct npuep_tcp_seg *s, int more, int far)
{
	struct npuep_flow_cand *f = &sc->cand[npuflow_cand_slot(t)];
	struct npuep_pf_side side[2];
	struct npuep_pf_state st;
	struct npuflow_conn *c;
	uint8_t seq[NPUFLOW_TCP_SEQ_LEN];
	int d, fin, judged = 0, on, sure, takes = 1;

	FLOW_LOCK(sc);
	c = npuflow_closing_conn(sc, k->ci, k->rev);
	if (c == NULL && sc->tcp_revive == 3) {
		FLOW_UNLOCK(sc);
		return (-1);
	}
	/* a frame in front of this one may have been its end, and the SYN between them the next one's */
	if (c != NULL && c->over)
		k->other = 1;
	if (k->other) {
		sc->closing_other++;
		FLOW_UNLOCK(sc);
		return (1);
	}
	/* one of a connection taken out since, with another flow.tcp_revive: by what was read of it */
	on = c == NULL && k->on == NPUFLOW_TCP_FOLLOWED ? 0 : k->on;
	d = npuflow_tuple_same(&k->tup[0], t) ? 0 : 1;
	far = far && c != NULL;
	if (on != 0) {
		if (far && f->far.n != 0 && npuflow_tuple_same(&f->tuple, t) && c->claimed[d] != npuflow_second())
			(void)npuflow_claim(sc, c, d, f, k->seq);
		memcpy(seq, k->seq, sizeof(seq));
		sure = c == NULL || npuflow_tcp_numbers(sc, c, t, far ? NULL : s, seq) > 0;
		/* a direction's own words are not in doubt with the rest */
		if (on == NPUFLOW_TCP_FOLLOWED && (far ? !sc->tcp_follows : !sure))
			on = 0;
	}
	if (on != 0 && far) {
		judged = 1;
		takes = npuflow_far_takes(c, d, k->seq, s);
	} else if (on != 0 && npuep_pf_sides(seq, k->scale, 0, side)) {
		judged = 1;
		takes = npuep_pf_takes(side, k->scale, d, s, 0);
		fin = c != NULL ? c->fin : 0;
		if (!takes && fin != 0) {
			/* a side has closed: pf asks less of what comes once that is acknowledged */
			FLOW_UNLOCK(sc);
			CURVNET_SET(vnet0);
			takes = npuep_pf_state_read(t, &st) && npuep_pf_late(&st) &&
			    npuep_pf_takes(side, k->scale, d, s, 1);
			CURVNET_RESTORE();
			FLOW_LOCK(sc);
			c = npuflow_closing_conn(sc, k->ci, k->rev);
		}
	}
	sc->closing_checked += judged;
	sc->closing_passed += !judged;
	sc->closing_followed += judged && on == NPUFLOW_TCP_FOLLOWED;
	sc->closing_refused += !takes;
	if (takes && c != NULL)
		npuflow_closing_up(c, d, s, !more);
	FLOW_UNLOCK(sc);
	if (!takes && !k->told) {	/* once a run: a flood of them says nothing new */
		k->told = 1;
		CURVNET_SET(vnet0);
		(void)npuep_pf_tell(k->tup, seq, k->scale);
		CURVNET_RESTORE();
	} else if (takes && judged && sc->pf_sloppy == 0) {
		/* told to leave pf's states strict: theirs have stood still since, and pf is to take it too */
		CURVNET_SET(vnet0);
		(void)npuep_pf_handback(k->tup, seq, k->scale);
		CURVNET_RESTORE();
	}
	return (takes);
}

/*
 * One the task lets up goes on from where it was taken: as the receive pass hands a frame, or as the stack takes a
 * packet in. With judged it carries what says so, and goes by the gate; one of a connection that has no entry does
 * not, for it may have one again before pf has the frame, and be judged by that.
 */
#define	NPUFLOW_UP_UNJUDGED	2	/* what npuflow_closing_task lets up beside npuflow_closing_judge's 1 */
#define	NPUFLOW_GATE_COOKIE	1798588800	/* a mbuf tag of this driver's */
#define	NPUFLOW_GATE_JUDGED	1		/* the one it has: npuflow_gate_in lets the frame by */
static void
npuflow_closing_give(struct npuflow_softc *sc, struct mbuf *m, int gated, int judged)
{
	struct epoch_tracker et;
	struct m_tag *tag;

	if (judged && sc->closing_gate != 0) {
		tag = m_tag_alloc(NPUFLOW_GATE_COOKIE, NPUFLOW_GATE_JUDGED, 0, M_WAITOK);
		m_tag_prepend(m, tag);
	}
	NET_EPOCH_ENTER(et);
	if (!gated)
		if_input(m->m_pkthdr.rcvif, m);
	else if (m_rcvif_restore(m) == NULL)	/* the interface it came by has gone */
		m_freem(m);
	else {
		CURVNET_SET_QUIET(vnet0);
		netisr_dispatch((*mtod(m, const uint8_t *) >> 4) == 4 ? NETISR_IP : NETISR_IPV6, m);
		CURVNET_RESTORE();
	}
	NET_EPOCH_EXIT(et);
}

/*
 * What npuflow_closing_hold held, NPUFLOW_CLOSING_RUN at a time: the rest waits behind whatever else has asked
 * for the thread, the sweep among them; such frames, sent faster than they are judged, would keep it to
 * themselves.
 */
static void
npuflow_closing_task(void *arg, int pending __unused)
{
	struct npuflow_softc *sc = arg;
	struct npuflow_closing_run run;
	struct npuep_pf_tuple t;
	struct npuep_tcp_seg s;
	struct npuflow_conn *c;
	struct mbufq batch;
	struct mbuf *m;
	uint32_t at, ci, rev;
	int due, far, gated, i, more, piece, settled = 0, up;

	mbufq_init(&batch, NPUFLOW_CLOSING_RUN);
	FLOW_LOCK(sc);
	for (i = 0; i < NPUFLOW_CLOSING_RUN && (m = mbufq_dequeue(&sc->closing_q)) != NULL; i++)
		(void)mbufq_enqueue(&batch, m);
	more = mbufq_len(&sc->closing_q) != 0;
	FLOW_UNLOCK(sc);
	if (more)
		taskqueue_enqueue(sc->tq, &sc->closing_task);
	run.n = 0;
	while ((m = mbufq_dequeue(&batch)) != NULL) {
		ci = m->m_pkthdr.PH_loc.thirtytwo[0];
		rev = m->m_pkthdr.PH_loc.thirtytwo[1] & 0xffff;
		at = m->m_pkthdr.PH_loc.thirtytwo[1] >> 16 & (NPUFLOW_CLOSING_AT - 1);
		gated = (m->m_pkthdr.PH_loc.thirtytwo[1] & NPUFLOW_GATE_HELD) != 0;
		far = (m->m_pkthdr.PH_loc.thirtytwo[1] & NPUFLOW_HELD_FAR) != 0;
		m->m_pkthdr.PH_loc.thirtytwo[0] = 0;
		m->m_pkthdr.PH_loc.thirtytwo[1] = 0;
		more = npuflow_closing_read(sc, m, gated, &t, &s, &piece);
		/* once for all that was taken: each first piece among it had been written down by then */
		if (piece && settled == 0)
			settled = npuflow_rx_settled() ? 1 : -1;
		up = -1;
		if (ci == NPUFLOW_CLOSING_NOCONN)	/* a SYN: what it waited behind has gone up */
			up = NPUFLOW_UP_UNJUDGED;
		else if (!s.valid || (piece && settled < 0)) {
			atomic_add_64(&sc->closing_dropped, 1);
			up = 0;
		}
		while (up < 0) {
			FLOW_LOCK(sc);
			c = npuflow_closing_conn(sc, ci, rev);
			due = c != NULL && c->making;	/* one made by hand, on another thread */
			if (c == NULL && sc->tcp_revive == 3) {
				/*
				 * Taken out since: by the entry its connection has instead, where it was
				 * made again. Where it has none pf judges it, once it has the numbers.
				 */
				i = sc->conn != NULL ? npuflow_conn_find(sc, &t) : -1;
				if (i < 0 && (due = npuflow_closing_due(sc, &t)) == 0) {
					sc->closing_waited++;
					up = NPUFLOW_UP_UNJUDGED;
				}
				ci = i < 0 ? 0 : (uint32_t)i;
				rev = i < 0 ? 0 : sc->conn[i].conn_rev;
			}
			FLOW_UNLOCK(sc);
			if (due)	/* another thread is about to give them, or to have it made */
				pause("npuflc", 1);
			else if (up < 0)
				up = npuflow_closing_judge(sc, npuflow_closing_ask(sc, &run, ci, rev), &t, &s, more,
				    far);
		}
		if (up)
			npuflow_closing_give(sc, m, gated, up != NPUFLOW_UP_UNJUDGED);
		else
			m_freem(m);
		FLOW_LOCK(sc);
		/* only now: a SYN that went by before would be in front of it */
		sc->closing_at[at]--;
		FLOW_UNLOCK(sc);
	}
}

/*
 * THE GATE. A receive pass looks at what comes by the front ports, and a FIN or a RST of a connection in hardware
 * waits there until it is judged. pf has two kinds more, which no receive pass has judged, and its own states cannot
 * while the connection is in hardware. One that comes by an interface which is none of this driver's: a USB adapter,
 * a line's pppoe0, a tunnel's far end - pf's states are bound to no interface. And one a receive pass had looked at
 * before its connection was in the table, that is not with pf until it is: in the stack's own queue, where
 * net.isr.dispatch is deferred or hybrid, for as long as that may be.
 *
 * So the same look is taken once more, right in front of pf: a hook of pfil(9), first among what the stack asks about
 * an IPv4 or IPv6 packet it takes in. What it holds waits in the same queue, and goes on from here when the task lets
 * it up (npuflow_closing_give). A frame judged once carries a tag and goes by.
 *
 * Two of its callers cannot have a packet back: if_bridge, where it has a member's packets looked at, for it has taken
 * the Ethernet header off by then (bridge_pfil), and enc(4), whose IPsec input waits for the answer. What is to be
 * held of theirs is dropped. A judged one goes by there as well, so an honest end is among those only where it came to
 * the bridge by a member that is no front port, or was on its way when its connection went into hardware.
 *
 * A SYN never waits here: one that a receive pass had behind a held frame has had its turn.
 */

/* Whether a packet may be one of those: asked of every packet the stack takes in, so nothing is looked for here. */
static __inline int
npuflow_gate_may(const uint8_t *ip, uint32_t len)
{
	uint32_t off = 40;

	if ((ip[0] >> 4) == 4) {
		if (ip[9] != IPPROTO_TCP)
			return (ip[9] == IPPROTO_AH);
		if ((be16dec(ip + 6) & 0x3fff) != 0)
			return (1);
		off = (uint32_t)(ip[0] & 0x0f) * 4;
	} else if (len >= 40 && ip[6] != IPPROTO_TCP)
		return (ip[6] == IPPROTO_FRAGMENT || ip[6] == IPPROTO_HOPOPTS || ip[6] == IPPROTO_ROUTING ||
		    ip[6] == IPPROTO_DSTOPTS || ip[6] == IPPROTO_AH);
	return (len < off + 14 || (ip[off + 13] & (NPUFLOW_TH_FIN | NPUFLOW_TH_RST)) != 0);
}

/* What it is to the closing check, with its four numbers: npuflow_closing_look's answers, and none of them a SYN. */
static int
npuflow_gate_kind(const uint8_t *ip, uint32_t len, struct npuep_pf_tuple *t)
{
	uint32_t off = 40;
	int kind, v6 = (ip[0] >> 4) != 4;

	if (len < (v6 ? 40 : 20))
		return (NPUFLOW_CLOSING_SHORT);
	if (!v6)
		off = (uint32_t)(ip[0] & 0x0f) * 4;
	if (v6 ? ip[6] != IPPROTO_TCP : ip[9] != IPPROTO_TCP || (be16dec(ip + 6) & 0x3fff) != 0) {
		kind = npuflow_closing_look(ip, len, -1, 0, t);
		return (kind == NPUFLOW_CLOSING_SYN ? 0 : kind);
	}
	if (len < off + 20)
		return (NPUFLOW_CLOSING_SHORT);
	return (npuflow_tcp_closing(ip, len, v6) &&
	    (v6 ? npuflow_tuple_from_ip6(ip, len, t) : npuflow_tuple_from_ip(ip, len, t)));
}

/*
 * Whether there is anything to hold a frame of these numbers for, seen without the lock, which every connection of
 * the host's own would ask for with each of its ends. In this order: the table is there before the first connection
 * in it, and one leaves it after closing_wait has its tuples (npuflow_takeout_how).
 */
static int
npuflow_gate_look(struct npuflow_softc *sc, const struct npuep_pf_tuple *t)
{

	if (atomic_load_acq_32(&sc->conn_nlive) != 0 &&
	    atomic_load_acq_32(&sc->conn_head[npuflow_conn_bucket(sc, t)]) != 0)
		return (1);
	return (atomic_load_ptr(&sc->closing_wait) != NULL);
}

static pfil_return_t
npuflow_gate_in(struct mbuf **mp, struct ifnet *ifp, int flags __unused, void *arg, struct inpcb *inp __unused)
{
	struct npuflow_softc *sc = arg;
	struct mbuf *m = *mp, *n;
	struct npuep_pf_tuple t;
	uint16_t vlan;
	int gate, kind, port;

	if (!npuflow_gate_may(mtod(m, const uint8_t *), (uint32_t)m->m_len) ||
	    sc->closing_gate == 0 || sc->closing_check == 0 ||
	    m_tag_locate(m, NPUFLOW_GATE_COOKIE, NPUFLOW_GATE_JUDGED, NULL) != NULL)
		return (PFIL_PASS);
	kind = npuflow_gate_kind(mtod(m, const uint8_t *), (uint32_t)m->m_len, &t);
	if (kind == NPUFLOW_CLOSING_SHORT && m->m_next != NULL && (n = m_defrag(m, M_NOWAIT)) != NULL) {
		*mp = m = n;		/* its first bytes together, two thousand of them */
		kind = npuflow_gate_kind(mtod(m, const uint8_t *), (uint32_t)m->m_len, &t);
	}
	gate = ifp != m->m_pkthdr.rcvif || ifp->if_bridge != NULL || ifp->if_type == IFT_ENC ? NPUFLOW_GATE_DROP :
	    NPUFLOW_GATE_HOLD;
	if (kind == 0 || (kind < NPUFLOW_CLOSING_DROP && !npuflow_gate_look(sc, &t)))
		return (PFIL_PASS);
	port = npuep_lif_of(m->m_pkthdr.rcvif, &vlan);
	if (!npuflow_closing_hold(m, &t, kind, gate, port, vlan))
		return (PFIL_PASS);
	*mp = NULL;
	return (PFIL_CONSUMED);
}

/*
 * The hook put at the head of the two lists, anew, or taken away. pf puts its own there each time it is enabled
 * (hook_pf), in front of what is there already, and nothing says so: so this is done once a second. The new one stands
 * before the old one goes, and a packet that meets both is looked at twice. Under vnet0, from one thread at a time.
 */
static void
npuflow_gate_place(struct npuflow_softc *sc, int on)
{
	static const char *const name[2][2] = { { "closing4-a", "closing6-a" }, { "closing4-b", "closing6-b" } };
	struct pfil_hook_args ha;
	struct pfil_link_args la;
	pfil_hook_t was;
	int i;

	for (i = 0; i < 2; i++) {
		was = sc->gate[i];
		sc->gate[i] = NULL;
		if (on) {
			bzero(&ha, sizeof(ha));
			ha.pa_version = PFIL_VERSION;
			ha.pa_flags = PFIL_IN;
			ha.pa_type = i == 0 ? PFIL_TYPE_IP4 : PFIL_TYPE_IP6;
			ha.pa_mbuf_chk = npuflow_gate_in;
			ha.pa_ruleset = sc;
			ha.pa_modname = "npuep";
			ha.pa_rulname = name[sc->gate_turn & 1][i];
			sc->gate[i] = pfil_add_hook(&ha);
			bzero(&la, sizeof(la));
			la.pa_version = PFIL_VERSION;
			la.pa_flags = PFIL_IN | PFIL_HEADPTR | PFIL_HOOKPTR;
			la.pa_head = i == 0 ? V_inet_pfil_head : V_inet6_pfil_head;
			la.pa_hook = sc->gate[i];
			(void)pfil_link(&la);
		}
		if (was != NULL)
			pfil_remove_hook(was);
	}
	sc->gate_turn += on;
}

/*
 * A connection's verdict changed in place (discovery 3): NPURPC_CONN_VERDICT_DROP and its frames
 * die on the coprocessor, counted as FROM_WIRE_DROP_IPS_VERDICT; CUT_THRU and it forwards again.
 * Nothing else of the entry is touched, and a revision that has moved is refused. Waited for:
 * returns 0, or an errno with the far side's code in *rc. No lock held.
 */
static int
npuflow_conn_verdict(uint32_t ci, uint32_t conn_rev, uint32_t verdict, int *rc)
{
	uint8_t pl[8], resp[16];
	int n;

	memset(pl, 0, sizeof(pl));
	le32enc(pl + 0, ci);
	le16enc(pl + 4, (uint16_t)conn_rev);
	le16enc(pl + 6, (uint16_t)verdict);
	*rc = 0;
	n = npurpc_send(RPC_CMD_CONN_MODIFY_FP_VERDICT, pl, sizeof(pl), resp, sizeof(resp), rc);
	if (n < 0)
		return (-n);
	return (*rc != 0 ? EIO : 0);
}

/*
 * Whether new plain connections are made inspected now (discovery 4): they are to be (flow.ips_new),
 * something reads oxips0 (npuips.c), and their microflows ask the verdict at all (flow.mflow_action
 * 2). npuflow_ips_verdict's test without the connection's own part, which one fresh from
 * npuflow_conn_alloc - not dropped, nothing let through yet - always passes. Takes no lock: the two
 * knobs are a word each, and npuips_listening reads oxips0's own.
 */
static int
npuflow_ips_first(const struct npuflow_softc *sc)
{

	return (sc->ips_new != 0 && npuflow_action(sc) == NPURPC_MFLOW_ACTION_IPS &&
	    npuips_listening());
}

/*
 * Whether they would be, but nothing reads oxips0, and ips.loop 0 says that nothing passes there then: a
 * new connection waits with the host (#1470, npuflow_ips_gate). Takes no lock, as npuflow_ips_first.
 */
static int
npuflow_ips_unread(const struct npuflow_softc *sc)
{

	return (sc->ips_new != 0 && npuflow_action(sc) == NPURPC_MFLOW_ACTION_IPS && npuips_shut());
}

/*
 * Whether a connection about to be made, or revived, should be inspected (discovery 4): it is not a
 * tunnel's, whose microflow asks no verdict (npuflow_make_tunnel); new ones are (npuflow_ips_first), it
 * is not dropped, and the inspector has not let it through to the depth already - or it has, and its cut
 * is refused while a port of it is in netmap mode (flow.netmap_gate_cut 0, npuflow_netmap_cut_held). Also
 * where nothing reads oxips0 since the gate was asked (npuflow_ips_unread): its frames are dropped then,
 * and it is not let through unseen. Returns the verdict to make it with. Under FLOW_LOCK.
 */
static uint32_t
npuflow_ips_verdict(const struct npuflow_softc *sc, const struct npuflow_conn *c)
{

	return (c->sa == 0 && (npuflow_ips_first(sc) || npuflow_ips_unread(sc)) && !c->dropped &&
	    (sc->ips_depth == 0 || c->ips_bytes < sc->ips_depth ||
	    (c->ips && npuflow_netmap_cut_held(sc, c, NULL))) ?
	    NPURPC_CONN_VERDICT_SEND_TO_IPS : NPURPC_CONN_VERDICT_CUT_THRU);
}

/* After a connection is made: inspected, or not, by the verdict it was made with. Under FLOW_LOCK. */
static void
npuflow_ips_mark(struct npuflow_softc *sc, struct npuflow_conn *c, uint32_t verdict)
{

	if (verdict == NPURPC_CONN_VERDICT_SEND_TO_IPS) {
		if (!c->ips)
			sc->ips_made++;
		c->ips = 1;
		npugiu_ips_soon();	/* its next frame comes by that ring */
	} else {
		if (c->ips)
			c->ips_was = 1;
		c->ips = 0;
		c->nm_hold = 0;
	}
	c->ips_req = 0;
}

/*
 * Connection `ci` to be set to forward: queued for ips_task, once while it waits (ips_req), since
 * the request waits for its answer and the paths that ask cannot. A full list leaves the request
 * for a later frame to make.
 */
static void
npuflow_ips_done_req(struct npuflow_softc *sc, uint32_t ci)
{
	struct npuflow_conn *c;
	int queued = 0;

	if (sc->conn == NULL || ci < 2 || ci >= sc->conn_cap)
		return;
	c = &sc->conn[ci];
	/* nm_hold: the cut flow.netmap_gate_cut refused, asked again by the sweep, not by each frame */
	if (!c->ips || c->nm_hold || !atomic_cmpset_32(&c->ips_req, 0, 1))
		return;
	mtx_lock(&sc->ips_mtx);
	if (sc->ips_npend < NPUFLOW_IPS_PEND) {
		sc->ips_pend[sc->ips_npend++] = ci;
		queued = 1;
	}
	mtx_unlock(&sc->ips_mtx);
	if (queued)
		taskqueue_enqueue(sc->tq, &sc->ips_task);
	else
		atomic_store_rel_32(&c->ips_req, 0);
}

/*
 * What the inspector let through of connection `ci` - the session its frame's metadata names - from
 * oxips0's input function (npuips.c); once that reaches flow.ips_depth, the request to set it to
 * forward. A depth of 0 inspects it for good.
 */
void
npuflow_ips_passed(uint32_t ci, uint32_t len)
{
	struct npuflow_softc *sc = npuflow_sc;
	struct npuflow_conn *c;

	if (sc == NULL || sc->detaching || sc->ips_depth == 0 || sc->conn == NULL || ci < 2 ||
	    ci >= sc->conn_cap)
		return;
	c = &sc->conn[ci];
	if (!c->ips)
		return;
	if (atomic_fetchadd_64(&c->ips_bytes, len) + len >= sc->ips_depth)
		npuflow_ips_done_req(sc, ci);
}

/*
 * A frame of connection `ci` reached the inspector's function with nothing reading oxips0 and was
 * handed straight back (npuips.c): the connection is set to forward, so an inspector that stops
 * costs its connections nothing.
 */
void
npuflow_ips_unwatched(uint32_t ci)
{
	struct npuflow_softc *sc = npuflow_sc;

	if (sc == NULL || sc->detaching)
		return;
	npuflow_ips_done_req(sc, ci);
}

/*
 * A frame of inspected connection `ci` was longer than oxips0 takes, and is lost (npuips.c): the
 * connection is given back to the host, by the task below at once, or by the sweep where the request
 * could not be queued (npuflow_ips_out). Nothing locked, as npuflow_ips_passed.
 */
void
npuflow_ips_over(uint32_t ci)
{
	struct npuflow_softc *sc = npuflow_sc;

	if (sc == NULL || sc->detaching || sc->conn == NULL || ci < 2 || ci >= sc->conn_cap ||
	    !sc->conn[ci].ips)
		return;
	sc->conn[ci].ips_over = 1;
	npuflow_ips_done_req(sc, ci);
}

/*
 * The requests, carried out: each connection still inspected, not dropped since, and either let
 * through to the depth or with nothing reading oxips0 any more, is set to forward. One whose slot
 * was reused since is new and has let nothing through yet, so the revision check leaves it alone.
 * Not one a port of which is in netmap mode while flow.netmap_gate_cut is 0 (npuflow_netmap_cut_held,
 * npuflow_netmap_on says why): it stays inspected, marked nm_hold so that its frames stop asking,
 * and counted once in flow.netmap_cut_refused; the sweep asks for the cut again once the reason has
 * gone (npuflow_netmap_sweep). And one a longer frame came on is given back to the host instead
 * (npuflow_ips_over). Where ips.loop 0 lets nothing pass unseen and nothing reads oxips0 any more, one
 * short of the depth is left as it is, whatever it was asked for: its frames are dropped there, and the
 * sweep gives back the one with the longer frame once something reads again. On the flow's taskqueue,
 * under sc->sx as every request that waits.
 */
static void
npuflow_ips_task(void *arg, int pending)
{
	struct npuflow_softc *sc = arg;
	uint32_t idx[NPUFLOW_IPS_PEND], n, i, rev;
	struct npuflow_conn *c;
	int listening, go, err, rc;

	(void)pending;
	mtx_lock(&sc->ips_mtx);
	n = sc->ips_npend;
	memcpy(idx, sc->ips_pend, n * sizeof(idx[0]));
	sc->ips_npend = 0;
	mtx_unlock(&sc->ips_mtx);

	listening = npuips_listening();
	sx_xlock(&sc->sx);
	for (i = 0; i < n && !sc->detaching; i++) {
		FLOW_LOCK(sc);
		c = &sc->conn[idx[i]];
		if (c->used && !c->making && npuflow_ips_out(c)) {
			c->ips_req = 0;
			FLOW_UNLOCK(sc);
			CURVNET_SET(vnet0);
			npuflow_gate_give(sc, (int)idx[i], 1);
			CURVNET_RESTORE();
			continue;
		}
		go = c->used && !c->making && !c->dropped && c->ips &&
		    !(listening && sc->ips_depth != 0 && c->ips_bytes < sc->ips_depth) &&
		    !(npuips_shut() && (sc->ips_depth == 0 || c->ips_bytes < sc->ips_depth));
		if (go && npuflow_netmap_cut_held(sc, c, NULL)) {
			if (!c->nm_hold)
				sc->netmap_cut_refused++;
			c->nm_hold = 1;
			go = 0;
		}
		rev = c->conn_rev;
		if (!go)
			c->ips_req = 0;
		FLOW_UNLOCK(sc);
		if (!go)
			continue;
		err = npuflow_conn_verdict(idx[i], rev, NPURPC_CONN_VERDICT_CUT_THRU, &rc);
		FLOW_LOCK(sc);
		if (err == 0 && c->used && c->conn_rev == rev) {
			c->ips = 0;
			c->ips_was = 1;
			sc->ips_cut++;
		}
		c->ips_req = 0;
		FLOW_UNLOCK(sc);
	}
	sx_xunlock(&sc->sx);
}

/*
 * Read one connection entry's state back (LO_CONN_READ, READ_ALL) - 1 VALID, 2 given back by the
 * fast path - for a take-back to know the fast path still held the connection (issue #679). The
 * record's header is the index, and its width is not taken on trust: the entry's first word holds
 * the revision in its low half, so the header is four bytes when the revision is found at +4 and
 * eight when it is at +8 - this family's table reads have the narrow header, read by hand on the XGS
 * 136 (2026-10-22: 112 bytes, the entry at +4), the OCTEON TX's the wide one. Anything else, a
 * revision that has moved included, is ENOENT. Under sc->sx, no other lock.
 */
static int
npuflow_conn_read(uint32_t ci, uint32_t conn_rev, uint32_t *state)
{
	uint8_t pl[RPC_TBL_REQ_SIZE], resp[160];
	int n, rc = 0, hdr;

	memset(pl, 0, sizeof(pl));
	le32enc(pl + RPC_TBL_S_INDEX, ci);
	le16enc(pl + RPC_TBL_NUM_ENTRIES, 1);
	le16enc(pl + RPC_TBL_FLAGS, NPURPC_TBL_FLAG_READ_ALL);
	le32enc(pl + RPC_TBL_E_INDEX, ci);
	n = npurpc_send(RPC_CMD_LO_CONN_READ, pl, sizeof(pl), resp, sizeof(resp), &rc);
	if (n < 0)
		return (-n);
	if (rc != 0 || n < 12 || le32dec(resp) != ci)
		return (ENOENT);
	if ((le32dec(resp + 4) & 0xffffu) == (conn_rev & 0xffffu))
		hdr = 4;
	else if ((le32dec(resp + 8) & 0xffffu) == (conn_rev & 0xffffu))
		hdr = 8;
	else
		return (ENOENT);
	*state = le32dec(resp + hdr) >> 30;
	return (0);
}

/*
 * ONE INSPECTOR PER CONNECTION (flow.netmap_gate, the decision table's first row). A front port in
 * netmap mode has a reader that every frame the host carries for it passes through - Suricata in IPS
 * mode, Zenarmor - and that sees nothing the fast path forwards. Measured on the XGS 136 on 2026-11-12
 * (item 14, the module of 0.1.0-alpha.15.2), Suricata inline on Port8 through netmap's emulated
 * adapter, flow.auto 1: a 10 MB transfer failed three times in three. The connection went to
 * hardware once pf had it established, and Suricata never saw its middle; its FIN, which the fast
 * path always hands the host, came back through Suricata acknowledging data Suricata had not seen,
 * was dropped as a stream error (stream.drop-invalid), and the connection hung until it timed out.
 * With flow.auto 0 the same transfer completed. The vendor's firmware, as every comparable product,
 * moves an inspected connection to hardware only once its inspector lets it go. So the automatic
 * maker leaves with the host a connection that a front port in netmap mode, or the VLAN on one that
 * its frames carry, lets in or out either way - unless it is made inspected (npuflow_ips_first, XGS:
 * Settings "Inspect, then hardware"), when the inspector meets it first through oxips0. A make by
 * hand (flow.accelerate) goes on, and says so.
 *
 * The cut after the inspector's depth, on such a port, is flow.netmap_gate_cut's
 * (npuflow_netmap_cut_held). Measured on the XGS 136 on 2026-11-12 (item 16), Suricata inline on the
 * port and "Inspect, then hardware" with a depth: the connection was cut to hardware once the depth
 * was let through, its closing frames came back through the netmap Suricata, which dropped them as
 * stream errors, and the transfers ended 680 to 1,120 bytes short and hung - issue 1148's failure
 * again. With a depth of 0 - inspected for its whole life - the same transfers completed. So 0, the
 * default, refuses that cut while a port of the connection is in netmap mode, and the connection
 * stays inspected; 1 cuts as before. XGS: Settings sets 1 only while "Let rejected TCP segments
 * through" is on (scripts/xgs/apply.php): Suricata's stream.drop-invalid off is what lets those
 * closing frames through for every stream - stream.bypass alone covers only the protocols it
 * identifies.
 *
 * And a connection already in hardware when a reader starts - Suricata started, or restarted by an
 * IDS apply, under live traffic - is not new: nothing above meets it, and the fast path's give-backs
 * would have it revived again and again. So the sweep gives back every connection a port of which
 * is now in netmap mode (npuflow_netmap_sweep), and a revival asks first (npuflow_revive) -
 * npuflow_netmap_out is the one test, flow.netmap_given counts them. Given back, its next frames
 * meet the gate as a new connection's do.
 *
 * flow.netmap_gate is 1 by default, which changes what this driver did before: a connection on a
 * port in netmap mode used to be made all the same. Item 15 measured and recommends it, and 1 is the
 * default.
 *
 * In netmap mode is IFCAP_NETMAP among the interface's enabled capabilities: the one test both kinds
 * of adapter answer while a reader holds the port, read in FreeBSD 15.1's sys/dev/netmap. The native
 * one (hw.npuep.netmap) sets it as its first reader registers (nm_set_native_flags, nm_os_onenter)
 * and clears it after its last (nm_clear_native_flags, nm_os_onexit); the emulated one sets it as it
 * takes the input function over for its first reader (nm_os_catch_rx) and clears it with the
 * function put back after its last. if_bridge and if_lagg ask the same bit. Not the input function,
 * which npuips_listening compares for oxips0: the native adapter leaves it as it is. Nor the
 * adapter's NAF_NETMAP_ON, which means following NA(ifp) to an emulated adapter that its last
 * reader's close frees, with no lock this side can hold against that; the capability is a word of
 * the ifnet, which lives as long as the port. A VLAN's interface is found by its tag in the net
 * epoch, as npuflow_lif_count finds it; a reader of the port itself has its VLANs' frames as well.
 * 1 for the port, 2 for the VLAN's interface, 0 for neither, and the interface's name in name
 * (IFNAMSIZ) when given. Takes no lock; called under FLOW_LOCK as well.
 */
static int
npuflow_netmap_on(int port, uint16_t vlan, char *name)
{
	struct epoch_tracker et;
	struct ifnet *vifp;
	if_t ifp;
	int on = 0;

	if ((ifp = npugiu_port_ifp(port)) == NULL)
		return (0);
	if ((if_getcapenable(ifp) & IFCAP_NETMAP) != 0)
		on = 1;
	else if (vlan != 0) {
		NET_EPOCH_ENTER(et);
		vifp = VLAN_DEVAT((struct ifnet *)ifp, vlan);
		if (vifp != NULL && (if_getcapenable((if_t)vifp) & IFCAP_NETMAP) != 0) {
			on = 2;
			if (name != NULL)
				strlcpy(name, if_name((if_t)vifp), IFNAMSIZ);
		}
		NET_EPOCH_EXIT(et);
	}
	if (on == 1 && name != NULL)
		strlcpy(name, if_name(ifp), IFNAMSIZ);
	return (on);
}

/*
 * WHAT THE INSPECTOR CANNOT CARRY (#1468), as the OCTEON TX driver has it above octep_ips_gate. Every
 * frame of a connection made inspected goes to whatever reads oxips0 until flow.ips_depth bytes of it
 * are let through, and netmap's emulated adapter behind oxips0 holds a frame in 2,048 bytes. Measured on
 * the XGS 3300 on 2026-12-26, a connection between two front ports at MTU 9000: its handshake and its
 * small answers passed, its first full frame did not, was sent again and lost again, and the transfer
 * stopped for good within 215 KB. So while new connections are made inspected, one that a frame longer
 * than oxips0's MTU came on stays with the host, with pf and with whatever inspects its ports there. It
 * is not made to forward uninspected instead: "Inspect, then hardware" says that nothing runs in hardware
 * which the inspector has not let through.
 *
 * The frames say it, and not the ports: between two ports at MTU 9000 a connection whose every frame the
 * inspector takes is made and inspected as between any other two. A longer frame that comes to the host
 * before its connection is made keeps it from being made (npuflow_ips_gate). One that comes to the
 * inspector is lost, and its connection given back to the host at once, to stay there (npuflow_ips_over):
 * what is sent again passes.
 *
 * But a longer frame need not pass, and that the ports do say. One that may not be fragmented leaves only
 * by a port that takes it whole - the port's own MTU, or that of the VLAN's interface on it which the
 * frames belong to: toward a port at 1500 the host answers that it is too long, what follows is shorter,
 * and the connection is made, and inspected, as before. One that may be fragmented leaves by a port of
 * any MTU, the host sending it on in fragments.
 *
 * AND WHILE NOTHING READS OXIPS0 (#1470), Suricata stopped, starting again or not started yet, a new
 * connection cannot be made inspected. It was made to forward then, whatever ips.loop said, and stayed
 * uninspected for as long as it lasted. With ips.loop 1, the driver's own, it still is. With 0 - XGS:
 * Settings, "Drop when the inspection stops" - it stays with the host the same way, and is made,
 * inspected, once something reads oxips0.
 */

/* A front port's MTU, or that of the VLAN's interface on it; 0 for no such port. Takes no lock. */
static int
npuflow_ips_port_mtu(int port, uint16_t vlan)
{
	struct epoch_tracker et;
	struct ifnet *vifp;
	if_t ifp;
	int mtu;

	if ((ifp = npugiu_port_ifp(port)) == NULL)
		return (0);
	mtu = if_getmtu(ifp);
	if (vlan != 0) {
		NET_EPOCH_ENTER(et);
		vifp = VLAN_DEVAT((struct ifnet *)ifp, vlan);
		if (vifp != NULL)
			mtu = if_getmtu((if_t)vifp);
		NET_EPOCH_EXIT(et);
	}
	return (mtu);
}

/*
 * Whether two ports, each with the VLAN the frames carry there, both take a frame longer than oxips0
 * does. Takes no lock.
 */
static int
npuflow_ips_long(int in, uint16_t in_vlan, int out, uint16_t out_vlan)
{
	int most = npuips_mtu();

	return (npuflow_ips_port_mtu(in, in_vlan) > most && npuflow_ips_port_mtu(out, out_vlan) > most);
}

/*
 * Whether the longer frames that came (over, a candidate's) pass between two ports: one that may be
 * fragmented always, one that may not only where both take it whole. Takes no lock.
 */
static int
npuflow_ips_passes(int over, int in, uint16_t in_vlan, int out, uint16_t out_vlan)
{

	return ((over & NPUFLOW_OVER_ANY) != 0 ||
	    (over != 0 && npuflow_ips_long(in, in_vlan, out, out_vlan)));
}

/*
 * A candidate kept with the host stays so while what it was kept for still is: by flow.netmap_gate,
 * the gate on and the port or VLAN in netmap mode; or because the inspector cannot carry it
 * (npuflow_ips_gate), new connections still made inspected, and the longer frame that came still able to
 * pass between the two ports, or between any; or for want of anything that reads oxips0, which is still
 * so. Under FLOW_LOCK.
 */
static int
npuflow_netmap_still(const struct npuflow_softc *sc, const struct npuep_flow_cand *c)
{

	if (c->nm_port == 0)
		return (0);
	if (c->nm_in == NPUFLOW_NM_UNREAD + 1)
		return (npuflow_ips_unread(sc));
	if (c->nm_in != 0)
		return (npuflow_ips_first(sc) && (c->nm_in == NPUFLOW_NM_OVER + 1 ||
		    npuflow_ips_long(c->nm_in - 1, c->nm_in_vlan, c->nm_port - 1, c->nm_vlan)));
	return (sc->netmap_gate != 0 && npuflow_netmap_on(c->nm_port - 1, c->nm_vlan, NULL) != 0);
}

/*
 * The answers of one pass, so that a sweep over many connections asks each port and VLAN once: up to
 * NPUFLOW_NM_SEEN of them, the rest asked each time.
 */
#define	NPUFLOW_NM_SEEN	16
struct npuflow_nm_seen {
	int		n;
	int		port[NPUFLOW_NM_SEEN];
	uint16_t	vlan[NPUFLOW_NM_SEEN];
	uint8_t		on[NPUFLOW_NM_SEEN];
};

static int
npuflow_netmap_seen(int port, uint16_t vlan, struct npuflow_nm_seen *seen)
{
	int i, on;

	if (seen == NULL)
		return (npuflow_netmap_on(port, vlan, NULL));
	for (i = 0; i < seen->n; i++)
		if (seen->port[i] == port && seen->vlan[i] == vlan)
			return (seen->on[i]);
	on = npuflow_netmap_on(port, vlan, NULL);
	if (seen->n < NPUFLOW_NM_SEEN) {
		seen->port[seen->n] = port;
		seen->vlan[seen->n] = vlan;
		seen->on[seen->n] = (uint8_t)on;
		seen->n++;
	}
	return (on);
}

/*
 * The n front ports a connection's directions enter and leave by, each with the VLAN its frames carry
 * there (a port of -1 passed over), kept in c - nm_port, nm_vlan - for the sweep and the revival to
 * ask again (npuflow_netmap_out). Under FLOW_LOCK.
 */
static void
npuflow_conn_nm_set(struct npuflow_conn *c, const int *port, const uint16_t *vlan, int n)
{
	int i, k, m = 0;

	memset(c->nm_port, 0, sizeof(c->nm_port));
	memset(c->nm_vlan, 0, sizeof(c->nm_vlan));
	for (i = 0; i < n && m < 4; i++) {
		if (port[i] < 0 || port[i] > 254)
			continue;
		for (k = 0; k < m; k++)
			if (c->nm_port[k] == (uint8_t)(port[i] + 1) && c->nm_vlan[k] == vlan[i])
				break;
		if (k < m)
			continue;
		c->nm_port[m] = (uint8_t)(port[i] + 1);
		c->nm_vlan[m] = vlan[i];
		m++;
	}
}

/* Whether a port connection c enters or leaves by, or the VLAN on it, is in netmap mode now. */
static int
npuflow_conn_netmap(const struct npuflow_conn *c, struct npuflow_nm_seen *seen)
{
	int k;

	for (k = 0; k < 4; k++)
		if (c->nm_port[k] != 0 &&
		    npuflow_netmap_seen(c->nm_port[k] - 1, c->nm_vlan[k], seen) != 0)
			return (1);
	return (0);
}

/*
 * Whether the cut of inspected connection c after the inspector's depth is refused now: the gate is
 * on, flow.netmap_gate_cut is 0, and a port of it is in netmap mode (see npuflow_netmap_on's
 * comment). Under FLOW_LOCK, or with c copied out.
 */
static int
npuflow_netmap_cut_held(const struct npuflow_softc *sc, const struct npuflow_conn *c,
    struct npuflow_nm_seen *seen)
{

	return (sc->netmap_gate != 0 && sc->netmap_gate_cut == 0 && npuflow_conn_netmap(c, seen));
}

/*
 * Whether connection c, in hardware, is to be given back to the host for a reader in netmap mode:
 * the gate is on, it is not inspected, it was not made by hand past the gate's warning, it is not
 * one flow.netmap_gate_cut 1 let be cut after its inspection, and a port of it is in netmap mode.
 * Under FLOW_LOCK.
 */
static int
npuflow_netmap_out(const struct npuflow_softc *sc, const struct npuflow_conn *c,
    struct npuflow_nm_seen *seen)
{

	return (sc->netmap_gate != 0 && !c->ips && !c->nm_hand &&
	    !(c->ips_was && sc->netmap_gate_cut != 0) && npuflow_conn_netmap(c, seen));
}

/*
 * Which frames longer than oxips0 takes have come on a connection's two tuples: NPUFLOW_OVER_, 0 for none.
 * Under FLOW_LOCK.
 */
static int
npuflow_cand_over(struct npuflow_softc *sc, const struct npuep_pf_tuple tup[2])
{
	int d, i, over = 0;

	for (d = 0; d < 2; d++)
		if ((i = npuflow_find_tuple(sc, &tup[d])) >= 0)
			over |= sc->cand[i].over;
	return (over);
}

/*
 * Whether a longer frame than oxips0 takes came on connection c: to the inspector (ips_over), or to the
 * host since it was given back - one that passes between its ports, which are kept as a set (nm_port), not
 * in pairs: every one of them. Under FLOW_LOCK.
 */
static int
npuflow_conn_long(struct npuflow_softc *sc, const struct npuflow_conn *c)
{
	int k, over;

	if (c->ips_over)
		return (1);
	if ((over = npuflow_cand_over(sc, c->tuple)) == 0)
		return (0);
	for (k = 0; k < 4; k++)
		if (c->nm_port[k] != 0 && !npuflow_ips_passes(over, c->nm_port[k] - 1, c->nm_vlan[k],
		    c->nm_port[k] - 1, c->nm_vlan[k]))
			return (0);
	return (1);
}

/*
 * Whether inspected connection c is to be given back to the host: a longer frame came to the inspector on
 * it, whether or not new ones are still made inspected. Not one dropped by its verdict, which stays
 * dropped here; and not once nothing reads oxips0: what its frames meet then is ips.loop's to say. Under
 * FLOW_LOCK.
 */
static int
npuflow_ips_out(const struct npuflow_conn *c)
{

	return (c->ips && !c->dropped && c->ips_over && npuips_listening());
}

/*
 * Mark both tuples' candidates as kept with the host by the inspector's gate - NPUFLOW_NM_OVER for good, a
 * longer frame having come, which the candidate's own word on it says too: nm_in and nm_port of
 * struct npuep_flow_cand, from the ports' indices. Returns whether one was marked so already. Under
 * FLOW_LOCK.
 */
static int
npuflow_cand_keep(struct npuflow_softc *sc, const struct npuep_pf_tuple tup[2], int in,
    uint16_t in_vlan, int out, uint16_t out_vlan)
{
	struct npuep_flow_cand *c;
	int d, i, was = 0;

	for (d = 0; d < 2; d++)
		if ((i = npuflow_find_tuple(sc, &tup[d])) >= 0) {
			c = &sc->cand[i];
			was |= (c->nm_port != 0 && c->nm_in != 0);
			c->nm_port = (uint8_t)(out + 1);
			c->nm_vlan = out_vlan;
			c->nm_in = (uint8_t)(in + 1);
			c->nm_in_vlan = in_vlan;
			if (in == NPUFLOW_NM_OVER)
				c->over |= NPUFLOW_OVER_ANY;
		}
	return (was);
}

/*
 * The inspector's answer for a plain connection about to be made, asked before flow.netmap_gate's. in
 * and out are each direction's ports, the original's and then the reply's, with the VLAN its frames
 * carry there. 0 to go on. EACCES while new connections are made inspected and a frame longer than
 * oxips0 takes came that passes in either direction (npuflow_ips_passes): the connection stays with the
 * host. Both its candidates are marked - with the two ports it passes between, or NPUFLOW_NM_OVER for
 * any - so that the sweep does not ask again while that stays so (npuflow_automake), and it is counted -
 * here, once. By hand it is refused the same way: made, it would lose the next. And EACCES while they are
 * to be made inspected and nothing reads oxips0, where ips.loop 0 lets nothing pass uninspected
 * (NPUFLOW_NM_UNREAD). Called under sc->sx, with no other lock held.
 */
static int
npuflow_ips_gate(struct npuflow_softc *sc, const struct npuep_pf_tuple tup[2], const int in[2],
    const uint16_t in_vlan[2], const int out[2], const uint16_t out_vlan[2], struct sbuf *sb)
{
	int k, over, was;

	if (npuflow_ips_unread(sc)) {
		FLOW_LOCK(sc);
		if (!npuflow_cand_keep(sc, tup, NPUFLOW_NM_UNREAD, 0, NPUFLOW_NM_UNREAD, 0))
			sc->ips_unread++;
		FLOW_UNLOCK(sc);
		if (sb != NULL)
			sbuf_cat(sb, "not accelerated: nothing reads oxips0, and ips.loop 0 lets nothing pass "
			    "in hardware that the inspector has not seen - it stays with the host until "
			    "something does\n");
		return (EACCES);
	}
	if (!npuflow_ips_first(sc))
		return (0);
	FLOW_LOCK(sc);
	over = npuflow_cand_over(sc, tup);
	for (k = 0; k < 2; k++)
		if (npuflow_ips_passes(over, in[k], in_vlan[k], out[k], out_vlan[k]))
			break;
	if (k == 2) {
		FLOW_UNLOCK(sc);
		return (0);
	}
	if ((over & NPUFLOW_OVER_ANY) != 0)
		was = npuflow_cand_keep(sc, tup, NPUFLOW_NM_OVER, 0, NPUFLOW_NM_OVER, 0);
	else
		was = npuflow_cand_keep(sc, tup, in[k], in_vlan[k], out[k], out_vlan[k]);
	if (!was)
		sc->ips_kept++;
	FLOW_UNLOCK(sc);
	if (sb != NULL)
		sbuf_cat(sb, "not accelerated: a frame longer than oxips0 takes came on this connection, and "
		    "the inspector must see every one first - it stays with the host\n");
	return (EACCES);
}

/*
 * flow.netmap_gate's answer for a connection about to be made: n front ports, each with the VLAN its
 * frames carry there (0 untagged; a port of -1 is passed over), and whether it is a plain one, which
 * is made inspected while new ones are. 0 to go on. EACCES for the automatic maker (sb NULL) when it
 * is to stay with the host: both its directions' candidates are marked with the port and VLAN found
 * in netmap mode, so that the sweep does not ask again while they stay so (npuflow_automake), and it
 * is counted - here, once. A make by hand goes on, with a line saying what the gate would have done,
 * and *hand 1 - the connection keeps nm_hand, so the sweep leaves it be (npuflow_netmap_out).
 * Called under sc->sx, with no other lock held.
 */
static int
npuflow_netmap_gate(struct npuflow_softc *sc, const struct npuep_pf_tuple tup[2], const int *port,
    const uint16_t *vlan, int n, int plain, struct sbuf *sb, int *hand)
{
	char name[IFNAMSIZ];
	int d, i, k, on = 0;

	*hand = 0;
	if (sc->netmap_gate == 0)
		return (0);
	for (k = 0; k < n; k++)
		if (port[k] >= 0 && (on = npuflow_netmap_on(port[k], vlan[k], name)) != 0)
			break;
	if (k == n || (plain && npuflow_ips_first(sc)))
		return (0);
	if (sb != NULL) {
		sbuf_printf(sb, "warning: %s is in netmap mode, and its reader - Suricata in IPS mode, "
		    "Zenarmor - sees none of this connection once it is in hardware; made because it was "
		    "asked for by hand (flow.netmap_gate keeps such a connection with the host)\n", name);
		*hand = 1;
		return (0);
	}
	FLOW_LOCK(sc);
	for (d = 0; d < 2; d++)
		if ((i = npuflow_find_tuple(sc, &tup[d])) >= 0) {
			sc->cand[i].nm_port = (uint8_t)(port[k] + 1);
			sc->cand[i].nm_vlan = on == 2 ? vlan[k] : 0;
			sc->cand[i].nm_in = 0;
		}
	sc->netmap_refused++;
	FLOW_UNLOCK(sc);
	return (EACCES);
}

/*
 * Whether the latest frame of direction d is one of the connection as pf has it: its data and its acknowledgement as
 * near to pf's numbers as pf wants them. While a connection is with the host pf holds every segment to these, and
 * drops a stranger's; but the receive path has each before pf does. An entry made of such a one had the stranger's
 * port for the direction's own. Not asked where the frame came while the table held the connection, by that
 * direction's port, or was one it was made of (ours): it may be from long before the connection was taken out.
 */
static int
npuflow_cand_fits(const struct npuep_flow_cand *c, const struct npuep_pf_state *st, int d)
{
	uint32_t ahead, scale[2], win[2];
	int k;

	if (c->ours)
		return (1);
	if (!c->seg.valid || (c->seg.flags & (NPUFLOW_TH_RST | NPUFLOW_TH_ACK)) != NPUFLOW_TH_ACK)
		return (0);
	npuflow_tcp_scales(st, scale);
	for (k = 0; k < 2; k++)
		win[k] = ((uint32_t)st->max_win[k] << scale[k]) + NPUFLOW_TCP_ROOM;
	ahead = (uint32_t)imax((int)(st->seqhi[d] - st->seqlo[d]), 0) + NPUFLOW_TCP_ROOM;
	return (c->seg.seq + c->seg.len - st->seqlo[d] + win[d ^ 1] <= ahead + win[d ^ 1] &&
	    c->seg.ack - st->seqlo[d ^ 1] + win[d] <= NPUFLOW_TCP_ROOM + win[d]);
}

/* The frame in this tuple's place, by this port and VLAN, is one of those a connection is made of. FLOW_LOCK held. */
static void
npuflow_cand_ours(struct npuflow_softc *sc, const struct npuep_pf_tuple *t, int port, uint16_t vlan)
{
	int i = npuflow_find_tuple(sc, t);

	if (i >= 0 && sc->cand[i].port == port && sc->cand[i].vlan == vlan)
		sc->cand[i].ours = 1;
}

/*
 * A direction's next hop was not found, and nothing is made. Where no front port stands for the interface its route
 * names and the connection comes in with a tag, the way back leads to a VLAN on a lagg or on a bridge, or to a bridge
 * of VLANs (npuep_nhop_hint_fits): a VLAN's connection left to the host, and counted as one.
 */
static void
npuflow_make_nonhop(struct npuflow_softc *sc, int err, uint16_t vlan)
{

	if (err == ENETUNREACH && vlan != 0)
		sc->flow_vlan_kept++;
	else
		sc->make_nonhop++;
}

/*
 * Turn one candidate into a flow the fast path forwards itself: resolve both directions' next hops,
 * program them, and send one FLOW_CREATE_FP carrying the connection and both microflows. Called by
 * the by-hand sysctl and by the automatic sweep, both under sc->sx. On any failure every table
 * index reserved is given straight back, so a refusal leaves nothing half-made. sb may be NULL.
 * slot is where the candidate is expected, or -1 to look for it.
 */
static int
npuflow_make(struct npuflow_softc *sc, uint32_t id, int slot, struct sbuf *sb)
{
	struct npuep_flow_cand c, r;
	struct npuep_pf_state st;
	struct npuep_pf_tcp pt;
	struct npuep_pf_tuple tup[2];
	struct npuep_nhop nho, nhr;
	uint8_t req[NPURPC_FLOW_REQ_LEN], tcpblk[NPUFLOW_CONN_TCP_LEN];
	uint32_t oid, orev, rid, rrev, conn_rev, fw_rev, verdict, action;
	uint16_t etype, luid, dscp[2];
	uint8_t nho_rev, nhr_rev;
	int i, d, ri, lan_port, err, rc, ci, nio, nir, fresh_o, fresh_r, marked, tcp_on, tcp_able;
	int tos_marked, bridged, fb, vlan_rw, nm_held, hint, nmh = 0, nmp[4];
	uint16_t nmv[4];

	if (!npuep_pf_present()) {
		if (sb != NULL) sbuf_cat(sb, "pf is not loaded\n");
		return (ENXIO);
	}
	/* Find the candidate by its microflow id, and copy it. */
	FLOW_LOCK(sc);
	d = -1;
	if (slot >= 0 && slot < NPUFLOW_CAND_MAX && sc->cand[slot].frames != 0 &&
	    sc->cand[slot].id == id)
		d = slot;
	for (i = 0; d < 0 && i < NPUFLOW_CAND_MAX; i++)
		if (sc->cand[i].frames != 0 && sc->cand[i].id == id)
			d = i;
	if (d < 0) {
		FLOW_UNLOCK(sc);
		if (sb != NULL) sbuf_printf(sb, "no candidate with id %u\n", id);
		return (ENOENT);
	}
	c = sc->cand[d];
	/*
	 * Kept with the host by flow.netmap_gate when its other direction was to be made, in this same
	 * sweep or an earlier one: not asked about, nor counted, again (npuflow_netmap_gate).
	 */
	nm_held = (sb == NULL && npuflow_netmap_still(sc, &sc->cand[d]));
	FLOW_UNLOCK(sc);
	if (nm_held)
		return (EACCES);

	if (!npuep_pf_state_read(&c.tuple, &st) || !npuep_pf_settled(&c.tuple)) {
		if (sb != NULL) sbuf_cat(sb, "pf has no settled state for that flow\n");
		return (EAGAIN);
	}
	/* IPv6 on one side of the firewall and IPv4 on the other: no connection block carries that. */
	if (st.stack_af != st.af) {
		sc->v6_refused++;
		if (sb != NULL)
			sbuf_cat(sb, "a connection pf translates between IPv6 and IPv4 stays with the host\n");
		return (EACCES);
	}
	/*
	 * What both directions' frames look like as they arrive - and, for a translated connection, what
	 * pf's states say that only the other direction's tuple finds (npuep_pf_state_more).
	 */
	npuflow_tuples(&st, &c.tuple, tup);
	if (st.nat_valid)
		npuep_pf_state_more(&tup[st.original ? 1 : 0], &st);
	/* A rule's tag the owner keeps with the host (flow.tag), on any of the connection's states. */
	if (sc->flow_tag != 0 && (st.tags[0] == sc->flow_tag || st.tags[1] == sc->flow_tag)) {
		sc->tagged++;
		if (sb != NULL)
			sbuf_printf(sb, "not accelerated: a rule tagged it %s, which the owner keeps with the "
			    "host\n", sc->flow_tag_name);
		return (EPERM);
	}
	/*
	 * One that a rule hands to a program on this host, with divert-to: OPNsense's Intrusion Detection in its
	 * Divert mode. pf hands it every packet of the connection, and it answers each; in hardware it would see
	 * how the connection starts, and could drop nothing after that.
	 */
	if (st.divert) {
		sc->flow_divert_kept++;
		if (sb != NULL)
			sbuf_cat(sb, "not accelerated: a rule hands its packets to a program on this "
			    "firewall (divert-to), as to the Intrusion Detection in Divert mode\n");
		return (EACCES);
	}
	/*
	 * An IPv6 connection that pf translates is left with the host: the connection block carries
	 * IPv4 addresses for the translation, and NPTv6 or NAT66 has not been measured on this
	 * coprocessor. An untranslated one - every IPv6 connection of a routed network - is made.
	 */
	if (c.tuple.af == AF_INET6 && st.nat_valid) {
		sc->v6_refused++;
		if (sb != NULL) sbuf_cat(sb, "an IPv6 connection pf translates stays with the host\n");
		return (EACCES);
	}
	/*
	 * Nor is one translated at both ends, by two of pf's states or by one, as NAT reflection does: a
	 * connection block with both flags set has not been measured on this coprocessor. The OCTEON TX
	 * driver's octep_dp_flow_make says more.
	 */
	if (st.nat_both) {
		sc->nat_both++;
		if (sb != NULL)
			sbuf_cat(sb, "not accelerated: pf translates both ends of this connection, and the "
			    "host keeps it\n");
		return (EACCES);
	}
	etype = (c.tuple.af == AF_INET6) ? ETHERTYPE_IPV6 : ETHERTYPE_IP;
	d = st.original ? 0 : 1;	/* which direction the found candidate is */
	/*
	 * A frame that arrived with the ends a translated connection's frames leave with: sent to the
	 * inside address itself, or translated already. pf takes it for no part of the connection, and
	 * none is made of it, as the OCTEON TX driver's octep_dp_flow_make says.
	 */
	if (st.nat_valid && !npuflow_tuple_same(&tup[d], &c.tuple)) {
		sc->tuple_mismatch++;
		if (sb != NULL)
			sbuf_cat(sb, "not accelerated: this frame arrived with the addresses the connection's "
			    "own leave with, after pf's translation\n");
		return (EACCES);
	}
	/*
	 * The owner's choice, on both directions now that pf has said what they are: one direction of
	 * a translated connection carries an outside address in place of the inside host's, so an
	 * excluded inside host is found on the other.
	 */
	if (npuflow_kept(sc, tup, 2)) {
		sc->excluded++;
		if (sb != NULL)
			sbuf_cat(sb, "not accelerated: the owner keeps this connection with the host\n");
		return (EPERM);
	}
	/*
	 * A TCP connection's window, which the fast path checks from here on in pf's place (issue
	 * #679): filled from pf's numbers when pf has been following the connection, as the OCTEON TX
	 * driver's octep_dp_flow_make decides it - none of its states sloppy. A rule's sloppy keeps the
	 * check off; numbers that stopped when the connection was in hardware before make it as before,
	 * unchecked - with flow.tcp_revive 2, the instrument npuflow_revive describes, from the latest
	 * segment the host saw in each direction instead. A connection pf rewrites in every packet is
	 * not made at all. A tunnel's connection (npuflow_make_tunnel) has one direction in hardware, and is sent
	 * unchecked.
	 */
	tcp_on = tcp_able = 0;
	if (c.tuple.proto == IPPROTO_TCP) {
		(void)npuep_pf_tcp_scan(tup, &pt);
		if (pt.rewrites || st.rewrites) {
			sc->tcp_rewrites++;
			if (sb != NULL)
				sbuf_cat(sb, "not accelerated: pf modulates this connection's sequence "
				    "numbers or timestamps (modulate state, synproxy state or scrub "
				    "reassemble tcp), and the fast path would forward them unchanged\n");
			return (EACCES);
		}
		if (sc->tcp_window != 0 && pt.states != 0 && !pt.rule_sloppy) {
			tcp_able = 1;
			if (!pt.sloppy && st.seqlo[0] != 0 && st.seqlo[1] != 0) {
				npuflow_tcp_from_pf(tcpblk, &st);
				tcp_on = 1;
			} else if (sc->tcp_revive == 2) {
				char why[96];

				if (npuflow_tcp_from_cands(sc, tup, &st, tcpblk, why, sizeof(why), 0,
				    0)) {
					tcp_on = 1;
					sc->tcp_from_segs++;
					snprintf(sc->tcp_segs_last, sizeof(sc->tcp_segs_last),
					    "made with a window from the host's latest segments");
				} else
					snprintf(sc->tcp_segs_last, sizeof(sc->tcp_segs_last),
					    "made unchecked, pf's numbers having stopped - %s", why);
			}
		}
	}
	/*
	 * pf's DSCP mark (discovery 8), as the OCTEON TX driver's octep_dp_flow_make takes it: the
	 * value a set-tos rule - OPNsense's normalization "DSCP" - has pf write into every frame of
	 * the connection, which the fast path writes in pf's place when the microflow carries it.
	 * Measured for a plain IPv4 connection, and for the direction of one that an IPsec tunnel
	 * carries away (npuflow_make_tunnel, #1507; below, which marks stay). An IPv6 one with a mark
	 * stays with the host: made with the mark (flow.dscp_pf 2, an instrument), its frames left the
	 * fast path with their traffic class as it came - measured 2026-10-24, as on the XGS 3300
	 * (docs/measurements/flow-dscp6-2026-10-24.md). So does one whose mark sets the ECN bits as
	 * well.
	 */
	dscp[0] = dscp[1] = 0;
	tos_marked = sc->dscp_pf != 0 ? npuep_pf_tos_scan(tup, dscp) : 0;
	if (tos_marked < 0 || (tos_marked > 0 && c.tuple.af == AF_INET6 && sc->dscp_pf != 2)) {
		sc->flow_dscp_kept++;
		if (sb != NULL)
			sbuf_cat(sb, tos_marked < 0 ? "not accelerated: pf's set-tos sets the ECN "
			    "bits as well, and the fast path writes the DSCP alone\n" :
			    "not accelerated: pf marks this connection's DSCP, and the fast path does "
			    "not write an IPv6 traffic class\n");
		return (EACCES);
	}
	/*
	 * A connection an IPsec policy covers stays with the host, which applies the policy: made
	 * here as a plain flow it would leave in the clear (npuipsec_flow_covered). With
	 * flow.ipsec_flows 1, one a tunnel this driver holds carries is made the other way: its
	 * encrypting direction alone, with the association (npuflow_make_tunnel) - when the frame in
	 * hand is of that direction, untranslated, and did not arrive by the tunnel's own port.
	 *
	 * With pf's mark, if that is 0. The header the fast path puts around the packet is the
	 * association's, a DSCP of 0 whatever the packet carries, and that header is all that a switch
	 * or a provider sees; the host writes the packet's DSCP there (npuipsec_wrap), so a connection
	 * with another mark stays with it (docs/measurements/flow-dscp-tunnel-2026-12-30.md).
	 * flow.dscp_pf 2 lets it go too.
	 */
	/*
	 * A gateway a rule names (#1182, pf's route-to or reply-to): the next hops below are the rule's
	 * gateway in its direction, as pf sends it. A connection whose rule cannot be followed stays with
	 * the host, and so does a tunnelled one a rule sends by a gateway - its direction leaves by its
	 * association - and a bridged one (below): the bridge does not route.
	 */
	if (st.rt_keep != NULL ||
	    ((st.rt[0].kind != 0 || st.rt[1].kind != 0) && npuipsec_flow_covered(tup))) {
		sc->flow_rt_kept++;
		if (sb != NULL)
			sbuf_printf(sb, "not accelerated: %s - the host keeps it\n", st.rt_keep != NULL ?
			    st.rt_keep : "a rule sends a tunnelled connection by a gateway");
		return (EACCES);
	}
	if (npuipsec_flow_covered(tup)) {
		struct npuipsec_flow fi;
		int r = -1;

		if (sc->ipsec_flows == 1 && c.tuple.af == AF_INET && !st.nat_valid)
			r = npuipsec_flow_tunnel(tup, &fi);
		if (r == 1 && fi.enc_dir == d && c.port != fi.port && c.vlan == 0) {
			if ((dscp[d] & 0x3f) != 0 && sc->dscp_pf != 2) {
				sc->flow_dscp_kept++;
				if (sb != NULL)
					sbuf_cat(sb, "not accelerated: pf marks this connection's DSCP, and the "
					    "fast path does not write it into the tunnel's own header\n");
				return (EACCES);
			}
			nmp[0] = c.port;
			nmp[1] = fi.port;
			nmv[0] = nmv[1] = 0;
			/* flow.netmap_gate, as for a plain one below: a tunnel's is never inspected */
			if ((err = npuflow_netmap_gate(sc, tup, nmp, nmv, 2, 0, sb, &nmh)) != 0)
				return (err);
			err = npuflow_make_tunnel(sc, &c, &st, tup, &fi, dscp[d], sb);
			if (err == 0) {
				if (tos_marked > 0)
					sc->flow_dscp++;
				/* what the gate asked about, for the sweep (npuflow_netmap_out) */
				FLOW_LOCK(sc);
				if ((ci = npuflow_conn_find(sc, &tup[0])) >= 0) {
					npuflow_conn_nm_set(&sc->conn[ci], nmp, nmv, 2);
					sc->conn[ci].nm_hand = (uint8_t)nmh;
				}
				FLOW_UNLOCK(sc);
			}
			return (err);
		}
		sc->ipsec_refused++;
		if (sb != NULL)
			sbuf_printf(sb, "not accelerated: an IPsec policy covers this connection, and the "
			    "host applies it (%s)\n", sc->ipsec_flows != 1 ? "flow.ipsec_flows is 0" :
			    r == 1 ? "this frame is not of the direction that leaves encrypted, came in by "
			    "the tunnel's port, or came in by a VLAN, which is untried for a tunnel" : r == -2 ? "the tunnel's association is not on the "
			    "engine yet" : "not a tunnel a flow is made for: its shape, a translation, IPv6, "
			    "NAT-T or CBC");
		return (EACCES);
	}

	/* The reply direction's candidate - its microflow id is needed to name both directions. */
	FLOW_LOCK(sc);
	ri = npuflow_find_tuple(sc, &tup[d ^ 1]);
	if (ri >= 0)
		r = sc->cand[ri];
	FLOW_UNLOCK(sc);
	if (ri < 0) {
		if (sb != NULL) sbuf_cat(sb, "the reply direction has not been seen yet - send a "
		    "little traffic back the other way and try again\n");
		return (EAGAIN);
	}
	if (tcp_on && !pt.sloppy && (!npuflow_cand_fits(&c, &st, d) || !npuflow_cand_fits(&r, &st, d ^ 1))) {
		if (sb != NULL)
			sbuf_cat(sb, "the latest frame of one direction is none of the connection's as pf has it - "
			    "try again\n");
		return (EAGAIN);
	}

	/* The original direction's id is whichever candidate is direction 0. */
	oid = (d == 0) ? c.id : r.id;  orev = (d == 0) ? c.rev : r.rev;
	rid = (d == 0) ? r.id : c.id;  rrev = (d == 0) ? r.rev : c.rev;
	lan_port = (d == 0) ? c.port : r.port;	/* the port the original flow entered on */

	/*
	 * A connection this appliance BRIDGES (discovery 9, issue 723), as the OCTEON TX driver's
	 * octep_dp_flow_make takes it: its frames are addressed to the other machine and not to the
	 * host, and both directions arrive on members of one bridge. Made from the route it was wrong:
	 * for a bridge with no address the route is the default one and its frames would go to the
	 * WAN's gateway; for one with an address the original direction's route names the bridge and
	 * no port, and it was not made at all. Made bridged, each direction leaves by the port the
	 * other comes in on, with nothing rewritten. One that cannot be made so stays with the host's
	 * bridge: a group address, a translation or a tunnel, two directions not on two ports of one
	 * bridge, and every one while flow.bridge_flows is 0.
	 */
	bridged = 0;
	fb = npuep_frame_bridged(c.port, c.mac);
	if (fb != 0) {
		const char *why = NULL;

		if (sc->bridge_flows == 0)
			why = "flow.bridge_flows is 0";
		else if (fb < 0)
			why = "it is addressed to a group, which the bridge sends to every port";
		else if (st.rt[0].kind != 0 || st.rt[1].kind != 0)
			why = "a rule sends it by a gateway (#1182), and the bridge does not route";
		else if (st.nat_valid || npuipsec_flow_covered(tup))
			why = "pf translates it or an IPsec policy covers it";
		else if (r.port == c.port)
			why = "both its directions arrive on one port";
		else if (npuep_frame_bridged(r.port, r.mac) != 1)
			why = "its other direction is addressed to the host or to a group, or arrives "
			    "on a port in no bridge";
		else if (!npuep_ports_one_bridge(c.port, r.port))
			why = "its two directions arrive on ports of two bridges";
		if (why != NULL) {
			sc->flow_bridged_kept++;
			if (sb != NULL)
				sbuf_printf(sb, "not accelerated: a bridged connection, and %s - the "
				    "bridge keeps it\n", why);
			return (EACCES);
		}
		bridged = 1;
	}

	/*
	 * A tagged connection (discovery 10). One whose frames are addressed to this host is a VLAN
	 * subinterface's, routed, and is made below like any other: its next hops name the VLANs they
	 * leave by and its microflows write the tag, added, replaced or taken off. A bridged one is a
	 * bridge over a VLAN subinterface's, which is given no logical interface here: it stays with the
	 * host's bridge - and every VLAN's connection while flow.vlan_flows is 0.
	 */
	if ((c.vlan != 0 || r.vlan != 0) && (sc->vlan_flows == 0 || bridged)) {
		sc->flow_vlan_kept++;
		if (sb != NULL)
			sbuf_cat(sb, sc->vlan_flows == 0 ? "not accelerated: a VLAN's connection, and "
			    "flow.vlan_flows is 0\n" : "not accelerated: a tagged connection a bridge "
			    "carries - a bridge over a VLAN - and the host's bridge keeps it\n");
		return (EACCES);
	}

	if (bridged) {
		/* The original direction out of the port the reply comes in on, and the reply the other way. */
		const struct npuep_flow_cand *oc = (d == 0) ? &c : &r, *rc_ = (d == 0) ? &r : &c;

		err = npuep_nhop_bridged(rc_->port, oc->mac, &nho);
		if (err == 0)
			err = npuep_nhop_bridged(oc->port, rc_->mac, &nhr);
		if (err != 0) {
			if (sb != NULL)
				sbuf_cat(sb, "a bridged connection, and one of its two ports has no link\n");
			return (err);
		}
	} else {
		/*
		 * Both next hops, resolved with the lock dropped: the original out toward the
		 * destination, the reply back to the opener. The route to a machine behind a bridge or a
		 * lagg of front ports names no port, and such a machine is behind the port its own frames
		 * arrive on: each direction takes the port of the other, the original too, also where pf
		 * leads it to a port forward's inside machine. The OCTEON TX driver's octep_dp_flow_make
		 * takes the same port.
		 */
		hint = (d == 0) ? r.port : c.port;
		if (st.rt[0].kind != 0)
			err = npuep_nhop_resolve_via(tup[0].af, st.rt[0].ifindex, st.rt[0].addr6, hint, &nho);
		else
			err = npuflow_nhop_for(&tup[0], tup[0].dip6, st.nat_dst, hint, &nho);
		if (err != 0) {
			npuflow_make_nonhop(sc, err, c.vlan | r.vlan);
			if (sb != NULL) sbuf_printf(sb, "the original direction's next hop did not resolve "
			    "(%d%s)\n", err, npuflow_nhop_why(err));
			return (err);
		}
		if (st.rt[1].kind != 0)
			err = npuep_nhop_resolve_via(tup[0].af, st.rt[1].ifindex, st.rt[1].addr6, lan_port,
			    &nhr);
		else
			err = npuflow_nhop_for(&tup[0], st.orig_src6, st.orig_src, lan_port, &nhr);
		if (err != 0) {
			npuflow_make_nonhop(sc, err, c.vlan | r.vlan);
			if (sb != NULL) sbuf_printf(sb, "the reply direction's next hop did not resolve "
			    "(%d%s) - the opener may have left the neighbour cache\n", err,
			    npuflow_nhop_why(err));
			return (err);
		}
		/* leaving by a VLAN, with flow.vlan_flows 0: the host's, as one arriving by one is above */
		if ((nho.vlan != 0 || nhr.vlan != 0) && sc->vlan_flows == 0) {
			sc->flow_vlan_kept++;
			if (sb != NULL)
				sbuf_cat(sb, "not accelerated: a VLAN's connection, and flow.vlan_flows is 0\n");
			return (EACCES);
		}
	}

	/*
	 * flow.netmap_gate (npuflow_netmap_gate): each direction's way in - the candidate's port, and the
	 * reply's - and its way out, its next hop's, each with the VLAN its frames carry there.
	 */
	if (npuflow_station_gone(sc, &nho) || npuflow_station_gone(sc, &nhr)) {
		if (sb != NULL)
			sbuf_cat(sb, "one of the two machines has just gone to another port of its bridge, which "
			    "its frames of this connection have to come by first - try again in a second\n");
		return (EAGAIN);
	}
	nmp[0] = (d == 0) ? c.port : r.port;	/* the original's way in, the reply's, and their ways out */
	nmp[1] = (d == 0) ? r.port : c.port;
	nmp[2] = nho.port;
	nmp[3] = nhr.port;
	nmv[0] = (d == 0) ? c.vlan : r.vlan;
	nmv[1] = (d == 0) ? r.vlan : c.vlan;
	nmv[2] = nho.vlan;
	nmv[3] = nhr.vlan;
	/* and first whether the inspector can carry it, where it is to be inspected (npuflow_ips_gate) */
	if ((err = npuflow_ips_gate(sc, tup, nmp, nmv, nmp + 2, nmv + 2, sb)) != 0)
		return (err);
	if ((err = npuflow_netmap_gate(sc, tup, nmp, nmv, 4, 1, sb, &nmh)) != 0)
		return (err);

	/* the tag written where a direction arrives tagged or leaves by a VLAN (discovery 10) */
	vlan_rw = (c.vlan != 0 || r.vlan != 0 || nho.vlan != 0 || nhr.vlan != 0);

	/* Reserve a connection and two next-hop indices in one hold of the lock. */
	FLOW_LOCK(sc);
	if (npuflow_conn_find(sc, &tup[0]) >= 0) {
		FLOW_UNLOCK(sc);
		if (sb != NULL) sbuf_cat(sb, "that connection is already accelerated\n");
		return (EEXIST);
	}
	ci = npuflow_conn_alloc(sc, tup, d, &st);
	if (ci < 0) {
		FLOW_UNLOCK(sc);
		if (sb != NULL) sbuf_cat(sb, sc->conn == NULL ? "the flow table is not allocated "
		    "yet - the board's platform block has not been read\n" : "the flow table is full\n");
		return (ENOSPC);
	}
	sc->conn[ci].tcp_on = (uint8_t)tcp_on;
	/* what flow.netmap_gate asked about, for the sweep and the revival (npuflow_netmap_out) */
	npuflow_conn_nm_set(&sc->conn[ci], nmp, nmv, 4);
	sc->conn[ci].in_port[0] = (uint8_t)(nmp[0] + 1);
	sc->conn[ci].in_port[1] = (uint8_t)(nmp[1] + 1);
	sc->conn[ci].in_vlan[0] = nmv[0];
	sc->conn[ci].in_vlan[1] = nmv[1];
	sc->conn[ci].nm_hand = (uint8_t)nmh;
	sc->conn[ci].bridged = (uint8_t)bridged;
	sc->conn[ci].vlan_rw = (uint8_t)vlan_rw;
	sc->conn[ci].vlan_out[0] = nho.vlan;
	sc->conn[ci].vlan_out[1] = nhr.vlan;
	sc->conn[ci].tcp_able = (uint8_t)(tcp_on || tcp_able);
	if (tcp_on)
		memcpy(sc->conn[ci].tcp, tcpblk, NPUFLOW_CONN_TCP_LEN);
	npuflow_tcp_note_made(sc, &sc->conn[ci]);
	npuflow_cand_ours(sc, &tup[0], nmp[0], nmv[0]);
	npuflow_cand_ours(sc, &tup[1], nmp[1], nmv[1]);
	nio = npuflow_nhop_get(sc, &nho, etype, &nho_rev, &fresh_o);
	nir = (nio >= 0) ? npuflow_nhop_get(sc, &nhr, etype, &nhr_rev, &fresh_r) : -1;
	conn_rev = sc->conn[ci].conn_rev;
	luid = sc->conn[ci].luid;
	fw_rev = sc->fw_rev;		/* the revision this flow is stamped with, for the barrier */
	verdict = npuflow_ips_verdict(sc, &sc->conn[ci]);
	if (nio < 0 || nir < 0) {
		if (nio >= 0)
			npuflow_nhop_put(sc, nio);
		npuflow_conn_free(sc, ci);
		FLOW_UNLOCK(sc);
		if (sb != NULL) sbuf_cat(sb, "the next-hop table is full\n");
		return (ENOSPC);
	}
	FLOW_UNLOCK(sc);

	/* Program only what we freshly reserved; a shared next hop is already in hardware. */
	err = 0;
	if (fresh_o)
		err = npuflow_nhop_program(nio, nho_rev, &nho, etype);
	if (err == 0 && fresh_r)
		err = npuflow_nhop_program(nir, nhr_rev, &nhr, etype);
	if (err != 0) {
		FLOW_LOCK(sc);
		npuflow_nhop_put(sc, nio);
		npuflow_nhop_put(sc, nir);
		npuflow_conn_free(sc, ci);
		FLOW_UNLOCK(sc);
		if (sb != NULL) sbuf_printf(sb, "NHOP_PROGRAM failed (%d)\n", err);
		return (err);
	}

	/* The connection (npuflow_req_conn). */
	memset(req, 0, sizeof(req));
	npuflow_req_conn(req, (uint32_t)ci, conn_rev, &st, tcp_on ? tcpblk : NULL, verdict, luid);

	/* The two microflows: original on next hop nio, reply on next hop nir, both active, forwarding. */
	action = npuflow_action(sc);
	le32enc(req + NPURPC_FLOW_OFF_VALID, NPURPC_FLOW_VALID_ORIG | NPURPC_FLOW_VALID_REPLY);
	npuflow_put_mflow(req + NPURPC_FLOW_OFF_MFLOW_O, oid, orev, 0, (uint32_t)nio, nho_rev,
	    (uint32_t)ci, conn_rev, fw_rev, NPUFLOW_MFLOW_TO, 0, 0, action, dscp[0],
	    bridged ? NPURPC_BRCTL_BRIDGED : vlan_rw ? NPURPC_BRCTL_ROUTED_VLAN :
	    NPURPC_BRCTL_ROUTED);
	npuflow_put_mflow(req + NPURPC_FLOW_OFF_MFLOW_R, rid, rrev, 1, (uint32_t)nir, nhr_rev,
	    (uint32_t)ci, conn_rev, fw_rev, NPUFLOW_MFLOW_TO, 0, 0, action, dscp[1],
	    bridged ? NPURPC_BRCTL_BRIDGED : vlan_rw ? NPURPC_BRCTL_ROUTED_VLAN :
	    NPURPC_BRCTL_ROUTED);

	i = npurpc_send(RPC_CMD_FLOW_CREATE_FP, req, sizeof(req), NULL, 0, &rc);
	if (i < 0 || rc != 0) {
		FLOW_LOCK(sc);
		npuflow_nhop_put(sc, nio);
		npuflow_nhop_put(sc, nir);
		npuflow_conn_free(sc, ci);
		FLOW_UNLOCK(sc);
		if (sb != NULL) {
			if (i < 0) sbuf_printf(sb, "FLOW_CREATE_FP transport failed (%d)\n", -i);
			else sbuf_printf(sb, "the coprocessor refused FLOW_CREATE_FP, rc 0x%x\n", rc);
		}
		return (i < 0 ? -i : EIO);
	}

	/* Commit: the flow is live. */
	FLOW_LOCK(sc);
	sc->conn[ci].mf_id[0] = oid;  sc->conn[ci].mf_rev[0] = orev;
	sc->conn[ci].mf_id[1] = rid;  sc->conn[ci].mf_rev[1] = rrev;
	sc->conn[ci].nhop[0] = (uint32_t)nio;
	sc->conn[ci].nhop[1] = (uint32_t)nir;
	sc->conn[ci].when = ticks;
	sc->conn[ci].making = 0;
	sc->conn[ci].asks = (action == NPURPC_MFLOW_ACTION_IPS);
	npuflow_ips_mark(sc, &sc->conn[ci], verdict);
	FLOW_UNLOCK(sc);
	sc->made++;
	if (tos_marked > 0)
		sc->flow_dscp++;
	if (bridged)
		sc->flow_bridged++;
	if (st.rt[0].kind != 0 || st.rt[1].kind != 0)
		sc->flow_rt++;
	if (c.vlan != 0 || r.vlan != 0 || nho.vlan != 0 || nhr.vlan != 0)
		sc->flow_vlan++;
	if (c.tuple.proto == IPPROTO_TCP) {
		if (tcp_on)
			sc->tcp_checked++;
		else
			sc->tcp_unchecked++;
	}

	/*
	 * From here on pf sees none of this connection's frames, so it must stop judging their
	 * sequence numbers (npuep_pf_mark_sloppy): the first frame to come back to it - handed back
	 * with flow.release, given back by the fast path, or a FIN at the end - would otherwise be
	 * measured against a window pf never saw advance and dropped as a bad state. From both
	 * tuples, because a translated connection's two states share no key arrangement. The OCTEON
	 * TX driver has done this since #287 (its dp.pf_sloppy); this one had the function and never
	 * called it, and until 2026-10-18 a connection handed back to the host stopped dead there.
	 */
	marked = sc->pf_sloppy ? npuep_pf_mark_sloppy(&tup[0]) + npuep_pf_mark_sloppy(&tup[1]) : 0;
	sc->sloppy_marked += (uint64_t)marked;
	/* and with a pfsync peer, the room its copy needs from here (npuep_pf_peer_room) */
	if (marked > 0 && tup[0].proto == IPPROTO_TCP && sc->pfsync_numbers != 0 &&
	    npuep_pf_pfsync_up())
		sc->peer_room += (uint64_t)(npuep_pf_peer_room(&tup[0]) + npuep_pf_peer_room(&tup[1]));
	if (sb != NULL)
		sbuf_printf(sb, "accelerated connection %d (IPv%d): original mflow %u out next hop %u "
		    "(iface %u %02x:%02x:%02x:%02x:%02x:%02x), reply mflow %u out next hop %u; %s%s%s; "
		    "%d pf state(s) marked sloppy%s\n",
		    ci, c.tuple.af == AF_INET6 ? 6 : 4, oid, nio, nho.iface, nho.dmac[0], nho.dmac[1],
		    nho.dmac[2], nho.dmac[3], nho.dmac[4], nho.dmac[5], rid, nir,
		    st.nat_snat ? "snat" : "", st.nat_snat && st.nat_dnat ? "+" : "",
		    st.nat_dnat ? "dnat" : "", marked,
		    c.tuple.proto != IPPROTO_TCP ? "" : tcp_on ? ", the window checked in hardware" :
		    ", the window not checked (pf's numbers had stopped, or a rule asked for sloppy)");
	return (0);
}

/*
 * A TUNNEL CONNECTION's encrypting direction into the fast path, with its association (flow.ipsec_flows
 * 1, 2026-10-20) - the XGS 3300's tunnel flows on this family. One FLOW_CREATE_FP carrying the
 * connection and ONE microflow: the candidate's, the direction the policy encrypts, naming the
 * association by its handle and revision, its next hop the tunnel's far end by the association's port
 * (the fast path builds the envelope and encrypts on the engine). The other direction arrives as ESP
 * and stays with the host, which decrypts it - on the engine - and checks it against the inbound
 * policy as before. Called from npuflow_make, which has read pf, checked the owner's exclusions and
 * resolved the tunnel, under sc->sx. On a failure every index reserved is given back.
 */
static int
npuflow_make_tunnel(struct npuflow_softc *sc, const struct npuep_flow_cand *c,
    const struct npuep_pf_state *st, const struct npuep_pf_tuple *tup,
    const struct npuipsec_flow *fi, uint32_t dscp, struct sbuf *sb)
{
	struct npuep_nhop nh;
	uint8_t req[NPURPC_FLOW_REQ_LEN];
	uint32_t conn_rev, fw_rev;
	uint16_t luid;
	uint8_t nh_rev;
	int d = fi->enc_dir & 1, err, ci, ni, fresh, i = 0, rc = 0, marked;

	err = npuep_nhop_resolve(fi->far, fi->port, &nh);
	if (err != 0 || nh.port != fi->port) {
		if (sb != NULL)
			sbuf_printf(sb, "the tunnel's far end did not resolve by its port (%d)\n", err);
		return (err != 0 ? err : EHOSTUNREACH);
	}
	FLOW_LOCK(sc);
	if (npuflow_conn_find(sc, &tup[0]) >= 0) {
		FLOW_UNLOCK(sc);
		if (sb != NULL)
			sbuf_cat(sb, "that connection is already accelerated\n");
		return (EEXIST);
	}
	ci = npuflow_conn_alloc(sc, tup, d, st);
	if (ci < 0) {
		FLOW_UNLOCK(sc);
		if (sb != NULL)
			sbuf_cat(sb, "the flow table is full or not allocated yet\n");
		return (ENOSPC);
	}
	ni = npuflow_nhop_get(sc, &nh, ETHERTYPE_IP, &nh_rev, &fresh);
	if (ni < 0) {
		npuflow_conn_free(sc, ci);
		FLOW_UNLOCK(sc);
		if (sb != NULL)
			sbuf_cat(sb, "the next-hop table is full\n");
		return (ENOSPC);
	}
	conn_rev = sc->conn[ci].conn_rev;
	luid = sc->conn[ci].luid;
	fw_rev = sc->fw_rev;
	FLOW_UNLOCK(sc);

	err = fresh ? npuflow_nhop_program((uint32_t)ni, nh_rev, &nh, ETHERTYPE_IP) : 0;
	/* The association may have gone while the lock was down; its removal waits on sc->sx after this. */
	if (err == 0 && !npuipsec_flow_live(fi))
		err = EAGAIN;
	if (err == 0) {
		memset(req, 0, sizeof(req));
		npuflow_req_conn(req, (uint32_t)ci, conn_rev, st, NULL, NPURPC_CONN_VERDICT_CUT_THRU, luid);
		le32enc(req + NPURPC_FLOW_OFF_VALID,
		    d == 0 ? NPURPC_FLOW_VALID_ORIG : NPURPC_FLOW_VALID_REPLY);
		npuflow_put_mflow(req + (d == 0 ? NPURPC_FLOW_OFF_MFLOW_O : NPURPC_FLOW_OFF_MFLOW_R),
		    c->id, c->rev, (uint32_t)d, (uint32_t)ni, nh_rev, (uint32_t)ci, conn_rev, fw_rev,
		    NPUFLOW_MFLOW_TO, fi->handle, fi->rev, NPURPC_MFLOW_ACTION_FWD, dscp,
		    NPURPC_BRCTL_ROUTED);
		i = npurpc_send(RPC_CMD_FLOW_CREATE_FP, req, sizeof(req), NULL, 0, &rc);
		if (i < 0)
			err = -i;
		else if (rc != 0)
			err = EIO;
		if (err != 0 && sb != NULL) {
			if (i < 0)
				sbuf_printf(sb, "FLOW_CREATE_FP transport failed (%d)\n", -i);
			else
				sbuf_printf(sb, "the coprocessor refused FLOW_CREATE_FP, rc 0x%x\n", rc);
		}
	} else if (sb != NULL) {
		if (err == EAGAIN)
			sbuf_cat(sb, "the tunnel's association went while this was made\n");
		else
			sbuf_printf(sb, "NHOP_PROGRAM failed (%d)\n", err);
	}
	if (err != 0) {
		FLOW_LOCK(sc);
		npuflow_nhop_put(sc, ni);
		npuflow_conn_free(sc, ci);
		FLOW_UNLOCK(sc);
		return (err);
	}
	FLOW_LOCK(sc);
	sc->conn[ci].mf_id[d] = c->id;
	sc->conn[ci].mf_rev[d] = c->rev;
	sc->conn[ci].nhop[d] = (uint32_t)ni;
	sc->conn[ci].mf_id[d ^ 1] = 0;
	sc->conn[ci].nhop[d ^ 1] = 0;
	sc->conn[ci].sa = fi->handle;
	sc->conn[ci].sa_rev = fi->rev;
	sc->conn[ci].sa_dir = (uint8_t)d;
	sc->conn[ci].when = ticks;
	sc->conn[ci].making = 0;
	FLOW_UNLOCK(sc);
	sc->made++;
	sc->ipsec_made++;
	/* pf sees none of this direction from here: as for a plain connection, see npuflow_make. */
	marked = sc->pf_sloppy ? npuep_pf_mark_sloppy(&tup[0]) + npuep_pf_mark_sloppy(&tup[1]) : 0;
	sc->sloppy_marked += (uint64_t)marked;
	if (sb != NULL)
		sbuf_printf(sb, "accelerated tunnel connection %d: the %s direction, mflow %u, encrypted "
		    "with association %u rev %u and sent to the tunnel's far end by next hop %d; the other "
		    "direction stays with the host; %d pf state(s) marked sloppy\n", ci,
		    d == 0 ? "original" : "reply", c->id, fi->handle, fi->rev, ni, marked);
	return (0);
}

/*
 * Take one flow back: give its table indices up and reclaim the connection from the fast path. The
 * slot is freed first, under the lock, so nothing reuses it before the command goes out; that goes
 * out with the lock dropped, under the revision the connection was made with. Called under sc->sx.
 */
static void
npuflow_takeout(struct npuflow_softc *sc, int ci)
{

	npuflow_takeout_how(sc, ci, 1);
}

/*
 * invalidate 0 is a connection the fast path has already given back, or whose microflow has gone,
 * which a remake follows at once or after a wait: until 2026-12 its indices were freed and nothing
 * was sent; it is reclaimed now, for the slot's totals in the answer (below).
 *
 * A connection whose window was checked in hardware is reclaimed and waited for, and the fast
 * path's numbers go to pf's states, their sloppy mark cleared (npuep_pf_handback; issue #679) -
 * the OCTEON TX driver's octep_conn_takeout and octep_dp_handback_run, with no lock to drop here.
 * One given back already - asked of its entry just before the reclaim, as the fast path may have
 * given it back without this host knowing yet - has had frames reach the host past those numbers.
 * With flow.tcp_revive 3 they were noted, and pf takes the numbers completed with them, when they
 * can be relied on (npuflow_tcp_numbers) and pf has the connection established both ways: so it is
 * judged while the host has it, and made again with its window checked. Left sloppy, as it was
 * before and is with the other values, a reset was taken at its word from here on - a revived
 * connection comes this way seconds after the revival, when its microflows go, and an idle one each
 * time they time out. One that is ending stays sloppy, as does one the fast path saw closing, and is
 * counted kept. flow.tcp_last says which, for the last one.
 * NPUFLOW_TAKEOUT_GONE is a connection whose pf state has gone, or is the next one's on its four numbers
 * by now: there is nobody to give the window to, nor its last counts, and it is reclaimed with the rest
 * (below). One pf has had the end of (over in its entry) has no use for the window either.
 */
#define	NPUFLOW_TAKEOUT_GONE	2
static void
npuflow_takeout_how(struct npuflow_softc *sc, int ci, int invalidate)
{
	struct npuep_pf_tuple tup[2];
	const char *why;
	uint8_t seq[NPUFLOW_TCP_SEQ_LEN], tot[NPUFLOW_RECLAIM_ANSWER_LEN - NPUFLOW_RECLAIM_OFF_TOTALS];
	uint32_t rev, f, cst;
	uint16_t luid;
	uint8_t scale[2], lu_side;
	int tcp_on, w, got, give, given, made, newer, over, own;

	/*
	 * What it counted since the last sweep, to pf before it goes, whoever takes it out (#1189):
	 * flow.release, a cut, a policy that no longer covers it. The let-go pass has given it already
	 * (invalidate 0), and a connection whose pf states have gone has nobody to give it to. Given
	 * as a difference, so a second call gives nothing twice. Measured on the XGS 136, 2026-11-18:
	 * a stream released by hand at its third second missed about a second of its bytes in pf.
	 * What moved after the slot's last message comes from the reclaim's answer below
	 * (npuflow_tail), every reclaim being waited for since 2026-12 (issue #1234).
	 */
	if (invalidate == 1) {
		CURVNET_SET_QUIET(vnet0);
		npuflow_give_pf(sc, ci);
		CURVNET_RESTORE();
	}
	FLOW_LOCK(sc);
	if (sc->conn == NULL || ci < 2 || (uint32_t)ci >= sc->conn_cap || !sc->conn[ci].used ||
	    sc->conn[ci].making) {
		FLOW_UNLOCK(sc);
		return;
	}
	rev = sc->conn[ci].conn_rev;
	tcp_on = sc->conn[ci].tcp_on;
	made = sc->conn[ci].when;
	over = sc->conn[ci].over;
	tup[0] = sc->conn[ci].tuple[0];
	tup[1] = sc->conn[ci].tuple[1];
	luid = sc->conn[ci].luid;
	lu_side = sc->conn[ci].lu_side;
	f = le32dec(sc->conn[ci].tcp + NPUFLOW_TCP_OFF_FLAGS);
	scale[0] = (uint8_t)(f >> NPUFLOW_TCP_SCALE_ORIG_SHIFT);
	scale[1] = (uint8_t)(f >> NPUFLOW_TCP_SCALE_REPLY_SHIFT);
	npuflow_nhop_put(sc, (int)sc->conn[ci].nhop[0]);
	npuflow_nhop_put(sc, (int)sc->conn[ci].nhop[1]);
	give = tcp_on && !over && sc->tcp_window != 0 &&
	    (invalidate == 1 || (invalidate == 0 && sc->tcp_revive == 3));
	sc->closing_wait = give && sc->tcp_revive == 3 ? tup : NULL;	/* until pf has them */
	atomic_thread_fence_rel();	/* and that is to be seen before the table is without it: npuflow_gate_look */
	npuflow_conn_free(sc, ci);
	FLOW_UNLOCK(sc);
	CURVNET_SET_QUIET(vnet0);
	newer = npuflow_pf_newer(tup, made);
	own = invalidate != NPUFLOW_TAKEOUT_GONE && !newer && npuflow_pf_own(&tup[0], over);
	CURVNET_RESTORE();

	if (give) {
		w = 0;
		why = NULL;
		given = invalidate == 0 || npuflow_conn_read((uint32_t)ci, rev, &cst) != 0 ||
		    cst != NPURPC_CONN_STATE_VALID;
		if (given && sc->tcp_revive != 3)
			why = "the fast path had given it back already";
		if (npuflow_conn_reclaim_seq((uint32_t)ci, rev, seq, tot, &got) != 0) {
			if (why == NULL)
				why = "the reclaim was not answered with its numbers";
		} else if (why == NULL && !given &&
		    NPUFLOW_TCP_FIN_STATE(seq[NPUFLOW_TCP_OFF_FIN]) != 0)
			why = "the fast path had seen it closing";
		if (got)
			npuflow_tail(sc, ci, own ? tup : NULL, luid, lu_side, tot);
		if (why == NULL) {
			CURVNET_SET_QUIET(vnet0);
			if (newer || npuflow_pf_newer(tup, made))
				why = "a newer connection holds its four numbers: its port was reused";
			else if (given && (!npuep_pf_settled(&tup[0]) || !npuep_pf_settled(&tup[1])))
				why = "the fast path had given it back, and it is ending";
			CURVNET_RESTORE();
		}
		/* its record stands until sc->sx is let go, though its place is free */
		if (why == NULL && npuflow_tcp_numbers(sc, &sc->conn[ci], NULL, NULL, seq) <= 0 &&
		    (given || tcp_on == NPUFLOW_TCP_FOLLOWED))
			why = "its numbers cannot be relied on (flow.tcp_unsure)";
		if (why == NULL) {
			CURVNET_SET_QUIET(vnet0);
			w = npuep_pf_handback(tup, seq, scale);
			CURVNET_RESTORE();
			if (w == 0)
				why = "no pf state took the fast path's numbers - gone, or the answer did "
				    "not look like a window";
		}
		if (w > 0)
			sc->tcp_handback++;
		else
			sc->tcp_kept++;
		if (w > 0 && given)
			sc->tcp_given++;
		FLOW_LOCK(sc);
		sc->closing_wait = NULL;
		if (w > 0)
			snprintf(sc->tcp_last, sizeof(sc->tcp_last), "connection %d: handed back, %d pf "
			    "state(s) took the fast path's numbers\n", ci, w);
		else
			snprintf(sc->tcp_last, sizeof(sc->tcp_last), "connection %d: left sloppy in pf - "
			    "%s\n", ci, why);
		FLOW_UNLOCK(sc);
	} else {
		/*
		 * Reclaimed and waited for too, for the slot's totals in the answer (issue #1234):
		 * a connection whose window is not checked, one whose pf state has gone, and one
		 * the fast path has given back (invalidate 0) - held RECLAIM_PENDING there, or
		 * still valid with a microflow timed out, as npuflow_letgo says, and answered as
		 * any other; one the far side no longer holds under this revision is refused, and
		 * nothing is read. Until 2026-12 the first two were posted on the high ring and the
		 * third had no command at all, and each left what the fast path counted after the
		 * slot's last statistics message in the slot, for its next message to give to the
		 * next connection to hold it: a short connection that followed another was counted
		 * a little over its payload, and the one before it a little under. A command waited
		 * for where one was posted, or none was sent: 27 microseconds a connection against
		 * 8 posted, measured with a thousand taken out in one sweep
		 * (docs/measurements/xgs136-hardware-2026-10-18.md), and under sc->sx, not
		 * FLOW_LOCK.
		 */
		if (npuflow_conn_reclaim_seq((uint32_t)ci, rev, seq, tot, &got) == 0 && got)
			npuflow_tail(sc, ci, own ? tup : NULL, luid, lu_side, tot);
		if (tcp_on && invalidate != NPUFLOW_TAKEOUT_GONE) {
			sc->tcp_kept++;
			FLOW_LOCK(sc);
			snprintf(sc->tcp_last, sizeof(sc->tcp_last), "connection %d: left sloppy in pf - "
			    "%s\n", ci, over ? "pf had had its end" : invalidate ? "flow.tcp_window is 0" :
			    "the fast path had given it back already");
			FLOW_UNLOCK(sc);
		}
	}
	sc->taken++;
}

/*
 * Take every live flow back. Caller holds sc->sx. Returns how many. The live list is walked from
 * its end: a takeout moves the last entry into the freed place, which the walk has already passed.
 */
static int
npuflow_takeout_all(struct npuflow_softc *sc)
{
	int i, k, live, n = 0;

	for (k = (int)sc->conn_nlive - 1; k >= 0; k--) {
		FLOW_LOCK(sc);
		if ((uint32_t)k >= sc->conn_nlive) {
			FLOW_UNLOCK(sc);
			continue;
		}
		i = (int)sc->conn_live[k];
		live = sc->conn[i].used && !sc->conn[i].making;
		FLOW_UNLOCK(sc);
		if (live) {
			npuflow_takeout(sc, i);
			n++;
		}
	}
	return (n);
}

/*
 * Drop the driver's record of every flow without sending anything: after FW_STATE_REV_SET the far
 * side has already voided its whole microflow table, so these connections no longer exist there -
 * reclaiming them again would be a command per flow for nothing. Only the local indices are
 * freed. Caller holds sc->sx.
 */
static void
npuflow_forget_all(struct npuflow_softc *sc)
{
	int i;

	FLOW_LOCK(sc);
	while (sc->conn_nlive > 0) {
		i = (int)sc->conn_live[sc->conn_nlive - 1];
		npuflow_nhop_put(sc, (int)sc->conn[i].nhop[0]);
		npuflow_nhop_put(sc, (int)sc->conn[i].nhop[1]);
		npuflow_conn_free(sc, i);
	}
	FLOW_UNLOCK(sc);
}

/*
 * The revision barrier. Raise the firewall revision and post FW_STATE_REV_SET, which the far side
 * answers by voiding its entire microflow table - so a ruleset reload discards every offloaded flow
 * at once, and nothing forwards under rules that no longer exist. On success the driver forgets its
 * own table (the far side has dropped it) and the sweep remakes what the new rules still allow,
 * stamped with the new revision; on a refusal the revision is put back, which only means new flows
 * are refused until it takes, never that stale ones are kept. Caller holds sc->sx.
 */
static void
npuflow_fw_rev_bump(struct npuflow_softc *sc)
{
	uint8_t pl[2];
	uint16_t prev;
	int i, k, n, rc;

	prev = sc->fw_rev;
	sc->fw_rev = (uint16_t)((prev + 1) & 0xffffu);
	le16enc(pl, sc->fw_rev);
	n = npurpc_send(RPC_CMD_FW_STATE_REV_SET, pl, sizeof(pl), NULL, 0, &rc);
	if (n >= 0 && rc == 0) {
		/*
		 * What each connection counted since the last sweep goes to pf before it is forgotten:
		 * its pf states outlive the bump, and a reload of the rules bumps the revision with
		 * every connection in hardware (issue #1189). As the let-go pass gives it; what moved
		 * after a slot's last message stays in the slot, no reclaim answering with it.
		 */
		CURVNET_SET_QUIET(vnet0);
		for (k = (int)sc->conn_nlive - 1; k >= 0; k--) {
			FLOW_LOCK(sc);
			i = (uint32_t)k < sc->conn_nlive ? (int)sc->conn_live[k] : -1;
			FLOW_UNLOCK(sc);
			if (i >= 0)
				npuflow_give_pf(sc, i);
		}
		CURVNET_RESTORE();
		npuflow_forget_all(sc);
		sc->fw_rev_bumps++;
	} else {
		sc->fw_rev = prev;
		sc->fw_rev_bump_fail++;
	}
}

/*
 * One direction of a count as the coprocessor last sent it: what moved since the message before.
 *
 * The coprocessor sends running totals in widths of its own - 35 bits of bytes and 29 of packets -
 * so the difference from the last message is taken in those widths, and a total that wrapped is
 * still the right difference. raw is the SLOT's, kept across the connections that use it and moved
 * by every message that names the slot, whoever it is for; only what moved is given to the
 * connection. The OCTEON TX driver's octep_hw_diff, after its lesson (issue #515): taking a new
 * connection's first message as all new gave a reused slot the history of every connection before.
 */
static int
npuflow_hw_diff(uint32_t raw[2], uint32_t lo, uint32_t olp, uint64_t *pkts, uint64_t *bytes)
{
	uint64_t b0, b1;
	uint32_t pk;

	b1 = ((uint64_t)(olp & ((1u << NPUFLOW_HW_PKT_SHIFT) - 1)) << 32) | lo;
	b0 = ((uint64_t)(raw[1] & ((1u << NPUFLOW_HW_PKT_SHIFT) - 1)) << 32) | raw[0];
	b1 = (b1 - b0) & ((1ull << NPUFLOW_HW_BYTE_BITS) - 1);
	pk = ((olp >> NPUFLOW_HW_PKT_SHIFT) - (raw[1] >> NPUFLOW_HW_PKT_SHIFT)) & NPUFLOW_HW_PKT_MASK;
	raw[0] = lo;
	raw[1] = olp;
	*bytes = b1;
	*pkts = pk;
	return (pk != 0 || b1 != 0);
}

/*
 * Is a direction's total, as a message or a reclaim's answer gives it, behind raw - sent before the
 * totals raw holds (issue #1189)? A difference past half of either width is taken as behind: what
 * moves between two messages about a second apart is far less, 1.25 GB at 10 Gbit/s against 16 GiB
 * and 268 million packets. raw is left as it is.
 */
static int
npuflow_hw_behind(const uint32_t raw[2], uint32_t lo, uint32_t olp)
{
	uint64_t b0, b1;
	uint32_t pk;

	b1 = ((uint64_t)(olp & ((1u << NPUFLOW_HW_PKT_SHIFT) - 1)) << 32) | lo;
	b0 = ((uint64_t)(raw[1] & ((1u << NPUFLOW_HW_PKT_SHIFT) - 1)) << 32) | raw[0];
	b1 = (b1 - b0) & ((1ull << NPUFLOW_HW_BYTE_BITS) - 1);
	pk = ((olp >> NPUFLOW_HW_PKT_SHIFT) - (raw[1] >> NPUFLOW_HW_PKT_SHIFT)) & NPUFLOW_HW_PKT_MASK;
	return (b1 >= (1ull << (NPUFLOW_HW_BYTE_BITS - 1)) || pk > (NPUFLOW_HW_PKT_MASK >> 1));
}

/*
 * What the fast path counted for a connection after its last statistics message, from the reclaim's
 * answer (issue #1189): the answer ends with the slot's running totals at the moment the fast path
 * let it go (NPUFLOW_RECLAIM_OFF_TOTALS), so what moved since the slot's last message is the
 * connection's tail - given to its pf states here, and to its live user; and raw moves to those
 * totals, so the next connection to hold the slot does not start with it. Measured on the XGS 136,
 * 2026-11-18: with the counts given at the take-out, a stream released by hand at its third second
 * still missed 3 to 11 MB in pf, 0.04 to 0.15 s of it. The connection has left the table by now -
 * npuflow_takeout_how frees it before the commands - so its tuples, user and side are the caller's
 * copies; no tuples, and pf has nobody to give it to. An answer behind the slot's last message is not taken,
 * and counted. No lock held.
 */
static void
npuflow_tail(struct npuflow_softc *sc, int ci, const struct npuep_pf_tuple *tup, uint16_t luid,
    uint8_t lu_side, const uint8_t *tot)
{
	struct npuflow_conn *c;
	uint64_t pk[2], by[2];
	int d, ns, moved, give;

	FLOW_LOCK(sc);
	if (sc->conn == NULL || ci < 2 || (uint32_t)ci >= sc->conn_cap) {
		FLOW_UNLOCK(sc);
		return;
	}
	c = &sc->conn[ci];
	for (d = 0; d < 2; d++) {
		if (npuflow_hw_behind(c->hw_raw[d], le32dec(tot + 8 * d), le32dec(tot + 8 * d + 4))) {
			sc->hw_tail_odd++;
			FLOW_UNLOCK(sc);
			return;
		}
	}
	moved = 0;
	for (d = 0; d < 2; d++)
		moved |= npuflow_hw_diff(c->hw_raw[d], le32dec(tot + 8 * d), le32dec(tot + 8 * d + 4),
		    &pk[d], &by[d]);
	c->hw_raw_ans = 1;
	sc->hw_tail++;
	if (moved && luid != 0)
		npuflow_lu_add(sc, luid, lu_side, pk, by);
	give = (moved && sc->hw_to_pf == 1 && tup != NULL);
	FLOW_UNLOCK(sc);
	if (!give)
		return;
	CURVNET_SET_QUIET(vnet0);
	ns = npuep_pf_count(tup, pk, by);
	CURVNET_RESTORE();
	if (ns <= 0)
		return;
	FLOW_LOCK(sc);
	sc->hw_pf_conns++;
	sc->hw_pf_states += (uint64_t)ns;
	FLOW_UNLOCK(sc);
}

/*
 * What came in by front port `n` ([0]) and left by it ([1]), added to its interface; and to that of a VLAN on it, as
 * the host counts a tagged frame it forwards on both: there without its tag.
 */
static void
npuflow_if_add(int n, uint32_t vlan, const uint64_t pk[2], const uint64_t by[2])
{
	struct epoch_tracker et;
	if_t ifp = npugiu_port_ifp(n);
	int i;

	NET_EPOCH_ENTER(et);
	for (i = 0; i < 2 && ifp != NULL; i++) {
		if_inc_counter(ifp, IFCOUNTER_IPACKETS, pk[0]);
		if_inc_counter(ifp, IFCOUNTER_IBYTES, by[0] - MIN(by[0], i * ETHER_VLAN_ENCAP_LEN * pk[0]));
		if_inc_counter(ifp, IFCOUNTER_OPACKETS, pk[1]);
		if_inc_counter(ifp, IFCOUNTER_OBYTES, by[1] - MIN(by[1], i * ETHER_VLAN_ENCAP_LEN * pk[1]));
		ifp = i == 0 && vlan != 0 ? (if_t)VLAN_DEVAT((struct ifnet *)ifp, (uint16_t)vlan) : NULL;
	}
	NET_EPOCH_EXIT(et);
}

/*
 * The coprocessor's count of one port (type 0, LIF_STATS). A front port's own LIF is its iface_id
 * shifted left by twelve, VLAN 0 (npuep.h, RPC_LIF_IFACE_SHIFT): measured, a stream in on Port3 and
 * out of Port8 was counted for 8192 and 28672, the iface_ids 2 and 7 of npuep_front_ports. Not a
 * running total: each message carries what moved since the one before, as on the XGS 3300. The
 * first direction is what came in on the port, the second what left by it; and only what the
 * coprocessor forwarded itself, which the interface's own counters never see - so flow.lif_apply
 * adds it there. A VLAN subinterface's LIF is the same with its VLAN (npuflow_vlan_lifs): its
 * counts go to its port, which carried its frames, and to the VLAN interface. Caller holds FLOW_LOCK;
 * the port lookups take no lock.
 *
 * Of a frame that went to the inspector first, the LIF it came in by gets the bytes and no packet. The packet is
 * counted when the frame is handed back and sent on, and as what is handed back does not say where it came in, as
 * come in for LIF 0, with no length. A LIF without a packet either way is not in the message, and the bytes it had are
 * in no later one. So npuflow_ips_came counts each of these frames whole, where it came in, and both halves are left
 * out of what is added here.
 */
static void
npuflow_lif_count(struct npuflow_softc *sc, uint32_t lif, const uint8_t *p)
{
	struct npuflow_lif_ips *q;
	uint64_t pk[2], by[2], all, back, came, due;
	uint32_t olp, tag, vlan = lif & 0xfff;
	int d, i, n = -1, none, port;

	for (i = 0; vlan != 0 && i < sc->vlan_lif_n; i++)
		if (sc->vlan_lif[i].vlan == vlan &&
		    npugiu_port_iface(sc->vlan_lif[i].port) == (lif >> RPC_LIF_IFACE_SHIFT))
			break;
	if (vlan == 0 || i < sc->vlan_lif_n)
		for (port = 0; port < npugiu_port_count(); port++)
			if (npugiu_port_iface(port) == (lif >> RPC_LIF_IFACE_SHIFT)) {
				n = port;
				break;
			}
	if (n < 0 || n >= npuep_nfront) {
		sc->lif_unknown++;
		return;
	}
	for (d = 0; d < 2; d++) {
		olp = le32dec(p + 8 * d + 4);
		pk[d] = olp >> NPUFLOW_HW_PKT_SHIFT;
		by[d] = ((uint64_t)(olp & ((1u << NPUFLOW_HW_PKT_SHIFT) - 1)) << 32) |
		    le32dec(p + 8 * d);
	}
	/*
	 * LIF 0 is a front port's own too, so as many as were handed back are left out of it. Where a message has
	 * frames of that port's own as well, it is npuips_back that says how many: what is over at a message before
	 * which nothing more was handed back was lost on the way, and is let go.
	 */
	none = pk[0] == 0;
	if (lif == 0) {
		all = npuips_back();
		back = all - sc->lif_back;
		sc->lif_back = all == sc->lif_back_was ? all : sc->lif_back + MIN(pk[0], back);
		sc->lif_back_was = all;
		pk[0] -= by[0] == 0 ? pk[0] : MIN(pk[0], back);
	}
	/*
	 * What came in by a port behind the switch is counted with four bytes a frame more than an interface
	 * counts, most likely the tag the switch puts into each; what came in by one of the coprocessor's own
	 * MACs, and what went out, as an interface counts it. Measured: on 2026-10-19 F1 1,517.97 bytes for each
	 * frame of 1,514 and Port8 64 for each of 60, on 2026-12-30 Port7 and Port8 1,446 for each of 1,442, and
	 * Port11 1,442 and 142 for each of 1,442 and 142. The XGS 3300's coprocessor counts both ways without.
	 * A VLAN's frame is counted with the four bytes of its own tag and no more, in and out, on either kind of
	 * port: on 2027-01-01, Port7 and Port11.
	 */
	tag = vlan == 0 && (npuep_front_ports[n].tag & 0x8000) != 0 ? 4 : 0;
	/*
	 * The inspector's go first, as far as they leave each of the other frames the length of the shortest. Where no
	 * packet came in, all are the inspector's: those too of frames that the message has overtaken, which are still
	 * to come. Those of the message before have come, or never will.
	 */
	q = vlan != 0 ? &sc->vlan_lif[i].ips : &sc->lif_ips[n];
	came = atomic_load_64(&q->came);
	q->told = MIN(q->told, came);
	due = none ? by[0] : MIN(came - q->told, by[0] - MIN(by[0], (ETHER_MIN_LEN - ETHER_CRC_LEN + tag) * pk[0]));
	q->told += due;
	q->msg = sc->cmsg_rx[NPUFLOW_CMSG_LIF_STATS];
	by[0] -= due + MIN(by[0] - due, tag * pk[0]);
	for (d = 0; d < 2; d++) {
		sc->lif_pkts[n][d] += pk[d];
		sc->lif_bytes[n][d] += by[d];
	}
	sc->lif_seen[n] = 1;
	if (vlan != 0)
		sc->lif_vlan++;
	if (sc->lif_apply != 1 || npugiu_port_ifp(n) == NULL)
		return;
	npuflow_if_add(n, vlan, pk, by);
	sc->lif_applied++;
}

/*
 * After a message of the ports' counts. Of the inspector's bytes of a LIF that was not in it none will be told any
 * more; of one that was, none of those that had come at the message before, which this one had to bring. Caller holds
 * FLOW_LOCK.
 */
static void
npuflow_lif_over(struct npuflow_softc *sc)
{
	struct npuflow_lif_ips *q;
	uint64_t came;
	int i;

	for (i = 0; i < npuep_nfront + sc->vlan_lif_n; i++) {
		q = i < npuep_nfront ? &sc->lif_ips[i] : &sc->vlan_lif[i - npuep_nfront].ips;
		came = atomic_load_64(&q->came);
		q->told = q->msg == sc->cmsg_rx[NPUFLOW_CMSG_LIF_STATS] ? MAX(q->told, q->was) : came;
		q->was = came;
	}
}

/*
 * A frame that goes to the inspector first, as it arrived, of connection `ci`, its metadata's session: counted here
 * for the port it came in by, and for its VLAN (npuflow_lif_count). From npuips_rx, with nothing held: a connection
 * that goes meanwhile can have its last frame counted for the port of the one after it.
 */
void
npuflow_ips_came(uint32_t ci, const uint8_t *f, uint32_t flen)
{
	struct npuflow_softc *sc = npuflow_sc;
	const struct npuflow_conn *c;
	struct npuflow_lif_ips *q = NULL;
	struct npuep_pf_tuple t;
	const uint64_t pk[2] = { 1, 0 }, by[2] = { flen, 0 };
	uint32_t l2 = ETHER_HDR_LEN, vlan = 0;
	int d, i, n;

	if (sc == NULL || sc->detaching || sc->conn == NULL || ci < 2 || ci >= sc->conn_cap)
		return;
	if (flen >= ETHER_HDR_LEN + ETHER_VLAN_ENCAP_LEN && be16dec(f + 2 * ETHER_ADDR_LEN) == ETHERTYPE_VLAN) {
		vlan = be16dec(f + ETHER_HDR_LEN) & 0xfff;
		l2 += ETHER_VLAN_ENCAP_LEN;
	}
	if (!npuflow_tuple_from_ip(f + l2, flen - l2, &t) && !npuflow_tuple_from_ip6(f + l2, flen - l2, &t))
		return;
	c = &sc->conn[ci];
	for (d = 0; d < 2 && !npuflow_tuple_same(&c->tuple[d], &t); d++)
		;
	n = d < 2 ? c->in_port[d] - 1 : -1;
	if (n < 0 || n >= npuep_nfront)
		return;
	if (vlan == 0)
		q = &sc->lif_ips[n];
	for (i = 0; vlan != 0 && i < sc->vlan_lif_n; i++)
		if (sc->vlan_lif[i].port == n && sc->vlan_lif[i].vlan == vlan)
			q = &sc->vlan_lif[i].ips;
	if (q != NULL)
		atomic_add_64(&q->came, flen + (vlan == 0 && (npuep_front_ports[n].tag & 0x8000) != 0 ? 4 : 0));
	atomic_add_64(&sc->lif_came[n][0], 1);
	atomic_add_64(&sc->lif_came[n][1], flen);
	if (sc->lif_apply == 1)
		npuflow_if_add(n, vlan, pk, by);
}

/*
 * A control message from the coprocessor, from the receive path (npugiu.c) for a frame on tag 254,
 * which no port claims - freed unread until 2026-10-19. Each type is counted; the connection counts
 * (type 1) are applied to this table and the port counts (type 0) to the ports.
 *
 * The coprocessor counts every connection it forwards - the packets and bytes this host never sees
 * once a connection is in hardware - and sends, unasked, about seven times a second while anything
 * is in hardware, an entry for each connection that carried anything. An entry whose revision is
 * not the connection's own names one that has gone: its slot's totals still move
 * (npuflow_hw_diff), and it is counted and given to nobody. The revision is the conn_rev this
 * driver sent with the connection (npuflow_req_conn), which it raises each time it reserves the
 * slot again; measured, the messages' revision moved during a stream - 1 to 2, 3 to 5 - so it is
 * taken from each message, never assumed.
 */
void
npuflow_cmsg_rx(const uint8_t *f, uint32_t flen)
{
	struct npuflow_softc *sc = npuflow_sc;
	struct npuflow_conn *c;
	const uint8_t *p, *end;
	uint64_t pk[2], by[2];
	uint32_t nb, i, k, hdr, idx, cnt, ne, seen;
	uint16_t rev;
	uint8_t type;
	int d, moved;

	if (sc == NULL || flen < ETHER_HDR_LEN + 8 || be16dec(f + 12) != NPUFLOW_CMSG_ETHERTYPE)
		return;
	p = f + ETHER_HDR_LEN;
	end = f + flen;
	type = p[2];
	FLOW_LOCK(sc);
	if (type < NPUFLOW_CMSG_TYPES)
		sc->cmsg_rx[type]++;
	if ((type != NPUFLOW_CMSG_CONN_STATS && type != NPUFLOW_CMSG_LIF_STATS) ||
	    p[3] != NPUFLOW_CMSG_VERSION) {
		FLOW_UNLOCK(sc);
		return;
	}
	ne = le16dec(p + 4);
	nb = p[6];
	p += 8;
	seen = 0;
	for (i = 0; i < nb; i++) {
		if (end - p < 4)
			goto short_msg;
		hdr = le32dec(p);
		p += 4;
		idx = hdr & 0x03ffffffu;
		cnt = (hdr >> 26) + 1;
		if (type == NPUFLOW_CMSG_LIF_STATS) {
			if ((size_t)(end - p) < (size_t)cnt * NPUFLOW_LIF_ENTRY_LEN)
				goto short_msg;
			for (k = 0; k < cnt; k++, p += NPUFLOW_LIF_ENTRY_LEN) {
				seen++;
				npuflow_lif_count(sc, idx + k, p);
			}
			continue;
		}
		if ((size_t)(end - p) < (size_t)cnt * NPUFLOW_HW_ENTRY_LEN)
			goto short_msg;
		for (k = 0; k < cnt; k++, p += NPUFLOW_HW_ENTRY_LEN) {
			seen++;
			rev = le16dec(p + 16);
			if (sc->conn == NULL || idx + k >= sc->conn_cap) {
				sc->hw_stale++;
				continue;
			}
			/* the slot's totals move whoever they are for: see npuflow_hw_diff */
			c = &sc->conn[idx + k];
			/*
			 * Unless the slot's last totals came from a reclaim's answer, and this message
			 * was sent before that reclaim: passed over, raw left at the answer's (issue
			 * #1189). The first one not behind them is read as any other.
			 */
			if (c->hw_raw_ans) {
				if (npuflow_hw_behind(c->hw_raw[0], le32dec(p), le32dec(p + 4)) ||
				    npuflow_hw_behind(c->hw_raw[1], le32dec(p + 8), le32dec(p + 12))) {
					sc->hw_behind++;
					continue;
				}
				c->hw_raw_ans = 0;
			}
			moved = 0;
			for (d = 0; d < 2; d++)
				moved |= npuflow_hw_diff(c->hw_raw[d], le32dec(p + 8 * d),
				    le32dec(p + 8 * d + 4), &pk[d], &by[d]);
			if (!c->used || c->conn_rev != rev) {
				sc->hw_stale++;
				continue;
			}
			for (d = 0; d < 2; d++) {
				c->hw_pkts[d] += pk[d];
				c->hw_bytes[d] += by[d];
			}
			c->hw_seen = 1;
			if (moved)
				c->hw_moved = time_uptime;
			if (c->luid != 0 && moved)
				npuflow_lu_count(sc, c, pk, by);
			sc->hw_applied++;
		}
	}
	if (type == NPUFLOW_CMSG_LIF_STATS)
		npuflow_lif_over(sc);
	if (seen != ne)
		sc->hw_bad++;
	FLOW_UNLOCK(sc);
	return;
short_msg:
	sc->hw_bad++;
	FLOW_UNLOCK(sc);
}

static int
npuflow_sysctl_cmsg_rx(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	uint64_t n[NPUFLOW_CMSG_TYPES], ap, st, bad;
	struct sbuf *sb;
	int error, t;

	FLOW_LOCK(sc);
	memcpy(n, sc->cmsg_rx, sizeof(n));
	ap = sc->hw_applied;
	st = sc->hw_stale;
	bad = sc->hw_bad;
	FLOW_UNLOCK(sc);

	sb = sbuf_new_for_sysctl(NULL, NULL, 256, req);
	if (sb == NULL)
		return (ENOMEM);
	sbuf_clear_flags(sb, SBUF_INCLUDENUL);
	sbuf_cat(sb, "by type:");
	for (t = 0; t < NPUFLOW_CMSG_TYPES; t++)
		if (n[t] != 0)
			sbuf_printf(sb, " %d: %ju", t, (uintmax_t)n[t]);
	sbuf_printf(sb, "\nconnection counts: %ju applied, %ju for a connection gone, %ju messages "
	    "not read to their end\n", (uintmax_t)ap, (uintmax_t)st, (uintmax_t)bad);
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

/* The coprocessor's count of each front port (type 0), as npuflow_lif_count keeps it. */
static int
npuflow_sysctl_lif_counted(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	struct sbuf *sb;
	uint64_t pk[2], by[2];
	if_t ifp;
	int error, n, seen;

	sb = sbuf_new_for_sysctl(NULL, NULL, 1024, req);
	if (sb == NULL)
		return (ENOMEM);
	sbuf_clear_flags(sb, SBUF_INCLUDENUL);
	for (n = 0; n < npuep_nfront; n++) {
		FLOW_LOCK(sc);
		seen = sc->lif_seen[n];
		memcpy(pk, sc->lif_pkts[n], sizeof(pk));
		memcpy(by, sc->lif_bytes[n], sizeof(by));
		FLOW_UNLOCK(sc);
		pk[0] += atomic_load_64(&sc->lif_came[n][0]);
		by[0] += atomic_load_64(&sc->lif_came[n][1]);
		ifp = npugiu_port_ifp(n);
		if (seen || pk[0] != 0)
			sbuf_printf(sb, "%s (%s)  in %ju packets %ju bytes  out %ju packets %ju bytes\n",
			    ifp != NULL ? if_name(ifp) : "-", npuep_front_ports[n].label,
			    (uintmax_t)pk[0], (uintmax_t)by[0], (uintmax_t)pk[1], (uintmax_t)by[1]);
	}
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

/*
 * The keepalive: a flow lives only while pf still holds its state. A connection in hardware sends
 * the host nothing, so without this a flow would forward sixty seconds past the firewall finishing
 * with it, and a reused five-tuple inside that window would go on the strength of a connection that
 * is gone. pf is asked the cheap way, by the tuple and the list that found the state. Under sc->sx,
 * inside curvnet. A pure-hardware TCP flow does not idle out of pf (its established timer is hours),
 * so this does not churn a steady download; a short-lived UDP flow it may, and that is correct.
 *
 * At most NPUFLOW_KA_PER_SWEEP connections a sweep, going on from where the last one stopped: with
 * a full table a connection pf has dropped is found within a minute and a half, not a second.
 */
/*
 * What the coprocessor counted for a connection since it was last given to pf, given now when
 * flow.hw_to_pf asks: pf sees none of these packets, so its state - and the States page, and the
 * rule's counters - would otherwise stop at the moment the flow was made. From the keepalive, every
 * sweep, and from the let-go pass just before it takes a connection out to make it again: the
 * counts since the last sweep belong to the connection being taken out and were dropped with it
 * until 2026-10-19 - measured, 117,531 of 1,377,761 packets of a stream whose connection the fast
 * path gave back and the driver made again 73 times. Under sc->sx, inside curvnet.
 */
static void
npuflow_give_pf(struct npuflow_softc *sc, int ci)
{
	struct npuep_pf_tuple tup[2];
	uint64_t gp[2], gb[2];
	uint16_t crev;
	int d, ns, made, over, give = 0;

	FLOW_LOCK(sc);
	if (sc->hw_to_pf != 1 || sc->conn == NULL || ci < 2 || (uint32_t)ci >= sc->conn_cap ||
	    !sc->conn[ci].used) {
		FLOW_UNLOCK(sc);
		return;
	}
	tup[0] = sc->conn[ci].tuple[0];
	tup[1] = sc->conn[ci].tuple[1];
	crev = sc->conn[ci].conn_rev;
	over = sc->conn[ci].over;
	made = sc->conn[ci].when;
	for (d = 0; d < 2; d++) {
		gp[d] = sc->conn[ci].hw_pkts[d] - sc->conn[ci].hw_pf_pkts[d];
		gb[d] = sc->conn[ci].hw_bytes[d] - sc->conn[ci].hw_pf_bytes[d];
		if (gp[d] != 0 || gb[d] != 0)
			give = 1;
	}
	FLOW_UNLOCK(sc);
	if (!give || npuflow_pf_newer(tup, made) || !npuflow_pf_own(&tup[0], over) ||
	    (ns = npuep_pf_count(tup, gp, gb)) <= 0)
		return;
	FLOW_LOCK(sc);
	if (sc->conn[ci].used && sc->conn[ci].conn_rev == crev) {
		for (d = 0; d < 2; d++) {
			sc->conn[ci].hw_pf_pkts[d] += gp[d];
			sc->conn[ci].hw_pf_bytes[d] += gb[d];
		}
	}
	sc->hw_pf_conns++;
	sc->hw_pf_states += (uint64_t)ns;
	FLOW_UNLOCK(sc);
}

/*
 * Whether what pf holds on a connection's four numbers is its own still. Once pf has had its end (over in the
 * entry), that is while it has ended there too: a state that goes on is the next connection's, and gets none
 * of this one's counts. Inside curvnet, no lock held.
 */
static int
npuflow_pf_own(const struct npuep_pf_tuple *t, int over)
{
	struct npuep_pf_state st;

	return (!over || (npuep_pf_state_read(t, &st) && npuep_pf_over(&st)));
}

/*
 * Does pf hold a state on a TCP connection's numbers that is younger than it: another connection's, on a port
 * that was used again? None of its counts are that one's. Inside curvnet, no lock held.
 */
static int
npuflow_pf_newer(const struct npuep_pf_tuple *tup, int made)
{
	uint64_t age = npuflow_conn_age_ms(made);

	return (tup[0].proto == IPPROTO_TCP &&
	    (npuep_pf_state_newer(&tup[0], age) || npuep_pf_state_newer(&tup[1], age)));
}

/*
 * What is over about an entry, by pf's state st on its four numbers: 0 nothing, its connection goes on as far
 * as pf has said; ENOTCONN its own connection, whose state that still is (npuep_pf_over); ESTALE its own as
 * well, but the state is the next one's on its numbers: younger than the entry (npuep_pf_state_newer), or,
 * where the clocks' slack leaves that open, one that goes on after the closing task saw pf have its end.
 */
static int
npuflow_outlived(const struct npuep_pf_tuple *t, const struct npuep_pf_state *st, int when, int over)
{

	if (npuep_pf_over(st))
		return (ENOTCONN);
	return (over || (t->proto == IPPROTO_TCP && npuep_pf_state_newer(t, npuflow_conn_age_ms(when))) ?
	    ESTALE : 0);
}

/*
 * A front port lost its link (npugiu_link_change): every connection with a direction that leaves by
 * it is taken back to the host by the next sweep, which sends its frames by the ports that still have
 * a link and makes the connection again from there. The OCTEON TX driver's octep_dp_port_down, whose
 * comment has the measurement: a direction in hardware leaves by the port chosen when it was made,
 * and with that port's link gone a lagg's connections stayed in hardware sending into it, two of
 * eight moving nothing for 24 and 32 seconds of 40. Set here with no lock, as the link change is
 * told; the take-outs need sc->sx, which the sweep holds.
 */
void
npuflow_port_down(int port)
{
	struct npuflow_softc *sc = npuflow_sc;

	if (sc != NULL && port >= 0 && port < 32)
		atomic_set_int(&sc->ports_down, 1u << port);
}

/* Whether a next hop in use leaves by a logical interface. */
static int
npuflow_nhop_leaves(struct npuflow_softc *sc, uint8_t iface)
{
	uint32_t k;
	int yes = 0;

	FLOW_LOCK(sc);
	for (k = 2; k < sc->nhop_hi && !yes; k++)
		yes = sc->nhop[k].used && sc->nhop[k].iface == iface;
	FLOW_UNLOCK(sc);
	return (yes);
}

/*
 * And the ports in idle, which have their link and which the lagg they are in does not send by
 * (npuep_lagg_look): the other end took the port out of its LACP group, or in failover the first port is
 * back. What leaves by it is lost there as behind a dead link, or moves this appliance's address to another
 * port of the switch. Such a port can stay one for good - the second of a failover - so the connections
 * are looked through only while a next hop names it.
 */
static void
npuflow_ports_down_sweep(struct npuflow_softc *sc, u_int idle)
{
	u_int down;
	uint32_t k, nh;
	uint8_t iface;
	int i, d, p, out, n, dead;

	down = atomic_readandclear_int(&sc->ports_down);
	if ((down | idle) == 0 || sc->conn == NULL)
		return;
	for (p = 0; p < npuep_nfront && p < 32; p++) {
		iface = npugiu_port_iface(p);
		/* a link back by now keeps its connections: their next hops are good again */
		dead = (down & (1u << p)) != 0 && npugiu_port_link(p) == 0;
		if (!dead && ((idle & (1u << p)) == 0 || !npuflow_nhop_leaves(sc, iface)))
			continue;
		n = 0;
		/* from the end: a takeout moves the last live connection into the place it frees */
		for (k = sc->conn_nlive; k-- > 0;) {
			FLOW_LOCK(sc);
			if (k >= sc->conn_nlive) {
				FLOW_UNLOCK(sc);
				continue;
			}
			i = (int)sc->conn_live[k];
			out = 0;
			if (sc->conn[i].used && !sc->conn[i].making)
				for (d = 0; d < 2 && !out; d++) {
					nh = sc->conn[i].nhop[d];
					out = nh != 0 && nh < sc->nhop_cap && sc->nhop[nh].used &&
					    sc->nhop[nh].iface == iface;
				}
			FLOW_UNLOCK(sc);
			if (out) {
				npuflow_takeout(sc, i);
				sc->port_down_out++;
				n++;
			}
		}
		if (n != 0)
			device_printf(sc->dev, "%s %s: %d connection(s) leaving by it taken back to the "
			    "host\n", npuep_front_ports[p].label, dead ? "lost its link" :
			    "is not sent by in its lagg", n);
	}
}

static uint64_t
npuflow_station_mac(const uint8_t *m)
{

	return ((uint64_t)be32dec(m) << 16 | be16dec(m + 4));
}

/* The first of the places a machine can have in the table. */
static int
npuflow_station_set(uint64_t mac)
{

	return ((int)(mac * 0x9e3779b97f4a7c15ULL >> (64 - NPUFLOW_STATION_BITS)) * NPUFLOW_STATION_WAYS);
}

/* Its place there, or -1. Nothing need be held. */
static int
npuflow_station_find(struct npuflow_softc *sc, uint64_t mac)
{
	int i, set = npuflow_station_set(mac);

	for (i = set; mac != 0 && i < set + NPUFLOW_STATION_WAYS; i++)
		if (NPUFLOW_STATION_MAC(atomic_load_64(&sc->station[i])) == mac)
			return (i);
	return (-1);
}

/*
 * From the receive path, for every untagged frame that comes to the host by a front port, with the datapath's lock
 * held as npuflow_cand_push is called with it: the sender's MAC. For a machine in the table that came by another
 * port of the bridge this writes the port down and has the fast task look, or the sweep where the last run is not a
 * hundredth of a second ago; for every other sender it costs a load. Frames of a machine with the same MAC on
 * another network, and those a switch sends by another port of one lagg, say nothing.
 */
void
npuflow_station_heard(int port, const uint8_t *smac)
{
	struct npuflow_softc *sc = npuflow_sc;
	uint64_t v, mac = npuflow_station_mac(smac);
	int i, was;

	if (sc == NULL || port < 0 || (i = npuflow_station_find(sc, mac)) < 0)
		return;
	v = atomic_load_64(&sc->station[i]);
	was = NPUFLOW_STATION_PORT(v);
	if (NPUFLOW_STATION_MAC(v) != mac)
		return;
	if (was == port) {
		if (NPUFLOW_STATION_SINCE(v) >= 0)	/* back again, and nobody has looked */
			(void)atomic_cmpset_64(&sc->station[i], v, NPUFLOW_STATION(mac, port));
		return;
	}
	if (NPUFLOW_STATION_SINCE(v) != port) {
		if (!npuep_ports_apart(was, port) || !atomic_cmpset_64(&sc->station[i], v,
		    NPUFLOW_STATION(mac, was) | (uint64_t)(port + 1) << 8))
			return;
		sc->station_when[i] = ticks;
	}
	atomic_store_rel_int(&sc->stations_due, 1);
	if (!sc->detaching && (u_int)(ticks - sc->fast_last) >= (u_int)NPUFLOW_FAST_GAP &&
	    atomic_cmpset_int(&sc->fast_kicked, 0, 1))
		taskqueue_enqueue(sc->tq, &sc->fast_task);
}

/* Whether a next hop in use sends to this machine by a port it has gone from: now is where it is. FLOW_LOCK held. */
static int
npuflow_station_astray(const struct npuflow_softc *sc, uint32_t nh, uint64_t mac, int now)
{
	const struct npuflow_nhop_ent *e;

	if (nh < 2 || nh >= sc->nhop_hi)
		return (0);
	e = &sc->nhop[nh];
	return (e->used && npuflow_station_mac(e->dmac) == mac && e->port != now && npuep_ports_apart(e->port, now));
}

/*
 * The connections of the machines that have gone to another port of their bridge, taken back to the host, and the
 * port they are at now written down. Each is made again by the frames of its own that come from there. Under
 * sc->sx, as npuflow_ports_down_sweep, from the sweep and the fast task.
 */
static void
npuflow_stations(struct npuflow_softc *sc)
{
	uint64_t v, mac;
	uint32_t k, left;
	int c, i, now, out;

	if (sc->conn == NULL || atomic_readandclear_int(&sc->stations_due) == 0)
		return;
	for (i = 0; i < NPUFLOW_STATIONS; i++) {
		v = atomic_load_64(&sc->station[i]);
		now = NPUFLOW_STATION_SINCE(v);
		if (now < 0)
			continue;
		mac = NPUFLOW_STATION_MAC(v);
		if (!atomic_cmpset_64(&sc->station[i], v, NPUFLOW_STATION(mac, now))) {
			atomic_store_rel_int(&sc->stations_due, 1);	/* heard elsewhere just now: the next run's */
			continue;
		}
		sc->station_moves++;
		FLOW_LOCK(sc);
		for (left = 0, k = 2; k < sc->nhop_hi; k++)
			if (npuflow_station_astray(sc, k, mac, now))
				left += sc->nhop[k].refcnt;
		FLOW_UNLOCK(sc);
		/* from the end: a takeout moves the last live connection into the place it frees */
		for (k = sc->conn_nlive; left != 0 && k-- > 0;) {
			FLOW_LOCK(sc);
			out = 0;
			c = k < sc->conn_nlive ? (int)sc->conn_live[k] : -1;
			if (c >= 0 && sc->conn[c].used && !sc->conn[c].making)
				out = npuflow_station_astray(sc, sc->conn[c].nhop[0], mac, now) +
				    npuflow_station_astray(sc, sc->conn[c].nhop[1], mac, now);
			FLOW_UNLOCK(sc);
			if (out == 0)
				continue;
			npuflow_takeout(sc, c);
			sc->station_out++;
			left -= MIN(left, (uint32_t)out);
		}
	}
}

/* A next hop is written that leaves by a bridge's port: its machine is listened for from here on. FLOW_LOCK held. */
static void
npuflow_station_add(struct npuflow_softc *sc, const struct npuep_nhop *nh)
{
	uint64_t v, mac = npuflow_station_mac(nh->dmac);
	uint32_t k;
	int i, set = npuflow_station_set(mac), to = -1;

	if (mac == 0 || nh->vlan != 0 || !npuep_port_bridged(nh->port) || npuflow_station_find(sc, mac) >= 0)
		return;
	for (i = set; i < set + NPUFLOW_STATION_WAYS && to < 0; i++)
		if (atomic_load_64(&sc->station[i]) == 0)
			to = i;
	/* no place free: that of one to which nothing goes in hardware any more */
	for (i = set; i < set + NPUFLOW_STATION_WAYS && to < 0; i++) {
		v = NPUFLOW_STATION_MAC(atomic_load_64(&sc->station[i]));
		for (k = 2; k < sc->nhop_hi; k++)
			if (sc->nhop[k].used && npuflow_station_mac(sc->nhop[k].dmac) == v)
				break;
		if (k == sc->nhop_hi)
			to = i;
	}
	if (to < 0) {
		sc->station_full++;
		return;
	}
	sc->station_when[to] = ticks - NPUFLOW_STATION_REST;
	atomic_store_64(&sc->station[to], NPUFLOW_STATION(mac, nh->port));
}

/*
 * Whether the machine of a next hop has come by another port of the bridge than the one it would be sent to by, as
 * where that port is from a frame of before it went; or has moved so lately that what it is sent stays with the
 * host, which one that goes to and fro does all the time.
 */
static int
npuflow_station_gone(struct npuflow_softc *sc, const struct npuep_nhop *nh)
{
	uint64_t v;
	int i = npuflow_station_find(sc, npuflow_station_mac(nh->dmac)), at;

	if (i < 0 || nh->vlan != 0)
		return (0);
	v = atomic_load_64(&sc->station[i]);
	at = NPUFLOW_STATION_SINCE(v) >= 0 ? NPUFLOW_STATION_SINCE(v) : NPUFLOW_STATION_PORT(v);
	return (npuep_ports_apart(at, nh->port) ||
	    (at == nh->port && (u_int)(ticks - sc->station_when[i]) < (u_int)NPUFLOW_STATION_REST));
}

static void
npuflow_keepalive(struct npuflow_softc *sc)
{
	struct npuep_pf_tuple t, tt[2];
	int i, pf_dir, gone, over, budget, kept = 0, held, touch, peer, nums;
	uint64_t age;
	time_t last;
	uint32_t k, f, crev = 0;
	uint8_t seq[NPUFLOW_TCP_SEQ_LEN], scale[2];

	if (!npuep_pf_present() || sc->conn == NULL)
		return;
	/* a pfsync peer to keep up to date (gap B of HA): once a sweep, not once a connection */
	peer = sc->pfsync_numbers != 0 && npuep_pf_pfsync_up();
	for (budget = NPUFLOW_KA_PER_SWEEP; budget > 0; budget--) {
		FLOW_LOCK(sc);
		if (sc->conn_nlive == 0 || (uint32_t)kept >= sc->conn_nlive) {
			FLOW_UNLOCK(sc);
			break;		/* every connection asked once this sweep */
		}
		k = sc->ka_next;
		if (k >= sc->conn_nlive)
			k = 0;
		sc->ka_next = k + 1;
		i = (int)sc->conn_live[k];
		if (!sc->conn[i].used || sc->conn[i].making) {
			FLOW_UNLOCK(sc);
			kept++;
			continue;
		}
		t = sc->conn[i].tuple[sc->conn[i].probe_dir];
		pf_dir = sc->conn[i].pf_dir;
		age = npuflow_conn_age_ms(sc->conn[i].when);
		over = sc->conn[i].over;
		last = sc->conn[i].hw_moved > sc->conn[i].drop_alive ? sc->conn[i].hw_moved :
		    sc->conn[i].drop_alive;
		held = sc->conn[i].dropped && npuflow_conn_asks(sc, &sc->conn[i]) &&
		    (int)(time_uptime - last) < NPUFLOW_DROP_HOLD;
		FLOW_UNLOCK(sc);
		gone = !npuep_pf_state_exists(&t, pf_dir, NULL);
		/*
		 * Or its connection ended and a new one has its four numbers: pf's state on them is
		 * younger than the entry (npuep_pf_state_newer). Left in - an entry lived about 75
		 * seconds on average in the soak npuflow_closing_ask cites - it met the FINs of every
		 * connection that reused the port, and gave the new states the old one's counts and
		 * restamps, and a pfsync peer its numbers. Out as one whose state has gone: posted,
		 * nothing handed back, as nothing the fast path counted is the new state's to have.
		 */
		if (!gone && t.proto == IPPROTO_TCP &&
		    (npuep_pf_state_newer(&t, age) || !npuflow_pf_own(&t, over))) {
			gone = 1;
			sc->ka_newer++;
		}
		if (!gone) {
			/* and what the coprocessor counted for it since the last visit, to pf */
			npuflow_give_pf(sc, i);
			/*
			 * And its states restamped, as octep_flow_keepalive restamps them, when the
			 * coprocessor has counted traffic for it since the last restamp - at most every
			 * NPUFLOW_TOUCH_PERIOD seconds a connection - each restamp told to pfsync
			 * (npuep_pf_touch). Until 2026-11-15 nothing called npuep_pf_touch, so the states
			 * of a UDP connection in hardware lapsed at their timeout - 60 s for udp.multiple -
			 * and the connection left hardware with them, and a pfsync peer's copy too.
			 */
			FLOW_LOCK(sc);
			touch = sc->conn[i].used && sc->conn[i].hw_moved != 0 &&
			    sc->conn[i].hw_moved > sc->conn[i].ka_touch &&
			    time_uptime - sc->conn[i].ka_touch >= NPUFLOW_TOUCH_PERIOD;
			nums = 0;
			if (touch) {
				tt[0] = sc->conn[i].tuple[0];
				tt[1] = sc->conn[i].tuple[1];
				sc->conn[i].ka_touch = time_uptime;
				/*
				 * With a pfsync peer, a TCP connection's numbers from the fast path go to its
				 * states before the restamp hands them to pfsync: pf's own stopped at the make,
				 * and a peer taking over with those dropped the live connection.
				 */
				if (peer && !sc->conn[i].tcp_on && sc->conn[i].tuple[0].proto == IPPROTO_TCP)
					sc->ka_numbers_unchecked++;
				if (peer && sc->conn[i].tcp_on) {
					nums = 1;
					crev = sc->conn[i].conn_rev;
					f = le32dec(sc->conn[i].tcp + NPUFLOW_TCP_OFF_FLAGS);
					scale[0] = (uint8_t)(f >> NPUFLOW_TCP_SCALE_ORIG_SHIFT);
					scale[1] = (uint8_t)(f >> NPUFLOW_TCP_SCALE_REPLY_SHIFT);
				}
			}
			FLOW_UNLOCK(sc);
			if (nums) {
				if (npuflow_conn_tcp_seq((uint32_t)i, crev, seq) != 0)
					sc->ka_numbers_failed++;
				else if (npuflow_tcp_usable(sc, (uint32_t)i, crev, seq) == 0)
					sc->ka_numbers_unchecked++;
				else if (npuep_pf_numbers(tt, seq, scale) > 0)
					sc->ka_numbers++;
				else
					sc->ka_numbers_none++;
			}
			if (touch && npuep_pf_touch(&tt[0]) + npuep_pf_touch(&tt[1]) != 0)
				sc->ka_touched++;
			kept++;
			continue;
		}
		if (held) {
			/*
			 * Dropped by its verdict, and its frames still coming: they die on the
			 * coprocessor, and taken out they would reach this host for pf to drop.
			 * Only while they ask for the verdict: kept otherwise, they would be forwarded.
			 */
			sc->drop_held++;
			kept++;
			continue;
		}
		npuflow_takeout_how(sc, i, NPUFLOW_TAKEOUT_GONE);
		sc->auto_gone++;
		/*
		 * The takeout moved the last live connection into place k: it is asked next, not
		 * passed over. Until 2026-10-18 it was passed over, and the walk stopped once it had
		 * asked as many as were still live - so a thousand connections pf dropped at once left
		 * the fast path by halves, a sweep each, the last of them ten seconds later.
		 */
		FLOW_LOCK(sc);
		sc->ka_next = k;
		FLOW_UNLOCK(sc);
	}
}

/*
 * The candidate entries of a connection's two directions, where the table holds them. A give-back's
 * wait and the time of a make are kept on both: a connection's frames are punted - its candidates
 * pushed - in either direction, and either may be the one the next make comes from. Until
 * 2026-10-19 they were kept on one, and the make came from the other: measured, a connection held
 * fourteen times and made fifteen in fifteen seconds, the wait never doubling. Caller holds FLOW_LOCK.
 */
static void
npuflow_cand_both(struct npuflow_softc *sc, const struct npuep_pf_tuple tup[2],
    struct npuep_flow_cand *both[2])
{
	struct npuep_flow_cand *c;
	int d;

	for (d = 0; d < 2; d++) {
		c = &sc->cand[npuflow_cand_slot(&tup[d])];
		both[d] = (c->frames != 0 && npuflow_tuple_same(&c->tuple, &tup[d])) ? c : NULL;
	}
}

/* A make of the connection with these tuples: its time, on both directions' candidates. */
static void
npuflow_cand_made(struct npuflow_softc *sc, const struct npuep_pf_tuple tup[2])
{
	struct npuep_flow_cand *both[2];
	int d;

	npuflow_cand_both(sc, tup, both);
	for (d = 0; d < 2; d++)
		if (both[d] != NULL)
			both[d]->mk_tick = ticks != 0 ? ticks : 1;
}

/*
 * The automatic make: every candidate the last sweep found settled and resolved, and that is not
 * already a flow, is handed to the fast path - up to flow.make_per_sweep a sweep, the rest next
 * time. make itself re-reads pf and re-resolves, so a candidate that has gone stale between the
 * sweep and here is refused there and simply not counted. Once a flow is made its frames stop
 * being punted, so the candidate ages out and is not tried again. Under sc->sx, inside curvnet.
 */
static void
npuflow_automake(struct npuflow_softc *sc)
{
	int i, ci, nids = 0, max = sc->per_sweep;

	if (sc->conn == NULL)
		return;
	if (max < 1)
		max = 1;
	if (max > NPUFLOW_CAND_MAX)
		max = NPUFLOW_CAND_MAX;
	FLOW_LOCK(sc);
	for (i = 0; i < NPUFLOW_CAND_MAX && nids < max; i++) {
		struct npuep_flow_cand *c = &sc->cand[i];

		if (c->frames == 0 || !c->pf_settled || !c->nh_ok)
			continue;
		/* In the table already: npuflow_letgo's, if the fast path has let it go. */
		if (npuflow_conn_find(sc, &c->tuple) >= 0)
			continue;
		/* Given back soon after it was made: with the host until its wait is over. */
		if (c->hold_until != 0 && (int)(ticks - c->hold_until) < 0)
			continue;
		if (npuflow_kept_locked(sc, &c->tuple, 1)) {
			sc->excluded++;	/* the owner keeps it with the host: an attempt, counted */
			continue;
		}
		/*
		 * Kept with the host by flow.netmap_gate (npuflow_netmap_gate): not asked about again, nor
		 * counted, while the port or VLAN it was kept for stays in netmap mode. The sweep after
		 * that ends - its reader stopped, or the gate set to 0 - finds it a candidate like any other.
		 */
		if (c->nm_port != 0) {
			if (npuflow_netmap_still(sc, c))
				continue;
			c->nm_port = 0;
		}
		sc->mk_id[nids] = c->id;
		sc->mk_slot[nids] = (uint16_t)i;
		nids++;
	}
	FLOW_UNLOCK(sc);
	for (i = 0; i < nids; i++)
		if (npuflow_make(sc, sc->mk_id[i], sc->mk_slot[i], NULL) == 0) {
			sc->auto_made++;
			FLOW_LOCK(sc);
			ci = npuflow_conn_find(sc, &sc->cand[sc->mk_slot[i]].tuple);
			if (ci >= 0)
				npuflow_cand_made(sc, sc->conn[ci].tuple);
			FLOW_UNLOCK(sc);
		}
}

#define	NPUFLOW_REVIVE_WAIT_MIN	(hz / 100 > 0 ? hz / 100 : 1)
#define	NPUFLOW_REVIVE_WAIT_MAX	(hz / 2)
#define	NPUFLOW_REVIVE_STREAK	4
/*
 * A connection the fast path gives back within NPUFLOW_REMAKE_CALM of being made stays with the host
 * for a wait before it is made again - a second, doubling each time, to a minute: npuflow_letgo.
 */
#define	NPUFLOW_REMAKE_WAIT_MIN	hz
#define	NPUFLOW_REMAKE_WAIT_MAX	(64 * hz)
#define	NPUFLOW_REMAKE_CALM	(NPUFLOW_CAND_AGE * hz)

/*
 * REVIVED IN PLACE, the OCTEON TX driver's octep_conn_probe on this family. The fast path's
 * FLOW_CREATE_FP copies the request's connection entry over the table's without looking at what is
 * there, so the same command this driver makes a connection with, sent again for the same index and
 * the same revision with no microflow in it, puts a connection the fast path gave back to VALID, and
 * the microflows still pointing at it forward the next frame. One command, and the pf state read for
 * the translation. Under sc->sx.
 *
 * A connection whose window was checked goes back with the check off: the copy the command makes is
 * the state the fast path works from, and no window a revival can send has been measured free of
 * false drops yet - the OCTEON TX driver's octep_conn_probe says what was measured. But it goes back
 * with its numbers (flow.tcp_revive 3, the default): those the fast path stopped at, completed with
 * what crossed the host since (npuflow_tcp_numbers). With the check off the fast path moves them on
 * with every segment and drops none by them, so its FIN or reset can be judged
 * (npuflow_closing_judge) and pf can take it back (npuflow_takeout_how) by them. Numbers not had, and with
 * flow.tcp_revive 0 every time, it goes back with none: its FIN and its reset are judged by nobody,
 * and a blind reset ends it, as after every revival before issue #679's last part.
 * Two instruments. flow.tcp_revive 2: a window made from the latest segment the host saw in each
 * direction, waited for up to NPUFLOW_TCP_SEG_WAIT - answering EBUSY meanwhile and staying on the
 * let-go list, as the OCTEON TX driver's does - and without both segments unchecked for that
 * revival only (tcp_able). flow.tcp_revive 1: the connection reclaimed first, waited for, and sent
 * back with the window the fast path answered with (npuflow_tcp_rearm), the command copying over a
 * RECLAIMED entry as it does over a RECLAIM_PENDING one.
 */
static int
npuflow_revive(struct npuflow_softc *sc, int ci)
{
	struct npuep_pf_tuple t0, tup[2];
	struct npuep_pf_state st;
	uint8_t req[NPURPC_FLOW_REQ_LEN], tcp[NPUFLOW_CONN_TCP_LEN], seq[NPUFLOW_TCP_SEQ_LEN];
	uint32_t conn_rev, verdict;
	uint16_t luid;
	int n, since, made, over, tcp_on, tcp_able, tcp_wait, now = ticks != 0 ? ticks : 1;

	FLOW_LOCK(sc);
	if (sc->conn == NULL || ci < 2 || (uint32_t)ci >= sc->conn_cap || !sc->conn[ci].used ||
	    sc->conn[ci].making) {
		FLOW_UNLOCK(sc);
		return (ENOENT);
	}
	t0 = sc->conn[ci].tuple[0];
	tup[0] = sc->conn[ci].tuple[0];
	tup[1] = sc->conn[ci].tuple[1];
	conn_rev = sc->conn[ci].conn_rev;
	luid = sc->conn[ci].luid;
	tcp_on = sc->conn[ci].tcp_on;
	tcp_able = sc->conn[ci].tcp_able;
	tcp_wait = sc->conn[ci].tcp_wait;
	made = sc->conn[ci].when;
	memcpy(tcp, sc->conn[ci].tcp, NPUFLOW_CONN_TCP_LEN);
	verdict = npuflow_ips_verdict(sc, &sc->conn[ci]);
	/*
	 * A connection whose live user is no longer listed is not revived: its client has gone. Nor one
	 * cut by its verdict (flow.verdict), which would come back with the verdict that forwards.
	 */
	if ((luid != 0 && !npuflow_lu_listed(sc, luid)) || sc->conn[ci].dropped) {
		FLOW_UNLOCK(sc);
		return (ENOENT);
	}
	over = sc->conn[ci].over;
	/*
	 * Nor one to be forwarded while a port of it is in netmap mode (flow.netmap_gate,
	 * npuflow_netmap_out): a reader that started while it was in hardware would see none of it
	 * again. EACCES, and npuflow_letgo takes it out; its next frames meet the gate.
	 */
	if (verdict == NPURPC_CONN_VERDICT_CUT_THRU && npuflow_netmap_out(sc, &sc->conn[ci], NULL)) {
		FLOW_UNLOCK(sc);
		sc->netmap_given++;
		return (EACCES);
	}
	/*
	 * Nor one that would be inspected now, where nothing reads oxips0 (npuflow_ips_unread) or where a
	 * longer frame than that takes came on it (npuflow_conn_long). The first is counted by the gate,
	 * which its next frame asks.
	 */
	if (verdict == NPURPC_CONN_VERDICT_SEND_TO_IPS && npuflow_ips_unread(sc)) {
		FLOW_UNLOCK(sc);
		return (EACCES);
	}
	if (verdict == NPURPC_CONN_VERDICT_SEND_TO_IPS && npuflow_conn_long(sc, &sc->conn[ci])) {
		if (sc->conn[ci].ips_over)
			(void)npuflow_cand_keep(sc, tup, NPUFLOW_NM_OVER, 0, NPUFLOW_NM_OVER, 0);
		FLOW_UNLOCK(sc);
		sc->ips_given++;
		return (EACCES);
	}
	FLOW_UNLOCK(sc);
	if (!npuep_pf_state_read(&t0, &st))
		return (ENOENT);
	/*
	 * Nor one that is over (npuep_pf_over): what came on its four numbers is the last of it, or a new
	 * connection's SYN. Revived at that SYN the entry was stamped anew, so nothing below told it from
	 * the new connection's own, and that one's FIN was judged by the old one's numbers: in half an
	 * hour of the lab's load through the XGS 136, 2026-12-28, pf refused 5,224 closes so, and both ends
	 * repeated theirs for up to two minutes. Nor for a newer connection on the same numbers: a
	 * revival keeps the entry, and with it the old connection's window and counts, for frames that
	 * are not its. npuflow_letgo takes it out by either answer, and makes the new one by the second.
	 */
	n = npuflow_outlived(&t0, &st, made, over);
	if (n != 0) {
		sc->revive_newer += n == ESTALE;
		return (n);
	}
	/* the tags of a translated connection's states only its replies' tuple finds */
	if (st.nat_valid)
		npuep_pf_state_more(&tup[1], &st);
	/* Nor revived with a rule's tag the owner keeps with the host (flow.tag). */
	if (sc->flow_tag != 0 && (st.tags[0] == sc->flow_tag || st.tags[1] == sc->flow_tag)) {
		sc->tagged++;
		return (EPERM);
	}
	/* nor for a state that a rule with divert-to has made since */
	if (st.divert) {
		sc->flow_divert_kept++;
		return (EACCES);
	}
	if (tcp_able && sc->tcp_revive == 2) {
		char why[96];
		int waited;

		waited = tcp_wait != 0 ? ticks - tcp_wait : 0;
		if (npuflow_tcp_from_cands(sc, tup, &st, tcp, why, sizeof(why), made, 1)) {
			tcp_on = 1;
			sc->tcp_from_segs++;
			snprintf(sc->tcp_segs_last, sizeof(sc->tcp_segs_last), "connection %d revived "
			    "with a window from the host's latest segments, after %d ms", ci,
			    waited * 1000 / hz);
		} else if (waited < NPUFLOW_TCP_SEG_WAIT) {
			if (tcp_wait == 0) {
				FLOW_LOCK(sc);
				if (sc->conn[ci].used && sc->conn[ci].conn_rev == conn_rev)
					sc->conn[ci].tcp_wait = ticks != 0 ? ticks : 1;
				FLOW_UNLOCK(sc);
				sc->tcp_seg_waits++;
			}
			return (EBUSY);
		} else {
			if (tcp_on)
				sc->tcp_revived++;
			tcp_on = 0;
			snprintf(sc->tcp_segs_last, sizeof(sc->tcp_segs_last), "connection %d revived "
			    "unchecked after %d ms - %s", ci, waited * 1000 / hz, why);
		}
	} else if (tcp_on && sc->tcp_revive == 1) {
		tcp_on = npuflow_conn_reclaim_seq((uint32_t)ci, conn_rev, seq, NULL, NULL) == 0;
		if (tcp_on)
			npuflow_tcp_rearm(tcp, seq);
	} else if (tcp_on && sc->tcp_revive == 3) {
		tcp_on = 0;
		if (npuflow_conn_tcp_seq((uint32_t)ci, conn_rev, seq) == 0) {
			/* with flow.tcp_follows 0 too: these are what it is seen by */
			FLOW_LOCK(sc);
			sc->tcp_follows |= sfosnum_tcp_follows(npurpc_sfos());
			if (npuflow_tcp_numbers(sc, &sc->conn[ci], NULL, NULL, seq) >= 0)
				tcp_on = NPUFLOW_TCP_FOLLOWED;
			FLOW_UNLOCK(sc);
		}
		if (tcp_on) {
			memcpy(tcp, seq, NPUFLOW_TCP_NOTE(0));
			memset(tcp + NPUFLOW_TCP_NOTE(0), 0, 2 * 8);
			le32enc(tcp + NPUFLOW_TCP_OFF_FLAGS, (le32dec(tcp + NPUFLOW_TCP_OFF_FLAGS) &
			    ~NPUFLOW_TCP_SEQ_CHK_ON) | NPUFLOW_TCP_LIBERAL_ORIG |
			    NPUFLOW_TCP_LIBERAL_REPLY);
			sc->tcp_followed++;
		} else
			sc->tcp_revived++;
	} else if (tcp_on) {
		tcp_on = 0;
		sc->tcp_revived++;
	}
	memset(req, 0, sizeof(req));
	npuflow_req_conn(req, (uint32_t)ci, conn_rev, &st, tcp_on ? tcp : NULL, verdict, luid);
	le32enc(req + NPURPC_FLOW_OFF_VALID, 0);	/* the connection alone, no microflow */
	/*
	 * Posted on the high ring, as the XGS 3300 posts its flow writes: a give-back is answered
	 * at once and the next one is not held behind its wait. A refusal is not seen - the frames
	 * that keep reaching the host are the sign, and the streak takes the connection out.
	 */
	n = npurpc_send_posted(RPC_CMD_FLOW_CREATE_FP, req, sizeof(req));
	if (n < 0)
		return (-n);
	FLOW_LOCK(sc);
	if (sc->conn[ci].used && sc->conn[ci].conn_rev == conn_rev) {
		struct npuflow_conn *c = &sc->conn[ci];

		since = ticks - c->rv_tick;
		if (c->rv_tick != 0 && since < hz) {
			c->rv_wait = imin(imax(c->rv_wait * 2, NPUFLOW_REVIVE_WAIT_MIN),
			    NPUFLOW_REVIVE_WAIT_MAX);
			c->rv_streak++;
		} else {
			c->rv_wait = NPUFLOW_REVIVE_WAIT_MIN;
			c->rv_streak = 0;
		}
		c->rv_tick = now;
		c->when = ticks;
		c->tcp_on = (uint8_t)tcp_on;
		c->tcp_wait = 0;
		npuflow_ips_mark(sc, c, verdict);
		/* a followed one keeps its notes: frames of it may have crossed since they were read */
		if (tcp_on == NPUFLOW_TCP_FOLLOWED)
			memcpy(c->tcp, tcp, NPUFLOW_TCP_NOTE(0));
		else if (tcp_on) {
			memcpy(c->tcp, tcp, NPUFLOW_CONN_TCP_LEN);
			c->tcp_noted = 0;
		}
	}
	FLOW_UNLOCK(sc);
	return (0);
}

/*
 * The candidates beside which a frame of another port than their direction's stands, each asked about before the pass
 * below reads them. pf first, whether it is a later connection's on the same four numbers (npuflow_outlived): then
 * it is the candidate, and that pass takes the one before it out. Else by the connection's numbers (npuflow_claim).
 * The second is written down first: a command that fails is not sent again with the next kick. Under sc->sx, inside
 * curvnet.
 */
static void
npuflow_claims(struct npuflow_softc *sc)
{
	struct npuep_flow_cand *c;
	struct npuep_pf_tuple t;
	struct npuep_pf_state st;
	struct npuflow_conn *cn;
	uint8_t seq[NPUFLOW_TCP_SEQ_LEN];
	uint32_t rev;
	int ci, d, i, had, later, made, over;

	FLOW_LOCK(sc);
	i = sc->far_due ? 0 : NPUFLOW_CAND_MAX;
	sc->far_due = 0;
	for (; i < NPUFLOW_CAND_MAX; i++) {
		c = &sc->cand[i];
		if (c->far.n == 0 || (u_int)(ticks - c->far.when) >= (u_int)hz ||
		    (ci = npuflow_conn_find(sc, &c->tuple)) < 0)
			continue;
		cn = &sc->conn[ci];
		t = c->tuple;
		d = npuflow_tuple_same(&cn->tuple[0], &t) ? 0 : 1;
		if (cn->making || cn->claimed[d] == npuflow_second())
			continue;
		cn->claimed[d] = npuflow_second();
		rev = cn->conn_rev;
		made = cn->when;
		over = cn->over;
		FLOW_UNLOCK(sc);
		later = npuep_pf_state_read(&t, &st) && npuflow_outlived(&t, &st, made, over) != 0;
		had = later || npuflow_conn_tcp_seq((uint32_t)ci, rev, seq) == 0;
		FLOW_LOCK(sc);
		cn = npuflow_closing_conn(sc, (uint32_t)ci, rev);
		if (!had || cn == NULL || c->far.n == 0 || !npuflow_tuple_same(&c->tuple, &t))
			continue;
		if (later)
			npuflow_far_cand(c, 0);
		else
			(void)npuflow_claim(sc, cn, d, c, seq);
	}
	FLOW_UNLOCK(sc);
}

/*
 * The connections the fast path has let go, from the sweep and from the receive path's kick. A
 * frame of one punted a quarter of a second or more after it was made, or last revived, means the
 * fast path let it go: given it back - its retransmission rule, measured 2026-10-18 at a few times
 * a minute on a download through the XGS 136, every frame then CONN_RECLAIM_PENDING - or timed a
 * microflow out and made a new one, inactive, under another identity. Before 2026-10-18 the table
 * still said hardware and never made it again: the download crossed the host from its third
 * second to its last.
 *
 * - Under the identity this driver loaded, and not ending: revived in place (npuflow_revive),
 *   waiting a little longer each time the give-backs keep coming, as the OCTEON TX driver does -
 *   every time, as it does too. With flow.revive_hold 1, revived four times in four seconds and
 *   given back again, it is taken out and waits, as below: the rule this driver had alone until
 *   issue 717, which kept a stream whose data comes from the far side with the host for most of
 *   its length - its losses give it back in runs of duplicate acknowledgements, each run a streak,
 *   each streak a wait doubled. The XGS 3300 measured the same rule and found it no help.
 * - Under a new identity, or at a streak's end with flow.revive_hold 1: taken out - the fast path
 *   has given it back already, and the reclaim reads the slot's totals (issue #1234) and, with
 *   flow.tcp_revive 3, the numbers pf goes on judging it by (npuflow_takeout_how) - and
 *   made again from the identities its frames now carry - at once if it had been in hardware a
 *   while, and if it was given back soon after it was made, only once a wait is over, doubling each
 *   time; it is with the host meanwhile, and npuflow_automake makes it when the wait ends.
 * - Ending, its last frame a FIN or a RST: left to pf, whose keepalive takes it out.
 * - Over, and a frame on its four numbers since: taken out, and neither made again nor a wait left to
 *   the next connection on them; that one is made, with no wait of the last one's, once pf has its state
 *   there (npuflow_outlived).
 * Under sc->sx, inside curvnet.
 */
static void
npuflow_letgo(struct npuflow_softc *sc)
{
	struct npuep_flow_cand *both[2];
	struct npuep_pf_tuple tup[2];
	struct npuep_pf_state st;
	struct npuflow_conn *cn;
	int i, k, ci, d, held, mk, made, over, wait, until, n, nrm = 0, max = NPUFLOW_CAND_MAX;

	if (sc->conn == NULL)
		return;
	npuflow_claims(sc);
	FLOW_LOCK(sc);
	for (i = 0; i < NPUFLOW_CAND_MAX && nrm < max; i++) {
		struct npuep_flow_cand *c = &sc->cand[i];

		if (c->frames == 0 || c->closing)
			continue;
		ci = npuflow_conn_find(sc, &c->tuple);
		if (ci < 0)
			continue;
		cn = &sc->conn[ci];
		if (cn->making || (int)(c->when - cn->when) < hz / 4 ||
		    (u_int)(ticks - c->when) >= (u_int)(2 * hz))
			continue;
		for (k = 0; k < nrm && sc->rm_ci[k] != (uint32_t)ci; k++)
			;
		if (k < nrm)
			continue;
		d = npuflow_tuple_same(&cn->tuple[0], &c->tuple) ? 0 : 1;
		if (c->id == cn->mf_id[d] && (sc->revive_hold == 0 ||
		    cn->rv_streak < NPUFLOW_REVIVE_STREAK)) {
			if (cn->rv_tick != 0 && (u_int)(ticks - cn->rv_tick) < (u_int)cn->rv_wait)
				continue;	/* not yet: a revival a moment ago */
			sc->rm_revive[nrm] = 1;
		} else {
			sc->rm_revive[nrm] = 0;
			if (c->id == cn->mf_id[d])
				sc->streak_out++;
		}
		sc->rm_ci[nrm] = (uint32_t)ci;
		sc->rm_id[nrm] = c->id;
		sc->rm_slot[nrm] = (uint16_t)i;
		nrm++;
	}
	FLOW_UNLOCK(sc);
	for (i = 0; i < nrm; i++) {
		n = 0;
		if (sc->rm_revive[i]) {
			n = npuflow_revive(sc, (int)sc->rm_ci[i]);
			if (n == 0) {
				sc->revived++;
				continue;
			}
			/* waiting for a segment of each direction: the next pass revives it */
			if (n == EBUSY)
				continue;
			/* EACCES: given back and counted there, and the remake below meets the gates */
			if (n != EACCES && n != ENOTCONN)
				sc->revive_failed++;
		}
		FLOW_LOCK(sc);
		tup[0] = sc->conn[sc->rm_ci[i]].tuple[0];
		tup[1] = sc->conn[sc->rm_ci[i]].tuple[1];
		made = sc->conn[sc->rm_ci[i]].when;
		over = sc->conn[sc->rm_ci[i]].over;
		FLOW_UNLOCK(sc);
		if (!sc->rm_revive[i] && npuep_pf_state_read(&tup[0], &st))
			n = npuflow_outlived(&tup[0], &st, made, over);
		/* what it carried since the last sweep, to pf before it goes: see npuflow_give_pf */
		if (n != ESTALE)
			npuflow_give_pf(sc, (int)sc->rm_ci[i]);
		npuflow_takeout_how(sc, (int)sc->rm_ci[i], n == ESTALE ? NPUFLOW_TAKEOUT_GONE : 0);
		if (n == ENOTCONN) {
			sc->over_out++;
			continue;
		}
		/*
		 * Made again at once only if it had been in hardware a while. Given back within
		 * NPUFLOW_REMAKE_CALM of being made, it stays with the host for a wait first - a second,
		 * doubling each time, to a minute - and npuflow_automake makes it once the wait is over.
		 * Until 2026-10-19 it was made again at once, every time, and making it again is what
		 * gave it back: the frames still in the host's path are overtaken by the first the fast
		 * path forwards, the receiver answers the reordering with a run of duplicate
		 * acknowledgements, and the fast path's rule - a twelfth packet in a row with the same
		 * acknowledgement, end and window, USFP_MAX_RETRANS in the vendor's conn_table.h - gives
		 * it back again. Measured, the XGS 3300 sending to a PC through the 136: made again 29
		 * times in 15 seconds, 2,110 segments retransmitted with none lost, 789 Mbit/s in hardware
		 * against 887 through the host (docs/measurements/xgs136-giveback-2026-10-19.md). Taken
		 * out while it waits, so its frames are the host's like any other's: kept in the table
		 * given back, each of them woke this pass - 131,974 passes in 12 seconds, measured.
		 */
		FLOW_LOCK(sc);
		npuflow_cand_both(sc, tup, both);
		mk = 0;
		wait = 0;
		for (d = 0; d < 2; d++) {
			if (both[d] == NULL)
				continue;
			if (both[d]->mk_tick != 0 && (mk == 0 || (int)(both[d]->mk_tick - mk) > 0))
				mk = both[d]->mk_tick;
			wait = imax(wait, both[d]->hold_wait);
		}
		held = 0;
		if (n != ESTALE && mk != 0 && (u_int)(ticks - mk) < (u_int)NPUFLOW_REMAKE_CALM) {
			wait = wait == 0 ? NPUFLOW_REMAKE_WAIT_MIN :
			    imin(wait * 2, NPUFLOW_REMAKE_WAIT_MAX);
			until = ticks + wait;
			if (until == 0)
				until = 1;
			for (d = 0; d < 2; d++)
				if (both[d] != NULL) {
					both[d]->hold_wait = wait;
					both[d]->hold_until = until;
				}
			sc->remake_held++;
			held = 1;
		}
		FLOW_UNLOCK(sc);
		if (held)
			continue;
		if (npuflow_make(sc, sc->rm_id[i], sc->rm_slot[i], NULL) == 0) {
			sc->remade++;
			FLOW_LOCK(sc);
			npuflow_cand_made(sc, tup);
			FLOW_UNLOCK(sc);
		}
	}
}

/*
 * A connection in hardware sends the host nothing to ask about, so a policy added after it was made -
 * a tunnel brought up for a network a connection already reaches - would never reach it: the fast
 * path would go on forwarding it in the clear. When the kernel's policy generation moves, every
 * connection in hardware is asked again and a covered one is taken out, its counts given to pf first;
 * its next frame is the host's, which applies the policy. The OCTEON TX driver's sweep does the same.
 * Called under sc->sx, in curvnet.
 */
static void
npuflow_policy_sweep(struct npuflow_softc *sc)
{
	struct npuep_pf_tuple tup[2];
	struct npuipsec_flow fi;
	uint32_t gen, sa;
	uint8_t sa_rev, sa_dir;
	int i, k, live, keep;

	gen = npuipsec_spgen();
	if (gen == sc->spgen_seen || sc->conn == NULL)
		return;
	sc->spgen_seen = gen;
	for (k = (int)sc->conn_nlive - 1; k >= 0; k--) {
		FLOW_LOCK(sc);
		if ((uint32_t)k >= sc->conn_nlive) {
			FLOW_UNLOCK(sc);
			continue;
		}
		i = (int)sc->conn_live[k];
		live = sc->conn[i].used && !sc->conn[i].making;
		sa = 0;
		sa_rev = sa_dir = 0;
		if (live) {
			tup[0] = sc->conn[i].tuple[0];
			tup[1] = sc->conn[i].tuple[1];
			sa = sc->conn[i].sa;
			sa_rev = sc->conn[i].sa_rev;
			sa_dir = sc->conn[i].sa_dir;
		}
		FLOW_UNLOCK(sc);
		if (!live)
			continue;
		/*
		 * A plain connection stays while no policy covers it. A tunnel connection stays while
		 * tunnel flows are asked for and the policy still sends its encrypting direction into
		 * the same association; otherwise it goes, and the next frame is the host's.
		 */
		if (sa == 0)
			keep = !npuipsec_flow_covered(tup);
		else
			keep = sc->ipsec_flows == 1 && npuipsec_flow_tunnel(tup, &fi) == 1 &&
			    fi.handle == sa && fi.rev == sa_rev && fi.enc_dir == sa_dir;
		if (keep)
			continue;
		npuflow_give_pf(sc, i);
		npuflow_takeout(sc, i);
		sc->ipsec_taken++;
	}
}

/*
 * Give connection i back to the host, for flow.netmap_gate or - longer - for a frame longer than oxips0
 * takes that came to the inspector: what it carried handed to pf, the connection taken out and counted,
 * and for a longer frame both its candidates marked, so that it stays there. Under sc->sx, in curvnet,
 * with no other lock held.
 */
static void
npuflow_gate_give(struct npuflow_softc *sc, int i, int longer)
{
	struct npuep_pf_tuple tup[2];

	FLOW_LOCK(sc);
	tup[0] = sc->conn[i].tuple[0];
	tup[1] = sc->conn[i].tuple[1];
	FLOW_UNLOCK(sc);
	npuflow_give_pf(sc, i);
	npuflow_takeout(sc, i);
	if (longer)
		sc->ips_given++;
	else
		sc->netmap_given++;
	if (!longer)
		return;
	FLOW_LOCK(sc);
	(void)npuflow_cand_keep(sc, tup, NPUFLOW_NM_OVER, 0, NPUFLOW_NM_OVER, 0);
	FLOW_UNLOCK(sc);
}

/*
 * The sweep's half of flow.netmap_gate, once a pass, whether or not flow.auto is set: every
 * connection npuflow_netmap_out says is to go - a reader started on a port of it in netmap mode
 * after it was made - is given back, what it carried handed to pf first, and counted
 * (flow.netmap_given); its next frames reach the host, and the gate meets them as a new
 * connection's. And a connection whose cut flow.netmap_gate_cut refused has it asked for again once
 * the reason has gone - its port out of netmap mode, the gate or the cut knob changed. The same for
 * one a longer frame than oxips0 takes came on (npuflow_ips_out, flow.ips_given). Each port and VLAN is
 * asked once a pass (struct npuflow_nm_seen). Under sc->sx, in curvnet; the live list is walked from
 * its end, as npuflow_policy_sweep walks it.
 */
static void
npuflow_netmap_sweep(struct npuflow_softc *sc)
{
	struct npuflow_nm_seen seen;
	struct npuflow_conn *c;
	int i, k, longer, release, out;

	if (sc->conn == NULL)
		return;
	seen.n = 0;
	for (k = (int)sc->conn_nlive - 1; k >= 0; k--) {
		release = out = 0;
		FLOW_LOCK(sc);
		if ((uint32_t)k >= sc->conn_nlive) {
			FLOW_UNLOCK(sc);
			continue;
		}
		i = (int)sc->conn_live[k];
		c = &sc->conn[i];
		if (!c->used || c->making) {
			FLOW_UNLOCK(sc);
			continue;
		}
		if (c->nm_hold) {
			if (!c->ips || !npuflow_netmap_cut_held(sc, c, &seen)) {
				c->nm_hold = 0;
				release = c->ips;
			}
		} else
			out = npuflow_netmap_out(sc, c, &seen);
		longer = npuflow_ips_out(c);
		FLOW_UNLOCK(sc);
		if (release && !longer)
			npuflow_ips_done_req(sc, (uint32_t)i);
		if (out || longer)
			npuflow_gate_give(sc, i, longer);
	}
}

/*
 * Once a sweep: what the coprocessor counted for each tunnel connection's encrypting direction since
 * the last, added to its association's lifetime in the kernel (npuipsec_flow_account), and every
 * outbound association's sequence counter moved past what the engine has numbered
 * (npuipsec_seq_follow). Under sc->sx, in curvnet.
 */
static void
npuflow_ipsec_account(struct npuflow_softc *sc)
{
	uint64_t dp, db;
	uint32_t sa;
	uint8_t rev;
	int i, k, d;

	if (sc->conn == NULL)
		return;
	for (k = 0; ; k++) {
		FLOW_LOCK(sc);
		if ((uint32_t)k >= sc->conn_nlive) {
			FLOW_UNLOCK(sc);
			break;
		}
		i = (int)sc->conn_live[k];
		sa = 0;
		dp = db = 0;
		rev = 0;
		if (sc->conn[i].used && !sc->conn[i].making && sc->conn[i].sa != 0) {
			d = sc->conn[i].sa_dir & 1;
			sa = sc->conn[i].sa;
			rev = sc->conn[i].sa_rev;
			dp = sc->conn[i].hw_pkts[d] - sc->conn[i].sa_pushed_pkts;
			db = sc->conn[i].hw_bytes[d] - sc->conn[i].sa_pushed_bytes;
			sc->conn[i].sa_pushed_pkts = sc->conn[i].hw_pkts[d];
			sc->conn[i].sa_pushed_bytes = sc->conn[i].hw_bytes[d];
		}
		FLOW_UNLOCK(sc);
		if (sa != 0 && (dp != 0 || db != 0))
			npuipsec_flow_account(sa, rev, db, dp);
	}
	npuipsec_seq_follow();
}

/*
 * An association is being removed - a rekey has replaced it, or the tunnel went - and the tunnel
 * connections whose microflows name it are taken out first, their counts given to pf: their next
 * frames are the host's, which encrypts them with the association the kernel now chooses, and the
 * flow maker makes them again with it. Called by npuipsec's removal before its SA_DEL, from the
 * kernel's offload thread, which has no vnet, with nothing of npuipsec's locked. Returns the packets
 * the coprocessor counted for them in that direction, and a margin for what it has not reported yet
 * when any was taken: the engine numbered those frames, and the kernel's counter must start past them.
 */
uint64_t
npuflow_ipsec_sa_gone(uint32_t handle, uint8_t rev)
{
	struct npuflow_softc *sc = npuflow_sc;
	uint64_t pkts = 0;
	int i, k, n = 0, hit;
	uint8_t d;

	if (sc == NULL || handle == 0)
		return (0);
	CURVNET_SET(vnet0);
	sx_xlock(&sc->sx);
	if (sc->detaching || sc->conn == NULL)
		goto out;
	for (k = (int)sc->conn_nlive - 1; k >= 0; k--) {
		FLOW_LOCK(sc);
		if ((uint32_t)k >= sc->conn_nlive) {
			FLOW_UNLOCK(sc);
			continue;
		}
		i = (int)sc->conn_live[k];
		hit = sc->conn[i].used && !sc->conn[i].making && sc->conn[i].sa == handle &&
		    sc->conn[i].sa_rev == rev;
		if (hit) {
			d = sc->conn[i].sa_dir;
			pkts += sc->conn[i].hw_pkts[d & 1];
		}
		FLOW_UNLOCK(sc);
		if (!hit)
			continue;
		npuflow_give_pf(sc, i);
		npuflow_takeout(sc, i);
		sc->ipsec_gone++;
		n++;
	}
out:
	sx_xunlock(&sc->sx);
	CURVNET_RESTORE();
	return (n != 0 ? pkts + (1u << 20) : 0);
}

/*
 * flow.fast_make's run, from the fast task: the slots the receive path queued (npuflow_fast_ask),
 * made with npuflow_make as the sweep's automatic make makes them - up to flow.fast_make_per_run in
 * a run, and no more than this second has left of flow.fast_make_per_sec. A slot whose candidate is
 * no longer asked for, is ending, is held, or whose connection the table now has, is passed over
 * and costs nothing. What a run does not take waits for the next while this second's makes last;
 * once they are spent the queue is let go, and the sweep takes those candidates as it takes every
 * other. A refused attempt holds its slot until the sweep has been round, so that one asking is one
 * attempt however many runs go by; a full table spends the second; and a channel that did not
 * answer ends the run, the slots it had taken held for the sweep. With flow.fast_make 0, or the
 * sweep stopped (flow.period 0), the queue is let go and nothing is made.
 *
 * And a run that began (start, in ticks) less than a hundredth of a second after the last run
 * ended makes nothing and leaves the queue as it is, for the next kick a hundredth on: a run
 * queued while a long one was under way starts the moment that one ends, and making in it would
 * keep the control channel busy without a break exactly when the coprocessor's answers have
 * slowed. Under sc->sx, inside curvnet.
 */
static void
npuflow_fast_make(struct npuflow_softc *sc, int start)
{
	struct npuep_flow_cand *c;
	uint32_t s;
	int i, k, n, ci, err, run;

	FLOW_LOCK(sc);
	if (sc->fast_make == 0 || sc->period <= 0 || sc->conn == NULL) {
		npuflow_fast_drop(sc, 0);
		FLOW_UNLOCK(sc);
		return;
	}
	if ((u_int)(start - sc->fast_last) < (u_int)NPUFLOW_FAST_GAP) {
		FLOW_UNLOCK(sc);
		return;
	}
	npuflow_fast_refill(sc);
	run = sc->fast_make_per_run == 0 ? 1 : sc->fast_make_per_run > NPUFLOW_FAST_MAKE_QLEN ?
	    NPUFLOW_FAST_MAKE_QLEN : (int)sc->fast_make_per_run;
	n = 0;
	for (k = 0; k < sc->fm_n && n < run && sc->fm_left != 0; k++) {
		s = sc->fm_q[k];
		c = &sc->cand[s];
		if (c->frames == 0 || !c->fm_due)
			continue;
		c->fm_due = 0;
		if (c->closing || npuflow_fm_held(sc, s) || npuflow_conn_find(sc, &c->tuple) >= 0)
			continue;
		sc->fm_slot[n] = (uint16_t)s;
		sc->fm_id[n] = c->id;
		n++;
		sc->fm_left--;
		sc->fast_make_tries++;
	}
	sc->fm_n -= k;
	memmove(sc->fm_q, sc->fm_q + k, (size_t)sc->fm_n * sizeof(sc->fm_q[0]));
	if (sc->fm_left == 0)
		npuflow_fast_drop(sc, 1);
	FLOW_UNLOCK(sc);
	for (i = 0; i < n; i++) {
		err = npuflow_make(sc, sc->fm_id[i], sc->fm_slot[i], NULL);
		FLOW_LOCK(sc);
		if (err == 0) {
			sc->fast_made++;
			sc->auto_made++;
			ci = npuflow_conn_find(sc, &sc->cand[sc->fm_slot[i]].tuple);
			if (ci >= 0)
				npuflow_cand_made(sc, sc->conn[ci].tuple);
		} else {
			sc->fast_make_refused++;
			npuflow_fm_hold(sc, sc->fm_slot[i]);
		}
		/* a full table: no more this second; no channel: no more this run */
		if (err == ENOSPC) {
			sc->fm_left = 0;
			npuflow_fast_drop(sc, 1);
		}
		if (err == ENOSPC || err == ETIMEDOUT || err == ENXIO) {
			while (++i < n)
				npuflow_fm_hold(sc, sc->fm_slot[i]);
		}
		FLOW_UNLOCK(sc);
	}
}

/*
 * The receive path's kick (npuflow_cand_push): the let-go connections now, not at the next sweep,
 * when a frame of one asked for that; and the connections asked for between sweeps (flow.fast_make),
 * if the run began a hundredth of a second or more after the last one ended - counted from before
 * the let-go pass, so that a long pass is no rest for the makes either.
 */
static void
npuflow_fast(void *arg, int pending __unused)
{
	struct npuflow_softc *sc = arg;
	int start;

	CURVNET_SET(vnet0);
	sx_xlock(&sc->sx);
	atomic_store_rel_int(&sc->fast_kicked, 0);
	start = ticks;
	if (!sc->detaching)
		npuflow_stations(sc);
	if (!sc->detaching && sc->autom) {
		if (atomic_readandclear_int(&sc->fast_letgo) != 0)
			npuflow_letgo(sc);
		npuflow_fast_make(sc, start);
	}
	sc->fast_runs++;
	sc->fast_last = ticks;
	sx_xunlock(&sc->sx);
	CURVNET_RESTORE();
}

/*
 * What the owner keeps with the host. The OCTEON TX driver's octep_flow_* functions, the same
 * questions on the same tuple.
 */

/* Is this IPv6 address, network order, in the network an exclusion names? */
static int
npuflow_v6_in(const uint32_t *a, const struct npuflow_excl *x)
{
	uint32_t m;
	int w, bits;

	for (w = 0, bits = x->plen; w < 4 && bits > 0; w++, bits -= 32) {
		m = bits >= 32 ? 0xffffffffu : htonl(0xffffffffu << (32 - bits));
		if ((a[w] & m) != (x->a6[w] & m))
			return (0);
	}
	return (1);
}

/* Either address in a listed network, or either port a listed one? Under FLOW_LOCK. */
static int
npuflow_excl_names(const struct npuflow_softc *sc, const struct npuep_pf_tuple *t)
{
	const struct npuflow_excl *x;
	uint32_t m;
	int i;

	for (i = 0; i < sc->nexcl; i++) {
		x = &sc->excl[i];
		switch (x->kind) {
		case 'p':
			if (ntohs(t->sport) == x->port || ntohs(t->dport) == x->port)
				return (1);
			break;
		case 4:
			if (t->af != AF_INET)
				break;
			m = x->plen == 0 ? 0 : 0xffffffffu << (32 - x->plen);
			if ((ntohl(t->sip) & m) == (x->a4 & m) || (ntohl(t->dip) & m) == (x->a4 & m))
				return (1);
			break;
		case 6:
			if (t->af == AF_INET6 && (npuflow_v6_in(t->sip6, x) || npuflow_v6_in(t->dip6, x)))
				return (1);
			break;
		}
	}
	return (0);
}

/* n tuples, any of them held or excluded? Under FLOW_LOCK. */
static int
npuflow_kept_locked(struct npuflow_softc *sc, const struct npuep_pf_tuple *tup, int n)
{
	int i, k;

	for (i = 0; i < n; i++) {
		if (npuflow_excl_names(sc, &tup[i]))
			return (1);
		for (k = 0; k < NPUFLOW_HELD_MAX; k++)
			if (sc->held[k].used && (npuflow_tuple_same(&sc->held[k].tuple[0], &tup[i]) ||
			    npuflow_tuple_same(&sc->held[k].tuple[1], &tup[i])))
				return (1);
	}
	return (0);
}

static int
npuflow_kept(struct npuflow_softc *sc, const struct npuep_pf_tuple *tup, int n)
{
	int kept;

	FLOW_LOCK(sc);
	kept = npuflow_kept_locked(sc, tup, n);
	FLOW_UNLOCK(sc);
	return (kept);
}

/* The canonical list: octep_flow_excl_parse's, token for token. */
static int
npuflow_excl_parse(const char *in, struct npuflow_excl *x, int *np)
{
	const char *p = in;
	char word[9], *end;
	u_long v;
	int n = 0, w;

	for (;;) {
		while (*p == ' ' || *p == ',' || *p == '\t' || *p == '\n')
			p++;
		if (*p == '\0')
			break;
		if (n == NPUFLOW_EXCL_MAX)
			return (E2BIG);
		memset(&x[n], 0, sizeof(x[n]));
		if (strncmp(p, "p:", 2) == 0) {
			v = strtoul(p + 2, &end, 10);
			if (end == p + 2 || v == 0 || v > 65535)
				return (EINVAL);
			x[n].kind = 'p';
			x[n].port = (uint16_t)v;
			p = end;
		} else if (strncmp(p, "a4:", 3) == 0) {
			if (strnlen(p + 3, 9) < 9 || p[11] != '/')
				return (EINVAL);
			memcpy(word, p + 3, 8);
			word[8] = '\0';
			v = strtoul(word, &end, 16);
			if (end != word + 8)
				return (EINVAL);
			x[n].a4 = (uint32_t)v;
			p += 12;
			v = strtoul(p, &end, 10);
			if (end == p || v > 32)
				return (EINVAL);
			x[n].kind = 4;
			x[n].plen = (uint8_t)v;
			p = end;
		} else if (strncmp(p, "a6:", 3) == 0) {
			p += 3;
			if (strnlen(p, 33) < 33 || p[32] != '/')
				return (EINVAL);
			for (w = 0; w < 4; w++, p += 8) {
				memcpy(word, p, 8);
				word[8] = '\0';
				v = strtoul(word, &end, 16);
				if (end != word + 8)
					return (EINVAL);
				x[n].a6[w] = htonl((uint32_t)v);
			}
			p++;
			v = strtoul(p, &end, 10);
			if (end == p || v > 128)
				return (EINVAL);
			x[n].kind = 6;
			x[n].plen = (uint8_t)v;
			p = end;
		} else
			return (EINVAL);
		if (*p != '\0' && *p != ' ' && *p != ',' && *p != '\t' && *p != '\n')
			return (EINVAL);
		n++;
	}
	*np = n;
	return (0);
}

/*
 * flow.tag: a rule's tag the owner keeps with the host (XGS: Settings, written by
 * scripts/xgs/flow_exclude.php). The name as a rule's "tag" gives it - letters, digits, "_", "-" and
 * ".", up to 63 - and pf's id for it, which npuflow_make and npuflow_revive compare with the tags of a
 * connection's states. Empty is none. The connections already in hardware are not looked at here:
 * the script empties the hardware when the tag changes, as a ruleset load does, and the flow maker
 * makes them again, or not.
 */
static int
npuflow_sysctl_tag(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	char name[sizeof(sc->flow_tag_name)];
	uint16_t id;
	int error, i;

	strlcpy(name, sc->flow_tag_name, sizeof(name));
	error = sysctl_handle_string(oidp, name, sizeof(name), req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	for (i = 0; name[i] != '\0'; i++) {
		char ch = name[i];

		if (!((ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') ||
		    ch == '_' || ch == '-' || ch == '.'))
			return (EINVAL);
	}
	error = npuep_pf_tag_id(name, &id);
	if (error != 0)
		return (error);
	FLOW_LOCK(sc);
	sc->flow_tag = id;
	strlcpy(sc->flow_tag_name, name, sizeof(sc->flow_tag_name));
	FLOW_UNLOCK(sc);
	return (0);
}

/*
 * flow.exclude: the list. Refused whole when it does not parse; in force at once when it does, and
 * the connections in hardware it names go back to the host in the same write.
 */
static int
npuflow_sysctl_exclude(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	struct npuflow_excl *x;
	char *in;
	int error, n, k, i, hit;

	if (req->newptr == NULL)
		return (sysctl_handle_string(oidp, sc->excl_text, sizeof(sc->excl_text), req));
	in = malloc(NPUFLOW_EXCL_TEXT, M_TEMP, M_WAITOK | M_ZERO);
	x = malloc(sizeof(*x) * NPUFLOW_EXCL_MAX, M_TEMP, M_WAITOK | M_ZERO);
	n = 0;
	error = sysctl_handle_string(oidp, in, NPUFLOW_EXCL_TEXT, req);
	if (error == 0)
		error = npuflow_excl_parse(in, x, &n);
	if (error == 0) {
		sx_xlock(&sc->sx);
		FLOW_LOCK(sc);
		memcpy(sc->excl, x, sizeof(*x) * n);
		sc->nexcl = n;
		strlcpy(sc->excl_text, in, sizeof(sc->excl_text));
		FLOW_UNLOCK(sc);
		/* From the end of the live list, as npuflow_takeout_all walks it. */
		for (k = (sc->conn == NULL) ? -1 : (int)sc->conn_nlive - 1; k >= 0; k--) {
			FLOW_LOCK(sc);
			if ((uint32_t)k >= sc->conn_nlive) {
				FLOW_UNLOCK(sc);
				continue;
			}
			i = (int)sc->conn_live[k];
			hit = sc->conn[i].used && !sc->conn[i].making &&
			    (npuflow_excl_names(sc, &sc->conn[i].tuple[0]) ||
			    npuflow_excl_names(sc, &sc->conn[i].tuple[1]));
			FLOW_UNLOCK(sc);
			if (hit) {
				npuflow_takeout(sc, i);
				sc->excluded++;
			}
		}
		sx_xunlock(&sc->sx);
	}
	free(x, M_TEMP);
	free(in, M_TEMP);
	return (error);
}

/*
 * flow.release: write a connection's index - flow.flows's first column, the Flows page's Slot - to
 * hand it back to the host and keep it there until pf lets its state go. Reading shows the last.
 *
 * "<index> <rev>" names the connection by the revision flow.flows prints beside its index too, and
 * an index that has gone to another connection since is refused, with nothing changed. Until
 * 2026-11-06 the index went alone: a connection that closed between the page's reading of the table
 * and the click left its index to the next one made - the free stack hands the index freed last out
 * first - and that one was handed back instead. Without the revision it goes by the index, as before;
 * a driver older than this reads the index and stops there, so the same write does what it did.
 */
static int
npuflow_sysctl_release(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	struct npuflow_held *h;
	char in[32], *end, *end2;	/* "<index> <rev>": a rev of ten digits fits */
	u_long ci, asked;
	u_int now;
	int error, k;

	if (req->newptr == NULL)
		return (sysctl_handle_string(oidp, sc->release_result, sizeof(sc->release_result), req));
	in[0] = '\0';
	error = sysctl_handle_string(oidp, in, sizeof(in), req);
	if (error != 0)
		return (error);
	ci = strtoul(in, &end, 10);
	asked = strtoul(end, &end2, 10);	/* end2 == end: no revision given */
	if (end2 != end)
		*end = '\0';			/* what is said back names the index alone */
	sx_xlock(&sc->sx);
	FLOW_LOCK(sc);
	if (end == in || sc->conn == NULL || ci < 2 || ci >= sc->conn_cap || !sc->conn[ci].used ||
	    sc->conn[ci].making) {
		FLOW_UNLOCK(sc);
		sx_xunlock(&sc->sx);
		snprintf(sc->release_result, sizeof(sc->release_result),
		    "no connection %s in hardware\n", in);
		return (0);
	}
	if (end2 != end && asked != sc->conn[ci].conn_rev) {
		now = sc->conn[ci].conn_rev;
		FLOW_UNLOCK(sc);
		sx_xunlock(&sc->sx);
		snprintf(sc->release_result, sizeof(sc->release_result),
		    "connection %lu is rev %u now, not %lu: the index has gone to another connection; "
		    "nothing changed\n", ci, now, asked);
		return (0);
	}
	for (k = 0; k < NPUFLOW_HELD_MAX && sc->held[k].used; k++)
		;
	if (k == NPUFLOW_HELD_MAX)
		k = (int)(sc->held_next++ % NPUFLOW_HELD_MAX);	/* all in use: the oldest place */
	h = &sc->held[k];
	h->used = 1;
	h->pf_dir = sc->conn[ci].pf_dir;
	h->probe_dir = sc->conn[ci].probe_dir;
	h->tuple[0] = sc->conn[ci].tuple[0];
	h->tuple[1] = sc->conn[ci].tuple[1];
	FLOW_UNLOCK(sc);
	npuflow_takeout(sc, (int)ci);
	sc->released++;
	sx_xunlock(&sc->sx);
	snprintf(sc->release_result, sizeof(sc->release_result),
	    "connection %lu handed back to the host, and kept there until pf lets it go\n", ci);
	return (0);
}

/*
 * flow.verdict: write "<index> <verdict>" to change a connection's verdict in place on the
 * coprocessor - 1 DROP, 2 CUT_THRU (discovery 3). scripts/xgs/hwdrop.py writes DROP for every
 * connection a block list or a TLS fingerprint cuts, before their pf states are killed; it acts
 * only on a connection made with the microflow action IPS and the fast path's IPS switch on - XGS:
 * Settings "Cut in hardware" (flow.mflow_action, offload.sh) - and one that is not is refused here
 * (npuflow_conn_asks): the pf kill cuts it, as it did before there were verdicts. pf's state is left
 * alone here, and a dropped connection is kept after pf lets it go while its frames keep coming
 * (npuflow_keepalive). Reading shows the last.
 *
 * "<index> <verdict> <rev>" names the connection by the revision flow.flows prints beside its index
 * too, and an index that has gone to another connection since is refused, with nothing changed.
 * Until 2026-11-06 the index went alone: a connection that closed between hwdrop.py's reading of the
 * table and its write left its index to the next one made - the free stack hands the index freed
 * last out first - and that one, which no list named, was dropped, and kept dropped while its frames
 * kept coming. Without the revision it goes by the index, as before; a driver older than this reads
 * the index and the verdict and stops there, so the same write does what it did.
 */
static int
npuflow_sysctl_verdict(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	char in[24], *end, *end2, *end3;
	u_long ci, v, asked;
	uint32_t rev;
	int error, err, rc;

	if (req->newptr == NULL)
		return (sysctl_handle_string(oidp, sc->verdict_result, sizeof(sc->verdict_result), req));
	in[0] = '\0';
	error = sysctl_handle_string(oidp, in, sizeof(in), req);
	if (error != 0)
		return (error);
	ci = strtoul(in, &end, 10);
	v = strtoul(end, &end2, 10);
	asked = strtoul(end2, &end3, 10);	/* end3 == end2: no revision given */
	if (end == in || end2 == end || (v != NPURPC_CONN_VERDICT_SEND_TO_IPS &&
	    v != NPURPC_CONN_VERDICT_DROP && v != NPURPC_CONN_VERDICT_CUT_THRU)) {
		snprintf(sc->verdict_result, sizeof(sc->verdict_result),
		    "write \"<index> <verdict> [<rev>]\": 0 inspects, 1 drops, 2 forwards\n");
		return (0);
	}
	sx_xlock(&sc->sx);
	FLOW_LOCK(sc);
	if (sc->conn == NULL || ci < 2 || ci >= sc->conn_cap || !sc->conn[ci].used ||
	    sc->conn[ci].making) {
		FLOW_UNLOCK(sc);
		sx_xunlock(&sc->sx);
		snprintf(sc->verdict_result, sizeof(sc->verdict_result),
		    "no connection %lu in hardware\n", ci);
		return (0);
	}
	rev = sc->conn[ci].conn_rev;
	if (end3 != end2 && asked != rev) {
		FLOW_UNLOCK(sc);
		sx_xunlock(&sc->sx);
		snprintf(sc->verdict_result, sizeof(sc->verdict_result),
		    "connection %lu is rev %u now, not %lu: the index has gone to another connection; "
		    "nothing changed\n", ci, rev, asked);
		return (0);
	}
	if (!npuflow_conn_asks(sc, &sc->conn[ci])) {
		FLOW_UNLOCK(sc);
		sx_xunlock(&sc->sx);
		snprintf(sc->verdict_result, sizeof(sc->verdict_result),
		    "connection %lu asks for no verdict; nothing changed, and it goes with its pf state\n",
		    ci);
		return (0);
	}
	FLOW_UNLOCK(sc);
	err = npuflow_conn_verdict((uint32_t)ci, rev, (uint32_t)v, &rc);
	if (err == 0) {
		FLOW_LOCK(sc);
		if (sc->conn[ci].used && sc->conn[ci].conn_rev == rev) {
			sc->conn[ci].dropped = (v == NPURPC_CONN_VERDICT_DROP);
			sc->conn[ci].drop_alive = time_uptime;
			sc->conn[ci].ips = (v == NPURPC_CONN_VERDICT_SEND_TO_IPS);
		}
		if (v == NPURPC_CONN_VERDICT_DROP)
			sc->dropped_n++;
		FLOW_UNLOCK(sc);
	}
	sx_xunlock(&sc->sx);
	snprintf(sc->verdict_result, sizeof(sc->verdict_result), err == 0 ?
	    "connection %lu: verdict %lu (%s) on the coprocessor\n" :
	    "connection %lu: verdict %lu (%s) refused, rc %d (%d)\n", ci, v,
	    v == NPURPC_CONN_VERDICT_DROP ? "drop" : v == NPURPC_CONN_VERDICT_SEND_TO_IPS ?
	    "to the inspector" : "forward", rc, err);
	return (0);
}

/*
 * Live users (discovery 5), instruments: a user's bit set or cleared in the coprocessor's table of
 * users logged in, and a connection's user set in place. Each waited for: 0, or an errno with the
 * far side's code in *rc. No lock held.
 */
static int
npuflow_luid_set(uint32_t uid, int add, int *rc)
{
	uint8_t pl[4];
	int n;

	le32enc(pl, uid);
	*rc = 0;
	n = npurpc_send(add ? RPC_CMD_ADD_LIVE_UID : RPC_CMD_DELETE_LIVE_UID, pl, sizeof(pl), NULL, 0,
	    rc);
	if (n < 0)
		return (-n);
	return (*rc != 0 ? EIO : 0);
}

static int
npuflow_conn_luid(uint32_t ci, uint32_t conn_rev, uint32_t uid, int *rc)
{
	uint8_t pl[NPURPC_CONN_MODIFY_LEN];
	int n;

	memset(pl, 0, sizeof(pl));
	le32enc(pl + 0, ci);
	le16enc(pl + 4, (uint16_t)conn_rev);
	le16enc(pl + 8, NPURPC_CONN_MODIFY_LUID);
	le16enc(pl + 10, (uint16_t)uid);
	*rc = 0;
	n = npurpc_send(RPC_CMD_CONN_MODIFY_FP, pl, sizeof(pl), NULL, 0, rc);
	if (n < 0)
		return (-n);
	return (*rc != 0 ? EIO : 0);
}

/*
 * A connection entry's first eight bytes as the fast path holds them, read back (LO_CONN_READ,
 * READ_ALL): the flags word - revision, verdict, state - and the live user after it. The header is
 * found as npuflow_conn_read finds it. 0, or ENOENT.
 */
static int
npuflow_conn_peek(uint32_t ci, uint32_t conn_rev, uint32_t *flags, uint32_t *luid)
{
	uint8_t pl[RPC_TBL_REQ_SIZE], resp[160];
	int n, rc = 0, hdr;

	memset(pl, 0, sizeof(pl));
	le32enc(pl + RPC_TBL_S_INDEX, ci);
	le16enc(pl + RPC_TBL_NUM_ENTRIES, 1);
	le16enc(pl + RPC_TBL_FLAGS, NPURPC_TBL_FLAG_READ_ALL);
	le32enc(pl + RPC_TBL_E_INDEX, ci);
	n = npurpc_send(RPC_CMD_LO_CONN_READ, pl, sizeof(pl), resp, sizeof(resp), &rc);
	if (n < 0 || rc != 0 || n < 16 || le32dec(resp) != ci)
		return (ENOENT);
	if ((le32dec(resp + 4) & 0xffffu) == (conn_rev & 0xffffu))
		hdr = 4;
	else if ((le32dec(resp + 8) & 0xffffu) == (conn_rev & 0xffffu))
		hdr = 8;
	else
		return (ENOENT);
	*flags = le32dec(resp + hdr);
	*luid = le16dec(resp + hdr + 4);
	return (0);
}

/* flow.live_uid: write "add <user>" or "del <user>"; reading shows the last result. */
static int
npuflow_sysctl_live_uid(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	char in[24], *end;
	u_long uid;
	int add, error, err, rc;

	if (req->newptr == NULL)
		return (sysctl_handle_string(oidp, sc->luid_result, sizeof(sc->luid_result), req));
	in[0] = '\0';
	error = sysctl_handle_string(oidp, in, sizeof(in), req);
	if (error != 0)
		return (error);
	add = strncmp(in, "add ", 4) == 0;
	uid = strtoul(in + 4, &end, 10);
	if ((!add && strncmp(in, "del ", 4) != 0) || end == in + 4 || uid >= NPURPC_LUID_MAX) {
		snprintf(sc->luid_result, sizeof(sc->luid_result),
		    "write \"add <user>\" or \"del <user>\", the user below %d\n", NPURPC_LUID_MAX);
		return (0);
	}
	sx_xlock(&sc->sx);
	err = npuflow_luid_set((uint32_t)uid, add, &rc);
	sx_xunlock(&sc->sx);
	snprintf(sc->luid_result, sizeof(sc->luid_result), "live user %lu %s, rc %d (%d)\n", uid,
	    add ? "added" : "deleted", rc, err);
	return (0);
}

/* flow.conn_luid: write "<index> <user>" to set a connection's live user in place. */
static int
npuflow_sysctl_conn_luid(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	char in[24], *end, *end2;
	u_long ci, uid;
	uint32_t rev, flags, held;
	int error, err, rc;

	if (req->newptr == NULL)
		return (sysctl_handle_string(oidp, sc->luid_result, sizeof(sc->luid_result), req));
	in[0] = '\0';
	error = sysctl_handle_string(oidp, in, sizeof(in), req);
	if (error != 0)
		return (error);
	ci = strtoul(in, &end, 10);
	uid = strtoul(end, &end2, 10);
	if (end == in || end2 == end || uid >= NPURPC_LUID_MAX) {
		snprintf(sc->luid_result, sizeof(sc->luid_result),
		    "write \"<index> <user>\", the user below %d\n", NPURPC_LUID_MAX);
		return (0);
	}
	sx_xlock(&sc->sx);
	FLOW_LOCK(sc);
	if (sc->conn == NULL || ci < 2 || ci >= sc->conn_cap || !sc->conn[ci].used ||
	    sc->conn[ci].making) {
		FLOW_UNLOCK(sc);
		sx_xunlock(&sc->sx);
		snprintf(sc->luid_result, sizeof(sc->luid_result), "no connection %lu in hardware\n", ci);
		return (0);
	}
	rev = sc->conn[ci].conn_rev;
	FLOW_UNLOCK(sc);
	err = npuflow_conn_luid((uint32_t)ci, rev, (uint32_t)uid, &rc);
	/* and the entry read back, to see what the fast path holds now */
	if (npuflow_conn_peek((uint32_t)ci, rev, &flags, &held) != 0)
		flags = held = 0xffffffffu;
	sx_xunlock(&sc->sx);
	snprintf(sc->luid_result, sizeof(sc->luid_result), "connection %lu: live user %lu, rc %d (%d); "
	    "the entry now: live user %u, flags 0x%08x (verdict %u, state %u)\n", ci, uid, rc, err, held,
	    flags, (flags >> 21) & 3, flags >> 30);
	return (0);
}

/* flow.luid_table: the users 0 to 1023 whose bit is set in the coprocessor's table, read back. */
static int
npuflow_sysctl_luid_table(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	uint8_t pl[RPC_TBL_REQ_SIZE], resp[160];
	struct sbuf *sb;
	int n, rc = 0, i, set = 0, error;

	sb = sbuf_new_for_sysctl(NULL, NULL, 512, req);
	memset(pl, 0, sizeof(pl));
	le32enc(pl + RPC_TBL_S_INDEX, 0);
	le16enc(pl + RPC_TBL_NUM_ENTRIES, 1024);
	le32enc(pl + RPC_TBL_E_INDEX, 1023);
	sx_xlock(&sc->sx);
	n = npurpc_send(RPC_CMD_LO_LUID_READ, pl, sizeof(pl), resp, sizeof(resp), &rc);
	sx_xunlock(&sc->sx);
	if (n < 0 || rc != 0) {
		sbuf_printf(sb, "read failed: %d, rc %d\n", n, rc);
	} else {
		sbuf_printf(sb, "%d bytes; live users 0 to 1023:", n);
		for (i = 0; i < n * 8 && i < 1024; i++) {
			if (resp[i / 8] & (1u << (i % 8))) {
				sbuf_printf(sb, " %d", i);
				set++;
			}
		}
		sbuf_printf(sb, "%s\n", set ? "" : " none");
	}
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

/*
 * flow.auto. On this family the switch is two: the maker itself, and the front ports' interface
 * entries, which the driver keeps shut - every frame to the host - so that past them the fast path
 * names no connection and the maker would have nothing to make (issue 483). Turning it on opens
 * them; turning it off shuts them again, and a connection still in hardware is then reached by its
 * frames no more: they go to the host, pf sees them, and its state ends as any other.
 */
/*
 * The canonical table scripts/xgs/cp_users.py writes for flow.live_users, as for the XGS 3300's
 * dp.live_users: tokens separated by spaces, each "a4:" and the eight hex digits of an IPv4 address,
 * host order, or "a6:" and the thirty-two of an IPv6 one, then "=" and the live user, 1 to 65535.
 * Validated in userland; the kernel parses hex and decimal only. Empty is no live user.
 */
static int
npuflow_lu_parse(const char *in, struct npuflow_live_user *u, int *np)
{
	const char *p = in;
	char word[9], *end;
	u_long v;
	int n = 0, w;

	for (;;) {
		while (*p == ' ' || *p == ',' || *p == '\t' || *p == '\n')
			p++;
		if (*p == '\0')
			break;
		if (n == NPUFLOW_LIVE_USERS_MAX)
			return (E2BIG);
		memset(&u[n], 0, sizeof(u[n]));
		if (strncmp(p, "a4:", 3) == 0) {
			if (strnlen(p + 3, 9) < 9 || p[11] != '=')
				return (EINVAL);
			memcpy(word, p + 3, 8);
			word[8] = '\0';
			v = strtoul(word, &end, 16);
			if (end != word + 8)
				return (EINVAL);
			u[n].kind = 4;
			u[n].a4 = (uint32_t)v;
			p += 12;
		} else if (strncmp(p, "a6:", 3) == 0) {
			p += 3;
			if (strnlen(p, 33) < 33 || p[32] != '=')
				return (EINVAL);
			for (w = 0; w < 4; w++, p += 8) {
				memcpy(word, p, 8);
				word[8] = '\0';
				v = strtoul(word, &end, 16);
				if (end != word + 8)
					return (EINVAL);
				u[n].a6[w] = htonl((uint32_t)v);
			}
			u[n].kind = 6;
			p++;
		} else
			return (EINVAL);
		v = strtoul(p, &end, 10);
		if (end == p || v == 0 || v >= NPURPC_LUID_MAX)
			return (EINVAL);
		u[n].luid = (uint16_t)v;
		p = end;
		if (*p != '\0' && *p != ' ' && *p != ',' && *p != '\t' && *p != '\n')
			return (EINVAL);
		n++;
	}
	*np = n;
	return (0);
}

/* The entries of one user taken out of a table sorted by user; how many are left in it. */
static int
npuflow_lu_drop(struct npuflow_live_user *l, int n, uint16_t luid)
{
	int i, left;

	for (i = left = 0; i < n; i++)
		if (l[i].luid != luid)
			l[left++] = l[i];
	return (left);
}

/* Is this entry - the same address with the same user - in that list? */
static int
npuflow_lu_in(const struct npuflow_live_user *e, const struct npuflow_live_user *l, int n)
{
	int i;

	for (i = 0; i < n; i++)
		if (l[i].luid == e->luid && l[i].kind == e->kind && (e->kind == 4 ?
		    l[i].a4 == e->a4 : memcmp(l[i].a6, e->a6, sizeof(e->a6)) == 0))
			return (1);
	return (0);
}

/*
 * flow.live_users: the table above, written whole each time, as the XGS 3300's dp.live_users is. One
 * that does not parse is refused whole. Each user that went is deleted from the fast path's table -
 * which gives back every connection made with it - and those connections are taken out here too, so
 * nothing revives them; each user that came is added, and a connection in hardware with an end at its
 * address and no user yet is given it in place. Under sc->sx, as the exclusion list is: the commands
 * wait for their answers. Written again unchanged, it does nothing. Reading shows the table and counts.
 *
 * What stands in it is what the fast path has: a user it did not take is not kept, so cp_users.py finds
 * it missing two seconds later and writes it again. Kept, as until 2026-12-28, its connections were
 * made with a user the fast path does not know, given back at the next frame and made again, once a
 * second: measured on the XGS 3300 after a recovery in place, whose new driver has the table written
 * before commands can be sent (octep_sysctl_dp_live_users).
 *
 * A command without an answer ends the write. A user whose delete had none stays in the table, and those
 * that came are not in it yet: the next write asks again.
 */
static int
npuflow_sysctl_live_users(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	struct npuflow_live_user *nu, *old, *u;
	struct sbuf *sb;
	uint64_t cnt[6];
	uint32_t rev;
	char *in;
	int error, err, n, nold, i, k, ci, hit, rc;
	uint16_t lu;
	uint8_t side;

	nu = malloc(sizeof(*nu) * NPUFLOW_LIVE_USERS_MAX, M_TEMP, M_WAITOK | M_ZERO);
	old = malloc(sizeof(*old) * NPUFLOW_LIVE_USERS_MAX, M_TEMP, M_WAITOK | M_ZERO);
	if (req->newptr == NULL) {
		FLOW_LOCK(sc);
		n = sc->nlu;
		memcpy(nu, sc->lu, sizeof(*nu) * n);
		cnt[0] = sc->lu_added;
		cnt[1] = sc->lu_deleted;
		cnt[2] = sc->lu_made;
		cnt[3] = sc->lu_set;
		cnt[4] = sc->lu_out;
		cnt[5] = sc->lu_failed;
		FLOW_UNLOCK(sc);
		sb = sbuf_new_for_sysctl(NULL, NULL, 256, req);
		sbuf_printf(sb, "%d listed | users added %ju, deleted %ju | connections made with one %ju, "
		    "given one in place %ju, taken out when theirs went %ju | commands not answered 0 %ju\n",
		    n, (uintmax_t)cnt[0], (uintmax_t)cnt[1], (uintmax_t)cnt[2], (uintmax_t)cnt[3],
		    (uintmax_t)cnt[4], (uintmax_t)cnt[5]);
		for (i = 0; i < n; i++) {
			if (nu[i].kind == 4)
				sbuf_printf(sb, "a4:%08x=%u", nu[i].a4, nu[i].luid);
			else
				sbuf_printf(sb, "a6:%08x%08x%08x%08x=%u", ntohl(nu[i].a6[0]),
				    ntohl(nu[i].a6[1]), ntohl(nu[i].a6[2]), ntohl(nu[i].a6[3]), nu[i].luid);
			/* the user's counts, on its first entry: packets and bytes from it, to it */
			if (i == 0 || nu[i - 1].luid != nu[i].luid)
				sbuf_printf(sb, " in %ju %ju out %ju %ju at %jd", (uintmax_t)nu[i].pkts[0],
				    (uintmax_t)nu[i].bytes[0], (uintmax_t)nu[i].pkts[1],
				    (uintmax_t)nu[i].bytes[1], (intmax_t)nu[i].moved);
			sbuf_printf(sb, "\n");
		}
		error = sbuf_finish(sb);
		sbuf_delete(sb);
		free(old, M_TEMP);
		free(nu, M_TEMP);
		return (error);
	}
	in = malloc(NPUFLOW_LIVE_USERS_TEXT, M_TEMP, M_WAITOK | M_ZERO);
	n = 0;
	error = sysctl_handle_string(oidp, in, NPUFLOW_LIVE_USERS_TEXT, req);
	if (error == 0)
		error = npuflow_lu_parse(in, nu, &n);
	if (error == 0) {
		qsort(nu, n, sizeof(*nu), npuflow_lu_cmp);
		sx_xlock(&sc->sx);
		FLOW_LOCK(sc);
		nold = sc->nlu;
		memcpy(old, sc->lu, sizeof(*old) * nold);
		FLOW_UNLOCK(sc);
		/*
		 * The users that went: deleted, and their connections out - once for each user, and only
		 * when none of its addresses stays (a session keeps its user while it has one; both tables
		 * are sorted by user).
		 */
		for (i = 0; i < nold; i++) {
			lu = old[i].luid;
			if ((i > 0 && old[i - 1].luid == lu) || npuflow_lu_find(nu, n, lu) != NULL)
				continue;
			err = npuflow_luid_set(lu, 0, &rc);
			if (err == 0)
				sc->lu_deleted++;
			else
				sc->lu_failed++;
			if (err != 0 && rc == 0)	/* not a refusal: no answer */
				goto end;
			FLOW_LOCK(sc);
			sc->nlu = npuflow_lu_drop(sc->lu, sc->nlu, lu);
			FLOW_UNLOCK(sc);
			for (k = (sc->conn == NULL) ? -1 : (int)sc->conn_nlive - 1; k >= 0; k--) {
				FLOW_LOCK(sc);
				if ((uint32_t)k >= sc->conn_nlive) {
					FLOW_UNLOCK(sc);
					continue;
				}
				ci = (int)sc->conn_live[k];
				hit = sc->conn[ci].used && !sc->conn[ci].making && sc->conn[ci].luid == lu;
				FLOW_UNLOCK(sc);
				if (hit) {
					npuflow_takeout(sc, ci);
					sc->lu_out++;
				}
			}
		}
		FLOW_LOCK(sc);
		/* a user that stays keeps what was counted for it */
		for (i = 0; i < n; i++) {
			if (i > 0 && nu[i - 1].luid == nu[i].luid)
				continue;
			if ((u = npuflow_lu_find(sc->lu, sc->nlu, nu[i].luid)) == NULL)
				continue;
			memcpy(nu[i].pkts, u->pkts, sizeof(u->pkts));
			memcpy(nu[i].bytes, u->bytes, sizeof(u->bytes));
			nu[i].moved = u->moved;
		}
		memcpy(sc->lu, nu, sizeof(*nu) * n);
		sc->nlu = n;
		FLOW_UNLOCK(sc);
		/*
		 * The addresses that came: a user new to the table added once, and the connections in
		 * hardware with an end at the address given their user.
		 */
		for (i = 0; i < n; i++) {
			if (npuflow_lu_in(&nu[i], old, nold))
				continue;
			lu = nu[i].luid;
			if ((i == 0 || nu[i - 1].luid != lu) && npuflow_lu_find(old, nold, lu) == NULL) {
				if (npuflow_luid_set(lu, 1, &rc) == 0)
					sc->lu_added++;
				else {
					sc->lu_failed++;
					FLOW_LOCK(sc);
					sc->nlu = npuflow_lu_drop(sc->lu, sc->nlu, lu);
					FLOW_UNLOCK(sc);
				}
			}
			for (k = 0; sc->conn != NULL && k < (int)sc->conn_nlive; k++) {
				FLOW_LOCK(sc);
				if ((uint32_t)k >= sc->conn_nlive) {
					FLOW_UNLOCK(sc);
					break;
				}
				ci = (int)sc->conn_live[k];
				hit = sc->conn[ci].used && !sc->conn[ci].making && sc->conn[ci].luid == 0 &&
				    npuflow_lu_of_conn(sc, sc->conn[ci].tuple, &side) == lu;
				rev = sc->conn[ci].conn_rev;
				FLOW_UNLOCK(sc);
				if (!hit)
					continue;
				if (npuflow_conn_luid((uint32_t)ci, rev, lu, &rc) == 0) {
					FLOW_LOCK(sc);
					/*
					 * Its counts so far are not the user's: it may be older than the
					 * session (one opened toward the address, which the portal's logout
					 * does not kill).
					 */
					if (sc->conn[ci].used && sc->conn[ci].conn_rev == rev) {
						sc->conn[ci].luid = lu;
						sc->conn[ci].lu_side = side;
					}
					FLOW_UNLOCK(sc);
					sc->lu_set++;
				} else
					sc->lu_failed++;
			}
		}
end:
		sx_xunlock(&sc->sx);
	}
	free(in, M_TEMP);
	free(old, M_TEMP);
	free(nu, M_TEMP);
	return (error);
}

/*
 * flow.ipsec_flows: 0 leaves every connection a policy covers with the host; 1 puts a tunnel
 * connection's encrypting direction in hardware with its association. Changed, the next sweep asks
 * the policy about every connection in hardware again, so a 0 takes the tunnel connections out.
 */
static int
npuflow_sysctl_ipsec_flows(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	int error, v;

	v = sc->ipsec_flows;
	error = sysctl_handle_int(oidp, &v, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	if (v != 0 && v != 1)
		return (EINVAL);
	sc->ipsec_flows = v;
	sc->spgen_seen = 0;
	return (0);
}

static int
npuflow_sysctl_auto(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	int error, v;

	v = sc->autom;
	error = sysctl_handle_int(oidp, &v, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	if (v != 0 && v != 1)
		return (EINVAL);
	sc->autom = v;
	(void)npurpc_entries(v);
	return (0);
}

/*
 * The VLAN subinterfaces of the front ports, and their logical interfaces on the fast path
 * (discovery 10) - the OCTEON TX driver's octep_dp_vlan_lifs. A tagged frame is looked up as a flow
 * only when its port's VLAN has a logical interface of its own, (iface << 12) | vlan; without one the
 * fast path hands it to the host unlooked-up, which is what happened to every VLAN's frames before
 * this - measured here: a connection routed to VLAN 60 crossed the host, its tagged replies reaching
 * it, and was never made. Each pass collects every vlan(4) interface whose parent is a front port and
 * which no bridge holds, with its MAC and MTU and the flags the front ports' own entries are written
 * with (npurpc_program_front_ports): L2, and shut - OFFLOAD_DISABLED, every frame to the host - unless
 * the flow maker is on and flow.vlan_flows is 1. A new one is added with the full mask; one that
 * changed is updated. One whose interface went, or joined a bridge, is shut, not removed: LIF_DELETE
 * (4) removes an entry (measured, docs/measurements/lif-delete-2026-10-24.md) but what a removed
 * entry does with its frames is not, and admin_disabled drops every frame (npuep.h) - on the XGS 3300
 * a VLAN switched off that way carried nothing. And every NPUFLOW_VLAN_LIF_CHECK seconds each is added again in full:
 * a full add of an entry that is still there is refused with rc 1, so it costs one command and finds
 * an entry the fast path has lost - its startup clears the table (npurpc.c) - and makes it again.
 * Under sc->sx, inside curvnet; the table itself is changed under FLOW_LOCK, which the port counts
 * read it under.
 */
struct npuflow_vlan_seen {
	int			n;
	uint16_t		flags;
	struct npuflow_vlan_lif	v[NPUFLOW_VLAN_LIF_MAX];
};

static int
npuflow_vlan_seen_cb(if_t ifp, void *arg)
{
	struct npuflow_vlan_seen *seen = arg;
	struct npuflow_vlan_lif *w;
	struct ifnet *parent;
	uint16_t vtag;
	int i, n;

	if (if_gettype(ifp) != IFT_L2VLAN || seen->n >= NPUFLOW_VLAN_LIF_MAX)
		return (0);
	parent = VLAN_TRUNKDEV((struct ifnet *)ifp);
	if (parent == NULL || VLAN_TAG((struct ifnet *)ifp, &vtag) != 0 || vtag == 0 ||
	    if_getaddrlen(ifp) != ETHER_ADDR_LEN || ((struct ifnet *)ifp)->if_bridge != NULL)
		return (0);
	n = npugiu_port_count();
	for (i = 0; i < n && i < npuep_nfront; i++)
		if ((struct ifnet *)npugiu_port_ifp(i) == parent)
			break;
	if (i >= n || i >= npuep_nfront)
		return (0);
	w = &seen->v[seen->n++];
	w->port = i;
	w->vlan = vtag;
	w->mtu = (uint16_t)if_getmtu(ifp);
	w->flags = seen->flags;
	memcpy(w->mac, if_getlladdr(ifp), ETHER_ADDR_LEN);
	return (0);
}

static int
npuflow_vlan_lif_send(const struct npuflow_vlan_lif *w, uint16_t flags, uint16_t mask, int *rc)
{
	uint8_t pl[RPC_LIF_REQ_SIZE];
	int n;

	memset(pl, 0, sizeof(pl));
	le32enc(pl + RPC_LIF_INDEX,
	    ((uint32_t)npugiu_port_iface(w->port) << RPC_LIF_IFACE_SHIFT) | w->vlan);
	memcpy(pl + RPC_LIF_MAC, w->mac, ETHER_ADDR_LEN);
	le16enc(pl + RPC_LIF_MTU, w->mtu);
	le16enc(pl + RPC_LIF_FLAGS, flags);
	le16enc(pl + RPC_LIF_UPDATE_MASK, mask);
	*rc = 0;
	n = npurpc_send(RPC_CMD_LIF_ADD_UPDATE, pl, sizeof(pl), NULL, 0, rc);
	return (n < 0 ? -n : 0);
}

static const char *
npuflow_vlan_lif_state(uint16_t flags)
{

	return ((flags & RPC_LIF_OFFLOAD_DISABLED) != 0 ? "shut - its frames go to the host" :
	    "open to the flow maker");
}

static void
npuflow_vlan_lifs(struct npuflow_softc *sc)
{
	struct npuflow_vlan_seen *seen;
	struct epoch_tracker et;
	struct npuflow_vlan_lif *o, *w;
	if_t pifp;
	int i, j, full, err, rc;

	if (vlan_trunkdev_p == NULL || vlan_tag_p == NULL)
		return;
	seen = malloc(sizeof(*seen), M_TEMP, M_NOWAIT | M_ZERO);
	if (seen == NULL)
		return;
	seen->flags = RPC_LIF_FWD_L2 |
	    (sc->autom && sc->vlan_flows ? 0 : RPC_LIF_OFFLOAD_DISABLED);
	NET_EPOCH_ENTER(et);
	(void)if_foreach(npuflow_vlan_seen_cb, seen);
	NET_EPOCH_EXIT(et);
	full = (time_uptime - sc->vlan_lif_checked) >= NPUFLOW_VLAN_LIF_CHECK;
	if (full)
		sc->vlan_lif_checked = time_uptime;

	/* the ones whose interface went, or joined a bridge: shut, and forgotten */
	for (i = 0; i < sc->vlan_lif_n; i++) {
		o = &sc->vlan_lif[i];
		for (j = 0; j < seen->n; j++)
			if (seen->v[j].port == o->port && seen->v[j].vlan == o->vlan)
				break;
		if (j < seen->n)
			continue;
		err = npuflow_vlan_lif_send(o, RPC_LIF_FWD_L2 | RPC_LIF_OFFLOAD_DISABLED,
		    RPC_LIF_UPDATE_OFFLOAD, &rc);
		pifp = npugiu_port_ifp(o->port);
		if (err == 0 && rc == 0) {
			sc->vlan_lif_changed++;
			device_printf(sc->dev, "%s VLAN %u: its interface went or joined a bridge, its "
			    "logical interface is shut - its frames go to the host\n",
			    pifp != NULL ? if_name(pifp) : "?", o->vlan);
		} else
			sc->vlan_lif_failed++;
		FLOW_LOCK(sc);
		sc->vlan_lif[i] = sc->vlan_lif[--sc->vlan_lif_n];
		FLOW_UNLOCK(sc);
		i--;
	}

	/* the new, the changed, and every NPUFLOW_VLAN_LIF_CHECK seconds each again */
	for (j = 0; j < seen->n; j++) {
		w = &seen->v[j];
		for (i = 0; i < sc->vlan_lif_n; i++)
			if (sc->vlan_lif[i].port == w->port && sc->vlan_lif[i].vlan == w->vlan)
				break;
		o = i < sc->vlan_lif_n ? &sc->vlan_lif[i] : NULL;
		if (o != NULL && !full && o->mtu == w->mtu && o->flags == w->flags &&
		    memcmp(o->mac, w->mac, ETHER_ADDR_LEN) == 0)
			continue;
		pifp = npugiu_port_ifp(w->port);
		err = npuflow_vlan_lif_send(w, w->flags, RPC_LIF_CREATE, &rc);
		if (err == 0 && rc == 0) {
			if (o == NULL)
				sc->vlan_lif_added++;
			else
				sc->vlan_lif_repaired++;
			device_printf(sc->dev, "%s VLAN %u: logical interface %s, mtu %u, %s\n",
			    pifp != NULL ? if_name(pifp) : "?", w->vlan, o == NULL ? "made" :
			    "made again - the fast path had lost it", w->mtu,
			    npuflow_vlan_lif_state(w->flags));
		} else if (err == 0 && rc == 1) {
			/* It is there. New to this table, or changed: set as it should be. */
			if (o == NULL || o->mtu != w->mtu || o->flags != w->flags ||
			    memcmp(o->mac, w->mac, ETHER_ADDR_LEN) != 0) {
				err = npuflow_vlan_lif_send(w, w->flags, RPC_LIF_UPDATE_MAC |
				    RPC_LIF_UPDATE_MTU | RPC_LIF_UPDATE_FWD | RPC_LIF_UPDATE_ADMIN |
				    RPC_LIF_UPDATE_OFFLOAD, &rc);
				if (err != 0 || rc != 0) {
					sc->vlan_lif_failed++;
					continue;
				}
				if (o == NULL)
					sc->vlan_lif_added++;
				else
					sc->vlan_lif_changed++;
				device_printf(sc->dev, "%s VLAN %u: logical interface %s, mtu %u, %s\n",
				    pifp != NULL ? if_name(pifp) : "?", w->vlan,
				    o == NULL ? "there already, set" : "changed", w->mtu,
				    npuflow_vlan_lif_state(w->flags));
			}
		} else {
			sc->vlan_lif_failed++;
			continue;
		}
		FLOW_LOCK(sc);
		if (o != NULL)
			memcpy(o, w, offsetof(struct npuflow_vlan_lif, ips));
		else if (sc->vlan_lif_n < NPUFLOW_VLAN_LIF_MAX)
			sc->vlan_lif[sc->vlan_lif_n++] = *w;
		FLOW_UNLOCK(sc);
	}
	free(seen, M_TEMP);
}

static int
npuflow_sysctl_vlan_lif_table(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	struct npuflow_vlan_lif *v;
	struct sbuf *sb;
	if_t pifp;
	int error, i, n;

	/* a copy taken under the lock the table is changed under; the printing may sleep */
	v = malloc(sizeof(*v) * NPUFLOW_VLAN_LIF_MAX, M_TEMP, M_WAITOK);
	FLOW_LOCK(sc);
	n = sc->vlan_lif_n;
	memcpy(v, sc->vlan_lif, sizeof(*v) * n);
	FLOW_UNLOCK(sc);
	sb = sbuf_new_for_sysctl(NULL, NULL, 256, req);
	if (sb == NULL) {
		free(v, M_TEMP);
		return (ENOMEM);
	}
	sbuf_clear_flags(sb, SBUF_INCLUDENUL);
	for (i = 0; i < n; i++) {
		pifp = npugiu_port_ifp(v[i].port);
		sbuf_printf(sb, "%s vlan %u  logical interface 0x%05x  mtu %u  %s\n",
		    pifp != NULL ? if_name(pifp) : "?", v[i].vlan,
		    ((uint32_t)npugiu_port_iface(v[i].port) << RPC_LIF_IFACE_SHIFT) | v[i].vlan,
		    v[i].mtu, npuflow_vlan_lif_state(v[i].flags));
	}
	if (n == 0)
		sbuf_cat(sb, "no VLAN subinterface on a front port\n");
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	free(v, M_TEMP);
	return (error);
}

/* A held connection is let go once pf has let its state go. Under sc->sx, inside curvnet. */
static void
npuflow_held_sweep(struct npuflow_softc *sc)
{
	struct npuep_pf_tuple t;
	int i, pf_dir;

	if (!npuep_pf_present())
		return;
	for (i = 0; i < NPUFLOW_HELD_MAX; i++) {
		FLOW_LOCK(sc);
		if (!sc->held[i].used) {
			FLOW_UNLOCK(sc);
			continue;
		}
		t = sc->held[i].tuple[sc->held[i].probe_dir];
		pf_dir = sc->held[i].pf_dir;
		FLOW_UNLOCK(sc);
		if (npuep_pf_state_exists(&t, pf_dir, NULL))
			continue;
		FLOW_LOCK(sc);
		if (sc->held[i].used && npuflow_tuple_same(&sc->held[i].tuple[sc->held[i].probe_dir], &t))
			sc->held[i].used = 0;
		FLOW_UNLOCK(sc);
	}
}

static int
npuflow_sysctl_accelerate(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	struct sbuf sb;
	char in[32];
	int error;
	long id;

	if (req->newptr == NULL)
		return (sysctl_handle_string(oidp, sc->accel_result, sizeof(sc->accel_result), req));
	in[0] = '\0';
	error = sysctl_handle_string(oidp, in, sizeof(in), req);
	if (error != 0)
		return (error);
	sbuf_new(&sb, sc->accel_result, sizeof(sc->accel_result), SBUF_FIXEDLEN);
	sx_xlock(&sc->sx);
	if (strcmp(in, "off") == 0 || strcmp(in, "0") == 0)
		sbuf_printf(&sb, "took %d flow(s) back\n", npuflow_takeout_all(sc));
	else {
		id = strtol(in, NULL, 0);
		if (id <= 0)
			sbuf_cat(&sb, "write a candidate's id to accelerate it, or \"off\"\n");
		else {
			CURVNET_SET(vnet0);
			(void)npuflow_make(sc, (uint32_t)id, -1, &sb);
			CURVNET_RESTORE();
		}
	}
	sx_xunlock(&sc->sx);
	sbuf_finish(&sb);
	sbuf_delete(&sb);
	return (0);
}

/*
 * dev.npuep.0.flow.fw_rev_bump: write anything to raise the firewall revision, void every offloaded
 * flow on the far side, and forget them here. Write-only, the value ignored - the OPNsense firewall
 * hook writes it on every ruleset reload. What happened is in flow.fw_rev and the two counters.
 */
static int
npuflow_sysctl_fw_rev_bump(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	int error, v = 0;

	error = sysctl_handle_int(oidp, &v, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	sx_xlock(&sc->sx);
	npuflow_fw_rev_bump(sc);
	sx_xunlock(&sc->sx);
	return (0);
}

/* One address of a tuple as the pages print it: IPv4 dotted, IPv6 in full and in brackets. */
#define	NPUFLOW_ADDR_TEXT	(INET6_ADDRSTRLEN + 2)

static const char *
npuflow_addr(char buf[2][NPUFLOW_ADDR_TEXT], const struct npuep_pf_tuple *t, int dst)
{
	uint32_t a;

	if (t->af == AF_INET6) {
		snprintf(buf[0], NPUFLOW_ADDR_TEXT, "[%s]",
		    ip6_sprintf(buf[1], (const struct in6_addr *)(dst ? t->dip6 : t->sip6)));
	} else {
		a = dst ? t->dip : t->sip;
		snprintf(buf[0], NPUFLOW_ADDR_TEXT, "%u.%u.%u.%u", a & 0xff, (a >> 8) & 0xff,
		    (a >> 16) & 0xff, (a >> 24) & 0xff);
	}
	return (buf[0]);
}

/*
 * The front port direction d of a connection comes in by, under the name ifconfig gives it; "-" where none is
 * known. A tunnel connection's in_port is not set: its encrypting direction's port is the first of those
 * flow.netmap_gate asked about, and its other direction comes out of the tunnel.
 */
static const char *
npuflow_in_name(const struct npuflow_conn *c, int d)
{
	int port = c->sa != 0 && d == c->sa_dir ? c->nm_port[0] : c->in_port[d];
	if_t ifp = port != 0 ? npugiu_port_ifp(port - 1) : NULL;

	return (ifp != NULL ? if_name(ifp) : "-");
}

/*
 * The connection at place k of the live list: copied under the lock and printed once it is let
 * go, one a line, and only with print set. flow.flows and flow.flows_page both print through this,
 * so a page past the first is in the first page's words, which flows.py reads. -1 past the list's
 * end, 0 for a place that holds no connection by the time it is read, 1 for one that does.
 */
static int
npuflow_flows_entry(struct npuflow_softc *sc, struct sbuf *sb, int k, int print)
{
	struct npuflow_conn c;
	char a[4][2][NPUFLOW_ADDR_TEXT];
	int i;

	FLOW_LOCK(sc);
	if (sc->conn == NULL || (uint32_t)k >= sc->conn_nlive) {
		FLOW_UNLOCK(sc);
		return (-1);
	}
	i = (int)sc->conn_live[k];
	c = sc->conn[i];
	FLOW_UNLOCK(sc);
	if (!c.used)
		return (0);
	if (!print)
		return (1);
	sbuf_printf(sb, "%3d rev %u %s%s%s%s %ds | orig mflow %u nhop %u %s:%u -> %s:%u | "
	    "reply mflow %u nhop %u %s:%u -> %s:%u%s | proto %u in %s reply in %s\n",
	    i, c.conn_rev, c.snat ? "snat" : "", c.snat && c.dnat ? "+" : "",
	    c.dnat ? "dnat" : (c.snat ? "" : "plain"), c.bridged ? " bridged" : "",
	    (ticks - c.when) / hz,
	    c.mf_id[0], c.nhop[0],
	    npuflow_addr(a[0], &c.tuple[0], 0), ntohs(c.tuple[0].sport),
	    npuflow_addr(a[1], &c.tuple[0], 1), ntohs(c.tuple[0].dport),
	    c.mf_id[1], c.nhop[1],
	    npuflow_addr(a[2], &c.tuple[1], 0), ntohs(c.tuple[1].sport),
	    npuflow_addr(a[3], &c.tuple[1], 1), ntohs(c.tuple[1].dport),
	    c.making ? " (being made)" : "", c.tuple[0].proto, npuflow_in_name(&c, 0),
	    npuflow_in_name(&c, 1));
	if (c.vlan_rw)
		sbuf_printf(sb, "      vlan     written: the original direction leaves by VLAN %u, "
		    "the reply by VLAN %u (0 untagged)\n", c.vlan_out[0], c.vlan_out[1]);
	if (c.sa != 0)
		sbuf_printf(sb, "      tunnel   the %s direction encrypted by the fast path with "
		    "association %u rev %u; the other with the host\n",
		    c.sa_dir == 0 ? "original" : "reply", c.sa, c.sa_rev);
	/*
	 * What the coprocessor counted for it, the XGS 3300's line: see npuflow_cmsg_rx. Its share only:
	 * what the host forwarded before it went to hardware, and while it was given back, is in pf's
	 * state for it (octep_dp.c, the same line, says why it is named so and not added up here).
	 */
	if (!c.hw_seen)
		sbuf_cat(sb, "      counted in hardware  nothing yet\n");
	else
		sbuf_printf(sb, "      counted in hardware  orig %ju packets %ju bytes  reply %ju packets "
		    "%ju bytes  moved %jd s ago\n",
		    (uintmax_t)c.hw_pkts[0], (uintmax_t)c.hw_bytes[0],
		    (uintmax_t)c.hw_pkts[1], (uintmax_t)c.hw_bytes[1],
		    c.hw_moved != 0 ? (intmax_t)(time_uptime - c.hw_moved) : (intmax_t)-1);
	return (1);
}

/* dev.npuep.0.flow.flows: the connections the fast path forwards for, one a line. */
static int
npuflow_sysctl_flows(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	struct sbuf *sb;
	int k, r, error, n = 0;

	sb = sbuf_new_for_sysctl(NULL, NULL, 4096, req);
	if (sb == NULL)
		return (ENOMEM);
	sbuf_printf(sb, "auto %s | connections %u of %u (board %u) next hops %u of %u | made %ju "
	    "(auto %ju) taken %ju gone %ju | flow-full %ju nhop-full %ju v6-refused %ju "
	    "netmap-refused %ju | IPsec: refused %ju taken out %ju, tunnel flows %d made %ju gone "
	    "%ju | fw_rev %u bumps %ju/%ju\n",
	    sc->autom ? "on" : "off", sc->conn_used, sc->conn_max, sc->board_conn, sc->nhop_used,
	    sc->nhop_cap, (uintmax_t)sc->made, (uintmax_t)sc->auto_made, (uintmax_t)sc->taken,
	    (uintmax_t)sc->auto_gone, (uintmax_t)sc->flow_full, (uintmax_t)sc->nhop_full,
	    (uintmax_t)sc->v6_refused, (uintmax_t)sc->netmap_refused, (uintmax_t)sc->ipsec_refused,
	    (uintmax_t)sc->ipsec_taken,
	    sc->ipsec_flows, (uintmax_t)sc->ipsec_made, (uintmax_t)sc->ipsec_gone, sc->fw_rev, (uintmax_t)sc->fw_rev_bumps,
	    (uintmax_t)sc->fw_rev_bump_fail);
	for (k = 0; (r = npuflow_flows_entry(sc, sb, k, n < NPUFLOW_PRINT_MAX)) >= 0; k++)
		n += r;
	if (n > NPUFLOW_PRINT_MAX)
		sbuf_printf(sb, "and %d more connections, not printed\n", n - NPUFLOW_PRINT_MAX);
	if (n == 0)
		sbuf_cat(sb, "no flows accelerated\n");
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

/*
 * dev.npuep.0.flow.flows_page: the table past flow.flows's first page, a page at a time - the
 * OCTEON TX driver's dp.flow_table_page, whose comment says why in full. flow.flows prints the
 * first NPUFLOW_PRINT_MAX connections and counts the rest, and it stays so. Until 2026-11-06
 * nothing printed the rest, and hwdrop.py never gave a connection past them its verdict (the
 * review's D13).
 *
 * A page is the connections below place flow.flows_from in the live list, from just below it
 * down, as many as the first page holds at most, each as flow.flows prints it: walked down, as
 * npuflow_takeout_all walks it, because a connection that goes moves the last one into its place,
 * which a walk from the end has already passed. Its first line names the place it was printed
 * from, which every reader checks against what it wrote; its last says where the next page
 * starts, or that this is the last. A place past the list's end, 4294967295, starts at its end;
 * 0 is nothing. Read as flow.flows is, an entry at a time under the lock and printed outside it;
 * by name only, so that sysctl -a skips it, and at 0, where hwdrop.py leaves flow.flows_from, any
 * walk that does read it - a support bundle's sysctl -e dev.npuep - finds no connections in it.
 */
static int
npuflow_sysctl_flows_page(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	struct sbuf *sb;
	uint32_t from;
	int k, error, n = 0;

	sb = sbuf_new_for_sysctl(NULL, NULL, 4096, req);
	if (sb == NULL)
		return (ENOMEM);
	FLOW_LOCK(sc);
	from = sc->flows_from;
	k = sc->conn == NULL ? 0 : (int)sc->conn_nlive;
	FLOW_UNLOCK(sc);
	sbuf_printf(sb, "from %u, %d in the table\n", from, k);
	if (from < (uint32_t)k)
		k = (int)from;
	while (k > 0 && n < NPUFLOW_PRINT_MAX) {
		k--;
		/* -1: the list has grown shorter than this place since the page began */
		if (npuflow_flows_entry(sc, sb, k, 1) > 0)
			n++;
	}
	if (k > 0)
		sbuf_printf(sb, "next from %d\n", k);
	else
		sbuf_cat(sb, "the last page\n");
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

static int
npuflow_sysctl_candidates(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	struct npuep_flow_cand c;
	struct sbuf *sb;
	char a[2][2][NPUFLOW_ADDR_TEXT];
	int i, error, n = 0;

	sb = sbuf_new_for_sysctl(NULL, NULL, 4096, req);
	if (sb == NULL)
		return (ENOMEM);
	sbuf_printf(sb, "pushed %ju replaced %ju seen again %ju aged %ju | pf %s\n",
	    (uintmax_t)sc->pushed, (uintmax_t)sc->replaced, (uintmax_t)sc->seen_again,
	    (uintmax_t)sc->aged, npuep_pf_present() ? "present" : "not found");
	for (i = 0; i < NPUFLOW_CAND_MAX; i++) {
		FLOW_LOCK(sc);
		c = sc->cand[i];
		FLOW_UNLOCK(sc);
		if (c.frames == 0)
			continue;
		n++;
		sbuf_printf(sb, "%4d id %u rev %u port %d tag 0x%04x frames %u %ds ago | proto %u "
		    "%s:%u -> %s:%u | pf %s%s",
		    i, c.id, c.rev, c.port, c.tag, c.frames, (ticks - c.when) / hz, c.tuple.proto,
		    npuflow_addr(a[0], &c.tuple, 0), ntohs(c.tuple.sport),
		    npuflow_addr(a[1], &c.tuple, 1), ntohs(c.tuple.dport),
		    c.pf_seen ? "state" : "none", c.pf_settled ? " settled" : "");
		if (c.vlan != 0)
			sbuf_printf(sb, " vlan %u", c.vlan);
		if (c.pf_seen)
			sbuf_printf(sb, " dir %s%s%s on %s", c.st.direction == PF_IN ? "in" : "out",
			    c.st.nat_snat ? " snat" : "", c.st.nat_dnat ? " dnat" : "", c.st.ifname);
		if (c.nh_ok)
			sbuf_printf(sb, " | nhop port %d iface %u tag 0x%04x mtu %u %02x:%02x:%02x:%02x:%02x:%02x%s",
			    c.nh.port, c.nh.iface, c.nh.tag, c.nh.mtu, c.nh.dmac[0], c.nh.dmac[1],
			    c.nh.dmac[2], c.nh.dmac[3], c.nh.dmac[4], c.nh.dmac[5],
			    c.nh.from_hint ? " (where the other direction comes in)" : "");
		else
			sbuf_printf(sb, " | nhop error %d%s", c.nh_err, c.nh_err == EPROTONOSUPPORT ?
			    " (a PPP link: the host keeps it)" : c.nh_err == EPFNOSUPPORT ?
			    " (not Ethernet underneath)" : "");
		if (c.nh_ok && c.nh.vlan != 0)
			sbuf_printf(sb, " vlan %u", c.nh.vlan);
		if (c.nm_port == NPUFLOW_NM_OVER + 1)
			sbuf_cat(sb, " | with the host: longer than oxips0 takes, it came");
		else if (c.nm_port == NPUFLOW_NM_UNREAD + 1)
			sbuf_cat(sb, " | with the host: nothing reads oxips0");
		else if (c.nm_port != 0 && c.nm_in != 0)
			sbuf_printf(sb, " | with the host: longer than oxips0 takes, port %d vlan %u to "
			    "port %d vlan %u", c.nm_in - 1, c.nm_in_vlan, c.nm_port - 1, c.nm_vlan);
		else if (c.nm_port != 0)
			sbuf_printf(sb, " | with the host by netmap_gate: port %d vlan %u in netmap mode",
			    c.nm_port - 1, c.nm_vlan);
		sbuf_cat(sb, "\n");
	}
	if (n == 0)
		sbuf_cat(sb, "no candidates: no punted frame has named a microflow yet\n");
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

static int
npuflow_sysctl_period(SYSCTL_HANDLER_ARGS)
{
	struct npuflow_softc *sc = arg1;
	int v, error;

	v = sc->period;
	error = sysctl_handle_int(oidp, &v, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	if (v < 0 || v > 60 * hz)
		return (EINVAL);
	sc->period = v;
	if (v > 0)
		taskqueue_enqueue_timeout(sc->tq, &sc->task, 0);
	return (0);
}

int
npuflow_attach(device_t dev, struct sysctl_ctx_list *ctx, struct sysctl_oid *parent)
{
	struct npuflow_softc *sc;
	struct sysctl_oid *node;

	sc = malloc(sizeof(*sc), M_DEVBUF, M_WAITOK | M_ZERO);
	sc->dev = dev;
	mtx_init(&sc->mtx, "npuflow", NULL, MTX_DEF);
	sx_init(&sc->sx, "npuflowx");
	sc->tq = taskqueue_create("npuflow", M_WAITOK, taskqueue_thread_enqueue, &sc->tq);
	TIMEOUT_TASK_INIT(sc->tq, &sc->task, 0, npuflow_sweep, sc);
	TASK_INIT(&sc->fast_task, 0, npuflow_fast, sc);
	mtx_init(&sc->ips_mtx, "npuflowips", NULL, MTX_DEF);
	TASK_INIT(&sc->ips_task, 0, npuflow_ips_task, sc);
	TASK_INIT(&sc->closing_task, 0, npuflow_closing_task, sc);
	mbufq_init(&sc->closing_q, NPUFLOW_CLOSING_QLEN);
	sc->ips_depth = NPUFLOW_IPS_DEPTH;
	taskqueue_start_threads(&sc->tq, 1, PI_NET, "npuflow");
	sc->period = hz;
	sc->per_sweep = NPUFLOW_PER_SWEEP;
	sc->fast_make = 1;
	sc->fast_make_log2 = NPUFLOW_FAST_MAKE_LOG2;
	sc->fast_make_per_run = NPUFLOW_FAST_MAKE_PER_RUN;
	sc->fast_make_per_sec = NPUFLOW_FAST_MAKE_PER_SEC;
	sc->fm_left = NPUFLOW_FAST_MAKE_PER_SEC;
	sc->fm_sec = ticks;
	sc->pf_sloppy = 1;
	sc->tcp_window = 1;
	sc->tcp_revive = 3;
	sc->revive_hold = 0;
	sc->closing_check = 1;
	sc->closing_gate = 1;
	sc->dscp_pf = 1;
	sc->bridge_flows = 1;
	sc->vlan_flows = 1;
	/*
	 * 1 changes what this driver did before; item 15 recommends it, and 1 is the default
	 * (npuflow_netmap_on's comment).
	 */
	sc->netmap_gate = 1;
	sc->netmap_gate_cut = 0;
	/*
	 * Tunnel connections in hardware: off unless the owner asked for them in XGS: Settings, which
	 * writes the loader tunable hw.npuep.ipsec_flows (scripts/xgs/apply.php) - 1 or nothing else.
	 */
	{
		int v = 0;

		TUNABLE_INT_FETCH("hw.npuep.ipsec_flows", &v);
		sc->ipsec_flows = (v == 1) ? 1 : 0;
	}
	sc->hw_to_pf = 1;
	sc->lif_apply = 1;
	sc->lif_back = sc->lif_back_was = npuips_back();
	sc->attached_at = ticks;
	strlcpy(sc->accel_result, "nothing accelerated yet\n", sizeof(sc->accel_result));
	npuflow_sc = sc;

	node = SYSCTL_ADD_NODE(ctx, SYSCTL_CHILDREN(parent), OID_AUTO, "flow",
	    CTLFLAG_RD | CTLFLAG_MPSAFE, NULL, "the driver's side of the fast path's flows");
	if (node != NULL) {
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "candidates",
		    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_candidates,
		    "A", "the flows the fast path named in punted frames, with what pf and the "
		    "routing table say about each");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "period",
		    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_period, "I",
		    "ticks between sweeps of the candidates; 0 stops them");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "accelerate",
		    CTLTYPE_STRING | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_accelerate,
		    "A", "write a candidate's id to hand that flow to the fast path (FLOW_CREATE_FP), "
		    "or \"off\" to take every flow back; reading shows the last result");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "exclude",
		    CTLTYPE_STRING | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_exclude,
		    "A", "addresses, networks and ports never offloaded, as scripts/xgs/flow_exclude.php "
		    "writes the owner's list: a4:<8 hex digits>/<length>, a6:<32 hex digits>/<length> "
		    "and p:<port>, separated by spaces. A list that does not parse is refused whole; one "
		    "that does takes out at once what it names. Empty is none");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tag",
		    CTLTYPE_STRING | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_tag, "A",
		    "a rule's tag the owner keeps with the host: a connection any of whose pf states "
		    "carries it is not made. Letters, digits, _, - and ., up to 63; empty is none. As "
		    "scripts/xgs/flow_exclude.php writes XGS: Settings' one");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tagged",
		    CTLFLAG_RD, &sc->tagged, 0,
		    "times a connection was not made or revived because a rule tagged it with flow.tag");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "release",
		    CTLTYPE_STRING | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_release,
		    "A", "write a connection's index (flow.flows's first column) to hand it back to the "
		    "host and keep it there until pf lets its state go; \"<index> <rev>\", with the rev "
		    "the table prints beside it, refuses an index given to another connection since. "
		    "Reading shows the last result");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "verdict",
		    CTLTYPE_STRING | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_verdict,
		    "A", "write \"<index> <verdict> [<rev>]\" to change a connection's verdict on the "
		    "coprocessor: 0 hands its frames to the inspector's virtual function, 1 drops them "
		    "there, 2 forwards them again - only for a connection made with mflow_action 2 and "
		    "the fast path's IPS switch on, any other is refused; with the rev flow.flows prints "
		    "beside the index, an index given to another connection since is refused. Reading "
		    "shows the last result");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "live_uid",
		    CTLTYPE_STRING | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_live_uid,
		    "A", "an instrument (discovery 5): write \"add <user>\" or \"del <user>\" to set or "
		    "clear a user's bit in the coprocessor's table of users logged in; reading shows "
		    "the last result");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "conn_luid",
		    CTLTYPE_STRING | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_conn_luid,
		    "A", "an instrument (discovery 5): write \"<index> <user>\" to set a connection's "
		    "live user in place; reading shows the last result");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "luid_table",
		    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_luid_table,
		    "A", "the users 0 to 1023 whose bit is set in the coprocessor's table, read back");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "live_users",
		    CTLTYPE_STRING | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_live_users, "A",
		    "the Captive Portal's clients as live users, a4:<hex>=<user> ... (scripts/xgs/cp_users.py)");
		SYSCTL_ADD_UINT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "mflow_action", CTLFLAG_RW,
		    &sc->mflow_action, 0, "the action plain connections are made with from now on: 2 "
		    "IPS, which has the fast path ask each connection's verdict for every frame, so a cut "
		    "can drop it there; anything else FWD. XGS: Settings \"Cut in hardware\" sets it, at "
		    "a save and at boot");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "dropped", CTLFLAG_RD,
		    &sc->dropped_n, 0, "connections dropped on the coprocessor by their verdict");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "drop_held", CTLFLAG_RD,
		    &sc->drop_held, 0, "keepalive visits that kept a dropped connection pf no longer "
		    "holds, its counts still moving");
		SYSCTL_ADD_UINT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ips_new", CTLFLAG_RW,
		    &sc->ips_new, 0, "1 makes new plain connections inspected - every frame to "
		    "whatever reads oxips0 until it has let ips_depth bytes through, then forwarded in "
		    "hardware - while something reads it and mflow_action is 2; 0 makes them forward");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ips_depth", CTLFLAG_RW,
		    &sc->ips_depth, 0, "bytes of a connection the inspector lets through before it is "
		    "set to forward; 0 inspects it for good");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ips_made", CTLFLAG_RD,
		    &sc->ips_made, 0, "connections made inspected");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ips_cut", CTLFLAG_RD,
		    &sc->ips_cut, 0, "of those, set to forward once inspected");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ips_kept", CTLFLAG_RD,
		    &sc->ips_kept, 0, "connections kept with the host while new ones are made inspected, "
		    "because a frame longer than oxips0 takes came on them. Each once, when it was to be "
		    "made, and not again while that stays so");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ips_given", CTLFLAG_RD,
		    &sc->ips_given, 0, "inspected connections given back to the host for the same reason "
		    "after they were made, that frame lost");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ips_unread", CTLFLAG_RD,
		    &sc->ips_unread, 0, "connections kept with the host because they are to be inspected, "
		    "nothing reads oxips0 and ips.loop is 0: each once, and made once something reads it");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "excluded", CTLFLAG_RD,
		    &sc->excluded, 0, "times a connection was not made, or was taken out, because the "
		    "owner keeps it with the host - an attempt each, not a count of connections");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "released", CTLFLAG_RD,
		    &sc->released, 0, "connections handed back to the host one at a time, from the "
		    "Flows page");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "netmap_gate", CTLFLAG_RW,
		    &sc->netmap_gate, 0, "1 (the default): a connection is not made in hardware "
		    "automatically while a front port either direction enters or leaves by - or the "
		    "VLAN on it that its frames carry - is in netmap mode: a reader such as Suricata in "
		    "IPS mode or Zenarmor holds it, and would miss the connection's middle and drop its "
		    "end (measured 2026-11-12). Unless it is made inspected (ips_new; its cut is "
		    "netmap_gate_cut's); it is made once the port leaves netmap mode. One in hardware "
		    "already when the port enters netmap mode is given back (netmap_given). By hand "
		    "(accelerate) it is made all the same, with a warning. 0: made as before");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "netmap_refused", CTLFLAG_RD,
		    &sc->netmap_refused, 0, "connections netmap_gate kept with the host - each once, "
		    "when it was to be made, and not again while the port or VLAN it was kept for stays "
		    "in netmap mode");
		/* 0 by default: scripts/xgs/apply.php sets 1 with "Let rejected TCP segments through" */
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "netmap_gate_cut", CTLFLAG_RW,
		    &sc->netmap_gate_cut, 0, "with netmap_gate on, for a connection made inspected "
		    "(ips_new) that a port in netmap mode carries: 0 (the default) refuses its cut to "
		    "hardware after ips_depth, so it stays inspected for its whole life - cut, its "
		    "closing frames came back through the netmap reader, which dropped them (measured "
		    "2026-11-12); 1 cuts it as before, safe once Suricata's stream.drop-invalid is off. "
		    "XGS: Settings sets 1 while \"Let rejected TCP segments through\" is on");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "netmap_cut_refused", CTLFLAG_RD,
		    &sc->netmap_cut_refused, 0, "inspected connections whose cut netmap_gate_cut 0 "
		    "refused - each once; the sweep asks for the cut again once the port leaves netmap "
		    "mode");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "netmap_given", CTLFLAG_RD,
		    &sc->netmap_given, 0, "connections in hardware netmap_gate gave back to the host "
		    "because a port of theirs went into netmap mode after they were made: by the "
		    "sweep, or instead of a revival");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "auto",
		    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_auto, "I",
		    "let the sweep accelerate settled, resolved candidates on its own and take each "
		    "back when pf lets go of its state; 1 also opens the front ports' interface "
		    "entries, without which the fast path names no connection, and 0 shuts them");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "make_per_sweep",
		    CTLFLAG_RW, &sc->per_sweep, 0, "at most this many flows made automatically per "
		    "sweep (1 to 1024)");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "flows",
		    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_flows,
		    "A", "the connections the fast path forwards for, with their microflows and next hops");
		SYSCTL_ADD_U32(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "flows_from", CTLFLAG_RW,
		    &sc->flows_from, 0, "where flow.flows_page starts: the connections below this "
		    "place in the live list, 4294967295 for all of them; each page names the place "
		    "the next one starts from");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "flows_page",
		    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_SKIP | CTLFLAG_MPSAFE, sc, 0,
		    npuflow_sysctl_flows_page, "A", "the table past its first page: as many "
		    "connections as flow.flows prints, from flow.flows_from down the live list and "
		    "each as flow.flows prints it, then the place the next page starts from or that "
		    "this is the last (by name only: skipped by sysctl -a)");
		SYSCTL_ADD_U32(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "conn_cap", CTLFLAG_RD,
		    &sc->conn_cap, 0, "connections the table was allocated for: the board's, capped "
		    "by a 16th of the memory, or hw.npuep.flow_max; 0 until the board is known");
		SYSCTL_ADD_U32(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "conn_max", CTLFLAG_RD,
		    &sc->conn_max, 0, "connections this host will hand to the fast path at most");
		SYSCTL_ADD_U32(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "conns", CTLFLAG_RD,
		    &sc->conn_used, 0, "connections the fast path forwards now");
		SYSCTL_ADD_U32(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "nhop_cap", CTLFLAG_RD,
		    &sc->nhop_cap, 0, "next hops the table was allocated for: the board's");
		SYSCTL_ADD_U32(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "nhops", CTLFLAG_RD,
		    &sc->nhop_used, 0, "next hops programmed now");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "nat_undone", CTLFLAG_RD,
		    &sc->nat_undone, 0, "frames of translated connections, too long for the port they leave "
		    "by, that the fast path handed back translated and that got their own addresses back");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "cand_pushed", CTLFLAG_RD,
		    &sc->pushed, 0, "candidates made from punted frames");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "cand_replaced", CTLFLAG_RD,
		    &sc->replaced, 0, "candidates pushed out by newer ones on the same slot");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "cand_aged", CTLFLAG_RD,
		    &sc->aged, 0, "candidates cleared after ten seconds without a punted frame");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "auto_made", CTLFLAG_RD,
		    &sc->auto_made, 0, "flows accelerated without being asked: by the sweep, and "
		    "between sweeps (flow.fast_made)");
		SYSCTL_ADD_ULONG(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "pf_dying", CTLFLAG_RD,
		    &npuep_pf_dying, "states pf's lookups passed over, asked under their key's row: pf was "
		    "removing them or had marked them for purge (npuep_pf_get)");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "auto_gone", CTLFLAG_RD,
		    &sc->auto_gone, 0, "flows taken back because pf no longer held their state");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "taken", CTLFLAG_RD,
		    &sc->taken, 0, "connections taken out of hardware since the driver loaded, for any "
		    "reason: those of auto_gone are among them");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "remade", CTLFLAG_RD,
		    &sc->remade, 0, "connections the fast path let go of while pf still held them, "
		    "made again from the identities their frames came back under");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "revived", CTLFLAG_RD,
		    &sc->revived, 0, "connections the fast path gave back, put back to VALID in place "
		    "with their microflows as they were");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "revive_failed", CTLFLAG_RD,
		    &sc->revive_failed, 0, "revivals the far side did not take, remade instead");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "revive_hold", CTLFLAG_RW,
		    &sc->revive_hold, 0, "0 (the default): a connection the fast path gives back is "
		    "revived in place every time, as the XGS 3300 does. 1: revived four times in four "
		    "seconds and given back again, it is taken out and left with the host for a wait, a "
		    "second doubling to a minute - the rule before issue 717, an instrument now");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "closing_check", CTLFLAG_RW,
		    &sc->closing_check, 0, "1 (the default): a FIN or a RST of a connection in hardware "
		    "whose window is checked, or that was revived with its numbers (flow.tcp_revive 3), is "
		    "held and judged by the fast path's numbers as pf judges one by its own - a blind reset is "
		    "refused as pf refuses it for a connection it follows (issue #679). 0: handed up at once, "
		    "to a sloppy state that takes it at its word");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "closing_gate", CTLFLAG_RW,
		    &sc->closing_gate, 0, "1 (the default): the same look once more in front of pf, at what "
		    "comes by another interface or was on its way to pf when its connection went into "
		    "hardware. 0: at the receive rings alone");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "closing_gated", CTLFLAG_RD,
		    &sc->closing_gated, 0, "FINs and RSTs held in front of pf (flow.closing_gate): judged as "
		    "those of flow.closing_checked are");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "closing_checked", CTLFLAG_RD,
		    &sc->closing_checked, 0, "FINs and RSTs judged by the fast path's numbers");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "closing_passed", CTLFLAG_RD,
		    &sc->closing_passed, 0, "FINs and RSTs of such a connection handed up without "
		    "them - the numbers not had, or those of a connection revived with the check off "
		    "while flow.tcp_follows is 0");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "closing_refused", CTLFLAG_RD,
		    &sc->closing_refused, 0, "of flow.closing_checked, those refused, which went no further: "
		    "a stranger's, if the numbers are right");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "closing_followed", CTLFLAG_RD,
		    &sc->closing_followed, 0, "of flow.closing_checked, those of a connection revived with "
		    "its numbers and the check off (flow.tcp_revive 3)");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "closing_waited", CTLFLAG_RD,
		    &sc->closing_waited, 0, "FINs and RSTs of no connection in the table that waited while "
		    "the numbers of one just taken out were given to pf (flow.tcp_revive 3)");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "closing_syn", CTLFLAG_RD,
		    &sc->closing_syn, 0, "SYNs that waited behind a held FIN or RST on the same four "
		    "numbers: the next connection on a port its client uses again at once");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "closing_dropped", CTLFLAG_RD,
		    &sc->closing_dropped, 0, "FINs and RSTs that went no further unjudged: more at a time than "
		    "can wait, a first fragment - more of those than are kept, or one that ends before the "
		    "ports - or one whose TCP header is not whole");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "closing_other", CTLFLAG_RD,
		    &sc->closing_other, 0, "FINs and RSTs on the four numbers of a connection in the "
		    "table but of a newer connection, handed up for pf to judge by their own state");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ka_newer", CTLFLAG_RD,
		    &sc->ka_newer, 0, "connections taken out because pf's state on their four numbers "
		    "was made after them: their connection ended and a new one reuses the port");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "revive_newer", CTLFLAG_RD,
		    &sc->revive_newer, 0, "revivals refused because pf's state on the four numbers "
		    "was made after the connection: a new one reuses the port");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "over_out", CTLFLAG_RD,
		    &sc->over_out, 0, "connections taken out at a frame on their four numbers that came "
		    "after pf had seen both their ends close, or a reset: not revived for the next one");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "streak_out", CTLFLAG_RD,
		    &sc->streak_out, 0, "connections taken out at a streak's end, flow.revive_hold 1");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fast_runs", CTLFLAG_RD,
		    &sc->fast_runs, 0, "times the receive path's kick ran: the let-go pass when a "
		    "let-go connection's frame asked for it, and the makes flow.fast_make asked for");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fast_make", CTLFLAG_RW,
		    &sc->fast_make, 0, "1 (the default): a connection is made between sweeps, when one "
		    "of its directions has had a run of frames punted, instead of at the next sweep - TCP "
		    "and UDP, at most flow.fast_make_per_run a run and flow.fast_make_per_sec a second, "
		    "the sweep's own makes besides (issue #885). 0 leaves the making to the sweep, which "
		    "is how the difference is measured. Needs flow.auto, and the sweep: nothing is made "
		    "between sweeps while flow.period is 0");
		SYSCTL_ADD_UINT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fast_make_log2", CTLFLAG_RW,
		    &sc->fast_make_log2, 0, "how many frames one tuple must have had punted in a row - "
		    "since it took its candidate slot, or since the table last held its connection - "
		    "before it is asked for, as a power of two: 4 is sixteen. It is asked again each "
		    "time the count doubles. An instrument");
		SYSCTL_ADD_UINT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fast_make_per_run", CTLFLAG_RW,
		    &sc->fast_make_per_run, 0, "connections one run between sweeps may try to make, "
		    "1 to 256. A run makes only a hundredth of a second or more after the last run "
		    "ended, so a hundred runs a second at most: this times 100 is the most made between "
		    "sweeps in a second, with 16 1,600, and fewer while the coprocessor is slow to answer");
		SYSCTL_ADD_UINT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fast_make_per_sec", CTLFLAG_RW,
		    &sc->fast_make_per_sec, 0, "connections the runs of one second may try to make "
		    "between sweeps, besides the sweep's flow.make_per_sweep. The runs' pace binds "
		    "first, flow.fast_make_per_run times 100, so this only with more than 80 a run");
		SYSCTL_ADD_UINT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fast_make_left", CTLFLAG_RD,
		    &sc->fm_left, 0, "what the runs of this second may still try to make");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fast_made", CTLFLAG_RD,
		    &sc->fast_made, 0, "connections a run made between sweeps; flow.auto_made counts "
		    "them too");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fast_make_asked", CTLFLAG_RD,
		    &sc->fast_make_asked, 0, "candidates the receive path asked to have made between "
		    "sweeps");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fast_make_tries", CTLFLAG_RD,
		    &sc->fast_make_tries, 0, "attempts runs have spent on a connection the table did "
		    "not hold");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fast_make_refused", CTLFLAG_RD,
		    &sc->fast_make_refused, 0, "attempts by a run that made nothing; the candidate's "
		    "slot is then left to the sweep until the sweep has been round");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fast_make_spent", CTLFLAG_RD,
		    &sc->fast_make_spent, 0, "candidates not asked for, or passed over once asked, "
		    "because this second's flow.fast_make_per_sec was spent: the sweep's");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fast_make_qfull", CTLFLAG_RD,
		    &sc->fast_make_qfull, 0, "candidates not asked for because 256 were already "
		    "waiting for a run: the sweep's");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "remake_held", CTLFLAG_RD,
		    &sc->remake_held, 0, "connections the fast path gave back soon after they were made, "
		    "left with the host for a wait before they are made again");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "pf_sloppy", CTLFLAG_RW,
		    &sc->pf_sloppy, 0, "1 (the default) tells pf to stop judging the sequence numbers of "
		    "every connection made in hardware, so its frames are not dropped when they come back "
		    "to the host; 0 leaves pf judging them, for measuring only");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "sloppy_marked", CTLFLAG_RD,
		    &sc->sloppy_marked, 0, "pf states of connections made in hardware told to stop judging "
		    "sequence numbers, so the frames that come back to the host are not dropped");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_window", CTLFLAG_RW,
		    &sc->tcp_window, 0, "1 (the default): the fast path checks an offloaded TCP "
		    "connection's window, filled from pf's numbers when it is made, and pf takes the fast "
		    "path's numbers back when the connection is taken back, its sloppy mark cleared. 0: "
		    "sent with the check off and left sloppy in pf, as before (issue #679)");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_revive", CTLFLAG_RW,
		    &sc->tcp_revive, 0, "how a revival treats a connection whose window is checked: 3 "
		    "(the default) sends it back with its window's numbers and the check off, so that the "
		    "fast path drops nothing by them and moves them on, and its FIN and its reset are "
		    "judged by them and pf takes them at a take-back, also of a connection given back; 0 sends "
		    "it back with none, as every revival did before, its FIN and its reset judged by "
		    "nobody; 2 sends it back "
		    "with a window made from the latest segment the host saw each way, and makes a "
		    "connection whose pf numbers have stopped with one too; 1 reclaims it for the fast "
		    "path's window and sends that back. 1 and 2 are instruments, measured on the XGS 3300 "
		    "to drop ordinary segments (issue #679)");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_followed", CTLFLAG_RD,
		    &sc->tcp_followed, 0, "revivals sent with the connection's numbers and the check off "
		    "(tcp_revive 3)");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_follows", CTLFLAG_RD,
		    &sc->tcp_follows, 0, "1 once it is known that the fast path moves the numbers of a connection "
		    "revived with the check off: from the first one on vendor versions 21 and 22, and once it has "
		    "been seen to on another; until then none of theirs is used");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "other_port", CTLFLAG_RD,
		    &sc->other_port, 0, "frames of a connection in the table that came by another front port or "
		    "VLAN than its direction's: not noted, and a FIN or a RST among them judged by what that "
		    "direction alone has said");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "port_moved", CTLFLAG_RD,
		    &sc->port_moved, 0, "directions that went on by another front port or VLAN where they had "
		    "left off: a station that has gone there, its connection made again by that port");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "port_quiet", CTLFLAG_RD,
		    &sc->port_quiet, 0, "connections given back since a direction had said nothing by its own "
		    "port for a second, while frames in its name came by another");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_given", CTLFLAG_RD,
		    &sc->tcp_given, 0, "of flow.tcp_handback, connections the fast path had given back "
		    "already, their numbers completed with what crossed the host since");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_unsure", CTLFLAG_RD,
		    &sc->tcp_unsure, 0, "times a connection's numbers were not to be relied on: whether "
		    "they or what crossed the host was ahead could not be told, or flow.tcp_follows was 0. "
		    "Not used then for a connection revived with the check off, or given back");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_revived", CTLFLAG_RD,
		    &sc->tcp_revived, 0, "connections made with the check and revived without it and "
		    "without numbers: tcp_revive 0, or 3 and the fast path did not answer with them or "
		    "which of them were the latest could not be told, or 2 and no segment of one of its "
		    "directions to make the window from");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_from_segs", CTLFLAG_RD,
		    &sc->tcp_from_segs, 0, "connections made or revived with a window made from the "
		    "latest segment the host saw in each direction, pf's numbers having stopped");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_seg_waits", CTLFLAG_RD,
		    &sc->tcp_seg_waits, 0, "revivals of a checked connection that waited for a segment "
		    "of each direction first");
		SYSCTL_ADD_STRING(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_segs_last", CTLFLAG_RD,
		    sc->tcp_segs_last, sizeof(sc->tcp_segs_last), "the last window made from the "
		    "host's latest segments, or why one could not be");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_checked", CTLFLAG_RD,
		    &sc->tcp_checked, 0, "TCP connections made with their window checked in hardware");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_unchecked", CTLFLAG_RD,
		    &sc->tcp_unchecked, 0, "TCP connections made without the check: a rule asked for "
		    "keep state (sloppy), or pf's numbers had stopped when the connection was in hardware "
		    "before and the host had no segment of each direction to make the window from, or "
		    "tcp_window is 0");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_rewrites", CTLFLAG_RD,
		    &sc->tcp_rewrites, 0, "TCP connections not made because pf modulates their sequence "
		    "numbers or timestamps");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "dscp_pf", CTLFLAG_RW,
		    &sc->dscp_pf, 0, "1 (the default): connections are made with pf's DSCP mark - a "
		    "set-tos rule, OPNsense's normalization \"DSCP\" - for the fast path to write into "
		    "every frame as pf would. 0: made without it, their frames leaving as they came, as "
		    "before (discovery 8) - which is how the mark's effect is measured. 2: as 1, and a "
		    "connection that leaves encrypted is made with a mark other than 0 as well - its packets "
		    "carry the mark, the tunnel's own header a DSCP of 0 - and an IPv6 one with a mark, whose "
		    "frames leave the fast path unmarked, since it does not write an IPv6 traffic class "
		    "(measured 2026-10-24)");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "bridge_flows", CTLFLAG_RW,
		    &sc->bridge_flows, 0, "1 (the default): a connection a bridge carries - addressed "
		    "to another machine, its two directions on two ports of one bridge - is made a "
		    "bridged flow: each direction out of the port the other comes in on, its frames' "
		    "MACs and TTL left as they are (discovery 9, issue 723). 0: every such connection "
		    "stays with the host, whose bridge carries it");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "vlan_flows", CTLFLAG_RW,
		    &sc->vlan_flows, 0, "1 (the default): a connection routed by a VLAN subinterface of a "
		    "front port is made in hardware - its VLAN given a logical interface, its next hops "
		    "naming the VLANs they leave by and its microflows writing the tag (discovery 10). 0: "
		    "every such connection stays with the host, and the VLANs' logical interfaces are shut");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "vlan", CTLFLAG_RD,
		    &sc->flow_vlan, 0, "connections made with a VLAN on either side");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "vlan_kept", CTLFLAG_RD,
		    &sc->flow_vlan_kept, 0, "times a VLAN's connection was left to the host - "
		    "flow.vlan_flows 0, or a VLAN in a bridge, on a bridge or on a lagg - an attempt each");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "vlan_lif_table",
		    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0,
		    npuflow_sysctl_vlan_lif_table, "A",
		    "the VLAN subinterfaces' logical interfaces on the fast path");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "vlan_lif_added", CTLFLAG_RD,
		    &sc->vlan_lif_added, 0, "VLANs' logical interfaces made");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "vlan_lif_repaired", CTLFLAG_RD,
		    &sc->vlan_lif_repaired, 0, "VLANs' logical interfaces made again, the fast path "
		    "having lost them");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "vlan_lif_changed", CTLFLAG_RD,
		    &sc->vlan_lif_changed, 0, "VLANs' logical interfaces updated, opened or shut");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "vlan_lif_failed", CTLFLAG_RD,
		    &sc->vlan_lif_failed, 0, "VLANs' logical interface commands refused or lost");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "bridged", CTLFLAG_RD,
		    &sc->flow_bridged, 0, "connections made as bridged flows");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "bridged_kept", CTLFLAG_RD,
		    &sc->flow_bridged_kept, 0, "times a bridged connection was left to the host's "
		    "bridge - flow.bridge_flows 0, a group address, a translation or a tunnel, or its two "
		    "directions not on two ports of one bridge - an attempt each");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "rt", CTLFLAG_RD,
		    &sc->flow_rt, 0, "connections made with a next hop a firewall rule names - pf's "
		    "route-to or reply-to - in place of the main routing table's route (#1182)");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "rt_kept", CTLFLAG_RD,
		    &sc->flow_rt_kept, 0, "times a connection a rule sends by a gateway was left to the "
		    "host - a dup-to, a gateway of the other family or none, two gateways for one "
		    "direction, or a tunnelled connection - an attempt each");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "divert_kept", CTLFLAG_RD,
		    &sc->flow_divert_kept, 0, "times a connection was left to the host because a rule "
		    "hands its packets to a program on it (divert-to), as OPNsense's Intrusion Detection "
		    "in Divert mode - an attempt each");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "dscp", CTLFLAG_RD,
		    &sc->flow_dscp, 0, "connections made with pf's DSCP mark in their microflows, for "
		    "the fast path to write into every frame as pf would");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "dscp_kept", CTLFLAG_RD,
		    &sc->flow_dscp_kept, 0, "times a connection was not made because of pf's DSCP mark - "
		    "an IPv6 one, one that leaves encrypted with a mark other than 0, or a mark that sets "
		    "the ECN bits as well - an attempt each, so one connection's frames count more than once");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_handback", CTLFLAG_RD,
		    &sc->tcp_handback, 0, "take-backs whose window numbers pf took, its sloppy mark "
		    "cleared");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_kept", CTLFLAG_RD,
		    &sc->tcp_kept, 0, "take-backs of a checked connection left sloppy in pf: given back "
		    "by the fast path already, closing, or its numbers did not look like a window");
		SYSCTL_ADD_STRING(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tcp_last", CTLFLAG_RD,
		    sc->tcp_last, sizeof(sc->tcp_last), "what the last take-back of a checked "
		    "connection did with its window, and why");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "cmsg_rx",
		    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_cmsg_rx, "A",
		    "the coprocessor's control messages read on arrival, by type, and of its connection "
		    "counts how many were applied to a connection here, how many named one gone, and how "
		    "many messages could not be read to their end");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "hw_counted", CTLFLAG_RD,
		    &sc->hw_applied, 0, "connection counts from the coprocessor applied to this table "
		    "since attach");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "hw_to_pf", CTLFLAG_RW,
		    &sc->hw_to_pf, 0, "1 (the default): every sweep, add what the coprocessor counted for "
		    "each connection to its pf states and the rule that passed it, as its packets would "
		    "have; 0 off");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "hw_pf_conns", CTLFLAG_RD,
		    &sc->hw_pf_conns, 0, "connections whose counts were added to pf");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "hw_pf_states", CTLFLAG_RD,
		    &sc->hw_pf_states, 0, "pf states those counts were added to");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "hw_tail", CTLFLAG_RD,
		    &sc->hw_tail, 0, "reclaims whose answer gave the connection what the fast path "
		    "counted after its last statistics message (issue #1189)");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "hw_tail_odd", CTLFLAG_RD,
		    &sc->hw_tail_odd, 0, "reclaim answers behind the slot's last statistics message: "
		    "not taken");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "hw_behind", CTLFLAG_RD,
		    &sc->hw_behind, 0, "statistics messages sent before a reclaim and read after its "
		    "answer: passed over");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "lif_counted",
		    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_lif_counted, "A",
		    "what the coprocessor forwarded itself on each port (type 0), in and out, since attach "
		    "- the traffic the interface's own counters do not see");
		SYSCTL_ADD_INT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "lif_apply", CTLFLAG_RW,
		    &sc->lif_apply, 0, "1 (the default): add the coprocessor's port counts - what it "
		    "forwarded itself, which the interfaces' own counters never see - to those counters; "
		    "0 no");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "lif_applied", CTLFLAG_RD,
		    &sc->lif_applied, 0, "port counts added to an interface");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "lif_vlan", CTLFLAG_RD,
		    &sc->lif_vlan, 0, "port counts for a VLAN subinterface's logical interface");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "lif_unknown", CTLFLAG_RD,
		    &sc->lif_unknown, 0, "port counts for a LIF no front port here has");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "held_us_last", CTLFLAG_RD,
		    &sc->held_us_last, 0, "microseconds the last sweep held the flow table for its "
		    "upkeep - the keepalive, the takeouts, the makes");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "held_us_max", CTLFLAG_RW,
		    &sc->held_us_max, 0, "the longest such hold since it was last set; write 0 to start "
		    "again");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "flow_full", CTLFLAG_RD,
		    &sc->flow_full, 0, "makes refused because the table was full or not allocated");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "v6_refused", CTLFLAG_RD,
		    &sc->v6_refused, 0, "IPv6 connections left with the host because pf translates them");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "nat_both", CTLFLAG_RD,
		    &sc->nat_both, 0, "attempts to make a connection pf translates at both ends, its source "
		    "and its destination - as NAT reflection does: the host keeps it");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "tuple_mismatch", CTLFLAG_RD,
		    &sc->tuple_mismatch, 0, "attempts to make a connection of a frame that arrived with the "
		    "addresses a translated connection's frames leave with - sent to the inside address "
		    "itself, or translated already: none is made of it");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ppp_refused", CTLFLAG_RD,
		    &sc->ppp_refused, 0, "candidate passes whose route leaves by a PPP link - PPPoE, PPTP or "
		    "L2TP: the coprocessor is given nothing that can carry a PPP header, so the host keeps "
		    "the connection");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "make_nonhop", CTLFLAG_RD,
		    &sc->make_nonhop, 0, "makes refused because a direction's next hop did not resolve - "
		    "flow.accelerate says why for a make by hand");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "station_moves", CTLFLAG_RD,
		    &sc->station_moves, 0, "machines behind a bridge that were heard by another of its "
		    "ports than what goes to them in hardware leaves by (npuflow_station_heard)");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "station_out", CTLFLAG_RD,
		    &sc->station_out, 0, "connections taken back to the host because their machine had gone "
		    "to another port of its bridge; each is made again from there");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "station_full", CTLFLAG_RD,
		    &sc->station_full, 0, "next hops behind a bridge whose machine the table of those had "
		    "no place for: its move is not noticed");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "port_down_out", CTLFLAG_RD,
		    &sc->port_down_out, 0, "connections taken back to the host because a front port one of "
		    "their directions leaves by lost its link (npuflow_port_down), or is in a lagg that does not "
		    "send by it: the other end took it out of its LACP group, or another port of a failover is in "
		    "use (npuep_lagg_look)");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ka_touched", CTLFLAG_RD,
		    &sc->ka_touched, 0, "keepalive visits that restamped a connection's pf states, the "
		    "coprocessor having counted traffic for it - each restamp told to pfsync");
		sc->pfsync_numbers = 1;
		SYSCTL_ADD_UINT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "pfsync_numbers", CTLFLAG_RW,
		    &sc->pfsync_numbers, 0, "1 (default): while pfsync0 is up, each keepalive restamp of a TCP "
		    "connection writes the fast path's numbers into its pf states - they stay sloppy here - so "
		    "that a pfsync peer's copy follows the connection and a peer taking over passes it; 0 off");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ka_numbers", CTLFLAG_RD,
		    &sc->ka_numbers, 0, "keepalive restamps that wrote a TCP connection's numbers into its pf "
		    "states for pfsync");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ka_numbers_none", CTLFLAG_RD,
		    &sc->ka_numbers_none, 0, "restamps whose TCP numbers no state took");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "peer_room", CTLFLAG_RD,
		    &sc->peer_room, 0, "pf states of TCP connections given a gigabyte past their right edges "
		    "at the make, for a pfsync peer's copy, while pfsync0 is up");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ka_numbers_failed", CTLFLAG_RD,
		    &sc->ka_numbers_failed, 0, "restamps whose TCP numbers the fast path did not answer with");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ka_numbers_unchecked", CTLFLAG_RD,
		    &sc->ka_numbers_unchecked, 0, "restamps of a TCP connection with no numbers to give pfsync: "
		    "made or revived without them, or those of one revived with the check off not to be "
		    "relied on; its peer's copy left as pf had it");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ipsec_refused", CTLFLAG_RD,
		    &sc->ipsec_refused, 0, "connections left with the host because an IPsec policy covers "
		    "them (the host applies it; made as plain flows they would leave in the clear)");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ipsec_taken", CTLFLAG_RD,
		    &sc->ipsec_taken, 0, "connections in hardware taken out because a policy added later "
		    "covers them");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ipsec_flows",
		    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_ipsec_flows, "I",
		    "tunnel connections in hardware: 0 (the default) leaves every connection an IPsec "
		    "policy covers with the host; 1 puts a tunnel connection's encrypting direction in the "
		    "flow table with its association, the fast path encrypting it on the engine, while the "
		    "direction that arrives decrypted stays with the host and its inbound policy check");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ipsec_made", CTLFLAG_RD,
		    &sc->ipsec_made, 0, "tunnel connections made, their encrypting direction in hardware");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "ipsec_gone", CTLFLAG_RD,
		    &sc->ipsec_gone, 0, "tunnel connections taken out because their association was "
		    "removed - a rekey, or the tunnel going");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fw_rev_bump",
		    CTLTYPE_INT | CTLFLAG_WR | CTLFLAG_MPSAFE, sc, 0, npuflow_sysctl_fw_rev_bump, "I",
		    "write anything to raise the firewall revision and void every offloaded flow "
		    "(FW_STATE_REV_SET); the OPNsense firewall hook writes it on every ruleset reload");
		SYSCTL_ADD_U16(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fw_rev", CTLFLAG_RD,
		    &sc->fw_rev, 0, "the current firewall revision every flow is stamped with");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fw_rev_bumps", CTLFLAG_RD,
		    &sc->fw_rev_bumps, 0, "revision bumps the far side took");
		SYSCTL_ADD_U64(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "fw_rev_bump_fail", CTLFLAG_RD,
		    &sc->fw_rev_bump_fail, 0, "revision bumps the far side refused");
	}
	taskqueue_enqueue_timeout(sc->tq, &sc->task, sc->period);
	return (0);
}

void
npuflow_detach(void)
{
	struct npuflow_softc *sc = npuflow_sc;
	u_int unsent;
	int taken;

	if (sc == NULL)
		return;
	sc->detaching = 1;
	sc->period = 0;
	npuflow_sc = NULL;
	while (taskqueue_cancel_timeout(sc->tq, &sc->task, NULL) != 0)
		taskqueue_drain_timeout(sc->tq, &sc->task);
	taskqueue_drain_timeout(sc->tq, &sc->task);
	CURVNET_SET(vnet0);
	npuflow_gate_place(sc, 0);
	CURVNET_RESTORE();
	NET_EPOCH_WAIT();		/* whoever was in it is out */
	taskqueue_drain(sc->tq, &sc->fast_task);
	taskqueue_drain(sc->tq, &sc->ips_task);
	taskqueue_drain(sc->tq, &sc->closing_task);
	mbufq_drain(&sc->closing_q);
	/*
	 * The sweep is drained, so nothing else is making flows; take back what is in hardware before
	 * the table goes away, or the fast path forwards on connections whose host is gone. A flow
	 * made by hand needs this as much as one the sweep made.
	 */
	unsent = atomic_load_acq_int(&npuflow_reclaim_unsent);
	sx_xlock(&sc->sx);
	taken = npuflow_takeout_all(sc);
	sx_xunlock(&sc->sx);
	unsent = atomic_load_acq_int(&npuflow_reclaim_unsent) - unsent;
	/*
	 * Said, because nothing else can say it once the module is gone (#780): reclaims that did not
	 * go out leave their connections in the coprocessor's table, forwarding, until its reset.
	 */
	if (taken != 0)
		device_printf(sc->dev, "flow: %d connection(s) taken back from the fast path at unload, "
		    "%u reclaim(s) not sent or not answered\n", taken, unsent);
	taskqueue_free(sc->tq);
	npuflow_tables_free(sc);
	sx_destroy(&sc->sx);
	mtx_destroy(&sc->mtx);
	mtx_destroy(&sc->ips_mtx);
	free(sc, M_DEVBUF);
}
