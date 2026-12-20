"""Audit (2026-12-19, report 42): FASCIA notes struck together, and what becomes of a strike the deadline meets on
its own strike block (the fresh-eyes session's F3; the build session's question in TAKEN-stability.md, 2026-12-19).

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_strikecut.py --repo . --image ../Digitone_II_OS1.11.syx \
        --digikit ../digikit-wt-sharcemu [--n 16] [--patch 20_snare_wires] [--k 3] [--tail 0] [--entry 0] [--gmode 0]
        [--nb 48] [--strike 2] [--kdrop B:K2] [--off B] [--retrig B] [--solo T] [--detail 2-6] [--json OUT] [--dump 1]

The scene is the runner's guardmark MARK scene (its GM_PROBE, 1eb694c6) with the clock, ENTRY and TAIL of fsingle:
N tracks of FASCIA on --patch (notes 48 + (t * 5) % 24, velocity 0.9, as guardmark), all struck on block --strike.
--k 3 --tail 0 --entry 0 is guardmark's own scene (no stock part, no tail measured: LIMIT 400,000, HARD 500,000).
--tail 348000 --k 1.28 --entry E is the unit's figures as the earlier reports use them.
**--gmode is the GUARD setting: 0 SAFE (the default here and on a unit), 1 LOOSE, 2 OFF.**
--kdrop B:K2: from block B on the clock runs at K2 (the load goes; do the cut voices come back?).
--kind strata|organ|contour|spall|silt|ligature|junction (report 43): that walk machine in FASCIA's place, the long soak's
default knobs (strata-heavy: the --strata-heavy controls at 127 as well).
--off B: every track's note-off on block B.  --retrig B: every struck track triggered again on block B (report 43).  --ebump B0:B1:ENTRY (report 48): our entry on blocks B0..B1 (a stock burst).  --solo T: only track T is struck (the reference for its sound).
Nothing in the runner or the DSP code is changed on disk. Printed per block: KILLS, SKIPS, DROPS, KEPT, KEPT_NOW,
SKIPMASK, the slots heard (peak over 1e-6), and per slot  on/pending/dead, blocks, cost, WHOLE, strikes (left-out
blocks in a row), STRIKE's cost ; with --detail the walk's tests (the clock, what is asked) and each voice's run.
At the end: per slot the block it was first heard, the block its strike ran, whether that block was cut, and the
peak of its first 8 heard blocks.
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
N, PATCH, K, TAILP, E = int(opt("--n", "16")), opt("--patch", "20_snare_wires"), float(opt("--k", "3")), int(opt("--tail", "0")), int(opt("--entry", "0"))
GMODE, NB, STRIKE_B, OUT = int(opt("--gmode", "0")), int(opt("--nb", "48")), int(opt("--strike", "2")), opt("--json", "")
RETRIG = int(opt("--retrig", "-1"))
KIND = opt("--kind", "fascia")          # (report 43) strata, organ, contour, spall, silt, ligature, junction: the words printed are the walk's (cost, WHOLE, the asks); on/pend/dead/blocks are FASCIA's offsets and mean nothing for another machine
STRATA_HEAVY = [c for c in opt("--strata-heavy", "COHE,RING,BED").split(",") if c]
KDROP, OFFB, SOLO, DUMP = opt("--kdrop", ""), int(opt("--off", "-1")), int(opt("--solo", "-1")), int(opt("--dump", "0"))
EBUMP = [tuple(int(y) for y in x.split(":")) for x in opt("--ebump", "").split(",") if x]   # (report 48) B0:B1:ENTRY: our entry on blocks B0..B1 (a stock burst: the entry clock moves, MARK0 stays a period apart)
REPO = pathlib.Path(opt("--repo", "."))
PATCHES = opt("--patches", "")          # "03_vibraphone,01_tubular_bell,...": track t's patch (cycled); else --patch on all
NOTES = [float(x) for x in opt("--notes", "").split(",") if x]
SHOW = set()
for part in opt("--detail", "").split(","):
    if part:
        lo, _, hi = part.partition("-"); SHOW |= set(range(int(lo), int(hi or lo) + 1))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
from dnfw.perc import guard as G  # noqa: E402
from dnfw.fascia import program as FSP  # noqa: E402
from dnfw.sampler import machines as SMg  # noqa: E402
m2, fx, dsp, V, FL = M.m2, M.fx, M.dsp, M.V, M.FSC_L
P = 666_667
s32 = lambda v: (lambda x: x - (1 << 32) if x >> 31 else x)(getattr(v, "value", 0) & 0xFFFFFFFF)


def voff(name):
    return FSP.VOICE.off[name]


def step(init, sound, machines):
    pats = M.fsc_audition()
    names = PATCHES.split(",") if PATCHES else [PATCH]
    tracks = {t: (pats[names[t % len(names)]][0], NOTES[t % len(NOTES)] if NOTES else 48 + (t * 5) % 24, 0.9) for t in range(N)}
    if KIND != "fascia":                    # (report 43) another walk machine on the long soak's default knobs, note --notes or 48
        from dnfw.organ import bench as OB
        from dnfw.silt import bench as SIB
        from dnfw.ligature import bench as LB
        from dnfw.junction import bench as DB
        from dnfw.contour import bench as CB
        from dnfw.spall import bench as SPB
        from dnfw.strata import bench as STB
        kn = {"organ": lambda: dict(OB.DEFAULTS), "silt": SIB.panel_knobs, "ligature": LB.panel_knobs, "junction": lambda: DB.panel_knobs("KICK"),
              "contour": CB.panel_knobs, "spall": SPB.panel_knobs, "strata": lambda: STB.panel_knobs(DETH=127),
              "strata-heavy": lambda: STB.panel_knobs(DETH=127, **{c: 127 for c in STRATA_HEAVY})}[KIND]()
        ktracks = {t: (KIND.split("-")[0], kn, NOTES[t % len(NOTES)] if NOTES else 48.0) for t in range(N)}
    sites = set(M._after_emuclk("perc")) | set(M._after_emuclk("smp")) | set(M._after_emuclk("fascia")) | set(M._after_emuclk("smear"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    b_now = {"b": 0}
    ev = {}
    kd = (int(KDROP.split(":")[0]), float(KDROP.split(":")[1])) if KDROP else None

    def k_now():
        return kd[1] if kd and b_now["b"] >= kd[0] else K

    def dE():
        return next((e2 - E for b0, b1, e2 in EBUMP if b0 <= b_now["b"] <= b1), 0)

    def clock(r):
        base = (b_now["b"] + 1) * P + dE()
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + k_now() * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        base = (b_now["b"] + 1) * P
        if TAILP:
            m2.poke(r.state, G.TAIL, TAILP)
        m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, int(base + dE() + k_now() * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        m2.poke(r.state, sets, SMg.SETS_MAGIC)
        m2.poke(r.state, sets + 4, GMODE)
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: clock for s_ in sites})
    spec_ = json.loads((M.SHARC / "fascia.json").read_text(encoding="utf-8"))
    s_ = [ln.split("//", 1)[0].strip() for ln in (M.SHARC / "fascia.asm").read_text().splitlines()]
    s_ = [c for c in s_ if c and not c.startswith(".") and not c.endswith(":")]
    base_ = int(spec_["load_sw"], 0) if isinstance(spec_["load_sw"], str) else spec_["load_sw"]
    offs_ = spec_["instruction_offsets"]
    T_ADDR = FL.C["t"]

    def vclock(kind):
        def h(r):
            base = (b_now["b"] + 1) * P
            t = int(base + dE() + k_now() * getattr(r, "steps_n", 0))
            ev.setdefault(b_now["b"], []).append((kind, (m2.word(r.state, T_ADDR) or 0) & 0xF, t - base + E))
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(t & 0xFFFFFFFF)
        return h

    def ask(r):
        base = (b_now["b"] + 1) * P
        ev.setdefault(b_now["b"], []).append(("ask", (m2.word(r.state, T_ADDR) or 0) & 0xF,
                                              ((s32(r.state.uregs[fx.UREG_CODES["R8"]]) - base + E) & 0xFFFFFFFF, s32(r.state.uregs[fx.UREG_CODES["R9"]]))))
    for k_, c in enumerate(s_):
        if c == "R8 = EMUCLK;" and s_[k_ + 1] in ("DM(0x2de00c) = R8;", "R9 = DM(0x2de00c);"):
            hooks[base_ + offs_[k_ + 1] // 2] = vclock("before" if s_[k_ + 1].startswith("DM") else "after")
    for k_, c in enumerate(s_):
        pc = base_ + offs_[k_] // 2
        if c == "R8 = R8 + R9;" and pc not in hooks:
            hooks[pc] = ask
    o_on, o_pend, o_blocks, o_dead = (voff(n) for n in ("on", "pending", "blocks", "dead"))
    o_off, o_sat = voff("off"), voff("sat")

    def fb(b):
        b_now["b"] = b
        trig = ((SOLO,) if SOLO >= 0 else tuple(range(N))) if b in (STRIKE_B, RETRIG) else ()
        if KIND != "fascia":
            return M.lsoak_frame(sound, machines, ktracks, trig=trig, offs=tuple(range(N)) if b == OFFB else ())
        return M.fsc_frame(sound, machines, tracks, trig=trig, offs=tuple(range(N)) if b == OFFB else ())
    st_ = init
    rows, first, peaks, outs = [], {}, {t: [] for t in range(N)}, {t: [] for t in range(N)}
    struck_at, cut_at = {}, {}
    for b in range(NB):
        k0 = m2.word(st_.state, G.KILLS) if hasattr(st_, "state") else 0
        rr = M.run_blocks(st_, lambda _b, b=b: fb(b), 1, extra_hooks=hooks)
        if not rr["ok"]:
            print(f"    block {b}: not ok", flush=True)
            break
        st_ = rr["state"]
        blk = rr["fsc"][0] if rr.get("fsc") else {}
        w = {n: m2.word(st_.state, a) for n, a in (("KILLS", G.KILLS), ("SKIPS", G.SKIPS), ("DROPS", G.DROPS), ("KEPT", G.KEPT),
                                                   ("KEPT_NOW", G.KEPT_NOW), ("SKIPMASK", G.SKIPMASK), ("LIMIT", G.LIMIT), ("HARD", G.HARD))}
        w["END"] = ((m2.word(st_.state, G.OURS_END) or 0) - (m2.word(st_.state, G.MARK0) or 0)) & 0xFFFFFFFF
        heard = [t for t in range(N) if t in blk and V.peak(blk[t]["out"]) > 1e-6]
        slots = []
        for t in range(N):
            vb = M.fsc_base(t)
            rd = lambda o: (m2.word(st_.state, vb + 4 * o) or 0) if o is not None else -1
            sl = dict(on=rd(o_on), pend=rd(o_pend), dead=rd(o_dead), blocks=rd(o_blocks), off=rd(o_off), sat=rd(o_sat),
                      cost=(m2.word(st_.state, FL.cost + 4 * t) or 0) & 0xFFFFFF, whole=(m2.word(st_.state, FL.whole + 4 * t) or 0) & 0xFFFFFF,
                      out=m2.word(st_.state, FL.strikes + 4 * t) or 0, strike=(m2.word(st_.state, G.STRIKE + 4 * t) or 0) & G.STRIKE_COST,
                      rest=m2.word(st_.state, FL.stolen + 4 * t) or 0, peak=round(float(V.peak(blk[t]["out"])), 5) if t in blk else None)
            slots.append(sl)
            if t in heard:
                first.setdefault(t, b)
                if len(peaks[t]) < 8:
                    peaks[t].append(sl["peak"])
            if DUMP and t in blk:
                outs[t].append([float(x) for x in blk[t]["out"]])
            elif DUMP:
                outs[t].append(None)
        ran = {}
        t0 = {}
        for kind, t, v in ev.get(b, []):
            if kind == "before": t0[t] = v
            elif kind == "after" and t in t0: ran[t] = (t0.pop(t), v)
        # a slot whose voice went from pending/idle to on with blocks <= 1 this block: its strike ran here
        for t in range(N):
            if t in ran and slots[t]["on"] and slots[t]["blocks"] == 1 and t not in struck_at:
                struck_at[t] = b
                cut_at[t] = bool(slots[t]["dead"])
        rows.append(dict(b=b, k=k_now(), words=w, heard=heard, slots=slots, ran={str(t): v for t, v in ran.items()}))
        print(f"    b{b:3d} K {k_now()} heard {heard} KILLS {w['KILLS']} SKIPS {w['SKIPS']} DROPS {w['DROPS']} KEPT {w['KEPT']:04x} NOW {w['KEPT_NOW']:04x} "
              f"MASK {w['SKIPMASK']:04x} LIMIT {w['LIMIT']} HARD {w['HARD']} END {w['END']}", flush=True)
        if b in SHOW:
            line, tb = [], {}
            for kind, t, v in ev.get(b, []):
                if kind == "ask": line.append(f"t{t} ask[{v[0]}+{v[1]}]")
                elif kind == "before": tb[t] = v
                else: line.append(f"t{t} RAN[{tb.get(t)}..{v}={v - (tb.get(t) or 0)}]")
            print("         " + " ".join(line), flush=True)
            for t in range(N):
                sl = slots[t]
                print(f"         t{t:2d} on {sl['on']} pend {sl['pend']} dead {sl['dead']} off {sl['off']} sat {sl['sat']} blocks {sl['blocks']} cost {sl['cost']} WHOLE {sl['whole']} "
                      f"out {sl['out']} rest {sl['rest']} STRIKE {sl['strike']} peak {sl['peak']}", flush=True)
    never = [t for t in range(N) if t not in first]
    print(f"    strikecut: first heard {first}; never {never}", flush=True)
    print(f"    strikecut: strike ran on {struck_at}; cut on its strike block {[t for t, c in cut_at.items() if c]}", flush=True)
    print(f"    strikecut: first heard blocks' peaks {{t: p}}: { {t: p for t, p in peaks.items() if p} }", flush=True)
    res = {"ok": True, "checks": {"probe": True}, "numbers": {}, "args": dict(n=N, patch=PATCH, patches=PATCHES, k=K, tail=TAILP, entry=E, gmode=GMODE, nb=NB, kdrop=KDROP, off=OFFB, solo=SOLO),
           "first": first, "never": never, "struck_at": struck_at, "cut": [t for t, c in cut_at.items() if c], "peaks": peaks, "rows": rows}
    if DUMP: res["outs"] = outs
    if OUT: pathlib.Path(OUT).write_text(json.dumps(res, indent=0, default=str))
    return {"ok": True, "checks": {"probe": True}, "numbers": {}}


setattr(M, "step_guardmark", step)
sys.exit(M.main(args + ["--steps", "guardmark", "--no-selmap", "--tag", "audSC"]))
