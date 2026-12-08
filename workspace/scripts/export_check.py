"""Export checkpoint / reel QC panel: reopen the export and pass or fail each spec item.

Checks: resolution, aspect, frame rate (CFR), codec, pixel format, audio codec/rate,
A/V duration match (sync proxy), expected duration, integrated loudness, true peak,
max length, pacing (cuts per minute). Writes a contact sheet with platform UI zones
shaded so caption safety can be inspected visually (open the PNG and look).

Usage:
  python scripts/export_check.py final.mp4 --spec reel
  python scripts/export_check.py final.mp4 --spec youtube --expect-duration 612.4 --sheet qc.png
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import salib
from loudness import measure

SPECS = {
    "reel":    dict(res=[(1080, 1920), (2160, 3840)], fps=[24, 25, 30, 50, 60], lufs=-14, tol=1.5, tp=-1.0, max_len=180, aspect="9:16"),
    "short":   dict(res=[(1080, 1920), (2160, 3840)], fps=[24, 25, 30, 50, 60], lufs=-14, tol=1.5, tp=-1.0, max_len=180, aspect="9:16"),
    "tiktok":  dict(res=[(1080, 1920)], fps=[24, 25, 30, 60], lufs=-14, tol=1.5, tp=-1.0, max_len=600, aspect="9:16"),
    "youtube": dict(res=[(1920, 1080), (2560, 1440), (3840, 2160)], fps=[24, 25, 30, 50, 60], lufs=-14, tol=1.5, tp=-1.0, max_len=None, aspect="16:9"),
    "square":  dict(res=[(1080, 1080)], fps=[24, 25, 30, 60], lufs=-14, tol=1.5, tp=-1.0, max_len=None, aspect="1:1"),
    "feed45":  dict(res=[(1080, 1350)], fps=[24, 25, 30, 60], lufs=-14, tol=1.5, tp=-1.0, max_len=None, aspect="4:5"),
}


def cuts_per_minute(path: str, dur: float, thresh: float = 0.30) -> float:
    p = salib.capture([salib.FFMPEG, "-hide_banner", "-nostats", "-i", path, "-an",
                       "-vf", f"select='gt(scene,{thresh})',showinfo", "-f", "null", "-"])
    n = len(re.findall(r"pts_time:", p.stderr))
    return round(n / (dur / 60), 1) if dur else 0.0


def sheet(path: str, out: str, dur: float, vertical: bool, n: int = 10):
    step = dur / (n + 1)
    guides = ("drawbox=x=0:y=0:w=iw:h=ih*0.14:color=red@0.22:t=fill,"
              "drawbox=x=0:y=ih*0.80:w=iw:h=ih*0.20:color=red@0.22:t=fill,"
              "drawbox=x=iw*0.88:y=0:w=iw*0.12:h=ih:color=red@0.22:t=fill") if vertical else \
             "drawbox=x=iw*0.05:y=ih*0.05:w=iw*0.9:h=ih*0.9:color=red@0.6:t=4"
    cols = 5
    vf = (f"fps=1/{step:.4f},{guides},scale={'216:384' if vertical else '384:216'},"
          f"tile={cols}x{(n + cols - 1) // cols}:padding=6:color=white")
    salib.ffmpeg(["-ss", f"{step / 2:.3f}", "-i", path, "-frames:v", "1", "-vf", vf, out], quiet=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media")
    ap.add_argument("--spec", default="reel", choices=list(SPECS))
    ap.add_argument("--expect-duration", type=float, default=None)
    ap.add_argument("--sheet", default=None, help="contact sheet PNG path (default: <media>.qc.png)")
    ap.add_argument("--no-pacing", action="store_true")
    a = ap.parse_args()
    sp = SPECS[a.spec]
    s = salib.summary(a.media)
    rows = []

    def add(name, status, detail):
        rows.append((name, status, detail))

    if not s["video"]:
        add("video stream", "FAIL", "no video stream")
    else:
        v = s["video"][0]
        add("resolution", "PASS" if (v["width"], v["height"]) in sp["res"] else "FAIL",
            f"{v['width']}x{v['height']} (want {' or '.join(f'{w}x{h}' for w, h in sp['res'])})")
        add("frame rate", "PASS" if any(abs(v["fps"] - f) < 0.05 for f in sp["fps"]) and not v["vfr_suspect"] else "WARN",
            f"{v['fps']} fps{' (VFR suspected)' if v['vfr_suspect'] else ''}")
        add("video codec", "PASS" if v["codec"] in ("h264", "hevc") else "WARN", v["codec"])
        add("pixel format", "PASS" if v["pix_fmt"] == "yuv420p" else "WARN", v["pix_fmt"])
    if not s["audio"]:
        add("audio stream", "FAIL", "no audio stream")
    else:
        au = s["audio"][0]
        add("audio codec", "PASS" if au["codec"] == "aac" and au["sample_rate"] in (44100, 48000) else "WARN",
            f"{au['codec']} {au['sample_rate']} Hz {au['channels']} ch")
        if s["video"]:
            d = abs((s["video"][0]["duration"] or s["duration"]) - (au["duration"] or s["duration"]))
            add("A/V length match", "PASS" if d < 0.10 else ("WARN" if d < 0.5 else "FAIL"), f"video vs audio differ by {d:.3f}s")
        m = measure(a.media)
        lu, tp = m["integrated_lufs"], m["true_peak_dbtp"]
        add("integrated loudness", "PASS" if abs(lu - sp["lufs"]) <= sp["tol"] else "FAIL", f"{lu:.1f} LUFS (target {sp['lufs']} ±{sp['tol']})")
        add("true peak", "PASS" if tp <= sp["tp"] + 0.05 else "FAIL", f"{tp:.1f} dBTP (max {sp['tp']})")
        add("loudness range", "PASS" if m["lra_lu"] <= 12 else "WARN", f"{m['lra_lu']:.1f} LU")
    if a.expect_duration is not None:
        d = abs(s["duration"] - a.expect_duration)
        add("duration", "PASS" if d < 0.1 else "FAIL", f"{s['duration']:.2f}s (expected {a.expect_duration:.2f}s)")
    if sp["max_len"]:
        add("max length", "PASS" if s["duration"] <= sp["max_len"] else "WARN", f"{s['duration']:.1f}s (limit {sp['max_len']}s)")
    if not a.no_pacing and s["video"]:
        cpm = cuts_per_minute(a.media, s["duration"])
        add("pacing", "INFO", f"{cpm} visual cuts/min (talking-head reels usually 10-30)")
    out = a.sheet or str(Path(a.media).with_suffix(".qc.png"))
    if s["video"]:
        sheet(a.media, out, s["duration"], s["video"][0]["height"] > s["video"][0]["width"])
        add("caption safety", "LOOK", f"open {out}: captions/text must stay out of the shaded zones")

    print(f"QC  {a.media}  spec={a.spec}  duration={s['duration']:.2f}s")
    for name, st, detail in rows:
        print(f"  [{st:4s}] {name:22s} {detail}")
    fails = sum(1 for r in rows if r[1] == "FAIL")
    print(f"RESULT: {'FAIL' if fails else 'PASS'} ({fails} fail, {sum(1 for r in rows if r[1] == 'WARN')} warn)")
    salib.save_json(Path(a.media).with_suffix(".qc.json"), {"media": a.media, "spec": a.spec, "checks": rows, "pass": not fails})
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
