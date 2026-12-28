<!-- reviewed: 2026-12-26 -->
# The plugins' self-check

A plugin relies on OPNsense: its files, its classes and their methods, its configd actions, how its
firewall classes write a rule. An update of OPNsense can change any of them, and a plugin built on the
old one then does something wrong without an error anywhere: a block rule whose table was dropped blocks
everything, a pass rule whose interface was dropped passes on every interface, and a block rule it can no
longer place is written commented out and blocks nothing. The self-check looks at
what the plugin relies on as it is on the firewall now - at boot, after every update of OPNsense and after
every install or update of the plugin - and where something no longer holds, it switches off the risky
part that relies on it, and only that part. The rest of the plugin and the traffic go on, OPNsense's status
(the bell in its header) names the part, and a later check that passes switches it back on. What cannot be
looked at for a while [is no failure](#what-could-not-be-looked-at): every part stays as it is. A plugin marks a
part that had better go on whatever is found as one that [only warns](#a-part-that-only-warns): nothing of it is
switched off, and the status and the log say what was found.

It catches what can be read on the firewall. What only traffic shows - which end of a connection a pf state
counts first, what a pf table holds after a reload - is for the [behaviour tests](behaviour-tests.md), run
on a lab appliance.

Every released plugin has it, twenty-one of them, written from the kit below. Seven carry it since
2026-12-02: os-clientless, os-configaudit, os-filetypes, os-hotspotpolicy, os-pimd, os-sflow and
os-whoisonline. Thirteen since 2026-12-26: os-appcontrol, os-fallbackcrypto, os-fanctl, os-frontpanel,
os-kernelfollow, os-linkhealth, os-modsecurity, os-netreport, os-portguard, os-quota, os-trafficpriority,
os-useridentity and os-watchdog. os-blocklists had one first (2026-12-01), written for it alone, and has the
kit's since 2026-12-26, with every check of its own kept. In os-modsecurity, os-quota and os-trafficpriority
[it only warns](#a-part-that-only-warns). os-openwisp, which is not released, does not have it yet: nothing
switches a part of it off after an update of OPNsense. A plugin carries its own copy: pkg lets no two packages
own one file, and a plugin runs without os-xgs-npu. What they share is written into each from
[tools/selfcheck](../tools/selfcheck), and a plugin's checks.yml holds it there.

## What a plugin has

Written by hand, in the plugin:

| file | says |
|---|---|
| `selfcheck.json` | the plugin's name, its program in the system log, its parts and what of OPNsense each relies on |
| `src/opnsense/scripts/<scripts>/selfcheck.py` | its own checks, and what switches a part off or on now |
| what reads the safe mode | the code of each part, leaving the part out while the record says it is off |
| its `test-selfcheck.py`, in its `tools` folder | its checks and its safe mode, with stand-ins |
| `install/uninstall.sh`, `pkg/post-deinstall.sh` | among what they remove, the self-check's record, `/var/db/<plugin>/selfcheck.json`, or its folder: left behind, a plugin installed again begins with what it said then. The package's script also stops a self-check that still waits for pkg to end, as the block written into `install/uninstall.sh` does. The generator names the one that does not |

Written by [tools/selfcheck/generate.py](../tools/selfcheck/generate.py) from `selfcheck.json` and
`contract.json`:

| file | is |
|---|---|
| `scripts/<scripts>/selfcheck_core.py` | [the common part](../tools/selfcheck/selfcheck_core.py): the checks of the contract, the dry run's judgement, the safe mode, the waits and the locks |
| `scripts/<scripts>/selfcheck_probe.php` | [the look at OPNsense's PHP](../tools/selfcheck/selfcheck_probe.php): the classes, the firewall hook's dry run, the models |
| `scripts/<scripts>/selfcheck_data.json` | the plugin's settings and its contract's entries, each with its part |
| `scripts/<scripts>/safemode.py` | the record's reader, for the plugin's Python, where a part of it is switched off |
| `rc.syshook.d/start/<NN>-<scripts>-selfcheck`, `rc.syshook.d/update/...` | the runs at boot and after an update of OPNsense |
| `cron.d/<scripts>-selfcheck` | the hourly look while a part is off, its switch was not done, a check of one that only warns fails, or something could not be looked at, and where there is no record that can be read |
| `System/Status/<Status>Status.php` | the warning in OPNsense's status |
| its `test-selfcheck-core.py`, in its `tools` folder | [the common part held to the plugin](../tools/selfcheck/test_selfcheck_core.py) |

and a block, between `selfcheck: begin` and `selfcheck: end`, in the plugin's own `actions_<scripts>.conf`
(`configctl <scripts> selfcheck`), its firewall hook (`<prefix>_selfcheck_off()`, where a part of the plugin is
switched off), `install/install.sh`,
`install/uninstall.sh`, `pkg/post-install.sh`, `README.md`, `.github/workflows/checks.yml` and
`.gitattributes`, which leaves the settings and the tests out of the archive a release is made from. The
README's block names the behaviour tests where the plugin has them, a `tests/behaviour` folder, and there alone.

The three scripts' blocks also take away what pkg keeps beside the plugin's files in `cron.d` and `rc.syshook.d`.
Where a package is added over a plugin that `install/install.sh` had installed, pkg keeps each file that differs
from its own as `<name>.pkgsave`, and cron and OPNsense's hooks run whatever lies in those folders: the older copy
ran beside the new one, and went on once the plugin was removed.

pkg takes away what the package it installed had brought, and no more. Where that package is from before the
self-check and a later release was installed over it, its removal leaves the self-check there, its hooks and its
line in cron with it. The self-check then finds nothing else of its plugin: it looks at nothing, says nothing, and
takes away its record, by which OPNsense's status would go on naming a part.

    python3 tools/selfcheck/generate.py <plugin checkout>             write them
    python3 tools/selfcheck/generate.py --check <plugin checkout>...  what the plugins' checks run

A change to the kit here is followed by the generator run over every plugin, in one pull request each.
Until then a plugin holds to the kit it was written from: its checks
([plugin-selfcheck.yml](../.github/workflows/plugin-selfcheck.yml)) try main's generator first, then each
earlier kit of main's history, newest first, and pass on the first that writes the plugin's files as they
are, with a warning that main's is newer. A file changed by hand, or a `selfcheck.json` changed without
the generator run, is no kit's, and fails.

## selfcheck.json

| key | |
|---|---|
| `selfcheck` | 1 |
| `plugin`, `scripts`, `tag` | `os-quota`; its folder under `scripts/`; the program its lines are logged under, which os-xgs-npu's problem reporter takes for it |
| `title`, `location`, `status` | its name in the menu, its page, the class name of its line in OPNsense's status |
| `parts` | `{part: {name, label, off, looks}}`: what is switched off, as the log, the status and the README say it; with `"warn": true` a part that [only warns](#a-part-that-only-warns), `off` then saying what becomes of it |
| `contract` | `{"<section>:<entry>": part}`: the part an entry of `contract.json` is of; `"classes:<class>"` covers its methods, `"<section>:*"` a section; an entry not named is of no part, a warning. Of a part are those without which what it has in place is wrong or dead - a rule of its written otherwise, a service that no longer starts - and not those that only a change of its settings, or switching it off and on, needs |
| `skip` | `["<section>:<entry>"]`: entries not read on the firewall - another plugin's file, a page's partial; a skipped `"classes:<class>"` skips its methods too |
| `firewall` | `{part, marker, function, samples, nat}`: the firewall hook, the start of its rules' descriptions, and rules of its kinds registered beside the owner's in the dry run |
| `models` | the plugin's model classes, constructed by the probe |
| `priority`, `minute`, `prefix`, `hook`, `anchors`, `own`, `services`, `includes` | rarely needed: the hooks' number, cron's minute, the PHP prefix, the hook's file, where blocks go, more files of its own, the services check, what the probe includes |

`contract.json`'s sections read on the firewall are its files, classes and methods, PHP functions,
configd actions, templates, texts and the captive portal's columns; runtime paths only where mapped. The
GUI's - JavaScript, the API, config.xml's paths - and the hooks and events are for the contract check
against OPNsense's trees ([plugin-contract.yml](../.github/workflows/plugin-contract.yml)).

The firewall hook's dry run (`rules-render`) fails where a rule is written without what it was given - its
action, direction, quick, interface, protocol, tables, addresses or ports - and where every block rule of one
direction, the samples' and the owner's together, is written commented out: OPNsense could not place them,
and the part blocks nothing that way. One of the owner's rules commented out among others written fails
nothing, nor does a rule on an interface that is not there (disabled or removed) or one given disabled.

The services check, a warning, says where pf is off or configd or cron is not running. A plugin's install
restarts configd and cron, so since 2026-12-20 one not found is looked for again every 5 seconds for a
minute before it is said: on 2026-12-02 os-appcontrol's install on an XGS 3300 of the lab had its
services check fail with nothing wrong.

## A plugin's checks

    import selfcheck_core as core

    states = core.own('states')     a module of the plugin's own, beside selfcheck.py

    @core.check('enforce-states', 'block')
    def enforce_states():
        """'' where all is well, else the reason; core.Unlooked raised where it could not look"""

    ran = core.look([program, ...])     a program's answer, subprocess.run()'s
    root = core.config()                OPNsense's configuration, an ElementTree element

    def switch(part, now_off):      what makes the change take effect now: a filter reload, a service stop
    def residue(part):              whether a part that is off still acts, so it is switched off again
    def in_use():                   {part: whether its feature is turned on}
    def judge_rules(rules, dry):    more reasons about the dry run's rules ({conf, text} as OPNsense wrote them)

    if __name__ == '__main__':
        sys.exit(core.main(sys.argv[1:], sys.modules[__name__]))

`core.own()` is how it imports them. An update of OPNsense can bring a Python without a module one of them needs.
Imported at the top of `selfcheck.py`, that would end the look before its first line in the log; this way the checks
that use it fail, and say which module is missing.

A check that could not look must not answer as if it had. `core.look()` raises `core.Unlooked` where the program did not
end in time, was ended by a signal or could not be started for want of memory, room or a library of its own, and
`core.config()` where config.xml cannot be read; it reads under OPNsense's lock, since a save empties the file and then
writes it. A `core.Doubt` is an `Unlooked` too, for a library that is away and for a program that a fault of its own
ended: [in doubt](#in-doubt). An exception a check catches itself goes through `core.answer(e)`, which raises one of the
two for such a one and returns for any other. One that a check lets through needs nothing: the common part tells them
apart.

`switch()` says by an error that its work was not done. `run()` does not: configctl exits with 0 whatever became
of the action it asked for, and with 255 while configd restarts. So `switch()` uses

    core.configctl('filter', 'reload', 'skip_alias')    done where configd answers OK and pf took the rules, or
                                                        has not answered within configctl's 120 seconds, as it
                                                        goes on with it
    core.step([program, ...])                           done only where the program exits with 0
    core.step([program, ...], undone=core.answered)     the same for one that exits with 0 whatever became of its
                                                        work: done where the JSON it prints says so, and not where
                                                        it says another run of it was under way ("busy")
    core.steps(first, second)                           each run whatever became of the one before

A step that was not done is run again, three times in all, 20 seconds apart. Two are left to the next look at
once: a program that passes its time limit, and a filter reload whose rules pf refused - configd answers OK there
too, and OPNsense goes on with the rules before them. A switch that was still not done, off or on again, is an
error line and stays in the record under `due`. The hourly look then does it, also where nothing is switched off,
and until then OPNsense's status names the part in words of their own: what it does may go on, or not.

A check of no part (`None`) is a warning; `error=True` makes it an error line that switches nothing off,
for a plugin whose part would do more harm off than on. A check reads, never changes. What it looks at is
what the part's code reads - the same function where it can be called - so a pass means the code reads it.

## What could not be looked at

On 2026-12-23 the install of a package on an XGS 107 left Python without a library its XML parser loads. For an hour no
self-check could read OPNsense's configuration, and those installed there switched off parts nothing was wrong with
([os-filetypes#22](https://github.com/AbdelmonemAwad/os-filetypes/issues/22)). Since 2026-12-26 such a check has no
answer: `"ok": null` in the record, neither passed nor failed. That is a program that did not end in time, was ended by
a signal or could not be started, a compiled module of Python's or an extension of PHP's whose library is not there, a
firewall short of memory, processes or room, a disk that gives an error, and a configuration being saved. A file, a
class, an action or a module that is not there at all is a failure as before.

- A part goes off only by a check that failed, and one that is off comes back on only once every check of it passes. One
  without an answer changes neither.
- Each look first asks a Python started for it to read OPNsense's configuration. Where that fails one thing alone
  counts: a rule of the plugin's that OPNsense writes wrong, since the next filter load would give it to pf so. Where
  something failed, or a part was off before, it is asked again after the checks, and so is whether an update, an
  install or the boot began in the middle: what was seen then does not count.
- The probe says each answer as it has it. Where PHP ends at a class or a hook by an error, by using up its own memory
  limit, by a crash or by not ending within a minute and a half, that one fails, as every filter load would end there,
  and the probe is run again for the rest. Where the system ended it, for want of memory, or the time ran out on what
  came before, the one it was at is [in doubt](#in-doubt) and the rest has no answer. Where it was not started, all of
  it is in doubt.
- A look that waited - after a boot, an update or an install - is made by the script started anew once the waiting is
  over, by the Python that is in place then. After an update of OPNsense the whole firmware run is waited for, not its
  packages alone: base and kernel are replaced after them, and [an early look](#before-the-reboot-of-an-update) comes
  between. The hourly look gives either a minute to end, and then leaves it to the next hour.
- The record keeps it under `unlooked`: each part, or `""` for the whole look, with since when and why. The hourly look
  goes on until there is an answer. The system log says it with a warning when it begins and a notice an hour, one line
  for all that a look could not see, and with an error once after a day, a line for each part. OPNsense's status says
  nothing of it, since nothing is known to be wrong.
- A record that is missing, empty or damaged says nothing either: the hourly look then looks, and writes a new one.
- Where the record cannot be written, as on a full disk, an error in the log says so, and what failed is said as ever.
  No part goes off or comes back on by that look, since the plugin's code would still read the record of before; the
  hourly look goes on until the record can be written, and does it then. The record of before is taken away where
  nothing is to be off any more, so that no part stays off by it, and where it says that all is well, so that the
  hourly look does look.

### In doubt

What fails while something is away may fail for that alone: a library of PHP's or of a program's, OPNsense's own files,
a program that a fault of its own ended. It has no answer either, but not for ever. In doubt at every look for three
hours it has failed, and its part goes off; a look that finds an answer ends the doubt. Where OPNsense's configuration
cannot be read for three hours, what fails counts from then on. The record keeps since when under `doubts`. Memory, room
or time running short is no doubt, however long it lasts, since nothing was seen to fail: only the class or the hook PHP
is ended at each time is one.

### Before the reboot of an update

An update of OPNsense puts in its packages, then base and kernel, and mostly ends in a reboot. The first filter load
after that would still run a hook the packages broke. So the run of the update's hook looks as soon as pkg has ended, at
what the packages alone decide: OPNsense's classes, functions, actions and templates, its files under `/usr/local`, and
the firewall hook's dry run. A part that fails goes off by it. None comes back on by it, and where nothing fails it
changes nothing. The whole look follows once the rest of the run has ended, or is the boot's. A major upgrade puts its
packages in at the start of a boot, before OPNsense is up, and restarts at once: there the boot after it looks.

## A part that only warns

`"warn": true` in a part of `selfcheck.json` keeps the part on whatever its checks find: for one whose loss would
cost more than what the check found, and for one with nothing to switch off. A failed check of it is run twice, as
any other, and is then an error line in the system log, a line in OPNsense's status that says that nothing was
switched off, and an entry under `failing` in the record. One whose feature is not turned on is a warning in the
log alone. The hourly look goes on until its checks pass again, and the line in the status goes with that.

The plugin's code asks no safe mode for such a part, and `residue()` is not called for it. `switch(part, False)` is,
once its checks pass again, for a plugin that has something to start then; what it could not do stays under `due`
and is done by the next look, as for any part. A plugin whose every part only warns has no `safemode.py` and no
`<prefix>_selfcheck_off()`, and its README, its comments and its status say that nothing is switched off. A part
marked so after a release that switched it off is switched on again by the first look after the update.

## The safe mode in the code

A part's code reads the record and leaves the part out while it is off: in Python
`safemode.off('<part>')`, in the firewall hook `<prefix>_selfcheck_off('<part>')`, which reads
nothing where the dry run defines `<PREFIX>_SELFCHECK_RECORD` as `''`. A page asks `safemode.held('<part>')`,
which is also true while a part that is on again still has a step of its switch due: what the page would show as
in force is not there yet. It asks `safemode.late('<part>')` beside it, true while a switch is due, off or on
again, and then does not say that the part is off. Code that goes by what is in force asks `held()` too, such as
one that cuts the connections the part's rules block, or answers that a device is blocked. What `switch()` runs asks
`off()`, as the switch is due until it has ended. The hook keeps what it catches in
`$GLOBALS['<prefix>_selfcheck_error']`, for the dry run to fail on. The record is
`/var/db/<plugin>/selfcheck.json`: the last run, and under `off` each part with since when, by which checks,
on which OPNsense, and whether it was in use, under `failing` the same of each part that only warns, under `due`
each part whose switch was not done yet, with since when, under `in_use` whether each part's feature is
turned on, under `unlooked` what [could not be looked at](#what-could-not-be-looked-at), and under `doubts` since when
each check [in doubt](#in-doubt) is.

## What it does not

It does not repair: what breaks a check is OPNsense or the plugin changing, and what mends it is the next
update of one of them, which runs it again. There is no button to switch a part on while a check of its own
fails. It does not see behaviour: that is for the behaviour tests and the canary.
