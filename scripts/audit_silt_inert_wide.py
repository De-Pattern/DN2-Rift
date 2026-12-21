"""Audit (report 53, 2026-12-21): the narrowed "--" on SILT (silt.machines.INERT, `70150431`, the auditor's F106)
attacked wider than test_silt_inert: for every marked cell, N seeded random panels (every other control random), and on
each a random note, velocity, hold length and a second trig while the first still sounds. "the same" = every render
bit-identical across the marked control's values. Model only (SILT's live model, the one the DSP equals).

    PYTHONPATH=src python3 -I scripts/audit_silt_inert_wide.py [--panels 30] [--seed 53] [--jobs 4]   (from a worktree's root)
"""
import sys, random, hashlib
sys.path.insert(0, "src")
from multiprocessing import Pool
import numpy as np
from dnfw.silt import live as LV, bench as SB, machines as S
a = sys.argv[1:]
def opt(n, d):
    return a[a.index(n) + 1] if n in a else d
NP, SEED, JOBS = int(opt("--panels", 30)), int(opt("--seed", 53)), int(opt("--jobs", 4))
KEYS = ("MODE", "MAT", "GEST")
def cells():
    nm, ng = len(S.CHOICES["MAT"]), len(S.CHOICES["GEST"])
    for i, m_ in enumerate(S.inert_masks()):
        md, rest = divmod(i, nm * ng); ma, ge = divmod(rest, ng)
        for j, c in enumerate(S.CONTROLS):
            if m_ >> j & 1:
                yield S.CHOICES["MODE"][md], S.CHOICES["MAT"][ma], S.CHOICES["GEST"][ge], c
def render(panel, note, vel, hold, re):
    v = LV.SlotVoice(1); kn = SB.panel_knobs(**panel); outs = []
    for b in range(hold + 50):
        outs.append(np.array(v.dsp_block(kn, b == 0 or b == re, note, vel, b == hold), copy=True).ravel())
    return np.concatenate(outs)
def one(cell):
    mode, mat, gest, ctl = cell
    rnd = random.Random(f"{SEED} {cell}")
    vals = range(len(S.CHOICES[ctl])) if ctl in S.CHOICES else (0, 1, 31, 64, 97, 126, 127)
    bad = []; worst = 0.0; peak = 0.0
    for k in range(NP):
        base = {c: (rnd.randrange(len(S.CHOICES[c])) if c in S.CHOICES else rnd.choice((0, 127, rnd.randrange(128))))
                for c in S.CONTROLS if c not in KEYS}
        note = float(rnd.choice((24, 36, 48, 60, 72, 84, 96, rnd.randrange(12, 109))))
        vel = rnd.choice((1, 64, 100, 127)); hold = rnd.choice((1, 3, 20, 70)); re = rnd.choice((-1, 2, hold // 2 + 1, hold + 5))
        rs = [render({**base, "MODE": mode, "MAT": mat, "GEST": gest, ctl: v}, note, vel, hold, re) for v in vals]
        d = max(float(np.max(np.abs(r - rs[0]))) for r in rs); peak = max(peak, float(np.max(np.abs(rs[0]))))
        if d or not all(np.isfinite(r).all() for r in rs):
            bad.append((k, d, note, vel, hold, re, base)); worst = max(worst, d)
    return cell, bad, worst, peak
if __name__ == "__main__":
    cs = sorted(set(cells()))
    print(f"{len(cs)} marked cells, {NP} random panels each (seed {SEED})", flush=True)
    tot = 0
    with Pool(JOBS) as p:
        for cell, bad, worst, peak in p.imap(one, cs):
            tot += len(bad)
            print(f"MODE {cell[0]:6s} MAT {cell[1]:5s} GEST {cell[2]:6s} {cell[3]:4s}: {'the same on every panel' if not bad else f'CHANGES on {len(bad)} of {NP} panels (largest {worst:.6f})'} (largest peak {peak:.3f})", flush=True)
            for b in bad[:2]:
                print(f"      panel {b[0]}: difference {b[1]:.6f}, note {b[2]}, vel {b[3]}, hold {b[4]}, second trig at {b[5]}: {b[6]}", flush=True)
    print(f"wrong marks: {tot}")
