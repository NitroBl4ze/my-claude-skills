"""Aggregate style_analyze.py results into a style profile (overall + per genre).

    python scripts/style_profile.py --analysis projects/style_reference/analysis [--review review.json] \
        --out projects/style_reference/profile.json

--review is optional: a JSON list (or {"videos": [...]}) of {"file"|"slug", "genre", ...} from the visual review.
Without it every video is in genre "all".
Also writes <out>.md, a readable table of the numbers.
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import salib  # noqa: E402

METRICS = {
    "duration": lambda r: r["duration"],
    "cuts_per_min": lambda r: r["pacing"]["cuts_per_min"],
    "median_shot_s": lambda r: r["pacing"]["median_shot_s"],
    "asl_s": lambda r: r["pacing"]["asl_s"],
    "p10_shot_s": lambda r: r["pacing"]["p10_shot_s"],
    "p90_shot_s": lambda r: r["pacing"]["p90_shot_s"],
    "hook_cuts_first_3s": lambda r: r["pacing"]["hook_cuts_first_3s"],
    "short_shot_share": lambda r: r["pacing"]["shots_under_0_5s"] / max(1, r["pacing"]["shots"]),
    "white_flashes_per_min": lambda r: len(r["transitions"]["white_flashes"]) / max(r["duration"], 1) * 60,
    "black_segments": lambda r: len(r["transitions"]["black_segments"]),
    "blur_transition_share": lambda r: r["transitions"]["blur_transitions"] / max(1, r["pacing"]["cuts"]),
    "zoom_transition_share": lambda r: r["transitions"]["zoom_transitions"] / max(1, r["pacing"]["cuts"]),
    "shake_index": lambda r: r["camera"]["shake_index"],
    "zoom_in_frac": lambda r: r["camera"]["zoom_in_frac"],
    "zoom_out_frac": lambda r: r["camera"]["zoom_out_frac"],
    "motion_mean": lambda r: r["camera"]["motion_mean"],
    "brightness": lambda r: r["colour"]["brightness"],
    "contrast_std": lambda r: r["colour"]["contrast_std"],
    "black_level_p2": lambda r: r["colour"]["black_level_p2"],
    "white_level_p98": lambda r: r["colour"]["white_level_p98"],
    "saturation": lambda r: r["colour"]["saturation"],
    "warmth_r_minus_b": lambda r: r["colour"]["warmth_r_minus_b"],
    "tint_g": lambda r: r["colour"]["tint_g"],
    "teal_shadows": lambda r: r["colour"]["teal_shadows"],
    "orange_highlights": lambda r: r["colour"]["orange_highlights"],
    "letterbox_frac": lambda r: r["colour"]["letterbox_frac"],
    "lufs": lambda r: r["audio"].get("lufs"),
    "peak_dbfs": lambda r: r["audio"].get("peak_dbfs"),
    "tempo_bpm": lambda r: r["audio"].get("tempo_bpm"),
    "cut_on_beat_frac": lambda r: r["audio"].get("cut_on_beat_frac"),
    "cut_on_beat_lift": lambda r: (r["audio"]["cut_on_beat_frac"] - r["audio"]["cut_on_beat_chance"])
    if r["audio"].get("cut_on_beat_frac") is not None and r["pacing"]["cuts"] >= 4 else None,
    "cut_on_halfbeat_lift": lambda r: (r["audio"]["cut_on_halfbeat_frac"] - r["audio"]["cut_on_halfbeat_chance"])
    if r["audio"].get("cut_on_halfbeat_frac") is not None and r["pacing"]["cuts"] >= 4 else None,
    "beats_per_shot_median": lambda r: r["audio"].get("beats_per_shot_median"),
    "fade_out": lambda r: float(r["audio"].get("fade_out", False)) if r["audio"].get("present") else None,
    "text_frac": lambda r: r["text"].get("text_frac"),
    "text_cy_median": lambda r: r["text"].get("cy_median"),
    "text_height_median": lambda r: r["text"].get("text_height_median"),
    "text_centered_frac": lambda r: r["text"].get("centered_frac"),
    "text_uppercase_frac": lambda r: r["text"].get("uppercase_frac"),
    "words_per_line": lambda r: r["text"].get("words_per_line_median"),
    "caption_like": lambda r: float(r["text"].get("caption_like", False)) if r.get("text") else None,
    "text_in_first_2s": lambda r: float(r["text"].get("text_in_first_2s", False)) if r.get("text") else None,
    "text_in_last_2s": lambda r: float(r["text"].get("text_in_last_2s", False)) if r.get("text") else None,
    "speech_frac": lambda r: r.get("speech", {}).get("speech_frac"),
    "fps": lambda r: r["fps"],
}


def describe(vals: list[float]) -> dict | None:
    v = [float(x) for x in vals if x is not None and not (isinstance(x, float) and np.isnan(x))]
    if not v:
        return None
    a = np.array(v)
    return {"n": len(v), "median": round(float(np.median(a)), 3), "p25": round(float(np.percentile(a, 25)), 3),
            "p75": round(float(np.percentile(a, 75)), 3), "mean": round(float(a.mean()), 3)}


def summarise(recs: list[dict]) -> dict:
    out = {"videos": len(recs)}
    m = {}
    for k, fn in METRICS.items():
        vals = []
        for r in recs:
            try:
                vals.append(fn(r))
            except (KeyError, TypeError, ZeroDivisionError):
                pass
        d = describe(vals)
        if d:
            m[k] = d
    out["metrics"] = m
    out["orientation"] = dict(Counter(r["orientation"] for r in recs))
    out["resolution"] = dict(Counter(f'{r["width"]}x{r["height"]}' for r in recs).most_common(5))
    out["fps"] = dict(Counter(round(r["fps"]) for r in recs).most_common(4))
    hues = Counter(h for r in recs for h in r["colour"].get("top_hues", [])[:2])
    out["dominant_hues"] = dict(hues.most_common(6))
    pos = defaultdict(list)
    for r in recs:
        for k, v in (r.get("text", {}).get("position") or {}).items():
            pos[k].append(v)
    out["text_position_share"] = {k: round(float(np.mean(v)), 3) for k, v in pos.items()}
    langs = Counter(r.get("speech", {}).get("language") for r in recs if r.get("speech", {}).get("present"))
    out["speech_languages"] = dict(langs.most_common(5))
    return out


def exemplars(recs: list[dict], k: int = 4) -> list[str]:
    keys = ["cuts_per_min", "median_shot_s", "brightness", "saturation", "contrast_std", "text_frac"]
    mat = []
    for r in recs:
        row = []
        for key in keys:
            try:
                row.append(float(METRICS[key](r) or 0))
            except Exception:
                row.append(0.0)
        mat.append(row)
    a = np.array(mat)
    if len(a) <= k:
        return [r["file"] for r in recs]
    z = (a - a.mean(0)) / (a.std(0) + 1e-6)
    d = np.sqrt((z ** 2).sum(1))
    return [recs[i]["file"] for i in np.argsort(d)[:k]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", default=str(salib.PROJECTS / "style_reference" / "analysis"))
    ap.add_argument("--review", default=None)
    ap.add_argument("--exclude-genre", nargs="*", default=[], help="genres to leave out of the overall profile")
    ap.add_argument("--out", default=str(salib.PROJECTS / "style_reference" / "profile.json"))
    a = ap.parse_args()

    recs = [salib.load_json(p) for p in sorted(Path(a.analysis, "data").glob("*.json"))]
    labels = {}
    if a.review:
        rv = salib.load_json(a.review)
        rv = rv.get("videos", rv) if isinstance(rv, dict) else rv
        for item in rv:
            labels[item.get("slug") or item.get("file")] = item
    by_genre = defaultdict(list)
    for r in recs:
        lab = labels.get(r["slug"]) or labels.get(r["file"]) or {}
        r["_genre"] = lab.get("genre", "all")
        by_genre[r["_genre"]].append(r)

    core = [r for r in recs if r["_genre"] not in set(a.exclude_genre)]
    prof = {"source": str(a.analysis), "videos": len(recs), "overall": summarise(core),
            "genres": {g: {**summarise(v), "exemplars": exemplars(v), "files": [r["file"] for r in v]}
                       for g, v in sorted(by_genre.items(), key=lambda kv: -len(kv[1]))}}
    salib.save_json(a.out, prof)

    # readable table
    gs = list(prof["genres"].keys())
    lines = ["# Style profile (measured)", "", f"{len(recs)} videos. Medians; overall excludes: {a.exclude_genre or 'nothing'}.", "",
             "| metric | overall | " + " | ".join(f"{g} ({prof['genres'][g]['videos']})" for g in gs) + " |",
             "|---|---|" + "---|" * len(gs)]
    for k in METRICS:
        o = prof["overall"]["metrics"].get(k)
        if not o:
            continue
        row = [f"{o['median']}"] + [str(prof["genres"][g]["metrics"].get(k, {}).get("median", "")) for g in gs]
        lines.append(f"| {k} | " + " | ".join(row) + " |")
    lines += ["", "## Exemplars per genre", ""]
    for g in gs:
        lines.append(f"- **{g}**: " + ", ".join(prof["genres"][g]["exemplars"]))
    Path(a.out).with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"profile -> {a.out}  ({len(recs)} videos, {len(gs)} genres)")


if __name__ == "__main__":
    main()
