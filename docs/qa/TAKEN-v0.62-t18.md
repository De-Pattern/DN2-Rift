# 0.62-t18 (`wip/t18`): what was taken, deferred, declined

## The Stability Auditor's reports 79 and 80 (read 2026-12-27)

- **F147** (SILT's first note late while its lines clear): **taken**, trial BS as `silt.live.CLEAR_WAIT = 2`: a slot clears two steps a block while a note waits (1: as before). By the unit tests the wait is
  12 to 13 blocks where it was 24. The auditor's full-frame row (the strike on block 65, on 53 with BS) has not been run again here. Two unit tests held the old 24 blocks as a number; they hold the new ones, and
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
- **"Click when switching" (F11): built on `wip/click`, not in this build yet.** The old machine's last sample is kept at the change (`guard.change_take`) and a straight line from it to 0 is added to the block
  after the new machine has run or been left out (`change_line`; `CHANGE_LINE`; 198 bytes). Scene `mswitch`: FASCIA to a stock machine under a held note, the line exact over stock's own output, the next block
  stock's alone (short run, 25 blocks, two clocks). **Left:** every scene that switches between two of RIFT's machines compares the change's block with the new machine's model and must expect the line; the sample
  machines, which run in a walk of their own; a stock machine to one of RIFT's.
