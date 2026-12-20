"""Audit (report 45): SILT's model, how long a released voice keeps running (and so costs the frame its ringing
block) with live.LONG_TAIL on and off, per material and gesture: a note of --len blocks at note 60, velocity 100,
default knobs, released; the block it rests, and the block its output last passed -60 dBFS and -80 dBFS (a block's
peak). Model only (no DSP, no GUARD setting): python3 -I scripts/audit_silt_tail_len.py [--len 150] [--max 15000]
[--mats FIBER,SILT] [--gests ...]   (from the worktree's root). A fresh voice clears its lines for 24 blocks first."""
import sys, time; sys.path.insert(0, "src")
import numpy as np
from dnfw.silt import live as LV, bench as SB
a = sys.argv[1:]
def opt(n, d):
    return a[a.index(n) + 1] if n in a else d
LEN, MAX = int(opt("--len", "150")), int(opt("--max", "15000"))
mats = opt("--mats", ",".join(LV.MATS)).split(","); gests = opt("--gests", ",".join(LV.GESTS)).split(",")
START = 24
def run(long_tail, **kw):
    LV.LONG_TAIL = long_tail
    v = LV.SlotVoice(1); kn = SB.panel_knobs(**kw); last60 = last80 = None; peak = 0.0
    for b in range(MAX):
        out = v.dsp_block(kn, b == 0, 60.0, 100, b == START + LEN)
        pk = float(np.max(np.abs(out))); peak = max(peak, pk)
        if pk >= 1e-3: last60 = b
        if pk >= 1e-4: last80 = b
        if b > START + LEN and v.rest:
            return peak, b, last60, last80
    return peak, None, last60, last80
ms = lambda b: "-" if b is None else f"{(b - START - LEN) * 32 / 48:.0f}"
print(f"note {LEN} blocks ({LEN * 32 / 48:.0f} ms); times in ms after the note-off; '-' not within {MAX * 32 / 48000:.1f} s")
print("| MAT | GEST | peak | before: rests | before: last over -60 dBFS | now: rests | now: last over -60 dBFS | now: last over -80 dBFS | now: running under -60 dBFS (ms) |")
print("|---|---|---|---|---|---|---|---|---|")
for mat in mats:
    for g in gests:
        t0 = time.time()
        p0, r0, a0, _ = run(False, MAT=mat, GEST=g)
        p1, r1, a1, c1 = run(True, MAT=mat, GEST=g)
        under = "-" if (r1 is None or a1 is None) else f"{(r1 - a1) * 32 / 48:.0f}"
        print(f"| {mat} | {g} | {p1:.3f} | {ms(r0)} | {ms(a0)} | {ms(r1)} | {ms(a1)} | {ms(c1)} | {under} |  <!-- {time.time() - t0:.0f} s -->", flush=True)
