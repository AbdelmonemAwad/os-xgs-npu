<!-- reviewed: 2026-12-27 -->
# Advisories checked against the appliances

A published vulnerability in other people's code that runs on these appliances is checked here: which
part runs the affected code, whether anything can reach it, and what was tried on the lab appliances. A
vulnerability in this project's own code is reported privately, as [SECURITY.md](../SECURITY.md) says.

The same decisions are published for tools to read, as an OpenVEX document:
[advisories.openvex.json](advisories.openvex.json), one statement for each advisory - whether it affects
the appliances, and why - with this project, `pkg:github/abdelmonemawad/os-xgs-npu`, as the product
and the part that runs the affected code as its component. `tools/vex.py` writes it from the table that
ends each advisory's section, and the docs check fails when the file and this page say different things.

A finding in one of this repository's own dependencies - an Action the workflows use, a package the
site is built with - that reaches nothing is recorded here too, under a heading of its own: its GHSA
identifier, or its CVE. Only such a record lets a release go out while its alert is open, or lets it
be dismissed ([dependency-policy.md](dependency-policy.md#a-finding-that-reaches-nothing)).

| advisory | in short | checked | result |
|---|---|---|---|
| [CVE-2026-98432](#cve-2026-98432) | Linux, TCP over IPv4: a SYN carrying IPv4 options, and a retransmitted SYN, use the options after they are freed | 2026-12-27 | nothing reaches the affected code from any network; no change made |
| [CVE-2026-43284](#cve-2026-43284) | Linux, IPsec, one of the two called Dirty Frag: ESP decrypts in place over pages it does not own, and a local user becomes root | 2026-12-26 | the coprocessor's kernel is built without the affected code; no change made |
| [CVE-2026-43500](#cve-2026-43500) | Linux, RxRPC, the other one called Dirty Frag: the same over an RxRPC packet | 2026-12-26 | the coprocessor's kernel is older than the affected code, and built without RxRPC; no change made |
| [CVE-2026-46300](#cve-2026-46300) | Linux, the one called Fragnesia: two parts of a TCP stream are joined and the mark that their pages are shared is lost, so ESP decrypts over those pages in place, and a local user becomes root | 2026-12-27 | the coprocessor's kernel is built without ESP, where the harm is done; no change made |

## CVE-2026-98432

Published 2026-10-15 by the Linux kernel's own CNA, scored 9.8 critical
(`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H`):
[its record](https://www.cve.org/CVERecord?id=CVE-2026-98432), and the fix,
*ipv4: free inet_opt and ireq_opt after an RCU grace period*. A peer with no credentials sends a TCP
SYN carrying an IPv4 option - Record Route or Timestamp - to a listening port, and races a retransmitted
SYN against the end of that connection; the kernel frees the options while it is still building a SYN-ACK
from them, and can read or write kernel memory past them. Every Linux kernel from 4.4 is affected until
the fixed stable releases: 5.10.272, 5.15.223, 6.1.190, 6.6.159, 6.12.113, 6.18.56 and 7.2.10. The
record's attack goes over IPv4.

### Which part runs Linux

| part | kernel | affected code | reachable |
|---|---|---|---|
| Firewall, OPNsense | FreeBSD | no - the fault is in Linux | - |
| Coprocessor, XGS 3300 and XGS 136 | Linux `4.14.207-10.22.03` on both, as the appliance ships it | yes, and 4.14 has no fixed release | no - below |

### Why nothing reaches the coprocessor's TCP

Read on 2026-11-19 on the second XGS 3300 and the XGS 136, through `npu-run.sh`:

- **One TCP listener:** SSH on port 22, nothing else. It listens on every address that Linux has.
- **One address a peer could use:** its Linux has IPv4 addresses on loopback and on the internal link to
  the host only - `169.254.254.2/30`, with the host at `169.254.254.1`
  ([the management link](npuep/mvmgmt-in-opnsense.md)). No front port has an IPv4 address in it, and it
  does not forward (`ip_forward` 0).
- **A front port leads nowhere in it:** the vendor's fast path takes every frame that comes in by one
  first, so that Linux sees none of them, [tried from a front port](#from-a-front-port-itself) on
  2026-12-27. This holds for IPv6 too, where it gives itself a link-local address on each of its network
  ports that is up.
- **Link-local is never forwarded:** `169.254.0.0/16` is link-local, and FreeBSD drops any packet to or
  from it that it would otherwise forward (RFC 3927, section 2.7; `sys/netinet/ip_input.c`). Nothing past
  the firewall can send to that address through it.
- **pf drops the attack's packet anyway:** pf drops an IPv4 packet carrying options unless the rule that
  passes it says `allow-opts`. On both appliances three rules say so, and all three pass traffic *out*.

So the only machine that can open a TCP connection to the coprocessor is the firewall itself, and code
running there as root already controls the coprocessor over that link, without needing this fault.

This holds while NPUMGMT, the firewall's end of that link, is in no bridge, as the plugin sets it up. In a
bridge the link would be part of the bridged network, and that SSH with it: the Ports page and
`mgmt-link.sh status` say so when it is in one.

### What was tried

On 2026-11-19, on the second XGS 3300 (OPNsense 26.7, this project's drivers loaded), from a lab
machine behind one of its ports, with a route to `169.254.254.2` through the firewall:

| connection from the lab machine | without IP options | with an IPv4 Record Route option |
|---|---|---|
| Coprocessor's SSH, `169.254.254.2:22`, through the firewall | timed out | timed out |
| Firewall's own web GUI, on the lab machine's own network | connected | timed out |

The option was set on the socket (`IP_OPTIONS`, one Record Route slot). The first row is the link-local
rule; the second row's right-hand cell is pf dropping a packet with options, the packet this attack
needs. On the XGS 136 the same reading was made - the same address, the same single listener, the same
three outbound `allow-opts` rules - and the connection test was not run there: the route it needs on the
lab machine would have taken the path the lab uses to control that appliance.

### From a front port itself

The test above went through the firewall. On 2026-12-27 both coprocessors were asked from a machine
plugged straight into a front port: Port11 of the XGS 136, which is on the coprocessor itself, and Port3
of the second XGS 3300, which is behind the switch.

| asked from that machine | XGS 136, Port11 | XGS 3300, Port3 |
|---|---|---|
| Firewall itself, ping, to see that the way is open | 3 of 3 answered | 3 of 3 answered |
| Coprocessor's IPv6 address on that side: ping, SSH | 0 of 4, no connection | 0 of 4, no connection |
| Same, its hardware address given by hand | 0 of 4, no connection | 0 of 4, no connection |
| `169.254.254.2`: ping, SSH | 0 of 4, no connection | 0 of 4, no connection |
| For comparison, from the firewall: SSH at `169.254.254.2` | connected | connected |

From its start until 00:40 UTC, about 40 minutes later, that Linux had received no IPv6 packet and no
frame at all on its network ports, on either appliance. In the same time the front ports of the XGS 136
had received 11,302 frames, and those of the XGS 3300 15,356.

![XGS 136: its coprocessor's Linux asked from a machine on Port11 - no ping and no SSH connection answered, over IPv6 or IPv4, and no frame received since it started](images/measurements/coprocessor-reach-2026-12-27/01-xgs136-from-port11.png)

![XGS 3300: its coprocessor's Linux asked from a machine on Port3 - no ping and no SSH connection answered, over IPv6 or IPv4, and no frame received since it started](images/measurements/coprocessor-reach-2026-12-27/02-xgs3300-from-port3.png)

### Not done

No change was made. Dropping IPv4 options inside the coprocessor as well - a rule in its own firewall,
set again at every boot - was weighed and left out: the only sender it could stop is the host itself.
This page is read again if a change ever gives the coprocessor an address a network can reach.

### Its VEX statement

What [advisories.openvex.json](advisories.openvex.json) says of it, written from this table:

| field | value |
|---|---|
| status | `not_affected` |
| justification | `vulnerable_code_cannot_be_controlled_by_adversary` |
| component | `pkg:generic/linux@4.14.207-10.22.03` |
| impact | The affected code is the TCP stack of the coprocessor's Linux, 4.14.207-10.22.03 as read on the XGS 3300 and the XGS 136, and no network reaches it. Its only TCP listener is SSH, its only IPv4 address beyond loopback is a link-local one on the internal link to the host, and it does not forward. The vendor's fast path takes every frame of the front ports before that Linux, which receives none of them, IPv6 included. FreeBSD never forwards link-local traffic, and pf drops an IPv4 packet carrying options unless the rule that passes it says allow-opts, which on both appliances only three outbound rules do. The only machine that can open a TCP connection to the coprocessor is the firewall itself, where code running as root already controls the coprocessor without this fault. |

## CVE-2026-43284

Published 2026-05-08 by the Linux kernel's own CNA, scored 8.8 high
(`CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H`):
[its record](https://www.cve.org/CVERecord?id=CVE-2026-43284), and the fix, *xfrm: esp: avoid in-place
decrypt on shared skb frags*. It is one of two faults called Dirty Frag;
[the other](#cve-2026-43500) is in RxRPC. A user who can already run programs on a Linux machine hands
the kernel's own IPsec a packet made of pages of a file that user may only read; ESP decrypts it in
place, which changes the file in memory, and the user becomes root. The record says so itself: a packet
from a network alone cannot do it. Affected from Linux 4.11 until 5.10.255, 5.15.206, 6.1.172, 6.6.138,
6.12.87, 6.18.28 and 7.0.5; it names no fixed 4.14.

### Which part runs Linux

| part | kernel | affected code | reachable |
|---|---|---|---|
| Firewall, OPNsense | FreeBSD | no - the fault is in Linux | - |
| Coprocessor, XGS 3300 and XGS 136 | Linux `4.14.207-10.22.03` on both, as the appliance ships it | no - the version is in the affected range, and the kernel is built without the code | - |

Read on 2026-12-26 on the second XGS 3300 and the XGS 136, through `npu-run.sh`, from the running
kernel's own configuration: `CONFIG_INET_ESP`, `CONFIG_INET6_ESP` and `CONFIG_XFRM_USER` are not set, and
no module of theirs is loaded. Every process there runs as root and no other account has a shell, so
there is no local user to become it either.

**The tunnels of OPNsense do not use that kernel's IPsec.** FreeBSD's IPsec encrypts and decrypts, or,
where a tunnel is offloaded, the coprocessor's crypto engine, driven by the vendor's program there.

### Its VEX statement

| field | value |
|---|---|
| status | `not_affected` |
| justification | `vulnerable_code_not_present` |
| component | `pkg:generic/linux@4.14.207-10.22.03` |
| impact | The affected code is ESP in Linux's own IPsec. The coprocessor's Linux, 4.14.207-10.22.03 as read on the XGS 3300 and the XGS 136, is built without it: CONFIG_INET_ESP, CONFIG_INET6_ESP and CONFIG_XFRM_USER are not set. OPNsense runs on FreeBSD, whose IPsec is other code, and an offloaded tunnel is encrypted by the coprocessor's crypto engine, not by its kernel. |

## CVE-2026-43500

Published 2026-05-11 by the Linux kernel's own CNA, scored 7.8 high
(`CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H`):
[its record](https://www.cve.org/CVERecord?id=CVE-2026-43500), and the fix, *rxrpc: Also unshare
DATA/RESPONSE packets when paged frags are present*. The other of the two called Dirty Frag: the same
in-place decryption, of an RxRPC packet that a local user made of shared pages. Affected from Linux 5.3
until 6.1.194, 6.6.140, 6.12.88, 6.18.29 and 7.0.6.

### Which part runs Linux

| part | kernel | affected code | reachable |
|---|---|---|---|
| Firewall, OPNsense | FreeBSD | no - the fault is in Linux | - |
| Coprocessor, XGS 3300 and XGS 136 | Linux `4.14.207-10.22.03` on both, as the appliance ships it | no - 4.14 is older than the fault, and the kernel is built without RxRPC | - |

Read on 2026-12-26 on both as above: `CONFIG_AF_RXRPC` is not set, and no such module is loaded.

### Its VEX statement

| field | value |
|---|---|
| status | `not_affected` |
| justification | `vulnerable_code_not_present` |
| component | `pkg:generic/linux@4.14.207-10.22.03` |
| impact | The affected code came with Linux 5.3. The coprocessor's Linux, 4.14.207-10.22.03 as read on the XGS 3300 and the XGS 136, is older, and is built without RxRPC: CONFIG_AF_RXRPC is not set. OPNsense runs on FreeBSD, which has no RxRPC. |

## CVE-2026-46300

Published 2026-05-23 by the Linux kernel's own CNA, scored 7.8 high
(`CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H`):
[its record](https://www.cve.org/CVERecord?id=CVE-2026-46300), and the fix, *net: skbuff: preserve
shared-frag marker during coalescing*. Called Fragnesia, and of the same kind as the two above: where the
kernel joins two parts of a TCP stream it loses the mark that says their pages are shared, and ESP, which
looks at that mark, decrypts in place over the pages of a file that a local user may only read. Affected
from Linux 3.9 until 5.10.257, 5.15.208, 6.1.174, 6.6.141, 6.12.91, 6.18.33 and 7.0.10; it names no fixed
4.14.

### Which part runs Linux

| part | kernel | affected code | reachable |
|---|---|---|---|
| Firewall, OPNsense | FreeBSD | no - the fault is in Linux | - |
| Coprocessor, XGS 3300 and XGS 136 | Linux `4.14.207-10.22.03` on both, as the appliance ships it | the joining, which is part of every Linux of that age; not ESP, where the harm is done | - |

Read again on 2026-12-27 on both: `CONFIG_INET_ESP` and `CONFIG_INET6_ESP` are not set. As
[above](#cve-2026-43284), no process there runs as anybody but root.

### Its VEX statement

| field | value |
|---|---|
| status | `not_affected` |
| justification | `vulnerable_code_not_in_execute_path` |
| component | `pkg:generic/linux@4.14.207-10.22.03` |
| impact | The fault loses a mark that ESP, in Linux's own IPsec, relies on before it decrypts in place. The coprocessor's Linux, 4.14.207-10.22.03 as read on the XGS 3300 and the XGS 136, is built without ESP: CONFIG_INET_ESP and CONFIG_INET6_ESP are not set. OPNsense runs on FreeBSD, whose network code is other code. |
