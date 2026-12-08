---
description: "Check whether an edit matches my learned style and say what to change (my-edit-style)"
argument-hint: "[video] [look or genre]"
disable-model-invocation: true
---
Load `.claude/skills/my-edit-style/SKILL.md`. Run `scripts/style_check.py <video> --look <look>` (or `--genre`), open a few frames,
and report the metrics that fall outside the reference range with concrete fixes (pacing, grade, text, transitions, ending).

User request: $ARGUMENTS
