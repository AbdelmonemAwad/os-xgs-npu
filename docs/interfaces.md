<!-- reviewed: 2026-12-10 -->
# Every interface, as the code has it

> Written by `tools/interfaces.py` from the sources - do not edit it by hand, run the tool. The
> checks run it with `--check` and fail when this page and the code differ, so an endpoint, an
> action, a sysctl or a script added without this page following it shows up on the pull request.

What another program, a script or a person can call, read or set on an appliance running os-xgs-npu,
each with the description its own source gives, and the source it is read from. The pages a person
clicks through are [guide/the-pages.md](guide/the-pages.md); what this plugin relies on in OPNsense
itself is [contract.json](../contract.json), checked against every OPNsense release; what the
security of these interfaces rests on is [assurance-case.md](assurance-case.md).

**Contents:** [The web API](#the-web-api) &middot; [configd actions](#configd-actions) &middot; [Sysctls](#sysctls) &middot; [Loader tunables](#loader-tunables) &middot; [Network interfaces](#network-interfaces) &middot; [Settings in config.xml](#settings-in-configxml) &middot; [Command-line tools](#command-line-tools) &middot; [Files other software reads](#files-other-software-reads)

## The web API

63 endpoints in 13 controllers, each at `/api/xgs/<controller>/<endpoint>` on the firewall's web GUI,
called as every OPNsense API call is - with an API key and secret, or from a page of a logged-in
user - and allowed only to a user who holds a privilege that grants it (the controller's line, from
[ACL.xml](../src/opnsense/mvc/app/models/OPNsense/XGS/ACL/ACL.xml)). Every answer is JSON.

*Method*: **POST** - anything else is answered with a failure and changes nothing; **GET** - reads
only, and answers any method the same; **GET or POST** - a POST does more than a GET, as its text says.
*Takes*: the fields of a POST, or `/{id}` for a value after the endpoint in the address.
*Runs*: the configd action behind it ([below](#configd-actions)); `…` is a value the request supplies.

### `/api/xgs/boot/`

XGS: Boot Records' requests, each handed to scripts/xgs/bootscreen.py through configd. [BootController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/BootController.php).

Granted by the privilege "XGS: Boot Records".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `list` | GET |  | `xgs boot list` | The boots recorded, newest first, with this boot's and the settings, for the page's cards and table. |
| `show` | GET | `/{id}`, `/{part}` | `xgs boot show` | One boot's record: its stages, or one of its parts (console, kernel, bootlog, dmesg, timed). |
| `export` | POST | `id`, `kind` | `xgs boot export` | One boot's record as text, JSON or HTML, cleaned as the problem reports are, for a download. |
| `keep` | POST | `id`, `on` | `xgs boot keep` | Keep a boot's record past the limits, or let it go with the others (on or off). |
| `delete` | POST | `id` | `xgs boot delete` | Delete a boot's record; this boot's own is refused by bootscreen.py. |
| `settings` | GET or POST | `settings` | `xgs boot settings` | The settings read (GET), or written (POST): how a boot is shown, how many are kept and for how long. |

### `/api/xgs/certimport/`

XGS: Certificate Import (plan 01, package 3.5): a certificate file read into PEM for System: Trust - DER, PKCS#7 or PKCS#12 with its password (scripts/xgs/certimport.inc). [CertimportController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/CertimportController.php).

Granted by the privilege "XGS: Certificate Import".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `convert` | POST | `data`, `password` |  | A certificate file, base64 in data and with its password where it has one, read into PEM and handed back; nothing is stored. |

### `/api/xgs/flows/`

The connections the coprocessor forwards by itself, read from the driver's own table by scripts/xgs/flows.py - the same rows on either family. [FlowsController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/FlowsController.php).

Granted by the privilege "XGS: Overview, Ports, Transceivers, IPsec, Offloaded Flows and Coprocessor Ping".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `get` | GET |  | `xgs flows` | The driver's connection table as scripts/xgs/flows.py reads it: the family, whether the flow maker is on, its counters and every connection in hardware. |
| `summary` | GET |  | `xgs flowsummary` | The figures without the table, for the dashboard widget (scripts/xgs/flows.py summary). |
| `search` | GET | the grid's `current`, `rowCount`, `sort`, `searchPhrase` | `xgs ports`<br>`xgs flows` | The connections in hardware as rows for the page's grid, each port by the name on the panel. |
| `left` | GET | the grid's `current`, `rowCount`, `sort`, `searchPhrase` | `xgs flows` | The connections that left hardware between two readings of the table, the last hundred, newest first: when (between the two readings) and what pf says of each now - its state gone (closed, killed or expired) or still there (the host carries it). |

### `/api/xgs/ipsec/`

IPsec in the coprocessor's engine, as the script reports it. [IpsecController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/IpsecController.php).

Granted by the privileges "XGS: Overview, Ports, Transceivers, IPsec, Offloaded Flows and Coprocessor Ping" and "Read only: XGS: Settings" and "XGS: Settings".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `get` | GET |  | `xgs ipsec` | The IPsec engine's state as scripts/xgs/ipsec.py reads it, with what XGS: Settings asks for beside what the driver was started with, and the associations it holds, counted in words. |
| `associations` | GET | the grid's `current`, `rowCount`, `sort`, `searchPhrase` | `xgs ipsec` | The associations as rows for the page's grid, as scripts/xgs/ipsec.py made them for either family: on the XGS 3300 what its engine table holds, on the XGS 136 what the kernel still has of the associations offered to a front port, each saying whether the engine took it. |
| `profile` | GET | the grid's `current`, `rowCount`, `sort`, `searchPhrase` | `xgs ipsec` | The encryption profile as OPNsense configured it under VPN: IPsec, one row per child: its ESP proposals, whether the engine takes them, its mode, the connection's IKE proposals and dead peer detection. |
| `counters` | GET | `?zeros=`, the grid's `current`, `rowCount`, `sort`, `searchPhrase` | `xgs ipsec` | Every counter of the engine's IPsec subtree, with the group it belongs to and what it counts; the ones at zero only when the page asks for them (zeros=1), because most of them are, most of the time. |

### `/api/xgs/offload/`

Write the acceleration gate to the coprocessor, and say what it answered. [OffloadController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/OffloadController.php).

Granted by the privilege "XGS: Settings".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `apply` | POST |  | `xgs apply` | Apply the saved settings where each takes effect (configd xgs apply, scripts/xgs/apply.php), and hand back the script's own report. |
| `fpclear` | POST |  | `xgs fpcounters clear` | Zero the coprocessor's fast-path counters (counters_clear, discovery 13), then report the ones not zero - the Datapath counters tab's Clear. |
| `release` | POST | `/{id}`, `rev` | `xgs flowrelease` | Hand one connection back to the host (scripts/xgs/flows.py release). |

### `/api/xgs/ping/`

A ping sent by the coprocessor over the management link (scripts/npuctl/mgmt-link.sh ping, svc-1-10). [PingController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/PingController.php).

Granted by the privilege "XGS: Overview, Ports, Transceivers, IPsec, Offloaded Flows and Coprocessor Ping".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `ping` | POST | `address`, `count` | `xgs coprocessor ping` | Send a few pings from the coprocessor over the management link to an address or a name, and hand back what ping printed. |

### `/api/xgs/poe/`

A PoE port's power switched off, on, or off and on again, and its limit set to 15.4 W (af) or 30 W (at), through scripts/xgs/poe.py. [PoeController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/PoeController.php).

Granted by the privilege "XGS: Settings".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `set` | POST | `label`, `do` | `xgs poe cycle`<br>`xgs poe show`<br>`xgs poe apply` | Switch one PoE port's power off, on or off and on again (do: off, on, cycle), or set its limit (do: af, at); off, on and the limit are saved and applied, and a cycle is saved nowhere. |

### `/api/xgs/ports/`

The front ports, the expansion module and the switch chip, as the script reports it. [PortsController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/PortsController.php).

Granted by the privilege "XGS: Overview, Ports, Transceivers, IPsec, Offloaded Flows and Coprocessor Ping".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `get` | GET |  | `xgs ports` | The front ports, the expansion module and the switch chip as scripts/xgs/portmap.py reports them. |
| `ftw` | GET |  | `xgs ftwstatus` | The XGS 3300's fail-to-wire pair, read now through the coprocessor (scripts/xgs/ftw-status.sh -k): armed or not, normal or bypass, the relay's watchdog and what last triggered it. |
| `poe` | GET |  | `xgs poe show` | Power over Ethernet on the ports that carry it, read from the controller now (scripts/xgs/poe.py show). |
| `counters` | GET |  | `xgs portstats show` | The switch's own counters for the panel ports behind it - errors and drops the host never sees - as the plugin's cron last read them (scripts/xgs/portstats.py show). |
| `countersRead` | POST |  | `xgs portstats collect` | And read now: one command on the coprocessor, which on the XGS 3300 is its console, so a POST rather than something a page's every refresh does. |
| `search` | GET | the grid's `current`, `rowCount`, `sort`, `searchPhrase` | `xgs ports` | The same ports as rows for the page's grid - OPNsense's own, searchable and sortable like Interfaces: Overview. |

### `/api/xgs/reports/`

The problem reports, through scripts/xgs/reporter.py. [ReportsController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/ReportsController.php).

Granted by the privilege "XGS: Problem Reports".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `get` | GET |  |  | The reporting section of the model alone. |
| `set` | POST | `xgs` |  | Validate and save the reporting section of the model, and nothing else of it. |
| `search` | GET | the grid's `current`, `rowCount`, `sort`, `searchPhrase` | `xgs report list` | The queue of problem reports as rows for the page's grid. |
| `state` | GET |  | `xgs report list` | The mode, the relay and the counts the page's cards show: reports waiting to be sent, reports sent, and when the last problem not dismissed was seen. |
| `show` | GET | `/{id}` | `xgs report show` | Exactly what would be sent for one report, named by its fingerprint. |
| `send` | POST | `/{id}` | `xgs report send` | Send one report now, whatever the mode - the page's Send. |
| `dismiss` | POST | `/{id}` | `xgs report dismiss` | Forget one report: it is not sent, and comes back only if the problem recurs. |
| `collect` | POST |  | `xgs report collect` | Look for new problems now, and send them if sending is automatic. |
| `bundle` | POST |  | `xgs bundle` | A support bundle, made now and handed straight to the browser: scripts/xgs/bundle.py, every file in it cleaned as a report is. |
| `acknowledge` | POST |  | `xgs report acknowledge` | Record that the owner has seen how reporting works, so its notice goes away. |
| `manual` | POST | `title`, `description`, `part` | `xgs report manual` | A report written by the owner. |

### `/api/xgs/settings/`

One container saved in one go - the general section - so this is the plain model controller, held to that container. [SettingsController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/SettingsController.php).

Granted by the privileges "Read only: XGS: Settings" (`get`, `recommended` only) and "XGS: Settings".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `get` | GET |  |  | The model's settings, as the page's form reads them. (inherited from ApiMutableModelControllerBase) |
| `set` | POST | `xgs[...]` |  | The base class's own set, step for step, with only xgs.general handed to the model: anything else posted, the reporting section among it, is left as it is. |
| `recommended` | GET |  |  | The recommended settings that differ on this appliance (XGS::RECOMMENDED), for the card on XGS: Overview. |
| `applyRecommended` | POST |  | `xgs apply` | Apply recommended: set exactly the recommended settings that differ now - nothing else of xgs.general - save, and apply them as the page's own Apply does (configd xgs apply). |
| `reassign` | POST |  | `xgs reassign` | Let the next boot assign the front ports again: remove the first-boot assignment's mark. |

### `/api/xgs/status/`

The coprocessor's state, as the script reports it. [StatusController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/StatusController.php).

Granted by the privileges "XGS: Overview, Ports, Transceivers, IPsec, Offloaded Flows and Coprocessor Ping" and "Read only: XGS: Settings" and "XGS: Settings".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `get` | GET |  | `xgs status` | The coprocessor's state as scripts/xgs/status.py reports it, for XGS: Overview. |
| `history` | GET |  | `xgs healthhistory` | The Overview's graphs: the coprocessor's load, memory in use and connections in hardware, one sample every five minutes for seven days, as scripts/xgs/health.py keeps them. |
| `emmc` | GET |  | `xgs emmc` | The system disk where it is an eMMC, for the Overview's System disk rows: the wear the card estimates for itself, read from its EXT_CSD, and OPNsense's own settings that write less to it, as scripts/xgs/emmc.py reads them; {"emmc": false} where the system disk is no eMMC. Read only: nothing on the card, nothing in config.xml is written. |
| `coprocessor` | GET or POST | `read` | `xgs coprocessor show`<br>`xgs coprocessor collect`<br>`xgs coprocessor slots` | The coprocessor itself, for the Overview's Coprocessor tab - its software and versions, its chips, its flash and eMMC - as scripts/xgs/coprocessor.py reads them: what was read last on a GET; on a POST read again, with `read` "collect", or with "slots" also opening each eMMC partition nothing has mounted read-only for a moment. |
| `fastpath` | GET |  | `xgs fpcounters show` | The coprocessor's fast-path counters that are not zero, named for its software, as scripts/xgs/fpcounters.py reads them - for the Datapath counters tab. |
| `counters` | GET | the grid's `current`, `rowCount`, `sort`, `searchPhrase` | `xgs status` | The datapath counters as rows for the Overview's grid: the name, the value, and what it counts. |

### `/api/xgs/transceivers/`

The modules in the front cages and their diagnostics, as scripts/xgs/transceivers.py read them on the coprocessor - every five minutes from the plugin's cron, or now when the page asks. [TransceiversController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/TransceiversController.php).

Granted by the privilege "XGS: Overview, Ports, Transceivers, IPsec, Offloaded Flows and Coprocessor Ping".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `get` | GET |  | `xgs transceivers show` | The modules in the front cages and their diagnostics, as last read. |
| `refresh` | POST |  | `xgs transceivers collect` | Read the cages again now. |
| `search` | GET | the grid's `current`, `rowCount`, `sort`, `searchPhrase` | `xgs ports`<br>`xgs transceivers show` | The same modules as rows for the page's grid, each with its port's MAC address. |

### `/api/xgs/updates/`

XGS: Updates - updates of this project from its GitHub repository. [UpdatesController.php](../src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/UpdatesController.php).

Granted by the privilege "XGS: Updates".

| endpoint | method | takes | runs | what it does |
|:---|:---|:---|:---|:---|
| `status` | GET |  | `xgs update status` | What is installed, what the last check found and what the last update did (update.py status). |
| `log` | GET |  | `xgs update log` | The last update's log (update.py log). |
| `coprocessor` | GET or POST |  | `xgs coprocessor collect`<br>`xgs coprocessor show` | The coprocessor's software for the Coprocessor tab - its vendor build, its fast path's build, its boot firmware and the U-Boot match check (scripts/xgs/coprocessor.py, uboot_check) - as last read on a GET, read again on a POST (in the background, answered at once with "reading"). |
| `channel` | GET or POST | `channel` | `xgs update channel`<br>`xgs update channel …` | The channel the updates follow: releases, or main for an owner who wants what is merged before it is released. |
| `check` | POST |  | `xgs update check` | Find the newest release - on the main channel, the newest commit whose checks passed - through npuforge.org's copy of GitHub's API or GitHub itself, and what changed since the one installed (update.py check). |
| `apply` | POST |  | `xgs update apply` | Start an update, detached: update.py apply checks again for what check finds, downloads it and runs its installer; the driver it builds is loaded at the next boot. |
| `plugins` | GET |  | `xgs plugins list` | The appliance plugins - every one scripts/xgs/plugins.py lists (PLUGINS, held to family.json's "updates" list by tools/check-family.py) - each updated by its own self-update.py, which scripts/xgs/plugins.py calls: their releases are taken here, by hand, since 2026-10-20, and no longer by a daily cron. |
| `pluginsCheck` | POST |  | `xgs plugins check` | Since 2026-11-06 the check runs in the background, one at a time, and this answers at once with the list, "checking" while a check is under way: a check can take longer than configd answers for, and a second Check then ran beside the first. |
| `pluginsUpdate` | POST | `name` | `xgs plugins update` | Start one installed plugin's update to its latest release, named by name, detached. |
| `pluginsInstall` | POST | `name` | `xgs plugins install` | A plugin of the family that is not installed, installed from its latest release by that release's own self-update.py, which scripts/xgs/plugins.py fetches from GitHub and runs; the list shows its progress as it shows an update's. |
| `pluginsUpdateAll` | POST |  | `xgs plugins update-all` | Every plugin release the last check offered, one plugin after the other; the list shows each one's progress while they run. |
| `reboot` | POST |  | `system reboot`<br>`xgs update status` | The firewall's own reboot, as System: Power runs it - offered once an update is installed, because the new driver is loaded only at the next boot. |

## configd actions

49 actions, from [actions_xgs.conf](../src/opnsense/service/conf/actions.d/actions_xgs.conf). configd runs them as root for the web API, the boot hooks and the cron
jobs, and a root shell can run any of them: `configctl xgs status`. configd reads a dot in a
section's name as a level, so `[update.status]` is `configctl xgs update status`. *Parameters*
`%s` take the words after the action, in order; *used by* names the endpoints that run it.

| action | parameters | what it does | runs | used by |
|:---|:---|:---|:---|:---|
| `xgs status` |  | Report the XGS coprocessor's state as JSON | [`status.py`](../src/opnsense/scripts/xgs/status.py) | `status/counters`, `status/get` |
| `xgs offload` |  | Write FW_CFG_OFFLOAD to the coprocessor as the settings page left it | [`offload.sh`](../src/opnsense/scripts/xgs/offload.sh) |  |
| `xgs update status` |  | Report what is installed, what the last check found and what the last update did | [`update.py`](../src/opnsense/scripts/xgs/update.py) `status` | `updates/reboot`, `updates/status` |
| `xgs update check` |  | Find the newest commit whose checks passed and what changed since the installed one | [`update.py`](../src/opnsense/scripts/xgs/update.py) `check` | `updates/check` |
| `xgs update apply` |  | Download the checked commit and run its installer; the driver loads at the next boot | `/usr/sbin/daemon -f` [`update.py`](../src/opnsense/scripts/xgs/update.py) `apply` | `updates/apply` |
| `xgs update channel` | `%s` | releases (the default) or main; with no parameter, which one it is | [`update.py`](../src/opnsense/scripts/xgs/update.py) `channel` | `updates/channel` |
| `xgs plugins list` |  | Report each installed appliance plugin, its last check and its last update, as JSON | [`plugins.py`](../src/opnsense/scripts/xgs/plugins.py) `list` | `updates/plugins` |
| `xgs plugins check` |  | Ask each installed appliance plugin's self-update for its latest release, and keep the answers | [`plugins.py`](../src/opnsense/scripts/xgs/plugins.py) `check-start` | `updates/pluginsCheck` |
| `xgs plugins update` | `%s` | Start one plugin's own self-update, detached; the installer restarts configd and the web GUI | [`plugins.py`](../src/opnsense/scripts/xgs/plugins.py) `update` | `updates/pluginsUpdate` |
| `xgs plugins install` | `%s` | Fetch the plugin's latest release's own self-update and run it, detached; the installer restarts configd and the web GUI | [`plugins.py`](../src/opnsense/scripts/xgs/plugins.py) `install` | `updates/pluginsInstall` |
| `xgs plugins update-all` |  | Start each offered plugin's own self-update, one after the other, detached | [`plugins.py`](../src/opnsense/scripts/xgs/plugins.py) `update-all` | `updates/pluginsUpdateAll` |
| `xgs update log` |  | The last update's log | [`update.py`](../src/opnsense/scripts/xgs/update.py) `log` | `updates/log` |
| `xgs apply` |  | Write each setting of the coprocessor's settings page where it takes effect | `/usr/local/bin/php` [`apply.php`](../src/opnsense/scripts/xgs/apply.php) | `offload/apply`, `settings/applyRecommended` |
| `xgs ports` |  | Report the front ports, the expansion module and the switch chip as JSON | [`portmap.py`](../src/opnsense/scripts/xgs/portmap.py) | `flows/search`, `ports/get`, `ports/search`, `transceivers/search` |
| `xgs ipsec` |  | Report the engine's associations and counters as JSON | [`ipsec.py`](../src/opnsense/scripts/xgs/ipsec.py) | `ipsec/associations`, `ipsec/counters`, `ipsec/get`, `ipsec/profile` |
| `xgs reassign` |  | Remove the first-boot assignment's mark | `/bin/sh` [`reassign.sh`](../src/opnsense/scripts/xgs/reassign.sh) | `settings/reassign` |
| `xgs report collect` |  | Find new problems on this appliance and send them if sending is automatic | [`reporter.py`](../src/opnsense/scripts/xgs/reporter.py) `collect` | `reports/collect` |
| `xgs report list` |  | The problem reports and the reporting mode, as JSON | [`reporter.py`](../src/opnsense/scripts/xgs/reporter.py) `list` | `reports/search`, `reports/state` |
| `xgs report show` | `%s` | Exactly what is sent for one problem report | [`reporter.py`](../src/opnsense/scripts/xgs/reporter.py) `show` | `reports/show` |
| `xgs report send` | `%s` | Send one problem report to the relay now | [`reporter.py`](../src/opnsense/scripts/xgs/reporter.py) `send` | `reports/send` |
| `xgs report dismiss` | `%s` | Forget one problem report until it happens again | [`reporter.py`](../src/opnsense/scripts/xgs/reporter.py) `dismiss` | `reports/dismiss` |
| `xgs report manual` | `%s` | Queue a problem report written by the owner | [`reporter.py`](../src/opnsense/scripts/xgs/reporter.py) `manual` | `reports/manual` |
| `xgs report acknowledge` |  | The owner has seen the reporting setting; the notice goes away | [`reporter.py`](../src/opnsense/scripts/xgs/reporter.py) `acknowledge` | `reports/acknowledge` |
| `xgs transceivers show` |  | Report the modules in the front cages and their diagnostics, as last read | [`transceivers.py`](../src/opnsense/scripts/xgs/transceivers.py) `show` | `transceivers/get`, `transceivers/search` |
| `xgs portstats show` |  | Report the switch's counters for each panel port, as last read, as JSON | [`portstats.py`](../src/opnsense/scripts/xgs/portstats.py) `show` | `ports/counters` |
| `xgs portstats collect` |  | Ask the coprocessor for the switch's counters for each panel port, keep them, as JSON | [`portstats.py`](../src/opnsense/scripts/xgs/portstats.py) `collect` | `ports/countersRead` |
| `xgs poe show` |  | Report the PoE ports, their power and what the controller detects, as JSON | [`poe.py`](../src/opnsense/scripts/xgs/poe.py) `show` | `poe/set`, `ports/poe` |
| `xgs poe apply` |  | Switch each PoE port off or on as XGS: Ports has it, and report what reads back | [`poe.py`](../src/opnsense/scripts/xgs/poe.py) `apply` | `poe/set` |
| `xgs poe cycle` | `%s` | Switch one PoE port's power off and, three seconds later, on again | [`poe.py`](../src/opnsense/scripts/xgs/poe.py) `cycle` | `poe/set` |
| `xgs transceivers collect` |  | Read the modules in the front cages and their diagnostics on the coprocessor now | [`transceivers.py`](../src/opnsense/scripts/xgs/transceivers.py) `collect` | `transceivers/refresh` |
| `xgs bundle` |  | Make a cleaned support bundle and print it as base64 JSON | [`bundle.py`](../src/opnsense/scripts/xgs/bundle.py) | `reports/bundle` |
| `xgs flows` |  | Report the connections the coprocessor forwards by itself, from the driver's table, as JSON | [`flows.py`](../src/opnsense/scripts/xgs/flows.py) | `flows/get`, `flows/left`, `flows/search` |
| `xgs flowsummary` |  | The figures of the connections the coprocessor forwards, without the table, for the dashboard | [`flows.py`](../src/opnsense/scripts/xgs/flows.py) `summary` | `flows/summary` |
| `xgs flowrelease` | `%s %s` | Take one connection out of the coprocessor and keep it with the host until pf lets it go | [`flows.py`](../src/opnsense/scripts/xgs/flows.py) `release` | `offload/release` |
| `xgs emmc` |  | The wear the system disk's eMMC estimates for itself, and the settings that write less to it, as JSON | [`emmc.py`](../src/opnsense/scripts/xgs/emmc.py) | `status/emmc` |
| `xgs healthhistory` |  | The coprocessor's load, memory and connections in hardware over seven days, for the Overview's graphs | [`health.py`](../src/opnsense/scripts/xgs/health.py) `history` | `status/history` |
| `xgs ftwstatus` |  | The XGS 3300's fail-to-wire pair: armed, normal or bypass, its watchdog and last trigger | `/bin/sh` [`ftw-status.sh`](../src/opnsense/scripts/xgs/ftw-status.sh) `-k 2>&1` | `ports/ftw` |
| `xgs coprocessor show` |  | Report the coprocessor's software versions, its chips, its flash and its eMMC, as last read | [`coprocessor.py`](../src/opnsense/scripts/xgs/coprocessor.py) `show` | `status/coprocessor`, `updates/coprocessor` |
| `xgs coprocessor collect` |  | Ask the coprocessor for its software versions, chips, flash and eMMC, read-only, and keep them | [`coprocessor.py`](../src/opnsense/scripts/xgs/coprocessor.py) `start collect` | `status/coprocessor`, `updates/coprocessor` |
| `xgs coprocessor slots` |  | Open each eMMC partition nothing has mounted read-only for a moment and report what it holds | [`coprocessor.py`](../src/opnsense/scripts/xgs/coprocessor.py) `start slots` | `status/coprocessor` |
| `xgs coprocessor ping` | `%s %s` | Have the coprocessor send a ping, over the management link, and report what it printed | `/bin/sh` [`mgmt-link.sh`](../src/opnsense/scripts/npuctl/mgmt-link.sh) `ping` | `ping/ping` |
| `xgs fpcounters show` |  | Report the coprocessor's fast-path counters that are not zero, named for its software, as JSON | [`fpcounters.py`](../src/opnsense/scripts/xgs/fpcounters.py) `show` | `status/fastpath` |
| `xgs fpcounters clear` |  | Zero the coprocessor's fast-path counters, then report the ones not zero, as JSON | [`fpcounters.py`](../src/opnsense/scripts/xgs/fpcounters.py) `clear` | `offload/fpclear` |
| `xgs boot list` |  | The boot records, the boot screen's settings and whether its lines are in place, as JSON | [`bootscreen.py`](../src/opnsense/scripts/xgs/bootscreen.py) `list` | `boot/list` |
| `xgs boot show` | `%s %s` | One boot record's stages, or one of its files, as JSON | [`bootscreen.py`](../src/opnsense/scripts/xgs/bootscreen.py) `show` | `boot/show` |
| `xgs boot export` | `%s %s` | One boot record as text, JSON or HTML, cleaned as the problem reports are | [`bootscreen.py`](../src/opnsense/scripts/xgs/bootscreen.py) `export` | `boot/export` |
| `xgs boot keep` | `%s %s` | A boot record kept until it is deleted, or let go with the others | [`bootscreen.py`](../src/opnsense/scripts/xgs/bootscreen.py) `keep` | `boot/keep` |
| `xgs boot delete` | `%s` | A boot record deleted | [`bootscreen.py`](../src/opnsense/scripts/xgs/bootscreen.py) `delete` | `boot/delete` |
| `xgs boot settings` | `%s` | The boot screen's lasting choices, read, or written from base64 JSON | [`bootscreen.py`](../src/opnsense/scripts/xgs/bootscreen.py) `settings` | `boot/settings` |

## Sysctls

What the drivers make under each device's node, read with `sysctl` and, where *access* says so,
set with it. Each row is a `SYSCTL_ADD_*` call in the driver, its node followed through the code
that hands it on; a `<name>` is one node for each of a set - each facility, each front port, each
ring - named at run time. *Type* is sysctl's; *temperature (IK)* is tenths of a kelvin, as `sysctl`
prints it in degrees Celsius. Read the descriptions as the drivers' own: several name the issue or
the page their value comes from.

### `dev.octep.0`, the OCTEON TX driver

635 sysctls from [`octep.c`](../contrib/octep/octep.c), [`octep_dp.c`](../contrib/octep/octep_dp.c), [`octep_ipsec.c`](../contrib/octep/octep_ipsec.c), [`octep_nwa.c`](../contrib/octep/octep_nwa.c), [`octep_rpc.c`](../contrib/octep/octep_rpc.c), [`octep_sdp.c`](../contrib/octep/octep_sdp.c); the names below follow `dev.octep.0.`.

| `dev.octep.0.` ... | type | access | what it is |
|:---|:---|:---|:---|
| `<facility>` | node |  | facility |
| `<facility>.dbell_count` | uint | read | how many h2t SPIs |
| `<facility>.dbell_start` | uint | read | first h2t SPI |
| `<facility>.offset` | uint | read | offset inside BAR2 |
| `<facility>.probe` | string | read | has the coprocessor put anything in this window yet |
| `<facility>.size` | uint | read | bytes |
| `barmap_offset` | uint | read | offset of the barmap inside BAR2 |
| `barmap_version` | uint | read | (major &lt;&lt; 16) \| minor |
| `dbells_rung` | u64 | read | host-to-target doorbells this driver has rung |
| `dp` | node |  | one SDP datapath ring pair - allocated only when asked |
| `dp.accel_dir` | uint | read-write | which direction of a connection may be accelerated: 0 either, 1 only the original (opener to responder), 2 only the reply. An instrument for telling the two halves' faults apart, not a setting to leave on |
| `dp.accel_half` | uint | read-write | allow a connection to be programmed with only the direction in hand when the other has not been punted yet. Off: it waits for both, because a half-offloaded connection is handed back by the fast path within a few frames. An instrument, not a setting |
| `dp.accelerate` | string | read | read this to accelerate the flow of the last punted frame: the slot from its metadata, the verdict and the translation from pf, the next hop from the host's own route and ARP. Reports what it did or why it could not. A read with side effects, deliberately, and one read programs ONE direction: a connection offloaded in one direction only is reclaimed by the fast path within a few frames, so read it twice back to back - once the first direction is in hardware, the frame being punted is the other one |
| `dp.ack_cnts` | uint | read-write | write the packet count back to R_OUT_CNTS when a ring is serviced. The vendor's host driver keeps a shadow and subtracts, and writes the register perhaps never; the register is free-running and its top bits are flags, so a bare count writes zeros over them. 1 is what this driver has always done |
| `dp.auto` | uint | read-write | make a flow every second without being asked, from whatever the last punted frame was. Off, and it should stay off until accelerate has been run by hand for a while: every piece of it is tested and the combination is not, and a combination that is wrong is wrong on every connection at once |
| `dp.auto_full` | u64 | read | times the flow table had no room |
| `dp.auto_gone` | u64 | read | flows taken out of MF_ACTIVE because pf no longer had their state |
| `dp.auto_made` | u64 | read | flows programmed without being asked |
| `dp.bridge_flows` | uint | read-write | 1 (the default): a connection a bridge carries - addressed to another machine, its two directions on two ports of one bridge - is made a bridged flow: each direction out of the port the other comes in on, its frames' MACs and TTL left as they are (discovery 9, issue 723). 0: every such connection stays with the host, whose bridge carries it |
| `dp.cand_age` | uint | read-write | seconds a candidate may be old and still stand for the other direction of a connection that is being made; 0 for no limit. The identity in it is the fast path's to expire, and a place keeps its tuple until the slot needs the room |
| `dp.cand_aged` | u64 | read | times a connection was not made because the other direction's candidate was there and older than dp.cand_age allows |
| `dp.cand_clash` | u64 | read | writers that found a slot's word taken and gave up: another ring, the drain, the reader of the other direction or dp.cand_table was inside. It costs that frame's candidate, and its kick or its FIN mark if it had one |
| `dp.cand_evicted` | u64 | read | candidates overwritten before the poll had read them by a frame of ANOTHER tuple: every place of the slot was taken and this one was written longest ago, to the tick - more busy tuples in a slot than it has places, inside one poll. It does not see a candidate the poll had already read making room, which can still cost a connection its other direction; the sign of that is flow_wait_other climbing while this stands still |
| `dp.cand_kept` | u64 | read | slots of the candidate table that were not emptied when the flows were discarded, because their word stayed taken |
| `dp.cand_known` | u64 | read | candidates whose flow the table already had, dropped without a command |
| `dp.cand_lost` | u64 | read | candidates overwritten before the poll had read them, by a frame of their own tuple or of another. Those by their own tuple - every frame after the first since the candidate was last read - are this less cand_evicted |
| `dp.cand_pushed` | u64 | read | punted frames written to the candidate table: every punted IPv4 frame that carries a flow identity, less the clashes |
| `dp.cand_table` | string | read | the candidate table: every place that has been written to - its slot and place, the tuple, how long ago its last frame came, whether it has been taken by the poll or by a run, its count of frames, the microflow identity the frame carried, and the port and VLAN they come by, each with a place of its own. A slot whose word stayed taken prints as busy |
| `dp.cand_taken` | u64 | read | candidates the poll turned into flows |
| `dp.capture_auto` | uint | read-write | 1 (the default): while a packet capture runs on a front port - a BPF descriptor on the port that asked for promiscuous mode itself (the 'p' of netstat -B), as tcpdump does unless run with -p and hostwatch and a DHCP client never do - the fast path is asked for its copies of what it forwards (fw_cfg's FP_PKT_DUMP, ORed into the owner's word and never clearing a bit of it), and they are given up again about 5 seconds after the last capture is seen. Nothing is asked while the owner's word has offloading off or the copies on. 0: the owner's word alone decides, as before, and copies the driver asked for are given up at the next poll |
| `dp.capture_auto_failed` | u64 | read | writes of the word for them the fast path refused or did not answer; a poll asks again about 5 seconds later, without a line in the log |
| `dp.capture_auto_off` | u64 | read | ... and turned off again: no capture seen for about 5 seconds, capture_auto set to 0, or the owner's word now giving the copies itself or offloading nothing |
| `dp.capture_auto_on` | u64 | read | times the copies were turned on for a packet capture, and the fast path took the word |
| `dp.capture_auto_portpromisc` | u64 | read | ... of those, polls with such a listener on a port in promiscuous mode for another reason - a bridge member's hostwatch: what was taken for a capture before 2026-11-13 |
| `dp.capture_auto_seen` | u64 | read | polls, about one a second, that found a packet capture on a front port |
| `dp.capture_auto_set` | int | read | 1 while the word the fast path last took carries the copies the driver asked for, for a capture; 0 when it does not |
| `dp.capture_auto_unneeded` | u64 | read | polls that found a capture and asked for nothing: the owner's word, as the fast path last took it, had the copies on already, or offloading off - nothing in hardware |
| `dp.capture_auto_unpromisc` | u64 | read | polls that found no capture but BPF listeners that did not ask for promiscuous mode - hostwatch, a DHCP client, tcpdump -p - and did not take them for one |
| `dp.closing_check` | uint | read-write | 1 (the default): a FIN or a RST of a connection in hardware whose window is checked, or that was revived with its numbers (dp.tcp_revive 3), is held and judged by the fast path's numbers as pf judges one by its own - a blind reset is refused as pf refuses it for a connection it follows (issue #679). 0: handed up at once, to a sloppy state that takes it at its word |
| `dp.closing_checked` | u64 | read | FINs and RSTs judged by the fast path's numbers |
| `dp.closing_dropped` | u64 | read | FINs and RSTs that went no further unjudged: more at a time than can wait, a first fragment - more of those than are kept, or one that ends before the ports - or one whose TCP header is not whole |
| `dp.closing_followed` | u64 | read | of dp.closing_checked, those of a connection revived with its numbers and the check off (dp.tcp_revive 3) |
| `dp.closing_gate` | uint | read-write | 1 (the default): the same look once more in front of pf, at what comes by another interface or was on its way to pf when its connection went into hardware. 0: at the receive rings alone |
| `dp.closing_gated` | u64 | read | FINs and RSTs held in front of pf (dp.closing_gate): judged as those of dp.closing_checked are |
| `dp.closing_other` | u64 | read | FINs and RSTs on the four numbers of a connection in the table but of a newer connection, handed up for pf to judge by their own state |
| `dp.closing_passed` | u64 | read | FINs and RSTs of such a connection handed up without them - the numbers not had, or those of a connection revived with the check off while dp.tcp_follows is 0 |
| `dp.closing_refused` | u64 | read | of dp.closing_checked, those refused, which went no further: a stranger's, if the numbers are right |
| `dp.closing_syn` | u64 | read | SYNs that waited behind a held FIN or RST on the same four numbers: the next connection on a port its client uses again at once |
| `dp.closing_waited` | u64 | read | FINs and RSTs of no connection in the table that waited while the numbers of one just taken out were given to pf (dp.tcp_revive 3) |
| `dp.cmd` | uint | read-write | the control message to send: 4 is RX_CTL, which is what the vendor sends from its interface open and stop handlers |
| `dp.cmd_fsz` | uint | read-write | 16 builds the instruction the way the vendor builds a control packet, with no PKI header; anything else uses 28, the same front size a data packet uses here |
| `dp.cmd_more` | uint | read-write | how many extra eight-byte words follow the command word; zero for RX_CTL |
| `dp.cmd_p1` | uint | read-write | param1; for RX_CTL the interface index |
| `dp.cmd_p2` | uint | read-write | param2; for RX_CTL 1 starts and 0 stops |
| `dp.cmd_p3` | uint | read-write | param3, unused by RX_CTL |
| `dp.cmd_post` | int | write | write 1 to post the control message |
| `dp.cmsg_count` | uint | read-write | how many entries, at most 16 |
| `dp.cmsg_last` | string | read | each type's last control message from the coprocessor, as hex after its Ethernet header |
| `dp.cmsg_port` | uint | read-write | the port tag in every entry |
| `dp.cmsg_post` | int | write | write 1 to post the control message |
| `dp.cmsg_rx` | string | read | the coprocessor's control messages read on arrival, by type, and of its connection counts how many were applied to a connection here, how many named one gone, and how many messages could not be read to their end |
| `dp.cmsg_type` | uint | read-write | the control message type; 7 is the port speed notification, the one the host sends |
| `dp.cmsg_value` | uint | read-write | the value in every entry; a speed, for type 7 |
| `dp.conn_luid` | string | read-write | an instrument (discovery 5): write "&lt;index&gt; &lt;user&gt;" to set a connection's live user in place, the entry read back after; reading shows the last result |
| `dp.conn_max` | uint | read | how many connections this table can hold: the host's bound (hw.octep.flow_max, else 2000000 or what a 16th of the memory holds), capped by the board's |
| `dp.conn_qos` | string | read-write | an instrument (discovery 6): write "&lt;index&gt; &lt;priority 0\|1&gt; [&lt;valid 0\|1&gt; [&lt;meter&gt; [&lt;directions 1\|2\|3&gt;]]]" to set a connection's QoS words in place, read back after |
| `dp.conn_rest` | uint | read-write | seconds a slot of the table is not used again after a connection that was let go without the coprocessor saying what it had counted last, 3 by default: what it counted comes with its next message, about once a second, and goes to that connection. 0: used again at once, and the next connection may be given it, for measuring what this one is for |
| `dp.conn_rest_cut` | u64 | read | slots used before their rest was over, because none else was free |
| `dp.conn_resting` | uint | read | slots at rest now |
| `dp.copies_gate` | uint | read-write | 1 (the default): while the fast path is asked for copies of what it forwards - for a packet capture, or by rpc.fw_cfg - a connection whose frames it may have to cut into fragments stays with the host: one arriving by a port of a larger MTU than it leaves by, and any through an IPsec tunnel. One in hardware is given back before the copies are asked for. A fragment it sets out to copy ends the fast path's program, and with it the traffic of every port until the coprocessor has restarted. 0: such connections are made as always, for measuring what this one is for |
| `dp.copies_given` | u64 | read | connections taken out of hardware for it, and given back to the host |
| `dp.copies_held` | u64 | read | times the copies were wanted and the word was not sent, because such a connection could not be taken out or was still being made: the coprocessor did not answer |
| `dp.copies_kept` | u64 | read | connections not made in hardware for copies_gate; each counted once |
| `dp.copies_shut` | int | read | 1 while copies_gate keeps such connections with the host: the copies asked for, or not known to be off - until the first word of configuration is accepted, and after one with them until the next without them is; 0 while they are off |
| `dp.credit_capped` | u64 | read | service passes whose credit was cut to keep a ring at or under its grant |
| `dp.credit_unit` | uint | read | doorbell units returned for each buffer taken: 1, which is what the block spends on one. It was a setting, and 16, with the credit cut back to a ceiling of sixteen rings - credit for the block to write round a full ring. It only reports now |
| `dp.dport` | uint | read-write | irh.dport, the egress port the far side should use: 0 the switch uplink, 1 and 2 the two coprocessor MACs. Zero is not neutral - see octep.h |
| `dp.drop_held` | u64 | read | sweep passes that kept a dropped connection pf no longer holds, its frames still coming |
| `dp.dscp_pf` | uint | read-write | 1 (the default): connections are made with pf's DSCP mark - a set-tos rule, OPNsense's normalization "DSCP" - for the fast path to write into every frame as pf would. 0: made without it, their frames leaving as they came, as before (discovery 8) - which is how the mark's effect is measured. 2: as 1, and a connection that leaves encrypted is made with a mark other than 0 as well - its packets carry the mark, the tunnel's own header a DSCP of 0 |
| `dp.dst_mac` | string | read-write | the test frame's destination. All zeros means broadcast, which is what every earlier measurement used and which the fast path counts as a class of its own |
| `dp.fast` | uint | read-write | a punted frame that belongs to a connection in the flow table is acted on at once, from the receive path, instead of at the next one-second poll: the connection the fast path gave back, or the direction whose microflow it expired. 1 by default; 0 leaves it all to the poll, which is how the difference is measured |
| `dp.fast_kicks` | u64 | read | times the receive path asked for a run |
| `dp.fast_made` | u64 | read | connections made by a run, between polls |
| `dp.fast_make` | uint | read-write | a connection is made between polls, when one of its directions has had a run of frames punted, instead of at the next one-second poll: TCP and UDP, at most dp.fast_make_per_run a run and dp.fast_make_per_sec a second, whose defaults are 16 and 8000. 1 by default; 0 leaves the making to the poll, which is how the difference is measured. Needs dp.fast |
| `dp.fast_make_log2` | uint | read-write | how many frames one tuple must have had punted since it took its place in the candidate table before that is asked for, as a power of two: 4 is sixteen. It is asked again each time the count doubles. An instrument |
| `dp.fast_make_per_run` | uint | read-write | connections one run may try to make: 16 is about a millisecond of the lock in one go |
| `dp.fast_make_per_sec` | uint | read-write | connections the runs between two polls may make: each holds the transmit path's lock for three commands, 62 us measured, so 8000 is half a second of it |
| `dp.fast_make_refused` | u64 | read | attempts by a run that made nothing; the candidate's slot - every tuple in it - is then left to the poll until the poll has been round |
| `dp.fast_make_spent` | u64 | read | times a run passed over a candidate that had been asked for because the run's or the second's budget was spent. Once a run, so one asking can be counted many times |
| `dp.fast_make_tries` | u64 | read | attempts runs have spent on a connection the table did not hold |
| `dp.fast_runs` | u64 | read | runs it got |
| `dp.fast_scans` | u64 | read | times a run between polls searched the table for a candidate nobody had asked about and found no connection: the hot table's bucket was another connection's |
| `dp.flow_attached` | u64 | read | second directions attached to a connection already in hardware |
| `dp.flow_bridged` | u64 | read | connections made as bridged flows |
| `dp.flow_bridged_kept` | u64 | read | times a bridged connection was left to the host's bridge - dp.bridge_flows 0, a group address, a translation or a tunnel, or its two directions not on two ports of one bridge - an attempt each, so one connection's frames count more than once |
| `dp.flow_closing` | u64 | read | connections found given back after a frame of theirs with FIN or RST had been handed up: ending, and taken out |
| `dp.flow_divert_kept` | u64 | read | times a connection was left to the host because a rule hands its packets to a program on it (divert-to), as OPNsense's Intrusion Detection in Divert mode - an attempt each, so one connection's frames count more than once |
| `dp.flow_dropped` | u64 | read | connections dropped on the coprocessor by their verdict (flow_verdict 1) |
| `dp.flow_dscp` | u64 | read | connections made with pf's DSCP mark in their microflows, for the fast path to write into every frame as pf would |
| `dp.flow_dscp_kept` | u64 | read | times a connection was not made because of pf's DSCP mark - an IPv6 one, one that leaves encrypted with a mark other than 0, or a mark that sets the ECN bits as well - an attempt each, so one connection's punted frames count more than once |
| `dp.flow_exclude` | string | read-write | addresses, networks and ports never offloaded, as scripts/xgs/flow_exclude.php writes the owner's list: a4:&lt;8 hex digits&gt;/&lt;length&gt;, a6:&lt;32 hex digits&gt;/&lt;length&gt; and p:&lt;port&gt;, separated by spaces. A list that does not parse is refused whole; one that does takes out at once what it names. Empty is none |
| `dp.flow_excluded` | u64 | read | times a connection was not made, or was taken out, because the owner keeps it with the host - an attempt each, so one connection's punted frames count more than once |
| `dp.flow_forgot` | u64 | read | entries dropped from this table because a ruleset reload discarded the whole of the far side's - see rpc.fw_rev_bump |
| `dp.flow_nat_both` | u64 | read | attempts to make a connection pf translates at both ends, its source and its destination - as NAT reflection does: the host keeps it |
| `dp.flow_nonhop` | u64 | read | attempts that found no next hop for the frame's direction |
| `dp.flow_nostate` | u64 | read | attempts to make a connection that found no pf state for the frame's tuple |
| `dp.flow_other_closing` | u64 | read | attempts put off because the other direction had carried a FIN or RST not yet read |
| `dp.flow_pending` | u64 | read | connections found RECLAIM_PENDING on the far side and taken out for it |
| `dp.flow_port_down` | u64 | read | connections taken back to the host because a front port one of their directions leaves by lost its link (octep_dp_port_down), or is in a lagg that does not send by it: the other end took it out of its LACP group, or another port of a failover is in use (octep_lagg_look) |
| `dp.flow_ppp_refused` | u64 | read | attempts whose route leaves by a PPP link - PPPoE, PPTP or L2TP: the coprocessor is given nothing that can carry a PPP header, so the host keeps the connection. Counted in flow_nonhop as well |
| `dp.flow_rc_refused` | u64 | read | programming requests the far side answered with a non-zero rc; the entry was freed |
| `dp.flow_reclaimed` | u64 | read | connections the far side agreed to reclaim when they were taken out |
| `dp.flow_release` | string | read-write | write a connection's index (dp.flow_table's first column) to hand it back to the host and keep it there until pf lets its state go; "&lt;index&gt; &lt;rev&gt;", with the rev the table prints beside it, refuses an index given to another connection since. Reading shows what the last write did |
| `dp.flow_released` | u64 | read | connections handed back to the host one at a time, from the Flows page |
| `dp.flow_revived` | u64 | read | connections found given back by the retransmission rule and rewritten in place |
| `dp.flow_rt` | u64 | read | connections made with a next hop a firewall rule names - pf's route-to or reply-to - in place of the main routing table's route (#1182) |
| `dp.flow_rt_kept` | u64 | read | times a connection a rule sends by a gateway was left to the host - a dup-to, a gateway of the other family or none, two gateways for one direction, or a bridged or tunnelled connection - an attempt each, so one connection's frames count more than once |
| `dp.flow_table` | string | read | every accelerated connection: its index and revision, and per direction its ingress tuple, the microflow slot and revision the fast path gave it, whether it is active, its next hop, the front port its frames arrive on and how many were handed back |
| `dp.flow_table_from` | u32 | read-write | where dp.flow_table_page starts: the connections below this place in the live list, 4294967295 for all of them; each page names the place the next one starts from |
| `dp.flow_table_page` | string | read | the table past its first page: as many connections as dp.flow_table prints, from dp.flow_table_from down the live list and each as dp.flow_table prints it, then the place the next page starts from or that this is the last (by name only: skipped by sysctl -a) |
| `dp.flow_tag` | string | read-write | a rule's tag the owner keeps with the host: a connection any of whose pf states carries it is not made. Letters, digits, _, - and ., up to 63; empty is none. As scripts/xgs/flow_exclude.php writes XGS: Settings' one |
| `dp.flow_tagged` | u64 | read | times a connection was not made because a rule tagged it with dp.flow_tag |
| `dp.flow_timeout` | uint | read-write | seconds a microflow this driver makes may stay idle before the fast path expires it (the mflow_timeout word of every FLOW_CREATE_FP and MFLOW_PROGRAM from here on; flows already made keep theirs). Measured at 60: both microflows of a data-carrying connection went fw_valid 0 between 53 and 63 s of silence. 0 means the default, 60 |
| `dp.flow_tuple_mismatch` | u64 | read | frames whose tuple was not what pf's state implied for their direction. Zero on a plain connection; anything else falsifies the derivation and names the connection to read - but one that arrived with the addresses a translated connection's frames leave with, which makes no connection |
| `dp.flow_unsettled` | u64 | read | attempts to make a connection that were put off because pf's states for it were not on their long timer: a TCP handshake not through or a connection closing, a UDP flow of which one side has been seen only once. One per attempt, not per connection |
| `dp.flow_v6_refused` | u64 | read | IPv6 connections left to the host: translated, or covered by an IPsec policy |
| `dp.flow_verdict` | string | read-write | write "&lt;index&gt; &lt;verdict&gt; [&lt;rev&gt;]" to change a connection's verdict on the coprocessor: 0 hands its frames to the inspector's virtual function, 1 drops them there, 2 forwards them again - only for a connection made with mflow_action 2 and the fast path's IPS switch on, any other is refused; with the rev dp.flow_table prints beside the index, an index given to another connection since is refused. Reading shows what the last write did |
| `dp.flow_vlan` | u64 | read | connections made with a VLAN in a direction - arriving tagged, or leaving by a VLAN |
| `dp.flow_wait_other` | u64 | read | attempts put off for want of the other direction: no place of its slot held a candidate for it that could be used - never punted, made room for another tuple, older than dp.cand_age allows, unusable as it stood, or the slot's word stayed taken. A connection that never leaves this has its other direction arriving where this driver does not see it, or shares its slot with more busy tuples than the slot has places: dp.cand_table shows the slot |
| `dp.flows` | uint | read | connections currently accelerated, each with one or two directions in hardware |
| `dp.hold_ring` | int | read-write | A TEST, never on a firewall in service: write a ring number to hold its busy flag as a servicer inside it would, so a detach, dp.stop or dp.if_del is seen to refuse; -1 lets it go. The ring's frames wait while it is held |
| `dp.hold_skipped` | u64 | read | makes not tried while a connection's wait ran |
| `dp.hw_behind` | u64 | read | statistics messages sent before a reclaim and read after its answer: passed over |
| `dp.hw_counted` | u64 | read | connection counts from the coprocessor applied to this table since attach |
| `dp.hw_pf_conns` | u64 | read | connections whose counts were added to pf |
| `dp.hw_pf_final` | u64 | read | connections taken out whose last counts went to pf with the take-back (issue #1189), and once more for one whose slot rested for the rest of them (conn_rest) |
| `dp.hw_pf_lost` | u64 | read | connections taken out whose last counts were lost: the queue to pf was full |
| `dp.hw_pf_states` | u64 | read | pf states those counts were added to |
| `dp.hw_tail` | u64 | read | reclaims whose answer gave the connection what the fast path counted after its last statistics message (issue #1189) |
| `dp.hw_tail_answer` | uint | read-write | 1 (the default): a reclaim's answer says what the fast path counted last for the connection, on the vendor version it has been read on, 22. 0: it is not taken there either, as on the others, for measuring what conn_rest is for |
| `dp.hw_tail_late` | u64 | read | statistics messages that brought the last counts of a connection while its slot rested |
| `dp.hw_tail_nobody` | u64 | read | counts given to no connection, because part of them may be another's: the first of a slot used before its rest was over |
| `dp.hw_tail_odd` | u64 | read | reclaim answers behind the slot's last statistics message: not taken |
| `dp.hw_tail_unasked` | u64 | read | connections taken out with no reclaim asked: the far side had let them go already, or held another in their place |
| `dp.hw_tail_unread` | u64 | read | reclaims whose answer was not taken for the last counts: hw_tail_answer 0, a vendor version it has not been read on, or a shorter one |
| `dp.hw_to_pf` | uint | read-write | 1: every few seconds, add what the coprocessor counted for each connection to its pf states and the rule that passed it, as its packets would have; 0 off (until measured) |
| `dp.if_add` | uint | write | write a pport tag to present that front port to the stack as an interface. The tag is the one its LIF was installed against, and an arriving frame carries it, so a frame names its own interface. Only while up |
| `dp.if_del` | int | write | write 1 to take every front-port interface away |
| `dp.if_iface` | uint | read-write | the logical interface index the next dp.if_add belongs to. Leave it at 0xffffffff and the interface follows no LIF, so its forwarding mode is never set |
| `dp.if_label` | string | read-write | the name the next dp.if_add gives its interface: the label on the metal, from the model's table or, for an expansion module's port, the coprocessor's board file. Left empty, a port is named from its tag as on the XGS 3300's panel; cleared by each if_add |
| `dp.if_port` | uint | read-write | which NetAgent port the next if_add belongs to, for reading its MAC. Left at 0xffffffff it uses the tag, which is right only where the two coincide - they do for the direct SFP+ cages and they do not for the switch uplink, which is port 0 |
| `dp.if_unit` | uint | read-write | the unit the next dp.if_add gives its interface, oxp and this number: the port's place, as bringup.sh gives it. Left at 0xffffffff it is the number of interfaces made before it, as every unit was until 2026-11-06; a unit another interface has, or one of 32 or more, is refused. Cleared by each if_add |
| `dp.intr_drained` | u64 | read | passes beyond the first inside one hold of a ring that still took packets, by the handler or by any other servicer - the empty pass that ends the loop is not one of them, so four productive passes add three. It climbs under load, because the block's write is a DMA and frames land while the handler is running: a second pass that finds three more frames is an ordinary one, not a burst the first could not drain. The stall this loop exists for showed itself in R_OUT_CNTS left above the interrupt level, not here |
| `dp.intr_taken` | u64 | read | how many times a ring's MSI-X handler has run, across every hooked ring |
| `dp.ips_back` | u64 | read | of those, handed back to the fast path |
| `dp.ips_cut` | u64 | read | of those, set to forward once inspected |
| `dp.ips_depth` | u64 | read-write | bytes of a connection the inspector lets through before it is set to forward; 0 inspects it for good |
| `dp.ips_dropped` | u64 | read | of those, dropped here |
| `dp.ips_given` | u64 | read | inspected connections given back to the host for the same reason after they were made, that frame lost |
| `dp.ips_kept` | u64 | read | connections kept with the host while new ones are made inspected, because a frame longer than oxips0 takes came on them. Each once, when it was to be made, and not again while that stays so |
| `dp.ips_long` | u64 | read | frames longer than oxips0 takes, which is one receive buffer, dropped |
| `dp.ips_look_found` | u64 | read | visits made because a frame was there |
| `dp.ips_look_taken` | u64 | read | what those visits took |
| `dp.ips_look_us` | uint | read-write | microseconds between the looks at the inspector's ring while its frames come: the ring is the virtual function's and has no interrupt here. Further apart once none has come for a hundredth of a second, and none after a second. 0: the watchdog's look alone, one or two ticks late for every frame |
| `dp.ips_looks` | u64 | read | looks at the inspector's ring (ips_look_us) |
| `dp.ips_loop` | uint | read-write | while nothing reads oxips0: 1 hands every frame the fast path sends the inspector straight back and makes new connections to forward, as without an inspector; 0 drops them, and keeps new connections with the host while dp.ips_new is 1 (discovery 4, with the inspector's function) |
| `dp.ips_made` | u64 | read | connections made inspected |
| `dp.ips_new` | uint | read-write | 1 makes new connections inspected - every frame to whatever reads oxips0 until it has let ips_depth bytes through - while something reads it; 0 makes them forward |
| `dp.ips_nomd` | u64 | read | frames let through with no metadata kept for their connection, dropped |
| `dp.ips_passed` | u64 | read | frames the inspector let through oxips0, handed back |
| `dp.ips_pkind` | uint | read-write | the PKIND a frame handed back from the inspector is posted with |
| `dp.ips_rx` | u64 | read | frames the fast path sent the inspector |
| `dp.ips_unkeyed` | u64 | read | frames that were not IP, so had no key, dropped |
| `dp.ips_unread` | u64 | read | connections kept with the host because they are to be inspected, nothing reads oxips0 and dp.ips_loop is 0: each once, and made once something reads it |
| `dp.ips_up` | u64 | read | of those, given to oxips0 for an inspector reading it |
| `dp.istat_clear` | uint | read-write | 1: each pass clears its ring's bit of R_OUT_INT_STATUS before it reads the count, which this driver has always done. 0: the bit is left alone, as the vendor's host leaves it |
| `dp.istat_others` | u64 | read | passes that found other rings' bits in R_OUT_INT_STATUS, which holds a bit for every ring, and left them: every pass used to clear them all (#361) |
| `dp.istat_reset` | u64 | read | passes that found the ring's bit of R_OUT_INT_STATUS set again on the read right after clearing it: a packet landing as the clear went out (#361) |
| `dp.ka_idle` | u64 | read | times a connection was found quiet, or its microflows gone: left to pf's own timer |
| `dp.ka_numbers` | u64 | read | times the keep-alive wrote a connection's TCP numbers into its pf states for pfsync |
| `dp.ka_numbers_failed` | u64 | read | times the fast path did not answer with a connection's TCP numbers |
| `dp.ka_numbers_none` | u64 | read | times the numbers were read and no state took them: none found, one that modulates sequence numbers or timestamps, or numbers that do not look like a window |
| `dp.ka_numbers_unchecked` | u64 | read | times a moving TCP connection had no numbers to give pfsync: made or revived without them (dp.tcp_revive 0 revives so), or those of one revived with the check off not to be relied on; its peer's copy left as pf had it |
| `dp.ka_reads` | u64 | read | microflows read back by the keep-alive |
| `dp.ka_touched` | u64 | read | times a connection was found in use by the coprocessor and pf's states for it were restamped |
| `dp.keep_test` | int | read-write | A TEST, never on a firewall in service: 1 makes every stop take its rings as ones that will not stop, so their memory is kept and never freed - lost until a restart |
| `dp.keepalive` | uint | read-write | keep pf's states alive for connections the coprocessor is still forwarding: every five seconds each connection's microflows are read back, and when they have been used the states are restamped as the packets pf did not see would have restamped them. 1 by default. With 0 a state runs out under a live connection - a UDP flow is taken out about once a minute and comes back with another translated port, a TCP connection that stays busy for a day stops - which is how the difference is measured |
| `dp.kept_bytes` | u64 | read | DMA memory kept rather than freed since attach, because a ring would not stop or the far side did not say it had finished with it (#962); 0 is the normal value |
| `dp.lif_applied` | u64 | read | port counts added to an interface |
| `dp.lif_apply` | uint | read-write | 1: add the coprocessor's port counts - what it forwarded itself, which the interfaces' own counters never see - to those counters; 0 no |
| `dp.lif_counted` | string | read | what the coprocessor forwarded itself on each port (type 0), in and out, since attach - the traffic the interface's own counters do not see |
| `dp.lif_unknown` | u64 | read | port counts for a LIF no interface here has |
| `dp.lif_vlan` | u64 | read | port counts for a VLAN subinterface's LIF |
| `dp.link_extra` | uint | read-write, and a loader tunable | front ports a tick of the link poll reads besides the rotation's port and the lagg members: a port that lost its link while a connection in hardware left by it first, then the ports a connection in hardware leaves by, in turn. 3 by default; 0 is the link poll of 0.2.0-alpha.1.3, the rotation and the lagg members alone, for a comparison and as the way back. Read each tick; also a loader tunable (dev.octep.0.dp.link_extra) |
| `dp.live_uid` | string | read-write | an instrument (discovery 5): write "add &lt;user&gt;" or "del &lt;user&gt;" to set or clear a user's bit in the coprocessor's table of users logged in; reading shows the last result |
| `dp.live_users` | string | read-write | the Captive Portal's clients as live users, a4:&lt;hex&gt;=&lt;user&gt; ... (scripts/xgs/cp_users.py) |
| `dp.look_pba_down` | u64 | read | try 4: the pending bit down while masked - nothing raised for the vector while masked; a message sent on the count's edge and lost before leaves none either |
| `dp.look_pba_up` | u64 | read | try 4: the entry's pending bit up while it was masked - a message raised and held |
| `dp.look_wake` | uint | read-write | what the look tries on a ring holding packets with the count's interrupt bit set, before it visits: 1 RESEND, 2 the ring's status bit cleared, 3 its MSI-X entry masked and put back, 4 the same with the entry's pending bit read while masked (look_pba_up, look_pba_down); then whether the handler ran is kept with the visit in rxpeek_log. 0: nothing |
| `dp.look_wake_us` | uint | read-write | how long, in microseconds, the look waits for the handler after its try (1 to 1000) |
| `dp.look_wakes` | u64 | read | tries the look made at a deaf ring |
| `dp.look_woke` | u64 | read | ... after which the ring's handler ran |
| `dp.luid_table` | string | read | the users 0 to 1023 whose bit is set in the coprocessor's table, read back |
| `dp.meta` | uint | read-write | what goes in the 64 metadata bytes: 0 the walking pattern from 0xc0, which the GPL pport driver writes only into the bytes the vendor's hook did not claim; 1 the sample application's signature 0xa0a1a2a3a4a5a6a7 with the rest zero; 2 all zeros; 3 what the hook itself writes, which is byte 0 set to 1 and the rest zero. 3 is the default and is the only one measured to reach a wire; the others route the frame to encryption and it is dropped - see octep.h |
| `dp.meta_b0` | uint | read-write | in meta mode 3, the value of the metadata type byte; 0 means use the vendor's 1 |
| `dp.meta_tpl` | string | read-write | the 64 metadata bytes as hex, empty for the default. Written over the cleared block before the association handle |
| `dp.mflow_action` | uint | read-write | the action plain connections are made with from now on: 2 IPS, which has the fast path ask each connection's verdict for every frame, so a cut can drop it there; anything else FWD, which never asks. XGS: Settings "Cut in hardware" sets it, at a save and at boot |
| `dp.mflow_dscp` | uint | read-write | the microflows' dscp_override_val, 8 bits, written while dp.mflow_dscp_on is 1 |
| `dp.mflow_dscp_on` | uint | read-write | an instrument (discovery 8): 1 makes connections from now on with dp.mflow_dscp in both microflows' DSCP override, which the fast path writes into every frame, in place of pf's own mark; 0, the default, writes pf's mark where a set-tos rule made one |
| `dp.mirror` | string | read | the fast path's copies of what it forwarded (type 6, sent while fw_cfg has FP_PKT_DUMP): how many arrived for each direction, and what became of them - given to the packet capture of the port they name, or not; and the copies asked for while a capture runs (capture_auto): on or off, the last capture seen, the counts, and the word the fast path last took, the owner's part and the driver's |
| `dp.module_media` | string | read-write | what the module in each cage is: '&lt;interface&gt; &lt;subtype at 1G&gt; &lt;subtype at 10G&gt;', 0 unread |
| `dp.msix` | uint | read-write | write 1 to allocate MSI-X and hook one vector per armed ring, 0 to release them. Ring n is table entry 16 + n, which is the vendor's own arithmetic for this device id. The interrupt levels have to be reachable for anything to fire - see refresh_levels |
| `dp.msix_bound` | uint | read | ring vectors bound to a CPU of their own |
| `dp.msix_count` | int | read | MSI-X messages allocated |
| `dp.msix_moved` | u64 | read | watchdog and look visits that found a ring's MSI-X entry holding an address or data other than the kernel's |
| `dp.msix_spread` | int | read-write | 1: each ring's vector is bound to a CPU of its own when the vectors are hooked, as the vendor's host does; 0 leaves them where the kernel puts them, which was cpu0 for all of them, and a ring's handler waited behind the others' (#361). Read at dp.msix |
| `dp.nat_undone` | u64 | read | frames of translated connections, too long for the port they leave by, that the fast path handed back translated and that got their own addresses back |
| `dp.netmap_cut_refused` | u64 | read | inspected connections whose cut netmap_gate_cut 0 refused - each once; the sweep asks for the cut again once the port leaves netmap mode |
| `dp.netmap_gate` | uint | read-write | 1 (the default): a connection is not made in hardware automatically while a front port either direction enters or leaves by - or the VLAN on it that its frames carry - is in netmap mode: a reader such as Suricata in IPS mode or Zenarmor holds it, and would miss the connection's middle and drop its end (measured on the XGS 136, 2026-11-12). Unless it is made inspected (dp.ips_new; its cut is netmap_gate_cut's); it is made once the port leaves netmap mode. One in hardware already when the port enters netmap mode is given back (netmap_given). By hand (accelerate) it is made all the same, with a warning. 0: made as before |
| `dp.netmap_gate_cut` | uint | read-write | with netmap_gate on, for a connection made inspected (ips_new) that a port in netmap mode carries: 0 (the default) refuses its cut to hardware after ips_depth, so it stays inspected for its whole life - cut, its closing frames came back through the netmap reader, which dropped them (measured on the XGS 136, 2026-11-12); 1 cuts it as before, safe once Suricata's stream.drop-invalid is off. XGS: Settings sets 1 while "Let rejected TCP segments through" is on |
| `dp.netmap_given` | u64 | read | connections in hardware netmap_gate gave back to the host because a port of theirs went into netmap mode after they were made: by the sweep, at an attach, or instead of a revival |
| `dp.netmap_refused` | u64 | read | connections netmap_gate kept with the host - each once, when it was to be made, and not again while the port or VLAN it was kept for stays in netmap mode |
| `dp.nhop_full` | u64 | read | times the next-hop table had no room |
| `dp.nhop_max` | uint | read | how many next hops this table can hold: the host's bound, capped by the board's |
| `dp.nhop_shared` | u64 | read | next hops a connection found already programmed and shared |
| `dp.nhop_table` | string | read | every next hop programmed: index, revision, how many directions name it, the egress interface, the neighbour's address, ours, and the MTU |
| `dp.nhops` | uint | read | next hops currently programmed |
| `dp.ntxq` | uint | read | transmit rings in use besides ring 0, each with its own lock; hw.octep.txq at the loader asks for fewer, 0 for ring 0 alone |
| `dp.oq_behind` | u64 | read | packets taken from a ring whose count no longer held them: its next buffer had been written, and its count had read zero, for two ticks with nothing taken in between. As many are taken as were there when that wait began, in order, and handed up late, not lost; nothing is acknowledged for them. It should not move - a ring gets there only when a count and its buffers disagree |
| `dp.oq_behind_runs` | u64 | read | the passes that took them |
| `dp.oq_bound` | u64 | read | visits that took as many packets as one visit may - sixteen rings' worth for the handler, one for the watchdog, the sysctl and each sweep of a resume - and stopped there; the watchdog is asked for the next tick |
| `dp.oq_busy` | string | read | the quiesce flag and one busy flag per ring. A sample on its own; read after rx_quiesce=1 it is what shows the wait finished |
| `dp.oq_declined` | u64 | read | servicers that found a ring held by another, left it a note and went away |
| `dp.oq_grant` | uint | read-write | the first credit written to R_OUT_SLIST_DBELL when a ring is armed, and the ceiling its credit is held to afterwards. 0 derives it: oq_rsize and oq_wmark less sixteen, which is credit for the buffers the host has taken and no more. The ceiling is read at every pass: lowered on a live ring it holds credit back, which is kept and given when it is raised again; raised, it does nothing until a ring is next armed. A first grant above the derived one has the block write round a full ring over frames nobody has read, and one under oq_wmark is a ring that delivers nothing |
| `dp.oq_handed` | u64 | read | times a servicer leaving a ring found such a note, left since its last pass began, and went round again. An upper bound on the rings that would otherwise have waited for the watchdog: the watchdog leaves one too, finding a handler at work on a ring with nothing waiting |
| `dp.oq_intr_pkt` | uint | read-write | output interrupt packet threshold, the low half of R_OUT_INT_LEVELS. Takes effect on the next refresh_levels |
| `dp.oq_lapped` | u64 | read | passes that read a count larger than the ring: the block had written over buffers the host had not taken. With the grant derived and oq_wmark what the coprocessor holds it should not move; see rx_resync for what follows when it does. Not counted with ack_cnts 0, when the count only ever grows |
| `dp.oq_left_up` | u64 | read | visits that left a ring with nothing in it and its R_OUT_INT_STATUS still set right after the last pass's clear (#361); common, and not by itself a ring left |
| `dp.oq_lose` | uint | read-write | an instrument, and it breaks a ring on purpose: acknowledge this many packets on ring oq_lose_ring without taking them, one for each pass that finds a count. Each leaves that ring one buffer behind the block, which is the fault oq_behind exists to undo and the only way left to make it. Counts down to zero as it is spent |
| `dp.oq_lose_burst` | uint | read-write | how many of oq_lose one pass may spend, at most what it counted; 0 is one. One a pass loses no faster than the way back recovers, so a ring is put far behind only with a burst |
| `dp.oq_lose_ring` | uint | read-write | the ring oq_lose is spent on |
| `dp.oq_rsize` | uint | read-write | how many scatter-list entries to publish in R_OUT_SLIST_RSIZE, in sixteens. The buffers behind them are always allocated in full, so a smaller value simply hides the rest from the block - which is how a ring small enough to force a wrap gets tested. Never larger than they are: that is refused here and again when the ring is started. Only while down |
| `dp.oq_time_threshold` | uint | read-write | output interrupt time threshold, in 1024-clock ticks. Derived from the tick rate unless it is set here, and the derived value on this board is 1 where the vendor's own ring carries 0x56. Setting it takes effect on the next refresh_levels |
| `dp.oq_unseen` | u64 | read | passes that read a count above zero and found no buffer to take: a packet counted before its buffer could be read, or a gap - see rx_resync. The watchdog is asked for the next tick. Not counted with ack_cnts 0, when the register is never brought back to zero and the last pass of every visit reads this way |
| `dp.oq_wmark` | uint | read-write | what the coprocessor's SDP_OUT_WMARK holds: the block stops sending to a ring whose doorbell reads under it. The host cannot read it. 1,024 is what this appliance's firmware writes, read on the coprocessor's console; the stock source writes 256. Only while down |
| `dp.other_port` | u64 | read | times what came of a connection in the table by another front port or VLAN than its direction's was met: not noted and not attached, and a FIN or a RST among it judged by what that direction alone has said |
| `dp.over_out` | u64 | read | connections taken out at a frame on their four numbers that came after pf had seen both their ends close, or a reset: no direction attached to them for the next one |
| `dp.peek` | string | read | read peek_off and print it as hex, as its low 32 bits, and as a list of set bits |
| `dp.peek_off` | uint | read-write | the register offset dp.peek reads, inside this ring's own block only - see octep.h for why it is bounded |
| `dp.pf_dying` | ulong | read | states pf's lookups passed over, asked under their key's row: pf was removing them or had marked them for purge (octep_pf_get) |
| `dp.pf_peer_room` | u64 | read | pf states of TCP connections given a gigabyte past their right edges at the make, for a pfsync peer's copy, while pfsync0 is up |
| `dp.pf_sloppy` | uint | read-write | mark pf's states for an accelerated connection sloppy, so pf stops judging TCP sequence numbers it can no longer see advance. 1 by default; 0 leaves the states as they are, which is how the flag's own effect is measured |
| `dp.pf_state` | string | read | what pf says about the last punted frame's five-tuple. Read-only, and the host half of a flow offload rests on it: a state printed here for the slot dp.rx_prefix is showing means everything needed to program that flow is in hand when the frame arrives. Says which index order matched rather than assuming one |
| `dp.pfsync_numbers` | uint | read-write | 1 (default): while pfsync0 is up, the keep-alive writes the fast path's TCP numbers into the pf states of each connection still moving - they stay sloppy here - so that a pfsync peer's copy follows the connection and a peer taking over passes its segments; 0 off |
| `dp.pkind` | uint | read-write | the PKIND the coprocessor assigned; 40 + num_vfs |
| `dp.port_moved` | u64 | read | directions that went on by another front port or VLAN where they had left off: a station that has gone there, its connection made again by that port |
| `dp.port_quiet` | u64 | read | connections given back since a direction had said nothing by its own port for a second, while frames in its name came by another |
| `dp.port_tag` | uint | read-write | the 2-byte port tag prepended to every frame: 0x0001 and 0x0002 are the two 10G MACs |
| `dp.probe_read_err` | u64 | read | connections taken out because the read came back unusable (short, or another index) |
| `dp.probe_rev_mismatch` | u64 | read | connections taken out because the far side holds another revision for the index |
| `dp.probe_state_other` | u64 | read | connections taken out because the far side reads them INVALID or RECLAIMED |
| `dp.probe_timeout` | u64 | read | probes the far side did not answer; nothing done |
| `dp.probe_valid` | u64 | read | probes that found the connection VALID with this host's revision - punts that meant nothing |
| `dp.quiesce_refused` | u64 | read | quiesces that found a ring still being serviced a second on, and so refused the detach, stop or interface removal they were for |
| `dp.quiet_us_max` | u32 | read | the longest any ring took to go idle once its enables were cleared, in the last stop, microseconds |
| `dp.reclaim_refused` | u64 | read | CONN_RECLAIM_FP the far side answered with an error: it had already left RECLAIM_PENDING, or holds another revision |
| `dp.refresh_levels` | int | write | write 1 to write R_OUT_INT_LEVELS on every armed ring from oq_time_threshold and oq_intr_pkt. Nothing else about the rings is touched, so it is safe on a live one |
| `dp.resend` | uint | read-write | write RESEND (R_OUT_CNTS bit 59) when a visit leaves a ring, so the block raises the interrupt again if the count is at the level - the vendor host's end-of-poll write. 0 is what this driver did until #361: a burst landing on an idle ring between the last read and the release waited for the watchdog |
| `dp.resend_writes` | u64 | read | how many times RESEND was written |
| `dp.revive` | uint | read-write | a connection the fast path gave back for its retransmission rule is put back in service by rewriting its entry - one command - instead of being taken out and made again. 1 by default; 0 takes it out as before |
| `dp.revive_held` | u64 | read | connections taken out at the end of a revival streak |
| `dp.revive_hold` | uint | read-write | 1: a connection revived four times in four seconds and given back again is taken out and left with the host for a wait - a second, doubling while it keeps coming back, to 64 s - as the XGS 136 does (issue 544). 0 by default: revived every time |
| `dp.revive_refused` | u64 | read | rewrites the far side answered with a refusal; the connection was then taken out |
| `dp.ring` | uint | read-write | which SDP ring to use; only while down, and refused otherwise |
| `dp.rx_done` | u64 | read | packets acknowledged and whose buffers were returned, since the ring came up |
| `dp.rx_flowid` | uint | read-write | 1: a received frame carries the ring it arrived on as its flow id, so netmap's emulated adapter with dev.netmap.generic_rings above 1 keeps a connection in one ring (default 0) |
| `dp.rx_frame` | string | read | the first 64 bytes of the last received frame as hex, taken before the tag lookup - so it shows a frame this driver went on to drop as untagged, which is how a frame the fast path forwarded to the host's own port can be read at all |
| `dp.rx_long` | u64 | read | length words that no packet could have - above 65,535, or enough to span the ring. One buffer is consumed and nothing is read from it. It should not move: a ring whose read index has come to rest inside a packet reads payload where a length belongs |
| `dp.rx_prefix` | string | read | the last received frame's whole prefix as hex, with every non-zero four-byte window also read as a usfp_mflow_ident - which is what programming a flow needs and nothing published says where a host gets |
| `dp.rx_quiesce` | int | read-write | write 1 to stop every servicer and wait until none is inside a ring, 0 to resume. This is the quiesce the detach path runs before it frees an interface, reachable on its own because reaching it that way costs the twelve front ports. It stops reception while it is set |
| `dp.rx_resync` | u64 | read | times a ring's read index was moved past buffers the block will never fill |
| `dp.rx_seen` | u64 | read | receive buffers the coprocessor had written, as of the last state read |
| `dp.rx_short` | u64 | read | buffers the read index was stepped over that held something - a length too short to be a frame. Each is re-poisoned and its credit returned |
| `dp.rx_skipped` | u64 | read | empty buffers stepped over by those moves |
| `dp.rx_span_bufs` | u64 | read | the buffers those packets used after their first. Each was a buffer a ring fell behind the block by, for good, while a packet was taken for one buffer |
| `dp.rx_span_frame` | string | read | the first 128 bytes of the last packet that used more than one buffer, from the start of its first buffer, with its ring, its tag and its length word |
| `dp.rx_span_max` | uint | read | the longest length word any of them carried, in bytes after the word itself |
| `dp.rx_span_nobuf` | u64 | read | packets of more than one buffer dropped for want of a jumbo cluster |
| `dp.rx_spans` | u64 | read | packets that used more than one receive buffer: longer than a buffer holds, written on into the next and counted once. Taken whole - the read index moves by what the packet used - and read by nothing yet. What sends them is the coprocessor: its statistics messages on the control tag, which grow with the connections busy at once |
| `dp.rx_untag_want` | uint | read-write | which tag rx_untagged_frame should keep. The control channel is tag 254 and takes the same path, and the coprocessor sends a statistics message on it every second while it has anything to count, so a buffer that keeps the last untagged frame keeps one of those. Zero keeps any; 4294967295 keeps any but 254 |
| `dp.rx_untagged` | u64 | read | frames that arrived carrying a port tag no interface here claims |
| `dp.rx_untagged_frame` | string | read | the head of the last frame dropped for a tag no interface owns, with that tag. This is how a frame the fast path forwarded is read: point a next hop at the host's own DPDK port and the frame arrives here, tagged for nothing, and is kept |
| `dp.rx_untagged_other` | u64 | read | of those, the ones not on the control channel's tag 254 - which the coprocessor sends every second - so a frame from anything else on it shows here |
| `dp.rxpeek_found` | u64 | read | rings the look found holding a packet a whole look long with nobody inside, and visited |
| `dp.rxpeek_log` | string | read | the last eight rings the look visited, as rxwd_stall_log prints a stall (#361) |
| `dp.rxpeek_taken` | u64 | read | what those visits took |
| `dp.rxpeek_ticks` | uint | read-write | ticks between the watchdog's looks at each ring's head buffer, between its sweeps: a ring whose head has held the same packet for a look with nobody inside is visited - an interrupt the block raised and the host never had, or a lone packet waiting for the time threshold (#361). 0: no look, a sweep each period |
| `dp.rxwd_gap_max` | uint | read-write | the longest time between the starts of two runs of the receive watchdog, in ticks: its period, plus how long the earlier run took - a sweep that takes a burst up the stack is not short - or how late the callout came; write 0 to start again |
| `dp.rxwd_rescues` | u64 | read | rings the watchdog found packets in on a visit that ring had not asked for. On a loaded ring it finds some with nothing wrong - it can arrive between an interrupt and its handler - so it is rxwd_stalls that says a ring was left |
| `dp.rxwd_runs` | u64 | read | watchdog runs that took a packet from any ring, asked for or not. It was read as interrupts missed; moving on every period under one stream, it was the watchdog taking a ring from its handler. rxwd_rescues and rxwd_stalls say which |
| `dp.rxwd_stall_log` | string | read | the last eight stalls rxwd_stalls counted: how long ago, which ring, what the first pass took, how many ticks nobody had been inside, what the visit took |
| `dp.rxwd_stalls` | u64 | read | ... and whose first pass took thirty-two packets or more, or twice oq_intr_pkt if that is more, with nobody inside the ring for the two ticks before: a ring that had been left with packets in it. The number that should not move. A ring slower than 640 packets a second cannot reach it and shows only in rxwd_rescues; and a tick that lands between a burst arriving on an idle ring and its handler still counts one - one in 18 million frames, when it was measured |
| `dp.rxwd_ticks` | uint | read-write | the watchdog's period in ticks. A write takes effect when it next re-arms; 0 is replaced by the default only when the ring comes up. A servicer that leaves work behind asks for the next tick whatever this says |
| `dp.sa_idx` | uint | read-write | the association handle that interface names, or 0 for none. It must be an index rpc.sa_idx has already installed |
| `dp.sa_if` | int | read-write | which interface index asks for encryption, or -1 for none. Default -1 |
| `dp.service` | int | write | write 1 to take what has arrived on every armed ring: re-poison the buffers, hand them back as credit, and acknowledge the packet count. Arming a ring is not serving it, and without this exactly one packet ever fits |
| `dp.sib_base` | uint | read-write | the first output sibling ring; 0 means follow dp.ring, which is the default. Set it to arm the output rings somewhere other than next to the input ring - the appliance's own firmware runs its live rings at 8-15. Only while down |
| `dp.siblings` | uint | read-write | receive-only rings to arm after this one, 0 to 63; only while down. Eight in total is what the published handshake gives the PF and what every normal run uses; the rest of the range exists to arm every ring BAR0 holds at once, which is a diagnostic and costs about 27 MB |
| `dp.sport` | uint | read-write | the UDP source port, which is part of the tuple the far side hashes to pick one of its eight slow-path queues. 0 keeps the fixed 9 every earlier run used - see octep.h |
| `dp.start` | int | write | allocate the rings and program them |
| `dp.state` | string | read | the ring's registers, read fresh |
| `dp.station_full` | u64 | read | next hops behind a bridge whose machine the table of those had no place for: its move is not noticed |
| `dp.station_moves` | u64 | read | machines behind a bridge that were heard by another of its ports than what goes to them in hardware leaves by (octep_station_heard) |
| `dp.station_out` | u64 | read | connections taken back to the host because their machine had gone to another port of its bridge; each is made again from there |
| `dp.stop` | int | write | disable the ring and release the memory |
| `dp.stop_check` | int | read-write | A TEST: 1 makes every stop poison the receive buffers and count the coprocessor's writes for a second before the rings stop and a second after (dp.stop_check_result) |
| `dp.stop_check_result` | string | read | what the last stop with dp.stop_check set found |
| `dp.tcp_checked` | u64 | read | TCP connections made with their window checked in hardware |
| `dp.tcp_followed` | u64 | read | revivals sent with the connection's numbers and the check off (tcp_revive 3) |
| `dp.tcp_follows` | uint | read | 1 once it is known that the fast path moves the numbers of a connection revived with the check off: from the first one on vendor versions 21 and 22, and once it has been seen to on another; until then none of theirs is used |
| `dp.tcp_from_segs` | u64 | read | connections made or revived with a window made from the latest segment the host saw in each direction, pf's numbers having stopped |
| `dp.tcp_given` | u64 | read | of dp.tcp_handback, connections the fast path had given back already, their numbers completed with what crossed the host since |
| `dp.tcp_handback` | u64 | read | take-backs whose window numbers pf took, its sloppy mark cleared |
| `dp.tcp_kept` | u64 | read | take-backs of a checked connection left sloppy in pf: given back by the fast path already, closing, or its numbers did not look like a window |
| `dp.tcp_last` | string | read | what the last take-back of a checked connection did with its window, and why |
| `dp.tcp_lost` | u64 | read | take-backs left sloppy because the queue to pf was full |
| `dp.tcp_revive` | uint | read-write | how a revival treats a connection whose window is checked: 3 (the default) sends it back with its window's numbers and the check off, so that the fast path drops nothing by them and moves them on, and its FIN and its reset are judged by them and pf takes them at a take-back, also of a connection given back; 0 sends it back with none, as every revival did before, its FIN and its reset judged by nobody; 2 sends it back with a window made from the latest segment the host saw each way, and makes a connection whose pf numbers have stopped with one too; 1 reclaims it for the fast path's window and sends that back. 1 and 2 are instruments: both measured to drop ordinary segments (issue #679) |
| `dp.tcp_revived` | u64 | read | connections made with the check and revived without it and without numbers: dp.tcp_revive 0, or 3 and the fast path did not answer with them or which of them were the latest could not be told, or 2 and no segment of one of its directions to make the window from |
| `dp.tcp_rewrites` | u64 | read | TCP connections not made because pf modulates their sequence numbers or timestamps |
| `dp.tcp_seg_waits` | u64 | read | revivals of a checked connection that waited for a segment of each direction first |
| `dp.tcp_segs_last` | string | read | the last window made from the host's latest segments, or why one could not be |
| `dp.tcp_unchecked` | u64 | read | TCP connections made without the check: a rule asked for keep state (sloppy), pf's numbers had stopped when the connection was in hardware before (with tcp_revive 2: and the host had no segment of each direction to make the window from), a tunnel's connection, or tcp_window is 0 |
| `dp.tcp_unsure` | u64 | read | times a connection's numbers were not to be relied on: whether they or what crossed the host was ahead could not be told, or dp.tcp_follows was 0. Not used then for a connection revived with the check off, or given back |
| `dp.tcp_window` | uint | read-write | 1 (the default): the fast path checks an offloaded TCP connection's window, filled from pf's numbers when it is made, and pf takes the fast path's numbers back when the connection is taken back, its sloppy mark cleared. 0: sent with the check off and left sloppy in pf, as before (issue #679) |
| `dp.tx_iq_full` | u64 | read | frames refused because the input ring had no free slot. A reading above zero means the coprocessor is consuming instructions more slowly than this host posts them, which before the check was a silent overwrite of descriptors still in flight |
| `dp.tx_posted` | u64 | read | instructions this driver has posted |
| `dp.txq` | string | read | each transmit ring: its number, frames posted, frames refused for a full ring |
| `dp.up` | int | read | 1 when this driver has programmed the ring |
| `dp.vlan_flows` | uint | read-write | 1 (the default): each VLAN subinterface of a front port is given a logical interface on the fast path, and a connection routed by one is made in hardware, its frames tagged and untagged by the fast path from its next hops (discovery 10). 0: every VLAN's logical interface switched off and every such connection left to the host, as before |
| `dp.vlan_lif_added` | u64 | read | logical interfaces made for a VLAN subinterface |
| `dp.vlan_lif_disabled` | u64 | read | ... switched off: their VLAN interface went |
| `dp.vlan_lif_failed` | u64 | read | adds and updates the far side refused |
| `dp.vlan_lif_repaired` | u64 | read | ... made again: the periodic full add found the fast path had lost one |
| `dp.vlan_lif_table` | string | read | the VLAN subinterfaces of the front ports and their logical interfaces on the fast path |
| `dp.xmit` | int | write | write a frame length to post one test frame and ring the doorbell |
| `gicd_offset` | uint | read | GICD_SETSPI_NSR inside BAR2 - never read this |
| `gone` | uint | read | 1 once the coprocessor has left the PCIe bus: nothing asked of it until a reload (#768) |
| `gone_at` | uint | read | seconds after the host's boot that gone was set; 0 while it is not - so that a boot of the coprocessor's can be told to come after it |
| `heartbeat` | node |  | the heartbeat with the fast path: asked every period_ms, answered with its sequence |
| `heartbeat.answered` | u64 | read | answers carrying the sequence last sent |
| `heartbeat.dead_ms` | uint | read-write | no answer for this long and the fast path is taken as stopped, said once |
| `heartbeat.deaths` | u64 | read | times it went dead_ms without answering |
| `heartbeat.gone_ms` | uint | read-write | no answer for this long, and never before dead_ms, and the coprocessor is taken as gone: nothing more sent to it or read from it until the driver is brought up again (dev.octep.0.gone, fastpath.py); 50000 by default, under the coprocessor's own watchdog's 60 s. Set to dead_ms, 30000, it is taken as gone as soon as stopped, as before |
| `heartbeat.late_ms` | uint | read-write | no answer for this long is late, and said once in the system log |
| `heartbeat.lates` | u64 | read | times the fast path went late_ms without answering |
| `heartbeat.on` | int | read-write | 1 (the default) asks the fast path every period_ms; 0 stops asking |
| `heartbeat.period_ms` | uint | read-write | how often the fast path is asked, in milliseconds; 5000, the vendor's period |
| `heartbeat.revivals` | u64 | read | times it answered again after being taken as stopped |
| `heartbeat.rtt_max_us` | u64 | read | the longest of those since the module was loaded |
| `heartbeat.rtt_us` | u64 | read | the last answer's time from sent to answered, in microseconds |
| `heartbeat.sent` | u64 | read | beats sent |
| `heartbeat.seq` | uint | read | the last sequence sent |
| `heartbeat.since_answer_ms` | u64 | read | milliseconds since the fast path last answered, or since the heartbeat began |
| `heartbeat.state` | string | read | off, waiting (no answer yet), alive, late or dead |
| `heartbeat.unmatched` | u64 | read | answers carrying another sequence: one that came too late, or not this host's |
| `heartbeat.unsent` | u64 | read | beats not sent because ring 0 was full |
| `host_status` | u64 | read | 0 down 1 ready 2 running 3 going-down 4 fatal |
| `ipsec` | node |  | the kernel's IPsec offload contract, answered by the coprocessor's crypto engine |
| `ipsec.esn_decrypt` | int | read-write | 1, the default, takes an arriving association with extended sequence numbers onto the coprocessor; 0 leaves it to the kernel (docs/measurements/esn-3300-2026-10-20.md). Read when an association is installed; tunable hw.octep.ipsec_esn_decrypt |
| `ipsec.esn_refused` | u64 | read | arriving associations with extended sequence numbers left to the kernel |
| `ipsec.flow_audit` | u64 | read | tunnelled connections the once-a-second audit took out: one that named an association that no longer exists, or had more in hardware than ipsec.flows allows. Zero unless a removal was cut short by the far side not answering |
| `ipsec.flow_backoff` | u64 | read | polls on which a connection was left with the host because the fast path had given it back with only its encrypting direction in hardware: ipsec.flows 1, a download |
| `ipsec.flow_clear` | u64 | read | of those: a frame that arrived in the clear in the direction the policy wants decrypted. It made no flow, and the kernel's own check deals with the frame |
| `ipsec.flow_gone` | u64 | read | tunnelled connections taken out of the flow table because their association was removed with no successor, or because ipsec.flows was lowered |
| `ipsec.flow_made` | u64 | read | connections a policy covers that were put in the flow table with their association |
| `ipsec.flow_nosa` | u64 | read | of those: the association the kernel would use is not on the coprocessor |
| `ipsec.flow_policy` | u64 | read | attempts to accelerate a connection a policy covers that left it with the host, for any of the reasons counted beside this one or because ipsec.flows is 0 (issue 290) |
| `ipsec.flow_repoint` | u64 | read | directions moved to the successor of an association that was being removed |
| `ipsec.flow_reval` | u64 | read | connections taken out of the flow table because the kernel's policy database changed and no longer says about them what it said when they were made: a tunnel that came up over a plain connection, went away from under a tunnelled one, or was replaced by another tunnel for the same addresses. Found by the sweep after each change of the database, or by the next frame of the connection, whichever comes first |
| `ipsec.flow_shape` | u64 | read | of those: not one ESP tunnel over IPv4 with matching ends - a bundle, transport mode, tunnel to tunnel, a translated connection, or an association of another tunnel |
| `ipsec.flow_wait` | u64 | read | polls on which a tunnelled connection waited for its other direction to be seen |
| `ipsec.flows` | uint | read-write | how much of a connection an IPsec policy covers the coprocessor forwards by itself. 0, none: every packet of it crosses the host. 1, the direction that leaves encrypted: its microflow names the outbound association, and the direction that arrives as ESP is still terminated by the host. 2, both: the direction that arrives as ESP is decrypted and then forwarded by a plain microflow - and the fast path does not ask whether a frame that matches that microflow was decrypted. A frame that arrives IN THE CLEAR on the tunnel's port, from the same link-layer neighbour, with the addresses and ports of a connection being forwarded, is forwarded too, past the policy that says it must have come through the tunnel. Choose 2 only where whatever delivers frames to that port is trusted not to do that. Lowering the value takes out at once what it no longer allows. Also the loader tunable hw.octep.ipsec_flows |
| `ipsec.install_us` | u64 | read | microseconds the last outbound association took from the gate, after the read of its index's counters, to settled. The kernel's cipher carries the association for all but the last part |
| `ipsec.on` | uint | read-write | accept security associations the kernel offers to the front ports. Off, every offer is declined and IPsec stays with the host. An association installed while this was off is not offered again until it is re-established, so the value that matters is the one at boot: the loader tunable hw.octep.ipsec_on. Turning it off does not remove an association that is already mirrored |
| `ipsec.out_drop` | u64 | read | packets dropped rather than encrypted by anyone: the association leaving, a policy with a bundle, IPv6 inside, no memory. Not an association installing: the kernel's cipher carries it until the coprocessor has it |
| `ipsec.out_fragmented` | u64 | read | packets too big for the tunnel without DF: fragmented before the envelope |
| `ipsec.out_needfrag` | u64 | read | packets too big for the tunnel with DF set: answered with ICMP fragmentation-needed and dropped, so the sender shrinks its segments |
| `ipsec.out_nonhop` | u64 | read | packets dropped because the tunnel's far end had no next hop on the association's interface yet; the lookup has asked for it |
| `ipsec.out_orig` | u64 | read | packets passed on to the kernel's own cipher there, because their association is not mirrored. On a mirrored association this never happens |
| `ipsec.out_own_df` | u64 | read | this host's own IPv4 packets too big for the tunnel's path and marked DF, fragmented all the same rather than answered EMSGSIZE, which tcp_output loops on (#644) |
| `ipsec.out_own_refused` | u64 | read | this host's own IPv6 packets too big for the tunnel's path, dropped with ENOBUFS (not fragmented here) |
| `ipsec.out_taken` | u64 | read | packets taken where the kernel's cipher stood and handed to the coprocessor |
| `ipsec.rx_bad` | u64 | read | decrypted frames that did not parse as ESP over IPv4 |
| `ipsec.rx_blocked` | u64 | read | decrypted frames enc0's rules refused |
| `ipsec.rx_done` | u64 | read | frames the coprocessor decrypted, terminated here and queued to IP |
| `ipsec.rx_noenc` | u64 | read | decrypted frames dropped because enc0 does not exist |
| `ipsec.rx_nokey` | u64 | read | decrypted frames whose association the kernel no longer has |
| `ipsec.rx_nosa` | u64 | read | decrypted frames naming a handle this driver does not hold, or an SPI that is not its |
| `ipsec.rx_queuefail` | u64 | read | decrypted frames netisr would not queue |
| `ipsec.rx_v6` | u64 | read | decrypted frames carrying IPv6 inside, delivered to IPv6 input |
| `ipsec.sa_failed` | u64 | read | SA_ADD the coprocessor answered with an error |
| `ipsec.sa_full` | u64 | read | offers declined for want of a free index |
| `ipsec.sa_installed` | u64 | read | associations the coprocessor took |
| `ipsec.sa_let_go` | u64 | read | outbound installs given up because the kernel had cloned the association or let it go while it was being installed |
| `ipsec.sa_other_port` | u64 | read | offers made to a port that owns neither end of the association. The kernel offers each association to every front port, so this rises by one for every port but the association's own. These are not refusals and are not counted in sa_refused |
| `ipsec.sa_refused` | u64 | read | associations declined by the port that owns one of their ends, once for each association: the gate off, a shape the engine does not take, or a far end reached by another port or a VLAN |
| `ipsec.sa_removed` | u64 | read | associations taken out again |
| `ipsec.seq_overlap` | u64 | read | outbound installs at whose end the kernel's sequence counter had reached the number the coprocessor was started from: some numbers were used twice and the peer dropped one of each. The margin is a million; this should read 0 |
| `ipsec.settle_us` | u64 | read | of that, the microseconds from the swap of the cipher to settled: the wait for every packet that was inside the kernel's cipher at the swap |
| `ipsec.stat_polls` | u64 | read | times the engine was asked for an association's counts with SA_GET_STATS; not asked since #761 - vendor version 23 answers it with 0 - so this stays 0 |
| `ipsec.stat_pushed` | u64 | read | times an association's counts had moved and were handed to the kernel's association; since #761 the counts are the connections', from the coprocessor's statistics messages |
| `ipsec.stat_rebase` | u64 | read | readings of the engine's counts that could not have been the association's own - gone backwards, or more than the port can carry in the time - and were taken as a new starting point instead of being told to the kernel. The engine's counters belong to an index and outlive its occupants; this is zero unless accounting for that failed. Not read since #761, so it stays 0 |
| `ipsec.table` | string | read | every association mirrored to the coprocessor: index, the handle a flow names (index plus one), direction, SPI, outer addresses, interface, window, and the sequence number it was installed after |
| `ipsec.tx_bypass` | u64 | read | frames the kernel marked as needing no IPsec, sent as they were |
| `ipsec.tx_encrypt` | u64 | read | ESP frames laid out and handed to the coprocessor to encrypt, from either path |
| `ipsec.tx_nosa` | u64 | read | frames the kernel tagged for an association this driver does not hold on this interface: dropped, never sent in the clear |
| `ipsec.tx_toobig` | u64 | read | envelopes the port's MTU or the transmit buffer could not take; the backstop behind out_needfrag and out_fragmented, and it should stay at zero |
| `mgmt_start` | int | write | publish the management rings and announce HOST_READY |
| `mgmt_stop` | int | write | announce GOING_DOWN and release the rings |
| `mgmt_up` | int | read | 1 when the management rings are published |
| `nwa` | node |  | NetAgent - the front ports' control plane; reads freely, and writes only the administrative state and promiscuous mode |
| `nwa.ack_slow` | u64 | read | of those, how many outlived the half-millisecond spin and slept |
| `nwa.ack_us_last` | uint | read | microseconds from our acknowledge to idle under ack_wait, the last time |
| `nwa.ack_us_max` | uint | read | and the longest |
| `nwa.ack_wait` | int | read-write | 1 (default): a transaction waits for the target to go idle after its own acknowledge, so the next one never finds the window held - measured at 18 to 67 us; 0: it returns at once and the next transaction acknowledges again, counted in releases |
| `nwa.ack_waits` | u64 | read | transactions that waited for idle under ack_wait |
| `nwa.commands` | u64 | read | transactions this driver has issued |
| `nwa.discover` | int | write | write anything to issue a discover; read the port list from nwa.ports |
| `nwa.fclt_peek` | string | read | read sixty-four bytes there, as words and as characters (by name only: skipped by sysctl -a) |
| `nwa.fclt_peek_off` | uint | read-write | the BAR2 offset fclt_peek reads; inside the four published windows only |
| `nwa.header` | string | read | the five words the target publishes, read fresh (by name only: skipped by sysctl -a) |
| `nwa.last` | string | read | what the last transaction returned |
| `nwa.max_request` | uint | read | longest request the target will accept |
| `nwa.op` | uint | read-write | operation: 0x01 switch-init, 0x04 get, 0x45 all-port info. 0x03 set, subs 0x00 and 0x45 |
| `nwa.param` | uint | read-write | payload word at request offset 0x10; with op 0x03 sub 0x00 it is the administrative state, 1 up 0 down |
| `nwa.param2` | uint | read-write | the second payload word, at request offset 0x14. Only op 0x03 sub 0x03 uses it: a port address is six bytes in transmission order across these two words, so octets 0 to 3 go in param and octets 4 and 5 in the low half of this one |
| `nwa.param3` | uint | read-write | the third payload word, at request offset 0x18. Only op 0x03 sub 0x55 uses it: a switch socket's duplex, 0 half or 1 full, after autonegotiation in param and the speed in Mbit/s in param2 |
| `nwa.port` | uint | read-write | port TAG, not an ordinal - the encoding is what we are trying to find out |
| `nwa.ports` | string | read | the last discover's port list - every port the coprocessor has, and its tag |
| `nwa.ready` | int | read | 1 when the published header parsed |
| `nwa.release` | int | write | acknowledge a reply a previous host left stranded in the window |
| `nwa.release_slow` | u64 | read | of those, how many took longer than the half-millisecond spin and slept |
| `nwa.release_us_last` | uint | read | microseconds from that second acknowledge to idle, the last time |
| `nwa.release_us_max` | uint | read | and the longest |
| `nwa.releases` | u64 | read | transactions that found the window still held by the previous reply and acknowledged it again (issue #227) |
| `nwa.request` | int | write | write anything to issue op/sub/port; read the answer from nwa.last |
| `nwa.rescan` | int | write | write anything to re-read the published header |
| `nwa.sub` | uint | read-write | sub-code. With op 0x04: 0x00 the LINK on coprocessor MAC tags, 0x04 nominal speed, 0x0e the 64 port counters, which are a dead instrument. 0x0b is FEC and is refused outright - see issue #78. With op 0x45 this field is a port count, not a sub-code |
| `nwa.timeouts` | u64 | read | transactions that gave up waiting |
| `pem_num` | uint | read | which PEM the endpoint is behind |
| `quiesce` | int | read-write | write 1 when the coprocessor's own watchdog is about to reset it: gone is set at once, so that no access of it is under way across the reset (feeder.py, #768); 2 the same, before a recovery for the front ports has it restarted (recover.sh ports); reads 0 |
| `ready` | int | read | 1 when the magic was seen and the barmap parsed |
| `rescan` | int | write | write anything to re-read the barmap |
| `ring_dbell` | int | write | write an SPI number in an advertised facility range to ring it |
| `rpc.allow_write` | uint | read-write | set to 1 before a command that changes state on the far side. Only the writes octep_rpc_cmd_is_allowed_write names are permitted at all - the firewall state, a logical interface and a port mapping, an association added or deleted, the flow commands, the probes' QoS and DoS commands and the four counter clears - and every other write is refused by number. This stays set until it is cleared, so clear it when the writing is done |
| `rpc.board_sas` | uint | read | IPsec associations the board holds, from its platform block |
| `rpc.buf` | string | read | the command buffer, raw. Poisoned before each command, so an untouched byte shows |
| `rpc.cmd` | uint | read-write | which command to post. Reads: 32 sa stats, 36 platform, 37 lif, 38 conn, 39 nhop, 40 mflow, 41 luid, 42 sa, 43 dbg counters, 44 sys counters, 45 port counters, 46 dragonfly counters. Writes: 0 FW_STATE_REV_SET, 1 FW_L3_FWD_STATE_REV_SET, 2 FW_CFG_PARAMS_SET, 3 LIF_ADD_UPDATE, 5 PPORT_UPDATE, 6 NHOP_PROGRAM, 8 MFLOW_PROGRAM, 11 CONN_CREATE_FP, 10 FLOW_CREATE_FP, 30 SA_ADD, 31 SA_DEL, and for a probe 27 DOS_SET_POLICY, 28 DOS_ADD_BLACKLIST_ENTRY, 29 DOS_CLEAR_BLACKLIST - every one of those is refused unless allow_write is set, and everything else in the enumeration is refused outright. SA_ADD answers rc 2 for an index already in use and installs nothing, so read rpc.last before believing anything measured after it |
| `rpc.cmd_as_written` | int | read-write | 1 posts rpc.cmd by the number written; 0, the default, moves it from 36 on as the driver's own commands are moved (rpc.cmd_shift) |
| `rpc.cmd_shift` | int | read | how much higher the coprocessor numbers its commands from 36 on than vendor version 21 and 22 do: 0, 1 for vendor version 23's numbering, -1 before the platform block is found or when it was not (sfosnum.h) |
| `rpc.configure` | int | write | write 1 to publish a ring configuration. This makes the target tear its RPC rings down and build them again. It is a write like the posted ones, and rpc.cmd lists which of those are permitted |
| `rpc.conn_dnat` | uint | read-write | do_dnat, bit 19: translate the destination |
| `rpc.conn_idx` | uint | read-write | which slot in the connection table to write. Bounds-checked by the far side against the table size and nothing else |
| `rpc.conn_nat_dport` | uint | read-write | nat_dest_port, in network order |
| `rpc.conn_nat_dst` | uint | read-write | ipv4_nat_dest, in network order |
| `rpc.conn_nat_off` | uint | read-write | where struct usfp_nat_info starts in a FLOW_CREATE_FP request. The default is where the vendor's declared member sizes put it, and those sum to eight bytes less than the connection entry measurably is - so this is settable to find the real base by writing a marker and reading it back with LO_CONN_READ. A value that would write past the request is ignored |
| `rpc.conn_nat_sport` | uint | read-write | nat_src_port, in network order |
| `rpc.conn_nat_src` | uint | read-write | ipv4_nat_src, in network order |
| `rpc.conn_orig_dport` | uint | read-write | orig_dest_port, in network order |
| `rpc.conn_orig_dst` | uint | read-write | ipv4_orig_dest, in network order |
| `rpc.conn_orig_sport` | uint | read-write | orig_src_port, in network order |
| `rpc.conn_orig_src` | uint | read-write | ipv4_orig_src, in network order |
| `rpc.conn_rev` | uint | read-write | the connection's revision, which a flow entry carries and is checked against |
| `rpc.conn_session` | uint | read-write | the session id this connection belongs to |
| `rpc.conn_snat` | uint | read-write | do_snat, bit 20 of the connection's flags: translate the source. Nothing in the NAT block is written unless this or conn_dnat is set |
| `rpc.conn_state` | uint | read-write | 0 invalid, 1 valid, 2 reclaim pending, 3 reclaimed. The vendor writes 1 |
| `rpc.conn_verdict` | uint | read-write | two bits; 2, CUT_THRU, is what this driver sends and what was measured to forward. The vendor's source names three verdicts and gives none of them a number |
| `rpc.counters_clear` | int | write | write 0, 1, 2 or 3 to zero the coprocessor's debug, fast-path, port or direct-forwarding counters - vendor version 21 has no direct-forwarding ones (discovery 13) |
| `rpc.dbell` | uint | read-write | which of the facility's doorbells the low ring uses, as an index rather than an SPI. The target divides it by the DMA device count to choose an engine |
| `rpc.desc_count` | uint | read-write | how many descriptors. Must be a power of two - the target masks with desc_count-1 |
| `rpc.desc_flags` | uint | read-write | the descriptor flags. 2, NO_AGG_DMA, is what gets an answer; 1, POST, means posted in the PCIe sense and the target writes nothing back. Measured, all three combinations |
| `rpc.desc_offset` | uint | read-write | where in the window the descriptor ring goes, past the 232-byte state block |
| `rpc.dos_addr` | string | read-write | DoS probe: the IPv4 address of a blacklist entry (commands 28 and 29) |
| `rpc.dos_addr_le` | uint | read-write | DoS probe: 1 writes dos_addr little-endian, 0 in network order; set it before dos_addr |
| `rpc.dos_bl` | uint | read-write | DoS probe: a policy blacklists a source over its ceiling |
| `rpc.dos_duration` | uint | read-write | DoS probe: seconds an entry lasts (30 by default in the vendor's build, 3,600 at most), or a policy's blacklist duration |
| `rpc.dos_max_pps` | uint | read-write | DoS probe: a policy's packets-per-second ceiling |
| `rpc.dos_type` | uint | read-write | DoS probe: the type of an entry or a policy - even a source, the next odd its destination |
| `rpc.e_index` | uint | read-write | last index wanted |
| `rpc.flow_len` | uint | read-write | how many bytes FLOW_CREATE_FP declares. The handler refuses anything shorter than its own sizeof and says nothing about what it wanted, so this exists to find that size by bisection. It has not found it: every length from 180 to 256 is accepted, including one that an earlier module refused, so the sizeof is at most 180 and the earlier refusal had some other cause. Zero means OCTEP_FLOW_REQ_LEN |
| `rpc.flow_valid` | uint | read-write | which directions FLOW_CREATE_FP carries: bit 0 the original, bit 1 the reply. A flow with one direction programmed IS used - forwarded, then handed back within a few frames as a half-offloaded connection; measured, see docs/findings/one-connection-two-microflows.md |
| `rpc.fw_cfg` | uint | read-write | the global configuration word: 0x001 OFFLOAD, 0x002 TCP_SEQ_CHK, 0x004 IPS, 0x008 FINTRACK, 0x010 FP_PKT_DUMP, 0x020 INJ_RECOVERY, 0x800 DROP_IF_IPS_OFF. There is no command that reads this word back, so a write replaces a value nobody has seen: always set every bit you want rather than the one you are changing. OFFLOAD is measured to be clear after a coprocessor start - every wire frame is forced to the host - and what the other bits hold at that point has not been read. This is the owner's word: the driver's own FP_PKT_DUMP while a packet capture runs (dp.capture_auto) is ORed into every post of it and never written here. A post with FP_PKT_DUMP and OFFLOAD first takes the connections whose frames the fast path may have to cut out of hardware, and is refused with EBUSY, nothing sent, while one cannot be (dp.copies_gate) |
| `rpc.fw_l3_rev` | uint | read-write | the layer-three forwarding revision, checked separately and with no invalidate |
| `rpc.fw_rev` | uint | read-write | the firewall revision the flow and connection entries are checked against. Setting it invalidates every offloaded flow, which is what a ruleset reload needs |
| `rpc.fw_rev_bump` | int | write | write anything to increment rpc.fw_rev and post it, which discards every offloaded flow. This is what a ruleset reload needs: it takes no operand, it does not need rpc.allow_write because it cannot be aimed at anything else, and it returns before the command is posted so that a reload is never charged the wait. What happened is in rpc.fw_rev and the three counters beside it |
| `rpc.fw_rev_bump_early` | u64 | read | bumps asked for before the RPC facility was up. Not a failure: there are no flows to discard before the handshake, and three ruleset reloads happen during a boot |
| `rpc.fw_rev_bump_fail` | u64 | read | bumps posted and refused. The flow table may still hold flows the old ruleset authorised, which is the one failure here that matters |
| `rpc.fw_rev_bumps` | u64 | read | revision bumps the far side took, each one having discarded the whole flow table |
| `rpc.hi_done` | u64 | read | the high ring's done counter when it was last read |
| `rpc.hi_drains` | u64 | read | times a write on the low ring, or the look dp.copies_gate has taken through the table, waited for the high ring to empty first |
| `rpc.hi_full` | u64 | read | times the high-priority ring had no free descriptor and a write took the low ring |
| `rpc.hi_post` | uint | read-write, and a loader tunable | 1 posts the driver's flow writes on the high-priority ring the platform asks for, without waiting, as the vendor's host does; 0 waits for every command on the low ring. Read once, when the platform block is, so it is a loader tunable (dev.octep.0.rpc.hi_post) |
| `rpc.hi_posted` | u64 | read | the high ring's posted counter, as this host keeps it |
| `rpc.hi_posts` | u64 | read | commands posted on the high-priority ring |
| `rpc.hi_ready` | uint | read | 1 when the high-priority ring is configured |
| `rpc.hi_timeouts` | u64 | read | times the high ring did not empty in fifteen milliseconds: a removal is refused then, and done later |
| `rpc.last` | string | read | what the last command returned |
| `rpc.last_wire` | int | read | the number the last command went on the wire as; -1 not sent |
| `rpc.lif_admin_dis` | uint | read-write | administratively down |
| `rpc.lif_df` | uint | read-write | the deep-inspection bit the vendor calls DF |
| `rpc.lif_fwd` | uint | read-write | forwarding mode: 0 invalid, 1 L2, 2 L3, 3 both. Zero is what an unused entry holds, so it is also how the gate recognises one |
| `rpc.lif_iface` | uint | read-write | the interface id, seven bits. It is the high half of a LIF index and the key of the port mapping |
| `rpc.lif_mac` | string | read-write | the address this interface answers to. FROM_WIRE_DROP_LIF_NOT_MY_MAC is what a wrong one looks like from the other side |
| `rpc.lif_mask` | uint | read-write | which fields the update carries: 0x01 MAC, 0x02 MTU, 0x04 forwarding mode, 0x08 admin, 0x10 offload, 0x20 representor - and two more the handler requires that have no name, 0x40 and 0x80. A NEW entry is refused unless the mask is 0xff exactly; an EXISTING one is refused if it IS 0xff |
| `rpc.lif_mtu` | uint | read-write | bytes |
| `rpc.lif_offload_dis` | uint | read-write | the bit that makes the fast path punt to the host instead of accelerating. This is the one the return direction needs |
| `rpc.lif_reppid` | uint | read-write | representor port id, twelve bits |
| `rpc.lif_tag` | uint | read-write | the port tag PPORT_UPDATE binds to lif_iface: 0x0001 and 0x0002 are the two SFP cages, 0x8100 to 0x8a00 the switch ports |
| `rpc.lif_vlan` | uint | read-write | the VLAN, twelve bits, the low half of a LIF index |
| `rpc.mflow2_dir` | uint | read-write | normally the opposite of mflow_dir |
| `rpc.mflow2_id` | uint | read-write | the second direction's slot |
| `rpc.mflow2_nhop` | uint | read-write | the next hop the second direction leaves by, which is a different port from the first - that is what makes it the other direction |
| `rpc.mflow2_nhop_rev` | uint | read-write | and its revision |
| `rpc.mflow2_rev` | uint | read-write | and its revision |
| `rpc.mflow2_sa` | uint | read-write | the association the second direction of a hand-made FLOW_CREATE_FP names, as rpc.mflow_sa is the first's; 0 for none |
| `rpc.mflow2_sa_rev` | uint | read-write | and its revision |
| `rpc.mflow2_valid` | uint | read-write | the valid bit of its identity |
| `rpc.mflow_action` | uint | read-write | four bits. MF_ACT_DROP is 0, measured: with mflow_state at 2, action 0 raises FROM_WIRE_DROP_MFLOW_ACTION on the first frame. MF_ACT_FWD, MF_ACT_IPS and MF_ACT_AUX are named in the vendor's source and defined in a tree it does not ship, and telling them apart needs a resolved next hop - without one they all land on NHOP_UNRESOLVED |
| `rpc.mflow_brctl` | uint | read-write | bridge control: bit 0 overwrite VLAN, 1 overwrite dst MAC, 2 overwrite src MAC, 3 update TTL |
| `rpc.mflow_conn` | uint | read-write | the connection entry this flow belongs to |
| `rpc.mflow_conn_rev` | uint | read-write | and its revision |
| `rpc.mflow_dir` | uint | read-write | which direction of the connection: 0 the original, 1 the reply. The far side indexes per-direction state by it - the TCP window in seen[dir], the QoS block, the window scale - so a flow carrying the wrong one is matched against the opposite direction and its frames are built wrong and transmitted, with nothing counting a drop |
| `rpc.mflow_fw_rev` | uint | read-write | the firewall state revision. A ruleset reload bumps it and invalidates every flow that still carries the old one, which is the mechanism a reload needs |
| `rpc.mflow_id` | uint | read-write | the slot to program, as the punted frame reported it |
| `rpc.mflow_nhop` | uint | read-write | the next-hop entry a matched frame leaves by |
| `rpc.mflow_nhop_rev` | uint | read-write | and its revision, as rpc.nhop_rev set it |
| `rpc.mflow_rev` | uint | read-write | the revision the frame reported with it |
| `rpc.mflow_sa` | uint | read-write | the association's handle: its SA_ADD index plus one; 0 for no offload |
| `rpc.mflow_sa_rev` | uint | read-write | and its revision - this is the field #185 turned out to be waiting on |
| `rpc.mflow_state` | uint | read-write | four bits, and the one that decides whether the flow is used at all. MF_ACTIVE is 2: at any other value the write still lands and reads back, and the fast path still punts every frame onto FROM_WIRE_TO_KN_MFLOW_NOT_ACTIVE |
| `rpc.mflow_timeout` | uint | read-write | seconds |
| `rpc.mflow_valid` | uint | read-write | the valid bit of the identity, normally 1 |
| `rpc.nhop_dmac` | string | read-write | the neighbour this next hop reaches |
| `rpc.nhop_ethtype` | uint | read-write | 0x0800 for IPv4, 0x86dd for IPv6 |
| `rpc.nhop_flags` | uint | read-write | bit 0 L3, bit 1 IPsec |
| `rpc.nhop_iface` | uint | read-write | the egress logical interface |
| `rpc.nhop_index` | uint | read-write | which entry NHOP_PROGRAM writes |
| `rpc.nhop_mtu` | uint | read-write | bytes |
| `rpc.nhop_resolved` | uint | read-write | 1 when the neighbour's address is known. An unresolved entry is one the fast path cannot send through |
| `rpc.nhop_rev` | uint | read-write | the revision a microflow's action has to match, as the LIF and the flow do |
| `rpc.nhop_smac` | string | read-write | the address the frame leaves with, which is the egress port's own |
| `rpc.nhop_tag` | uint | read-write | the egress port tag as staged, and the far side IGNORES it: its handler overwrites the field from its own iface-to-tag table on every program and update. To point a next hop at the host's own port, remap the egress interface's tag with PPORT_UPDATE first |
| `rpc.nhop_vlan` | uint | read-write | 0 for untagged |
| `rpc.num_entries` | uint | read-write | how many entries |
| `rpc.platform` | string | read | the board's platform name, from PLATFORM_READ |
| `rpc.platform_len` | uint | read | bytes the platform block came back as: 228 from vendor version 21, 232 from 22 and 23 |
| `rpc.platform_version` | string | read | the platform block's version field: a git hash from vendor version 21, UNKNOWN_VERSION after it |
| `rpc.post` | int | write | write 1 to post the command in rpc.cmd with the range in rpc.s_index and friends |
| `rpc.qos_args` | string | read-write | QoS probe (discovery 7): up to seven u32 words sent with commands 20 to 26 - a meter's cir, cbs, eir, ebs, radix point shift, timestamp shift and priority for 20 |
| `rpc.ready` | uint | read | whether the target has acknowledged a configuration |
| `rpc.refused` | u64 | read | writes this driver posted for itself that the far side answered with a non-zero rc. Each one was a flow, next hop or reclaim it then did not record as done |
| `rpc.req_flags` | uint | read-write | the flags usfp_table_print.sh passes as I, C and D - include invalid, clear, describe |
| `rpc.resp_sz` | uint | read-write | how much room to declare for the answer |
| `rpc.s_index` | uint | read-write | first index wanted |
| `rpc.sa_arw` | uint | read-write | enable the anti-replay window |
| `rpc.sa_authkey` | string | read-write | the authentication key as hex, 64 bytes, or the AEAD salt in its first word |
| `rpc.sa_cimode` | uint | read-write | 0 ECB, 1 CBC, 2 CFB, 3 OFB, 4 CTR. AES-GCM is CTR |
| `rpc.sa_cipher` | uint | read-write | 0 none, 1 3DES, 2 AES128, 3 AES192, 4 AES256, 8 ChaCha20 |
| `rpc.sa_dir` | uint | read-write | 0 outbound and encrypting, 1 inbound and decrypting |
| `rpc.sa_dst` | string | read-write | tunnel destination address |
| `rpc.sa_free` | uint | read-write | SA_DEL only, and SA_DEL is TWO stages: post with 0 first, which invalidates the entry, then with 1, which frees it and arms the fast path's grace period for the index. Measured: a 1 sent to a still-valid entry answers ok and frees nothing - the far side logs 'Attempted to free a valid SA' and the next SA_ADD on that index is refused with rc 2 |
| `rpc.sa_hash` | uint | read-write | 0 none, 2 SHA1_96, 8 SHA256_128, 11 GF128_128 which is what AES-GCM authenticates with |
| `rpc.sa_host_bytes` | u64 | read-write | SA_HOST_STAT_SYNC: the host's count of bytes for association rpc.sa_idx |
| `rpc.sa_host_packets` | u64 | read-write | SA_HOST_STAT_SYNC: the host's count of packets for association rpc.sa_idx |
| `rpc.sa_idx` | uint | read-write | the association index. A frame names this handle in its metadata, so it is also what dp.sa_idx carries |
| `rpc.sa_key` | string | read-write | the cipher key as hex, 32 bytes. Test material only: a sysctl is readable and a production key has no business passing through one |
| `rpc.sa_lif` | uint | read-write | the logical interface this association belongs to |
| `rpc.sa_mode` | uint | read-write | 0 transport, 1 tunnel |
| `rpc.sa_nat_dport` | uint | read-write | UDP encapsulation destination port, host order |
| `rpc.sa_nat_sport` | uint | read-write | UDP encapsulation source port, host order |
| `rpc.sa_opt` | uint | read-write | the option word: overhead type in bits 24..31 (2 is GCM-128, which the handler also takes 0 to mean), udp_enable bit 22 with the two NAT-T ports below |
| `rpc.sa_proto` | uint | read-write | the protocol field, two bits |
| `rpc.sa_retries` | u64 | read | SA_ADD commands posted again because the far side answered an encoded -EAGAIN (rc 31): its RCU grace period for that index was not over. SA_DEL never answers it. The vendor's own caller retries the same way |
| `rpc.sa_rev` | uint | read-write | the association revision, compared by the lookup. The vendor's host pre-increments a counter per index, so its first association at a fresh index carries 1 and never 0 |
| `rpc.sa_seq` | u64 | read-write | the sequence number the association starts after: the far side's counter is this plus one for an encrypt association, and its window head for a decrypt one |
| `rpc.sa_spi` | uint | read-write | the security parameter index, big-endian on the wire |
| `rpc.sa_src` | string | read-write | tunnel source address |
| `rpc.sa_win` | uint | read-write | the anti-replay window size |
| `rpc.sfos` | int | read | the vendor version the coprocessor runs - 21, 22 or 23 - from its platform block; 0 when not known |
| `rpc.shared` | uint | read-write | the ring's shared flag. Zero takes the target down the path that frees and re-requests the doorbell interrupt; this is the one field here that is a reading rather than a measurement, so it is settable |
| `rpc.state` | string | read | the cfg word and ring_lo, as the window has them |
| `rpc.wait_last_us` | uint | read | microseconds the last answered command was waited for, with the transmit path's lock held. In steps of twenty for the first two milliseconds and of a thousand after |
| `rpc.wait_max_us` | uint | read-write | the longest such wait; write 0 to start again |
| `rpc.wait_n` | u64 | read | and how many there were: the two give the mean |
| `rpc.wait_sum_us` | u64 | read | all such waits added up |
| `rx_bytes` | u64 | read | bytes received |
| `rx_cons_shadow` | uint | read | receive consumer index the target wrote to host memory |
| `rx_drops` | u64 | read | frames lost for want of an mbuf |
| `rx_errors` | u64 | read | descriptors with an impossible length |
| `rx_packets` | u64 | read | frames handed to the network stack |
| `scratch` | u64 | read | readiness register: (barmap offset &lt;&lt; 32) \| magic |
| `sdp` | node |  | the PCIe datapath - what the hardware offers, nothing configured |
| `sdp.coproc_ticks_per_us` | uint | read-write | target timer rate from the handshake; set it by hand after a reload |
| `sdp.handshake` | int | write | write 1 to announce HOST_LOADED and drive the EP-mode handshake, 0 to stand down |
| `sdp.hs_cleared` | int | read | 1 once the target has zeroed the register, which it does only after finishing |
| `sdp.hs_info` | u64 | read | the info word published to the target |
| `sdp.hs_nvfs` | uint | read-write | how many VFs to publish AND create. The far side adds this to the PF count to decide how many host ports it has, and the functions are enabled in the SR-IOV capability before the handshake - see octep_sdp_enable_vfs. The appliance's own firmware uses 8 |
| `sdp.hs_pf_srn` | uint | read-write | what the handshake publishes as the PF's starting ring; 0 uses RINFO's. Set it before sdp.handshake, which can only be done once per coprocessor boot |
| `sdp.hs_rppf` | uint | read-write | rings per PF to publish; 0 uses the vendor default of 8 |
| `sdp.hs_rpvf` | uint | read-write | rings per VF, only when hs_nvfs is set; 0 becomes 1, which is what this board has |
| `sdp.hs_state` | string | read | where the handshake stands; once done, the ports the target reports started |
| `sdp.hs_vf_srn` | uint | read-write | the VF starting ring, used only when hs_nvfs is set |
| `sdp.intr_enable` | int | write | write 1 to set the five ring interrupt enables the vendor sets before it credits its queues. Write-one-to-set only, so it cannot clear a latched status |
| `sdp.ioq_announce` | int | write | write 1 to tell the target its queues are up, the way the vendor does. It saves the word already there, which is the barmap pointer - see octep.h |
| `sdp.ioq_restore` | int | write | write 1 to put the saved word back |
| `sdp.nvfs` | uint | read | how many virtual functions |
| `sdp.rinfo` | u64 | read | SDP_EPF_RINFO as read at attach |
| `sdp.rings` | string | read | per-ring control and base registers, read fresh on each read |
| `sdp.rings_mappable` | uint | read | how many rings fit inside the BAR we were given |
| `sdp.rpvf` | uint | read | rings carved off per virtual function |
| `sdp.srn` | uint | read | first ring this function owns |
| `sdp.trs` | uint | read | how many rings it owns |
| `target_status` | u64 | read | the same scale, as last polled from the coprocessor |
| `temperature` | node |  | the board's temperatures, fed by scripts/xgs/temperatures.sh for OPNsense's widget |
| `temperature.inlet` | temperature (IK) | read-write | the air at the inlet |
| `temperature.memory` | temperature (IK) | read-write | the coprocessor's memory module, where it has a sensor |
| `temperature.module_phy` | temperature (IK) | read-write | the PHY of the expansion module's ports, where one is fitted |
| `temperature.npu` | temperature (IK) | read-write | the coprocessor's die |
| `temperature.sfp_phy` | temperature (IK) | read-write | the PHY behind the coprocessor's own SFP+ cages, where the model has them |
| `temperature.switch` | temperature (IK) | read-write | the switch chip behind the front ports it carries |
| `tx_bytes` | u64 | read | bytes transmitted |
| `tx_cons_shadow` | uint | read | transmit consumer index the target wrote to host memory |
| `tx_drops` | u64 | read | frames dropped with the transmit ring full |
| `tx_errors` | u64 | read | frames refused as too long |
| `tx_packets` | u64 | read | frames given to the coprocessor |

### `dev.npuep.0`, the ARMADA driver

395 sysctls from [`npuep.c`](../contrib/npuep/npuep.c), [`npuflow.c`](../contrib/npuep/npuflow.c), [`npugiu.c`](../contrib/npuep/npugiu.c), [`npuips.c`](../contrib/npuep/npuips.c), [`npuipsec.c`](../contrib/npuep/npuipsec.c), [`npunwa.c`](../contrib/npuep/npunwa.c), [`npurpc.c`](../contrib/npuep/npurpc.c); the names below follow `dev.npuep.0.`.

| `dev.npuep.0.` ... | type | access | what it is |
|:---|:---|:---|:---|
| `<facility>_db<N>` | u64 | read | doorbell interrupts taken |
| `boot_wait` | int | read | seconds from the attach that the waits for a coprocessor still coming up go on for at most (hw.npuep.boot_wait at the loader, 60 to 600) |
| `doorbells` | string | read | the host-to-target doorbells the coprocessor published: where to write, and what |
| `doorbells_rung` | u64 | read | host-to-target doorbells this driver has rung |
| `flow` | node |  | the driver's side of the fast path's flows |
| `flow.accelerate` | string | read-write | write a candidate's id to hand that flow to the fast path (FLOW_CREATE_FP), or "off" to take every flow back; reading shows the last result |
| `flow.auto` | int | read-write | let the sweep accelerate settled, resolved candidates on its own and take each back when pf lets go of its state; 1 also opens the front ports' interface entries, without which the fast path names no connection, and 0 shuts them |
| `flow.auto_gone` | u64 | read | flows taken back because pf no longer held their state |
| `flow.auto_made` | u64 | read | flows accelerated without being asked: by the sweep, and between sweeps (flow.fast_made) |
| `flow.bridge_flows` | int | read-write | 1 (the default): a connection a bridge carries - addressed to another machine, its two directions on two ports of one bridge - is made a bridged flow: each direction out of the port the other comes in on, its frames' MACs and TTL left as they are (discovery 9, issue 723). 0: every such connection stays with the host, whose bridge carries it |
| `flow.bridged` | u64 | read | connections made as bridged flows |
| `flow.bridged_kept` | u64 | read | times a bridged connection was left to the host's bridge - flow.bridge_flows 0, a group address, a translation or a tunnel, or its two directions not on two ports of one bridge - an attempt each |
| `flow.cand_aged` | u64 | read | candidates cleared after ten seconds without a punted frame |
| `flow.cand_pushed` | u64 | read | candidates made from punted frames |
| `flow.cand_replaced` | u64 | read | candidates pushed out by newer ones on the same slot |
| `flow.candidates` | string | read | the flows the fast path named in punted frames, with what pf and the routing table say about each |
| `flow.closing_check` | int | read-write | 1 (the default): a FIN or a RST of a connection in hardware whose window is checked, or that was revived with its numbers (flow.tcp_revive 3), is held and judged by the fast path's numbers as pf judges one by its own - a blind reset is refused as pf refuses it for a connection it follows (issue #679). 0: handed up at once, to a sloppy state that takes it at its word |
| `flow.closing_checked` | u64 | read | FINs and RSTs judged by the fast path's numbers |
| `flow.closing_dropped` | u64 | read | FINs and RSTs that went no further unjudged: more at a time than can wait, a first fragment - more of those than are kept, or one that ends before the ports - or one whose TCP header is not whole |
| `flow.closing_followed` | u64 | read | of flow.closing_checked, those of a connection revived with its numbers and the check off (flow.tcp_revive 3) |
| `flow.closing_gate` | int | read-write | 1 (the default): the same look once more in front of pf, at what comes by another interface or was on its way to pf when its connection went into hardware. 0: at the receive rings alone |
| `flow.closing_gated` | u64 | read | FINs and RSTs held in front of pf (flow.closing_gate): judged as those of flow.closing_checked are |
| `flow.closing_other` | u64 | read | FINs and RSTs on the four numbers of a connection in the table but of a newer connection, handed up for pf to judge by their own state |
| `flow.closing_passed` | u64 | read | FINs and RSTs of such a connection handed up without them - the numbers not had, or those of a connection revived with the check off while flow.tcp_follows is 0 |
| `flow.closing_refused` | u64 | read | of flow.closing_checked, those refused, which went no further: a stranger's, if the numbers are right |
| `flow.closing_syn` | u64 | read | SYNs that waited behind a held FIN or RST on the same four numbers: the next connection on a port its client uses again at once |
| `flow.closing_waited` | u64 | read | FINs and RSTs of no connection in the table that waited while the numbers of one just taken out were given to pf (flow.tcp_revive 3) |
| `flow.cmsg_rx` | string | read | the coprocessor's control messages read on arrival, by type, and of its connection counts how many were applied to a connection here, how many named one gone, and how many messages could not be read to their end |
| `flow.conn_cap` | u32 | read | connections the table was allocated for: the board's, capped by a 16th of the memory, or hw.npuep.flow_max; 0 until the board is known |
| `flow.conn_luid` | string | read-write | an instrument (discovery 5): write "&lt;index&gt; &lt;user&gt;" to set a connection's live user in place; reading shows the last result |
| `flow.conn_max` | u32 | read | connections this host will hand to the fast path at most |
| `flow.conns` | u32 | read | connections the fast path forwards now |
| `flow.divert_kept` | u64 | read | times a connection was left to the host because a rule hands its packets to a program on it (divert-to), as OPNsense's Intrusion Detection in Divert mode - an attempt each |
| `flow.drop_held` | u64 | read | keepalive visits that kept a dropped connection pf no longer holds, its counts still moving |
| `flow.dropped` | u64 | read | connections dropped on the coprocessor by their verdict |
| `flow.dscp` | u64 | read | connections made with pf's DSCP mark in their microflows, for the fast path to write into every frame as pf would |
| `flow.dscp_kept` | u64 | read | times a connection was not made because of pf's DSCP mark - an IPv6 one, one that leaves encrypted with a mark other than 0, or a mark that sets the ECN bits as well - an attempt each, so one connection's frames count more than once |
| `flow.dscp_pf` | int | read-write | 1 (the default): connections are made with pf's DSCP mark - a set-tos rule, OPNsense's normalization "DSCP" - for the fast path to write into every frame as pf would. 0: made without it, their frames leaving as they came, as before (discovery 8) - which is how the mark's effect is measured. 2: as 1, and a connection that leaves encrypted is made with a mark other than 0 as well - its packets carry the mark, the tunnel's own header a DSCP of 0 - and an IPv6 one with a mark, whose frames leave the fast path unmarked, since it does not write an IPv6 traffic class (measured 2026-10-24) |
| `flow.exclude` | string | read-write | addresses, networks and ports never offloaded, as scripts/xgs/flow_exclude.php writes the owner's list: a4:&lt;8 hex digits&gt;/&lt;length&gt;, a6:&lt;32 hex digits&gt;/&lt;length&gt; and p:&lt;port&gt;, separated by spaces. A list that does not parse is refused whole; one that does takes out at once what it names. Empty is none |
| `flow.excluded` | u64 | read | times a connection was not made, or was taken out, because the owner keeps it with the host - an attempt each, not a count of connections |
| `flow.fast_made` | u64 | read | connections a run made between sweeps; flow.auto_made counts them too |
| `flow.fast_make` | int | read-write | 1 (the default): a connection is made between sweeps, when one of its directions has had a run of frames punted, instead of at the next sweep - TCP and UDP, at most flow.fast_make_per_run a run and flow.fast_make_per_sec a second, the sweep's own makes besides (issue #885). 0 leaves the making to the sweep, which is how the difference is measured. Needs flow.auto, and the sweep: nothing is made between sweeps while flow.period is 0 |
| `flow.fast_make_asked` | u64 | read | candidates the receive path asked to have made between sweeps |
| `flow.fast_make_left` | uint | read | what the runs of this second may still try to make |
| `flow.fast_make_log2` | uint | read-write | how many frames one tuple must have had punted in a row - since it took its candidate slot, or since the table last held its connection - before it is asked for, as a power of two: 4 is sixteen. It is asked again each time the count doubles. An instrument |
| `flow.fast_make_per_run` | uint | read-write | connections one run between sweeps may try to make, 1 to 256. A run makes only a hundredth of a second or more after the last run ended, so a hundred runs a second at most: this times 100 is the most made between sweeps in a second, with 16 1,600, and fewer while the coprocessor is slow to answer |
| `flow.fast_make_per_sec` | uint | read-write | connections the runs of one second may try to make between sweeps, besides the sweep's flow.make_per_sweep. The runs' pace binds first, flow.fast_make_per_run times 100, so this only with more than 80 a run |
| `flow.fast_make_qfull` | u64 | read | candidates not asked for because 256 were already waiting for a run: the sweep's |
| `flow.fast_make_refused` | u64 | read | attempts by a run that made nothing; the candidate's slot is then left to the sweep until the sweep has been round |
| `flow.fast_make_spent` | u64 | read | candidates not asked for, or passed over once asked, because this second's flow.fast_make_per_sec was spent: the sweep's |
| `flow.fast_make_tries` | u64 | read | attempts runs have spent on a connection the table did not hold |
| `flow.fast_runs` | u64 | read | times the receive path's kick ran: the let-go pass when a let-go connection's frame asked for it, and the makes flow.fast_make asked for |
| `flow.flow_full` | u64 | read | makes refused because the table was full or not allocated |
| `flow.flows` | string | read | the connections the fast path forwards for, with their microflows and next hops |
| `flow.flows_from` | u32 | read-write | where flow.flows_page starts: the connections below this place in the live list, 4294967295 for all of them; each page names the place the next one starts from |
| `flow.flows_page` | string | read | the table past its first page: as many connections as flow.flows prints, from flow.flows_from down the live list and each as flow.flows prints it, then the place the next page starts from or that this is the last (by name only: skipped by sysctl -a) |
| `flow.fw_rev` | u16 | read | the current firewall revision every flow is stamped with |
| `flow.fw_rev_bump` | int | write | write anything to raise the firewall revision and void every offloaded flow (FW_STATE_REV_SET); the OPNsense firewall hook writes it on every ruleset reload |
| `flow.fw_rev_bump_fail` | u64 | read | revision bumps the far side refused |
| `flow.fw_rev_bumps` | u64 | read | revision bumps the far side took |
| `flow.held_us_last` | u64 | read | microseconds the last sweep held the flow table for its upkeep - the keepalive, the takeouts, the makes |
| `flow.held_us_max` | u64 | read-write | the longest such hold since it was last set; write 0 to start again |
| `flow.hw_behind` | u64 | read | statistics messages sent before a reclaim and read after its answer: passed over |
| `flow.hw_counted` | u64 | read | connection counts from the coprocessor applied to this table since attach |
| `flow.hw_pf_conns` | u64 | read | connections whose counts were added to pf |
| `flow.hw_pf_states` | u64 | read | pf states those counts were added to |
| `flow.hw_tail` | u64 | read | reclaims whose answer gave the connection what the fast path counted after its last statistics message (issue #1189) |
| `flow.hw_tail_odd` | u64 | read | reclaim answers behind the slot's last statistics message: not taken |
| `flow.hw_to_pf` | int | read-write | 1 (the default): every sweep, add what the coprocessor counted for each connection to its pf states and the rule that passed it, as its packets would have; 0 off |
| `flow.ips_cut` | u64 | read | of those, set to forward once inspected |
| `flow.ips_depth` | u64 | read-write | bytes of a connection the inspector lets through before it is set to forward; 0 inspects it for good |
| `flow.ips_given` | u64 | read | inspected connections given back to the host for the same reason after they were made, that frame lost |
| `flow.ips_kept` | u64 | read | connections kept with the host while new ones are made inspected, because a frame longer than oxips0 takes came on them. Each once, when it was to be made, and not again while that stays so |
| `flow.ips_made` | u64 | read | connections made inspected |
| `flow.ips_new` | uint | read-write | 1 makes new plain connections inspected - every frame to whatever reads oxips0 until it has let ips_depth bytes through, then forwarded in hardware - while something reads it and mflow_action is 2; 0 makes them forward |
| `flow.ips_unread` | u64 | read | connections kept with the host because they are to be inspected, nothing reads oxips0 and ips.loop is 0: each once, and made once something reads it |
| `flow.ipsec_flows` | int | read-write | tunnel connections in hardware: 0 (the default) leaves every connection an IPsec policy covers with the host; 1 puts a tunnel connection's encrypting direction in the flow table with its association, the fast path encrypting it on the engine, while the direction that arrives decrypted stays with the host and its inbound policy check |
| `flow.ipsec_gone` | u64 | read | tunnel connections taken out because their association was removed - a rekey, or the tunnel going |
| `flow.ipsec_made` | u64 | read | tunnel connections made, their encrypting direction in hardware |
| `flow.ipsec_refused` | u64 | read | connections left with the host because an IPsec policy covers them (the host applies it; made as plain flows they would leave in the clear) |
| `flow.ipsec_taken` | u64 | read | connections in hardware taken out because a policy added later covers them |
| `flow.ka_newer` | u64 | read | connections taken out because pf's state on their four numbers was made after them: their connection ended and a new one reuses the port |
| `flow.ka_numbers` | u64 | read | keepalive restamps that wrote a TCP connection's numbers into its pf states for pfsync |
| `flow.ka_numbers_failed` | u64 | read | restamps whose TCP numbers the fast path did not answer with |
| `flow.ka_numbers_none` | u64 | read | restamps whose TCP numbers no state took |
| `flow.ka_numbers_unchecked` | u64 | read | restamps of a TCP connection with no numbers to give pfsync: made or revived without them, or those of one revived with the check off not to be relied on; its peer's copy left as pf had it |
| `flow.ka_touched` | u64 | read | keepalive visits that restamped a connection's pf states, the coprocessor having counted traffic for it - each restamp told to pfsync |
| `flow.lif_applied` | u64 | read | port counts added to an interface |
| `flow.lif_apply` | int | read-write | 1 (the default): add the coprocessor's port counts - what it forwarded itself, which the interfaces' own counters never see - to those counters; 0 no |
| `flow.lif_counted` | string | read | what the coprocessor forwarded itself on each port (type 0), in and out, since attach - the traffic the interface's own counters do not see |
| `flow.lif_unknown` | u64 | read | port counts for a LIF no front port here has |
| `flow.lif_vlan` | u64 | read | port counts for a VLAN subinterface's logical interface |
| `flow.live_uid` | string | read-write | an instrument (discovery 5): write "add &lt;user&gt;" or "del &lt;user&gt;" to set or clear a user's bit in the coprocessor's table of users logged in; reading shows the last result |
| `flow.live_users` | string | read-write | the Captive Portal's clients as live users, a4:&lt;hex&gt;=&lt;user&gt; ... (scripts/xgs/cp_users.py) |
| `flow.luid_table` | string | read | the users 0 to 1023 whose bit is set in the coprocessor's table, read back |
| `flow.make_nonhop` | u64 | read | makes refused because a direction's next hop did not resolve - flow.accelerate says why for a make by hand |
| `flow.make_per_sweep` | int | read-write | at most this many flows made automatically per sweep (1 to 1024) |
| `flow.mflow_action` | uint | read-write | the action plain connections are made with from now on: 2 IPS, which has the fast path ask each connection's verdict for every frame, so a cut can drop it there; anything else FWD. XGS: Settings "Cut in hardware" sets it, at a save and at boot |
| `flow.nat_both` | u64 | read | attempts to make a connection pf translates at both ends, its source and its destination - as NAT reflection does: the host keeps it |
| `flow.nat_undone` | u64 | read | frames of translated connections, too long for the port they leave by, that the fast path handed back translated and that got their own addresses back |
| `flow.netmap_cut_refused` | u64 | read | inspected connections whose cut netmap_gate_cut 0 refused - each once; the sweep asks for the cut again once the port leaves netmap mode |
| `flow.netmap_gate` | int | read-write | 1 (the default): a connection is not made in hardware automatically while a front port either direction enters or leaves by - or the VLAN on it that its frames carry - is in netmap mode: a reader such as Suricata in IPS mode or Zenarmor holds it, and would miss the connection's middle and drop its end (measured 2026-11-12). Unless it is made inspected (ips_new; its cut is netmap_gate_cut's); it is made once the port leaves netmap mode. One in hardware already when the port enters netmap mode is given back (netmap_given). By hand (accelerate) it is made all the same, with a warning. 0: made as before |
| `flow.netmap_gate_cut` | int | read-write | with netmap_gate on, for a connection made inspected (ips_new) that a port in netmap mode carries: 0 (the default) refuses its cut to hardware after ips_depth, so it stays inspected for its whole life - cut, its closing frames came back through the netmap reader, which dropped them (measured 2026-11-12); 1 cuts it as before, safe once Suricata's stream.drop-invalid is off. XGS: Settings sets 1 while "Let rejected TCP segments through" is on |
| `flow.netmap_given` | u64 | read | connections in hardware netmap_gate gave back to the host because a port of theirs went into netmap mode after they were made: by the sweep, or instead of a revival |
| `flow.netmap_refused` | u64 | read | connections netmap_gate kept with the host - each once, when it was to be made, and not again while the port or VLAN it was kept for stays in netmap mode |
| `flow.nhop_cap` | u32 | read | next hops the table was allocated for: the board's |
| `flow.nhops` | u32 | read | next hops programmed now |
| `flow.other_port` | u64 | read | frames of a connection in the table that came by another front port or VLAN than its direction's: not noted, and a FIN or a RST among them judged by what that direction alone has said |
| `flow.over_out` | u64 | read | connections taken out at a frame on their four numbers that came after pf had seen both their ends close, or a reset: not revived for the next one |
| `flow.peer_room` | u64 | read | pf states of TCP connections given a gigabyte past their right edges at the make, for a pfsync peer's copy, while pfsync0 is up |
| `flow.period` | int | read-write | ticks between sweeps of the candidates; 0 stops them |
| `flow.pf_dying` | ulong | read | states pf's lookups passed over, asked under their key's row: pf was removing them or had marked them for purge (npuep_pf_get) |
| `flow.pf_sloppy` | int | read-write | 1 (the default) tells pf to stop judging the sequence numbers of every connection made in hardware, so its frames are not dropped when they come back to the host; 0 leaves pf judging them, for measuring only |
| `flow.pfsync_numbers` | uint | read-write | 1 (default): while pfsync0 is up, each keepalive restamp of a TCP connection writes the fast path's numbers into its pf states - they stay sloppy here - so that a pfsync peer's copy follows the connection and a peer taking over passes it; 0 off |
| `flow.port_down_out` | u64 | read | connections taken back to the host because a front port one of their directions leaves by lost its link (npuflow_port_down), or is in a lagg that does not send by it: the other end took it out of its LACP group, or another port of a failover is in use (npuep_lagg_look) |
| `flow.port_moved` | u64 | read | directions that went on by another front port or VLAN where they had left off: a station that has gone there, its connection made again by that port |
| `flow.port_quiet` | u64 | read | connections given back since a direction had said nothing by its own port for a second, while frames in its name came by another |
| `flow.ppp_refused` | u64 | read | candidate passes whose route leaves by a PPP link - PPPoE, PPTP or L2TP: the coprocessor is given nothing that can carry a PPP header, so the host keeps the connection |
| `flow.release` | string | read-write | write a connection's index (flow.flows's first column) to hand it back to the host and keep it there until pf lets its state go; "&lt;index&gt; &lt;rev&gt;", with the rev the table prints beside it, refuses an index given to another connection since. Reading shows the last result |
| `flow.released` | u64 | read | connections handed back to the host one at a time, from the Flows page |
| `flow.remade` | u64 | read | connections the fast path let go of while pf still held them, made again from the identities their frames came back under |
| `flow.remake_held` | u64 | read | connections the fast path gave back soon after they were made, left with the host for a wait before they are made again |
| `flow.revive_failed` | u64 | read | revivals the far side did not take, remade instead |
| `flow.revive_hold` | int | read-write | 0 (the default): a connection the fast path gives back is revived in place every time, as the XGS 3300 does. 1: revived four times in four seconds and given back again, it is taken out and left with the host for a wait, a second doubling to a minute - the rule before issue 717, an instrument now |
| `flow.revive_newer` | u64 | read | revivals refused because pf's state on the four numbers was made after the connection: a new one reuses the port |
| `flow.revived` | u64 | read | connections the fast path gave back, put back to VALID in place with their microflows as they were |
| `flow.rt` | u64 | read | connections made with a next hop a firewall rule names - pf's route-to or reply-to - in place of the main routing table's route (#1182) |
| `flow.rt_kept` | u64 | read | times a connection a rule sends by a gateway was left to the host - a dup-to, a gateway of the other family or none, two gateways for one direction, or a tunnelled connection - an attempt each |
| `flow.sloppy_marked` | u64 | read | pf states of connections made in hardware told to stop judging sequence numbers, so the frames that come back to the host are not dropped |
| `flow.station_full` | u64 | read | next hops behind a bridge whose machine the table of those had no place for: its move is not noticed |
| `flow.station_moves` | u64 | read | machines behind a bridge that were heard by another of its ports than what goes to them in hardware leaves by (npuflow_station_heard) |
| `flow.station_out` | u64 | read | connections taken back to the host because their machine had gone to another port of its bridge; each is made again from there |
| `flow.streak_out` | u64 | read | connections taken out at a streak's end, flow.revive_hold 1 |
| `flow.tag` | string | read-write | a rule's tag the owner keeps with the host: a connection any of whose pf states carries it is not made. Letters, digits, _, - and ., up to 63; empty is none. As scripts/xgs/flow_exclude.php writes XGS: Settings' one |
| `flow.tagged` | u64 | read | times a connection was not made or revived because a rule tagged it with flow.tag |
| `flow.taken` | u64 | read | connections taken out of hardware since the driver loaded, for any reason: those of auto_gone are among them |
| `flow.tcp_checked` | u64 | read | TCP connections made with their window checked in hardware |
| `flow.tcp_followed` | u64 | read | revivals sent with the connection's numbers and the check off (tcp_revive 3) |
| `flow.tcp_follows` | int | read | 1 once it is known that the fast path moves the numbers of a connection revived with the check off: from the first one on vendor versions 21 and 22, and once it has been seen to on another; until then none of theirs is used |
| `flow.tcp_from_segs` | u64 | read | connections made or revived with a window made from the latest segment the host saw in each direction, pf's numbers having stopped |
| `flow.tcp_given` | u64 | read | of flow.tcp_handback, connections the fast path had given back already, their numbers completed with what crossed the host since |
| `flow.tcp_handback` | u64 | read | take-backs whose window numbers pf took, its sloppy mark cleared |
| `flow.tcp_kept` | u64 | read | take-backs of a checked connection left sloppy in pf: given back by the fast path already, closing, or its numbers did not look like a window |
| `flow.tcp_last` | string | read | what the last take-back of a checked connection did with its window, and why |
| `flow.tcp_revive` | int | read-write | how a revival treats a connection whose window is checked: 3 (the default) sends it back with its window's numbers and the check off, so that the fast path drops nothing by them and moves them on, and its FIN and its reset are judged by them and pf takes them at a take-back, also of a connection given back; 0 sends it back with none, as every revival did before, its FIN and its reset judged by nobody; 2 sends it back with a window made from the latest segment the host saw each way, and makes a connection whose pf numbers have stopped with one too; 1 reclaims it for the fast path's window and sends that back. 1 and 2 are instruments, measured on the XGS 3300 to drop ordinary segments (issue #679) |
| `flow.tcp_revived` | u64 | read | connections made with the check and revived without it and without numbers: tcp_revive 0, or 3 and the fast path did not answer with them or which of them were the latest could not be told, or 2 and no segment of one of its directions to make the window from |
| `flow.tcp_rewrites` | u64 | read | TCP connections not made because pf modulates their sequence numbers or timestamps |
| `flow.tcp_seg_waits` | u64 | read | revivals of a checked connection that waited for a segment of each direction first |
| `flow.tcp_segs_last` | string | read | the last window made from the host's latest segments, or why one could not be |
| `flow.tcp_unchecked` | u64 | read | TCP connections made without the check: a rule asked for keep state (sloppy), or pf's numbers had stopped when the connection was in hardware before and the host had no segment of each direction to make the window from, or tcp_window is 0 |
| `flow.tcp_unsure` | u64 | read | times a connection's numbers were not to be relied on: whether they or what crossed the host was ahead could not be told, or flow.tcp_follows was 0. Not used then for a connection revived with the check off, or given back |
| `flow.tcp_window` | int | read-write | 1 (the default): the fast path checks an offloaded TCP connection's window, filled from pf's numbers when it is made, and pf takes the fast path's numbers back when the connection is taken back, its sloppy mark cleared. 0: sent with the check off and left sloppy in pf, as before (issue #679) |
| `flow.tuple_mismatch` | u64 | read | attempts to make a connection of a frame that arrived with the addresses a translated connection's frames leave with - sent to the inside address itself, or translated already: none is made of it |
| `flow.v6_refused` | u64 | read | IPv6 connections left with the host because pf translates them |
| `flow.verdict` | string | read-write | write "&lt;index&gt; &lt;verdict&gt; [&lt;rev&gt;]" to change a connection's verdict on the coprocessor: 0 hands its frames to the inspector's virtual function, 1 drops them there, 2 forwards them again - only for a connection made with mflow_action 2 and the fast path's IPS switch on, any other is refused; with the rev flow.flows prints beside the index, an index given to another connection since is refused. Reading shows the last result |
| `flow.vlan` | u64 | read | connections made with a VLAN on either side |
| `flow.vlan_flows` | int | read-write | 1 (the default): a connection routed by a VLAN subinterface of a front port is made in hardware - its VLAN given a logical interface, its next hops naming the VLANs they leave by and its microflows writing the tag (discovery 10). 0: every such connection stays with the host, and the VLANs' logical interfaces are shut |
| `flow.vlan_kept` | u64 | read | times a VLAN's connection was left to the host - flow.vlan_flows 0, or a VLAN in a bridge, on a bridge or on a lagg - an attempt each |
| `flow.vlan_lif_added` | u64 | read | VLANs' logical interfaces made |
| `flow.vlan_lif_changed` | u64 | read | VLANs' logical interfaces updated, opened or shut |
| `flow.vlan_lif_failed` | u64 | read | VLANs' logical interface commands refused or lost |
| `flow.vlan_lif_repaired` | u64 | read | VLANs' logical interfaces made again, the fast path having lost them |
| `flow.vlan_lif_table` | string | read | the VLAN subinterfaces' logical interfaces on the fast path |
| `giu` | node |  | the packet coprocessor's datapath |
| `giu.answers` | u64 | read | answers received |
| `giu.buf_size` | int | read | receive buffer size, as the device asked for it |
| `giu.commands` | u64 | read | commands posted on the management channel |
| `giu.ips_vf_cfg` | string | read | the coprocessor's other functions' configuration, read through this one's BAR2 where hw.npuep.ips_vf published it (discovery 4) |
| `giu.last_meta` | string | read | the last received frame's port tag and the fast path's sixty-four bytes of metadata, decoded as usfp_kn_md the way the OCTEON TX driver reads its own (an instrument) |
| `giu.last_wan_meta` | string | read | the last received frame on wan_filter_tag, decoded like last_meta (an instrument for pinning the IPsec marker) |
| `giu.link` | int | read | the device's own account of the host link: 1 up, 0 down |
| `giu.link_changes` | u64 | read | link-change notifications received |
| `giu.loopback` | int | read-write | send transmitted frames straight back up the receive path |
| `giu.mirror` | string | read | the fast path's copies of what it forwarded (control message type 6, sent while the configuration word has FP_PKT_DUMP): how many arrived for each direction, and what became of them - given to the packet capture of the port they name, or not |
| `giu.module_media` | string | read-write | what the module in each cage is: '&lt;interface&gt; &lt;subtype at 1G&gt; &lt;subtype at 10G&gt;', 0 unread |
| `giu.netmap` | int | read | native netmap adapters on the front ports (hw.npuep.netmap at the loader; 0 leaves netmap its emulated adapter) |
| `giu.netmap_port` | node |  | the native netmap adapter's counts, by port |
| `giu.netmap_port.<front port>` | node |  | this front port's netmap rings |
| `giu.netmap_port.<front port>.nm_tx` | u64 | read | frames copied from the transmit rings onto the GIU |
| `giu.netmap_port.<front port>.nm_tx_drop` | u64 | read | frames not sent: longer than a GIU buffer holds behind its header, shorter than an Ethernet header, or a slot with a broken index or length (in giu.tx_toolong and the output errors too) |
| `giu.netmap_port.<front port>.nm_tx_full` | u64 | read | transmit syncs that found their GIU queue full and left slots for the next |
| `giu.netmap_port.<front port>.ring<N>` | node |  | this receive ring: the frames of the GIU receive queue of its number |
| `giu.netmap_port.<front port>.ring<N>.nm_rx` | u64 | read | frames copied into the receive ring |
| `giu.netmap_port.<front port>.ring<N>.nm_rx_drop` | u64 | read | frames dropped: no free slot, a frame longer than one netmap buffer, or a slot with a broken buffer index (in the input drops too) |
| `giu.netmap_port.<front port>.ring<N>.nm_rx_toolong` | u64 | read | of those, frames longer than one netmap buffer (dev.netmap.buf_size) |
| `giu.netmap_port.<front port>.rings` | int | read | receive and transmit rings, and host rings each way: one a GIU receive queue |
| `giu.netmap_slots` | int | read | slots in each native netmap ring (hw.npuep.netmap_slots at the loader: a power of two from 256 to 8192, default 1024) |
| `giu.notifications` | u64 | read | unsolicited notifications from the coprocessor |
| `giu.pkt_offset` | int | read | offset the ingress class was asked to place frames at |
| `giu.poll_ms` | int | read-write | milliseconds between two polls of the receive rings (1-100; tunable hw.npuep.giu.poll_ms) |
| `giu.queue_stats` | string | read | the device's per-queue packet counts, each direction |
| `giu.queues` | int | read | queues each way the datapath is set up with: as many as there are CPUs, at most four, as the vendor's host driver takes (#890; hw.npuep.giu.queues forces 1 to 4) |
| `giu.ready_ms` | int | read | how long the device took to say DEV_READY at this attach, in milliseconds |
| `giu.ready_wait` | int | read | seconds DEV_READY is waited for at attach, and past them only while the coprocessor is still coming up, within boot_wait (hw.npuep.giu.ready_wait at the loader, 10 to 120) |
| `giu.rings` | string | read | both ends of every transmit, receive and buffer-pool ring, read live, as producer/consumer |
| `giu.rx_addr_last` | string | read | the last descriptor that named a buffer other than its cookie's, and both buffers' shapes (#890) |
| `giu.rx_addr_mismatch` | u64 | read | descriptors whose own buffer address is not the buffer their cookie names (#890) |
| `giu.rx_addr_other` | u64 | read | of those, an address that is another of the receive buffers |
| `giu.rx_bad` | u64 | read | descriptors refused: unstamped, or a length that cannot be a frame |
| `giu.rx_bad_cookie` | u64 | read | of those, a cookie outside the receive buffers |
| `giu.rx_bad_len` | u64 | read | of those, an offset and length that cannot be a frame |
| `giu.rx_bad_len_long` | u64 | read | of rx_bad_len, an offset and length past the buffer |
| `giu.rx_bad_len_short` | u64 | read | of rx_bad_len, lengths under the header and an Ethernet header |
| `giu.rx_budget` | int | read-write | frames one poll may take, shared by the four queues (4-4096; tunable hw.npuep.giu.rx_budget) |
| `giu.rx_bytes` | u64 | read | bytes received, not counting the sixty-six byte header |
| `giu.rx_double_return` | u64 | read | buffers given back while already in a pool, and refused (#748) |
| `giu.rx_dropped` | u64 | read | frames dropped after being read out of the pool |
| `giu.rx_flowid` | int | read-write | 1: a received frame carries its receive queue as its flow id (default 0) |
| `giu.rx_good_last` | string | read | the last frame delivered to a front port: its descriptor, to read a refused one's beside (#890) |
| `giu.rx_irqs` | string | read | doorbells rung for each receive queue |
| `giu.rx_late_bad` | u64 | read | zero headers whose buffer was still so when looked at again a pass later |
| `giu.rx_late_last` | string | read | the last buffer held back a pass and looked at again: how long, and its shape (#890) |
| `giu.rx_late_ok` | u64 | read | zero headers whose buffer, held back a pass, held a header when looked at again (#890) |
| `giu.rx_late_test` | int | read-write | hold back this many more frames' buffers a pass, whatever they hold, to try the third look where no header is zero (0-100) |
| `giu.rx_late_tested` | u64 | read | buffers giu.rx_late_test held back and looked at again |
| `giu.rx_marker` | int | read | 1 if each receive buffer carries a marker where its frame will start, from when it is given to the device until the frame lands (#890; tunable hw.npuep.giu.rx_marker) |
| `giu.rx_marker_late` | u64 | read | of those slots, the ones whose frame had landed by a later pass: frames once taken as they were |
| `giu.rx_marker_skipped` | u64 | read | of those slots, the ones still marked after two ticks, skipped (in rx_bad too) |
| `giu.rx_marker_test` | int | read-write | make this many more frames look not landed for one pass - the marker over their first bytes, put back on the next - to try the wait where none is late (0-100) |
| `giu.rx_marker_tested` | u64 | read | frames giu.rx_marker_test held a pass and gave their bytes back |
| `giu.rx_marker_waits` | u64 | read | passes that found a filled descriptor whose buffer still held the marker, and left it for the next (#890) |
| `giu.rx_msix` | int | read | 1 when the receive queues were added on the GIU's doorbells (tunable hw.npuep.giu.rx_msix) |
| `giu.rx_nobuf` | u64 | read | frames dropped because no mbuf cluster was available |
| `giu.rx_packets` | u64 | read | frames received |
| `giu.rx_port` | node |  | frames received, counted by the port identifier they arrived with |
| `giu.rx_port.<front port>` | u64 | read | frames received on this front port |
| `giu.rx_q<N>` | u64 | read | frames received on this receive queue |
| `giu.rx_refused_last` | string | read | the last slot of each kind still wrong after the second look: its descriptor, and its buffer's shape without an address (#890) |
| `giu.rx_reread_hdr_bad` | u64 | read | frames with tag 0 and all-zero metadata still so after it, passed on as before |
| `giu.rx_reread_hdr_ok` | u64 | read | frames with tag 0 and all-zero metadata that held a header on the second look (#890) |
| `giu.rx_reread_len_ok` | u64 | read | lengths that could not be a frame and were right on the second look (#890) |
| `giu.rx_reread_us` | int | read-write | microseconds a length that cannot be a frame, or a tag of 0 with all-zero metadata, is read again before it is refused; 0 looks once (0-100; tunable hw.npuep.giu.rx_reread_us) |
| `giu.rx_stale` | u64 | read | of those, a descriptor naming a buffer not in a pool: an earlier lap's (#748) |
| `giu.rx_task_frames` | u64 | read | frames those passes took; the rest of rx_packets the poll took |
| `giu.rx_task_runs` | u64 | read | passes over the receive rings the doorbells asked for |
| `giu.rx_ucast` | node |  | of the frames in rx_port, those addressed to one station: neither broadcast nor multicast (issue 1238) |
| `giu.rx_ucast.<front port>` | u64 | read | frames received on this front port addressed to one station |
| `giu.rx_unfilled_late` | u64 | read | of those descriptors, the ones found filled on a later pass: frames once dropped |
| `giu.rx_unfilled_skipped` | u64 | read | of those descriptors, the ones still unfilled after two ticks, skipped (in rx_bad too) |
| `giu.rx_unfilled_waits` | u64 | read | passes that found a descriptor the producer index had passed still unfilled, and left it for the next (#748) |
| `giu.rx_untagged` | u64 | read | frames whose port identifier matched no front port |
| `giu.rx_untagged_frame` | string | read | the last frame whose port identifier matched no front port: its tag, its metadata and the head of the frame, as hex - what the coprocessor sends the host on no port |
| `giu.rx_untagged_kinds` | string | read | the frames whose port identifier matched no front port, by kind and how many: tag, length, metadata, EtherType, IP protocol, TCP flags and options - no address |
| `giu.rx_zero_written` | u64 | read | zero headers still zero after the second look in a buffer that held the marker: zeros the device wrote (#890) |
| `giu.sa_meta_frames` | u64 | read | received frames whose metadata word at +16 (where last_meta reads sa_index) is non-zero |
| `giu.stats` | string | read | the device's own packet counters, asked for when this is read |
| `giu.tx_bytes` | u64 | read | bytes transmitted, not counting the sixty-six byte header |
| `giu.tx_fallback` | u64 | read | frames a full queue handed to the stack's send queue instead |
| `giu.tx_full` | u64 | read | transmits deferred because the ring was full |
| `giu.tx_ipsec` | u64 | read | frames sent with the encrypt request in their metadata (the IPsec output step's envelopes) |
| `giu.tx_packets` | u64 | read | frames transmitted |
| `giu.tx_q<N>` | u64 | read | frames transmitted on this transmit queue |
| `giu.tx_toolong` | u64 | read | frames refused because they did not fit a buffer |
| `giu.txq` | int | read | transmit queues the stack sends on directly (hw.npuep.giu.txq, capped by the queues) |
| `giu.wan_filter_tag` | u16 | read-write | set to a port tag (e.g. the WAN's) to capture that port's frames in last_wan_meta, so a decrypted frame's metadata is not overwritten by the management session's LAN frames; 0 off |
| `gone` | uint | read | 1 once the coprocessor is taken as gone - a read answered all ones, or its fast path stopped answering the heartbeat; nothing more is read from it until the driver is brought up again |
| `handshake` | u64 | read | handshake word as last read by the heartbeat |
| `handshake_again` | u64 | read | beats that gave HOST_INIT again in the bring-up window: the coprocessor had set its side of the handshake up afresh since this host's (#1432) |
| `heartbeat` | node |  | the heartbeat with the fast path: asked every period_ms, answered with its sequence |
| `heartbeat.answered` | u64 | read | beats the fast path took off queue 0 - its answer on this family |
| `heartbeat.dead_ms` | uint | read-write | no answer for this long and the fast path is taken as stopped, said once |
| `heartbeat.deaths` | u64 | read | times it went dead_ms without answering |
| `heartbeat.gone_ms` | uint | read-write | no answer for this long, and never before dead_ms, and the coprocessor is taken as gone: nothing more read from it until the driver is loaded again (dev.npuep.0.gone, fastpath.py); 50000 by default. Set to dead_ms, 30000, it is taken as gone as soon as stopped, as before |
| `heartbeat.late_ms` | uint | read-write | no answer for this long is late, and said once in the system log |
| `heartbeat.lates` | u64 | read | times the fast path went late_ms without answering |
| `heartbeat.on` | int | read-write | 1 (the default) sends a beat every period_ms and watches it taken; 0 stops |
| `heartbeat.period_ms` | uint | read-write | how often the fast path is asked, in milliseconds; 5000, the vendor's period |
| `heartbeat.revivals` | u64 | read | times it answered again after being taken as stopped |
| `heartbeat.rtt_max_us` | u64 | read | the longest of those since the module was loaded |
| `heartbeat.rtt_us` | u64 | read | the last answer's time from sent to answered, in microseconds |
| `heartbeat.sent` | u64 | read | beats sent |
| `heartbeat.seq` | uint | read | the last sequence sent |
| `heartbeat.since_answer_ms` | u64 | read | milliseconds since the fast path last answered, or since the heartbeat began |
| `heartbeat.state` | string | read | off, waiting (no answer yet), alive, late or dead |
| `heartbeat.unmatched` | u64 | read | 0 on this family, whose answer is a beat taken, never another's |
| `heartbeat.unsent` | u64 | read | beats not sent: the last one not taken yet, queue 0 full, or no mbuf |
| `heartbeats` | u64 | read | HOST_ALIVE writes since attach |
| `iftable` | string | read | the front ports' interface table on the coprocessor: confirmed, or why not - one line without addresses, which verify.sh prints |
| `ips` | node |  | the inspector's function and oxips0 (discovery 4) |
| `ips.back` | u64 | read | frames handed back to the fast path or waiting for room to be, let through or with nothing reading |
| `ips.dropped` | u64 | read | frames dropped here |
| `ips.held` | u64 | read | frames that found the queue back to the fast path full and waited until there was room in it |
| `ips.held_most` | u64 | read | the most that waited at one time, of 1024; one that comes beyond them is dropped |
| `ips.long` | u64 | read | frames longer than oxips0's MTU, dropped |
| `ips.look_found` | u64 | read | of those, with a frame there |
| `ips.look_taken` | u64 | read | and the frames they took |
| `ips.look_us` | uint | read-write | microseconds between the looks at the inspector's function's ring while its frames come: it has no doorbell. Further apart once none has come for a hundredth of a second, and the poll's tick alone after a second. 0, or a tick and more: the tick alone, up to one late for every frame |
| `ips.looks` | u64 | read | looks at the ring between the poll's ticks (look_us) |
| `ips.loop` | int | read-write | while nothing reads oxips0: 1 hands every frame straight back, sets its connection to forward and makes new ones so, as without an inspector; 0 drops them, and keeps new connections with the host while flow.ips_new is 1 |
| `ips.nomd` | u64 | read | frames let through with no metadata kept for their connection, dropped |
| `ips.passed` | u64 | read | frames the inspector let through oxips0, handed back or waiting for room to be |
| `ips.rx` | u64 | read | frames the fast path sent the inspector |
| `ips.unkeyed` | u64 | read | frames that were not IP, so had no key, dropped |
| `ips.up` | u64 | read | of those, given to oxips0 for an inspector reading it |
| `ipsec` | node |  | the kernel's IPsec offload offers to the front ports |
| `ipsec.accept_decrypt` | int | read-write | accept an offered AES-GCM DECRYPT association for real (SA_ADD, kept, returned to the kernel) so the engine decrypts inbound ESP in place and marks the frame - off by default, on at attach with the tunable hw.npuep.ipsec_on=1 |
| `ipsec.accept_encrypt` | int | read-write | accept an offered AES-GCM ENCRYPT association for real: the engine is given it and the kernel's ESP output step is taken from it, so every packet of it is encrypted by the engine from a frame this driver lays out - off by default, on at attach with the tunable hw.npuep.ipsec_on=1 |
| `ipsec.accept_encrypt_fail` | u64 | read | encrypt associations declined: no next hop on this port, the engine refused, the transform could not be taken, or the kernel let go |
| `ipsec.accept_fail` | u64 | read | decrypt associations the engine refused, or no free index |
| `ipsec.accepted` | u64 | read | decrypt associations installed on the engine and kept |
| `ipsec.accepted_encrypt` | u64 | read | encrypt associations installed on the engine and taken |
| `ipsec.esn_decrypt` | int | read-write | take an inbound association with extended sequence numbers on the engine (SA_ADD's ext_seq bit), on by default since measured; 0 leaves it with the kernel. Outbound ones are always taken |
| `ipsec.esn_refused` | u64 | read | inbound associations with extended sequence numbers left to the kernel because esn_decrypt is off |
| `ipsec.esn_taken_decrypt` | u64 | read | inbound associations with extended sequence numbers on the engine (esn_decrypt on) |
| `ipsec.esn_taken_encrypt` | u64 | read | outbound associations with extended sequence numbers on the engine |
| `ipsec.interposed` | int | read | 1 once an association's ESP transform points into this module: it stays loaded until the host restarts (#1230) |
| `ipsec.lifetime_pushes` | u64 | read | times what tunnel flows encrypted was added to an association's lifetime in the kernel (ipsec_accel_drv_sa_lifetime_update) |
| `ipsec.offered` | u64 | read | associations the kernel offered to a front port that owns an end |
| `ipsec.offered_decrypt` | u64 | read | of those, the inbound (this port owns the destination) |
| `ipsec.offered_encrypt` | u64 | read | of those, the outbound (this port owns the source) |
| `ipsec.probe` | int | read-write | test aid: hand each offered AES-GCM association to the engine (SA_ADD) and take it straight back (SA_DEL), to see it is accepted; still declined to the kernel. For a manual association, not a live tunnel |
| `ipsec.probe_fail` | u64 | read | probes the engine refused or that did not send |
| `ipsec.probe_ok` | u64 | read | probes the engine accepted (SA_ADD rc 0) |
| `ipsec.removed` | u64 | read | accepted associations the kernel later removed (SA_DEL) |
| `ipsec.removed_encrypt` | u64 | read | accepted encrypt associations the kernel later removed |
| `ipsec.rx_bad` | u64 | read | frames whose envelope did not parse: too short, not ESP over IPv4 or IPv6, a trailer naming something other than IPv4 or IPv6 inside, an inner length that does not add up |
| `ipsec.rx_blocked` | u64 | read | inner packets the firewall's enc0 rules refused |
| `ipsec.rx_done` | u64 | read | decrypted frames terminated and queued to IP as their inner packet |
| `ipsec.rx_last_word` | u32 | read | the sa word of the last marked frame: handle (SA_ADD index + 1) in the low 16 bits, the association's revision in the high 16 |
| `ipsec.rx_noenc` | u64 | read | dropped because enc0 does not exist (never delivered unfiltered) |
| `ipsec.rx_nokey` | u64 | read | the kernel no longer holds the association (a rekey in flight) |
| `ipsec.rx_nosa` | u64 | read | marked frames whose handle, revision, SPI or direction match no accepted association of ours |
| `ipsec.rx_queuefail` | u64 | read | inner packets netisr would not queue |
| `ipsec.rx_v6` | u64 | read | of those, frames carrying IPv6 inside, delivered to IPv6 input |
| `ipsec.sas` | string | read | associations the kernel has offered to a front port (recorded; declined for now) |
| `ipsec.tx_accel` | u64 | read | packets this host generated, tagged by the kernel's own offload path and wrapped for the engine at the port's transmit |
| `ipsec.tx_bypass` | u64 | read | frames the kernel tagged as bypass: sent plain, as told |
| `ipsec.tx_drop` | u64 | read | dropped: not ready, a bundle, a short packet, neither IPv4 nor IPv6 inside, or not taken by the port |
| `ipsec.tx_fragmented` | u64 | read | inner packets fragmented before the envelope, each fragment its own ESP frame |
| `ipsec.tx_natt` | u64 | read | envelopes written with the NAT-T UDP header (RFC 3948) for the engine |
| `ipsec.tx_needfrag` | u64 | read | inner packets too big that may not be fragmented (DF): a forwarded one is answered with ICMP fragmentation needed, one of this host's is dropped |
| `ipsec.tx_nobuf` | u64 | read | dropped: no mbuf or tag for the envelope |
| `ipsec.tx_nonhop` | u64 | read | dropped: no next hop for the far end on this port yet |
| `ipsec.tx_nosa` | u64 | read | frames the kernel tagged for an association not accepted on this port: dropped, never sent in the clear |
| `ipsec.tx_orig` | u64 | read | packets passed to the kernel's own esp_output: the association is not mirrored |
| `ipsec.tx_own_df` | u64 | read | this host's own IPv4 packets too big for the tunnel's path and marked DF, fragmented all the same rather than answered EMSGSIZE, which tcp_output loops on (#644) |
| `ipsec.tx_own_refused` | u64 | read | this host's own IPv6 packets too big for the tunnel's path, dropped with ENOBUFS (not fragmented here) |
| `ipsec.tx_taken` | u64 | read | forwarded packets wrapped for the engine at the interposed output step |
| `ipsec.tx_toobig` | u64 | read | dropped: a fragment's envelope would still not fit the port's MTU |
| `ipsec.win_refused` | u64 | read | decrypt associations left to the kernel because their replay window is not a power of two or is above the engine's 4096 |
| `nwa` | node |  | the network agent, which owns the front ports |
| `nwa.commands` | u64 | read | mailbox transactions completed |
| `nwa.dump` | string | read-write | write "offset words" in hex, read back that part of the window |
| `nwa.failures` | u64 | read | transactions the agent refused or answered malformed |
| `nwa.mac_carrier_retells` | u64 | read | times a port's carrier came up and the switch was told its address again, unchanged: a port the agent takes down and up can come back with its own-address entry closed (#1165). Not an address change - mac_retells counts those |
| `nwa.mac_heal` | int | read-write, and a loader tunable | 1 (the default): a port that receives broadcast and nothing addressed to it for mac_heal_quiet seconds while it sends has its address named to the switch again, up to three times while its carrier stays up (issue 1238). 0: never |
| `nwa.mac_heal_quiet` | int | read-write, and a loader tunable | seconds with nothing addressed to a port before mac_heal names its address again (60 by default, 10 at the least) |
| `nwa.mac_heal_test` | string | read-write | a test: write a front port's label and the switch is told an address not its own for it, for mac_heal to find and put right; the port receives no unicast until then |
| `nwa.mac_heals` | u64 | read | times mac_heal named a port's address to the switch again |
| `nwa.mac_heals_cured` | u64 | read | of those, the ones after which frames addressed to the port arrived within mac_heal_quiet seconds |
| `nwa.mac_retells` | u64 | read | times a port's interface took another address after it came up and the switch was told it - OPNsense's MAC address field, or the interface put back on its hardware address |
| `nwa.macs_from_agent` | int | read | front ports that took their own address from the agent - the appliance's range, as the vendor's software gives them (issue 730); -1 until the agent has been asked, 0 with the loader tunable hw.npuep.mac_from_agent at 0. The boot hook waits for it |
| `nwa.mtu` | string | read | each front port's MTU as the agent last accepted it, 0 for none yet |
| `nwa.mtu_follow` | int | read-write | 1 (the default): each front port's MTU is given to the network agent, which sets the switch port's frame limit from it (issue 706). 0: not given |
| `nwa.mtu_sets` | u64 | read | MTUs the agent accepted |
| `nwa.probe` | string | read-write | write a request as hex words, read back what the agent answered |
| `nwa.ready` | int | read | 1 once the agent has brought a front port up. 0 while its window is found and no port is up yet: for some seconds at a start, and for as long as the agent answers nothing (nwa.silent) |
| `nwa.silences` | u64 | read | times the agent fell silent since the driver was loaded |
| `nwa.silent` | int | read | 1 while the agent answers nothing: a request stayed without an answer for 30 seconds, and none has been answered since. The ports are asked again until it answers |
| `nwa.timeouts` | u64 | read | transactions the agent never answered |
| `pcie_order` | string | read | the coprocessor's PCIe relaxed ordering and no-snoop, which attach clears (#748) |
| `ring` | int | read-write | write a doorbell number to ring it; harmless with nothing posted |
| `rpc` | string | read-write | write "offset words" in hex, read back that part of the control-message window |
| `rpc_channel` | node |  | the control-message channel |
| `rpc_channel.board_conn` | u32 | read | connections the board holds, from its platform block |
| `rpc_channel.board_cores` | u8 | read | the coprocessor's cores, from its platform block |
| `rpc_channel.board_mflow_to` | u32 | read | the board's default microflow timeout, seconds |
| `rpc_channel.board_nhop` | u32 | read | next hops the board holds, from its platform block |
| `rpc_channel.board_rings` | u8 | read | high-priority rings the board asks for, from its platform block |
| `rpc_channel.board_sas` | u32 | read | IPsec associations the board holds, from its platform block |
| `rpc_channel.cmd_shift` | int | read | how much higher the coprocessor numbers its commands from 36 on than vendor version 21 and 22 do: 0, 1 for vendor version 23's numbering, -1 when it could not be found (issue 736) |
| `rpc_channel.command` | string | read-write | send one command by hand: the command number - vendor version 22's, placed like the driver's own on the coprocessor's numbering - then its payload, all hexadecimal |
| `rpc_channel.command_as_written` | int | read-write | 1 sends a command given to rpc_channel.command by the number written; 0, the default, moves it from 36 on as the driver's own are moved (cmd_shift) |
| `rpc_channel.counters_clear` | int | write | write 0, 1, 2 or 3 to zero the coprocessor's debug, fast-path, port or direct-forwarding counters - vendor version 21 has no direct-forwarding ones (discovery 13) |
| `rpc_channel.dbell_dropped` | int | read | configuration doorbells skipped under hw.npuep.rpc_dbell_drop, the instrument |
| `rpc_channel.hi_commands` | u64 | read | commands posted on the high ring without a wait |
| `rpc_channel.hi_fallback` | u64 | read | commands meant for the high ring that were waited for on the low one |
| `rpc_channel.hi_full` | u64 | read | times the high ring was full and the command waited on the low ring instead |
| `rpc_channel.hi_off` | int | read-write | 1 posts nothing on the high ring: every command is waited for on the low one |
| `rpc_channel.hi_probe` | string | read-write | write anything to post one harmless read on the high ring and watch it taken; reading shows what the last write saw |
| `rpc_channel.mac_updates` | u64 | read | front-port interface entries given the port's new address after it took its own from the network agent (issue 730) |
| `rpc_channel.open` | int | read | the target has taken this host's configuration |
| `rpc_channel.open_tries` | int | read | attempts it took to open the channel - more than one when the target claimed the window before it listened (issue 736) |
| `rpc_channel.platform` | string | read | the board's platform name, from PLATFORM_READ |
| `rpc_channel.platform_len` | int | read | bytes the platform block came back as: 228 from vendor version 21, 232 from 22 and 23 |
| `rpc_channel.platform_version` | string | read | the platform block's version field: a git hash from vendor version 21, UNKNOWN_VERSION after it |
| `rpc_channel.probe` | int | read-write | write anything to send one harmless read command and report what came back |
| `rpc_channel.sfos` | int | read | the vendor version the coprocessor runs - 21, 22 or 23 - from its platform block; 0 when not known (sfosnum.h) |
| `rpc_channel.state` | string | read | the channel and its ring, read live |
| `rpc_channel.wait_n` | u64 | read | answers waited for; wait_us_sum / wait_n is the average |
| `rpc_channel.wait_us_last` | u32 | read | the last wait for an answer, microseconds |
| `rpc_channel.wait_us_max` | u32 | read | the longest wait for an answer, microseconds |
| `rpc_channel.wait_us_sum` | u64 | read | microseconds spent waiting for answers, all commands |
| `rpc_state` | string | read | the control-message channel's state block, decoded |
| `temperature` | temperature (IK) | read-write | the coprocessor's SoC sensor, fed over the management link for OPNsense's widget |

### `dev.fchemmc.0`, the AMD FCH eMMC controller's driver

5 sysctls from [`fchemmc.c`](../contrib/fchemmc/fchemmc.c); the names below follow `dev.fchemmc.0.`.

| `dev.fchemmc.0.` ... | type | access | what it is |
|:---|:---|:---|:---|
| `bus_test` | int | read | Width EXT_CSD read back the same at (4), failed (1), not run (0) |
| `clear_transfer_mode` | int | read | Transfer Mode cleared before a command without data |
| `d0_failed` | int | read | Full resets after which D0 did not read back |
| `d3_cycles` | int | read | Full resets through D3hot and back to D0 |
| `no_soft_reset` | int | read | PMCSR No_Soft_Reset bit: D3hot keeps state (1), resets it (0) |

And at the top of the tree, from [`contrib/fchemmc/fchemmc.c`](../contrib/fchemmc/fchemmc.c):

| sysctl | type | access | what it is |
|:---|:---|:---|:---|
| `hw.fchemmc` | node |  | AMD FCH SD/eMMC controller |
| `hw.fchemmc.disable` | int | read, set as a loader tunable | Leave the controller to the built-in sdhci_pci |
| `hw.fchemmc.enable_msi` | int | read, set as a loader tunable | Enable MSI interrupts |

## Loader tunables

Read by the drivers when they attach, from `/boot/loader.conf`, `/boot/loader.conf.local` or a row
of System: Settings: Tunables. *Set from* names XGS: Settings where that page writes the tunable,
as a row of OPNsense's own Tunables ([apply.php](../src/opnsense/scripts/xgs/apply.php)). *Default* is the value the driver starts
from where its source gives it as a constant; where the driver works one out, the function that
reads the tunable says how.

| tunable | default | read by | set from | in |
|:---|:---|:---|:---|:---|
| `hw.octep.flow_max` |  | `octep_dp_add_sysctls()` | XGS: Settings | [`octep_dp.c`](../contrib/octep/octep_dp.c) |
| `hw.octep.txq` |  | `octep_dp_add_sysctls()` | XGS: Settings | [`octep_dp.c`](../contrib/octep/octep_dp.c) |
| `hw.octep.ipsec_on` |  | `octep_ipsec_attach()` | XGS: Settings | [`octep_ipsec.c`](../contrib/octep/octep_ipsec.c) |
| `hw.octep.ipsec_flows` |  | `octep_ipsec_attach()` | XGS: Settings | [`octep_ipsec.c`](../contrib/octep/octep_ipsec.c) |
| `hw.octep.ipsec_esn_decrypt` |  | `octep_ipsec_attach()` |  | [`octep_ipsec.c`](../contrib/octep/octep_ipsec.c) |
| `hw.octep.rpc_platform_test` | `0` | into `octep_rpc_platform_test` |  | [`octep_rpc.c`](../contrib/octep/octep_rpc.c) |
| `dev.octep.0.dp.link_extra` | | the sysctl of the same name ([above](#sysctls)) |  | [`octep_dp.c`](../contrib/octep/octep_dp.c) |
| `dev.octep.0.rpc.hi_post` | | the sysctl of the same name ([above](#sysctls)) |  | [`octep_rpc.c`](../contrib/octep/octep_rpc.c) |
| `hw.npuep.boot_wait` | `360` | into `npuep_boot_wait` |  | [`npuep.c`](../contrib/npuep/npuep.c) |
| `hw.npuep.pcie_relaxed` | `0` | into `npuep_pcie_relaxed` |  | [`npuep.c`](../contrib/npuep/npuep.c) |
| `hw.npuep.flow_max` |  | `npuflow_tables_alloc()` | XGS: Settings | [`npuflow.c`](../contrib/npuep/npuflow.c) |
| `hw.npuep.ipsec_flows` |  | `npuflow_attach()` | XGS: Settings | [`npuflow.c`](../contrib/npuep/npuflow.c) |
| `hw.npuep.giu.ready_wait` | `30` | into `npugiu_ready_wait` |  | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.giu.ready_test` | `0` | into `npugiu_ready_test` |  | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.giu.pkt_offset` | `0` | into `npugiu_pkt_offset` |  | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.giu.poll_ms` | `1` | into `npugiu_poll_ms` | XGS: Settings | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.giu.txq` | `4` | into `npugiu_txq` | XGS: Settings | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.giu.queues` | `0` | into `npugiu_queues` |  | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.giu.rx_budget` | `1024` | into `npugiu_rx_budget` | XGS: Settings | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.giu.rx_reread_us` | `10` | into `npugiu_reread_us` |  | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.giu.rx_marker` | `1` | into `npugiu_rx_marker` |  | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.giu.rx_msix` | `1` | into `npugiu_rx_msix` | XGS: Settings | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.ips_vf` | `0` | into `npugiu_ips_vf` |  | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.netmap` | `0` | into `npugiu_netmap` |  | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.netmap_slots` | `1024` | into `npugiu_nm_slots` |  | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `hw.npuep.ipsec_on` |  | `npuep_ipsec_add_sysctls()` | XGS: Settings | [`npuipsec.c`](../contrib/npuep/npuipsec.c) |
| `hw.npuep.mac_from_agent` |  | `npunwa_attach()` |  | [`npunwa.c`](../contrib/npuep/npunwa.c) |
| `hw.npuep.rpc_platform_test` | `0` | into `npurpc_platform_test` |  | [`npurpc.c`](../contrib/npuep/npurpc.c) |
| `hw.npuep.rpc_claim_test` | `0` | into `npurpc_claim_test` |  | [`npurpc.c`](../contrib/npuep/npurpc.c) |
| `hw.npuep.rpc_dbell_drop` | `0` | into `npurpc_dbell_drop` |  | [`npurpc.c`](../contrib/npuep/npurpc.c) |
| `dev.npuep.0.nwa.mac_heal` | | the sysctl of the same name ([above](#sysctls)) |  | [`npunwa.c`](../contrib/npuep/npunwa.c) |
| `dev.npuep.0.nwa.mac_heal_quiet` | | the sysctl of the same name ([above](#sysctls)) |  | [`npunwa.c`](../contrib/npuep/npunwa.c) |
| `hw.fchemmc.disable` | | the sysctl of the same name ([above](#sysctls)) |  | [`fchemmc.c`](../contrib/fchemmc/fchemmc.c) |
| `hw.fchemmc.enable_msi` | | the sysctl of the same name ([above](#sysctls)) |  | [`fchemmc.c`](../contrib/fchemmc/fchemmc.c) |

## Network interfaces

The interfaces the drivers make, by the name the kernel gives them; each name is followed by its
unit number. The plugin declares them to OPNsense in `xgs_devices()` of [xgs.inc](../src/etc/inc/plugins.inc.d/xgs.inc).

| name | driver | made in |
|:---|:---|:---|
| `oxipsN` | octep | [`octep_dp.c`](../contrib/octep/octep_dp.c) |
| `oxpN` | octep | [`octep_dp.c`](../contrib/octep/octep_dp.c) |
| `oxmgmtN` | octep | [`octep_mgmt.c`](../contrib/octep/octep_mgmt.c) |
| `npupN` | npuep | [`npugiu.c`](../contrib/npuep/npugiu.c) |
| `oxipsN` | npuep | [`npuips.c`](../contrib/npuep/npuips.c) |
| `mvmgmtN` | npuep | [`npumgmt.c`](../contrib/npuep/npumgmt.c) |

## Settings in config.xml

Every setting the plugin keeps, at the path config.xml keeps it under (the model's mount,
`//OPNsense/XGS`), with its field type and the default a new install gets. *What it is* is its label on
the settings page, whose help says more ([guide/the-pages.md](guide/the-pages.md) shows the page);
for a setting the settings page does not show, *(not on the settings page)*, it is the comment
before it in [XGS.xml](../src/opnsense/mvc/app/models/OPNsense/XGS/XGS.xml).

| setting | what it is | type | default | values |
|:---|:---|:---|:---|:---|
| `//OPNsense/XGS/general/offload` | Hardware offloading | BooleanField | `1` |  |
| `//OPNsense/XGS/general/flow_auto` | Accelerate connections automatically | BooleanField | `1` |  |
| `//OPNsense/XGS/general/count_to_pf` | Count hardware traffic in pf | BooleanField | `1` |  |
| `//OPNsense/XGS/general/count_ports` | Count hardware traffic on the interfaces | BooleanField | `1` |  |
| `//OPNsense/XGS/general/flow_exclude` | Never offloaded | TextField |  |  |
| `//OPNsense/XGS/general/flow_tag` | Never offloaded: a rule's tag | TextField |  |  |
| `//OPNsense/XGS/general/cp_hardware` | Captive Portal clients in hardware | BooleanField | `1` |  |
| `//OPNsense/XGS/general/cut_lists` | Cut open connections when listed | ModelRelationField |  |  |
| `//OPNsense/XGS/general/cut_ja4` | Cut connections by TLS fingerprint | TextField |  |  |
| `//OPNsense/XGS/general/cut_ips_drops` | Cut what the IPS drops | BooleanField | `0` |  |
| `//OPNsense/XGS/general/cut_in_hardware` | Cut in hardware | BooleanField | `1` |  |
| `//OPNsense/XGS/general/flood_cut` | Cut floods by the firewall's own limits | BooleanField | `1` |  |
| `//OPNsense/XGS/general/inspect_then_hardware` | Inspect, then hardware | BooleanField | `1` |  |
| `//OPNsense/XGS/general/inspect_pass_invalid` | Let rejected TCP segments through | BooleanField | `0` |  |
| `//OPNsense/XGS/general/failclose` | Drop when the inspection stops | BooleanField | `1` |  |
| `//OPNsense/XGS/general/ids_threads` | Inspection threads per port | IntegerField |  |  |
| `//OPNsense/XGS/general/capture_copies` | Copies for packet capture | BooleanField | `0` |  |
| `//OPNsense/XGS/general/ha_follow` | Hardware follows the CARP master | BooleanField | `0` |  |
| `//OPNsense/XGS/general/anomaly_watch` | Watch for unusual traffic | BooleanField | `1` |  |
| `//OPNsense/XGS/general/ra_guard` | Router advertisements only from allowed senders, on | InterfaceField |  |  |
| `//OPNsense/XGS/general/ra_allowed` | Allowed router advertisement senders | TextField |  |  |
| `//OPNsense/XGS/general/service_aliases` | Ready-made service aliases | BooleanField | `0` |  |
| `//OPNsense/XGS/general/ipsec_offload` | IPsec in the coprocessor's engine | BooleanField | `1` |  |
| `//OPNsense/XGS/general/ipsec_flows` | Outbound tunnel flows forwarded by the coprocessor | BooleanField | `1` |  |
| `//OPNsense/XGS/general/ipsec_soft_crypto` | Keep IPsec's software sessions off ccp | BooleanField | `1` |  |
| `//OPNsense/XGS/general/ipsec_rand_time` | Random margin off rekey times (s) | IntegerField |  |  |
| `//OPNsense/XGS/general/ipsec_ipcomp` | Compress what these tunnels carry (IPComp) | ModelRelationField |  |  |
| `//OPNsense/XGS/general/rx_poll_ms` | Receive poll interval (ms) | IntegerField | `1` |  |
| `//OPNsense/XGS/general/rx_budget` | Receive budget (frames per poll) | IntegerField | `1024` |  |
| `//OPNsense/XGS/general/rx_doorbells` | Receive on the coprocessor's doorbells | BooleanField | `1` |  |
| `//OPNsense/XGS/general/flow_max` | Flow table size (connections) | IntegerField | `0` |  |
| `//OPNsense/XGS/general/tx_queues` | Transmit queues | IntegerField | `0` |  |
| `//OPNsense/XGS/general/switch_jumbo` | Jumbo frames on the switch ports | BooleanField | `1` |  |
| `//OPNsense/XGS/general/watchdog` | Hardware watchdog | BooleanField | `1` |  |
| `//OPNsense/XGS/general/fastpath_restart` | When the fast path stops | OptionField | `1` | `1`, `0`, `2`, `5`, `10` |
| `//OPNsense/XGS/general/poe_off` | Power over Ethernet: the front ports whose power the owner switched off, by their labels ("11,12" on the XGS 136), set from the Ports page (Api/PoeController.php) and at every boot by scripts/xgs/poe.py. *(not on the settings page)* | TextField |  |  |
| `//OPNsense/XGS/general/poe_af` | Power over Ethernet: the front ports held to 15.4 W (IEEE 802.3af, "AF") instead of 30 W (802.3at, "AT"), by their labels, set from the Ports page and at every boot by scripts/xgs/poe.py: the controller starts every port at AT. The vendor's guide holds one port to 15.4 W when a high-performance expansion module is fitted. *(not on the settings page)* | TextField |  |  |
| `//OPNsense/XGS/general/pppoe_reconnect` | PPPoE: reconnect every day at | TextField |  |  |
| `//OPNsense/XGS/general/gw_jitter_alert` | Gateway jitter alert (ms) | IntegerField | `0` |  |
| `//OPNsense/XGS/general/gw_tcp_probe` | TCP probe | TextField |  |  |
| `//OPNsense/XGS/general/ecc_alert` | Memory error alert | IntegerField | `10` |  |
| `//OPNsense/XGS/general/npumgmt` | NPUMGMT, the management link's interface (#1072, since 2026-11-21): what scripts/npuctl/mgmt-link.sh last saw of it - "assigned &lt;key&gt;" once it assigned the link or found it assigned, "removed &lt;when&gt;" once an assignment it had seen was gone, and then no boot, install or recovery assigns it again. *(not on the settings page)* | TextField |  |  |
| `//OPNsense/XGS/reporting/mode` | Problem reports | OptionField | `manual` | `automatic`, `manual`, `off` |
| `//OPNsense/XGS/reporting/email` | Contact address | EmailField |  |  |
| `//OPNsense/XGS/reporting/count` | Count this appliance | BooleanField | `0` |  |

## Command-line tools

Every script of the repository a person or another program runs: those under `install/` and
`contrib/` from a copy of the repository, and those under `src/opnsense/scripts/`, installed
under `/usr/local/opnsense/scripts/`. *Usage* is what the script's own header says, line for line;
a script whose header gives none is run with no arguments by what *runs it*. *Environment* lists
the variables it reads, where it reads any.

### From a copy of the repository

| tool | what it is | usage | environment | runs it |
|:---|:---|:---|:---|:---|
| [`install/fchemmc-guard.sh`](../install/fchemmc-guard.sh) | Keeps the next boot on a kernel that can reach its system disk, where that disk is the XGS 87's eMMC. |  | `BOOT`, `NEXTBOOT`, `ARMED`, `SYSTEMDISK` |  |
| [`install/image-fchemmc.sh`](../install/image-fchemmc.sh) | fchemmc, the driver of the XGS 87's eMMC controller (contrib/fchemmc), in a ready-made image. | `sh install/image-fchemmc.sh put <image root> [<sys>]` - at an image build, with the image mounted<br>`sh install/image-fchemmc.sh settle [unknown-board]` - at an install, from install.sh, first of all | `MAKE`, `PCICONF`, `UNAME`, `TMPDIR`, `TAR`, `SYSTEMDISK` |  |
| [`install/install.sh`](../install/install.sh) | Install from a copy of this repository, without pkg(8). |  | `PREFIX`, `DESTDIR`, `CC`, `CPPFLAGS`, `CFLAGS`, `LDFLAGS`, `SRCROOT` |  |
| [`install/kernel-follow.sh`](../install/kernel-follow.sh) | Make the module follow the kernel, automatically, in the one window where that is possible. | `sh install/kernel-follow.sh` - follow the kernel the next boot will use<br>`DRY=1 sh install/kernel-follow.sh` - say what it would do and change nothing<br>`FORCE=1 sh install/kernel-follow.sh` - build even when the stamp matches, or when no module is installed yet - install.sh uses this<br>`PINONLY=1 sh install/kernel-follow.sh` - only send the next boot to kernel.old, where the module is not built for /boot/kernel and is for kernel.old; no lock, no fetch, no build - the stop hook runs this first | `LOCK`, `PINONLY`, `EMMCCHECK`, `PREFIX`, `MODDIR`, `MODULE`, `KERNEL`, `SRCDIR`, `FETCH`, `BUILDROOT`, `DRY`, `FORCE`, `NOFETCH`, `KERNEL_OLD`, `NEXTBOOT`, `PINNED`, `ARMED`, `DRIVER_DB`, `DRIVER_BACK`, `DRIVER_SOURCES`, `SHA`, `WORKPREFIX`, `PENDINGDIR`, `PENDING_KERNEL`, `SYSTEMDISK`, `FCHEMMC_SRCTREE`, `FCHEMMC_MODULE`, `FCHEMMC_BUILDROOT`, `FCHEMMC_BUILDLOG`, `FCHEMMC_SAID`, `FCHEMMC_LOADER`, `FCHEMMC_TRIED`, `PCICONF`, `KERNDIR_GOOD`, `FCHEMMC_GOODCONF`, `GOOD_FAILED`, `GUARD_SRC`, `GUARD_DIR`, `HOOKROOT`, `EMMCROOT`, `UNAME`, `SETTLE`, `SRCPOOL`, `SRCROOT`, `SYSCTL`, `RESULT`, `PREBUILT_FETCH`, `PREBUILT_DIR`, `PYTHON`, `NOPREBUILT`, `FCHEMMC_RETRY`, `SAID`, `SOURCES_FOLLOW` | cron.d/octep, boot hook early/07-npuep, boot hook stop/20-octep, boot hook upgrade/20-octep |
| [`install/manifest.sh`](../install/manifest.sh) | What install.sh writes, file by file, and what the installation before it wrote that this tree does not ship (#1245). |  | `SRC`, `PREFIX`, `DESTDIR`, `ASIDE_ROOT`, `ASIDE_KEEP`, `PYTHON`, `TMPDIR` |  |
| [`install/uninstall.sh`](../install/uninstall.sh) | Remove everything install.sh installs, on either appliance. |  | `PREFIX`, `DESTDIR` |  |
| [`install/verify.sh`](../install/verify.sh) | Check, on the appliance, that the whole chain still works. | `sh /usr/local/opnsense/scripts/npuctl/verify.sh`<br>`sh install/verify.sh` - (from a checkout) |  |  |
| [`contrib/npuep/build.sh`](../contrib/npuep/build.sh) | Build the module on the appliance. |  |  |  |
| [`contrib/npuep/fetch-sources.sh`](../contrib/npuep/fetch-sources.sh) | Fetch the kernel sources that match THIS running kernel, and print the SYSDIR to build against. | `sh contrib/npuep/fetch-sources.sh`<br>`sh fetch-sources.sh "FreeBSD 15.1-RELEASE-p1 stable/26.7-n283674-12334a596709 SMP"` | `DST`, `SRCPOOL` |  |
| [`contrib/npuep/pingtest.sh`](../contrib/npuep/pingtest.sh) | Can a packet cross? The coprocessor gives its end of the link fe80::0002. |  |  |  |
| [`contrib/npuep/portmap.sh`](../contrib/npuep/portmap.sh) | Map every front port to the connector it really is, by transmitting out of each one and seeing which one hears it. | `sh contrib/npuep/portmap.sh` |  |  |
| [`contrib/npuep/reload.sh`](../contrib/npuep/reload.sh) | Unload the module, reset the coprocessor, load it again, and report. | `sh /usr/local/share/os-xgs-npu/source/contrib/npuep/reload.sh` - the installed module | `WAIT`, `BOOT_TOKEN` |  |
| [`contrib/npuep/test-fast-make.sh`](../contrib/npuep/test-fast-make.sh) | A TEST for a lab XGS 136 with npuep loaded and flow.auto 1 - never a firewall in service: a new connection made between sweeps (flow.fast_make, issue #885). | `sh contrib/npuep/test-fast-make.sh [seconds] [1\|0] [close\|keepalive]` |  |  |
| [`contrib/npuep/test-unload-refusal.sh`](../contrib/npuep/test-unload-refusal.sh) | A TEST for a lab XGS 136 with npuep loaded and an IPsec tunnel up through a front port - never a firewall in service: once an association's transform points into the driver, nothing may unload it. | `sh contrib/npuep/test-unload-refusal.sh` | `BOOT_TOKEN` |  |
| [`contrib/octep/build.sh`](../contrib/octep/build.sh) | Build octep in a checkout, on the appliance. |  | `KVER` |  |
| [`contrib/octep/test-detach-refusal.sh`](../contrib/octep/test-detach-refusal.sh) | A TEST for a lab appliance with octep loaded - never a firewall in service: what frees anything a receive servicer uses must refuse while one cannot leave its ring. | `sh contrib/octep/test-detach-refusal.sh [ring]` - the ring to hold, 1 by default |  |  |
| [`contrib/octep/test-stop-writes.sh`](../contrib/octep/test-stop-writes.sh) | A TEST for a lab appliance with octep loaded - never a firewall in service: it stops the datapath, and the front ports stay gone until the appliance restarts. | `sh contrib/octep/test-stop-writes.sh` |  |  |
| [`contrib/mvsw/mvsw.c`](../contrib/mvsw/mvsw.c) | mvsw - talk to the Marvell switch behind an XGS appliance's panel ports, from the coprocessor. |  |  |  |

### Installed on the appliance

| tool | what it is | usage | environment | runs it |
|:---|:---|:---|:---|:---|
| [`scripts/npuctl/bridge-pathcost.sh`](../src/opnsense/scripts/npuctl/bridge-pathcost.sh) | Give a bridged front port the RSTP path cost its link speed deserves. | `bridge-pathcost.sh` - every bridge, every npup member<br>`bridge-pathcost.sh npup1` - only the bridge npup1 belongs to | `COSTS` | cron.d/npuctl |
| [`scripts/npuctl/mcp2210.py`](../src/opnsense/scripts/npuctl/mcp2210.py) | Talk to the XGS 136's MCP2210 USB-to-SPI bridge from FreeBSD, the way Sophos does. | `./mcp2210.py find` - print the bridge's hidraw node, found by its USB ids<br>`./mcp2210.py status` - read and decode; changes nothing<br>`./mcp2210.py can-pulse` - whether pulse would be done here: 0; 2 on a board it refuses, 1 without a bridge.<br>`./mcp2210.py raw 20` - send one command byte, print the 64-byte reply<br>`./mcp2210.py set-gpio 0xffff 0x0029` - value, mask - THIS DRIVES THE NPU RESET LINE | `MCP2210_DEV`, `MCP_TIMEOUT`, `XGS_PLANAR_SERIAL`, `XGS_NPUCTL_RND` | boot hook early/06-npuctl |
| [`scripts/npuctl/mgmt-link.php`](../src/opnsense/scripts/npuctl/mgmt-link.php) | The OPNsense side of the management link to the coprocessor (issue 374): this host's end of it as an interface of this firewall, named NPUMGMT, with its fixed link-local address - mvmgmt0 on the XGS 136, oxmgmt0 on the XGS 3300 (scripts/npuctl/mgmt-link.sh says which). | `mgmt-link.php assign <address> <prefixlen> [link]` - prints the interface key, e.g. opt15<br>`mgmt-link.php show [link]` - prints the key and address, or "none"<br>`mgmt-link.php state` - prints what mgmt-link.sh last saw of NPUMGMT, or "none" (#1072)<br>`mgmt-link.php mark <what>` - records it, in config.xml, when it changes |  |  |
| [`scripts/npuctl/mgmt-link.sh`](../src/opnsense/scripts/npuctl/mgmt-link.sh) | The management link to the coprocessor: a point-to-point Ethernet over PCIe with a fixed link-local pair, 169.254.254.1 at this host and 169.254.254.2 at the coprocessor, whose own end is mvmgmt0 on both families. | `mgmt-link.sh assign` - make the link an OPNsense interface, NPUMGMT, with its address, and reload what that touches - idempotent, the installer runs it<br>`mgmt-link.sh early` - the ARMADA (the XGS 136), from its early boot hook 31-xgs-mgmt-link: the same assignment, only where the link is there and nothing carries it, written before OPNsense configures its interfaces - which then gives the link its address and its rules itself, so nothing is reloaded<br>`mgmt-link.sh start` - the XGS 3300: start the link, waiting for the coprocessor to be ready<br>`mgmt-link.sh coprocessor` - give the coprocessor its address over the console, again until it answers over the link - at every boot, from the plugin's bootup hook, and after a recovery, because its root filesystem forgets; on the XGS 3300 the link is started and assigned here first<br>`mgmt-link.sh trust` - put this host's key on the coprocessor: its authorized_keys is on a read-only root, so the vendor's own remount script opens it for the one appended line and closes it again.<br>`mgmt-link.sh status` - the link, the addresses, the rule, the ssh - what works right now<br>`mgmt-link.sh ping ADDRESS [COUNT]` - a ping sent by the coprocessor, over the link - XGS: Coprocessor Ping<br>`mgmt-link.sh ssh [cmd]` - a shell, or one command, on the coprocessor over the link | `HOST_ADDR`, `NPU_ADDR`, `PREFIX_LEN`, `KEY`, `PHP`, `ASSIGN`, `NPU_RUN`, `START_WAIT`, `TELL_WAIT` | configd `xgs coprocessor ping`, boot hook early/31-xgs-mgmt-link, boot hook start/73-xgs-coprocessor |
| [`scripts/npuctl/npuhs.py`](../src/opnsense/scripts/npuctl/npuhs.py) | Read - and optionally complete - the Marvell NPU's host handshake, from FreeBSD userspace. | `./npuhs.py probe` - read and decode everything.<br>`./npuhs.py up` - set HOST_INIT, then hold HOST_ALIVE. SEE THE WARNING. |  |  |
| [`scripts/octep/boot-fallback.sh`](../src/opnsense/scripts/octep/boot-fallback.sh) | The fall-back to kernel.old, taken at boot. | `sh boot-fallback.sh` - what the bring-up calls<br>`DRY=1 sh boot-fallback.sh` - say what it would do; arms nothing, reboots nothing | `PREFIX`, `FOLLOW`, `MARK`, `HOLD`, `DRY`, `UNAME`, `SHUTDOWN`, `BOOTING` | boot hook early/07-npuep |
| [`scripts/octep/bringup.sh`](../src/opnsense/scripts/octep/bringup.sh) | Bring the OCTEON TX coprocessor's datapath up, from nothing to twelve front-port interfaces. |  | `FASTPATH_WAIT`, `RSIZE`, `COPROC_WARMUP`, `HS_ATTEMPTS`, `NWA_WAIT`, `LOGTAG`, `LOGFILE`, `KLDSTAT`, `KLDLOAD`, `RETAKE_LOOK`, `RETAKE_WAIT`, `RETAKE_ASKS`, `UNREADY_LIMIT`, `TMPDIR`, `BOOTING`, `CHECK`, `KEPT`, `XGS_RECOVER_LOCKED` | boot hook early/08-octep |
| [`scripts/octep/driver-kept.sh`](../src/opnsense/scripts/octep/driver-kept.sh) | driver-kept.sh - keep the driver that last worked, and go back to it when a new one does not | `sh driver-kept.sh start <module>` - before the module is loaded, from the boot hooks<br>`sh driver-kept.sh loaded <module>` - what this boot loaded, where its hooks wrote no start down<br>`sh driver-kept.sh refused <module>` - the kernel did not take it; exit 0: another is there now<br>`sh driver-kept.sh dark <module> [next]` - no front port has come up; exit 0: another is there now, for who asks to load, or with "next" for the next start to<br>`sh driver-kept.sh through` - the start got through: an orderly stop with a front port working, or ten minutes of front ports with nothing plugged in<br>`sh driver-kept.sh worked` - a front port has worked for ten minutes | `DB`, `RUN`, `TRIAL`, `BACK`, `WORDS`, `TRIES`, `OF`, `RESULT`, `SOURCES`, `UNAME`, `SHA`, `STAT`, `FSYNC`, `DMESG`, `CRASH` | boot hook early/07-npuep |
| [`scripts/octep/fetch-prebuilt.py`](../src/opnsense/scripts/octep/fetch-prebuilt.py) | The signed prebuilt modules for one kernel, from the project's module library. | `fetch-prebuilt.py <kernel version line> <directory> <module>=<its source tree> ...`<br>`fetch-prebuilt.py --digest <source tree>`<br>`fetch-prebuilt.py --has <kernel version line> <module>=<its source tree> ...` | `XGS_MODULE_LIBRARY`, `XGS_UPDATE_MIRROR`, `XGS_MODULE_LIBRARY_DIR`, `XGS_RELEASE_KEYS`, `OPENSSL`, `NONET` |  |
| [`scripts/octep/npu-platform.sh`](../src/opnsense/scripts/octep/npu-platform.sh) | Read the coprocessor's platform database - its own board file, with whatever expansion module is fitted already folded in - from the coprocessor, and keep it for ports.py. | `npu-platform.sh [output file]` - default /var/db/os-xgs-npu/npu-platform.txt | `NPU_PLATFORM_PAUSE` |  |
| [`scripts/octep/ports.py`](../src/opnsense/scripts/octep/ports.py) | The coprocessor's ports beyond the panel's - an expansion module's - and how to bind each. | `ports.py --count` - how many ports there are beyond the panel's, and nothing else - so the boot reads the console only when there is something to name<br>`ports.py [platform file]` - one line per extra port, for bringup.sh: &lt;tag&gt; &lt;lifport&gt; &lt;name&gt; &lt;mac&gt; &lt;place&gt; and /var/db/os-xgs-npu/ports.json with everything known about each |  |  |
| [`scripts/panel/panel.sh`](../src/opnsense/scripts/panel/panel.sh) | Write to the XGS front panel, which is an ordinary host UART and needs nothing from the coprocessor. | `panel.sh init` - the vendor's own startup sequence<br>`panel.sh clear`<br>`panel.sh line1 "text"` - and line2<br>`panel.sh say "top" "bottom"` - init, clear, both lines<br>`panel.sh raw 0x28` - one escaped instruction, for experimenting | `CONSOLE_DEV`, `SPEED`, `DELAY` |  |
| [`scripts/xgs/anomaly.py`](../src/opnsense/scripts/xgs/anomaly.py) | Watch for unusual traffic, and say so - never block. | `anomaly.py --for 50` - one window of 50 seconds (cron, every minute)<br>`anomaly.py --status` - the last window, the hosts followed, the last alerts<br>`anomaly.py --for 10 --warmup 3 --dir /tmp/x` - a test: shorter, with history of its own |  | cron.d/xgs-anomaly |
| [`scripts/xgs/apply.php`](../src/opnsense/scripts/xgs/apply.php) | Apply the coprocessor's settings page: each setting where it takes effect, and a JSON report. | `apply.php` - apply what config.xml holds, print {"applied", "reboot", "message", "steps"}<br>`apply.php inspector` - only what the driver's inspector is told of what Suricata reads, and print it in words: at every boot (xgs_inspector_values) |  | configd `xgs apply`, boot hook early/07-npuep, boot hook start/12-xgs-inspector |
| [`scripts/xgs/assign.php`](../src/opnsense/scripts/xgs/assign.php) | The front ports assigned by the names on the chassis - docs/octep/interface-assignment.md. | `assign.php --plan` - what would be done, port by port; writes nothing<br>`assign.php --check` - exit 0 when there is something to do, 2 when the front ports were set up already, 3 when there are no front ports yet, 1 on a board it does not know<br>`assign.php --apply` - back config.xml up, assign, and say what was written |  |  |
| [`scripts/xgs/board.sh`](../src/opnsense/scripts/xgs/board.sh) | Which Sophos XGS board this is, read positively from the board's own assembly record. |  | `XGS_PLANAR_SERIAL`, `XGS_SYSTEM_VERSION`, `XGS_SYSTEM_PRODUCT` | boot hook early/06-npuctl, boot hook start/70-xgs-statusled, pkg post-install |
| [`scripts/xgs/bootscreen.py`](../src/opnsense/scripts/xgs/bootscreen.py) | The boot screen and its boot records (docs/boot-screen.md): the boot's lines are kept off the console and each stage shows as one line with a bar and its PASS or FAIL; every line is kept in a record of the boot, which XGS: Boot Records shows. | `bootscreen.py begin RCPID` - from rc.xgs-bootscreen once /var is set up: this boot's record made, the screen started; prints the file rc writes into<br>`bootscreen.py render DIR PID` - the screen itself, on the console, until rc says the end<br>`bootscreen.py end` - from rc.xgs-bootscreen before the banner: the screen's summary, the record completed, the old records let go<br>`bootscreen.py ensure [ROOT]` - rc's lines, the loader's setting and the boot menu's entry put in place where they are missing (install.sh, and each boot)<br>`bootscreen.py remove [ROOT]` - all of them taken out again (uninstall.sh)<br>`bootscreen.py list` - the records, newest first<br>`bootscreen.py show ID [PART]` - one record: its stages, or one of its files (console, kernel, bootlog, dmesg, timed)<br>`bootscreen.py export ID KIND` - a record as text, json or html, cleaned as the problem reports are<br>`bootscreen.py keep ID on\|off` - a record kept until deleted, or let go with the others<br>`bootscreen.py delete ID` - a record deleted<br>`bootscreen.py settings [B64]` - the lasting choices read, or written from base64 JSON | `XGS_BOOT_RECORDS`, `XGS_BOOT_CONF` | configd `xgs boot list`, configd `xgs boot show`, configd `xgs boot export`, configd `xgs boot keep`, configd `xgs boot delete`, configd `xgs boot settings`, boot hook start/95-xgs-bootscreen |
| [`scripts/xgs/bundle.py`](../src/opnsense/scripts/xgs/bundle.py) | A support bundle: what somebody helping with this appliance needs, cleaned, in one file. | `bundle.py` - write the bundle and print {"file", "size", "items", "data"} - data is the .tar.gz in base64, which the Problem Reports page hands to the browser to save |  | configd `xgs bundle` |
| [`scripts/xgs/console-dev.sh`](../src/opnsense/scripts/xgs/console-dev.sh) | Which of the host's serial devices is the coprocessor's console: the UART at I/O port 0x3e8, found by that address among the kernel's devices - for everything here that talks to the console or reads it (npu-run.sh, npu-sysrq.sh, switch-jumbo.sh, console_log.py, npuctl/mgmt-link.sh). | `console-dev.sh` - the console's device, /dev/cuauN<br>`console-dev.sh -v` - the same, and on a second line how it was found<br>`console-dev.sh [-v] <address>` - the same for the UART at another of the four legacy COM ports' I/O addresses - 0x3f8, 0x2f8, 0x3e8 (the default), 0x2e8 - such as the front panel's at 0x2f8, which panel/panel.sh writes to | `KENV`, `DEVINFO`, `DMESG_BOOT`, `XGS_CONSOLE_DEVINFO` |  |
| [`scripts/xgs/console_log.py`](../src/opnsense/scripts/xgs/console_log.py) | Everything the coprocessor prints on its console, kept in a file on the host - so a coprocessor that resets or fails leaves its last words where they can be read (discovery 27, #454). | `console_log.py start` - start the logger, detached<br>`console_log.py stop` - stop it<br>`console_log.py status` - one line: logging, or why not<br>`console_log.py run` - the logger itself, what start runs under daemon(8)<br>`console_log.py keep <file> <who>` - what a caller read on the console while it held it, put in LOG with a line saying so |  | boot hook start/68-xgs-console-log, boot hook stop/06-xgs-console-log |
| [`scripts/xgs/coprocessor.py`](../src/opnsense/scripts/xgs/coprocessor.py) | The coprocessor itself - its software and its versions, the chips around it, its flash and its eMMC with what each partition holds - for the Coprocessor tab of XGS: Overview, and its software with the U-Boot match check (uboot_check) for the Coprocessor tab of XGS: Updates. | `coprocessor.py collect` - read the coprocessor now, keep it, print it<br>`coprocessor.py slots` - the same, and open each eMMC partition nothing has mounted - the root slot not running and the first partition - read-only for a moment, for what it holds<br>`coprocessor.py show` - print what was read last, without asking the coprocessor, and the read under way if there is one<br>`coprocessor.py start collect\|slots` - what the tab's buttons run, through configd: the read started in the background, and what was read last printed at once |  | configd `xgs coprocessor show`, configd `xgs coprocessor collect`, configd `xgs coprocessor slots`, boot hook start/73-xgs-coprocessor |
| [`scripts/xgs/count.py`](../src/opnsense/scripts/xgs/count.py) | Count this appliance among the ones running os-xgs-npu, on npuforge.org's home page. | `count.py` - send, once a day from cron.d/xgs-count and once at the end of install.sh, when the owner has turned it on (XGS: Problem Reports, or XGS: Overview's question); off until then, since 2026-10-23<br>`count.py --show` - print what would be sent, and send nothing | `XGS_COUNT_URL` | cron.d/xgs-count |
| [`scripts/xgs/countdown.py`](../src/opnsense/scripts/xgs/countdown.py) | Count down on the console and wait for a key - the one question 30-xgs-assign asks. | `countdown.py` - exit 0 when the time runs out, 3 when a key is pressed | `XGS_ASSIGN_SECONDS`, `XGS_ASSIGN_CONSOLE` |  |
| [`scripts/xgs/cp_overlay.py`](../src/opnsense/scripts/xgs/cp_overlay.py) | The Captive Portal's accounting, told what the coprocessor carried - an overlay on OPNsense's own file, put only on the versions of it it was written for. | `cp_overlay.py sync` - on while it is wanted, off when it is not (below); print JSON<br>`cp_overlay.py apply` - put the overlay on if the file is a version it knows; print JSON<br>`cp_overlay.py remove` - put the original back; print JSON<br>`cp_overlay.py status` - print JSON: whether it is on, and why not |  | boot hook start/67-xgs-cp-overlay, pkg trigger |
| [`scripts/xgs/cp_users.py`](../src/opnsense/scripts/xgs/cp_users.py) | The Captive Portal's logged-in clients as the coprocessor's live users, so its zones can run in hardware - XGS: Settings, "Captive Portal clients in hardware" (general.cp_hardware). | `cp_users.py` - one pass: decide the zones, write the table, read the counts; print JSON<br>`cp_users.py --for 58` - the same every 2 seconds for 58 seconds (cron, every minute)<br>`cp_users.py --status` - print the last run's record |  | cron.d/xgs-cp |
| [`scripts/xgs/defaults.php`](../src/opnsense/scripts/xgs/defaults.php) | The appliance's own settings in OPNsense's own pages - docs/octep/appliance-defaults.md. | `defaults.php` - set what this appliance needs and nothing is chosen for yet, once each<br>`defaults.php --check` - say what would be set, change nothing |  | boot hook start/74-xgs-defaults |
| [`scripts/xgs/emmc.py`](../src/opnsense/scripts/xgs/emmc.py) | The system disk where it is an eMMC, for XGS: Overview: the wear the card estimates for itself, and the settings that cut what is written to it. | `emmc.py` - as JSON: {"emmc": false} where no disk of the root filesystem is an eMMC; else the disk, its EXT_CSD decoded by ext_csd.py or why it was not read, and the settings | `MOUNTS`, `XGS_EMMC_CONFIG`, `SYSTEMDISK`, `XGS_EMMC_DEV` | configd `xgs emmc` |
| [`scripts/xgs/ext_csd.py`](../src/opnsense/scripts/xgs/ext_csd.py) | The wear an eMMC estimates for itself, decoded from the 512 bytes of its EXT_CSD. | `ext_csd.py <hex>` - an EXT_CSD as 1024 hex characters, as Linux's debugfs prints it: decoded, as JSON<br>`ext_csd.py -` - the same, the hex read from standard input |  |  |
| [`scripts/xgs/failclose.py`](../src/opnsense/scripts/xgs/failclose.py) | Drop when the inspection stops - XGS: Settings, "Drop when the inspection stops" (general.failclose). | `failclose.py` - once: set the knob as config.xml says, print JSON<br>`failclose.py --for 58` - the same, again every two seconds (cron) |  | cron.d/xgs-failclose, boot hook early/07-npuep |
| [`scripts/xgs/fastpath-monit.sh`](../src/opnsense/scripts/xgs/fastpath-monit.sh) | THE FAST PATH'S HEARTBEAT FOR MONIT (decision row 9, 2026-11-13): a program for Services: Monit, a Service of type Custom whose Service Test is "status != 0". | `fastpath-monit.sh` |  |  |
| [`scripts/xgs/fastpath.py`](../src/opnsense/scripts/xgs/fastpath.py) | What is done when the coprocessor's fast path stops answering its heartbeat - the owner's choice. | `fastpath.py check` - once a minute (xgs_cron): take the coprocessor up again, or restart the appliance, as the setting says<br>`fastpath.py show` - the heartbeat and what this would do now, as JSON<br>`fastpath.py stopping` - an orderly stop of the appliance (stop/05-xgs-driver): with a front port working, the start of its driver got through<br>`fastpath.py keep` - before an installer writes another driver over the one that runs (install.sh) | `XGS_FASTPATH_CONFIG`, `XGS_FASTPATH_STATE`, `XGS_FASTPATH_RECOVER`, `XGS_FASTPATH_WAITS`, `XGS_FASTPATH_WHOLE`, `XGS_FASTPATH_IDS`, `XGS_FASTPATH_DARK`, `XGS_FASTPATH_WORKS`, `XGS_FASTPATH_UP`, `XGS_FASTPATH_KEPT` | boot hook stop/05-xgs-driver, the plugin's cron |
| [`scripts/xgs/feeder.py`](../src/opnsense/scripts/xgs/feeder.py) | The coprocessor's own watchdog feeder, looked after from the host (#768). | `feeder.py start` - start the watcher, detached<br>`feeder.py stop` - stop it<br>`feeder.py status` - one line: watching, and the last thing it put right<br>`feeder.py run` - the watcher itself, what start runs under daemon(8) |  | boot hook start/69-xgs-feeder, boot hook stop/22-xgs-feeder |
| [`scripts/xgs/flow_exclude.php`](../src/opnsense/scripts/xgs/flow_exclude.php) | What the owner keeps with the host: the addresses, networks and ports XGS: Settings lists under "Never offloaded", written to the running driver - dev.octep.0.dp.flow_exclude on the XGS 3300, dev.npuep.0.flow.exclude on the XGS 136 - in the canonical form both drivers parse. | `flow_exclude.php` - apply what config.xml holds; print {"applied", "entries", "refused", "oid", "message"} as JSON<br>`flow_exclude.php <list>` - the same for a list given here instead of config.xml |  | boot hook early/07-npuep, the plugin's cron |
| [`scripts/xgs/flows.py`](../src/opnsense/scripts/xgs/flows.py) | The connections the coprocessor forwards by itself, as the driver lists them - for the Flows page. | `flows.py` - print {"family", "auto", "counters", "flows": [...]} as JSON<br>`flows.py summary` - the same without the table: the figures alone, for the dashboard widget, which asks every fifteen seconds and must not make the driver print a table of up to two million connections each time<br>`flows.py release N [R]` - hand connection N (the table's first column) back to the host and keep it there until pf lets its state go; print {"released", "message"}. R is the revision the table printed beside N (its "rev"): given, the driver refuses N if it has gone to another connection since, and changes nothing |  | configd `xgs flows`, configd `xgs flowsummary`, configd `xgs flowrelease` |
| [`scripts/xgs/fpcounters.py`](../src/opnsense/scripts/xgs/fpcounters.py) | The coprocessor's fast-path counters, named, for the Datapath counters tab of XGS: Overview. | `fpcounters.py show` - every counter that is not zero, with its name, as JSON<br>`fpcounters.py clear` - zero them on the coprocessor first, then the same |  | configd `xgs fpcounters show`, configd `xgs fpcounters clear` |
| [`scripts/xgs/ftw-normal.sh`](../src/opnsense/scripts/xgs/ftw-normal.sh) | The XGS 3300's fail-to-wire relay pair, Port1 and Port2, put back to normal - out of bypass, the relay's watchdog off, its trigger latch cleared - when it is found otherwise. | `ftw-normal.sh` - once, now: says what it found and did<br>`ftw-normal.sh boot` - the start hook's (10-xgs-ftw): the knob below first, then tried every 15 s, twenty times at most, while the coprocessor comes up; quiet when there is nothing to do, but for one line on the latch every boot leaves (below) | `LIB`, `NPU_RUN`, `STATUS`, `BOARD_SH`, `LOGGER`, `KENV`, `STATE`, `TRIES`, `GAP` | boot hook start/10-xgs-ftw |
| [`scripts/xgs/ftw-status.sh`](../src/opnsense/scripts/xgs/ftw-status.sh) | The fail-to-wire relay pair of the OCTEON TX family, read and never written. | `ftw-status.sh` - one line a field: the pair, armed or not, normal or bypass, the relay's watchdog and its seconds, what last triggered the relay<br>`ftw-status.sh -k` - the same as key=value lines, for a page | `LIB`, `NPU_RUN`, `BOARD_SH`, `NPU_RUN_WAIT` | configd `xgs ftwstatus` |
| [`scripts/xgs/gw_probe.py`](../src/opnsense/scripts/xgs/gw_probe.py) | Gateway quality alerts (plan 01, package 3.8. | `gw_probe.py` - one look, from the plugin's cron job every minute; prints what it found |  | the plugin's cron |
| [`scripts/xgs/health.py`](../src/opnsense/scripts/xgs/health.py) | The coprocessor's own Linux - how long it has been up, its load, its memory, its memory's error counters - for the Overview. | `health.py collect` - ask the coprocessor now, keep the answer, print it<br>`health.py show` - print what was asked last, without asking<br>`health.py history` - print the samples kept for the Overview's graphs, oldest first |  | configd `xgs healthhistory`, the plugin's cron |
| [`scripts/xgs/hwdrop.py`](../src/opnsense/scripts/xgs/hwdrop.py) | Drop the connections a cut names on the coprocessor itself, by their verdict, before their pf states are killed - XGS: Settings "Cut in hardware" (discovery 3, 2026-10-23). |  |  |  |
| [`scripts/xgs/ids-ports.sh`](../src/opnsense/scripts/xgs/ids-ports.sh) | THE INTRUSION DETECTION BACK ON THE PORTS THAT ARE THERE NOW (#1153): run once the front ports have been made again - by recover.sh at the end of a recovery in place, by contrib/npuep/reload.sh, by scripts/octep/bringup.sh when it made the ports itself - it restarts OPNsense's Intrusion Detection when it runs in Netmap (IPS) mode on one of them, and does nothing otherwise. | `ids-ports.sh` - restart it, its ports made again<br>`ids-ports.sh stop` - end it, its ports about to go | `XGS_RECOVER_LOCKED` |  |
| [`scripts/xgs/ids_mtu.py`](../src/opnsense/scripts/xgs/ids_mtu.py) | Which front ports the Intrusion Detection inspects in IPS mode at an MTU their netmap adapter cannot carry. | `ids_mtu.py` - one line per such port, and nothing when there is none (for a shell and the log)<br>`ids_mtu.py --json` - {"on", "ports": [...], "over": [...]} (what status.py puts on the Overview) |  |  |
| [`scripts/xgs/ids_queue.py`](../src/opnsense/scripts/xgs/ids_queue.py) | netmap's queue in front of the Intrusion Detection in IPS mode, made as long as there is room for each time Suricata starts. | `ids_queue.py` - set it, with one line in the log where it changed<br>`ids_queue.py --plan` - what it would set and why, printed; nothing is written<br>`ids_queue.py --own` - FreeBSD's own values back, for a Suricata that starts without this (uninstall.sh) |  |  |
| [`scripts/xgs/ipsec.py`](../src/opnsense/scripts/xgs/ipsec.py) | Report IPsec in the coprocessor's engine as JSON, for the IPsec page and the Overview: whether the driver was started with it (the loader tunable), what it does now, the associations it holds and every counter of its IPsec subtree - dev.octep.0.ipsec on the XGS 3300, dev.npuep.0.ipsec on the 136 - and, on the 136, where IPsec's software sessions go. |  |  | configd `xgs ipsec` |
| [`scripts/xgs/ja4_cut.py`](../src/opnsense/scripts/xgs/ja4_cut.py) | Cut the TLS connections whose client presents a listed JA4 fingerprint. | `ja4_cut.py` - read what the log gained since the last run, cut, print a JSON summary (XGS: Settings's apply)<br>`ja4_cut.py --for 58` - the same every 2 seconds for 58 seconds (cron, every minute), so a connection is cut within seconds of its ClientHello<br>`ja4_cut.py --status` - print the last run's record<br>`ja4_cut.py --seen` - the fingerprints in the log now, the most frequent first, each with the last connection that presented it - to find the one to list<br>`ja4_cut.py --rule-scopes` - Suricata's engine analysis run again if the rules it loads have changed, while its drops are cut (cron, every minute), once they and Suricata have been left alone for ten minutes and memory is free for it; --force runs it anyway, and puts it off only for memory |  | cron.d/xgs-ja4 |
| [`scripts/xgs/lists_cut.py`](../src/opnsense/scripts/xgs/lists_cut.py) | Cut the connections already open to or from an address a block list has just gained. | `lists_cut.py` - run once for what config.xml names, print a JSON summary (cron, every minute; and XGS: Settings's apply)<br>`lists_cut.py --status` - print the last run's record |  | cron.d/xgs-lists |
| [`scripts/xgs/models.py`](../src/opnsense/scripts/xgs/models.py) | Which appliance this is, and the ports on the front of it: every model of the two coprocessor families this project drives, by the assembly number the board carries - and every other model of the range, by the host's system version, named and told that nothing is driven on it. | `models.py` - this appliance: assembly, family, model, how many front ports<br>`models.py --ports` - its front ports, one a line: unit, tag, interface, label, media<br>`models.py --json` - the same as JSON, and the whole table with --all; --known, every model | `XGS_PLANAR_SERIAL`, `XGS_SYSTEM_VERSION`, `XGS_SYSTEM_PRODUCT` |  |
| [`scripts/xgs/npu-clock.sh`](../src/opnsense/scripts/xgs/npu-clock.sh) | The coprocessor's clock, set from this host's (2026-10-27). |  |  | boot hook start/71-xgs-npu-clock, the plugin's cron |
| [`scripts/xgs/npu-log.sh`](../src/opnsense/scripts/xgs/npu-log.sh) | The coprocessor's own log sent to this host (2026-10-28). | `npu-log.sh [-v]` - tell the forwarder, when it does not know<br>`npu-log.sh stop [-v]` - stop the forwarder until the coprocessor's next start, its address file gone - for the uninstaller: once the redirect is gone, every line it sent would be refused, and logged, by the firewall's default rule. |  | boot hook start/72-xgs-npu-log, the plugin's cron |
| [`scripts/xgs/npu-run.sh`](../src/opnsense/scripts/xgs/npu-run.sh) | Run one command on the coprocessor's own Linux and print its output - for the other plugins (os-linkhealth's port identify) and for the scripts here that need it. | `npu-run.sh <seconds> <command>` | `NPU_RUN_WAIT`, `NPU_RUN_RECOVER`, `NPU_RUN_NO_LINK`, `NPU_RUN_SAY_LINK`, `NPU_RUN_URGENT`, `NPU_RUN_TWICE` |  |
| [`scripts/xgs/npu-sysrq.sh`](../src/opnsense/scripts/xgs/npu-sysrq.sh) | The coprocessor's kernel asked for its own state over its console - Magic SysRq: a serial BREAK, then one key - and what it printed kept in the console's log (console_log.py keep). | `npu-sysrq.sh <keys> [seconds]` - each key in turn, the console read &lt;seconds&gt; after each (default 5): l all CPUs' backtraces, w blocked tasks, p registers, m memory, q timers, t every task (long) |  |  |
| [`scripts/xgs/offload.sh`](../src/opnsense/scripts/xgs/offload.sh) | Write the acceleration gate to the coprocessor, as the settings page left it, and report what the coprocessor said. | `offload.sh` - read the setting from config.xml, apply it, print JSON<br>`offload.sh on\|off` - apply that, print JSON - for testing, and for bringup.sh, which has already read the setting and should not pay for php twice | `CONFIG_READER`, `STATE`, `BOOT_TOKEN`, `RPC_LOCK` | configd `xgs offload`, boot hook early/07-npuep, boot hook start/07-npuep-gate |
| [`scripts/xgs/plugins.py`](../src/opnsense/scripts/xgs/plugins.py) | The project's appliance plugins and their releases - for the Plugins tab of XGS: Updates. | `plugins.py list` - what is installed of each, what was last found and done, and the progress of the updates running now<br>`plugins.py check` - ask GitHub for each installed plugin's latest release, keep it, print the list<br>`plugins.py check-start` - what the Plugins tab's Check runs: the check started in the background, and the list printed at once, "checking" saying it is under way<br>`plugins.py update <name>` - install that plugin's latest release, detached<br>`plugins.py update-all` - install every plugin's latest release that the last check offered, one after the other, detached<br>`plugins.py install <name>` - install a plugin of the family that is not here, from its latest release, detached<br>`plugins.py run <name> ...` - what the two above start: the updates themselves, one at a time<br>`plugins.py sync` - what the project's own update does after installing itself: every installed plugin to its latest release, and every one this appliance never had and that suits it installed - in the foreground, one at a time | `XGS_UPDATE_MIRROR` | configd `xgs plugins list`, configd `xgs plugins check`, configd `xgs plugins update`, configd `xgs plugins install`, configd `xgs plugins update-all` |
| [`scripts/xgs/poe.py`](../src/opnsense/scripts/xgs/poe.py) | Power over Ethernet on the front ports that carry it - for the Ports page. | `poe.py show` - read the PoE controller now and print it<br>`poe.py apply [--tries N]` - switch each PoE port off or on, and set its limit, as XGS: Ports has it; print what reads back<br>`poe.py cycle <label>` - switch one port's power off and, three seconds later, on again |  | configd `xgs poe show`, configd `xgs poe apply`, configd `xgs poe cycle`, boot hook start/66-xgs-poe |
| [`scripts/xgs/portcheck.py`](../src/opnsense/scripts/xgs/portcheck.py) | The driver's front ports held against what the coprocessor itself reports - on the appliance, for a model this project has not been run on. | `portcheck.py` - the check, one line a port, and a verdict<br>`portcheck.py --json` - the same as JSON, for the problem reporter |  |  |
| [`scripts/xgs/portmap.py`](../src/opnsense/scripts/xgs/portmap.py) | Report the coprocessor's ports as JSON, for the Ports page: every front port the driver made, its name on the metal, what OPNsense assigned it as, its link, its MTU and the bridge it belongs to; the expansion module's ports, from the bring-up's ports.json; and what the switch chip's ports were last set to, from switch-jumbo.sh's state file. |  |  | configd `xgs ports` |
| [`scripts/xgs/portstats.py`](../src/opnsense/scripts/xgs/portstats.py) | The ports' own counters - errors and drops - for XGS: Ports: the switch's for the panel ports behind it, and on the XGS 3300 the coprocessor's own MACs for the ports that are not. | `portstats.py collect` - ask the coprocessor now, keep the answer with the one before, print it<br>`portstats.py show` - print what was asked last, without asking |  | configd `xgs portstats show`, configd `xgs portstats collect`, the plugin's cron |
| [`scripts/xgs/pppoe_reconnect.php`](../src/opnsense/scripts/xgs/pppoe_reconnect.php) | A scheduled PPPoE reconnect (plan 01, package 3.7. | `pppoe_reconnect.php` - reconnect each; print {"interfaces", "message"} |  | the plugin's cron |
| [`scripts/xgs/reassign.sh`](../src/opnsense/scripts/xgs/reassign.sh) | Let the next boot assign the front ports again, from the settings page: remove the first-boot assignment's mark (rc.syshook.d/early/30-xgs-assign). |  |  | configd `xgs reassign` |
| [`scripts/xgs/recover.sh`](../src/opnsense/scripts/xgs/recover.sh) | THE COPROCESSOR TAKEN UP AGAIN IN PLACE (#768), with the host running: what fastpath.py does first when the driver has taken its coprocessor as gone, or the fast path has stopped answering its heartbeat. | `recover.sh` - the fast path has stopped, or the driver has taken the coprocessor as gone<br>`recover.sh ports` - no front port works, though nothing says that the fast path has stopped (#1503) | `TMPDIR` |  |
| [`scripts/xgs/reporter.py`](../src/opnsense/scripts/xgs/reporter.py) | Problem reports: what went wrong on this appliance, found in its own logs and state, cleaned of anything that identifies the machine or its networks, and filed as a GitHub issue in the repository of the part it belongs to - through a relay, so that nobody needs a GitHub account to report one. | `reporter.py collect` - find new problems and queue them; send them if sending is automatic<br>`reporter.py boot` - at boot: whether the last boot ended cleanly, then collect<br>`reporter.py list` - the queue as JSON, for the page<br>`reporter.py show <id>` - exactly what is sent for one report, as JSON<br>`reporter.py send <id>` - send one report now, whatever the mode (the page's Send)<br>`reporter.py dismiss <id>` - forget one report; it is not sent, and comes back only if it recurs - a condition once it has cleared and come back, or changed<br>`reporter.py manual <b64>` - a report written by the owner: base64 of JSON {title, description, part}<br>`reporter.py acknowledge` - the owner has seen how reporting works; the notice goes away<br>`reporter.py system` - the appliance block every report carries, as JSON | `XGS_REPORT_STATE`, `XGS_REPORT_CONFIG`, `XGS_REPORT_ROOT`, `XGS_REPORT_NO_SEND` | configd `xgs report collect`, configd `xgs report list`, configd `xgs report show`, configd `xgs report send`, configd `xgs report dismiss`, configd `xgs report manual`, configd `xgs report acknowledge`, boot hook start/65-xgs-report, the plugin's cron |
| [`scripts/xgs/reset_reason.py`](../src/opnsense/scripts/xgs/reset_reason.py) | Why the host last reset, as its own chipset recorded it. | `reset_reason.py boot` - at boot: read the record, log it, keep it, and clear it for the next boot<br>`reset_reason.py follow` - what was kept at this boot moved to kern.boottime as it reads now, after a clock step; nothing is read (65-xgs-report, before the reporter)<br>`reset_reason.py show` - what was kept at this boot, as JSON | `XGS_RESET_MEM`, `XGS_RESET_OFFSET`, `XGS_RESET_DMESG`, `XGS_RESET_STATE` | boot hook start/06-xgs-reset-reason, boot hook start/65-xgs-report |
| [`scripts/xgs/service_aliases.php`](../src/opnsense/scripts/xgs/service_aliases.php) | Ready-made service aliases (plan 01, package 3.6. | `service_aliases.php` - add those missing, by name; print {"added", "kept", "refused", "message"} |  |  |
| [`scripts/xgs/status.py`](../src/opnsense/scripts/xgs/status.py) | Report the coprocessor's state as JSON, for the status page and for anyone at a shell. |  |  | configd `xgs status` |
| [`scripts/xgs/stop_record.py`](../src/opnsense/scripts/xgs/stop_record.py) | What the kernel writes down of a host that stops, before the hardware watchdog restarts it. | `stop_record.py arm <seconds>` - once watchdogd runs with -t &lt;seconds&gt;: the record armed, and one line saying so - or why it is not, or nothing where it was already<br>`stop_record.py disarm` - taken away again: the setting switched off, or the plugin removed<br>`stop_record.py status` - one line: what is recorded of a stop, or why nothing is<br>`stop_record.py show` - the same as JSON, for the problem reporter |  |  |
| [`scripts/xgs/subnets.py`](../src/opnsense/scripts/xgs/subnets.py) | Interfaces whose IPv4 subnets overlap - for the Ports page, verify.sh and the support bundle (issue 911). | `subnets.py` - JSON: {"overlaps": [...]}, each a group of addresses whose subnets overlap, with the route the system keeps for each subnet<br>`subnets.py --text` - the same as lines for verify.sh; nothing when there is no overlap<br>`subnets.py --mgmt` - the host's own ports (MGMT) mixed with the coprocessor's - in their bridge or in a subnet they use - as lines for verify.sh; nothing when MGMT is apart.<br>`subnets.py --host` - the host's own ports mixed with the coprocessor's alone, as lines for verify.sh: --mgmt without the management link.<br>`subnets.py --link` - the management link in a bridge alone, as lines for verify.sh: on an ARMADA model where --host says nothing, there is no port of the host's own to keep apart |  |  |
| [`scripts/xgs/switch-jumbo.sh`](../src/opnsense/scripts/xgs/switch-jumbo.sh) | Let the coprocessor's switch chip carry jumbo frames on every port, at every boot - and again after the coprocessor has been taken up again in place (recover.sh), whose own boot sets the ports back. | `switch-jumbo.sh` - each of the ten switch ports to 10,240 bytes; says what it found<br>`switch-jumbo.sh --check` - read only<br>`switch-jumbo.sh --tool` - only the switch tool (HOW, below): put on the coprocessor where it is missing or not this host's, for switch.sh and switch_qos.py. | `MVSW` | boot hook start/09-xgs-switch-jumbo |
| [`scripts/xgs/switch.sh`](../src/opnsense/scripts/xgs/switch.sh) | The coprocessor's switch chip (88E6193X, Linux mv88e6xxx family 6393), set by hand from the host on both families: port mirroring and an egress rate limit. | `switch.sh show [<port>]` - read only: each front port's mirror, egress limit, ingress limit and TCAM mode; the VLAN table; what this tool keeps<br>`switch.sh mirror on <source> <destination> [in\|out\|both]`<br>`switch.sh mirror off`<br>`switch.sh limit set <port> <Mbit/s>` - egress, in steps of 480/N Mbit/s<br>`switch.sh limit off <port>`<br>`switch.sh vlan show` - read only: the VLAN table and the ports' TCAM mode<br>`switch.sh reapply` - what the state keeps, set again | `XGS_LIB`, `XGS_PYTHON`, `XGS_SWITCH_MVSW`, `XGS_SWITCH_STATE`, `XGS_SWITCH_LOCKF`, `XGS_SWITCH_TMP` |  |
| [`scripts/xgs/switch_qos.py`](../src/opnsense/scripts/xgs/switch_qos.py) | The switch chip's queues (88E6193X, Marvell's UMSD "Amethyst" family), for the plugins that give traffic a priority or a share of a port - os-trafficpriority first. | `switch_qos.py show [--json]` - read only: port 0's TCAM mode and its pause, entries 3 and 255 and their hits, the vendor's entries around them, each front port's scheduling and egress limit, the chip's weights, what the state keeps<br>`switch_qos.py apply` - the settings file into the chip; what is there read first and kept<br>`switch_qos.py reapply [--boot]` - the same after a coprocessor boot (the start hook, recover.sh); with no settings file, what the state still holds put back<br>`switch_qos.py clear` - the settings file removed first, then everything this tool set put back as found<br>`switch_qos.py check [--json]` - read only: whether entries 3 and 255 - every register written -, port 0's TCAM mode and its pause still hold what this tool set (the caller's status page)<br>`switch_qos.py can` - no bus: whether this model takes writes, and its ports behind the switch with their devices, as JSON (for the caller's page)<br>`switch_qos.py words` - no bus: the register words the settings file makes, as JSON | `XGS_LIB`, `XGS_PYTHON`, `XGS_SWITCH_MVSW`, `XGS_SWITCH_TOOL`, `XGS_SWITCH_QOS_CONF`, `XGS_SWITCH_QOS_STATE`, `XGS_SWITCH_STATE`, `XGS_SWITCH_LOCK`, `XGS_SWITCH_WAIT`, `XGS_SWITCH_LOGGER`, `XGS_SWITCH_QOS_BOOT_WAIT`, `XGS_SWITCH_QOS_BOOT_TRIES`, `XGS_SWITCH_QOS_BOOT_PAUSE` | boot hook start/11-xgs-switch-qos |
| [`scripts/xgs/system-disk.sh`](../src/opnsense/scripts/xgs/system-disk.sh) | Which disks the running system's root filesystem lies on. | `sh system-disk.sh` - the disks, one a line: mmcsd0, da0, nda0 ...<br>`sh system-disk.sh -e` - exit 0 where one of them is an eMMC (mmcsd), 1 where none is, and 2 where the root filesystem cannot be followed down to a disk | `MOUNTS`, `CONFTXT`, `ZPOOLS` | boot hook upgrade/20-octep |
| [`scripts/xgs/temperatures.sh`](../src/opnsense/scripts/xgs/temperatures.sh) | Feed the coprocessor's temperatures to the driver, so they reach OPNsense's own temperature widget - docs/octep/appliance-defaults.md. |  |  | the plugin's cron |
| [`scripts/xgs/transceivers.py`](../src/opnsense/scripts/xgs/transceivers.py) | The modules in the front cages, and what their diagnostics read - for the Transceivers page. | `transceivers.py collect` - read every cage on the coprocessor now, keep it, print it<br>`transceivers.py show` - print what was read last, without asking the coprocessor<br>`transceivers.py apply` - tell the driver what was read last, without asking the coprocessor<br>`transceivers.py collect-due` - read the cages if a read is due, else nothing |  | configd `xgs transceivers show`, configd `xgs transceivers collect`, boot hook start/64-xgs-transceivers, the plugin's cron |
| [`scripts/xgs/tunables-kenv.sh`](../src/opnsense/scripts/xgs/tunables-kenv.sh) | Put the driver's loader tunables from the configuration into the kernel environment, just before the driver is loaded - so that a configuration restored since the last boot reaches the driver on this boot, not the next (issue 669). | `tunables-kenv.sh hw.npuep.\|hw.octep.` - prints each name=value it set, one a line, and "name removed" for each it took away | `KENV`, `PHP`, `LOADER_CONF` | boot hook early/07-npuep |
| [`scripts/xgs/turns.py`](../src/opnsense/scripts/xgs/turns.py) | A turn on the switch's bus that a program of the coprocessor's left taken is given back (#1534). | `turns.py mend npuep\|octep` - the network agent answers nothing: what was left taken is given back<br>`turns.py look npuep\|octep` - the same where the host sees nothing wrong |  |  |
| [`scripts/xgs/update.py`](../src/opnsense/scripts/xgs/update.py) | Updates of this project from its GitHub repository, for XGS: Updates. | `update.py status` - what is installed, what the last check found, what the last update did, and whether the driver is built for the kernel the next boot takes<br>`update.py check` - the newest release, and what changed in every release since the one installed<br>`update.py apply` - download that commit and run its own installer (configd starts this detached; the page follows the log)<br>`update.py log` - the last update's log | `XGS_UPDATE_MIRROR`, `XGS_UPDATE_BRANCH` | configd `xgs update status`, configd `xgs update check`, configd `xgs update apply`, configd `xgs update channel`, configd `xgs update log` |
| [`scripts/xgs/waits.py`](../src/opnsense/scripts/xgs/waits.py) | What a recovery in place waits in, written to the log while it still waits (#984). | `waits.py watch <tag> <pid> <file>` - beside recover.sh, which starts it, for as long as process &lt;pid&gt;, its parent, runs: &lt;file&gt; holds the step that runs now, "&lt;seconds&gt; [&lt;seconds&gt; ...] &lt;what&gt;", and one still running after its seconds is written down<br>`waits.py now <tag> <pid> <file> <why>` - at once: fastpath.py's, before it ends a recovery |  |  |
| [`scripts/xgs/watchdog.sh`](../src/opnsense/scripts/xgs/watchdog.sh) | The host's hardware watchdog, armed when the setting says so. | `watchdog.sh start` - load the timer's driver and start watchdogd, if the setting is on<br>`watchdog.sh stop` - stop watchdogd, which disarms the timer on its way out<br>`watchdog.sh status` - armed, held by another watchdogd, or why not; and what is recorded of a stop |  | boot hook start/08-xgs-watchdog, boot hook stop/23-xgs-watchdog |
| [`scripts/xgs/whole.py`](../src/opnsense/scripts/xgs/whole.py) | Whether the interfaces on the front ports have what OPNsense's configuration gives them (#1502). | `whole.py [file]` - a line on stdout for each thing that is missing, and exit 3; one line and exit 0 with nothing missing; 2 when it cannot be told: the configuration or the interfaces not read. | `XGS_WHOLE_CONFIG`, `XGS_WHOLE_IFCONFIG`, `XGS_WHOLE_PFCTL`, `XGS_WHOLE_PS` |  |
| [`scripts/xgs/xgs_config.py`](../src/opnsense/scripts/xgs/xgs_config.py) | config.xml's root element, for the scripts here that act on what it says. |  |  |  |

## Files other software reads

What the package installs where another program reads it, and the program. The plugin's own
pages, controllers and scripts are left out: nothing but the plugin reads them.

| installed as | from | read by |
|:---|:---|:---|
| `/usr/local/etc/cron.d/npuctl` | [`npuctl`](../src/etc/cron.d/npuctl) | cron(8) |
| `/usr/local/etc/cron.d/octep` | [`octep`](../src/etc/cron.d/octep) | cron(8) |
| `/usr/local/etc/cron.d/xgs-anomaly` | [`xgs-anomaly`](../src/etc/cron.d/xgs-anomaly) | cron(8) |
| `/usr/local/etc/cron.d/xgs-count` | [`xgs-count`](../src/etc/cron.d/xgs-count) | cron(8) |
| `/usr/local/etc/cron.d/xgs-cp` | [`xgs-cp`](../src/etc/cron.d/xgs-cp) | cron(8) |
| `/usr/local/etc/cron.d/xgs-failclose` | [`xgs-failclose`](../src/etc/cron.d/xgs-failclose) | cron(8) |
| `/usr/local/etc/cron.d/xgs-ja4` | [`xgs-ja4`](../src/etc/cron.d/xgs-ja4) | cron(8) |
| `/usr/local/etc/cron.d/xgs-lists` | [`xgs-lists`](../src/etc/cron.d/xgs-lists) | cron(8) |
| `/usr/local/etc/devd/xgs-bridge.conf` | [`xgs-bridge.conf`](../src/etc/devd/xgs-bridge.conf) | devd(8) |
| `/usr/local/etc/inc/plugins.inc.d/xgs.inc` | [`xgs.inc`](../src/etc/inc/plugins.inc.d/xgs.inc) | OPNsense's plugin system, which calls the hooks it declares (below) |
| `/usr/local/etc/newsyslog.conf.d/octep` | [`octep`](../src/etc/newsyslog.conf.d/octep) | newsyslog(8) |
| `/usr/local/etc/rc.conf.d/suricata` | [`suricata`](../src/etc/rc.conf.d/suricata) | rc.subr, with Suricata's own settings, at each start, stop and restart of it |
| `/usr/local/etc/rc.syshook.d/carp/20-xgs-flows` | [`20-xgs-flows`](../src/etc/rc.syshook.d/carp/20-xgs-flows) | OPNsense, at every CARP state change |
| `/usr/local/etc/rc.syshook.d/early/05-xgs-report` | [`05-xgs-report`](../src/etc/rc.syshook.d/early/05-xgs-report) | OPNsense, early in every boot |
| `/usr/local/etc/rc.syshook.d/early/06-npuctl` | [`06-npuctl`](../src/etc/rc.syshook.d/early/06-npuctl) | OPNsense, early in every boot |
| `/usr/local/etc/rc.syshook.d/early/07-npuep` | [`07-npuep`](../src/etc/rc.syshook.d/early/07-npuep) | OPNsense, early in every boot |
| `/usr/local/etc/rc.syshook.d/early/08-octep` | [`08-octep`](../src/etc/rc.syshook.d/early/08-octep) | OPNsense, early in every boot |
| `/usr/local/etc/rc.syshook.d/early/30-xgs-assign` | [`30-xgs-assign`](../src/etc/rc.syshook.d/early/30-xgs-assign) | OPNsense, early in every boot |
| `/usr/local/etc/rc.syshook.d/early/31-xgs-mgmt-link` | [`31-xgs-mgmt-link`](../src/etc/rc.syshook.d/early/31-xgs-mgmt-link) | OPNsense, early in every boot |
| `/usr/local/etc/rc.syshook.d/start/06-xgs-reset-reason` | [`06-xgs-reset-reason`](../src/etc/rc.syshook.d/start/06-xgs-reset-reason) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/07-npuep-gate` | [`07-npuep-gate`](../src/etc/rc.syshook.d/start/07-npuep-gate) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/08-xgs-watchdog` | [`08-xgs-watchdog`](../src/etc/rc.syshook.d/start/08-xgs-watchdog) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/09-xgs-switch-jumbo` | [`09-xgs-switch-jumbo`](../src/etc/rc.syshook.d/start/09-xgs-switch-jumbo) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/10-xgs-ftw` | [`10-xgs-ftw`](../src/etc/rc.syshook.d/start/10-xgs-ftw) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/11-xgs-switch-qos` | [`11-xgs-switch-qos`](../src/etc/rc.syshook.d/start/11-xgs-switch-qos) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/12-xgs-inspector` | [`12-xgs-inspector`](../src/etc/rc.syshook.d/start/12-xgs-inspector) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/64-xgs-transceivers` | [`64-xgs-transceivers`](../src/etc/rc.syshook.d/start/64-xgs-transceivers) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/65-xgs-report` | [`65-xgs-report`](../src/etc/rc.syshook.d/start/65-xgs-report) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/66-xgs-poe` | [`66-xgs-poe`](../src/etc/rc.syshook.d/start/66-xgs-poe) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/67-xgs-cp-overlay` | [`67-xgs-cp-overlay`](../src/etc/rc.syshook.d/start/67-xgs-cp-overlay) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/68-xgs-console-log` | [`68-xgs-console-log`](../src/etc/rc.syshook.d/start/68-xgs-console-log) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/69-xgs-feeder` | [`69-xgs-feeder`](../src/etc/rc.syshook.d/start/69-xgs-feeder) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/70-xgs-statusled` | [`70-xgs-statusled`](../src/etc/rc.syshook.d/start/70-xgs-statusled) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/71-xgs-npu-clock` | [`71-xgs-npu-clock`](../src/etc/rc.syshook.d/start/71-xgs-npu-clock) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/72-xgs-npu-log` | [`72-xgs-npu-log`](../src/etc/rc.syshook.d/start/72-xgs-npu-log) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/73-xgs-coprocessor` | [`73-xgs-coprocessor`](../src/etc/rc.syshook.d/start/73-xgs-coprocessor) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/74-xgs-defaults` | [`74-xgs-defaults`](../src/etc/rc.syshook.d/start/74-xgs-defaults) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/start/95-xgs-bootscreen` | [`95-xgs-bootscreen`](../src/etc/rc.syshook.d/start/95-xgs-bootscreen) | OPNsense, at the end of every boot |
| `/usr/local/etc/rc.syshook.d/stop/05-xgs-driver` | [`05-xgs-driver`](../src/etc/rc.syshook.d/stop/05-xgs-driver) | OPNsense, at every shutdown and reboot |
| `/usr/local/etc/rc.syshook.d/stop/06-xgs-console-log` | [`06-xgs-console-log`](../src/etc/rc.syshook.d/stop/06-xgs-console-log) | OPNsense, at every shutdown and reboot |
| `/usr/local/etc/rc.syshook.d/stop/20-octep` | [`20-octep`](../src/etc/rc.syshook.d/stop/20-octep) | OPNsense, at every shutdown and reboot |
| `/usr/local/etc/rc.syshook.d/stop/22-xgs-feeder` | [`22-xgs-feeder`](../src/etc/rc.syshook.d/stop/22-xgs-feeder) | OPNsense, at every shutdown and reboot |
| `/usr/local/etc/rc.syshook.d/stop/23-xgs-watchdog` | [`23-xgs-watchdog`](../src/etc/rc.syshook.d/stop/23-xgs-watchdog) | OPNsense, at every shutdown and reboot |
| `/usr/local/etc/rc.syshook.d/stop/90-xgs-report` | [`90-xgs-report`](../src/etc/rc.syshook.d/stop/90-xgs-report) | OPNsense, at every shutdown and reboot |
| `/usr/local/etc/rc.syshook.d/upgrade/20-octep` | [`20-octep`](../src/etc/rc.syshook.d/upgrade/20-octep) | OPNsense's major upgrade, before the new kernel boots |
| `/usr/local/etc/rc.xgs-bootscreen` | [`rc.xgs-bootscreen`](../src/etc/rc.xgs-bootscreen) | /usr/local/etc/rc, through the lines bootscreen.py ensure puts in it, at every boot |
| `/usr/local/etc/syslog-ng.conf.d/xgs-coprocessor.conf` | [`xgs-coprocessor.conf`](../src/etc/syslog-ng.conf.d/xgs-coprocessor.conf) | syslog-ng |
| `/usr/local/opnsense/mvc/app/library/OPNsense/Auth/TacacsPlus.php` | [`TacacsPlus.php`](../src/opnsense/mvc/app/library/OPNsense/Auth/TacacsPlus.php) | OPNsense's authentication (System: Access: Servers) |
| `/usr/local/opnsense/mvc/app/library/OPNsense/System/Status/XGSReporterStatus.php` | [`XGSReporterStatus.php`](../src/opnsense/mvc/app/library/OPNsense/System/Status/XGSReporterStatus.php) | OPNsense's system status, the notices in the header |
| `/usr/local/opnsense/mvc/app/models/OPNsense/XGS/ACL/ACL.xml` | [`ACL.xml`](../src/opnsense/mvc/app/models/OPNsense/XGS/ACL/ACL.xml) | OPNsense's privileges (System: Access) |
| `/usr/local/opnsense/mvc/app/models/OPNsense/XGS/Menu/Menu.xml` | [`Menu.xml`](../src/opnsense/mvc/app/models/OPNsense/XGS/Menu/Menu.xml) | OPNsense's menu |
| `/usr/local/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_1_0.php` | [`M1_1_0.php`](../src/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_1_0.php) | OPNsense's model migrations, at an upgrade |
| `/usr/local/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_2_0.php` | [`M1_2_0.php`](../src/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_2_0.php) | OPNsense's model migrations, at an upgrade |
| `/usr/local/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_3_0.php` | [`M1_3_0.php`](../src/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_3_0.php) | OPNsense's model migrations, at an upgrade |
| `/usr/local/opnsense/mvc/app/models/OPNsense/XGS/XGS.php` | [`XGS.php`](../src/opnsense/mvc/app/models/OPNsense/XGS/XGS.php) | OPNsense's models: config.xml's section (below) |
| `/usr/local/opnsense/mvc/app/models/OPNsense/XGS/XGS.xml` | [`XGS.xml`](../src/opnsense/mvc/app/models/OPNsense/XGS/XGS.xml) | OPNsense's models: config.xml's section (below) |
| `/usr/local/opnsense/scripts/health/definitions/system-xgs-coprocessor.xml` | [`system-xgs-coprocessor.xml`](../src/opnsense/scripts/health/definitions/system-xgs-coprocessor.xml) | OPNsense's health graphs (Reporting: Health) |
| `/usr/local/opnsense/scripts/health/definitions/system-xgs-flows.xml` | [`system-xgs-flows.xml`](../src/opnsense/scripts/health/definitions/system-xgs-flows.xml) | OPNsense's health graphs (Reporting: Health) |
| `/usr/local/opnsense/scripts/health/library/OPNsense/RRD/Stats/XGSCoprocessor.php` | [`XGSCoprocessor.php`](../src/opnsense/scripts/health/library/OPNsense/RRD/Stats/XGSCoprocessor.php) | OPNsense's health graphs (Reporting: Health) |
| `/usr/local/opnsense/scripts/health/library/OPNsense/RRD/Types/XGSCoprocessor.php` | [`XGSCoprocessor.php`](../src/opnsense/scripts/health/library/OPNsense/RRD/Types/XGSCoprocessor.php) | OPNsense's health graphs (Reporting: Health) |
| `/usr/local/opnsense/scripts/health/library/OPNsense/RRD/Types/XGSFlows.php` | [`XGSFlows.php`](../src/opnsense/scripts/health/library/OPNsense/RRD/Types/XGSFlows.php) | OPNsense's health graphs (Reporting: Health) |
| `/usr/local/opnsense/service/conf/actions.d/actions_xgs.conf` | [`actions_xgs.conf`](../src/opnsense/service/conf/actions.d/actions_xgs.conf) | configd (the actions above) |
| `/usr/local/opnsense/service/templates/OPNsense/IDS/xgs-inspector.yaml` | [`xgs-inspector.yaml`](../src/opnsense/service/templates/OPNsense/IDS/xgs-inspector.yaml) | configd's templates, which write it to its target (below) |
| `/usr/local/opnsense/service/templates/OPNsense/Syslog/local/xgs.conf` | [`xgs.conf`](../src/opnsense/service/templates/OPNsense/Syslog/local/xgs.conf) | syslog-ng, through OPNsense's own Syslog template |
| `/usr/local/opnsense/service/templates/OPNsense/Syslog/xgs-coprocessor-remote.conf` | [`xgs-coprocessor-remote.conf`](../src/opnsense/service/templates/OPNsense/Syslog/xgs-coprocessor-remote.conf) | configd's templates, which write it to its target (below) |
| `/usr/local/opnsense/service/templates/OPNsense/XGS/xgs-swanctl.conf` | [`xgs-swanctl.conf`](../src/opnsense/service/templates/OPNsense/XGS/xgs-swanctl.conf) | configd's templates, which write it to its target (below) |
| `/usr/local/opnsense/www/js/widgets/Metadata/XGS.xml` | [`XGS.xml`](../src/opnsense/www/js/widgets/Metadata/XGS.xml) | OPNsense's dashboard |
| `/usr/local/opnsense/www/js/widgets/XGSCoprocessor.js` | [`XGSCoprocessor.js`](../src/opnsense/www/js/widgets/XGSCoprocessor.js) | OPNsense's dashboard |
| `/usr/local/opnsense/www/js/widgets/XGSFlows.js` | [`XGSFlows.js`](../src/opnsense/www/js/widgets/XGSFlows.js) | OPNsense's dashboard |
| `/usr/local/opnsense/www/js/widgets/XGSIpsec.js` | [`XGSIpsec.js`](../src/opnsense/www/js/widgets/XGSIpsec.js) | OPNsense's dashboard |
| `/usr/local/opnsense/www/js/widgets/XGSPorts.js` | [`XGSPorts.js`](../src/opnsense/www/js/widgets/XGSPorts.js) | OPNsense's dashboard |
| `/usr/local/share/pkg/triggers/os-xgs-npu-cp.ucl` | [`os-xgs-npu-cp.ucl`](../src/share/pkg/triggers/os-xgs-npu-cp.ucl) | pkg(8), as a trigger |

What configd's templates write, each time OPNsense or the plugin reloads the template:

| written to | from | read by |
|:---|:---|:---|
| `/usr/local/etc/suricata/conf.d/xgs-inspector.yaml` | [`xgs-inspector.yaml`](../src/opnsense/service/templates/OPNsense/IDS/xgs-inspector.yaml) | Suricata |
| `/usr/local/etc/syslog-ng.conf.d/xgs-coprocessor-remote.conf` | [`xgs-coprocessor-remote.conf`](../src/opnsense/service/templates/OPNsense/Syslog/xgs-coprocessor-remote.conf) | syslog-ng |
| `/usr/local/etc/swanctl/conf.d/xgs.conf` | [`xgs-swanctl.conf`](../src/opnsense/service/templates/OPNsense/XGS/xgs-swanctl.conf) | strongSwan |

The hooks [xgs.inc](../src/etc/inc/plugins.inc.d/xgs.inc) declares, which OPNsense calls: `xgs_firewall()` - rules of the plugin's own, put into pf's ruleset, `xgs_configure()` - run at the events below, `xgs_devices()` - the network devices' classes, for the interface assignment, `xgs_syslog()` - the log tags shown on the log page of its menu section, `xgs_cron()` - cron jobs, in OPNsense's own crontab (below).

Its `configure` events: `bootup` runs `xgs_mgmt_link_bootup()`, `ipsec` runs `xgs_ipsec_configure()`.

Its cron jobs, in OPNsense's crontab; *when* is the crontab's fields from the minute on, as
many as the job gives, and each field it does not give is `*`:

| when | command |
|:---|:---|
| `*/5` | `/usr/local/opnsense/scripts/xgs/reporter.py collect > /dev/null` |
| `*` | `/bin/sh /usr/local/opnsense/scripts/xgs/temperatures.sh` |
| `*/10` | `/bin/sh /usr/local/opnsense/scripts/xgs/npu-clock.sh` |
| `*/10` | `/bin/sh /usr/local/opnsense/scripts/xgs/npu-log.sh` |
| `*` | `/usr/local/opnsense/scripts/xgs/transceivers.py collect-due > /dev/null` |
| `*/5` | `/usr/local/opnsense/scripts/xgs/health.py collect > /dev/null` |
| `2-59/5` | `/usr/local/opnsense/scripts/xgs/portstats.py collect > /dev/null` |
| `*` | `/usr/local/opnsense/scripts/xgs/fastpath.py check > /dev/null` |
| `*` | `/usr/local/bin/php /usr/local/opnsense/scripts/xgs/flow_exclude.php --if-changed > /dev/null` |
| `*` | `/usr/local/opnsense/scripts/xgs/gw_probe.py > /dev/null` |
| worked out when the list is made: its minute and hour | `/usr/local/bin/php /usr/local/opnsense/scripts/xgs/pppoe_reconnect.php > /dev/null` |

Its log tags, which the log page of the XGS section shows: `octep`, `npuep`, `npuctl`, `xgs-assign`, `xgs-switch`, `xgs-lists`, `xgs-ja4`, `xgs-anomaly`, `xgs-sensors`, `xgs-npu-clock`, `xgs-feeder`, `xgs-console`, `xgs-watchdog`, `xgs-poe`, `xgs-cp`, `xgs-reset-reason`, `xgs-bundle`, `xgs-count`, `xgs-npu-log`, `xgs-defaults`, `xgs-coprocessor`, `xgs-carp`, `xgs-failclose`, `xgs-gateway`, `xgs-ftw`, `fchemmc-guard`.

Kept at run time and read by another plugin of the family - so its form is an interface too:

| file | written by | read by |
|:---|:---|:---|
| `/var/db/os-xgs-npu/ports.json` | [`ports.py`](../src/opnsense/scripts/octep/ports.py) | os-linkhealth's collector (scripts/linkhealth/collector.py), for the front ports' names |
| `/var/db/os-xgs-npu/reset-reason.json` | [`reset_reason.py`](../src/opnsense/scripts/xgs/reset_reason.py) | os-watchdog (scripts/watchdog/reset_reason.py), for why the host last restarted |
