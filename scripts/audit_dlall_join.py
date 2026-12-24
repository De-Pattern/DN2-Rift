"""dlall's "no step past twice its own where it comes back" (F121's check), with the numbers (2026-12-23, report 66).
Read-only: run_blocks is wrapped to keep track 0's walk output of every run dlall makes; nothing else changes.

    DLALL_ONLY="STRATA FREE" PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_dlall_join.py --image ../Digitone_II_OS1.11.syx \
        --digikit ../digikit-wt-sharcemu [--json OUT.json]

Per run (dlall's order for one case: the control, then the ringing block cut at its first, middle and last check, then the
strike block's three): the last sample of block 11, the 32 samples of blocks 12 (the cut block) and 13, the largest
sample-to-sample step of the control over blocks 8 to 15, and the step across each block join 11|12, 12|13, 13|14.
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
OUT = opt("--json", "")
REPO = pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
RUNS = []
_rb = M.run_blocks
def run_blocks(init, frames, blocks, extra_hooks=None, i7=None):
    rr = _rb(init, frames, blocks, extra_hooks=extra_hooks, i7=i7)
    w = []
    for b in range(blocks if rr["ok"] else 0):
        o = (rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}).get(0, {}).get("out")
        w.append([float(x) for x in o] if o else [0.0] * 32)
    RUNS.append(w)
    return rr
M.run_blocks = run_blocks
rc = M.main(args + ["--steps", "dlall", "--no-selmap", "--tag", "audJOIN"])
res = []
RUNS = [w for w in RUNS if len(w) >= 30]      # (the runner makes shorter runs of its own before the step)
if OUT:
    pathlib.Path(OUT + ".raw").write_text(json.dumps(RUNS))
if RUNS:
    c = RUNS[0]
    flat = [v for b in c[8:16] for v in b]
    own = max(abs(y - x) for x, y in zip(flat, flat[1:]))
    print(f"\n    the control's largest step, blocks 8 to 15: {own:.5f}; its peak there {max(abs(v) for v in flat):.4f}")
    for k, w in enumerate(RUNS):
        if len(w) < 15:
            continue
        j = {f"{a}|{a + 1}": abs(w[a + 1][0] - w[a][-1]) for a in (11, 12, 13)}
        row = dict(run=k, joins={kk: round(v, 5) for kk, v in j.items()}, times_own={kk: round(v / own, 2) for kk, v in j.items()},
                   b12_first_last=[round(w[12][0], 4), round(w[12][-1], 4)], b13_first_last=[round(w[13][0], 4), round(w[13][-1], 4)],
                   b12_peak=round(max(abs(v) for v in w[12]), 4), b13_peak=round(max(abs(v) for v in w[13]), 4),
                   b12=[round(v, 4) for v in w[12]], b13=[round(v, 4) for v in w[13]])
        res.append(row)
        print(f"    run {k}: joins {row['joins']} (x own step {row['times_own']}); block 12 first/last {row['b12_first_last']} peak {row['b12_peak']}; "
              f"block 13 first/last {row['b13_first_last']} peak {row['b13_peak']}")
if OUT:
    pathlib.Path(OUT).write_text(json.dumps(dict(own_step=own if RUNS else None, runs=res), indent=1))
