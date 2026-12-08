---
name: ai-video-editor-setup
description: "Set up a local editing toolchain, validate a first edit and capture an approved channel preset."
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
