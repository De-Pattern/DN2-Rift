# v0.35: the release review's items, taken, deferred or declined

The review is `docs/qa/REVIEW-v0.35.md` on `qa/v0.35` (`26b3884`, `5cfe949`, `3a2f7ed`), on `rc/v0.35` at `1fb1870`. Every item was judged in the build session; what was taken went into this release by hand, not by a merge.

| item | verdict | why / where |
|---|---|---|
| **B1** one block left out wipes CHORUS's line and pays 4,100 writes on the block it comes back | **taken** | The review's patch: `chorus/program.py`'s `once_a_block` clears the line only when the track did not render last block **and** this block has a note. New unit case `test_a_block_left_out_without_a_note_keeps_the_line` (left out one block, no note: bit-equal to live, never cleared). Runner: chorus, rcost, fstress, guardmark run again. |
| **B2** under an overload the FX voice is the one left out, and never stolen | **deferred** (v0.36) | Real, and the owner's ear decides the rule (FX voices first in the order, or out of the guard). It changes `mnm_ages`, which v0.35 has just put back to v0.33's; it goes with v0.36's guard work (a note kept a block) and its own runner case. |
| **B3** TRIG ON: the restart lost when the old slot renders the block | **deferred** (v0.36) | Only at VOICES above 1 on a CHORUS track (VOICES 1 when picked). The silent slot keeps the restart owed; the two-slot test made to expect it. |
| **B4** a recorder trig's take ignores the pattern's scale | **deferred** (v0.36) | Sampler fixes release; needs `emu_rectrig`'s scale case. |
| **B5** R.LEN 1 above 150 BPM refused as NO ROOM | **deferred** (v0.36) | Same. |
| **B6** SAVED shown whatever the store answers | **deferred** (v0.36) | Saved work: first of v0.36's sampler items. No unit harm. |
| C1 a LOOSE check for v0.35's rule; `test_fair_turns`'s control | **deferred** (v0.36) | With B2's runner case. |
| C2 a ramp at a left-out block's edge | **deferred** | A sound change for the owner's ear; after B2. |
| **C3** `BLOCKS` a bare number in three files; `CONTACT_RB_DDR` unasserted | **taken** | `dsp.BLOCKS_DM`; `test_the_block_counter_is_one_word_everywhere` ties CHORUS's, CONTACT's and the sampler's word to it and to `block_count.asm`'s store; `dsp.py` asserts the OWN and RB words end inside their room. |
| C4 "UNLOAD n / SELECTED?" never seen on a screen | **declined** | The gate's multisel step draws and checks that question (v0.35's step run). |
| **C5** docs/qa ends at v0.29 | **taken** | `TAKEN-v0.32.md` .. `-v0.35.md` here. |
| C6 FUNC + YES's other reasons say NOTHING TO SAVE; buffers emptied at a project change unasked | **deferred** (v0.36) | Sampler fixes. |
| Part 2's other items (one take at a time, a refusal seen only on its page, a silent second YES) | **deferred** (v0.36) | Weighed with the sampler fixes; the one recorder is the DSP's limit and goes in the manual. |
