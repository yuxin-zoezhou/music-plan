"""Supervisor entrypoint launcher for A5 Choir Studio & Sync Server on port 18902 (127.0.0.1 + Tailscale IP)."""
from __future__ import annotations

import os
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mp.sync_bridge import create_a5_server  # noqa: E402


def _read_tailscale_ip() -> str:
    env_ip = os.environ.get("LIFE_TAILSCALE_IP", "").strip()
    if env_ip:
        return env_ip
    env_file = ROOT.parent / "life" / ".env"
    if env_file.is_file():
        for ln in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
            if ln.startswith("LIFE_TAILSCALE_IP="):
                return ln.split("=", 1)[1].strip()
    return ""


if __name__ == "__main__":
    hosts = ["127.0.0.1"]
    ts_ip = _read_tailscale_ip()
    if ts_ip and ts_ip not in hosts:
        hosts.append(ts_ip)
    servers = [create_a5_server(host=h, port=18902) for h in hosts]
    for srv in servers[1:]:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        servers[0].serve_forever()
    except KeyboardInterrupt:
        for srv in servers:
            srv.server_close()
