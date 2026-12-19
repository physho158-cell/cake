# birthday_cake — QA report (2026-12-19)

Final **45.6 / 100** = measured 45.4 x 0.7 + visual 46 x 0.3 — 39.4 points below the 85 goal.
Source: `out/birthday_cake_qa/report.json`, `lab/scores.csv` row 1. Video: `render-out/birthday_cake.mp4`
(720x960, 30 fps, 4035 frames, 134.61 s).

Timing check (`verify_final.py`): cuts 29/29 at offset 0; caption blank frames 0; audio ends exactly with
speech (133.43 s), silent hold 1.18 s. The file is structurally sound; the distance is style.

## Measured table (weakest first)

| category | score | weight | evidence |
|---|---|---|---|
| camera | 2.8 | 15 | frame-to-frame change median 0.52 vs 9.62; nearly still frames 61 % vs 0 % |
| pacing | 11.5 | 15 | shot mean 6.41 s vs 1.46 s, median 4.87 vs 1.30; 9 cuts/min vs 40 |
| arc | 30.2 | 10 | last/first third: brightness x0.47 (target x0.74), warmth x3.15 (target x1.69) |
| detail | 50.6 | 10 | edge density 11.9 % vs 13.6 % |
| captions | 66.1 | 10 | glyph height 0.048 vs 0.068; word changes 1.4/s vs 4.6/s (x, baseline, coverage match) |
| colour | 77.7 | 25 | brightness 0.78, saturation 0.71, hue 0.84; mean luma 77 vs 101, warmth 2.56 vs 1.71 |
| sound | 92.0 | 5 | silent hold 1.18 s vs 1.08; -21 dBFS before the stop |
| narration | — | 10 | not measured (faster_whisper not installed) |

## Visual rubric (reviewed by me on `video_sheet.jpg`; no sub-agent available, no target sheet —
the target video file was not provided, so the comparison used the shipped profile numbers and the
style rules in `references/`)

| # | item | score | evidence |
|---|---|---|---|
| 1 | Character style | 7 | blocky, flat colour, drawn faces; faces small in most frames |
| 2 | World style | 6 | brick/snow texture present, but many shots are plain ground |
| 3 | Framing and shot sizes | 4 | nearly all the same medium shot; few close-ups, no wides |
| 4 | Camera angles and height | 5 | eye level only; no high or low variants |
| 5 | Camera movement | 1 | no push-in anywhere; 61 % of frames nearly still |
| 6 | Staging | 4 | 1-2 figures on empty ground in many frames; crowds/props missing |
| 7 | Lighting and colour per scene | 4 | day reads flat grey; night over-red (warmth x3.15) |
| 8 | Effects | 5 | string lights read; few other effects on screen |
| 9 | Captions and faces | 6 | caption clear of faces, baseline 0.709 correct; expression change not visible |
| 10 | Overall series match | 4 | too static and too slow to pass as the same series |

Visual sum **46**.

## What to change next time (at most five)

1. `projects/<name>/story.json`: give **every shot a creep-in** — 61 % still frames vs the target's 0 %
   (motion median 0.52 vs 9.62) cost 12 of 15 camera points.
2. `projects/<name>/story.json`: **one sentence, one shot, mean ~1.5 s** — split the 30 shots (~90 would
   match 40 cuts/min); long shots only for the big event.
3. looks: **day needs haze + bloom, night needs less red** — luma 77 vs 101, warmth 2.56 vs 1.71; order
   the arc bright/cool → dark/warm (do not re-brighten the coda).
4. staging: **fill the frame** — crowds, two or three props per shot, relief materials (edge density
   11.9 % vs 13.6 %).
5. captions: glyph height 0.048 vs 0.068 (raise size in Captions.tsx / final.json) and swap one word at
   a time faster (1.4/s vs 4.6/s).

## Note on the render

Rendered on GitHub Actions (12 parallel chunk jobs + assemble), not on this machine, per the user's
instruction. Every number above comes from scripts run on the finished MP4.
