---
name: hooks-and-scripts
description: "Research ideas and turn them into hooks, scripts, shot lists or platform variants. Use for: hooks, reel scripts, viral analysis, content research, trends, carousels, series, shot lists, on-screen text, CTAs, hashtags, repurposing."
---

# Hooks, scripts and ideas

Research ideas and turn them into hooks, scripts, shot lists or platform variants.

## Workflow

1. Define the viewer, promised payoff and available proof. If studying successful posts, record the source and separate observed patterns from explanations. Select one idea the supplied material can deliver.
2. Draft the opening in spoken language. Build timed beats that move from curiosity to evidence to payoff. For hook testing, hold the body and CTA constant. For a silent-viewing version, write concise overlays for the key beats.
3. Deliver the requested unit. For a shoot-ready script include spoken line, estimated time, visual and overlay. Read aloud to estimate runtime and cut repeated ideas.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/viral-hook-writer` — Writes scroll-stopping hooks for the first 1 to 3 seconds.
- `/ab-hook-tester` — Writes two different hooks for the same reel so you can test which wins.
- `/hook-mining` — Studies a list of real top hooks and writes new ones that keep what worked.
- `/reel-scripter` — Turns an idea into a 30 to 45 second reel script with on-screen text.
- `/reel-builder` — Turns a breakdown or rough idea into a ready-to-shoot reel.
- `/reel-analyzer` — Studies any viral reel frame by frame and explains why it worked.
- `/content-factory` — Runs the whole reel process in one command, from a proven format to a script.
- `/content-research` — Pulls any creator's posts and finds the patterns in them.
- `/going-viral` — The strategy for virality: pick the goal and the emotion that drives it.
- `/virality` — Finds what already works in a niche and rewrites it in your voice.
- `/trend-spotter` — Scans what is breaking in your niche and says which trends fit you.
- `/viral-carousel` — Finds carousels that went viral in your niche and builds yours from them.
- `/carousel-builder` — Turns one idea into a swipeable carousel, slide by slide.
- `/series-planner` — Designs a named, recurring reel series people follow for.
- `/story-sequencer` — Plans a multi-frame Story arc with polls and questions.
- `/b-roll-shot-list` — Turns a script into a shot list of everything to film.
- `/on-screen-text-writer` — Writes the short overlays that keep silent viewers watching.
- `/cta-writer` — Writes the end-of-reel ask: follow, DM a keyword, save or click.
- `/caption-and-hashtags` — Writes the caption, hashtags and first comment.
- `/hashtag-keyword-research` — Builds hashtag and keyword sets so reels show up in search.
- `/cover-thumbnail-brief` — Writes the cover text and visual brief for a reel.
- `/content-repurposer` — Turns one long-form piece into a batch of short-form ideas.
- `/cross-platform-reformatter` — Reshapes one reel into a TikTok and a YouTube Short.
- `/humanizer` — Rewrites AI-sounding text so it reads like you wrote it.

## Output
Save scripts to `projects/<job>/script.md` with columns: spoken line | est. time | visual | overlay | B-roll cue.
These feed straight into the video-editor and creator-channel-workflow pipelines.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
