# Review of v0.33

The frozen source `rc/v0.33` at `8c9a77f`, against the last released tag `v0.30` (`3e8ba58`): twenty commits.
The first eight (v0.31, v0.32 as frozen at `decd41a`) had `REVIEW-v0.32.md`; this pass read the twelve since:
v0.32's review fixes (`e57051e`, `5f54e26`, `c8b2e02`), the room pass (`3b449b8`, `41fd2a7`) and CHORUS
(type 28, `1ec87a7` and after). Reviewed 2026-11-29 by a fresh session, started with no message: `rc/v0.33` was
the newest `rc/*` with no review. (`rc/v0.31` has none of its own; it is inside `REVIEW-v0.32.md`.)

**How it was done.** This session had the stock OS 1.11, the Digitakt II 1.17, the Machinedrum and the
Monomachine images, so the Python side ran: the build (`dnfw mods apply`, preflight 21/21), CHORUS's and
CONTACT's unit tests (103 passed), and the DSL's run mode and `live.Voice` on the cases in `docs/qa/v0.33/`
(`chorus_cases.py`, `trig_restart.py`, `wid_mono.py`). It had **no SHARC emulator, no ColdFire emulator and no access to the bench
repository**: no gate step, no runner step, no cycle count, no screen, no feedback report. Each item says
*read*, *run* (the model) or *measured* (from the build). Nothing here is a gate result.

## 0. Fired a second time: the same commit

The task fired again at 02:11 UTC with the build session's line: v0.33, `rc/v0.33`, `8c9a77f4`, the last
released tag `v0.30`, `rc/v0.32` at `502205c` in its gate, v0.31 folded into v0.32. `rc/v0.33` has not moved
and is the commit this report is on, so there is no second pass (the charter: one pass a release). The line
agrees with what the first pass took as its base. One thing follows from it, *read*: of this report's
findings, these are also in the v0.32 file now in the gate, since they are not CHORUS's:

| finding | in `rc/v0.32` (`502205c`)? |
|---|---|
| B1, CONTACT's half: two slots of a CONTACT track both write a block on a new note (x 2 for 32 samples) | yes (CONTACT's OWN is v0.31's) |
| C1, first point: a never-stolen slot eased on every left-out block | yes, harmless there (CONTACT is a pass-through) |
| B4, C7, C8, C9 (the sampler's naming, the comments) | yes, and in every release since v0.46 or earlier |
| B1's chorus, B2, B3, C3, C5, TRIG ON | no: CHORUS is v0.33's |

None could harm a unit, so none is a reason to stop v0.32's gate; whether they wait for v0.33 is the build
session's.

## 1. Headline

Nothing found that could harm a unit or lose saved data. CHORUS's DSP code is its model and kittito's chorus
bit for bit in every case its tests run. What is weak is everything around the chorus that those cases never
leave one slot, one note and one power-on to see:

- **B1. A second note on a CHORUS track can run the chorus twice in one block.** With the old slot walked
  before the new one, the track's block peaks at 0.56 where one chorus gives 0.24, and the line is fed the
  same 32 samples twice. A click on a retrigger. CONTACT has the same double block.
- **B2. One NaN in the source and the track's chorus is silent until power-off, with no sign.** The line is
  cleared once a power-on; nothing ever clears it again. The gate's garbage case passes on exactly this state.
- **B3. The line keeps the last sound and plays it at the next note** whenever rendering has stopped in
  between: 33 ms at about half level on the default patch, 134 ms and louder than the source at FB 100.
- **C1. CHORUS is the first never-stolen machine with a real cost, on the easing v0.32's review left open
  (its C2).**
- Memory: the DSP upload has **1,191 bytes** left, the image **1,301**. The room pass's 3,844 bytes are spent.
- From Part 2 (the sampler's naming, read only): **B4. RENAME does not rename the sample on the +Drive**, and
  the renamed slot stops counting as that sample, so it can be loaded a second time.

## 2. Findings

**B1. Two slots of one track both render in the block of a new note.** *Run: `chorus_cases.py` case 1, the
DSL's run mode on two slots of track 6, in walk order; the stock allocator's choice of slot not seen.*
`src/dnfw/chorus/program.py`, `HG.voice`: a slot renders while `OWN[track]` is itself; a note sets
`OWN[track]` to the struck slot. The old slot learns it lost the track only when it next runs. If it is walked
before the new slot on the note's block, it renders (still the owner), then the new slot claims the track and
renders too: the track's one state and line advance 64 samples on 32 samples of source, and both slots'
buffers hold a block.

| the note's block and after | the track's peak | one chorus's | max difference |
|---|---|---|---|
| the old slot walked first: block +0 | **0.5644** | 0.2393 | 0.3272 |
| block +1 / +2 / +3 | 0.2424 / 0.1727 / 0.2388 | 0.2025 / 0.1723 / 0.2388 | 0.0400 / 0.0189 / 0.0003 |
| the new slot walked first (the control): every block | as one chorus | | 0.0000 |

A track on CHORUS or CONTACT starts at VOICES DYN (`pages.py:1307`: the one-voice mask is FASCIA, LIGATURE
and DIGIDRUM), so stock is free to give each note another slot. Whether it does on a retrigger, and how often
the new slot is the later one in the walk, needs the emulator. No test or runner case has a second slot on the
track: `test_chorus_program`'s docstring says "one voice a track" and no test in it has two.
Fix, two ways: (a) FX machines in the one-voice mask (one line; a retrigger then steals its own slot, if
stock's allocator does that, to be seen on the sweep); (b) a word in the track's room holding the block it
last rendered (the block count is already kept): a slot that finds this block's number there writes zeros.
(b) also gives B3 its test. CONTACT needs (b) or (a) as well: its double block is x 2 for 32 samples.

**B2. A NaN in the line never leaves.** *Run: case 2, `live.Voice`.* `chorus/program.py`, `track_init`: the
room is cleared when its first word is not `TRACK_MAGIC`, so once a power-on. The line's input is held to +-1
by MIN and MAX, which stops infinity but, as `dsl.py:190-197` now says of the core, not a NaN. One NaN sample
reaches the line, then the wet, then the feedback's low pass, whose state it never leaves:

| the source | later blocks with a non-finite sample, of 599 |
|---|---|
| clean (the control) | 0 |
| one +inf sample | 0 |
| **one NaN sample** | **580, the last at block +599** |

From then the walk's sanitizer zeroes the slot on every block: the track is silent, the page looks as before,
and changing the machine and back does not help (the room's magic stays). The commit's own words: "a NaN left
there would stay in the feedback". **How a NaN gets into a healthy source was not found** (the input is the
converter's; a track's block is after stock's chain); the grade is for what it costs when it does, and for the
gate step that would not see it: the runner's "garbage input" case (`sharc_waverider_m5.py`, `step_chorus`)
asks only that 8 blocks of junk leave nothing non-finite, which a dead chorus satisfies for ever. It has no
positive control, as v0.32's review said of CONTACT's.
Fix (about ten instructions a block; 1,191 bytes are left): at the top of `render`, a state word that is not
within +-1 (`lpL`: `NOT (ABS lp <= 1)` is true of a NaN) clears the room's first word, so `track_init` runs.
The case: the junk, then clean noise; the wet must be back within the fade (64 blocks); the control, today's
code, stays silent.

**B3. The line is the last note's.** *Run: case 3; when rendering stops was read, not seen.* The same single
`track_init`. When the track's voice stops rendering and later starts (the machine changed away and back, a
pattern or kit without CHORUS on that track and then one with it, the owning slot given to another track's
note), the taps read what the line held when it stopped:

| knobs | silence in: peak out (the source was 0.5) | above 1e-4 for |
|---|---|---|
| defaults (MIX 127, FB 0, DEL 64, DEP 64) | 0.2447 | 33 ms |
| FB 100 | 0.6949 | 134 ms |
| DEL 127, DEP 127 | 0.2090 | 87 ms |

Played straight on it is the chorus's proper tail. Played seconds or minutes later, on the attack of a new
note, it is a ghost of other material. The start-up fade does not cover it: its count is in the same room and
is past 128. Which of the three ways the unit takes most (above all: does a slot whose stock voice has ended
keep type 28 in the frame and keep rendering?) needs the emulator. If it does keep rendering, there is no
ghost there and the cost is the other finding: a CHORUS track costs its whole chorus on every block from its
first note on, heard or not (6,985 of the DSL's steps a block against 933 for a slot with no note, case 4).
Fix: B1's word (b). A render that finds the last rendered block is not the one before clears the line (or
`count`, which mutes the wet 43 ms: worse on a note's attack). The clear is 4,116 stores, see C1.

**C1. The guard around CHORUS.** *Read; steps run (case 4); no cycle count.*
- `fascia/program.py:3946`: CHORUS is guarded as CONTACT (`floor=G.IDLE_FLOOR`, no strikes, never stolen).
  `guard.py:625-627`: with no strikes kept the cost is eased on **every** left-out block, toward the floor.
  `REVIEW-v0.32.md` C2 said this "matters the day CONTACT's body costs something". That is this release, and
  the code is as it was. It is the v0.32 fault (`decd41a`: let in on a guess near nothing) for one slot.
- The floor is 12,000 cycles and assumed. CHORUS's cost on the unit's model is printed by the runner
  ("chorus cost") and held to nothing; no commit gives it. Its line, its state and its tables are all in DDR
  (the cost model's dearest memory): every sample reads six line words and writes one. **To measure: is a
  block under 12,000, and under `AUDIBLE_COST` (8,000), below which a left-out block shows no CPU mark?**
- The track's first block: 19,386 steps against 6,985 (the room's 4,116 words cleared in one loop), on a
  note's trigger block, once a track a power-on. More with B3's fix. In runs over several blocks it costs
  nothing to hear: the wet is muted for 64 blocks anyway.
- A CHORUS block left out is 0.67 ms of hard silence in a sustained sound, and the line then skips 32 samples
  of its source. For a voice that is a tick; for an effect on a pad it is the worst place for one. The
  stress case asks only "no more voices left out than without"; it does not ask whether CHORUS itself was.

**C2. Room.** *Measured, section 3.* 1,191 bytes of DSP upload, 1,301 of image. CONTACT's body does not fit.

**C3. What CHORUS's steps cannot fail on.** *Read.*
- Every runner case and every unit test is one slot, one track, one note stream, one power-on (B1, B2, B3).
- The runner's DEL is 6 in every exact case and 0..11 in "every knob moving"; long delays run only in the unit
  test's run mode. The same instructions, so low risk; DDR line reads at DEL 127 are never run on the SHARC.
- The ColdFire step is CONTACT's with the names changed: p-locks on GAIN and LEV only. SRC p-locked or under
  an LFO switches the source inside a sound with no fade: is SRC meant to be an LFO destination?
- `ch_skip_fade` pokes the count in all but one case, so the fade's end is checked once, at defaults.

**C4. Two FX tracks as each other's source** (v0.32's B1, second part) is still open and now has CHORUS's
FB in the loop. The line is held to +-1; the dry path is not. *Not run.* A CHORUS or CONTACT track whose SRC
is another FX track could read x 0 as its own does, until someone wants chains.

**C5. Work never read.** *Read.* `mfx2/chorus.py`, `prepare`: WID's smoothing, floor and both 13-term series
(sin and cos) run twice a block; in mono (`chans == 1`) `sample` returns before A or B is read. Skipping
them when `chans == 1` changes no output word. *Run (`wid_mono.py`, section 5):* 102 instructions a block.

**C6. The record.** `docs/qa/TAKEN-v0.30.md` and `TAKEN-v0.32.md` are not in the tree, so this pass could
not tell declined from forgotten. *Read:* v0.32's B1 to B4 are in (`e57051e`: the sanitizer to
`max(FASCIA_TYPES)`, the mark's trigger bit, VOICES back to DYN, strikes cleared by a run block); C2 stands
(C1 above); C1 (no case reaches a steal), C4, C5 and the trigger kept for the next block were not looked for.

Read and found sound, no finding: the room pass's registers (SILT's copy loops on I1, kittito's I3 moved to
I4; CHORUS's own loops post-modify I1 and I4 only); the DDR map (`dsp.py:265-268`: sixteen rooms of 0x4400
end under `SILT_DELAY_DDR`, asserted; OWN words apart from CONTACT's); the tap's reach (DEL 127 and DEP 127
read at most about 2,150 words back in a ring of 4,096, computed); the source at x 0 not read (`c8b2e02`,
`08fb378`: right, and the model changed with it); `rec.c:1197-1211` (VOICES back to DYN only from the 1 we
set); `fmt.c`'s shared `gain_text`; the sweep's change (no reset between picks, a player's 3 kept); the
gate's diff (CHORUS's unit test, runner step and ColdFire step added; `5f54e26` narrows flexcore's Monomachine
checks to when one is offered, as v0.32's C4 described; nothing else loosened); commits all signed De-Pattern;
no owner's name in the tree.

## 3. Time and memory

No cycle count (no SHARC emulator). *Measured* by building this tree on the stock image:

| | v0.32 review (`decd41a`) | v0.33 (`8c9a77f`) |
|---|---|---|
| 2 MiB image, bytes to spare | 3,220 | **1,301** (2,095,851) |
| DSP upload, bytes to spare (of 1,048,575) | 1,967 | **1,191** (1,047,384 unpacked) |
| our DSP code as assembled | 190,274 | 190,264 (fascia 144,908: -32; smp 24,232: +22) |
| the ColdFire's C chunk | 211,964 | 215,772 (+3,808: CHORUS's page, formatters, logo) |

- The room pass gave 3,844 bytes; CHORUS's code, v0.32's fixes and 768 bytes of DDR tables took them and 776
  more. **The next DSP feature needs another room pass first**, and the image is the second limit now.
- This tree's file: sha256 12c0879c28f69f729162eda1e87957084f09073e32ae3c502f5ff9833e8b694b, preflight 21/21,
  not gated. If the build session's differs, one of the two trees is not `8c9a77f`.

## 4. What nobody asked

**The subsystem: the sampler's pages, lists and naming**, next in turn after the guard (the bench could not
be read, so it was not chosen by the feedback reports). **Only its naming was read** (second commit of this
pass): `rec.c:1240-1480` (the stock NAME screen, our fallback, folders, RENAME), `lib.c:575-905` (folders,
rename, the recording's store), `link.c:1836-1880` and `:2247-2300` (a slot's names, a slot matched to its
library sample), `:2520-2605` (a recording into +DRIVE > RECORDED). About 600 of the sampler's 16,000 lines.
**`smp_page.c` (the pages and lists, 3,675 lines) was not read: the next review finishes this subsystem**
before FLEX and the recorder. Nothing was played: no emulator. Three findings, all *read*:

**B4. RENAME renames the project's slot and not the sample on the +Drive, and the slot then no longer counts
as that sample.** `rec.c:2537-2540` (the browser's RENAME) ends in `link.c:1859` `smp_name_set`: the slot's
short and long names change. The library entry keeps its name: `lib.c:861` `smp_lib_rename` has no caller
anywhere in the tree. `link.c:2255` `smp_lib_slot_of` matches a library sample to a slot by identity **and**
by both names (`:2276-2295`), so after a rename the +DRIVE browser shows that sample as not loaded, previews
it from the +Drive, and LOAD TO PROJECT loads it a second time into another slot. Stock's own (the Digitakt's
rename) renames the file. Two ways: call `smp_lib_rename` for the slot's library sample when it has one (the
identity word says which), or match by the identity alone once it is set (v0.39's reason for the identity was
names that are equal, not names that differ). To be confirmed on the emulator before either.

**C7. CREATE FOLDER fails with no sign.** `rec.c:1436-1440`: `smp_lib_folder_make_in`'s result is not read.
It is -1 when the 128 folders are used, the +Drive refused the write or the library is not formatted
(`lib.c:818-826`, `:600`); the screen goes back to the browser exactly as on success. `smp_lib_folder_room` lets
the browser ask about the depth limit before offering it (whether it does: `smp_page.c`, not read); the other
cases have nothing.
A name that exists already returns the old folder, also silently (harmless).

**C8. A recording that did not reach the +Drive says SAVED.** `smp_page.c:3404-3405`: the label is
"+DRV FULL" only for `smp_rs_last == 2`; 3 (no library, a refused read or write: `link.c:2562`, `:2586`,
`:2600`) reads "SAVED n" as a stored one does. True of the pool, not of the +Drive, and the player cannot
tell which. The store runs later than the label is first drawn, so the label can also show the take before's
result until `rs_poll` gets there (*read, not run*).

**C9. Testers' names and words in the public tree.** `CLAUDE.md` keeps Discord names and messages in the
bench. Comments in the source still carry a person's name or handle with a quoted report, among them
`csrc/sampler/link.c:2285`, `scripts/emu_coupled_rstrt.py:1`, `src/dnfw/glass/program.py:39` and
`src/dnfw/perc/guard.py:56` (not repeated here). `REVIEW-v0.32.md` listed three; they came over from the DN2
mk2 line and a pass over the whole tree, with the bench's list of names beside it, has not been done.
(kittito's credit is his own and with his permission: not this.)

The charter's questions, for the naming read and for the diff:

*Naming: does stock have it, is ours weaker?* Since v0.54 the stock NAME screen is used, built by hand from
five stock addresses (`rec.c:1240-1248`), with our own screen as the fallback when it does not open
(`sn_open` returns 0: `sn_state` still set, or the main view's top is not our screen). So there are two
naming screens, and which one a player gets is decided silently. How often the fallback is taken is not
counted anywhere; the gate reads `sn_opens`, not the misses. If it is never taken, ours can go (room in the
image: 1,301 bytes left); if it is, that is a finding. A count beside `sn_opens` would say.

*Does stock already have this, and is ours weaker?* Stock has a CHORUS: the master send effect, stereo, free
of any track or voice. Ours is mono, takes a track and a voice, and needs a note. It is there for the
Monomachine's sound, and the manual says how to use it; the announcement should say why one would pick it
over the send. And stock's allocator already does "one voice a track" (VOICES 1); ours is a second mechanism
(OWN) that does it one block late (B1).

*Measured or assumed?* The floor 12,000 for CHORUS: assumed, CONTACT's. The start-up fade, 128 Monomachine
blocks: the Monomachine's, for a line of garbage, kept though our line is cleared first; it costs the first
43 ms of wet after power-on and covers nothing later (B3). The room's 0x4400 bytes a track: computed, exact.

*The first five minutes.* Pick Chorus: silence. SRC starts at IN, so with nothing in the inputs a held note
is silence too; the first sound needs SRC on a track and a note on the CHORUS track. MIX starts at 127 (wet
only), right for a parallel track. TRIG starts ON: every note restarts the sweep (c = x1 = -1, s = 0), a jump
in the delay under a sound that is already playing. On the Monomachine the note and the sound were one; here
the note is only a gate. *Run (`trig_restart.py`, a steady 220 Hz sine at 0.5, a second note):* the largest
step between two samples is 0.0066 in the steady sound and **0.0480 at the note with TRIG ON (7.3 x; 12.5 x at
DEP 127)**, against 0.0046 with TRIG OFF. A tick on every note. **For the owner's ear: is TRIG ON the right
start value on an FX track?** The same run shows the start-up fade is a mute, not a fade: where it ends the
wet arrives in one sample, a step of 0.165 (once a track a power-on, 43 ms into its first note). Page 2 is two
controls and six "--".

*What can never be seen.* B2 (dead until power-off), B3, a CHORUS block left out below the mark's cost (C1),
C7, C8, and which naming screen opened.

*Never tested because its author wrote the test.* C3; B1's second slot above all.

*A simpler way?* B1 (a): FX machines at VOICES 1 through stock's allocator. C5.

*The users' reports.* `feedback/LATEST.md` could not be read (no access to the bench from this session), so
**"each with a cause" is again not met.** The open ones from `REVIEW-v0.32.md`'s table stand as written
there; CONTOUR's FDBK is still unexplained by any figure.

## 5. Optimizations

**Done: none as a commit** (the SHARC code is generated and this session could not assemble or run it).
Proposed, none changes a sound:

1. C5: WID's block out of the mono chorus: `docs/qa/v0.33/wid_mono.patch` (`mfx2/chorus.py`, `prepare`).
   *Run:* the chorus's two blocks go from 4,581.9 to 4,479.9 instructions a 32-sample block (102, 2.2 % of
   them; the DSL's count, not the unit's cycles); 200 blocks of `live.Voice` with every knob moving give the
   same sha256 before and after (c9e242c3...); `test_chorus_program` passes with it, kittito's stereo hashes
   included. It changes his file for the mono path only. The cost on `rcost` and the regenerated `fascia.asm`
   are the build session's.
2. `track_init`'s clear in runs (C1), with B3's clear.
3. Standing from earlier reviews: the trigger kept for the next block (v0.32); SMEAR's fades kept until they
   run (v0.30); the reverb's line addresses (v0.28).

## 6. For the build session

- `chorus/program.py` `HG.voice` / `render`: a last-rendered-block word in the track's room, or FX machines in
  `ONE_VOICE_TYPES` (B1); CONTACT the same. A unit test and a runner case with two slots on one track, the old
  one first in the walk; its control is today's code.
- `chorus/program.py` `render`: the room cleared again when its state is not finite (B2). `step_chorus`'s
  garbage case: clean input after the junk, and the wet must come back.
- The line cleared when rendering resumes after a gap (B3).
- `fascia/program.py:3946` and `guard.py:625`: CHORUS's and CONTACT's easing bounded; CHORUS's cost on
  `rcost` written down and held under its floor in `step_chorus` (C1).
- `mfx2/chorus.py` `prepare`: nothing for WID when `chans == 1` (C5).
- The announcement: SRC starts at IN; a note is needed; stock's send chorus is still there.
- `docs/qa/TAKEN-v0.30.md`, `TAKEN-v0.32.md` (C6).
- `link.c:1859` / `lib.c:861`: RENAME and the library's copy (B4), on the emulator first.
- `rec.c:1440`: CREATE FOLDER's result shown (C7). `smp_page.c:3405`: a third text for `smp_rs_last == 3` (C8).
- A count of the NAME screen's fallbacks beside `sn_opens`.
- Names and quoted reports out of the source's comments (C9).
- CHORUS's TRIG start value, once the owner has heard it.

## 7. Not checked

- **The bench's feedback reports**: the repository could not be added or cloned from this session.
- **Most of Part 2's subsystem**: `smp_page.c` (the sampler's pages and lists) was not read; the naming was
  read, not played.
- Anything that needs the SHARC or ColdFire emulator: every gate and runner step, CHORUS's cycles, which slot
  stock gives a retrigger, whether a finished voice's slot keeps rendering, the screens (both pages, the logo,
  GAIN's text), the LFO list.
- The room pass's bit-exactness (LIGATURE's coefficients as one routine, SILT's copy loops): the runner's to
  say; read only for its registers.
- The manual and quick guide's text beyond CHORUS's section; `gen_logos.py`; the site.
- How it sounds. TRIG ON's restart, B1's click and B3's ghost are for the owner's ear on the unit.
