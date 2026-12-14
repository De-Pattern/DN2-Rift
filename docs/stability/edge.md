# FASCIA on a busy frame: the tester's unit (2026-12-12; for v0.58, not decided)

## What the unit shows (v0.56, #claude-troubleshooting-rift, 2026-12-11; photos read 2026-12-12)

One FASCIA track (the vibraphone), VOICES 1, a note every other step; the stock machines idle.
RIFT SETTINGS' FUNC lines:

| GUARD | TRK | LIMIT | ENTRY | WORST | DEADLINE |
|---|---|---|---|---|---|
| SAFE | 3K | 248K | 207K | -15K | 31 |
| LOOSE | 63K | 246K | 182K | -48K | 675 |
| OFF | 79K | 239K | 183K | -66K | 562 |

ENTRY is the stock's time before our part: about 183-207K on a one-track project (the owner's 14-FM-track project:
222K). WORST is LIMIT less our part's end, so OFF ends about 305K into the frame. LIMIT = P - TAIL - P/8 gives
P - TAIL about 322K (P about 667K): the stock's measured tail is about 345K. That leaves RIFT about 140K of the frame,
about 100K of it under HARD (P - TAIL - P/16, where FASCIA's own deadline stands).

## The runner reproduces it (fsingle, K 1, TAIL 328,000, the vibraphone)

- OFF at ENTRY 183,000 ends at 271,678. The unit ends at about 305K, so the unit's K is about 1.1-1.3: the
  emulator's K 1 is close to a unit, and K 3 is a stress three times over.
- SAFE and LOOSE: **0 of 3 notes start** at ENTRY 183,000 and 207,000, on stab/v0.58 (strike halfway between LIMIT
  and HARD) and so on v0.56/v0.57 (strike against LIMIT).
- The walk's own cost with no voice is about 29,700 at K 1. The vibraphone's voice is about 59,000. FASCIA's strike
  floor is 108,000 (its heaviest audition strike, 94,510, plus a seventh).

## Why

On paper a strike needs ENTRY + the walk before FASCIA + 108,000 to be under the strike line. On the unit, FASCIA's
real cost lands at the deadline itself: the crackles on OFF are that deadline cutting it on some blocks (DEADLINE
562/675). On this unit and project, one voice really is at the edge of the time the guard allows.

## Tried (stab/v0.58, `guard.EDGE_FASCIA`, committed OFF: the generated code is unchanged)

FASCIA is admitted against HARD itself (no quarter on a sounding voice, a strike at HARD, not halfway), with its floor
the heaviest measured strike (95,000). fsingle K 1: notes start up to ENTRY about 170,000 (before: 150,000), not at
183,000. At K 3 (TAIL 0.29 P) our part still ends past P - TAIL at ENTRY 200-230K (476-482K against 473K). That is the
deadline's fixed P/16 not covering the work after FASCIA at K 3, a pre-existing overshoot (v0.56 too).

## What would settle it

1. **The TAIL readout** (v0.57's third FUNC line, `DEAD WIPE TAIL`) on this unit. If TAIL is a spike held for
   seconds, the auditor's F16 (`TAIL_TWO`: the tail raised only by a reading two frames in a row reach) frees the
   room. If it is steady, the frame is really that full.
2. **A measured deadline instead of P/16** (proposal): DEADLINE = P - TAIL - POST - P/64, where POST is the work
   after the FASCIA walk (OURS_END less the walk's end), peak-held like TAIL. It calibrates itself: about 25K on the
   unit gives about 17K more room than HARD; at K 3 it shrinks, so no overshoot. It needs two guard words (one
   transient). Only GUARD+0x3C and TAIL_R1 are free, and TAIL_R1 is F16's, so the memory map needs a decision first.
   For the auditor to attack before any code.

Ideas, not decisions. Nothing here changes v0.57.

## Measured after (2026-12-12 07:30): where the time past the deadline goes

- In RIFT the FASCIA walk runs last, and `end_mark` (OURS_END) follows it at once. GLASS, ANALOG 2, the sanitizer and
  ping's tail come after OURS_END and are measured inside TAIL. So "the work after the walk" in the proposal above is
  not where the time goes.
- **fsingle, K 1, the vibraphone, OFF (deadline only).** ENTRY 183,000 plays, ending at 271,678 (HARD 297,000).
  ENTRY 215,000 and up: no note sounds, and our part ends at ENTRY + 29,700, the walk with no voice. The deadline ends
  the voice before it is heard once ENTRY + the voice passes HARD. That is the unit's OFF crackle: its ENTRY wanders
  across that line (183-207K).
- **fsingle, K 3, TAIL 0.29 P.** The worst end is 482,504 with HARD at 431,667: about 51,000 (about 17,000 at K 1) runs
  past the deadline's check before OURS_END. That is the voice's own work after its last check (the body is checked
  only at modes 4, 8, 12 ..., then the output stage and the fade) plus the walk's fixed epilogue. P/16 (41,667) under
  P - TAIL covers it at K 1 and not at K 3.
- **So the proposal changes:** POST is the time from FASCIA's last deadline check to OURS_END, per block, peak-held.
  It is about 17K on a unit-like clock, so DEADLINE = P - TAIL - POST - P/64 gives about 14K more room than HARD
  at K 1. At K 3 it is 20K less, which fixes the overshoot. Measuring it needs the check's clock kept (one transient
  word) and POST (one word).
- **The tester's unit needs more than that:** OFF ends at about 305K with P - TAIL about 322K, so even P - TAIL - P/64
  (about 312K) is only just enough. The TAIL readout comes first.

## CONTOUR's late notes (the owner, 2026-12-12 08:24): "FDBK past 2 delays the note almost a second; 5-6 inaudible"

- **The model** (live.py, which the DSP equals bit for bit):
  - 432 combinations (8 surfaces x FM 0/8/20 x FDBK 2-8 x C2/C3/C4) all start in their first block.
  - 250 random patches at FDBK 3-6: one starts late, at 100 blocks (67 ms), and none is silent.
  - So the synthesis does not make this delay.
- **The runner's new `csingle`** (one CONTOUR note held, K 1, TAIL 328,000; a diagnosis step, not gated):
  - v0.58 at ENTRY 183,000: FDBK 0, 3 and 6 are each heard from the block after the strike.
  - v0.56 at ENTRY 200,000: none is heard in 80 blocks, at any FDBK. The strike is left out and kept, and waits for
    LIMIT.
  - v0.56 at ENTRY 60,000: every FDBK is heard at once.
  - A voice costs about 42,000 at K 1, and FDBK adds about 500.
- **Likeliest reading.** On a busy unit a kept strike waits until LIMIT comes up. TAIL eases by 1/4096 a frame, so
  that takes seconds. A note a little dearer waits longer or never.
- **Asked of the owner:** the same note on GUARD OFF, and the FUNC line with FDBK 5 held.

### The owner's answer (11:11): CONTOUR fine once the idle ORGAN, SMEAR and ONESHOT tracks were removed (seven JUNCTION stayed)

csingle with `CS_IDLE` (machines on tracks 1.., never struck), K 1:

| idle tracks | our part's end at ENTRY 60,000 |
|---|---|
| none | 102,555 |
| ORGAN | 103,258 (+700) |
| SMEAR | 103,724 (+1,200) |
| ONESHOT | 103,359 (+800) |
| seven JUNCTION | 107,420 (+4,900) |

At ENTRY 190,000, ORGAN + SMEAR + ONESHOT idle: CONTOUR is still heard from the block after its strike (skips 4
against 1: the idle slots' own tests). In the emulator an idle track costs RIFT almost nothing. On the unit one of the
three must cost much more, or must not be idle at all. SMEAR processes its input, and a sample track may hold a
voice. Next: which one, from the FUNC line with each loaded alone.

### Solved (2026-12-12 11:58): CONTOUR's silence was a rescue that never came (not the guard)

The owner's patch:
- ORBIT: TUNE 0, RATIO 40 (1.0), SIZX 90, SIZY 90, CNTX 0, CNTY 0, ROT 0, DRFT 0.
- LAND: EDGE, MORPH 0, WARP 104, FOLD 22, FM 17, FDBK 5, GRIT 27, LEV 100.
- Played at C3, with GUARD OFF, ENTRY 46-58K and DEADLINE 0: the DSP was not short of time.

What happens: below B3 the orbit settles into a period-2 cycle 5.7e-5 wide. z moves more than RESCUE_TOL (2^-20)
every sample, so v0.35's rescue never counts it as stopped, and the output sits under -85 dB. At FDBK 6 it creeps for
a while, which is the late start.

The fix is `live.RESCUE_RANGE`, with the DSP the same: stillness is z's whole range since the count began, under 2^-10
(-60 dB peak to peak), for RESCUE_N samples. Two voice words were added (zlo, zhi).
- **The owner's patch:** C2 and C3 at FDBK 2-6 are all heard, rescued after about 11 ms of silence. C4 and up are
  unchanged.
- **120 random patches:** 103 are bit-identical. The 17 that differ had all stood still for 512 samples first; 12 of
  them were silent or nearly silent before and now sound.
- **Runner `contour`:** bit-exact, with a new case for the owner's patch over 40 blocks (the rescue and after).
- The old test stays behind `RESCUE_RANGE = False`.

## After the auditor's report 11 (F30-F34; 2026-12-12 15:20 ET)

- **Corrections (F34).**
  - At ENTRY 215,000 and up in `fsingle`, the voice is never entered. OFF still tests a strike against its floor less
    P/8 (`_mask_only`), so it is not the deadline cutting it.
  - Since BUDGET, OFF is not "deadline only" for a sounding voice: the last resort leaves it out.
- **The measured deadline as proposed is withdrawn (F31-F33).**
  - POST counts the voices behind FASCIA, so it jumps on FASCIA's own strike.
  - It starts at 0.
  - "The last check" is not the check that fired.
- **What is taken instead (F30): `fascia.program.DEAD_GATES`.**
  - The deadline is also checked after the exciters (before body A's coefficients) and before body B. Body A's
    coefficients and body B are skipped on a met block.
  - The post stage is tested ahead at its own last cost on the slot: `guard.POSTC[t]`, in COST_PERC's free words (Ask
    2). A slot's first note is tested at 52,000 (WATR's 49,900). The stage is measured again each block.
- **Measured with the auditor's `audit_post.py`** (water glass, SAFE, TAIL 328,000):
  - Before: K 1.6 ENTRY 124,000 ended at +14,403 past P - TAIL, and K 1.8 ENTRY 98,000 at +17,037.
  - After: -19,536 and -20,257. The deadline now meets the block (2-4 blocks killed, faded) instead of the frame
    running late.
- **Next:** the strike's expectation from the slot's own last strike (F30 (3)). Then the scene with every audition
  patch at its latest entry, at K 1.3 and 2.
