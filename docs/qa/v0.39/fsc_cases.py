"""REVIEW-v0.39: FASCIA's voice in live.py (the model the DSP is held to), one tree at a time.
usage: PYTHONPATH=<tree>/src python fsc_cases.py <tree> <out.json> [blocks] [off_block] [shard] [shards]
Each case: the output's sha256, its peak, the largest body state seen, the first block past 1e3 (SAT), faults, end."""
import sys, json, hashlib, random
import numpy as np
tree, out = sys.argv[1], sys.argv[2]
BLOCKS = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
OFF = int(sys.argv[4]) if len(sys.argv) > 4 else 750
sys.path.insert(0, tree + "/scripts")
from dnfw.fascia import live as LV, bench as B, machines as FM

def cases():
    D = dict(FM.DEFAULTS)
    yield "init", D, 60, 1.0
    for n in (24, 36, 48, 72, 84, 96):
        yield f"init n{n}", D, n, 1.0
    for c in FM.DEFAULTS:
        if FM.is_choice(c):
            for k in range(len(FM.CHOICES[c])):
                yield f"{c}={k}", {**D, c: k}, 60, 1.0
        else:
            for v in (0, 127):
                yield f"{c}={v}", {**D, c: v}, 60, 1.0
    # the manual's three: BEND up, DAMP down, FDBK and COUP high
    for xm in range(len(FM.CHOICES["XMOD"])):
        for fd in (0, 8, 32, 64, 127):
            for cp in (70, 127):
                yield f"XMOD={xm} FDBK={fd} COUP={cp}", {**D, "XMOD": xm, "FDBK": fd, "COUP": cp}, 60, 1.0
                yield f"XMOD={xm} FDBK={fd} COUP={cp} DAMP=0", {**D, "XMOD": xm, "FDBK": fd, "COUP": cp, "DAMP": 0}, 60, 1.0
                yield f"XMOD={xm} FDBK={fd} COUP={cp} BEND=127", {**D, "XMOD": xm, "FDBK": fd, "COUP": cp, "BEND": 127}, 60, 1.0
    yield "the gate's runaway", {**D, "BEND": 127, "COUP": 127, "POS": 64, "FDBK": 32}, 60, 1.0
    try:
        import fascia_audition as FA
        pats = getattr(FA, "PATCHES", None)
        if pats:
            for it in pats:
                nm, pn = it, pats[it][0]
                if isinstance(pn, dict):
                    yield f"audition {nm}", {**D, **{k: v for k, v in pn.items() if k in D}}, 60, 1.0
    except Exception as e:                       # noqa: BLE001
        print("no audition patches:", e, file=sys.stderr)
    r = random.Random(39)
    for i in range(80):
        p = {}
        for c in FM.DEFAULTS:
            p[c] = r.randrange(len(FM.CHOICES[c])) if FM.is_choice(c) else r.randrange(128)
        yield f"random {i}", p, r.choice((36, 48, 60, 72, 84)), r.choice((0.5, 1.0))

def state(v):
    m = 0.0
    for bd in (v.a, getattr(v, "b", None)):
        if bd is not None:
            m = max(m, float(np.max(np.abs(bd.y))), float(np.max(np.abs(bd.d))))
    return m

res = {}
SH = int(sys.argv[5]) if len(sys.argv) > 5 else 0
NS = int(sys.argv[6]) if len(sys.argv) > 6 else 1
for _i, (name, p, note, vel) in enumerate(cases()):
    if _i % NS != SH:
        continue
    v = LV.Voice(seed=1)
    v.note_on(B.note_seen(note), B.vel_seen(vel))
    seen = B.panel_seen(p)
    h = hashlib.sha256(); pk = 0.0; smax = 0.0; first = None; tail = 0.0; pk_blocks = []
    for k in range(BLOCKS):
        if k == OFF and hasattr(v, "note_off"):
            v.note_off()
        z = v.block(seen)
        h.update(np.asarray(z, np.float32).tobytes())
        a = float(np.max(np.abs(z))); pk = max(pk, a)
        if v.on and getattr(v, "a", None) is not None:
            s = state(v); smax = max(smax, s)
            if first is None and s >= 999.0:
                first = k
        if k >= BLOCKS - 50:
            tail = max(tail, a)
    res[name] = {"sha": h.hexdigest()[:16], "peak": pk, "state_max": smax, "first_1e3": first,
                 "faults": v.faults, "end": v.end, "on": bool(v.on), "sat": bool(getattr(v, "sat", False)),
                 "tail_peak": tail, "panel": p, "note": note, "vel": vel}
json.dump(res, open(out, "w"), indent=0)
print(len(res), "cases")
