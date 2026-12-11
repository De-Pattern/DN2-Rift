"""Audit F18: does 43 ms of silence after the stock chain end a released STRATA voice that is still ringing?

STRATA on track 0 (DETH 127), a note struck at block 1 and released at block 6. Control: nothing else. Silenced: on
blocks FROM..TO-1 the track's buffer is zeroed as our code is entered, which is what the walk's `listen` reads as "the
block the chain left" (a filter closed, or a level at zero, leaves the same). The voice's own output (what STRATA
writes, before the chain) is compared after TO. x: the voice sounded that block; .: silent.
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
NB, FROM, TO = int(opt("--blocks", 130)), int(opt("--from", 12)), int(opt("--to", 90))
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
HELD = opt("--held", "0") == "1"
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

def step(init, sound, machines):
    from dnfw.strata import bench as SB
    from dnfw.waverider import dsp
    m2, V = M.m2, M.V
    dk = SB.panel_knobs(DETH=127)
    def frame(b):
        return M.st_frame(sound, machines, {0: (dk, 55.0)}, trig=(0,) if b == 1 else (), offs=() if HELD or b != 6 else (0,))
    out, checks = {}, {}
    for case in ("control", "silenced"):
        blk = {"b": -1}
        def at_perc(r, case=case):
            blk["b"] += 1
            if case == "silenced" and FROM <= blk["b"] < TO:
                a = m2.word(r.state, V.TRACK_BUFFERS)
                for k in range(32):
                    m2.poke(r.state, a + 4 * k, 0)
        rr = M.run_blocks(init, frame, NB, extra_hooks={dsp.PERC_SW: at_perc})
        rr.pop("state", None)
        pk = []
        for b in range(NB):
            fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
            pk.append(float(V.peak(fv[0]["out"])) if 0 in fv else 0.0)
        row = "".join("x" if p > 1e-4 else "." for p in pk)
        out[case] = {"ok": bool(rr["ok"]), "row": row, "peak after TO": max(pk[TO + 2:] or [0.0]), "peak at 8": pk[8] if NB > 8 else None}
        print(f"    quiet_rest {case} (held={HELD}): {row}  peak after block {TO}: {out[case]['peak after TO']:.4g}", flush=True)
    checks["control: the released voice still rings after block TO"] = out["control"]["peak after TO"] > 1e-4
    checks["silenced: the voice is still there when the chain opens again"] = out["silenced"]["peak after TO"] > 1e-4
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    if OUT: pathlib.Path(OUT).write_text(json.dumps({"checks": checks, "numbers": out, "held": HELD, "from": FROM, "to": TO}))
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}
M.step_sanitize = step
sys.exit(M.main(args + ["--steps", "sanitize", "--no-selmap", "--tag", "audQR"]))
