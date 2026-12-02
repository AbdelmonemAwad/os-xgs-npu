#!/usr/bin/env python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
#
"""tools/software-heritage.py against a stand-in of Software Heritage's API on 127.0.0.1.

The request is a POST to /api/1/origin/save/git/url/<repository>/, and its answer is said a line
each. Then every way it can go wrong - the origin refused (403), the limit reached (429, asked again,
and again until the tries run out), a server's error, an answer that is not JSON, a save rejected, a
port nobody listens on - is a warning, and the exit is 0 every time: an archive's error never fails a
release. Only a call without a repository's address exits 64, its help saying where the tool is from.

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
import threading
import unittest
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


class Stand(http.server.BaseHTTPRequestHandler):
    answers = []        # (status, body) a request, the last one kept
    seen = []           # (method, path) a request

    def do_POST(self):
        Stand.seen.append((self.command, self.path))
        status, body = Stand.answers.pop(0) if len(Stand.answers) > 1 else Stand.answers[0]
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('X-RateLimit-Remaining', '118')
        self.end_headers()
        self.wfile.write(body if isinstance(body, bytes) else json.dumps(body).encode())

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

    def test_accepted(self):
        taken, out = self.run_save([(200, ACCEPTED)])
        self.assertTrue(taken, out)
        self.assertEqual(Stand.seen, [('POST', '/api/1/origin/save/git/url/%s/' % REPO)])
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

    def test_no_address_is_a_usage_error(self):
        r = subprocess.run([sys.executable, TOOL], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 64)
        self.assertIn('software-heritage.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)',
                      r.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
