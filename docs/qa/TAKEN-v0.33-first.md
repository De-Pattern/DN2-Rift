# v0.33: the release review's items, taken, deferred or declined

The review is `docs/qa/REVIEW-v0.33.md` on `qa/v0.33` (`7058d18`). Every item was judged in the build session. What was taken went into `02e0386` on top of `8c9a77f`, by hand, not by a merge.

| item | verdict | why / where |
|---|---|---|
| **B1** two slots of one track run the chorus twice in a block | **taken** (a) | `pages.ONE_VOICE_TYPES` now includes CONTACT (27) and CHORUS (28): VOICES 1 when they are picked, so a retrigger takes the track's one voice. The machine sweep checks VOICES 1 for both. |
| B1 (b), the last-rendered-block word (covers loaded kits on DYN too) | **deferred** (v0.35) | It needs DSP room (about 1.1 KB left) and a two-slot runner case. It goes with B3's fix, which needs the same word. |
| **B2** a NaN in the feedback low pass stays for good | **taken** | `chorus/program.py` render: `lpL`'s exponent at 128 or more (inf, NaN, \|x\| ≥ 2) clears the room's magic, so `track_init` runs again. `live.Voice` does the same, line included. New unit test `test_a_nan_in_the_source_is_not_kept`: bit-exact over 150 blocks, with the wet back after the fade. |
| B3 the line plays the last note's material after a gap in rendering | **deferred** (v0.35) | Needs B1 (b)'s word to tell a gap. The chorus tail of earlier material is the effect's own; on the unit it needs the owner's ear. |
| C1 CHORUS eased without end, its cost not held under its floor | **deferred** (v0.34/v0.35) | Measure CHORUS's cycles on `rcost` first. The runner says 12,167 instructions a block over an idle slot. |
| C2 room: 1,191 B DSP, 1,301 B image | **noted** | A room pass comes before the next DSP feature (planned). |
| C3 the steps' blind spots (one slot, DEL 6, the fade checked once) | **in part** | B1's sweep and B2's unit test. A two-slot runner case goes with B1 (b). |
| C3, SRC as an LFO destination | **deferred** | For the owner: SRC switched by an LFO jumps with no fade. |
| C4 two FX tracks as each other's source | **deferred** (CONTACT phase 1) | As in v0.32. The sanitizer now catches a runaway. |
| C5 WID's block computed in the mono chorus | **deferred** | A bit-exact optimization for the room pass, counted in the DSL's steps. |
| C6 the TAKEN records not in the tree | **taken** | `TAKEN-v0.32.md` and `TAKEN-v0.33.md` go to `docs/qa/` on main with each release. |
| TRIG ON as the start value, for the owner's ear | **kept, asked** | TRIG ON makes every note's sweep start alike. On an FX track a free-running sweep may suit better. Raised with the owner. |
