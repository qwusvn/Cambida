"""Only load the two Flask handlers under test; never initialize the camera app."""
import ast
import hashlib
import hmac
import os
from pathlib import Path
import time
import unittest
from tempfile import TemporaryDirectory

from flask import Flask, jsonify, request
from services.kn_status import kn_status


HOST = 'desk.hhan24.org'
ROOT = Path(__file__).resolve().parents[1]


def isolated_app(base):
    app = Flask(__name__)
    tree = ast.parse((ROOT / '1.py').read_text(encoding='utf-8-sig'))
    tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name in ('api_ping', '_request_public_hostname', 'is_remote_cloudflare_request', '_configured_public_hostname')]
    context = dict(app=app, request=request, jsonify=jsonify, time=time, os=os, kn_status=kn_status,
                   BASE_DIR=base, APP_VERSION='2.4.6', _TUNNEL_ONLINE=False,
                   CONFIG={'cloudflare_subdomain': HOST, 'cloudflare_bound_subdomain': HOST})
    exec(compile(tree, '1.py', 'exec'), context)
    return app.test_client(), context


class KnStatusTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        (self.base / 'controlhub_machine_id.txt').write_text('fixture-id\n')
        (self.base / 'tunnel_token.txt').write_text('fixture-tunnel\n')
        self.client, self.ctx = isolated_app(self.base)
        self.key = hmac.digest(b'fixture-tunnel', f'cambida-kn-v1\n{HOST}\nfixture-id'.encode(), 'sha256')

    def challenge(self, age=0):
        nonce = str(int(time.time()) - age) + '.' + 'c' * 32
        mac = hmac.new(self.key, ('request:' + nonce).encode(), hashlib.sha256).hexdigest()
        return nonce + '.' + mac

    def get(self, challenge, host=HOST):
        return self.client.get('/api/ping', base_url='https://' + host, headers={'X-Cambida-KN': challenge})

    def test_normal_ping_unchanged_and_unsigned_requests_cannot_get_version(self):
        normal = self.client.get('/api/ping')
        self.assertEqual(set(normal.json), {'status', 'time'})
        self.assertEqual(normal.headers['Cache-Control'], 'no-store')
        for bad in ['', 'not-a-probe', self.challenge(90), self.challenge(-90), self.challenge()[:-64] + '0' * 64]:
            denied = self.get(bad)
            self.assertEqual(denied.status_code, 403)
            self.assertEqual(denied.json, {'status': 'unauthorized'})

    def test_reply_binds_version_and_tunnel_health_to_challenge(self):
        for online in [True, False]:
            self.ctx['_TUNNEL_ONLINE'] = online
            header = self.challenge()
            response = self.get(header)
            message = f"response:{header.rsplit('.', 1)[0]}:2.4.6:{int(online)}"
            proof = hmac.digest(self.key, message.encode(), 'sha256').hex()
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers['Cache-Control'], 'no-store')
            self.assertEqual(response.json, {'version': '2.4.6', 'tunnelOnline': online, 'proof': proof})

    def test_pid_is_only_returned_to_local_monitor(self):
        headers = {'X-Recorder-Check': '1'}
        response = self.client.get('/api/ping', headers=headers)
        self.assertEqual(response.headers['X-Recorder-Pid'], str(os.getpid()))
        for options in [{'headers': {**headers, 'CF-Connecting-IP': '203.0.113.1'}},
                        {'headers': headers, 'base_url': 'https://' + HOST},
                        {'headers': headers, 'environ_overrides': {'REMOTE_ADDR': '192.168.1.2'}}, {}]:
            self.assertNotIn('X-Recorder-Pid', self.client.get('/api/ping', **options).headers)

    def test_rebinding_or_missing_local_state_fails_closed(self):
        header = self.challenge()
        self.assertEqual(self.get(header, '127.0.0.1:8000').status_code, 200)
        self.assertEqual(self.get(header, 'another.hhan24.org').status_code, 403)
        self.ctx['CONFIG']['cloudflare_subdomain'] = 'new.hhan24.org'
        self.assertEqual(self.get(header, '127.0.0.1:8000').status_code, 403)
        self.ctx['CONFIG']['cloudflare_subdomain'] = HOST
        self.ctx['CONFIG']['cloudflare_bound_subdomain'] = ''
        self.assertEqual(self.get(header).status_code, 403)
        self.ctx['CONFIG']['cloudflare_bound_subdomain'] = HOST
        (self.base / 'controlhub_machine_id.txt').write_text('other-id')
        self.assertEqual(self.get(header).status_code, 403)
        (self.base / 'controlhub_machine_id.txt').unlink()
        self.assertEqual(self.get(header).status_code, 403)
        self.assertFalse((self.base / 'controlhub_machine_id.txt').exists())
