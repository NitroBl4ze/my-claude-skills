"""Graphics and captions checkpoint: word-timed captions bound to the LOCKED cut.

Always caption the edited timeline: run `cut.py remap` first so word times match the cut.

Subcommands:
  build  words.json -> captions.ass (+ .srt)      word groups, active-word highlight, safe margins
  burn   video + captions.ass -> video with captions burned in (fonts from assets/fonts)
  frame  video + captions.ass + time -> PNG of one held frame (phone-size glyph/safe-margin check)

Styles (pick by name, or edit the STYLES table):
  bold      heavy Anton, white with a coloured active word, thick outline (default reel look)
  karaoke   words fill with colour as they are spoken
  wordpop   one word at a time, large
  box       active word wrapped in a thick coloured outline (tag look)
  aura      white Montserrat Bold on a soft dark box, teal active word, centred (learned from your talking reels)
  minimal   clean sentence-case lower third, no highlight

Examples:
  python scripts/captions.py build cut.words.json --out cut.ass --style bold --res 1080x1920
  python scripts/captions.py burn cut.mp4 cut.ass --out captioned.mp4
  python scripts/captions.py frame captioned.mp4 --at 3.2 --out check.png --guides
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import salib

# ASS colours are &HAABBGGRR
STYLES = {
    "bold":    dict(font="Anton", size=92, primary="&H00FFFFFF", active="&H0000D7FF", outline=6, shadow=2, upper=True, words=3, mode="highlight", border=1, back="&H80000000"),
    "karaoke": dict(font="Montserrat", size=78, primary="&H00FFFFFF", active="&H0000D7FF", outline=5, shadow=1, upper=False, words=5, mode="karaoke", border=1, back="&H80000000", bold=True),
    "wordpop": dict(font="Anton", size=150, primary="&H00FFFFFF", active="&H00FFFFFF", outline=8, shadow=3, upper=True, words=1, mode="pop", border=1, back="&H80000000"),
    "box":     dict(font="Montserrat", size=80, primary="&H00FFFFFF", active="&H00000000", outline=4, shadow=0, upper=False, words=3, mode="box", border=1, back="&H80000000", bold=True, boxcolor="&H0000D7FF"),
    # learned from the user's talking reels: white Montserrat Bold, teal active word, soft dark box, centred
    "aura":    dict(font="Montserrat", size=60, primary="&H00FFFFFF", active="&H00C4CF3E", outline=10, shadow=0, upper=False, words=4, mode="highlight", border=3, back="&H00000000", outc="&H70000000", bold=True, bump=False, position="middle"),
    "minimal": dict(font="Noto Sans", size=64, primary="&H00FFFFFF", active="&H00FFFFFF", outline=0, shadow=0, upper=False, words=7, mode="plain", border=3, back="&H96000000"),
}
TAMIL_FONT = "Noto Sans Tamil"
SENTENCE_END = re.compile(r"[.!?…।]$")


def group_words(words: list[dict], max_words: int, max_gap: float = 0.6, max_chars: int = 22) -> list[list[dict]]:
    groups, cur = [], []
    for w in words:
        text = w["word"].strip()
        if not text:
            continue
        chars = sum(len(x["word"].strip()) + 1 for x in cur) + len(text)
        # A jump in SOURCE time means a cut or a removed pause: never let one caption straddle it.
        src_jump = bool(cur) and "src_start" in w and "src_end" in cur[-1] and w["src_start"] - cur[-1]["src_end"] > max_gap
        if cur and (len(cur) >= max_words or w["start"] - cur[-1]["end"] > max_gap or chars > max_chars or src_jump):
            groups.append(cur)
            cur = []
        cur.append(w)
        if SENTENCE_END.search(text):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def ass_time(t: float) -> str:
    cs = int(round(max(0.0, t) * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


def word_text(w: dict, st: dict) -> str:
    t = esc(w["word"].strip())
    if st["upper"] and not salib.has_tamil(t):
        t = t.upper()
    if salib.has_tamil(t):
        t = f"{{\\fn{TAMIL_FONT}}}{t}{{\\fn{st['font']}}}"
    return t


def build(words_json: dict, style: str, res: tuple[int, int], position: str, margin_v: int | None, max_words: int | None) -> tuple[str, str]:
    st = STYLES[style]
    W, H = res
    vertical = H > W
    scale = H / 1920 if vertical else H / 1080
    size = int(st["size"] * scale * (1 if vertical else 0.75))
    # Safe zones: 9:16 platforms put UI over the bottom ~20% and the right ~12%.
    if margin_v is None:
        margin_v = int(H * (0.30 if vertical else 0.08)) if position == "lower" else 0
    align = {"lower": 2, "middle": 5, "upper": 8}[position]
    side = int(W * (0.10 if vertical else 0.05))
    words = [w for s in words_json["segments"] for w in s.get("words", [])]
    groups = group_words(words, max_words or st["words"])
    bold = -1 if st.get("bold") or st["font"] == "Anton" else 0
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{st['font']},{size},{st['primary']},{st['active']},{st.get('outc', '&H00000000')},{st['back']},{bold},0,0,0,100,100,0,0,{st['border']},{st['outline']},{st['shadow']},{align},{side},{side + (int(W * 0.04) if vertical else 0)},{margin_v},1
Style: CapTxt,{st['font']},{size},{st['primary']},{st['active']},&H00000000,&H00000000,{bold},0,0,0,100,100,0,0,1,0,0,{align},{side},{side + (int(W * 0.04) if vertical else 0)},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events, srt = [], []
    for gi, g in enumerate(groups):
        g_start, g_end = g[0]["start"], g[-1]["end"]
        nxt = groups[gi + 1][0]["start"] if gi + 1 < len(groups) else g_end + 0.5
        hold_end = min(nxt, g_end + 0.35)
        srt += [str(gi + 1), f"{salib.ts(g_start)} --> {salib.ts(hold_end)}", " ".join(w["word"].strip() for w in g), ""]
        if st["mode"] == "plain":
            events.append(f"Dialogue: 0,{ass_time(g_start)},{ass_time(hold_end)},Cap,,0,0,0,,{' '.join(word_text(w, st) for w in g)}")
        elif st["mode"] == "karaoke":
            parts = []
            for i, w in enumerate(g):
                end = g[i + 1]["start"] if i + 1 < len(g) else w["end"]
                k = max(1, int(round((end - w["start"]) * 100)))
                parts.append(f"{{\\kf{k}}}{word_text(w, st)}")
            lead = max(0, int(round((g[0]["start"] - g_start) * 100)))
            events.append(f"Dialogue: 0,{ass_time(g_start)},{ass_time(hold_end)},Cap,,0,0,0,,{{\\k{lead}}}" + " ".join(parts))
        elif st["mode"] == "pop":
            for i, w in enumerate(g):
                end = g[i + 1]["start"] if i + 1 < len(g) else hold_end
                events.append(f"Dialogue: 0,{ass_time(w['start'])},{ass_time(end)},Cap,,0,0,0,,"
                              f"{{\\fscx80\\fscy80\\t(0,90,\\fscx100\\fscy100)}}{word_text(w, st)}")
        else:  # highlight / box: one event per active word, whole group visible
            split_box = st["border"] == 3 and st["mode"] == "highlight"
            if split_box:  # one box per line on layer 0 (fill hidden), text on top: no overlapping box seams
                plain = " ".join(word_text(x, st) for x in g)
                events.append(f"Dialogue: 0,{ass_time(g_start)},{ass_time(hold_end)},Cap,,0,0,0,,{{\\1a&HFF&}}{plain}")
            for i, w in enumerate(g):
                start = g_start if i == 0 else w["start"]
                end = g[i + 1]["start"] if i + 1 < len(g) else hold_end
                pieces = []
                for j, x in enumerate(g):
                    t = word_text(x, st)
                    if j == i and st["mode"] == "highlight":
                        bump = "\\fscx108\\fscy108" if st.get("bump", True) else ""
                        t = f"{{\\c{st['active']}{bump}}}{t}{{\\c{st['primary']}\\fscx100\\fscy100}}"
                    elif j == i and st["mode"] == "box":
                        t = f"{{\\3c{st['boxcolor']}\\bord14\\c{st['active']}}}{t}{{\\3c&H00000000&\\bord{st['outline']}\\c{st['primary']}}}"
                    pieces.append(t)
                events.append(f"Dialogue: 1,{ass_time(start)},{ass_time(end)},{'CapTxt' if split_box else 'Cap'},,0,0,0,,{' '.join(pieces)}")
    return header + "\n".join(events) + "\n", "\n".join(srt)


def burn(video: str, ass: str, out: str, crf: int, nvenc: bool):
    vf = f"subtitles={salib.filter_path(ass)}:fontsdir={salib.filter_path(salib.FONTS)}"
    venc = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", str(crf)] if nvenc else ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf)]
    salib.ffmpeg(["-i", video, "-vf", vf, *venc, "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", out])
    print(f"[burn] {out}")


def frame(video: str, at: float, out: str, ass: str | None, guides: bool):
    info = salib.summary(video)
    W, H = info["video"][0]["width"], info["video"][0]["height"]
    vf = []
    if ass:
        vf.append(f"subtitles={salib.filter_path(ass)}:fontsdir={salib.filter_path(salib.FONTS)}")
    if guides:
        if H > W:  # 9:16 platform UI zones: top 14%, bottom 20%, right 12%
            vf += [f"drawbox=x=0:y=0:w=iw:h={int(H * .14)}:color=red@0.25:t=fill",
                   f"drawbox=x=0:y={int(H * .80)}:w=iw:h={int(H * .20)}:color=red@0.25:t=fill",
                   f"drawbox=x={int(W * .88)}:y=0:w={int(W * .12)}:h=ih:color=red@0.25:t=fill"]
        else:
            vf += [f"drawbox=x={int(W * .05)}:y={int(H * .05)}:w={int(W * .9)}:h={int(H * .9)}:color=red@0.6:t=4"]
    args = ["-ss", f"{at:.3f}", "-copyts", "-i", video, "-frames:v", "1"]  # copyts: overlay sees real time
    if vf:
        args += ["-vf", ",".join(vf)]
    salib.ffmpeg(args + [out])
    print(f"[frame] {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("words")
    b.add_argument("--out", required=True)
    b.add_argument("--style", default="bold", choices=list(STYLES))
    b.add_argument("--res", default="1080x1920")
    b.add_argument("--position", default=None, choices=["lower", "middle", "upper"],
                   help="default: the style's own position (aura: middle), else lower")
    b.add_argument("--margin-v", type=int, default=None)
    b.add_argument("--max-words", type=int, default=None)
    u = sub.add_parser("burn")
    u.add_argument("video")
    u.add_argument("ass")
    u.add_argument("--out", required=True)
    u.add_argument("--crf", type=int, default=18)
    u.add_argument("--nvenc", action="store_true")
    f = sub.add_parser("frame")
    f.add_argument("video")
    f.add_argument("--ass", default=None, help="overlay this .ass (when checking before burning)")
    f.add_argument("--at", type=float, required=True)
    f.add_argument("--out", required=True)
    f.add_argument("--guides", action="store_true", help="shade platform UI zones")
    a = ap.parse_args()

    if a.cmd == "build":
        wj = salib.load_json(a.words)
        if wj.get("timeline") != "edited":
            print("[captions] note: words.json is on the SOURCE timeline. If the video was cut, run cut.py remap first.")
        w, h = (int(x) for x in a.res.lower().split("x"))
        pos = a.position or STYLES[a.style].get("position", "lower")
        ass, srt = build(wj, a.style, (w, h), pos, a.margin_v, a.max_words)
        Path(a.out).write_text(ass, encoding="utf-8-sig")
        Path(a.out).with_suffix(".srt").write_text(srt, encoding="utf-8")
        print(f"[captions] style={a.style} -> {a.out} (+ .srt)")
    elif a.cmd == "burn":
        burn(a.video, a.ass, a.out, a.crf, a.nvenc)
    elif a.cmd == "frame":
        frame(a.video, a.at, a.out, a.ass, a.guides)


if __name__ == "__main__":
    main()
