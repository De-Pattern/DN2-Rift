# 0.62-t24: what was taken

| item | decision | how |
|---|---|---|
| ORGAN's tables in L2 (the owner's yes, 2026-12-31) | **on**, `organ.machines.PIPES_L2` | `docs/organ-l2.md`; the way back is `DNFW_ORGAN_L2=0`, and `archive/before-organ-l2` |
| STRATA's LEV steps under a fast LFO | **fixed**, `strata.live.LEV_LINE` | a line over the block; a standing LEV bit for bit as before |
| DN2 mk2 (F91's residue, F101): a take whose save failed named on the +Drive by the next directory write | **fixed**, `link.c smp_pl_drop_unsaved`, `pools.c page_sum` | known by its slot and its frames' place, so sliced or trimmed it is still that take; scenarios `notcopied` and `pools` (section 18), with controls |
| REVIEW-v0.62-t23 C2: bad words in one effect alone, in every block, while resting | **done**, scene `fxrest` | all three pass |
| DN2 mk2: PARK's F73 sum | **deferred** | one of 65,536 values of one setting of a silent, parked FM TONE voice is missed until its next note; not worth a change of park.asm now |
| DN2 mk2: a live-take comparison fails by the clock | **not ours** | RIFT has no such test |
