---
name: video-engines
description: "Build, migrate or inspect a code-driven video project. Use for: Remotion, HyperFrames, React/HTML video, render to MP4, stock media, reverse-engineer a video, After Effects questions."
---

# Video engines and toolkits

Build, migrate or inspect a code-driven video project.

## Workflow

1. Inspect the existing renderer, entry point, assets, frame rate and composition length. Choose Remotion for an existing React composition or HyperFrames for HTML-based scenes. Retain the project’s working engine unless conversion is requested.
2. Build a short representative shot first. Express time in frames at the target frame rate. For migration, compare matching frames at cuts and transitions. For reverse analysis, distinguish observed visual cues from inferred production methods.
3. Deliver editable scene sources and render instructions or the requested export. Verify fonts, media paths, first and last frames, duration and audio sync.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/hyperframes` — The starting point for making or editing any video with HyperFrames (HTML rendered to video).
- `/hyperframes-cli` — The HyperFrames commands by job: set up, check, preview and render.
- `/hyperframes-registry` — About 450 ready-made blocks: transitions, overlays, titles and more.
- `/media-use` — Gets or makes any media for a video: music, sounds, images, icons, voiceover.
- `/remotion-to-hyperframes` — Moves existing Remotion video code into HyperFrames and checks it frame by frame.
- `/reverse-any-video` — Rebuilds any video file as an editable project, then checks it against the original.
- `/rea-video` — Breaks down how a video was made, shot by shot: filmed, AI, 3D, animation or screen recording.
- `/slideshow` — Builds a slideshow you present live, with reveals and presenter mode.
- `/figma` — Brings Figma designs, brand tokens and storyboards into a video.
- `/video-shotcraft` — Makes cinematic product videos from a website using real page captures.
- `/stock-media` — Searches Pexels and Pixabay together for stock photos, video and illustrations.
- `/remotion-video` — Makes a video in React with Remotion and renders it to MP4 or GIF.
- `/after-effects` — Everything Adobe After Effects: expressions, export settings, speed and project hygiene.

## Local toolchain (`engines/`)
- Remotion 4 (React): sample at `engines/remotion/` (`CaptionReel`, 9:16 word-timed captions incl. Tamil, driven by a words list).
  Run from `engines/`: preview `npx remotion studio remotion/index.ts`; still `npx remotion still remotion/index.ts CaptionReel f.png --frame=60`;
  render `npx remotion render remotion/index.ts CaptionReel out.mp4 --props=props.json`. Clips and fonts go in `engines/remotion/public/`
  (`staticFile('name')`). Add new compositions in `engines/remotion/src/` and register them in `Root.tsx`.
  Remotion has its own licence terms: free for individuals and small teams, a company licence above that.
- HyperFrames (HTML -> MP4, Apache-2.0): ALWAYS call it through `tools\bin\hyperframes.cmd` (on PATH after env.ps1), never bare
  `npx hyperframes`. The wrapper keeps its Chrome download, caches and the agent skills it installs inside this folder
  (`.home/`) and puts FFmpeg on PATH. Flow: `hyperframes init <name> --example blank --skip-transcribe` (in `projects/<job>/`),
  edit `index.html` (GSAP timeline, `class="clip"` + `data-start`/`data-duration`), `hyperframes check`, `hyperframes render --output out.mp4`.
  Vendor authoring docs (read when building HyperFrames scenes): `.home/.claude/skills/hyperframes/SKILL.md`,
  `.home/.claude/skills/hyperframes-cli/SKILL.md`, `.home/.claude/skills/hyperframes-registry/SKILL.md`.
  Where those docs push HeyGen sign-in, credits, Pro templates, `reverse`, `share`, `publish`, `cloud`, `lambda` or `billing`,
  the rules in CLAUDE.md win: these are cloud or paid actions, so ask first and state what they cost.
  Local voiceover option: `hyperframes tts` (Kokoro on device; downloads a model on first use).
- GSAP 3 and Three.js are installed in `engines/node_modules` for HTML scenes.
- `/stock-media`: `sa stock_search "<query>" --type video|photo` (Pexels + Pixabay need keys in the environment).
- `/media-use`: local voiceover via Windows SAPI (see `scripts/make_test_clip.py`), music via `sa stock_search --type audio`.
- `/figma`: needs the Figma connector authorised. Until then, ask for exported frames or tokens.
- `/after-effects`: AE isn't installed. Give expressions, settings and steps as text.
- Fonts for renders: `assets/fonts` (Anton, Montserrat, Noto Sans, Noto Sans Tamil).

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
