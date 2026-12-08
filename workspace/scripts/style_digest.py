"""Compact text digest of style_analyze.py results (for reading alongside the contact sheets).

    python scripts/style_digest.py --analysis projects/style_reference/analysis [--files a.json b.json] > digest.txt
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import salib  # noqa: E402


def digest(r: dict) -> str:
    p, t, c, a, x = r["pacing"], r["transitions"], r["colour"], r["audio"], r.get("text", {})
    sp = r.get("speech", {})
    lines = [f"## {r['file']}  (slug {r['slug']})",
             f"{r['width']}x{r['height']} {r['fps']}fps {r['duration']}s | shots {p['shots']} cuts/min {p['cuts_per_min']} "
             f"median shot {p['median_shot_s']}s p10 {p['p10_shot_s']} p90 {p['p90_shot_s']} | hook cuts(3s) {p['hook_cuts_first_3s']}",
             f"flashes {len(t['white_flashes'])} black segs {len(t['black_segments'])} "
             f"({','.join(b['where'] for b in t['black_segments'][:4])}) blur-tr {t['blur_transitions']} zoom-tr {t['zoom_transitions']} | "
             f"shake {r['camera']['shake_index']} zoom-in {r['camera']['zoom_in_frac']} motion {r['camera']['motion_mean']}",
             f"bright {c['brightness']} contrast {c['contrast_std']} black {c['black_level_p2']} white {c['white_level_p98']} "
             f"sat {c['saturation']} warm {c['warmth_r_minus_b']} teal-sh {c['teal_shadows']} orange-hi {c['orange_highlights']} "
             f"hues {c['top_hues']} letterbox {c['letterbox_frac']}"]
    if a.get("present"):
        lines.append(f"audio {a.get('lufs')} LUFS peak {a.get('peak_dbfs')} | tempo {a.get('tempo_bpm')} | cut-on-beat "
                     f"{a.get('cut_on_beat_frac')} (chance {a.get('cut_on_beat_chance')}) half {a.get('cut_on_halfbeat_frac')} "
                     f"(chance {a.get('cut_on_halfbeat_chance')}) beats/shot {a.get('beats_per_shot_median')} fade-out {a.get('fade_out')}")
    else:
        lines.append("audio: none")
    if sp.get("present"):
        lines.append(f"speech {sp.get('language')} {sp.get('speech_frac')}: {sp.get('text', '')[:300]}")
    if x:
        lines.append(f"text {x.get('text_frac')} pos {x.get('position')} size {x.get('text_height_median')} upper "
                     f"{x.get('uppercase_frac')} caption-like {x.get('caption_like')}")
        tl = x.get("timeline") or []
        if tl:
            lines.append("on-screen: " + " / ".join(f"{t0}s {txt[:60]}" for t0, txt in tl[:14]))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", default=str(salib.PROJECTS / "style_reference" / "analysis"))
    ap.add_argument("--slugs", nargs="*")
    a = ap.parse_args()
    files = sorted(Path(a.analysis, "data").glob("*.json"))
    if a.slugs:
        files = [f for f in files if f.stem in set(a.slugs)]
    sys.stdout.reconfigure(encoding="utf-8")
    for f in files:
        print(digest(salib.load_json(f)) + "\n")


if __name__ == "__main__":
    main()
