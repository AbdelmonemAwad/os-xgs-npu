/*-
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 * Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). Any copy, port, translation or
 * rewrite of this file, by any person or tool, must keep these lines and the BSD-2-Clause licence
 * text; removing them infringes the author's copyright.
 */

/*
 * The inspector's side on the XGS 136 (discovery 4), npuips.c: oxips0, where an inspector reads the
 * frames the fast path hands the coprocessor's inspector function, and the way back for the ones it
 * lets through.
 */
#ifndef _NPUIPS_H_
#define	_NPUIPS_H_

struct mbuf;
struct ifnet;

void		 npuips_attach(device_t dev);
void		 npuips_detach(void);
struct ifnet	*npuips_ifnet(void);
int		 npuips_listening(void);
struct mbuf	*npuips_rx(const uint8_t *src, int total);

#endif /* _NPUIPS_H_ */
