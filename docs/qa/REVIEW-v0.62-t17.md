# Release review: v0.62-t17 (`rc/v0.62-t17`, `3062d49b`)

Reviewer's pass of 2026-12-27, before the gate. Advisory: the build session decides every item.

**How it was done: by reading, with three small runs. In two parts: the diff first (`8cb2c372`), the subsystem after.** The build session's message reached this run after both parts were pushed; it names the
same rc, commit and base (`rc/v0.62-t17`, `3062d49b`, source `9501124d`), so nothing of the release is outside what was read. The last released tag `v0.62-t16` is a release commit on
`main`; the diff read is `rc/v0.62-t16` (`9501124d`) `..` `3062d49b`, 14 commits, and the four commits of t16 that
came after its review's second part (`70dd3663..9501124d`) by their titles and the auditor's report 77, which read
them. This session has no stock firmware, no emulator, no selas and no bench repository (it is not in this session's
reach; the users' reports were read from QA's assessment of 2026-12-26, by id). **No gate step and no runner scene
was run. Every figure below is quoted from the tree or from the auditor's report 77 with its place, except those
under "Run here".**

Read whole: the diffs of `guard.py`, `sampler/program.py`, `smear/stage.py`, `a2filters/program.py`, `pools.c`,
`fmt.c`, `rec.c`, `ship_gate.py`, `gate_sharc.py`, `web_bundle.py`, `pattern_heard.py`, `SCOREBOARD.md`,
`LEDGER.md`, `sampler.md`; `test_guard_chord_wait.py`; `emu_pools.py`'s scenario 16; `guard.keep_triggers` and
`guard.skipped` as they stand; `perc/program.py`'s reader of LASTBITS; `pl_boot`. Skimmed: `emu_samp_knob.py` (its
header), `step_smpfull` (its clock). Not read: the generated objects, `patcher_pyodide.mjs`, `lsoak`'s new replays.

**Run here** (host Python 3 and gcc; the two programs are in `docs/qa/data/`):

- `test_guard_chord_wait.py`: 7 passed.
- `t17_after_wait_cases.py`: `guard.skipped` and `keep_triggers` in the DSL's run mode, nine cases, each beside
  `AFTER_WAIT = 0` (B2, B3). The same nine on a scratch copy with one line changed (B2's variant).
- `t17_fx_add_host.c`: `pools.c`'s `fx_add`, cut out as it stands, against a map of sectors under gcc's address
  and undefined-behaviour checks, eight runs up to 48,768 entries (B5).

## Headline

**Nothing read could damage a unit.** No bootstrap, updater or flash path is touched. `pools.c` only reads the
+Drive in its new code (scenario 16 checks that DN2 mk2's lists are never written). One thing is in the data class
and narrow: where the device refuses a read of mk2's lists at power-on, RIFT goes on as if mk2 had no banks (B5).

**What a player would meet, most important first:**

1. **The auditor's report 77 is not in the tree, and what it found ships (B1).** A sample note struck over the
   sounding one (a hat or a break played faster than its length) leaves the next block silent, and near the edge is
   a click and nothing, in a band of ENTRY 13,000 cycles wide on GUARD SAFE, if the unit's clock is the one the
   build's own `smpcost` uses. `smpfull` cannot show it: its clock is instructions alone. The fix on offer is 20 bytes.
2. **`AFTER_WAIT` also takes notes that were never taken before (B2).** A held note with no other note near it,
   left out six blocks in a row inside eight blocks of its own strike, is now stolen: silent until its next note.
   On 0.62-t16 it was never stolen (`STEAL_HELD_OTHER`, 2026-12-19). That is the Q-R-13 case: a pad over a full
   stock frame. Run here.
3. **The count of lost notes was wrong until last night, and on the right count the instrument still loses a lot
   (B4).** `SCOREBOARD.md`'s correction: 0.62-t16 with the effects in use lost 10 of 48 notes on 8 tracks and 31 of
   72 on 12, where 3 and 13 were reported. t17: 7 of 48, and 13 of 48 in the first 749 blocks of the 12-track
   pattern. One run of one pattern each. Four trials were decided on the wrong count and are not judged again.
4. **DN2 mk2's banks are kept from use, with no word on the screen (B5).** RIFT's room for samples gets smaller
   by what mk2 holds; a load that fitted on t16 can be refused on t17 and nothing says why.

## Findings

### B1. Report 77 (F143, F144, its trials BP and BQ) is neither taken nor declined, and `SMP_FIT` ships

`src/dnfw/sampler/program.py:2057-2061`, `:3643`; `src/dnfw/perc/guard.py:1025-1035` (`to_hard`);
`scripts/sharc_waverider_m5.py` (`step_smpfull`); `docs/qa/TAKEN-stability.md`.

The auditor's seventy-seventh report (2026-12-26 afternoon, on `wip/smp` `0cb89f57`, which is under this rc) is the
project doc `claude/AUDIT-rift-stability-c5dffbb8-right-f144-...-2026-12-26.md`. `git grep` for F143 and F144 in the
rc: nothing. `TAKEN-stability.md` ends at report 76. It is the same gap as 0.62-t16's B1.

- **F143.** A sample voice struck over itself renders twice on that block. The strike is asked 30,000; the block
  after is asked 1.25 x the doubled cost. The auditor's rows, one ONESHOT track, GUARD SAFE, on the clock
  K x (instructions + memory): at ENTRY 222,000 (`smpfull`'s own figure) blocks 21 and 35 silent; at 227,500 the
  second note is heard on one block and stopped for 13. The band is about ENTRY 216,000 to 228,700 in that scene.
  The owner's own project reads ENTRY 222K on the FUNC line (CLAUDE.md, the open bugs).
- **`smpfull` holds it on one clock only.** Read here: the scene's clock is `K * steps_n`
  (`step_smpfull`, `clock` and `at_perc`), instructions alone. On that clock the block after is asked 28,379,
  1,621 under the 30,000 (report 77), which is why it passes. `smpcost` and `rcost` in the same tree count the
  pool's reads; on that clock a note over a sounding one costs 34,300 to 34,530 where 30,000 is asked, and the
  voice has no deadline of its own, so that is how far past HARD it can end (our part still about 14,900 inside
  the line, the auditor's figure).
- **F144.** GUARD OFF refuses a light FASCIA 2 strike that SAFE plays, between about ENTRY 221,000 and 236,000.
  Testers turn GUARD OFF to get notes back.
- **Its trials:** BP (4 instructions, 20 bytes in `smp`: half the measured cost kept after a block that rendered
  twice; its rows show no silent block) and BQ (2 bytes in `fascia`). Both assembled and run by the auditor; BQ is
  not measured on STRATA, SILT, JUNCTION or FASCIA 1.
- **A name used twice.** `guard.py:320` and commit `74c9e17b` call `AFTER_WAIT` "trial BP". The auditor's BP is the
  other thing above. Whoever reads "BP taken" in a ledger will not know which. Asked: `AFTER_WAIT` under its own
  name in the tree.
- **Asked: decide F143 and F144 before the gate, in `TAKEN-stability.md`; if BP (the auditor's) is taken,
  `smpfull` on the memory clock at 222,000 and 227,500 with the skips counted, as report 77 proposes.** If neither
  is taken, the post should say that a retriggered sample can drop out on a heavy project, so testers name it when
  they hear it.

### B2. `AFTER_WAIT` sets the steal count to six where it was "never"

`src/dnfw/perc/guard.py:2262-2267` (`skipped`, `after`).

`after()` runs last and stores `R10 = AFTER_WAIT` for any slot of the last chord while the strike window is open.
It raises 2 (a released note, a held note beside others) and 3 (SILT, JUNCTION) to 6, as the commit says. It also
**lowers `STEAL_AT` (2^30, never) to 6**: a held note whose strike block struck no other slot. `STEAL_HELD_OTHER`
exists for that case (`guard.py:318`: "one held bell, no other note, stolen 2 blocks after its own strike ... a NEW
note needs the room"). With `AFTER_WAIT` the bell is stolen again, four blocks later than in the fault of 12-19.

Run here (`docs/qa/data/t17_after_wait_cases.py`; the block on which the slot is stolen, counted from its first
left-out block; None: not stolen in 40):

| case | `AFTER_WAIT` 6 | 0 (0.62-t16) | 6, with the one line below |
|---|---|---|---|
| a held FASCIA note alone, left out from its strike block | 6 | None | None |
| the same, it ran three blocks, then left out | **6** | **None** | None |
| a held JUNCTION voice alone | 6 | 3 | 6 |
| a released FASCIA note of a chord of four | 6 | 2 | 6 |
| a held JUNCTION voice of a chord of four | 6 | 3 | 6 |

(The first row is a note re-struck every block by KEPT; `KEEP_MAX` drops it at six either way. The second row is
the finding: a note that sounded, with nothing else struck.) The window is 8 blocks and the wait 6, so the note must
be left out by the third block after its strike and stay out: a frame that is full for 4 ms. That is what a heavy
stock project does to a pad (Q-R-13: "ENTRY 222K, WORST 3K"), and what a late block does to anything.

**The one line** (not committed as a change: its effect on LOST cannot be measured here):
`p.ifz(11, "NE", lambda: (p.iconst(12, AFTER_WAIT), p.iop(10, 10, "MAX", 12)))` in place of
`p.iconst(10, AFTER_WAIT)`. R12 is `of_last_chord`'s scratch there. One instruction more. It keeps every raise and
leaves "never" alone. `test_a_chords_note_waits[FASCIA]` then fails, because that test's chord note is the KEPT
case of the first row, not a note that sounded; the test wants a case that ran a block first.
**Asked: the second row as a test, and the pattern's LOST with the line in, before the gate.**

`skipped()` and `keep_triggers` alone were run, with the test's own helpers; the walk around them was not.

### B3. "The last chord" grows for as long as strikes come within eight blocks of each other

`guard.py:426-437` (`keep_triggers`, `struck_now`).

The high half of LASTBITS is carried over whenever the last strike was at most `STRIKE_QUIET` (8) blocks ago, and
the test reads LASTSTRIKE before it is renewed, so a run of strikes each inside 8 blocks of the one before never
opens a new list. Run here: sixteen strikes 8 blocks apart, one slot each, end with the high half `0xFFFF`; 9 blocks
apart, `0x8000`. And a voice struck 8 blocks before a new note, left out from the new note's block, is stolen on
block 6 where it was block 2.

For a player: 8 blocks are 5.3 ms. Tracks nudged against each other by a small micro-timing offset, a flam, a
strum, a fast roll: every voice in the run counts as "of the last chord", is eased and waits, including the oldest,
which the owner's order (2026-12-11, 2026-12-25) gives up first. The measured gain (10 to 7) is on a pattern whose
eight tracks strike on one block; nothing measures a staggered one. **Asked: the list's age bounded (a new list when
the first strike of the run is more than `STRIKE_QUIET` blocks old), or one staggered replay in the scoreboard.**

### B4. The scoreboard's correction: what it means for this release

`docs/stability/SCOREBOARD.md` (the two entries of 2026-12-26), `scripts/pattern_heard.py`.

- **What the build measures now.** t16, effects in use: 10 of 48 lost on 8 tracks, 31 of 72 on 12 (reported until
  last night as 3 and 13). t17 (`bp`): 7 of 48, and 13 of 48 in the first 749 blocks on 12 tracks. So with
  `AFTER_WAIT` about one note in seven is still lost on the 8-track pattern and more than one in four on the 12.
  The tree says why for 8 (a true shortage: the eighth voice needs 15,000 and 11,500 that are not there). The post
  for testers should carry these figures, not "fixed".
- **The 12-track figure cannot be set beside t16's.** 13 of 48 over 749 blocks against 31 of 72 over the whole
  pattern. Asked: the whole pattern on t17, and `rt` (effects at rest), which t16 has (0 and 10) and t17 does not.
- **One run, one pattern, one ENTRY.** A move of three notes in 48 decided a release's main change. The pattern has
  no seed but ENTRY's (TAKEN-v0.62-t16, B7). Asked: three ENTRY figures, so the difference is seen against the
  run-to-run spread.
- **"Trials turned down or taken on the old count (BM, BN, `light`, `opt`) are to be judged on the new one."** They
  are not, in this rc. BN is `NEWEST_KEPT`, which is on. Asked: each of the four, one line, on the new count, in
  `TAKEN-stability.md`.
- **The worst end moved outward.** 292,501 and 294,381 before, 296,554 and 297,415 with `AFTER_WAIT`; HARD is
  292,710, the line 318,667. The eased WHOLE lets a voice begin that its engine's deadline then ends: 3,844 and
  4,705 past HARD now, where the 8-track pattern ended inside HARD before. Inside the line by 21,000. Said here
  so the ledger has it.
- **The counter that was wrong was written by the session that read it, and its replacement has no test.**
  `ran()` rests on three words of the trace (`stolen`, `strikes`, `skipmask`) and the same reading of them that
  went wrong before. Asked: a test with a hand-made trace (a note stolen two blocks after its strike; a note left
  out under AUDIBLE_COST; the harness's restart), and one check that does not use the guard's words at all: the
  track's buffer peak on the blocks `ran()` calls heard and on those it calls lost.

### B5. DN2 mk2's banks B, C, D: what a refused read does, and what the player is told

`csrc/sampler/pools.c:537-643` (`fx_add`, `fx_hok`, `fx_scan`), `:1034`, `scripts/emu_pools.py` (scenario 16).

Read whole. The write side is clean: nothing writes mk2's sectors, and the scenario watches for it. `fx_add` was
run here on the host: 0 named sectors missed in eight runs (300 to 48,768 entries), the extents sorted and apart,
never more than 448. What is left:

- **A refused read is taken as "mk2 has no list".** `fx_scan` goes on (`continue`) when `BLK_READ` fails for a
  header or a bank's directory. Right after its call in `pl_boot`, RIFT's own rule (v0.36, K-A1): "a list the device refused to
  read is not known to be gone: the pools are off for this power-on ... so nothing takes its frames". For mk2's
  lists the same refusal leaves its samples free to be loaded over for that power-on. Narrow (the device must
  refuse a read), and t16 kept nothing at all, so this is not worse; it is the hole that remains. Asked: a refused
  read in `fx_scan` treated as K-A1 treats it, or counted and said.
- **An entry that runs past the pool is skipped, and not counted** (`if (n > POOL_BYTES - lo) continue;`). RIFT's
  own lists count such entries (`smp_pl_res_bad`, v0.51 H5). The comment above says "more is kept from use, never
  less": keeping `lo` to the pool's end would be that. One line.
- **Nothing on the screen, three ways.** (1) The room for samples is smaller by mk2's banks; a load or a take that
  fitted on t16 is refused or placed elsewhere with no word of mk2. (2) `smp_pl_fx_lists` and `smp_pl_fx_n` are
  read by the gate only. (3) When the table of 448 extents is full the smallest gaps are closed for good and
  nothing counts it. Run here, a pool of 96 MB with entries placed at random (not a real +Drive: mk2 packs its
  samples): 5,000 short entries end with 448 extents and 65.8 MB kept beyond what was named; 3,000 long ones lose
  nothing. Asked: one count of gaps closed, and the room kept for mk2 on RIFT SETTINGS or the FUNC line.
- **An overlap that already happened is not looked for.** A RIFT sample loaded on t16 or before may lie on a bank
  B sample of mk2's. `smp_pl_clash` only guards new places. One pass at power-on over the image's directory against
  the new extents would count them, and the post could then say what a tester who uses both should check.
- **Every list in scenario 16 was written by the scenario's own packer** ("as mk2's pools.c writes them"), from the
  same reading of mk2's layout that `fx_scan` was written from. The one independent fact is mk2's reply (project
  doc of 2026-12-26). Asked: one +Drive image written by mk2's own emulator step, read by RIFT's.
- **Power-on time.** Up to 256 header reads and 384 directory reads more, and `fx_add` over up to 48,768 entries.
  Not measured. Asked: the ColdFire emulator's instruction count for `pl_boot` with 128 lists against none.
- `fx_hok` checks the header's own sum, not the body's (h[5]); it leans on "written last". An entry of a torn body
  is range-checked, so the worst is room kept that need not be. Read, fine as a decision; one sentence in the code.

### C1. SAMP's knob: stock's entry is changed while a sample track is active, and three things follow

`csrc/sampler/fmt.c:1083-1110`, `csrc/sampler/rec.c:2314-2383`, `scripts/ship_gate.py:5355-5357`.

- **CONTROL ALL from a sample track.** The DT2 type sits in record 256's entry for as long as a sample machine is
  the active track. `ctrlwide` compares stock machines to untouched stock turn for turn only with a stock machine
  active (`--active 0`); its run with ONESHOT active checks the way each setting went, not how far. If a stock
  machine has a setting on record 256, [TRK] + knob D from a sample track moves it by the DT2's type. Asked:
  which stock settings use record 256, and that turn compared in amount.
- **`samp_in` is the only memory of what is in the entry.** If stock ever writes that entry again (a project load,
  a kit reload), `samp_in` still says 1 and the type is not put in until a stock track has been the active one.
  The same pattern as `pos_type` (v0.4x), so likely safe; `sampknob` does not load a project between its steps.
- `e_acc` (the twelve counts from slot 127) is one counter for all tracks and is not cleared by a turn back: eleven
  counts on one track and one on another inside two seconds go to the buffer. Small.
- The step's text says "eight counts stay, sixteen are on the first FLEX buffer"; `sampler.md` says "after twelve
  counts". Both true; the manual wants one of them. "Not run on a unit" is said in the doc: good.

### C2. `SMR_FIT`: the comment's figures are on two clocks

`src/dnfw/smear/stage.py:397-402`. "A fresh strike costs 7,300 (PLAY) and 9,400 (GRN ...), 28,600 for PLAY with
the slow memory counted": the floor, 32,000, is 12 % over the one figure given on the memory clock, and GRN's
strike on that clock is not given. SMEAR has its own deadline, so nothing runs late; a strike priced too low is cut
instead. The auditor lists SMEAR's cost word after a note over a sounding one as not measured (report 77, item 4).
Asked: GRN's strike with the memory counted, beside the 32,000.

### C3. What came without its scene or its page

- `AFTER_WAIT` changes `keep_triggers` and three places in the shared walk and comes with a unit test in the DSL's
  run mode. No runner scene strikes a chord that waits, so the DSP is held to the model there only where other
  scenes happen to pass. Its design is not in `docs/stability/stage2.md`, which `guard.py:320` names for it (the
  page has trial BM, "not taken", and stops).
- `a8811700` (the t16 review's B8) has no late-block scene for the filter slots' margin. Read: it mirrors
  `guard.entry` (`min(P, 2 P_NOM + 2,000 - P)`), right.
- `of_last_chord` in run mode sets the bit as `1 << (16 + (t & 15))`; the SHARC's shift does not wrap. The same
  only while the slot is under 16. One assert where `t_word`'s range is known.
- `LEDGER.md` has the mixed pattern's row and no row for t17: `AFTER_WAIT`'s instructions on a block with no strike
  (the window test runs on every left-out voice) and its bytes are not stated anywhere.

### Read and found right

- `held()`'s compare of LASTBITS' low half (both sides shifted up 16), and `perc/program.py:480-535`: NEWEST_KEPT
  reads bit u by shifting right once a slot, so it sees the low half only, for sixteen slots.
- `keep_triggers`: R12 is named as clobbered; the OR of the high half and the store order.
- `chord_or_margin` and `in_window`: the registers they overwrite are loaded again before their next use.
- `whole_after`: a quarter of the cycles off, twice at most (`EASE_AT`), the stamp's bits untouched
  (`test_its_whole_is_eased_twice_and_keeps_its_stamp` says 9/16; it passes here).
- `pools.c`'s asserts: the two tables lie between the sums and the staging, and RES_MAX has room for them.
- `web_bundle.py`: the packer check after the trace; the reason is in the comment and is right.
- `sampknob` has a control that must fail (stock's entry on ONESHOT) and `smpfull` one (270,000: silent); scenario
  16 has two lists that must be read as void (an older copy, another generation).

## Time and memory

**Measured here: the DSP objects' bytes**, from `sharc_code.json` at `9501124d` (rc t16) and `3062d49b`: `fascia`
126,514 to 126,782 (+268), `perc` 10,810 to 10,868 (+58), `smp` 24,012 to 24,034 (+22), `a2f` 6,134 to 6,146 (+12),
`smear` 7,542 to 7,550 (+8); the rest unchanged; 186,364 to 186,732 in all (+368). The image's room was not counted.
No cycle was measured. Quoted: the mixed pattern (`LEDGER.md`), 15 lost (12 never heard) on t16, 3 (0) with
`SMP_FIT` and `SMR_FIT`, worst end 294,116 of 318,667; the image had 34,047 bytes free at `0cb89f57` (report 77).
**Asked: t17's ledger row, with `AFTER_WAIT`'s cost on an idle block and its bytes.**

## What nobody asked

**Subsystem taken: FLEX and the recorder, the next in turn** (QA's assessment of 2026-12-26 has no new RIFT
report to choose by). **Second part of this report, pushed after the first.** It was read as a slice, not whole:
`csrc/sampler/rectrig.c` to line 860 (the recorder trigs, the planner, the frame handler, the buffers), the lock
store's write in `csrc/slides/slide.c`, `docs/rectrig.md`, and how a voice plays a take
(`sampler/program.py:608-622`, `:1560-1580`). **Not read: `rec.c` (the manual recorder and its screens, 3,000
lines), the DSP's recorder, MUTE SRC's body, the LEDs, FUNC + YES's save.** Nothing was run. **Next: the rest of
this subsystem (`rec.c`, the DSP's recorder), then the link and the loader.**

A player with two FLEX tracks, from the seat:

- **P1 (B). A recorder trig that is refused says so only on that track's own RECORDER page.**
  `rectrig.c:406-409`, `smp_page.c:3404`. There is one recorder. Two FLEX tracks on two buffers with a trig on the
  same step: the first records, the second is refused (BUSY) on every pass, and unless the player has that track's
  RECORDER open the loop simply never changes. The same for NO ROOM and TOO SHORT. `rt_refused` counts them for the
  gate alone. The file's own header names the Octatrack as the model; there each track has a recorder, so a player
  who knows it will place trigs on both. And `docs/rectrig.md:99` says the opposite of the code: "a trig on one
  buffer while another's take runs cuts that take"; since v0.49 it is refused. Asked: the refusal's word where the
  player is (a short line on any page, or the CPU mark's place), and the manual's line put right.
- **P2 (B). Takes are gone at a project change or power-off, and nothing says so at the moment it happens.**
  `rectrig.c:690-697`. By design and in the manual. But a player who records a loop, loads another project to
  fetch a sound and comes back has lost it with no word. No text for it was found in `csrc/sampler` (searched:
  UNSAVED, NOT SAVED, WILL BE LOST, TAKES). Asked of the owner: one line on the load's question when a buffer
  holds an unsaved take, or his word that this is as he wants it.
- **P3 (C). A take that is cut short keeps the step count it was asked for.** `rectrig.c:416-429`. `frames` is cut
  to 66 s (`REC_FRAMES_MAX`) and then to half the room planned; `rt_rsteps` and the DSP's word keep `steps`. FLEX
  itself plays a take as ONESHOT since v0.49, so there it is a loop with silence at its end and no word. A STRETCH
  machine on a buffer (v0.55) fits the take to its steps: a cut take is stretched by what was cut. When, by
  arithmetic only: R.LEN MAX on a 64-step pattern at 1/8x passes 66 s under 116 BPM (64 s x 120 / BPM), at 1/4x
  under 58; or any take when the recordings' area has less than its length free. Asked: the steps scaled with the
  cut, and READY's length shown as recorded.
- **P4 (C). A FLEX track of one step records once.** `rectrig.c:584`: a trig fires when the track's step
  changes; a one-step track's never does after PLAY's first. Small; one sentence in the manual or a wrap test.
- **P5 (C). The spent mark is written from the audio interrupt without a look at what the step holds now.**
  `rectrig.c:604-605`, `slide.c:404-434`. A one-shot trig is queued one tick before its take starts (`rt_late`,
  about 20 ms at 120 BPM). If the player takes the trig off in that tick, the take still starts and the step comes
  back as a spent one-shot. If it was the track's last trig, its record was freed, and `lock_set` then takes a new
  record inside the interrupt, while the UI may be half way through taking the same one for a p-lock: the one
  place found where the interrupt can change the shape of the pattern's lock table. It needs a key inside 20 ms.
  One line closes both: write the mark only where `sl_lock_get` still reads a one-shot.
- **P6 (C). The page a new session reads first describes a design that is gone.** `rectrig.c:1-36` and
  `docs/rectrig.md` still tell of two halves a buffer, Q.PLAY and a STRETCH voice; v0.49 made it one buffer, heard
  as it records, played as ONESHOT. `rt_qplay`, `rt_pend`, `rt_pfrom`, `rt_plen`, `rt_pt0`, `rt_pfr` and half 1 of
  every buffer are still carried. A cleanup for after the freeze; the header's first paragraph now.

Read and found right in this slice: the planner's three words are written so that the interrupt, cutting in
between, reads a need of 0 and refuses (never a new place with an old room); a refused one-shot stays armed;
`rt_clear` puts a take back that began while it cleared; the take's floor (1,536 frames) is tested before the
room's cut, so a short R.LEN is called TOO SHORT and not NO ROOM (the v0.35 review's B5).

### The questions, for FLEX

- **Does stock already have this, and is ours weaker?** Stock's Digitone has no recorder. Against the two machines
  it is modelled on: the Digitakt II's recorder for the manual take (not read in this pass), the Octatrack's
  recorder trigs for FLEX, where ours has one recorder for all tracks (P1).
- **Measured or assumed?** Measured on a unit by a tester: the take's start one tick late less 3 frames
  (`LATE_LESS`, three tempi). Assumed: the 32 ms floor; the planner's 150 frames; MUTE SRC's hold of 300 frames.
- **What fails with no sign?** P1, P2, P3.
- **What was never tested because its author wrote the test?** Not answered: `emu_rectrig.py` was not read.
- **A simpler way?** P6: one buffer is one take; the halves' arrays can go.

### The questions, for the diff

- **Does stock already have this, and is ours weaker?** SAMP's knob is now the Digitakt II's own type on stock's own
  routine: the right way round. A voice steal: stock has none to borrow. mk2's banks: mk2's own reader is the model.
- **Measured or assumed?** Assumed or on one clock: a sample strike at 30,000 (B1); SMEAR's 32,000 (C2); the wait
  of six and the window of eight (chosen on one pattern, B4); mk2's layout (B5). Measured: the sample voice's costs
  on the instruction clock; `sampknob`'s counts in the emulator.
- **What fails with no sign?** A sample note's hole (B1); a note stolen after the wait (the CPU mark's rule was not
  re-read); mk2's banks not read, or read and taking room (B5).
- **What was never tested because its author wrote the test?** The LOST counter (B4); scenario 16's lists (B5);
  `test_a_chords_note_waits`, whose chord note is the KEPT case (B2).
- **A simpler way?** `AFTER_WAIT` adds a fourth count to the steal (2, 3, 2^30, now 6) and a second meaning to one
  word. A single rule would be: every class waits the same number of blocks while notes are being struck, and "never"
  stays never. That is B2's line.

### The users' reports and their causes

| report | cause |
|---|---|
| Q-R-43, MORPH during a note | built in t16 (its cost measured, TAKEN-v0.62-t16 B9); TUNE and BEND: the one rule QA asks for is not in the tree |
| Q-R-13 fades | the guard under a full stock frame; **B2 adds a way for a lone held note to end there** |
| samples silent on a heavy project | `SMP_FLOOR` 64,000 against LIMIT: fixed by `SMP_FIT` (the mixed pattern: 0 of 12 heard, now 12 of 12); **its retrigger hole: B1** |
| Q-R-10, MAIN records nothing with USB attached | a candidate since the auditor's F56 (stock's INT TO MAIN; `TAKEN-stability.md:212`), waiting on the owner's check on his unit; the recorder's sign for it waits with it. **Not confirmed** |
| Q-R-14, the v0.48 machine-switch video, the sample after CLEAR, +Drive previews loud | not re-examined in this pass; **still unexplained** |

## Optimizations

None made: no bench here to measure one.

## For the build session

1. F143, F144 and the auditor's BP and BQ: take or decline in `TAKEN-stability.md`; `AFTER_WAIT` under a name of
   its own (B1).
2. `guard.py:2265`: MAX in place of the store, with a test of a lone held note that sounded (B2).
3. The whole 12-track pattern and the at-rest runs on t17; BM, BN, `light`, `opt` on the new count (B4).
4. `fx_scan`: a refused read as K-A1; an entry past the pool kept to the pool's end and counted; a count of gaps
   closed (B5).
5. The post: lost-note figures as measured; a retriggered sample can drop out; RIFT's sample room is smaller on a
   unit that has mk2's banks B to D.
6. `stage2.md`: `AFTER_WAIT`'s section; the ledger's t17 row (C3).
7. `rectrig.c:605`: the spent mark only where the step still holds a one-shot (P5); `rectrig.md:99` and the file's
   header put right (P1, P6).

## Not checked

The generated objects against their sources (no selas here); every gate step and runner scene; the ColdFire chunk;
the patcher's page and `patcher_pyodide.mjs`; whether `guardmark`, `dcrush` and `qr12` still pass with
`AFTER_WAIT` (the tree says the step-by-step runs were green; not seen here); anything on a unit.
