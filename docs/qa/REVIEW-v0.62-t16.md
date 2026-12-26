# Release review: v0.62-t16 (`rc/v0.62-t16`, `8faca300`)

Reviewer's pass of 2026-12-25, before the gate. Advisory: the build session decides every item.

**How it was done: by reading, with two small runs.** The build session's message (version, branch, commit, released
source `1f3bfcb4`) reached this run after the report was pushed; it names the same rc. The base read was two commits
earlier than the released source (`bb227c05`; the two between, a `flexplay` check and a memmap listing, are in the
rc as picks and were in the diff read), so nothing of the release is outside what was reviewed. The last released tag `v0.62-t15` is a release commit on `main`, so the diff read is
`rc/v0.62-t15` (`bb227c05`) `..` `rc/v0.62-t16` (`8faca300`): 47 commits. This session has no stock firmware, no
emulator, no selas, and the bench repository was not given to this run (the users' reports were read from QA's
assessments of 2026-12-24 and 2026-12-25, by id). **No gate step and no runner scene was run. Every figure below is
quoted from the tree or from the auditor's report 74 with its place, except the two under "Run here".**

Read whole: `csrc/sampler/heal.c`, `src/dnfw/codec/apopt.c`, `scripts/gate_depack.py`, `test/test_apopt.py`,
`docs/usb-multi.md`, `docs/fresh-eyes/usb-multi/REVIEW.md`, the `heal` and `dropload` scenarios; the diffs of
`fmt.c`, `link.c`, `rec.c`, `hooks.S`, `smp_page.c`, `guard.py`, `perc/program.py` (LOCK_ORDER), `smear/stage.py`,
`smear/program.py`, `chorus/program.py`, `fascia/program.py` (SANITIZE_MASK), `fascia2/live.py`, `aplibpack.py`,
`pages.py`, `coldfire.py`, `cpage.py`, `ship_gate.py`, `gate_sharc.py`, `SAFETY.md`. Skimmed only: `asmopt.py`
(its header and how it is held), `um.c` (its comments and ring), `hot.py`. Not read: the generated objects,
`um_stubs.S`, `emu_export_soak.py`, FASCIA 2's `program.py`, JUNCTION's strike table.

**Run here** (host gcc 64-bit, node 22, the repository's `apopt.wasm`):

- `test_apopt.py`, `test_naming.py`, `test_fe3_ui.py`, `test_usbmulti.py`, `test_asmopt.py`: 66 passed, 1 skipped;
  2 could not run (they open the Machinedrum ROM and stock 1.11, not here); `test_lock_order.py` could not be
  collected for the same reason.
- The browser's packer against the host's on larger input than the unit test's (C2 below): the same bytes at
  200,000, 1,000,000 and 1,790,000 bytes of the repository's own objects; the WebAssembly memory stood at 14.3 MB,
  61.5 MB and 108.1 MB.

## Headline

**Nothing read could damage a unit.** No bootstrap, updater or flash path is touched. Two things are near that line
and are answered in the tree: the update file is now packed by a new packer, and the new step `depack` unpacks the
gated file on the unit's own depacker with a control (`scripts/gate_depack.py`); `heal.c` writes into the project in
RAM, four settings of FM TONE tracks only, and its scenario compares all 128 kits byte for byte with a control.

**What a player would meet, most important first:**

1. **Two faults the auditor measured in this very tree are in the rc and in no ledger (B1).** Report 74 (written
   three hours before the rc's last commit): LIGHT is chosen wrong on a late block and on the block after it (F139),
   and a block more than 66,333 cycles late is still given a whole frame (F140). Its trial BL is 0 bytes.
2. **Projects "recover" in part only, and silently (B2).** `heal` puts ALGO and the RATIOs back to their defaults,
   not to what the player had; every other setting the old fault moved stays moved; nothing on the screen says a
   value was changed.
3. **USB MULTI/MIDI ships with the two faults its own review found and did not fix (B3):** the 15-packet ring is
   overrun after about five missed microframes (scrambled audio on all 42 inputs until the stream restarts, "likely
   on hubs and iPads"), and the freeze on a USB CONFIG change has no cause. Its time in the block interrupt is not
   measured on RIFT.
4. **The frame's length is now a constant, 666,667 cycles, where it was read (B4).** Right if the unit's clock is
   what the init program says; if a unit's frame is shorter, every block is given more than it has, with no sign.

## Findings

### B1. The auditor's F139 and F140 are in the rc, and not in `TAKEN-stability.md`

`src/dnfw/perc/guard.py:452-463` (`entry`), `:385` (the band), `:1961` (`if_crowded`).

- **F139.** `entry` works the time left into R9 and stores it as PERIOD (`:463`). `if_crowded` still loads PERIOD as
  the last frame's length (`:1961`, "OURS_END - MARK0 + PERIOD"). Confirmed here by reading both. The auditor's rows
  (report 74, on `9caf0f4a`): a FASCIA 2 note that should be LIGHT on a block 60,000 late is struck full (ends
  204,523 from its start; LIMIT 184,668), and a note that should be full on the block after is struck LIGHT. For a
  player: a line on one track changes weight on and after a late block, against the rule 0.62-t15 set.
- **F140.** PERIOD_MIN, PERIOD_MAX are 600,000 and 733,000 (`:385`), so a reading over 733,000 jumps to `keep` before
  `TICK_LEFT`'s lines and the block keeps the last limits: a whole frame's. The auditor's rows: 70,000 late ends
  28,477 past its line; 150,000 late 108,477, 67,243 and 26,038 past on three blocks. Those are the blocks with the
  least left.
- **Trial BL** (report 74): PERIOD stored as read, one line earlier; the band 333,334..1,000,000. 0 bytes; the
  auditor ran `lateguard` and `latevoice` on it, 8 of 8. Not run by it: `lsoak` and the rest of the gate.
- `git grep` for F139 and F140 in the rc: nothing. So they are neither taken nor declined. **Asked: decide both
  before the gate; if BL is taken, `lsoak` on it first.** The auditor also notes `a2filters`' margin reads PERIOD / 8
  and moves by about 7,000 on a late block either way; `P_NOM / 8` there would be exact.

### B2. `heal`: what "existing projects must recover" does and does not get

`csrc/sampler/heal.c`, `scripts/emu_mirror.py:302` (`scenario_heal`), `docs/SAFETY.md`.

Read whole. The write is narrow and well held: FM TONE tracks only, slots 25 to 28 only, only a value outside its
record's range, the project found from stock's two pointers with three checks (`:79`), and the scenario's control
(`heal_on 0`) fails. What the player still meets:

- **The value that comes back is the default, not theirs.** An FM TONE track whose RATIO B the old fault moved now
  plays RATIO B's default. The owner's project had it on eleven tracks: those eleven change sound again on t16. It
  cannot be otherwise (the old value is gone), but the post must say it in those words, or testers will report the
  repair as a new fault.
- **Nothing on the screen.** `heal_fixed` counts and only the gate reads it. A failure, or a repair, with no sign is
  a finding by the charter. Asked: one line once after a load that repaired something ("FM TONE: n SETTINGS RESET"),
  or the count on the FUNC line.
- **Only what shows ERR is repaired.** The 0.62-t15 review listed the old fault's writes from SMEAR's page as FM
  TONE's slots 25, 28 and 43; a turn on another RIFT page reached other slots. Slot 43 and every in-range value
  moved on FM TONE, and everything moved on WAVETONE, SWARMER and FM DRUM tracks, stays as the fault left it
  (`heal.c:6-7` says why for the other machines). Right as a decision; it is not what "recover" will be read as.
- **Not shown by the scenario, asked:**
  1. *Does the sound follow the repair on the playing kit?* `heal_kit` writes the kit's word itself, not through
     stock's setter (`:53-57`). If stock's engine keeps its own copy of ALGO and the RATIOs until the next write or
     kit load, the page shows the default and the track still plays the spoiled value. The scenario compares bytes
     only. One read of the frame's FM words after the repair settles it.
  2. *A reload brings them back?* If [FUNC] + [NO] (reload kit or pattern) reads a saved copy that is not one of the
     128 kits the repair walks, the spoiled values return until the next power-on or load. The same for a sound
     saved to the +Drive from a spoiled track and loaded later: `heal_poll` runs only after power-on and after a
     project load (`:70`).
  3. *"A load" is the counter moved by hand* (`emu_mirror.py`, `smp_pj_loads + 1`); no project is loaded in the
     scenario. That the 128 kits hold their final bytes when `smp_pj_loaded_hook` counts is read from `hooks.S`
     ("the LOAD is over"), not run.
- Small: `heal_kit(kit)` for the playing kit runs on every poll while `heal_next == 0`, and that kit is walked again
  in its turn (`:83-85`): twice, harmless.

### B3. USB MULTI/MIDI: taken with its own review's two open faults, and its interrupt time not measured

`csrc/usbmulti/um.c`, `docs/usb-multi.md`, `docs/fresh-eyes/usb-multi/REVIEW.md` (2026-12-18, in this diff).

The owner asked for it as a TEST build and the doc's first line says what is open. For the record of this release:

- **The packet queue is never brought back to its place.** The review in this very diff: "every microframe the host
  misses adds one waiting packet for good; about five misses and the newest packet overwrites one still waiting in
  the 15-slot ring: scrambled audio on all 42 inputs at the block rate until the stream restarts. Likely on hubs and
  iPads." Its fix (`proposed-um.diff`, +196 bytes) is in the tree as a proposal, not applied; `um.c` has no depth
  count. The feature exists for iPad and AUM users. `exsoak`'s `multi` run cannot show it: its modelled computer
  "takes one packet a microframe". **Asked: the post names the symptom and its cure (pick another USB CONFIG and
  back, or replug), and a run of `multi` with a host that misses one microframe in a few hundred.**
- **The freeze on a USB CONFIG change and the hang when Logic changes device: no cause found.** `docs/usb-multi.md`
  rules out the sender's own wait; the suspects left are stock's unbounded `ENDPTFLUSH` waits. The post keeps its
  warning. **What a tester needs beside it:** what to do if the unit freezes (power off; nothing is lost that was
  saved), and that a unit which will not start with a host attached and CONFIG 3 saved should be started with the
  cable out. The second power-on in the gate (`machines`, `--usbcfg 3`) has no host on the bus.
- **The block interrupt's new work is not measured.** The review: "14 DDR reads a frame and 126 byte stores,
  unmeasured on this build with 16 voices". That is 4,032 byte stores a block, 1,500 blocks a second, in the handler
  RIFT's own link and recorder live in. `keystream` and `exsoak` count events, not time. Asked: the handler's
  cycles with and without USB MULTI streaming, on the emulator's instruction count if nothing better, before a
  tester reports sequencer lag.
- Q-R-10 (MAIN records nothing with USB attached) is still open and is the same neighbourhood: worth one sentence
  in the post that it is unchanged.
- Going back: a saved 3 is read as USB MIDI by stock, by v0.61 and by every earlier RIFT (the doc says so for
  stock). Safe. Read, right.

### B4. `TICK_LEFT` assumes the frame is 666,667 cycles; until now it was read

`guard.py:393`, `:455-459`. Before this rc PERIOD was the measured distance between two frames, so the limits
followed the unit whatever its clock. Now a reading P gives `min(P_NOM, 2 P_NOM + 2,000 - P)`.

- A unit whose frame is **longer** than P_NOM by d is given P_NOM - d + 2,000, up to 2 d less than it has, every
  block: safe, costs voices.
- A unit whose frame is **shorter** by d (d over the 2,000 slack) reads as "the last block was early" and is given
  P_NOM: **d more than it has on every block, for good, with nothing to show it.**

`TAKEN-stability.md:633` rests P_NOM on the init program's PLL words (`docs/sharc-load.md`). That is a derivation,
not a reading from a unit. The crystals' tolerance is well inside 2,000 (100 ppm is 67 cycles); the question is only
whether 1 GHz is right. **Asked: the raw frame reading on the FUNC line (the owner's FUNC photos are already asked
for), once, on one unit. Until then say "assumed" where the tree says "always".**

Two late blocks in a row: the second reads about P and is given a whole frame (the auditor measured +19,161 past the
line, report 74, and does not propose a kept lateness because of what the rest then costs). Listed so the limit is
on record here too: `TICK_LEFT` is exact for one late block after an on-time one, and for nothing else.

### B5. SMEAR's deadline: its own cost is not stated, and its edge shares the walk's words across a hand-over

`src/dnfw/perc/guard.py:1850` (`timed_samples`), `src/dnfw/smear/stage.py:128` (`_edges`), `docs/memmap.json`.

- **Cost.** Each of the two 32-sample loops now runs two loads and two tests of DEAD on every sample, and the
  deadline's read on every fourth. Neither `57dcf3f8`'s message nor a doc gives SMEAR's block before and after. A
  protection's own cost is a number the ledger wants: `rcost` for one PLAY voice and one grain voice, and `mstress`
  (sixteen), on t15 and on this rc.
- **The hand-over block.** `memmap.json`'s reason: AT and LASTS are indexed by voice, "which one machine plays in a
  block, and a sample is used only when AT says the voice ran the block before". True inside one machine. When a
  voice passes from SMEAR to a walk machine (or back) on the next block, AT says "ran the block before" and LASTS
  holds the other machine's last sample: if that first block is cut or left out, the line starts from a level this
  voice never had (a click of up to the old voice's level, one block). Rare: a steal across machines on a full
  frame. Asked: AT cleared for the voice when its machine changes, or one sentence saying why it cannot happen.
- A struck note after a cut: `_edges` fades the first whole block in "unless its note is struck on it", from `V.TRIG`.
  Read: nothing in `smear/program.py` stores TRIG after the mailbox's copy, so the word still holds at `_edges`. Right.
- `smrdl`'s "control" is the clean run (no jump: the model's bits). That is a baseline, not a control that fails.
  With `smear.program.DEADLINE = False` the scene must fail (a block past the reserve); it is not run so.

### B6. FASCIA 2's new feedback: the testers' first complaint has no answer in the tree

`src/dnfw/fascia2/live.py` (LATE), `docs/stability/fascia2-late-feedback.md`.

Q-R-43 (a) was "FDBK above about 14 sustains for ever", and QA's point was load: a voice that never ends never frees
its slot. The loop was rebuilt in this rc (the owner chose its sound by ear; that is his). Read: the tube is fed
back through `soft()` with a gain that grows with FDBK and with the note's pitch (`tb_out`, `:392`, `:408`), so past
some FDBK it holds itself up by design; the release still ends the note (`amp * rel`, `:589`). The doc gives costs
and says nothing of: from which FDBK a held note no longer decays, on which bodies, and whether DEC still sets
anything there. No test strikes a held note with FDBK up and asks whether it ends. **Asked: that table (FDBK's
edge by body, at notes 33, 45 and 69), one line in the manual, and the complaint marked answered or by design.**
Without it the same report comes back on t16.

### C1. `range_held` drops a load when the directory is not readable

`csrc/sampler/link.c:1144`. The loop is `for (k = 0; dir_ok && k < POOL_SLOTS; k++)` and the function then returns
0, "no slot holds frames here". So with `dir_ok` 0 every chunk left in the recordings' area is dropped (`load_poll`
counts `smp_dropped` and goes to the next range). `dir_ok` is set from `header_read()` in `smp_load` (`:1428`) and
in `smp_pl_read_image` (`:3379`); if the second runs with a header that does not read while frames still load, the
rest of the recordings is silently not loaded, where t15 loaded it. `if (!dir_ok) return 1;` keeps the old way when
the directory cannot be asked. Read, not run; `dropload` has the directory good throughout.

### C2. The browser's packer is not the one the bundle check runs

`src/dnfw/codec/aplibpack.py:194-250`, `scripts/web_bundle.py:34-60`, `test/test_apopt.py`.

`web_bundle.py`'s "the zip's build, run as the browser runs it" starts `sys.executable`, where `pack` takes
`_native` (gcc). In the browser it takes `_wasm`. The two are held to each other only by
`test_the_wasm_gives_the_same_bytes`: four synthetic inputs of at most 20 KB, **skipped when node is absent**. So
the first time `apopt.wasm` packs a real MAIN OS is in a user's browser. It fails closed (the page refuses a file
whose sha256 is not the cleared one), so no unit is at risk; what is at risk is a release nobody can build.

- Run here: the same bytes at three sizes up to 1.79 MB (above). Not the real sections: no stock file here.
- **Memory.** `apopt_work(n)` is 56 n + 2.4 MB; with the content and the output about 59 n. Measured here 108 MB
  at 1.79 MB of content. `docs/ele3-format.md:199` calls MAIN OS three megabytes: about 180 MB of WebAssembly
  memory in one `grow`, beside Pyodide's own. A phone's browser may refuse it; `_wasm` then raises, and falling
  back to the greedy parse cannot help (other bytes, the sha256 check refuses them). Not measured on a phone.
- Asked: (1) `web_bundle.py` packs each section with `apopt.wasm` under node as well and compares, before it
  writes the bundle; (2) the node test not skipped in the gate's `unit` step (fail without node); (3) the patcher
  page says in words when memory was refused, and the release's tests include "build it on a phone".

### C3. `asmopt`: the emulator's check of its rebuilt stretches is not a gate step

`src/dnfw/perc/asmopt.py`, `scripts/asmopt_concrete.py`, `scripts/ship_gate.py:170`. The optimizer's own proof is
symbolic and, as `asmopt_concrete.py` says of it, "shares its reading of the instructions". The independent check
(each rebuilt stretch run in the SHARC emulator beside the one it replaces) was run by hand for `25b5b579` ("1,415
rebuilt stretches the same"). The gate has `test_asmopt.py` and the engines' bit-exact scenes, which reach only the
branches a scene plays. Every later change to an engine is optimized again. **Asked: `asmopt_concrete.py` as a gate
part over the pairs of the build in hand, with a control (one rebuilt stretch with an operand changed must be
found).** This is the charter's "every new feature brought its step in the same commit".

### C4. Controls that are not in the gate

- `voicelock`: "its controls, --break table and --break locks, are run by hand" (`ship_gate.py:5269`).
- `smrdl`: B5. `flock`: no control named in its text (`sharc_waverider_m5.py:8367`).
- `depack`, `heal`, `ctrlall`, `ctrlwide`, `dropload`, `latevoice`: each has one inside the step. Read, good.
- `3e4561e1` moves `sstress`'s bound for SILT 1 from 0.73 to 0.745 of the frame (measured 0.731). It is still under
  HARD's 0.75 and has a reason, but it is a bound loosened by the release that met it: 0.735 holds the measurement
  and keeps the room a regression would need to show.

### C5. A write that is not a knob's is told from a knob's by time alone

`csrc/sampler/fmt.c:204`, `:227-231`, `:493-495`. A choice sent by MIDI or by stock's randomize is "taken as sent"
only if no knob was turned in the last 150 ticks (KNOB_FRESH, "100 ms", assumed, not measured). A CC that arrives
while the player turns any knob is counted as detents, the old fault. Small; the write's caller would tell them
apart for certain.

### C6. Voice ages now tie after about three hours

`src/dnfw/perc/program.py:156`. MNM_AGE_TOP went from 2^26 - 1 to 2^24 - 1 to make room for LOCK_BIAS: 2^24 blocks
is 3.1 hours. Voices held longer (a drone, an installation) all read the same age, so "the oldest" among them is no
longer the oldest. No harm to a unit; one sentence in `stage2.md`.

### Read and found right

- `smp_ca_sum` (`hooks.S`): the stack offset (stock's `add.l 76(%sp)` plus the return address), the registers it
  may use, and `coldfire.py`'s two `_need` checks either side of the site.
- `voice_locks` and the settings' second word: `mode_read` masks the low half (`guard.py:496`); the other readers
  of SETS take the third word (`sampler/program.py:3759`) and the fourth (`gen_park_asm.py:147`), not the second.
- `rec.c`'s naming changes (the t15 review's B11, C10, C11) are as asked; `test_naming.py` passes here.
- `SANITIZE_MASK`: a type of 31 or more reads bit 31, which is 0, and the assert holds the types under 31.
- The renderer's span and the MD graphics' new place: the assert leaves the graphics 8 KB where the comment says
  they are 6.8 KB. Nothing checks the blob's own length against 0x2000 (`pages.py:809`): one assert.
- `apopt.c`: arrival words (cost under 2^29, K = 6 in 3 bits, length under 4,096, offset under 2^20), the reuse of
  `prev` for the way back, the 8-byte reads inside the content. The repeat-offset code is free in every state
  because BIAS makes every real offset's first code 3 or more.

## Time and memory

**`docs/qa/LEDGER.md` had no row for any 0.62 build** (`grep -c "0.62"`: 0). Six test builds have gone out since
v0.61 with the engines rebuilt under them. This pass measured nothing; the row it adds (FASCIA 2 with FDBK) is the
build session's own `rprof`, marked so. What the tree states for
this release, quoted: `asmopt` 29,650 to 27,034 instructions over `fascia.asm` and `smp.asm` with FASCIA 2's
feedback (`89cafd00`); FASCIA 2's bodies with FDBK, ringing, 15,298 to 20,684 against t15's 16,020 to 24,570
(`fascia2-late-feedback.md`); the update file 139 KB smaller (`1a9d5d7d`); the renderer's area 8 KB larger. **Asked
of the build session: the ledger's row for t16 from its own `rcost`, and SMEAR's with the deadline (B5).**

## What nobody asked

**Subsystem taken: saved data and project changes**, by the charter's first rule (where trouble is reported): the
owner's own project came back with ERR on tracks nobody touched, and this release is the one that repairs it and
changes CONTROL ALL again. It was read as a slice: `heal.c` whole, CONTROL ALL's new path, the `heal` and `ctrlwide`
steps; not the pools, not the project switch. **Next in turn: FLEX and the recorder.**

A player with a project saved on 0.62-t4 to t14, on t16:

- loads it; some FM TONE tracks sound different again (defaults), with no word on the screen (B2);
- other tracks still carry what the old fault moved, in range and so unseen (B2);
- holds [TRK] and turns a knob on a FASCIA page: every other track's knob in the same place moves, FM TONE's ALGO
  on knob A among them. That is stock's CONTROL ALL and the owner's decision of 2026-12-25. It is the third
  behaviour in three test builds (t13 wrong settings, t15 nothing moves, t16 the same knob). **The post should say
  the rule in one line, and that a knob brushed while [TRK] is held to change tracks moves all sixteen, as on
  stock.**

### The questions

- **Does stock already have this, and is ours weaker?** CONTROL ALL is now stock's own loop with our page lookup
  answering for each track (`pages.py`, `wr_page`): the right way round, and `ctrlwide` holds a kit of stock
  machines to untouched stock turn for turn. Stock has no range check at a load, so `heal` has no stock equal.
  Stock's USB AUDIO sender resynchronises nothing either, but it sends 48 bytes where ours sends 756: B3.
- **Measured or assumed?** Assumed: P_NOM (B4); KNOB_FRESH (C5); TICK_SLACK 2,000 (comfortable); the 15-packet
  ring's depth against a real host (B3); the browser's memory (C2). Measured in the tree: the strike table
  (`jstrike`), SILT's 0.731, FASCIA 2's costs.
- **What fails with no sign?** `heal`'s repair (B2); a range dropped by `range_held` (`smp_dropped`, read by the
  gate only; C1); a block given a whole frame by F140 (B1); the USB ring's overrun (B3).
- **What was never tested because its author wrote the test?** `scenario_heal` writes the kit's layout with the same
  constants `heal.c` reads it with; the project's place is found independently (PROJECT against the two pointers),
  the load is not (B2, 3). `smrdl` moves the clock itself and has no failing control (B5). `multi`'s host never
  misses a microframe (B3).
- **A simpler way?** `pos_held` and `smp_ca_sum` exist because STRT, LEN and LOOP's records take the active
  machine's range (`fmt.c`, `smp_formats`). Three records of our own for the fine controls would leave stock's
  alone and need neither hook. Proposed, about two hours, not for this build.

### The users' reports and their causes

| report | cause |
|---|---|
| Q-R-43 a, FDBK sustains for ever | the loop rebuilt in this rc; **whether it still does is not stated or tested: B6** |
| Q-R-43 b, one patch differs between hits | t15's B7 (FDBK's edge with VARY, F129); F139 adds a cause on late blocks (B1); **partly unexplained** |
| Q-R-43 i, j, MORPH, TUNE do not move in a note | by design; the manual now lists what moves (`5f44450a`). Read: the list is there |
| FM TONE's ERR on untouched tracks | cause `wr_page` answering for the active track (fixed, `aa228239`); saved projects: `heal`, B2 |
| Q-R-13 fades | TAKEN-stability names F138's late block as "a likely part", rightly not claimed; F140 leaves the latest blocks as they were (B1) |
| Q-R-45, Q-R-46 (requests) | parked by the freeze |
| Q-R-10, Q-R-14, the v0.48 machine-switch video, the sample after CLEAR | not re-examined in this pass; **still unexplained** |

## Optimizations

None made: no bench here to measure one. Proposed: nothing new beyond "a simpler way" above.

## For the build session

1. F139 and F140: take trial BL or decline, in `TAKEN-stability.md` (B1).
2. The post: `heal` resets to defaults and repairs only ERR (B2); CONTROL ALL's rule in one line; USB MULTI's two
   symptoms and their cures (B3).
3. `link.c:1144`: `if (!dir_ok) return 1;` (C1).
4. `web_bundle.py`: the sections packed by `apopt.wasm` too, compared (C2); the node test not skippable in the gate.
5. `asmopt_concrete.py` as a gate part with a control (C3); `voicelock`'s and `smrdl`'s controls in the gate (C4).
6. `pages.py:809`: assert the MD graphics' length under 0x2000.
7. `docs/qa/LEDGER.md`: a row for t16.

## Not checked

- No gate step, runner scene or emulator scenario was run; nothing here is a measurement of the DSP or the ColdFire.
- The generated objects, and whether they regenerate unchanged (the auditor says they do on `9caf0f4a`).
- `um.c`'s code line by line, `um_stubs.S`, the nine sites' bytes (their test needs stock 1.11).
- `asmopt.py` beyond its header: its liveness and its symbolic check were not reviewed.
- FASCIA 2's `program.py` (the DSP side of the feedback), `hot.py`'s placement, JUNCTION's lighter strike table,
  `chorus`'s line cleared once, `emu_coupled_vtrack.py`, `emu_export_soak.py`.
- The sound of anything: no render was made.
- The bench's `feedback/LATEST.md` itself: the bench was not given to this run; QA's assessments of 12-24 and 12-25
  were read from the owner's project.

---

# Second part: the rc as it stands now (`70dd3663`), 2026-12-26

The task fired again on 2026-12-26 and no message had reached this run when it started. Every rc has a report; this
rc moved nine commits past the one reviewed (`8faca300..70dd3663`, the last at 00:02 New York time), so those nine
were read. **By reading only: no step, scene or test was run here, and no figure below is measured here.** Figures
are quoted from the tree with their place, or are arithmetic on the tree's own formulas and say so.

The build session's message reached this run after this part was pushed. It names the same rc and commit and asks for
`2fdbfba0..70dd3663` (MORPH live, STRIKE_TO_HARD and STRIKE_ROOM_OWN, NEWEST_KEPT). That range is inside the one read
here: B7, B9 and C8 are its three subjects; B8, B10 and C7 are on the commits before it, which no report had covered.

Read: the diffs of `guard.py`, `perc/program.py` (`mnm_ages`), `junction/program.py`, `fascia2/live.py`,
`fascia2/program.py`, `fascia2/slot.py`, `heal.c`, `link.c`, `pages.py`, `sharc_waverider_m5.py`, `emu_mirror.py`,
`test_lock_order.py`, `test_fascia2_morph.py`, `TAKEN-v0.62-t16.md`, `TAKEN-stability.md`, `LEDGER.md`,
`fascia2-late-feedback.md`, `stage2.md`; around them `guard.entry`, `budget_strike`, `sooner`, `if_crowded`,
`a2filters._admit`, `live.mode_coefs` and `Modes.retune`. Not read: `web_bundle.py`'s change, `test_apopt.py`'s,
the regenerated objects (`fascia.asm`, `perc.asm`, the two json files).

## Headline

**Nothing in the nine commits could damage a unit.** One new call into stock from `heal.c` (B10) is the only new
contact with stock's code; it is the call stock's own setter makes and the scenario fails without it.

**What a player would meet, most important first:**

1. **The strike rule of every machine changed an hour before the rc, on one run each of two patterns (B7).** The
   halfway line and the 40,000 cycles of room are gone for all machines. The 8-track pattern lost 3 notes where it
   lost 5; the 12-track pattern lost 13 where it lost 12; the columns with the effects at rest were not run.
2. **MORPH now moves during a note, and its cost under load is in no scene and no ledger row (B9).**
3. **The effects' filter slot is given up to 41,667 cycles more on a late block, not the 7,500 the ledger of
   decisions records (B8).** The band was widened in the same commit that wrote the 7,500.
4. **`heal` now looks at the playing kit for as long as the unit is on (B10).** Still nothing on the screen.

## Findings

### B7. `STRIKE_TO_HARD`, `STRIKE_ROOM_OWN`: two measured protections removed for every machine, on thin evidence

`guard.py:294-299`, `:1229-1238` (`budget_strike`), `:1391-1398` (`sooner`); `fascia2/slot.py:160`;
`junction/program.py:2656`; `LEDGER.md:128-134`; `TAKEN-stability.md:655`.

- **What the evidence is.** `LEDGER.md`: one run each, 1,000 blocks. 8 tracks with the effects in use, 5 lost to 3
  of 48. 12 tracks, 12 to 13 of 72. With the effects at rest: "not run", where the rows before it are 0 and 3. So
  the change is shown to help one pattern by two notes and to cost the other one note, and the common case (effects
  at rest) is not shown at all. `lsoak` is not a gate part (`gate_sharc.py` has no such name), so the gate will not
  show it either. **Asked: the two at-rest figures before the gate, and each pattern on more than one seed.**
- **What was removed, and for whom.** The halfway line carries its own measurement in the comment still there
  (`:1234`: "a strike against HARD itself ran our part 9,000 cycles past P - TAIL at K 3", `fsingle`). FASCIA 2,
  SILT 2, STRATA and JUNCTION already took the half back in their floors (`floor_to_hard`, JUNCTION's `guard_expect`),
  so for those four nothing moves but TRIG_ROOM. **For every other machine the strike's line moves out by half of
  HARD - LIMIT in this commit**: FASCIA 1, SILT 1, ORGAN, LIGATURE, CONTOUR, SPALL, CONTACT, CHORUS, SMEAR, the
  sample machines, the MD machines. The commit names no scene for them. The reason given ("all of the walk's have
  a deadline check now") says what happens when the expectation is too low: the strike's own deadline ends it on
  its strike block. That is the click the auditor's F137 describes, where until now the note waited one block
  (TRIG_KEPT: "a hit 0.7 ms late in place of none"). **Asked: for each machine in that list, where its strike's
  expectation comes from (a measured floor, or the last cost grown), and one scene at the unit's K with a short
  frame that strikes it; or the switch on for the four machines alone.**
- **Read and right:** `STRIKE_ROOM_OWN`'s arithmetic. After `budget_strike` R9 is the expectation plus LIMIT less
  max(HARD, LIMIT); `sooner` adds max(HARD, LIMIT) - LIMIT back, so R12 is min(the room, the expectation). With the
  switch off the halving is kept on both sides.
- **Simpler (the charter's question):** with both switches on, `sooner` leaves a strike out when now is past
  HARD less min(40,000, its expectation), and the walk's own test leaves it out when now plus its expectation is
  past HARD. Below 40,000 these are one line, tested twice; above it `sooner` is the weaker. TRIG_ROOM now decides
  nothing the walk's test does not. One mechanism would do, and gives instructions back on every trigger block.
- The scenes moved with the rule: `jbusy`'s control from 212,000 to 242,000, `dstrike`'s line from HARD. Both say
  why. `fsingle`'s own lines were not touched; it is a gate part and holds "our part ends by P - TAIL" at K 1.3,
  for FASCIA alone.

### B8. `a2filters`: the margin on a late block is the lateness / 8, and the band is now half a frame

`a2filters/program.py:407-411`, `guard.py:393`, `:464`; `TAKEN-stability.md` (report 74: "left (7,500 cycles wider
on a late block)").

By reading. `_admit` holds a filter slot to LIMIT + PERIOD / 8. Since `96684057` PERIOD is the length as read, and
the same commit widened the band from 0.9..1.1 of a frame to 0.5..1.5. On a block that starts x late PERIOD reads
666,667 + x, so the slot is given x / 8 more than on time, in the block that has x less. The 7,500 is 60,000 / 8,
the old band's edge. At the new edge it is 41,667; at 100,000 late, 12,500. LIMIT on that block is built from what
is left of the frame (`:466-469`), so the quantity that belongs here is the same one, not PERIOD as read and not
P_NOM. **Asked: `_admit` reads what `entry` built LIMIT from (one more word, or P_NOM / 8 as the lesser fix), or
the decision is recorded with the right figure.** The block after a late one reads short and is safe.

### B9. FASCIA 2's live MORPH: the model is sound; its cost under load is nowhere

`fascia2/live.py:424-437`, `fascia2/program.py:577-594`, `:2032-2040`, `test/test_fascia2_morph.py`.

- **Read and right.** The mode's frequency is clamped at 0.45 of the rate inside `mode_coefs`, so a mode morphed
  upward cannot leave the stable range. The note's material is kept at the strike (`mt`), and the test spoils the
  shared work word to prove it. `mo` and `mt` are written only for bodies with modes, in words a body of modes does
  not use. LIGHT notes and the wrap from the last material to the first are in the bit-for-bit test. The drift of
  3,000 moves is measured by the test (a third of a cent).
- **The cost.** The commit: "1,200 to 1,600 instructions on a block it moves". An LFO on MORPH moves it on every
  block, for every voice of the track, and each of those blocks also runs the retune of every mode, which a patch
  with BEND 0 and WATR 0 never ran before. Sixteen voices: 19,200 to 25,600 instructions a block before the retune.
  The ledger's FASCIA 2 row is `8faca300`'s, before this commit. No runner scene moves MORPH (the only test is the
  unit test, one voice). **Asked: one `rprof` row, MODAL and COUPLED with MORPH moving on every block, and the
  12-track pattern once with an LFO on MORPH.** A knob turned by hand raises every voice of the track in the same
  block; whether the guard's growth margin covers that step is the thing to see.
- **For the post:** decay and level stay as struck, so a note moved to MORPH 127 is not the note struck at 127.
  MORPH is live on MODAL and COUPLED only.

### B10. `heal`: B2.1 and B2.2 taken; what the fix adds

`csrc/sampler/heal.c:8-12`, `:30-31`, `:64-65`, `:83-87`; `scripts/emu_mirror.py:372-398`.

- The call is narrow: only for the playing kit, only on a value already judged out of range, and the scenario
  checks all sixteen voices and fails without it. Right.
- **The playing kit is now read every 128 passes of the UI loop for as long as the unit is on.** Until now a value
  was changed only after power-on or a project load. Two questions the tree does not answer: how long 128 passes are
  (a loaded sound plays the spoiled value until then; no figure in the file), and **whether any sound that is not
  the old fault's holds one of these four out of range**. The file's ground is one clean stock project ("no factory
  sound has one of these four"). A sound from the +Drive that does would be changed every time it is loaded, with
  no sign. **Asked: the same scan over the factory +Drive sounds, or the line on the screen that was declined.**
- The scenario spoils the kit and the running copy by hand "as a reload does it". No reload ([FUNC] + [NO], a sound
  from the +Drive) is run.
- Small: the comment gives 0x40037C3E and the define 0x4002585A; one sentence should say which is the setter and
  which the call.

### C7. The roll-back of `TICK_LEFT` no longer stores PERIOD

`guard.py:463-472`. The store moved inside `elif PERIOD_CAP:`. With TICK_LEFT off and PERIOD_CAP None ("as before",
`:397`) PERIOD is never written: `a2filters._admit` reads 0 as "length not known" and runs every slot, and
`if_crowded` places the last frame at MARK0. The owner's rule is that the switch puts the old behaviour back.
One `else: p.st(PERIOD, 9)`.

### C8. `NEWEST_KEPT`: read and right, one thing to say

`perc/program.py:479-535`, `test_lock_order.py`. R15 carries LASTBITS and is shifted with R14; nothing else in the
loop uses it, and the DSL's scratch is saved around its use. The class is the held locked voices', by age, and the
unit test's `place` says the same. To say in `TAKEN-stability.md`: LASTBITS stands until the next strike block of
any machine, so a held note keeps that class for as long as nothing else is struck, and a chord struck in one block
keeps it for all its notes. Both follow from the owner's order; neither is written down.

## Time and memory

Not measured here. `LEDGER.md` gained three tables from the build session's runs (quoted there as such). Missing
from it for this rc: FASCIA 2 with MORPH moving (B9); the notes lost with the effects at rest after STRIKE_TO_HARD
(B7); the DSP bytes MORPH's routine and RETS 31 took.

## What nobody asked

The first part took its subsystem and the users' reports on 2026-12-25; this part did not take another. The bench
repository was not given to this run. Next in turn stays as the first part says.

## For the build session

1. B7: the two at-rest figures; the list of machines whose strike line moved, each with its scene.
2. B8: `_admit`'s margin from what is left of the frame, or the figure in `TAKEN-stability.md` put right.
3. B9: the `rprof` row and one pattern with an LFO on MORPH.
4. C7: the `else` in `guard.entry`.
5. B10: the scan of the +Drive's factory sounds; the comment's two addresses.
6. `guard.py:1234`: the halfway line's comment now sits under a switch that turns it off; say there what replaced it.

## Not checked

Every scene and step (none run). The regenerated objects against their generators. `web_bundle.py`'s new check.
Whether `fsingle`, `jbusy`, `dstrike`, `flock`, `lights`, `latevoice` and `heal` pass on `70dd3663`: the tree says
so, this run did not see it. How any of it sounds.
