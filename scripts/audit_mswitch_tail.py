"""Audit F3/F14: the runner's `mswitch` scene with a stock entry of ENTRY cycles and a measured stock tail.

The scene is step_mswitch's (a note on track 4 every 10 blocks; the track's machine switched every 20 blocks, FASCIA
and a stock machine in turn). Added: every read of the clock is ENTRY cycles into the frame (as on a unit, where the
stock machines run before ours), and idle_load's AFTER is moved on each block by our time plus a stock tail: BASE on
every block ("control"), or SPIKE on the first block of each FASCIA turn and BASE otherwise ("spike": one long frame
as the machine comes up). GUARD is SAFE. Prints a row per case: x a block FASCIA's track sounded, . silent.

    DT2_SECTIONS=../sec111 PYTHONPATH=src PYPY audit_mswitch_tail.py --repo . --image ../Digitone_II_OS1.11.syx \
        [--blocks 80] [--entry 222000] [--base 190000] [--spike 450000] [--json OUT]
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
NB, ENTRY, BASE, SPIKE = int(opt("--blocks", 80)), int(opt("--entry", 222000)), int(opt("--base", 190000)), int(opt("--spike", 450000))
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
CASES = opt("--cases", "control,spike").split(",")
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
P = 666_667

def step(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.waverider import dsp
    m2, fx, V = M.m2, M.fx, M.V
    sites = set(M._after_emuclk("perc")) | set(M._after_emuclk("smp")) | set(M._after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    pad = M.fsc_audition()["08_glass_harmonica"][0]
    seg = 20
    is_fascia = lambda b: (b // seg) % 2 == 0
    def frame(b):
        return M.st_frame(sound, machines, {}, trig=[4] if b % 10 == 2 else [], offs=[],
                          fascias={4: (pad, 55.0, 0.9)} if is_fascia(b) else {})
    out, checks = {}, {}
    for case in CASES:
        tail_of = (lambda b: BASE) if case == "control" else (lambda b: SPIKE if is_fascia(b) and b % seg == 0 else BASE)
        b_now, seen = {"b": 0}, []
        def clock(r):
            base = (b_now["b"] + 1) * P + ENTRY
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        def at_perc(r, tail_of=tail_of):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + ENTRY + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)
            pm = m2.word(r.state, G.PREV_MARK) or 0
            m2.poke(r.state, G.OURS_END, (pm + 100_000) & 0xFFFFFFFF)
            pa = m2.word(r.state, G.PREV_AFTER) or 0
            m2.poke(r.state, G.AFTER, (pa + 100_000 + tail_of(b_now["b"])) & 0xFFFFFFFF)
        def at_smp(r):
            seen.append((m2.word(r.state, G.LIMIT) or 0, m2.word(r.state, G.TAIL) or 0))
        hooks = {dsp.PERC_SW: at_perc, dsp.SMP_SW: at_smp}
        hooks.update({s_: clock for s_ in sites})
        def fb(b):
            b_now["b"] = b
            return frame(b)
        rr = M.run_blocks(init, fb, NB, extra_hooks=hooks)
        rr.pop("state", None)
        row = ""
        for b in range(NB):
            fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
            row += "x" if 4 in fv and V.peak(fv[4]["out"]) > 1e-4 else "."
        heard = [row[k * seg + 4:(k + 1) * seg].count("x") for k in range(0, NB // seg, 2)]
        out[case] = {"ok": rr["ok"], "row": row, "heard per FASCIA turn (of 16)": heard,
                     "LIMIT by block": [s[0] for s in seen], "TAIL by block": [s[1] for s in seen]}
        print(f"    mswitch+tail {case}: ok={rr['ok']} {row} heard {heard} LIMIT {sorted(set(s[0] for s in seen))}", flush=True)
        checks[f"{case}: every block returns"] = bool(rr["ok"])
        checks[f"{case}: every FASCIA turn heard from its first note to the switch"] = all(h >= seg - 5 for h in heard)
    if OUT:
        pathlib.Path(OUT).write_text(json.dumps({"checks": checks, "numbers": out}, indent=1))
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}

M.step_sanitize = step
sys.exit(M.main(args + ["--steps", "sanitize", "--no-selmap", "--tag", "audMS"]))
