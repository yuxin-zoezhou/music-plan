"""Supervisor entrypoint launcher for A5 Choir Studio & Sync Server on port 18902."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mp.__main__ import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(["serve", "--host", "127.0.0.1", "--port", "18902", "--no-open"]))
