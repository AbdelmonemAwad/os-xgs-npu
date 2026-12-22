# Security

## Reporting a vulnerability

**Not in a public issue, please.** Report it privately through GitHub -
[**Report a vulnerability**](https://github.com/AbdelmonemAwad/os-xgs-npu/security/advisories/new),
on the Security tab - where it stays between you and the project, and the fix can be prepared before anything is
public. Without a GitHub account, write to **security@npuforge.org**. Either way, include:

- what is affected - a driver (`octep` on the XGS 3300, `npuep` on the XGS 136), the plugin's pages
  or its configd actions, the updater, the problem reporter or its relay;
- the appliance, the version - XGS: Updates shows it in the **Installed** row - and the
  OPNsense version;
- how to reproduce it, and what you saw.

This is one person's project, worked on in the evenings: expect an answer within seven days.
A fix is made in a pull request, named in the [CHANGELOG](CHANGELOG.md) of the release that
carries it, and the reporter credited there unless they ask not to be.

## Checking what you download

What the project publishes carries GitHub's own signature, and the [GitHub CLI](https://cli.github.com/)
checks it:

- **A release of this project** cannot be changed once it is published - its tag cannot be moved -
  and GitHub signs which commit it names:
  `gh release verify v0.1.0-alpha.10.6 -R AbdelmonemAwad/os-xgs-npu`
- **A plugin's package** is a file of such a release, in the plugin's own repository, and is signed
  with it: `gh release verify-asset v1.0.6 os-frontpanel-1.0.6.pkg -R AbdelmonemAwad/os-frontpanel`
- **An image** - ready-made, or from the build page - carries a statement GitHub signs when it is
  built: that xgs-image-builder's own workflow made it, from which commit, in which run:
  `gh attestation verify <the image>.img.xz -R AbdelmonemAwad/xgs-image-builder`
- **What a release holds** is listed in its software bill of materials, `os-xgs-npu-<tag>.spdx.json`
  (SPDX 2.3), a file of every release since the release workflow makes one (2026-12-11): every file of
  its archive with its SHA-1 and SHA-256, the plugin, each kernel module with the sources it is built
  from, the one compiled file the archive carries, and the OPNsense release and kernel sources it was last
  verified against. GitHub's attestation of the release covers it as it covers the others:
  `gh release verify-asset <tag> os-xgs-npu-<tag>.spdx.json -R AbdelmonemAwad/os-xgs-npu`. What it lists,
  how to read it against the archive, and what it does not cover yet:
  [RELEASING.md](RELEASING.md#the-bill-of-materials).

## How the repository is kept

<a href="https://scorecard.dev/viewer/?uri=github.com/AbdelmonemAwad/os-xgs-npu"><img src="https://img.shields.io/ossf-scorecard/github.com/AbdelmonemAwad/os-xgs-npu?label=OpenSSF%20Scorecard" alt="OpenSSF Scorecard"></a>

Secret scanning refuses a push that carries a credential, Dependabot keeps the Actions the workflows
use current, and code scanning reads the code on every pull request. Dependabot raises an alert for each
dependency a published advisory names, dependency review refuses a pull request that brings in a known
vulnerability or a licence off the project's list, and a release waits while a finding past the
policy's threshold is open: the [dependency policy](docs/dependency-policy.md) says what the
dependencies are, how soon each finding is fixed, and which licences are taken. How the project's
secrets are kept, used and replaced, and what is done when one may have been exposed, is in
[docs/secrets.md](docs/secrets.md). The
[OpenSSF Scorecard](https://scorecard.dev/viewer/?uri=github.com/AbdelmonemAwad/os-xgs-npu) grades
how the repository is kept - weekly, and at every change to `main` - and its findings are on the
Security tab beside code scanning's.

## What is supported

The project is in alpha. Fixes go to `main` and into the next release, with no backports: the newest
release and `main` are what is supported. An appliance follows releases through XGS: Updates.

## What to expect of it

What the drivers, the plugin, the updater and the problem reporter are built to hold, and what they do
not, is in [docs/assurance-case.md](docs/assurance-case.md): what you can and cannot expect, the threat
model and the attack surface, the issues that matter most and what is done about each, each trust
boundary with the evidence for it, and the common weaknesses countered and not. How the project
decides, who does what and who holds what, is in [GOVERNANCE.md](GOVERNANCE.md).

## Worth knowing before you report

- **The drivers run in the kernel of a firewall.** A frame from the network that crashes or hangs
  one is a vulnerability, not only a bug - report it here, privately. So is anything that lets
  traffic past pf because a connection was handed to the coprocessor.
- **Each module is built for one kernel and stamped with it** - taken from the signed module library
  or built on the appliance ([CONTRIBUTING.md](CONTRIBUTING.md)).
  A crash with a module built for another kernel is that first: `install/verify.sh` says which.
- **The problem reporter sends text off the appliance.** Anything it sends that names the machine or
  its networks - an address, a MAC, a serial number, a host name - is a privacy defect: report it here
  as well. What it looks at and what it removes: [docs/problem-reports.md](docs/problem-reports.md).
- **A secret of the project's, found anywhere** - a token, a key - is a vulnerability: report it here,
  privately, and not in an issue. It is replaced before anything else ([docs/secrets.md](docs/secrets.md)).
- **Never send a configuration backup.** It holds keys and passwords. The support bundle on XGS
  Coprocessor: Problem Reports is made without it and cleaned before it is written.

## Advisories in other people's code

A published vulnerability in code these appliances run but this project does not write - OPNsense, its
FreeBSD, the coprocessor's own Linux - is checked against the appliances when it names a part they
have, and the result is written down in [docs/advisories.md](docs/advisories.md): which part runs the
code, whether anything can reach it, and what was tried on the lab appliances. The same decisions are
published for tools to read as an OpenVEX document,
[docs/advisories.openvex.json](docs/advisories.openvex.json): one statement for each advisory, whether
it affects the appliances, and why. `tools/vex.py` writes it from that page, and the checks fail
when the two say different things.
