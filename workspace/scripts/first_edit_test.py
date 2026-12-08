"""Validate the minimal pipeline end to end: ingest -> transcribe -> cut -> captions -> export -> QC.

Runs every stage through the same scripts the skills use and stops at the first failing
stage. Writes validation/<run>/report.md with what was detected, what changed, and the
sample export (or the first failing stage).

Usage:
  python scripts/first_edit_test.py                      # synthetic test clip
  python scripts/first_edit_test.py --media my_clip.mp4 --language ta --model large-v3
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import salib

PY = sys.executable
S = salib.ROOT / "scripts"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--media", default=None)
    ap.add_argument("--language", default="en")
    ap.add_argument("--model", default=None)
    ap.add_argument("--style", default="bold")
    ap.add_argument("--spec", default="reel")
    a = ap.parse_args()
    run_dir = salib.ROOT / "validation" / datetime.now().strftime("first_edit_%Y%m%d_%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    log: list[tuple[str, str, float, str]] = []

    def stage(name: str, cmd: list[str], note: str = "") -> bool:
        t0 = time.time()
        print(f"\n=== {name} ===", flush=True)
        p = subprocess.run([str(c) for c in cmd], cwd=str(run_dir))
        ok = p.returncode == 0
        log.append((name, "ok" if ok else f"FAILED (exit {p.returncode})", time.time() - t0, note))
        return ok

    media = Path(a.media).resolve() if a.media else run_dir / "test_clip.mp4"
    steps = []
    if not a.media:
        steps.append(("make test clip", [PY, S / "make_test_clip.py", "--out", media]))
    steps += [
        ("ingest / probe", [PY, S / "probe.py", media, "--json", run_dir / "probe.json"]),
        ("clean-speech analysis", [PY, S / "clean_audio.py", "analyze", media]),
        ("transcribe", [PY, S / "transcribe.py", media, "--language", a.language, "--out-dir", run_dir]
         + (["--model", a.model] if a.model else [])),
    ]
    stem = media.stem
    words = run_dir / f"{stem}.words.json"
    steps += [
        ("cut: plan", [PY, S / "cut.py", "plan", words, "--out", run_dir / "edl.json"]),
        ("cut: render", [PY, S / "cut.py", "render", media, run_dir / "edl.json", "--out", run_dir / "cut.mp4"]),
        ("cut: join preview", [PY, S / "cut.py", "joins", run_dir / "cut.mp4", run_dir / "edl.json", "--out", run_dir / "joins_preview.mp4"]),
        ("cut: remap words", [PY, S / "cut.py", "remap", words, run_dir / "edl.json", "--out", run_dir / "cut.words.json"]),
        ("captions: build", [PY, S / "captions.py", "build", run_dir / "cut.words.json", "--out", run_dir / "cut.ass", "--style", a.style]),
        ("captions: burn", [PY, S / "captions.py", "burn", run_dir / "cut.mp4", run_dir / "cut.ass", "--out", run_dir / "captioned.mp4"]),
        ("export: master loudness", [PY, S / "loudness.py", "normalize", run_dir / "captioned.mp4", "--out", run_dir / "final.mp4", "--target", "instagram"]),
        ("export: held frame", [PY, S / "captions.py", "frame", run_dir / "final.mp4", "--at", "1.5", "--out", run_dir / "frame_check.png", "--guides"]),
        ("export: QC panel", [PY, S / "export_check.py", run_dir / "final.mp4", "--spec", a.spec, "--sheet", run_dir / "qc_sheet.png"]),
    ]
    failed = None
    for name, cmd in steps:
        if not stage(name, cmd):
            failed = name
            break

    lines = [f"# First edit test - {datetime.now():%Y-%m-%d %H:%M}", "", f"Source: `{media}`", ""]
    lines += ["| Stage | Result | Seconds |", "|---|---|---|"]
    lines += [f"| {n} | {r} | {t:.1f} |" for n, r, t, _ in log]
    if (run_dir / "probe.json").exists():
        f = salib.load_json(run_dir / "probe.json")
        v = f["video"][0] if f["video"] else {}
        lines += ["", "## Detected", f"- {f['duration']:.2f}s, {v.get('width')}x{v.get('height')} @ {v.get('fps')} fps {v.get('codec')}; "
                  f"audio: {', '.join(x['codec'] + ' ' + str(x['sample_rate']) + ' Hz' for x in f['audio']) or 'none'}"]
    if (run_dir / "edl.json").exists():
        edl = salib.load_json(run_dir / "edl.json")
        kept = sum(s["out"] - s["in"] for s in edl["segments"])
        lines += ["", "## Changed", f"- Cut to {len(edl['segments'])} segments, {kept:.2f}s kept (silences/fillers removed); see `edl.json`, `cut.map.json`",
                  "- Captions bound to the edited timeline (`cut.words.json` -> `cut.ass`)", "- Master normalised to -14 LUFS / -1 dBTP"]
    lines += ["", "## Result", f"- FIRST FAILING STAGE: **{failed}**" if failed else "- Sample export: `final.mp4` (QC in `final.qc.json`, contact sheet `qc_sheet.png`, join preview `joins_preview.mp4`)"]
    (run_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nreport: {run_dir / 'report.md'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
