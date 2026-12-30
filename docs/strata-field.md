# STRATA FIELD (0.62-t21, trial)

Events among STRATA's partials: `src/dnfw/strata/field.py` (model), `field_dsp.py` (DSP, bit for bit), switch `DNFW_FIELD=1` at build (off: STRATA untouched).

| one voice, emulated cycles over today's default panel | ringing | strike |
|---|---|---|
| EROD 0 | +240 | not measured since the first-block saving |
| EROD 100 | +1,470 | +560 |
| EROD 110, COHE 94, FLOW 80, TURB 70 | +1,870 | +970 |

8 + 8 pattern (340 blocks, unit's memory prices, ENTRY 25K, TAIL 310K): 0 of 32 notes lost with FIELD, 0 of 32 on the default panel.

## Where the choice lives (design, not built)
- **A new machine type (33)**: every table sized or switched by type changes (load_keep's 32-bit mask, the DSP's type table, pages, slides, slot names, guard). Not this unless the next fails.
- **A mark in a word STRATA does not use** (leading; the DSP half is built: record 237, FASCIA's VARY, slot 64, exactly 0x2B6D; on, off and changing under a note are
  bit for bit the model, `scripts/strata_field_check.py`, `test/test_strata_field.py`): the track's words of a record in `strata.machines.UNUSED_RECORDS` reach the DSP already. An exact 16-bit mark there means
  FIELD; anything else, what every saved STRATA holds included, is STRATA. MACHINE SEL gets one more row that applies type 29 and the mark; picking STRATA clears it.
  To prove first: that no saved sound, p-lock, LFO destination or CONTROL ALL can write the mark by accident, that SAVE/LOAD, copy, kit and pattern changes carry it, and that
  changing machine clears it.
- If neither is safe by 2027-01-05 it waits (the owner's terms).

## Left
The choice; its own floor in `guard_floor` (with FIELD, COHE does not couple: the free path's floor plus FIELD's cost); a gate scene; memmap; the UI steps; one line in the build's test list.
