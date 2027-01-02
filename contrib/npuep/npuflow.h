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
 * The flow side of the ARMADA driver: what a punted frame says about its flow, what pf holds for
 * it, where its next hop is, and the table the driver keeps of the flows it has handed to the fast
 * path. The records are the OCTEON TX driver's, renamed: the two families speak one control
 * protocol byte for byte (docs/npuep/rpc-payloads.md), so the host's side of a flow is the same
 * thing on both.
 */
#ifndef _NPUFLOW_H_
#define	_NPUFLOW_H_

#include <sys/types.h>
#include <netinet/in.h>

/* A connection as the frame names it. Network order throughout, as pf keeps it. */
struct npuep_pf_tuple {
	uint32_t	sip;
	uint32_t	dip;
	uint16_t	sport;
	uint16_t	dport;
	uint8_t		af;		/* AF_INET, or AF_INET6 since 2026-10-18 */
	uint8_t		proto;
	/*
	 * An IPv6 connection's two addresses, network order, zero for IPv4. sip and dip then hold
	 * the four words of each folded together - what the hash and the quick comparisons use -
	 * and npuflow_tuple_same compares these in full, so a fold that happens to agree is never
	 * taken for the same connection. The OCTEON TX driver's tuple, field for field.
	 */
	uint32_t	sip6[4];
	uint32_t	dip6[4];
};

/* The fold that stands for an IPv6 address in the 32-bit fields. */
static __inline uint32_t
npuflow_fold6(const uint32_t w[4])
{

	return (w[0] ^ w[1] ^ w[2] ^ w[3]);
}

/* What pf holds for a tuple, copied out under its lock - see npupf.c. */
struct npuep_pf_state {
	int	order;			/* which of the four key arrangements matched */
	uint8_t	direction;
	uint8_t	timeout;
	uint8_t	src_state;
	uint8_t	dst_state;
	uint16_t state_flags;
	/*
	 * The tag a rule put on this state, and every tag on the connection's states, at most two:
	 * a forwarded connection has a state on each side, made by a rule of each side, and the one
	 * npuep_pf_state_read returns need not be the tagged one. Compared with flow.tag; 0 is none.
	 */
	uint16_t tag;
	uint16_t tags[2];
	char	ifname[16];
	uint32_t wire_addr[2];
	uint32_t stack_addr[2];
	uint16_t wire_port[2];
	uint16_t stack_port[2];
	int	 nat_valid;		/* at least one end is translated */
	int	 nat_snat;		/* the opener's address is rewritten: do_snat */
	int	 nat_dnat;		/* the responder's address is rewritten: do_dnat */
	int	 nat_both;		/* both are, by this state or by this one and another */
	int	 original;		/* the frame looked up goes from the opener to the responder */
	int	 lookup_dir;		/* PF_IN or PF_OUT: which of pf's two lists held the state */
	/* Each end as the opener's frames arrive with it (orig_*) and as they leave (nat_*). */
	uint32_t orig_src, orig_dst;	/* network order */
	uint32_t nat_src, nat_dst;
	uint16_t orig_sport, orig_dport;
	uint16_t nat_sport, nat_dport;
	/* An IPv6 state: the family, both keys in full, and the two ends in full. */
	uint8_t	 af;
	uint8_t	 stack_af;		/* the stack key's family: another than af's only for af-to (NAT64) */
	uint32_t wire_addr6[2][4];
	uint32_t stack_addr6[2][4];
	uint32_t orig_src6[4], orig_dst6[4];
	/*
	 * A TCP state's two peers as pf tracks them, [0] pf's src - the opener - [1] the responder,
	 * and whether pf rewrites sequence numbers or timestamps in every packet: the OCTEON TX
	 * driver's fields of the same names (octep.h), for the window the fast path checks (issue
	 * #679).
	 */
	uint32_t seqlo[2], seqhi[2];
	uint16_t max_win[2];
	uint8_t	 wscale[2];
	int	 rewrites;
	/*
	 * A gateway a rule names for the connection (#1182), as octep.h's struct octep_pf_state keeps
	 * it and says why: rt_one the state npuep_pf_copy read, rt[0] the direction from the opener
	 * (route-to), rt[1] the replies (reply-to), rt_keep why the host keeps the connection instead.
	 */
	struct npuep_pf_rt {
		uint8_t	 kind;		/* pf's act.rt: 0, PF_ROUTETO, PF_REPLYTO or PF_DUPTO */
		uint8_t	 af;		/* the gateway's address family (act.rt_af) */
		uint16_t ifindex;	/* the interface pf sends by (act.rt_kif's), 0 when none */
		uint32_t addr6[4];	/* the gateway (act.rt_addr); an IPv4 one in addr6[0], network order */
	} rt_one, rt[2];
	const char *rt_keep;		/* NULL, or why the host keeps the connection */
	int	 divert;		/* a rule hands its packets to a program on this host (divert-to) */
};

/* What all of pf's states for a connection say about its window: octep.h's struct octep_pf_tcp. */
struct npuep_pf_tcp {
	int	states;
	int	rewrites;
	int	rule_sloppy;
	int	sloppy;
};

/*
 * A connection entry's TCP block, struct usfp_tcp_info - the same sixty bytes at the same offsets
 * on this family as on the OCTEON TX, which octep.h describes at OCTEP_CONN_OFF_TCP. Offset 24 of
 * a FLOW_CREATE_FP request. NPUFLOW_TCP_NOTE is only in the copy the driver keeps of it, where the
 * fast path has its retransmission count: what the host saw of a direction (npuflow_tcp_note).
 */
#define	NPUFLOW_CONN_OFF_TCP		24
#define	NPUFLOW_CONN_TCP_LEN		60
#define	NPUFLOW_TCP_SEQ_LEN		48
#define	NPUFLOW_TCP_SEEN(d)		((d) * 16)
#define	NPUFLOW_TCP_NOTE(d)		(32 + (d) * 8)	/* its data's end +0, its acknowledgement +4 */
#define	NPUFLOW_TCP_OFF_RETRANS		44
#define	NPUFLOW_TCP_OFF_FIN		45
#define	  NPUFLOW_TCP_FIN_STATE(b)	(((b) >> 5) & 0x7)
#define	NPUFLOW_TCP_OFF_FLAGS		56
#define	  NPUFLOW_TCP_SEQ_CHK_ON	0x00000001u
#define	  NPUFLOW_TCP_LIBERAL_ORIG	0x00000002u
#define	  NPUFLOW_TCP_LIBERAL_REPLY	0x00000004u
#define	  NPUFLOW_TCP_SCALE_REPLY_SHIFT	16
#define	  NPUFLOW_TCP_SCALE_ORIG_SHIFT	24

/* A resolved way out: the neighbour, our address there, the front port and its MTU. */
struct npuep_nhop {
	uint8_t	 dmac[6];
	uint8_t	 smac[6];
	uint8_t	 iface;			/* the front port's LIF interface id */
	uint16_t tag;			/* the front port's tag, as the frame header carries it */
	uint16_t mtu;
	uint16_t vlan;			/* the VLAN it leaves by, 0 untagged (discovery 10) */
	int	 port;			/* index into npuep_front_ports */
	int	 from_hint;		/* the port came from the flow, not the route */
};

/*
 * One TCP segment as the host saw it go by, the latest punted frame of a candidate's tuple: octep.h's
 * struct octep_tcp_seg. A connection's window, when pf's numbers for it have stopped, is made from
 * its two directions' latest segments (npuflow_tcp_from_segs; issue #679).
 */
struct npuep_tcp_seg {
	uint32_t	seq;
	uint32_t	ack;
	uint32_t	len;
	uint16_t	win;
	uint8_t		flags;
	uint8_t		valid;		/* 1 for a TCP segment whose header was read whole */
};

/*
 * Frames of a connection in the table that came by another front port or VLAN than its direction's do: a station
 * that has gone there, or a stranger who sends in its name. The first of them and the last (npuflow_cand_far).
 */
struct npuep_flow_far {
	uint32_t		 id, rev;	/* the entry the fast path has made for them */
	uint16_t		 tag, vlan;
	int			 port, when;
	uint32_t		 n;		/* how many, 0 for none */
	uint8_t			 mac[12];
	struct npuep_tcp_seg	 first, last;
};

/*
 * A candidate: a flow the fast path has made an entry for and punted a frame of, with the
 * identity that frame carried. The fast path names the entry; the host can only load it.
 */
struct npuep_flow_cand {
	struct npuep_pf_tuple	 tuple;
	uint32_t		 id;		/* the microflow's table index, from the metadata */
	uint32_t		 rev;
	uint16_t		 tag;		/* the port the frame arrived on */
	int			 port;		/* index into npuep_front_ports, or -1 */
	int			 when;		/* ticks at the last frame */
	uint32_t		 frames;	/* punted frames seen for it */
	uint8_t			 closing;	/* the last of them carried a TCP FIN or RST */
	struct npuep_tcp_seg	 seg;		/* the last of them's TCP header, for the window */
	/* the last of them's two MACs, destination then source: bridged or routed (discovery 9) */
	uint8_t			 mac[12];
	/* the VLAN the last of them arrived tagged with, 0 untagged (discovery 10) */
	uint16_t		 vlan;
	/*
	 * When the connection was last made in hardware; and, when the fast path gave it back soon
	 * after, until when it stays with the host and how long that wait was (npuflow_letgo,
	 * npuflow_automake). Kept here, by the tuple, because a remake gives the connection a new table
	 * entry; cleared with the rest when the candidate ages out - ten seconds with nothing punted.
	 */
	int			 mk_tick;
	int			 hold_until;
	int			 hold_wait;
	/*
	 * Kept with the host by flow.netmap_gate when it was to be made (npuflow_netmap_gate): the front
	 * port found in netmap mode, its index plus one and 0 for none, and the VLAN on it, 0 for the
	 * port itself; nm_in is 0. Or because the inspector cannot carry it (npuflow_ips_gate), a frame
	 * longer than oxips0's MTU having come: the two ports it passes between, in by nm_in and out by
	 * nm_port, each plus one and with its VLAN - or NPUFLOW_NM_OVER plus one in both, where the
	 * ports do not matter - or NPUFLOW_NM_UNREAD, for want of anything that reads oxips0. The same
	 * for both directions' candidates. The sweep asks again whether that is still so, and clears it
	 * once it is not.
	 */
	uint8_t			 nm_port;
	uint8_t			 nm_in;
	uint16_t		 nm_vlan;
	uint16_t		 nm_in_vlan;
#define	NPUFLOW_NM_OVER		254		/* in place of a port's index */
#define	NPUFLOW_NM_UNREAD	253		/* the same */
	/*
	 * Frames of it longer than oxips0 takes came. _ANY: one that may be fragmented, which leaves by
	 * a port of any MTU - or one the inspector was given and lost. _WHOLE: one that may not be, which
	 * leaves only by a port that takes it whole.
	 */
	uint8_t			 over;
#define	NPUFLOW_OVER_ANY	1
#define	NPUFLOW_OVER_WHOLE	2
	/*
	 * Asked for between sweeps (flow.fast_make, issue #885): its slot is in the fast task's queue
	 * and not yet taken by a run (npuflow_fast_ask, npuflow_fast_make); and the frames in a row the
	 * asking counts - since the tuple took the slot, or since the table last held a connection for
	 * it. Cleared with the rest.
	 */
	uint8_t			 fm_due;
	uint32_t		 fm_run;
	/*
	 * ours: the last of them came while the table held its connection, by that direction's own port, so it names
	 * the connection's own entry (npuflow_cand_fits). far is beside the rest, which it leaves as it is: with
	 * frames 0 it is all there is here.
	 */
	uint8_t			 ours;
	struct npuep_flow_far	 far;
	/* What the sweep found out, for the page; nothing is sent in this slice. */
	uint8_t			 pf_seen;
	uint8_t			 pf_settled;
	uint8_t			 nh_ok;
	int			 nh_err;
	struct npuep_nhop	 nh;
	struct npuep_pf_state	 st;
};

/*
 * The candidates, one slot per hash of the tuple: a frame's own slot is found without a search, and
 * a newer flow that hashes to an occupied slot takes it. Thirty-two searched in order were the
 * table until 2026-10-18, which a thousand connections at once could not get through; then 1,024
 * slots, which a thousand connections - two thousand directions - filled twice over: measured the
 * same day, 176,283 of 184,866 candidates pushed another out, and 609 of 1,024 connections were in
 * hardware twenty seconds into the load. Sixteen times that now, the OCTEON TX driver's 16,384
 * (4,096 slots of four ways there); the index stays sixteen bits of the hash.
 */
#define	NPUFLOW_CAND_MAX	16384

/* npupf.c */
bool	npuep_pf_present(void);
void	npuep_pf_retry(void);
extern u_long	npuep_pf_dying;	/* flow.pf_dying: npupf.c's npuep_pf_get */
int	npuep_pf_state_exists(const struct npuep_pf_tuple *t, int dir, int *order);
int	npuep_pf_state_read(const struct npuep_pf_tuple *t, struct npuep_pf_state *out);
void	npuep_pf_state_more(const struct npuep_pf_tuple *t, struct npuep_pf_state *st);
int	npuep_pf_tag_id(const char *name, uint16_t *id);
int	npuep_pf_settled(const struct npuep_pf_tuple *t);
int	npuep_pf_over(const struct npuep_pf_state *st);
int	npuep_pf_state_newer(const struct npuep_pf_tuple *t, uint64_t age_ms);
int	npuep_pf_touch(const struct npuep_pf_tuple *t);
int	npuep_pf_mark_sloppy(const struct npuep_pf_tuple *t);
int	npuep_pf_count(const struct npuep_pf_tuple *tup, const uint64_t *pk, const uint64_t *by);
int	npuep_pf_tcp_scan(const struct npuep_pf_tuple *tup, struct npuep_pf_tcp *out);
int	npuep_pf_tos_scan(const struct npuep_pf_tuple *tup, uint16_t dscp[2]);
/* how far apart the fast path's own numbers of one direction may be and still be a window: npuep_pf_handback */
#define	NPUEP_PF_HANDBACK_SPAN	(1u << 30)
#define	NPUEP_PF_FIN_DATA	(1u << 16)	/* more than one frame carries: how far a FIN takes its side's number */
/* One side of a connection as pf has it: its seqlo, its seqhi, its max_win. */
struct npuep_pf_side {
	uint32_t	lo;		/* the highest number it has sent */
	uint32_t	hi;		/* the highest it may send */
	uint32_t	win;		/* the largest window it has said, unscaled */
};
int	npuep_pf_sides(const uint8_t *seq, const uint8_t *scale, int for_peer, struct npuep_pf_side *side);
int	npuep_pf_takes(const struct npuep_pf_side *side, const uint8_t *scale, int d, const struct npuep_tcp_seg *s,
	    int late);
int	npuep_pf_late(const struct npuep_pf_state *st);
int	npuep_pf_handback(const struct npuep_pf_tuple *tup, const uint8_t *seq, const uint8_t *scale);
int	npuep_pf_tell(const struct npuep_pf_tuple *tup, const uint8_t *seq, const uint8_t *scale);
int	npuep_pf_numbers(const struct npuep_pf_tuple *tup, const uint8_t *seq, const uint8_t *scale);
bool	npuep_pf_pfsync_up(void);
int	npuep_pf_peer_room(const struct npuep_pf_tuple *t);

/* npunhop.c. hint_port is the port to leave by where the route names the bridge or the lagg that it is in. */
int	npuep_nhop_resolve(uint32_t dst, int hint_port, struct npuep_nhop *out);
int	npuep_nhop_resolve6(const uint32_t *dst6, int hint_port, struct npuep_nhop *out);
int	npuep_nhop_resolve_via(int af, uint16_t ifindex, const uint32_t *gw, int hint_port,
	    struct npuep_nhop *out);
/* npuflow.c: a front port lost its link - its connections are taken back by the next sweep */
void	npuflow_port_down(int port);
/* and an untagged frame of this sender came by it, before npuflow_cand_push is told of the frame */
void	npuflow_station_heard(int port, const uint8_t *smac);

/* npuflow.c: a receive pass begins, and once more when all it took is with the stack */
#define	NPUFLOW_RX_TICK		0
#define	NPUFLOW_RX_DOORBELL	1
#define	NPUFLOW_RX_INSPECTOR	2
#define	NPUFLOW_RX_PASSES	3
void	npuflow_rx_pass(int which);

/* npugiu.c: a connection was made inspected, so the inspector's function's ring is to be looked at (npugiu_again). */
void	npugiu_ips_soon(void);

/* npugiu.c: the ports, for the next-hop code and the candidate table. */
int	npugiu_port_count(void);
void	*npugiu_port_ifp(int port);
int	npugiu_port_link(int port);
uint8_t	npugiu_port_iface(int port);
uint16_t npugiu_port_tag(int port);

/* npuflow.c */
int	npuflow_tuple_from_ip(const uint8_t *ip, uint32_t len, struct npuep_pf_tuple *t);
int	npuflow_tuple_from_ip6(const uint8_t *ip, uint32_t len, struct npuep_pf_tuple *t);
void	npuflow_board(uint32_t max_conn, uint32_t max_nhop);
int	npuep_frame_bridged(int port, const uint8_t *mac);
int	npuep_ports_one_bridge(int a, int b);
u_int	npuep_lagg_look(void);
int	npuep_ports_one_lagg(int a, int b);
int	npuep_port_bridged(int port);
int	npuep_ports_apart(int a, int b);
int	npuep_lif_of(void *ifp, uint16_t *vlan);
int	npuep_nhop_bridged(int out_port, const uint8_t *mac, struct npuep_nhop *out);
void	npuflow_cand_push(int port, uint16_t tag, uint32_t id, uint32_t rev,
	    const struct npuep_pf_tuple *t, int closing, const struct npuep_tcp_seg *seg,
	    const uint8_t *mac, uint16_t vlan, int over);
int	npuflow_tcp_closing(const uint8_t *ip, uint32_t len, int v6);
struct mbuf;
#define	NPUFLOW_CLOSING_SYN	2	/* npuflow_closing_behind's answer: a SYN that waits behind a held frame */
#define	NPUFLOW_CLOSING_DROP	3	/* npuflow_closing_look's: a FIN or a RST that goes no further */
#define	NPUFLOW_CLOSING_SHORT	4	/* and where it cannot be told: as that, unless there is more to read */
int	npuflow_closing_behind(const struct npuep_pf_tuple *t, const struct npuep_tcp_seg *s);
int	npuflow_closing_look(const uint8_t *ip, uint32_t len, int port, uint16_t vlan, struct npuep_pf_tuple *t);
uint32_t npuflow_l3_off(const uint8_t *f, uint32_t len, uint16_t *et);

/*
 * Whether a frame is one for npuflow_closing_look: a TCP segment whose frame names no microflow, or one that is
 * wrapped. The receive path asks it of every frame.
 */
static __inline int
npuflow_closing_may(const uint8_t *ip, int v6, int named)
{

	if (v6)
		return (ip[6] == IPPROTO_TCP ? !named : ip[6] == IPPROTO_FRAGMENT || ip[6] == IPPROTO_HOPOPTS ||
		    ip[6] == IPPROTO_ROUTING || ip[6] == IPPROTO_DSTOPTS || ip[6] == IPPROTO_AH);
	return (ip[9] == IPPROTO_AH || (ip[9] == IPPROTO_TCP && (!named || ((ip[6] & 0x3f) | ip[7]) != 0)));
}

int	npuflow_closing_hold(struct mbuf *m, const struct npuep_pf_tuple *t, int kind, int gate, int port,
	    uint16_t vlan);
void	npuflow_undo_nat(uint8_t *f, uint32_t flen, int port, uint32_t id);
void	npuflow_tcp_seg(const uint8_t *ip, uint32_t len, struct npuep_tcp_seg *s);
void	npuflow_cmsg_rx(const uint8_t *f, uint32_t flen);
int	npuflow_attach(device_t dev, struct sysctl_ctx_list *ctx, struct sysctl_oid *parent);
void	npuflow_detach(void);
uint64_t npuflow_ipsec_sa_gone(uint32_t handle, uint8_t rev);
void	npuflow_ips_passed(uint32_t ci, uint32_t len);
void	npuflow_ips_unwatched(uint32_t ci);
void	npuflow_ips_over(uint32_t ci);
void	npuflow_ips_came(uint32_t ci, const uint8_t *f, uint32_t flen);

#endif /* _NPUFLOW_H_ */
