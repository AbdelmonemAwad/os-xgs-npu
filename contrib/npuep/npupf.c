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
 * The ARMADA driver's copy of the OCTEON TX driver's pf side, renamed and otherwise the same
 * file: nothing in it is about either coprocessor. It asks pf, through the symbols below, what
 * it holds for a tuple, whether that is settled, and restamps or marks it.
 *
 * Ask pf whether it is tracking a connection.
 *
 * This is the one thing the driver needs from the firewall and does not already have. The
 * coprocessor punts a frame, usfp_kn_md carries that frame's microflow slot and revision - so the
 * slot arrives for free - and the only missing fact is whether pf has decided to let the
 * connection through. Everything needed to program the flow is then in hand.
 *
 * WHY THIS IS NOT A HOOK. pf calls a function pointer on every state insert and delete, at
 * pf.c:1876 and pf.c:2893, which looks exactly right and is not available: those pointers belong
 * to pfsync, which claims them without checking and sets every one of them to NULL on unload, so a
 * module that takes them breaks high availability silently and a module that chains is undone the
 * moment pfsync goes. And pfsync is loaded on a stock OPNsense with no HA configured at all. See
 * docs/octep/pf-state-to-flow.md (the OCTEON TX page; the question is the same here), which worked through three bad answers before noticing the question
 * was the wrong shape: the driver does not need to be told, it needs to ask.
 *
 * WHY THE SYMBOLS ARE LOOKED UP AND NOT LINKED. Two ways were tried and the first one failed on
 * hardware.
 *
 * MODULE_DEPEND(npuep, pf, ...) would link them, and it would make this driver refuse to load
 * without the firewall - taking twelve network interfaces with pf on a box that then has no WAN
 * and no route to it.
 *
 * So the symbols were declared __weak_symbol instead, on the strength of
 * kern/link_elf_obj.c:1792, where an unresolved weak symbol resolves to zero and the load
 * succeeds. The module loaded. The symbols were zero - with pf.ko loaded and its three state
 * lookups exported as global text. The reason is in kern_linker.c:922,
 * `if (deps) { for (i = 0; i < file->ndeps; i++) ... }`: a module's undefined symbols are resolved
 * against the kernel and against that module's own DECLARED dependencies, and nothing else. No
 * MODULE_DEPEND means pf is not in npuep's dependency list means the symbol is never looked for
 * there. A weak reference without a dependency can only ever be zero.
 *
 * What is left is to ask the linker directly: walk every loaded file and look the name up in each.
 * No dependency is declared, pf can come and go, and a kernel without it simply has no offload.
 * linker_file_foreach() takes kld_sx exclusively, so this is done once from a sleepable context and
 * cached - never from the receive path.
 */

#include <sys/param.h>
#include <sys/systm.h>
#include <sys/endian.h>
#include <sys/hash.h>
#include <sys/kernel.h>
#include <sys/socket.h>
#include <sys/linker.h>
/* npuep.h describes DMA rings, so it needs the bus types even where this file does not. */
#include <sys/bus.h>
#include <sys/lock.h>
#include <sys/mutex.h>
#include <machine/bus.h>

#include <net/if.h>
#include <net/if_var.h>
#include <netinet/in.h>
#include <netinet/ip.h>
#include <netinet/tcp_fsm.h>

#include <net/pfvar.h>

#include "npuep.h"
#include "npuflow.h"

/* How long a UDP state may read MULTIPLE:SINGLE before it is taken as it is (milliseconds). */
#define	NPUEP_PF_UDP_ONEWAY_MS	3000

/*
 * pf's key rows, by address.
 *
 * pf finds a connection's states through a hash of its key: V_pf_keyhash, one row for each value
 * of pf_hashkey (sys/netpfil/pf/pf.c:719, FreeBSD releng/15.1, as every pf.c line here), which is
 * murmur3_32_hash32 of the key under V_pf_hashseed, masked by V_pf_hashmask (pf.c:522, 531, 554).
 * The three are pf's VNET variables, global, looked up by name as pfsync's pointer below is and
 * read at every call through curvnet's base, this vnet's own copy, which is what VNET() itself
 * gives. npuep_pf_get walks a row with them. It does not ask pf_find_state_all, which hands back a
 * state it has stopped guarding (npuep_pf_get says why).
 *
 * pf_hashkey is static, so its two lines are copied here. A pf that hashed otherwise would have
 * this find nothing - no offload, nothing touched - rather than find wrongly: every row read is
 * pf's own, under pf's own lock. All three are looked up together and used together.
 */
static caddr_t		 npuep_pf_keyhash_sym;
static caddr_t		 npuep_pf_hashmask_sym;
static caddr_t		 npuep_pf_hashseed_sym;
static int		 npuep_pf_tried;

/*
 * pfsync's update for a state, by pointer, for the states npuep_pf_touch restamps - octep_pf.c's
 * octep_pf_sync, and everything its comment says holds here: a connection in hardware passes pf no
 * packet, so pfsync never refreshed the peer's copy, whose expiry then removed the live state
 * (#1160); the pointer is pf's VNET variable, read at every call through curvnet's base, and
 * optional. npuep_pf_touch had no caller until 2026-11-15: this driver's keepalive asked whether a
 * state existed and gave pf its counts, and restamped nothing, so a UDP state of a connection in
 * hardware lapsed at its own timeout, with or without pfsync. It restamps now when the coprocessor
 * has counted traffic for the connection (npuflow_keepalive).
 */
typedef void npuep_pfsync_update_t(struct pf_kstate *);
static caddr_t		 npuep_pfsync_sym;

/*
 * pf's id for a tag name, the one a rule's "tag" is given when it is loaded (flow.tag). Optional, as
 * the pfsync pointer: without it (a pf that renamed it) no tag can be set.
 */
typedef uint16_t npuep_pf_tagname2tag_t(const char *);
static npuep_pf_tagname2tag_t *npuep_pf_tagname2tag;

struct npuep_pf_hunt {
	caddr_t	keyhash;
	caddr_t	hashmask;
	caddr_t	hashseed;
	caddr_t	sync;
	caddr_t	tagname2tag;
};

static int
npuep_pf_in_file(linker_file_t lf, void *arg)
{
	struct npuep_pf_hunt *h = arg;

	/*
	 * deps 0, deliberately. Each file is asked about itself; asking it about its dependencies
	 * too would walk the kernel from every module and find the same answer many times over.
	 * Returning 0 keeps the walk going: there is no reason to believe the first file that has
	 * one name has the others, so all are collected and checked together afterwards.
	 */
	if (h->keyhash == NULL)
		h->keyhash = linker_file_lookup_symbol(lf, "vnet_entry_pf_keyhash", 0);
	if (h->hashmask == NULL)
		h->hashmask = linker_file_lookup_symbol(lf, "vnet_entry_pf_hashmask", 0);
	if (h->hashseed == NULL)
		h->hashseed = linker_file_lookup_symbol(lf, "vnet_entry_pf_hashseed", 0);
	if (h->sync == NULL)
		h->sync = linker_file_lookup_symbol(lf, "vnet_entry_pfsync_update_state_ptr", 0);
	if (h->tagname2tag == NULL)
		h->tagname2tag = linker_file_lookup_symbol(lf, "pf_tagname2tag", 0);

	return (0);
}

/*
 * Resolve once. Safe to call repeatedly and from any sleepable context; not safe from the receive
 * path, because linker_file_foreach() takes kld_sx exclusively.
 *
 * A failed attempt is remembered as an attempt, not as an answer: pf may be loaded after this
 * driver, so npuep_pf_retry() exists to clear the flag rather than leaving a boot order to decide
 * whether the firewall is visible for the life of the module.
 */
bool
npuep_pf_present(void)
{
	struct npuep_pf_hunt h;

	if (atomic_load_acq_ptr((volatile uintptr_t *)&npuep_pf_keyhash_sym) != 0)
		return (true);
	if (npuep_pf_tried)
		return (false);

	h.keyhash = NULL;
	h.hashmask = NULL;
	h.hashseed = NULL;
	h.sync = NULL;
	h.tagname2tag = NULL;
	(void)linker_file_foreach(npuep_pf_in_file, &h);

	/* All three or none. Half of this facility is not worth having. */
	if (h.keyhash != NULL && h.hashmask != NULL && h.hashseed != NULL) {
		npuep_pf_hashmask_sym = h.hashmask;
		npuep_pf_hashseed_sym = h.hashseed;
		npuep_pfsync_sym = h.sync;
		npuep_pf_tagname2tag = (npuep_pf_tagname2tag_t *)h.tagname2tag;
		/*
		 * Last, and released: a caller that sees the rows has the mask and the seed. Two
		 * callers can resolve at once; they store the same addresses.
		 */
		atomic_store_rel_ptr((volatile uintptr_t *)&npuep_pf_keyhash_sym,
		    (uintptr_t)h.keyhash);
		return (true);
	}

	npuep_pf_tried = 1;
	return (false);
}

void
npuep_pf_retry(void)
{

	npuep_pf_tried = 0;
}

/*
 * A connection's state in pf, found as pf_find_state_all finds it, and asked about before the
 * key's row is let go.
 *
 * pf_find_state_all (pf.c:2000) locks the first state on the key's list and drops the key's row
 * (pf.c:2039-2040) without asking the state's timeout; pf_find_state_all_exists unlocks it after
 * that through the state itself (pf.c:2075, "racy" in pf's own comment above it). The list still
 * holds a state pf_remove_state is taking apart: that marks it PFTM_UNLINKED and unlocks its id
 * row (pf.c:2856, 2863), then pf_detach_state waits for the key's row (pf.c:1614), the row the
 * lookup holds. Once the lookup lets the row go, the remover takes the state off its keys and frees
 * it (pf_release_staten, pf.c:2870; uma_zfree, 2899) without its lock, which is the id row's
 * (pf.c:1454) and not in the state. Anything read from the state after that is freed memory, and
 * the release that wakes the remover can give it the processor first. pf_alloc_state zeroes what it
 * hands out again (pf.c:2877), and a state read in between has lock NULL. The XGS 136 panicked so
 * twice on 2026-12-07 under a connection soak, a write at 0x18 in __mtx_unlock_flags from
 * npuep_pf_state_read: once with pf_find_state_all's state taken as it came, and once with its
 * timeout asked the moment pf_find_state_all returned, 177 such states passed over by then.
 *
 * So the row is walked here as pf_find_state_all walks it, and each state is asked while the row
 * is held: no remover can free a state still on a list the row guards. Its timeout says whether pf
 * has begun to take it apart. One that has is passed over, and so is one pf marked for purge
 * (PFTM_PURGE: pf_state_key_attach leaves an old state so when a new connection takes its
 * numbers, pf.c:1516). The state taken is locked as pf locks it, with the key's row still held,
 * and asked again under its own row: every remover holds that row to mark it (pf.c:2824), so below
 * PFTM_MAX now it stays linked until the caller's PF_STATE_UNLOCK. One marked between the two
 * reads is unlocked while the key's row still keeps it, and the walk goes on. Each state passed
 * over is counted in npuep_pf_dying (flow.pf_dying) and in *dying where one is given.
 *
 * With lock 0 no state is locked, and the pointer returned says only whether a live one is there
 * (npuep_pf_state_exists): it is not to be read.
 */
u_long npuep_pf_dying;

static struct pf_kstate *
npuep_pf_walk(const struct pf_state_key_cmp *key, u_int dir, int lock, int *dying)
{
	struct pf_keyhash *rows, *kh;
	struct pf_state_key *sk;
	struct pf_kstate *s = NULL;
	uintptr_t sym;
	uint32_t h;
	int idx, passed = 0;

	/* npuep_pf_present stores it last: once it is seen, the mask and the seed are there */
	sym = atomic_load_acq_ptr((volatile uintptr_t *)&npuep_pf_keyhash_sym);
	if (sym == 0)
		return (NULL);
	rows = *(struct pf_keyhash **)(curvnet->vnet_data_base + sym);
	if (rows == NULL)
		return (NULL);
	/* pf_hashkey (pf.c:719) */
	h = murmur3_32_hash32((const uint32_t *)key,
	    sizeof(struct pf_state_key_cmp) / sizeof(uint32_t),
	    *(uint32_t *)(curvnet->vnet_data_base + (uintptr_t)npuep_pf_hashseed_sym));
	kh = &rows[h & *(u_long *)(curvnet->vnet_data_base + (uintptr_t)npuep_pf_hashmask_sym)];
	idx = (dir == PF_IN) ? PF_SK_WIRE : PF_SK_STACK;

	PF_HASHROW_LOCK(kh);
	LIST_FOREACH(sk, &kh->keys, entry)
		if (bcmp(sk, key, sizeof(struct pf_state_key_cmp)) == 0)
			break;
	if (sk != NULL) {
		TAILQ_FOREACH(s, &sk->states[idx], key_list[idx]) {
			if (s->timeout >= PFTM_MAX) {
				passed++;
				continue;
			}
			if (!lock)
				break;
			PF_STATE_LOCK(s);
			if (__predict_true(s->timeout < PFTM_MAX))
				break;
			PF_STATE_UNLOCK(s);
			passed++;
		}
	}
	PF_HASHROW_UNLOCK(kh);

	if (passed != 0) {
		atomic_add_long(&npuep_pf_dying, passed);
		if (dying != NULL)
			*dying += passed;
	}
	return (s);
}

/* Returned locked: the caller's to read and write until its PF_STATE_UNLOCK. */
static struct pf_kstate *
npuep_pf_get(const struct pf_state_key_cmp *key, u_int dir, int *dying)
{

	return (npuep_pf_walk(key, dir, 1, dying));
}

/*
 * Fill a comparison key.
 *
 * pf compares the key with bcmp over the whole struct pf_state_key_cmp, so every byte of it has to
 * be initialised - including pad, and including the unused twelve bytes of an IPv4 address inside
 * struct pf_addr. A key built field by field without the bzero matches nothing and looks exactly
 * like a connection pf is not tracking.
 */
static void
npuep_pf_key(struct pf_state_key_cmp *key, const struct npuep_pf_tuple *t, int comb)
{
	int s = (comb & 1) ? 1 : 0;
	int d = (comb & 1) ? 0 : 1;
	uint16_t sport = t->sport;
	uint16_t dport = t->dport;

	/*
	 * Bit 1 exchanges the two ports WITHOUT exchanging the addresses, which is only ever
	 * needed for ICMP. pf keys an echo off (virtual_id, virtual_type) and chooses which goes
	 * in nsport by the direction it decided, so the four arrangements of two addresses and two
	 * ports are four distinct keys and only one of them is the state. For TCP and UDP the port
	 * belongs to its address and bit 1 produces a key that cannot match anything, which is why
	 * it is only tried where it means something.
	 */
	if (comb & 2) {
		sport = t->dport;
		dport = t->sport;
	}

	bzero(key, sizeof(*key));
	key->af = t->af;
	key->proto = t->proto;
	if (t->af == AF_INET6) {
		memcpy(&key->addr[s].v6, t->sip6, sizeof(t->sip6));
		memcpy(&key->addr[d].v6, t->dip6, sizeof(t->dip6));
	} else {
		key->addr[s].v4.s_addr = t->sip;
		key->addr[d].v4.s_addr = t->dip;
	}
	key->port[s] = sport;
	key->port[d] = dport;
}

/*
 * How many of the four arrangements are worth trying for this protocol.
 */
static int
npuep_pf_combs(const struct npuep_pf_tuple *t)
{

	return (t->proto == IPPROTO_ICMP ? 4 : 2);
}

/*
 * Does pf have a state for this tuple, and in which index order?
 *
 * The order is asked rather than asserted. pf stores a key with pd->sidx and pd->didx, which
 * follow the direction the state was created in, so which of (src,dst) and (dst,src) matches a
 * frame arriving from the wire is a property of how the connection started - not something to
 * settle by reading pf_state_key_setup and hoping. Both orders are tried and the one that matched
 * is reported, so the convention is discovered on the appliance and written down with evidence.
 *
 * Returns 1 when a state exists. *order is 0 when the tuple matched as read off the wire and 1
 * when it matched reversed; it is untouched when nothing matched.
 */
int
npuep_pf_state_exists(const struct npuep_pf_tuple *t, int dir, int *order)
{
	struct pf_state_key_cmp key;
	int i;

	if (!npuep_pf_present())
		return (0);
	/*
	 * dir is which of pf's two lists to ask - PF_IN the wire keys, PF_OUT the stack keys - and
	 * the caller passes the one the state was found in. The hand instruments pass PF_IN as
	 * they always did; a state found through its stack key, which is how the translated
	 * state of an outbound connection is found, would be invisible to that list.
	 */
	if (dir != PF_IN && dir != PF_OUT)
		dir = PF_IN;

	for (i = 0; i < npuep_pf_combs(t); i++) {
		npuep_pf_key(&key, t, i);
		if (npuep_pf_walk(&key, (u_int)dir, 0, NULL) != NULL) {
			if (order != NULL)
				*order = i;
			return (1);
		}
	}

	return (0);
}

/*
 * Name the two ends of a state, then turn pf's two keys into struct usfp_nat_info.
 *
 * pf keeps a wire key and a stack key for every state, and which index of a key holds which end
 * depends on the direction the state was created in: pf_setup_pdesc sets sidx to 0 for PF_IN and
 * to 1 for PF_OUT, and pf_state_key_setup stores the packet's source at sidx. So a state created by
 * an inbound SYN has its opener at index 0, and one created by an outbound SYN has it at index 1,
 * and that is so in both of its keys: the second is a copy of the first with the translated end
 * written over. One case turns it round - an inbound state af-to made (NAT64), whose stack key is
 * of the other family and has the opener at index 1.
 *
 * A state translates where it was made. On the way in the opener's frame arrives with the wire
 * key's two ends and goes on with the stack key's: a port forward, or a one-to-one translation
 * entered from outside. On the way out it arrives with the stack key's and leaves with the wire
 * key's: a source translation. So the ends are named first - opener and responder, each as the
 * opener's frame arrives with it and as it leaves - and only then compared. The vendor's block is
 * in those terms: ipv4_orig_src and orig_dest are the two ends on arrival, ipv4_nat_src and nat_dest
 * the two on leaving, and do_snat and do_dnat say which of the two differs. An end that is not
 * translated has the same address in both forms, which is what the fast path expects there, not a
 * zero.
 *
 * The frame in hand decides nothing about the block. It decides one thing: whether the microflow
 * being programmed is the connection's original direction or its reply, which is whether the
 * frame's source is the opener in either of its forms.
 *
 * This replaces a derivation that compared the keys index by index and read the flag off the frame.
 * That was right for the one case it was measured on - an outbound, source-translated connection
 * seen from its reply - and wrong for the same connection seen from its own direction, which it
 * called do_dnat.
 */
static void
npuep_pf_orient(struct npuep_pf_state *out, const struct npuep_pf_tuple *t)
{
	const uint32_t *aa, *la;	/* the key the opener's frames arrive with, and the one they leave with */
	const uint16_t *ap, *lp;
	uint32_t (*aa6)[4], (*la6)[4];
	int oa, ol, ra, rl;		/* opener and responder: index in the one, in the other */

	if (out->direction == PF_IN) {
		aa = out->wire_addr;
		ap = out->wire_port;
		aa6 = out->wire_addr6;
		la = out->stack_addr;
		lp = out->stack_port;
		la6 = out->stack_addr6;
		oa = 0;
		ol = out->stack_af != out->af ? 1 : 0;
	} else {
		aa = out->stack_addr;
		ap = out->stack_port;
		aa6 = out->stack_addr6;
		la = out->wire_addr;
		lp = out->wire_port;
		la6 = out->wire_addr6;
		oa = 1;
		ol = 1;
	}
	ra = oa ^ 1;
	rl = ol ^ 1;

	out->orig_src = aa[oa];
	out->orig_sport = ap[oa];
	out->nat_src = la[ol];
	out->nat_sport = lp[ol];
	out->orig_dst = aa[ra];
	out->orig_dport = ap[ra];
	out->nat_dst = la[rl];
	out->nat_dport = lp[rl];

	out->nat_snat = (out->orig_src != out->nat_src || out->orig_sport != out->nat_sport);
	out->nat_dnat = (out->orig_dst != out->nat_dst || out->orig_dport != out->nat_dport);
	if (out->af == AF_INET6) {
		/* The ends in full, and a translation is any difference between the two forms. */
		memcpy(out->orig_src6, aa6[oa], 16);
		memcpy(out->orig_dst6, aa6[ra], 16);
		out->nat_snat = out->nat_snat || memcmp(aa6[oa], la6[ol], 16) != 0;
		out->nat_dnat = out->nat_dnat || memcmp(aa6[ra], la6[rl], 16) != 0;
	}
	out->nat_valid = (out->nat_snat || out->nat_dnat || out->stack_af != out->af);
	out->nat_both = (out->nat_snat && out->nat_dnat);

	if (out->af == AF_INET6)
		out->original = (memcmp(t->sip6, aa6[oa], 16) == 0 && t->sport == out->orig_sport) ||
		    (memcmp(t->sip6, la6[ol], 16) == 0 && t->sport == out->nat_sport);
	else
		out->original = ((t->sip == out->orig_src && t->sport == out->orig_sport) ||
		    (t->sip == out->nat_src && t->sport == out->nat_sport));
}

/*
 * Does pf change, in every packet of this state, something the fast path would forward unchanged?
 *
 * Two things, both in pf's own peers. A sequence number modulator: modulate state gives each side
 * one, and so does synproxy state, whose handshake pf answers itself with numbers of its own -
 * pf then adds seqdiff to every sequence number and takes it from every acknowledgement. And a
 * timestamp modulator: scrub with reassemble tcp gives each side a random pfss_ts_mod, added to
 * every timestamp value and taken from every echo. A frame the coprocessor forwards carries
 * neither change, and the two ends then see numbers that do not follow - so a state with either is
 * never offloaded. Read under the state's lock.
 */
static int
npuep_pf_rewrites(const struct pf_kstate *s)
{

	if (s->src.seqdiff != 0 || s->dst.seqdiff != 0)
		return (1);
	if ((s->src.scrub != NULL && (s->src.scrub->pfss_flags & PFSS_TIMESTAMP) != 0) ||
	    (s->dst.scrub != NULL && (s->dst.scrub->pfss_flags & PFSS_TIMESTAMP) != 0))
		return (1);
	return (0);
}

/*
 * Copy what a flow needs out of a state, under its lock, and release it.
 *
 * npuep_pf_get returns the state with PF_STATE_LOCK(s) HELD and its timeout below PFTM_MAX: linked,
 * and safe to read until the unlock below (npuep_pf_get says why). The keys are pointers into
 * memory the state owns, so they are read here and nowhere else. A linked state has both; they are
 * NULL only once pf_detach_state has begun, which a state below PFTM_MAX has not.
 */
static void
npuep_pf_copy(struct npuep_pf_state *out, struct pf_kstate *s)
{
	const struct pf_state_key *w = s->key[PF_SK_WIRE];
	const struct pf_state_key *k = s->key[PF_SK_STACK];

	out->direction = s->direction;
	out->timeout = s->timeout;
	out->state_flags = s->state_flags;
	out->tag = s->tag;
	out->src_state = s->src.state;
	out->dst_state = s->dst.state;
	out->seqlo[0] = s->src.seqlo;
	out->seqlo[1] = s->dst.seqlo;
	out->seqhi[0] = s->src.seqhi;
	out->seqhi[1] = s->dst.seqhi;
	out->max_win[0] = s->src.max_win;
	out->max_win[1] = s->dst.max_win;
	out->wscale[0] = s->src.wscale;
	out->wscale[1] = s->dst.wscale;
	out->rewrites = npuep_pf_rewrites(s);
	strlcpy(out->ifname, s->kif != NULL ? s->kif->pfik_name : "", sizeof(out->ifname));
	/* the gateway a rule names, if any (#1182): npuep_pf_state_read puts it where it applies */
	bzero(&out->rt_one, sizeof(out->rt_one));
	out->rt_one.kind = s->act.rt;
	if (s->act.rt != 0) {
		out->rt_one.af = (uint8_t)s->act.rt_af;
		if (s->act.rt_kif != NULL && s->act.rt_kif->pfik_ifp != NULL)
			out->rt_one.ifindex = (uint16_t)if_getindex((if_t)s->act.rt_kif->pfik_ifp);
		memcpy(out->rt_one.addr6, &s->act.rt_addr, sizeof(out->rt_one.addr6));
	}
	/* pf_test hands every packet of the state to divert(4) when its rule says so */
	out->divert = (s->rule != NULL && s->rule->divert.port != 0);
	bzero(out->wire_addr, sizeof(out->wire_addr));
	bzero(out->stack_addr, sizeof(out->stack_addr));
	bzero(out->wire_port, sizeof(out->wire_port));
	bzero(out->stack_port, sizeof(out->stack_port));
	bzero(out->wire_addr6, sizeof(out->wire_addr6));
	bzero(out->stack_addr6, sizeof(out->stack_addr6));
	out->af = (w != NULL) ? w->af : (k != NULL ? k->af : AF_INET);
	out->stack_af = (k != NULL) ? k->af : out->af;
	if (w != NULL) {
		if (out->af == AF_INET6) {
			memcpy(out->wire_addr6[0], &w->addr[0].v6, 16);
			memcpy(out->wire_addr6[1], &w->addr[1].v6, 16);
			out->wire_addr[0] = npuflow_fold6(out->wire_addr6[0]);
			out->wire_addr[1] = npuflow_fold6(out->wire_addr6[1]);
		} else {
			out->wire_addr[0] = w->addr[0].v4.s_addr;
			out->wire_addr[1] = w->addr[1].v4.s_addr;
		}
		out->wire_port[0] = w->port[0];
		out->wire_port[1] = w->port[1];
	}
	if (k != NULL) {
		if (out->stack_af == AF_INET6) {
			memcpy(out->stack_addr6[0], &k->addr[0].v6, 16);
			memcpy(out->stack_addr6[1], &k->addr[1].v6, 16);
			out->stack_addr[0] = npuflow_fold6(out->stack_addr6[0]);
			out->stack_addr[1] = npuflow_fold6(out->stack_addr6[1]);
		} else {
			out->stack_addr[0] = k->addr[0].v4.s_addr;
			out->stack_addr[1] = k->addr[1].v4.s_addr;
		}
		out->stack_port[0] = k->port[0];
		out->stack_port[1] = k->port[1];
	}
	PF_STATE_UNLOCK(s);
}

/*
 * Do two translated states of a connection say two different things of it? Then each translates one
 * of its ends, and neither names it as the frames of both its directions arrive.
 */
static int
npuep_pf_nat_differs(const struct npuep_pf_state *a, const struct npuep_pf_state *b)
{

	return (a->orig_src != b->orig_src || a->orig_sport != b->orig_sport ||
	    a->orig_dst != b->orig_dst || a->orig_dport != b->orig_dport ||
	    a->nat_src != b->nat_src || a->nat_sport != b->nat_sport ||
	    a->nat_dst != b->nat_dst || a->nat_dport != b->nat_dport);
}

/*
 * Put one state's gateway (#1182, struct npuep_pf_state's rt) where it applies, as the OCTEON TX
 * driver's octep_pf_rt_merge does: a route-to on the direction from the opener, a reply-to on the
 * replies - pf_route reroutes the packets that go the way their state was made for the one, the
 * other way for the other, and every state is made by the opener's first packet. What cannot be
 * followed is said in *keep, and keeps the connection with the host.
 */
static void
npuep_pf_rt_merge(struct npuep_pf_rt *rt, const char **keep, const struct npuep_pf_state *one)
{
	const struct npuep_pf_rt *r = &one->rt_one;
	int w, n, i, zero;

	if (r->kind == 0)
		return;
	if (r->kind == PF_DUPTO) {
		*keep = "a rule copies its packets to a gateway as well (dup-to), and the coprocessor "
		    "sends each frame once";
		return;
	}
	if (r->kind != PF_ROUTETO && r->kind != PF_REPLYTO) {
		*keep = "a rule names a gateway in a way this driver does not know";
		return;
	}
	w = (r->kind == PF_ROUTETO) ? 0 : 1;
	if (r->af != one->af) {
		*keep = "a rule sends it by a gateway of the other address family (af-to)";
		return;
	}
	n = (r->af == AF_INET6) ? 4 : 1;
	for (i = 0, zero = 1; i < n; i++)
		if (r->addr6[i] != 0)
			zero = 0;
	if (zero) {
		*keep = "a rule names an interface for it and no gateway address";
		return;
	}
	if (r->ifindex == 0) {
		*keep = "a rule names a gateway on an interface that is gone";
		return;
	}
	if (rt[w].kind == 0) {
		rt[w] = *r;
		return;
	}
	if (rt[w].ifindex != r->ifindex || memcmp(rt[w].addr6, r->addr6, n * sizeof(uint32_t)) != 0)
		*keep = "two of its states name two gateways for one direction";
}

/*
 * Read the state pf holds for this tuple, preferring the one that carries the translation.
 *
 * A frame punted from a LAN port on its way out is held by TWO states. The rule on its own
 * interface made one, found through pf's wire list with the frame's source first; its two keys
 * agree, because nothing is rewritten on the way in. The rule on the WAN made the other when the
 * connection was opened; it is found only through the STACK list, and only with the addresses
 * reversed, and it is the one whose keys differ. Stopping at the first match - the wire list, the
 * frame's own arrangement - programmed the outbound half of every translated connection without
 * its NAT block, so its frames left the WAN carrying a private source address and were lost. That
 * is the mechanism behind the throughput collapse of issue #268: every acknowledgement of a
 * connection whose both directions were accelerated went missing, and its server stopped within
 * one window. The reply direction, found through the WAN state's wire key, was right all along,
 * which is why the one forwarded frame that was read byte by byte was correct.
 *
 * So every arrangement is tried in both of pf's lists, a state with a translation wins, and an
 * untranslated one is used only when no other exists.
 */
int
npuep_pf_state_read(const struct npuep_pf_tuple *t, struct npuep_pf_state *out)
{
	struct npuep_pf_state plain, nat;
	struct npuep_pf_rt rt[2];
	struct pf_state_key_cmp key;
	struct pf_kstate *s;
	const u_int dirs[2] = { PF_IN, PF_OUT };
	const char *rt_keep = NULL;
	uint16_t tags[2] = { 0, 0 };
	int d, order, have_plain = 0, have_nat = 0, divert = 0;

	bzero(rt, sizeof(rt));

	if (!npuep_pf_present())
		return (0);
	/*
	 * Every arrangement in both lists, to the end: the first translated state found is still the
	 * one returned, and the first plain one when there is none, as when this stopped at the first
	 * translated one - but the tags of all of them are kept (flow.tag), because the state a rule
	 * tagged is often the untranslated one on the far side of a translated connection.
	 */
	for (d = 0; d < 2; d++) {
		for (order = 0; order < npuep_pf_combs(t); order++) {
			npuep_pf_key(&key, t, order);
			s = npuep_pf_get(&key, dirs[d], NULL);
			if (s == NULL)
				continue;
			npuep_pf_copy(out, s);
			out->order = order;
			out->lookup_dir = (int)dirs[d];
			npuep_pf_orient(out, t);
			if (out->tag != 0 && out->tag != tags[0] && out->tag != tags[1])
				tags[tags[0] == 0 ? 0 : 1] = out->tag;
			npuep_pf_rt_merge(rt, &rt_keep, out);
			divert |= out->divert;
			if (out->nat_valid && !have_nat) {
				nat = *out;
				have_nat = 1;
			} else if (!out->nat_valid && !have_plain) {
				plain = *out;
				have_plain = 1;
			}
		}
	}
	if (!have_nat && !have_plain)
		return (0);
	*out = have_nat ? nat : plain;
	out->tags[0] = tags[0];
	out->tags[1] = tags[1];
	out->rt[0] = rt[0];
	out->rt[1] = rt[1];
	out->rt_keep = rt_keep;
	out->divert = divert;
	return (1);
}

/*
 * Add to what npuep_pf_state_read found what the tuple of the connection's other direction finds:
 * the tags of its states, the gateways their rules name, and whether one of them translates the
 * connection's other end (nat_both).
 *
 * A translated connection's two states share only the pair of its two machines' own addresses, and
 * only one direction's frames arrive with it: the opener's for a source translation, the replies for
 * a port forward. A frame of the other direction finds the translated state and not the one on the
 * other side of it, whose rule has a tag and a gateway of its own - and of a connection translated at
 * both ends, by a state each, a frame of either direction finds one.
 */
void
npuep_pf_state_more(const struct npuep_pf_tuple *t, struct npuep_pf_state *st)
{
	struct npuep_pf_state one;
	struct pf_state_key_cmp key;
	struct pf_kstate *s;
	const u_int dirs[2] = { PF_IN, PF_OUT };
	int d, order;

	for (d = 0; d < 2; d++) {
		for (order = 0; order < npuep_pf_combs(t); order++) {
			npuep_pf_key(&key, t, order);
			s = npuep_pf_get(&key, dirs[d], NULL);
			if (s == NULL)
				continue;
			npuep_pf_copy(&one, s);
			npuep_pf_orient(&one, t);
			if (one.tag != 0 && one.tag != st->tags[0] && one.tag != st->tags[1])
				st->tags[st->tags[0] == 0 ? 0 : 1] = one.tag;
			npuep_pf_rt_merge(st->rt, &st->rt_keep, &one);
			st->divert |= one.divert;
			if (one.nat_valid && npuep_pf_nat_differs(st, &one))
				st->nat_both = 1;
		}
	}
}

/*
 * The id pf gives a tag name (flow.tag): the id a rule whose "tag" names it puts on the states it
 * makes. pf keeps one id a name while anything refers to the name, and this lookup is such a
 * reference, kept: the id the driver compares states with stays the name's while it is set, and a
 * name set again takes one more. 0 for an empty name; ENOENT without pf or its function, ENOSPC when
 * pf has no id left to give. Sleepable context only: it walks the linker files on the first call.
 */
int
npuep_pf_tag_id(const char *name, uint16_t *id)
{

	*id = 0;
	if (name[0] == '\0')
		return (0);
	if (!npuep_pf_present() || npuep_pf_tagname2tag == NULL)
		return (ENOENT);
	CURVNET_SET(vnet0);
	*id = npuep_pf_tagname2tag(name);
	CURVNET_RESTORE();
	return (*id == 0 ? ENOSPC : 0);
}

/*
 * Is every state pf keeps for this connection on the long timer of its kind - a TCP connection's
 * handshake seen through, a UDP one's both peers seen more than once?
 *
 * A state pf stops seeing keeps the timer of the last packet it tracked. One made by a SYN and a
 * SYN-ACK and never shown the final ACK is on tcp.opening, thirty seconds, and nothing the driver
 * does afterwards changes that: marking it sloppy does not, and restamping it buys thirty more
 * seconds of the wrong timer. So a connection is not taken from pf before both of its peers read
 * ESTABLISHED - which is also "not closing", since the states after it are all larger. Every
 * state of the tuple is asked, because a forwarded connection has one per side and the one the
 * driver happens to read first is, for an untranslated connection, the one that leads.
 *
 * The timer class is asked as well as the peers. After an ordinary handshake they agree; after a
 * synproxy one pf sets both peers ESTABLISHED and leaves the state on tcp.first until the next
 * packet it tracks, and "on its long timer" is the thing that is wanted.
 *
 * UDP has the same shape and it was missed at first. A UDP state is on udp.multiple, sixty
 * seconds, only when both peers read MULTIPLE, and that takes the opener, the responder and the
 * opener again; made after one datagram each way it is MULTIPLE:SINGLE on udp.single, thirty, for
 * good.
 *
 * And waiting for that for ever was a mistake of its own, which a reader found. A flow whose
 * opener sends once and whose responder then streams never has its second peer seen twice, so it
 * was never made at all - where pf by itself forwards it on the thirty-second timer for as long
 * as it lasts. So a state that still reads MULTIPLE:SINGLE when it is NPUEP_PF_UDP_ONEWAY_MS old
 * is taken as it is. The opener is always the state's source: both states of a forwarded
 * connection are made by its first datagram.
 *
 * A state that is being removed is not settled, whatever its peers read: the purge thread marks
 * it before it takes it off the list this lookup goes through.
 *
 * Nothing else is asked. Of the other protocols only an ICMP echo is ever made a connection of,
 * and its state has no longer timer to wait for.
 *
 * Returns 1 when at least one state was found and all of them are settled.
 */
int
npuep_pf_settled(const struct npuep_pf_tuple *t)
{
	struct pf_state_key_cmp key;
	struct pf_kstate *s;
	const u_int dirs[2] = { PF_IN, PF_OUT };
	uint64_t now;
	int d, order, n = 0, bad = 0;

	if (!npuep_pf_present())
		return (0);
	if (t->proto != IPPROTO_TCP && t->proto != IPPROTO_UDP)
		return (1);
	now = pf_get_uptime();
	for (d = 0; d < 2; d++) {
		for (order = 0; order < npuep_pf_combs(t); order++) {
			npuep_pf_key(&key, t, order);
			/* one being removed is not settled: npuep_pf_get counts it in bad */
			s = npuep_pf_get(&key, dirs[d], &bad);
			if (s == NULL)
				continue;
			n++;
			if (t->proto == IPPROTO_TCP) {
				if (s->src.state != TCPS_ESTABLISHED ||
				    s->dst.state != TCPS_ESTABLISHED ||
				    s->timeout != PFTM_TCP_ESTABLISHED)
					bad++;
			} else if (s->src.state != PFUDPS_MULTIPLE ||
			    (s->dst.state != PFUDPS_MULTIPLE &&
			    (s->dst.state != PFUDPS_SINGLE ||
			    now - s->creation < NPUEP_PF_UDP_ONEWAY_MS))) {
				bad++;
			}
			PF_STATE_UNLOCK(s);
		}
	}
	return (n != 0 && bad == 0);
}

/*
 * Is the connection of this state over: has pf seen both its ends close, or a reset?
 *
 * What comes on its four numbers after that is the last of it, or the SYN of a new connection on a port
 * used again, and the driver has that SYN before pf does - the receive path notes a frame and hands it up
 * with the others of its pass, while the thread it woke looks here. So what pf holds then is the old
 * connection's still, with nothing younger for npuep_pf_state_newer to find, and pf puts the new one's
 * in its place a moment later. Nothing of the old one is to be kept for what comes: not revived
 * (npuflow_revive), as the OCTEON TX driver attaches no direction to one (octep_conn_outlived).
 *
 * One end's close alone is not the end: the other may have a download left to send.
 */
int
npuep_pf_over(const struct npuep_pf_state *st)
{

	/* the states of a UDP connection's peers never read so high */
	return (st->src_state >= TCPS_CLOSING && st->dst_state >= TCPS_CLOSING);
}

/* Has one side of this state closed and been acknowledged? What pf asks of a segment is less then: npuep_pf_takes. */
int
npuep_pf_late(const struct npuep_pf_state *st)
{

	return (st->src_state >= TCPS_FIN_WAIT_2 || st->dst_state >= TCPS_FIN_WAIT_2);
}

/*
 * Is a state pf holds on this tuple younger than age_ms - made after the flow table's entry for it?
 *
 * The flow table finds a connection by its four numbers alone (npuflow_conn_find), and a client
 * that reuses a port while the table still holds the last connection on it gives those numbers to a
 * new one: its SYN takes the old state away and a retransmitted SYN makes its own (pf.c:7186-7202,
 * FreeBSD releng/15.1). The table still holds the old entry - the let-go pass leaves an ending
 * connection to the keepalive, and the keepalive finds a state on the tuple. A connection is made
 * only from a state pf already has, settled, and only a make or a revival stamps the entry; so the
 * entry's own states are always older than it, and a younger one is another connection's.
 *
 * pf stamps a state's creation in milliseconds of uptime (pf_get_uptime, pf.c:6271); the entry's
 * stamp is in ticks. NPUEP_PF_NEWER_SLACK_MS covers both roundings, two ticks and a millisecond,
 * and is on the entry's side: in doubt, the state is taken for its own. A state pf is removing is
 * not asked (npuep_pf_get).
 */
#define	NPUEP_PF_NEWER_SLACK_MS	(2 * 1000 / hz + 1)

int
npuep_pf_state_newer(const struct npuep_pf_tuple *t, uint64_t age_ms)
{
	struct pf_state_key_cmp key;
	struct pf_kstate *s;
	const u_int dirs[2] = { PF_IN, PF_OUT };
	uint64_t now;
	int d, order, newer = 0;

	if (!npuep_pf_present() || age_ms <= (uint64_t)NPUEP_PF_NEWER_SLACK_MS)
		return (0);
	now = pf_get_uptime();
	for (d = 0; d < 2 && !newer; d++) {
		for (order = 0; order < npuep_pf_combs(t) && !newer; order++) {
			npuep_pf_key(&key, t, order);
			s = npuep_pf_get(&key, dirs[d], NULL);
			if (s == NULL)
				continue;
			newer = now - s->creation + NPUEP_PF_NEWER_SLACK_MS < age_ms;
			PF_STATE_UNLOCK(s);
		}
	}
	return (newer);
}

/*
 * Restamp every state pf keeps for this tuple, as a packet of the connection would have.
 *
 * pf_state_expires() is the stamp plus the timeout of the state's class, and the purge thread
 * removes a state the moment that is past - whether the connection behind it has ended or has
 * only stopped coming this way. For a connection the coprocessor forwards it is always the second.
 * The stamp is milliseconds of uptime and is written under the state's own lock, which
 * npuep_pf_get returns holding: exactly what pf's trackers do for a packet. The class is left
 * alone, so a state stays on the timer pf itself last chose for it.
 *
 * The caller decides that the connection is alive. Called unconditionally this would keep a dead
 * connection's state, and the driver's table entry with it, for ever.
 */
static void
npuep_pf_sync(struct pf_kstate *s)
{
	npuep_pfsync_update_t *f;

	if (npuep_pfsync_sym == NULL)
		return;
	f = *(npuep_pfsync_update_t **)(curvnet->vnet_data_base + (uintptr_t)npuep_pfsync_sym);
	if (f != NULL)
		f(s);	/* pfsync's own: queues the update, and leaves a state marked no-sync alone */
}

int
npuep_pf_touch(const struct npuep_pf_tuple *t)
{
	struct pf_state_key_cmp key;
	struct pf_kstate *s;
	const u_int dirs[2] = { PF_IN, PF_OUT };
	int d, order, n = 0;

	if (!npuep_pf_present())
		return (0);
	for (d = 0; d < 2; d++) {
		for (order = 0; order < npuep_pf_combs(t); order++) {
			npuep_pf_key(&key, t, order);
			s = npuep_pf_get(&key, dirs[d], NULL);
			if (s == NULL)
				continue;
			s->expire = pf_get_uptime();
			npuep_pf_sync(s);
			n++;
			PF_STATE_UNLOCK(s);
		}
	}
	return (n);
}

/*
 * Stop pf judging this connection's sequence numbers, on every state it holds for it.
 *
 * While a connection is forwarded by the coprocessor, pf sees none of it: its idea of where each
 * side's sequence numbers are stays where the last punted frame left it, while the real window
 * moves on by whatever was forwarded in hardware. The first frame of that connection to reach pf
 * again - after the flow is discarded, or because the fast path handed one back - is then judged
 * against a window pf never saw advance, found outside it, and dropped as a bad state. Nothing on
 * the coprocessor counts that drop, because it does not happen there.
 *
 * pf has a mode for exactly this: a sloppy state, which tracks the TCP handshake, FIN and RST but
 * not the window. A rule gets it with `keep state (sloppy)`; this sets the same flag on the states
 * already there, under the lock npuep_pf_get returns holding. Both of the connection's states
 * are marked, because a frame crosses both. Clearing the flag when the flow is discarded would re-arm
 * the very check that the returning frames fail - unless pf is given the numbers the fast path
 * moved on to, which a take-back does since issue #679 (npuep_pf_handback). Without them the flag stays
 * for the life of the state, as it did for every connection before.
 *
 * Returns how many states were marked, which the caller prints so a flow whose pf state could not
 * be found says so.
 */
int
npuep_pf_mark_sloppy(const struct npuep_pf_tuple *t)
{
	struct pf_state_key_cmp key;
	struct pf_kstate *s;
	const u_int dirs[2] = { PF_IN, PF_OUT };
	int d, order, n = 0;

	if (!npuep_pf_present())
		return (0);
	for (d = 0; d < 2; d++) {
		for (order = 0; order < npuep_pf_combs(t); order++) {
			npuep_pf_key(&key, t, order);
			s = npuep_pf_get(&key, dirs[d], NULL);
			if (s == NULL)
				continue;
			if ((s->state_flags & PFSTATE_SLOPPY) == 0) {
				s->state_flags |= PFSTATE_SLOPPY;
				n++;
			}
			PF_STATE_UNLOCK(s);
		}
	}
	return (n);
}

/*
 * pf's rule counters take at most 32 bits at a time, and a constant above 2^31 cannot be the
 * immediate of the add that counter.h builds them on - so the chunk is 2^30.
 */
#define	NPUEP_PF_ADD_CHUNK	0x40000000u
static void
npuep_pf_add64(struct pf_counter_u64 *c, uint64_t n)
{
	while (n > NPUEP_PF_ADD_CHUNK) {
		pf_counter_u64_add_protected(c, NPUEP_PF_ADD_CHUNK);
		n -= NPUEP_PF_ADD_CHUNK;
	}
	if (n != 0)
		pf_counter_u64_add_protected(c, (uint32_t)n);
}

/*
 * Add what the coprocessor counted for a connection to pf's own count of it, as the packets would
 * have added it had they come through pf: on each state pf keeps for the connection, its packets
 * and bytes for each direction; and on the rule that passed it, the same, by whether the packet
 * entered or left that state's interface - pf_counters_inc's arithmetic, for the state and its
 * rule. pk and by are [the opener's direction, the other]; a state pf made for the opener counts
 * the opener's packets in its [0], which is how pf orients every state the flow maker takes. The
 * OCTEON TX driver's octep_pf_count, the same function.
 *
 * The two tuples find the same states more than once - each state is reachable by either key, in
 * either order - so a state is counted once, by its id. Not added to: the interface's pf counters,
 * the tables a rule names, match and NAT rules, source nodes. Returns how many states were counted.
 */
int
npuep_pf_count(const struct npuep_pf_tuple *tup, const uint64_t *pk, const uint64_t *by)
{
	struct pf_state_key_cmp key;
	struct pf_kstate *s;
	const u_int dirs[2] = { PF_IN, PF_OUT };
	uint64_t seen[4];
	int t, d, order, i, w, rd, dup, n = 0;

	if (!npuep_pf_present())
		return (0);
	for (t = 0; t < 2; t++) {
		for (d = 0; d < 2; d++) {
			for (order = 0; order < npuep_pf_combs(&tup[t]); order++) {
				npuep_pf_key(&key, &tup[t], order);
				s = npuep_pf_get(&key, dirs[d], NULL);
				if (s == NULL)
					continue;
				dup = 0;
				for (i = 0; i < n; i++)
					if (seen[i] == s->id)
						dup = 1;
				if (dup || n == (int)nitems(seen)) {
					PF_STATE_UNLOCK(s);
					continue;
				}
				seen[n++] = s->id;
				for (w = 0; w < 2; w++) {
					s->packets[w] += pk[w];
					s->bytes[w] += by[w];
				}
				if (s->rule != NULL) {
					pf_counter_u64_critical_enter();
					for (w = 0; w < 2; w++) {
						/* 1 for a packet leaving: the opener's leaves an outbound state */
						rd = (s->direction == PF_OUT) ^ w;
						npuep_pf_add64(&s->rule->packets[rd], pk[w]);
						npuep_pf_add64(&s->rule->bytes[rd], by[w]);
					}
					pf_counter_u64_critical_exit();
				}
				PF_STATE_UNLOCK(s);
			}
		}
	}
	return (n);
}

/*
 * Every state pf keeps for a connection, asked what it says about the window: whether it rewrites
 * what the fast path cannot (npuep_pf_rewrites), whether a rule made it sloppy, and whether it is
 * sloppy for another reason - which, for a state of a connection that was in hardware before,
 * means its numbers stopped where the hardware took over and say nothing about the window now.
 * Both of the connection's tuples are asked, in both of pf's lists, and a state is counted once
 * by its id, as npuep_pf_count does. Returns how many states were found.
 */
int
npuep_pf_tcp_scan(const struct npuep_pf_tuple *tup, struct npuep_pf_tcp *out)
{
	struct pf_state_key_cmp key;
	struct pf_kstate *s;
	const u_int dirs[2] = { PF_IN, PF_OUT };
	uint64_t seen[8];
	int t, d, order, i, dup, n = 0;

	bzero(out, sizeof(*out));
	if (!npuep_pf_present())
		return (0);
	for (t = 0; t < 2; t++) {
		for (d = 0; d < 2; d++) {
			for (order = 0; order < npuep_pf_combs(&tup[t]); order++) {
				npuep_pf_key(&key, &tup[t], order);
				s = npuep_pf_get(&key, dirs[d], NULL);
				if (s == NULL)
					continue;
				dup = 0;
				for (i = 0; i < n; i++)
					if (seen[i] == s->id)
						dup = 1;
				if (dup || n == (int)nitems(seen)) {
					PF_STATE_UNLOCK(s);
					continue;
				}
				seen[n++] = s->id;
				if (npuep_pf_rewrites(s))
					out->rewrites = 1;
				if ((s->state_flags & PFSTATE_SLOPPY) != 0) {
					if (s->rule != NULL &&
					    (s->rule->rule_flag & PFRULE_STATESLOPPY) != 0)
						out->rule_sloppy = 1;
					else
						out->sloppy = 1;
				}
				PF_STATE_UNLOCK(s);
			}
		}
	}
	out->states = n;
	return (n);
}

/*
 * The DSCP pf writes into each direction's frames (discovery 8), as the microflow's override wants
 * it: 0x100 | the DSCP, or 0 for frames left as they come - the OCTEON TX driver's
 * octep_pf_tos_scan (octep_pf.c), which says why each direction takes the value it does. [0] is the
 * original direction, [1] the reply. Returns 1 when either is marked, -1 when a mark sets the ECN
 * bits as well, and 0 for none.
 */
int
npuep_pf_tos_scan(const struct npuep_pf_tuple *tup, uint16_t dscp[2])
{
	struct pf_state_key_cmp key;
	struct pf_kstate *s;
	const u_int dirs[2] = { PF_IN, PF_OUT };
	uint64_t seen[8];
	uint16_t mark[2] = { 0, 0 };	/* [0] the in state's, [1] the out state's */
	int t, d, order, i, dup, n = 0, ecn = 0;

	dscp[0] = dscp[1] = 0;
	if (!npuep_pf_present())
		return (0);
	for (t = 0; t < 2; t++) {
		for (d = 0; d < 2; d++) {
			for (order = 0; order < npuep_pf_combs(&tup[t]); order++) {
				npuep_pf_key(&key, &tup[t], order);
				s = npuep_pf_get(&key, dirs[d], NULL);
				if (s == NULL)
					continue;
				dup = 0;
				for (i = 0; i < n; i++)
					if (seen[i] == s->id)
						dup = 1;
				if (dup || n == (int)nitems(seen)) {
					PF_STATE_UNLOCK(s);
					continue;
				}
				seen[n++] = s->id;
				if ((s->act.flags & PFSTATE_SETTOS) != 0) {
					if ((s->act.set_tos & IPTOS_ECN_MASK) != 0)
						ecn = 1;
					mark[s->direction == PF_OUT] =
					    0x100 | ((s->act.set_tos >> 2) & 0x3f);
				}
				PF_STATE_UNLOCK(s);
			}
		}
	}
	dscp[0] = mark[1] != 0 ? mark[1] : mark[0];
	dscp[1] = mark[0] != 0 ? mark[0] : mark[1];
	if (ecn)
		return (-1);
	return ((dscp[0] | dscp[1]) != 0);
}

/*
 * Which end of the connection a key's index holds: 1 the opener, 0 the responder, -1 neither. The
 * opener is tup[0]'s source, as it arrives, and tup[1]'s destination, as the responder's frames
 * address it - its two forms when the connection is translated - and the responder the reverse.
 */
static int
npuep_pf_end(const struct pf_state_key *k, int i, const struct npuep_pf_tuple *tup)
{
	uint16_t port = k->port[i];

	if (k->af == AF_INET6) {
		const void *a = &k->addr[i].v6;

		if ((memcmp(a, tup[0].sip6, 16) == 0 && port == tup[0].sport) ||
		    (memcmp(a, tup[1].dip6, 16) == 0 && port == tup[1].dport))
			return (1);
		if ((memcmp(a, tup[1].sip6, 16) == 0 && port == tup[1].sport) ||
		    (memcmp(a, tup[0].dip6, 16) == 0 && port == tup[0].dport))
			return (0);
		return (-1);
	}
	if ((k->addr[i].v4.s_addr == tup[0].sip && port == tup[0].sport) ||
	    (k->addr[i].v4.s_addr == tup[1].dip && port == tup[1].dport))
		return (1);
	if ((k->addr[i].v4.s_addr == tup[1].sip && port == tup[1].sport) ||
	    (k->addr[i].v4.s_addr == tup[0].dip && port == tup[0].dport))
		return (0);
	return (-1);
}

/*
 * How far past the right edge the fast path last saw pf lets a sender go once the connection is
 * handed back. See npuep_pf_handback.
 */
#define	NPUEP_PF_HANDBACK_ROOM	(4u << 20)
#define	NPUEP_PF_HANDBACK_ROOM_MAX (1u << 28)
/*
 * The room a pfsync peer's copy is given past the right edge the fast path last saw, when the numbers
 * are written for it (npuep_pf_numbers): a gigabyte, what a sender moves in five seconds at about
 * 1.7 Gbit/s. As octep_pf.c's OCTEP_PF_PEER_ROOM; here, where the state stays sloppy, it checks nothing.
 */
#define	NPUEP_PF_PEER_ROOM	(1u << 30)

/*
 * What pf is to hold of a connection's two sides, from the fast path's numbers for it: npuep_pf_handback says
 * how, and writes it into pf's states, and npuep_pf_takes judges a segment by it. 0 when the numbers do not look
 * like a window.
 */
int
npuep_pf_sides(const uint8_t *seq, const uint8_t *scale, int for_peer, struct npuep_pf_side *side)
{
	uint32_t end[2], maxend[2], maxwin[2], room, w;
	int k;

	for (k = 0; k < 2; k++) {
		end[k] = le32dec(seq + NPUFLOW_TCP_SEEN(k));
		maxend[k] = le32dec(seq + NPUFLOW_TCP_SEEN(k) + 4);
		maxwin[k] = le32dec(seq + NPUFLOW_TCP_SEEN(k) + 8);
		if ((end[k] == 0 && maxend[k] == 0) ||
		    maxend[k] - end[k] + NPUEP_PF_HANDBACK_SPAN >= 2 * NPUEP_PF_HANDBACK_SPAN ||
		    maxwin[k] >= NPUEP_PF_HANDBACK_SPAN)
			return (0);
	}
	for (k = 0; k < 2; k++) {
		room = maxwin[k ^ 1] < NPUEP_PF_HANDBACK_ROOM_MAX / 2 ? 2 * maxwin[k ^ 1] :
		    NPUEP_PF_HANDBACK_ROOM_MAX;
		if (room < NPUEP_PF_HANDBACK_ROOM)
			room = NPUEP_PF_HANDBACK_ROOM;
		if (for_peer)
			room = NPUEP_PF_PEER_ROOM;
		side[k].lo = end[k];
		side[k].hi = end[k] + room + imin(maxend[k] - end[k], maxwin[k ^ 1]);
		w = scale[k] < 15 ? (uint32_t)(((uint64_t)maxwin[k] + (1u << scale[k]) - 1) >> scale[k]) : 0;
		side[k].win = MIN(w, 65535);
	}
	return (1);
}

/*
 * Would pf take this segment of side d's, a FIN's or a RST's, if it held those numbers of the two sides? Its own
 * arithmetic (pf_tcp_track_full), of a connection both ends of which it has seen established: the closing task
 * asks it here in pf's place, whose states follow a connection in hardware without its numbers.
 *
 *  - The data ends within what the other side has room for, and begins no more than that side's largest window
 *    behind what this one has sent. A segment that carries nothing is taken at the number the side stands at.
 *  - It acknowledges no more than NPUEP_PF_ACK_SPAN past what the other side has sent, and no more than so many
 *    windows' worth of it behind that. One without an acknowledgement passes this, and so does a reset with 0 there.
 *  - A reset's own number is the one its side stands at or next to it; or it is within that window with an
 *    acknowledgement of exactly what the other side has sent.
 *
 * One thing is asked less of it than pf asks. pf goes by the largest window a side has ever said, and the fast
 * path knows those since the connection was made alone: so no window counts as less than NPUEP_PF_ACK_SPAN here,
 * which a side that sends its FIN again once the other one's window has closed needs.
 *
 * late is pf's second question, for what the first turned down of a connection one side of which has closed and
 * been acknowledged (npuep_pf_late): the acknowledgement does not count then, nor how far the segment is ahead or
 * behind by up to NPUEP_PF_ACK_SPAN more. Here more is asked than pf asks, which takes any reset without data then
 * whatever its number: it is held to the same bounds as data would be.
 */
#define	NPUEP_PF_ACK_SPAN	(0xffff + 1500)		/* pf's MAXACKWINDOW */
int
npuep_pf_takes(const struct npuep_pf_side *side, const uint8_t *scale, int d, const struct npuep_tcp_seg *s,
    int late)
{
	const struct npuep_pf_side *own = &side[d], *other = &side[d ^ 1];
	uint32_t ack = s->ack, seq = s->seq, end, back;
	int32_t skew;
	int rst = (s->flags & TH_RST) != 0, sws = 0, dws = 0;

	if ((s->flags & TH_SYN) == 0) {
		sws = scale[d];
		dws = scale[d ^ 1];
	}
	back = MAX(other->win << dws, NPUEP_PF_ACK_SPAN);
	end = seq + s->len + ((s->flags & TH_SYN) != 0);
	if (seq == end && (s->flags & TH_FIN) == 0)
		seq = end = own->lo;
	if ((s->flags & TH_ACK) == 0 || (rst && ack == 0))
		ack = other->lo;
	skew = (int32_t)(other->lo - ack);
	if ((int32_t)(own->hi - end) >= 0 && (int32_t)(seq - (own->lo - back)) >= 0 &&
	    skew >= -NPUEP_PF_ACK_SPAN && skew <= NPUEP_PF_ACK_SPAN << sws &&
	    (!rst || s->seq - (own->lo - 1) <= 2 || (skew == 0 && (s->flags & TH_ACK) != 0 &&
	    s->seq - (own->lo - back) <= back + 1)))
		return (1);
	return (late && (int32_t)(own->hi + NPUEP_PF_ACK_SPAN - end) >= 0 &&
	    (int32_t)(seq - (own->lo - NPUEP_PF_ACK_SPAN)) >= 0 &&
	    (!rst || ((int32_t)(own->hi + NPUEP_PF_ACK_SPAN - s->seq) >= 0 &&
	    (int32_t)(s->seq - (own->lo - back)) >= 0)));
}

/*
 * Give pf the fast path's window numbers for a connection taken back from it, on every state pf
 * keeps for it, and clear the sloppy mark this driver set when it was made (issue #679).
 *
 * seq is what CONN_RECLAIM_FP answered with - struct usfp_tcp_seq, seen[0] the opener's direction
 * - and scale the two window scales the connection was sent with. For each peer: seqlo, the
 * highest sequence sent, is the fast path's td_end; seqhi, the highest the peer may send, is its
 * td_maxend; max_win is its td_maxwin with the scale taken off, rounded up, and only ever raised.
 * Then pf judges the connection's frames itself again, from where the fast path left them. The
 * sequence numbers are the fast path's alone, never compared with pf's: pf's stopped when the
 * connection went to hardware, and after four gigabytes the comparison of two sequence numbers
 * says nothing about which is the later - the first version kept pf's seqhi when it looked ahead.
 *
 * Not exactly from there, and the difference is the frames between. The fast path stops forwarding
 * the connection a moment before it answers the reclaim, and the frames of that moment reach pf
 * while it is still sloppy and moves nothing. A sender that kept sending is then past td_maxend by
 * what crossed in the gap, and pf would drop its next segment and every one after it - and the
 * other side's acknowledgements of those bytes too, being further ahead of seqlo than pf allows.
 * So seqhi is given room: twice the other side's largest window or NPUEP_PF_HANDBACK_ROOM, which
 * is a gap of a few milliseconds at line rate. Once one of the sender's segments has passed, seqlo
 * has caught up and the acknowledgements pass too; the room is used up as the window moves on.
 *
 * And given once. The next make takes pf's seqhi to the fast path, the room with it, and the fast
 * path's td_maxend comes back with what of it was not used up: what lies further past td_end than the
 * other side's largest window, which no sender was ever offered. Left in, every take-back added
 * another room, and a frame of a stranger's is enough to have a connection taken back: pf's window
 * grew by four megabytes for each, until one was inside it.
 *
 * Nothing is written when the answer does not look like a window: a direction whose td_end and
 * td_maxend are both zero, or a gigabyte or more apart, or whose td_maxwin is a gigabyte or more -
 * the state stays sloppy, as it was. pf's own numbers cannot be the test: they stopped when the
 * connection went to hardware, and a transfer since has moved td_end by any amount modulo 2^32 -
 * the first version compared them and refused a download of four gigabytes as implausible.
 * Nor is anything written to a state that rewrites what the fast path cannot, or one whose ends
 * are not the tuples'. A rule's own keep state (sloppy) is left as the rule made it. Returns how
 * many states took the numbers. how is NPUEP_PF_BACK for all that. With NPUEP_PF_PEER (npuep_pf_numbers) the
 * same numbers are written for a pfsync peer's copy of a connection still in hardware: the sloppy mark stays,
 * and the room is NPUEP_PF_PEER_ROOM. With NPUEP_PF_TELL (npuep_pf_tell) the mark stays as well, and only a
 * state that has it takes them: any other has its own.
 */
#define	NPUEP_PF_BACK	0
#define	NPUEP_PF_PEER	1
#define	NPUEP_PF_TELL	2
static int
npuep_pf_write_numbers(const struct npuep_pf_tuple *tup, const uint8_t *seq, const uint8_t *scale,
    int how)
{
	struct npuep_pf_side side[2];
	struct pf_state_key_cmp key;
	struct pf_kstate *s;
	struct pf_state_peer *p[2];
	const u_int dirs[2] = { PF_IN, PF_OUT };
	uint64_t seen[8];
	int t, d, order, i, k, o, dup, n = 0, ns = 0;

	if (!npuep_pf_sides(seq, scale, how == NPUEP_PF_PEER, side) || !npuep_pf_present())
		return (0);
	for (t = 0; t < 2; t++) {
		for (d = 0; d < 2; d++) {
			for (order = 0; order < npuep_pf_combs(&tup[t]); order++) {
				npuep_pf_key(&key, &tup[t], order);
				s = npuep_pf_get(&key, dirs[d], NULL);
				if (s == NULL)
					continue;
				dup = 0;
				for (i = 0; i < ns; i++)
					if (seen[i] == s->id)
						dup = 1;
				if (dup || ns == (int)nitems(seen)) {
					PF_STATE_UNLOCK(s);
					continue;
				}
				seen[ns++] = s->id;
				/* pf's src is the end that sent the packet that made the state */
				o = (s->key[PF_SK_WIRE] == NULL) ? -1 :
				    npuep_pf_end(s->key[PF_SK_WIRE], s->direction == PF_IN ? 0 : 1, tup);
				if (o < 0 || npuep_pf_rewrites(s) ||
				    (how == NPUEP_PF_TELL && (s->state_flags & PFSTATE_SLOPPY) == 0)) {
					PF_STATE_UNLOCK(s);
					continue;
				}
				p[0] = o ? &s->src : &s->dst;
				p[1] = o ? &s->dst : &s->src;
				for (k = 0; k < 2; k++) {
					p[k]->seqlo = side[k].lo;
					p[k]->seqhi = side[k].hi;
					if (side[k].win > p[k]->max_win)
						p[k]->max_win = (uint16_t)side[k].win;
				}
				if (how == NPUEP_PF_BACK && (s->state_flags & PFSTATE_SLOPPY) != 0 &&
				    (s->rule == NULL || (s->rule->rule_flag & PFRULE_STATESLOPPY) == 0))
					s->state_flags &= ~PFSTATE_SLOPPY;
				n++;
				PF_STATE_UNLOCK(s);
			}
		}
	}
	return (n);
}

int
npuep_pf_handback(const struct npuep_pf_tuple *tup, const uint8_t *seq, const uint8_t *scale)
{

	return (npuep_pf_write_numbers(tup, seq, scale, NPUEP_PF_BACK));
}

/*
 * The numbers a FIN or a RST was refused by, for a connection that stays in hardware (npuflow_closing_judge). pf
 * judges nothing by them; it answers by them. An end that has started again and takes the same port sends a SYN on
 * a connection that stands, and pf drops it and asks back in the other end's name with the number it has for
 * the sender (pf_send_challenge_ack). What comes back is a reset of that number: the one from before the
 * connection went into hardware, refused. With pf told, the one after the next SYN is right. Else none was, and pf
 * keeps such a connection for a day.
 */
int
npuep_pf_tell(const struct npuep_pf_tuple *tup, const uint8_t *seq, const uint8_t *scale)
{

	return (npuep_pf_write_numbers(tup, seq, scale, NPUEP_PF_TELL));
}

/*
 * The same numbers for a connection the coprocessor still forwards, written for a pfsync peer - gap B
 * of HA, measured on the XGS 3300 2026-11-15 (octep_pf_numbers says what it was): pf's numbers stop
 * at the make, a peer's copy holds them, and a peer taking over dropped the live connection. Written
 * at each keep-alive restamp of a connection still moving, the copy follows at the pfsync update the
 * restamp sends, with NPUEP_PF_PEER_ROOM past its right edge. The state here stays sloppy. Returns how
 * many states took the numbers.
 */
int
npuep_pf_numbers(const struct npuep_pf_tuple *tup, const uint8_t *seq, const uint8_t *scale)
{

	return (npuep_pf_write_numbers(tup, seq, scale, NPUEP_PF_PEER));
}

/*
 * At the make, with pfsync to a peer: each TCP state of the connection given NPUEP_PF_PEER_ROOM past
 * its right edges, and pfsync told. The numbers are pf's own, live until this moment; from here pf
 * sees none of the connection's frames, and the fast path keeps numbers to give it only of one made
 * with its window checked, or revived with its numbers since. So a peer's copy that
 * gets nothing later still passes, on a takeover, what the connection sends within a gigabyte of
 * the make. The state here is sloppy and the room checks nothing. A peer whose seqlo is still 0 -
 * the reply's first segment not seen yet - is left alone, as is a state that modulates sequence
 * numbers or timestamps. Returns how many states took the room.
 */
int
npuep_pf_peer_room(const struct npuep_pf_tuple *t)
{
	struct pf_state_key_cmp key;
	struct pf_kstate *s;
	struct pf_state_peer *p[2];
	const u_int dirs[2] = { PF_IN, PF_OUT };
	int d, order, k, n = 0;

	if (!npuep_pf_present() || t->proto != IPPROTO_TCP)
		return (0);
	for (d = 0; d < 2; d++) {
		for (order = 0; order < npuep_pf_combs(t); order++) {
			npuep_pf_key(&key, t, order);
			s = npuep_pf_get(&key, dirs[d], NULL);
			if (s == NULL)
				continue;
			if (npuep_pf_rewrites(s)) {
				PF_STATE_UNLOCK(s);
				continue;
			}
			p[0] = &s->src;
			p[1] = &s->dst;
			for (k = 0; k < 2; k++)
				if (p[k]->seqlo != 0 && p[k]->seqhi - p[k]->seqlo < NPUEP_PF_PEER_ROOM)
					p[k]->seqhi = p[k]->seqlo + NPUEP_PF_PEER_ROOM;
			npuep_pf_sync(s);
			n++;
			PF_STATE_UNLOCK(s);
		}
	}
	return (n);
}

/*
 * Is pfsync sending states: pfsync0 up, which OPNsense's High Availability settings bring it to when
 * they name a synchronisation interface, and down otherwise. Called with the vnet set.
 */
bool
npuep_pf_pfsync_up(void)
{
	if_t ifp;
	bool up;

	if (npuep_pfsync_sym == NULL)
		return (false);
	ifp = ifunit_ref("pfsync0");
	if (ifp == NULL)
		return (false);
	up = (if_getflags(ifp) & IFF_UP) != 0;
	if_rele(ifp);
	return (up);
}
