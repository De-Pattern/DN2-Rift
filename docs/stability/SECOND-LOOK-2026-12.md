# A second look, December 2026 (the owner's handoff of 2026-12-22 12:47; Claude Opus 5.6)

One bounded pass over what was decided before. Every finding here is measured; what was not reached is said at the end.
Status: **in progress** (items 1 and 6 first).

## 1. The whole frame

### What still drops notes with the four rewrites in

`scripts/headroom_pattern.py`: eight RIFT tracks (2 FASCIA, 2 JUNCTION KICK, SILT, SPALL, STRATA, CONTOUR), the sixteenths at 120 BPM all struck on
the same block, default sounds, the unit's clock and stock load (LSOAK_UNIT=1, K 1.28, ENTRY 150,000 to 185,000, TAIL 348,000), 1,000 blocks.
"Old" is 0.62-t9's engines, "new" wip/c2 (FASCIA 2, SILT 2, slim STRATA, CYMBAL 2).

| | old | new |
|---|---|---|
| voice-blocks left out | 2,741 | 1,843 |
| voices ended by the deadline | 7 | 0 |
| blocks past the line | 1 | 1 |
| blocks with a voice left out | 789 | 240 |
| FASCIA: skipped blocks, two tracks | 590 + 656 | 21 + 18 |
| FASCIA: of a note's first 60 blocks, missing (median) | 59 | 2 |

**Correction (16:20).** The first version of this page said the notes left over only start late. That was wrong: it read the skip mask, which cannot tell a
strike that plays after seven blocks from one the guard **dropped** after keeping it six (KEEP_MAX). Counted by whether a voice ever ran
(`scripts/pattern_heard.py`):

| | 8 tracks, old | 8 tracks, new | 12 tracks, old | 12 tracks, new |
|---|---|---|---|---|
| strikes | 48 | 48 | 72 | 72 |
| **never sound** | **13** | **15** | **23** | **29** |
| on their own block | 10 | 14 | 7 | 14 |
| JUNCTION KICK dropped | 10 of 12 | 10 of 12 | 20 of 24 | 20 of 24 |
| SILT dropped | 0 of 6 | **5 of 6** | 0 of 6 | **6 of 6** |
| STRATA dropped | 3 of 6 | 0 of 6 | 3 of 6 | 3 of 6 |
| FASCIA dropped (and of its first 60 blocks missing, median) | 0 (59) | 0 (2) | 0 | 0 |

Two faults, both the guard's:
1. **JUNCTION's kicks**: nearly all dropped, before and after the rewrites. Testers' "a drum that doesn't always trigger" is this kind.
2. **SILT 2 is refused where SILT 1 was let in late**: a regression of 0.62-t12's, found here before its gate.

**What drops them is the margin, not the engines.** In the 240 blocks where a voice was left out, our part ended a median of **77,000 cycles before the
line** (P - TAIL). The guard lets a strike in only under LIMIT, which stands P/8 (83,333 cycles) before that line. That margin was set for engines whose
next block could cost three times their last. The rewritten ones cost the same on every block of a note.

So the next gain is in the guard: the two faults above, then stage 2 of the budget (admission on a sum of known costs, against HARD), not a fifth rewrite. Replayed on this trace, its rule
sounds 44 of the 48 strikes on their own block (67 of 72 on twelve tracks); today 14 do.

### The table

(to come: every engine and mode on one tree, struck and held at K 1.28, bytes, floor against measured cost)

## 4. What was deferred or declined: which reasons still hold

Read from `docs/qa/TAKEN-stability.md`, HEADROOM's results and the fresh-eyes list. On paper unless a figure is given.

**The reason is gone: open again**
| item | the reason then | now |
|---|---|---|
| **JUNCTION's floor at the slot's own record** (report 37's third change) | no code room: 6 bytes free | 39,950 bytes free. It is also part of why JUNCTION's kicks are dropped in the pattern above: the strike asks its own measure (about 40,000 for a KICK that costs 32,270), and the fixed floor, 53,000, overrides it. **Tried next**, behind a switch; `dcrush` at K 2 is its acceptance scene |
| Trial D (the halfway credit after the table) | no code room | room; judge it after the floor, which may make it needless |

**Made moot by the rewrites** (they concern FASCIA 1 or CYMBAL 1, which stay in the source behind their switches)
TWIN_FAST; live.CULL; L2_TABLES; F80 (the lean form's TUNE step); report 51's option A, report 53's Q1 and the heavy patch's 225,000-cycle strike (the FORM
LFO cases: FASCIA 2 has no formant); F46's CYMBAL band; the MELT, FORM and two-body floors.

**Expected to be gone, to be run, not assumed:** F78 (a vibraphone alone silent from 12 stock tracks up: its strike asked 108,000, FASCIA 2's costs about 19,300).

**The reason still holds**
| item | why |
|---|---|
| SMEAR_HOT_L1, ONE_VOICE_HEAVY | both wait on the unit: the silent-FASCIA test on 0.62-t9 comes first |
| F77 (a retrigger costs more on the unit than in the runner) | needs the unit |
| F79, F97, F99, F67, Q1, F50 (OFF's tests) | each needs the sum of stage 2, which is next |
| F89 (a knob lock on alternate steps) | JUNCTION's other types still have it; with stage 2 |

## 5. The two unit faults without a proven cause

Re-derived from the owner's report, photos and today's source before reading the earlier reply.

**The reboot near the end of saving a long take (2026-12-21, 0.62-t4): still not proven.**
- New from the evidence: after the reboot the RECORDER read "66 S FREE", the whole area. The take gets into the project's list only when the save is idle
  (`smp_pl_list_ok`), so the reboot came **before the save had finished**, not in the hand-over to TRIM (one of the two leads the first reply left).
- Read and not the cause, on paper: the packet receiver (every write bounded by its window), the last window's arithmetic for a take that fills the area,
  the level drawing, the normaliser's gain, the DSP's check of each chunk (256 words a block, spread over blocks).
- The emulators had already run the full 66 s take, saved and normalised, with no fault. What no scene does: that save **while a voice of ours still sounds**,
  as his held SMEAR note did. The two processors' emulators do not run together for a minute of audio, so this is a limit, not a plan.
- **What would settle it:** a word kept in memory that says which stage the save was in, and the processor's own record of why it last restarted, both shown on
  RIFT SETTINGS' FUNC line after a reboot. Small, changes nothing heard, and also tells a crash from a power dip. Proposed for 0.62-t13 or after.
  Whether that memory survives a restart on the unit has to be tried.

**FASCIA silent after an update:** nothing to add until the owner's test on 0.62-t9. Not looked at again.

## 6. The gate

**6.5 of a gate's hours were a queue.** The ColdFire emulator steps (23,334 s in 0.62-t9's log, the longest 1,759 s) ran one behind the other, on one core,
while the DSP parts used eight of twenty. They share nothing: each is its own process with its own files. `ship_gate.py --emu-jobs` (six on the
laptop, `5b8356c9`, first used by 0.62-t11's gate) runs them side by side. The steps, their checks and what counts as unchanged are the same; the gate checks
first that no two steps write the same file, and a failure still stops everything (tried: 6 s). Five steps by hand: 489 s against 1,169 s.
Expected: about an hour and a quarter of ColdFire steps. To be measured on t11's gate.
