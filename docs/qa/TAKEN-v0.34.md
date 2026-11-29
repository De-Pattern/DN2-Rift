# v0.34 (not released; folded into v0.35): the release review's items, taken, deferred or declined

The review is `docs/qa/REVIEW-v0.34.md` on `qa/v0.34` (`9afe9f8`, `3b8822b`). Every item was judged in the build session. What was taken went into `a107040` on top of `165d333`, by hand, not by a merge.

| item | verdict | why / where |
|---|---|---|
| **B1** the turns went round the last two voices only | **taken** | `perc/program.py` `put()`: the turn's age-1 key is stored in the kept key too, so the turn goes round every held voice. New `test_fair_turns.py` (on `mnm_ages` alone, from the review's script): 2,1,0 and 4,3,2,1,0, with a control that leaves the same voice out every block. |
| **B2** released voices get no turn | **taken** (wording) | The manual and the notes say "held notes". Released voices (past their LEN) still give way first, as since v0.11. |
| **B3** a held overload no longer ends in a steal; each voice is gated | **kept, asked** | With B1 the holes spread across all held voices (one block in N). Whether an overload should still end in a steal after a while is for the owner's ear, with the review's illustrations. |
| **B4** two slots can still render an FX track (VOICES not 1) | **deferred** (v0.35) | The last-rendered-block word, with v0.33's B3. |
| **C1** MARK passes on a mask that is too wide | **taken** | guardmark: SKIPMASK must equal the slots left out exactly. |
| **C2** no test below the runner | **taken** | `test_fair_turns.py`, in the gate's unit list. |
| **C3** SMEAR is outside the turns and the mark's sound test | **deferred** | Its own path in `smear/stage.py`; v0.35. |
| **C4** the guard's words used up, nothing to say so | **taken** | `assert END <= 0x2DE100` (idle_load's state). |
| **C5** a stale bit on a slot that is no longer ours | **declined** | Only the order changes for one block. Both walks test the type before the guard. The bit is cleared after the order is made. |
| **C6** the TAKEN records | **taken** | TAKEN-v0.32/33/34 go to `docs/qa/` on main with their releases. The `rec.c` comments that say "the three" are deferred to the comment pass. |
| Saving: skip the turn loop when nothing was left out | **taken** | `p.ifz` around the loop. |
| **B5** DELETE takes a sample ticked in another folder | **deferred** (v0.35, with a screen check) | The question will always name the count when ticks decide. It needs its text placed on the gate's screen first. **Reported to the owner** (it deletes a +Drive sample the player may not mean). |
| **B6** SELECT UNUSED does not look in the Sound Pool | **deferred** (v0.35) | Confirm on the emulator first (a pool sound, sound-locked on one trig). |
| C7 to C10 (library state never shown, SEL UNUSED silent, six menu rows, names in comments) | **deferred** | The sampler pass (next subsystem in turn: FLEX and the recorder). |

**Owner, 2026-11-28:** under a real overload, the clean stop, not turns. v0.34 is not released. Its turns are kept behind `perc.guard.FAIR_TURNS = False` in v0.35; B1's key store and the loop skip stay there. Its checks (`guardmark`, `test_fair_turns`, C4's assert) ship with v0.35.
