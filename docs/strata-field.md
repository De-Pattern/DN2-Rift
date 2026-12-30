# STRATA FIELD (0.62-t21, trial)

Events among STRATA's partials: `src/dnfw/strata/field.py` (model), `field_dsp.py` (DSP, bit for bit), switch `DNFW_FIELD=1` at build (off: STRATA untouched).

| one voice, emulated cycles over today's default panel | ringing | strike |
|---|---|---|
| EROD 0 | +240 | not measured since the first-block saving |
| EROD 100 | +1,470 | +560 |
| EROD 110, COHE 94, FLOW 80, TURB 70 | +1,870 | +970 |

8 + 8 pattern (340 blocks, unit's memory prices, ENTRY 25K, TAIL 310K): 0 of 32 notes lost with FIELD, 0 of 32 on the default panel.

## Where the choice lives
- **A new machine type (33)**, not taken: every table sized or switched by type changes (load_keep's 32-bit mask, the DSP's type table, pages, slides, slot names, guard). Not this unless the next fails.
- **A mark in a word STRATA does not use: built**, behind the switch (off: the ColdFire chunk is byte for byte today's). Record 237, FASCIA's VARY, slot 64, exactly 0x2B6D:
  the DSP reads it; on, off and changing under a note are bit for bit the model (`scripts/strata_field_check.py`, `test/test_strata_field.py`). MACHINE SEL has a row "STRATA FIELD"
  under STRATA, with STRATA's picture. It is a row only (23, a number no sound holds and LOAD refuses); the track stays type 29. `rec.c`: `str_field_commit` (from the other of
  the two the sound's words stay and only the mark changes; from another machine STRATA's commit, then the mark) and `str_field_type` (MACHINE SEL's four reads of the track's machine).
  By key in the emulator (`scripts/emu_field_row.py`): FIELD from STRATA keeps a turned knob, YES again closes, reopened the cursor is on it, STRATA again clears the mark, another machine
  loses it. Running: from FIELD to every other machine and back.
  TRK + CLEAR gives plain STRATA (the machine's defaults).
  Still to prove: SAVE/LOAD, copy, kit and pattern changes carry it; no p-lock, LFO, CC or CONTROL ALL writes it by accident.
- If neither is safe by 2027-01-05 it waits (the owner's terms).

## Left
The proofs above; its own floor in `guard_floor` (with FIELD, COHE does not couple: the free path's floor plus FIELD's cost); a gate scene; memmap; the UI steps; one line in the build's test list.
