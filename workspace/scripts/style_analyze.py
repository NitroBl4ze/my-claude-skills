"""Measure the editing style of finished videos (reference edits).

For every video it writes <out>/data/<slug>.json and a contact sheet <out>/sheets/<slug>.jpg.
Then style_profile.py aggregates those into a style profile.

    python scripts/style_analyze.py <folder-or-files...> --out projects/style_reference/analysis [--workers 3]
    python scripts/style_analyze.py ... --speech        # add a faster-whisper pass (GPU, one model load)

Measures (per video):
  pacing      shots, cuts/min, shot-length distribution, hook pacing (first 3 s), ending
  transitions hard cuts, white/colour flashes, fades to/from black, blur (whip/zoom) transitions
  camera      shake index, zoom-in/zoom-out usage, pan/motion level
  colour      brightness, contrast, black/white level, saturation, warmth, tint, teal-orange split, letterbox
  audio       tempo, beats, cut-on-beat ratio vs chance, onset alignment, loudness, silence, fade-out
  text        on-screen text share, position (top/middle/bottom), size, words, casing, caption-like runs
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import salib  # noqa: E402

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
AW = 160  # analysis width for the long side handling below


def slugify(name: str) -> str:
    s = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(name).stem).strip("_")
    return s or "video"


# ----------------------------------------------------------------------------- decoding

def display_dims(summary: dict) -> tuple[int, int, float]:
    v = summary["video"][0]
    w, h = v["width"], v["height"]
    if v.get("rotation") in (90, -90, 270, -270):
        w, h = h, w
    fps = v.get("fps") or v.get("r_fps") or 30.0
    return w, h, fps


def analysis_size(w: int, h: int, long_side: int = 256) -> tuple[int, int]:
    if h >= w:
        ah = long_side
        aw = max(2, int(round(long_side * w / h / 2)) * 2)
    else:
        aw = long_side
        ah = max(2, int(round(long_side * h / w / 2)) * 2)
    return aw, ah


def read_frames(path: Path, aw: int, ah: int, fps_out: float):
    cmd = [salib.FFMPEG, "-hide_banner", "-loglevel", "error", "-nostats", "-i", str(path),
           "-map", "0:v:0", "-vf", f"fps={fps_out},scale={aw}:{ah}:flags=area,format=rgb24",
           "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n = aw * ah * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(ah, aw, 3)
    p.stdout.close()
    p.wait()


def read_audio(path: Path, sr: int = 22050) -> np.ndarray | None:
    cmd = [salib.FFMPEG, "-hide_banner", "-loglevel", "error", "-nostats", "-i", str(path),
           "-map", "0:a:0", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None
    return np.frombuffer(r.stdout, np.float32).copy()


# ----------------------------------------------------------------------------- visual pass

def visual_pass(path: Path, w: int, h: int, fps_in: float) -> dict:
    import cv2

    cv2.setNumThreads(2)
    fps = fps_in if fps_in <= 31 else 30.0
    aw, ah = analysis_size(w, h)
    fw, fh = aw // 2, ah // 2
    yy, xx = np.mgrid[0:fh, 0:fw].astype(np.float32)
    cx, cy = (fw - 1) / 2, (fh - 1) / 2
    rx, ry = xx - cx, yy - cy
    rn = np.sqrt(rx ** 2 + ry ** 2) + 1e-6
    rx, ry = rx / rn, ry / rn

    feats = {k: [] for k in ("y", "ystd", "sat", "warm", "tint", "p2", "p98", "diff", "hdiff",
                             "sharp", "panx", "pany", "zoom", "mag", "lbox", "teal_shadow", "orange_high",
                             "hue")}
    prev_hsv = prev_gray_s = prev_hist = None
    for fr in read_frames(path, aw, ah, fps):
        f = fr.astype(np.float32)
        r, g, b = f[..., 0], f[..., 1], f[..., 2]
        y = 0.299 * r + 0.587 * g + 0.114 * b
        hsv = cv2.cvtColor(fr, cv2.COLOR_RGB2HSV).astype(np.float32)
        gray = y.astype(np.uint8)
        gs = cv2.resize(gray, (fw, fh), interpolation=cv2.INTER_AREA)
        hist = np.histogram(y, bins=32, range=(0, 256))[0].astype(np.float32)
        hist /= hist.sum() + 1e-6

        feats["y"].append(float(y.mean()))
        feats["ystd"].append(float(y.std()))
        feats["sat"].append(float(hsv[..., 1].mean()))
        feats["warm"].append(float((r - b).mean()))
        feats["tint"].append(float((g - (r + b) / 2).mean()))
        feats["p2"].append(float(np.percentile(y, 2)))
        feats["p98"].append(float(np.percentile(y, 98)))
        dark = y < 70
        bright = y > 170
        feats["teal_shadow"].append(float((b[dark] - r[dark]).mean()) if dark.sum() > 50 else np.nan)
        feats["orange_high"].append(float((r[bright] - b[bright]).mean()) if bright.sum() > 50 else np.nan)
        sat_mask = hsv[..., 1] > 60
        feats["hue"].append(float(np.median(hsv[..., 0][sat_mask])) if sat_mask.sum() > 100 else np.nan)
        feats["sharp"].append(float(cv2.Laplacian(gray, cv2.CV_32F).var()))
        rows = y.mean(axis=1)
        band = max(2, ah // 12)
        feats["lbox"].append(float(rows[:band].max() < 18 and rows[-band:].max() < 18 and rows[ah // 3: 2 * ah // 3].mean() > 30))

        if prev_hsv is None:
            feats["diff"].append(0.0)
            feats["hdiff"].append(0.0)
            for k in ("panx", "pany", "zoom", "mag"):
                feats[k].append(0.0)
        else:
            feats["diff"].append(float(np.abs(hsv - prev_hsv).mean(axis=(0, 1)).mean()))
            feats["hdiff"].append(float(np.abs(hist - prev_hist).sum() / 2))
            flow = cv2.calcOpticalFlowFarneback(prev_gray_s, gs, None, 0.5, 2, 9, 2, 5, 1.1, 0)
            u, v = flow[..., 0], flow[..., 1]
            feats["panx"].append(float(np.median(u)))
            feats["pany"].append(float(np.median(v)))
            feats["zoom"].append(float((u * rx + v * ry).mean()))
            feats["mag"].append(float(np.sqrt(u ** 2 + v ** 2).mean()))
        prev_hsv, prev_gray_s, prev_hist = hsv, gs, hist

    arr = {k: np.array(v, dtype=np.float64) for k, v in feats.items()}
    n = len(arr["y"])
    return {"fps": fps, "n": n, "aw": aw, "ah": ah, "feats": arr}


def detect_cuts(diff: np.ndarray, hdiff: np.ndarray, fps: float) -> list[int]:
    """Adaptive content detector: a frame is a cut if its change is large in absolute terms
    and much larger than its neighbourhood (rejects motion and handheld noise)."""
    n = len(diff)
    cuts = []
    min_gap = max(2, int(round(fps * 0.06)))
    for i in range(1, n):
        lo, hi = max(1, i - 4), min(n, i + 5)
        neigh = np.concatenate([diff[lo:i], diff[i + 1:hi]])
        base = float(np.median(neigh)) if len(neigh) else 0.0
        score = diff[i]
        strong = score > 30 and score > 2.2 * base + 4
        hist_cut = hdiff[i] > 0.45 and score > 14 and score > 2.0 * base + 3
        if (strong or hist_cut) and (not cuts or i - cuts[-1] >= min_gap):
            cuts.append(i)
    return cuts


def detect_flashes(y: np.ndarray, fps: float) -> list[dict]:
    out = []
    n = len(y)
    maxlen = max(2, int(fps * 0.25))
    i = 1
    while i < n - 1:
        lo = max(0, i - 6)
        base = np.median(y[lo:i]) if i - lo > 0 else y[i]
        if y[i] > 200 and y[i] - base > 60:
            j = i
            while j < n and y[j] > base + 40 and j - i < maxlen * 3:
                j += 1
            if j - i <= maxlen * 3:
                out.append({"t": round(i / fps, 3), "dur": round((j - i) / fps, 3), "type": "white"})
            i = j + 1
            continue
        i += 1
    return out


def detect_black(y: np.ndarray, fps: float) -> list[dict]:
    out = []
    dark = y < 14
    i = 0
    n = len(y)
    while i < n:
        if dark[i]:
            j = i
            while j < n and dark[j]:
                j += 1
            if (j - i) >= 2:
                pre = y[max(0, i - int(fps * 0.5)):i]
                post = y[j:j + int(fps * 0.5)]
                fade_in = len(pre) > 3 and pre[0] > pre[-1] + 15  # luminance ramped down into black
                fade_out = len(post) > 3 and post[-1] > post[0] + 15
                out.append({"t": round(i / fps, 3), "dur": round((j - i) / fps, 3),
                            "where": "start" if i == 0 else ("end" if j >= n - 1 else "middle"),
                            "ramp_in": bool(fade_in), "ramp_out": bool(fade_out)})
            i = j
        else:
            i += 1
    return out


def visual_metrics(vp: dict, duration: float) -> dict:
    F = vp["feats"]
    fps, n = vp["fps"], vp["n"]
    if n < 3:
        return {"error": "too few frames"}
    cuts = detect_cuts(F["diff"], F["hdiff"], fps)
    bounds = [0] + cuts + [n]
    shots = [(bounds[k + 1] - bounds[k]) / fps for k in range(len(bounds) - 1)]
    shots_arr = np.array(shots)
    cut_t = [round(c / fps, 3) for c in cuts]

    # blur transitions: sharpness collapse within 3 frames of a cut
    sharp = F["sharp"]
    med_sharp = float(np.median(sharp)) + 1e-6
    blur_tr = 0
    zoom_tr = 0
    for c in cuts:
        win = slice(max(0, c - 3), min(n, c + 4))
        if sharp[win].min() < 0.25 * med_sharp:
            blur_tr += 1
        if np.abs(F["zoom"][win]).max() > 1.2:
            zoom_tr += 1

    # camera: remove cut frames from motion stats
    mask = np.ones(n, bool)
    for c in cuts:
        mask[max(0, c - 1):c + 2] = False
    mask[0] = False
    panx, pany, zoom, mag = F["panx"][mask], F["pany"][mask], F["zoom"][mask], F["mag"][mask]
    if len(panx) > 5:
        jitter = np.sqrt(np.diff(panx) ** 2 + np.diff(pany) ** 2)
        shake = float(np.percentile(jitter, 75))
    else:
        shake = 0.0
    zoom_in_frac = float((zoom > 0.15).mean()) if len(zoom) else 0.0
    zoom_out_frac = float((zoom < -0.15).mean()) if len(zoom) else 0.0

    hook_n = int(fps * 3)
    hook_cuts = sum(1 for c in cuts if c < hook_n)
    last_n = int(fps * 3)
    tail_cuts = sum(1 for c in cuts if c >= n - last_n)

    def stat(a):
        a = a[~np.isnan(a)]
        return round(float(np.mean(a)), 2) if len(a) else None

    hue = F["hue"][~np.isnan(F["hue"])]
    hue_hist = np.histogram(hue * 2, bins=12, range=(0, 360))[0] if len(hue) else np.zeros(12)
    hue_names = ["red", "orange", "yellow", "lime", "green", "spring", "cyan", "azure", "blue", "violet",
                 "magenta", "rose"]
    top_hues = [hue_names[i] for i in np.argsort(hue_hist)[::-1][:3] if hue_hist[i] > 0]

    return {
        "fps_analysed": fps,
        "frames": n,
        "pacing": {
            "shots": len(shots),
            "cuts": len(cuts),
            "cuts_per_min": round(len(cuts) / max(duration, 1e-6) * 60, 1),
            "asl_s": round(float(shots_arr.mean()), 3),
            "median_shot_s": round(float(np.median(shots_arr)), 3),
            "p10_shot_s": round(float(np.percentile(shots_arr, 10)), 3),
            "p90_shot_s": round(float(np.percentile(shots_arr, 90)), 3),
            "longest_shot_s": round(float(shots_arr.max()), 3),
            "shots_under_0_5s": int((shots_arr < 0.5).sum()),
            "hook_cuts_first_3s": hook_cuts,
            "cuts_last_3s": tail_cuts,
            "cut_times": cut_t,
        },
        "transitions": {
            "white_flashes": detect_flashes(F["y"], fps),
            "black_segments": detect_black(F["y"], fps),
            "blur_transitions": blur_tr,
            "zoom_transitions": zoom_tr,
        },
        "camera": {
            "shake_index": round(shake, 3),
            "zoom_in_frac": round(zoom_in_frac, 3),
            "zoom_out_frac": round(zoom_out_frac, 3),
            "motion_mean": round(float(mag.mean()) if len(mag) else 0.0, 3),
        },
        "colour": {
            "brightness": stat(F["y"]),
            "contrast_std": stat(F["ystd"]),
            "black_level_p2": stat(F["p2"]),
            "white_level_p98": stat(F["p98"]),
            "saturation": stat(F["sat"]),
            "warmth_r_minus_b": stat(F["warm"]),
            "tint_g": stat(F["tint"]),
            "teal_shadows": stat(F["teal_shadow"]),
            "orange_highlights": stat(F["orange_high"]),
            "top_hues": top_hues,
            "letterbox_frac": round(float(F["lbox"].mean()), 3),
        },
        "_shot_bounds": bounds,
    }


# ----------------------------------------------------------------------------- audio pass

def audio_metrics(path: Path, cut_times: list[float], duration: float) -> dict:
    y = read_audio(path)
    if y is None or len(y) < 22050 * 0.5:
        return {"present": False}
    import librosa
    import pyloudnorm

    sr = 22050
    out: dict = {"present": True}
    try:
        meter = pyloudnorm.Meter(sr)
        out["lufs"] = round(float(meter.integrated_loudness(y.astype(np.float64))), 1)
    except Exception:
        out["lufs"] = None
    peak = float(np.abs(y).max())
    out["peak_dbfs"] = round(20 * math.log10(peak + 1e-9), 1)
    hop = 512
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    rms_db = 20 * np.log10(rms + 1e-9)
    out["silence_frac"] = round(float((rms_db < -45).mean()), 3)
    nz = np.where(rms_db > -40)[0]
    out["audio_starts_s"] = round(float(nz[0] * hop / sr), 2) if len(nz) else None
    tail = rms_db[-int(sr / hop * 1.0):] if len(rms_db) > int(sr / hop * 2) else rms_db
    out["fade_out"] = bool(len(rms_db) > 50 and tail.mean() < np.median(rms_db) - 9)

    onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    tempo, beats = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr, hop_length=hop)
    tempo = float(np.atleast_1d(tempo)[0])
    beat_t = librosa.frames_to_time(beats, sr=sr, hop_length=hop)
    onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, hop_length=hop, units="time")
    pulse_clarity = float(np.std(onset_env) / (np.mean(onset_env) + 1e-6))
    out["tempo_bpm"] = round(tempo, 1)
    out["beats"] = len(beat_t)
    out["pulse_clarity"] = round(pulse_clarity, 2)

    tol = 0.07
    cuts = [c for c in cut_times if 0.2 < c < duration - 0.2]
    if cuts and len(beat_t) > 2:
        bt = np.array(beat_t)
        d = np.array([np.min(np.abs(bt - c)) for c in cuts])
        period = 60.0 / tempo if tempo > 0 else 0.5
        # half-beat grid too (editors often cut on the "and")
        half = np.sort(np.concatenate([bt, bt[:-1] + np.diff(bt) / 2]))
        dh = np.array([np.min(np.abs(half - c)) for c in cuts])
        out["cut_on_beat_frac"] = round(float((d <= tol).mean()), 3)
        out["cut_on_halfbeat_frac"] = round(float((dh <= tol).mean()), 3)
        out["cut_on_beat_chance"] = round(min(1.0, 2 * tol / period), 3)
        out["cut_on_halfbeat_chance"] = round(min(1.0, 4 * tol / period), 3)
        # how many beats per shot (median)
        if len(cuts) > 2:
            out["beats_per_shot_median"] = round(float(np.median(np.diff(cuts)) / period), 2)
    if cuts and len(onsets) > 2:
        ot = np.array(onsets)
        d = np.array([np.min(np.abs(ot - c)) for c in cuts])
        dens = len(ot) / max(duration, 1e-6)
        out["cut_on_onset_frac"] = round(float((d <= 0.05).mean()), 3)
        out["cut_on_onset_chance"] = round(min(1.0, dens * 0.1), 3)
    return out


# ----------------------------------------------------------------------------- text pass (OCR)

_OCR = None


def ocr_engine():
    global _OCR
    if _OCR is None:
        from rapidocr_onnxruntime import RapidOCR
        _OCR = RapidOCR(det_limit_side_len=480, intra_op_num_threads=3, inter_op_num_threads=1)
    return _OCR


def text_metrics(path: Path, w: int, h: int, duration: float, every: float = 0.5) -> dict:
    tw = 540 if h >= w else 960
    th = int(round(tw * h / w / 2)) * 2
    fps = 1.0 / every
    cmd = [salib.FFMPEG, "-hide_banner", "-loglevel", "error", "-nostats", "-i", str(path), "-map", "0:v:0",
           "-vf", f"fps={fps},scale={tw}:{th}:flags=area,format=bgr24", "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    nbytes = tw * th * 3
    eng = ocr_engine()
    samples = []
    k = 0
    while True:
        buf = p.stdout.read(nbytes)
        if len(buf) < nbytes:
            break
        img = np.frombuffer(buf, np.uint8).reshape(th, tw, 3)
        try:
            res, _ = eng(img, use_cls=False)
        except Exception:  # out of memory on one frame: skip the frame, keep the video
            res = None
        items = []
        for box, txt, conf in (res or []):
            conf = float(conf)
            if conf < 0.6 or len(txt.strip()) < 2:
                continue
            xs = [pt[0] for pt in box]
            ys = [pt[1] for pt in box]
            items.append({"text": txt.strip(), "conf": round(conf, 2),
                          "cx": round((min(xs) + max(xs)) / 2 / tw, 3), "cy": round((min(ys) + max(ys)) / 2 / th, 3),
                          "hfrac": round((max(ys) - min(ys)) / th, 4), "wfrac": round((max(xs) - min(xs)) / tw, 3)})
        samples.append({"t": round(k * every, 2), "items": items})
        k += 1
    p.stdout.close()
    p.wait()

    with_text = [s for s in samples if s["items"]]
    allitems = [it for s in samples for it in s["items"]]
    out = {"samples": len(samples), "every_s": every,
           "text_frac": round(len(with_text) / max(1, len(samples)), 3)}
    if allitems:
        cys = np.array([it["cy"] for it in allitems])
        hs = np.array([it["hfrac"] for it in allitems])
        out["position"] = {"top": round(float((cys < 0.33).mean()), 3),
                           "middle": round(float(((cys >= 0.33) & (cys < 0.66)).mean()), 3),
                           "bottom": round(float((cys >= 0.66).mean()), 3)}
        out["cy_median"] = round(float(np.median(cys)), 3)
        out["text_height_median"] = round(float(np.median(hs)), 4)
        out["centered_frac"] = round(float(np.mean([abs(it["cx"] - 0.5) < 0.08 for it in allitems])), 3)
        letters = "".join(it["text"] for it in allitems if re.search(r"[A-Za-z]", it["text"]))
        al = [c for c in letters if c.isalpha()]
        out["uppercase_frac"] = round(sum(c.isupper() for c in al) / max(1, len(al)), 3)
        words = [len(it["text"].split()) for it in allitems]
        out["words_per_line_median"] = float(np.median(words))
        # caption-like = text present in >= 40% of samples, lower/middle, changing content
        uniq = []
        for s in with_text:
            joined = " | ".join(sorted(it["text"] for it in s["items"]))
            if not uniq or uniq[-1][1] != joined:
                uniq.append((s["t"], joined))
        out["distinct_text_states"] = len(uniq)
        out["timeline"] = uniq[:80]
        out["caption_like"] = bool(out["text_frac"] > 0.4 and len(uniq) > max(4, duration / 4))
        out["first_text_s"] = with_text[0]["t"]
        out["text_in_first_2s"] = any(s["t"] < 2 for s in with_text)
        out["text_in_last_2s"] = any(s["t"] > duration - 2.5 for s in with_text)
    return out


# ----------------------------------------------------------------------------- contact sheet

def contact_sheet(path: Path, out: Path, w: int, h: int, duration: float, bounds: list[int], fps: float,
                  max_tiles: int = 15) -> None:
    from PIL import Image, ImageDraw, ImageFont

    shots = [((bounds[k] + bounds[k + 1]) / 2 / fps, bounds[k] / fps) for k in range(len(bounds) - 1)]
    if len(shots) > max_tiles:
        idx = np.linspace(0, len(shots) - 1, max_tiles).round().astype(int)
        shots = [shots[i] for i in idx]
    if len(shots) < 6:  # few cuts: sample evenly instead
        shots = [(t, t) for t in np.linspace(0.3, max(0.31, duration - 0.3), 8)]
    vertical = h >= w
    tw, th = (216, 384) if vertical else (384, 216)
    if not vertical and abs(w - h) < 50:
        tw, th = 288, 288
    cols = 5 if vertical else 4
    rows = math.ceil(len(shots) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * (th + 18)), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(str(salib.FONTS / "NotoSans[wdth,wght].ttf"), 13)
    except Exception:
        font = ImageFont.load_default()
    for i, (t, start) in enumerate(shots):
        cmd = [salib.FFMPEG, "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(path),
               "-frames:v", "1", "-vf", f"scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:-1:-1",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        r = subprocess.run(cmd, capture_output=True)
        x, y = (i % cols) * tw, (i // cols) * (th + 18)
        if len(r.stdout) == tw * th * 3:
            sheet.paste(Image.frombytes("RGB", (tw, th), r.stdout), (x, y + 18))
        draw.text((x + 4, y + 2), f"{t:5.2f}s", fill=(255, 220, 0), font=font)
    sheet.save(out, quality=82)


# ----------------------------------------------------------------------------- per-video driver

def analyse_one(path_s: str, out_s: str, do_text: bool, text_every: float) -> tuple[str, str]:
    path, out = Path(path_s), Path(out_s)
    salib.setup_env()
    slug = slugify(path.name)
    dst = out / "data" / f"{slug}.json"
    try:
        s = salib.summary(path)
        if not s.get("video"):
            return path.name, "skip: no video"
        w, h, fps_in = display_dims(s)
        duration = float(s.get("duration") or s["video"][0].get("duration") or 0)
        vp = visual_pass(path, w, h, fps_in)
        vm = visual_metrics(vp, duration)
        if "error" in vm:
            return path.name, "skip: " + vm["error"]
        bounds = vm.pop("_shot_bounds")
        am = audio_metrics(path, vm["pacing"]["cut_times"], duration) if s.get("audio") else {"present": False}
        tm = text_metrics(path, w, h, duration, text_every) if do_text else {}
        contact_sheet(path, out / "sheets" / f"{slug}.jpg", w, h, duration, bounds, vp["fps"])
        rec = {"file": path.name, "slug": slug, "duration": round(duration, 3), "width": w, "height": h,
               "orientation": s["orientation"], "fps": fps_in, "codec": s["video"][0]["codec"],
               "bitrate_kbps": s.get("bit_rate_kbps"), **vm, "audio": am, "text": tm}
        salib.save_json(dst, rec)
        return path.name, "ok"
    except Exception as e:  # keep going on bad files
        return path.name, f"error: {e!r}\n{traceback.format_exc(limit=3)}"


def speech_pass(files: list[Path], out: Path, model_name: str = "large-v3-turbo") -> None:
    salib.setup_env()
    from faster_whisper import WhisperModel
    from transcribe import decode_16k  # same folder

    try:
        model = WhisperModel(model_name, device="cuda", compute_type="int8_float16",
                             download_root=str(salib.MODELS / "whisper"))
    except Exception:
        model = WhisperModel(model_name, device="cpu", compute_type="int8", download_root=str(salib.MODELS / "whisper"))
    for f in files:
        dst = out / "data" / f"{slugify(f.name)}.json"
        if not dst.exists():
            continue
        rec = salib.load_json(dst)
        if "speech" in rec:
            continue
        try:
            audio = decode_16k(f)
            if audio is None or len(audio) < 16000:
                rec["speech"] = {"present": False}
            else:
                segs, info = model.transcribe(audio, vad_filter=True, beam_size=1, condition_on_previous_text=False)
                segs = [sg for sg in segs if sg.no_speech_prob < 0.6 and sg.avg_logprob > -1.0]
                sp = sum(sg.end - sg.start for sg in segs)
                rec["speech"] = {"present": sp > 1.0, "language": info.language,
                                 "language_prob": round(info.language_probability, 2),
                                 "speech_s": round(sp, 1), "speech_frac": round(sp / max(rec["duration"], 1e-6), 3),
                                 "text": " ".join(sg.text.strip() for sg in segs)[:1500]}
        except Exception as e:
            rec["speech"] = {"error": repr(e)}
        salib.save_json(dst, rec)
        print("speech", f.name, rec["speech"].get("language"), rec["speech"].get("speech_frac"), flush=True)


def gather(inputs: list[str]) -> list[Path]:
    files = []
    for i in inputs:
        p = Path(i)
        if p.is_dir():
            files += sorted(q for q in p.iterdir() if q.suffix.lower() in VIDEO_EXT)
        elif p.suffix.lower() in VIDEO_EXT:
            files.append(p)
    return [f for f in files if f.stat().st_size > 10_000]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default=str(salib.PROJECTS / "style_reference" / "analysis"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--no-text", action="store_true")
    ap.add_argument("--text-every", type=float, default=1.0)
    ap.add_argument("--speech", action="store_true", help="only run the speech pass on analysed files")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "sheets").mkdir(parents=True, exist_ok=True)
    files = gather(a.inputs)
    if a.speech:
        speech_pass(files, out)
        return
    todo = [f for f in files if a.force or not (out / "data" / f"{slugify(f.name)}.json").exists()]
    print(f"{len(files)} videos, {len(todo)} to analyse", flush=True)
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(analyse_one, str(f), str(out), not a.no_text, a.text_every) for f in todo]
        for k, fu in enumerate(as_completed(futs), 1):
            name, status = fu.result()
            print(f"[{k}/{len(todo)}] {name}: {status}", flush=True)


if __name__ == "__main__":
    main()
