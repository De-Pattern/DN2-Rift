"""The review of v0.33: CHORUS cases the gate has no step for. Run from the tree's root:
    python3 docs/qa/v0.33/chorus_cases.py
The DSL's run mode (dnfw.chorus.bench.Dsp: the DSP program's exact model) and live.Voice. No emulator."""
import math
import sys

import numpy as np

from dnfw.chorus import bench as B, live as LV

F = np.float32
rng = np.random.default_rng(33)


def src_of(x):
    """the input's block X (L = R), every track silent"""
    out = {"in": np.stack([x, x]).astype(F)}
    for t in range(16):
        out[t] = np.zeros((2, 32), F)
    return out


def tone(b, amp=0.5):
    n = np.arange(32) + 32 * b
    return (amp * np.sin(2 * np.pi * 220.0 * n / 48000.0)).astype(F)


def k_of(**kw):
    return B.live_knobs(B.knobs_seen(B.knobs_words(B.panel_knobs(SRC=B.src_knob(0), **kw))))


# ---- 1. a second note on another slot of the same track -------------------------------------------------
def two_slots(old, new, warm=70, after=6, **kw):
    knobs = B.panel_knobs(SRC=B.src_knob(0), **kw)
    d, ref = B.Dsp(), LV.Voice()
    k = B.live_knobs(B.knobs_seen(B.knobs_words(knobs)))
    rows = []
    for b in range(warm + after):
        x = tone(b)
        f = B.Frame()
        slots = [old] if b < warm else sorted((old, new))
        f.ch(old, B.knobs_words(knobs), b == 0, track=5)
        if b >= warm:
            f.ch(new, B.knobs_words(knobs), b == warm, track=5)
        got = d.block(f, slots, src_of(x))
        track = sum(got.values())                       # what the track hears: its slots' blocks summed
        want = ref.block(k, x, x, 5, b == 0 or b == warm)
        if b >= warm - 1:
            rows.append((b - warm, float(np.max(np.abs(track))), float(np.max(np.abs(want))),
                         float(np.max(np.abs(track - want)))))
    return rows


print("1. a note on another slot of the same track (TRIG OFF, MIX 64, DEL 6; block 0 is the new note)")
for old, new, name in ((2, 4, "the old slot walked first (old 2, new 4)"), (4, 2, "the new slot walked first (old 4, new 2)")):
    print("  ", name)
    for b, pk, wpk, dif in two_slots(old, new, MIX=64, DEL=6, TRIG=0):
        print(f"      block {b:+d}: the track's peak {pk:.4f}, one chorus's {wpk:.4f}, max |difference| {dif:.4f}")

# ---- 2. one NaN in the source ---------------------------------------------------------------------------
print("2. one NaN sample in the source, then a clean source (live.Voice; FB 0, the default knobs)")
for name, bad in (("the control: no NaN", None), ("one NaN sample at block 70", float("nan")),
                  ("one +inf sample at block 70", float("inf"))):
    v = LV.Voice()
    k = k_of()
    dead = 0
    last = None
    for b in range(70 + 600):
        x = tone(b)
        if b == 70 and bad is not None:
            x = x.copy()
            x[5] = bad
        y = v.block(k, x, x, 5, b == 0)
        if b > 70 and not np.all(np.isfinite(y)):
            dead += 1
            last = b - 70
    print(f"   {name}: {dead} of the 599 later blocks hold a non-finite sample (the last at block +{last})")

# ---- 3. the line as the last note left it ---------------------------------------------------------------
print("3. the voice stops rendering (its note over, or the machine changed and back), then runs again on a"
      " silent source")
for kw in ({}, {"FB": 100}, {"DEL": 127, "DEP": 127}):
    v = LV.Voice()
    k = k_of(**kw)
    for b in range(100):
        v.block(k, tone(b), tone(b), 5, b == 0)
    z = np.zeros(32, F)
    pk, n_on = 0.0, 0
    for b in range(400):
        y = v.block(k, z, z, 5, b == 0)
        m = float(np.max(np.abs(y)))
        pk = max(pk, m)
        if m > 1e-4:
            n_on = b + 1
    print(f"   {kw or 'defaults (MIX 127, FB 0, DEL 64, DEP 64)'}: silence in, peak out {pk:.4f} "
          f"(the source was 0.5), above 1e-4 until block {n_on} ({n_on * 32 / 48:.0f} ms)")

# ---- 4. the first block's work --------------------------------------------------------------------------
print("4. the DSL's steps a block (not the unit's cycles): the track's first block against a later one")
d = B.Dsp()
knobs = B.panel_knobs(SRC=B.src_knob(0))
steps = []
for b in range(4):
    f = B.Frame()
    f.ch(2, B.knobs_words(knobs), b == 0, track=5)
    d.block(f, [2], src_of(tone(b)))
    steps.append(d.steps)
f = B.Frame()
f.ch(2, B.knobs_words(knobs), False, track=5)
d2 = B.Dsp()
d2.block(f, [2], src_of(tone(0)))
print(f"   first block {steps[0]}, later blocks {steps[1:]}, a slot with no note {d2.steps}")
