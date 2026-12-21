# Project

**os-xgs-npu** is one person's project, worked on in the open: two FreeBSD kernel modules, `npuep`
for the ARMADA coprocessor and `octep` for the OCTEON TX, and the OPNsense plugin around them. The
plugins beside it are each in a repository of their own, and each installs on its own.

<div class="grid cards" markdown>

-   :material-chip: **[os-xgs-npu](https://github.com/AbdelmonemAwad/os-xgs-npu)**

    ---

    The drivers and the plugin: the front ports, flow and IPsec offload, the XGS section of the
    menu, updates and problem reports.

-   :material-package-variant: **[xgs-image-builder](https://github.com/AbdelmonemAwad/xgs-image-builder)**

    ---

    An OPNsense image for a Sophos XGS with the drivers and the plugins [its page lists](/build/#inside)
    inside: ready to download with ~~each release~~ each main release, or built on GitHub from
    [a form](/build/). The other plugins below install on their own.

-   :material-fan: **[os-fanctl](/plugins/os-fanctl/)**

    ---

    Fan control from the temperatures the kernel already publishes, every fan handed back to the
    hardware if anything goes wrong.

-   :material-monitor-dashboard: **[os-frontpanel](/plugins/os-frontpanel/)**

    ---

    The firewall's own information on the LCD in the front of the appliance, and the keys beside it
    given something to do.

-   :material-heart-pulse: **[os-linkhealth](/plugins/os-linkhealth/)**

    ---

    Every physical port watched, and the cable or transceiver going bad named the way the chassis
    names it.

-   :material-email-newsletter: **[os-netreport](/plugins/os-netreport/)**

    ---

    A readable summary of the network by mail on a schedule, in Arabic or English.

-   :material-palette: **[os-theme-xgs](/plugins/os-theme-xgs/)**

    ---

    XGS Silicon, a theme for the web GUI in light, dark and one that follows the browser.

-   :material-translate: **[opnsense-arabic](/plugins/opnsense-arabic/)** and **[opnsense-rtl](/plugins/opnsense-rtl/)**

    ---

    A complete Arabic translation of the OPNsense web interface, and the page laid out right to
    left to read it in.

-   :material-timer-refresh: **[os-watchdog](/plugins/os-watchdog/)**

    ---

    The host's hardware watchdog armed, so a host that stops is reset by its own hardware, and the
    chipset read for why it last reset. It stands aside where os-xgs-npu arms the watchdog.

-   :material-cog-sync: **[os-kernelfollow](/plugins/os-kernelfollow/)**

    ---

    Every out-of-tree kernel module registered with it rebuilt for the kernel the next boot takes,
    before that boot.

-   :material-playlist-remove: **[os-blocklists](/plugins/os-blocklists/)**

    ---

    Address, DNS, country and JA4 block lists in one page; on a Sophos XGS a connection it cuts is
    taken out of the coprocessor too.

-   :material-lan-disconnect: **[os-portguard](/plugins/os-portguard/)**

    ---

    Devices blocked at the firewall by their MAC address, and the devices it has seen in the last
    day listed beside them.

-   :material-shield-key: **[os-fallbackcrypto](/plugins/os-fallbackcrypto/)**

    ---

    Which of the kernel's crypto drivers encrypts the IPsec tunnels the host carries itself:
    AES-NI, OpenSSL's, or both.

-   :material-sort-variant: **[os-trafficpriority](/plugins/os-trafficpriority/)**

    ---

    Priority for chosen traffic - voice, games, the firewall's own management - marked with a DSCP
    by pf and, on an XGS 3300, given a queue of its own in the switch.

-   :material-shape-outline: **[os-appcontrol](/plugins/os-appcontrol/)**

    ---

    Names each connection's application with nDPI and acts on it: pf tables for rules and gateways,
    blocking, and Suricata rules.

-   :material-badge-account-horizontal-outline: **[os-useridentity](/plugins/os-useridentity/)**

    ---

    Who is behind an address: logons from the domain controllers, RADIUS accounting and the captive
    portal, kept as pf tables per group and per user.

-   :material-timer-sand: **[os-quota](/plugins/os-quota/)**

    ---

    Time and volume quotas per host, user or group, counted from pf with what the coprocessor
    forwards, and a block at the limit.

-   :material-wall-fire: **[os-modsecurity](/plugins/os-modsecurity/)**

    ---

    A web application firewall in front of the sites published through the firewall: Apache with
    ModSecurity and the OWASP Core Rule Set.

-   :material-clipboard-check-outline: **[os-configaudit](/plugins/os-configaudit/)**

    ---

    A checklist run against the firewall's configuration - rules, NAT, administration, passwords -
    with a score and a link to the page that fixes each finding.

-   :material-account-group: **[os-whoisonline](/plugins/os-whoisonline/)**

    ---

    One table of everyone connected: captive portal, OpenVPN, IPsec and WireGuard sessions side by
    side.

-   :material-file-cancel-outline: **[os-filetypes](/plugins/os-filetypes/)**

    ---

    A policy for file types - allowed, logged or blocked by type - written as Suricata rules for
    OPNsense's Intrusion Detection.

-   :material-wifi-cog: **[os-hotspotpolicy](/plugins/os-hotspotpolicy/)**

    ---

    One policy for each captive portal zone: where its logged-in clients may go, how fast each may
    download and upload, and whether Suricata inspects them.

-   :material-broadcast: **[os-pimd](/plugins/os-pimd/)**

    ---

    A page for pimd, the PIM-SM multicast router, for networks that need multicast routing beyond an
    IGMP proxy.

-   :material-chart-timeline-variant: **[os-sflow](/plugins/os-sflow/)**

    ---

    The interfaces' counters sent to up to two collectors as sFlow version 5 counter samples, with
    what the coprocessor forwards counted in.

-   :material-remote-desktop: **[os-clientless](/plugins/os-clientless/)**

    ---

    The members of one OPNsense group signed in to Apache Guacamole from a browser, with nothing to
    install, by the firewall's own authentication servers.

-   :material-access-point-network: **[os-openwisp](/plugins/os-openwisp/)**

    ---

    The access points of an OpenWISP server run elsewhere - their health, their configuration's
    state and their Wi-Fi clients - shown in OPNsense.

</div>

## How it is run

- **Every change is a pull request**, and the checks - syntax, nothing private, the pages' links -
  run on each. The drivers are tested on the appliances: no runner on GitHub has a coprocessor.
  Their modules are built on GitHub for every kernel of 26.7 into a signed library, and on the
  appliance by its own compiler, with every warning fatal, when the library has none for its kernel.
- **Every figure is measured and photographed**, on a page that says how it was taken and on which
  build of the module. A claim found wrong is struck through where it stands, not deleted.
- **Releases are small and frequent**: the [changelog](../../../CHANGELOG.md) is written from the commits,
  and an appliance updates from its own Updates page.
- **Problems are reported by the appliances themselves**, when their owners allow it, without
  addresses or serials - [what is sent](../../../docs/problem-reports.md).
- **What is found in FreeBSD goes back to FreeBSD**, as a change of its own: libpfctl reports the errors
  of `PFNL_CMD_GET_STATUS` ([freebsd/freebsd-src#2653](https://github.com/freebsd/freebsd-src/pull/2653)),
  in FreeBSD's main branch since 2026-12-21 as
  [`cf585c5a7cb3`](https://github.com/freebsd/freebsd-src/commit/cf585c5a7cb3).

The pages in this section are the repository's own: [contributing](../../../CONTRIBUTING.md),
[the design](../../../DESIGN.md), [releasing](../../../RELEASING.md), [security](../../../SECURITY.md) and the
[code of conduct](../../../CODE_OF_CONDUCT.md).
