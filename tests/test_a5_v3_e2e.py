"""Deterministic E2E tests for A5 v3.3 (score_gate v3, procedural gen, adaptive curriculum, $60 fuse, 18902 sync, clean-room export)."""
from __future__ import annotations

import json
import threading
import urllib.request
from pathlib import Path

import pytest

from mp.batch_factory import BudgetCapExceededError, CleanRoomViolationError, check_gcp_batch_budget, export_commercial
from mp.procedural_gen import (
    check_post_exam_wakeup,
    compute_exam_slope,
    default_progress,
    evaluate_attempt,
    generate_sight_reading,
)
from mp.score_gate import verify_score_v3
from mp.sync_bridge import create_a5_server, validate_bind_host


def test_e2e_01_02_procedural_generator_all_15_keys_and_exam_slope(tmp_path: Path):
    prog = default_progress(exam_date="2027-01-31")
    far = compute_exam_slope(prog, "2026-12-20")
    assert far["ui_mode"] == "choir_exam_sprint"
    assert far["hide_non_exam_packs"] is True
    assert far["training_mode"] == "graduated_ladder"

    near = compute_exam_slope(prog, "2027-01-20")
    assert near["days_left"] == 11
    assert near["training_mode"] == "exam_blind_sprint"

    # Every one of the 15 keys (-7..7) in 6/8 and 4/4 MUST pass v3 gate
    for fifths in range(-7, 8):
        xml_text = generate_sight_reading(grade="2A", fifths=fifths, meter="6/8", measures=10, seed=100 + fifths)
        f = tmp_path / f"gen_{fifths}.musicxml"
        f.write_text(xml_text, encoding="utf-8")
        res = verify_score_v3(f)
        assert res["ok"] is True, f"Failed fifths={fifths}: {res['errors']}"
        assert res["measure_count"] == 10


def test_e2e_03_04_boss_skip_downshift_and_cross_day_mistake_mastery():
    prog = default_progress()
    # 3 consecutive wins unlock Boss; passing Boss jumps 1B -> 1C
    for i in range(3):
        evaluate_attempt(prog, {"lesson_id": f"1B-0{i+1}", "passed": True}, "2026-12-27")
    assert prog["boss_unlocked"] is True
    res_boss = evaluate_attempt(prog, {"lesson_id": "1B-BOSS", "passed": True, "is_boss": True}, "2026-12-27")
    assert prog["current_grade"] == "1C"
    assert "boss_passed_jump_to:1C" in res_boss["actions"]

    # 2 consecutive failures on m4 trigger 75% BPM downshift & create 5s micro-slice
    evaluate_attempt(prog, {"lesson_id": "1C-01", "passed": False, "failed_measures": [4]}, "2026-12-28")
    r2 = evaluate_attempt(prog, {"lesson_id": "1C-01", "passed": False, "failed_measures": [4]}, "2026-12-28")
    assert "downshift_75bpm_and_bridge:1C-01:m4" in r2["actions"]
    assert prog["mistake_slices"]["1C-01:m4"]["status"] == "reviewing"

    # Passing twice on the SAME calendar day MUST stay reviewing (no same-day mastery)
    evaluate_attempt(prog, {"lesson_id": "1C-01", "passed": True, "reviewed_slice_key": "1C-01:m4"}, "2026-12-29")
    evaluate_attempt(prog, {"lesson_id": "1C-01", "passed": True, "reviewed_slice_key": "1C-01:m4"}, "2026-12-29")
    assert prog["mistake_slices"]["1C-01:m4"]["status"] == "reviewing"

    # Passing on a NEXT calendar day (+1d) masters the slice
    evaluate_attempt(prog, {"lesson_id": "1C-01", "passed": True, "reviewed_slice_key": "1C-01:m4"}, "2026-12-30")
    assert prog["mistake_slices"]["1C-01:m4"]["status"] == "mastered"


def test_e2e_05_score_gate_v3_blocks_e6_hallucination_and_quarantines(tmp_path: Path):
    dirty_xml = """<?xml version="1.0" encoding="UTF-8"?>
<score-partwise version="4.0">
  <part-list><score-part id="P1"><part-name>Soprano</part-name></score-part></part-list>
  <part id="P1">
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>0</fifths></key><time><beats>4</beats><beat-type>4</beat-type></time></attributes>
      <note><pitch><step>C</step><octave>5</octave></pitch><duration>2</duration><voice>1</voice></note>
      <note><pitch><step>E</step><octave>6</octave></pitch><duration>2</duration><voice>1</voice></note>
    </measure>
  </part>
</score-partwise>
"""
    xml_file = tmp_path / "dirty_e6.musicxml"
    xml_file.write_text(dirty_xml, encoding="utf-8")
    qdir = tmp_path / "quarantine"
    res = verify_score_v3(xml_file, quarantine_dir=qdir)
    assert res["ok"] is False
    assert res["status"] == "BLOCKED_PITCH_OUT_OF_RANGE"
    assert (qdir / "dirty_e6.musicxml").is_file()


def test_e2e_06_gcp_60_usd_hard_budget_fuse():
    ok = check_gcp_batch_budget(spent_usd=50.0, estimated_usd=5.0)
    assert ok["allowed"] is True and ok["persistent_instances"] == 0
    with pytest.raises(BudgetCapExceededError, match=r"60\.00"):
        check_gcp_batch_budget(spent_usd=59.90, estimated_usd=0.30)


def test_e2e_07_18902_bind_guard_idempotent_sync_and_clean_room_export(tmp_path: Path):
    with pytest.raises(PermissionError):
        validate_bind_host("0.0.0.0")
    with pytest.raises(PermissionError):
        validate_bind_host("192.168.1.50")
    assert validate_bind_host("127.0.0.1") == "127.0.0.1"
    assert validate_bind_host("100.64.10.2") == "100.64.10.2"

    # Real HTTP server on ephemeral port (127.0.0.1) + idempotent POST /api/a5/sync replay
    srv = create_a5_server(host="127.0.0.1", port=0, repo_root=tmp_path)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        payload = json.dumps({"log_id": "log-20261209-01", "lesson_id": "1B-01", "passed": True}).encode("utf-8")
        req1 = urllib.request.Request(f"http://127.0.0.1:{port}/api/a5/sync", data=payload, method="POST")
        with urllib.request.urlopen(req1) as r1:
            d1 = json.loads(r1.read().decode("utf-8"))
        assert d1["ok"] is True and d1["deduped"] is False and d1["total_logs"] == 1

        req2 = urllib.request.Request(f"http://127.0.0.1:{port}/api/a5/sync", data=payload, method="POST")
        with urllib.request.urlopen(req2) as r2:
            d2 = json.loads(r2.read().decode("utf-8"))
        assert d2["ok"] is True and d2["deduped"] is True and d2["total_logs"] == 1

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/a5/state") as rs:
            st = json.loads(rs.read().decode("utf-8"))
        assert st["ok"] is True and st["total_logs"] == 1
    finally:
        srv.shutdown()
        srv.server_close()

    # Clean-room commercial export passes on public-only, blocks private leak
    (tmp_path / "packs" / "public").mkdir(parents=True)
    (tmp_path / "packs" / "public" / "sample_1a.json").write_text('{"grade":"1A"}', encoding="utf-8")
    exp = export_commercial(tmp_path, dist_dir=tmp_path / "dist-commercial")
    assert exp["ok"] is True and exp["private_leaks"] == 0
    assert (tmp_path / "dist-commercial" / "index.html").is_file()

    (tmp_path / "packs" / "public" / "viva_la_musica_leak.json").write_text("{}", encoding="utf-8")
    with pytest.raises(CleanRoomViolationError):
        export_commercial(tmp_path, dist_dir=tmp_path / "dist-commercial-bad")


def test_e2e_08_post_exam_dual_insurance_wakeup_and_postpone():
    prog = default_progress(exam_date="2027-01-31")
    pre = check_post_exam_wakeup(prog, today_iso="2027-01-20")
    assert pre["should_notify"] is False

    # Postpone exam date -> stays pre-exam
    postponed = check_post_exam_wakeup(prog, today_iso="2027-01-20", new_exam_date="2027-02-22")
    assert postponed["action"] == "postponed" and prog["exam_date"] == "2027-02-22"
    assert check_post_exam_wakeup(prog, today_iso="2027-02-01")["should_notify"] is False

    # Calendar fallback on exam_date + 1d -> fires yellow card
    cal_hit = check_post_exam_wakeup(prog, today_iso="2027-02-23")
    assert cal_hit["should_notify"] is True and cal_hit["trigger"] == "calendar_fallback"

    # Event trigger before calendar date -> fires immediately
    prog2 = default_progress(exam_date="2027-02-22")
    ev_hit = check_post_exam_wakeup(prog2, today_iso="2027-02-10", event_text="我考完了！")
    assert ev_hit["should_notify"] is True and ev_hit["trigger"] == "event"
