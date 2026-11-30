"""QA v0.35 KEEP: the rescue's tolerance (live.RESCUE_TOL, 2^-12 as shipped) made smaller, the model only:
(a) of the voices v0.30's model leaves silent at the defaults (RESCUE off: the last 1,600 of 9,600 samples under
0.001), how many are still rescued; (b) of keep_contour_false_rescue2.py's RATIO 0 cases, how many moving voices are
still rescued. Run from the root of rc/v0.35 (c012075): python3 docs/qa/v0.35/keep_contour_tol.py EXPONENT   (12 is the shipped 2^-12)"""
import sys, numpy as np
from dnfw.contour import live as L
e = int(sys.argv[1]); L.RESCUE_TOL = L.F(2.0 ** -e)
def run(on, patch, fd, note, bl=300):
    L.RESCUE = on
    k = dict(L.DEFAULTS); k.update(patch, FDBK=fd); v = L.Voice()
    y = np.concatenate([v.block(k, float(note), trig=(b == 0)) for b in range(bl)])
    return float(np.sqrt((y[-1600:] ** 2).mean())), v.rs
stalled = saved = n = 0
for s in range(8):
    for note in (24, 36, 48, 59):
        for fd in (2, 6, 20, 80):
            r_off, _ = run(False, dict(SURF=s * 16), fd, note); n += 1
            if r_off < 1e-3:
                stalled += 1
                saved += run(True, dict(SURF=s * 16), fd, note)[1]
print(f"TOL 2^-{e}: defaults, {n} cases: {stalled} silent with RESCUE off, {saved} of them rescued", flush=True)
false = m = 0
for s in range(8):
    for note in (0, 12, 24):
        for fd in (6, 40):
            p = dict(RATIO=0, SURF=s * 16); r_off, _ = run(False, p, fd, note); m += 1
            if r_off > 1e-3 and run(True, p, fd, note)[1]:
                false += 1
print(f"TOL 2^-{e}: RATIO 0, {m} cases: moving voices rescued {false}", flush=True)
