"""One-way health reports for the packaged recorder. No remote actions or logs."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

import psutil
import requests


HUB = 'https://server.hhan24.org'
WATCH = '--recorder-health'


def launch_monitor(root):
    if not getattr(sys, 'frozen', False):
        return
    env = os.environ.copy()
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    env.pop('CAMBIDA_UPDATE_TOKEN', None)
    subprocess.Popen([sys.executable, WATCH, str(os.getpid())], cwd=root, env=env,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     close_fds=True)


def configuration(root):
    config = json.loads((root / 'config.json').read_text(encoding='utf-8-sig'))
    if not isinstance(config, dict):
        raise ValueError('Invalid configuration')
    return config


def report(root, state, session):
    config = configuration(root)
    domain = str(config.get('cloudflare_bound_subdomain') or '').strip().lower()
    if (not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.hhan24\.org', domain)
            or str(config.get('cloudflare_subdomain') or '').strip().lower() != domain
            or str(config.get('controlhub_url') or HUB).rstrip('/') != HUB):
        return False
    machine = (root / 'controlhub_machine_id.txt').read_text(encoding='utf-8-sig').strip()
    tunnel = (root / 'tunnel_token.txt').read_text(encoding='utf-8-sig').strip()
    version = (root / 'RELEASE_VERSION.txt').read_text(encoding='utf-8-sig').strip()
    if not machine or not tunnel or not re.fullmatch(r'\d+\.\d+\.\d+', version, re.ASCII):
        return False
    timestamp = time.time_ns() // 1_000_000
    key = hmac.digest(tunnel.encode(), f'cambida-kn-v1\n{domain}\n{machine}'.encode(), 'sha256')
    message = f'health:{timestamp}:{version}:{state}'
    data = {'domain': domain, 'timestamp': timestamp, 'version': version, 'state': state,
            'installation': hashlib.sha256(f'{domain}\n{machine}'.encode()).hexdigest(),
            'proof': hmac.digest(key, message.encode(), 'sha256').hex()}
    # Ignore the response body. Nothing on this channel is interpreted as an instruction.
    with session.post(HUB + '/api/cambida/health', json=data, timeout=4,
                      allow_redirects=False, stream=True) as response:
        return response.status_code == 204


def record(root, state, session):
    try:
        folder = root / 'logs'
        folder.mkdir(exist_ok=True)
        with (folder / 'recorder-health.log').open('a', encoding='utf-8') as log:
            log.write(time.strftime('%Y-%m-%d %H:%M:%S ') + state + '\n')
    except OSError:
        pass
    try:
        return report(root, state, session)
    except (ValueError, OSError, requests.RequestException):
        return False


def ping(root, pid, session):
    try:
        port = int(configuration(root).get('server_port') or 8000)
        if not 1 <= port <= 65535:
            return False
        with session.get(f'http://127.0.0.1:{port}/api/ping', headers={'X-Recorder-Check': '1'},
                         timeout=2, allow_redirects=False, stream=True) as response:
            return response.status_code == 200 and response.headers.get('X-Recorder-Pid') == str(pid)
    except (TypeError, ValueError, OSError, requests.RequestException):
        return False


def watch(root, parent, session, clock=time.monotonic):
    started = clock()
    ready = False
    misses = 0
    last = None
    next_report = 0
    while True:
        now = clock()
        if ping(root, parent.pid, session):
            ready, misses = True, 0
            state = 'responding'
        else:
            misses += 1
            if not ready:
                state = 'startup_timeout' if now - started >= 90 else None
            else:
                state = 'unresponsive' if misses >= 3 else None
        if state and (state != last or now >= next_report):
            sent = record(root, state, session)
            last = state
            next_report = now + (60 if not sent else 120 if state != 'responding' else 900)
        try:
            code = parent.wait(timeout=10)
        except psutil.TimeoutExpired:
            continue
        if code == 0:
            state = 'stopped'
        else:
            state = 'exited' if ready else 'startup_failed'
        record(root, state, session)
        return


def run_monitor(root, pid):
    parent = psutil.Process().parent()
    if parent is None or parent.pid != pid or Path(parent.exe()).resolve() != Path(sys.executable).resolve():
        return
    with requests.Session() as session:
        session.trust_env = False
        watch(root, parent, session)


def startup_failure(root):
    with requests.Session() as session:
        session.trust_env = False
        record(root, 'startup_failed', session)
