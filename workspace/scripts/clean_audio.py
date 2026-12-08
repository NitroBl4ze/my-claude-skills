"""Clean-speech checkpoint: find the noise, pick the lightest fix, compare at matched volume.

Subcommands:
  analyze  media                -> noise floor, speech level, SNR estimate, quietest passage,
                                   loudest line, and a recommended method
  process  media --method M     -> cleaned audio (.wav) and, with --mux, a video with the clean track
           M = afftdn      FFT denoiser for steady hiss/fan/AC noise (fast, lightest)
               demucs      htdemucs vocal isolation when music or busy background competes
               clearvoice  MossFormer2 speech enhancement (ClearerVoice-Studio, separate env)
  compare  original cleaned     -> A/B wav: original excerpt, pause, cleaned excerpt, both at -23 LUFS

Usage:
  python scripts/clean_audio.py analyze raw.mp4
  python scripts/clean_audio.py process raw.mp4 --method afftdn --out clean.wav --mux clean.mp4
  python scripts/clean_audio.py compare raw.mp4 clean.wav --start 12 --dur 8 --out ab.wav
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

import salib

CLEARVOICE_PY = salib.ROOT / "envs" / "clearvoice" / "Scripts" / "python.exe"


def to_wav(src: str, dst: str, sr: int = 48000, mono: bool = False):
    args = ["-i", src, "-vn", "-ar", str(sr)]
    if mono:
        args += ["-ac", "1"]
    salib.ffmpeg(args + ["-c:a", "pcm_s16le", dst], quiet=True)


def analyze(src: str) -> dict:
    with tempfile.TemporaryDirectory() as td:
        wav = str(Path(td) / "a.wav")
        to_wav(src, wav, 16000, mono=True)
        x, sr = sf.read(wav, dtype="float32")
    hop = int(sr * 0.05)
    frames = len(x) // hop
    rms = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(frames)])
    db = 20 * np.log10(rms + 1e-9)
    floor, speech = float(np.percentile(db, 10)), float(np.percentile(db, 95))
    quiet = db <= np.percentile(db, 15)
    var_quiet = float(np.std(db[quiet])) if quiet.any() else 0.0
    # quietest / loudest 1 s windows
    win = 20
    if frames > win:
        smooth = np.convolve(db, np.ones(win) / win, mode="valid")
        qi, li = int(np.argmin(smooth)), int(np.argmax(smooth))
    else:
        qi = li = 0
    snr = speech - floor
    if floor < -65:
        rec = "none - background is already very quiet; skip processing"
    elif var_quiet > 6:
        rec = "demucs - background moves (music, voices, traffic); isolate vocals"
    elif snr < 25:
        rec = "clearvoice - steady but heavy noise; afftdn may sound watery"
    else:
        rec = "afftdn - steady low-level noise; lightest fix keeps consonants"
    return {
        "noise_floor_dbfs": round(floor, 1), "speech_level_dbfs": round(speech, 1), "snr_db": round(snr, 1),
        "background_variability_db": round(var_quiet, 1),
        "quietest_passage_s": round(qi * 0.05, 2), "loudest_line_s": round(li * 0.05, 2),
        "recommendation": rec,
    }


def process(src: str, method: str, out: str, strength: float, mux: str | None):
    out = str(Path(out).with_suffix(".wav"))
    if method == "afftdn":
        a = analyze(src)
        nf = max(-80, min(-20, a["noise_floor_dbfs"] + 3))
        salib.ffmpeg(["-i", src, "-vn", "-af", f"highpass=f=70,afftdn=nr={strength}:nf={nf}:tn=1", "-ar", "48000", out])
    elif method == "demucs":
        with tempfile.TemporaryDirectory() as td:
            wav = str(Path(td) / "in.wav")
            to_wav(src, wav, 44100)
            import torch
            dev = "cuda" if torch.cuda.is_available() else "cpu"
            salib.run([sys.executable, "-m", "demucs", "--two-stems", "vocals", "-n", "htdemucs", "-d", dev,
                       "--segment", "7", "-o", td, wav])
            voc = next(Path(td).rglob("vocals.wav"))
            salib.ffmpeg(["-i", str(voc), "-ar", "48000", out], quiet=True)
    elif method == "clearvoice":
        if not CLEARVOICE_PY.exists():
            sys.exit("ClearerVoice env missing: see README (envs/clearvoice).")
        with tempfile.TemporaryDirectory() as td:
            wav = str(Path(td) / "in.wav")
            to_wav(src, wav, 48000, mono=True)
            code = (
                "import sys, os\n"
                "from clearvoice import ClearVoice\n"
                "cv = ClearVoice(task='speech_enhancement', model_names=['MossFormer2_SE_48K'])\n"
                "o = cv(input_path=sys.argv[1], online_write=False)\n"
                "cv.write(o, output_path=sys.argv[2])\n"
            )
            env = dict(**__import__("os").environ)
            subprocess.run([str(CLEARVOICE_PY), "-c", code, wav, str(Path(td) / "out.wav")], check=True,
                           cwd=str(salib.MODELS / "clearvoice"), env=env)
            salib.ffmpeg(["-i", str(Path(td) / "out.wav"), "-ar", "48000", out], quiet=True)
    print(f"[clean] {method} -> {out}")
    if mux:
        salib.ffmpeg(["-i", src, "-i", out, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", mux])
        print(f"[clean] muxed -> {mux}")


def compare(orig: str, clean: str, start: float, dur: float, out: str):
    norm = "loudnorm=I=-23:TP=-2:LRA=11,aresample=48000,aformat=channel_layouts=stereo"
    graph = (f"[0:a]atrim={start}:{start + dur},asetpts=PTS-STARTPTS,{norm}[a];"
             f"[1:a]atrim={start}:{start + dur},asetpts=PTS-STARTPTS,{norm}[b];"
             f"anullsrc=r=48000:cl=stereo,atrim=0:0.7[g];[a][g][b]concat=n=3:v=0:a=1[o]")
    salib.ffmpeg(["-i", orig, "-i", clean, "-filter_complex", graph, "-map", "[o]", out])
    print(f"[compare] {out}: original {dur}s | 0.7s gap | cleaned {dur}s, both at -23 LUFS")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    an = sub.add_parser("analyze")
    an.add_argument("media")
    pr = sub.add_parser("process")
    pr.add_argument("media")
    pr.add_argument("--method", required=True, choices=["afftdn", "demucs", "clearvoice"])
    pr.add_argument("--out", required=True)
    pr.add_argument("--strength", type=float, default=12, help="afftdn noise reduction in dB")
    pr.add_argument("--mux", default=None, help="also write a video with the cleaned track")
    co = sub.add_parser("compare")
    co.add_argument("original")
    co.add_argument("cleaned")
    co.add_argument("--start", type=float, default=0)
    co.add_argument("--dur", type=float, default=8)
    co.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "analyze":
        for k, v in analyze(a.media).items():
            print(f"{k:28s} {v}")
    elif a.cmd == "process":
        process(a.media, a.method, a.out, a.strength, a.mux)
    else:
        compare(a.original, a.cleaned, a.start, a.dur, a.out)


if __name__ == "__main__":
    main()
