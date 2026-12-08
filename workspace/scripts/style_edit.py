"""Make a new edit in a learned style (beat-synced montage engine).

    python scripts/style_edit.py --clips projects/job/clips --music projects/job/song.mp3 \
        --look cinematic --duration 20 --title "MADURAI" --end "@handle" --out projects/job/edit.mp4

    python scripts/style_edit.py --list-looks          # looks defined in the style preset

Pipeline (every decision is written to <out>.plan.json so it can be reviewed and re-rendered):
  1. music   beats and energy (librosa); picks the strongest window of --duration unless --music-start is given
  2. plan    shot slots on the beat grid: fast hook, body rhythm, faster run at the drop, held last shot
  3. pick    for every slot the best unused window of a clip (sharp, well exposed, moving, no internal cut)
  4. render  each slot as an exact-frame-count segment with its in-segment effects
             (flash-in, zoom punch, push-in, shake, whip blur, RGB split, speed) -> concat (frame exact)
  5. finish  grade, matte, vignette, grain, light leak, frame/letterbox, ASS titles + end card,
             music with fade-out, loudness to the look's target, then export QC

The look parameters live in presets/my-style.json ("looks"); --set key=value overrides any of them,
e.g. --set grade.saturation=1.3 --set fx.flash_on_drop=false.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import random
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import salib  # noqa: E402

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic"}
DEFAULT_PRESET = salib.ROOT / "presets" / "my-style.json"

BASE_LOOK = {
    "res": [1080, 1920],
    "fps": 30,
    "format": "full",              # full | frame (picture inside black, aspect = frame_aspect) | letterbox
    "frame_aspect": 0.75,           # width/height of the picture for format=frame
    "letterbox_bar": 0.12,          # for format=letterbox: height of each black bar as a share of the frame
    "rhythm": {"hook_s": 3.0, "hook_beats": 1, "body_beats": 2, "drop_beats": 1, "drop_bars": 2,
               "min_shot_s": 0.3, "max_shot_s": 3.5, "last_hold_s": 2.0, "order": "file"},
    "grade": {"contrast": 1.0, "brightness": 0.0, "saturation": 1.0, "gamma": 1.0, "warmth": 0.0,
              "teal_orange": 0.0, "matte": 0.0, "highlight_roll": 0.0},
    "fx": {"flash_on_drop": False, "flash_every": 0, "flash_dur": 0.12, "zoom_punch_prob": 0.0, "zoom_punch": 0.18,
           "push_in": 0.0, "shake_prob": 0.0, "shake_px": 18, "whip_prob": 0.0, "rgb_split_prob": 0.0,
           "slowmo_prob": 0.0, "vignette": 0.0, "grain": 0, "light_leak": 0.0, "blur_bg": True,
           "ramp_prob": 0.0, "ramp_speed": 1.6, "ramp_k": 0.7, "glow": 0.0, "burn_prob": 0.0, "burn_on_drop": False,
           "burn_strength": 0.9, "whip_angle": 90},
    "start": "cut",                 # cut | fade_black | fade_white
    "end": "fade_black",            # cut | fade_black | fade_white | hold
    "text": {
        "title": {"font": "Anton", "size": 150, "colour": "FFFFFF", "outline_colour": "000000", "outline": 0,
                  "shadow": 0, "y": 0.42, "anim": "pop", "start": 0.0, "dur": 2.2, "uppercase": True, "spacing": 2},
        "subtitle": {"font": "Montserrat", "size": 54, "colour": "FFFFFF", "outline_colour": "000000", "outline": 0,
                     "shadow": 0, "y": 0.50, "anim": "fade", "uppercase": False, "spacing": 1},
        "end": {"font": "Montserrat", "size": 64, "colour": "FFFFFF", "outline_colour": "000000", "outline": 0,
                "shadow": 0, "y": 0.50, "anim": "fade", "dur": 2.0, "uppercase": False, "spacing": 0},
        "card": {"font": "Cinzel", "size": 120, "colour": "F2C46B", "outline_colour": "000000", "outline": 0, "shadow": 0,
                 "y": 0.48, "anim": "rise", "uppercase": True, "spacing": 3, "glow": "FF6A10", "glow_size": 5},
        "intro": {"font": "Playfair Display", "size": 58, "colour": "FFFFFF", "outline_colour": "000000", "outline": 0,
                  "shadow": 0, "y": 0.50, "anim": "track", "uppercase": False, "spacing": 2, "bold": False, "italic": True},
    },
    "audio": {"lufs": -14.0, "tp": -1.0, "fade_in_s": 0.0, "fade_out_s": 1.2, "keep_clip_audio": 0.0},
}


# ----------------------------------------------------------------------------- helpers

def deep_merge(a: dict, b: dict) -> dict:
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def apply_set(look: dict, sets: list[str]) -> dict:
    for s in sets or []:
        key, _, raw = s.partition("=")
        try:
            val = json.loads(raw)
        except json.JSONDecodeError:
            val = raw
        node = look
        parts = key.split(".")
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        node[parts[-1]] = val
    return look


def load_look(preset: Path, name: str | None) -> tuple[dict, str]:
    looks = {}
    default = None
    if preset.exists():
        p = salib.load_json(preset)
        looks = p.get("looks", {})
        default = p.get("default_look")
    name = name or default or (next(iter(looks)) if looks else "base")
    if looks and name not in looks:
        raise SystemExit(f"look '{name}' not in {preset}. Available: {', '.join(looks)}")
    return deep_merge(BASE_LOOK, looks.get(name, {})), name


def frames(t: float, fps: float) -> int:
    return max(1, int(round(t * fps)))


# ----------------------------------------------------------------------------- 1. music

def analyse_music(path: Path) -> dict:
    import librosa

    sr = 22050
    r = subprocess.run([salib.FFMPEG, "-hide_banner", "-loglevel", "error", "-i", str(path), "-map", "0:a:0",
                        "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True)
    y = np.frombuffer(r.stdout, np.float32).copy()
    if len(y) < sr:
        raise SystemExit(f"no usable audio in {path}")
    hop = 512
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    tempo, beats = librosa.beat.beat_track(onset_envelope=env, sr=sr, hop_length=hop)
    bt = librosa.frames_to_time(beats, sr=sr, hop_length=hop)
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    t_rms = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop)
    return {"duration": len(y) / sr, "tempo": float(np.atleast_1d(tempo)[0]), "beats": bt.tolist(),
            "rms": rms.tolist(), "t_rms": t_rms.tolist(), "env": env.tolist()}


def pick_music_window(m: dict, dur: float, start: float | None) -> float:
    if start is not None:
        return float(start)
    if m["duration"] <= dur + 0.5:
        return 0.0
    rms = np.array(m["rms"])
    t = np.array(m["t_rms"])
    step = t[1] - t[0]
    win = int(dur / step)
    cs = np.concatenate([[0], np.cumsum(rms)])
    best, best_t = -1.0, 0.0
    for b in m["beats"]:
        i = int(b / step)
        if i + win >= len(rms):
            break
        # energy of the window, with a bonus for a rise within the first 40% (a drop to cut on)
        e = (cs[i + win] - cs[i]) / win
        q = int(win * 0.4)
        rise = (cs[i + q + win // 5] - cs[i + q]) / max(1, win // 5) - (cs[i + q] - cs[i]) / max(1, q)
        score = e + 0.5 * max(0.0, rise)
        if score > best:
            best, best_t = score, b
    return float(best_t)


def find_drop(m: dict, t0: float, dur: float) -> float | None:
    rms = np.array(m["rms"])
    t = np.array(m["t_rms"])
    sel = (t >= t0 + 1.5) & (t <= t0 + dur - 2.0)
    if sel.sum() < 20:
        return None
    r = rms[sel]
    ts = t[sel]
    k = max(3, int(0.5 / (t[1] - t[0])))
    before = np.convolve(r, np.ones(k) / k, mode="same")
    jump = np.roll(before, -k) - np.roll(before, k)
    i = int(np.argmax(jump[k:-k])) + k
    if jump[i] < 0.15 * (r.max() + 1e-6):
        return None
    beats = np.array(m["beats"])
    nb = beats[np.argmin(np.abs(beats - ts[i]))]
    return float(nb - t0)


# ----------------------------------------------------------------------------- 2. plan

def plan_slots(m: dict, t0: float, dur: float, look: dict, drop: float | None) -> list[dict]:
    R = look["rhythm"]
    beats = [b - t0 for b in m["beats"] if t0 - 0.01 <= b <= t0 + dur + 0.01]
    period = 60.0 / m["tempo"] if m["tempo"] > 0 else 0.5
    if len(beats) < 4:  # no clear beat: regular grid
        beats = list(np.arange(0, dur + 1e-6, period))
    if beats[0] > 0.05:
        beats = [0.0] + beats
    bar = 4 * period
    cuts = [0.0]
    i = 0
    while True:
        tnow = cuts[-1]
        in_drop = drop is not None and drop <= tnow < drop + R["drop_bars"] * bar
        nbeats = R["hook_beats"] if tnow < R["hook_s"] else (R["drop_beats"] if in_drop else R["body_beats"])
        # snap to the beat list: advance by nbeats beats (allow half beats via interpolation)
        j = int(np.searchsorted(beats, tnow + 1e-3))
        target_idx = j - 1 + nbeats
        if nbeats < 1:
            nxt = tnow + nbeats * period
        elif target_idx < len(beats):
            nxt = beats[int(target_idx)]
        else:
            nxt = tnow + nbeats * period
        if drop is not None and tnow < drop < nxt - 0.05:
            nxt = drop  # always cut on the drop
        nxt = max(nxt, tnow + R["min_shot_s"])
        if nxt - tnow > R["max_shot_s"]:
            nxt = tnow + R["max_shot_s"]
        if nxt >= dur - R["last_hold_s"] * 0.6:
            break
        cuts.append(round(nxt, 4))
        i += 1
    cuts.append(dur)
    slots = []
    fps = look["fps"]
    # convert to integer frame boundaries so the concat is frame exact
    fb = [frames(c, fps) if c > 0 else 0 for c in cuts]
    for k in range(len(fb) - 1):
        if fb[k + 1] <= fb[k]:
            continue
        slots.append({"i": len(slots), "start_f": fb[k], "frames": fb[k + 1] - fb[k],
                      "t": round(fb[k] / fps, 3), "len": round((fb[k + 1] - fb[k]) / fps, 3),
                      "on_drop": bool(drop is not None and abs(fb[k] / fps - drop) < 0.06),
                      "hook": fb[k] / fps < R["hook_s"]})
    return slots


# ----------------------------------------------------------------------------- 3. pick

def scan_clip(path: Path) -> dict:
    """Low-res scan at 6 fps: sharpness, exposure, motion, internal cuts."""
    import cv2

    s = salib.summary(path)
    dur = float(s.get("duration") or 0)
    v = s["video"][0]
    fps_src = v.get("fps") or 30
    cmd = [salib.FFMPEG, "-hide_banner", "-loglevel", "error", "-i", str(path), "-map", "0:v:0",
           "-vf", "fps=6,scale=96:96:flags=area,format=gray", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 96, 96).astype(np.float32)
    if len(a) == 0:
        return {"path": str(path), "duration": dur, "ok": False}
    sharp = np.array([cv2.Laplacian(f, cv2.CV_32F).var() for f in a])
    bright = a.mean(axis=(1, 2))
    diff = np.concatenate([[0], np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))])
    cut = diff > np.maximum(25, 4 * np.median(diff) + 6)
    w, h = v["width"], v["height"]
    if v.get("rotation") in (90, -90, 270):
        w, h = h, w
    return {"path": str(path), "duration": dur, "fps": fps_src, "w": w, "h": h, "ok": True,
            "sharp": sharp.tolist(), "bright": bright.tolist(), "motion": diff.tolist(), "cut": cut.tolist()}


def window_score(sc: dict, t: float, L: float) -> float:
    i0, i1 = int(t * 6), max(int(t * 6) + 1, int((t + L) * 6))
    sh = np.array(sc["sharp"][i0:i1])
    if len(sh) == 0:
        return -1e9
    br = np.array(sc["bright"][i0:i1])
    mo = np.array(sc["motion"][i0:i1])
    cuts = np.array(sc["cut"][i0 + 1:i1])
    s_sharp = np.log1p(sh).mean() / np.log1p(max(np.median(sc["sharp"]), 1.0) * 2)
    s_exp = -np.mean(np.clip(np.abs(br - 120) - 70, 0, None)) / 30
    s_mot = min(1.0, mo.mean() / 12.0)
    pen_cut = 3.0 * cuts.sum()
    return float(s_sharp + 0.35 * s_mot + s_exp - pen_cut)


def assign(slots: list[dict], scans: list[dict], look: dict, rng: random.Random) -> None:
    order = look["rhythm"].get("order", "file")
    fps = look["fps"]
    usable = [s for s in scans if s["ok"] or s.get("image")]
    if not usable:
        raise SystemExit("no usable clips")
    used: dict[str, list[tuple[float, float]]] = {s["path"]: [] for s in usable}
    n = len(slots)
    if order == "shuffle":
        seq = [usable[k % len(usable)] for k in range(n)]
        rng.shuffle(seq)
    else:
        # story order: walk the clips in file order, slots spread in proportion to clip length
        weights = np.array([max(1.0, s.get("duration", 2.0)) ** 0.5 for s in usable])
        share = np.maximum(1, np.round(weights / weights.sum() * n)).astype(int)
        while share.sum() > n:
            share[np.argmax(share)] -= 1
        while share.sum() < n:
            share[np.argmin(share / weights)] += 1
        seq = [usable[k] for k in range(len(usable)) for _ in range(share[k])]
    for slot, sc in zip(slots, seq):
        speed = 1.0
        ramp = (not sc.get("image") and slot["frames"] / fps >= 0.5
                and rng.random() < look["fx"].get("ramp_prob", 0))
        if look["fx"].get("slowmo_prob", 0) and not sc.get("image") and sc.get("fps", 30) >= 50 \
                and rng.random() < look["fx"]["slowmo_prob"] and not slot["hook"]:
            speed = 0.5
        L_src = slot["frames"] / fps * speed
        if ramp:
            speed = look["fx"].get("ramp_speed", 1.6)  # average speed through the ramp
            L_src = slot["frames"] / fps * speed
            slot["ramp"] = True
        if sc.get("image"):
            slot.update({"clip": sc["path"], "src": 0.0, "speed": 1.0, "image": True})
            continue
        best, best_t = -1e9, 0.0
        dur = sc["duration"]
        for t in np.arange(0.0, max(0.01, dur - L_src - 0.05), 1 / 6):
            overlap = any(not (t + L_src <= a or t >= b) for a, b in used[sc["path"]])
            s = window_score(sc, t, L_src) - (5.0 if overlap else 0.0) + rng.random() * 0.05
            if s > best:
                best, best_t = s, float(t)
        used[sc["path"]].append((best_t, best_t + L_src))
        slot.update({"clip": sc["path"], "src": round(best_t, 3), "speed": speed, "image": False})


def choose_fx(slots: list[dict], look: dict, rng: random.Random) -> None:
    F = look["fx"]
    for k, s in enumerate(slots):
        fx = []
        if s["on_drop"] and F.get("flash_on_drop"):
            fx.append("flash")
        elif F.get("flash_every") and k and k % int(F["flash_every"]) == 0:
            fx.append("flash")
        if k and rng.random() < F.get("zoom_punch_prob", 0):
            fx.append("punch")
        elif F.get("push_in"):
            fx.append("push")
        if rng.random() < F.get("shake_prob", 0) or (s["on_drop"] and F.get("shake_prob", 0) > 0):
            fx.append("shake")
        if k < len(slots) - 1 and rng.random() < F.get("whip_prob", 0):
            fx.append("whip_out")
            slots[k + 1].setdefault("pre_fx", []).append("whip_in")
        if rng.random() < F.get("rgb_split_prob", 0):
            fx.append("rgb")
        if k and not s["on_drop"] and rng.random() < F.get("gap_prob", 0):
            fx.append("gap")  # a few black frames on the beat (strobe gap)
        if k and (rng.random() < F.get("burn_prob", 0) or (s["on_drop"] and F.get("burn_on_drop"))):
            fx.append("burn")  # film-burn / light-leak sweep over the cut (added in finish)
        s["fx"] = fx + s.get("pre_fx", [])
        s.pop("pre_fx", None)


# ----------------------------------------------------------------------------- 4. render

def picture_box(look: dict) -> tuple[int, int]:
    W, H = look["res"]
    if look["format"] == "frame":
        ph = int(round(W / look["frame_aspect"] / 2)) * 2
        return W, min(H, ph)
    return W, H


def seg_filter(slot: dict, look: dict, last: bool, first: bool) -> str:
    W, H = look["res"]
    PW, PH = picture_box(look)
    fps = look["fps"]
    L = slot["frames"] / fps
    F = look["fx"]
    ch = []
    if slot.get("ramp"):
        k = F.get("ramp_k", 0.7)
        Ls = L * slot["speed"]
        ch.append(f"setpts='(T/{slot['speed']} - {k}*{Ls:.4f}*sin(2*PI*T/{Ls:.4f})/(2*PI*{slot['speed']}))/TB'")
    elif slot.get("speed", 1.0) != 1.0:
        ch.append(f"setpts=PTS/{slot['speed']}")
    ch.append(f"fps={fps}")
    zoom_needed = "punch" in slot["fx"] or "push" in slot["fx"] or "shake" in slot["fx"]
    over = 1.08 if "shake" in slot["fx"] else 1.0
    ch.append(f"scale={int(PW * over) // 2 * 2}:{int(PH * over) // 2 * 2}:force_original_aspect_ratio=increase:flags=lanczos")
    ch.append(f"crop={int(PW * over) // 2 * 2}:{int(PH * over) // 2 * 2}")
    if zoom_needed and ("punch" in slot["fx"] or "push" in slot["fx"]):
        a = F.get("zoom_punch", 0.18)
        if "punch" in slot["fx"]:
            z = f"(1+{a}*exp(-t/0.16))"
        else:
            z = f"(1+{F.get('push_in', 0.06)}*t/{L:.3f})"
        ch.append(f"scale=w='2*trunc(iw*{z}/2)':h='2*trunc(ih*{z}/2)':eval=frame:flags=bicubic")
    if "shake" in slot["fx"]:
        A = F.get("shake_px", 18)
        ch.append(f"crop={PW}:{PH}:x='(iw-{PW})/2+{A}*exp(-t/0.35)*sin(2*PI*13*t)':"
                  f"y='(ih-{PH})/2+{A}*exp(-t/0.35)*cos(2*PI*11*t)'")
    else:
        ch.append(f"crop={PW}:{PH}")
    if "whip_in" in slot["fx"]:
        ch.append(f"dblur=angle={F.get('whip_angle', 90)}:radius=60:enable='lt(t,0.1)'")
    if "whip_out" in slot["fx"]:
        ch.append(f"dblur=angle={F.get('whip_angle', 90)}:radius=60:enable='gte(t,{L - 0.1:.3f})'")
    if "rgb" in slot["fx"]:
        ch.append("rgbashift=rh=-10:bh=10:enable='lt(t,0.12)'")
    if "flash" in slot["fx"]:
        ch.append(f"fade=t=in:st=0:d={F.get('flash_dur', 0.12)}:color=white")
    if "gap" in slot["fx"]:
        ch.append(f"drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='lt(t,{F.get('gap_frames', 3) / fps - 0.001:.4f})'")
    if first and look["start"] in ("fade_black", "fade_white"):
        ch.append(f"fade=t=in:st=0:d=0.5:color={'white' if look['start'] == 'fade_white' else 'black'}")
    if last and look["end"] in ("fade_black", "fade_white"):
        d = min(1.0, L * 0.6)
        ch.append(f"fade=t=out:st={L - d:.3f}:d={d:.3f}:color={'white' if look['end'] == 'fade_white' else 'black'}")
    ch.append("format=yuv420p")
    return ",".join(ch)


SEG_ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-g", "30", "-pix_fmt", "yuv420p"]


def ff(args: list[str]) -> None:
    """ffmpeg with one retry: on a low-RAM laptop a spawn can fail transiently."""
    import time
    try:
        salib.ffmpeg(args)
    except subprocess.CalledProcessError:
        time.sleep(2)
        salib.ffmpeg(args)


def render_segments(slots: list[dict], look: dict, work: Path, nvenc: bool) -> list[Path]:
    # every segment uses the same x264 settings so the stream-copy concat is safe (NVENC is used for the master)
    out = []
    fps = look["fps"]
    last_clip = max(k for k, s in enumerate(slots) if not s.get("black") and not s.get("card"))
    for k, s in enumerate(slots):
        dst = work / f"seg_{k:03d}.mp4"
        if s.get("black"):  # end-card tail on black
            W, H = look["res"]
            PW, PH = picture_box(look)
            ff(["-f", "lavfi", "-i", f"color=black:s={PW}x{PH}:r={fps}", "-frames:v", str(s["frames"]),
                "-r", str(fps), *SEG_ENC, str(dst)])
            out.append(dst)
            continue
        if s.get("card"):  # stat/title card on a generated background
            PW, PH = picture_box(look)
            L = s["frames"] / fps
            bg = look.get("card_bg", "ember")
            if bg == "ember":
                fcx = (f"gradients=s={PW}x{PH}:r={fps}:d={L + 0.5:.3f}:c0=0x8a2a0a:c1=0x3a0805:c2=0x0a0202:nb_colors=3:"
                       f"x0={PW // 2}:y0={int(PH * 0.9)}:x1={PW // 2}:y1={int(PH * 0.15)}:type=radial:speed=0.01,format=gbrp[bg];"
                       f"[0:v]format=gbrp,scale={PW}:-2,crop={PW}:{PH}:0:'(ih-oh)*(1-t/8)'[sp];"
                       f"[bg][sp]blend=all_mode=screen,fade=t=in:st=0:d=0.15,format=yuv420p[v]")
                ff(["-loop", "1", "-framerate", str(fps), "-i", str(salib.ROOT / "assets" / "fx" / "sparks.png"),
                    "-filter_complex", fcx, "-map", "[v]", "-frames:v", str(s["frames"]), "-r", str(fps), *SEG_ENC, str(dst)])
            else:
                ff(["-f", "lavfi", "-i", f"color=black:s={PW}x{PH}:r={fps}", "-frames:v", str(s["frames"]),
                    "-r", str(fps), *SEG_ENC, str(dst)])
            out.append(dst)
            continue
        vf = seg_filter(s, look, last=k == last_clip, first=k == 0)
        if s.get("image"):
            inp = ["-loop", "1", "-framerate", str(fps), "-i", s["clip"]]
            if "punch" not in s["fx"] and "push" not in s["fx"]:
                # stills always get a gentle push so they never look frozen
                s["fx"].append("push")
                look_p = deep_merge(look, {"fx": {"push_in": look["fx"].get("push_in") or 0.06}})
                vf = seg_filter(s, look_p, last=k == last_clip, first=k == 0)
        else:
            inp = ["-ss", f"{s['src']:.3f}", "-i", s["clip"]]
        ff(inp + ["-vf", vf, "-frames:v", str(s["frames"]), "-an", "-r", str(fps), *SEG_ENC, str(dst)])
        out.append(dst)
    return out


# ----------------------------------------------------------------------------- 5. finish

def ass_colour(hex6: str, alpha: str = "00") -> str:
    hex6 = hex6.lstrip("#")
    r, g, b = hex6[0:2], hex6[2:4], hex6[4:6]
    return f"&H{alpha}{b}{g}{r}".upper()


def ass_style(name: str, st: dict, W: int, H: int) -> str:
    return (f"Style: {name},{st['font']},{st['size']},{ass_colour(st['colour'])},&H000000FF,"
            f"{ass_colour(st.get('outline_colour', '000000'))},{ass_colour(st.get('back_colour', '000000'), st.get('back_alpha', '80'))},"
            f"{-1 if st.get('bold', True) else 0},{-1 if st.get('italic') else 0},0,0,100,100,{st.get('spacing', 0)},0,"
            f"{3 if st.get('box') else 1},{st.get('outline', 0)},{st.get('shadow', 0)},5,40,40,0,1")


def anim_tags(anim: str, dur_ms: int) -> str:
    if anim == "pop":
        return r"{\fscx60\fscy60\alpha&HFF&\t(0,120,\fscx112\fscy112\alpha&H00&)\t(120,220,\fscx100\fscy100)\fad(0,250)}"
    if anim == "slam":
        return r"{\fscx180\fscy180\alpha&HFF&\t(0,140,\fscx100\fscy100\alpha&H00&)\fad(0,200)}"
    if anim == "rise":
        return r"{\fad(250,250)}"  # combined with \move in the event
    if anim == "track":
        return r"{\fsp30\fad(300,300)\t(0," + str(dur_ms) + r",\fsp4)}"
    return r"{\fad(300,300)}"


def write_ass(path: Path, look: dict, dur: float, title: str | None, subtitle: str | None, end: str | None,
              texts: list[dict] | None, intro: str | None = None, intro_s: float = 0.0) -> None:
    W, H = look["res"]
    T = look["text"]
    lines = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2",
             "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
             "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
             "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
             "MarginR, MarginV, Encoding"]
    for name in T:
        lines.append(ass_style(name, T[name], W, H))
    lines += ["", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]

    def ev(style: str, t0: float, t1: float, text: str, st: dict):
        if st.get("uppercase"):
            text = text.upper()
        x, y = int(W * st.get("x", 0.5)), int(H * st.get("y", 0.5))
        tags = anim_tags(st.get("anim", "fade"), int((t1 - t0) * 1000))
        if salib.has_tamil(text) and st.get("tamil_font"):
            text = rf"{{\fn{st['tamil_font']}}}" + text
        text = text.replace("\\n", r"\N").replace("\n", r"\N")
        a, b = salib.ts(t0, '.')[:-1], salib.ts(t1, '.')[:-1]

        def pos_at(dx: int, dy: int) -> str:
            if st.get("anim") == "rise":
                return rf"{{\move({x + dx},{y + dy + 60},{x + dx},{y + dy},0,300)}}"
            return rf"{{\pos({x + dx},{y + dy})}}"

        # retro stacked shadow: offset copies in the stack colours, deepest first
        stack = st.get("stack") or []
        step = st.get("stack_step", 6)
        for n, col in reversed(list(enumerate(stack, 1))):
            lines.append(f"Dialogue: 0,{a},{b},{style},,0,0,0,,{pos_at(n * step, n * step)}{tags}"
                         rf"{{\1c{ass_colour(col)}\3c{ass_colour(col)}\bord{st.get('outline', 0)}\shad0}}{text}")
        # neon glow: a blurred wide outline in the glow colour under the text
        glow = st.get("glow")
        if glow:
            lines.append(f"Dialogue: 0,{a},{b},{style},,0,0,0,,{pos_at(0, 0)}{tags}"
                         rf"{{\1c{ass_colour(glow)}\3c{ass_colour(glow)}\bord{st.get('glow_size', 10)}"
                         rf"\blur{st.get('glow_size', 10) * 2}\shad0}}{text}")
            lines.append(f"Dialogue: 1,{a},{b},{style},,0,0,0,,{pos_at(0, 0)}{tags}"
                         rf"{{\3c{ass_colour(glow)}\bord2\blur3\shad0}}{text}")
            return
        lines.append(f"Dialogue: 2,{a},{b},{style},,0,0,0,,{pos_at(0, 0)}{tags}{text}")

    if intro and intro_s:
        ev("intro", 0.0, intro_s, intro, T["intro"])
    if intro_s and T["title"].get("start", 0.0) < intro_s:
        T["title"]["start"] = intro_s
    if title:
        st = T["title"]
        t0 = st.get("start", 0.0)
        ev("title", t0, min(dur, t0 + st.get("dur", 2.2)), title, st)
    if subtitle:
        st = T["subtitle"]
        t0 = T["title"].get("start", 0.0) + 0.25
        ev("subtitle", t0, min(dur, T["title"].get("start", 0.0) + T["title"].get("dur", 2.2)), subtitle, st)
    if end:
        st = T["end"]
        ev("end", max(0.0, dur - st.get("dur", 2.0)), dur, end, st)
    for item in texts or []:
        name = item.get("style", "subtitle")
        name = name if name in T else "subtitle"
        st = deep_merge(T[name], item.get("override", {}))
        ev(name, item["t"], item["t"] + item.get("dur", 1.5), item["text"], st)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")


def grade_chain(look: dict) -> list[str]:
    G = look["grade"]
    ch = []
    if any(abs(G.get(k, d) - d) > 1e-3 for k, d in (("contrast", 1), ("brightness", 0), ("saturation", 1), ("gamma", 1))):
        ch.append(f"eq=contrast={G['contrast']}:brightness={G['brightness']}:saturation={G['saturation']}:gamma={G['gamma']}")
    w, to = G.get("warmth", 0.0), G.get("teal_orange", 0.0)
    if abs(w) > 1e-3 or abs(to) > 1e-3:
        ch.append(f"colorbalance=rs={-to * 0.6 + w * 0.3:.3f}:bs={to * 0.6 - w * 0.3:.3f}:"
                  f"rm={w * 0.5:.3f}:bm={-w * 0.5:.3f}:rh={to * 0.4 + w * 0.3:.3f}:bh={-to * 0.4 - w * 0.3:.3f}")
    m, hr = G.get("matte", 0.0), G.get("highlight_roll", 0.0)
    if m > 1e-3 or hr > 1e-3:
        ch.append(f"curves=all='0/{m:.3f} 0.5/{0.5 + m / 4:.3f} 1/{1 - hr:.3f}'")
    return ch


def burn_layer(fc: list[str], times: list[float], PW: int, PH: int, fps: int, dur: float, rng: random.Random) -> str:
    """Black layer with short orange/amber film-burn sweeps centred on the given cut times (for screen blend)."""
    fc.append(f"color=black:s={PW}x{PH}:r={fps}:d={dur:.3f},format=gbrp[kb0]")
    cur = "[kb0]"
    palettes = [("0xffb000", "0xff4d00", "0xfff0b0"), ("0xff7a00", "0xffd060", "0xff2a50"),
                ("0xffc840", "0xff6a00", "0xfff8e0")]
    for i, t in enumerate(times):
        c0, c1, c2 = palettes[i % len(palettes)]
        x0, y0 = rng.randint(0, PW), rng.randint(0, PH // 2)
        x1, y1 = rng.randint(0, PW), rng.randint(PH // 2, PH)
        st = max(0.0, t - 0.22)
        fc.append(f"gradients=s={PW}x{PH}:r={fps}:d=0.75:c0={c0}:c1={c1}:c2={c2}:c3=0x000000:nb_colors=4:"
                  f"x0={x0}:y0={y0}:x1={x1}:y1={y1}:speed=0.06:type=radial,format=gbrp,noise=alls=18:allf=t,"
                  f"fade=t=in:st=0:d=0.22,fade=t=out:st=0.28:d=0.47,setpts=PTS+{st:.3f}/TB[bn{i}]")
        fc.append(f"{cur}[bn{i}]overlay=eof_action=pass:format=gbrp[kb{i + 1}]")
        cur = f"[kb{i + 1}]"
    return cur


def finish(concat: Path, look: dict, music: Path | None, m_start: float, dur: float, ass: Path,
           out: Path, nvenc: bool, clip_audio: Path | None, burn_times: list[float] | None = None,
           seed: int = 7) -> None:
    W, H = look["res"]
    PW, PH = picture_box(look)
    F = look["fx"]
    fps = look["fps"]
    vchain = grade_chain(look)
    if F.get("vignette"):
        vchain.append(f"vignette=angle={0.3 + 0.5 * F['vignette']:.3f}")
    if F.get("grain"):
        vchain.append(f"noise=alls={int(F['grain'])}:allf=t")
    fc = []
    vin = "[0:v]"
    fc.append(f"{vin}{','.join(vchain) if vchain else 'null'}[g]")
    last = "[g]"
    if F.get("light_leak") or burn_times or F.get("glow"):
        fc.append(f"{last}format=gbrp[gr]")
        last = "[gr]"
    if F.get("glow"):
        fc.append(f"{last}split[ga][gb0];[gb0]scale=iw/4:ih/4,gblur=sigma=12,scale={PW}:{PH}[gbl];"
                  f"[ga][gbl]blend=all_mode=screen:all_opacity={F['glow']:.2f}[glo]")
        last = "[glo]"
    if F.get("light_leak"):
        fc.append(f"gradients=s={PW}x{PH}:r={fps}:d={dur:.3f}:c0=0xff8a3d:c1=0xffd36b:c2=0xff4f7a:c3=0x000000:"
                  f"nb_colors=4:speed=0.012:type=radial,format=gbrp[lk]")
        fc.append(f"{last}[lk]blend=all_mode=screen:all_opacity={F['light_leak']:.2f}[gl]")
        last = "[gl]"
    if burn_times:
        layer = burn_layer(fc, burn_times, PW, PH, fps, dur, random.Random(seed))
        fc.append(f"{last}{layer}blend=all_mode=screen:all_opacity={F.get('burn_strength', 0.9):.2f}[gb]")
        last = "[gb]"
    if F.get("light_leak") or burn_times or F.get("glow"):
        fc.append(f"{last}format=yuv420p[gy]")
        last = "[gy]"
    if look["format"] == "frame" and (PW, PH) != (W, H):
        if F.get("blur_bg"):
            fc.append(f"{last}split[a][b];[b]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                      f"gblur=sigma=40,eq=brightness=-0.25[bg];[bg][a]overlay=(W-w)/2:(H-h)/2[fr]")
        else:
            fc.append(f"{last}pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black[fr]")
        last = "[fr]"
    if look["format"] == "letterbox":
        bar = max(0, int(round(H * look.get("letterbox_bar", 0.12))))
        fc.append(f"{last}drawbox=x=0:y=0:w=iw:h={bar}:color=black:t=fill,drawbox=x=0:y=ih-{bar}:w=iw:h={bar}:color=black:t=fill[lb]")
        last = "[lb]"
    fc.append(f"{last}subtitles={salib.filter_path(ass)}:fontsdir={salib.filter_path(salib.FONTS)}[v]")

    inputs = ["-i", str(concat)]
    A = look["audio"]
    amap = []
    if music:
        # Render the music window to WAV first. Seeking a compressed input inside the big video graph can starve
        # the audio part-way (MP3 packets stop, the mux reports a short track and -shortest cuts the picture).
        fo = A.get("fade_out_s", 1.2)
        fi = A.get("fade_in_s", 0.0)
        af = f"aresample=48000,atrim=0:{dur:.3f},asetpts=N/SR/TB"
        if fi > 0:
            af += f",afade=t=in:st=0:d={fi}"
        if fo > 0:
            af += f",afade=t=out:st={max(0.0, dur - fo):.3f}:d={fo}"
        af += ",apad,atrim=0:" + f"{dur:.3f}" + ",aformat=sample_fmts=s16:channel_layouts=stereo"
        wav = out.with_name(out.stem + ".music.wav")
        salib.ffmpeg(["-ss", f"{m_start:.3f}", "-t", f"{dur + 0.2:.3f}", "-i", str(music), "-vn", "-af", af,
                      "-c:a", "pcm_s16le", str(wav)])
        inputs += ["-i", str(wav)]
        amap = ["-map", "1:a"]
    tmp = out.with_name(out.stem + ".premaster.mp4")
    enc = (["-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-profile:v", "high"]
           if nvenc else ["-c:v", "libx264", "-preset", "medium", "-crf", "18"])
    script = out.with_name(out.stem + ".filter.txt")
    script.write_text(";\n".join(fc), encoding="utf-8")
    salib.ffmpeg(inputs + ["-/filter_complex", str(script), "-map", "[v]", *amap, "-r", str(fps), *enc,
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                           "-t", f"{dur:.3f}", "-movflags", "+faststart", str(tmp)])
    if music:
        import loudness

        loudness.normalize(str(tmp), str(out), A.get("lufs", -14.0), A.get("tp", -1.0))
        tmp.unlink(missing_ok=True)
        out.with_name(out.stem + ".music.wav").unlink(missing_ok=True)
    else:
        shutil.move(tmp, out)


# ----------------------------------------------------------------------------- main

def gather(inputs: list[str]) -> list[Path]:
    files = []
    for i in inputs:
        p = Path(i)
        if p.is_dir():
            files += sorted(q for q in p.iterdir() if q.suffix.lower() in VIDEO_EXT | IMAGE_EXT)
        elif p.exists():
            files.append(p)
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clips", nargs="+")
    ap.add_argument("--music")
    ap.add_argument("--music-start", type=float, default=None)
    ap.add_argument("--duration", type=float, default=None, help="seconds (default: the look's typical length)")
    ap.add_argument("--preset", default=str(DEFAULT_PRESET))
    ap.add_argument("--look", default=None)
    ap.add_argument("--set", action="append", default=[], help="override a look value, e.g. grade.saturation=1.2")
    ap.add_argument("--title")
    ap.add_argument("--subtitle")
    ap.add_argument("--end", help="end card text, e.g. '@handle' or 'Happy Birthday'")
    ap.add_argument("--card", action="append", help="stat/title card AT=TEXT, e.g. '6=319\nSCHOOLS' (repeatable)")
    ap.add_argument("--intro", help="intro card on black before the first shot, e.g. 'E-Cell presents' (\n for a new line)")
    ap.add_argument("--texts", help="JSON file: [{t, dur, text, style}] extra timed text")
    ap.add_argument("--out")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--no-nvenc", action="store_true")
    ap.add_argument("--keep-work", action="store_true")
    ap.add_argument("--list-looks", action="store_true")
    a = ap.parse_args()
    salib.setup_env()

    if a.list_looks:
        p = salib.load_json(a.preset)
        for k, v in p.get("looks", {}).items():
            print(f"{k:22s} {v.get('_about', '')}")
        return
    if not (a.clips and a.out):
        ap.error("--clips and --out are required")

    look, look_name = load_look(Path(a.preset), a.look)
    look = apply_set(look, a.set)
    rng = random.Random(a.seed)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    work = out.with_name(out.stem + "_work")
    work.mkdir(exist_ok=True)
    dur = a.duration or look.get("duration_s", 20.0)
    nvenc = not a.no_nvenc

    files = gather(a.clips)
    if not files:
        raise SystemExit("no clips found")
    print(f"look: {look_name} | {len(files)} clips | {dur:.1f}s")
    scans = []
    for f in files:
        if f.suffix.lower() in IMAGE_EXT:
            scans.append({"path": str(f), "image": True, "ok": True, "duration": 3.0})
        else:
            scans.append(scan_clip(f))

    music = Path(a.music) if a.music else None
    if music:
        m = analyse_music(music)
        t0 = pick_music_window(m, dur, a.music_start)
        dur = min(dur, m["duration"] - t0)
        drop = find_drop(m, t0, dur)
    else:
        m = {"tempo": 120.0, "beats": list(np.arange(0, dur + 1, 0.5)), "duration": dur}
        t0, drop = 0.0, None
    tail = float(look.get("end_card_s", 0.0)) if a.end else 0.0
    if music and tail:
        dur = min(dur, m["duration"] - t0 - tail)
    fps = look["fps"]
    intro = float(look.get("intro_card_s", 1.6)) if a.intro else 0.0
    if intro:  # intro card on black, ending on a beat
        rel = [b - t0 for b in m["beats"] if b - t0 >= intro * 0.75]
        if rel:
            intro = rel[0]
        intro_f = frames(intro, fps)
        intro = intro_f / fps
        d_rel = drop - intro if drop is not None and drop > intro + 0.3 else None
        slots = plan_slots(m, t0 + intro, dur - intro, look, d_rel)
        for s in slots:
            s["start_f"] += intro_f
            s["t"] = round(s["start_f"] / fps, 3)
    else:
        slots = plan_slots(m, t0, dur, look, drop)
    assign(slots, scans, look, rng)
    choose_fx(slots, look, rng)
    cards = []
    for c in a.card or []:
        at, _, txt = c.partition("=")
        cards.append((float(at), txt))
    for at, txt in cards:
        cand = [k for k, s in enumerate(slots) if not s.get("card")]
        if not cand:
            break
        k = min(cand, key=lambda j: abs(slots[j]["t"] - at))
        need = frames(look.get("card_min_s", 1.4), fps)
        while slots[k]["frames"] < need and k + 1 < len(slots) and not slots[k + 1].get("card"):
            slots[k]["frames"] += slots.pop(k + 1)["frames"]
        slots[k].update({"card": txt, "fx": [], "len": round(slots[k]["frames"] / fps, 3)})
    if intro:
        slots.insert(0, {"i": -1, "black": True, "frames": intro_f, "fx": [], "t": 0.0, "len": intro})
    if tail:
        slots.append({"i": len(slots), "black": True, "frames": frames(tail, fps), "fx": [],
                      "t": round(sum(s["frames"] for s in slots) / fps, 3), "len": tail})
    texts = salib.load_json(a.texts) if a.texts else []
    t_acc = 0
    for s in slots:  # card text goes on the card's own time
        if s.get("card"):
            texts.append({"t": t_acc / fps + 0.05, "dur": s["frames"] / fps - 0.1, "text": s["card"], "style": "card"})
        t_acc += s["frames"]
    plan = {"look": look_name, "look_values": look, "music": str(music) if music else None, "music_start": t0,
            "tempo": m["tempo"], "drop_at": drop, "duration": dur, "slots": slots}
    salib.save_json(out.with_suffix(".plan.json"), plan)
    print(f"tempo {m['tempo']:.1f} bpm | music from {t0:.2f}s | drop at {drop} | {len(slots)} shots")

    segs = render_segments(slots, look, work, nvenc)
    lst = work / "concat.txt"
    lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in segs), encoding="utf-8")
    concat = work / "concat.mp4"
    salib.ffmpeg(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(concat)])
    total = sum(s["frames"] for s in slots) / look["fps"]
    ass = work / "text.ass"
    if tail:
        look["text"]["end"]["dur"] = tail
    write_ass(ass, look, total, a.title, a.subtitle, a.end, texts, a.intro, intro)
    burn_times = [s["t"] for s in slots if "burn" in s.get("fx", [])]
    finish(concat, look, music, t0, total, ass, out, nvenc, None, burn_times, a.seed)
    if not a.keep_work:
        shutil.rmtree(work, ignore_errors=True)
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
