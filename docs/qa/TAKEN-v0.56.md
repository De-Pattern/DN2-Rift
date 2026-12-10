# v0.56: what was taken from QA

Input from the release review, each item judged in this tree. Taken, deferred or declined, with why.

## REVIEW-v0.56 (on rc/v0.56 at a8c82201)

| item | verdict | why |
|---|---|---|
| T-B1: one non-finite sample latches TAPE's channel for good | **taken** | Confirmed on the model, as QA ran it. Once a block a channel, ClipSoftly's last output is tested as `sanitize` tests a sample. If it is past 64 or not finite, the channel's state and its 32 words of the mix are zeroed. STOCK also clears `pvg`, so TAPE's next first block starts its state from zero. `pvmix` adds a NaN in block 1: the mix is finite from the next block, with STKYX's sticky bit (set by the NaN) allowed on that block. |
| P-C1: the PASS left out after an add or subtract reads AV under LT, LE, GE, GT | **taken** | QA's reading of PRM tables 3-2 and 4-20 is right. The PASS is now left out after `+`/`-` only for EQ and NE, and after AND, OR, MIN and MAX for every condition. The "right across BLOCKS' wrap" comments are true again. |
| W-C1: WHOLE can hold an eased cost after a deadline cut | **taken** | `killed()` reads WHOLE where the rest is kept (`KEEP_TESTED`), so a cut stores the last whole block's cost back. |
| T-C1: TAPE's time, about 23,000 run-mode steps a block | **taken as a line; measuring deferred** | The manual and the post say TAPE costs some DSP time on every block (about one drum voice). Cycles on the unit's cost model (rprof) are not taken yet: they go in v0.57 with the bit-exact savings (c) and (d), about 1,300 steps a block. (b), two Newton steps, is a model change and stays at three for now (the likeness is -108 dB). |
| T-C2: knob 0 is not STOCK; the switch clicks; a low tail after loud; LONGHAND projects open as TAPE | **taken as lines; the click deferred** | The manual already says TAPE at 0 is Tape's colour. The post says a LONGHAND project opens as TAPE and where the switch is (Q-R-15). The click on switching (a menu setting) and the head bump's tail (airwindows' own, in the reference) go to the owner's ear, then v0.57. |
| G-C1: `grest` with STRATA as the rested voice; a `REST_HOLD = 0` control over 600 blocks | deferred to v0.57, by name | Each needs a scene of its own (about 25 minutes of runner time). The K 2.5 case covers the deadline side. |
| G-C1: a unit test that emits each program with each switch thrown | deferred to v0.57 | `STEP_DOWN`, `KEEP_TESTED`, `TAPE`/`LONGHAND`, `REST_HOLD`, `DISPATCH_ONE`. |
| G-C1: `mixcut`'s control | answered | A voice stolen for its note (v0.31's CONTOUR) is out from block 6 to the run's end, 90 blocks: it fails "never out longer than REST_HOLD + 9". The old v0.54 behaviour (a block-rate chop) passes, as it did. |
| G-C1: `Layout.whole`'s upper bound | **taken** | Asserted inside the Monomachine scratch. |
| §6.7: the `*_program` tests with `STEP_DOWN` on | answered | The unit step passed on this tree: 1269 passed, 2 skipped, at a8c82201 and again on the final tree. |
| Q-R-13: the output guard's wipe as a cause | open, a question for the reporter | Hold FUNC when it cuts and say whether a `V` shows. A count of wipes on RIFT SETTINGS goes to v0.57. |
