"""HEADROOM 1-F (the Stability Auditor's report 54): a pattern-density scene for lsoak's LSOAK_REPLAY.

lsoak's seeded session strikes about 790 times a second, some twelve times a busy pattern, so its steal rate is no
forecast of what a player hears. This writes a pattern instead: TRACKS RIFT tracks on a step grid (16ths at BPM),
each step's trigs on the same block (the step: the worst case for admission, every strike at once), each note let go
GATE of a step later. A track's trig on a step is drawn once per pattern (DENSITY), then the pattern loops, as a
sequencer's does. Knobs None: each machine's defaults (lsoak's resolve; STRATA at DETH 127).

    python3 scripts/headroom_pattern.py --out out/pat_busy.json --blocks 3000 --density 1.0
    LSOAK_REPLAY=out/pat_busy.json LSOAK_UNIT=1 LSOAK_TRACE=out/tr_pat_busy.json ... --steps lsoak
    python3 scripts/headroom_admit_sim.py out/tr_pat_busy.json
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random

DEFAULT_KINDS = "fascia,fascia,junction,junction,silt,spall,strata,contour"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--blocks", type=int, default=3000, help="32-sample blocks (3,000: one bar of 16ths at 120 BPM)")
    ap.add_argument("--bpm", type=float, default=120.0)
    ap.add_argument("--kinds", default=DEFAULT_KINDS, help="one RIFT machine a track, from track 1")
    ap.add_argument("--density", type=float, default=1.0, help="a track's chance of a trig on a step (1.0: every 16th)")
    ap.add_argument("--gate", type=float, default=0.5, help="note length in steps")
    ap.add_argument("--steps", type=int, default=16, help="the pattern's length in steps (it loops)")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    kinds = a.kinds.split(",")
    step_blocks = 48000 * 60 / a.bpm / 4 / 32                      # 187.5 at 120 BPM
    grid = [[rnd.random() < a.density for _ in kinds] for _ in range(a.steps)]
    notes = [[float(rnd.choice((36, 43, 48, 55, 60, 67, 72))) for _ in kinds] for _ in range(a.steps)]
    tracks = {str(t): [k, None, 60.0] for t, k in enumerate(kinds)}
    trig_at, off_at = {}, {}
    s = 0
    while True:
        b = int(round(s * step_blocks))
        if b >= a.blocks:
            break
        row = s % a.steps
        for t in range(len(kinds)):
            if grid[row][t]:
                trig_at.setdefault(b, []).append((t, notes[row][t]))
                off_at.setdefault(int(round((s + a.gate) * step_blocks)), []).append(t)
        s += 1
    events, strikes = [], 0
    for b in range(a.blocks):
        trig = [t for t, _ in trig_at.get(b, [])]
        for t, n in trig_at.get(b, []):
            tracks[str(t)] = [tracks[str(t)][0], None, n]
        strikes += len(trig)
        events.append([trig, sorted(set(off_at.get(b, [])) - set(trig)),
                       {k: list(v) for k, v in tracks.items()}])
    pathlib.Path(a.out).write_text(json.dumps({"seed": a.seed, "pattern": vars(a), "events": events}))
    secs = a.blocks * 32 / 48000
    print(f"{a.out}: {a.blocks} blocks ({secs:.2f} s), {len(kinds)} tracks, {strikes} strikes "
          f"({strikes / secs:.0f} a second)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
