"""Audit (2026-12-19, report 43): the runner's lsoak, with one track's rest words read on every block.

    LSOAK_BLOCKS=620 LSOAK_K=1 LSOAK_SEED=1 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_lsoak_rest.py \
        --repo . --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu [--track 3] [--from 540] [--to 620]

The build session's question (TAKEN-stability.md, 2026-12-19): lsoak at K 1, seed 1, CONTOUR on track 3, blocks 569 to
599: voice word 0 ('on') is 0 in the model and 1 in the DSP, output 0 on both, starting the block after the guard left
that released voice out twice; "should a left-out block count as quiet?".
Nothing in the runner or the DSP code is changed: run_blocks is wrapped to add two reading hooks. **GUARD: SAFE** (the
step sets it). Printed for --track on blocks --from..--to, as the walk begins (FSC_SW) and as it ends (PING_SW):
the slot's quiet count (RESTS), its RELEASED word, QUIET_N, SKIPS and SKIPS_PREV, its stolen word, its strikes word
(left-out blocks in a row), its cost and WHOLE, the voice's first three words, SKIPMASK, and the peak of its buffer.
"""
import sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
T, B0, B1 = int(opt("--track", "3")), int(opt("--from", "540")), int(opt("--to", "620"))
REPO = pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
from dnfw.perc import guard as G, program as PP  # noqa: E402
m2, dsp, FL, V = M.m2, M.dsp, M.FSC_L, M.V
RESTS = PP.MNM_SCRATCH + PP.RESTS_OFF
RELS = PP.MNM_SCRATCH + PP.RELS_OFF
cnt = {"b": -1}
orig = M.run_blocks


def words(r):
    w = lambda a: m2.word(r.state, a) or 0
    vb = M.fsc_base(T)
    buf = w(PP.BUFFERS + 4 * T)
    return dict(rests=w(RESTS + 4 * T), rel=w(RELS + 4 * T), quiet_n=w(G.QUIET_N), skips=w(G.SKIPS), skips_prev=w(G.SKIPS_PREV),
                stolen=w(FL.stolen + 4 * T), out=w(FL.strikes + 4 * T), cost=w(FL.cost + 4 * T) & 0xFFFFFF, stamp=w(FL.cost + 4 * T) >> 24,
                whole=w(FL.whole + 4 * T) & 0xFFFFFF, v=[w(vb + 4 * k) for k in range(3)], mask=w(G.SKIPMASK), kills=w(G.KILLS),
                peak=float(V.peak(m2.floats(r.state, buf, 32))) if buf else None, ty=M.frame_word(r.state, M.FR.header_offset(M.FR.MACHINE, T)),
                trig=((w(M.TRIG_WORD) >> 16) >> T) & 1, off=(w(PP.OFF_WORD) >> T) & 1)


def wrapped(init, frames, blocks, extra_hooks=None, i7=None):
    hooks = dict(extra_hooks or {})

    def at_dispatch(r):
        cnt["b"] += 1

    def at_fsc(r):
        if B0 <= cnt["b"] <= B1:
            print(f"    rest b{cnt['b']:4d} t{T} IN  {words(r)}", flush=True)

    def at_end(r):
        if B0 <= cnt["b"] <= B1:
            print(f"    rest b{cnt['b']:4d} t{T} OUT {words(r)}", flush=True)
    for k, fn in ((M.m3.DISPATCH, at_dispatch), (dsp.FSC_SW, at_fsc), (dsp.PING_SW, at_end)):
        hooks[k] = (lambda f0, f1: lambda r: (f0(r), f1(r)))(hooks[k], fn) if k in hooks else fn
    return orig(init, frames, blocks, extra_hooks=hooks, i7=i7)


M.run_blocks = wrapped
sys.exit(M.main(args + ["--steps", "lsoak", "--no-selmap", "--tag", "audLR"]))
