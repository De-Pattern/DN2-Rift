# Release review, second pass: v0.60 (rc/v0.60 at `1d724bf1`, against the first pass's `d6ed64a7`)

Reviewer's pass of 2026-12-15, a fresh session, fired at 16:26 UTC, two minutes after `1d724bf1` reached `rc/v0.60`.
**No message came with the firing.** Every `rc/*` branch already had its review (but v0.31's, long shipped), so by the
letter of the task there was nothing to take. I read the firing as the build session asking for the new rule to be
looked at before the gate, because `rc/v0.60` had moved four commits past what `REVIEW-v0.60.md` covers. If that
reading is wrong, drop this file: it changes nothing in the first report. The charter says one pass a release; this
one is bounded to the four commits `d6ed64a7..1d724bf1` and does not redo Part 2.

**Reviewed by reading only.** The bench repository is not attached to this scheduled task (GitHub refused it), and
the generators do not import here (`dnfw.md.rom` wants the files that live beside the repo). **Nothing below was run
by this review**; every number is counted from committed files or quoted with its source. Each finding says what to
run.

The diff: `guard.FSTRIKE_SAME` with `fascia.program.panel_fp` (38 instructions more in `fascia.asm`), the words CUTFP
and FPW with their footprint entry, `guard.STRIKE_SILENT` (off), `fsingle`'s start rule and its "every" row, `fprof`
(a probe), `TAKEN-v0.60.md`.

## 1. Headline

- **Nothing found that could harm a unit.** The new code reads 84 bytes of the frame copy inside the slot's own track
  record (in bounds for track 16 too) and writes CUTFP[t] and FPW, both inside the footprint entry
  `0x200a7400..0x200a7444`. Admission's line and FASCIA's deadline are untouched. By reading.
- **The fix holds only for a patch whose panel stands still (2G-B1).** The fingerprint is taken from the frame, and
  the frame carries the values *after* LFOs, p-locks, slides and the performance modulators
  (`docs/engine-state.md`: "the DSP never hears the word LFO"). A heavy patch with any of those on any FASCIA control
  has a different fingerprint at its next strike than at its cut, is taken for "another patch", and is struck and cut
  again: G-B1 / F61 back, for the players most likely to have a full project. `fsingle`'s new row cannot see it: it
  strikes the same static panel every time.
- **The fingerprint also takes in words that are not FASCIA's (2G-B2):** slot 66 (Filter Type), slot 65, and slot 67
  on even tracks or slot 25 on odd ones. Anything moving there breaks the match the same way.
- **Two things `TAKEN-v0.60.md` says were built or taken are not in the tree (2T-B1):** the two-track row (a held
  vibraphone beside the snare, F61's second half) and G-C2's STRATA scene.

## 2. Findings

### 2G-B1 (B, to run on this tree): a modulated heavy patch is "another patch" on every note

`src/dnfw/fascia/program.py` `panel_fp` (line 4137), called every block before `G.around` (line 4565);
`src/dnfw/perc/guard.py` `own()` (line 876) and `cut_on()` (about line 1248). Read; the generated code checked against it
(`fascia.asm` lines 204 to 223, 41768 to 41778, 42164 to 42170).

FPW is the sum of the 21 words at `FRAME + 220 + 146 t` (aligned down), this block. CUTFP[t] is FPW on the block the
slot's FASCIA voice was cut. A strike is held to v0.59's rule only when the two are equal. `TAKEN-v0.60.md` records
that the cut lands on the block *after* the strike block, so the two sums are always taken on different blocks.

What the frame holds: `docs/engine-state.md` ("What the frame is, measured") and `docs/STATUS.md` line 64: modulation
is generated and applied on the ColdFire, and the frame carries the modulated values of indices 25 to 99.
`fascia/machines.py` lines 6 to 7: FASCIA's controls are "p-lockable, LFO destinations, slid"; 29 of the 32 are LFO
destinations (`NO_LFO` names the other three). So, for a patch whose strike does not fit:

1. **An LFO on any FASCIA control** (or velocity, mod wheel, aftertouch routed to one): the sum differs block to
   block. Every strike sees a fingerprint that is not CUTFP's: `FSTRIKE_OWN`, struck and cut, a tick on every note,
   and by F61 two crushed blocks of a voice held on another track. Exactly `d6ed64a7`'s behaviour.
2. **A parameter slide, or a knob being turned** while the pattern plays: the same, for as long as it moves.
3. **P-locks that differ between trigs**: each change of the locked panel is one tick (the cut then stores the new
   fingerprint). Two alternating locks tick on every note; one accented step in sixteen gives two ticks a bar (the
   accent, and the first plain note after it).

Not measured by anyone: `fsingle`'s "every" row passes `pnl = (first, 60.0, 1.0)`, the same panel on every strike
(`sharc_waverider_m5.py` line 6355). **To run:** that row with one continuous control stepped by 1 each block (an
LFO), and again with the control alternating between two values strike to strike (locks). By reading, both give 7 cut
pieces of 7, and the first should also be run with a held vibraphone beside it.

Against v0.59 this is a regression only for a heavy, modulated patch on a full frame (v0.59 was silent there); against
`d6ed64a7` it is strictly better. It is graded B because that player is the one the rule was written for.

A way out, for the build session to judge (not built here): the rule does not need to know the patch, only **whether
this strike weighs what the cut one did**. Fingerprint what decides the weight and nothing that an LFO sweeps
smoothly: the decoded choices (TYPA, TYPB, BODA, BODB, CTYP, XMOD as `(knob * n) >> 7`, so a wobble inside one option
does not move it) and, if `fprof` shows stages that switch on from 0, one bit each for "this control is not 0". Six
halves instead of 21 words, so it is cheaper too (2G-C1). Whether those controls do decide a strike's cost is the
thing to measure first; `fprof` is the tool, and I could not run it.

### 2G-B2 (B, by reading; the cause of a miss nobody would find): the window is wider than the panel

`panel_fp` sums words, not the 32 controls: `PANEL_LO` to `PANEL_HI` is slots 26 to 64, rounded out to whole words,
plus one word. With `146 t` odd tracks are 2 bytes off a word boundary. Counted from `fascia.asm` (base `0x25c568`,
count `0x15`):

| track | frame bytes summed | slots |
|---|---|---|
| even t | 220 to 303 | 26 to 67 |
| odd t | 218 to 301 | 25 to 66 |

Inside it and not FASCIA's: slots 27, 31, 33, 37, 39, 46, 61 (machine records FASCIA does not use), 65 (no group owns
it, `docs/fx-master-modulation.md` line 2468), 66 (Filter Type, same file line 2478), 67 (a filter word; the filters
sit at 66 to 68, line 2437; I did not establish which control it is) and 25 on odd tracks. If any of them moves on a
FASCIA track (a filter control under an LFO would be the common one, if 67 is one), the patch reads as changed with
its 32 knobs untouched, and only on even tracks. **To check:** what slots 25 and 67 carry on a FASCIA track. Summing
the 32 slot halves, or the choices of 2G-B1, ends the question either way.

### 2T-B1 (B): the release's own record says two tests exist that the tree does not have

`docs/qa/TAKEN-v0.60.md`:

- The design's runner list ends "a two-track row (a held vibraphone beside the snare) every vibraphone block clean".
  "Built" reports the bell rows and the "every" row only. `fsingle` has no second track (`git diff d6ed64a7 1d724bf1
  -- scripts/sharc_waverider_m5.py`: the only new row is `(118_700, "every")`). F61's measured harm to the *other*
  track, the worse half, is fixed by inference from "0 cut pieces", not by a row.
- G-C2 is "taken as a test: fsingle's heavy-then-light scene on STRATA, with the next rule". The next rule is built;
  there is no STRATA scene in the diff. It reads as taken; it is deferred.
- The "every" row asserts `ticks == 0` and nothing else: it does not say whether the notes are silent or started,
  and it has no control inside the step (`FSTRIKE_SAME` off must give cut pieces; today that is a line in TAKEN, 7 of
  8 before the fix, not something the gate runs). The charter's "each step keeps a negative control that fails".

### 2G-C1 (C): the fingerprint is paid by every FASCIA slot on every block, and it is 98 instructions, not 25

`TAKEN-v0.60.md`: "~25 instructions a FASCIA slot a block". That is the count of lines. Executed, from `fascia.asm`
lines 204 to 223: 13 to set up, 21 passes of 4 (load, add, count, jump), 1 store to L2: **98 instructions and one L2
write a FASCIA slot a block**, voice or no voice, 16 slots at worst about 1,570 instructions a frame. Counted, not
measured as cycles. It is read on two occasions only: a block that strikes the slot (`own`) and a block that cuts it
(`cut_on`). Computed there instead (a leaf called from both), an idle or ringing slot pays nothing. With 2G-B1's
smaller fingerprint it is about a dozen instructions on a strike. Small against a frame of 666,667; it is listed
because this release is about notes that miss by 114 cycles.

### 2G-C2 (C): a sum cannot tell two panels that trade a value

Words added, so two patches that differ by +k on one control and -k on another in the same half of a word (slots
of the same parity: DEC 40 and CLIK 44 are, DEC 40 and SHIFT 45 are not) have one fingerprint. The miss is in the safe
direction (the second patch is held to v0.59's rule: refused, where it might have started), and rare by hand. One
more instruction a pass (rotate the sum before adding) makes it order-sensitive. Moot if 2G-B1's fingerprint is taken.

### 2G-C3 (C, a question): CUTFP is never cleared, where the design cleared it

The design: "A completed whole block clears CUTFP[t] (the patch fits now)". Built: "no clearing". Nothing in TAKEN
says why. By reading it costs little for the patch itself (once it plays, its cost word is its own again), but it
means one cut, from any cause, puts that panel on that slot under v0.59's rule until another panel is cut there:
through a project load, a machine change and back, and a held voice's silent probe (`PROBE_SILENT`), which also
writes CUTFP. **To run:** the bell alone, cut once by a one-block peak from another track, the peak gone, ENTRY
118,700: do its next seven notes start? If its cost word after the cut is its own whole cost they will; if it is
what DEAD_RAN floored it to, this is v0.59's lock-out again for a light patch, and the reason to clear.

### 2X-C1 (C): tidiness

- `guard.STRIKE_SILENT` ("tried: no effect here") stays as 12 lines in `killed()` behind a False switch. It is not a
  previous implementation of anything shipped (the backups rule); a line in TAKEN holds the result.
- `TAKEN-stability.md` at `1d724bf1` has no row for F61, which this commit's message says it fixes (F62 and F63 are
  render ahead's and not this tree's).
- `guard.py`'s comment on `FSTRIKE_SAME` and the footprint entry both say "REVIEW-v0.60 G-B1"; neither says the
  fingerprint is of modulated values. Whoever reads it next will assume a patch.

## 3. Time and memory

Counted from committed files, `d6ed64a7` to `1d724bf1`: `fascia.json` 36,226 to 36,264 instructions (+38), the
object's last offset 160,100 to 160,272 (**+172 bytes**); no other object changed (`sharc_code.json`: only
`fascia`'s hash and parcels differ). L2: 17 words (CUTFP 16, FPW 1) in the walks' bookkeeping, zeroed at load by the
footprint's note (not checked by me). The image's room after this: not counted. No cycle measured; 2G-C1's count is
instructions.

## 4. What nobody asked (the charter's questions, for this diff only)

- **Does stock have this?** No: stock has no admission by cost. Nothing of stock's to use instead.
- **Measured or assumed?** The rule was measured on one scene with a still panel. That a patch *is* its panel sum is
  assumed, and the frame says otherwise (2G-B1, 2G-B2).
- **What does the player meet?** The owner's own way of working an Elektron: locks and LFOs on a busy project. A
  FASCIA snare that ticks only on the bars where its LFO is on, or only on even tracks, will be reported as random.
- **What can never be seen?** Which of the two rules a strike got. A refused note and a cut one look the same on the
  CPU mark. A count of "strikes taken as another patch" on the FUNC line's debug words would have shown 2G-B1 on the
  first photo.
- **Never tested because the builder wrote the test?** The "every" row was written to the fix: same panel, one
  track. See 2T-B1.
- **A simpler way?** 2G-B1's: compare what decides the weight, six halves, on the strike block only.

Part 2's subsystem was not taken again. The first pass took the sampler's pages; the next in the charter's turn is
FLEX and the recorder. The users' reports were not read: the bench is not attached to this task (the first pass said
the same; the task needs `De-Pattern/DN2-Rift-bench` added to it).

## 5. Optimizations

None done (no bench: no saving could be measured, so none is claimed). Proposed: 2G-C1, about 98 instructions a
FASCIA slot a block given back on every block that neither strikes nor cuts; an hour of session time with its runs.

## 6. For the build session

1. Run 2G-B1's two rows before the gate. If they tick, the choice is yours: hold v0.60 for a fingerprint of the
   weight, or ship it as "fixed for a still panel" and say so in the known issues.
2. 2G-B2: find what slots 25 and 67 hold on a FASCIA track, or stop summing them.
3. 2T-B1: the two-track row and a control inside the "every" row; correct TAKEN's G-C2 line to deferred.
4. 2G-C3: say in TAKEN why CUTFP is not cleared, or run its scene.
5. 2X-C1: F61's row in `TAKEN-stability.md`; the comment on what the fingerprint is.

## 7. Not checked, and what was examined

Examined: the four commits' diffs in `guard.py`, `fascia/program.py`, `sharc_waverider_m5.py`,
`docs/memmap-footprint.json`, `sharc_code.json`, `TAKEN-v0.60.md`; the three generated sites in `fascia.asm` against
their generators (registers: `panel_fp` clobbers R8 to R13 and I1 before GSTAMP is set and before `fascia_floor`
fills R13; `own()` uses R12, R13, I4 after the floor is in R11; `cut_on()` uses R9, R10, R13, I4 after `killed()` has
its cost in R8 and before KILL0 is stored from R11: no live value lost, by reading); the window's bounds for tracks 1
to 16; that only FASCIA's `around` carries stamp 1; the frame's contents in `docs/engine-state.md`, `docs/STATUS.md`
and `docs/fx-master-modulation.md`; the auditor's twenty-third report for F61 to F63.

Not checked: anything by running (no runner, no assembler, no emulator here); that `fascia.asm` is what the
generator emits at `1d724bf1` (the generator does not import here); the image's size; M6 being 4 in the walk where
`panel_fp` runs (assumed, as every `ldpost` there); the zeroing of `0x200a7400..` at load; whether the type and body
choices decide a strike's cost (2G-B1's proposal rests on it); the ColdFire side (unchanged in this diff); the
bench's feedback.
