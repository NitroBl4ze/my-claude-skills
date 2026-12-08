// IMG_4235 Manglish talk-text edit: the Malayalam dialogue written in Manglish (Malayalam in English letters),
// floating in the free space of each shot (not a bottom subtitle bar). Each word pops in when it is spoken.
// Look: the user's stacked-shadow Shrikhand lyric title (presets/my-style.json, look "aura" lyric) + Apple emoji.
// Base video: public/img4235/base.mp4 (HLG source converted to SDR). Audio is muxed back from the source outside.
import React from "react";
import { AbsoluteFill, Img, OffthreadVideo, interpolate, spring, staticFile, useCurrentFrame } from "remotion";
import APPLE_KEYS from "./apple_keys.json";

export const MT_FPS = 60;
export const MT_DUR = 24.083;

const CREAM = "#FFF3DC";
const STACK = ["#FF8A3D", "#E0408A", "#3A7BD5"];
const ACCENT = "#FFD84D"; // English words (tick / besties) get this colour
const BLUE = "#53BDEB";

const fontFaces = `@font-face { font-family: 'Shrikhand'; src: url('${staticFile("fonts/Shrikhand-Regular.ttf")}'); }
@font-face { font-family: 'Mont'; src: url('${staticFile("fonts/Montserrat.ttf")}'); font-weight: 100 900; }`;

// ---------------------------------------------------------------- Apple emoji
const KEYS = new Set<string>(APPLE_KEYS as string[]);
const ekey = (e: string) => Array.from(e).map((c) => c.codePointAt(0)!).filter((c) => c !== 0xfe0f).map((c) => c.toString(16)).join("-");
const EMOJI_RE = /^\p{Extended_Pictographic}/u;
const Emoji: React.FC<{ e: string; size: number | string; style?: React.CSSProperties }> = ({ e, size, style }) =>
  KEYS.has(ekey(e)) ? (
    <Img src={staticFile(`apple/${ekey(e)}.png`)} style={{ width: size, height: size, display: "inline-block", verticalAlign: "-0.16em", ...style }} />
  ) : (
    <span style={{ fontSize: size, ...style }}>{e}</span>
  );

// ---------------------------------------------------------------- data
// word: [text, time]. "*word" = English word, accent colour. Emoji words render as Apple PNGs.
// \n starts a new line.
type W = [string, number];
type Line = { s: number; e: number; words: W[]; y: number; x?: number; align?: "left" | "center" | "right"; size?: number; rot?: number };

const LINES: Line[] = [
  // shot 0 (mirror selfie) 0.00-2.02
  { s: 0.0, e: 1.86, y: 280, size: 116, rot: -3, words: [["Enikku", 0.02], ["vayya", 0.8], ["\n", 0], ["Reenu", 1.22], ["😩", 1.45]] },
  // shot 1 (check shirt) 2.02-4.58, chat bubble above
  { s: 1.88, e: 4.56, y: 400, size: 96, rot: 2, words: [["*Single", 1.88], ["*tick", 2.66], ["☝️", 2.8]] },
  { s: 3.22, e: 4.56, y: 525, size: 96, rot: -2, words: [["*Double", 3.22], ["*tick", 3.54], ["aayi", 3.9], ["✌️", 4.05]] },
  // shot 2 (wide, chair) 4.58-6.12
  { s: 4.58, e: 6.1, y: 400, size: 104, rot: -2, words: [["*Blue", 5.12], ["*tick", 5.22], ["aayi", 5.54], ["💙", 5.7]] },
  // shot 3 (purple shirt) 6.12-7.80
  { s: 6.12, e: 7.76, y: 1180, size: 98, rot: 2, words: [["Athu", 6.12], ["nokki", 6.3], ["\n", 0], ["kuthirikkan", 6.6], ["📱", 7.1], ["👀", 7.25]] },
  // shot 4 (selfie, eating) 7.80-10.83  - left aligned, clear of the hand
  { s: 7.8, e: 10.8, y: 1010, x: 60, align: "left", size: 90, rot: -2, words: [["Enikku", 7.54], ["vayya", 7.88], ["😮‍💨", 8.05], ["\n", 0], ["Vinu", 8.2], ["allandu,", 8.92], ["\n", 0], ["Vinu", 9.66], ["pole", 10.22], ["🙄", 10.4]] },
  // shot 5 (peach shirt, phone) 10.83-14.33
  { s: 10.83, e: 12.52, y: 285, size: 82, rot: 2, words: [["*besties", 10.83], ["kalichu", 11.04], ["\n", 0], ["purake", 11.46], ["nadakkan", 12.02], ["🚶‍♂️", 12.2]] },
  { s: 12.56, e: 13.84, y: 300, size: 104, rot: -3, words: [["Enikku", 12.56], ["athilla", 13.36], ["❌", 13.55]] },
  // spans the cut to shot 6 (hand on cheek) 14.33-15.77
  { s: 13.86, e: 15.38, y: 290, size: 100, rot: 2, words: [["Ninakkum", 13.86], ["\n", 0], ["kittoola", 14.74], ["🙅‍♂️", 15.0]] },
  // shot 7 (big face close-up, face on the right) 15.77-17.62 - left column only
  { s: 15.42, e: 17.6, y: 285, x: 50, align: "left", size: 88, rot: -3, words: [["Avasanam", 15.42], ["\n", 0], ["nee", 16.2], ["karayum", 16.38], ["\n", 0], ["mone", 16.96], ["😭", 17.1]] },
  // shot 8 (standing in room) 17.62-20.78
  { s: 17.62, e: 20.75, y: 1130, size: 92, rot: 2, words: [["Anubhavam", 17.62], ["kondu", 18.36], ["\n", 0], ["parayunnatha", 18.64], ["💯", 19.3]] },
  // shot 9 (cafeteria) 20.78-24.08
  { s: 20.78, e: 22.04, y: 290, size: 86, rot: -2, words: [["Enthenkilum", 20.78], ["\n", 0], ["parayanundenkil", 21.24], ["🗣️", 21.7]] },
  { s: 22.06, e: 24.1, y: 280, size: 106, rot: 2, words: [["Ippo", 22.06], ["thanne", 22.3], ["\n", 0], ["avalodu", 22.58], ["paray", 23.16], ["\n", 0], ["🫵", 23.4], ["❤️‍🔥", 23.55]] },
];

// big standalone emoji reactions
const POPS: { e: string; s: number; until: number; x: number; y: number; size: number; rot?: number }[] = [
  { e: "💔", s: 1.3, until: 1.98, x: 820, y: 1500, size: 170, rot: 12 },
  { e: "😭", s: 16.96, until: 17.6, x: 90, y: 1150, size: 230, rot: -10 },
  { e: "💌", s: 23.0, until: 24.1, x: 790, y: 760, size: 170, rot: 14 },
];

// ---------------------------------------------------------------- pieces
const sp = (t: number, at: number, damping = 10, stiffness = 190) =>
  spring({ frame: Math.max(0, (t - at) * MT_FPS), fps: MT_FPS, config: { damping, stiffness, mass: 0.55 } });
const out = (t: number, e: number, d = 0.12) => interpolate(t, [e - d, e], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

const stackShadow = (size: number) => {
  const step = Math.max(3, Math.round(size / 21));
  const parts = STACK.map((c, i) => `${(i + 1) * step}px ${(i + 1) * step}px 0 ${c}`);
  return [...parts, `${4 * step}px ${4 * step}px 14px rgba(0,0,0,.45)`, "0 0 3px rgba(0,0,0,.55)"].join(", ");
};

const Word: React.FC<{ w: string; at: number; t: number; size: number }> = ({ w, at, t, size }) => {
  const shown = t >= at;
  const s = sp(t, at);
  const isEmoji = EMOJI_RE.test(w);
  const eng = w.startsWith("*");
  const txt = eng ? w.slice(1) : w;
  const blue = eng && /blue/i.test(txt);
  const style: React.CSSProperties = {
    display: "inline-block",
    margin: `0 ${size * 0.13}px`,
    opacity: shown ? Math.min(1, s * 1.6) : 0,
    transform: `translateY(${(1 - s) * size * 0.35}px) scale(${0.45 + 0.55 * s}) rotate(${(1 - s) * (isEmoji ? -25 : -6)}deg)`,
    transformOrigin: "50% 80%",
  };
  if (isEmoji) return <span style={style}><Emoji e={w} size={size * 1.08} /></span>;
  return <span style={{ ...style, color: blue ? BLUE : eng ? ACCENT : CREAM }}>{txt}</span>;
};

const TextLine: React.FC<{ l: Line; t: number }> = ({ l, t }) => {
  if (t < l.s || t >= l.e) return null;
  const size = l.size ?? 96;
  const align = l.align ?? "center";
  const rows: W[][] = [[]];
  for (const w of l.words) (w[0] === "\n" ? rows.push([]) : rows[rows.length - 1].push(w));
  const enter = sp(t, l.s, 14, 160);
  const breathe = 1 + 0.012 * Math.sin((t - l.s) * 4.2);
  const pos: React.CSSProperties =
    align === "left" ? { left: l.x ?? 60, textAlign: "left" } : align === "right" ? { right: l.x ?? 60, textAlign: "right" } : { left: 30, right: 110, textAlign: "center" };
  return (
    <div style={{ position: "absolute", top: l.y, ...pos, opacity: out(t, l.e),
      transform: `rotate(${(l.rot ?? 0) * enter}deg) scale(${breathe})`, transformOrigin: align === "left" ? "0% 50%" : "50% 50%" }}>
      {rows.map((r, i) => (
        <div key={i} style={{ fontFamily: "Shrikhand", fontSize: size, lineHeight: 1.12, whiteSpace: "nowrap", textShadow: stackShadow(size), letterSpacing: 0.5 }}>
          {r.map(([w, at], j) => <Word key={j} w={w} at={at} t={t} size={size} />)}
        </div>
      ))}
    </div>
  );
};

// WhatsApp-style ticks
const Ticks: React.FC<{ n: 1 | 2; color: string; h: number }> = ({ n, color, h }) => (
  <svg width={h * (n === 2 ? 1.45 : 1.05)} height={h} viewBox={`0 0 ${n === 2 ? 23 : 17} 16`} style={{ verticalAlign: "middle" }}>
    <path d="M1.5 8.5 L5.5 12.5 L14.5 3" stroke={color} strokeWidth={2.4} fill="none" strokeLinecap="round" strokeLinejoin="round" />
    {n === 2 && <path d="M8.5 12.2 L9 12.5 L19.5 3" stroke={color} strokeWidth={2.4} fill="none" strokeLinecap="round" strokeLinejoin="round" />}
  </svg>
);

const ChatBubble: React.FC<{ t: number }> = ({ t }) => {
  const S = 1.88, E = 6.1;
  if (t < S || t >= E) return null;
  const s = sp(t, S, 12, 170);
  const state = t < 3.22 ? 0 : t < 5.12 ? 1 : 2; // single grey -> double grey -> double blue
  const at = [S, 3.22, 5.12][state];
  const tp = sp(t, at, 8, 260);
  return (
    <div style={{ position: "absolute", top: 265, right: 140, opacity: out(t, E), transform: `translateY(${(1 - s) * -160}px) rotate(${2 * s}deg)` }}>
      <div style={{ background: "#D9FDD3", borderRadius: "34px 34px 6px 34px", padding: "22px 30px 16px 34px", boxShadow: "0 14px 34px rgba(0,0,0,.35)",
        fontFamily: "Mont", display: "flex", alignItems: "flex-end", gap: 18 }}>
        <span style={{ fontSize: 66, fontWeight: 700, color: "#111" }}>Hii <Emoji e="🙂" size={68} /></span>
        <span style={{ fontSize: 32, color: "#667781", fontWeight: 600, display: "flex", alignItems: "center", gap: 6, paddingBottom: 4 }}>
          11:11 pm
          <span style={{ display: "inline-block", transform: `scale(${0.6 + 0.4 * tp})` }}>
            <Ticks n={state === 0 ? 1 : 2} color={state === 2 ? BLUE : "#8696A0"} h={46} />
          </span>
        </span>
      </div>
      {state === 2 && (
        <div style={{ position: "absolute", right: -30, top: -60, transform: `scale(${sp(t, 5.2)}) rotate(-12deg)` }}><Emoji e="👀" size={90} /></div>
      )}
    </div>
  );
};

export const ManglishTalk: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / MT_FPS;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <style>{fontFaces}</style>
      <OffthreadVideo src={staticFile("img4235/base.mp4")} muted />
      <ChatBubble t={t} />
      {LINES.map((l, i) => <TextLine key={i} l={l} t={t} />)}
      {POPS.map((p, i) =>
        t >= p.s && t < p.until ? (
          <div key={i} style={{ position: "absolute", left: p.x, top: p.y, opacity: out(t, p.until),
            transform: `scale(${sp(t, p.s, 8, 220)}) rotate(${(p.rot ?? 0) + 4 * Math.sin((t - p.s) * 6)}deg)` }}>
            <Emoji e={p.e} size={p.size} style={{ filter: "drop-shadow(0 10px 18px rgba(0,0,0,.4))" }} />
          </div>
        ) : null,
      )}
    </AbsoluteFill>
  );
};
