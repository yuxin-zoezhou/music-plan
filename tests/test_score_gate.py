from __future__ import annotations

from pathlib import Path

from mp.score_gate import movable_do_landmarks, verify_and_extract_musicxml

SAMPLE_VALID_XML = """<?xml version="1.0" encoding="UTF-8"?>
<score-partwise version="4.0">
  <part-list><score-part id="P1"><part-name>Soprano</part-name></score-part></part-list>
  <part id="P1">
    <measure number="1">
      <attributes>
        <divisions>2</divisions>
        <key><fifths>-1</fifths></key>
        <time><beats>4</beats><beat-type>4</beat-type></time>
      </attributes>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>2</duration><lyric><text>春</text></lyric></note>
      <note><pitch><step>A</step><octave>4</octave></pitch><duration>2</duration><lyric><text>风</text></lyric></note>
      <note><pitch><step>C</step><octave>5</octave></pitch><duration>4</duration><lyric><text>吹</text></lyric></note>
    </measure>
  </part>
</score-partwise>
"""

SAMPLE_CORRUPT_OMR_XML = SAMPLE_VALID_XML.replace("<duration>4</duration>", "<duration>3</duration>")


def test_movable_do_visual_triad_parity():
    f_maj = movable_do_landmarks(-1)
    assert f_maj["tonic"] == "F"
    assert f_maj["triad_positions"] == [1, 3, 5]  # spaces 1, 2, 3 (all odd = Space!)
    g_maj = movable_do_landmarks(1)
    assert g_maj["tonic"] == "G"
    assert g_maj["triad_positions"] == [2, 4, 6]  # lines 2, 3, 4 (all even = Line!)


def test_zero_error_gate_passes_valid_and_blocks_corrupted_omr(tmp_path: Path):
    ok_file = tmp_path / "ok.musicxml"
    ok_file.write_text(SAMPLE_VALID_XML, encoding="utf-8")
    res = verify_and_extract_musicxml(ok_file)
    assert res["ok"] is True
    assert res["status"] == "VERIFIED"
    assert [n["lyric"] for n in res["measures"][0]["notes"]] == ["春", "风", "吹"]

    bad_file = tmp_path / "bad.musicxml"
    bad_file.write_text(SAMPLE_CORRUPT_OMR_XML, encoding="utf-8")
    bad = verify_and_extract_musicxml(bad_file)
    assert bad["ok"] is False
    assert bad["status"] == "BLOCKED_MEASURE_MISMATCH"
    assert "Measure 1" in bad["errors"][0]


def test_real_scores_per_measure_key_and_alignment():
    import json

    mp_dir = Path(__file__).resolve().parent.parent / "mp"

    hfig = verify_and_extract_musicxml(mp_dir / "how_far_ill_go_soprano.musicxml")
    assert hfig["ok"] is True
    assert hfig["measure_count"] == 54
    assert hfig["landmarks"]["fifths"] == 4  # initial key E major (not overwritten by m.45 F major!)
    assert all(m["fifths"] == 4 for m in hfig["measures"][:44])
    assert all(m["fifths"] == -1 for m in hfig["measures"][44:])
    hfig_acc = json.loads((mp_dir / "hfig_accompaniment.json").read_text(encoding="utf-8"))
    assert len(hfig_acc) == 54

    viva = verify_and_extract_musicxml(mp_dir / "viva_la_musica_soprano.musicxml")
    assert viva["ok"] is True
    assert viva["measure_count"] == 104
    assert viva["landmarks"]["fifths"] == -1
    viva_acc = json.loads((mp_dir / "viva_accompaniment.json").read_text(encoding="utf-8"))
    assert len(viva_acc) == 104
    assert all(str(i) in viva_acc for i in range(1, 105))
    viva_perc = json.loads((mp_dir / "viva_percussion.json").read_text(encoding="utf-8"))
    assert len(viva_perc) > 0
    assert viva_perc["7"] == {"clap": [2], "stamp": [0, 1, 3]}

    # Verify repeat barlines in Viva MusicXML match PDF (m.1-2, m.12-19, m.49-56)
    import xml.etree.ElementTree as ET
    viva_root = ET.parse(mp_dir / "viva_la_musica_soprano.musicxml").getroot()
    fwd = [m.attrib["number"] for m in viva_root.findall(".//part[1]/measure")
           if m.find("barline/repeat[@direction='forward']") is not None]
    bwd = [m.attrib["number"] for m in viva_root.findall(".//part[1]/measure")
           if m.find("barline/repeat[@direction='backward']") is not None]
    assert fwd == ["1", "12", "49"]
    assert bwd == ["2", "19", "56"]

    # Verify audited accompaniment fixes (no 7-tuplets in m.34-39/42-46; Gm on m.84; C octaves in m.72)
    for b in (34, 35, 36, 37, 38, 39, 42, 43, 44, 45, 46):
        rh_offs = [ev[0] for ev in viva_acc[str(b)] if ev[1] >= 70]
        assert rh_offs == [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5]
    assert any(ev[0] == 3.5 and ev[1] == 72 for ev in viva_acc["72"])
    assert any(ev[0] == 0 and ev[1] == 46 for ev in viva_acc["84"])  # Bb2 bass under Gm / Soprano Bb4

    wh = verify_and_extract_musicxml(mp_dir / "wo_he_wo_de_zu_guo_soprano.musicxml")
    assert wh["ok"] is True
    assert wh["measure_count"] == 43
    assert wh["landmarks"]["fifths"] == -3  # Eb major
    assert wh["measures"][25]["beats_sum"] == 4.5  # m.26 is 9/8
    assert wh["measures"][26]["beats_sum"] == 3.0  # m.27 back to 6/8
    assert wh["measures"][27]["beats_sum"] == 4.5  # m.28 is 9/8
    wh_acc = json.loads((mp_dir / "whwdzg_accompaniment.json").read_text(encoding="utf-8"))
    assert len(wh_acc) == 43
    assert all(str(i) in wh_acc for i in range(1, 44))

    dr = verify_and_extract_musicxml(mp_dir / "dreamer_of_dreams_soprano.musicxml")
    assert dr["ok"] is True
    assert dr["measure_count"] == 101
    assert dr["landmarks"]["fifths"] == 1  # G major
    assert dr["measures"][49]["beats_sum"] == 4.0  # m.50 quarter-note triplet
    assert dr["measures"][85]["beats_sum"] == 4.0  # m.86 double quarter-note triplet
    dr_acc = json.loads((mp_dir / "dreamer_accompaniment.json").read_text(encoding="utf-8"))
    assert len(dr_acc) == 101
    assert all(str(i) in dr_acc for i in range(1, 102))


