# Review of v0.41 (STRATA, the quiet rest, the floors, the track strip)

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
