# 0.62-t22: what was taken

| item | decision | how |
|---|---|---|
| FLEX takes 12 dB louder at GAIN 0 (the owner, 2026-12-31) | **in**, `sampler.machines.FLEX_PLAY_DB` = 12 on playback; a MAIN or IN take `MAIN_PLAY_DB` more, as before | the take's frames, the meter, CLIP and the RECORDER are untouched; scene `mainmark` with a slot as its control. Takes in RAM and in projects play louder too; a saved copy does not have the lift |
| FUNC + D on R.LEN (the owner, 2026-12-31) | **in** | `rec.c`: a bar an item whatever its count, MAX after 128; `emu_coupled_flex.py` 1g with counts of 3 |
| mk2's F97 (a NaN kept in a SMEAR voice's state) | **taken** | the sanitizer clears the state's first word; scene `smrnan`, its control silent |
| mk2's F98 (SMEAR's states over a warm restart) | **taken** | the stage's power-on clears the 16 first words; `smrnan`, control keeps 15 |
| a slot sliced on the instrument read as a take (found by the unit step) | **fixed** | `tempo()` and the lift ask that the slot has no slices; REPITCH and STRETCH fitted such a slot to a wrong length since v0.44's takes; `test_slices_made_on_the_instrument_are_no_take` fails without it |
