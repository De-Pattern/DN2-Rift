# v0.55: what was taken from QA

Input from the release review and QA's replies, each judged in this tree. Taken, deferred or declined, with why.

## REVIEW-v0.55 (on rc/v0.55 at 4c64bd47)

| item | verdict | why |
|---|---|---|
| K-B1: a voice back from its rest is kept for 64 blocks with no test; a voice with no deadline of its own (STRATA, ORGAN, LIGATURE, CONTOUR, SPALL) can then run the frame past HARD into the stock's tail | **taken, the least change** | Confirmed by reading: `kept` set the expectation to -(1 << 28) for every stamp, and only FASCIA, SILT and JUNCTION carry a deadline. Now only `KEEP_BLIND` (stamp 1, FASCIA) is kept blind; its own deadline cuts it at HARD, so the frame is never late. The others are tested after a rest as before v0.55: no worse than v0.54, never past LIMIT. FASCIA's kills at K 2.25 and above (QA's arithmetic) are a sound issue, not a timing one, and stay for v0.56. |
| K-B1, "tested": a kept voice expected at its last whole (un-eased) cost against HARD | deferred to v0.56 | It needs the un-eased cost (16 words more, or no easing on a rest's blocks) and v0.55's DSP image has 89 bytes to spare. v0.56 has about 390 bytes more. |
| K-B1, the gate's missing cases: `grest` at K 2.5, and STRATA as the rested voice | deferred to v0.56, with "tested" | Each needs its own runner scene of about 20 minutes; they test the full rule, which comes with it. |
| R-C1: within STRIKE_QUIET of any strike a rest under way was cut too | **taken** | `TRIGPREV` now stops only a rest that would start (one left-out block); a rest under way (two or more) goes on to its end through a strike. |
| G-C1: a track that never sounds passes `grest` | **taken** | At K 2, t1..t3 must sound on every block from the hit's quiet on. |
| G-C1: its docstring's "near block 350" | **taken** | Removed. |
| G-C1: a control run with `REST_HOLD = 0`; 600 blocks | deferred to v0.56 | A control build of its own (its objects regenerated); with the K-B1 work. |
| T-C1: TRIGNOW written and never read | **taken** | The store is gone (one instruction); the word stays free. |
| `_around_shared`'s docstring (I4); `assert CLICKLESS or not REST_HOLD` | **taken** | Both in `guard.py` (the assert costs nothing in the image). |
| The release post: Q-R-15's line; the rest is a change under load only, not Q-R-13's fix | **taken** | Q-R-15's line was in the draft; the post now says the rest does not answer Q-R-13's cut on a light load. |
| The DSP image's bytes to spare | answered | v0.55: 1,048,486 of 1,048,575 unpacked (89 to spare). |
| Q-R-13 (a cut at low load) and JUNCTION's glitches | open | No cause on the DSP side, as QA reads it too. The ColdFire side of a selection is the next place to look. |

## The release's own changes, step-checked

- The guard's rest (REST_HOLD 32, REST_KEEP 64, REST_ARM 8; STRIKE_QUIET 8): `grest`, `qwrap`, `qr12`, `guardmark`,
  `fdead`, `koff`, `dkept`, `dstrike`, `dtail`.
- LIGATURE's dispatch as one chain (`DISPATCH_ONE`): `ligature`, bit-exact.
- STRATA at DETH 127 from MACHINE SEL: `strata`.
- The runner's stack fix (every block on the first block's stack top).
