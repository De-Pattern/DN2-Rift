# HEADROOM: measured results (Tier 1 runs; negative results kept)

Each entry: date, commit, tool, what was measured, which ceiling (DSP time, code space, fast memory, sample RAM,
ColdFire), and continue / revise / stop. Predictions, emulator figures and hardware readings in separate columns.

## 2026-12-20 · 1-A the correctness check, self-test and first fixture (commits 1e464b1c and after, wip/f3)

- Tool: `scripts/musical_check.py` (host). Per intended note: its presence in the render once every other intended
  sound is taken away (the model's solo render, a projection), window by window; attack present and on time, gaps and
  cuts, bursts, non-finite, marked silences and steals.
- **Self-test PASS**: a deleted quiet note (alone, and under a loud neighbour in the mix), a 6 ms late attack and a
  burst are caught; the original passes; a marked steal that fades passes and one that stops dead fails. (A first
  version on absolute thresholds failed its own self-test: an earlier note's tail raised the local floor and the
  quiet note's check failed the original; replaced by the projection.)
- **Fixture F98** (`scripts/musical_fixtures.py`, models): t4's SILT (no seed) "attack missing", t5's passes.
- Ceiling: none measured (a check, not a saving). Next: a runner step that judges DSP renders under load against the
  model in a free frame (fsingle, fretrig, fkeep, fcut, the stolen-voice retrigger, F99's held note), timed for the gate.
- Recommendation: **continue**.

## 2026-12-20 · 1-C rprof's CONTOUR4 TypeError fixed (7ef858c9)
- `rprof` "CONTOUR4 FDBK up mid-note": idle 3,200, strike 21,573, worst 22,299 cycles (runner, K 1.0). The report and
  its diff against the last approved revision: next.

## 2026-12-20 · 1-C the per-engine cost report, baseline (08f4b8a8; objects of 93225f2b = 0.62-t5)
- `scripts/engine_cost_report.py` over `rprof` (runner, K 1.0, one voice, cycles): baseline `data/costs_93225f2b.json`.
  Peaks (strike or worst block): FASCIA bell 77,648 · JUNCTION CYMBAL 94,490, CLAP 72,656, SNARE 64,444 · STRATA
  52,037 · SMEAR GRN 57,785 · LIGATURE 36,321 · CONTOUR 22,683 · SPALL 20,492 · ORGAN 18,732 · SILT 14,030 (held
  30,694) · sample machines ~27,500 (idle reader) / ~17,800 strike.
- Ceiling: DSP time. The diff flags every worse peak against this file from now on.

## 2026-12-20 · 1-D the code-size map, baseline (93225f2b)
- `scripts/code_size_map.py`: 161,624 of 162,560 bytes (936 free). By engine: FASCIA and the walk 37,244 · SILT 31,606
  (its render alone 27,382) · LIGATURE 26,004 · JUNCTION 21,304 · ORGAN 13,358 · STRATA 8,266 · shared helpers 5,952 ·
  CHORUS 5,850 · SPALL 5,084 · CONTOUR 4,406 · CONTACT 2,550.
- Repeated straight-line runs by net bytes (after 3 instructions a call site and the return): LIGATURE's module
  prologue 27 x 15 instr (~1,510 B net) and a second 28 x 12 (~1,299 B), both in its module routines (per sample when
  the module is in the patch: cost to check before a helper); the walk's per-machine entry 20 x 11 (~529 B, once a
  voice a block: cold); the xorshift 27 x 12 (~730 B, but in JUNCTION's per-sample render: hot, left alone by 1-D's rule).
- Ceiling: code space. Next: one cold helper (the walk's entry) in a temporary build, bit-exact everywhere; then
  LIGATURE's prologue measured for cycles first.

## 2026-12-20 · 1-A on the DSP: fsingle (08f4b8a8)
- fsingle's plain runs (FASCIA bell every 8 blocks, VOICES 1, unit figures K 1.3, TAIL 328,000), the DSP against the
  model in a free frame: **8 of 8 intended notes sounded whole at ENTRY 60,000, 100,000, 118,000, 126,000; 7 of 8 at
  160,000** (the first note: attack missing; the known first-note-at-a-full-frame case, F78, deferred to stage 2).
- Ceiling: DSP time (admission). Recommendation: continue (next: the same count on fretrig, fkeep, fcut, gchord, lsoak).

## 2026-12-20 · 1-A fixture F96 (950ac867)
STRATA struck at block 1 and again at block 10 while ringing (the runner's defaults with COHE 40, DENS 110); the first
note marked stolen at block 10, the second intended from block 11 (the owner's fade policy). The old behaviour
(RETRIG_FADE off) fails, "steal stops dead" (0 right after, 0.104 before); the faded retrigger passes (0 failures).

## 2026-12-20 · 1-D the first shared cold helper: LIGATURE's sample-loop setup (e0a1e2a6)
`ligature.program.SAMPLES_LEAF`: the setup of the 28 kernels' sample loops (sp, yp, jj, the count, I4, I0) in one
leaf. **774 bytes** (162,106 -> 161,332 of 162,560: 454 -> 1,228 free); the map's estimate for the run was 1,299 (the
leaf call costs two instructions a site, and the loop head's loads moved to the sample's end, not saved). Cycles: one
leaf call a module a block; per sample unchanged. Runner `ligature` bit-exact (every scene), `lstress` PASS, memmap
merge 0 not listed. No deadline exit touched.

## 2026-12-20 · 1-B the hostile-player bench, first runs (63ce1247)
`scripts/hostile_bench.py`: seeded edge-biased sessions through lsoak at K 1 (model equality, finite, nothing wiped,
inside the frame); a failure reproduced, then shrunk (ddmin over the actions, then the run's length). Self-test: the
shrinker finds the two failing actions of 349 on a fake runner (86 runs). First seeds on the 0.62-t6 tree:
11, 12, 13 (120 blocks, 3 x ~5.5 min in parallel): **PASS**. More below as they run; never beside a gate.

## 1-E FOSSIL F1: the host renderer (2026-12-20)

`scripts/fossil_render.py SPEC.json -o DIR`: a track spec (machine, sound, trigs with locks) -> each distinct sound
rendered once through the runner's own model drivers (the ones the gate proves bit-exact to the DSP), dry, from the
trig until it stays under -80 dBFS for 50 ms (2 s first, doubled while still ringing, at most 12 s), as 48 kHz 24-bit
mono WAVs plus `manifest.json` (per trig: its sound's file; per sound: peak, length, sha256, cut-at-12-s, velocity
fixed at 127 for ORGAN, CONTOUR, SPALL, STRATA). The example spec (`--example`): 5 trigs -> 4 sounds (two FASCIA trigs
the same sound), about 10 minutes under CPython + numpy (PyPy: over 50). STRATA at DETH 127 still rings at 12 s (cut,
said so). Not yet: reading a real project's track from a +Drive/SysEx dump (the spec is written by hand).

## 2026-12-21 · 1-F step 1: the fixed budget's admission replayed on the host (wip/headroom-1f)

Tools: lsoak's `LSOAK_TRACE` (per block: ENTRY, our end, TAIL, each RIFT track's walk cost, SKIPMASK, KILLS, strikes,
the struck tracks and machines) and `scripts/headroom_admit_sim.py` (budget.md's Stage 1 admission: a strike fits
HARD - ENTRY - FIXED with every other track's cost, else victims, released first, then held when allowed (D1), only if
the strike then fits, else refused). Traces at the unit's figures (LSOAK_UNIT: K 1.28, ENTRY 120-215K, TAIL 348K):

| scene | strikes | today: left out (block or next) / kills / over line | budget, released only: sounded / refused / stolen / over | budget + held (D1), fade 0: sounded / stolen (held) / over | + held, fade 8: sounded / over |
|---|---|---|---|---|---|
| lsoak seed 1 (1,000 blocks, dense random) | 526 | 313 / 19 / 4 | 137 / 389 / 35 / 11 | 452 / 382 (344) / 9 | 278 / 29 |
| hostile seed11 (120) | 100 | 35 / 2 / 3 | 79 / 21 / 19 / 9 | 96 / 45 (22) / 7 | 74 / 9 |
| hostile seed21 (240) | 200 | 71 / 12 / 4 | 134 / 66 / 52 / 1 | 194 / 119 (77) / 3 | 133 / 7 |
| hostile seed24 (240) | 220 | 70 / 9 / 1 | 167 / 53 / 48 / 2 | 219 / 103 (62) / 0 | 173 / 5 |

What it says (a bound on the order of things, not a measurement; the model's limits are in the script's docstring:
the trace's costs were measured under today's guard, and a strike it left out is priced at its machine's dearest strike
so far):
1. **Stealing only released voices does not beat today's guard**: it refuses a quarter to a third of the hostile
   scenes' strikes outright, where today's guard leaves out about a third at the strike (many of those sound a few
   blocks later: its rests and KEPT, which a refusal never does).
2. **With held voices as victims (the owner's D1) almost every intended note sounds** (96-99.5% on the hostile
   scenes), at about one steal for every two strikes, with blocks over the line no worse than today's (0-7 against
   1-4; the same order, within what this model can tell).
3. **The fade's cost is the crux.** A stolen voice that keeps costing its full cost through an 8-block fade leaves
   no room for the strike: the held version then sounds only 67-79%. The steal must free its room at once: a fade
   that costs (nearly) nothing (the last block's output ramped down, not the voice run), or a fade of one or two
   blocks. That is the design question to put to the auditor before Stage 2's admission is built.
4. Every scene still ends 1-4 blocks a soak past P - TAIL with today's guard (F90's finding, unchanged by t8).

The hostile scenes' coda failures here are their LIGATURE tracks (the scenes predate 0.62-t7; silent by design);
lsoak's coda now hears only the machines the build runs. Next (1-F step 2): FASCIA FULL against a LIGHT mode in the same
replay, and the cheap-fade question above.

## 2026-12-21 · 1-F step 2 (first measurement): FASCIA FULL against a LIGHT voice

LEAN (staggered slow coefficients) is already on, so a LIGHT mode would have to take more away. The one light variant
that exists without new firmware, a single body (BODB OFF), measured with fprof on the owner's heavy t4 patch
(FFORM_PANEL + FFORM_HEAVY; FPROF_PANEL), cycles a block:

| | strike block | sustained |
|---|---|---|
| FULL (two bodies) | 225,009 | 182,388 |
| LIGHT (body B off) | 181,261 (-19 %) | 157,059 (-14 %) |
| the tubular bell, for scale | 75,459 | 44,757 |

The heavy patch's cost is in its effects, not its second body: WATR 28.9K, the SVF 27.4K, the driven exciter 25.4K,
SHIFT 14.5K a block (body B's setup is 13.7K of the strike). A LIGHT mode that saves as much as one steal frees (a
whole voice: 45-180K) would have to thin those, which changes the sound; body B off saves 25-44K. Against step 1's
replay (stealing held voices sounds 96-99.5 % of intended strikes), an adaptive LIGHT mode does not pay for its switching
cost and its audible change on these scenes. Recommendation: no adaptive LIGHT for now; the budget's steal with a cheap
fade (step 1, point 3) first. The heavy patch's own weight is a separate item: its effects' cost (WATR, SVF, driven)
is where an optimization of that sound would start (1-C's per-engine report).

## 2026-12-21 · 1-F step 1, corrected after the Stability Auditor's report 54

Report 54 reproduced the first table figure for figure, then corrected the model three ways, now in
`headroom_admit_sim.py`: **carry** (a voice the budget keeps sounding costs its last running cost on blocks today's
guard left it out; default), **a refused trig leaves the track's earlier note sounding** (v1 ended it for free), and
`--recorded` (a strike priced at its machine's dearest so far). It also showed that **step 1's point 3 was wrong**:
today's steal already frees its room at once (`guard.fade_lasts`: one block of a straight line from the last sample,
about 90 instructions), so "fade 8" modelled a steal nobody built. Fade 0 is today's steal.

| scene (GUARD SAFE, unit figures) | today: left out / kills / over line | budget, released only: sounded / refused / over | budget + held (D1): sounded / stolen (held) / over |
|---|---|---|---|
| lsoak seed 1 | 313 / 19 / 4 | 119 / 407 / **151** | 452 / 385 (347) / **16** |
| hostile seed11 | 35 / 2 / 3 | 74 / 26 / 14 | 96 / 49 (22) / 9 |
| hostile seed21 | 71 / 12 / 4 | 124 / 76 / 17 | 194 / 120 (78) / 4 |
| hostile seed24 | 70 / 9 / 1 | 147 / 73 / 0 | 219 / 102 (62) / 0 |

Corrected reading:
1. Stealing only released voices is clearly worse than today's guard once a refused trig keeps its old note.
2. With held voices as victims (D1) nearly every intended note sounds (96-99.5 % on the hostile scenes), but blocks
   over the line are **not** always no worse than today's: 9 against 3 on seed11, 16 against 4 on the dense soak
   (4 against 4 and 0 against 1 on the others). Stage 2 needs its admission sum tight enough to close that gap.
3. The lsoak scene is about 790 strikes a second, twelve times a busy pattern (report 54): its steal rate is not a
   forecast. A pattern-density trace is the next input.
4. The ending: keep today's line, and (report 54, section 4, taken into stage 2's design) let a stolen voice run
   on under a real fade only on a block whose clock has room for it.

## 2026-12-21 · 1-F: a pattern's density (`headroom_pattern.py`), and the sum held on every block

Report 54 asked for a trace at a player's density. `scripts/headroom_pattern.py` writes a looping 16-step pattern of
16ths at 120 BPM for lsoak's `LSOAK_REPLAY`, each step's trigs on the same block (every strike at once), notes let go
half a step later, each machine at its defaults; LSOAK_UNIT=1, GUARD SAFE, K 1.28, 3,000 blocks (one bar, 2 s).
Both runs: every block returns, every sample finite, nothing wiped, the coda heard; one block past the line each
(worst 337,048 and 370,660: F90's kind).

| scene | strikes | today: skipped voice-blocks / kills / over | budget + held: sounded / over (carry) | + `--sustain`: sounded / stolen at a strike / stolen on a block past HARD / over |
|---|---|---|---|---|
| busy: 8 RIFT tracks (2 FASCIA, 2 JUNCTION, SILT, SPALL, STRATA, CONTOUR), 64 strikes/s | 128 | 5,607 / 18 / 1 | 124 / **655** | 124 / 21 / 72 / **0** |
| 12 RIFT tracks (3 FASCIA, 4 JUNCTION, SILT, SPALL, STRATA, CONTOUR, ORGAN), 96 strikes/s | 192 | 10,516 / 24 / 1 | 187 / **1,754** | 187 / 16 / 147 / **0** |
| lsoak seed 1 (790/s) | 526 | | 452 / 16 | 452 / 280 / 116 / 1 |
| hostile seed11 | 100 | | 96 / 9 | 96 / 26 / 22 / 0 |

Reading:
1. At a pattern's density the problem is not the strike, it is the voices still ringing: with eight default sounds
   decaying side by side at the unit's stock load the sum does not fit on most blocks, and today's guard thins voices
   block by block (1.9 to 3.5 skipped voice-blocks a block). That thinning is the Q-R-13 fades.
2. **Stage 2 therefore needs the sum held on every block, not only at the strike** (`--sustain`): past HARD, the
   oldest voices end (released first, then held: D1) until the block fits. With it, no block passes the line on any
   trace, every note the strike-time admission sounded still sounds, and the cost is voices ended early under the
   steal's line instead of voices thinned: 72 in the busy bar.
3. Caveats: the replay has no natural voice end (a voice ends here only when stolen), so its sustained steals may
   overcount voices that would have gone quiet anyway; a ringing voice's cost is its last measured one. The DSP
   build is the measure.
