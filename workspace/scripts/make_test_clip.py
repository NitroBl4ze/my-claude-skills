"""Make a synthetic 9:16 talking-head stand-in for validating the pipeline.

Speech comes from Windows' built-in SAPI voice, with deliberate fillers and long pauses,
a steady noise bed (to exercise clean-up) and the SOURCE timecode burned into the
picture (so every cut and remap can be verified by eye).

Usage:
  python scripts/make_test_clip.py --out validation/test_clip.mp4
"""
from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

import salib

SSML = """<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
<s>Here is the one editing habit that doubled my watch time.</s>
<break time="1600ms"/>
<s>Um, uh, let me start again.</s>
<break time="900ms"/>
<s>Cut every pause that does not carry meaning.</s>
<break time="1400ms"/>
<s>Then put the captions exactly on the spoken words, and check every join.</s>
<break time="1200ms"/>
<s>Follow for part two tomorrow.</s>
</speak>"""

PS = r"""
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.Rate = 0
$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(48000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$s.SetOutputToWaveFile($args[0], $fmt)
$s.SpeakSsml([IO.File]::ReadAllText($args[1]))
$s.Dispose()
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(salib.ROOT / "validation" / "test_clip.mp4"))
    ap.add_argument("--noise-db", type=float, default=-42, help="steady pink-noise bed level (dBFS)")
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "s.xml").write_text(SSML, encoding="utf-8")
        (td / "tts.ps1").write_text(PS, encoding="utf-8")
        wav = td / "voice.wav"
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(td / "tts.ps1"), str(wav), str(td / "s.xml")], check=True)
        dur = salib.summary(wav)["duration"] + 0.8
        font = salib.filter_path(salib.FONT_BOLD)
        vf = (
            f"[1:v]format=yuv420p,"
            f"drawbox=x=340:y=560:w=400:h=520:color=0xE0B080@0.9:t=fill,"            # 'head'
            f"drawbox=x=240:y=1080:w=600:h=840:color=0x30406A@0.95:t=fill,"          # 'shoulders'
            f"drawtext=fontfile={font}:text='SOURCE %{{pts\\:hms}}':x=40:y=60:fontsize=54:fontcolor=white:box=1:boxcolor=black@0.55,"
            f"drawtext=fontfile={font}:text='SKILLED ASSISTANT TEST CLIP':x=(w-tw)/2:y=200:fontsize=60:fontcolor=white@0.85[v];"
            f"[0:a]apad=pad_dur=0.8,aformat=channel_layouts=mono[voice];"
            f"anoisesrc=color=pink:amplitude=1:r=48000,volume={a.noise_db}dB,atrim=0:{dur:.3f}[noise];"
            f"[voice][noise]amix=inputs=2:duration=first:normalize=0,aformat=channel_layouts=stereo[a]"
        )
        salib.ffmpeg([
            "-i", str(wav),
            "-f", "lavfi", "-i", f"gradients=s=1080x1920:r=30:c0=0x1d2b53:c1=0x7e2553:speed=0.01:d={dur:.3f}",
            "-filter_complex", vf, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-t", f"{dur:.3f}", "-movflags", "+faststart", str(out),
        ])
    print(f"[test-clip] {out} ({dur:.2f}s, 1080x1920 @ 30 fps, speech + fillers + pauses + noise bed)")


if __name__ == "__main__":
    main()
