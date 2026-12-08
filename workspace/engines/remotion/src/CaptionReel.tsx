import React from "react";
import {
  AbsoluteFill,
  OffthreadVideo,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export type Word = { start: number; end: number; word: string };
export type CaptionReelProps = {
  title: string;
  accent: string;
  videoSrc: string | null; // file name inside engines/remotion/public, or null for a gradient
  words: Word[];
  wordsPerGroup?: number;
};

const TAMIL = /[஀-௿]/;

export const durationFromWords = (words: Word[], fps: number) =>
  Math.max(fps, Math.ceil(((words.at(-1)?.end ?? 1) + 0.6) * fps));

// Group words into short caption lines; break on sentence ends and after N words.
const groupWords = (words: Word[], n: number): Word[][] => {
  const groups: Word[][] = [];
  let cur: Word[] = [];
  for (const w of words) {
    cur.push(w);
    if (cur.length >= n || /[.!?]$/.test(w.word.trim())) {
      groups.push(cur);
      cur = [];
    }
  }
  if (cur.length) groups.push(cur);
  return groups;
};

const fontFaces = `
@font-face { font-family: 'Anton'; src: url('${staticFile("fonts/Anton-Regular.ttf")}'); }
@font-face { font-family: 'Noto Sans Tamil'; src: url('${staticFile("fonts/NotoSansTamil.ttf")}'); font-weight: 100 900; }
`;

export const CaptionReel: React.FC<CaptionReelProps> = ({ title, accent, videoSrc, words, wordsPerGroup = 3 }) => {
  const frame = useCurrentFrame();
  const { fps, height } = useVideoConfig();
  const t = frame / fps;
  const groups = groupWords(words, wordsPerGroup);
  const active = groups.find((g, i) => t >= g[0].start && t < (groups[i + 1]?.[0].start ?? g.at(-1)!.end + 0.4));
  const titleIn = spring({ frame, fps, config: { damping: 200 } });

  return (
    <AbsoluteFill style={{ background: "linear-gradient(160deg,#1d2b53,#7e2553)" }}>
      <style>{fontFaces}</style>
      {videoSrc ? <OffthreadVideo src={staticFile(videoSrc)} /> : null}
      <div
        style={{
          position: "absolute", top: height * 0.16, width: "100%", textAlign: "center",
          fontFamily: "Anton", fontSize: 64, color: "white", letterSpacing: 2,
          opacity: titleIn, transform: `translateY(${interpolate(titleIn, [0, 1], [-40, 0])}px)`,
        }}
      >
        {title}
      </div>
      {active ? (
        <div
          style={{
            position: "absolute", bottom: height * 0.3, left: "10%", right: "14%", textAlign: "center",
            fontSize: 92, lineHeight: 1.15, color: "white", WebkitTextStroke: "3px black",
            textShadow: "0 6px 0 rgba(0,0,0,0.6)",
          }}
        >
          {active.map((w, i) => {
            const on = t >= w.start && t < w.end + 0.05;
            const pop = spring({ frame: frame - Math.round(w.start * fps), fps, config: { damping: 12, stiffness: 180 } });
            return (
              <span
                key={i}
                style={{
                  display: "inline-block", margin: "0 14px",
                  fontFamily: TAMIL.test(w.word) ? "'Noto Sans Tamil'" : "Anton",
                  fontWeight: TAMIL.test(w.word) ? 800 : 400,
                  color: on ? accent : "white",
                  transform: `scale(${on ? interpolate(pop, [0, 1], [0.85, 1.08]) : 1})`,
                }}
              >
                {TAMIL.test(w.word) ? w.word.trim() : w.word.trim().toUpperCase()}
              </span>
            );
          })}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
