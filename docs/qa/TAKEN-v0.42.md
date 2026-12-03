# v0.42: what was taken up, deferred or declined

v0.42 carries the items `TAKEN-v0.41.md` deferred to it (from QA's deep read of v0.39 and the second v0.41
review), DN2 mk2 v0.79's released items (handoff 2026-12-01) and v0.41's later fixes. Its own release review
comes on `qa/v0.42`; its items are added below as they are judged.

## Carried from v0.41

| Item | Decision | Why / what was done |
|---|---|---|
| **A1** the runner's Type 4b (1,1,1) and Type 3b LW modifier (QA's deep read of v0.39) | **deferred to v0.43** | Corrected in `sharc_dn2_fixups.py` (G3: 4b as one normal word, 3b's LW modifier x4), the block table at `0x257ea8` then held the sixteen voices' blocks in order. But under it stock code crashed in the runner on two RIFT cases: SPALL with every knob moving (block 10: a call through the table at `0x26b380`, which a frame-unpack loop at sw `0x1c26da` had written over) and SILT after FASCIA on one track. Split by site, the 4b read at sw `0x1c99f3` alone brings it (stride 28 over sixteen 28-byte records of float gains, against the pinned runner's 56); the chain from that read to the overrun is not yet traced. The firmware is the same under either runner, and v0.41's runner passes both cases, as it judged every release before. So v0.42 keeps v0.41's runner (the reverts: the stock step's block-table check, flexlevel's re-baseline); G3 returns in v0.43 with that chain traced. The init snapshot's name keeps the fixups' hash. |
| **A2** the runner charges FASCIA about twice its memory | **deferred to v0.43** | Waits on A3's readings from the owner's unit, as planned. FASCIA_FLOOR (108,000) errs high, the safe side. |
| **A3** each voice's cost, LIMIT, the entry and the worst headroom on a held-FUNC line | **taken** | RIFT SETTINGS with FUNC held: `TRK %dK LIMIT %dK` / `ENTRY %dK WORST %dK` (the idle packet's units 23..42; `guard.WORST`). The owner's readings set the floors from v0.43. |
| **D** docs | **taken** | `dsp-time.md`: the stock is busy 62-64 % of a frame (it read "idles"). `dsp-cost.md`: RIFT's machines' rows from `rcost` (the mod's SID, DDRW and P-I rows kept below as history). |
| **2-G2** how many FASCIA notes on one step play before one is left out | **taken** | Runner part `gchord`: N FASCIA notes struck on one block, N = 1..8, SAFE and LOOSE, the runner's clock at 2 cycles an instruction. Two play on the strike block; three: the third is left out, kept and heard. **The finding:** past what a block holds, the guard keeps one note and the rest of a big chord go silent while the voices before them in the order fill each block (4 notes: three heard after; 8 notes: three heard). On the unit, whose clock runs about 1.6 times the runner's per FASCIA strike, the count is higher; A3's readings give it. To the owner with the voice-limit work. |
| **C3** idle LIGATURE LFOs | **deferred to v0.43** | As planned: a sound question at note-on, for the owner's ear. |
| **B3** stacked margins | **deferred** | Waits for A3's worst-headroom readings. |

## v0.41's later fixes, carried in

- STRATA's end once every partial is past its attack (2-S1), runner part `gfloor` (2-G1), the assert on OFF's
  floor (2-G3), the manual's OFF line (2-D1).
- SPALL's held case within the runner's reach (356 blocks).
- FX slots first, newest first among themselves (CONTACT's one voice a track; B4's first form walked an older
  CONTACT note first).

## QA's reply on G3's crash (2026-12-02, `QA-REPLY-rift-runner-g3-crash.md`)

- **Verdict: a runner artefact, not a unit path.** The read at `0x1c99f3` feeds only a voice's gain ramp
  (audio); the packer's base I13 is the frame function's argument + 0x1000 and nothing the DSP computes moves
  it. v0.42 goes ahead on v0.41's runner. **Taken** as the reason for the deferral above.
- **The lead for v0.43: G12.** A plain MODIFY (Type 7b, and 7a with no width) adds M as bytes; the pinned
  runner scales it by 4, so stock's per-voice set-up (`0x1c8ca6`, `0x1c8cb8`) writes voices 4..15's records
  past their tables. RIFT's fixups have no G12. **Deferred to v0.43 with G3**: port G12 unconditionally,
  rebuild the init snapshot (its name carries the fixups' hash), run SPALL's and SILT's cases again.
- `0xb808b3`'s state machine fields 36 bytes off under the pinned runner: noted; re-read with G3/G12 in v0.43.

## The release review (`qa/v0.42`, `REVIEW-v0.42.md`, 2026-12-02)

| Item | Decision | Why / what was done |
|---|---|---|
| **B1** TRK read PERC's `COST_PERC` (0 in RIFT) | **taken** | `tdm_tx`'s cost loop reads the slot's machine's word by its type: COST_SMP for the sample machines (types 8..13, 17), the shared walk's word (`fascia.program.layout().cost`, its stamp dropped) for the rest. |
| **B2** TRK and WORST one packet's, WORST clamped at 0 | **taken** | The ColdFire keeps each slot's largest cost and the least headroom while FUNC is held (`link.c`; FUNC up, the next packet starts them again); unit 42 is WORST / 16 + 0x8000 (signed; 0xFFFF none), the line shows a negative WORST as the overrun, "-" before a reading. |
| **C1** 2-G3's assert inside the docstring | **taken** | Moved below the docstring; `test_guard_asserts.py` trips it (floor OFF_MARGIN + 1) and its control passes (OFF_MARGIN). |
| **C2** A3 had no test | **taken** | Runner part `functime` (gate_sharc): a FASCIA note puts its slot's cost in unit 23 (the walk's own word), LIMIT in 39, a signed WORST in 42; the control, stock tracks only, unit 23 is 0. The emulator shot of the widest line: **deferred to v0.43** (the `settings` step holds no FUNC yet). |
| **G-B1** a kept note struck again only once: big chords lose notes | **deferred to v0.43, first** | A keep of up to N blocks changes the guard's rule (guardmark's "left out twice", the manual's "once"), so it goes in with its own case and control in v0.43; gchord gets the control the review asks (one fits: exactly one on the strike block, the others after). |
| **B3** SILT and CHORUS silent until the link's tables arrive | **deferred to v0.43** | True, and shared with ORGAN, LIGATURE and STRATA since v0.41. v0.43 measures the wait in the boot step and either sends the tables before `BLK_READY` and the probe or shows a word on the page while `smp_tables != 2`; the v0.42 notes say it under Known. `dsp.py`'s "a few ms" corrected. |
| **S-B1** a SILT note on a voice another machine used starts 16 ms late | **deferred to v0.43** | A cleared-since-power-on bit a slot, with the runner case the review gives. |
| **S-B2** DC on a held SKIN or FLUID bow; **S-B3** 33 dB across GEST | **to the owner's ear (v0.43)** | Model changes: the likeness rule and his ear. |
| **C3** dialogs: SAVING and its message over the browser; **C4** FX tag and the strip over the track-pitch pop-up | **deferred to v0.43** | Steps to add. |
| **C5** MOVE FOLDER changes RAM before the write | **deferred to v0.43** | The house pattern (make_in too); the record put back on a refused write, both. |
| **C6** | **taken** | CONTACT's comment says by age; the 10 M instructions behind the drivenav step's `wait:16`: whether they are stock's or our keys-first passes (page.c) is not yet known; **deferred to v0.43**, measured with the UI latency reading (stock's own menu against ours). |


## Items folded into v0.42 (owner, 2026-12-02: v0.42 had not gone to its gate)

v0.42 takes these of its review's items now instead of in v0.43 (the rows above that say "deferred to
v0.43" are settled here). VESSEL was folded in too, then left out again (owner, 2026-12-02: "keep strata
and leave out VESSEL"): v0.42 keeps STRATA.

| Item | Decision | Why / how |
|---|---|---|
| **G-B1** a kept note struck again only once loses a chord's notes | **taken** | Kept up to KEEP_MAX (6) blocks in a row, counted in three bit-planes (`guard.KEPT_C0..C2`); runner `guardmark` cases at KEEP_MAX and KEEP_MAX + 1. |
| **G3 / G12** the runner's Type 4b and MODIFY with no width | **taken** | `sharc_dn2_fixups.py`: G3 back with G12 (`raw_modify`); SPALL and SILT bit-exact again under them. |
| **S-B1** a SILT note on a voice another machine used starts 16 ms late | **taken** | A cleared-since-power-on bit a slot (`guard.SILT_CLEAN`); live.SlotVoice(clean, prev); test, and the runner case the review gave (SILT, FASCIA, SILT on one slot: the note in its own block, bit-exact; FASCIA -> SILT the control). |
| **C3** dialogs: SAVING and its message | **taken** | The `dialogs` step goes on through YES, SAVING's bar and the message after it, with the RECORDER open and with nothing of ours: each screen equal. |
| **C5** MOVE FOLDER changes RAM before the write | **taken** | `smp_lib_folder_move` and `folder_find_in` (a new folder) keep the 32-byte record and put it back when the +Drive refuses the write; `emu_lib_nest`: a refused MOVE FOLDER leaves the folder where it was, in RAM and read back. |
| **gchord** no failing control | **taken** | `gchord` runs 14 blocks; every note of a chord up to eight sounds (struck within the keep); the control: eight notes are not all sounding by the strike's next block. (At the runner's clock some struck notes go quiet again as the guard leaves voices out: the FUNC readings' question.) |
| **C6** the FUNC line in the manual | **taken** | Performance: "The DSP's timing"; v0.42's entry in the manual's versions. |
| **B3** SILT and CHORUS silent until the tables arrive | **deferred to v0.43** | Needs the wait measured on both processors (a coupled boot); the tables are 52 KB over a link of roughly 80 to 170 KB/s, so under a second once the link runs. Known in the notes again. |
| **C4** FX's tag and the strip over the track-pitch pop-up | **deferred to v0.43** | No step opens that pop-up yet: the step first, then the fix if it draws over it. |
| **C6** the 10 M instructions behind drivenav's `wait:16` | **deferred to v0.43** | With the UI latency reading (stock's menu against ours). |
| **S-B2**, **S-B3** SILT's DC on a held bow, 33 dB across GEST | **to the owner's ear, deferred to v0.43** | Model changes under the likeness rule: renders first. |

C5's fix showed the `drive` step's CREATE FOLDER had passed on the bug itself: with no +Drive in that
emulator run every write was refused, and the folder stayed only because the browser kept a refused change.
`emu_drive_nest` now answers the +Drive's writes as done (link16's own stub); the step tests the browser, and
`emu_lib_nest`'s refused-write case tests the refusal. The `drivenav` hand turn has a hand's pace between its
detents: back to back, the panel delivered five items for six detents (counted at our handler) once v0.42's
`press:14` wait moved those turns against the panel's timing; v0.41's script on the same build passed.
