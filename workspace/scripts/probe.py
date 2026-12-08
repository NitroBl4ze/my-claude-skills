"""Ingest checkpoint: record streams, dimensions, duration and frame rate.

Usage:
  python scripts/probe.py <media> [<media> ...] [--json out.json]
"""
from __future__ import annotations

import argparse
import json

import salib


def describe(s: dict) -> str:
    lines = [f"{s['file']}", f"  container {s['container']}  duration {s['duration']:.3f}s  size {s['size_mb']} MB  {s['bit_rate_kbps']} kb/s"]
    for v in s["video"]:
        flag = "  (VFR suspected - conform to CFR before cutting)" if v["vfr_suspect"] else ""
        rot = f"  rotation {v['rotation']}" if v["rotation"] else ""
        lines.append(f"  video #{v['index']}: {v['codec']} {v['width']}x{v['height']} @ {v['fps']} fps {v['pix_fmt']}{rot}{flag}")
    for a in s["audio"]:
        lines.append(f"  audio #{a['index']}: {a['codec']} {a['sample_rate']} Hz {a['channels']} ch ({a['layout']}) lang={a['language']}")
    if not s["audio"]:
        lines.append("  audio: NONE")
    for t in s["subtitle"]:
        lines.append(f"  subtitle #{t['index']}: {t['codec']}")
    if s.get("orientation"):
        lines.append(f"  orientation: {s['orientation']}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media", nargs="+")
    ap.add_argument("--json", help="write the facts to this JSON file")
    a = ap.parse_args()
    facts = [salib.summary(m) for m in a.media]
    for f in facts:
        print(describe(f))
    if a.json:
        salib.save_json(a.json, facts if len(facts) > 1 else facts[0])
        print(f"wrote {a.json}")
    else:
        print(json.dumps(facts if len(facts) > 1 else facts[0], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
