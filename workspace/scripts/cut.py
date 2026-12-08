"""Cut checkpoint: plan, render and verify cuts while keeping source timecodes.

EDL format (all times are SOURCE seconds):
  {"source": "raw.mp4", "segments": [{"in": 1.20, "out": 4.85, "note": "hook"}, ...]}

Subcommands:
  plan    words.json -> edl.json   mechanical pass: drop fillers and long silences, pad at phrase edges.
          Editorial choices (best take, retakes, reordering) are made by editing edl.json afterwards.
  render  source + edl.json -> cut.mp4 (+ cut.map.json mapping source<->edited time)
  remap   words.json + edl.json -> words on the EDITED timeline (for captions, B-roll, SFX)
  joins   cut.mp4 + edl.json -> joins_preview.mp4 : every join with 1 s either side, to replay
  totime  edl.json + source seconds -> edited seconds (or --reverse)

Examples:
  python scripts/cut.py plan raw.words.json --out edl.json --max-gap 0.45
  python scripts/cut.py render raw.mp4 edl.json --out cut.mp4
  python scripts/cut.py remap raw.words.json edl.json --out cut.words.json
  python scripts/cut.py joins cut.mp4 edl.json --out joins.mp4
"""
from __future__ import annotations

import argparse
import re
import tempfile
from pathlib import Path

import salib

DEFAULT_FILLERS = {
    "um", "umm", "uh", "uhh", "uhm", "er", "erm", "ah", "ahh", "hmm", "mm", "mhm",
    # common Tamil/Tanglish hesitations as Whisper tends to spell them
    "aa", "aah", "ahm", "ம்", "ஆ", "அ", "ம்ம்",
}


def norm(word: str) -> str:
    return re.sub(r"[^\w஀-௿]+", "", word.lower())


def all_words(words_json: dict) -> list[dict]:
    out = []
    for s in words_json["segments"]:
        for w in s.get("words", []):
            out.append(w)
    return out


def plan(words_json: dict, max_gap: float, pad: float, fillers: set[str], min_seg: float) -> list[dict]:
    words = [w for w in all_words(words_json) if norm(w["word"]) not in fillers]
    dropped = [w for w in all_words(words_json) if norm(w["word"]) in fillers]
    if not words:
        return []
    spans: list[list] = []
    cur = [words[0]["start"], words[0]["end"], [words[0]["word"]]]
    for w in words[1:]:
        if w["start"] - cur[1] <= max_gap:
            cur[1] = w["end"]
            cur[2].append(w["word"])
        else:
            spans.append(cur)
            cur = [w["start"], w["end"], [w["word"]]]
    spans.append(cur)
    duration = words_json.get("duration") or spans[-1][1] + 1
    segs = []
    for i, (st, en, ws) in enumerate(spans):
        lo = spans[i - 1][1] if i else 0.0
        hi = spans[i + 1][0] if i + 1 < len(spans) else duration
        a = max(lo + (st - lo) / 2 if i else 0.0, st - pad)
        b = min(en + (hi - en) / 2 if i + 1 < len(spans) else duration, en + pad)
        if b - a < min_seg:
            continue
        text = "".join(ws).strip()
        segs.append({"in": round(a, 3), "out": round(b, 3), "note": text[:80]})
    print(f"[plan] kept {len(segs)} segments, dropped {len(dropped)} filler words")
    return segs


def total(segs):
    return sum(s["out"] - s["in"] for s in segs)


def to_edited(t: float, segs: list[dict]) -> float | None:
    acc = 0.0
    for s in segs:
        if s["in"] <= t <= s["out"]:
            return acc + (t - s["in"])
        acc += s["out"] - s["in"]
    return None


def to_source(t: float, segs: list[dict]) -> float | None:
    acc = 0.0
    for s in segs:
        d = s["out"] - s["in"]
        if acc <= t <= acc + d:
            return s["in"] + (t - acc)
        acc += d
    return None


def fps_expr(fps: float) -> str:
    for exact, expr in ((23.976, "24000/1001"), (29.97, "30000/1001"), (59.94, "60000/1001")):
        if abs(fps - exact) < 0.01:
            return expr
    return f"{fps:g}"


def snap(segs: list[dict], fps: float) -> list[dict]:
    """Snap in/out to whole frames so cuts are frame-accurate and the output stays CFR."""
    out = []
    for s in segs:
        a, b = round(s["in"] * fps) / fps, round(s["out"] * fps) / fps
        if b > a:
            out.append({**s, "in": round(a, 4), "out": round(b, 4)})
    return out


def render(source: str, segs: list[dict], out: str, fade_ms: float, crf: int, fps: float | None, nvenc: bool,
           edl_path: str | None = None):
    info = salib.summary(source)
    has_audio = bool(info["audio"])
    src_fps = info["video"][0]["fps"] if info["video"] else 30
    target_fps = fps or src_fps
    fx = fps_expr(target_fps)
    segs = snap(segs, target_fps)
    if edl_path:  # write the frame-snapped times back so remap/joins/overlays use identical numbers
        edl = salib.load_json(edl_path)
        edl.update({"segments": segs, "fps": target_fps})
        salib.save_json(edl_path, edl)
    f = fade_ms / 1000
    parts, labels = [], []
    for i, s in enumerate(segs):
        d = s["out"] - s["in"]
        parts.append(f"[0:v]trim=start={s['in']:.4f}:end={s['out']:.4f},setpts=PTS-STARTPTS[v{i}]")
        if has_audio:
            parts.append(
                f"[0:a]atrim=start={s['in']:.4f}:end={s['out']:.4f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={f:.3f},afade=t=out:st={max(0, d - f):.4f}:d={f:.3f}[a{i}]"
            )
            labels.append(f"[v{i}][a{i}]")
        else:
            labels.append(f"[v{i}]")
    concat = ("".join(labels) + f"concat=n={len(segs)}:v=1:a={1 if has_audio else 0}[vcat]" + ("[aout]" if has_audio else "")
              + f";[vcat]fps={fx}[vout]")
    graph = ";\n".join(parts + [concat])
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
        fh.write(graph)
        script = fh.name
    venc = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", str(crf)] if nvenc else ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf)]
    args = ["-i", source, "-/filter_complex", script, "-map", "[vout]"]
    if has_audio:
        args += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    args += [*venc, "-pix_fmt", "yuv420p", "-r", fx, "-movflags", "+faststart", out]
    salib.ffmpeg(args)
    Path(script).unlink(missing_ok=True)
    mapping = {"source": str(Path(source).resolve()), "fps": target_fps, "segments": [], "edited_duration": round(total(segs), 3)}
    acc = 0.0
    for s in segs:
        d = s["out"] - s["in"]
        mapping["segments"].append({**s, "edited_in": round(acc, 3), "edited_out": round(acc + d, 3)})
        acc += d
    mp = Path(out).with_suffix(".map.json")
    salib.save_json(mp, mapping)
    print(f"[render] {out}  edited duration {acc:.2f}s from {len(segs)} segments; map -> {mp}")


def remap(words_json: dict, segs: list[dict]) -> dict:
    out_segs = []
    kept = dropped = 0
    for s in words_json["segments"]:
        new_words = []
        for w in s.get("words", []):
            a, b = to_edited(w["start"], segs), to_edited(w["end"], segs)
            mid = to_edited((w["start"] + w["end"]) / 2, segs)
            if mid is None:
                dropped += 1
                continue
            a = a if a is not None else mid
            b = b if b is not None else mid
            new_words.append({**w, "start": round(a, 3), "end": round(max(b, a + 0.05), 3),
                              "src_start": w["start"], "src_end": w["end"]})
            kept += 1
        if new_words:
            out_segs.append({"id": s.get("id"), "start": new_words[0]["start"], "end": new_words[-1]["end"],
                             "text": "".join(w["word"] for w in new_words).strip(), "words": new_words})
    print(f"[remap] {kept} words kept on edited timeline, {dropped} cut")
    return {**words_json, "timeline": "edited", "duration": round(total(segs), 3), "segments": out_segs}


def joins(cut: str, segs: list[dict], out: str, window: float):
    acc, points = 0.0, []
    for s in segs[:-1]:
        acc += s["out"] - s["in"]
        points.append(acc)
    if not points:
        print("[joins] single segment, no joins")
        return
    dur = total(segs)
    parts, labels = [], []
    for i, p in enumerate(points):
        a, b = max(0, p - window), min(dur, p + window)
        parts.append(f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS,"
                     f"drawtext=fontfile={salib.filter_path(salib.FONT_BOLD)}:text='join {i + 1} at {p:.2f}s':"
                     f"x=40:y=40:fontsize=56:fontcolor=yellow:box=1:boxcolor=black@0.6[v{i}]")
        parts.append(f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    graph = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(points)}:v=1:a=1[v][a]"
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
        fh.write(graph)
        script = fh.name
    salib.ffmpeg(["-i", cut, "-/filter_complex", script, "-map", "[v]", "-map", "[a]",
                  "-c:v", "libx264", "-crf", "23", "-preset", "veryfast", "-c:a", "aac", out])
    Path(script).unlink(missing_ok=True)
    print(f"[joins] {len(points)} joins -> {out}  (listen for clipped consonants, breaths and level jumps)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("words")
    p.add_argument("--out", required=True)
    p.add_argument("--max-gap", type=float, default=0.45, help="silence longer than this (s) is cut")
    p.add_argument("--pad", type=float, default=0.10, help="handle kept before/after each phrase (s)")
    p.add_argument("--min-seg", type=float, default=0.25)
    p.add_argument("--fillers", default=None, help="comma list replacing the default filler set")
    p.add_argument("--extra-fillers", default="", help="comma list added to the default set")
    r = sub.add_parser("render")
    r.add_argument("source")
    r.add_argument("edl")
    r.add_argument("--out", required=True)
    r.add_argument("--fade-ms", type=float, default=12, help="micro fade at each join to stop clicks")
    r.add_argument("--crf", type=int, default=18)
    r.add_argument("--fps", type=float, default=None, help="conform to this CFR (default: source fps)")
    r.add_argument("--nvenc", action="store_true", help="encode on the RTX GPU (faster, larger files)")
    m = sub.add_parser("remap")
    m.add_argument("words")
    m.add_argument("edl")
    m.add_argument("--out", required=True)
    j = sub.add_parser("joins")
    j.add_argument("cut")
    j.add_argument("edl")
    j.add_argument("--out", required=True)
    j.add_argument("--window", type=float, default=1.0)
    t = sub.add_parser("totime")
    t.add_argument("edl")
    t.add_argument("seconds", type=float)
    t.add_argument("--reverse", action="store_true", help="edited -> source")
    a = ap.parse_args()

    if a.cmd == "plan":
        wj = salib.load_json(a.words)
        fillers = set(x.strip().lower() for x in a.fillers.split(",")) if a.fillers else set(DEFAULT_FILLERS)
        fillers |= {x.strip().lower() for x in a.extra_fillers.split(",") if x.strip()}
        segs = plan(wj, a.max_gap, a.pad, fillers, a.min_seg)
        salib.save_json(a.out, {"source": wj.get("source"), "segments": segs,
                                "params": {"max_gap": a.max_gap, "pad": a.pad}})
        print(f"[plan] {wj.get('duration', 0):.2f}s -> {total(segs):.2f}s  wrote {a.out}")
    elif a.cmd == "render":
        edl = salib.load_json(a.edl)
        render(a.source, edl["segments"], a.out, a.fade_ms, a.crf, a.fps, a.nvenc, edl_path=a.edl)
    elif a.cmd == "remap":
        edl = salib.load_json(a.edl)
        segs = snap(edl["segments"], edl["fps"]) if edl.get("fps") else edl["segments"]
        salib.save_json(a.out, remap(salib.load_json(a.words), segs))
        print(f"[remap] wrote {a.out}")
    elif a.cmd == "joins":
        joins(a.cut, salib.load_json(a.edl)["segments"], a.out, a.window)
    elif a.cmd == "totime":
        segs = salib.load_json(a.edl)["segments"]
        print(to_source(a.seconds, segs) if a.reverse else to_edited(a.seconds, segs))


if __name__ == "__main__":
    main()
