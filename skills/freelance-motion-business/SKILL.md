---
name: freelance-motion-business
description: "Scope, price, revise or deliver a freelance motion project. Use for: client brief, quote/pricing, revision rounds, scope creep, delivery/export specs, brand motion guidelines."
---

# Freelance motion business

Scope, price, revise or deliver a freelance motion project.

## Workflow

1. Extract deliverables, runtime, aspect ratios, deadline, included rounds and client dependencies. Mark open decisions and assumptions. For pricing, use the agreed currency and rate or provide an editable estimate.
2. Break the work into design, animation, sound, revisions and exports as applicable. Tie each review round to a decision. Separate requested changes that affect the agreed scope and show their schedule or fee impact.
3. Deliver the selected client-ready brief, quote, revision response, export matrix or motion guidelines. Reconcile totals and match every promised file to its acceptance criterion.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/creative-brief` — Turns a vague client request into a clear brief.
- `/motion-pricing` — Quotes and estimates for a motion project.
- `/client-revisions` — Limits revision rounds and stops scope creep.
- `/video-delivery-specs` — Export settings and sizes for every platform.
- `/brand-motion-guidelines` — Writes a brand's motion rules: easing, timing and principles.

## Output
Save client documents to `projects/<client>/` as Markdown. Reconcile totals in a small table, using the agreed currency.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
