# The fixed budget: replacing the reactive guard (stabilization, step 5)

Status: design, 2026-12-10, for the independent audit (Fable 5.2 QA, branch `qa/stability`) before any code.

## Why

`perc/guard.py` decides, voice by voice and block by block, whether a voice still fits before the frame's
deadline. When it does not, the voice is left out of that block, rested, struck, stolen or faded. Every
behaviour bug reported since v0.27 that is not a memory bug comes from those decisions: notes that fade, pads
that go silent "until reselected", hats that lose their attack, the 500 Hz chop, the rest's dropouts. Each fix
added a rule (FORGIVE, STEAL_AT, KEPT_OFF, DEAD_COST, STRIKE_EASE, TRIG_ROOM, REST_*, KEEP_*: about 40 named
constants), and each rule made new edge cases. The guard's rules are no longer something a test can cover.

## What changes

A note's fate is decided once, at its note-on. After that, nothing touches it until its note-off or its own end.

1. **A worst cost per machine and per voice**, held by the DSP: the highest whole-block cost measured for that
   machine since power-on (the cost words the guard already measures, `COST_*`, kept as a running maximum per
   machine type), floored by a table measured in the runner (`rcost`, `docs/dsp-cost.md`) so the first note of a
   session is not admitted on an optimistic guess.
2. **The budget**: the frame's length less the stock engine's measured peak work (`TAIL`, held at its peak, as
   today) less a fixed margin. Not a per-block deadline: a sum.
3. **Admission at note-on**: the sum of the worst costs of every sounding voice, plus the new voice's, must fit the
   budget. If it does not:
   - the note waits (`TRIG_KEPT`'s mechanism) at most a few blocks for a voice to end, then
   - the oldest voice of the lowest priority ends with a short fade (a release, as a hardware synth's voice steal),
     and the new note starts. Priority: a held note over a ringing tail; lower track numbers first, as now.
4. **No mid-note decisions.** No rest, no strike, no steal by count, no ease. A sounding voice plays every block.
5. **The last resort stays**: the hard deadline (`HARD`, `past_hard`) still ends a voice that would run the frame
   past the point the audio stops. It protects the unit, and it should never fire; each firing is counted
   (`KILLS`) and shown on RIFT SETTINGS' FUNC line so testers can report it. A firing is a bug in the budget.

## The trade the owner must hear about

FASCIA's worst block is about 103,000 cycles on the runner's cost model (15 % of a frame), CHORUS about 126,000. With
15 stock WaveTone voices busy (171,000), the room left for RIFT's machines is a few voices at a time, not sixteen.
Today the guard lets more voices start and then thins them out mid-note, which is exactly what is heard as bugs.
Under the budget the same pattern plays fewer voices at once, each of them whole. Per-machine voice caps (SMEAR and
the DT2 machines at VOICES 1, the owner's earlier request) fall out of the same table.

**Decided by the owner, 2026-12-11: a note that does not fit steals the oldest voice (a short fade, then the new note), as a hardware synth does.** Still open: and whether
the budget can be loosened per project (the GUARD setting's SAFE / LOOSE / OFF become margins).

## What the unit already says (the owner's FUNC line, 2026-12-10)

On his project with 14 FM Tone tracks and a LONGHAND master, held [FUNC] on RIFT SETTINGS read: ENTRY 222K, LIMIT
270-276K, WORST 3K, DEADLINE 0. RIFT's part of the frame starts 222,000 cycles in (the stock voices before it), the
guard's limit is about 50,000 cycles later, and the least headroom left **before LIMIT** in any frame was 3,000 cycles
(WORST is headroom to LIMIT, not to the frame's end: corrected after the Stability Auditor's F2, 2026-12-11; the margin
past LIMIT, P/8 or more, is still there). So our part was nearly at the guard's limit. A FASCIA voice costs about 103,000 on the runner's model (perhaps half that on the unit, QA's A2). So on
that project the guard cannot fit even one whole FASCIA voice and thins it: the fades reported at "light load" (Q-R-13,
now also on SILT and SPALL) are most likely this, light for RIFT's tracks but not for the frame. The runner's soak at
K 1 (`soak`: 300 blocks, everything whole) agrees: nothing goes wrong without load.

This decides two things for the budget:
- The budget's input is the frame as measured on the unit (ENTRY, the stock tail), not the runner's K. A project whose
  stock tracks leave no room for a FASCIA voice must refuse or steal at note-on, and say so on screen (a mark on the
  track), instead of letting it start and fade.
- RIFT voices' real costs must come from the unit: TRK on a FASCIA, SILT and SPALL track (the owner's checklist).

## How it is tested

- Every runner scene that today checks the guard's rules (`grest`, `qr12`, `qwrap`, `mixcut`, `dkept`, `dstrike`,
  `dtail`, `koff`, `fdead`, `mswitch`, `dcrush`) is kept as a scene and asked one new thing: every admitted voice is
  heard every block from its note to its end, and `KILLS` stays 0.
- A soak scene: random notes on random machines at K 1..3 for 10,000 blocks; no admitted voice is ever cut.
- The cost table is checked against the FUNC line on the unit (the owner's checklist).

## Implementation sketch (on today's code)

- **Sounding** is generic, not per machine: a slot whose last measured cost is above `AUDIBLE_COST` (8,000) is sounding
  (a walk machine that has ended its note runs its slot for almost nothing). No machine's life words are read.
- **WORSTM**, a word per machine stamp (`STAMP`, the walk's 12 machines plus the sample machines): the running maximum of
  the whole-block costs `after()` already measures, floored by a table from `rcost` (halved when the unit's TRK says the
  runner over-charges). Never lowered within a session.
- **ENTRYP**: `MARK - MARK0` at our entry, held at its peak and let down by 1/64 a block (the stock's own load moves).
- **BUDGET = HARD - ENTRYP - margin.** HARD is today's last-resort deadline; the margin is the GUARD setting (SAFE P/16,
  LOOSE P/32, OFF: no admission at all).
- **At a slot's trigger** (`keep_triggers`, once a block, before the walks): the sum of WORSTM over the other sounding
  slots plus the new slot's WORSTM. If it fits, the note starts. If not: the oldest sounding slot (the voice order the
  walk already keeps) gets a note-off and a 2-block fade (`CLICKLESS`'s fade), and the new note starts the block after.
- **In the walk**, `before()` asks nothing of an admitted slot: it runs. Only `past_hard` (the frame really about to run
  out) still ends a voice, counted in KILLS and shown on the FUNC line.
- What goes: `rest_rule`, `REST_*`, `KEEP_*`, `STRIKE_QUIET`, `TRIG_ROOM`, `STEAL_AT`/`STEAL_SHORT` by count, `STRIKE_EASE`,
  `DEAD_COST`'s re-expectation, FORGIVE (the shared walk), the per-block expectation test. Their runner steps stay as
  scenes with the new question (every admitted voice whole).

## Room in the DSP image

The image is 77 bytes under its 1 MiB limit (v0.56). The admission code (about 150 instructions, ~900 bytes) needs room
first. Candidates, cheapest first:
- **PERC's amp-modulation sine (1,288 bytes, `dsp.SHFT_TABLES_DDR`)** sent over the link like FASCIA's, ORGAN's,
  CONTOUR's and SPALL's tables (`link_tables`, v0.49), instead of carried in the image. Nothing heard changes.
- The rest rules' code (`REST_*`, `KEEP_*`) once admission makes them rare, in step 3.
- First stage, lowest risk: admission ON TOP of today's guard (it refuses or steals at note-on, so the walk rarely
  needs to thin), the mid-note rules kept as the safety net until the runner and the unit show they never act.

## Order of work

1. The per-machine worst-cost words and their floor table (no behaviour change; the FUNC line shows them).
2. Admission at note-on beside the current guard, behind a switch (`guard.BUDGET`), the old guard kept selectable for
   one release as the backups rule asks.
3. Remove the mid-note rules from the budget path; the runner scenes above re-pointed at the new rule.
4. Retire the old guard a release later.

## Stage 1 as it will be built (2026-12-11, after the Stability Auditor's reports 1-6)

The sketch above is amended by the audit (F1, F2, F5-F7, F17, F20) and by the owner's report of 2026-12-11 15:20
(six JUNCTION tracks and a 4-note ORGAN chord: the chord ducks in the drums' rhythm, an almost tremolo). That
report is the stage's acceptance scene. Everything is behind `guard.BUDGET` (default off: v0.56's guard, byte for
byte, as `TAIL_TWO` and `QUIET_REST_64` are).

1. **The last resort first (F1).** Today only FASCIA, SILT and JUNCTION carry their own deadline inside a block. Every
   walk voice gets the generic test `KEEP_TESTED` already makes for a kept voice: before it runs, `now + WHOLE > HARD`
   leaves it out (with CLICKLESS's fade from LASTS). With BUDGET on this is the *only* test a sounding voice meets:
   no LIMIT test, no rest rule, no REST_HOLD/REST_KEEP cadence. A voice is thinned only when the frame is really out.
   Counted in KILLS (the FUNC line's DEADLINE).
2. **Admission at the strike (F5, F7).** Once a block, in `keep_triggers`, for each walk slot struck this block:
   `need = sum over sounding walk slots of their WHOLE (eased worst, F6) + the struck slot's machine worst`, summed over
   every strike of the block (F7: two strikes in one block are summed, not tested apart). `room = HARD - ENTRY -
   FIXED - margin`, where ENTRY is `MARK - MARK0` held at its peak and let down 1/64 a block, FIXED the measured
   stretch between our entry and the first walk voice (F17: about 12,800 instructions on an idle block; measured as
   `first voice's START - MARK`, held at its peak), and the margin the GUARD setting's (SAFE P/16, LOOSE P/32).
   If `need > room`: the victim (one routine, `budget_victim`: oldest sounding, per the owner 2026-12-11; the
   auditor's "quietest released" is the owner's D1) gets its `stolen` word set and a 2-block fade from LASTS, and is
   counted out of `need`; repeat until it fits or no victim is left. FX slots (CHORUS, CONTACT) are never victims.
   A strike that still does not fit is kept for the next block (KEPT, as today) and counted in DROPS after KEEP_MAX.
3. **The machine's worst (F6).** One word per stamp (`WORSTM`, 16 words: the walk's 12 machines and the sample
   machines' share), the running maximum of WHOLE, eased 1/4096 a block (not "never lowered"). Floored by the
   machine's measured strike (FASCIA/STRATA 108,000 as today's floor).
4. **What stays.** `past_hard` and the per-machine deadlines; TAIL's measurement (with `TAIL_TWO` turned on in this
   stage, now that 1 is in); the sanitizer; KEPT/DROPS.
5. **Scenes (runner, all with BUDGET on, and the old ones unchanged with it off):** the owner's 6 JUNCTION + ORGAN
   chord at a unit-like clock (every ORGAN voice heard whole on every block, no voice of the chord thinned); a FASCIA
   line of four notes a second at VOICES 4 on the init vibraphone (the oldest voice ends with a fade, no
   fade-and-return); `grest`, `qr12`, `qwrap`, `mixcut`, `dkept`, `dstrike`, `dtail`, `koff`, `fdead`, `mswitch`,
   `dcrush` with the question "every admitted voice heard whole, KILLS 0"; the auditor's long-frame and mswitch-tail
   scripts (F14, F16) passing; soak at K 1..3.
6. **Room.** About 1,000 bytes of DSP image are free (1,047,650 of 1,048,575 on f136560). If stage 1 does not fit,
   the rest rules' code (REST_*, KEEP_*, STRIKE_QUIET) is compiled out under BUDGET (it is dead there).

## Stage 1, revised (2026-12-11 18:40 ET, after the auditor's reports 7 and 8)

Built so far (`guard.BUDGET`, off by default): **the last resort only** for a sounding voice on a block with no strike
of its own: `now + 1.25 x WHOLE > HARD` (F23), with v0.56's rest cadence kept for a real overload. In the runner it
keeps the owner's chord whole at K 2 (v0.56: out 32 blocks at the drums' first hits) and keeps v0.56's behaviour
at K 3. Before it goes on by default: the auditor's per-machine scene (F23) and the full gate.

Admission (next), changed from the first text:
- **Victims:** released and silent (quiet count past 64) first, then released, then held (the owner's D1,
  2026-12-19: yes). FX slots never. (HEADROOM 1-F's replay: released only refuses a quarter to a third of the hostile
  scenes' strikes and runs more blocks over the line than today's guard; with held voices 96-99.5 % sound.)
- **Two passes (F24):** sum what the allowed victims would free; steal only if the strike then fits, and only as
  many as needed; otherwise nothing is stolen and the strike takes KEPT/DROPS.
- **Costs (F25):** a strike at its slot's own last strike (`STRIKE[t]`, stamped), WORSTM only when there is none;
  sustained test under the peak ENTRY, strike-block test on this block's real entry + FIXED + RESERVE under HARD.
- **Room (F22):** HARD less the strike's own uncertainty (machine worst minus its typical strike), not a share of P.
- **Fade (A7.4; replaced 2026-12-21 by the Stability Auditor's report 54, section 4):** the admission sum counts the
  victim as gone on the steal block (today's ending: `fade_lasts`, one block of a line from LASTS, ~90 instructions).
  The victim keeps a fade count (2 blocks): at its turn in the walk, if the clock has room for its cost
  (`now + cost <= HARD`), it runs once more scaled by the next step of a straight fade; without room it ends with
  today's line and the count clears. A strike on its own slot clears the count. Never promised, so it moves no note
  and no block over the line (replay: 4 steals in 10 still get a real fade at twelve times a pattern's density).
  Attack before building: a released victim in the middle of the walk meets the clock before the voices behind it.
- **A refused trig** leaves the track's earlier note sounding (its cost stays in the sum).
- **The sum on every block (2026-12-21, HEADROOM 1-F's pattern traces):** at a pattern's density (64-96 strikes a
  second, eight to twelve default sounds) the voices still ringing overflow the frame, not the strikes; today's guard
  thins them block by block (Q-R-13). So past HARD on any block, not only a strike's, the oldest voices end (released
  first, then held) until it fits. Replayed: 0-1 blocks over the line on every trace, the same notes sounded, 72
  voices ended early in a busy bar.
- **OFF:** no admission (A7.3).
