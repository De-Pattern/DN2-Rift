# REVIEW v0.53, third pass (`rc/v0.53` at `abee7dbd`, against the tag `v0.52`)

2026-12-08, 18:05 UTC. The task fired with no message. Every `rc/*` has a review, but `rc/v0.53` moved again after
its second (`117d4397` -> `abee7dbd`, one commit: REVIEW-v0.53-2 taken). This pass reads that commit and measures
what it claims. The first two passes stand in `REVIEW-v0.53.md` and `REVIEW-v0.53-2.md`. Advisory: the build
session decides every item.

**How this pass was done.** The JUNCTION model (`live.py`) and its run mode (`junction.bench.Dsp`, executed
instructions, "steps") ran here, on `rc/v0.53` and on the tag `v0.52` side by side. *Measured* means my own run;
the scripts are in `docs/qa/v0.53-pass3/`. No SHARC runner, no ColdFire emulator, no rprof, no assembler: **no
cycle count is mine**, and where cycles appear they are steps x 1.20 (the second pass's ratio) and marked
*arithmetic*. The bench repository is not attached to a scheduled run; the users' reports are QA's assessment of
2026-12-08 as it stands in the project, by id only.

## 1. Headline

**Nothing found that could harm a unit or lose data.** Examined for that: the commit touches no ColdFire code, no
saved data and no address; the DSP's `fascia` object is 30 bytes smaller (159,374 -> 159,344, so about 57 bytes
under the upload buffer by the build session's own 27), `perc` and `smp` are byte for byte what they were.

The three items taken are taken correctly. What I measured to say so:

- **CYMBAL is v0.52's, bit for bit**: 26 renders (13 panels and pitches, QUAL NORM and ECO), every sample equal.
- **HAT above 187 Hz is v0.52's**: within 0.02 dB in level and 0.01 dB in every octave band on the second pass's
  13 cases at both QUALs, and on 62 more (METL, OPEN, WOSH, DISS at their ends, TUNE 40 to 127, PNCH 30 and 100).
- **The run mode equals `live.Voice` bit for bit** on HAT, CYMBAL and KICK (default, NORM, heavy, heavy with O4).
- **HAT's strike on the heavy panel is 46,472 steps** (the second pass: 46,475), a retrigger while it rings 34,184,
  and the worst of 150 random NORM panels 48,186.

What a player would meet, most important first:

1. **A half-rate HAT is not v0.52's in two places the likeness run cannot see: its first millisecond and its low
   end (3D-B1, B, measured).** At the default both are small (the first millisecond 0.9 dB quieter on NORM, 0.2 dB
   on ECO; under 60 Hz +8 dB but 55 dB under the hat) and I would not expect anyone to pick them out. On some panels
   they are not small: SLEW at 96 or 127 on a high note, the first 5 ms are 2.5 to 3.4 dB louder; PROBE at 127, the
   output sits off centre and at the ceiling for 125 samples where v0.52 has 49; 3 of 80 random panels are 2.3 to
   4.6 dB hotter over the first 50 ms. Part of the cause is named: the DC blocker's kept pole is 12.5 Hz at the
   half rate, not 50 Hz as `TAKEN` has it. The manual's line ("the sound is the same") holds from 5 ms on and from
   187 Hz up.
2. **At the new default (ECO) every type's strike is asked 1.5 to 2 times what it costs (3E-B1, B; steps measured,
   cycles arithmetic).** A default CYMBAL strike is about 57,000 cycles and the walk asks 113,000. The table for
   v0.54's QUAL-aware expectation is below, measured.

## 2. Findings

### 3D-B1 (B, measured on the model): the half-rate HAT's first millisecond and low end are not v0.52's

`src/dnfw/junction/live.py` 31 (`DC_R`), 555-556 and 602-604 (the interpolation, one network step late), 598-599
(the blocker, one step of it per network step); `docs/qa/TAKEN-v0.53.md` 54.

**Why nobody saw it.** The likeness run (mine in the second pass, and the 13 cases `TAKEN` cites) weighs the render
with a Hann window and looks at octave bands from 187 Hz. The window gives the first millisecond 36 dB less weight
than the middle, and nothing is looked at under 187 Hz. This pass measured without the window (`onset.py`,
`single.py`, `random80.py`), rc against v0.52, the same knobs, note and QUAL.

- **The first millisecond** (the network's strike, now two samples a step and three samples later):
  - the 13 cases: -1.38 to +0.30 dB on NORM (the default panel -0.93), -0.54 to +0.42 dB on ECO (the default
    -0.22); from 5 ms on, 0.00 to 0.06 dB.
  - each knob moved alone from the default to 0, 32, 96, 127, notes 60 and 96 (214 cases, NORM): the first
    millisecond -1.45 to +2.87 dB (median -0.02); 1 to 5 ms -1.65 to +3.35 dB (median 0.00). The ends: **SLEW 96
    and 127 at note 96: +2.87 and +2.72 dB in the first millisecond, +2.50 and +3.35 dB over 1 to 5 ms**; SLEW 127
    at note 60 -1.65 dB over 1 to 5 ms; E1 96 and 127 at note 96 +1.88 and +1.42.
- **The low end.** `hp = o - dcx + DC_R x dcy` runs once per network step. `DC_R` 0.99673 is a 25 Hz corner at
  48,000 steps a second ((1 - R) x fs / 2 pi = 24.98). HAT's network now steps 24,000 times a second, so the same
  constant is **12.5 Hz**, and the strike's offset takes twice as long to leave. `TAKEN` line 54 says "25 Hz becomes
  50 Hz": the direction is the other way.
  - energy under 60 Hz over the 214 cases: median +7.2 dB, +16.8 at most, over +3 dB in 150. The default panel
    +8.5 dB (NORM), +7.4 (ECO), 55 dB under the hat.
  - the mean of the output 10 to 50 ms after the strike: PROBE (E8) 127 at note 96 **0.177 for 0.039**, with 125
    samples at the 0.9 ceiling for 49; PNCH 127 at note 96 0.0173 for 0.0016 (its peak under 60 Hz -18.9 dBFS for
    -22.6).
- **80 random panels** (every knob, six notes, two velocities): 76 within 0.05 dB in level over 0.25 s; **three off
  by +4.63, +4.36 and +2.28 dB**, all of it in the first 75 ms (25 ms blocks' rms 0.78, 0.245, 0.036 for 0.48,
  0.016, 0.000), samples at the ceiling 165 for 67 and 1,654 for 797. The fourth, +0.44.
- **What the player meets.** At the default, I expect nothing (within the charter's 1 dB; I cannot hear it). With
  SLEW high on a high note, a harder tick. With PROBE or PNCH at the top, or page 4 pushed, the hit sits off centre
  for 25 to 50 ms: it clips against `OUT_CEIL` for about twice as long (the sizzle is flattened while it does),
  thumps harder into the track's filter and overdrive, and reads up to 4.6 dB hotter. A v0.52 HAT saved that way
  opens different.
- **The matched pole is part of it, not all** (`DC_R x DC_R` on a half-rate hit, the same 25 Hz; model only,
  `fix.md`). Under 60 Hz at note 96: 15.2 dB over v0.52 -> 5.8 dB over. The three random panels: 2.28 -> 0.55 dB,
  4.63 -> 3.16, 4.36 -> 4.03. It does nothing for the first millisecond and makes SLEW's tick worse (SLEW 127 at note 96: the first
  millisecond +2.72 -> +3.23 dB, 1 to 5 ms +3.35 -> +5.87).
  **The rest is unexplained by me.** Where I would look next: the injection at the half rate (2H-B2, deferred as
  "under METAL": its charge differs, and the difference comes out as offset and tick, not as tone), and the strike
  pulse held for two samples a step.
- **Choices, cheapest first.** (1) Ship it as it is and say so: the manual's line, `TAKEN` 54, and SLEW / PROBE /
  PNCH named as where a saved HAT may differ. (2) The matched pole (one constant chosen on `hlf`, a few
  instructions of the 57 bytes) with 2H-B2's patch for HAT, then `single.py` and `random80.py` again: not proven,
  the pole alone trades the offset for a harder tick on SLEW. (3) HAT at
  full rate too for v0.53 (`HALF_TYPES = ()`), ECO alone: HAT default 28,961 steps a block ringing for v0.52's
  35,976 (-19 %), in place of 20,369 (-43 %); HALF comes back with a likeness run that has no window over the
  strike. The renders for the owner's ear are listed in the message to him.

### 3E-B1 (B; steps measured, cycles arithmetic): the expectation at the new default

`src/dnfw/junction/program.py` 2125-2126 (`EXPECT`, `LAYER_EXPECT`).

`EXPECT` is each type's heavy NORM panel's strike, with its margins. v0.53 makes ECO the default, so the panel most
players have is the one the expectation fits least. Strike steps, one voice, note 60 (`eco.py`; 80 random ECO panels
a type):

| type | EXPECT | heavy NORM | heavy ECO | default ECO | worst random ECO | asked / default strike (arithmetic) |
|---|---|---|---|---|---|---|
| KICK | 53,000 | 33,391 | 31,669 | 29,491 | 32,108 (0.962 of heavy NORM) | 1.50 |
| TOM | 61,000 | 38,612 | 35,170 | 32,827 | 36,911 (0.956) | 1.55 |
| HAT | 70,000 | 46,472 | 38,999 | 34,150 | 41,861 (0.901) | 1.71 |
| SNARE | 76,000 | 50,944 | 42,281 | 35,464 | 42,298 (0.830) | 1.79 |
| CLAP | 91,000 | 58,673 | 48,607 | 39,863 | 48,947 (0.834) | 1.90 |
| CYMBAL | 113,000 | 78,516 | 61,132 | 47,300 | 61,909 (0.788) | 1.99 |

With the layer (O4 or O2 at 127): SNARE 54,379 NORM, 46,191 ECO (0.849), CLAP 62,999 and 52,908 (0.840), CYMBAL
84,683 and 67,299 (0.795); worst random ECO with the layer 0.842, 0.845, 0.789.

- A refused strike is kept for the next block (`TRIG_KEPT`), so the price is a hit 0.7 ms late, or left out when
  the next block is as full. Q-R-13 ("HAT and CYMBAL glitch and skip") is still open.
- **For v0.54's QUAL-aware expectation** (deferred in `TAKEN`, "it needs bytes"), by these counts one multiplier does
  not fit all: ECO could ask 0.80 of `EXPECT` on CYMBAL (0.788 / 0.795 measured worst), 0.85 on SNARE and CLAP, 0.91
  on HAT, and nothing less on KICK and TOM. A shift-and-subtract of an eighth (0.875) on SNARE, CLAP and CYMBAL
  alone is the small form: 14,000 cycles back on a CYMBAL strike.
- **The simpler way (a proposal, v0.54 with the room work, about an hour).** The slot already holds its last cost.
  A second word, the slot's own last strike, would let the walk ask what *this panel* struck at last time (x 1.25),
  and `EXPECT` only for a slot's first strike after its panel or type changed. One mechanism in place of the table,
  its layer rows and the QUAL rows to come.

### 3E-C1 (C; arithmetic, mine): HAT's 70,000 has not been measured in cycles by anyone

`program.py` 2124-2125; `TAKEN-v0.53.md` 60 ("QA's recipe").

The 70,000 is my second pass's arithmetic (99,000 x steps half / steps full), taken as written. The charter makes a
reviewer's number a claim until the build session's own run agrees, and this one was never a cycle count: it
assumes the half-rate path costs the same cycles a step as the full-rate one (the interpolation is four multiplies
and a branch a sample; the network is loads and multiply-adds). By the source's own recipe (v0.49's rprof strike x
the worst random ratio x 1.05, a seventh over), with today's worst random ratio 1.037 (150 panels; v0.49 had
1.027), the same arithmetic gives 70,064. The margin left if the ratio held is 21 %; an under-expectation lets a
strike in that the deadline then cuts. **One rprof strike of the heavy HAT panel on this tree settles it** before
the gate, and no gate step holds `EXPECT` to a measured strike (the same for every type: a step with its control
is cheap, `rprof strike x 1.2 <= EXPECT[type]`).

### 3G-C1 (C, read): the kept cost's new place has no case that would fail without it

`src/dnfw/perc/guard.py` 802-816; `csrc/waverider/sharc/fascia.asm` 41946-41962; `scripts/sharc_waverider_m5.py`
6290 (`step_fdead`).

Read in the source and in the emitted code: the kept cost is taken after the easing, `I5` still holds the cost
word's address (the easing uses R9 to R13 only), the word is read before it is written, and `R8 = MAX(R9, R9)` is
the stored cost. Correct. But `fdead`'s four cases hold a FASCIA pad (stamp 1), which `STRIKE_EASE` never eases
(`EASE_STAMP` is JUNCTION's): moving the block back above the easing passes the same gate. The case that tells
them apart: a JUNCTION voice struck on a block its deadline meets, its cost word after that block equal to the word
before it (control: the old order, three quarters of it).

Two things by reading, both as before the commit and not new: a met strike with no stored cost still books what it
ran, eased by a quarter; and 2G-B1's (C) (the stored word read whatever its stamp, deferred) now books another
machine's cost whole where it booked three quarters.

## 3. Time and memory

*Measured*, run-mode steps a block, rc/v0.53 at `abee7dbd`: HAT default (ECO) strike 34,150, ringing 20,369; NORM
39,529 / 23,875; heavy 46,472 / 28,923. CYMBAL default 47,300 / 32,153; NORM 60,392 / 43,235; heavy 78,516 /
56,100; heavy with O4 84,683 / 61,911. KICK default 29,491 / 18,336. CYMBAL pays 261 steps on a strike and about
190 a block for the per-sample half-rate test it no longer uses (2H-C2, deferred). The manual's "about 43 % less"
(HAT) and "about 25 % less" (CYMBAL) at the defaults agree with these (43.4 % and 25.4 % ringing; CYMBAL's strike
21 %).

Objects from `sharc_code.json`, `117d4397` -> `abee7dbd`: `fascia` 159,374 -> 159,344 bytes (-30); every other
object the same size, `perc` and `smp` the same bytes. Not measured: cycles.

## 4. What nobody asked

The charter's Part 2 was done twice for v0.53 (saved data and project changes; JUNCTION's HAT and CYMBAL). This
pass took one narrow piece whole, **the guard's expectation of a strike at the new default**, because ECO as the
default changed what it is measured against and nobody had counted it: 3E-B1 and 3E-C1 are its answers (is each
limit measured or assumed: assumed for HAT, measured at NORM-heavy for the rest and never at ECO; how often it asks
too much: every default strike, by 1.5 to 2; is there a simpler way: the slot's own last strike). **Next in turn:
MACHINE SEL and the machine pages.**

The other question nobody had asked of the taken commit: is the half-rate HAT v0.52's where the
likeness method does not look (before its window opens, and under 187 Hz)? It is not: 3D-B1. The blind spot is
worth closing for every engine, and v0.51's trims were measured the same way: add to the likeness run the level
of the first millisecond and of 1 to 5 ms unwindowed, the level under 187 Hz, and the samples at the ceiling.

### The users' reports

- **Q-R-13** (FASCIA and STRATA fade; HAT and CYMBAL glitch and skip): open, no cause proven. What v0.53 does for
  it by measurement: HAT 43 % lighter, CYMBAL 25 %, HAT's strike asked 70,000 for 99,000. What it does not: a
  CYMBAL strike is asked what v0.52 asked (3E-B1). The reporter's FUNC line is still awaited.
- **Q-R-14** (the master volume after the clip): **unexplained, still unread.** `mclip` runs first on `MIX_BUF`
  (`sampler/program.py` 3754); where stock applies the master volume against that buffer I did not find in this
  pass. Deferred to v0.54 in `TAKEN`; LONGHAND ships in v0.53 without the answer, so the announcement should not
  promise either order.
- **Q-R-10** (MAIN records nothing, LR IN): unverified, as before.

## 5. Optimizations

None done. Proposed: the slot's own last strike as the expectation (3E-B1, about an hour, v0.54); the eighth off
for ECO on SNARE, CLAP and CYMBAL (a few instructions).

## 6. For the build session

- `docs/qa/TAKEN-v0.53.md` 54: "25 Hz becomes 50 Hz" is 12.5 Hz (3D-B1).
- `docs/qa/TAKEN-v0.53.md` 52: "CYMBAL 19.0k (42.9k) ... strikes ... CYMBAL 35k (61k)" are the half-rate CYMBAL's;
  today 32.1k and 47.3k.
- `src/dnfw/junction/live.py` 35 ("two fifths of CYMBAL's") and `program.py` 1473 ("HAT and CYMBAL, their network
  at half rate"): HAT alone now.
- `scripts/gen_rift_manual.py` 945: "the sound is the same (measured within a tenth of a dB in every band)" is true
  from 187 Hz up and from 5 ms on; see 3D-B1 before it goes into the announcement (`releases/v0.53.md` is not
  written yet).
- `guard.py` 814: `R8 = MAX(R9, R9)` is `R8 = PASS R9` (the same size; clearer).
- A gate case for 3G-C1 and a step for 3E-C1.

## 7. Not checked

- Cycles of anything; the SHARC runner (the DSP against its model: the run mode against `live` is mine, the
  assembled object is not); whether `fascia.asm` and `sharc_code.json` are fresh from the program (the gate's
  `code-fresh`); the ColdFire side (untouched by this commit, so not read again).
- 3D-B1's whole cause; CYMBAL's, SNARE's and the others' first millisecond against v0.52 (CYMBAL is bit for bit;
  the others are untouched by HALF, by reading `hlf`). How any of it sounds: the model's samples only.
- Q-R-14's order of clip and master volume.
- The bench's feedback folder itself (not attached); the release's notes (not written yet).
