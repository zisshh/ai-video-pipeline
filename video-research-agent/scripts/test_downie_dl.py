"""Tests for downie_dl. Run: uvx --with pytest-cov pytest scripts/ --cov=downie_dl"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import urllib.parse
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import downie_dl as dl  # noqa: E402

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


# identify ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("url, expected", [
    ("https://www.instagram.com/reel/DAbc_12-x/", ("Instagram", "DAbc_12-x")),
    ("https://www.instagram.com/reels/DAbc123/?igsh=xyz", ("Instagram", "DAbc123")),
    ("https://www.instagram.com/p/CxYz987/", ("Instagram", "CxYz987")),
    ("https://www.instagram.com/mokshvasanth/reel/DQq1/", ("Instagram", "DQq1")),
    ("https://www.youtube.com/watch?v=d_HBshlrJN8&t=994s", ("Youtube", "d_HBshlrJN8")),
    ("https://www.youtube.com/watch?list=PL1&v=HQnYBhr4RHc", ("Youtube", "HQnYBhr4RHc")),
    ("https://youtu.be/HQnYBhr4RHc?si=abc", ("Youtube", "HQnYBhr4RHc")),
    ("https://www.youtube.com/shorts/AbCdEf12345", ("Youtube", "AbCdEf12345")),
    ("https://www.tiktok.com/@someone/video/7312345678901234567", ("TikTok", "7312345678901234567")),
    ("https://vimeo.com/123456", ("Generic", None)),
])
def test_identify_names_platform_and_id_like_ytdlp(url, expected):
    assert dl.identify(url) == expected


# tag_url ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("url, expected", [
    ("https://www.youtube.com/watch?v=X1&t=5", "https://www.youtube.com/watch?v=X1&t=5&downie_cli=run1"),
    ("https://www.instagram.com/reel/ABC/", "https://www.instagram.com/reel/ABC/?downie_cli=run1"),
    ("https://x.com/v#t=3", "https://x.com/v?downie_cli=run1#t=3"),
])
def test_tag_url_adds_unique_param_so_downie_never_dedupes(url, expected):
    assert dl.tag_url(url, "run1") == expected


# scheme_url -------------------------------------------------------------------------------------

def test_scheme_url_encodes_link_destination_and_mp4_postprocessing():
    url = "https://www.instagram.com/reel/ABC/?igsh=1&x=2"
    out = dl.scheme_url(url, Path("/Users/me/Downloads/downie-cli/run 1"))

    assert out.startswith("downie://XUOpenLink?")
    query = urllib.parse.parse_qs(out.split("?", 1)[1])
    assert query == {"url": [url], "destination": ["/Users/me/Downloads/downie-cli/run 1"],
                     "postprocessing": ["mp4"]}


# snapshot / finished_video ----------------------------------------------------------------------

def test_snapshot_lists_only_visible_video_files(tmp_path):
    (tmp_path / "clip.MP4").write_bytes(b"x" * 10)
    (tmp_path / ".clip.mp4.part").write_bytes(b"x")
    (tmp_path / ".hidden.mp4").write_bytes(b"x")
    (tmp_path / "thumb.jpg").write_bytes(b"x")
    (tmp_path / "folder.mp4").mkdir()

    assert dl.snapshot(tmp_path) == {str(tmp_path / "clip.MP4"): 10}


def test_finished_video_waits_for_enough_snapshots():
    assert dl.finished_video([{"a.mp4": 5}] * (dl.STABLE_POLLS - 1)) is None


def test_finished_video_returns_file_with_steady_size():
    assert dl.finished_video([{"a.mp4": 5}] * dl.STABLE_POLLS) == "a.mp4"


def test_finished_video_ignores_growing_empty_or_vanished_files():
    growing = [{"a.mp4": n} for n in range(1, dl.STABLE_POLLS + 1)]
    empty = [{"a.mp4": 0}] * dl.STABLE_POLLS
    late = [{}] + [{"a.mp4": 5}] * (dl.STABLE_POLLS - 1)

    assert dl.finished_video(growing) is None
    assert dl.finished_video(empty) is None
    assert dl.finished_video(late) is None


def test_finished_video_only_looks_at_latest_window():
    history = [{"a.mp4": 1}] + [{"a.mp4": 9}] * dl.STABLE_POLLS
    assert dl.finished_video(history) == "a.mp4"


# codec_args -------------------------------------------------------------------------------------

def test_codec_args_copies_h264_and_aac():
    assert dl.codec_args({"vcodec": "h264", "acodec": "aac"}) == ["-c:v", "copy", "-c:a", "copy"]


def test_codec_args_reencodes_other_codecs():
    args = dl.codec_args({"vcodec": "hevc", "acodec": "opus"})
    assert args[:4] == ["-c:v", "libx264", "-crf", "18"]
    assert args[-4:] == ["-c:a", "aac", "-b:a", "192k"]


def test_codec_args_handles_silent_video():
    assert dl.codec_args({"vcodec": "h264", "acodec": None})[-2:] == ["-c:a", "copy"]


# parse_args -------------------------------------------------------------------------------------

@pytest.mark.parametrize("argv", [
    ["not-a-url"],
    ["https://x.com/v", "--info-json"],
    ["https://x.com/v", "--timeout", "0"],
    [],
])
def test_parse_args_rejects_bad_input(argv):
    with pytest.raises(SystemExit) as exc:
        dl.parse_args(argv)
    assert exc.value.code == 2


def test_parse_args_accepts_full_command(tmp_path):
    args = dl.parse_args(["https://x.com/v", "-o", str(tmp_path / "v.mp4"), "--info-json",
                          "--timeout", "30", "--keep-codec", "--exact-url", "--show"])
    assert (args.output, args.info_json, args.timeout, args.keep_codec, args.exact_url,
            args.show) == (tmp_path / "v.mp4", True, 30, True, True, True)


# start_queue / send_to_downie / wait_for_video --------------------------------------------------

def fake_run(returncode=0, stdout="", stderr=""):
    return lambda *a, **k: SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


def test_start_queue_returns_downie_result(monkeypatch):
    monkeypatch.setattr(dl.subprocess, "run", fake_run(stdout="1\n"))
    assert dl.start_queue() == "1"


def test_start_queue_explains_automation_permission_on_failure(monkeypatch):
    monkeypatch.setattr(dl.subprocess, "run", fake_run(returncode=1, stderr="not allowed"))
    with pytest.raises(dl.DownieError, match="Automation"):
        dl.start_queue()


def sent_link(open_cmd):
    """The link inside an `open -g downie://...` command."""
    return urllib.parse.parse_qs(open_cmd[2].split("?", 1)[1])["url"][0]


def test_send_to_downie_retries_until_link_is_queued(monkeypatch, tmp_path):
    opened, answers = [], iter(["-1", "-1", "1"])
    monkeypatch.setattr(dl.subprocess, "run", lambda cmd, **k: opened.append(cmd))
    monkeypatch.setattr(dl, "start_queue", lambda: next(answers))
    monkeypatch.setattr(dl, "POLL_S", 0)

    dl.send_to_downie("https://x.com/v", tmp_path / "run7", exact=False)

    assert opened[0][:2] == ["open", "-g"] and opened[0][2].startswith("downie://XUOpenLink?")
    assert sent_link(opened[0]) == "https://x.com/v?downie_cli=run7"


def test_send_to_downie_runs_on_poll_before_every_queue_check(monkeypatch, tmp_path):
    answers, calls = iter(["-1", "-1", "1"]), []
    monkeypatch.setattr(dl.subprocess, "run", lambda *a, **k: None)
    monkeypatch.setattr(dl, "start_queue", lambda: next(answers))
    monkeypatch.setattr(dl, "POLL_S", 0)

    dl.send_to_downie("https://x.com/v", tmp_path, exact=False, on_poll=lambda: calls.append(1))

    assert len(calls) == 3


def test_send_to_downie_exact_sends_link_unchanged(monkeypatch, tmp_path):
    opened = []
    monkeypatch.setattr(dl.subprocess, "run", lambda cmd, **k: opened.append(cmd))
    monkeypatch.setattr(dl, "start_queue", lambda: "1")

    dl.send_to_downie("https://x.com/v", tmp_path / "run7", exact=True)

    assert sent_link(opened[0]) == "https://x.com/v"


def test_send_to_downie_gives_up_when_nothing_is_queued(monkeypatch, tmp_path):
    monkeypatch.setattr(dl.subprocess, "run", lambda *a, **k: None)
    monkeypatch.setattr(dl, "start_queue", lambda: "-1")
    monkeypatch.setattr(dl, "POLL_S", 0)
    monkeypatch.setattr(dl, "START_RETRY_S", 0.01)

    with pytest.raises(dl.DownieError, match="never queued"):
        dl.send_to_downie("https://x.com/v", tmp_path, exact=False)


def test_wait_for_video_returns_settled_file(monkeypatch, tmp_path):
    (tmp_path / "Clip.mp4").write_bytes(b"x" * 100)
    monkeypatch.setattr(dl, "POLL_S", 0)
    assert dl.wait_for_video(tmp_path, 5) == tmp_path / "Clip.mp4"


def test_wait_for_video_runs_on_poll_every_round(monkeypatch, tmp_path):
    (tmp_path / "Clip.mp4").write_bytes(b"x" * 100)
    monkeypatch.setattr(dl, "POLL_S", 0)
    calls = []

    dl.wait_for_video(tmp_path, 5, on_poll=lambda: calls.append(1))

    assert len(calls) == dl.STABLE_POLLS


# hide_downie / launch_hidden --------------------------------------------------------------------

def test_hide_downie_hides_the_process_through_system_events(monkeypatch):
    sent = []
    monkeypatch.setattr(dl.subprocess, "run", lambda cmd, **k: sent.append(cmd) or
                        SimpleNamespace(returncode=0, stdout="", stderr=""))

    assert dl.hide_downie() is True
    script = sent[0][-1]
    assert sent[0][:2] == ["osascript", "-e"]
    assert 'tell application "System Events"' in script
    assert 'set visible of process "Downie 4" to false' in script


def test_hide_downie_reports_failure_without_raising(monkeypatch):
    monkeypatch.setattr(dl.subprocess, "run", fake_run(returncode=1, stderr="not allowed"))
    assert dl.hide_downie() is False


def test_launch_hidden_opens_downie_in_background_without_showing_it(monkeypatch):
    sent = []
    monkeypatch.setattr(dl.subprocess, "run", lambda cmd, **k: sent.append(cmd))

    dl.launch_hidden()

    assert sent == [["open", "-g", "-j", "-a", "Downie 4"]]


def test_wait_for_video_times_out_with_advice(monkeypatch, tmp_path):
    monkeypatch.setattr(dl, "POLL_S", 0.01)
    with pytest.raises(dl.DownieError, match="Start downloads automatically"):
        dl.wait_for_video(tmp_path, 0.05)


# deliver / probe / to_mp4 / write_info (real ffmpeg) --------------------------------------------

def make_clip(path, vcodec):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=1",
                    "-f", "lavfi", "-i", "sine=f=440:d=1", "-shortest", "-c:v", vcodec,
                    "-c:a", "aac", str(path)], check=True)


@needs_ffmpeg
@pytest.mark.parametrize("vcodec", ["libx264", "mpeg4"])
def test_deliver_writes_h264_mp4_and_info_json(tmp_path, vcodec):
    staged = tmp_path / "stage" / "My Reel Title.mp4"
    staged.parent.mkdir()
    make_clip(staged, vcodec)
    out = tmp_path / "media" / "Instagram-ABC" / "video.mp4"

    result = dl.deliver(staged, out, "https://www.instagram.com/reel/ABC/", False, True)

    assert result == out and not staged.exists()
    info = dl.probe(out)
    assert (info["vcodec"], info["acodec"], info["width"], info["height"]) == ("h264", "aac", 320, 240)
    meta = json.loads((out.parent / "video.info.json").read_text())
    assert meta["id"] == "ABC" and meta["extractor_key"] == "Instagram"
    assert meta["title"] == "My Reel Title" and meta["downloader"] == "downie"
    assert 0.9 <= meta["duration"] <= 1.1


@needs_ffmpeg
def test_deliver_keep_codec_moves_file_untouched(tmp_path):
    staged = tmp_path / "Clip.mp4"
    make_clip(staged, "mpeg4")
    out = tmp_path / "out" / "clip.mp4"

    dl.deliver(staged, out, "https://x.com/v", True, False)

    assert dl.probe(out)["vcodec"] == "mpeg4"
    assert not (tmp_path / "out" / "clip.info.json").exists()


# main -------------------------------------------------------------------------------------------

def patch_main(monkeypatch, tmp_path, app_installed=True):
    monkeypatch.setattr(dl, "STAGING_ROOT", tmp_path / "staging")
    monkeypatch.setattr(dl.subprocess, "run", fake_run(returncode=0 if app_installed else 1))


def test_main_reports_missing_app(monkeypatch, tmp_path, capsys):
    patch_main(monkeypatch, tmp_path, app_installed=False)
    assert dl.main(["https://x.com/v"]) == 1
    assert "not installed" in capsys.readouterr().err


def test_main_prints_staged_file_without_output(monkeypatch, tmp_path, capsys):
    patch_main(monkeypatch, tmp_path)
    track_visibility(monkeypatch)

    assert dl.main(["https://x.com/v"]) == 0
    assert capsys.readouterr().out.strip().endswith("Clip.mp4")


def track_visibility(monkeypatch):
    """Stub the Downie calls in main; return the list of visibility actions taken."""
    actions = []
    monkeypatch.setattr(dl, "launch_hidden", lambda: actions.append("launch_hidden"))
    monkeypatch.setattr(dl, "hide_downie", lambda: actions.append("hide") or True)
    monkeypatch.setattr(dl, "send_to_downie",
                        lambda url, staging, exact, on_poll=None: on_poll and on_poll())
    monkeypatch.setattr(dl, "HIDE_SETTLE_S", 0)

    def wait(staging, t, on_poll=None):
        on_poll and on_poll()
        return staging / "Clip.mp4"

    monkeypatch.setattr(dl, "wait_for_video", wait)
    return actions


def test_main_keeps_downie_hidden_by_default(monkeypatch, tmp_path):
    patch_main(monkeypatch, tmp_path)
    actions = track_visibility(monkeypatch)

    assert dl.main(["https://x.com/v"]) == 0
    # while queueing, after the link goes in, on each poll, and once more after Downie re-shows
    # itself on finish
    assert actions == ["launch_hidden", "hide", "hide", "hide", "hide"]


def test_main_warns_but_still_downloads_when_hiding_is_not_allowed(monkeypatch, tmp_path, capsys):
    patch_main(monkeypatch, tmp_path)
    track_visibility(monkeypatch)
    monkeypatch.setattr(dl, "hide_downie", lambda: False)

    assert dl.main(["https://x.com/v"]) == 0
    assert "could not hide Downie" in capsys.readouterr().err


def test_main_show_leaves_downie_alone(monkeypatch, tmp_path):
    patch_main(monkeypatch, tmp_path)
    actions = track_visibility(monkeypatch)

    assert dl.main(["https://x.com/v", "--show"]) == 0
    assert actions == []


def test_main_delivers_and_removes_empty_staging(monkeypatch, tmp_path, capsys):
    patch_main(monkeypatch, tmp_path)
    track_visibility(monkeypatch)
    monkeypatch.setattr(dl, "deliver", lambda staged, out, *a: out)

    assert dl.main(["https://x.com/v", "-o", str(tmp_path / "v.mp4")]) == 0
    assert capsys.readouterr().out.strip() == str(tmp_path / "v.mp4")
    assert list((tmp_path / "staging").iterdir()) == []


def test_main_keeps_staging_and_explains_on_failure(monkeypatch, tmp_path, capsys):
    patch_main(monkeypatch, tmp_path)
    track_visibility(monkeypatch)

    def fail(url, staging, exact, on_poll=None):
        raise dl.DownieError("never queued")

    monkeypatch.setattr(dl, "send_to_downie", fail)

    assert dl.main(["https://x.com/v"]) == 1
    err = capsys.readouterr().err
    assert "never queued" in err and "staging folder kept" in err
    assert len(list((tmp_path / "staging").iterdir())) == 1
