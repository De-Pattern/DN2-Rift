# Release review: v0.62-t18 (`rc/v0.62-t18`, `3cf235f6`)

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
