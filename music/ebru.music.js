// Ebru: background music for a Turkish paper-marbling app.
// D Ussak (D E F G A Bb C), with a Hicaz passage (Eb, F#) in bars 16-24.
// 64 bpm, 32 bars = 120 s, loops seamlessly.
// 0-8 kanun alone over water and drone; 8-16 the ney sings; 16-24 Hicaz,
// a frame drum murmurs; 24-32 the ney returns and settles back on D.
import { chord, note, perlin, rand, song, sound, stack } from "walzerjs";

const changes = `<Dm Dm Gm Dm Bbmaj7 C Dm Asus4
  Dm Gm C F Bb Gm Am Dm
  D D Gm Gm Cm D Eb D
  Gm Dm Bb Am Gm Dm Csus2 Dm>`;

// Loose hands: a little timing and level drift.
const loose = (p, t, o) => p.nudge(rand.seed(o).range(0, t))
  .postgain(rand.seed(o + 0.5).range(0.8, 1));

// Water: the ocean drum's slow wash, and a soft pink-noise swell under it.
const water = stack(
  sound("<oceandrum ~ ~ ~>").gain(1).speed(0.8),
  sound("pink").gain(perlin.slow(4).range(0.02, 0.05)).lpf(700).hpf(150)
    .adsr(2, 0, 1, 2),
).hpf(120).lpf(2400).pan(perlin.slow(8).range(0.35, 0.65)).room(0.5);

// Drone: the chord roots held low, a fifth over them, swelling slowly.
const drone = stack(
  chord(changes).rootNotes(2),
  note("[d3,a3]/4"),
).sound("triangle").adsr(1.6, 0.5, 0.8, 2.5).lpf(420).hpf(45)
  .gain(0.085).pan(0.5);

// Pad: the chords, very soft and dark, breathing in and out.
const pad = chord(changes).voicing().anchor("a4").sound("pad")
  .adsr(1.8, 1, 0.7, 2.8).lpf(perlin.slow(6).range(700, 1400)).hpf(220)
  .chorus(0.4).gain(0.06).pan(0.5);

// Kanun (psaltery): opens alone, answers the ney, carries the Hicaz tune.
const kanun = loose(stack(
  note(`<[~ ~ a4 ~ d5 ~ ~ ~] [~ ~ f4 ~ e4 d4 ~ ~] [~ ~ bb4 ~ d5 ~ c5 ~]
    [a4@4 ~ ~ ~ ~] [~ ~ f5 ~ d5 ~ a4 ~] [~ ~ g4 ~ e5 ~ c5 ~]
    [d5@2 ~ a4 ~ f4 ~ e4] [d4@4 ~ ~ ~ ~]>`).during("0-8"),
  note(`<[~ ~ ~ ~ ~ ~ d5 ~] [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ e5 ~ ~] [~ ~ ~ ~ c5 ~ a4 ~]
    [~ ~ ~ ~ ~ ~ f5 ~] [~ ~ ~ ~ ~ d5 ~ ~] [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ a4 ~ f4 ~ d4 ~]>`)
    .during("8-16"),
  note(`<[~ d5 eb5 f#5 g5@2 f#5 eb5] [d5@4 ~ a4 bb4 a4]
    [g4@2 bb4 a4 g4@2 f#4 g4] [d5@4 ~ ~ c5 bb4]
    [c5@2 eb5 d5 c5@2 bb4 a4] [f#4@2 g4 a4 bb4@2 a4 g4]
    [g4@2 f#4 eb4 f#4@2 eb4 d4] [d4@4 ~ a3 ~ ~]>`).during("16-24"),
  note(`<[~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ f5 ~] [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ c5 ~ ~]
    [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ d5 ~] [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~]>`)
    .during("24-32"),
).transpose(12).sound("psaltery").velocity(".9 .7 .8 .7").release(1.2).hpf(300).lpf(4800)
  .gain(1.1).pan(0.4), 0.02, 1.1)
  .delay(0.22).delaysync(3 / 8).delayfeedback(0.35).room(0.45);

// Ney: a breathy synth flute with slow vibrato, in bars 8-16 and 24-32.
const neyLine = `<[~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~]
  [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~]
  [~ a4@2 bb4 a4@4] [g4@3 f4 g4@2 a4 bb4] [c5@4 bb4@2 a4 g4]
  [a4@6 ~ ~] [~ d5@2 c5 bb4@2 a4 g4] [g4@3 a4 bb4@2 a4 g4]
  [f4@2 e4@2 f4 g4 e4@2] [d4@6 ~ ~]
  [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~]
  [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~] [~ ~ ~ ~ ~ ~ ~ ~]
  [~ bb4@2 c5 d5@4] [c5@2 bb4 a4 a4@4] [~ f5@2 e5 d5@2 c5 bb4]
  [a4@6 g4 a4] [bb4@3 a4 g4@2 f4 g4] [a4@4 f4@2 e4 f4]
  [e4@3 d4 e4@2 g4 f4] [d4@6 ~ ~]>`;
const ney = loose(note(neyLine), 0.015, 2.3)
  .during("8-16 24-32")
  .sound("triangle").noise(0.12).adsr(0.18, 0.3, 0.75, 0.6).gate(0.95)
  .vib(4.6, 0.12).lpf(2200).hpf(300).gain(0.115).pan(0.56)
  .delay(0.18).delaysync(1 / 2).delayfeedback(0.3).room(0.6);

// Drops: kalimba notes falling like paint on water, here and there.
const drops = loose(note(`<[~ d6 ~ ~ ~ a5 ~ ~] [~ ~ ~ f5 ~ ~ ~ ~] [~ ~ g5 ~ ~ ~ ~ d6]
    [~ ~ ~ ~ a5 ~ ~ ~]>`).prob(0.75), 0.03, 3.1)
  .during("4-16 24-32").sound("kalimba_tanzania").velocity(0.7).hpf(500)
  .lpf(4500).gain(0.2).pan(rand.seed(3.7).range(0.25, 0.75))
  .delay(0.3).delaysync(3 / 8).delayfeedback(0.4).room(0.55);

// Harp: slow broken chords under the ney.
const harp = loose(chord(changes).voicing().anchor("d4").arp("0 1 2 3 ~ ~ ~ ~")
  .during("8-16 24-31"), 0.02, 4.4)
  .sound("harp").velocity(".7 .55 .6 .5").hpf(160).lpf(3500).gain(0.22)
  .pan(0.62).room(0.4);

// Frame drum: a soft heartbeat in the Hicaz passage and the return.
const drum = loose(sound("<[framedrum:7 ~ ~ ~ ~ ~ framedrum:0 ~] [framedrum:7 ~ ~ framedrum:0 ~ ~ ~ ~]>"),
  0.012, 5.5).during("16-30").velocity("1 .6").lpf(1500).hpf(50).gain(0.3)
  .pan(0.48).room(0.3);

const hall = (t) => t.roomsize(4).roomlp(3800).roomdim(900).roompredelay(0.03);
const master = { gain: 1.0, ceiling: -2,
  compressor: { threshold: -20, ratio: 1.6, attack: 0.05, release: 0.3 } };

export default song({ title: "Ebru", bpm: 64, bars: 32, seed: 7, each: hall, master }, {
  water, drone, pad, kanun, ney, drops, harp, drum,
});
