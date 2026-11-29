"""The v0.35 review: TRIG ON (a note restarts the sweep) when the new note's slot meets the old one on its
block: is the restart made on that block, a block late, or never? The DSP's program in the DSL's run mode
against live.Voice given the restart on block 100 (the note's), on block 101, or not at all.
Run: python3 docs/qa/v0.35/chorus_trig.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "src"))
import numpy as np
from dnfw.chorus import bench as B, live as LV


def src(seed):
    n = np.arange(32)
    s = (0.5 * np.sin(2 * np.pi * 220 * (seed * 32 + n) / 48000)).astype(np.float32)
    return {"in": [s, s]}


def trig_knob(on):
    ks = [k for k in range(128) if LV.option(k, 2) == on]
    return (ks[0] + ks[-1]) // 2


knobs = B.panel_knobs(SRC=B.src_knob(1), DEL=40, DEP=127, SPD=20, MIX=127, TRIG=trig_knob(1))
k = B.live_knobs(B.knobs_seen(B.knobs_words(knobs)))
for first in ("old", "new"):
    d = B.Dsp()
    got = []
    for b in range(160):
        f = B.Frame()
        f.ch(2, B.knobs_words(knobs), b == 0, track=5)
        f.ch(3, B.knobs_words(knobs), b == 100, track=5)
        o = d.block(f, [2, 3] if first == "old" else [3, 2], src(b))
        got.append(o[2] + o[3])
    for name, at in (("the restart on the note's block", 100), ("a block late", 101), ("never", None)):
        v = LV.Voice()
        same = all(np.array_equal(got[b].view(np.uint32), v.block(k, src(b)["in"][0], src(b)["in"][1], 5, b in (0, at)).view(np.uint32))
                   for b in range(160))
        print(f"{first} slot walked first: equals live with {name}: {same}")
