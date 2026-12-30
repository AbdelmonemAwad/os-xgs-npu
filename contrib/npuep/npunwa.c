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
 * npunwa - the NetAgent mailbox, which is what brings a front port up.
 *
 * WHY THIS IS A SEPARATE FILE FROM npugiu.c
 *
 * Because it is a separate facility with a separate protocol, and conflating the two cost this
 * project a wrong claim in its own documentation. GIU moves packets; this decides whether a port
 * exists to move them on. They share nothing but a BAR.
 *
 * WHAT IT TALKS TO
 *
 * Sophos's NetAgent, running on the coprocessor, which polls a 64 KB window and logs "Waiting for
 * an incoming message" until something arrives. Underneath it, UMSD drives the Marvell switch
 * over MDIO - and that is what lights the front-panel LEDs. The LEDs are not on the host's side
 * of the link at all, which is why they stay dark no matter how well the datapath works until a
 * port is brought up through here.
 *
 * THE TWO THINGS THAT MADE EARLIER ATTEMPTS FAIL
 *
 * The field map was read correctly off a live window - op, sub, port and payload were all in the
 * right places - and messages built from it were still ignored, twice. The reasons are worth
 * stating where someone will read them:
 *
 *   - The request length at NWA_REQ_LEN was never written, so the far side had no reason to look.
 *   - The answer was waited for on NWA_TURN, which is the HOST's own field. The target never
 *     writes it. It answers on NWA_STATUS.
 *
 * A complete message, sent into silence, watched at the wrong address. Nothing about the format
 * was wrong; two fields were simply not part of it yet. See docs/npuep/netagent.md.
 */

#include <sys/param.h>
#include <sys/bus.h>
#include <sys/kernel.h>
#include <sys/lock.h>
#include <sys/malloc.h>
#include <sys/module.h>
#include <sys/mutex.h>
#include <sys/sx.h>
#include <sys/sysctl.h>
#include <sys/systm.h>
#include <sys/taskqueue.h>
#include <sys/time.h>		/* time_uptime, for npunwa_heal_look */

#include <machine/bus.h>
#include <machine/resource.h>
#include <sys/rman.h>

#include <sys/socket.h>
#include <net/if.h>
#include <net/if_media.h>	/* IFM_*: a switch socket's medium (npunwa_media_apply) */

#include "npuep.h"
#include "npunwa.h"

/*
 * The far side answers a port operation in milliseconds. The vendor allows a second before it
 * will start a transaction and thirty for the answer; those are its numbers and there is no
 * reason to be braver than the people who wrote the other end.
 */
#define	NPUNWA_IDLE_WAIT	100	/* x 10 ms - waiting for the previous transaction */
#define	NPUNWA_REPLY_WAIT	3000	/* x 10 ms - waiting for the answer */

/*
 * NetAgent does not exist yet when this driver attaches, and that is not a fault in either of
 * them. The coprocessor's startup blocks on the host handshake, which npuep completes during its
 * own attach; NetAgent starts about fifteen seconds after that and only then publishes the
 * cookie. So a driver that reads the window at attach time finds zeros.
 *
 * The vendor's module handles this by re-queueing its own work and logging "waiting for facility
 * config availability", and that is the right shape: retry, do not block the load. Sixty seconds
 * is four times what the coprocessor has ever taken.
 */
#define	NPUNWA_READY_RETRY	(hz / 2)
#define	NPUNWA_READY_TRIES	120
/*
 * And past those sixty seconds for what is left of the driver's bring-up window at this attach, while
 * the coprocessor shows it is still coming up (#1432, NPUEP_BOOT_WAIT in npuep.c): on an owner's XGS
 * 136 on vendor version 22 the agent's cookie was still 0 at the sixty seconds of every boot, the
 * coprocessor's software not started yet. A look after the sixty asks npuep_coming_up, and one that is
 * not coming up ends the wait there; the task polls in either case, so no boot waits for this.
 */

/*
 * Link state, once the ports are up. One port per tick rather than all ten at once: each read is
 * a full mailbox transaction against a far side that is also serving its own poll loop, and
 * sweeping the panel once a second is far more resolution than a cable being plugged in needs.
 */
#define	NPUNWA_LINK_TICK	(hz / 10)

/*
 * THE HEAL (issue 1238). One boot of an XGS 136 left F1 receiving broadcast and nothing addressed to
 * it for 12 h 43 min: the PC's ARP requests were answered, its pings, TCP and IPv6 were not, and pf
 * saw none of them - the shape of a switch port whose "this is my address" entry no longer matches,
 * the shape a port the agent took down and up came back in (#1165); a reboot cured it. So a port
 * that, for NPUNWA_HEAL_QUIET seconds (nwa.mac_heal_quiet), has received broadcast or multicast and
 * nothing addressed to it while it sent NPUNWA_HEAL_OUT frames or more to one station has its address
 * named to the switch again - the request every carrier up makes, and the one the address was first
 * told with. At most NPUNWA_HEAL_TRIES times while its carrier stays up: a port whose peer never
 * answers by address - a dead gateway, a link that only exports - is named three times and left, and
 * a port still deaf after three is named again when its cable is taken out and put back, as at every
 * carrier up. nwa.mac_heal 0 turns it off.
 */
#define	NPUNWA_HEAL_QUIET	60
#define	NPUNWA_HEAL_QUIET_MIN	10
#define	NPUNWA_HEAL_TRIES	3
#define	NPUNWA_HEAL_OUT		2
#define	NPUNWA_HEAL_NONE	0	/* npunwa_heal_look: nothing to do */
#define	NPUNWA_HEAL_NAME	1	/* name the port's address again now */
#define	NPUNWA_HEAL_CURED	2	/* frames addressed to it came after it was named */

/*
 * THE AGENT SILENT (issue 1503): nothing answered for NPUNWA_REPLY_WAIT. An agent that had published its
 * window and then answered nothing was asked three times for each port's address and once to bring it up,
 * thirty seconds each, and called ready at the end whatever had come of it: with no port up, and none
 * asked again before the next restart. Now the first request without an answer ends the round. It is said
 * once, nwa.silent is 1 until something is answered, and the ports are asked again for as long as that
 * takes; nwa.ready is 1 once one of them is up. Nothing else waits for a silent agent: an ioctl gets
 * EAGAIN, which the link poll makes good, and an unload does not put the ports down.
 *
 * NPUNWA_NONE_RETRY is the pause where the agent answers and no port comes up, and between two looks for
 * an agent that has not come by the end of the wait for it, which was the last look before the next
 * restart until this change. A silent agent needs none, as each request waits its thirty seconds.
 * NPUNWA_UP_TRIES is how often one port that refused is asked in all, the others being up.
 */
#define	NPUNWA_NONE_RETRY	(10 * hz)
#define	NPUNWA_UP_TRIES		3

struct npunwa_port {
	uint32_t	id;
	int		link;		/* last carrier we read, -1 if never read */
	int		speed;		/* megabits, from the agent, 0 when dark */
	int		media;		/* 3 fibre, 0 copper, -1 unknown */
	int		up;		/* we commanded it up */
	int		up_fail;	/* times it refused to come up (NPUNWA_UP_TRIES) */
	int		named;		/* the switch took its own address as it came up */
	/*
	 * What the switch was last SUCCESSFULLY told about this port's catch-all. Starts at 0
	 * because that is the state UMSD leaves entry 1 in - written dead, matching nothing - so
	 * the first sweep has nothing to reconcile unless something actually wants it open.
	 */
	int		promisc;
	/*
	 * And about its multicast: 0 is the switch's own state, which drops every multicast frame
	 * but broadcast. IPv6 cannot find a neighbour through that - a solicitation goes to the
	 * solicited-node group, 33:33:ff:xx:xx:xx, and never arrived - so a port whose interface
	 * has joined any group is opened to multicast. allmulti_fail stops asking a port whose
	 * agent keeps refusing, after three.
	 */
	int		allmulti;
	int		allmulti_fail;
	/*
	 * And its frame size: the MTU the agent last accepted for it, 0 before the first, which it
	 * sets the switch port's frame limit from (npunwa_link_step); mtu_fail as allmulti_fail.
	 */
	int		mtu;
	int		mtu_fail;
	/* And its medium as set: the ifmedia word last applied, 0 none; media_set_fail as mtu_fail. */
	int		media_set;
	int		media_set_fail;
	/*
	 * The port's own address, as the agent answers a GET of NWA_SUB_MAC: one of the appliance's
	 * range, which the board's VPD EEPROM holds and the coprocessor read at its own boot. Taken
	 * by the interface before the agent is told it (npunwa_take_macs); agent_mac_ok 0 when the
	 * agent gave nothing usable, and the port keeps the address npugiu made.
	 */
	uint8_t		agent_mac[6];
	int		agent_mac_ok;
	/*
	 * The address the switch was last told is this port's, and mac_fail as allmulti_fail: the
	 * link sweep tells it again whenever the interface's moves (npunwa_link_step). mac_retell
	 * is set when the carrier comes up and cleared once the address is told again: the same
	 * address named once more, which is not a move.
	 */
	uint8_t		told_mac[6];
	int		mac_fail;
	int		mac_retell;
	/*
	 * The heal (npunwa_heal_look): the port's counts as the present window opened - broadcast and
	 * multicast in, addressed in, addressed out - when it opened, whether one is open, whether the
	 * address was named in it, and the namings since the carrier came up.
	 */
	uint64_t	heal_in_other;
	uint64_t	heal_in_ucast;
	uint64_t	heal_out_ucast;
	time_t		heal_since;
	int		heal_open;
	int		heal_named;
	int		heal_tries;
};

/* What one transaction found, handed back to whoever asked for it. */
struct npunwa_xfer_info {
	uint32_t	rb;		/* window offset the reply was read from */
	uint32_t	marker;
	uint32_t	status;
	uint32_t	replylen;	/* bytes, as the far side reported */
};

struct npunwa_softc {
	struct npuep_facility	 fac;
	struct mtx		 mtx;
	/*
	 * A taskqueue thread, not a callout, and the reason is the wait above: every step here
	 * talks to the mailbox, every mailbox transaction sleeps, and a callout handler is not a
	 * place where sleeping is allowed. Under callout_init_mtx it is worse than not allowed -
	 * a thirty-second reply wait would stall every other callout on the machine.
	 */
	struct taskqueue	*tq;
	struct timeout_task	 task;
	int			 tries;
	int			 ready_tries;	/* NPUNWA_READY_TRIES, or more in the bring-up window */
	int			 said_more;	/* the wait past NPUNWA_READY_TRIES said */
	time_t			 gave_up;	/* when the wait for the agent ended without it, 0 not */
	int			 said_none;	/* and that the agent refused every port */
	/*
	 * Two flags, not one, and the difference matters. running says the driver is alive and a
	 * mailbox wait is allowed to wait. stop says the periodic task must not run again and must
	 * not requeue itself. Detach needs to stop the task while still being allowed to use the
	 * mailbox itself, to put the ports back down - one flag cannot express that, and trying to
	 * make it do so wedged an unload inside taskqueue_free waiting for a thread that kept
	 * being handed new work.
	 */
	int			 running;
	int			 stop;
	int			 ready;		/* nwa.ready: a front port is up, the link poll runs */
	int			 silent;	/* nwa.silent: the last request got no answer */
	time_t			 silent_since;	/* when the first request without an answer was sent, 0 none */
	uint64_t		 silences;	/* nwa.silences */
	int			 busy;		/* a transaction is in the window */
	int			 sweep;		/* which port the link poll looks at next */

	/* the probe: the last raw request issued by hand, and what came back */
	uint32_t		 probe_req[NWA_RAW_MAX_REQ_WORDS];
	int			 probe_nreq;
	uint32_t		 probe_reply[NWA_RAW_MAX_REPLY_WORDS];
	int			 probe_len;	/* bytes, as the far side reported */
	int			 probe_err;

	struct npunwa_xfer_info	 probe_info;	/* where the probe's reply was, and what was there */

	uint32_t		 dump_off;	/* what the window reader is looking at */
	int			 dump_words;
	uint32_t		 body;		/* NWA_BODY_OFF's value, also the gate */
	uint32_t		 max_req;
	struct npunwa_port	 port[NPUEP_NFRONT];
	uint64_t		 commands, failures, timeouts;
	int			 mtu_follow;	/* nwa.mtu_follow: each port's MTU given to the agent */
	uint64_t		 mtu_sets;
	int			 mac_from_agent; /* hw.npuep.mac_from_agent: the ports' own addresses */
	int			 macs_taken;	/* nwa.macs_from_agent: -1 until decided, then how many */
	int			 macs_moved;	/* a port's address moved: the rpc side next */
	uint64_t		 mac_retells;	/* nwa.mac_retells */
	uint64_t		 mac_carrier_retells; /* nwa.mac_carrier_retells */
	int			 mac_heal;	/* nwa.mac_heal: 1 on, 0 off */
	int			 mac_heal_quiet; /* nwa.mac_heal_quiet, seconds */
	uint64_t		 mac_heals;	/* nwa.mac_heals */
	uint64_t		 mac_heals_cured; /* nwa.mac_heals_cured */
	int			 heal_test;	/* nwa.mac_heal_test: the port to be told a wrong address, -1 */
};

static struct npunwa_softc *npunwa_sc;
/* Held shared by whoever finds the module by npunwa_sc, for as long as it is used: npunwa_set_promisc. */
static struct sx npunwa_sc_lk;
SX_SYSINIT(npunwa_sc_lk, &npunwa_sc_lk, "npunwa softc");

static __inline uint32_t
nwa_rd(struct npunwa_softc *sc, bus_size_t o)
{
	if (npuep_gone)		/* see npuep_gone in npuep.h (#768) */
		return (0xFFFFFFFFU);
	return (bus_read_4(sc->fac.res, sc->fac.off + o));
}

static __inline void
nwa_wr(struct npunwa_softc *sc, bus_size_t o, uint32_t v)
{
	bus_write_4(sc->fac.res, sc->fac.off + o, v);
}

static __inline void
nwa_barrier(struct npunwa_softc *sc)
{
	bus_barrier(sc->fac.res, sc->fac.off, NWA_REQ_SIZE + 0x60,
	    BUS_SPACE_BARRIER_READ | BUS_SPACE_BARRIER_WRITE);
}

static int
nwa_wait(struct npunwa_softc *sc, bus_size_t off, uint32_t want, int ticks)
{
	int i;

	mtx_assert(&sc->mtx, MA_OWNED);

	for (i = 0; i < ticks; i++) {
		uint32_t v = nwa_rd(sc, off);

		if (v == want)
			return (0);
		if (v == 0xFFFFFFFFU) {
			npuep_set_gone("the NetAgent window read all ones");
			return (ENXIO);		/* the endpoint stopped decoding */
		}
		if (!sc->running || (sc->stop && sc->silent))
			return (ENXIO);		/* detach is waiting; do not make it wait */

		/*
		 * msleep releases the mutex for the duration of the sleep. pause does not, and
		 * that difference is the whole of "panic: sleeping thread holds npunwa": any
		 * other thread that then blocks on this mutex walks into propagate_priority(),
		 * finds the owner asleep, and takes the machine down. It took an unload racing
		 * the link poll to show it, which is to say it took four hours of not showing.
		 */
		msleep(&sc->busy, &sc->mtx, 0, "npunwa", hz / 100);
	}
	return (ETIMEDOUT);
}

/*
 * A request without an answer, after secs. The agent is silent once nothing has been answered for as long
 * as one answer is waited for: at the first request it never answers, and after thirty that find the
 * window still held, a second each. Said once, until something is answered.
 */
static void
npunwa_unanswered(struct npunwa_softc *sc, int secs)
{

	if (sc->silent)
		return;
	if (sc->silent_since == 0)
		sc->silent_since = time_uptime - secs;
	secs = (int)(time_uptime - sc->silent_since);
	if (secs < NPUNWA_REPLY_WAIT / 100)
		return;
	sc->silent = 1;
	sc->silences++;
	if (sc->ready)
		device_printf(sc->fac.dev, "nwa: the network agent stopped answering (nothing in %d s) - a "
		    "front port's link that comes or goes is not seen until it answers\n", secs);
	else
		device_printf(sc->fac.dev, "nwa: the network agent is there, but a request to it timed out "
		    "after %d s - the front ports not up yet stay down until it answers\n", secs);
}

static void
npunwa_answered(struct npunwa_softc *sc)
{

	if (sc->silent)
		device_printf(sc->fac.dev, "nwa: the network agent answers again, after %jd s\n",
		    (intmax_t)(time_uptime - sc->silent_since));
	sc->silent = 0;
	sc->silent_since = 0;
}

/*
 * One transaction, with the request body given as raw words.
 *
 * The order is the protocol, so it is written out plainly rather than decomposed: wait for idle,
 * length, body, signal, wait for the reply, read it, acknowledge. `reply` may be NULL; its first
 * two words are the marker and the status and are checked here, so a caller receives only
 * payload.
 *
 * Everything about the protocol lives here; npunwa_transact() below is this with the four fields
 * it knows about filled in. The raw form exists because the vendor's host sends requests this one
 * does not yet understand - a status poll with words in places our four-field view has no name
 * for - and reproducing those exactly is the only way to learn what they return.
 *
 * reqlen is written UNROUNDED at NWA_REQ_LEN, and the reply is read at body + reqlen, because
 * that is where the far side puts it. Getting this wrong reads the tail of our own request back
 * and calls it an answer.
 */
static int
npunwa_xfer(struct npunwa_softc *sc, const uint32_t *req, int nreq, uint32_t *reply, int nreply,
    struct npunwa_xfer_info *info)
{
	bus_size_t rb;
	uint32_t marker, status;
	int err, i, reqlen = nreq * 4;

	mtx_assert(&sc->mtx, MA_OWNED);

	if (nreq <= 0 || reqlen > (int)sc->max_req)
		return (EINVAL);
	/* On the way out a silent agent is asked nothing more: the request would be left in the window for it. */
	if (sc->stop && sc->silent)
		return (ENXIO);

again:
	err = nwa_wait(sc, NWA_STATUS, NWA_STATUS_IDLE, NPUNWA_IDLE_WAIT);
	if (err != 0) {
		/*
		 * Something is still in the window. Do NOT clear the status and barge in: the far
		 * side may be mid-reply, and a host that resets the other end's register to get
		 * its own turn is how two drivers end up writing the same slot. The acknowledgement
		 * is ours to give: a reply nobody waits for any more is let go of by it.
		 */
		if (err == ETIMEDOUT) {
			nwa_wr(sc, NWA_TURN, NWA_TURN_ACK);
			nwa_barrier(sc);
			npunwa_unanswered(sc, NPUNWA_IDLE_WAIT / 100);
		}
		sc->timeouts++;
		return (err);
	}

	for (i = 0; i < nreq; i++)
		nwa_wr(sc, sc->body + i * 4, req[i]);

	nwa_wr(sc, NWA_REQ_LEN, (uint32_t)reqlen);
	nwa_barrier(sc);
	nwa_wr(sc, NWA_TURN, NWA_TURN_REQUEST);		/* last, and it is the signal */
	nwa_barrier(sc);

	sc->commands++;

	err = nwa_wait(sc, NWA_STATUS, NWA_STATUS_REPLY, NPUNWA_REPLY_WAIT);
	if (err != 0) {
		/*
		 * Taken back, as the vendor's host does after its own thirty seconds. Left standing,
		 * it would be answered by an agent that comes back between two requests, which would
		 * then wait for an acknowledgement nobody gives, the window held for good.
		 */
		if (err == ETIMEDOUT) {
			nwa_wr(sc, NWA_TURN, NWA_TURN_ACK);
			nwa_barrier(sc);
			npunwa_unanswered(sc, NPUNWA_REPLY_WAIT / 100);
		}
		sc->timeouts++;
		return (err);
	}
	if (sc->silent_since != 0) {
		/*
		 * The first answer since a request was given up may be that one's, come late: the
		 * window does not say which request an answer is for. Taken for this one's, a port
		 * would count as brought up that the agent was never asked for. So it says that the
		 * agent is back, and no more, and this request is made again: every one can be.
		 */
		npunwa_answered(sc);
		nwa_wr(sc, NWA_TURN, NWA_TURN_ACK);
		nwa_barrier(sc);
		goto again;
	}
	nwa_barrier(sc);

	/* The reply follows the request at the UNROUNDED request length. */
	rb = sc->body + reqlen;
	marker = nwa_rd(sc, rb + NWA_RP_MARKER);
	status = nwa_rd(sc, rb + NWA_RP_STATUS);

	/*
	 * Hand back where we looked and what was there, if the caller wants it. This used to be
	 * written into the softc, which meant the link poll overwrote it between a probe issuing a
	 * request and anyone reading the answer - so the probe reported another transaction's
	 * offsets as its own. Shared scratch space for per-call results is a way to measure the
	 * wrong thing and believe it.
	 */
	if (info != NULL) {
		info->rb = (uint32_t)rb;
		info->marker = marker;
		info->status = status;
		info->replylen = nwa_rd(sc, NWA_REPLY_LEN);
	}

	/*
	 * Read only as far as the far side says it wrote. Reading the whole buffer regardless
	 * meant a thousand MMIO reads across the link for a nine-byte answer, on every single
	 * probe - pointless traffic over a window another processor is also using.
	 *
	 * ROUND UP, and this is not a detail. The reply length counts BYTES and includes the
	 * eight-byte header, so a one-byte answer is nine. Dividing the payload by four and
	 * truncating gave zero words for it: the value was never read, the caller was handed a
	 * zero, and it looked exactly like a definite answer of "no".
	 *
	 * That is what hid link state on the ten switch ports for the whole life of this driver.
	 * The target's two handlers do not answer alike. The switch ports go through UMSD, whose
	 * npu_port_state_get sets ret_data.size = sizeof(param.state), and param.state is a u8 -
	 * so nine bytes, so zero words, so always "carrier down" and never a change to report.
	 * The four SoC ports are answered by NetAgent itself with a four-byte state - twelve
	 * bytes, one word - so they worked. Port9 reporting carrier while Port1 never did was not
	 * a property of the hardware. It was this line.
	 *
	 * The vendor's own host rounds up: NWA_NUM_DATA_CHUNCK(len) is NWA_PCI_ALIGN(len) / 4.
	 *
	 * Then mask the tail. Rounding up means the last word read may contain bytes the far side
	 * never wrote, and the window belongs to another processor, so those bytes are whatever it
	 * left there. A caller that tests the whole word - the link poll does, as (v != 0) - would
	 * read a port as up on the strength of somebody else's leftovers. Clearing them here fixes
	 * every caller at once and needs no per-attribute knowledge of field widths.
	 */
	if (reply != NULL) {
		int rlen = (int)nwa_rd(sc, NWA_REPLY_LEN);
		int plen = (rlen > (int)NWA_RP_PAYLOAD) ? rlen - (int)NWA_RP_PAYLOAD : 0;
		int want = (plen + 3) / 4;
		int tail = plen & 3;
		int have = want;

		if (have > nreply)
			have = nreply;
		for (i = 0; i < have; i++)
			reply[i] = nwa_rd(sc, rb + NWA_RP_PAYLOAD + 4 * i);
		/* Only if the partial word is one we actually read, rather than one nreply cut off. */
		if (tail != 0 && have == want && have > 0)
			reply[have - 1] &= (1U << (8 * tail)) - 1;
		for (; i < nreply; i++)
			reply[i] = 0;
	}

	nwa_wr(sc, NWA_TURN, NWA_TURN_ACK);
	nwa_barrier(sc);

	if (marker != NWA_RP_MARKER_VALUE) {
		device_printf(sc->fac.dev,
		    "nwa: reply marker 0x%08x, expected 0x%02x - refusing to parse it\n",
		    marker, NWA_RP_MARKER_VALUE);
		sc->failures++;
		return (EBADMSG);
	}
	if (status != NWA_RP_STATUS_OK) {
		sc->failures++;
		return (EIO);
	}
	return (0);
}

/*
 * The four-field request this driver actually uses, which is the raw one with a fixed shape.
 */
static int
npunwa_transact(struct npunwa_softc *sc, uint32_t op, uint32_t sub, uint32_t port,
    const uint32_t *pl, int npl, uint32_t *reply, int nreply)
{
	uint32_t req[NWA_REQ_SIZE / 4];
	int i;

	memset(req, 0, sizeof(req));
	req[NWA_RQ_OP / 4] = op;
	req[NWA_RQ_SUB / 4] = sub;
	req[NWA_RQ_PORT / 4] = port;
	for (i = 0; i < npl && (NWA_RQ_PAYLOAD / 4) + i < NWA_REQ_SIZE / 4; i++)
		req[(NWA_RQ_PAYLOAD / 4) + i] = pl[i];

	return (npunwa_xfer(sc, req, NWA_REQ_SIZE / 4, reply, nreply, NULL));
}

/*
 * The window holds exactly one transaction, and the wait above releases the mutex: whoever has one to make
 * takes the window first, and waits here while another's is in it. The task below, an ioctl that opens a
 * port's catch-all and a probe written by hand all come through here. 0 with the window taken, which
 * npunwa_window_give gives back; ENXIO once the module is going.
 */
static int
npunwa_window_take(struct npunwa_softc *sc)
{

	mtx_assert(&sc->mtx, MA_OWNED);

	while (sc->busy) {
		if (!sc->running)
			return (ENXIO);
		msleep(&sc->busy, &sc->mtx, 0, "npunwaq", hz / 10);
	}
	sc->busy = 1;
	return (0);
}

static void
npunwa_window_give(struct npunwa_softc *sc)
{

	mtx_assert(&sc->mtx, MA_OWNED);

	sc->busy = 0;
	wakeup(&sc->busy);
}

static int
npunwa_command_n(struct npunwa_softc *sc, uint32_t op, uint32_t sub, uint32_t port,
    const uint32_t *pl, int npl, uint32_t *reply, int nreply)
{
	int err;

	err = npunwa_window_take(sc);
	if (err != 0)
		return (err);
	err = npunwa_transact(sc, op, sub, port, pl, npl, reply, nreply);
	npunwa_window_give(sc);

	return (err);
}

/* The common case: one payload word. */
static int
npunwa_command(struct npunwa_softc *sc, uint32_t op, uint32_t sub, uint32_t port,
    uint32_t payload, uint32_t *reply, int nreply)
{

	return (npunwa_command_n(sc, op, sub, port, &payload, 1, reply, nreply));
}

/* Set a port's administrative state. This is the one that lights the LED. */
static int
npunwa_port_set_state(struct npunwa_softc *sc, int n, int up)
{
	return (npunwa_command(sc, NWA_OP_SET, NWA_SUB_STATE, npuep_front_ports[n].tag,
	    up ? 1 : 0, NULL, 0));
}

static int
npunwa_port_get(struct npunwa_softc *sc, int n, uint32_t sub, uint32_t *out)
{
	return (npunwa_command(sc, NWA_OP_GET, sub, npuep_front_ports[n].tag, 0, out, 1));
}

/*
 * Tell the switch which address belongs to this port, which is the whole reason unicast works.
 *
 * The coprocessor's switch is a Marvell 88E6193X and UMSD sets its TCAM up with exactly two live
 * entries: entry 0 matches broadcast and sends it to the CPU port, and entry 254 matches
 * everything else with dpvMode OVERRIDE_DPV and a destination port vector of zero, which is a
 * drop. The vendor's own comment in umsd says so plainly - "On this stage, only Broadcast mode is
 * enabled, for other packets TCAM HIT will be only on Drop entry, which drops the packet".
 *
 * Every other entry is initialised DEAD on purpose. The per-port "this is my address" entry is
 * written with its octet mask at 0x00, which that file's own table defines as "Never Hit. Used to
 * prevent a TCAM hit from occurring from this entry", and the comment beside it says the mask will
 * be changed to 0xff when a MAC arrives. The promiscuous entry and the twenty-four unicast and
 * multicast filter entries are dead in the same way.
 *
 * So the switch drops every unicast frame until the host names the port's address, and that is
 * measurable rather than argued: thirty unicast frames sent between two front ports over a patch
 * cable arrived zero times, to the port's own address and to an address nobody owned, while
 * broadcast arrived normally and the fastpath's drop counters stayed at zero throughout - because
 * the frame never reached the fastpath at all.
 *
 * It is not the forwarding database. UMSD flushes the whole ATU at init and then disables learning
 * on every port by zeroing the Port Association Vector, so there are no entries to look anything
 * up in. An earlier guess that the switch was forwarding these frames to the trunk was wrong.
 *
 * The vendor's Linux host does send this, as nwa_port_mac_set in its pport_hw_ops. This driver
 * never did, which is why it could transmit perfectly and receive only broadcast.
 *
 * The address is the one the interface already has; npugiu owns the ifnets and the same value
 * already goes to the fastpath's logical-interface table, so nothing new is invented here.
 *
 * Layout confirmed byte for byte against a captured message from the appliance's own firmware:
 * op 3, attr 3, port 0x8100, and the address as six raw bytes in transmission order starting at
 * the payload offset - so the first payload word holds octets 0 to 3 and the second holds 4 and
 * 5. Written out with this project's documentation prefix, 02:00:00:aa:bb:cc becomes payload
 * words 0xaa000002 and 0x0000ccbb.
 *
 * The capture itself used the appliance's own base address, which is not reproduced here: a real
 * hardware identifier belonging to the machine this runs on has no business in a public tree, and
 * tools/check-private-data.py is what caught it being put there.
 */
static int
npunwa_port_tell_mac(struct npunwa_softc *sc, int n, const uint8_t *mac)
{
	uint32_t pl[2];

	pl[0] = (uint32_t)mac[0] | ((uint32_t)mac[1] << 8) |
	    ((uint32_t)mac[2] << 16) | ((uint32_t)mac[3] << 24);
	pl[1] = (uint32_t)mac[4] | ((uint32_t)mac[5] << 8);

	return (npunwa_command_n(sc, NWA_OP_SET, NWA_SUB_MAC,
	    npuep_front_ports[n].tag, pl, 2, NULL, 0));
}

static int
npunwa_port_set_mac(struct npunwa_softc *sc, int n)
{
	uint8_t mac[6];

	if (npugiu_front_mac(n, mac) != 0)
		return (ENXIO);
	return (npunwa_port_tell_mac(sc, n, mac));
}

/*
 * Open or close the switch's catch-all for one front port.
 *
 * npunwa_port_set_mac arms the per-port "this is my address" TCAM entry, which is what an ordinary
 * interface wants: the switch then delivers unicast addressed to that port and drops the rest. A
 * BRIDGE wants the opposite. Its whole function is to receive frames addressed to other machines
 * and forward them, so a bridged port that only accepts its own address forwards nothing but
 * broadcast - and looks like it is half working, which is the worst way for this to fail.
 *
 * UMSD's TCAM entry 1 is the catch-all, and it is written dead: its source-port vector mask is
 * 0x7FF, so it can never match. umsd_port_promisc_set arms it by clearing that port's bit in the
 * mask. This attribute is what reaches that code.
 *
 * This sleeps - npunwa_command waits for the mailbox - so it is exported for npugiu to call from
 * its ioctl path with no lock held, never from the datapath.
 */
static int
npunwa_promisc_apply(struct npunwa_softc *sc, int idx, int on)
{
	int err;

	mtx_assert(&sc->mtx, MA_OWNED);

	on = on ? 1 : 0;
	if (sc->port[idx].promisc == on)
		return (0);

	err = npunwa_command(sc, NWA_OP_SET, NWA_SUB_PROMISC,
	    npuep_front_ports[idx].tag, (uint32_t)on, NULL, 0);
	if (err == 0)
		sc->port[idx].promisc = on;
	return (err);
}

/*
 * Open or close one front port to multicast (NWA_SUB_ALLMULTI), the attribute the vendor's agent
 * defines beside the catch-all. Sleeps on the mailbox like it; called only from the link poll.
 */
static int
npunwa_allmulti_apply(struct npunwa_softc *sc, int idx, int on)
{
	int err;

	mtx_assert(&sc->mtx, MA_OWNED);

	on = on ? 1 : 0;
	if (sc->port[idx].allmulti == on)
		return (0);

	err = npunwa_command(sc, NWA_OP_SET, NWA_SUB_ALLMULTI,
	    npuep_front_ports[idx].tag, (uint32_t)on, NULL, 0);
	if (err == 0) {
		sc->port[idx].allmulti = on;
		sc->port[idx].allmulti_fail = 0;
	} else
		sc->port[idx].allmulti_fail++;
	return (err);
}

int
npunwa_set_promisc(int idx, int on)
{
	struct npunwa_softc *sc;
	int err, ask;

	if (idx < 0 || idx >= npuep_nfront)
		return (ENXIO);

	/* npunwa_detach frees nothing while this is in here. The wait for an answer may sleep with it held. */
	sx_slock(&npunwa_sc_lk);
	sc = npunwa_sc;
	if (sc == NULL) {
		sx_sunlock(&npunwa_sc_lk);
		return (ENXIO);
	}

	/*
	 * Before the ports are up, and of a silent agent, nothing is asked: this is an ioctl, and may not wait.
	 * Nor is it said for each port: the driver has said that the agent does not answer, and asks by itself.
	 */
	mtx_lock(&sc->mtx);
	ask = sc->ready && !sc->silent;
	err = ask ? npunwa_promisc_apply(sc, idx, on) : EAGAIN;
	mtx_unlock(&sc->mtx);

	if (ask && err != 0)
		device_printf(sc->fac.dev,
		    "nwa: %s would not %s its catch-all (%d) - retrying from the link poll\n",
		    npuep_front_ports[idx].label, on ? "open" : "close", err);
	sx_sunlock(&npunwa_sc_lk);
	return (err);
}

/*
 * Each port's own address, asked of the agent (issue 730).
 *
 * npugiu names the ports before the agent answers anything, from the address the coprocessor
 * advertises at the handshake - 00:01:02:03:04:05 on every appliance of the family, a placeholder
 * - so every XGS 126, 136 and 107 carried the same fourteen addresses, 02:01:02:03:04:06 onwards.
 * The agent knows better. Asked with NWA_OP_GET and NWA_SUB_MAC it answers each port with an
 * address of the appliance's own range, the one the vendor's software gives that port: the base its platform
 * database read from the board's VPD EEPROM, Port1 the base itself, and so on - and it answers so
 * even after the host has told it another, so the read is the agent's record and not an echo. The
 * reply is the six bytes in transmission order, the layout npunwa_port_set_mac writes. The OCTEON
 * TX driver has asked its own agent the same from the start.
 *
 * Read here, under the lock, before anything is told; taken by the interfaces outside it
 * (npunwa_take_macs), because changing an interface's address sleeps. An answer that is zero, a
 * group address or one another port already has is not taken, and that port keeps its address. From an
 * agent that falls silent none is taken: OPNsense has gone on with the addresses made at attach by the
 * time it answers, and a lagg or an address of the owner's own may rest on them (#1503).
 */
static int
npunwa_read_macs(struct npunwa_softc *sc)
{
	uint32_t r[2];
	int n, k, t, got = 0;

	mtx_assert(&sc->mtx, MA_OWNED);

	for (n = 0; n < npuep_nfront; n++) {
		struct npunwa_port *p = &sc->port[n];
		uint8_t *m = p->agent_mac;

		p->agent_mac_ok = 0;
		if (!sc->mac_from_agent)
			continue;
		/*
		 * Three tries: asked by hand while the agent was busy with its own poll, four of
		 * fourteen ports answered nothing on the first and their address on the second.
		 */
		for (t = 0; t < 3; t++) {
			r[0] = r[1] = 0;
			if (npunwa_command(sc, NWA_OP_GET, NWA_SUB_MAC, npuep_front_ports[n].tag,
			    0, r, 2) == 0 && (r[0] | r[1]) != 0)
				break;
			if (sc->silent)
				return (0);
		}
		if (t == 3)
			continue;
		m[0] = r[0] & 0xff;
		m[1] = (r[0] >> 8) & 0xff;
		m[2] = (r[0] >> 16) & 0xff;
		m[3] = (r[0] >> 24) & 0xff;
		m[4] = r[1] & 0xff;
		m[5] = (r[1] >> 8) & 0xff;
		if ((m[0] | m[1] | m[2] | m[3] | m[4] | m[5]) == 0 || (m[0] & 0x01) != 0)
			continue;
		for (k = 0; k < n; k++)
			if (sc->port[k].agent_mac_ok &&
			    memcmp(sc->port[k].agent_mac, m, sizeof(p->agent_mac)) == 0)
				break;
		if (k < n)
			continue;
		p->agent_mac_ok = 1;
		got++;
	}
	return (got);
}

/*
 * The interfaces take the addresses read. Not under the lock: if_setlladdr reinitialises a
 * running interface and runs the address-change handlers, both of which can sleep. Then the
 * interface table on the fastpath is told (npurpc_front_macs_changed), whose entries were made
 * with the old addresses moments before - the source the fastpath writes into every frame it
 * forwards out of a port.
 */
static void
npunwa_take_macs(struct npunwa_softc *sc)
{
	int n, took = 0;

	for (n = 0; n < npuep_nfront; n++) {
		if (!sc->port[n].agent_mac_ok)
			continue;
		if (npugiu_front_mac_set(n, sc->port[n].agent_mac) == 0)
			took++;
		else
			sc->port[n].agent_mac_ok = 0;
	}
	if (took > 0)
		npurpc_front_macs_changed();
	sc->macs_taken = took;
	device_printf(sc->fac.dev, "nwa: %d of %d ports took their own address from the agent%s\n",
	    took, npuep_nfront, took < npuep_nfront ? " - the rest keep the one made at attach" : "");
}

/* Bring one port up, and read back what came of it. EIO or EBADMSG: refused, said at the first. */
static int
npunwa_port_up(struct npunwa_softc *sc, int n)
{
	struct npunwa_port *p = &sc->port[n];
	uint32_t v;
	int err;

	mtx_assert(&sc->mtx, MA_OWNED);

	p->id = npuep_front_ports[n].tag;
	p->link = -1;		/* unknown, so the first sweep always reports */
	p->media = -1;
	p->promisc = 0;		/* the switch's own state after a reset */
	p->allmulti = 0;
	p->allmulti_fail = 0;

	err = npunwa_port_set_state(sc, n, 1);
	if (err != 0) {
		if ((err == EIO || err == EBADMSG) && ++p->up_fail == 1)
			device_printf(sc->fac.dev, "nwa: %s refused to come up\n",
			    npuep_front_ports[n].label);
		return (err);
	}
	p->up = 1;

	/*
	 * And name its address, without which the switch drops every unicast frame the
	 * port receives. A port that refuses is still up and still carries broadcast, so
	 * this is reported and not fatal.
	 */
	if (npunwa_port_set_mac(sc, n) != 0)
		device_printf(sc->fac.dev,
		    "nwa: %s would not take its own address - it will "
		    "receive broadcast only\n", npuep_front_ports[n].label);
	else {
		p->named = 1;
		(void)npugiu_front_mac(n, p->told_mac);
	}

	/*
	 * Read as down whatever it answers, so that the link poll's first look at a port
	 * with its carrier says it came up. Until issue 1238 a port that answered up here was
	 * taken as known to be up: its first look saw no change, so the stack was never told
	 * its link (ifconfig's "no carrier", by npugiu_media_status) and its address was not
	 * named again at carrier up as every other port's is - told once, a moment after the
	 * port was commanded up.
	 */
	if (npunwa_port_get(sc, n, NWA_SUB_STATE, &v) == 0)
		p->link = 0;
	p->heal_open = 0;
	p->heal_tries = 0;
	if (npunwa_port_get(sc, n, NWA_SUB_MEDIA, &v) == 0)
		p->media = (int)v;
	return (0);
}

/* How many front ports are up, and the line that says it: install/verify.sh reads the last one. */
static int
npunwa_ports_up(struct npunwa_softc *sc)
{
	int n, up = 0, named = 0;

	for (n = 0; n < npuep_nfront; n++) {
		up += sc->port[n].up;
		named += sc->port[n].named;
	}
	/*
	 * Do not report carrier here. A port that has just been commanded up has not finished
	 * autonegotiating, so this reads zero on a cable that is plugged in and working - which is
	 * exactly what the first version did, and it looked like a fault. The link poll below says
	 * what is actually connected, a moment later.
	 */
	if (up != 0)
		device_printf(sc->fac.dev, "nwa: %d of %d ports up, %d told their own address\n",
		    up, npuep_nfront, named);
	return (up);
}

/*
 * Bring every port we know about up. A port that refuses is reported and skipped: one dead port is not a
 * reason to leave the others dark. Returns how many are up.
 */
static int
npunwa_bring_up(struct npunwa_softc *sc)
{
	int n;

	mtx_assert(&sc->mtx, MA_OWNED);

	/*
	 * All fourteen, not the ten behind the switch.
	 *
	 * The four SoC ports were dark for the life of this driver because nothing ever asked for
	 * them: the identifier used to be computed as 0x8000 + n * 0x100, which cannot express the
	 * 0x0001 to 0x0004 they actually answer to. The agent knows them perfectly well - asked for
	 * their addresses it returns the same ones the vendor's kernel prints - so the only thing
	 * that was ever missing was the request. This loop is also what lights them: a port comes up
	 * because it is commanded up, and nothing else here does that.
	 */
	for (n = 0; n < npuep_nfront; n++)
		if (npunwa_port_up(sc, n) != 0 && sc->silent)
			break;		/* and asked again from the first: npunwa_ready_step, npunwa_link_step */
	return (npunwa_ports_up(sc));
}

/*
 * A switch socket's speed and duplex, as its interface asked (npugiu_media_change): KSETTINGS
 * (0x55) {autonegotiation, megabits, full duplex}, then what autonegotiation advertises (0x43) -
 * second, because turning autonegotiation on rewrites what the PHY advertises. The OCTEON TX
 * driver's octep_dp_media_change, the same mapping: autoselect is autonegotiation with all of
 * 10, 100 and 1000 full advertised; 1000baseT is autonegotiation with 1000 full alone, as a
 * gigabit copper link is never forced; 100baseTX and 10baseT are forced, full or half.
 *
 * The agent takes the port down and up for a set, so a set is skipped when a GET of KSETTINGS - and,
 * with autonegotiation, of what is advertised - already answers what is asked: an autoselect asked
 * again does not bounce the link. Under sc->mtx, from the link poll.
 */
static int
npunwa_media_apply(struct npunwa_softc *sc, int n, int m)
{
	uint32_t tag = npuep_front_ports[n].tag, ks[3], cur[3], adv, have;
	int err;

	switch (IFM_SUBTYPE(m)) {
	case IFM_AUTO:
		ks[0] = 1; ks[1] = 1000; ks[2] = 1; adv = NWA_ADV_ALL;
		break;
	case IFM_1000_T:
		ks[0] = 1; ks[1] = 1000; ks[2] = 1; adv = NWA_ADV_1000F;
		break;
	case IFM_100_TX:
		ks[0] = 0; ks[1] = 100; ks[2] = (m & IFM_FDX) != 0; adv = 0;
		break;
	case IFM_10_T:
		ks[0] = 0; ks[1] = 10; ks[2] = (m & IFM_FDX) != 0; adv = 0;
		break;
	default:
		return (EINVAL);
	}
	/* what is in place already is not set again: a set bounces the link */
	if (npunwa_command(sc, NWA_OP_GET, NWA_SUB_KSETTINGS, tag, 0, cur, 3) == 0 &&
	    cur[0] == ks[0] && cur[1] == ks[1] && cur[2] == ks[2] &&
	    (ks[0] == 0 || (npunwa_command(sc, NWA_OP_GET, NWA_SUB_ADV, tag, 0, &have, 1) == 0 &&
	    have == adv)))
		return (0);
	err = npunwa_command_n(sc, NWA_OP_SET, NWA_SUB_KSETTINGS, tag, ks, 3, NULL, 0);
	if (err == 0 && ks[0] == 1)
		err = npunwa_command(sc, NWA_OP_SET, NWA_SUB_ADV, tag, adv, NULL, 0);
	return (err);
}

/* A new window for the heal: the port's counts now, and its address not named in it yet. */
static void
npunwa_heal_open(struct npunwa_port *p, time_t now, uint64_t in_other, uint64_t in_ucast,
    uint64_t out_ucast)
{
	p->heal_in_other = in_other;
	p->heal_in_ucast = in_ucast;
	p->heal_out_ucast = out_ucast;
	p->heal_since = now;
	p->heal_open = 1;
	p->heal_named = 0;
}

/*
 * One look at one port for the heal (THE HEAL, at NPUNWA_HEAL_QUIET), from its counts now; under
 * sc->mtx, and nothing is sent here - the link poll does what this answers. The caller looks only at
 * a port that is up, has its carrier and its catch-all closed, and closes the window of any other, so
 * that the next look opens a new one. A window opens at the first look, whenever frames addressed to
 * the port arrive - a cure, if its address was named in that window - and at every naming; one
 * NPUNWA_HEAL_QUIET seconds old with nothing addressed to the port in it asks for the address to be
 * named when broadcast or multicast came in and NPUNWA_HEAL_OUT frames or more went out to one
 * station meanwhile, and the port has been named fewer than NPUNWA_HEAL_TRIES times since its carrier
 * came up. A cure does not give the tries back: a peer that speaks to the port by address only now
 * and then - every ninety seconds, say - would otherwise have it named and "cured" at that rate for
 * as long as it is up.
 */
static int
npunwa_heal_look(struct npunwa_softc *sc, struct npunwa_port *p, time_t now, uint64_t in_other,
    uint64_t in_ucast, uint64_t out_ucast)
{
	int quiet, named, due;

	quiet = sc->mac_heal_quiet < NPUNWA_HEAL_QUIET_MIN ? NPUNWA_HEAL_QUIET_MIN :
	    sc->mac_heal_quiet;
	if (!p->heal_open || in_other < p->heal_in_other || in_ucast < p->heal_in_ucast ||
	    out_ucast < p->heal_out_ucast) {
		/* the first look, or counts that started again: a window from here */
		npunwa_heal_open(p, now, in_other, in_ucast, out_ucast);
		return (NPUNWA_HEAL_NONE);
	}
	if (in_ucast != p->heal_in_ucast) {
		named = p->heal_named;
		npunwa_heal_open(p, now, in_other, in_ucast, out_ucast);
		if (!named)
			return (NPUNWA_HEAL_NONE);
		sc->mac_heals_cured++;
		return (NPUNWA_HEAL_CURED);
	}
	if (now - p->heal_since < quiet)
		return (NPUNWA_HEAL_NONE);
	due = in_other != p->heal_in_other && out_ucast - p->heal_out_ucast >= NPUNWA_HEAL_OUT &&
	    p->heal_tries < NPUNWA_HEAL_TRIES;
	npunwa_heal_open(p, now, in_other, in_ucast, out_ucast);
	return (due ? NPUNWA_HEAL_NAME : NPUNWA_HEAL_NONE);
}

/*
 * One port per tick. Reports a change and nothing else, so the log says when a cable moved rather
 * than repeating itself once a second forever.
 */
static int
npunwa_link_step(struct npunwa_softc *sc)
{
	struct npunwa_port *p;
	uint32_t v;
	int n;

	mtx_assert(&sc->mtx, MA_OWNED);

	n = sc->sweep;
	if (n < 0 || n >= npuep_nfront)
		n = 0;
	sc->sweep = (n + 1 >= npuep_nfront) ? 0 : n + 1;
	p = &sc->port[n];

	/*
	 * A port that is not up beside others that are: asked again at its turn - as often as it takes
	 * where the agent fell silent before it was asked, NPUNWA_UP_TRIES times in all where it refused
	 * (#1503).
	 */
	if (!p->up && p->up_fail < NPUNWA_UP_TRIES) {
		if (npunwa_port_up(sc, n) == 0)
			(void)npunwa_ports_up(sc);
		else if (p->up_fail == NPUNWA_UP_TRIES)
			device_printf(sc->fac.dev, "nwa: %s refused to come up three times - not asking "
			    "again\n", npuep_front_ports[n].label);
	}

	if (p->up && npunwa_port_get(sc, n, NWA_SUB_STATE, &v) == 0) {
		int link = (v != 0);

		if (link != p->link) {
			device_printf(sc->fac.dev, "nwa: %s (0x%04x, %s) %s\n",
			    npuep_front_ports[n].label, p->id,
			    p->media == 3 ? "fibre" : "copper",
			    link ? "carrier up" : "carrier down");
			p->link = link;
			/*
			 * And tell the stack, which is the whole point of knowing. Printing it to
			 * the log told a human and left ifconfig, OPNsense's interface list, its
			 * gateway monitoring and its rc.linkup hooks all believing every port was
			 * up for ever.
			 *
			 * The speed goes with it, read only when the carrier is up. Asked while a
			 * port is dark, the ten behind the switch answer with their capability
			 * rather than with nothing, so a figure read then would be a speed the
			 * port is not running at.
			 */
			if (link && npunwa_port_get(sc, n, NWA_SUB_SPEED, &v) == 0)
				p->speed = (int)v;
			else
				p->speed = 0;
			/*
			 * And whether it runs half duplex, read beside the speed: a forced 10 or 100
			 * comes up half against a partner that negotiates, and so may a partner forced
			 * half; ifconfig and XGS: Ports say it. 1 full, 0 half; 0xff, an error or a
			 * port that does not answer it (the SoC ports) is taken as full.
			 */
			npugiu_set_half(n, link && npunwa_port_get(sc, n, NWA_SUB_DUPLEX, &v) == 0 &&
			    v == 0);
			/*
			 * And the port's address named again when its carrier comes up, by the
			 * reconcile below in this same turn - as the OCTEON TX driver's
			 * octep_dp_link_change does: a port the agent took down and up comes back with
			 * its "this is my address" entry closed, measured on the XGS 3300, and a
			 * medium set here does just that. Told while the port was still down, on
			 * 2026-11-15, the XGS 136's Port8 once passed no unicast after 1000baseT was
			 * set; one request at each carrier up. Asked for by a flag, not by
			 * forgetting the address told, so the reconcile knows the same address from
			 * a new one.
			 */
			if (link)
				p->mac_retell = 1;
			/* and the heal starts again with the carrier: a window, its namings */
			p->heal_open = 0;
			if (link)
				p->heal_tries = 0;
			npugiu_link_change(n, link, p->speed);
		}
	}
	/* Nothing more in this turn from a silent agent: each request would wait its thirty seconds. */
	if (sc->silent)
		return (NPUNWA_LINK_TICK);

	/*
	 * Reconcile the catch-all, because asking once is not enough.
	 *
	 * if_bridge arms promiscuous mode on a member the moment it is added, and OPNsense adds
	 * its members seconds after this driver loads - which on a measured boot was eight
	 * seconds BEFORE the agent's mailbox became usable. All eight requests were refused with
	 * EINVAL, nothing retried, and the bridge forwarded broadcast and nothing else while
	 * every port looked healthy. That is the worst shape a fault can take here.
	 *
	 * So the wanted state is read back from the ifnet every sweep and compared with what the
	 * switch was last successfully told. One port per tick, the same port the link work above
	 * just handled, so this costs one extra mailbox round trip only when the two disagree.
	 * It also covers any other reason a request might fail, not just the startup race.
	 */
	if (p->up) {
		int want = npugiu_promisc_wanted(n);

		if (want >= 0 && want != p->promisc &&
		    npunwa_promisc_apply(sc, n, want) == 0)
			device_printf(sc->fac.dev, "nwa: %s catch-all %s on retry\n",
			    npuep_front_ports[n].label, want ? "opened" : "closed");

		/*
		 * Multicast the same way, from the ifnet's own list: a group joined - every
		 * interface with an IPv6 address has joined two - opens the port, none closes it.
		 * Only here, never from the multicast ioctl, which the stack may issue from a
		 * context that cannot wait on the mailbox.
		 */
		want = npugiu_allmulti_wanted(n);
		if (want >= 0 && want != p->allmulti && p->allmulti_fail < 3) {
			if (npunwa_allmulti_apply(sc, n, want) == 0)
				device_printf(sc->fac.dev, "nwa: %s multicast %s\n",
				    npuep_front_ports[n].label, want ? "opened" : "closed");
			else if (p->allmulti_fail >= 3)
				device_printf(sc->fac.dev, "nwa: %s refused multicast three times - "
				    "not asking again\n", npuep_front_ports[n].label);
		}
	}

	/*
	 * THE ADDRESS, reconciled like the catch-all: whatever the interface has now is what the
	 * switch must be told, or it drops every unicast frame to it. An interface's address moves
	 * when OPNsense's MAC address field is set (`ifconfig link`), or when it puts the interface
	 * back on its hardware address - and until issue 730 nothing here followed either, so a port
	 * given another address received broadcast only. Told again within a sweep; the interface
	 * table on the fastpath follows from the task, outside this lock (sc->macs_moved).
	 *
	 * The carrier coming up (mac_retell, above) tells it too, and that is not a move: the same
	 * address named again changes nothing the fastpath holds. So it is counted apart, in
	 * nwa.mac_carrier_retells, and said only on a verbose boot. Taken for a move, as it was
	 * from #1165, every carrier up was logged as another address, counted in
	 * nwa.mac_retells and started the fastpath's programming pass again - some 45 seconds of
	 * read-backs, and its line that all the front ports are confirmed once more (#1216).
	 *
	 * Nor is the catch-all sent again after it: on the switch ports the agent's handler rewrites
	 * the own-address TCAM entry alone, not the catch-all (umsd_port_promisc_set) or multicast
	 * entries; for the coprocessor's own ports that handler is not in the published sources.
	 */
	if (p->up && p->mac_fail < 3) {
		uint8_t now[6];
		int moved = 0, tell = 0;

		if (npugiu_front_mac(n, now) == 0) {
			moved = (memcmp(now, p->told_mac, sizeof(now)) != 0);
			tell = moved || p->mac_retell;
		}
		if (tell && npunwa_port_set_mac(sc, n) == 0) {
			memcpy(p->told_mac, now, sizeof(now));
			p->mac_fail = 0;
			p->mac_retell = 0;
			if (moved) {
				sc->mac_retells++;
				sc->macs_moved = 1;
				device_printf(sc->fac.dev, "nwa: %s has another address - the switch "
				    "told\n", npuep_front_ports[n].label);
			} else {
				sc->mac_carrier_retells++;
				if (bootverbose)
					device_printf(sc->fac.dev, "nwa: %s carrier up - its "
					    "address named to the switch again\n",
					    npuep_front_ports[n].label);
			}
		} else if (tell && ++p->mac_fail >= 3)
			device_printf(sc->fac.dev, "nwa: %s refused its %saddress three times - "
			    "not asking again\n", npuep_front_ports[n].label, moved ? "new " : "");
	}

	/*
	 * THE HEAL'S TEST (nwa.mac_heal_test): the switch told an address that is not the port's - its
	 * own with the locally administered bit turned over, so no other station's - while told_mac
	 * keeps the port's, so that the reconcile above does not put it right and the heal below has
	 * to. A port so told, if the switch delivers by the address it was told, receives broadcast
	 * and nothing addressed to it: the shape of issue 1238, made on purpose, on one port.
	 */
	if (p->up && sc->heal_test == n) {
		uint8_t wrong[6];

		sc->heal_test = -1;
		if (npugiu_front_mac(n, wrong) == 0) {
			wrong[0] ^= 0x02;
			if (npunwa_port_tell_mac(sc, n, wrong) == 0) {
				p->heal_open = 0;
				device_printf(sc->fac.dev, "nwa: %s told an address not its own, as "
				    "nwa.mac_heal_test asked\n", npuep_front_ports[n].label);
			} else
				device_printf(sc->fac.dev, "nwa: %s refused the address of "
				    "nwa.mac_heal_test\n", npuep_front_ports[n].label);
		}
	}

	/*
	 * THE HEAL (at NPUNWA_HEAL_QUIET): a port that receives broadcast and nothing addressed to it
	 * while it sends has its address named to the switch again - not a port whose catch-all is
	 * open, which receives by that and not by its address, nor one that refused its address.
	 */
	if (sc->mac_heal && p->up && p->link == 1 && p->promisc == 0 && p->mac_fail < 3) {
		uint64_t other, ucast, out;
		time_t since = p->heal_since;
		int what;

		if (npugiu_port_traffic(n, &other, &ucast, &out) != 0) {
			p->heal_open = 0;
			what = NPUNWA_HEAL_NONE;
		} else
			what = npunwa_heal_look(sc, p, time_uptime, other, ucast, out);
		if (what == NPUNWA_HEAL_CURED)
			device_printf(sc->fac.dev, "nwa: %s receives frames addressed to it again, "
			    "%jd s after its address was named\n", npuep_front_ports[n].label,
			    (intmax_t)(time_uptime - since));
		else if (what == NPUNWA_HEAL_NAME) {
			p->heal_tries++;
			if (npunwa_port_set_mac(sc, n) == 0) {
				p->heal_named = 1;
				sc->mac_heals++;
				device_printf(sc->fac.dev, "nwa: %s received broadcast and nothing "
				    "addressed to it for %jd s while it sent - its address named to the "
				    "switch again (%d of %d%s)\n", npuep_front_ports[n].label,
				    (intmax_t)(time_uptime - since), p->heal_tries, NPUNWA_HEAL_TRIES,
				    p->heal_tries >= NPUNWA_HEAL_TRIES ?
				    ", the last while its carrier stays up" : "");
			} else if (++p->mac_fail >= 3)
				device_printf(sc->fac.dev, "nwa: %s refused its address three times - "
				    "not asking again\n", npuep_front_ports[n].label);
		}
	} else
		p->heal_open = 0;

	/*
	 * THE FRAME SIZE, given to the agent as the vendor's host gives it: nwa_port_mtu_set, from
	 * pport's ndo_change_mtu - op SET, attribute 0x02, the port's tag and the MTU - so that the
	 * agent sets the switch port's frame limit itself, on the MDIO bus it already drives. Until
	 * issue 706 the limit was raised only by writing the switch's registers from the host's boot
	 * hook (switch-jumbo.sh), over the same bus while the agent followed the links on it; their
	 * commands interleaved, the agent took an answer of ours for a port's status, reported Port3
	 * and F1 down and, following links by interrupt here, never looked again - and no connection
	 * through Port3 went into hardware that boot. Reconciled here like the catch-all: the
	 * interface's MTU read every sweep, the agent told when it differs from what it last took.
	 */
	if (p->up && sc->mtu_follow) {
		int want = npugiu_mtu_wanted(n);

		if (want > 0 && want != p->mtu && p->mtu_fail < 3) {
			if (npunwa_command(sc, NWA_OP_SET, NWA_SUB_MTU, npuep_front_ports[n].tag,
			    (uint32_t)want, NULL, 0) == 0) {
				p->mtu = want;
				p->mtu_fail = 0;
				sc->mtu_sets++;
				device_printf(sc->fac.dev, "nwa: %s frame size given to the agent: MTU %d\n",
				    npuep_front_ports[n].label, want);
			} else if (++p->mtu_fail >= 3)
				device_printf(sc->fac.dev, "nwa: %s refused MTU %d three times - not asking "
				    "again\n", npuep_front_ports[n].label, want);
		}
	}

	/*
	 * THE MEDIUM of a switch socket, as its interface asked for it (npugiu_media_change), set the
	 * way the MTU is: compared with what the agent last took, and asked again at the port's next
	 * turn if refused, three times. The agent takes the port down and up for it, which closes the
	 * port's "this is my address" entry: so the link is read again as never read, and the address
	 * is named again when the carrier comes up (above).
	 */
	if (p->up && p->media_set_fail < 3) {
		int want = npugiu_media_wanted(n);

		if (want != 0 && want != p->media_set) {
			if (npunwa_media_apply(sc, n, want) == 0) {
				p->media_set = want;
				p->media_set_fail = 0;
				p->link = -1;	/* read again; its address is named again at carrier up */
				device_printf(sc->fac.dev, "nwa: %s medium set: %s%s\n",
				    npuep_front_ports[n].label,
				    IFM_SUBTYPE(want) == IFM_AUTO ? "autoselect" :
				    IFM_SUBTYPE(want) == IFM_1000_T ? "1000baseT" :
				    IFM_SUBTYPE(want) == IFM_100_TX ? "100baseTX" : "10baseT",
				    IFM_SUBTYPE(want) == IFM_AUTO || IFM_SUBTYPE(want) == IFM_1000_T ? "" :
				    ((want & IFM_FDX) != 0 ? " full duplex" : " half duplex"));
			} else if (++p->media_set_fail >= 3)
				device_printf(sc->fac.dev, "nwa: %s refused its medium three times - not "
				    "asking again\n", npuep_front_ports[n].label);
		}
	}
	return (NPUNWA_LINK_TICK);
}

/*
 * A request written by hand, for finding out what this mailbox can be asked.
 *
 * The vendor's host polls the network agent with a request our four-field view has no names for:
 * operation 0x45, sub-operation 0x10, and words in body positions this driver never writes. The
 * reply is large and full of numbers that climb, which is what per-port packet counters look
 * like. There is no way to confirm that except to send the same request and read the answer, and
 * no way to send it except to be able to write an arbitrary body.
 *
 *	sysctl dev.npuep.0.nwa.probe="45 10 0 0 0 1 0 2"
 *	sysctl -n dev.npuep.0.nwa.probe
 *
 * Reading operations only. This refuses SET, because a probe that can reconfigure ports by
 * mistyping one word is not a probe, it is a hazard - the fourteen front ports are downstream of
 * it. Widening that is a deliberate act for another day.
 */
static int
npunwa_sysctl_probe(SYSCTL_HANDLER_ARGS)
{
	struct npunwa_softc *sc = arg1;
	uint32_t rq[NWA_RAW_MAX_REQ_WORDS];
	char in[160], *p, *end;
	char *out;
	int err, i, n = 0, words, shown;

	/*
	 * Out of line, not on the stack. A thousand words of hex is ten kilobytes and a kernel
	 * stack is sixteen; putting this in an automatic would work right up until it did not.
	 */
#define	NPUNWA_PROBE_OUT	(NWA_RAW_MAX_REPLY_WORDS * 10 + 128)

	/* A read reports the last exchange. */
	if (req->newptr == NULL)
		goto report;

	in[0] = '\0';
	err = sysctl_handle_string(oidp, in, sizeof(in), req);
	if (err != 0)
		return (err);

	memset(rq, 0, sizeof(rq));
	for (p = in; *p != '\0' && n < NWA_RAW_MAX_REQ_WORDS; ) {
		while (*p == ' ' || *p == '\t' || *p == ',')
			p++;
		if (*p == '\0')
			break;
		rq[n++] = (uint32_t)strtoul(p, &end, 16);
		if (end == p)
			return (EINVAL);
		p = end;
	}
	if (n == 0)
		return (EINVAL);

	if (rq[NWA_RQ_OP / 4] == NWA_OP_SET) {
		device_printf(sc->fac.dev,
		    "nwa: the probe will not issue SET - it is for reading\n");
		return (EPERM);
	}

	mtx_lock(&sc->mtx);
	if (!sc->ready || sc->body == 0) {
		mtx_unlock(&sc->mtx);
		return (ENXIO);
	}
	/* A transaction of the link poll is not cut into, nor this one by the link poll's. */
	err = npunwa_window_take(sc);
	if (err != 0) {
		mtx_unlock(&sc->mtx);
		return (err);
	}
	memcpy(sc->probe_req, rq, sizeof(rq));
	sc->probe_nreq = n;
	sc->probe_len = 0;
	memset(sc->probe_reply, 0, sizeof(sc->probe_reply));
	memset(&sc->probe_info, 0, sizeof(sc->probe_info));
	sc->probe_err = npunwa_xfer(sc, rq, n, sc->probe_reply, NWA_RAW_MAX_REPLY_WORDS,
	    &sc->probe_info);
	sc->probe_len = (int)sc->probe_info.replylen;
	npunwa_window_give(sc);
	mtx_unlock(&sc->mtx);

	return (0);

report:
	if (sc->probe_nreq == 0)
		return (sysctl_handle_string(oidp, "", 1, req));

	out = malloc(NPUNWA_PROBE_OUT, M_DEVBUF, M_WAITOK);

	n = 0;
	out[0] = '\0';
	NPU_APPEND(out, NPUNWA_PROBE_OUT, n, "sent");
	for (i = 0; i < sc->probe_nreq; i++)
		NPU_APPEND(out, NPUNWA_PROBE_OUT, n, " %x", sc->probe_req[i]);
	NPU_APPEND(out, NPUNWA_PROBE_OUT, n, "\n");

	if (sc->probe_err != 0) {
		NPU_APPEND(out, NPUNWA_PROBE_OUT, n,
		    "refused (%d) - looked at window +0x%x, found marker %08x status %08x, "
		    "the agent reported %u bytes", sc->probe_err, sc->probe_info.rb,
		    sc->probe_info.marker, sc->probe_info.status, sc->probe_info.replylen);
	} else {
		/*
		 * The far side reports a reply length; trust it for how much to show, but never past
		 * what was actually read into the buffer.
		 */
		words = sc->probe_len / 4;
		if (words > NWA_RAW_MAX_REPLY_WORDS)
			words = NWA_RAW_MAX_REPLY_WORDS;
		shown = words;

		NPU_APPEND(out, NPUNWA_PROBE_OUT, n,
		    "reply %d bytes at window +0x%x (marker %08x status %08x), %d of %d words:",
		    sc->probe_len, sc->probe_info.rb, sc->probe_info.marker, sc->probe_info.status,
		    shown, sc->probe_len / 4);
		for (i = 0; i < shown && n < NPUNWA_PROBE_OUT - 16; i++)
			NPU_APPEND(out, NPUNWA_PROBE_OUT, n, "%s%08x", (i % 8) == 0 ? "\n  " : " ",
			    sc->probe_reply[i]);
	}

	err = sysctl_handle_string(oidp, out, NPUNWA_PROBE_OUT, req);
	free(out, M_DEVBUF);
	return (err);
#undef NPUNWA_PROBE_OUT
}

/*
 * Read the window itself, in words, from wherever you say.
 *
 * The probe above reads the reply where the protocol says the reply is - at the body plus the
 * unrounded request length - and reports what the far side put in the length register. When those
 * two disagree with each other, or with what a request of a different length returned a minute
 * earlier, the only way forward is to stop reasoning about where the answer should be and go and
 * look at the window.
 *
 *	sysctl dev.npuep.0.nwa.dump="34 40"    forty words from window offset 0x34
 *
 * Both numbers are hex. Reading is harmless: this is the coprocessor's published window and the
 * host reads most of it on every transaction anyway.
 */
static int
npunwa_sysctl_dump(SYSCTL_HANDLER_ARGS)
{
	struct npunwa_softc *sc = arg1;
	char in[64], *p, *end, *out;
	uint32_t v[NWA_RAW_MAX_REPLY_WORDS];
	u_long off, words;
	int err, i, n = 0;

	if (req->newptr != NULL) {
		in[0] = '\0';
		err = sysctl_handle_string(oidp, in, sizeof(in), req);
		if (err != 0)
			return (err);

		p = in;
		off = strtoul(p, &end, 16);
		if (end == p)
			return (EINVAL);
		p = end;
		while (*p == ' ' || *p == '\t' || *p == ',')
			p++;
		words = strtoul(p, &end, 16);
		if (end == p || words == 0)
			words = 16;
		if (words > NWA_RAW_MAX_REPLY_WORDS)
			words = NWA_RAW_MAX_REPLY_WORDS;
		if ((off & 3) != 0 || off + words * 4 > (u_long)sc->fac.size)
			return (EINVAL);

		mtx_lock(&sc->mtx);
		sc->dump_off = (uint32_t)off;
		sc->dump_words = (int)words;
		mtx_unlock(&sc->mtx);
		return (0);
	}

	if (sc->dump_words == 0)
		return (sysctl_handle_string(oidp, "", 1, req));

	mtx_lock(&sc->mtx);
	for (i = 0; i < sc->dump_words; i++)
		v[i] = nwa_rd(sc, sc->dump_off + i * 4);
	words = sc->dump_words;
	off = sc->dump_off;
	mtx_unlock(&sc->mtx);

#define	NPUNWA_DUMP_OUT	(NWA_RAW_MAX_REPLY_WORDS * 10 + 128)
	out = malloc(NPUNWA_DUMP_OUT, M_DEVBUF, M_WAITOK);
	n = snprintf(out, NPUNWA_DUMP_OUT, "window +0x%lx, %lu words:", off, words);
	for (i = 0; i < (int)words && n < NPUNWA_DUMP_OUT - 16; i++)
		NPU_APPEND(out, NPUNWA_DUMP_OUT, n, "%s%08x", (i % 8) == 0 ? "\n  " : " ", v[i]);

	err = sysctl_handle_string(oidp, out, NPUNWA_DUMP_OUT, req);
	free(out, M_DEVBUF);
	return (err);
#undef NPUNWA_DUMP_OUT
}

static int
npunwa_sysctl_mtu(SYSCTL_HANDLER_ARGS)
{
	struct npunwa_softc *sc = arg1;
	char buf[NPUEP_NFRONT * 24];
	int n, len = 0;

	buf[0] = '\0';
	for (n = 0; n < npuep_nfront && len < (int)sizeof(buf); n++)
		NPU_APPEND(buf, sizeof(buf), len, "%s%s:%d", n ? " " : "",
		    npuep_front_ports[n].label, sc->port[n].mtu);
	return (sysctl_handle_string(oidp, buf, 0, req));
}

/*
 * nwa.mac_heal_test: a front port's label written - Port3, PortF2 - has the switch told an address
 * not its own at that port's next turn of the link poll, for the heal to find and put right (the
 * heal's test, in npunwa_link_step). Read back: the label waiting for its turn, or nothing.
 */
static int
npunwa_sysctl_heal_test(SYSCTL_HANDLER_ARGS)
{
	struct npunwa_softc *sc = arg1;
	char label[16];
	int err, n, t;

	mtx_lock(&sc->mtx);
	t = sc->heal_test;
	mtx_unlock(&sc->mtx);
	strlcpy(label, t >= 0 && t < npuep_nfront ? npuep_front_ports[t].label : "", sizeof(label));
	err = sysctl_handle_string(oidp, label, sizeof(label), req);
	if (err != 0 || req->newptr == NULL)
		return (err);
	for (n = 0; n < npuep_nfront; n++)
		if (strcmp(label, npuep_front_ports[n].label) == 0)
			break;
	if (n >= npuep_nfront)
		return (EINVAL);
	mtx_lock(&sc->mtx);
	sc->heal_test = n;
	mtx_unlock(&sc->mtx);
	return (0);
}

static void
npunwa_add_sysctls(struct npunwa_softc *sc)
{
	struct sysctl_ctx_list *ctx = npuep_sysctl_ctx(sc->fac.dev);	/* freed first in detach (#988) */
	struct sysctl_oid *tree = device_get_sysctl_tree(sc->fac.dev);
	struct sysctl_oid_list *child = SYSCTL_CHILDREN(tree);
	struct sysctl_oid *node;

	node = SYSCTL_ADD_NODE(ctx, child, OID_AUTO, "nwa", CTLFLAG_RD | CTLFLAG_MPSAFE, NULL,
	    "the network agent, which owns the front ports");
	if (node == NULL)
		return;
	child = SYSCTL_CHILDREN(node);

	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "commands", CTLFLAG_RD, &sc->commands, 0,
	    "mailbox transactions completed");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "failures", CTLFLAG_RD, &sc->failures, 0,
	    "transactions the agent refused or answered malformed");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "timeouts", CTLFLAG_RD, &sc->timeouts, 0,
	    "transactions the agent never answered");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "ready", CTLFLAG_RD, &sc->ready, 0,
	    "1 once the agent has brought a front port up. 0 while its window is found and no port is up "
	    "yet: for some seconds at a start, and for as long as the agent answers nothing (nwa.silent)");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "silent", CTLFLAG_RD, &sc->silent, 0,
	    "1 while the agent answers nothing: a request stayed without an answer for 30 seconds, and none "
	    "has been answered since. The ports are asked again until it answers");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "silences", CTLFLAG_RD, &sc->silences, 0,
	    "times the agent fell silent since the driver was loaded");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "probe",
	    CTLTYPE_STRING | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npunwa_sysctl_probe, "A",
	    "write a request as hex words, read back what the agent answered");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "mtu_follow", CTLFLAG_RW, &sc->mtu_follow, 0,
	    "1 (the default): each front port's MTU is given to the network agent, which sets the "
	    "switch port's frame limit from it (issue 706). 0: not given");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "mtu_sets", CTLFLAG_RD, &sc->mtu_sets, 0,
	    "MTUs the agent accepted");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "macs_from_agent", CTLFLAG_RD, &sc->macs_taken, 0,
	    "front ports that took their own address from the agent - the appliance's range, as "
	    "the vendor's software gives them (issue 730); -1 until the agent has been asked, 0 with the loader "
	    "tunable hw.npuep.mac_from_agent at 0. The boot hook waits for it");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "mac_retells", CTLFLAG_RD, &sc->mac_retells, 0,
	    "times a port's interface took another address after it came up and the switch was "
	    "told it - OPNsense's MAC address field, or the interface put back on its hardware "
	    "address");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "mac_carrier_retells", CTLFLAG_RD,
	    &sc->mac_carrier_retells, 0,
	    "times a port's carrier came up and the switch was told its address again, unchanged: "
	    "a port the agent takes down and up can come back with its own-address entry closed "
	    "(#1165). Not an address change - mac_retells counts those");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "mac_heal", CTLFLAG_RWTUN, &sc->mac_heal, 0,
	    "1 (the default): a port that receives broadcast and nothing addressed to it for "
	    "mac_heal_quiet seconds while it sends has its address named to the switch again, up "
	    "to three times while its carrier stays up (issue 1238). 0: never");
	SYSCTL_ADD_INT(ctx, child, OID_AUTO, "mac_heal_quiet", CTLFLAG_RWTUN, &sc->mac_heal_quiet, 0,
	    "seconds with nothing addressed to a port before mac_heal names its address again "
	    "(60 by default, 10 at the least)");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "mac_heals", CTLFLAG_RD, &sc->mac_heals, 0,
	    "times mac_heal named a port's address to the switch again");
	SYSCTL_ADD_U64(ctx, child, OID_AUTO, "mac_heals_cured", CTLFLAG_RD, &sc->mac_heals_cured, 0,
	    "of those, the ones after which frames addressed to the port arrived within "
	    "mac_heal_quiet seconds");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "mac_heal_test",
	    CTLTYPE_STRING | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npunwa_sysctl_heal_test, "A",
	    "a test: write a front port's label and the switch is told an address not its own for "
	    "it, for mac_heal to find and put right; the port receives no unicast until then");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "mtu",
	    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_MPSAFE, sc, 0, npunwa_sysctl_mtu, "A",
	    "each front port's MTU as the agent last accepted it, 0 for none yet");
	SYSCTL_ADD_PROC(ctx, child, OID_AUTO, "dump",
	    CTLTYPE_STRING | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, npunwa_sysctl_dump, "A",
	    "write \"offset words\" in hex, read back that part of the window");
}

/*
 * Whether to look for the agent again after sc->tries looks (#1432): within NPUNWA_READY_TRIES always,
 * past them up to ready_tries while the coprocessor shows it is still coming up.
 */
static int
npunwa_wait_more(struct npunwa_softc *sc)
{
	char why[96];

	if (sc->tries < NPUNWA_READY_TRIES)
		return (1);
	if (sc->tries >= sc->ready_tries)
		return (0);
	if (npuep_coming_up(sc->fac.dev, why, sizeof(why)) != 1) {
		device_printf(sc->fac.dev, "nwa: the coprocessor is not coming up: %s\n", why);
		return (0);
	}
	if (!sc->said_more) {
		device_printf(sc->fac.dev, "nwa: no network agent in %d seconds, but the coprocessor is "
		    "still coming up (%s) - looking for it up to %d seconds in all "
		    "(hw.npuep.boot_wait)\n", sc->tries / 2, why, sc->ready_tries / 2);
		sc->said_more = 1;
	}
	return (1);
}

/*
 * Poll for the far side's window, and read what it says of itself, once.
 *
 * Everything here reads a value the coprocessor published, so it all belongs on this side of the
 * wait rather than at attach: the cookie, the version gate, and the maximum request length.
 */
static int
npunwa_window_step(struct npunwa_softc *sc)
{
	uint32_t cookie, body, maxreq;

	mtx_assert(&sc->mtx, MA_OWNED);

	cookie = nwa_rd(sc, NWA_COOKIE);
	if (cookie != NWA_COOKIE_VALUE) {
		if (sc->gave_up != 0)
			return (NPUNWA_NONE_RETRY);
		++sc->tries;
		if (!npunwa_wait_more(sc)) {
			device_printf(sc->fac.dev,
			    "nwa: the network agent never appeared - cookie still 0x%08x after "
			    "%d seconds. The front ports stay down.\n",
			    cookie, sc->tries / 2);
			/*
			 * Until it comes: looked for on, and the ports brought up then (#1503), with the
			 * addresses made at attach, which OPNsense has gone on with.
			 */
			sc->gave_up = time_uptime;
			sc->macs_taken = 0;
			return (NPUNWA_NONE_RETRY);
		}
		if (sc->tries == 1)
			device_printf(sc->fac.dev,
			    "nwa: waiting for the network agent to publish its window\n");
		return (NPUNWA_READY_RETRY);
	}

	/*
	 * The version gate. This field is also the body offset, so a value other than the one we
	 * understand is both "a different protocol" and "the body is somewhere else" - there is
	 * nothing sensible to do with it but refuse.
	 */
	body = nwa_rd(sc, NWA_BODY_OFF);
	if (body != NWA_BODY_EXPECTED) {
		device_printf(sc->fac.dev,
		    "nwa: mailbox body offset 0x%x, this driver speaks 0x%x - refusing\n",
		    body, NWA_BODY_EXPECTED);
		return (0);
	}

	maxreq = nwa_rd(sc, NWA_MAX_REQ);
	if (maxreq < NWA_REQ_SIZE || maxreq > sc->fac.size) {
		device_printf(sc->fac.dev,
		    "nwa: maximum request %u does not fit a %ju byte window - refusing\n",
		    maxreq, (uintmax_t)sc->fac.size);
		return (0);
	}
	sc->body = body;
	sc->max_req = maxreq;

	if (sc->gave_up == 0)
		device_printf(sc->fac.dev,
		    "nwa: mailbox ready after %d ms, body at +0x%x, requests up to %u bytes\n",
		    sc->tries * (1000 / 2), sc->body, sc->max_req);
	else
		device_printf(sc->fac.dev,
		    "nwa: mailbox ready after all, %jd s after the wait for it ended, body at +0x%x, requests "
		    "up to %u bytes\n", (intmax_t)(time_uptime - sc->gave_up), sc->body, sc->max_req);

	/*
	 * Without the lock: a node takes memory and the tree's own lock, and may sleep for either. A thread that
	 * then waits for a mutex whose owner sleeps takes the machine down.
	 */
	mtx_unlock(&sc->mtx);
	npunwa_add_sysctls(sc);
	mtx_lock(&sc->mtx);
	return (0);
}

/*
 * The window, then the ports. Over once a port is up, and from there the same task is the link poll. Where
 * none is, the ports are asked again: at once with a silent agent, which holds each request thirty
 * seconds, and after NPUNWA_NONE_RETRY with one that refused them all (#1503).
 */
static int
npunwa_ready_step(struct npunwa_softc *sc)
{
	int delay, n;

	mtx_assert(&sc->mtx, MA_OWNED);

	if (sc->body == 0) {
		delay = npunwa_window_step(sc);
		if (sc->body == 0)
			return (delay);
		if (sc->stop || !sc->running)	/* decided while the sysctls were made */
			return (0);
	}

	/*
	 * The ports' own addresses first, so that the agent is told them and nothing is told the
	 * placeholder twice. The lock is dropped while the interfaces take them; detach may have
	 * decided to stop meanwhile, and then nothing is brought up.
	 */
	if (sc->macs_taken < 0) {
		if (npunwa_read_macs(sc) > 0) {
			mtx_unlock(&sc->mtx);
			npunwa_take_macs(sc);
			mtx_lock(&sc->mtx);
			if (sc->stop || !sc->running)
				return (0);
		} else {
			sc->macs_taken = 0;
			if (sc->mac_from_agent)
				device_printf(sc->fac.dev, "nwa: the agent gave no port an address of its "
				    "own - the ports keep the ones made at attach\n");
		}
	}

	if (npunwa_bring_up(sc) == 0) {
		if (sc->silent || sc->port[0].up_fail == 0)
			return (NPUNWA_READY_RETRY);
		if (!sc->said_none) {
			device_printf(sc->fac.dev, "nwa: 0 of %d ports up: the network agent refused each - "
			    "asked again every %d s\n", npuep_nfront, NPUNWA_NONE_RETRY / hz);
			sc->said_none = 1;
		}
		return (NPUNWA_NONE_RETRY);
	}

	/*
	 * From here the same task is the link poll. What a port refused while none was up was the agent
	 * refusing them all: one that still does beside others is asked its NPUNWA_UP_TRIES times.
	 */
	for (n = 0; n < npuep_nfront; n++)
		if (!sc->port[n].up && sc->port[n].up_fail > 1)
			sc->port[n].up_fail = 1;
	sc->ready = 1;
	sc->sweep = 0;
	return (NPUNWA_LINK_TICK);
}

/*
 * The one place either step runs from. An ioctl and a probe reach the mailbox too, each at its turn.
 */
static void
npunwa_task(void *arg, int pending)
{
	struct npunwa_softc *sc = arg;
	int delay, stop, moved;

	mtx_lock(&sc->mtx);
	if (sc->stop || !sc->running) {
		mtx_unlock(&sc->mtx);
		return;
	}
	delay = sc->ready ? npunwa_link_step(sc) : npunwa_ready_step(sc);
	if (delay <= 0)
		sc->stop = 1;			/* nothing reschedules; say so once, here */
	stop = sc->stop;
	moved = sc->macs_moved;
	sc->macs_moved = 0;
	mtx_unlock(&sc->mtx);

	/* A port told another address: its interface entry next, under the rpc side's own lock. */
	if (moved)
		npurpc_front_macs_changed();

	/*
	 * Read under the lock, acted on outside it. Requeueing while holding the mutex would be
	 * harmless; requeueing after detach has decided to stop would not, so the decision has to
	 * be the one detach published, not one re-read afterwards.
	 */
	if (!stop && delay > 0)
		taskqueue_enqueue_timeout(sc->tq, &sc->task, delay);
}

int
npunwa_attach(struct npuep_facility *fac)
{
	struct npunwa_softc *sc;

	if (npunwa_sc != NULL)
		return (EBUSY);
	if (fac->size < 0x100) {
		device_printf(fac->dev, "nwa: window is only %ju bytes\n", (uintmax_t)fac->size);
		return (ENXIO);
	}

	sc = malloc(sizeof(*sc), M_DEVBUF, M_WAITOK | M_ZERO);
	sc->fac = *fac;
	sc->mtu_follow = 1;
	/*
	 * The ports' own addresses from the agent unless the loader says otherwise: 0 keeps the
	 * ones made at attach, for whoever has the old addresses written down somewhere.
	 */
	sc->mac_from_agent = 1;
	TUNABLE_INT_FETCH("hw.npuep.mac_from_agent", &sc->mac_from_agent);
	sc->macs_taken = -1;
	sc->mac_heal = 1;
	sc->mac_heal_quiet = NPUNWA_HEAL_QUIET;
	sc->heal_test = -1;
	sc->ready_tries = imax(NPUNWA_READY_TRIES, npuep_boot_left(fac->dev) * 2);	/* #1432 */
	mtx_init(&sc->mtx, "npunwa", NULL, MTX_DEF);
	sc->tq = taskqueue_create("npunwa", M_WAITOK, taskqueue_thread_enqueue, &sc->tq);
	TIMEOUT_TASK_INIT(sc->tq, &sc->task, 0, npunwa_task, sc);
	taskqueue_start_threads(&sc->tq, 1, PI_NET, "npunwa");

	npunwa_sc = sc;

	mtx_lock(&sc->mtx);
	sc->running = 1;
	mtx_unlock(&sc->mtx);
	taskqueue_enqueue_timeout(sc->tq, &sc->task, NPUNWA_READY_RETRY);

	/*
	 * Nothing here can fail any more. Everything that could - the cookie, the version, the
	 * maximum request length - reads a value the far side has not published yet, so all of it
	 * lives behind the callout and reports itself there.
	 */
	return (0);
}

/*
 * The task stopped, and nothing else: npuep_detach's first step, before the driver's sysctls are freed. When
 * the agent's window is found the task adds this module's own to them, and one added to a context already
 * freed would stay in the tree after the module's code has gone. The ports are npunwa_detach's.
 */
void
npunwa_quiet(void)
{
	struct npunwa_softc *sc = npunwa_sc;

	if (sc == NULL || sc->tq == NULL)
		return;

	mtx_lock(&sc->mtx);
	sc->stop = 1;
	wakeup(&sc->busy);		/* whatever is mid-wait gives up now */
	mtx_unlock(&sc->mtx);

	/*
	 * Stop the task before touching the window ourselves, and keep cancelling until there is
	 * nothing left to cancel. One drain is not enough on its own: an instance that started
	 * before the flag was published can requeue after the drain returns, and then
	 * taskqueue_free waits for a thread that keeps being handed work. That is a hung unload,
	 * and it is uninterruptible.
	 */
	while (taskqueue_cancel_timeout(sc->tq, &sc->task, NULL) != 0)
		taskqueue_drain_timeout(sc->tq, &sc->task);
	taskqueue_drain_timeout(sc->tq, &sc->task);
	taskqueue_free(sc->tq);
	sc->tq = NULL;
}

void
npunwa_detach(void)
{
	struct npunwa_softc *sc = npunwa_sc;
	int n;

	if (sc == NULL)
		return;
	npunwa_quiet();

	/*
	 * Put the ports back down on the way out. Leaving them up would leave a firewall's
	 * interfaces live with nothing behind them, which is worse than dark.
	 *
	 * Only an ioctl can still have a transaction in the window, and this context is allowed to sleep. A
	 * silent agent is not asked: fourteen ports would be seven minutes of an unload.
	 */
	mtx_lock(&sc->mtx);
	if (sc->body != 0 && nwa_rd(sc, NWA_COOKIE) == NWA_COOKIE_VALUE) {
		for (n = 0; n < npuep_nfront && !sc->silent; n++)
			if (sc->port[n].up)
				(void)npunwa_port_set_state(sc, n, 0);
	}
	sc->running = 0;
	mtx_unlock(&sc->mtx);

	device_printf(sc->fac.dev, "nwa: %ju commands, %ju refused, %ju timed out\n",
	    (uintmax_t)sc->commands, (uintmax_t)sc->failures, (uintmax_t)sc->timeouts);

	/* Not to be found any more, and whoever had found it is out: running 0 lets go of a wait within 10 ms. */
	sx_xlock(&npunwa_sc_lk);
	npunwa_sc = NULL;
	sx_xunlock(&npunwa_sc_lk);

	mtx_destroy(&sc->mtx);
	free(sc, M_DEVBUF);
}
