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
    LV.LATE_N = tubes
    p = dict(LV.DEFAULTS)
    p.update(BODY=LV.BODIES.index(b), FDBK=f, DEC=50)
    return LV.Voice(p, n, 1.0, seed=1).render(3.6, gate=2.4)


KEYS = (33, 40, 45, 52, 57, 64, 69)
SETS = {"1 MODAL, FDBK 14, 50, 110 (the approved phrase)": [("MODAL", 45, f, 5) for f in (14, 50, 110)],
        "2 the same with 3 tube tones": [("MODAL", 45, f, 3) for f in (14, 50, 110)],
        "3 MODAL up the keyboard, FDBK 110": [("MODAL", n, 110, 5) for n in KEYS],
        "4 the same with 3 tube tones": [("MODAL", n, 110, 3) for n in KEYS],
        "5 BAR, TINE, COUPLED, STRING, TUBE, FDBK 110": [(b, 45, 110, 5) for b in ("BAR", "TINE", "COUPLED", "STRING", "TUBE")]}
if __name__ == "__main__":
    d = pathlib.Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True)
    with Pool(2) as P:
        for nm, js in SETS.items():
            ys = [np.concatenate([y * (.5 / max(.05, float(np.abs(y).max()))), np.zeros(R // 4)]) for y in P.map(g, js)]
            with wave.open(str(d / f"{nm}.wav"), "wb") as w:
                w.setparams((1, 2, R, 0, "NONE", ""))
                w.writeframes((np.clip(np.concatenate(ys), -1, 1) * 32767).astype("<i2").tobytes())
            print(nm, flush=True)
