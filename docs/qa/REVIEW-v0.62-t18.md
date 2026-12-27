# Release review: v0.62-t18 (`rc/v0.62-t18`, `3cf235f6`)

Reviewer's pass of 2026-12-27, before the gate. Advisory: the build session decides every item.

**How it was done: by reading only. Nothing was run.** No message from the build session reached this run, so the
rc was taken by the task's rule: the newest `rc/*` with no review (`rc/v0.62-t18`, `3cf235f6`). The last released
tag `v0.62-t17` is a release commit on `main`; the diff read is `rc/v0.62-t17` (`3062d49b`) `..` `3cf235f6`,
44 commits, 45 files outside the generated objects and the site. This session has no stock firmware, no emulator,
no selas, and not the bench repository (the users' reports were read from QA's assessment of 2026-12-27, by id).
The three new unit test files were started and do not collect here (`test_guard_chord_wait.py` wants a file kept
beside the repo). **No gate step, no runner scene, no unit test ran. Every figure below is quoted from the tree
with its place, except the byte counts under "Time and memory", which were counted here from `sharc_code.json`.**

Read whole: the diffs of `guard.py`, `fascia/program.py`, `sampler/program.py`, `silt/live.py`, `silt/program.py`,
`dsp.py`, `fxrest.py`, `link.c`, `pools.c`, `rectrig.c`, `smp_page.c`, `ship_gate.py`, `gate_sharc.py`,
`gate_hwrules.py`, `sharc_memmap.py`, `gen_waverider_sharc.py`; `gen_chrest_asm.py` whole; `guard.last_sample`,
`keep_last` and its caller; `perc.program.mnm_ages` (the keys); `link.c`'s `load_order`; `step_chrest` and
`mswitch`'s new check in the runner; `TAKEN-v0.62-t18.md`. Not read: `strata/program.py` and `strata/live.py`
(EROD's slew, the whole-number phases, 90 lines), `stock_prof.py`, `chrest_proof.py`, `emu_pools.py`'s 7b,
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
3. **One refused read in DN2 mk2's lists now turns RIFT's samples off for that power-on (B3).** Right for the
   data; but there is no second try, and the screen says RESTART, which does not cure a sector that stays bad.
4. **A sample not yet loaded is still a silent note with nothing on the screen (B4).** The new order shortens the
   wait; it does not tell the player there is one.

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
  same slot's turn, and cleared only there. Every machine's branch read here ends in a jump to `nxt`. A branch
  added later that leaves the turn another way would put one track's line on the next track's block, with no scene
  to see it. **Asked: `change_take` clears the word when it stores 0, and a unit test that every path from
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

### B3. DN2 mk2's lists: one refused read, and the pools are off until the next power-on

`csrc/sampler/pools.c:608-648` (`fx_scan`), `:1036-1041`, `:1134` ("LIST UNREAD: RESTART").

This takes the last review's B5 (a refused read was read as "mk2 has no banks"). The rule is the right one: what
is not known is not free. What follows from it:

- `fx_scan` reads two headers for each of 128 projects, and three bank lists for each project found. **Any one
  `BLK_READ` that fails returns -1 at once: no second try.** The pools are then off for that power-on.
- The player sees "LIST UNREAD: RESTART". A read that failed once will pass after the restart. A sector that stays
  bad will not: every power-on ends the same, and RIFT's own samples, which are not in doubt, are off with them.
  The message names no cause and no other way out.
- **Asked:** one more try of a refused read before giving up (stock's own driver's habit is not known here); and
  whether a refused read of a *header* of a project with no valid list need stop anything, since a list that
  cannot be read whole was not counted before either. If the device can refuse for being busy at power-on, that
  is the common case and the try again cures it.
- Not measured: how long 256 reads add to every power-on on a +Drive with no mk2 lists at all.

### B4. `smp_order_live`: what the player still does not see

`csrc/sampler/link.c:956-978` (`order_live`), `:1287`; `load_order` (`:938-953`).

Read and found right: the move keeps every slot once; a sample two tracks share is moved once; `at` cannot pass
the pool's end; with the switch at 0 the order is `load_order`'s. `TAKEN` is honest that the report itself was not
reproduced, so this is a likely cause fixed and the bug stays open until a tester says so.

- **Nothing on the screen says a track's sample is still coming.** The load runs at about 0.7 MB/s (the
  comment's figure). A sample already being sent is finished first, so a long one ahead is still seconds of a
  silent track. The player's report was "does not trigger for a while": the order makes the while shorter, and he
  still cannot tell a loading sample from a fault. This is the charter's "what can never be seen". **Asked: a
  mark on the SRC page or the track while its sample is not in** (the loader knows: the slot's span).
- **Only the track's own SAMP is asked.** A sample a step locks (a sample lock on a trig) is not "what the
  tracks ask for" and waits its old turn. So does anything on a track whose machine type is outside 8 to 13:
  `mnm_ages` names the sample types as "8..13 and BOUNCE's 17". Whether BOUNCE or SMEAR reads a pool slot that
  should go first was not read. **Asked: say which, in the comment.**
- The gate's 7b has four samples and one asked for mid-load. Not in it: the sample asked for while its own slot
  is being sent, and two tracks asking in turn.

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
+980 in all. The image's room under 1 MiB was not counted (no stock file here).

Quoted, not measured: `chrest` 11,100 to 14,500 instructions a block fewer (step 1) and 17,200 to 20,500 (the
one-pole in one loop), `2a3260f0`, `471a2e62`; STRATA's default panel 9,313 to 7,481 (`c396f392`); the worst end
317,508 of the line's 340,667 (`TAKEN`). **No cycle was measured by the review.**

## What nobody asked

**Subsystem: the link's loader, begun** (the next in turn after FLEX and the recorder, and where this release
changed it). Read so far: `load_order`, `order_live`, `next_range`'s head. The findings are B4 above. **Still to
come in a second commit if time allows:** the rest of `link.c`'s load (what a note on a slot not yet in does on
the DSP, what the page shows during a load, what a power-on with a full pool costs in seconds), and the rest of
FLEX's `rec.c` that the last review left. **Next after that: saved data and project changes.**

### The questions, for the diff

- **Does stock already have this?** The click on a machine change: stock changes machines without a click by
  its own means, which is why stock-to-RIFT and the sample machines are the open half; nobody has written down
  what stock does at a change. The loader's order: stock loads a project's samples before it plays; ours plays
  while loading, which is the better idea and the reason a mark on the screen is owed.
- **Measured or assumed?** `CHAIN_WAKE` (B2): part measured, part allowed for. `CLEAR_WAIT` 2: chosen by the
  auditor's trial, measured (12 to 13 blocks for 24). `AFTER_WAIT` 6 and `STRIKE_QUIET` 8: as before.
  `CODE_PAD` 64 bytes in the memory map ("the core fetches ahead"): assumed, in the safe direction.
- **The first five minutes:** unchanged, except that a machine picked on MACHINE SEL under a ringing RIFT note
  no longer clicks, and one picked under a stock or sample note still does.
- **What can never be seen:** a sample still loading (B4); the pools off with a word that names no cause (B3);
  a note waiting for SILT's lines (12 blocks, 8 ms, now short enough not to need a sign).
- **Never tested because the builder wrote the test:** the line between two of RIFT's machines (B1); `wr_op`'s
  other callers (C3); the forecast's 22,000 (B2).
- **A simpler way:** `CHANGE_FROM` as sixteen words would need no rule about paths (B1).

### The users' reports and their causes

- **Q-R-48** (a heavy STRATA note crackles played, not in the recorder's take): cause named by the build session
  (the frame ends late; the take is tapped before the outputs). This release makes STRATA's default panel lighter
  and sets time aside for waking overdrives; neither is shown to cure it. **Unconfirmed until a FUNC photo.**
- **Q-R-47 (c)** (EROD's small clicks): `strata.live.ERO_SLEW`, "10 dB lower at EROD 110" by the commit. Lower,
  not gone; not read here. **(a)** the two names that differ between list and knob: text only, not in this diff.
  **(b)** TURB, SETL, MRPH weak, with Q-R-34 and Q-R-35: **unexplained**, the knob check at 0, 64 and 127 not done.
- **Q-R-13** (fades on a full project): the budget's subject; B2's forecast is its measure.
- **"A sample after CLEAR and reload does not trigger for a while":** a likely cause fixed, not reproduced (B4).
- **"Click when switching":** half cured (B1).
- **The v0.48 video** (FASCIA silent on alternate MACHINE SEL picks): **unexplained**, still. `b4554f64` found that
  a changed slot could be read as another machine for a block in the first version of this very change; that is
  the same family of fault, and the scene that found it (`organ`) is worth running on the v0.48 sequence of picks.
- **+DRIVE previews loud, slight distortion on a sample, JUNCTION's hats, Q-R-10, Q-R-14:** not in this diff;
  **unexplained** as far as this pass read.

## Optimizations

None done: nothing could be measured here. None proposed beyond `CHAIN_WAKE`'s measurement (B2).

## For the build session

1. The post: which half of the click is cured (B1); the lost-note figure as a forecast, and the ask for `T` (B2).
2. `CHANGE_FROM`: a test that every path from `changed` reaches `nxt`, or one word a slot (B1).
3. One RIFT-to-RIFT switch scene checked after the line, not only before (B1).
4. `fx_scan`: a second try of a refused read (B3).
5. A sign for a sample still loading (B4); the comment on which machine types `order_live` asks (B4).
6. Asserts beside `MVERB_SAVE_DM` (C2).
7. `wr_op`'s callers counted against the scene's (C3).
8. A note beside `new_note` that it takes I4 (C1).

## Not checked

- Anything by running: no gate step, scene or unit test (see the top).
- `strata/program.py`, `strata/live.py`: the whole-number phases and EROD's slew, and their likeness figures.
- `emu_pools.py` 7b and 16b, `emu_settings.py`, `chrest_proof.py`, `stock_prof.py`, the tests' bodies.
- The site, the manual's generated text, `waverider_code.json`, every `.asm` object.
- Whether the walk's every branch reaches `nxt`: the branches read did; the whole of `program()` was not.
- The bench's `RESUME.md` and `feedback/TAKEN-*`: the bench is not in this session's reach.
