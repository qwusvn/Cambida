"""Read-only ControlHub probe. No command dispatch or separate listener."""
import hashlib
import hmac
from pathlib import Path
import re
import time


def kn_status(header, host, config, base_dir, version, tunnel_online):
    """Return only a signed, fresh Cambida status for this installation."""
    match = re.fullmatch(r"(\d{10})\.([a-f0-9]{32})\.([a-f0-9]{64})", header, re.ASCII)
    if not match or abs(int(time.time()) - int(match[1])) > 60:
        return None
    # ControlHub configures cloudflared to rewrite Host to 127.0.0.1:<port>.
    # Sign the locally bound public name, never an untrusted forwarded header.
    domain = str(config.get("cloudflare_bound_subdomain") or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.hhan24\.org", domain):
        return None
    if host not in (domain, "127.0.0.1") or str(config.get("cloudflare_subdomain") or "").strip().lower() != domain:
        return None
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2,3}", version) or len(version) > 32:
        return None
    try:
        base = Path(base_dir)
        machine = (base / "controlhub_machine_id.txt").read_text(encoding="utf-8-sig").strip()
        token = (base / "tunnel_token.txt").read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeError):
        return None
    if not machine or not token:
        return None
    # Bind both the challenge and the reply to the assigned tunnel and installation.
    key = hmac.digest(token.encode(), f"cambida-kn-v1\n{domain}\n{machine}".encode(), "sha256")
    nonce = f"{match[1]}.{match[2]}"
    expected = hmac.new(key, f"request:{nonce}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, match[3]):
        return None
    online = bool(tunnel_online)
    message = f"response:{nonce}:{version}:{int(online)}"
    proof = hmac.new(key, message.encode(), hashlib.sha256).hexdigest()
    return {"version": version, "tunnelOnline": online, "proof": proof}
