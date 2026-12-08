---
name: video-editor
description: "Cut footage, find highlights, add captions or assemble a finished video. Use for: raw footage, talking-head cuts, remove silences/fillers/retakes, highlights and clips, captions/subtitles, B-roll, effects, background removal."
---

# Editing talking-head video

Cut footage, find highlights, add captions or assemble a finished video.

## Workflow

1. Inspect duration, frame rate, orientation and audio tracks. Build a word-timed transcript. Mark the strongest complete take, retakes, fillers and intentional pauses. Preserve the original assets and work on a new timeline.
2. Cut at phrase boundaries, listening across each join. Lock the cut before timing captions or B-roll. Anchor each insert to a spoken word and return to the speaker when the insert has made its point. Remap every overlay to the edited timeline.
3. Deliver the requested export with duration and format. With transcript-only input, give source in/out, retained line, reason and overlay cue for each edit. Check sync at the first and last spoken lines.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/edit` — Edits a talking-head video end to end: cuts dead space, adds captions, visuals and music.
- `/video-use` — Edits any video by conversation: transcribe, cut, grade, overlay and subtitle.
- `/ghost-editor` — Turns a raw phone recording with retakes and pauses into a clean talking-head reel.
- `/clean-cut` — Step 1 of the pipeline: turns raw footage into a clean master cut.
- `/cut-video` — Tightens a long recording hard: removes silences, fillers, false starts and repeats.
- `/clean-audio` — Finds the background noise in a video and picks the right clean-up method.
- `/make-tsx` — Step 2 of the pipeline: builds the visual beats over the master cut.
- `/suggest-sfx` — Step 4 of the pipeline: proposes tasteful sound effects for each beat.
- `/effects` — Adds any of 51 video effects to a talking-head clip (orbit, spotlight, checklists, glass widgets).
- `/clipify` — Finds the best moments in a video and cuts them into clips.
- `/shorts` — Pulls viral-ready short clips out of a long video, with you choosing along the way.
- `/find-broll` — Finds B-roll for each moment of an edit and places it on the right word.
- `/motion-broll` — Turns a talking-head video and transcript into motion-graphic B-roll timed to the words.
- `/talking-head-b-roll` — Decides line by line where B-roll graphics belong and builds them.
- `/object-separation` — Cuts a person, product or hand out of the background on your own computer.
- `/talking-head` — Creates an AI talking head from your own photos and a voice sample.
- `/brand-setup` — Sets your palette, fonts and wordmark so every video looks like your channel.
- `/fake-screencast` — Turns static screenshots into a fake screen recording with a moving cursor.
- `/vidtsx-2d-generator` — Generates ready-to-render 2D video scenes from a shot description.
- `/onetake` — Makes short product motion videos in the style of high-end launch clips.

## Local toolchain
1. Inspect: `sa probe raw.mp4 --json projects/<job>/probe.json` (flags VFR, rotation, missing audio)
2. Transcript: `sa transcribe raw.mp4 --language ta --out-dir projects/<job>` -> `.words.json`, `.txt` (line anchors),
   `.review.txt` (low-confidence words: fix names/Tamil spellings before captioning). English captions from Tamil speech:
   add `--task translate`, then check meaning line by line against the Tamil.
3. Mechanical pass: `sa cut plan <stem>.words.json --out edl.json --max-gap 0.45`. Then edit `edl.json` yourself for best take,
   retakes and intentional pauses (times are SOURCE seconds; keep a `note` per segment).
4. Render and listen: `sa cut render raw.mp4 edl.json --out cut.mp4`, then `sa cut joins cut.mp4 edl.json --out joins.mp4`.
5. Lock, then remap: `sa cut remap <stem>.words.json edl.json --out cut.words.json`. Everything after this uses the edited timebase.
6. Captions: `sa captions build cut.words.json --out cut.ass --style bold|karaoke|wordpop|box|minimal`;
   check a held frame `sa captions frame cut.mp4 --ass cut.ass --at <s> --out check.png --guides` (open the PNG); burn with `sa captions burn`.
7. B-roll: `sa stock_search "<query>" --type video --orientation portrait --download 2 --to projects/<job>/broll --trigger "<word>" --at <s>`
   (logs source, licence and trigger word in `broll_log.csv`). Overlay with FFmpeg `overlay=enable='between(t,a,b)'` or in Remotion/HyperFrames.
8. Sound and master: sound-and-music skill (`sa mix`, `sa loudness`). QC: `sa export_check final.mp4 --spec reel`.
- Highlights (`/clipify`, `/shorts`): score transcript passages for a self-contained hook -> payoff; PySceneDetect for visual cuts.
- Background removal (`/object-separation`): `rembg` runs locally (frames/images; models download to `models/u2net` on first use).
- Not available locally: AI talking-head generation (`/talking-head`) needs an external service; prepare the inputs and say so.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
