# Governance

os-xgs-npu is one person's project. **Abdelmonem Awad is its developer**: he wrote it, the copyright
in it is his ([AUTHORS](AUTHORS)), and he makes its decisions. This file says how those decisions are
made, where they are written down, who does what, who holds what, and how access is given. The plugins
and the image builder that [family.json](family.json) lists are in repositories of their own; they are
developed by the same developer, and each is released from its own repository
([RELEASING.md](RELEASING.md#the-plugins)).

## How decisions are made

The developer decides what is built, what is merged, when a release is made and what is supported.
There is no committee and no vote. A decision is made where the work it concerns is, and said there,
in public:

- **A request** - something that does not work, an appliance and what works on it, a measurement, an
  idea - comes as an issue through its form ([the forms](README.md#forms)), and a question through
  [Discussions](https://github.com/AbdelmonemAwad/os-xgs-npu/discussions). Whether it is taken up is
  answered on the issue.
- **A change** comes as a pull request, from the developer or from anyone else, and is reviewed in the
  order [CONTRIBUTING.md](CONTRIBUTING.md#how-a-pull-request-is-reviewed) gives: the checks, a reading
  against the code and the pages that describe it, a run on the lab's appliances as a user meets it,
  then the merge. Questions, and what ran, go on the pull request.
- **A release** is made when [RELEASING.md](RELEASING.md) says: a fix as soon as it is merged and
  checked on the appliance it was broken on, improvements gathered. What each release carries is in
  [CHANGELOG.md](CHANGELOG.md). Leaving alpha - `1.0.0` - goes in stages, beta and then stable, as
  [RELEASING.md](RELEASING.md#the-number) says.
- **What is supported** is the newest release and `main`, with no backports ([SECURITY.md](SECURITY.md#what-is-supported)).
- **A vulnerability** is reported privately, and its fix prepared before anything is public, as
  [SECURITY.md](SECURITY.md) says; the fix is named in the changelog of the release that carries it.
- **A rule of the project** - this file, the house rules in CONTRIBUTING.md, the Code of Conduct -
  changes the way code does: by a pull request the developer merges.

The bar is the same whoever sends a change. A pull request is not merged while it holds a claim nobody
has run; an address, a MAC address or a serial number; anything of the vendor's closed software; or
without a file's header lines, LICENSE, NOTICE, AUTHORS or the notice at the top of the README
(CONTRIBUTING.md, "House style" and "How a pull request is reviewed").

## How a change reaches `main`, and an appliance

- **Every change goes through a pull request**, and its required checks must pass before it can be
  merged: [checks.yml](.github/workflows/checks.yml) and [codeql.yml](.github/workflows/codeql.yml)
  among them. A pull request that brings a new security alert of high severity or above, or a new
  error, cannot be merged (RELEASING.md, "What keeps a fault from coming back"). The developer merges
  by hand, squashed into one commit, and the contributor stays its author.
- **Commits are signed.**
- **Unfinished work is kept private until its pull request is opened.** What is public is what is
  proposed for merging, and what has been merged.
- **Releases are signed**, every one since
  [0.1.0-alpha.15](https://github.com/AbdelmonemAwad/os-xgs-npu/releases/tag/v0.1.0-alpha.15). The
  signature is made outside this repository's CI, which never signs (RELEASING.md, step 5); the release
  key's public half is in
  [src/opnsense/scripts/xgs/release-keys](src/opnsense/scripts/xgs/release-keys/), and XGS: Updates
  installs a release only when its signature verifies with it.
- **Kernel modules come from the signed module library first**, built on GitHub for every kernel of
  OPNsense 26.7 and signed with the same key, and are built on the appliance otherwise
  ([CONTRIBUTING.md](CONTRIBUTING.md#the-one-thing-to-understand-first), CHANGELOG.md, 0.2.0-alpha.3).

## Who does what

| role | who | what they do |
|---|---|---|
| **Developer** | Abdelmonem Awad | Decides what is built, merged and released. Writes and reviews the code and the pages, runs a change on the lab's appliances before its merge, and merges. Makes and signs the releases, and holds the release key. Answers security reports and fixes what they find. Enforces the [Code of Conduct](CODE_OF_CONDUCT.md). Holds the copyright, and with it the right to change the licence. |
| **Contributor** | anyone who sends a pull request | Sends the change with its test and what ran on an appliance, as [the pull request's template](.github/pull_request_template.md) asks. Agrees to the terms in [CONTRIBUTING.md](CONTRIBUTING.md#copyright-and-what-a-contribution-agrees-to), and keeps their own copyright. Until their first pull request is merged, its checks wait for the developer to let them run. |
| **Appliance owner** | anyone who runs os-xgs-npu | Reports what works and what does not, through the forms or the appliance's own problem reporter, and decides what leaves the appliance ([docs/problem-reports.md](docs/problem-reports.md)). Says whether a fix works: an issue a release fixes stays open until its reporter says so. |
| **Security reporter** | anyone | Reports a vulnerability privately ([SECURITY.md](SECURITY.md)), and is credited in the changelog of the release that fixes it unless they ask not to be. |
| **The project's bot** | the workflows under `.github/workflows` | Labels issues and pull requests, reminds once when an answer is awaited, marks an issue answered or unanswered, and thanks a first contribution (CONTRIBUTING.md, "Labels, and waiting for an answer"). It decides nothing, and every message it writes says it is automated. |

## Who holds what

These are the resources that, in other hands, could change what an appliance runs or what the project
says. As far as this repository and its pages show, each is held by the developer alone.

| resource | held by | how it is kept |
|---|---|---|
| administration of the GitHub repositories: this one, and the plugins' and the image builder's that [family.json](family.json) lists | the developer | The collaborators of each of them, read on 2026-12-10, are the developer alone. |
| the release signing key | the developer | Kept as an encrypted CI secret, never in a repository. Its public half is in [release-keys](src/opnsense/scripts/xgs/release-keys/). |
| the tokens the workflows use | the developer | Encrypted secrets of the repositories that use them ([RELEASING.md](RELEASING.md), [website/README.md](website/README.md), [docs/secrets.md](docs/secrets.md)). |
| the npuforge.org domain, and the hosting of the site and its Worker | the developer | The site is built from `website/` and deployed as [website/README.md](website/README.md) says; no secret is in the repository. |
| the problem-report relay, and its GitHub App key | the developer | The key is the relay's secret alone, and can only read and write issues ([relay/README.md](relay/README.md)). |
| the private reports of vulnerabilities | the developer | GitHub's private reporting, and the address in [SECURITY.md](SECURITY.md). |
| the private place where unfinished work is kept until its pull request | the developer | Private, and reached by the developer alone. |

Every secret among them - the key, the tokens, the relay's and the site's - is named in
[docs/secrets.md](docs/secrets.md), with what it is for, where it is kept, what it can reach, when it is
replaced, and what is done when one may have been exposed. No secret is in a repository.

## Giving someone more access

Today no one but the developer has more than a contributor's access: anyone may open an issue or a pull
request, and only the developer merges, releases, or holds anything in the table above. If someone is
given more - triage or write access to a repository, or any resource in that table:

- **Their identity and their history are reviewed first**: who they are, and what they have
  contributed, reviewed and reported here.
- **They get the least access their role needs**: only the repositories and resources it needs, at the
  lowest level that does the work. No secret is shared with them; one they need is made for them
  ([docs/secrets.md](docs/secrets.md)).
- **Their access is reviewed when their role changes**, and taken back when it is no longer needed.
- This page's tables say so in the same change.

## Copyright and licence

The code is under BSD-2-Clause ([LICENSE](LICENSE)), and the copyright is the developer's. A licence
gives permission and does not move the copyright, so a contribution is taken on the terms in
CONTRIBUTING.md: the contributor keeps their copyright and every right to use their own work, and gives
the copyright holder the right to use, change, relicense and distribute it. Only the copyright holder
can change the licence. [NOTICE](NOTICE) says what must stay with every copy.

## Conduct

Everyone here is held to the [Code of Conduct](CODE_OF_CONDUCT.md). A complaint goes to the address it
gives, and the developer acts on it.

## Where things are written down

| what | where |
|---|---|
| a request, and what was decided about it | its issue |
| a change, what ran and what was seen | its pull request |
| what each release carries | [CHANGELOG.md](CHANGELOG.md) |
| how releases are made and signed | [RELEASING.md](RELEASING.md) |
| the project's secrets: where each is kept, when it is replaced, what is done if one is exposed | [docs/secrets.md](docs/secrets.md) |
| how to contribute, and the house rules | [CONTRIBUTING.md](CONTRIBUTING.md) |
| how to report a vulnerability | [SECURITY.md](SECURITY.md) |
| what the project's security rests on, and what it does not cover | [docs/assurance-case.md](docs/assurance-case.md) |
| the documentation, and when each page is read again | [docs/README.md](docs/README.md), [docs/INDEX.md](docs/INDEX.md) |
