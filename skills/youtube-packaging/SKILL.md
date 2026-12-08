---
name: youtube-packaging
description: "Design a YouTube title and thumbnail pairing or cover test. Use for: YouTube title + thumbnail, thumbnail A/B test, cover test."
---

# YouTube packaging

Design a YouTube title and thumbnail pairing or cover test.

## Workflow

1. Identify the video’s specific payoff and a recognisable visual anchor. Check that the opening actually delivers the title’s promise. Use supplied face or product references when identity matters.
2. For a thumbnail test, hold the title fixed and vary the central idea across three compositions. Describe subject, crop, contrast and any short overlay. Read each at small size and check the duration-badge area.
3. Deliver the title, image briefs or requested thumbnails, and the question each variant tests. Label predicted outcomes as hypotheses.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/youtube-packaging` — Three thumbnail options under one title, built for YouTube's own A/B test.
- `/youtube-thumbnail` — Interviews you about the style you want, then generates the thumbnail.
- `/higgsfield-youtube-thumbnail` — High-click thumbnails and vertical covers that keep the real face.

## Local toolchain
- Read thumbnails at small size: `ffmpeg -i thumb.png -vf scale=246:-1 small.png` and open it. Keep the bottom-right duration badge area clear.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
