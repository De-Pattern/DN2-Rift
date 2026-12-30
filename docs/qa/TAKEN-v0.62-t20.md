# 0.62-t20 (`wip/t22`): what was taken, deferred or declined

## Left over from 0.62-t19's reviews

| item | decision | why, and where |
|---|---|---|
| B1 NO on TAKE NOT SAVED drops the take | **taken** another way: the first NO warns, a second deletes | `rec.c` fail_close; `recfail`, by key |
| B3 FUNC within 100 ms of a knob holds any write | **taken**: only the control under the knob that turned | `fmt.c` func_kind; `functurn`, both ways |
| a project change that waits for the copies | **taken**, six seconds at most | `link.c` smp_pl_idle, rs_poll; `pools` 17, its control fails |
| a refused write of the long names (DN2 mk2) | **taken**: asked again, as the slot list | `link16` notcopied |
| the DSP not told of slots while the slot list is refused (new in 0.62-t19) | **fixed** | `link16` notcopied |
| the owner's lost take, by key | naming asks the copy at once; NO on FILE NAME and on ASSIGN do not lose it | `recflow`. The report stays open |
| F158 | **taken**: `guard.REST_SILENT` | TAKEN-stability.md |
| QA on Q-R-49: a limit before the outputs | **declined** | `sanitize` already silences a RIFT or sample voice's block that is not finite or past 64, and TAPE and the plate have their own. In 0.62-t17 the DSP's program stopped: a limit in that program stops with it. What would help is something outside the DSP that mutes the outputs when it stops answering; whether the ColdFire can is not known, and it touches the hardware: a question for after the freeze |
| C4, C5's one status word | **deferred** | no fault shown; the queue of messages is in since 0.62-t19 |
| C7 FDBK from 0 inside a note | **taken**: `test_fdbk_moved_inside_a_note` | up, to 0, up again on every body, struck, bowed and blown: bit for bit the model, finite, under the ceiling. No fault found. A unit test, not a runner scene: the slot reads the knob every block |
| C7 the TREM renders | **done** | with the owner since 2026-12-28 (`renders/2026-12-28-fascia-trem` on the bench) |

## Also in it

- SPALL: the owner's rounder rings (`live.ROUND_Q`) and COUP held where ring A runs ring B into the clip (`live.COUP_HOLD`); each False is the sound before.
- HELLO ends with the exact version (byte 22: length, text); `exsoak`.
- LIGATURE's PATCH editor out of the C page (`WR_LIG_EDIT`): 3 KB free. A project's wirings are kept.
- **JUNCTION's near-silent panels** (the known issue since 0.62-t13): all 525 of INJ x PICK x BEHV on KICK, SNARE and TOM were rendered; ten are 100 dB down, every one INJ SCATTER with
  BEHV COLL (the two together push every node alike, and PICK CURR, DIFF and EDGE hear only differences). CLAP has it too, 23 to 29 dB down. **Fixed**: `live.EVEN_PUSH`, node 0 pushed
  three times as hard on those panels only; `test_scatter_and_coll_are_heard`, bit for bit, old = new on the panels left alone.
- **FELT, a filter type** (the owner, 2026-12-29; an exception to the freeze he approved): `docs/felt.md`. DSP filter 7, ColdFire type 6, saved as Lowpass 4 with a mark in an unused word,
  so stock, DN2 mk2 and older RIFT open it as Lowpass 4 (`emu_felt_load.py`, in the `machines` step). Bit for bit its model (scene `felt`, the memory map with it); about 2,130 instructions
  a voice; tracks on the stock filters the same output and instructions. 8 + 8 with every track on it: 0 of 96 notes lost.
- F165 (audit report 92): **taken**; `fxrest` now runs with a RIFT voice on track 1. F166, F167: **deferred** to 0.62-t21.
