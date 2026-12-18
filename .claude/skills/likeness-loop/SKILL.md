---
name: likeness-loop
description: Fast loop for making a replay in index.html resemble a reference picture - render variants in parallel, measure, have subagents judge them side by side, iterate, and stop at a plateau. Use when asked to add or improve a painting "similar to" an image, or to rate a replay's likeness.
---

# Likeness loop

All commands are `python3 .claude/skills/likeness-loop/likeness.py <sub> ...`. Keep a run directory (`RUN`) in the session scratchpad; it holds the renders, `ledger.md` and `rounds.jsonl`.

The tool drives this app's globals (`REPLAYS`, `startReplay`, `replay`, `render`, `view`) in headless Chrome with the GPU on. For this app always pass `--trim 0.047 --fit REF` on whole-painting renders: that drops the paper border and crops to the reference's shape.

## Rules

1. **Compare, don't score.** Each round is champion against challengers, judged side by side on one sheet (`sheet`, then `prompt --mode pair` or `rank`). Candidate order on the sheet is shuffled; map the judge's letters back with the `.json` beside the sheet. Use `prompt --mode score` only for the final gate, with three judges, and take the median.
2. **A round is a tournament.** Write 3-5 variants as text patches in a JSON spec and render them together with `variants`; four take about as long as one. Each variant changes ONE thing, so a win can be attributed.
3. **Work on the weakest part alone.** `render --part "<JS steps expression>" --palette N --sheetbox x0,y0,x1,y1` draws one part without the ground in about 4 s. Crop the same part out of the reference with `crop --box` and judge the pair with `--focus`.
4. **Measure before asking.** `metrics --ref REF cand...` gives ground colour, contrast and detail, subject area, overlap and box, and area, colour and position of each of the reference's main colours. Fix what it shows without spending a judge on it.
5. **Keep the ledger.** When a point is settled, or is out of the renderer's reach, add it with `note`; `prompt` passes the ledger to every judge so they stop raising it and stop contradicting earlier judges.
6. **Render fast.** The default skips drawing during the replay and cuts pauses once the water is still (about 25 s for a full painting, against 60 s). Use `--faithful` and `--dsf 2` only for the last check before reporting.
7. **Stop at a plateau.** After each round run `record --champion X --challengers ... --winner Y`. When it prints STOP (champion unbeaten for 3 rounds), stop iterating and tell the user the plateau and its likely cause.

8. **No idle needle strokes.** `render --part "<steps>" --pre .claude/skills/likeness-loop/probe.js` (or a whole `--replay`) adds `probe` to the JSON, one entry per needle step: `move` is the furthest it moved any of the picture's paint in a frame, `head` and `tail` the px at its start and end that moved nothing. Under about 3 px of move, or a head or tail over about 10 px, the user sees the needle stirring nothing, and objects to it. Touching paint is not enough, and neither is moving it somewhere along the stroke: check all three.

## One round

```
L=.claude/skills/likeness-loop/likeness.py
python3 $L variants --html index.html --replay NAME --spec $RUN/r3.json --run $RUN --trim 0.047 --fit REF
python3 $L metrics --ref REF $RUN/champ.png $RUN/a.png $RUN/b.png
python3 $L sheet --ref REF --out $RUN/r3.png $RUN/champ.png $RUN/a.png $RUN/b.png
python3 $L prompt --mode rank --sheet $RUN/r3.png --run $RUN      # give this text to a fresh subagent
python3 $L record --run $RUN --champion champ --challengers a b --winner a
```

Spec: `{"a": {"patch": [["exact old text", "new text"]]}, "champ": {}}`. An anchor must occur exactly once in index.html. A variant may also set `replay`, `part`, `pre`, `fit` or `sheetbox`. Apply the winner's patch to index.html before the next round.

Judges are noisy: when a rank is close or surprising, ask a second judge with a different `--shuffle` seed before acting on it.
