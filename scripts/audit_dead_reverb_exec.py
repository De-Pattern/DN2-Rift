"""The Stability Auditor (2026-12-13): is the stock reverb core ever executed in RIFT's image? (the SHARC runner)

Every instruction address inside the ranges audit_image_room.py's `dead` names (its --json) gets a hook in every
run_blocks call of the runner's own steps; the hits are counted. Read-only: nothing is patched.

    DT2_SECTIONS=../sec111 PYTHONPATH=src PYPY scripts/audit_dead_reverb_exec.py --ranges ../out/dead_reverb.json \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu --steps mverb,soak --no-selmap --tag deadrv
"""
import json, sys, pathlib
args = sys.argv[1:]
i = args.index("--ranges"); RANGES = json.load(open(args[i + 1]))["ranges"]; del args[i:i + 2]
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "src"))
import sharc_waverider_m5 as M  # noqa: E402
from dnfw.waverider import dsp  # noqa: E402
L2B = 0x1E900000
hits, calls, ctl = {}, {"n": 0, "blocks": 0}, {"mverb": 0}
ADDRS = [sw for lo, hi in RANGES for sw in range((lo - L2B) // 2, (hi - L2B) // 2)]
_run = M.run_blocks

def run_blocks(init, frames, blocks, extra_hooks=None):
    hooks = dict(extra_hooks or {})
    def mk(sw):
        def f(r):
            hits[sw] = hits.get(sw, 0) + 1
        return f
    for sw in ADDRS:
        hooks.setdefault(sw, mk(sw))
    prev = hooks.get(dsp.MVERB_SW)
    def at_mv(r):                              # the control: our reverb's entry is reached through the same site
        ctl["mverb"] += 1
        if prev:
            prev(r)
    hooks[dsp.MVERB_SW] = at_mv
    calls["n"] += 1; calls["blocks"] += blocks
    return _run(init, frames, blocks, extra_hooks=hooks)

M.run_blocks = run_blocks
rc = M.main(args)
print(f"audit_dead_reverb_exec: {calls['n']} run_blocks calls, {calls['blocks']} blocks; our reverb's entry reached "
      f"{ctl['mverb']} times (the control); instruction addresses hooked {len(ADDRS)}; hits inside the stock core's "
      f"ranges: {sum(hits.values())} at {len(hits)} addresses {[hex(k) for k in sorted(hits)][:12]}", flush=True)
sys.exit(rc)
