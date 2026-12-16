"""Audit (report 26): does a slot's walk cost word (the idle packet's units 23..38, TIMING's slot costs) fall back when
the slot stops being one of the walk's machines? A poke test: the word of slot 4 is set to 0x00BEEF (and FASCIA's stamp)
before block 1; per block its value as our code is entered. Case "stock": slot 4 on the snapshot's stock machine
throughout. Case "fascia idle": slot 4 a FASCIA slot with no note (the control: the walk measures it every block; the
runner's EMUCLK does not move, so a measured cost reads 0). Case "fascia then stock": FASCIA struck at block 2, the slot
a stock machine from block 8 on, the word poked at block 8.

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_cal_stale.py --repo . --image ../Digitone_II_OS1.11.syx
"""
import sys, pathlib
args = sys.argv[1:]
REPO = pathlib.Path(".")
if "--repo" in args:
    i = args.index("--repo"); REPO = pathlib.Path(args[i + 1]); del args[i:i + 2]
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402


def step(init, sound, machines):
    from dnfw.fascia import program as FP
    from dnfw.waverider import dsp
    m2 = M.m2
    cost = FP.layout().cost + 4 * 4
    pad = M.fsc_audition()["03_vibraphone"][0]
    NB = 16
    res = {}
    for case in ("stock", "fascia idle", "fascia then stock"):
        def frame(b, case=case):
            if case == "stock":
                fas, trig = {}, []
            elif case == "fascia idle":
                fas, trig = {4: (pad, 60.0, 0.79)}, []
            else:
                fas, trig = ({4: (pad, 60.0, 0.79)} if b < 8 else {}), ([4] if b == 2 else [])
            return M.st_frame(sound, machines, {}, trig=trig, fascias=fas)
        blk, seen = {"b": -1}, []
        def at_perc(r, case=case):
            blk["b"] += 1
            seen.append(m2.word(r.state, cost))
            if blk["b"] == (8 if case == "fascia then stock" else 1):
                m2.poke(r.state, cost, (1 << 24) | 0x00BEEF)
        rr = M.run_blocks(init, frame, NB, extra_hooks={dsp.PERC_SW: at_perc})
        rr.pop("state", None)
        res[case] = seen
        print(f"    {case:18s}: " + " ".join("%x" % w for w in seen), flush=True)
    return {"ok": True, "checks": {"ran": True}, "numbers": {k: ["%x" % w for w in v] for k, v in res.items()}}


M.step_sanitize = step
sys.exit(M.main(args + ["--steps", "sanitize", "--no-selmap", "--tag", "audCS"]))
