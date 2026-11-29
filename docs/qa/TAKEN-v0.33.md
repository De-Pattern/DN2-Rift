# v0.33 (re-cut): the release reviews' items, taken, deferred or declined

v0.33 ships v0.33, v0.35 and v0.36's changes and CONTOUR's centred feedback as one release (owner, 2026-11-29: one release, one gate). The reviews: `REVIEW-v0.33.md` on `qa/v0.33` (the first pass at `8c9a77f`, its items in `TAKEN-v0.33-first.md`; the re-cut's pass at `a1befe8`, items R-B1 .. R-C7), `REVIEW-v0.35.md` (`TAKEN-v0.35.md`), `REVIEW-v0.32.md`, `REVIEW-v0.34.md`. Every item was judged in the build session; what was taken went in by hand, not by a merge.

## The re-cut's pass (a1befe8)

| item | verdict | why / where |
|---|---|---|
| **R-B1** a kept note wipes a sounding CHORUS's line | **taken** | `chorus/program.py`: the line is cleared on a note's block only after a gap of two blocks or more (RB + 2 < now); a kept note's gap is one. Unit test `test_a_kept_note_after_one_block_keeps_the_line`. |
| **R-B2** a kept note is kept without limit | **taken** | `guard.KEPT_NOW`: the bits struck again this block; `skipped()` keeps none of them, so a note is at most one block late. Runner `guardmark`: "left out twice, nothing kept after". The manual says once. |
| **R-B3** SMEAR's struck note not kept | **deferred** (next release) | Its own leave-out path in `smear/stage.py`; with its own runner case. The manual says "SMEAR's notes not yet". |
| **R-B4** SAVING for good when no store was queued | **taken** | `smp_page.c`: SAVING only while this take's store is queued or running (`smp_rs_last == 0`); otherwise "n IN POOL". `rectext` draws `again_saving` (queued) and `again_in_pool`. |
| **R-B5** [+]/[-]: no hold time, the octave, stock questions | **taken in part** | Guards `smp_question_up()` and `sn_up()` added. The octave step of the first key is stock's and is said in the manual; a hold time and LOAD TO TRK on a non-sample track are **deferred** (the owner's ear on the feel). |
| **R-B6** TOO SHORT said for NO ROOM; 468 BPM at 1x only | **taken** | `rectrig.c`: the floor tested on R.LEN's own length before the room's cut; a take cut under the floor by the room says NO ROOM. The manual says 468 at 1x, 234 at 2x. |
| R-B7 ASSIGN replaces a non-sample machine on one key | **deferred** (next release) | Part 2; a question on screen, with its gate step. |
| **R-C1** KEPT's place unasserted | **taken** | `guard.py` asserts KEPT and KEPT_NOW between idle_load's state and PERC's, inside the zeroed state block. |
| R-C2 does stock hear the second strike | **declined** | KEPT bits are set only by `skipped()`, which runs only for our slots; a stock slot's bit is never kept. Said in `guard.py`'s comment. |
| **R-C3** CONTOUR's "never silent" untested | **taken** | The model is now the owner's pick D (centred above B3 only, the mean's coefficient ix/8; v0.30 at or below B3). `test_v033_centred_feedback_never_stalls_above_b3` (8 surfaces × C4, C6 × FDBK 4, 127, the kept model as its negative control) and `test_v033_the_owners_patch_untouched_at_or_below_b3`; the v0.20 test's words fixed. `CENTRED = False` stays as the kept model (backup rule). |
| R-C4 CONTOUR +3 dB at its loudest; dearer at rest (+381 steps) | **declined** (noted; below B3 now v0.30's exactly) | The owner chose the model by ear; the +381 steps are paid back many times by the one step. Said to the owner. |
| R-C5 the trig's scale per track | **deferred** | Needs stock's layout read. |
| R-C6 gate gaps ([+] held then [-], TOO SHORT on screen, rt_trig scale case) | **deferred** | Next release's gate work. |
| **R-C7** testers' names in the public source | **taken** | Replaced with "a tester" / "a user" in comments, docs and tests (no code changed). |
| R5 skip `fz`/`zm` while FDBK is 0 | **declined** | Changes the model when FDBK is raised mid-note; not worth 381 steps now. |
