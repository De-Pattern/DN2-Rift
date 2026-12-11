"""Audit (F19): what a FASCIA voice costs through its note's decay, in instructions.

One FASCIA note on track 4, struck at block 2 and released at block OFF, nothing else of RIFT's sounding, K 1 clock.
Per block: the instructions in the `fascia` object (the walk and the sanitizer; the runner's PC histogram) and the
track's peak. Shows whether the voice gets cheaper as it gets quieter, and when it ends.
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
NB, OFFB, OUT, REPO = int(opt("--blocks", 160)), int(opt("--off", 12)), opt("--json", ""), pathlib.Path(opt("--repo", "."))
PATCH = opt("--patch", "08_glass_harmonica")
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
import sharc_memmap as MM       # noqa: E402

def step(init, sound, machines):
    ours = MM.our_objects()
    aud = M.fsc_audition()
    if PATCH == "list":
        print("    patches:", sorted(aud), flush=True)
        return {"ok": True, "checks": {}, "numbers": {}}
    pad = aud[PATCH][0]
    def frame(b):
        return M.st_frame(sound, machines, {}, trig=[4] if b == 2 else [], offs=[4] if b == OFFB else [],
                          fascias={4: (pad, 55.0, 0.9)})
    per, orig = [], M.fx.run
    def run(r, *a, **k):
        M.fx.PCHIST = {}
        try:
            res = orig(r, *a, **k)
        finally:
            h, M.fx.PCHIST = M.fx.PCHIST, None
        lo, hi = next((lo, hi) for lo, hi, n in ours if n == "fascia")
        per.append(sum(c for pc, c in h.items() if lo <= pc < hi))
        return res
    M.fx.run = run
    try:
        rr = M.run_blocks(init, frame, NB, extra_hooks={})
    finally:
        M.fx.run = orig
    rr.pop("state", None)
    peaks = []
    for b in range(NB):
        fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
        peaks.append(float(M.V.peak(fv[4]["out"])) if 4 in fv else 0.0)
    import math
    db = [round(20 * math.log10(p), 1) if p > 0 else None for p in peaks]
    for b in list(range(0, min(NB, 8))) + list(range(8, NB, 8)):
        print(f"    block {b:4d}: fascia instructions {per[b]:7d}  peak {db[b]} dB", flush=True)
    ended = next((b for b in range(3, NB) if per[b] < 6000), None)
    num = {"patch": PATCH, "instructions": per, "peak dB": db, "ended at block": ended}
    print(f"    ended at block {ended}", flush=True)
    if OUT: pathlib.Path(OUT).write_text(json.dumps(num))
    return {"ok": True, "checks": {"ran": bool(rr["ok"])}, "numbers": num}
M.step_sanitize = step
MM.OURS[:] = MM.our_objects()
sys.exit(M.main(args + ["--steps", "sanitize", "--no-selmap", "--tag", "audFT"]))
