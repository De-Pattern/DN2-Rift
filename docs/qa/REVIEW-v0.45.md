# Review of v0.45 (FILTERS: ANALOG 2's five filters as filter types 6..10; on v0.44's reviewed tree)

`rc/v0.45` at `cb82a2af`, against the last released tag `v0.43`. v0.44 (routing, HAT METAL, the tables over
the link) has no tag and was reviewed twice on `qa/v0.44`; its items are in `docs/qa/TAKEN-v0.44.md`. So this
pass read what those did not: `rc/v0.44..rc/v0.45` (38 files; the filters, the v0.44 review's second pass as
taken, the runner's READY case). No message came with the firing; `rc/v0.45` is the newest `rc/*` with no
review.

**Fired again (2026-12-03, after the second commit)** with the build session's line: v0.45 FILTERS, `rc/v0.45`,
`cb82a2af`, last released tag `v0.43`, v0.44 in its laptop gate at `41d27fc6`. The same commit and the same
range as this report read (`rc/v0.45` has not moved): no second pass, nothing new. The report stands as it is
at `54fbc116`.

**How it was done.** By reading, plus the filter pass's run-mode model (`dnfw.a2filters.live`, the contract
`a2f.asm` is held to) run here on cases of my own, and `test_a2f_program`, `test_a2f_slots`,
`test_glass_coldfire` (13 pass; `test_rift_places_it_in_l1...` stops on the Machinedrum file, which this
session does not have). **No emulator, no SHARC runner, no stock firmware, no bench repository**: this
scheduled run was given `DN2-Rift` only, so `DN2-Rift-bench` (the users' reports, the pinned emulators) could
not be read. Every number below says how it was got. Cycles on the unit's cost model were not measured here:
where a cycle count appears it is the build session's `rcost` from its own commit (`9ae5219b`), named as such.

## 1. Headline

Nothing found that could lose data or harm a unit's hardware. The filters' DSP pass is bit-exact to its model
and kept apart from the stock filters with a control; the ColdFire's edits are the proven GLASS ones, widened.

Three things a player will meet, most important first:

- **The pass's own deadline protects nothing (F-B1).** It lets a slot's filter start as long as it would end
  by 7/8 of the frame, but stock's tail (about 0.29 of a frame, `docs/sharc-load.md`) still has to run after
  it. The frame is held only by the guard learning the pass's time through TAIL, one frame late. This is the
  place RUBBER sat when it was pulled in v0.28 for dropouts, with a pass that now costs about twice as much a
  slot. By arithmetic on the build session's numbers, not run.
- **A refused slot is not silent, it is unfiltered (F-B2)**: the raw machine for one block (in the model: a
  sample step 60 to 85 times the note's own, +8 dB on a low-passed note), no CPU mark, and a trig that lands on
  a refused block never starts the filter's envelope.
- **Choosing an A2 filter on an init sound may give near silence (F-B3)**: FRQ2 is the knob that was SUS, and
  at SUS's value 0 filter 2 is a low-pass at 30 Hz (measured in the model: -36 dB). Whether stock's init sound
  has SUS at 0 could not be checked here (no stock file); it is one read in the emulator.

## 2. Findings

### F-B1 (B; read, arithmetic on the commit's rcost numbers; not run). The admission test's deadline is the fork's 7/8, not what is left after stock's tail

`a2filters/program.py:_admit`: a slot runs if `(EMUCLK - MARK0) + COST_BY_MODEL <= P - P/8`. The pass is CALLed
after `G.end_mark` (`fascia/program.py:4218`), so stock's tail (the voice chain, FX, mix) runs **after** it.
At the nominal frame (P = 666,667 cycles):

| | cycles | of a frame |
|---|---|---|
| our voices may end as late as (LIMIT, with stock's tail at 0.29 P) | about 390,000 | 0.585 |
| the pass may run until | 583,333 | 0.875 |
| stock's tail after it (`docs/sharc-load.md`: 0.29 P "on the instrument", more with sixteen voices) | 193,000 or more | 0.29 |
| so a frame the test admits to its bound ends at | 776,000 or more | 1.16 |

For the frame to hold, the pass must end by P - tail, about 473,000: the test is about 110,000 cycles (eleven
DIOD slots at the commit's 9,697) too generous, and it can only refuse once the frame is already lost.

What holds the frame today is not this test but `guard.tail_limit`: the pass's time is inside TAIL (held at
its peak, eased by 1/4096 a frame), so from the **next** frame LIMIT comes down and the voices make room.
That leaves two things, one each way:

1. **The first frame.** TAIL eases back toward stock's own in a few seconds of the filter tracks resting (and
   v0.45's `_quiet` makes a resting slot cheap: 1,130 run-mode steps against 5,600 to 6,500 sounding, section
   3). Then a chord on many A2 tracks beside voices already at LIMIT adds the whole pass in one frame. LIMIT's
   P/8 (83,333) covers eight DIOD slots at the commit's cost; the ninth to the sixteenth (up to 155,000 in
   all) run past the frame's end with the test still saying yes. Past the frame is the failure the guard
   exists for (`guard.py:1`: "the audio stops").
2. **Afterwards.** One such frame and TAIL holds its peak: LIMIT falls from about 390,000 to about 235,000
   (sixteen DIOD slots), and comes back with a time constant of 2.7 s after the filters rest. A FASCIA strike
   is expected at 96,000 to 113,000: three fit, then two. Voices left out with time free is the charter's
   named defect; it is by design since v0.22 (GLASS, 5,000 a slot), and it now weighs twice as much.

History that bears on it: RUBBER sat exactly here (after the end mark, in the tail's time) when testers
reported voices going quiet, crackle and dropouts and it was pulled (v0.28, `glass/coldfire.py:48`). No root
cause is written in the tree. The same place now carries a pass of 7,425 to 9,697 a slot (commit `9ae5219b`).
**Question nobody asked: was RUBBER's failure this transient, and what in v0.45 says it will not come back at
twice the cost?**

Proposed (about 2 to 3 hours with its runner cases; not started): the pass marks its own entry and exit
(EMUCLK) into a word; `tail_limit` takes that time out of TAIL as it takes "our own time" out; the guard
takes this frame's expected pass (the count of sounding A2 slots x their bound, known before the voices run)
off LIMIT directly; and `_admit` tests against `P - TAIL - P/16` (stock's tail alone). Then the deadline is
measured, the first frame is covered, and LIMIT gives the time back the block the filters rest.

**Withdrawn in the second commit:** the first push offered `LIMIT + P/8` as a cheap deadline for this
release. It is wrong: TAIL holds the pass's own peak, so `LIMIT + P/8` is P less stock's tail **less the pass
itself**, and after one full frame the pass would refuse its own ninth slot onward for seconds (F-B2's raw
blocks, made routine). There is no one-line fix: the pass's time has to come out of TAIL first. Until then
the 7/8 is better left as it is, and F-B1 stands as a known exposure to say to the owner and the testers
(many A2 tracks struck together after a rest, beside heavy voices).

### F-B2 (B; read, and run in the model). A refused slot plays the raw machine for a block, with no sign, and loses its trig

When `_admit` refuses, the slot's buffer is left as the machine rendered it. Stock's own filter is off for
types above 5, so the block goes out unfiltered. In the model, one block left out of a held note (a 220 Hz
saw at 0.4 peak, FREQ 0.35, low-pass; `AL.run` not called for block 100):

| model | the block's peak, filtered | left dry | largest step between two samples, before -> with the dry block |
|---|---|---|---|
| SVF | 0.106 | 0.251 (+7.5 dB) | 0.0042 -> 0.356 |
| LADR | 0.100 | 0.251 (+8.0 dB) | 0.0038 -> 0.239 |
| OTA | 0.230 | 0.251 (+0.8 dB) | 0.0092 -> 0.243 |
| DIOD | 0.293 | 0.251 (-1.3 dB) | 0.0142 -> 0.293 |
| MS20 | 0.107 | 0.251 (+7.4 dB) | 0.0046 -> 0.357 |

A click of the oscillator's full
edge in a note that had none. Three parts:

- **The trig is lost** (read): `_envelope` reads the slot's trig bit inside `work()`, which a refusal skips;
  the bit lasts one frame. A note whose first block is refused keeps the envelope where it was (decayed): the
  note plays with the filter shut or wherever the last note left it, until the next trig. Trigger blocks are
  the heaviest blocks, so this is the likeliest block to be refused. Fix: test the trig and set `STG` before
  `_admit` (six instructions moved). Run in the model (second commit; a second note's trig on a refused
  block, ENV full up, DEC 0.5): the envelope does not restart; over the next 20 blocks the level differs by
  -0.6 dB (SVF) and +2.8 dB (DIOD). A poor case for size (the first note's envelope had hardly fallen after
  27 ms); with a short DEC and a longer gap the second note would play with the filter shut.
- **No sign** (read): `ndry` and `nfil` are counted and read by nothing in RIFT (`grep`: no reader outside
  `a2filters/program.py`; the fork had a diagnostic page). The guard's voices set SKIPMASK and the CPU mark;
  a refused filter sets nothing. The manual says the filter "is skipped for that block rather than the DSP
  running late", which a player will read as quieter, not as brighter and louder.
- **What to play instead** is the build session's call: the last block's coefficients held with no control
  update is not available cheaply; zeroing the block (as the guard does for a voice) clicks less on a
  low-passed note and more on an open one. At the least, set the slot's SKIPMASK bit so the CPU mark shows.

### F-B3 (B; run in the model; the default confirmed from the tree's own notes). The init sound under the renamed knobs

FRQ2, RES2 and MOD2 are Multi-Mode's SUS, REL and Env. Delay, at whatever values the sound holds. With the
rest as an init Multi-Mode would be (FREQ 127, RES 0, TYPE 0, ENV none, DLY 0, REL 64 taken as RES2), a
220 Hz saw, output against input, by FRQ2:

| model | FRQ2 0 | 32 | 64 | 127 |
|---|---|---|---|---|
| SVF | -36.6 dB | -8.5 | -0.3 | 0.0 |
| LADR | -36.2 dB | -11.6 | -5.8 | -10.6 |
| OTA | -29.8 dB | -5.1 | +1.0 | -3.4 |

(DIOD and MS20 had not finished when the pass ended: the model runs them at about 0.3 s a block here.)
**Second commit: the default is 0.** `docs/gran.md:33`, of the same knob under GRAN: "MIX starts at the
sustain's value, which for Multi-Mode's default is 0". So **the first thing a player hears on choosing any A2
filter on a new sound is the track going almost silent** (-30 to -37 dB), and nothing on the page says FRQ2
is why. The same for most existing sounds (SUS is rarely high on a plucked patch). GRAN and SHFT met the same
default with a MIX that started dry, which is harmless; a cutoff that starts shut is not. `emu_flexcore`
could assert what a new A2 track holds. To put it right: on the type's change to 6..10 in the FLTR list the ColdFire could
set SUS to 127 and REL to 0 (and put them back on leaving), or the DSP could read FRQ2 as open at 0. The
LADR row also shows RES2 64 (REL's usual value) costing the ladder 6 to 11 dB of passband: the level drops
when the type is chosen even with FRQ2 open.

### F-B4 (B for the ear; run in the model). Both resonances at 127

SVF, RES and RES2 at 127, both filters the same mode, the cutoffs swept by ENV, 220 Hz saw:

| input peak | LP12 | LP24 | BP | HP | NTCH |
|---|---|---|---|---|---|
| 0.4 | 3.00 | 1.72 | 3.02 | 3.37 | 0.47 |
| 1.6 | 3.81 | 2.04 | 3.05 | 5.94 | 1.70 |

Finite everywhere (the states' guard and the models' clips hold), but a 0.4 saw leaves at 3.0 to 3.4, **+17.5
to +18.5 dB**, before the amp. That may be the models' character and wanted; it is also the knob position a
player tries in the first minute. For the owner's ear on the unit at low volume. LADR at a 0.4 input, the same order:
0.63, 0.31, 1.26, 1.12, 0.62 (at most +10 dB, in BP). OTA, DIOD and MS20 had not finished when the pass
ended. The long test (`test_a2f_long`) holds RES at 0.5 and 0.3 only; no test has either resonance
at its top.

### F-B5 (B; read). Saved filter types 7 to 10 change meaning, and the manual names only RUBBER

LOAD now keeps -1..10 (`test_glass_coldfire`: `143c000c`). A sound whose filter byte is 7 or 8 was SHFT or
GRAN (the test's own comment: removed in v0.27/v0.28) and has loaded as Multi-Mode since; from v0.45 it opens
as A2 Ladder or A2 OTA, with SUS, REL, DLY and TYPE read as FRQ2, RES2, MOD2 and MODE (F-B3's silence if SUS
is low). The manual's note covers 6 (RUBBER -> A2 SVF) and not 7 and 8. The fork kept its filters at 7..11;
RIFT moved them down onto 6. Whoever has such sounds (DN2 mk2 projects brought over, RIFT before v0.28) gets
changed sounds with no word. Either the manual and the announcement say it for 7 and 8 too, or SVF2 takes a
number never saved before and 6..8 stay Multi-Mode (the list and name rows are already tables).

### F-B6 (B, small; read). The FLTR page's picture is Multi-Mode's

`glass_graph` draws Multi-Mode's response curve for 6..10. Multi-Mode's TYPE is a morph (LP at 0, BP at 64,
HP at 127); MODE is five bands. So the curve shows a high-pass at MODE 102..127 where the filter is a notch,
a low-pass sliding to band-pass at 26..50 where it is LP24, and nothing of filter 2 at all (which at FRQ2 0
is what the player hears). And, as far as the diff shows, MODE and MOD2 show 0..127, not the band's name:
the player counts fifths of a turn. `emu_flexcore` checks the four names on each type and that the rows are
stock's; nothing looks at the curve or the values. Not run here (no emulator).

### F-C1 (C; run-mode steps counted here, not cycles). Every unit pays for the pass every block

Steps of the pass in run mode, a block (`Prog.steps`; section 3 has the table): **956 with no track on an A2
filter** (sixteen slots' map and type read, sixteen tags cleared), and 18,171 to 20,507 with sixteen slots on
one and all silent (each slot's controls, two `exp2`, six `g_of`, worked out before `_quiet` finds nothing to
filter). With v0.44's `wr_rz` (545 steps, R-C2, deferred to v0.46) that is about 1,500 steps a block in the
tail on a unit that uses neither. See O1 and O2.

### F-C2 (C; read). The refusal is run by nothing

The model always admits (`_admit`: `if p.run: run()`), and the runner's clock does not move, so `a2done`'s
branch, `ndry` and a refused slot's untouched state are executed by no test and no gate step: the shape of
v0.44's T-C1, which this release closed for the sample voices. Proposed runner case, in `a2f`: the guard
step's clock feed so that `EMUCLK - MARK0` is past 7/8 P at the pass's entry; the slots' buffers and state
are their inputs and `ndry` moved by the slots on a filter; the control: the same frames without the feed
(filtered, `nfil` moved). It would also have shown F-B2's lost trig.

### F-C3 (C; read). The fork's words left in place

- `a2filters/program.py`'s header still describes the fork: types 7..11, "after the inserts' pass
  (inserts.asm JUMPs here instead of to PING)", "ends with a JUMP to NEXT_SW". RIFT: 6..10, CALLed from
  FASCIA's tail, RTS. `live.py` and the header name `dnfw.engines.analog2.filters.*`, which is not in RIFT.
  (v0.44's R-B1 was the same: the next reader will believe it.)
- `LOAD = 0x200B2400` and `sw()` (L2) are unused in RIFT; `state_bytes` says "the L2 state" (it is L1).
- `ONE_VOICE = False` keeps `_pick` (about 60 lines) and the `pick`, `first`, `ps`, `ptr`, `pcnt` words dead.
- `COST_BY_MODEL`'s first comment gives the fork's 2026-11-10 costs (72.6k and up) above RIFT's; one of them
  should go.
- `ADMIT`'s comment "(the voices may already fill the frame to 0.8)": LIMIT is at most 0.6 P. If 0.8 was
  the number the 7/8 was judged against, F-B1 starts there.

### F-C4 (C; read). What the runner's `a2f` part and the tests do not reach

Not in any step: sixteen slots on a filter in the bit-exact part (four are; `rcost` has fifteen, for cost
only); either resonance at 127 (the runner's highest pair is RES 127 with RES2 110 on MS20: close; the model
tests stop at 0.5); KEY.T at its top with a high note (the cutoff's clamp); a slot whose track changes while
it sounds (`_fresh`: read and found right); a p-lock moving MODE across a band in one block; FREQ or FRQ2 at
0 and 127 as cases of their own. The model's unit test has several; the DSP itself has the 24-block run.

### Read and found sound

- **`a2f.asm` as generated** (1,563 lines, 5,994 bytes): no LCNTR, DO, CALL, MODE1, PEYEN or USTAT; one RTS;
  only I0..I4 and I12 written; no M or L register written; R0..R15 only. FASCIA's tail reloads what its
  sanitizer needs. `test_fascia_program` and `test_waverider_dsp` allow exactly the one CALL.
- **Placement**: code at 0x2e1000 with 0x3000 of room, state at 0x2e4000..0x2e4800, under the Monomachine's
  render scratch and METAL's words past it (asserted: `test_a2f_program:61`, `test_junction_program:111`).
- **State that does not start clean**: a slot's tag is cleared whenever its type is not 6..10, on a model or
  track change (`_fresh`), and by FASCIA's sanitizer when it zeroes the slot (`_sanitize_slot`); the sanitizer
  now looks at every slot on 6..10. `nfil`, `ndry` and the tables come from `state_bytes`' zeros.
- **Per slot, not per track** (the fork's 2026-11-12 fixes, kept with their tests): the trig bit, the type,
  the record and the note are the slot's.
- **The ColdFire**: the list's storage and capacity 0x2c for eleven, the name bound 10, LOAD's bound 12,
  `_is_new` over 6..10 at the slot, descriptor and curve sites; RUBBER's cell moves and knob behind
  `RUBBER_ON`, off; the gate's SAVE/LOAD round trip over 6..11 with 11 loading as Multi-Mode.
- **The gate**: the `a2f` group and its `rcost` bound came in the release's own commits; the bit-exact part
  has a control that fails (FREQ a step off) and a stock-filter part (buffers untouched). Nothing widened.
- **The v0.44 review's second pass as taken** (`2bcb58fb`) and the READY case (`f2b4dfcc`, `cb82a2af`): read;
  the case clears READY at PERC's entry for eight blocks and has its control; its threshold was moved from
  the kick's raw level to the track's buffer after its amp, with the reason in the commit. Sound.

## 3. Time and memory

Not measured on the unit's cost model here. The build session's `rcost` (commit `9ae5219b`), a slot a block:
SVF 9,041, LADR 7,425, OTA 7,638, DIOD 9,697, MS20 9,062, against bounds of 9,500 to 12,000 (GLASS's was
5,000). Sixteen slots: 119,000 to 155,000 cycles, 0.18 to 0.23 of a frame, all of it in the tail's time
(F-B1).

Run-mode steps of the pass a block, counted here (`Prog.steps`; steps are not cycles):

| model | no slot on it | 16 on it, silent | 1 sounding | 16 sounding |
|---|---|---|---|---|
| SVF | 956 | 20,507 | 4,581 | 58,971 |
| LADR | 956 | 18,171 | 6,543 | 90,363 |
| OTA | 956 | 18,171 | 6,747 | 93,627 |
| DIOD | 956 | 18,171 | 7,383 | 103,803 |
| MS20 | 956 | 18,171 | 6,127 | 83,707 |

`a2f.asm` is 5,994 bytes of L1 in 0x3000 of room. The image's and the upload's bytes to spare: not measured.

## 4. What nobody asked

**The subsystem: ANALOG 2's filters, whole, from the player's seat** (new, and no review has read it, as
routing, JUNCTION and VESSEL were). **LIGATURE stays next in turn**, with SILT's unread remainder and "saved
data and project changes" after it, as v0.44's review left them.

**The questions.**

- *Does stock already have this, and is ours weaker?* Stock has the FLTR page's curve and, for a choice, a
  named value. Ours shows Multi-Mode's curve for a filter that is not Multi-Mode and a number for a
  five-way choice (F-B6). Stock's filter envelope has its own page of six; ours takes ATK and DEC and turns
  the other knobs into filter 2: a player who knows the stock page will reach for SUS and move a cutoff.
- *Is every limit measured or assumed?* COST_BY_MODEL: measured (`rcost`), a fifth over, checked in the gate.
  **The 7/8 deadline: assumed** (the fork's, from before its tail was known: "the unit's tail is unknown",
  `program.py:55`), and wrong in the unsafe direction (F-B1). The states' guard at 1e4: assumed, harmless.
  `_quiet`'s rule (all 36 words +0.0): exact, not a threshold; a machine that rests at a denormal or -0.0
  keeps the slot at full cost for ever (not checked which machines do).
- *How often does a protection trigger needlessly?* `_admit` itself: almost never, and too late when it does.
  The guard through TAIL: every time many A2 tracks sound together, for seconds after (F-B1, 2): not counted
  here; the unit's GUARD page (WORST, the skip marks) with eight A2 tracks and FASCIA would count it.
- *The first five minutes*: the init sound (F-B3); the first chord with RES up (F-B4); a pattern change onto
  A2 tracks after a rest (F-B1, 1); a project from an older version (F-B5).
- *What can never be seen*: a refused filter (F-B2); a slot kept at full cost by a not-quite-silent machine.
- *What was never tested because the same session wrote its test*: the refusal (F-C2); the init values
  (F-B3: every test and runner case sets all ten records itself); resonance at the top (F-B4).
- *A simpler way*: one early look at the eight type words would let a unit with no A2 filter pay about 100
  steps instead of 956 (O1); the controls after `_quiet` (O2).

**The users' reports.** Not read: the bench was not given to this run. No recurring complaint can be named
with a cause or as unexplained from here, and none is claimed. From the tree alone, one complaint recurs in
the comments and has no written cause: **RUBBER's dropouts and crackle (v0.28)**. By the charter that is a
grade B by itself, and it sits on v0.45's path (F-B1).

## 5. Optimizations

None done: both below change `a2f.asm`, which this session cannot assemble or hold to the runner, so no
saving could be measured as the charter requires.

- **O1 (proposed, about 1 hour).** At `wr_a2f.`'s top: OR the eight type words' "is 6..10" and a word "some
  tag is set"; if neither, RTS. Expected: 956 -> about 100 run-mode steps a block on every unit not using
  the filters. Bit-exact (the model takes the same early out).
- **O2 (proposed, about 1 to 2 hours).** In `_slot`: `_quiet` before `_controls`; a quiet slot with zero
  states steps only its envelope (it must still move: the trig and the decay). Expected: a silent slot from
  about 1,130 steps to about 250; sixteen resting A2 tracks from 18,171 to about 4,000. Bit-exact to a model
  changed the same way; the buffers' words do not change at all.
- **F-B1's proposal** gives voices back rather than cycles.

## 6. For the build session

1. F-B1: no safe one-line change (see its withdrawn step); the pass's time out of TAIL, to a named release;
   meanwhile a line for the testers.
2. F-B2: the trig before `_admit`; the SKIPMASK bit on a refusal; the manual's sentence.
3. F-B3: SUS's default is 0 (`docs/gran.md:33`): decide what FRQ2 starts at before this ships; assert it in
   `emu_flexcore` (parameters 47, 48, 44 on a track switched to each of 6..10).
4. F-B4: renders of each model at RES and RES2 127 for the owner, with the level.
5. F-B5: the manual and the announcement for saved types 7 and 8, or move the filters off saved numbers.
6. F-B6: the curve for 6..10 (none is more honest than Multi-Mode's), MODE's and MOD2's value as a name.
7. F-C2: the runner's refusal case with its control. F-C4: both resonances at 127 in `test_a2f_long`.
8. F-C3: the header, `LOAD` and `sw()`, `_pick`, the two cost comments, "0.8".
9. `test_a2f_program::test_rift_places_it...` fails with FileNotFoundError without the Machinedrum file,
   where its neighbours skip.

## 7. Not checked

- Anything on the emulator or the SHARC runner: the screens, the names, the curve, the LOAD bound, the
  bit-exact step, `rcost`. Read only.
- Stock's init values for REL, Env. Delay and TYPE (SUS's is 0 by `docs/gran.md:33`; F-B3's table takes
  REL as 64 and the others as 0).
- Whether a frame run over still stops the audio until a restart in v0.45, or only glitches (F-B1's weight).
- DIOD and MS20 in F-B3's table; OTA, DIOD and MS20 in F-B4's (and LADR at the hot input): not finished
  when the pass ended. The cases are five lines each on `dnfw.a2filters.live.Image`, as the tables describe.
- The models themselves (`models.py`, `dsl.py`, `ref.py`, 2,900 lines from the fork) against Optimist's C:
  not read line by line; the tree's own test holds the program to its reference word for word.
- The bench's feedback reports; the Machinedrum-file tests; the ledger's cycles and bytes.
- The licence question (GPL-3.0-only code from Optimist inside an AGPL-3.0-or-later tree: `THIRD-PARTY.md`
  says "GPL-3.0-only via AGPL"): not a reviewer's to judge; named so that someone does.
