---
name: motion-graphics
description: "Animate captions, charts, diagrams, logos, maps or other motion elements. Use for: kinetic type, animated captions, lower thirds, logo stings, charts from CSV, diagrams, maps, Manim, particles, shaders, Three.js."
---

# Motion graphics styles

Animate captions, charts, diagrams, logos, maps or other motion elements.

## Workflow

1. Identify what the viewer should understand at the end of the shot. Select the matching mode below. Plan entry, readable hold and exit in frames. Set type size and subject-safe placement at the delivery aspect ratio.
2. For captions, bind highlights to word timings. For charts, preserve units, baseline and scale. For diagrams, reveal dependencies in order. For logos, use supplied artwork and keep the final mark readable.
3. Deliver an editable composition or a timing sheet with frame range, object, change and easing. Preview at playback speed and inspect a held frame at phone size.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/kinetic-typography` — Animated headlines and moving type.
- `/caption-animation` — Animated word-by-word and karaoke captions.
- `/lower-thirds` — Name straps, corner bugs and other broadcast overlays.
- `/logo-animation` — Logo intros, stingers and brand reveals.
- `/motion-background` — Animated gradient, aurora and particle backgrounds.
- `/animated-infographic` — Infographics that build themselves on screen.
- `/chart-animation` — Bar chart races and animated data charts from a CSV.
- `/diagram-animation` — Flowcharts and diagrams that reveal step by step.
- `/isometric-animation` — 2.5D isometric scenes and exploded diagrams.
- `/whiteboard-animation` — Hand-drawn, draw-on explainer animation.
- `/map-animation` — Map zooms, routes and highlighted regions.
- `/manim` — Maths animations: equations, graphs and 3Blue1Brown-style scenes.
- `/text-message-animation` — Fake chat and text-message story videos.
- `/countdown-video` — Countdown timers and "starting soon" screens.
- `/generative-illustration` — Animated illustrations and generative motion pieces.
- `/javascript-animation` — Animations drawn frame by frame in JavaScript with no image assets.
- `/particle-system` — Confetti, snow, smoke, sparks and connected-dot networks.
- `/shader-glsl` — Shader backgrounds and image transitions written in GLSL.
- `/threejs-animation` — 3D scenes and WebGL backgrounds with Three.js.
- `/wrapped-video` — "Year in review" videos in the Spotify Wrapped style.
- `/photo-slideshow` — Turns photos into a slideshow video with music.

## Local toolchain
- Remotion (`engines/remotion`) or HyperFrames (`hyperframes` wrapper in tools/bin) for compositions; GSAP and Three.js available in `engines/node_modules`.
- Manim: `.venv\Scripts\manim -qh scene.py SceneName` (no LaTeX installed: use `Text`/`MarkupText`, not `Tex`/`MathTex`, unless the user installs MiKTeX).
- Captions bound to word timings: `sa captions build` (ASS) or feed `cut.words.json` to the Remotion caption sample.
- Charts: read the CSV with Python, keep units and the zero baseline, and print the final values next to the source for checking.
- Held-frame check at phone size: render a PNG (`npx remotion still`, `hyperframes snapshot`, or `sa captions frame`) and open it.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
