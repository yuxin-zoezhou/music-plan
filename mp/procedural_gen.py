"""A5 v3.3 procedural sight-reading generator, adaptive curriculum & cross-day mistake-slice engine."""
from __future__ import annotations

import datetime as dt
import random
from pathlib import Path
from typing import Any

from .score_gate import SOPRANO_MAX_MIDI, SOPRANO_MIN_MIDI

GRADES = ["1A", "1B", "1C", "2A", "2B", "3A"]

# 15 major keys (-7..7 fifths): (tonic_midi_c4_band, scale_step_tuples)
MAJOR_SCALE_SPELLING: dict[int, list[tuple[str, int]]] = {
    -7: [("C", -1), ("D", -1), ("E", -1), ("F", -1), ("G", -1), ("A", -1), ("B", -1)],
    -6: [("G", -1), ("A", -1), ("B", -1), ("C", -1), ("D", -1), ("E", -1), ("F", 0)],
    -5: [("D", -1), ("E", -1), ("F", 0), ("G", -1), ("A", -1), ("B", -1), ("C", 0)],
    -4: [("A", -1), ("B", -1), ("C", 0), ("D", -1), ("E", -1), ("F", 0), ("G", 0)],
    -3: [("E", -1), ("F", 0), ("G", 0), ("A", -1), ("B", -1), ("C", 0), ("D", 0)],
    -2: [("B", -1), ("C", 0), ("D", 0), ("E", -1), ("F", 0), ("G", 0), ("A", 0)],
    -1: [("F", 0), ("G", 0), ("A", 0), ("B", -1), ("C", 0), ("D", 0), ("E", 0)],
    0: [("C", 0), ("D", 0), ("E", 0), ("F", 0), ("G", 0), ("A", 0), ("B", 0)],
    1: [("G", 0), ("A", 0), ("B", 0), ("C", 0), ("D", 0), ("E", 0), ("F", 1)],
    2: [("D", 0), ("E", 0), ("F", 1), ("G", 0), ("A", 0), ("B", 0), ("C", 1)],
    3: [("A", 0), ("B", 0), ("C", 1), ("D", 0), ("E", 0), ("F", 1), ("G", 1)],
    4: [("E", 0), ("F", 1), ("G", 1), ("A", 0), ("B", 0), ("C", 1), ("D", 1)],
    5: [("B", 0), ("C", 1), ("D", 1), ("E", 0), ("F", 1), ("G", 1), ("A", 1)],
    6: [("F", 1), ("G", 1), ("A", 1), ("B", 0), ("C", 1), ("D", 1), ("E", 1)],
    7: [("C", 1), ("D", 1), ("E", 1), ("F", 1), ("G", 1), ("A", 1), ("B", 1)],
}

STEP_BASE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def _build_safe_scale_pool(fifths: int) -> list[tuple[str, int, int, int]]:
    """Return all diatonic pitches in key `fifths` safely inside C4..G5 (MIDI 60..79)."""
    spelling = MAJOR_SCALE_SPELLING[fifths]
    pool: list[tuple[str, int, int, int]] = []
    for octave in (3, 4, 5):
        for step, alter in spelling:
            midi = (octave + 1) * 12 + STEP_BASE[step] + alter
            if max(60, SOPRANO_MIN_MIDI) <= midi <= min(79, SOPRANO_MAX_MIDI):
                pool.append((step, alter, octave, midi))
    pool.sort(key=lambda x: x[3])
    return pool


def generate_sight_reading(
    *,
    grade: str = "2A",
    fifths: int | None = None,
    meter: str = "6/8",
    measures: int = 8,
    seed: int = 42,
) -> str:
    """Generate a mathematically closed, soprano-safe MusicXML sight-reading excerpt."""
    rng = random.Random(seed)
    if fifths is None:
        grade_max_fifths = {"1A": 1, "1B": 2, "1C": 3, "2A": 3, "2B": 4, "3A": 7}.get(grade, 3)
        fifths = rng.randint(-grade_max_fifths, grade_max_fifths)
    if fifths not in MAJOR_SCALE_SPELLING:
        raise ValueError(f"fifths must be in -7..7, got {fifths}")

    beats_str, beat_type_str = meter.split("/")
    beats, beat_type = int(beats_str), int(beat_type_str)
    divisions = 2  # eighth-note grid (quarter=2, eighth=1)
    measure_units = (beats * 4 * divisions) // beat_type

    pool = _build_safe_scale_pool(fifths)
    cur_idx = len(pool) // 3  # comfortable mid-staff start
    max_step = 2 if grade in ("1A", "1B") else 4

    xml_parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<score-partwise version="4.0">',
        f'  <work><work-title>A5 Sight-Reading {grade} ({meter})</work-title></work>',
        '  <part-list><score-part id="P1"><part-name>Soprano</part-name></score-part></part-list>',
        '  <part id="P1">',
    ]

    for m_idx in range(1, measures + 1):
        xml_parts.append(f'    <measure number="{m_idx}">')
        if m_idx == 1:
            xml_parts.append("      <attributes>")
            xml_parts.append(f"        <divisions>{divisions}</divisions>")
            xml_parts.append(f"        <key><fifths>{fifths}</fifths></key>")
            xml_parts.append(f"        <time><beats>{beats}</beats><beat-type>{beat_type}</beat-type></time>")
            xml_parts.append("        <clef><sign>G</sign><line>2</line></clef>")
            xml_parts.append("      </attributes>")

        rem = measure_units
        while rem > 0:
            if m_idx == measures and rem <= 4:
                dur = rem
                # End on tonic-adjacent comfortable degree
                cur_idx = min(cur_idx, len(pool) - 1)
            else:
                choices = [d for d in (1, 2, 3, 4) if d <= rem]
                dur = rng.choice(choices)
                delta = rng.randint(-max_step, max_step)
                cur_idx = max(0, min(len(pool) - 1, cur_idx + delta))

            step, alter, octave, _ = pool[cur_idx]
            alter_xml = f"<alter>{alter}</alter>" if alter != 0 else ""
            xml_parts.append(
                f"      <note><pitch><step>{step}</step>{alter_xml}<octave>{octave}</octave></pitch>"
                f"<duration>{dur}</duration><voice>1</voice></note>"
            )
            rem -= dur

        xml_parts.append("    </measure>")

    xml_parts.extend(["  </part>", "</score-partwise>"])
    return "\n".join(xml_parts) + "\n"


def default_progress(exam_date: str = "2027-01-31") -> dict[str, Any]:
    return {
        "exam_date": exam_date,
        "concert_date": "2026-12-26",
        "ui_mode": "choir_exam_sprint",
        "current_grade": "1B",
        "consecutive_wins": 0,
        "boss_unlocked": False,
        "measure_fail_streaks": {},
        "mistake_slices": {},
        "logs": {},
        "post_exam_unlocked": False,
    }


def compute_exam_slope(progress: dict[str, Any], today_iso: str) -> dict[str, Any]:
    today = dt.date.fromisoformat(today_iso)
    exam = dt.date.fromisoformat(progress.get("exam_date", "2027-01-31"))
    days_left = (exam - today).days
    pre_exam = days_left >= 0
    mode = "exam_blind_sprint" if 0 <= days_left <= 14 else ("graduated_ladder" if days_left > 14 else "post_exam_ready")
    return {
        "exam_date": exam.isoformat(),
        "days_left": days_left,
        "ui_mode": "choir_exam_sprint" if pre_exam else "post_exam_creative",
        "hide_non_exam_packs": pre_exam,
        "hide_total_denominator": pre_exam,
        "training_mode": mode,
    }


def evaluate_attempt(progress: dict[str, Any], attempt: dict[str, Any], today_iso: str) -> dict[str, Any]:
    """Update adaptive curriculum state: 3-win Boss skip, 2-fail 75% downshift, cross-day mistake slices."""
    passed = bool(attempt.get("passed", False))
    is_boss = bool(attempt.get("is_boss", False))
    lesson_id = str(attempt.get("lesson_id", "unknown"))
    failed_measures: list[int] = [int(m) for m in (attempt.get("failed_measures") or [])]
    reviewed_slice_key = attempt.get("reviewed_slice_key")

    actions: list[str] = []

    # 1) Cross-day mistake slice review logic
    if reviewed_slice_key and reviewed_slice_key in progress["mistake_slices"]:
        sl = progress["mistake_slices"][reviewed_slice_key]
        if passed:
            last_pass = sl.get("last_pass_date")
            if last_pass is None:
                sl["last_pass_date"] = today_iso
                sl["distinct_pass_days"] = 1
                sl["status"] = "reviewing"
                actions.append("slice_pass_day1_keep_reviewing")
            elif last_pass == today_iso:
                # Same calendar day pass MUST NOT master the slice!
                sl["status"] = "reviewing"
                actions.append("slice_same_day_not_mastered")
            else:
                sl["last_pass_date"] = today_iso
                sl["distinct_pass_days"] = int(sl.get("distinct_pass_days", 1)) + 1
                if sl["distinct_pass_days"] >= 2:
                    sl["status"] = "mastered"
                    actions.append("slice_mastered_cross_day")
        else:
            sl["distinct_pass_days"] = 0
            sl["last_pass_date"] = None
            sl["status"] = "reviewing"

    # 2) Record newly failed measures as 5s micro-slices & check 2-fail downshift
    for m in failed_measures:
        skey = f"{lesson_id}:m{m}"
        streak = int(progress["measure_fail_streaks"].get(skey, 0)) + 1
        progress["measure_fail_streaks"][skey] = streak
        if skey not in progress["mistake_slices"]:
            progress["mistake_slices"][skey] = {
                "lesson_id": lesson_id,
                "measure": m,
                "status": "reviewing",
                "distinct_pass_days": 0,
                "last_pass_date": None,
                "schedule_days": [1, 3, 7],
            }
        if streak >= 2:
            actions.append(f"downshift_75bpm_and_bridge:{skey}")

    # 3) 3-win Boss unlock & grade jump
    if passed and not failed_measures:
        if is_boss and progress.get("boss_unlocked"):
            cur = progress.get("current_grade", "1B")
            idx = GRADES.index(cur) if cur in GRADES else 0
            if idx + 1 < len(GRADES):
                progress["current_grade"] = GRADES[idx + 1]
            progress["consecutive_wins"] = 0
            progress["boss_unlocked"] = False
            actions.append(f"boss_passed_jump_to:{progress['current_grade']}")
        else:
            progress["consecutive_wins"] = int(progress.get("consecutive_wins", 0)) + 1
            if progress["consecutive_wins"] >= 3:
                progress["boss_unlocked"] = True
                actions.append(f"unlock_boss:{progress.get('current_grade', '1B')}")
    elif not passed:
        progress["consecutive_wins"] = 0

    return {"actions": actions, "progress": progress}


def check_post_exam_wakeup(
    progress: dict[str, Any],
    *,
    today_iso: str,
    event_text: str | None = None,
    new_exam_date: str | None = None,
) -> dict[str, Any]:
    """Dual-insurance post-exam wakeup (event OR exam_date+1d) with exam postponement support."""
    if new_exam_date:
        progress["exam_date"] = dt.date.fromisoformat(new_exam_date).isoformat()
        progress["post_exam_unlocked"] = False
        return {"action": "postponed", "exam_date": progress["exam_date"], "should_notify": False}

    today = dt.date.fromisoformat(today_iso)
    exam = dt.date.fromisoformat(progress.get("exam_date", "2027-01-31"))
    event_hit = bool(event_text and any(tok in event_text for tok in ("考完了", "升团过了", "exam done")))
    calendar_hit = today >= (exam + dt.timedelta(days=1))

    if event_hit or calendar_hit:
        progress["post_exam_unlocked"] = True
        return {
            "action": "trigger_post_exam_card",
            "trigger": "event" if event_hit else "calendar_fallback",
            "should_notify": True,
            "card_title": "🎵 恭喜升团考收官！80 套流行和弦底轨与海外净室静态包已就绪",
        }
    return {"action": "pre_exam_stay_focused", "should_notify": False}
