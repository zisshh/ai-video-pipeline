# AI Video Editor

Edits the user's videos in the style of any creator tracked by the research agent. Built on the
NextWork plugins `ai-editor` (setup, cut, style-edit, taste) and `creator-teardown`, installed for
this folder only. Source: github.com/nextwork-projects/ai-video-editor.

Tool home: `~/.ai-video-editor/` (venv, Remotion renderer, faster-whisper model, taste).
Research project: `../video-research-agent`, the sibling folder in this repo (called RESEARCH below).

## "Edit this like <creator> [<style>]"

For example "edit my video like moksh vasanth" or "edit my video like moksh vasanth sit-down talk".

1. Find the creator in `RESEARCH/creators.md` by name or handle (case and spacing do not matter).
   Not there: say so and offer `RESEARCH/scripts/new-creator.sh`. Never guess a different creator.
2. Pick the style. Read `RESEARCH/<platform>/<handle>/creator.md`. If it has a Styles table, match
   the words after the creator's name against each row's Style and "Say" cells (case, spaces and
   hyphens do not matter). No style named: the row marked Default. A style named that matches no
   row: list the creator's styles and ask; never guess. No Styles table: the creator has one style.
3. Read the creator's context from `RESEARCH/<platform>/<handle>/`:
   - `creator.md` (format, what to copy, the chosen style's Notes), then whichever of
     `guides/creator-summary.md`, `guides/editing-style-guide.md`,
     `guides/speaking-style-guide.md`, `guides/content-intelligence-report.md` exist. With several
     styles, use only the patterns labelled for the chosen style plus the unlabelled ones.
   - `videos/*.md` only when a specific reference video is needed.
4. The measured profile (call it PROFILE): the chosen row's Profile, as
   `creator-teardowns/<handle>/styles/<style>.json`; with one style,
   `creator-teardowns/<handle>/style.json`. `creator-teardowns/<handle>` is a link to the
   creator's `RESEARCH/<platform>/<handle>/teardown/`, so the teardown scripts write straight into
   the creator's folder. If PROFILE is missing, build it first (below).
5. Use PROFILE wherever the skills say `style.json`: `plan.py PROFILE edits/<name>/words.json`,
   `check.py plan edits/<name> --style PROFILE`, and the cut's pause target
   `build_timeline.py ... --max-pause <PROFILE pace.max_pause_s>`.
6. Aspect from PROFILE `aspect`, else from `creator.md` Format: short-form -> `--aspect 9:16`,
   long-form -> `--aspect 16:9` (overlay layout; split is vertical only).
7. If the style's Notes say it needs B-roll and the user gave only a talking take, say so before
   cutting: the edit gets the style's captions, pace and zoom, but not the B-roll cuts (see
   Several clips).
8. Then the normal flow: `cut`, approve, `style-edit` with that handle and PROFILE, stills, render.
   Name the style used in the first message ("Moksh Vasanth, voice-over montage (default)").

When sources disagree, this order wins:

1. The user's taste (`~/.ai-video-editor/taste.md` / `taste.json`).
2. Measured numbers in PROFILE (pace, cuts, zoom, captions). Never overwrite them by hand.
3. Research guides: hook structure, section lengths, call to action, which visuals and on-screen
   text to use in `visuals.json`. Patterns marked tentative are suggestions only.

If the guides are missing, say so in one line and continue with `style.json` alone.

## Building a creator's style.json

The research agent saves each video once and links it as `teardown/video/<id>.mp4`; reuse those.

- **YouTube / TikTok**: write the creator's `links.md` URLs to a file, then run the teardown as its
  skill says: `fetch.py list <handle> --urls <file>`, `visual.py download <handle>` (cached files are
  skipped), `fetch.py transcribe <handle>`, `visual.py measure <handle>`, then fill `captions`.
- **Instagram** (yt-dlp cannot list it): write `creator-teardowns/<handle>/videos.json` yourself:
  `{"handle": "<handle>", "platform": "instagram", "median_views": 0, "videos": [{"id": "<id>",
  "webpage_url": "<url>", "duration": <seconds>, "view_count": null}, ...]}` with one entry per
  `teardown/video/<id>.mp4`. Then `fetch.py transcribe <handle> --ids <id>,<id>,...` and
  `visual.py measure <handle>`, then fill `captions`.

`visual.py measure` blends every reel into one `style.json`. When the creator has several styles,
build one profile per style with `RESEARCH/scripts/style_profile.py` (see "Creators with several
styles" in `RESEARCH/CLAUDE.md`), and re-run it with `--default` after any re-measure.

When yt-dlp cannot download a video (Instagram often), use the Downie fallback:
`downie-dl "<url>" -o creator-teardowns/<handle>/video/<id>.mp4`. Prefer having the research
agent download it into the creator's `media/` first, so both projects share one file.

## Several clips

The cut takes one take. When the user hands over several clips of themselves talking, join them in
the order given into `inputs/<name>-joined.mp4` (ffmpeg concat; re-encode when codecs or sizes
differ) and cut that. Never modify the originals. Inserting the user's own B-roll video clips is
not something the plugin does: say so rather than faking it.

## Defaults for this project

- Render on **GitHub Actions** first to save the laptop (free, private repo, 2,000 minutes a month).
  Show the minute estimate before rendering. Fall back to the laptop only when the user asks.
- Never make a render repo public. Footage stays in private repos only.
