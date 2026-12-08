# v0.54: what was taken from QA

Input from the release review and QA's replies, each judged in this tree. Taken, deferred or declined, with why.

## QA-REPLY-rift-v054-checks (2026-12-08, on rc/v0.53 at abee7dbd)

| item | verdict | why |
|---|---|---|
| 2. A held note alone at K 1 (FASCIA pad, STRATA) sounds every block, 0 left out, 0 kills | taken (as evidence) | The DSP side of Q-R-13's "fade on its own" is cleared for a lone held note. The next place to look is the ColdFire side of a selection (the frame sent while a machine page opens): v0.54 work item. |
| 3. The 2026-12-08 scene: hats whole at K 1.5 and K 2; at K 2 the FASCIA pad is left out one block in three (a 500 Hz chop with CLICKLESS) | deferred, to the owner's ears | Break-even is K 1.82, so on the modelled cost the scene fits with room; the chop needs a frame 1.82 x dearer than modelled. A different cadence (hold a voice out N blocks, then one fade back) changes what is heard under load; renders of both go to the owner before any change. STEAL_SHORT not showing on rc/v0.53 is noted. |
| 1. Master VOLUME and MSTR DRIVE order | deferred, to a hardware test | The block runner never reaches the pvmix site. The owner's one test on a unit settles it: record MAIN over USB while turning VOLUME. On his to-do. |
| 4.1 The guard wrapper as one copy (about 13,000 bytes) | declined | Measured in fascia.asm: the guard is already one copy (`wr_fs_sub_gbefore2`, `wr_fs_sub_gafters`, the walk's one `gskipped`). What each machine has inline is the stamp, the floor, two calls, the OFF raise and the limit test: 16 instructions, about 100 bytes. The 1,864 bytes a copy counted the machine's voice, emitted inside `around()`'s call. |
| 4.2 SILT's chain as a routine (up to 11,000 bytes) | deferred | Real duplication, but a call per stage per sample in the dearest machine. v0.54 adds nothing on the DSP and needs no room; taken when a release does, measured on rprof first. |
| 4.3 LIGATURE's samples and one | deferred | As 4.2. |
| 4.4, 4.5 ORGAN's inline voice; dead code | declined | Nothing duplicated; CHORUS and CONTACT are selectable in RIFT. |
