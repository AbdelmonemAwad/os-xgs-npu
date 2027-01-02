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
 * Resolve one destination to a front port and a MAC, for the ARMADA driver's flows.
 *
 * The OCTEON TX driver's octep_nhop_resolve, with the front ports asked of npugiu instead of the
 * datapath's own table. Everything the comments there say holds here: the net epoch is not
 * optional, fib 0 is the only one this appliance uses, a route out of an interface this driver
 * does not own is refused with ENETUNREACH unless the caller's hint names a front port with link, a
 * route out of a PPP link with EPROTONOSUPPORT and out of any other non-Ethernet one with EPFNOSUPPORT,
 * and EWOULDBLOCK means arpresolve has just asked the neighbour and the caller should try again.
 */

#include <sys/param.h>
#include <sys/systm.h>
#include <sys/kernel.h>
#include <sys/socket.h>
#include <sys/bus.h>
#include <sys/lock.h>
#include <sys/mutex.h>
#include <sys/sysctl.h>
#include <machine/bus.h>

#include <net/if.h>
#include <net/if_var.h>
#include <net/if_private.h>
#include <net/if_dl.h>
#include <net/if_types.h>
#include <net/ethernet.h>
#include <net/route.h>
#include <net/vnet.h>
#include <net/route/nhop.h>

#include <netinet/in.h>
#include <netinet/if_ether.h>
#include <netinet/in_fib.h>
#include <netinet/ip6.h>
#include <netinet6/in6_var.h>
#include <netinet6/in6_fib.h>
#include <netinet6/nd6.h>
#include <net/if_llatbl.h>
#include <net/if_vlan_var.h>
/* if_lagg.h's own structures hold an ifmedia and an InfiniBand address */
#include <net/if_media.h>
#include <net/infiniband.h>
#include <net/if_lagg.h>

#include "npuep.h"
#include "npuflow.h"

/*
 * Whether a MAC is one of this host's own: an interface's address - a bridge's among them - or a
 * CARP or VRRP group's (00:00:5e:00:01 and :02), which the host answers for too. A frame addressed
 * to one of them is for the host, which routes it. The OCTEON TX driver's octep_mac_is_host.
 */
static int
npuep_mac_cb(if_t ifp, void *arg)
{
	const uint8_t *lla;

	if (if_getaddrlen(ifp) != ETHER_ADDR_LEN || (lla = (const uint8_t *)if_getlladdr(ifp)) == NULL)
		return (0);
	return (memcmp(lla, arg, ETHER_ADDR_LEN) == 0);
}

static int
npuep_mac_is_host(const uint8_t *m)
{
	struct epoch_tracker et;
	uint8_t mac[ETHER_ADDR_LEN];
	int hit;

	if (m[0] == 0x00 && m[1] == 0x00 && m[2] == 0x5e && m[3] == 0x00 &&
	    (m[4] == 0x01 || m[4] == 0x02))
		return (1);
	memcpy(mac, m, sizeof(mac));
	CURVNET_SET_QUIET(vnet0);
	NET_EPOCH_ENTER(et);
	hit = if_foreach(npuep_mac_cb, mac);
	NET_EPOCH_EXIT(et);
	CURVNET_RESTORE();
	return (hit != 0);
}

/*
 * A frame this appliance BRIDGES rather than routes (discovery 9, issue 723): it came in on a
 * member of a bridge and is addressed to another machine, not to the host. 1 for such a frame; -1
 * for one on a member addressed to a group, which the bridge sends to every port and no one
 * microflow can carry; 0 for every other frame - and for one that carried no MACs, all zero.
 */
int
npuep_frame_bridged(int port, const uint8_t *mac)
{
	struct ifnet *ifp;
	int i, any = 0;

	if (mac == NULL || port < 0 || port >= npugiu_port_count() ||
	    (ifp = (struct ifnet *)npugiu_port_ifp(port)) == NULL || ifp->if_bridge == NULL)
		return (0);
	for (i = 0; i < 12; i++)
		any |= mac[i];
	if (any == 0)
		return (0);
	if ((mac[0] & 1) != 0)
		return (-1);
	return (!npuep_mac_is_host(mac));
}

/*
 * Whether two front ports are members of one bridge: the OCTEON TX driver's octep_ports_one_bridge,
 * which says why a port's if_bridge is its own entry in its bridge and not the bridge, and why the
 * head of if_bridge.c's struct bridge_iflist is restated and checked here.
 */
struct npuep_bridge_member {	/* the head of if_bridge.c's struct bridge_iflist */
	void		*bif_next[2];	/* CK_LIST_ENTRY */
	struct ifnet	*bif_ifp;	/* the member */
	void		*bif_sc;	/* its bridge */
};

static void *
npuep_port_bridge(struct ifnet *ifp)
{
	const struct npuep_bridge_member *b = ifp->if_bridge;

	return ((b != NULL && b->bif_ifp == ifp) ? b->bif_sc : NULL);
}

/*
 * And which lagg. A lagg is told by its driver's name: the lagg interface is IFT_ETHER, and its members
 * are retyped IFT_IEEE8023ADLAG. if_lagg.h's struct lagg_port head is restated, as the OCTEON TX
 * driver's octep_nhop_hint_fits says it is, with lp_ifp checked to be the port itself.
 */
struct npuep_lagg_member {	/* the head of if_lagg.h's struct lagg_port */
	struct ifnet	*lp_ifp;	/* the member */
	void		*lp_softc;	/* its lagg */
};
struct npuep_lagg_head {	/* and of its struct lagg_softc */
	struct ifnet	*sc_ifp;	/* the lagg interface */
};

static int
npuep_nhop_is_lagg(struct ifnet *ifp)
{

	return (strcmp(if_getdname((if_t)ifp), "lagg") == 0);
}

static void *
npuep_port_lagg(struct ifnet *ifp)
{
	const struct npuep_lagg_member *lp = ifp->if_lagg;

	return ((lp != NULL && lp->lp_ifp == ifp) ? lp->lp_softc : NULL);
}

/*
 * The front ports that have a link and that the lagg they are in does not send by, a bit a port: with LACP one
 * that is not distributing in the group in use - the other end has taken it out of its group, or never took it
 * in - and in failover every one but the port in use. Nobody need take in what leaves by such a port, and no
 * change of a link says that it became one. Asked of if_lagg.c by npuep_lagg_look, once a sweep.
 */
static volatile u_int npuep_lagg_idle;

/*
 * Ask that, and say it. if_lagg.c answers for a member by the member's own ioctl, under a lock of its own that
 * may sleep: no lock held, inside curvnet. Only LACP gives a member a port number of its own; every other
 * protocol calls active the ports it sends by.
 */
u_int
npuep_lagg_look(void)
{
	struct lagg_reqport rp;
	struct ifnet *ifp;
	u_int idle, want;
	int p;

	idle = 0;
	for (p = 0; p < npugiu_port_count() && p < 32; p++) {
		ifp = (struct ifnet *)npugiu_port_ifp(p);
		if (ifp == NULL || ifp->if_lagg == NULL || npugiu_port_link(p) != 1)
			continue;
		bzero(&rp, sizeof(rp));
		strlcpy(rp.rp_portname, if_name((if_t)ifp), sizeof(rp.rp_portname));
		if (if_ioctl((if_t)ifp, SIOCGLAGGPORT, &rp) != 0)
			continue;
		want = LAGG_PORT_ACTIVE;
		if (rp.rp_lacpreq.actor_portno != 0)
			want |= LAGG_PORT_DISTRIBUTING;
		if ((rp.rp_flags & want) != want)
			idle |= 1u << p;
	}
	atomic_store_int(&npuep_lagg_idle, idle);
	return (idle);
}

/* Whether what leaves by a front port is taken in at its other end: it has a link, and its lagg sends by it. */
static int
npuep_nhop_port_sends(int port)
{

	return (npugiu_port_link(port) == 1 &&
	    (port >= 32 || (atomic_load_int(&npuep_lagg_idle) & (1u << port)) == 0));
}

/* The bridge that the frames of a front port come into: its own, or that of the lagg it is in. In the net epoch. */
static void *
npuep_port_into(struct ifnet *ifp)
{
	const struct npuep_lagg_head *lagg = npuep_port_lagg(ifp);

	if (lagg != NULL) {
		ifp = lagg->sc_ifp;
		if (ifp == NULL || ifp->if_softc != lagg)
			return (NULL);
	}
	return (npuep_port_bridge(ifp));
}

/*
 * Whether a front port may stand in for the interface a route leaves by: a member of it, and no other. A
 * route to a machine behind a bridge or a lagg names the bridge or the lagg and no port; the port handed
 * in is the one that machine's own frames come in on. They can come by another cable - a machine with two,
 * which answers by its default route - and behind that one nobody has the address the frame would carry.
 *
 * No port stands in for a VLAN on a lagg or on a bridge, nor for a bridge of VLANs: what goes there stays with
 * the host. Until 2027-01 any port with a link did, without the tag: what came back to a machine behind one left
 * for the network that has no tag, where the machine is not, and its connection stopped once it was in hardware
 * (XGS 136, 2027-01-01). To write the tag is not enough: the machine's own frames meet no logical interface on
 * the port, go by the host, and the fast path, which follows a TCP window by both directions, gave the connection
 * back every few seconds. In the net epoch.
 */
static int
npuep_nhop_hint_fits(struct ifnet *route_ifp, struct ifnet *port)
{

	if (port == NULL)
		return (0);
	if (npuep_nhop_is_lagg(route_ifp))
		return (route_ifp->if_softc != NULL && npuep_port_lagg(port) == route_ifp->if_softc);
	return (if_gettype((if_t)route_ifp) == IFT_BRIDGE && route_ifp->if_softc != NULL &&
	    npuep_port_into(port) == route_ifp->if_softc);
}

/* Whether what holds of one front port holds of another: of, which bridge or which lagg it is in. */
static int
npuep_ports_one(int a, int b, void *(*of)(struct ifnet *))
{
	struct epoch_tracker et;
	struct ifnet *x, *y;
	void *bx, *by;
	int n = npugiu_port_count();

	if (a < 0 || b < 0 || a >= n || b >= n)
		return (0);
	x = (struct ifnet *)npugiu_port_ifp(a);
	y = (struct ifnet *)npugiu_port_ifp(b);
	if (x == NULL || y == NULL)
		return (0);
	NET_EPOCH_ENTER(et);
	bx = of(x);
	by = of(y);
	NET_EPOCH_EXIT(et);
	return (bx != NULL && bx == by);
}

int
npuep_ports_one_bridge(int a, int b)
{

	return (npuep_ports_one(a, b, npuep_port_bridge));
}

int
npuep_ports_one_lagg(int a, int b)
{

	return (npuep_ports_one(a, b, npuep_port_lagg));
}

/* Whether a bridge takes in the frames of a front port, by itself or by its lagg. */
int
npuep_port_bridged(int port)
{

	return (npuep_ports_one(port, port, npuep_port_into));
}

/* Whether a machine can have gone from one front port to the other behind one bridge: no two of one lagg. */
int
npuep_ports_apart(int a, int b)
{

	return (a != b && npuep_ports_one(a, b, npuep_port_into) && !npuep_ports_one_lagg(a, b));
}

/*
 * The front port and the VLAN under a vlan(4) interface (discovery 10): the index of its parent among
 * the front ports and its tag, or -1 when it is not a VLAN of one of them. The OCTEON TX driver's
 * octep_nhop_vlan_port; whether such a connection is made is the flow maker's to say
 * (flow.vlan_flows). In the net epoch, as the route is.
 */
static int
npuep_nhop_vlan_port(struct ifnet *ifp, uint16_t *vlan)
{
	struct ifnet *parent;
	uint16_t vt;
	int i, n;

	if (if_gettype((if_t)ifp) != IFT_L2VLAN || vlan_trunkdev_p == NULL || vlan_tag_p == NULL)
		return (-1);
	parent = VLAN_TRUNKDEV(ifp);
	if (parent == NULL || VLAN_TAG(ifp, &vt) != 0 || vt == 0)
		return (-1);
	n = npugiu_port_count();
	for (i = 0; i < n; i++)
		if ((struct ifnet *)npugiu_port_ifp(i) == parent) {
			*vlan = vt;
			return (i);
		}
	return (-1);
}

/*
 * The front port, and in *vlan the VLAN, a packet came by that the stack has taken in by the interface arg: a port's
 * own, a VLAN's on one, or a lagg's, for which any of its members stands. -1 for every other, a bridge among them,
 * where nothing says by which of its members. In the net epoch.
 */
int
npuep_lif_of(void *arg, uint16_t *vlan)
{
	struct ifnet *ifp = arg, *p;
	int i, n = npugiu_port_count();

	*vlan = 0;
	if (ifp != NULL && if_gettype((if_t)ifp) == IFT_L2VLAN) {
		if (vlan_trunkdev_p == NULL || vlan_tag_p == NULL || (p = VLAN_TRUNKDEV(ifp)) == NULL ||
		    VLAN_TAG(ifp, vlan) != 0)
			return (-1);
		ifp = p;
	}
	for (i = 0; i < n && ifp != NULL; i++) {
		p = (struct ifnet *)npugiu_port_ifp(i);
		if (p == ifp || (p != NULL && npuep_nhop_is_lagg(ifp) && npuep_port_lagg(p) == ifp->if_softc))
			return (i);
	}
	return (-1);
}

/*
 * Whether a next hop can be found on this interface by ARP or neighbour discovery: a port, a VLAN, a
 * bridge or a lagg - Ethernet underneath. A tunnel's interface (a VTI's ipsecN, gif, wg) is not: asked
 * for a neighbour, it sends the request into the tunnel, and on an XGS 126 whose gateway named a VTI
 * and an address on it the sweep panicked in m_copydata under ipsec_transmit (#792). Refused before
 * the hint port can stand in for it, as the bridge's member.
 */
static int
npuep_nhop_ether(struct ifnet *ifp)
{

	switch (if_gettype((if_t)ifp)) {
	case IFT_ETHER:
	case IFT_L2VLAN:
	case IFT_BRIDGE:
	case IFT_IEEE8023ADLAG:
		return (1);
	default:
		return (0);
	}
}

/*
 * Whether that other interface is a PPP link: mpd5's netgraph interface, which OPNsense uses for
 * PPPoE, PPTP and L2TP and names pppoeN, pptpN or l2tpN (its driver name stays "ng"), or ppp(8)'s
 * tun. Its frames need a PPPoE and a PPP header, and nothing the coprocessor is given can carry
 * one - no next hop, microflow or logical interface field holds a session - so a connection out of
 * one stays with the host, and is told apart from the other refusals: it is not a fault.
 */
static int
npuep_nhop_ppp(struct ifnet *ifp)
{

	return (if_gettype((if_t)ifp) == IFT_PPP ||
	    strcmp(if_getdname((if_t)ifp), "ng") == 0);
}

/*
 * The refusal for a route out of an interface that is not Ethernet underneath: EPROTONOSUPPORT for
 * a PPP link, EPFNOSUPPORT for any other - a tunnel's.
 */
static int
npuep_nhop_not_ether(struct ifnet *ifp)
{

	return (npuep_nhop_ppp(ifp) ? EPROTONOSUPPORT : EPFNOSUPPORT);
}

/*
 * A bridged connection's next hop: out of the port the other direction's frames come in on, which is
 * where the bridge has learned the far end is, named with the frame's own two MACs - which the
 * microflow's bridge control then leaves as they are, as it leaves the TTL (NPURPC_BRCTL_BRIDGED).
 * The route plays no part.
 */
int
npuep_nhop_bridged(int out_port, const uint8_t *mac, struct npuep_nhop *out)
{

	bzero(out, sizeof(*out));
	out->port = -1;
	if (mac == NULL || out_port < 0 || out_port >= npugiu_port_count() ||
	    npugiu_port_ifp(out_port) == NULL || !npuep_nhop_port_sends(out_port))
		return (ENETUNREACH);
	memcpy(out->dmac, mac, ETHER_ADDR_LEN);
	memcpy(out->smac, mac + ETHER_ADDR_LEN, ETHER_ADDR_LEN);
	out->iface = npugiu_port_iface(out_port);
	out->tag = npugiu_port_tag(out_port);
	out->mtu = (uint16_t)if_getmtu((if_t)npugiu_port_ifp(out_port));
	out->port = out_port;
	out->from_hint = 1;
	return (0);
}

int
npuep_nhop_resolve(uint32_t dst, int hint_port, struct npuep_nhop *out)
{
	struct sockaddr_in sin;
	struct epoch_tracker et;
	struct nhop_object *nh;
	struct ifnet *ifp;
	u_char lh[LLE_MAX_LINKHDR];
	uint32_t flags;
	int i, n, port, is_gw, error;

	bzero(out, sizeof(*out));
	out->port = -1;

	NET_EPOCH_ENTER(et);

	nh = fib4_lookup(0, (struct in_addr){ .s_addr = dst }, 0, NHR_NONE, 0);
	if (nh == NULL) {
		NET_EPOCH_EXIT(et);
		return (EHOSTUNREACH);
	}
	ifp = nh->nh_ifp;
	/*
	 * A destination this host owns routes by lo0, and nothing is resolved for it: it is never a
	 * flow's way out, and asking lo0 for a neighbour makes the kernel print "looutput: af=35
	 * unexpected" (AF_ARP) - once a second, for as long as such a candidate sits in the table,
	 * which is what the sweep did after a tunnelled connection to the appliance itself was punted
	 * with a microflow identity (2026-10-14). Refused here, before the hint port can stand in.
	 */
	if ((if_getflags((if_t)ifp) & IFF_LOOPBACK) != 0) {
		NET_EPOCH_EXIT(et);
		return (EHOSTUNREACH);
	}
	if (!npuep_nhop_ether(ifp)) {
		error = npuep_nhop_not_ether(ifp);
		NET_EPOCH_EXIT(et);
		return (error);
	}
	is_gw = (nh->nh_flags & NHF_GATEWAY) != 0;

	/* Which of the front ports the route leaves by, if any. */
	port = -1;
	n = npugiu_port_count();
	for (i = 0; i < n; i++) {
		if ((struct ifnet *)npugiu_port_ifp(i) == ifp) {
			port = i;
			break;
		}
	}
	/*
	 * A VLAN subinterface of a front port (discovery 10): its frames leave by the port, tagged. The
	 * MAC and the MTU below stay the VLAN interface's, which the route chose.
	 */
	if (port < 0)
		port = npuep_nhop_vlan_port(ifp, &out->vlan);

	/*
	 * A front port with no link: nothing sent out of it arrives, and the route can still name it -
	 * a static route, or a gateway the host has not marked down yet. 0 only: -1 is a port whose
	 * link the agent has not reported yet. As octep_nhop_resolve.
	 */
	if (port >= 0 && npugiu_port_link(port) == 0) {
		NET_EPOCH_EXIT(et);
		return (ENETDOWN);
	}

	/*
	 * The bridge: a route to the LAN leaves by the bridge the front ports are members of, and
	 * the bridge cannot be asked which member holds the address. The caller passes the port that
	 * address's own frames arrive on, and it is taken only while that port has link, its lagg sends
	 * by it (npuep_nhop_port_sends) and it is a member of the bridge, or of the lagg, that the
	 * route names (npuep_nhop_hint_fits).
	 */
	if (port < 0 && hint_port >= 0 && hint_port < n && npugiu_port_ifp(hint_port) != NULL &&
	    npuep_nhop_port_sends(hint_port) &&
	    npuep_nhop_hint_fits(ifp, (struct ifnet *)npugiu_port_ifp(hint_port))) {
		port = hint_port;
		out->from_hint = 1;
	}
	if (port < 0) {
		NET_EPOCH_EXIT(et);
		return (ENETUNREACH);
	}

	bzero(&sin, sizeof(sin));
	sin.sin_family = AF_INET;
	sin.sin_len = sizeof(sin);
	if (is_gw && nh->gw_sa.sa_family == AF_INET)
		sin.sin_addr = nh->gw4_sa.sin_addr;
	else
		sin.sin_addr.s_addr = dst;

	/*
	 * The source MAC and the MTU belong to the interface the route chose - the bridge, for a
	 * LAN destination - not to the member port the frame leaves by: the machine at the far end
	 * has the bridge's address in its ARP cache for its gateway. Filled BEFORE the neighbour is
	 * asked, so a caller told EWOULDBLOCK - the neighbour has just been asked for - still knows
	 * which port the route leaves by and its MTU, which is all the IPsec accept needs to decide.
	 */
	memcpy(out->smac, if_getlladdr((if_t)ifp), ETHER_ADDR_LEN);
	out->iface = npugiu_port_iface(port);
	out->tag = npugiu_port_tag(port);
	out->mtu = (uint16_t)if_getmtu((if_t)ifp);
	out->port = port;

	flags = 0;
	/*
	 * Into a link header's room, and only the neighbour's address out of it. With a valid entry
	 * the resolver copies the whole header it keeps prepared - destination, source and type,
	 * fourteen bytes on Ethernet - and given the six of dmac it ran on over smac and iface: every
	 * IPv4 next hop named interface 8, the first byte of 0x0800, which on the XGS 136 is an empty
	 * cage, and every connection made in hardware stopped (issue 483).
	 */
	error = arpresolve(ifp, is_gw, NULL, (struct sockaddr *)&sin, lh, &flags, NULL);
	if (error == 0)
		memcpy(out->dmac, lh, ETHER_ADDR_LEN);
	NET_EPOCH_EXIT(et);
	return (error);
}

/*
 * The same for an IPv6 destination: the route from fib6_lookup and the neighbour from nd6_resolve,
 * which solicits it on the way out as arpresolve asks, and answers EWOULDBLOCK until it has replied.
 * The address family rides in the upper half of the second argument (LLE_SF, as ether_output
 * passes it); with a plain is_gw the lookup is made for family 0 and answers EWOULDBLOCK for ever -
 * the OCTEON TX driver's octep_nhop_resolve6 records that measurement.
 */
/*
 * The next hop a rule names (#1182): pf's route-to or reply-to, the interface and the gateway pf
 * keeps in the connection's state and sends by in place of the main routing table - the OCTEON TX
 * driver's octep_nhop_resolve_via. From the interface on, everything is as for a route through a
 * gateway in npuep_nhop_resolve: never lo0, Ethernet underneath, the front port it is (a VLAN's
 * port, the bridge's or a lagg's hint), its link, our side's MAC and MTU, then the gateway's MAC.
 * af is the connection's family; gw the gateway's address, an IPv4 one in gw[0], network order.
 * The interface is looked up by its index inside the net epoch: one gone since pf made the state is
 * EHOSTUNREACH.
 */
int
npuep_nhop_resolve_via(int af, uint16_t ifindex, const uint32_t *gw, int hint_port,
    struct npuep_nhop *out)
{
	struct sockaddr_in sin;
	struct sockaddr_in6 sin6;
	struct epoch_tracker et;
	struct ifnet *ifp;
	u_char lh[LLE_MAX_LINKHDR];
	uint32_t flags;
	int i, n, port, error;
	bzero(out, sizeof(*out));
	out->port = -1;
	NET_EPOCH_ENTER(et);
	ifp = ifnet_byindex(ifindex);
	if (ifp == NULL || (if_getflags((if_t)ifp) & IFF_LOOPBACK) != 0) {
		NET_EPOCH_EXIT(et);
		return (EHOSTUNREACH);
	}
	if (!npuep_nhop_ether(ifp)) {
		error = npuep_nhop_not_ether(ifp);
		NET_EPOCH_EXIT(et);
		return (error);
	}
	port = -1;
	n = npugiu_port_count();
	for (i = 0; i < n; i++) {
		if ((struct ifnet *)npugiu_port_ifp(i) == ifp) {
			port = i;
			break;
		}
	}
	if (port < 0)
		port = npuep_nhop_vlan_port(ifp, &out->vlan);
	if (port >= 0 && npugiu_port_link(port) == 0) {
		NET_EPOCH_EXIT(et);
		return (ENETDOWN);
	}
	if (port < 0 && hint_port >= 0 && hint_port < n && npugiu_port_ifp(hint_port) != NULL &&
	    npuep_nhop_port_sends(hint_port) &&
	    npuep_nhop_hint_fits(ifp, (struct ifnet *)npugiu_port_ifp(hint_port))) {
		port = hint_port;
		out->from_hint = 1;
	}
	if (port < 0) {
		NET_EPOCH_EXIT(et);
		return (ENETUNREACH);
	}
	memcpy(out->smac, if_getlladdr((if_t)ifp), ETHER_ADDR_LEN);
	out->iface = npugiu_port_iface(port);
	out->tag = npugiu_port_tag(port);
	out->mtu = (uint16_t)if_getmtu((if_t)ifp);
	out->port = port;
	flags = 0;
	/* into a link header's room, as npuep_nhop_resolve says why (issue 483) */
	if (af == AF_INET6) {
		bzero(&sin6, sizeof(sin6));
		sin6.sin6_family = AF_INET6;
		sin6.sin6_len = sizeof(sin6);
		memcpy(&sin6.sin6_addr, gw, sizeof(sin6.sin6_addr));
		error = nd6_resolve(ifp, LLE_SF(AF_INET6, 1), NULL, (struct sockaddr *)&sin6, lh,
		    &flags, NULL);
	} else {
		bzero(&sin, sizeof(sin));
		sin.sin_family = AF_INET;
		sin.sin_len = sizeof(sin);
		sin.sin_addr.s_addr = gw[0];
		error = arpresolve(ifp, 1, NULL, (struct sockaddr *)&sin, lh, &flags, NULL);
	}
	if (error == 0)
		memcpy(out->dmac, lh, ETHER_ADDR_LEN);
	NET_EPOCH_EXIT(et);
	return (error);
}

int
npuep_nhop_resolve6(const uint32_t *dst6, int hint_port, struct npuep_nhop *out)
{
	struct sockaddr_in6 sin6;
	struct in6_addr d6;
	struct epoch_tracker et;
	struct nhop_object *nh;
	struct ifnet *ifp;
	u_char lh[LLE_MAX_LINKHDR];
	uint32_t flags;
	int i, n, port, is_gw, error;

	bzero(out, sizeof(*out));
	out->port = -1;
	memcpy(&d6, dst6, sizeof(d6));

	NET_EPOCH_ENTER(et);
	nh = fib6_lookup(0, &d6, 0, NHR_NONE, 0);
	if (nh == NULL) {
		NET_EPOCH_EXIT(et);
		return (EHOSTUNREACH);
	}
	ifp = nh->nh_ifp;
	if ((if_getflags((if_t)ifp) & IFF_LOOPBACK) != 0) {
		NET_EPOCH_EXIT(et);
		return (EHOSTUNREACH);
	}
	if (!npuep_nhop_ether(ifp)) {
		error = npuep_nhop_not_ether(ifp);
		NET_EPOCH_EXIT(et);
		return (error);
	}
	is_gw = (nh->nh_flags & NHF_GATEWAY) != 0;

	port = -1;
	n = npugiu_port_count();
	for (i = 0; i < n; i++) {
		if ((struct ifnet *)npugiu_port_ifp(i) == ifp) {
			port = i;
			break;
		}
	}
	/*
	 * A VLAN subinterface of a front port (discovery 10): its frames leave by the port, tagged. The
	 * MAC and the MTU below stay the VLAN interface's, which the route chose.
	 */
	if (port < 0)
		port = npuep_nhop_vlan_port(ifp, &out->vlan);
	/* a front port with no link, as npuep_nhop_resolve refuses it */
	if (port >= 0 && npugiu_port_link(port) == 0) {
		NET_EPOCH_EXIT(et);
		return (ENETDOWN);
	}
	if (port < 0 && hint_port >= 0 && hint_port < n && npugiu_port_ifp(hint_port) != NULL &&
	    npuep_nhop_port_sends(hint_port) &&
	    npuep_nhop_hint_fits(ifp, (struct ifnet *)npugiu_port_ifp(hint_port))) {
		port = hint_port;
		out->from_hint = 1;
	}
	if (port < 0) {
		NET_EPOCH_EXIT(et);
		return (ENETUNREACH);
	}

	bzero(&sin6, sizeof(sin6));
	sin6.sin6_family = AF_INET6;
	sin6.sin6_len = sizeof(sin6);
	if (is_gw && nh->gw_sa.sa_family == AF_INET6)
		sin6.sin6_addr = nh->gw6_sa.sin6_addr;
	else
		sin6.sin6_addr = d6;

	memcpy(out->smac, if_getlladdr((if_t)ifp), ETHER_ADDR_LEN);
	out->iface = npugiu_port_iface(port);
	out->tag = npugiu_port_tag(port);
	out->mtu = (uint16_t)if_getmtu((if_t)ifp);
	out->port = port;

	flags = 0;
	/* Into a link header's room, as above: nd6_resolve copies the whole prepared header too. */
	error = nd6_resolve(ifp, LLE_SF(AF_INET6, is_gw), NULL, (struct sockaddr *)&sin6, lh,
	    &flags, NULL);
	if (error == 0)
		memcpy(out->dmac, lh, ETHER_ADDR_LEN);
	NET_EPOCH_EXIT(et);
	return (error);
}
