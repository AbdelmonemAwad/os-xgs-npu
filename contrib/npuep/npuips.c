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
 */

/*
 * The inspector's side on the XGS 136 (discovery 4).
 *
 * The fast path hands a connection whose verdict is "send to inspection" to one of the coprocessor's
 * other GIU functions, frame by frame: the frame as it arrived, behind a two-byte tag and sixty-four
 * bytes of usfp_dp_md - the IPS block and the forwarding block, which the fast path applies when the
 * frame comes back. npugiu brings that function up (npugiu_attach_vf) and gives each such frame to
 * npuips_rx; handing one back is npugiu_ips_send with the same sixty-six bytes in front.
 *
 * The inspector is whatever reads oxips0. Suricata in IPS mode does, through netmap, which replaces
 * the interface's input function with its own while it runs and calls the one it replaced -
 * npuips_input - with each frame it lets through, netmap's way of passing a frame on to the host's
 * stack. So a frame goes to oxips0 as input while something has taken that function over; while
 * nothing has, and ips.loop says to pass it, it is handed straight back and its connection set to
 * forward (npuflow_ips_unwatched): an inspector that stops costs its connections nothing.
 *
 * What is kept of each connection is the sixty-six bytes its frames arrived with, by the frame's own
 * key - the address family, the protocol, both addresses and both ports, which also tells the two
 * directions apart - since a frame passes through Suricata as a copy in netmap's buffers and nothing
 * tied to the mbuf comes back with it. And its VLAN tag, where it arrived with one: the inspector is
 * given the frame without it, so that both directions of a connection look alike to it, and the frame
 * goes back as it came. The same as the XGS 3300's (octep_dp.c, octep_ips_*).
 *
 * Four entries for each value of the key's hash, the one used longest ago given up. There was one, and
 * with many connections in the inspector at once two directions that shared it took it from each other:
 * a frame that came back after the other's had passed found none and was dropped (#1482). One that finds
 * none still is, and counted (ips.nomd).
 */

#include "opt_inet.h"

#include <sys/param.h>
#include <sys/systm.h>
#include <sys/kernel.h>
#include <sys/malloc.h>
#include <sys/bus.h>
#include <sys/lock.h>
#include <sys/mutex.h>
#include <sys/mbuf.h>
#include <sys/socket.h>
#include <sys/sockio.h>
#include <sys/sysctl.h>
#include <sys/hash.h>
#include <sys/endian.h>

#include <net/if.h>
#include <net/if_var.h>
#include <net/if_types.h>
#include <net/ethernet.h>

#include <netinet/in.h>

#include <machine/atomic.h>

#include "npuep.h"
#include "npugiu.h"
#include "npuflow.h"
#include "npuips.h"

#define	NPUIPS_HDR		(2 + 64)	/* the tag and usfp_dp_md, as NPUGIU_HDR_LEN */
#define	NPUIPS_KEY_MAX		40
#define	NPUIPS_TAB		16384		/* entries, a power of two */
#define	NPUIPS_WAYS		4		/* of them for each value of the hash, a power of two */
#define	NPUIPS_MTU_MAX		9000

struct npuips_ent {
	uint32_t	 used;				/* npuips_uses when it was last written or found */
	uint8_t		 klen;				/* 0: empty */
	uint8_t		 key[NPUIPS_KEY_MAX];
	uint8_t		 hdr[NPUIPS_HDR];
	uint8_t		 vlan[ETHER_VLAN_ENCAP_LEN];	/* its frames' tag, type and all; zeros: none */
};

static if_t		 npuips_ifp;
static struct npuips_ent *npuips_tab;
static struct mtx	 npuips_mtx;
static uint32_t		 npuips_uses;			/* every write and find of the table; npuips_mtx */
static int		 npuips_loop = 1;
static uint64_t		 npuips_n_rx, npuips_n_up, npuips_n_passed, npuips_n_back;
static uint64_t		 npuips_n_nomd, npuips_n_unkeyed, npuips_n_long, npuips_n_dropped;

static void	npuips_input(if_t ifp, struct mbuf *m);

/*
 * The length of a frame's VLAN tag, or 0. A frame that arrived on a VLAN comes for the inspector with
 * its tag, as it arrived; taken for a frame that is not IP, every one was dropped, and a connection
 * from a VLAN stopped while it was inspected (#1469).
 */
static uint32_t
npuips_vlan(const uint8_t *f, uint32_t len)
{

	return (len >= ETHER_HDR_LEN + ETHER_VLAN_ENCAP_LEN &&
	    be16dec(f + 2 * ETHER_ADDR_LEN) == ETHERTYPE_VLAN ? ETHER_VLAN_ENCAP_LEN : 0);
}

/*
 * The frame's key: its address family, protocol, both addresses and, where there are some, both
 * ports. The same with a VLAN tag as without. Returns its length, or 0 for a frame that is not IP.
 */
static uint32_t
npuips_key(const uint8_t *f, uint32_t len, uint8_t *key)
{
	const uint8_t *ip;
	uint32_t ihl, k = 0, l2 = ETHER_HDR_LEN + npuips_vlan(f, len);
	uint8_t proto;

	if (len < l2 + 20)
		return (0);
	ip = f + l2;
	switch (be16dec(ip - 2)) {
	case ETHERTYPE_IP:
		ihl = (uint32_t)(ip[0] & 0x0f) * 4;
		if (ihl < 20 || len < l2 + ihl)
			return (0);
		proto = ip[9];
		key[k++] = 4;
		key[k++] = proto;
		memcpy(key + k, ip + 12, 8);
		k += 8;
		if ((proto == IPPROTO_TCP || proto == IPPROTO_UDP || proto == IPPROTO_SCTP) &&
		    (be16dec(ip + 6) & 0x1fff) == 0 && len >= l2 + ihl + 4) {
			memcpy(key + k, ip + ihl, 4);
			k += 4;
		}
		return (k);
	case ETHERTYPE_IPV6:
		if (len < l2 + 40)
			return (0);
		proto = ip[6];
		key[k++] = 6;
		key[k++] = proto;
		memcpy(key + k, ip + 8, 32);
		k += 32;
		if ((proto == IPPROTO_TCP || proto == IPPROTO_UDP || proto == IPPROTO_SCTP) &&
		    len >= l2 + 44) {
			memcpy(key + k, ip + 40, 4);
			k += 4;
		}
		return (k);
	default:
		return (0);
	}
}

/*
 * The entry that holds this key, or NULL; with `make`, the one to write it into: its own, else an empty
 * one, else the one used longest ago of those its hash may lie in. Called with npuips_mtx held.
 *
 * murmur3_32_hash and not hash32_buf, whose multiplier of 33 gives port p and port p - 223 the same value,
 * and so on up to eight ports: of 500 connections of a machine that takes its ports in a row 93 in 100
 * shared their entry with another's (#1482).
 */
static struct npuips_ent *
npuips_entry(const uint8_t *key, uint32_t klen, int make)
{
	struct npuips_ent *e, *old;
	int i;

	mtx_assert(&npuips_mtx, MA_OWNED);
	e = &npuips_tab[(murmur3_32_hash(key, klen, HASHINIT) & (NPUIPS_TAB / NPUIPS_WAYS - 1)) *
	    NPUIPS_WAYS];
	old = e;
	for (i = 0; i < NPUIPS_WAYS; i++, e++) {
		if (e->klen == klen && memcmp(e->key, key, klen) == 0) {
			e->used = ++npuips_uses;
			return (e);
		}
		if (old->klen != 0 && (e->klen == 0 || npuips_uses - e->used > npuips_uses - old->used))
			old = e;
	}
	if (make == 0)
		return (NULL);
	old->used = ++npuips_uses;
	return (old);
}

/* `vlan`: the frame's VLAN tag, or NULL when it has none. */
static void
npuips_remember(const uint8_t *key, uint32_t klen, const uint8_t *hdr, const uint8_t *vlan)
{
	struct npuips_ent *e;

	mtx_lock(&npuips_mtx);
	e = npuips_entry(key, klen, 1);
	e->klen = (uint8_t)klen;
	memcpy(e->key, key, klen);
	memcpy(e->hdr, hdr, NPUIPS_HDR);
	if (vlan != NULL)
		memcpy(e->vlan, vlan, sizeof(e->vlan));
	else
		memset(e->vlan, 0, sizeof(e->vlan));
	mtx_unlock(&npuips_mtx);
}

/* `vlan`: room for the tag its frames arrived with, zeros when they had none. */
static int
npuips_recall(const uint8_t *key, uint32_t klen, uint8_t *hdr, uint8_t *vlan)
{
	struct npuips_ent *e;

	mtx_lock(&npuips_mtx);
	e = npuips_entry(key, klen, 0);
	if (e != NULL) {
		memcpy(hdr, e->hdr, NPUIPS_HDR);
		memcpy(vlan, e->vlan, sizeof(e->vlan));
	}
	mtx_unlock(&npuips_mtx);
	return (e != NULL);
}

/* How many frames have been handed back to the coprocessor: npuflow_lif_count leaves them out of a port's count. */
uint64_t
npuips_back(void)
{

	return (atomic_load_64(&npuips_n_back));
}

/* The session in a frame's usfp_dp_md, which is its connection's index. */
static __inline uint32_t
npuips_session(const uint8_t *hdr)
{

	return (le32dec(hdr + 2 + 8));
}

int
npuips_listening(void)
{
	if_t ifp = npuips_ifp;

	return (ifp != NULL && (if_getdrvflags(ifp) & IFF_DRV_RUNNING) != 0 &&
	    if_getinputfn(ifp) != npuips_input);
}

/* Whether a frame sent to the inspector is dropped, since nothing reads oxips0 and ips.loop is 0. */
int
npuips_shut(void)
{

	return (npuips_ifp != NULL && npuips_loop == 0 && !npuips_listening());
}

/* The longest packet the inspector is given: oxips0's MTU. */
int
npuips_mtu(void)
{
	if_t ifp = npuips_ifp;

	return (ifp != NULL ? if_getmtu(ifp) : ETHERMTU);
}

/* Whether a frame of flen bytes, tagged or not, is longer than oxips0 takes. */
int
npuips_too_long(uint32_t flen)
{

	return (flen > (uint32_t)npuips_mtu() + ETHER_HDR_LEN + ETHER_VLAN_ENCAP_LEN);
}

/*
 * How a frame of flen bytes, its IPv4 or IPv6 header at ip, is longer than oxips0 takes: NPUFLOW_OVER_ANY
 * for a whole datagram that may be fragmented, NPUFLOW_OVER_WHOLE for one that may not be, as IPv6's never
 * may. 0 for one that is not longer, and for a fragment, whose datagram is more than the one frame.
 */
int
npuips_frame_over(const uint8_t *ip, uint32_t flen)
{
	uint16_t off;

	if (!npuips_too_long(flen))
		return (0);
	if ((ip[0] >> 4) == 6)
		return (NPUFLOW_OVER_WHOLE);
	off = be16dec(ip + 6);
	if ((off & 0x3fff) != 0)
		return (0);
	return ((off & 0x4000) != 0 ? NPUFLOW_OVER_WHOLE : NPUFLOW_OVER_ANY);
}

/*
 * A frame from the inspector's function, `total` bytes at `src`, the sixty-six in front. Called by
 * npugiu's receive path with the function's lock held. Returns an mbuf for that path to give oxips0
 * with the rest of its pass, or NULL when the frame was handed straight back or dropped here. One
 * longer than oxips0's MTU is dropped and counted, and its connection given back to the host
 * (npuflow_ips_over): netmap's emulated adapter behind oxips0 holds a frame in 2,048 bytes, and what it
 * hands on of a longer one is not the frame. npuflow_ips_gate keeps a connection with the host whose
 * longer frames came there before it was made.
 */
struct mbuf *
npuips_rx(const uint8_t *src, int total)
{
	const uint8_t *f = src + NPUIPS_HDR;
	uint8_t key[NPUIPS_KEY_MAX], *d;
	uint32_t flen, klen, vlan;
	struct mbuf *m;

	atomic_add_64(&npuips_n_rx, 1);
	if (total < NPUIPS_HDR + ETHER_HDR_LEN) {
		atomic_add_64(&npuips_n_dropped, 1);
		return (NULL);
	}
	flen = (uint32_t)total - NPUIPS_HDR;
	npuflow_ips_came(npuips_session(src), f, flen);

	if (npuips_listening()) {
		klen = npuips_key(f, flen, key);
		if (klen == 0) {
			atomic_add_64(&npuips_n_unkeyed, 1);
			atomic_add_64(&npuips_n_dropped, 1);
			return (NULL);
		}
		if (npuips_too_long(flen)) {
			atomic_add_64(&npuips_n_long, 1);
			atomic_add_64(&npuips_n_dropped, 1);
			npuflow_ips_over(npuips_session(src));
			return (NULL);
		}
		m = m_getjcl(M_NOWAIT, MT_DATA, M_PKTHDR, flen <= MCLBYTES ? MCLBYTES :
		    flen <= MJUMPAGESIZE ? MJUMPAGESIZE : MJUM9BYTES);
		if (m == NULL || flen > MJUM9BYTES) {
			if (m != NULL)
				m_freem(m);
			atomic_add_64(&npuips_n_dropped, 1);
			return (NULL);
		}
		/* Without its VLAN tag, which npuips_input puts back. */
		vlan = npuips_vlan(f, flen);
		npuips_remember(key, klen, src, vlan != 0 ? f + 2 * ETHER_ADDR_LEN : NULL);
		flen -= vlan;
		d = mtod(m, uint8_t *);
		memcpy(d, f, 2 * ETHER_ADDR_LEN);
		memcpy(d + 2 * ETHER_ADDR_LEN, f + 2 * ETHER_ADDR_LEN + vlan, flen - 2 * ETHER_ADDR_LEN);
		m->m_len = m->m_pkthdr.len = (int)flen;
		m->m_pkthdr.rcvif = npuips_ifp;
		m->m_nextpkt = NULL;
		if_inc_counter(npuips_ifp, IFCOUNTER_IPACKETS, 1);
		if_inc_counter(npuips_ifp, IFCOUNTER_IBYTES, flen);
		atomic_add_64(&npuips_n_up, 1);
		return (m);
	}

	if (npuips_loop == 0 || npugiu_ips_send(src, NULL, NULL, f, (int)flen) != 0) {
		atomic_add_64(&npuips_n_dropped, 1);
		return (NULL);
	}
	atomic_add_64(&npuips_n_back, 1);
	npuflow_ips_unwatched(npuips_session(src));
	return (NULL);
}

/*
 * oxips0's input function: a frame the inspector let through. Handed back with the sixty-six bytes
 * its connection's frames arrived with in this direction, or dropped and counted when none is kept.
 * One that waits for room (npugiu_ips_hold) is counted with those handed back: its connection can be set
 * to forward meanwhile, and later frames then pass it in hardware, as they pass one Suricata still has.
 */
static void
npuips_input(if_t ifp, struct mbuf *m)
{
	uint8_t head[ETHER_HDR_LEN + 60 + 4], key[NPUIPS_KEY_MAX], hdr[NPUIPS_HDR];
	uint8_t vlan[ETHER_VLAN_ENCAP_LEN];
	uint32_t flen, hlen, klen;

	(void)ifp;
	while (m != NULL) {
		struct mbuf *n = m->m_nextpkt;

		m->m_nextpkt = NULL;
		flen = (uint32_t)m->m_pkthdr.len;
		hlen = flen < sizeof(head) ? flen : (uint32_t)sizeof(head);
		m_copydata(m, 0, hlen, (caddr_t)head);
		klen = npuips_key(head, hlen, key);
		if (klen == 0) {
			atomic_add_64(&npuips_n_unkeyed, 1);
			atomic_add_64(&npuips_n_dropped, 1);
			m_freem(m);
		} else if (!npuips_recall(key, klen, hdr, vlan)) {
			atomic_add_64(&npuips_n_nomd, 1);
			atomic_add_64(&npuips_n_dropped, 1);
			m_freem(m);
		} else if (npugiu_ips_send(hdr, m, vlan[0] != 0 ? vlan : NULL, NULL, (int)flen) != 0) {
			atomic_add_64(&npuips_n_dropped, 1);
		} else {
			atomic_add_64(&npuips_n_passed, 1);
			atomic_add_64(&npuips_n_back, 1);
			npuflow_ips_passed(npuips_session(hdr), flen);
		}
		m = n;
	}
}

/*
 * oxips0 itself: an Ethernet interface with no address of its own. What the stack would send through
 * it is dropped - nothing on this host has anything to say to the inspector's function but the frames
 * handed back above.
 *
 * The stack calls if_init with the interface's softc, not with the interface: ether_ioctl does so for
 * every address given to it (SIOCSIFADDR). oxips0 has no softc, so the interface is the one this file
 * made. Taken for the interface, that NULL had if_setdrvflagbits read the flags at 0x74 to change
 * them, a read through a null pointer that faulted, and an address given to oxips0 stopped the kernel
 * (#1334).
 */
static void
npuips_if_init(void *arg __unused)
{
	if_t ifp = npuips_ifp;

	if (ifp != NULL)
		if_setdrvflagbits(ifp, IFF_DRV_RUNNING, IFF_DRV_OACTIVE);
}

static int
npuips_if_ioctl(if_t ifp, u_long cmd, caddr_t data)
{
	struct ifreq *ifr = (struct ifreq *)data;

	switch (cmd) {
	case SIOCSIFFLAGS:
		if ((if_getflags(ifp) & IFF_UP) != 0)
			if_setdrvflagbits(ifp, IFF_DRV_RUNNING, 0);
		else
			if_setdrvflagbits(ifp, 0, IFF_DRV_RUNNING);
		return (0);
	case SIOCSIFMTU:
		if (ifr->ifr_mtu < ETHERMIN || ifr->ifr_mtu > NPUIPS_MTU_MAX)
			return (EINVAL);
		if_setmtu(ifp, ifr->ifr_mtu);
		return (0);
	case SIOCADDMULTI:
	case SIOCDELMULTI:
		return (0);
	default:
		return (ether_ioctl(ifp, cmd, data));
	}
}

static int
npuips_if_transmit(if_t ifp, struct mbuf *m)
{

	if_inc_counter(ifp, IFCOUNTER_OERRORS, 1);
	m_freem(m);
	return (0);
}

static void
npuips_if_qflush(if_t ifp)
{

	(void)ifp;
}

void
npuips_attach(device_t dev)
{
	uint8_t mac[ETHER_ADDR_LEN] = { 0x02, 0x0c, 0xe0, 0x83, 0x1e, 0x00 };
	struct sysctl_ctx_list *ctx = npuep_sysctl_ctx(dev);	/* freed first in detach (#988) */
	struct sysctl_oid *node;
	if_t ifp;

	if (npuips_ifp != NULL)
		return;
	npuips_tab = malloc(sizeof(*npuips_tab) * NPUIPS_TAB, M_DEVBUF, M_WAITOK | M_ZERO);
	mtx_init(&npuips_mtx, "npuips", NULL, MTX_DEF);
	mac[5] = (uint8_t)device_get_unit(dev);
	ifp = if_alloc(IFT_ETHER);
	if_initname(ifp, "oxips", device_get_unit(dev));
	if_setsoftc(ifp, NULL);
	if_setflags(ifp, IFF_BROADCAST | IFF_SIMPLEX | IFF_MULTICAST);
	if_setinitfn(ifp, npuips_if_init);
	if_setioctlfn(ifp, npuips_if_ioctl);
	if_settransmitfn(ifp, npuips_if_transmit);
	if_setqflushfn(ifp, npuips_if_qflush);
	if_setmtu(ifp, ETHERMTU);
	ether_ifattach(ifp, mac);
	if_setbaudrate(ifp, 0);
	/* After ether_ifattach, which sets ether_input: netmap keeps whatever is here when it attaches. */
	if_setinputfn(ifp, npuips_input);
	npuips_ifp = ifp;

	node = SYSCTL_ADD_NODE(ctx, SYSCTL_CHILDREN(device_get_sysctl_tree(dev)), OID_AUTO, "ips",
	    CTLFLAG_RD | CTLFLAG_MPSAFE, NULL, "the inspector's function and oxips0 (discovery 4)");
	if (node != NULL) {
		struct sysctl_oid_list *k = SYSCTL_CHILDREN(node);

		SYSCTL_ADD_INT(ctx, k, OID_AUTO, "loop", CTLFLAG_RW, &npuips_loop, 0,
		    "while nothing reads oxips0: 1 hands every frame straight back, sets its connection to "
		    "forward and makes new ones so, as without an inspector; 0 drops them, and keeps new "
		    "connections with the host while flow.ips_new is 1");
		SYSCTL_ADD_UINT(ctx, k, OID_AUTO, "look_us", CTLFLAG_RW, &npugiu_ips_look_us, 0,
		    "microseconds between the looks at the inspector's function's ring while its frames come: "
		    "it has no doorbell. Further apart once none has come for a hundredth of a second, and the "
		    "poll's tick alone after a second. 0, or a tick and more: the tick alone, up to one late for "
		    "every frame");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "looks", CTLFLAG_RD, &npugiu_ips_looks, 0,
		    "looks at the ring between the poll's ticks (look_us)");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "look_found", CTLFLAG_RD, &npugiu_ips_look_found, 0,
		    "of those, with a frame there");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "look_taken", CTLFLAG_RD, &npugiu_ips_look_taken, 0,
		    "and the frames they took");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "rx", CTLFLAG_RD, &npuips_n_rx, 0,
		    "frames the fast path sent the inspector");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "up", CTLFLAG_RD, &npuips_n_up, 0,
		    "of those, given to oxips0 for an inspector reading it");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "passed", CTLFLAG_RD, &npuips_n_passed, 0,
		    "frames the inspector let through oxips0, handed back or waiting for room to be");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "back", CTLFLAG_RD, &npuips_n_back, 0,
		    "frames handed back to the fast path or waiting for room to be, let through or with "
		    "nothing reading");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "nomd", CTLFLAG_RD, &npuips_n_nomd, 0,
		    "frames let through with no metadata kept for their connection, dropped");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "unkeyed", CTLFLAG_RD, &npuips_n_unkeyed, 0,
		    "frames that were not IP, so had no key, dropped");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "long", CTLFLAG_RD, &npuips_n_long, 0,
		    "frames longer than oxips0's MTU, dropped");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "held", CTLFLAG_RD, &npugiu_ips_held, 0,
		    "frames that found the queue back to the fast path full and waited until there was room in it");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "held_most", CTLFLAG_RD, &npugiu_ips_held_most, 0,
		    "the most that waited at one time, of 1024; one that comes beyond them is dropped");
		SYSCTL_ADD_U64(ctx, k, OID_AUTO, "dropped", CTLFLAG_RD, &npuips_n_dropped, 0,
		    "frames dropped here");
	}
	device_printf(dev, "giu: %s, the inspector's interface\n", if_name(ifp));
}

/* oxips0, for npuep_ifnets_quiet (#994); NULL when it was never made */
struct ifnet *
npuips_ifnet(void)
{

	return (npuips_ifp);
}

void
npuips_detach(void)
{

	if (npuips_ifp != NULL) {
		ether_ifdetach(npuips_ifp);
		if_free(npuips_ifp);
		npuips_ifp = NULL;
	}
	if (npuips_tab != NULL) {
		free(npuips_tab, M_DEVBUF);
		npuips_tab = NULL;
		mtx_destroy(&npuips_mtx);
	}
}
