# Release review: v0.62-t25 (`rc/v0.62-t25`, `638bbab2`)

Reviewer's pass of 2027-01-02, before the gate. Advisory: the build session decides every item.

**What was reviewed.** `rc/v0.62-t25` at `638bbab2` against `rc/v0.62-t24` (`aeb0fd64`, the source 0.62-t24 was gated
from; the tag `v0.62-t24` is the announcement's commit on `main`): 10 commits, 17 hand-written files, `fascia.asm` and
`park.asm` regenerated. No line from the build session reached this run: the branch was taken as the newest `rc/*`
with no review.

**How it was done: by reading, SILT's float model, and the unit tests that run without the emulators.** This session
has no SHARC or ColdFire emulator, no selas and no stock file, so **no gate step, runner scene or emulator scenario
ran, and no cycle was measured**. `De-Pattern/DN2-Rift-bench` is not among this task's repositories: the users' reports
are QA's assessment of 2027-01-01 from the project, by id. Every number of mine says how it was got.

Read whole: the diff of `silt/live.py`, `silt/program.py`, `smp_page.c`, `gen_park_asm.py`, `park_pairs.py`, `dsp.py`,
`ship_gate.py`, `emu_rectext.py`, `silt_faults.py`, the three test files, `organ-l2.md`, both TAKEN files, the manual's
lines; around it: `bn_view_draw`'s second line and `rec_screen_draw`'s states, `dsl.py call` (how a return is made),
`l2_spans`, `objects()`. Run here: `silt_faults.py` with the four switches on and off, and again over four seeds;
`test_park_sums.py` (2 passed); `test_silt_program.py -k "faults or material or cleared"` (7 passed, 201 s);
`test_dsp_calls_land.py` (2 skipped here: no stock section 7 beside the tree; the gate counts skips, so it cannot skip
there unseen); a check of PARK's sum over every single change (below).

## Headline

**Nothing found that could harm a unit or lose data. No grade A. One grade B, and it is what the release leaves, not
what it breaks: TREMO was lifted on FIBER only.** The fixes do what they say on the model, and the two I could prove
further hold further than their own tests ask.

In order, for the build session before the gate:

1. **TREMO is still 15 to 17 dB under its material's peak on SKIN and FLUID, and 8.5 dB under on FIBER after the fix**
   (B1, measured on the model). The owner's report named FIBER; the same gesture on the other three was not touched.
2. **`fascia.asm` has 2,800 bytes left** (C1, computed): 3,542 at t24, 742 gone in one release of fixes, and the
   decision "where it grows next", put to 0.62-t25 in TAKEN, is not in this release.
3. **Three items TAKEN-v0.62-t24 put to 0.62-t25 are not in it and not re-dated** (C2): S2 (a SILT voice renders on
   under a closed AMP envelope, "to be read first"), the cheaper ORGAN copy, FASCIA's room. No `TAKEN-v0.62-t25.md` yet.
4. **MAIN IS OFF is a sign, not a cure** (C3): with stock's default (INT TO MAIN AUTO) and a computer on the USB port
   the recorder's MAIN still records nothing. Now the screen says why. AUTO with a host is read from stock's code, not
   yet seen on a unit. The REC TRIGS view's new line is drawn by no scenario.

What a tester will meet: FLUID's drips and MORPH's fragments without the click (measured: the sharpest corner 55.7x ->
2.7x on FLUID's init, 84.7x -> 10.1x on FLUID MORPH 110, 169.5x -> 9.9x on FLUID TREMO, 6.3x -> 1.5x on FIBER MORPH
80); TREMO on FIBER 27 dB louder than it was (saved sounds too: the manual says so); a SILT note after another material
13.3 ms late, not 10.7; the recorder naming INT TO MAIN when MAIN is held down.

## Findings

### B1. TREMO: lifted on FIBER, still far down on the other three, and FIBER itself is 8.5 dB under BOW (run on the model)

`silt/live.py:559`: `TREMO_BITE` acts only for `gest == 3 and mat == 0`. `scripts/silt_faults.py` here, seed 0, note
60, velocity 127, 1.5 s held (peak / rms in dB re full scale):

| panel | before (switches 0) | 0.62-t25 | the same material, BOW |
|---|---|---|---|
| FIBER TREMO | -34.3 / -51.9 | **-10.6 / -24.5** | -2.1 / -7.8 |
| SILT TREMO | -21.0 / -32.4 | -21.0 / -32.4 | (not run) |
| SKIN TREMO | -16.9 / -32.5 | -16.9 / -32.5 | -1.7 / -10.0 |
| FLUID TREMO | -19.7 / -35.7 | -19.7 / -35.7 | -3.0 / -10.1 |

So after the fix a player who turns GEST to TREMO loses 8.5 dB of peak on FIBER, 15.2 on SKIN, 16.7 on FLUID. A
tremolo's rms is lower by nature (it is strokes); its peaks need not be. This is last review's S1 (deferred to the
owner's ear), and the fix shows the cause on FIBER was the bow's 0.28 s attack against a 25 to 83 ms stroke. **Asked
for:** either the same reading of the other three (is their TREMO quiet for the same reason: an attack longer than the
stroke?) or one line in the known issues that TREMO is quiet on SILT, SKIN and FLUID, so a tester does not report
"TREMO fixed? not on SKIN". The unit test asks only for 8x the old rms (18 dB): it would pass at -34 dB rms.

### C1. `fascia.asm`: 2,800 bytes before the build stops (computed)

From `sharc_code.json` and `dsp.py`: `fascia` 138,282 -> **139,024 bytes** (+742: SILT's fixes; F177 cost 0), ends
0x200dd310; with its 256 bytes of NOPs, **2,800 to `ORGAN_TABLES_L2`** (`organ-l2.md` says the same). The last four
releases took 1,122, 368, 742: four more like this one and a fix will not fit. TAKEN-v0.62-t24 answered C1 with "where
it grows next is for 0.62-t25". It is not in 0.62-t25. Not a risk to a unit (the build refuses); a risk to the freeze's
last fixes, the deferred ones above all (F147's family "costs DSP bytes"; S2; LEV on a line in the other engines).
**Asked for:** the decision, or its date, before the next fix that needs it. `park`: 2,090 -> 2,092 bytes (the new add
is one short instruction longer); the commit says "byte for byte" of the auditor's trial, which I could not check.

### C2. Three promises for 0.62-t25 that 0.62-t25 does not keep (read)

`docs/qa/TAKEN-v0.62-t24.md`: S2 "**taken for 0.62-t25, to be read first**" (a SILT voice goes on costing 2 to 10 s
under a closed AMP envelope: can the walk see stock's envelope or the freed voice); C2's cheaper copy "deferred to
0.62-t25"; C1 above. None is in the diff, none is re-dated, and the release's own TAKEN file is not written yet. The
charter's rule is that a deferred item names its release. S2 matters most: it is the one that gives every engine with
a tail its time back, and it was found as a B.

### C3. MAIN IS OFF (read; the box's 30 states are the scenario's, not run here)

- **Right as read:** `main_is_off()` is stock's own rule (0x80005361 is 0, or 1 with 0x80005360 set) and is only true
  with SRC MAIN. In the box it takes the middle line when ready and armed; after a take the result line (SAVED n) keeps
  its place over INT TO MAIN. `emu_rectext.py` holds exactly the states that must say it against those that must not,
  and that nothing leaves the box.
- **Assumed:** AUTO with a host. TAKEN says so ("a unit with a USB host still to confirm"). If stock's byte means
  "a host is attached" and the unit's mix is in fact still on, the recorder now says MAIN IS OFF over a take that is
  fine. One tester with a cable settles it: worth asking in the announcement.
- **Never drawn by a test:** `smp_page.c:3575`, the REC TRIGS view's second line, "MAIN IS OFF: INT TO MAIN". It is 24
  characters, the same count as the longest line already there ("[TRIG] PLACES A ONE-SHOT"), so it should fit; no
  scenario shows it. It also stands before ARM OFF and the trig counts for as long as the setting holds, so on a
  track whose SRC is MAIN those two are never seen while INT TO MAIN is off. Right order, I think (the take would be
  silence); said so it is a decision.
- **Nothing while it records.** State 2 (recording) draws as before: a take started by ON PLAY with MAIN off runs
  its length with a flat meter and no word. The armed screen said it first, so minor.
- **The question nobody asked:** why is our MAIN tap after stock's mute at all? AUTO is stock's default, and a unit
  on a computer's USB is the common case: for those players SRC MAIN is silent until they change a stock setting. A
  tap before the frame word +0xa7e is applied (or the sum of the tracks' buses, which we already have for BUS) would
  make MAIN record whatever the setting. A proposal, not for the freeze: half a day with the runner's `metro` scene.

### C4. The three SILT fixes: right on the model; what their tests leave open (run)

Measured here (the corner: the largest second difference over its own 99.9th percentile; `silt_faults.py`, seed 0):

| panel | before | 0.62-t25 |
|---|---|---|
| FLUID (init) | 55.7x | 2.7x |
| FLUID MORPH 40 / 80 / 110 | 35.3 / 28.2 / 84.7x | 2.9 / 5.1 / 10.1x |
| FLUID TREMO | 169.5x | 9.9x |
| FIBER MORPH 40 / 80 / 110 | 1.5 / 6.3 / 3.4x | 1.5 / 1.5 / 2.7x |
| SKIN MORPH 40 / 80 / 110 | 3.1 / 2.4 / 2.0x | 2.4 / 2.5 / 1.3x |

- **Level is kept.** Over four seeds FIBER MORPH 20 and 40 are within 0.2 dB rms of before, seed by seed (MORPH 40:
  -8.8, -8.8, -14.8, -14.8 against -8.7, -8.7, -15.0, -15.0). Seed 0 alone shows 7 dB between old and new at MORPH 40:
  that is the draw (the same panel moves 6 dB from seed to seed, last review's S1), not the fix.
- **The strike's size is kept**: `drk` takes a tenth of the strike, loses a tenth a sample, through a one-pole of the
  same tenth: the sum into `drive` is the old single sample's, by the arithmetic.
- **What is left at 10x** (FLUID MORPH 110, FLUID TREMO) is under the test's own bound (15x) but five times a clean
  panel's. Not a click by the number; the owner's ear on those two panels decides.
- **`drips_overlap` has no bound** (`test_silt_program.py` FAULTS: corner `None`). The case DRIP_FREE exists for (four
  drips sounding, a fifth drawn) is held to the model bit for bit, and shown to differ from before, but nothing says
  it does not click. When all four sound, the quietest is cut and its sine restarts at 0: a step of that drip's
  amplitude times its sine, smaller than before, not nothing. A bound there, as the other two have, is one number.
- **`mo_g` glides only while MORPH is over 0.01** and is not set at a strike: a note after MORPH was at 0 starts its
  glide from the last fragment's pitch of minutes ago (up to 350 cents x MORPH squared, gone in 8 blocks). Inaudible, I
  expect; a reader should know the word is not a note's.
- **The three new words and `spare` move the voice's layout by four** (`MIR` 132 -> 136): `assert MIR % 4 == 0`
  replaced `== 132`. Read: the copy's two forms both take `MIR`. The auditor ran every branch; nothing to add.

### C5. PARK's sum: holds for every single change, not only the eight steps its test tries (run)

`test_park_sums.py` moves each of the 43 settings by eight step sizes. Run here over **all 65,535 changes of each of
the 43 settings**, even and odd tracks, six random pages each (33.8 million single changes, `park_pairs.sums`): **none
unseen.** The assembled code against `sums` is the runner's `park` scene (not run here). The sum is the DSP's alone
(nothing saved, no ColdFire copy found by grep), so an older project meets nothing. `R3` is free at that point (it is
written on the next line). Sound.

### C6. "Every DSP jump reaches loaded code": what it is, and the 139 it does not look at (read)

- The build-time check (`dsp.py _check_calls_land`) is over the nine jumps patched into stock; "loaded" means six
  bytes that are not all zero. It fails closed (a read that throws counts as empty). It would not tell a jump into
  the wrong object from a right one: it is a check for a missing object, as its comment says, not for a wrong address.
- The unit test is over absolute literals in our sources (3,007 distinct targets counted here by its own expression,
  1,801 in `fascia.asm`). There are also **139 indirect sites** (`JUMP (M14, I12)`, 113 in `fascia.asm`). Read: all
  are `dsl.call`'s returns, their address a label the assembler resolves inside the same object, so they cannot leave
  loaded code. Nothing to fix; the commit's "every" is "every absolute one", and a table of code addresses, if one is
  ever added, would be outside the check.
- `LOADED` in the test is a list kept by hand beside `objects()`: a new object is unchecked until someone adds it.
  Derive it from `objects()` (every name with an `.asm`), or let `test_ungated.py`'s way keep it whole.

### C7. Small things (read)

- `silt/live.py:87`: the comment on `CLEAR_WAIT` now holds three dates and two prices in one line and still says "768
  the most that keeps such a block inside dlall's P/32": true of the 12-27 price, not of today's. One sentence.
- The manual says "about 14 ms"; it is 20 blocks, 13.3 ms. Fine.
- `silt_faults.py`'s docstring still says the three "click" and "is near silent": it is the script that shows they no
  longer do. And `play(seed=None)` gives seed 0 for `None` and for 0: say so or take `seed=0`.

## The gate for this change

Each fix brought its check in the same commit, each with a control that fails: the four SILT cases (without the switch
the model plays something else), `test_park_sums` (the old sum misses slots 51 and 50), `test_dsp_calls_land` (a zeroed
object is refused, twice), `rectext`'s 30 states (those that must not say it). Both new unit files are in `ship_gate.py
TESTS`. Nothing widened or loosened that I could find. Missing: a bound for `drips_overlap` (C4); the REC TRIGS line
(C3); TREMO on the other three materials (B1).

## Time and memory

`fascia` 138,282 -> 139,024 bytes (+742), 2,800 left; `park` 2,090 -> 2,092; every other object the same (from
`sharc_code.json`). **No cycle and no room in the image was measured by the review.** From TAKEN-stability (the build
session's and the auditor's runs): a waiting SILT clear 38,100 to 39,200 -> 33,100 cycles a block with memory priced.
The fixes' own cost a block (the glide: 3 operations a block; the drip's spread: 5 a sample on FLUID; the search: 4
compares a drip) is not in TAKEN: read, not run.

## What nobody asked

**To come in a second commit** (the 45 minutes): JUNCTION's DSP half, on its model, from the player's seat (its hats'
report is the oldest unexplained one), the charter's questions, and the users' reports with their causes.

## Optimizations

None done. Proposed: the MAIN tap before stock's mute (C3), half a day, after the freeze.

## For the build session

1. B1: TREMO on SILT, SKIN, FLUID: the same reading as FIBER's, or a line in the known issues.
2. C1: where `fascia.asm` grows next, or the date of that decision.
3. C2: `TAKEN-v0.62-t25.md`, with S2, the copy and C1 re-dated.
4. C3: AUTO with a host asked of a tester in the announcement; the REC TRIGS line in a scenario.
5. C4: a corner bound for `drips_overlap`.
6. C6: `LOADED` from `objects()`.
7. C7: the three comments.

## Not checked

No gate step, no runner scene, no emulator scenario, no build (no stock file): so not the image's size, not the
assembled SILT against its model beyond the unit test's DSL run, not `park.asm` against `sums`, not a pixel of the
recorder's screens. Not the unit: how the three fixes sound, TREMO's new level in a mix, MAIN IS OFF with a real host.
