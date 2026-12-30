# Release review: v0.62-t20 (`rc/v0.62-t20`, `24027590`)

Reviewer's pass of 2026-12-30, before the gate. Advisory: the build session decides every item.

**What was reviewed.** No message from the build session reached this run. `rc/v0.62-t20` is the newest `rc/*` with no
review, so it was taken, against the source 0.62-t19 was gated from (`9edcd783`, the commit `2b37c1cf` names): 44
commits, 68 hand-written files.

**How it was done: by reading, with two small measurements.** This session has no emulator, no selas and no bench
(`De-Pattern/DN2-Rift-bench` is not among this task's repositories: the users' reports are QA's assessment of
2026-12-29 from the project, by id). No gate step, scene or unit test ran. Measured here: the DSP objects' sizes
(Time and memory), and stock OS 1.11's own parameter records for the filter pages (B1, C1), read from the owner's
stock file in a scratch folder and never copied anywhere. Every other statement is from the source, with its file.

Read whole: `felt/coldfire.py`, `felt/program.py`, `docs/felt.md`, the runner's `step_felt`, `emu_felt_load.py`,
`test_felt_coldfire.py`'s mark test; the diff of `link.c`, `rec.c`, `fmt.c`, `lig.c`, `smp_page.c`, `dsp.py`,
`guard.py`, `ship_gate.py`, `gate_hwrules.py`, `sharc_memmap.py`; `sampler/program.py`'s `resting`, `read_frames`,
`read_block`, `ramped_out`, `stretch_block`; the model changes of JUNCTION, SPALL, SILT and `fxrest`. **Not read**:
`strata`, `silt/program.py`, `spall/program.py`, `junction/program.py` (the DSL halves), the runner's other 200 changed
lines, `emu_pools.py`, `emu_felt_page.py` past its header, the generated objects.

## Headline

**Nothing found that could harm a unit.** FELT's DSP half is careful: every write it makes is a fixed count, its
stages cannot run away on a finite input, the walk's check sits before it, and stock's own filter types keep their
words, output and instruction count.

What deserves a run before this build's gate, in order:

1. **A FELT sound on another firmware leaves 0x2B6D in a control the next filter owns** (B1). Stock's own records say
   slot 66 is a live knob on four of the five other filter pages, and on one of them a three-way choice (0 to 2).
   `emu_felt_load` stops at LOAD; nobody picked another filter afterwards.
2. **The test of a filter changed while it sounds passes anything under 4**, at FREQ 90 and up only, with no control
   (B2). FELT keeps its states divided by T (57 times larger than stock's in the same four words).
3. **FELT writes words 17 and 18 of stock's Lowpass 4 record; neither `felt.md` nor the docstring's "what it writes"
   lists them, and nothing shows stock leaves them alone** (B3). The scene cannot see a clash by construction.
4. **On its page FELT is Lowpass 4 pixel for pixel**: nothing on the FLTR page says which of the two a track is on (B4).
5. **A ringing sample that costs 3,210 instructions is asked 25,000 of room** (B5: the auditor's F166, deferred; it is
   the kind of protection the charter grades).

## Findings

### B1. The mark is a real control's value everywhere but on Lowpass 4 (measured on stock's records; the consequence not run)

`felt/coldfire.py`: SAVE writes type 1 and `MARK` 0x2B6D into the stored word of slot 66; any other firmware's LOAD
copies it into the live sound's slot 66. Stock's 321 parameter records (`0x401F7F94`, 60 bytes each; the same table
`test_the_marks_word_is_not_lowpass_4s` reads) for slot 66:

| page (filter type) | slot 66: min, max, default |
|---|---|
| 5 (type 0) | 0, 0x7F00, 0 |
| 6 (type 1, Lowpass 4) | no record |
| 7 (type 2) | 0, 0x7F00, 0 |
| 8 and 10 (types 3 and 5) | 0, 0x7F00, 0x7F00 |
| 9 (type 4) | 0, **0x0200**, 0 |

So on stock, DN2 mk2 or an older RIFT, a player who loads a FELT sound and then picks another filter in MACHINE SEL
gets, unless the pick writes the page's defaults:

- types 0, 2, 3, 5: that page's third knob at 43.4 of 127, a value he never set (where types 3 and 5 would start at 127);
- type 4: a choice of three holding 43.

Stock meets the second case by itself (type 0's knob at 100, then type 4), so it very likely resets or clamps, and then
this is nothing. But that is an inference: **the release's promise is "loads on stock without harm", and the only run
behind it ends at LOAD.** The run that settles it is small: in `emu_felt_load.py`, after stock's LOAD of the marked
sound, pick each other type through stock's own setter (as `emu_felt_page.py` picks rows), read slot 66, draw the FLTR
page and build one frame. If a pick does not reset slot 66, the cure is on our side and cheap to think about before the
format is in users' projects: after this release the mark's value and place cannot change.

The same on RIFT itself, smaller: LOAD clears live slot 66 for FELT, so FELT then type 3 or 5 gives that knob 0, not
stock's default 127, if a pick writes no defaults. Same run, on the build.

### B2. Lowpass 4 and FELT by turns: the bound is 4, the FREQ is high, and there is no control (read)

`sharc_waverider_m5.py step_felt`: `frame(1 if b % 4 < 2 else FELT, b, reso=127)` for 12 blocks, passes on "the model's
words, finite, peak under 4". `felt/program.py` puts a full-scale voice at 0.099 at the filter and keeps S[9..12] divided
by T (0.0175): the same four words hold stock's states at one scale and FELT's at 57 times that. Everything rests on
stock's setup clearing the record when the type changes (the docstring says it does; the DSP's filter number does
change, 3 to 7).

- **The bound does not test that.** If the track's buffer is in the filter's units, a peak of 4 is 32 dB over a
  full-scale voice. The check should be against the same notes on Lowpass 4 alone (say within 2 times its peak), in
  both directions.
- **FREQ is 90 to 123 in every frame of the scene**, where a stale state is gone in a few samples. A stale state rings
  longest with FREQ low: run it at 30, and with the change on the block after a strike.
- **No control**: nothing shows the check fails when the clearing is skipped. Poke S[9..12] with FELT's last states
  into the first Lowpass 4 block: that must fail.
- A player reaches this without MACHINE SEL: sound locks from the pool with Lowpass 4 on one step and FELT on the
  next change the type every step. Worth one case in the scene.

Graded B because the release adds the hazard and the test that guards it would pass with it present; no fault was seen.

### B3. S[17] and S[18]: written, undocumented, and invisible to the scene (read)

`felt/program.py core`: `p.sti(17, 4, 10)` and `p.sti(18, 4, 11)` every block (the last block's kx and kz), read back
in `glide`. The module's "What it writes" and `docs/felt.md` name S[9..12] and S[5..8] only. The record is stock's
Lowpass 4's (59 words), filled by stock's own setup, which FELT keeps for FREQ, the envelope, key tracking, RESO and
their smoothing.

- Nothing in the tree says which of the 59 words stock's setup and loop use. If stock keeps a smoother's state in 17
  or 18 (or in 5..8), FELT overwrites it every block and FREQ or RESO would step or drift on a FELT track.
- **The scene cannot see it**: its model runs "on the DSP's memory at its entry" each block, so whatever stock's setup
  made of a damaged word is the model's input too. Word for word holds either way.
- One run answers it: trace stock's reads and writes of S over a Lowpass 4 note with FREQ on an LFO and the envelope
  moving (the memory checker already hooks every access), and list the words. Then put the list in `felt.md`. A
  second, cheaper proof: G = S[1] and k = S[14] at each block on a FELT track against the same frames on Lowpass 4:
  they must be equal, since the setup is the same code.

### B4. Nothing on the FLTR page says FELT (read: `emu_felt_page.py`'s own requirement)

The step requires FELT's page to be Lowpass 4's "pixel for pixel, at the same settings". Stock's six types tell
themselves apart by their knobs and curve; FELT is the first that does not. Two tracks with the same page and the same
numbers sound different, and the only place that says why is MACHINE SEL. The curve drawn is also Lowpass 4's, which
FELT's is not (four corners spread by 2.5, a rounded peak). A player comparing patches, or reading someone's screenshot,
cannot know. Stock has no name on this page to borrow, so this is ours to add: one short mark in the page's free corner
would do. Not a fault; the charter's "what can never be seen".

### B5. `SMP_SLOW`: 25,000 asked of every ringing block (the auditor's F166, deferred to 0.62-t21; not measured here)

`sampler/program.py:2423` and `:4009`. Since `read_block` a ringing ONESHOT is 3,210 instructions a block (the build
session's figure); the guard still asks room for the slow block, which only the wrap's and the end's blocks need.
`TAKEN-stability.md` agrees it is right and defers it. It is listed here because it is exactly the fault this review
exists for (a voice left out with time free) and because the reason to wait is "the 8 + 8 pattern loses no note today":
one pattern. **Asked: how many sample blocks are left out with the frame's end under LIMIT, counted in `lsoak` on the
12-track and the mixed pattern**, so the deferral carries a number.

### B6. The owner's lost take of 2026-12-28 is still without a proven cause (carried)

`TAKEN-v0.62-t20.md`: "The report stays open". t20 adds the right belt (naming asks the copy at once; NO on FILE NAME and
on ASSIGN keep it; `recflow` by key), and 0.62-t19 closed the shared slot. Under the charter an unexplained loss of data
stays a B until the owner's next takes say otherwise.

### C1. "Not a value a knob leaves there" is asserted as `MARK & 0xFF` (measured in part)

`test_felt_coldfire.py:51`. That holds only if no slot 66 control keeps a fine value. In stock's records the word at
offset 20 is 1 for every page's FREQ (slot 67) and 0 for every slot 66 and 68; if that word is "fine steps", the knob
cannot leave a low byte and the claim is right for the knob. It is not shown for a 14-bit NRPN or a pasted value. If it
is wrong: a Lowpass 4 sound whose slot 66 was once left at 43.43 by another filter comes back as FELT, one value in
32,512. Cheap belt on our side: SAVE of a true Lowpass 4 whose live slot 66 equals MARK stores it one step off.

### C2. `read_block`'s frame count is bounded above, not below (read)

`sampler/program.py read_block`: R11 = trunc(min(64 x rate, 136)) + 8, refused if over 136; `read_frames` then loops
R11 (f32) or (R11 + 2) / 2 by a logical shift (i16) times, writing into L1. Every other write in the new reader is a
fixed count. A rate that is not a number, with a `trunc` that saturates, makes R11 negative: past both tests, and a
loop count of a billion. I could not find a way to a non-finite rate (it comes from tables), and the model defines
`trunc`; this is one compare for a class of fault that stops the DSP: `R11 < 8 -> slow`. The same in `stretch_block`
(`R11 < 4`).

### C3. The gate's new steps (read)

- `emu_felt_load.py` has cases, no control that fails. Proposed: the build with SAVE's site put back to stock's six
  bytes must FAIL "stock reads Lowpass 4" (it stores a 6).
- `step_felt`'s cost limit is `FELT_MOST = 3,500` against 2,130 measured by the build session: a loop that grew by
  1,300 instructions a voice, on sixteen tracks, would pass. 2,300 would hold it.
- The scene's input is one stock machine at one level. FELT's sound depends on the level it is given (T is derived from
  "a full-scale voice is 0.099", an FM voice's figure): a FASCIA or sample track's level at the filter is not in any
  test. Not a fault, a number worth having beside the renders.
- Nothing widened or loosened that I could see: `code-fresh`'s order, `hwrules`' ranges and the memory map all gained
  FELT; `sharc_memmap.py` now leaves `a2f` out by `glass.coldfire.ON`, which is right while FELT stands in its room and
  wrong the day both are on (`coldfire.py` already raises on that).

### C4. Smaller

- `felt/program.py sub()`: the pairs are `(10, "kz"), (11, "kx")` where `coefficients` and `glide` have R10 = kx and
  R11 = kz. It is right (the sample loop wants them swapped); a comment would stop the next reader "fixing" it.
- FELT's reset (a state past 1e6 or not a number) comes after the block is written: that one block goes on down the
  chain. Unreachable with finite input as far as I can see; noted because the plate and delay keep what they are given.
- `felt_load` clears live slot 66 only for FELT. A marked sound that comes back on another type keeps 0x2B6D as that
  type's control: B1's case, on RIFT.
- SPALL `Q_MAX` 700 to 90 changes every saved SPALL patch with Q up. The owner chose it by ear; the announcement
  should say old patches ring shorter, and `ROUND_Q = False` is the way back.
- `lig.c`: `lig_poll` is not behind `WR_LIG_EDIT`. Harmless (its state is only set by `lig_pop`), 3 KB is back either way.

## Time and memory

Measured by this review: the DSP objects in `sharc_code.json`, bytes, `9edcd783` to `24027590`: `fascia` 131,386 to
132,324 (+938), `smp` 24,246 to 25,032 (+786), `fxrest` 626 to 640 (+14), `felt` new 1,466; all objects 191,966 to
195,170 (+3,204). The image's room and every cycle count: not measured here. The build session's figures, quoted not
checked: FELT about 2,130 instructions a voice a block (stock's Lowpass 4 2,208); a ringing ONESHOT 8,300 to 3,210
instructions and 224 to 13 DDR reads; a silent sample track about 1,800 cycles less; 8 + 8 with FELT on every track,
0 of 96 notes lost over 1,000 blocks.

## What nobody asked

**Subsystem taken: MACHINE SEL's FLTR column and the filter page, whole, from the player's seat** (in turn: "MACHINE SEL
and the machine pages"; the filter column because it is what this release adds and what a saved sound now depends on).
The machine column and the machine pages were not re-read. **Next in turn: the engines, JUNCTION first** (its hats and
cymbals glitch is the oldest report without a cause).

- **Does stock already have this, and is ours weaker?** Stock has Lowpass 4; FELT is the owner's variation on it and
  reuses stock's setup, page, p-locks and destinations, which is the right way round. Where ours is weaker: the page does
  not say which filter it is (B4), and the curve drawn is not FELT's.
- **Measured or assumed?** Measured: the cost, the model against the DSP, stock's types unchanged, the stored sound on
  four other firmwares at LOAD. Assumed: that a filter pick on stock resets slot 66 (B1); that stock's Lowpass 4 leaves
  S[5..8], S[17], S[18] alone and clears the record on a change (B2, B3); that no control leaves a fine value in slot 66
  (C1); that every source arrives at the level T was set for (C3).
- **The first five minutes.** Pick FELT: Lowpass 4's page, FREQ and RESO where they were. First note: a darker Lowpass
  4, by design. A chord, a fast run: per track, nothing new. A pattern change with sound locks across the two types:
  B2. A project from an older version: untouched (an old stored 6 still loads as type 0). The sound taken to a friend's
  stock unit: Lowpass 4 at the same FREQ and RESO, until he picks another filter (B1).
- **What can never be seen?** Which of two identical pages is FELT (B4). FELT's restart after a runaway state (no mark;
  unreachable as far as read). A sample voice left out by `SMP_SLOW` does keep its CPU mark now (`guard.around`'s
  `sounds`): good.
- **Never tested because its builder wrote the test?** A pick of another filter after a foreign LOAD (B1); the change of
  type at low FREQ and against a control (B2); FELT's FREQ and RESO against Lowpass 4's on the same frames (B3); a
  project (not a sound) saved with a FELT track and opened on stock. By pattern search stock has one instruction that
  stores the live filter byte (`0x400DD754`) and one that loads it (`0x400DD2C6`), which fits one converter for every
  road; other addressing forms were not excluded.
- **A simpler way?** No: the eighth table entry is the least code that could do it, and it costs stock's types nothing.
  `a2f.asm` is still assembled "for its record" and not loaded; it could leave `code-fresh` until it is wanted.

**The users' reports, each with a cause** (QA's assessment of 2026-12-29 and `CLAUDE.md`'s list; the bench not read):

| report | cause in the source | state |
|---|---|---|
| Q-R-49 the DSP stopped on 0.62-t17 | a right shift beside a memory move assembled without its count's sign (`e6749c8d`); how it passed: the gate's reuse missed the runner and DSP code under PyPy (`f84e07a3`), and no ledger of instruction shapes (`54da0680`) | closed on a unit; whether the bench row says so, not seen |
| Q-R-51 a take lost to a loading sample | a load and a recording shared a slot (`81023cf7`) | fixed in 0.62-t19 |
| the owner's take of 2026-12-28 | a cause that fits, not proven | **unexplained** (B6) |
| Q-R-50 no waveform after a take from MAIN | a normalised take was not sent back to the DSP (`e77e8b96`) | fixed in 0.62-t19; no unit report seen |
| Q-R-13 fades, Q-R-20 SILT | the guard thinning voices; SILT's cache lines (`c4c69b5c`), REST_SILENT | in work; the owner's photo of 0.62-t19 awaited |
| JUNCTION's silent panels | INJ SCATTER with BEHV COLL; TOPO LAM at ECO (`8d07d68f`, `e6b61132`) | fixed here |
| JUNCTION hats and cymbals glitch; a sample after CLEAR + reload; +DRIVE previews loud; slight distortion on a sample; click when switching; Q-R-10; Q-R-14 | none found in this diff | **unexplained**, carried |

## Optimizations

None made: no bench, so no cost or likeness could be measured, and the charter allows no number that was not.
Proposed, small: F166's cure (B5) once its count exists.

## For the build session

1. `emu_felt_load.py`: after stock's LOAD, pick each other filter; slot 66, the page, one frame (B1). The same on the build.
2. `step_felt`: the turns against Lowpass 4's own peak, at FREQ 30, with a control that fails (B2).
3. Trace stock's use of the Lowpass 4 record; list FELT's S[17], S[18] in `felt.md` and the docstring (B3).
4. A mark for FELT on the FLTR page (B4), if the owner wants one.
5. `read_block`, `stretch_block`: a lower bound on R11 (C2).
6. `emu_felt_load.py` a control; `FELT_MOST` 2,300 (C3). A comment at `sub()`'s swapped pair (C4).
7. The announcement: SPALL's rounder rings change saved patches; a FELT sound is Lowpass 4 elsewhere.

## Not checked

Everything that needs a run: all cycle counts, the image's room, every scene and gate step, the screens. STRATA's,
SILT's, SPALL's and JUNCTION's DSL halves and the runner outside `step_felt`. `REST_FAST` (a silent sample track
skipping its controls) was read only as far as its two exceptions. The project switch's six-second wait (`smp_pl_idle`,
`rs_poll`) was read and nothing found, without `pools.c`'s side. The bench's feedback newer than 2026-12-29. How FELT
sounds: the owner's.
