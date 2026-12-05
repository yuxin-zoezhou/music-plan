from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STUDIO_HTML = ROOT / "mp" / "studio.html"
INDEX_HTML = ROOT / "index.html"

# Treble clef staff step: 0 = E4 (第1线), +1 = half-grid up (space/line alternating)
FULL_POS = {
    -3: "下加2间",
    -2: "下加1线",
    -1: "下加1间",
    0: "第1线",
    1: "第1间",
    2: "第2线",
    3: "第2间",
    4: "第3线",
    5: "第3间",
    6: "第4线",
    7: "第4间",
    8: "第5线",
    9: "上加1间",
    10: "上加1线",
}
SHORT_POS = {
    -3: "下2间",
    -2: "下1线",
    -1: "下1间",
    0: "第1线",
    1: "第1间",
    2: "第2线",
    3: "第2间",
    4: "第3线",
    5: "第3间",
    6: "第4线",
    7: "第4间",
    8: "第5线",
    9: "上1间",
    10: "上1线",
}

LETTERS = ["C", "D", "E", "F", "G", "A", "B"]
BASE_SEMI = [0, 2, 4, 5, 7, 9, 11]
SOLFEGE = ["do", "re", "mi", "fa", "sol", "la", "ti"]
MAJOR_STEPS = [2, 2, 1, 2, 2, 2, 1]

# Order of sharps (F C G D A E B) and flats (B E A D G C F) as indices into LETTERS
SHARP_ORDER = [3, 0, 4, 1, 5, 2, 6]
FLAT_ORDER = [6, 2, 5, 1, 4, 0, 3]

# Expected 15 keys in SCALE_ITEMS order: (id, key_name, fifths, tonic_letter_idx)
EXPECTED_15 = [
    ("c0", "C", 0, 0),
    ("s1", "G", 1, 4),
    ("s2", "D", 2, 1),
    ("s3", "A", 3, 5),
    ("s4", "E", 4, 2),
    ("s5", "B", 5, 6),
    ("s6", "F#", 6, 3),
    ("s7", "C#", 7, 0),
    ("f1", "F", -1, 3),
    ("f2", "Bb", -2, 6),
    ("f3", "Eb", -3, 2),
    ("f4", "Ab", -4, 5),
    ("f5", "Db", -5, 1),
    ("f6", "Gb", -6, 4),
    ("f7", "Cb", -7, 0),
]


def alters_for_fifths(fifths: int) -> list[int]:
    alters = [0] * 7
    if fifths > 0:
        for idx in SHARP_ORDER[:fifths]:
            alters[idx] = 1
    elif fifths < 0:
        for idx in FLAT_ORDER[:-fifths]:
            alters[idx] = -1
    return alters


def step_to_midi(staff_step: int, fifths: int) -> int:
    # staff_step 0 = E4 -> octave 4, letter E (idx 2) -> abs_step = 4 * 7 + 2 = 30
    abs_step = 30 + staff_step
    octave = abs_step // 7
    letter_idx = abs_step % 7
    alter = alters_for_fifths(fifths)[letter_idx]
    return (octave + 1) * 12 + BASE_SEMI[letter_idx] + alter


def parse_scale_items(html: str) -> list[dict]:
    m = re.search(r"const SCALE_ITEMS = \[(.*?)\];", html, re.S)
    assert m, "SCALE_ITEMS not found in studio.html"
    body = m.group(1)
    items = []
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        # Convert JS object literal to JSON
        obj_txt = re.sub(r"(\w+):", r'"\1":', line.rstrip(","))
        # Restore https:// or ./ if needed (colons inside quoted strings)
        obj_txt = obj_txt.replace('"起唱":', '起唱:')
        # Safer parser: quote only unquoted keys before ':'
        obj_txt = re.sub(r'(?<=[{,\s])([A-Za-z_]\w*)\s*:', r'"\1":', line.rstrip(","))
        items.append(json.loads(obj_txt))
    return items


def test_staff_position_parity_dictionary():
    for step, name in FULL_POS.items():
        if step % 2 == 0:
            assert name.endswith("线"), f"step {step} is even (line), got {name}"
        else:
            assert name.endswith("间"), f"step {step} is odd (space), got {name}"
    for step, name in SHORT_POS.items():
        if step % 2 == 0:
            assert name.endswith("线"), f"step {step} is even (line), got {name}"
        else:
            assert name.endswith("间"), f"step {step} is odd (space), got {name}"


def test_all_15_scale_items_theory_parity_and_semitones():
    html = STUDIO_HTML.read_text(encoding="utf-8")
    items = parse_scale_items(html)
    assert len(items) == 15

    for item, (exp_id, key_name, fifths, tonic_letter) in zip(items, EXPECTED_15):
        assert item["id"] == exp_id
        assert item["count"] == abs(fifths)
        if fifths == 0:
            assert item["type"] == "c"
        elif fifths > 0:
            assert item["type"] == "sharp"
        else:
            assert item["type"] == "flat"

        low_do, high_do = item["doSteps"]
        assert high_do - low_do == 7, f"{key_name}: doSteps {item['doSteps']} not an octave"
        assert (low_do % 2) != (high_do % 2), f"{key_name}: octave must flip line/space parity"
        assert (low_do + 2) % 7 == tonic_letter, f"{key_name}: low_do {low_do} wrong letter"
        assert (high_do + 2) % 7 == tonic_letter, f"{key_name}: high_do {high_do} wrong letter"
        assert -3 <= low_do <= 3 and 4 <= high_do <= 10

        start_step = item["startStep"]
        assert -2 <= start_step <= 1, f"{key_name}: startStep {start_step} out of comfortable range"

        degree = (start_step - low_do) % 7
        exp_sol = SOLFEGE[degree]
        assert item["startLbl"] == f"起{exp_sol}", f"{key_name}: expected 起{exp_sol}, got {item['startLbl']}"

        # Strict line/space parity check relative to the do at or below startStep:
        # every octave (7 steps) flips line/space parity, so anchor to ref_do <= startStep
        oct_shift = (start_step - low_do) // 7
        ref_do = low_do + 7 * oct_shift
        assert start_step - ref_do == degree
        assert (start_step % 2) == ((ref_do + degree) % 2), f"{key_name}: line/space parity mismatch"

        expected_loc = f"do = {FULL_POS[low_do]} / {FULL_POS[high_do]} · 起唱:{SHORT_POS[start_step]}{exp_sol}"
        assert item["loc"] == expected_loc, f"{key_name}: loc mismatch\n  got:      {item['loc']}\n  expected: {expected_loc}"

        # Verify 8-note ascending scale semitone intervals from startStep
        scale_midis = [step_to_midi(start_step + i, fifths) for i in range(8)]
        assert 59 <= scale_midis[0] <= 66, f"{key_name}: start MIDI {scale_midis[0]} out of range"
        actual_intervals = [scale_midis[i + 1] - scale_midis[i] for i in range(7)]
        expected_intervals = [MAJOR_STEPS[(degree + i) % 7] for i in range(7)]
        assert actual_intervals == expected_intervals, (
            f"{key_name}: semitone intervals {actual_intervals} != {expected_intervals}"
        )

        # Verify MP3 file exists and is non-empty
        mp3_path = ROOT / item["file"].lstrip("./")
        assert mp3_path.exists() and mp3_path.stat().st_size > 10_000, f"{key_name}: missing/tiny {mp3_path}"


def test_keys_table_alters_match_15_major_keys():
    html = STUDIO_HTML.read_text(encoding="utf-8")
    for _, key_name, fifths, tonic_letter in EXPECTED_15:
        pattern = rf'"{re.escape(key_name)}"\s*:\s*\{{\s*doPos:\s*(-?\d+),\s*alters:\s*\[([^\]]+)\]'
        m = re.search(pattern, html)
        assert m, f"KEYS[{key_name}] not found"
        do_pos = int(m.group(1))
        alters = [int(x.strip()) for x in m.group(2).split(",")]
        assert (do_pos + 2) % 7 == tonic_letter, f"KEYS[{key_name}] doPos={do_pos} wrong letter"
        assert alters == alters_for_fifths(fifths), f"KEYS[{key_name}] alters={alters} != {alters_for_fifths(fifths)}"


def test_rhythm_tab_has_independent_beat_and_note_cue_when_piano_off():
    html = STUDIO_HTML.read_text(encoding="utf-8")
    assert 'id="rhythmPlayBeat" checked' in html
    assert 'id="rhythmPlayPiano" checked' in html
    assert "function playRhythmNoteCue(" in html
    assert "if (withBeat && !n.tieStop) playRhythmNoteCue(nt, !withPiano);" in html
    assert "if (withBeat) playRhythmWoodblock(b === 0, bt);" in html
    assert INDEX_HTML.read_text(encoding="utf-8") == html, "index.html out of sync with mp/studio.html"
