# Style report: aditya.nsr / Studio.NSR

This report was learned from the reference folder `Edits-20261203T063516Z-1-005/Edits`:
- 200 files in total.
- 189 usable videos, about 106 minutes.
- 8 files are 1-byte broken downloads, plus 2 MP3s and 1 PNG.

Status: 143 videos measured so far, and 111 reviewed by eye from their contact sheets. The measurements stopped twice
when the session restarted. The rest can be finished with
`scripts\style_analyze.py ..\Edits-20261203T063516Z-1-005\Edits` (it skips videos already done).

Data is in four places:
- per-video measurements: `analysis/data/*.json`;
- contact sheets: `analysis/sheets/*.jpg`;
- visual review: `review/all.json`;
- per-genre ranges: `../../presets/my-style.profile.json`.

## What kind of work it is (111 reviewed)

| Genre | Count | Typical length | Pace (median) |
|---|---|---|---|
| Event recap / college trailer | 23 | 32 s | 54 cuts/min, 0.73 s shots |
| Birthday / anniversary / friendship tribute | 18 | 19 s | 37 cuts/min, 0.9 s shots |
| Cinematic montage (travel, car, bike) | 17 | 19 s | 31 cuts/min, 0.7 s shots, longer holds |
| Fan / self "aura" edit | 11 | 15 s | 77 cuts/min, 0.53 s shots |
| Meme / trend reel | 9 | 18 s | barrages of 100-145 cuts/min under one caption, or slow meme cards |
| Motion title / promo / logo sting | 7 | 40 s | template-driven |
| Raw clips (excluded from the numbers) | 15 | | |
| Other / not own work (excluded) | 7 | | |

About 9 files are duplicate exports or drafts. Four are other creators' edits (watermarked) and are excluded.

## Signatures (things that recur across genres)

1. **The ending.**
   - Every edit fades out, and almost all end on a card on black.
   - The signature card is **aditya.nsr in a neon-glow blackletter**: blue (#2A2AFF) most often, sometimes red or magenta.
   - Other endings: the **Studio.NSR** red/white hexagon logo with "Creative Cuts by ADI", a dedication line, or a college logo.
2. **The opening.**
   - Text on screen in the first 2 seconds: a title, hook or trend caption.
   - Event pieces open on a "presents" card on black.
   - Brand pieces open on the red comic-halftone eye with the NSR logo in the pupil.
3. **Energy.**
   - Zoom punches (37 of the first 62 edited videos), speed ramps (27), glow (19), camera shake (19).
   - White flashes, mostly in hype edits at about 5 a minute.
   - Vertical streak or whip blur transitions and radial zoom blur.
   - Black-frame strobe gaps on the beat.
4. **Warm overlays.** Amber and orange film-burn and light-leak washes, mainly in tributes, promos and event intros.
5. **Typography by genre.**
   - Retro script with a stacked orange, rose and blue shadow (Cooper Black / Shrikhand look) for Tanglish song lyrics and names, alternating left and right, with classic Tamil film-poster stickers.
   - Elegant script (Great Vibes / Pacifico) for titles.
   - Gold Trajan / Cinzel caps on ember-and-spark backgrounds for event stat cards ("319 SCHOOLS").
   - Italic Playfair for trend captions ("Same editor btw").
   - Montserrat for spoken captions.
   - Mostly centred, mixed case.
6. **Colour.**
   - Warm overall (red over blue) with slightly lifted blacks (about 14/255).
   - Tributes are the warmest and most faded, with orange highlights.
   - Event pieces are the most saturated.
   - Car and night reels go crushed, desaturated and teal.
   - Montages stay close to natural colour with firm contrast.
7. **Framing.**
   - Full-bleed vertical.
   - Photos are often centred over a blurred, darkened copy of themselves.
   - Birthday gags use childhood-photo cutouts on black.

## Two measured habits the engine deliberately does not copy

- **Beat lock.** The user's cuts follow the music's rate (about 1.3 beats a shot), but they land on the detected beat
  no more often than chance. The exceptions are a few edits: "Rewind" at 89% on the beat, BAHK4337 at 83% and
  IMG_3053. The engine locks cuts to the beat, which reads tighter.
- **Loudness.** The exports average -13 LUFS with peaks around +2.5 dBFS, which means the audio is clipping. The
  engine delivers -14 LUFS with peaks no higher than -1 dBTP, which is what Instagram expects.

## What was built from this

- **`presets/my-style.json`** defines six looks: `trip` (the default), `aura`, `event`, `tribute`, `moody` and `trend`. It also holds the brand details, house rules and end-card variants.
- **`scripts/style_edit.py`** makes a new edit in a look.
  - It cuts to the beat, picks the best part of each clip, and grades the result.
  - Effects: punches, ramps, shake, whips, flashes, strobe gaps, film burns, light leaks and glow.
  - Text: the stacked-shadow and neon text styles, ember stat cards, and intro and end cards.
  - It masters the audio and writes a reviewable plan.
- **`scripts/style_check.py`** compares any edit with the reference range for its genre.
- **`scripts/captions.py --style aura`** reproduces the talking-reel caption look.
- **The `my-edit-style` skill** comes with three commands: `/my-style`, `/style-check` and `/style-learn`.

## Demo

`projects/demo_my_style/demo_trip.mp4` is a 21.6 s edit in the `trip` look.
- **Footage:** the user's own clips (1201, 0424, IMG_5629, withoutexxt, 1031), cut to "Thamizha Thamizha" at 123 BPM.
- **Structure:** 25 shots, a "Road Diaries" script title, a film burn on the drop, and the blue neon aditya.nsr end card.
- **Export QC:** PASS. 1080x1920 at 30 fps, -14.0 LUFS, -1.2 dBTP, A/V exactly 21.6 s.
- **Style check:** 18/18 against the cinematic-montage range. The first render scored 14/18 because it was too warm,
  too saturated and had flashes, so the `trip` grade was retuned to the measured values.

## Not reproduced automatically

The engine can't yet produce these, which appear in the references:
- masked text behind subjects (MUNNAR 2026);
- lyrics tracked onto surfaces;
- particle dispersion;
- photo cutouts placed over faces;
- the exact NSR logo sting, which needs the logo file.

The `video-engines` and `motion-graphics` skills can build them per project.
