# Taken for 0.62-t19 (build session)

## Left over from 0.62-t18's review and the auditor's reports
- **D1** (EROD's switches click all through a slow attack): **taken** as `strata.live.ERO_HOLD`, the review's sketch: a partial may slew from the block its erosion changes until its level has arrived. By the review's own measure -15.1 dB (EROD 110, BRTH 64), -6.6 (60, 64), -14.0 (110, 100); 0.62-t18 had 0. Level within 0.05 dB. The test it asked for (EROD 1, BRTH 0: the onset as without a slew) is in `test_strata_program.py`.
- **E3, E4**: **taken**. `test/test_shift_fix.py` tests the repair in all three forms and that nothing else is touched; `check_widths` has a second control (beside a load). `reader.json` stays exempt, and a test holds that nothing under `src/` names it. The repair does not cover ASHIFT nor the OR forms: the check refuses those.
- **F155, F156**: **taken** (54da0680).
- **F151** (a faint tick on a change to a stock machine): **deferred** again. The cure must leave a stock note struck on the change's block whole, and nobody has run that.
- **E7, E8, F147's whole cure, F149, F150**: **deferred**, as before.

## Feedback
- **Q-R-47** (two names in the DEST list): **taken** (STRATA's SIZE and SPRD). CONTOUR's was done in 0.62-t12.
- **Q-R-50** (NO WAVEFORM after a take from MAIN): open, likely Q-R-10; waiting for the answer on USB.

## Found on the way
- **SILT stopped for the rest of its note after three crowded blocks** (`guard.STEAL_SHORT`, from v0.48, made for drum hits): **fixed**, `guard.SILT_RESTS`. Left out, a SILT note now rests 32 blocks (21 ms) and is tried again, as every other machine since v0.52; JUNCTION's hits stay as they were. On the 12-track pattern the lost notes stay 10 of 72 (two SILT notes still find no room in their first blocks), 104 more blocks are heard, two SILT notes of 6 sound for 89 and 182 blocks where they sounded for 17 and 86; worst end 317,318 of 340,667, nothing over. `guardmark` has the case, with a JUNCTION hit as its control.
- **SILT's general loop was in the code twice** (10 KB of the DSP's image) for an hour: once now; 28.4 KB free.
