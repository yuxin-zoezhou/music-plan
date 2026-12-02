"""CLI entrypoint: `python -m mp {verify|landmarks|serve}`."""
from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import webbrowser

from .score_gate import movable_do_landmarks, verify_and_extract_musicxml


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mp", description="Choir Sight-Singing & 5-Step Score Trainer")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_v = sub.add_parser("verify", help="Run deterministic zero-error gate on a MusicXML score")
    p_v.add_argument("xml", type=Path)
    p_v.add_argument("--part", type=int, default=0, help="0=Soprano, 1=Alto, 2=Tenor, 3=Bass")

    p_l = sub.add_parser("landmarks", help="Show Movable-Do visual staff landmarks for key fifths (-6..6)")
    p_l.add_argument("--fifths", type=int, default=0)

    p_s = sub.add_parser("serve", help="Open local browser Sight-Singing & 5-Step Practice Studio")
    p_s.add_argument("--port", type=int, default=8765)
    p_s.add_argument("--no-open", action="store_true")

    args = ap.parse_args(argv)
    if args.cmd == "verify":
        res = verify_and_extract_musicxml(args.xml, part_index=args.part)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1

    if args.cmd == "landmarks":
        print(json.dumps(movable_do_landmarks(args.fifths), ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "serve":
        web_dir = Path(__file__).parent
        srv = ThreadingHTTPServer(("127.0.0.1", args.port), partial(SimpleHTTPRequestHandler, directory=str(web_dir)))
        url = f"http://127.0.0.1:{args.port}/studio.html"
        print(f"Serving Choir Studio at {url} (Ctrl+C to stop)")
        if not args.no_open:
            webbrowser.open(url)
        srv.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
