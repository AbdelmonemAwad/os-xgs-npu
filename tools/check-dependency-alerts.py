#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
"""No release goes out while a dependency finding the policy says it waits for is open.

    python3 tools/check-dependency-alerts.py        checks.yml: on the pull request that releases a version,
                                                    read the repository's Dependabot alerts; on any other
                                                    event, read none and pass
    python3 tools/check-dependency-alerts.py --now  read them whatever the event: by hand, with GH_TOKEN set
                                                    to a token that may read them, or a run started by hand

THE POLICY. docs/dependency-policy.md. An open alert holds a release back when its severity is critical
or high, at any age, or when it has been open longer than its severity's time - moderate 90 days, low
180 (LIMITS below, the page's table, held to each other by tools/test-dependency-alerts.py). A finding
recorded in docs/advisories.md under a heading of its own - its GHSA identifier, or its CVE - does not:
the record says why nothing reaches the code. An alert dismissed on the Security tab without such a
record holds the release back too, whatever its severity: dismissing is not the way past one. An alert
whose severity cannot be read is taken as critical.

WHICH PULL REQUEST RELEASES. The one that changes CHANGELOG.md and whose newest version there
(tools/changelog.py --top) no tag carries yet: the version release.yml tags once it is merged. What it
changes is read from the checked-out merge commit against its first parent (checkout's fetch-depth: 2);
where the commit has one parent, a newest version no tag carries is enough. Where whether the tag
exists cannot be read, the version counts as untagged: the alerts are read rather than let through.

THE ALERTS. GET /repos/{repository}/dependabot/alerts, every page, open and dismissed, with the job's
own token (permissions: vulnerability-alerts: read). Where the alerts cannot be read - no token, no
network, Dependabot alerts turned off - a release fails here: it is not let through unread.

ON EVERY RUN. Every advisory .github/dependency-review-config.yml lets through on a pull request
(allow-ghsas) has its heading in docs/advisories.md: the pull request check is never wider than the
record.
"""

import datetime
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADVISORIES = os.path.join(ROOT, 'docs', 'advisories.md')
CONFIG = os.path.join(ROOT, '.github', 'dependency-review-config.yml')
CHANGELOG_PY = os.path.join(ROOT, 'tools', 'changelog.py')
REPOSITORY = 'AbdelmonemAwad/os-xgs-npu'

# days an alert of each severity may stay open; critical and high hold a release back at any age
LIMITS = {'critical': 14, 'high': 30, 'moderate': 90, 'low': 180}
ALWAYS = ('critical', 'high')
# the alerts' API says "medium" where the advisory database's pages and dependency review say "moderate"
NAMES = {'critical': 'critical', 'high': 'high', 'moderate': 'moderate', 'medium': 'moderate', 'low': 'low'}
DISMISSED = ('dismissed', 'auto_dismissed')
ID = re.compile(r'\b(GHSA(?:-[0-9a-z]{4}){3}|CVE-\d{4}-\d{4,})\b', re.I)
HEADING = re.compile(r'^#{2,4}\s+(.*)$', re.M)
NEXT = re.compile(r'<([^>]+)>;\s*rel="next"')


def read_config(text):
    """The dependency review's configuration, of the plain form it is written in: `key: value`, and
    `key:` over lines of `  - item`. {key: str or bool or [str]}. Comments and blank lines are skipped."""
    out, key = {}, None
    for raw in text.splitlines():
        line = raw.split(' #', 1)[0].rstrip() if not raw.lstrip().startswith('#') else ''
        if not line.strip():
            continue
        item = re.match(r'^\s+-\s+(.*)$', line)
        if item and key is not None:
            if not isinstance(out[key], list):
                out[key] = []
            out[key].append(item.group(1).strip().strip('\'"'))
            continue
        pair = re.match(r'^([A-Za-z0-9_-]+):\s*(.*)$', line)
        if not pair:
            raise ValueError('a line not of the form "key: value" or "  - item": %r' % raw)
        key, value = pair.group(1), pair.group(2).strip().strip('\'"')
        out[key] = {'true': True, 'false': False}.get(value, value) if value else []
    return out


def recorded(text):
    """The advisories docs/advisories.md records, each under a heading of its own: {'GHSA-...', 'CVE-...'},
    upper case."""
    return {m.group(1).upper() for h in HEADING.finditer(text or '') for m in [ID.match(h.group(1).strip())] if m}


def severity_of(alert):
    """critical, high, moderate or low; critical where the alert gives none that can be read."""
    for part in ('security_advisory', 'security_vulnerability'):
        name = NAMES.get(str(((alert.get(part) or {}).get('severity')) or '').lower())
        if name:
            return name
    return 'critical'


def ids_of(alert):
    """The alert's advisory identifiers, upper case: its GHSA and its CVE where it has one."""
    adv = alert.get('security_advisory') or {}
    out = [str(adv.get(k)).upper() for k in ('ghsa_id', 'cve_id') if adv.get(k)]
    for ident in adv.get('identifiers') or []:
        value = str(ident.get('value') or '').upper()
        if value and value not in out:
            out.append(value)
    return out


def age_days(alert, today):
    """Whole days since the alert was opened, or None where its date cannot be read."""
    try:
        opened = datetime.datetime.strptime(str(alert.get('created_at'))[:10], '%Y-%m-%d').date()
    except ValueError:
        return None
    return (today - opened).days


def describe(alert, severity, age):
    dep = alert.get('dependency') or {}
    pkg = dep.get('package') or {}
    ids = ids_of(alert)
    return '#%s %s (%s; %s %s, %s), %s' % (
        alert.get('number', '?'), ids[0] if ids else 'no advisory identifier', severity,
        pkg.get('ecosystem') or '?', pkg.get('name') or '?', dep.get('manifest_path') or '?',
        'opened %d days ago' % age if age is not None else 'opened on a day that cannot be read')


def judge(alerts, today, records):
    """(passed, lines to print) for the repository's alerts on the day a release is made."""
    lines, passed, counted = [], True, 0
    for alert in alerts:
        state = str(alert.get('state') or '')
        if state != 'open' and state not in DISMISSED:
            continue
        counted += 1
        severity = severity_of(alert)
        age = age_days(alert, today)
        text = describe(alert, severity, age)
        mine = [i for i in ids_of(alert) if i in records]
        if mine:
            lines.append('  %s, %s: recorded in docs/advisories.md as %s' % (text, state, mine[0]))
            continue
        if state in DISMISSED:
            passed = False
            lines.append('  HOLDS THE RELEASE: %s, %s without a record - an alert is dismissed only once '
                         'docs/advisories.md records it' % (text, state))
            continue
        if severity in ALWAYS:
            passed = False
            lines.append('  HOLDS THE RELEASE: %s - %s is fixed before any release, or recorded in '
                         'docs/advisories.md (within %d days)' % (text, severity, LIMITS[severity]))
        elif age is None or age > LIMITS[severity]:
            passed = False
            lines.append('  HOLDS THE RELEASE: %s - past the %d days a %s alert may stay open' % (
                text, LIMITS[severity], severity))
        else:
            lines.append('  %s, open: %d of its %d days left' % (text, LIMITS[severity] - age, LIMITS[severity]))
    head = '%d alerts open or dismissed' % counted if counted else 'no alert open or dismissed'
    if passed:
        return True, [head + ': nothing holds the release back'] + lines
    return False, [head + ':'] + lines + [
        'A release waits for these (docs/dependency-policy.md, "Before a release"): move the dependency to a',
        'version its advisory does not name, replace or remove it, or record in docs/advisories.md, under the',
        'advisory\'s own heading, why nothing reaches its code - then run this check again.']


def unrecorded_allowances(config, records):
    """The advisories the configuration lets through on a pull request with no heading in advisories.md."""
    allowed = config.get('allow-ghsas') or []
    if isinstance(allowed, str):
        allowed = [a.strip() for a in allowed.split(',') if a.strip()]
    return [a for a in allowed if a.upper() not in records]


def is_release(changed, top, tagged):
    """Whether a pull request releases a version: it changes CHANGELOG.md (changed: its files, or None where
    they cannot be read), the newest version there is top, and tagged says whether a tag carries it (None:
    cannot be read, which counts as not)."""
    if changed is not None and 'CHANGELOG.md' not in changed:
        return False
    return bool(top) and tagged is not True


def next_link(header):
    """The next page's URL from a Link header, or None."""
    m = NEXT.search(header or '')
    return m.group(1) if m else None


def git(*args):
    return subprocess.run(['git', '-C', ROOT] + list(args), capture_output=True, text=True, timeout=60)


def changed_files():
    """What the checked-out merge commit changes against its first parent, or None where HEAD is no merge."""
    try:
        parents = git('rev-list', '--parents', '-n', '1', 'HEAD').stdout.split()
        if len(parents) != 3:
            return None
        diff = git('diff', '--name-only', parents[1], parents[0])
    except (OSError, subprocess.SubprocessError):
        return None
    return [f for f in diff.stdout.splitlines() if f] if diff.returncode == 0 else None


def newest_version():
    r = subprocess.run([sys.executable, CHANGELOG_PY, '--top'], capture_output=True, text=True, timeout=60)
    return r.stdout.strip() if r.returncode == 0 else ''


def tag_exists(version):
    """True or False from the repository's own tags (git ls-remote origin), None where they cannot be read."""
    try:
        r = git('ls-remote', '--tags', 'origin', 'refs/tags/v%s' % version)
    except (OSError, subprocess.SubprocessError):
        return None
    return bool(r.stdout.strip()) if r.returncode == 0 else None


def read_alerts(repository):
    token = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if not token:
        raise OSError('no token: GH_TOKEN or GITHUB_TOKEN')
    url = ('https://api.github.com/repos/%s/dependabot/alerts?state=open,dismissed,auto_dismissed&per_page=100'
           % repository)
    out = []
    for _ in range(100):
        req = urllib.request.Request(url, headers={
            'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
            'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'os-xgs-npu check-dependency-alerts'})
        with urllib.request.urlopen(req, timeout=30) as r:
            page = json.loads(r.read())
            url = next_link(r.headers.get('Link'))
        if not isinstance(page, list):
            raise ValueError('the API answered with no list of alerts')
        out.extend(page)
        if not url:
            return out
    raise ValueError('more than 100 pages of alerts')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def main(argv):
    records = recorded(read(ADVISORIES))
    config = read_config(read(CONFIG))
    wide = unrecorded_allowances(config, records)
    for ghsa in wide:
        print('FAILED: %s is let through by .github/dependency-review-config.yml (allow-ghsas) and has no '
              'heading in docs/advisories.md' % ghsa)
    if not wide:
        print('every advisory the pull request check lets through is recorded in docs/advisories.md (%d)'
              % len(config.get('allow-ghsas') or []))

    event = os.environ.get('GITHUB_EVENT_NAME', '')
    if '--now' not in argv and event != 'workflow_dispatch':
        if event != 'pull_request':
            print('not a pull request (%s): a release is made from its pull request, where the alerts are read'
                  % (event or 'no event'))
            return 1 if wide else 0
        changed = changed_files()
        top = newest_version() if changed is None or 'CHANGELOG.md' in changed else ''
        tagged = tag_exists(top) if top else None
        if not is_release(changed, top, tagged):
            print('this pull request releases nothing%s: no alert read' % (
                ' (CHANGELOG.md unchanged)' if changed is not None and 'CHANGELOG.md' not in changed
                else ' (v%s is tagged)' % top if top else ' (no released version in CHANGELOG.md)'))
            return 1 if wide else 0
        print('this pull request releases %s%s: the alerts are read' % (
            top, '' if tagged is False else ' (whether its tag exists could not be read)'))
    repository = os.environ.get('GITHUB_REPOSITORY') or REPOSITORY
    try:
        alerts = read_alerts(repository)
    except (OSError, urllib.error.URLError, ValueError) as e:
        print('FAILED: the Dependabot alerts of %s could not be read (%s). The job reads them with its own token '
              'and "vulnerability-alerts: read"; by hand, GH_TOKEN must be a token that may read them. A release '
              'is not let through unread.' % (repository, e))
        return 1
    passed, lines = judge(alerts, datetime.datetime.now(datetime.timezone.utc).date(), records)
    print('\n'.join(lines))
    return 0 if passed and not wide else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
