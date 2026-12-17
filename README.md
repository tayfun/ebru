# Ebru

Turkish paper marbling in the browser. Sprinkle paint on a tray of water, drop it, comb it, draw through it with a stylus, then lift the print as a PNG.

Try it at https://tayfunsen.com/ebru

The whole app is one file, `index.html`: no frameworks, no dependencies, no build step.

## Running

Open `index.html` in a browser. Serving the folder works too:

```
python3 -m http.server
```

## Tools

| Key | Tool | What it does |
| --- | --- | --- |
| 1 | Stylus (biz) | Drag through the colours to swirl them |
| 2 | Comb (tarak) | Pull slowly across the tray |
| 5 | Wide comb | A comb as wide as the tray, pulled once from side to side |
| 3 | Sprinkle | Tap or drag to sprinkle paint |
| 4 | Drop (damla) | Tap to drop paint, hold to let it spread |
| 6 | Line | Drag to lay a line of paint: a stem, a leaf |

Other keys: `P` next palette, `C` clear the tray, `S` save as PNG, `L` switch language, `Esc` stop a replay.

Picking a colour swatch switches to the drop tool; the first swatch gives a new colour for every gesture.

## Replays

The Replay button lists paintings the app can make in front of you, from plain grounds (Gel-git, Taraklı, Şal, Bülbül yuvası) to flowers (Lale, Karanfil, Papatya, Gelincik). Touch the tray at any point to take over.

## Language and palette

The interface is in English and Turkish. It follows the browser's language until you choose one with the EN/TR button, and keeps that choice afterwards.

A palette you pick is remembered across refreshes until you clear the tray.

## How it works

- **Paint** is kept as polygons that spread, push one another aside and are carried by the water.
- **Water** is a small fluid simulation in plain JavaScript on the CPU; the tools stir it.
- **Drawing** is WebGL on a `<canvas>`, with a 2D-canvas fallback.
- **Settings** (language, palette) are stored in `localStorage`.

## Development

Edit `index.html` and reload.

`.claude/skills/likeness-loop/` holds a Claude Code skill and a Python script (Playwright driving headless Chrome) for making a replay resemble a reference picture: it renders variants of a replay, measures them against the reference and lays them side by side for judging.
