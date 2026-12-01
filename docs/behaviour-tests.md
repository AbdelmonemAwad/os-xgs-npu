<!-- reviewed: 2026-12-01 -->
# Behaviour tests

A plugin reads OPNsense's files, calls its classes and runs its commands, and a check can follow every
one of those names into a new release. What it cannot follow is behaviour: the direction a counter
counts in, which end of a connection a pf state calls its own, what a pf table holds after a reload,
what Unbound does with a blocklist entry, how the captive portal accounts a session. A release can
change any of these with every file still where it was, and a plugin built on the old behaviour then
counts wrong, blocks the wrong host, or does nothing, with no error anywhere.

A behaviour test is a short shell script, kept in the plugin beside its code, that makes the state on
an appliance, measures what OPNsense does with it, says whether that is what the plugin relies on, and
puts the appliance back. [tools/behaviour/run.py](../tools/behaviour/run.py) runs a plugin's tests on
one appliance over ssh. None of this runs on a GitHub runner: there is no OPNsense there. What the
runner itself does is checked there, against a stand-in for ssh ([tools/test-behaviour.py](../tools/test-behaviour.py)).

## Adding a test to a plugin

One file per behaviour, `tests/behaviour/<name>.sh` in the plugin's repository, `<name>` in lower-case
letters, digits and dashes. Start from [tools/behaviour/template.sh](../tools/behaviour/template.sh).
The file is sent to the appliance, never installed there: the package does not carry `tests/`.

The header, after the shebang and the licence lines, says what the test is about, one `# key: value`
line each, a long value carried on to lines indented by two spaces or more after the `#`:

| key | says | |
|---|---|---|
| `behaviour` | what OPNsense does that the plugin relies on, in one sentence | required |
| `needs` | what the appliance must have for the test to run | required |
| `restore` | what the test changes, and how it is put back | required |
| `relies` | where the plugin relies on it: the file, and the function or the line | optional |

The body is one `case` on `STEP`, which the runner sets, with `BEHAVIOUR` set to the test's name:

| step | does | exits |
|---|---|---|
| `state` | reads the appliance; keeps, in a directory of its own under `/tmp`, what `restore` will need | 0 when the appliance has what the test needs; 2 when it does not, and the test is skipped |
| `test` | makes the state, measures, judges; its last line of output is the result's line | 0 when the behaviour is the one relied on; 1 when it is not; anything else when it could not be measured |
| `restore` | puts back what `state` kept and takes away what `test` made | 0 when the appliance is as `state` found it |

The runner sends the steps in the order `state`, `test`, `restore`, each with the file on standard
input: what the appliance has and what will be needed to put it back is kept before anything is
changed. Over ssh a step is the line

    env STEP=<step> BEHAVIOUR=<name> lockf -k -t <wait> /tmp/behaviour.lock timeout -k 5 <seconds> sh -s

The root shell on an appliance is csh, and that line is all it is asked to read: the script itself is
always run by `sh`. `timeout` cuts the step on the appliance at `--timeout`, whatever happens to the
ssh session, and the lock makes each step wait there until the one before it has ended: a `restore`
sent after a session that was cut does not run beside a test still going. The file is sent as one
`{ ... } < /dev/null` group, so `sh` has read the whole of it before any of it runs, and a command in
it that reads its standard input - `nc` with nothing piped in, `read`, `cat` with no file - gets
nothing rather than the rest of the script. `restore` is sent after every test that started, whatever
the test answered, a test cut at `--timeout` included, so it must hold wherever the test stopped and
when it is sent twice. A test the appliance lacks something for gets `state` only.

What makes a good one:

- **Its own state, not the appliance's.** A test that needs a connection makes one it controls, in
  jails or on interfaces it creates, rather than reading the traffic that happens to be there. A test
  that has to change the configuration keeps `/conf/config.xml` in `state` and puts it back in
  `restore`, reloading what it changed.
- **Everything back.** The runner checks it: before `state` and after `restore` it reads
  `config.xml`'s checksum, the list of `/conf/backup`, pf's rule and NAT counts, anchors and tables,
  ipfw's rules and dummynet's pipes and queues where they are loaded, the kernel modules, the
  interfaces, the jails, and the daemons - the processes whose parent is init. A test after which any
  of these is not as it was fails, even when the behaviour held: `config` for `config.xml`,
  `leftover` for the rest, with what changed. The runner also keeps its own copy of `config.xml` and
  a tar of `/conf/backup` before `state`, in `/root/behaviour-keep` (`--keep`), and puts back what the
  test did not: `config.xml` by a copy and a rename, with nothing reloaded, and the backups as they
  were - a backup made by a save the test put back is not a failure. The copy is taken away once the
  appliance is back; the empty `/root/behaviour-keep` and the lock file `/tmp/behaviour.lock` stay.
- **Short.** A step that takes longer than `--timeout` (300 seconds unless it is given) is cut on the
  appliance, or by the runner itself with `--local`.
- **Judged in the test.** The figures go in the output, and the verdict is the exit: the runner does
  not read numbers.
- **Plain shell.** FreeBSD's base system and what OPNsense installs are all there is: `sh`, `awk`,
  `nc`, `jail`, `pfctl`, `ipfw` where it is loaded, `configctl`. Python is there too, as OPNsense's own.

Check a plugin's tests without an appliance - the header, the three steps, `sh -n`:

    python3 tools/behaviour/run.py --check <plugin checkout>

## Running them

From a checkout of os-xgs-npu, with the plugin's checkout beside it and an appliance ssh reaches as
root by key:

    python3 tools/behaviour/run.py <plugin checkout> <appliance>
    python3 tools/behaviour/run.py <plugin checkout> <appliance> --only <name>
    python3 tools/behaviour/run.py <plugin checkout> <appliance> --json result.json --log logs/

`<appliance>` is what ssh is given: a name from `~/.ssh/config`, or `root@<address>`. `--ssh` replaces
the ssh command when it needs options of its own, and `--local` runs every step on this machine with
`sh`, for a run on the appliance itself. Before `state` and after `restore` the runner reads the
appliance's OPNsense version, the plugin's `installed.json` and what is listed under "Everything
back" above. An appliance it cannot read before a test gets nothing sent, and the test fails as
`look`; one it cannot read after leaves the runner's copy of `config.xml` where `--keep` says, and the
test fails as `look` too.

It prints one line per test - `PASS`, `FAIL` or `SKIP`, the plugin and the test, and the test's last
line or why it failed - and then the summary in JSON: each test's header, its status, why it failed
(`differs`, `error`, `timeout`, `restore`, `config`, `leftover`, `look`, `keep` or `header`), each
step's exit, what changed and what the runner put back, and what the appliance said before it. It
exits 0 when every test passed, 1 when one failed, 3 when none failed and one was skipped, and 2 when
it was called wrongly.

## The canary

The plan is for one lab appliance to take each OPNsense release before anyone else does, once
[upstream.yml](../.github/workflows/upstream.yml) has seen it and the plugins' files have been checked
against it. After the update it is to run every plugin's behaviour tests on itself:

    python3 tools/behaviour/run.py <plugin checkout> <appliance> --local --json <plugin>.json --log <plugin>/

one plugin at a time, then write the "verified on" record with
[tools/record-update.py](../tools/record-update.py) and either close the release's issue or write in
it every test that did not pass, with its line from the summary. A `SKIP` is written there too: a test
the canary cannot run is a behaviour nobody has checked.
