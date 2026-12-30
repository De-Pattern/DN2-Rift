# FELT, a filter (0.62-t20)

The owner's, 2026-12-29, from his listening page: a four-pole lowpass whose steps soften what they pass, darker as it is driven, with a rounded peak.

| | |
|---|---|
| Where | MACHINE SEL's FLTR column, last row; filter type 6 on the ColdFire, number 7 on the DSP |
| Controls | Lowpass 4's page as it is: FREQ, RESO, the envelope; p-locks, LFOs and modulation as for Lowpass 4 |
| Sound | `dnfw.felt.program` (the DSP's program and its model, word for word), `dnfw.felt.design` (the page's formula) |
| Cost | about 2,130 instructions a voice a block, as Lowpass 4 within 80 with the walk's check of the slot; no memory but the track's own buffer |
| Other types | the same output and the same instructions as without FELT (scene `felt`) |

**In a saved sound** it is Lowpass 4 with a mark: filter byte 1, and 0x2B6D in the stored word of parameter slot 66, which Lowpass 4 does not have. Stock, DN2 mk2 and
older RIFT load it as Lowpass 4 at the same FREQ and RESO. RIFT from 0.62-t20 on makes it FELT again. A stored 6 of RIFT v0.18 to v0.45 goes on loading as Multi-Mode.
A sound saved again on another firmware as Lowpass 4 keeps the mark, and is FELT when it comes back.

**On the DSP** stock's filter dispatch reads two tables of seven addresses; they are copied to L1 with an eighth entry. FELT's set-up is Lowpass 4's own (its FREQ and RESO
smoothing, its record), its loop is `felt.asm`. The switch: `dsp.FELT`.

**Checked by**: the unit tests `test_felt`, `test_felt_coldfire`; the runner's scene `felt`; the gate's `engine` step (`--felt-roundtrip`) and `machines` step
(`scripts/emu_felt_page.py`, every row of the column picked).
