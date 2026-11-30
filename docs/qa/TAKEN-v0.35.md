# v0.35 KEEP: the release review's items, taken, deferred or declined

The review is the KEEP pass in `docs/qa/REVIEW-v0.35.md` on `qa/v0.35` (`8fbb0e6`, `rc/v0.35` at `c012075`, items K-B1 ... K-C8). Every item was judged in the build session and taken by hand. The first review of `rc/v0.35` (the CHORUS tree released inside v0.33) is recorded in `TAKEN-v0.35-first.md`.

| item | verdict | why / where |
|---|---|---|
| **K-B1** the rescue took slow moving voices at RATIO 0 | **taken** | Swept here against the review's cases (RATIO 0, notes 0/12/24, FDBK 6/40, every surface) and the stall cases at the defaults (notes 36/48/59, FDBK 2..80): 2^-12 / 256 took 34 of 48 moving voices; exact equality 2 of 48 but 14 of 120 stalls left; **2^-20 / 512 samples: 4 of 48, 5 of 120**. Taken: `live.RESCUE_TOL` 2^-20, `RESCUE_N` 512. Tests and the DSP-to-model test pass. |
| **K-B2** a marked slot lost its sum at the next list write | **taken**, and wider | `pools.c` `snapshot()`: a slot marked for its frames keeps the sum its list asked for. Its new case found more: a power-on load checked no sums at all (only a switch's did), so a kept slot played its changed frames after a power cycle. `pl_boot` now sets the sums from the owner's list when its directory is the image's. `pools` 9b: written again and powered on with the frames still wrong: still silent, still marked; every other pools case as before. |
| **K-B3** a rescued note comes up slowly; C1 at FDBK 80 still silent | **kept, for the owner's ear** | The rescue is per note by design (a moving note must stay v0.30's). Renders to the owner; a faster start is a sound change. |
| **K-B4** the retry was a whole load after any give-up | **taken** | A push given up (settings, wiring, a slice table) is that push again, not the pool; only a give-up inside a whole load reloads the pool. |
| **K-B5** the retry waited for nothing and forgot the push | **taken** | It waits for no take recording and no project switch (`!rec_running()`, `!smp_pl_busy()`); `smp_load()` clears it; the failed push's flag is put back. The retry of a push has no gate case yet (the dead-link step covers the whole load). |
| **K-B6** NOT LOADED stays until the next load | **deferred** (v0.36) | A second read at the end of the same load, with its pools case. |
| **K-B7** a FLEX take on PLAY's first step starts 3.7..4.3 ms late | **deferred** (v0.36) | Needs the DSP to start the take from before the command arrives; recorded in the notes' known issues. |
| **K-C1** the watch costs +524 steps a block until rescued | **deferred** | The watch for a note's first blocks only; with the speed pass. |
| **K-C2** `smp_pl_bad_fix` and `smp_pl_bad_any` dead | **taken** | Removed. |
| **K-C3** handles left in src, test, docs | **taken** | Replaced by "a tester". |
| **K-C4** bootpoison has one seed and no failing control | **deferred** | |
| **K-C5** NOT LOADED before the first load | **deferred** (v0.36) | LOADING while a first load is owed. |
| **K-C6** EMPTY FOLDER on an unreadable +Drive | **deferred** | Whether a folder can be open while the library is unread is to be checked on the emulator. |
| **K-C7**, **K-C8** | **no change** | Read and found right. |
| **K-P1** a list that cannot be written is retried for ever, silently | **deferred** (v0.36) | A backoff and a word on the page, with a pools case. |
| The image at 1,099 bytes (now 796) | **noted** | A ColdFire size pass before the next feature that adds code. |
