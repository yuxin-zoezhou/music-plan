"""A5 v3.3 port 18902 independent HTTP server with Tailscale/loopback guard & idempotent /api/a5/sync."""
from __future__ import annotations

import datetime as dt
import ipaddress
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .procedural_gen import compute_exam_slope, default_progress, evaluate_attempt

TAILSCALE_CGNAT = ipaddress.ip_network("100.64.0.0/10")


def validate_bind_host(host: str) -> str:
    """Strictly allow only 127.0.0.1 and Tailscale private CGNAT (100.64.0.0/10)."""
    cleaned = (host or "").strip()
    if cleaned == "127.0.0.1":
        return cleaned
    try:
        ip = ipaddress.ip_address(cleaned)
    except ValueError as exc:
        raise PermissionError(f"Forbidden bind host '{host}': only 127.0.0.1 or Tailscale 100.x.y.z allowed") from exc
    if ip.version == 4 and ip in TAILSCALE_CGNAT:
        return cleaned
    raise PermissionError(f"Forbidden bind host '{host}': 0.0.0.0, LAN, and public bindings are strictly blocked")


def load_progress(state_path: Path) -> dict[str, Any]:
    if state_path.is_file():
        return json.loads(state_path.read_text(encoding="utf-8"))
    return default_progress()


def save_progress(state_path: Path, data: dict[str, Any]) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(state_path)


def sync_practice_log(
    state_path: Path,
    payload: dict[str, Any],
    *,
    today_iso: str | None = None,
) -> dict[str, Any]:
    """Idempotently merge a mobile/desktop practice log by `log_id` into `state/progress.json`."""
    log_id = str(payload.get("log_id") or "").strip()
    if not log_id:
        raise ValueError("Missing required 'log_id' for idempotent A5 sync")

    day = today_iso or str(payload.get("date") or dt.date.today().isoformat())
    prog = load_progress(state_path)
    if log_id in prog.get("logs", {}):
        return {"ok": True, "deduped": True, "log_id": log_id, "total_logs": len(prog["logs"])}

    prog.setdefault("logs", {})[log_id] = {**payload, "synced_date": day}
    eval_res = evaluate_attempt(prog, payload, day)
    save_progress(state_path, prog)
    slope = compute_exam_slope(prog, day)
    _sync_life_a5_track(state_path, prog, slope, day)
    return {
        "ok": True,
        "deduped": False,
        "log_id": log_id,
        "total_logs": len(prog["logs"]),
        "actions": eval_res["actions"],
        "slope": slope,
    }


def _sync_life_a5_track(state_path: Path, prog: dict[str, Any], slope: dict[str, Any], day: str) -> None:
    """Best-effort sync of A5 practice summary into sibling `life/tracks/A5.md` anchor."""
    try:
        life_a5 = state_path.resolve().parents[2] / "life" / "tracks" / "A5.md"
        if not life_a5.is_file():
            return
        start_tag, end_tag = "<!-- A5_PRACTICE_SYNC_START -->", "<!-- A5_PRACTICE_SYNC_END -->"
        block = (
            f"{start_tag}\n"
            f"### A5 练歌进度自动同步（{day}）\n"
            f"- 累计同步打卡：`{len(prog.get('logs') or {})}` 次 ｜ 当前模式：`{prog.get('ui_mode', 'choir_exam_sprint')}`\n"
            f"- 升团斜率状态：`{slope.get('status', 'tracking')}`\n"
            f"{end_tag}"
        )
        txt = life_a5.read_text(encoding="utf-8")
        if start_tag in txt and end_tag in txt:
            pre = txt.split(start_tag, 1)[0]
            post = txt.split(end_tag, 1)[1]
            new_txt = pre + block + post
        else:
            new_txt = txt.rstrip() + "\n\n" + block + "\n"
        if new_txt != txt:
            life_a5.write_text(new_txt, encoding="utf-8")
    except Exception:
        return


def create_a5_server(
    *,
    host: str = "127.0.0.1",
    port: int = 18902,
    repo_root: Path | None = None,
) -> ThreadingHTTPServer:
    safe_host = validate_bind_host(host)
    root = (repo_root or Path(__file__).resolve().parent.parent).resolve()
    state_path = root / "state" / "progress.json"

    class A5Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, directory=str(root), **kwargs)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, code: int, obj: dict[str, Any]) -> None:
            raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            if self.path.split("?", 1)[0] == "/api/a5/state":
                prog = load_progress(state_path)
                today_iso = dt.date.today().isoformat()
                slope = compute_exam_slope(prog, today_iso)
                self._send_json(
                    200,
                    {
                        "ok": True,
                        **slope,
                        "current_grade": prog.get("current_grade", "1B"),
                        "boss_unlocked": bool(prog.get("boss_unlocked", False)),
                        "active_mistake_slices": sum(
                            1 for s in (prog.get("mistake_slices") or {}).values() if s.get("status") != "mastered"
                        ),
                        "total_logs": len(prog.get("logs") or {}),
                    },
                )
                return
            if self.path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            super().do_GET()

        def do_POST(self) -> None:
            if self.path.split("?", 1)[0] != "/api/a5/sync":
                self._send_json(404, {"ok": False, "error": "not_found"})
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                body = json.loads(raw.decode("utf-8"))
                res = sync_practice_log(state_path, body)
                self._send_json(200, res)
            except Exception as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})

    return ThreadingHTTPServer((safe_host, int(port)), A5Handler)
