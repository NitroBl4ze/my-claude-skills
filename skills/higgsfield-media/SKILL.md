---
name: higgsfield-media
description: "Prepare or generate brand assets, product imagery, characters and faceless videos. Use for: brand kit, product photoshoot, marketplace cards, character/face consistency, faceless video, image/video generation prompts."
---

# Higgsfield AI images and video

Prepare or generate brand assets, product imagery, characters and faceless videos.

## Workflow

1. Identify requested output, dimensions, reference assets and continuity constraints. Match the selected mode to the available provider capability. For marketplace cards, use the supplied listing requirements.
2. Specify subject, framing, lighting, palette and details that must survive generation. For video, plan shot durations and continuity between adjacent shots. Use authorised likeness references. Confirm spending scope before a paid generation when it is unspecified.
3. Return the resulting assets when generation is available. Otherwise deliver copy-ready prompts with references and settings. Check logos, product geometry, spelling and character continuity.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/higgsfield-brandkit` — Creates a full visual brand system: palette, fonts, logo, templates.
- `/higgsfield-faceless-video` — Makes a finished faceless explainer, documentary or story video.
- `/higgsfield-product-photoshoot` — Brand-quality product photos from a prompt.
- `/higgsfield-marketplace-cards` — Marketplace product image cards that meet the listing rules.
- `/higgsfield-soul-id` — Trains a character on a person's face so generated images stay true to them.
- `/higgsfield-video-explainer` — Older entry point for the explainer video skill.
- `/higgsfield-websites` — Builds, edits and deploys websites, apps and games.

## Availability
No Higgsfield connector is configured here, so deliver copy-ready prompts with references and settings unless the user connects one.
Local help: `rembg` for cut-outs, FFmpeg for resizing to the marketplace's dimensions.
Confirm spending before any paid generation.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
