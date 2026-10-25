# Video Research Agent

Analyses creators' videos into evidence-backed style guides, one folder per creator, sorted by
platform. Follows the NextWork project "Build a Claude Video Research Agent".

The sister project `../ai-video-editor` (the sibling folder in this repo) edits the user's videos in any
creator's style, reading these folders. See **Handoff**.

## Layout

```
creators.md                  registry: every creator, platform, format, styles, folder
models/ggml-small.en.bin     shared whisper.cpp small English model (never the tiny model)
scripts/new-creator.sh       scaffolds a creator; always use it, never build the tree by hand
scripts/style_profile.py     one measured profile per named style (Creators with several styles)
<platform>/<handle>/         platform: instagram | youtube | tiktok; handle: lowercase-hyphenated
  creator.md                 profile: who, format, styles, what to copy, status
  links.md                   one row per source link: Label (the id) | URL | Status | Note
  videos/<id>.md             one note per link (template below)
  run-status.md              scan and download results
  media/<Extractor>-<id>/video.mp4 + video.info.json
  storyboards/<Extractor>-<id>_NNN.jpg
  audio/<Extractor>-<id>.wav            16 kHz mono PCM
  transcripts/<Extractor>-<id>.json     whisper-cli --output-json-full
  guides/                    research reports (Handoff contract)
  teardown/                  the editor's creator-teardown output: style.json, teardown.md, video/
    styles/<style>.json      one profile per named style, when the creator has several
```

`<Extractor>` is yt-dlp's extractor key: `Youtube`, `Instagram`, `TikTok`.

## Adding a creator

```bash
scripts/new-creator.sh <instagram|youtube|tiktok> "<Display Name>" <short|long> [profile-url]
```

`short` = vertical 9:16 reels/shorts, `long` = horizontal 16:9 videos. The script also adds the row
to `creators.md` and links `ai-video-editor/creator-teardowns/<handle>` to the creator's `teardown/`.

## Adding links

For every link the user gives:

1. Work out the id: YouTube video id (`v=` value), Instagram shortcode (the part after `/reel/` or
   `/p/`), TikTok video id.
2. Add a row to the creator's `links.md` with status `pending`.
3. Create `videos/<id>.md` from this template. Never overwrite an existing note.

```markdown
# <title, or the id until the title is known>

- Creator: <Display Name>
- Platform: <platform>
- URL: <url>
- ID: <id>
- Length: <m:ss, once known>
- Added: <YYYY-MM-DD>
- Status: pending | downloaded | analysed | manual | failed: <reason>

## Files

- Media: media/<Extractor>-<id>/video.mp4
- Transcript: transcripts/<Extractor>-<id>.json
- Storyboards: storyboards/<Extractor>-<id>_NNN.jpg
- Teardown: teardown/video/<id>.mp4 (link to the media file)

## Why this video

<the user's note, if any>

## Content card

(Filled after analysis.)
```

Keep `links.md` status and the note's status in step.

## Rules

- Work inside one creator folder at a time. Process its links one at a time.
- Never give yt-dlp browser cookies or a social-platform login (`--no-cookies
  --no-cookies-from-browser`). The Downie fallback uses whatever the user set up inside Downie.
- Record failed links and continue. One failed source never stops the batch.
- Use ffmpeg for conversion and whisper-cli for transcription.
- Call a pattern recurring only when two source moments support it. Label single-source
  observations as tentative.
- Cite timestamps for spoken claims and storyboard filenames for visual claims. Keep evidence
  separate from interpretation. Do not invent unsupported details.

## Pipeline (paths relative to `<platform>/<handle>/`)

1. **Scan** each `links.md` row without downloading: `yt-dlp --simulate --no-cookies
   --no-cookies-from-browser <url>`. Write `run-status.md`.
2. **Download** rows marked available, as H.264 mp4 so the editor can reuse the file:
   `yt-dlp --no-cookies --no-cookies-from-browser --write-info-json -S "vcodec:h264,res:1080"
   --remux-video mp4 -o "media/%(extractor_key)s-%(id)s/video.%(ext)s" <url>`.
3. **Share with the editor**: `ln -s ../../media/<Extractor>-<id>/video.mp4 teardown/video/<id>.mp4`.
   One download serves both projects.
4. **Storyboards**: `ffmpeg -y -i <video> -vf "fps=1/N,scale=960:-2" storyboards/<source>_%03d.jpg`.
   N = 5 for long-form, 1 for short-form (reels cut every 1-2 s).
5. **Audio**: `ffmpeg -y -i <video> -ar 16000 -ac 1 -c:a pcm_s16le audio/<source>.wav`.
6. **Transcribe**: `whisper-cli -m ../../models/ggml-small.en.bin -f audio/<source>.wav
   --output-json-full -of transcripts/<source>`.
7. **Audit** (read-only): each available source has video + info.json, at least one storyboard,
   and one transcript. Print PASS/FAIL per source and the totals.
8. **Reports** into `guides/` (Handoff). Fill each video's Content card in `videos/<id>.md` too.
   Update `creator.md` Status.

YouTube may answer HTTP 429 (rate limit). Wait and retry later. Never add cookies to get around it.

## Creators with several styles

When the analysis shows two or more distinct styles (for example a captioned montage and an
uncaptioned sit-down talk), one blended `style.json` copies neither. Give each style its own
profile, measured only from the reels in that style:

1. Pick a kebab-case name per style (`voiceover-montage`, `sit-down-talk`) and the default: the
   one the user names as default, else the one they like most.
2. After the editor's `visual.py measure` has run (it writes `teardown/video/<id>.visual.json`),
   build each profile with the editor's venv:
   ```bash
   ~/.ai-video-editor/venv/bin/python scripts/style_profile.py <platform>/<handle>/teardown \
     <style> <id> [<id> ...] [--aspect 9:16|16:9] [--no-zoom] [--default]
   ```
   `--default` also copies the profile to `teardown/style.json`. `--aspect` sets the editor's
   output frame when the source frame differs (4:3 renders as 9:16 for short-form). `--no-zoom`
   when the measured zooms are cuts between differently framed shots, not real zooms.
3. Set each profile's `captions` by hand from the storyboards (the script keeps them on re-runs).
4. Add the Styles table to `creator.md` (Style | Say | Profile | Default | From | Notes). "Say"
   lists the words the user may use for it. Notes say what the style needs, such as B-roll clips.
   Update the creator's Styles cell in `creators.md`.
5. Label style-specific patterns in the guides with the style's short name.

Re-running `visual.py measure` rewrites `style.json` with a blend of every reel: re-run
`style_profile.py ... --default` for the default style afterwards.

## When yt-dlp fails: the Downie fallback (Instagram and others)

yt-dlp often cannot fetch Instagram without a login. Try each link once with yt-dlp. If the
download fails, use the user's Downie 4 app through `downie-dl` (`scripts/downie_dl.py`, on PATH):

```bash
downie-dl "<url>" -o media/<Extractor>-<id>/video.mp4 --info-json
```

It writes an H.264 MP4 plus `video.info.json`, so the pipeline continues from step 3 unchanged.
Add "Downloaded with: downie" to the link's `videos/<id>.md`. It needs Downie's "Start downloads
automatically" setting on; its error message says what to check. If Downie fails too, set the
status to `manual` and ask the user to save the file at that path themselves.

## Handoff to ai-video-editor (contract)

The editor reads these files by exact name in each creator's `guides/`. Keep names and headings
stable.

| File | Content |
|---|---|
| `content-intelligence-report.md` | One card per video: Summary, Hook, exactly three Key Points, Call to Action, Visual Evidence, Delivery Evidence, Source |
| `editing-style-guide.md` | Editing Overview, Opening Structure, Shot and Cut Rhythm, B-Roll and Supporting Visuals, On-Screen Text and Graphics, Transitions and Motion, Colour and Typography, What Varies by Video, Evidence Index |
| `speaking-style-guide.md` | Speaking Overview, Hook Patterns, Sentence and Phrase Patterns, Vocabulary and Signature Language, Pacing and Pauses, Explanation Structure, Calls to Action, Tone and Energy, What Varies by Video, Evidence Index |
| `creator-summary.md` | Creator at a Glance, Most Useful Patterns (max 5), Video Comparison, Creator Playbook (five-step sequence, hook template, section lengths), Tentative Observations, Evidence Appendix |
