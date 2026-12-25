"""FASCIA 2's late feedback, for the owner's ears: python scripts/f2_late_wavs.py OUTDIR (numpy; live.py, no DSP)"""
import os, pathlib, sys, wave
sys.path[:0] = ["src", "scripts"]
import numpy as np
from multiprocessing import Pool
from dnfw.fascia2 import live as LV
R = 48000


def g(a):
    b, n, f, tubes = a
    np.seterr(all="ignore")
    LV.LATE_N, LV.LATE_AMP = tubes, LV.LATE_AMPS[tubes]
    p = dict(LV.DEFAULTS)
    p.update(BODY=LV.BODIES.index(b), FDBK=f, DEC=50)
    return LV.Voice(p, n, 1.0, seed=1).render(3.6, gate=2.4)


KEYS = (33, 40, 45, 52, 57, 64, 69)
OTHERS = ("BAR", "TINE", "COUPLED", "STRING", "TUBE")
SETS = {"6 file 4 retuned for the low A up the keyboard": [("MODAL", n, 110, 3) for n in KEYS],
        "7 file 4 retuned FDBK 14 50 110": [("MODAL", 45, f, 3) for f in (14, 50, 110)],
        **{f"{8 + i} {b}, three tones then five, notes 45 and 57, FDBK 110": [(b, n, 110, t) for t in (3, 5) for n in (45, 57)] for i, b in enumerate(OTHERS)}}
if __name__ == "__main__":
    d = pathlib.Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True)
    with Pool(2) as P:
        for nm, js in SETS.items():
            ys = [np.concatenate([y * (.5 / max(.05, float(np.abs(y).max()))), np.zeros(R // 4)]) for y in P.map(g, js)]
            with wave.open(str(d / f"{nm}.wav"), "wb") as w:
                w.setparams((1, 2, R, 0, "NONE", ""))
                w.writeframes((np.clip(np.concatenate(ys), -1, 1) * 32767).astype("<i2").tobytes())
            print(nm, flush=True)
