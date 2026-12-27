# The release review of 0.62-t17 (`qa/v0.62-t17`, 2026-12-26) and the auditor's report 77: what was done with each item

| item | decision | why, and where |
|---|---|---|
| B1, report 77's F143 (a sample struck over itself: the next block silent, or the note a click) | **taken: a real fault, new with SMP_FIT** | the auditor's trial BP as `sampler.program.SMP_TWICE`: a block that rendered twice keeps one render's cost. `smpfull` now counts the memory too, at 222,000 and 227,500; on the old objects it fails as the report's rows say (blocks 21 and 35; 21 to 33) |
| B1, F144, trial BQ (GUARD OFF stricter than SAFE on a light strike) | **deferred** | 25,000 is FASCIA 2's figure; on STRATA, SILT, JUNCTION and FASCIA 1 it is not measured, and OFF's room would fall for them too. Next build, with those rows |
| B1, "trial BP" named twice | **taken** | ours is AFTER_WAIT everywhere |
| B2 AFTER_WAIT steals a lone held note | **taken: a real fault** | found by `guardmark` in the same hour. The wait is a MAX: never sooner than without it. Test: a lone note that ran 0, 1 and 3 blocks |
| B3 "the last chord" grows without end | **taken, another way** | no list: the voice's own age (its key, `mnm_ages`), struck within 8 blocks. LASTBITS is as in 0.62-t16. Test: strikes 2, 5 and 8 blocks apart |
| B4 the whole 12-track pattern on t17 | **taken** | SCOREBOARD |
| B4 BM, BN, `light`, `opt` on the new count | **taken** | BM: 8 of 48 with it and without: declined stays. BN (NEWEST_KEPT): 8 -> 10 of 48 and 34 -> 31 of 72: one note either way; it stands on the owner's order, not on the count. SILT's LIGHT (effects at rest, 12 tracks): 19 -> 17. `opt` (the engines' 9 %), 12 tracks: 15 -> 9 at rest, 36 -> 33 in use |
| B4 three ENTRY figures; a test of the counter with a hand-made trace | **the test taken** (`test_pattern_heard.py`); more ENTRY figures next build | an hour a pattern |
| B5 a refused read of mk2's lists | **taken** | K-A1's rule: the pools off for that power-on; scenario 16b |
| B5 an entry past the pool | **taken** | kept to the pool's end; scenario 16 |
| B5 a word on the screen; gaps closed counted; an overlap that already happened; a +Drive image from mk2's own emulator; power-on time | **deferred**; the post says that RIFT's room is smaller where mk2 has banks | next build |
| C1 the SAMP knob | noted | record 256 under CONTROL ALL from a sample track: next build, with `ctrlwide` |
| C2 GRN's strike with the memory counted | **deferred** | SMEAR has its own deadline: a strike priced low is cut, not late |
| C3 AFTER_WAIT in stage2.md, the ledger's row | **taken** | |
| P5 the spent mark on a step whose one-shot was taken off | **taken** | `rectrig.c`: only where the step still holds it |
| P1's manual line | **taken** | `rectrig.md` |
| P1 a refusal shown on any page, P2 a word before takes are lost, P3 a cut take's steps, P4, P6 | **deferred** | with the sample machines' work (the owner's next focus) |

## Found by the build's own runs after the review

- `flock` failed on three rows: the voice asked to give way had been struck 4 or 6 blocks before, and AFTER_WAIT leaves such a voice out and takes it
  back. The order did not change. The scene now strikes the twelfth note when every other is 14 blocks old or more (all rows as the owner's order asks),
  and keeps the old timing as a row of its own: the same voice alone is left out, and it is back at the end.
- `test_ungated`: the two new test files were not in the gate's list; they are.
- Discord, 2026-12-26 (a developer's findings), checked against this tree: the sampler's status in the reply starts at word 679, one past the audio's last
  (678); RIFT reads no modulation-wheel or pitch-bend word; its calls of the parameter setter pass 0 for "record a lock". Nothing to fix.
- Discord, STRATA: EROD's click is fixed on `wip/strata-ears` for the next build; TURB's strength is the owner's.

## Found by the last run of every sound test (2026-12-27)

- `decode`: selmap's text of STRATA's new shift by -8 beside a store was unknown to the check. The instruction is right (the emulator's own fields); the check reads it now.
- `dtail`, K 6.5 throughout, GUARD OFF, seven drums: the TOM was left out 3 blocks at blocks 4 to 6 and came back at 7. The scene allowed 2. That is AFTER_WAIT's own rule (a note struck within 8 blocks waits up to
  6 before it is given up), its return is faded (the worst step 0.059 of its level). The scene allows one gap of up to 5 blocks inside those 8 blocks, 2 anywhere else, never a second one; both its controls still fail.
  Before 0.62-t17's wait the TOM was given up at block 4 and stayed silent.
- The memory map of all 83 parts: one new range, 0x200a7000..0x200a7040, the slots' keys, which the walk reads since AFTER_WAIT: entered in the footprint.
- **DN2 mk2's handoff of 2026-12-27 (a store over our own DSP code passes the runner; the auditor's F83): taken.** `sharc_memmap.py` compares every store with our objects' bytes and 64 after each
  (`on_code`); the gate's `memmap` step fails on one. Control: a record with one store on `ping.asm` fails. **This release's 83 records have none.** The coupled ColdFire and DSP steps do not run under that tool.
- The stability auditor's reports 79 and 80 (13057fb6, `wip/t18`): F145 and F146 hold. **F147** (a SILT track's first note can start up to 25 blocks, 17 ms, late when the frame is full; older than this release): deferred to
  the next build, with its trial BS to try. **F148** (`wr_od` leaves -0 where stock leaves +0): next build, `wip/t18` only.
- **The first full gate (run 52075667085, 297c6ad8) failed at step 20 of 75, `flexpool`: a stale check, not the build.** It turned SAMP's knob one count at 127 and expected FLEX B1; since the Digitakt II's
  knob (`SAMP_EDGE`) that takes twelve. The step had not been run on its own before the gate. It now holds eleven counts at 127 and B1 on the twelfth, and passes on the same file.
