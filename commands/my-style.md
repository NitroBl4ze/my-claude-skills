---
description: "Make an edit in my style (aditya.nsr): pick the look, cut to the music, grade, titles, neon end card (my-edit-style)"
argument-hint: "[look: trip|aura|event|tribute|moody|trend] [clips folder] [song] [title / end card / cards]"
disable-model-invocation: true
---
Load `.claude/skills/my-edit-style/SKILL.md` and make a new edit in the user's learned style with `scripts/style_edit.py`.
Choose the look from the request (default `trip`), keep the user's originals untouched, run export_check and style_check,
look at the title, effect and end-card frames, then report what was made and verified.

User request: $ARGUMENTS
