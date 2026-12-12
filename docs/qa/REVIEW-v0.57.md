# REVIEW v0.57 (`rc/v0.57` at `419394ff`, against the tag `v0.56`)

Reviewer's pass of 2026-12-12 (fired with no message: the newest `rc/*` with no review was taken). Advisory: the
build session decides every item.

**How this pass was made: by reading only.** This session had no stock firmware, no emulators and no selas, and the
private bench was not granted to it (see section 7). Nothing below was run on the SHARC runner or the ColdFire
emulator. What was run: `pytest test/test_guard_words.py` (4 passed) and text searches of the generated assembly.
Every finding says "read" or "assembly scanned". **No cycle count, level or image size in this report is a
measurement**; where arithmetic is done on the source's own constants it is marked as arithmetic.

## 1. Headline

Nothing found that could harm a unit or lose data (grade A: none, by reading the diff).

Five things a player or the owner would meet, most important first:

1. **The new `WIPE n` on the FUNC line can never move** (W-B1): nothing in RIFT's DSP writes the word it shows.
2. **A voice the last resort leaves out can stay out until its next note** (G-B1): the budget's test reads WHOLE,
   which is no longer capped or eased and is only measured again when the voice runs.
3. **The 64-in / 34-out chop is still there under BUDGET, in a narrower band** (G-B2): a voice that the kept
   window has just shown to fit is rested for a margin it did not need. This is a named candidate for Q-R-13's fades.
4. **The three FUNC lines are longer than any line this page has drawn** (S-B1), and the gate draws only their
   shortest forms.
5. **BUDGET went on by default with f23 run on two of the machines that have no deadline of their own** (T-B1);
   `TAKEN-stability.md` set "every walk machine" as the condition.

## 2. Findings

### W-B1 (B; read, and the assembly scanned): `WIPE n` is fed by a word nothing writes

- The FUNC line's `WIPE %d` is `smp_blown_count` (`csrc/sampler/smp_page.c:2418`), which is the idle packet's unit 22,
  `guard.BLOWN_COUNT` (`0x2DE0C0`).
- The only code that adds to `BLOWN_COUNT` is `perc.program.out_guard` (`src/dnfw/perc/program.py:649`), the
  Machinedrum/PERC voice's guard. RIFT's `perc.asm` is the chain head only (`waverider/dsp.py:700`).
- In the committed objects, `0x2de0c0` appears once in all of `csrc/waverider/sharc/*.asm`: `smp.asm:1810`, a read
  (the idle packet). No write.
- The wipes this release is about do not count: `fascia.program._sanitize_slot`'s `bad()` (`fascia/program.py:4199`,
  every walk machine, SMEAR, and from this release the sample machines) and `mverb.program.MG.wipe`'s `bad()`
  (`mverb/program.py:195`).

What follows from it:

- A player whose voice or plate was wiped reads `WIPE 0`: the instrument says nothing happened.
  `docs/stability/finite.md:19` ("a report then says 'a voice was wiped'") is not true of this tree.
- The gate's FUNC-line check passes because `emu_settings.func_line` writes `smp_blown_count` by hand.
- The soak's check "nothing wiped (BLOWN_COUNT 0)" (`scripts/sharc_waverider_m5.py:6648`) cannot fail on RIFT. It
  has no negative control and needs one.

Fix (small): load, add one, store `BLOWN_COUNT` in both `bad()` bodies (and `BLOWN_INFO` = slot | type in the
sanitizer's, so SysEx DIAG names the slot). Then: runner `sanitize` and `mverb` require the count to move, and the
soak's check gets a control (one poked NaN must move it). The image's room for these instructions was not measured here.

### G-B1 (B; read): a voice left out by the last resort is never measured again until a strike

`guard.py:806-831` (`budget_sounding`). Under BUDGET a sounding voice on a block with no strike has one test:
`now + WHOLE x 1.25 > HARD`.

- WHOLE is written only in `after()`, on a block the voice ran (`guard.py:1051`).
- `skipped()` eases the cost word only (`guard.py:1321-1336`); the comment at 1051 says so: "eased never".
- `budget_sounding` masks WHOLE with `COST_MASK` and does not apply `COST_CAP` (`guard.py:818-819`). v0.56's test
  capped the cost word at `COST_CAP` (`guard.py:793-794`) and eased it a quarter on each of the first left-out
  blocks, so a voice was tried again.
- The rest's kept window tests the same WHOLE (`tested()`, `guard.py:919-932`), so it does not re-measure either
  unless WHOLE x 1.0 happens to fit.
- `STEAL_AT` is `1 << 30`: nothing ends the voice.

So: a held note whose cost rose (a knob, an LFO: F23's case) and did not fit is left out, correctly. When the knob
comes back down the voice still does not run, because WHOLE holds the heavy block and a voice that does not run is
not measured. It stays silent, cycling rest and a failed kept window, until its next note (a strike block uses the
ordinary test and rewrites WHOLE). On a drone (STRATA at DETH 127, a held ORGAN chord) that is "the note died and
never came back". The same holds for one over-long measured block from any cause.

f23 tests light then heavy. Nothing tests heavy then light.

Fix, either: ease WHOLE in `skipped()` as the cost word is eased (stamp kept), with `COST_CAP` applied where it is
read; or, on a voice coming back from a rest, test with the eased cost word for one block so it is measured. Scene:
f23 with a third phase (the light knobs again at block 60, at an ENTRY where the heavy voice did not fit): the voice
must sound again within REST_HOLD + a few blocks.

### G-B2 (B; read): the chop band survives BUDGET

Two different thresholds are applied to the same voice:

- outside a kept window: `now + WHOLE x 1.25 > HARD` (`budget_sounding`);
- inside the REST_KEEP window after a rest: `now + WHOLE > HARD` (`tested()`, no quarter).

A voice with `now + WHOLE <= HARD < now + WHOLE x 1.25` therefore runs every block of its kept window (64 blocks,
ending under HARD each time), is left out when the window closes, is armed at once (RECENT was set to the window's
end by `back()`, `guard.py:890-894`), rests REST_HOLD, and comes back for another window. That repeats for as long
as the voice sits in the band: about 64 blocks in and 34 out, with CLICKLESS's fade each way.

- By the charter this is a protection that triggers needlessly: the voice has just fitted for 64 blocks in a row.
- The band is a quarter of the voice's WHOLE wide (arithmetic on the source's constants, not a measurement).
  v0.56 had the same mechanism with a wider band (LIMIT outside the window, HARD inside), so BUDGET narrows it and
  does not remove it.
- **It is a named candidate for Q-R-13's fades**: periodic, a little under 100 blocks long, on voices that mostly
  fit, on a project whose stock tracks push ENTRY up. If the owner's fades have a steady rate near that, this is
  the cause; if they are irregular, it is not. Until then Q-R-13 stays "likeliest cause, unconfirmed".

Fix: one threshold with hysteresis. For example the quarter is asked only when the cost word rose since the last
block (F23's case), or a voice that ran its whole kept window with `KILLS` unmoved keeps the window's test until its
WHOLE rises. Scene: `grest` at an ENTRY inside the band, the pad's row must not alternate.

### S-B1 (B; read, counted, not drawn): the FUNC lines are longer than anything the page has shown

`csrc/sampler/smp_page.c:2394-2419`, all centred at x 64 in the 4 x 5 label font. The longest lines this page drew
before are 25 characters (`UP/DN ROW L/R SET NO BACK`, `LEAVES A VOICE OUT BEFORE`). The new ones, counted:

| line | with the owner's own project numbers | characters |
|---|---|---|
| 1 | `TRK 113K LIMIT 270K LO 150K` | 27 |
| 2 | `ENTRY 222K WORST 3K DROP 0` / with a negative WORST and two-digit DROP | 26 / 29 |
| 3 | `DEADLINE 12 WIPE 0 TAIL 193K` | 28 |

DEADLINE and DROP count since power-on up to 65,535, so line 3 reaches 32 characters and more.

The gate's `emu_settings.func_line` draws `TRK 0K`, counters of 0 to 3 and a 2-digit tail: the shortest forms. It
checks only that the screen changes when a word changes, never that a line fits. The owner's rule is that nothing
overflows or touches. I could not draw the screen here, so whether 26 fits is not known to me; 29 and 32 would need
under 4.5 and 4 pixels a character.

Fix: shorter words (`DL`, `WP`, `TL`), counters shown to 999 at most, and the gate's step drawn at the longest
values with the first and last pixel columns required blank.

### T-B1 (B; read): BUDGET's default-on condition was not met as written

- `docs/qa/TAKEN-stability.md` (F23): "The auditor's per-machine scene (every walk machine, cost raised mid-note by
  its heaviest knob ...) taken as the gate for BUDGET on by default".
- `step f23` (`scripts/sharc_waverider_m5.py:5990-6046`) runs SPALL and CONTOUR. The source says nine machines have
  no deadline of their own inside a block (`guard.py:821`). STRATA, ORGAN, LIGATURE and the FX machines are not run.
- f23 passes when the voice is silent throughout: `heard_blocks` is reported, not judged. At ENTRY 150,000 the
  voice should be required to sound.
- `step jorgan` (`:6140`): `good = ... (not judged or kills or all ducks == 0)`. One deadline kill anywhere at K 2
  passes a chord that ducks. And the step has no control that fails inside the gate: with BUDGET off it reports and
  does not judge, and the gate never runs it with BUDGET off.

Proposed: f23 over every walk machine without a deadline, with a "heard" requirement at the lowest ENTRY; jorgan
without `or kills` (or with the kills attributed to a track that is not the chord's); a negative control for jorgan
(the same scene with the test's HARD poked down to LIMIT must duck).

### G-C1 (C; read): GUARD LOOSE no longer differs from SAFE on a sounding voice

`_floor_after_mode` applies LOOSE's easing to R9 (`guard.py:805`), then `budget_sounding` replaces R9
(`guard.py:827-829`). Under BUDGET a sounding voice with a current WHOLE is tested the same on SAFE and LOOSE.
LOOSE still acts on strike blocks and on a slot with no stamped WHOLE. For a heavy voice LOOSE can now be stricter
than v0.56's LOOSE (v0.56 took a quarter off the expectation against LIMIT; BUDGET asks WHOLE x 1.25 against HARD).

The settings page still says `LEAVES A VOICE OUT LATER:` / `MORE VOICES, MAY CRACKLE`. Either the manual and the
page say what LOOSE does now, or LOOSE drops the F23 quarter. Not checked: whether any guard scene runs LOOSE under
BUDGET.

### M-C1 (C; read): the plate's wipe threshold is assumed, and a false wipe is silent

`mverb.program.MG.wipe`: any output sample of 64 or more resets the whole instance (silent while its lines clear).
64 is the voices' threshold. The plate sums sixteen sends and has a long decay; the runner's cases feed noise at 0.3.
No scene shows the largest honest output (hot sends on many tracks, DEC at its longest) and how far under 64 it is.
A false trigger would be the reverb dropping out mid-performance with no sign (W-B1). Proposed: that scene, and the
count.

### K-C1 (C; read): the `memmap` gate step

- It reads each part's record by file name (`gate_sharc.memmap_files`, `out/memmap/part_*.json`). A record is not
  tied to the pass that made it: where a part's pass is reused, the file on disk may be from another tree's run.
  Proposed: the record carries the sha256 of the objects it traced and the merge refuses a record that does not
  match this build's `sharc_code.json`.
- `ship_gate.py:5021`: with `sharc_box` empty the step is skipped without a line. Proposed: skipped is a failure.
- No negative control runs in the gate (the LONGHAND proof on v0.55's tree was a one-off). Proposed: the merge run
  once on a record with one word moved outside its footprint, which must fail.

### X-C1 (C; read): the sanitizer on a sample machine's slot

`fascia/program.py:4162-4166` adds the sample machines to the sanitizer's test. `_sanitize_slot` zeroes the block and
resets the walk's last-type word, RUBBER's magic and SILT's clean bit. It does not touch the sample voice's own
state. `finite.md:10` names "their own state" as a place a non-finite value can live. If it does, the slot is
zeroed on every block and the track is silent with nothing shown; what ends that (the next note?) is not stated and
runner `sanitize` pokes the buffer, not the voice's state. Question for the build session, not a confirmed fault.

### Checked and found right (by reading)

- `DROP n`: live. `0x2de170` is written by `keep_struck`'s copies in `fascia.asm`, `smear.asm` and `smp.asm` and read
  at `smp.asm:1931`; the ColdFire's `v[64]` holds unit 44; `test_guard_words` passes and declares the alias.
- F21's `QUIET_N`: zero at load, but the walk writes it before its first slot on every block
  (`fascia/program.py:4288-4295`), and all four `quiet_rest` callers are in the walk.
- The sanitizer runs after the sample voices and SMEAR (`smp.asm`, `smear.asm`, then `fascia.asm`'s walk, its
  `sanitize` at `:4510`), so F10's added types are scanned on the block they were written.
- F9's bit clear (`OR` then subtract) clears the slot's bit whether it was set or not.
- The sine over the link: asserted against `TABLE_AREA`; `test_waverider_dsp` holds its bytes in `link_tables`.
- BUDGET never asks more than v0.56's SAFE on a non-strike block except through the missing cap (G-B1): HARD is
  never under LIMIT (`tail_limit`).
- The settings step's floor went from 37 checks to 53: tighter, not looser.
- The soak is seeded (`random.Random(seed)`, seed 1).

## 3. Time and memory

Not measured (no bench). No ledger numbers for this release from this pass.

- The last image size written in the tree is 1,047,194 of 1,048,575, at `53f659e9`, before F9, F10, F21, DROPS and
  BUDGET added code. The current figure is not in the tree; it should go in `FIRMWARE.md` with the release, and it
  decides whether W-B1's and G-B1's fixes fit.
- New work on every block: the sanitizer's added type compares (one per sample and Monomachine type, each of 16
  slots), the plate's 64-sample scan, the walk's `QUIET_N` lines, `budget_sounding` on every non-strike slot.
  A6 in `TAKEN-stability.md` ("what runs after the walk inside our time: to measure") is still open, and under
  BUDGET sounding voices may now run up to HARD on ordinary blocks, so that measurement matters more than before.

## 4. What nobody asked

**The subsystem taken: the guard and the voice budget**, as it stands with BUDGET on (the owner's ducking report and
Q-R-13 are both there). Next in turn: the sampler's pages, lists and naming (two open bugs sit there: a sample not
triggering after CLEAR and reload, and loud +DRIVE previews).

The questions:

- **Does stock have this, and is ours weaker?** Stock steals a voice at note-on. Ours still decides block by block
  whether a sounding voice may run. Stage 1 part 1 moves that decision from LIMIT to HARD; it does not yet make an
  admitted voice safe from being thinned. The owner's rule (steal the oldest, with a fade) is not in this release,
  and the release note should not say the budget is.
- **Measured or assumed?** Assumed: the quarter on WHOLE (taken from `grow 2`; run on two machines), HARD's P/16,
  the plate's 64, the time our code needs after the walk. Owner's to choose: QUIET's one second. What the player
  loses when the quarter is wrong in the safe direction is G-B2.
- **How often does a protection trigger when it need not?** Not measured. G-B2 gives the mechanism; a runner row
  count of rests begun on a voice whose last 64 blocks all ended under HARD would give the number.
- **What can never be seen?** A sanitizer wipe and a plate wipe (W-B1). A voice stuck out under G-B1 shows the CPU
  mark only while its cost word stays above `AUDIBLE_COST`; the cost word is eased on the first left-out blocks, so
  the mark's test should be checked on a long stuck voice.
- **F21 against F18.** Any left-out voice on the last block, a struck note kept one block included, sets the quiet
  count back to 64. On a busy project F18's one second therefore rarely applies. That is the stated trade; how
  often it flips was not measured.
- **Never tested because the builder wrote the test:** heavy then light (G-B1); a voice inside the band (G-B2);
  LOOSE under BUDGET (G-C1); seven of nine machines in f23 (T-B1); the FUNC lines at real widths (S-B1); the WIPE
  count from the DSP (W-B1).
- **A simpler way?** A sounding voice now meets three tests (WHOLE x 1.25 and HARD; WHOLE and HARD in a kept
  window; the cost word and LIMIT when WHOLE's stamp is another machine's) and keeps two cost words with different
  easing. One word and one test with hysteresis would remove G-B1 and G-B2 together. Proposed, not started: a few
  hours of session time with its scenes.

The users' reports, each with a cause (from `CLAUDE.md`'s open list and the 2026-12-11 assessment, which has no new
RIFT bug; the bench itself could not be read):

| report | cause |
|---|---|
| Q-R-13 fades (FASCIA, STRATA; SILT, SPALL at times) | candidate named: G-B2's band; the owner's FUNC photos decide |
| The owner's ORGAN chord ducking beside six JUNCTION tracks | the LIMIT test on a sounding voice; BUDGET's part 1 is the fix, by the build session's jorgan rows (not re-run here) |
| The tester's v0.48 video (FASCIA silent on alternate MACHINE SEL picks) | **unexplained** |
| A sample not triggering for a while after CLEAR and reload | **unexplained** (not read in this pass) |
| +DRIVE previews very loud | **unexplained** (not read in this pass) |
| Slight distortion on a sample | **unexplained** |
| Click when switching machines | named by the build session: no fade at a machine change (F11, planned) |
| JUNCTION hats and cymbals glitch | **unexplained** |
| Q-R-10 (MAIN records nothing with USB attached) | **unexplained** |
| SPALL: some LFOs do nothing | named by the build session: the NO_LFO slots; waits on which destinations |
| FUNC + knob does not step in semitones on RIFT's pitch knobs | a stock behaviour ours lacks; taken as a parity bug |

Six recurring reports have no cause. By the charter each is a grade B finding by itself.

## 5. Optimizations

None done (nothing could be measured). Proposed:

- The sanitizer's type test as one mask: a 32-bit word with a bit per sanitized type, shifted by the slot's type and
  tested once, in place of one compare per type on each of 16 slots each block. Bit-exact. Saving not measured.

## 6. For the build session

1. W-B1: count the wipes in `_sanitize_slot` and `MG.wipe`; correct `finite.md:19`; a control for the soak's check.
2. G-B1: ease or re-measure WHOLE; apply `COST_CAP` where `budget_sounding` reads it; the heavy-then-light scene.
3. G-B2: one threshold; the in-band `grest` row.
4. S-B1: shorten the three lines, clamp the counters, draw the longest forms in the gate.
5. T-B1: f23 on every machine without a deadline, with "heard"; jorgan without `or kills`, with a control.
6. G-C1: say what LOOSE does now (page text, manual), or take the quarter off on LOOSE.
7. M-C1: the plate's loudest honest output against 64.
8. K-C1: tie memmap records to the build; skipped is failed; a negative control.
9. X-C1: say what ends a sample voice whose own state is non-finite.
10. `FIRMWARE.md`: the image's size as preflight prints it for this tree.
11. The release note: stage 1 part 1 only; Q-R-13 not claimed fixed.

## 7. Not checked

- Anything that needs a run: bit-exactness of the regenerated objects, every runner scene, the ColdFire steps, the
  screens as drawn, DSP time, the image's size. The session had no stock image, emulators or toolchain.
- **The private bench (`De-Pattern/DN2-Rift-bench`) was not granted to this run**, so `feedback/LATEST.md`,
  `RESUME.md` and the `TAKEN-<date>` files were not read. The user reports above come from this repository and the
  2026-12-11 assessment only.
- The regenerated `fascia.asm`, `smp.asm`, `smear.asm` and `mverb.asm` were not read line by line (searched only).
- `scripts/sharc_memmap.py`, `scripts/emu_reselect.py` and the runner's `soak` and `mswitch` bodies beyond the
  lines cited; `docs/memmap*.json`'s entries; the manuals' PDFs.
- Whether a reused SHARC part leaves `sharc_box` filled (K-C1's second point depends on it).
- Part 2 of the pass is complete as far as reading allows; nothing further is to come from this session.
