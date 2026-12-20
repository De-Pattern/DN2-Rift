"""Audit (2026-12-19, report 44): the runner's lsoak on the unit's figures, with the walk's clock reads printed on
chosen blocks: which voice a block past P - TAIL spent its time in.

    LSOAK_UNIT=1 LSOAK_BLOCKS=100 LSOAK_SEED=1 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_lsoak_over.py \
        --repo . --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu --blocks 20,27,68 [--set NAME=VALUE ...]

The build session's question (TAKEN-stability.md, 2026-12-19 17:55): seed 1's strike blocks 20, 27 and 68 end past
P - TAIL; is it FKEPT_HALF, or a strike's setup before the deadline's first read?
Nothing in the runner or the DSP code is changed: run_blocks is wrapped to add reading hooks. GUARD: LSOAK_GMODE
(0 SAFE, the default). On each of --blocks, at every `R8 = EMUCLK;` site of perc, smp and fascia: cycles since MARK0
(as the runner's clock hook sets it: ENTRY + K x instructions), the site (object, source line, its comment), GSTAMP,
START. As the walk begins (FSC_SW) and ends (PING_SW): LIMIT, HARD, TAIL, KILLS, SKIPMASK, and each RIFT slot's
STRIKE record, cost, stamp, WHOLE, strikes (left-out count) and trigger bit.
--set guard.NAME=VALUE (or fascia.NAME=VALUE) sets a module switch before the objects are used (a trial needs the
objects regenerated in the scratch worktree first; this only keeps the Python model in step).
"""
import sys, pathlib, os, json
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
BL = {int(x) for x in opt("--blocks", "20,27,68").split(",")}
REPO = pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
from dnfw.perc import guard as G, program as PP  # noqa: E402
m2, dsp, FL = M.m2, M.dsp, M.FSC_L
K = float(os.environ.get("LSOAK_K", "1.28"))
P = 666_667


def sites(name):
    spec = json.loads((M.SHARC / f"{name}.json").read_text(encoding="utf-8"))
    raw = (M.SHARC / f"{name}.asm").read_text().splitlines()
    src = [(n + 1, ln.split("//", 1)[0].strip(), ln.split("//", 1)[1].strip() if "//" in ln else "") for n, ln in enumerate(raw)]
    src = [s for s in src if s[1] and not s[1].startswith(".") and not s[1].endswith(":")]
    offs = spec["instruction_offsets"]
    base = int(spec["load_sw"], 0) if isinstance(spec["load_sw"], str) else spec["load_sw"]
    return {base + offs[k + 1] // 2: (name, s[0], s[2]) for k, s in enumerate(src) if s[1] == "R8 = EMUCLK;"}


SITES = {}
for n_ in ("perc", "smp", "fascia"):
    SITES.update(sites(n_))
cnt = {"b": -1}
orig = M.run_blocks


def rel(r):
    w = m2.word(r.state, G.MARK0) or 0
    now = r.state.uregs[M.fx.UREG_CODES["R8"]]        # (the runner's own clock hook ran first: R8 is its EMUCLK)
    now = getattr(now, "value", now)
    return (int(now) - w) & 0xFFFFFFFF if isinstance(now, int) else -1


def slots(r):
    w = lambda a: m2.word(r.state, a) or 0
    out = []
    for t in range(16):
        s = w(G.STRIKE + 4 * t)
        out.append(f"t{t}: ty {M.frame_word(r.state, M.FR.header_offset(M.FR.MACHINE, t))} trig {((w(M.TRIG_WORD) >> 16) >> t) & 1} "
                   f"STRIKE {s:#x} cost {w(FL.cost + 4 * t) & 0xFFFFFF} stamp {w(FL.cost + 4 * t) >> 24} "
                   f"WHOLE {w(FL.whole + 4 * t) & 0xFFFFFF} out {w(FL.strikes + 4 * t)} stolen {w(FL.stolen + 4 * t)}")
    return (f"LIMIT {w(G.LIMIT)} HARD {w(G.HARD)} TAIL {w(G.TAIL)} PERIOD {w(G.PERIOD)} KILLS {w(G.KILLS)} SKIPS {w(G.SKIPS)} "
            f"SKIPMASK {w(G.SKIPMASK):#x} RESERVE {w(G.RESERVE)}\n      " + "\n      ".join(out))


def wrapped(init, frames, blocks, extra_hooks=None, i7=None):
    hooks = dict(extra_hooks or {})

    c0 = cnt.get("c0", 0)                      # (the block is lsoak's own: its frame builder's argument, chunks added)
    cnt["c0"] = c0 + (blocks if blocks >= 40 else 0)
    cnt["b"] = -1
    inner = frames

    def frames(b, inner=inner):
        cnt["b"] = c0 + b if blocks >= 40 else -1
        return inner(b)

    def at_fsc(r):
        if cnt["b"] in BL:
            print(f"  over b{cnt['b']} WALK IN: {slots(r)}", flush=True)

    def at_end(r):
        if cnt["b"] in BL:
            print(f"  over b{cnt['b']} WALK OUT: {slots(r)}", flush=True)

    def mk(addr):
        def f(r):
            if cnt["b"] in BL:
                w = lambda a: m2.word(r.state, a) or 0
                n_, ln, cm = SITES[addr]
                print(f"  over b{cnt['b']} clk {rel(r):7d} {n_}:{ln} [{cm}] GSTAMP {w(G.GSTAMP)} START-MARK0 {(w(G.START) - w(G.MARK0)) & 0xFFFFFFFF} "
                      f"KILLS {w(G.KILLS)}", flush=True)
        return f
    add = [(dsp.FSC_SW, at_fsc), (dsp.PING_SW, at_end)] + [(a, mk(a)) for a in SITES]
    for k, fn in add:
        hooks[k] = (lambda f0, f1: lambda r: (f0(r), f1(r)))(hooks[k], fn) if k in hooks else fn
    return orig(init, frames, blocks, extra_hooks=hooks, i7=i7)


M.run_blocks = wrapped
sys.exit(M.main(args + ["--steps", "lsoak", "--no-selmap", "--tag", "audLO"]))
