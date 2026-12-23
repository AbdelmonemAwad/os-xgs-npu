<!-- reviewed: 2026-12-11 -->
# Regression tests for the fixes of the last six months

> Written by tools/regression-share.py from CHANGELOG.md, tools/regression-fixes.json and the
> line `Regression tests for: #N` in each test; `python3 tools/regression-share.py --check` holds
> it to the tree in CI.

**77 of 101 fixes released from 2026-06-11 to 2026-12-11 carry a regression test CI runs (76.2 %); 2 more a lab script.**

A fix is every pull request listed under a release's Fixes in CHANGELOG.md, and the few that
tools/regression-fixes.json adds; the window is the 183 days before 2026-12-11. A test is counted when a
step of the checks.yml or website.yml workflow runs it, and a lab script, run on an appliance,
apart. "later" marks a test written after its fix; "none" gives the reason a fix has no test off
an appliance.

| Fix | Released | Change | Test | Added |
|---|---|---|---|---|
| [#255](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/255) | 2026-10-06 | A flow table and a sweep, and the panic they came with | none: the flow table's sweep against a running kernel and the coprocessor's table |  |
| [#470](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/470) | 2026-10-18 | Reporter: crashes told apart by where they happened, info.last not counted, the npuep module's fr... | `tools/test-reporter.py` | with the fix |
| [#486](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/486) | 2026-10-19 | npuep: every next hop named an empty cage - a whole link header read into a MAC's six bytes | `tools/test-nhop.py` | later |
| [#487](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/487) | 2026-10-19 | npuep: the flow maker opens the front ports' interface entries itself | none: needs the coprocessor's RPC answer to the interface entries it opens |  |
| [#491](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/491) | 2026-10-19 | npuep: a connection the fast path let go is made again; install keeps a working module when a bui... | none: needs the fast path giving a connection back, and a FreeBSD build that fails |  |
| [#499](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/499) | 2026-10-19 | npuep: a takeout that takes the connection out, flow writes posted on the high ring | none: needs the coprocessor's answers to a take-out and to flow writes on the high ring |  |
| [#510](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/510) | 2026-10-19 | Problem reporter: one event logged over several lines is one report | `tools/test-reporter.py` | with the fix |
| [#520](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/520) | 2026-10-19 | Relay: no allowance spent on a refused report, ten notes a day per issue, no fingerprint in the i... | `relay/test.mjs` | with the fix |
| [#521](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/521) | 2026-10-19 | Updates: download the commit the check found, and show the log and a failure as text | `tools/test-update.py`, `tools/test-views.py` | later |
| [#526](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/526) | 2026-10-19 | npuep, octep: nothing posted on the high ring is written past its slot | `tools/test-rpc-post.py` | later |
| [#532](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/532) | 2026-10-19 | XGS 136: a connection given back soon after it was made waits with the host before it is made again | none: the timing of the coprocessor giving a connection back, on the XGS 136 alone |  |
| [#535](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/535) | 2026-10-19 | npuep, octep: a cage reports the medium its module carries, read on the coprocessor | `tools/test-transceivers.py` | later |
| [#537](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/537) | 2026-10-19 | install: every view at once, so the credit partial is installed | `tools/check-install-lists.py` | later |
| [#541](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/541) | 2026-10-19 | updates: a branch build is offered the release, a reboot only when the driver changed | `tools/test-update.py` | later |
| [#561](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/561) | 2026-10-20 | xgs: the coprocessor's console only to its Linux, and six minutes for a slow handshake | `tools/test-feeder.py` | later |
| [#564](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/564) | 2026-10-20 | website: the hosts Worker's deploy back in the deploy step | none: a step of the website's deploy, shown by the deploy itself |  |
| [#565](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/565) | 2026-10-20 | website: the language switch leads page to page, and the head names no alternate the theme would... | none: the theme's page loads in a browser, which no check here runs |  |
| [#566](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/566) | 2026-10-20 | website: a sitemap for each language, so the theme opens the other language with a full load | `website/test-sitemap.py` | later |
| [#568](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/568) | 2026-10-20 | website: the API's answers kept at the edge, and never for hours in a browser | `website/worker/test-cache.mjs` | later |
| [#605](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/605) | 2026-10-20 | reporter: a driver's tally of none is not a failure | `tools/test-reporter.py` | with the fix |
| [#615](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/615) | 2026-10-20 | npuipsec: the kernel's ESP transform back when the engine lets an association go | none: needs the kernel's IPsec and the engine letting an association go |  |
| [#621](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/621) | 2026-10-20 | xgs: a Releases tab on XGS: About; the dates on XGS: Updates read right again | `tools/test-views.py` | later |
| [#622](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/622) | 2026-10-20 | xgs: XGS: Updates' channel in OPNsense's own picker | none: needs OPNsense's own form and its picker |  |
| [#624](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/624) | 2026-10-20 | xgs: the switch's counters read when the page opens, or 'Not available on this appliance' | none: needs an appliance's switch answering, and the page in a browser |  |
| [#632](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/632) | 2026-10-20 | xgs: the problem reports of 2026-10-20 - portstats.py installed, one report for one failing actio... | `tools/test-reporter.py` | with the fix |
| [#635](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/635) | 2026-10-20 | xgs: an appliance counted at the end of every install, not the next morning | none: install.sh on an appliance and the site's counter |  |
| [#640](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/640) | 2026-10-20 | xgs: the XGS 136's switch counters not read - the reads made the network agent report ports down | `tools/test-models.py` | later |
| [#647](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/647) | 2026-10-21 | npuep, octep: the appliance's own packet too big for the tunnel's path is fragmented, not answere... | none: needs the kernel's IP output and a tunnel offloaded to the coprocessor |  |
| [#651](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/651) | 2026-10-21 | octep: a ring left with a burst - the interrupt raised and never handled; the look each tick, two... | none: needs the coprocessor's rings and their interrupts |  |
| [#760](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/760) | 2026-10-25 | SA_ADD laid out by the vendor version: 200 bytes on vendor version 23 (#759) | `tools/test-sa-add-layout.py` | later |
| [#772](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/772) | 2026-10-25 | Problem reporter: a crash report carries the trap and what the kernel logged before it (#755) | `tools/test-reporter.py` | with the fix |
| [#773](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/773) | 2026-10-25 | npuep: clear the coprocessor's PCIe relaxed ordering and no-snoop at attach (#748) | `tools/test-npuep-attach.py` | later |
| [#775](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/775) | 2026-10-25 | octep: an offloaded tunnel's counts from the statistics messages, not SA_GET_STATS (#761) | none: needs the coprocessor's statistics messages |  |
| [#778](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/778) | 2026-10-25 | Both drivers: the appliance's own traffic into an offloaded tunnel counted in its lifetime (#774) | none: needs the kernel's IPsec and a tunnel offloaded to the coprocessor |  |
| [#782](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/782) | 2026-10-25 | npuep: the datapath's goodbye said first at unload, the host's datapath stopped, no PF_CLOSE (#74... | none: needs the coprocessor's datapath at unload |  |
| [#788](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/788) | 2026-10-25 | Problem reporter: a repeated reset is its own boot's; models' reports told apart | `tools/test-reporter.py` | with the fix |
| [#790](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/790) | 2026-10-25 | npuep: the unload path - the inspector's function told, flows taken out while the channel is up (... | none: needs the coprocessor's channel up at unload |  |
| [#800](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/800) | 2026-10-25 | Both drivers: no next hop through a tunnel's interface - a VTI's gateway panicked the flow sweep... | `tools/test-nhop.py` | later |
| [#802](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/802) | 2026-10-25 | XGS: Updates asks for a reboot when the boot steps changed, not only the driver | `tools/test-update.py` | later |
| [#807](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/807) | 2026-10-25 | XGS: About - a release's photographs left out of its text | `tools/test-about.py` | later |
| [#832](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/832) | 2026-10-26 | Problem reports: a panic that wrote no dump is read from the message buffer | `tools/test-reporter.py` | with the fix |
| [#946](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/946) | 2026-11-01 | npuep: as many queues as there are CPUs, at most four - the XGS 107w's empty frames (#890) | `tools/test-npuep-attach.py` | later |
| [#954](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/954) | 2026-11-01 | A release tells each issue it fixes that the fix is out | `tools/test-release-notice.py` | with the fix |
| [#959](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/959) | 2026-11-01 | verify.sh blames front ports only when their chain failed, and MGMT comes back after a factory re... | `tools/test-assign-mgmt.py`, `tools/test-verify.py` | with the fix |
| [#960](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/960) | 2026-11-01 | Drivers: a text cut short can no longer carry its offset past the buffer | `.github/workflows/checks.yml` | with the fix |
| [#961](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/961) | 2026-11-01 | octep: stop and detach refuse while a ring is still being serviced, instead of freeing under it | `contrib/octep/test-detach-refusal.sh` (lab) | with the fix |
| [#963](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/963) | 2026-11-01 | octep: a ring's memory goes back only once the coprocessor is known to have stopped with it (#962) | `contrib/octep/test-stop-writes.sh` (lab) | with the fix |
| [#965](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/965) | 2026-11-01 | npuep: bus mastering goes off before the coprocessor's memory goes back, not after (#962) | `tools/test-npuep-attach.py` | later |
| [#966](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/966) | 2026-11-01 | recover.sh: refuse to reset a coprocessor the driver still reads (#964) | `tools/test-recover.py` | later |
| [#981](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/981) | 2026-11-02 | Firewall hook: on OPNsense 26.7 - the version the images install - the boot no longer stops at a... | `tools/test-firewall-hook.py` | with the fix |
| [#982](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/982) | 2026-11-02 | Problem reporter: two reports written by hand with one title are two reports, and none is filed u... | `tools/test-reporter.py` | with the fix |
| [#989](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/989) | 2026-11-04 | feeder.py sees a hanging coprocessor coming and slows its panics down; octep lets go first | `tools/test-feeder.py` | with the fix |
| [#991](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/991) | 2026-11-04 | fastpath.py keeps what recover.sh said when it runs out of time | `tools/test-fastpath.py` | with the fix |
| [#996](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/996) | 2026-11-04 | npuep: its interfaces out of every route lookup before the first is detached | none: needs the kernel's route lookups with the driver loaded |  |
| [#1007](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1007) | 2026-11-04 | npuep: the route copy's delay read in vnet0, so that a detach through devctl does not fault | none: needs a running kernel's vnet and a detach through devctl |  |
| [#1008](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1008) | 2026-11-04 | feeder.py: a look's seconds lent to the link's watch, and no SysRq after its own quiesce | `tools/test-feeder.py` | with the fix |
| [#1017](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1017) | 2026-11-04 | mgmt-link.sh: the coprocessor told its address through npu-run.sh under the console's lock, and a... | `tools/test-mgmt-link.py` | with the fix |
| [#1020](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1020) | 2026-11-04 | reporter.py: a failed update reported once per attempt, with its reason | `tools/test-reporter.py` | with the fix |
| [#1021](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1021) | 2026-11-04 | feeder.py: the looks in a thread of their own, the console asked first at 10 s, a stopped userlan... | `tools/test-feeder.py` | with the fix |
| [#1024](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1024) | 2026-11-04 | switch-jumbo.sh waits for the link while the address is given at boot; the address waits 30 s for... | `tools/test-mgmt-link.py` | with the fix |
| [#1027](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1027) | 2026-11-06 | octep: a port is handed frames only once ether_ifattach() has run | `tools/test-port-attached.py` | later |
| [#1030](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1030) | 2026-11-06 | octep: BAR2 is read and written only while BAR0's readiness register holds its magic | `tools/test-bar2-guard.py` | later |
| [#1039](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1039) | 2026-11-06 | reporter.py: #818's first install is not a driver that failed | `tools/test-kernel-follow.py`, `tools/test-reporter.py` | with the fix |
| [#1040](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1040) | 2026-11-06 | 06-npuctl: the XGS 116 r1 (AMDA0208-0001) gets the coprocessor's reset pulse at boot | `tools/test-npuctl-guard.py` | with the fix |
| [#1048](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1048) | 2026-11-06 | 06-npuctl: the reset pulse for the ARMADA models not run here, narrowed by #1049 to boards 201 an... | `tools/test-npuctl-guard.py` | with the fix |
| [#1049](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1049) | 2026-11-06 | 06-npuctl: reset pulse only on boards whose values have run at boot - 201 and 208 | `tools/test-npuctl-guard.py` | with the fix |
| [#1051](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1051) | 2026-11-06 | mcp2210.py: the pins read with 0x31 - 0x32 set all nine to outputs at every pulse | `tools/test-mcp2210-commands.py` | with the fix |
| [#1095](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1095) | 2026-11-07 | feeder.py, fastpath.py, console_log.py, recover.sh: crash records marked only once kept, an error... | `tools/test-fastpath.py`, `tools/test-feeder.py` | with the fix |
| [#1130](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1130) | 2026-11-07 | Problem reports: a panic at shutdown read from the kernel's own records | `tools/test-reporter.py` | with the fix |
| [#1199](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1199) | 2026-11-20 | Four faults the lab appliances' problem reports showed: the flows page's runs at once, the relay'... | `tools/test-flows.py`, `tools/test-reporter.py` | with the fix |
| [#1221](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1221) | 2026-11-25 | Problem reports: on the XGS 87, 107 and 116 and their w models, the port check is said once from... | `tools/test-portcheck.py`, `tools/test-reporter.py` | with the fix |
| [#1222](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1222) | 2026-11-25 | npuep (ARMADA family): a front port's carrier coming up still names its address to the switch aga... | `tools/test-mac-heal.py` | later |
| [#1223](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1223) | 2026-11-25 | flow_exclude.php: the Never offloaded list's run each minute leaves without writing while OPNsens... | `tools/test-flow-exclude.py` | with the fix |
| [#1231](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1231) | 2026-11-28 | npuep (ARMADA family): the module refuses kldunload once an outbound IPsec association has been g... | `tools/test-offload-gate.py`, `tools/test-recover.py`, `tools/test-unload-guard.py` | with the fix |
| [#1285](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1285) | 2026-12-07 | reporter: a MAC after a word and a colon, and one in dotted groups, taken out as the relay takes... | `tools/test-reporter.py` | with the fix |
| [#1287](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1287) | 2026-12-07 | Switch QoS: why a run failed goes to the system log, and a get-next answer counts when two agree | `tools/test-switch-qos.py` | with the fix |
| [#1288](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1288) | 2026-12-07 | octep: sa_refused counts only what an association's own port declined | `tools/test-ipsec.py` | later |
| [#1289](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1289) | 2026-12-07 | A pf state being freed is never read, and a closing connection's numbers never reach a newer one | none: needs pf's states being freed while the coprocessor holds the flow |  |
| [#1290](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1290) | 2026-12-07 | npuep: wait up to thirty seconds for the GIU's DEV_READY, by the clock, and take the bit the last... | `tools/test-giu-ready.py` | later |
| [#1291](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1291) | 2026-12-07 | npuep: every take-out's reclaim waited for, and the slot's totals read from its answer | none: needs the coprocessor's answer to a reclaim |  |
| [#1292](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1292) | 2026-12-07 | npuep: a front port that hears nothing addressed to it has its address named again, and one up at... | `tools/test-mac-heal.py` | with the fix |
| [#1294](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1294) | 2026-12-07 | Problem reporter: a duplicate IPv6 address on the owner's network is not the driver's | `tools/test-reporter.py` | with the fix |
| [#1384](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1384) | 2026-12-11 | selfcheck kit: a skipped class skips its methods too | `tools/test-selfcheck-kit.py` | with the fix |
| [#1388](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1388) | 2026-12-11 | reporter: keep the dump's panic over an earlier boot's trap in the message buffer | `tools/test-reporter.py` | with the fix |
| [#1396](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1396) | 2026-12-11 | reporter: do not call a running update stopped while its apply lock is held or it runs this boot | `tools/test-reporter.py` | with the fix |
| [#1404](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1404) | 2026-12-11 | The follower reads the module library over the network under NOFETCH=1 | `tools/test-kernel-follow.py` | with the fix |
| [#1405](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1405) | 2026-12-11 | Reporter: a failed update's cause in its signature, a coprocessor lost after its handshake told a... | `tools/test-reporter.py` | with the fix |
| [#1410](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1410) | 2026-12-11 | Plugins: two updates started a moment apart both run (issue 1409) | `tools/test-plugins.py` | with the fix |
| [#1414](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1414) | 2026-12-11 | self-check kit: cron looked for by its pid file, not by its name | `tools/test-selfcheck-kit.py` | with the fix |
| [#1416](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1416) | 2026-12-11 | plugins.py: sync() starts its runner under the start lock, as start() does | `tools/test-plugins.py` | with the fix |
| [#1418](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1418) | 2026-12-11 | reporter.py: a failed update whose driver was not rebuilt carries the build log's end | `tools/test-reporter.py` | with the fix |
| [#1419](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1419) | 2026-12-11 | install.sh: fetches the kernel's sources once where the library has no module and the one kept runs | `tools/test-kernel-follow.py` | with the fix |
| [#1420](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1420) | 2026-12-11 | update.py: an update of a release published minutes ago waits for the release's signed module | `tools/test-update.py` | with the fix |
| [#1421](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1421) | 2026-12-11 | The bring-up takes the panel's ports from the model's table, so an XGS 2100's module keeps tags 1... | `tools/test-bringup.py` | with the fix |
| [#1422](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1422) | 2026-12-11 | A port or a VLAN that carries a CARP address takes BOTH, and a mode the coprocessor refuses is as... | none: needs the coprocessor's answer to a port's and a VLAN's mode, and CARP on a port behind the switch |  |
| [#1423](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1423) | 2026-12-11 | Behaviour tests: a daemon gone by the end counts only if it had run a minute before the test | `tools/test-behaviour.py` | with the fix |
| [#1425](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1425) | 2026-12-11 | reporter.py: a hand-made cron job is named however many stray files the plugin's folders hold | `tools/test-reporter.py` | with the fix |
| [#1447](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1447) | 2026-12-11 | fastpath-monit.sh, verify.sh: the heartbeat octep does not ask on vendor version 21 is said, not... | `tools/test-fastpath.py`, `tools/test-verify.py` | with the fix |
| [#1448](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1448) | 2026-12-11 | kernel-follow.sh: sources that cannot be had for a module kept for its kernel are notices | `tools/test-kernel-follow.py` | with the fix |
| [#1450](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1450) | 2026-12-11 | npuep: a coprocessor that comes up late is waited for, within a bring-up window | `tools/test-coprocessor-late.py`, `tools/test-giu-ready.py`, `tools/test-offload-gate.py` | with the fix |
| [#1452](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1452) | 2026-12-11 | Boot token: use od -tx1 so FreeBSD's space padding cannot drop a digit | `tools/test-offload-gate.py` | with the fix |
