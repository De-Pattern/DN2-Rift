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
- **The gate's reuse did not see the DSP code under PyPy** (DN2 mk2's finding, 2026-12-28; the same lines here): **fixed**. PyPy passes a write flag with every `open()`, so 89 of the laptop's 98 DSP-part records lacked `sharc_code.json`, and 93 the runner's script. The mode decides now; a source of the checkout stays an input even if noted as written; a DSP part whose trace lacks either file fails; every older record is retired. `test/test_gate_trace_reads.py`, with the old rule as its control under PyPy; on a real part (`decode,map`): reused unchanged, run again after one byte of `sharc_code.json` changed.
  Published builds: v0.61, 0.62-t10 and 0.62-t18 reused nothing. 0.62-t17 reused three DSP parts from a pass on the same DSP code and runner, so reuse is not how its STRATA stop got through. 0.62-t9, t15 and t16 reused 72, 80 and 53 DSP parts and are superseded; their passes have not been compared.
- **A normalised take never went back to the DSP** (Q-R-50, NO WAVEFORM after a take that saves and plays): **fixed**. `range_held` (a960445f, 2026-12-25; in 0.62-t16, t17 and t18, not t15) drops a reload whose slot was emptied and leaves the slot being saved out of the count; the reload after normalising is that slot's, so it was always dropped: the take played as recorded until its frames were next loaded, and its overview, just cleared, stayed blank, while the save said it had worked. The +Drive's copy was right throughout. Now the slot counts in state 4, and the overview is not cleared there (the normalised one draws over it). `link16`'s `norm` compares the DSP's frames and the picture with the saved take (it read the save's state out of a mixed word before, and passed); on the old code all three normalised takes fail it. A reload refused for good keeps the save's picture.
- `guardmark`'s MARK (16 FASCIA notes at three times the instructions) left nothing out any more, FASCIA being lighter: six times now, 10 left out, the mask exactly those. `dhold`'s three blocks in a row expect SILT's rest and return.

## 2026-12-28, evening: a take named and "saved" on 0.62-t18, and nowhere on the +Drive (the owner; before anything else)

The cause on that unit is not known. The road itself (five takes, normalised, named, kept or dropped at ASSIGN) works in the
emulator on the old code and the new. Taken, every way found that loses a take without a word:

- A refused save left the answer of the take before it ("saved"), so TRIM and FILE NAME opened on a take never saved. Now -1 and a reason
  (`smp_save_why`). The gate's own `norm` scenario had been fooled by it: its silent take lay outside the area and was never saved.
- A failed save opened TRIM as a success. Now TAKE NOT SAVED and why, on the screen until answered; YES saves again from the DSP's frames.
- **A computer's send to the +Drive that stopped halfway held the library until power-off, and every recording's copy into RECORDED
  waited behind it.** It gives way after 20 s without a packet.
- A copy into RECORDED that fails, finds the library full, or waits 20 s with nothing moving is said on whatever page is up.
- After ERASE MOD DATA the copy waited for good. Now it says POWER OFF AND ON FIRST.

Gate: link16's `notsaved`, and the step `recfail` (the screens). Open: a take whose save failed and was closed with NO is in the project's
RAM only; if the directory is saved later, its slot names frames the +Drive does not have.
