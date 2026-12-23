#!/usr/bin/env python3
"""A tiny stand-in for the two Conjur endpoints lab/test-e2e.sh uses.

    fake_conjur.py PORT API_KEY [HIDDEN_STATUS]

It checks what the real server checks for this flow: the API key in the body of the
authenticate call, the URL-encoded host ID, and the base64 token in the header.
"""
import base64
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT, API_KEY = int(sys.argv[1]), sys.argv[2]
HIDDEN_STATUS = int(sys.argv[3]) if len(sys.argv) > 3 else 404
TOKEN = json.dumps({"protected": "x", "payload": "y", "signature": "z"}).encode()
EXPECTED_HEADER = 'Token token="' + base64.b64encode(TOKEN).decode() + '"'


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body=b""):
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode().strip()
        if self.path == "/authn/myConjurAccount/host%2Flab-app%2Fweb01/authenticate" and body == API_KEY:
            self._send(200, TOKEN)
        else:
            self._send(401)

    def do_GET(self):
        if self.headers.get("Authorization") != EXPECTED_HEADER:
            self._send(401)
        elif self.path == "/secrets/myConjurAccount/variable/lab-app%2Fdb%2Fpassword":
            self._send(200, b"s3cr3t-value")
        else:
            self._send(HIDDEN_STATUS)

    def log_message(self, *args):
        pass


HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
