import hashlib
import hmac
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from scripts import build_native
from services import recorder_health as health


class RecorderHealthTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.domain = 'desk.hhan24.org'
        self.cfg = {'cloudflare_subdomain': self.domain, 'cloudflare_bound_subdomain': self.domain,
                    'server_port': 8765, 'cameras': ['private']}
        (self.root / 'config.json').write_text(json.dumps(self.cfg))
        (self.root / 'controlhub_machine_id.txt').write_text('fixture-id')
        (self.root / 'tunnel_token.txt').write_text('fixture-tunnel')
        (self.root / 'RELEASE_VERSION.txt').write_text('2.4.6')
        self.session = MagicMock()
        self.session.post.return_value.__enter__.return_value.status_code = 204

    def simulate(self, responses, exit_code, interval=10):
        parent = MagicMock(pid=101)
        parent.wait.side_effect = [health.psutil.TimeoutExpired(10) for _ in responses[1:]] + [exit_code]
        clock = iter([0] + [i * interval for i in range(len(responses))])
        with patch.object(health, 'ping', side_effect=responses):
            health.watch(self.root, parent, self.session, clock=lambda: next(clock))
        return [call.kwargs['json']['state'] for call in self.session.post.call_args_list]

    def test_misses_recovery_and_abnormal_exit(self):
        self.assertEqual(self.simulate([True, False, True, False, False, False, False, True], 1),
                         ['responding', 'unresponsive', 'responding', 'exited'])

    def test_timeout_before_first_ping_and_startup_failure(self):
        self.assertEqual(self.simulate([False, False, False], 1, 50), ['startup_timeout', 'startup_failed'])

    def test_clean_exit_and_no_secrets(self):
        self.assertEqual(self.simulate([True, True], 0), ['responding', 'stopped'])
        call = self.session.post.call_args
        self.assertEqual(call.args[0], 'https://server.hhan24.org/api/cambida/health')
        self.assertFalse(call.kwargs['allow_redirects'])
        data = call.kwargs['json']
        key = hmac.digest(b'fixture-tunnel', b'cambida-kn-v1\ndesk.hhan24.org\nfixture-id', 'sha256')
        message = f"health:{data['timestamp']}:2.4.6:stopped".encode()
        self.assertEqual(data, {'domain': self.domain, 'timestamp': data['timestamp'], 'state': 'stopped',
                                'version': '2.4.6', 'proof': hmac.digest(key, message, 'sha256').hex(),
                                'installation': hashlib.sha256(b'desk.hhan24.org\nfixture-id').hexdigest()})

    def test_unbound_and_malformed_config_stay_local(self):
        for text in ['{', 'null', json.dumps({**self.cfg, 'cloudflare_bound_subdomain': ''}),
                     json.dumps({**self.cfg, 'controlhub_url': 'https://other.invalid'})]:
            (self.root / 'config.json').write_text(text)
            self.assertFalse(health.record(self.root, 'startup_failed', self.session))
        self.session.post.assert_not_called()
        self.assertIn('startup_failed', (self.root / 'logs/recorder-health.log').read_text())

    def test_only_correct_local_recorder_counts(self):
        response = self.session.get.return_value.__enter__.return_value
        response.status_code = 200
        response.headers = {'X-Recorder-Pid': '123'}
        self.assertFalse(health.ping(self.root, 456, self.session))
        self.assertTrue(health.ping(self.root, 123, self.session))
        self.assertEqual(self.session.get.call_args.args[0], 'http://127.0.0.1:8765/api/ping')
        self.assertFalse(self.session.get.call_args.kwargs['allow_redirects'])

    def test_frozen_launch_only_starts_read_only_monitor(self):
        with patch.object(sys, 'frozen', True, create=True), patch.object(health.subprocess, 'Popen') as start:
            health.launch_monitor(self.root)
            start.assert_called_once()
            self.assertEqual(start.call_args.args[0], [sys.executable, '--recorder-health', str(health.os.getpid())])
        with patch.object(health.psutil, 'Process') as process, patch.object(health, 'watch') as watch:
            process.return_value.parent.return_value.pid = 50
            health.run_monitor(self.root, 12)
            watch.assert_not_called()

    def test_build_rejects_wrong_kn(self):
        fake = self.root / 'kn.exe'
        fake.write_bytes(b'not kn')
        with self.assertRaises(RuntimeError):
            build_native.support_binary(fake)
        self.assertIn('services.recorder_health', build_native.source_modules())
