"""report 84, F153 (test gap): silt.bench never moves BLOCKS (block_count.asm's count), so guard.if_crowded's LIGHT_ADD, which is
cleared on a frame's first note by BLOCKS != LIGHT_AT, adds up over every note of a run: the 14th full note on a slot is struck LIGHT
by the program and full by the model. The firmware is not at fault: with BLOCKS moving a block, no mismatch.

    cd TREE; PYTHONPATH=src python3 scripts/audit_bench_blocks.py       # about 3 min
"""
import numpy as np
from dnfw.silt import bench as B, live as LV
from dnfw.fascia import bench as FB
from dnfw.perc import guard as GD

for mat in ("FIBER", "SKIN", "FLUID", "SILT"):
    A = B.panel_knobs(MAT=mat)
    for step in (8, 64):
        for move in (False, True):
            dsp = B.Dsp(); v = LV.SlotVoice(0); first = None
            n = 20
            ev = {30 + step * i: 48.0 + (i % 12) for i in range(n)}
            for k in range(30 + step * n):
                words = B.knobs_words(A); trig = k in ev
                dsp.crowded(False); v.light = False
                f = B.Frame(); f.silt(0, words, ev.get(k, 60.0), trig, 127, False)
                if move:
                    f.w[GD.BLOCKS] = k + 1
                got = dsp.block(f, [0])[0]
                want = v.dsp_block(B.knobs_seen(words), trig, FB.note_seen(ev.get(k, 60.0)), 127, False)
                if first is None and not np.array_equal(got.view(np.uint32), want.view(np.uint32)):
                    first = k
                    break
            print(f"{mat:6s} a note every {step:2d} blocks, 20 notes; BLOCKS {'moving' if move else 'still (the bench as it is)'}: first mismatch "
                  f"{first}{'' if first is None else f' (note {(first - 30) // step + 1})'}; LIGHT_ADD {dsp.mem.get(GD.LIGHT_ADD)}", flush=True)
