Use main branch.

Commit often, especially after each feature is finished.

## Replays: how the needle moves paint

These come from rebuilding Karanfiller (see `needleDrag` in index.html).

- A needle stroke carries a drop's paint only when it starts at the drop's centre and the needle is wider than the drop: a needle about 2.5 × the drop's radius. One drop and one pull give a tapered blade, rounded at the start and pointed at the end.
- A stroke that starts below a drop and runs through it splits the drop into a hollow outline. A needle narrower than the drop barely stretches it.
- After a pull has carried the drop away, a second pull from the same spot draws nothing. Splitting one long blade across several small drops doesn't work either: use one bigger drop with a broader needle.
- A needle drags all paint within about two reaches of it. Any later stroke that passes through or beside finished paint tears it into forks and hollow strands. Lay first whatever later strokes would have to cross (Karanfiller: stems before blades, blades from the centre outwards). Start pulls where the paths have already separated, not at a shared base.
- A replay needle stroke starts at the first point with the picture's own paint within reach (`wetSpan`), and is skipped if it never meets any. Still, don't write strokes that run through bare water: the needle is seen moving and nothing happens. Touching the paint isn't enough either: a stroke has to move it visibly, about 3 px or more, and keep moving it to its end. A finer pass that follows a broad one can't carry the paint as far: end it where the paint ends, not at the end of the path (Karanfiller's stems). Check a replay with the likeness skill's `probe.js` (see its SKILL.md).
- Drops set one inside another at the same spot make rings (Tavus). A needle about 3 × the outer ring's radius, started at the centre, carries the whole stack with its rings intact; a narrower second pull from where it stopped draws the inner rings out into a point. Marking those drops `quick` changes how far they spread and gives a different picture.
- Replays run at `PACE` (index.html): drops spread faster, pauses are halved and plain stylus and comb strokes move 1.6 times as fast. Needle strokes keep their written speed, because a faster needle carries paint less far (Karanfiller's stems broke at 1.6×).
- The fast render and the real-paced one (`--faithful`) can differ visibly when a replay lays many slow drops: check the faithful render before committing.
- To find which steps cause damage, render the parts alone in stages: `likeness.py render --part "REPLAYS.find(r => r.name === 'X').steps.slice(0, n)"`.

## Likeness checks

- The half-size canvas (`--vw 700 --vh 450`) is only good enough for layout: positions, arcs and spacing. Needle widths stay in pixels while the plant shrinks, so changes to head size, fringe or blade texture that win at half size can lose at full size. Check those with a full-size render (the fast mode is about 13 s) before you accept them.
