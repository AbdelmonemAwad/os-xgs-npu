<!-- reviewed: 2026-12-11 -->
# Making a published build again

What this project publishes, how anyone can make it again from the sources and compare it byte for
byte with what was published, where CI does that, and where it stops. Every result on this page was
run as written; what has not been run says so.

## What is built and published

| what | made by | what an appliance does with it |
|---|---|---|
| a release: `os-xgs-npu-<tag>.tar.gz`, `release.json` (its size and SHA-256) and `release.json.sig` | the signing repository, with `git archive` ([RELEASING.md](../RELEASING.md#how), step 5) | installs the archive its signed manifest names |
| the module library: one `modules-<series>-<commit>.tar.gz` a kernel (`octep.ko`, `npuep.ko`, `fchemmc.ko`, each with its `.ko.kernel` stamp), `modules.json` and `modules.json.sig` | [kernel-modules.yml](../.github/workflows/kernel-modules.yml), signed by the signing repository | takes the module for its new kernel when the list's signature, the archive's size and digest and every stamp check ([assurance-case.md](assurance-case.md#4-the-module-library)) |
| `contrib/mvsw/mvsw`, the coprocessor's switch tool | `make` in Ubuntu 26.04 | installs it as it is; `checks.yml` builds it again on every pull request and fails when the two differ ([contrib/mvsw/README.md](../contrib/mvsw/README.md)) |

Not covered: the ready-made images (xgs-image-builder), the plugins' release archives (each plugin's
own repository), and a module an appliance builds for itself when the library has none for its kernel.

## A release, made again

Git 2.38 or newer - since then `git archive` compresses with its own gzip, the one the archives were
made with - OpenSSL 3 for the signature, and Python 3:

    python3 tools/reproduce.py release v0.2.0-alpha.3.1

With no tag, the newest published release. It fetches the tag alone from GitHub, makes the archive
again, holds it to the size and SHA-256 in the published `release.json`, writes `release.json` again
from the tag's commit, the commit's date and the archive, compares it byte for byte, and checks the
signature with every key in `src/opnsense/scripts/xgs/release-keys/`:

    v0.2.0-alpha.3.1, made again with git version 2.55.0.windows.5
      archive       bf7fd8f16772634388fd0c82f6b7f2235007ed46c1652324d30cd48b74193cbd  1528752 bytes
      release.json  bf7fd8f16772634388fd0c82f6b7f2235007ed46c1652324d30cd48b74193cbd  1528752 bytes
      release.json written again: the same, byte for byte
      signature     verifies with xgs-release-key-13ed7f86.pub
    v0.2.0-alpha.3.1: reproduced byte for byte

By hand, it is:

    git init repo && cd repo
    git fetch --depth 1 https://github.com/AbdelmonemAwad/os-xgs-npu.git refs/tags/<tag>:refs/tags/<tag>
    git -c tar.umask=0002 archive --format=tar.gz --prefix=os-xgs-npu-<tag>/ <tag> > os-xgs-npu-<tag>.tar.gz
    sha256sum os-xgs-npu-<tag>.tar.gz
    openssl pkeyutl -verify -pubin -inkey xgs-release-key-13ed7f86.pub -rawin -in release.json -sigfile release.json.sig

`release.json` is its eight fields - `archive`, `commit`, `date` (`git log -1 --format=%cI`), `format`
1, `repository`, `sha256`, `size`, `tag` - as `json.dumps(fields, sort_keys=True, indent=1)` writes
them, and a newline. Three settings change an archive's bytes, and `tools/reproduce.py` holds each to
git's default: `tar.umask` (the members' modes), `tar.tar.gz.command` (a gzip of one's own gives other
bytes around the same tar) and an attributes file of one's own (`core.attributesFile`). A clone's
`.git/info/attributes` would change it too; the fetched repository has none.

**Run on 2026-12-11:** every release published with a signed manifest - v0.1.0-alpha.15, .15.1 and
.15.2, v0.2.0-alpha.1, .1.1, .1.2 and .1.3, v0.2.0-alpha.2, .3 and .3.1, ten - came out byte for byte
the same with git 2.55 on Windows and with git 2.53 on Linux, each manifest written again the same and
its signature verified. The releases before v0.1.0-alpha.15 published no archive to compare with.

## A module library's kernel, made again

[tools/build-module-set.sh](../tools/build-module-set.sh) builds one kernel's set as kernel-modules.yml
builds it, in a clean environment, and packs it in a fixed form. On FreeBSD 15.1-RELEASE amd64 with
its base system alone:

    git fetch --depth 1 origin refs/tags/<release>:refs/tags/<release>
    mkdir rebuild && git archive refs/tags/<release> contrib | tar -x -C rebuild
    sh tools/build-module-set.sh -k "<kernel line>" -u <kernel set URL> -c rebuild/contrib \
        -e "$(git log -1 --format=%ct refs/tags/<release>)" -o rebuild/<archive>
    python3 tools/reproduce.py compare --tag <modules-tag> --archive rebuild/<archive> \
        --epoch "$(git log -1 --format=%ct refs/tags/<release>)"

`<release>` is the library's `release` field, the kernel line and the set are its entry's
(`python3 tools/reproduce.py library <modules-tag> --plan plan.json` writes them, with the set's URL),
and `python3 tools/reproduce.py modules [<modules-tag>]` does the three steps after
`pkg install python3 git`. The script prints the toolchain's fingerprint as `TOOLCHAIN=`; given one
with `-t`, it refuses any other. Its first runs are reproduce.yml's; it has not been run on a FreeBSD
machine outside GitHub.

The environment CI builds in is the image vmactions/freebsd-vm v1.6.0 (commit 811efaa, its
`conf/15.1.conf` `BUILDER_VERSION=2.2.9`) boots: anyvm-org/freebsd-builder v2.2.9
`freebsd-15.1.qcow2.zst`, 1,044,636,868 bytes, SHA-256
`2d43af2e365f174dbb1b559d86e3d312afbe9eb501e7bb494391e283ea80ac8a`. The published modules read for
this page name their compiler `FreeBSD clang version 19.1.7 (llvmorg-19.1.7-0-gcd708029e0b2)`.

## What makes it the same each time

- **A clean environment.** The script starts again with `env -i`: no MAKEFLAGS, CFLAGS or tool under
  `/usr/local` reaches the build, and make reads no `make.conf` or `src.conf`.
- **The same paths.** Each driver is built in `/tmp/build-<driver>` against `/tmp/src/sys`, as
  kernel-modules.yml builds it.
- **Nothing of the build machine in the modules.** The published modules carry no debug sections and
  no build path; their one build-id is a digest of their content; no driver source uses `__DATE__`,
  `__TIME__` or `__TIMESTAMP__` ([tools/test-reproduce.py](../tools/test-reproduce.py) holds that), and
  `SOURCE_DATE_EPOCH` is set should one ever do.
- **The time is the release's.** The epoch is the committer time of the release the driver sources come
  from, not the build's.
- **A fixed archive.** ustar, root:wheel (0:0), the directory 755 and the files 644, every member's time
  the epoch, the order `./` then each module followed by its stamp, and `gzip -n`, which writes no name
  and no time into the header. bsdtar 3.8.9 (on Windows) wrote the names, the order, the owner and
  the times so from these options - the modes come from `chmod`, which Windows does not keep;
  FreeBSD 15.1's own bsdtar has not been run here yet.
- **A toolchain fingerprint.** The SHA-256 over the compiler, the linker, make, awk, objcopy, nm, tar,
  gzip, libarchive, zlib and every file under `/usr/share/mk`.

**Already seen in the published libraries:** `fchemmc.ko`, whose sources did not change between the
libraries of 2026-12-05 and 2026-12-07, came out byte for byte the same in both for each of the 9
kernels they share, built in separate VM runs two days apart; and in the library of 2026-12-07,
`octep.ko` and `npuep.ko` are the same for 9 of its 10 kernels, the tenth (26.7's first kernel,
`12334a596709`) having other headers.

## Where CI does it

[reproduce.yml](../.github/workflows/reproduce.yml) runs at every publication (a release, a library),
every Monday, by hand with a tag, and on a pull request that changes the recipe:

- **the release archive**: `tools/reproduce.py release` on the newest release, or the one published;
- **the library**: each kernel of the newest library built again by the recipe in the same FreeBSD VM
  as kernel-modules.yml, and compared with its published archive - the newest kernel alone on a pull
  request. The archive made again must be in the fixed form;
- **one issue**, "A published build does not reproduce", opened or brought up to date with what
  differed and the run's link, and closed once both are the same again. A pull request gets no issue:
  its red check is the answer.

A red check means one of: the archive made again is not the published one (a changed git, gzip or
compiler, or a build that is not what it claims), the published files do not verify, or the sources
could not be fetched. The run's lines name which, member by member.

## What does not hold yet

- **The libraries published so far compare member for member, not archive for archive.**
  kernel-modules.yml still packs with `tar -czf`, which writes the build's time into the gzip header
  and every member, and does not record the epoch, the toolchain or the recipe in `modules.json`.
  Moving it onto tools/build-module-set.sh is a change of its own: its next run would build every
  kernel again and the signing repository would publish a new library by itself.
- **The toolchain is not pinned yet.** `TOOLCHAIN` in reproduce.yml is empty until the fingerprint is
  read from a run.
- **Independent means separate GitHub VMs** until someone builds outside GitHub. That a stock FreeBSD
  15.1-RELEASE install gives the same fingerprint as the image has not been shown, and the image is not
  an immutable release: if it is replaced, a pinned toolchain fails the build, which is the alarm meant.
- **A release archive depends on git's own gzip and its zlib.** A git that compresses otherwise would
  still make the same archive every time, but not this one; the weekly run on ubuntu-latest is where
  that would show.
