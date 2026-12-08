import React from "react";
import { Composition } from "remotion";
import { CaptionReel, CaptionReelProps, durationFromWords } from "./CaptionReel";
import { ZendersMeme, FPS as ZM_FPS, TOTAL as ZM_TOTAL } from "./ZendersMeme";
import { ManglishTalk, MT_FPS, MT_DUR } from "./ManglishTalk";

// Default props: a short demo. Real jobs pass --props=<file>.json containing
// { "words": <cut.words.json segments flattened>, "videoSrc": "clip.mp4" (file in public/), ... }
const demo: CaptionReelProps = {
  title: "SKILLED ASSISTANT",
  accent: "#FFD700",
  videoSrc: null,
  words: [
    { start: 0.3, end: 0.7, word: "Cut" },
    { start: 0.7, end: 1.0, word: "every" },
    { start: 1.0, end: 1.5, word: "pause" },
    { start: 1.6, end: 1.9, word: "that" },
    { start: 1.9, end: 2.2, word: "does" },
    { start: 2.2, end: 2.5, word: "not" },
    { start: 2.5, end: 2.9, word: "carry" },
    { start: 2.9, end: 3.5, word: "meaning." },
    { start: 3.7, end: 4.3, word: "வணக்கம்" },
  ],
};

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="ZendersMeme" component={ZendersMeme} fps={ZM_FPS} width={1080} height={1920} durationInFrames={Math.round(ZM_TOTAL * ZM_FPS)} />
    <Composition id="ManglishTalk" component={ManglishTalk} fps={MT_FPS} width={1080} height={1920} durationInFrames={Math.round(MT_DUR * MT_FPS)} />
    <Composition
      id="CaptionReel"
      component={CaptionReel}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={demo}
      calculateMetadata={({ props }) => ({ durationInFrames: durationFromWords(props.words, 30) })}
    />
  </>
);
