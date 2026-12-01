# Review of v0.41 (STRATA, the quiet rest, the floors, the track strip)

## Second review: `rc/v0.41` at `e34ead9` (2026-12-01, 21:00 UTC)

The task fired again with no message. `rc/v0.41` has moved from `102a8fc` (the review below) to `e34ead9`: four
commits (`ea147d29` the first review's take-up, `90daa8e1` LOOSE and FASCIA's floor, `34fc0609` STRATA at VOICES 1,
`e34ead9` GUARD OFF and the FX machines first). This section reviews **those four commits only**; everything
below it stands as written for `102a8fc`. Items here are numbered **2-**. The decisions on the first review
(`TAKEN-v0.41.md`) were read and are not argued again.

**Fired once more at 21:26 UTC, with the build session's line** (v0.41 second pass, `rc/v0.41`, `e34ead9`, the last
released tag `v0.40`; its list: the floor after LOOSE's easing, FASCIA_FLOOR 108,000, OFF's strike at its floor
less P/8, CONTACT and CHORUS walked first, STRATA at VOICES 1). `rc/v0.41` has not moved (`git ls-remote`), and
every change the line names is this section's subject already (2-G1 to 2-G3, "Seen and found right"), so nothing
was reviewed again and nothing is added.

**How.** By reading (`perc/guard.py` from its words to `skipped()`, `perc/program.py`'s `quiet_rest` and
`mnm_ages`, the diff of every source file that is not generated, the runner's and the gate's diff, CONTACT's source
and its one-voice rule) and by running STRATA's **model** (`strata/live.py`) in Python: `docs/qa/v0.41/strata_end*.py`
with their output. No SHARC or ColdFire emulator, no build, no gate step; `test_fair_turns.py` could not be
collected here (it needs the Machinedrum file at `../md163`, not in this run). The bench repository cannot be
added from a scheduled run (the fourteenth review running), so no feedback report was read. No cycle figure
here is this pass's own: where one is used it is named as the build session's or as arithmetic.

### Headline

**Nothing in the four commits could harm a unit or lose data.** Examined for it: the guard's new expectations only
ever raise what a struck note must find free (SAFE, LOOSE) or add a test where OFF had none, so no path lets a
voice in that v0.40 kept out; the limit, its P/8 and the stock's tail are untouched; `mnm_ages` writes only
`SORTS[u]` for a slot whose type is 27 or 28 (`(type - 27) >> 1 == 0`, a logical shift, so 26 and below are not
0); the quiet rest reads one more word of the same scratch table; STRATA's end clears `on` and zeroes the block.

**One thing a player would meet, new in this take-up. 2-S1: STRATA's own end (S-C1's mend) stops a note whose
later partials have not been born yet.** SPRD spreads the twelve partials' births over up to 3 s; with a short
DETH the first ones die before the next are born, the loudest target is 0 for a block, and the voice ends for
good. In the model, one note, DETH 0, SPRD 127: the voice ends at 0.21 s; with the rule off the same note plays
on to 2.0 s at a peak of 0.28. The mend is two lines (below; tried in the model).

**For the owner's ear** (two renders from the model, sent with the message, not in the tree): STRATA, DETH 0,
SPRD 127, one note, 2.4 s, as `e34ead9` plays it (it stops at 0.2 s) and with the end rule off (the partials
bloom to 2.0 s).

Then, in order: the guard's two changes came with no runner case (2-G1); a struck note is still kept for one
block only, and the strike floors are now 108,000 (2-G2, a question with arithmetic, not a measurement); a
register the new OFF test reads is one both `expect` hooks overwrite (2-G3, harmless today by an accident of
three numbers).

### Findings

**2-S1 (B, *measured, model*). STRATA's own end cuts the partials SPRD has not yet let speak.**
`strata/live.py:262` (and `strata/program.py`'s `fend`): `if not held and self.t > 0 and amax < END_LEVEL: on =
False`. `amax` is the loudest partial's target **this block**. A partial's target is 0 until its birth
(`:242-244`: `te = t - birth[j] * sprd`, `sprd` up to 3 s, `birth` 0..1 from the seed, the first partial's 0), and
each partial decays from its own attack's end. So `amax` under 2^-24 does not mean the note is over: it also
means "between two births". `strata_end_grid.py`, the init patch but for DETH and SPRD, one note, the default
seed; "rule off" is the same note with `END_LEVEL` 0:

| DETH | SPRD | the voice ends at | rule off: sound still to come |
|---|---|---|---|
| 0 | 16 | 0.21 s | none (peak 5e-8) |
| 0 | 48 | 0.45 s | none |
| 0 | 80 | **0.27 s** | **642 blocks over -96 dB, to 0.86 s, peak 0.28** |
| 0 | 127 | **0.21 s** | **844 blocks, to 2.00 s, peak 0.28** |
| 20 | 16, 48, 80 | 0.49, 0.68, 1.16 s | none |
| 20 | 127 | **0.66 s** | **1,492 blocks, to 2.14 s, peak 0.28** |
| 40 | 16, 48, 80, 127 | 1.18, 1.27, 1.74, 2.88 s | none |
| 60 | 16, 48, 80 | 2.87, 2.87, 3.17 s | none |
| 60 | 127 | not in 3.2 s | |

So it is the short deaths with a wide spread: 3 of the 16 cells, each losing most of its note.
Ten other panels (`strata_end.py`: SPRD 127 and 64 at the default DETH 70, BRTH 127 with DETH 0 and 70, EROD
127 with DENS 0, TUNE and SHFT 127, DETH 0, the init patch): none ended early. A slow BRTH does not trip it
(the first block's rise is about 2e-4, over 2^-24), and EROD never erodes the first partial.

It is Q-B1's shape again (a rule that reads one block's silence as the end, on an engine whose sound has
silences in it), and for the same reason the new test cannot see it: `test_v041_a_decayed_voice_ends_and_stays_finite`
runs DETH 0 with SPRD at its default, where nothing is born late.

**To take:** the end only once every partial has been born and has passed its attack, after which each target
only falls: `self.t > sprd + atk` in place of `self.t > 0` (both are already computed above the test, `:219`,
`:223`; `birth` is under 1). Live and DSP together. **The case:** DETH 0, SPRD 127, 1,700 blocks: the DSP equals
live on every block, live sounds after block 400, and the voice has ended by the last block. Control: the rule
as it is today ends at block 309.

**Tried in the model** (`strata_end_mend.py`, a patched copy in memory, seven panels, 3.2 s each; added after the
first push, which said by reading that S-C1's NaN would stay closed: **it does not**). With `t > sprd + atk`
alone no panel loses sound (DETH 0 and 20 with SPRD 127 end at 3.02 s, SPRD 80 at 1.21 s, S-C1's two panels
where they end today), but DETH 0, SPRD 127, **COHE 64 is not finite**: between two births `amax` is a denormal
and `recip` overflows, as S-C1 found in the tail. With `ia` also held to 0 while `amax` is under `END_LEVEL`
(`:265`: `recip(amax) if amax >= END_LEVEL else 0`, the first review's "and `ia` 0 below that") all seven are
finite and none loses sound (`strata_end_mend_ia.txt`). So the mend is **both lines**, and the case wants COHE
on: DETH 0, SPRD 127, COHE 64. The output differs from today's only where the loudest target is under 2^-24.
The voice then lives to `sprd + atk` after its note even when its last partial died sooner (3.0 s at SPRD 127
against 2.0 s of sound): up to a second of blocks paid for nothing on a held note; a released one is rested by
the quiet rest as before.

One more way to the same end, *read* only: `:239`, a partial at or over `INC_MAX` (0.45 of the rate) has its
target zeroed, the first partial too. A high note with TUNE up (note 120 and TUNE + 24 is past it) makes every
target 0, and the voice ends on its second block; TUNE is an LFO destination and slides, so a sweep that passes
the top ends the note where v0.41 at `102a8fc` would have come back down. Small; the same comparison does not
mend it. One line in the manual, or the end not taken while every partial is over `INC_MAX`.

**2-G1 (C, *read*). The guard's two changes have no case in the runner.** `90daa8e1` (`_floor_after_mode`: LOOSE
eases the last cost, never the floor) and `e34ead9` (`_mask_only`: OFF expects a strike at its floor less P/8)
change what every walk slot must find free on its trigger block. The diff of `sharc_waverider_m5.py` over the
four commits touches the frames' note-off and the quiet rest only; `step_gmode` is as it was (sixteen DIGIDRUM
voices, whose floor of 30,000 is under `OFF_MARGIN`, so the new OFF test is **not even emitted** on the path that
step runs). Both routines are emit-only: no model test reaches them either. `test_fair_turns`'s new case covers
the FX order in the model, with its control: that one is right. `CLAUDE.md`: a change brings its step in the
same commit. **The cases:** (a) LOOSE, a FASCIA note struck on a resting slot with the clock put where 45,000
fits under the limit and 108,000 does not: left out and kept, struck the next block; control: the same on a
LIGATURE slot (44,000) plays. (b) OFF, a FASCIA strike entering 10,000 cycles under the limit: left out and
kept; a sounding FASCIA voice at the same point plays; control: SAFE's words leave the sounding one out.

**2-G2 (C, *read* and arithmetic on the build session's figures; B if the case below loses a note). A struck
note that does not fit is kept for one block, then lost, and the strikes that must fit are now 108,000.**
`guard.py`'s `KEPT` (v0.36): a note left out on its struck block is struck again the next; left out again, it is
gone (`KEPT_NOW`), with no sign since v0.41 took the CPU marker away. Through v0.40 a FASCIA strike asked for
60,000 (45,000 on LOOSE), so this was rare. Now FASCIA and STRATA ask for 108,000 on SAFE and LOOSE alike.
With the limit at its default 400,000, a strike costing 94,510 (the commit's figure) and a held FASCIA block at
about 51,000 (the v0.40 review's estimate, not the unit's): of notes struck on one step, the **third** fits only
if the walk reaches it under 103,000 cycles into the frame, the **fourth** only under 8,500 (so it is a block
late: 0.67 ms, nobody hears that), and on the next block the **fifth** fits only under about 44,000: otherwise
it is lost. Not measured: where in the frame the walk begins on a busy project, and the limit once the stock's
tail is taken off. So this is a question, not a count: **how many FASCIA or STRATA notes on one step before one
is lost, on SAFE, LOOSE and OFF?** It is the "voices-left-out case" `TAKEN-v0.41.md` defers to v0.42; the floors
that make it matter ship in v0.41. Two things belong with it:

- *Is the limit measured or assumed?* 108,000 is 1.15 x the runner's strike, and the deep read's A2 (deferred)
  says the runner charges FASCIA about twice its memory. The owner's unit says 45,000 was too little. The true
  strike is somewhere between, unknown until A3's readings. When the floor is high the player loses a struck
  note's block: a note a block late, and, for a voice that was **sounding** when re-struck (FASCIA and STRATA
  are one voice a track, so every note of a line is), its buffer zeroed for that block: a 0.67 ms hole in the
  tail before the new strike. How often is the number the case would give.
- *Is there a simpler, softer way?* (a) Keep a struck note until it fits, to a bound (8 blocks, 5 ms), rather
  than lose it at the second. (b) A sounding voice whose re-strike does not fit could play that block
  **un-struck** (tested on its sounding cost) rather than be silenced, the strike kept for the next. Both are
  proposals (an hour or two each with their cases), not made here.

**2-G3 (C, *read*). `_mask_only` tests R10 after `expect()`, and every `expect` overwrites R10.**
`guard.py:519-523` and `:612-614`: the trigger test for OFF's raise is `ifz(R10 != 0)`, placed after
`expect(p)`. `digidrum/program.py:800` ("clobbers R4, R10..R13": `ld(10, t_word)`, then `iconst(10,
DGD_HEAVY)`), `contour/program.py:519` (the same list) and the sampler's `expect` (`ld(10, type)`) all leave
something else in R10. Nothing goes wrong today only because the three machines that have an `expect` have
floors under `OFF_MARGIN` (30,000, 30,000, 64,000 against 83,333), so `off` is 0 and the test is not emitted.
The first machine with an `expect` and a strike over 83,333 reads a slot number or a constant as "struck".
**To take:** `assert expect is None or floor <= OFF_MARGIN` in both `around()` paths, or the raise before
`expect()`.

**2-D1 (C, *read*). The manual's OFF no longer says what OFF does.** `gen_rift_manual.py:840`: "OFF only stops
a voice once the block's time is used up". From `e34ead9` OFF holds a newly struck FASCIA or STRATA note back
about 25,000 cycles before that (and it is kept one block, 2-G2). One clause. The v0.41 entry does not mention
OFF or the FX machines' order at all. And `contact/program.py:168`'s comment ("the old walked first on a new
note's block") describes the order before `e34ead9`.

### Seen and found right

- **The quiet rest for a released voice only** (`perc/program.py:100-119`, *read*): the RELS word is read first
  and the count only when it is not 0; RELS is cleared by the slot's note and set by its note-off in `mnm_ages`,
  before the walk. Power-on garbage reads as released, and a slot only sounds after a note, which clears it. The
  runner's case gained the held run and SPALL's 360 blocks through its own silence: the case Q-B1 asked for,
  with the old run as its control.
- **The FX machines first** (`perc/program.py:306-336`, *read*): the key is `u` (age 0), written to `SORTS` only,
  so the slot's kept age is untouched. **It does not change what CONTACT or CHORUS hear:** the source is
  `SM.TRK_BUF`, the block before, after that track's filter, amp and pan (`contact/live.py:4-6`), not the block
  being rendered, so the order of the walk is not in the sound. Two slots of one FX track in either order: the
  owner of the track renders once (`once_a_block`'s RB word), the other is silent, whichever is walked first.
- **LOOSE** (`_floor_after_mode`, *read*): R9 x 0.75, then the floor, both masked by OFF's word; R11 holds the
  floor before R13 is reused for the shift; R10 (the trigger bit) is kept for `expect`. On a block with no note
  LOOSE's idle floor is now 12,000, not 9,000: nothing a player meets. In the sampler's own `around()` the
  routine newly overwrites R12 and R13 before `voice()`: not followed into the voice here; the runner's sample
  steps (bit-exact) are the proof either way.
- **OFF's arithmetic** (`_mask_only`): a strike of `floor` let in at `limit - (floor - P/8)` ends at `limit +
  P/8`, the frame's end less the stock's measured tail. `OFF_MARGIN` is the nominal frame's eighth (666,667 / 8),
  not the measured frame's: the same to within the clock's drift.
- **The floors** (`fascia/program.py:136-148`): STRATA 108,000, LIGATURE 44,000, SILT 30,000, DIGIDRUM's heavy
  38,000, each with its figure beside it and over its own margin (93,367, 37,690, 13,723 and 32,398 x 1.15).
- **STRATA at VOICES 1** (`pages.py:1340-1372`): both masks, and the gate's machine sweep takes its lists from
  the same two functions. Type 29 is under 32.
- **The strip's gate fact** on columns 0 to 16, not 0 to 19, with the reason in the code (the name box's edge):
  a narrowing with its cause, inside the release that added the fact.
- **FORM** (`strata/live.py:215-216`): the centre 0 to 3 octaves, the dry part 0.2 at least, `bip` held at -1,
  in the model and the program alike; with its level test.

### Time and memory

No cycle measured. Counted from the committed `sharc_code.json` (half the length of each stage's
`object_parcels_be`), `102a8fc` to `e34ead9`: fascia 151,180 to **151,532** (+352), perc 9,368 to **9,528**
(+160: the FX loop in `mnm_ages` and the quiet rest's word), smp 24,306 to 24,316 (+10), smear and mverb
unchanged. (This count is 34 bytes a stage over the first review's for the same commit: the two counted the
parcels' headers differently. The differences are the figures to read.) `mnm_ages` gains one loop of sixteen
turns on every block (the frame's type word read and three tests a slot): by reading about 250 instructions a
block, not measured.

### What nobody asked (this pass)

The subsystem this pass could afford was the one the four commits reopened: **a struck note's way through the
guard**, read whole from the trigger bit to `skipped()`. What it turned up is 2-G2 (kept one block, then lost
without a sign; the floors that decide it measured on the runner, which is known to overcharge FASCIA) and
2-G3. STRATA's end was **played** in its model, which is where 2-S1 came from. SILT keeps its turn for a whole
read. The users' reports: not read (no bench), so none is named with a cause and none is claimed explained.

### For the build session

1. `strata/live.py:262` and `:265`, and `strata/program.py`'s `fend` and `ia`: `t > sprd + atk`, and `ia` 0 under
   `END_LEVEL`; the DETH 0, SPRD 127, COHE 64 case (2-S1).
2. Two runner cases for LOOSE's floor and OFF's strike, each with its control (2-G1).
3. Five FASCIA notes on one step under each GUARD setting: how many sound within 8 blocks (2-G2); then the
   kept note's bound and the un-struck block, if the count says so.
4. `guard.py`: the assert on `expect` and `floor` (2-G3).
5. The manual's OFF line; `contact/program.py:168`'s comment (2-D1).

### Not checked

Anything on an emulator or a build; any cycle; the generated `.asm` and `.json`; the manual's and the quick
guide's HTML as rendered; whether R12 and R13 are free at the sampler's `around()`; CHORUS's source (CONTACT's
was read, CHORUS's header says it is the same read); the feedback reports. 2-S1 is the model's: the DSP is held
to the model by the runner, so it plays the same, but no DSP run here shows it.

---

`rc/v0.41` at `102a8fc`. Fired 2026-12-01 15:13 UTC with no message; `rc/v0.41` is the newest `rc/*` with no
review. The last released tag on the remote is `v0.39`; the last commit a review read is `ff2fb2d`
(`REVIEW-v0.40.md`). This pass read everything since: v0.40's take-up (`9f45a77` to `3898958`) and v0.41's eight
commits (`99584cd` to `102a8fc`). Items are **Q-** (the quiet rest), **S-** (STRATA), **I-** (SILT, Part 2), **G-** (the guard and the
gate), **P-** (the pages), **L-** (the link).

**How it was done.** By reading (the diff of every source file that is not generated; `perc/program.py`'s
`mnm_ages`, `perc/guard.py`'s `_around_shared`, `strata/live.py` whole, the gate scripts' diff), and by running
the engines' **models** (`live.py`) in Python: STRATA at every control's ends and in its tail, SPALL held, SILT at
every control's ends. The scripts and their output are in `docs/qa/v0.41/`. `test_strata_program` and
`test_organ_program` (`-m "not slow"`) were run here with the Machinedrum file from the project's files
(section 7). **No SHARC or ColdFire emulator, no selache, no ColdFire compiler, and no access
to the bench repository** (a scheduled run cannot add one: the thirteenth review running), so no feedback
report was read, no gate step was run, nothing was built, and no cycle figure here is this pass's own. Every
finding says *read* or *measured (model)*.

## 0. Fired a second time: the same commit, with the build session's line

The task fired again at 15:31 UTC with the line: v0.41, `rc/v0.41`, `102a8fc`, the last released tag `v0.39`
(v0.40 in its gate), and the release's list of changes. `rc/v0.41` has not moved (`git ls-remote`), so nothing
was reviewed again: every change the line names is this report's subject already. One of them had only been
read in passing, so it was checked now. **PERC's tan table not shipped** (`dsp.py:452-459`, *run*):
`perc.machines.tables_bytes()` is 4,108 bytes, `exp2` at 0 and `tan` at 2,052; RIFT ships the first 2,052.
No file outside PERC's own voice reads `["tan"]` (`grep` over `src/dnfw`), `perc.program.RIFT` is true, and
`test_waverider_dsp.py:487` holds the shipped bytes to the same cut. Found right. Nothing else is added.

## 1. Headline

**Nothing in v0.41 could harm a unit or lose data** (what was examined for it: section 2, Grade A).

**One thing should not ship as it is. Q-B1: the quiet rest ends SPALL voices that are still playing.** The
new rule rests a voice once its track has been under -96 dB for 43 ms since its note. SPALL's sound *is*
events with silence between them. In its model, at its **init patch**, one held note: the first 43 ms silence
ends at 0.22 s, and the model has 4,269 to 4,949 sounding blocks after it in the next 3.8 s (peak 0.25) that
the DSP voice would no longer play. A held SPALL note plays its first ring and stops until the next trig. The
gate's new case cannot see it: it silences the buffer by hand and its control runs 67 blocks.

What else a player would meet:

- **Q-B2** the same rule on a held note of ORGAN, CONTOUR or STRATA: any 43 ms of silence after the AMP (LEV
  or AMP VOL at 0, a square LFO on either, a closed filter opened by hand) ends the voice; raising the level
  again gives nothing until the next note. Stock's voices and SILT's do not behave so.
- **S-B1** STRATA's FORM turned down fades the whole machine: -10 dB at 16, -17 dB at 8, **-33 dB at 0**
  (*measured, model*). At 0 the control maps past its range and the gain goes negative.
- **I-B1** (Part 2, SILT) SILT's MORPH has a cliff at its top: -12 dB at 120, **-32 dB at 127** (-45 dB
  rms), with silent blocks inside a held note (*measured, model*).
- **G-C1** STRATA's trigger block is booked 60,000 by the guard; the commit that sets it measures its strike at
  93,367. FASCIA's is booked the same way.

**For the owner's ear** (eight short renders from the models, sent with the message, not in the tree): SPALL's
init patch held 4 s as the model plays it, and the same cut where the quiet rest would end it (this pass's
reading of the rule, not a DSP run); SILT's MORPH at 0, 120 and 127; STRATA's FORM at 64, 16 and 0. No
sound-touching optimization was made here. ORGAN's new breath and bound are v0.41's own sound change: their
renders are the build session's to send.

## 2. Findings

### Grade A

None. Examined for it: the DSP's moved code and tables (`dsp.py`: perc.asm into mverb's room with both
overlaps raised as errors; fascia.asm's 10 KB more; the link's tables sorted and overlap-checked;
`TABLE_ROOM` is 512 KB with the WIRE area at +256 KB, the tables now end at +0x9280); the ColdFire's two
chains that gained a test (`canon_valid`'s branches widened to `.w`, `slot_shim`); saved data (type 29 is new
and inside `TYPES_LAST`; no existing type's records or slots move; `slides` gains a table); the quiet counter
(written by `mnm_ages` before the walk every block, zeroed by a note; nothing else writes it); STRATA's
recursion (none but four all-passes with |c| <= 0.68, its output behind two `sat`s: every panel tried is
finite and under 0.91, section 4); the NaN path found (S-C1) ends in `sanitize`, which the gate tests.

### Grade B

**Q-B1 (B, *read* and *measured, model*). The quiet rest ends a SPALL voice between its own events.**
`perc/program.py:100` (`quiet_rest`), called from `spall/program.py:239`, `contour/program.py:187`,
`organ/program.py:418`, `strata/program.py:304`. The count is `mnm_ages`'s (`perc/program.py:213-233`): a
note zeroes it; a block whose peak in the track's buffer is under 2^-16 adds one, any other block zeroes it;
at 64 the voice's `on` is cleared until its next note. Nothing asks whether the note was released or whether
the engine is still producing.

- SPALL (`spall/live.py:8`): "a clock at DENS (0.25 .. 512 a second) offers an event at each tick; GAP is
  the chance one is skipped". Between events the output decays to nothing. `docs/qa/v0.41/spall_init_rest.py`,
  the init patch, one note, slots 0 to 3: the rest falls at block 323 (0.22 s) on every slot; after it the
  model has 4,269 to 4,949 blocks over 2^-16 out of 5,677 (to 4 s), peak 0.25 to 0.26. With the threshold 48
  dB lower (2^-24, for any gain the chain adds) it still rests at 0.32 to 1.93 s.
- `quiet_gaps.py`, 96 panels (TYPE at eight values, DENS 0, 8, 16, 32, GAP 0, 64, 127), one note, 6 s: every
  one reaches 64 silent blocks at 0.22 to 0.25 s (the first ring's end). Of the 72 with DENS over 0, **48
  sound again afterwards** (46 of the 48 with GAP under 127), their longest silences 0.39 to 4.8 s. With DENS
  0 nothing follows, and there the rest is right.
- The measure is the model's output, before the track's filter and AMP, which only lower it (so the DSP
  rests no later). The AMP's own release still ends a released note as intended: that part works.
- **Why the gate passed:** `quiet_rest_case` (`sharc_waverider_m5.py`) zeroes the buffer by hand for 66
  blocks and checks the rest and the wake; its control runs 67 blocks without the hush and SPALL's first ring
  lasts 259. No case holds a note past a natural gap.

**To take, either:** (a) rest only a **released** voice (the frame's note-off, which FASCIA reads since v0.39,
or `mnm_ages`'s own `rels`), which is SILT's rule already (`silt/live.py:57`, "released and this quiet: the
voice rests") and costs one more test; or (b) leave SPALL out of the quiet rest unless DENS is 0. (a) mends
Q-B2 too. **The case to add:** SPALL's init patch held for 400 blocks, no hush: the DSP equals the model on
every block (today it would differ from block 323). Control: the same with the hush, which rests.

**Q-B2 (B, *read*; one case *measured, model*). On a held note the rule ends any of the four machines at 43 ms
of silence, and the voice cannot be brought back.** Same code. `strata_sweep.py`: STRATA with LEV 0 is silent,
so it rests at block 64; LEV is an LFO destination and slides (every STRATA control is, `slides.py:162`). So
does: AMP VOL at 0 and raised by hand or by a slow LFO; a square or ramp LFO on LEV or VOL slower than about
12 Hz (the first trough ends the note); a p-lock of LEV 0 on a long note; ORGAN with its drawbars in and
pulled out after the key. On stock's machines and on SILT a held note sounds again when the level comes back.
Not measured: whether a track's mute silences the buffer the count reads (if it does, un-muting a held drone
gives silence: worth one runner case). Mended by Q-B1's (a).

**S-B1 (B, *measured, model*). STRATA's FORM under 64 takes the level away, and at 0 nearly all of it.**
`strata/live.py:216-217, 228-231`: `fw = |bip(FORM)|`, the gain is `(1 - fw) + 2.5 fw bump`, the bump centred
at `3 bip(FORM)` octaves from the note. Below 64 the centre moves under the first partial, where no partial
is (the lowest log2 ratio is 0; BELL's -1), so only `1 - fw` is left. `strata_form.py`, the init patch:

| FORM | 64 | 48 | 32 | 24 | 16 | 8 | 0 | 127 |
|---|---|---|---|---|---|---|---|---|
| peak, dB against 64 | 0 | -0.8 | -4.2 | -6.6 | -10.1 | -16.6 | **-33.4** | -0.8 |

At 0, `bip(0)` is -64/63 = -1.016 (the control is centred on 64 with 63 steps a side), so `1 - fw` is -0.016:
the partials are inverted at -36 dB. Every `bip` control overshoots at 0 the same way (WARP, SETL, TUNE, SHFT,
VELS: harmless there, to know). A FORM that mutes is not a band; the simple mends: clamp `bip` to -1, and keep
the bump's centre inside the cluster (0 to the top partial) or floor the dry part (as BRTH's 0.2 for ORGAN).
It changes the model: the DSP and `ddr.json` follow. No test looks at FORM's level (`test_levels_are_sane`
has four panels, none with FORM off centre).

**I-B1 (B, *measured, model*; the owner's ear decides whether it is meant). SILT's MORPH at 127 is nearly
silent.** `silt/live.py:449-456`: with MORPH on, the bow's target becomes
`tgt (1 - morph) + tgt morph burst (2 or 0)`: at 127 the steady part is exactly 0 and only the bursts are left,
while `:489`, `:535`, `:554`, `:575` and `:752` each damp further by `morph`. `silt_morph.py`, the init patch
(BOW), one note held 1.5 s:

| MORPH | 0 | 32 | 64 | 96 | 112 | 120 | 127 |
|---|---|---|---|---|---|---|---|
| peak, dB against 0 | 0 | +0.5 | -5.0 | -9.5 | -11.2 | -11.9 | **-31.6** |
| rms while held, dB | 0 | -0.4 | -9.7 | -13.8 | -15.5 | -15.7 | **-45.1** |
| silent blocks while held (of 2,250) | 0 | 1 | 1 | 1 | 1 | 2 | 57 |

The last seven steps of the knob take 20 dB (30 dB of rms). The audition model is the sound the owner
approved, so MORPH's top may be as he heard it; a knob whose last step all but mutes the machine reads as a
fault from the player's seat. If it is not meant: floor the steady part (`1 - 0.9 morph`), or make up the
level with `morph`. The model changes, so the DSP follows. (SILT ends only when **released** and under -80 dB,
`:879`, so its silent blocks do not end the note: the rule Q-B1 asks for.)

### Grade C

**G-C1 (C, *read*; B if the frame's reserve past the limit is under 33,000 cycles, which this pass cannot
measure). STRATA's trigger block is booked a third under its measured cost.** `fascia/program.py:4142`:
STRATA's `G.around` has no `floor=` and no `expect=`, so a note on a slot STRATA has not just played is
booked `FLOOR` 60,000 (`guard.py:94`). `fascia/program.py:138`, the same commit: "its heaviest strike is
93,367". `TAKEN-v0.40.md` (V-B1) says why that direction matters: "An underestimated floor can overrun the
frame (v0.18's silence was this kind of thing)". The guard adds each voice's expectation to the time already
gone, so the error does not add up over a chord: the last voice let in can run about 33,000 cycles past the
limit. FASCIA's own dispatch (`:4084`) is booked the same 60,000 (its strike was 112,800 in the ledger's v0.27
row), so this is the walk's habit, not STRATA's alone. **To take:** `floor=` STRATA's measured strike with the
margin the others got (or an `expect` by panel, as DIGIDRUM's), and the same question put to FASCIA's.
Otherwise one line in the code saying what reserve covers 33,000 cycles, with its measurement.

**G-C2 (C, *read*). The floors' re-measurement is not what `TAKEN-v0.40.md` said it would be.** `102a8fc`.

- `DGD_HEAVY = 37_000` with the comment "CY 32,398; x 1.15: 37,000". 32,398 x 1.15 is 37,258: the floor is
  under its own stated margin (1.142). `LIGHT_FLOOR` is over its own (29,754 to 30,000).
- V-B1's row promised "a voices-left-out case before and after". The commit changes two constants and the
  runner's `rprof` list; no case counts voices left out on a step of several hits, before or after. So the
  gain (the point of the change) and the risk (a floor now 15 % over a model figure, not a unit's) are both
  unmeasured where the floor speaks.
- SILT's and LIGATURE's 60,000 (V-B1 named them) are as they were. SILT was 15,400 to 35,700 in the ledger's
  v0.27 row: still booked up to four times its cost on a trigger block. One line of why, or the measurement.
- The 15 % is over the cost **model** with the hooks out. What the model leaves out on the unit (cache, the
  first block's cold tables) is what the old 36,000 was, by accident, covering. A sentence on what the margin
  is for, and which measurement on a unit (or on stock's own figures) backs it, belongs beside the number.

**S-C1 (C, *measured, model*). STRATA's model is not finite deep in its tail when COHE is on.**
`strata/live.py:254-256`: `ia = recip(amax) if amax > 0`, `rel = target * ia`. A note that decays (DETH under
127) and is never ended multiplies `lvl` down for ever; once `amax` is a float32 denormal, `recip` overflows,
`rel` is inf or NaN, and with COHE over 0 it reaches the phase. `strata_tail.py`: DETH 0, COHE 64: not finite
from block 1,562 (1.04 s), 1,355 blocks after the last audible one; DETH 20, COHE 100, EROD 60: from block
3,805. With COHE 0: never. Two things stand in front of it on the unit: the quiet rest ends a silent voice 43
ms after it falls under -96 dB, and `sanitize` zeroes a block that is not finite. And the SHARC has no
denormals, so the unit may never get there, which is its own point: **in that range the model (numpy) and the
unit cannot be the same bits**, and no case runs that long (the longest STRATA case is 18 blocks). **The mend
is the voice's own end:** when not held and `amax` is under, say, 2^-24, clear `on` (and `ia` 0 below that).
STRATA then ends by itself, exactly, with no dependence on what the track's chain does after it; it is the
end rule the last three reviews asked for (N-B3, S-B3, O-B3), for the one engine that has an envelope.

**L-C1 (C, *read*). LIGATURE now waits for the link, and nothing says so.** `dsp.py:316-320`,
`fascia/program.py:4102`: STRATA took the DSP upload past 1 MiB, so LIGATURE's patches (6.8 KB) and STRATA's
tables go over the sample link at power-on; both machines are silent until READY's magic, as ORGAN and SMEAR
are. For a player: LIGATURE, which sounded from the first block through v0.40, is now silent for as long as
the tables take, and for good if the link's send fails (v0.35's subject), with no sign on any page. Not
measured: the time from power-on to READY (it is the number to put in the notes). `LINK_TABLES_BYTES`
(`dsp.py:315`, 0x9000) is no longer read by anything and no longer true (the tables are 0x9280 bytes): the
only bound left is `TABLE_ROOM`'s in `test_waverider_dsp.py:520` and `link.c:816`. Remove the name or check
against it. With the upload at its end, the next engine has nowhere to go but the link too: worth the plan's
line now.

**P-C1 (C, *read*). The strip, the LEVEL bar and FX's box came without a gate case.** `a2dfa18` changes the
gate only where the cells moved (`cell()`'s geometry, nine copies); `8df7170` (`lev_strip`) and `fx_box`
change no gate file. Nothing asserts that columns 0 to 19 hold stock's strip on our pages, that the bar's fill
follows the track's level (0, 64, 127; a p-locked level with its trig held), that FX is drawn on CONTACT and
CHORUS and SYN on the rest, or that TRK held inverts FX's box. `lev_strip` reads record 10's range from the
record (`r[3] - r[2]`): right if those are min and max, which only a screenshot against stock's own page
proves. **The case:** one machine page beside a stock page, columns 0 to 19 equal pixel for pixel at three
levels; control: the level poked on one only. `CLAUDE.md`: a new feature brings its step in the same commit.

**P-C2 (C, *read*). Two leftovers on the page.** `smp_page.c:1163-1167`: the loop that cuts a value "never
past the 26-column cell" can never run: `vb[6] = 0` caps the text at six characters and `TW(6)` is 23, under
its limit of 24. Either dead, or `TW` (the 3 x 5 font's width) is the wrong measure for `FONT` and the guard
does not guard: the build session knows which. And with `WR_CPU_MARK 0` (the owner's word), `cpu_mark`,
`smp_skipped_any`'s callers in `md_page.c` and `page.c`, and `cpu_last` are dead code in an image with about
1 KB to spare. To know, not to argue: from v0.41 **a voice left out by the guard has no sign anywhere**.

**T-C1 (C, *read*). What STRATA's tests do not reach.** Every case in `test_strata_program.py` and
`step_strata` is 8 to 18 blocks (12 ms): BRTH (to 3 s), SPRD (to 3 s), DETH, FLOW, SETL's settling and EROD's
cells (4 to 64 a second) have barely moved when the case ends, and the tail (S-C1) is never reached. No
garbage-state case of its own (ORGAN has `test_garbage_state_starts_clean`). No STRATA chord on one trigger
block against the guard (G-C1), none beside FLEX or SMEAR, no p-lock on every step. The ColdFire step is
SPALL's with the names changed (its locals are still `CTg`), which is fine and is all it is.

### Seen and found right

- **ORGAN's breath and bound** (`99584cd`, *read*): the glide is exact ((i + 1) / 32 counted in `gi`), `lflp`
  starts at 1.0 in `fresh` and at the note; the bound is K + (1 - K) u / (1 + u): slope 1 at the knee, never
  1.0; under 0.9 and with BRTH 0 the same bits as v0.40 by construction (`fgl` stays 0). It answers O-B1 and
  O-B2. The 0.2 floor and the bound change BRTH's sound: the owner's ear, as the commit says.
- **The memory moves** (`dsp.py`, *read*): each has its error raised at build time; the tables' overlap check
  replaces the old next-table check and is stricter.
- **The quiet counter's garbage** (`test_organ_program.py:90`): the test now feeds zeros there, with the
  reason given; right, since a voice only starts on a note and a note zeroes the count.
- **`test_fascia_program`'s ceiling** 34,000 to 36,000 instructions: a sanity bound following the code; the
  room itself is checked elsewhere (`test_waverider_dsp`). Not a loosening of a gate.
- **STRATA at its knobs' ends** (*measured, model*, `strata_sweep.txt`): every control at 0 and 127 and five
  mixed panels: finite, peak 0.49 to 0.91, under 3 % of samples past 0.8 at the loudest (MASS 127), notes 0,
  24, 108 and 127 finite. BRTH 127 is at 0.011 in its first 43 ms: over the rest's threshold, so a slow
  attack is not cut.

## 3. Time and memory

No cycle was measured by this pass (no SHARC emulator). The build session's own figures for this release
(`102a8fc`, `RPROF_NOHOOK`), not measured again: ORGAN 20,098, CONTOUR 24,712, SPALL 25,873, DIGIDRUM's light
types at most 19,831, SD VINTAGE 31,183, CP 23,454, CY 32,398, **STRATA's heaviest strike 93,367**. No figure
for a held STRATA block or for its init patch is in any commit: that is the number that says how many STRATA
voices a player gets (at 93,367 x 1.25 the fourth of four is left out under a limit of 400,000), and it
belongs in the notes.

Counted from the committed `sharc_code.json` (bytes of each stage's parcels): fascia 142,648 to **151,146**
(+8,498: STRATA, the quiet rest, ORGAN's glide and bound), perc 9,334, smp 24,272, smear 6,888, mverb 3,712
unchanged; every stage 188,122 to 196,620. The upload's and the image's bytes to spare were not measured (no
build here); the upload is by the build session's own account at its end (L-C1). Ledger rows: `LEDGER.md`.

## 4. What nobody asked

**The subsystem.** SILT is next in turn (the bench's feedback could not be read, so the choice is by turn).
This pass spent its Part 2 where the release itself opened a question nobody had put: **how a voice ends**,
read across every engine from the player's seat, with STRATA (new) and SPALL played in their models. SILT was
played at every control's ends (below, with one finding, I-B1) and read in part. **Next in turn stays SILT**
(its whole read), then LIGATURE.

**The questions.**

- *Does stock already have this, and is ours weaker?* Stock ends a voice when its AMP envelope has closed
  after the release. SILT ends itself "released and this quiet". The quiet rest is weaker than both: it has
  no release in it (Q-B1, Q-B2). FASCIA reads the note-off since v0.39; the same word is there for the
  others.
- *Is each limit measured or assumed, and how often does the protection trigger when it need not?*
  43 ms and -96 dB were taken from the Monomachine's rule (v0.29) and never measured against the engines they
  now govern: SPALL's init patch trips it at 0.22 s (measured). STRATA's floor is assumed (the default) and is
  under the measurement beside it (G-C1). `DGD_HEAVY` is under its own margin (G-C2). SILT's and LIGATURE's
  60,000 remain unmeasured.
- *The first five minutes with STRATA.* The init patch sounds at once (peak 0.75), decays (DETH 70) and never
  goes silent by itself inside 1.5 s. SCAN, SIZE, DENS, MASS do what their names say in level terms. FORM
  down fades it out (S-B1). SEED is read at the note only: turning it changes nothing until the next trig
  (right for a structural seed; the manual should say so). A chord: not measured (section 3).
- *What can never be seen?* A voice the quiet rest ended (Q-B1/2): no sign, and now no CPU marker for the
  guard's either (P-C2). LIGATURE and STRATA silent before READY (L-C1).
- *What was never tested because the same session wrote its test?* The quiet rest's case proves the mechanism
  with a silence made by hand, and never asks an engine to play through its own (Q-B1). STRATA beyond 12 ms
  (T-C1). The strip and the bar (P-C1).
- *Is there a simpler way?* One end rule for all: released, and quiet after the AMP. One mechanism instead of
  two for STRATA: its own envelope ends it (S-C1).

**SILT at its controls' ends** (*measured, model*, `silt_sweep.py`, the 32 controls at their first and last
value from the init patch, one note held 1.5 s of 2 s: 57 rows). Every row finite; peak 0.27 to 0.95 (VOICES
127 the loudest, SPEED 0 the quietest) but for **MORPH 127 at 0.02 (I-B1)**. Its own end works as its comment
says: released and under -80 dB, never while held. SILT was not read whole (`live.py` is 960 lines; `:340-480`
and `:860-960` were): the guard's 60,000 for it (G-C2), its four-voice cap in the ColdFire and its pages are
still to do, so SILT keeps its turn.

**The users' reports.** Not read: the bench repository is not reachable from this run (TAKEN-v0.40's 6.7,
"for the owner": the task needs remaking in a chat with both repositories). So no recurring complaint is
named with its cause here, and none is claimed explained.

## 5. Optimizations

None made. Proposed, small: STRATA ending itself (S-C1) frees a slot's whole cost from the block its envelope
is gone rather than 43 ms and a chain later, bit-exact while it sounds (an hour, with its case).

## 6. For the build session

1. `perc/program.py:100`: the quiet rest only for a released voice (or SPALL left out while DENS > 0), and the
   held-SPALL case (Q-B1, Q-B2).
2. `strata/live.py:66` and `:216`: `bip` clamped at -1; FORM's dry part or centre (S-B1); a level check for
   FORM in `test_levels_are_sane`.
3. `fascia/program.py:4142`: `floor=` for STRATA from its strike (G-C1); `digidrum/program.py:793`: 37,000 or
   the comment (G-C2); a line each for SILT's and LIGATURE's 60,000.
4. `silt/live.py:456`: MORPH's top, after the owner has heard it (I-B1).
5. `strata/live.py:254`: the voice's own end, `ia` 0 under a floor (S-C1); one case of 2,000 blocks.
6. `dsp.py:315`: `LINK_TABLES_BYTES` removed or enforced; the time to READY in the notes; LIGATURE's wait in
   `FIRMWARE.md`'s known issues (L-C1).
7. A gate case for the strip, the bar and FX (P-C1).
8. `smp_page.c:1163`: the cut that cannot run; the CPU marker's dead code (P-C2).
9. STRATA: a garbage-state test, a chord on a trigger block, SEED's "at the note" in the manual (T-C1).

## 7. Not checked

- Anything on a SHARC or ColdFire emulator; any gate step; the built file; the screens as drawn (the strip,
  the bar, FX, the 26-column cells: read only).
- The cycles of anything. The time to READY. Whether a mute reaches the buffer the quiet count reads.
- Q-B1 on the DSP itself: the finding joins the rule as read to the model as run; the runner case in section 6's item 1
  is the proof either way.
- ORGAN's new sound; STRATA's sound at all (no render was listened to: there is no ear here).
- The bench's feedback reports.
- SILT whole (Part 2's turn): played at its ends and read in part.

**Run here, for what it is worth:** `test_strata_program.py -m "not slow"`: 34 passed (the DSL program in run
mode equals `live.py`; it is not the SHARC). `test_organ_program.py -m "not slow"`: 41 passed, the new breath and bound case among them.
