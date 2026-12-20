"""Audit (report 50, 2026-12-20): the update's warm restart with a stale CORE REGISTER instead of stale memory.
The build session's `warmflash` leaves every unloaded memory word stale and finds FASCIA bit for bit a cold
start's. It starts from the runner's snapshot, whose core registers are a cold start's. RIFT's walk
(fascia.asm) reads through I0..I5 and I12 and never writes their L (length) registers; SMEAR and the routes
save, zero and restore the ones they use. A non-zero L makes its I register circular. Here: one L register
(or several) is set non-zero before block 0, as a DSP restarted without a core reset might hold it, and the
scene is played beside a control. Nothing in the DSP code is changed.

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_warm_regs.py --repo . --image ../Digitone_II_OS1.11.syx \
        [--regs L0,L1,L2,L3,L4,L5,L12,all] [--value 0x40] [--nb 40] [--scene fascia|stock]

scene fascia: the vibraphone on track 0 struck at blocks 2 and 20 (fsc_frame); stock: the runner's stock scene
(FM Tone and the stock machines, struck at 1 and 20). Printed for each case: whether every block returned, the
registers at the walk's hook in block 1 (stale or rewritten by stock), each strike's peak, and the first block
whose track buffers differ from the control's.
"""
import sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
A = dict(regs=opt("--regs", "L0,L1,L2,L3,L4,L5,L12,all").split(","), value=int(opt("--value", "0x40"), 0),
         nb=int(opt("--nb", "40")), scene=opt("--scene", "fascia"))
REPO = pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def step_aud_warmregs(init, sound, machines):
    a = AUD
    LS = ("L0", "L1", "L2", "L3", "L4", "L5", "L12")
    vib = (fsc_audition()["03_vibraphone"][0], 60.0, 1.0)
    strikes = (2, 20) if a["scene"] == "fascia" else (1, 20)

    def fb(b):
        if a["scene"] == "fascia":
            return fsc_frame(sound, machines, {0: vib}, trig=(0,) if b in strikes else ())
        return base_frame(sound, machines, t0=4, others={1: 1, 2: 0, 3: 2, 4: 3}, trigger=(b in strikes), trigger_others=True).to_bytes()

    def rd(r, n):
        v = r.state.uregs.get(fx.UREG_CODES[n])
        return getattr(v, "value", v)

    def run(regs):
        cur = {"b": 0, "at_walk": None, "at_disp": None}

        def at_dispatch(r):
            if cur["b"] == 0:
                cur["at_disp"] = {n: rd(r, n) for n in LS}
                for n in regs:
                    r.state.uregs[fx.UREG_CODES[n]] = fx.Const(a["value"])
            cur["b"] += 1

        def at_walk(r):
            if cur["b"] == 2 and cur["at_walk"] is None:      # inside block 1
                cur["at_walk"] = {n: rd(r, n) for n in LS}
        rr = run_blocks(init, fb, a["nb"], extra_hooks={m3.DISPATCH: at_dispatch, dsp.PERC_SW: at_walk})
        bufs = [[list(t) for t in blk] for blk in rr["buffers"]] if rr.get("buffers") else []
        return rr, bufs, cur
    rr0, c, cur0 = run(())
    print(f"    aud_warmregs: scene {a['scene']}; control ok {rr0['ok']}; L at block 0's dispatch {cur0['at_disp']}; "
          f"at the walk's hook in block 1 {cur0['at_walk']}", flush=True)

    def pk(o, b):
        return max((abs(x) for blk in o[b:b + 4] for t in blk for x in t), default=0.0)
    for case in a["regs"]:
        regs = LS if case == "all" else (case,)
        rr, o, cur = run(regs)
        n = min(len(o), len(c))
        first = next((b for b in range(n) if o[b] != c[b]), None)
        which = sorted({t for b in range(n) for t in range(len(o[b])) if o[b][t] != c[b][t]}) if first is not None else []
        fin = all(x == x and abs(x) < 1e30 for blk in o for t in blk for x in t)
        print(f"    aud_warmregs: {case} = {a['value']:#x}: ok {rr['ok']} ({len(o)} blocks"
              f"{'' if rr['ok'] else '; halt ' + str(rr.get('halt'))[:160]}); at the walk's hook {cur['at_walk']}; "
              f"peaks after the strikes {[f'{pk(o, s):.3g}' for s in strikes]} (control {[f'{pk(c, s):.3g}' for s in strikes]}); "
              f"finite {fin}; first block unlike the control {first}; tracks unlike {which}", flush=True)
    return {"ok": True, "checks": {"ran": True}}

def step_fsingle(init, sound, machines):
    return step_aud_warmregs(init, sound, machines)
'''
M.AUD = A
exec(compile(SRC, "step_aud_warmregs", "exec"), M.__dict__)
rc = M.main(args + ["--steps", "fsingle", "--no-selmap", "--tag", "audWR"])
sys.exit(rc)
