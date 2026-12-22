"""Audit (2026-12-22, report 60): FASCIA 2's soft ceiling (model.CEIL, 10101759) on the float32 model (fascia2.live).
When a block's held peak passes CEIL_SNAP the gain out drops at once (og = min(og, target)): a step in the gain at the
block's first sample. This counts those steps, their size, and the step they leave in the output against the largest
step between two samples anywhere else in the note (F116). Host only; nothing in the tree is changed.

  PYTHONPATH=<a wip/f2 tree>/src python3 scripts/audit_f2_ceiling_snap.py table|scan|corner [SECS] [--trial] [--snap V] [--json OUT]

  table    a short list of panels, one line each
  scan     every EXCT x BODY x FDBK (0, 64, 127) x note (36, 48, 60, 72) x CHAR (0, the default), the default panel else
  corner   report 58's corner (FDBK, DEC, DAMP 127, CHAR 0, LEV 100, three sets of extras): the bound, with or without --trial
  --trial  trial Y, on the host only: the gain steps down only as far as holds the block under HARD (2.0, the level
           the tip's rule already allows just under CEIL_SNAP), and above CEIL_SNAP it reaches its target by the block's end
           (a ramp over the 32 samples) instead of at its first sample. A note that never passes CEIL is untouched, as now."""
import sys, math, json
import numpy as np
from multiprocessing import Pool
from dnfw.fascia2 import live as L, model as M
args = sys.argv[1:]
TRIAL = "--trial" in args and not args.remove("--trial")
OUT = None
if "--json" in args:
    i = args.index("--json"); OUT = args[i + 1]; del args[i:i + 2]
SNAP = None
if "--snap" in args:                               # trial Z: model.CEIL_SNAP at another value, nothing else changed (0 bytes on the DSP)
    i = args.index("--snap"); SNAP = float(args[i + 1]); del args[i:i + 2]
    M.CEIL_SNAP = SNAP
MODE = args[0] if args else "table"
SECS = float(args[1]) if len(args) > 1 else 1.0
HARD = 2.0
F = L.F
def trial_ceiling(v):
    if v.body == "TINE" and v.exct not in ("BOW", "BLOW"):
        return
    v.lvh = max(v.fb_lv * v.out_mul, v.lvh * F(M.CEIL_FALL))
    t, d = v.out_mul, v.lvh - F(M.CEIL)
    if d > F(0.0):
        t = t * ((F(M.CEIL) + d * L.recip(F(1.0) + F(M.CEIL_K) * d)) * L.recip(v.lvh))
    if v.fb_lv * v.og > F(HARD):
        v.og = F(HARD) * L.recip(v.fb_lv)
    v.og_d = (t - v.og) * F((1.0 if v.lvh > F(M.CEIL_SNAP) else M.CEIL_EASE) / L.BLOCK)
def one(job):
    tag, p, note, vel = job
    np.seterr(all="ignore")
    v = L.Voice(p, note, vel, seed=7)
    orig = (lambda: trial_ceiling(v)) if TRIAL else v._ceiling
    st = {}
    def wrapped():
        og0 = float(v.og); orig(); st["s"] = (og0, float(v.og))
    v._ceiling = wrapped
    n = int(SECS * L.RATE) // L.BLOCK
    marks, out, lowest, under = [], [], 0.0, 0
    for b in range(n):
        st["s"] = None
        o = v.block()
        if st["s"] and st["s"][1] < st["s"][0] * 0.999:
            marks.append((b, 20 * math.log10(st["s"][1] / st["s"][0])))
        g = float(v.og) / float(v.out_mul)
        under += g < 0.999
        lowest = min(lowest, 20 * math.log10(max(g, 1e-9)))
        out.append(np.asarray(o, np.float64))
    y = np.concatenate(out); d = np.abs(np.diff(y))
    at = [float(d[b * L.BLOCK - 1]) for b, _ in marks if b > 0]
    mask = np.ones(len(d), bool)
    for b, _ in marks:
        if b > 0: mask[b * L.BLOCK - 1] = False
    other = float(d[mask].max()) if mask.any() else 0.0
    # the largest step at any block's first sample against the largest inside blocks (catches a step with no snap counted)
    edge = float(d[L.BLOCK - 1::L.BLOCK].max()) if len(d) >= L.BLOCK else 0.0
    return dict(tag=tag, p=p, note=note, peak=float(np.max(np.abs(y))), finite=bool(np.all(np.isfinite(y))), lowest_db=lowest,
                snaps=len(marks), worst_snap_db=min([m[1] for m in marks], default=0.0), step_at=max(at, default=0.0),
                step_else=other, edge_step=edge, under=int(under), blocks=n)
def jobs():
    E, B = M.EXCITERS, M.BODIES
    if MODE == "table":
        c = [("MALLET", "BAR", f, 60) for f in (0, 16, 64, 127)] + [("MALLET", "STRING", 127, 60), ("MALLET", "TUBE", 127, 60),
             ("PLUCK", "MODAL", 64, 48), ("HAMMER", "COUPLED", 64, 48), ("BOW", "MODAL", 64, 60), ("BOW", "STRING", 0, 60),
             ("BLOW", "TUBE", 0, 72), ("BOW", "BAR", 0, 60)]
        return [(f"{e}/{b} FDBK {f}", {"EXCT": E.index(e), "BODY": B.index(b), "FDBK": f, "CHAR": 0,
                 **({"SPED": 127} if e in ("BOW", "BLOW") and f == 0 else {})}, n, 0.8) for e, b, f, n in c]
    if MODE == "scan":
        return [(f"{E[e]}/{B[b]} FDBK {f} CHAR {'0' if ch == 0 else 'dflt'}", {"EXCT": e, "BODY": b, "FDBK": f, **({"CHAR": 0} if ch == 0 else {})}, n, 0.8)
                for e in range(len(E)) for b in range(len(B)) for f in (0, 64, 127) for n in (36, 48, 60, 72) for ch in (0, 1)]
    out = []
    for e in range(len(E)):
        for b in range(len(B)):
            for n in (36, 60, 84):
                for x in ({}, {"COUP": 127, "BUZZ": 127}, {"PRES": 127, "SPED": 127, "AIR": 127, "DUST": 127}):
                    out.append((f"corner {E[e]}/{B[b]}", {"EXCT": e, "BODY": b, "FDBK": 127, "DEC": 127, "DAMP": 127, "CHAR": 0, "LEV": 100, **x}, n, 1.0))
    return out
if __name__ == "__main__":
    J = jobs()
    with Pool(2) as pool:
        R = pool.map(one, J, chunksize=4)
    print(f"{MODE}{' TRIAL Y' if TRIAL else ' tip'}{'' if SNAP is None else ' TRIAL Z (CEIL_SNAP set here)'}: CEIL {M.CEIL} K {M.CEIL_K} FALL {M.CEIL_FALL} EASE {M.CEIL_EASE} SNAP {M.CEIL_SNAP}; {SECS} s held; {len(R)} cells")
    if MODE == "table":
        print("panel, note | peak out | lowest gain dB | snaps | largest dB | step at a snap / largest step elsewhere | blocks under 0 dB")
        for r in R:
            print(f"{r['tag']:24s}{r['note']:4d} | {r['peak']:.3f} | {r['lowest_db']:6.1f} | {r['snaps']:3d} | {r['worst_snap_db']:6.1f} | "
                  f"{r['step_at']:.3f} / {r['step_else']:.3f} | {r['under']} of {r['blocks']}")
    snapped = [r for r in R if r["snaps"]]
    loud = [r for r in snapped if r["step_at"] > 2 * r["step_else"]]
    print(f"cells with a snap: {len(snapped)}; with a snap's step over twice the largest step elsewhere: {len(loud)}; "
          f"not finite: {sum(not r['finite'] for r in R)}; peak over 1: {sum(r['peak'] > 1 for r in R)}, over 2: {sum(r['peak'] > 2 for r in R)}, "
          f"largest {max(r['peak'] for r in R):.3f}; largest step at a block's first sample over the largest elsewhere, worst cell: "
          f"{max((r['step_at'] / max(r['step_else'], 1e-9) for r in snapped), default=0):.1f} x")
    for r in sorted(loud, key=lambda r: -r["step_at"] / max(r["step_else"], 1e-9))[:25]:
        print(f"   {r['tag']:34s} note {r['note']:3d}: {r['snaps']:3d} snaps, largest {r['worst_snap_db']:.1f} dB, step {r['step_at']:.3f} against {r['step_else']:.3f}, peak {r['peak']:.3f}")
    if OUT:
        json.dump(R, open(OUT, "w"), indent=0)
