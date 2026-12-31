# Release review: v0.62-t22 (`rc/v0.62-t22`, `57421ec8`)

Reviewer's pass of 2026-12-31, before the gate. Advisory: the build session decides every item.

**What was reviewed.** No message from the build session reached this run. `rc/v0.62-t22` is the newest `rc/*` with no
review, so it was taken, against the source 0.62-t21 was gated from (`02293458`, as `FIRMWARE.md` names it): 6 commits,
13 hand-written files.

**How it was done: by reading.** This session has no emulator, no selas and no bench. `De-Pattern/DN2-Rift-bench` is
not among this task's repositories (a scheduled run cannot add one), so the users' reports are QA's assessment of
2026-12-31 from the project, by id. `test/test_sampler.py` does not import here (it wants the Machinedrum file the
bench has), so **no gate step, runner scene or unit test ran**. Part 1's only numbers of mine are byte counts from
`sharc_code.json` and arithmetic on constants in the tree; each says so. Part 2's are measured on JUNCTION's float
model, which does run here. Figures quoted from the stability auditor's
report 97 (which ran this same commit's DSP) are marked as its own.

Read whole: the diff of `rec.c`, `sampler/program.py`, `sampler/machines.py`, `smear/stage.py`, `fascia/program.py`
(the sanitizer's new lines and what stands around them), `coldfire.py`, `cpage.py`, `gate_sharc.py`,
`gen_rift_manual.py`, `emu_coupled_flex.py`, `test_sampler.py`, the runner's `step_mainmark` and `step_smrnan`,
`docs/restart-reason.md`, `TAKEN-v0.62-t22.md`; `sampler/program.py`'s `start()` entry code, the recorder's source and
write (`recorder`, `record`), `pvmix`'s preview level; `rec.c`'s TRIM preview. **Not read:** the generated objects
(`*.asm`, `*.json`), `docs/memmap.json`'s 160 new lines beyond their shape, `sampler/live.py`.

## Headline

**Nothing found that could harm a unit.** The SMEAR cures (mk2's F97, F98) and the sliced-slot fix are small and
right as read, and the auditor ran the first on slots other than 0.

**One thing to settle before the gate, and it is about the owner's own request: the 12 dB lift lives only in the FLEX
voice, so every road out of that voice is now 12 dB off (B1).** A take played by a FLEX track and recorded again comes
in 12 dB hotter each time into a 16-bit take; TRIM's audition and the saved copy sit 12 dB (MAIN, IN: 16 dB) under
what the track just played. Before this release all three were level with each other by design ("at
GAIN 0 a take plays at its source's level"). The scene `mainmark` holds the difference as intended, so the gate
passes with it.

What a tester will meet besides:

1. **A sample sliced on the instrument in SAMP 44 to 86 plays 4 dB quieter than on every earlier RIFT; on REPITCH and
   STRETCH any instrument-sliced slot changes length** (B2; the 4 dB is the auditor's F173, measured by it). The fix
   is right. The announcement does not say it yet, and the unit test would not catch the 4 dB coming back.
2. **[FUNC] + D on R.LEN no longer reaches MAX by turning left** (C3): from 16 it stays. MAX is now past 128 only.
3. **Part 2 (JUNCTION's hats and cymbals, on the model):** with MEM at 0 nothing glitches down to a hit every 5 ms; with
   HAT's MEM up, equal hits come out up to 12.6 dB apart by design (J1): a candidate for the oldest unexplained report.

## Findings

### B1. The lift is in the voice only: a resample gains 12 dB a pass, TRIM and the saved copy lose it (read; arithmetic)

`sampler/program.py render()`: a voice on a buffer half multiplies its level by `10^(12/20)` = 3.98 (6.31 with the
MAIN mark). Every buffer entry is a take (`start()`: steps are at least 1, so `sla` is tagged and `nsl` is 0), so this
is every FLEX voice, an empty half included. Nothing else changed: the recorder, the preview, the save.

**(a) Recording a FLEX track.** The recorder's TRK source is "track t's audio ... the buffer Overbridge sends"
(`recorder`'s docstring), BUS is the sum of those, MAIN is the whole mix: all three are after the voice's level.
`record()` writes int16. So, at GAIN 0:

| pass | the take's peak |
|---|---|
| the first take, of a source at -24 dBFS (the tree's own figure for a source, `machines.py` at `MAIN_PLAY_DB`) | -24 |
| a FLEX track playing it, recorded again | -12 |
| and again | 0: at the clamp |
| a fourth | clipped |

Arithmetic on the constants, not a run. On 0.62-t21 every row reads -24 by the tree's own design (a take plays at its
source's level, MAIN's 4 dB included). For MAIN and IN I took that design at its word: if their tap is not exactly 4 dB
under what is heard, their rows differ from these by that much a pass. Who meets it: anyone bouncing a FLEX track
into another (the manual's "bounce"), and anyone recording MAIN while a FLEX track sounds, which the manual describes
as the normal case ("a FLEX track sounding is recorded too, the Octatrack way"). The comment at `FLEX_PLAY_DB` says
"nothing is clipped into a take"; that holds for the first take only. The stage is clamped to -1.0 .. 0.999969 before `record()` truncates it (read after the first push), so the third row clips and does not wrap.

**(b) TRIM and the saved copy.** `pvmix` plays a preview at int16 / 131072, a figure v0.47 tuned so that "a take's
preview" sits near a sample track at its default VOL and LEVEL (the comment's 0.48). With the lift the FLEX track
plays the take at 0.48 x 3.98; the preview is still 0.25: **17.6 dB under the track, where it was 5.7 dB under**
(20 log10 of the tree's own factors). So: the take sounds on the track, [FUNC] + [YES] opens TRIM, [FUNC] + [YES]
there plays it much quieter, [YES] saves a sample that plays 12 dB (MAIN, IN: 16 dB) quieter on any other machine.
The manual's new line owns the saved copy; it does not mention TRIM. A tester will report "saving makes it quiet".

**(c)** The manual's way back ("for a take at its source's level, set GAIN to -12") records 12 dB lower into 16 bits:
two bits of the take given away to cancel a playback gain.

**The question nobody asked:** the owner's words were "flex record gain needs to be boosted by +12db by default". The
tree answered with a playback lift so nothing clips in the recording. Three ways it could go, for the build session
and the owner's ear; none built here (no bench):

- keep it, and say so: the announcement and the manual name the resample (GAIN -12, or -16 through MAIN) and TRIM;
- make the copy carry it: the save already passes every chunk through a 16.16 gain for the RECORDER
  (`norm_chunk`, `docs/sampler.md`); the same pass could give a FLEX save its 12 dB, floored at the take's own peak
  so nothing clips. Then the saved sample plays as the buffer did, and TRIM's preview is the only gap left;
- take the lift out of the recorder's tap for a track that is playing a take (the recorder knows the source track's
  machine): a resample is level again. More code than the other two.

**Asked for, whichever is chosen:** a line in `mainmark` (or `flexlevel`) that records a FLEX track playing a take and
states the second take's peak against the first, so the figure is a decision in the gate and not a surprise.

### B2. A slot sliced on the instrument: the fix is right; two things around it are open (read; the 4 dB is the auditor's)

`cd774a00`: `render()` and `tempo()` now ask `nsl == 0` before reading a negative `sla` as a take. I read the three
readers of `sla` (`slice_bounds`, `render`, `tempo`): none is left bare, and a take cannot have slices (`start()` sets
`nsl` 0 whenever steps are there, and they always are for a buffer entry).

- **Users' saved work changes level and length, and the release's notes do not say so.** The auditor's F173 (report
  97, its measurement on `02293458` and on this commit): the old code read bit 15 of the slice table's address as the
  MAIN mark, so an instrument-sliced sample in SAMP 44 to 86 played +4.00 dB on every sample machine; from this
  release it does not. And `TAKEN-v0.62-t22.md`'s own row: REPITCH and STRETCH "fitted such a slot to a wrong length
  since v0.44". Both are fixes, and both move a sound a tester has saved. `TAKEN`'s row says only "would have played
  FLEX_PLAY_DB louder". **Asked for:** the two sentences in the announcement and `FIRMWARE.md`.
- **The test passes for a reason that is not the bug.** `test_slices_made_on_the_instrument_are_no_take` uses slot 1,
  whose table address has bit 15 clear. Its ONESHOT and GRID rows fail on old code only because every take is now
  lifted; with `FLEX_PLAY_DB = 0` (the switch's "as before") they pass on the old code. At SAMP 44 the test holds
  either way (the auditor's point; I agree after reading the test). One parameter.

### C1. `smrnan` holds the cure on slot 0 only, and its controls are the harness's own pokes (read)

- The sanitizer's address is `SMEAR_STATE_DDR + 512 x order_i`; the scene poisons track 0, where a wrong shift or a
  wrong index gives the same address. The auditor ran slots 5 and 11 by hand on this commit and it holds (report 97,
  section 3). Nothing in the gate keeps it so. **Asked for:** its line: a second track poisoned, track 0's mark kept.
- "The stage's power-on clears all 15 other states' marks" counts tracks 1 to 15. Slot 0's mark over a power-on is
  held by nothing.
- The first control is not the old code: it pokes the magic and the NaN back every block to block 40, after the cure
  has run. It shows that a poisoned state silences the next note; it would read the same whatever the cure did at
  block 12. The second control (no power-on: 15 marks stay) is a true one.
- Not a finding, a question: the cure runs when the sanitizer sees the block (non-finite or past 64). The commit
  message says the NaN "zeroed every block of the track from then on". If there is a kept state that makes SMEAR's
  output exactly zero and finite (not NaN), the sanitizer never fires and the track stays silent as before. The scene
  shows the NaN case reaches the sanitizer; I did not read `smear/program.py`'s limiter to rule the other out.

### C2. The gate check that skipped itself: the one name is fixed, the way it happened is still there (read; counted)

`smp_tail_raw` was not exported, so `emu_settings.py`'s `if "smp_tail_raw" in lay:` skipped the `raw` shot and the
step passed. It is exported now. The pattern stands: `grep -c '" in lay' scripts/emu_*.py` counts 26 such guards in 12
of the gate's emulator scripts (counted here; `TAKEN` speaks of 107 optional names, found some other way). The next
name dropped from `coldfire.py`'s list skips its check the same way, with a pass. **Asked for (a cleanup, no build
bytes):** the layout lookup in the emulator steps fails on a missing name unless that name is in a short reviewed
list of "not in RIFT", and each step prints how many checks it skipped, so the gate's record shows a number that
should be 0.

### C3. [FUNC] + D on R.LEN (read; every value walked by hand)

`rec.c knob()`: up from 1..127 lands on the next bar, 128 goes to MAX, MAX stays; down from MAX is 128, from 17..128
the bar below, **from 16 and under it stays**. All 129 values walked on paper: no value leaves 0..128, none skips a
bar. Three things a player meets:

- v0.54 to 0.62-t21 went 16 -> MAX on a left turn; that road is gone. A habit of two months ends without a sign on
  the screen. One line in the announcement.
- With R.LEN at 1..15, [FUNC] + left does nothing, and 1..15 never snaps to a bar that way.
- Up stops at MAX but down from MAX wraps to 128: the two ends behave differently. Deliberate by the comment; said
  here so it is a decision.

`emu_coupled_flex.py` 1g drives counts of 1 from 20 and counts of 3 across the range. Not driven: a count of 1 across
the range, a start under 16 going up, a start in 113..127.

### C4. `docs/restart-reason.md` (read)

A careful reading, marked as one. It is the only thing in this release about the unit restarting by itself on
21 December, and its own last line says the cause is not known. That stays **unexplained** in the table below. The
search would miss a reset register reached by a computed address, as the page says.

## Time and memory

Counted here from `sharc_code.json` (`object_parcels_be`), `02293458` -> `57421ec8`: `smp` 25,170 -> 25,200 bytes
(+30), `fascia` 136,760 -> 136,792 (+32), `smear` 7,550 -> 7,588 (+38); every other object the same; all objects
199,744 -> 199,844 (+100). **No cycle and no room in the image was measured** (no runner here). By reading: every
sample voice now loads and tests `nsl` once in `render()` each block and once in `tempo()`, and every FLEX voice does
one more multiply and store; a handful of instructions a voice a block. The room left in the 1 MiB image is the
preflight's to print: with +100 bytes it is the first number to read.

## What nobody asked

**Subsystem taken: JUNCTION's HAT and CYMBAL, on the model** (second commit, after the 45 minutes). Chosen in turn:
its hats and cymbals glitch is the oldest report without a cause, and today's assessment has no new RIFT bug report
to choose by. **How:** `junction/live.py` (the float32 model, numpy) run here; `Voice.trig`, the end of `Voice.block`
and `machines.py`'s INERT lists read. **Not read:** `junction/program.py` (2,731 lines), `cym2_*`, the tables, the
ColdFire page. Nothing ran on the DSP, so this says what the model does, and the DSP only as far as the gate holds it
to the model. Scripts: in the session's scratchpad, not kept (each is under 30 lines: 16 or 24 hits of one voice at a
fixed gap, note 60, velocity 1).

Measured, defaults unless said (HAT: OPEN 64, DEC 64, MEM 0; CYMBAL is CYMBAL 2):

| case | HAT | CYMBAL |
|---|---|---|
| 16 hits every 107, 53, 27, 13 and 5 ms: every sample finite | yes, all five | yes, all five |
| the same: the loudest hit's peak over the quietest's | 2.2 to 2.4 dB | 0.5 to 0.9 dB |
| 24 hits every 107 ms: energy of a hit, largest over smallest | 0.5 dB | 0.3 dB |
| the same: spectral centroid, highest over lowest | 93 cents (11.5 to 12.1 kHz) | 61 cents |
| the same with MEM 64 | **6.8 dB, 240 cents** | as MEM 0, bit for bit by its figures (MEM is marked inert there) |
| the same with MEM 127 | **12.6 dB, 495 cents** | the same |

The step from one hit's last sample into the next was also measured; on a noise source it is no larger than the steps
inside a single hit (0.36 to 0.62 against 0.85 for HAT), so it says nothing either way.

How long a voice runs after one hit (blocks of 32 samples; "heard" is the last block within 60 dB of the hit's peak):

| type, DEC | heard | the voice runs | blocks run past it |
|---|---|---|---|
| HAT 0 / 64 / 127 | 640 / 1,269 / 2,536 | 688 / 1,356 / 2,631 | 48 / 87 / 95 |
| CYMBAL 0 / 64 / 127 | 101 / 569 / 3,042 | 103 / 584 / 3,042 | 2 / 15 / 0 |
| KICK 0 / 64 | 223 / 1,489 | 224 / 1,489 | 1 / 0 |
| SNARE 0 / 64 | 185 / 790 | 226 / 790 | 41 / 0 |
| CLAP 0 / 64 / 127 | 32 / 140 / 909 | **150** / 162 / 909 | **118** / 22 / 0 |

What that gives:

- **J1 (B, a candidate cause, not a confirmed one). HAT's MEM makes hits up to 12.6 dB apart.** By design since v0.49
  (`Voice.trig`: "each hit different: pitch, tone, accent"), and 0 by default. With it up, the quietest of 24 equal hits is 6.8 dB (MEM 64) or 12.6 dB (MEM 127) under the loudest, and up to a
  fourth away in brightness: from the player's seat that is a hat that
  "glitches" or drops. On every other type MEM is the circuit's kept charge; on CYMBAL it does nothing. One name,
  three behaviours, and nothing on the page says the HAT's is a randomiser. **Asked for:** the reporter's MEM value
  (by id, in the bench); and for the owner's ear, whether 12.6 dB at the top is wanted or the accent's share should
  be smaller.
- **J2. At MEM 0 the model does not glitch** on any of the five rates, to 5 ms. So for a panel with MEM down the
  cause is not in `live.py`'s hit or retrigger. What is left, none checked here: the guard leaving a strike out or
  late in a full frame (the tree's own figures: `docs/stability/stage2.md`, "eight tracks struck at once, three notes
  lost, FASCIA and two JUNCTION"; a hat has no body to hide a late or missing strike behind); a lock or LFO moving a
  parameter that is latched at the trig; the DSP against the model on a retrigger (the gate's `jhatk`, `jstrike`).
  **The report stays unexplained**, narrowed to those three and J1. The quickest way to split them: the FUNC line with
  the glitching hat track selected, and whether it still glitches with every other track muted.
- **J3 (C). A short CLAP runs 118 blocks after it can be heard; a short SNARE 41; a HAT 48 to 95.** `Voice.block` rests
  a voice only when `n > 4800` (100 ms after the hit) and the block's peak is under -72 dBFS absolute. For CLAP at
  DEC 0 the sound is 60 dB down after 21 ms and the voice is paid for 100 ms. Is 4,800 measured or assumed? The
  comments give no measurement for it; it reads as a safe floor (and `si < ns` already keeps a voice with bursts due).
  **Proposed, not done** (no bench: no cost and no bit-exact proof possible here): the floor from the hit's own
  length instead of a constant. Saving: the voice's block cost x up to 118 blocks a clap; in cycles, unmeasured.
  Size: under an hour with the bench, model and DSP together, bit-exact to the new model.
- **The first five minutes with HAT:** the default hat is within 60 dB of its peak for 846 ms (OPEN 64, DEC 64), so on
  sixteenths every hit lands on a ringing voice and the voice never rests. That is a sound choice, not a fault; it
  means a default hat track costs a voice's time on every block of a pattern.

**Next in turn:** JUNCTION's DSP half (`program.py`, and its strikes under the guard) if a session has the bench;
else the next engine in MACHINE SEL's order.

The charter's questions, for this diff:

- **Does stock already have this, and is ours weaker?** Stock's recorder (and the DT2's, the Octatrack's) normalises
  on save, so a saved sample is never quieter than what was auditioned. RIFT's RECORDER does the same. FLEX's save
  does not, and from this release it is 12 to 16 dB quieter (B1). The mechanism is already in the tree.
- **Measured or assumed?** The 12 dB is the owner's figure, by ear. Assumed: that nothing downstream of a FLEX voice
  re-records it (B1a). The auditor read the worst case as 3.98 (6.31 marked) at the voice, far under the sanitizer's
  64, and did not run it; a take at full scale with GAIN up and LEV at its top was not worked out by anyone.
  **A protection that triggers needlessly:** none added.
- **The first five minutes:** a first take now plays 12 dB over its source, which is what was asked. The second thing
  a player does with a sampler is save or bounce: B1.
- **What can never be seen?** That a take's level and its saved copy's differ: nothing on TRIM, the name screen or
  ASSIGN says so. That a sliced slot changed level between releases (B2).
- **Never tested because its builder wrote the test?** A resample of a playing take; TRIM's audition against the
  track; the lift with `FLEX_PLAY_DB` at 0 on the old code (B2); SMEAR's wipe on a slot other than 0 (C1); a missing
  optional name (C2).
- **A simpler way?** For the lift: one gain at the save (B1) instead of a sentence in the manual. For C2: one lookup
  that fails.

**The users' reports, each with a cause** (QA's assessment of 2026-12-31: no new RIFT bug report; the bench not read):

| report | cause in the source | state |
|---|---|---|
| Q-R-50 no waveform after a take; Q-R-51 a take lost | fixed in 0.62-t19 (`e77e8b96`, `81023cf7`) | a tester's word awaited |
| "slight distortion on a sample" (the owner, 12-10) | **a candidate now**: a sliced slot in SAMP 44 to 86 played +4 dB into the filter and the drive (the auditor's F173, cured here). Not confirmed: his note names no slot | ask him which slot, and whether it was sliced |
| Q-R-43 FASCIA 2 feedback and trig-to-trig variation; Q-R-38 TUNE units | not in this diff | carried |
| Q-R-13 fades, Q-R-20 SILT | the guard thinning voices; SILT's cache lines | in work |
| the unit restarted by itself (12-21) | `restart-reason.md`: a pin, by reading; what moved it not known | **unexplained** |
| click when switching machines (other than STRATA / FIELD); JUNCTION hats and cymbals glitch; a sample after CLEAR + reload; +DRIVE previews loud; Q-R-10; Q-R-14 | none found in this diff | **unexplained**, carried |

QA's two notes of 2026-12-31 on 0.62-t20 (FELT added during the freeze; SPALL's saved sounds changed) are for the
build session's ledger, not this diff. This release adds two more things the owner asked for himself on 12-31 (the
lift, R.LEN's steps); `TAKEN` records both with his date, which is what the freeze asks.

## Optimizations

None made: no bench, so no cost or likeness could be measured. None proposed.

## For the build session

1. B1: choose and record; the resample line in `mainmark`; TRIM named in the manual if the lift stays as it is.
2. B2: the two sentences in the announcement and `FIRMWARE.md`; the unit test at SAMP 44.
3. C1: `smrnan` on a second track; slot 0 in the power-on count.
4. C2: the failing lookup and the skipped count.
5. C3: the announcement's line on MAX.
6. `machines.py`, at `FLEX_PLAY_DB`: "nothing is clipped into a take" is true of the first take only.
7. `emu_coupled_flex.py` 1g: the check's name still begins "v0.53" for behaviour that is 0.62-t22's.

## Not checked

- Anything run: no gate step, scene, unit test, emulator or cycle count. The room left in the DSP image.
- The generated objects against their generators (the gate's `code-fresh` and `rebuild` do that).
- `sampler/live.py` (untouched by the diff: whether the float model knows the lift was not looked at).
- `smear/program.py`'s limiter (C1's question); `memmap.json`'s new entries one by one.
- The ColdFire build of `rec.c`; the screen while [FUNC] + D turns.
- The bench: `feedback/LATEST.md`, the reports behind the ids, `RESUME.md`.
- JUNCTION beyond the model's HAT and CYMBAL: `program.py`, CYMBAL 2's own files, KICK, SNARE, CLAP and TOM past one hit each, the page, anything on the DSP or under the guard.
