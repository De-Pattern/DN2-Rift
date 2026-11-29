"""The review of v0.33, C5: what the mono chorus computes for WID and never reads. Run from the tree's root,
once on the tree as it is and once with wid_mono.patch applied; the two lines must agree in sha256:
    python3 docs/qa/v0.33/wid_mono.py
live.Voice (the DSP program's model), 200 blocks, the knobs moving. The steps are the DSL's, not the unit's."""
import hashlib

import numpy as np

from dnfw.chorus import bench as B, live as LV
from dnfw.perc.dsl import Prog

rng = np.random.default_rng(5)
steps = {"n": 0}
_e = Prog.e


def e(self, *a, **k):
    steps["n"] += 1
    return _e(self, *a, **k)


Prog.e = e
v = LV.Voice()
h = hashlib.sha256()
for b in range(200):
    kn = B.panel_knobs(SRC=B.src_knob(0), **{c: int(rng.integers(0, 128)) for c in ("DEL", "DEP", "SPD", "MIX", "FB", "LP")})
    k = B.live_knobs(B.knobs_seen(B.knobs_words(kn)))
    x = rng.uniform(-0.8, 0.8, 32).astype(np.float32)
    h.update(v.block(k, x, x, 5, b % 9 == 0).tobytes())
print(f"sha256 {h.hexdigest()}  instructions emitted in run mode: {steps['n'] / 200:.1f} a block")
