---
name: web-animation
description: "Implement scroll sequences, interface feedback or accessible web animation."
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
