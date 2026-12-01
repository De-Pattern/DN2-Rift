# TAKEN: v0.40

The release review of `rc/v0.40` (`ff2fb2d`, `docs/qa/REVIEW-v0.40.md` on `qa/v0.40`, `1a9911e`). Every item is judged here by the build session (CLAUDE.md, docs/QA.md).

## Found by the build session before the review report (decode + map)
- **selmap and I4.** selache's `selmap` reads a transfer through I4 beside a compute as a 32-bit transfer alone. Stock's own instructions read that way too (`F8 = F1 * F5, R5 = DM(I4, M6)` → `r5=dm (i4,m6)`); I1 and I2 read right.
  - v0.40 writes none of these:
    - the L1 copies write through I1;
    - ORGAN's loop swaps its I1 and I4;
    - FASCIA's input is read by plain loads (16 instructions a pair with input, not 14).
  - `dsl.par` asserts the rule.
- **selmap's multifunction spelling.** selmap writes a float multifunction's multiply as `fm=mrf+fx*fy`, as on stock's identical encodings. The decode step's `norm` accepts exactly that spelling, before an ALU op's comma, and nothing else. A lone `mrf+` still fails.

## The review's items
| Item | Taken? | Why |
|---|---|---|
| V-B1 | Deferred to v0.41 | The guard's trigger-block floors, measured clean. An underestimated floor can overrun the frame (v0.18's silence was this kind of thing), so it gets its own measured change: `RPROF_NOHOOK` on every machine's heaviest strike, a margin, and a voices-left-out case before and after. Leaving the floors as they are is the conservative side. |
| V-C1 | Taken | LIGATURE's words are kept first and decoded from the kept copy. One read, so no torn window. A case covers it. |
| V-C2 | Recorded | The wired strike and edit blocks are +1.5 %. V-C1's mend takes back the second read. |
| V-C3 | Recorded | FASCIA's L1 span is full to the word. The asserts guard it. |
| V-C4 | Taken | LG is copied only with a lag generator. |
| V-C5 | Recorded | v0.40 is the speed pass (the owner's plan). Each deferred item and where it goes now: N-B3 and S-B3 with O-B3 (one end rule) → v0.41, the owner's word on the time. T-B2, T-B3, T-C3, M-B2, Y-C2 → v0.41. D-C4 (the walk's cost in `live.py`, a NaN case in a sounding voice) → v0.41. |
| V-C6 | Recorded | `test_fascia_live`'s two LFO sweeps (BEND on bow, FORM on bell) stay xfail. They are click checks of the design and need the owner's ear (v0.41). The DSP/model and model/live checks don't depend on them. |
| Dead code (6.3) | Taken | `organ._i0_voice`, `body(False)`'s old loop, and run_body's `variant` branches for og ≠ 2. No DSP code changes (`fascia.asm` the same). |
| O-B1 | For the owner | ORGAN past full scale with BRTH and MIXT at 127, and no bound. The renders and a stock-chain case come in v0.41. |
| O-B2 | For the owner's ear | BRTH above about 96 gates the tone a block at a time. A ramp and a floor would change the sound. |
| O-B3 | v0.41 | ORGAN never ends a voice. One end rule for ORGAN, CONTOUR and SPALL, the owner's word on the time. |
| 6.5 | v0.41 | The runner case for O-B1. |
| 6.6 | v0.41 | The manual: which ORGAN knob wakes which. |
| 6.7 | For the owner | The review task cannot reach the bench (Discord reports). It needs remaking in a chat with both repositories. |
