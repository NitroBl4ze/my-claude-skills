---
name: growth-analytics-and-outreach
description: "Analyse social performance, plan campaigns or draft outreach. Use for: reel insights, content audit, analytics report, content calendar, pillars, competitors, personas, comments, collabs, campaigns, UTMs, LinkedIn/X."
---

# Growth, analytics and outreach

Analyse social performance, plan campaigns or draft outreach.

## Workflow

1. Establish audience, objective, reporting window and available evidence. Compare posts of similar age and format. Define each rate and denominator, flag missing metrics and distinguish observation from hypothesis.
2. For reporting, tie each recommendation to a metric and one next test. For outreach, use a verified detail about the recipient and a concrete mutual benefit. For distribution, map channel, owner, link label and success measure.
3. Deliver the selected report, calendar, brief or draft message. Include time window and sample size when drawing conclusions. Keep outreach as a draft unless explicitly asked to send.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/analytics-readout` — Explains your reel insights in plain English.
- `/content-audit` — Reviews your last 30 posts for what to double down on and what to drop.
- `/social-analytics-report` — Turns performance data into a decision: keep, test, change or stop.
- `/content-calendar` — Turns ideas into a two-week posting calendar.
- `/content-pillar-builder` — Defines the 3 to 5 themes your account posts about.
- `/best-time-scheduler` — Recommends posting times that fit when your audience is active.
- `/bio-profile-optimizer` — Rewrites your bio and name field so visitors follow.
- `/profile-conversion-audit` — Checks whether the right visitor understands your profile and acts.
- `/positioning-audit` — Audits how a brand is positioned on social.
- `/competitor-teardown` — Breaks a rival account's best posts into the patterns behind them.
- `/competitor-positioning` — Compares competitor messaging with yours to find a point of difference.
- `/audience-personas` — Builds audience personas from real comments, reviews and interviews.
- `/comment-mining` — Reads comments and DMs for the questions and words your audience uses.
- `/social-listening` — Turns comments and reviews into evidence about what people want.
- `/social-proof-mining` — Finds approved customer proof to use in posts.
- `/comment-responder` — Replies to new comments and follows up to turn them into leads.
- `/dm-script-writer` — Writes the DM flow from a comment to a call or sale.
- `/community-engagement-plan` — A human-led plan for taking part in comments and communities.
- `/collab-outreach` — Drafts personal pitches to creators and brands for collabs.
- `/creator-outreach` — Writes a short, respectful first message to a chosen creator.
- `/influencer-partnerships` — Decides whether a creator partnership fits and prepares the offer.
- `/ugc-creator-brief` — Writes a brief for a creator or freelancer to film a reel for you.
- `/campaign-brief` — Writes a decision-ready brief before a campaign starts.
- `/paid-social-brief` — Writes the brief for paid ads, testing and measurement.
- `/cross-platform-distribution` — Plans one campaign across several social channels.
- `/utm-campaign-plan` — Sets a consistent way to label links so results can be traced.
- `/launch-retrospective` — Reviews a launch or campaign to decide what to change.
- `/linkedin-thought-leadership` — Builds a credible LinkedIn point of view from real work.
- `/x-thread-strategy` — Structures a lesson or launch as an X thread.

## Local toolchain
- Analyse exported insights (CSV/XLSX) with pandas in `.venv`. Show the window, sample size and each rate's denominator.
- Outreach stays a draft. Send nothing unless the user explicitly asks.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
