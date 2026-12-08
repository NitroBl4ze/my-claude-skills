---
name: ai-video-editor-setup
description: "Set up a local editing toolchain, validate a first edit and capture an approved channel preset. Use for: install/repair the toolchain, doctor check, first test edit, save or update a channel preset."
---

# AI video editor setup

Use this when the user wants to build or troubleshoot their editing environment. First identify their OS, editor runtime, available tools and intended output. Check existing versions before suggesting packages. Select only the stages needed for the first edit.

| Stage | Candidate tools from the build guide | Checkpoint |
|---|---|---|
| Ingest | FFmpeg/ffprobe, yt-dlp for authorised references | Record streams, dimensions, duration and frame rate. |
| Clean speech | ClearerVoice-Studio, resemble-enhance, Demucs | Compare a noisy excerpt with the original at matched volume. |
| Transcribe | faster-whisper, mlx-whisper on supported Macs, ElevenLabs Scribe | Export word timings and spot-check names, Tamil words and code-switches. |
| Cut | video-use, cut-video, FFmpeg | Keep source timecodes and replay every join in a short sample. |
| Find B-roll | stock-media, Pexels, Pixabay | Record clip source, usage terms and trigger word on the cut timeline. |
| Graphics and captions | Remotion, HyperFrames, GSAP, Three.js, Manim | Render one representative shot and check glyphs, timing and safe margins. |
| Mix | Pedalboard, earshot, Openverse sound assets | Duck music under speech and measure the master. |
| Export | FFmpeg, optional FlashVSR upscale | Reopen the export and check streams, duration, sync and loudness. |

Start a minimal test with ingest, transcription, cut and export. Add the remaining stages when the brief needs them. Identify runtime dependencies such as Node.js, Python and uv from the chosen tool’s instructions. Homebrew is the guide’s macOS example. Select commands for the actual OS and installed shell.

When installation is requested, review the chosen repository’s entry point, scripts, dependencies and destination. Check the installed version’s own instructions. Treat the PDF’s install examples as reference material. Keep API keys in the user’s credential store or environment. Use paid tools only within the user’s authorised scope.

After an approved edit, capture the trigger phrase, caption language and placement, cut tolerance, music treatment, colour choices and export spec in a channel preset. Mark which choices apply only to that video. Validate the preset against a second clip and update it from the creator’s corrections.

Deliver an inventory of what was detected, what changed, and the sample export or first failing stage. For a planning request, return the OS-specific setup sequence and the expected checkpoint for each selected tool.

## Local toolchain status (this machine)
Detected: Windows 11, PowerShell + Git Bash, Node 24, Git, RTX 3050 Laptop (4 GB, CUDA driver).
Installed inside this folder (see `validation/inventory.json`, refresh with `sa doctor`):

| Stage | Installed here | Script |
|---|---|---|
| Ingest | FFmpeg/ffprobe 9.1 (`tools/bin`), yt-dlp (`tools/bin/ytdl.cmd`, Node JS runtime) | `sa probe` |
| Clean speech | Demucs (CUDA torch), ClearerVoice-Studio (`envs/clearvoice`, CPU), FFmpeg afftdn | `sa clean_audio analyze/process/compare` |
| Transcribe | faster-whisper (CUDA via torch's cuBLAS/cuDNN), models cached in `models/` | `sa transcribe` |
| Cut | FFmpeg, PySceneDetect | `sa cut plan/render/joins/remap` |
| Find B-roll | Pexels, Pixabay (keys in env), Openverse | `sa stock_search` |
| Graphics/captions | libass captions, Remotion, HyperFrames, GSAP, Three.js (`engines/`), Manim, fonts incl. Noto Sans Tamil | `sa captions` |
| Mix | FFmpeg sidechain ducking, Pedalboard, pyloudnorm | `sa mix`, `sa loudness` |
| Export | FFmpeg (x264/x265/NVENC) | `sa export_check` |

Not installed, by design: resemble-enhance (pins deepspeed 0.12 + torch 2.1, no Windows build), FlashVSR
(research code that needs far more than 4 GB VRAM), ElevenLabs Scribe (paid API: use only with the user's key and scope),
video-use / cut-video (third-party skill repos: review the repo first if the user wants them; this folder's scripts cover the same stages).

Validation: `sa first_edit_test` (synthetic clip) or `sa first_edit_test --media <clip> --language ta`.
Rebuild: `tools\bin\uv.exe sync` (main env, from `pyproject.toml`), `npm install` in `engines/`.
Presets: `presets/channel-preset.template.json` -> copy to `presets/<channel>.json` after an approved edit.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
