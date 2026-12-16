"""Audit (report 26, the calibration page): how long one note of a RIFT machine at its starting sound goes on costing
DSP time after its note-off, in instructions a block (the runner's PC histogram over RIFT's objects; the runner's
EMUCLK does not move, so the cost words themselves read nothing here). Instructions are not cycles; what this shows is
WHEN the slot is back at its idle cost, which is what the page's gaps between scenes assume.

One machine on track 0 (FASCIA the vibraphone, SILT and SPALL their default panels, STRATA at DETH 127), note 60,
struck at block 2, released at block 2 + ON; nothing else of RIFT's sounding; GUARD as the snapshot leaves it (SAFE),
K 1 (no clock hooks: the guard sees an idle frame, so nothing is thinned).

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_cal_ringout.py --repo . --image ../Digitone_II_OS1.11.syx \
        --machine fascia|silt|spall|strata [--on 330] [--blocks 2600] [--json OUT.json]
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
NB, ON, OUT, REPO = int(opt("--blocks", 2600)), int(opt("--on", 330)), opt("--json", ""), pathlib.Path(opt("--repo", "."))
MACH = opt("--machine", "fascia")
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
import sharc_memmap as MM       # noqa: E402


def step(init, sound, machines):
    ours = MM.our_objects()
    trig = lambda b: [0] if b == 2 else []
    offs = lambda b: [0] if b == 2 + ON else []
    if MACH == "fascia":
        pad = M.fsc_audition()["03_vibraphone"][0]
        frame = lambda b: M.st_frame(sound, machines, {}, trig=trig(b), offs=offs(b), fascias={0: (pad, 60.0, 0.79)})
    elif MACH == "silt":
        from dnfw.silt import bench as SIB
        kn = SIB.panel_knobs()
        frame = lambda b: M.st_frame(sound, machines, {}, trig=trig(b), offs=offs(b), silts={0: (kn, 60.0)})
    elif MACH == "strata":
        from dnfw.strata import bench as STB
        kn = STB.panel_knobs(DETH=127)
        frame = lambda b: M.st_frame(sound, machines, {0: (kn, 60.0)}, trig=trig(b), offs=offs(b))
    elif MACH == "spall":
        from dnfw.spall import bench as SPB
        kn = SPB.panel_knobs()
        frame = lambda b: M.sp_frame(sound, machines, {0: (kn, 60.0)}, trig=trig(b), offs=offs(b))
    else:
        raise SystemExit("machine?")
    per, byobj, orig = [], [], M.fx.run

    def run(r, *a, **k):
        M.fx.PCHIST = {}
        try:
            res = orig(r, *a, **k)
        finally:
            h, M.fx.PCHIST = M.fx.PCHIST, None
        d = {}
        for pc, c in h.items():
            for lo, hi, n in ours:
                if lo <= pc < hi:
                    d[n] = d.get(n, 0) + c
                    break
        per.append(sum(c for n, c in d.items() if n != "mverb"))     # the plate's count follows its input, not the slot
        byobj.append(d)
        if len(per) % 100 == 0:
            import time
            print(f"      .. {len(per)} blocks, {time.strftime('%H:%M:%S')}, last {per[-1]}", flush=True)
        return res
    M.fx.run = run
    try:
        rr = M.run_blocks(init, frame, NB, extra_hooks={})
    finally:
        M.fx.run = orig
    rr.pop("state", None)
    idle = per[1]
    top = max(per)
    off = 2 + ON
    # the last block after the note-off that costs more than idle + 2 % of (top - idle)
    line = idle + max(50, (top - idle) // 50)
    last = max((b for b in range(off, len(per)) if per[b] > line), default=None)
    marks = [0, 1, 2, 3, 4, 10, 100, off - 1, off, off + 1, off + 150, off + 300, off + 555, off + 885, off + 1350, off + 1800,
             off + 2250, off + 3000, len(per) - 1]
    for b in sorted(set(m for m in marks if 0 <= m < len(per))):
        print(f"    block {b:5d} ({(b - off) / 1.5:8.0f} ms after the note-off): {per[b]:7d} instructions  {byobj[b]}", flush=True)
    steps = [(b, per[b]) for b in range(1, len(per)) if abs(per[b] - per[b - 1]) > max(200, (top - idle) // 10)]
    print(f"    {MACH}: idle {idle}, the strike block {per[2]}, the largest {top} (block {per.index(top)}); "
          f"the last block over idle + 2 % after the note-off: {last} "
          f"({None if last is None else round((last - off) / 1.5)} ms after it); ran {len(per)} blocks; ok {rr['ok']}", flush=True)
    print(f"    steps of more than a tenth: {steps[:40]}", flush=True)
    num = {"machine": MACH, "on blocks": ON, "idle": idle, "strike": per[2], "top": top, "last over idle": last,
           "ms after the note-off": None if last is None else round((last - off) / 1.5), "instructions": per, "steps": steps}
    if OUT:
        pathlib.Path(OUT).write_text(json.dumps(num))
    return {"ok": True, "checks": {"ran": bool(rr["ok"])}, "numbers": {k: v for k, v in num.items() if k != "instructions"}}


M.step_sanitize = step
MM.OURS[:] = MM.our_objects()
sys.exit(M.main(args + ["--steps", "sanitize", "--no-selmap", "--tag", "audCR"]))
