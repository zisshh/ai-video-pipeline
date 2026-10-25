#!/usr/bin/env python3
"""Measure one named style of a creator from the reels that use it.

A creator can have more than one style (a captioned montage and a sit-down talk, say).
`visual.py measure` blends every reel in the folder into one style.json; this writes one
profile per style instead, at <teardown>/styles/<style>.json, using visual.py's own pace and
zoom maths on the saved <id>.visual.json files and the transcripts.

Pace, zoom, aspect and the source list are rewritten on every run; everything else in an
existing profile (captions, notes) is kept. A new profile starts as a copy of style.json, so
set its captions by hand after the first run. Run it with the editor's venv (visual.py needs
numpy and Pillow):

  ~/.ai-video-editor/venv/bin/python scripts/style_profile.py <teardown> <style> <id> [<id> ...]
      [--aspect 9:16|16:9]  the editor's output frame, when the source frame differs (4:3)
      [--no-zoom]           measured zooms are cut artefacts: keep them as zoom_measured, set none
      [--default]           also copy the profile to <teardown>/style.json, the no-style default
"""
import argparse
import importlib
import json
import os
import re
import statistics
import sys
from collections.abc import Callable, Mapping
from pathlib import Path

PLUGIN_CACHE = Path.home() / ".claude/plugins/cache/nextwork"
PLUGIN_GLOB = "creator-teardown/*/skills/creator-teardown/scripts"
SCRIPTS_ENV = "CREATOR_TEARDOWN_SCRIPTS"
STYLE_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REEL_ID = re.compile(r"^[A-Za-z0-9_-]+$")   # YouTube ids, Instagram shortcodes, TikTok ids
NO_ZOOM = {"per_min": 0.0, "kind": None, "scale": 1.0, "duration_s": 0.0, "on": None}
NO_ZOOM_NOTE = "Measured zooms land on cuts between differently framed shots: they are cuts, not zooms."
NO_ZOOM_FIELDS = ("zoom_measured", "zoom_note")

Speech = Callable[[Path, str], "tuple[float, float, list] | None"]
ZoomBlock = Callable[[list, Path], dict]


def version_key(path: Path) -> tuple:
    """creator-teardown/<version>/skills/creator-teardown/scripts -> (2, 10, 0)."""
    return tuple(int(n) if n.isdigit() else 0 for n in re.split(r"[.-]", path.parts[-4]))


def find_scripts_dir(env: Mapping[str, str] = os.environ, cache: Path = PLUGIN_CACHE) -> Path:
    if env.get(SCRIPTS_ENV):
        return Path(env[SCRIPTS_ENV])
    found = sorted(cache.glob(PLUGIN_GLOB), key=version_key)
    if not found:
        sys.exit(f"ERROR: creator-teardown plugin not found under {cache}. "
                 f"Install it, or set {SCRIPTS_ENV} to its scripts folder.")
    return found[-1]


def load_helpers(scripts_dir: Path) -> tuple[Speech, ZoomBlock]:
    sys.path.insert(0, str(scripts_dir))
    visual = importlib.import_module("visual")
    return visual.speech, visual.zoom_block


def read_row(teardown: Path, vid: str) -> dict:
    path = teardown / "video" / f"{vid}.visual.json"
    if not path.exists():
        sys.exit(f"ERROR: {path} is missing. Run `visual.py measure <handle>` first.")
    return json.loads(path.read_text())


def load_rows(teardown: Path, ids: list[str]) -> list[dict]:
    return [read_row(teardown, vid) for vid in ids]


def measure(rows: list[dict], tdir: Path, speech: Speech, zoom_block: ZoomBlock) -> tuple[dict, dict]:
    """Pace and zoom for these reels, the same maths as `visual.py measure`."""
    sp = [s for s in (speech(tdir, r["id"]) for r in rows) if s]
    pace = {
        "wpm": round(statistics.median(s[0] for s in sp)) if sp else None,
        "max_pause_s": round(statistics.median(s[1] for s in sp), 2) if sp else None,
        "cuts_per_10s": round(statistics.median(r["cuts_per_10s"] for r in rows), 2),
        "median_shot_s": round(statistics.median(r["median_shot_s"] for r in rows), 2),
    }
    return pace, zoom_block(rows, tdir)


def build_profile(base: dict, style: str, rows: list[dict], pace: dict, zoom: dict,
                  aspect: str | None = None, no_zoom: bool = False) -> dict:
    first = rows[0]
    kept = {k: v for k, v in base.items() if k not in NO_ZOOM_FIELDS}
    measured = {
        "style": style,
        "videos": len(rows),
        "source_ids": [r["id"] for r in rows],
        "aspect": aspect or ("9:16" if first["height"] > first["width"] else "16:9"),
        "pace": pace,
        "zoom": dict(NO_ZOOM) if no_zoom else zoom,
    }
    aside = {"zoom_measured": zoom, "zoom_note": base.get("zoom_note") or NO_ZOOM_NOTE} if no_zoom else {}
    return {**kept, **measured, **aside}


def style_name(text: str) -> str:
    if not STYLE_NAME.match(text):
        raise argparse.ArgumentTypeError(f"{text!r}: use lower-case kebab-case, like sit-down-talk")
    return text


def reel_id(text: str) -> str:
    if not REEL_ID.match(text):
        raise argparse.ArgumentTypeError(f"{text!r}: not a video id (letters, digits, - and _ only)")
    return text


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Write one named style profile from the reels that use it.")
    ap.add_argument("teardown", help="the creator's teardown folder (has video/ and transcripts/)")
    ap.add_argument("style", type=style_name, help="style name, kebab-case: voiceover-montage")
    ap.add_argument("ids", nargs="+", type=reel_id, help="ids of the reels in this style")
    ap.add_argument("--aspect", choices=["9:16", "16:9"], help="output frame for the editor")
    ap.add_argument("--no-zoom", action="store_true", help="measured zooms are cut artefacts")
    ap.add_argument("--default", action="store_true", help="also copy the profile to style.json")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    a = parse_args(argv)
    teardown = Path(a.teardown)
    out = teardown / "styles" / f"{a.style}.json"
    base_path = out if out.exists() else teardown / "style.json"
    base = json.loads(base_path.read_text()) if base_path.exists() else {}
    speech, zoom_block = load_helpers(find_scripts_dir())
    rows = load_rows(teardown, a.ids)
    pace, zoom = measure(rows, teardown / "transcripts", speech, zoom_block)
    profile = build_profile(base, a.style, rows, pace, zoom, a.aspect, a.no_zoom)
    text = json.dumps(profile, indent=2) + "\n"
    out.parent.mkdir(exist_ok=True)
    out.write_text(text)
    print(f"{a.style}: {json.dumps({'pace': pace, 'zoom': profile['zoom']})}\n-> {out}")
    if a.default:
        write_default(teardown / "style.json", text)


def write_default(path: Path, text: str) -> None:
    """Copy the profile to style.json, keeping a different previous version as style.json.bak."""
    if path.exists() and path.read_text() != text:
        backup = path.with_name(path.name + ".bak")
        backup.write_text(path.read_text())
        print(f"-> {backup} (previous style.json)")
    path.write_text(text)
    print(f"-> {path} (default style)")


if __name__ == "__main__":
    main()
