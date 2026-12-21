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
"""A thank-you, once, to each person whose first contribution has just landed here.

    python3 tools/thanks.py                         act on the event GitHub Actions hands over: an
                                                    issue's, or a push of main, for the pull request
                                                    it merged
    python3 tools/thanks.py --number N [--dry-run]  look at issue or pull request N as it stands now
                                                    (what the workflow's manual run does); with
                                                    --dry-run, say what would be written, write nothing

What counts, and only the first time for each person:

    a report from the appliance form (label compatibility) or the measurement form (label hardware),
    the moment it is opened;
    an issue closed as completed - a problem reported and solved - for whoever opened it;
    a pull request merged, for whoever wrote it - seen in the push of main that merged it, so a
    fork's pull request too (thanks.yml says why).

Nobody is thanked twice: the label `thanked` goes on the issue or pull request that was answered, and
anybody who has one so labelled here already is passed over. The repository's own account and bots
are never thanked. The comment is written by github-actions[bot], so it reads as what it is.
"""

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

REPO = os.environ.get('GITHUB_REPOSITORY', 'AbdelmonemAwad/os-xgs-npu')
OWNER = 'AbdelmonemAwad'
LABEL = 'thanked'
REPORT_LABELS = {'compatibility', 'hardware'}
MARK = '<!-- thanks -->'
AUTOMATED = '<sub>This is an automated message.</sub>'
VIDEOS = 'https://www.youtube.com/@npuforge'
TAIL = ('If it is useful to you, a \u2b50 helps other owners find it, and the videos are at '
        + VIDEOS)
TEXT = {
    'report': 'Thank you, @{login} - reports from real appliances are what this project is built on. '
              + TAIL,
    'merged': 'Thank you, @{login} - contributions like this one are what this project is built on. '
              + TAIL,
}


def api(method, path, body=None):
    """GitHub's REST API with the workflow's token; the decoded answer, or None for an empty one."""
    req = urllib.request.Request(
        'https://api.github.com' + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
                 'Accept': 'application/vnd.github+json',
                 'X-GitHub-Api-Version': '2022-11-28',
                 'User-Agent': 'os-xgs-npu thanks'})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
    return json.loads(raw) if raw else None


def contribution(event_name, event):
    """(number, user, kind, labels) for the contribution this event completes, or None."""
    action = event.get('action')
    if event_name == 'issues':
        issue = event.get('issue') or {}
        if 'pull_request' in issue:
            return None
        labels = {l['name'] for l in issue.get('labels', [])}
        if action == 'opened' and labels & REPORT_LABELS:
            return issue['number'], issue['user'], 'report', labels
        if action == 'closed' and issue.get('state_reason') == 'completed':
            return issue['number'], issue['user'], 'report', labels
        return None
    if event_name == 'pull_request':
        pr = event.get('pull_request') or {}
        if action == 'closed' and pr.get('merged'):
            return pr['number'], pr['user'], 'merged', {l['name'] for l in pr.get('labels', [])}
    return None


def as_event(number, call):
    """Issue or pull request N as it stands now, written as the event that would have completed it."""
    issue = call('GET', '/repos/%s/issues/%d' % (REPO, number))
    if 'pull_request' in issue:
        pr = call('GET', '/repos/%s/pulls/%d' % (REPO, number))
        return 'pull_request', {'action': 'closed', 'pull_request': pr}
    if issue.get('state') == 'closed':
        return 'issues', {'action': 'closed', 'issue': issue}
    return 'issues', {'action': 'opened', 'issue': issue}


def pushed(event, call):
    """The numbers of the pull requests a push of main merged. GitHub answers, for a commit of the
    default branch, with the pull request that brought it in, and with none for a commit pushed by
    itself; one not merged is passed over. Nothing is asked for a push that names no commit."""
    sha = event.get('after') or ''
    if not re.fullmatch(r'[0-9a-f]{40}', sha) or not sha.strip('0'):
        return []
    found = call('GET', '/repos/%s/commits/%s/pulls' % (REPO, sha)) or []
    return [p['number'] for p in found
            if isinstance(p, dict) and p.get('merged_at') and isinstance(p.get('number'), int)]


def act(event_name, event, call, dry_run=False, say=print):
    """The event GitHub Actions handed over: a push of main as each pull request it merged, as that
    stands now; any other as it is."""
    if event_name != 'push':
        run(event_name, event, call, dry_run=dry_run, say=say)
        return
    numbers = pushed(event, call)
    if not numbers:
        say('this push merged no pull request')
    for number in numbers:
        found_name, found = as_event(number, call)
        run(found_name, found, call, dry_run=dry_run, say=say)


def thanked_before(login, call):
    """Whether an issue or pull request of login's here carries the label, open or closed. Asked of the
    issues themselves: until 2026-11-06 it was asked of the search, whose index takes a while to see a
    label just put on, so one person's second contribution, right after the first, could find nobody
    thanked and be thanked again."""
    query = urllib.parse.urlencode({'creator': login, 'labels': LABEL, 'state': 'all', 'per_page': 1})
    return bool(call('GET', '/repos/%s/issues?%s' % (REPO, query)))


def run(event_name, event, call, dry_run=False, say=print):
    found = contribution(event_name, event)
    if found is None:
        say('nothing in this event to thank anybody for')
        return
    number, user, kind, labels = found
    login = user.get('login', '')
    if login == OWNER or user.get('type') == 'Bot' or login.endswith('[bot]'):
        say('#%d is by %s, who is not thanked' % (number, login))
        return
    if LABEL in labels or thanked_before(login, call):
        say('@%s has been thanked before' % login)
        return
    body = TEXT[kind].format(login=login) + '\n\n' + AUTOMATED + '\n\n' + MARK
    if dry_run:
        say('would write on #%d:\n%s' % (number, body))
        return
    call('POST', '/repos/%s/issues/%d/comments' % (REPO, number), {'body': body})
    call('POST', '/repos/%s/issues/%d/labels' % (REPO, number), {'labels': [LABEL]})
    say('thanked @%s on #%d' % (login, number))


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0],
                                epilog='thanks.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)',
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--number', type=int)
    p.add_argument('--dry-run', action='store_true')
    a = p.parse_args()
    # The text carries a star; a console that is not UTF-8 would stop on it.
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if a.number:
        event_name, event = as_event(a.number, api)
    else:
        event_name = os.environ.get('GITHUB_EVENT_NAME', '')
        with open(os.environ['GITHUB_EVENT_PATH'], encoding='utf-8') as f:
            event = json.load(f)
    act(event_name, event, api, dry_run=a.dry_run)
    return 0


if __name__ == '__main__':
    sys.exit(main())
