# 0.62-t18 (`wip/t18`): what was taken, deferred, declined

## The Stability Auditor's reports 79 and 80 (read 2026-12-27)

- **F147** (SILT's first note late while its lines clear): **taken**, trial BS as `silt.live.CLEAR_WAIT = 2`: a slot clears two steps a block while a note waits (1: as before). By the unit tests the wait is
  12 to 13 blocks where it was 24. The auditor's full-frame row, run again on `3ef4605a` (report 81): the strike on block 53, 65 before. Two unit tests held the old 24 blocks as a number; they hold the new ones, and
  the DSP still equals the model bit for bit in both.
  Its whole cure (a clearing slot tested to HARD) is **deferred**: it changes who is admitted on a full frame.
- **F148** (`wr_od` leaves -0 where stock leaves +0): **no change needed**. fxrest.asm and park.asm compare the absolute value, so no rest starts sooner or later for it (read, not run).
- **Report 79, section 3** (a pattern that wakes sixteen tracks' overdrives and sends in one frame): **taken**, `guard.chain_expect`; scene `chrest`.
- **`wr_op`:** holds; nothing to do.
- **The auditor's questions, by reading `guard.budget_sounding` (not run):**
  1. No rule keeps a clearing SILT slot out on purpose. The sounding voice's test (its last whole block's cost against HARD) needs a WHOLE that carries the machine's own stamp; a slot that has never run
     has none, so it falls to the ordinary test against LIMIT ("another machine's, or none"). A side effect of the general rule.
  2. By the same code a slot after a rest or a fade still has SILT's WHOLE, so it is tested on that against HARD and goes on clearing, as far as the kept window and the rest rule let it. To be confirmed with a run.
  3. The message was about `CHREST`; it is answered by report 80.

## The sample machines (the owner's focus after 0.62-t16)

- **"A sample after track CLEAR and reload does not trigger for a while": a likely cause fixed, `smp_order_live`; the report itself not reproduced.** The pool's loading order was worked out once, as a load
  begins, with the kit's sample tracks first. A track given its sample after that waited for the slot's old turn, behind the rest of the pool (about 0.7 MB/s), and a note on a sample not yet in is silent. Now the
  tracks are asked again before each slot. Gate step `pools`, 7b: of four samples the one asked for mid-load comes second; with the switch off, last.
  A sample already being sent is still finished first.
- **"Click when switching" (F11): fixed for a change away from one of RIFT's synth machines, `guard.CHANGE_LINE`.** On a machine change the old voice stopped from one sample to the next. Now its last sample is
  kept at the change (`change_take`), and a straight line from it to 0 is added to that block after the new machine has run or been left out (`change_line`; 198 bytes). Scene `mswitch`: FASCIA to a stock machine
  under a held note, four switches in two clocks, the line exact over stock's own output and the next block stock's alone. `organ`, `silt`, `strata`, `junction`, `spall`, `contour`: a switch between two of RIFT's
  machines, the new one still exact to its model (the runner reads its block before the line goes on). `organ` found a fault in the first version: the slot's number was lost and a changed track could be read as
  another machine for a block. The sample tracks' half: below, B1. **Left:** a stock machine to one of RIFT's.

## The Stability Auditor's report 81 (`3ef4605a`; decided 2026-12-27, 06:10 ET)

- **`CLEAR_WAIT`, `chain_expect`: hold**, SAFE and OFF, `CHAIN_WAS` poked with hostile values. Worst end 21,449 inside the line. Answer 2 on F147 (a slot after a material's fade clears on SILT's own WHOLE) confirmed by a run.
- **F149** (SAFE: a waiting SILT note's strike block is asked as a clearing block, 1,992 past HARD and 23,965 inside the line; a note that does not fit is heard for two blocks, then stolen): **deferred to the next build**, no unit risk.
  Question 2, the answer: the clear goes on regardless and only the strike block is asked. Making every waiting block a strike test would undo what F147 won.
- **F150** (GUARD OFF only: one audible block before a steal): **deferred**, small, and not on the default setting.
- **SILT's ring by material** (FIBER 17,158; SILT, SKIN, FLUID about 24,300 to 25,300 a block): taken as the figure for the voice caps.
- **Question 1** (a frame unpacked between our entry and stock's chain): **open**, not read. If it can happen the allowance comes one frame late, as it was before `chain_expect`.

## Lost notes, the forecast (2026-12-27, `7c5f30f7`: with `chain_expect` and `CLEAR_WAIT`; seed 1, 998 blocks, the three effects in use, stock's tail set 22,000 less)

8 busy tracks 0 of 48 (0.62-t17: 7), 8 with two sample tracks 3 of 48 (6), 12 busy tracks 15 of 72 (29); worst end 317,508 of the line's 340,667. The emulator only: a unit gets it if its own measure of stock's
tail falls as much (the FUNC line's `T`).

## The release review (`dcb84f9b`, on `3cf235f6`; decided 2026-12-27, 14:10 ET)

- **B1, taken.** The sample tracks' half is in: a sample track's last sample is kept in a word of its own (`guard.sample_keep`) and handed to the synth walk on the block its machine changes (`sample_hand`). `mswitch` now
  checks the sum too, the new machine struck on the same block: ONESHOT to FASCIA, to ORGAN, to a stock machine, and FASCIA to ORGAN, each a straight line over the new machine's own block, with a control. From a stock machine to
  one of RIFT's stays open. `CHANGE_FROM` is stored at every change, 0 too, so an old one cannot stay from an earlier slot.
- **B2: the post says "expected", names it a forecast and asks for the FUNC line's `T`: taken.** `CHAIN_WAKE` on the cost model: deferred.
- **B3, taken.** A refused read of DN2 mk2's lists is asked for once more (`pools.c fx_read`; gate step `pools`, 16c).
- **B4, taken** as a comment and a question to the tester; the report stays open.
- **B5, taken: right, and worse than sketched.** From EROD 1 on, a note with BRTH 0 was 12 dB quieter in its first millisecond and 7 dB in its first four. Now only a partial past its attack may slew, and never the first: the attack is the
  same to the bit at EROD 1, and the clicks stay as low (8 dB down at EROD 110, 5 at 60). In 0.62-t17 there is no slew, so nobody has heard it.
- **C1, C2, taken** (a note on I4; the save area's end asserted; `perc.asm`'s end already was).
- **C3, deferred:** `wr_op` runs under every stock machine in the parts `stock` and `a2f`, bit for bit against stock's image; its call sites are not counted.
- **C4:** the manual's line for R at the release.
- `load_order` and `order_live` as one routine; the loader's faster route: after the freeze.

## The Stability Auditor's report 82 (`377c8219`; decided 2026-12-27, 14:45 ET)

- **`change_take`, `change_line`, `sample_keep`, `sample_hand`: hold** for every old machine, SAFE and OFF, on a full frame, with `CHANGE_FROM` and `CHANGE_SMP` poked. (Read at `2c45f1c5`; since then only `CHANGE_SMP`'s address moved, to 0x200e27c0.)
- **F151** (to a stock machine, the track's last block as stock's chain left it is heard again under the line, and once more on the next block; 3 to 25 % of the old step): **deferred to the build after**, no unit risk. The fix has to
  leave a stock note struck on the change's block whole, which nobody has run yet. The post says changing machines "can still" tick only for stock's own; one line added: a faint tick can remain.
- **`if_crowded` after `sample_hand`:** one block's stale cost at most, one note's LIGHT or full. Left.
- **CONTACT and CHORUS** keep no last sample: CONTACT is out of the build; CHORUS to be looked at with F151.

## Found by our own part `dlall` before the gate (2026-12-27), fixed at the second try

- **SILT's clearing blocks while a note waits (F147's `CLEAR_WAIT`) took 22,574 to 22,592 cycles from the slot's admission to the walk's end; the part allows 20,833 (P/32) for a block with no deadline check of its own.** The firmware keeps
  26,041 there (`hard_margin`), so no block would have passed the line; the part's limit is kept as it is. The first fix (`94693113`: one step on the note's own block, two after it) was wrong: it moved the cost to the ten blocks after, which
  the part did not time (**the auditor's F152, right**; REVIEW D3 asked the same). Now a waiting note clears 768 words a block on every block, its own too: **18,439 to 18,464**, and `dlall` times two waiting blocks besides the note's own.
  The first note after a change to SILT waits 16 blocks where 0.62-t17 has 24 (12 with the costlier step). The model has the same rule, bit for bit. F149's figures were taken before this.
- **JUNCTION's `BACK_LEAN` and `COPY_TWO`** (docs/junction2-plan.md, 1g, 1h) go into this build: the DSP code changed and every part runs again in any case. Bit for bit; a held voice costs 1,136 cycles less a block. The lost-note forecast above is
  from before them (docs/stability/SCOREBOARD.md).

## The auditor's report 83 and the review's second pass (`3bf07927`, `8b5eb5b4`; decided 2026-12-27, 19:10 ET)

- **F152, D3: taken**, above. Not by naming the part's limit `hard_margin` (the auditor's first choice): a smaller step keeps the stricter one.
- **P1, taken.** One read the +Drive refused ended the pool's load, every sample not yet in silent until the next power-on or project change. The same read is now asked for again, eight times at most, a quarter of a second apart, then the load stops
  as before (`link.c read_refused`; gate step `pools`, 7c, with a sector refused for good as the control). In 0.62-t17 too; a possible cause of the report "a sample does not trigger for a while".
- **D1, the wording taken, the cure deferred:** EROD's clicks are lower only after a partial's attack; on a slow BRTH they stay during the swell. The post says so. The review's sketch (a slew from the switch until the level arrives) is for the next build.
- **D4, taken:** `test_back_lean` moves the knobs while the drum rings; the CYMBAL 2 count asserted.
- **D2:** SMEAR to a stock machine and FASCIA to ONESHOT were run by the auditor (report 82: exact lines); SMEAR to a synth machine as a pair in `mswitch`: deferred.
- **Report 81's fix for F149: withdrawn by the auditor;** the deferral stands.

## A tester's report on 0.62-t17: STRATA stops all sound (2026-12-27, 22:40 ET)

- **Cause, found in the published file:** `R9 = LSHIFT R8 BY -8, DM(I1, M6) = R3;` in STRATA's whole-number phases (`INT_PHASE`, new in t17) was assembled as `83be 8180 f898`, its count's upper four bits 0. All 366 of stock's negative
  shift counts have them set. It is the illegal instruction of `docs/waverider-dsp-compare.md` section 11, in type 6a: `fix_shift_imm` repaired the plain type 6b only, and Fresh Eyes 3's optimizer (since t16) puts shifts beside memory moves.
  The emulator does not read those bits, so every part passed. One instance in all our objects; none in t13, t15 or t16. **Not confirmed on a unit.**
- **Fixed (`e6749c8d`):** `fix_shift_imm` for type 6a; the optimizer never pairs a negative count; `check_widths.short_count` in the gate's `hwrules` step, its control t17's own instruction beside stock's form.
- `dtail` and `jstrike` failed at `6add5cdf`, for other reasons. `jstrike`: CYMBAL's expected cost was 19,000 for a strike of 12,827: 18,000 now. `dtail`: with seven drums struck at once at K 6.5 the TOM, given up at block 9 before
  JUNCTION's cheaper write-back, now misses two turns (blocks 4-5 and 8, faded) and plays to its next note. The rule allowed one missed turn; it allows a second while the drum is just struck (`STRIKE_QUIET`), nowhere else.

## The owner's report: the RECORDER waits on FLEX's Q.REC (2026-12-27), taken

- FLEX REC wrote its track's SRC, CHAN, R.LEN, GAIN and Q.REC into the RECORDER's own words, and nothing put them back. The four come back when FLEX REC closes (`rec.c rec_own_back`); a normal track's YES never waits
  (`rectrig.c REC_NEVER_WAITS`). PLEN in PER TRACK mode with no master length is a bar, where it waited for a step 0 that never came. Gate step `flexcore` has the case.

## The Stability Auditor's reports 84 and 85 (`a0d4ab32`; decided 2026-12-27)

- **Report 84: F152 is closed** (6add5cdf is its model to the bit). **F153** (silt.bench never moves BLOCKS) and **F154** (the runner's two clocks differ on SILT): deferred, the instruments' own; the owner's FUNC line with a SILT ringing settles F154.
- **Report 85:** no new finding, no block past the line in 15 runs; sixteen waiting SILT strikes end 29,858 inside it. **F149** (a strike that waited is let in though it does not fit, and is cut: silent, never past the line): still deferred,
  now first among the guard's items for the build after, as his figures make it heavier than was thought.

## The review's third pass (`1293163c`) and the auditor's report 86 (`8d3a465f`; decided 2026-12-28, 02:00 ET)

Both counted t17's instruction in the released objects and none left in `d2a8e8bd`. The auditor held all 43,804 of our instructions against stock's: no other of its kind; `0.62-t18` adds no instruction shape that stock lacks. No unit risk found.

- **E1, taken:** the post's first sound test is STRATA, monitors down; it says that the fix is not yet confirmed on a unit.
- **E5, taken:** `dtail`'s second missed turn is allowed for the TOM at K 6.5 with seven drums only. Every other drum and case is back on one.
- **E2, F156** (a reviewed list of the instruction shapes of ours that stock lacks, checked in `hwrules`): **the next build's first item.** Run by hand by the auditor on this commit: nothing new. A new gate step now would add nothing to that for this file.
- **F155** (four `ASTAT` saves in the reverb and the preview mix are assembled as MMASK: they save and restore the wrong register, unchanged): deferred to the next build, fix A (delete them, 24 bytes). No effect found; the two sites' stock code to be read first.
- **E3, E4** (the repair's unit test, a second control, `reader.json`'s exemption): deferred, with F156. The check refuses what the repair does not cover.
- **E8, report 86's question 2** (a YES in the very poll that FLEX REC closes still sends FLEX's settings): deferred, one frame wide. Whether FLEX REC leaves phase 0 while it is up: to be followed then.
- **E7** (the refused read's count carried to the next range): deferred. **E6:** right as read; the owner's FUNC line with a SILT ringing is still owed.
