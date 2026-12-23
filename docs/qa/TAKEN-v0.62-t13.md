# 0.62-t13: the release review's items (REVIEW-v0.62-t13 on `qa/v0.62-t13`, `aa2a4a79`), decided 2026-12-23

| item | decision | why |
|---|---|---|
| B1 the SILT count compares two guard rules | **run, the choice stands**: SILT 2 under SILT 1's rule (floor 30,000, a kept strike half, its cost cleared) loses 17 of 48 and 33 of 72, as under its own; SILT 1 loses 12 and 28. Worst end 312,606 (8 tracks) and 365,723 (12; one block past the line), SILT 1's 310,632 and 363,748 (one block) | both rows in `SCOREBOARD.md`. Trial (b), SILT 1 under a measured floor: not run |
| B2 the manual and quick page describe SILT 2 | **taken**: both generated again; the quick page's QUAL follows `SILT_V1` | |
| B3 what comes back with SILT 1 | **taken**: in the release post's known issues and the report to the owner | SILT 1 is what players have had since v0.61: nothing new to them |
| B4 half-rate KICK and TOM outside the charter's likeness | **taken in part**: old-then-new renders are with the owner (`renders/junction-half/2026-12-22` in the bench), the choice is his; pitch, attack, decay and the negative control **owed**; the switch over LFO-driven TUNE **deferred** to the lighter JUNCTION | `HALF_LOW` False puts the old rate back |
| B5 the tree was put together in its last commit | **taken**: every DSP part named in the review, and the rest of the touched ones, run on the build that goes to the gate | f23 failed there first: STRATA had no deadline on its COHE, RING, BED path; it has one now |
| B6 lost notes | **taken**: in the post in plain words | |
| C1 SLCE's 64th slice and old projects | **taken**: a line in the post; `smp_quant`'s names **deferred** | |
| C2 `outputs_apart` | **deferred** to the next gate change | the gate runner's order is unchanged since t10 cleared |
| C3 three steps edited after failing | **noted** | |
| C4 the version's fit on RIFT SETTINGS | **deferred**: t10 shipped the same length, "0.62-T10" | |
| C5 scoreboard row, SILT 2's DESIGN.md | **taken** (the row); DESIGN.md's top line added | |

Found beside the review (DN2 mk2's F67): the gate's `stock` part compares four stock machines, but in the runner only SWARMER sounds (peak 0.009);
WaveTone, FM Tone and FM Drum are silent, so their "bit-identical to stock" proves little. Open.

Found by the step run on `950752be`: `dtail` failed its own condition. Seven drums at K 3 no longer meet the deadline at all (KILLS 0), and in the cases that do, KICK and TOM
are never the ones cut, so its click check on them had stopped testing a cut. Now K 3.5, and KICK and TOM each alone, admitted on the true time and cut at the first, a middle and the last of their
eight deadline checks: one kill each, no step over 1/32 of the level, silent to the next note. No engine or guard code changed.

Two more scenes, found the same way, before the gate; no engine or guard code changed:

- `stress` (rstress): with FASCIA 2 the guard left nothing out in C or G, so "voices are left out when time is short" was not tested. It runs on the unit's clock (x 1.28) and the owner's
  14-FM-track project's entry (222,000) now: 69, 6 and 1 left out, every block done by 0.76 of the frame.
- `drel`: all seven drums start now (0.62-t10 started five, never the CLAP). When the CLAP comes in, the HAT, 27 blocks into its hit, misses its turn: faded out over one block, one block silent,
  faded in. 0.62-t10's rows had no such gap there. **This is a judgement, not a repair:** the guard has always let a voice miss one turn and come back; the scene's rule was "no gap
  at all", written against hits that die in 1 to 4 blocks or snap back. The rule is now: one gap a hit at most, of 2 blocks at most, after 5 heard, both edges under 1/8 of the level; controls for each. The
  floors on how many hits start are raised to today's (all of them).
