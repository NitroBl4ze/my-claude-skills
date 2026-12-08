---
name: my-edit-style
description: "The user's own editing style (aditya.nsr / Studio.NSR), learned from 189 of their past edits. Default style for every edit, reel, montage, recap, birthday or tribute video, fan or aura edit, or trend reel unless the user asks for a different look. Use for: edit in my style, make it like my edits, my style, NSR style, aura edit, trip reel, event recap, birthday edit, anniversary edit, does this match my style, learn my new edits."
---

# My edit style (aditya.nsr / Studio.NSR)

This skill makes new videos the way the user edits, and checks edits against that style. The style was measured
from 189 reference edits in `../Edits-20261203T063516Z-1-005/Edits` (analysis and contact sheets in
`projects/style_reference/`). Raw clips, downloads and duplicates there were labelled and kept out of the numbers.

## The style in one paragraph

Vertical 1080x1920 at 30 fps, full-bleed. Every edit opens from black or on a text card, puts text on screen in the
first two seconds, and closes with a fade to black and a card: usually the handle **aditya.nsr in a blue neon
blackletter glow on pure black**, a dedication, or a college logo. The grade is warm (red over blue, orange
highlights, lifted blacks around 14/255). Shots are short: median 0.7 s overall, 0.55 s in hype edits, 1.4 s in
travel montages. Energy comes from **zoom punches, speed ramps, shake, white flashes and vertical streak or whip
blurs**, with **amber film-burn and light-leak washes** in warm pieces. Typography is chosen per genre:
- retro script with a stacked orange/rose/blue shadow (Shrikhand) for Tanglish lyrics and names;
- elegant script (Great Vibes) or a glowing serif for titles;
- gold Cinzel/Trajan caps on embers for event stat cards;
- italic Playfair for trend captions;
- Montserrat for spoken captions.

Text is centred and mixed case. Captions are never boxed except on talking reels.

## Looks (presets/my-style.json)

| Look | Genre | Pace | Signature |
|---|---|---|---|
| `trip` (default) | travel / car / bike / nature montage | 2 beats a shot, ~26 cuts/min | Great Vibes title, warm teal-orange, whip + ramp, film burn on the drop, neon handle |
| `aura` | fan / self "aura" / hype edit | 1 beat, half-beat at the drop, ~77 cuts/min | pink glow serif title, flashes every 6 cuts, punches, shake, RGB split, glow |
| `event` | college event recap trailer | 1 beat, ~53 cuts/min, 35 s | "X presents" italic intro on black, gold Cinzel title and ember stat cards, vertical streak whips, logo/handle end card |
| `tribute` | birthday, anniversary, friendship, apology | 2 beats, calm hook | Shrikhand stacked-shadow names and lyrics, warm faded grade, light leaks and burns, vignette, serif dedication on black |
| `moody` | dark car / night b-roll | 2 beats | crushed desaturated teal, grain, Bebas title with red outline |
| `trend` | barrage under one trend caption | half-beat cuts, 100+ cuts/min | one italic Playfair caption held throughout, no end card |

## Make an edit in this style

1. Pick the look from the brief (ask only if it is genuinely unclear; `trip` is the default). Put the footage in
   `projects/<job>/clips/` and the song in `projects/<job>/`. Never edit the user's originals.
2. Run the engine:

   ```
   .venv\Scripts\python.exe scripts\style_edit.py --look trip --clips projects\<job>\clips --music projects\<job>\song.mp3 ^
       --title "Munnar" --end "aditya.nsr" --out projects\<job>\edit.mp4
   ```
   Options:
   - `--intro "E-Cell\npresents"`: intro card on black.
   - `--card "6=319\nSCHOOLS"`: a stat card at about 6 s (repeatable).
   - `--subtitle`.
   - `--texts lyrics.json`: timed text, `[{"t":4.2,"dur":1.6,"text":"En Uyire","style":"lyric","override":{"x":0.62,"y":0.28}}]`; alternate x between about 0.38 and 0.62 for the staggered lyric look.
   - `--duration`, `--music-start`, `--seed` (a different seed gives a different selection of shots and effects).
   - `--set key=value`: override any look value, e.g. `--set grade.saturation=1.2 --set fx.burn_prob=0.3`.
3. The engine plans cuts on the music's beats, picks the sharpest, best-exposed and moving window of each clip, and
   renders frame-exact segments. It then grades, adds titles and the end card, masters to -14 LUFS / -1 dBTP, and
   writes `<out>.plan.json` (every shot, source time and effect) for review.
4. Check before showing the user:
   - `scripts\export_check.py <out> --spec reel` must PASS. Open the `.qc.png` contact sheet.
   - `scripts\style_check.py <out> --look <look>` compares pacing, colour, text and structure with that genre's
     reference range. Fix any HIGH or LOW that is not intended.
   - Pull 3-4 frames (title, a burn or flash, the end card) and look at them.
5. Report the look used, the music window, the shot count and what was verified. Offer a re-cut with another
   `--seed` or adjusted values.

## Captions for talking reels

Use `scripts\captions.py build <words.json> --style aura`. That gives white Montserrat Bold on a soft dark box with
one teal active word, centred, matching the user's talking reels. For Tamil words, Noto Sans Tamil switches in
automatically.

## Things the engine does not do (do them by hand or with video-engines / motion-graphics)

- Masked text behind subjects, tracked 3D lyrics, rotoscoped particle dispersion, photo cutouts placed over faces,
  and the NSR hexagon logo sting. These appear in the references but need per-shot masks or the logo file. Ask the
  user for the logo PNG or MOV before promising the sting.
- Beat sync differs from the references. The user's own cuts follow the music's rate (about 1.3 beats a shot) but are
  not locked to detected beats. The engine locks to the beat, which reads tighter. Say so if the user wants it looser.
- Loudness differs too. The references average -13.5 LUFS with peaks above 0 dBFS (clipped). Keep -14 LUFS and
  -1 dBTP unless the user asks otherwise.

## Learn from new edits

When the user adds finished edits:
1. `scripts\style_analyze.py <folder> --out projects\style_reference\analysis`
2. Review the new contact sheets in `analysis\sheets\` and add entries to `projects\style_reference\review\*.json`.
3. `scripts\style_profile.py --review projects\style_reference\review\all.json --exclude-genre raw-clip other --out presets\my-style.profile.json`
4. Update the looks in `presets/my-style.json` where the numbers moved, and log it in `history`.

The full report is `projects/style_reference/STYLE_REPORT.md`.
