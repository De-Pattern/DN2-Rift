"""FASCIA 2's voice, assembled, run on its own in the SHARC emulator beside its model (dnfw.fascia2.bench).

    pypy scripts/fascia2_sharc.py --image ../Digitone_II_OS1.11.syx [--digikit ../digikit-wt-sharcemu] [--case N[,N...]] [--blocks 8]

The text the DSL emits for `program.V2` (strike and block) is assembled with selas and run at FASCIA's own L1 scratch,
one voice at a time, with no walk and no firmware around it: every output sample, every word of the voice's state and every
mode word must equal the run mode's, which test_fascia2_program holds to live.Voice bit for bit. What the run mode cannot
see (a register the emitted text loses over a call, a transfer selas reads another way) shows here. Prints each case's
instructions and its cycles on the runner's memory clock (instructions + 0.9 x (4 L2 + 10 DDR)).
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from dnfw.fascia import program as FP_      # noqa: E402
from dnfw.fascia2 import bench as B         # noqa: E402
from dnfw.fascia2 import live as LV         # noqa: E402
from dnfw.fascia2 import program as P       # noqa: E402
from dnfw.image import bootstream, sharc_object    # noqa: E402
from dnfw.waverider import dsp              # noqa: E402

E, Y = LV.EXCITERS.index, LV.BODIES.index
COLOUR = dict(BUZZ=60, CLIK=70, TREM=50, FOLD=40, LPG=60, CHAR=50, ATK=20, VARY=60, BEND=50, WATR=70, DUST=40)
CASES = [(f"{b} {e}", dict(EXCT=E(e), BODY=Y(b), MATL=1, SPRD=70, COUP=60, AIR=40))
         for b in LV.BODIES for e in ("MALLET", "BOW", "BLOW")]
CASES += [(f"{b} PLUCK FDBK", dict(EXCT=E("PLUCK"), BODY=Y(b), MATL=2, SPRD=40, COUP=60, FDBK=90)) for b in LV.BODIES]
CASES += [(f"{b} HAMMER colours", dict(EXCT=E("HAMMER"), BODY=Y(b), MATL=3, SPRD=90, COUP=30, **COLOUR)) for b in LV.BODIES]


def text() -> tuple[str, object]:
    p = FP_.FProg("emit", prefix="f2t")
    p.pool, p.spill = {}, None
    p.raw(".SECTION/PM seg_pmco;")
    p.raw(".GLOBAL wr_f2t.;")
    p.raw("wr_f2t.:")
    g = P.V2(p, P.Layout(B.AT, B.TABLES, B.SIN))
    for name, body in (("strike", g.strike), ("block", g.block)):
        p.place(f"wr_f2t_{name}")
        body()
        p.place(f"wr_f2t_{name}_end")
        p.e("NOP;")
    g.emit_rts()
    p.emit_subs()
    return p.text(), g


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", ROOT.parent / "digikit-wt-sharcemu")))
    ap.add_argument("--case", help="case numbers; all without it")
    ap.add_argument("--blocks", type=int, default=8)
    ap.add_argument("--note", type=float, default=57.0)
    ap.add_argument("--object", type=pathlib.Path, help="write the assembled code here, or read it if it is there (parallel runs)")
    ap.add_argument("--profile", action="store_true", help="the last held block's instructions, by routine")
    ap.add_argument("--break-it", action="store_true", help="the control: one coefficient off by a bit must be seen")
    a = ap.parse_args(argv)
    import json
    B.AT = dsp.FSC_SCRATCH_DM
    if a.object and a.object.exists():
        o = json.loads(a.object.read_text())
    else:
        import sharc_resolve_jumps as R
        src, g = text()
        with tempfile.TemporaryDirectory() as tmp:
            src, be, offs = R.resolve(src, dsp.FSC_SW, pathlib.Path(tmp))
        lab = {n: dsp.FSC_SW + offs[j] // 2 for n, j in R.labels(src).items() if j < len(offs)}
        o = dict(code=be.hex(), n=len(offs), at=lab)
        assert g.L.end <= 0x2E7000, f"the words end at {g.L.end:#x}"
        if a.object:
            a.object.write_text(json.dumps(o))
        print(f"{len(offs)} instructions, {len(be)} bytes of code; {g.L.end - g.L.base} bytes of words at {g.L.base:#x}")
        if a.case == "none":
            return 0
    code, at = bytes.fromhex(o["code"]), o["at"]

    import sharc_waverider_m3 as m3
    from sharc_waverider_m3 import fx, m1, m2
    import sharc_waverider_m5 as m5
    dk = m1.Digikit(a.digikit)
    fx.bind(str(a.digikit / "tools"))
    stream = bootstream.insert_before_final(m1.dn2_section7(a.image), bootstream.block(dsp.FSC_L2_LOAD, sharc_object.load_bytes(code)))
    memory = dk.ldr.LoadedMemory.from_stream(stream)
    counts, _undo = m5._count_memory()
    bad = 0
    todo = [int(x) for x in a.case.split(",")] if a.case else range(len(CASES))
    for ci in todo:
        name, q = CASES[ci]
        d = B.Dsp(q, a.note, seed=ci + 1)
        v = B.Dsp(q, a.note, seed=ci + 1, strike=False)                      # the words before the strike
        r = fx.sr.Runner(memory, at["wr_f2t_strike"], regs={"I6": m2.STACK, "I7": m2.STACK, "M5": 0, "M6": 1, "M7": -1 & 0xFFFFFFFF,
                         "M13": 0, "M14": 1, "M15": -1 & 0xFFFFFFFF, "MODE1": 0}, explicit_memory_model=True, approx_recips=True, follow_loaded_calls=True, max_call_depth=64)
        L = d.L
        for w in range(L.base, L.end, 4):
            m2.poke(r.state, w, 0x7FC00000)
        for w, x in v.mem.w.items():
            m2.poke(r.state, w, x)
        for w, x in v.base.items():
            m2.poke(r.state, w, x)

        def go(what):
            for c in ("L1", "L2", "DDR"):
                counts[c] = 0
            counts["on"] = True
            r.state.pc_sw = at[f"wr_f2t_{what}"]
            res = fx.run(r, 200_000, fx.Fixups(), stop_at=(at[f"wr_f2t_{what}_end"],))
            counts["on"] = False
            assert res[0] == "stop", res
            return res[2], int(res[2] + B.MEM_SCALE * (4 * counts["L2"] + 10 * counts["DDR"]))
        n0, c0 = go("strike")
        if a.break_it:
            m2.poke(r.state, L.modes, (m2.word(r.state, L.modes) or 0) ^ 1)
        cost, wrong = [], None
        inv = {w: n for n, w in L.C.items()}
        for b in range(a.blocks):
            if b == a.blocks - 2:
                d.note_off()
                m2.poke(r.state, L.C["released"], 1)
            d.block()
            if a.profile:
                fx.PCHIST = {}
            cost.append(go("block"))
            if a.profile and b == a.blocks - 3:
                import bisect
                named = sorted((x, n) for n, x in at.items() if "_rt_" in n or "_block" in n or "_strike" in n or "_sub" in n)
                xs, by = [x for x, _ in named], {}
                for pc, k_ in fx.PCHIST.items():
                    n = named[max(0, bisect.bisect_right(xs, pc) - 1)][1]
                    by[n] = by.get(n, 0) + k_
                print(f"  {name}: " + ", ".join(f"{n.replace('wr_f2t_', '')} {k_}" for n, k_ in sorted(by.items(), key=lambda z: -z[1])[:14]))
            words = [L.sums + 4 * j for j in range(LV.BLOCK)] + list(range(L.base, L.state_end, 4))
            for w in words:
                x, y = m2.word(r.state, w), d.mem.get(w)
                nan = lambda z: (z & 0x7F800000) == 0x7F800000 and z & 0x7FFFFF
                if x != y and not (x is not None and nan(x) and nan(y)):
                    wrong = f"block {b}, {inv.get(w, hex(w))}: {x if x is None else hex(x)}, the model {hex(y)}"
                    break
            if wrong:
                break
        bad += bool(wrong)
        first, held = c0 + cost[0][1], cost[-3][1] if len(cost) > 3 else cost[-1][1]
        print(f"[{'FAIL' if wrong else 'PASS'}] {ci:2} {name:22} strike {n0:5} instructions, first block {cost[0][0]:5}, held {cost[-3][0] if len(cost) > 3 else cost[-1][0]:5};"
              f" cycles strike + first {first:6}, held {held:6}" + (f"  {wrong}" if wrong else ""), flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
