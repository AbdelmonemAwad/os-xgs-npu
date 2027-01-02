<!-- reviewed: 2026-12-10 -->
# The assurance case

What the security of this project rests on, and where it stops: what a user can and cannot expect of
it, what it protects and from whom, where it can be attacked, which issues matter most and what is done
about each, where its parts meet and what crosses each boundary, how the design follows secure design
principles, and which common weaknesses are countered. Every claim below names
the file, the workflow or the measured page it rests on. Where something is not countered, or not
measured, this page says so; the project records only what has been run
([CONTRIBUTING.md](../CONTRIBUTING.md#house-rules-and-the-reasons)).

It covers what this repository ships: the kernel modules (`npuep` for the ARMADA family, `octep` for the
OCTEON TX, and `fchemmc`, the eMMC driver of the XGS 87), the OPNsense plugin with its pages, its
configd actions, its updater and its problem reporter, and the relay that files the reports. OPNsense,
FreeBSD and the coprocessor's own software are other people's code: a published vulnerability in them
is checked against the appliances in [advisories.md](advisories.md).

How to report a vulnerability is in [SECURITY.md](../SECURITY.md); how the project is run, in
[GOVERNANCE.md](../GOVERNANCE.md).

Reviewed: (pending the developer's review)

## What you can expect, and what you cannot

You can expect:

1. **The firewall's rules decide.** A connection goes to the coprocessor's hardware only after pf has
   passed it, and a reload of the rules takes every connection out of hardware before the new rules
   load. With XGS: Settings "Accelerate connections automatically" off, the host carries every frame.
2. **Only what is signed with the project's release key is installed** through XGS: Updates on its
   default channel, releases - the project's releases and the plugins' - and a module is taken from
   the module library only as signed.
3. **Nothing leaves the appliance for the project unless its owner chooses**, and what leaves is shown
   first and cleaned of addresses, MAC addresses, serial numbers, host names and keys.
4. **A privilege granted in the web GUI is kept**: one of this plugin's read-only privileges reaches no
   request that saves.
5. **A frame from the network that crashes or hangs a driver is treated as a vulnerability**, not only
   as a bug ([SECURITY.md](../SECURITY.md#worth-knowing-before-you-report)).

You cannot expect:

- **Protection from the coprocessor itself.** It is trusted (boundary 2 below).
- **The Intrusion Detection on every frame** of a connection the coprocessor carries: Suricata sees how
  it starts - in IPS mode with "Inspect, then hardware" on, its first megabyte - and sees every frame
  only with "Accelerate connections automatically" off (boundary 1).
- **A signature check on the `main` channel**, on a test machine that follows a branch, or on an
  install made by hand from a clone (boundary 3).
- **Protection from someone who holds the appliance**, its consoles or an administrator's login: they
  are trusted, as in OPNsense itself.
- **A warranty.** The README's "Your appliance, your decision" holds for security too.

## The parts and where they meet

On these appliances one box holds two computers. The **coprocessor** owns the front ports and runs its
own Linux and fast path, from the appliance's last vendor install; it forwards in hardware the
connections the host hands it, and its engine can carry IPsec. The **host** runs OPNsense: FreeBSD's
kernel with this project's driver and pf, and in userland OPNsense's web GUI and configd, which runs the
plugin's scripts as root. The two meet across PCIe ([DESIGN.md](../DESIGN.md#the-shape-of-the-machine),
[guide/how-it-works.md](guide/how-it-works.md)). On models that have one, the host also has a
management port of its own.

```
  any network
      |
     [1]  the network to the firewall
      |
  +---+-------------------------------+            +------------------------------------+
  | coprocessor                       |    [2]     | host                               |
  | the front ports; its own Linux,   |<== PCIe ==>| kernel: npuep or octep, and pf     |
  | fast path and IPsec engine        |    DMA     | userland: OPNsense's web GUI,      |
  +-----------------------------------+            | configd and the plugin's scripts   |
                                                   +----+-------------+-------------+---+
                                                        |             |             |
                                                     [3] [4]         [5]           [6]
                                                        |             |             |
                                          updates, plugins,    a browser or   the relay, and
                                          the module library   an API client  GitHub issues

  [7]  the repository, its checks and its releases: how the code reaches all of the above
```

## The threat model

**What is protected**, in order: the firewall's decisions - that pf's rules, and only they, decide what
passes; the host's kernel, whose crash takes the network down with it; the code an appliance runs - the
releases, the plugins and the modules; the owner's privacy - the addresses, serial numbers and names of
the appliance and its networks; and the release key, whose private half signs all of it.

**Who might attack, and how:**

| who | how | where it is met |
|---|---|---|
| anyone on a network the appliance touches | frames built to crash or hang a driver, or to get past pf through the hardware path | [1] |
| anyone between the appliance and GitHub or npuforge.org, or holding npuforge.org | a release, a plugin or a module of their own, or an older release, offered for install | [3], [4] |
| a user of the web GUI with a limited privilege | a change, or a command, they were not given | [5] |
| whoever reads the public issues | the owner's addresses and names in a report | [6] |
| a contributor, or a dependency of the workflows | code that should not be merged, or a workflow that does more than it should | [7] |

**Out of scope**, because nothing here could hold against them: an administrator of the appliance, who
holds root through OPNsense; physical access - the consoles, the USB bridge that resets the coprocessor,
the disk; a coprocessor whose software has been taken over (boundary 2); and OPNsense's and FreeBSD's
own code, which their projects look after.

## The attack surface

Where someone who wants to do harm can reach the project's code, and what they could try there. The
last column names the boundary below that answers it.

| entry point | who can reach it | what they could try | where it is met |
|---|---|---|---|
| the front ports | anyone on a network the appliance touches | a frame built to crash or hang a driver; a connection kept in hardware after the rules stop allowing it; traffic that runs in hardware before Suricata has seen it; a flood that fills the coprocessor's connection table; the coprocessor's own software, which every frame reaches first | [1], and [advisories.md](advisories.md) for the coprocessor's software |
| PCIe, the management link and the coprocessor's console | the coprocessor's software alone | host memory written by DMA; answers that send a driver past its tables; the host reached over the management link | [2] |
| the downloads: GitHub's releases and API, npuforge.org's copy of it, the module library | anyone between the appliance and them, or holding npuforge.org or the repositories' administration | a release, a plugin or a module of their own, or an older release, offered for install; an archive changed after signing; an archive whose members climb out of its directory; on the `main` channel, a commit | [3], [4] |
| the web GUI and its API | a user with a limited privilege; another site, through an administrator's browser | a save or an action the privilege does not reach; a value that runs as a command in a configd action, as root; script shown back in a page; a request sent from another site | [5] |
| the relay's address on the internet, and the public issues | anyone | made-up reports filling the issues; the relay's limits spent so that a real report waits; its key; an owner's addresses and names read from a report | [6] |
| npuforge.org's Worker, under `/api/` | anyone | messages and build requests sent to spend the project's mail or GitHub's runners | Turnstile, the forms' rules and three builds a day for each visitor ([website/README.md](../website/README.md)); what it says cannot choose what an appliance installs ([3]) |
| pull requests, and the Actions the workflows run | anyone with a GitHub account; an Action's owner | code merged that should not be; a workflow made to write, or to leak a token; an Action whose tag is moved | [7] |
| the release key | whoever could reach where it is kept | a release signed in the project's name | kept as an encrypted CI secret, never in a repository ([3]) |

## The security assessment

The issues judged most likely, and those that would do the most harm, with what is done about each and
what is still open, as of 2026-12-10. "Likely" here means it has happened, or that it rests on code
that changes often; the evidence for each is under the boundary named.

| issue | how likely | the harm | what is done | what is still open |
|---|---|---|---|---|
| 1. A driver fault crashes or hangs the host: a race, a use after free, a frame or an answer it does not expect | likely: the drivers are new kernel code, and the soak found one reading a pf state pf was freeing, fixed in 0.2.0-alpha.3.1 | the network goes down with the host | indices bounded and frames parsed only as far as their length; the unload guard; the soak before a change to the connection path; CodeQL; every warning fatal; a module the new kernel refuses at boot sends the next boot to the kernel before it | no fuzzing, and no malformed frames sent at the ports; CodeQL reads the drivers without a build ([1], [2], [4]) |
| 2. An owner's addresses or names reach a public issue through the problem reporter | has happened three times ([#844](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/844), [#1246](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1246), [#1285](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1285)) | the owner's privacy | manual sending by default; View; the appliance's cleaner and the relay's; each form found added, with its test | a form neither cleaner knows would pass ([6]) |
| 3. Traffic runs without the inspection the owner expects | by design in IDS mode, or with "Inspect, then hardware" off; and when Suricata stops where "Drop when the inspection stops" is off | an attack Suricata would have blocked gets through | "Inspect, then hardware" and "Drop when the inspection stops" on in a new install since 2026-11-14; XGS: Overview and Settings say while Suricata sees only how connections start | an appliance installed before passes frames uninspected when Suricata stops, until its owner turns the drop on; a connection that begins while Suricata is not reading crosses the host uninspected until it reads again; past a connection's first megabyte, only the rules decide ([1]) |
| 4. The hardware keeps carrying a connection the rules no longer allow | possible at every reload of the rules | traffic pf would block passes | pf asked before a connection goes to hardware; the revision barrier, measured on both families; the driver's sweep removes a state pf removed | what [octep/ruleset-reload.md](octep/ruleset-reload.md#i-still-open) lists as still open ([1]) |
| 5. An update, a plugin or a module that is not the project's is installed | not seen; it would need the release key, or an appliance on the `main` channel and a commit on `main` | code of someone else's choosing runs as root on every appliance that takes it | signatures, digests and sizes checked; no older release offered; the key kept as an encrypted CI secret, never in a repository; this repository's CI never signs | the `main` channel, a branch and a hand install are not signed; a module is as sound as the runner that built it ([3], [4]) |
| 6. A value from the web GUI runs as a command, or a page runs script it was sent | not seen for a command; the pages' escaping has been corrected before ([#923](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/923), [#1099](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1099)) | root on the appliance, or an administrator's session | a fixed pattern on every value a configd action takes; free text in base64; POST only for what changes; the read-only privileges held by tests | no check for cross-site scripting; CodeQL does not read the PHP; cross-site requests not tested ([5]) |
| 7. The coprocessor turns hostile | not seen; its software would have to be taken over | the host taken over through DMA | published vulnerabilities in its software checked in [advisories.md](advisories.md); the management link admits only ICMP and the coprocessor's SSH, to this host | no IOMMU, so nothing limits what it writes ([2]) |
| 8. A pull request or an Action does what it should not | possible: anyone can open a pull request | a change merged that should not be, or a token leaked | the required checks; a first pull request's checks wait for the developer; each workflow's token limited at its top, and a job that writes more asks in that job alone; no `pull_request_target`; the developer merges by hand; signing outside this repository's CI | the Actions are named by tag, not by commit ([7]) |

## The trust boundaries

### [1] The network to the firewall

**What crosses.** Every frame on a front port reaches the coprocessor first. Its fast path either
forwards a connection in hardware, or hands the frame to the host over PCIe, where the driver gives it
to FreeBSD's stack and pf.

**What holds it:**

- **pf decides first.** The flow maker hands a connection to the coprocessor only after its first data
  ([guide/limitations.md](guide/limitations.md#suricata-sees-how-a-connection-starts-not-all-of-it)),
  and each driver looks the connection's state up in pf and asks whether it may go to hardware
  (`contrib/npuep/npupf.c`, `contrib/octep/octep_pf.c`; [RELEASING.md](../RELEASING.md#what-keeps-a-fault-from-coming-back)).
  A state pf removes is taken out of hardware by the driver's sweep
  ([octep/ruleset-reload.md](octep/ruleset-reload.md#h-the-question-that-decided-it-answered)).
- **A reload of the rules empties the hardware table before the new rules load.** The plugin's firewall
  hook, `xgs_firewall()` in [xgs.inc](../src/etc/inc/plugins.inc.d/xgs.inc), runs in
  `filter_configure_sync()`, which every one of OPNsense's reload paths passes through, and before
  `pfctl` loads the new rules. Measured as a barrier on the XGS 3300 - hardware forwarding stopped
  completely after the bump ([octep/ruleset-reload.md](octep/ruleset-reload.md#h-the-question-that-decided-it-answered)) -
  and on the XGS 136 a reload through OPNsense raised the revision and the table was made again under it
  ([the finding](findings/the-revision-barrier-on-the-armada.md)).
  An alias change reaches pf without a reload, and pf keeps its established states then; so does the
  hardware, so the offload is not more permissive than the filter it mirrors (the same page).
- **Inspection before hardware.** In IPS mode with XGS: Settings "Inspect, then hardware" on - on in a
  new install since 2026-11-14 - each new connection goes through Suricata first, which sees its first
  megabyte, its own default stream depth, and drops what its rules block; the hardware carries the rest.
  Measured on both families: a blocked stream stayed blocked
  ([measurements/inspect-2026-10-23.md](measurements/inspect-2026-10-23.md)).
- **The receive paths check what they read.** A frame is parsed only as far as its length allows, and
  one too short to hold a frame, or with a port tag no front port has, is counted and dropped, not
  delivered (`contrib/npuep/npugiu.c`, `contrib/octep/octep_dp.c`).
- **The connection path is soaked before a change to it is merged**: 30 minutes or more of connections
  opened and closed without a pause, on a lab appliance of each family the change touches, and
  [tools/check-soak-record.py](../tools/check-soak-record.py) refuses the pull request without a passed
  record ([RELEASING.md](../RELEASING.md#what-keeps-a-fault-from-coming-back)). The soak is what found
  that a driver could read a pf state pf was freeing, fixed in 0.2.0-alpha.3.1
  ([#1289](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1289), [CHANGELOG.md](../CHANGELOG.md)).

**What does not hold, or is not measured:**

- In IDS mode, or in IPS mode with "Inspect, then hardware" off, Suricata sees only how a connection
  starts ([measurements/ids-note-2026-10-24.md](measurements/ids-note-2026-10-24.md)); XGS: Overview
  and XGS: Settings say so while it is the case.
- When Suricata stops while "Inspect, then hardware" is on, each driver's own default hands the frames
  back and lets the connection run in hardware uninspected. "Drop when the inspection stops" drops them
  instead ([failclose.py](../src/opnsense/scripts/xgs/failclose.py)); it is on in a new install since
  2026-11-14, and off on an appliance installed before unless its owner turns it on.
- With that drop on, a connection that begins while Suricata is not reading - at every boot until it has
  started, at every restart of it - is carried by the host, uninspected, and goes into hardware through
  the inspection once Suricata reads again. Up to v0.2.0-alpha.5 it went into hardware at once and was
  never inspected ([#1470](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1470),
  [measured](measurements/inspect-2026-10-23.md#while-nothing-reads-oxips0)).
- No test sends malformed frames at the front ports, and the receive paths are not fuzzed.
- A flood that fills the coprocessor's connection table is not measured beyond the soak's load.
- What the barrier has not been measured for is listed under "Still open" in
  [octep/ruleset-reload.md](octep/ruleset-reload.md#i-still-open).

### [2] The host and the coprocessor, across PCIe

**What crosses.** The host reads the coprocessor's tables, ring indices and answers out of its PCIe
windows, and writes commands and doorbells into them; the coprocessor writes received frames and
completions into host memory by DMA. An IPsec association offloaded to the engine is installed on the
coprocessor, keys and all ([octep/ipsec-offload-surface.md](octep/ipsec-offload-surface.md)). Beside
PCIe, a management link - Ethernet over PCIe - carries SSH from the host to the coprocessor, the host's
third UART is the coprocessor's console, and on the ARMADA family a USB-to-SPI bridge holds its reset
line.

**What is assumed.** The coprocessor is trusted not to be hostile. It is a PCIe bus master, and nothing
in this project limits which host memory it can write: no IOMMU is set up (whether one would work is
still open in [npuep/mvmgmt.md](npuep/mvmgmt.md#still-open)). A coprocessor whose software has been
taken over is a host taken over. That software is the vendor's, from the appliance's last vendor install,
and this project does not replace it; published vulnerabilities in it are checked in
[advisories.md](advisories.md).

**What holds it against faults** - a coprocessor that resets, stalls or answers wrongly:

- Every ring index the coprocessor publishes is bounded before it is used, and one out of range stops
  the datapath rather than being clamped (`idx_remote()` in `contrib/npuep/npugiu.c`).
- The driver asks config space whether the device answers before it reads any memory, so a coprocessor
  still in reset cannot hang the host; and an entry of the facility table not yet written is not read as
  a real one ([DESIGN.md](../DESIGN.md#five-limits-that-are-properties-of-the-hardware)).
- At shutdown the driver clears bus mastering, so the coprocessor stops writing into memory the next
  kernel will hand to something else ([DESIGN.md](../DESIGN.md#shutdown-is-not-detach)).
- Nothing frees memory a receive servicer still uses, and a driver an IPsec association points into
  refuses to unload: [tools/test-unload-guard.py](../tools/test-unload-guard.py) in every pull request,
  `__result_use_check` on what may refuse, and the lab scripts `contrib/octep/test-detach-refusal.sh`,
  `contrib/octep/test-stop-writes.sh` and `contrib/npuep/test-unload-refusal.sh`, measured in
  [measurements/unload-refusal-136-2026-11-28.md](measurements/unload-refusal-136-2026-11-28.md).
- The management link is an OPNsense interface. The plugin's firewall hook admits on it only ICMP and
  the coprocessor's SSH, from the coprocessor to this host alone, and nothing is forwarded
  ([npuep/mvmgmt-in-opnsense.md](npuep/mvmgmt-in-opnsense.md),
  [mgmt-link.sh](../src/opnsense/scripts/npuctl/mgmt-link.sh)).

**What does not hold:** a hostile coprocessor, for the reason above; and the keys of an offloaded IPsec
association are on the coprocessor for as long as it holds the association.

### [3] The update channel, and the release signature check

**What crosses.** XGS: Updates reads each release's three files from GitHub - the archive, its
manifest `release.json`, and the manifest's Ed25519 signature - and asks GitHub's API, or npuforge.org's
copy of it, for what the page shows beside them. The plugins come the same way from their own
repositories.

**What holds it** ([update.py](../src/opnsense/scripts/xgs/update.py), SIGNED RELEASES):

- A release is offered only when its manifest's signature verifies with a public key the appliance
  holds, in [release-keys](../src/opnsense/scripts/xgs/release-keys/); one not signed yet is not
  offered.
- It is installed only when the archive's SHA-256 and size are the ones signed; the manifest is read and
  verified again at the install, and the commit it names is confirmed with GitHub.
- A release dated before what is installed is not offered, so an appliance cannot be taken back to an
  older release.
- So neither GitHub's API nor npuforge.org's copy of it chooses what is installed: a copy that is down,
  wrong or in other hands can no longer pick a commit.
- The archive is unpacked only under its one top directory, and no member with `..` is taken.
- The private half of the key is kept as an encrypted CI secret, never in a repository, and this
  repository's CI never signs. A release is signed by the private signing CI or on a private machine,
  its signature checked there before it goes up, and published only once signed; a published release
  cannot be changed. A new key is added only in a release signed with a key the appliances already
  hold ([RELEASING.md](../RELEASING.md#how), step 5).
- A plugin is updated by its own `self-update.py`, and installed by
  [plugins.py](../src/opnsense/scripts/xgs/plugins.py), only as signed with the same keys; from a signed
  archive the install takes the plugin's `self-update.py` and the keys beside it, nothing else and
  nowhere else.
- An image carries a statement GitHub signs of where it was built
  ([SECURITY.md](../SECURITY.md#checking-what-you-download)).

**Evidence.** [tools/test-update.py](../tools/test-update.py), in every pull request, with a key made for
the test: a signed release offered; one not signed, one signed with a key the appliance does not hold,
one whose manifest was changed after signing or has one byte added, and one whose files are another
release's, all refused; an older release not taken back. [tools/test-plugin-install.py](../tools/test-plugin-install.py)
does the same for the plugins. Every release since 0.1.0-alpha.15 is signed.

**What does not hold:**

- The `main` channel - the owner's choice on XGS: Updates, for what is merged before it is released -
  and a test machine following a branch install the newest commit whose checks passed, from GitHub's
  API. They are not signed, and rest on GitHub and HTTPS alone.
- An install by hand from a clone ([README.md](../README.md#-for-experts---files-directly)) is what was
  cloned.
- An appliance on 0.1.0-alpha.14 or earlier checks no signature until it has updated once.

### [4] The module library

**What crosses.** A kernel module, built on GitHub for the appliance's kernel, taken instead of building
one on the appliance ([CONTRIBUTING.md](../CONTRIBUTING.md#the-one-thing-to-understand-first)).

**What holds it.** [kernel-modules.yml](../.github/workflows/kernel-modules.yml) builds `npuep`, `octep`
and `fchemmc` for every kernel of OPNsense 26.7 from the driver sources of the newest published release,
stamps each with its kernel's version line, and reads the stamp back; before it packs one it asks
whether that kernel would load it, every symbol the module needs being in the kernel or in a module it
declares ([tools/module-symbols.sh](../tools/module-symbols.sh)); the list, `modules.json`, is
signed with the release key as a release is. The appliance's
[fetch-prebuilt.py](../src/opnsense/scripts/octep/fetch-prebuilt.py) takes a module only when the
list's signature, the archive's size and SHA-256, its members - the three modules and their stamps,
nothing else - the digest of the driver sources installed on the appliance and every stamp all check.
Anything else, and the appliance builds the module itself, with every warning fatal.
[install/verify.sh](../install/verify.sh) compares the stamp with the running kernel, because a module
built for another kernel loads without complaint ([DESIGN.md](../DESIGN.md#a-mismatch-does-not-announce-itself));
and since 0.2.0-alpha.3 a module the new kernel refuses at boot sends the next boot to the kernel
before it.

**Evidence.** Tried on the second XGS 3300 for 0.2.0-alpha.3: a library signed with a test key was
refused with the release keys alone and with its signature changed by one byte, and with the test key
trusted, of two entries for the kernel the one built from the installed sources was taken
([CHANGELOG.md](../CHANGELOG.md), 0.2.0-alpha.3). [tools/test-fetch-prebuilt.py](../tools/test-fetch-prebuilt.py)
tests each refusal. [reproduce.yml](../.github/workflows/reproduce.yml) builds the newest library's
kernels again in the same FreeBSD VM, weekly and at every publication, and compares each with its
published archive; the published `fchemmc.ko` came out the same in two libraries built two days apart
([reproducible-build.md](reproducible-build.md)).

**What does not hold, or is not measured:** ~~`checks.yml` does not run `tools/test-fetch-prebuilt.py` yet;~~
`checks.yml` runs `tools/test-fetch-prebuilt.py` since 2026-12-11, and `tools/run-tests.py --orphans`
fails a test that no step runs ([testing.md](testing.md));
the signature says the list was signed by the project's signing, not what GitHub's runner did while it
built, so the modules are as sound as the runner and the OPNsense sources it fetched - a rebuild checks
that member for member only, as the libraries published so far are not in the fixed form, and no one
has built them outside GitHub yet ([reproducible-build.md](reproducible-build.md#what-does-not-hold-yet)); the appliance does
not check the archives' build provenance; and the library's path for a system on eMMC was not tried
before 0.2.0-alpha.3.

### [5] The web GUI and configd

**What crosses.** Requests from a browser or an API client reach the plugin's controllers under
`src/opnsense/mvc/app/controllers/OPNsense/XGS`, which save settings and run configd actions; configd
runs the plugin's scripts as root ([actions_xgs.conf](../src/opnsense/service/conf/actions.d/actions_xgs.conf)).

**What is assumed.** The login, the sessions and the web server are OPNsense's, and an administrator with
every privilege is trusted completely, as in OPNsense.

**What holds it:**

- **Privileges.** The plugin's privileges are in
  [ACL.xml](../src/opnsense/mvc/app/models/OPNsense/XGS/ACL/ACL.xml): the reading pages share one,
  Settings and Updates have one each, and the Problem Reports privilege reaches only the reporting
  settings. [tools/test-readonly-acl.py](../tools/test-readonly-acl.py) holds each read-only privilege to
  the requests its page reads with and none that saves, and
  [tools/test-readonly-saves.py](../tools/test-readonly-saves.py) holds every action that saves to
  refusing a user with OPNsense's read-only privilege first.
- **Settings are checked when saved.** They go through the plugin's model,
  [XGS.xml](../src/opnsense/mvc/app/models/OPNsense/XGS/XGS.xml): booleans, options, integers with their
  bounds, and a pattern on every text field a page sets.
- **Nothing reaches a command line unchecked.** The configd actions that take a value get it only after
  its controller has matched it against a fixed pattern: a report by sixteen hex digits, a plugin by its
  name's form, the update channel as `releases` or `main`, a PoE port by its number, a connection by its
  index and revision, and the address and count of a ping, which
  [mgmt-link.sh](../src/opnsense/scripts/npuctl/mgmt-link.sh) checks again. Each of them that changes
  something takes its request by POST only. A report written by hand goes to the script in base64, so
  no character of it is read by a shell.

**What does not hold, or is not checked:**

- The pages put most of what they read into the page as text, but some build it as markup, and no check
  holds a page to escaping what it shows. Cross-site scripting is not claimed as countered.
- CodeQL does not read the PHP: [codeql.yml](../.github/workflows/codeql.yml) reads the C, the Python, the
  JavaScript and the workflows. The controllers' checks are held by review.
- What OPNsense's web GUI does against cross-site requests applies to these pages as to its own; this
  project has not tested it.

### [6] The problem reporter

**What crosses.** A report of a fault, written on the appliance, sent to the project's relay, which
files it as a public GitHub issue, or in a private repository when it comes from OPNsense's Business
Edition ([problem-reports.md](problem-reports.md)); and, with the owner's consent, a daily count of the
appliance.

**What holds it:**

- **The owner decides.** Reports are manual by default: each waits on XGS: Problem Reports until its
  Send is pressed. Automatic sending and the count are on only when the owner turns them on, and an
  appliance updated from a release that sent automatically was turned back to manual.
- **What is sent is shown first.** View shows the text exactly as it will be sent.
- **It is cleaned twice.** On the appliance, before a report is even stored: IPv4 and IPv6 addresses
  (but loopback, unspecified and link-local ones that are not made from a MAC address), MAC addresses,
  e-mail addresses, serial numbers and UUIDs, the host id FreeBSD makes of the board's UUID, the host and
  domain names, keys (a business edition's subscription among them), key fingerprints and long runs of hex
  digits. The appliance is named by a
  hash of its board's serial and UUID that cannot be turned back into either. The relay takes the
  addresses, and such a key in an address or behind the word "subscription", out once more before
  anything is written to GitHub (`scrub()` in [relay/worker.js](../relay/worker.js),
  [relay/README.md](../relay/README.md)).
- **The relay alone holds a key**, a GitHub App's that can only read and write issues, so no key is on
  an appliance. A contact address the owner gives is kept apart from the issue, never in it, and the
  sending address is kept two days, for the limits and nothing else.
- **Limits** hold each appliance to five new reports and twenty repeats a day, though the owner's own
  Send is never refused, and the relay to twenty an appliance, sixty a sending address and five hundred
  in all, of at most 64 KiB each.
- **The support bundle is never sent.** It is made on the spot and handed to the browser, through the
  same cleaner, and reads nothing from `/conf` but the two names the cleaner removes; a configuration
  backup, which holds keys and passwords, is never in it.

**Evidence.** [tools/test-reporter.py](../tools/test-reporter.py) and `node relay/test.mjs`, in every pull
request. A support bundle made on the XGS 3300 on 2026-10-17 was searched for the lab's addresses, any
MAC address and the modules' serial numbers, and none was found ([problem-reports.md](problem-reports.md#the-support-bundle)).

**What does not hold.** The cleaner works by the forms it knows, and it has let a new form through
before: an IPv6 link-local address made from a MAC address
([#844](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/844)), an IPv6 address after a colon, which
reached an issue's title ([#1246](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1246)), and two
forms of MAC address ([#1285](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1285)). Each was fixed,
and the relay's second cleaning since 2026-12-02 was the answer to the second; a form neither knows
would still pass. Anything the reporter sends that names the machine or its networks is a privacy
defect to report privately ([SECURITY.md](../SECURITY.md#worth-knowing-before-you-report)).

### [7] The repository, its checks and its releases

**What holds it:**

- Every change goes through a pull request whose required checks must pass, and a pull request that
  brings a new security alert of high severity or above, or a new error, cannot be merged. Commits are
  signed. The developer merges by hand ([GOVERNANCE.md](../GOVERNANCE.md)). Until a contributor's first
  pull request is merged, its checks wait for the developer to let them run.
- Every workflow sets its token's permissions at its top - to read, and to write issues in the few that
  keep one open - and a job that has to write more - a release, a label, a finding - asks for it in that
  job alone. No workflow runs on `pull_request_target`.
- Secret scanning refuses a push that carries a credential, Dependabot keeps the Actions current, and the
  OpenSSF Scorecard grades the repository weekly and at every change to `main`
  ([SECURITY.md](../SECURITY.md#how-the-repository-is-kept)).
- Dependency review refuses a pull request that brings in a dependency with a known vulnerability, or
  one whose licence is off the project's list, and a release waits while a Dependabot alert past the
  policy's threshold is open and not recorded ([dependency-policy.md](dependency-policy.md)).
- [tools/check-private-data.py](../tools/check-private-data.py) refuses, in every pull request, a
  private address outside the ranges kept for documentation, a real MAC address, a private key, a
  GitHub token and a password written into a file.
- Every release carries a software bill of materials (SPDX 2.3), made by
  [release.yml](../.github/workflows/release.yml) from `git archive` of the tag's commit and read back
  against it before the tag is pushed: every file with its digests, the plugin, each module with the
  sources it is built from, the compiled switch tool, and what the release was last verified against.
  Every pull request makes one from its own tree and reads it back
  ([tools/sbom.py](../tools/sbom.py), [RELEASING.md](../RELEASING.md#the-bill-of-materials)).

**What does not hold:** the workflows name the Actions they use by version tag, not by commit, so an
Action whose tag is moved by its owner runs here as moved; and no check on a pull request runs a
driver. One that changes a driver has it built on FreeBSD, every warning fatal, and asked whether the
kernel would load it ([driver-build.yml](../.github/workflows/driver-build.yml)), for the newest kernel
of the module library alone; [kernel-modules.yml](../.github/workflows/kernel-modules.yml) builds for
every kernel, from the newest release's sources, not before a merge. What a driver does is checked by
the lab's trial on the appliance, and by CodeQL, which reads the drivers without a build, at some cost
in precision ([codeql.yml](../.github/workflows/codeql.yml)).
The bill of materials is vouched for by GitHub's attestation of the release, not by the release key -
release.json does not name it - and the module library carries no bill of its own yet: both are changes
to the signing repository and to kernel-modules.yml, the developer's.

## Secure design principles, applied

The principles are Saltzer and Schroeder's, the ones the OpenSSF Best Practices criteria name.

| principle | where it is applied | where it is not |
|---|---|---|
| **Economy of mechanism** | One key and one signed manifest for the releases, the plugins and the module library. One hook for every reload of the rules, where all of OPNsense's reload paths meet. One cleaner for the reports and the support bundle. | The signature check is written three times - in update.py, plugins.py and fetch-prebuilt.py - each with its own tests. |
| **Fail-safe defaults** | A release not signed is not offered. A module whose checks fail is not taken; the appliance builds its own. An update GitHub's tag does not confirm stops. Reports are manual and the count off until the owner chooses. The hardware table is emptied before new rules load, never after. | When Suricata stops, a driver's own default passes frames uninspected unless "Drop when the inspection stops" is on. |
| **Complete mediation** | Every reload of the rules passes the firewall hook. A release's signature is checked when it is offered and again when it is installed. Every value a configd action takes is checked by its controller. | An alias change reaches pf without the hook; pf and the hardware then both keep the established connections. |
| **Open design** | All of the code and the release key's public half are public. What is secret is a key or a token held outside the code: the release key's private half, the relay's key, the workflows' tokens. | - |
| **Separation of privilege** | Signing is done outside this repository's CI, which never signs; a release is published only once signed. A merge takes the required checks and the developer. | - |
| **Least privilege** | A workflow's token reads, and a job that writes asks for what it writes in that job alone. The relay's App can only read and write issues. The plugin's read-only privileges reach no save; the Problem Reports privilege reaches only its own settings. | The coprocessor can write any host memory. configd runs the plugin's scripts as root. |
| **Least common mechanism** | The relay is the only place a GitHub key is held, so appliances share no secret. | - |
| **Psychological acceptability** | View shows a report as it will be sent. XGS: Updates says where a module came from. XGS: Overview and Settings say while Suricata sees only how connections start. | - |
| **Defence in depth** | A report is cleaned on the appliance and again by the relay. A ping's address is checked by its controller and again by mgmt-link.sh. A release's commit is confirmed with GitHub as well as signed. | - |

## Common weaknesses, and what counters them

| weakness | where it could arise | what counters it | evidence | state |
|---|---|---|---|---|
| CWE-787, CWE-125: out-of-bounds write and read | a driver reading what the coprocessor publishes, or a frame from the network | indices bounded before use; frames parsed only as far as their length; an `snprintf` return never added to an offset unchecked; every warning fatal in a driver's build | `contrib/npuep/npugiu.c`, `contrib/octep/octep_dp.c`; the step "No snprintf return added unchecked" in [checks.yml](../.github/workflows/checks.yml); [codeql.yml](../.github/workflows/codeql.yml) | partly: no fuzzing, and the drivers are read by CodeQL without a build |
| CWE-416, CWE-362: use after free, and a race | a driver unloaded, stopped or detached while something still uses it; a pf state freed while a driver reads it | the unload guard; `__result_use_check` on what may refuse; the soak before a change to the connection path | [tools/test-unload-guard.py](../tools/test-unload-guard.py), [measurements/unload-refusal-136-2026-11-28.md](measurements/unload-refusal-136-2026-11-28.md), [#1289](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1289) | countered on the paths tested and soaked |
| CWE-78: OS command injection | a value from the web GUI reaching a configd action, which runs as root | each controller's fixed pattern; free text sent in base64 | the controllers; [boundary 5](#5-the-web-gui-and-configd) | countered by review; CodeQL does not read PHP |
| CWE-20: improper input validation | a setting saved from a page; a driver's tunable | the model's types, bounds and patterns; a range check on what a driver's sysctl sets | [XGS.xml](../src/opnsense/mvc/app/models/OPNsense/XGS/XGS.xml), `contrib/npuep/npugiu.c` | countered for the settings; the sysctls are root's |
| CWE-22: path traversal | an archive unpacked from a release, a plugin or the module library | members only under the archive's one top directory, `..` refused; only the named files taken from a plugin's archive or a library's | [update.py](../src/opnsense/scripts/xgs/update.py), [fetch-prebuilt.py](../src/opnsense/scripts/octep/fetch-prebuilt.py), [tools/test-plugin-install.py](../tools/test-plugin-install.py) | countered |
| CWE-494, CWE-347: code downloaded without an integrity check; a signature not verified | the updater, the plugins, the module library | Ed25519 signed manifests, SHA-256 and size of each archive; a release dated before what is installed not offered, so none is taken back | [tools/test-update.py](../tools/test-update.py), [tools/test-plugin-install.py](../tools/test-plugin-install.py), CHANGELOG.md 0.2.0-alpha.3 | countered on the releases channel; not on `main`, a branch or a hand install |
| CWE-200, CWE-359: exposure of private information | problem reports, the support bundle, the repository's own pages | the owner's choice, View, the cleaner on the appliance and in the relay; check-private-data.py on every change | [tools/test-reporter.py](../tools/test-reporter.py), `relay/test.mjs`, [tools/check-private-data.py](../tools/check-private-data.py) | partly: the cleaners match the forms they know |
| CWE-798, CWE-522: a credential in the code, or shipped | the relay's key; the release key; a token in a file | the key held by the relay alone; the release key kept as an encrypted CI secret, never in a repository; secret scanning; check-private-data.py | [relay/README.md](../relay/README.md), [RELEASING.md](../RELEASING.md#how), [secrets.md](secrets.md) | countered |
| CWE-285, CWE-862: missing or wrong authorization | a page or an API action reached with a lesser privilege | the plugin's privileges; read-only refused on every save | [tools/test-readonly-acl.py](../tools/test-readonly-acl.py), [tools/test-readonly-saves.py](../tools/test-readonly-saves.py) - both read the source, nothing is run | countered for what they cover |
| CWE-79: cross-site scripting | what a page shows of the backend's answers | most values set as text | - | not countered by a check |
| CWE-352: cross-site request forgery | the plugin's actions | POST only; OPNsense's own handling | - | not tested by this project |
| CWE-400, CWE-770: resource exhaustion | reports, downloads, the coprocessor's connection table | limits per appliance and at the relay; a size limit on every release file read; the soak reads how full the table is | [relay/README.md](../relay/README.md), [update.py](../src/opnsense/scripts/xgs/update.py), [RELEASING.md](../RELEASING.md#what-keeps-a-fault-from-coming-back) | partly: a flood beyond the soak's load is not measured |
| CWE-693: a protection mechanism that fails | the hardware path past pf; inspection that stops | the revision barrier; pf asked first; "Drop when the inspection stops" | [octep/ruleset-reload.md](octep/ruleset-reload.md), [findings/the-revision-barrier-on-the-armada.md](findings/the-revision-barrier-on-the-armada.md), [failclose.py](../src/opnsense/scripts/xgs/failclose.py) | countered for the barrier; inspection fails open by default on an appliance installed before 2026-11-14 |
| CWE-829: functionality from outside the project | the Actions the workflows run | Dependabot; dependency review on every pull request, and the alerts read before a release; tokens limited | [SECURITY.md](../SECURITY.md#how-the-repository-is-kept), [dependency-policy.md](dependency-policy.md) | partly: Actions are named by tag, not commit |

## Keeping this page true

A change that moves a boundary - what crosses it, what checks it, or what it trusts - changes this page
in the same pull request. It is read again with the other pages at the top of `docs/`, every sixty days
([REVIEW.md](REVIEW.md)).
