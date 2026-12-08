"""Mix/export checkpoint: measure the master and normalise to a delivery target.

Targets (integrated LUFS / true-peak dBTP):
  instagram  -14 / -1.0    reels, stories (platform normalises around -14)
  youtube    -14 / -1.0
  tiktok     -14 / -1.0
  podcast    -16 / -1.0
  broadcast  -23 / -1.0    EBU R128

Usage:
  python scripts/loudness.py measure master.mp4
  python scripts/loudness.py normalize mix.mp4 --out master.mp4 --target instagram
  python scripts/loudness.py normalize mix.wav --out master.wav --lufs -16 --tp -1.5
"""
from __future__ import annotations

import argparse
import json
import re

import salib

TARGETS = {"instagram": (-14, -1.0), "youtube": (-14, -1.0), "tiktok": (-14, -1.0), "podcast": (-16, -1.0), "broadcast": (-23, -1.0)}


def measure(path: str, af_prefix: str = "") -> dict:
    af = (af_prefix + "," if af_prefix else "") + "loudnorm=I=-14:TP=-1:LRA=11:print_format=json"
    p = salib.capture([salib.FFMPEG, "-hide_banner", "-nostats", "-i", path, "-vn", "-af", af, "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr, re.S)
    if not m:
        raise SystemExit(f"could not measure loudness for {path}:\n{p.stderr[-800:]}")
    d = json.loads(m.group(0))
    return {
        "integrated_lufs": float(d["input_i"]), "true_peak_dbtp": float(d["input_tp"]),
        "lra_lu": float(d["input_lra"]), "threshold": float(d["input_thresh"]),
        "_raw": d,
    }


LOSSY = (".mp4", ".mov", ".m4a", ".aac", ".mp3", ".webm", ".mkv")


def normalize(src: str, out: str, lufs: float, tp: float, lra: float = 11):
    # AAC/MP3 encoding adds inter-sample peaks after normalisation; aim 0.5 dB lower so the
    # delivered file still meets the true-peak limit (verified by export_check).
    tp_aim = tp - 0.5 if out.lower().endswith(LOSSY) else tp
    m = measure(src)
    r = m["_raw"]
    af = (f"loudnorm=I={lufs}:TP={tp_aim}:LRA={lra}:measured_I={r['input_i']}:measured_TP={r['input_tp']}:"
          f"measured_LRA={r['input_lra']}:measured_thresh={r['input_thresh']}:offset={r['target_offset']}:linear=true,"
          "aresample=48000")
    info = salib.summary(src)
    args = ["-i", src, "-af", af]
    if info["video"] and not out.lower().endswith((".wav", ".flac", ".mp3", ".m4a")):
        args += ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest"]  # AAC padding must not outlast the picture
    salib.ffmpeg(args + [out])
    after = measure(out)
    print(f"[loudness] before {m['integrated_lufs']:.1f} LUFS / {m['true_peak_dbtp']:.1f} dBTP -> "
          f"after {after['integrated_lufs']:.1f} LUFS / {after['true_peak_dbtp']:.1f} dBTP  ({out})")
    return after


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("measure")
    m.add_argument("media", nargs="+")
    n = sub.add_parser("normalize")
    n.add_argument("media")
    n.add_argument("--out", required=True)
    n.add_argument("--target", default="instagram", choices=list(TARGETS))
    n.add_argument("--lufs", type=float, default=None)
    n.add_argument("--tp", type=float, default=None)
    a = ap.parse_args()
    if a.cmd == "measure":
        for f in a.media:
            r = measure(f)
            r.pop("_raw")
            print(f"{f}: {r['integrated_lufs']:.1f} LUFS integrated, {r['true_peak_dbtp']:.1f} dBTP true peak, LRA {r['lra_lu']:.1f} LU")
    else:
        lufs, tp = TARGETS[a.target]
        normalize(a.media, a.out, a.lufs if a.lufs is not None else lufs, a.tp if a.tp is not None else tp)


if __name__ == "__main__":
    main()
