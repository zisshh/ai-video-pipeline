# AI Video Pipeline

Two Claude Code projects that work together. You don't run commands by hand: open the project
in Claude Code and ask in plain English. Each folder's `CLAUDE.md` tells Claude what to do.

| Folder | What it does |
|---|---|
| `video-research-agent/` | Downloads a creator's videos, transcribes them and writes evidence-backed style guides, one folder per creator. |
| `ai-video-editor/` | Edits **your** raw video in a creator's style: cuts retakes and pauses, then adds captions, zooms and pace measured from that creator. It reads the research folder. |

The editor uses NextWork's `ai-editor` and `creator-teardown` Claude Code plugins
([nextwork-projects/ai-video-editor](https://github.com/nextwork-projects/ai-video-editor)).
The research side follows NextWork's "Build a Claude Video Research Agent" project.

**Keep the two folders next to each other.** They find each other through relative paths
(`ai-video-editor/creator-teardowns/<handle>` links to `video-research-agent/<platform>/<handle>/teardown`).

## What's included

- One analysed creator, **Moksh Vasanth** (Instagram, 3 reels), with two named styles:
  `voiceover-montage` (the default) and `sit-down-talk`. Guides, transcripts, storyboards and
  measured style profiles are all in the repo.
- A started creator, **NextWork** (YouTube, long-form), with no analysis yet.
- Not included, because they're large or are other people's videos: the downloaded creator videos
  (`media/`), the audio extracted from them (`audio/`) and the Whisper model. The setup steps
  below download the model. The pipeline downloads the videos again if you need them.

## Requirements

- macOS (Linux works for everything except the optional Downie fallback)
- [Claude Code](https://claude.com/claude-code) with a Claude subscription
- [Homebrew](https://brew.sh)
- Python 3.10+, Node 18+ and git (the editor's setup checks and installs these)

## Setup

### 1. Clone

```bash
git clone https://github.com/zisshh/ai-video-pipeline.git
cd ai-video-pipeline
```

### 2. Install the research tools

```bash
brew install ffmpeg yt-dlp whisper-cpp
```

### 3. Download the Whisper model (about 470 MB)

```bash
curl -L -o video-research-agent/models/ggml-small.en.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.en.bin
```

Use `small.en`. The research agent never uses the tiny model.

### 4. Install the editor plugins

```bash
cd ai-video-editor
claude
```

When Claude Code asks whether to trust the folder, say yes. It then offers to install the
`nextwork` marketplace and the two plugins listed in `.claude/settings.json`. Accept both. If
it doesn't offer, run these inside Claude Code:

```
/plugin marketplace add nextwork-projects/ai-video-editor
/plugin install ai-editor@nextwork
/plugin install creator-teardown@nextwork
```

Restart Claude Code in `ai-video-editor/`, then say **"set up the editor"**. The setup skill
installs everything else, one step at a time with a check after each: a Python venv, ffmpeg,
Node, the transcription model and the Remotion renderer, all in `~/.ai-video-editor/`. It also
covers two optional extras: an ElevenLabs key for more accurate transcripts, and the GitHub CLI
for free renders on GitHub Actions.

If Claude Code can't see the research folder, run `/add-dir ../video-research-agent` once.

### 5. Optional: the Downie fallback (macOS, paid app)

yt-dlp often can't download Instagram videos without a login. This project never gives yt-dlp
cookies or a login. When yt-dlp fails, the research agent can download through the
[Downie 4](https://software.charliemonroe.net/downie/) app instead:

```bash
mkdir -p ~/.local/bin
ln -s "$PWD/video-research-agent/scripts/downie_dl.py" ~/.local/bin/downie-dl
```

Make sure `~/.local/bin` is on your PATH, and turn on "Start downloads automatically" in
Downie's settings. Without Downie, the agent marks those links `manual` and asks you to save
the video yourself.

## Using it

### Research a creator

```bash
cd video-research-agent
claude
```

> Add Jane Doe, a YouTube creator who makes long-form videos: https://www.youtube.com/@janedoe.
> Here are 3 of her videos: <link> <link> <link>. Analyse them.

Claude creates the creator's folder with `scripts/new-creator.sh`, then downloads, transcribes
and analyses each video. The guides go in `youtube/jane-doe/guides/`. `creators.md` lists every
creator.

When a creator has distinct styles, ask Claude to split them. For example: "Moksh has two
styles: voiceover montage and sit-down talk. Make voiceover montage the default." Each style
gets its own profile in `teardown/styles/`.

### Edit your video like a creator

```bash
cd ai-video-editor
claude
```

> Edit ~/Movies/my-take.mov like moksh vasanth sit-down talk

If you leave out the style, you get the creator's default style. Claude cuts the video first and
opens a page where you approve the cut. It then builds the styled edit, shows you stills and
renders. Edits go in `ai-video-editor/edits/`, which is not committed.

Rendering: this project defaults to free GitHub Actions renders in a **private** repo, which
saves your laptop. Say "render on my laptop" if you'd rather render locally. Never make a
render repo public: it contains your footage.

Your preferences go in `~/.ai-video-editor/taste.md`. When you react to a result ("captions
too small", "too slow"), the editor saves it and uses it from then on.

## Layout

```
video-research-agent/
  CLAUDE.md                 the research agent's instructions (pipeline, rules, handoff contract)
  creators.md               registry of creators
  models/                   whisper model (downloaded in setup)
  scripts/
    new-creator.sh          scaffold a creator
    style_profile.py        one measured profile per named style
    downie_dl.py            Downie fallback downloader
    test_*.py               tests
  <platform>/<handle>/      creator.md, links.md, videos/, guides/, transcripts/, storyboards/, teardown/
ai-video-editor/
  CLAUDE.md                 the editor's instructions ("edit this like <creator> [<style>]")
  .claude/settings.json     enables the NextWork plugins and gives access to the research folder
  creator-teardowns/        links to each creator's teardown/ folder
```

## Tests

```bash
cd video-research-agent/scripts
uvx --with pytest-cov pytest -q -p no:cacheprovider test_style_profile.py test_downie_dl.py
```

(`uvx` comes with [uv](https://docs.astral.sh/uv/): `brew install uv`.)

## Ground rules the agents follow

- Never pass browser cookies or a social-media login to yt-dlp. If YouTube rate-limits you
  (HTTP 429), wait and retry later.
- A failed link is recorded, and the batch carries on.
- Claims in the guides cite timestamps or storyboard frames. A pattern counts as recurring
  only when two sources show it.
