"""The v0.35 review: what CHORUS's once_a_block does when the GUARD leaves the voice out for one block
(the walk does not call it: perc.guard.around), and what the line's clear costs in the DSL's steps.
Run: python3 docs/qa/v0.35/chorus_gap.py   (needs the Machinedrum and Monomachine images, as the unit tests)
The DSP's program in the DSL's run mode (chorus.bench.Dsp); a block the voice is left out is a block its slot
is not walked. Not the SHARC, not the unit: steps are the DSL's, not cycles."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
import numpy as np
from dnfw.chorus import bench as B, live as LV, program as P
from dnfw.mfx2 import chorus as CH


def src(seed, amp=0.5):
    r = np.random.default_rng(seed)
    n = np.arange(32)
    s = (amp * np.sin(2 * np.pi * 220 * (seed * 32 + n) / 48000)).astype(np.float32)
    return {"in": [s, s]}


def run(gap_at=(), blocks=40, **kn):
    knobs = B.panel_knobs(SRC=B.src_knob(1), **kn)
    d = B.Dsp()
    outs, steps = [], []
    for b in range(blocks):
        s = src(b)
        if b in gap_at:
            d.block(B.Frame(), [], s)                 # left out: the slot is not walked, the counter moves on
            outs.append(np.zeros(32, np.float32)); steps.append(0)
            continue
        f = B.Frame()
        f.ch(2, B.knobs_words(knobs), b == 0, track=5)
        outs.append(d.block(f, [2], s)[2]); steps.append(d.steps)
    return outs, steps


def rms(x):
    return float(np.sqrt(np.mean(np.square(np.concatenate(x).astype(np.float64)))))


print("the line: N + 4 =", CH.N + 4, "words of DDR; a block is 32 samples")
KN = dict(DEL=64, DEP=64, MIX=127, FB=100)           # all wet, feedback up: the line is the sound
whole, st0 = run(blocks=400, **KN)
gap, st1 = run(gap_at=(300,), blocks=400, **KN)
print("steps: first block (track_init + the clear)", st0[0], "| a block", st0[200], "| the block after one left out", st1[301])
print("the clear alone:", st1[301] - st0[301], "steps on the block the voice comes back")
for a, b_ in ((301, 310), (310, 330), (330, 360), (360, 400)):
    w, g = rms(whole[a:b_]), rms(gap[a:b_])
    print(f"blocks {a}..{b_ - 1}: never left out rms {w:.4f} | left out on block 300 rms {g:.4f} | {20 * np.log10(max(g, 1e-9) / max(w, 1e-9)):+.1f} dB")
# the control: with the line kept over the one block (the clear skipped), what one block left out costs
keep = P.HG.line_clear
P.HG.line_clear = lambda self: None
ctl, _ = run(gap_at=(300,), blocks=400, **KN)
P.HG.line_clear = keep
for a, b_ in ((301, 310), (310, 330)):
    w, g = rms(whole[a:b_]), rms(ctl[a:b_])
    print(f"control (no clear) blocks {a}..{b_ - 1}: {20 * np.log10(max(g, 1e-9) / max(w, 1e-9)):+.1f} dB")
