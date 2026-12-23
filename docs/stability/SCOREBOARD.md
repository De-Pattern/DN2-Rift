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
The counts did not move: 10 of 12 kicks are still refused. A kick's strike block takes 36,508 (rprof) where its held block adds about 15,700, and the six other voices leave
about 10,000 up to LIMIT at ENTRY 150,000. Likely next lever, not yet tried: the strike's set-up spread over more than one block.

What lowers the sum (JUNCTION alone will probably not be enough: docs/junction2-plan.md): JUNCTION (KICK 45,163, SNARE 64,542, HAT 59,953, CLAP 72,753, TOM 50,792 at the strike, rprof cycles; the rewritten CYMBAL
14,722), then STRATA, SILT and CONTOUR, then LIGHT.
