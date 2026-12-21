"""Audit (report 53, 2026-12-21): JUNCTION's marked controls on the DSP program itself (junction.bench.compare: the
generated program run beside live.Voice, as test_junction_program does). For each TYPE and marked control on the default
panel: a hit at block 1 and a second at block 20 (36 blocks, velocity 100); the control at 0, 64, 127. Printed: whether
the DSP equals the model bit for bit at each value, and the largest difference of the DSP's own output from its output
at 0, up to the second hit and after it.

    PYTHONPATH=src python3 -I scripts/audit_junction_inert_dsp.py   (from a worktree's root)
"""
import sys
sys.path.insert(0, "src")
import numpy as np
from dnfw.junction import bench as B, live as L, machines as M
masks = M.inert_masks()
dsp = None
for ti, t in enumerate(M.TYPES):
    for j, c in enumerate(M.CONTROLS):
        if not masks[ti] >> j & 1:
            continue
        outs, eq = [], []
        for v in (0, 64, 127):
            kn = [int(x) for x in L.knobs(t)]; kn[j] = v
            a, b, first = B.compare(lambda k, kn=kn: kn, {1: 60.0, 20: 67.0}, 36, vel=100, stop_at_first=False)
            outs.append(a); eq.append(first is None)
        n = len(outs[0]) * 20 // 36
        d1 = max(float(np.max(np.abs(o[:n] - outs[0][:n]))) for o in outs)
        d2 = max(float(np.max(np.abs(o[n:] - outs[0][n:]))) for o in outs)
        print(f"TYPE {t:6s} {c:5s} (marked \"--\"): DSP = model at 0, 64, 127: {all(eq)}; the DSP's output against its own at 0: first hit {d1:.6f}, second hit {d2:.6f} (peak {float(np.max(np.abs(outs[0]))):.3f})"
              + ("" if d1 or d2 else "  the same"), flush=True)
