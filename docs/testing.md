<!-- reviewed: 2026-12-11 -->
# Running the tests

Every test that runs away from an appliance is a step of [checks.yml](../.github/workflows/checks.yml),
and one command runs them all, here as on GitHub's runner:

```sh
make check                        # GNU make; on FreeBSD, gmake check
python3 tools/run-tests.py        # the same, with no make
```

[tools/run-tests.py](../tools/run-tests.py) reads checks.yml and runs each step that is a plain
`python3 tools/<name>.py` or `node <file>.mjs` line, in checks.yml's order, each test once. A step it
cannot run here is named at the end and left to the runner: a step that needs the pull request's token,
a step written as a shell block rather than a tool line, a step that runs with what an earlier step of
its job installed (the `style` job's test, which needs that job's checkers), and a PHP test when there
is no `php` (or `--strict` to fail instead). It never passes `GIT_DIR` or `GIT_WORK_TREE` on to a test.
It exits 1 when
any test fails, after running the rest.

| | |
|---|---|
| `make list` | what would run, and what is left to the runner, with each reason |
| `make check ARGS="--only fastpath"` | the steps whose line holds `fastpath` |
| `make check ARGS="--skip test-switch-qos"` | all but those; `test-switch-qos.py` took 14 minutes on GitHub's runner on 2026-12-10 |
| `make check ARGS="--shard 2/4"` | every fourth step from the second, to share the run between four machines |
| `make check ARGS="--orphans"` | names a `tools/test-*.py` that has no step in checks.yml, and fails |
| `make coverage` | the same run under coverage.py, a report in `coverage/` |

`make coverage` needs coverage.py, pinned with the SHA-256 of each of its files:
`python3 -m pip install --require-hashes -r tools/requirements-coverage.txt`.

The `Makefile` beside it is OPNsense's plugin makefile, read by FreeBSD's make; `GNUmakefile` is read
only by GNU make, so `make check` and `make test` on an OPNsense build host are still OPNsense's.

## On every pull request

checks.yml's `syntax` job fails a `tools/test-*.py` with no step of its own (`--orphans`): such a test
is run by nobody, as `tools/test-fetch-prebuilt.py` and three others were until 2026-12-11. The
`suite` job runs `make coverage` in four parts at once, and the `coverage` job puts the parts together:
the totals for `src/`, `tools/` and `website/` and each file's figures go into the run's summary,
`coverage.json` is kept with the run for 30 days, and a Python total - statements and branches
together - under 55% fails it. The floor sits under the 65.1% this job measured on `main` on
2026-12-11 (below); it is raised by hand as tests are added, and never lowered. The tests' own gate is
still the `reporter` job and the others, each test run plainly: a test with a timing in it can fail
under coverage.py's slower clock alone.

## What the tests reach

Measured on 2026-12-11 away from GitHub's runner, with Python 3.14. The Python by `make coverage` in
four parts and one report, as the two jobs run it, from a Linux file system: every step that runs here
but `test-switch-qos.py`, 14 minutes even plainly. One test failed there, `test-assign-mgmt.py`, for
want of PHP's SimpleXML on that machine; what it ran before failing is counted. The other languages by
hand the same day, with the tools named, `test-switch-qos.py` left out. A line counts once it has run
under any test; a branch once each way it can go has been taken.

| Code | Lines (not blank, not comment) | Measured with | Statements run | Branches taken |
|---|---:|---|---:|---:|
| Python shipped (`src/`) | 12,572 | coverage.py | 62.7% | 58.2% |
| Python tools (`tools/`, not the tests) | 8,715 | coverage.py | 71.9% | 68.3% |
| Python site (`website/`) | 2,814 | coverage.py | 0.4% (its tests run in website.yml) | 0% |
| PHP (`src/`) | 3,110 | pcov | about 21% of lines | not measured |
| JavaScript | 2,668 | V8's own coverage | 41.6% of lines in the files the tests load | not measured |
| Shell (`src/`, `install/`, `pkg/`) | 6,402 | bash's trace, in POSIX mode, in place of sh | 60.6% of lines (2,766 of 4,562); 34 of 64 scripts run by a test | not measured |
| C, kernel drivers (`contrib/npuep`, `contrib/octep`, `contrib/fchemmc`) | 37,590 | none: no test runs them away from an appliance | 0% | 0% |
| C, userland and coprocessor | 1,204 | none yet | 0% | 0% |

Python as a whole, by hand: 58.7% of statements (11,984 of 20,431), 55.4% of branches (4,437 of
8,004), 57.7% of the two together; `src/` alone 6,754 of 10,769 statements and 2,250 of 3,868
branches. Only Python is measured on every pull request; the PHP, JavaScript and shell figures were
taken once, by hand.

On GitHub's runner the same day, the `coverage` job of `main`'s run on d08fc56c - every step run,
none skipped, none failed - measured more: 65.9% of 23,336 statements, 63.2% of 9,348 branches, 65.1%
of the two together; `src/` 70.9% of 10,769 statements and 68.5% of 3,868 branches, `tools/` 76.0% of
10,169 and 71.7% of 4,548, `website/` 0.4%. That is the figure the floor above is set against, and
each run's summary gives the figure of its day. The table keeps the figures taken by hand, beside the
other languages measured with them.

The kernel drivers are about half of the code, and none of it runs on GitHub's runner: they run in a
FreeBSD kernel, against an NPU's coprocessor. So no measurement of the whole project reaches 80% today -
about a quarter of its statements are run by a test - and none can until the drivers' own logic runs
under test. The way there, in order:

1. The drivers' pure functions - parsing, table arithmetic, the remote calls' framing - compiled for
   userland, each function taken from the driver's own file with its line numbers kept, so gcov counts
   the driver's lines. A trial on `octep_lu_parse` ran 93% of its lines and 78% of its branches. Of the
   drivers' function lines, about 10% call no kernel interface at all and about 29% call none beyond
   locks, memory, counters and sysctl.
2. The userland C (`xgs3300-sensors`, `xgs-statusled`, `xgs-tacauth`) under gcov in the FreeBSD VM the
   kernel modules are built in.
3. The rest of the drivers only under a kernel built with coverage on a lab appliance - FreeBSD's
   `options GCOV` - which is not a pull request's check.

Even with every other line tested and the drivers' pure logic under the first step, the whole project
would stop near 65%.
