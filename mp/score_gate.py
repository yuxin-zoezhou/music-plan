"""Deterministic MusicXML verifier & Movable-Do staff geometry mapper."""
from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET

# Treble staff: bottom line E4 = step_index 0 (C4 = -2, D4 = -1, E4 = 0, F4 = 1 ... F5 = 8).
STEPS = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}
FIFTHS_TO_TONIC = {
    -6: ("Gb", 4), -5: ("Db", 4), -4: ("Ab", 4), -3: ("Eb", 4), -2: ("Bb", 4), -1: ("F", 4),
    0: ("C", 4), 1: ("G", 4), 2: ("D", 4), 3: ("A", 4), 4: ("E", 4), 5: ("B", 4), 6: ("F#", 4),
}
MUSESCORE_WIN = Path(r"C:\Program Files\MuseScore 4\bin\MuseScore4.exe")


def staff_pos(step: str, octave: int) -> int:
    """Return treble-clef diatonic offset from bottom line E4 (0=line1 E4, 1=space1 F4, -2=C4 ledger)."""
    return (octave - 4) * 7 + STEPS[step[0].upper()] - 2


def movable_do_landmarks(fifths: int) -> dict:
    """Compute visual Movable-Do rule & treble-staff coordinates for do-mi-sol (1-3-5) triad rail."""
    tonic, octv = FIFTHS_TO_TONIC.get(fifths, ("C", 4))
    do_pos = staff_pos(tonic[0], octv)
    parity = "线 (Line)" if do_pos % 2 == 0 else "间 (Space)"
    if fifths > 0:
        rule = f"{fifths} 个升号：看最后一个 #（ti），往上挪半格就是 do（{tonic}，落在{parity}）"
    elif fifths == -1:
        rule = "1 个降号（F大调）：死记第一间就是 do（F4，落在间）"
    elif fifths < -1:
        rule = f"{abs(fifths)} 个降号：倒数第二个 b 所在位置直接就是 do（{tonic}，落在{parity}）"
    else:
        rule = "无升降号（C大调）：下加一线就是 do（C4，落在线）"
    return {
        "fifths": fifths,
        "key": f"{tonic} Major",
        "tonic": tonic,
        "do_pos": do_pos,
        "triad_positions": [do_pos, do_pos + 2, do_pos + 4],  # 1-3-5 always share line/space parity!
        "parity": parity,
        "visual_rule": rule,
    }


def verify_and_extract_musicxml(xml_path: Path, part_index: int = 0) -> dict:
    """Gate 1: Mathematically verify every measure's beat sum & extract notes/lyrics for one choir part."""
    root = ET.fromstring(Path(xml_path).read_text(encoding="utf-8"))
    parts = root.findall(".//part")
    if not parts or part_index >= len(parts):
        raise ValueError(f"Part index {part_index} not found (total parts: {len(parts)})")

    divisions = 1
    fifths = 0
    initial_fifths: int | None = None
    key_changes: list[dict] = []
    beats, beat_type = 4, 4
    errors: list[str] = []
    measures_out: list[dict] = []

    for m in parts[part_index].findall("measure"):
        m_num = m.attrib.get("number", "?")
        attr = m.find("attributes")
        if attr is not None:
            if (d := attr.findtext("divisions")) is not None:
                divisions = int(d)
            if (f := attr.findtext("key/fifths")) is not None:
                fifths = int(f)
                if initial_fifths is None:
                    initial_fifths = fifths
                key_changes.append({"measure": m_num, "fifths": fifths})
            if (b := attr.findtext("time/beats")) is not None and (bt := attr.findtext("time/beat-type")) is not None:
                beats, beat_type = int(b), int(bt)

        expected_q = Fraction(beats * 4, beat_type)
        voice_sums: dict[str, Fraction] = {}
        notes_out: list[dict] = []
        cursor_q = Fraction(0)

        for elem in m:
            if elem.tag == "backup":
                cursor_q -= Fraction(int(elem.findtext("duration", "0")), divisions)
                continue
            if elem.tag == "forward":
                cursor_q += Fraction(int(elem.findtext("duration", "0")), divisions)
                continue
            if elem.tag != "note" or elem.find("grace") is not None:
                continue

            dur_q = Fraction(int(elem.findtext("duration", "0")), divisions)
            is_chord = elem.find("chord") is not None
            voice = elem.findtext("voice", "1")
            if not is_chord:
                voice_sums[voice] = voice_sums.get(voice, Fraction(0)) + dur_q

            if voice != "1" or is_chord:
                continue  # shortcut: extract primary melody of selected SATB staff; split divisi voices when needed

            is_rest = elem.find("rest") is not None
            lyric = "".join(elem.itertext()) if False else (elem.findtext("lyric/text") or "")
            if is_rest:
                notes_out.append({"rest": True, "beats": float(dur_q), "lyric": ""})
            else:
                step = elem.findtext("pitch/step", "C")
                octv = int(elem.findtext("pitch/octave", "4"))
                alter = int(float(elem.findtext("pitch/alter", "0")))
                midi = (octv + 1) * 12 + {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[step] + alter
                notes_out.append({
                    "rest": False, "step": step, "octave": octv, "alter": alter,
                    "midi": midi, "pos": staff_pos(step, octv),
                    "beats": float(dur_q), "lyric": lyric.strip(),
                    "tie_stop": any(t.attrib.get("type") == "stop" for t in elem.findall("tie")),
                })
            cursor_q += dur_q

        primary_sum = voice_sums.get("1", Fraction(0))
        # Pickup bar (anacrusis) must be explicitly marked implicit="yes" or measure "0".
        is_pickup = (str(m_num) == "0" or m.attrib.get("implicit") == "yes") and 0 < primary_sum < expected_q
        if primary_sum != expected_q and not is_pickup:
            errors.append(f"Measure {m_num}: beat sum {float(primary_sum):.3g} != expected {float(expected_q):.3g} ({beats}/{beat_type})")
        measures_out.append({"number": m_num, "fifths": fifths, "beats_sum": float(primary_sum), "pickup": is_pickup, "notes": notes_out})

    return {
        "ok": len(errors) == 0 and len(measures_out) > 0,
        "status": "VERIFIED" if (len(errors) == 0 and measures_out) else "BLOCKED_MEASURE_MISMATCH",
        "errors": errors,
        "time_signature": f"{beats}/{beat_type}",
        "landmarks": movable_do_landmarks(initial_fifths if initial_fifths is not None else fifths),
        "key_changes": key_changes,
        "measure_count": len(measures_out),
        "measures": measures_out,
    }


def convert_via_musescore(src: Path, out_xml: Path) -> Path:
    """Convert .mscz / .mxl / .mid to normalized uncompressed .musicxml via local MuseScore 4 CLI."""
    exe = str(MUSESCORE_WIN) if MUSESCORE_WIN.exists() else shutil.which("mscore") or shutil.which("MuseScore4")
    if not exe:
        raise FileNotFoundError("MuseScore 4 CLI not found; install MuseScore 4 or supply .musicxml directly.")
    subprocess.run([exe, "-o", str(out_xml), str(src)], check=True, capture_output=True)
    return out_xml
