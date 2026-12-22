"""FASCIA 2 as the DSP will run it (fascia2.live, float32; wip/f2): how loud can a panel get, and is every sample finite?
The same corner as audit_f2_levels.py (report 58's F113): every EXCT x BODY at FDBK 127, DEC 127, DAMP 127, CHAR 0,
LEV 100, three notes, three sets of extras; or N random panels (seeded). A note of SECS held GATE.
Reports the output's peak (1.0 = full scale), the last half second's peak, the first non-finite block, whether the
voice ended (done), and how long live's "quiet" test took to end it after the note-off. Host only.
  PYTHONPATH=<a wip/f2 tree>/src python3 scripts/audit_f2_live_levels.py corner|default|random|random0 N OUT.json [SECS GATE]"""
import sys, json, math, random
import numpy as np
from multiprocessing import Pool
from dnfw.fascia2 import live as L, model as M
SECS = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
GATE = float(sys.argv[5]) if len(sys.argv) > 5 else 1.5
def one(job):
    tag, p, note, vel, light = job
    np.seterr(all="ignore")
    v = L.Voice(p, note, vel, light=light, seed=7)
    n = int(SECS * L.RATE) // L.BLOCK; g = int(GATE * L.RATE)
    pk = pk_end = 0.0; bad = None; done_at = None; e = 0.0
    for b in range(n):
        if v.t >= g and not v.released: v.note_off()
        if v.done:
            done_at = b; break
        o = v.block()
        if not np.all(np.isfinite(o)):
            bad = b; break
        a = float(np.max(np.abs(o))); pk = max(pk, a)
        if b >= n - 750: pk_end = max(pk_end, a)
        if b * L.BLOCK < g: e += float(np.sum(o.astype(np.float64) ** 2))
    return dict(tag=tag, p=p, note=note, vel=vel, light=light, f0=round(float(v.f0), 2), peak=pk, peak_end=pk_end, bad=bad,
                done_at=done_at, rms_held=(e / max(g, 1)) ** 0.5, by_block=bool(v.by_block))
def jobs(mode, N):
    out = []
    if mode in ("corner", "default"):
        for e in range(len(M.EXCITERS)):
            for b in range(len(M.BODIES)):
                for note in (36, 60, 84):
                    if mode == "default":
                        out.append((f"default {M.EXCITERS[e]}/{M.BODIES[b]}", {"EXCT": e, "BODY": b, "CHAR": 0}, note, 0.8, False)); continue
                    for extra in ({}, {"COUP": 127, "BUZZ": 127}, {"PRES": 127, "SPED": 127, "AIR": 127, "DUST": 127}):
                        p = {"EXCT": e, "BODY": b, "FDBK": 127, "DEC": 127, "DAMP": 127, "CHAR": 0, "LEV": 100, **extra}
                        out.append((f"corner {M.EXCITERS[e]}/{M.BODIES[b]}", p, note, 1.0, False))
    else:
        r = random.Random(20261221)
        for i in range(N):
            p = {c: r.randrange(128) for c in M.CONTROLS if c not in M.CHOICES}
            p["EXCT"], p["BODY"], p["MATL"] = r.randrange(len(M.EXCITERS)), r.randrange(len(M.BODIES)), r.randrange(len(M.MATERIALS))
            p["LEV"] = 100
            if mode == "random0": p["CHAR"] = 0; p["FOLD"] = 0
            u = r.random()
            p["TUNE_W"] = 0x400 if u < 0.1 else 0x7C00 if u < 0.2 else 0x4000 if u < 0.5 else r.randrange(0x400, 0x7C01)
            out.append((f"random {i}", p, r.choice((24, 36, 48, 60, 72, 84, 96)), r.choice((0.3, 0.8, 1.0)), r.random() < 0.25))
    return out
if __name__ == "__main__":
    mode, N, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    js = jobs(mode, N)
    with Pool(2) as pool:
        res = pool.map(one, js, chunksize=1)
    json.dump(res, open(outp, "w"))
    c = lambda f: sum(1 for x in res if f(x))
    print(mode, len(res), "non-finite", c(lambda x: x["bad"] is not None), "peak>1:", c(lambda x: x["peak"] > 1),
          "peak>4:", c(lambda x: x["peak"] > 4), "peak>64:", c(lambda x: x["peak"] > 64), "largest", max(x["peak"] for x in res))
    for x in sorted(res, key=lambda x: -x["peak"])[:14]:
        print(f"  {x['tag']:26s} note {x['note']} f0 {x['f0']} peak {x['peak']:.4g} end {x['peak_end']:.3g} rms {x['rms_held']:.3g} bad {x['bad']} done {x['done_at']} {x['p']}")
