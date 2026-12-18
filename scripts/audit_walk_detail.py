"""Audit (2026-12-18, report 40): a runner scene (jorgan, one case; or drel) with every walk test and voice by block.

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_walk_detail.py --repo . --image ../Digitone_II_OS1.11.syx \
        --digikit ../digikit-wt-sharcemu [--step jorgan --case 2:0 | --step drel] [--gmode 0] [--blocks 2-9,34-38]
        [--nb 48] [--tracks 10] [--json OUT]

The scene's own code is run (its frame, clock and pokes); nothing in the runner or the DSP code is changed on disk.
**--gmode is the GUARD setting: 0 SAFE (the scene's own), 1 LOOSE, 2 OFF.** Added: at every walk test's add
(`R8 = R8 + R9;` in fascia.asm) the clock the test starts from and what it asks; at every walk voice's two clock
reads its start and its end (so its cost); before each block LIMIT, HARD, SKIPS, KILLS, the walk's rest words of
the first --tracks tracks, their STRIKE records and WHOLE words. A voice's clocks are cycles after the block's
period start (the scene's base; drel's MARK0 is its ENTRY, 120,000, before that). A test prints what it asks (R9):
for a sounding voice that is 1.25 x WHOLE less (HARD - LIMIT); for a JUNCTION strike its table or record.

**--behind 1 (a tree with JHARD only): report 40's trial I tried by a hook in the emulator, NOT by DSP code.** The
halfway credit JHARD takes off a JUNCTION strike's table or record becomes max(0, min(HALFC, HARD - LIMIT - REMAIN)),
REMAIN the sum of the WHOLE words of the walk slots not yet passed this block (not the strike's own, not a stolen
slot's, over 2,000). It shows what the rule would decide; its DSP code is not written and its bytes are an estimate.
"""
import inspect, json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
K, TAIL = opt("--case", "2:0").split(":")
K = float(K) if "." in K else int(K); TAIL = int(TAIL)
STEP, NT, BEHIND = opt("--step", "jorgan"), int(opt("--tracks", "10")), int(opt("--behind", "0"))
GMODE, NB, OUT, REPO = int(opt("--gmode", "0")), int(opt("--nb", "0")), opt("--json", ""), pathlib.Path(opt("--repo", "."))
SHOW = set()
for part in opt("--blocks", "2-9,34-38").split(","):
    lo, _, hi = part.partition("-"); SHOW |= set(range(int(lo), int(hi or lo) + 1))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
from dnfw.perc import guard as G  # noqa: E402
src = inspect.getsource(getattr(M, "step_" + STEP))
def rep(old, new, n=1):
    global src
    assert old in src, old
    src = src.replace(old, new, n)
if STEP == "jorgan":
    rep("for K, tail in ((2, 0), (3, 0), (3, 193_333)):", f"for K, tail in (({K!r}, {TAIL}),):")
    if NB: rep("    nb = 48\n", f"    nb = {NB}\n")
elif NB:
    rep("    nb = 74\n", f"    nb = {NB}\n")
import re  # noqa: E402
src, n1 = re.subn(r"\n( +)m2\.poke\(r\.state, sets \+ 4, 0\) +# SAFE\n",
                 lambda m: f"\n{m.group(1)}m2.poke(r.state, sets + 4, {GMODE})\n{m.group(1)}AUDH['pre'](r, b_now['b'])\n", src, count=1)
src, n2 = re.subn(r"\n( +)hooks\.update\(\{s_: clock for s_ in sites\}\)\n",
                 lambda m: f"\n{m.group(1)}hooks.update({{s_: clock for s_ in sites}})\n{m.group(1)}AUDH['install'](hooks, clock, b_now, AUDH['k'](lambda: K), P)\n", src, count=1)
assert n1 == 1 and n2 == 1, (n1, n2)
D = {"pre": {}, "ask": {}, "ev": {}}
def install(hooks, clock, b_now, K_, P):
    fx, SHARC = M.fx, M.SHARC
    spec_ = json.loads((SHARC / "fascia.json").read_text(encoding="utf-8"))
    s_ = [ln.split("//", 1)[0].strip() for ln in (SHARC / "fascia.asm").read_text().splitlines()]
    s_ = [c for c in s_ if c and not c.startswith(".") and not c.endswith(":")]
    base_ = int(spec_["load_sw"], 0) if isinstance(spec_["load_sw"], str) else spec_["load_sw"]
    offs_ = spec_["instruction_offsets"]
    s32 = lambda v: (lambda x: x - (1 << 32) if x >> 31 else x)(getattr(v, "value", 0) & 0xFFFFFFFF)
    def vclock(kind):
        def h(r):
            base = (b_now["b"] + 1) * P
            t = int(base + K_ * getattr(r, "steps_n", 0))
            D["ev"].setdefault(b_now["b"], []).append((kind, t - base))
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(t & 0xFFFFFFFF)
        return h
    def ask(r):
        base = (b_now["b"] + 1) * P
        D["ask"].setdefault(b_now["b"], []).append(((s32(r.state.uregs[fx.UREG_CODES["R8"]]) - base) & 0xFFFFFFFF, s32(r.state.uregs[fx.UREG_CODES["R9"]])))
        D["ev"].setdefault(b_now["b"], []).append(("ask", D["ask"][b_now["b"]][-1]))
    for k_, c in enumerate(s_):
        if c == "R8 = EMUCLK;" and s_[k_ + 1] in ("DM(0x2de00c) = R8;", "R9 = DM(0x2de00c);"):
            hooks[base_ + offs_[k_ + 1] // 2] = vclock("before" if s_[k_ + 1].startswith("DM") else "after")
    m2, FL = M.m2, M.FSC_L
    T_ADDR = FL.C["t"]
    passed = {"b": None, "set": set()}
    def slot_now(r):
        if passed["b"] != b_now["b"]:
            passed["b"], passed["set"] = b_now["b"], set()
        return (m2.word(r.state, T_ADDR) or 0) & 0xF
    def ask2(r):
        t = slot_now(r); ask(r); passed["set"].add(t)
    for k_, c in enumerate(s_):
        pc = base_ + offs_[k_] // 2
        if c == "R8 = R8 + R9;" and pc not in hooks:
            hooks[pc] = ask2
    if BEHIND:
        # trial I, by a hook (NOT DSP code): the JHARD credit a JUNCTION strike is given (R12 = HALFC, about to be taken
        # off its table or record) becomes max(0, min(HALFC, HARD - LIMIT - REMAIN)), REMAIN the WHOLE words of the walk
        # slots not yet passed this block (not this one, not a stolen one, over 2,000: a voice, not an idle slot's test)
        halfc_ld = "R12 = DM(0x%x);" % G.HALFC
        pcs = [base_ + offs_[k_ + 1] // 2 for k_, c in enumerate(s_[:-1]) if c == halfc_ld and s_[k_ + 1] == "R10 = R10 - R12;"]
        assert pcs, "no JHARD site in fascia.asm (the tree needs junction.program.JHARD and guard.HALFC_WORD)"
        def credit(r):
            t = slot_now(r)
            rem = 0
            for u in range(16):
                if u == t or u in passed["set"] or m2.word(r.state, FL.stolen + 4 * u):
                    continue
                w = (m2.word(r.state, FL.whole + 4 * u) or 0) & 0xFFFFFF
                rem += w if w > 2000 else 0
            h = s32(r.state.uregs[fx.UREG_CODES["R12"]])
            band = (m2.word(r.state, G.HARD) or 0) - (m2.word(r.state, G.LIMIT) or 0)
            c2 = max(0, min(h, band - rem))
            r.state.uregs[fx.UREG_CODES["R12"]] = fx.Const(c2 & 0xFFFFFFFF)
            D["ev"].setdefault(b_now["b"], []).append(("credit", (t, rem, h, c2)))
        for pc in pcs:
            assert pc not in hooks
            hooks[pc] = credit
        print(f"    trial I by a hook at {[hex(x) for x in pcs]} (not DSP code)", flush=True)
def pre(r, b):
    m2, FL = M.m2, M.FSC_L
    D["pre"][b] = dict(limit=m2.word(r.state, G.LIMIT), hard=m2.word(r.state, G.HARD), skips=m2.word(r.state, G.SKIPS), kills=m2.word(r.state, G.KILLS),
                       halfc=(m2.word(r.state, G.HALFC) if hasattr(G, "HALFC") else None),
                       rest="".join("1" if m2.word(r.state, FL.stolen + 4 * t) else "0" for t in range(NT)),
                       strike=[(m2.word(r.state, G.STRIKE + 4 * t) or 0) & 0xFFFFFF for t in range(NT)],
                       whole=[(m2.word(r.state, FL.whole + 4 * t) or 0) & 0xFFFFFF for t in range(NT)],
                       end=((m2.word(r.state, G.OURS_END) or 0) - (m2.word(r.state, G.MARK0) or 0)) & 0xFFFFFFFF)
def _k(f):
    try: return f()
    except NameError: return 1          # (a scene with no K of its own runs at K 1: dstrike)
M.AUDH = {"install": install, "pre": pre, "k": _k}
exec(compile(src, "step_walk_detail", "exec"), M.__dict__)
inner = getattr(M, "step_" + STEP)
def step(init, sound, machines):
    r = inner(init, sound, machines)
    for b in sorted(D["pre"]):
        if b not in SHOW: continue
        p = D["pre"][b]
        print(f"    b{b:3d} LIMIT {p['limit']} HARD {p['hard']} HALFC {p['halfc']} SKIPS {p['skips']} KILLS {p['kills']} rest {p['rest']} prev end {p['end']}", flush=True)
        print(f"         STRIKE {p['strike']}  WHOLE {p['whole']}", flush=True)
        line, t0 = [], None
        for kind, v in D["ev"].get(b, []):
            if kind == "ask": line.append(f"ask:{v[1]}")
            elif kind == "credit": line.append(f"credit[t{v[0]} behind {v[1]}: {v[2]}->{v[3]}]")
            elif kind == "before": t0 = v
            else: line.append(f"RAN[{t0}..{v}={v - (t0 or 0)}]"); t0 = None
        print("         " + " ".join(line), flush=True)
    r["detail"] = {k: {str(b): v for b, v in d.items()} for k, d in D.items()}
    if OUT: pathlib.Path(OUT).write_text(json.dumps(r, indent=1, default=str))
    return r
setattr(M, "step_" + STEP, step)
sys.exit(M.main(args + ["--steps", STEP, "--no-selmap", "--tag", "audJD"]))
