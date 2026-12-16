"""Audit (report 28): FASCIA's driven body with a mode count under 2. The DSP code holds the body's n to 1..24 (MAX 1,
MIN NMAX); perf/driven's pipelined loop (026ac2d, DRIVEN_PIPE) counts n - 1 and its comment says "n >= 16: never 0".
A poke test: one bowed voice (23_bowed_string_resin) on slot 0, struck at block 2; body A's n is read as our code is
entered on each block and set to --n at block --at; does every block still return, and how many instructions do they take?

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_driven_n.py --repo . --image ../Digitone_II_OS1.11.syx [--n 1] [--at 8] [--patch NAME]
"""
import sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
REPO, N, AT, PATCH, NB = pathlib.Path(opt("--repo", ".")), int(opt("--n", "1")), int(opt("--at", "8")), opt("--patch", "23_bowed_string_resin"), int(opt("--blocks", "12"))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402


def step(init, sound, machines):
    from dnfw.fascia import program as FP
    from dnfw.waverider import dsp
    m2 = M.m2
    naddr = M.fsc_base(0) + 4 * (FP.VOICE["A"] + FP.BODY["n"])
    pad = M.fsc_audition()[PATCH][0]
    frame = lambda b: M.st_frame(sound, machines, {}, trig=[0] if b == 2 else [], fascias={0: (pad, 55.0, 0.9)})
    blk, seen, per, orig = {"b": -1}, [], [], M.fx.run

    def at_perc(r):
        blk["b"] += 1
        seen.append(m2.word(r.state, naddr))
        if AT >= 0 and blk["b"] == AT:
            m2.poke(r.state, naddr, N)

    def run(r, *a, **k):
        M.fx.PCHIST = {}
        try:
            res = orig(r, *a, **k)
        finally:
            h, M.fx.PCHIST = M.fx.PCHIST, None
        per.append(sum(h.values()))
        print(f"      .. block {len(per) - 1}: {per[-1]} instructions; n as entered {seen[-1] if seen else None}", flush=True)
        return res
    M.fx.run = run
    try:
        rr = M.run_blocks(init, frame, NB, extra_hooks={dsp.PERC_SW: at_perc})
    finally:
        M.fx.run = orig
    rr.pop("state", None)
    print(f"    {PATCH}: n poked to {N} at block {AT}; every block returned: {rr['ok']}; n by block {seen}; instructions {per}", flush=True)
    return {"ok": True, "checks": {"ran": True}, "numbers": {"ok": bool(rr["ok"]), "n": seen, "instructions": per}}


M.step_sanitize = step
sys.exit(M.main(args + ["--steps", "sanitize", "--no-selmap", "--tag", "audDN"]))
