"""The auditor's host check of JUNCTION CYMBAL 2 (names.CYMBAL_V1 off) beside the network, one slot.
  --turns N   N random sequences: every TYPE, random panels, notes, velocities and gaps (1 to 12 blocks);
              the DSP program (the DSL's interpreter, junction.bench.Dsp) against junction.live, bit for bit
  --steps     the reference alone: the step at the first sample of a hit's block (out[hit] - out[hit - 1]) beside
              the largest sample-to-sample step either note makes elsewhere, for each kind of note before a CYMBAL hit
Nothing here builds or changes firmware.  PYTHONPATH=src python3 scripts/audit_cym2_turns.py --turns 40 --json OUT
"""
import argparse, json, sys
import numpy as np
from dnfw.junction import bench as B, live as LV

F = np.float32
TY = list(LV.TYPES)


def rnd_panel(r, ty, plain):
    if plain:
        return B.panel_knobs(ty)
    kn = [int(x) for x in r.integers(0, 128, 32)]
    kn[0] = B.panel_knobs(ty)[0]
    return kn


def turns(n, blocks, seed0):
    rows, bad = [], 0
    for s in range(seed0, seed0 + n):
        r = np.random.default_rng(s)
        seq, b = {}, 1
        while b < blocks - 2:
            ty = TY[int(r.integers(0, 6))] if r.random() < 0.6 else "CYMBAL"
            seq[b] = (ty, rnd_panel(r, ty, r.random() < 0.3), float(r.integers(30, 96)))
            b += int(r.integers(1, 13))
        keys = sorted(seq)

        def at(k):
            return seq[max((j for j in keys if j <= max(k, keys[0])))][1]
        _a, bb, first = B.compare(at, {j: seq[j][2] for j in keys}, blocks, vel=int(r.integers(1, 128)), slot=int(r.integers(0, 16)))
        fin = bool(np.all(np.isfinite(bb)))
        rows.append(dict(seed=s, hits=[(j, seq[j][0]) for j in keys], first=first, finite=fin, peak=float(np.abs(bb).max())))
        bad += first is not None
        print(s, "first mismatch", first, "finite", fin, "peak %.3f" % rows[-1]["peak"], "hits", len(keys), flush=True)
    print("sequences", n, "with a mismatch", bad)
    return rows


def steps():
    rows = []
    befores = [(ty, {}) for ty in TY if ty != "CYMBAL"] + [("KICK", dict(DEC=127)), ("TOM", dict(DEC=127)),
              ("CYMBAL", dict(MORPH=0)), ("CYMBAL", dict(MORPH=64)), ("CYMBAL", dict(MORPH=127)),
              ("CYMBAL", dict(O4=127, MORPH=127)), ("CYMBAL", dict(O4=127, MORPH=64, DEC=100))]
    afters = [("CYMBAL", {}), ("KICK", {}), ("HAT", {})]
    for bty, bkw in befores:
        for aty, akw in afters:
            if aty == "CYMBAL":
                akw = {k: v for k, v in bkw.items() if bty == "CYMBAL"} or {}
            for gap in (2, 3, 5, 9, 17):
                for note in (48.0, 60.0):
                    v = LV.Voice(0)
                    kb, ka = B.panel_knobs(bty, **bkw), B.panel_knobs(aty, **akw)
                    out = []
                    for k in range(gap + 40):
                        out.append(v.block(ka if k >= gap else kb, k in (0, gap), note, F(1.0)).copy())
                    o = np.concatenate(out).astype(np.float64)
                    d = np.abs(np.diff(o))
                    at = gap * 32 - 1                      # d[at] = |o[hit] - o[hit - 1]|
                    reg = max(d[:at].max(), d[at + 1:].max())
                    # the largest regular step near the hit (the 64 samples each side), a fairer yardstick for a decayed note
                    near = max(d[max(at - 64, 0):at].max(), 1e-9)
                    rows.append(dict(before=bty, bkw=bkw, after=aty, gap=gap, note=note, step=float(d[at]), last=float(o[at]),
                                     reg=float(reg), near=float(near), ratio_near=float(d[at] / near)))
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--turns", type=int, default=0)
    ap.add_argument("--blocks", type=int, default=70)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--steps", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    res = {"CYMBAL_V1": LV.NM_.CYMBAL_V1}
    if a.turns:
        res["turns"] = turns(a.turns, a.blocks, a.seed)
    if a.steps:
        res["steps"] = steps()
        for x in res["steps"]:
            print("%-7s %-34s -> %-6s gap %2d note %2d  last %+.4f  step %.4f  near %.4f  x%.1f" % (
                x["before"], x["bkw"], x["after"], x["gap"], x["note"], x["last"], x["step"], x["near"], x["ratio_near"]))
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)
