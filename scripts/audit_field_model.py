"""The auditor's: STRATA FIELD's model (strata/field.py through live.Voice) beside plain STRATA on the same panels.
  levels  N SEED  : N random panels (each knob 0, 127 or random), held note, 1.5 s: peak, rms, finite; FIELD and plain
  turn    N SEED  : the choice changes under a sounding note at block 150 (on) and 300 (off): the largest sample step
                    in the change's block and the next, against the largest in the 40 blocks before it
  jump    N SEED  : the same changes on panels without BED, RING, BLUR and DRV: the largest change of one partial's level over a block
                    (absolute; as a share of the block's largest level; which partial), at the two changes and in ordinary play.
                    Run it with PYTHONPATH at a tree with docs/audit/data/r94_trial_CA.diff applied for the trial's rows
No guard, no DSP: the model only (the DSP is held to it by strata_field_check.py)."""
import json, random, sys
import numpy as np
from dnfw.strata import live as L
from dnfw.strata.field import Field

C = L.CONTROLS


def panel(r, held=True):
    k = {c: r.choice([0, 127, r.randrange(128)]) for c in C}
    k["LEV"] = 100
    k["TUNE"] = 64
    if held:
        k["DETH"] = 127
    return k


def play(k, note, blocks, field_at=lambda b: False, vel=127):
    v, f = L.Voice(), Field()
    out = []
    for b in range(blocks):
        v.field = f if field_at(b) else None
        out.append(v.block(k, note, trig=(b == 0), vel=vel))
    return np.concatenate(out), f


def levels(n, seed):
    r = random.Random(seed)
    rows = []
    for i in range(n):
        k = panel(r)
        if k["EROD"] == 0:
            k["EROD"] = r.randrange(40, 128)
        note = r.choice([36.0, 48.0, 60.0, 72.0])
        a, f = play(k, note, 2250, lambda b: True)
        p, _ = play(k, note, 2250)
        row = dict(i=i, note=note, k=k, fin=bool(np.isfinite(a).all()), fpeak=float(abs(a).max()), ppeak=float(abs(p).max()),
                   frms=float(np.sqrt(np.mean(a[9600:].astype(np.float64) ** 2))), prms=float(np.sqrt(np.mean(p[9600:].astype(np.float64) ** 2))),
                   hits=f.hits, fdc=float(a[9600:].mean()))
        rows.append(row)
        print(json.dumps(row), flush=True)


def step(x, b0, b1):
    d = np.abs(np.diff(x[b0 * 32 - 1:b1 * 32]))
    return float(d.max()) if len(d) else 0.0


def turn(n, seed):
    r = random.Random(seed)
    for i in range(n):
        k = panel(r)
        if i % 3 == 0:
            k.update(BED=0, RING=0, BLUR=0, DRV=0)
        if k["EROD"] == 0:
            k["EROD"] = r.randrange(40, 128)
        note = r.choice([48.0, 60.0])
        x, _ = play(k, note, 460, lambda b: 150 <= b < 300)
        base_on, base_off = step(x, 110, 150), step(x, 260, 300)
        row = dict(i=i, note=note, k=k, peak=float(abs(x).max()), on=step(x, 150, 152), on_before=base_on, off=step(x, 300, 302), off_before=base_off,
                   after_off=step(x, 302, 342))
        print(json.dumps(row), flush=True)


def jump(n, seed):
    """the largest change of one partial's level over a block (as a share of the block's largest level), at the choice's two changes and in ordinary play"""
    r = random.Random(seed)
    for i in range(n):
        k = panel(r)
        k.update(BED=0, RING=0, BLUR=0, DRV=0, BRTH=r.choice([0, 8, 30]), SPRD=r.choice([0, 10]))
        if k["EROD"] == 0:
            k["EROD"] = r.randrange(40, 128)
        v, f, js = L.Voice(), Field(), []
        for b in range(460):
            v.field = f if 150 <= b < 300 else None
            before = list(v.amp)
            v.block(k, 48.0, trig=(b == 0), vel=127)
            top = max(max(map(abs, v.amp)), max(map(abs, before)), 1e-9)
            d = [abs(float(x) - float(y)) for x, y in zip(v.amp, before)]
            js.append((float(max(d)), float(max(d) / top), d.index(max(d)), float(top)))
        row = dict(i=i, k={c: k[c] for c in ("EROD", "COHE", "MASS", "DENS", "FLOW", "TURB", "BRTH", "SPRD", "SETL")},
                   plain=max(js[60:150]), on=js[150], field=max(js[152:300]), off=js[300], plain_after=max(js[302:460]))
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    {"levels": levels, "turn": turn, "jump": jump}[sys.argv[1]](int(sys.argv[2]), int(sys.argv[3]))
