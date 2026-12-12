"""Audit F26 (the port of F21, 31be9f2): does ONE left-out block anywhere end a released tail that is momentarily silent?

STRATA on track 0 (DETH 127), struck at block 1, released at block 6. On blocks FROM..TO-1 the track's buffer is zeroed
as our code is entered (what quiet_rest reads as "the block the chain left": a level LFO's dip, a closed filter), a
dip longer than 64 blocks (43 ms) and far shorter than 1,500 (1 s). Cases:
  control   nothing else: the voice must still ring after TO (F18's fix).
  one skip  at block AT (inside the dip, its quiet count past 64) guard.SKIPS is raised by one before our code runs, as
            one voice left out for one block on the block before would leave it (a kept strike, one late block).
            --skips N: on N blocks in a row from AT (a real overload; with F26's suggested rule 8 reach the 43 ms).
x: the voice sounded that block; .: silent.
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
NB, FROM, TO, AT = int(opt("--blocks", 120)), int(opt("--from", 12)), int(opt("--to", 100)), int(opt("--at", 90))
SKIPN = int(opt("--skips", 1))                 # SKIPS raised on this many blocks in a row from AT
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

def step(init, sound, machines):
    from dnfw.strata import bench as SB
    from dnfw.waverider import dsp
    from dnfw.perc import guard as G
    m2, V = M.m2, M.V
    dk = SB.panel_knobs(DETH=127)
    def frame(b):
        return M.st_frame(sound, machines, {0: (dk, 55.0)}, trig=(0,) if b == 1 else (), offs=(0,) if b == 6 else ())
    out, checks = {}, {}
    for case in ("control", "one skip"):
        blk = {"b": -1}
        seen = {}
        def at_perc(r, case=case):
            blk["b"] += 1
            if FROM <= blk["b"] < TO:
                a = m2.word(r.state, V.TRACK_BUFFERS)
                for k in range(32):
                    m2.poke(r.state, a + 4 * k, 0)
            if case == "one skip" and AT <= blk["b"] < AT + SKIPN:
                m2.poke(r.state, G.SKIPS, (m2.word(r.state, G.SKIPS) or 0) + 1)
            seen[blk["b"]] = m2.word(r.state, G.QUIET_N)
        rr = M.run_blocks(init, frame, NB, extra_hooks={dsp.PERC_SW: at_perc})
        rr.pop("state", None)
        pk = []
        for b in range(NB):
            fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
            pk.append(float(V.peak(fv[0]["out"])) if 0 in fv else 0.0)
        row = "".join("x" if p > 1e-4 else "." for p in pk)
        qn = sorted(set(v for v in seen.values() if v is not None))
        out[case] = {"ok": bool(rr["ok"]), "row": row, "peak after TO": max(pk[TO + 2:] or [0.0]), "QUIET_N values seen at our entry": qn}
        print(f"    quiet_n {case}: {row}  peak after block {TO}: {out[case]['peak after TO']:.4g}  QUIET_N seen {qn}", flush=True)
    checks["control: the released voice still rings after the dip"] = out["control"]["peak after TO"] > 1e-4
    checks["one skip: the released voice still rings after the dip"] = out["one skip"]["peak after TO"] > 1e-4
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    if OUT: pathlib.Path(OUT).write_text(json.dumps({"checks": checks, "numbers": out, "from": FROM, "to": TO, "at": AT, "skips": SKIPN}, indent=1))
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}
M.step_sanitize = step
sys.exit(M.main(args + ["--steps", "sanitize", "--no-selmap", "--tag", "audQN"]))
