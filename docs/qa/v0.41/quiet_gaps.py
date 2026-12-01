"""REVIEW-v0.41 Q-B1: the quiet rest ends a voice after 64 blocks (43 ms) under 2^-16 since its note. Does
SPALL's own output hold silences that long while its note is held? The model's output (before the track's
filter and AMP, which can only lower it), 6 s, one note: the longest run of blocks whose peak is under 2^-16,
and when the first run of 64 ends (the block the DSP voice would rest). Run: PYTHONPATH=src python3 this."""
import numpy as np
from dnfw.spall import live as S
Q = 2.0 ** -16
def row(name, **kn):
    y = S.render(6.0, **kn)
    b = np.max(np.abs(y.reshape(-1, 32)), axis=1) < Q
    run = best = 0; first = None
    for i, v in enumerate(b):
        run = run + 1 if v else 0
        best = max(best, run)
        if run == 64 and first is None:
            first = i
    later = bool(first is not None and np.any(~b[first:]))
    print(f"{name:28s} longest silence {best:5d} blocks ({best * 32 / 48:7.1f} ms)  "
          + (f"RESTS at {first * 32 / 48000:.2f} s; the model sounds again after: {later}" if first is not None else "never 64"), flush=True)
row("init")
for t in range(0, 128, 16):
    for d in (0, 8, 16, 32):
        for g in (0, 64, 127):
            row(f"TYPE={t} DENS={d} GAP={g}", TYPE=t, DENS=d, GAP=g)
