"""Audit (report 53, 2026-12-21): JUNCTION's "--" marks (junction.machines.INERT / INERT_ALL, `009f09ce`, in 0.62-t6)
against JUNCTION's live model. No model test holds them (SILT's has test_silt_inert). For each TYPE and marked control:
N seeded random panels (each other knob 0, 127 or random), a random note and velocity, hits at block 0 and a second
hit while the first rings; "the same" = every render bit-identical across the control's values. Model only.

    PYTHONPATH=src python3 -I scripts/audit_junction_inert.py [--panels 30] [--blocks 160] [--unmarked]
    --unmarked: also list the controls that changed nothing on every panel and are not marked
"""
import sys, random
sys.path.insert(0, "src")
from multiprocessing import Pool
import numpy as np
from dnfw.junction import live as LV, machines as M
a = sys.argv[1:]
def opt(n, d):
    return a[a.index(n) + 1] if n in a else d
NP, NB, UNM = int(opt("--panels", 30)), int(opt("--blocks", 160)), "--unmarked" in a
C = M.CONTROLS
def render(kn, note, vel, re):
    v = LV.Voice()
    return np.concatenate([np.asarray(v.block(list(kn), trig=(b == 0 or b == re), note=note, vel=vel)).ravel() for b in range(NB)])
def one(job):
    ti, j = job
    t = M.TYPES[ti]; rnd = random.Random(f"53 {t} {C[j]}")
    vals = (0, 1, 31, 64, 97, 126, 127)
    bad = []; pk = 0.0
    for k in range(NP):
        kn = [rnd.choice((0, 127, rnd.randrange(128))) for _ in C] if k else list(LV.knobs(t))
        kn[0] = LV.knobs(t)[0]
        note = float(rnd.choice((36, 48, 60, 72, 84, rnd.randrange(24, 97)))); vel = rnd.choice((0.01, 0.5, 0.79, 1.0))
        re = rnd.choice((-1, 3, 20, 60))
        rs = []
        for x in vals:
            kn[j] = x; rs.append(render(kn, note, vel, re))
        d = max(float(np.max(np.abs(r - rs[0]))) for r in rs); pk = max(pk, float(np.max(np.abs(rs[0]))))
        if d:
            bad.append((k, d, note, vel, re, list(kn)))
    return t, C[j], bad, pk
if __name__ == "__main__":
    masks = M.inert_masks()
    jobs = [(ti, j) for ti in range(len(M.TYPES)) for j in range(1, len(C)) if UNM or masks[ti] >> j & 1]
    wrong = 0
    with Pool(2) as p:
        for (ti, j), (t, c, bad, pk) in zip(jobs, p.imap(one, jobs)):
            marked = masks[ti] >> j & 1
            if marked:
                wrong += bool(bad)
                print(f"TYPE {t:6s} {c:5s} marked: " + ("the same on every panel" if not bad else f"CHANGES on {len(bad)} of {NP} panels (largest {max(b[1] for b in bad):.6f})") + f" (largest peak {pk:.3f})", flush=True)
                for b in bad[:1]:
                    print(f"      panel {b[0]}: note {b[2]}, vel {b[3]}, second hit at {b[4]}: {dict(zip(C, b[5]))}", flush=True)
            elif not bad:
                print(f"TYPE {t:6s} {c:5s} NOT marked and the same on every panel (largest peak {pk:.3f})", flush=True)
    print(f"wrong marks: {wrong}")
