<!-- reviewed: 2026-12-18 -->
# Updating an appliance, step by step

On 2026-10-19 all three appliances on the bench were updated to
[v0.1.0-alpha.2](https://github.com/AbdelmonemAwad/os-xgs-npu/releases/tag/v0.1.0-alpha.2) from
their own **XGS: Updates** page, in the browser, and photographed along the way. The XGS 136 and
the first XGS 3300 were offered the release as usual. The second XGS 3300 at first was not, for a
reason this page shows. Each update, from **Update** to done, took 16 or 17 seconds; the driver was
built on the appliance itself. Since 0.2.0-alpha.3 it is taken first from the project's signed
library of prebuilt modules, when the library holds one for the kernel and the driver's sources,
and built on the appliance otherwise. Since [1417](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1417), an update
started in the first minutes after a release is published, before the library holds that release's
module, waits instead: it installs nothing, the page says so, and an update a few minutes later takes
the module. The appliance's own updater makes that check, so it holds from the update after the one
that installs it.

The page does for this plugin what OPNsense's own **System: Firmware** does for OPNsense, which does not
list the plugin. Nothing on it reboots by itself.

Since [0.1.0-alpha.15](https://github.com/AbdelmonemAwad/os-xgs-npu/releases/tag/v0.1.0-alpha.15)
(2026-11-07) every release of os-xgs-npu is signed, and the page installs a release only when its
signature verifies with the project's release key, whose public half is in
[release-keys](../../src/opnsense/scripts/xgs/release-keys) (`13ed7f86...d33b`). A release the key did
not sign is neither offered nor installed, whoever serves it - GitHub, or the copy of GitHub's answers on
npuforge.org. An appliance on 0.1.0-alpha.14 or earlier still has the updater from before, which checks no
signature: its next update is taken the old way, once, and the release it installs carries the new
updater. The updater from before takes no update lock - it tells a running update by its process -
so that one update leaves none held. Only builds of 2026-11-06 that have
[#1056](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1056) and not
[#1102](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1102) - `main` from 083b44ed to the commit
before 9a54c1ff - hand their lock to the installer on a descriptor it does not close, and no release
carries one: an appliance on such a build - from the **Test** channel, or installed by hand - runs that
updater for its next update, after which devd and cron, restarted by the installer, hold the lock on,
and an **Update** asked for then is refused - "an update is already running" - until the appliance
restarts. On the second XGS 3300 on 2026-11-06, updated from such a build (6a89aa4b) to one with
#1102, devd and cron held the lock after that one update, and the restart it asked for - its driver had
changed - let it go ([#1112](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1112)). More in
[the site's notice](https://npuforge.org/news/update-once-signed-releases/) and
[RELEASING.md](../../RELEASING.md).

## 1. What is installed, and what is offered

**Status** shows three cards: what is installed, the newest release, and the last update. Below them
are the channel this appliance follows (**Releases**, or **Test** for every change merged) and the
two buttons.

![The XGS 136: installed a commit from main, v0.1.0-alpha.2 offered](../images/screens/update-2026-10-19/01-xgs136-update-available.png)

![The first XGS 3300, the same release offered](../images/screens/update-2026-10-19/07-xgs3300-old-update-available.png)

## 2. What changed

**What changed** lists every change the offered release brings, each with its pull request.

![What changed, as it was: the pull requests printed as Markdown](../images/screens/update-2026-10-19/02-xgs136-what-changed.png)

The pull requests were printed as their Markdown, brackets and address included; they are drawn as
links now:

![What changed, the pull requests as links](../images/screens/update-2026-10-19/18-xgs3300-new-what-changed-linked.png)

## 3. Update, and what it says first

**Update** asks once, and says what is about to happen: the version shown is downloaded, its
installer runs, and the driver is built for the running kernel. The driver that is running now
stays until the next boot, so the firewall goes on forwarding.

![The confirmation](../images/screens/update-2026-10-19/03-xgs136-update-asks.png)

## 4. The progress bar

Six steps, each lit as it starts and ticked as it ends:

- **Download** - the release, by the commit the check found;
- **Unpack**;
- **Install** - the plugin, its pages and its boot hooks;
- **Kernel sources** - the sources of the kernel this appliance runs;
- **Build the driver** - counted in source files, 9 of 9 for the XGS 3300's `octep` and 10 of 10
  for the XGS 136's `npuep`; a driver taken from the signed library compiles nothing, and the step
  passes with no count;
- **Finish** - and the appliance plugins brought along last: while one is updated or installed, the
  line under the bar names it, as the Plugins tab does - "Finishing - Updating 1 of 2: os-netreport" -
  and the bar moves on a step as each one ends.

Only the update's own run is counted. When the page cannot tell how far it has got - the driver's
build it would read belongs to another run of the installer or of the kernel follower, or the update
stopped during its build - it shows the steps without a number, and "Stopped at" for an update that
stopped.

On the first XGS 3300, about once a second:

![2 %: downloading the release](../images/screens/update-2026-10-19/08-xgs3300-old-progress-1-download.png)

![18 %: installing the plugin, its pages and its boot hooks](../images/screens/update-2026-10-19/09-xgs3300-old-progress-2-install.png)

![24 %: still installing](../images/screens/update-2026-10-19/10-xgs3300-old-progress-3-install.png)

![73 %: building the driver, 6 of 9 source files compiled](../images/screens/update-2026-10-19/11-xgs3300-old-progress-4-build.png)

![90 %: 9 of 9 compiled](../images/screens/update-2026-10-19/12-xgs3300-old-progress-5-build-done.png)

And on the XGS 136 and the second XGS 3300:

![The XGS 136 at 33 %, installing](../images/screens/update-2026-10-19/04-xgs136-progress-install.png)

![The second XGS 3300 starting](../images/screens/update-2026-10-19/19-xgs3300-new-progress-1.png)

![The second XGS 3300 installing](../images/screens/update-2026-10-19/20-xgs3300-new-progress-2.png)

![The second XGS 3300 at the kernel sources](../images/screens/update-2026-10-19/21-xgs3300-new-progress-3.png)

![The second XGS 3300 building its driver, 90 %](../images/screens/update-2026-10-19/22-xgs3300-new-progress-4-build.png)

![The second XGS 3300 finishing](../images/screens/update-2026-10-19/23-xgs3300-new-progress-5.png)

## 5. Done - and a reboot when the driver or a boot step changed

When it is done the bar is full and every step ticked. A reboot loads the driver just built, and the
page offers it with **Reboot now**.

![The first XGS 3300: installed, waiting for a reboot to load its new driver](../images/screens/update-2026-10-19/13-xgs3300-old-installed-waits-for-reboot.png)

The XGS 136 was asked for a reboot too, although the driver its update built was byte for byte the one
it was running (npuep 9619e07c, built by hand earlier the same day from the same source). A reboot
would have loaded the same driver again:

![The XGS 136 asked for a reboot it did not need](../images/screens/update-2026-10-19/05-xgs136-installed-waits-for-reboot.png)

Now the update compares the driver it built with the one the boot loaded, and says when nothing waits:

![The second XGS 3300: installed, the driver it built is the one running](../images/screens/update-2026-10-19/24-xgs3300-new-installed-no-reboot-needed.png)

Since 0.1.0-alpha.8.1 the boot steps count too. The hooks this project installs under
`/usr/local/etc/rc.syshook.d/early` and `start` run once a boot, so a change in one takes effect at the
next boot, as a new driver does: the update compares them with what the boot ran, and asks for a
reboot when one changed even with the driver unchanged - the page then says the driver is the one
running but its boot steps changed. 0.1.0-alpha.8 asked the lab's three boards for no reboot, their
driver being the release's already, while its boot steps had changed; updating from 0.1.0-alpha.8
asks for that reboot once.

## 6. The reboot

**Reboot now** asks once, and says what it costs: traffic stops until the appliance is back, a few
minutes.

It is not offered while a plugin is being updated or installed - by the Plugins tab, or one the
update brought along that took longer than the update waits for it: a reboot then would cut the
plugin's installer in the middle. The row names the plugin in its place - "Updating 1 of 1:
os-netreport" - and **Reboot now** is back once the plugin is done. It is held back for 15 minutes
at most, as long as an update waits for one plugin: past that, **Reboot now** is offered again with
the plugin still named beside it.

![The reboot asks](../images/screens/update-2026-10-19/14-xgs3300-old-reboot-asks.png)

![Rebooting: the page says to reload it once the firewall is back](../images/screens/update-2026-10-19/15-xgs3300-old-rebooting.png)

The first XGS 3300 was back at 18:36:09 UTC with the new driver (octep 3315c08f) loaded and its
links up. The reboot also ended the browser's session, so the page after it asked for a login.

### If the new driver does not work

The driver that was running is kept until the new one has worked, which is a front port with its link for ten
minutes. If the new one does not, the kept driver takes its place by itself, and the front ports come up with it:

- the kernel does not take the new driver: in the same start;
- the new driver is loaded and no front port comes up: some minutes after the start, when the appliance takes its
  coprocessor up again or restarts for it;
- the appliance stops or restarts twice in a row before a front port has worked: at the next start.

The **Driver** row of XGS: Updates then says so, and **XGS: Problem Reports** has a report of it. The kept driver
stays, through updates of OPNsense as well, until a release brings another driver; that one is tried in the same
way. If the kept driver does no better, the driver was not the reason: the release's own goes back
in, once, and nothing is exchanged after that.

It covers the first start after an update, so it holds from the release that brings it: the installer keeps the
driver that works before it writes the new one.

## 7. The installer's log

**Installer log** keeps everything the installer printed: what was downloaded, each part installed,
and the driver's build.

![The installer log](../images/screens/update-2026-10-19/06-xgs136-installer-log.png)

## 8. An update that did not finish

**Last update** says so, with the reason, and **Check** and **Update** are there again:

- **The update stopped before it finished** - the appliance restarted under it, or it was stopped.
  Nothing after that step was done: check for updates and update again. An XGS 126's update that its
  appliance restarted under on 2026-10-31 had stayed "running" at every boot after it, with both
  buttons off ([#661](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/661)); since 2026-11-06 an
  update holds a lock from its first step to its last, and one whose lock nobody holds is said to have
  stopped.
- **Installed everything but the driver** - its build failed; the installer's log ends with why. The
  driver from before keeps running and is loaded at the next boot too, and the release is offered
  again, since it is not recorded as installed until its driver is in place.
- **No driver for the kernel the next boot will use** - do not reboot until one is built; the end of
  the installer's log says how. Since 2026-11-17 the Status tab's **Driver** row says whether one is,
  and what the kernel follower last did. An update of OPNsense from **System: Firmware** reboots by
  itself once its kernel is in place, so for one of those the row shows only after that boot what the
  follower's hooks made of it ([XGS: Updates](the-pages.md#xgs-updates)).

A second **Update** while one runs is refused ("an update is already running").

## A build from a branch

The second XGS 3300 had last been installed from a test branch. That build is not in the history of
the releases: the branch's change was merged as a single commit, which is a different commit from
the test build. Compared with the release, the build is neither ahead nor behind; GitHub calls this
*diverged*. The page treated it as up to date and turned **Update** off:

![The second XGS 3300 shown as up to date, the release ahead of it](../images/screens/update-2026-10-19/16-xgs3300-new-diverged-shown-as-up-to-date.png)

A build like that is now offered the release, with the reason beside it:

![The release offered, and why](../images/screens/update-2026-10-19/17-xgs3300-new-diverged-offered.png)

But not when the build is dated after the release: then the release would take it back. On
2026-10-22 the XGS 136, running a build of the branch that became v0.1.0-alpha.5.4, was given
v0.1.0-alpha.5.3 that way ([#677](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/677)). Since
2026-10-24 such a build is shown as newer than the newest release, as one from main is, and the next
release is offered. And **Update** checks again before it downloads anything: on that same morning
it had installed what an earlier check found, after the check made since had failed. Now a check
that fails stops the update with the check's own reason, and nothing is downloaded.

When what is installed is itself a release, the two release numbers decide, not the dates: 0.1.0-alpha.15
is before 0.1.0-alpha.15.1, which is before 0.1.0-alpha.16. Until 0.1.0-alpha.15.1 the dates decided
for releases too. An appliance updated by 0.1.0-alpha.14 records the time a release was published as
its date, while a signed release carries its commit's, so a release merged in the minutes before the
one installed was published would have been taken for an older one and never offered.

## The appliance plugins

The **Plugins** tab updates the appliance plugins - Arabic, right-to-left, fan control, the front panel, link
health, the network report, the hardware watchdog, the kernel follower, block lists, port guard,
fallback crypto, traffic priority, application control, user identity, quotas, the web application
firewall, configuration audit, who is online, file types, hotspot policy, PIM multicast routing,
sFlow export, clientless access and the OpenWISP connector, those installed - each with its own
updater, by hand. A plugin of the family that is not installed is listed too, with its latest
release, and its **Install** installs it the way an update does.
**Check for updates** asks for each one's latest release, and the tab asks by itself as it is opened
where the last answer is more than a day old; a plugin with a release ahead of it gets its
**Update**, and **Update all** takes them all, one after the other. Each update has its own bar and
steps - queued, ask GitHub, download, unpack, install, updated - with its clock and its installer's
last line, and **Update all** a bar for the whole; a plugin's installer restarts the web GUI, and the
page says so and carries on by itself. When an update ends its row shows the release now installed,
by name, and offers it no more; its bar goes ten seconds later, and a failed one's stays, with its
reason:

![The Plugins tab on the second XGS 3300 on 2026-12-31: twenty-four plugins, twenty-three of them installed at their newest release, with what each last update did, os-watchdog not installed and offered with Install, and Check for updates and Update all](../images/screens/en/07b-xgs-updates-plugins.png)

**With the project's update, since 0.1.0-alpha.8.2.** After installing itself, an update of the
project brings the plugins along: every installed one to its latest release, and every one of the
family the appliance never had and that suits it installed - the front panel only on the OCTEON TX
family's rack models, which have one. A plugin its owner took away is not brought back: the
appliance keeps a list of the plugins it has had. An install that failed - GitHub refused it, say -
is not one of them, and the next update tries it again (since 0.1.0-alpha.8.4; until then the
failed install's own record put it on the list, and it was not tried again). The installer's log
says what became of each, and the reboot is offered once they are done, or after 15 minutes at
the most ([6. The reboot](#6-the-reboot)). A file
`/var/db/os-xgs-npu/plugins-auto` holding `off` stops it; the Plugins tab works as before.

## An update of OPNsense

OPNsense itself is updated from **System: Firmware**, not from this page. An update there that brings a
new kernel reboots by itself, and the kernel follower's hooks give the driver to the new kernel before
that boot ([XGS: Updates](the-pages.md#xgs-updates)); the **Driver** row says after it what came of it
([8. An update that did not finish](#8-an-update-that-did-not-finish)).

On 2026-10-30 OPNsense's update took 26.7.7 to 26.7.8, a new kernel among it, and that carried PHP
8.5.12 as well ([PHP2Shell](https://npuforge.org/news/update-opnsense-php2shell/)); the project's three
test appliances took it that day, each driver rebuilt for the new kernel before the update's own reboot
([the XGS 136](../families/armada.md#building-and-running-it),
[both XGS 3300s](../measurements/xgs3300.md#tested)). The updates to 26.7.9 (2026-11-16), 26.7.10
(2026-11-30) and 26.7.11 (2026-12-08) are recorded on the same pages, the last with the driver taken
from the signed library of prebuilt modules.
