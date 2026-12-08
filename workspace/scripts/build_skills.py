"""Build native Claude Code skills + slash commands from source-pack/*.md.

  source-pack/<Topic>.md  ->  .claude/skills/<name>/SKILL.md     (topic text kept verbatim,
                                                                   + trigger words, + local toolchain notes)
  every "- `/alias` — brief" line  ->  .claude/commands/<alias>.md (user-typed shortcut that runs
                                                                   that mode of its skill)

Re-run after editing any source-pack file or the LOCAL notes below:
  python scripts/build_skills.py
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source-pack"
SKILLS = ROOT / ".claude" / "skills"
COMMANDS = ROOT / ".claude" / "commands"

COMMON = """
## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\\scripts\\env.ps1` (then `sa <script> ...`), or call
  `.venv\\Scripts\\python.exe scripts\\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
"""

# Trigger words appended to each description so Claude picks the right skill automatically.
TRIGGERS = {
    "creator-channel-workflow": "Tamil/Tanglish talking-head reels, the Becoming Vignesh channel, Day-badge covers, story reels, style presets, Becoming Studio handoffs",
    "video-editor": "raw footage, talking-head cuts, remove silences/fillers/retakes, highlights and clips, captions/subtitles, B-roll, effects, background removal",
    "sound-and-music": "denoise, voice clean-up, music ducking, SFX, loudness/LUFS, beat sync, soundtrack, audiogram",
    "video-engines": "Remotion, HyperFrames, React/HTML video, render to MP4, stock media, reverse-engineer a video, After Effects questions",
    "motion-graphics": "kinetic type, animated captions, lower thirds, logo stings, charts from CSV, diagrams, maps, Manim, particles, shaders, Three.js",
    "explainers-promos-and-ads": "product demo video, explainer, launch teaser, promo with price reveal, ad variants for A/B tests, testimonial, slides to video",
    "motion-design": "easing, timing, overshoot, stagger, colour palette for motion, art direction, shot composition, motion critique",
    "web-animation": "GSAP scroll, SVG/Lottie, micro-interactions, page transitions, glassmorphism, 60fps fixes, reduced motion",
    "instagram-writing": "IG reel script, caption, carousel, Stories, profile/bio, weekly plan, comment/DM replies, de-AI a draft",
    "hooks-and-scripts": "hooks, reel scripts, viral analysis, content research, trends, carousels, series, shot lists, on-screen text, CTAs, hashtags, repurposing",
    "growth-analytics-and-outreach": "reel insights, content audit, analytics report, content calendar, pillars, competitors, personas, comments, collabs, campaigns, UTMs, LinkedIn/X",
    "youtube-packaging": "YouTube title + thumbnail, thumbnail A/B test, cover test",
    "higgsfield-media": "brand kit, product photoshoot, marketplace cards, character/face consistency, faceless video, image/video generation prompts",
    "freelance-motion-business": "client brief, quote/pricing, revision rounds, scope creep, delivery/export specs, brand motion guidelines",
    "build-research-and-memory": "build an app or website, research with sources, long-term memory, Obsidian vault notes",
    "unity-game-development": "Unity projects, packages, physics, UI Toolkit/uGUI, URP, sprites, multiplayer, IAP, ads, localisation, WebGL, XR",
    "ai-video-editor-setup": "install/repair the toolchain, doctor check, first test edit, save or update a channel preset",
}

LOCAL = {
    "ai-video-editor-setup": """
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
Rebuild: `tools\\bin\\uv.exe sync` (main env, from `pyproject.toml`), `npm install` in `engines/`.
Presets: `presets/channel-preset.template.json` -> copy to `presets/<channel>.json` after an approved edit.
""",
    "video-editor": """
## Local toolchain
1. Inspect: `sa probe raw.mp4 --json projects/<job>/probe.json` (flags VFR, rotation, missing audio)
2. Transcript: `sa transcribe raw.mp4 --language ta --out-dir projects/<job>` -> `.words.json`, `.txt` (line anchors),
   `.review.txt` (low-confidence words: fix names/Tamil spellings before captioning). English captions from Tamil speech:
   add `--task translate`, then check meaning line by line against the Tamil.
3. Mechanical pass: `sa cut plan <stem>.words.json --out edl.json --max-gap 0.45`. Then edit `edl.json` yourself for best take,
   retakes and intentional pauses (times are SOURCE seconds; keep a `note` per segment).
4. Render and listen: `sa cut render raw.mp4 edl.json --out cut.mp4`, then `sa cut joins cut.mp4 edl.json --out joins.mp4`.
5. Lock, then remap: `sa cut remap <stem>.words.json edl.json --out cut.words.json`. Everything after this uses the edited timebase.
6. Captions: `sa captions build cut.words.json --out cut.ass --style bold|karaoke|wordpop|box|minimal`;
   check a held frame `sa captions frame cut.mp4 --ass cut.ass --at <s> --out check.png --guides` (open the PNG); burn with `sa captions burn`.
7. B-roll: `sa stock_search "<query>" --type video --orientation portrait --download 2 --to projects/<job>/broll --trigger "<word>" --at <s>`
   (logs source, licence and trigger word in `broll_log.csv`). Overlay with FFmpeg `overlay=enable='between(t,a,b)'` or in Remotion/HyperFrames.
8. Sound and master: sound-and-music skill (`sa mix`, `sa loudness`). QC: `sa export_check final.mp4 --spec reel`.
- Highlights (`/clipify`, `/shorts`): score transcript passages for a self-contained hook -> payoff; PySceneDetect for visual cuts.
- Background removal (`/object-separation`): `rembg` runs locally (frames/images; models download to `models/u2net` on first use).
- Not available locally: AI talking-head generation (`/talking-head`) needs an external service; prepare the inputs and say so.
""",
    "creator-channel-workflow": """
## Local toolchain
- Full reel (`/becoming-reel-editor`, `/reel`) = the video-editor pipeline: probe -> clean_audio -> transcribe (`--language ta`,
  model large-v3) -> cut plan + manual EDL -> joins check -> remap -> B-roll/graphics -> mix -> captions -> loudness -> export_check.
- Caption language comes from the brief. For English captions on Tamil speech, translate from the transcript and keep the speaker's meaning;
  Tamil-script words render with Noto Sans Tamil automatically.
- 4K render: only when requested. Upscale with `scale=2160:3840:flags=lanczos` at export; QC with `--spec reel` (accepts 2160x3840).
- `/reel-panel` = `sa export_check final.mp4 --spec reel` plus a look at the contact sheet.
- `/becoming-audio-mixer` = `sa mix` with a cue sheet; trending songs must be licensed for the platform. Use Instagram's in-app audio when the user can't license the track.
- `/style-clone`: measure the reference (cuts/min via `export_check`, caption frames via `captions frame`, loudness), then write a preset in `presets/`.
- The source creator's Day badge, amber captions and 4K export are that creator's choices: apply them only when the user asks.
- Presets: save to `presets/<channel>.json` only after the user approves the edit (template in `presets/`).
""",
    "sound-and-music": """
## Local toolchain
- Diagnose: `sa clean_audio analyze raw.mp4` -> noise floor, SNR, background variability, quietest passage, loudest line, recommended method.
- Clean: `sa clean_audio process raw.mp4 --method afftdn|demucs|clearvoice --out clean.wav --mux clean.mp4`
  (afftdn = steady hiss/fan; demucs = music or voices behind speech, runs on the GPU; clearvoice = heavy steady noise).
- Compare at matched volume: `sa clean_audio compare raw.mp4 clean.wav --start <s> --dur 8 --out ab.wav`.
- Mix to a cue sheet (edited timeline): `sa mix cut.mp4 --cues cues.json --out mixed.mp4 --target instagram`
  (sidechain ducking under speech, SFX at exact times, limiter, two-pass loudness).
- Measure: `sa loudness measure master.mp4`; normalise: `sa loudness normalize in.mp4 --out out.mp4 --target instagram|youtube|podcast|broadcast`.
- `/earshot`: measure instead of guessing: loudness, `clean_audio analyze`, and `hyperframes audio <file>` (onsets, hits, silence).
- `/beat-sync-editing`: `hyperframes beats` (wrapper in tools\\bin) writes beat times; snap cuts to beats within one frame where the speech allows.
- `/soundtrack`: synthesise in Python (numpy + Pedalboard effects) to a WAV that fits the cut length.
- `/audiogram`: FFmpeg `showwaves`/`showfreqs` over a background, plus captions from the transcript.
- Sound assets: `sa stock_search "<sound>" --type audio` (Openverse, licence logged).
""",
    "video-engines": """
## Local toolchain (`engines/`)
- Remotion 4 (React): sample at `engines/remotion/` (`CaptionReel`, 9:16 word-timed captions incl. Tamil, driven by a words list).
  Run from `engines/`: preview `npx remotion studio remotion/index.ts`; still `npx remotion still remotion/index.ts CaptionReel f.png --frame=60`;
  render `npx remotion render remotion/index.ts CaptionReel out.mp4 --props=props.json`. Clips and fonts go in `engines/remotion/public/`
  (`staticFile('name')`). Add new compositions in `engines/remotion/src/` and register them in `Root.tsx`.
  Remotion has its own licence terms: free for individuals and small teams, a company licence above that.
- HyperFrames (HTML -> MP4, Apache-2.0): ALWAYS call it through `tools\\bin\\hyperframes.cmd` (on PATH after env.ps1), never bare
  `npx hyperframes`. The wrapper keeps its Chrome download, caches and the agent skills it installs inside this folder
  (`.home/`) and puts FFmpeg on PATH. Flow: `hyperframes init <name> --example blank --skip-transcribe` (in `projects/<job>/`),
  edit `index.html` (GSAP timeline, `class="clip"` + `data-start`/`data-duration`), `hyperframes check`, `hyperframes render --output out.mp4`.
  Vendor authoring docs (read when building HyperFrames scenes): `.home/.claude/skills/hyperframes/SKILL.md`,
  `.home/.claude/skills/hyperframes-cli/SKILL.md`, `.home/.claude/skills/hyperframes-registry/SKILL.md`.
  Where those docs push HeyGen sign-in, credits, Pro templates, `reverse`, `share`, `publish`, `cloud`, `lambda` or `billing`,
  the rules in CLAUDE.md win: these are cloud or paid actions, so ask first and state what they cost.
  Local voiceover option: `hyperframes tts` (Kokoro on device; downloads a model on first use).
- GSAP 3 and Three.js are installed in `engines/node_modules` for HTML scenes.
- `/stock-media`: `sa stock_search "<query>" --type video|photo` (Pexels + Pixabay need keys in the environment).
- `/media-use`: local voiceover via Windows SAPI (see `scripts/make_test_clip.py`), music via `sa stock_search --type audio`.
- `/figma`: needs the Figma connector authorised. Until then, ask for exported frames or tokens.
- `/after-effects`: AE isn't installed. Give expressions, settings and steps as text.
- Fonts for renders: `assets/fonts` (Anton, Montserrat, Noto Sans, Noto Sans Tamil).
""",
    "motion-graphics": """
## Local toolchain
- Remotion (`engines/remotion`) or HyperFrames (`hyperframes` wrapper in tools/bin) for compositions; GSAP and Three.js available in `engines/node_modules`.
- Manim: `.venv\\Scripts\\manim -qh scene.py SceneName` (no LaTeX installed: use `Text`/`MarkupText`, not `Tex`/`MathTex`, unless the user installs MiKTeX).
- Captions bound to word timings: `sa captions build` (ASS) or feed `cut.words.json` to the Remotion caption sample.
- Charts: read the CSV with Python, keep units and the zero baseline, and print the final values next to the source for checking.
- Held-frame check at phone size: render a PNG (`npx remotion still`, `hyperframes snapshot`, or `sa captions frame`) and open it.
""",
    "explainers-promos-and-ads": """
## Local toolchain
- Build in Remotion or HyperFrames (`engines/`). Render each aspect ratio as its own composition (9:16, 1:1, 4:5, 16:9).
- Music bed: `sa stock_search --type audio` (licence logged) or synthesise one. Mix and master with `sa mix` / `sa loudness`.
- QC every variant: `sa export_check <file> --spec reel|square|feed45|youtube`.
""",
    "motion-design": """
## Local toolchain
- Critique with evidence: `hyperframes snapshot` / `keyframes` / `grade-compare`, or extract frames with FFmpeg at the opening, emphasis and landing.
- Check caption contrast through colour changes on held frames (`sa captions frame ... --guides`).
""",
    "web-animation": """
## Local toolchain
- GSAP 3 and Three.js are in `engines/node_modules` for prototypes. For the user's own site, install into that project with its package manager.
- Test reduced motion with the `prefers-reduced-motion` emulation in Chrome DevTools. Only claim a frame rate after profiling it.
""",
    "instagram-writing": """
## Output
Save paste-ready copy to `projects/<job>/` as Markdown, organised by frame, slide or message.
""",
    "hooks-and-scripts": """
## Output
Save scripts to `projects/<job>/script.md` with columns: spoken line | est. time | visual | overlay | B-roll cue.
These feed straight into the video-editor and creator-channel-workflow pipelines.
""",
    "growth-analytics-and-outreach": """
## Local toolchain
- Analyse exported insights (CSV/XLSX) with pandas in `.venv`. Show the window, sample size and each rate's denominator.
- Outreach stays a draft. Send nothing unless the user explicitly asks.
""",
    "youtube-packaging": """
## Local toolchain
- Read thumbnails at small size: `ffmpeg -i thumb.png -vf scale=246:-1 small.png` and open it. Keep the bottom-right duration badge area clear.
""",
    "higgsfield-media": """
## Availability
No Higgsfield connector is configured here, so deliver copy-ready prompts with references and settings unless the user connects one.
Local help: `rembg` for cut-outs, FFmpeg for resizing to the marketplace's dimensions.
Confirm spending before any paid generation.
""",
    "freelance-motion-business": """
## Output
Save client documents to `projects/<client>/` as Markdown. Reconcile totals in a small table, using the agreed currency.
""",
    "build-research-and-memory": """
## Local toolchain
Node 24, Python 3.12 (`.venv`) and Git are available for builds. Report local build success separately from public deployment.
For memory, ask where the Obsidian vault lives before writing, and preserve existing backlinks.
""",
    "unity-game-development": """
## Availability
No Unity Editor or Unity Hub was detected on this machine. Give exact editor steps and scripts,
and say which checks (compile, Play Mode, device builds) could not be run here.
""",
}


def parse(md: str):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", md, re.S)
    fm, body = m.group(1), m.group(2)
    name = re.search(r"^name:\s*(.+)$", fm, re.M).group(1).strip().strip('"')
    desc = re.search(r"^description:\s*(.+)$", fm, re.M).group(1).strip().strip('"')
    return name, desc, body


def main():
    if SKILLS.exists():
        shutil.rmtree(SKILLS)
    if COMMANDS.exists():
        shutil.rmtree(COMMANDS)
    SKILLS.mkdir(parents=True)
    COMMANDS.mkdir(parents=True)
    skill_names, n_cmd = set(), 0
    aliases_index = []
    for src in sorted(SRC.glob("*.md")):
        if src.name == "Master_Prompt.md":
            continue
        name, desc, body = parse(src.read_text(encoding="utf-8"))
        skill_names.add(name)
        full_desc = f"{desc} Use for: {TRIGGERS.get(name, '')}." if name in TRIGGERS else desc
        d = SKILLS / name
        d.mkdir()
        text = f"---\nname: {name}\ndescription: \"{full_desc.replace(chr(34), chr(39))}\"\n---\n{body.rstrip()}\n{LOCAL.get(name, '')}{COMMON}"
        (d / "SKILL.md").write_text(text, encoding="utf-8")
        for alias, brief in re.findall(r"^- `/([a-z0-9-]+)` — (.+)$", body, re.M):
            aliases_index.append((alias, name, brief))
    for alias, skill, brief in aliases_index:
        if alias in skill_names:
            continue  # the skill itself is already invocable as /<name>
        brief_q = brief.replace('"', "'")
        (COMMANDS / f"{alias}.md").write_text(
            f"---\ndescription: \"{brief_q} ({skill})\"\nargument-hint: \"[brief, file or link]\"\n"
            f"disable-model-invocation: true\n---\n"
            f"Run the `/{alias}` mode of the **{skill}** skill.\n\n"
            f"Mode brief: {brief}\n\n"
            f"Load `.claude/skills/{skill}/SKILL.md` and follow its workflow for this mode, using the local toolchain it lists. "
            f"Follow the project rules in CLAUDE.md. If the request needs footage, keys or access that are missing, say exactly what is needed "
            f"and deliver the most usable intermediate artifact.\n\nUser request: $ARGUMENTS\n",
            encoding="utf-8",
        )
        n_cmd += 1
    # custom/ holds skills and commands written for this user (e.g. the learned editing style).
    # They are copied verbatim so a rebuild never loses them.
    custom = ROOT / "custom"
    n_custom = 0
    for d in sorted((custom / "skills").glob("*/")) if (custom / "skills").exists() else []:
        shutil.copytree(d, SKILLS / d.name, dirs_exist_ok=True)
        skill_names.add(d.name)
        n_custom += 1
    for f in sorted((custom / "commands").glob("*.md")) if (custom / "commands").exists() else []:
        shutil.copy2(f, COMMANDS / f.name)
        m = re.search(r'^description:\s*"?(.+?)"?$', f.read_text(encoding="utf-8"), re.M)
        aliases_index.append((f.stem, "custom", m.group(1) if m else ""))
        n_cmd += 1
    if n_custom:
        print(f"custom skills copied: {n_custom}")
    idx = ["# Alias index", "", "Every slash alias from the guide, the skill that runs it, and its brief. Generated by `scripts/build_skills.py`.", "",
           "| Alias | Skill | Brief |", "|---|---|---|"]
    idx += [f"| `/{a}` | {s} | {b} |" for a, s, b in aliases_index]
    (ROOT / "ALIASES.md").write_text("\n".join(idx) + "\n", encoding="utf-8")
    print(f"skills: {len(skill_names)}  commands: {n_cmd}  aliases indexed: {len(aliases_index)}")


if __name__ == "__main__":
    main()
