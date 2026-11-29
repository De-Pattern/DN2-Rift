"""The review of rc/v0.33 as re-cut (a1befe8): what v0.36's KEPT does to a sounding CHORUS track.
A CHORUS track plays; a new note lands on a block the GUARD leaves its voice out of. Before v0.36 that note was
lost and the voice came back the next block with no note (its line whole: v0.35's B1). With KEPT the note is
struck again on the next block: a note's block after a one-block gap, which is exactly when once_a_block
clears the line (chorus/program.py: `p.ifz(1, "NE", lambda: p.if_(11, "NE", 8, self.line_clear ...`).
Run: python3 docs/qa/v0.33/recut_kept_chorus.py   (needs the Machinedrum and Monomachine images, as the unit tests)
The DSP's program in the DSL's run mode (chorus.bench.Dsp); a block the voice is left out is a block its slot is
not walked; the kept note is the trigger bit on the next block (what guard.keep_triggers ORs into the frame's
word). Not the SHARC, not the unit: steps are the DSL's, not cycles."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "src"))
import numpy as np
from dnfw.chorus import bench as B


def src(seed, amp=0.5):
    n = np.arange(32)
    s = (amp * np.sin(2 * np.pi * 220 * (seed * 32 + n) / 48000)).astype(np.float32)
    return {"in": [s, s]}


def run(trigs, gap_at=(), blocks=400, **kn):
    knobs = B.panel_knobs(SRC=B.src_knob(1), **kn)
    d = B.Dsp()
    outs, steps = [], []
    for b in range(blocks):
        s = src(b)
        if b in gap_at:
            d.block(B.Frame(), [], s)
            outs.append(np.zeros(32, np.float32)); steps.append(0)
            continue
        f = B.Frame()
        f.ch(2, B.knobs_words(knobs), b in trigs, track=5)
        outs.append(d.block(f, [2], s)[2]); steps.append(d.steps)
    return outs, steps


def rms(x):
    return float(np.sqrt(np.mean(np.square(np.concatenate(x).astype(np.float64)))))


def db(a, b):
    return 20 * np.log10(max(a, 1e-9) / max(b, 1e-9))


for trig in (0, 127):
    KN = dict(DEL=64, DEP=64, MIX=127, FB=100, TRIG=trig)     # all wet, feedback up: the line is the sound
    on_time, s0 = run({0, 300}, **KN)                          # the second note with time for it: no gap, no clear
    lost, s1 = run({0}, gap_at=(300,), **KN)                   # v0.35: left out on the note's block, the note lost
    kept, s2 = run({0, 301}, gap_at=(300,), **KN)              # v0.36: left out on the note's block, struck again on 301
    print(f"TRIG {'ON' if trig else 'OFF'}: steps on block 301: on time {s0[301]} | note lost (v0.35) {s1[301]} | kept (v0.36) {s2[301]}")
    for a, b_ in ((301, 310), (310, 330), (330, 360)):
        print(f"  blocks {a}..{b_ - 1}: kept against on time {db(rms(kept[a:b_]), rms(on_time[a:b_])):+.1f} dB"
              f" | lost against on time {db(rms(lost[a:b_]), rms(on_time[a:b_])):+.1f} dB")
