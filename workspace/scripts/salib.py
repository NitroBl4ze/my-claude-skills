"""Shared helpers for the Skilled Assistant toolkit.

Every script in this folder imports this module first. It pins all caches and
binaries to the Skilled Assistant folder so nothing is scattered across the user
profile, and it exposes the FFmpeg/ffprobe paths plus a few small utilities.
"""
from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "tools" / "bin"
FONTS = ROOT / "assets" / "fonts"
MODELS = ROOT / "models"
PROJECTS = ROOT / "projects"


def _exe(name: str) -> str:
    local = BIN / f"{name}.exe"
    if local.exists():
        return str(local)
    found = shutil.which(name)
    if not found:
        sys.exit(f"[salib] {name} not found. Run scripts/doctor.py.")
    return found


def setup_env() -> None:
    """Keep model caches inside the folder and expose CUDA DLLs to CTranslate2."""
    os.environ.setdefault("HF_HOME", str(MODELS / "huggingface"))
    os.environ.setdefault("TORCH_HOME", str(MODELS / "torch"))
    os.environ.setdefault("U2NET_HOME", str(MODELS / "u2net"))
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    os.environ["PATH"] = str(BIN) + os.pathsep + os.environ.get("PATH", "")
    # faster-whisper (CTranslate2) needs cuBLAS 12 + cuDNN 9; the CUDA 12.8 build of
    # torch ships both, so reuse them instead of installing a second copy.
    try:
        import importlib.util

        spec = importlib.util.find_spec("torch")
        if spec and spec.origin:
            lib = Path(spec.origin).parent / "lib"
            if lib.is_dir() and hasattr(os, "add_dll_directory"):
                os.add_dll_directory(str(lib))
                os.environ["PATH"] = str(lib) + os.pathsep + os.environ["PATH"]
    except Exception:
        pass


setup_env()
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
FFMPEG = _exe("ffmpeg")
FFPROBE = _exe("ffprobe")


def run(cmd: list[str], quiet: bool = False, **kw) -> subprocess.CompletedProcess:
    if not quiet:
        print(">", " ".join(shlex.quote(str(c)) for c in cmd), flush=True)
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def capture(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(c) for c in cmd], check=True, capture_output=True, text=True,
        encoding="utf-8", errors="replace", **kw,
    )


def ffmpeg(args: list[str], quiet: bool = False, **kw):
    return run([FFMPEG, "-hide_banner", "-y", "-loglevel", "error", "-nostats", *args], quiet=quiet, **kw)


def probe(path: str | Path) -> dict:
    out = capture([FFPROBE, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    return json.loads(out.stdout)


def parse_rate(rate: str | None) -> float:
    if not rate or rate in ("0/0", "N/A"):
        return 0.0
    if "/" in rate:
        n, d = rate.split("/")
        return float(n) / float(d) if float(d) else 0.0
    return float(rate)


def summary(path: str | Path) -> dict:
    """Compact facts used by every checkpoint: streams, size, duration, fps."""
    info = probe(path)
    fmt = info.get("format", {})
    res: dict = {
        "file": str(path),
        "container": fmt.get("format_name"),
        "duration": float(fmt.get("duration", 0) or 0),
        "size_mb": round(int(fmt.get("size", 0) or 0) / 1_048_576, 2),
        "bit_rate_kbps": round(int(fmt.get("bit_rate", 0) or 0) / 1000),
        "video": [],
        "audio": [],
        "subtitle": [],
    }
    for s in info.get("streams", []):
        kind = s.get("codec_type")
        dur = float(s.get("duration", 0) or 0)
        if kind == "video":
            if s.get("disposition", {}).get("attached_pic"):
                continue
            rot = 0
            for sd in s.get("side_data_list", []) or []:
                if "rotation" in sd:
                    rot = int(sd["rotation"])
            rot = int(s.get("tags", {}).get("rotate", rot))
            w, h = s.get("width", 0), s.get("height", 0)
            if abs(rot) in (90, 270):
                w, h = h, w
            res["video"].append({
                "index": s["index"], "codec": s.get("codec_name"), "width": w, "height": h,
                "rotation": rot, "fps": round(parse_rate(s.get("avg_frame_rate")), 3),
                "r_fps": round(parse_rate(s.get("r_frame_rate")), 3),
                "pix_fmt": s.get("pix_fmt"), "duration": dur,
                "vfr_suspect": abs(parse_rate(s.get("avg_frame_rate")) - parse_rate(s.get("r_frame_rate"))) > 0.5,
            })
        elif kind == "audio":
            res["audio"].append({
                "index": s["index"], "codec": s.get("codec_name"),
                "sample_rate": int(s.get("sample_rate", 0) or 0), "channels": s.get("channels"),
                "layout": s.get("channel_layout"), "duration": dur,
                "language": s.get("tags", {}).get("language"),
            })
        elif kind == "subtitle":
            res["subtitle"].append({"index": s["index"], "codec": s.get("codec_name")})
    if res["video"]:
        v = res["video"][0]
        res["orientation"] = "vertical" if v["height"] > v["width"] else ("square" if v["height"] == v["width"] else "horizontal")
    return res


def ts(sec: float, sep: str = ",") -> str:
    """SRT-style timestamp (sep=',') or VTT/ASS-ish (sep='.')."""
    ms = int(round(max(0.0, sec) * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def load_json(p: str | Path):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def save_json(p: str | Path, data) -> Path:
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def has_tamil(text: str) -> bool:
    return any("஀" <= ch <= "௿" for ch in text)


def filter_path(p: str | Path) -> str:
    """Escape a Windows path for use as a value inside an FFmpeg filtergraph
    (e.g. drawtext fontfile=..., subtitles=...). Two escaping levels apply, so
    the drive colon needs a double backslash."""
    bs2 = "\\\\"  # two literal backslashes (verified against FFmpeg 9.1 for -vf and -filter_complex)
    s = str(Path(p).resolve()).replace("\\", "/")
    for ch in (":", "'", ",", "[", "]", ";"):
        s = s.replace(ch, bs2 + ch)
    return s


FONT_BOLD = FONTS / "Anton-Regular.ttf"
