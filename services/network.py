"""Network and tunnel helper service for Cambida CCTV.

Handles local LAN IP detection, public base URL resolution, and Cloudflare tunnel status.
"""

import ipaddress
import json
import logging
import os
import socket
import time
import requests

logger = logging.getLogger(__name__)

_TUNNEL_ONLINE = True
_TUNNEL_LAST_CHECK = 0
_TUNNEL_CHECK_INTERVAL = 15


def _lan_ipv4(value):
    try:
        ip = ipaddress.IPv4Address(value)
    except ValueError:
        return None
    if (ip.is_private and not ip.is_loopback and not ip.is_unspecified
            and not ip.is_link_local and not ip.is_reserved and not ip.is_multicast):
        return str(ip)
    return None


def get_local_lan_ip(preferred_host=None):
    """Return a LAN IPv4 assigned to this machine, or None when unavailable."""
    preferred = _lan_ipv4(preferred_host)
    default_ip = None
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(0.5)
            s.connect(("8.8.8.8", 80))
            default_ip = _lan_ipv4(s.getsockname()[0])
        if default_ip and (not preferred or preferred == default_ip):
            return default_ip
    except OSError:
        pass

    # Offline LANs may have no default route. Check all addresses, not just
    # the first hostname result (which can be 127.0.0.1).
    fallback_ip = default_ip
    try:
        host_name = socket.gethostname()
        first = _lan_ipv4(socket.gethostbyname(host_name))
        if first:
            if not preferred or first == preferred:
                return first
            fallback_ip = fallback_ip or first
    except OSError:
        pass
    try:
        for *_, address in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = _lan_ipv4(address[0])
            if ip and ip == preferred:
                return ip
            fallback_ip = fallback_ip or ip
    except OSError:
        pass
    return fallback_ip


def get_public_base_url(config_file=None, config_dict=None):
    """Retrieve public base URL (HTTPS) from config file or config dictionary."""
    if config_file and os.path.isfile(config_file):
        try:
            with open(config_file, "r", encoding="utf-8-sig") as f:
                cfg = json.load(f)
                val = (cfg.get("public_base_url") or "").strip().rstrip("/")
                if val:
                    if config_dict is not None:
                        config_dict["public_base_url"] = val
                    return val
        except Exception:
            pass
    if config_dict is not None:
        return (config_dict.get("public_base_url") or "").strip().rstrip("/")
    return ""


def is_tunnel_online(public_base=None):
    """Check if Cloudflare HTTPS tunnel is considered online."""
    global _TUNNEL_ONLINE
    if not public_base:
        return False
    return _TUNNEL_ONLINE


def tunnel_health_loop(get_url_fn, interval=15):
    """Background worker monitoring public tunnel reachability."""
    global _TUNNEL_ONLINE, _TUNNEL_LAST_CHECK
    time.sleep(2)
    while True:
        try:
            public_base = get_url_fn()
            if public_base:
                try:
                    resp = requests.get(f"{public_base}/api/ping", timeout=2.5)
                    _TUNNEL_ONLINE = (resp.status_code == 200)
                except Exception:
                    _TUNNEL_ONLINE = False
            else:
                _TUNNEL_ONLINE = False
            _TUNNEL_LAST_CHECK = time.time()
        except Exception:
            _TUNNEL_ONLINE = False
        time.sleep(interval)
