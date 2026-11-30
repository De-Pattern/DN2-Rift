# Review of v0.39 HOLD

`rc/v0.39` at `4d11ba4`. The last released tag on the remote is `v0.35`; `REVIEW-v0.38.md` read up to `7405e7b`.
This pass read everything since: v0.38's own take-up of that review, which no review had read (`55f6695`,
`58dea65`, `0c33350`, `b1b7ed0`), and v0.39's three commits (`4ccd9c6`, `d49240e`, `4d11ba4`). Items are
**H-...** (the diff) and **S-...** (Part 2, SPALL).

Reviewed 2026-11-30 by a fresh session, fired at 17:27 UTC with no message; `rc/v0.39` is the newest `rc/*`
with no review. The report was pushed inside the 45 minutes.

**How it was done.** The C by reading. The Python side ran, with the stock OS 1.11 and the Digitakt, Machinedrum
and Monomachine images from the project's files: FASCIA's `live.py` at `b1b7ed0` (v0.38) and at `4d11ba4`, side
by side, 329 notes each; the DSL model's steps a block, both trees; SPALL's `live.py`, 80 or so notes; the build
for its sizes at both commits (`dnfw mods apply`, preflight 21/21, **not gated, not booted, deleted**). The
scripts and their output are in `docs/qa/v0.39/`. **No ColdFire or SHARC emulator, no ColdFire C compiler, no
selache, and no access to the bench repository** (a scheduled run cannot add one; eleventh review running), so
no feedback report was read, no screen was drawn and no gate step was run. Every C finding is *read*. A number
is *measured* only where it says so. Nothing here is a gate result.

## 0. Fired a second time: the same commit

The task fired again at 17:49 UTC with the build session's line: v0.39 HOLD, `rc/v0.39`, `4d11ba412`, the last
released tag `v0.35`; v0.38 TELL is being gated now from `b1b7ed0`; v0.39's own diff is `b1b7ed0..4d11ba412`.
`rc/v0.39` has not moved (`git ls-remote`) and that diff is the one this report read and measured against, so
by the charter (one pass a release) nothing was reviewed again. What the line changes in how to read it:

- **H-A1 and H-B3 are in v0.38 as it is being gated** (`pools.c:832-833` at `b1b7ed0`: case 6's write with
  its answer dropped, then the same cases that call `apply()`; the no-switch rule of T-B1). Neither is a
  reason to hold v0.38; v0.39 is the first chance to mend them.
- **Section 3's left column is v0.38 as it ships**: 695 bytes under the limit, 4,541 in the DSP upload.
- **S-B1 to S-B4 and S-C1 to S-C4 are in v0.35 and v0.38 too**: no SPALL file differs in v0.39's diff.

## 0a. Fired a third time: the branch had moved (section 8)

The task fired again at 18:16 UTC with no message. Every `rc/*` has a report, so by the task's letter there was
nothing to take; but `rc/v0.39` had moved seven commits past the one this report read (`4d11ba4` to `5b94816`,
pushed half a minute before the firing): the take-up of this report's H-A1, H-B1, H-B2, H-C2 and H-P1, six
optimizations brought forward from v0.40 into three engines, and the start-up animation switched off. None of
that had been read by a review, and it is what will be gated. **Section 8 is that delta only** (Part 1; Part 2
was done above and is not repeated). A judgment call against the charter's "no second pass": say if a moved
branch should not be read again.

**The build session's line came at 18:31 UTC, after section 8 was pushed:** v0.39 HOLD, second pass, a changed
release (the owner asked for v0.40's finished work to be folded in), `rc/v0.39` at `5b94816a1`, the diff
`4d11ba412..5b94816a1`, a short addendum asked for. That is the commit and the diff section 8 read and measured;
the branch has not moved (`git ls-remote`), so section 8 is the addendum and nothing was reviewed again. The
pass was asked for, so the question above about a moved branch is answered for this release.

**In one line: nothing in the seven commits could harm a unit; every optimization is bit for bit the engine
before it (*measured*, 221 cases); H-A1's mend reads right; one thing a player will meet (D-B1: the unit now
starts as a stock one and the release does not say so).**

## 1. Headline

**Nothing in v0.39's own commits could harm a unit.** One item is grade A by the charter's letter, narrow and
older than this release (H-A1): at power-on, when the pool is newer than its owner's list, the +Drive refuses
that list's write, *and* the power-on goes on to switch pools (cases 3, 4, 5, 7), the debt v0.39 has just
recorded is cleared by the switch and the newer pool is in no list. Three things at once; *read*, not run.

**HOLD does what it says where it was aimed** (*measured*, the model the DSP is held to): of 329 notes, the 27
that v0.38 cut with a fault are the 27 that v0.39 bounds, none faults, and **the other 302 are bit for bit
v0.38's** (0.6 s each, every control at both ends, every choice, the 30 audition patches, 80 random panels).
No buzz at the block rate from the scaling (-68 dB).

What a player would still meet:

- **H-B1: the manual promises more than HOLD does.** Every one of the 26 named cases that ran away has BEND at
  127; nothing with high FDBK and COUP alone passed the bound. A loop that holds itself *under* the bound
  (XMOD TRADE, FDBK 64, COUP 127: state 650, -8 dB) is not faded at its note-off and never ends, as before.
- **H-B2: every FASCIA voice pays for it on every block**: +1,014 of the model's steps (48,113 to 49,127,
  +2.1 %), on the heaviest engine, for a state 27 notes of 329 reach. The fault walk already visits the same
  modes.
- **H-B3: a list that is never taken now holds every later LOAD's samples, with no way out** (v0.38's rule,
  and v0.39 adds two ways into the debt).

**Room (*measured*): 392 bytes under the 2 MiB limit** (v0.38 at `b1b7ed0`: 695). The DSP upload has 3,499
bytes to spare (4,541). Fewer than four of the 101-byte packets are left. The preflight floor `TAKEN-v0.38.md`
named for v0.39 is not in the branch.

**Part 2 (SPALL, played in its model):** on the init patch **the keyboard does nothing** (C1 to C7 are the same
sound) and four knobs are dead (S-B1); the init patch is about 20 dB under FASCIA's and CONTOUR's, and DENS is
a 28 dB level control (S-B2); a SPALL voice never ends (S-B3); a note played over its own ring cuts the ring
dead with a step (S-B4).

**For the owner's ear:** five before / after renders of the runaway patches (sent with the message, not in
the tree). A bounded note at C4 is a steady tone at -8 dB whose strongest partial is at 360 Hz, not 262.

## 2. Findings

### Grade A

**H-A1 (A by the letter, narrow; *read*; older than this release). At power-on, a debt recorded in case 6 is
cleared by a switch in the same power-on.**

- `pools.c:841-846`: the image is newer than its owner's list (a power cut between the two): case 6,
  `write_owner()`; refused, v0.39 calls `owe()` (`dirty`, the count, the word).
- `pl_boot` then goes on. With `!smp_dir_ok` (case 5), a switch cut by power-off (cases 3 and 4) or the OS on
  another project whose list is valid (case 7) it calls `apply()`, which on success writes the other project's
  directory over the image and ends with `dirty = 0; held(0)` (`pools.c:702-703`). The debt is gone, the newer
  pool was written to no list, and `smp_pl_boot_case` no longer says 6.
- v0.38's rule (T-B1: no switch while the old project's list cannot be written) lives in the poll
  (`pools.c:1021`). The power-on path has no such test. v0.38 dropped this write without a count; v0.39 counts
  it and then drops it here.
- In case 8 (`:876`) the owner becomes the OS's slot with `dirty` still set: the retry writes the pool into
  the *new* owner's list, by design ("the pool stays"); the old owner's list never gets it.

What is lost is whatever made the image newer than the list: a recording kept or an edit just before the power
cut. It needs a power cut, a refusal and a project mismatch together, and no unit has shown a refusal. The mend
is T-B1's rule in `pl_boot`: `if (dirty) return 0;` before the cases that call `apply()`, leaving the poll to
write the list and then say NOT SWITCHED: RELOAD. **The case to add:** 10j's set-up with the OS's slot at 9 and
9's list valid (case 7), 7's list refused: 7's list must hold the change once the device is back. Control: 10j
as it is.

### Grade B

**H-B1 (B, *measured*). HOLD covers the loops that pass 1e3, and the manual says more.**
`gen_rift_manual.py:815`: "With BEND all the way up, DAMP all the way down, or high FDBK and COUP ... The
feedback is now held back instead: the note keeps sounding, and fades out ... when you release it."

- In `fsc_cases.py` (C4, velocity 127, 0.6 s): FDBK 0 / 8 / 32 / 64 / 127 x COUP 70 / 127 x the four XMODs: none
  of the 40 passes 1e3 or faulted in v0.38. The same 40 with DAMP 0: none. The same 40 with BEND 127: 24 do
  (FDBK 0, 8, 32; with FDBK 64 and 127 they do not). BEND 127 alone on the init patch does (v0.38 cut it at
  0.477 s). So in these runs the runaway is BEND's; FDBK and COUP only bring it sooner.
- DAMP 0 + FDBK 127 + COUP 127 passes 1e3 at 0.90 s (`fsc_runaway.py`). In v0.38 it had not faulted at 1.6 s
  (state 7,355). So one patch that v0.38 did not cut inside 1.6 s is changed by v0.39; "patches that never ran
  away sound exactly as before" is true of every state that stays under 1e3, and that is what it should say.
- XMOD TRADE, FDBK 64, COUP 127 (`fsc_steps.py --trade`): the state climbs to about 650 and stays; the output
  is -8.1 dB before the note-off and -8.2 dB 0.4 s after it; `sat` never sets, the note-off does nothing, the
  voice is on for good. This is the v0.37 review's F-C3, untouched: the fade waits for a bound this loop never
  reaches. **The question nobody asked:** the voice now knows its note-off (`off`). Why does the fade need
  `sat`? A released voice that is still at the limiter a second after its note-off is not a bell ringing out.
  A rule on that (released, and the level guard still above its threshold N blocks later) would end both kinds
  and give their blocks back. A sound change: proposed, not made (section 5).

**H-B2 (B, *measured* in the model's steps; the unit's cycles not measured). The bound costs every FASCIA
voice 2 % of its block.** `fsc_steps.py`, the DSL model, the init patch at C4:

| | v0.38 `b1b7ed0` | v0.39 `4d11ba4` |
|---|---|---|
| a slot with no note | 212 | 218 |
| the strike's block | 59,522 | 60,542 |
| a ringing block | 48,113 | 49,127 (+1,014) |

`program.py:2627-2647`: a second walk of every mode of both bodies (`smax`), on every block of every voice,
beside the fault walk (`bad_body`, `:2651`) that already reads the same `y` and `d`. `live.py`'s `COST` has no
term for it (`:1532-1544`: `self.cost` is set before the new loop and nothing is added for it or for the fade), so whatever reads the
model's cost for the guard's expectation is 1,014 steps short a voice. Simplest: one walk that takes the
largest state, then both tests on that one number (past SAT: scale; not finite or past GUARD: fault); the
model's arithmetic need not change. FASCIA's code grew 1,022 bytes (`sharc_code.json`, the object's parcels:
141,420 to 142,442).

**H-B3 (B, *read*). A list the +Drive never takes holds every later LOAD's samples, and nothing lets go.**
`pools.c:1021-1031` (v0.38): with `dirty` set and the write refused, the switch does not go on. v0.39 adds two
ways into `dirty` + held: power-on's case 6 and the fill (`owe()`). If the refusal lasts (one sector of that
project's list that will not take a write), then for the whole power-on every LOAD of another project keeps
the old pool and says NOT SWITCHED: RELOAD, the retry runs every 64 s for good, and at the next power-on case 6
finds the image newer again and owes again. The player's projects load and play the wrong samples, and the
word tells him to do what cannot work. The safe direction, but with no end: the charter's "what does the
player lose when it is wrong in the safe direction". Nothing counts how long it has been owed and nothing
offers a way on (a question after the eighth refusal: LOAD ANYWAY, THE LIST IS LOST?). No number: no unit has
shown a refusal, and every figure of this family is still assumed (T-C1).

### Grade C

**H-C1 (*read*). `sat` is for the rest of the note.** `live.py:1544`, `program.py:2646`: once a state has
passed SAT the voice is marked until its next strike. If the loop then calms (BEND on an LFO or a p-lock that
touches the top and comes back) the voice is an ordinary ringing voice again, and still fades in 0.3 s at its
note-off, or at once if the note-off came first (`off` is kept from the note-off on, so a short sequenced note
fades the moment it is bounded). Not run. A mark that clears when the state is back under, say, SAT / 10 would
keep "as before" for those.

**H-C2 (*read*). The steps for HOLD: what they do not run.**
- The runner's part (`sharc_waverider_m5.py:3945-3962`) holds the assembled code to the model for 20 blocks of
  the fade. The fade's end (`rg < REL_END`, the voice off) is never run on the assembled code; only the unit
  test runs it, model against `live.py`.
- `next((...), 999) + 1`: if the patch stops running away the part still passes, on a note that was never
  bounded. The unit test asserts it (`sat is not None`); the runner's part should too.
- No case has the note-off *before* the bound (a sequenced note: `gate_runaway_short` in `fsc_runaway.py`
  bounds at 179 ms and ends at 580 ms in `live.py`), none has the note-off and a trig on the same block, none a
  steal of a bounded voice, none a state that goes to infinity inside one block (`SAT * recip(inf)` is 0,
  `inf * 0` is not a number: both should fall to the fault, and whether the SHARC's MAX and the model agree on
  that block was not checked).
- No negative control: nothing shows the part failing (the bound taken out of one side).

**H-C3 (*read*). The fill's `owe()` has no step.** 10j refuses the write in power-on's case 6. The other new
call (`pools.c:1074`, the list written after a load's sums) is not run with a refusal by any case (`grep`:
`emu_pools.py` has no refusal around a fill).

**H-C4. Rows owed.** `TAKEN-v0.38.md` sent these to v0.39 and the branch has none of them: T-B2's mark on the
SAMPLE or RECORDER page, T-B3's three other ways the pools go off, T-C3 through the keys and M-B2's case, Y-C2's
title-pixel step, T-C5's preflight floor, N-B3's `rcost` run and CONTOUR's end. Each needs a row with a
release.

**H-C5 (*measured*). Room.** Section 3.

**H-C6. The charter is not in the tree the build session works in.** `rc/v0.39` has no `docs/QA.md` and no
`docs/qa/LEDGER.md` (`git ls-tree`); `CLAUDE.md` on the same branch sends the reader to `docs/QA.md` "for the
rest". They are on `main` and the `qa/*` branches only.

**H-P1. Two handles are still in the public tree.** `docs/user-reports.md`, lines 10 and 65: a name in
brackets after a quotation, and a name before "v0.29". Y-P1 and T-P1 took the others out; these two were
missed (`grep` for either finds only this file).

**Read and found right:** `owe()` against `write_owner()` (no double count: `write_owner` counts nothing
itself; the poll's own retry counts its own); the fill's `else if (p == PL_LEGACY)` cannot meet the owner's
branch (the owner is under `PL_N`, the legacy list is 128); `owe()` at power-on reads the tick at
`0x4058E8D4` and the poll's first retry is two seconds on; `smp_pl_say()` at power-on only sets the word and
its time; 10j has its control in case 10 (the same change, unrefused, written at once). FASCIA: `off` is set
before the strike and the strike clears it, in the model, `live.py` and `compare_voice` alike; the three new
voice words are set by every strike, so a slot's garbage cannot fade a note; `tmp5` / `tmp6` are not read
across the new code by anything after it; the fault test still follows the scale, so a non-finite state still
rests the voice.

## 3. Time and memory

*Measured* (`dnfw mods apply` on the stock OS 1.11, `dnfw preflight`'s lines; not gated, deleted):

| | v0.38 `b1b7ed0` | v0.39 `4d11ba4` |
|---|---|---|
| image under the 2 MiB USB limit | +695 (2,096,457) | **+392 (2,096,760)** |
| DSP upload, unpacked, of 1,048,575 | 1,044,034 (4,541 to spare) | 1,045,076 (3,499 to spare) |
| DSP upload, stored | 670,344 | 670,600 |
| the C chunk | 202,864 | 202,928 (+64) |
| FASCIA's object | 141,420 | 142,442 (+1,022) |

HOLD cost 303 bytes of image. At this rate the next DSP change of HOLD's size does not fit. The v0.36 review's
proposal stands a fourth time: a preflight line that fails below a floor.

No block was measured on the unit's cost model (no SHARC runner here). The model's steps are in H-B2.

## 4. What nobody asked

**The subsystem: SPALL**, next in turn after the v0.38 pass's CONTOUR (the bench's feedback could not be read,
so the choice is by turn). **Next in turn: ORGAN.** Read whole: `spall/live.py`, `machines.py`, the voice's
life in `program.py`. Played in `live.py` (the model the DSP is held to bit for bit), 48 kHz, one second a
note, every control at its default unless named: `docs/qa/v0.39/spall_play.py` and `spall.json`. Nothing here
was heard on a unit or run on the SHARC emulator.

**S-B1 (B, *measured* and *read*). On the init patch the keys all play the same sound.** C1, C2, C3, C5, C6
and C7 give the same level, peak and quarter-second profile to the last digit (-33.0 dB, 0.2038). So do TUNE
0 and 127, SPRD 0 and 127, the three ALGs and SIZE 0 and 127. `live.py:125-210`: the note reaches only the
six oscillators' steps, and TYPE IMP (the init patch) and DUST never read an oscillator; the rings sit at
FRQA and FRQB whatever the key. A player's first minute with SPALL: a key, another key, the TUNE knob, and
nothing moves; four of sixteen knobs are dead until TYPE is turned to TONE or CHIP. By the design's letter
("the six run free at the note"), but nobody asked what the first note is. Simplest: the init patch on TONE;
or FRQA / FRQB following the key (an offset from the note, as stock's filters track), which makes IMP and DUST
playable too. A sound change: the owner's.

**S-B2 (B, *measured*). The init patch is quiet, and DENS is a level control.** Init, C4: -31.2 dB RMS over
two seconds, peak 0.23. FASCIA's init patch peaks at 0.52 (`fsc_cases_v039.json`);
CONTOUR's is -11 dB (the v0.38 review). LEV from 100 to 127 gives +2 dB. DENS, TYPE IMP: -43.3 dB at 0, -29.3
at 64, -18.4 at 112, -15.6 at 127; TYPE TONE: -36.6 to -9.6. A p-lock or an LFO on DENS moves the level by 28
dB. A level that follows the density (a gain of about 1 / sqrt(rate) over the top of the knob) would make
DENS a texture control; the owner's ear.

**S-B3 (B, *read*; its cost not measured). A SPALL voice never ends.** `spall/program.py:213-221`: a trigger
sets `on`; only `stolen_check` clears it. With DENS 0 the one event has rung out to -150 dB within a quarter of
a second and the voice still renders (`spall.json`, `on_after_2s`). It is the v0.38 review's N-B3 again, on
the second engine: every slot that has played SPALL costs its block (27,500 cycles "dense" by the ledger's
last measured figure, the v0.27 tree) until the guard steals it. With DENS up the clock makes events for good
behind a closed amp envelope. An end needs the note-off this release has just taught FASCIA to read
(`OFF_WORD`), and a likeness run.

**S-B4 (B, *measured*). A note played over its own ring cuts the ring with a step.** `program.py:217-218`,
`live.py:107-114`: a trig zeroes the rings and EDGE's state at once (FASCIA fades a steal over a block).
RING 127, MIX 127, a second trig after 250 ms: the output goes from -0.056 to +0.011 (DENS 0) or +0.019 (DENS 56) in one sample,
a step of 0.067 or 0.075 where the largest in the 100 ms before is 0.031; RING 96: 0.023 to 0.032 against
0.012. On a track locked to one voice with a long RING every step clicks and the ring never builds. Whether
the phrase's exact repeat (MEM) needs the rings cleared was not checked; the fade does not.

**S-C1 (C, *measured*). The impulses are one-sided and nothing blocks DC.** Mean of the output: 0.026 at DENS
127 (IMP), 0.035 with MIX 127, 0.012 at DENS 112; FASCIA has a DC block before its level guard, SPALL has none.

**S-C2 (C, *read*). TUNE cannot set a semitone or a fifth.** `live.py:144`: 0.375 of a semitone a step, as
CONTOUR's (N-C1): octaves and every third semitone only.

**S-C3 (C, *read*). Velocity does nothing inside the engine.** `Voice.block` takes no velocity and
`program.py` reads none (`grep`): a hard and a soft note are the same particles, at whatever the track's amp
makes of velocity. FASCIA's exciters take it.

**S-C4 (C, *measured*). The bottom quarter of DENS is one click.** DENS 0, 16 and 32 give the first event and
nothing else inside a second (0.25 to 1.7 offers a second, GAP 40 skipping three in ten).

**Found right (earned, *measured*):** no NaN in any render; every knob at 0 and at 127 sounds except LEV 0;
the soft clip is reached by 2 % of samples at the worst case tried (IMP or TONE, RING 127, DENS 127, MIX 127)
and by under 0.1 % elsewhere; the rings are stable at both ends of FRQA, FRQB and RING.

The charter's questions, for the diff and for SPALL:

- **Stock's equivalent?** Stock's machines follow the keyboard on their init patch and take velocity; SPALL's
  does neither (S-B1, S-C3). Stock's envelopes release on the note-off: FASCIA now reads it for one case only
  (H-B1), SPALL and CONTOUR not at all.
- **Measured or assumed?** SAT (1e3), REL (0.3 s to -60 dB) and REL_END (-80 dB) are chosen, with no sweep in
  the tree. By `fsc_cases_v039.json` the largest state of a voice that does not run away is 1.9 on the init
  patch, 45 on the heaviest audition patch (23, the bowed string), and 70 of 329 notes sit between 100 and
  999: the margin under SAT is a factor of 1.5 for the TRADE loop above, not 20. The refusal family: still
  assumed.
- **Triggers needlessly?** H-C1 (a note marked once fades for good). H-B3 (a hold with no end).
- **No sign on the screen?** H-A1. A voice held at the bound has no mark: a player with BEND at 127 hears a
  steady tone and nothing says the engine is holding a runaway. S-B3 shows only as other voices left out.
- **Never tested?** H-C2's four cases, H-C3, H-A1's case; SPALL's first note on any key but C4; a SPALL note
  over its own ring.
- **A simpler way?** One walk for the bound and the fault (H-B2). One release rule for every voice that
  cannot end (H-B1, S-B3, N-B3) instead of one engine at a time.

**The users' reports and their causes.** The bench could not be read (eleventh review), so the recurring
complaints there are unexplained by this pass. From the public `docs/user-reports.md` only: the sample-list
freeze (three reports) has its named paths (`docs/freeze-hunt.md`, v0.33); **T4, FUNC + YES never plays after
a recording (v0.37), stands as "no cause found"**, one report, so not yet recurring. Nothing there names
FASCIA's cut or SPALL.

## 5. Optimizations

None done: each needs the SHARC code assembled again (no selache here). **Proposed, not started:**

- **One walk for the bound and the fault (H-B2).** Expected: most of the 1,014 steps a voice a block back, and
  some of FASCIA's 1,022 new bytes. Bit-exact to today's v0.39 model by construction (the same numbers, tested
  once). Size: under an hour with the runner. This one fits before the gate if the build session agrees.
- **A release rule for a voice that cannot end** (H-B1's TRADE loop, CONTOUR's N-B3, SPALL's S-B3): a whole
  block a slot (FASCIA 87,800, CONTOUR 25,400, SPALL 27,500 cycles by the ledger's v0.27 figures). A sound
  change for FASCIA: the owner's word first. Size: two to three hours an engine.

## 6. For the build session

1. H-A1: `if (dirty) return 0;` (or the same in each branch) before `pl_boot`'s cases that call `apply()`;
   the case-7 variant of 10j with its control.
2. H-B2: fold `smax` into the fault walk; add the bound's steps to `live.py`'s `COST` either way.
3. H-B1: the manual's HOLD line: BEND is the cause in every case found; "under the bound" for "never ran
   away"; do not promise the fade for FDBK and COUP loops (the TRADE case does not get it).
4. H-C2: the runner's part asserts the patch was bounded, runs the fade to its end, and gains the short-note
   case (note-off at block 30) and a control.
5. H-C3: a refusal around a fill in `emu_pools.py`.
6. H-B3: a row, and the question of a way on after the eighth refusal.
7. H-C1: a row (the mark cleared when the state is back under).
8. H-C4: the seven rows. H-C6: `docs/QA.md` and the ledger into the build tree. H-P1: the two handles.
9. Room: the preflight floor, before the next DSP change.
10. SPALL: rows for S-B1 to S-B4 and S-C1 to S-C4 (S-B1, S-B2 and S-B4 are sound changes: the owner's ear;
    `docs/qa/v0.39/spall_play.py` has the cases).

## 7. Not checked

- Nothing was run on an emulator: no screen, no key, no gate step. Whether the C chunk in
  `waverider_code.json` is the C in `csrc/`, and `fascia.asm` the program in `program.py` (the gate's
  `code-fresh` and the runner say).
- The bench's feedback reports.
- Any DSP cost on the unit's model. The steps in H-B2 are the DSL's.
- H-A1 and H-B3 were not reproduced: readings of `pools.c`, to be confirmed by the case in item 1.
- H-C1 was not run. The NaN / infinity block of H-C2 was not run on either side.
- FASCIA past 0.6 s for the 329 notes (the five in `fsc_runaway.py` ran 1.6 s): a slow runaway that passes
  1e3 later than that is not counted in "302 the same". Velocity under 127 only on the random panels.
- FASCIA on the unit: every figure is `live.py`'s. How the bounded note sounds is the owner's ear.
- The manual and quick guide as PDFs.
- SPALL on the unit or the SHARC emulator; its pages (what TUNE, DENS and SIZE show), its LFO and p-lock
  behaviour, its saved data, the guard's handling of it, MEM's exact repeat, CLMP beyond its two ends.

## 8. The third firing: `4d11ba4..5b94816`

Reviewed 2026-11-30, fired 18:16 UTC, pushed inside the 45 minutes. Items are **D-...**.

**How it was done.** `pools.c` and the gate's files by reading. The engines ran: the DSL program (the model the
SHARC code is held to) and `live.py`, in the tree at `4d11ba4` and at `5b94816`, the same cases in both
(`docs/qa/v0.39/delta.py`, `delta_silt.py`; results in `delta_summary.json`). FASCIA's two HOLD tests
(`test_fascia_program.py -k "runaway or bounded"`) ran in the new tree: 2 passed. Both trees were built for
their sizes (`dnfw mods apply`, preflight 21/21, **not gated, not booted, deleted**). As before: no ColdFire or
SHARC emulator, no C compiler, no selache, no bench repository (twelfth review). Steps are the DSL model's,
not the unit's cycles.

### 8.1 Headline

- **No grade A.** H-A1's mend (`pools.c:848-854`) is in the right place and holds in the four power-ons walked
  by reading (below). Not run.
- **The six optimizations are bit-exact (*measured*).** 221 cases, old program against new program and new
  program against `live.py`: 0 differ. CONTOUR 83 (every SURF, DRFT 0 / 1 / 64 / 127, every control at both
  ends, 30 random panels), LIGATURE 73 (CDIV and DUST wired alone, 60 cases, which no factory patch has; the
  13 patches), SILT 65 (every MAT x GEST, 24 random panels; 19 of them run the pulse).
- **The one walk gives back 934 of HOLD's 1,014 steps** (*measured*): a ringing FASCIA block 49,127 to 48,193
  (v0.38: 48,113). FASCIA's object is 120 bytes smaller. Section 1's 329 notes in `live.py`, `4d11ba4` against
  `5b94816` (0.3 s each, the note-off at 0.2 s): all 329 the same bits, 13 bounded in both, no fault.
- **Room (*measured*): 31,096 bytes under the 2 MiB limit** (was 392). The DSP upload: 3,619 to spare (was
  3,499): the animation's room is image room, none of it is the DSP's.

### 8.2 Findings

**D-B1 (B, *read*). The unit now starts as a stock one, and nothing tells the player.** `waverider.py:49`
`BOOTANIM = False`: the RIFT logo and the version over its last frame are gone; the stock start-up runs. The
manual's v0.39 entry (`gen_rift_manual.py:815-816`) has no line for it. A player who flashes v0.39 and sees
Elektron's start-up where RIFT's was will take the flash for failed, and may flash again (ten minutes each,
and the one risky act there is). The version is still at the top of the +Drive browser, which he has to know.
One line in the manual's entry and in the announcement: the start-up logo is gone (to make room), the unit
starts as stock, RIFT's version is at the top of the sample browser.

**D-C1 (C, *read*). With a list owed, a power-on on a project that has no list says RELOAD, and never adopts.**
`pools.c:852`: `pl_refused_act = act` for any `act != smp_pl_owner`, also where `LINFO[act]` is not valid (the
old case 8: "the pool stays, and is the new slot's"). Once the owed list is written the word is NOT SWITCHED:
RELOAD, with nothing to switch to, and `:1049` keeps the old owner for the rest of the power-on, so every
later edit goes into the old owner's list while the OS is on the other project. Holding the adoption until
the list is written is right (it is H-A1's fourth bullet); after the write it need not hold: clear
`pl_refused_act` there when `act`'s list is not valid, and the poll adopts as case 8 did. No data is lost
either way. Not run; no step has it (10k's project 9 has a valid list).

**D-C2 (C, *read*). 10k's control does not fail.** `emu_pools.py:848-850` names 10j as the control. 10j passes
with and without the mend, so it shows nothing about it. The control is 10k on `4d11ba4`'s `pools.c`: owner 9
after the power-on and `OLDBLD3` in no list. If that was run, say so in the step's comment; if not, run it
once before the gate (the charter: a control that fails).

**D-C3 (C, *measured*). Two of the six charge the blocks that do not use them.**

- SILT OPT-04 (`silt/program.py:1467-1472`): the pulse's 1 / n and scale are now computed on every block,
  pulse or none. The init patch (a bowed FIBER: no pulse, ever) pays +32 steps a block (22,877 to 22,909); up
  to +61 in one case; 46 of the 65 cases never run a pulse. Where the pulse runs its length the block saves
  2,531. Over the 19 pulse cases -4.0 %, over all 65 -1.3 %. Under `p_i < p_n` (the integer test the loop
  already makes) it would cost nothing elsewhere, and is bit-exact by the same argument.
- LIGATURE OPT-07 (`ligature/program.py:1496-1497`): `-n` and `1 / -n` once a block for every CDIV, where
  only the three negative RATIOs of sixteen read them: +23 steps a block at a positive RATIO, -105 at a
  negative one. Under `cdn < 0`.

  Small either way; they are in the report because "bit-exact, and cheaper" is true of four and "cheaper on
  the patches that use it" of two.

**D-C4 (C, *read*). Left behind by the one walk.** `fascia/program.py:2724` `bad_body` has no caller now.
`:2669` the first test's else-branch calls `fault_test` on a number that is at most SAT (1e3) and so never at
GUARD (1e4): dead in the DSP, about six words. `live.py`'s `cost` still has no term for the walk (H-B2's second
half). The NaN and infinity branch of the new walk (`past_sat`'s else) was not run here on either side, and no
test in `test_fascia_program.py` puts a NaN into a sounding voice's body (the power-on fill at `:158` is a
voice that has not been struck).

**D-P1. The two handles are still on `main`.** `rc/v0.39` has them out (`docs/user-reports.md`); `main`'s copy
has both until this lands there, and the history keeps them after.

**Read and found right:**

- **H-A1's mend, four power-ons** (`pl_boot`, with the write refused in case 6). (1) The OS on another project
  with a valid list (old case 7): no `apply()`, the owner kept, `pl_refused_act` stops the poll's adoption
  (`:1049`), the back-off writes the old owner's list, then the word. This is 10k. (2) No list for it (old
  case 8): D-C1. (3) A switch cut by power-off (`sb_pend` set, old cases 3 and 4): not completed; `sb_pend`
  stays in the superblock, `write_owner` stores it again with the list's sum, and the next LOAD or the next
  power-on (case 3, the image now its list's) completes it. (4) The OS had loaded a project already (old case
  2): `seen_loads` is 0, the poll takes the load as an event and T-B1's rule holds it. `dirty` can only be
  `owe()`'s at that line (`smp_pl_on` is set a few lines above; nothing sets `dirty` while it is 0), and the
  case needs `smp_dir_ok`, so old case 5 cannot be skipped by it. The K-B2 block skipped by the early return
  would not have run (the list is not the image's).
- **The one walk** against the two it replaces: the largest magnitude as bits (masked to 31, a signed MAX of
  non-negatives), past SAT and under infinity's bits: scaled, and then at most SAT, so the fault test it no
  longer makes afterwards could not have fired; infinity or a NaN: the fault, where before the scale turned
  infinity into a NaN and the fault test caught that (the same end; `sat` is no longer set on the way, and a
  resting voice does not read it). `live.py:1535-1540` says the same. The body left selected after it is the
  one the old order left.
- **CONTOUR**: the tree gives 0..7 the surfaces the eight tests did (a word outside 0..7 now lands on surface
  0 or 7 where before it kept the last `z1`; the knob cannot make one). `drft` is DRFT squared x 0.6, never
  negative, so `> 0` is `!= 0`; the old product at DRFT 0 was a signed zero added to sums that are not zeros
  of the other sign, so the same bits (and the 64 cases with DRFT 0 say so). `ff` and `rnn` are new names in
  their programs.
- **LIGATURE DUST**: with A not connected the rate is the block's, so its two coefficients once; connected,
  the old order. **SILT**: `p_n` and `p_a` are written at the strike (`:1039-1051`), before the sample loop.
- The manual's HOLD line (`gen_rift_manual.py:815`) now says what the measurements say (H-B1). The runner's
  part asserts the patch was bounded (H-C2, first half).

### 8.3 Time and memory

*Measured* as section 3 (not gated, deleted):

| | `4d11ba4` | `5b94816` |
|---|---|---|
| image under the 2 MiB USB limit | +392 (2,096,760) | **+31,096 (2,066,056)** |
| DSP upload, unpacked, of 1,048,575 | 1,045,076 (3,499 to spare) | 1,044,956 (3,619 to spare) |
| DSP upload, stored | 670,600 | 670,592 |
| the C chunk | 202,928 | 202,960 (+32) |
| FASCIA's object (all its engines) | 142,442 | 142,322 (-120) |

The DSL model's steps for one sounding block of the case named, the same block before and after (every block's
sums are in `delta_summary.json`):

| | before | after |
|---|---|---|
| FASCIA, init, ringing | 49,127 | 48,193 (-1.9 %) |
| CONTOUR, init (DRFT 0) | 12,490 | 11,050 (-11.5 %) |
| CONTOUR, DRFT 127 | 12,490 | 12,202 (-2.3 %) |
| CONTOUR, all 83 cases, every block | | -9.6 % |
| LIGATURE DUST, A not connected | 19,561 | 18,602 (-4.9 %) |
| LIGATURE DUST, A connected | 21,491 | 21,493 |
| LIGATURE CDIV, RATIO negative / positive | 18,958 / 18,832 | 18,853 / 18,855 |
| SILT, init (no pulse) | 22,877 | 22,909 (+0.14 %) |
| SILT, a block with the pulse running | 29,363 | 26,832 (-8.6 %) |

The DSP's room is still the tight one: 3,619 bytes, and the preflight floor (asked for a fifth time) would now
be about that room, not the image's.

### 8.4 Seen on the way (outside the diff, *measured*, `live.py`)

**D-C5 (C). SILT's first note after its slot becomes SILT waits for the clear.** A trig in the first 24 blocks
(16 ms; `silt/live.py:237`) sounds at block 25 whichever block it came in. On a pattern change that makes a
track SILT with a trig on its first step, that note is up to 16 ms late; the same after the guard wipes a
slot. By design (the lines clear 512 words a block) and not lost; a row, and a question: could the note start
on the cleared part and the clear finish behind it?

### 8.5 For the build session

1. D-B1: the line in the manual's v0.39 entry and the announcement (the logo gone, the version's place).
2. D-C2: 10k against `4d11ba4`'s `pools.c`, once, and the comment.
3. D-C1: after the owed write succeeds, drop `pl_refused_act` when the OS's project has no valid list; a case.
4. D-C3: the two hoists under their tests (`p_i < p_n`; `cdn < 0`). Either release.
5. D-C4: `bad_body` out; the dead else-branch; `live.py`'s cost term; a NaN in a sounding body, both sides.
6. D-P1: `docs/user-reports.md` on `main`.
7. Still owed from sections 2 and 6 and not in the seven commits: H-B3 (no way on from a list never taken),
   H-C1, H-C3 (the fill's `owe()` has no step), H-C4's rows, H-C6 (`docs/QA.md` and the ledger are not in the
   build tree), the SPALL rows, `docs/qa/TAKEN-v0.39.md`.

### 8.6 Not checked (this firing)

- Nothing ran on an emulator: 10k, the boot from reset with the stock start-up, the gate's "stock start-up"
  check (`ship_gate.py:683-694`) are the gate's. The boot path changed on the day of the gate: the boot steps
  are the ones to watch.
- Whether `fascia.asm` is the program in the four `program.py` files (it needs selas to resolve; the runner's
  parts hold the assembled code to the model) and whether `waverider_code.json` is the C in `csrc/` and
  carries 0.39 (`code-fresh`).
- 12 of the 221 cases are silent (4 CONTOUR, 6 CDIV with nothing on A, 1 DUST, 1 patch at that note): equal,
  but they say little.
- CDIV and DUST inside a larger wiring, their settings moving mid-note, tempo other than 120.
- Any cost on the unit's model; how anything sounds.
