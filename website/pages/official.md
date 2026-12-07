---
title: Is your copy official?
hide: [navigation]
---

# Is your copy official?

os-xgs-npu and its plugins are developed and tested by Abdelmonem Awad. Parts of the project's driver
have been ported into other projects without its notice, and builds from other sources are not tested
by this project: only its own releases go through its checks, its soaks and its lab. Three checks, a
few minutes, tell an official copy from the rest.

## Where official copies come from

Official builds come from the project's GitHub and npuforge.org.

- **The source, the releases and the plugins:** [github.com/AbdelmonemAwad](https://github.com/AbdelmonemAwad),
  os-xgs-npu and each plugin in its own repository.
- **Ready-made images:** [xgs-image-builder's releases](https://github.com/AbdelmonemAwad/xgs-image-builder/releases),
  also offered on [Download or build an image](build.md).
- **An image built to order:** [Download or build an image](build.md), built on GitHub by
  xgs-image-builder's own workflow.
- **Updates:** XGS: Updates on the appliance, and its Plugins tab for the plugins.

A copy offered anywhere else - a file-sharing link, a forum attachment, a repository under another
name, a "fixed" or "improved" build - is not an official copy.

## Signed releases

Every release of os-xgs-npu since 0.1.0-alpha.15 (2026-11-07), and every plugin release since, is
signed with the project's release key; an appliance installs a release only when its signature
verifies. A release the key did not sign is neither offered nor installed, whoever serves it.

The key's public half is in the repository, in
[src/opnsense/scripts/xgs/release-keys/](../../src/opnsense/scripts/xgs/release-keys), and on every
appliance that runs 0.1.0-alpha.15 or later:

- **The file:** `xgs-release-key-13ed7f86.pub`, whose SHA-256 is
  `7d0d312b8548d12b112ea8ef28c41a3009a0b910a279c79bf83bdfc339e383a4`.
- **The key's fingerprint,** the SHA-256 of the key in DER form:
  `13ed7f86a4a7669bdaee666d01894443e151da4051c1f500cb6406d7888fd33b`.

With OpenSSL, in the folder that holds the file:

```sh
openssl pkey -pubin -in xgs-release-key-13ed7f86.pub -outform DER | sha256sum
```

## 1. On the appliance

- **XGS: Updates**, its **Installed** row: a release, 0.1.0-alpha.15 or later, and one that is on
  [the project's list of releases](https://github.com/AbdelmonemAwad/os-xgs-npu/releases). XGS: About
  shows the same in its own Installed row.
- **After an update,** the **Installer log** tab of XGS: Updates says the release is "signed with
  xgs-release-key-13ed7f86.pub". The Plugins tab checks each plugin's release the same way. On the
  test channel, which follows main, a change is not a release, and there is no signature to name.
- **An appliance on 0.1.0-alpha.14 or earlier** still has the updater from before, which checks no
  signature: update it once from XGS: Updates, and every update after that is checked.

If the appliance was installed from an image from anywhere else, or names a version that no official
release has, install it again from an official image.

## 2. A downloaded image

Each ready-made image's release carries a SHA256SUMS file. In the folder that holds the image and
SHA256SUMS:

```sh
sha256sum -c --ignore-missing SHA256SUMS
```

It answers `OK` beside the image's name. On Windows, PowerShell's `Get-FileHash <the image>.img.xz`
gives the SHA-256 to compare with the image's line in SHA256SUMS.

For every image, ready-made or built to order, GitHub also keeps a statement signed when it was
built: that xgs-image-builder's own workflow made this file, from which commit, in which run. The
[GitHub CLI](https://cli.github.com/) checks it:

```sh
gh attestation verify <the image>.img.xz -R AbdelmonemAwad/xgs-image-builder
```

It answers "Verification succeeded!" only for an image that workflow built.

## 3. A release

Each release since 0.1.0-alpha.15 carries `release.json`, the manifest naming its tag, its commit and
its archive's SHA-256 and size, and `release.json.sig`, the manifest's signature with the release key:
the files XGS: Updates checks. To check them yourself, in a folder that holds the key file from the
repository:

```sh
gh release download v0.2.0-alpha.3 -R AbdelmonemAwad/os-xgs-npu -p release.json -p release.json.sig
openssl pkeyutl -verify -pubin -inkey xgs-release-key-13ed7f86.pub -rawin -in release.json -sigfile release.json.sig
```

OpenSSL answers "Signature Verified Successfully". A plugin's release is checked the same way, from
its own repository.

GitHub signs as well. A release of os-xgs-npu since 0.1.0-alpha.15 cannot be changed once it is
published, and GitHub signs which commit it names; a plugin's package is a file of its release, in the
plugin's own repository:

```sh
gh release verify v0.2.0-alpha.3 -R AbdelmonemAwad/os-xgs-npu
gh release verify-asset v1.0.9 os-frontpanel-1.0.9.pkg -R AbdelmonemAwad/os-frontpanel
```

## Signs of a copy that is not official

- The copyright notice, LICENSE or NOTICE is missing, or carries another name.
- A version number that no official release has.
- A release of os-xgs-npu or of a plugin, from 2026-11-07 on, with no `release.json.sig` (the
  library of driver modules among os-xgs-npu's releases carries its own, `modules.json.sig`), a
  ready-made image with no SHA256SUMS, or an image with no attestation.
- It asks you to add a key to the appliance's release keys, or to turn off a signature check.
- Claims with no measurement page behind them.

## Why it matters

The drivers run in the kernel and speak to the coprocessor that owns every front port. Builds from
other sources are not tested by this project, and a modified kernel driver can stop an appliance or
damage its data. Driver code taken without its notice also leaves behind what came with it here: its
measurements, its warnings and its fixes. Install only this project's signed releases.

## Forks are welcome

Reusing this code is welcome. The BSD-2-Clause licence lets anyone use it, change it and share it, as
long as the copyright notice, the licence and its disclaimer stay with every copy, port, translation or
rewrite. What is allowed, and what has happened, is on [the notice page](notice.md).

## Found a copy without the notice?

Write to [contact@npuforge.org](mailto:contact@npuforge.org), with a link to the copy.
