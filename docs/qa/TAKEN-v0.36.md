# v0.36 ROOM: the release review's items, taken, deferred or declined

The review is `docs/qa/REVIEW-v0.36.md` on `qa/v0.36` (`41c1ecb`, `rc/v0.36` at `e9fc3a6`, items R-A1 ... R-C5). Every item was judged in the build session and taken by hand.

| item | verdict | why / where |
|---|---|---|
| **R-A1** (the v0.35 review's K-A1) a list the device refuses once is taken for "no list" | **taken** | `pools.c`: `copy_read` answers -2 for a refused read; `list_read` leaves the list as it was and answers -2 (`smp_pl_refused`); `apply` on -2 does not switch (the old pool stays); at power-on a refused list switches the pools off for the session, as a refused superblock does. `pools` 10c: project 9's list refused at its LOAD: no switch, the pool and the list untouched; let go, it loads. The harness can now refuse a read (`emu_waverider_menu.py`, `io["refuse"]`). K-A1 recorded here (it had no row in `TAKEN-v0.35.md`). |
| **R-B1** a list written during the second read loses the slot's sum | **taken** | `snapshot()`: a slot with no sum of its own this load keeps the sum its list asked for, marked or not (the review's one line); `pl_bad` no longer read there. |
| **R-B2** a give-up inside a whole load retried as a push | **taken** | A give-up while the load still has slots to read (`l_slot <= POOL_SLOTS`) is the whole load again. |
| **R-B3** no case for a second read that succeeds | **deferred** (v0.37) | The harness's new refusal makes a "wrong once, right the next" case possible; with LOADING's percent during the second read. |
| **R-B4** K-P1: no word, no case, no end | **taken in part** | `smp_pl_wr_fails` and `smp_pl_refused` in the gate's symbols; the switch's write counted; `pl_wr_held` cleared with `dirty`. The word on the page, a ceiling and a refused-write case: v0.37. |
| **R-B5** K-B7 not in v0.36 | **deferred** (v0.37) | A FLEX take on PLAY's first step 3.7..4.3 ms late; in the notes' Known issues. |
| **R-C1** NOT LOADED for a moment before a switch or a retry | **taken** | LOADING also while a switch runs (`smp_pl_busy`) or a retry is owed (`smp_load_owed`). |
| **R-C2** `one_copy` | **no change** | Read and found right. |
| **R-C3** where the 15.9 KB went | **noted** | The image is the packed sections: duplicated tables pack well, so 15.9 KB of C chunk is 606 bytes of image. The next feature's room is the image's figure. |
| **R-C4** a single slot's load is not read twice | **declined** | A single slot's load is an edit or a recording just made: its frames come from this session, not an older project's list. |
| **R-C5** the manual's words for K-P1 | **deferred** with R-B4's word | |
