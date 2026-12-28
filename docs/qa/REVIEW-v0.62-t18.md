# Release review: v0.62-t18 (`rc/v0.62-t18`, `3cf235f6`; second pass at `94693113`; third pass at `d2a8e8bd`)

Reviewer's pass of 2026-12-27, before the gate. Advisory: the build session decides every item.

**How it was done: by reading, with one small sum. In two parts: the diff first (`b5292866`), then STRATA's diff, the loader and the corrections below.** No message from the build session reached this run, so the
rc was taken by the task's rule: the newest `rc/*` with no review (`rc/v0.62-t18`, `3cf235f6`). The last released
tag `v0.62-t17` is a release commit on `main`; the diff read is `rc/v0.62-t17` (`3062d49b`) `..` `3cf235f6`,
44 commits, 45 files outside the generated objects and the site. This session has no stock firmware, no emulator,
no selas, and not the bench repository (the users' reports were read from QA's assessment of 2026-12-27, by id).
The three new unit test files were started and do not collect here (`test_guard_chord_wait.py` wants a file kept
beside the repo). **No gate step, no runner scene, no unit test ran. Every figure below is quoted from the tree
with its place, except the byte counts under "Time and memory" (counted here from `sharc_code.json`) and B5's
table (`docs/qa/data/t18_ero_slew_rise.py`, a sketch of the model's rule on one partial, not the model).**

**The build session's message reached this run after both parts were pushed.** It names the same rc and commit, and
as the last release's source `b25b5fe9`, which is 15 commits after `rc/v0.62-t17`. So the diff read holds all of
this release (29 commits) and 15 that 0.62-t17 already shipped. Nothing of t18 is outside what was read. **Already
on testers' units since 0.62-t17, not new here: B3 (`fx_scan`), C1 (`new_note`), STRATA's whole-number phases,
`SMP_TWICE`, `rectrig.c`'s one-shot, the memory map's code check.** Their findings stand as findings on the
released build. New in t18: `chrest.asm`, `chain_expect`, `CLEAR_WAIT`, `CHANGE_LINE`, `ERO_SLEW`, `order_live`,
the reset figure (B1, B2, B4, B5, C2 to C4).

**Corrected in the second part:** the first push said nothing on the screen shows a sample still loading. That was
wrong: the SRC page says `LOADING n%` in the wave's place (`smp_page.c:1310-1350`). B4 is rewritten and is grade C.

Read whole: the diffs of `guard.py`, `fascia/program.py`, `sampler/program.py`, `silt/live.py`, `silt/program.py`,
`dsp.py`, `fxrest.py`, `link.c`, `pools.c`, `rectrig.c`, `smp_page.c`, `ship_gate.py`, `gate_sharc.py`,
`gate_hwrules.py`, `sharc_memmap.py`, `gen_waverider_sharc.py`; `gen_chrest_asm.py` whole; `guard.last_sample`,
`keep_last` and its caller; `perc.program.mnm_ages` (the keys); `link.c`'s `load_order`; `step_chrest` and
`mswitch`'s new check in the runner; `TAKEN-v0.62-t18.md`; in the second part `strata/live.py` and `strata/program.py`'s diffs, `link.c`'s
`next_range`, `range_held` and `smp_load`, and `smp_page.c`'s wave label. Not read: `stock_prof.py`, `chrest_proof.py`, `emu_pools.py`'s 7b,
`emu_settings.py`, the generated objects, the unit tests' bodies.

## Third pass: the rc moved again (`94693113` .. `d2a8e8bd`, three commits), 2026-12-28

The task fired again; no message reached this run. The reading taken, as the second pass's: `rc/v0.62-t18` has a review, but of
`94693113`, and three commits came after it: `6add5cdf` (SILT's clearing, the pool's refused read), `e6749c8d` (the STRATA stop of
0.62-t17) and `d2a8e8bd` (the RECORDER's own settings). **This section reviews those three and nothing else.** By reading, with two
small runs of my own that need no emulator and no stock file: a count of every immediate shift in the DSP objects of six commits
(`docs/qa/data/t18_shift_census.py`), and `fix_shift_imm` run on ten instructions. No gate step, runner scene or unit test ran. The
bench repository is not in this session: the users' reports are from QA's assessment of 2026-12-27 and `TAKEN-v0.62-t18.md`, by id.

### Headline

**Nothing here could harm a unit. The released 0.62-t17 stops all sound at a STRATA note until a power cycle; the cause the build
session names is in the file, and it is gone from this rc: I counted it.** 0.62-t17's objects hold exactly one shift to the right
beside a memory move with its count's upper bits 0 (`fascia.json` offset `0x1bd8a`, `83be 8180 f898`); `94693113`, which this
review passed twice by reading, still held it (`0x1bf5e`); `d2a8e8bd` holds none of that form at all, and all 694 of its shifts to
the right carry the sign. **Two things remain open, and both are the owner's to know: the cause is inferred from the file and no
unit has confirmed it, and the gate could not see it and still cannot see the next one of its kind (E2).** This review did not
see it either, in two passes over STRATA's diff: a reading of source cannot, and that is E2's point.

### E1 (B on the released build; the fix read and counted: right). The STRATA stop

Counted here, per commit, the objects under `csrc/waverider/sharc/` (`reader.json`'s four old ones apart, E4):

| commit | shifts right, plain, sign set | shifts right beside a move, sign missing | shifts left beside a move |
|---|---|---|---|
| `rc/v0.61` | 412 | 0 | 0 |
| `rc/v0.62-t15` | 622 | 0 | 0 |
| `rc/v0.62-t16` | 687 | 0 | 1 |
| `b25b5fe9` (0.62-t17, released) | 691 | **1** (`fascia`, `0x1bd8a`) | 1 |
| `94693113` (the second pass's) | 693 | **1** (`fascia`, `0x1bf5e`) | 1 |
| `d2a8e8bd` (this rc) | 694 | 0 | 1 |

- So `TAKEN`'s "one instance in all our objects; none in t13, t15 or t16" holds for t15, t16 and t17 (t13 not counted here).
- **The bytes checked are the bytes placed:** all 17 objects of `sharc_code.json` that have a file under
  `csrc/waverider/sharc/` are byte for byte that file (compared here). Its nine six-byte stubs (seven jumps, `I5 = 0x2dee04`,
  `MODIFY(I7, -16)`) have no file there, so `check_widths` never reads them; none is a shift. The jump lists `fxrest_jumps` and
  `chrest_jumps` were not looked at.
- **The one of the family that stays:** `smp.json` offset `0x5688`, `83be 0500 10d1`, a shift left by 16 beside a read. It has
  been in every build since 0.62-t16 and the sample machines have played on units since, so it is proven by use. Not by stock:
  **does stock's code hold a shift left beside a memory move with those four bits 0? Answered after the message came, below:
  yes, three in the stock code read.**
- **What is not known.** The tester's unit stopped; the file holds an instruction of the kind that stopped units before
  (`waverider-dsp-compare.md` section 11). Nobody has run the repaired file on a unit, and nobody has shown that the unit stops
  *at that instruction*. Because the pair is no longer made at all, t18 does not depend on the repair being right; it depends on
  this having been the only cause. **So the first test of 0.62-t18 on a unit, before anything else: a STRATA note, held a few
  seconds, then a chord.** If it stops again the cause is elsewhere in `INT_PHASE`, and `strata.live`'s switch for it is the
  way back. The post should tell every 0.62-t17 user to move on, with or without STRATA in the project.
- A player on 0.62-t17 until then: the first STRATA note ends all sound; power off and on. Whether SAVE PROJECT still works with
  the DSP stopped was not tried by anyone I can find; the known-issue line on `main` should say to save first if it does.

### E2 (B, the gate). This is the second illegal instruction the emulator ran; the new check covers one field of one type

Section 11 was the plain shift; this is the same field one type over. Both times every part passed, because the emulator does not
read bits the chip does. `check_widths.short_count` now holds that field in both types. Nothing holds any other field, and since
0.62-t16 an optimizer writes instruction forms no person chose (this pair was its first of the kind). The questions:

- **Which other bits does the emulator's decoder not read?** Nobody has the list. Until there is one, "every part passed" means
  "on a chip that forgives what this one does not".
- **Proposed, as a gate step with its control (2 to 4 hours of the build session; it needs the emulator's decoder and the stock
  image, so not done here):** for every instruction of ours, the bits the decoder did not use must be what stock has in some
  instruction of the same type and form. Stock's DSP code is the only body of instructions known to run on this chip. Controls:
  0.62-t17's instruction and section 11's must both fail it. A cheaper first half, an hour: decode each instruction, encode it
  again from what was decoded, and list every bit that does not come back; that list is the answer to the first question.
- **And for the optimizer:** each kind of pair it may make (a compute beside a move, by type) listed once, each with stock's
  example beside it, and `pair()` refusing any kind not on the list. Today it refuses the one kind that failed.

### E3 (C). The repair is narrower than the check, and its new half has nothing to run on

`fix_shift_imm` run here on ten instructions (the function's text from this rc, nothing else):

| instruction | in | out |
|---|---|---|
| LSHIFT by -8 beside a store (0.62-t17's) | `83be8180f898` | `83bef980f898` repaired |
| stock's form with the bits cleared | `8b7e0400f8c4` | `8b7e7c00f8c4` repaired, stock's own bytes |
| ASHIFT by -8 beside a store | `83be8181f898` | unchanged |
| OR LSHIFT, OR ASHIFT by -8 beside a store | `83be8188f898`, `83be8189f898` | unchanged |
| plain ASHIFT by -16 | `023e0001f00b` | unchanged |
| plain LSHIFT by -16 under a condition | `021e0000f00b` | unchanged |

`short_count` takes all four shift codes and any condition, so each unrepaired one **fails the gate rather than reaching a unit**:
the right way round. But the count above shows no ASHIFT, no OR form and no conditional shift by an immediate in any object, and,
since `pair()` now refuses it, **no instruction in the tree goes through the repair's new branch.** It is code with no caller's
case and no test (`test/` names neither `fix_shift_imm` nor `short_count`). A unit test of the table above costs nothing and needs
no emulator; and the repair should cover what the check covers, or say in its text that the rest is the check's to refuse.

### E4 (C). `check_widths`: an exemption by name, and one control for four cases

- `reader.json` is skipped by its name; its four shifts are the only ones in the tree with the sign missing (counted). No build
  places it (it is not in `sharc_code.json`: confirmed), but `sharc_waverider_render.py` and `sharc_waverider_voice.py` still read
  it. Assemble it again through the repair, or remove it; a named exemption is how a check comes to see less.
- The control is one instruction, the type 6a LSHIFT. The plain form, ASHIFT and the two OR forms are judged by the same lines but
  have no control of their own; section 11's `023e 0000 f00b` is the natural second one.
- Instructions that are not six bytes are passed over. Has SHARC+ a short form of a shift by an immediate? Not known here.

### E5 (B to ask). `dtail`'s rule was loosened in the commit that fixes the stop

`sharc_waverider_m5.py:10645`: a drum just struck may now miss two turns where it could miss one, for every type and every case,
because one case (seven drums at once at K 6.5) moved when JUNCTION's write-back got cheaper: the TOM, given up at block 9 before,
now misses blocks 4-5 and 8 and plays on. For the player that is better (a note kept). For the gate it is a rule widened to fit
the build, in a commit about something else, with no render: the charter's "nothing was widened or loosened". **Three of the
TOM's first nine blocks are silent or faded, about 2 ms of its first 6 ms: its attack. Nobody has listened to it.** Narrow the
allowance to the case that needs it (that scene, the TOM), or keep it and send the owner the two renders (0.62-t17's TOM given
up, this one's) for his ear.

### E6 (C). SILT: 768 words a block while a note waits (`6add5cdf`)

Read: `silt/live.py:249-255` and `:331`, `silt/program.py:945-964`. The program takes the smaller of the step and what is left,
writes `clear_at` and then loops on a count that is never 0 (called only under `LINE_WORDS`; `loop_r` asserts it in the model's
run); `wait` is tested as a whole number. The first fix's `wait == 2` state is gone and nothing else reads it. Right as read.

- **The figure the step was sized by (18,464 of 20,833) is on `dlall`'s clock, the one that counts SILT's memory time, not the
  instruction clock that reads about half for this machine (the auditor's F154).** That is the right clock to size it on. It is
  still a model's figure; the firmware's own line is 26,041, so there are 7,577 cycles between this block and a cut note if the
  model is low. The owner's FUNC line with a SILT ringing is what settles it, and it is still owed.
- From the player's seat: the first SILT note after power-on or after another machine used the slot comes 16 blocks late (about
  11 ms; 24 blocks, 16 ms, in 0.62-t17). Nothing shows it and nothing needs to.

### E7 (C). The pool's refused read (`link.c:1450-1465`, P1 taken)

Right as read: nine tries over two seconds, then the load stops and the SRC page says NOT LOADED for what did not come in
(`smp_page.c:1310`: `loading` is false at state 0), so the failure has a sign. Two small things: `l_rd_tries` is cleared by a
good read and by `smp_load` only, so when a range is dropped mid-wait (`!range_held()`, `:1545`) the next range starts with the
tries already spent; and after the ninth refusal nothing asks again until a power cycle or a project change, where the link's own
retry (`l_retries_left`) would. `emu_pools` 7c has its control (refused for good: nine, state 0).

### E8 (C, two to ask). The RECORDER's own settings (`d2a8e8bd`)

Read: `rec.c:719-753`, `:849-859`, `rectrig.c:159-172`, `:989-998`, `emu_flexcore.py:404-459`. Sequenced recorder trigs read the
track's own words (`fx_get`), not these four, so putting the RECORDER's back does not change a FLEX track's takes. Right as read.

- **The comment says the four come back "from the poll and before a command goes" (`rec.c:721`). Only the poll calls
  `rec_own_back` (`:859`).** A YES handled before the next poll after leaving a FLEX track would send FLEX's SRC, CHAN, R.LEN and
  GAIN. One frame wide; either call it at the top of `send()` or correct the comment. The gate's case polls first, so it cannot
  see this.
- **To ask:** `bn_active()` is false whenever `rec_phase` is not 0, also on a FLEX track. Does FLEX REC ever leave phase 0 while it
  is up (a take being saved, its name)? If so the four flip to the RECORDER's and back, and the meter's monitor is sent again
  twice with another source between. Not followed here.
- `rt_quantised()` is now 0 unless FLEX REC is up, and FLEX's YES goes by `rt_flex_req`: is the quantised branch of `send()`
  (`rec.c:327-335`) still reachable at all? If not it is dead code with a command builder in it.
- PLEN with no master length: the test writes `PAT_LENGTH` 1 itself. `docs/jump.md:110` has "1 or less is INF" from stock, so the
  value is not the test's invention; `master_len()` already read it so.
- The RECORDER's four are not saved with a project (no reader outside `rec.c`, `rectrig.c`, `smp_page.c`), so a project change
  while FLEX REC is up cannot bring back a stale set.

### The gate, for these three

- `e6749c8d` brought its check in the same commit, with a control that fails (the charter's rule): kept. It also changed
  `asmopt.py`, so `smp.asm`'s header moved and every DSP part runs again: right.
- **Loosened: `dtail` (E5).** `jstrike`'s CYMBAL figure moved 19,000 -> 18,000 against a strike of 12,827 x 1.28 = 16,419: tighter,
  fine.
- `flexcore` and `pools` 7c each state a control. Neither was run here.

### Time and memory, these three

Counted from `sharc_code.json`: `fascia` 127,400 -> 127,318 bytes (-82), the others unchanged. No cycle measured by the review.
Quoted: SILT's waiting block 18,439 to 18,464 (`TAKEN`); CYMBAL's strike 12,827 (`e6749c8d`).

### What nobody asked, in this pass

**The subsystem taken, by where the trouble was reported: the way from the assembler to the chip** (E1 to E4). Next in turn stays
as the second pass left it.

- **Does stock already have this?** Yes, and it is the whole of the cure: stock's code is the reference for every encoding, and
  both repairs were made by copying what stock writes. Nothing yet compares ours with stock's as a rule (E2).
- **Measured or assumed?** That the chip stops on this instruction: assumed from section 11, by likeness. That the repaired form
  runs: stock's own bytes. That nothing else of the kind is in the build: unknown.
- **What fails with no sign?** This one had the loudest sign there is, and the gate none. The gate's "identical on the emulator"
  says nothing about bits the emulator does not read.
- **Never tested because the session that built it wrote its test:** the repair's new branch (E3); `dtail`'s new allowance (E5).
- **A simpler way?** Yes, here: not making the pair (`pair()`) is simpler than repairing it, and is what protects t18.
- **The first five minutes** of 0.62-t17 for anyone who picks STRATA: one note and silence. The regression check every tester is
  asked to run (`FIRMWARE.md`, step 3) plays stock machines only. **One note on each RIFT machine belongs in it.**

**The users' reports and their causes, these three commits:**

| report | cause |
|---|---|
| STRATA stops all sound on 0.62-t17 (a tester, 2026-12-27) | named: the shift at `fascia` `0x1bd8a` (E1). **Not confirmed on a unit.** |
| the RECORDER on a normal track waits and a second YES cancels (the owner's unit) | named: FLEX REC's Q.REC left in the RECORDER's words (`d2a8e8bd`). His unit confirms or not. |
| a sample does not trigger for a while | one possible cause closed (P1, `6add5cdf`); **unexplained** until a tester meets it or not on t18. |
| Q-R-47 (c), EROD's clicks | named in the second pass (D1); the cure deferred. |
| Q-R-48, a heavy STRATA note crackles but its recording does not | **unexplained**; the FUNC photo is owed. |

### Optimizations

None made, none proposed in this pass.

### For the build session, these three

1. The test list of 0.62-t18: a STRATA note first (E1). The post: every t17 user moves on.
2. Search stock for a shift left beside a memory move with the four bits 0 (E1), one line in `TAKEN`.
3. A unit test of `fix_shift_imm` and `short_count` from E3's table; the repair to cover ASHIFT and the OR forms, or say it does not.
4. `reader.json`: assemble again or remove; a second control for the plain form (E4).
5. `dtail`: narrow the allowance or send the two TOM renders (E5).
6. `rec.c:721`: the call or the comment (E8). `l_rd_tries` cleared where a range is dropped (E7).
7. The stock-forms step (E2): deferred to a named build, not dropped.
8. One note on each RIFT machine in `FIRMWARE.md`'s regression check.

### Not checked, in this pass

No emulator, no stock file, no selas, no bench: no gate step, runner scene or unit test was run, and no cycle measured. Not read:
the generated `fascia.asm` (its diff is 15,000 lines), `emu_pools.py` and `emu_flexcore.py` beyond the new cases, the unit
tests' bodies beyond the diff. Not known: whether the chip stops at the instruction named; whether a stopped DSP leaves SAVE
PROJECT working; any encoding field other than a shift's count. `rc/v0.62-t13` was not counted.

### Added after the build session's message: "is any other instruction form in our objects encoded otherwise than stock encodes it?"

The message reached this run after the section above was pushed. It names the same rc and commit, and `e6749c8d` and `d2a8e8bd`
as the scope (both are reviewed above, `6add5cdf` with them), and asks the question of E2. **The short answer: none found, and
that is not a "no". This session has stock's file (the project's own copy, never copied into the repository) but no decoder, and
the question in general needs one. What follows is what could be counted without it** (`docs/qa/data/t18_stock_forms.py STOCK REV`).
Stock here is the two code regions of section 7 with a hundred call sites or more (125,056 and 105,016 bytes), read at every parcel
offset. `waverider-dsp-compare.md` counts 368 shifts to the right in stock and this count finds 231, so **this is about two thirds
of stock's code, not all of it.**

**1. Shifts by an immediate, ours against stock's (unconditional ones; the count's sign, and the four bits above the count):**

| form | stock, count 0 or more | stock, count negative | ours at `d2a8e8bd` |
|---|---|---|---|
| plain | 109, all `0000` | 231, all `1111` | 923 `0000`, 694 `1111`: as stock |
| beside a memory move | 3, all `0000` (`8ffe 8600 0810`, `8ffe 8780 0811`, `81be 0000 0722`) | **1**, `1111` (`8b7e 7c00 f8c4`) | 1 `0000` (`smp` `0x5688`): as stock; none negative |

- **This answers E1's open question: stock does hold a shift left beside a move with the four bits 0.** `smp`'s one stands as stock's.
- **The repaired form of 0.62-t17's instruction has one witness in the stock code read here**, the instruction `e6749c8d` quotes.
  One is thin; that this rc makes no such instruction is what matters (E1).
- 0.62-t17's own form (negative, beside a move, `0000`) is nowhere in the stock code read.

**2. Our 48-bit instructions that carry a 32-bit or 24-bit immediate (first byte `0f`, `10`, `11`: 7,372 instructions; `06`, `07`:
3,955), the immediate masked, the rest compared with stock bit for bit.** 87 of 96 distinct heads are in stock exactly. Nine are not:

| head | instructions | where | what it is, as far as read here |
|---|---|---|---|
| `06 02 00`, `06 04 00`, `06 22 00` | 304, 252, 335 | every engine object | a jump to an address under a condition (the condition field 1, 2 and 17) |
| `10 33`, `10 35`, `11 33`, `11 35` | 1 each | `smear` | a register (code `33`, `35`) to and from a fixed address |
| `11 34` | 1 | `route` | the same, register code `34` |
| `10 73` | 2 | `mverb`, `pvmix` | the same, register code `73` |

  Each differs from stock only in a field that selects a condition or a register, not in a spare bit: stock (the part read) simply
  never jumps to a fixed address under those three conditions, and never moves those four registers that way. **The 891 jumps run
  on every note of every engine and have for many releases, so use on units proves them. The seven register moves are the ones to
  look at:** are they on a path every unit runs (SMEAR's entry, the routes, the reverb's), and since which release? I could not
  decode them. One line each from digikit's decoder settles it.

**3. Byte for byte:** of our 20,513 distinct instructions, 361 of 1,015 16-bit ones, 623 of 6,644 32-bit ones and 143 of 12,854
48-bit ones are in the stock code read exactly as they stand (6,407 of 40,636 instructions as placed). The rest differ at least
in a register, an address or a constant, which says nothing either way.

**4. What was tried and failed its own controls, so its silence counts for nothing.** For every instruction of ours: is there a
pair of bits whose two values stock never holds together, among stock's windows of the same length and first byte? It flagged
27 instructions of `fascia` in 7 groups (first bytes `55`, `53`, `a3`, `a5`) and **none of our 22,392 16-bit and 32-bit
instructions. But it did not flag 0.62-t17's instruction or section 11's**: the rule that was broken ties a sign bit to four
others only under one shift code, which a pair of bits cannot say, and misaligned windows of stock fill in what real code never
has. With a finer class (the first byte and bits 22..16) section 11's was found and 0.62-t17's had five stock windows to compare
with, and a third of our instructions were flagged for their constants. **So without a decoder that knows the fields, the general
question cannot be answered, in either direction.** The 27 are forms stock's code (the part read) does not have; that is not the
same as wrong, and I cannot say what they are.

**So, for the build session:** E2's step stands as proposed and this is its argument. With digikit's decoder each instruction can
be reduced to its type and the bits its fields do not cover, and those compared with stock's of the same type: an hour for the
first half (decode, encode again, list every bit that does not come back). Until then: shifts are as stock's (counted); the
immediate-carrying 48-bit forms are as stock's but for nine heads above, which differ in a condition or a register; everything
else is **not checked**, the 16-bit and 32-bit instructions above all, where no test here had a working control.

## Second pass: the rc moved (`3cf235f6` .. `94693113`, nine commits), 2026-12-27 evening

The task fired again as `rc/v0.62-t18` reached `94693113`. No message reached this run either; the reading taken: the
rc has a review, but of `3cf235f6`, and nine commits came after it (what the first pass asked for, the sample tracks'
half of F11, SILT's clearing, two JUNCTION optimizations). **This section reviews those nine and nothing else. The
first pass below stands as it was, with the build session's decisions in `TAKEN-v0.62-t18.md`.**

**The build session's message reached this run after both commits of this pass were pushed.** It names the same rc and
commit, the last released tag `v0.62-t17`, and asks for the difference only: the first pass's items as taken, SILT's
clearing step, JUNCTION's `BACK_LEAN` and `COPY_TWO`, the sample tracks' half of `CHANGE_LINE`. That is what was read
(D1 to D5); P1, the loader, is beyond what it asked and is the charter's second part.

**How: by reading, and one measurement on STRATA's model (D1), run here.** As before: no stock file, no emulator, no
selas, no bench repository; the unit tests do not collect (they want files kept beside the repo), so
`test_back_lean` and SILT's changed tests were read, not run. Every cycle figure is quoted from the tree.

Read whole: the nine commits' diffs of `guard.py` (`sample_keep`, `sample_hand`), `sampler/program.py`,
`silt/live.py`, `silt/program.py`, `strata/live.py`, `strata/program.py`, `junction/program.py`, `dsp.py`,
`fxrest.py`, `pools.c`, `link.c`, the memory map's two files, the runner's `mswitch`, `emu_pools.py` 16c, the two
test files; around them `sampler.program.voice` to its `silence`, `guard.last_sample`, `change_take`, `change_line`,
JUNCTION's `block` and every write to the words `BACK_LEAN` leaves out, STRATA's uses of `rel`. Not read: the
generated objects, `waverider_code.json`.

### Headline

**Nothing read could damage a unit.** No bootstrap, updater or flash path is touched; `pools.c` still only reads; the
sixteen new words (`CHANGE_SMP`) lie in `fxrest.asm`'s zeroed room and the build refuses a code that comes within
64 bytes of them (`dsp.l2_spans`).

**One thing a player would meet (D1, measured): EROD's clicks are cured only after a partial's attack.** The first
pass's B5 was taken by leaving every attack alone. Right for the onset. But STRATA's attack is up to 3 s
(`0.002 + 3 BRTH^2`), and through all of it the fragments switch in one block as in 0.62-t17. At the default BRTH (8,
14 ms) nobody will notice. On a swell (BRTH 64: 0.76 s; BRTH 100: 1.9 s) the clicks are as loud as they were, then
drop 9 dB when the swell is over. A tester who reported the clicks on a pad will report them again.

The rest of the nine was read and found right; what is asked is tests and one line each.

### D1 (B). STRATA: with EROD up, a slow attack clicks all the way through, as 0.62-t17

`src/dnfw/strata/live.py:307` (`slew[j] = te > atk`); `src/dnfw/strata/program.py:938`.

Measured on the model, `docs/qa/data/t18_ero_attack_clicks.py` (its output beside it): the output's energy above
6 kHz, where a level switched within one block lands, against the same note with no slew at all (0.62-t17's rule).
Note 60, velocity 110, the default panel but for EROD and BRTH. Control: the same output 2 dB down reads -2.00.

| EROD | BRTH (attack) | in the attack: the rc | after the attack: the rc | in the attack: a slew from the switch until the level arrives (a sketch) |
|---|---|---|---|---|
| 110 | 8 (14 ms) | 0.0 dB | -9.1 dB | 0.0 dB (too short to hold a switch) |
| 110 | 64 (0.76 s) | **0.0 dB** | -9.2 dB | -15.1 dB |
| 60 | 64 (0.76 s) | **0.0 dB** | -1.7 dB | -6.6 dB |
| 110 | 100 (1.86 s) | **0.0 dB** | not rendered | -15.4 dB |

- 0.0 dB is by the rule itself: before the attack's end no partial may slew, so the rc's samples there are
  0.62-t17's. With SPRD up, each partial's attack
  starts later (`te = t - birth * sprd`), so the stretch with no cure is longer than BRTH alone says.
- The sketch (third column): a partial may slew from the block its erosion's verdict changes until its step is
  under `ERO_LIM`, or past its attack as now. It needs one word a partial (the verdict of the block before, and the
  flag). In it the first 2 ms of a BRTH 0 note at EROD 1 are still 0.62-t17's to the bit, and the level in the
  attack is within 0.06 dB. It is a sketch in the model only: no DSP code, no likeness by the charter's method, so
  **not committed as a change**. It also says the rc's rule after the attack lets go too early: -9 dB there against
  -15 with the slew held until the level arrives.
- EROD 60 after the attack reads -1.7 dB by this measure; `TAKEN` says 5 dB. Another measure or another patch; the
  build session's is the one to keep, with its patch named.
- **Asked: either the slew tied to the switch and not to the attack (the sketch, or better), or one line in the
  post: "EROD's clicks are lower on held notes; on a slow BRTH they remain during the swell".**
- No unit test holds what B5 was taken for. **Asked: a test that a BRTH 0 note at EROD 1 equals EROD 0's rule in
  its attack** (here: true for the first 96 samples), so the next change to the slew cannot soften the onset again.

Read and found right: `rel` is zeroed for every partial in the target pass and written again in `ramps` before any
sample reads it (`program.py:940`, `:767`, `:956`); the DSP's flag (`rel > 0`) is the model's `slew[j]`; `nz` is
the model's `j > 0`.

### D2 (C, one B to ask). F11, the sample tracks' half (`sample_keep`, `sample_hand`)

`src/dnfw/perc/guard.py:2259-2308`; `src/dnfw/sampler/program.py:3647`, `:3672`; `fxrest.CHANGE_SMP`.

Read and found right:

- **Nothing stale is handed over.** A sample slot whose voice is off writes 32 zeros (`voice` to `silence`), so its
  kept word is 0 on every block it does not sound; a voice left out leaves its faded block. The hand writes `AT` as
  the block before, so a hand nobody takes is ignored a block later (`last_sample`'s `AT + 1`), and it is given once.
- The sixteen words start as zeros (the room's padding in `l2_spans`) and are in the memory map for `smp` alone.
- `mswitch` now checks the sum on five pairs with a control that empties the word. A strong scene; it took the
  first pass's B1.

Asked:

- **B: which changes are still not covered, in one place.** By reading: (1) stock to RIFT (known, in `TAKEN`);
  (2) F151, stock's last block heard again (known, deferred); (3) **SMEAR to a synth machine**: `sample_keep` stores
  0 for it and counts on SMEAR's own stage having left `LASTS` and `AT` for `change_take`. No scene changes a
  sounding SMEAR track to FASCIA. (4) FLEX (17) to a synth machine: read after the first push of this pass, its type is among the walk's own
  (`SM.ENGINED`, `sampler/program.py:3575`), so its slot passes `sample_keep` as ONESHOT's does; no scene. (5) a synth or stock machine **to** a sample machine: the line is the synth walk's; does the sample
  walk's block for that slot, written earlier in the frame, stay under it or is it the walk's order that makes it
  right? `mswitch` has no pair ending on ONESHOT. **Asked: (3) and (5) as pairs in `mswitch`, or their names in the
  post's "can still tick" line.**
- **The order of the two walks is the whole mechanism** (the sample walk hands over, the synth walk takes, in one
  frame). The memory map's note says so; nothing asserts it. If a frame ever runs the synth walk first, the hand is
  a block late and `AT` is then wrong by one, so the line is silently dropped: safe, and no scene would say why the
  click is back. **Asked: one assert where the chain is built, or the control's twin (the hand on the block after
  gives no line) named as such.**
- **Its time, counted from the code, not measured:** `sample_hand` runs for every slot that is not a sample
  machine on every block (seven instructions to find a 0), `sample_keep` fourteen for every sample slot: about 110
  to 220 instructions a block for all sixteen, paid always, for something that happens when a machine is changed.
  The walk knows no "type of the block before" for the slot; if it did, both would run on the change's block only.
  Small; said because this release counts hundreds of cycles elsewhere.
- **`fxrest.asm` has 14 bytes left**: 626 of a room that is now 768 - 64 (the words) - 64 (the pad) = 640. The
  build refuses the next growth, so no risk; the next fix in `fxrest.asm` will meet it. One line in `dsp.py` would
  save the surprise.
- The path `nrdy` (the link's tables not in) goes to `other` and so through `sample_hand` for a slot that still is
  a sample machine. A word kept before the tables were sent again would be handed to `LASTS`. It expires in one
  block and the synth walk does not own that slot. Nothing; said so it is not found again.

### D3 (C). SILT: one clearing step on the note's own block

`src/dnfw/silt/live.py:260-337`; `src/dnfw/silt/program.py:904-915`. Found by the build's own `dlall` before the
gate: that is the gate's parts doing their work, and the limit was kept, not moved.

Read: `wait` is 1 at the note (`program.py:759`), 2 from the first clearing block on; the model's `waited` is the
same rule; a second note during the wait sets 1 again in both. Found right. `waited` exists only once a note has
waited; it is read only then.

- **The other-material path gives a block away.** There the note's own block is the fade's block (a full render,
  no clearing step). The block after it is the first clearing block, `wait` is still 1, and it takes one step, not
  two, though the note's work was done a block earlier. 0.67 ms on a wait of 13 blocks: nothing to hear; the test
  now asserts 13 where 12 was possible. Said for the next reader of `more()`.
- **Measured or assumed:** 14,382 is the note's own block. From the two figures in `TAKEN`, one clearing step is
  about 8,200 cycles, so a waiting block with two steps is about 16,400 before anything else it does. `IDLE_SKIP` is
  off for SILT so that a waiting note strikes "with the knobs then". **Asked: `dlall`'s figure for the dearest
  waiting block after the note's own, with a knob moving on it (an LFO), against the same 20,833.** If `dlall`
  already holds every block of the wait to it, one line in `TAKEN` saying so closes this.
- A slot's first SILT note after power-on is still 13 or 14 blocks (9 ms) late, where 0.62-t17 had 24 or 25.

### D4 (C). JUNCTION: `BACK_LEAN` and `COPY_TWO`

`src/dnfw/junction/program.py:48-50`, `:74`, `:531-539`, `:545-600`; `test/test_junction_program.py:412`.

Read, for `BACK_LEAN`'s claim that no word from `ea` on changes without a hit: every write to `ea`, `eb`, `rate`,
`drop`, `damp`, `th`, `tl`, `tr`, `jit`, `diode`, `pj` found in the file (`:1009-1058`, `:1653-1703`,
`:1803-1814`) is in the hit's derivation, reached from `note_on` under `C["trig"]`; none was found in `render`, `tail` or the
deadline (searched by the words' names: a write through a walking pointer would not be found so; for `render`
the test is the proof, with still knobs). The same word decides the copy in and the copy back; the one place that clears it within a
block (`trig_deadline`'s `drop`) is not emitted while `guard.TRIG_KEPT` is on, and would be right if it were (no
hit, nothing derived). CYMBAL 2 keeps its own count as before. Found right by reading.

- **The test holds the knobs still.** `test_back_lean` runs three panels, each constant for its 36 blocks. The
  claim is about knobs too: a knob turned, locked or moved by an LFO while the drum rings must change none of the
  132 words. By reading it does not; the test would not see it if a later change made one live (a DAMP that follows
  the knob, a choke). **Asked: in the test, new random knobs on the blocks with no hit** (the type kept). One line.
- `COPY_TWO` on a CYMBAL 2 voice with an odd count copies one word more, in and back, "still the voice's own":
  true while `_cy_words()` is under `VOICE_WORDS`; an assert beside the other two would hold it.
- `vcopy` now takes R13 as well. Its callers are `active()`'s two; R13 is scratch throughout the file. Nothing
  asserts it, as with `new_note`'s I4 in the first pass; the docstring could say so.
- **The forecast in the post is from before both** (`TAKEN` says so). 14 of 72 against 15 is one note in one run,
  as `SCOREBOARD.md` itself says. The 1,136 cycles a ringing voice a block are fprof's, quoted. Not measured here.

### D5. `pools.c`'s second try (the first pass's B3): right

`fx_read` asks once more at once, and 16c refuses one header and one bank list once each. The pools-off case (16b)
is its control. Not known, as before: how long a device that refuses at power-on stays busy. If longer than one
call, the second try fails as the first; the screen's word is then the same. A tester's "LIST UNREAD" on this
build would be the sign.

### The gate, for these nine

- New behaviour brought its step in the same commit: `mswitch`'s pairs with a control (`2c45f1c5`), 16c
  (`857bf604`), `test_back_lean` with its control, the hit's own block (`09417f7e`).
- SILT's two tests had their figures changed (12 to 13, 13 to 14, 12 to 13) with the rule. That follows the build;
  it is not a loosening, and `dlall`'s limit that caused it was left alone.
- **No step for D1's subject** (the attack with EROD up) and none for a knob moved under `BACK_LEAN`. Asked above.
- Nine commits after the review's base, three engines' DSP changed, one day: every part runs again in the full
  gate in any case. Nothing here says not to.

### Time and memory, these nine

Counted here from `sharc_code.json`, `3cf235f6` to `94693113`: `smp` 24,054 to 24,246 (+192), `fascia` 127,282
to 127,400 (+118), the others unchanged: +310 bytes. Against `rc/v0.62-t17` (`3062d49b`): +1,290 in all. The
image's room under 1 MiB was not counted (no stock file here).

Quoted, not measured: JUNCTION KICK 11,895 to 10,759 cycles a block and HAT 19,129 to 17,993 held
(`junction2-plan.md` 1g, 1h); SILT's note block 14,382 (22,592 with two steps; 14,222 in 0.62-t17).
**No cycle was measured by the review.**

### What nobody asked, in this pass

**Subsystem: the link's loader, the part the first pass left** (`link.c`: `load_poll` whole, `slot_done`, the spans,
`job_start` and the sender's head in `smp_tdm`, `image_read`, the SRC page's label once more). Not read: the DSP's
side of VERIFY, the preview and library polls (`pv_poll`, `lp_poll`), the save path. **Next: saved data and project
changes.**

**P1 (B). One read the +Drive refuses ends the pool's load for that power-on; the link's own faults get three more
tries, the +Drive's get none.** `csrc/sampler/link.c:1576-1579` (and `:1539` for the slices' area):
`image_read(...) != 0` sets `L_IDLE` and returns. No `l_retry_due`, no counter, nothing asked again. From then on
every slot not yet in is silent until the next power-on or project change, and its SRC page says NOT LOADED (the
label's `loading` is false once the state is idle and nothing is owed, `smp_page.c:1310`). Set beside it:

- a chunk the DSP does not confirm is sent seven times, then the whole load again after ten seconds, three times
  (`:1640-1662`);
- the analyser tries a refused read of the same device eight times (`AN_TRIES`, `:2205`, `:2318`, "v0.40: a
  refused read is tried again");
- this release gave DN2 mk2's lists a second try for the same reason (`pools.c fx_read`, the first pass's B3).

So the house rule exists twice and the pool's own load, the longest reader of the +Drive there is (minutes for a
large pool), is the one place without it. Whether the +Drive ever refuses mid-load on a unit is not known here; the
analyser's eight tries say someone met it. It also fits a report this review lists as unexplained: "a sample
does not trigger for a while" would be "does not trigger until the next power-on" in this case, with NOT LOADED on
its SRC page. **Asked: the read tried again as the analyser's is, then `l_retry_due = 1` as a link fault has it; a
counter the FUNC line or the host's status can show; and the tester asked what the SRC page said.** Read, not run.

**Read and found right:** a chunk is checked by two sums against the DSP's VERIFY with its own sequence number, a
wrong sum or a second of silence sends it again; the slot's own sum runs on only over confirmed chunks and is held
against what its list recorded, a slot that fails is not given to the DSP and says NOT LOADED (`slot_done`); a slot
emptied while its frames load is dropped (`range_held`); a blank request mid-chunk makes the chunk's check fail on
purpose so it is sent again (`smp_tdm`, `:466`); the spans forget what a write went over (`image_write`).

**Measured or assumed, the loader:** six periods "for the last packets to land" before each VERIFY and 1,500
periods for the answer are chosen figures; at 64 KB a chunk the six are a few percent of the 0.7 MB/s, so nothing
to win there. The 0.7 itself is the link's (`drive-library-plan.md:13`), not looked at again.

The questions, for the nine commits:

- **Does stock already have this?** Still not written down: what stock does with a sounding voice when its
  machine changes (the first pass asked). F151 is that question from the other side: our line is added over
  whatever stock leaves.
- **Measured or assumed?** `ERO_LIM` and the quarter: chosen, with a likeness measured after the attack only (D1).
  SILT's 20,833: `dlall`'s, measured for the note's block (D3 asks for the others). `BACK_WORDS`: held by a test
  with still knobs (D4).
- **What can never be seen:** a line dropped because the hand came a block late (D2); EROD's clicks coming back on
  a slow BRTH with nothing on the page that ties them to BRTH (D1).
- **Never tested because the builder wrote the test:** `BACK_LEAN` under a moving knob (D4); SMEAR to a synth
  machine, and anything to a sample machine (D2); the attack with EROD up (D1).
- **A simpler way:** the slot's type of the block before, kept once by the sample walk, would let `sample_keep`
  and `sample_hand` run on the change's block only, and would give the synth walk's `changed` the same fact.

The users' reports: as the first pass has them, with three changes. **"A sample after CLEAR and reload does not
trigger for a while":** a second possible cause named (P1), to be told from the first by the SRC page's word
(LOADING against NOT LOADED); still unexplained until a tester says which. **"Click when switching":** now cured from RIFT's
synth machines and the sample machines to anything; open from a stock machine to RIFT's, F151's faint tick, and
D2's unchecked pairs. **Q-R-47 (c)** (EROD's small clicks): lower after the attack, **unchanged in it** (D1).

### For the build session, these nine

1. STRATA: the slew tied to the erosion's switch, or the post's line on slow BRTH (D1). A test for the attack at
   EROD 1 (D1).
2. `mswitch`: SMEAR to FASCIA, and one pair ending on ONESHOT; or both named in the post (D2).
3. An assert, or a named control, for the two walks' order (D2).
4. `test_back_lean`: knobs moved on the blocks with no hit (D4). An assert that `_cy_words()` is under
   `VOICE_WORDS` (D4).
5. `dlall`'s dearest waiting block of SILT's, with a knob moving, in `TAKEN` (D3).
5a. The pool's load: a refused +Drive read tried again, then the load owed again (P1). Small; if it does not fit
   before this gate, the build after.
6. A line in `dsp.py`: `fxrest.asm` has 14 bytes left (D2).
7. After t18: the slot's last type kept by the sample walk; `more()`'s lost block on another material (D3).

### Not checked, in this pass

- Anything by running but D1's script: no gate step, runner scene or unit test.
- The generated objects against their sources; `waverider_code.json`.
- `dsl.loop_par`'s two-word turn (its pipelining was not read; the runner's `junction` scene is its proof).
- FLEX's path through the sample walk; the order in which the two walks are chained.
- The bench: not in this session's reach, so QA's assessment and `feedback/TAKEN-*` were not read again.

# The first pass (`3cf235f6`), as written then

## Headline

**Nothing read could damage a unit.** No bootstrap, updater or flash path is touched. `pools.c` still only reads
DN2 mk2's lists. The reset figure on RIFT SETTINGS is a read of one register. `chrest.asm` patches four stock
instructions; each is checked against stock's bytes before it is written (`dsp.section7`), and the new object is in
the hardware-rules step and the memory map.

**The two faults of the last review's B2 and B3 are gone, by reading.** `AFTER_WAIT` now only raises the steal
count (`MAX`), so a lone held note is "never" again, and the list of "the last chord" that grew without end is
removed: a new note is told by its own key's age (`guard.new_note`).

**What a player would meet, most important first:**

1. **The click on a machine change is cured one way only (B1).** From one of RIFT's synth machines to anything.
   Not from a stock machine to one of RIFT's, and not to or from the sample machines. The post should say which,
   or testers will report the other half as "still clicks".
2. **"0 of 48 notes lost" is a forecast with a condition (B2).** It holds if a unit's own tail falls by the
   22,000 cycles the emulator was given. One seed, one run. Twelve busy tracks still lose 15 of 72.
3. **One refused read in DN2 mk2's lists now turns the project pools off for that power-on (B3).** Right for
   the data; but there is no second try, and the screen says RESTART, which does not cure a sector that stays bad.
4. **With EROD above 0, every STRATA partial's level now moves a quarter of the way a block, the note's own
   attack included (B5).** At the shortest attack a partial reaches 90 % in about 6.7 ms where it took 2.0. That
   is a softer onset from EROD 1 up, and a step between EROD 0 and 1. It may be liked; it was not what the change
   was for, and it needs the owner's ear.
5. **The fix for "a sample does not trigger for a while" only acts while the pool is loading (B4).** If the
   tester's pool was already in, the cause is somewhere else and the bug is as open as before.

## Findings

### B1. `CHANGE_LINE` (F11): what it covers, and what proves it

`src/dnfw/perc/guard.py:2218-2256` (`change_take`, `change_line`); `src/dnfw/fascia/program.py:5918`, `:6133`;
`scripts/sharc_waverider_m5.py:292`, `:10335`.

- **Covered:** a change away from a machine in FASCIA's walk. Every machine there keeps its last sample
  (`keep_last` for SILT and JUNCTION, `mark` for the others under `CLICKLESS`, `guard.py:1886`), so the line has
  something to start from. Read and found right: the last sample is refused when it is not the block before's
  (`AT + 1 != BLOCKS`) or not finite; the slot is back in R9 for `raw_type` (`b4554f64`).
- **Not covered, as `TAKEN` says:** stock to RIFT, and the sample machines both ways (their own walk). A change
  from a RIFT synth to a sample machine still takes the line in FASCIA's walk; whether the sample walk then adds
  to that block or writes over it was not read. **Asked: one line in the post naming the half that is done.**
- **What proves the line.** `mswitch` checks it on one pair: FASCIA to a stock machine (the line within 1e-4 of
  the last sample, the next block stock's alone). The six scenes between two of RIFT's machines read the slot's
  block *before* the line goes on (`run_blocks`, `line_at`), so they prove the new machine's model and say nothing
  of the sum. **Asked: on one of them, the block after the line = the model's block + the line, bit for bit.**
- **One word for sixteen slots.** `CHANGE_FROM` is taken at the change and given back at the walk's `nxt`, in the
  same slot's turn, and cleared only there. Every jump between the two (`fascia/program.py:5918-6133`, listed
  here) goes to `nxt`, to a machine's label that ends in one, or to `other`, which falls into it: right today. A
  branch added later that leaves the turn another way would put one track's line on the next track's block, with
  no scene to see it. **Asked: `change_take` clears the word when it stores 0, and a unit test that every path from
  `changed` reaches `nxt`** (or the word kept per slot).
- **Its time is not asked of the guard.** The line is 128 instructions in its loop, on the block where the new
  machine starts. One change: nothing. A pattern change that changes all sixteen machines: sixteen lines on one
  block, after the voices were admitted. Counted from the code, not measured. Grade C.

### B2. The forecast of lost notes: its condition

`docs/qa/TAKEN-v0.62-t18.md` (the last section); `guard.chain_expect`; `docs/stability/idle-chain.md`.

- "8 busy tracks 0 of 48 (0.62-t17: 7), 8 with two sample tracks 3 of 48, 12 busy tracks 15 of 72": seed 1, 998
  blocks, **"stock's tail set 22,000 less"**, the emulator only. The tree says it itself: a unit gets it if its own
  measure of the tail falls as much. Until a FUNC line from a unit on t18 shows `T` lower than on t17, the figure
  is the emulator's. **Asked: the post asks testers for the FUNC line's `T` on t17 and t18 with the same project,
  and says "fewer lost notes expected", not a number.**
- The last review asked for three ENTRY figures so a move of a few notes is seen against the run-to-run spread
  (t17's B4). This is again one seed.
- **`CHAIN_WAKE` = 1,000 cycles** (`guard.py`): 482 and 420 instructions measured, times 1.28 is about 620 and
  540; the rest is "the memory's time", which is not a measured figure in the comment or in `idle-chain.md`.
  Wrong low, a pattern that wakes all sixteen overdrives and sends is late once by the difference. Wrong high, one
  frame gives up voices it had room for. **Asked: the dearest wake measured on the cost model with memory counted
  (`rcost`'s clock), and the figure set from it.**
- `chain_expect` reads the gains' bits; `chrest.asm` compares them as numbers (`wr_od`) or without the sign
  (`wr_sends`). A gain of -0 is asleep to the one and awake to the other. Only the rise between two frames is
  charged, so it costs at most 1,000 cycles once. Grade C; said so it is not found again.
- The auditor's question 1 (a frame unpacked between our entry and stock's chain) is open in `TAKEN`. If it can
  happen, the allowance is a frame late, as before `chain_expect`. It stays open here: not read.

### B3. DN2 mk2's lists: one refused read, and the project pools are off until the next power-on

`csrc/sampler/pools.c:608-648` (`fx_scan`), `:1036-1041`, `:1134` ("LIST UNREAD: RESTART").

This takes the last review's B5 (a refused read was read as "mk2 has no banks"). The rule is the right one: what
is not known is not free. What follows from it:

- `fx_scan` reads two headers for each of 128 projects, and three bank lists for each project found. **Any one
  `BLK_READ` that fails returns -1 at once: no second try.** The pools are then off for that power-on.
- The player sees "LIST UNREAD: RESTART" (`smp_pl_on` stays 0; what still works with the pools off, loading and
  playing the pool as it is or less, was not read). A read that failed once will pass after the restart. A sector
  that stays bad will not: every power-on ends the same, and it is mk2's list that is unreadable, not RIFT's own.
  The message names no cause and no other way out.
- **Asked:** one more try of a refused read before giving up (stock's own driver's habit is not known here). If
  the device can refuse for being busy at power-on, that is the common case and the second try cures it.
- Not measured: how long 256 reads add to every power-on on a +Drive with no mk2 lists at all.

### B4. `smp_order_live`: it acts only during a load (grade C but for its first point)

`csrc/sampler/link.c:956-978` (`order_live`), `:1287`; `load_order` (`:938-953`); `smp_load` (`:1451-1486`);
`smp_page.c:1310-1350`.

Read and found right: the move keeps every slot once; a sample two tracks share is moved once; `at` cannot pass
the pool's end, and a call with the load over (`l_slot` at `POOL_SLOTS + 1`) does nothing; with the switch at 0
the order is `load_order`'s. A slot not yet in shows `LOADING n%` on its SRC page, so the player can see it.

- **B: the cause holds only if a load was under way.** `order_live` is reached from `next_range`, which has slots
  to send only between `smp_load` and the end of the pool. A pool is in after its bytes over about 0.7 MB/s
  (`docs/drive-library-plan.md:13`): seconds for a small one, minutes for a large one. A track cleared and given
  its sample back after that never meets the loader, and this change does nothing for it. `TAKEN` says the report
  was not reproduced; it does not say this. **Asked: the tester is asked one thing, whether the SRC page showed
  `LOADING` when the note was silent. If not, the report is unexplained and stays in the open list.**
- **Only the track's own SAMP is asked.** A sample a step locks is not "what the tracks ask for" and waits its
  old turn. So does anything on a track whose type is outside 8 to 13: `perc/program.py:314` names the sample
  types as "8..13 and BOUNCE's 17". Whether BOUNCE or SMEAR reads a pool slot that should go first was not read.
  **Asked: say which, in the comment.**
- `LOADING n%` is the whole pool's figure. With the new order the sample on the page comes next whatever n is;
  the figure no longer says how long this one will be. Small.
- The gate's 7b has four samples and one asked for mid-load. Not in it: the sample asked for while its own slot
  is being sent, and two tracks asking in turn.

### B5. STRATA's `ERO_SLEW` slows every level change while EROD is up, the attack too

`src/dnfw/strata/live.py:80-81`, `:323-324`; `src/dnfw/strata/program.py:763-767`.

The change is for EROD's fragments (Q-R-47 c): a partial switched on or off in one block clicked. The rule as
written is wider. `da` is the step toward `target[j]`, and `target[j]` is the partial's whole level: MASS, DENS,
FLOW's bump, the birth and attack (`rise = te * iatk`), the decay, and then the erosion. With EROD above 0, any
step larger than 0.002 / 32 a sample is quartered, for every partial, the first included, which is never eroded.

A sketch of that rule on one partial of level 1 (run here, `docs/qa/data/t18_ero_slew_rise.py`; not the model):

| attack (`0.002 + 3 BRTH^2` s) | blocks to 90 %, EROD 0 | EROD 1 or more |
|---|---|---|
| 2 ms (BRTH 0) | 3 (2.0 ms) | 10 (6.7 ms) |
| 10 ms | 14 (9.3 ms) | 18 (12.0 ms) |
| 50 ms | 68 (45.3 ms) | 71 (47.3 ms) |

For a player: a short STRATA note has a softer front as soon as EROD leaves 0, and FLOW or DENS moved by an LFO
lags by a few blocks. The commit's own measure is the click (10 dB lower at EROD 110) and steady levels (within
0.1 dB); the attack is not in it. The model and the DSP agree with each other (read: `abs(d) > LIM` against the two
compares); that is not the question.

**Asked: the slew only where the erosion changed the target** (a partial whose `u <= thr` differs from the block
before, or simply `j > 0` and past its attack), **or a render of a BRTH 0 note at EROD 0 and EROD 1 for the
owner's ear before the post.** Either is small. Not committed as a change: its likeness cannot be measured here.

Also read, STRATA's whole-number phases (`INT_PHASE`): the model and the DSP take the same truncations (the
phase kept as 24 bits a block, the step as 31 bits); a silent partial's 32 steps are one shift; a block with COHE,
RING or BED up goes back to the float path from a phase in 0 to 1, which `wrap1` takes. Found right, by reading.

### C1. `new_note`: the last chord is now "any slot struck within eight blocks"

`guard.py:2259-2270`; `perc/program.py:278` (`mnm_ages`).

The key's age replaces `LASTBITS`' high half. Read: the keys are written per slot (`keys + 4 * u`), the age above
the slot's four bits, so `new_note`'s index and both of its compares (`< 9 << 4` for new, `< 8 << 4` for the wait)
read what they mean. Three things nobody states:

- `new_note` now clobbers I4 as well as R11 and its scratch. At its three places the code after it loads I4
  again before reading through it (read: `slot_word` after `in_window`; `falls` has stored through I4 before;
  `skipped` sets I5 again). Nothing asserts it; the next edit that reads I4 after a `new_note` will not be told.
- A slot never struck since power-on has age 0 for its first eight blocks and is "a new note". Harmless as read.
- `unrun` eases WHOLE while `GSTRK >= age`. Whether the strike block counts as age 0 or 1 against a count of 1
  decides if a note left out on its own strike block is eased at once. The unit test holds it; it did not run here.

### C2. `MVERB_SAVE_DM`: twelve bytes between two things

`src/dnfw/waverider/dsp.py:379`. The save area moved from `SMEAR_LANE0_L2 - 0x100` to `- 0x80` to make room for
`perc.asm`. 29 words are 116 bytes of 128. Nothing in `dsp.py` asserts that `perc.asm` ends under it or that the
29 words end under the lane; the memory map's step would see a clash only on a scene that saves. **Asked: both as
asserts beside the constant.**

### C3. `chrest.asm`: read, and one question

Read whole (`gen_chrest_asm.py`). `wr_od` goes to stock unless the mix is 0 now and was 0 (and the block is 32
samples); `wr_sends` skips only with three gains and three steps 0; `wr_op` keeps R5-R7, I3 and I5 in six words of
its own frame and takes the output back from memory each sample as stock does. The gate scene compares every word
of fast memory with stock's code after each of 30 blocks, with sounding tracks under an OVER that wakes, and has a
control. That is a strong scene.

**The question:** every sounding track in it is FASCIA, and every block is 32 samples. `wr_op` stands in for a
stock routine with 18 calls a block; are all 18 call sites reached in the scene (a stock FM track sounding, the
filter types, the master chain), or only those a FASCIA track goes through? An entry never taken in the scene is
proved by reading alone. **Asked: the count of distinct callers of `0xb80c39` in stock against those hit in
`chrest`.**

### C4. Smaller

- RIFT SETTINGS with FUNC held shows `R%02x` where the page number was. Nothing on the page says what R is; the
  manual's line for it was not looked for. A tester asked for "the R figure" needs to know it is there.
- `guard.py`'s comment on `AFTER_WAIT` no longer calls it "trial BP" (the last review's B1 asked). Good.
- `link.c`: `order_live` runs before every slot for the whole load, sixteen tracks times the pool. Nothing.

### Read and found right

- `AFTER_WAIT` in `skipped`: `MAX`, after the `SHORT_STAMPS` override, so 2 and 3 are raised to 6 and "never"
  stays; on the window's last block the wait ends (F146).
- `keep_triggers`: `LASTBITS` is this strike block's alone again.
- `twice` in `around` (F143, the last review's B1): the halving is before the stamp and only for `smp`.
- `rectrig.c`: a one-shot is marked spent only if the step still holds one (the last review's P5).
- `fx_scan`'s clamp: `lo < POOL_BYTES` is tested above it, so `POOL_BYTES - lo` cannot wrap.
- SILT's `CLEAR_WAIT`: the model and the DSP both step again only while a note waits and lines are left.
- The gate: `chrest` is in `gate_sharc`'s groups, `gate_hwrules`' ranges and jump sites, `code-fresh`'s order
  (with its assert that no generator is missing) and the memory map; the three new test files are in the unit
  list; `flexpool`'s change is a stale check made to follow the build (eleven counts stay, the twelfth moves), not
  a loosening. The memory map's new rule (a store over our own code fails the step) has its control.

## Time and memory

Counted here, from `sharc_code.json`'s objects, `3062d49b` to `3cf235f6`: `chrest` new, 396 bytes; `fascia`
126,782 to 127,282 (+500); `perc` 10,868 to 10,932 (+64); `smp` 24,034 to 24,054 (+20); the others unchanged;
+980 in all. Against the released source `b25b5fe9`: `chrest` +396, `fascia` 126,932 to 127,282 (+350), `perc`
10,810 to 10,932 (+122), the others unchanged; +868 in all. The image's room under 1 MiB was not counted (no stock file here).

Quoted, not measured: `chrest` 11,100 to 14,500 instructions a block fewer (step 1) and 17,200 to 20,500 (the
one-pole in one loop), `2a3260f0`, `471a2e62`; STRATA's default panel 9,313 to 7,481 (`c396f392`); the worst end
317,508 of the line's 340,667 (`TAKEN`). **No cycle was measured by the review.**

## What nobody asked

**Subsystem taken: the link's loader, the next in turn, in part** (QA's assessment of 2026-12-27 has two STRATA
items, taken under B5 and below; the loader is where this release changed and where the owner's focus is).
**Read: `load_order`, `order_live`, `next_range` whole, `range_held`, `smp_load`, the SRC page's label.** Not
read: the chunk sender and its sums, the retries, the preview's path, the DSP's side of a slot not yet in.
**Next: the rest of the loader, then saved data and project changes.**

From the player's seat:

- **The power-on load.** The whole pool is sent at every power-on at about 0.7 MB/s, and the pool can be 400 MB
  (`sampler/machines.py:143`). By those two figures a full pool is some nine minutes before its last sample
  plays (a sum, not a measurement). The kit's samples go first, and now
  the ones asked for mid-load. `docs/link-research.md:278` puts another route at about 1.15 MB/s. Not a feature:
  a limit that is known, measured, and felt at every power-on. **Proposal, not started: the faster route sized
  (hours) for after the freeze.**
- **Does stock have this?** The Digitone II has no sample pool to compare. The Digitakt II, whose machines
  these are, is not read in this tree for how it brings a project's samples in. Ours play while loading, which
  suits a 400 MB pool and is why the order and the `LOADING` label matter.
- **What can never be seen.** On the SRC page a loading slot is seen. On any other page a silent sample track
  during a load looks like a fault. A pattern played from the grid in the first minute after power-on is the case.
- **The order's two rules are one.** `load_order` and `order_live` do the same thing at two moments; with
  `order_live` run before every slot, `load_order`'s first loop is only its first call. One routine would do
  (`load_order` filling in order, `order_live` moving the kit's up). A cleanup, after t18.
- **`range_held`** (a slot emptied while its frames load): read, right; it reads the directory in the loop for
  every chunk of the recordings' area only, so its cost is nothing.

### The questions, for the diff

- **Does stock already have this?** The click on a machine change: what does stock do with a sounding voice
  when its machine changes, and is that why the change from a stock machine is the open half? Nobody has written
  it down; `mswitch` has stock's output on those blocks and could say.
- **Measured or assumed?** `CHAIN_WAKE` (B2): part measured, part allowed for. `CLEAR_WAIT` 2: chosen by the
  auditor's trial, measured (12 to 13 blocks for 24). `AFTER_WAIT` 6 and `STRIKE_QUIET` 8: as before.
  `CODE_PAD` 64 bytes in the memory map ("the core fetches ahead"): assumed, in the safe direction.
- **The first five minutes:** unchanged, except that a machine picked on MACHINE SEL under a ringing RIFT note
  no longer clicks, and one picked under a stock or sample note still does.
- **What can never be seen:** a sample still loading, from any page but SRC; the project pools off with a word that names no cause (B3);
  a note waiting for SILT's lines (12 blocks, 8 ms, now short enough not to need a sign).
- **Never tested because the builder wrote the test:** the line between two of RIFT's machines (B1); `wr_op`'s
  other callers (C3); the forecast's 22,000 (B2).
- **A simpler way:** `CHANGE_FROM` as sixteen words would need no rule about paths (B1).

### The users' reports and their causes

- **Q-R-48** (a heavy STRATA note crackles played, not in the recorder's take): cause named by the build session
  (the frame ends late; the take is tapped before the outputs). This release makes STRATA's default panel lighter
  and sets time aside for waking overdrives; neither is shown to cure it. **Unconfirmed until a FUNC photo.**
- **Q-R-47 (c)** (EROD's small clicks): `strata.live.ERO_SLEW`, "10 dB lower at EROD 110" by the commit. Lower,
  not gone, and wider than the click (B5). **(a)** the two names that differ between list and knob: text only, not in this diff.
  **(b)** TURB, SETL, MRPH weak, with Q-R-34 and Q-R-35: **unexplained**, the knob check at 0, 64 and 127 not done.
- **Q-R-13** (fades on a full project): the budget's subject; B2's forecast is its measure.
- **"A sample after CLEAR and reload does not trigger for a while":** a cause fixed that holds only during a
  load; otherwise **unexplained** (B4).
- **"Click when switching":** half cured (B1).
- **The v0.48 video** (FASCIA silent on alternate MACHINE SEL picks): **unexplained**, still. `b4554f64` found that
  a changed slot could be read as another machine for a block in the first version of this very change; that is
  the same family of fault, and the scene that found it (`organ`) is worth running on the v0.48 sequence of picks.
- **+DRIVE previews loud, slight distortion on a sample, JUNCTION's hats, Q-R-10, Q-R-14:** not in this diff;
  **unexplained** as far as this pass read.

## Optimizations

None done: nothing could be measured here. Proposed: `CHAIN_WAKE`'s measurement (B2); the loader's faster
route, sized, for after the freeze (above).

## For the build session

1. The post: which half of the click is cured (B1); the lost-note figure as a forecast, and the ask for `T` (B2).
2. `CHANGE_FROM`: a test that every path from `changed` reaches `nxt`, or one word a slot (B1).
3. One RIFT-to-RIFT switch scene checked after the line, not only before (B1).
4. `fx_scan`: a second try of a refused read (B3).
5. The tester asked whether `LOADING` showed (B4); the comment on which machine types `order_live` asks (B4).
6. Asserts beside `MVERB_SAVE_DM` (C2).
7. `wr_op`'s callers counted against the scene's (C3).
8. A note beside `new_note` that it takes I4 (C1).
9. `ERO_SLEW` narrowed to the erosion, or a render for the owner's ear (B5).
10. After t18: `load_order` and `order_live` as one routine.

## Not checked

- Anything by running: no gate step, scene or unit test (see the top).
- STRATA's likeness figures (61 dB, 0.25 dB, 0.1 dB): quoted from the commits, not measured.
- `emu_pools.py` 7b and 16b, `emu_settings.py`, `chrest_proof.py`, `stock_prof.py`, the tests' bodies.
- The site, the manual's generated text, `waverider_code.json`, every `.asm` object.
- The sample walk's side of a machine change, and what it does to a block that holds a line.
- The bench's `RESUME.md` and `feedback/TAKEN-*`: the bench is not in this session's reach.
