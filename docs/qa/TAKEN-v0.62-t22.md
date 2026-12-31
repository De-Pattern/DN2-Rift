# 0.62-t22: what was taken

| item | decision | how |
|---|---|---|
| FLEX takes 12 dB louder at GAIN 0 (the owner, 2026-12-31) | **in**, `sampler.machines.FLEX_PLAY_DB` = 12 on playback; a MAIN or IN take `MAIN_PLAY_DB` more, as before | the take's frames, the meter, CLIP and the RECORDER are untouched; scene `mainmark` with a slot as its control. Takes in RAM and in projects play louder too; a saved copy does not have the lift |
| FUNC + D on R.LEN (the owner, 2026-12-31) | **in** | `rec.c`: a bar an item whatever its count, MAX after 128; `emu_coupled_flex.py` 1g with counts of 3 |
| mk2's F97 (a NaN kept in a SMEAR voice's state) | **taken** | the sanitizer clears the state's first word; scene `smrnan`, its control silent |
| mk2's F98 (SMEAR's states over a warm restart) | **taken** | the stage's power-on clears the 16 first words; `smrnan`, control keeps 15 |
| a slot sliced on the instrument read as a take (found by the unit step) | **fixed** | `tempo()` and the lift ask that the slot has no slices; REPITCH and STRETCH fitted such a slot to a wrong length since v0.44's takes; `test_slices_made_on_the_instrument_are_no_take` fails without it |
| mk2: a gate check that skips itself and passes | **taken** | of 107 optional names in the gate's emulator steps one of ours was missing: `smp_tail_raw`; exported, so `settings`' `raw` shot runs |
| mk2: a slice table's address can read as 0 steps | **checked** | on 0.62-t21's assembled code, SAMP slot 1 sliced on the instrument: REPITCH silent, STRETCH at a wrong length, no read outside the sample, all finite; cured here by the row above |

## The release review (`qa/v0.62-t22`, 27b3ee74) and the auditor's report 97, before the gate (2026-12-31)

| item | decision | how |
|---|---|---|
| B1a (a FLEX track playing a take, recorded again, comes in 12 dB hotter each time) | **said, kept** | it follows from what the owner asked for (a gain at the recorder would do the same); announcement and manual: GAIN -12 there, -16 through MAIN |
| B1b (TRIM and the saved copy 12 to 16 dB under the track) | **said now; the cure deferred to the next build** | the review's gain at the save cannot be used as it stands: the slot shares the frames the buffer is still playing (v0.63), so raising them makes the playing take jump. Wanted: a level kept with the slot |
| B1 (a resample line in `mainmark`) | **deferred** with that cure | |
| B2, F173 (sliced slots change level and length: say so) | **taken** | announcement and FIRMWARE.md |
| B2 (the test at SAMP 44) | **taken** | the test runs on SAMP 1 and 44 |
| C1 (`smrnan` on slot 0 only) | **taken** | the poison on track 5, track 0 beside it sample for sample as in the calm run; slot 0's mark counted at the power-on |
| C1 (a finite, silent state) | **deferred** | by reading not reached by a NaN; not ruled out |
| C2 (a missing optional name skips its check) | **taken** as a unit test | `test_no_gate_check_skips_itself_for_a_missing_name`, nine names listed with why |
| C3 (left from 16 no longer reaches MAX) | **kept** (the owner's order: MAX after 128), said | announcement |
| J1 (HAT's MEM: hits up to 12.6 dB apart), J2 | **noted** | a candidate for the hats report; to ask for the MEM value |
| J3 (a short CLAP runs 118 blocks after it can be heard) | **deferred** to the 8 + 8 work | worth measuring |
