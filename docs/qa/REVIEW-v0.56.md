# REVIEW v0.56 (`rc/v0.56` at `a8c82201`, against the tag `v0.54`, merge base `83884eff`)

2026-12-10, 12:42 to 13:00 UTC for this first part. The task fired with no message; `rc/v0.56` is the newest `rc/*`
with no review. v0.55 was never tagged, so the diff is v0.54's; REVIEW-v0.55 covered it up to `4c64bd47`, and this
pass read what came after (`4c64bd47..a8c82201`) line by line. Advisory: the build session decides every item.

**How this pass was done.** By reading, plus three things run here (scripts and outputs in `docs/qa/v0.56/`):

- `tape_probe.py`, `tape_cases.py`: MSTR DRIVE TAPE's model (`sampler.program.pvmix_run`, the program the DSP runs)
  played block after block with its state carried. Steps are the DSL's run-mode steps, **not cycles**.
- `passflags.py`: the generated assembly scanned for a signed branch that follows an add or subtract with no
  PASS or COMP between, on `rc/v0.56` and on `4c64bd47`.
- The SHARC+ Programming Reference (the project's `SC58x-2158x-prm.pdf`), tables 3-2 and 4-20, for the flags.

No SHARC runner, no ColdFire emulator, no rprof: **no cycle count is mine**, and `grest`, `qwrap`, `qr12`, `pvmix`
as run are the build session's. The engines' `*_program` unit tests (the DSL's run mode against the `live` models) were started here with the
Machinedrum image from the project's files and stopped after 20 minutes: 225 had run, 193 passed (all of
`test_fascia_program` but one, then `test_contour_program` and on down the list), 32 failed on bench files that are
not here (`dt2s117/section_7_BLOB.bin`, FASCIA's goldens). Not a full run, and no failure was a wrong sample. The bench
repository is not attached to a scheduled run: the users' reports are QA's assessment of 2026-12-09 as it stands
in the project (no newer one exists yet today), by id only.

**13:03 UTC: the task fired a second time, with the build session's line** (v0.56 TAPE, `rc/v0.56` at `a8c822013`,
the diff from `7e9b6113c`). Same commit as reviewed; `7e9b6113c` descends from `4c64bd47`, so the range read here
contains the one asked for. No second pass was made (the charter: one a release). The line counts 29 `inc` sites
where this report first said eight: the 18 in the engines had not been read, and now have been. Nothing found in
them; the sentence in P-C1 and the list below are corrected.

## 1. Headline

**Nothing found that could harm a unit or lose data.** Examined to say so: every hand-written line of
`4c64bd47..a8c82201` (`perc/dsl.py`, `perc/guard.py`, `perc/program.py`, `fascia/program.py`, `sampler/program.py`,
`sampler/tape.py`, `sampler/machines.py`, `waverider/dsp.py`, the one-line `inc` changes in `contour`, `junction`,
`ligature`, `mnm/dpro.py`, `mverb`, `plateau`, `silt`, `smear` (`program.py`, `stage.py`) and `strata`, `csrc/sampler/link.c`, `smp_page.c`, `tune.c`,
`csrc/jump/jump.c`, `sharc_waverider_m5.py`, `emu_movd.py`, `ship_gate.py`). No saved record changes shape (the
project's `'D' 'R'` byte keeps its meaning of 0 / 1); TAPE's words sit in the MAIN tap's unused half behind an
assert; its output is held under 0.955 of full scale at every knob and level tried.

**Two things to settle before the gate, neither a unit's harm:**

1. **T-B1 (B): TAPE never recovers from one non-finite sample.** One NaN or one infinity in the master mix and
   that channel of the master is non-finite from then on (run on the model: still so 67 ms later, and nothing in
   the code ever clears it). TAPE is the first thing on the master with recursive state, and that state is zeroed
   at load only: switching to STOCK and back does not clear it. The way out for a player is a power cycle. The
   voices' blocks are scrubbed before the stock chain (`fascia.program.sanitize`, v0.18, made after "a burst, then
   the whole unit went silent until a reboot"); the master mix after the stock chain and FX is not.
2. **P-C1 (C today, a trap for later): the PASS that v0.56 leaves out is not flag-for-flag what the commit says.**
   LT, LE, GE and GT read AV as well as AN, an add or subtract sets AV and PASS clears it. The eight new sites
   are harmless in practice (below); the rule as written will also drop the PASS in front of the next clock
   difference someone tests for its sign, and the runner will not show it.

What a player would meet: MSTR DRIVE's second choice is now TAPE, and **a project saved with LONGHAND opens as
TAPE** (same stored 1): a different sound on an old project, with nothing said on screen. TAPE costs about one
drum voice of DSP time on every block, silence included (§3).

## 2. Findings

### T-B1 (B; run on the model): one non-finite sample latches TAPE's channel for good

`src/dnfw/sampler/program.py` `mtape` (3842 on): the roller (`r = r (1 - ROLL) + x ROLL`), the head bump
(`h - h^3 f`), both biquads' state words, ADClip's `last` and ClipSoftly's `cs` all carry from block to block in
`SM.MDRV_CH`, and nothing tests them. `docs/qa/v0.56/tape_cases.py`, knob 64, a 220 Hz sine at -12 dBFS, one
sample of the left channel replaced at block 20:

| the sample | 100 blocks (67 ms) later |
|---|---|
| NaN | left: not finite; right: untouched |
| +infinity | left: not finite (the head bump's `h - h^3 f` is infinity less infinity) |
| 1e30 | finite, and within -82 dB of an undisturbed run: a large finite sample is survived |

- The model's MIN and MAX are Python's, which may treat a NaN differently from the SHARC's. The latch does not
  rest on them: the roller's product and sum come before any clamp, and a NaN there is a NaN on any machine.
- **How a non-finite sample gets there: not shown.** RIFT's voices are scrubbed before the stock chain; I found
  no case that puts one in `MIX_BUF`. What stands between is the stock's filters, FX and master, RIFT's own
  reverbs, and the preview. So this is the charter's "what fails with no sign on the screen", graded B for what
  it costs when it happens (the master gone until a restart, exactly v0.18's report), not for how often.
- `sanitize`'s own docstring says why it sits before the stock chain: "nothing non-finite reaches the filters,
  the sends or the master, whose state would keep it for good". So the stock chain is taken to latch too, and
  TAPE adds one more place that does, after everything else, with a cheap way out that the stock's does not have.
- **A fix that fits** (a dozen instructions, once a block and a channel, not a sample): after the 64 words, test
  each channel's `cs` word (state word 13) as `sanitize` tests a sample (exponent field 133 or more); if so, zero
  that channel's 16 state words and its 32 words of `MIX_BUF`. One block of silence in place of none ever again.
  Also worth it: zero both channels' state when the SETS word goes from STOCK to TAPE (`pvg == 0` is already the
  first-block test; the state could ride on it if `pvg` were cleared on STOCK).
- **The gate's missing case:** `pvmix`'s TAPE blocks with one NaN word in block 1, asserting block 3's mix finite.
  It fails on `rc/v0.56` as it stands.

### P-C1 (C; read, the manual, and the assembly scanned): the PASS left out after an add or subtract

`src/dnfw/perc/dsl.py` 444-463 (`ifz`, `_alu_wrote`). The docstring: "its AZ and AN are PASS's (the conditions
here read only those)". The Programming Reference says otherwise:

- table 3-2: `Rn = Rx + Ry`, `Rx - Ry`, `Rx + 1`, `Rx - 1` set **AV**; `PASS`, `AND`, `OR` (and `COMP`) clear it;
- table 4-20, notes 2, 4, 5, 7: LT is `AN xor (AV and not ALUSAT)` for a fixed-point result, and GE, GT, LE are
  built on it.

So after an add or subtract that overflows, a signed branch with no PASS goes the other way from the model
(`ifz`'s run mode tests the wrapped result's sign, which is what PASS gave). EQ and NE read AZ only and are
right; so are all four after AND, OR, MIN, MAX.

`docs/qa/v0.56/passflags.py` finds every such site. On `4c64bd47`: two, both hand-written and meant
(`guard.meter`, `tail_limit`). On `rc/v0.56`: eight more, all from the new rule:

| site (`fascia.asm` line unless said) | the operation | can it overflow |
|---|---|---|
| 22430, 22475, 24421, 25333, 22590 | `Rn = Rm - 1` on a count | only from 0x80000000: no |
| `route.asm` 317 | `(R2 AND 0xFFFF) - 16` | no |
| 41573 (`guard.py` 854: KEEP - BLOCKS, then GT) | a difference of block counts | when the two lie either side of 0x80000000 |
| 41734 (BLOCKS - a slot's word, then LE) | the same | the same |

The last two carry the comment "a difference: right across BLOCKS' wrap". That was true with the PASS and is no
longer: for the 64 blocks in which BLOCKS crosses 0x7FFFFFFF, a kept voice reads as not kept. BLOCKS gets there
after about 16 days of power at 1,500 blocks a second, so no player will meet it. The finding is the rule, not
these sites:

- EMUCLK wraps every few seconds. `guard.py` is full of clock differences; today each is followed by a COMP or
  is hand-written. The first `p.iop(8, 8, "-", 10); p.ifz(8, "LT", ...)` on a clock will lose its PASS and be
  wrong once a wrap. The runner cannot show it unless its clock happens to cross 0x80000000 in the scene, and
  the guard is emit-only, so no model disagrees either.
- **The fix:** leave the PASS out after `+` and `-` only when the condition is EQ or NE; after AND, OR, MIN, MAX
  for any condition. Eight instructions come back (the image has 331 bytes to spare by the commit's figure).
  Or keep the eight and make `_alu_wrote` refuse by assertion any signed condition after `+`/`-` unless the call
  says the operands cannot overflow. Either way the docstring and the "right across BLOCKS' wrap" comment want
  correcting.
- Not checked: whether the runner's LT reads AV at all (bench). If it does not, the runner and the unit differ
  on the two hand-written sites already.
- While there: `guard.meter`'s docstring says its LE is "more than 2^31 cycles". By the same table it is true
  whenever EMUCLK crossed 0x80000000 since the last idle packet: one load reading in each wrap is sent as 0, which
  `link.c` 559 ignores. Harmless and older than this release; the words are wrong.

**The rest of the STEP_DOWN work reads right.** `dec` and `inc` forget the register's known constant through
`e()`'s `_forget`, so no later constant load is wrongly left out; a comment, a label or a store between the ALU
op and the `ifz` keeps the PASS (the test is on the last emitted line); all 29 `inc` sites load their old
`one` register afresh before any read (each read here: 11 in the first pass, the 18 in the engines at 13:03). What I could not prove by reading is that no loop body
anywhere relied on its `one` register being 1 on the second pass: the DSP still equals its model either way, so
only a comparison of each engine's model against v0.55's would show it. The `*_program` unit tests against the
`live` models are that comparison; say in `TAKEN` that they passed on this tree.

### W-C1 (C, read): WHOLE can hold an eased cost after a deadline cut

`guard.py` 975-995. On a block FASCIA's deadline cut, `killed()` replaces R8 by **the slot's cost word**, and line
995 stores that into WHOLE as well. The cost word is the one `skipped()` eases (x 3/4 on each of the first two
left-out blocks, line 1258). So: a voice left out a block or two, entered, cut by its deadline: WHOLE is now 56 %
to 75 % of what the voice costs, and the kept test (`now + WHOLE > HARD`) lets it in where it cannot end by HARD.
It is cut again, and `killed()` writes the same low WHOLE back, for as long as it is kept. That is K-B1's chop
(a kill a block) in a corner, FASCIA only, never late (its deadline holds). "Never eased nor grown" holds on every
other path. One line: in `killed()`, when `KEEP_TESTED`, read WHOLE (`DM(WHOLE_OFF // 4, I5)`) in place of the cost word,
or do not store WHOLE on a cut block: either keeps the last block the voice ran whole, and the first also gives
DEAD_COST the un-eased figure its comment asks for. Missing case: `grest` at K 2 with the pad cut once by the deadline
during its keep (a strike on another track there), asserting KILLS rises by one, not by one a block.

### T-C1 (C; run on the model): what TAPE costs, and that nothing records it

`tape_cases.txt`: the pvmix program runs **847 steps a block on STOCK, 23,711 to 23,755 at TAPE knob 0 and up to
24,651 at knob 127** (the reciprocal runs only past the clip). About 22,900 to 23,800 steps more on every block,
with or without sound: by the ledger's own step counts, between a TOM's and a KICK's fifth block. No figure for
it is in `FIRMWARE.md`, the ledger or the commit, and the 364 steps a word include four subroutine calls and a
64-pass loop whose counter lives in memory.

- By reading `tail_limit` (390-425), the unit's guard takes it off the voices' time by itself: pvmix runs in the
  stock's master mix, after our voices, so it is in the measured TAIL, and LIMIT is `P - TAIL - P/8` once that is
  under 0.6 P. With TAPE on, LIMIT falls by TAPE's cycles within a frame, and comes back about 3 s after TAPE is
  off. The runner's TAIL is 0, so no gate scene has TAPE's time in it. **Wanted from the build session: TAPE's
  cycles a block on the unit's cost model (rprof on the `pvmix` step), in the ledger and in the manual's line for
  MSTR DRIVE ("costs about one drum voice").**
- Time to give back, proposed, not done (no runner here to hold the DSP to its model): (a) the knob's two
  polynomials and the glide's set-up are per block, fine; (b) `_tasin`'s root takes three Newton steps from the
  bit-trick seed, twice a word: two steps would leave about 5e-6 relative error against the -108 dB the likeness
  measures, to be measured, about 8 steps a word; (c) the head bump's hold-back loop reads and writes both
  halves' `h` every word though only one changed; (d) the 64-pass loop through `pvk` in memory reloads the index,
  the mix address and the channel's base every word: a register loop (`loop_r`) with I1 and I4 stepped would save
  about 20 steps a word, some 1,300 a block. An hour or two with the runner for (c) and (d), bit-exact to today's
  model; (b) changes the model and needs the likeness run.

### T-C2 (C; run on the model): what the player hears at the edges of TAPE

- **Knob 0 is not STOCK.** A 220 Hz sine: -0.28 dB at -30 dBFS, -0.59 dB at -6 dBFS; at +6 dBFS in, the peak
  comes out at -1.96 dBFS. Knob 127: +8.6 dB at -30 dBFS, peak -0.53 dBFS at +6 in. As designed (Tape and the
  clip are in at every knob); the manual's line should say that TAPE at 0 already colours.
- **The setting clicks when changed under sound.** TAPE to STOCK and back on a -6 dBFS sine at knob 64: a step
  of 0.22 and 0.24 between two samples, where the steady signal's largest is 0.024. The knob glides; the
  STOCK / TAPE switch does not, and TAPE comes back with the state it was left with. A menu setting, and a
  project change (the setting is the project's since v0.54).
- **Silence after loud is not silent for a while.** A full-scale 60 Hz stopped, knob 127: -23.3 dBFS in the next
  block, -36.7 dBFS 33 ms later, -39.0 at 133 ms, -42.3 at 253 ms (about 27 dB a second from there). It is
  airwindows' head bump and is in the reference too. For the owner's ear: whether a low tail of about -40 dBFS
  for a second after the sequencer stops is wanted. The runner's check is "under -20 dBFS" on the block after:
  3 dB of room on my case, and no check that it ever ends.
- **A project saved with LONGHAND opens as TAPE** (`tune.c` 159, `link.c` 1111). Nothing can be done in the
  record without a new byte; the release post should say it in a line, with where the switch is (Q-R-15).

### G-C1 (C, read): the gate

- **Two items `TAKEN-v0.55` deferred "to v0.56" are not in `rc/v0.56`:** `grest` with STRATA as the rested voice
  (the machines with no deadline are what "tested" protects, and no scene rests one), and the control run with
  `REST_HOLD = 0` over 600 blocks. K 2.5 is in. Either add them or move them on by name in `TAKEN-v0.56`.
- **The switches nothing builds.** CLAUDE.md asks that a replaced feature stay behind a switch. v0.56 adds
  `STEP_DOWN = False`, `KEEP_TESTED = False`, `TAPE = False` / `LONGHAND = True`, beside v0.55's `REST_HOLD = 0`
  and `DISPATCH_ONE = False`. None is built or stepped by anything, and `LONGHAND = True` with `TAPE = True` is
  said not to fit. A switch never thrown is a comment. Cheap and worth it: one unit test that emits each program
  with each switch thrown and asserts it assembles to a size, so a later edit cannot break the way back unseen.
- **`mixcut`'s K3 check was rewritten by the session whose change failed it** (`7e9b6113`: "heard again in the
  last 16 blocks" became "never out longer than REST_HOLD + 9 from block 8"). The new wording is the tighter of
  the two over the run and looser at its end. Its control is not in the diff: say in `TAKEN` which row fails it
  (a voice stolen for the note must still fail).
- **TAPE's `pvmix` scene** is four blocks, three knob rows, bit for bit against the model, the registers as
  stock's: good. Not in it: a non-finite word (T-B1), STOCK to TAPE with old state, more than four blocks of
  state (the biquads' pole is at 0.99996: float32 round-off shows over seconds, and the likeness script, which
  does run seconds, is not a gate step).
- `fascia.program.Layout.whole` is asserted from below only. It ends at the scratch's 0x3400 of 0x4000 and I
  found no other user up there (the assembly's constants searched); `assert self.whole + 0x40 <= ` the scratch's
  end would keep it so.

### Checked and found right

- **"tested"** (`guard.py` 865-880): R9 = WHOLE + LIMIT - HARD only where WHOLE's stamp is this machine's; another
  machine's or none falls to the ordinary test. It clobbers R11 to R13 and I4, all written again before use (905
  on). The rule runs only on a block with no note for the slot, so `expect` raises nothing after it. A zero WHOLE
  (load) has stamp 0 and matches no machine.
- **R-C1's fix** (848-849): TRIGPREV zeroes the left-out count only when it is under 2.
- **TAPE's registers**: R4 to R11, I4, I12 and ASTAT are saved and restored around it beside the old six; its
  subroutines return through I12, not the PC stack; they sit before the object's last four instructions.
- **The glide's move off REC_STAGE** is right and was a real bug in v0.53 to v0.55 (the scratch has 64 words;
  the four glide words were the 66th to 69th).
- **The SETS word**: 2 | knob << 8; the DSP tests bit 1; a knob over 127 is held; word 0 leaves the mix alone.

## 3. Time and memory

Counted here, lines of generated assembly that carry an instruction (`grep -c ";"`, not bytes), `4c64bd47` to
`rc/v0.56`: `fascia.asm` 39,579 to 39,369; `perc.asm` 2,880 to 2,783; `smp.asm` 6,354 to 6,299; `smear.asm` 1,695
to 1,669; `route.asm` 362 to 347; `mverb.asm` 882 to 877; **`pvmix.asm` 295 to 564** (TAPE). The build session's
figure for the image: 1,048,244 of 1,048,575 (331 to spare). Steps a block for pvmix: §2, T-C1. Nothing in
cycles. The ledger has a row for both.

## 4. What nobody asked

**The subsystem taken: the master path, MSTR DRIVE whole, from the player's seat** (the setting, the knob, the
project's byte, the DSP, the model played). It is this release's new feature, so it overlaps the diff; it was
taken because it is the one subsystem a scheduled run can play (the model runs here), and because Q-R-15 is
about it. **Still owed, next in turn: the machine pages' screens in the emulator** (since REVIEW-v0.54; no
emulator in a scheduled run), then each engine. For Q-R-13, see the paragraph added below.

- **Does stock have this and is ours weaker?** Stock has an overdrive on this knob with no state: it cannot
  latch (T-B1), cannot ring after silence, costs nothing extra and is silent at 0. TAPE is weaker on each of
  those four counts and is there for its sound, which the owner chose by ear.
- **Measured or assumed?** The knob's range (6 dB and 3 dB): the owner's ear on a render. The likeness (-108 and
  -113 dB): measured on one sample, the build session's. TAPE's time on a unit: **not measured anywhere**. "The
  master mix is finite": assumed.
- **The first five minutes.** RIFT SETTINGS, MSTR DRIVE, TAPE: at knob 0 the sound is already a little lower
  and coloured; turning the knob is smooth (the gains glide); switching back clicks; stopping the sequencer
  leaves a low tail. A project from v0.53 to v0.55 with LONGHAND comes up as TAPE.
- **What can never be seen.** T-B1 (no sign at all; the CPU mark does not come on, nothing is left out). TAPE's
  cost: the load meter shows it, but nothing ties it to the setting.
- **Never tested because its builder wrote the test.** Non-finite input; more than four blocks of state; the
  switch under sound; the tail's end.
- **A simpler way?** For the time: T-C1 (c), (d). For the latch: one test a block.

**Added after the first push (13:01 UTC): Q-R-13, one way a held voice stops that REVIEW-v0.55's table left out.**
The output guard's wipe (`fascia.program.sanitize`, 4129 on): a RIFT slot's block with one sample at or over
64, or not finite, is zeroed and the voice is started afresh, which for a held note means silence until the next
note. It needs no load at all, so it fits "one light track beside it". What the player is shown: `V<n>` and a
letter on the FUNC line, only while FUNC is held and only for two seconds after (`md_page.c` 121-137); I
found no word about it in the manual's generator (searched: blown, wiped, fault). Whether FASCIA or STRATA ever gets to 64: **not shown.**
`docs/qa/v0.56/strata_sweep.py` held 15 random STRATA panels for 1.5 s each on the model: largest peak 0.894, none
over 1.0. Fifteen panels is a small sample (a render takes 12 s here) and FASCIA was not swept. So Q-R-13 stays
unexplained; this is one more thing to ask the reporter that needs no numbers read: hold FUNC when it cuts and
say whether a `V` shows. A cheap aid for the next report of this kind: keep `smp_blown_mask` (already cumulative
since power-on, `link.c` 340) on the RIFT SETTINGS page as a count, so a wipe can be read minutes later.

The ColdFire side of a held note (what frames follow MACHINE SEL) was not read in this pass: it needs the
emulator to be worth more than a guess, and stays owed with the machine pages.

**The users' reports, each with a cause** (QA's assessment of 2026-12-09; nothing newer):

| id | the complaint | cause |
|---|---|---|
| Q-R-13 | FASCIA / STRATA fade or cut out with one light track beside them | **unexplained** (B by the charter). Not load, as REVIEW-v0.55 said; nothing in v0.56's guard work answers it. STRATA's old DETH default (rings down, changed in v0.55) may be the "fades" on STRATA; it is not the cut, and not FASCIA's. |
| Q-R-15 | could not find the master clip's switch | named: it is two levels down (both transpose buttons, then settings) and has had three names since v0.51 (MASTER CLIP, LONGHAND, now TAPE). The post and the manual want one line saying where. |

## 5. Optimizations

Done: none (no runner in this session to hold a changed DSP to its model, and no cycle count to claim).
Proposed: T-C1 (c) and (d), bit-exact, about 1,300 steps a block of the 23,000, an hour or two; T-C1 (b), a model
change, to be measured for likeness first.

## 6. For the build session

1. T-B1: the per-block scrub in `mtape`, and its `pvmix` case with a NaN word.
2. P-C1: `dsl.py` `ifz`: no PASS left out after `+`/`-` unless the condition is EQ or NE; the docstring; the
   "right across BLOCKS' wrap" comment (`guard.py` 854); `guard.meter`'s docstring.
3. W-C1: `guard.py` 981-995: `killed()` reads WHOLE, or no WHOLE store on a block the deadline cut.
4. T-C1: TAPE's cycles a block measured and written down (ledger, manual).
5. T-C2: the post's lines (a LONGHAND project opens as TAPE; where the switch is; TAPE at 0 is not STOCK).
6. G-C1: the two deferred `grest` items; a unit test that throws each switch; `mixcut`'s control named; the upper
   assert on `Layout.whole`.
7. `TAKEN-v0.56` to say that the `*_program` tests passed with `STEP_DOWN` on.

## 7. Not checked

- Anything in cycles; the SHARC runner's steps; the ColdFire emulator's (`movd` as run is the build session's).
- Whether the runner's LT, LE, GE, GT read AV (P-C1), and what MODE1's ALUSAT is on the unit.
- Whether a NaN's MIN and MAX on the SHARC match the model's (T-B1 does not rest on it).
- That no loop body relied on its `one` register (P-C1's last paragraph): the unit tests were run in
  part here (see the top): 193 passed, none failed on a sample, the rest not run.
- The screens: one string pair changed (`smp_page.c` 2371, 2405-2406: "KNOB: AIRWINDOWS TAPE" is 21 characters
  where "OVERDRIVE KNOB: A WARM" was 22, so no wider than before); not drawn.
- The manual's and quick guide's PDFs, beyond the changed lines of their generators.
- The bench's `feedback/` itself.
