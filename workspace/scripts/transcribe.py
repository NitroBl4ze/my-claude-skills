"""Transcribe checkpoint: word-timed transcript with faster-whisper.

Writes, next to --out-dir/<stem>:
  <stem>.words.json   segments + words with start/end/probability (source timecodes)
  <stem>.srt          segment subtitles
  <stem>.txt          readable transcript with [start-end] per segment (line anchors for edit plans)
  <stem>.review.txt   low-confidence words to spot-check (names, Tamil words, code-switches)

Usage:
  python scripts/transcribe.py clip.mp4 --language ta
  python scripts/transcribe.py clip.mp4 --language ta --task translate   # English text from Tamil speech
  python scripts/transcribe.py clip.mp4 --model large-v3-turbo --prompt "Becoming Vignesh, Tanglish, startup"

Model defaults: large-v3 for Tamil or auto-detect (best accuracy for Tamil and code-switching),
large-v3-turbo for English. On the 4 GB RTX 3050 both run in int8_float16; CPU falls back to int8.
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import salib


def decode_16k(media: Path):
    """Decode with this folder's FFmpeg (independent of the PyAV version) to 16 kHz mono float32."""
    import subprocess

    import numpy as np

    p = subprocess.run([salib.FFMPEG, "-v", "error", "-i", str(media), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype=np.float32).copy()


def pick_device(requested: str) -> tuple[str, str]:
    if requested != "auto":
        return requested, ("int8_float16" if requested == "cuda" else "int8")
    try:
        import ctranslate2

        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda", "int8_float16"
    except Exception:
        pass
    return "cpu", "int8"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media")
    ap.add_argument("--language", default=None, help="ta, en, ... (default: auto-detect)")
    ap.add_argument("--task", default="transcribe", choices=["transcribe", "translate"])
    ap.add_argument("--model", default=None, help="tiny|base|small|medium|large-v3|large-v3-turbo|distil-large-v3")
    ap.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--compute-type", default=None)
    ap.add_argument("--prompt", default=None, help="initial prompt: names, brand words, Tanglish spellings")
    ap.add_argument("--no-vad", action="store_true", help="disable Silero VAD filtering")
    ap.add_argument("--beam-size", type=int, default=5)
    ap.add_argument("--review-threshold", type=float, default=0.55)
    ap.add_argument("--out-dir", default=None)
    a = ap.parse_args()

    from faster_whisper import WhisperModel

    media = Path(a.media)
    out_dir = Path(a.out_dir) if a.out_dir else media.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = media.stem + (".en" if a.task == "translate" else "")
    model_name = a.model or ("large-v3-turbo" if a.language == "en" else "large-v3")
    if a.task == "translate" and "turbo" in model_name:
        print("[transcribe] turbo models were not trained to translate; switching to large-v3")
        model_name = "large-v3"
    device, ctype = pick_device(a.device)
    ctype = a.compute_type or ctype
    print(f"[transcribe] model={model_name} device={device} compute={ctype} task={a.task} language={a.language or 'auto'}")

    # Whisper copies the style of its prompt; a short punctuated line keeps capitals and full stops,
    # which caption grouping and readability depend on. --prompt replaces it (add names/brand words there).
    default_prompts = {
        "en": "Hello, and welcome back. Today I'll show you something useful.",
        "ta": "வணக்கம்! இன்னைக்கு ஒரு important விஷயம் பார்க்கலாம். Let's start.",
    }
    prompt = a.prompt if a.prompt is not None else default_prompts.get(a.language or "", default_prompts["en"] if a.task == "translate" else None)
    t0 = time.time()
    audio = decode_16k(media)
    model = WhisperModel(model_name, device=device, compute_type=ctype, download_root=str(salib.MODELS / "whisper"))
    segments, info = model.transcribe(
        audio, language=a.language, task=a.task, beam_size=a.beam_size,
        word_timestamps=True, vad_filter=not a.no_vad, initial_prompt=prompt,
        vad_parameters={"min_silence_duration_ms": 300},
    )
    segs, review = [], []
    for s in segments:
        words = [
            {"start": round(w.start, 3), "end": round(w.end, 3), "word": w.word, "prob": round(w.probability, 3)}
            for w in (s.words or [])
        ]
        segs.append({"id": s.id, "start": round(s.start, 3), "end": round(s.end, 3), "text": s.text.strip(), "words": words})
        for w in words:
            if w["prob"] < a.review_threshold or salib.has_tamil(w["word"]):
                review.append(w)
        print(f"  [{s.start:7.2f} -> {s.end:7.2f}] {s.text.strip()}", flush=True)
    elapsed = time.time() - t0

    data = {
        "source": str(media.resolve()), "model": model_name, "device": device, "task": a.task,
        "language": info.language, "language_probability": round(info.language_probability, 3),
        "duration": round(info.duration, 3), "segments": segs,
    }
    salib.save_json(out_dir / f"{stem}.words.json", data)

    srt = []
    for i, s in enumerate(segs, 1):
        srt += [str(i), f"{salib.ts(s['start'])} --> {salib.ts(s['end'])}", s["text"], ""]
    (out_dir / f"{stem}.srt").write_text("\n".join(srt), encoding="utf-8")

    txt = [f"[{s['start']:.2f}-{s['end']:.2f}] {s['text']}" for s in segs]
    (out_dir / f"{stem}.txt").write_text("\n".join(txt) + "\n", encoding="utf-8")

    rv = [f"Spot-check list for {media.name} (prob < {a.review_threshold}, or Tamil script). Fix names/spellings in the transcript before captioning.", ""]
    rv += [f"{w['start']:8.2f}s  p={w['prob']:.2f}  {w['word'].strip()}" for w in review]
    (out_dir / f"{stem}.review.txt").write_text("\n".join(rv) + "\n", encoding="utf-8")

    n_words = sum(len(s["words"]) for s in segs)
    print(f"[transcribe] language={info.language} ({info.language_probability:.2f}) segments={len(segs)} words={n_words} "
          f"review={len(review)} audio={info.duration:.1f}s took={elapsed:.1f}s")
    print(f"[transcribe] wrote {out_dir / (stem + '.words.json')}")


if __name__ == "__main__":
    main()
