"""Audit (F2, F17): what RIFT's DSP code costs in a block with no RIFT voice sounding, in instructions.

The runner's own `stock` scene pair: the same frames (track 0 a stock machine, the rest as the snapshot leaves them)
on RIFT's DSP image and on the stock image (init_on). Per block, from the runner's PC histogram (sharc_dn2_fixups
PCHIST): the instructions run in each of RIFT's objects and in stock's code, and the block's total. Instructions are
not cycles (a DDR read costs more than an L1 read); the split is what this shows.
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
NB, OUT, REPO = int(opt("--blocks", 3)), opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
import sharc_memmap as MM       # noqa: E402

def step(snap, m2mach, m5, stock, sound, machines, blocks):
    ours = MM.our_objects()                      # (lo_sw, hi_sw, name)
    def frames(trig):
        return lambda b: M.base_frame(sound, machines, t0=4, trigger=(trig and b == 1)).to_bytes()
    out = {}
    for name, img in (("rift", m5), ("stock", stock)):
        for scene, trig in (("silent", False), ("one stock voice struck on block 1", True)):
            per, orig = [], M.fx.run
            def run(r, *a, **k):
                M.fx.PCHIST = {}
                try:
                    res = orig(r, *a, **k)
                finally:
                    h, M.fx.PCHIST = M.fx.PCHIST, None
                by = {}
                for pc, c in h.items():
                    o = next((n for lo, hi, n in ours if lo <= pc < hi), "stock") if name == "rift" else "stock"
                    by[o] = by.get(o, 0) + c
                by["total"] = sum(h.values())
                by["run's count"] = res[2] if isinstance(res, tuple) and len(res) > 2 else None
                per.append(by)
                return res
            M.fx.run = run
            try:
                rr = M.run_blocks(M.init_on(snap, m2mach, img), frames(trig), NB, extra_hooks={})
            finally:
                M.fx.run = orig
            rr.pop("state", None)
            out[f"{name}: {scene}"] = {"ok": bool(rr["ok"]), "blocks": per}
            print(f"    {name}: {scene}: last block {json.dumps(per[-1])}", flush=True)
    r_, s_ = out["rift: silent"]["blocks"][-1], out["stock: silent"]["blocks"][-1]
    ourn = sum(v for k, v in r_.items() if k not in ("stock", "total", "run's count"))
    num = {"runs": out, "silent block: stock image total": s_["total"], "RIFT image total": r_["total"],
           "RIFT image: in RIFT's objects": ourn, "RIFT image: in stock's code": r_.get("stock")}
    print("    " + json.dumps({k: v for k, v in num.items() if k != "runs"}), flush=True)
    if OUT: pathlib.Path(OUT).write_text(json.dumps(num))
    return {"ok": True, "checks": {"ran": all(v["ok"] for v in out.values())}, "numbers": num}
M.step_stock = step
MM.OURS[:] = MM.our_objects()
sys.exit(M.main(args + ["--steps", "stock", "--no-selmap", "--tag", "audFC"]))
