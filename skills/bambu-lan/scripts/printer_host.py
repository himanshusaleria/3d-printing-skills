# /// script
# requires-python = ">=3.9"
# ///
"""Find a Bambu printer on the home network. Most routers hand out addresses by DHCP, so the IP can change
after a restart; this finds it again.

Order: env BAMBU_IP -> last known IP (cached in ~/.cache/bambu-skills/printer_ip) -> scan this computer's /24
for port 8883 (the printer's MQTT port). Usage: uv run printer_host.py [--scan]
"""
import os, socket
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CACHE = Path.home() / ".cache/bambu-skills/printer_ip"


def _open(ip, port=8883, t=0.6):
    try:
        socket.create_connection((ip, port), t).close()
        return True
    except OSError:
        return False


def _my_prefix():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packet is sent; this just picks the LAN interface
        return s.getsockname()[0].rsplit(".", 1)[0]
    except OSError:
        return None
    finally:
        s.close()


def scan(last=None):
    """Return the first IP on the local /24 networks with port 8883 open (and cache it), else None."""
    prefixes = [p for p in (_my_prefix(), last.rsplit(".", 1)[0] if last else None) if p]
    with ThreadPoolExecutor(64) as ex:
        for prefix in dict.fromkeys(prefixes):
            ips = [f"{prefix}.{i}" for i in range(1, 255)]
            for ip, ok in zip(ips, ex.map(_open, ips)):
                if ok:
                    CACHE.parent.mkdir(parents=True, exist_ok=True)
                    CACHE.write_text(ip)
                    return ip
    return None


def find_host(force=False):
    if os.environ.get("BAMBU_IP"):
        return os.environ["BAMBU_IP"]
    last = CACHE.read_text().strip() if CACHE.exists() else None
    if last and not force and _open(last):
        return last
    ip = scan(last)
    if not ip:
        raise SystemExit("no printer found on port 8883. Is it on, on the same Wi-Fi, in LAN-only + Developer Mode? "
                         "Or set BAMBU_IP. (macOS: allow your terminal under Privacy & Security > Local Network.)")
    return ip


if __name__ == "__main__":
    import sys
    print(find_host(force="--scan" in sys.argv))
