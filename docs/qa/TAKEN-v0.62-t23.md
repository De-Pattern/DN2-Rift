# 0.62-t23: what was taken

| item | decision | how |
|---|---|---|
| CONTOUR clicks while SIZE or CENTRE is modulated (a tester, 2026-12-31) | **fixed**, `contour.live.GLIDE` | the knobs came whole and jumped at each block's edge; a moving one keeps the frame word's fraction and runs in a line over the block (SIZX SIZY CNTX CNTY ROT WARP MORPH FOLD FM LEV DRFT). A panel that stands: bit for bit as before. 288 instructions a block standing still, 1,672 while one moves (7,418 before) |
| STRATA's SCAN steps under a slow modulation (the same tester) | **fixed**, `strata.live.FINE` | the fraction kept, SCAN between the whole knobs of its 0..120 record; the other knobs but TUNE (stock's word already), SEED, SPRD too. A panel that stands: as before |
| SPALL: the same reading; its two filters stepped under an LFO | **fixed**, `spall.live.FINE` | as STRATA's; TUNE, DENS, CLMP and MEM as they were |
| the same on JUNCTION, SILT, FASCIA, ORGAN, LIGATURE | **open** | next build, measured one by one |
| DN2 mk2's guard at the send effects' inputs (b7e0f4fb), the auditor's F174 | **taken** in the auditor's form (trial CE), `waverider.fxrest.IN_GUARD` | it did not fit as written; a finite 3e38 is stopped too. Scene `fxrest`: three new rows, stock's calls broken to the end as control |
| REVIEW-v0.62-t22 B1b: a take saved from FLEX plays 12 to 16 dB under the track | **fixed**, `link.c KEEP_LEVEL`, `sampler.program.kept_level` | no frame is changed (the slot shares the playing buffer's): the slot's entry says whose frames they are, and the voice plays them as it plays the buffer. Not on SMEAR, the previews or a library copy; slots saved before stay as they are |
