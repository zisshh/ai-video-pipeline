#!/usr/bin/env python3
"""downie-dl: download one video through the Downie 4 app, for links yt-dlp cannot fetch.

    downie-dl URL [-o OUTPUT.mp4] [--info-json] [--timeout SECONDS] [--keep-codec] [--exact-url]
              [--show]

Needs Downie Settings > "Start downloads automatically" turned on: Downie's AppleScript can only
start an idle queue, so without it links added later sit at "Waiting to start".

Downie stays out of sight: it is launched hidden, and hidden again (System Events, like Cmd-H)
after the link goes in and on every poll, because Downie shows itself when a link is added.
For no Dock icon either, turn off Downie Settings > "Show icon in Dock". --show leaves it visible.

Downie is sandboxed and may only write inside ~/Downloads, so every run gets its own staging
folder there. The link goes to Downie through its URL scheme
(downie://XUOpenLink?url=...&destination=...), the queue is started with Downie's AppleScript
"start queue" command, and the folder is watched until a finished video sits in it.

With -o the video is moved there as H.264 + AAC MP4: copied when it already is, re-encoded when
not, with cover-art streams dropped. --info-json also writes a yt-dlp style <stem>.info.json next
to it. Without -o the staged file's path is printed and the file stays where Downie put it.

Downie uses its own settings and any site logins made inside Downie. Nothing here reads browser
cookies.

Exit codes: 0 ok, 1 failed or timed out, 2 usage.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import uuid
from collections.abc import Callable
from pathlib import Path

APP = "Downie 4"
STAGING_ROOT = Path.home() / "Downloads" / "downie-cli"
VIDEO_EXTS = frozenset({".mp4", ".mov", ".m4v", ".webm", ".mkv"})
POLL_S = 2
STABLE_POLLS = 3            # a size unchanged over this many polls means Downie is done
START_RETRY_S = 30          # how long to keep asking Downie to start its queue
DEFAULT_TIMEOUT_S = 600
TAG_PARAM = "downie_cli"
HIDE_SETTLE_S = 1.5         # Downie re-shows its window just after a download finishes

ID_PATTERNS = (
    ("Instagram", re.compile(r"instagram\.com/(?:[^/?#]+/)?(?:reels?|p|tv)/([A-Za-z0-9_-]+)")),
    ("Youtube", re.compile(r"(?:youtube\.com/(?:watch\?(?:[^#]*&)?v=|shorts/|live/)|youtu\.be/)"
                           r"([A-Za-z0-9_-]{6,})")),
    ("TikTok", re.compile(r"tiktok\.com/.*/video/(\d+)")),
)

Snapshot = dict[str, int]


class DownieError(Exception):
    """A failure the user can act on; the message says what to do."""


def identify(url: str) -> tuple[str, str | None]:
    """(extractor_key, id) named the way yt-dlp names them; ("Generic", None) when unknown."""
    for key, pattern in ID_PATTERNS:
        match = pattern.search(url)
        if match:
            return key, match.group(1)
    return "Generic", None


def tag_url(url: str, tag: str) -> str:
    """url plus downie_cli=<tag>. Downie silently skips a link already in its list, so every run
    sends a link it has not seen. Sites ignore the unknown parameter."""
    parts = urllib.parse.urlsplit(url)
    query = urllib.parse.urlencode(
        urllib.parse.parse_qsl(parts.query, keep_blank_values=True) + [(TAG_PARAM, tag)])
    return urllib.parse.urlunsplit(parts._replace(query=query))


def scheme_url(url: str, destination: Path) -> str:
    query = urllib.parse.urlencode(
        {"url": url, "destination": str(destination), "postprocessing": "mp4"})
    return f"downie://XUOpenLink?{query}"


def snapshot(folder: Path) -> Snapshot:
    """{path: size} for every visible video file in folder."""
    return {str(p): p.stat().st_size for p in folder.iterdir()
            if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in VIDEO_EXTS}


def finished_video(snapshots: list[Snapshot]) -> str | None:
    """The path whose non-zero size held over the last STABLE_POLLS snapshots, else None.

    snapshots: oldest first.
    """
    if len(snapshots) < STABLE_POLLS:
        return None
    recent = snapshots[-STABLE_POLLS:]
    for path, size in sorted(recent[-1].items()):
        if size > 0 and all(snap.get(path) == size for snap in recent):
            return path
    return None


def start_queue() -> str:
    """Downie's result: "1" started, "0" already running, "-1" nothing queued yet."""
    result = subprocess.run(["osascript", "-e", f'tell application "{APP}" to start queue'],
                            capture_output=True, text=True)
    if result.returncode != 0:
        raise DownieError(f"AppleScript could not reach {APP}: {result.stderr.strip()}. "
                          "Allow this terminal under System Settings > Privacy & Security > "
                          "Automation.")
    return result.stdout.strip()


def launch_hidden() -> None:
    """Start Downie hidden and in the background (a no-op when it is already running)."""
    subprocess.run(["open", "-g", "-j", "-a", APP], capture_output=True)


def hide_downie() -> bool:
    """Hide Downie's windows, like Cmd-H. Downie shows itself whenever a link is added."""
    script = f'tell application "System Events" to set visible of process "{APP}" to false'
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    return result.returncode == 0


def send_to_downie(url: str, staging: Path, exact: bool,
                   on_poll: Callable[[], object] | None = None) -> None:
    link = url if exact else tag_url(url, staging.name)
    subprocess.run(["open", "-g", scheme_url(link, staging)], check=True)
    deadline = time.monotonic() + START_RETRY_S
    while time.monotonic() < deadline:
        if on_poll:
            on_poll()
        if start_queue() in ("0", "1"):
            return
        time.sleep(POLL_S)
    raise DownieError(f"{APP} never queued the link. Look at the Downie window for an error.")


def wait_for_video(staging: Path, timeout_s: int,
                   on_poll: Callable[[], object] | None = None) -> Path:
    snapshots: list[Snapshot] = []
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if on_poll:
            on_poll()
        snapshots = (snapshots + [snapshot(staging)])[-STABLE_POLLS:]
        done = finished_video(snapshots)
        if done:
            return Path(done)
        time.sleep(POLL_S)
    raise DownieError(f"no finished video after {timeout_s} s. Look at the Downie window. "
                      "'Waiting to start': turn on Downie Settings > 'Start downloads "
                      "automatically'. An error: the site may need a login inside Downie, or "
                      "the link may be private.")


def probe(path: Path) -> dict:
    """Codecs and size of the main video and audio streams (cover art ignored)."""
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_entries",
                          "stream=codec_type,codec_name,width,height,disposition:"
                          "format=duration", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True)
    data = json.loads(out.stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"
                  and not s.get("disposition", {}).get("attached_pic")), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), {})
    duration = data.get("format", {}).get("duration")
    return {"vcodec": video.get("codec_name"), "acodec": audio.get("codec_name"),
            "width": video.get("width"), "height": video.get("height"),
            "duration": round(float(duration), 3) if duration else None}


def codec_args(info: dict) -> list[str]:
    video = ["-c:v", "copy"] if info["vcodec"] == "h264" else \
        ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p"]
    audio = ["-c:a", "copy"] if info["acodec"] in ("aac", None) else ["-c:a", "aac", "-b:a", "192k"]
    return video + audio


def to_mp4(src: Path, dst: Path, info: dict) -> None:
    """Write src to dst as H.264/AAC MP4 without cover art, through a temp file."""
    tmp = dst.with_name(f".{dst.name}.part.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-map", "0:V:0",
                    "-map", "0:a:0?", *codec_args(info), "-movflags", "+faststart", str(tmp)],
                   check=True)
    tmp.replace(dst)
    src.unlink()


def write_info(dst: Path, url: str, title: str, info: dict) -> Path:
    key, video_id = identify(url)
    data = {"id": video_id, "webpage_url": url, "extractor_key": key, "title": title,
            "duration": info["duration"], "width": info["width"], "height": info["height"],
            "downloader": "downie"}
    path = dst.with_suffix(".info.json")
    path.write_text(json.dumps(data, indent=2) + "\n")
    return path


def deliver(staged: Path, output: Path, url: str, keep_codec: bool, info_json: bool) -> Path:
    """Move the staged file to output (converted unless keep_codec); return the final path."""
    info = probe(staged)
    output.parent.mkdir(parents=True, exist_ok=True)
    if keep_codec:
        shutil.move(str(staged), str(output))
    else:
        to_mp4(staged, output, info)
    if info_json:
        print(write_info(output, url, staged.stem, info), file=sys.stderr)
    return output


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="downie-dl", description="Download one video through the Downie 4 app.")
    parser.add_argument("url", help="link to one video or post")
    parser.add_argument("-o", "--output", type=Path,
                        help="final file, e.g. media/Instagram-ID/video.mp4")
    parser.add_argument("--info-json", action="store_true",
                        help="also write <stem>.info.json next to --output")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_S,
                        help=f"seconds to wait for Downie (default {DEFAULT_TIMEOUT_S})")
    parser.add_argument("--keep-codec", action="store_true",
                        help="move Downie's file as is, no MP4/H.264 conversion")
    parser.add_argument("--exact-url", action="store_true",
                        help=f"send the link unchanged (no {TAG_PARAM}= parameter); Downie then "
                             "skips links already in its list")
    parser.add_argument("--show", action="store_true",
                        help="leave Downie's window visible (hidden by default)")
    args = parser.parse_args(argv)
    if not re.match(r"https?://", args.url):
        parser.error("url must start with http:// or https://")
    if args.info_json and not args.output:
        parser.error("--info-json needs --output")
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if subprocess.run(["open", "-Ra", APP], capture_output=True).returncode != 0:
        print(f"downie-dl: {APP} is not installed", file=sys.stderr)
        return 1
    staging = STAGING_ROOT / f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    staging.mkdir(parents=True)
    keep_hidden = None if args.show else hide_downie
    try:
        if keep_hidden:
            launch_hidden()
        send_to_downie(args.url, staging, args.exact_url, on_poll=keep_hidden)
        if keep_hidden and not keep_hidden():
            print("downie-dl: could not hide Downie. Allow this terminal to control System "
                  "Events under Privacy & Security > Automation.", file=sys.stderr)
        staged = wait_for_video(staging, args.timeout, on_poll=keep_hidden)
        if keep_hidden:
            time.sleep(HIDE_SETTLE_S)
            keep_hidden()
        if not args.output:
            print(staged)
            return 0
        print(deliver(staged, args.output.expanduser().resolve(), args.url,
                      args.keep_codec, args.info_json))
    except (DownieError, subprocess.CalledProcessError) as err:
        print(f"downie-dl: {err}\n  staging folder kept: {staging}", file=sys.stderr)
        return 1
    if not any(staging.iterdir()):
        staging.rmdir()
    return 0


if __name__ == "__main__":
    sys.exit(main())
