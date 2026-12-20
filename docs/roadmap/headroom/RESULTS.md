# HEADROOM: measured results (Tier 1 runs; negative results kept)

Each entry: date, commit, tool, what was measured, which ceiling (DSP time, code space, fast memory, sample RAM,
ColdFire), and continue / revise / stop. Predictions, emulator figures and hardware readings in separate columns.

## 2026-12-20 · 1-A the correctness check, self-test and first fixture (commits 1e464b1c and after, wip/f3)

- Tool: `scripts/musical_check.py` (host). Per intended note: its presence in the render once every other intended
  sound is taken away (the model's solo render, a projection), window by window; attack present and on time, gaps and
  cuts, bursts, non-finite, marked silences and steals.
- **Self-test PASS**: a deleted quiet note (alone, and under a loud neighbour in the mix), a 6 ms late attack and a
  burst are caught; the original passes; a marked steal that fades passes and one that stops dead fails. (A first
  version on absolute thresholds failed its own self-test: an earlier note's tail raised the local floor and the
  quiet note's check failed the original; replaced by the projection.)
- **Fixture F98** (`scripts/musical_fixtures.py`, models): t4's SILT (no seed) "attack missing", t5's passes.
- Ceiling: none measured (a check, not a saving). Next: a runner step that judges DSP renders under load against the
  model in a free frame (fsingle, fretrig, fkeep, fcut, the stolen-voice retrigger, F99's held note), timed for the gate.
- Recommendation: **continue**.

## 2026-12-20 · 1-C rprof's CONTOUR4 TypeError fixed (7ef858c9)
- `rprof` "CONTOUR4 FDBK up mid-note": idle 3,200, strike 21,573, worst 22,299 cycles (runner, K 1.0). The report and
  its diff against the last approved revision: next.
