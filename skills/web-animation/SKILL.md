---
name: web-animation
description: "Implement scroll sequences, interface feedback or accessible web animation. Use for: GSAP scroll, SVG/Lottie, micro-interactions, page transitions, glassmorphism, 60fps fixes, reduced motion."
---

# Web animation

Implement scroll sequences, interface feedback or accessible web animation.

## Workflow

1. Identify trigger, start state, end state and behaviour on interruption. Inspect existing framework and animation libraries. For scroll work, test section height and entry points on mobile.
2. Prefer transform and opacity for frequent changes. Keep navigation, keyboard focus and content available when animation is interrupted. Implement a reduced-motion path that preserves meaning. Clean up listeners and timelines on route change.
3. Return the implementation or a component-level recipe. Check keyboard use, rapid toggles, narrow viewport and reduced motion. Claim a measured frame rate only after profiling.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/gsap-web` — Scroll animations, pinned sections and timelines with GSAP.
- `/svg-animation` — Lines that draw themselves, shape morphs and animated icons.
- `/lottie-animation` — Plays After Effects animations on the web or in an app.
- `/micro-interaction` — Hover and press effects, toggles, like buttons and toasts.
- `/page-transition-animation` — Smooth transitions between pages and routes.
- `/glassmorphism` — Frosted-glass and liquid-glass interface effects.
- `/ascii-animation` — ASCII art animations and terminal intros.
- `/60fps-animation` — Fixes choppy CSS animation so it runs at 60 frames a second.
- `/accessible-animation` — Makes animation safe for people who need reduced motion.

## Local toolchain
- GSAP 3 and Three.js are in `engines/node_modules` for prototypes. For the user's own site, install into that project with its package manager.
- Test reduced motion with the `prefers-reduced-motion` emulation in Chrome DevTools. Only claim a frame rate after profiling it.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
