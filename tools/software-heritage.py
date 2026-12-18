#!/usr/bin/env python3
#
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
#
"""Ask Software Heritage to save a repository now: once a release is published, a copy of it, dated.

    python3 tools/software-heritage.py https://github.com/AbdelmonemAwad/<repository>

Software Heritage keeps the source of public repositories for good, each visit with its date and its
identifiers (SWHIDs). Its "save code now" API takes a request for a visit, anonymously - 10 an hour
from one address, and 120 reads (X-RateLimit-Limit, 2026-12-02) - and the visit follows within
minutes or hours, as its queue allows:

    POST https://archive.softwareheritage.org/api/1/origin/save/git/url/<repository>/

The answer says whether the request was taken (save_request_status: accepted, rejected, pending) and
where its task stands (save_task_status); request_url is where its outcome is read later. It is said
here, a line each, for the run's log, and in one line in the run's summary (GITHUB_STEP_SUMMARY), where
a save that did not go through is seen without opening the log.

Every request names its client (USER_AGENT): the archive answers Python's own "Python-urllib/3.x" with
HTTP 403 and a page pointing to its users' ethical charter, to a GET and a POST alike, so a request
without it would never be taken.

    python3 tools/software-heritage.py --status https://github.com/AbdelmonemAwad/<repository>

reads, and changes nothing: the save requests the archive holds for the repository (a GET of the same
address), the newest said a line each - its date, its status, its task's, the visit's date and its
snapshot's SWHID once there is one. Exit 0 when there is one, 1 when there is none or no answer. A
release's save is checked this way, after the archive's queue has reached it.

AN ARCHIVE'S ERROR NEVER FAILS A RELEASE. A refusal, a limit reached, an answer that is not JSON, no
answer at all: each is said as a warning, and a save exits 0 - the release is out whatever the archive
says. A limit reached or a server's error is asked again, TRIES times WAIT seconds apart. Only a call
without a repository's address is an error (64).

released.yml runs this for os-xgs-npu, and plugin-archive.yml for each plugin, when a release is
published.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = 'https://archive.softwareheritage.org/api/1'
TRIES = 3
WAIT = 30
TIMEOUT = 60
ORIGIN = 'software-heritage.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)'
USER_AGENT = 'os-xgs-npu-release (+https://github.com/AbdelmonemAwad/os-xgs-npu)'


def warn(text):
    print('::warning::Software Heritage: %s' % text)
    summary('Software Heritage: %s' % text)


def summary(text):
    """One line in the run's summary, when the run has one (GitHub Actions)."""
    path = os.environ.get('GITHUB_STEP_SUMMARY')
    if not path:
        return
    try:
        with open(path, 'a', encoding='utf-8') as f:
            f.write(text + '\n')
    except OSError:
        pass


def save_url(api, origin, visit_type='git'):
    return '%s/origin/save/%s/url/%s/' % (api.rstrip('/'), visit_type, urllib.parse.quote(origin, safe=':/'))


def ask(url, timeout, method='POST'):
    """(HTTP status, body, the rate limit's remaining count or None); status 0 when nothing answered."""
    request = urllib.request.Request(url, data=b'' if method == 'POST' else None, method=method,
                                     headers={'Accept': 'application/json', 'User-Agent': USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return answer.status, answer.read(), answer.headers.get('X-RateLimit-Remaining')
    except urllib.error.HTTPError as error:
        return error.code, error.read(), error.headers.get('X-RateLimit-Remaining')
    except (urllib.error.URLError, OSError, ValueError) as error:
        return 0, str(getattr(error, 'reason', error)).encode(), None


def save(origin, api=API, tries=TRIES, wait=WAIT, timeout=TIMEOUT):
    """Ask, and say what came back. Returns True when the request was taken, False otherwise."""
    for attempt in range(1, tries + 1):
        status, body, remaining = ask(save_url(api, origin), timeout)
        again = status == 0 or status == 429 or status >= 500
        if again and attempt < tries:
            print('Software Heritage: %s for %s; asked again in %d s'
                  % ('no answer (%s)' % body.decode(errors='replace')[:200] if status == 0 else 'HTTP %d' % status,
                     origin, wait))
            time.sleep(wait)
            continue
        break
    if status == 0:
        warn('no answer for %s: %s' % (origin, body.decode(errors='replace')[:200]))
        return False
    if status != 200:
        detail = body.decode(errors='replace').strip().replace('\n', ' ')[:300]
        warn('HTTP %d for %s%s' % (status, origin, ': ' + detail if detail else ''))
        return False
    try:
        saved = json.loads(body)
    except ValueError:
        warn('an answer for %s that is not JSON' % origin)
        return False
    if not isinstance(saved, dict):
        warn('an answer for %s that is not a request: %s' % (origin, type(saved).__name__))
        return False
    print('Software Heritage: the save of %s %s, its task %s' % (
        saved.get('origin_url', origin), saved.get('save_request_status', '?'), saved.get('save_task_status', '?')))
    for key in ('save_request_date', 'visit_date', 'visit_status', 'snapshot_swhid', 'note', 'request_url'):
        if saved.get(key):
            print('  %s: %s' % (key, saved[key]))
    if remaining is not None:
        print('  requests left this hour from this address: %s' % remaining)
    if saved.get('save_request_status') == 'rejected':
        warn('the save of %s was rejected' % origin)
        return False
    summary('Software Heritage: the save of %s %s, its task %s%s' % (
        saved.get('origin_url', origin), saved.get('save_request_status', '?'), saved.get('save_task_status', '?'),
        '; its outcome: %s' % saved['request_url'] if saved.get('request_url') else ''))
    return True


def status(origin, api=API, timeout=TIMEOUT):
    """The newest save request the archive holds for the repository, said a line each; changes nothing.
    Returns True when there is one."""
    code, body, remaining = ask(save_url(api, origin), timeout, method='GET')
    if code == 404:
        print('Software Heritage: no save request for %s' % origin)
        return False
    if code != 200:
        detail = body.decode(errors='replace').strip().replace('\n', ' ')[:300]
        print('Software Heritage: %s for %s%s' % ('no answer' if code == 0 else 'HTTP %d' % code, origin,
                                                 ': ' + detail if detail else ''))
        return False
    try:
        requests = json.loads(body)
    except ValueError:
        print('Software Heritage: an answer for %s that is not JSON' % origin)
        return False
    requests = [r for r in requests if isinstance(r, dict)] if isinstance(requests, list) else []
    if not requests:
        print('Software Heritage: no save request for %s' % origin)
        return False
    newest = max(requests, key=lambda r: (str(r.get('save_request_date') or ''), r.get('id') or 0))
    print('Software Heritage: %d save request(s) for %s; the newest:' % (len(requests), origin))
    for key in ('save_request_date', 'save_request_status', 'save_task_status', 'visit_date', 'visit_status',
                'snapshot_swhid', 'note', 'request_url'):
        if newest.get(key):
            print('  %s: %s' % (key, newest[key]))
    if remaining is not None:
        print('  requests left this hour from this address: %s' % remaining)
    return True


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0], epilog=ORIGIN,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('origin', nargs='?', help="the repository's address, https://github.com/<owner>/<name>")
    ap.add_argument('--api', default=API, help='the API (default: %(default)s)')
    ap.add_argument('--tries', type=int, default=TRIES, help='how often to ask (default: %(default)s)')
    ap.add_argument('--wait', type=int, default=WAIT, help='seconds between them (default: %(default)s)')
    ap.add_argument('--status', action='store_true',
                    help='read the newest save request the archive holds for it, and change nothing')
    a = ap.parse_args(argv)
    if not a.origin or not a.origin.startswith(('https://', 'http://')):
        ap.print_help(sys.stderr)
        return 64
    if a.status:
        return 0 if status(a.origin, a.api) else 1
    save(a.origin, a.api, max(1, a.tries), max(0, a.wait))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
