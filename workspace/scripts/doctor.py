"""Inventory: what is installed, which GPU paths work, what is missing.

Usage:
  python scripts/doctor.py            # print table, write validation/inventory.json
  python scripts/doctor.py --quick    # skip GPU/model checks
"""
from __future__ import annotations

import argparse
import importlib.metadata as md
import json
import os
import platform
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import salib

ROOT = salib.ROOT


def ver(cmd: list[str]) -> str | None:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace")
        return (p.stdout or p.stderr).strip().splitlines()[0]
    except Exception:
        return None


def pkg(name: str) -> str | None:
    try:
        return md.version(name)
    except md.PackageNotFoundError:
        return None


def node_pkg(name: str) -> str | None:
    p = ROOT / "engines" / "node_modules" / name / "package.json"
    return json.loads(p.read_text(encoding="utf-8"))["version"] if p.exists() else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    inv: dict = {"checked": datetime.now().isoformat(timespec="seconds"), "os": platform.platform(), "root": str(ROOT)}
    rows = []

    def add(stage, tool, value, note=""):
        rows.append((stage, tool, value or "MISSING", note))

    add("ingest", "ffmpeg", ver([salib.FFMPEG, "-version"]))
    add("ingest", "ffprobe", ver([salib.FFPROBE, "-version"]))
    add("ingest", "yt-dlp", pkg("yt-dlp"), "use tools/bin/ytdl.cmd (Node JS runtime) for authorised refs only")
    enc = subprocess.run([salib.FFMPEG, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    add("export", "NVENC (h264_nvenc)", "available" if "h264_nvenc" in enc else None, "GPU encode via --nvenc")
    add("runtime", "python (venv)", platform.python_version())
    add("runtime", "uv", ver([str(salib.BIN / "uv.exe"), "--version"]))
    add("runtime", "node", ver(["node", "--version"]))
    add("transcribe", "faster-whisper", pkg("faster-whisper"))
    add("transcribe", "ctranslate2", pkg("ctranslate2"))
    add("clean speech", "torch", pkg("torch"))
    add("clean speech", "demucs", pkg("demucs"))
    cv = ROOT / "envs" / "clearvoice" / "Scripts" / "python.exe"
    add("clean speech", "clearvoice (envs/clearvoice)", ver([str(cv), "-c", "import importlib.metadata as m;print(m.version('clearvoice'))"]) if cv.exists() else None)
    add("clean speech", "resemble-enhance", "NOT INSTALLED", "pins deepspeed 0.12/torch 2.1: no Windows build; use clearvoice/demucs")
    add("mix", "pedalboard", pkg("pedalboard"))
    add("mix", "pyloudnorm", pkg("pyloudnorm"))
    add("cut", "scenedetect", pkg("scenedetect"))
    add("captions", "pysubs2", pkg("pysubs2"))
    add("graphics", "manim", pkg("manim"))
    add("graphics", "remotion", node_pkg("remotion"))
    add("graphics", "hyperframes", node_pkg("hyperframes"))
    add("graphics", "gsap", node_pkg("gsap"))
    add("graphics", "three", node_pkg("three"))
    add("graphics", "rembg (object separation)", pkg("rembg"))
    fonts = sorted(p.name for p in salib.FONTS.glob("*.tt[fc]"))
    add("captions", "fonts", ", ".join(fonts) if fonts else None)
    if not a.quick:
        try:
            import torch

            cuda = torch.cuda.is_available()
            add("gpu", "torch CUDA", f"{torch.cuda.get_device_name(0)} ({torch.version.cuda})" if cuda else "cpu only")
        except Exception as e:
            add("gpu", "torch CUDA", None, str(e)[:80])
        try:
            import ctranslate2

            n = ctranslate2.get_cuda_device_count()
            types = sorted(ctranslate2.get_supported_compute_types("cuda")) if n else []
            add("gpu", "ctranslate2 CUDA", f"{n} device(s) {','.join(types)}" if n else "cpu only")
        except Exception as e:
            add("gpu", "ctranslate2 CUDA", None, str(e)[:80])
    for k in ("PEXELS_API_KEY", "PIXABAY_API_KEY", "ELEVENLABS_API_KEY"):
        add("keys", k, "set" if os.environ.get(k) else "not set", "B-roll search" if "ELEVEN" not in k else "optional paid Scribe")
    whisper = sorted(p.name for p in (salib.MODELS / "whisper").glob("models--*")) if (salib.MODELS / "whisper").exists() else []
    add("models", "whisper models cached", ", ".join(w.replace("models--Systran--faster-whisper-", "").replace("models--", "") for w in whisper) or "none yet (downloaded on first use)")
    total, used, free = shutil.disk_usage(ROOT)
    add("disk", "free on drive", f"{free / 2**30:.1f} GB")

    w = max(len(r[1]) for r in rows)
    for stage, tool, value, note in rows:
        print(f"{stage:13s} {tool:{w}s}  {value}" + (f"   ({note})" if note else ""))
    inv["tools"] = [dict(stage=s, tool=t, value=v, note=n) for s, t, v, n in rows]
    salib.save_json(ROOT / "validation" / "inventory.json", inv)
    print(f"\nwrote {ROOT / 'validation' / 'inventory.json'}")


if __name__ == "__main__":
    main()
