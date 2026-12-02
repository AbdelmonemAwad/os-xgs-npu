#!/usr/bin/env python3
#
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
#
"""Ask Software Heritage to save a repository now: once a release is published, a copy of it, dated.

    python3 tools/software-heritage.py https://github.com/AbdelmonemAwad/<repository>

Software Heritage keeps the source of public repositories for good, each visit with its date and its
identifiers (SWHIDs). Its "save code now" API takes a request for a visit, anonymously - 120 requests
an hour from one address - and the visit follows within minutes or hours, as its queue allows:

    POST https://archive.softwareheritage.org/api/1/origin/save/git/url/<repository>/

The answer says whether the request was taken (save_request_status: accepted, rejected, pending) and
where its task stands (save_task_status); request_url is where its outcome is read later. It is said
here, a line each, for the run's log.

AN ARCHIVE'S ERROR NEVER FAILS A RELEASE. A refusal, a limit reached, an answer that is not JSON, no
answer at all: each is said as a warning, and this exits 0 - the release is out whatever the archive
says. A limit reached or a server's error is asked again, TRIES times WAIT seconds apart. Only a call
without a repository's address is an error (64).

released.yml runs this for os-xgs-npu, and plugin-archive.yml for each plugin, when a release is
published.
"""
import argparse
import json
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


def warn(text):
    print('::warning::Software Heritage: %s' % text)


def ask(api, origin, timeout):
    """(HTTP status, body, the rate limit's remaining count or None); status 0 when nothing answered."""
    url = '%s/origin/save/git/url/%s/' % (api.rstrip('/'), urllib.parse.quote(origin, safe=':/'))
    request = urllib.request.Request(url, data=b'', method='POST', headers={'Accept': 'application/json'})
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
        status, body, remaining = ask(api, origin, timeout)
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
    return True


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0], epilog=ORIGIN,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('origin', nargs='?', help="the repository's address, https://github.com/<owner>/<name>")
    ap.add_argument('--api', default=API, help='the API (default: %(default)s)')
    ap.add_argument('--tries', type=int, default=TRIES, help='how often to ask (default: %(default)s)')
    ap.add_argument('--wait', type=int, default=WAIT, help='seconds between them (default: %(default)s)')
    a = ap.parse_args(argv)
    if not a.origin or not a.origin.startswith(('https://', 'http://')):
        ap.print_help(sys.stderr)
        return 64
    save(a.origin, a.api, max(1, a.tries), max(0, a.wait))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
