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
int		 npuips_shut(void);
int		 npuips_mtu(void);
int		 npuips_too_long(uint32_t flen);
int		 npuips_frame_over(const uint8_t *ip, uint32_t flen);
struct mbuf	*npuips_rx(const uint8_t *src, int total);
uint64_t	 npuips_back(void);

#endif /* _NPUIPS_H_ */
