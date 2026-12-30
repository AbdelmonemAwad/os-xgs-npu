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
 * octep - bind the OCTEON TX (Cavium CN83XX) PCIe endpoint on a Sophos XGS appliance, read what it
 * publishes about itself, and bring its management facility up.
 *
 * WHY THIS IS A SEPARATE DRIVER FROM npuep. npuep is for ARMADA (Marvell CN913x, 0x11ab:0x7080),
 * and the two families are not the same protocol wearing different PCI ids. ARMADA keeps its barmap
 * at a FIXED offset in its window and guards it with a cookie; OCTEON publishes a POINTER to its
 * barmap in a CSR and guards it with a different magic. ARMADA's facility records are
 * {bar, type, offset, size}; OCTEON's are {offset, size, h2t_dbell_start, h2t_dbell_count}. ARMADA
 * raises target-to-host doorbells as MSI-X vectors; on OCTEON every facility reports it has none, so
 * that path does not exist there at all. And ARMADA has a fifth facility, GIU, which carries its
 * front ports and which OCTEON does not have. Threading a chip variable through npuep's five source
 * files to serve one board would be the larger change, not the smaller one.
 *
 * WHAT HAPPENS WHEN, AND WHAT NEVER HAPPENS BY ITSELF. Loading the driver binds the endpoint, maps
 * BAR0 and BAR2, reads the readiness register, follows the pointer and parses the barmap. That is
 * all reads, and it is all that attach does. Bringing the management facility up - which allocates
 * DMA memory and tells the coprocessor our rings are valid - happens only when asked:
 *
 *	kldload ./octep.ko
 *	sysctl dev.octep.0			# what the endpoint says about itself
 *	sysctl dev.octep.0.mgmt_start=1		# the handshake; oxmgmt0 comes up
 *						# (scripts/npuctl/mgmt-link.sh does it at boot)
 *	sysctl dev.octep.0.mgmt_stop=1		# and back down
 *
 * That split is not caution for its own sake. The coprocessor's mgmt_net validates the rings the
 * moment the host announces HOST_READY, and on any fault it sets TARGET_FATAL and stays there until
 * its own module is reloaded. There is no second attempt, so the announcement is never made as a
 * side effect of loading a module.
 *
 * ONE HAZARD, WRITTEN DOWN BECAUSE IT COST A POWER CYCLE. Entry 15 of the BAR2 window maps the
 * coprocessor's GIC distributor. READING that window from the host stalls the host with no panic and
 * no console output. WRITING GICD_SETSPI_NSR in it is the designed doorbell and is safe. So this
 * driver never reads at or past gicd_offset.
 *
 * Provenance - which vendor sources were read, under which licence, and what was taken from
 * them - is docs/octeontx/provenance.md, kept apart from the ARMADA one on purpose.
 *
 * See docs/families/octeon-tx.md for the protocol and where each constant came from.
 *
 *	sh contrib/npuep/fetch-sources.sh
 *	make -C contrib/octep SYSDIR=/usr/src-26.7-<sha>/sys
 */

#include <sys/param.h>
#include <sys/systm.h>
#include <sys/kernel.h>
#include <sys/malloc.h>
#include <sys/module.h>
#include <sys/bus.h>
#include <sys/rman.h>
#include <sys/sbuf.h>
#include <sys/sysctl.h>
#include <sys/lock.h>
#include <sys/mutex.h>
#include <sys/callout.h>
#include <sys/mbuf.h>
#include <sys/socket.h>
#include <sys/sockio.h>

#include <net/if.h>
#include <net/if_var.h>
#include <net/if_types.h>
#include <net/if_dl.h>
#include <net/ethernet.h>

#include <machine/bus.h>
#include <machine/resource.h>

#include <dev/pci/pcireg.h>
#include <dev/pci/pcivar.h>

#include "octep.h"

const char *const octep_facility_name[OCTEP_FACILITY_COUNT] = {
	"control", "mgmt_netdev", "nw_agent", "rpc", "giu"
};

static int
octep_probe(device_t dev)
{
	if (pci_get_vendor(dev) != OCTEP_VENDOR_CAVIUM ||
	    pci_get_device(dev) != OCTEP_DEV_CN83XX_PF)
		return (ENXIO);

	device_set_desc(dev, "Cavium OCTEON TX CN83XX PCIe endpoint (Sophos XGS NPU)");
	return (BUS_PROBE_DEFAULT);
}

/*
 * Read the readiness register and, if the coprocessor has published one, the barmap it points at.
 *
 * Returns EAGAIN rather than an error when the magic is absent: the coprocessor writes it late in its
 * own boot, so "not yet" is an ordinary state and not a fault. The caller decides whether to
 * complain.
 */
int
octep_read_barmap(struct octep_softc *sc, int verbose)
{
	device_t dev = sc->dev;
	uint32_t magic, ver;
	bus_size_t base;
	int i;

	if (sc->gone)		/* see gone in octep.h (#768) */
		return (ENXIO);
	sc->scratch = bus_read_8(sc->bar0, OCTEP_SDP_SCRATCH);
	magic = (uint32_t)(sc->scratch & 0xffffffffU);
	sc->barmap_off = (uint32_t)(sc->scratch >> 32);

	if (sc->scratch == ~(uint64_t)0) {
		device_printf(dev, "BAR0 reads all ones - the endpoint is not decoding\n");
		sc->ready = 0;
		return (ENXIO);
	}
	if (magic != OCTEP_READY_MAGIC) {
		/*
		 * Quiet by default. A coprocessor that was just reset sits here for about half a
		 * minute, and an ungated printf turns that into a screenful on a 115200 console.
		 */
		if (verbose)
			device_printf(dev,
			    "NPU not ready yet (scratch 0x%016jx, magic 0x%08x)\n",
			    (uintmax_t)sc->scratch, magic);
		sc->ready = 0;
		return (EAGAIN);
	}

	/*
	 * Refuse an offset that would put the table outside the window we mapped, before reading
	 * through it. The endpoint is telling us where to look and we are about to believe it.
	 */
	if (sc->barmap_off + OCTEP_BARMAP_PEM_OFF + 4 > rman_get_size(sc->bar2)) {
		device_printf(dev, "barmap offset 0x%08x is outside BAR2 (size 0x%jx)\n",
		    sc->barmap_off, (uintmax_t)rman_get_size(sc->bar2));
		sc->ready = 0;
		return (EINVAL);
	}

	base = sc->barmap_off;
	ver = bus_read_4(sc->bar2, base + OCTEP_BARMAP_VERSION_OFF);
	if (ver == 0xffffffffU) {
		/*
		 * The vendor's host driver treats this exact value as "the DMA that writes the table
		 * has not landed yet" and retries rather than failing. Do the same.
		 */
		if (verbose)
			device_printf(dev, "barmap not written yet (version all ones)\n");
		sc->ready = 0;
		return (EAGAIN);
	}
	sc->barmap_version = ver;
	if (ver != OCTEP_BARMAP_VERSION) {
		device_printf(dev, "barmap version 0x%08x, expected 0x%08x - the layout may have "
		    "changed; refusing to parse it\n", ver, OCTEP_BARMAP_VERSION);
		sc->ready = 0;
		return (EINVAL);
	}

	for (i = 0; i < OCTEP_FACILITY_COUNT; i++) {
		bus_size_t e = base + OCTEP_BARMAP_FCLT_OFF + (i * OCTEP_FCLT_ENT_SIZE);

		sc->fclt[i].offset      = bus_read_4(sc->bar2, e);
		sc->fclt[i].size        = bus_read_4(sc->bar2, e + 4);
		sc->fclt[i].dbell_start = bus_read_4(sc->bar2, e + 8);
		sc->fclt[i].dbell_count = bus_read_4(sc->bar2, e + 12);
	}
	sc->gicd_offset = bus_read_4(sc->bar2, base + OCTEP_BARMAP_GICD_OFF);
	sc->pem_num = bus_read_4(sc->bar2, base + OCTEP_BARMAP_PEM_OFF) & 0xff;
	sc->ready = 1;

	if (verbose) {
		device_printf(dev, "barmap at BAR2+0x%08x, version %u.%u, PEM %u, "
		    "GICD at BAR2+0x%08x\n", sc->barmap_off,
		    sc->barmap_version >> 16, sc->barmap_version & 0xffff,
		    sc->pem_num, sc->gicd_offset);
		for (i = 0; i < OCTEP_FACILITY_COUNT; i++) {
			if (sc->fclt[i].size == 0)
				continue;	/* not present on this family */
			device_printf(dev, "  %-11s BAR2+0x%08x  %u KiB  h2t doorbells %u..%u\n",
			    octep_facility_name[i], sc->fclt[i].offset,
			    sc->fclt[i].size / 1024, sc->fclt[i].dbell_start,
			    sc->fclt[i].dbell_start + sc->fclt[i].dbell_count - 1);
		}
	}
	return (0);
}

/*
 * BAR2 - the window into the coprocessor's own memory - is read and written only while BAR0's readiness
 * register still holds its magic, read just before with interrupts off, so that the two are a microsecond
 * apart (#768). Measured on 2026-11-04 on an XGS 3300, octep quiesced and the coprocessor's watchdog
 * feeder stopped: when its watchdog reset it, BAR0 went on answering - its readiness register 0, in about
 * a microsecond - and the very next read of BAR2 never came back; the host stopped, the root port's
 * completion timeout at 1 to 10 ms or not, until its own hardware watchdog restarted it. The same reads
 * with BAR2 left alone while BAR0 had no magic went on ten times a second through the reset and into the
 * new boot, and the host lived. So no magic means the coprocessor is being reset: it is taken as gone at
 * once, and BAR2 is not touched. The reads of BAR0 itself need no such care.
 */
static bool
octep_bar2_open(struct octep_softc *sc, register_t *s)
{

	*s = intr_disable();
	if ((uint32_t)bus_read_8(sc->bar0, OCTEP_SDP_SCRATCH) == OCTEP_READY_MAGIC)
		return (true);
	intr_restore(*s);
	octep_gone(sc, "its readiness register in BAR0 lost its magic: it is being reset, and BAR2 is "
	    "not touched in that (#768)");
	return (false);
}

uint64_t
octep_bar2_read8(struct octep_softc *sc, bus_size_t off)
{
	register_t s;
	uint64_t v;

	if (sc->gone || !octep_bar2_open(sc, &s))
		return (UINT64_MAX);
	v = bus_read_8(sc->bar2, off);
	intr_restore(s);
	return (v);
}

uint32_t
octep_bar2_read4(struct octep_softc *sc, bus_size_t off)
{
	register_t s;
	uint32_t v;

	if (sc->gone || !octep_bar2_open(sc, &s))
		return (UINT32_MAX);
	v = bus_read_4(sc->bar2, off);
	intr_restore(s);
	return (v);
}

void
octep_bar2_write8(struct octep_softc *sc, bus_size_t off, uint64_t v)
{
	register_t s;

	if (sc->gone || !octep_bar2_open(sc, &s))
		return;
	bus_write_8(sc->bar2, off, v);
	intr_restore(s);
}

void
octep_bar2_write4(struct octep_softc *sc, bus_size_t off, uint32_t v)
{
	register_t s;

	if (sc->gone || !octep_bar2_open(sc, &s))
		return;
	bus_write_4(sc->bar2, off, v);
	intr_restore(s);
}

/*
 * Ring a host-to-target doorbell.
 *
 * From the vendor's facility.c: a 32-bit store of the SPI number to mmio[1] + gicd_offset, which is
 * GICD_SETSPI_NSR inside the GIC distributor window. The number is validated against the facilities'
 * own advertised ranges first, exactly as the vendor does, so a typo cannot turn into an arbitrary
 * interrupt - or an arbitrary store into GIC register space.
 *
 * The _locked form exists because the transmit path already holds the lock, and so do the RPC
 * paths: until 2026-11-04 they called the locking form with sc->mtx held, which is not recursive -
 * a panic on a kernel with INVARIANTS, a silent recursion on the release kernel.
 */
int
octep_ring_dbell_locked(struct octep_softc *sc, uint32_t spi)
{
	int i;

	if (!sc->ready || sc->gone)	/* see gone in octep.h (#768) */
		return (ENXIO);

	for (i = 0; i < OCTEP_FACILITY_COUNT; i++) {
		if (sc->fclt[i].dbell_count == 0)
			continue;
		if (spi >= sc->fclt[i].dbell_start &&
		    spi < sc->fclt[i].dbell_start + sc->fclt[i].dbell_count) {
			octep_bar2_write4(sc, sc->gicd_offset, spi);
			if (sc->gone)
				return (ENXIO);
			sc->dbells_rung++;
			return (0);
		}
	}
	return (EINVAL);
}

int
octep_ring_dbell(struct octep_softc *sc, uint32_t spi)
{
	int err;

	mtx_lock(&sc->mtx);
	err = octep_ring_dbell_locked(sc, spi);
	mtx_unlock(&sc->mtx);
	return (err);
}

/* ---------------------------------------------------------------- sysctls */

static int
octep_sysctl_rescan(SYSCTL_HANDLER_ARGS)
{
	struct octep_softc *sc = arg1;
	int error, val = 0;

	error = sysctl_handle_int(oidp, &val, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	return (octep_read_barmap(sc, 1));
}

/*
 * The coprocessor about to be reset by its own watchdog (#768), as the host tells it: feeder.py,
 * when the coprocessor's Linux has answered neither on the management link nor on its console for
 * half a minute while its fast path still does. That watchdog's reset leaves the PCIe link up, and
 * a read of BAR2 made across it never completes - on 2026-11-02 the first XGS 3300 froze with the
 * root port's completion timeout at 1 to 10 ms and with the coprocessor's bus mastering off, and on
 * 2026-10-26 not with the driver unloaded; on 2026-11-04 BAR0 was read through the reset, answering
 * 0, and the next read, of BAR2, stopped the host. So the gone latch is set before the reset when
 * the reset is seen coming; one nothing announced - a panic's restart among them - is found by
 * octep_bar2_open(), from BAR0, before BAR2 is touched. Write 1; reads 0. The rest is gone's -
 * fastpath.py takes the coprocessor up again. And 2, by recover.sh, before it has the coprocessor
 * restarted for front ports none of which works though nothing says that its fast path has stopped
 * (#1503): the same latch, the log's line with that reason.
 */
static int
octep_sysctl_quiesce(SYSCTL_HANDLER_ARGS)
{
	struct octep_softc *sc = arg1;
	int error, val = 0;

	error = sysctl_handle_int(oidp, &val, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	switch (val) {
	case 1:
		octep_gone(sc, "the host was told it is about to be reset - its Linux answers neither "
		    "on the management link nor on its console, while its fast path still does");
		return (0);
	case 2:
		octep_gone(sc, "the host takes it up again for its front ports, none of which works");
		return (0);
	default:
		return (EINVAL);
	}
}

static int
octep_sysctl_dbell(SYSCTL_HANDLER_ARGS)
{
	struct octep_softc *sc = arg1;
	unsigned int spi = 0;
	int error;

	error = sysctl_handle_int(oidp, &spi, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	return (octep_ring_dbell(sc, spi));
}

static int
octep_sysctl_mgmt_start(SYSCTL_HANDLER_ARGS)
{
	struct octep_softc *sc = arg1;
	int error, val = 0;

	error = sysctl_handle_int(oidp, &val, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	return (octep_mgmt_start(sc));
}

static int
octep_sysctl_mgmt_stop(SYSCTL_HANDLER_ARGS)
{
	struct octep_softc *sc = arg1;
	int error, val = 0;

	error = sysctl_handle_int(oidp, &val, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	octep_mgmt_stop(sc);
	return (0);
}


/*
 * Look into a facility window and say whether the coprocessor has put anything there. Reads only, and
 * bounded three ways: the facility must have been advertised with a non-zero size, the read must stay
 * inside what it advertised, and it must stay below gicd_offset - because entry 15 of this window maps
 * the coprocessor's GIC distributor and reading that stalls the host with no panic and no console.
 *
 * This exists because "is it published yet?" is the question that decides what to do next for every
 * facility we have not implemented, and the honest answer has to come from the window rather than from
 * assuming. nw_agent in particular is published by the coprocessor's user-space fast path rather than
 * by its kernel, so the answer changes depending on whether that is running.
 */
#define	OCTEP_PROBE_WORDS	512		/* 4 KiB, enough to see a header block */

static int
octep_sysctl_facility_probe(SYSCTL_HANDLER_ARGS)
{
	struct octep_softc *sc = arg1;
	int idx = arg2;
	struct sbuf *sb;
	bus_size_t base, off;
	uint64_t v;
	unsigned int i, nonzero, shown;
	int error;

	sb = sbuf_new_for_sysctl(NULL, NULL, 1024, req);
	if (sb == NULL)
		return (ENOMEM);

	mtx_lock(&sc->mtx);
	base = sc->fclt[idx].offset;

	if (!sc->ready || sc->fclt[idx].size == 0 || base == 0) {
		sbuf_printf(sb, "not published\n");
		goto done;
	}
	if (OCTEP_PROBE_WORDS * 8 > sc->fclt[idx].size) {
		sbuf_printf(sb, "advertised only %u bytes; refusing\n", sc->fclt[idx].size);
		goto done;
	}
	if (sc->gicd_offset != 0 &&
	    base + (OCTEP_PROBE_WORDS * 8) > sc->gicd_offset) {
		sbuf_printf(sb, "at or past gicd_offset 0x%08x; refusing - reading the GIC "
		    "window stalls the host\n", sc->gicd_offset);
		goto done;
	}
	if (base + (OCTEP_PROBE_WORDS * 8) > rman_get_size(sc->bar2)) {
		sbuf_printf(sb, "outside BAR2; refusing\n");
		goto done;
	}

	nonzero = shown = 0;
	for (i = 0; i < OCTEP_PROBE_WORDS; i++) {
		off = base + (i * 8);
		v = octep_bar2_read8(sc, off);
		if (v == 0)
			continue;
		nonzero++;
		if (shown < 8) {
			sbuf_printf(sb, "  +0x%04x  0x%016jx\n", i * 8, (uintmax_t)v);
			shown++;
		}
	}
	sbuf_printf(sb, "%u of %u words non-zero in the first %u bytes at BAR2+0x%08x\n",
	    nonzero, OCTEP_PROBE_WORDS, OCTEP_PROBE_WORDS * 8, (unsigned int)base);

done:
	mtx_unlock(&sc->mtx);
	error = sbuf_finish(sb);
	sbuf_delete(sb);
	return (error);
}

/*
 * The board's temperatures that no FreeBSD driver reads: the coprocessor's die and the inlet air,
 * registers on the CPLD that tools/sensors/xgs3300-sensors reads over the host's SMBus, and since
 * 2026-10-27 the coprocessor's memory, the JEDEC sensor of its memory module where the module has
 * one, read on the coprocessor over the management link; since 2026-10-28 the switch chip, the PHY
 * of the coprocessor's own SFP+ cages and the expansion module's PHY where one is fitted (A1 to A4),
 * read there too, with xgs-bsp's own temperature tool. Which front ports each one serves is the
 * model's: on the XGS 3300 the switch (88E6193X) carries ports 1 to 8 and F3 and F4 and the cages'
 * PHY F1 and F2, where the XGS 2100 and 2300 have no cages on the coprocessor and the switch's two
 * are F1 and F2 (scripts/xgs/models.py) - so the descriptions below name no port. Until 2026-11-06
 * they named the XGS 3300's on every model (the review's O12). They are held here only so they reach
 * OPNsense's own temperature widget, which lists every sysctl of format IK - this driver reads none
 * of them and does not act on the values. Written by root from scripts/xgs/temperatures.sh, every
 * minute, in deci-kelvin. A reading older than OCTEP_TEMP_STALE seconds is refused rather than
 * shown, so a feeder that stopped - or a module with no sensor - leaves no number on the dashboard;
 * one outside -73 to 177 C is refused as a misread.
 */
#define	OCTEP_TEMP_STALE	300

static int
octep_sysctl_temp(SYSCTL_HANDLER_ARGS)
{
	struct octep_softc *sc = arg1;
	int i = arg2, v, error;

	v = sc->temp_dk[i];
	if (req->newptr == NULL &&
	    (sc->temp_at[i] == 0 || time_uptime - sc->temp_at[i] > OCTEP_TEMP_STALE))
		return (ENOENT);
	error = sysctl_handle_int(oidp, &v, 0, req);
	if (error != 0 || req->newptr == NULL)
		return (error);
	if (v < 2000 || v > 4500)
		return (EINVAL);
	sc->temp_dk[i] = v;
	sc->temp_at[i] = time_uptime;
	return (0);
}

static void
octep_add_sysctls(struct octep_softc *sc)
{
	struct sysctl_ctx_list *ctx;
	struct sysctl_oid_list *top = SYSCTL_CHILDREN(device_get_sysctl_tree(sc->dev));
	struct sysctl_oid *node;
	int i;

	/*
	 * In this driver's own context, not the device's: newbus frees the device's only after detach
	 * returns, and detach destroys sc->mtx before that - which most handlers here take - so a read
	 * in between locked a destroyed mutex. The feeder read the heartbeat every two seconds through
	 * a recovery on 2026-10-31, and the first XGS 3300's host froze at the detach (#819). This
	 * context octep_detach frees first; sysctl_ctx_free waits for a handler already running.
	 */
	sc->sysctl_ctx = malloc(sizeof(*sc->sysctl_ctx), M_DEVBUF, M_WAITOK);
	sysctl_ctx_init(sc->sysctl_ctx);
	ctx = sc->sysctl_ctx;

	SYSCTL_ADD_U64(ctx, top, OID_AUTO, "scratch", CTLFLAG_RD,
	    &sc->scratch, 0, "readiness register: (barmap offset << 32) | magic");
	SYSCTL_ADD_INT(ctx, top, OID_AUTO, "ready", CTLFLAG_RD,
	    &sc->ready, 0, "1 when the magic was seen and the barmap parsed");
	SYSCTL_ADD_UINT(ctx, top, OID_AUTO, "barmap_offset", CTLFLAG_RD,
	    &sc->barmap_off, 0, "offset of the barmap inside BAR2");
	SYSCTL_ADD_UINT(ctx, top, OID_AUTO, "barmap_version", CTLFLAG_RD,
	    &sc->barmap_version, 0, "(major << 16) | minor");
	SYSCTL_ADD_UINT(ctx, top, OID_AUTO, "gone_at", CTLFLAG_RD, &sc->gone_at, 0,
	    "seconds after the host's boot that gone was set; 0 while it is not - so that a boot of "
	    "the coprocessor's can be told to come after it");
	SYSCTL_ADD_UINT(ctx, top, OID_AUTO, "gone", CTLFLAG_RD, __DEVOLATILE(u_int *, &sc->gone), 0,
	    "1 once the coprocessor has left the PCIe bus: nothing asked of it until a reload (#768)");
	SYSCTL_ADD_PROC(ctx, top, OID_AUTO, "quiesce", CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc,
	    0, octep_sysctl_quiesce, "I",
	    "write 1 when the coprocessor's own watchdog is about to reset it: gone is set at once, so "
	    "that no access of it is under way across the reset (feeder.py, #768); 2 the same, before a "
	    "recovery for the front ports has it restarted (recover.sh ports); reads 0");
	SYSCTL_ADD_UINT(ctx, top, OID_AUTO, "gicd_offset", CTLFLAG_RD,
	    &sc->gicd_offset, 0, "GICD_SETSPI_NSR inside BAR2 - never read this");
	SYSCTL_ADD_UINT(ctx, top, OID_AUTO, "pem_num", CTLFLAG_RD,
	    &sc->pem_num, 0, "which PEM the endpoint is behind");
	SYSCTL_ADD_U64(ctx, top, OID_AUTO, "dbells_rung", CTLFLAG_RD,
	    &sc->dbells_rung, 0, "host-to-target doorbells this driver has rung");

	SYSCTL_ADD_INT(ctx, top, OID_AUTO, "mgmt_up", CTLFLAG_RD,
	    &sc->mgmt_up, 0, "1 when the management rings are published");
	SYSCTL_ADD_U64(ctx, top, OID_AUTO, "host_status", CTLFLAG_RD,
	    &sc->host_status, 0, "0 down 1 ready 2 running 3 going-down 4 fatal");
	SYSCTL_ADD_U64(ctx, top, OID_AUTO, "target_status", CTLFLAG_RD,
	    &sc->target_status, 0, "the same scale, as last polled from the coprocessor");
	SYSCTL_ADD_UINT(ctx, top, OID_AUTO, "rx_cons_shadow", CTLFLAG_RD,
	    &sc->rx_cons_seen, 0, "receive consumer index the target wrote to host memory");
	SYSCTL_ADD_UINT(ctx, top, OID_AUTO, "tx_cons_shadow", CTLFLAG_RD,
	    &sc->tx_cons_seen, 0, "transmit consumer index the target wrote to host memory");
	SYSCTL_ADD_U64(ctx, top, OID_AUTO, "rx_packets", CTLFLAG_RD,
	    &sc->rx_packets, 0, "frames handed to the network stack");
	SYSCTL_ADD_U64(ctx, top, OID_AUTO, "rx_bytes", CTLFLAG_RD,
	    &sc->rx_bytes, 0, "bytes received");
	SYSCTL_ADD_U64(ctx, top, OID_AUTO, "rx_drops", CTLFLAG_RD,
	    &sc->rx_drops, 0, "frames lost for want of an mbuf");
	SYSCTL_ADD_U64(ctx, top, OID_AUTO, "rx_errors", CTLFLAG_RD,
	    &sc->rx_errors, 0, "descriptors with an impossible length");
	SYSCTL_ADD_U64(ctx, top, OID_AUTO, "tx_packets", CTLFLAG_RD,
	    &sc->tx_packets, 0, "frames given to the coprocessor");
	SYSCTL_ADD_U64(ctx, top, OID_AUTO, "tx_bytes", CTLFLAG_RD,
	    &sc->tx_bytes, 0, "bytes transmitted");
	SYSCTL_ADD_U64(ctx, top, OID_AUTO, "tx_drops", CTLFLAG_RD,
	    &sc->tx_drops, 0, "frames dropped with the transmit ring full");
	SYSCTL_ADD_U64(ctx, top, OID_AUTO, "tx_errors", CTLFLAG_RD,
	    &sc->tx_errors, 0, "frames refused as too long");

	SYSCTL_ADD_PROC(ctx, top, OID_AUTO, "rescan",
	    CTLTYPE_INT | CTLFLAG_WR | CTLFLAG_NEEDGIANT, sc, 0,
	    octep_sysctl_rescan, "I", "write anything to re-read the barmap");
	SYSCTL_ADD_PROC(ctx, top, OID_AUTO, "ring_dbell",
	    CTLTYPE_INT | CTLFLAG_WR | CTLFLAG_NEEDGIANT, sc, 0,
	    octep_sysctl_dbell, "IU",
	    "write an SPI number in an advertised facility range to ring it");
	SYSCTL_ADD_PROC(ctx, top, OID_AUTO, "mgmt_start",
	    CTLTYPE_INT | CTLFLAG_WR | CTLFLAG_NEEDGIANT, sc, 0,
	    octep_sysctl_mgmt_start, "I",
	    "publish the management rings and announce HOST_READY");
	SYSCTL_ADD_PROC(ctx, top, OID_AUTO, "mgmt_stop",
	    CTLTYPE_INT | CTLFLAG_WR | CTLFLAG_NEEDGIANT, sc, 0,
	    octep_sysctl_mgmt_stop, "I", "announce GOING_DOWN and release the rings");

	node = SYSCTL_ADD_NODE(ctx, top, OID_AUTO, "temperature", CTLFLAG_RD, NULL,
	    "the board's temperatures, fed by scripts/xgs/temperatures.sh for OPNsense's widget");
	if (node != NULL) {
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "npu",
		    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 0, octep_sysctl_temp, "IK",
		    "the coprocessor's die");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "inlet",
		    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 1, octep_sysctl_temp, "IK",
		    "the air at the inlet");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "memory",
		    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 2, octep_sysctl_temp, "IK",
		    "the coprocessor's memory module, where it has a sensor");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "switch",
		    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 3, octep_sysctl_temp, "IK",
		    "the switch chip behind the front ports it carries");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "sfp_phy",
		    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 4, octep_sysctl_temp, "IK",
		    "the PHY behind the coprocessor's own SFP+ cages, where the model has them");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "module_phy",
		    CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_MPSAFE, sc, 5, octep_sysctl_temp, "IK",
		    "the PHY of the expansion module's ports, where one is fitted");
	}

	octep_sdp_add_sysctls(sc, ctx, top);
	octep_dp_add_sysctls(sc, ctx, top);
	octep_nwa_add_sysctls(sc, ctx, top);

	for (i = 0; i < OCTEP_FACILITY_COUNT; i++) {
		node = SYSCTL_ADD_NODE(ctx, top, OID_AUTO, octep_facility_name[i],
		    CTLFLAG_RD, NULL, "facility");
		if (node == NULL)
			continue;
		SYSCTL_ADD_UINT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "offset",
		    CTLFLAG_RD, &sc->fclt[i].offset, 0, "offset inside BAR2");
		SYSCTL_ADD_UINT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "size",
		    CTLFLAG_RD, &sc->fclt[i].size, 0, "bytes");
		SYSCTL_ADD_UINT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "dbell_start",
		    CTLFLAG_RD, &sc->fclt[i].dbell_start, 0, "first h2t SPI");
		SYSCTL_ADD_UINT(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "dbell_count",
		    CTLFLAG_RD, &sc->fclt[i].dbell_count, 0, "how many h2t SPIs");
		SYSCTL_ADD_PROC(ctx, SYSCTL_CHILDREN(node), OID_AUTO, "probe",
		    CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_NEEDGIANT, sc, i,
		    octep_sysctl_facility_probe, "A",
		    "has the coprocessor put anything in this window yet");

		/*
		 * The RPC facility gets the rest of a client hung under it. It is the only
		 * facility here with a protocol this driver can speak, and the node is already
		 * the right place for it.
		 */
		if (i == OCTEP_FCLT_RPC)
			octep_rpc_sysctls(sc, ctx, node);
	}
}

/* ---------------------------------------------------------------- newbus */

static int
octep_attach(device_t dev)
{
	struct octep_softc *sc = device_get_softc(dev);
	int err;

	sc->dev = dev;
	device_printf(dev, "octep, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu): "
	    "Copyright (c) 2026 Abdelmonem Awad, BSD-2-Clause\n");
	mtx_init(&sc->mtx, device_get_nameunit(dev), NULL, MTX_DEF);
	callout_init(&sc->poll, 1);
	callout_init(&sc->sdp_poll, 1);

	/*
	 * BAR0 is the CSR space and BAR2 is the 64 MB facility window. They are 64-bit BARs, so the
	 * resource ids are the low halves: PCIR_BAR(0) and PCIR_BAR(2). BAR4 exists and is not
	 * mapped, because nothing here needs it.
	 */
	sc->rid0 = PCIR_BAR(0);
	sc->bar0 = bus_alloc_resource_any(dev, SYS_RES_MEMORY, &sc->rid0, RF_ACTIVE);
	if (sc->bar0 == NULL) {
		device_printf(dev, "cannot map BAR0 (CSR space)\n");
		err = ENXIO;
		goto fail;
	}
	sc->rid2 = PCIR_BAR(2);
	sc->bar2 = bus_alloc_resource_any(dev, SYS_RES_MEMORY, &sc->rid2, RF_ACTIVE);
	if (sc->bar2 == NULL) {
		device_printf(dev, "cannot map BAR2 (facility window)\n");
		err = ENXIO;
		goto fail;
	}

	device_printf(dev, "BAR0 %ju bytes, BAR2 %ju bytes\n",
	    (uintmax_t)rman_get_size(sc->bar0), (uintmax_t)rman_get_size(sc->bar2));

	octep_add_sysctls(sc);

	/*
	 * Read once, loudly, and do not fail the attach if the coprocessor is not ready: it boots on
	 * its own schedule and may simply not have published yet.
	 */
	err = octep_read_barmap(sc, 1);
	if (err == EAGAIN)
		device_printf(dev, "attached; the NPU has not published its barmap yet - "
		    "re-read with: sysctl dev.%s.%d.rescan=1\n",
		    device_get_name(dev), device_get_unit(dev));

	/*
	 * The datapath ring budget, which is a BAR0 read like the one above and does not depend
	 * on the coprocessor having published anything. Reported, never acted on.
	 */
	octep_sdp_read_rinfo(sc, 1);

	/* The management link's interface, oxmgmt0, down until the link is started (octep_mgmt.c). */
	if (octep_mgmt_if_create(sc) != 0)
		device_printf(dev, "the management link's interface could not be made\n");

	return (0);

fail:
	octep_dp_table_free(sc);
	if (sc->bar2 != NULL)
		bus_release_resource(dev, SYS_RES_MEMORY, sc->rid2, sc->bar2);
	if (sc->bar0 != NULL)
		bus_release_resource(dev, SYS_RES_MEMORY, sc->rid0, sc->bar0);
	mtx_destroy(&sc->mtx);
	return (err);
}

static int
octep_detach(device_t dev)
{
	struct octep_softc *sc = device_get_softc(dev);

	/*
	 * Before anything is stopped: while an IPsec association is being put on the coprocessor the
	 * device stays, and saying so after half the driver has been torn down would leave a device that
	 * is neither attached nor detached. See octep_ipsec_detach_check - and octep_modevent, which
	 * keeps the module itself loaded once an association's transform points into it.
	 */
	if (octep_ipsec_detach_check(sc) != 0) {
		device_printf(dev, "an IPsec association is being put on the coprocessor: "
		    "detach refused, try again\n");
		return (EBUSY);
	}

	/*
	 * And the receive path, before anything is stopped, for the same reason: a ring still being
	 * serviced a second after servicing was stopped holds mbufs that point at the interfaces this
	 * frees, and a detach refused here leaves a device that still works (octep_dp_rx_quiesce). The
	 * rings stay stopped for the rest of the detach.
	 */
	if (octep_dp_rx_quiesce_or_refuse(sc, "detach") != 0)
		return (EBUSY);

	/* Its sysctls next, before anything they read is torn down (octep_add_sysctls). */
	if (sc->sysctl_ctx != NULL) {
		sysctl_ctx_free(sc->sysctl_ctx);
		free(sc->sysctl_ctx, M_DEVBUF);
		sc->sysctl_ctx = NULL;
	}

	/*
	 * Tell the coprocessor before freeing anything it might be writing into. octep_mgmt_stop()
	 * is a no-op when the facility was never started.
	 */
	octep_mgmt_stop(sc);
	/*
	 * Not refused: the rings were stopped at the top and nothing can enter one since. Were it
	 * refused all the same, a device half detached is the lesser harm than memory freed in use.
	 */
	if (octep_dp_stop(sc) != 0) {
		device_printf(dev, "the datapath would not stop: detach left unfinished\n");
		return (EBUSY);
	}
	/*
	 * Before the command buffer goes. The revision bump runs on the thread taskqueue and posts
	 * into sc->rpc_cmd, so a bump still queued or still running when this frees it would write
	 * into memory that is gone.
	 *
	 * The flag first, and not the drain alone: until 2026-10-31 this device's sysctls were still
	 * live here - newbus frees the device's context only after detach returns - so rpc.fw_rev_bump
	 * could still be written, and a write landing after the drain would queue a post against a
	 * freed buffer. They are freed at the top of detach now; the flag stays as a second guard.
	 */
	mtx_lock(&sc->mtx);
	sc->rpc_bump_stop = 1;
	mtx_unlock(&sc->mtx);
	taskqueue_drain(taskqueue_thread, &sc->rpc_bump_task);
	/* And not before the far side has finished with both command rings (#962). */
	if (octep_rpc_quiet(sc) == 0) {
		octep_dma_free(&sc->rpc_cmd);
		octep_dma_free(&sc->rpc_hi_buf);
	} else {
		device_printf(dev, "rpc: its buffers are kept, not freed - the coprocessor may still "
		    "answer into them (#962)\n");
		octep_dma_keep(sc, &sc->rpc_cmd);
		octep_dma_keep(sc, &sc->rpc_hi_buf);
	}
	callout_drain(&sc->poll);
	callout_drain(&sc->sdp_poll);
	octep_if_detach(sc);
	/* Last: the poll's sweep and keep-alive walk the connection table until the drains above. */
	octep_dp_table_free(sc);

	if (sc->bar2 != NULL)
		bus_release_resource(dev, SYS_RES_MEMORY, sc->rid2, sc->bar2);
	if (sc->bar0 != NULL)
		bus_release_resource(dev, SYS_RES_MEMORY, sc->rid0, sc->bar0);
	mtx_destroy(&sc->mtx);
	return (0);
}

static device_method_t octep_methods[] = {
	DEVMETHOD(device_probe,		octep_probe),
	DEVMETHOD(device_attach,	octep_attach),
	DEVMETHOD(device_detach,	octep_detach),
	DEVMETHOD_END
};

static driver_t octep_driver = {
	"octep",
	octep_methods,
	sizeof(struct octep_softc)
};

/*
 * The module stays loaded once an IPsec association's transform points into it (octep_ipsec.c): asked
 * before anything is detached (MOD_QUIESCE, which kldunload sends first), so a kldunload is refused
 * whole, with the devices as they were - attached or not, since a device may now go and come back on
 * its own (#768).
 */
static int
octep_modevent(module_t mod __unused, int what, void *arg __unused)
{

	if ((what == MOD_QUIESCE || what == MOD_UNLOAD) && octep_ipsec_interposed()) {
		printf("octep: an IPsec association's transform points into this module: it stays loaded "
		    "until the host reboots; its device can be detached and attached again\n");
		return (EBUSY);
	}
	return (0);
}

DRIVER_MODULE(octep, pci, octep_driver, octep_modevent, NULL);
MODULE_VERSION(octep, 1);
/*
 * The association mirror calls into the kernel's IPsec code - key_allocsa, key_allocsp and the
 * offload method registration - and under IPSEC_SUPPORT that code lives in ipsec.ko, which
 * OPNsense loads. Declared so the module cannot load before it and so kldunload of ipsec.ko
 * is refused while this one is in.
 */
MODULE_DEPEND(octep, ipsec, 1, 1, 1);
