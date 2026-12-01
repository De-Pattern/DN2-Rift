"""REVIEW-v0.41 Q-B1: SPALL's init patch, one held note, 4 s, slots 0..3 (each slot's own generator seed): the
blocks whose peak is over 2^-16 before and after the block the quiet rest would end the voice (the first run
of 64 blocks under 2^-16; under 2^-24 too, a 48 dB margin for whatever gain the track's chain adds). The
model's output; the chain after it (filter, AMP) is not modelled here. Run: PYTHONPATH=src python3 this."""
import numpy as np
from dnfw.spall import live as S
for slot in range(4):
    v = S.Voice(slot); k = dict(S.DEFAULTS)
    y = np.concatenate([v.block(k, 60.0, trig=(b == 0)) for b in range(6000)])
    pk = np.max(np.abs(y.reshape(-1, 32)), axis=1)
    for q in (2.0 ** -16, 2.0 ** -24):
        run = 0; first = None
        for i, x in enumerate(pk):
            run = run + 1 if x < q else 0
            if run == 64:
                first = i; break
        if first is None:
            print(f"slot {slot} threshold {q:.1e}: never 64 silent blocks in 4 s", flush=True); continue
        after = int(np.sum(pk[first:] >= 2.0 ** -16))
        print(f"slot {slot} threshold {q:.1e}: rests at block {first} ({first * 32 / 48000:.2f} s); sounding blocks "
              f"before {int(np.sum(pk[:first] >= 2.0 ** -16))}, lost after {after} of {len(pk) - first} "
              f"(peak lost {float(np.max(pk[first:])):.3f})", flush=True)
