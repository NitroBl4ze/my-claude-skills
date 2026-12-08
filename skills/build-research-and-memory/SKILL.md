---
name: build-research-and-memory
description: "Build an app, research a question or capture durable project knowledge. Use for: build an app or website, research with sources, long-term memory, Obsidian vault notes."
---

# Build, research and memory

Build an app, research a question or capture durable project knowledge.

## Workflow

1. Select the requested track. For a build, define one user journey and its acceptance check. For research, identify the question and accessible primary evidence. For memory, locate the intended vault and relevant existing notes.
2. Build the smallest complete journey and test it through its normal entry point. For research, compare dated sources and identify contradictions. For memory, merge verified decisions into the appropriate note and preserve backlinks.
3. Return the working build and test result, a sourced answer, or the updated note path and summary. Distinguish local build success from public deployment.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/build` — Takes a non-technical person from an idea to a live website or app.
- `/agent-reach` — Researches across 13 platforms and reads any link.
- `/ai-brain` — Gives Claude a long-term memory in an Obsidian vault.

## Local toolchain
Node 24, Python 3.12 (`.venv`) and Git are available for builds. Report local build success separately from public deployment.
For memory, ask where the Obsidian vault lives before writing, and preserve existing backlinks.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
