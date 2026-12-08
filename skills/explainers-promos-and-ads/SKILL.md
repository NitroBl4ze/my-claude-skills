---
name: explainers-promos-and-ads
description: "Produce a product explainer, launch promo, demo or ad variant. Use for: product demo video, explainer, launch teaser, promo with price reveal, ad variants for A/B tests, testimonial, slides to video."
---

# Explainers, promos and ads

Produce a product explainer, launch promo, demo or ad variant.

## Workflow

1. Identify audience, problem, demonstrable product action and one next step. Choose the format by purpose and the duration by the brief. Tie every claim to supplied product evidence.
2. Storyboard each beat with duration, narration, visual proof and on-screen copy. For a demo, show the real interaction and its result. For an A/B request, change one variable per variant and label it.
3. Deliver the requested script, storyboard or rendered variants. Check offer text, CTA, runtime and crop for each placement.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/explainer-default` — A clean 45 to 90 second product demo, rendered from code with music.
- `/explainer-engaging` — A 10 to 30 second one-shot explainer built around one hero element.
- `/explainer-high-energy` — A 12 to 20 second fast motion-graphics promo with synthesised music.
- `/explainer-video` — Script, storyboard and build for a short explainer.
- `/product-demo-video` — App demos and feature announcement videos.
- `/promo-video` — Sale and discount videos with price reveals.
- `/ad-creative-video` — Video ads in many versions for A/B testing, in every aspect ratio.
- `/launch-video` — Launch teasers, hype films and reveal montages.
- `/testimonial-video` — Turns a customer quote or review into an animated video.
- `/presentation-video` — Turns a slide deck into a video.
- `/short-form-video` — Templates and structure for Reels, TikTok and Shorts.
- `/youtube-intro-outro` — Channel intros, bumpers and end screens.

## Local toolchain
- Build in Remotion or HyperFrames (`engines/`). Render each aspect ratio as its own composition (9:16, 1:1, 4:5, 16:9).
- Music bed: `sa stock_search --type audio` (licence logged) or synthesise one. Mix and master with `sa mix` / `sa loudness`.
- QC every variant: `sa export_check <file> --spec reel|square|feed45|youtube`.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
