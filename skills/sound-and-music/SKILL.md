---
name: sound-and-music
description: "Mix dialogue, music and effects or time an animation to audio. Use for: denoise, voice clean-up, music ducking, SFX, loudness/LUFS, beat sync, soundtrack, audiogram."
---

# Sound and music

Mix dialogue, music and effects or time an animation to audio.

## Workflow

1. Identify the dialogue, music and effects stems. Inspect a quiet passage and the loudest line. Choose denoising for steady noise, isolation for competing music, and the lightest processing that keeps consonants clear.
2. Mark cue times on the locked cut. Duck the bed under speech, ease it up between lines, and reserve accents for visible changes. For beat edits, align strong cuts to musical accents while preserving speech cadence.
3. Return the mix or a cue sheet with time, sound, level change and purpose. Measure integrated loudness and true peak against the delivery brief and compare dialogue intelligibility before and after.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/real-sfx` — Sound design using real recorded sounds from your own libraries, placed on the exact frame.
- `/sound-effects` — Adds a measured sound pass to a motion-graphics video.
- `/earshot` — Lets Claude "listen": measure, compare and choose sounds it cannot hear.
- `/soundtrack` — Composes background music in code to fit an animation.
- `/beat-sync-editing` — Cuts to the beat and fixes pacing: match cuts, J-cuts and L-cuts.
- `/audiogram` — Turns a podcast or audio clip into a waveform video.

## Local toolchain
- Diagnose: `sa clean_audio analyze raw.mp4` -> noise floor, SNR, background variability, quietest passage, loudest line, recommended method.
- Clean: `sa clean_audio process raw.mp4 --method afftdn|demucs|clearvoice --out clean.wav --mux clean.mp4`
  (afftdn = steady hiss/fan; demucs = music or voices behind speech, runs on the GPU; clearvoice = heavy steady noise).
- Compare at matched volume: `sa clean_audio compare raw.mp4 clean.wav --start <s> --dur 8 --out ab.wav`.
- Mix to a cue sheet (edited timeline): `sa mix cut.mp4 --cues cues.json --out mixed.mp4 --target instagram`
  (sidechain ducking under speech, SFX at exact times, limiter, two-pass loudness).
- Measure: `sa loudness measure master.mp4`; normalise: `sa loudness normalize in.mp4 --out out.mp4 --target instagram|youtube|podcast|broadcast`.
- `/earshot`: measure instead of guessing: loudness, `clean_audio analyze`, and `hyperframes audio <file>` (onsets, hits, silence).
- `/beat-sync-editing`: `hyperframes beats` (wrapper in tools\bin) writes beat times; snap cuts to beats within one frame where the speech allows.
- `/soundtrack`: synthesise in Python (numpy + Pedalboard effects) to a WAV that fits the cut length.
- `/audiogram`: FFmpeg `showwaves`/`showfreqs` over a background, plus captions from the transcript.
- Sound assets: `sa stock_search "<sound>" --type audio` (Openverse, licence logged).

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
