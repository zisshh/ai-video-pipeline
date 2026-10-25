"""Tests for style_profile.py. Run from scripts/:

uvx --with pytest-cov pytest -q -p no:cacheprovider --cov=style_profile test_style_profile.py
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import style_profile as sp

ZOOM = {"per_min": 6.3, "kind": "push", "scale": 1.06, "duration_s": 1.0, "on": "emphasis"}


def row(vid, w=720, h=1280, cuts=3.0, shot=2.0):
    return {"id": vid, "width": w, "height": h, "duration_s": 60.0,
            "cuts_per_10s": cuts, "median_shot_s": shot, "zooms": []}


def fake_speech(table):
    return lambda tdir, vid: table.get(vid)


def fake_zoom(rows, tdir):
    return dict(ZOOM)


def make_teardown(tmp_path, rows, style=None):
    (tmp_path / "video").mkdir()
    (tmp_path / "transcripts").mkdir()
    for r in rows:
        (tmp_path / "video" / f"{r['id']}.visual.json").write_text(json.dumps(r))
    if style is not None:
        (tmp_path / "style.json").write_text(json.dumps(style))
    return tmp_path


# --- finding the teardown plugin ---------------------------------------------------------

def test_version_key_orders_numerically():
    paths = [sp.Path(f"/c/creator-teardown/{v}/skills/creator-teardown/scripts")
             for v in ("2.10.0", "2.9.0", "10.0.0")]
    assert [p.parts[-4] for p in sorted(paths, key=sp.version_key)] == ["2.9.0", "2.10.0", "10.0.0"]


def test_find_scripts_dir_prefers_env_override(tmp_path):
    assert sp.find_scripts_dir({sp.SCRIPTS_ENV: str(tmp_path)}, tmp_path / "none") == tmp_path


def test_find_scripts_dir_picks_newest_cached_version(tmp_path):
    for v in ("2.0.0", "2.10.1", "2.9.9"):
        (tmp_path / f"creator-teardown/{v}/skills/creator-teardown/scripts").mkdir(parents=True)
    assert sp.find_scripts_dir({}, tmp_path).parts[-4] == "2.10.1"


def test_find_scripts_dir_exits_when_plugin_missing(tmp_path):
    with pytest.raises(SystemExit, match="creator-teardown plugin not found"):
        sp.find_scripts_dir({}, tmp_path)


def test_load_helpers_imports_speech_and_zoom_block(tmp_path, monkeypatch):
    (tmp_path / "visual.py").write_text("def speech(t, v): return 's'\ndef zoom_block(r, t): return 'z'\n")
    monkeypatch.setattr(sp.sys, "path", list(sp.sys.path))
    monkeypatch.delitem(sp.sys.modules, "visual", raising=False)
    speech, zoom_block = sp.load_helpers(tmp_path)
    assert (speech(None, None), zoom_block(None, None)) == ("s", "z")


# --- reading and measuring ---------------------------------------------------------------

def test_load_rows_reads_visual_json_in_given_order(tmp_path):
    td = make_teardown(tmp_path, [row("a"), row("b")])
    assert [r["id"] for r in sp.load_rows(td, ["b", "a"])] == ["b", "a"]


def test_load_rows_exits_naming_the_missing_file(tmp_path):
    td = make_teardown(tmp_path, [row("a")])
    with pytest.raises(SystemExit, match="nope.visual.json"):
        sp.load_rows(td, ["a", "nope"])


def test_measure_takes_medians_across_the_style_reels(tmp_path):
    rows = [row("a", cuts=3.0, shot=1.88), row("b", cuts=0.99, shot=7.63)]
    speech = fake_speech({"a": (240.4, 0.36, []), "b": (265.0, 0.40, [])})
    pace, zoom = sp.measure(rows, tmp_path, speech, fake_zoom)
    assert pace == {"wpm": 253, "max_pause_s": 0.38, "cuts_per_10s": 2.0, "median_shot_s": 4.75}
    assert zoom == ZOOM


def test_measure_leaves_speech_empty_without_transcripts(tmp_path):
    pace, _ = sp.measure([row("a")], tmp_path, fake_speech({}), fake_zoom)
    assert (pace["wpm"], pace["max_pause_s"]) == (None, None)


# --- building the profile ----------------------------------------------------------------

PACE = {"wpm": 250, "max_pause_s": 0.36, "cuts_per_10s": 6.08, "median_shot_s": 1.46}


def test_build_profile_keeps_hand_set_fields_and_rewrites_measured_ones():
    base = {"handle": "x", "captions": {"present": True, "y_pct": 27}, "pace": {"wpm": 1}}
    out = sp.build_profile(base, "montage", [row("a"), row("b")], PACE, ZOOM)
    assert out["captions"] == {"present": True, "y_pct": 27}
    assert out["handle"] == "x"
    assert (out["style"], out["videos"], out["source_ids"]) == ("montage", 2, ["a", "b"])
    assert (out["pace"], out["zoom"]) == (PACE, ZOOM)


def test_build_profile_does_not_mutate_base():
    base = {"handle": "x", "zoom_measured": {"per_min": 1}}
    sp.build_profile(base, "s", [row("a")], PACE, ZOOM)
    assert base == {"handle": "x", "zoom_measured": {"per_min": 1}}


@pytest.mark.parametrize("w,h,want", [(720, 1280, "9:16"), (960, 720, "16:9")])
def test_build_profile_aspect_follows_first_reel(w, h, want):
    assert sp.build_profile({}, "s", [row("a", w, h)], PACE, ZOOM)["aspect"] == want


def test_build_profile_aspect_override_wins():
    assert sp.build_profile({}, "s", [row("a", 960, 720)], PACE, ZOOM, aspect="9:16")["aspect"] == "9:16"


def test_build_profile_no_zoom_keeps_the_measurement_aside():
    out = sp.build_profile({}, "s", [row("a")], PACE, ZOOM, no_zoom=True)
    assert out["zoom"] == sp.NO_ZOOM
    assert out["zoom_measured"] == ZOOM
    assert "cut" in out["zoom_note"]


def test_build_profile_no_zoom_keeps_an_existing_hand_written_note():
    out = sp.build_profile({"zoom_note": "mine"}, "s", [row("a")], PACE, ZOOM, no_zoom=True)
    assert out["zoom_note"] == "mine"


def test_build_profile_with_zoom_drops_stale_no_zoom_fields():
    base = {"zoom_measured": ZOOM, "zoom_note": "old"}
    out = sp.build_profile(base, "s", [row("a")], PACE, ZOOM)
    assert "zoom_measured" not in out and "zoom_note" not in out


# --- command line ------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["../evil", "Sit Down", "a/b", "-x", "x-"])
def test_parse_args_rejects_unsafe_style_names(name):
    with pytest.raises(SystemExit):
        sp.parse_args(["td", name, "id1"])


@pytest.mark.parametrize("vid", ["../../etc/passwd", "a/b", "", ".hidden"])
def test_parse_args_rejects_unsafe_reel_ids(vid):
    with pytest.raises(SystemExit):
        sp.parse_args(["td", "talk", vid])


@pytest.mark.parametrize("vid", ["Dc8DstgKXg-", "DdD_3gkq9YS", "7301234567890123456"])
def test_parse_args_accepts_platform_ids(vid):
    assert sp.parse_args(["td", "talk", vid]).ids == [vid]


def test_parse_args_accepts_kebab_case_and_flags():
    a = sp.parse_args(["td", "sit-down-talk", "a", "b", "--no-zoom", "--default", "--aspect", "9:16"])
    assert (a.style, a.ids, a.no_zoom, a.default, a.aspect) == ("sit-down-talk", ["a", "b"], True, True, "9:16")


@pytest.fixture
def fakes(monkeypatch):
    speech = fake_speech({"a": (250.0, 0.36, [])})
    monkeypatch.setattr(sp, "find_scripts_dir", lambda: "unused")
    monkeypatch.setattr(sp, "load_helpers", lambda d: (speech, fake_zoom))


def test_main_new_style_starts_from_style_json(tmp_path, fakes, capsys):
    td = make_teardown(tmp_path, [row("a")], style={"handle": "h", "captions": {"present": False}})
    sp.main([str(td), "talk", "a"])
    out = json.loads((td / "styles" / "talk.json").read_text())
    assert (out["handle"], out["captions"], out["pace"]["wpm"]) == ("h", {"present": False}, 250)
    assert json.loads((td / "style.json").read_text())["handle"] == "h"   # default untouched
    assert "styles/talk.json" in capsys.readouterr().out


def test_main_rerun_keeps_hand_set_captions(tmp_path, fakes):
    td = make_teardown(tmp_path, [row("a")], style={"captions": {"present": False}})
    (td / "styles").mkdir()
    (td / "styles" / "montage.json").write_text(json.dumps({"captions": {"present": True}}))
    sp.main([str(td), "montage", "a"])
    assert json.loads((td / "styles" / "montage.json").read_text())["captions"] == {"present": True}


def test_main_default_copies_profile_to_style_json(tmp_path, fakes):
    td = make_teardown(tmp_path, [row("a")], style={"handle": "h"})
    sp.main([str(td), "montage", "a", "--default"])
    assert (td / "style.json").read_text() == (td / "styles" / "montage.json").read_text()


def test_main_default_backs_up_a_different_style_json(tmp_path, fakes, capsys):
    td = make_teardown(tmp_path, [row("a")], style={"handle": "h", "captions_montage": {"y_pct": 27}})
    before = (td / "style.json").read_text()
    sp.main([str(td), "montage", "a", "--default"])
    assert (td / "style.json.bak").read_text() == before
    assert "style.json.bak" in capsys.readouterr().out


def test_main_default_skips_backup_when_nothing_changes(tmp_path, fakes):
    td = make_teardown(tmp_path, [row("a")], style={"handle": "h"})
    sp.main([str(td), "montage", "a", "--default"])
    (td / "style.json.bak").unlink()
    sp.main([str(td), "montage", "a", "--default"])
    assert not (td / "style.json.bak").exists()


def test_main_works_without_any_style_json(tmp_path, fakes):
    td = make_teardown(tmp_path, [row("a")])
    sp.main([str(td), "montage", "a"])
    assert json.loads((td / "styles" / "montage.json").read_text())["style"] == "montage"
