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
  another machine for a block. **Left:** the sample machines, which run in a walk of their own, and a stock machine to one of RIFT's.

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
