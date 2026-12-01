"""REVIEW-v0.40, Part 2: ORGAN's BRTH (the breath's flutter is a gain computed once a block, floored at 0):
how far it moves block to block and how often the whole block is silent. live.py, C3 unless named.
usage: PYTHONPATH=<tree>/src python organ_brth.py out.json"""
import sys, json
import numpy as np
from dnfw.organ import live as LV, machines as OM
TAB = LV.tables()
D = dict(OM.DEFAULTS)
def knobs(**kw):
    d = dict(D); d.update(kw); return [int(d[c]) for c in OM.CONTROLS]
def play(kn, events, blocks, slot=0):
    v = LV.Voice(TAB, slot); out = []
    for b in range(blocks):
        out.append(v.block(kn, True, events[b][0], events[b][1]) if b in events else v.block(kn, False, 60.0))
    return np.concatenate(out).astype(np.float64), v
db = lambda x: round(float(20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-30)), 1)
pk = lambda x: round(float(np.max(np.abs(x))), 4)
R = {}
for brth in (16, 32, 64, 96, 127):
    for turb in (0, 70, 127):
        x, v = play(knobs(BRTH=brth, TURB=turb), {0: (48, 127)}, 4 * 1500)
        y = x[48000:]
        blk = np.sqrt(np.mean(y.reshape(-1, 32) ** 2, axis=1))
        ref = np.sqrt(np.mean(y ** 2))
        d = np.abs(np.diff(x))[48000:]
        edge = d.reshape(-1, 32)[:, 31] if len(d) % 32 == 0 else d[: len(d) // 32 * 32].reshape(-1, 32)[:, 31]
        inner = np.delete(d[: len(d) // 32 * 32].reshape(-1, 32), 31, axis=1)
        R[f"BRTH {brth} TURB {turb}"] = {"rms_dB": db(y), "peak": pk(x), "silent blocks of 4500": int((blk < 1e-9).sum()),
            "blocks 20 dB under the mean": int((blk < 0.1 * ref).sum()),
            "sample step at the block edge: median, 99th, max": [round(float(np.median(edge)), 5), round(float(np.percentile(edge, 99)), 5), round(float(edge.max()), 5)],
            "inside a block: median, 99th, max": [round(float(np.median(inner)), 5), round(float(np.percentile(inner, 99)), 5), round(float(inner.max()), 5)]}
# the loudest panel found: every rank, the extras, BRTH
for nm, kw in (("GAMBA all + extras + BRTH 127", dict(STOP=90, R16=127, R8=127, R4=127, R223=127, R2=127, R135=127, R1=127, CELESTE=127, MIXT=127, PERC=127, KCLK=127, EDGE=127, BRTH=127)),
               ("init + BRTH 127 + MIXT 127", dict(BRTH=127, MIXT=127)),
               ("init + MIXT 127", dict(MIXT=127))):
    for n in (36, 60, 84):
        x, v = play(knobs(**kw), {0: (n, 127)}, 3000)
        R[f"{nm} n{n}"] = {"rms_dB": db(x[12000:]), "peak": pk(x), "samples past 1.0": int((np.abs(x) > 1.0).sum())}
json.dump(R, open(sys.argv[1], "w"), indent=1)
for a, b in R.items(): print(a, b)
