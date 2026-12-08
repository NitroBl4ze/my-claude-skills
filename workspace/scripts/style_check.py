"""Does an edit match the learned style? Measures it like the reference edits and compares with one genre.

    python scripts/style_check.py edit.mp4 --genre cinematic-montage
    python scripts/style_check.py edit.mp4 --look trip          # look name -> its genre

Prints each metric with the reference middle range (25th-75th percentile of that genre) and IN / LOW / HIGH,
then a match score (share of metrics inside the range, with a tolerance band). Writes <edit>.style.json.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import salib  # noqa: E402
import style_analyze as SA  # noqa: E402
from style_profile import METRICS  # noqa: E402

LOOK_GENRE = {"trip": "cinematic-montage", "moody": "cinematic-montage", "aura": "fan-edit", "event": "event-recap",
              "tribute": "birthday-tribute", "trend": "meme-comedy"}
CHECK = ["duration", "cuts_per_min", "median_shot_s", "p90_shot_s", "short_shot_share", "white_flashes_per_min",
         "black_segments", "zoom_in_frac", "shake_index", "brightness", "contrast_std", "black_level_p2", "saturation",
         "warmth_r_minus_b", "orange_highlights", "text_frac", "text_in_first_2s", "fade_out"]
EXPLAIN = {"cuts_per_min": "pacing", "median_shot_s": "typical shot length", "warmth_r_minus_b": "warmth (red minus blue)",
           "black_level_p2": "black level (matte)", "text_frac": "share of time with text", "fade_out": "music fades out",
           "white_flashes_per_min": "white flashes per minute", "zoom_in_frac": "zoom-in movement",
           "orange_highlights": "orange in highlights", "short_shot_share": "share of shots under 0.5 s"}


def measure(path: Path, text: bool = True) -> dict:
    s = salib.summary(path)
    w, h, fps = SA.display_dims(s)
    dur = float(s["duration"])
    vp = SA.visual_pass(path, w, h, fps)
    vm = SA.visual_metrics(vp, dur)
    vm.pop("_shot_bounds", None)
    am = SA.audio_metrics(path, vm["pacing"]["cut_times"], dur) if s.get("audio") else {"present": False}
    tm = SA.text_metrics(path, w, h, dur, 1.0) if text else {}
    return {"file": path.name, "slug": SA.slugify(path.name), "duration": dur, "width": w, "height": h,
            "orientation": s["orientation"], "fps": fps, **vm, "audio": am, "text": tm}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--genre")
    ap.add_argument("--look")
    ap.add_argument("--profile", default=str(salib.ROOT / "presets" / "my-style.profile.json"))
    ap.add_argument("--no-text", action="store_true")
    a = ap.parse_args()
    salib.setup_env()
    genre = a.genre or LOOK_GENRE.get(a.look or "", None) or "overall"
    prof = salib.load_json(a.profile)
    ref = prof["overall"] if genre == "overall" else prof["genres"].get(genre)
    if not ref:
        raise SystemExit(f"genre '{genre}' not in profile. Have: {', '.join(prof['genres'])}")
    rec = measure(Path(a.video), not a.no_text)
    rows, inside, total = [], 0, 0
    for k in CHECK:
        r = ref["metrics"].get(k)
        try:
            v = METRICS[k](rec)
        except Exception:
            v = None
        if r is None or v is None:
            continue
        lo, hi = r["p25"], r["p75"]
        band = max((hi - lo) * 0.25, abs(r["median"]) * 0.05, 1e-6)
        verdict = "IN" if lo - band <= v <= hi + band else ("LOW" if v < lo else "HIGH")
        total += 1
        inside += verdict == "IN"
        rows.append({"metric": k, "value": round(float(v), 3), "p25": lo, "median": r["median"], "p75": hi, "verdict": verdict})
    score = inside / max(1, total)
    print(f"STYLE CHECK  {a.video}  vs  {genre} ({ref['videos']} reference videos)")
    for r in rows:
        name = EXPLAIN.get(r["metric"], r["metric"])
        print(f"  [{r['verdict']:4s}] {name:32s} {r['value']:>9}   reference {r['p25']} .. {r['p75']} (median {r['median']})")
    print(f"MATCH {inside}/{total} = {score:.0%}")
    salib.save_json(Path(a.video).with_suffix(".style.json"), {"genre": genre, "score": score, "rows": rows, "measured": rec})


if __name__ == "__main__":
    main()
