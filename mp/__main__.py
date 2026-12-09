"""CLI entrypoint: `python -m mp {verify|landmarks|generate|export-commercial|serve}`."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import webbrowser

from .batch_factory import export_commercial
from .procedural_gen import generate_sight_reading
from .score_gate import movable_do_landmarks, verify_and_extract_musicxml, verify_score_v3
from .sync_bridge import create_a5_server


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mp", description="A5 Sight-Singing & Choir Master Trainer (v3.3)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_v = sub.add_parser("verify", help="Run deterministic zero-error gate on a MusicXML score")
    p_v.add_argument("xml", type=Path)
    p_v.add_argument("--part", type=int, default=0, help="0=Soprano, 1=Alto, 2=Tenor, 3=Bass")
    p_v.add_argument("--v3", action="store_true", help="Enable v3 soprano range (G3-A5) and leap checks")
    p_v.add_argument("--quarantine-dir", type=Path, default=None)

    p_l = sub.add_parser("landmarks", help="Show Movable-Do visual staff landmarks for key fifths (-6..6)")
    p_l.add_argument("--fifths", type=int, default=0)

    p_g = sub.add_parser("generate", help="Generate a verified procedural sight-reading MusicXML")
    p_g.add_argument("--grade", default="2A")
    p_g.add_argument("--fifths", type=int, default=None)
    p_g.add_argument("--meter", default="6/8")
    p_g.add_argument("--measures", type=int, default=8)
    p_g.add_argument("--seed", type=int, default=42)
    p_g.add_argument("--out", type=Path, default=None)

    p_e = sub.add_parser("export-commercial", help="Export clean-room English static commercial bundle")
    p_e.add_argument("--dist-dir", type=Path, default=None)

    p_s = sub.add_parser("serve", help="Start local 18902 Sight-Singing & Sync Studio")
    p_s.add_argument("--host", default="127.0.0.1")
    p_s.add_argument("--port", type=int, default=18902)
    p_s.add_argument("--no-open", action="store_true")

    args = ap.parse_args(argv)
    if args.cmd == "verify":
        res = (
            verify_score_v3(args.xml, part_index=args.part, quarantine_dir=args.quarantine_dir)
            if args.v3
            else verify_and_extract_musicxml(args.xml, part_index=args.part)
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1

    if args.cmd == "landmarks":
        print(json.dumps(movable_do_landmarks(args.fifths), ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "generate":
        xml = generate_sight_reading(
            grade=args.grade, fifths=args.fifths, meter=args.meter, measures=args.measures, seed=args.seed
        )
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(xml, encoding="utf-8")
            print(f"Wrote {args.out}")
        else:
            print(xml)
        return 0

    if args.cmd == "export-commercial":
        repo_root = Path(__file__).resolve().parent.parent
        res = export_commercial(repo_root, dist_dir=args.dist_dir)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "serve":
        import os
        import threading
        ts_ip = os.environ.get("LIFE_TAILSCALE_IP", "").strip()
        hosts = [args.host] + ([ts_ip] if ts_ip and ts_ip != args.host else [])
        servers = [create_a5_server(host=h, port=args.port) for h in hosts]
        url = f"http://{hosts[0]}:{args.port}/"
        print(f"Serving A5 Choir Studio on {', '.join(f'http://{h}:{args.port}/' for h in hosts)} (Ctrl+C to stop)")
        if not args.no_open:
            webbrowser.open(url)
        threads = [threading.Thread(target=s.serve_forever, daemon=True) for s in servers[1:]]
        for t in threads:
            t.start()
        try:
            servers[0].serve_forever()
        except KeyboardInterrupt:
            for s in servers:
                s.server_close()
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
