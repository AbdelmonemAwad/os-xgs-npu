<!-- reviewed: 2026-12-31 -->
# XGS: Updates

Everything this project puts on the appliance is updated on this page: the coprocessor's driver with
its pages, and the appliance plugins. You press, the page shows each step, and nothing restarts until
you say so.

<picture>
<source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/manual/xgs-updates/move-dark.svg">
<source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/manual/xgs-updates/move-light.svg">
<source media="(prefers-color-scheme: dark)" srcset="../images/manual/xgs-updates/move-narrow-dark.svg">
<source media="(prefers-color-scheme: light)" srcset="../images/manual/xgs-updates/move-narrow-light.svg">
<img src="../images/manual/xgs-updates/move-light.svg" alt="An update from start to end, moving: the mouse presses Check for updates, opens What changed, presses Update and confirms; the bar fills through its six steps and the plugins after them; Reboot now is pressed, and after the boot the page reads Installed, and loaded by the boot since">
</picture>

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Updates** in the menu |
| What it updates | os-xgs-npu - the driver, the pages, the boot steps - and the appliance plugins |
| What it leaves alone | OPNsense and its packages, which **System: Firmware** updates |
| When to open it | A release was announced, OPNsense was updated, or an update waits for its reboot |
| How long it takes | On an XGS 136, 1 minute 39 seconds with five plugins; its reboot, a little over 2 minutes |
| What it never does | Update or reboot by itself, or go back to an older release |

## Update the appliance, step by step

On an appliance in service, keep a way back first: a snapshot on **System: Snapshots** where the disk is
ZFS, or a download of the configuration from **System: Configuration: Backups**.

### 1. Open the page and press Check for updates

![XGS: Updates as it opens: the menu entry, the five tabs, and the two buttons under the table](../images/manual/xgs-updates/page.webp)

| | | |
| --- | --- | --- |
| 1 | **Updates** in the menu | Under **XGS**. On a phone, behind the menu button |
| 2 | Five tabs | Status, What changed, Installer log, Plugins, Coprocessor |
| 3 | The two buttons | **Check for updates** asks for the newest release, in about 5 seconds. **Update** stays grey until there is one |

### 2. Read what the release brings

Open **What changed**. Each line is one change, with a link to where it was made and discussed.

![The What changed tab: the date, the release and the change on each line, and their number beside the tab's name](../images/manual/xgs-updates/changes.webp)

| | | |
| --- | --- | --- |
| 1 | The number beside the name | How many changes lie between what is installed and the newest release |
| 2 | Date, release, change | The newest release first. When nothing is newer, the tab lists what the newest release carries |

### 3. Press Update and confirm

![The question before an update: the driver that is running stays until the next boot, so the firewall keeps forwarding](../images/manual/xgs-updates/ask-update.webp)

Traffic goes on through the whole update. **Cancel** changes nothing.

### 4. Wait, or close the page

The update runs on the appliance itself. You can close the page, lose the connection or come back from
another computer: it goes on, and the page shows where it stands.

![An update at work: the bar at 34 percent, two of six steps done, the third in hand with its clock](../images/manual/xgs-updates/running.webp)

| | | |
| --- | --- | --- |
| 1 | **Last update** | Says that an update runs, and at its end how it went |
| 2 | The bar | How much of the work is behind it |
| 3 | The six steps | A tick is done, the turning wheel is in hand, grey is still to come |
| 4 | The line under them | What it does at this moment, and for how long |

| Step | What happens in it |
| --- | --- |
| Download | The release's signature is checked with the project's key; then its archive is fetched, and must have the size and the SHA-256 that were signed |
| Unpack | The archive is opened on the appliance |
| Install | The pages, the services and the boot steps are put in place. Your settings stay as they are |
| Kernel sources | What a build of the driver would need is made ready |
| Build the driver | The signed module for your kernel is taken from the project's library. Where the library has none, it is compiled here, and the line counts the files |
| Finish | Each appliance plugin is brought to its newest release, one after the other |

In the last step the web GUI restarts once for each plugin. The page says so and carries on by itself.

![The last step: the driver's part is done, and the second of five plugins is being updated](../images/manual/xgs-updates/running-plugins.webp)

### 5. Reboot when it suits you

![The update is done in 1:39 and waits for a reboot: Reboot now stands beside the sentence that says so](../images/manual/xgs-updates/done.webp)

| | | |
| --- | --- | --- |
| 1 | **Last update** | What was installed takes effect at the next boot |
| 2 | **Progress** | All six steps done, and the time they took |
| 3 | **Reboot now** | Asks once more, then restarts the appliance |

![The question before the reboot: traffic stops until the firewall is back, a few minutes](../images/manual/xgs-updates/ask-reboot.webp)

**Later** is a good answer in working hours: the appliance goes on with the driver it has. An update that
changed neither the driver nor a boot step asks for no reboot at all.

### 6. Look once more

After the boot, reload the page. **Last update** reads *Installed, and loaded by the boot since*, and the
three cards are green.

## The Status tab

![The Status tab with its nine parts numbered](../images/manual/xgs-updates/status.webp)

| | | |
| --- | --- | --- |
| 1 | The three cards | Installed, latest, last update. The coloured line of a card is green when there is nothing to do, amber when something waits for you, red when something failed |
| 2 | **Source** | Where updates come from: the project's releases on GitHub |
| 3 | **Channel** | What this appliance follows: [the channel](#the-channel) |
| 4 | **Installed** | The release, its commit and its date. The release and the commit open on GitHub |
| 5 | **Driver** | Whether the next boot will find a driver made for its kernel: [the driver](#the-driver) |
| 6 | **Latest** | What the last check found |
| 7 | **Last update** | How the last update from this page went |
| 8 | **Check for updates** | Asks now. Nothing is changed by it |
| 9 | **Update** | Installs what the check found. It checks once more by itself before it starts |

### The channel

| Channel | What it offers | Who it is for |
| --- | --- | --- |
| **Releases** | Each release, signed with the project's key | Every appliance in service |
| **Test** | Every change as soon as it is merged and its checks have passed, before it is in a release | An appliance on a bench, within your reach |

Choosing **Test** asks first. Going back to **Releases** does not ask, and takes nothing back: what is
installed stays until a newer release comes.

![The question before the Test channel: use it on an appliance you can reach, not on one in service](../images/manual/xgs-updates/ask-main.webp)

![The Status tab on the Test channel: an amber sentence under the choice, and six changes offered](../images/manual/xgs-updates/main.webp)

| | | |
| --- | --- | --- |
| 1 | **Channel** | The amber sentence stays for as long as the appliance follows Test |
| 2 | **Latest** | A commit instead of a release's number, and how many changes it is ahead |

### The driver

A driver loads only into the kernel it was built for. When OPNsense brings a new kernel, the kernel
follower - a part of this project that runs by itself - fetches the matching driver or builds it. This
row tells you how that stands *before* you reboot.

| The row says | What to do |
| --- | --- |
| Built for the kernel the next boot takes | Nothing. This is how it stands on most days |
| The build kept beside it is built for the kernel the next boot takes, and the boot loads that one | Nothing |
| The kernel follower is building it now | Wait until the row changes, then reboot |
| Not built yet for the newest kernel: the next boot goes to `/boot/kernel.old` | Nothing. The appliance starts with the kernel before, its front ports up, and the driver for the new one follows |
| **Not built for the kernel the next boot takes** | **Do not reboot.** The kernel follower tries again every five minutes: wait ten minutes, and load the page again. If it still says so, the second grey line gives the reason. Press **Update** if it is lit; if not, report it on [XGS: Problem Reports](xgs-problem-reports.md) |
| No driver module is installed | Do not reboot. Press **Update** if it is lit. If it is grey, you have the newest release without its driver: report it on [XGS: Problem Reports](xgs-problem-reports.md) |
| No kernel stamp beside it | The driver was put there by hand. The next **Update** puts a known one in its place |
| The kernel the next boot takes could not be read | Load the page again. If it stays, do not reboot, and report it |

The two grey lines under it name both kernels, and what the kernel follower did last: *matches*, *took the
signed prebuilt module from the library*, *rebuilt on this appliance*, *skipped* or *failed*, with the
time.

## The Installer log tab

![The Installer log: the signature, the archive's size and SHA-256, every part the installer put in place, and the plugins](../images/manual/xgs-updates/log.webp)

Everything the last update wrote, from top to bottom. The first four lines are the proof that you have
the right release: the key it was signed with, its commit, and the archive's size and SHA-256. The last
line says how it ended. When something went wrong, this is the text to send with a report.

## The Plugins tab

![The Plugins tab: six plugins with a newer release, their Update buttons, and the two buttons under the list](../images/manual/xgs-updates/plugins.webp)

| | | |
| --- | --- | --- |
| 1 | The number beside the name | How many plugins have a newer release |
| 2 | The columns | What is installed, the newest release - green when you have it, amber when it is newer - and how the last update went |
| 3 | **Update** in a row | Brings this one plugin up to date |
| 4 | **Check for updates** | Asks for the newest release of every plugin, in under a minute |
| 5 | **Update all** | Updates every plugin the last check found, one after the other |
| 6 | **Last checked** | How old the list is. If that is more than a day, the tab asks again by itself as you open it |

An update of the project brings the plugins along, so this tab is for the time between two releases: one
plugin had a fix, and you want that one.

### One plugin

![The question before a plugin's update: the web GUI restarts while it runs](../images/manual/xgs-updates/ask-plugin.webp)

![os-watchdog being updated: its own bar and steps under its row, its clock and the installer's last line](../images/manual/xgs-updates/plugin-running.webp)

It takes a few seconds: 7 for os-watchdog on an XGS 136. No reboot follows. The bar goes by itself when it
is done; one that failed stays ten minutes with its reason.

### All of them

![Update all at work: a bar for the whole above the list, and a bar under the plugin in hand](../images/manual/xgs-updates/plugins-all.webp)

### One that is not there yet

![os-sflow is not installed: its row offers Install](../images/manual/xgs-updates/plugin-install.webp)

| | | |
| --- | --- | --- |
| 1 | **Install** | Takes the plugin's newest release and installs it. Its page appears in the menu |

A plugin you removed is not brought back by an update. It stays in this list, with **Install** beside it,
for the day you want it again.

## The Coprocessor tab

![The Coprocessor tab: the versions the coprocessor runs, and that its boot loader matches](../images/manual/xgs-updates/coprocessor.webp)

The front ports hang on a second processor with software of its own. This tab only reads it: at every
boot, and when you press the button beside the time. This project does not write that software, so there
is nothing to update here.

| Row | What it tells you |
| --- | --- |
| Vendor build, Fast path build | The version of the system the coprocessor runs, and of the part that forwards packets |
| Its Linux kernel, ARM Trusted Firmware | The two layers under it |
| U-Boot in the flash, at its last boot | The boot loader as it is stored, and the one that started it last. They differ when the flash was written since |
| Expected U-Boot SDK, U-Boot match | Whether the boot loader belongs to that system. Green is a match |

## When it does not go through

![An update that stopped at Download: the reason in red, and the step it stopped at](../images/manual/xgs-updates/failed.webp)

| | | |
| --- | --- | --- |
| 1 | **Last update** | The reason, in the words of the part that failed |
| 2 | **Progress** | The step it stopped at. The driver that is running stays as it was |

| The page says | What it means | What to do |
| --- | --- | --- |
| could not reach GitHub, *or* the download failed: Name does not resolve | The appliance has no name server or no way to the internet | Look at **System: Settings: General**, then try again. It gives up by itself after three tries |
| Not installed yet: the signed driver module of this release is still being built | The release is only minutes old | Nothing was changed. Update again in ten minutes |
| the archive is not the one signed | What arrived is not what was published | Nothing was installed. Try again; if it stays, [report it](../../SECURITY.md) |
| the update stopped before it finished | The appliance restarted under it | Check, and update again |
| its build failed | The driver could not be compiled here | The driver before it is still in place, and the next boot loads it. Send the installer's log |
| **DO NOT REBOOT** until one is built | There is no driver for the kernel the next boot takes | The end of the installer's log says what to run. Reboot after it |
| Newer than the newest release | You came from the Test channel, or from a build of your own | Nothing. The next release is offered when it comes |

![A check that failed: could not reach GitHub, in the Latest row](../images/manual/xgs-updates/check-failed.webp)

| | | |
| --- | --- | --- |
| 1 | **Latest** | A failed check is told here. What is installed is not touched by it |

## Questions

**Why does System: Firmware not show these updates?** It lists OPNsense's own packages. This project
publishes its releases itself, signed with its own key.

**OPNsense was updated. Do I have to come here?** No. The kernel follower takes care of the driver before
OPNsense's own reboot. A look at the **Driver** row afterwards tells you what it did.

**The Driver row says that the driver of the installed release did not work here. What now?** The ports work with
the driver that ran before: the appliance has put it back by itself. Press **Send now** on
[XGS: Problem Reports](xgs-problem-reports.md), and leave the rest as it is. The next release with another driver is
tried in the same way.

**Can I go back to an older release?** Not from this page. Start the snapshot you made before the update.

**What does the appliance tell anyone when it checks?** It fetches the newest release's signed file from GitHub, and
the list of releases with their notes from npuforge.org's copy, or from GitHub where that does not answer. The site
keeps nothing of these requests.

## More

- [Updating an appliance](../guide/updating.md): the same on three appliances, photographed
- [The pages, one by one](../guide/the-pages.md#xgs-updates): how this page came to be as it is
- [Getting told about a release](https://npuforge.org/news/#notices)
