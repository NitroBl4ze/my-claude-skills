# my-claude-skills

My Claude Code skills and slash commands: a creator-and-motion studio pack (video editing, captions, sound,
motion graphics, Instagram and YouTube writing, growth, freelance business), my own editing style
(`my-edit-style`), and REA reverse engineering (`reverse-engineer-anything`).

## Install for every session and folder

```powershell
git clone https://github.com/NitroBl4ze/my-claude-skills.git
cd my-claude-skills
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

This copies `skills/` to `~/.claude/skills/` and `commands/` to `~/.claude/commands/`. Restart Claude Code; the skills
then load in any folder. To update, `git pull` and run `install.ps1` again.

## What's here

| Path | What |
|---|---|
| `skills/` | 19 Claude Code skills, one folder each with a `SKILL.md` |
| `commands/` | 223 slash commands, each running one mode of a skill (index: `workspace/ALIASES.md`) |
| `install.ps1` | User-level installer |
| `workspace/` | The "Skilled Assistant" project the skills were built in: `CLAUDE.md`, toolchain scripts, presets, source pack, Remotion source |

## Skills

| Skill | Use it for |
|---|---|
| creator-channel-workflow | Adapt a creator's reel, long-form edit or story format to your channel |
| video-editor | Cut footage, find highlights, add captions, assemble a video |
| sound-and-music | Mix dialogue, music and effects; time animation to audio |
| video-engines | Build or inspect a code-driven video project (Remotion, HyperFrames) |
| motion-graphics | Animated captions, charts, diagrams, logos, maps |
| explainers-promos-and-ads | Product explainers, launch promos, demos, ad variants |
| motion-design | Timing, colour, composition and hierarchy of motion |
| web-animation | Scroll sequences, interface feedback, accessible web animation |
| instagram-writing | Reels, captions, carousels, Stories, replies, account plans |
| hooks-and-scripts | Hooks, scripts, shot lists, platform variants |
| growth-analytics-and-outreach | Social analytics, campaigns, outreach |
| youtube-packaging | YouTube title and thumbnail pairing |
| higgsfield-media | Brand assets, product imagery, characters, faceless video |
| freelance-motion-business | Scope, price, revise and deliver freelance work |
| build-research-and-memory | Build an app, research, capture project knowledge |
| unity-game-development | Unity development, debugging, optimisation |
| ai-video-editor-setup | Install and validate the editing toolchain, save a style preset |
| my-edit-style | My editing style (aditya.nsr / Studio.NSR), learned from 189 of my edits |
| reverse-engineer-anything | REA (github.com/morluto/rea, MIT): explain how a shipped app or binary works, with evidence |

## Writing skills vs. the local toolchain

The writing, planning and direction skills work anywhere. Skills that render or measure video (`video-editor`,
`sound-and-music`, `my-edit-style`, `ai-video-editor-setup`, ...) call scripts such as `sa captions` or
`sa style_edit`. Those need the full toolchain (Python env, FFmpeg, Whisper models, Node engines, about 18 GB),
which is deliberately not in this repo. To rebuild it, open `workspace/` in Claude Code and run
`/ai-video-editor-setup` (deps are pinned in `workspace/pyproject.toml`, `uv.lock` and `workspace/engines/package.json`).

`reverse-engineer-anything` also needs REA's MCP server or CLI; see the notes at the end of its `SKILL.md`.

## Not included

Python environment, models, FFmpeg/tool binaries, `node_modules`, the Remotion emoji image set
(`engines/remotion/public/`, third-party artwork), project media and analysis contact sheets, and any `.env` or keys.
Copy `workspace/.env.example` to `.env` locally for API keys; never commit it.
