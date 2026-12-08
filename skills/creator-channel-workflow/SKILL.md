---
name: creator-channel-workflow
description: "Adapt a creator’s reel, long-form edit or story format to the user’s channel. Use for: Tamil/Tanglish talking-head reels, the Becoming Vignesh channel, Day-badge covers, story reels, style presets, Becoming Studio handoffs."
---

# Made for the Becoming Vignesh channel

Adapt a creator’s reel, long-form edit or story format to the user’s channel.

## Workflow

1. Use a supplied reference to identify the hook, speaking rhythm, caption placement and one repeatable visual cue. Ask which traits belong to this channel if that changes the edit. For a Tamil reel, preserve the speaker’s natural phrasing and confirm the caption language from the brief.
2. Build a beat sheet with spoken line, visual, audio cue and intended payoff. For a story, verify the central event and distinguish the lesson from the facts. Save a reusable preset only after the user accepts the choices.
3. For a Day 27 cover, return the badge text, headline, subject placement and one image prompt. For a full reel, deliver the edited reel or a timed handoff.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/becoming-reel-editor` — The master editor. Takes a raw Tamil talking-head recording and turns it into a finished 9:16 Instagram Reel: transcribes, cuts fillers, adds English captions, graphics, grade and sound. Every other video skill runs inside it as a tool.
- `/reel` — One command that runs the whole reel pipeline from start to finish: voice clean-up, transcript, cuts, B-roll, motion graphics, colour, sound, captions, a 4K render and a quality check.
- `/tamil-reel-script-generator` — Writes reel scripts and hooks in natural spoken Tanglish using the Hook, Retain, Reward method, with key words and B-roll cues marked for the edit.
- `/vignesh-storytelling` — Writes a 70-second story reel: one real, fact-checked story with a twist, then the hidden lesson, an action for today and one CTA. Keeps a log so no story repeats.
- `/ae-style-edit` — An After Effects look built from code: two-tier amber captions, sticker cards above the head, a giant word behind the subject, paper scenes with handwriting.
- `/wave-background` — Graphic or B-roll panels pour in behind the speaker with a moving liquid wave edge, swap by pouring over each other, then drain away.
- `/youtube-longform-editor` — Edits talking-head plus screen-recording footage into a 16:9 YouTube video, in a style decoded from three high-performing reference videos.
- `/becoming-audio-mixer` — The sound stage of a reel: shortlists trending Tamil songs, plans where music rises and dips, places sound effects and masters to Instagram loudness.
- `/becoming-reel-cover-prompt` — Writes copy-paste image prompts for reel covers using the channel's fixed Day-badge template.
- `/reel-panel` — A quality check for a finished reel: size, frame rate, loudness, caption safety and pacing, with a pass or fail on each.
- `/style-clone` — Studies reference reels and extracts their pace, caption style, colour and audio feel into a reusable preset, then applies it to new footage.
- `/caption-styles` — Thirteen ready caption looks (bold, karaoke, word pop, box highlight, minimal, luxury serif and more) to pick from by name.
- `/becoming-studio-handoff` — Reads a project file exported from the Becoming Studio app and carries out the edit or change request in it.
- `/founder-bookshelf` — A business and self-growth adviser built on the core ideas of eleven entrepreneur books.

## Local toolchain
- Full reel (`/becoming-reel-editor`, `/reel`) = the video-editor pipeline: probe -> clean_audio -> transcribe (`--language ta`,
  model large-v3) -> cut plan + manual EDL -> joins check -> remap -> B-roll/graphics -> mix -> captions -> loudness -> export_check.
- Caption language comes from the brief. For English captions on Tamil speech, translate from the transcript and keep the speaker's meaning;
  Tamil-script words render with Noto Sans Tamil automatically.
- 4K render: only when requested. Upscale with `scale=2160:3840:flags=lanczos` at export; QC with `--spec reel` (accepts 2160x3840).
- `/reel-panel` = `sa export_check final.mp4 --spec reel` plus a look at the contact sheet.
- `/becoming-audio-mixer` = `sa mix` with a cue sheet; trending songs must be licensed for the platform. Use Instagram's in-app audio when the user can't license the track.
- `/style-clone`: measure the reference (cuts/min via `export_check`, caption frames via `captions frame`, loudness), then write a preset in `presets/`.
- The source creator's Day badge, amber captions and 4K export are that creator's choices: apply them only when the user asks.
- Presets: save to `presets/<channel>.json` only after the user approves the edit (template in `presets/`).

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
