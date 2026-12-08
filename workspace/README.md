# Skilled Assistant

Your Claude skills pack, turned into a working Claude Code project with a local video toolchain.

## Start here

1. Open this folder in VS Code (or run `claude` in it). Claude reads `CLAUDE.md` and the 17 skills in `.claude/skills/` automatically.
2. Ask in plain English, Tamil or Tanglish, or type any of the 219 slash aliases from the guide, for example
   `/clipify interview.mp4`, `/reel-panel final.mp4`, `/ig-caption ...`. All aliases are listed in `ALIASES.md`.
3. Put footage in `projects/<job-name>/`. Outputs are written next to it. Your originals are never overwritten.

To use the tools yourself in PowerShell:

```powershell
. .\scripts\env.ps1        # activates everything in this folder (nothing global)
sa doctor                  # what's installed, GPU status, missing keys
sa first_edit_test         # end-to-end test on a synthetic clip
sa first_edit_test --media projects\demo\raw.mp4 --language ta
```

## What's in the folder

| Path | What |
|---|---|
| `CLAUDE.md` | Master prompt plus the map of the local toolchain (loaded every session) |
| `.claude/skills/` | 17 skills built from `source-pack/` |
| `.claude/commands/` | 219 slash aliases, each running one mode of a skill |
| `source-pack/` | Your original Markdown files, unchanged |
| `scripts/` | The toolkit: probe, clean_audio, transcribe, cut, captions, stock_search, mix, loudness, export_check, doctor |
| `tools/bin/` | FFmpeg 9.1 / ffprobe, uv, the `ytdl.cmd` and `hyperframes.cmd` wrappers |
| `python/`, `.venv/` | Private Python 3.12: faster-whisper, PyTorch (CUDA 12.8), Demucs, Pedalboard, pyloudnorm, PySceneDetect, ManiM, rembg, pandas, yt-dlp |
| `envs/clearvoice/` | ClearerVoice-Studio (separate env: it needs numpy < 2) |
| `engines/` | Remotion 4, HyperFrames, GSAP, Three.js, plus the `remotion/` CaptionReel sample |
| `models/` | Whisper large-v3 and large-v3-turbo, HTDemucs, MossFormer2 (more download on first use) |
| `assets/fonts/` | Anton, Montserrat, Noto Sans, Noto Sans Tamil (SIL Open Font License) |
| `presets/` | Channel preset template. A preset is saved only after you approve an edit |
| `validation/` | `inventory.json` and test runs, including the passing first-edit report |

## Keys (optional)

B-roll search needs free Pexels and Pixabay API keys. Set them as Windows user environment variables
(`PEXELS_API_KEY`, `PIXABAY_API_KEY`), or copy `.env.example` to `.env`. Openverse sound and photo search works without a key.

## Rebuild or repair

- Python: `tools\bin\uv.exe sync` (after `. .\scripts\env.ps1`). Node engines: `cd engines; npm install`.
- Skills, after editing anything in `source-pack/`: `.venv\Scripts\python.exe scripts\build_skills.py`.

## Not installed, and why

- resemble-enhance: pins deepspeed 0.12.4 and torch 2.1.1, which won't install on Windows. ClearerVoice and Demucs cover clean-up.
- FlashVSR: research upscaler that needs far more than the 4 GB of VRAM on this laptop. Use FFmpeg lanczos scaling for 4K.
- ElevenLabs Scribe: paid API. It works with your key if you choose to use it; local Whisper is the default.
- video-use / cut-video: third-party skill repos. This folder's scripts cover the same stages.
- Unity: no Unity Editor on this PC. The Unity skill gives exact editor steps instead.
