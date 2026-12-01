"""REVIEW-v0.41, Part 2 (SILT, in its model): every control at 0 and 127 from the init patch, one note held 1.5 s,
2 s (a choice: its first and last option): peak, finite, the longest run of blocks under 2^-16. Run: PYTHONPATH=src python3 this."""
import numpy as np
from dnfw.silt import live as S
Q = 2.0 ** -16
def row(name, **kn):
    try:
        d = dict(S.DEFAULTS); d.update(kn)
        y = np.asarray(S.render([d[c] for c in S.CONTROLS], [(0.0, 60, 0.9, 1.5)], 2.0), np.float32)
    except Exception as e:
        print(f"{name:14s} RAISED {type(e).__name__}: {e}", flush=True); return
    y = y[:len(y) // 32 * 32]
    b = np.max(np.abs(y.reshape(-1, 32)), axis=1) < Q
    run = best = 0
    for v in b:
        run = run + 1 if v else 0
        best = max(best, run)
    print(f"{name:14s} peak {float(np.max(np.abs(y))):8.5f}  finite {bool(np.all(np.isfinite(y)))}  longest silence {best} blocks", flush=True)
row("init")
for c in S.CONTROLS:
    for v in ((0, len(S.CHOICES[c]) - 1) if c in S.CHOICES else (0, 127)):
        if S.DEFAULTS.get(c) != v:
            row(f"{c}={v}", **{c: v})
