# The scoreboard (owner, 2026-12-22): notes that don't play

Re-run for every build; in every release post in plain words. Runner, unit clock (K 1.28), GUARD SAFE, 999 blocks of
`pat_busy.json` (8 RIFT tracks, 48 strikes) and `pat_12.json` (12 tracks, 72 strikes); `scripts/pattern_heard.py TRACE`.

**A note is lost if it never plays, or plays under 8 blocks (5.3 ms: a tick).** The owner's table asked only for "never sounds". A trial the
same day showed that number can be met by making ticks (last row), so the target of 0 is held against LOST.

| engines and guard | 8 tracks: never | ticks | **LOST of 48** | on their block | 12 tracks: never | ticks | **LOST of 72** | on their block |
|---|---|---|---|---|---|---|---|---|
| target | 0 | 0 | **0** | 44 | 0 | 0 | **0** | 67 |
| 0.62-t9's engines (`wip/headroom-1f`'s traces) | 13 | 16 | **29** | 10 | 23 | 23 | **46** | 7 |
| new engines today (FASCIA 2, SILT 2, STRATA slim, CYMBAL 2) | 15 | 2 | **17** | 14 | 29 | 5 | **34** | 14 |
| + JUNCTION's own floor, half credit (`wip/jfloor` e714ef4f; not merged) | 13 | 5 | **18** | 17 | not run | | | |
| + a waiting strike first (`KEPT_FIRST`; off, not merged) | 1 | 16 | **17** | 15 | 12 | 26 | **38** | 12 |
| **new engines, KICK and TOM at half rate** (2026-12-22 23:24) | 15 | 2 | **17** | 14 | 28 | 5 | **33** | 17 |
| + KICK's expected cost and floor its own (`wip/j3`; not merged) | 15 | 2 | **17** | 14 | 28 | 5 | **33** | 17 |
| **0.62-t13 as it ships: the same with SILT 1** (2026-12-23) | 10 | 2 | **12** | 14 | 23 | 5 | **28** | 17 |
| SILT 2 under SILT 1's guard rule (floor 30,000, a kept strike half, its cost cleared; the review's B1 a; not shipped) | 14 | 3 | **17** | 14 | 28 | 5 | **33** | 17 |
| 0.62-t14 at `4fbd504d`: a reserve of P/32 whatever stood behind the voice (not shipped: the auditor's F125) | | | **6** | | | | **17** | |
| 0.62-t14 at `e45de346`: the deadline counts all sixteen slots behind it (`HARD_BEHIND`; not shipped) | 0 | 8 | **8** | 17 | 8 | 13 | **21** | 21 |
| **0.62-t14 as gated** (`cf392116`; measured on `2648d473`, the same engines): only RIFT's slots counted | 0 | 7 | **7** | 18 | 6 | 13 | **19** | 21 |
| 0.62-t15, first tests: the same with stock's chorus, delay and reverb at rest (nothing sent to them) | 0 | 3 | **3** | 28 | 0 | 9 | **9** | 34 |
| **0.62-t15** (`8e91bc22`, 2026-12-24: LIGHT put right, F130 and F131; nothing sent to the effects, so they rest) | 0 | 0 | **0** | 34 | 0 | 1 | **1** | 36 |

(0.62-t15's row: no frame past the line after block 0, worst 337,164 and 357,231 of 368,667, no kill. In these patterns the frame is crowded, so SILT and FASCIA 2 notes struck there may be LIGHT, by design. A project
that uses the effects has up to 170,000 cycles less and will lose more: to be measured. The rows from 0.62-t13 to 0.62-t14 had every FASCIA 2 note LIGHT, F130.)

(12 tracks, last row: the owner's count, any block within 12 of the strike, says 13 never; by blocks played before the slot's next strike it is 12.)

To add: the owner's kind of project (14 stock FM tracks + FASCIA, ENTRY 222K), a long soak.

## Why no guard rule reaches 0 on the 8-track pattern

Median cycles a block while sounding, unit clock figures from the trace: JUNCTION 22,530 + 22,538, STRATA 21,026, SILT 20,670, CONTOUR 16,386,
FASCIA 6,851 + 6,852, SPALL 6,522: **123,375** for the eight.
Room for voices up to HARD (fit over the trace: end - entry = 0.88 x voices + 41,139): **97,801** at ENTRY 150,000, **57,934** at 185,000.
The eight do not fit at either. A rule only chooses which notes are lost.

`headroom_admit_sim.py`'s forecast for stage 2 (44 of 48) counts a note as sounded on the block it is admitted; the same replay ends 33 voices
early to hold the sum. It is not a forecast of LOST, and stage 2 needs one before it is built.

**After KICK's half rate** (JUNCTION's median 15,700 a voice, 22,530 before): the eight need about 106,600. Short by about 9,000 at ENTRY 150,000 and 49,000 at
185,000. No block ends past the line on 8 tracks any more (worst 312,700 of 318,667; it was 331,500); 12 tracks still has block 0 over (365,884).
The counts did not move: 10 of 12 kicks are still refused.

**Corrected 2026-12-23 00:18: the kick's strike block is not the obstacle** (this page said so for half an hour). A kick struck again with the same knobs reuses its set-up
(HIT_CACHE): in the trace of trial B below its first block costs 14,800 to 18,000, not 46,700. What stops notes is the guard's reserve. HARD stands P/16 (41,667)
before the line: with both kicks playing at ENTRY 150,000 the voices end at about 264,000 of 318,667 while STRATA and SILT, 37,000 together, stay stolen.

| trial on the cheaper KICK (none merged) | 8: never | ticks | **LOST** | 12: never | ticks | **LOST** |
|---|---|---|---|---|---|---|
| A: `wip/jfloor`'s HALF_CREDIT, FLOOR_TO_HARD, TYPE_ROOM (`wip/j3a`) | 13 | 5 | **18** | 23 | 10 | **33** |
| B: A + KEPT_FIRST (`wip/j3b`) | 0 | 16 | **16** | 8 | 26 | **34** |
| A with HARD at P/32 | 9 | 5 | **14** | 23 | 8 | **31** |
| **B with HARD at P/32** | 0 | 11 | **11** | 2 | 23 | **25** |

B at P/32 is the first change that loses fewer notes on both patterns; voices play 3,771 blocks in all on 8 tracks (2,954 on wip/c2) and 5,060 on 12 (4,411). **Not mergeable yet:** on
12 tracks block 624 ends 7,432 past the line (at P/16 only block 0 does), and dcrush at K 3, GUARD OFF, has run 22,498 past the deadline, more than P/32 (20,833) leaves.
What is left on 8 tracks (forecast from trial B's trace at P/16): at ENTRY 150,000 all eight would end 13,500 to 18,300 before the line, so P/32 is a little too much for them:
about 8,000 cycles fewer in the eight would let them all sound. At 185,000 about half the blocks fit with no reserve at all; the worst is 27,400 over.

What lowers the sum (JUNCTION alone will probably not be enough: docs/junction2-plan.md): JUNCTION (KICK 45,163, SNARE 64,542, HAT 59,953, CLAP 72,753, TOM 50,792 at the strike, rprof cycles; the rewritten CYMBAL
14,722), then STRATA, SILT and CONTOUR, then LIGHT.

**2026-12-23 05:21, `wip/gap32` (`816cbd59`): the smaller reserve with a deadline check in every sounding engine.** Every row carries SILT 1.

| build | 8: never | ticks | **LOST** of 48 | 12: never | ticks | **LOST** of 72 |
|---|---|---|---|---|---|---|
| `wip/t13` (0.62-t13) | | | **12** | | | **28** |
| `wip/gap` (cheaper idle slots) | | | **12** | | | **26** |
| `wip/gap32` (+ every engine checked, HARD at P/32, a waiting strike first, trial A's floors) | 0 | 8 | **8** | 0 | 23 | **23** |

Worst end 308,336 on 8 tracks (none past 318,667). On 12 tracks only block 0 is past it (377,682), as in the builds before; the next worst is 311,136, so the older trial's block 624 no
longer passes the line. What is left are ticks: notes that start and are stopped within 8 blocks. **Not mergeable yet:** the auditor has not attacked it, no scene cuts each engine at its
own checks, and `dcrush` has not run on it.


**2026-12-23 12:16, `wip/next` (`016e8a0c`): P/32 with the auditor's F119 to F121 taken, parking and the metronome fix in; before the day's engine savings.** SILT 1.

| build | 8: **LOST** of 48 | 12: **LOST** of 72 |
|---|---|---|
| `wip/next` | **6** (FASCIA 2, STRATA 4) | **16** (JUNCTION 7, STRATA 5, FASCIA 2, SILT 2) |

No block past the line on either but block 0 (every build's).

**2026-12-23 14:50, 0.62-t14 as it goes to the gate (`wip/t14`): the same with the day's engine savings (64-bit copies off).** SILT 1.

| build | 8: never | ticks | **LOST** of 48 | on their block | 12: never | ticks | **LOST** of 72 | on their block |
|---|---|---|---|---|---|---|---|---|
| **0.62-t14** | 0 | 6 | **6** (FASCIA 2, SILT 2, JUNCTION 1, STRATA 1) | 19 | 0 | 17 | **17** (JUNCTION 7, STRATA 4, FASCIA 3, SILT 3) | 24 |

Worst end 299,041 on 8 tracks, none past the line; on 12 only block 0 (373,600). The savings did not move LOST.

**What the six on 8 tracks are (from the trace).** At ENTRY 185,000 the voices end at 286,000 to 294,000 with one or two stopped, and HARD stands at about 297,800: the frame is full, no rule
finds room. At ENTRY 150,000 they end at 271,000 to 282,000 with one stopped: a SILT (25,000 ringing) misses by about 1,000 to 4,000. Ringing cycles there: SILT 25,000, STRATA and JUNCTION 14,000 each,
CONTOUR 11,900, FASCIA 11,200, SPALL 11,300. **SILT is the voice whose cost decides the next step.**

**2026-12-24, 0.62-t15 as it goes to the gate (`wip/t15`; counted on a2e5524b, whose engines and guard are the build's but for FASCIA 2's retrigger fix and PARK's sum).** SILT 1 with LIGHT.

| build | stock's chorus, delay, reverb | 8: **LOST** of 48 | 12: **LOST** of 72 |
|---|---|---|---|
| **0.62-t15** | at rest (nothing sent) | **0** | **1** (a tick) |
| **0.62-t15** | all three in use | **4** | **19** (4 never sound) |

At rest the worst ends are 337,164 and 357,252 of a line at 368,667; none past it, no voice cut. In use the line is 318,667, none past it, one voice cut on 12 tracks. Every row above this one was counted
with the three effects running their full cost on silence, as stock does.

**2026-12-26 19:50, CORRECTION: every LOST figure above this line is too low.** `scripts/pattern_heard.py` took a voice as playing when its cost word was over 1,500 and the skip mask did not name it.
A stolen voice keeps its last cost, and the mask passes over a voice left out at under AUDIBLE_COST (8,000), so a FASCIA note stolen two blocks after its strike counted as playing to its end. It also
counted the harness's own restart (every 250 blocks) as the note coming back. Now a voice ran only if it was neither stolen nor left out (its counter), and a note ends at its steal. The same traces, counted again:

| build | stock's effects | 8: was | 8: **LOST** of 48 | 12: was | 12: **LOST** of 72 |
|---|---|---|---|---|---|
| 0.62-t14 (`trace14c`) | full cost | 7 | **13** | 19 | **39** |
| 0.62-t15 (`t15b`) | in use | 2 | **14** | 15 | **40** |
| 0.62-t15 (`t15r`) | at rest | 0 | **0** | 8 | **17** |
| 0.62-t16 (`t16c`) | in use | 3 | **10** | 13 | **31** |
| 0.62-t16 (`rt16c`) | at rest | 0 | **0** | 3 | **10** |

0.62-t13's and older builds' traces were not kept: their figures are too low by an amount not known. Trials turned down or taken on the old count (BM, BN, `light`, `opt`) are to be judged on the new one.

**2026-12-26 20:35, `wip/stage2b`: the voice budget's stage 2, second part (`guard.AFTER_WAIT` 6).** New count; three effects in use.

| build | 8: **LOST** of 48 | 12, first 749 blocks: **LOST** of 48 | worst end |
|---|---|---|---|
| `wip/smp` (`n1`) | **10** | **17** | 292,501; 294,381 |
| + AFTER_WAIT (`bp`) | **7** | **13** | 296,554; 297,415 |

The line is 318,667. What is left on 8 tracks is a true shortage (a 30-block replay of one chord, LSOAK_ENTRY 185,000): seven voices ring and end at 291,000 to 293,000 of HARD's
292,710; the eighth, a FASCIA, needs 15,000 to strike and 11,500 to ring. No rule finds that room: only cheaper voices do. A ringing block: SILT 17,300, STRATA 10,700 to 16,700
(860 a partial, twelve at most), JUNCTION 12,800, FASCIA 11,500, CONTOUR 10,800, SPALL 8,400.

## 2026-12-27, `wip/t20` 09417f7e: JUNCTION's `BACK_LEAN` (894 cycles a ringing voice a block)
Seed 1, 998 blocks, the effects in use, stock's tail set 22,000 less, as 0.62-t18's forecast (7c5f30f7):

| pattern | 0.62-t18's forecast | with `BACK_LEAN` |
|---|---|---|
| 12 tracks | 15 of 72 (FASCIA 6, JUNCTION 7, SILT 2), 3 kills | 14 of 72 (FASCIA 6, JUNCTION 6, SILT 2), 4 kills |
| 8 with two sample tracks | 3 of 48 (FASCIA 3) | 3 of 48 (FASCIA 3) |

One note, one run: too little to call a gain. `COPY_TWO` (a055d204) is not in this count. (09417f7e also has the changes 0.62-t18 took after its forecast.) FASCIA now loses as many as JUNCTION on 12 tracks, and all three on the mixed pattern: it is next.

## 2026-12-28, `wip/t21` 9e564eae beside 0.62-t18 (51471404)
The same settings, run side by side: seed 1, 998 blocks, the effects in use, stock's tail set 22,000 less (LSOAK_TAIL 326000). wip/t21 has FASCIA's cheaper TREM and DUST (not in these patterns) and the
walk's lean copy (the bell 10,615 -> 9,631).

| pattern | 0.62-t18 | wip/t21 |
|---|---|---|
| 12 tracks | 12 of 72, 3 kills, worst end 317,736 | 10 of 72, 3 kills, worst end 319,483 |
| 8 with two sample tracks | 3 of 48 | 3 of 48 |
| 8 tracks | 0 of 48 | 0 of 48 |

One seed: two notes are a small gain, not yet a proven one. No block over the runs' line, nothing non-finite.
