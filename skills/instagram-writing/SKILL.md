---
name: instagram-writing
description: "Write Instagram reels, captions, carousels, Stories, replies or an account plan. Use for: IG reel script, caption, carousel, Stories, profile/bio, weekly plan, comment/DM replies, de-AI a draft."
---

# Instagram writing pack

Write Instagram reels, captions, carousels, Stories, replies or an account plan.

## Workflow

1. Use the account’s audience, voice examples, topic and requested format. For a reel, put the promise in the opening line. For a carousel, make each slide advance the cover promise. For Stories, assign a single action per interactive frame.
2. Write the actual copy, including on-screen or sticker text where appropriate. For replies and DMs, ground the message in the original comment and the offer. For an audit, use supplied posts and metrics.
3. Deliver paste-ready copy organised by frame, slide or message. Read the first visible line in isolation and check that the final CTA fits the post.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/ig-reel` — Writes a reel from a raw idea: scored hook options, script, on-screen text and a timed beat sheet.
- `/ig-viral` — Finds the reels working right now in your niche and builds a swipe file from them.
- `/ig-caption` — Writes the caption and checks the line that shows before "... more".
- `/ig-carousel` — Builds a carousel: the cover that earns the swipe and the slide copy.
- `/ig-story` — Writes the day's Stories frame by frame, with the right stickers.
- `/ig-profile` — Scores a profile out of 100 and rewrites the parts that lose points.
- `/ig-plan` — Plans the week: what to post, which format, when and who to engage with.
- `/ig-audit` — Reviews past posts to show what worked, why, and what to stop making.
- `/ig-human` — Strips AI-sounding words and marks out of a draft and scores it.
- `/ig-comment` — Writes comments on other people's posts that read like a real person.
- `/ig-reply` — Drafts replies to comments on your own posts, sorted by which matter.
- `/ig-dm` — Writes DMs that get replies: keyword delivery, first message, pitch, follow-ups.
- `/ig-repurpose` — Turns one long video, podcast or newsletter into a week of reels and carousels.

## Output
Save paste-ready copy to `projects/<job>/` as Markdown, organised by frame, slide or message.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
