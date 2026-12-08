"""A5 v3.3 GCP $60 hard budget circuit-breaker and clean-room commercial exporter."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

GCP_BATCH_HARD_CAP_USD = 60.00
PRIVATE_FORBIDDEN_TOKENS = (
    "packs/private",
    "packs\\private",
    "viva_la_musica",
    "how_far_ill_go",
    "合唱团内部",
)


class BudgetCapExceededError(RuntimeError):
    """Raised when estimated GCP Cloud Run Batch spend would exceed $60.00 hard cap."""


class CleanRoomViolationError(PermissionError):
    """Raised when private choir scores or private paths leak into packs/public/ or dist-commercial/."""


def check_gcp_batch_budget(
    *,
    spent_usd: float,
    estimated_usd: float,
    hard_cap_usd: float = GCP_BATCH_HARD_CAP_USD,
) -> dict[str, Any]:
    """Hard $60.00 budget fuse: zero persistent instances, fallback to local FluidSynth on breach."""
    projected = round(float(spent_usd) + float(estimated_usd), 4)
    if projected > float(hard_cap_usd):
        raise BudgetCapExceededError(
            f"BudgetCapExceededError(${hard_cap_usd:.2f}): projected=${projected:.2f} "
            f"(spent=${spent_usd:.2f} + est=${estimated_usd:.2f}). Fallback to local offline FluidSynth."
        )
    return {
        "allowed": True,
        "projected_usd": projected,
        "remaining_usd": round(float(hard_cap_usd) - projected, 4),
        "persistent_instances": 0,
    }


def export_commercial(repo_root: Path, dist_dir: Path | None = None) -> dict[str, Any]:
    """Export 100% English clean-room static bundle from `packs/public/` only; hard-block private leaks."""
    root = Path(repo_root).resolve()
    public_dir = root / "packs" / "public"
    out_dir = Path(dist_dir).resolve() if dist_dir is not None else (root / "dist-commercial")

    copied_files: list[str] = []
    if public_dir.is_dir():
        for p in sorted(public_dir.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(public_dir).as_posix()
            low_rel = rel.lower()
            if any(tok in low_rel for tok in PRIVATE_FORBIDDEN_TOKENS):
                raise CleanRoomViolationError(f"Private asset leaked into packs/public/: {rel}")
            if p.suffix.lower() in {".xml", ".musicxml", ".json", ".md", ".txt", ".html", ".js", ".css"}:
                content = p.read_text(encoding="utf-8", errors="replace").lower()
                for tok in PRIVATE_FORBIDDEN_TOKENS:
                    if tok in content:
                        raise CleanRoomViolationError(f"Private reference '{tok}' found inside packs/public/{rel}")

    out_dir.mkdir(parents=True, exist_ok=True)
    if public_dir.is_dir():
        for p in sorted(public_dir.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(public_dir)
            dest = out_dir / "packs" / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            copied_files.append(rel.as_posix())

    # Generate minimal English-only clean-room commercial landing index
    index_html = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Movable-Do Sight-Reading Studio</title>
  <style>
    body { margin: 0; font-family: system-ui, -apple-system, sans-serif; background: #0f172a; color: #f8fafc; padding: 24px; }
    main { max-width: 760px; margin: 0 auto; }
    h1 { font-size: 1.8rem; margin-bottom: 0.5rem; }
    .card { background: #1e293b; border-radius: 12px; padding: 20px; margin-top: 16px; }
  </style>
</head>
<body>
  <main>
    <h1>Movable-Do Sight-Reading Studio</h1>
    <p>Deterministic 15-key sight-reading drills, 1-3-5 visual staff landmarks, and exam simulator.</p>
    <div class="card"><strong>Clean-Room Edition</strong> — 100% public-domain &amp; procedural drills. Zero private choir scores.</div>
  </main>
</body>
</html>
"""
    (out_dir / "index.html").write_text(index_html, encoding="utf-8")
    manifest = {
        "edition": "commercial_clean_room_en",
        "locale": "en-US",
        "private_leaks": 0,
        "public_assets_count": len(copied_files),
        "public_assets": copied_files,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {"ok": True, "dist_dir": str(out_dir), **manifest}
