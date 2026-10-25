# Editing Style Guide: Moksh Vasanth

Based on three reels (short names in `content-intelligence-report.md`). He uses two styles:

- **Montage**: Clarity only (9:16, 2024). Voice-over over fast B-roll, captions on.
- **Sit-down**: Gold mine and See you win (4:3, 2026). One seated shot in a scenic place, no captions.

The editor uses one measured profile per style: `teardown/styles/voiceover-montage.json` (the
default, also `teardown/style.json`) and `teardown/styles/sit-down-talk.json`.

A pattern is **recurring** when two source moments support it; anything from one reel is
**tentative**. `fNNN` = storyboard frame (≈ second NNN−1); cut and zoom numbers are measured
(`teardown/video/<id>.visual.json`).

## Editing Overview

| | Montage (Clarity) | Sit-down (Gold mine) | Sit-down (See you win) |
|---|---|---|---|
| Frame | 9:16, 720×1280 | 4:3, 960×720 | 4:3, 960×720 |
| Cuts per 10 s | 6.1 | 3.0 | 1.0 |
| Median shot | 1.46 s | 1.88 s | 7.63 s |
| Captions | yes | none | none |
| B-roll | 35 of 43 frames | first 24 s only | none |
| Zoom | none real (see Motion) | slow push-ins, 13.5/min | slow push-ins, 1.5/min |

## Opening Structure

- **Recurring:** the content starts on frame one. No title card, logo or intro in any reel (f001 in
  all three), and speech starts at 0.0 s.
- **Recurring:** cuts are front-loaded. Gold mine has 10 of its 16 cuts before 00:24; See you win has
  4 of its 8 in the first 6 s (1.6, 2.0, 2.8, 5.8 s), then holds long shots.
- **Tentative (montage):** three looks in three seconds: suit at a café f001, shirtless at a window
  f002–f003, writing at a desk f004. The caption hook is on screen from f001.

## Shot and Cut Rhythm

- Montage: 1–2 s per shot (median 1.46 s, 26 cuts in 42.8 s), steady from start to end.
- Sit-down: 2–8 s per shot. **Recurring:** jump cuts inside the same framing to drop pauses
  (Gold mine 30.7, 34.4, 49.3, 50.0 s; See you win 14.1, 21.8, 34.7, 53.6 s). The cut tightens pauses
  to about 0.38 s (the sit-down profile's `max_pause_s`; the montage's is 0.36 s).

## B-Roll and Supporting Visuals

- **Recurring (Clarity, Gold mine):** B-roll shows what he is saying at that moment.
  - "when I write things down" [00:02.8] → writing at a desk f004
  - "ink on paper" [00:05.1] → top-down hands on a journal f008
  - "my old journals" [00:09.1] → journals on a bed f013
  - "sit at a cafe" [00:26.6] → coffee pour f028
  - "being on an altitude" [00:29.8] → plane wing f032
  - "my father" [Gold mine 00:00.0] → with his dad f003–f004
- **Recurring:** all B-roll is his own footage of himself and his life, never stock (Clarity
  f002–f043; Gold mine f003–f024).
- **Recurring:** the sit-down set is a big scenic location, filmed wide (Gold mine coastal cliff
  village f025; See you win alpine cliff f001).
- **Tentative (montage) shot types:** top-down hands (f008, f030), point-of-view (f013), walking away
  from camera (f017, f026), selfie (f025, f036), low angle from the ground (f041–f043), objects
  (sticky notes f014, bookshelf f038).

## On-Screen Text and Graphics

- **Recurring:** no on-screen text at all in the sit-down reels (every frame of Gold mine and See you
  win).
- **Recurring:** no logos, icons, lower thirds or graphics in any reel.
- **Tentative, montage captions (Clarity):**
  - White capitals in a Helvetica-style bold (closest free font: Arimo 700). No box, no colour
    highlight, no outline.
  - Cap height about 1.5% of the frame height. The first line is centred about 27% from the top;
    later lines stack below it.
  - Sentence captions that build phrase by phrase: f017 "PLUS IT'S WILD TO LOOK AT", then f018 adds
    "HOW MY / THOUGHT PATTERNS HAVE EVOLVED".
  - One key phrase per sentence in bold italic, about 1.6× larger (about 2.3% cap height):
    SUPERPOWER f003, INK ON PAPER f008, OLD JOURNALS f013, THOUGHT PATTERNS f018, CRYSTAL CLEAR f021,
    'DELIBERATE THINKING SPRINTS' f023, CLEAR THINKER f037.
  - The text is edited, not a raw transcript: "JUST ME AND MY DEMONS" f035; the last line trails off
    with ".." f043.
- **Tentative:** a small white chevron icon sits bottom-right in Gold mine (f001, f021–f053). Its
  source is unknown.

## Transitions and Motion

- **Recurring:** hard cuts only. No dissolves, wipes or whip pans in any sampled frame.
- **Recurring (Gold mine, See you win):** slow push-ins on the seated shot, 0.92–1.15× over about 1 s
  (Gold mine 25.3, 30.7, 37.0, 42.0, 43.0, 46.0, 47.0 s; See you win 0.1, 12.9 s). The measured profile
  is push, 1.06×, on emphasis.
- Clarity's measured "punch zooms" (2.0× and 0.5× at 6.8, 9.1, 28.0, 32.4, 34.7 s) land exactly on
  cuts between differently framed shots. They are cuts, not zooms.

## Colour and Typography

- Natural light and no visible grade in any reel.
- **Tentative (montage):** warm sun with hard shadows (f004–f007, f023–f029); night shots stay dark
  (f010–f012, f035).
- **Recurring (sit-down):** bright daylight, scenery fully exposed, his face fairly small in frame
  (Gold mine f025; See you win f001), 4:3 frame.
- Typography: see the montage captions above (Clarity only).

## What Varies by Video

- Frame: 9:16 (Clarity) against 4:3 (both 2026 reels).
- Captions: on (Clarity) or off.
- B-roll: most of the reel (Clarity), first 24 s (Gold mine), none (See you win).
- Length: 43 s, 53 s, 81 s.

## Evidence Index

| Short name | Media | Storyboards | Transcript | Measured |
|---|---|---|---|---|
| Clarity | `media/Instagram-DAlW4CKvT2n/video.mp4` | `storyboards/Instagram-DAlW4CKvT2n_001…043.jpg` | `transcripts/Instagram-DAlW4CKvT2n.json` | `teardown/video/DAlW4CKvT2n.visual.json` |
| Gold mine | `media/Instagram-Dc8DstgKXg-/video.mp4` | `storyboards/Instagram-Dc8DstgKXg-_001…053.jpg` | `transcripts/Instagram-Dc8DstgKXg-.json` | `teardown/video/Dc8DstgKXg-.visual.json` |
| See you win | `media/Instagram-DdD_3gkq9YS/video.mp4` | `storyboards/Instagram-DdD_3gkq9YS_001…081.jpg` | `transcripts/Instagram-DdD_3gkq9YS.json` | `teardown/video/DdD_3gkq9YS.visual.json` |

Contact sheets with times burned in: `teardown/sheets/<id>-NN.jpg`.
