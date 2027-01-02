# Releasing

A release is what an appliance is updated to: the Updates page offers the newest one, and nothing
else. So a release is made on purpose - never by a push - and how soon depends on what waits.

## When

| what waits | when it is released |
|---|---|
| **a fix** - something that was broken on an appliance and is not any more | **as soon as it is merged and checked on the appliance it was broken on**: a fix waits for nothing else |
| **improvements and additions** | **gathered**, and released together once ten are waiting or the oldest has waited thirty days - whichever comes first |
| **documentation only** | with the next release of either kind; it changes nothing on an appliance |

A daily workflow (`.github/workflows/release-due.yml`) keeps one issue open, *A release is due*,
whenever either rule says so, and closes it when a release has taken what was waiting - so neither a
fix nor a batch is forgotten.

## The number

`MAJOR.MINOR.PATCH`, with `-alpha.N` while the project was in alpha and `-beta.N` since `1.0.0-beta.1` - and
the steps kept small (since 2026-10-18), so the numbers are not used up quickly:

| what is released | how the number moves | example |
|---|---|---|
| **a small update** - a fix, or one small improvement | a fourth part is added or raised | `1.0.0-beta.1`, then `1.0.0-beta.1.1`, `1.0.0-beta.1.2` |
| **a gathered release** - improvements and additions together | the beta number is raised, the fourth part dropped | `1.0.0-beta.2` |
| **a stage** - a step in what the project is | the minor number is raised and the count starts again | `0.1.0-alpha.15.2`, then `0.2.0-alpha.1` |
| **from alpha to stable** | in stages - beta, then stable - each reached on how stable the releases have been, the hardware covered and the problems still open | `1.0.0-beta.1`, `1.0.0-beta.2`, then `1.0.0` |

~~a fix release raises the last number: `0.1.0-alpha.1`, then `0.1.0-alpha.2`; a gathered release
raises the minor number and starts the count again: `0.2.0-alpha.1`~~ - the steps above replace these
two. Every number is valid semantic versioning and sorts as it should - `alpha.1` before `alpha.1.1`
before `alpha.2` - and the changelog, the installer, the Updates page and the release badge take it as
it is.

- the release is named by its number and nothing else, and ~~while it carries `-alpha` it is
  published as a pre-release~~ it is published as the latest release - the `-alpha` or `-beta` in the
  number is what says so. A pre-release is never GitHub's latest, so the repository's page showed only its
  tags (2026-10-18).

The project goes from alpha to beta - `1.0.0-beta.1` - and then to the stable `1.0.0`. Each step is taken
on what the project shows - how stable its releases have been, how much of the hardware it covers, and
the problems still open. The work-in-progress notice was lifted on 2026-10-18: the main part of the work
is done, and the number stays beta until those three say it can move on.

## How

1. Make sure every change since the last release is merged and its checks passed, and that no
   dependency finding holds the release back: an alert on the Security tab of critical or high
   severity, one open longer than its severity's time, or one dismissed, that
   [docs/advisories.md](docs/advisories.md) does not record
   ([docs/dependency-policy.md](docs/dependency-policy.md#before-a-release)).
2. On a branch: `python3 tools/changelog.py --release 0.1.0-alpha.1.1` - this moves what the commits
   since the last tag say into a section of its own, dated today, under the right headings. Read it,
   and correct a line that says less than the change did. Below what it wrote, it names each line a
   later change of the same release may have made untrue - one that says it fixes the same issue, or
   names it - so that line is read against that change. Above its headings the section says what an
   owner meets in taking the release, and every release's section says that an appliance on
   0.1.0-alpha.14 or earlier takes it once with the updater from before, which checks no signature,
   and that the updater it installs takes only signed releases from then on
   ([docs/guide/updating.md](docs/guide/updating.md)). The updater from before takes no update lock,
   so that one update leaves none held: the lock devd and cron kept after one update
   ([#1112](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1112)) was handed on by the updater of a
   build of 2026-11-06 with [#1056](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1056) and
   without [#1102](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1102), which no release carries.
3. On the same branch: the release's picture, drawn from its figures ([below](#the-releases-picture)).
4. Open a pull request titled `Release 0.1.0-alpha.1.1` with `CHANGELOG.md`, the picture and nothing else.
5. Merge it once its checks pass - `dependencies` among them, which on this pull request reads the
   repository's Dependabot alerts and fails while one holds the release back. On that push the
   release workflow (`.github/workflows/release.yml`) finds a version in `CHANGELOG.md` that has no
   tag yet, makes the release's software bill of materials and checks it
   ([below](#the-bill-of-materials)), tags the merge commit `v0.1.0-alpha.1.1` and makes the release a
   draft, with the picture and that version's section as its notes and the bill as its first file.
6. It is signed and published. The release workflow starts the project's private signing repository,
   `AbdelmonemAwad/os-xgs-npu-release-signing`, as soon as the draft is made - given
   `SIGNING_DISPATCH_TOKEN` here, a fine-grained token with Actions read and write on that repository
   alone; without it, that repository's own look every six hours finds the draft. A start that fails
   fails the release run, red, and the draft waits for that look; the release workflow run by hand with
   `sign` set to the tag starts the signing again, and nothing else (2026-11-07: v0.1.0-alpha.15's start
   failed - the token could not see the signing repository - and the run said success). It signs the release,
   adds the three files below to the draft and then publishes it, marked the latest: this repository's
   releases are immutable, and a published one takes no file more, so a release is signed before it is
   published or never (v0.1.0-alpha.14, published before, could not be). A release whose signing fails
   stays a draft, which no appliance and no visitor sees. The key and the token that puts the files up
   and publishes are that repository's secrets, set from the project's signing tool; the signature is
   checked there with the public keys `main` holds before anything goes up, and what goes up is read
   back and compared. A release can be signed on a private machine instead, with the same tool; this
   repository's CI never signs. Once the release is published, `.github/workflows/released.yml` does
   what follows it: the site built again, the issues it fixes told, "A release is due" closed,
   the ready-made images started, Software Heritage asked to save the repository. The three files:
   - `os-xgs-npu-<tag>.tar.gz`: `git archive --format=tar.gz --prefix=os-xgs-npu-<tag>/ <tag>`, made from
     a clone whose tag is the commit GitHub's own tag names (`git ls-remote origin refs/tags/<tag>`);
   - `release.json`: the manifest - `format` 1, `repository`, `tag`, `commit` (40 hex digits), `date`
     (the commit's, `git log -1 --format=%cI <tag>`), `archive` (that file's name), `sha256` and `size`
     (its bytes);
   - `release.json.sig`: the manifest's Ed25519 signature,
     `openssl pkeyutl -sign -inkey <key> -rawin -in release.json -out release.json.sig`.

   `gh release upload <tag> <the three files>` puts them up on the draft, and `gh release edit <tag>
   --draft=false --latest` publishes it. The public keys an appliance accepts are
   in `src/opnsense/scripts/xgs/release-keys/`, each named by the start of its fingerprint (the SHA-256
   of the key's DER form): `13ed7f86a4a7669bdaee666d01894443e151da4051c1f500cb6406d7888fd33b` since
   2026-11-07.

   Anyone can make a release's archive again and compare it with its `release.json`:
   `python3 tools/reproduce.py release <tag>` fetches the tag, runs the same `git archive`, writes
   `release.json` again and checks its signature, and `.github/workflows/reproduce.yml` does it at
   every publication and every week. Each kernel's set of the module library can be built again the
   same way with `tools/build-module-set.sh`, which packs it in a fixed form - ustar, root:wheel,
   every member's time the release commit's, a fixed order, `gzip -n` - though kernel-modules.yml does
   not use it yet; [docs/reproducible-build.md](docs/reproducible-build.md) says how, and what holds.

The Updates page on every appliance offers it from then on - once it is signed: an appliance whose
`update.py` checks the signature (from the release after 0.1.0-alpha.14 on) does not offer a release
until its three files are up, and installs only the archive its signed manifest names
([update.py](src/opnsense/scripts/xgs/update.py), SIGNED RELEASES). A new key is added the same way a
fix is: in a release signed with a key the appliances already hold. The key, its passphrase and the
tokens named here - where each is kept, when it is replaced, and what is done if one may have been
exposed - are in [docs/secrets.md](docs/secrets.md).

Each issue a pull request in the release says it fixes is told so, once, with a link to the release
([tools/release-notice.py](tools/release-notice.py), run by `released.yml` once it is published). A pull request says it
in a line of its own, `Fix for #N` - several as `Fix for #N, #M` - which GitHub does not take as an
order to close, so the issue stays open until its reporter says the fix works; GitHub's `Fixes #N` is
heard too, and closes it on merge. An issue only mentioned in passing is not told.

## The release's picture

The notes of every release open with a moving picture: what the release brings and how it held before it went out, in
six figures, or in three where the release is small. 1.0.0-beta.2's is
[docs/images/releases/1.0.0-beta.2/](docs/images/releases/1.0.0-beta.2/).

1. Take the figures from the pages in [docs/measurements](docs/measurements/README.md) that the changes of the release
   brought: nothing that was not measured, and the release before beside it, in grey, where the change is one of speed
   or of time.
2. Write them into `docs/images/releases/<version>/figures.json`. What each kind of figure holds is at the head of
   [tools/release-picture.py](tools/release-picture.py), and the release before's file is one to start from.
3. `python3 tools/release-picture.py <version>` draws it in five forms: light and dark, wide and narrow for a phone, as
   SVG, and `light.png` for a mail program. It needs Pillow, and Chrome, Chromium or Edge. Look at each of them.
4. `python3 tools/images-index.py` puts it into [the index of the images](docs/images/README.md).

The release workflow puts it on top of the notes, and the ready-made images' release of the same version shows it too.
`python3 tools/release-picture.py --check`, one of the checks of every pull request, names a version of `CHANGELOG.md`
without a picture, and a picture that is not drawn from its figures as they stand.

## The bill of materials

Since release.yml makes one (2026-12-11), every release carries its software bill of materials,
`os-xgs-npu-<tag>.spdx.json`, in SPDX 2.3's JSON form; a release before that carries none. It is made from
what the release holds - `git archive` of the commit the tag goes on, the tree the signing repository
archives - and not from a checkout, by [tools/sbom.py](tools/sbom.py), with nothing but Python's standard
library. It lists:

- every file of the release's archive, with its SHA-1 and SHA-256, the licence identifier its header
  names and every copyright line of its header - a file adapted from another project carries that
  project's line too, as `contrib/fchemmc/fchemmc.c` carries FreeBSD's;
- the plugin: the files `install/install.sh` copies from `src/` to `/usr/local`;
- each kernel module - `npuep.ko`, `octep.ko`, `fchemmc.ko` - with the files it is built from and their
  digest, the one the module library records for every archive and `fetch-prebuilt.py` checks on the
  appliance;
- every compiled file the archive carries - today the switch tool, `contrib/mvsw/mvsw`, an AArch64
  executable - with the source of the same name beside it;
- what the release relies on and was last verified against, as `compat.json` records it: OPNsense, which
  the plugin depends on, and the sources of the kernel the modules are built against;
- the prebuilt modules of the newest published module library that are built from the same driver
  sources, each archive with the SHA-256 the library's signed list gives it - only when that list's
  signature verifies with a key in `src/opnsense/scripts/xgs/release-keys/`. A release that changes the
  drivers has none yet: its modules are built once it is published, into the next library.

release.yml makes the bill before anything is tagged, reads it back against the archive
(`tools/sbom.py check <bill> --ref <commit>`), and puts it up with the draft, so it is published with the
release: one of the files GitHub's own attestation of the release names with their SHA-256, as
`gh release verify <tag>` lists them, beside the three signed ones. A release whose bill cannot be made is
not tagged. Every pull request makes one from its own tree
and reads it back the same way (checks.yml, *The software bill of materials*), and `tools/test-sbom.py` holds
the tool to what a bill names and to refusing one with any one thing wrong. Anyone can check a release's
bill the same way:

    gh release verify-asset <tag> os-xgs-npu-<tag>.spdx.json -R AbdelmonemAwad/os-xgs-npu
    python3 tools/sbom.py check os-xgs-npu-<tag>.spdx.json --archive os-xgs-npu-<tag>.tar.gz

Tried on 2026-12-11 against 0.2.0-alpha.3.1, before any release carried one: the bill made from its tag
listed the 268 files of its published archive - the archive whose SHA-256 GitHub's attestation of the
release names - each with the digests of its bytes there, and no other; the module library
modules-20261207T161205Z's list verified with the release key, and the bill named its ten archives, all
built from that release's driver sources; and the bill made on Windows and on Linux, with
`SOURCE_DATE_EPOCH` set, was the same byte for byte.

What it does not do yet, each a change only the developer can make:

- **The release key does not sign the bill.** release.json does not name it, so GitHub's attestation of
  the release alone vouches for it. Naming it there - its name and SHA-256 - is a change to the signing
  repository's `sign.sh`. An appliance would read such a manifest as before: `update.py` checks the fields
  it needs (`signed_manifest()`) and passes over any other.
- **A module library carries no bill of its own.** `tools/sbom.py modules --library modules.json --built
  built --out modules.spdx.json` makes one from the library's list and archives, each archive with every
  file in it and the kernel it was built for, and `tools/sbom.py check modules.spdx.json --built built`
  reads it back. kernel-modules.yml does not run it, and the signing repository refuses a library whose
  draft holds a file its list does not name: putting it up takes a step in kernel-modules.yml's publish
  job and that file let through in `sign.sh`.

## What keeps a fault from coming back

A fault found once is given a check that would have caught it, where it can be caught earliest:

- **In every pull request (checks.yml):** among the tests, `tools/test-verify.py` holds verify.sh's
  summary to naming what failed - it told an XGS 3100 with twelve working ports that it had none (issue
  957) - and `tools/test-assign-mgmt.py` holds the first boot to giving MGMT back after a factory reset
  (the same issue). A step refuses any snprintf return added to an offset unchecked, and CodeQL reads
  the drivers' C as well as the rest; a pull request that brings a new security alert of high severity
  or above, or a new error, cannot be merged (the ruleset *CodeQL merge protection*, since 2026-11-01).
- **In every build of a driver:** every warning is fatal, and what may refuse to free memory a receive
  servicer still uses - octep's stop, its quiesce, its removal of the interfaces - carries
  `__result_use_check`, so a caller that drops the refusal does not build.
- **On the lab, before a release that changes a driver - first on the second XGS 3300 (vendor version
  22), then on the XGS 136 (vendor version 21):** `sh install/verify.sh` on each family, and after any
  change to octep's stop or detach,
  `sh contrib/octep/test-detach-refusal.sh`, which holds a ring the way a stuck servicer would and
  checks that everything that would free under it refuses, then `sh contrib/octep/test-stop-writes.sh`
  with frames arriving at a front port, which stops the datapath and checks that the coprocessor writes
  nothing into a ring once it is stopped (issue 962) - the front ports stay down until a restart.
  After any change to npuep's module event handler, its IPsec interposition or reload.sh, on the lab
  XGS 136 with a tunnel up through a front port, `sh contrib/npuep/test-unload-refusal.sh`, which asks
  kldunload and reload.sh to take the driver away and checks that both refuse and change nothing
  (issue 1230). The first XGS 3300 (vendor version 23) is on the vendor's system and out of these
  tests.
- **In every pull request, too:** `tools/test-unload-guard.py` holds npuep and octep to a module event
  handler that refuses kldunload once an IPsec association's transform points into the module, and
  npuep's reload.sh to asking before it unloads anything (pull request 830, issue 1230).
- **On a change to the connection path, before the merge:** either driver's connection table and its
  closing check (`contrib/npuep/npuflow.c`, `contrib/octep/octep_dp.c`), where each driver asks pf
  whether a connection may go to hardware (`contrib/npuep/npupf.c`, `contrib/octep/octep_pf.c`), the
  lines of `contrib/octep/octep.h` that name the connection table or the closing check, and the ARMADA
  front ports' rings (`contrib/npuep/npugiu.c`) are soaked on a lab appliance of each family the change
  touches: 30 minutes or more of connections opened and closed without a pause - hundreds of thousands
  of them - beside connections that live a few seconds, long enough to be made in hardware and closed
  there, and long-lived streams, read every minute for the closings the driver refused, a front port
  that stops receiving, how full the connection table is, the coprocessor's memory and the appliance's
  health. A soak that leaves the connection table nearly empty says nothing of it and is not a pass.
  The test machine's adapters are checked first, five minutes each at line rate, and again after the
  soak, so a fault of the bench is not taken for the appliance's. The soak ends with one line, `Soak record: PASS - XGS 136
  (...), 30 min, ... connections, ...`, which goes into the pull request's body, and
  `tools/check-soak-record.py` refuses a pull request that changes these files without one, or with one
  that failed. A fix for issue 679 passed every check and every short lab point, and refused ordinary
  FINs only under a long load: 312,782 refused against 17,411 passed in a two-hour run. On an OCTEON TX
  appliance the line can also give the frames the datapath received in the soak and the receive-ring
  stalls the driver's watchdog counted in them (`dev.octep.0.dp.rx_done` and `dev.octep.0.dp.rxwd_stalls`,
  the last reading less the first), with the stalls per million frames and the frames per stall - for
  the soak of 2026-12-02 06:05 UTC on the second XGS 3300, `209,406,932 frames received, 508
  receive-ring stalls (2.43 per million frames, one in 412,218 frames)` - so that a release can be read
  against the soaks before it. The check reads that part and refuses one it cannot read or whose
  figures do not agree; it judges no rate yet: most stalls came from a line on the console until
  2026-12-28 (issue 1380), and what causes the few that are left is not known.

## The plugins

Each plugin lives in its own repository and is released there, from an annotated tag its release.yml
builds the package from. When what an appliance installs from a plugin - its `src/`, `pkg/`,
`install/` or Makefile - changes on main, the pull request for its next release opens by itself:
PLUGIN_VERSION up by one, a first changelog block in pkg-descr from the changes' titles, the plugin's
checks started on it ([.github/workflows/plugin-release-pr.yml](.github/workflows/plugin-release-pr.yml),
called by each plugin's release-pr.yml). Since 2026-12-01 each job of that run is also set on the pull
request's commit as a commit status of the job's name, which is what its required checks read: a run
the workflow dispatches never counts toward them, and the pull_request run of a pull request the
workflow's own token opened waits for a person's approval, so until then each release pull request
waited for a person to push to its branch. Its text is a first draft: putting it right, merging, and the
tag stay with a person. A change to a plugin's README or pages alone makes no release.

A plugin's release is signed as this repository's is, since 2026-11-07 (os-netreport's pull request
43, then the other ten). Its `self-update.py` installs a release only as signed, with the public keys
installed beside it from the plugin's own `release-keys/`, the same key as here. Pushing the annotated
tag starts the plugin's release.yml, which builds the package, makes the release a **draft** with it,
and starts the signing repository, given `SIGNING_DISPATCH_TOKEN` in the plugin's repository too. That
repository adds `<plugin>-<tag>.tar.gz`, `release.json` and `release.json.sig`, and publishes the
release. The two plugins with no package - opnsense-arabic and opnsense-rtl - have a release.yml that
makes the draft from the tag and starts the signing, and nothing else. A plugin's release is never made
by hand with `gh release create`: published unsigned, it can take no file more, and no appliance takes
it. The signing repository's `RELEASE_TOKEN` reaches every plugin's repository; a run for one it does
not reach fails, by name, since GitHub would not show it that repository's drafts. Measured on the
first XGS 3300: [the plugins' signed releases](docs/measurements/signed-plugin-releases-2026-11-07.md).

What a plugin relies on in OPNsense - the files and paths under `/usr/local`, the classes and methods
it uses or extends, the configd actions it calls, its hooks, the templates it reloads, the captive
portal's columns, Suricata's and ipfw's paths - is written in its `contract.json`, at its repository's
root, since 2026-12-01. `tools/contract-scan.py` writes a first one from the plugin's source, which is
read and put right by hand; `tools/contract-check.py` reads every entry against opnsense/core and
opnsense/plugins at a release's tag, and has PHP load the plugin's classes against them. A plugin's own
checks call [.github/workflows/plugin-contract.yml](.github/workflows/plugin-contract.yml) against the
release `compat.json` records, never a newer one, so that no OPNsense release turns a plugin's main red
by itself; when a newer release comes out, `upstream.yml` reads every plugin's contract against it and
the issue it raises says, a line a plugin, what no longer holds. This repository has its own
`contract.json` as well, for its pages, hooks and models, which its checks read and `upstream.yml` reads
with the plugins'. PHP is 8.5 in all three, as OPNsense 26.7 has it, and a check asked for the PHP lint
where there is no PHP fails rather than pass without it.

Once a release is published, Software Heritage is asked to save the repository, so that a copy of it
as the release left it is kept there, dated, for good (since 2026-12-02): `released.yml` here, and each
plugin's own `released.yml` through
[.github/workflows/plugin-archive.yml](.github/workflows/plugin-archive.yml) - both run
`tools/software-heritage.py`, which asks the archive's "save code now" API anonymously, naming its
client - the archive refuses Python's default agent with 403 - and says its answer, in the run's log
and in a line of its summary. An archive's error is a warning there and never undoes or fails a
release; the visit itself follows as the archive's queue allows, and
`python3 tools/software-heritage.py --status <repository>` reads, changing nothing, the newest save
request the archive holds - its visit's date and its snapshot's SWHID once the visit is done.

## What a release is not

- A push to `main` never makes one: only a new version heading in `CHANGELOG.md` does.
- A tag pushed by hand is not the way either: the workflow owns the tags, so the changelog and the
  releases cannot disagree.
- Nothing in a release is claimed beyond what its pages measured; the changelog links each change to
  the pull request that carries its evidence.
- The site is not in a release. A change to npuforge.org (`website/`) or to the problem reports'
  relay (`relay/`) alone is deployed by its own workflow, is left out of the changelog and of what
  makes a release due, and is not in the archive an appliance downloads (`.gitattributes`,
  `export-ignore`). Since 2026-10-22.
- Nor is anything an appliance does not read: the documentation and its photographs, the workflows,
  the files about the project itself, and the repository's own tools. What an appliance carries -
  an update's tarball, and an image's copy since xgs-image-builder takes `git archive` - is the
  driver, the plugin, their install, and the tools run on a firewall; `.gitattributes` lists the
  rest and why. A file an appliance starts to read must leave that list in the same change.
  Since 2026-10-22.
- ~~A release gets its ready-made images with nothing done here: within six hours xgs-image-builder's
  `release-images.yml` sees the new tag,~~ A main release - a gathered one, a stage, or leaving alpha
  - gets its ready-made images with nothing done here: the release workflow starts xgs-image-builder's
  `release-images.yml` as it publishes (with the secret `IMAGES_DISPATCH_TOKEN`; without it, the
  builder's own look every six hours finds the release), which builds four images with it - serial,
  38400 and 115200 baud, each with the front panel plugin and without - and publishes them as its
  release `images-<tag>`, which ~~[build.npuforge.org](https://build.npuforge.org/)~~ the build page,
  [on npuforge.org](https://npuforge.org/build/) since 2026-11-01, offers first. Since
  2026-10-23; a main release at once, and a small release - its number has a fourth part - with no
  images of its own, since 2026-10-24. An appliance installed from the images of
  a main release takes the small releases after it from XGS: Updates.
- **The first release that carries `install/image-fchemmc.sh`** needs its images asked for, in this
  order: merge xgs-image-builder's change first (its build guest moves to FreeBSD 15.1; on the 14.2
  guest the script refuses and the image build fails), publish the release here, then run the
  builder's `release-images.yml` with `project_tag` set to that tag. A small release gets no images
  by itself.
