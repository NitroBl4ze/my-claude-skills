"""Mix checkpoint: duck music under speech, place SFX from a cue sheet, master.

Cue sheet (times on the LOCKED/EDITED timeline):
  {"music": {"file": "bed.mp3", "gain_db": -18, "start": 0.0, "fade_in": 0.8, "fade_out": 1.5},
   "sfx": [{"t": 2.40, "file": "whoosh.wav", "gain_db": -8, "purpose": "hook card enters"}]}

Usage:
  python scripts/mix.py captioned.mp4 --cues cues.json --out mixed.mp4 --target instagram
  python scripts/mix.py cut.mp4 --music bed.mp3 --music-db -20 --out mixed.mp4

Ducking uses a sidechain compressor keyed by the voice, so the bed dips under speech
and eases back up between lines. --duck controls depth (higher ratio = deeper dip).
"""
from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

import salib
from loudness import TARGETS, normalize


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("voice", help="video or audio carrying the dialogue")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cues", help="cue sheet JSON (music + sfx)")
    ap.add_argument("--music")
    ap.add_argument("--music-db", type=float, default=-18)
    ap.add_argument("--duck", type=float, default=8, help="sidechain ratio (4 gentle - 20 hard)")
    ap.add_argument("--release-ms", type=float, default=400)
    ap.add_argument("--target", default="instagram", choices=list(TARGETS) + ["none"])
    a = ap.parse_args()

    cues = salib.load_json(a.cues) if a.cues else {}
    music = cues.get("music") or ({"file": a.music, "gain_db": a.music_db} if a.music else None)
    sfx = cues.get("sfx", [])
    info = salib.summary(a.voice)
    dur = info["duration"]
    inputs = ["-i", a.voice]
    graph = ["[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[vo][key]"]
    mix_in = ["[vo]"]
    idx = 1
    if music:
        st, fi, fo = float(music.get("start", 0)), float(music.get("fade_in", 0.8)), float(music.get("fade_out", 1.5))
        inputs += ["-stream_loop", "-1", "-i", music["file"]]
        graph.append(
            f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{max(0.1, dur - st):.3f},asetpts=PTS-STARTPTS,"
            f"volume={music.get('gain_db', a.music_db)}dB,afade=t=in:st=0:d={fi},afade=t=out:st={max(0, dur - st - fo):.3f}:d={fo},"
            f"adelay={int(st * 1000)}:all=1[bed]"
        )
        graph.append(f"[bed][key]sidechaincompress=threshold=0.02:ratio={a.duck}:attack=15:release={a.release_ms}:makeup=1[ducked]")
        mix_in.append("[ducked]")
        idx += 1
    else:
        graph[0] = "[0:a]aresample=48000,aformat=channel_layouts=stereo[vo]"
    for i, c in enumerate(sfx):
        inputs += ["-i", c["file"]]
        ms = int(float(c["t"]) * 1000)
        graph.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={c.get('gain_db', -6)}dB,adelay={ms}:all=1[s{i}]")
        mix_in.append(f"[s{i}]")
        idx += 1
    graph.append("".join(mix_in) + f"amix=inputs={len(mix_in)}:duration=first:normalize=0,alimiter=limit=0.95:level=disabled:latency=1[mix]")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
        fh.write(";\n".join(graph))
        script = fh.name
    raw = str(Path(a.out).with_name(Path(a.out).stem + ".premaster" + Path(a.out).suffix)) if a.target != "none" else a.out
    args = [*inputs, "-/filter_complex", script]
    audio_out = raw.lower().endswith((".wav", ".flac", ".mp3", ".m4a", ".aac"))
    if info["video"] and not audio_out:
        args += ["-map", "0:v", "-map", "[mix]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k"]
    else:
        args += ["-map", "[mix]"]
    salib.ffmpeg(args + ["-t", f"{dur:.3f}", raw])
    Path(script).unlink(missing_ok=True)
    if a.target != "none":
        lufs, tp = TARGETS[a.target]
        normalize(raw, a.out, lufs, tp)
        Path(raw).unlink(missing_ok=True)
    print(f"[mix] {a.out}  music={'yes' if music else 'no'}  sfx={len(sfx)}")


if __name__ == "__main__":
    main()
