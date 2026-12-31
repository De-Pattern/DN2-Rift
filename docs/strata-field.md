# STRATA FIELD (0.62-t21)

Events among STRATA's partials: `src/dnfw/strata/field.py` (model), `field_dsp.py` (DSP, bit for bit), switch `strata.machines.FIELD` (`DNFW_FIELD=0` at build: STRATA untouched).

| one voice, emulated cycles over today's default panel | ringing | strike |
|---|---|---|
| EROD 0 | +240 | not measured since the first-block saving |
| EROD 100 | +1,470 | +560 |
| EROD 110, COHE 94, FLOW 80, TURB 70 | +1,870 | +970 |

With the mark, on one build (2026-12-30, `rprof`, cases P: plain, F: FIELD; emulated cycles, the note's dearest of the last blocks):

| panel | plain ringing | FIELD ringing | plain strike | FIELD strike |
|---|---|---|---|---|
| default | 14,249 | 14,549 | 13,728 | 14,354 |
| EROD 100 | 12,049 | 15,807 | 14,535 | 14,390 |
| EROD 110, COHE 94, FLOW 80, TURB 70 | 29,080 | 16,212 | 33,378 | 14,795 |
| the dearest without RING and BED | 18,419 (COHE 0) | 21,621 (COHE 127) | 17,822 | 17,774 |

Its floor in the guard is 36,000 (plain: 34,000, or 58,900 with COHE, RING or BED up).

With the mark, 8 + 8 pattern, 1,000 blocks, 96 notes (unit's memory prices, ENTRY 25K, TAIL 310K): EROD 110, COHE 94, FLOW 80, TURB 70: FIELD 0 lost, 92 on their block, worst end 322,786
of 356,667; plain 0 lost, 87 on their block; the default panel on FIELD 0 lost, 92.

Before the mark, every STRATA of a FIELD build on FIELD: 8 + 8 pattern (340 blocks, unit's memory prices, ENTRY 25K, TAIL 310K): 0 of 32 notes lost with FIELD, 0 of 32 on the default panel.

## Where the choice lives
- **A new machine type (33)**, not taken: every table sized or switched by type changes (load_keep's 32-bit mask, the DSP's type table, pages, slides, slot names, guard). Not this unless the next fails.
- **A mark in a word STRATA does not use: built**, behind the switch (off: the ColdFire chunk is byte for byte today's). Record 237, FASCIA's VARY, slot 64, exactly 0x2B6D:
  the DSP reads it; on, off and changing under a note are bit for bit the model (`scripts/strata_field_check.py`, `test/test_strata_field.py`). MACHINE SEL has a row "STRATA FIELD"
  under STRATA, with STRATA's picture. It is a row only (23, a number no sound holds and LOAD refuses); the track stays type 29. `rec.c`: `str_field_commit` (from the other of
  the two the sound's words stay and only the mark changes; from another machine STRATA's commit, then the mark) and `str_field_type` (MACHINE SEL's four reads of the track's machine).
  By key in the emulator (`scripts/emu_field_row.py`): FIELD from STRATA keeps a turned knob, YES again closes, reopened the cursor is on it, STRATA again clears the mark, another machine
  loses it. The first sweep to every machine: SPALL, CHORUS, REPITCH and MIDI kept the word (they do not read it), so `str_field_commit` clears it on the way out; the second sweep, all 19 others, is right each time.
  TRK + CLEAR gives plain STRATA (the machine's defaults).
  Who else can write the word: VARY's record has MIDI CC 77 and FASCIA's CONTROL ALL, both through the setter (value << 8, so neither can make the mark, but either
  would take it away): `fmt.c` smp_quant keeps the word on a STRATA track unless MACHINE SEL writes. Its modulation mask is 0: no LFO destination. Run on the trial build's own code (`scripts/emu_field_mark.py`), with stock's
  SAVE and LOAD, which carry the word.
  By key: a FIELD track copied and pasted on another is FIELD there with its knobs; [TRK] + [PLAY] (clear) gives plain STRATA
  (`emu_field_row.py --copy`). [PTN] + [TRIG 2] and back: every word of the sound as it was (`--pattern`). Left: a recorded p-lock of CC 77 (it would play that step as plain STRATA).
- If neither is safe by 2027-01-05 it waits (the owner's terms).

## Left
The CC 77 lock above. By key: a sound from the pool or the +Drive arriving on a track of the other choice; RELOAD after a pick. The owner's ear: with EROD up and FLOW at 0 the first event
comes after 5.7 s (REVIEW-v0.62-t21 B3).

The choice changing under a sounding note (F170): every partial goes at most a quarter of the way to its new level a block (`es` = 2), so no step.
