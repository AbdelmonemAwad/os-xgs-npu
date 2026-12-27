<!-- reviewed: 2026-12-21 -->
# Dependencies: what reads them, and what a finding waits for

What this repository takes from other people's packages, what reads those packages for known
vulnerabilities and for their licences, how soon a finding is fixed, and what a release waits for -
since 2026-12-11. A vulnerability in this project's own code is reported privately, as
[SECURITY.md](../SECURITY.md) says. One in code the appliances run but this project does not ship -
OPNsense, its FreeBSD, the coprocessor's Linux - is checked in [advisories.md](advisories.md), which is
also where a finding in a dependency that reaches nothing is recorded ([below](#a-finding-that-reaches-nothing)).

## The dependencies

| what | named in | where it runs |
|---|---|---|
| the Actions the workflows use | the `uses:` lines of `.github/workflows/` | GitHub's runners: the checks, the releases, the site's build |
| MkDocs, Material for MkDocs and Pillow, which build npuforge.org | [website/requirements.txt](../website/requirements.txt) | GitHub's runners |
| the problem reports' relay | [relay/package.json](../relay/package.json), which names no package the Worker runs | the relay's Worker |
| wrangler, which deploys the site's Workers and the relay's | [website/package.json](../website/package.json) and [relay/package.json](../relay/package.json), each at the same exact version, since 2026-12-21 | GitHub's runners, and the computer that runs `relay/setup.mjs` |
| pyflakes, Jinja2, PyYAML and Pillow for the checks | the `run:` steps of [checks.yml](../.github/workflows/checks.yml), which install each at its newest version; no manifest | GitHub's runners |

Nothing an appliance installs comes from a package registry: the drivers are built against the
appliance's own kernel, and the plugin and its scripts use the PHP and the Python OPNsense ships. None
of the rows is in a release's archive (`.gitattributes` leaves the workflows, the site and the relay
out). They are held to this policy all the same: an Action runs with its workflow's token, and the
site is where owners take their images from.

## What reads them

- **Dependabot alerts.** GitHub's dependency graph reads the manifests above, the `uses:` lines
  included, and Dependabot raises an alert on the Security tab for each dependency an advisory in the
  GitHub Advisory Database names, with the advisory's severity. The developer reads them there.
- **Dependabot security updates** open a pull request that moves a dependency an alert names to the
  first version its advisory gives as fixed, where there is one.
- **Dependabot version updates** ([.github/dependabot.yml](../.github/dependabot.yml)): once a month, a
  single pull request that moves every Action with a newer release, and one for each package.json that
  moves wrangler to its newest version.
- **Dependency review, on every pull request.** The `dependencies` job of
  [checks.yml](../.github/workflows/checks.yml) runs GitHub's `actions/dependency-review-action`, pinned
  by its commit, with [.github/dependency-review-config.yml](../.github/dependency-review-config.yml): it
  reads what the pull request adds to the dependencies or changes in them, against the advisory
  database and the licence list below, and fails on what they refuse.
- **Before a release**, the same job reads every alert: [below](#before-a-release).

No other scanner is run: these read every manifest the repository has. The table's last row is in
no manifest, so none of them reads it: each run installs the newest version, which carries any fix
published before it, and an advisory against one of these tools is handled as the tables below say
once it is known. Their licences - MIT, BSD-3-Clause and MIT, read on 2026-12-11, and Pillow's
MIT-CMU - are on the list.

wrangler is named at one exact version, not its newest: until 2026-12-21 each deploy fetched the
newest wrangler 4, and one published a moment before could be listed before it could be fetched,
which failed the deploy's last steps on 2026-10-27 and on 2026-12-21. Its licence is `MIT OR
Apache-2.0`, on the list. No lock file is kept beside either package.json: one would name wrangler's
whole tree, and sharp's libvips there - for a binding neither Worker uses - is LGPL-3.0-or-later, which
the list below does not take. wrangler names each of its own packages at an exact version.

## Vulnerabilities

**At the door.** A pull request that adds a dependency, or moves one to another version, with a known
vulnerability of any severity - low, moderate, high or critical - in any scope - runtime, development
or unknown - fails its `dependencies` check and is not merged. The way past is a version the advisory
does not name; the only other is a record ([below](#a-finding-that-reaches-nothing)).

**Once it is on `main`.** A dependency an alert names is fixed - moved to a version the advisory does
not name, replaced, or removed - within the time its severity gives, counted from the day the alert was
opened. The severities are the advisory's; GitHub's alerts call moderate "medium".

| severity | fixed within | a release waits |
|---|---|---|
| critical | 14 days | while it is open |
| high | 30 days | while it is open |
| moderate | 90 days | once it has been open more than 90 days |
| low | 180 days | once it has been open more than 180 days |

Findings are taken in that order, the most severe first, and the oldest first within one severity. A
fix goes through a pull request like any other change: Dependabot's own, merged once its checks pass,
or one made by hand, whose dependency review shows the advisory gone. A dependency named as malicious -
an advisory that says the package is malware - is removed the day it is known, whatever severity its
advisory gives, and is never recorded as reaching nothing.

## A finding that reaches nothing

A vulnerability in code nothing here runs, or runs where nothing can reach it, is recorded in
[advisories.md](advisories.md) under a heading of its own - its GHSA identifier,
`## GHSA-xxxx-xxxx-xxxx`, or its CVE - saying which part runs the code and why nothing reaches it, as
the advisories there are. In the same pull request as the record, its GHSA identifier is added to an
`allow-ghsas` list in `.github/dependency-review-config.yml`, so that the pull request check lets that
advisory through; [tools/check-dependency-alerts.py](../tools/check-dependency-alerts.py) fails while an
identifier there has no heading in advisories.md. Once the record is merged, the alert is dismissed on
the Security tab as *Vulnerable code is not actually used*, with a link to the record.

A finding is never dismissed without its record, and never for want of time. A record is read again
when the dependency moves to another version and when its advisory changes.

## Licences

The project is under BSD-2-Clause, and the developer holds its copyright with the right to relicense
it ([GOVERNANCE.md](../GOVERNANCE.md#copyright-and-licence)). A dependency's licence leaves both as they
are: it is one of these, as SPDX names them.

| SPDX identifier | licence |
|---|---|
| `0BSD` | BSD Zero Clause License |
| `Apache-2.0` | Apache License 2.0 |
| `BSD-2-Clause` | BSD 2-Clause "Simplified" License |
| `BSD-3-Clause` | BSD 3-Clause "New" or "Revised" License |
| `BlueOak-1.0.0` | Blue Oak Model License 1.0.0 |
| `CC0-1.0` | Creative Commons Zero v1.0 Universal |
| `HPND` | Historical Permission Notice and Disclaimer |
| `ISC` | ISC License |
| `MIT` | MIT License |
| `MIT-CMU` | CMU License, Pillow's |
| `MPL-2.0` | Mozilla Public License 2.0 - its files used as they are, never changed here |
| `PSF-2.0` | Python Software Foundation License 2.0 |
| `Python-2.0` | Python License 2.0 |
| `Unlicense` | The Unlicense |
| `Zlib` | zlib License |

A licence expression is taken when one of these satisfies it: `MIT OR GPL-2.0-only` is. A licence off
the list fails the pull request's check, and so does a licence text that is not a valid SPDX
expression. A dependency whose licence GitHub does not know - none, or `NOASSERTION` - is listed in the
check's log without failing it; its licence is read by hand before the merge, and must be on the list.
A copyleft licence - GPL, LGPL, AGPL - a licence that limits use, or none at all is not taken. An
exception is written on this page with its reason, and its package is named in
an `allow-dependencies-licenses` list in the configuration.

## Before a release

No release goes out while an alert is open that the table above says a release waits for - critical
or high at any age, moderate or low past their time - unless advisories.md records it; and none while
an alert of any severity has been dismissed without its record.

The check is the `dependencies` job of [checks.yml](../.github/workflows/checks.yml) on the release's
own pull request ([RELEASING.md](../RELEASING.md#how), step 3): the pull request that changes
`CHANGELOG.md` and whose newest version there no tag carries yet - the version `release.yml` tags once
it is merged. On it, [tools/check-dependency-alerts.py](../tools/check-dependency-alerts.py) reads every
Dependabot alert of the repository with the job's own token (`vulnerability-alerts: read`) and fails,
naming each, while one holds the release back; alerts it cannot read fail it too. On any other pull
request it reads none and passes. The release's pull request is merged once its checks are green.

By hand, with a token that may read the alerts:

    GH_TOKEN=$(gh auth token) python3 tools/check-dependency-alerts.py --now

[tools/test-dependency-alerts.py](../tools/test-dependency-alerts.py) holds that reading to made-up
alerts, and the tables on this page to the configuration and to the check.
