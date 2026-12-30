# Working on this

Start here if you have an appliance in front of you, or if you want to work on a family nobody
here has hardware for. Both are possible and the second is less obvious. With neither, and a few
hours, start with [a small task](#small-tasks-for-a-first-contribution).

## The one thing to understand first

**A kernel module fits one kernel, and nothing refuses the wrong one.** The modules are C against
one kernel's headers, OPNsense ships no kernel sources, and a module built against a different
kernel in the same branch **loads without complaining** and then reads structures at the wrong
offsets. The loud refusal you would expect does not arrive.

So every module is stamped with the kernel it was built for (`uname -v`), and `install/verify.sh`
compares the stamp rather than probing. An appliance gets its module one of two ways:

- **From the signed module library, first.** Since 0.2.0-alpha.3, npuep, octep and fchemmc are built
  on GitHub for every kernel of OPNsense 26.7, from the driver sources of the newest release
  (`.github/workflows/kernel-modules.yml`), and the list is signed with the release key. An
  appliance takes the module of its own kernel only when the signature, the archive's digest, the
  digest of the driver sources installed on it and every stamp check
  (`src/opnsense/scripts/octep/fetch-prebuilt.py`).
- **Built on the appliance, otherwise** - and always while you work on a driver: by its own clang
  with every warning fatal, through `build.sh` or `install/kernel-follow.sh`, and loaded by hand.

If you change nothing else about how you work here, carry the stamp habit.

## With an appliance

    sh contrib/npuep/fetch-sources.sh        # pins kernel sources to the running kernel
    sh contrib/octep/build.sh                # or contrib/npuep/build.sh for ARMADA
    kldload ./octep.ko
    sh install/verify.sh

Then read [docs/families/octeon-tx-reference.md](docs/families/octeon-tx-reference.md) for the
bring-up order. The order matters more than it looks: the endpoint handshake gates the control
plane as well as the datapath, so a blank NetAgent window means "do the handshake", not
"NetAgent is broken".

After a change to octep's stop or detach, `sh contrib/octep/test-detach-refusal.sh` on a lab appliance
checks that nothing frees memory a receive servicer still uses, and `sh contrib/octep/test-stop-writes.sh`,
with frames arriving, that the coprocessor writes nothing into a ring once it is stopped. After a change
to npuep's module event handler, its IPsec interposition or reload.sh, `sh contrib/npuep/test-unload-refusal.sh`
on the lab XGS 136, with a tunnel up through a front port, checks that nothing unloads the driver once an
association points into it. After a change to how npuep makes a connection between its sweeps,
`sh contrib/npuep/test-fast-make.sh` on the lab XGS 136 counts what flow.fast_make made and the
table's churn, and checks that 0 leaves the making to the sweep; run it under both loads - a new
connection for each response, and connections kept open - each with 1 and 0 by turns, and read the
failed responses at the load's client, which the script cannot see.
RELEASING.md lists what else is checked before a release, and where.

**Console speeds differ by what is booted.** The host console is 38400 under the vendor firmware
and 115200 under OPNsense, on the same port. The coprocessor's own console is the host's third
UART at 115200.

## Without an appliance

More is possible here than the page count suggests. The vendor ships a fast-path binary per
family - ARMADA, OCTEON TX, OCTEON TX2 and TX2 98XX - and they carry **full symbols and DWARF**.
Most of what this project knows about the OCTEON TX control plane came out of one of those
rather than out of source. Two families have no hardware here and nobody has done that work.

See [docs/families/README.md](docs/families/README.md) for what material exists per family.

## Photographs of your own appliance

Photographs of an appliance's inside - its board from both sides, each chip with its markings readable,
its pin headers, its connectors and its labels - help most for a model no one here has. A photograph
stays its taker's: it carries your own notice, not the project's, under the licence the project's own
photographs have, CC BY 4.0 ([#1178](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1178)), and is
taken on the terms of any contribution, [below](#copyright-and-what-a-contribution-agrees-to).

1. The appliance switched off and unplugged before it is opened. Full resolution, straight from the
   camera; even light and no flash; the camera square to the board.
2. Each one, from your own copy, into `docs/images/hardware/<model>/` - `xgs116` for an XGS 116 - under a
   name that says what it shows, through `tools/blur-labels.py`:

       python3 tools/blur-labels.py IMG_0001.jpg docs/images/hardware/xgs116/board-top.jpg --pct --box 60,14,82,25

   Each `--box` - left, top, right, bottom, in percent of the picture - is pixelated: give one to every
   serial number, MAC address, barcode and QR code, which tell your appliance from another, and none to a
   chip's marking, a part number or the board's own number, which are the design's. What the camera wrote
   into the file, where it was taken among it, is left out, and the longer side becomes 1600 pixels, as
   in most photographs here; `--max 3000` keeps more where a marking would be lost.
3. Your own notice on all of them - a strip below each picture, never over it, and the same in the file:

       python3 tools/mark-images.py --owner "Your Name" --account your-github-login docs/images/hardware/xgs116

   The name is in ASCII, and your GitHub login will do for it. `--year` gives the year they were taken
   in, when it is not this one. If you would rather give them away altogether, `--cc0` writes CC0 1.0 in
   place of CC BY 4.0, and claims no copyright.
4. `python3 tools/images-index.py`, which lists them in [the image index](docs/images/README.md). A model
   with a page under `docs/hardware/` has each named on that page first: the index says what a picture
   shows in its page's words.
5. Open a pull request, and say in it what each one shows and which boxes it was given.
   `tools/mark-images.py --check`, which CI runs, takes your notice for a marked image.

Steps 2 and 3 need Pillow for Python. On Windows, `py -3` stands for `python3`.

## Small tasks for a first contribution

Some of the work here needs no appliance and no history of the project, and takes a few hours. An
issue of that kind carries the label
[`good first issue`](https://github.com/AbdelmonemAwad/os-xgs-npu/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22),
and GitHub lists them on [the repository's contribute page](https://github.com/AbdelmonemAwad/os-xgs-npu/contribute).
Each says which files it touches and which check or `tools/test-*.py` shows it done; where an issue
holds more than one task, a comment on it names the small one.

What they usually are:

- **A page read again.** The monthly *Pages due for review* issue carries the label while it is open.
  Any page outside `docs/guide/` - one at the top of `docs/`, a family's, an appliance's, a driver's, a
  measurement or a finding - is read against the tree as [docs/REVIEW.md](docs/REVIEW.md) says for its
  kind; then `tools/docs-index.py --stamp <page>` and `tools/docs-index.py`. A page under `docs/guide/`
  is read against the appliances as well, and stays with the developer.
- **A test for what runs off an appliance**, or a case an issue describes added to one: the
  script's own `tools/test-*.py`, with its own step in checks.yml.
- **A small fix to a tool** under `tools/`, or to a script whose fault an issue has already traced to
  its line.
- **A link or a header**: an outside link the monthly look found dead, or a file whose header
  `tools/check-headers.py` asks for.

To take one, say so on the issue, so that two people do not do the same work, and name the issue in
the pull request. The checks a page needs run on your own machine with Python 3 alone:

    python3 tools/docs-index.py --check
    python3 tools/check-doc-references.py .
    python3 tools/check-doc-links.py

None of these needs an appliance of your own. A change to something an appliance runs - a script
under `src/`, `install/install.sh`, a boot hook - is also run on the lab's appliances before it is
merged (step 3 of "How a pull request is reviewed", below); the developer runs it and posts what ran
on the pull request.

## Copyright, and what a contribution agrees to

The copyright in this repository is Abdelmonem Awad's - AUTHORS says so and every source file
carries the line - and the licence is BSD-2-Clause, in LICENSE. A licence is permission; it does not
move the copyright, and the copyright holder is the one who can change the licence later.

So that this stays so with more than one pair of hands, a contribution is taken on these terms,
and sending a pull request is agreeing to them:

- you wrote it, or have the right to give it;
- you give the copyright holder a perpetual, irrevocable, royalty-free right to use, change,
  relicense and distribute it, under this licence or any other, without owing you anything but
  the credit the licence already requires;
- you keep your own copyright and every right to use your own work elsewhere.

The reason is the licence itself. It can only be changed by whoever holds the copyright, and a
repository with ten contributors and no agreement has ten holders and cannot be relicensed
without all of them. `tools/add-copyright.py` puts the holder's line in every new source file and
the checks workflow refuses a file without one.

## House rules, and the reasons

- **Claim only what has been run.** A page here says what was measured, and says plainly what was
  not. "Should work" is not a state this project records.
- **Cite the function and the expression, then the file and line.** Line numbers move with every
  kernel update and every SDK drop; a function name and a literal expression do not. A document
  written on 2026-10-04 cited `pf.c:1871` correctly, and the appliance took a kernel update the
  same day that moved it to 1873 - the content was right and the number was not, and nothing about
  reading it would have said so. Write it as `pf_state_insert(), at LIST_INSERT_HEAD(&ih->states,
  s, entry) - sys/netpfil/pf/pf.c:1873 in stable/26.7 at 083dc7025377`, naming the tree, so the
  next reader can find it by the expression when the number has moved.
- **Withdraw a wrong claim in the same change that disproves it**, and keep the reasoning that
  led to it. Several pages carry a diagnosis that turned out wrong together with what withdrew
  it, because deleting the reasoning loses why anyone believed it.
- **No measurement is left out, and none waits.** Every figure that was taken goes into the page it
  bears on, or into [the appliance's measurements](docs/measurements/README.md), in the change
  that took it - the rows that do not fit the account being written as well as the ones that do:
  a build on the way to the merged one, one frame dropped in one rekey of nine, a tunnel that went
  down for a reason nobody looked for. A row taken on a build that turned out to be at fault is
  published as withdrawn, with why, and not dropped. The same goes for a page: it is written when
  the work is, not later. And where a figure bears on an issue, open or closed, a comment goes on
  that issue at the same time. The reason is one day's omissions, all found by being asked: a
  ten-hour run kept in a private directory, whose "64 downloads, every one cut" turned out on
  reading to be sixty and four; a day's rows held back for a page whose change was not merged;
  and a replay drop left out of the page of the very build it happened on. A measurement nobody
  else can read cannot be checked, and the ones left out are the ones that did not fit.
- **A page says when it was last read.** Every page under `docs/` opens with
  `<!-- reviewed: YYYY-MM-DD -->`; a new page gets the day it was written, and a page read against the
  tree and found right gets today with `tools/docs-index.py --stamp <page>`. Then run
  `tools/docs-index.py` and commit the `docs/INDEX.md` it writes - CI holds the catalogue to the
  pages, and [docs/REVIEW.md](docs/REVIEW.md) says how often each kind of page is read again.
- **A null reading is not a result until the instrument is proven.** Two separate measurements
  here were nearly recorded from tools that had silently failed. Grep for something you know is
  present alongside whatever you are looking for.
- **Never read BAR1 entry 15.** It is the GICD window and reading it hangs the appliance hard.
- **Never re-arm the endpoint handshake.** It runs once per coprocessor boot.
- **Do not sweep unknown message sub-codes at a live service.** A cleanly rejected input is
  evidence about that input and nothing else; a sweep here took a service down permanently.

## House style

The code is written the same way in every file, and that is kept on purpose: it makes the code
easier to read here, and it marks every copy as this project's work, whoever made the copy. These
are the rules the tree already follows. Old code is not rewritten to them; new code follows them. A
CI check that holds new code to them follows in a later release; until then the review reads for
them.

- **New names carry the project's prefix.** Every function another file can call starts with its
  driver's name: `octep_` in contrib/octep (`octep_nwa_port_link()`), `npu` and its part in
  contrib/npuep (`npugiu_port_link()`, `npuflow_tcp_seg()`), `fchemmc_` in contrib/fchemmc. The
  plugin's hooks start with `xgs_` (`xgs_configure()` in `src/etc/inc/plugins.inc.d/xgs.inc`), its
  pages, models and API live under `OPNsense\XGS`, and every file it puts under `src/etc` carries
  `xgs` or the name of its part in its own (`rc.syshook.d/early/31-xgs-mgmt-link`, `08-octep`). A
  plugin does the same with its own name: os-fanctl's `scripts/fanctl/` and `OPNsense\FanCtl`. A
  static helper that never leaves its file is not held to it.
- **A log line starts with the component's name.** In a driver `device_printf()` does it
  (`octep0: barmap not written yet (version all ones)`), and a line with no device behind it writes
  the name itself (`printf("npuep: assembly '%s' is not in the table; ...")`). A script or hook
  logs under its own tag (`/usr/bin/logger -t xgs-carp ...` in `rc.syshook.d/carp/20-xgs-flows`),
  and the plugin's PHP starts its line with `xgs: ` (`syslog(LOG_ERR, 'xgs: ...')` in `xgs.inc`).
  So one grep for the name finds every line a part of the project wrote.
- **A comment says why, and a number says where it came from.** The code says what it does; a
  comment says why it is so, and what it replaced. A value chosen from a measurement names the page
  under `docs/measurements/` that took it, with the date and the figure: the comment above
  `npugiu_rx_msix` in contrib/npuep/npugiu.c follows its default back to
  docs/measurements/rx-msix-136-2026-10-20.md - 948 Mbit/s into the host on the doorbells against
  270 on a 10 ms poll alone. The page goes in with the change. A number nobody can trace is one
  nobody can change safely.
- **Every source file keeps its header**, in the file's own comment style, as at the top of
  contrib/octep/octep.c: its SPDX line, `SPDX-License-Identifier: BSD-2-Clause`; its copyright line,
  `Copyright (c) 2026 Abdelmonem Awad`; and its origin lines, `Origin: os-xgs-npu
  (https://github.com/AbdelmonemAwad/os-xgs-npu).` followed by what they bind: every copy of the
  file and every work made from it or from any part of it, an automated system's output with the
  file as its input included, keeps these lines and the BSD-2-Clause licence text, as the licence's
  first condition requires (the whole text is ORIGIN_TEXT in tools/check-headers.py). Once a new file
  is added to git, `python3 tools/check-headers.py . --origin --write` writes all three into it, and
  without `--write` checks every file. CI asks for all three on every change here, the origin lines
  since 2026-12-18, when they were made stricter; a file with only the lines of 2026-12-02 is named
  until `--write` puts the present ones in their place. plugin-headers.yml asks every plugin for
  them too.
- **What is never removed**, by a change here or from a copy anywhere: a file's header lines;
  LICENSE, NOTICE and AUTHORS; the notice at the top of README.md; and the credit line at the foot
  of every page the plugin adds (`views/OPNsense/XGS/credit.volt`). The licence asks for the notice,
  its two conditions and its disclaimer to stay with every copy and every work made from it or from
  any part of it, and NOTICE says why. A pull request that drops any of them is not merged.

## Style guides, and the tools that hold the code to them

Each language here is written to a published guide, with the differences below, and CI holds it there:
`tools/check-style.py`, the `style` job of checks.yml. The tools are free software, each pinned to one
version, so that a new release of one cannot turn main red on a day nothing here changed.
[docs/style.md](docs/style.md) records what each found in the tree on the day the check began, and why
each rule was chosen.

| language | guide | tool | where this project differs |
|---|---|---|---|
| C: the drivers under contrib/, tools/*.c | FreeBSD [style(9)](https://man.freebsd.org/cgi/man.cgi?query=style&sektion=9) | `tools/build/checkstyle9.pl`, FreeBSD's own and the checker style(9) names, fetched from freebsd-src at a pinned commit | a line may run to 120 columns, not 80, and further when it holds a message, which style(9) says is not broken up; a brace that is not needed may be left out, as style(9) allows |
| Python | [PEP 8](https://peps.python.org/pep-0008/) | ruff, its pycodestyle rules (E, W); pyflakes as well, in the syntax job | no line-length limit, as OPNsense's own `make style-python` has none (`--ignore=E501`); the header's `#-` line |
| POSIX sh: every script and hook | the POSIX Shell Command Language as FreeBSD's `sh` runs it, to [ShellCheck's rules](https://www.shellcheck.net/wiki/) | ShellCheck, `-s sh` | `: ${VAR:=default}`, the idiom of FreeBSD's rc scripts (SC2223); a PHP or awk program in single quotes (SC2016) |
| PHP | [PSR-12](https://www.php-fig.org/psr/psr-12/), as OPNsense's core holds its own (core's `ruleset.xml`) | PHP_CodeSniffer | names OPNsense's framework sets - a migration class `M1_2_0`, an authenticator's `_authenticate()` - and a script under `scripts/` or `tools/selfcheck/` that declares its functions and runs, as core's do |
| JavaScript | [ESLint's recommended rules](https://eslint.org/docs/latest/rules/) | ESLint, and @stylistic for the layout | four spaces and `'` in the widgets and the relay, two spaces and `"` on the site, each as it was written; an unused `catch (e)` |
| YAML | [yamllint's default rules](https://yamllint.readthedocs.io/en/stable/rules.html) | yamllint | `[ main ]` with its spaces, `on:`, no `---`; the configd templates are Jinja, not YAML |
| Volt | none is published, and no free tool reads Volt | the check's own lines; ESLint's recommended rules for the scripts in it | - : four spaces, no tab, no trailing space, a newline at the end; Volt's own part of a script is left blank |

**Two levels.** Old code is not rewritten to a style, for the reason House style gives - and a driver
re-laid for its layout is a driver to build and run on an appliance again, with its citations in docs/
moved. So every file is held, on every push, to each rule of its guide that the whole tree already meets:
most of them. A rule the tree does not yet meet everywhere - check-style.py's TRANSITIONAL list, each with
its count on the day it was written - is held on every line a pull request adds or alters. What is new is
written to the guide in full, and the rest comes to it as it is touched; a rule whose count reaches nought
leaves the list and is held on the whole tree.

**An exception is rare, and marked where it is**, with why, so that review reads it and a grep finds it:
the tool's own marker - `# noqa: E741`, `// phpcs:ignore Sniff.Name -- why`,
`# shellcheck disable=SC2046`, `# yamllint disable-line rule:line-length`,
`// eslint-disable-next-line rule` - and in C and Volt, which have none, `style-exception: <why>` in a
comment on the line or the line above it. `python3 tools/check-style.py --exceptions` lists every one.

Before a pull request, with the tools installed as the style job installs them, and CHECKSTYLE9, PHPCS
and ESLINT_DIR naming where:

    python3 tools/check-style.py --changed origin/main

A finding names the file, the line, the tool's rule and what it means; the rule's name is what to search
for in the tool's own documentation.

## What CI does and does not do

It parses Python and shell, refuses Arabic written straight into code, holds each language to its
style guide (Style guides, above), refuses a real MAC or serial number in a document, checks that
the derived datapath constants still agree with the documentation, checks that what the documents
point at still exists - every repository path, every `dev.<driver>.0.*` sysctl and every driver
constant they name - and checks that `docs/INDEX.md` lists every page with the date at its top.
Once a month a separate workflow keeps one issue open with the pages whose review is due.

One check it cannot run is the one for citations into somebody else's source - the
`giu_nic.c:1714` form, of which this repository now has more than twenty. CI has no vendor tree. Whoever holds one
should run it after unpacking a different SDK drop, because a new release renumbers every line of
every file while every citation here goes on reading perfectly plausibly:

    python3 tools/check-doc-references.py . --vendor path/to/the/unpacked/sources

The project's repositories are written once, in [family.json](family.json), and the appliance models
once, in `scripts/xgs/models.py` and `tools/devices-table.py`, which write `website/data/devices.json`.
`tools/check-family.py` holds every list here that names them to those two: a new plugin goes into
family.json first, and the check then names each list it has to join - the Plugins tab, the problem
reporter's parts, the relay, About, the forms tables, the site. A plugin's own checks.yml can call
`.github/workflows/plugin-family-check.yml`, which holds the models its issue forms and tables name
to os-xgs-npu's main, and its repository to family.json there. This repository's checks run each
plugin's job as its checks.yml writes it, so a change to the models that would break a plugin fails
here first. Every plugin's checks.yml also calls `.github/workflows/plugin-headers.yml`: each source
file it tracks opens with its SPDX line, its author's copyright line, "Copyright (c) 2026 Abdelmonem
Awad", and its origin lines, in its own comment style (`tools/check-headers.py --origin`; with
`--write` it puts most right).
What every image carries is family.json's `image` list: the image builder's page on the
site names those, and the checks hold the list to xgs-image-builder's `components.list`.

A pull request that adds a dependency, or moves one to another version - an Action a workflow uses, a
package the site is built with - is read by GitHub's dependency review in the `dependencies` check: a
known vulnerability of any severity, or a licence off the list, fails it. The list, and how soon a
finding is fixed: [docs/dependency-policy.md](docs/dependency-policy.md).

It does **not** compile the drivers - they cannot be built on a Linux runner. A pull request that
changes one has a check of its own, `.github/workflows/driver-build.yml`: it builds the three drivers
from the pull request in a FreeBSD VM, every warning fatal, for the newest OPNsense kernel the module
library holds, and asks whether that kernel would load them (`tools/module-symbols.sh`) - a driver that
uses a symbol of a module it does not declare builds without a word, and an appliance then starts
without one front port. A green tick still says nothing about whether the coprocessor is written to
correctly. `.github/workflows/reproduce.yml` compiles them as well, but only to make a published build
again and compare it byte for byte ([docs/reproducible-build.md](docs/reproducible-build.md)): on a pull
request that changes the build recipe, every week, and at every publication. None of the three can check
a claim about behaviour. A page saying a module is never loaded, beside a boot hook that loads it, is a defect no
name check finds; that one is caught by opening the code the sentence is about, and it is the reason
a change to a driver should come with a pass over the pages that describe it.

A change comes with the test that shows it works: a `tools/test-*.py` for what runs off an
appliance, with its own step in checks.yml - which runs only the tests it names, and
`python3 tools/run-tests.py --orphans` fails a pull request whose new test has none - on every pull
request, and for a driver a lab script under `contrib/` - `contrib/octep/test-detach-refusal.sh`, say -
run on an appliance before the merge. `make check` (GNU make; `gmake check` on FreeBSD) runs every one
of those steps on your own machine as the runner does, and the coverage job measures which Python
statements and branches they reach, with a floor the total may not fall under:
[docs/testing.md](docs/testing.md). A plugin that relies on how OPNsense behaves - which way a
counter counts, what a pf table holds - carries a behaviour test for it, run on an appliance by
`tools/behaviour/run.py`: [docs/behaviour-tests.md](docs/behaviour-tests.md). A fix's test names it
in a line `Regression tests for: #N` (a comment in a `.sh` or `.mjs` file), and
`tools/regression-share.py` counts those lines into
[docs/regression-tests.md](docs/regression-tests.md); a fix that cannot have such a test off an
appliance says why in `tools/regression-fixes.json`.

## How a pull request is reviewed

From the day it is opened, in this order:

1. **Checks.** Until your first pull request here is merged, the checks on it wait for the developer
   to let them run. A red one says in its log what failed.
2. **Reading.** The change is read against the code it touches and the pages that describe that
   code. Questions go on the pull request.
3. **A run on the lab's appliances**, as a user meets it: the change installed, the appliance
   restarted, then `install/verify.sh` and the pages the change shows. The lab has an XGS 136 and two
   XGS 3300s. For a model it does not have, that run shows nothing changed on these, and your run
   shows the change works on yours. Both must be of the commit that is merged: a push after them
   means another. What ran is posted on the pull request, figures included. A change to the connection
   path is soaked there as well, for 30 minutes, and the soak's line goes into the pull request's body
   (RELEASING.md, "What keeps a fault from coming back"); its check stays red until then.
4. **Merge**, by hand, once every check is green: squashed into one commit, whose subject becomes its
   line in CHANGELOG.md and may be reworded to read as one. You stay the commit's author.
5. **Release.** The change reaches appliances with the next release. An issue it fixes stays open
   until its reporter says the fix works.

A pull request is not merged while it holds a claim nobody has run; an address, a MAC address or a
serial number; or anything of the vendor's closed software - its code, or the names of its files and
functions: say what it does instead. Open-source code, the vendor's included, is cited by name.

**Arabic.** Every string a page shows has its Arabic in
[opnsense-arabic](https://github.com/AbdelmonemAwad/opnsense-arabic)'s catalogue. If you do not write
Arabic, leave it out: a change that adds or changes a menu entry, a form's label or help, or a whole
new page is merged without it, the string shows in English until its Arabic follows, and the checks
list every string still waiting. The same holds in every plugin.

## Labels, and waiting for an answer

An issue opened from a form is labelled with the model it names, and a pull request with what it
changes ([.github/workflows/labels.yml](.github/workflows/labels.yml)) - one from a fork by hand, as
GitHub gives a fork's pull request no token here that may label it. When an issue waits on an
answer from you, it carries the label `waiting for reply`: a week without one brings a single reminder,
and nothing is ever closed for it ([tools/reminder.py](tools/reminder.py)). The other way round, an
issue you open or comment on, or a report you write by hand in your appliance's problem reporter,
carries `unanswered` until the developer replies, and `answered` from then on; if thirty minutes pass first, a single automated note says the developer is not available
at the moment and will reply as soon as possible ([tools/answered.py](tools/answered.py)). Every
message the project's bot writes ends by saying it is automated.

## Conduct, and vulnerabilities

Everyone here is held to the [Code of Conduct](CODE_OF_CONDUCT.md). A vulnerability goes to the
address in [SECURITY.md](SECURITY.md), not into an issue. A problem, a measurement or an idea goes
into an issue through its form, a question into
[Discussions](https://github.com/AbdelmonemAwad/os-xgs-npu/discussions), and a pull request through
its template. Your first report from the appliance or measurement form, first problem solved or first
pull request merged is answered once by the project's bot with a thank-you
([tools/thanks.py](tools/thanks.py)).
