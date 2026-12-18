#!/usr/bin/env python3
#-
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
"""tools/software-heritage.py against a stand-in of Software Heritage's API on 127.0.0.1.

The stand-in answers Python's own agent ("Python-urllib/3.x") with 403, as the archive does; the
request is a POST to /api/1/origin/save/git/url/<repository>/ that names its client, and its answer is
said a line each, and in a line of the run's summary. Then every way it can go wrong - the origin refused (403), the limit reached (429, asked again,
and again until the tries run out), a server's error, an answer that is not JSON, a save rejected, a
port nobody listens on - is a warning, and the exit is 0 every time: an archive's error never fails a
release. Only a call without a repository's address exits 64, its help saying where the tool is from.
--status reads the save requests with a GET, the newest said, and exits 1 when there are none.

    python3 tools/test-software-heritage.py
"""
import http.server
import importlib.util
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'software-heritage.py')
REPO = 'https://github.com/AbdelmonemAwad/os-demo'

spec = importlib.util.spec_from_file_location('software_heritage', TOOL)
swh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(swh)

ACCEPTED = {'id': 7, 'origin_url': REPO, 'visit_type': 'git', 'save_request_date': '2026-12-02T10:00:00+00:00',
            'save_request_status': 'accepted', 'save_task_status': 'not yet scheduled', 'visit_date': None,
            'visit_status': None, 'note': None, 'snapshot_swhid': None,
            'request_url': 'https://archive.softwareheritage.org/api/1/origin/save/7/'}


REFUSED = b'<html><head><title>403 Forbidden access, please respect the users-ethical-charter</title></head></html>'


class Stand(http.server.BaseHTTPRequestHandler):
    answers = []        # (status, body) a request, the last one kept
    seen = []           # (method, path, User-Agent) a request

    def answer(self):
        agent = self.headers.get('User-Agent', '')
        Stand.seen.append((self.command, self.path, agent))
        if agent.startswith('Python-urllib'):
            # the archive's own answer to Python's default agent, 2026-12-02
            status, body = 403, REFUSED
        else:
            status, body = Stand.answers.pop(0) if len(Stand.answers) > 1 else Stand.answers[0]
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('X-RateLimit-Remaining', '118')
        self.end_headers()
        self.wfile.write(body if isinstance(body, bytes) else json.dumps(body).encode())

    do_POST = answer
    do_GET = answer

    def log_message(self, *args):
        pass


class Save(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.HTTPServer(('127.0.0.1', 0), Stand)
        cls.api = 'http://127.0.0.1:%d/api/1' % cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def run_save(self, answers, api=None, tries=3):
        Stand.answers = list(answers)
        Stand.seen = []
        out = io.StringIO()
        with redirect_stdout(out):
            taken = swh.save(REPO, api or self.api, tries=tries, wait=0, timeout=5)
        return taken, out.getvalue()

    def test_python_default_agent_is_refused(self):
        # the stand-in, as the archive: a request that does not name its client is refused
        Stand.answers = [(200, ACCEPTED)]
        request = urllib.request.Request(self.api + '/origin/save/git/url/%s/' % REPO, data=b'', method='POST')
        with self.assertRaises(urllib.error.HTTPError) as refused:
            urllib.request.urlopen(request, timeout=5)
        self.assertEqual(refused.exception.code, 403)
        refused.exception.close()

    def test_accepted(self):
        taken, out = self.run_save([(200, ACCEPTED)])
        self.assertTrue(taken, out)
        self.assertEqual(Stand.seen, [('POST', '/api/1/origin/save/git/url/%s/' % REPO, swh.USER_AGENT)])
        self.assertTrue(swh.USER_AGENT.startswith('os-xgs-npu-release ('), swh.USER_AGENT)
        self.assertIn('the save of %s accepted, its task not yet scheduled' % REPO, out)
        self.assertIn('request_url: https://archive.softwareheritage.org/api/1/origin/save/7/', out)
        self.assertIn('requests left this hour from this address: 118', out)
        self.assertNotIn('::warning::', out)

    def test_refused_is_a_warning_asked_once(self):
        taken, out = self.run_save([(403, {'exception': 'ForbiddenExc', 'reason': 'blocked'})])
        self.assertFalse(taken)
        self.assertEqual(len(Stand.seen), 1)
        self.assertIn('::warning::Software Heritage: HTTP 403 for %s' % REPO, out)

    def test_limit_reached_asked_again(self):
        taken, out = self.run_save([(429, {'reason': 'throttled'}), (200, ACCEPTED)])
        self.assertTrue(taken, out)
        self.assertEqual(len(Stand.seen), 2)
        self.assertIn('HTTP 429 for %s; asked again' % REPO, out)
        taken, out = self.run_save([(503, b'')], tries=3)
        self.assertFalse(taken)
        self.assertEqual(len(Stand.seen), 3)
        self.assertIn('::warning::Software Heritage: HTTP 503 for %s' % REPO, out)

    def test_not_json_and_rejected(self):
        taken, out = self.run_save([(200, b'<html>maintenance</html>')])
        self.assertFalse(taken)
        self.assertIn('not JSON', out)
        taken, out = self.run_save([(200, dict(ACCEPTED, save_request_status='rejected', note='not public'))])
        self.assertFalse(taken)
        self.assertIn('note: not public', out)
        self.assertIn('::warning::Software Heritage: the save of %s was rejected' % REPO, out)

    def test_nobody_listening(self):
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
        s.close()
        taken, out = self.run_save([(200, ACCEPTED)], api='http://127.0.0.1:%d/api/1' % port, tries=2)
        self.assertFalse(taken)
        self.assertIn('no answer', out)
        self.assertIn('::warning::Software Heritage: no answer for %s' % REPO, out)

    def test_exit_is_zero_whatever_the_archive_says(self):
        Stand.answers = [(500, b'')]
        r = subprocess.run([sys.executable, TOOL, REPO, '--api', self.api, '--tries', '1'],
                           capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('::warning::', r.stdout)

    def test_the_run_summary_says_it(self):
        fd, summary = tempfile.mkstemp(prefix='summary-')
        os.close(fd)
        try:
            env = dict(os.environ, GITHUB_STEP_SUMMARY=summary)
            for answer, said in ((ACCEPTED, 'Software Heritage: the save of %s accepted, its task not yet '
                                  'scheduled; its outcome: %s' % (REPO, ACCEPTED['request_url'])),
                                 (b'', 'Software Heritage: HTTP 500 for %s' % REPO)):
                Stand.answers = [(200 if answer is ACCEPTED else 500, answer)]
                r = subprocess.run([sys.executable, TOOL, REPO, '--api', self.api, '--tries', '1'],
                                   capture_output=True, text=True, encoding='utf-8', env=env)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                with open(summary, encoding='utf-8') as f:
                    self.assertEqual(f.read().splitlines()[-1], said)
        finally:
            os.unlink(summary)

    def test_status_reads_and_changes_nothing(self):
        older = dict(ACCEPTED, id=5, save_request_date='2026-11-25T20:51:17+00:00', save_task_status='succeeded',
                     visit_date='2026-11-25T20:51:24+00:00', visit_status='full',
                     snapshot_swhid='swh:1:snp:' + '0' * 40,
                     request_url='https://archive.softwareheritage.org/api/1/origin/save/5/')
        newer = dict(older, id=9, save_request_date='2026-12-09T08:00:00+00:00', snapshot_swhid='swh:1:snp:' + '9' * 40,
                     visit_date='2026-12-09T08:01:00+00:00',
                     request_url='https://archive.softwareheritage.org/api/1/origin/save/9/')
        Stand.answers = [(200, [older, newer])]
        Stand.seen = []
        r = subprocess.run([sys.executable, TOOL, '--status', REPO, '--api', self.api],
                           capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(Stand.seen, [('GET', '/api/1/origin/save/git/url/%s/' % REPO, swh.USER_AGENT)])
        self.assertIn('2 save request(s) for %s; the newest:' % REPO, r.stdout)
        self.assertIn('visit_date: 2026-12-09T08:01:00+00:00', r.stdout)
        self.assertIn('snapshot_swhid: swh:1:snp:' + '9' * 40, r.stdout)
        self.assertNotIn('save/5/', r.stdout)
        Stand.answers = [(404, {'exception': 'NotFoundExc', 'reason': 'No save requests found'})]
        r = subprocess.run([sys.executable, TOOL, '--status', REPO, '--api', self.api],
                           capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('no save request for %s' % REPO, r.stdout)

    def test_no_address_is_a_usage_error(self):
        r = subprocess.run([sys.executable, TOOL], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 64)
        self.assertIn('software-heritage.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)',
                      r.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
