# 0.62-t18 (`wip/t18`): what was taken, deferred, declined

## The Stability Auditor's reports 79 and 80 (read 2026-12-27)

- **F147** (SILT's first note late while its lines clear): **taken**, trial BS as `silt.live.CLEAR_WAIT = 2`: a slot clears two steps a block while a note waits (1: as before). By the unit tests the wait is
  12 to 13 blocks where it was 24. The auditor's full-frame row (the strike on block 65, on 53 with BS) has not been run again here. Two unit tests held the old 24 blocks as a number; they hold the new ones, and
  the DSP still equals the model bit for bit in both.
  Its whole cure (a clearing slot tested to HARD) is **deferred**: it changes who is admitted on a full frame.
- **F148** (`wr_od` leaves -0 where stock leaves +0): **no change needed**. fxrest.asm and park.asm compare the absolute value, so no rest starts sooner or later for it (read, not run).
- **Report 79, section 3** (a pattern that wakes sixteen tracks' overdrives and sends in one frame): **taken**, `guard.chain_expect`; scene `chrest`.
- **`wr_op`:** holds; nothing to do.
- **The auditor's three questions** (an unstruck slot held to LIMIT, a slot after a rest or a fade, the message that did not arrive): **open**.
