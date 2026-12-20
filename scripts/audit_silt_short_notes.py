"""Audit (report 44): SILT's model, live.LONG_TAIL on: the shortest note (blocks from its start to its note-off) that
is not rested at once, per material and gesture; and what the longest note that IS rested at once gave before
(LONG_TAIL off: its peak). A fresh voice clears its lines for 24 blocks first, so the note starts at block 24.
Model only: python3 -I silt_short2.py   (from the worktree's root)"""
import sys; sys.path.insert(0, "src")
import numpy as np
from dnfw.silt import live as LV, bench as SB
START = 24
def run(long_tail, length, nb, **kw):
    LV.LONG_TAIL = long_tail
    v = LV.SlotVoice(1); kn = SB.panel_knobs(**kw); peak = 0.0
    for b in range(nb):
        out = v.dsp_block(kn, b == 0, 60.0, 100, b == START + length)
        peak = max(peak, float(np.max(np.abs(out))))
        if b > START + length and v.rest:
            return peak, b
    return peak, None
for mat in LV.MATS:
    for gest in LV.GESTS:
        cut = 0
        for L in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96):
            pk, r = run(True, L, START + L + 6, MAT=mat, GEST=gest)
            if r is None:
                break
            cut = L
        if cut:
            pk0, r0 = run(False, cut, START + cut + 760, MAT=mat, GEST=gest)
            print(f"{mat:5s} {gest:6s}: a note up to {cut} blocks ({cut * 32 / 48:.1f} ms) is rested at once (silent); before: peak {pk0:.5f}, "
                  f"rested at block {r0}", flush=True)
        else:
            print(f"{mat:5s} {gest:6s}: no note length cut", flush=True)
