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

Gate: link16's `notsaved`, and the step `recfail` (the screens). 

## The release review (`qa/v0.62-t19`, d24a03c8, on e427d5a7)

| item | decision |
|---|---|
| **A1** a load and a recording share a slot | **Taken, and reproduced** (link16 `loadrace` on the code before: the take gone, its slot the loaded sample, the answer "saved"). One rule for both, `smp_slot_free`; the load's end looks again and takes the next free slot. It fits the owner's report; whether it is what happened there depends on a load having been under way |
| B1 a failed reload opens TRIM without a word | Taken: asked again twice, then SAVED, NOT RELOADED (why 8); YES tries again, NO goes on to TRIM |
| B2 "not yet" needless, stale, heavy | Taken: a load's own progress and a project switch count as movement; it goes when the copy is in; only over the RECORDER, never another page |
| B3 the slot names frames the +Drive does not have | Taken: NO empties the slot (the screen says DROP), only while it still holds that take of that project. Left: between the failure and the answer a directory save can still write it |
| C1 a second save over a good copy | Taken: from the reload on, "again" is the reload |
| C2 REC dead after 9; 2 has no retry | Taken: a save that stopped moving is ended and can be saved again. 2 keeps YES:OK: the FLEX buffer still holds the take |
| C3 a stalled send only gives way to a recording | Taken: 2 minutes without a packet when nothing waits, 20 s when a recording does. The sender in a hidden browser tab is not measured |
| C4 ERASE MOD DATA in the middle of a copy | Taken |
| C5 one message at a time | Deferred: a lost save is said before a copy; a queue later, with the one status word the review proposes |
| C6 `recfail` has no control | Taken: five screens drawn, 12 must not come up over a page, 8's NO must open TRIM; no line is over 23 letters |
| C7 FDBK raised from 0 inside a note; TREM renders | Deferred to the next build: a runner scene; the renders to the owner |
| QA on Q-R-49: a limit before the outputs | Deferred, not declined: DSP code, so a full round; first in line for the next build's stability work |
| F158 (auditor): a lone held SILT note that nearly fits is heard one block in 48, SAFE and OFF | Known issue in t19; the return is to ask its cost first, next build |


## The first gate, and the second pass on lost takes (2026-12-28 and 29)

- **The first full gate (1b0af8e3's parent) failed at the machine screens:** a track cleared within 100 ms of a knob turn with FUNC held kept
  the machine's old values. In released builds too. Fixed in 1b0af8e3. Every ColdFire step now runs before a gate is asked for.
- **The owner's lost take:** he had loaded no samples, so A1 is not shown to be its cause and the report stays open. A second reading of the
  save path found five more ways to fail in silence, all closed in ef7cab70 with link16's `notcopied`: a copy whose slot is empty, a project changed
  before the copy, a second failure while one is told, the slot list's write refused once, and YES = SAVE AGAIN when it cannot be. A copy
  still waiting after 2 minutes is said on any page.
- **C5** (one message at a time) is now taken: up to eight wait their turn.
- **PTN + KEYBOARD** (DN2 mk2's 834d912b) and **TEMPO + YES** on a SLICE track: real faults the steps showed once the emulator held two keys of
  one row. Fixed. `tempoyes` now reads stock's own held key, the word the code asks.
- The manual's version history from v0.54 to v0.61 (af97d188) is in.
- **DN2 mk2's question (its F91): takes closed before FILE NAME.** RIFT had the same gap: a take whose screen was closed at TRIM or FILE NAME
  by a page key, or that ended with the RECORDER closed, stayed in the project and never went into RECORDED, unsaid. Taken: it goes in under
  the name it has, with the same messages. In the step `recfail`, by [TRK] on the panel, with two controls.

## The release review, second pass (`qa/v0.62-t19`, c3866264, on f43bdf54)

| item | decision |
|---|---|
| **B2** a landed copy is untold only for the take named last | Taken (`rs_in`), with a fact in `notcopied` |
| **C1** the RECORDER left open when a message goes by itself | Taken, in `recfail` |
| **C2** a waiting copy hides a real failure behind it | Taken: 12 comes last, in `recfail`. A ninth message is still dropped: eight copies can wait at most |
| **C3** the slot list refused for ever, never said | Taken: SAMPLES NOT SAVED after a minute, then a try every 30 s; in `notcopied` |
| **B4** 14 says the take is gone; 9 after a whole save says NOT SAVED | Taken: IN ITS OWN PROJECT; 9 in the reload is SAVED, NOT RELOADED. That screen's NO goes to TRIM only while the slot is that take's (`smp_save_mine`, in `norm`) |
| **B1** NO on TAKE NOT SAVED drops a take that still plays | Deferred: the label says DROP, and YES can be pressed for as long as he likes. Kept in RAM it needs the slot left out of the slot list's write: next build |
| **B3** FUNC within 100 ms of a knob: any write through the setter | Deferred to the next build, first in the emulator: who else writes through it. In every released build |
| **B5** the owner's lost take | Open. Both questions asked (TODO) |
| C4 `kh_key` if KEYBOARD's release never comes; two word sizes | Deferred: no way for the release to be lost was found |
| C5 scenes | 5, 14 and 15 drawn now; `untell` and the order have facts. A project changed during a copy: not run yet |
| Proposals: a switch that waits for the copies; one status word a slot | Next build's stability work |

Room for it: CONTACT's and LIGATURE's logos are out of the ColdFire page (neither is in any list). LIGATURE's comes back with it in January.

**DN2 mk2's reply of 2026-12-29 04:57 (taken, reproduced):** the slot list's retry had no limit, and a project switch waits for that write: a
+Drive that refused for good held every switch, unsaid (new in this build; not in 0.62-t18). While a switch waits, the second refusal now puts
the change into the project's own list, which the switch writes first and reports if it cannot. In `notcopied`, with its control.
