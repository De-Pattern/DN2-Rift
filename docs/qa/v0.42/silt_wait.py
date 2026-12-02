"""the review of v0.42, Part 2: how late a SILT note starts on a slot that has just become SILT (the walk's type change:
live.Voice.become), against the same note on a slot already SILT (the control); and a note of another MAT while one sounds,
against the same note with the MAT unchanged (the control). PYTHONPATH=src python3 docs/qa/v0.42/silt_wait.py"""
import numpy as np
from dnfw.silt import live as L
SUB = L.SUB
i = {n: k for k, n in enumerate(L.CONTROLS)}
def first_sound(become, mat2=None, gest=2, blocks=120):
    """a note on block 0 of a voice; BECOME: the slot has just become SILT (the walk's type change)"""
    P = L.panel(GEST=gest)
    v = L.Voice()
    if become:
        v.become()
    v.note(P, 60, 0.8)
    out = np.zeros(blocks * SUB, np.float32)
    for b in range(blocks):
        v.block(P, out[b * SUB:(b + 1) * SUB])
    nz = np.nonzero(np.abs(out) > 0)[0]
    return (int(nz[0]) // SUB if len(nz) else None), float(np.abs(out).max())
for g in (0, 2, 5):
    a = first_sound(False, gest=g); b = first_sound(True, gest=g)
    print(f"GEST {L.CHOICES['GEST'][g]}: first sounding block, slot already SILT {a[0]}, slot just become SILT {b[0]} "
          f"(+{(b[0]-a[0])} blocks = {(b[0]-a[0])*SUB/48:.1f} ms); peaks {a[1]:.3f} {b[1]:.3f}")
# a note of another material while one sounds
P0 = L.panel(GEST=2); P1 = L.panel(GEST=2, MAT=2)
for P2, name in ((P0, "same MAT (control)"), (P1, "MAT FIBER -> SKIN")):
    v = L.Voice(); v.note(P0, 60, 0.8)
    out = np.zeros(400 * SUB, np.float32)
    for b in range(400):
        if b == 200:
            v.note(P2, 67, 0.8)
        v.block(P2 if b >= 200 else P0, out[b * SUB:(b + 1) * SUB])
    blk = np.abs(out).reshape(400, SUB).max(axis=1)
    silent = [b for b in range(200, 260) if blk[b] == 0]
    print(f"{name}: silent blocks after the second note (block 200): {len(silent)} ({silent[:1]}..{silent[-1:]}), "
          f"peak blocks 195..199 {blk[195:200].max():.3f}, block 200 {blk[200]:.3f}, block 201 {blk[201]:.3f}")
