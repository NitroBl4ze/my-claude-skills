---
name: motion-design
description: "Direct the timing, colour, composition and visual hierarchy of motion. Use for: easing, timing, overshoot, stagger, colour palette for motion, art direction, shot composition, motion critique."
---

# Motion design craft

Direct the timing, colour, composition and visual hierarchy of motion.

## Workflow

1. Freeze the opening, emphasis and landing frames. Locate the focal point in each. Use the brief to choose the visual tone, spacing grid and contrast.
2. Give the primary change the clearest motion path. Stagger secondary objects, tune easing to perceived weight and use overshoot only where it supports the tone. Keep captions readable through colour changes.
3. Deliver a motion specification with key poses, durations, easing and colour roles. For a critique, identify the exact shot, issue and smallest effective adjustment.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/animation-principles` — Makes motion feel natural: easing, timing, overshoot and stagger.
- `/color-motion` — Colour palettes, gradients and colour transitions for motion.
- `/motion-art-direction` — Sets the tone, look and motion language for a video.
- `/shot-composition` — Frames, grids, focal points and where elements enter and exit.

## Local toolchain
- Critique with evidence: `hyperframes snapshot` / `keyframes` / `grade-compare`, or extract frames with FFmpeg at the opening, emphasis and landing.
- Check caption contrast through colour changes on held frames (`sa captions frame ... --guides`).

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
