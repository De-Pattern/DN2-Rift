"""report 84, direction 2 (a word forced, then watched): SILT's `wait` and `clear_at` while a note waits (6add5cdf: 768 words a block).
The program alone (the model has no such state to force): does the clear end, does the note strike, how many instructions.

    cd TREE; PYTHONPATH=src python3 scripts/audit_silt_poke.py       # about 1 min
"""
import numpy as np
from dnfw.silt import bench as B, live as LV, program as P
from dnfw.perc import guard as GD

A = B.panel_knobs(MAT="FIBER")
V = P.VOICE


def addr(dsp, name):
    return dsp.L.state + 4 * V[name] if not hasattr(dsp.L, "voice") else dsp.L.voice(0) + 4 * V[name]


def run(what, at, pokes, blocks=40):
    dsp = B.Dsp(); snd = []; steps = []; ca = []
    for k in range(blocks):
        words = B.knobs_words(A); trig = k == 5
        dsp.crowded(False)
        f = B.Frame(); f.silt(0, words, 48.0, trig, 127, False); f.w[GD.BLOCKS] = k + 1
        if k == at:
            for name, val in pokes.items():
                dsp.mem.put(addr(dsp, name), val & 0xFFFFFFFF)
        got = dsp.block(f, [0])[0]
        snd.append(bool(np.any(got))); steps.append(dsp.steps); ca.append(dsp.mem.get(addr(dsp, "clear_at")))
        assert np.isfinite(got).all()
    first = snd.index(True) if True in snd else None
    print(f"{what:58s} first sound on {first}; clear_at after blocks {at - 1}..{at + 2}: {ca[at - 1:at + 3]}; wait at the end {dsp.mem.get(addr(dsp, 'wait'))}; "
          f"most instructions before the sound {max(steps[:first] if first else steps)}", flush=True)


print("LINE_WORDS", LV.LINE_WORDS, "CLEAR_WORDS", LV.CLEAR_WORDS, "CLEAR_WAIT", LV.CLEAR_WAIT)
run("control: a note on 5, nothing forced", 8, {})
for w in (2, 7, -1, 0x7FFFFFFF, 0x3F800000):
    run(f"wait forced to {w:#x} on block 8", 8, {"wait": w})
run("wait forced to 0 on block 8 (the note forgotten)", 8, {"wait": 0})
for c in (LV.LINE_WORDS - 1, LV.LINE_WORDS - 2, LV.LINE_WORDS - 255, 5000, 5001, LV.LINE_WORDS, LV.LINE_WORDS + 1, 0):
    run(f"clear_at forced to {c} on block 8", 8, {"clear_at": c})
