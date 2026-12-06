# Review of v0.50 DEADLINE (`rc/v0.50` at `3579b93d`)

Fired 2026-12-06, 13:17 UTC, with no message: `rc/v0.50` is the newest `rc/*` with no review. Read against
`86091816` (where `rc/v0.50` leaves the released line; the last released tag is `v0.49`): fourteen commits, the
guard's `HARD`, a deadline in JUNCTION, SILT and FASCIA, JUNCTION's retrigger fade, FASCIA's `pass1_fast`, the
manual. No ColdFire change but the version; no saved format moved.

**Fired again (2026-12-06, 13:31 UTC)** with the build session's line: v0.50 DEADLINE, `rc/v0.50`, `3579b93d`, last
released tag `v0.49`, to be compared against `rc/v0.49` at `86091816`. The same commit and the same base this
report read (`rc/v0.50` has not moved). No second pass, nothing new: the report stands as pushed (`6c6c59a9`,
then `d5ca7f34`). The line's priority, "never the CPU burst, without cutting voices needlessly", is D-B2 (the
burst: the overrun's bound) and D-B3 with section 4's entry test (the voices cut needlessly).

**How it was done: by reading, and by running the one model that runs here.** No SHARC runner, no emulator, no
stock firmware in this session, so nothing below was checked against the DSP program, and **no cycle was
measured**. `DN2-Rift-bench` was refused again (a scheduled run cannot add a repository); the users' reports were
read from QA's assessment of 2026-12-05 in the owner's project and are named by id only. Run here:
`junction/live.py`, `RETRIG_FADE` on against off (six types, rolls of 8, 31 and 63 ms, MEM 0 to 127, about 150
renders: the step at each retrigger, the peak, a lone hit sample for sample), and a patched copy of it for R-B1's
proposed fix (63 renders). Each finding says "read" or "run".

## 1. Headline

Nothing found that could harm a unit or lose data. The deadline's code writes only through pointers the block
already uses (read); what it was never shown to do is in D-B1.

What a player or the gate would meet, most important first:

- **D-B1. The deadline that a unit lives on is run by no step, and SILT's and FASCIA's kill is asserted by none
  (read).** `dcrush` (seven JUNCTION tracks) is the only check, and it says itself "no tail measured": it runs the
  `P - P/4` branch, which a unit leaves at its first tail reading and never returns to (TAIL stops easing under
  4,096 and never reaches 0 again). The branch a unit runs, `P - TAIL - P/16`, is exercised nowhere. The kill
  paths are emit only (`if not p.run`), so no model test can reach them: SILT's `dead_s` and `die`, FASCIA's
  `died`, have no step that says they fired, that the block is a ramp from the last sample, or that the voice
  ended. This is code that runs only on a unit, only under overload.
- **D-B2. The deadline's overrun is bounded for JUNCTION only, and the bound is looser than the margin it
  protects (read).** `DEADLINE_SLACK` is 60,000; the margin kept for the stock's tail is P/16 = 41,667. The run
  measured 39,969 (96 % of the margin, at K3) and would pass at 59,999. For SILT the first check comes after 8
  samples (never at entry), for FASCIA after 4 modes of the first pass and nowhere outside the mode loops (a body
  of 4 modes or fewer is never checked): every such voice entered after the deadline still pays its fixed part,
  and N of them pay it N times. No step measures that sum.
- **D-B3. One late frame ends every JUNCTION, SILT and FASCIA voice still to come in the walk, for the note
  (read).** A JUNCTION voice entered past the deadline dies at its first sample: a ringing cymbal on a high track
  is ended, a new hit is paid for (`note_on`) and never heard, and a held SILT note rests until the key is struck
  again. Before, a voice left out lost a block and came back. A voice that has done no work this block need not
  be ended to keep the deadline (section 4, the simpler way).
- **R-B1. The retrigger still clicks on KICK, at 3 to 15 x a clean hit's largest step (run).** The fade removes
  the old tail's step but the retriggered hit does not start at 0 as a lone hit does: KICK's step at the
  retrigger is 0.08 to 0.40 of full scale (v0.49: 0.41 to 0.75; largest step in a lone hit: 0.027). With MEM up
  it is sometimes worse than the cut: KICK, MEM 64 and 96, 31 ms: 0.111 -> 0.194 and 0.042 -> 0.148. "No longer
  clicks" is too strong; a small change to the fade's start value brings it to 0.004 to 0.023 (rendered in the model; section 2).
- **R-B2. The fade is added after the output's ceiling, so a roll passes it (run).** "Never past -0.9 dB
  whatever the knobs" no longer holds on a retrigger block: 1.20 (CLAP, LAYER 127), 1.11 (SNARE, LAYER 127),
  1.05 (HAT at its defaults) on rolls of 1.3 to 25 ms. v0.49's largest was 0.9.
- **D-B4. A deadline kill leaves no trace anywhere (read).** No counter, nothing in KEPT or WORST, nothing on the
  diagnostic readout. A tester who reports a missing hit cannot say which of the two mechanisms took it, and the
  runner cannot count kills either.
- **X-B1. The release changed no test (read).** `git diff 86091816 rc/v0.50 -- test` is empty. `RETRIG_FADE`,
  `DEADLINE`, `FAST_COEFFS` and `HARD` appear in no test file; each switch's off position (the control the
  charter asks of every step) is run by nothing.

Lesser: no ledger row for v0.50 and the deadline's own cost unmeasured against EXPECT (T-C1); 918 bytes of
objects added with the image's room not stated (T-C2); seven items deferred "to v0.50" are not in it (X-C1); the
release text says "no more" and "never" where the mechanism is as good as the last frames' tail (D-C1);
`sstress` still allows 0.8 P (X-C2).

**Part 2** (section 4): the guard and the voice budget with the deadline in it, from the player's seat (the diff
is the guard, and the reports that recur, Q-R-1, RIFT-B-012 and B-019, are all voices lost or crushed).

## 2. Findings

### D-B1 (B, read). What the deadline was shown to do, and what it was not

`perc/guard.py:351-370` (`HARD`), `junction/program.py:1650-1679`, `silt/program.py:1560-1587, 1602-1637`,
`fascia/program.py:1119-1137, 2743-2748`, `scripts/sharc_waverider_m5.py:5777, 5878-5883`.

1. **The branch.** `tail_limit` stores `max(LIMIT, P - TAIL - P/16)` when TAIL is not 0 and `max(LIMIT, P - P/4)`
   when it is. TAIL is 0 from load until the first reading; after that it is eased by `TAIL >> 12`, which is 0
   under 4,096, so it never returns to 0. The runner has no idle task, so every runner step runs the second
   branch (the step prints "the deadline 500,001 here: no tail measured"). A unit runs the first. To cover it:
   poke TAIL (0.29 P, the guard's own figure, and one heavy value, 0.5 P) for one more `dcrush` run and hold
   `end_max` to `P - TAIL - P/16` plus the slack.
2. **SILT.** `die` reads "the last sample written" as `ldi(1, -1, 3)` after `seti(3, outp)` while `dead_s` and
   the voice step `outp` by 4: right if `seti` takes a byte address and `ldi`'s offset is in words, which is how
   the file's other code reads, but no run has shown the sample it picks up. The check is skipped at `cnt0 ==
   BLOCK`, so there is always one. After the loop: `rest = 1`, `clear_at = 0`, with `gate` left as it was.
3. **FASCIA.** `dead` skips the mode bodies in three loops and `died` then overwrites the whole of Z with
   `zl x (1 - RJ)`. `zl` is Z's last sample after the release fade, taken before the saturation walk that
   follows (`:2753`); if that walk or anything after it scales Z, `zl` is not what went out. Not traced further.
   `fstress` does make FASCIA's fire (commit `1ba04de7` came from it), but its checks were not changed: it
   asserts nothing about the kill.
4. **The registers.** The check clobbers R0, R1 and R8 to R11 inside loops whose bodies v0.49 and v0.50 moved
   into registers (`edge_fast`, `pass1_fast`). Read, each body reloads what it needs. The only proof is the
   SHARC runner's bit-for-bit steps with the check emitted and never firing; the model's tests build without it.

Ask: a step (or three cases in `dcrush`) with one SILT voice, one FASCIA voice and one JUNCTION voice, the clock
pushed past HARD at a chosen sample or mode; held: the block is a ramp from the sample before to 0 (`_is_ramp`
is there), the voice's state says ended or rest, the next note sounds whole. Control: `DEADLINE = False`, the
same clock, the voices' end past the deadline.

### D-B2 (B, read). The overrun: 60,000 allowed against a margin of 41,667, and JUNCTION only

- `DEADLINE_SLACK = 60_000` with the comment "P/16 is 41,667 of the unit's margin; the runner's K3 cycles are
  three an instruction". So the check is argued at one cycle an instruction (39,969 / 3 = 13,323) but run at
  three, and passes anything under 60,000 at any K. Hold it at K1 to a number under P/16, or say in the step
  what a unit's cycles an instruction are and scale the slack by it. As written it cannot fail before the margin
  is gone.
- JUNCTION checks at samples 0, 8, 16 and 24, so a late voice costs its prologue (and `note_on` on a trigger
  block). SILT checks at 8, 16 and 24 only: a late SILT voice always renders a quarter of a block. FASCIA checks
  at modes 4, 8, 12 ... inside `coeffs` and `run_body`: a late FASCIA voice runs `block_controls`, `f0_of`, both
  exciters, four modes of the first pass for each body, the click, the DC block, the level guard and `post`.
- A chord is the case: eight SILT or FASCIA voices behind the deadline pay that eight times. The step that would
  show it: the heaviest patch, sixteen voices, GUARD OFF, K as `dcrush`, `end_max` printed.

### D-B3 (B, read). A late frame is paid for with every voice behind it

`junction/program.py:1509-1533`: `dead` is cleared each block and tested each sample; at `cnt0 = 32` the clock
is read before any sample is computed, the block becomes the ramp from `xl`, and `on = 0`. So from the first
voice that meets the deadline, each later JUNCTION voice in the walk ends for good, sounding or new. SILT:
`rest = 1` with the gate still held, and `:672` strikes only on a new note. FASCIA: `ended`.

What it costs when the frame was late for a reason that is gone the next frame (the stock's own burst, a tail
that jumped): every tail on the higher tracks at once, and each hit on that step, where the guard's own way (a
block left out, faded, the voice back on the next) would have cost a block. The manual says it ("you hear a
voice end early"); what it does not say is that it is all of them from that track up, and that a held note does
not come back. Not measured: how often a frame is late with GUARD on SAFE (it should be rare: the walk plans to
LIMIT, P/16 or more before HARD), and how often with OFF, where the deadline is the only thing between a busy
pattern and silence.

### R-B1 (B, run). The retrigger fade: better, not gone, and sometimes worse with MEM

`junction/live.py:513-526, 638-640`. Step at the retrigger (the largest of three, vel 1.0, note 60), cut
(v0.49) against fade (v0.50), rolls of 8, 31 and 63 ms:

| | MEM 0 | MEM 32 | MEM 64 | MEM 96 | MEM 127 |
|---|---|---|---|---|---|
| KICK cut | 0.746 0.410 0.474 | 0.679 0.232 0.360 | 0.374 0.111 0.241 | 0.185 0.042 0.131 | 0.052 0.008 0.040 |
| KICK fade | 0.402 0.083 0.162 | 0.326 0.159 0.151 | 0.154 **0.194** 0.107 | 0.147 **0.148** 0.066 | 0.051 **0.050** 0.030 |
| TOM cut | 0.147 0.276 0.457 | 0.127 0.206 0.337 | 0.092 0.140 0.222 | 0.053 0.078 0.119 | 0.010 0.023 0.036 |
| TOM fade | 0.133 0.056 0.064 | 0.087 0.057 0.051 | 0.060 0.047 0.039 | 0.040 0.032 0.028 | **0.019** 0.011 0.013 |

A lone KICK's largest step is 0.027, a lone TOM's 0.011. Bold: worse than the cut. A lone hit of every type is
v0.49's sample for sample with the fade on (six of six).

Cause: a lone hit's first sample is 0.0 (KICK and TOM, four fresh voices each). A retriggered hit's is not
(0.10 to 0.32 for KICK at MEM 0): something of the old hit is still in the voice's output path when the new one
starts. So the fade's start value, `xl x (1 - mem)`, is a guess at what continues, and it is wrong in both
directions.

Fix, rendered in a patched copy of the model (second commit; not through the DSP, so it is a proposal and
not a commit to port): take the fade from the step itself. On a trigger block, after the first sample is
computed, `fd = xl - y`, then the same 32-step ramp; the `(1 - mem)` multiply goes. Step at the retrigger, four
hits, rolls of 8 / 31 / 63 ms:

| | cut (v0.49) | fade (v0.50) | proposed |
|---|---|---|---|
| KICK | 0.746 0.410 0.474 | 0.402 0.083 0.162 | 0.023 0.013 0.015 |
| KICK MEM 64 | 0.374 0.111 0.242 | 0.154 0.194 0.107 | 0.012 0.004 0.008 |
| TOM | 0.147 0.276 0.457 | 0.133 0.057 0.064 | 0.005 0.009 0.014 |
| TOM MEM 64 | 0.092 0.140 0.222 | 0.060 0.047 0.039 | 0.003 0.004 0.007 |
| SNARE LAYER 127 | 0.047 0.137 0.092 | 0.033 0.074 0.068 | 0.002 0.004 0.003 |
| CLAP LAYER 127 | 0.126 0.049 0.003 | 0.091 0.045 0.004 | 0.004 0.002 0.000 |
| HAT | 0.242 0.634 0.684 | 0.461 0.561 0.569 | 0.008 0.020 0.021 |

KICK and TOM come under or near a lone hit's own largest step (0.027, 0.011). A lone hit of all six types stays
sample for sample. Two cautions. HAT: its step at a retrigger is mostly its own strike (a lone hat's largest
step is 0.85), and the proposed form takes that first-sample edge off a retriggered hat: for the owner's ear
before it is taken for HAT and CYMBAL, or keep it to KICK, TOM, SNARE and CLAP. And the ceiling: the proposed
form passes it too (R-B2). Renders for the ear were sent to the owner: KICK and KICK MEM 64, a 31 ms roll, the
three forms.

### R-B2 (B, run). The fade is outside the ceiling

`live.py:637-640`: `y = _sat(y x OUT_IN) x OUT_CEIL`, then `y = y + fd`. Largest |y| over rolls of 1.3 to 25 ms:
CLAP LAYER 127 1.198, SNARE LAYER 127 1.112, HAT defaults 1.052, KICK defaults 0.887. Whether the track's chain
clips over 1.0 was not checked here; the line's own comment ("bounded: never past -0.9 dB whatever the knobs")
is now untrue, and a fast hat roll is ordinary playing. The proposed form of R-B1 does not cure it (rendered: HAT 1.172 on a 31 ms roll, CLAP LAYER 127 0.951,
SNARE LAYER 127 0.777; KICK and TOM unchanged at 0.52 to 0.59). Either form needs the sum held to `OUT_CEIL`
(a clip of the sum, one MIN and one MAX on trigger blocks only), or the fade added before `_sat`.

### D-B4 (B, read). A kill cannot be seen or counted

`die()` in the three machines sets the voice's own `dead` and nothing else. The guard's state has room
(`0x2DE160 .. 0x2DE180`, six words). One word, bumped in each `die`, read by the runner (so `dcrush` can assert
"kills at K2 SAFE: 0") and shown on the diagnostic readout beside WORST, turns "a hit went missing" into a
report with a cause. By the charter a failure with no sign is a finding even when by design; here the manual
does say nothing is shown, which is why this is not graded higher.

### X-B1 (B, read). No test moved

Four switches arrived (`live.RETRIG_FADE`, `DEADLINE` in three files, `FAST_COEFFS`) and a guard word. The
existing bit-for-bit tests hold `pass1_fast` and the fade to the model as long as they reach them: JUNCTION's
two-hit test (2J-C1) does retrigger a sounding voice; whether any FASCIA test runs a body through `retune` and
`morph` in `pass1_fast` was not checked. Nothing holds: the fade against its control (a KICK retriggered at 31
ms steps by less than a bound with it, more without it), HARD's two formulas (a unit test of `tail_limit`'s
arithmetic: TAIL 0, TAIL 0.29 P, TAIL 0.6 P, HARD never under LIMIT), `DEADLINE = False` building and passing
the same bit-for-bit steps.

### Lesser (C)

- **T-C1 (read).** `docs/qa/LEDGER.md` on `rc/v0.50` has no v0.50 row. The deadline adds to every JUNCTION
  sample a test of `dead`, a store of `dl` and a test of `fst`, and a clock read every eighth; to every FASCIA
  mode in three loops a test of `idx` and of `dead`; to every SILT sample a test of `dead`. EXPECT (53 to 113
  thousand) was counted on LEAN, before these. Section 5, O1, removes the store.
- **T-C2 (read, counted from `sharc_code.json`).** Objects: `fascia` 158,472 -> 159,328 bytes (+856), `perc`
  10,676 -> 10,738 (+62). `TAKEN-v0.49.md` (T-C1) said v0.50 "has to make room before it adds code" with 791
  bytes of the image and 370 of the L2 span to spare. The room left after +918 is not written anywhere on the
  branch.
- **X-C1 (read).** Deferred to v0.50 in `TAKEN-v0.48.md` and `TAKEN-v0.49.md` and not in `rc/v0.50`: L-B1 (RIFT's
  machines silent until the link's tables, no sign), R-C2, H-C3 (HAT's and CYMBAL's four `rcost` numbers), 2X-B1's
  controls, 2K-B1's target for TOM's LAYER and HAT's page 4 (Q-R-3), 2P-B2 (a short hit holds its voice 100 ms),
  2M-C1's O2. Each wants a named release in `TAKEN-v0.50.md`, not "v0.50" again by default.
- **D-C1 (read).** HARD is built from TAIL, the peak of earlier frames. A frame whose stock tail grows by more
  than P/16 over that peak (stock voices starting together) still runs over, whatever our voices do. And ORGAN,
  CONTOUR, SPALL, LIGATURE, STRATA, the FX machines and the sample machines have no deadline. The manual's "No
  more CPU burst from RIFT's machines" and the code's "never" promise more than that; "JUNCTION, SILT and FASCIA
  no longer run the DSP over" is what the code does.
- **D-C2 (read).** With no tail the deadline leaves the stock 0.25 P, and the comment beside it says the tail
  measures about 0.29 P. It holds for well under a second after load, so it is small; the comment's reasoning
  ("no reading means a frame already full") is not the case that occurs (the case that occurs is power-on).
- **X-C2 (read).** `sstress` still passes with "our voices done by 0.8 of the frame" (`:8193`); with the
  deadline at 0.75 P the step should hold SILT to that plus a measured slack, or it cannot see SILT's deadline
  fail.

## 3. Time and memory

No cycle measured (no runner). Bytes, from `sharc_code.json`: T-C2. The ledger row for this release is the
build session's to fill with `rcost`: the six JUNCTION types' strike and ring, SILT's and FASCIA's worst block,
each with `DEADLINE` on and off, so the deadline's own price is a number.

## 4. What nobody asked: the guard and the voice budget, with the deadline in it

Taken because the diff is the guard and because the reports that recur are all here. Next in turn: the
sampler's pages, lists and naming.

**Does stock already have this?** Not traced in this pass: whether the stock firmware bounds its own voices by
the clock or only by count was not read (no stock image here). Worth one look before more is built on HARD: if
stock ends voices by count alone, its tail is bounded by construction and TAIL's peak is a sound basis; if it
sheds work by time, our deadline and its own will interact.

**Is every limit measured or assumed?**

| limit | basis | when wrong in the safe direction |
|---|---|---|
| HARD with a tail: `P - TAIL - P/16` | TAIL measured; P/16 chosen ("half LIMIT's margin") | voices ended with time free: by how much the stock's tail of this frame is under its 3 s peak |
| HARD with no tail: `P - P/4` | assumed (0.19 P against a measured 0.29 P) | not safe-side: 0.04 P short, for the first frames only |
| the check's spacing: 8 samples, 4 modes | chosen; cost of a finer check not measured | none; too coarse costs overrun (D-B2) |
| `DEADLINE_SLACK` 60,000 | fitted to the one run (39,969), above the margin | the step cannot fail (D-B2) |
| the fade: 32 samples from the last one | chosen, as the guard's left-out fade | a ringing voice ends in 0.67 ms: audible as a cut on a cymbal; not rendered for the ear |

**How often does it trigger when it need not?** Unknown, and nothing on the branch can say (D-B4). TAIL holds
its peak for seconds, so after one heavy stock moment HARD stays early for about 3 s: in that time a frame that
would have fit ends voices. One counter and one `dcrush` line would give the number.

**The first five minutes.** GUARD on SAFE, one machine, a few notes: the deadline never comes into it (read:
the walk plans to LIMIT). GUARD OFF, a busy JUNCTION pattern: v0.49 crackled; v0.50 goes quiet from some track
up on the busy step, with nothing shown. A player who chose OFF to keep every voice now loses more voices than
SAFE would take, since SAFE leaves one out for a block and the deadline ends them all for the note. The manual
should say so beside GUARD's choices.

**What can never be seen.** D-B4. Also: a new hit that is paid for and never heard (JUNCTION's `note_on` runs
before the first check).

**What was never tested because its author wrote the test.** D-B1: the unit's branch of HARD; SILT's and
FASCIA's kill. R-B1: the fade was checked against the review's own number at MEM 0 and not with MEM moved.

**Is there a simpler way?** Yes, probably, and it answers D-B2, D-B3 and D-C1 together: **one clock test in
`guard.around`, before a voice is called, in every GUARD mode: past HARD, the voice is left out by the path the
guard already has** (the faded block, KEPT's count, the held-note rule), and comes back on the next frame. That
covers every machine the walk calls, not three; a voice that is late at entry costs a compare, not a prologue;
and nothing is ended that only needed to wait a block. The in-voice checks then remain for the one voice that is
running when the clock passes, where ending it is right. Size: an afternoon of session time with the runner
(the guard's emit code, `dcrush` with GUARD OFF as its test, one case a machine). Proposed, not written: it
cannot be proved without the runner.

**The users' reports, each with a cause.**

| id | report | cause, or unexplained |
|---|---|---|
| Q-R-1 | two JUNCTION tracks glitch; stealing and distortion | the crush (v0.48, v0.49); v0.50's deadline is the answer to the burst itself. To confirm on a unit; the retrigger click (R-B1) is a second, separate source of "glitch" on one track |
| Q-R-2 | a CLAP alone that does not always trigger | **unexplained** (2Q-B1 stands). v0.50 adds one new way to lose a hit with no sign (D-B3), which will make this harder to tell apart |
| Q-R-3 | HAT's page 4 does nothing | named (2K-B1, the knob audit); deferred to v0.50, not in it (X-C1) |
| Q-R-4 | WOSH low cuts a hat's decay | answered in the manual (v0.49) |
| Q-R-5 | master tune ignored | named: nothing reads it; planned, not in v0.50 |
| Q-R-6 | a FLEX rec trig that cannot be set | **unexplained** here: no ColdFire change in this release, not traced |
| RIFT-B-012, B-019 | FASCIA single notes dropping; one long note dying | v0.48's G-B1 named a cause. The deadline is a new way for exactly this to happen on a unit (a held note ended for good by one late frame), so a fresh report after v0.50 must not be filed under the old cause |
| RIFT-B-004 | the unit laggier in general | **unexplained** in every review so far; no ColdFire time is measured anywhere |
| RIFT-B-021 | the recorder with SRC MAIN records nothing in an older project | not re-examined in this pass |

## 5. Optimizations

None done: no runner here, so nothing could carry the cost and the proof the charter asks for. Proposed:

- **O1. JUNCTION: no store of `dl` on every sample** (`junction/program.py:1522`). `die` can read the last sample
  written from the output buffer (`outp - 1`, as SILT's does) and use `xl` at `cnt0 = 32`. Saves one store a
  sample on every JUNCTION voice, always; bit for bit (emit only). Under an hour with the runner.
- **O2. The entry test in `guard.around`** (section 4). Saves a late voice's whole prologue, for every machine.
- **O3. R-B1's fade from the step** drops a multiply on trigger blocks; a sound change on retriggers only, for
  the owner's ear (rendered from a patched `live.py`; the numbers are in R-B1). Model and DSP together, with the
  two-hit bit-for-bit test as its proof: an hour or two with the runner.

## 6. For the build session

1. `dcrush`: a run with TAIL poked (0.29 P and 0.5 P); `end_max` held to `P - TAIL - P/16` plus a slack under
   P/16 at K1 (D-B1, D-B2).
2. One kill a machine, held as a ramp and an ended voice, with `DEADLINE = False` as the control (D-B1).
3. `live.py:638`: `fd = xl - y` at the block's first sample, the sum held to `OUT_CEIL`; the test with its control;
   HAT and CYMBAL by the owner's ear (R-B1, R-B2).
4. A kill counter in the guard's spare words; `dcrush` asserts 0 at K2 SAFE (D-B4).
5. Release note and manual: "JUNCTION, SILT and FASCIA no longer run the DSP over"; beside GUARD OFF, that the
   deadline ends voices for the note; "a retriggered drum clicks far less", unless item 3 is taken (D-C1, R-B1).
6. `sstress`: 0.8 P down to the deadline plus its slack (X-C2).
7. The ledger's v0.50 row, with `DEADLINE` on and off; EXPECT counted again (T-C1); the image's room (T-C2).
8. `TAKEN-v0.50.md`: the seven deferrals of X-C1, each to a named release.

## 7. Not checked

- Anything on the SHARC: no runner, no selache, no stock firmware. Every statement about the DSP program is from
  its generator's source.
- The ColdFire side (unchanged but for the version), the screens, saved data: not opened.
- `pass1_fast` line by line against `pass1`: read once for its register use, not operand by operand; its proof
  is `test_fascia_program` and the runner, neither run here.
- FASCIA's `zl` against what leaves the voice after the saturation walk (D-B1, 3).
- Whether the track's chain clips above 1.0 (R-B2).
- The bench's feedback after 2026-12-05: the bench is not reachable from a scheduled run. The task needs
  `De-Pattern/DN2-Rift-bench` granted to it.
- The stock firmware's own way of bounding its voices (section 4).
