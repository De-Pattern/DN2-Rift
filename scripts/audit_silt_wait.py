"""attack on SILT's clearing while a note waits (report 83: 94693113, one step on the note's own block, two after; report 84: 6add5cdf, 768 words a block; BLOCKS now moves a block, see audit_bench_blocks.py): program vs live.SlotVoice bit for bit
with notes, offs and material changes inside the wait; the first sounding block; instructions a block (report 83).

    cd TREE; PYTHONPATH=src python3 scripts/audit_silt_wait.py       # about 2 min
"""
import random, sys
import numpy as np
from dnfw.silt import bench as B, live as L, program as P
from dnfw.fascia import bench as FB
from dnfw.perc import guard as GD
def run(name, kn_of, events, blocks, offs=(), vels=None):
    dsp = B.Dsp(); v = L.SlotVoice(0); first=None; steps=[]; snd=[]
    for k in range(blocks):
        words = B.knobs_words(kn_of(k)); trig = k in events; note = events.get(k, 60.0); vel=(vels or {}).get(k,127); off = k in offs
        dsp.crowded(False); v.light=False
        f = B.Frame(); f.silt(0, words, note, trig, vel, off); f.w[GD.BLOCKS] = k + 1      # (the bench leaves BLOCKS still: LIGHT_ADD adds up and the 14th note is LIGHT)
        got = dsp.block(f,[0])[0]; want = v.dsp_block(B.knobs_seen(words), trig, FB.note_seen(note), vel, off)
        steps.append(dsp.steps); snd.append(bool(np.any(got)))
        if first is None and not np.array_equal(got.view(np.uint32), want.view(np.uint32)): first=k
    on=[k for k,s in enumerate(snd) if s]
    runs=[k for k in on if k-1 not in on]
    ev=sorted(events)
    print(f"{name:34s} mismatch {first}; trigs {ev} offs {list(offs)}; sound starts at {runs[:6]}; steps: at trigs {[steps[k] for k in ev]}, max while silent {max([s for s,o in zip(steps,snd) if not o] or [0])}, max {max(steps)} at {steps.index(max(steps))}")
    return first
A = B.panel_knobs(MAT="FIBER"); S = B.panel_knobs(MAT="SKIN"); Fl = B.panel_knobs(MAT="FLUID"); Si=B.panel_knobs(MAT="SILT")
bad=[]
bad.append(run("fresh, one note", lambda k:A, {5:48.0}, 40))
bad.append(run("fresh, notes on 5 and 8", lambda k:A, {5:48.0, 8:55.0}, 40))
bad.append(run("fresh, notes on 5,6,7,8,9,10", lambda k:A, {k:48.0+k for k in range(5,11)}, 40))
bad.append(run("fresh, a note every block 5..30", lambda k:A, {k:48.0+(k%12) for k in range(5,31)}, 60))
bad.append(run("fresh, note 5, off 7", lambda k:A, {5:48.0}, 40, offs=(7,)))
bad.append(run("fresh, note 5, off 5", lambda k:A, {5:48.0}, 40, offs=(5,)))
bad.append(run("fresh, note 5 off 7 note 9", lambda k:A, {5:48.0, 9:50.0}, 40, offs=(7,)))
bad.append(run("material change on 40", lambda k:A if k<40 else S, {2:48.0, 40:55.0}, 80))
bad.append(run("change on 40, note again 44", lambda k:A if k<40 else S, {2:48.0, 40:55.0, 44:57.0}, 80))
bad.append(run("change on 40, a third mat on 44", lambda k:A if k<40 else S if k<44 else Fl, {2:48.0, 40:55.0, 44:57.0}, 90))
bad.append(run("change on 40 and back on 41", lambda k:A if k<40 else S if k<41 else A, {2:48.0, 40:55.0, 41:57.0}, 90))
bad.append(run("change at clear's last block", lambda k:A if k<40 else S if k<53 else Si, {2:48.0, 40:55.0, 53:57.0}, 100))
rnd=random.Random(3)
for i in range(6):
    mats=[A,S,Fl,Si]; seq=[rnd.choice(mats) for _ in range(8)]
    ev={k:float(rnd.choice([36,48,60,72])) for k in sorted(rnd.sample(range(2,110),14))}
    offs=tuple(sorted(rnd.sample(range(2,110),8)))
    bad.append(run(f"random {i}", lambda k:seq[k//15], ev, 120, offs=offs))
print("ALL BIT FOR BIT" if not any(b is not None for b in bad) else f"MISMATCH {bad}")
