// Zenders reel, meme format (after the user's "Zen-Insta" reference edit):
// hook on the talking head -> coded cartoon meme story -> talking head with keyword captions, emoji pops,
// app phone cards, ✅ chips, a comments UI, a profile tap -> "Follow @z3connect" end card.
// Audio is mixed outside (projects/zenders_meme/mix_audio.py) with the same timeline constants.
import React from "react";
import { AbsoluteFill, Img, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame } from "remotion";
import STORY from "./zenders_story.json";
import APPLE_KEYS from "./apple_keys.json";

export const FPS = 30;
export const HOOK = 3.62; // talk 0..HOOK, then the meme story
// story stretched to fit the Tanglish voice-over (make_vo.py); the animation was designed on STORY.orig
export const M = STORY.new[STORY.new.length - 1]; // talk resumes at HOOK+M with source time HOOK
const warp = (lt: number) => interpolate(lt, STORY.new, STORY.orig, { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
export const TALK_END_SRC = 44.0;
export const END_AT = TALK_END_SRC + M; // 59.0 end card
export const TOTAL = END_AT + 2.8;
const o = (src: number) => src + M; // talk source time -> output time (after the meme)
const F = (sec: number) => Math.round(sec * FPS);

const YEL = "#FFD400";
const fontFaces = `
@font-face { font-family: 'Mont'; src: url('${staticFile("fonts/Montserrat.ttf")}'); font-weight: 100 900; }
@font-face { font-family: 'Bebas'; src: url('${staticFile("fonts/BebasNeue-Regular.ttf")}'); }
@font-face { font-family: 'Shrikhand'; src: url('${staticFile("fonts/Shrikhand-Regular.ttf")}'); }
`;
const EMOJI = "'Segoe UI Emoji','Apple Color Emoji','Noto Color Emoji'";
const z = (p: string) => staticFile(`zenders/${p}`);

// ------------------------------------------------------------------ helpers
const sp = (t: number, at: number, damping = 11, stiffness = 170) =>
  spring({ frame: Math.max(0, (t - at) * FPS), fps: FPS, config: { damping, stiffness, mass: 0.6 } });
const fadeOut = (t: number, end: number, d = 0.15) => interpolate(t, [end - d, end], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
const within = (t: number, a: number, b: number) => t >= a && t < b;

const Pop: React.FC<{ t: number; at: number; until: number; style?: React.CSSProperties; children: React.ReactNode; from?: number }> = ({ t, at, until, style, children, from = 0 }) => {
  if (!within(t, at, until)) return null;
  const s = sp(t, at);
  return <div style={{ position: "absolute", transform: `scale(${from + (1 - from) * s})`, opacity: fadeOut(t, until), ...style }}>{children}</div>;
};

const KEYS = new Set<string>(APPLE_KEYS as string[]);
const ekey = (e: string) => Array.from(e).map((c) => c.codePointAt(0)!).filter((c) => c !== 0xfe0f).map((c) => c.toString(16)).join("-");
const Emoji: React.FC<{ e: string; size: number; style?: React.CSSProperties }> = ({ e, size, style }) =>
  KEYS.has(ekey(e)) ? (
    <Img src={staticFile(`apple/${ekey(e)}.png`)} style={{ width: size, height: size, display: "inline-block", verticalAlign: "middle", ...style }} />
  ) : (
    <span style={{ fontFamily: EMOJI, fontSize: size, lineHeight: 1, ...style }}>{e}</span>
  );
// text with inline Apple emoji
const EMOJI_RE = /(\p{Extended_Pictographic}\uFE0F?(?:\u200D\p{Extended_Pictographic}\uFE0F?)*)/gu;
const Txt: React.FC<{ s: string }> = ({ s }) => (
  <>
    {s.split(EMOJI_RE).map((part, i) =>
      i % 2 === 1 && KEYS.has(ekey(part)) ? (
        <Img key={i} src={staticFile(`apple/${ekey(part)}.png`)} style={{ width: "1.05em", height: "1.05em", verticalAlign: "-0.17em", margin: "0 0.05em" }} />
      ) : (
        <React.Fragment key={i}>{part}</React.Fragment>
      ),
    )}
  </>
);

// yellow banner text like the reference ("NAALAIKKU EXAM!")
const Banner: React.FC<{ t: number; at: number; until: number; text: string; sub?: string; y?: number; size?: number; color?: string }> = ({ t, at, until, text, sub, y = 1380, size = 92, color = YEL }) => {
  if (!within(t, at, until)) return null;
  const s = sp(t, at, 9, 200);
  return (
    <div style={{ position: "absolute", top: y, width: "100%", textAlign: "center", opacity: fadeOut(t, until) }}>
      <div style={{ display: "inline-block", transform: `scale(${0.3 + 0.7 * s}) rotate(${(1 - s) * -6}deg)`, fontFamily: "Mont", fontWeight: 900, fontSize: size, color, letterSpacing: 1, lineHeight: 1.05, padding: "0 40px", whiteSpace: "pre-line",
        textShadow: "0 6px 0 #000, 4px 4px 0 #000, -4px 4px 0 #000, 4px -2px 0 #000, -4px -2px 0 #000, 0 0 30px rgba(0,0,0,.5)" }}><Txt s={text} /></div>
      {sub ? (
        <div style={{ marginTop: 18, opacity: interpolate(t, [at + 0.25, at + 0.45], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }), fontFamily: "Mont", fontWeight: 800, fontSize: 46, color: "#fff",
          textShadow: "3px 3px 0 #000, -3px 3px 0 #000, 3px -2px 0 #000, -3px -2px 0 #000" }}><Txt s={sub} /></div>
      ) : null}
    </div>
  );
};

// ------------------------------------------------------------------ the cartoon guy (flat SVG, like the reference)
type Expr = "love" | "smug" | "shock" | "nervous" | "cry" | "happy";
const Guy: React.FC<{ expr: Expr; t: number; size?: number; style?: React.CSSProperties }> = ({ expr, t, size = 620, style }) => {
  const bob = Math.sin(t * 7) * 5;
  const blink = (t * 1.3) % 3 < 0.08;
  const eyeY = 205;
  const eyes = (() => {
    if (expr === "love") {
      const k = 1 + 0.12 * Math.sin(t * 12);
      const heart = (cx: number) => (
        <path key={cx} transform={`translate(${cx},${eyeY}) scale(${k})`} d="M0 14 C-30 -8 -18 -32 0 -16 C18 -32 30 -8 0 14 Z" fill="#E8344E" stroke="#7a0f20" strokeWidth={3} />
      );
      return [heart(158), heart(242)];
    }
    if (expr === "smug") {
      return [
        <rect key="l" x={118} y={185} width={78} height={44} rx={14} fill="#111" />,
        <rect key="r" x={204} y={185} width={78} height={44} rx={14} fill="#111" />,
        <rect key="b" x={190} y={196} width={20} height={8} fill="#111" />,
        <path key="s" d="M132 196 L150 196" stroke="#fff" strokeWidth={6} strokeLinecap="round" opacity={0.8} />,
        <path key="s2" d="M218 196 L236 196" stroke="#fff" strokeWidth={6} strokeLinecap="round" opacity={0.8} />,
      ];
    }
    if (expr === "cry") {
      const drop = (x: number) => {
        const p = ((t * 2.2 + x) % 1);
        return <ellipse key={`t${x}`} cx={x} cy={225 + p * 90} rx={9} ry={14} fill="#5BC0FF" opacity={1 - p * 0.6} />;
      };
      return [
        <path key="l" d="M135 205 Q158 225 182 205" stroke="#2b1405" strokeWidth={7} fill="none" strokeLinecap="round" />,
        <path key="r" d="M218 205 Q242 225 265 205" stroke="#2b1405" strokeWidth={7} fill="none" strokeLinecap="round" />,
        drop(150), drop(250), drop(158.5), drop(242.5),
      ];
    }
    const r = expr === "shock" ? 34 : 25;
    const pr = expr === "shock" ? 8 : 11;
    const look = expr === "nervous" ? 10 : 0;
    if (blink && expr !== "shock") {
      return [<path key="l" d="M135 207 L182 207" stroke="#2b1405" strokeWidth={7} strokeLinecap="round" />, <path key="r" d="M218 207 L265 207" stroke="#2b1405" strokeWidth={7} strokeLinecap="round" />];
    }
    return [
      <ellipse key="l" cx={158} cy={eyeY} rx={r} ry={r * 1.12} fill="#fff" stroke="#2b1405" strokeWidth={3} />,
      <ellipse key="r" cx={242} cy={eyeY} rx={r} ry={r * 1.12} fill="#fff" stroke="#2b1405" strokeWidth={3} />,
      <circle key="lp" cx={158 + look} cy={eyeY + 3} r={pr} fill="#111" />,
      <circle key="rp" cx={242 + look} cy={eyeY + 3} r={pr} fill="#111" />,
    ];
  })();
  const brows = (() => {
    if (expr === "shock") return <g stroke="#1b1b1b" strokeWidth={9} strokeLinecap="round"><path d="M128 150 Q158 132 186 148" fill="none" /><path d="M214 148 Q242 132 272 150" fill="none" /></g>;
    if (expr === "cry" || expr === "nervous") return <g stroke="#1b1b1b" strokeWidth={9} strokeLinecap="round"><path d="M132 172 L184 160" /><path d="M216 160 L268 172" /></g>;
    if (expr === "smug") return <g stroke="#1b1b1b" strokeWidth={9} strokeLinecap="round"><path d="M126 170 L186 166" /><path d="M214 160 L272 170" /></g>;
    return <g stroke="#1b1b1b" strokeWidth={9} strokeLinecap="round"><path d="M132 166 Q158 154 184 164" fill="none" /><path d="M216 164 Q242 154 268 166" fill="none" /></g>;
  })();
  const mouth = (() => {
    switch (expr) {
      case "shock": return <ellipse cx={200} cy={290} rx={24} ry={32 + Math.sin(t * 20) * 3} fill="#4a0d0d" />;
      case "smug": return <path d="M168 282 Q214 298 246 268" stroke="#4a1a08" strokeWidth={8} fill="none" strokeLinecap="round" />;
      case "nervous": return <path d="M160 288 q10 -10 20 0 t20 0 t20 0 t20 0" stroke="#4a1a08" strokeWidth={7} fill="none" strokeLinecap="round" />;
      case "cry": return <path d={`M160 300 Q200 ${262 + Math.sin(t * 18) * 6} 240 300 Z`} fill="#4a0d0d" stroke="#4a0d0d" strokeWidth={6} strokeLinejoin="round" />;
      default: return <path d="M160 272 Q200 318 240 272 Z" fill="#7a1f1f" stroke="#4a0d0d" strokeWidth={5} strokeLinejoin="round" />;
    }
  })();
  return (
    <svg viewBox="0 0 400 460" width={size} height={size * 1.15} style={{ position: "absolute", transform: `translateY(${bob}px)`, ...style }}>
      <path d="M40 460 Q48 330 200 318 Q352 330 360 460 Z" fill="#5B2A86" />
      <path d="M160 322 L200 372 L240 322 Z" fill="#7B45AD" />
      <rect x={172} y={270} width={56} height={62} fill="#A86A33" />
      <circle cx={95} cy={212} r={22} fill="#B97A3E" />
      <circle cx={305} cy={212} r={22} fill="#B97A3E" />
      <ellipse cx={200} cy={205} rx={106} ry={116} fill="#C68642" />
      {expr === "love" ? <g fill="#ff7a9a" opacity={0.55}><ellipse cx={130} cy={258} rx={20} ry={11} /><ellipse cx={270} cy={258} rx={20} ry={11} /></g> : null}
      <g fill="#1b1b1b">
        <circle cx={118} cy={128} r={44} /><circle cx={160} cy={98} r={50} /><circle cx={212} cy={88} r={52} /><circle cx={262} cy={102} r={48} />
        <circle cx={296} cy={138} r={40} /><circle cx={104} cy={168} r={30} /><circle cx={302} cy={176} r={26} /><circle cx={186} cy={118} r={40} /><circle cx={238} cy={120} r={40} />
      </g>
      {brows}
      {eyes}
      {mouth}
      {expr === "nervous" || expr === "shock" ? <path d={`M312 ${140 + ((t * 40) % 30)} q14 26 0 34 q-14 -8 0 -34 Z`} fill="#7fd3ff" stroke="#2c8fd0" strokeWidth={3} /> : null}
    </svg>
  );
};

// ------------------------------------------------------------------ tile looks (CSS)
const TILE = {
  marble: "linear-gradient(115deg,transparent 46%,rgba(120,120,120,.35) 48%,transparent 52%),linear-gradient(35deg,transparent 60%,rgba(140,140,140,.25) 62%,transparent 66%),linear-gradient(135deg,#fbfbfb,#e7e5e2)",
  gold: "linear-gradient(120deg,transparent 40%,rgba(255,255,255,.55) 45%,transparent 52%),linear-gradient(135deg,#f9e29c,#d4a017 55%,#f7d774)",
  blue: "radial-gradient(circle at 50% 50%,#1e4fa8 28%,transparent 30%) 0 0/50% 50%,radial-gradient(circle at 0 0,#1e4fa8 18%,transparent 20%) 0 0/50% 50%,#f3ead7",
  terra: "linear-gradient(transparent 90%,#7a3a1a 0) 0 0/100% 50%,linear-gradient(90deg,transparent 90%,#7a3a1a 0) 0 0/50% 100%,#c8642f",
  green: "linear-gradient(135deg,#2f7a5a,#1d5a40)",
  grey: "linear-gradient(135deg,#9aa0a6,#6d7378)",
  ugly: "repeating-conic-gradient(#9BE22D 0 25%,#FF4FD8 0 50%) 0 0/160px 160px",
};
const Tile: React.FC<{ bg: string; w: number; style?: React.CSSProperties }> = ({ bg, w, style }) => (
  <div style={{ width: w, height: w, background: bg, borderRadius: 10, boxShadow: "inset 0 0 0 4px rgba(0,0,0,.18), 0 8px 18px rgba(0,0,0,.25)", ...style }} />
);

// room in perspective with a given floor
const Room: React.FC<{ floor: string; wall: string; dim?: number; style?: React.CSSProperties }> = ({ floor, wall, dim = 0, style }) => (
  <div style={{ position: "absolute", inset: 0, overflow: "hidden", ...style }}>
    <div style={{ position: "absolute", inset: 0, background: wall }} />
    <div style={{ position: "absolute", left: "-60%", width: "220%", top: "48%", height: "110%", background: floor, transform: "perspective(900px) rotateX(62deg)", transformOrigin: "50% 0%" }} />
    <div style={{ position: "absolute", left: 0, right: 0, top: "47.5%", height: 14, background: "rgba(0,0,0,.35)" }} />
    {dim ? <div style={{ position: "absolute", inset: 0, background: `rgba(0,0,0,${dim})` }} /> : null}
  </div>
);

// ------------------------------------------------------------------ meme story (local time 0..M)
const MemeStory: React.FC<{ lt: number }> = ({ lt }) => {
  const t = lt;
  // S1 tile shop 0..2.6
  if (t < 2.6) {
    const tiles = [TILE.marble, TILE.blue, TILE.terra, TILE.green, TILE.gold, TILE.grey, TILE.blue, TILE.marble, TILE.terra];
    return (
      <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 30%,#ffe9c4,#e9b97a)" }}>
        <div style={{ position: "absolute", top: 150, width: "100%", textAlign: "center", fontFamily: "Bebas", fontSize: 110, color: "#7a2e10", letterSpacing: 6 }}>
          <Emoji e="🏪" size={96} style={{ verticalAlign: "-0.1em" }} /> TILE SHOP
        </div>
        <div style={{ position: "absolute", top: 300, left: 150, display: "grid", gridTemplateColumns: "repeat(3,230px)", gap: 30, padding: 30, background: "#6b3b1f", borderRadius: 24, boxShadow: "0 20px 40px rgba(0,0,0,.35)" }}>
          {tiles.map((b, i) => {
            const isGold = i === 4;
            const s = isGold ? 1 + 0.08 * Math.sin(t * 9) + 0.12 * sp(t, 0.5) : 1;
            return <Tile key={i} bg={b} w={230} style={{ transform: `scale(${s})`, zIndex: isGold ? 2 : 1, boxShadow: isGold ? `0 0 ${40 + 20 * Math.sin(t * 9)}px #ffd23f, inset 0 0 0 4px rgba(0,0,0,.18)` : undefined }} />;
          })}
        </div>
        {[0, 1, 2, 3].map((k) => (
          <Emoji key={k} e="✨" size={70} style={{ position: "absolute", left: 470 + 140 * Math.cos(k * 1.6 + t * 2), top: 600 + 120 * Math.sin(k * 1.6 + t * 2), opacity: 0.5 + 0.5 * Math.sin(t * 8 + k) }} />
        ))}
        <Guy expr="love" t={t} size={560} style={{ left: 260, top: 1060 }} />
        {[0, 1, 2].map((k) => {
          const p = ((t * 0.9 + k * 0.33) % 1);
          return <Emoji key={`h${k}`} e="💖" size={64} style={{ position: "absolute", left: 230 + k * 280, top: 1150 - p * 300, opacity: 1 - p }} />;
        })}
        <Banner t={t} at={0.15} until={2.6} text="TILE SHOP-LA 😍" sub="indha tile semma azhaga irukke!" y={1640} />
      </AbsoluteFill>
    );
  }
  // S2 bought it 2.6..4.8
  if (t < 4.8) {
    const lt2 = t - 2.6;
    const rise = sp(t, 2.7, 14, 120);
    const amount = Math.round(interpolate(lt2, [0.4, 1.5], [0, 48500], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
    return (
      <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 30%,#d8f3dc,#74c69d)" }}>
        <div style={{ position: "absolute", left: 190, top: 260 + (1 - rise) * 900, width: 700, background: "#fff", borderRadius: 18, padding: "40px 50px", boxShadow: "0 30px 60px rgba(0,0,0,.3)", fontFamily: "Mont", transform: "rotate(-3deg)" }}>
          <div style={{ fontWeight: 900, fontSize: 52, textAlign: "center" }}><Txt s="🧾 BILL" /></div>
          <div style={{ borderTop: "4px dashed #bbb", margin: "20px 0" }} />
          {[["Premium Tiles × 120", "₹36,000"], ["Skirting + Grout", "₹5,500"], ["Labour", "₹7,000"]].map(([a, b]) => (
            <div key={a} style={{ display: "flex", justifyContent: "space-between", fontSize: 34, fontWeight: 600, margin: "10px 0" }}><span>{a}</span><span>{b}</span></div>
          ))}
          <div style={{ borderTop: "4px dashed #bbb", margin: "20px 0" }} />
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 58, fontWeight: 900 }}><span>TOTAL</span><span style={{ color: "#d62828" }}>₹{amount.toLocaleString("en-IN")}</span></div>
        </div>
        <Guy expr="smug" t={t} size={560} style={{ left: 260, top: 1020 }} />
        <Pop t={t} at={3.9} until={4.8} style={{ left: 720, top: 1000 }}><Emoji e="😎" size={130} /></Pop>
        <Banner t={t} at={2.75} until={4.8} text="VAANGIYACHU! ✅" sub="veedu vera level aaga pogudhu 😎" y={1640} />
      </AbsoluteFill>
    );
  }
  // S3 one week later 4.8..6.0
  if (t < 6.0) {
    const n = Math.floor(interpolate(t, [4.9, 5.5], [0, 15], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
    const txt = "1 WEEK LATER...".slice(0, n);
    return (
      <AbsoluteFill style={{ background: "#0d0d0d", alignItems: "center", justifyContent: "center" }}>
        <Emoji e="⏳" size={150} style={{ position: "absolute", top: 640, transform: `rotate(${Math.floor(t * 4) * 180}deg)` }} />
        <div style={{ fontFamily: "Bebas", fontSize: 170, color: "#fff", letterSpacing: 8, textShadow: "6px 6px 0 #7b2ff7" }}>{txt}</div>
      </AbsoluteFill>
    );
  }
  // S4 expectation vs reality 6.0..7.5, then shock 7.5..9.0
  if (t < 7.5) {
    const rev = sp(t, 6.65, 13, 160);
    return (
      <AbsoluteFill style={{ background: "#000" }}>
        <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: 958, overflow: "hidden" }}>
          <Room floor={TILE.gold} wall="linear-gradient(#f6efe4,#e9dcc6)" />
          <Emoji e="🛋️" size={260} style={{ position: "absolute", left: 400, top: 330 }} />
          <div style={{ position: "absolute", top: 60, width: "100%", textAlign: "center", fontFamily: "Mont", fontWeight: 900, fontSize: 84, color: "#fff", textShadow: "4px 4px 0 #000,-4px 4px 0 #000" }}><Txt s="EXPECTATION 😍" /></div>
        </div>
        <div style={{ position: "absolute", left: 0, top: 962, width: 1080, height: 958, overflow: "hidden", transform: `translateY(${(1 - rev) * 958}px)` }}>
          <Room floor={TILE.ugly} wall="linear-gradient(#7a5a2f,#4f3a1c)" dim={0.1} />
          <Emoji e="🪑" size={200} style={{ position: "absolute", left: 440, top: 380, transform: "rotate(12deg)" }} />
          <div style={{ position: "absolute", top: 60, width: "100%", textAlign: "center", fontFamily: "Mont", fontWeight: 900, fontSize: 84, color: YEL, textShadow: "4px 4px 0 #000,-4px 4px 0 #000" }}><Txt s="REALITY 💀" /></div>
        </div>
        <div style={{ position: "absolute", top: 955, height: 10, width: "100%", background: "#fff" }} />
      </AbsoluteFill>
    );
  }
  if (t < 9.0) {
    const k = sp(t, 7.5, 8, 240);
    const shake = t < 8.1 ? Math.sin(t * 90) * 18 * (1 - (t - 7.5) / 0.6) : 0;
    return (
      <AbsoluteFill style={{ transform: `translate(${shake}px,${shake * 0.6}px)` }}>
        <Room floor={TILE.ugly} wall="linear-gradient(#7a5a2f,#4f3a1c)" />
        <div style={{ position: "absolute", inset: 0, background: "radial-gradient(circle,transparent 30%,rgba(0,0,0,.55) 75%)" }} />
        <Guy expr="shock" t={t} size={640 + 160 * k} style={{ left: 540 - (640 + 160 * k) / 2, top: 600 - 120 * k }} />
        <Pop t={t} at={7.7} until={9.0} style={{ left: 60, top: 520 }}><Emoji e="😨" size={150} /></Pop>
        <Pop t={t} at={7.85} until={9.0} style={{ left: 850, top: 470 }}><Emoji e="❗" size={170} /></Pop>
        <Banner t={t} at={7.55} until={9.0} text={"SHOP-LA PAATHA\nMAARI ILLAYE?!"} y={260} size={100} />
      </AbsoluteFill>
    );
  }
  // S5 Amma's message 9.0..11.6
  if (t < 11.6) {
    const drop = sp(t, 9.15, 12, 200);
    const point = t >= 10.55;
    return (
      <AbsoluteFill>
        <Room floor={TILE.ugly} wall="linear-gradient(#7a5a2f,#4f3a1c)" dim={0.35} />
        <div style={{ position: "absolute", left: 60, right: 60, top: 140 + (drop - 1) * 300, background: "rgba(245,245,245,.97)", borderRadius: 38, padding: "28px 34px", display: "flex", gap: 26, alignItems: "center", boxShadow: "0 20px 50px rgba(0,0,0,.45)", fontFamily: "Mont" }}>
          <div style={{ width: 110, height: 110, borderRadius: 28, background: "#25D366", display: "flex", alignItems: "center", justifyContent: "center" }}><Emoji e="💬" size={70} /></div>
          <div style={{ flex: 1 }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 38, fontWeight: 800 }}><span><Txt s="Amma ❤️" /></span><span style={{ fontSize: 30, color: "#888", fontWeight: 600 }}>now</span></div>
            <div style={{ fontSize: 40, fontWeight: 600, marginTop: 6 }}><Txt s="Yaaru da indha tile select pannadhu?! 😡😡" /></div>
          </div>
        </div>
        <Guy expr="nervous" t={t} size={600} style={{ left: 240, top: 820 }} />
        <Pop t={t} at={10.55} until={11.6} style={{ left: 40, top: 980 }}><Emoji e="👉" size={170} /></Pop>
        {point ? null : <Banner t={t} at={9.5} until={10.55} text="AIYOO... 😰" y={1640} />}
        <Banner t={t} at={10.6} until={11.6} text="SHOP OWNER DHAAN 🤡" sub="(naan illa ma...)" y={1620} size={84} />
      </AbsoluteFill>
    );
  }
  // S6 now what 11.6..14.2
  if (t < 14.2) {
    const rows: [string, string, number][] = [["🔨", "UDAIKKANUM", 12.05], ["💸", "THIRUMBA VAANGANUM", 12.6], ["⏳", "TIME UM WASTE", 13.15]];
    return (
      <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 40%,#7d1d2e,#3a0812)" }}>
        <Banner t={t} at={11.65} until={14.2} text="IPPO ENNA PANRADHU? 💀" y={190} size={84} />
        <Guy expr="cry" t={t} size={560} style={{ left: 260, top: 400 }} />
        {rows.map(([e, txt, at], i) => (
          <Pop key={txt} t={t} at={at} until={14.2} style={{ left: 120, top: 1150 + i * 150 }}>
            <div style={{ width: 840, height: 120, background: "#fff", borderRadius: 60, display: "flex", alignItems: "center", padding: "0 34px", gap: 24, fontFamily: "Mont", fontWeight: 900, fontSize: 46, boxShadow: "0 10px 0 rgba(0,0,0,.35)" }}>
              <Emoji e={e} size={60} /><span style={{ flex: 1 }}>{txt}</span><Emoji e="❌" size={56} />
            </div>
          </Pop>
        ))}
      </AbsoluteFill>
    );
  }
  // S7 lead-in 14.2..15.0
  const rot = t * 40;
  return (
    <AbsoluteFill style={{ background: "#160a2e", alignItems: "center", justifyContent: "center" }}>
      <div style={{ position: "absolute", width: 2600, height: 2600, background: "repeating-conic-gradient(rgba(255,212,0,.22) 0 8deg,transparent 8deg 20deg)", transform: `rotate(${rot}deg)` }} />
      <Banner t={t} at={14.22} until={15.0} text={"INDHA SITUATION‑A\nAVOID PANNA... 👇"} y={760} size={96} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ talking head
// zoom keys in output time: [time, scale]
const ZOOMS: [number, number][] = [
  [0, 1.0], [1.04, 1.1], [2.12, 1.0],
  [o(3.62), 1.06], [o(16.44), 1.14], [o(18.12), 1.0], [o(21.96), 1.12], [o(23.4), 1.0], [o(29.52), 1.08], [o(31.44), 1.0],
  [o(34.32), 1.1], [o(36.24), 1.0], [o(41.86), 1.12],
];
const zoomAt = (t: number) => {
  let s = 1, at = 0, prev = 1;
  for (const [k, v] of ZOOMS) if (t >= k) { prev = s; s = v; at = k; }
  const p = sp(t, at, 16, 260);
  return prev + (s - prev) * p;
};
const Talk: React.FC<{ t: number; trim: number }> = ({ t, trim }) => (
  <AbsoluteFill style={{ transform: `scale(${zoomAt(t)})`, transformOrigin: "50% 52%" }}>
    <OffthreadVideo src={z("talk30.mp4")} trimBefore={trim} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
  </AbsoluteFill>
);

// ------------------------------------------------------------------ captions (yellow uppercase keywords)
const CAPS: [number, number, string][] = [
  [0.0, 1.04, "kadaila azhaga irukkura *TILES*"],
  [1.04, 2.12, "unga *VEETUKKU* pottu paatha"],
  [2.12, 3.62, "eppadi irukkunu paakka *AASAPADUREENGALA?* 🤔"],
  [o(3.62), o(4.74), "athukku thaan naanga oru"],
  [o(4.74), o(6.02), "*WEB APPLICATION* ready pannirukkom"],
  [o(6.02), o(6.78), "athu thaan *ZENDERS* ✨"],
  [o(6.78), o(7.92), "*BATHROOM* 🛁"],
  [o(7.92), o(8.4), "*KITCHEN* 🍳"],
  [o(8.4), o(9.3), "*LIVING ROOM* 🛋️"],
  [o(9.3), o(10.42), "entha room-a irundhaalum"],
  [o(10.42), o(11.86), "ungaloda *ROOM SIZE* ketha maari"],
  [o(11.86), o(12.96), "*TILES*, *DESIGNS*,"],
  [o(12.96), o(13.78), "*PATTERNS*,"],
  [o(13.78), o(14.86), "even *FURNITURES* kooda"],
  [o(14.86), o(16.44), "*3D VIEW*-la paakka mudiyum 🔥"],
  [o(16.44), o(18.12), "oruvela neenga *TILE SHOP* vechirundheenganna"],
  [o(18.12), o(20.08), "Zenders-a use panni *3D VIEW*-la"],
  [o(20.08), o(21.96), "unga *CUSTOMER*-kku kooda kaattalaam 🤝"],
  [o(21.96), o(23.4), "design panna *KASHTAMA* irukka? 😵"],
  [o(23.4), o(24.6), "just click *SURPRISE ME* 🎲"],
  [o(24.6), o(25.96), "*1000+ DESIGNS* 🤯"],
  [o(25.96), o(27.16), "and *COST ESTIMATION* oda"],
  [o(27.16), o(29.52), "serthu namma Zenders-ae panni koduthudurom"],
  [o(29.52), o(31.44), "inimel designs-a *IMAGINE* mattum panna vendaam"],
  [o(31.44), o(34.26), "Zenders oda *IMPLEMENT*-ae pannalaam ✅"],
  [o(34.32), o(36.24), "intha application venumnu ninaicheengana"],
  [o(36.24), o(37.4), "*\"TILES\"*-nu comment pannunga 👇"],
  [o(37.4), o(39.56), "*CUSTOMIZED SOFTWARE* & websites"],
  [o(39.56), o(40.4), "venumnu ninaicheengana"],
  [o(40.4), o(41.86), "*Z3 CONNECT*-ku DM pannunga 📩"],
  [o(41.86), o(44.0), "this is Aditya *SIGNING OFF* ✌️"],
];
const Caption: React.FC<{ t: number }> = ({ t }) => {
  const c = CAPS.find(([a, b]) => t >= a && t < b);
  if (!c) return null;
  const s = sp(t, c[0], 12, 260);
  const parts = c[2].split(/(\*[^*]+\*)/).filter(Boolean);
  return (
    <div style={{ position: "absolute", top: 1330, left: 70, right: 70, textAlign: "center", transform: `scale(${0.82 + 0.18 * s})`, fontFamily: "Mont", fontWeight: 800, fontSize: 54, color: "#fff", lineHeight: 1.18,
      textShadow: "0 4px 0 #000, 3px 3px 0 #000, -3px 3px 0 #000, 3px -2px 0 #000, -3px -2px 0 #000, 0 0 18px rgba(0,0,0,.6)" }}>
      {parts.map((p, i) => p.startsWith("*") ? <span key={i} style={{ color: YEL, fontWeight: 900, fontSize: 60 }}><Txt s={p.slice(1, -1)} /></span> : <span key={i}><Txt s={p} /></span>)}
    </div>
  );
};

// ------------------------------------------------------------------ UI overlays for the talk part
type ClipCue = { from: number; to: number; clip: string; ss: number };
const PHONE: ClipCue[] = [
  { from: 4.74, to: 6.02, clip: "home", ss: 1.77 },
  { from: 6.78, to: 7.92, clip: "bathroom3d", ss: 7.36 },
  { from: 7.92, to: 8.4, clip: "estimate", ss: 13.75 },
  { from: 8.4, to: 9.3, clip: "looks", ss: 9.9 },
  { from: 9.3, to: 10.42, clip: "rooms", ss: 0.22 },
  { from: 10.42, to: 11.86, clip: "builder", ss: 5.28 },
  { from: 11.86, to: 12.38, clip: "tiles", ss: 2.6 },
  { from: 12.38, to: 12.96, clip: "looks", ss: 19.19 },
  { from: 12.96, to: 13.78, clip: "pattern", ss: 21.23 },
  { from: 13.78, to: 14.86, clip: "pooja3d", ss: 7.9 },
  { from: 14.86, to: 16.44, clip: "bathroom3d", ss: 9.56 },
  { from: 18.12, to: 20.08, clip: "insta", ss: 5.26 },
  { from: 20.08, to: 21.96, clip: "insta", ss: 17.32 },
  { from: 23.4, to: 24.6, clip: "surprise", ss: 12.29 },
  { from: 24.6, to: 24.94, clip: "surprise", ss: 17.68 },
  { from: 24.94, to: 25.28, clip: "surprise", ss: 20.11 },
  { from: 25.28, to: 25.62, clip: "surprise", ss: 22.52 },
  { from: 25.62, to: 25.96, clip: "surprise", ss: 28.3 },
  { from: 25.96, to: 29.52, clip: "estimate", ss: 14.65 },
  { from: 31.44, to: 34.26, clip: "looks", ss: 22.09 },
];
// contiguous runs of phone cues share one card entrance
const runs = (() => {
  const r: { a: number; b: number }[] = [];
  for (const c of PHONE) {
    const last = r.at(-1);
    if (last && Math.abs(last.b - c.from) < 0.01) last.b = c.to;
    else r.push({ a: c.from, b: c.to });
  }
  return r;
})();

const PhoneCard: React.FC<{ t: number }> = ({ t }) => {
  const run = runs.find((r) => t >= o(r.a) && t < o(r.b));
  if (!run) return null;
  const a = o(run.a), b = o(run.b);
  const inS = sp(t, a, 13, 180);
  const out = interpolate(t, [b - 0.18, b], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  // the 3D VIEW moment: the card grows to the centre
  const big = interpolate(t, [o(14.86), o(15.1)], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) * (t < o(16.44) ? 1 : 0);
  const W = 430 + 170 * big, H = W * 16 / 9;
  const left = interpolate(big, [0, 1], [56, (1080 - W) / 2]);
  const top = interpolate(big, [0, 1], [190, 250]);
  return (
    <div style={{ position: "absolute", left: left - (1 - inS) * 600 - out * 700, top, width: W, height: H, transform: `rotate(${(1 - big) * -3}deg)`, borderRadius: 46, border: "10px solid #111", overflow: "hidden", boxShadow: "0 30px 60px rgba(0,0,0,.55)", background: "#fff" }}>
      {PHONE.filter((c) => c.from >= run.a - 0.01 && c.to <= run.b + 0.01).map((c) => (
        <Sequence key={`${c.clip}${c.from}`} from={F(o(c.from))} durationInFrames={F(o(c.to)) - F(o(c.from))} layout="none">
          <OffthreadVideo src={z(`${c.clip}.mp4`)} trimBefore={F(c.ss)} muted style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover" }} />
        </Sequence>
      ))}
    </div>
  );
};

const CHIPS: { at: number; until: number; e: string; text: string; ok?: boolean; row: number }[] = [
  { at: 6.78, until: 10.42, e: "🛁", text: "Bathroom", row: 0 },
  { at: 7.92, until: 10.42, e: "🍳", text: "Kitchen", row: 1 },
  { at: 8.4, until: 10.42, e: "🛋️", text: "Living room", row: 2 },
  { at: 9.3, until: 10.42, e: "🏠", text: "Any room!", row: 3 },
  { at: 10.42, until: 14.86, e: "📐", text: "Room size", row: 0 },
  { at: 11.86, until: 14.86, e: "🧱", text: "Tiles", row: 1 },
  { at: 12.38, until: 14.86, e: "🎨", text: "Designs", row: 2 },
  { at: 12.96, until: 14.86, e: "🔷", text: "Patterns", row: 3 },
  { at: 13.78, until: 14.86, e: "🪑", text: "Furniture", row: 4 },
  { at: 18.4, until: 21.96, e: "📱", text: "Insta-View", row: 0 },
  { at: 20.3, until: 21.96, e: "🤝", text: "Customer happy", row: 1 },
  { at: 26.3, until: 29.52, e: "📦", text: "Pieces & boxes", row: 0 },
  { at: 27.2, until: 29.52, e: "₹", text: "Total cost", row: 1 },
  { at: 28.2, until: 29.52, e: "🧾", text: "Quote / PDF", row: 2 },
];
const Chips: React.FC<{ t: number }> = ({ t }) => (
  <>
    {CHIPS.map((c) => (
      <Pop key={c.text + c.at} t={t} at={o(c.at)} until={o(c.until)} style={{ left: 530, top: 230 + c.row * 112 }}>
        <div style={{ height: 92, borderRadius: 46, background: "#fff", display: "flex", alignItems: "center", gap: 16, padding: "0 28px 0 16px", fontFamily: "Mont", fontWeight: 900, fontSize: 38, boxShadow: "0 8px 0 rgba(0,0,0,.3)" }}>
          <span style={{ width: 60, height: 60, borderRadius: 30, background: "#22c55e", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontSize: 40 }}>✓</span>
          <Emoji e={c.e} size={40} /> {c.text}
        </div>
      </Pop>
    ))}
  </>
);

const Stamp: React.FC<{ t: number; at: number; until: number; ok: boolean; style?: React.CSSProperties }> = ({ t, at, until, ok, style }) => {
  if (!within(t, at, until)) return null;
  const s = sp(t, at, 9, 260);
  return (
    <div style={{ position: "absolute", transform: `scale(${2.4 - 1.4 * s}) rotate(-14deg)`, opacity: Math.min(1, s * 1.5) * fadeOut(t, until), fontFamily: "Mont", fontWeight: 900, fontSize: 92, color: ok ? "#16a34a" : "#dc2626",
      border: `12px solid ${ok ? "#16a34a" : "#dc2626"}`, borderRadius: 26, padding: "6px 34px", background: "rgba(255,255,255,.88)", ...style }}>{ok ? "✓ DONE" : "✗ NO"}</div>
  );
};

const LogoBurst: React.FC<{ t: number }> = ({ t }) => {
  const a = o(6.02), b = o(6.78);
  if (!within(t, a, b + 0.2)) return null;
  const s = sp(t, a, 10, 200);
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", opacity: fadeOut(t, b + 0.2, 0.2) }}>
      <div style={{ position: "absolute", width: 2600, height: 2600, background: "repeating-conic-gradient(rgba(255,226,120,.35) 0 7deg,transparent 7deg 18deg)", transform: `rotate(${t * 50}deg) scale(${s})` }} />
      <div style={{ transform: `scale(${s})`, background: "#fff", borderRadius: 40, padding: 30, boxShadow: "0 0 80px rgba(255,220,120,.9)" }}>
        <Img src={z("zenders-logo.png")} style={{ width: 760 }} />
      </div>
    </AbsoluteFill>
  );
};

const Dice: React.FC<{ t: number }> = ({ t }) => {
  if (!within(t, o(23.4), o(25.96))) return null;
  const s = sp(t, o(23.4));
  return <Emoji e="🎲" size={190} style={{ position: "absolute", left: 800, top: 230, transform: `scale(${s}) rotate(${(t - o(23.4)) * 540}deg)`, opacity: fadeOut(t, o(25.96)) }} />;
};

const Counter: React.FC<{ t: number }> = ({ t }) => {
  if (!within(t, o(24.6), o(25.96))) return null;
  const n = Math.round(interpolate(t, [o(24.6), o(25.4)], [0, 1000], { extrapolateRight: "clamp" }));
  const s = sp(t, o(24.6), 9, 220);
  return (
    <div style={{ position: "absolute", left: 520, top: 470, transform: `scale(${s}) rotate(-6deg)`, fontFamily: "Mont", fontWeight: 900, fontSize: 150, color: YEL, textShadow: "6px 6px 0 #000,-4px 4px 0 #000,0 0 30px rgba(0,0,0,.5)" }}>
      {n}{n >= 1000 ? "+" : ""}
    </div>
  );
};

const Thought: React.FC<{ t: number }> = ({ t }) => {
  const a = o(29.52), b = o(31.44);
  if (!within(t, a, b)) return null;
  const s = sp(t, a, 12, 160);
  return (
    <div style={{ position: "absolute", left: 520, top: 220, transform: `scale(${s})`, transformOrigin: "0% 100%", opacity: fadeOut(t, b) }}>
      <div style={{ width: 480, height: 360, borderRadius: 200, background: "#fff", boxShadow: "0 10px 30px rgba(0,0,0,.4)", display: "flex", alignItems: "center", justifyContent: "center", overflow: "hidden" }}>
        <div style={{ width: 330, height: 230, borderRadius: 20, overflow: "hidden", filter: "blur(9px)", position: "relative" }}><Room floor={TILE.blue} wall="#e9dcc6" /></div>
        <Emoji e="❓" size={120} style={{ position: "absolute" }} />
      </div>
      <div style={{ position: "absolute", left: 20, top: 360, width: 60, height: 60, borderRadius: 30, background: "#fff" }} />
      <div style={{ position: "absolute", left: -10, top: 430, width: 34, height: 34, borderRadius: 17, background: "#fff" }} />
      <Stamp t={t} at={o(30.6)} until={b} ok={false} style={{ left: 100, top: 110 }} />
    </div>
  );
};

const Comments: React.FC<{ t: number }> = ({ t }) => {
  const a = o(34.32), b = o(37.4);
  if (!within(t, a, b)) return null;
  const up = sp(t, a, 14, 170);
  const rows: [string, string, string, number][] = [
    ["P", "#f472b6", "priya.homes: TILES 🔥", o(34.7)],
    ["K", "#60a5fa", "karthik_builds: TILES pls 🙏", o(35.15)],
    ["S", "#34d399", "shop_owner_cbe: TILES!!! 😍", o(35.6)],
  ];
  const typed = "TILES".slice(0, Math.max(0, Math.floor((t - o(36.24)) / 0.09)));
  const sent = t >= o(36.95);
  return (
    <div style={{ position: "absolute", left: 60, right: 60, top: 150 + (1 - up) * 900, background: "#1c1c1e", borderRadius: 40, padding: "26px 34px 30px", fontFamily: "Mont", color: "#fff", boxShadow: "0 30px 60px rgba(0,0,0,.6)", opacity: fadeOut(t, b) }}>
      <div style={{ width: 90, height: 8, borderRadius: 4, background: "#555", margin: "0 auto 18px" }} />
      <div style={{ textAlign: "center", fontWeight: 800, fontSize: 36, marginBottom: 18 }}>Comments</div>
      {rows.map(([i, col, txt, at]) => t >= at ? (
        <div key={txt} style={{ display: "flex", alignItems: "center", gap: 18, margin: "14px 0", transform: `translateX(${(1 - sp(t, at, 14, 200)) * 60}px)`, opacity: sp(t, at, 14, 200) }}>
          <div style={{ width: 64, height: 64, borderRadius: 32, background: col, display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 900, fontSize: 30 }}>{i}</div>
          <div style={{ fontSize: 34, fontWeight: 600, flex: 1 }}><Txt s={txt} /></div><Emoji e="🤍" size={30} />
        </div>
      ) : null)}
      {sent ? (
        <div style={{ display: "flex", alignItems: "center", gap: 18, margin: "14px 0", opacity: sp(t, o(36.95)) }}>
          <div style={{ width: 64, height: 64, borderRadius: 32, background: YEL, display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 900, fontSize: 30, color: "#000" }}>U</div>
          <div style={{ fontSize: 34, fontWeight: 800, flex: 1 }}><Txt s="you: TILES 🙌" /></div><Emoji e="❤️" size={30} />
        </div>
      ) : null}
      <div style={{ marginTop: 16, display: "flex", alignItems: "center", gap: 16, background: "#2c2c2e", borderRadius: 40, padding: "16px 24px" }}>
        <div style={{ flex: 1, fontSize: 34, fontWeight: 700, color: typed ? "#fff" : "#888" }}>{sent ? "Add a comment..." : typed || "Add a comment..."}{!sent && typed && Math.floor(t * 4) % 2 ? "|" : ""}</div>
        <div style={{ fontSize: 34, fontWeight: 800, color: typed && !sent ? "#3b82f6" : "#555" }}>Post</div>
      </div>
      {sent ? <Emoji e="❤️" size={110} style={{ position: "absolute", right: 60, top: -40 - (t - o(36.95)) * 300, opacity: 1 - (t - o(36.95)) * 2 }} /> : null}
    </div>
  );
};

// profile card + tap (used for "DM Z3Connect" and the end card)
const Profile: React.FC<{ t: number; at: number; tapAt: number; button: "Follow" | "Message"; style?: React.CSSProperties }> = ({ t, at, tapAt, button, style }) => {
  const up = sp(t, at, 14, 170);
  const tapped = t >= tapAt;
  const press = within(t, tapAt - 0.05, tapAt + 0.12) ? 0.92 : 1;
  const handX = interpolate(t, [at + 0.3, tapAt - 0.08], [700, button === "Follow" ? 250 : 640], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const handY = interpolate(t, [at + 0.3, tapAt - 0.08], [700, 470], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const label = button === "Follow" ? (tapped ? "Following ✓" : "Follow") : "Message";
  return (
    <div style={{ position: "absolute", left: 70, right: 70, transform: `translateY(${(1 - up) * 900}px)`, background: "#121212", borderRadius: 40, padding: "36px 40px", fontFamily: "Mont", color: "#fff", boxShadow: "0 30px 60px rgba(0,0,0,.6)", ...style }}>
      <div style={{ display: "flex", alignItems: "center", gap: 30 }}>
        <div style={{ width: 170, height: 170, borderRadius: 85, padding: 6, background: "linear-gradient(45deg,#f9ce34,#ee2a7b,#6228d7)" }}>
          <Img src={z("z3connect.png")} style={{ width: "100%", height: "100%", borderRadius: 85, border: "6px solid #121212" }} />
        </div>
        <div>
          <div style={{ fontSize: 50, fontWeight: 900 }}>z3connect</div>
          <div style={{ fontSize: 32, fontWeight: 600, color: "#bbb", marginTop: 6 }}>Z3Connect</div>
          <div style={{ fontSize: 32, fontWeight: 600, marginTop: 10 }}><Txt s="Custom software & websites 💻🌐" /></div>
        </div>
      </div>
      <div style={{ display: "flex", gap: 20, marginTop: 34 }}>
        <div style={{ flex: 1, height: 92, borderRadius: 18, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 38, fontWeight: 800,
          background: button === "Follow" ? (tapped ? "#363636" : "#0095f6") : "#0095f6", transform: `scale(${button === "Follow" ? press : 1})` }}>{button === "Follow" ? label : "Follow"}</div>
        <div style={{ flex: 1, height: 92, borderRadius: 18, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 38, fontWeight: 800, background: button === "Message" && tapped ? "#555" : "#363636", transform: `scale(${button === "Message" ? press : 1})` }}>Message</div>
      </div>
      <Emoji e="👆" size={130} style={{ position: "absolute", left: handX, top: handY, opacity: t < tapAt + 0.5 ? 1 : 0 }} />
      {tapped && t < tapAt + 0.4 ? <div style={{ position: "absolute", left: handX + 20, top: handY - 30, width: 120, height: 120, borderRadius: 60, border: "8px solid rgba(255,255,255,.8)", transform: `scale(${1 + (t - tapAt) * 3})`, opacity: 1 - (t - tapAt) * 2.5 }} /> : null}
    </div>
  );
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const a = END_AT;
  const s = sp(t, a + 0.1, 10, 180);
  const confetti = t >= a + 1.55;
  return (
    <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 35%,#2a1a5e,#0b0820 70%)" }}>
      <AbsoluteFill style={{ background: TILE.blue, opacity: 0.06 }} />
      <div style={{ position: "absolute", top: 300, width: "100%", display: "flex", justifyContent: "center" }}>
        <div style={{ width: 360, height: 360, borderRadius: 80, background: "#fff", display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${s}) rotate(${(1 - s) * -20}deg)`, boxShadow: "0 0 90px rgba(120,140,255,.6)" }}>
          <Img src={z("zenders-z.png")} style={{ width: 300 }} />
        </div>
      </div>
      <div style={{ position: "absolute", top: 720, width: "100%", textAlign: "center", fontFamily: "Mont", fontWeight: 900, fontSize: 120, color: "#fff", letterSpacing: 10, opacity: sp(t, a + 0.35) }}>ZENDERS</div>
      <div style={{ position: "absolute", top: 870, width: "100%", textAlign: "center", fontFamily: "Mont", fontWeight: 700, fontSize: 44, color: "#cfd3ff", opacity: sp(t, a + 0.5) }}>Design your floors & walls in 3D</div>
      <Profile t={t} at={a + 0.45} tapAt={a + 1.5} button="Follow" style={{ top: 1060 }} />
      <div style={{ position: "absolute", top: 1560, width: "100%", textAlign: "center", fontFamily: "Mont", fontWeight: 900, fontSize: 76, color: YEL, opacity: sp(t, a + 0.7),
        textShadow: "4px 4px 0 #000,-3px 3px 0 #000" }}>Follow @z3connect</div>
      {confetti ? ["🎉", "✨", "🎊", "⭐", "🎉", "✨"].map((e, i) => {
        const p = t - (a + 1.55);
        return <Emoji key={i} e={e} size={80} style={{ position: "absolute", left: 200 + i * 130 + Math.sin(i * 2) * 40, top: 1150 - p * (500 + i * 60) + p * p * 500, opacity: Math.max(0, 1 - p * 0.9) }} />;
      }) : null}
    </AbsoluteFill>
  );
};

// emoji pops on the talking head
const POPS: { at: number; until: number; e: string; x: number; y: number; size?: number }[] = [
  { at: 2.5, until: 3.62, e: "🤔", x: 780, y: 330 },
  { at: o(17.04), until: o(18.12), e: "🏪", x: 790, y: 300 },
  { at: o(22.76), until: o(23.4), e: "😵‍💫", x: 790, y: 300 },
  { at: o(41.9), until: o(44.0), e: "👋", x: 780, y: 330 },
  { at: o(42.9), until: o(44.0), e: "✌️", x: 120, y: 380 },
];

const Flash: React.FC<{ t: number; at: number; d?: number; color?: string }> = ({ t, at, d = 0.2, color = "#fff" }) => {
  if (!within(t, at - 0.05, at + d)) return null;
  const v = interpolate(t, [at - 0.05, at, at + d], [0, 1, 0]);
  return <AbsoluteFill style={{ background: color, opacity: v }} />;
};

// ------------------------------------------------------------------ root
export const ZendersMeme: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const inMeme = t >= HOOK && t < HOOK + M;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <style>{fontFaces}</style>
      <Sequence from={0} durationInFrames={F(HOOK)}><Talk t={t} trim={0} /></Sequence>
      <Sequence from={F(HOOK)} durationInFrames={F(M)}><MemeStory lt={warp(t - HOOK)} /></Sequence>
      <Sequence from={F(HOOK + M)} durationInFrames={F(END_AT) - F(HOOK + M)}><Talk t={t} trim={F(HOOK)} /></Sequence>
      {!inMeme && t < END_AT ? (
        <>
          <PhoneCard t={t} />
          <Chips t={t} />
          <LogoBurst t={t} />
          <Dice t={t} />
          <Counter t={t} />
          <Thought t={t} />
          <Stamp t={t} at={o(32.6)} until={o(34.26)} ok style={{ left: 560, top: 520 }} />
          <Comments t={t} />
          {within(t, o(37.4), o(41.86)) ? <Profile t={t} at={o(37.4)} tapAt={o(40.75)} button="Message" style={{ top: 230 }} /> : null}
          {POPS.map((p) => <Pop key={p.e + p.at} t={t} at={p.at} until={p.until} style={{ left: p.x, top: p.y }}><Emoji e={p.e} size={p.size ?? 140} /></Pop>)}
          {within(t, o(14.86), o(16.44)) ? <Banner t={t} at={o(14.95)} until={o(16.44)} text="3D VIEW 🔥" y={150} size={110} /> : null}
          {within(t, o(23.4), o(24.6)) ? <Banner t={t} at={o(23.5)} until={o(24.6)} text="SURPRISE ME!" y={1050} size={96} /> : null}
          <Caption t={t} />
        </>
      ) : null}
      {t >= END_AT ? <EndCard t={t} /> : null}
      <Flash t={t} at={HOOK} />
      <Flash t={t} at={HOOK + M} d={0.25} />
      <Flash t={t} at={o(24.6)} d={0.12} />
      <Flash t={t} at={END_AT} d={0.25} color="#000" />
    </AbsoluteFill>
  );
};
