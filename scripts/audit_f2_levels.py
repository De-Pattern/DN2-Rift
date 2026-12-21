"""FASCIA 2's design model (a9ee1023, float64, host only): how loud can a panel get, and does anything run away?
corner: every EXCT x BODY at the highest-gain corner (FDBK 127, DEC 127, DAMP 127, CHAR 0), three notes.
random: N random panels (seeded), random note, TUNE word anywhere in stock's range.
Reports the output's peak (1.0 = the model's full scale; its defaults are levelled to about 0.5), the peak in the
last half second of a 3 s note held 2.5 s, non-finite samples, and the raw body sample's peak (voice.fb)."""
import sys, json, math, random, warnings
import numpy as np
from multiprocessing import Pool
from dnfw.fascia2 import model as M
SECS, GATE = 3.0, 2.5
def one(job):
    tag, p, note, vel, light = job
    np.seterr(all="ignore")
    v = M.Voice(p, note, vel, light=light, seed=7)
    v.gate = int(GATE * M.RATE)
    n = int(SECS * M.RATE); pk = 0.0; pk_end = 0.0; fbpk = 0.0; bad = None; e1 = e3 = 0.0
    for i in range(n):
        y = v.tick()
        if not math.isfinite(y) or not math.isfinite(v.fb):
            bad = i; break
        a = abs(y); pk = a if a > pk else pk
        f = abs(v.fb); fbpk = f if f > fbpk else fbpk
        if i < 48000: e1 += y * y
        if 96000 <= i < 120000: e3 += y * y
        if i >= n - 24000 and a > pk_end: pk_end = a
    return dict(tag=tag, p=p, note=note, vel=vel, light=light, f0=round(v.f0, 2), peak=pk, peak_end=pk_end, fb_peak=fbpk,
                bad=bad, rms_first_s=(e1 / 48000) ** 0.5, rms_2_to_2p5=(e3 / 24000) ** 0.5)
def jobs(mode, N):
    out = []
    if mode == "corner":
        for e in range(6):
            for b in range(6):
                for note in (36, 60, 84):
                    for extra in ({}, {"COUP": 127, "BUZZ": 127}, {"PRES": 127, "SPED": 127, "AIR": 127, "DUST": 127}):
                        p = {"EXCT": e, "BODY": b, "FDBK": 127, "DEC": 127, "DAMP": 127, "CHAR": 0, "LEV": 100, **extra}
                        out.append((f"corner {M.EXCITERS[e]}/{M.BODIES[b]}", p, note, 1.0, False))
    elif mode == "default":
        for e in range(6):
            for b in range(6):
                for note in (36, 60, 84):
                    out.append((f"default {M.EXCITERS[e]}/{M.BODIES[b]}", {"EXCT": e, "BODY": b, "CHAR": 0}, note, 0.8, False))
    else:
        r = random.Random(20261221)
        for i in range(N):
            p = {c: r.randrange(128) for c in M.CONTROLS if c not in M.CHOICES}
            p["EXCT"], p["BODY"], p["MATL"] = r.randrange(6), r.randrange(6), r.randrange(5)
            p["LEV"] = 100
            if mode == "random0": p["CHAR"] = 0
            u = r.random()
            p["TUNE_W"] = 0x400 if u < 0.1 else 0x7C00 if u < 0.2 else 0x4000 if u < 0.5 else r.randrange(0x400, 0x7C01)
            out.append((f"random {i}", p, r.choice((24, 36, 48, 60, 72, 84, 96)), r.choice((0.3, 0.8, 1.0)), r.random() < 0.25))
    return out
if __name__ == "__main__":
    mode, N = sys.argv[1], int(sys.argv[2])
    with Pool(4) as pool:
        res = pool.map(one, jobs(mode, N), chunksize=2)
    json.dump(res, open(f"docs/audit/data/r58_f2_{mode}.json", "w"))
    res.sort(key=lambda x: -x["peak"])
    print(mode, len(res), "bad", sum(x["bad"] is not None for x in res), "peak>1:", sum(x["peak"] > 1 for x in res),
          "peak>4:", sum(x["peak"] > 4 for x in res))
    for x in res[:12]:
        print(f"  {x['tag']:28s} note {x['note']} f0 {x['f0']} peak {x['peak']:.3g} end {x['peak_end']:.3g} fb {x['fb_peak']:.3g} bad {x['bad']}")
